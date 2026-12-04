"""Task H10 of B-S1's helper sessions (amendment 22, 22.8, items 4 and 9; 22.4, item 5):
the stand-in test of ``stage.END_RESERVE_S``, and R38's three cases.

The interface is B-S1's (``B-S1.md``, section H10, at cbd074b). The end reserve is what
stage ``loop`` keeps from the wall deadline after the loop. It must cover the save of
``built.hsc``, the close of the case, a worst quit of the session and the export, which has
no deadline of its own. Each term is read from the code. The test reads the new constant
``stage.EXPORT_MEASURED_S`` with ``getattr``, so on the code before it the test fails at
its own assertion.

R38 (REVIEW_C.md, at 182f17f of ``sprint/c-review``): no test failed when the read-back
after the fold's removal of the stream, or step 7's ends check, was taken out of
``reflux_fold.py``. Cases (a) and (b) run stage ``d0``'s structure step on a stand-in
whose ``Remove`` makes only part of the removal; case (c) gives stage ``d0`` a step 7 with
other ends of the returned stream. They use the stand-ins of
``test_spec_loop_fold_wiring.py`` and ``test_spec_loop_reflux_fold.py``, imported, not
edited. No HYSYS, no model call.
"""

from __future__ import annotations

import inspect
import json
from pathlib import Path

import pytest

from sketch2sim.optim.completion_run import IR_FILES
from sketch2sim.optim.hysys import HysysSession
from sketch2sim.optim.spec_loop import __main__ as command
from sketch2sim.optim.spec_loop import reflux_fold as rf
from sketch2sim.optim.spec_loop import stage

from .standin_fork_build import no_real_hysys  # noqa: F401 - the autouse guard
from .test_spec_loop_fold_wiring import (
    FOLD_DIR,
    FOLD_RECORD,
    FoldSession,
    driver_record,
    events,
    fold_folders,
    fork_files,
    fork_run,
    run_stage_d0,
)

EXPORT_SPAN_S = 0.311
"""What runs after the save of ``built.hsc`` with no deadline of its own, as B-S1 measured
it in its task 7 (``B-S1.md``, section H10): from the event ``save_as`` (t 107.597 s) to
the event ``built`` (t 107.908 s) of loop run 20261202T234216Z-9b8344, in
``runs\\new_p5_20261202T2313Z\\spec_loop_log.jsonl`` on machine B. The span holds the
lookup, the export parts, the done read, the close and the hash of ``built.hsc``. The close
is counted again under its own deadline, on the safe side. A run folder is not in git, so
no test reads it."""


def _session_default(name: str) -> float:
    """A default of ``HysysSession.__init__``. Stage ``loop``'s command builds its session
    with the defaults (``HysysSession(log=lg)`` in ``spec_loop/__main__.py``)."""
    return float(inspect.signature(HysysSession.__init__).parameters[name].default)


def test_the_end_reserve_covers_the_save_the_close_a_worst_quit_and_the_export():
    # The save of built.hsc and the close of the case each run under
    # session.deadline(stage.OPEN_S).
    save_and_close = 2 * stage.OPEN_S
    # A worst quit: Quit under its watchdog for up to quit_wait_s, then up to quit_wait_s
    # for the process to leave after a Quit that returned, then a kill and up to
    # kill_wait_s (HysysSession._end_own_process). The process table's own commands are
    # not counted here (amendment 22, 22.4, item 5; B-S1.md, section H10); since
    # amendment 26, 26.9, item 4, test_spec_loop_end_reserve_quit.py counts them.
    worst_quit = 2 * _session_default("quit_wait_s") + _session_default("kill_wait_s")
    export = getattr(stage, "EXPORT_MEASURED_S", None)
    needed = save_and_close + worst_quit + (EXPORT_SPAN_S if export is None else export)
    today = (
        f"END_RESERVE_S {stage.END_RESERVE_S} s against the save and the close"
        f" {save_and_close} s + a worst quit {worst_quit} s + the export"
        f" {EXPORT_SPAN_S if export is None else export} s = {needed} s"
    )
    assert export is not None and export >= EXPORT_SPAN_S, (
        f"stage.EXPORT_MEASURED_S is {export!r}: it is the export's measured time, at"
        f" least {EXPORT_SPAN_S} s; {today}"
    )
    assert stage.END_RESERVE_S >= needed, today


# -- R38: the structure step's read-back, and step 7's ends ----------------------------------

RETURNED, ONWARD = "N4", "N5"
"""The build's names of the returned stream and of the tee's onward outlet, as the
stand-in case holds them (``StandinCase``: the column U1 with the feeds N1 and N4, the
tee U2 with the outlets N4 and N5)."""
RETURNED_KEY, COLUMN_KEY, TEE_KEY = "W4", "Q1", "Q2"
"""The same return in the stand-in record's step 7: the stream's id and the unit ids of
the column and of the tee."""


class _PartRemoval:
    """The main flowsheet's ``MaterialStreams`` of a stand-in case whose ``Remove`` makes
    only part of the removal. "stays": the stream stays in the main flowsheet and leaves
    the tee's outlets (case (a)). "tee_keeps": the stream leaves the main flowsheet and
    stays among the tee's outlets (case (b))."""

    def __init__(self, case, how: str):
        self._case, self._how = case, how

    @property
    def Names(self):
        self._case.calls.append("MaterialStreams.Names")
        return tuple(self._case.streams)

    def Remove(self, name):
        self._case.calls.append(f"MaterialStreams.Remove({name})")
        if self._how == "stays":
            self._case.outlets.remove(name)
        else:
            self._case.streams.remove(name)


class PartRemovalSession(FoldSession):
    """``FoldSession`` in mode "feed": the tray section's ``DeleteFeedStream`` takes the
    returned feed off the column only, so the structure step makes its ``Remove``. That
    ``Remove`` makes only part of the removal (:class:`_PartRemoval`)."""

    def __init__(self, how: str):
        super().__init__("feed")
        self.how = how

    def open(self, path):
        case = super().open(path)
        case.Flowsheet.MaterialStreams = _PartRemoval(case, self.how)
        return case


def _fold_on(tmp_path, monkeypatch, how: str):
    """Stage ``d0`` on a stand-in run folder with one fold, its structure step on a
    :class:`PartRemovalSession`: the exit code, D0's calls, the session and the fold
    record's ``structure``."""
    folder, spec, build = fork_run(tmp_path)
    before = fork_files(folder)
    session = PartRemovalSession(how)
    code, calls = run_stage_d0(folder, monkeypatch, session)
    assert fork_files(folder) == before
    out = folder.fork_output_dir / FOLD_DIR
    record = json.loads((out / FOLD_RECORD).read_text(encoding="utf-8"))
    assert driver_record(folder)["fold"] == record
    return code, calls, session, record["structure"]


def _the_fold_does_not_pass(code, calls, session, structure) -> dict:
    """The structure step ends at the removal's line, which reads back wrong: no release
    and no save, the case is closed, the error exit, and D0 does not run. Returns the
    removal's line."""
    assert code == command.EXIT["error"] and calls == []
    assert session.events == ["start", "open", "hold", "close", "quit"]
    assert structure["ok"] is False and "structure step" in structure["error"]
    assert structure["released"] is False and structure["saved"] is False
    assert structure["closed"] is True
    delete, remove = structure["lines"]
    assert (delete["made"], delete["ok"]) == (True, True)
    assert (remove["made"], remove["ok"]) == (True, False)
    assert RETURNED in remove["error"]
    return remove


def test_r38_a_a_removal_that_leaves_the_stream_in_the_flowsheet_fails_the_fold(
    tmp_path, monkeypatch
):
    code, calls, session, structure = _fold_on(tmp_path, monkeypatch, "stays")
    remove = _the_fold_does_not_pass(code, calls, session, structure)
    assert RETURNED in remove["read_back"]["material_streams"]
    assert remove["read_back"]["tee_outlets"] == [ONWARD]


def test_r38_b_a_tee_that_still_reads_the_returned_stream_fails_the_fold(
    tmp_path, monkeypatch
):
    code, calls, session, structure = _fold_on(tmp_path, monkeypatch, "tee_keeps")
    remove = _the_fold_does_not_pass(code, calls, session, structure)
    assert RETURNED not in remove["read_back"]["material_streams"]
    assert sorted(remove["read_back"]["tee_outlets"]) == [RETURNED, ONWARD]


def _end(view: dict, unit_id: str, side: str) -> dict:
    (unit,) = [u for u in view["units_unit_view"] if u["unit_id"] == unit_id]
    (stream,) = [s for s in unit[side] if s["id"] == RETURNED_KEY]
    return stream


def _to_unit(view: dict) -> None:
    """Step 7 lists the returned stream out of the tee to the tee, not to the column."""
    _end(view, TEE_KEY, "streams_out")["to_unit"] = TEE_KEY


def _from_unit(view: dict) -> None:
    """Step 7 lists the returned stream into the column from the column, not the tee."""
    _end(view, COLUMN_KEY, "streams_in")["from_unit"] = COLUMN_KEY


@pytest.mark.parametrize("edit", [_to_unit, _from_unit], ids=["to_unit", "from_unit"])
def test_r38_c_step_7_with_other_ends_of_the_returned_stream_stops_before_any_call(
    tmp_path, monkeypatch, edit
):
    folder, spec, build = fork_run(tmp_path)
    path = folder.fork_log_dir / IR_FILES[0]
    view = json.loads(path.read_text(encoding="utf-8"))
    edit(view)
    path.write_text(json.dumps(view, indent=2) + "\n", encoding="utf-8")
    before = fork_files(folder)
    session = FoldSession()
    code, calls = run_stage_d0(folder, monkeypatch, session)
    assert code == command.EXIT["named_stop"]
    assert session.events == [] and calls == []  # no HYSYS call, no D0
    assert fold_folders(folder) == [] and fork_files(folder) == before
    questions = json.loads(
        (Path(folder.path) / "questions.json").read_text(encoding="utf-8")
    )
    assert questions["stop"] == rf.REFLUX_CODE
    (question,) = questions["questions"]
    assert question["reason"] == "not_in_ir"
    (problem,) = question["problems"]
    assert problem.startswith(f"step 7's ends of {RETURNED_KEY!r} are ")
    assert [e["event"] for e in events(folder)] == ["named_stop"]
