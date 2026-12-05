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

import pytest

from sketch2sim.optim.hysys import SessionError, SessionTimeout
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

    def __init__(self, calls, images=0):
        self.script = [list(c) for c in calls]
        self.made = []
        self.images = images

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
        budget_s=None,
    ):
        assert agent == "builder" and len(images_b64) == self.images
        call_id = f"builder-{len(self.made) + 1}"
        self.made.append(
            {
                "call_id": call_id,
                "prompt": json.loads(user_prompt),
                "system": system_prompt,
                "budget_s": budget_s,
                "images": len(images_b64),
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


def _passes(world):
    """The pass tests' verdicts, from the event log (``pass_test``): rounds.jsonl holds
    only the fields that STRUCTURE.md 4.6 names (review T9-r, finding 5)."""
    return [r for e, r in world.events if e == "pass_test"]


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
        and prompt["calls_left"] == fr.CALL_LIMIT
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


def test_a_columns_final_purity_is_not_the_builders_slot(tmp_path):
    """Amendment 82, 82.4, (p2): a free round's write that names a column's final
    purity is refused, and the prompt's slots leave it out; the column step's final
    half writes it (made up: a column slot beside the stand-in's heater). The refusal
    and builder.md do not call the slot the loop's: there a loop is a recycle's (the
    review of (p1) to (p3), note 5)."""
    slot = tpl.slot("distillation", "final_purity")
    inst = SimpleNamespace(
        id="C-1:final_purity",
        object_kind=slot.object_kind,
        object_name="C-1 Column/A Purity",
        slot=slot,
    )
    harness = Harness([])
    world = _make(tmp_path, agent=harness)
    world.engine.slots = fr.Slots({**world.engine.slots.by_id, inst.id: inst})
    bad = _answer(
        "write",
        proposals=[
            {
                "slot_id": inst.id,
                "value": 0.5,
                "values": None,
                "unit": "",
                "source": "llm",
                "ref": "x",
                "reason": "r",
            }
        ],
    )
    checked, problems = world.engine.check(bad, "heater", "builder-1")
    assert checked is None
    assert any(
        "a column's final purity is not the builder's slot" in p for p in problems
    )
    text = fr.INSTRUCTIONS.read_text(encoding="utf-8")
    assert "and so is a column's final purity: the column step's final half" in text
    assert "the loop's" not in text
    world.engine.ask("heater", {}, {"solved": False})
    shown = harness.made[-1]["prompt"]["slots"]
    assert inst.id not in shown
    assert shown == sorted(set(world.engine.slots.by_id) - {inst.id})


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


def test_set_cap_on_a_column_is_refused_in_a_part_without_the_column_step(tmp_path):
    """Amendment 67 (67.2, item 2; ``STRUCTURE.md`` 6.3): in the free rounds
    ``set_cap`` on a column is refused in every part. Where the part offers no step
    ``column`` (a Recycle's part, say), the problem says that this part does not offer
    the step whose ``iteration_cap`` is a column's cap; nothing is written."""
    in_range = _answer("set_cap", object="C-1 Column", value=5000)
    world = _make(tmp_path, agent=Harness([[in_range, _answer("stop")]]))
    world.engine.part_steps = {"cap": fr.StepTable({"recycle": lambda p: ({}, True)})}
    part = fr.Part(
        "cap",
        None,
        lambda result: (world.objects["C-1 Column"].MaximumIterations == 5000, {}),
    )
    result = world.engine.run([part])
    assert not result.solved and result.calls_used == 1
    assert world.objects["C-1 Column"].MaximumIterations == 1000
    rounds = _rounds(world)
    assert rounds[1]["action"] == "stop"
    refused = rounds[1]["refused"]
    assert len(refused) == 1, refused
    assert "iteration_cap" in refused[0], refused
    assert "which this part does not offer" in refused[0], refused


def test_set_cap_on_a_column_costs_a_try_and_names_the_column_steps_cap(tmp_path):
    """B-S1's request 9: ``set_cap`` on a column would write its cap and run nothing,
    so the column's state could not change. The check refuses it (a try, not a round),
    in range or not, and its problem names the column step's own ``iteration_cap``;
    nothing is written. A Recycle's cap stays on the menu
    (``test_spec_loop_long_order``)."""
    too_high = _answer("set_cap", object="C-1 Column", value=99999)
    in_range = _answer("set_cap", object="C-1 Column", value=5000)
    world = _make(tmp_path, agent=Harness([[too_high, in_range, _answer("stop")]]))
    part = fr.Part(
        "cap",
        None,
        lambda result: (world.objects["C-1 Column"].MaximumIterations == 5000, {}),
    )
    result = world.engine.run([part])
    assert not result.solved and result.calls_used == 1
    assert world.objects["C-1 Column"].MaximumIterations == 1000
    rounds = _rounds(world)
    assert rounds[1]["action"] == "stop"
    refused = rounds[1]["refused"]
    assert len(refused) == 2, refused
    assert all(
        "iteration_cap" in x and "which runs the column" in x for x in refused
    ), refused


def test_stop_ends_the_build_unsolved(tmp_path):
    world = _make(
        tmp_path, agent=Harness([[_answer("stop", reason="nothing left to try")]])
    )
    result = world.engine.run([_hot_part(world)])
    assert not result.solved and "nothing left to try" in result.stop_reason
    # the builder's stop has its own line before the end (4.6)
    rounds = _rounds(world)
    assert [(r["action"], r["by"]) for r in rounds] == [
        ("fixed", "code"),
        ("stop", "llm"),
    ]
    assert rounds[1]["call_id"] == "builder-1"
    assert rounds[1]["answer"]["reason"] == "nothing left to try"
    stop = _passes(world)[-1]
    assert (stop["action"], stop["by"], stop["passed"]) == ("stop", "llm", False)
    assert stop["detail"] == {"outlet_temperature_set": False}


def test_a_reset_goes_no_further_back_than_the_last_passed_parts_checkpoint(tmp_path):
    """Amendment 82, 82.4, (p3): once part ``recycle:R1`` has passed, the builder's
    prompt shows only its checkpoint; a reset to ``d0``, behind it, is refused by name,
    and the reset to it is taken, so the parts that passed stay as they are. The
    builder's instructions say what a reset takes back."""
    back = _answer("reset", checkpoint="d0")
    here = _answer("reset", checkpoint="recycle:R1")
    harness = Harness([[back, here], [_answer("stop")]])
    world = _make(tmp_path, agent=harness)
    parts = [
        fr.Part("recycle:R1", None, lambda last: (True, {})),
        fr.Part("heater", None, lambda last: (False, {})),
    ]
    world.engine.run(parts)
    assert harness.made[0]["prompt"]["checkpoints"] == ["recycle:R1"]
    assert world.engine.reset_target() == "recycle:R1"
    assert [r for e, r in world.events if e == "reset"] == [
        {"checkpoint": "recycle:R1"}
    ]
    [taken] = [r for r in _rounds(world) if r["action"] == "reset"]
    assert any("'d0' lies behind 'recycle:R1'" in x for x in taken["refused"])
    checked, problems = world.engine.check(back, "heater", "builder-3")
    assert checked is None and problems == [
        "checkpoint 'd0' lies behind 'recycle:R1', the checkpoint of the last part that"
        " passed: a reset goes no further back"
    ]
    # before any part passed the reset goes to d0, no part's checkpoint: the texts say
    # so (the review of (p1) to (p3), note 6)
    none = _answer("reset", checkpoint="no such checkpoint")
    checked, problems = world.engine.check(none, "heater", "builder-4")
    assert checked is None and problems == [
        "checkpoint 'no such checkpoint' does not exist; a reset goes to 'recycle:R1',"
        " the checkpoint of the last part that passed (d0 before any part passed)"
    ]
    text = fr.INSTRUCTIONS.read_text(encoding="utf-8")
    assert "a reset to an earlier checkpoint is refused" in text
    assert "the last part that passed (`d0` before any part passed)" in text


def test_three_refused_tries_switch_back_to_the_fixed_menu(tmp_path):
    bad = _answer("reset", checkpoint="no such checkpoint")
    world = _make(tmp_path, agent=Harness([[bad, bad, bad]]))
    runs = []
    part = fr.Part("heater", lambda: runs.append(1), lambda result: (False, {}))
    result = world.engine.run([part])
    assert not result.solved and result.free_rounds == "switched_back"
    assert "fixed menu ended" in result.stop_reason
    rounds = _rounds(world)
    assert [(r["action"], r["by"]) for r in rounds] == [
        ("fixed", "code"),
        ("refused", "fallback"),
        ("reset_and_run", "fallback"),
        ("raise_cap_once", "fallback"),
        ("stop", "fallback"),
    ]
    assert len(runs) == 2  # the fixed action, then once more after the reset
    assert world.objects["C-1 Column"].MaximumIterations == 10000


def test_with_the_agents_off_the_fixed_menu_runs(tmp_path):
    world = _make(tmp_path, agent=None)
    result = world.engine.run([fr.Part("heater", None, lambda result: (False, {}))])
    assert result.free_rounds == "off" and not result.solved and result.calls_used == 0


def test_the_call_limit_ends_the_build_unsolved(tmp_path):
    world = _make(
        tmp_path,
        agent=Harness([]),
        calls=[f"reader-{n}" for n in range(fr.CALL_LIMIT)],
    )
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
    solved = SimpleNamespace(solved=True)
    assert fr.pass_open_loop(solved, [{"ignored": True}])[0]
    assert not fr.pass_open_loop(solved, [{"ignored": False}])[0]
    # the parts of R-S1's steps (2, 5, 6, 8 and 9): the next two tests


def _rs1_reaction(beds=None, *, met=True, sizings_met=None, error=None):
    """A record of R-S1's step ``reaction`` in its own words, the shape of
    ``test_spec_loop_step_calls``' records: each bed ``solved``, the result's ``met``."""
    result = None
    if error is None:
        result = {
            "beds": [{"name": "BED-1", "solved": True, "met": True}]
            if beds is None
            else beds,
            "met": met,
        }
        if sizings_met is not None:
            result["sizings_met"] = sizings_met
    return {
        "step": "reaction",
        "params": {},
        "result": result,
        "ok": error is None and bool(met),
        "seconds": 0.1,
        "error": error,
    }


def _rs1_close(uid="RCY-2", state="converged", others=None, columns=None):
    """A record of R-S1's step ``recycle`` in mode ``close``, in its own words: the
    lowercase states of ``recycle_step.STATES``."""
    return {
        "step": "recycle",
        "mode": "close",
        "params": {"recycle": uid},
        "result": {
            "recycle": uid,
            "state": state,
            "others": {"RCY-1": "converged"} if others is None else others,
            "columns_converged": {"COL-1": True} if columns is None else columns,
        },
        "ok": True,
        "seconds": 0.1,
        "error": None,
    }


def test_the_reaction_and_recycle_pass_tests_read_r_s1s_words():
    """Parts 2, 5, 6, 8 and 9 pass on R-S1's own words, through ``step_calls.step_ok``
    (the advising session's word of 2 Dec, about 21:30; H4, question 1): a bed reads
    ``solved``, a Recycle ``converged``. The words read before, a bed's
    ``outlet_known`` and the state ``Converged``, pass nothing."""
    good = _rs1_reaction()
    ok, detail = fr.pass_reaction(good)
    assert ok and detail["unsolved"] == [] and detail["met"] is True
    unsolved = _rs1_reaction(
        [{"name": "BED-1", "solved": False, "met": True, "outlet_known": True}]
    )
    ok, detail = fr.pass_reaction(unsolved)
    assert not ok and detail["unsolved"] == ["BED-1"]
    assert not fr.pass_reaction(_rs1_reaction(met=False))[0]
    assert not fr.pass_reaction(_rs1_reaction(error={"class": "Stop", "text": "x"}))[0]
    # the words read before: a flat result whose beds read outlet_known
    assert not fr.pass_reaction({"beds": [{"outlet_known": True}], "met": True})[0]
    # part 6 reads each bed's own sizing; part 9 as part 2 since amendment 85, 85.3,
    # (r5): at least one bed, none unsolved, and met
    assert fr.pass_reaction(_rs1_reaction(sizings_met=True), part="reaction_resize")[0]
    assert not fr.pass_reaction(
        _rs1_reaction(sizings_met=False), part="reaction_resize"
    )[0]
    assert not fr.pass_reaction(_rs1_reaction([]), part="reaction_closed")[0]
    assert fr.pass_reaction(good, part="reaction_closed")[0]
    with pytest.raises(ValueError):
        fr.pass_reaction(good, part="recycle:RCY-2")
    # a Recycle and every Recycle closed before it converged; every column converged
    closed = _rs1_close()
    ok, detail = fr.pass_recycle("RCY-2", closed, closed=["RCY-1"])
    assert ok and detail["state"] == "converged"
    assert detail["earlier"] == {"RCY-1": "converged"}
    assert not fr.pass_recycle("RCY-2", _rs1_close(state="Converged"))[0]
    earlier_open = _rs1_close(others={"RCY-1": "unconverged"})
    assert not fr.pass_recycle("RCY-2", earlier_open, closed=["RCY-1"])[0]
    assert fr.pass_recycle("RCY-2", earlier_open)[0]
    assert not fr.pass_recycle("RCY-2", _rs1_close(columns={"COL-1": False}))[0]
    assert not fr.pass_recycle("RCY-1", closed)[0]  # another Recycle's record
    # a last result that is no step's record: none yet, a write's door results
    for last in (None, [SimpleNamespace(ok=True)], "converged"):
        assert fr.pass_reaction(last)[0] is False
        assert fr.pass_recycle("RCY-2", last)[0] is False


def test_the_pass_tests_read_the_record_that_call_step_keeps(tmp_path):
    """H4, question 2: ``call_step`` keeps R-S1's record whole under ``result`` and
    merges nothing; the pass tests read R-S1's record there."""
    world = _make(tmp_path, agent=None)
    world.engine.steps = {
        "reaction": lambda params: (_rs1_reaction(), True),
        "recycle": lambda params: (_rs1_close(), True),
    }
    record = world.engine.call_step("reaction", {}, "reaction", by="rule", call_id=None)
    assert record["result"] == _rs1_reaction()
    assert fr.pass_reaction(record) == fr.pass_reaction(_rs1_reaction())
    assert fr.pass_reaction(record)[0]
    record = world.engine.call_step(
        "recycle", {"recycle": "RCY-2"}, "recycle:RCY-2", by="rule", call_id=None
    )
    assert record["result"] == _rs1_close()
    assert fr.pass_recycle("RCY-2", record, closed=["RCY-1"])[0]
    # a step that raised: call_step's own error, no record of R-S1
    world.engine.steps = {"reaction": lambda params: 1 / 0}
    record = world.engine.call_step("reaction", {}, "reaction", by="rule", call_id=None)
    ok, detail = fr.pass_reaction(record)
    assert not ok and detail["error"] == "ZeroDivisionError"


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
    # no number of a case (`d0` is a checkpoint's name)
    assert not re.search(r"\d", re.sub(r"[Rr]ound 0|`d0`", "", text))
    assert not re.search(r"\b[A-Z]{1,2}-?\d", text)
    for word in ("write", "call_step", "reset", "set_cap", "stop", "reason", "expect"):
        assert f"`{word}`" in text


# -- task 9: the stage's parts on the engine ------------------------------------------------


def _door_result(lines, refused=(), first_seq=1):
    """A door's result: (slot, ok, read_back_ok) per line written, and the refused slots."""
    return SimpleNamespace(
        passed=[SimpleNamespace(proposal=SimpleNamespace(slot=s)) for s, _, _ in lines],
        lines=[
            {"seq": n, "ok": ok, "read_back_ok": back}
            for n, (_, ok, back) in enumerate(lines, start=first_seq)
        ],
        refused=[
            (SimpleNamespace(proposal=SimpleNamespace(slot=s)), ["a made-up problem"])
            for s in refused
        ],
    )


def test_the_tally_of_writes_takes_each_slots_latest_outcome():
    tally = fr.WriteTally(frozenset("abcd"))
    first = _door_result([("a", True, True), ("b", True, False), ("c", False, None)])
    ok, detail = tally.test(first)
    assert not ok and detail == {
        "slots": 3,
        "failed_slots": ["b", "c"],
        "missing_slots": ["d"],
        "failed_seq": [2, 3],
        "refused": 0,
    }
    assert tally.test(first)[1]["slots"] == 3  # the same result counts once
    # later writes of b, c and d that read back equal replace their earlier outcomes; a
    # read the registry does not verify (null) is no failure
    ok, detail = tally.test(
        _door_result(
            [("b", True, True), ("c", True, None), ("d", True, True)], first_seq=4
        )
    )
    assert ok and detail["failed_slots"] == detail["missing_slots"] == []
    assert detail["slots"] == 4
    # a refused item is a failed write of its slot
    ok, detail = tally.test(_door_result([], refused=["d"]))
    assert not ok and detail["failed_slots"] == ["d"] and detail["refused"] == 1
    # a result that is no door's (a step record, none) adds nothing
    assert tally.test({"step": "column"})[1]["slots"] == 4


def test_after_a_reset_one_write_does_not_pass_round_0():
    """Review T9-r, finding 2: after a reset (a new generation) the case holds none of the
    part's values, so each of its slots needs its write again; a write of anything that
    is not a slot of the part (the builder's cap, its ref ``cap``) is not counted."""
    tally = fr.WriteTally(frozenset("abc"))
    assert tally.test(_door_result([(s, True, True) for s in "abc"]))[0]
    ok, detail = tally.test(
        _door_result([("a", True, True)], first_seq=4), generation=1
    )
    assert not ok and detail["missing_slots"] == ["b", "c"]
    ok, detail = tally.test(
        _door_result([("cap", True, None)], first_seq=5), generation=1
    )
    assert not ok and detail["slots"] == 1 and detail["missing_slots"] == ["b", "c"]
    ok, detail = tally.test(
        _door_result([("b", True, True), ("c", True, True)], first_seq=6), 1
    )
    assert ok and detail["slots"] == 3
    # the next reset: every slot is missing again, and none means no pass
    ok, detail = tally.test(None, generation=2)
    assert not ok and detail["missing_slots"] == ["a", "b", "c"]


def test_the_column_pass_test_needs_every_product_known_and_the_final_pair():
    reads = {
        "converged": True,
        "degrees_of_freedom": 0,
        "products_known": {"D": True, "B": True},
        "final_pair_active": True,
    }
    assert fr.pass_column(reads) == (True, reads)
    assert fr.pass_column({"step": "column", "result": reads})[0]  # a step record
    for change in (
        {"products_known": {"D": True, "B": False}},
        {"products_known": {"D": True, "B": None}},
        {"products_known": {}},
        {"products_known": None},
        {"final_pair_active": None},
        {"final_pair_active": "yes"},
        {"degrees_of_freedom": None},
        {"converged": None},
    ):
        assert not fr.pass_column({**reads, **change})[0], change
    assert not fr.pass_column(None)[0] and not fr.pass_column("converged")[0]


def test_the_fixed_menu_raises_a_parts_own_cap(tmp_path):
    """6.5: a part with its own cap raise (the column part: its step again with the cap
    at the top of its range) gets it in place of the cap of every column."""
    world = _make(tmp_path, agent=None)
    raised = []
    part = fr.Part(
        "column",
        lambda: {"converged": False},
        lambda last: (bool(last and last.get("converged")), {}),
        raise_cap=lambda: raised.append(1) or {"converged": True},
    )
    result = world.engine.run([part])
    assert result.solved and raised == [1] and world.engine.resets == 1
    assert [r["action"] for r in _rounds(world)] == [
        "fixed",
        "reset_and_run",
        "raise_cap_once",
        "passed",
    ]
    assert world.objects["C-1 Column"].MaximumIterations == 1000


def test_a_cap_raised_on_every_column_does_not_pass_round_0(tmp_path):
    """6.5: without a part's own cap raise, the fixed menu writes every column's cap; that
    write is no value of the part, so round 0 keeps its failed result."""
    world = _make(tmp_path, agent=None)
    failed = SimpleNamespace(
        lines=[{"seq": 1, "ok": False, "read_back_ok": None}], refused=[]
    )
    result = world.engine.run([fr.Part("round0", lambda: failed, fr.pass_round0)])
    assert not result.solved
    assert result.stop_reason == "the fixed menu ended on part round0"
    assert [(r["action"], r["passed"]) for r in _passes(world)] == [
        ("fixed", False),
        ("reset_and_run", False),
        ("raise_cap_once", False),
        ("stop", False),
    ]
    assert world.objects["C-1 Column"].MaximumIterations == 10000


def test_the_fixed_menus_cap_write_is_the_parts_last_action_not_its_result(tmp_path):
    """Amendment 88, 88.3 (b): in a part with no raise of its own, the fixed menu's cap
    write keeps the part's last result (``last``) but is its last action (``acted``), so
    a test that needs its own call last can tell the two apart; the part's own action,
    again after the reset, is both."""
    world = _make(tmp_path, agent=None)
    record = {"step": "made up", "met": True}
    seen = []

    def passed(last):
        seen.append((last is record, world.engine.acted is last, world.engine.acted))
        return False, {}

    result = world.engine.run([fr.Part("round0", lambda: record, passed)])
    assert not result.solved
    # the action, the reset and the action again, the cap write
    assert [s[:2] for s in seen] == [(True, True), (True, True), (True, False)]
    assert seen[-1][2] is not None and seen[-1][2] is not record
    assert world.objects["C-1 Column"].MaximumIterations == 10000


def test_the_builders_reset_bullet_says_that_the_answer_names_the_checkpoint():
    """Amendment 88, 88.3 (c): the bullet of ``reset`` in ``builder.md`` says that the
    answer names the checkpoint in ``checkpoint``, and that an answer that names none,
    or another one, is refused."""
    text = fr.INSTRUCTIONS.read_text(encoding="utf-8")
    [bullet] = [line for line in text.splitlines() if line.startswith("- `reset`:")]
    assert "your answer names it in `checkpoint`" in bullet
    assert "an answer that names no checkpoint, or another one, is refused" in bullet


def test_a_step_gives_its_own_error_and_sees_who_calls_it(tmp_path):
    world = _make(tmp_path, agent=None)
    seen = []

    def step(params):
        seen.append(dict(world.engine.calling))
        return {"converged": False}, False, {"class": "NotConverged", "text": "made up"}

    world.engine.steps = {"column": step}
    record = world.engine.call_step(
        "column", {"start_pair": "x"}, "column", by="rule", call_id=None
    )
    assert seen == [{"by": "rule", "call_id": None, "part": "column"}]
    assert record["ok"] is False
    assert record["error"] == {"class": "NotConverged", "text": "made up"}
    saved = json.loads(
        (world.out / "steps" / "1_column.json").read_text(encoding="utf-8")
    )
    assert saved["error"]["class"] == "NotConverged" and saved["by"] == "rule"


@pytest.mark.parametrize(
    "error", [SessionError("HYSYS is gone"), SessionTimeout("a call past its deadline")]
)
def test_a_session_error_in_a_step_is_recorded_then_raised(tmp_path, error):
    world = _make(tmp_path, agent=None)

    def step(params):
        raise error

    world.engine.steps = {"column": step}
    with pytest.raises(type(error)):
        world.engine.call_step("column", {}, "column", by="rule", call_id=None)
    saved = json.loads(
        (world.out / "steps" / "1_column.json").read_text(encoding="utf-8")
    )
    assert saved["error"] == {
        "class": type(error).__name__,
        "text": str(error),
        "fatal": True,
    }


def test_a_deadline_inside_a_part_ends_the_build_unsolved(tmp_path):
    """6.4: a release or a call past its own deadline is a limit: unsolved, with why."""
    world = _make(tmp_path, agent=None)

    def late():
        raise SessionTimeout("release: past its 60 s")

    result = world.engine.run([fr.Part("round0", late, fr.pass_round0)])
    assert not result.solved and result.last_part == "round0"
    assert result.stop_reason == "a deadline: SessionTimeout: release: past its 60 s"
    assert (
        "free_rounds_stop",
        {"reason": result.stop_reason, "part": "round0"},
    ) in world.events


def test_another_session_error_inside_a_part_ends_the_stage(tmp_path):
    world = _make(tmp_path, agent=None)

    def gone():
        raise SessionError("HYSYS is gone")

    with pytest.raises(SessionError, match="HYSYS is gone"):
        world.engine.run([fr.Part("round0", gone, fr.pass_round0)])


def test_the_builders_call_carries_the_drawing_only_when_it_is_given(tmp_path):
    """Section 9: the drawing goes with the builder's calls only in an open-book run; the
    call's budget is the time left before the deadline."""
    world = _make(
        tmp_path, agent=Harness([[_answer("stop")]], images=1), deadline_at=600.0
    )
    world.engine.images_b64 = ("a drawing",)
    world.engine.run([_hot_part(world)])
    (made,) = world.engine.run_agent.made
    assert made["images"] == 1 and made["budget_s"] == 600.0
    closed = _make(tmp_path / "closed", agent=Harness([[_answer("stop")]]))
    closed.engine.run([_hot_part(closed)])
    assert closed.engine.run_agent.made[0]["images"] == 0


def test_the_stage_notes_its_own_line(tmp_path):
    world = _make(tmp_path, agent=None)
    world.engine.note(
        "done", "fixed", "code", {"solved": True}, passed=True, detail={"built": "x"}
    )
    (line,) = _rounds(world)
    assert (line["part"], line["action"], line["by"]) == ("done", "fixed", "code")
    # the fields that STRUCTURE.md 4.6 names, and no other (review T9-r, finding 5);
    # the short order has no Recycle
    assert set(line) == {
        "round",
        "seconds",
        "action",
        "part",
        "by",
        "call_id",
        "answer",
        "refused",
        "checkpoint",
        "calls_used",
        "report",
    }
    assert line["report"] == {"solved": True, "recycles": []}
    (test,) = _passes(world)
    assert (test["part"], test["passed"], test["detail"]) == (
        "done",
        True,
        {"built": "x"},
    )


def test_the_fixed_menu_follows_the_order_it_is_given(tmp_path):
    """6.5: the stage gives the plain chooser's order; another order of the same actions
    is followed as given, and an order that does not end with ``stop`` is refused."""
    from sketch2sim.optim.spec_loop import stage

    assert stage.PlainChooser().order == fr.FIXED_ORDER
    world = _make(tmp_path, agent=None)
    world.engine.fixed_order = ("raise_cap_once", "stop")
    result = world.engine.run([fr.Part("heater", None, lambda last: (False, {}))])
    assert not result.solved and world.engine.resets == 0
    assert [r["action"] for r in _rounds(world)] == ["fixed", "raise_cap_once", "stop"]
    for order in ((), ("reset_and_run",), ("change_one_value", "stop")):
        with pytest.raises(ValueError, match="no fixed menu"):
            fr.FreeRounds(**{**_engine_fields(world.engine), "fixed_order": order})


def _engine_fields(engine):
    """The fields a new engine needs, taken from a made one."""
    names = (
        "session door out_dir work_case slots read_status steps step_checks cap_range"
        " deadline_at log"
    ).split()
    return {n: getattr(engine, n) for n in names}


def test_a_steps_flat_parameters_take_the_steps_own_form(tmp_path):
    """Review T9-r, finding 1: the answer's params hold scalars; the step's own form (the
    column: the pairs as lists, the start goals as a mapping) is what its check gets and
    what the records hold. A name given twice is refused; the prompt shows the step's
    parameters."""
    from sketch2sim.optim.spec_loop import column_step

    seen = []
    harness = Harness([])
    world = _make(tmp_path, agent=harness)
    world.engine.step_forms = {"column": column_step.from_flat}
    world.engine.step_checks = {"column": lambda p: seen.append(dict(p)) or []}
    flat = [
        {"name": "start_pair", "value": "reflux_ratio+distillate_rate"},
        {"name": "final_pair", "value": "purity+reflux_ratio"},
        {"name": "start_goal_reflux_ratio", "value": 2.0},
        {"name": "start_goal_distillate_rate", "value": 50.0},
        {"name": "iteration_cap", "value": 1000.0},
    ]
    answer = _answer("call_step", step="column", params=flat)
    checked, problems = world.engine.check(answer, "column", "builder-1")
    want = {
        "start_pair": ["reflux_ratio", "distillate_rate"],
        "final_pair": ["purity", "reflux_ratio"],
        "start_goals": {"reflux_ratio": 2.0, "distillate_rate": 50.0},
        "iteration_cap": 1000,
    }
    assert problems == [] and checked["params"] == want and seen == [want]
    twice = _answer(
        "call_step",
        step="column",
        params=[*flat, {"name": "iteration_cap", "value": 2}],
    )
    checked, problems = world.engine.check(twice, "column", "builder-1")
    assert checked is None
    assert problems[0] == "params name ['iteration_cap'] more than once"
    world.engine.step_help = {
        "column": {"start_pair": ["reflux_ratio+distillate_rate"]}
    }
    world.engine.ask("column", {"converged": False}, {"solved": False})
    assert harness.made[-1]["prompt"]["step_params"] == {
        "column": {"start_pair": ["reflux_ratio+distillate_rate"]}
    }


def test_a_free_round_write_cites_its_line_as_round_0_does(tmp_path):
    """Review T9-r, finding 3: before, a free round's write ran ``check_proposal`` only, so
    a value that cited an answer, a drawing value, a web page or an added answer was
    written whatever it was."""
    world = _make(tmp_path)
    world.engine.slots = fr.Slots(
        world.engine.slots.by_id,
        cited={
            "answer": {
                "a5": {
                    "id": "a5",
                    "quantity": "temperature",
                    "location": {"kind": "unit", "label": "H-1", "port": "outlet"},
                    "value": 150,
                    "unit": "C",
                    "source": "answer",
                }
            },
            "drawing": {"k1": {"id": "k1", "value": 80.0}},
        },
    )

    def check(**fields):
        entry = {
            "slot_id": "H-1:outlet_temperature",
            "value": 80.0,
            "values": None,
            "unit": "C",
            "source": "llm",
            "ref": "",
            "reason": "a typical outlet",
        }
        entry.update(fields)
        answer = _answer("write", proposals=[entry])
        return world.engine.check(answer, "heater", "builder-1")

    assert check()[1] == []
    assert check(source="answer", ref="a5", value=150.0)[1] == []
    assert check(source="answer", ref="a5", value=151.0)[1] == [
        "H-1:outlet_temperature: the value does not equal answer 'a5' in 'C'"
    ]
    assert check(source="drawing", ref="k1")[1] == []
    assert check(source="drawing", ref="k2")[1] == [
        "H-1:outlet_temperature: the value does not equal the kept drawing value 'k2'"
    ]
    for source in ("web", "user_added"):
        checked, problems = check(source=source, ref="x")
        assert checked is None and "does not equal" in problems[0], problems


def test_reset_and_checkpoint_run_under_their_deadline(tmp_path):
    """Review T9-r, finding 6: each save, close and open of a checkpoint or a reset runs
    under the session's deadline (``io_s``)."""
    world = _make(tmp_path, agent=None)
    world.engine.io_s = 42.0
    seen = []
    real = world.session.deadline

    def deadline(seconds):
        seen.append(seconds)
        return real(seconds)

    world.session.deadline = deadline
    world.engine.checkpoint("d0")
    world.engine.reset("d0")
    assert seen == [42.0, 42.0, 42.0]


def test_no_free_round_starts_that_one_builder_try_cannot_end_before_the_reserve(
    tmp_path,
):
    """Review T9-r, finding 6: the harness bounds only the tries after the first, so a
    free round starts only when one try fits before the deadline less the end reserve."""
    clock = [0.0]
    harness = Harness([[_answer("stop")]])
    world = _make(tmp_path, agent=harness, deadline_at=100.0, clock=lambda: clock[0])
    world.engine.try_s = 300.0
    result = world.engine.run([_hot_part(world)])
    assert not result.solved and harness.made == []
    assert result.stop_reason == (
        "wall deadline (less the end reserve): 100 s left, less than one try of the"
        " builder (300 s)"
    )


def test_no_free_round_starts_whose_hysys_deadlines_cannot_end_before_the_reserve(
    tmp_path,
):
    """Amendment 24, 24.8, item 1: a round starts only when the time left also holds that
    round's own HYSYS deadlines (``round_hysys_s``, by part and kind), so the build ends
    by its own end, unsolved with the reason, and not by the wall."""
    clock = [0.0]
    asked = []
    harness = Harness([[_answer("stop")]])
    world = _make(tmp_path, agent=harness, deadline_at=100.0, clock=lambda: clock[0])
    world.engine.try_s = 30.0

    def round_hysys_s(part, kind):
        asked.append((part, kind))
        return 80.0

    world.engine.round_hysys_s = round_hysys_s
    result = world.engine.run([_hot_part(world)])
    assert not result.solved and harness.made == []
    assert asked == [("heater", "free")]
    assert result.stop_reason == (
        "wall deadline (less the end reserve): 100 s left, less than one round: one try"
        " of the builder (30 s) and the round's HYSYS deadlines (80 s)"
    )


def test_no_fixed_round_starts_whose_hysys_deadlines_cannot_end_before_the_reserve(
    tmp_path,
):
    clock = [0.0]
    asked = []
    world = _make(tmp_path, agent=None, deadline_at=100.0, clock=lambda: clock[0])

    def round_hysys_s(part, kind):
        asked.append((part, kind))
        return 120.0

    world.engine.round_hysys_s = round_hysys_s
    result = world.engine.run([_hot_part(world)])
    assert not result.solved
    assert asked == [("heater", "reset_and_run")]
    assert result.stop_reason == (
        "wall deadline (less the end reserve): 100 s left, less than the HYSYS deadlines"
        " of the fixed menu's reset_and_run (120 s)"
    )
    assert [r["action"] for r in _rounds(world)] == ["fixed"]  # no round began


def test_a_round_whose_try_and_hysys_deadlines_fit_starts(tmp_path):
    clock = [0.0]
    harness = Harness([[_answer("stop")]])
    world = _make(tmp_path, agent=harness, deadline_at=100.0, clock=lambda: clock[0])
    world.engine.try_s = 30.0
    world.engine.round_hysys_s = lambda part, kind: 70.0  # 30 + 70 = 100: it fits
    result = world.engine.run([_hot_part(world)])
    assert not result.solved and len(harness.made) == 1  # the builder said stop


def test_no_fixed_action_starts_whose_hysys_deadlines_cannot_end_before_the_reserve(
    tmp_path,
):
    """Rule (amendment 76, 76.4, item 2 (d)): a part's fixed action starts only when the
    time left before the deadline less the end reserve holds its HYSYS deadlines (kind
    ``fixed``); else the build stops before it, unsolved with the reason, and the action
    is not run."""
    clock = [0.0]
    asked, ran = [], []
    world = _make(tmp_path, agent=None, deadline_at=100.0, clock=lambda: clock[0])

    def round_hysys_s(part, kind):
        asked.append((part, kind))
        return 120.0

    world.engine.round_hysys_s = round_hysys_s
    hot = _hot_part(world)
    result = world.engine.run([fr.Part("heater", lambda: ran.append(1), hot.passed)])
    assert not result.solved and ran == [] and result.last_part == "heater"
    assert asked == [("heater", "fixed")]
    assert result.stop_reason == (
        "wall deadline (less the end reserve): 100 s left, less than the HYSYS deadlines"
        " of part heater's fixed action (120 s)"
    )


def test_a_fixed_action_that_fits_runs_and_none_starts_past_the_deadline(tmp_path):
    clock = [0.0]
    ran = []
    world = _make(tmp_path, agent=None, deadline_at=100.0, clock=lambda: clock[0])
    world.engine.round_hysys_s = lambda part, kind: 100.0 if kind == "fixed" else 0.0
    world.objects["Hot A"].Temperature.value = 80.0  # each part passes at once
    hot = _hot_part(world)

    def spends_the_time_left():
        ran.append("first")
        clock[0] = 100.0

    result = world.engine.run(
        [
            fr.Part("first", spends_the_time_left, hot.passed),  # 100 s left: it fits
            fr.Part("second", lambda: ran.append("second"), hot.passed),
        ]
    )
    assert ran == ["first"] and not result.solved
    assert result.last_part == "second"
    assert result.stop_reason == "wall deadline (less the end reserve)"


# -- task 11: the long order's parts on the engine (STRUCTURE.md 6.1; R-S1's lines 1 to 5) --


def _r_s1_error(*, fatal=False, case_changed=False, cls="stop", **more):
    """An error of R-S1's records in their own words (R-S1's request, line 4)."""
    return {
        "class": cls,
        "problems": ["a bed did not solve"],
        "fatal": fatal,
        "case_changed": case_changed,
        **more,
    }


def test_each_part_offers_its_own_steps_with_their_checks_forms_and_help(tmp_path):
    """In the long order a step of R-S1 is another call in each part: step ``recycle``
    in part ``recycle:<id>`` closes that Recycle, step ``reaction`` takes the part's
    mode (``step_calls.make_steps``), step ``column`` its half. So a part may have its
    own steps, checks, forms and help; a part without its own has the engine's."""
    harness = Harness([])
    world = _make(tmp_path, agent=harness)
    ran = []

    def close(params):
        ran.append(dict(params))
        return {"recycle": "R1", "state": "converged"}, True

    world.engine.part_steps = {
        "recycle:R1": fr.StepTable(
            steps={"recycle": close},
            checks={
                "recycle": lambda p: (
                    []
                    if p.get("max_iterations", 30) >= 10
                    else ["max_iterations below its range"]
                )
            },
            forms={"recycle": lambda p: ({**p, "formed": True}, [])},
            help={"recycle": {"max_iterations": "a whole number in its range"}},
        )
    }
    cap = [{"name": "max_iterations", "value": 40}]
    checked, problems = world.engine.check(
        _answer("call_step", step="recycle", params=cap), "recycle:R1", "builder-1"
    )
    assert problems == [] and checked["params"] == {
        "max_iterations": 40,
        "formed": True,
    }
    low = _answer(
        "call_step", step="recycle", params=[{"name": "max_iterations", "value": 5}]
    )
    assert world.engine.check(low, "recycle:R1", "builder-1")[1] == [
        "max_iterations below its range"
    ]
    pair = [{"name": "start_pair", "value": "reflux_ratio+distillate_rate"}]
    column = _answer("call_step", step="column", params=pair)
    checked, problems = world.engine.check(column, "recycle:R1", "builder-1")
    assert checked is None
    assert problems == ["step 'column' is not available here (['recycle'])"]
    assert world.engine.check(column, "heater", "builder-1")[1] == []
    world.engine.ask("recycle:R1", {"state": "unconverged"}, {"solved": False})
    prompt = harness.made[-1]["prompt"]
    assert prompt["steps"] == ["recycle"]
    assert prompt["step_params"] == {
        "recycle": {"max_iterations": "a whole number in its range"}
    }
    world.engine.ask("heater", {}, {"solved": False})
    assert harness.made[-1]["prompt"]["steps"] == ["column"]
    record = world.engine.call_step(
        "recycle", {"max_iterations": 40}, "recycle:R1", by="builder", call_id="b-1"
    )
    assert ran == [{"max_iterations": 40}] and record["ok"] is True
    assert (world.out / "steps" / "1_recycle.json").is_file()


def test_a_recycle_parts_checkpoint_file_uses_the_recycles_name(tmp_path):
    """6.1: a passed part saves ``checkpoints/<part>.hsc``; for a part
    ``recycle:<name>`` the file name uses the Recycle's name (a Windows file name holds
    no colon). The checkpoint keeps the part's name: rounds.jsonl and a reset name it."""
    assert fr.checkpoint_stem("column_start") == "column_start"
    assert fr.checkpoint_stem("recycle:RCY-1") == "recycle_RCY-1"
    odd = 'recycle:a<b>c"d/e\\f|g?h*i'
    assert fr.checkpoint_stem(odd) == "recycle_a_b_c_d_e_f_g_h_i"
    harness = Harness([[_answer("reset", checkpoint="recycle:R1")], [_answer("stop")]])
    world = _make(tmp_path, agent=harness)
    parts = [
        fr.Part("recycle:R1", None, lambda last: (True, {})),
        fr.Part("heater", None, lambda last: (False, {})),
    ]
    result = world.engine.run(parts)
    assert not result.solved
    path = world.out / "checkpoints" / "recycle_R1.hsc"
    assert path.is_file() and result.checkpoints["recycle:R1"] == str(path)
    passed = [r for r in _rounds(world) if r["action"] == "passed"]
    assert [r["checkpoint"] for r in passed] == ["recycle:R1"]
    assert [r for e, r in world.events if e == "reset"] == [
        {"checkpoint": "recycle:R1"}
    ]
    assert "recycle:R1" in harness.made[0]["prompt"]["checkpoints"]
    # two names that a file name cannot tell apart get two files
    first = world.engine.checkpoint("recycle:R?1")
    second = world.engine.checkpoint("recycle:R*1")
    assert (first.name, second.name) == ("recycle_R_1.hsc", "recycle_R_1_2.hsc")
    assert world.engine.checkpoint("recycle:R?1") == first  # saved again in place
    # and, saved last, it is the one checkpoint that a reset goes to (82.4, (p3))
    assert world.engine.reset_target() == "recycle:R?1"


def test_a_step_run_outside_call_step_gets_its_record_in_the_same_numbering(tmp_path):
    """Round 0's seed runs inside the door's write, under round 0's own hold (6.1, part
    1), not through ``call_step``; its record ``steps/<n>_recycle.json`` (4.6) is
    numbered with the other steps' records and keeps R-S1's record whole."""
    world = _make(tmp_path, agent=None)
    seed = {
        "step": "recycle",
        "mode": "seed",
        "params": {"estimates": {"R1": "cold_seed"}},
        "result": {"held": True, "held_by_caller": True, "recycles": {"R1": "seeded"}},
        "ok": True,
        "seconds": 0.2,
        "error": None,
    }
    record = world.engine.note_step(
        "recycle",
        {"estimates": {"R1": "cold_seed"}},
        (seed, True, None),
        by="rule",
        call_id=None,
        write_seq=[3, 9],
        seconds=0.25,
    )
    assert record == {
        "step": "recycle",
        "n": 1,
        "round": 0,
        "params": {"estimates": {"R1": "cold_seed"}},
        "by": "rule",
        "call_id": None,
        "write_seq": [3, 9],
        "result": seed,
        "ok": True,
        "seconds": 0.25,
        "error": None,
    }
    saved = json.loads(
        (world.out / "steps" / "1_recycle.json").read_text(encoding="utf-8")
    )
    assert saved == record
    world.engine.call_step(
        "column",
        {"start_pair": "reflux_ratio+distillate_rate"},
        "heater",
        by="rule",
        call_id=None,
    )
    assert (world.out / "steps" / "2_column.json").is_file()


@pytest.mark.parametrize(
    "cls, raised",
    [
        ("SessionError", SessionError),
        ("SessionTimeout", SessionTimeout),
        ("com_error", SessionError),
    ],
)
def test_a_steps_own_fatal_error_is_recorded_whole_then_ends_the_stage(
    tmp_path, cls, raised
):
    """R-S1's request, lines 4 and 5: ``fatal`` means the case cannot be used (HYSYS
    gone, a session error, a failed undo): the record is written whole, then the stage
    ends; a deadline ends the build unsolved with its reason (6.4)."""
    world = _make(tmp_path, agent=None)
    error = _r_s1_error(fatal=True, case_changed=True, cls=cls, text="the undo failed")
    own = {"step": "recycle", "result": None, "ok": False, "error": error}
    world.engine.steps = {"recycle": lambda params: (own, False, error)}
    with pytest.raises(SessionError, match="the undo failed") as caught:
        world.engine.call_step("recycle", {}, "recycle:R1", by="rule", call_id=None)
    assert type(caught.value) is raised
    saved = json.loads(
        (world.out / "steps" / "1_recycle.json").read_text(encoding="utf-8")
    )
    assert saved["result"] == own and saved["error"] == error
    assert world.engine.changed is None  # the stage ends: no reset is owed
    if raised is SessionTimeout:
        again = _make(tmp_path / "run", agent=None)
        again.engine.steps = {"recycle": lambda params: (own, False, error)}
        result = again.engine.run(
            [
                fr.Part(
                    "recycle:R1",
                    lambda: again.engine.call_step(
                        "recycle", {}, "recycle:R1", by="rule", call_id=None
                    ),
                    lambda last: (False, {}),
                )
            ]
        )
        assert not result.solved
        assert result.stop_reason == "a deadline: SessionTimeout: the undo failed"


def _changing_step(world, calls):
    """A step of R-S1 whose first call fails with ``case_changed`` and whose second
    passes; each call notes which events the session saw before it."""

    def step(params):
        calls.append(list(world.session.events))
        if len(calls) == 1:
            error = _r_s1_error(case_changed=True)
            return (
                {"step": "reaction", "result": None, "ok": False, "error": error},
                False,
                error,
            )
        return {"step": "reaction", "result": {"met": True}, "ok": True}, True

    return step


def _reaction_part(world):
    return fr.Part(
        "reaction",
        lambda: world.engine.call_step(
            "reaction", {}, "reaction", by="rule", call_id=None
        ),
        lambda last: (bool(isinstance(last, dict) and last.get("ok")), {}),
        raise_cap=lambda: world.engine.call_step(
            "reaction", {}, "reaction", by="fallback", call_id=None
        ),
    )


def test_a_step_that_changed_the_case_is_reset_to_the_parts_checkpoint_first(
    tmp_path,
):
    """R-S1's request, lines 4 and 5: ``case_changed`` means the step wrote to the case:
    code goes back to the part's checkpoint before another try, here before the
    builder's next call, which sees the step's error and that the case was reset."""
    calls = []
    again = _answer(
        "call_step", step="reaction", params=[{"name": "trial_budget", "value": 20}]
    )
    harness = Harness([[again]])
    world = _make(tmp_path, agent=harness)
    world.engine.part_steps = {
        "reaction": fr.StepTable({"reaction": _changing_step(world, calls)})
    }
    result = world.engine.run([_reaction_part(world)])
    assert result.solved and len(calls) == 2
    assert ("open", "work.hsc") not in calls[0] and ("open", "work.hsc") in calls[1]
    resets = [r for e, r in world.events if e == "reset"]
    assert resets == [
        {"checkpoint": "d0", "why": "case_changed: steps/1_reaction.json"}
    ]
    seen = harness.made[0]["prompt"]["last_result"]
    assert seen["step"] == "reaction" and seen["ok"] is False
    assert seen["error"] == _r_s1_error(case_changed=True)
    assert seen["reset_to"] == "d0"
    assert world.engine.changed is None


def test_the_fixed_menu_resets_a_changed_case_once(tmp_path):
    """With the fixed menu, ``reset_and_run`` makes the one reset; a raise of the cap
    gets the reset for ``case_changed`` first."""
    calls = []
    world = _make(tmp_path, agent=None)
    world.engine.part_steps = {
        "reaction": fr.StepTable({"reaction": _changing_step(world, calls)})
    }
    assert world.engine.run([_reaction_part(world)]).solved
    assert [r for e, r in world.events if e == "reset"] == [{"checkpoint": "d0"}]
    calls.clear()
    capped = _make(tmp_path / "cap", agent=None)
    capped.engine.fixed_order = ("raise_cap_once", "stop")
    capped.engine.part_steps = {
        "reaction": fr.StepTable({"reaction": _changing_step(capped, calls)})
    }
    assert capped.engine.run([_reaction_part(capped)]).solved
    assert [r for e, r in capped.events if e == "reset"] == [
        {"checkpoint": "d0", "why": "case_changed: steps/1_reaction.json"}
    ]


def test_the_builder_sees_the_words_of_the_last_result():
    """R-S1's request, line 5, and the builder's inputs of STRUCTURE.md section 5 ("the
    result of the last action, the failed writes"): a step's error with its class,
    problems and flags; each bed's volume, outlet temperature, conversion and met; a
    Recycle's state, iterations and cap; a write's failed and refused values. R-S1's
    record is read whole under ``result`` (no merge; H4, question 2)."""
    assert fr.last_result(None) is None
    bed = {
        "name": "BED-1",
        "inlet": "s1",
        "outlet": "s2",
        "solved": True,
        "met": False,
        "volume_m3": 2.5,
        "diameter_m": 0.05,
        "tubes": 100,
        "void_fraction": 0.4,
        "outlet_temperature_C": 310.0,
        "conversion": 0.42,
        "first_volume_m3": 1.0,
        "trials": [{"volume_m3": 1.0}],
        "hysys_read_at_start": {},
    }
    own = _rs1_reaction([bed], met=False)
    record = {
        "step": "reaction",
        "n": 2,
        "round": 1,
        "params": {},
        "by": "rule",
        "call_id": None,
        "write_seq": [1, 9],
        "result": own,
        "ok": False,
        "seconds": 3.0,
        "error": None,
    }
    assert fr.last_result(record) == {
        "step": "reaction",
        "n": 2,
        "ok": False,
        "error": None,
        "result": {
            "met": False,
            "beds": [
                {
                    "name": "BED-1",
                    "solved": True,
                    "met": False,
                    "volume_m3": 2.5,
                    "outlet_temperature_C": 310.0,
                    "conversion": 0.42,
                }
            ],
        },
    }
    close = _rs1_close(state="max_iterations")
    close["result"].update(
        hysys_name="RCY-2", code=3, iterations=30, max_iterations=30, start={}
    )
    close["error"] = _r_s1_error(case_changed=True, undo={"written": []}, released=True)
    seen = fr.last_result({**record, "step": "recycle", "result": close})
    assert seen["result"] == {
        "recycle": "RCY-2",
        "state": "max_iterations",
        "iterations": 30,
        "max_iterations": 30,
        "others": {"RCY-1": "converged"},
        "columns_converged": {"COL-1": True},
    }
    assert seen["error"] == _r_s1_error(case_changed=True)
    column = {"converged": False, "degrees_of_freedom": 0, "active_pair": None}
    shown = fr.last_result({**record, "step": "column", "result": column})
    assert shown["result"] == column
    write = _door_result([("H-1:outlet_temperature", False, None)], refused=["H-1:dp"])
    write.lines[0].update(
        object_name="Hot A", member="Temperature", value=80.0, error={"class": "X"}
    )
    assert fr.last_result(write) == {
        "writes": 1,
        "failed": [
            {
                "seq": 1,
                "object_name": "Hot A",
                "member": "Temperature",
                "value": 80.0,
                "ok": False,
                "error": {"class": "X"},
                "read_back_ok": None,
            }
        ],
        "refused": [{"slot": "H-1:dp", "problems": ["a made-up problem"]}],
    }


def test_the_column_start_pass_test_reads_the_start_pair():
    """Part ``column_start`` (6.1, part 3): converged on the start pair, 0 degrees of
    freedom, products known; the final pair active is part 7's, not part 3's."""
    start = ["reflux_ratio", "distillate_rate"]
    good = {
        "converged": True,
        "degrees_of_freedom": 0,
        "products_known": {"D": True, "B": True},
        "active_pair": ["distillate_rate", "reflux_ratio"],
        "final_pair_active": False,
    }
    ok, detail = fr.pass_column_start(good, start)
    assert ok and detail["active_pair"] == ["distillate_rate", "reflux_ratio"]
    assert detail["start_pair"] == start
    assert fr.pass_column_start({"step": "column", "result": good}, start)[0]
    for change in (
        {"converged": False},
        {"degrees_of_freedom": 1},
        {"products_known": {"D": True, "B": False}},
        {"active_pair": ["purity", "reflux_ratio"], "final_pair_active": True},
        {"active_pair": None},
    ):
        assert not fr.pass_column_start({**good, **change}, start)[0], change
    assert not fr.pass_column_start(None, start)[0]


def test_a_free_round_names_each_tees_products_in_the_order_of_its_split(tmp_path):
    """The second try of the whole case (4 Dec): the free-round prompt names each tee's
    products in the order of its split's fractions (``splits_values_order``), as round 0's
    prompt does; with no tee among the slots it holds no such key, and the builder's
    instructions name the key. The made-up products are out of sorted order."""
    harness = Harness([])
    world = _make(tmp_path, agent=harness)
    tee = UnitObjects("TEE-QZ1", "teeop", "TEE-QZ1", ("Mid QZ",), ("Fwd QZ", "Back QZ"))
    by_id = {
        i.id: i
        for i in instances_for(
            [*UNITS, tee], {"Cold A": "F-1"}, partial_condenser=False, spec_names={}
        )
    }
    world.engine.slots = fr.Slots(by_id)
    world.engine.ask("heater", {"outlet_temperature_set": False}, {"solved": False})
    assert harness.made[-1]["prompt"]["splits_values_order"] == {
        "TEE-QZ1:splits": ["Fwd QZ", "Back QZ"]
    }
    no_tee = {k: v for k, v in by_id.items() if k != "TEE-QZ1:splits"}
    world.engine.slots = fr.Slots(no_tee)
    world.engine.ask("heater", {"outlet_temperature_set": False}, {"solved": False})
    assert "splits_values_order" not in harness.made[-1]["prompt"]
    assert "`splits_values_order`" in fr.INSTRUCTIONS.read_text(encoding="utf-8")


def test_a_free_round_composition_follows_the_case_order_and_its_answer(tmp_path):
    """The first try of the whole case (3 Dec): a composition's values carry no names.
    A free round's write takes round 0's check: a composition of the model's own for a
    slot that an answer fills equals that answer in the case's component order, a cited
    one equals its answer, each refusal names the order, and the prompt names it
    (``composition_values_order``)."""
    harness = Harness([])
    world = _make(tmp_path, agent=harness)
    answer = {
        "id": "a4",
        "quantity": "composition",
        "location": {"kind": "stream", "label": "F-1", "role": "feed"},
        "value": {"Comp-A": 0.25, "Comp-B": 0.75},
        "unit": "fraction",
        "basis": "mole",
        "source": "answer",
    }
    by_id = {
        i.id: i
        for i in instances_for(
            UNITS, {"Cold A": "F-1"}, partial_condenser=False, spec_names={}
        )
    }
    other = {**answer, "id": "a9", "value": {"Comp-A": 0.75, "Comp-B": 0.25}}
    world.engine.slots = fr.Slots(
        by_id,
        cited={"answer": {"a4": answer, "a9": other}},
        composition_order=("Comp-A", "Comp-B"),
        answers_by_slot={"F-1:composition": answer},
    )

    def check(**fields):
        entry = {
            "slot_id": "F-1:composition",
            "value": None,
            "values": [0.25, 0.75],
            "unit": "",
            "source": "llm",
            "ref": "",
            "reason": "the feed's fractions",
        }
        entry.update(fields)
        return world.engine.check(
            _answer("write", proposals=[entry]), "heater", "builder-1"
        )

    note = "; a composition's values follow the case's component order ['Comp-A', 'Comp-B']"
    assert check()[1] == []
    assert check(values=[0.75, 0.25])[1] == [
        "F-1:composition: answer 'a4' gives this slot's composition: cite it (source"
        " 'answer') or give the same values" + note
    ]
    assert check(source="answer", ref="a4")[1] == []
    assert check(source="answer", ref="a4", values=[0.75, 0.25])[1] == [
        "F-1:composition: the value does not equal answer 'a4' in ''" + note
    ]
    # reviews of 7a63185 and daf0f909: every source is compared, a citation of another
    # feed's answer among them, and a copy within the tolerance is the answer
    conflict = (
        "F-1:composition: answer 'a4' gives this slot's composition: cite it (source"
        " 'answer') or give the same values" + note
    )
    assert check(source="rule", ref="x", values=[0.75, 0.25])[1] == [conflict]
    assert check(source="answer", ref="a9", values=[0.75, 0.25])[1] == [conflict]
    assert check(source="answer", ref="a4", values=[0.2500004, 0.7499996])[1] == []
    world.engine.ask("heater", {"outlet_temperature_set": False}, {"solved": False})
    assert harness.made[-1]["prompt"]["composition_values_order"] == [
        "Comp-A",
        "Comp-B",
    ]
    world.engine.slots = fr.Slots(by_id)
    world.engine.ask("heater", {"outlet_temperature_set": False}, {"solved": False})
    assert "composition_values_order" not in harness.made[-1]["prompt"]


# -- the deadlines while a Recycle iterates (amendment 87, 87.3) ---------------------------


def test_each_write_and_step_call_enters_the_stages_loop_deadline(
    tmp_path, monkeypatch
):
    """Amendment 87, 87.3: the engine enters the stage's ``loop_deadline`` around the
    builder's write, a ``set_cap`` (with its object and new cap), a call of a step and
    the fixed menu's raise of the columns' caps, with what is done and the part, and
    leaves it after; never around R-S1's close (step ``recycle``), which raises the
    door's deadline for its own cap; and nothing where the stage gives none."""
    world = _make(tmp_path)
    engine, entered, written = world.engine, [], []

    @contextmanager
    def loop_deadline(what, part, cap=None):
        entered.append((what, part, cap))
        yield
        entered.append(("left", what))

    def write(items, **labels):
        written.append(labels.get("by"))
        return SimpleNamespace(lines=[], failed=[], refused=[], passed=True)

    monkeypatch.setattr(engine.door, "write", write)
    engine.apply(_answer("write", items=[]), "heater", None)  # the loop_deadline: none
    assert entered == [] and written == ["builder"]
    engine.loop_deadline = loop_deadline
    engine.apply(_answer("write", items=[]), "heater", "builder-1")
    engine.apply(
        _answer("set_cap", object="C-1 Column", value=2000), "heater", "builder-2"
    )
    engine.call_step("column", {"start_pair": "a"}, "heater", by="rule", call_id=None)
    engine.call_step(
        "recycle", {}, "heater", by="rule", call_id=None, fn=lambda p: ({}, True)
    )
    engine.fixed(fr.Part("heater", None, lambda last: (False, {})), 1)
    assert entered == [
        ("write", "heater", None),
        ("left", "write"),
        ("set_cap", "heater", ("C-1 Column", 2000)),
        ("left", "set_cap"),
        ("column", "heater", None),
        ("left", "column"),
        ("write", "heater", None),  # the fixed menu's raise of the column's cap
        ("left", "write"),
    ]
    assert written == ["builder", "builder", "builder", "fallback"]
