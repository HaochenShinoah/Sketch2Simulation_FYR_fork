"""Decision 11's post-run reporting from measured, authenticated analytic ledgers."""

from __future__ import annotations

import copy
import math
from dataclasses import dataclass, replace
from fractions import Fraction
from itertools import permutations

import numpy as np
import pytest

from sketch2sim.optim.engine.harness import provenance
from sketch2sim.optim.engine.harness.multiobjective import BRANIN_CURRIN, VEHICLE_SAFETY
from sketch2sim.optim.engine.harness.nsga2 import run_nsga2
from sketch2sim.optim.engine.harness.results import (
    BenchmarkRun,
    compare_multiobjective,
    hypervolume_curve,
    multi_objective_hypervolume,
    pooled_reference,
)
from sketch2sim.optim.engine.space import Candidate, ObjectiveSpec, SearchSpec

from .fake_hysys import no_real_hysys  # noqa: F401 (autouse guard)


@dataclass(frozen=True)
class _Problem:
    directions: tuple[str, ...] = ("min", "min")
    units: tuple[str, ...] = ("u", "v")
    ids: tuple[str, ...] = ("f1", "f2")
    name: str = "synthetic"
    bound: float = 1.0

    @property
    def objective_units(self):
        return dict(zip(self.ids, self.units, strict=True))

    def evaluate(self, x):
        raise AssertionError("the reporting fixture cannot solve a point")

    def spec(self):
        return SearchSpec(
            (Candidate("x", 0.0, self.bound, 0.0),),
            tuple(
                ObjectiveSpec(i, d)
                for i, d in zip(self.ids, self.directions, strict=True)
            ),
            ("g",),
            required_slacks=("g", "outlet"),
        )


@pytest.fixture
def analytical_inputs(monkeypatch):
    # The arithmetic fixtures do not execute a solver. An isolated code identity
    # makes their manifests independent of other writers in the shared checkout.
    monkeypatch.setattr(provenance, "_sources", lambda: ({"test": "a" * 64}, {}))
    monkeypatch.setattr(provenance, "_versions", lambda: {"synthetic": "1"})


def _row(n, values, origin=None, *, x=0.0, slack=1.0):
    origin = origin or ("base" if n == 1 else "init")
    slacks = {"g": slack, "outlet": slack}
    return {
        "eval_id": n,
        "x": {"x": x},
        "origin": origin,
        "gate": {"status": "ok", "slacks": slacks, "scaled_slacks": slacks.copy()},
        "metrics": {f"f{i}": value for i, value in enumerate(values, 1)},
    }


def _seal(
    rows,
    *,
    arm="plain",
    seed=0,
    problem=None,
    budget=30,
    prefix=True,
    complete=True,
    **settings,
):
    with provenance.begin_harness_run(
        problem or _Problem(),
        arm=arm,
        seed=seed,
        settings={"solve_budget": budget, **settings},
    ) as execution:
        design_ids = [
            r["eval_id"] for r in rows if r["origin"] in ("base", "screening", "init")
        ]
        details = (
            {"design_prefix_end_eval_id": design_ids[-1]}
            if prefix and design_ids
            else {}
        )
        for row in rows:
            execution.observe(row)
        rows, _, record = execution.finish(rows, {}, details, complete=complete)
    return BenchmarkRun(record, rows, prefix)


def _roster(runs):
    provs = [run.run_record["provenance"] for run in runs]
    return {(p["arm"], p["seed"]): p["input_sha256"] for p in provs}


def _report(*runs, budget=30, published=None, expected=None):
    return compare_multiobjective(
        runs,
        expected=_roster(runs) if expected is None else expected,
        budget=budget,
        published_reference=published,
    )


def _receipt(run, position):
    p = run.run_record["provenance"]
    return {
        "source_run_id": p["source_run_id"],
        "input_sha256": p["input_sha256"],
        "eval_id": run.rows[position]["eval_id"],
    }


def _borrow(run, count):
    rows = copy.deepcopy(run.rows[:count])
    for position, row in enumerate(rows):
        row["observation_source"] = _receipt(run, position)
    return rows


def test_2d_signed_axes_physical_range_paid_counts_and_separate_published_curve(
    analytical_inputs,
):
    problem = _Problem(directions=("min", "max"))
    rows = [
        _row(1, (2, 8)),
        _row(2, (-100, 100), "eps_pair"),
        _row(3, (5, 10), "screening"),
        _row(4, (3, 11), "densify"),
        _row(5, (999, 1000), "densify"),
    ]
    rows[4]["gate"] = {"status": "failed", "slacks": None, "scaled_slacks": None}
    report = _report(_seal(rows, problem=problem), published={"f2": 7, "f1": 6})
    assert report["reference"]["values"] == pytest.approx({"f1": 5.3, "f2": 7.8})
    assert report["reference"]["rule"] == "converged"
    assert [p["eval_id"] for p in report["reference_sources"]] == [1, 3]
    curve = report["runs"][0]
    assert curve["paid_eval_ids"] == [1, 3, 4, 5]
    assert curve["pooled_hv"] == pytest.approx([0.66, 1.26, 7.56, 7.56])
    assert curve["published_hv"] == pytest.approx([4, 6, 13, 13])
    assert report["common_paid_evaluations"] == 4
    assert not report["budget_reached_by_all"]
    assert report["objectives"] == [
        {"id": "f1", "direction": "min", "unit": "u"},
        {"id": "f2", "direction": "max", "unit": "v"},
    ]


def test_3d_cuboid_union_and_mixed_units(analytical_inputs):
    problem = _Problem(("min", "max", "min"), ("u", "v", "w"), ("f1", "f2", "f3"))
    rows = [_row(1, (2, 8, 3)), _row(2, (5, 10, 1))]
    report = _report(_seal(rows, problem=problem))
    assert report["reference"]["values"] == pytest.approx(
        {"f1": 5.3, "f2": 7.8, "f3": 3.2}
    )
    assert report["runs"][0]["pooled_hv"] == pytest.approx([0.132, 1.572])
    assert report["runs"][0]["published_hv"] is None


def test_nine_shared_design_observations_do_not_trigger_the_ten_feasible_rule(
    analytical_inputs,
):
    paid = [_row(i, (i, i)) for i in range(1, 10)] + [_row(10, (100, 100), slack=-1)]
    source = _seal(paid)
    b = _seal(_borrow(source, 9), arm="partition")
    c = _seal(_borrow(source, 9), arm="other", seed=4)
    report = _report(b, c, source)
    assert report["reference"] == {
        "values": {"f1": 109.9, "f2": 109.9},
        "rule": "converged",
        "n_rows": 10,
    }
    assert {s["arm"] for s in report["reference_sources"]} == {"plain"}
    assert report["common_paid_evaluations"] == 9

    # Another genuinely paid observation has identical coordinates AND outcomes.
    # Its different execution counts even though both local IDs are 1.
    d = _seal([copy.deepcopy(paid[0])], arm="plain", seed=1)
    with_ten = _report(source, b, c, d)
    assert with_ten["reference"] == {
        "values": {"f1": 9.8, "f2": 9.8},
        "rule": "feasible",
        "n_rows": 10,
    }
    assert len({s["source_run_id"] for s in with_ten["reference_sources"]}) == 2


@pytest.mark.parametrize(
    "change",
    ["metric", "coordinate", "slack", "input", "source", "repeat", "source_late"],
)
def test_alias_conflict_is_rejected(analytical_inputs, change):
    source_rows = [_row(1, (1, 1)), _row(2, (2, 2))]
    if change == "source_late":
        source_rows[1]["origin"] = "densify"
    source = _seal(source_rows)
    borrowed = _borrow(source, 2)
    if change == "metric":
        borrowed[1]["metrics"]["f1"] = 4
    if change == "coordinate":
        borrowed[1]["x"]["x"] = 0.5
    if change == "slack":
        borrowed[1]["gate"]["scaled_slacks"]["outlet"] = 2
    if change == "input":
        borrowed[1]["observation_source"]["input_sha256"] = "3" * 64
    if change == "source":
        borrowed[1]["observation_source"]["source_run_id"] = "4" * 32
    if change == "repeat":
        borrowed[1]["observation_source"] = borrowed[0]["observation_source"].copy()
    if change == "source_late":
        borrowed[1]["origin"] = "init"
    b = _seal(borrowed, arm="partition")
    with pytest.raises(ValueError, match="shared|twice"):
        _report(source, b)


@pytest.mark.parametrize(
    "damaged",
    ["both", "raw", "scaled", "raw_negative", "bad_scaled", "null", "optional"],
)
def test_required_raw_and_scaled_outlet_controls_feasible_threshold(
    analytical_inputs, damaged
):
    rows = [_row(i, (i, i)) for i in range(1, 11)]
    gate = rows[-1]["gate"]
    if damaged in ("raw", "both"):
        del gate["slacks"]["outlet"]
    if damaged in ("scaled", "both"):
        del gate["scaled_slacks"]["outlet"]
    if damaged == "raw_negative":
        gate["slacks"]["outlet"] = -1e-320
        gate["scaled_slacks"]["outlet"] = -0.0
    if damaged == "bad_scaled":
        gate["scaled_slacks"]["outlet"] = -1
    if damaged == "null":
        gate["scaled_slacks"]["outlet"] = None
    if damaged == "optional":
        gate["scaled_slacks"]["unknown"] = 1
    report = _report(_seal(rows), published={"f1": 20, "f2": 20})
    assert report["reference"]["rule"] == "converged"
    assert report["reference"]["n_rows"] == 10
    assert report["runs"][0]["published_hv"] == [361.0] * 10


@pytest.mark.parametrize("missing", [None, "bad", True])
def test_complete_objective_tuples_only_and_failed_rows_still_charge(
    analytical_inputs, missing
):
    rows = [_row(1, (1, missing)), _row(2, (missing, 2)), _row(3, (1, 1), "densify")]
    rows[2]["gate"]["status"] = "failed"
    report = _report(_seal(rows), published={"f1": 2, "f2": 2})
    assert report["reference"] is None
    assert report["runs"][0]["pooled_hv"] is None
    assert report["runs"][0]["published_hv"] == [0, 0, 0]


def test_zero_feasible_has_fallback_reference_and_observed_zero_curve(
    analytical_inputs,
):
    rows = [_row(1, (-10, 2), slack=-2), _row(2, (-5, 4), slack=-1)]
    report = _report(_seal(rows))
    assert report["reference"] == {
        "values": {"f1": -4.5, "f2": 4.2},
        "rule": "converged",
        "n_rows": 2,
    }
    assert report["runs"][0]["pooled_hv"] == [0, 0]


def test_incomplete_absent_and_early_arms_never_extend_or_freeze_the_wrong_prefix(
    analytical_inputs,
):
    full = _seal([_row(1, (1, 2)), _row(2, (2, 1))])
    short = _seal([_row(1, (2, 1))], seed=1, prefix=False)
    interrupted = _seal([_row(1, (2, 2))], seed=2, complete=False)
    expected = {**_roster([full, short, interrupted]), ("plain", 3): "a" * 64}
    report = _report(
        full, short, interrupted, expected=expected, published={"f1": 4, "f2": 4}
    )
    assert not report["all_designs_complete"]
    assert report["reference"] is None
    assert [r["status"] for r in report["runs"]] == [
        "complete",
        "complete",
        "incomplete",
        "missing",
    ]
    assert [r["published_hv"] for r in report["runs"]] == [[6, 8], [6], None, None]
    assert report["runs"][2]["unverified_retained_rows"] == 1
    assert report["common_paid_evaluations"] == 0

    short = _seal([_row(1, (2, 1))], seed=1, prefix=True)
    report = _report(full, short)
    assert report["reference"] is not None and report["all_designs_complete"]
    assert [len(r["pooled_hv"]) for r in report["runs"]] == [2, 1]
    assert (
        report["common_paid_evaluations"] == 1 and not report["budget_reached_by_all"]
    )


@pytest.mark.parametrize(
    "problem",
    [
        _Problem(bound=2.0),
        _Problem(name="other"),
        _Problem(directions=("max", "min")),
        _Problem(units=("kW", "v")),
        _Problem(ids=("f2", "f1")),
    ],
)
def test_incompatible_problem_bounds_order_direction_and_units(
    analytical_inputs, problem
):
    left = _seal([_row(1, (1, 1))])
    right = _seal([_row(1, (1, 1))], problem=problem, seed=1)
    with pytest.raises(ValueError, match="incompatible"):
        _report(left, right)


@pytest.mark.parametrize(
    "change",
    ["row", "settings", "code", "declared_input", "budget", "duplicate", "wrong_arm"],
)
def test_rejects_tampered_or_unexpected_sources(analytical_inputs, change):
    run = _seal([_row(1, (1, 1))])
    roster = _roster([run])
    if change == "row":
        run.rows[0]["metrics"]["f2"] = 12
    if change == "settings":
        run.run_record["provenance"]["settings"]["new"] = "late"
    if change == "code":
        run.run_record["provenance"]["code_sha256"] = "f" * 64
    if change == "declared_input":
        roster[("plain", 0)] = "0" * 64
    if change == "wrong_arm":
        roster = {("other", 0): next(iter(roster.values()))}
    with pytest.raises(ValueError):
        _report(
            *([run, run] if change == "duplicate" else [run]),
            expected=roster,
            budget=9 if change == "budget" else 30,
        )


@pytest.mark.parametrize(
    "changes",
    [
        "late_init",
        "late_base",
        "duplicate_id",
        "descending",
        "bad_origin",
        "bad_x",
        "missing_base",
    ],
)
def test_invalid_design_lineage_and_evaluation_identity(analytical_inputs, changes):
    rows = [_row(1, (1, 1)), _row(2, (2, 2), "densify"), _row(3, (3, 3), "densify")]
    if changes == "late_init":
        rows[2]["origin"] = "init"
    if changes == "late_base":
        rows[2]["origin"] = "base"
    if changes == "duplicate_id":
        rows[2]["eval_id"] = 2
    if changes == "descending":
        rows[2]["eval_id"] = 1
    if changes == "bad_origin":
        rows[2]["origin"] = "bogus"
    if changes == "bad_x":
        rows[2]["x"]["x"] = False
    if changes == "missing_base":
        rows[0]["origin"] = "init"
    with pytest.raises(ValueError):
        _report(_seal(rows))


@pytest.mark.parametrize("base_first", [True, False])
def test_genuine_native_nsga2_uses_only_its_evidenced_base_and_preserves_published_hv(
    base_first,
):
    # This executes native pymoo on a registered analytical problem. Inputs and
    # outputs are fingerprinted by the real harness transaction on both sides.
    native = run_nsga2(
        BRANIN_CURRIN, seed=7, n_evals=8, pop_size=4, base_first=base_first
    )
    run = BenchmarkRun(native.run, native.rows, True)
    published = dict(
        zip(
            BRANIN_CURRIN.objective_ids, BRANIN_CURRIN.literature_ref_point, strict=True
        )
    )
    report = _report(run, budget=8, published=published)
    assert report["runs"][0]["published_hv"] == pytest.approx(
        native.summary["hv_published"]
    )
    assert report["runs"][0]["paid_eval_ids"] == list(range(1, 9))
    assert report["budget_reached_by_all"]
    if base_first:
        assert native.rows[0]["design_role"] == "base"
        assert report["reference_sources"][0]["eval_id"] == 1
        assert report["reference"]["n_rows"] == 1
    else:
        assert not report["reference_sources"] and report["reference"] is None


def test_archived_scalar_report_still_accepts_its_original_origins():
    rows = [_row(1, (3,)), _row(2, (2,), "bayes")]
    assert pooled_reference([rows], "f1") == 3
    assert hypervolume_curve(rows, "f1", 4) == [1, 2]


def test_authenticated_late_source_and_software_snapshot_disagreement(
    analytical_inputs, monkeypatch
):
    left = _seal([_row(1, (1, 1))])
    monkeypatch.setattr(provenance, "_sources", lambda: ({"test": "b" * 64}, {}))
    right = _seal([_row(1, (2, 2))], arm="partition")
    with pytest.raises(ValueError, match="incompatible"):
        _report(left, right)


def test_a_claimed_complete_design_with_no_durable_boundary_cannot_freeze_a15(
    analytical_inputs,
):
    paid = [_row(1, (2, 3)), _row(2, (3, 2))]
    run = _seal(paid, prefix=False)
    report = _report(replace(run, prefix_complete=True), published={"f1": 4, "f2": 4})
    assert report["reference"] is None and not report["all_designs_complete"]
    assert report["runs"][0]["published_hv"] == [2, 3]
    # A mismatching end ID in a validly sealed record is a specific integrity error.
    with provenance.begin_harness_run(
        _Problem(), arm="plain", seed=0, settings={"n_evals": 30}
    ) as execution:
        for row in paid:
            execution.observe(row)
        rows, _, bad = execution.finish(paid, {}, {"design_prefix_end_eval_id": 1})
    with pytest.raises(ValueError, match="design end"):
        _report(BenchmarkRun(bad, rows, True))


def test_later_observed_search_establishes_completed_design_without_optional_end_id(
    analytical_inputs,
):
    run = _seal([_row(1, (1, 1)), _row(2, (2, 2), "densify")], prefix=False)
    report = _report(replace(run, prefix_complete=True))
    assert report["all_designs_complete"] and report["reference"]["n_rows"] == 1


def test_supplied_reference_must_match_registered_publication():
    native = run_nsga2(BRANIN_CURRIN, seed=7, n_evals=5, pop_size=3)
    run = BenchmarkRun(native.run, native.rows, True)
    report = _report(run, budget=5)
    assert report["runs"][0]["published_hv"] == pytest.approx(
        native.summary["hv_published"]
    )
    with pytest.raises(ValueError, match="differs from the frozen problem"):
        _report(run, budget=5, published={"f1": -1, "f2": -2})


@pytest.mark.parametrize("width,valid", [(1e308, True), (1.7e308, False)])
def test_signed_range_overflow_is_separate_from_unrepresentable_physical_a15(
    analytical_inputs, width, valid
):
    # Zero width on f2 keeps the measured hypervolumes finite.
    run = _seal([_row(1, (-width, 1)), _row(2, (width, 1))])
    if valid:
        report = _report(run)
        assert report["reference"]["values"]["f1"] == 1.2e308
        assert report["runs"][0]["pooled_hv"] == [0, 0]
    else:
        with pytest.raises(ValueError, match="A15 reference is outside"):
            _report(run)


@pytest.mark.parametrize("placement", ["late", "false", "wrong_point"])
def test_merely_labelling_a_native_row_base_cannot_admit_it(
    analytical_inputs, placement
):
    rows = [_row(1, (1, 1), "nsga2"), _row(2, (2, 2), "nsga2")]
    rows[0]["design_role"] = "base"
    if placement == "late":
        rows[1]["design_role"] = "base"
    if placement == "wrong_point":
        rows[0]["x"]["x"] = 0.25
    run = _seal(rows, arm="nsga2", base_first=placement != "false")
    with pytest.raises(ValueError, match="native base provenance"):
        _report(run)


def test_a_run_must_have_its_own_frozen_budget_to_claim_equal_cost(analytical_inputs):
    rows = [_row(1, (2, 3))]
    with provenance.begin_harness_run(
        _Problem(), arm="plain", seed=0, settings={}
    ) as execution:
        for row in rows:
            execution.observe(row)
        _, _, record = execution.finish(rows, {}, {"design_prefix_end_eval_id": 1})
    with pytest.raises(ValueError, match="no frozen paid evaluation limit"):
        _report(BenchmarkRun(record, rows, True))


def test_independently_measured_coincident_rows_inside_one_source_stay_distinct(
    analytical_inputs,
):
    run = _seal([_row(i, (2.0, 3.0), x=0.0) for i in range(1, 11)])
    report = _report(run)
    assert report["reference"] == {
        "values": {"f1": 2, "f2": 3},
        "rule": "feasible",
        "n_rows": 10,
    }
    assert [s["eval_id"] for s in report["reference_sources"]] == list(range(1, 11))


def test_native_three_objective_reference_measures_positive_published_volume():
    native = run_nsga2(VEHICLE_SAFETY, seed=7, n_evals=10, pop_size=5)
    report = _report(BenchmarkRun(native.run, native.rows, True), budget=10)
    published = VEHICLE_SAFETY.literature_ref_point
    base = native.rows[0]["metrics"]
    initial_volume = math.prod(
        max(0, ref - base[axis])
        for axis, ref in zip(VEHICLE_SAFETY.objective_ids, published, strict=True)
    )
    assert initial_volume > 0
    curve = report["runs"][0]["published_hv"]
    assert curve[0] == pytest.approx(initial_volume)
    assert curve == pytest.approx(native.summary["hv_published"])
    assert report["published_reference_source"] == "frozen problem"
    assert report["reference"]["values"] == base
    assert report["reference_sources"][0]["eval_id"] == 1


@pytest.mark.parametrize("powers", [(-600, -600, 600), (600, 600, -600)])
def test_range_safe_box_and_overlapping_prefix_in_every_physical_axis_order(
    analytical_inputs, powers
):
    for order in permutations(range(3)):
        widths = tuple(2.0 ** powers[i] for i in order)
        expected = math.ldexp(1.0, sum(powers))
        assert multi_objective_hypervolume(-np.array([widths]), np.zeros(3)) == expected
        # Translate and mix objective directions; the two boxes have unit
        # volumes in this lattice and overlap by exactly one half.
        directions = ("min", "max", "min")
        signs = np.array([1, -1, 1])
        w = np.array(widths)
        ref = 3 * w
        p, q = ref - w, ref - w * [2, 0.5, 1]
        problem = _Problem(directions, ("a", "b", "c"), ("f1", "f2", "f3"))
        rows = [_row(1, signs * p), _row(2, signs * q, "densify")]
        report = _report(
            _seal(rows, problem=problem),
            published=dict(zip(problem.ids, signs * ref, strict=True)),
        )
        assert report["runs"][0]["published_hv"] == [expected, 1.5 * expected]


@pytest.mark.parametrize("exponents", [(-600, -600, 0), (600, 600, 0)])
def test_genuinely_out_of_range_positive_physical_volume_is_explicit(exponents):
    p = -np.array([[2.0**e for e in exponents]])
    with pytest.raises(ValueError, match="outside the binary64"):
        multi_objective_hypervolume(p, [0, 0, 0])


def test_mixed_exponent_spread_uses_exact_union_without_losing_a_covered_box():
    lo, hi = 2.0**-600, 2.0**600
    boxes = np.array([[-lo, -hi, -1.0], [-hi, -lo, -1.0]])
    # Independent inclusion-exclusion in exact dyadic widths.
    true_area = Fraction(2) - Fraction(lo) ** 2
    assert multi_objective_hypervolume(boxes, [0, 0, 0]) == float(true_area)
    assert multi_objective_hypervolume(
        np.array([[-math.ulp(0.0), -1, -1]]), [0, 0, 0]
    ) == math.ulp(0.0)


def test_declared_native_base_is_required_at_the_first_observation(analytical_inputs):
    rows = [_row(1, (1, 1), "nsga2", x=0.3), _row(2, (2, 2), "nsga2", x=0.4)]
    run = _seal(rows, arm="nsga2", base_first=True)
    with pytest.raises(ValueError, match="native base provenance"):
        _report(run)
    independent = _report(
        _seal(rows, arm="nsga2", base_first=False), published={"f1": 3, "f2": 3}
    )
    assert independent["reference"] is None
    assert independent["all_designs_complete"]
    assert independent["runs"][0]["published_hv"] == [4, 4]


def test_nested_budget_must_agree_with_each_other_declaration(analytical_inputs):
    run = _seal([_row(1, (2, 3))], optimizer={"solve_budget": 31})
    with pytest.raises(ValueError, match="differs from the comparison budget"):
        _report(run)


def _bo_source(
    arm, *, seed=0, budget=3, rows=None, overrides=None, change_details=None
):
    from sketch2sim.optim.engine.reference import search_reference

    problem = _Problem()
    rows = copy.deepcopy(
        rows
        if rows is not None
        else [
            _row(1, (2, 3)),
            _row(2, (3, 2), x=0.2),
            _row(3, (1, 2), "densify", x=0.4),
        ]
    )
    for row in rows:
        row["base_case_id"] = "fixed_analytic_base"
    design = [row for row in rows if row["origin"] in ("base", "screening", "init")]
    spec = problem.spec()
    ref, frame = search_reference(
        design,
        "fixed_analytic_base",
        spec.objectives,
        required_slacks=spec.required_slacks,
    )
    settings = {
        "scope": "bounded analytical diagnostic",
        "paired_bo_protocol": "decision11_bounded_bo_v1",
        "solve_budget": budget,
        "morris_r": 4,
        "sobol_factor": 2,
        "hv_window": 30,
        "hv_plateau_pct": 1.0,
        "contribution_origins": ["base", "init", "densify"],
        "measured_origins": ["base", "init", "densify"],
        "prefix": ["base", "screening", "init"],
        "local_frame": "frozen after phase 1",
        "partition": None if arm == "qlognehvi" else {"kernel": "rbf", "C": 1},
        **(overrides or {}),
    }
    details = {
        "e4": {
            "active_variables": ["x"],
            "scaling": {"x": "linear"},
            "source": "default",
            "rules": {},
        },
        "design_inputs": {
            "candidate_order": ["x"],
            "searched_order": ["x"],
            "kept_order": ["x"],
            "log_axes": [],
        },
        "design_prefix_end_eval_id": design[-1]["eval_id"],
        "reference": ref.as_json(),
        "frame": frame.as_json(),
        **(change_details or {}),
    }
    with provenance.begin_harness_run(
        problem, arm=arm, seed=seed, settings=settings
    ) as execution:
        for row in rows:
            execution.observe(row)
        _, _, record = execution.finish(rows, {}, details)
    return BenchmarkRun(record, rows, True)


def test_bo_pair_accepts_matching_measured_design_across_local_check_ids(
    analytical_inputs,
):
    plain = _bo_source("qlognehvi")
    shifted = [
        _row(1, (2, 3)),
        _row(2, (-3, -3), "eps_pair"),
        _row(3, (3, 2), x=0.2),
        _row(4, (1, 2), "densify", x=0.4),
    ]
    partition = _bo_source("lamoo_qlognehvi", rows=shifted)
    report = _report(plain, partition, budget=3, published={"f1": 4, "f2": 4})
    assert report["paired_bo"] == {
        "status": "matched",
        "protocol": "decision11_bounded_bo_v1",
        "issues": [],
    }
    assert report["common_paid_evaluations"] == 3 and report["budget_reached_by_all"]
    assert report["runs"][1]["paid_eval_ids"] == [1, 3, 4]


@pytest.mark.parametrize(
    "change",
    [
        "hv_window",
        "measured_origins",
        "morris",
        "outcome",
        "x",
        "gate",
        "end",
        "axes",
        "e4",
        "reference",
        "frame",
        "protocol",
        "prefix",
        "other_seed",
    ],
)
def test_paid_coverage_is_not_paired_evidence(analytical_inputs, change):
    plain = _bo_source("qlognehvi")
    options = {}
    if change in ("hv_window", "morris", "measured_origins", "protocol", "prefix"):
        options["overrides"] = {
            "hv_window": {"hv_window": 9},
            "morris": {"morris_r": 10},
            "measured_origins": {"measured_origins": ["init", "densify"]},
            "protocol": {"paired_bo_protocol": "other"},
            "prefix": {"prefix": ["base", "init"]},
        }[change]
    if change in ("outcome", "x", "gate"):
        rows = copy.deepcopy(plain.rows)
        if change == "outcome":
            rows[1]["metrics"]["f1"] += 1
        if change == "x":
            rows[1]["x"]["x"] = 0.7
        if change == "gate":
            rows[1]["gate"]["scaled_slacks"]["g"] = 0.5
        options["rows"] = rows
    if change in ("end", "axes", "e4", "reference", "frame"):
        options["change_details"] = {
            "end": {"design_prefix_end_eval_id": 1},
            "axes": {"design_inputs": {}},
            "e4": {"e4": {}},
            "reference": {"reference": {}},
            "frame": {"frame": {}},
        }[change]
    if change == "other_seed":
        options["seed"] = 1
    partition = _bo_source("lamoo_qlognehvi", **options)
    report = _report(plain, partition, budget=3, published={"f1": 4, "f2": 4})
    assert (
        report["paired_bo"]["status"] == "unmatched" and report["paired_bo"]["issues"]
    )
    assert report["reference"] is None and all(
        r["pooled_hv"] is None for r in report["runs"]
    )
    assert (
        report["observed_common_paid_evaluations"] == 3
        and report["common_paid_evaluations"] == 0
    )
    assert not report["budget_reached_by_all"]
    assert all(len(r["published_hv"]) == 3 for r in report["runs"])
    assert _report(plain, budget=3)["paired_bo"]["status"] == "not_requested"


def test_cross_seed_controls_cannot_be_changed_for_both_bo_arms(analytical_inputs):
    pair0 = [_bo_source(arm) for arm in ("qlognehvi", "lamoo_qlognehvi")]
    pair1 = [
        _bo_source(arm, seed=1, overrides={"hv_window": 9})
        for arm in ("qlognehvi", "lamoo_qlognehvi")
    ]
    report = _report(*pair0, *pair1, budget=3)
    assert report["paired_bo"]["status"] == "unmatched"
    assert any("cohort" in issue for issue in report["paired_bo"]["issues"])


def test_vehicle_phase2_diagnostic_gives_only_observed_coverage_under_400():
    from sketch2sim.optim.engine.harness.backbone_arms import run_vehicle_backbone

    rows, summary, record = run_vehicle_backbone(seed=0, calls_per_subproblem=11)
    assert summary["phase_2_completed"] and not summary["complete_four_phase_sequence"]
    report = _report(BenchmarkRun(record, rows, True), budget=400)
    paid = [
        r
        for r in rows
        if r["origin"] in ("base", "screening", "init", "backbone", "densify")
    ]
    assert 0 < report["common_paid_evaluations"] == len(paid) < 400
    assert not report["budget_reached_by_all"] and report["all_designs_complete"]
    assert report["reference"] and len(report["runs"][0]["pooled_hv"]) == len(paid)
    assert report["paired_bo"]["status"] == "not_requested"


def test_thousand_verified_prefixes_against_the_exact_three_dimensional_staircase(
    analytical_inputs,
):
    count = 1000
    problem = _Problem(("min", "min", "min"), ("u", "v", "w"), ("f1", "f2", "f3"))
    rows = [
        _row(
            i + 1,
            (i, count - i - 1, 0),
            "base" if i == 0 else "densify",
            x=i / (count - 1),
        )
        for i in range(count)
    ]
    run = _seal(rows, problem=problem, budget=count)
    report = _report(run, budget=count, published={"f1": count, "f2": count, "f3": 1})
    expected = [n * count - n * (n - 1) // 2 for n in range(1, count + 1)]
    assert report["runs"][0]["published_hv"] == expected
    assert expected[-1] == 500500


def test_actual_bounded_bo_pair_with_equal_design_and_different_measured_populations(
    tmp_path, monkeypatch
):
    from sketch2sim.optim.engine.harness.comparison import run_bounded_comparison

    monkeypatch.setenv("TORCH_EXTENSIONS_DIR", str(tmp_path / "torch_extensions"))
    torch = pytest.importorskip("torch")
    original_threads = torch.get_num_threads()
    torch.set_num_threads(1)
    origins = ("base", "screening", "init", "densify")
    common = dict(
        seed=0, budget=16, morris_r=10, sobol_factor=1, contribution_origins=origins
    )
    try:
        plain = run_bounded_comparison(
            "branin_currin", "qlognehvi", measured_origins=origins, **common
        )
        partition = run_bounded_comparison(
            "branin_currin",
            "lamoo_qlognehvi",
            measured_origins=("init", "densify"),
            **common,
        )
    finally:
        torch.set_num_threads(original_threads)
    assert [x.run_record["design_prefix_end_eval_id"] for x in (plain, partition)] == [
        15,
        15,
    ]
    assert plain.run_record["reference"] == partition.run_record["reference"]
    report = _report(plain.benchmark_run(), partition.benchmark_run(), budget=16)
    assert (
        report["all_designs_complete"]
        and report["observed_common_paid_evaluations"] == 16
    )
    assert (
        report["paired_bo"]["status"] == "unmatched"
        and report["common_paid_evaluations"] == 0
    )
    assert all(
        r["pooled_hv"] is None and len(r["published_hv"]) == 16 for r in report["runs"]
    )
