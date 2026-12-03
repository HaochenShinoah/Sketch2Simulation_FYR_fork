"""A3, the trade-off agent (brief B-S2 section 4, step 4; amendment 6, B-S2 item 6), on a
made-up front of four points and made-up screening rows, with a fake model."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from sketch2sim import llm
from sketch2sim.optim.agents import a3_tradeoff as a3
from sketch2sim.optim.agents._harness import (
    AgentContext,
    read_records,
    strict_schema_problems,
)
from tests.optim.agents_guard import (
    ScriptedModel,
    no_live_llm,  # noqa: F401
)

pytestmark = pytest.mark.usefixtures("no_live_llm")

BASE = "madeup-1"


def point(eval_id, capex, opex, co2e, *, verified=True, knee=False, tac=False):
    return {
        "eval_id": eval_id,
        "x": {"V1": 1.0, "V2": 2.0, "V3": 3.0},
        "metrics_verified": {"capex_MUSD": capex, "opex_MUSD_y": opex, "co2e_kg_t": co2e,
                             "energy_GJ_t": 4.0, "purity": 0.99},
        "derived": {"tac_MUSD_y": opex + capex / 10, "tac_USD_t": 70.0 + eval_id,
                    "capex_grassroots_MUSD": capex * 1.2, "implied_carbon_price_USD_tCO2e": None},
        "verified": verified,
        "at_limit": ["T_max"] if eval_id == 14 else [],
        "knee": knee,
        "tac_minimal": tac,
    }


FRONT = {
    "search_id": "a" * 64,
    "base_case_id": BASE,
    "points": [
        point(11, 10.0, 5.0, 300.0, tac=True),
        point(12, 12.3456, 4.5, 280.0, knee=True),
        point(13, 15.0, 4.0, 260.0),
        point(14, 20.0, 3.8, 250.0),
        point(15, 30.0, 3.0, 240.0, verified=False),
    ],
    "selection": {
        "objective_order": ["capex_MUSD", "opex_MUSD_y", "co2e_kg_t"],
        "ideal": {"capex_MUSD": 10.0, "opex_MUSD_y": 3.8, "co2e_kg_t": 250.0},
        "nadir": {"capex_MUSD": 20.0, "opex_MUSD_y": 5.0, "co2e_kg_t": 300.0},
        "knee_ids": [12],
        "knee_basis": "made-up",
        "extreme_ids": {"capex_MUSD": [11], "opex_MUSD_y": [14], "co2e_kg_t": [14]},
        "tac_minimal_ids": [11],
        "recommended_ids": [12],
    },
}


def rows():
    """Six converged screening rows: capex up, opex down (conflict), co2e up with capex
    (agree), energy flat (no value), purity up with capex (a conflict: purity is
    maximized); one failed row."""
    out = []
    for i in range(6):
        out.append({
            "eval_id": i + 1, "base_case_id": BASE, "origin": "screening" if i < 4 else "init",
            "gate": {"status": "ok"},
            "metrics": {"capex_MUSD": 1.0 + i, "opex_MUSD_y": 6.0 - i, "co2e_kg_t": 1.0 + i,
                        "energy_GJ_t": 3.0, "purity": 0.9 + 0.01 * i},
        })
    out.append({"eval_id": 7, "base_case_id": BASE, "origin": "screening",
                "gate": {"status": "failed"}, "metrics": {}})
    return out


@pytest.fixture
def folder(tmp_path) -> Path:
    path = tmp_path / "search"
    path.mkdir()
    (path / "pareto_front.json").write_text(json.dumps(FRONT), encoding="utf-8")
    (path / "hv_history.csv").write_text(
        "paid_search_rows,eval_id,origin,hypervolume\n1,1,screening,0.5\n2,2,screening,1.25\n",
        encoding="utf-8",
    )
    return path


def good():
    return {
        "tradeoffs": [
            {"text": "Across the verified front CapEx runs from 10 to 20 MUSD while OpEx falls "
                     "from 5 to 3.8 MUSD/y.",
             "cites": [{"table": "ranges", "key": "capex_MUSD.min", "value": 10.0},
                       {"table": "ranges", "key": "capex_MUSD.max", "value": 20.0},
                       {"table": "ranges", "key": "opex_MUSD_y.max", "value": 5.0},
                       {"table": "ranges", "key": "opex_MUSD_y.min", "value": 3.8}]},
            {"text": "Point 12 spends 12.35 MUSD of CapEx for 4.5 MUSD/y of OpEx and 280 kg "
                     "CO2e per tonne.",
             "cites": [{"table": "front", "key": "12.capex_MUSD", "value": 12.3456},
                       {"table": "front", "key": "12.opex_MUSD_y", "value": 4.5},
                       {"table": "front", "key": "12.co2e_kg_t", "value": 280.0}]},
        ],
        "relations": [{"a": "capex_MUSD", "b": "opex_MUSD_y", "direction": "conflict"},
                      {"a": "capex_MUSD", "b": "purity", "direction": "conflict"}],
        "recommended_eval_id": 12,
        "reason": "Point 12 is the knee and the selection's recommendation among the 4 "
                  "verified points.",
    }


def run(folder, *script):
    fake = ScriptedModel(*script)
    ctx = AgentContext(log_dir=folder.parent / "agents", call=fake)
    return a3.write_tradeoff(folder, rows(), BASE, ctx), fake, ctx


def test_the_tables_hold_the_front_the_ranges_the_ids_the_correlations_and_the_counts(folder):
    t = a3.build_tables(folder, rows(), BASE)
    assert t.front_ids == (11, 12, 13, 14)  # point 15 is not verified
    assert t.cell("front", "12.capex_MUSD").value == 12.3456
    assert t.cell("ranges", "capex_MUSD.span").value == 10.0
    assert t.cell("ranges", "capex_MUSD.span_pct_of_min").value == 100.0
    assert t.cell("selection", "recommended_ids.0").is_id
    assert t.cell("selection", "knee_ids.0").value == 12
    assert t.spearman["capex_MUSD|opex_MUSD_y"] == pytest.approx(-1.0)
    assert t.spearman["capex_MUSD|energy_GJ_t"] is None
    assert t.cell("spearman", "capex_MUSD|energy_GJ_t") is None
    assert t.cell("spearman", "cohort_rows").value == 6
    assert t.cell("hv", "final_hypervolume").value == 1.25
    assert t.cell("hv", "paid_search_rows").value == 2
    counts = {c.key: c.value for c in t.cells if c.table == "counts"}
    assert counts == {"front_points": 4, "objectives": 3, "variables": 3, "ledger_rows": 7,
                      "converged_rows": 6}
    assert t.flags["14"]["at_limit"] == ["T_max"]


def test_accepted_on_try_1_writes_both_files_and_rechecks(folder):
    result, fake, ctx = run(folder, good())
    assert result.outcome.source == "llm" and result.outcome.tries == 1
    record = json.loads((folder / a3.OUTPUT_JSON).read_text(encoding="utf-8"))
    assert record["source"] == "llm" and record["answer"]["recommended_eval_id"] == 12
    text = (folder / a3.OUTPUT_MD).read_text(encoding="utf-8")
    assert "Source: model" in text and "Recommended point: eval 12." in text
    assert a3.SPEARMAN_NOTE in text
    assert not (folder / "report.md").exists()
    assert a3.recheck(folder, rows(), BASE) == []
    (rec,) = read_records(ctx.log_dir)
    assert rec["agent"] == "A3" and rec["call_id"] == record["call_id"]
    assert fake.calls[0]["images_b64"] == ()
    assert "spearman" in fake.calls[0]["user_prompt"]
    assert "12.3456" in fake.calls[0]["user_prompt"]


def _with(change):
    answer = good()
    change(answer)
    return answer


@pytest.mark.parametrize(
    "change, expected",
    [
        (lambda a: a["tradeoffs"][0].update(text="CapEx falls by 37 percent along the front."),
         "the number 37 is not a value of the tables"),
        (lambda a: a.update(reason="Point 12 costs 17 MUSD."), "reason: the number 17 is not a value"),
        (lambda a: a["relations"].__setitem__(
            0, {"a": "capex_MUSD", "b": "opex_MUSD_y", "direction": "agree"}),
         "makes them conflict, not agree"),
        (lambda a: a["relations"].append({"a": "capex_MUSD", "b": "energy_GJ_t", "direction": "agree"}),
         "the tables hold no Spearman value for this pair"),
        (lambda a: a.update(recommended_eval_id=15), "15 is not a verified point of the front"),
        (lambda a: a.update(recommended_eval_id=99), "99 is not a verified point of the front"),
        (lambda a: a["tradeoffs"][1]["cites"][0].update(value=13.0),
         "12.capex_MUSD is 12.3456 in the tables, not 13"),
        (lambda a: a["tradeoffs"][1]["cites"].append(
            {"table": "front", "key": "99.capex_MUSD", "value": 1.0}),
         "no cell front/99.capex_MUSD"),
        (lambda a: a["tradeoffs"][0].update(cites=[]), "cite the cells it rests on"),
    ],
)
def test_each_check_is_fed_back_and_corrected(folder, change, expected):
    result, fake, _ = run(folder, _with(change), good())
    assert result.outcome.source == "llm" and result.outcome.tries == 2
    assert expected in fake.calls[1]["user_prompt"]


def test_rounding_at_the_digits_written_passes_and_a_tag_is_no_number(folder):
    t = a3.build_tables(folder, rows(), BASE)
    for written in ("12.35", "12.3", "12", "12.346"):
        assert a3.text_problems(f"about {written}", t, "x") == []
    assert a3.text_problems("about 17", t, "x")
    assert a3.text_problems("about 1,000", t, "x")
    assert a3.numbers_in("CO2e at X-201 and V3 is 5 or -2.5") == ["5", "-2.5"]
    assert a3.text_problems("point 14 has CO2e at its limit", t, "x") == []


def test_three_rejections_give_a_rules_only_fallback_with_only_table_numbers(folder):
    bad = _with(lambda a: a.update(recommended_eval_id=99))
    result, _, _ = run(folder, bad, bad, bad)
    assert result.outcome.source == "fallback" and result.outcome.fallback_reason == "rejected_3"
    answer = result.answer
    assert answer["recommended_eval_id"] == 12  # the selection's recommended point
    t = a3.build_tables(folder, rows(), BASE)
    _, problems = a3.check_answer(answer, t)
    assert problems == []  # the fallback passes A3's own checks: only table numbers
    assert "rules-only fallback" in (folder / a3.OUTPUT_MD).read_text(encoding="utf-8")
    record = json.loads((folder / a3.OUTPUT_JSON).read_text(encoding="utf-8"))
    assert record["source"] == "fallback" and record["fallback_reason"] == "rejected_3"
    assert {(r["a"], r["b"], r["direction"]) for r in answer["relations"]} >= {
        ("capex_MUSD", "opex_MUSD_y", "conflict"),
        ("capex_MUSD", "co2e_kg_t", "agree"),
        ("capex_MUSD", "purity", "conflict"),
    }


def test_the_fallback_takes_the_knee_then_the_tac_minimal_point(folder):
    t = a3.build_tables(folder, rows(), BASE)
    knee_only = a3.A3Tables(t.cells, t.front_ids, t.spearman,
                            {**t.selection, "recommended_ids": []}, t.flags, t.sources)
    assert a3.fallback_answer(knee_only)["recommended_eval_id"] == 12
    tac_only = a3.A3Tables(t.cells, t.front_ids, t.spearman,
                           {**t.selection, "recommended_ids": [], "knee_ids": []}, t.flags, t.sources)
    assert a3.fallback_answer(tac_only)["recommended_eval_id"] == 11


def test_model_errors_give_the_fallback(folder):
    result, _, _ = run(folder, llm.LLMError("x"), llm.LLMError("x"), llm.LLMError("x"))
    assert result.outcome.fallback_reason == "llm_error"
    assert result.answer["recommended_eval_id"] == 12


def test_a3_runs_once_per_search_and_needs_a_verified_point(folder, tmp_path):
    run(folder, good())
    with pytest.raises(a3.A3InputError, match="A3 ran on this search already"):
        run(folder, good())
    empty = tmp_path / "empty"
    empty.mkdir()
    (empty / "pareto_front.json").write_text(
        json.dumps({**FRONT, "points": [point(15, 1, 1, 1, verified=False)]}), encoding="utf-8")
    with pytest.raises(a3.A3InputError, match="no verified point"):
        run(empty, good())


def test_recheck_finds_a_changed_table(folder):
    run(folder, good())
    changed = json.loads((folder / "pareto_front.json").read_text(encoding="utf-8"))
    changed["points"][1]["metrics_verified"]["capex_MUSD"] = 99.0
    (folder / "pareto_front.json").write_text(json.dumps(changed), encoding="utf-8")
    assert "the tables changed since A3 answered" in a3.recheck(folder, rows(), BASE)


def test_the_schema_is_strict():
    assert strict_schema_problems(a3.SCHEMA) == []


# -- A3's own copy of the F2 report's design diagnostics (amendment 28, 28.2, item 3) ----------


def diagnostics_rows():
    """Rows that take every branch of the diagnostics: the six converged rows of ``rows()``
    and its failed row; a row of another base and one of another origin (both left out); a
    purity above 1, a missing metric, both at once, no metrics block, a flag, an infinity and
    an integer too large for a float in place of a number (each counted or left out); and
    two rows that tie with the first on CapEx, OpEx and CO2e."""
    out = rows()
    full = {"capex_MUSD": 2.5, "opex_MUSD_y": 4.5, "co2e_kg_t": 2.5, "energy_GJ_t": 3.5, "purity": 0.95}

    def row(eval_id, metrics, *, base=BASE, origin="init"):
        return {"eval_id": eval_id, "base_case_id": base, "origin": origin, "gate": {"status": "ok"}, "metrics": metrics}

    first = dict(out[0]["metrics"])
    out += [
        row(20, full, base="another-base"),
        row(21, full, origin="search"),
        row(22, {**full, "purity": 1.2}),
        row(23, {k: v for k, v in full.items() if k != "energy_GJ_t"}),
        row(24, {**{k: v for k, v in full.items() if k != "opex_MUSD_y"}, "purity": -0.1}),
        row(25, None),
        row(26, {**full, "co2e_kg_t": True}),
        row(27, {**full, "capex_MUSD": float("inf")}),
        row(28, {**full, "capex_MUSD": 10**400}),
        row(29, {**first, "energy_GJ_t": 2.0}),
        row(30, first),
    ]
    return out


def test_a3s_own_design_diagnostics_equal_the_f2_reports_on_the_same_rows():
    # the original stays in the report's module (additive only); a test may import it, the
    # chain may not (test_agents_a1_note.py)
    from sketch2sim.optim import nominal_report

    for base in (BASE, "another-base", "no-such-base"):
        mine = a3._design_diagnostics(diagnostics_rows(), base)
        assert mine == nominal_report.design_diagnostics(diagnostics_rows(), base), base
    mine = a3._design_diagnostics(diagnostics_rows(), BASE)
    assert mine["ids"] == [1, 2, 3, 4, 5, 6, 29, 30] and mine["counts"]["missing_metric"] == 6
    assert mine["relations"]["equal", "equal"] == 1 and mine["relations"]["left", "equal"] == 1
