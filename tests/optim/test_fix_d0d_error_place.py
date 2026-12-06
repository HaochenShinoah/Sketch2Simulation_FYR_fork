"""Stand-in tests of FIX-D0D, task 1: stage d0 logs the place of a raise.

The chain's public stop record of a stopped stage (``tools/sprint/run_case.py``,
``error_class_and_code``) names the code file and its line from the last ``File "...",
line N`` that the stage's own log lines carry. Before this mend two ends of stage d0 logged
a text alone, so the record named the command's module and no line:

- the event ``d0_error`` (a ``CompletionError`` of D0) logged the error's text alone;
- a fold whose structure step did not hold logged ``fold_failed`` with a text alone, and an
  error that the step caught (a COM error of a call or of a read) was kept as a text alone.

Now ``d0_error`` carries the spec loop's ``error_record`` (class, text, traceback) with the
whole text, ``fold_failed`` carries the class, the text and the traceback of the line that
found the part that did not hold, and each error that the step catches keeps its traceback
beside its text. The fork's build and the session are the neutral stand-ins of
``test_spec_loop_fold_wiring`` and ``test_spec_loop_reflux_fold``. No HYSYS, no model call.

Correction B (the advising session's review of ``6c17360``): the one read whose failure the
fold tolerates, the tray section's ``FeedStages``, keeps its text alone, as at the ruled
commit. Else a stage that ends with an exit that logs no traceback of its own (``stop_b``)
would take the place of that read as its code place.
"""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from sketch2sim.optim.completion import CompletionError
from sketch2sim.optim.settings import loader
from sketch2sim.optim.spec_loop import __main__ as command
from sketch2sim.optim.spec_loop import d0_driver as drv
from sketch2sim.optim.spec_loop import reflux_fold as rf
from sketch2sim.optim.spec_loop.status import make_lookup
from tests.optim import c_r_helpers

from .standin_fork_build import (
    ManualTimers,
    no_real_hysys,  # noqa: F401 - the autouse guard
)
from .test_spec_loop_fold_wiring import (
    RUN_ID,
    FoldSession,
    _make,
    _plan,
    _timeouts,
    events,
    fork_run,
)
from .test_spec_loop_reflux_fold import (
    ComFailure,
    StandinCase,
    _folded,
    basis_of,
    sheet_of,
)

run_case = c_r_helpers.load_run_case()
HERE = Path(__file__).resolve()
D0_DRIVER = Path(drv.__file__).resolve()
REFLUX_FOLD_TESTS = HERE.parent / "test_spec_loop_reflux_fold.py"


def _stage_d0(folder, monkeypatch, session, d0_run, *, sheet=None):
    """``stage_d0`` with D0 replaced by ``d0_run`` and the basis block given (the frame of
    ``test_spec_loop_fold_wiring.run_stage_d0``); returns the exit code."""
    log = command.Log(Path(folder.path) / "spec_loop_log.jsonl")
    root = Path(folder.path).parent
    gate = command.Gate(root / "HYSYS_IN_USE_T.md", root, {}, log, "")
    watchdog = command.Watchdog(
        600.0,
        folder=folder,
        log=log,
        gate=gate,
        timer=ManualTimers(),
        exit_fn=lambda code: None,
        kill_tree=lambda pid: {"returncode": 0},
    )
    monkeypatch.setattr(command.d0_driver, "run", d0_run)
    monkeypatch.setattr(command.d0_driver, "load_basis_block", lambda path: basis_of([]))
    hooks = command.Hooks(
        fork_build=None,
        session_factory=lambda lg: session,
        process_table=None,
        protected_dir=root,
        timeouts={k: 60.0 for k in command.D0_TIMEOUTS},
    )
    return command.stage_d0(
        folder,
        sheet if sheet is not None else sheet_of(),
        loader.TEMPLATE_PATH,
        log,
        run_id=RUN_ID,
        hooks=hooks,
        gate=gate,
        watchdog=watchdog,
    )


def _public_place(folder, exit_code: int) -> str:
    """What the chain's public stop record names as the code place of stage d0, read from
    the stage's log as ``run_case.run_stage`` reads it (no error output of the child)."""
    log_text = (Path(folder.path) / "spec_loop_log.jsonl").read_text(encoding="utf-8")
    result = run_case.ChildResult(
        child="d0", exit_code=exit_code, started="", ended="", deadline_s=60.0
    )
    klass, location = run_case.error_class_and_code("d0", result, log_text)
    assert klass == "error_exit"
    return location


def _source_line(path: Path, line: str) -> str:
    return path.read_text(encoding="utf-8").splitlines()[int(line) - 1]


def _last_frame(traceback_text: str) -> tuple[str, str]:
    frames = run_case._TRACE_FRAME.findall(traceback_text)
    assert frames, traceback_text
    return frames[-1]


# -- d0_error ---------------------------------------------------------------------------------


def _raise_completion_error(session, **kwargs):
    raise CompletionError("D0 found the fork's build incomplete: " + "x" * 600)


def test_a_d0_error_logs_its_class_its_whole_text_and_the_place_of_its_raise(
    tmp_path, monkeypatch
):
    folder, spec, build = fork_run(tmp_path, returns=0)
    session = FoldSession()
    code = _stage_d0(
        folder, monkeypatch, session, _raise_completion_error, sheet=sheet_of(product="W4")
    )
    assert code == command.EXIT["error"] and session.events == ["start", "quit"]
    (logged,) = [e for e in events(folder) if e["event"] == "d0_error"]
    assert logged["class"] == "CompletionError"
    # the whole text, as before the mend (no cut at 500 characters)
    assert logged["error"].endswith("x" * 600)
    path, line = _last_frame(logged["traceback"])
    assert Path(path).resolve() == HERE
    assert "raise CompletionError(" in _source_line(HERE, line)
    # the chain's public stop record now names this file and the line of the raise
    place = _public_place(folder, code)
    assert place == f"{HERE.relative_to(run_case.REPO).as_posix()}:{line}"


# -- a fold whose structure step did not hold -------------------------------------------------


def test_a_fold_that_reads_back_wrong_logs_the_line_that_found_it(tmp_path, monkeypatch):
    folder, spec, build = fork_run(tmp_path)
    session = FoldSession("keeps")  # DeleteFeedStream returns and changes nothing
    code = _stage_d0(folder, monkeypatch, session, _raise_completion_error)
    assert code == command.EXIT["error"]
    (failed,) = [e for e in events(folder) if e["event"] == "fold_failed"]
    assert failed["class"] == "FoldFailed"
    assert "structure step" in failed["error"]
    path, line = _last_frame(failed["traceback"])
    assert Path(path).resolve() == D0_DRIVER
    assert "raise FoldFailed(" in _source_line(D0_DRIVER, line)
    place = _public_place(folder, code)
    assert place == f"{D0_DRIVER.relative_to(run_case.REPO).as_posix()}:{line}"


def _failed_events(logged):
    return [data for event, data in logged if event == "fold_failed"]


def _make_logged(session, plan, **options):
    logged: list[tuple[str, dict]] = []
    structure = drv.make_fold(
        session,
        plan,
        timeouts=options.pop("timeouts", _timeouts()),
        log=lambda event, data: logged.append((event, data)),
        **options,
    )
    return structure, logged


class _Clock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds


def _refusing_registry():
    class Registry:
        def check(self, uses):
            return [f"{k}.{m} ({a}) is not verified" for k, m, a in uses if m == "IsSolving"]

    return Registry()


ENDS = [
    pytest.param(lambda: ({}, FoldSession("keeps")), "structure step", id="structure"),
    pytest.param(
        lambda: ({"timeouts": _timeouts(structure_release_s=1.0)}, FoldSession(solving=(True,) * 100)),
        "IsSolving",
        id="solver_busy",
    ),
    pytest.param(
        lambda: ({}, FoldSession(after_release=lambda case: case.feeds.append("N4"))),
        "does not read as the fold leaves it",
        id="read_back",
    ),
    pytest.param(
        lambda: ({"timeouts": _timeouts(save_wait_s=1.0)}, FoldSession(save="none")),
        "SaveAs",
        id="no_file",
    ),
    pytest.param(
        lambda: ({"registry": _refusing_registry()}, FoldSession()),
        "refused before any call",
        id="refused",
    ),
]


@pytest.mark.parametrize(("make", "words"), ENDS)
def test_each_part_that_does_not_hold_logs_the_line_that_found_it(tmp_path, make, words):
    options, session = make()
    clock = _Clock()
    if "registry" not in options:
        options.update(clock=clock, sleep=clock.sleep)
    structure, logged = _make_logged(session, _plan(tmp_path), **options)
    assert structure["ok"] is False and words in structure["error"]
    (failed,) = _failed_events(logged)
    # the text as before, with the class and the place beside it
    assert failed["error"] == structure["error"]
    assert failed["class"] == "FoldFailed"
    path, line = _last_frame(failed["traceback"])
    assert Path(path).resolve() == D0_DRIVER
    assert "raise FoldFailed(" in _source_line(D0_DRIVER, line)


def test_the_parts_that_do_not_hold_are_found_on_lines_of_their_own(tmp_path):
    places = set()
    for index, param in enumerate(ENDS):
        make, words = param.values
        options, session = make()
        clock = _Clock()
        if "registry" not in options:
            options.update(clock=clock, sleep=clock.sleep)
        structure, logged = _make_logged(
            session, _plan(tmp_path / str(index)), **options
        )
        (failed,) = _failed_events(logged)
        places.add(_last_frame(failed["traceback"]))
    assert len(places) == len(ENDS)


def test_a_fold_that_holds_logs_no_failure(tmp_path):
    structure, logged = _make(FoldSession(), _plan(tmp_path))
    assert structure["ok"] is True and "fold_failed" not in logged


# -- an error that the structure step catches keeps the place of its raise ------------------


def _apply(case, calls):
    logged: list[tuple[str, dict]] = []
    lookup = make_lookup(SimpleNamespace(case=case))
    lines = rf.apply_structure(
        case, calls, lookup=lookup, log=lambda event, line: logged.append((event, json.loads(json.dumps(line))))
    )
    return lines, logged


def test_a_call_that_raises_keeps_the_place_of_its_raise_beside_its_text(tmp_path):
    case = StandinCase("fails")  # the tray section's DeleteFeedStream raises a COM error
    lines, logged = _apply(case, rf.structure_calls(_folded(tmp_path)))
    (line,) = lines
    assert line["ok"] is False and line["error"].startswith("ComFailure")
    path, number = _last_frame(line["traceback"])
    assert Path(path).resolve() == REFLUX_FOLD_TESTS
    assert 'raise ComFailure("DeleteFeedStream: E_FAIL")' in _source_line(
        REFLUX_FOLD_TESTS, number
    )
    # the logged line is the line of the record
    assert [data for _, data in logged] == lines


class _Unreadable:
    @property
    def Names(self):
        raise ComFailure("AttachedFeeds.Names: E_FAIL")


def test_a_read_that_raises_keeps_the_place_of_its_raise_beside_its_text(tmp_path):
    case = StandinCase("both")
    column = case.Flowsheet.Operations._items["U1"]
    column.AttachedFeeds = _Unreadable()
    lines, logged = _apply(case, rf.structure_calls(_folded(tmp_path)))
    read = lines[0]["read_back"]["attached_feeds"]
    assert lines[0]["ok"] is False and read["error"].startswith("ComFailure")
    path, number = _last_frame(read["traceback"])
    assert Path(path).resolve() == HERE
    assert 'raise ComFailure("AttachedFeeds.Names: E_FAIL")' in _source_line(HERE, number)


def test_a_read_after_the_release_that_raises_keeps_the_place_of_its_raise(tmp_path):
    def lose_outlets(case):
        case.outlets = None  # AttachedProducts.Names raises a TypeError

    session = FoldSession(after_release=lose_outlets)
    structure, logged = _make(session, _plan(tmp_path))
    (read,) = structure["read_back"]
    assert read["tee_outlets"]["error"].startswith("TypeError")
    path, number = _last_frame(read["tee_outlets"]["traceback"])
    assert Path(path).resolve() == REFLUX_FOLD_TESTS
    assert "return tuple(self._read())" in _source_line(REFLUX_FOLD_TESTS, number)


# -- a read whose failure the fold tolerates leaves no place (correction B) -------------------


class _StagesUnreadable(FoldSession):
    """``FoldSession`` whose case cannot read its tray section's ``FeedStages``: the one
    read of the fold whose failure fails no check (``reflux_fold._apply`` in the structure
    step, ``d0_driver.folded_form`` after the release)."""

    def open(self, path):
        case = super().open(path)
        case.stages = {}  # FeedStages.Names raises a KeyError
        return case


def _stop_b(session, **kwargs):
    return SimpleNamespace(outcome="stop_b", record=None, case=None, close="returned")


def _unescaped(log_text: str) -> str:
    """The log's text as ``run_case.error_class_and_code`` reads it (a traceback logged
    inside JSON has its quotes and backslashes escaped)."""
    return log_text.replace("\\\\", "\x00").replace('\\"', '"').replace("\x00", "\\")


def test_a_fold_that_holds_with_a_failed_feed_stages_read_gives_stop_b_no_place(
    tmp_path, monkeypatch
):
    folder, spec, build = fork_run(tmp_path)
    code = _stage_d0(folder, monkeypatch, _StagesUnreadable(), _stop_b)
    assert code == command.EXIT["stop_b"]
    logged = events(folder)
    (record,) = [e for e in logged if e["event"] == "fold_record"]
    assert record["ok"] is True  # the failed read fails no check: the fold holds
    # the failed read is kept as its text alone, in the structure step and after the
    # release, as at the ruled commit
    stages = [
        e["read_back"]["feed_stages"]
        for e in logged
        if e["event"] == "fold_structure" and "feed_stages" in e["read_back"]
    ]
    (back,) = [e for e in logged if e["event"] == "fold_read_back"]
    stages += [read["feed_stages"] for read in back["read_back"]]
    assert len(stages) == 2
    assert all(set(read) == {"error"} for read in stages), stages
    assert all(read["error"].startswith("KeyError") for read in stages)
    # so the stage's log holds no frame, and the public record of stop_b names the
    # command's module without a line, not the place of the tolerated read
    log_text = (Path(folder.path) / "spec_loop_log.jsonl").read_text(encoding="utf-8")
    assert 'File "' not in _unescaped(log_text)
    assert run_case._TRACE_FRAME.findall(_unescaped(log_text)) == []
    result = run_case.ChildResult(
        child="d0", exit_code=code, started="", ended="", deadline_s=60.0
    )
    klass, location = run_case.error_class_and_code("d0", result, log_text)
    assert (klass, location) == ("stop_b", "sketch2sim/optim/spec_loop/__main__.py")
