"""Stand-in tests of the named stops of the fork's build itself (amendment 26, 26.6, items 4
to 6, and 26.7, item 7; B-S1's message of 3 Dec, 03:59 UTC, to its third helper session).

26.6, item 4, the stop ``drawn_recycle``. A Recycle block that the drawing itself holds is
built by the fork as a unit of type ``recycle``. D0 places its own Recycle on every loop
that it tears, so such a loop would hold two, and no order of the chain closes or reads
the drawn one. ``d0_driver.d0_arguments`` raises ``DrawnRecycle`` (a ``D0DriverStop`` with
the code ``drawn_recycle``, not ``long_order``) before the HYSYS session, with one question
for each such unit: it names the block and its two streams and says what to change (draw
the two streams as one, without the block). A loop that the drawing leaves to D0 holds no
unit of type ``recycle`` in the fork's build, and passes.

26.6, item 5: one helper, ``d0_driver.stop_on_fork_build(build)``, holds that stop and
``fork_skipped`` (the skips first). ``d0_arguments`` calls it on the folded build, after the
fold and the check of a drawn reflux return, before every other check. Stage loop's call
(after it has read the fork record, before its session) is B-S1's, with its own test.

26.6, item 6, and 26.7, item 7: the question texts of ``fork_skipped`` and of
``two_column_feeds``.

Each test fails at its own assertion on the code before the change (2122439): a name that
the code does not have yet is read with ``getattr``, and a stop that is not raised gives
None, so that no test stops at collection or on an exception of its own.

Neutral ids only: the stand-in shapes of ``test_spec_loop_reflux_fold`` (column Q1, its tee
Q2, ...; streams W1, ...; HYSYS names U1, ... and N1, ...), with the fork template's entry
``"recycle": ["recycle"]`` added to the stand-in script's ``TYPES``, and stage d0 as
``test_spec_loop_fold_wiring.run_stage_d0`` drives it. No HYSYS, no model call.
"""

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
    """The stand-in script's ``TYPES`` with the fork template's own entry for a Recycle
    block, ``"recycle": ["recycle"]`` (``sketch2sim/instructions/hysys_template_base.py``)."""
    entry = '    "expandop": ["expandop"],\n'
    assert entry in fold_tests.HEAD
    monkeypatch.setattr(
        fold_tests,
        "HEAD",
        fold_tests.HEAD.replace(entry, entry + '    "recycle": ["recycle"],\n'),
    )


# -- the stand-in loops -------------------------------------------------------------------------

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
"""A loop beside the column, drawn with a Recycle block: the mixer Q11 takes the fresh
stream W11 and the stream W15, the tee Q12 splits the mixer's outlet W12 into W13 (onward)
and W14, and the block Q13 (U13) takes W14 and gives W15 back to the mixer. The roles are
the fork template's (``PORTS``)."""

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
"""The same loop drawn as the question asks: its two streams W14 and W15 as one stream
(W15), without the block. D0 tears this loop and places its own Recycle there, in its
record; the fork's build holds no unit of type ``recycle``."""

SECOND_BLOCK = (
    "add_unit('Q14', 'U14', TYPES['recycle'])",
    "add_stream('W16', 'N16')",
    "connect('Q14', 'W13', 'single_in')",
    "connect('Q14', 'W16', 'single_out')",
)
"""A second Recycle block, on the loop's onward stream W13. Put before
:data:`LOOP_WITH_BLOCK`, its ``add_unit`` comes first in the script."""

RECYCLE_QUESTION = {
    "id": "q_drawn_recycle_Q13",
    "about": "Q13",
    "unit": "Q13",
    "unit_name": "U13",
    "inlets": ["W14"],
    "outlets": ["W15"],
    "stream_names": {"W14": "N14", "W15": "N15"},
}
"""The question of the block Q13, without its ``asked``."""


class _Sentinel(d0_driver.D0DriverStop):
    code = "sentinel"


def _record_in(tmp_path, name: str, lines: tuple[str, ...] = (), **options):
    folder = tmp_path / name
    folder.mkdir()
    return record(folder, lines, **options)


def _run_counted(folder, monkeypatch):
    """``run_stage_d0`` with its session factory counted: the exit code, D0's calls, the
    factory's calls and the stand-in session."""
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


# -- 26.6, item 4: the stop drawn_recycle ---------------------------------------------------------


def test_a_drawn_recycle_block_is_the_named_stop_drawn_recycle(tmp_path):
    """Rule (26.6, item 4): a unit of type ``recycle`` in the fork's build stops
    ``drawn_recycle`` in ``d0_arguments`` (``DrawnRecycle``, a ``D0DriverStop``; not the code
    ``long_order``), with one question that names the block and its two streams and says
    what to change: the two streams drawn as one, without the block, then a new fork run.
    No answer is read for it. The message names the block. The build is the plain shape,
    whose return W4 the fold takes, with the loop of :data:`LOOP_WITH_BLOCK`."""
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
    """Rule (26.6, item 4): a record whose Recycles are all D0's own passes. Drawn without
    its block (:data:`LOOP_WITHOUT_BLOCK`), the loop holds no unit of type ``recycle`` in
    the fork's build: D0 tears it and places its own Recycle. D0's arguments come as
    before, with the fold of the return W4. The same loop with its block stops."""
    spec, build, view, topology = _record_in(tmp_path, "without", LOOP_WITHOUT_BLOCK)
    assert [u.key for u in build.units.values() if u.type == "recycle"] == []
    arguments = _arguments(build, view, topology)
    assert isinstance(arguments, d0_driver.D0Arguments)
    (fold,) = arguments.fold.folds
    assert (fold.column, fold.tee, fold.returned) == ("Q1", "Q2", "W4")
    spec, build, view, topology = _record_in(tmp_path, "with", LOOP_WITH_BLOCK)
    assert _code(_stop_of(lambda: _arguments(build, view, topology))) == "drawn_recycle"


def test_each_drawn_block_is_asked_once_in_the_builds_order(tmp_path):
    """Rule (26.6, item 4: one question for each such unit), in the order of the build's
    units, which is the order of the script's ``add_unit`` calls: Q14 before Q13."""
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
    """Rule (26.6, item 4, precedence: beside ``fork_skipped``, before the session): the
    stop comes before every check after ``fork_skipped``. With the loop drawn without its
    block each build stops at its own check (the control); with the block,
    ``drawn_recycle``; with the fork's skips as well, ``fork_skipped``. The valve Q7 and
    the stream W9 of ``SKIP_LINES`` stand in every build; only the third holds the
    skips."""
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
    """Rule (26.6, item 4, through the command): stage d0 on a fork record whose build holds
    a Recycle block ends with the exit ``named_stop`` (6) and ``questions.json`` with the
    stop ``drawn_recycle`` and the block's question. The session factory is never called,
    D0 is not called, no fold folder is written and the fork's files stay as they were.
    The control is a record whose Recycles are all D0's own (the loop drawn without its
    block): the session starts once, the return is folded on HYSYS and D0 runs."""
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


# -- 26.6, item 5: one helper -------------------------------------------------------------------


def test_one_helper_holds_fork_skipped_and_drawn_recycle(tmp_path):
    """Rule (26.6, item 5): one helper, ``stop_on_fork_build(build)``, holds both stops of
    the fork's build: ``fork_skipped`` first, then ``drawn_recycle``. A build with neither
    gives None. It reads the build only, so stage loop can call it on the fork record it
    has read, before its session."""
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
    """Rule (26.6, item 5): ``d0_arguments`` takes both stops from the helper, called on the
    folded build (the return W4 is out of the build the helper gets) and after the check
    of a drawn reflux return: a return that the fold does not take (a heater on its way)
    keeps its own stop, and the helper is not called. Without step 7 and step 9 the helper
    gets the build as read (a shape without a tee, whose top feed is no reflux return)."""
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


# -- 26.6, item 6, and 26.7, item 7: two question texts ------------------------------------------


def test_fork_skippeds_question_says_no_answer_is_read_and_the_way_on(tmp_path):
    """Rule (26.6, item 6): the stop stays, since a connection that the fork skipped is
    never silent, and its question's text is corrected. It says that no answer is read
    for it, and that the way on is a drawing in which the stream has its place (for a
    fired heater: one burner feed, or none), then a new fork run. It still names the unit,
    the stream and the fork's reason, and no longer asks where the stream connects."""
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
    """Rule (26.7, item 7): the question of ``two_column_feeds`` keeps its sentence and
    gains one: a stream that comes back from the column's own overhead is a reflux return,
    and the fold takes a return out only when its way holds pumps, valves and mixers with
    one inlet. The build is the plain shape (its return W4 is folded) with a second feed
    W16 at stage 3."""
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
