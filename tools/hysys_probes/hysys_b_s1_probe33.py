"""Probe 33 (stream B-S1; section H5 of its note): the fold's structure step on HYSYS, and
whether a tee left with one outlet solves.

Amendment 20, 20.2.2, point 4, and 20.10, points 10 and 12 (b). The fold of a drawn
reflux return (``sketch2sim/optim/spec_loop/reflux_fold.py``) takes the returned stream
out of the fork's case and leaves the tee with its onward outlet. Its structure step,
``reflux_fold.structure_calls`` and ``reflux_fold.apply_structure``, calls and reads only
members that the registry holds as verified, and it has never run on HYSYS. The probe runs
it there, reads back what the step reads, and records whether the tray section's
``DeleteFeedStream`` alone takes the stream out of the main flowsheet too (registry
``tray_section.DeleteFeedStream.call``) and whether the tee with one outlet solves.

The probe copies D0's completed case (``--case``) into its own run folder and opens only
the copy. ``--column`` names the column (its HYSYS name), ``--distillate`` the column's
distillate on the main flowsheet and ``--next-unit`` the unit with one ``FeedStream`` that
the distillate feeds. Three parts:

1. ``build``: the drawn return in the form the fork's template builds it
   (``sketch2sim/instructions/hysys_template_base.py``, read and not imported: at import
   it starts HYSYS), with the solver held as the template holds it while it builds:
   ``Operations.Add`` of a tee (``teeop``), ``MaterialStreams.Add`` of its onward stream,
   the next unit's ``FeedStream`` put on the onward stream, the tee's ``FeedStream`` put
   on the distillate, ``Products.Add`` of the onward stream; the tray section's
   ``AddFeedStream(<tmp>, 1, False)``, ``MaterialStreams.Item(<tmp>)``, ``Products.Add`` of
   that stream, its name put to the returned stream's name (``name``, else ``Name``) and
   the column flowsheet's copy renamed the same (``connect_column_feed`` and
   ``_swap_stream``, in the template's order when the column's connections come before
   the tee's; the template's placeholder stream, made and removed again, is left out:
   the end state is the same. When the template attaches the tee's outlets first, the
   tee holds three outlets for a moment, until the placeholder's removal, so its split
   vector got to the same end another way). Read back under the hold, released,
   settled, read again: with the return on the column, the case is not expected to
   solve.
2. ``fold``: with the solver held, ``apply_structure`` on the calls that
   ``structure_calls`` gives for a fold of these names (each line logged as
   ``fold_structure``), released, settled, read again. The part counts as reached only
   when the hold was taken. When the step's second line is not made for
   ``reflux_fold.GONE_BEFORE`` and reads back as expected, ``DeleteFeedStream`` alone took
   the stream out; when the main flowsheet still listed the stream before the removal, it
   did not. The step is made under the hold here; stage d0 must make it the same way for
   the result to carry over.
3. ``tee``, only when the tee reads one outlet after the fold: the tee as the fold left
   it, given a new feed. With the solver held, a new stream with a known state
   (:data:`FEED_STATE` and an equal share of each component of D0's record next to the
   case) put on the tee's ``FeedStream``, released, settled, read. The tee is judged only
   when the release returned, the solve settled, the feed reads known and the tee reads
   that feed and the one outlet: it solves as the fold leaves it (form ``as_left``) when
   its outlet's temperature, pressure and molar flow read known and its flow equals the
   feed's. When it does not, and ``Solver.CanSolve`` reads the solver free,
   ``SplitsValue = (1.0,)`` is written (as the door writes a split, with the solver free:
   R-S1's fact F1), settled and read again (form ``split_one``).

The block ``answers`` of the result gives each answer only where part ``build`` read back
the template's form and the structure step was made (:func:`answers`); else null. The
case's own names come only from the arguments; the probe's objects carry its own names
(:data:`TEE`, :data:`ONWARD`, :data:`RETURNED`, :data:`TMP`, :data:`FEED`). Each call's
value, error and time go to ``probe33_log.jsonl`` in the run folder; the calls and the
verdicts go to ``probe33_result.json`` there and, once the gate is passed, to
``tools/hysys_probes/results/probe33_<stamp>.jsonl``. The copy is closed without a save.
No model call; nothing of the case enters a prompt. The file is frozen once run.

The light gate (``RULES.md`` section 5) is the spec loop command's own
(``sketch2sim.optim.spec_loop.__main__``), as in probe 32: its ``Gate`` (the marker made
exclusively, no other marker in its folder, the protected cases' SHA-256 before and after,
hashed and never opened) and its ``Watchdog`` (the wall deadline: it kills only the
session's own AspenHysys.exe, by its PID and start time, writes what may be left to
``hysys_left.json`` and keeps the marker then). HYSYS starts through ``HysysSession``,
whose own start timer is set to the wall deadline. The probe quits its HYSYS whatever
happened after the start was tried; a quit that failed, and a start that failed before its
process was identified, keep the marker and name what may be left in ``hysys_left.json``
(exit 9).

Usage (one command line):

    python tools/hysys_probes/hysys_b_s1_probe33.py --case <completed.hsc>
        --column "<the column's HYSYS name>" --distillate "<its distillate's name>"
        --next-unit "<the unit the distillate feeds>"
        --run-folder <main checkout>/runs/new_probe33_<stamp>
        --marker <main checkout>/logs/notes_B/HYSYS_IN_USE_B-S1.md
        --account <account> --deadline-min 20

Exit codes, the spec loop command's (``EXIT``): 0 the probe ran to its end with part
``fold`` reached (whatever it found), 2 refused before HYSYS, 3 the start refused, 4 a
session error, 5 a protected hash changed (over any other code, 9 included), 8 an error,
or part ``fold`` not reached, 9 a HYSYS may be left, 11 the wall deadline or too little
time left after the start. The wall deadline ends the command through the watchdog
(``os._exit``, as in probe 32): no ``probe33_result.json`` and no results line then; the
log holds every call made.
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
from types import SimpleNamespace
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:  # run by its path from the checkout
    sys.path.insert(0, str(ROOT))

import sketch2sim  # noqa: E402
from sketch2sim.optim.hysys import HysysSession  # noqa: E402
from sketch2sim.optim.hysys.session import SessionError, StartRefused  # noqa: E402
from sketch2sim.optim.run_folder import RunFolder  # noqa: E402
from sketch2sim.optim.spec_loop import __main__ as command  # noqa: E402
from sketch2sim.optim.spec_loop import reflux_fold  # noqa: E402
from sketch2sim.optim.spec_loop.status import make_lookup  # noqa: E402
from sketch2sim.optim.spec_loop.writer import same_value  # noqa: E402

PROBE = "P33"
STREAM = "B-S1"
RUN_PREFIX = "new_probe33_"
TEE = "P33 tee"
ONWARD = "P33 onward"
RETURNED = "P33 return"
TMP = "__p33_tmp"
"""The name the tray section's ``AddFeedStream`` is given before the rename (the
template's ``__s2s_feed_<n>``)."""
FEED = "P33 feed"
OWN_NAMES = frozenset({TEE, ONWARD, RETURNED, TMP, FEED})
TEE_TYPE = "teeop"
TRAY_SECTION = reflux_fold.TRAY_SECTION
RETURN_STAGE = reflux_fold.FOLD_STAGE
NAME_MEMBERS = ("name", "Name")
"""The template's ``_set_object_name`` and ``_object_name``: ``name``, else ``Name``."""
FEED_STATE = {
    "Temperature": (40.0, "C"),
    "Pressure": (300.0, "kPa"),
    "MolarFlow": (100.0, "kgmole/h"),
}
"""The known state of part ``tee``'s feed, written as the door writes a stream
(``material_stream.<x>.SetValue.call``)."""
FLOW_UNIT = "kgmole/h"
KNOWN = ("Temperature", "Pressure", "MolarFlow")
"""What the spec loop reads to call a stream known (``status.STREAM_MEMBERS``)."""
SPLIT_ONE = (1.0,)
RECORD_NAME = "d0_record.json"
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


class _Stop(Exception):
    """A call of a part failed: the part's remaining calls are not made."""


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
    if isinstance(value, Mapping):
        return {str(k): jsonable(v) for k, v in value.items()}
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


def _release(
    rec: Recorder,
    session: Any,
    part: str,
    *,
    clock: Callable[[], float],
    sleep: Callable[[float], None],
) -> dict[str, Any]:
    """The release and the wait until the solver is idle."""
    _, released = rec.call(part, "release", session.release)
    return {
        "released": released,
        "settle": _wait_idle(rec, session, part, clock=clock, sleep=sleep),
    }


def _step(
    rec: Recorder, part: str, what: str, fn: Callable[[], Any], steps: list
) -> Any:
    """One call of a part that the part's next calls need: a failure ends the part."""
    value, ok = rec.call(part, what, fn)
    steps.append({"call": what, "ok": ok})
    if not ok:
        raise _Stop(what)
    return value


def _listed(collection: Any) -> list[str]:
    """``collection.Names`` as strings (None counts as empty), as ``apply_structure``
    reads them."""
    raw = collection.Names
    return [] if raw is None else [str(name) for name in raw]


def _rename(rec: Recorder, part: str, obj: Any, name: str, label: str) -> str | None:
    """The template's ``_set_object_name``: ``name``, else ``Name``. Returns the member
    that took the put, or None when neither did."""
    for member in NAME_MEMBERS:
        _, ok = rec.call(
            part,
            f"{label}.{member} put {name!r}",
            lambda m=member: setattr(obj, m, name),
        )
        if ok:
            return member
    return None


def _object_name(rec: Recorder, part: str, obj: Any, label: str) -> str | None:
    """The template's ``_object_name``: ``name``, else ``Name``; None when neither reads."""
    for member in NAME_MEMBERS:
        value, ok = rec.call(
            part, f"{label}.{member}", lambda m=member: getattr(obj, m)
        )
        if ok and isinstance(value, str):
            return value
    return None


def stream_state(
    rec: Recorder, lookup: Callable[[str, str], Any], part: str, when: str, name: str
) -> dict[str, Any]:
    """Whether a stream is listed, and its temperature, pressure and molar flow known
    (``IsKnown``), with its molar flow in :data:`FLOW_UNIT`."""
    obj, found = rec.call(
        part, f"{when}: lookup('stream', {name!r})", lambda: lookup("stream", name)
    )
    if not found:
        return {"found": False}
    state: dict[str, Any] = {"found": True}
    for member in KNOWN:
        value, ok = rec.call(
            part,
            f"{when}: {name}.{member}.IsKnown",
            lambda m=member: getattr(obj, m).IsKnown,
        )
        state[member] = (value is True) if ok else None
    value, ok = rec.call(
        part,
        f"{when}: {name}.MolarFlow.GetValue({FLOW_UNIT!r})",
        lambda: obj.MolarFlow.GetValue(FLOW_UNIT),
    )
    state["molar_flow"] = float(value) if ok and is_number(value) else None
    return state


def read_state(
    rec: Recorder,
    session: Any,
    lookup: Callable[[str, str], Any],
    args: argparse.Namespace,
    part: str,
    when: str,
    *,
    returned: str,
    streams: Sequence[str],
) -> dict[str, Any]:
    """What the structure step reads, and more: the tee's feeds and outlets, the next
    unit's feeds, the column's feeds, its tray section's feed stages, its flowsheet's feed
    streams and whether ``FeedStreams.Item(returned)`` finds one, the main flowsheet's
    streams, ``CfsConverged``, the tee's split, and each of ``streams``' state."""
    tray = f"{args.column}/{TRAY_SECTION}"
    out: dict[str, Any] = {}

    def names(key: str, what: str, fn: Callable[[], Any]) -> None:
        value, ok = rec.call(part, f"{when}: {what}", lambda: _listed(fn()))
        out[key] = value if ok else None

    names(
        "tee_feeds",
        f"{TEE}.AttachedFeeds.Names",
        lambda: lookup("operation", TEE).AttachedFeeds,
    )
    names(
        "tee_outlets",
        f"{TEE}.AttachedProducts.Names",
        lambda: lookup("operation", TEE).AttachedProducts,
    )
    names(
        "next_unit_feeds",
        f"{args.next_unit}.AttachedFeeds.Names",
        lambda: lookup("operation", args.next_unit).AttachedFeeds,
    )
    names(
        "column_feeds",
        f"{args.column}.AttachedFeeds.Names",
        lambda: lookup("operation", args.column).AttachedFeeds,
    )
    names(
        "feed_stages",
        f"{tray}.FeedStages.Names",
        lambda: lookup("tray_section", tray).FeedStages,
    )
    names(
        "column_feed_streams",
        f"{args.column} column_flowsheet.FeedStreams.Names",
        lambda: lookup("column_flowsheet", args.column).FeedStreams,
    )
    names(
        "material_streams",
        "Flowsheet.MaterialStreams.Names",
        lambda: session.case.Flowsheet.MaterialStreams,
    )
    _, ok = rec.call(
        part,
        f"{when}: column_flowsheet.FeedStreams.Item({returned!r})",
        lambda: lookup("column_flowsheet", args.column).FeedStreams.Item(returned),
    )
    out["returned_feed_found"] = ok
    value, ok = rec.call(
        part,
        f"{when}: column_flowsheet.CfsConverged",
        lambda: lookup("column_flowsheet", args.column).CfsConverged,
    )
    out["converged"] = jsonable(value) if ok else None
    value, ok = rec.call(
        part, f"{when}: {TEE}.SplitsValue", lambda: lookup("operation", TEE).SplitsValue
    )
    out["tee_split"] = jsonable(value) if ok else None
    out["streams"] = {
        name: stream_state(rec, lookup, part, when, name) for name in streams
    }
    return out


def built_checks(
    state: Mapping[str, Any], args: argparse.Namespace, returned: str
) -> dict[str, bool]:
    """The form the fork's template builds, as the case reads it back."""
    listed = state.get("material_streams") or []
    copies = state.get("column_feed_streams") or []
    return {
        "tee_fed_by_the_distillate": state.get("tee_feeds") == [args.distillate],
        "tee_outlets_onward_and_returned": sorted(state.get("tee_outlets") or [])
        == sorted([ONWARD, returned]),
        "next_unit_fed_by_onward": state.get("next_unit_feeds") == [ONWARD],
        "returned_a_column_feed": returned in (state.get("column_feeds") or []),
        "returned_on_stage_1": f"{RETURN_STAGE}__{TRAY_SECTION}"
        in (state.get("feed_stages") or []),
        "returned_found_by_feed_streams_item": state.get("returned_feed_found") is True,
        "returned_listed_tmp_not": returned in listed and TMP not in listed,
        "copy_renamed_tmp_not": returned in copies and TMP not in copies,
    }


def folded_checks(
    state: Mapping[str, Any], args: argparse.Namespace, returned: str
) -> dict[str, bool]:
    """The case as the fold leaves it: the tee with its onward outlet only, the column
    without the return, the stream gone."""
    return {
        "tee_outlets_onward_only": state.get("tee_outlets") == [ONWARD],
        "tee_fed_by_the_distillate": state.get("tee_feeds") == [args.distillate],
        "next_unit_fed_by_onward": state.get("next_unit_feeds") == [ONWARD],
        "returned_not_a_column_feed": state.get("column_feeds") is not None
        and returned not in state["column_feeds"],
        "stage_1_feed_gone": state.get("feed_stages") is not None
        and f"{RETURN_STAGE}__{TRAY_SECTION}" not in state["feed_stages"],
        "feed_streams_item_raises": state.get("returned_feed_found") is False,
        "returned_not_listed": state.get("material_streams") is not None
        and returned not in state["material_streams"],
    }


def tee_solved(state: Mapping[str, Any]) -> bool | None:
    """Whether the tee's one outlet reads known (temperature, pressure, molar flow) and
    carries the feed's molar flow; None when the feed itself does not read known (then
    the tee is not judged: an unknown flow reads -32767, a number)."""
    streams = state.get("streams") or {}
    out, feed = streams.get(ONWARD) or {}, streams.get(FEED) or {}
    if not all(feed.get(m) is True for m in KNOWN) or feed.get("molar_flow") is None:
        return None
    return bool(
        all(out.get(member) is True for member in KNOWN)
        and out.get("molar_flow") is not None
        and same_value(feed["molar_flow"], out["molar_flow"])
    )


def build(
    rec: Recorder,
    session: Any,
    lookup: Callable[[str, str], Any],
    args: argparse.Namespace,
    found: dict[str, Any],
    *,
    clock: Callable[[], float],
    sleep: Callable[[float], None],
) -> dict[str, Any] | None:
    """Part 1. Returns the fold's names (the keys of ``FoldedReturn.hysys``) once the
    exported stream is a product of the tee; None when a call before that failed."""
    steps: list[dict[str, Any]] = []
    part = found["build"] = {"reached": True, "complete": False, "steps": steps}
    names = None
    returned = RETURNED
    tray = f"{args.column}/{TRAY_SECTION}"
    _, held = rec.call("build", "hold", session.hold)
    part["held"] = held
    try:
        if not held:
            raise _Stop("hold")
        fs = _step(
            rec, "build", "case.Flowsheet", lambda: session.case.Flowsheet, steps
        )
        tee = _step(
            rec,
            "build",
            f"Operations.Add({TEE!r}, {TEE_TYPE!r})",
            lambda: fs.Operations.Add(TEE, TEE_TYPE),
            steps,
        )
        onward = _step(
            rec,
            "build",
            f"MaterialStreams.Add({ONWARD!r})",
            lambda: fs.MaterialStreams.Add(ONWARD),
            steps,
        )
        unit = _step(
            rec,
            "build",
            f"lookup('operation', {args.next_unit!r})",
            lambda: lookup("operation", args.next_unit),
            steps,
        )
        _step(
            rec,
            "build",
            f"{args.next_unit}.FeedStream put {ONWARD!r}",
            lambda: setattr(unit, "FeedStream", onward),
            steps,
        )
        distillate = _step(
            rec,
            "build",
            f"lookup('stream', {args.distillate!r})",
            lambda: lookup("stream", args.distillate),
            steps,
        )
        _step(
            rec,
            "build",
            f"{TEE}.FeedStream put {args.distillate!r}",
            lambda: setattr(tee, "FeedStream", distillate),
            steps,
        )
        _step(
            rec,
            "build",
            f"{TEE}.Products.Add({ONWARD!r})",
            lambda: tee.Products.Add(onward),
            steps,
        )
        section = _step(
            rec,
            "build",
            f"lookup('tray_section', {tray!r})",
            lambda: lookup("tray_section", tray),
            steps,
        )
        _step(
            rec,
            "build",
            f"{tray}.AddFeedStream({TMP!r}, {RETURN_STAGE}, False)",
            lambda: section.AddFeedStream(TMP, RETURN_STAGE, False),
            steps,
        )
        exported = _step(
            rec,
            "build",
            f"MaterialStreams.Item({TMP!r})",
            lambda: fs.MaterialStreams.Item(TMP),
            steps,
        )
        _step(
            rec,
            "build",
            f"{TEE}.Products.Add({TMP!r})",
            lambda: tee.Products.Add(exported),
            steps,
        )
        # The template's two renames: neither ends its build when it fails
        part["renamed"] = _rename(rec, "build", exported, RETURNED, "exported stream")
        copy_obj, copy_found = rec.call(
            "build",
            f"column_flowsheet.MaterialStreams.Item({TMP!r})",
            lambda: lookup("column_flowsheet", args.column).MaterialStreams.Item(TMP),
        )
        part["renamed_copy"] = (
            _rename(rec, "build", copy_obj, RETURNED, "column flowsheet's copy")
            if copy_found
            else None
        )
        read = _object_name(rec, "build", exported, "exported stream")
        returned = read or (RETURNED if part["renamed"] else TMP)
        names = {
            "column": args.column,
            "returned": returned,
            "tray_section": TRAY_SECTION,
            "tee": TEE,
            "onward": [ONWARD],
        }
        part["names"] = names
        part["under_hold"] = read_state(
            rec,
            session,
            lookup,
            args,
            "build",
            "under the hold",
            returned=returned,
            streams=(ONWARD, returned),
        )
    except _Stop as stop:
        part["failed_at"] = str(stop)
    if held:
        part["release"] = _release(rec, session, "build", clock=clock, sleep=sleep)
    part["after_release"] = read_state(
        rec,
        session,
        lookup,
        args,
        "build",
        "after the release",
        returned=returned,
        streams=(ONWARD, returned),
    )
    part["checks"] = built_checks(part["after_release"], args, returned)
    part["built"] = names is not None and all(part["checks"].values())
    part["complete"] = True
    return names


def structure_verdicts(
    calls: Sequence[Mapping[str, Any]],
    lines: Sequence[Mapping[str, Any]],
    returned: str,
) -> dict[str, Any]:
    """Whether every call of the step ran and read back as expected; whether the main
    flowsheet still listed the returned stream after ``DeleteFeedStream`` (the second
    line's read before the removal; null when it was not read); and whether
    ``DeleteFeedStream`` alone took the stream out: true only when the second line was
    not made for ``GONE_BEFORE`` and read back as expected, false when the stream was
    still listed, else null."""
    second = lines[1] if len(lines) > 1 else None
    before = ((second or {}).get("read_back") or {}).get("material_streams_before")
    listed = returned in before if isinstance(before, list) else None
    if second is None:
        alone = None
    elif second.get("note") == reflux_fold.GONE_BEFORE and second.get("ok"):
        alone = True
    elif listed is True:
        alone = False
    else:
        alone = None
    return {
        "structure_ok": len(lines) == len(calls)
        and all(line.get("ok") for line in lines),
        "listed_after_delete": listed,
        "delete_removes_stream": alone,
    }


def fold(
    rec: Recorder,
    session: Any,
    lookup: Callable[[str, str], Any],
    args: argparse.Namespace,
    names: Mapping[str, Any],
    found: dict[str, Any],
    *,
    clock: Callable[[], float],
    sleep: Callable[[float], None],
) -> dict[str, Any]:
    """Part 2: the structure step under the hold, the release, the reads. The part is
    reached only when the hold was taken: the step is never made without it."""
    returned = str(names["returned"])
    calls = reflux_fold.structure_calls(
        SimpleNamespace(folds=(SimpleNamespace(hysys=dict(names)),))
    )
    part = found["fold"] = {
        "reached": False,
        "complete": False,
        "calls": calls,
        "lines": [],
    }
    _, held = rec.call("fold", "hold", session.hold)
    part["held"] = part["reached"] = held
    if held:
        try:
            part["lines"] = reflux_fold.apply_structure(
                session.case,
                calls,
                lookup=lookup,
                log=lambda event, line: rec.log(event, line),
            )
        except SessionError as error:  # a deadline: its lines are kept
            part["lines"] = list(getattr(error, "fold_structure", []))
            raise
        part["release"] = _release(rec, session, "fold", clock=clock, sleep=sleep)
    part.update(structure_verdicts(calls, part["lines"], returned))
    part["after_release"] = read_state(
        rec,
        session,
        lookup,
        args,
        "fold",
        "after the release",
        returned=returned,
        streams=(ONWARD, returned),
    )
    part["checks"] = folded_checks(part["after_release"], args, returned)
    part["folded"] = bool(part["structure_ok"] and all(part["checks"].values()))
    part["complete"] = True
    return part


def one_outlet(
    rec: Recorder,
    session: Any,
    lookup: Callable[[str, str], Any],
    args: argparse.Namespace,
    returned: str,
    fractions: Sequence[float],
    found: dict[str, Any],
    *,
    clock: Callable[[], float],
    sleep: Callable[[float], None],
) -> dict[str, Any]:
    """Part 3: the tee as the fold left it, given a new, known feed; then, when its one
    outlet is not solved, the split (1.0,) written once ``Solver.CanSolve`` reads the
    solver free. The tee is judged only when the release returned and the solve settled,
    and the tee reads the new feed and the one outlet."""
    steps: list[dict[str, Any]] = []
    part = found["tee"] = {"reached": True, "complete": False, "steps": steps}
    _, held = rec.call("tee", "hold", session.hold)
    part["held"] = held
    try:
        if not held:
            raise _Stop("hold")
        fs = _step(rec, "tee", "case.Flowsheet", lambda: session.case.Flowsheet, steps)
        feed = _step(
            rec,
            "tee",
            f"MaterialStreams.Add({FEED!r})",
            lambda: fs.MaterialStreams.Add(FEED),
            steps,
        )
        for member, (value, unit) in FEED_STATE.items():
            _step(
                rec,
                "tee",
                f"{FEED}.{member}.SetValue({value}, {unit!r})",
                lambda m=member, v=value, u=unit: getattr(feed, m).SetValue(v, u),
                steps,
            )
        _step(
            rec,
            "tee",
            f"{FEED}.ComponentMolarFraction.SetValues({list(fractions)}, '')",
            lambda: feed.ComponentMolarFraction.SetValues(list(fractions), ""),
            steps,
        )
        tee = _step(
            rec,
            "tee",
            f"lookup('operation', {TEE!r})",
            lambda: lookup("operation", TEE),
            steps,
        )
        _step(
            rec,
            "tee",
            f"{TEE}.FeedStream put {FEED!r}",
            lambda: setattr(tee, "FeedStream", feed),
            steps,
        )
    except _Stop as stop:
        part["failed_at"] = str(stop)
    if held:
        part["release"] = _release(rec, session, "tee", clock=clock, sleep=sleep)
    state = part["as_left"] = read_state(
        rec,
        session,
        lookup,
        args,
        "tee",
        "with the feed known",
        returned=returned,
        streams=(ONWARD, FEED),
    )
    released = bool(held and part["release"]["released"])
    settled = released and bool(part["release"]["settle"]["idle"])
    fed = (
        "failed_at" not in part
        and state.get("tee_feeds") == [FEED]
        and state.get("tee_outlets") == [ONWARD]
    )
    part["solves_as_left"] = tee_solved(state) if fed and settled else None
    part["solves_after_split"] = None
    if part["solves_as_left"] is False:
        free, read = rec.call(
            "tee",
            "Solver.CanSolve before the split",
            lambda: session.case.Solver.CanSolve,
        )
        if not (read and free is True):
            part["split_one"] = {"put": False, "why": "the solver does not read free"}
        else:
            _, put = rec.call(
                "tee",
                f"{TEE}.SplitsValue put {SPLIT_ONE} with the solver free",
                lambda: setattr(lookup("operation", TEE), "SplitsValue", SPLIT_ONE),
            )
            settle = _wait_idle(rec, session, "tee", clock=clock, sleep=sleep)
            after = read_state(
                rec,
                session,
                lookup,
                args,
                "tee",
                f"after the split {SPLIT_ONE}",
                returned=returned,
                streams=(ONWARD, FEED),
            )
            part["split_one"] = {"put": put, "settle": settle, "state": after}
            part["solves_after_split"] = (
                tee_solved(after) if put and settle["idle"] else None
            )
    part["form"] = (
        "as_left"
        if part["solves_as_left"]
        else ("split_one" if part["solves_after_split"] else None)
    )
    part["complete"] = True
    return part


def measure(
    rec: Recorder,
    session: Any,
    args: argparse.Namespace,
    fractions: Sequence[float],
    found: dict[str, Any],
    *,
    clock: Callable[[], float],
    sleep: Callable[[float], None],
) -> dict[str, Any]:
    """The three parts, filled into ``found`` as they are made: a part that HYSYS left
    before its end stays recorded with ``complete`` false."""
    lookup = make_lookup(session)
    names = build(rec, session, lookup, args, found, clock=clock, sleep=sleep)
    if names is None:
        return found
    folded = fold(rec, session, lookup, args, names, found, clock=clock, sleep=sleep)
    if not folded["reached"]:
        found["tee"] = {"reached": False, "why": "the structure step was not made"}
        return found
    if folded["after_release"].get("tee_outlets") != [ONWARD]:
        found["tee"] = {
            "reached": False,
            "why": "the tee does not read one outlet after the fold",
        }
        return found
    one_outlet(
        rec,
        session,
        lookup,
        args,
        str(names["returned"]),
        fractions,
        found,
        clock=clock,
        sleep=sleep,
    )
    return found


def answers(parts: Mapping[str, Any]) -> dict[str, Any]:
    """The probe's answers, each given only where part ``build`` read back the form the
    fork's template builds (its checks all hold) and the structure step was made: whether
    the step's calls ran and read back as expected, whether ``DeleteFeedStream`` alone
    took the stream out, whether the case reads as the fold leaves it, and whether the
    tee as the fold left it, given a known feed, solves (form ``as_left``, ``split_one``,
    or null). Null where the condition does not hold or the part did not say."""
    build = parts.get("build") or {}
    fold = parts.get("fold") or {}
    tee = parts.get("tee") or {}
    built = build.get("built") is True and fold.get("reached") is True
    folded = built and fold.get("folded") is True
    judged = folded and tee.get("complete") is True
    return {
        "built": build.get("built"),
        "structure_ok": fold.get("structure_ok") if built else None,
        "delete_removes_stream": fold.get("delete_removes_stream") if built else None,
        "folded": fold.get("folded") if built else None,
        "solves_as_left": tee.get("solves_as_left") if judged else None,
        "solves_after_split": tee.get("solves_after_split") if judged else None,
        "one_outlet_form": tee.get("form") if judged else None,
    }


def marker_text(
    args: argparse.Namespace, argv: Sequence[str], utc: str, folder: Path
) -> str:
    stream = command.marker_stream(args.marker)
    return "\n".join(
        [
            f"# HYSYS in use: {stream}, probe 33 (the fold's structure step)",
            "",
            f"- stream: {stream}",
            f"- account: {args.account}",
            f"- command: python tools/hysys_probes/hysys_b_s1_probe33.py {' '.join(argv)}",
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
        "4 session error, 5 a protected hash changed, 8 an error or part fold not "
        "reached, 9 a HYSYS may be left, 11 the wall deadline.",
    )
    parser.add_argument("--case", type=Path, required=True, help="D0's completed.hsc")
    parser.add_argument(
        "--column", required=True, help="the column's HYSYS name in the case"
    )
    parser.add_argument(
        "--distillate",
        required=True,
        help="the column's distillate, its main-flowsheet stream's name",
    )
    parser.add_argument(
        "--next-unit",
        required=True,
        help="the unit with one FeedStream that the distillate feeds",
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


def feed_fractions(record: Path) -> list[float]:
    """An equal share of each component of D0's record (``component_order``)."""
    try:
        data = json.loads(record.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise Refused(f"{record} is not readable JSON: {error}") from error
    order = data.get("component_order") if isinstance(data, Mapping) else None
    if (
        not isinstance(order, list)
        or not order
        or not all(isinstance(c, str) and c for c in order)
    ):
        raise Refused(f"{record} has no component_order (a list of names)")
    return [1.0 / len(order)] * len(order)


def check_inputs(
    args: argparse.Namespace, protected_dir: Path, protected: Mapping[str, str]
) -> list[float]:
    """Refusals before the gate: nothing is written, HYSYS does not start. Returns part
    ``tee``'s feed fractions."""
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
    for flag, value in (
        ("--column", args.column),
        ("--distillate", args.distillate),
        ("--next-unit", args.next_unit),
    ):
        if not value.strip():
            problems.append(f"{flag} is empty")
    if len({args.column, args.distillate, args.next_unit}) < 3:
        problems.append("--column, --distillate and --next-unit name three objects")
    if {args.distillate, args.next_unit, args.column} & OWN_NAMES:
        problems.append("an argument names one of the probe's own objects")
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
    fractions: list[float] = []
    if not case.is_file():
        problems.append(f"--case {case} is no file")
    elif case.name in protected or case.resolve().parent == protected_dir.resolve():
        problems.append(
            f"--case {case} is a protected case: never opened (RULES.md rule 7)"
        )
    else:
        try:
            fractions = feed_fractions(case.parent / RECORD_NAME)
        except Refused as error:
            problems.append(f"--case: D0's record next to it: {error}")
    if not 0 < args.deadline_min <= DEADLINE_MAX_MIN:
        problems.append(f"--deadline-min must lie in (0, {DEADLINE_MAX_MIN}]")
    if problems:
        raise Refused("; ".join(problems))
    return fractions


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
    fractions = check_inputs(args, protected_dir, protected)
    start_utc = command.utc()
    stamp = start_utc.replace("-", "").replace(":", "").split(".")[0].rstrip("Z") + "Z"
    folder = RunFolder(args.run_folder.parent, args.run_folder.name)
    folder.path.mkdir(parents=True)
    log = command.Log(folder.path / "probe33_log.jsonl", clock=clock)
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
        "format": "b-s1-probe33-1",
        "probe": PROBE,
        "start_utc": start_utc,
        "commit": commit,
        "sketch2sim": sketch2sim.__file__,
        "column": args.column,
        "distillate": args.distillate,
        "next_unit": args.next_unit,
        "objects": {
            "tee": TEE,
            "onward": ONWARD,
            "returned": RETURNED,
            "tmp": TMP,
            "feed": FEED,
        },
        "feed": {
            "state": {k: list(v) for k, v in FEED_STATE.items()},
            "fractions": fractions,
        },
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
            watchdog.stage = "probe33"
            copy = folder.path / "case.hsc"
            shutil.copyfile(args.case, copy)
            hashes = {
                "case": sha256_file(args.case),
                "copy": sha256_file(copy),
                "record": sha256_file(args.case.parent / RECORD_NAME),
            }
            log(
                "case_copied",
                {"from": str(args.case), "to": str(copy), "sha256": hashes},
            )
            result["case_sha256"] = hashes["case"]
            result["record_sha256"] = hashes["record"]
            if hashes["case"] != hashes["copy"]:
                raise command.Refused("the copy of the case differs from the case")
            code = _with_session(
                args, copy, fractions, rec, result, watchdog, hooks, log, clock, sleep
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
    result["answers"] = answers(result.get("parts") or {})
    result["calls"] = rec.calls
    result["exit"] = code
    (folder.path / "probe33_result.json").write_text(
        json.dumps(result, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    if gate_passed:  # a refusal at the gate writes nothing outside the run folder
        results_dir.mkdir(parents=True, exist_ok=True)
        with open(
            results_dir / f"probe33_{stamp}.jsonl", "w", encoding="utf-8", newline="\n"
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
    fractions: Sequence[float],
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
    # The session's own start timer never acts before the wall deadline (probe 32's
    # review, finding 1)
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
            code = _work(
                args, copy, fractions, rec, result, watchdog, session, log, clock, sleep
            )
    finally:
        code = _end(session, watchdog, events, log, code)
    return code


def _work(
    args: argparse.Namespace,
    copy: Path,
    fractions: Sequence[float],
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
                    args,
                    fractions,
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
    if code == command.EXIT["ok"] and not result["parts"].get("fold", {}).get(
        "reached"
    ):
        log("fold_not_reached", {"column": args.column})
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
        command.write_hysys_left(watchdog.folder, {"by": "probe33", "left": left})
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
