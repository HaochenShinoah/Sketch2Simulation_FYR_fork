"""Stand-in tests of ``spec_loop.free_rounds`` (stream B-S1; BRIEF_B-S1_builder.md, task 3).

A recording session (no HYSYS), the real door over made-up objects, and a fake harness
with B-S2's ``run_agent`` signature that runs the caller's check on scripted tries.
Every number is made up. No model call.
"""

from __future__ import annotations

import json
import re
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from sketch2sim.optim.hysys.com_facts import load_registry
from sketch2sim.optim.spec_loop import free_rounds as fr
from sketch2sim.optim.spec_loop import templates as tpl
from sketch2sim.optim.spec_loop.values_agent import UnitObjects, instances_for
from sketch2sim.optim.spec_loop.writer import Door

from .fake_hysys import no_real_hysys  # noqa: F401 - the autouse guard


@dataclass
class Outcome:
    agent: str
    call_id: str
    value: Any
    source: str
    fallback_reason: str | None
    tries: int
    errors: list[str]


class Harness:
    """Scripted tries per call; the caller's ``validate`` decides each try."""

    def __init__(self, calls):
        self.script = [list(c) for c in calls]
        self.made = []

    def __call__(
        self,
        *,
        agent,
        ctx,
        system_prompt,
        user_prompt,
        schema,
        schema_name,
        validate,
        fallback,
        images_b64=(),
    ):
        assert agent == "builder" and not images_b64
        call_id = f"builder-{len(self.made) + 1}"
        self.made.append(
            {
                "call_id": call_id,
                "prompt": json.loads(user_prompt),
                "system": system_prompt,
            }
        )
        errors: list[str] = []
        tries = self.script.pop(0) if self.script else []
        for n, parsed in enumerate(tries[:3], start=1):
            value, problems = validate(parsed)
            if not problems:
                return Outcome(agent, call_id, value, "llm", None, n, errors)
            errors += problems
        return Outcome(
            agent, call_id, fallback("rejected_3"), "fallback", "rejected_3", 3, errors
        )


class Var:
    def __init__(self, value=None):
        self.value = value

    def SetValue(self, value, unit):  # noqa: N802
        self.value = value

    def GetValue(self, unit):  # noqa: N802
        return self.value


class Session:
    def __init__(self):
        self.case = SimpleNamespace(Solver=SimpleNamespace(IsSolving=False))
        self.events: list[tuple] = []
        self.held = False

    def save_as(self, path):
        Path(path).write_text(f"a case, save {len(self.events)}", encoding="utf-8")
        self.events.append(("save_as", Path(path).name))

    def close(self):
        self.events.append(("close",))

    def open(self, path):
        self.events.append(("open", Path(path).name))

    def hold(self):
        self.held = True

    def release(self):
        self.held = False

    @contextmanager
    def deadline(self, seconds):
        yield


UNITS = [UnitObjects("H-1 Heater", "heaterop", "H-1", ("Cold A",), ("Hot A",), "Q-H-1")]


def _make(
    tmp_path, *, agent=None, mode="on", deadline_at=1e9, clock=lambda: 0.0, calls=()
):
    objects = {
        "Hot A": SimpleNamespace(Temperature=Var(), Pressure=Var()),
        "H-1 Heater": SimpleNamespace(PressureDrop=Var()),
        "C-1 Column": SimpleNamespace(MaximumIterations=1000),
        "Q-H-1": SimpleNamespace(HeatFlow=Var()),
    }
    session = Session()
    events = []

    def lookup(word, name):
        return objects[name]

    out = tmp_path / "loop" / "r1"
    door = Door(
        session,
        lookup,
        out,
        registry=load_registry(),
        defaults=tpl.load_defaults(),
        log=lambda e, r: events.append((e, r)),
        release_deadline_s=60.0,
    )
    work = tmp_path / "work.hsc"
    work.write_text("the working case", encoding="utf-8")
    slots = {
        i.id: i
        for i in instances_for(UNITS, {}, partial_condenser=False, spec_names={})
    }
    state = {"converged": False, "step_calls": []}

    def column_step(params):
        state["step_calls"].append(dict(params))
        state["converged"] = params.get("start_pair") == "reflux_ratio+distillate_rate"
        return {
            "converged": state["converged"],
            "degrees_of_freedom": 0,
            "products_known": state["converged"],
            "final_pair_active": state["converged"],
        }, state["converged"]

    engine = fr.FreeRounds(
        session=session,
        door=door,
        out_dir=out,
        work_case=work,
        slots=fr.Slots(slots),
        read_status=lambda: {"solved": state["converged"], "unknown_streams": []},
        steps={"column": column_step},
        step_checks={
            "column": lambda p: [] if "start_pair" in p else ["start_pair is needed"]
        },
        cap_range=lambda obj: (1000, 10000) if obj == "C-1 Column" else None,
        deadline_at=deadline_at,
        log=lambda e, r: events.append((e, r)),
        run_agent=agent,
        agent_ctx=object(),
        mode=mode,
        clock=clock,
        instructions="the builder's instructions",
        columns=("C-1 Column",),
        call_ids=list(calls),
    )
    return SimpleNamespace(
        engine=engine,
        objects=objects,
        session=session,
        events=events,
        out=out,
        state=state,
        work=work,
    )


def _answer(action, **fields):
    base = {
        "action": action,
        "reason": "a reason",
        "expect": "an expectation",
        "proposals": [],
        "step": None,
        "params": [],
        "checkpoint": None,
        "object": None,
        "value": None,
    }
    base.update(fields)
    return base


def _hot_part(world):
    """A part that passes once the heater's outlet temperature is set."""
    return fr.Part(
        "heater",
        None,
        lambda result: (
            world.objects["Hot A"].Temperature.value is not None,
            {
                "outlet_temperature_set": world.objects["Hot A"].Temperature.value
                is not None
            },
        ),
    )


def _rounds(world):
    return [
        json.loads(x)
        for x in (world.out / "rounds.jsonl").read_text(encoding="utf-8").splitlines()
    ]


def test_a_part_that_passes_at_once_is_checkpointed_without_a_call(tmp_path):
    harness = Harness([])
    world = _make(tmp_path, agent=harness)
    world.objects["Hot A"].Temperature.value = 80.0
    result = world.engine.run([_hot_part(world)])
    assert result.solved and result.calls_used == 0 and harness.made == []
    assert sorted(result.checkpoints) == ["d0", "heater"]
    assert (world.out / "checkpoints" / "d0.hsc").is_file()
    assert [r["action"] for r in _rounds(world)] == ["fixed", "passed"]


def test_a_write_goes_through_the_door_and_the_estimate_cites_its_call(tmp_path):
    write = _answer(
        "write",
        proposals=[
            {
                "slot_id": "H-1:outlet_temperature",
                "value": 80.0,
                "values": None,
                "unit": "C",
                "source": "llm",
                "ref": "x",
                "reason": "a typical heater outlet",
            }
        ],
    )
    harness = Harness([[write]])
    world = _make(tmp_path, agent=harness)
    result = world.engine.run([_hot_part(world)])
    assert result.solved and result.call_ids == ["builder-1"]
    assert world.objects["Hot A"].Temperature.value == 80.0
    line = [
        json.loads(x)
        for x in (world.out / "write_log.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
    ][-1]
    assert (
        line["source"] == "llm"
        and line["ref"] == "builder-1"
        and line["by"] == "builder"
    )
    rounds = _rounds(world)
    assert [r["action"] for r in rounds] == ["fixed", "write", "passed"]
    assert rounds[1]["by"] == "llm" and rounds[1]["call_id"] == "builder-1"
    assert rounds[1]["answer"]["proposals"][0]["slot"] == "H-1:outlet_temperature"
    prompt = harness.made[0]["prompt"]
    assert (
        prompt["part"] == "heater"
        and prompt["calls_left"] == 40
        and prompt["checkpoints"] == ["d0"]
    )


def test_a_write_on_a_member_with_no_slot_is_refused(tmp_path):
    bad = _answer(
        "write",
        proposals=[
            {
                "slot_id": "H-1:made_up",
                "value": 1.0,
                "values": None,
                "unit": "",
                "source": "llm",
                "ref": "x",
                "reason": "r",
            }
        ],
    )
    world = _make(tmp_path)
    checked, problems = world.engine.check(bad, "heater", "builder-1")
    assert checked is None and "no slot of the case" in problems[0]


def test_call_step_runs_the_step_and_writes_its_record(tmp_path):
    step = _answer(
        "call_step",
        step="column",
        params=[{"name": "start_pair", "value": "reflux_ratio+distillate_rate"}],
    )
    world = _make(tmp_path, agent=Harness([[step]]))
    part = fr.Part(
        "column",
        None,
        lambda result: fr.pass_column(
            result.get("result") if isinstance(result, dict) else None
        ),
    )
    result = world.engine.run([part])
    assert result.solved
    record = json.loads(
        (world.out / "steps" / "1_column.json").read_text(encoding="utf-8")
    )
    assert (
        record["step"] == "column"
        and record["by"] == "builder"
        and record["call_id"] == "builder-1"
    )
    assert (
        record["params"] == {"start_pair": "reflux_ratio+distillate_rate"}
        and record["ok"]
    )
    assert record["result"]["converged"] is True


def test_reset_makes_the_working_case_a_copy_of_the_checkpoint(tmp_path):
    reset = _answer("reset", checkpoint="d0")
    write = _answer(
        "write",
        proposals=[
            {
                "slot_id": "H-1:outlet_temperature",
                "value": 70.0,
                "values": None,
                "unit": "C",
                "source": "llm",
                "ref": "x",
                "reason": "r",
            }
        ],
    )
    world = _make(tmp_path, agent=Harness([[reset], [write]]))
    result = world.engine.run([_hot_part(world)])
    assert result.solved and [r["action"] for r in _rounds(world)] == [
        "fixed",
        "reset",
        "write",
        "passed",
    ]
    assert ("close",) in world.session.events and (
        "open",
        "work.hsc",
    ) in world.session.events
    resets = [r for e, r in world.events if e == "reset"]
    assert resets == [{"checkpoint": "d0"}]
    order = [e[0] for e in world.session.events]
    assert order.index("close") < order.index("open")


def test_set_cap_out_of_range_costs_a_try_and_in_range_is_written(tmp_path):
    too_high = _answer("set_cap", object="C-1 Column", value=99999)
    fine = _answer("set_cap", object="C-1 Column", value=5000)
    world = _make(tmp_path, agent=Harness([[too_high, fine]]))
    part = fr.Part(
        "cap",
        None,
        lambda result: (world.objects["C-1 Column"].MaximumIterations == 5000, {}),
    )
    result = world.engine.run([part])
    assert result.solved and result.calls_used == 1
    rounds = _rounds(world)
    assert rounds[1]["action"] == "set_cap" and any(
        "99999" in x for x in rounds[1]["refused"]
    )


def test_stop_ends_the_build_unsolved(tmp_path):
    world = _make(
        tmp_path, agent=Harness([[_answer("stop", reason="nothing left to try")]])
    )
    result = world.engine.run([_hot_part(world)])
    assert not result.solved and "nothing left to try" in result.stop_reason


def test_three_refused_tries_switch_back_to_the_fixed_menu(tmp_path):
    bad = _answer("reset", checkpoint="no such checkpoint")
    world = _make(tmp_path, agent=Harness([[bad, bad, bad]]))
    runs = []
    part = fr.Part("heater", lambda: runs.append(1), lambda result: (False, {}))
    result = world.engine.run([part])
    assert not result.solved and result.free_rounds == "switched_back"
    assert "fixed menu ended" in result.stop_reason
    actions = [r["action"] for r in _rounds(world)]
    assert actions == ["fixed", "refused", "reset_and_run", "raise_cap_once"]
    assert len(runs) == 2  # the fixed action, then once more after the reset
    assert world.objects["C-1 Column"].MaximumIterations == 10000


def test_with_the_agents_off_the_fixed_menu_runs(tmp_path):
    world = _make(tmp_path, agent=None)
    result = world.engine.run([fr.Part("heater", None, lambda result: (False, {}))])
    assert result.free_rounds == "off" and not result.solved and result.calls_used == 0


def test_the_call_limit_ends_the_build_unsolved(tmp_path):
    world = _make(tmp_path, agent=Harness([]), calls=[f"reader-{n}" for n in range(40)])
    result = world.engine.run([_hot_part(world)])
    assert not result.solved and result.stop_reason.startswith("call limit")


def test_the_wall_deadline_ends_the_build_unsolved(tmp_path):
    clock = iter([0.0, 0.0, 10.0, 10.0, 10.0, 10.0, 10.0])
    world = _make(
        tmp_path, agent=Harness([]), deadline_at=5.0, clock=lambda: next(clock)
    )
    result = world.engine.run([_hot_part(world)])
    assert not result.solved and result.stop_reason.startswith("wall deadline")


# -- the pass tests of the parts -----------------------------------------------------------


def test_the_pass_tests_of_the_parts():
    lines = SimpleNamespace(
        lines=[
            {"seq": 1, "ok": True, "read_back_ok": True},
            {"seq": 2, "ok": True, "read_back_ok": None},
        ],
        refused=[],
    )
    assert fr.pass_round0(lines)[0]
    bad = SimpleNamespace(
        lines=[{"seq": 1, "ok": True, "read_back_ok": False}], refused=[]
    )
    assert fr.pass_round0(bad) == (
        False,
        {"writes": 1, "failed_seq": [1], "refused": 0},
    )
    assert fr.pass_column(
        {
            "converged": True,
            "degrees_of_freedom": 0,
            "products_known": True,
            "final_pair_active": True,
        }
    )[0]
    assert not fr.pass_column(
        {
            "converged": True,
            "degrees_of_freedom": 1,
            "products_known": True,
            "final_pair_active": True,
        }
    )[0]
    assert fr.pass_reaction({"beds": [{"outlet_known": True}], "met": True})[0]
    assert not fr.pass_reaction({"beds": [{"outlet_known": True}], "met": False})[0]
    solved = SimpleNamespace(solved=True)
    assert fr.pass_open_loop(solved, [{"ignored": True}])[0]
    assert not fr.pass_open_loop(solved, [{"ignored": False}])[0]
    states = {"R1": {"state": "Converged"}, "R2": {"state": "Converged"}}
    assert fr.pass_recycle("R2", ["R1", "R2"], states, True)[0]
    assert not fr.pass_recycle(
        "R2", ["R1", "R2"], {**states, "R1": {"state": "MaxIterations"}}, True
    )[0]
    assert not fr.pass_recycle("R1", ["R1", "R2"], states, False)[0]


def _strict(schema, path="$"):
    problems = []
    types = schema.get("type")
    types = [types] if isinstance(types, str) else list(types or [])
    if "object" in types:
        if schema.get("additionalProperties") is not False:
            problems.append(path)
        if set(schema.get("required", [])) != set(schema.get("properties", {})):
            problems.append(path)
        for key, sub in schema.get("properties", {}).items():
            problems += _strict(sub, f"{path}.{key}")
    if "array" in types:
        problems += _strict(schema["items"], f"{path}[]")
    return problems


def test_the_answer_schema_is_strict():
    assert _strict(fr.ANSWER_SCHEMA) == []
    assert fr.ANSWER_SCHEMA["properties"]["action"]["enum"] == list(fr.MENU)


def test_the_builders_instructions_hold_no_case_and_no_number():
    text = fr.INSTRUCTIONS.read_text(encoding="utf-8")
    assert not re.search(r"\d", re.sub(r"[Rr]ound 0", "", text))  # no number of a case
    assert not re.search(r"\b[A-Z]{1,2}-?\d", text)
    for word in ("write", "call_step", "reset", "set_cap", "stop", "reason", "expect"):
        assert f"`{word}`" in text
