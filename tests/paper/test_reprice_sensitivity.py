"""Stand-in tests of the offline reprice check (tools/paper/reprice_sensitivity.py).

Made-up rows only. No HYSYS, no model call.
"""

from __future__ import annotations

import csv

import numpy as np
import pytest

from tools.paper import load_run as lr
from tools.paper import reprice_sensitivity as rp

from . import standin_run as s


def _rows(path):
    with open(path, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def test_a_run_is_repriced_and_every_output_is_written(tmp_path, capsys):
    folder = s.write_run(tmp_path, "cs_engine_1")
    out = tmp_path / "reprice"
    assert rp.main([str(folder), "--out", str(out)]) == 0
    for name in ("reprice_points.csv", "reprice_one_at_a_time.csv", "reprice_classes.csv",
                 "reprice_report.md", "reprice_manifest.json"):
        assert (out / name).is_file()
    t = lr.load_run(folder)
    points = _rows(out / "reprice_points.csv")
    assert {int(p["eval_id"]) for p in points} == {p["eval_id"] for p in t.front}
    for p in points:
        assert p["nominal_nondominated"] == "True"  # the stand-in's front is the plain front
        for key in ("share_stays_among_feasible_rows", "share_stays_among_front"):
            assert 0.0 <= float(p[key]) <= 1.0
        assert float(p["share_stays_among_front"]) >= float(p["share_stays_among_feasible_rows"])
        # the shares of the made-up items: PU-A at the curve's edge, CO-A/reb as two units
        row = t.rows[int(p["eval_id"])]
        x = row["x"]
        bare = s.bare_module(x["u"], x["v"])
        total = sum(bare.values())
        assert float(p["edge_share"]) == pytest.approx(bare["PU-A"] / total)
        assert float(p["parallel_share"]) == pytest.approx(bare["CO-A/reb"] / total)
        assert float(p["edge_or_parallel_share"]) == pytest.approx((bare["PU-A"] + bare["CO-A/reb"]) / total)
    single = _rows(out / "reprice_one_at_a_time.csv")
    assert len(single) == 4 * 2 * len(points)  # four classes, two factors
    assert {float(r["factor"]) for r in single} == {rp.LOW, rp.HIGH}
    report = (out / "reprice_report.md").read_text(encoding="utf-8")
    assert "CapEx, study estimate" in report and "1000 draws" in report
    assert "# The delivered epsilon-front under a repriced CapEx, study estimate" in report  # amendment 162, 162.3
    assert "stays in" in capsys.readouterr().out


def test_the_draws_are_fixed_by_the_seed(tmp_path):
    folder = s.write_run(tmp_path, "cs_engine_1")
    t = lr.load_run(folder)
    a = rp.reprice(t, draws=200, seed=7)
    b = rp.reprice(t, draws=200, seed=7)
    assert a.points == b.points
    c = rp.reprice(t, draws=200, seed=8)
    assert [p["capex_p05_MUSD"] for p in c.points] != [p["capex_p05_MUSD"] for p in a.points]


def _candidate(eval_id, by_class, opex, co2e, factor=1.0, edge=0.0):
    bare = sum(by_class.values())
    return rp.Candidate(eval_id, factor * bare, opex, co2e, factor, by_class, edge, 0.0, edge, bare)


def test_one_class_at_a_time_against_a_hand_example():
    # A is cheaper than B on the nominal prices and equal in OpEx and CO2e; its only
    # class X at x1.4 makes it dearer than B (class Y), so B then dominates A.
    cands = [_candidate(1, {"X": 1.00}, 1.0, 1.0), _candidate(2, {"Y": 1.05}, 1.0, 1.0)]
    classes = ["X", "Y"]
    matrix = np.array([[c.by_class.get(k, 0.0) for k in classes] for c in cands])
    factors = np.array([c.factor for c in cands])
    opex = np.array([c.opex for c in cands])
    co2e = np.array([c.co2e for c in cands])
    everyone = np.ones(2, dtype=bool)
    for scale_x, expected in ((1.0, True), (rp.LOW, True), (rp.HIGH, False)):
        capex = rp.repriced(matrix, factors, np.array([[scale_x, 1.0]]))
        assert bool(rp.stays(capex, opex, co2e, 0, everyone)[0]) is expected
    # random draws: A stays when 1.00 x sX <= 1.05 x sY; compare with the exact probability
    rng = np.random.default_rng(3)
    scales = rng.uniform(rp.LOW, rp.HIGH, size=(40000, 2))
    share = rp.stays(rp.repriced(matrix, factors, scales), opex, co2e, 0, everyone).mean()
    grid = np.linspace(rp.LOW, rp.HIGH, 2001)
    sx, sy = np.meshgrid(grid, grid)
    exact = (sx <= 1.05 * sy).mean()
    assert share == pytest.approx(exact, abs=0.01)


def test_a_point_better_in_another_objective_is_not_dominated_by_a_cheaper_one():
    cands = [_candidate(1, {"X": 1.0}, 1.0, 1.0), _candidate(2, {"X": 0.5}, 2.0, 1.0)]
    matrix = np.array([[1.0], [0.5]])
    capex = rp.repriced(matrix, np.ones(2), np.array([[1.4]]))
    opex = np.array([1.0, 2.0])
    co2e = np.array([1.0, 1.0])
    assert rp.stays(capex, opex, co2e, 0, np.ones(2, dtype=bool))[0]
    assert rp.stays(capex, opex, co2e, 1, np.ones(2, dtype=bool))[0]
    assert len(cands) == 2


def test_runs_without_a_front_or_with_bad_settings_are_refused(tmp_path):
    random = s.write_run(tmp_path, "cs_random_1", arm="random")
    assert rp.main([str(random), "--out", str(tmp_path / "r1")]) == 2
    engine = s.write_run(tmp_path, "cs_engine_1")
    assert rp.main([str(engine), "--out", str(engine / "inside")]) == 2
    assert rp.main([str(engine), "--out", str(tmp_path / "r2"), "--low", "1.2"]) == 2
    with pytest.raises(rp.RepriceError):
        rp.reprice(lr.load_run(engine), draws=0)


def test_a_front_file_that_the_run_does_not_vouch_for_is_not_repriced(tmp_path):
    """Amendment 165, 165.6, item 2: the reprice report shows no point of a
    ``pareto_front.json`` that the summary does not vouch for; the refusal says why."""
    folder = s.without_delivery(s.write_run(tmp_path, "cs_engine_9"))
    with pytest.raises(rp.RepriceError, match="pareto_front.json stands in the folder and is not read"):
        rp.reprice(lr.load_run(folder))


def test_a_front_point_without_items_is_named_not_repriced(tmp_path):
    folder = s.write_run(tmp_path, "cs_engine_1")
    t = lr.load_run(folder)
    victim = t.front[0]["eval_id"]
    t.rows[victim]["e2_breakdown"]["capex_screening_items"] = {}
    result = rp.reprice(t, draws=50)
    assert victim not in {p["eval_id"] for p in result.points}
    assert any(f"front point {victim}" in n for n in result.notes)


def test_a_point_dominated_at_the_stored_prices_is_not_counted_as_leaving(tmp_path):
    # review finding 10: make one front point dominated at the stored prices by moving
    # a feasible search row below it in every objective, then reprice
    folder = s.write_run(tmp_path, "cs_engine_1")
    t = lr.load_run(folder)
    victim = t.front[0]["eval_id"]
    v = next(e for e in t.evaluations if e["eval_id"] == victim)
    other = next(
        e for e in t.search_evaluations()
        if e["converged"] and e["feasible"] and e["eval_id"] not in {p["eval_id"] for p in t.front}
    )
    factor = v["capex_MUSD"] / sum(i["bare_module_MUSD"] for i in lr.item_lines(t.rows[victim]))
    other_row = t.rows[other["eval_id"]]
    other_row["e2_breakdown"]["capex_screening_items"] = {
        k: {**item, "bare_module_MUSD": item["bare_module_MUSD"] * 0.5}
        for k, item in t.rows[victim]["e2_breakdown"]["capex_screening_items"].items()
    }
    other["capex_MUSD"] = factor * 0.5 * sum(i["bare_module_MUSD"] for i in lr.item_lines(t.rows[victim]))
    other_row["metrics"]["capex_MUSD"] = other["capex_MUSD"]
    other["opex_MUSD_y"], other["co2e_kg_t"] = v["opex_MUSD_y"] - 0.01, v["co2e_kg_t"] - 0.01
    result = rp.reprice(t, draws=50)
    point = next(p for p in result.points if p["eval_id"] == victim)
    assert point["nominal_nondominated"] is False
    assert any(f"front point {victim} is dominated at the stored prices" in n for n in result.notes)
    leaving = sum(c["front_points_leaving_at_low"] + c["front_points_leaving_at_high"] for c in result.class_rows)
    victim_rows = [r for r in result.one_at_a_time if r["eval_id"] == victim]
    assert all(not r["stays_among_feasible_rows"] for r in victim_rows)  # dominated at every factor
    counted = sum(
        1 for r in result.one_at_a_time
        if r["nominal_nondominated"] and not r["stays_among_feasible_rows"]
    )
    assert leaving == counted  # the victim is never counted as leaving
