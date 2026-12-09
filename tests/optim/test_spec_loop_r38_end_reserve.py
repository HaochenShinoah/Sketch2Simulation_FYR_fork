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


def _session_default(name: str) -> float:
    return float(inspect.signature(HysysSession.__init__).parameters[name].default)


def test_the_end_reserve_covers_the_save_the_close_a_worst_quit_and_the_export():
    save_and_close = 2 * stage.OPEN_S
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


RETURNED, ONWARD = "N4", "N5"
RETURNED_KEY, COLUMN_KEY, TEE_KEY = "W4", "Q1", "Q2"


class _PartRemoval:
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
    def __init__(self, how: str):
        super().__init__("feed")
        self.how = how

    def open(self, path):
        case = super().open(path)
        case.Flowsheet.MaterialStreams = _PartRemoval(case, self.how)
        return case


def _fold_on(tmp_path, monkeypatch, how: str):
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
    _end(view, TEE_KEY, "streams_out")["to_unit"] = TEE_KEY


def _from_unit(view: dict) -> None:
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
    assert session.events == [] and calls == []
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
