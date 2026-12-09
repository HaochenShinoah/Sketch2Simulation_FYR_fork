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
REASON = f"the same stop 8 times in a row on part column: step column, {RAMP}"
MENU_END = "the fixed menu ended on part column"


class Entry:
    def __init__(self, name: str):
        self.name = name

    def __repr__(self) -> str:
        return self.name


PASS = Entry("PASS")
STEP_OK = Entry("STEP_OK")
RAISES = Entry("RAISES")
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
    return {"class": "stop", "code": code, "problems": [f"made up: {code}"]}


def _column(codes: list, ran: list):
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
    def step(params):
        ran.append(dict(params))
        return {"met": False}, False, _stop(code)

    return step


def _world(tmp_path, answers, codes, *, agent=True, reaction=None):
    harness = Harness([[answer] for answer in answers]) if agent else None
    world = _make(tmp_path, agent=harness)
    world.harness, world.ran = harness, []
    steps = {"column": _column(codes, world.ran)}
    if reaction is not None:
        steps["reaction"] = reaction
    world.engine.steps = steps
    return world


def _column_part(world, name="column", *, rule=False):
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


def test_the_limit_is_a_module_constant_of_8_and_the_call_limit_is_kept():
    assert fr.SAME_STOP_LIMIT == 8
    assert fr.CALL_LIMIT == 110


@pytest.mark.parametrize("code", [RAMP, OTHER])
def test_eight_calls_of_the_column_that_stop_the_same_way_end_the_build(tmp_path, code):
    world = _world(tmp_path, [COLUMN_CALL] * 20, [code])
    result = world.engine.run([_column_part(world)])
    reason = f"the same stop 8 times in a row on part column: step column, {code}"
    assert not result.solved and result.stop_reason == reason
    assert world.engine.call_limit == fr.CALL_LIMIT
    assert result.calls_used == 8 and len(world.harness.made) == 8
    assert len(world.ran) == 8 and result.rounds == 8 and result.last_part == "column"
    assert result.free_rounds == "on"
    assert _stops(world) == [{"reason": reason, "part": "column"}]
    rounds = _rounds(world)
    assert [(r["action"], r["by"]) for r in rounds] == [("fixed", "code")] + [
        ("call_step", "llm")
    ] * 8
    assert rounds[-1]["call_id"] == "builder-8"
    assert len(list((world.out / "steps").glob("*_column.json"))) == 8


def test_another_action_between_two_such_calls_leaves_the_count(tmp_path):
    reaction_ran: list = []
    answers = [COLUMN_CALL, WRITE, COLUMN_CALL, RESET, COLUMN_CALL, REACTION_CALL]
    answers += [COLUMN_CALL] * 10
    world = _world(tmp_path, answers, [RAMP], reaction=_reaction(OTHER, reaction_ran))
    result = world.engine.run([_column_part(world)])
    assert not result.solved and result.stop_reason == REASON
    assert result.calls_used == 11 and len(world.ran) == 8 and len(reaction_ran) == 1
    actions = [r["action"] for r in _rounds(world)]
    assert (
        actions
        == ["fixed", "call_step", "write", "call_step", "reset"] + ["call_step"] * 7
    )
    assert _stops(world) == [{"reason": REASON, "part": "column"}]


class ColumnBuilder(FillHarness):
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
    assert len(builder) == 8 and ran.count("builder") == 8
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


def test_seven_such_calls_then_a_pass_solve_as_before(tmp_path):
    world = _world(tmp_path, [COLUMN_CALL] * 8, [RAMP] * 7 + [PASS])
    result = world.engine.run([_column_part(world)])
    assert result.solved and result.stop_reason is None
    assert result.calls_used == 8 and len(world.ran) == 8 and _stops(world) == []
    assert [r["action"] for r in _rounds(world)] == ["fixed"] + ["call_step"] * 8 + [
        "passed"
    ]


@pytest.mark.parametrize(
    "codes",
    [
        [RAMP, OTHER] * 8 + [PASS],
        [RAMP] * 7 + [OTHER] + [RAMP] * 7 + [PASS],
        [RAMP] * 7 + [RAISES] + [RAMP] * 7 + [PASS],
        [RAMP] * 7 + [STEP_OK] + [RAMP] * 7 + [PASS],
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
    world = _world(tmp_path, [COLUMN_CALL] * len(codes), codes)
    result = world.engine.run([_column_part(world)])
    assert result.solved and result.stop_reason is None
    assert result.calls_used == len(codes) and len(world.ran) == len(codes)
    assert _stops(world) == []


def test_the_fixed_menu_with_the_agents_off_counts_nothing(tmp_path):
    world = _world(tmp_path, [], [RAMP], agent=False)
    world.engine.fixed_order = ("reset_and_run",) * 9 + ("stop",)
    result = world.engine.run([_column_part(world, rule=True)])
    assert result.free_rounds == "off"
    assert not result.solved and result.stop_reason == MENU_END
    assert len(world.ran) == 10 and result.calls_used == 0


def test_the_fixed_menu_after_a_switch_back_counts_nothing(tmp_path):
    world = _world(tmp_path, [COLUMN_CALL] * 7, [RAMP])
    result = world.engine.run([_column_part(world, rule=True)])
    assert result.free_rounds == "switched_back"
    assert not result.solved and result.stop_reason == MENU_END
    assert len(world.ran) == 10 and result.calls_used == 8
    assert _stops(world) == [{"reason": MENU_END, "part": "column"}]


def test_another_step_that_stops_the_same_way_is_not_counted(tmp_path):
    reaction_ran: list = []
    answers = [REACTION_CALL] * 9 + [COLUMN_CALL] * 2
    world = _world(
        tmp_path, answers, [RAMP, PASS], reaction=_reaction(RAMP, reaction_ran)
    )
    result = world.engine.run([_column_part(world)])
    assert result.solved and result.stop_reason is None
    assert result.calls_used == 11 and len(reaction_ran) == 9 and len(world.ran) == 2
    assert _stops(world) == []


def test_the_count_starts_again_in_the_next_part(tmp_path):
    answers = [COLUMN_CALL] * 7 + [WRITE] + [COLUMN_CALL] * 8
    world = _world(tmp_path, answers, [RAMP] * 14 + [PASS])
    first = fr.Part(
        "column_a",
        None,
        lambda last: (world.objects["Hot A"].Temperature.value is not None, {}),
    )
    result = world.engine.run([first, _column_part(world, "column_b")])
    assert result.solved and result.stop_reason is None
    assert result.calls_used == 16 and len(world.ran) == 15 and _stops(world) == []
    assert sorted(result.checkpoints) == ["column_a", "column_b", "d0"]
