"""``b_s2_helpers.ObedientModel``: every agent accepts its answer on try 1, on the made-up
cases of the agents' own tests."""

from __future__ import annotations

import json

import pytest

from sketch2sim import llm
from sketch2sim.optim.agents import a1_variables as a1
from sketch2sim.optim.agents import a2_strategy as a2
from sketch2sim.optim.agents import a3_tradeoff as a3
from sketch2sim.optim.agents._harness import AgentContext
from tests.optim import test_agents_a1 as t_a1
from tests.optim import test_agents_a1_slots as t_slots
from tests.optim import test_agents_a2 as t_a2
from tests.optim import test_agents_a3 as t_a3
from tests.optim.agents_guard import no_live_llm  # noqa: F401
from tests.optim.b_s2_helpers import ObedientModel

pytestmark = pytest.mark.usefixtures("no_live_llm")


def ctx(tmp_path, name):
    model = ObedientModel()
    return AgentContext(log_dir=tmp_path / name / "agents", call=model), model


def test_a1_on_a_skeleton_accepts_the_obedient_answer_on_try_1(tmp_path):
    base = t_a1.write_base(tmp_path / "base")
    skeleton = tmp_path / "skeleton.json"
    skeleton.write_text(json.dumps(t_a1.skeleton()), encoding="utf-8")
    context, _ = ctx(tmp_path, "run")
    result = a1.propose(a1.load_base_inputs(base, skeleton), context, reader=None, handbook=t_a1.ROWS)
    assert result.outcome.source == "llm" and result.outcome.tries == 1
    held = [v for v in result.variables_json["variables"] if not v["opposed_by"]]
    assert {v["id"] for v in held} == {"COL1_P"}  # the skeleton's held variable only


def test_a1_on_the_slot_path_accepts_the_obedient_answer_on_try_1(tmp_path):
    base = t_slots.write_slot_base(tmp_path / "base")
    context, _ = ctx(tmp_path, "run")
    result = a1.propose(a1.load_base_inputs(base), context, reader=None)
    assert result.outcome.source == "llm" and result.outcome.tries == 1


@pytest.mark.parametrize("ids", [t_a2.IDS10, ("A", "B", "C", "D")])
def test_a2_accepts_the_obedient_answer_on_try_1(tmp_path, ids):
    scores = {v: 1.0 - 0.05 * i for i, v in enumerate(ids)}
    survived = {ids[-1]: 1} if len(ids) > 6 else {}
    spec, result = t_a2.spec_of(ids), t_a2.screening(scores, survived=survived)
    context, model = ctx(tmp_path, "run")
    e4 = a2.choose_e4(result, spec, context)
    assert e4.source == "llm" and "a2_fallback" not in e4.rules and len(model.calls) == 1


def test_a3_accepts_the_obedient_answer_on_try_1(tmp_path):
    folder = tmp_path / "search"
    folder.mkdir()
    (folder / "pareto_front.json").write_text(json.dumps(t_a3.FRONT), encoding="utf-8")
    context, _ = ctx(tmp_path, "run")
    result = a3.write_tradeoff(folder, t_a3.rows(), t_a3.BASE, context)
    assert result.outcome.source == "llm" and result.outcome.tries == 1
    assert result.answer["recommended_eval_id"] == 12
    assert a3.recheck(folder, t_a3.rows(), t_a3.BASE) == []


def test_another_agent_gets_an_llm_error():
    with pytest.raises(llm.LLMError):
        ObedientModel()("m", "You are agent A4 of something.", "prompt")
