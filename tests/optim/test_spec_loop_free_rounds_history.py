"""Stand-in tests of the builder's record of a part's earlier actions in the free rounds
(stream B-S1; request 8, answered by amendment 62, 62.11, items 2 and 3).

Each free round's prompt holds ``history``, the part's earlier actions since the part
began, across resets, at most the last :data:`free_rounds.HISTORY_SHOWN`, and
``last_step_result``, the result of the part's last step call that ran, kept across the
builder's reset until the next step call that runs (R-S1's proposal 1), shown while the
last action is another one. Each reactor bed of a step's result shows why its sizing
search ended (``search_end``; R-S1's proposal 2). Every number is made up. No HYSYS and
no model call.
"""

from __future__ import annotations

import json
import re
from types import SimpleNamespace

from sketch2sim.optim.spec_loop import free_rounds as fr

from .fake_hysys import no_real_hysys  # noqa: F401 - the autouse guard
from .test_spec_loop_free_rounds import (
    Harness,
    _answer,
    _hot_part,
    _make,
    _r_s1_error,
    _rounds,
)


def _bed(volume, conversion, met, end):
    return {
        "name": "BED-1",
        "solved": True,
        "met": met,
        "volume_m3": volume,
        "outlet_temperature_C": 300.0,
        "conversion": conversion,
        "diameter_m": 0.05,
        "tubes": 100,
        "trials": [{"volume_m3": volume}],
        "search_end": end,
    }


def _short_then_refused_then_met(calls):
    """A reaction step in R-S1's words: its first call builds the beds short of their
    target, a call with new volumes before a reset is refused (the case holds the
    build), and a call after the reset meets the target."""

    def step(params):
        calls.append(dict(params))
        if len(calls) == 1:
            result = {
                "beds": [_bed(1.0, 0.3, False, "trial_budget_used")],
                "met": False,
            }
            return {
                "step": "reaction",
                "result": result,
                "ok": False,
                "error": None,
            }, False
        if len(calls) == 2:
            error = _r_s1_error(cls="refused", code="after_build")
            return (
                {"step": "reaction", "result": None, "ok": False, "error": error},
                False,
                error,
            )
        result = {"beds": [_bed(3.0, 0.9, True, "in_band")], "met": True}
        return {"step": "reaction", "result": result, "ok": True, "error": None}, True

    return step


def _reaction_part(world):
    return fr.Part(
        "reaction",
        lambda: world.engine.call_step(
            "reaction", {}, "reaction", by="rule", call_id=None
        ),
        lambda last: (bool(isinstance(last, dict) and last.get("ok")), {}),
    )


def _bigger():
    return _answer(
        "call_step",
        step="reaction",
        params=[{"name": "beds.BED-1.volume_m3", "value": 3.0}],
    )


def test_the_last_step_result_and_the_history_stay_in_view_across_a_reset(tmp_path):
    """The first try's cycle (R-S1's count of part ``reaction``): a build that ends
    short, a call with larger volumes that is refused, a reset, and then a call. After
    the reset ``last_result`` is empty, but ``last_step_result`` still shows the short
    build's beds, and ``history`` shows the three earlier actions with the refused
    call's parameters and its error's class."""
    calls = []
    harness = Harness([[_bigger()], [_answer("reset", checkpoint="d0")], [_bigger()]])
    world = _make(tmp_path, agent=harness)
    world.engine.part_steps = {
        "reaction": fr.StepTable({"reaction": _short_then_refused_then_met(calls)})
    }
    result = world.engine.run([_reaction_part(world)])
    assert result.solved and len(calls) == 3 and len(harness.made) == 3
    first, second, third = (made["prompt"] for made in harness.made)

    # round 1: the code's build is the last action; nothing is kept beside it
    assert first["last_result"]["step"] == "reaction"
    assert (
        first["last_result"]["result"]["beds"][0]["search_end"] == "trial_budget_used"
    )
    assert first["last_step_result"] is None
    assert first["history"] == [
        {
            "round": 0,
            "action": "start",
            "by": "rule",
            "step": "reaction",
            "params": {},
            "step_ok": False,
            "error_class": None,
            "passed": False,
        }
    ]

    # round 2: the refused call is the last action; the short build stays in view
    assert second["last_result"]["error"]["class"] == "refused"
    assert second["last_step_result"] == first["last_result"]
    assert second["history"][-1] == {
        "round": 1,
        "action": "call_step",
        "by": "builder",
        "step": "reaction",
        "params": {"beds.BED-1.volume_m3": 3.0},
        "step_ok": False,
        "error_class": "refused",
        "passed": False,
    }

    # round 3, after the builder's reset: no last result, the short build still in view
    assert third["last_result"] is None
    assert third["last_step_result"] == first["last_result"]
    assert [h["action"] for h in third["history"]] == ["start", "call_step", "reset"]
    assert third["history"][-1] == {
        "round": 2,
        "action": "reset",
        "by": "builder",
        "checkpoint": "d0",
        "passed": False,
    }


def test_a_step_call_that_runs_replaces_the_kept_result(tmp_path):
    """The kept result is the last step call that ran: a later call that runs takes its
    place, and while that call is the last action nothing is kept beside it."""
    calls = []

    def step(params):
        calls.append(dict(params))
        n = len(calls)
        result = {
            "beds": [_bed(float(n), 0.1 * n, False, "two_steps_no_closer")],
            "met": False,
        }
        return {"step": "reaction", "result": result, "ok": False, "error": None}, False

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
    harness = Harness([[_bigger()], [write], [_answer("stop")]])
    world = _make(tmp_path, agent=harness)
    world.engine.part_steps = {"reaction": fr.StepTable({"reaction": step})}
    result = world.engine.run([_reaction_part(world)])
    assert not result.solved and len(calls) == 2
    second, third = harness.made[1]["prompt"], harness.made[2]["prompt"]
    # the builder's own call is the last action
    assert second["last_step_result"] is None
    assert second["last_result"]["result"]["beds"][0]["volume_m3"] == 2.0
    # after the write, the builder's call (not the code's first build) stays in view
    assert third["last_step_result"] == second["last_result"]
    assert third["history"][-1]["action"] == "write"
    assert third["history"][-1]["slots"] == ["H-1:outlet_temperature"]
    assert third["history"][-1]["failed"] == 0 and third["history"][-1]["refused"] == []


def test_the_history_shows_at_most_the_latest_actions(tmp_path):
    """The same action again and again (here a reset to the same checkpoint) stands in
    the history once for each round, the oldest dropped beyond :data:`HISTORY_SHOWN`
    but the part's start, which stays first (amendment 82, 82.4, item 8). The part's
    first round already shows the part's start."""
    n = fr.HISTORY_SHOWN + 3
    again = _answer("reset", checkpoint="d0")
    harness = Harness([[again]] * n + [[_answer("stop")]])
    world = _make(tmp_path, agent=harness)
    part = fr.Part("same", None, lambda result: (False, {}))
    result = world.engine.run([part])
    assert not result.solved and len(harness.made) == n + 1
    shown = harness.made[-1]["prompt"]["history"]
    assert len(shown) == fr.HISTORY_SHOWN
    assert shown[0] == {"round": 0, "action": "start", "by": "code", "passed": False}
    assert [h["round"] for h in shown[1:]] == list(
        range(n - fr.HISTORY_SHOWN + 2, n + 1)
    )
    assert shown[-1] == {
        "round": n,
        "action": "reset",
        "by": "builder",
        "checkpoint": "d0",
        "passed": False,
    }
    first = harness.made[0]["prompt"]
    assert first["history"] == [
        {"round": 0, "action": "start", "by": "code", "passed": False}
    ]
    assert first["last_step_result"] is None


def test_the_fixed_actions_parameters_stay_in_the_history(tmp_path):
    """Amendment 82, 82.4, item 8: the part's own action by rule, a step call, stays the
    history's first entry with its parameters, however many rounds follow."""
    n = fr.HISTORY_SHOWN + 2
    again = _answer("reset", checkpoint="d0")
    harness = Harness([[again]] * n + [[_answer("stop")]])
    world = _make(tmp_path, agent=harness)
    world.engine.part_steps = {
        "reaction": fr.StepTable(
            {"reaction": lambda params: ({"made_up": 1}, False, None)}
        )
    }
    part = fr.Part(
        "reaction",
        lambda: world.engine.call_step(
            "reaction", {"trial_budget": 3}, "reaction", by="rule", call_id=None
        ),
        lambda last: (False, {}),
    )
    result = world.engine.run([part])
    assert not result.solved and len(harness.made) == n + 1
    shown = harness.made[-1]["prompt"]["history"]
    assert len(shown) == fr.HISTORY_SHOWN
    start = shown[0]
    assert (start["round"], start["action"], start["by"]) == (0, "start", "rule")
    assert start["step"] == "reaction" and start["params"] == {"trial_budget": 3}
    assert [h["action"] for h in shown[1:]] == ["reset"] * (fr.HISTORY_SHOWN - 1)


def test_a_step_call_that_reports_nothing_leaves_the_kept_result(tmp_path):
    """A step that raised gives an empty result (``call_step`` records ``{}``), as a
    column call that ran nothing does: the kept result stays the last one that reported
    something (the review of 0df27570, its should-fix 1)."""
    calls = []

    def step(params):
        calls.append(dict(params))
        if len(calls) == 1:
            result = {
                "beds": [_bed(1.0, 0.3, False, "trial_budget_used")],
                "met": False,
            }
            return {
                "step": "reaction",
                "result": result,
                "ok": False,
                "error": None,
            }, False
        raise RuntimeError("made up: the step failed before it ran")

    harness = Harness([[_bigger()], [_answer("stop")]])
    world = _make(tmp_path, agent=harness)
    world.engine.part_steps = {"reaction": fr.StepTable({"reaction": step})}
    result = world.engine.run([_reaction_part(world)])
    assert not result.solved and len(calls) == 2
    first, second = harness.made[0]["prompt"], harness.made[1]["prompt"]
    assert second["last_result"]["result"] == {}
    assert second["last_result"]["error"]["class"] == "RuntimeError"
    assert second["last_step_result"] == first["last_result"]
    assert second["history"][-1]["error_class"] == "RuntimeError"


def test_a_refused_step_call_leaves_the_kept_result(tmp_path):
    """A step call that its step refused by name ran nothing (made up: a refusal whose
    record holds the state the step read, as the column step's refusal of the final
    half on a column that has not converged does): the kept result stays the last call
    that ran (the review of (r1) to (r5), note 10)."""
    calls = []

    def step(params):
        calls.append(dict(params))
        if len(calls) == 1:
            result = {
                "beds": [_bed(1.0, 0.3, False, "trial_budget_used")],
                "met": False,
            }
            return {
                "step": "reaction",
                "result": result,
                "ok": False,
                "error": None,
            }, False
        refusal = {
            "class": "refused",
            "code": "made_up_refusal",
            "case_changed": False,
            "problems": ["made up: refused before any write"],
        }
        return {
            "step": "reaction",
            "result": {"converged": False},
            "ok": False,
            "error": refusal,
        }, False

    harness = Harness([[_bigger()], [_answer("stop")]])
    world = _make(tmp_path, agent=harness)
    world.engine.part_steps = {"reaction": fr.StepTable({"reaction": step})}
    result = world.engine.run([_reaction_part(world)])
    assert not result.solved and len(calls) == 2
    first, second = harness.made[0]["prompt"], harness.made[1]["prompt"]
    assert second["last_result"]["error"]["class"] == "refused"
    assert second["last_step_result"] == first["last_result"]
    assert second["history"][-1]["error_class"] == "refused"


def test_a_recycles_cap_stands_in_the_history_with_its_object_and_value(tmp_path):
    """A cap on a Recycle, the one cap left on the menu (request 9), is recorded with
    its object and value, the door's failed lines and the refused slots."""
    world = _make(tmp_path, agent=Harness([]))
    engine = world.engine
    engine.round_ = 4
    engine.last = SimpleNamespace(
        lines=[{"seq": 9, "ok": True, "read_back_ok": True}], refused=[]
    )
    engine.remember("set_cap", fr.BUILDER, False, {"object": "RCY-1", "value": 150})
    assert engine.history == [
        {
            "round": 4,
            "action": "set_cap",
            "by": "builder",
            "object": "RCY-1",
            "value": 150,
            "failed": 0,
            "refused": [],
            "passed": False,
        }
    ]
    assert engine.kept is None


def test_each_part_starts_its_own_history(tmp_path):
    """The record is the part's own: a later part's first prompt holds none of an
    earlier part's actions, and no step result kept from it."""
    calls = []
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
    harness = Harness(
        [[_bigger()], [_answer("reset", checkpoint="d0")], [_bigger()], [write]]
    )
    world = _make(tmp_path, agent=harness)
    world.engine.part_steps = {
        "reaction": fr.StepTable({"reaction": _short_then_refused_then_met(calls)})
    }
    result = world.engine.run([_reaction_part(world), _hot_part(world)])
    assert result.solved and len(harness.made) == 4
    heater = harness.made[3]["prompt"]
    assert heater["part"] == "heater"
    assert heater["history"] == [
        {"round": 3, "action": "start", "by": "code", "passed": False}
    ]
    assert heater["last_step_result"] is None
    assert [r["action"] for r in _rounds(world)][-2:] == ["write", "passed"]


def test_a_reset_for_a_changed_case_stands_in_the_history(tmp_path):
    """R-S1's ``case_changed``: code resets the case before the builder's next call. The
    history names that reset as code's, after the step call that changed the case."""
    calls = []

    def step(params):
        calls.append(dict(params))
        if len(calls) == 1:
            error = _r_s1_error(case_changed=True)
            return (
                {"step": "reaction", "result": None, "ok": False, "error": error},
                False,
                error,
            )
        return {"step": "reaction", "result": {"met": True}, "ok": True}, True

    harness = Harness([[_bigger()]])
    world = _make(tmp_path, agent=harness)
    world.engine.part_steps = {"reaction": fr.StepTable({"reaction": step})}
    assert world.engine.run([_reaction_part(world)]).solved
    prompt = harness.made[0]["prompt"]
    assert [(h["action"], h["by"]) for h in prompt["history"]] == [
        ("start", "rule"),
        ("reset", "code"),
    ]
    assert prompt["history"][-1]["checkpoint"] == "d0"
    assert prompt["history"][0]["error_class"] == "stop"
    assert prompt["last_result"]["reset_to"] == "d0"
    # the step that changed the case ran nothing
    assert prompt["last_step_result"] is None


def test_the_builder_sees_why_each_beds_search_ended():
    """R-S1's proposal 2 (62.11, item 3): ``search_end`` is one of the keys of each bed
    that the builder sees; a bed without it shows the other keys as before."""
    assert "search_end" in fr.BED_VIEW
    record = {
        "step": "reaction",
        "n": 1,
        "result": {
            "step": "reaction",
            "result": {"beds": [_bed(1.0, 0.3, False, "unknown_twice")], "met": False},
            "ok": False,
            "error": None,
        },
        "ok": False,
        "error": None,
    }
    bed = fr.last_result(record)["result"]["beds"][0]
    assert bed["search_end"] == "unknown_twice"
    assert "trials" not in bed and "diameter_m" not in bed


def test_the_builder_sees_why_a_bed_is_short_of_its_band_and_its_budget():
    """Amendment 85, 85.3, (r4) (the order of amendment 79, (j)): ``short_of_band`` and
    ``trial_budget`` are keys of each bed that the builder sees, where the bed has
    them; a bed without them shows the other keys as before."""
    assert {"short_of_band", "trial_budget"} <= set(fr.BED_VIEW)

    def seen(bed):
        record = {
            "step": "reaction",
            "n": 1,
            "result": {
                "step": "reaction",
                "result": {"beds": [bed], "met": True},
                "ok": True,
                "error": None,
            },
            "ok": True,
            "error": None,
        }
        return fr.last_result(record)["result"]["beds"][0]

    short = {"short_of_band": "a made-up reason", "trial_budget": 3}
    bed = seen({**_bed(1.0, 0.3, True, "trial_budget_used"), **short})
    assert (bed["short_of_band"], bed["trial_budget"]) == ("a made-up reason", 3)
    plain = seen(_bed(1.0, 0.3, True, "in_band"))
    assert "short_of_band" not in plain and "trial_budget" not in plain


def test_the_builders_instructions_name_the_record_and_the_kept_result():
    """One sentence of ``builder.md`` names both keys; it carries no number and no word
    of a case (62.11, item 2)."""
    text = fr.INSTRUCTIONS.read_text(encoding="utf-8")
    for key in ("history", "last_step_result"):
        assert f"`{key}`" in text
    assert "why its sizing search ended" in text
    assert not re.search(r"\d", re.sub(r"[Rr]ound 0|`d0`", "", text))


def test_the_prompt_stays_json_with_the_record(tmp_path):
    """The record holds only what JSON can carry: the prompt is the JSON text the
    harness reads back."""
    calls = []
    harness = Harness([[_bigger()], [_answer("reset", checkpoint="d0")], [_bigger()]])
    world = _make(tmp_path, agent=harness)
    world.engine.part_steps = {
        "reaction": fr.StepTable({"reaction": _short_then_refused_then_met(calls)})
    }
    assert world.engine.run([_reaction_part(world)]).solved
    for made in harness.made:
        assert json.loads(json.dumps(made["prompt"])) == made["prompt"]


def test_a_steps_error_shows_case_changed_false_when_the_step_does_not_say_it():
    """B-S1's answer to amendment 73, 73.4, item 9: a refused call that left the case as
    it was shows ``case_changed`` false, so the builder sees that no reset is owed; a
    step that says it changed the case shows it true."""
    refused = {
        "step": "reaction",
        "n": 2,
        "ok": False,
        "error": {"class": "refused", "problems": ["a made-up problem"], "extra": 1},
        "result": None,
    }
    assert fr.last_result(refused)["error"] == {
        "class": "refused",
        "problems": ["a made-up problem"],
        "case_changed": False,
    }
    changed = dict(refused, error={"class": "step_failed", "case_changed": True})
    assert fr.last_result(changed)["error"] == {
        "class": "step_failed",
        "case_changed": True,
    }
    assert fr.last_result(dict(refused, error="a text"))["error"] == "a text"


def test_a_step_that_wrote_without_saying_case_changed_shows_no_value_of_it():
    """The review's point 1: a step whose error does not say ``case_changed`` but
    whose record holds writes of the door (a column step's stop after its
    preparation's writes) changed the case, and code made no reset for it: the view
    shows neither false (the case as it was) nor true (code has reset it). A value
    the step gives is shown as it is, writes or not."""
    refused = {
        "step": "column",
        "n": 4,
        "ok": False,
        "error": {"class": "stop", "code": "a_made_up_stop"},
        "result": {},
        "write_seq": [3, 9],
    }
    shown = fr.last_result(refused)["error"]
    assert shown == {"class": "stop", "code": "a_made_up_stop"}
    assert fr.last_result(dict(refused, write_seq=None))["error"] == {
        "class": "stop",
        "code": "a_made_up_stop",
        "case_changed": False,
    }
    said = dict(refused, error={"class": "refused", "case_changed": False})
    assert fr.last_result(said)["error"] == {"class": "refused", "case_changed": False}
    said = dict(refused, error={"class": "step_failed", "case_changed": 1})
    assert fr.last_result(said)["error"]["case_changed"] is True


def test_the_builders_instructions_say_that_no_reset_is_owed_without_case_changed():
    text = fr.INSTRUCTIONS.read_text(encoding="utf-8")
    assert "`case_changed` is false left the case as it was: no reset" in text
