"""Probe 35 (stream B-S1; amendment 115, 115.3: yes, from 69fe5de, run outside a try on
B-S1's own review's GO): the closed loop after bed writes with the column held on each
of its pairs, and the column step's ramp at the end state; no model call.

From the checkpoint of part ``recycle:RCY-2`` of a try (``--checkpoint``, inside the
try's run folder ``--try-folder``), each arm from a fresh reopen of its own copy. In
each arm one call of the column step's start half (``column_step.run``, ``half``
``start``, no reset) first puts the column on one pair: the purity at the sheet's goal,
and every other role of the pair at the value that the column's specification of that
role reads at the arm's start (``column_specification.CurrentValue``), so that the
column's state does not move (115.3, item 2). The switch is checked after a settle:
each role's ``CurrentValue`` is read again, and so are reads that hang on no
specification being active (the column's ``RefluxRatio``, the product stream's flow and
fraction of the product's component, by the stage's own reader); a value that moved by
more than ``KEPT_REL`` makes ``kept`` False, with the names of what moved. Where the
start half did not end ok, ``kept`` is False, or the loop is not whole after the
switch, the arm ends there with ``switch_note`` (why, with no value) and writes no bed:
a fall after such a switch would not say whether the pair holds. A column step's record
that says ``fatal`` ends the arm, and HYSYS starts again before the next one.

- Arms ``R`` (purity and recovery: the checkpoint's pair, the control), ``X`` (purity
  and the reflux ratio), ``Y`` (purity and the distillate rate) and ``S`` (the start
  pair, the reflux ratio and the distillate rate: no purity held): the first bed at
  +0.5, then at +1; then, with the first bed at its start length again, the second bed
  at +1 (115.3, item 2). After every release that leaves the loop not whole, the bed's
  last whole length is written back and the loop read again (item 3 (a)); a write-back
  that does not restore the loop ends the arm's moves. Where the loop stays whole with
  the first bed at +0.5, one more release with no write (item 3 (b)); where the loop
  falls on it, the moves end.
- Arms ``SX``, ``SR`` and ``SY`` (item 3 (c), the ramp at the end state): on the start
  pair, the first bed at +0.5; where the loop stays whole, one call of the column
  step's final half towards the sheet's purity on the arm's purity pair (purity with
  the reflux ratio, with recovery, with the distillate rate: the brief's order), as
  the rule's call of ``column_final`` makes it (the start half's parameters and cap,
  and the product stream's reader, where the ramp may start); then a settle, the
  reads, and one release with no write. Where the loop falls at +0.5: the
  write-back, and no ramp. Before its switch the arm puts the ramp's parameters to the
  column step's own check (``column_step.check_params``); where the step refuses them
  (a final pair whose other role is neither in the start pair nor given by the sheet)
  the arm records the refusal and ends with no write.
- Arm ``N`` (amendment 114, 114.2, item 4), the first arm, so that no slow arm takes
  its time: the checkpoint of part ``reaction`` of the same try (``reaction.hsc``
  beside ``--checkpoint``), where the column has never run: no switch and no write; the
  reads at the arm's start and after one release with no write, how they behave there
  and their seconds. Where the try's folder holds no such checkpoint, the arm is
  skipped and says so.

After every release, and after each switch and ramp, the reads: the loop (the column's
state and each Recycle's, as the pass tests read them), whether the purity reads at or
above the sheet's goal (115.3, item 2, asks it on the start pair; it is read on every
arm), and each bed's exit against its band by R-S1's own tests (``reaction_step``'s
``_within`` and ``_short``, with the row BED-SIZE-TOL-K and the limit of the try's
reactions file): ``inside``, ``short``, ``past``, or None where the exit reads nothing.

The code is a build's (``--code``: 69fe5de by 115.3, item 1); this file gives only the
probe, on probe 34's frame (the case's objects from the try's own records, the door's
block, the reads after each release made by the probe where the door makes none, the
gate, the watchdog, the start and the quit, each arm under its own deadline, a fresh
reopen per arm). A distillate rate's ``CurrentValue`` reads in HYSYS's internal unit
(kgmole/s, as ``real_variable.Value`` reads), and its goal is written in the slot's
unit (kgmole/h), so the read is multiplied by 3600; the check of the switch catches a
wrong unit. On 69fe5de the ramp has no halvings (89.3, item 3, is in B-S1's landing),
so a ramp that stops there is read with that in mind.

The record: ``probe35_log.jsonl`` (every event, the door's and the column step's
included), ``probe35_result.json`` (each arm with its values, lengths, the column
step's records and the reads) and ``probe35_lines.jsonl``, one line per release, switch
or ramp with the arm, its pairs, what was done (the kind, the bed by its place and the
move in doublings), the settle seconds, the column step's outcome, the loop read
reduced to the column's ``converged`` and ``active_pair`` and each Recycle's id, state
and ``ignored``, whether the loop is whole, the purity against the sheet's goal, each
bed's exit against its band, the read's seconds and the class of an error that ended
the arm: no length and no value, the beds by their place, for the note. A ramp that
stopped is read from the column step's own stop (its error's code
``purity_ramp_stopped``). All in the probe's own
run folder (``--run-folder``, a new folder ``runs\\new_probe35_<stamp>``); nothing of it
is committed. Each copy is closed without a save.

Usage, the light gate, ``--plan-only`` and the exit codes: as probe 34's
(``hysys_b_s1_probe34.py``), with this file's name and ``runs\\new_probe35_<stamp>``."""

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
PROBE = "P35"
STREAM = "B-S1"
RUN_PREFIX = "new_probe35_"
PART = "probe35"
STEP = "reaction"
"""The block's label: the step whose calls the stage reads the loop after."""
START = ("reflux_ratio", "distillate_rate")
"""The column step's start pair (``stage.START_PAIR``): it holds no purity."""
ARMS: tuple[tuple[str, tuple[str, str] | None, tuple[str, str] | None], ...] = (
    ("N", None, None),
    ("R", ("purity", "recovery"), None),
    ("X", ("purity", "reflux_ratio"), None),
    ("Y", ("purity", "distillate_rate"), None),
    ("S", START, None),
    ("SX", START, ("purity", "reflux_ratio")),
    ("SR", START, ("purity", "recovery")),
    ("SY", START, ("purity", "distillate_rate")),
)
"""Each arm: the pair that the switch puts on (None: arm ``N``, no switch), and for a
ramp arm (115.3, item 3 (c)) the purity pair of the column step's final half after the
first bed's move to +0.5. Arm ``N`` comes first, so that no slow arm before it takes
the time of its own question (114.2, item 4)."""
MOVES: tuple[tuple[str, float], ...] = (
    ("first", 0.5),
    ("first", 1.0),
    ("second", 1.0),
)
"""The beds' moves after the switch (115.3, item 2), in doublings of each bed's length
at the arm's start; the first bed stands at its start length again before the second
bed's move."""
RAMP_MOVE = ("first", 0.5)
"""A ramp arm's one move before the ramp (115.3, item 3 (c))."""
UNRUN_PART = "reaction"
"""Arm ``N``'s checkpoint: that of part ``reaction``, before ``column_start`` in the
long order, so the column has never run in it (amendment 114, 114.2, item 4)."""
ROLES = ("purity", "recovery", "reflux_ratio", "distillate_rate")
INTERNAL_PER_H = 3600.0
"""kgmole/s (HYSYS's internal molar flow) in kgmole/h (the slot's unit)."""
KEPT_REL = 1e-3
"""A role's value after the switch within this share of its value before: kept."""
OWN_KEYS = ("column_reflux_ratio", "product_flow", "product_fraction")
"""The reads of the switch's check that hang on no specification being active
(:func:`own_values`)."""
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
    """The try's case objects, built as the stage builds them (read only), with
    the beds' objects, R-S1's step, the reactor's limit and the row BED-SIZE-TOL-K,
    the sheet's purity, the product stream and its component, and arm ``N``'s
    checkpoint (None where it is absent)."""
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
    [(unit_id, bed_list)] = reactors.items()
    beds = [bed.name for bed in bed_list]
    if len(beds) < 2:
        raise Refused(f"the reactor holds {len(beds)} beds, not two or more")
    if not plan.places:
        raise Refused("the long order's plan holds no Recycle")
    states = getattr(recycle_mod, "STATES", {})
    if CONVERGED not in states.values():
        raise Refused(f"R-S1's Recycle states hold no {CONVERGED!r}")
    trays = (record.get("columns") or {}).get(case.column_label, {}).get("trays")
    missing = [role for role in ROLES if role not in case.spec_names]
    if missing:
        raise Refused(f"the column has no specification for {missing}")
    _, limits = reaction_mod.read_reactions(reactions_path)
    unrun = args.checkpoint.parent / f"{UNRUN_PART}.hsc"
    # the product stream, as the stage finds it for the column step's reader
    product = sheet.product
    product_key = stage.d0_driver.match_stream(build, str(product["stream"]))
    product_stream = build.streams.get(product_key or "", None)
    if product_stream is None:
        raise Refused("the sheet's product stream is not a stream of the build")
    return SimpleNamespace(
        case=case,
        places=plan.places,
        states=states,
        beds={"first": beds[0], "second": beds[1]},
        bed_objects={"first": bed_list[0], "second": bed_list[1]},
        trays=int(trays or 0),
        reaction_mod=reaction_mod,
        target=reaction_mod._target(limits, unit_id),
        tol=reaction_mod._number(reaction_mod.load_defaults(), "BED-SIZE-TOL-K"),
        purity=float(sheet.product["purity"]["value"]),
        unrun=unrun if unrun.is_file() else None,
        product_stream=str(product_stream),
        component=str(product["component"]),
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


def role_values(lookup: Callable[[str, str], Any], case: Any) -> dict[str, Any]:
    """Each role's specification's ``CurrentValue`` (``column_specification.
    CurrentValue.get``, verified on a converged column), as HYSYS gives it; None where
    it raises or reads HYSYS's unknown."""
    out: dict[str, Any] = {}
    for role in ROLES:
        name = f"{case.column}/{case.spec_names[role]}"
        try:
            value = float(lookup("column_specification", name).CurrentValue)
        except Exception:  # noqa: BLE001 - not known
            value = None
        if value is not None and (not math.isfinite(value) or value == -32767.0):
            value = None
        out[role] = value
    return out


def start_goals(
    mods: SimpleNamespace,
    pair: tuple[str, str],
    values: Mapping[str, Any],
    purity: float,
) -> dict[str, float]:
    """The start goals that keep the column where it stands: the purity at the sheet's
    goal (the column step takes no other), every other role of the pair at its value as
    read, a distillate rate turned from kgmole/s into its slot's kgmole/h."""
    goals: dict[str, float] = {}
    for role in pair:
        if role == "purity":
            goals[role] = purity
            continue
        value = values.get(role)
        if value is None:
            raise ValueError(f"the {role} specification reads no value")
        slot_name = mods.column_step.GOAL_SLOTS["start"][role]
        unit = mods.templates.slot("distillation", slot_name).unit
        if role == "distillate_rate":
            if unit != "kgmole/h":
                raise ValueError(f"the distillate rate's slot is in {unit!r}")
            value = value * INTERNAL_PER_H
        elif unit:
            raise ValueError(f"the {role} slot is in {unit!r}, not a ratio")
        goals[role] = float(value)
    return goals


def own_values(
    mods: SimpleNamespace, lookup: Callable[[str, str], Any], objects: SimpleNamespace
) -> dict[str, Any]:
    """Reads of the switch's check that hang on no specification being active (the
    review's finding 4: ``CurrentValue`` is verified on active specifications only): the
    column's ``RefluxRatio`` (``column_flowsheet.RefluxRatio.get``, verified) and the
    product stream's flow and fraction of the product's component (``stage.read_feed``,
    the stage's own reader); None where a read raises or reads nothing."""
    try:
        value = float(lookup("column_flowsheet", objects.case.column).RefluxRatio)
    except Exception:  # noqa: BLE001 - not known
        value = None
    if value is not None and (not math.isfinite(value) or value == -32767.0):
        value = None
    try:
        flow, fraction, _ = mods.stage.read_feed(
            lookup,
            objects.product_stream,
            objects.component,
            objects.case.component_order,
        )
    except Exception:  # noqa: BLE001 - not known
        flow = fraction = None
    return {
        "column_reflux_ratio": value,
        "product_flow": flow,
        "product_fraction": fraction,
    }


def moved_keys(
    before: Mapping[str, Any], after: Mapping[str, Any], keys: Sequence[str]
) -> list[str]:
    """The keys whose value after the switch is not within ``KEPT_REL`` of its value
    before; a key unknown on either side is not compared."""
    return [
        key
        for key in keys
        if before.get(key) is not None
        and after.get(key) is not None
        and not math.isclose(after[key], before[key], rel_tol=KEPT_REL, abs_tol=1e-9)
    ]


def at_or_above(mods: SimpleNamespace, value: Any, purity: float) -> bool | None:
    """Whether the purity specification reads at or above the sheet's goal, within the
    pass test's tolerance (``column_step.within_pass_tolerance``); None where it reads
    nothing."""
    if value is None:
        return None
    return value >= purity or mods.column_step.within_pass_tolerance(value, purity)


def exit_class(
    lookup: Callable[[str, str], Any], objects: SimpleNamespace, place: str
) -> str | None:
    """A bed's exit against its band by R-S1's own tests: ``inside`` (``_within``),
    ``short`` (``_short``: on the safe side, more than twice the row BED-SIZE-TOL-K
    inside its limit), ``past`` (beyond its limit), ``no_limit`` where the reactions
    file gives the reactor none; None where the exit's temperature reads nothing."""
    step, target = objects.reaction_mod, objects.target
    if target is None:
        return "no_limit"
    try:
        stream = lookup("stream", objects.bed_objects[place].outlet)
        value = float(stream.Temperature.GetValue("C"))
    except Exception:  # noqa: BLE001 - not known
        return None
    if not math.isfinite(value) or value == -32767.0:
        return None
    if step._within(value, target, objects.tol):
        return "inside"
    return "short" if step._short(value, target, objects.tol) else "past"


def reads_now(
    mods: SimpleNamespace,
    lookup: Callable[[str, str], Any],
    objects: SimpleNamespace,
    loop: Mapping[str, Any],
) -> dict[str, Any]:
    """A line's reads: the loop as read (``read_after``), the purity as read
    (``purity_read``, for the result file only) and against the sheet's goal, and each
    bed's exit against its band."""
    problem = loop.get("error")
    purity_now = role_values(lookup, objects.case)["purity"]
    return {
        "loop": jsonable({k: loop.get(k) for k in ("column", "recycles")}),
        "read_s": loop.get("seconds"),
        "read_error": str(problem).split(":", 1)[0]
        if problem
        else loop.get("not_read"),
        "purity_read": purity_now,
        "purity_at_or_above": at_or_above(mods, purity_now, objects.purity),
        "exits": {place: exit_class(lookup, objects, place) for place in objects.beds},
    }


def step_brief(mods: SimpleNamespace, record: Mapping[str, Any]) -> dict[str, Any]:
    """The column step's record for a line: its outcome, its stop's code and pair, the
    ramp's counts; no value. A ramp stopped is the step's own stop
    (``column_step.RAMP_STOPPED`` as the error's code): the ramp's record has no key
    of its own for it on 69fe5de."""
    result = record.get("result") or {}
    ramp = result.get("ramp") if isinstance(result.get("ramp"), Mapping) else None
    error = record.get("error") if isinstance(record.get("error"), Mapping) else {}
    return {
        "ok": record.get("ok"),
        "error_class": error.get("class"),
        "stop_code": error.get("code"),
        "fatal": error.get("fatal"),
        "case_changed": error.get("case_changed"),
        "converged": result.get("converged"),
        "active_pair": jsonable(result.get("active_pair")),
        "final_pair_active": result.get("final_pair_active"),
        "purity_goal_is_sheet": result.get("purity_goal_is_sheet"),
        "ramp_stopped": None
        if ramp is None
        else error.get("code") == mods.column_step.RAMP_STOPPED,
        "ramp_skipped": None if ramp is None else bool(ramp.get("skipped")),
        "ramp_steps": None if ramp is None else ramp.get("steps"),
        "ramp_done": None if ramp is None else ramp.get("done"),
        "ramp_from_source": None if ramp is None else ramp.get("from_source"),
        "ramp_set_back": None if ramp is None else bool(ramp.get("set_back")),
        "ramp_left_converged": None if ramp is None else ramp.get("left_converged"),
    }


class StepFatal(RuntimeError):
    """The column step's record says ``fatal`` (the case cannot be used: HYSYS gone,
    or a call past its deadline): the arm ends, and HYSYS starts again before the next
    arm (the review's finding 1)."""


def switch_note(line: Mapping[str, Any], record: Mapping[str, Any]) -> str | None:
    """Why the bed moves do not start after the switch (the review's finding 1): the
    column step's start half did not end ok, the switch moved the column, or the loop
    is not whole after it; None where none of these holds. No value: the step's class
    and code, the names of what moved."""
    why = []
    if record.get("ok") is not True:
        error = record.get("error") if isinstance(record.get("error"), Mapping) else {}
        code = error.get("code")
        said = f"{error.get('class')}" + (f" {code}" if code else "")
        why.append(f"the start half did not end ok ({said})")
    if line.get("kept") is not True:
        moved = ", ".join(line.get("moved") or []) or "a role of the pair reads nothing"
        why.append(f"the switch did not keep the column ({moved})")
    if whole(line) is not True:
        why.append(f"the loop is not whole after the switch ({whole(line)})")
    return "; ".join(why) or None


def whole(line: Mapping[str, Any]) -> bool | None:
    """Whether a line's loop read is whole (``reduced``)."""
    return reduced(line.get("loop"))["whole"]


def run_arm(
    mods: SimpleNamespace,
    session: Any,
    objects: SimpleNamespace,
    folder: Path,
    arm: str,
    plan: tuple[tuple[str, str] | None, tuple[str, str] | None],
    index: int,
    log: Callable[[str, Mapping[str, Any]], None],
    clock: Callable[[], float],
    found: dict[str, Any],
) -> None:
    """One arm on a fresh copy, filled into ``found`` as it goes (its caller holds it
    before the arm starts). Arm ``N`` (``plan`` (None, None)): the checkpoint of part
    ``reaction``, its reads at the start and after one release with no write. Every
    other arm: the checkpoint's copy and its reads; for a ramp arm the ramp's
    parameters put to the column step's own check first (a refusal ends the arm before
    any write); the switch to the arm's pair by the column step's start half, and its
    check (each role's ``CurrentValue`` and :func:`own_values`, before and after);
    where the start half did not end ok, the switch did not keep the column, or the
    loop is not whole after it, the arm ends there with ``switch_note`` and no bed write
    (the review's finding 1); else the moves of 115.3, items 2 and 3 (a) and (b), or
    for a ramp arm the first bed at +0.5 and, on a whole loop, the column step's final
    half on the arm's purity pair, its reads and one release with no write (item 3
    (c)). A call, a step or a release that raises ends the arm: its error goes into
    ``found`` (``error``, and ``gone`` where it says that HYSYS is gone or the column
    step's record says ``fatal``), and its class onto the line it ended; the caller
    then starts the next arm. An arm that reached its end says ``ended``."""
    pair, ramp = plan
    releases: list[dict[str, Any]] = found.setdefault("releases", [])
    steps: list[Any] = found.setdefault("steps", [])
    try:
        if pair is None:
            source, digest = objects.unrun, objects.unrun_sha256
            if source is None:
                found["skipped"] = f"no checkpoint of part {UNRUN_PART} beside it"
                found["ended"] = True
                return
        else:
            source, digest = objects.checkpoint, objects.checkpoint_sha256
        copy = folder / f"arm_{arm}.hsc"
        shutil.copyfile(source, copy)
        found["copy_sha256"] = sha256_file(copy)
        if found["copy_sha256"] != digest:
            raise ValueError("the copy differs from its checkpoint")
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
        labels = {"part": PART, "round_": index, "by": f"{PART}:{arm}"}
        by_door = "after_release" in inspect.signature(door.block).parameters
        found["reads_by"] = "door" if by_door else "probe"
        reads_kw = {"after_release": read} if by_door else {}
        lengths: dict[str, float] = {}
        ops: dict[str, Any] = {}
        at = {place: 0.0 for place in objects.beds}
        whole_at = dict(at)
        count = [0]

        def release(
            block: Any, kind: str, place: str | None = None, doublings: float = 0.0
        ) -> dict[str, Any]:
            """One release, after a write of ``place`` at ``doublings`` or none, with
            its reads; a whole loop marks where each bed stands as its last whole."""
            count[0] += 1
            line: dict[str, Any] = {"release": count[0], "kind": kind, "write": None}
            releases.append(line)
            hold = block.hold()
            if place is not None:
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
                at[place] = doublings
            line["beds_at"] = dict(at)
            timing = block.release()
            line["settle_s"] = timing.get("seconds")
            line["settle_reads"] = timing.get("settle_reads")
            if by_door:
                loop = reads.get(hold) or {}
            else:
                loop = read_after(read, clock)
                log("probe_after_release", {"arm": arm, "hold": hold, **jsonable(loop)})
            line.update(reads_now(mods, lookup, objects, loop))
            if whole(line) is True:
                whole_at.update(at)
            return line

        def move(block: Any, place: str, doublings: float, kind: str = "move") -> bool:
            """A move, with the write-back of the bed's last whole length where the
            loop is not whole after it (115.3, item 3 (a)); False where the write-back
            did not restore the loop."""
            if whole(release(block, kind, place, doublings)) is True:
                return True
            back = release(block, "write_back", place, whole_at[place])
            back["restored"] = whole(back) is True
            return back["restored"]

        def check(params: Mapping[str, Any]) -> list[str]:
            """The column step's own check of its parameters (empty: it may run)."""
            return list(
                mods.column_step.check_params(
                    params,
                    case=objects.case,
                    registry=objects.registry,
                    defaults=objects.defaults,
                    purity=objects.purity,
                )
            )

        def product_fraction() -> float | None:
            """The product stream's fraction of the product's component, as the stage
            hands it to the column step (stage.py, the rule's call of the column)."""
            return mods.stage.read_feed(
                lookup,
                objects.product_stream,
                objects.component,
                objects.case.component_order,
            )[1]

        def column_call(
            line: dict[str, Any], params: dict[str, Any], half: str
        ) -> Mapping[str, Any]:
            """One call of the column step (its record kept whole in ``steps``), after
            its own check of the parameters, with the product stream's reader as the
            stage gives it; a record that says ``fatal`` raises :class:`StepFatal`;
            then a settle (``wait_idle``), so that the reads after it follow an idle
            solver (the review's findings 3 and 5)."""
            problems = check(params)
            if problems:
                line["refused"] = problems
                raise ValueError(f"the column step refuses the call: {problems}")
            begun = clock()
            record = mods.column_step.run(
                door,
                session,
                lookup,
                objects.case,
                params,
                purity=objects.purity,
                source="rule",
                ref=f"{PART}_arm_{arm}",
                reset=False,
                half=half,
                log=lambda event, rec: log(event, {"arm": arm, **dict(rec or {})}),
                clock=clock,
                product_fraction=product_fraction,
                **labels,
            )
            line["settle_s"] = round(clock() - begun, 3)
            steps.append(jsonable(record))
            line["step"] = step_brief(mods, record)
            error = record.get("error")
            if isinstance(error, Mapping) and error.get("fatal"):
                raise StepFatal(f"the column step says fatal: {error.get('class')}")
            with door.block(STEP, **labels) as block:
                line["settle_after_s"] = (block.wait_idle() or {}).get("seconds")
            return record

        with door.block(STEP, **labels) as block:
            found["settle_at_open"] = jsonable(block.wait_idle())
        found["start"] = reads_now(mods, lookup, objects, read_after(read, clock))
        if pair is None:
            with door.block(STEP, **labels, **reads_kw) as block:
                release(block, "no_write")
            found["ended"] = True
            return
        before = role_values(lookup, objects.case)
        found["values_before"] = before
        own_before = own_values(mods, lookup, objects)
        found["own_before"] = own_before
        params = {
            "start_pair": list(pair),
            "final_pair": list(pair),
            "start_goals": start_goals(mods, pair, before, objects.purity),
            "iteration_cap": mods.templates.column_cap(objects.defaults),
        }
        found["params"] = jsonable(params)
        ramp_params = None if ramp is None else {**params, "final_pair": list(ramp)}
        if ramp_params is not None:
            refused = check(ramp_params)
            if refused:
                found["ramp_refused"] = refused
                found["ended"] = True
                return
        switch: dict[str, Any] = {"release": "switch", "kind": "switch", "write": None}
        releases.append(switch)
        made = column_call(switch, params, "start")
        after = role_values(lookup, objects.case)
        found["values_after_switch"] = after
        own_after = own_values(mods, lookup, objects)
        found["own_after_switch"] = own_after
        moved = moved_keys(before, after, ROLES) + moved_keys(
            own_before, own_after, OWN_KEYS
        )
        switch["kept"] = not moved and all(after[r] is not None for r in pair)
        switch["moved"] = moved
        switch.update(reads_now(mods, lookup, objects, read_after(read, clock)))
        log("probe_after_switch", {"arm": arm, **jsonable(switch)})
        note = switch_note(switch, made)
        if note is not None:
            # no bed moves from a column that the switch did not leave as it stood
            # (the review's finding 1): the arm says why and ends with no bed write
            found["switch_note"] = note
            found["ended"] = True
            return
        with door.block(STEP, **labels, **reads_kw) as block:
            flowsheet = block.call(
                "simulation_case.Flowsheet.get", lambda: session.case.Flowsheet, {}
            )
            for place, name in objects.beds.items():
                ops[place] = block.call(
                    "flowsheet.Operations.Item.get",
                    lambda n=name: flowsheet.Operations.Item(n),
                    {"name": name},
                )
                value = block.call(
                    "pfr.TubeLengthValue.get",
                    lambda o=ops[place]: o.TubeLengthValue,
                    {"name": name},
                )
                length = float(value)
                if not math.isfinite(length) or length <= 0:
                    raise ValueError(f"the {place} bed's length reads {value!r}")
                lengths[place] = length
            found["lengths_m"] = dict(lengths)
            if ramp_params is None:
                for place, doublings in MOVES:
                    if place != "first" and at["first"] != 0.0:
                        if not move(block, "first", 0.0, "back_to_start"):
                            break
                        if at["first"] != 0.0:
                            break
                    if not move(block, place, doublings):
                        break
                    if (
                        (place, doublings) == ("first", 0.5)
                        and at["first"] == 0.5
                        and whole(release(block, "no_write")) is not True
                    ):
                        # the loop fell with no write at a length that held: no
                        # write-back of that same length, and no move from it (the
                        # review's finding 6)
                        break
                found["ended"] = True
                return
            ready = move(block, *RAMP_MOVE) and at[RAMP_MOVE[0]] == RAMP_MOVE[1]
        if not ready:
            found["ramp_note"] = "no ramp: the loop was not whole after the bed's move"
            found["ended"] = True
            return
        turn: dict[str, Any] = {"release": "ramp", "kind": "ramp", "write": None}
        releases.append(turn)
        column_call(turn, ramp_params, "final")
        turn.update(reads_now(mods, lookup, objects, read_after(read, clock)))
        log("probe_after_ramp", {"arm": arm, **jsonable(turn)})
        with door.block(STEP, **labels, **reads_kw) as block:
            release(block, "no_write")
        found["ended"] = True
    except Exception as error:  # noqa: BLE001 - recorded; the caller goes on
        found["error"] = {
            k: v
            for k, v in mods.command.error_record(error).items()
            if k in ("class", "error")
        }
        found["gone"] = server_gone(error) or isinstance(error, StepFatal)
        if releases and "settle_s" not in releases[-1]:
            releases[-1]["error_class"] = type(error).__name__


def summary(found: Mapping[str, Any]) -> dict[str, Any]:
    """An arm's reading: the loop at its start; the switch kept or not, and the loop
    after it; each move that left the loop whole (``held``) or not (``fell``), with the
    bed and the doublings; each write-back and whether it restored; the loop after each
    release with no write; the ramp's outcome; ``complete`` where the arm reached its
    end with no error. No value."""
    lines = found.get("releases") or []
    kinds: dict[str, list[Mapping[str, Any]]] = {}
    for line in lines:
        kinds.setdefault(str(line.get("kind")), []).append(line)
    switch = (kinds.get("switch") or [None])[0]
    turn = (kinds.get("ramp") or [None])[0]
    moves = kinds.get("move", []) + kinds.get("back_to_start", [])
    moves.sort(key=lambda r: r.get("release") or 0)

    def where(line: Mapping[str, Any]) -> dict[str, Any]:
        return {"kind": line.get("kind"), **dict(line.get("write") or {})}

    return {
        "pair": found.get("pair"),
        "ramp_pair": found.get("ramp_pair"),
        "whole_at_start": reduced((found.get("start") or {}).get("loop"))["whole"],
        "switch_kept": None if switch is None else switch.get("kept"),
        "switch_moved": None if switch is None else switch.get("moved"),
        "whole_after_switch": None if switch is None else whole(switch),
        "switch_note": found.get("switch_note"),
        "active_pair_after_switch": None
        if switch is None
        else (reduced(switch.get("loop"))["column"] or {}).get("active_pair"),
        "held": [where(r) for r in moves if whole(r) is True],
        "fell": [where(r) for r in moves if whole(r) is False],
        "unread": sum(1 for r in lines if whole(r) is None),
        "restored": [r.get("restored") for r in kinds.get("write_back", [])],
        "no_write_whole": [whole(r) for r in kinds.get("no_write", [])],
        "ramp_refused": bool(found.get("ramp_refused")) or None,
        "ramp_note": found.get("ramp_note"),
        "ramp": None
        if turn is None
        else {
            "step": turn.get("step"),
            "whole": whole(turn),
            "purity_at_or_above": turn.get("purity_at_or_above"),
            "exits": turn.get("exits"),
        },
        "skipped": found.get("skipped"),
        "error_class": (found.get("error") or {}).get("class"),
        "deadline": found.get("deadline"),
        "reads_by": found.get("reads_by"),
        "complete": bool(found.get("ended")) and "error" not in found,
    }


NOTE_KEYS = (
    "kind",
    "write",
    "write_taken",
    "beds_at",
    "settle_s",
    "settle_after_s",
    "step",
    "kept",
    "moved",
    "restored",
    "read_s",
    "read_error",
    "purity_at_or_above",
    "exits",
    "error_class",
)
"""A line's keys for the note: no length and no value; the beds by their place."""


def note_lines(results: Mapping[str, Mapping[str, Any]]) -> list[dict[str, Any]]:
    """One line per release, switch and ramp for the note, with the arm's start first
    and, where the arm ended early or was refused or skipped, its end: no length and
    no value; the beds by their place, the Recycles by their ids in the D0 record (in
    a case whose handle table names a Recycle by its id, its HYSYS name too); a
    refusal's text stays in the result file."""
    out = []
    for arm, found in results.items():
        start = found.get("start") or {}
        out.append(
            {
                "arm": arm,
                "release": 0,
                "kind": "start",
                "pair": found.get("pair"),
                "ramp_pair": found.get("ramp_pair"),
                "loop": reduced(start.get("loop")),
                **{k: start.get(k) for k in NOTE_KEYS if k in start},
            }
        )
        for line in found.get("releases") or []:
            out.append(
                {
                    "arm": arm,
                    "release": line.get("release"),
                    **{k: line.get(k) for k in NOTE_KEYS},
                    "refused": bool(line.get("refused")) or None,
                    "loop": reduced(line.get("loop")),
                }
            )
        end = {
            "switch_note": found.get("switch_note"),
            "ramp_refused": bool(found.get("ramp_refused")) or None,
            "ramp_note": found.get("ramp_note"),
            "skipped": found.get("skipped"),
            "error_class": (found.get("error") or {}).get("class"),
            "deadline": found.get("deadline"),
        }
        if any(v is not None for v in end.values()):
            out.append({"arm": arm, "release": "end", **end})
    return out


def marker_text(
    mods: SimpleNamespace, args: argparse.Namespace, argv: Sequence[str], utc: str
) -> str:
    stream = mods.command.marker_stream(args.marker)
    return "\n".join(
        [
            f"# HYSYS in use: {stream}, probe 35 (the column's pairs and bed moves)",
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
    """The plan: the counts, the Recycles' ids, the roles the column has, whether its
    condenser is partial, the limit's side, whether arm ``N`` has its checkpoint, and
    the arms with their pairs and moves; no value of the case."""
    return {
        "beds": len(objects.beds),
        "recycles": sorted(objects.places),
        "trays": objects.trays,
        "roles": [role for role in ROLES if role in objects.case.spec_names],
        "partial_condenser": bool(objects.case.partial),
        "limit_bound": None if objects.target is None else objects.target.bound,
        "unrun_checkpoint": objects.unrun is not None,
        "arms": {
            arm: {
                "pair": None if pair is None else list(pair),
                "ramp_pair": None if ramp is None else list(ramp),
            }
            for arm, pair, ramp in ARMS
        },
        "moves": [{"bed": place, "doublings": d} for place, d in MOVES],
        "ramp_move": {"bed": RAMP_MOVE[0], "doublings": RAMP_MOVE[1]},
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
    objects.unrun_sha256 = None if objects.unrun is None else sha256_file(objects.unrun)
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
    log = command.Log(folder.path / "probe35_log.jsonl", clock=clock)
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
        "format": "b-s1-probe35-1",
        "probe": PROBE,
        "start_utc": start_utc,
        "commit": commit,
        "sketch2sim": mods.sketch2sim.__file__,
        "checkpoint": str(args.checkpoint),
        "checkpoint_sha256": objects.checkpoint_sha256,
        "unrun_checkpoint": None if objects.unrun is None else str(objects.unrun),
        "unrun_sha256": objects.unrun_sha256,
        "purity_sheet": objects.purity,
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
    (folder.path / "probe35_result.json").write_text(
        json.dumps(jsonable(result), indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    with open(
        folder.path / "probe35_lines.jsonl", "w", encoding="utf-8", newline="\n"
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
    for index, (arm, pair, ramp) in enumerate(ARMS):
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
        found: dict[str, Any] = {
            "arm": arm,
            "pair": None if pair is None else list(pair),
            "ramp_pair": None if ramp is None else list(ramp),
        }
        result["arms"][arm] = found
        log("arm", {"arm": arm, "pair": found["pair"], "ramp": found["ramp_pair"]})
        try:
            with session.deadline(work_s):
                run_arm(
                    mods,
                    session,
                    objects,
                    folder.path,
                    arm,
                    (pair, ramp),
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
