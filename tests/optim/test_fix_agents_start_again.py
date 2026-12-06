"""The start rule runs again after a write that makes the column's feed known
(FIX-AGENTS, task 5, B, on the branch ``sprint/ahead-rule-again``; the advising
session's order of the evening of 6 December, from the recommendation of two judges of
a design round; not approved by Haochen yet).

The fault: in part ``column`` or ``column_start`` the part's fixed action (the start
rule) runs once. Where it stops with the code ``column_feed_unknown``, a builder's
``write`` can make the feed known, but nothing runs the start rule again.

The rule: the stage remembers the part's stop on an unknown feed. In mode ``on``, after
a builder's ``write`` that does not pass the part, and only where that stop is
remembered, code reads the feed (``stage.read_feed``). Where the feed has its flow, the
product's fraction and its fractions, and the time left holds the part's fixed action
(``round_hysys_s(part, "fixed")``), code runs the fixed action once more, in the same
round, with no model call: its pass test, its entry of the part's record and its line
``fixed`` by ``code``, after the write's line. The memory is cleared when the fixed
action starts. The extra call is the rule's, no try of the builder: it neither counts
for the same stop's limit nor starts that count again. If it ends with
``case_changed``, today's undo follows and the rule does not start again.

T1 to T3 and T7 run on the engine (``free_rounds.Part`` with ``again``) in the stand-in
world of ``test_spec_loop_free_rounds.py``; T4 to T6 and the undo run the neutral case
of ``test_spec_loop_general_case.py`` through the command, stage ``loop``, the agents
on, with a stand-in of ``stage.read_feed`` that gives the column feed no flow until the
builder writes (T4), or never (T6). Every number is made up. No HYSYS, no model call.
"""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from sketch2sim.optim.spec_loop import __main__ as command
from sketch2sim.optim.spec_loop import column_step, stage
from sketch2sim.optim.spec_loop import free_rounds as fr
from sketch2sim.optim.spec_loop import templates as tpl

from .standin_fork_build import no_real_hysys  # noqa: F401 - the autouse guard
from .test_fix_agents_same_stop import (
    COLUMN_CALL,
    OTHER,
    PASS,
    RAMP,
    WRITE,
    _stops,
    _world,
)
from .test_spec_loop_free_rounds import _answer, _passes, _rounds
from .test_spec_loop_general_case import CONDENSER_GOAL_C, WIRING, neutral_chain
from .test_spec_loop_web_step import (
    CONDENSER,
    ESTIMATE,
    SLOT,
    _web_run,
    command_tests_stop,
)
from .test_spec_loop_web_step import Harness as FillHarness

FEED = "made_up_feed_stop"
"""The code of the engine's stand-in stop of the part's fixed action."""
STOP = _answer("stop")
BUILDER_STOPPED = "the builder stopped: a reason"
MENU_END = "the fixed menu ended on part column"
LIMIT = fr.SAME_STOP_LIMIT
"""The same stop's limit as the module holds it: T7 holds at any limit."""
REASON = f"the same stop {LIMIT} times in a row on part column: step column, {RAMP}"


# -- the engine ----------------------------------------------------------------------


def _start_part(world, again=None, *, passed=None, name="column"):
    """A column part whose fixed action is the rule's call of step ``column`` (by code)
    and whose pass test is ``free_rounds.pass_column`` on the step record's result (or
    ``passed``); ``again`` where given (today's part has none)."""
    extra = {} if again is None else {"again": again}
    return fr.Part(
        name,
        lambda: world.engine.call_step(
            "column",
            {"start_pair": ["reflux_ratio", "distillate_rate"]},
            name,
            by="rule",
            call_id=None,
        ),
        passed
        or (
            lambda last: fr.pass_column(
                last.get("result") if isinstance(last, dict) else None
            )
        ),
        **extra,
    )


def _lines(world) -> list[tuple]:
    return [(r["part"], r["action"], r["by"], r["round"]) for r in _rounds(world)]


def _steps(out: Path) -> list[dict]:
    records = [
        json.loads(path.read_text(encoding="utf-8"))
        for path in (out / "steps").glob("*_column.json")
    ]
    return sorted(records, key=lambda record: record["n"])


def _hot_passes(world):
    """A pass test that the builder's write passes (the heater's outlet set)."""
    hot = world.objects["Hot A"].Temperature
    return lambda last: (hot.value is not None, {})


def _asking(says: bool, asked: list):
    def again() -> bool:
        asked.append("again")
        return says

    return again


def test_t1_after_a_write_the_fixed_action_runs_once_more_where_again_says_so(tmp_path):
    """T1: the part's fixed action stops; the builder writes, the write does not pass
    the part, and ``again`` says yes: code runs the fixed action once more in the same
    round, with no model call, and it passes. The lines: ``fixed``, ``write``,
    ``fixed``, ``passed``; one model call; both step records by ``rule``."""
    asked: list = []
    world = _world(tmp_path, [WRITE], [FEED, PASS])
    result = world.engine.run([_start_part(world, _asking(True, asked))])
    assert result.solved and result.stop_reason is None
    assert len(world.ran) == 2 and asked == ["again"]
    assert result.calls_used == 1 and len(world.harness.made) == 1
    assert _lines(world) == [
        ("column", "fixed", "code", 0),
        ("column", "write", "llm", 1),
        ("column", "fixed", "code", 1),
        ("column", "passed", "code", 1),
    ]
    assert [(p["action"], p["by"], p["passed"]) for p in _passes(world)] == [
        ("fixed", "code", False),
        ("write", "llm", False),
        ("fixed", "code", True),
    ]
    # the builder's write is finished first (its pass test, its entry, its line), then
    # the rule's call with its own entry: the step is not the write's
    assert [(e["action"], e["by"], e.get("step")) for e in world.engine.history] == [
        ("start", "rule", "column"),
        ("write", "builder", None),
        ("start", "rule", "column"),
    ]
    steps = _steps(world.out)
    assert [(s["n"], s["by"], s["round"], s["ok"]) for s in steps] == [
        (1, "rule", 0, False),
        (2, "rule", 1, True),
    ]


@pytest.mark.parametrize(
    "case", ["again_says_no", "a_call_of_the_step", "write_passes"]
)
def test_t2_where_again_says_no_or_the_action_is_no_write_the_lines_are_todays(
    tmp_path, case
):
    """T2: ``again`` says no after a write; or the builder's answer is ``call_step``
    (``again`` would say yes); or the write passes the part. The run gives today's
    lines, result and calls of the fixed action, as the same run of a part without
    ``again``; ``again`` is asked only after a write that does not pass the part."""
    if case == "again_says_no":
        answers, codes, says = [WRITE, STOP], [FEED], False
    elif case == "a_call_of_the_step":
        answers, codes, says = [COLUMN_CALL, STOP], [FEED, RAMP], True
    else:
        answers, codes, says = [WRITE], [FEED], True

    def run(folder: Path, again):
        folder.mkdir()
        world = _world(folder, answers, codes)
        passed = _hot_passes(world) if case == "write_passes" else None
        result = world.engine.run([_start_part(world, again, passed=passed)])
        return world, result

    today, today_result = run(tmp_path / "today", None)
    asked: list = []
    world, result = run(tmp_path / "again", _asking(says, asked))
    assert _lines(world) == _lines(today)
    assert (result.solved, result.stop_reason, result.calls_used) == (
        today_result.solved,
        today_result.stop_reason,
        today_result.calls_used,
    )
    assert (
        len(world.ran) == len(today.ran) == (2 if case == "a_call_of_the_step" else 1)
    )
    assert asked == (["again"] if case == "again_says_no" else [])


def test_t3_where_the_time_left_does_not_hold_the_fixed_action_nothing_is_added(
    tmp_path,
):
    """T3: after the builder's write the time left (40 s) does not hold the HYSYS
    deadlines of the part's fixed action (50 s): no second action, and no new stop. The
    builder's next answer ends the build as today, with today's reason."""

    def run(folder: Path, again):
        folder.mkdir()
        clock = [0.0]
        world = _world(folder, [WRITE, STOP], [FEED, PASS])
        harness = world.harness

        def agent(**kwargs):
            clock[0] = 60.0  # the builder's call takes 60 of the 100 s
            return harness(**kwargs)

        world.engine.run_agent = agent
        world.engine.clock = lambda: clock[0]
        world.engine.deadline_at = 100.0
        world.engine.round_hysys_s = lambda part, kind: 50.0 if kind == "fixed" else 0.0
        result = world.engine.run([_start_part(world, again)])
        return world, result

    today, today_result = run(tmp_path / "today", None)
    world, result = run(tmp_path / "again", _asking(True, []))
    assert len(world.ran) == len(today.ran) == 1
    assert (
        _lines(world)
        == _lines(today)
        == [
            ("column", "fixed", "code", 0),
            ("column", "write", "llm", 1),
            ("column", "stop", "llm", 2),
        ]
    )
    assert not result.solved
    assert result.stop_reason == today_result.stop_reason == BUILDER_STOPPED
    assert (
        _stops(world)
        == _stops(today)
        == [{"reason": BUILDER_STOPPED, "part": "column"}]
    )


@pytest.mark.parametrize("extra", [RAMP, OTHER])
def test_t7_the_rules_extra_call_neither_counts_nor_starts_the_count_again(
    tmp_path, extra
):
    """T7: a row of the builder's calls of the column that stop the same way, with one
    write between them after which code runs the fixed action once more; that call by
    ``rule`` stops under the same code or another one. The count goes on as if the
    rule's call were not there: the build ends at the builder's call that reaches the
    limit (:data:`free_rounds.SAME_STOP_LIMIT`), after one model call more, the
    write's."""
    first = (LIMIT - 1) // 2
    answers = [COLUMN_CALL] * first + [WRITE] + [COLUMN_CALL] * LIMIT
    codes = [FEED] + [RAMP] * first + [extra] + [RAMP] * LIMIT
    world = _world(tmp_path, answers, codes)
    result = world.engine.run([_start_part(world, lambda: True)])
    assert not result.solved and result.stop_reason == REASON
    assert result.calls_used == LIMIT + 1
    assert len(world.ran) == LIMIT + 2  # the rule's two calls and the builder's LIMIT
    assert [(action, by) for _, action, by, _ in _lines(world)] == (
        [("fixed", "code")]
        + [("call_step", "llm")] * first
        + [("write", "llm"), ("fixed", "code")]
        + [("call_step", "llm")] * (LIMIT - first)
    )
    by = [s["by"] for s in _steps(world.out)]
    assert by.count("builder") == LIMIT and by.count("rule") == 2
    assert _stops(world) == [{"reason": REASON, "part": "column"}]


def test_with_the_agents_off_the_fixed_menu_never_asks_again(tmp_path):
    """Mode ``off`` (the fixed menu): ``again`` is never asked; the menu runs as today."""

    def run(folder: Path, again):
        folder.mkdir()
        world = _world(folder, [], [FEED], agent=False)
        return world, world.engine.run([_start_part(world, again)])

    today, today_result = run(tmp_path / "today", None)
    asked: list = []
    world, result = run(tmp_path / "again", _asking(True, asked))
    assert asked == [] and result.free_rounds == "off"
    assert result.stop_reason == today_result.stop_reason == MENU_END
    assert _lines(world) == _lines(today) and len(world.ran) == len(today.ran) == 2


# -- the stage: the neutral case through the command ---------------------------------

FEED_STREAM = WIRING["feed"]
"""The column feed of the neutral case, by its name in the stand-in's HYSYS."""
STAGE_WRITE = {
    **_answer(
        "write",
        proposals=[
            {
                "slot_id": SLOT,
                "value": ESTIMATE,
                "values": None,
                "unit": "kPa",
                "source": "llm",
                "ref": "",
                "reason": "a made-up pressure drop of the stand-in's heater",
            }
        ],
    ),
    "reason": "the column's feed is not known: the heater before it is written again",
    "expect": "the column's feed is known",
}


class ScriptedBuilder(FillHarness):
    """The web step's stand-in harness without the web (the fill gives the fallback's
    values and two estimates), whose free round's builder gives ``free`` in turn, then
    ``stop``. ``wrote`` says whether it has answered a write."""

    def __init__(self, free):
        super().__init__(
            estimates={SLOT: (ESTIMATE, "kPa"), CONDENSER: (CONDENSER_GOAL_C, "C")}
        )
        self.free = list(free)
        self.wrote = False

    def __call__(self, *, agent, schema_name, validate, fallback, **kwargs):
        if schema_name != "free_round_action":
            return super().__call__(
                agent=agent,
                schema_name=schema_name,
                validate=validate,
                fallback=fallback,
                **kwargs,
            )
        call_id = f"{agent}-{len(self.calls) + 1}"
        self.calls.append(
            {
                "agent": agent,
                "schema": schema_name,
                "prompt": kwargs.get("user_prompt"),
                "call_id": call_id,
            }
        )
        answer = self.free.pop(0) if self.free else command_tests_stop()
        self.wrote = self.wrote or answer["action"] == "write"
        value, problems = validate(answer)
        assert not problems, problems
        return SimpleNamespace(
            agent=agent,
            call_id=call_id,
            value=value,
            source="llm",
            fallback_reason=None,
            tries=1,
            errors=(),
        )

    def builder_calls(self) -> int:
        return sum(1 for c in self.calls if c["schema"] == "free_round_action")


def _feed(monkeypatch, known) -> list[bool]:
    """``stage.read_feed`` as a stand-in: the column feed has no flow while ``known()``
    says no, and each read of it is recorded with what ``known()`` said; every other
    read is today's."""
    real = stage.read_feed
    reads: list[bool] = []

    def read(lookup, stream, component, order):
        flow, z, fractions = real(lookup, stream, component, order)
        if stream == FEED_STREAM:
            now = bool(known())
            reads.append(now)
            if not now:
                flow = None
        return flow, z, fractions

    monkeypatch.setattr(stage, "read_feed", read)
    return reads


def _stage(folder: Path, harness: ScriptedBuilder) -> SimpleNamespace:
    folder.mkdir()
    chain = neutral_chain(folder)
    code, out, _ = _web_run(chain, folder, harness, web=False)
    log = [
        json.loads(x)
        for x in (chain.folder / "spec_loop_log.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
    ]
    rounds = [
        json.loads(x)
        for x in (out / "rounds.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    column = [
        (r["part"], r["action"], r["by"], r["round"])
        for r in rounds
        if r["part"] == "column"
    ]
    return SimpleNamespace(code=code, out=out, log=log, column=column)


def _by_code(steps: list[dict]) -> list[tuple]:
    return [(s["by"], fr.stop_code(s)) for s in steps]


def test_t4_the_stage_runs_the_start_rule_again_once_the_write_makes_the_feed_known(
    tmp_path, monkeypatch
):
    """T4: the column feed has no flow until the builder writes. Step 1, by ``rule``,
    stops with ``column_feed_unknown``; the builder writes; code reads the feed, now
    known, and runs the start rule once more: step 2, by ``rule``, with the start
    rule's goals (those of a run whose feed is known at once) and the cap of row
    ``COLUMN-CAP-START``. No step by the builder; the build ends ok."""
    base = _stage(tmp_path / "base", ScriptedBuilder([]))
    assert base.code == command.EXIT["ok"]
    (rule,) = _steps(base.out)
    harness = ScriptedBuilder([STAGE_WRITE])
    reads = _feed(monkeypatch, lambda: harness.wrote)
    run = _stage(tmp_path / "again", harness)
    assert run.code == command.EXIT["ok"], [
        e for e in run.log if e["event"] in ("stage_error", "free_rounds_stop")
    ]
    steps = _steps(run.out)
    assert _by_code(steps) == [("rule", stage.COLUMN_FEED_UNKNOWN), ("rule", None)]
    assert steps[1]["round"] == 1 and steps[1]["ok"] is True
    assert steps[1]["params"] == rule["params"]
    cap = tpl.load_defaults()["COLUMN-CAP-START"].value
    assert steps[1]["params"]["iteration_cap"] == int(float(cap))
    assert harness.builder_calls() == 1
    assert run.column == [
        ("column", "fixed", "code", 0),
        ("column", "write", "llm", 1),
        ("column", "fixed", "code", 1),
        ("column", "passed", "code", 1),
    ]
    # the part's start; the read after the write; the start rule's own read
    assert reads == [False, True, True]


def test_t5_another_stop_of_the_start_rule_is_not_remembered(tmp_path, monkeypatch):
    """T5: the start rule stops with ``no_top_pressure`` (the fill names no top
    pressure, by a stand-in) and the builder writes: no second step by ``rule``, and
    the feed is not read again (nothing is remembered for the part)."""
    monkeypatch.setattr(stage, "filled_top_pressure", lambda proposals, column: None)
    reads = _feed(monkeypatch, lambda: True)
    harness = ScriptedBuilder([STAGE_WRITE])
    run = _stage(tmp_path / "run", harness)
    assert run.code == command.EXIT["unsolved"]
    assert _by_code(_steps(run.out)) == [("rule", "no_top_pressure")]
    assert run.column == [
        ("column", "fixed", "code", 0),
        ("column", "write", "llm", 1),
        ("column", "stop", "llm", 2),
    ]
    assert reads == [True] and harness.builder_calls() == 2


def test_t6_a_write_that_leaves_the_feed_without_flow_adds_nothing(
    tmp_path, monkeypatch
):
    """T6: the column feed has no flow before and after the builder's write: code reads
    the feed after the write, finds it unknown and adds nothing."""
    reads = _feed(monkeypatch, lambda: False)
    harness = ScriptedBuilder([STAGE_WRITE])
    run = _stage(tmp_path / "run", harness)
    assert run.code == command.EXIT["unsolved"]
    assert _by_code(_steps(run.out)) == [("rule", stage.COLUMN_FEED_UNKNOWN)]
    assert run.column == [
        ("column", "fixed", "code", 0),
        ("column", "write", "llm", 1),
        ("column", "stop", "llm", 2),
    ]
    assert reads == [False, False] and harness.builder_calls() == 2


def test_the_rules_extra_call_that_changed_the_case_is_undone_and_not_started_again(
    tmp_path, monkeypatch
):
    """What must hold: the rule's extra call ends with ``case_changed`` (a stand-in of
    ``column_step.run``). Today's undo follows (the reset to the last checkpoint, for
    ``case_changed``), and after the builder's next write the rule does not start again:
    nothing is remembered, so the feed is not read."""
    ran: list = []

    def changed(door, session, lookup, case, params, **kwargs):
        ran.append(kwargs.get("by"))
        error = {
            "class": "stop",
            "code": OTHER,
            "problems": ["made up"],
            "case_changed": True,
        }
        return {
            "step": "column",
            "params": dict(params),
            "result": {"converged": False},
            "ok": False,
            "write_seq": None,
            "error": error,
        }

    monkeypatch.setattr(column_step, "run", changed)
    harness = ScriptedBuilder([STAGE_WRITE, STAGE_WRITE])
    reads = _feed(monkeypatch, lambda: harness.wrote)
    run = _stage(tmp_path / "run", harness)
    assert run.code == command.EXIT["unsolved"]
    assert _by_code(_steps(run.out)) == [
        ("rule", stage.COLUMN_FEED_UNKNOWN),
        ("rule", OTHER),
    ]
    assert ran == ["rule"]
    resets = [e for e in run.log if e["event"] == "reset"]
    assert [(e["checkpoint"], e.get("why")) for e in resets] == [
        ("round0", "case_changed: steps/2_column.json")
    ]
    assert run.column == [
        ("column", "fixed", "code", 0),
        ("column", "write", "llm", 1),
        ("column", "fixed", "code", 1),
        ("column", "write", "llm", 2),
        ("column", "stop", "llm", 3),
    ]
    assert reads == [False, True, True] and harness.builder_calls() == 3
