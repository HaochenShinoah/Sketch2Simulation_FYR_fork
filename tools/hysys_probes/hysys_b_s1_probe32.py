"""Probe 32 (stream B-S1; H2 of its note): the read of a column's condenser and reboiler
pressure drop, ``VesselPressureDropValue``.

Amendment 12, 12.2, item 1: every value line of the door's write log carries its
read-back, and part P4 passes only when each reads true. Task 6's round 0 wrote seq 25 and
26, the condenser's and the reboiler's ``VesselPressureDropValue`` (a put in kPa; registry
``condenser.VesselPressureDropValue.put``, ``reboiler.VesselPressureDropValue.put``), and
they have no read-back, because the registry holds no read of that member.

The probe copies D0's completed case (``--case``) into its own run folder and opens only
the copy. On the column that ``--column`` names (its HYSYS name in the case) it takes the
condenser and then the reboiler, reached as the door reaches them
(``spec_loop.status.make_lookup``, the words ``condenser`` and ``reboiler``), and:

1. reads ``VesselPressureDropValue`` (get), ``VesselPressureDrop.GetValue("kPa")`` and
   ``VesselPressureDrop.Value``; the part's first value is the first of the first two
   reads that gives a number (both read in kPa);
2. writes another value as the door writes it: the solver held, the part looked up, the
   put, a get under the hold, the release, the wait until ``Solver.IsSolving`` reads
   false, the column flowsheet's ``CfsConverged``, the part looked up again (as the door's
   read-back looks its object up), the three reads;
3. writes 0.0 kPa the same way (the door's value of seq 25 and 26);
4. writes the first value back the same way, when there is one.

A write counts (``made``) only when its put and the release returned and the solve
settled; only a counted write's reads are judged (``reads_back``). A read is verified when
at least two different values were written and counted and every one of them reads back
through it (``writer.same_value``): 0.0 alone reads back in any unit.

Each call's value, error and time go to ``probe32_log.jsonl`` in the run folder; the calls
and the verdicts go to ``probe32_result.json`` there and, once the gate is passed, to
``tools/hysys_probes/results/probe32_<stamp>.jsonl``. The copy is closed without a save.
No model call; nothing of the case enters a prompt. The file is frozen once run.

The light gate (``RULES.md`` section 5) is the spec loop command's own
(``sketch2sim.optim.spec_loop.__main__``): its ``Gate`` (the marker made exclusively, no
other marker in its folder, the protected cases' SHA-256 before and after, hashed and
never opened) and its ``Watchdog`` (the wall deadline: it kills only the session's own
AspenHysys.exe, by its PID and start time, writes what may be left to
``hysys_left.json`` and keeps the marker then). HYSYS starts through ``HysysSession``,
whose own start timer is set to the wall deadline: a start still pending then has no
process identity, and the watchdog records it as left. The probe quits its HYSYS whatever
happened after the start was tried; a quit that failed, and a start that failed before
its process was identified (the session's record ``start_failed`` without a PID), keep
the marker and name what may be left in ``hysys_left.json`` (exit 9).

Usage (one command line):

    python tools/hysys_probes/hysys_b_s1_probe32.py --case <completed.hsc>
        --column "<the column's HYSYS name>"
        --run-folder <main checkout>/runs/new_probe32_<stamp>
        --marker <main checkout>/logs/notes_B/HYSYS_IN_USE_B-S1.md
        --account <account> --deadline-min 15

Exit codes, the spec loop command's (``EXIT``): 0 the probe ran to its end with at least
one part reached (whatever it found), 2 refused before HYSYS, 3 the start refused, 4 a
session error, 5 a protected hash changed, 8 an error or no part reached, 9 a HYSYS may
be left, 11 the wall deadline or too little time left after the start.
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
from sketch2sim.optim.hysys.session import StartRefused  # noqa: E402
from sketch2sim.optim.run_folder import RunFolder  # noqa: E402
from sketch2sim.optim.spec_loop import __main__ as command  # noqa: E402
from sketch2sim.optim.spec_loop.status import make_lookup  # noqa: E402
from sketch2sim.optim.spec_loop.writer import same_value  # noqa: E402

PROBE = "P32"
STREAM = "B-S1"
RUN_PREFIX = "new_probe32_"
MEMBER = "VesselPressureDropValue"
VARIABLE = "VesselPressureDrop"
UNIT = "kPa"
READS = (f"{MEMBER}.get", f"{VARIABLE}.GetValue('{UNIT}')", f"{VARIABLE}.Value")
FIRST_VALUE_READS = READS[:2]
"""The reads that give a part's first value, in this order: both read in kPa. ``Value``
reads in HYSYS's internal unit, which the probe does not assume."""
PARTS = (("condenser", "Condenser"), ("reboiler", "Reboiler"))
DOOR_VALUE_KPA = 0.0
"""The value of seq 25 and 26 (the rows ``CONDENSER-DP`` and ``REBOILER-DP``)."""
OTHER_VALUES_KPA = (5.0, 7.0)
"""The other value written: 5 kPa, or 7 kPa when the part reads 5 kPa first."""
MIN_VALUES = 2
"""A read is verified only over at least this many different values written and counted."""
SETTLE_S = 120.0
"""The wait for ``IsSolving`` false after a release (the door's release deadline)."""
SETTLE_POLL_S = 0.25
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
    """Whether a call's error says HYSYS is gone: its HRESULT, or the scode of its
    excepinfo (a DISP_E_EXCEPTION that carries one of :data:`SERVER_GONE`)."""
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


@dataclass
class SessionEvents:
    """The log handed to the session: every record goes on to the probe's log, and the
    session's ``start_failed`` records are kept, to tell whether a HYSYS may be left."""

    log: Callable[[str, Mapping[str, Any]], None]
    start_failed: list[dict[str, Any]] = field(default_factory=list)

    def __call__(self, event: str, record: Mapping[str, Any] | None = None) -> None:
        if event == "start_failed":
            self.start_failed.append(dict(record or {}))
        self.log(event, dict(record or {}))


def _reads(rec: Recorder, part: str, obj: Any, when: str) -> dict[str, Any]:
    out = {}
    for what, fn in zip(
        READS,
        (
            lambda: getattr(obj, MEMBER),
            lambda: getattr(obj, VARIABLE).GetValue(UNIT),
            lambda: getattr(obj, VARIABLE).Value,
        ),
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


def write_as_the_door(
    rec: Recorder,
    session: Any,
    lookup: Callable[[str, str], Any],
    word: str,
    name: str,
    column: str,
    target: float,
    *,
    clock: Callable[[], float],
    sleep: Callable[[float], None],
) -> dict[str, Any]:
    """The solver held, the part looked up, the put, a get under the hold, the release,
    the wait, ``CfsConverged``, the part looked up again, the reads. The write counts
    (``made``) when its put and the release returned and the solve settled; only then are
    its reads judged (``reads_back``; null otherwise)."""
    _, held = rec.call(word, "hold", session.hold)
    obj, found = rec.call(
        word, f"lookup({word!r}, {name!r}) for the put", lambda: lookup(word, name)
    )
    put = under_ok = False
    under = None
    if found:
        _, put = rec.call(
            word, f"{MEMBER}.put {target}", lambda: setattr(obj, MEMBER, target)
        )
        under, under_ok = rec.call(
            word, f"under the hold: {MEMBER}.get", lambda: getattr(obj, MEMBER)
        )
    _, released = rec.call(word, "release", session.release)
    settle = _wait_idle(rec, session, word, clock=clock, sleep=sleep)
    converged, converged_ok = rec.call(
        word,
        "after the settle: column_flowsheet.CfsConverged",
        lambda: lookup("column_flowsheet", column).CfsConverged,
    )
    again, found_again = rec.call(
        word,
        f"lookup({word!r}, {name!r}) after the release",
        lambda: lookup(word, name),
    )
    after = (
        _reads(rec, word, again, f"after {target} {UNIT}")
        if found_again
        else {what: {"ok": False, "value": None} for what in READS}
    )
    made = bool(put and released and settle["idle"])
    return {
        "target": target,
        "held": held,
        "put": put,
        "under_hold": {"ok": under_ok, "value": jsonable(under) if under_ok else None},
        "released": released,
        "settle": settle,
        "converged": {
            "ok": converged_ok,
            "value": jsonable(converged) if converged_ok else None,
        },
        "found_again": found_again,
        "after": after,
        "made": made,
        "reads_back": {
            what: (
                bool(
                    r["ok"] and is_number(r["value"]) and same_value(target, r["value"])
                )
                if made
                else None
            )
            for what, r in after.items()
        },
    }


def first_value(
    first: Mapping[str, Mapping[str, Any]],
) -> tuple[float | None, str | None]:
    """The part's value before the probe: the first of :data:`FIRST_VALUE_READS` that
    gave a number, and that read's name; (None, None) when neither did."""
    for what in FIRST_VALUE_READS:
        read = first.get(what) or {}
        if read.get("ok") and is_number(read.get("value")):
            return float(read["value"]), what
    return None, None


def verdicts(writes: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """The counted writes, their different values, and the reads verified over them."""
    made = [w for w in writes if w["made"]]
    values: list[float] = []
    for write in made:
        if not any(same_value(write["target"], v) for v in values):
            values.append(write["target"])
    enough = len(values) >= MIN_VALUES
    return {
        "writes_made": len(made),
        "values_made": values,
        "verified_reads": [
            what
            for what in READS
            if enough and all(w["reads_back"][what] for w in made)
        ],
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
    """Each part's reads and writes, filled into ``found`` as they are made: a part that
    HYSYS left before its end stays recorded with ``complete`` false and no verdicts."""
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
        v0, v0_from = first_value(first)
        other = (
            OTHER_VALUES_KPA[1]
            if v0 is not None and same_value(OTHER_VALUES_KPA[0], v0)
            else OTHER_VALUES_KPA[0]
        )
        writes: list[dict[str, Any]] = []
        part = found[word] = {
            "name": name,
            "reached": True,
            "complete": False,
            "before": first,
            "first_value": {"value": v0, "from": v0_from},
            "writes": writes,
        }
        for target in (other, DOOR_VALUE_KPA, *(() if v0 is None else (v0,))):
            writes.append(
                write_as_the_door(
                    rec,
                    session,
                    lookup,
                    word,
                    name,
                    column,
                    target,
                    clock=clock,
                    sleep=sleep,
                )
            )
        restore = writes[2] if v0 is not None else None
        part.update(
            verdicts(writes),
            # null when no first value was there to write back
            restored=(
                None
                if restore is None
                else bool(restore["made"] and any(restore["reads_back"].values()))
            ),
            complete=True,
        )
    return found


def marker_text(
    args: argparse.Namespace, argv: Sequence[str], utc: str, folder: Path
) -> str:
    stream = command.marker_stream(args.marker)
    return "\n".join(
        [
            f"# HYSYS in use: {stream}, probe 32 (the condenser's and the reboiler's pressure-drop read)",
            "",
            f"- stream: {stream}",
            f"- account: {args.account}",
            f"- command: python tools/hysys_probes/hysys_b_s1_probe32.py {' '.join(argv)}",
            f"- start (UTC): {utc}",
            f"- deadline: {args.deadline_min} min",
            f"- run folder: {folder}",
            "",
        ]
    )


def parse(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=__doc__.split("\n", 1)[0],
        epilog="Exit codes: 0 ran to its end, 2 refused before HYSYS, 3 start refused, "
        "4 session error, 5 a protected hash changed, 8 an error or no part reached, "
        "9 a HYSYS may be left, 11 the wall deadline.",
    )
    parser.add_argument("--case", type=Path, required=True, help="D0's completed.hsc")
    parser.add_argument(
        "--column", required=True, help="the column's HYSYS name in the case"
    )
    parser.add_argument(
        "--run-folder",
        type=Path,
        required=True,
        help=f"<main checkout>/runs/{RUN_PREFIX}<stamp>, a new folder",
    )
    parser.add_argument(
        "--marker",
        type=Path,
        required=True,
        help=f"<main checkout>/logs/notes_B/HYSYS_IN_USE_{STREAM}.md",
    )
    parser.add_argument(
        "--account",
        required=True,
        help="the account the session runs under (RULES.md 5)",
    )
    parser.add_argument(
        "--deadline-min",
        type=float,
        required=True,
        help=f"the wall deadline in minutes, at most {DEADLINE_MAX_MIN:g}",
    )
    return parser.parse_args(argv)


def check_inputs(
    args: argparse.Namespace, protected_dir: Path, protected: Mapping[str, str]
) -> None:
    """Refusals before the gate: nothing is written, HYSYS does not start."""
    problems = []
    if not MARKER_NAME.fullmatch(args.marker.name):
        problems.append(f"--marker {args.marker} is not named HYSYS_IN_USE_<stream>.md")
    elif command.marker_stream(args.marker) != STREAM:
        problems.append(
            f"--marker {args.marker.name} names the stream "
            f"{command.marker_stream(args.marker)!r}, not {STREAM}"
        )
    if not args.marker.is_absolute():
        problems.append("--marker must be an absolute path")
    if not args.column.strip():
        problems.append("--column is empty")
    folder = args.run_folder
    if not folder.is_absolute() or folder.parent.name != "runs":
        problems.append(
            f"--run-folder {folder} is not an absolute path in a folder runs"
        )
    if not folder.name.startswith(RUN_PREFIX) or folder.name == RUN_PREFIX:
        problems.append(
            f"--run-folder {folder.name} is not a runs\\{RUN_PREFIX}<stamp> folder"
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
        "format": "b-s1-probe32-2",
        "probe": PROBE,
        "start_utc": start_utc,
        "commit": commit,
        "sketch2sim": sketch2sim.__file__,
        "column": args.column,
    }
    code = command.EXIT["ok"]
    gate: command.Gate | None = None
    gate_passed = False
    text = marker_text(args, argv, start_utc, folder.path)
    try:
        gate = command.Gate(args.marker, protected_dir, protected, log, text)
        with gate:
            gate_passed = True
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
    except command.Refused as error:
        log("refused", {"error": str(error)})
        print(str(error), file=sys.stderr)
        code = command.EXIT["refused"]
    except Exception as error:  # noqa: BLE001 - recorded; the result is still written
        record = command.error_record(error)
        log("probe_failed", record)
        result["error"] = {k: record[k] for k in ("class", "error")}
        code = command.EXIT["error"]
    if gate is not None and gate.changed:
        code = command.EXIT["hash_after"]
    result["calls"] = rec.calls
    result["exit"] = code
    (folder.path / "probe32_result.json").write_text(
        json.dumps(result, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    if gate_passed:  # a refusal at the gate writes nothing outside the run folder
        results_dir.mkdir(parents=True, exist_ok=True)
        with open(
            results_dir / f"probe32_{stamp}.jsonl", "w", encoding="utf-8", newline="\n"
        ) as out:
            for line in rec.calls:
                out.write(json.dumps(line) + "\n")
            out.write(
                json.dumps({k: v for k, v in result.items() if k != "calls"}) + "\n"
            )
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
    """Start HYSYS, do the work, and always close and quit; what may be left outranks
    the work's code (exit 9)."""
    events = SessionEvents(log)
    wall_s = args.deadline_min * 60.0
    session = (
        hooks.session_factory(events)
        if hooks
        else HysysSession(log=events, start_timeout_s=wall_s)
    )
    # The session's own start timer never acts before the wall deadline: a start still
    # pending then has no process identity, and the watchdog records it as left and
    # keeps the marker (the review of probe 32, finding 1)
    session.start_timeout_s = max(float(session.start_timeout_s), wall_s)
    log("session", {"start_timeout_s": session.start_timeout_s, "wall_s": wall_s})
    watchdog.session = session
    result["parts"] = {}
    code = command.EXIT["ok"]
    try:
        watchdog.starting = True
        try:
            session.start()
        except StartRefused as error:
            log("start_refused", {"reason": str(error)})
            code = command.EXIT["start_refused"]
        except Exception as error:  # noqa: BLE001 - a start timeout, a session error
            log("start_error", command.error_record(error))
            code = command.EXIT["session"]
        finally:
            watchdog.starting = False
        if code == command.EXIT["ok"]:
            log("started", {"pid": session.own_pid, "started": session.own_started})
            code = _work(args, copy, rec, result, watchdog, session, log, clock, sleep)
    finally:
        code = _end(session, watchdog, events, log, code)
    return code


def _work(
    args: argparse.Namespace,
    copy: Path,
    rec: Recorder,
    result: dict[str, Any],
    watchdog: Any,
    session: Any,
    log: Callable[[str, Mapping[str, Any]], None],
    clock: Callable[[], float],
    sleep: Callable[[float], None],
) -> int:
    """Open the copy and measure under the session's own deadline: the time the wall
    deadline leaves after the start, less the end's reserve, so that the session ends its
    own HYSYS before the wall does."""
    wall_left = watchdog.remaining()
    work_s = wall_left - END_RESERVE_S
    log("work", {"work_s": round(work_s, 3), "wall_left_s": round(wall_left, 3)})
    if work_s < MIN_WORK_S:
        log("no_time_left", {"work_s": round(work_s, 3)})
        return command.EXIT["wall"]
    code = command.EXIT["ok"]
    try:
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
        record = command.error_record(error)
        log("probe_error", record)
        result["error"] = {k: record[k] for k in ("class", "error")}
        return command.EXIT["session"]
    if code == command.EXIT["ok"] and not any(
        part.get("reached") for part in result["parts"].values()
    ):
        log("no_part_reached", {"column": args.column})
        return command.EXIT["error"]
    return code


def _end(
    session: Any,
    watchdog: Any,
    events: SessionEvents,
    log: Callable[[str, Mapping[str, Any]], None],
    code: int,
) -> int:
    """Close the copy without a save and quit. A quit that failed, and a start that failed
    before its process was identified, keep the marker and go to ``hysys_left.json``."""
    left: list[dict[str, Any]] = []
    try:
        if session.case is not None:
            session.close()  # without a save
            log("closed", {"saved": False})
    except Exception as error:  # noqa: BLE001 - the quit follows
        log("close_error", command.error_record(error))
    pid = getattr(session, "own_pid", None)
    started = getattr(session, "own_started", None)
    try:
        session.quit()
        log("quit", {"pid": pid})
    except Exception as error:  # noqa: BLE001 - outranks the probe's code
        log("quit_failed", command.error_record(error))
        left.append(
            {
                "by": "quit",
                "pid": getattr(session, "own_pid", pid),
                "started": getattr(session, "own_started", started),
                "error": f"{type(error).__name__}: {error}",
            }
        )
    for record in events.start_failed:
        if record.get("pid") is None:
            left.append(
                {
                    "by": "start",
                    "what": "the start failed before its own process was identified: "
                    "a HYSYS it started may run, not ended",
                    "record": record,
                }
            )
    if not left:
        return code
    watchdog.gate.keep_marker("the probe's HYSYS may be left: see hysys_left.json")
    try:
        command.write_hysys_left(watchdog.folder, {"by": "probe32", "left": left})
    except OSError as error:
        log("hysys_left_not_written", {"error": str(error), "left": left})
    return command.EXIT["hysys_left"]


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
