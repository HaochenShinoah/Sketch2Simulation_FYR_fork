"""A3, the trade-off agent (brief B-S2 section 4, step 4; amendment 6, B-S2 item 6), on a
made-up front of four points and made-up screening rows, with a fake model."""

from __future__ import annotations

import hashlib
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
        # the reason cites no cell: no number but ids written as such (amendment 98, 98.3, item 4)
        "reason": "Point 12 is the knee and the selection's recommendation.",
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
                      "converged_rows": 6, "strict_front_points": 4, "carbon_steps": 2}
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
         "trade-off 1: the number 37 is the value of no cell that it cites: write the value as the "
         "cited cell gives it, or cite its cell; an order or a count may be written in words ('the "
         "first step', 'three points')"),
        (lambda a: a.update(reason="Point 12 costs 17 MUSD."),
         "reason: the number 17 is the value of no cell that it cites, and it cites none: write values "
         "only in a trade-off statement that cites their cells; an order or a count may be written in "
         "words ('the first step', 'three points')"),
        # the fix named by case (amendment 103, 103.3, item 5): (a) a bare id; (b) a count read as an id
        (lambda a: a.update(reason="Point 12 is cheaper than 11."),
         "reason: the number 11 is written bare, and 11 is an eval id of the front: write an eval id "
         "as 'point 11', with the word right before it"),
        (lambda a: a["tradeoffs"][0].update(text="Of the front points 3 are strict."),
         "trade-off 1: the number 3 right after 'points' is read as an eval id, and it is not one of the "
         "front's (11, 12, 13, 14): an eval id must be one of the front's; if 3 is a count, write it in "
         "words, or cite its cell and write it before the word ('3 points', not 'points 3')"),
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
    cites = [{"table": "front", "key": "12.capex_MUSD", "value": 12.3456}]
    for written in ("12.35", "12.3", "12", "12.346"):
        assert a3.text_problems(f"about {written}", t, "x", cites) == []
    assert a3.text_problems("about 17", t, "x", cites)
    assert a3.text_problems("about 1,000", t, "x", cites)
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


# -- format 2: the strict front and the carbon steps (amendment 48, 48.10; Haochen's word "Both") --

FORMAT_1_KEYS_SHA256 = "bf5b7c71afbdd382dbf49953e4269d0f1d64d213fb5498e44db9fa1627344003"
FORMAT_1_VALUES_SHA256 = "7f4cd5a57b399d9dfad3d8d2416c91953f21dcac7b48cc8eebe9a9402f62433c"
"""Today's tables on ``FRONT``, computed by the code of 2ee713c before format 2 was written: the
SHA-256 of the 82 cells' (table, key, is_id) in order, and of the (table, key, value) of the 75
cells outside the table 'spearman'. The Spearman values come from numpy and are pinned with
approx."""
FORMAT_1_SPEARMAN = {
    "capex_MUSD|opex_MUSD_y": -1.0, "capex_MUSD|co2e_kg_t": 1.0, "capex_MUSD|purity": 1.0,
    "opex_MUSD_y|co2e_kg_t": -1.0, "opex_MUSD_y|purity": -1.0, "co2e_kg_t|purity": 1.0,
    "cohort_rows": 6.0,
}
FLAGS_LINE_1 = "Point flags (knee, TAC-minimal, constraints at their limit):"
FLAGS_LINE_2 = "Point flags (knee, TAC-minimal, constraints at their limit, strict):"
SPEARMAN_LINE = (
    "Tables (table -> key -> value). The table 'spearman' holds Spearman rank correlations on the "
    "screening and initial-design rows, not on the front."
)
LAST_LINE = "Write the trade-offs, the relations you can support, the recommended point and your reason."
STRICT_LINE = (
    "A point is strict when no other verified point is at least as good in all three objectives "
    "and better in one. The front also keeps points that are not strict: a point leaves it only "
    "when another point is better in all three objectives, each by more than its own tolerance. "
    "The table 'ranges' spans every verified point; the table 'ranges_strict' spans only the "
    "strict points, whose ids are in the table 'strict_front'."
)
STEPS_LINE = (
    "A point's implied_carbon_price_USD_tCO2e in the table 'front' is measured against the "
    "TAC-minimal point only; never give it for another pair of points. The table 'carbon_steps' "
    "follows the lower convex hull of TAC per tonne against CO2e per tonne, from start_eval_id, "
    "the point with the lowest TAC per tonne: step k gives the carbon price "
    "switch_price_USD_tCO2e at which the cheapest design, by TAC plus the carbon price times "
    "CO2e, changes from from_eval_id to to_eval_id, and how much TAC per tonne rises "
    "(tac_USD_t_increase) and CO2e per tonne falls (co2e_kg_t_decrease) at that step. A verified "
    "point that is neither start_eval_id nor the end of a step is the cheapest design at no "
    "carbon price (a tie at a switch price aside)."
)
NO_STEP = " Here the table 'carbon_steps' holds no step."
"""The prompt's lines word for word, as the note of B-S2 gives them for the prompt audit."""


def _sha256(items) -> str:
    return hashlib.sha256(json.dumps(items).encode("utf-8")).hexdigest()


def fpoint(eval_id, capex, opex, co2e, tac_t, *, energy=4.0, purity=0.99, verified=True, implied=None):
    """A front point with the values given; ``None`` leaves CO2e or TAC per tonne out."""
    metrics = {"capex_MUSD": capex, "opex_MUSD_y": opex, "co2e_kg_t": co2e,
               "energy_GJ_t": energy, "purity": purity}
    return {
        "eval_id": eval_id,
        "x": {"V1": 1.0},
        "metrics_verified": {k: v for k, v in metrics.items() if v is not None},
        "derived": {"tac_MUSD_y": opex + capex / 10, "tac_USD_t": tac_t,
                    "capex_grassroots_MUSD": capex * 1.2, "implied_carbon_price_USD_tCO2e": implied},
        "verified": verified,
        "at_limit": [],
        "knee": False,
        "tac_minimal": False,
    }


def write_front(folder: Path, points, **selection) -> Path:
    folder.mkdir()
    front = {"search_id": "b" * 64, "base_case_id": BASE, "points": points,
             "selection": {"knee_ids": [], "tac_minimal_ids": [], "recommended_ids": [], **selection}}
    (folder / "pareto_front.json").write_text(json.dumps(front), encoding="utf-8")
    return folder


STRICT_POINTS = [
    fpoint(21, 10.0, 6.0, 300.0, 100.0, energy=5.0, purity=0.95),
    fpoint(22, 14.0, 5.0, 260.0, 104.0, energy=4.0, purity=0.97),
    fpoint(23, 14.0, 5.5, 270.0, 109.0, energy=3.0, purity=0.99),  # 22: as good in CapEx, better in the rest
    fpoint(24, 18.0, 4.0, 250.0, 108.0, energy=4.5, purity=0.96),
    fpoint(25, 18.0, 4.0, 250.0, 108.0, energy=4.5, purity=0.96),  # equal to 24: both are strict
    fpoint(26, 20.0, 4.5, 255.0, 112.0, energy=2.0, purity=0.999),  # 24 is better in all three
    fpoint(27, 9.0, 3.0, None, 115.0, energy=6.0, purity=0.90),  # no CO2e: never strict
    fpoint(28, 1.0, 1.0, 1.0, 1.0, verified=False),  # not verified: takes no part
]
"""Six verified points with all three objectives, two of them strictly dominated (23 with an
equal CapEx); two equal points; a verified point without CO2e; a point that is not verified."""

STEP_POINTS = [
    fpoint(31, 10.0, 6.0, 520.0, 100.0),  # ties 32 for the lowest TAC per tonne, at more CO2e
    fpoint(32, 11.0, 5.9, 480.0, 100.0),  # the start
    fpoint(33, 12.0, 5.8, 440.0, 115.0),  # on the line from 32 to 34: no step of its own
    fpoint(34, 13.0, 5.7, 400.0, 130.0,
           implied=(130.0 - 100.0) / (480.0 - 400.0) * 1000),  # F1's price, against 32
    fpoint(35, 14.0, 5.6, 380.0, 170.0),  # above the hull: on no step
    fpoint(36, 15.0, 5.5, 360.0, 155.0),
]
MORE_STEP_POINTS = [
    fpoint(37, 16.0, 5.4, 360.0, 160.0),  # the CO2e of 36 at a higher TAC per tonne: 36 wins
    fpoint(38, 17.0, 5.3, 100.0, None),  # no TAC per tonne: left out
    fpoint(39, 9.0, 6.1, None, 50.0),  # no CO2e: left out (else it would be the start)
]
STEPS = [  # (from, to, switch price in USD/tCO2e, TAC per tonne up, CO2e per tonne down), by hand
    (32, 34, 375.0, 30.0, 80.0),  # (130 - 100) / (480 - 400) x 1000
    (34, 36, 625.0, 25.0, 40.0),  # (155 - 130) / (400 - 360) x 1000
]
STEP_FIELDS = ("from_eval_id", "to_eval_id", "switch_price_USD_tCO2e", "tac_USD_t_increase",
               "co2e_kg_t_decrease")


def steps_of(t) -> list[tuple[float, ...]]:
    cells = {c.key: c for c in t.cells if c.table == "carbon_steps"}
    count = sum(1 for key in cells if key.endswith(".switch_price_USD_tCO2e"))
    return [tuple(cells[f"{k}.{name}"].value for name in STEP_FIELDS) for k in range(count)]


def test_format_1_gives_todays_tables_and_todays_prompt(folder):
    t = a3.build_tables(folder, rows(), BASE, table_format="b-s2-a3-1")
    assert a3.FORMAT_1 == t.table_format == "b-s2-a3-1"
    assert len(t.cells) == 82
    assert _sha256([(c.table, c.key, c.is_id) for c in t.cells]) == FORMAT_1_KEYS_SHA256
    assert _sha256([(c.table, c.key, c.value) for c in t.cells if c.table != "spearman"]) == (
        FORMAT_1_VALUES_SHA256
    )
    assert {c.key: c.value for c in t.cells if c.table == "spearman"} == pytest.approx(FORMAT_1_SPEARMAN)
    assert a3.build_user_prompt(t).split("\n") == [
        "Objectives (minimized): capex_MUSD, opex_MUSD_y, co2e_kg_t. Also reported: energy_GJ_t "
        "(minimized), purity (maximized).",
        "Verified front points (eval ids): 11, 12, 13, 14.",
        FLAGS_LINE_1,
        '{"11": {"knee": false, "tac_minimal": true, "at_limit": []}, "12": {"knee": true, '
        '"tac_minimal": false, "at_limit": []}, "13": {"knee": false, "tac_minimal": false, '
        '"at_limit": []}, "14": {"knee": false, "tac_minimal": false, "at_limit": ["T_max"]}}',
        'Selection: {"recommended_ids": [12], "knee_ids": [12], "tac_minimal_ids": [11], '
        '"knee_basis": "made-up"}',
        SPEARMAN_LINE,
        *json.dumps(t.as_prompt(), ensure_ascii=False, indent=1).split("\n"),
        LAST_LINE,
    ]


def test_a_format_1_answer_rechecks_clean_and_an_unknown_format_is_one_problem(folder):
    # the record as today's code writes it: format 1, with the SHA-256 of format 1's tables
    # (today's tables, by the test above)
    t1 = a3.build_tables(folder, rows(), BASE, table_format=a3.FORMAT_1)
    record = {"format": "b-s2-a3-1", "agent": "A3", "source": "llm", "fallback_reason": None,
              "call_id": "made-up", "tries": 1, "answer": good(), "tables_sha256": t1.sha256,
              "sources_sha256": dict(t1.sources), "spearman_note": a3.SPEARMAN_NOTE}
    path = folder / a3.OUTPUT_JSON

    def recheck(**change):
        path.write_text(json.dumps({**record, **change}), encoding="utf-8")
        return a3.recheck(folder, rows(), BASE)

    assert recheck() == []
    assert recheck(format="b-s2-a3-2") == ["the tables changed since A3 answered"]
    del record["format"]  # a record without a format is format 1
    assert recheck() == []
    assert recheck(format="b-s2-a3-9") == ["a3_tradeoff.json: format b-s2-a3-9 is not one that A3 knows"]


@pytest.mark.parametrize("helper", ["_strict_points", "_carbon_steps"])
def test_a_format_2_record_whose_new_cells_differ_is_caught(folder, monkeypatch, helper):
    run(folder, good())
    record = json.loads((folder / a3.OUTPUT_JSON).read_text(encoding="utf-8"))
    t2 = a3.build_tables(folder, rows(), BASE)
    t1 = a3.build_tables(folder, rows(), BASE, table_format=a3.FORMAT_1)
    assert record["format"] == a3.OUTPUT_FORMAT == t2.table_format == "b-s2-a3-2"
    assert record["tables_sha256"] == t2.sha256 != t1.sha256
    assert t2.cells[: len(t1.cells)] == t1.cells  # format 2 appends; no cell of format 1 changes
    assert a3.recheck(folder, rows(), BASE) == []
    real = getattr(a3, helper)

    def changed(points):  # one new cell differs, as if A3 had answered on other code
        if helper == "_strict_points":
            return real(points)[1:]
        start, steps = real(points)
        (a, b, price), *rest = steps
        return start, [(a, b, price * 1.5), *rest]

    monkeypatch.setattr(a3, helper, changed)
    assert a3.build_tables(folder, rows(), BASE, table_format=a3.FORMAT_1).sha256 == t1.sha256
    assert a3.recheck(folder, rows(), BASE) == ["the tables changed since A3 answered"]


def test_the_strict_front_marks_counts_and_ranges_only_the_strict_points(tmp_path):
    folder = write_front(tmp_path / "strict", STRICT_POINTS)
    t = a3.build_tables(folder, rows(), BASE)
    t1 = a3.build_tables(folder, rows(), BASE, table_format=a3.FORMAT_1)
    assert t.front_ids == (21, 22, 23, 24, 25, 26, 27)
    assert [(c.key, c.value, c.is_id) for c in t.cells if c.table == "strict_front"] == [
        ("ids.0", 21, True), ("ids.1", 22, True), ("ids.2", 24, True), ("ids.3", 25, True)]
    assert {k: f["strict"] for k, f in t.flags.items()} == {
        "21": True, "22": True, "23": False, "24": True, "25": True, "26": False, "27": False}
    assert all("strict" not in f for f in t1.flags.values())
    assert t.cell("counts", "strict_front_points").value == 4
    assert {c.key: c.value for c in t.cells if c.table == "ranges_strict"} == pytest.approx({
        "capex_MUSD.min": 10.0, "capex_MUSD.max": 18.0, "capex_MUSD.span": 8.0,
        "capex_MUSD.span_pct_of_min": 80.0,
        "opex_MUSD_y.min": 4.0, "opex_MUSD_y.max": 6.0, "opex_MUSD_y.span": 2.0,
        "opex_MUSD_y.span_pct_of_min": 50.0,
        "co2e_kg_t.min": 250.0, "co2e_kg_t.max": 300.0, "co2e_kg_t.span": 50.0,
        "co2e_kg_t.span_pct_of_min": 20.0,
        "energy_GJ_t.min": 4.0, "energy_GJ_t.max": 5.0, "energy_GJ_t.span": 1.0,
        "energy_GJ_t.span_pct_of_min": 25.0,
        "purity.min": 0.95, "purity.max": 0.97, "purity.span": 0.02,
        "purity.span_pct_of_min": 2.0 / 0.95,
        "tac_MUSD_y.min": 5.8, "tac_MUSD_y.max": 7.0, "tac_MUSD_y.span": 1.2,
        "tac_MUSD_y.span_pct_of_min": 120.0 / 5.8,
    })
    # the table 'ranges' keeps its keys and values: it spans every verified point, 27 included
    assert [(c.key, c.value) for c in t.cells if c.table == "ranges"] == [
        (c.key, c.value) for c in t1.cells if c.table == "ranges"]
    assert t.cell("ranges", "capex_MUSD.min").value == 9.0
    assert t.cell("ranges", "purity.min").value == 0.90


@pytest.mark.parametrize("extra", [[], MORE_STEP_POINTS], ids=["six points", "three more"])
def test_the_carbon_steps_follow_the_lower_convex_hull(tmp_path, extra):
    t = a3.build_tables(write_front(tmp_path / "steps", STEP_POINTS + extra), rows(), BASE)
    start = t.cell("carbon_steps", "start_eval_id")
    assert start.value == 32 and start.is_id  # 31 ties it at more CO2e; 39 has no CO2e
    steps = steps_of(t)
    assert [v for step in steps for v in step] == pytest.approx([v for step in STEPS for v in step])
    assert all(c.is_id == c.key.endswith("eval_id") for c in t.cells if c.table == "carbon_steps")
    assert t.cell("counts", "carbon_steps").value == 2
    ends = {step[0] for step in steps} | {step[1] for step in steps}
    assert 33 not in ends and 35 not in ends  # collinear, and above the hull
    prices = [step[2] for step in steps]
    assert prices[0] < prices[1]  # the prices rise
    assert prices[0] == t.cell("front", "34.implied_carbon_price_USD_tCO2e").value  # F1's own
    assert NO_STEP.strip() not in a3.build_user_prompt(t)


def test_with_no_step_there_is_no_step_cell_and_no_count_and_the_prompt_says_so(tmp_path):
    points = [fpoint(41, 10.0, 5.0, 300.0, 100.0), fpoint(42, 12.0, 4.0, 350.0, 120.0)]
    t = a3.build_tables(write_front(tmp_path / "flat", points), rows(), BASE)
    assert [(c.key, c.value) for c in t.cells if c.table == "carbon_steps"] == [("start_eval_id", 41)]
    assert t.cell("counts", "carbon_steps") is None
    lines = a3.build_user_prompt(t).split("\n")
    assert lines[5:8] == [SPEARMAN_LINE, STRICT_LINE, STEPS_LINE + NO_STEP]


def test_a_switch_price_or_a_strict_span_passes_the_number_check_and_a_made_up_price_fails(tmp_path):
    steps = write_front(tmp_path / "steps", STEP_POINTS)
    strict = write_front(tmp_path / "strict", STRICT_POINTS)
    price = [{"table": "carbon_steps", "key": "1.switch_price_USD_tCO2e", "value": 625.0}]
    span = [{"table": "ranges_strict", "key": "capex_MUSD.span", "value": 8.0},
            {"table": "ranges_strict", "key": "capex_MUSD.span_pct_of_min", "value": 80.0}]
    for folder, text, cites in (
        (steps, "Above 625 USD/tCO2e the cheapest design moves from point 34 to point 36.", price),
        (strict, "On the strict points CapEx spans 8 MUSD, 80 percent of its minimum.", span),
    ):
        assert a3.text_problems(text, a3.build_tables(folder, rows(), BASE), "x", cites) == []
        # format 1's tables hold no such cell, so the same text and cites fail there
        t1 = a3.build_tables(folder, rows(), BASE, table_format=a3.FORMAT_1)
        assert all(t1.cell(c["table"], c["key"]) is None for c in cites)
        assert a3.text_problems(text, t1, "x", cites)
    t = a3.build_tables(steps, rows(), BASE)
    made_up = "Above 777 USD/tCO2e the cheapest design moves from point 34 to point 36."
    assert a3.text_problems(made_up, t, "x", price) == [
        "x: the number 777 is the value of no cell that it cites: write the value as the cited cell "
        "gives it, or cite its cell; an order or a count may be written in words ('the first step', "
        "'three points')"]
    answer = {"tradeoffs": [{"text": made_up, "cites": [
        {"table": "carbon_steps", "key": "1.switch_price_USD_tCO2e", "value": 777.0}]}],
        "relations": [], "recommended_eval_id": 36, "reason": "Point 36 has the least CO2e."}
    _, problems = a3.check_answer(answer, t)
    assert "trade-off 1: carbon_steps/1.switch_price_USD_tCO2e is 625 in the tables, not 777" in problems


def test_the_format_2_fallback_cites_the_strict_ranges_and_the_steps_and_passes_the_check(tmp_path):
    folder = write_front(tmp_path / "steps", STEP_POINTS, recommended_ids=[34])
    t = a3.build_tables(folder, rows(), BASE)
    answer = a3.fallback_answer(t)
    assert answer["recommended_eval_id"] == 34
    assert {c["table"] for item in answer["tradeoffs"] for c in item["cites"]} == {
        "ranges_strict", "carbon_steps"}
    texts = [item["text"] for item in answer["tradeoffs"]]
    assert texts[0] == "On the strict points of the verified front, capex_MUSD runs from 10 to 15."
    assert texts[-1] == (
        "Along the lower convex hull of TAC per tonne against CO2e per tonne, the cheapest design "
        "changes from point 32 to point 34 at a carbon price of 375 USD/tCO2e; then from point 34 "
        "to point 36 at a carbon price of 625 USD/tCO2e."
    )
    assert a3.check_answer(answer, t)[1] == []
    # on format 1's tables the fallback is today's, and it passes the check there too
    t1 = a3.build_tables(folder, rows(), BASE, table_format=a3.FORMAT_1)
    old = a3.fallback_answer(t1)
    assert {c["table"] for item in old["tradeoffs"] for c in item["cites"]} == {"ranges"}
    assert old["tradeoffs"][0]["text"] == "On the verified front, capex_MUSD runs from 10 to 15."
    assert a3.check_answer(old, t1)[1] == []


def test_the_format_2_prompt_holds_the_new_flags_line_and_the_two_lines_word_for_word(folder):
    t = a3.build_tables(folder, rows(), BASE)
    lines = a3.build_user_prompt(t).split("\n")
    assert lines[2] == FLAGS_LINE_2
    flags = json.loads(lines[3])
    assert list(flags["14"].items()) == [
        ("knee", False), ("tac_minimal", False), ("at_limit", ["T_max"]), ("strict", True)]
    assert lines[5:8] == [SPEARMAN_LINE, STRICT_LINE, STEPS_LINE]
    assert "\n".join(lines[8:-1]) == json.dumps(t.as_prompt(), ensure_ascii=False, indent=1)
    assert lines[-1] == LAST_LINE
    # the system prompt of amendment 98, 98.3, item 4 (its rule lines word for word below; at
    # 2ee713c the SHA-256 was 758bf7d34650be4790e16674efd404aaacede42cca92f131cb16bf0f6649cf42)
    assert hashlib.sha256(a3.SYSTEM_PROMPT.encode("utf-8")).hexdigest() == (
        "3dd75eef236afb0783a46b8795c3d6bb28f0ff5dfa867b21bf91a151f8b6e2ca"
    )


# -- each written number tied to a cell that the same statement cites (amendment 98, 98.3, item 4) --

WORDS_ROUTE = "; an order or a count may be written in words ('the first step', 'three points')"
"""Point 2 of 111.6 (B-S2's qualifier): the words route is offered for an order or a count only,
never for a value, which no check reads when it is written in words (a stated limit of 103.3)."""
NOT_CITED = (
    "is the value of no cell that it cites: write the value as the cited cell gives it, or cite its cell"
    + WORDS_ROUTE
)
NONE_CITED = (
    "is the value of no cell that it cites, and it cites none: write values only in a trade-off "
    "statement that cites their cells" + WORDS_ROUTE
)
"""Case (c) of amendment 103, 103.3, item 5, with point 2 of 111.6: any other number, in a text
that cites cells or in one that cites none (the reason)."""


def bare_id(where: str, written: str, cited: bool = False) -> str:
    """Case (a) of amendment 103, 103.3, item 5: a bare integer that is an eval id of the front."""
    number = written.replace(",", "")
    fix = "write it as the cited cell gives it, or cite its cell" if cited else (
        "write it only in a trade-off statement that cites its cell")
    return (f"{where}: the number {written} is written bare, and {number} is an eval id of the front: "
            f"write an eval id as 'point {number}', with the word right before it; if {written} is a "
            f"value, not an id, {fix}")


def count_as_id(where: str, written: str, word: str, front: str, cited: bool = False) -> str:
    """Case (b) of amendment 103, 103.3, item 5, with point 1 of 111.6: an integer right after a
    plural id word that is no eval id of the front. The id clause comes first; the count clause
    is conditional."""
    lower = word.lower()
    order = f"('{written} {lower}', not '{lower} {written}')"
    route = (f"cite its cell and write it before the word {order}" if cited
             else f"write it in a trade-off statement that cites its cell, before the word {order}")
    return (f"{where}: the number {written} right after '{word}' is read as an eval id, and it is not "
            f"one of the front's ({front}): an eval id must be one of the front's; if {written} is a "
            f"count, write it in words, or {route}")
RULE_LINES = (
    "- Each trade-off statement cites the cells it rests on: table, key and the value as the table "
    "gives it. Every number you write in a statement, counts included, must be the value of a cell "
    "that the same statement cites (you may round it, keeping fewer digits); write any other number "
    'in words ("the first step"). Do no arithmetic of your own: a difference or a percentage may be '
    "written only when the tables hold it.",
    '- Write an eval id as "point N", and several as "points N and M" or "points N, M and K", never '
    "as a range; write every eval id so, and only eval ids of front points.",
    '- The reason cites no cell: write no number in it except eval ids written as "point N".',
)
"""The system prompt's new rule lines word for word, as the note of B-S2 gives them for the
prompt audit."""


def test_a_number_must_be_the_value_of_a_cell_that_the_same_statement_cites(folder):
    t = a3.build_tables(folder, rows(), BASE)
    point_13 = [{"table": "front", "key": "13.capex_MUSD", "value": 15.0}]
    # 12.35 is point 12's CapEx, a value of the tables; this statement cites point 13's
    assert a3.text_problems("Point 13 costs 12.35 MUSD.", t, "x", point_13) == [
        f"x: the number 12.35 {NOT_CITED}"]
    assert a3.text_problems("Point 13 costs 15 MUSD.", t, "x", point_13) == []
    # a value that another statement of the same answer cites does not count
    answer = good()
    answer["tradeoffs"][1]["text"] += " Across the front CapEx starts at 10 MUSD."
    assert a3.check_answer(answer, t)[1] == [f"trade-off 2: the number 10 {NOT_CITED}"]
    assert a3.check_answer(good(), t)[1] == []


@pytest.mark.parametrize(
    "text",
    ["Point 12 is the knee.", "eval 12 is the knee.", "Eval id 12", "eval_id 12", "the id 12",
     "point #12", "Points 11 and 12 are cheap.", "points 11, 12 and 13", "points 11, 12, and 14",
     "points 11, 12 or 13", "eval ids 11 or 14", "point 14 has CO2e at its limit",
     "from point 11 to point 14"],
)
def test_an_id_written_as_a_points_id_needs_no_cite(folder, text):
    assert a3.text_problems(text, a3.build_tables(folder, rows(), BASE), "x") == []


FRONT_IDS = "11, 12, 13, 14"
NOT_ON_FRONT = f"is not a verified point of the front ({FRONT_IDS})"
"""An id written after a singular id word, or as a later item of a list, that is no eval id of
the front: this message is not changed by amendment 103, 103.3, item 5."""


@pytest.mark.parametrize(
    "text, problems",
    [
        ("A payback of 12 years.", [bare_id("x", "12")]),  # 12 is a point's id
        ("Choose 12 over 11.", [bare_id("x", "12"), bare_id("x", "11")]),
        ("Point 12 and 13 are cheap.", [bare_id("x", "13")]),  # one point: no list
        ("For points 11 and 12, 14 MUSD more buys nothing.", [bare_id("x", "14")]),
        ("At points 11, 12, 14 MUSD more buys nothing.",  # no "and" or "or": no list
         [bare_id("x", "12"), bare_id("x", "14")]),
        ("points 11 to 14", [bare_id("x", "14")]),  # a range is no list
        ("#12 is the knee", [bare_id("x", "12")]),
        ("Points 11 and 12.5", [f"x: the number 12.5 {NONE_CITED}"]),
        ("Points 11 and 15 have the lowest OpEx.", [f"x: point 15 {NOT_ON_FRONT}"]),
        ("Points 11 and 2 more.", [f"x: point 2 {NOT_ON_FRONT}"]),
        ("point 15 is not verified.", [f"x: point 15 {NOT_ON_FRONT}"]),
        ("eval 99", [f"x: point 99 {NOT_ON_FRONT}"]),
        # an integer right after a plural id word that is no id of the front (the skeptic's case)
        ("Of the front points 3 are strict.", [count_as_id("x", "3", "points", FRONT_IDS)]),
        ("Points 15 and 11 have the lowest OpEx.", [count_as_id("x", "15", "Points", FRONT_IDS)]),
        ("eval ids 2", [count_as_id("x", "2", "eval ids", FRONT_IDS)]),
    ],
)
def test_an_integer_counts_as_an_id_only_where_it_is_written_as_a_points_id(folder, text, problems):
    assert a3.text_problems(text, a3.build_tables(folder, rows(), BASE), "x") == problems


def test_the_message_on_a_refusal_names_the_fix_by_case(folder):
    """Amendment 103, 103.3, item 5, in a statement that cites cells: (a) a bare integer that is
    an eval id of the front; (b) an integer right after a plural id word that is no eval id of
    the front; (c) any other number. Only the messages change: each refused number still gives
    one problem, and an accepted text stays accepted."""
    t = a3.build_tables(folder, rows(), BASE)
    cites = [{"table": "front", "key": "12.capex_MUSD", "value": 12.3456}]
    assert a3.text_problems("Point 12 costs 12.35 MUSD, less than 11.", t, "x", cites) == [
        bare_id("x", "11", cited=True)]
    assert a3.text_problems("Of the front points 3 are strict.", t, "x", cites) == [
        count_as_id("x", "3", "points", FRONT_IDS, cited=True)]
    assert a3.text_problems("CapEx falls by 37 percent.", t, "x", cites) == [f"x: the number 37 {NOT_CITED}"]
    assert a3.text_problems("Point 12 costs 12.35 MUSD.", t, "x", cites) == []


def test_an_id_cell_stands_for_no_number_written_bare(tmp_path):
    folder = write_front(tmp_path / "ids", [fpoint(180, 14.2, 5.0, 300.0, 100.0),
                                            fpoint(181, 15.5, 4.0, 290.0, 101.0)],
                         recommended_ids=[180])
    t = a3.build_tables(folder, rows(), BASE)
    chosen = [{"table": "selection", "key": "recommended_ids.0", "value": 180}]
    assert a3.text_problems("The selection recommends point 180.", t, "x", chosen) == []
    for written in ("180", "181"):  # 181 also lies within 1 % of 180
        assert a3.text_problems(f"The selection recommends {written}.", t, "x", chosen) == [
            bare_id("x", written, cited=True)]
    # the order's case: the CapEx written beside point 180 is point 181's
    own = [{"table": "front", "key": "180.capex_MUSD", "value": 14.2}]
    assert a3.text_problems("Point 180 costs 15.5 MUSD.", t, "x", own) == [
        f"x: the number 15.5 {NOT_CITED}"]
    assert a3.text_problems("Point 180 costs 14.2 MUSD.", t, "x", own) == []
    # a step's ids, cited, let no price through that equals one of them
    steps = a3.build_tables(write_front(tmp_path / "steps", STEP_POINTS), rows(), BASE)
    step = [{"table": "carbon_steps", "key": f"0.{name}", "value": value}
            for name, value in (("from_eval_id", 32), ("to_eval_id", 34), ("switch_price_USD_tCO2e", 375.0))]
    for price, problems in (("375", []), ("34", [bare_id("x", "34", cited=True)])):
        text = f"The cheapest design changes from point 32 to point 34 at {price} USD/tCO2e."
        assert a3.text_problems(text, steps, "x", step) == problems


def test_a_number_written_from_its_decimal_point_is_checked_too(tmp_path):
    t = a3.build_tables(write_front(tmp_path / "strict", STRICT_POINTS), rows(), BASE)
    span = [{"table": "ranges_strict", "key": "purity.span", "value": 0.02}]
    assert a3.numbers_in("purity spans .02") == []  # the reviewer's import is unchanged
    assert a3.text_problems("On the strict points purity spans .02.", t, "x", span) == []
    assert a3.text_problems("On the strict points purity spans .03 or -.85.", t, "x", span) == [
        f"x: the number .03 {NOT_CITED}", f"x: the number -.85 {NOT_CITED}"]


def test_an_id_above_999_may_be_written_with_a_thousands_comma(tmp_path):
    folder = write_front(tmp_path / "big", [fpoint(1095, 14.2, 5.0, 300.0, 100.0),
                                            fpoint(1080, 15.5, 4.0, 290.0, 101.0)])
    t = a3.build_tables(folder, rows(), BASE)
    for text in ("point 1,095 is the knee", "points 1,080 and 1,095", "point 1095"):
        assert a3.text_problems(text, t, "x") == []
    assert a3.text_problems("point 1,096", t, "x") == [
        "x: point 1,096 is not a verified point of the front (1095, 1080)"]


@pytest.mark.parametrize(
    "reason, problems",
    [
        ("Point 12 is the knee among the 4 verified points.", [f"reason: the number 4 {NONE_CITED}"]),
        ("Point 12 is the knee; it costs 12.35 MUSD.", [f"reason: the number 12.35 {NONE_CITED}"]),
        ("Choose 12 over 11.", [bare_id("reason", "12"), bare_id("reason", "11")]),
        ("Of the front points 3 are strict.", [count_as_id("reason", "3", "points", FRONT_IDS)]),
    ],
)
def test_the_reason_cites_no_cell_so_it_writes_no_number_but_ids(folder, reason, problems):
    t = a3.build_tables(folder, rows(), BASE)
    assert a3.check_answer({**good(), "reason": reason}, t)[1] == problems
    ids_only = {**good(), "reason": "Point 12 is the knee; point 11 is TAC-minimal."}
    assert a3.check_answer(ids_only, t)[1] == []


def test_the_reasons_message_on_a_count_after_an_id_word_word_for_word(folder):
    """111.6, point 1, in a text that cites no cell (the reason), pinned as a literal and not
    through count_as_id, which builds its text as the code does."""
    t = a3.build_tables(folder, rows(), BASE)
    assert a3.check_answer({**good(), "reason": "Of the front points 3 are strict."}, t)[1] == [
        "reason: the number 3 right after 'points' is read as an eval id, and it is not one of the "
        "front's (11, 12, 13, 14): an eval id must be one of the front's; if 3 is a count, write it "
        "in words, or write it in a trade-off statement that cites its cell, before the word "
        "('3 points', not 'points 3')"
    ]


def test_the_record_checks_recheck_applies_the_tie_to_a_stored_answer(folder):
    run(folder, good())
    path = folder / a3.OUTPUT_JSON
    record = json.loads(path.read_text(encoding="utf-8"))
    record["answer"]["reason"] = "Point 12 is the knee among the 4 verified points."
    path.write_text(json.dumps(record), encoding="utf-8")
    assert a3.recheck(folder, rows(), BASE) == [f"reason: the number 4 {NONE_CITED}"]


def test_the_system_prompt_states_the_tie_word_for_word():
    lines = a3.SYSTEM_PROMPT.split("\n")
    assert [line for line in RULE_LINES if line not in lines] == []
    assert not any("in any text" in line for line in lines)  # the rule of 2ee713c is gone
