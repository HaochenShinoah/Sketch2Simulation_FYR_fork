"""Probe 32 (stream B-S1; H2 of its note): the read of a column's condenser and reboiler
pressure drop, ``VesselPressureDropValue``.

Amendment 12, 12.2, item 1: every value line of the door's write log carries its
read-back, and part P4 passes only when each reads true. Task 6's round 0 wrote seq 25 and
26, the condenser's and the reboiler's ``VesselPressureDropValue`` (a put in kPa; registry
``condenser.VesselPressureDropValue.put``, ``reboiler.VesselPressureDropValue.put``), and
they have no read-back, because the registry holds no read of that member.

The probe copies D0's completed case (``--case``) into its own run folder and opens only
the copy. On the column's condenser and then on its reboiler, reached as the door reaches
them (``spec_loop.status.make_lookup``, the words ``condenser`` and ``reboiler``), it:

1. reads ``VesselPressureDropValue`` (get), ``VesselPressureDrop.GetValue("kPa")`` and
   ``VesselPressureDrop.Value``;
2. writes another value as the door writes it: the solver held, the put, a get under the
   hold, the release, the wait until ``Solver.IsSolving`` reads false, the three reads;
3. writes 0.0 kPa the same way (the door's value of seq 25 and 26);
4. writes the first value back the same way, when it was read.

Each call's value, error and time go to ``probe32_log.jsonl`` in the run folder; the calls
and the verdicts go to ``probe32_result.json`` there and to
``tools/hysys_probes/results/probe32_<stamp>.jsonl``. The copy is closed without a save.
No model call; nothing of the case enters a prompt. The file is frozen once run.

The light gate (``RULES.md`` section 5) is the spec loop command's own
(``sketch2sim.optim.spec_loop.__main__``): its ``Gate`` (the marker made exclusively, no
other marker in its folder, the protected cases' SHA-256 before and after, hashed and
never opened) and its ``Watchdog`` (the wall deadline: it kills only the session's own
AspenHysys.exe, by its PID and start time, writes what may be left to
``hysys_left.json`` and keeps the marker then). HYSYS starts through ``HysysSession``.

    python tools/hysys_probes/hysys_b_s1_probe32.py --case <completed.hsc>
        --run-folder <main checkout>/runs/new_probe32_<stamp>
        --marker <main checkout>/logs/notes_B/HYSYS_IN_USE_B-S1.md
        --account <account> --deadline-min 15 [--column "<column name>"]

Exit codes, the spec loop command's (``EXIT``): 0 the probe ran to its end (whatever it
found), 2 refused before HYSYS, 3 the start refused, 4 a session error, 5 a protected
hash changed, 8 an error, 9 a HYSYS may be left, 11 the wall deadline.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:  # run by its path from the checkout
    sys.path.insert(0, str(ROOT))

import sketch2sim  # noqa: E402
from sketch2sim.optim.hysys import HysysSession  # noqa: E402
from sketch2sim.optim.hysys.session import SessionError, StartRefused  # noqa: E402
from sketch2sim.optim.run_folder import RunFolder  # noqa: E402
from sketch2sim.optim.spec_loop import __main__ as command  # noqa: E402
from sketch2sim.optim.spec_loop.status import make_lookup  # noqa: E402

PROBE = "P32"
STREAM = "B-S1"
MEMBER = "VesselPressureDropValue"
VARIABLE = "VesselPressureDrop"
UNIT = "kPa"
PARTS = (("condenser", "Condenser"), ("reboiler", "Reboiler"))
DEFAULT_COLUMN = "Distillation column"
DOOR_VALUE_KPA = 0.0
"""The value of seq 25 and 26 (the rows ``CONDENSER-DP`` and ``REBOILER-DP``)."""
OTHER_VALUES_KPA = (5.0, 7.0)
"""The other value written: 5 kPa, or 7 kPa when the part reads 5 kPa first."""
TOLERANCE_KPA = 1e-6
SETTLE_S = 120.0
"""The wait for ``IsSolving`` false after a release (the door's release deadline)."""
SETTLE_POLL_S = 0.25
START_TIMEOUT_S = 240.0
END_RESERVE_S = 240.0
"""Kept from the wall deadline for the close and the quit (Quit up to 90 s, the wait for
the process to leave up to 90 s, then a kill and 30 s) and the gate's end."""
MIN_WORK_S = 60.0
DEADLINE_MAX_MIN = 30.0
"""``RULES.md`` section 5: probes 30 min unless the brief says otherwise."""
MARKER_NAME = re.compile(r"HYSYS_IN_USE_[A-Za-z0-9][A-Za-z0-9_.-]*\.md")
SERVER_GONE = frozenset({-2147023170, -2147023174, -2147417848})
"""RPC_S_CALL_FAILED, RPC_S_SERVER_UNAVAILABLE, RPC_E_DISCONNECTED: HYSYS is gone."""


class Refused(command.Refused):
    """Refused before HYSYS starts."""


class ProbeStopped(RuntimeError):
    """HYSYS went away during the probe: the remaining calls are not made."""


@dataclass
class Hooks:
    """The stand-in test's seams: no test starts HYSYS (``fake_hysys.no_real_hysys``)."""

    session_factory: Callable[[Callable[[str, dict], None]], Any]
    protected_dir: Path
    protected: Mapping[str, str]
    results_dir: Path
    timer: Callable[[float, Callable[[], None]], Any] = threading.Timer
    exit_fn: Callable[[int], Any] = os._exit
    sleep: Callable[[float], None] = time.sleep
    clock: Callable[[], float] = time.monotonic
    commit: str | None = "stand-in"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def checkout_commit(folder: Path) -> str | None:
    try:
        return subprocess.run(
            ["git", "-C", str(folder), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            timeout=30,
            check=True,
        ).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None


def jsonable(value: Any) -> Any:
    if value is None or isinstance(value, (bool, int, str)):
        return value
    if isinstance(value, float):
        return value if math.isfinite(value) else repr(value)
    if isinstance(value, (list, tuple)):
        return [jsonable(v) for v in value]
    return f"<{type(value).__name__}>"


def is_number(value: Any) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(float(value))
    )


def server_gone(error: BaseException) -> bool:
    hresult = getattr(error, "hresult", None)
    args = getattr(error, "args", ())
    if hresult is None and args and isinstance(args[0], int):
        hresult = args[0]
    info = args[2] if len(args) > 2 and isinstance(args[2], tuple) else ()
    scode = info[5] if len(info) > 5 else None
    return hresult in SERVER_GONE or scode in SERVER_GONE


@dataclass
class Recorder:
    """Each call of the probe, with its value or error and its time, in order."""

    log: Callable[[str, Mapping[str, Any]], None]
    clock: Callable[[], float] = time.monotonic
    calls: list[dict[str, Any]] = field(default_factory=list)

    def call(self, part: str, what: str, fn: Callable[[], Any]) -> tuple[Any, bool]:
        begun = self.clock()
        entry: dict[str, Any] = {"n": len(self.calls) + 1, "part": part, "call": what}
        try:
            value = fn()
        except Exception as error:  # noqa: BLE001 - recorded; HYSYS gone ends the probe
            record = command.error_record(error)
            entry.update(
                ok=False,
                # the class and the message (a COM error's codes); no traceback
                error={k: record[k] for k in ("class", "error")},
                seconds=round(self.clock() - begun, 3),
            )
            self.calls.append(entry)
            self.log("probe_call", entry)
            if server_gone(error):
                raise ProbeStopped(f"{what}: HYSYS is gone") from error
            return None, False
        entry.update(
            ok=True, value=jsonable(value), seconds=round(self.clock() - begun, 3)
        )
        self.calls.append(entry)
        self.log("probe_call", entry)
        return value, True


def _reads(rec: Recorder, part: str, obj: Any, when: str) -> dict[str, Any]:
    out = {}
    for what, fn in (
        (f"{MEMBER}.get", lambda: getattr(obj, MEMBER)),
        (
            f"{VARIABLE}.GetValue('{UNIT}')",
            lambda: getattr(obj, VARIABLE).GetValue(UNIT),
        ),
        (f"{VARIABLE}.Value", lambda: getattr(obj, VARIABLE).Value),
    ):
        value, ok = rec.call(part, f"{when}: {what}", fn)
        out[what] = {"ok": ok, "value": jsonable(value) if ok else None}
    return out


def _wait_idle(
    rec: Recorder,
    session: Any,
    part: str,
    *,
    clock: Callable[[], float],
    sleep: Callable[[float], None],
) -> dict[str, Any]:
    """Read ``Solver.IsSolving`` until it is false (polls are counted, not logged; a read
    that raises is recorded once, and a HYSYS gone ends the probe)."""
    begun, looks = clock(), 0
    while True:
        looks += 1
        try:
            solving = bool(session.case.Solver.IsSolving)
        except Exception as error:  # noqa: BLE001 - recorded through the recorder

            def again(error: BaseException = error) -> None:
                raise error

            rec.call(part, "Solver.IsSolving", again)
            return {"idle": False, "looks": looks, "seconds": round(clock() - begun, 3)}
        if not solving:
            return {"idle": True, "looks": looks, "seconds": round(clock() - begun, 3)}
        if clock() - begun >= SETTLE_S:
            return {"idle": False, "looks": looks, "seconds": round(clock() - begun, 3)}
        sleep(SETTLE_POLL_S)


def _same(a: Any, b: Any) -> bool:
    return is_number(a) and is_number(b) and abs(float(a) - float(b)) <= TOLERANCE_KPA


def write_as_the_door(
    rec: Recorder,
    session: Any,
    part: str,
    obj: Any,
    target: float,
    *,
    clock: Callable[[], float],
    sleep: Callable[[float], None],
) -> dict[str, Any]:
    """The solver held, the put, a get under the hold, the release, the wait, the reads."""
    _, held = rec.call(part, "hold", session.hold)
    _, put = rec.call(
        part, f"{MEMBER}.put {target}", lambda: setattr(obj, MEMBER, target)
    )
    under, under_ok = rec.call(
        part, f"under the hold: {MEMBER}.get", lambda: getattr(obj, MEMBER)
    )
    _, released = rec.call(part, "release", session.release)
    settle = _wait_idle(rec, session, part, clock=clock, sleep=sleep)
    after = _reads(rec, part, obj, f"after {target} {UNIT}")
    return {
        "target": target,
        "held": held,
        "put": put,
        "under_hold": {"ok": under_ok, "value": jsonable(under) if under_ok else None},
        "released": released,
        "settle": settle,
        "after": after,
        "reads_back": {
            what: bool(r["ok"] and _same(r["value"], target))
            for what, r in after.items()
        },
    }


def measure(
    rec: Recorder,
    session: Any,
    column: str,
    found: dict[str, Any],
    *,
    clock: Callable[[], float],
    sleep: Callable[[float], None],
) -> dict[str, Any]:
    """Each part's reads and writes, filled into ``found`` as each part ends (a part
    finished before HYSYS went away stays recorded)."""
    lookup = make_lookup(session)
    for word, part_name in PARTS:
        name = f"{column}/{part_name}"
        obj, reached = rec.call(
            word, f"lookup({word!r}, {name!r})", lambda w=word, n=name: lookup(w, n)
        )
        if not reached:
            found[word] = {"name": name, "reached": False}
            continue
        first = _reads(rec, word, obj, "before")
        v0 = first[f"{MEMBER}.get"]["value"]
        other = (
            OTHER_VALUES_KPA[1]
            if _same(v0, OTHER_VALUES_KPA[0])
            else OTHER_VALUES_KPA[0]
        )
        writes = [
            write_as_the_door(rec, session, word, obj, target, clock=clock, sleep=sleep)
            for target in (other, DOOR_VALUE_KPA)
        ]
        if is_number(v0):
            writes.append(
                write_as_the_door(
                    rec, session, word, obj, float(v0), clock=clock, sleep=sleep
                )
            )
        found[word] = {
            "name": name,
            "reached": True,
            "before": first,
            "writes": writes,
            "restored": is_number(v0)
            and writes[-1]["reads_back"].get(f"{MEMBER}.get", False),
            # a read is verified when every value written reads back through it
            "verified_reads": [
                what for what in first if all(w["reads_back"].get(what) for w in writes)
            ],
        }
    return found


def marker_text(
    account: str, argv: Sequence[str], utc: str, deadline_min: float, folder: Path
) -> str:
    return "\n".join(
        [
            f"# HYSYS in use: {STREAM}, probe 32 (the condenser's and the reboiler's pressure-drop read)",
            "",
            f"- stream: {STREAM}",
            f"- account: {account}",
            f"- command: python tools/hysys_probes/hysys_b_s1_probe32.py {' '.join(argv)}",
            f"- start (UTC): {utc}",
            f"- deadline: {deadline_min} min",
            f"- run folder: {folder}",
            "",
        ]
    )


def parse(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("--case", type=Path, required=True, help="D0's completed.hsc")
    parser.add_argument(
        "--run-folder", type=Path, required=True, help="runs/new_probe32_<stamp>"
    )
    parser.add_argument(
        "--marker", type=Path, required=True, help="logs/notes_B/HYSYS_IN_USE_B-S1.md"
    )
    parser.add_argument(
        "--account",
        required=True,
        help="the account the session runs under (RULES.md 5)",
    )
    parser.add_argument("--deadline-min", type=float, required=True)
    parser.add_argument(
        "--column", default=DEFAULT_COLUMN, help="the column's HYSYS name"
    )
    return parser.parse_args(argv)


def check_inputs(
    args: argparse.Namespace, protected_dir: Path, protected: Mapping[str, str]
) -> None:
    """Refusals before the gate: nothing is written, HYSYS does not start."""
    problems = []
    if not MARKER_NAME.fullmatch(args.marker.name):
        problems.append(f"--marker {args.marker} is not named HYSYS_IN_USE_<stream>.md")
    if not args.marker.is_absolute():
        problems.append("--marker must be an absolute path")
    folder = args.run_folder
    if not folder.is_absolute() or folder.parent.name != "runs":
        problems.append(
            f"--run-folder {folder} is not an absolute path in a folder runs"
        )
    if not folder.name.startswith("new_") or folder.name.startswith(
        ("new_test_", "new_oracle3_", "new_r-s1_")
    ):
        problems.append(
            f"--run-folder {folder.name} is not a runs\\new_* folder of B-S1's"
        )
    if folder.exists():
        problems.append(
            f"--run-folder {folder} exists: the probe writes only a new folder"
        )
    case = args.case
    if not case.is_file():
        problems.append(f"--case {case} is no file")
    elif case.name in protected or case.resolve().parent == protected_dir.resolve():
        problems.append(
            f"--case {case} is a protected case: never opened (RULES.md rule 7)"
        )
    if not 0 < args.deadline_min <= DEADLINE_MAX_MIN:
        problems.append(f"--deadline-min must lie in (0, {DEADLINE_MAX_MIN}]")
    if problems:
        raise Refused("; ".join(problems))


def run_probe(
    args: argparse.Namespace, argv: Sequence[str], hooks: Hooks | None
) -> int:
    protected_dir = (
        hooks.protected_dir
        if hooks
        else command.main_checkout(ROOT) / "tools" / "hysys_probes" / "results"
    )
    protected = hooks.protected if hooks else command.PROTECTED
    results_dir = (
        hooks.results_dir if hooks else ROOT / "tools" / "hysys_probes" / "results"
    )
    clock = hooks.clock if hooks else time.monotonic
    sleep = hooks.sleep if hooks else time.sleep
    check_inputs(args, protected_dir, protected)
    start_utc = command.utc()
    stamp = start_utc.replace("-", "").replace(":", "").split(".")[0].rstrip("Z") + "Z"
    folder = RunFolder(args.run_folder.parent, args.run_folder.name)
    folder.path.mkdir(parents=True)
    log = command.Log(folder.path / "probe32_log.jsonl", clock=clock)
    commit = (
        hooks.commit
        if hooks
        else checkout_commit(Path(sketch2sim.__file__).resolve().parents[1])
    )
    log(
        "start",
        {
            "probe": PROBE,
            "stream": STREAM,
            "sketch2sim": sketch2sim.__file__,
            "commit": commit,
            "argv": list(argv),
            "utc": start_utc,
            "deadline_min": args.deadline_min,
        },
    )
    rec = Recorder(log, clock=clock)
    result: dict[str, Any] = {
        "format": "b-s1-probe32-1",
        "probe": PROBE,
        "start_utc": start_utc,
        "commit": commit,
        "sketch2sim": sketch2sim.__file__,
        "column": args.column,
    }
    code = command.EXIT["ok"]
    text = marker_text(args.account, argv, start_utc, args.deadline_min, folder.path)
    try:
        with command.Gate(args.marker, protected_dir, protected, log, text) as gate:
            watchdog = command.Watchdog(
                args.deadline_min * 60.0,
                folder=folder,
                log=log,
                gate=gate,
                timer=hooks.timer if hooks else threading.Timer,
                exit_fn=hooks.exit_fn if hooks else os._exit,
                clock=clock,
            )
            gate.watchdog = watchdog
            watchdog.arm()
            watchdog.stage = "probe32"
            copy = folder.path / "case.hsc"
            shutil.copyfile(args.case, copy)
            hashes = {"case": sha256_file(args.case), "copy": sha256_file(copy)}
            log(
                "case_copied",
                {"from": str(args.case), "to": str(copy), "sha256": hashes},
            )
            result["case_sha256"] = hashes["case"]
            if hashes["case"] != hashes["copy"]:
                raise command.Refused("the copy of the case differs from the case")
            code = _with_session(
                args, copy, rec, result, watchdog, hooks, log, clock, sleep
            )
        if gate.changed:
            code = command.EXIT["hash_after"]
    except command.Refused as error:
        log("refused", {"error": str(error)})
        print(str(error), file=sys.stderr)
        code = command.EXIT["refused"]
    result["calls"] = rec.calls
    result["exit"] = code
    (folder.path / "probe32_result.json").write_text(
        json.dumps(result, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    results_dir.mkdir(parents=True, exist_ok=True)
    with open(
        results_dir / f"probe32_{stamp}.jsonl", "w", encoding="utf-8", newline="\n"
    ) as out:
        for line in rec.calls:
            out.write(json.dumps(line) + "\n")
        out.write(json.dumps({k: v for k, v in result.items() if k != "calls"}) + "\n")
    log("end", {"exit": code})
    print(json.dumps({"exit": code, "run_folder": str(folder.path)}))
    return code


def _with_session(
    args: argparse.Namespace,
    copy: Path,
    rec: Recorder,
    result: dict[str, Any],
    watchdog: Any,
    hooks: Hooks | None,
    log: Callable[[str, Mapping[str, Any]], None],
    clock: Callable[[], float],
    sleep: Callable[[float], None],
) -> int:
    session = (
        hooks.session_factory(log)
        if hooks
        else HysysSession(log=log, start_timeout_s=START_TIMEOUT_S)
    )
    watchdog.session = session
    watchdog.starting = True
    try:
        session.start()
    except StartRefused as error:
        log("start_refused", {"reason": str(error)})
        return command.EXIT["start_refused"]
    except Exception as error:  # noqa: BLE001 - a start timeout, a session error
        log("start_error", command.error_record(error))
        return command.EXIT["session"]
    finally:
        watchdog.starting = False
    log("started", {"pid": session.own_pid, "started": session.own_started})
    code = command.EXIT["ok"]
    try:
        work_s = watchdog.remaining() - END_RESERVE_S
        if work_s < MIN_WORK_S:
            log("no_time_left", {"work_s": work_s})
            result["parts"] = {}
            code = command.EXIT["wall"]
        else:
            result["parts"] = {}
            with session.deadline(work_s):
                session.open(copy)
                try:
                    measure(
                        rec,
                        session,
                        args.column,
                        result["parts"],
                        clock=clock,
                        sleep=sleep,
                    )
                except ProbeStopped as error:
                    log("probe_stopped", {"error": str(error)})
                    result["stopped"] = str(error)
                    code = command.EXIT["session"]
    except Exception as error:  # noqa: BLE001 - a deadline or a session error, logged
        log("probe_error", command.error_record(error))
        result["error"] = command.error_record(error)
        code = command.EXIT["session"]
    finally:
        try:
            if session.case is not None:
                session.close()  # without a save
                log("closed", {"saved": False})
        except Exception as error:  # noqa: BLE001 - the quit follows
            log("close_error", command.error_record(error))
        try:
            session.quit()
            log("quit", {"pid": session.own_pid})
        except SessionError as error:
            log("quit_error", command.error_record(error))
            command.write_hysys_left(
                watchdog.folder,
                {"by": "probe32", "pid": session.own_pid, "error": str(error)},
            )
            watchdog.gate.keep_marker(
                "the probe's own HYSYS could not be ended: see hysys_left.json"
            )
            code = command.EXIT["hysys_left"]
    return code


def main(argv: Sequence[str] | None = None, *, hooks: Hooks | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    args = parse(argv)
    try:
        return run_probe(args, argv, hooks)
    except command.Refused as error:
        print(str(error), file=sys.stderr)
        return command.EXIT["refused"]


if __name__ == "__main__":
    sys.exit(main())
