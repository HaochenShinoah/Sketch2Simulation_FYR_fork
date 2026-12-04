"""A2, the strategy agent (brief B-S2 section 4, step 2), on made-up screening results
and a fake model; and once inside the stand-in four-phase search."""

from __future__ import annotations

import inspect
import json
import re
from dataclasses import replace

import numpy as np
import pytest

from sketch2sim import llm
from sketch2sim.optim.agents import a2_strategy as a2
from sketch2sim.optim.agents._harness import AgentContext, read_records
from sketch2sim.optim.engine import loop
from sketch2sim.optim.engine.config import (
    NO_METRIC_RULE,
    NO_MU_RULE,
    OptimizerSettings,
    build_config,
    default_e4,
)
from sketch2sim.optim.engine.harness.standin import StandInEvaluator
from sketch2sim.optim.engine.record import SearchRecord
from sketch2sim.optim.engine.screening import Metric, ScreeningResult
from sketch2sim.optim.engine.space import Candidate, ObjectiveSpec, SearchSpec
from tests.optim.agents_guard import (
    ScriptedModel,
    no_live_llm,  # noqa: F401
)
from tests.optim.fake_hysys import no_real_hysys  # noqa: F401

pytestmark = pytest.mark.usefixtures("no_live_llm")

OBJECTIVES = tuple(ObjectiveSpec(m) for m in ("capex_MUSD", "opex_MUSD_y", "co2e_kg_t"))
USABLE = ("capex_MUSD", "opex_MUSD_y", "co2e_kg_t")


def spec_of(ids, bounds=None, held=()):
    bounds = bounds or {}
    candidates = [Candidate(v, *bounds.get(v, (1.0, 100.0)), searched=True,
                            initial=sum(bounds.get(v, (1.0, 100.0))) / 2) for v in ids]
    candidates += [Candidate(h, 0.0, 1.0, 0.5, searched=False) for h in held]
    return SearchSpec(tuple(candidates), OBJECTIVES)


def screening(scores, *, r=4, survived=None, usable=USABLE, skipped=None):
    """A made-up phase-0 result: the score of each variable is its normalized mu* on the
    first usable metric; the other metrics get a half and a quarter of it."""
    variables = tuple(scores)
    survived = {v: r for v in variables} | dict(survived or {})
    weights = (1.0, 0.5, 0.25)
    normalized = {
        v: {m: (None if s is None else s * w) for m, w in zip(usable, weights, strict=False)}
        for v, s in scores.items()
    }
    return ScreeningResult(
        r=r,
        variables=variables,
        metrics=tuple(Metric(m) for m in usable),
        usable=tuple(usable),
        skipped=dict(skipped or {}),
        ranges={m: 10.0 for m in usable},
        effects={v: {m: (0.1,) * r for m in usable} for v in variables},
        survived=survived,
        mu_star={v: {m: (None if n is None else n * 10.0) for m, n in normalized[v].items()} for v in variables},
        normalized=normalized,
        score={v: (None if not usable else s) for v, s in scores.items()},
        trajectory_eval_ids=tuple(tuple(range(len(variables) + 1)) for _ in range(r)),
    )


def answer(active, logs=(), reason="The strongest variables by screening score stay active."):
    return {"active_variables": list(active), "log_variables": list(logs), "reason": reason}


@pytest.fixture
def ctx(tmp_path):
    def make(*script):
        fake = ScriptedModel(*script)
        return AgentContext(log_dir=tmp_path / "agents", call=fake), fake

    return make


# -- d <= 6 ------------------------------------------------------------------------------


def test_small_d_keeps_every_variable_and_may_choose_log_scales(ctx):
    ids = ("HX-1_T", "FL-1_P", "TEE-1_split", "COL-1_reflux")
    spec = spec_of(ids, {"TEE-1_split": (0.1, 0.9), "HX-1_T": (-10.0, 50.0)})
    result = screening({"HX-1_T": 0.5, "FL-1_P": 0.4, "TEE-1_split": 0.2, "COL-1_reflux": 0.1})
    context, fake = ctx(answer(ids, logs=["FL-1_P", "COL-1_reflux"]))
    e4 = a2.choose_e4(result, spec, context)
    assert e4.source == "llm" and e4.active_variables == ids
    assert dict(e4.scaling) == {"FL-1_P": "log", "COL-1_reflux": "log"}
    assert e4.rules["kept"].startswith("A2: ") and e4.rules["a2_call_id"]
    assert fake.calls[0]["images_b64"] == ()
    (record,) = read_records(context.log_dir)
    assert record["agent"] == "A2" and record["source"] == "llm"
    assert record["call_id"] == e4.rules["a2_call_id"]
    prompt = fake.calls[0]["user_prompt"]
    assert "d <= 6: active_variables must hold every searched variable." in prompt
    assert "HX-1_T: score 0.5; rank 1" in prompt and "log allowed: no" in prompt


def test_small_d_dropping_a_variable_is_rejected_and_corrected(ctx):
    ids = ("A", "B", "C")
    spec, result = spec_of(ids), screening({"A": 0.3, "B": 0.2, "C": 0.0001})
    context, fake = ctx(answer(("A", "B")), answer(ids))
    e4 = a2.choose_e4(result, spec, context)
    assert e4.source == "llm" and e4.active_variables == ids
    assert "every searched variable stays active; missing: C" in fake.calls[1]["user_prompt"]


# -- d > 6 ---------------------------------------------------------------------------------


IDS10 = tuple(f"V{i}" for i in range(1, 11))
SCORES10 = {v: round(1.0 - 0.09 * i, 3) for i, v in enumerate(IDS10)}  # V1 highest ... V10 lowest


def test_large_d_keeps_six_to_eight_of_the_first_eight(ctx):
    spec, result = spec_of(IDS10), screening(SCORES10)
    for count in (6, 7, 8):
        context, _ = ctx(answer(IDS10[:count]))
        e4 = a2.choose_e4(result, spec, context)
        assert e4.source == "llm" and e4.active_variables == IDS10[:count]


@pytest.mark.parametrize(
    "bad, expected",
    [
        (IDS10[:5], "keeps 5 of the highest-ranked list; keep 6 to 8"),
        (IDS10[:6] + ("V9",), "not among the 8 highest-ranked and not a must-keep: V9"),
        (IDS10[:6] + ("X",), "not searched variables: X"),
        (IDS10[:6] + ("V1",), "active_variables repeats V1"),
    ],
)
def test_each_keep_rule_breach_is_fed_back(ctx, bad, expected):
    spec, result = spec_of(IDS10), screening(SCORES10)
    context, fake = ctx(answer(bad), answer(IDS10[:6]))
    e4 = a2.choose_e4(result, spec, context)
    assert e4.source == "llm"
    assert expected in fake.calls[1]["user_prompt"]


def test_under_sampled_and_no_mu_variables_must_be_kept(ctx):
    scores = dict(SCORES10)
    scores["V10"] = None  # no mu* on any usable metric
    result = screening(scores, survived={"V9": 1})  # V9: 1 of 4 effects survived
    spec = spec_of(IDS10)
    frame = a2.frame_of(result, spec)
    assert frame.forced == ("V9", "V10") and frame.ranked[-1] == "V9"
    context, fake = ctx(answer(IDS10[:6]), answer(IDS10[:6] + ("V9", "V10")))
    e4 = a2.choose_e4(result, spec, context)
    assert "must keep (under-sampled or without mu*): V9, V10" in fake.calls[1]["user_prompt"]
    assert e4.active_variables == IDS10[:6] + ("V9", "V10")
    assert e4.rules["V9"] == "fewer than half of its r effects: kept" and e4.rules["V10"] == NO_MU_RULE
    # the default keeps the same must-keep variables, with the same texts
    default = default_e4(result, spec)
    assert {"V9", "V10"} <= set(default.active_variables)
    assert default.rules["V9"] == e4.rules["V9"] and default.rules["V10"] == e4.rules["V10"]


def test_fewer_than_six_scored_means_every_scored_one_stays(ctx):
    ids = tuple(f"W{i}" for i in range(1, 8))
    scores = {v: 0.5 - 0.05 * i for i, v in enumerate(ids)}
    scores["W6"] = scores["W7"] = None
    spec, result = spec_of(ids), screening(scores)
    frame = a2.frame_of(result, spec)
    assert frame.count_range() == (5, 5)
    context, fake = ctx(answer(ids[:4] + ("W6", "W7")), answer(ids))
    e4 = a2.choose_e4(result, spec, context)
    assert "keeps 4 of the highest-ranked list; keep 5 to 5" in fake.calls[1]["user_prompt"]
    assert e4.active_variables == ids


def test_log_scale_rules(ctx):
    bounds = {"V1": (0.0, 10.0), "V2": (-5.0, 5.0), "V3": (2.0, 300.0)}
    spec, result = spec_of(IDS10, bounds), screening(SCORES10)
    context, fake = ctx(
        answer(IDS10[:6], logs=["V1"]),
        answer(IDS10[:6], logs=["V8"]),
        answer(IDS10[:6], logs=["V3"]),
    )
    e4 = a2.choose_e4(result, spec, context)
    assert "V1 cannot be log-scaled: its lower bound is not above 0" in fake.calls[1]["user_prompt"]
    assert "log_variables names V8, which is not active" in fake.calls[2]["user_prompt"]
    assert dict(e4.scaling) == {"V3": "log"}
    prompt = fake.calls[0]["user_prompt"]
    assert "V2: score" in prompt and "upper/lower n/a (lower <= 0); log allowed: no" in prompt


def test_an_empty_reason_is_rejected_and_a_long_one_is_cut(ctx):
    spec, result = spec_of(IDS10), screening(SCORES10)
    context, fake = ctx(answer(IDS10[:6], reason="  "), answer(IDS10[:6], reason="x" * 500))
    e4 = a2.choose_e4(result, spec, context)
    assert "reason is empty" in fake.calls[1]["user_prompt"]
    assert len(e4.rules["kept"]) <= len("A2: ") + a2.REASON_MAX


def test_the_built_fields_pass_build_config():
    spec, result = spec_of(IDS10, {"V3": (2.0, 300.0)}), screening(SCORES10)
    frame = a2.frame_of(result, spec)
    e4, problems = a2.check_answer(answer(IDS10[:7], logs=["V3"]), frame)
    assert problems == []
    settings = OptimizerSettings(80, 4, 1, 1.0, 30, 1, backbone_evals_per_run=15)
    config = build_config(settings, e4, [o.id for o in OBJECTIVES], (), "a" * 64)
    assert list(config.active_variables) == list(IDS10[:7]) and config.scaling == {"V3": "log"}


# -- fallback and not called ---------------------------------------------------------------


def _same_as_default(e4, result, spec):
    default = default_e4(result, spec)
    assert e4.active_variables == default.active_variables
    assert dict(e4.scaling) == dict(default.scaling)
    assert e4.source == "fallback" and default.source == "default"  # labelled, not the rule
    assert {k: v for k, v in e4.rules.items() if not k.startswith("a2_")} == dict(default.rules)


def test_three_rejections_give_default_e4_exactly_labelled(ctx):
    spec, result = spec_of(IDS10, {"V3": (2.0, 300.0)}), screening(SCORES10)
    bad = answer(IDS10[:3])
    context, _ = ctx(bad, bad, bad)
    e4 = a2.choose_e4(result, spec, context)
    _same_as_default(e4, result, spec)
    assert e4.rules["a2_fallback"] == "rejected_3" and e4.rules["a2_call_id"]
    (record,) = read_records(context.log_dir)
    assert record["source"] == "fallback" and record["fallback_reason"] == "rejected_3"


def test_model_errors_give_default_e4_labelled_llm_error(ctx):
    spec, result = spec_of(IDS10), screening(SCORES10)
    context, _ = ctx(llm.LLMError("x"), llm.LLMError("x"), llm.LLMError("x"))
    e4 = a2.choose_e4(result, spec, context)
    _same_as_default(e4, result, spec)
    assert e4.rules["a2_fallback"] == "llm_error"


def test_no_result_or_no_usable_metric_means_a2_is_not_called(ctx):
    spec = spec_of(IDS10)
    context, fake = ctx()
    e4 = a2.choose_e4(None, spec, context)
    assert e4.active_variables == IDS10 and e4.rules["a2_not_called"] == "no screening result"
    empty = screening(SCORES10, usable=(), skipped={"capex_MUSD": "null on every converged screening row"})
    e4 = a2.choose_e4(empty, spec, context)
    assert e4.rules["kept"] == NO_METRIC_RULE and e4.rules["a2_not_called"] == "no usable screening metric"
    assert fake.calls == [] and not context.log_dir.exists()


def test_the_prompt_names_the_offer_the_must_keep_and_no_value_of_a_case(ctx):
    scores = dict(SCORES10)
    result = screening(scores, survived={"V10": 1})
    spec = spec_of(IDS10, held=("H1",))
    prompt = a2.build_user_prompt(result, spec, a2.frame_of(result, spec))
    assert "May choose from (ranked, highest first): V1, V2, V3, V4, V5, V6, V7, V8." in prompt
    assert "Keep 6 to 8 of them, and every one of these: V10." in prompt
    assert "Held before the screening (not searched): H1." in prompt
    assert "(under-sampled)" in prompt and "effects survived 1 of 4" in prompt


def test_the_schema_is_strict():
    from sketch2sim.optim.agents._harness import strict_schema_problems

    assert strict_schema_problems(a2.SCHEMA) == []


# -- inside the stand-in four-phase search -------------------------------------------------


def _answer_from_prompt(fake):
    """A model stand-in that follows the prompt: the first six of the offer plus the
    must-keep ones (or every variable when d <= 6)."""
    prompt = fake.calls[-1]["user_prompt"]
    offer = re.search(r"May choose from \(ranked, highest first\): (.*)\.", prompt)
    if offer is None:
        ids = re.findall(r"^- (\S+): score", prompt, flags=re.M)
        return json.dumps(answer(ids))
    ranked = offer.group(1).split(", ")
    forced = re.search(r"every one of these: (.*)\.", prompt)
    keep = ranked[:6] + ([] if forced is None else forced.group(1).split(", "))
    return json.dumps(answer(dict.fromkeys(keep)))


def test_a2_drives_e4_in_the_stand_in_four_phase_search(tmp_path, monkeypatch, no_real_hysys):  # noqa: F811
    from tests.optim.test_engine_backbone import _Problem
    from tests.optim.test_engine_four_phase import SETTINGS, dispatch, scripted

    weights = np.array([1.0, 0.8, 0.6, 0.4, 0.2, 0.05, 0.01])
    ids = tuple(f"U{i}" for i in range(1, 8))

    def values(x):
        a = float(weights @ x)
        return (2 + a, (a - 1.2) ** 2 + 1, 3 - 0.5 * a)

    problem = _Problem(values=values, candidates=tuple(Candidate(v, 0.0, 1.0, 0.5) for v in ids))
    port = StandInEvaluator(problem, solve_budget=100)
    settings = replace(SETTINGS, hv_window=3, hv_plateau_pct=1e8, backbone_evals_per_run=3)
    scripted(monkeypatch, lambda i, search: {**search.spec.held, **{v: 0.3 + 0.01 * i for v in search.space.kept}})
    fake = ScriptedModel(_answer_from_prompt)
    chooser = a2.make_e4_chooser(AgentContext(log_dir=tmp_path / "agents", call=fake))
    (tmp_path / "search").mkdir()
    record = SearchRecord(tmp_path / "search")
    if "e4_chooser" in inspect.signature(loop.run_search).parameters:
        result = dispatch(port, record, settings, e4_chooser=chooser)  # A-S3's hook, after merge 1
    else:
        monkeypatch.setattr(loop, "default_e4", chooser)  # the same call site, before the hook
        result = dispatch(port, record, settings)
    stored = record.get("e4")
    assert stored["source"] == "llm" and stored["rules"]["kept"].startswith("A2:")
    assert result.e4.active_variables == ids[:6]  # U7 has the smallest effect
    assert result.stop_rule is not None and len(fake.calls) == 1
    (a2_record,) = read_records(tmp_path / "agents")
    assert a2_record["source"] == "llm" and stored["rules"]["a2_call_id"] == a2_record["call_id"]
    origins = {row["origin"] for row in port.rows}
    assert {"base", "screening", "init"} <= origins


# -- the chooser never raises inside a run (A-S3's request) ---------------------------------

from sketch2sim.optim.agents import _harness as h  # noqa: E402
from sketch2sim.optim.engine.config import E4Fields  # noqa: E402


def test_the_chooser_returns_the_labelled_default_when_its_own_code_fails(ctx, monkeypatch):
    spec, result = spec_of(IDS10), screening(SCORES10)
    context, fake = ctx(answer(IDS10[:6]))

    def broken(*args, **kwargs):
        raise RuntimeError("a fault while building the prompt")

    monkeypatch.setattr(a2, "build_user_prompt", broken)
    e4 = a2.make_e4_chooser(context)(result, spec)
    _same_as_default(e4, result, spec)
    assert e4.rules["a2_fallback"] == "agent_error" and fake.calls == []
    (record,) = read_records(context.log_dir)
    assert record["fallback_reason"] == "agent_error" and record["error_class"] == "RuntimeError"
    assert record["call_id"] == e4.rules["a2_call_id"]
    assert h.summarize(context.log_dir)["agents"]["A2"]["fallbacks"]["agent_error"] == 1


def test_a_refused_pin_gives_the_labelled_default_not_an_exception(ctx):
    spec, result = spec_of(IDS10), screening(SCORES10)
    context, _ = ctx(answer(IDS10[:6]))
    context.log_dir.mkdir(parents=True)
    (context.log_dir / h.PIN_FILE).write_text(json.dumps({"format": h.PIN_FORMAT, "agents": {"A2": {
        "model": "another", "effort": "medium", "max_output_tokens": 32000, "deadline_s": 300.0,
        "harness_version": h.HARNESS_VERSION, "live": False}}}), encoding="utf-8")
    e4 = a2.choose_e4(result, spec, context)
    assert e4.rules["a2_fallback"] == "agent_error" and e4.source == "fallback"


def test_every_output_round_trips_through_the_engine_reader(ctx):
    spec, result = spec_of(IDS10, {"V3": (2.0, 300.0)}), screening(SCORES10)
    outputs = []
    context, _ = ctx(answer(IDS10[:7], logs=["V3"]))
    outputs.append(a2.choose_e4(result, spec, context))
    context, _ = ctx(llm.LLMError("x"), llm.LLMError("x"), llm.LLMError("x"))
    outputs.append(a2.choose_e4(result, spec, context))
    outputs.append(a2.choose_e4(None, spec, context))
    for e4 in outputs:
        assert E4Fields.from_json(e4.as_json()) == E4Fields(
            tuple(e4.active_variables), dict(e4.scaling), e4.source, dict(e4.rules))
