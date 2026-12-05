"""Probe 34 (stream B-S1; amendment 109, 109.4, items 2 to 5; the panel's N9): the
closed loop after single bed writes on HYSYS, about nine releases, no model call.

From the checkpoint of part ``recycle:RCY-2`` of a try (``--checkpoint``, inside the
try's run folder ``--try-folder``), each arm from a fresh reopen of its own copy, with
the loop read after every release:

- arm ``0``: a release with no write;
- arm ``A``: the first bed at twice its start length, then the start length written
  back;
- arm ``B``: the first bed at the square root of two times its start length, in one
  write;
- arm ``C``: the first bed to the same length in four writes of an eighth of a doubling;
- arm ``D``: the second bed at twice its start length, alone.

How it is read (109.4, item 3; the probe only records): arm 0 falls, the reopen itself
is the matter and nothing else is read; A falls and B holds, the size of the move; B
falls and C holds, the path; B and C both fall, the end state; D falls, the second bed's
trials matter; arm A's write-back says whether a fallen loop comes back.

The code is a build's (``--code``: the build for the try, or the last build with a
clean entry, amendment 111, 111.4, item 1); this file gives only the probe. The
case's objects come from the try's own records, as the stage builds them: D0's record
(``stage.find_d0_record``), the fork's record (``stage.fork_record``), the answer sheet
and the reactions file of the try's command line (``run_case_command.json``, read
against ``--code``), ``case.case_from_d0``, R-S1's steps (``stage.r_s1_steps``) and the
long order's plan (``stage.long_order_plan``: its Recycles). The beds are R-S1's
``reactor_beds`` of the one reactor, in flow order. Each bed's start length is read from
the case at its arm's start; the code holds no value of the case. The try's folder is
read and never written.

Each arm runs in one block of the door (``writer.Door``, as the stage makes it, with the
door's release deadline of the column's trays), as the reaction step makes a trial: the
solver held (``block.hold``), ``pfr.TubeLengthValue.put`` and its get, the release
(``block.release``: its settle seconds), then the loop read that the stage asks for
after each release inside a call of ``reaction`` (``after_release``:
``column_step.column_state`` and ``stage.recycle_reads``), which the door logs as
``block_after_release`` with the seconds the read took. Where the build's door makes no
such read (a build before B-S1's landing, as 69fe5de), the probe makes the same read
itself as soon as the release returns, timed the same way, and logs it as
``probe_after_release`` (amendment 111, 111.4, item 1); each arm's ``reads_by`` says
which. At the arm's start, after the
open's solve has settled (``block.wait_idle``), the same read is made once with no
release before it. A loop is whole where the column reads converged and every Recycle of
the plan reads ``converged`` and not ignored (as part ``reaction_closed`` reads it); it
is left open (None) where any of these was not read. An arm that ends early (a call or
a release that raises, a release past its deadline, HYSYS gone) keeps what it recorded,
with its error's class on the line of the release it ended, and the next arm starts
from a fresh reopen: where the arm left no HYSYS (a deadline's kill ended it) or one
that is gone, the session's own process is ended and HYSYS started again first. Each
arm runs under its own deadline of the session, the wall's time left less the end's
reserve.

The record: ``probe34_log.jsonl`` (every event, the door's included),
``probe34_result.json`` (each arm with its lengths and reads) and
``probe34_lines.jsonl``, one line per release with the arm, the write (the bed by its
place, ``first`` or ``second``, and the move in doublings), the settle seconds, the loop
read reduced to the column's ``converged`` and ``active_pair`` and each Recycle's id,
state and ``ignored``, the read's seconds, whether the loop is whole, whether the write
read back as written (``write_taken``) and the class of an error that ended the arm: no
length and no HYSYS name, for the note. All in the probe's own run folder
(``--run-folder``, a new folder ``runs\\new_probe34_<stamp>``); nothing of it is
committed. Each copy is closed without a save.

The light gate (``RULES.md`` section 5) is the spec loop command's own, as in probes 32
and 33: its ``Gate`` (the marker made exclusively, the protected cases' SHA-256 before
and after) and its ``Watchdog`` (the wall deadline: it ends only the session's own
AspenHysys.exe). HYSYS starts through ``HysysSession``; the probe quits it whatever
happened after the start was tried; a quit that failed keeps the marker and names what
may be left in ``hysys_left.json`` (exit 9).

Usage (one command line, from any folder):

    python tools/hysys_probes/hysys_b_s1_probe34.py --code C:\\work\\wt_b_runs
        --try-folder <main checkout>\\runs\\<the try's folder>
        --checkpoint <the try's folder>\\loop\\<run>\\checkpoints\\recycle_RCY-2.hsc
        --run-folder <main checkout>\\runs\\new_probe34_<stamp>
        --marker <main checkout>\\logs\\notes_B\\HYSYS_IN_USE_B-S1.md
        --account <account> --deadline-min 30

``--plan-only`` loads the case's objects and prints the plan (the counts, the Recycles'
ids, the arms' moves), with no gate and no HYSYS.

Exit codes, the spec loop command's (``EXIT``): 0 every arm was tried (whatever it
found, an arm that ended early included), 2 refused before HYSYS (the try's answers or
reactions file under ``--code`` not the one the try read, by its SHA-256 in
``run_case_command.json``, among others), 3 a start refused (the first, or one after an
arm that ended HYSYS), 4 a session error (a start that failed, a process that could
not be ended), 5 a protected hash changed, 8 an error, 9 a HYSYS may be left, 11 the
wall deadline, or too little time left before an arm."""

from __future__ import annotations

import argparse
import hashlib
import importlib
import inspect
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
from pathlib import Path
from types import SimpleNamespace
from typing import Any

HERE = Path(__file__).resolve()
PROBE = "P34"
STREAM = "B-S1"
RUN_PREFIX = "new_probe34_"
PART = "probe34"
STEP = "reaction"
"""The block's label: the step whose calls the stage reads the loop after."""
ARMS: tuple[tuple[str, tuple[tuple[str | None, float | None], ...]], ...] = (
    ("0", ((None, None),)),
    ("A", (("first", 1.0), ("first", 0.0))),
    ("B", (("first", 0.5),)),
    ("C", (("first", 0.125), ("first", 0.25), ("first", 0.375), ("first", 0.5))),
    ("D", (("second", 1.0),)),
)
"""Each arm's releases in order: the bed by its place in flow order and its length in
doublings from that bed's length at the arm's start (``None``: a release with no
write). 109.4, item 2."""
CONVERGED = "converged"
"""R-S1's word for a converged Recycle (``recycle_step.STATES``)."""
END_RESERVE_S = 240.0
"""Kept from the wall deadline for the close and the quit (as probe 33)."""
MIN_WORK_S = 60.0
DEADLINE_MAX_MIN = 30.0
"""``RULES.md`` section 5: probes 30 min unless the brief says otherwise."""
MARKER_NAME = re.compile(r"HYSYS_IN_USE_[A-Za-z0-9][A-Za-z0-9_.-]*\.md")
SERVER_GONE = frozenset({-2147023170, -2147023174, -2147417848})
"""RPC_S_CALL_FAILED, RPC_S_SERVER_UNAVAILABLE, RPC_E_DISCONNECTED: HYSYS is gone."""


class Refused(RuntimeError):
    """Refused before HYSYS starts: nothing is written outside the run folder."""


def load_code(code: Path) -> SimpleNamespace:
    """The build's modules, imported from the checkout ``code`` (refused where Python
    takes ``sketch2sim`` from elsewhere)."""
    root = code.resolve()
    if not (root / "sketch2sim" / "__init__.py").is_file():
        raise Refused(f"--code {code} holds no sketch2sim")
    if "sketch2sim" in sys.modules:
        raise Refused("sketch2sim was imported before --code was read")
    sys.path.insert(0, str(root))
    names = {
        "sketch2sim": "sketch2sim",
        "hysys": "sketch2sim.optim.hysys",
        "session_mod": "sketch2sim.optim.hysys.session",
        "com_facts": "sketch2sim.optim.hysys.com_facts",
        "run_folder": "sketch2sim.optim.run_folder",
        "command": "sketch2sim.optim.spec_loop.__main__",
        "stage": "sketch2sim.optim.spec_loop.stage",
        "case_mod": "sketch2sim.optim.spec_loop.case",
        "answers": "sketch2sim.optim.spec_loop.answers",
        "column_step": "sketch2sim.optim.spec_loop.column_step",
        "status": "sketch2sim.optim.spec_loop.status",
        "templates": "sketch2sim.optim.spec_loop.templates",
        "writer": "sketch2sim.optim.spec_loop.writer",
    }
    mods = SimpleNamespace(**{k: importlib.import_module(v) for k, v in names.items()})
    taken = Path(mods.sketch2sim.__file__).resolve().parents[1]
    if taken != root:
        raise Refused(f"sketch2sim was taken from {taken}, not from --code {root}")
    return mods


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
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


def checkout_status(folder: Path) -> str | None:
    """``git status --porcelain`` of the checkout; None where it cannot be read."""
    try:
        return subprocess.run(
            ["git", "-C", str(folder), "status", "--porcelain"],
            capture_output=True,
            text=True,
            timeout=60,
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
    if isinstance(value, Mapping):
        return {str(k): jsonable(v) for k, v in value.items()}
    return f"<{type(value).__name__}>"


def server_gone(error: BaseException) -> bool:
    """Whether an error says HYSYS is gone: its HRESULT, or the scode of its excepinfo;
    also along the chain of causes (a door error raised from a COM error)."""
    seen: set[int] = set()
    current: BaseException | None = error
    while current is not None and id(current) not in seen:
        seen.add(id(current))
        hresult = getattr(current, "hresult", None)
        args = getattr(current, "args", ())
        if hresult is None and args and isinstance(args[0], int):
            hresult = args[0]
        info = args[2] if len(args) > 2 and isinstance(args[2], tuple) else ()
        scode = info[5] if len(info) > 5 else None
        if hresult in SERVER_GONE or scode in SERVER_GONE:
            return True
        current = current.__cause__ or current.__context__
    return False


def _flag(argv: Sequence[str], name: str) -> str:
    if name not in argv or argv.index(name) + 1 >= len(argv):
        raise Refused(f"the try's command line holds no {name}")
    return str(argv[argv.index(name) + 1])


def case_objects(mods: SimpleNamespace, args: argparse.Namespace) -> SimpleNamespace:
    """The try's case objects, built as the stage builds them (read only)."""
    stage = mods.stage
    folder_path = args.try_folder
    command_line = folder_path / "run_case_command.json"
    try:
        ran = json.loads(command_line.read_text(encoding="utf-8"))
        argv, inputs = ran["argv"], ran.get("inputs") or {}
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        raise Refused(f"{command_line} is not readable: {error}") from error

    def against_code(value: str) -> Path:
        path = Path(value)
        return path if path.is_absolute() else args.code / path

    answers_path = against_code(_flag(argv, "--answers"))
    reactions_path = against_code(_flag(argv, "--reactions"))
    for key, path in (("answers", answers_path), ("reactions", reactions_path)):
        recorded = (inputs.get(key) or {}).get("sha256")
        if not recorded or not path.is_file() or sha256_file(path) != recorded:
            raise Refused(f"the {key} file under --code is not the one the try read")
    folder = mods.run_folder.RunFolder(folder_path.parent, folder_path.name)
    _, record = stage.find_d0_record(folder)
    sheet = mods.answers.load_answers(answers_path)
    build, view = stage.fork_record(folder, record, sheet)
    case = mods.case_mod.case_from_d0(record, build, sheet, unit_view=view)
    if case.column is None:
        raise Refused("D0's record holds no column")
    deps = stage.LoopDeps(
        session_factory=lambda log: None,
        image=Path(_flag(argv, "--image")),
        settings=Path("-"),
        reactions=reactions_path,
    )
    reaction_mod, recycle_mod = stage.r_s1_steps(deps, record)
    if reaction_mod is None or recycle_mod is None:
        raise Refused("the record needs R-S1's reaction and Recycle steps")
    plan = stage.long_order_plan(record, deps, reaction_mod, recycle_mod)
    reactors = reaction_mod.reactor_beds(record)
    if len(reactors) != 1:
        raise Refused(f"the record holds {len(reactors)} reactors, not one")
    beds = [bed.name for bed in next(iter(reactors.values()))]
    if len(beds) < 2:
        raise Refused(f"the reactor holds {len(beds)} beds, not two or more")
    if not plan.places:
        raise Refused("the long order's plan holds no Recycle")
    states = getattr(recycle_mod, "STATES", {})
    if CONVERGED not in states.values():
        raise Refused(f"R-S1's Recycle states hold no {CONVERGED!r}")
    trays = (record.get("columns") or {}).get(case.column_label, {}).get("trays")
    return SimpleNamespace(
        case=case,
        places=plan.places,
        states=states,
        beds={"first": beds[0], "second": beds[1]},
        trays=int(trays or 0),
    )


def loop_reader(
    mods: SimpleNamespace, lookup: Any, objects: SimpleNamespace
) -> Callable[[], dict[str, Any]]:
    """The stage's read after a release inside a call of ``reaction``: the column's
    state and each Recycle's, as the pass tests read them; reads only."""
    case = objects.case

    def read() -> dict[str, Any]:
        return {
            "column": mods.column_step.column_state(lookup, case),
            "recycles": mods.stage.recycle_reads(
                lookup, objects.places, objects.states
            ),
        }

    return read


def read_after(
    read: Callable[[], Mapping[str, Any]], clock: Callable[[], float]
) -> dict[str, Any]:
    """The read after a release where the build's door makes none (amendment 111,
    111.4, item 1): the same reads, timed as the door times them; a read that raises
    gives its error, as the door logs it."""
    begun = clock()
    out: dict[str, Any] = {}
    try:
        out.update(read())
    except Exception as error:  # noqa: BLE001 - reads only, recorded
        out["error"] = f"{type(error).__name__}: {error}"
    out["seconds"] = round(clock() - begun, 3)
    return out


def reduced(loop: Mapping[str, Any] | None) -> dict[str, Any]:
    """A loop read for the note: the column's ``converged`` and ``active_pair``, each
    Recycle's id, state and ``ignored``, and whether the loop is whole (the column
    converged and every Recycle converged and not ignored, as part ``reaction_closed``
    reads it); ``whole`` None where any of these was not read. No HYSYS name, no
    value."""
    column = (loop or {}).get("column")
    listed = (loop or {}).get("recycles")
    if not isinstance(column, Mapping) or not isinstance(listed, list) or not listed:
        return {"column": None, "recycles": None, "whole": None}
    recycles = [
        {
            "recycle": r.get("recycle"),
            "state": r.get("state"),
            "ignored": r.get("ignored"),
        }
        for r in listed
    ]
    parts = [column.get("converged")] + [
        x for r in recycles for x in (r["state"], r["ignored"])
    ]
    whole = (
        None
        if any(x is None for x in parts)
        else column.get("converged") is True
        and all(r["state"] == CONVERGED and r["ignored"] is False for r in recycles)
    )
    return {
        "column": {
            "converged": column.get("converged"),
            "active_pair": column.get("active_pair"),
        },
        "recycles": recycles,
        "whole": whole,
    }


def run_arm(
    mods: SimpleNamespace,
    session: Any,
    objects: SimpleNamespace,
    folder: Path,
    arm: str,
    steps: Sequence[tuple[str | None, float | None]],
    index: int,
    log: Callable[[str, Mapping[str, Any]], None],
    clock: Callable[[], float],
    found: dict[str, Any],
) -> None:
    """One arm on a fresh copy, filled into ``found`` as it goes (its caller holds it
    before the arm starts): open, read, the arm's releases each with its loop read. A
    call or a release that raises ends the arm: its error goes into ``found``
    (``error``, and ``gone`` where it says that HYSYS is gone), and its class onto the
    line of the release it ended; the caller then starts the next arm."""
    releases: list[dict[str, Any]] = found.setdefault("releases", [])
    try:
        copy = folder / f"arm_{arm}.hsc"
        shutil.copyfile(objects.checkpoint, copy)
        found["copy_sha256"] = sha256_file(copy)
        if found["copy_sha256"] != objects.checkpoint_sha256:
            raise ValueError("the copy differs from the checkpoint")
        session.open(copy)
        found["opened"] = True
        lookup = mods.status.make_lookup(session)
        reads: dict[int, dict[str, Any]] = {}

        def door_log(event: str, record: Mapping[str, Any]) -> None:
            log(event, {"arm": arm, **record})
            if event == "block_after_release" and isinstance(record.get("hold"), int):
                reads[int(record["hold"])] = dict(record)

        out = folder / f"arm_{arm}"
        out.mkdir()
        door = mods.writer.Door(
            session,
            lookup,
            out,
            registry=objects.registry,
            defaults=objects.defaults,
            log=door_log,
            release_deadline_s=objects.release_s,
            tee_products=mods.stage.tee_products(objects.case),
        )
        read = loop_reader(mods, lookup, objects)
        by_door = "after_release" in inspect.signature(door.block).parameters
        found["reads_by"] = "door" if by_door else "probe"
        reads_kw = {"after_release": read} if by_door else {}
        with door.block(
            STEP, part=PART, round_=index, by=f"{PART}:{arm}", **reads_kw
        ) as block:
            found["settle_at_open"] = jsonable(block.wait_idle())
            begun = clock()
            start = read()
            found["start"] = {
                "loop": jsonable(start),
                "seconds": round(clock() - begun, 3),
            }
            flowsheet = block.call(
                "simulation_case.Flowsheet.get", lambda: session.case.Flowsheet, {}
            )
            ops = {
                place: block.call(
                    "flowsheet.Operations.Item.get",
                    lambda n=name: flowsheet.Operations.Item(n),
                    {"name": name},
                )
                for place, name in objects.beds.items()
            }
            lengths: dict[str, float] = {}
            for place, op in ops.items():
                value = block.call(
                    "pfr.TubeLengthValue.get",
                    lambda o=op: o.TubeLengthValue,
                    {"name": objects.beds[place]},
                )
                length = float(value)
                if not math.isfinite(length) or length <= 0:
                    raise ValueError(f"the {place} bed's length reads {value!r}")
                lengths[place] = length
            found["lengths_m"] = dict(lengths)
            for number, (place, doublings) in enumerate(steps, 1):
                line: dict[str, Any] = {"arm": arm, "release": number, "write": None}
                releases.append(line)
                hold = block.hold()
                if place is not None and doublings is not None:
                    name, op = objects.beds[place], ops[place]
                    to = lengths[place] * 2.0**doublings
                    line["write"] = {"bed": place, "doublings": doublings}
                    line["length_m"] = to
                    block.call(
                        "pfr.TubeLengthValue.put",
                        lambda o=op, v=to: setattr(o, "TubeLengthValue", v),
                        {
                            "value": to,
                            "unit": "m",
                            "source": "rule",
                            "ref": f"{PART}_arm_{arm}",
                            "name": name,
                        },
                    )
                    back = block.call(
                        "pfr.TubeLengthValue.get",
                        lambda o=op: o.TubeLengthValue,
                        {"name": name},
                    )
                    line["read_back_m"] = jsonable(back)
                    line["write_taken"] = isinstance(back, (int, float)) and (
                        math.isclose(float(back), to, rel_tol=1e-6)
                    )
                timing = block.release()
                if by_door:
                    after = reads.get(hold) or {}
                else:
                    after = read_after(read, clock)
                    log(
                        "probe_after_release",
                        {"arm": arm, "hold": hold, **jsonable(after)},
                    )
                line["settle_s"] = timing.get("seconds")
                line["settle_reads"] = timing.get("settle_reads")
                line["read_s"] = after.get("seconds")
                problem = after.get("error")
                line["read_error"] = (
                    str(problem).split(":", 1)[0] if problem else after.get("not_read")
                )
                line["loop"] = jsonable(
                    {k: after.get(k) for k in ("column", "recycles")}
                )
    except Exception as error:  # noqa: BLE001 - recorded; the caller goes on
        found["error"] = {
            k: v
            for k, v in mods.command.error_record(error).items()
            if k in ("class", "error")
        }
        found["gone"] = server_gone(error)
        if releases and "settle_s" not in releases[-1]:
            releases[-1]["error_class"] = type(error).__name__


def summary(found: Mapping[str, Any]) -> dict[str, Any]:
    """An arm's reading: the loop whole at its start, the first release after which it
    reads not whole (``fell_at``), and whole after its last release."""
    start = reduced((found.get("start") or {}).get("loop"))
    lines = [reduced(r.get("loop")) for r in found.get("releases") or []]
    fell = next((i for i, r in enumerate(lines, 1) if r["whole"] is False), None)
    return {
        "whole_at_start": start["whole"],
        "fell_at": fell,
        "whole_at_end": lines[-1]["whole"] if lines else None,
        "unread": sum(1 for r in lines if r["whole"] is None),
        "releases": len(lines),
        "error_class": (found.get("error") or {}).get("class"),
        "reads_by": found.get("reads_by"),
        "complete": "error" not in found and len(lines) == found.get("planned"),
    }


def note_lines(results: Mapping[str, Mapping[str, Any]]) -> list[dict[str, Any]]:
    """One line per release for the note: no length and no HYSYS name."""
    out = []
    for arm, found in results.items():
        start = found.get("start") or {}
        out.append(
            {
                "arm": arm,
                "release": 0,
                "write": "the arm's start, no release",
                "loop": reduced(start.get("loop")),
                "read_s": start.get("seconds"),
            }
        )
        for line in found.get("releases") or []:
            out.append(
                {
                    "arm": arm,
                    "release": line["release"],
                    "write": line.get("write"),
                    "write_taken": line.get("write_taken"),
                    "settle_s": line.get("settle_s"),
                    "loop": reduced(line.get("loop")),
                    "read_s": line.get("read_s"),
                    "read_error": line.get("read_error"),
                    "error_class": line.get("error_class"),
                }
            )
        if found.get("error"):
            out.append(
                {
                    "arm": arm,
                    "release": "end",
                    "write": "the arm ended early",
                    "error_class": (found.get("error") or {}).get("class"),
                    "releases_made": len(found.get("releases") or []),
                    "planned": found.get("planned"),
                }
            )
    return out


def marker_text(
    mods: SimpleNamespace, args: argparse.Namespace, argv: Sequence[str], utc: str
) -> str:
    stream = mods.command.marker_stream(args.marker)
    return "\n".join(
        [
            f"# HYSYS in use: {stream}, probe 34 (the closed loop after bed writes)",
            "",
            f"- stream: {stream}",
            f"- account: {args.account}",
            f"- command: python {HERE.name} {' '.join(argv)}",
            f"- start (UTC): {utc}",
            f"- deadline: {args.deadline_min} min",
            f"- run folder: {args.run_folder}",
            "",
        ]
    )


def parse(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("--code", type=Path, required=True)
    parser.add_argument("--try-folder", type=Path, required=True)
    parser.add_argument("--checkpoint", type=Path, required=True)
    parser.add_argument("--run-folder", type=Path)
    parser.add_argument("--marker", type=Path)
    parser.add_argument("--account")
    parser.add_argument("--deadline-min", type=float)
    parser.add_argument("--plan-only", action="store_true")
    return parser.parse_args(argv)


def check_inputs(args: argparse.Namespace, mods: SimpleNamespace) -> None:
    """Refusals before the gate: nothing is written, HYSYS does not start."""
    problems = []
    try_folder, checkpoint = args.try_folder, args.checkpoint
    if not try_folder.is_absolute() or not try_folder.is_dir():
        problems.append(f"--try-folder {try_folder} is no absolute folder")
    if not checkpoint.is_file() or checkpoint.suffix != ".hsc":
        problems.append(f"--checkpoint {checkpoint} is no .hsc file")
    elif checkpoint.parent.name != "checkpoints" or try_folder.resolve() not in (
        checkpoint.resolve().parents
    ):
        problems.append("--checkpoint is not a checkpoint inside --try-folder")
    if not args.plan_only:
        for flag in ("run_folder", "marker", "account", "deadline_min"):
            if getattr(args, flag) in (None, ""):
                problems.append(f"--{flag.replace('_', '-')} is needed")
    if args.marker is not None:
        if not MARKER_NAME.fullmatch(args.marker.name):
            problems.append(f"--marker {args.marker} is not HYSYS_IN_USE_<stream>.md")
        elif mods.command.marker_stream(args.marker) != STREAM:
            problems.append(f"--marker {args.marker.name} names another stream")
        if not args.marker.is_absolute():
            problems.append("--marker must be an absolute path")
    folder = args.run_folder
    if folder is not None:
        if not folder.is_absolute() or folder.parent.name != "runs":
            problems.append(f"--run-folder {folder} is not absolute in a folder runs")
        if not folder.name.startswith(RUN_PREFIX) or folder.name == RUN_PREFIX:
            problems.append(f"--run-folder {folder.name} is not {RUN_PREFIX}<stamp>")
        if folder.exists():
            problems.append(f"--run-folder {folder} exists: the probe writes a new one")
        if try_folder.resolve() in folder.resolve().parents:
            problems.append("--run-folder lies inside --try-folder, which is read only")
    if args.deadline_min is not None and not (
        0 < args.deadline_min <= DEADLINE_MAX_MIN
    ):
        problems.append(f"--deadline-min must lie in (0, {DEADLINE_MAX_MIN:g}]")
    if not args.plan_only and checkout_status(args.code) != "":
        problems.append("--code's checkout is not clean (git status), or unreadable")
    if problems:
        raise Refused("; ".join(problems))


def plan_text(objects: SimpleNamespace) -> dict[str, Any]:
    return {
        "beds": len(objects.beds),
        "recycles": sorted(objects.places),
        "trays": objects.trays,
        "arms": {
            arm: [None if p is None else {"bed": p, "doublings": d} for p, d in steps]
            for arm, steps in ARMS
        },
        "releases": sum(len(steps) for _, steps in ARMS),
    }


def run_probe(args: argparse.Namespace, argv: Sequence[str]) -> int:
    mods = load_code(args.code)
    command = mods.command
    check_inputs(args, mods)
    objects = case_objects(mods, args)
    if args.plan_only:
        print(json.dumps(plan_text(objects)))
        return command.EXIT["ok"]
    objects.checkpoint = args.checkpoint
    objects.checkpoint_sha256 = sha256_file(args.checkpoint)
    objects.registry = mods.com_facts.load_registry()
    objects.defaults = mods.templates.load_defaults()
    objects.release_s = mods.templates.release_deadline_s(
        objects.trays, objects.defaults
    )
    clock = time.monotonic
    main_checkout = command.main_checkout(HERE.parents[2])
    protected_dir = main_checkout / "tools" / "hysys_probes" / "results"
    start_utc = command.utc()
    folder = mods.run_folder.RunFolder(args.run_folder.parent, args.run_folder.name)
    folder.path.mkdir(parents=True)
    log = command.Log(folder.path / "probe34_log.jsonl", clock=clock)
    commit = checkout_commit(args.code)
    log(
        "start",
        {
            "probe": PROBE,
            "stream": STREAM,
            "sketch2sim": mods.sketch2sim.__file__,
            "commit": commit,
            "argv": list(argv),
            "utc": start_utc,
            "deadline_min": args.deadline_min,
            "release_deadline_s": objects.release_s,
        },
    )
    result: dict[str, Any] = {
        "format": "b-s1-probe34-1",
        "probe": PROBE,
        "start_utc": start_utc,
        "commit": commit,
        "sketch2sim": mods.sketch2sim.__file__,
        "checkpoint": str(args.checkpoint),
        "checkpoint_sha256": objects.checkpoint_sha256,
        "beds": dict(objects.beds),
        "release_deadline_s": objects.release_s,
        "plan": plan_text(objects),
        "arms": {},
    }
    code = command.EXIT["ok"]
    gate = None
    try:
        gate = command.Gate(
            args.marker,
            protected_dir,
            command.PROTECTED,
            log,
            marker_text(mods, args, argv, start_utc),
        )
        with gate:
            watchdog = command.Watchdog(
                args.deadline_min * 60.0,
                folder=folder,
                log=log,
                gate=gate,
                timer=threading.Timer,
                exit_fn=os._exit,
                clock=clock,
            )
            gate.watchdog = watchdog
            watchdog.arm()
            watchdog.stage = PART
            code = _with_session(mods, args, objects, folder, result, watchdog, log)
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
    result["summary"] = {arm: summary(f) for arm, f in result["arms"].items()}
    result["exit"] = code
    (folder.path / "probe34_result.json").write_text(
        json.dumps(jsonable(result), indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    with open(
        folder.path / "probe34_lines.jsonl", "w", encoding="utf-8", newline="\n"
    ) as out:
        for line in note_lines(result["arms"]):
            out.write(json.dumps(jsonable(line)) + "\n")
    log("end", {"exit": code})
    print(json.dumps({"exit": code, "run_folder": str(folder.path)}))
    return code


def _with_session(
    mods: SimpleNamespace,
    args: argparse.Namespace,
    objects: SimpleNamespace,
    folder: Any,
    result: dict[str, Any],
    watchdog: Any,
    log: Callable[[str, Mapping[str, Any]], None],
) -> int:
    """Start HYSYS, try each arm, and always close and quit; what may be left outranks
    the arms' code (exit 9)."""
    command = mods.command
    start_failed: list[dict[str, Any]] = []

    def events(event: str, record: Mapping[str, Any] | None = None) -> None:
        if event == "start_failed":
            start_failed.append(dict(record or {}))
        log(event, dict(record or {}))

    wall_s = args.deadline_min * 60.0
    session = mods.hysys.HysysSession(log=events, start_timeout_s=wall_s)
    session.start_timeout_s = max(float(session.start_timeout_s), wall_s)
    watchdog.session = session
    code = command.EXIT["ok"]
    try:
        code = _start(mods, session, watchdog, log)
        if code == command.EXIT["ok"]:
            code = _arms(mods, session, objects, folder, result, watchdog, log)
    finally:
        code = _end(mods, session, watchdog, start_failed, log, code)
    return code


def _start(
    mods: SimpleNamespace,
    session: Any,
    watchdog: Any,
    log: Callable[[str, Mapping[str, Any]], None],
) -> int:
    """Start the session's HYSYS (the session's own start check first); its code."""
    command = mods.command
    watchdog.starting = True
    try:
        session.start()
    except mods.session_mod.StartRefused as error:
        log("start_refused", {"reason": str(error)})
        return command.EXIT["start_refused"]
    except Exception as error:  # noqa: BLE001 - a start timeout, a session error
        log("start_error", command.error_record(error))
        return command.EXIT["session"]
    finally:
        watchdog.starting = False
    log("started", {"pid": session.own_pid, "started": session.own_started})
    return command.EXIT["ok"]


def _arms(
    mods: SimpleNamespace,
    session: Any,
    objects: SimpleNamespace,
    folder: Any,
    result: dict[str, Any],
    watchdog: Any,
    log: Callable[[str, Mapping[str, Any]], None],
) -> int:
    """The arms in order, each under its own deadline of the session (the wall's time
    left less the end's reserve) and in ``result`` before it starts. Where an arm left
    no HYSYS (a deadline's kill ended it) or one that is gone, the session's own
    process is ended and HYSYS started again, so that the next arm too starts from a
    fresh reopen. Only a start that fails, a process that cannot be ended, or too
    little time stops the probe."""
    command = mods.command
    for index, (arm, steps) in enumerate(ARMS):
        work_s = watchdog.remaining() - END_RESERVE_S
        log("work", {"arm": arm, "work_s": round(work_s, 3)})
        if work_s < MIN_WORK_S:
            log("no_time_left", {"arm": arm, "work_s": round(work_s, 3)})
            result["stopped"] = f"too little time left before arm {arm}"
            return command.EXIT["wall"]
        if session.app is None:
            code = _start(mods, session, watchdog, log)
            if code != command.EXIT["ok"]:
                result["stopped"] = f"HYSYS did not start again before arm {arm}"
                return code
        found: dict[str, Any] = {"arm": arm, "planned": len(steps)}
        result["arms"][arm] = found
        log("arm", {"arm": arm, "releases": len(steps)})
        try:
            with session.deadline(work_s):
                run_arm(
                    mods,
                    session,
                    objects,
                    folder.path,
                    arm,
                    steps,
                    index,
                    log,
                    time.monotonic,
                    found,
                )
        except mods.hysys.SessionTimeout as error:  # HYSYS ended by the deadline
            found["deadline"] = command.error_record(error)["class"]
            log("arm_deadline", {"arm": arm, **command.error_record(error)})
        except Exception as error:  # noqa: BLE001 - its own process not ended: stop
            record = command.error_record(error)
            log("probe_error", record)
            result["error"] = {k: record[k] for k in ("class", "error")}
            result["stopped"] = f"arm {arm}: {record['class']}"
            return command.EXIT["session"]
        if found.get("gone") and session.app is not None:
            try:
                session.quit()  # ends the session's own process, gone or not
                log("quit_after_gone", {"arm": arm})
            except Exception as error:  # noqa: BLE001 - the end tries again
                log("quit_failed", command.error_record(error))
                result["stopped"] = f"arm {arm}: HYSYS gone and not ended"
                return command.EXIT["session"]
    return command.EXIT["ok"]


def _end(
    mods: SimpleNamespace,
    session: Any,
    watchdog: Any,
    start_failed: Sequence[Mapping[str, Any]],
    log: Callable[[str, Mapping[str, Any]], None],
    code: int,
) -> int:
    """Close the copy without a save and quit. A quit that failed, and a start that
    failed before its process was identified, keep the marker and go to
    ``hysys_left.json``."""
    command = mods.command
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
    for record in start_failed:
        if record.get("pid") is None:
            left.append(
                {
                    "by": "start",
                    "what": "the start failed before its own process was identified: "
                    "a HYSYS it started may run, not ended",
                    "record": dict(record),
                }
            )
    if not left:
        return code
    watchdog.gate.keep_marker("the probe's HYSYS may be left: see hysys_left.json")
    try:
        command.write_hysys_left(watchdog.folder, {"by": PART, "left": left})
    except OSError as error:
        log("hysys_left_not_written", {"error": str(error), "left": left})
    return command.EXIT["hysys_left"]


def main(argv: Sequence[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    args = parse(argv)
    try:
        return run_probe(args, argv)
    except Refused as error:
        print(str(error), file=sys.stderr)
        return 2
    except Exception as error:  # noqa: BLE001 - a refusal of the command's own kind
        if type(error).__name__ == "Refused" or type(error).__name__ == "LoopStop":
            print(f"{type(error).__name__}: {error}", file=sys.stderr)
            return 2
        raise


if __name__ == "__main__":
    sys.exit(main())
