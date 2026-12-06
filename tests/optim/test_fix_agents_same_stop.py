"""The free rounds' end for the same stop again and again (FIX-AGENTS; the advising
session's task of 6 December, on Haochen's approval of 17:38 UTC; the limit raised from
8 to 18 by the advising session's order of the evening of 6 December, by rule 24).

The rule: in mode ``on`` the engine counts the builder's calls of step ``column`` in one
part whose step record fails with the same error code as the builder's previous call of
step ``column``. At :data:`free_rounds.SAME_STOP_LIMIT` (18) such calls in a row, the
round's line is written as before and the build ends unsolved with the reason "the same
stop N times in a row on part P: step column, CODE", logged as ``free_rounds_stop``. The
stage reads it as it reads the call limit: outcome ``unsolved``, the command's exit 12,
the launcher's class ``limit_reached``. The count starts again at a pass, at a call of
step ``column`` with another code or none, and in the next part. Another action between
two such calls (a write, a reset, a call of another step) leaves it as it is. Mode
``off`` and ``switched_back`` count nothing: there every call is code's.

T1 to T3 show the new end; the guards G1 to G5 give the record of a run that does not
meet it, as before the change. The engine's tests run in the stand-in world of
``test_spec_loop_free_rounds.py`` (a recording session, the real door over made-up
objects, a fake harness with B-S2's ``run_agent`` signature) with a stand-in step
``column`` that answers as the stage's call of ``column_step.run`` does, ``(result, ok,
error)``: the error a stop under its code (``column_step.RAMP_STOPPED``, or a code made
up here). T2 runs the neutral case of ``test_spec_loop_general_case.py`` through the
command, with ``column_step.run`` a stand-in that stops every call. Every number is made
up. No HYSYS, no model call.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from sketch2sim.optim.spec_loop import __main__ as command
from sketch2sim.optim.spec_loop import column_step
from sketch2sim.optim.spec_loop import free_rounds as fr

from .standin_fork_build import no_real_hysys  # noqa: F401 - the autouse guard
from .test_spec_loop_free_rounds import Harness, _answer, _make, _rounds
from .test_spec_loop_general_case import CONDENSER_GOAL_C, neutral_chain
from .test_spec_loop_web_step import CONDENSER, ESTIMATE, SLOT, _web_run
from .test_spec_loop_web_step import Harness as FillHarness

RAMP = column_step.RAMP_STOPPED
OTHER = "made_up_stop"
"""The code of another stop, made up here."""
LIMIT = 18
"""The limit that these tests pin (:data:`free_rounds.SAME_STOP_LIMIT`)."""
BELOW = LIMIT - 1
"""One stop fewer than the limit."""
REASON = f"the same stop {LIMIT} times in a row on part column: step column, {RAMP}"
MENU_END = "the fixed menu ended on part column"


class Entry:
    """What one call of the stand-in step gives, other than a stop under a code."""

    def __init__(self, name: str):
        self.name = name

    def __repr__(self) -> str:
        return self.name


PASS = Entry("PASS")
"""The column converges on its final pair: the step's record and the part pass."""
STEP_OK = Entry("STEP_OK")
"""The step's record passes, the part's test does not (the final pair is not active)."""
RAISES = Entry("RAISES")
"""The step raises: ``call_step`` records an error with its class and no code."""
CONVERGED = {
    "converged": True,
    "degrees_of_freedom": 0,
    "products_known": True,
    "final_pair_active": True,
}
PAIR = [{"name": "start_pair", "value": "reflux_ratio+distillate_rate"}]
COLUMN_CALL = _answer("call_step", step="column", params=PAIR)
REACTION_CALL = _answer("call_step", step="reaction", params=[])
WRITE = _answer(
    "write",
    proposals=[
        {
            "slot_id": "H-1:outlet_temperature",
            "value": 80.0,
            "values": None,
            "unit": "C",
            "source": "llm",
            "ref": "x",
            "reason": "a made-up heater outlet",
        }
    ],
)
RESET = _answer("reset", checkpoint="d0")


def _stop(code: str) -> dict:
    """A stop's error as ``column_step.run`` records a LoopStop (and the stage's call of
    it returns): class ``stop``, the code, its problems."""
    return {"class": "stop", "code": code, "problems": [f"made up: {code}"]}


def _column(codes: list, ran: list):
    """Step ``column`` as the stage's call of ``column_step.run`` returns it: call n gives
    ``codes[n - 1]``, the last entry again past the end; a code is a stop under it."""

    def step(params):
        ran.append(dict(params))
        entry = codes[min(len(ran), len(codes)) - 1]
        if entry is RAISES:
            raise ValueError("made up: a call that raised")
        if entry is PASS:
            return dict(CONVERGED), True
        if entry is STEP_OK:
            return {**CONVERGED, "final_pair_active": False}, True
        return {"converged": False}, False, _stop(entry)

    return step


def _reaction(code: str, ran: list):
    """Step ``reaction``: each call stops under ``code``."""

    def step(params):
        ran.append(dict(params))
        return {"met": False}, False, _stop(code)

    return step


def _world(tmp_path, answers, codes, *, agent=True, reaction=None):
    """The stand-in world of ``test_spec_loop_free_rounds.py``: the builder gives
    ``answers`` in turn, one try per call (then its fallback); without ``agent`` the
    agents are off. Step ``column`` gives ``codes`` (:func:`_column`)."""
    harness = Harness([[answer] for answer in answers]) if agent else None
    world = _make(tmp_path, agent=harness)
    world.harness, world.ran = harness, []
    steps = {"column": _column(codes, world.ran)}
    if reaction is not None:
        steps["reaction"] = reaction
    world.engine.steps = steps
    return world


def _column_part(world, name="column", *, rule=False):
    """A part with the column's pass test (``free_rounds.pass_column`` on the step
    record's result); with ``rule``, its fixed action and its raise of the cap are calls
    of step ``column`` by code (the rule's, the fixed menu's)."""

    def call(by):
        return lambda: world.engine.call_step(
            "column",
            {"start_pair": ["reflux_ratio", "distillate_rate"]},
            name,
            by=by,
            call_id=None,
        )

    return fr.Part(
        name,
        call("rule") if rule else None,
        lambda last: fr.pass_column(
            last.get("result") if isinstance(last, dict) else None
        ),
        raise_cap=call("fallback") if rule else None,
    )


def _stops(world) -> list[dict]:
    return [record for event, record in world.events if event == "free_rounds_stop"]


# -- the new end ---------------------------------------------------------------------


def test_the_limit_is_a_module_constant_of_18_and_the_call_limit_is_kept():
    assert fr.SAME_STOP_LIMIT == LIMIT == 18
    assert fr.CALL_LIMIT == 110


@pytest.mark.parametrize("code", [RAMP, OTHER])
def test_eighteen_calls_of_the_column_that_stop_the_same_way_end_the_build(
    tmp_path, code
):
    """T1: every call of step ``column`` by the builder stops under the same code (the
    ramp's stop, or a code made up here: the rule names none). The build ends unsolved
    after the 18th such call, not at the call limit: 18 model calls of the 110 the run
    may make. The 18th round's line is written, then ``free_rounds_stop`` is logged."""
    world = _world(tmp_path, [COLUMN_CALL] * 30, [code])
    result = world.engine.run([_column_part(world)])
    reason = f"the same stop {LIMIT} times in a row on part column: step column, {code}"
    assert not result.solved and result.stop_reason == reason
    assert world.engine.call_limit == fr.CALL_LIMIT
    assert result.calls_used == LIMIT and len(world.harness.made) == LIMIT
    assert len(world.ran) == LIMIT and result.rounds == LIMIT
    assert result.last_part == "column" and result.free_rounds == "on"
    assert _stops(world) == [{"reason": reason, "part": "column"}]
    rounds = _rounds(world)
    assert [(r["action"], r["by"]) for r in rounds] == [("fixed", "code")] + [
        ("call_step", "llm")
    ] * LIMIT
    assert rounds[-1]["call_id"] == f"builder-{LIMIT}"
    assert len(list((world.out / "steps").glob("*_column.json"))) == LIMIT


def test_another_action_between_two_such_calls_leaves_the_count(tmp_path):
    """T3 (the advising session's proposal, taken): a write, a reset and a call of step
    ``reaction`` (that stops under another code) between the builder's calls of the
    column leave the count as it is. The 18th call of the column that stops the same way
    ends the build, after 21 model calls."""
    reaction_ran: list = []
    answers = [COLUMN_CALL, WRITE, COLUMN_CALL, RESET, COLUMN_CALL, REACTION_CALL]
    answers += [COLUMN_CALL] * 20
    world = _world(tmp_path, answers, [RAMP], reaction=_reaction(OTHER, reaction_ran))
    result = world.engine.run([_column_part(world)])
    assert not result.solved and result.stop_reason == REASON
    assert result.calls_used == LIMIT + 3 and len(world.ran) == LIMIT
    assert len(reaction_ran) == 1
    actions = [r["action"] for r in _rounds(world)]
    assert actions == ["fixed", "call_step", "write", "call_step", "reset"] + [
        "call_step"
    ] * (LIMIT - 1)
    assert _stops(world) == [{"reason": REASON, "part": "column"}]


class ColumnBuilder(FillHarness):
    """The web step's stand-in harness without the web (the fill gives the fallback's
    values and two estimates), whose free round's builder calls step ``column`` each
    time with the rule's own parameters (the part's first call, by code) in the
    builder's flat form."""

    def __init__(self, folder: Path, **kwargs):
        super().__init__(**kwargs)
        self.folder = folder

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
        answer = {
            **_answer("call_step", step="column", params=_flat(self.rule_params())),
            "reason": "the stand-in's builder calls the column again",
            "expect": "the column converges",
        }
        value, problems = validate(answer)
        source, why = ("fallback", "rejected") if problems else ("llm", None)
        return SimpleNamespace(
            agent=agent,
            call_id=call_id,
            value=None if problems else value,
            source=source,
            fallback_reason=why,
            tries=1,
            errors=tuple(problems),
        )

    def rule_params(self) -> dict:
        (steps,) = (self.folder / "loop").glob("*/steps")
        records = [
            json.loads(path.read_text(encoding="utf-8"))
            for path in steps.glob("*_column.json")
        ]
        rule = [r for r in records if r["by"] == "rule"]
        return min(rule, key=lambda r: r["n"])["params"]


def _flat(params: dict) -> list[dict]:
    """The builder's flat form of a call's parameters (``column_step.from_flat`` read
    backwards): a pair as its roles joined by ``+``, one ``start_goal_<role>`` for each
    start goal, any other parameter as it is."""
    flat: list[dict] = []
    for name, value in params.items():
        if name in ("start_pair", "final_pair"):
            flat.append({"name": name, "value": "+".join(value)})
        elif name == "start_goals":
            flat += [
                {"name": f"{column_step.FLAT_GOAL}{role}", "value": goal}
                for role, goal in value.items()
            ]
        else:
            flat.append({"name": name, "value": value})
    return flat


RUN_CASE = Path(__file__).resolve().parents[2] / "tools" / "sprint" / "run_case.py"
RUN_CASE_MODULE = "fix_agents_same_stop_run_case"


def _run_case():
    """The launcher ``tools/sprint/run_case.py``, loaded once under a name of this file
    (``test_run_case.py`` keeps its own module)."""
    module = sys.modules.get(RUN_CASE_MODULE)
    if module is None:
        spec = importlib.util.spec_from_file_location(RUN_CASE_MODULE, RUN_CASE)
        module = importlib.util.module_from_spec(spec)
        sys.modules[RUN_CASE_MODULE] = module
        spec.loader.exec_module(module)
    return module


def _log(folder: Path) -> list[dict]:
    path = folder / "spec_loop_log.jsonl"
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()]


def test_the_stage_reads_the_new_end_as_it_reads_the_call_limit(tmp_path, monkeypatch):
    """T2: the neutral case through the command, stage ``loop``, the agents on. Every
    call of the column step stops under the ramp's code (a stand-in of
    ``column_step.run``): the rule's call fails the part, and the builder calls the
    column again with the rule's parameters. The 18th call of the builder ends the build:
    the stage's outcome is ``unsolved`` (``loop_result.json`` gives the reason), the
    command's exit 12, and the launcher reads the run's log as it reads a call limit
    reached: class ``limit_reached``, with the command's module (no traceback)."""
    chain = neutral_chain(tmp_path)
    ran: list = []

    def stops(door, session, lookup, case, params, **kwargs):
        ran.append(kwargs.get("by"))
        return {
            "step": "column",
            "params": dict(params),
            "result": {"converged": False},
            "ok": False,
            "write_seq": None,
            "error": _stop(RAMP),
        }

    monkeypatch.setattr(column_step, "run", stops)
    harness = ColumnBuilder(
        chain.folder,
        estimates={SLOT: (ESTIMATE, "kPa"), CONDENSER: (CONDENSER_GOAL_C, "C")},
    )

    code, out, _ = _web_run(chain, tmp_path, harness, web=False)

    log = _log(chain.folder)
    assert code == command.EXIT["unsolved"] == 12, [
        e for e in log if e["event"] in ("stage_error", "free_rounds_stop")
    ]
    result = json.loads((out / "loop_result.json").read_text(encoding="utf-8"))
    assert result["solved"] is False and result["stop_reason"] == REASON
    builder = [c for c in harness.calls if c["schema"] == "free_round_action"]
    assert len(builder) == LIMIT and ran.count("builder") == LIMIT
    assert result["calls_used"] == len(harness.calls)
    (stop,) = [e for e in log if e["event"] == "free_rounds_stop"]
    assert (stop["reason"], stop["part"]) == (REASON, "column")
    launcher = _run_case()
    assert launcher.SPEC_LOOP_EXITS[code] == "limit_reached"
    child = launcher.ChildResult("loop", code, "", "", 0.0)
    log_text = (chain.folder / "spec_loop_log.jsonl").read_text(encoding="utf-8")
    assert launcher.error_class_and_code("loop", child, log_text) == (
        "limit_reached",
        launcher.CHILD_MODULE["loop"],
    )


# -- the guards: the record as before ------------------------------------------------


def test_seventeen_such_calls_then_a_pass_solve_as_before(tmp_path):
    """G1: seventeen calls of the column stop the same way, the eighteenth converges: the
    build solves, with no stop."""
    world = _world(tmp_path, [COLUMN_CALL] * LIMIT, [RAMP] * BELOW + [PASS])
    result = world.engine.run([_column_part(world)])
    assert result.solved and result.stop_reason is None
    assert result.calls_used == LIMIT and len(world.ran) == LIMIT
    assert _stops(world) == []
    assert [r["action"] for r in _rounds(world)] == ["fixed"] + [
        "call_step"
    ] * LIMIT + ["passed"]


@pytest.mark.parametrize(
    "codes",
    [
        [RAMP, OTHER] * LIMIT + [PASS],
        [RAMP] * BELOW + [OTHER] + [RAMP] * BELOW + [PASS],
        [RAMP] * BELOW + [RAISES] + [RAMP] * BELOW + [PASS],
        [RAMP] * BELOW + [STEP_OK] + [RAMP] * BELOW + [PASS],
    ],
    ids=[
        "two_codes_in_turn",
        "another_code_between",
        "a_call_that_raised_between",
        "a_call_that_ran_ok_between",
    ],
)
def test_a_column_call_that_does_not_stop_the_same_way_starts_the_count_again(
    tmp_path, codes
):
    """G2: two codes in turn (36 stops, no two alike in a row), or seventeen stops of one
    code, one call that does not stop so (another code; a call that raised and has no
    code; a call whose record passes while the part does not), and seventeen more: the
    build solves, with no stop."""
    world = _world(tmp_path, [COLUMN_CALL] * len(codes), codes)
    result = world.engine.run([_column_part(world)])
    assert result.solved and result.stop_reason is None
    assert result.calls_used == len(codes) and len(world.ran) == len(codes)
    assert _stops(world) == []


def test_the_fixed_menu_with_the_agents_off_counts_nothing(tmp_path):
    """G3 (mode ``off``): the agents off; the fixed menu calls the column again and
    again, here on a menu of nineteen resets and runs (the build's own menu has three
    rounds), and each call stops the same way: the build ends at the menu's end, as
    before."""
    world = _world(tmp_path, [], [RAMP], agent=False)
    world.engine.fixed_order = ("reset_and_run",) * (LIMIT + 1) + ("stop",)
    result = world.engine.run([_column_part(world, rule=True)])
    assert result.free_rounds == "off"
    assert not result.solved and result.stop_reason == MENU_END
    assert len(world.ran) == LIMIT + 2 and result.calls_used == 0


def test_the_fixed_menu_after_a_switch_back_counts_nothing(tmp_path):
    """G3 (mode ``switched_back``): seventeen calls of the builder stop the same way; its
    eighteenth call ends in its fallback, the free rounds switch back, and the fixed
    menu's two calls of the column stop the same way too: the build ends at the menu's
    end, as before, with no same stop."""
    world = _world(tmp_path, [COLUMN_CALL] * BELOW, [RAMP])
    result = world.engine.run([_column_part(world, rule=True)])
    assert result.free_rounds == "switched_back"
    assert not result.solved and result.stop_reason == MENU_END
    # the rule's call, the builder's seventeen, the menu's reset and run and raise of
    # the cap
    assert len(world.ran) == LIMIT + 2 and result.calls_used == LIMIT
    assert _stops(world) == [{"reason": MENU_END, "part": "column"}]


def test_another_step_that_stops_the_same_way_is_not_counted(tmp_path):
    """G4: the builder calls step ``reaction`` nineteen times, each stopping under the
    ramp's code, then the column once with that code and once converging: the build
    solves, with no stop."""
    reaction_ran: list = []
    answers = [REACTION_CALL] * (LIMIT + 1) + [COLUMN_CALL] * 2
    world = _world(
        tmp_path, answers, [RAMP, PASS], reaction=_reaction(RAMP, reaction_ran)
    )
    result = world.engine.run([_column_part(world)])
    assert result.solved and result.stop_reason is None
    assert result.calls_used == LIMIT + 3 and len(reaction_ran) == LIMIT + 1
    assert len(world.ran) == 2 and _stops(world) == []


def test_the_count_starts_again_in_the_next_part(tmp_path):
    """G5: in a first part seventeen calls of the column stop the same way and a write
    passes the part (a write leaves the count as it is); in the next part seventeen more
    such calls, then one that converges: the build solves, with no stop."""
    answers = [COLUMN_CALL] * BELOW + [WRITE] + [COLUMN_CALL] * LIMIT
    world = _world(tmp_path, answers, [RAMP] * (2 * BELOW) + [PASS])
    first = fr.Part(
        "column_a",
        None,
        lambda last: (world.objects["Hot A"].Temperature.value is not None, {}),
    )
    result = world.engine.run([first, _column_part(world, "column_b")])
    assert result.solved and result.stop_reason is None
    assert result.calls_used == 2 * LIMIT and len(world.ran) == 2 * BELOW + 1
    assert _stops(world) == [] and sorted(result.checkpoints) == [
        "column_a",
        "column_b",
        "d0",
    ]
