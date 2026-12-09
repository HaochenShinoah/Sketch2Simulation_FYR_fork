from __future__ import annotations

import dataclasses
import json
from pathlib import Path

import pytest

from sketch2sim.optim.spec_loop import __main__ as command
from sketch2sim.optim.spec_loop import d0_driver

from . import test_spec_loop_reflux_fold as fold_tests
from .standin_fork_build import no_real_hysys  # noqa: F401 - the autouse guard
from .test_spec_loop_fold_wiring import (
    FoldSession,
    fold_folders,
    fork_files,
    fork_run,
    run_stage_d0,
)
from .test_spec_loop_named_stops import (
    LATER_CHECKS,
    SKIP_LINES,
    SKIP_QUESTIONS,
    _arguments,
    _code,
    _stop_of,
    _without_asked,
)
from .test_spec_loop_reflux_fold import record, sheet_of


@pytest.fixture(autouse=True)
def recycle_in_types(monkeypatch):
    entry = '    "expandop": ["expandop"],\n'
    assert entry in fold_tests.HEAD
    monkeypatch.setattr(
        fold_tests,
        "HEAD",
        fold_tests.HEAD.replace(entry, entry + '    "recycle": ["recycle"],\n'),
    )


LOOP_WITH_BLOCK = (
    "add_unit('Q11', 'U11', TYPES['mixerop'])",
    "add_unit('Q12', 'U12', TYPES['teeop'])",
    "add_unit('Q13', 'U13', TYPES['recycle'])",
    "add_stream('W11', 'N11')",
    "add_stream('W12', 'N12')",
    "add_stream('W13', 'N13')",
    "add_stream('W14', 'N14')",
    "add_stream('W15', 'N15')",
    "connect('Q11', 'W11', 'multi_in')",
    "connect('Q11', 'W15', 'multi_in')",
    "connect('Q11', 'W12', 'mixer_out')",
    "connect('Q12', 'W12', 'tee_in')",
    "connect('Q12', 'W13', 'tee_out')",
    "connect('Q12', 'W14', 'tee_out')",
    "connect('Q13', 'W14', 'single_in')",
    "connect('Q13', 'W15', 'single_out')",
)

LOOP_WITHOUT_BLOCK = (
    "add_unit('Q11', 'U11', TYPES['mixerop'])",
    "add_unit('Q12', 'U12', TYPES['teeop'])",
    "add_stream('W11', 'N11')",
    "add_stream('W12', 'N12')",
    "add_stream('W13', 'N13')",
    "add_stream('W15', 'N15')",
    "connect('Q11', 'W11', 'multi_in')",
    "connect('Q11', 'W15', 'multi_in')",
    "connect('Q11', 'W12', 'mixer_out')",
    "connect('Q12', 'W12', 'tee_in')",
    "connect('Q12', 'W13', 'tee_out')",
    "connect('Q12', 'W15', 'tee_out')",
)

SECOND_BLOCK = (
    "add_unit('Q14', 'U14', TYPES['recycle'])",
    "add_stream('W16', 'N16')",
    "connect('Q14', 'W13', 'single_in')",
    "connect('Q14', 'W16', 'single_out')",
)

RECYCLE_QUESTION = {
    "id": "q_drawn_recycle_Q13",
    "about": "Q13",
    "unit": "Q13",
    "unit_name": "U13",
    "inlets": ["W14"],
    "outlets": ["W15"],
    "stream_names": {"W14": "N14", "W15": "N15"},
}


class _Sentinel(d0_driver.D0DriverStop):
    code = "sentinel"


def _record_in(tmp_path, name: str, lines: tuple[str, ...] = (), **options):
    folder = tmp_path / name
    folder.mkdir()
    return record(folder, lines, **options)


def _run_counted(folder, monkeypatch):
    made: list = []
    stage_d0 = command.stage_d0

    def counted(*args, hooks, **kwargs):
        factory = hooks.session_factory
        hooks = dataclasses.replace(
            hooks, session_factory=lambda log: made.append(log) or factory(log)
        )
        return stage_d0(*args, hooks=hooks, **kwargs)

    monkeypatch.setattr(command, "stage_d0", counted)
    session = FoldSession()
    try:
        code, calls = run_stage_d0(folder, monkeypatch, session)
    finally:
        monkeypatch.setattr(command, "stage_d0", stage_d0)
    return code, calls, made, session


def test_a_drawn_recycle_block_is_the_named_stop_drawn_recycle(tmp_path):
    spec, build, view, topology = record(tmp_path, LOOP_WITH_BLOCK)
    assert build.units["Q13"] == d0_driver.ForkUnit("Q13", "U13", "recycle")
    stop = _stop_of(lambda: _arguments(build, view, topology))
    assert _code(stop) == "drawn_recycle"
    kind = getattr(d0_driver, "DrawnRecycle", None)
    assert isinstance(kind, type) and issubclass(kind, d0_driver.D0DriverStop)
    assert kind.code == "drawn_recycle" and isinstance(stop, kind)
    assert _without_asked(stop.questions) == [RECYCLE_QUESTION]
    asked = stop.questions[0]["asked"]
    for word in ("U13", "Q13", "N14", "W14", "N15", "W15"):
        assert word in asked, (word, asked)
    for words in ("as one", "without the block", "no answer", "new fork run"):
        assert words in asked.lower(), (words, asked)
    assert "Q13" in str(stop) and "U13" in str(stop), str(stop)


def test_a_loop_whose_recycle_is_d0s_own_passes(tmp_path):
    spec, build, view, topology = _record_in(tmp_path, "without", LOOP_WITHOUT_BLOCK)
    assert [u.key for u in build.units.values() if u.type == "recycle"] == []
    arguments = _arguments(build, view, topology)
    assert isinstance(arguments, d0_driver.D0Arguments)
    (fold,) = arguments.fold.folds
    assert (fold.column, fold.tee, fold.returned) == ("Q1", "Q2", "W4")
    spec, build, view, topology = _record_in(tmp_path, "with", LOOP_WITH_BLOCK)
    assert _code(_stop_of(lambda: _arguments(build, view, topology))) == "drawn_recycle"


def test_each_drawn_block_is_asked_once_in_the_builds_order(tmp_path):
    spec, build, view, topology = record(tmp_path, (*SECOND_BLOCK, *LOOP_WITH_BLOCK))
    stop = _stop_of(lambda: _arguments(build, view, topology))
    assert _code(stop) == "drawn_recycle"
    assert _without_asked(stop.questions) == [
        {
            "id": "q_drawn_recycle_Q14",
            "about": "Q14",
            "unit": "Q14",
            "unit_name": "U14",
            "inlets": ["W13"],
            "outlets": ["W16"],
            "stream_names": {"W13": "N13", "W16": "N16"},
        },
        RECYCLE_QUESTION,
    ]


@pytest.mark.parametrize(("lines", "product", "code"), LATER_CHECKS)
def test_drawn_recycle_comes_before_every_later_check(tmp_path, lines, product, code):
    sheet = sheet_of(product)
    builds = {
        name: _record_in(tmp_path, name, (*head, *lines, *loop))
        for name, head, loop in (
            ("control", SKIP_LINES[:2], LOOP_WITHOUT_BLOCK),
            ("block", SKIP_LINES[:2], LOOP_WITH_BLOCK),
            ("skips", SKIP_LINES, LOOP_WITH_BLOCK),
        )
    }

    def code_of(name: str) -> str | None:
        spec, build, view, topology = builds[name]
        return _code(_stop_of(lambda: _arguments(build, view, topology, sheet=sheet)))

    assert code_of("control") == code
    assert code_of("block") == "drawn_recycle"
    assert code_of("skips") == "fork_skipped"


def test_stage_d0_stops_drawn_recycle_before_the_session(tmp_path, monkeypatch):
    control, _, _ = fork_run(tmp_path / "control", LOOP_WITHOUT_BLOCK)
    code, calls, made, session = _run_counted(control, monkeypatch)
    assert code == command.EXIT["ok"]
    assert len(made) == 1 and session.events[0] == "start" and len(calls) == 1
    assert len(fold_folders(control)) == 1

    folder, spec, build = fork_run(tmp_path / "drawn", LOOP_WITH_BLOCK)
    before = fork_files(folder)
    code, calls, made, session = _run_counted(folder, monkeypatch)
    assert code == command.EXIT["named_stop"] == 6
    questions = json.loads((Path(folder.path) / "questions.json").read_text("utf-8"))
    assert questions["stop"] == "drawn_recycle"
    assert _without_asked(questions["questions"]) == [RECYCLE_QUESTION]
    assert made == [] and session.events == [] and calls == []
    assert fold_folders(folder) == []
    assert fork_files(folder) == before


def test_one_helper_holds_fork_skipped_and_drawn_recycle(tmp_path):
    helper = getattr(d0_driver, "stop_on_fork_build", None)
    assert callable(helper)
    builds = {
        name: _record_in(tmp_path, name, lines)[1]
        for name, lines in (
            ("plain", ()),
            ("skips", SKIP_LINES),
            ("block", LOOP_WITH_BLOCK),
            ("both", (*SKIP_LINES, *LOOP_WITH_BLOCK)),
        )
    }
    assert helper(builds["plain"]) is None
    stop = _stop_of(lambda: helper(builds["skips"]))
    assert isinstance(stop, d0_driver.ForkSkipped)
    assert _without_asked(stop.questions) == SKIP_QUESTIONS
    stop = _stop_of(lambda: helper(builds["block"]))
    assert _code(stop) == "drawn_recycle"
    assert _without_asked(stop.questions) == [RECYCLE_QUESTION]
    assert _code(_stop_of(lambda: helper(builds["both"]))) == "fork_skipped"


def test_d0_arguments_stops_through_the_helper_on_the_folded_build(
    tmp_path, monkeypatch
):
    seen: list = []

    def helper(build):
        seen.append(build)
        raise _Sentinel("the stand-in helper")

    monkeypatch.setattr(d0_driver, "stop_on_fork_build", helper, raising=False)
    spec, build, view, topology = _record_in(tmp_path, "plain", LOOP_WITH_BLOCK)
    stop = _stop_of(lambda: _arguments(build, view, topology))
    assert isinstance(stop, _Sentinel), stop
    (got,) = seen
    assert "W4" in build.streams and "W4" not in got.streams
    assert got.column_feeds["Q1"] == ["W1"] and "Q13" in got.units

    spec, build, view, topology = _record_in(tmp_path, "kept", way=("heaterop",))
    stop = _stop_of(lambda: _arguments(build, view, topology))
    assert _code(stop) == "drawn_reflux_return" and len(seen) == 1

    spec, build, view, topology = _record_in(tmp_path, "read", tee=False)
    stop = _stop_of(lambda: _arguments(build, view, topology, ir=False))
    assert isinstance(stop, _Sentinel) and seen[-1] is build


def test_fork_skippeds_question_says_no_answer_is_read_and_the_way_on(tmp_path):
    spec, build, view, topology = record(tmp_path, SKIP_LINES)
    stop = _stop_of(lambda: _arguments(build, view, topology))
    assert _code(stop) == "fork_skipped"
    assert _without_asked(stop.questions) == SKIP_QUESTIONS
    for question in stop.questions:
        asked = question["asked"]
        for word in (question["unit"], question["stream"], question["reason"]):
            assert word in asked, (word, asked)
        lower = asked.lower()
        for words in (
            "no answer",
            "is read",
            "a drawing in which the stream has its place",
            "for a fired heater: one burner feed, or none",
            "new fork run",
        ):
            assert words in lower, (words, asked)
        assert "where does this stream connect" not in lower, asked


def test_two_column_feeds_says_what_a_reflux_return_is(tmp_path):
    lines = ("add_stream('W16', 'N16')", "connect_column_feed('Q1', 'W16', stage=3)")
    spec, build, view, topology = record(tmp_path, lines)
    stop = _stop_of(lambda: _arguments(build, view, topology))
    assert _code(stop) == "two_column_feeds"
    (question,) = stop.questions
    assert question["feeds"] == ["N1", "N16"]
    asked = question["asked"]
    assert asked.startswith("which single stream feeds the column"), asked
    lower = asked.lower()
    for words in (
        "a stream that comes back from the column's own overhead is a reflux return",
        "the fold takes a return out only when its way holds",
        "pumps, valves and mixers with one inlet",
    ):
        assert words in lower, (words, asked)
