"""Analytical tests for the decision-11 comparison on measured objective tuples."""

from __future__ import annotations

import copy
import json
from fractions import Fraction

import numpy as np
import pytest

from sketch2sim.optim.engine.harness import comparison
from sketch2sim.optim.engine.harness.partition import (
    _tensor_boundary,
    dominance_numbers,
    exact_covered_volume,
    fit_leaves,
)


@pytest.mark.parametrize("width", [2, 3])
def test_dominance_numbers_keep_tied_independent_observations(width):
    values = np.array([[0, 2], [2, 0], [0, 2], [1, 2], [2, 2], [3, 3]])
    if width == 3:
        values = np.column_stack((values, np.ones(len(values))))
    expected = np.array([0, 0, 0, 2, 4, 5])
    assert np.array_equal(dominance_numbers(values), expected)
    permutation = [3, 5, 0, 4, 2, 1]
    assert np.array_equal(dominance_numbers(values[permutation]), expected[permutation])


def test_dominance_numbers_honor_every_axis_and_nearby_floats():
    up = np.nextafter(1.0, np.inf)
    values = np.array([[1, 0, 3], [up, 0, 3], [up, 0, 2], [up, 0, 4]])
    assert dominance_numbers(values).tolist() == [0, 2, 0, 3]


@pytest.mark.parametrize("shape", [(0, 2), (0, 3)])
def test_empty_archive_has_no_ranks(shape):
    assert dominance_numbers(np.empty(shape)).tolist() == []


@pytest.mark.parametrize(
    "values",
    [
        [1.0, 2.0],
        [[1.0]],
        [[1, 2, 3, 4]],
        [[np.nan, 0.0]],
        [[0.0, np.inf]],
        [[False, True]],
        [[1 + 2j, 3]],
        [["1", "2"]],
    ],
)
def test_dominance_numbers_refuse_invalid_observations(values):
    with pytest.raises(ValueError):
        dominance_numbers(np.asarray(values))


def test_dominance_numbers_agree_with_strict_pareto_definition():
    rng = np.random.default_rng(41)
    for dimensions in (2, 3):
        points = rng.integers(-3, 4, size=(45, dimensions))
        expected = [sum(all(a <= b) and any(a < b) for a in points) for b in points]
        assert dominance_numbers(points).tolist() == expected


ORIGINS = ("base", "screening", "init", "densify")


@pytest.fixture
def numeric_env(tmp_path, monkeypatch):
    monkeypatch.setenv("TORCH_EXTENSIONS_DIR", str(tmp_path / "torch_extensions"))
    import torch

    previous = torch.get_num_threads()
    torch.set_num_threads(1)
    try:
        yield
    finally:
        torch.set_num_threads(previous)


def run_diag(name, arm, budget, **options):
    return comparison.run_bounded_comparison(
        name,
        arm,
        seed=0,
        budget=budget,
        morris_r=2,
        sobol_factor=1,
        contribution_origins=ORIGINS,
        measured_origins=ORIGINS,
        **options,
    )


def test_partition_keeps_underflowing_hypervolume_ratio():
    z = 2.0**-400
    root = np.array([[-z, -z, -z], [-z, -z / 2, -z / 2]])
    ref = np.zeros(3)
    assert exact_covered_volume(root, ref) == Fraction(1, 2**1200)
    assert exact_covered_volume(root[1:], ref) / exact_covered_volume(
        root, ref
    ) == Fraction(1, 4)
    assert exact_covered_volume(np.array([[0, -z, -z]]), ref) == 0


def test_tree_recomputes_observed_spatial_counts_and_certifies_routing():
    xs = np.linspace(0.0, 1.0, 17)[:, None]
    obs = np.column_stack((xs[:, 0], xs[:, 0]))
    obs[::4] = np.nan
    leaves, splits = fit_leaves(xs, obs, np.array([1.1, 1.1]), kept_count=1)
    assert len(leaves) > 1 and splits
    member = np.stack([leaf.contains(xs) for leaf in leaves])
    assert (member.sum(axis=0) == 1).all()
    assert sum(len(leaf.indices) for leaf in leaves) == len(xs)
    assert sum(leaf.labelled for leaf in leaves) == np.isfinite(obs[:, 0]).sum()
    assert all(leaf.labelled >= 2 for leaf in leaves)
    assert all(
        leaf.score >= following.score for leaf, following in zip(leaves, leaves[1:])
    )
    for i, leaf in enumerate(leaves):
        np.testing.assert_array_equal(leaf.indices, np.flatnonzero(member[i]))
    # Repeated front rows share one dominance number. No fabricated split is allowed.
    tied, _ = fit_leaves(xs, np.ones_like(obs), np.array([2.0, 2.0]), kept_count=1)
    assert len(tied) == 1 and tied[0].reason == "all dominance numbers tied"


def test_rbf_boundaries_match_the_same_sklearn_routing(numeric_env):
    import torch
    from sklearn.svm import SVC

    points = np.array([[0.1, 0.1], [0.1, 0.9], [0.9, 0.1], [0.9, 0.9]])
    svm = SVC(C=1, gamma="scale").fit(points, [False, True, True, False])
    xs = np.vstack([points, np.random.default_rng(14).random((12, 2))])
    for positive in (True, False):
        boundary = _tensor_boundary(svm, positive, dtype=torch.float64)
        for x, expected in zip(xs, svm.decision_function(xs), strict=True):
            t = torch.tensor(x, dtype=torch.float64, requires_grad=True)
            val = boundary(t)
            assert val.item() == pytest.approx(
                expected if positive else -expected, abs=8e-16
            )
            val.backward()
            assert torch.isfinite(t.grad).all()


def test_measured_rows_keep_failures_out_of_labels_and_require_both_slacks():
    from sketch2sim.optim.engine.space import ObjectiveSpec

    objectives = [ObjectiveSpec("f1"), ObjectiveSpec("f2", "max")]
    row = {
        "eval_id": 1,
        "origin": "densify",
        "metrics": {"f1": 3.0, "f2": 4.0},
        "gate": {"status": "ok", "slacks": {"g": 0.0}, "scaled_slacks": {"g": 0.0}},
    }
    missing = copy.deepcopy(row)
    missing["gate"]["scaled_slacks"] = {}
    violation = copy.deepcopy(row)
    violation["gate"]["slacks"]["g"] = -1e-300
    violation["gate"]["scaled_slacks"]["g"] = -0.0
    labels = comparison._measured_points(
        [row, missing, violation, {"gate": {"status": "failed"}}], objectives, ("g",)
    )
    np.testing.assert_array_equal(labels[0], [3.0, -4.0])
    assert np.isnan(labels[1:]).all()


def test_prefix_can_stop_early_and_protected_output_replays(tmp_path, monkeypatch):
    path = tmp_path / "trial"
    result = run_diag("branin_currin", comparison.PLAIN, 2, out=path)
    assert result.summary["paid"] == 2 and not result.summary["prefix_complete"]
    assert result.summary["stop_rule"] == "solve_budget"
    assert "design_prefix_end_eval_id" not in result.run_record
    assert result.run_record["proposals"] == []
    monkeypatch.setattr(
        comparison.StandInEvaluator,
        "evaluate",
        lambda *_: pytest.fail("replayed solve"),
    )
    assert run_diag("branin_currin", comparison.PLAIN, 2, out=path) == result


@pytest.mark.parametrize("name", ["vehicle_safety_nofail", "unknown"])
def test_only_declared_failure_problems_are_accepted(name):
    with pytest.raises(ValueError):
        run_diag(name, comparison.PARTITION, 2)


@pytest.mark.parametrize("which", ["contribution_origins", "measured_origins"])
def test_diagnostic_requires_explicit_genuine_search_origins(which):
    options = dict(contribution_origins=("base",), measured_origins=("densify",))
    for invalid in [(), ("base", "base"), ("verify",), "base"]:
        options[which] = invalid
        with pytest.raises(ValueError):
            comparison.run_bounded_comparison(
                "branin_currin", "qlognehvi", seed=0, budget=1, **options
            )


@pytest.mark.parametrize("arm", [comparison.PLAIN, comparison.PARTITION])
def test_genuine_three_axis_proposal_after_the_paid_initial_design(numeric_env, arm):
    from sketch2sim.optim.engine.space import Space

    result = run_diag("vehicle_safety", arm, 20)
    print(
        "3D diagnostic",
        result.summary,
        [
            (p["seed"], p["fit_s"], p["maximize_s"])
            for p in result.run_record["proposals"]
        ],
    )
    assert result.summary["prefix_complete"] and result.summary["paid"] == 20
    proposals = result.run_record["proposals"]
    assert any(
        p["objective_models"] == ["f1", "f2", "f3"]
        and p["classifier_only_reason"] is None
        for p in proposals
    )
    assert any(r["origin"] == "densify" for r in result.rows)
    point = next(row for row in result.rows if row["origin"] == "densify")
    first = proposals[0]
    native = comparison.PROBLEMS["vehicle_safety"].spec()
    design = result.run_record["design_inputs"]
    actual = Space(
        native, kept=tuple(design["kept_order"]), log=frozenset(design["log_axes"])
    ).unit_inputs(point["x"])
    assert np.array_equal(actual, first["restored_unit"])
    assert np.all((actual >= first["lower"]) & (actual <= first["upper"]))
    print(
        "VehicleSafety restored x4",
        arm,
        actual[3],
        first["lower"][3],
        first["inward_physical_adjustments"],
    )
    if arm == comparison.PARTITION:
        assert len(first["leaves"]) == 1 and first["leaves"][0]["path"] == ""
    assert (
        result.run_record["provenance"]["settings"]["paired_bo_protocol"]
        == "decision11_bounded_bo_v1"
    )
    assert result.run_record["design_prefix_end_eval_id"] is not None
    assert {r["origin"] for r in result.rows} >= {
        "base",
        "screening",
        "init",
        "eps_pair",
        "densify",
    }


def test_two_arms_share_the_paid_prefix_and_optimize_in_selected_leaf(numeric_env):
    from sketch2sim.optim.engine.harness.results import compare_multiobjective

    def run(arm, *, morris=10, window=30):
        return comparison.run_bounded_comparison(
            "branin_currin",
            arm,
            seed=0,
            budget=16,
            morris_r=morris,
            hv_window=window,
            sobol_factor=1,
            contribution_origins=ORIGINS,
            measured_origins=ORIGINS,
        )

    plain, partitioned = run(comparison.PLAIN), run(comparison.PARTITION)
    runs = [plain, partitioned]
    assert all(r.summary["paid"] == 16 and r.summary["prefix_complete"] for r in runs)
    a, b = (r.run_record["design_prefix_end_eval_id"] for r in runs)
    assert a == b == 15
    for first, second in zip(plain.rows[:a], partitioned.rows[:b], strict=True):
        assert (first["x"], first["gate"], first["metrics"]) == (
            second["x"],
            second["gate"],
            second["metrics"],
        )
    assert plain.run_record["reference"] == partitioned.run_record["reference"]
    assert plain.run_record["frame"] == partitioned.run_record["frame"]
    replay_settings = comparison.OptimizerSettings(
        solve_budget=16,
        morris_r=10,
        sobol_factor=1,
        hv_window=30,
        hv_plateau_pct=1,
        seed=0,
    )
    for measured in (plain, partitioned):
        assert (
            comparison._design_disposition(
                measured.benchmark_run(), comparison.BRANIN_CURRIN, replay_settings
            )
            is None
        )

    details = partitioned.run_record["proposals"][0]
    print(
        "2D native",
        details["seed"],
        details["fit_s"],
        details["tree_s"],
        details["maximize_s"],
        details["attempts"],
    )
    assert (
        details["objective_models"] == ["f1", "f2"]
        and details["classifier_only_reason"] is None
    )
    assert sum(leaf["visits"] for leaf in details["leaves"]) == a
    assert (
        details["attempts"][-1]["reason"]
        == "verified after restoring physical coordinates"
    )
    assert any(
        row["origin"] == "densify" and row["x"] == details["x"]
        for row in partitioned.rows
    )
    # Independently reconstruct the spatial split using the stored prefix and test the actual paid x.
    from sketch2sim.optim.engine.space import Space

    spec = comparison.PROBLEMS["branin_currin"].spec()
    prefix = partitioned.rows[:b]
    sp = Space(spec)
    leaves, _ = fit_leaves(
        sp.unit_matrix(r["x"] for r in prefix),
        comparison._measured_points(prefix, spec.objectives, ()),
        np.array(
            [
                partitioned.run_record["reference"]["values"][o.id]
                for o in spec.objectives
            ]
        ),
        kept_count=2,
    )
    selected = next(
        leaf for leaf in leaves if leaf.path == details["attempts"][-1]["path"]
    )
    assert selected.contains(sp.unit_inputs(details["x"])[None, :])[0]

    def compare_pair(first, second):
        members = [first, second]
        expected = {
            (r.run_record["provenance"]["arm"], 0): r.run_record["provenance"][
                "input_sha256"
            ]
            for r in members
        }
        return compare_multiobjective(
            [r.benchmark_run() for r in members],
            expected=expected,
            budget=16,
            published_reference=dict(
                zip(
                    ("f1", "f2"),
                    comparison.PROBLEMS["branin_currin"].literature_ref_point,
                    strict=True,
                )
            ),
        )

    report = compare_pair(plain, partitioned)
    assert report["paired_bo"]["status"] == "matched"
    assert report["all_designs_complete"] and report["budget_reached_by_all"]
    assert report["common_paid_evaluations"] == 16
    assert all(len(r["pooled_hv"]) == 16 for r in report["runs"])

    for candidate in (run(comparison.PLAIN, morris=4), run(comparison.PLAIN, window=9)):
        mismatched = compare_pair(candidate, partitioned)
        print(
            "unmatched design end/reference",
            candidate.run_record["design_prefix_end_eval_id"],
            candidate.run_record["reference"]["values"]["f1"],
            mismatched["paired_bo"],
        )
        assert mismatched["paired_bo"]["status"] == "unmatched"
        assert mismatched["paired_bo"]["issues"] and mismatched["reference"] is None
        assert mismatched["common_paid_evaluations"] == 0
        assert mismatched["observed_common_paid_evaluations"] == 16
        assert (
            mismatched["all_designs_complete"]
            and not mismatched["budget_reached_by_all"]
        )
        assert all(
            r["pooled_hv"] is None and len(r["published_hv"]) == 16
            for r in mismatched["runs"]
        )


def test_failed_partition_records_observations_and_reports_incomplete(
    tmp_path, monkeypatch
):
    from sketch2sim.optim.engine.harness.partition import NoLeafCandidate

    def reject(*args):
        raise NoLeafCandidate([{"path": "0", "reason": "no feasible start observed"}])

    monkeypatch.setattr(comparison, "constrained_candidate", reject)
    # Test only the returned disposition, while supplying model values independent of Torch.
    from types import SimpleNamespace

    from sketch2sim.optim.engine import models

    monkeypatch.setattr(
        models,
        "fit_densify_models",
        lambda *a, **kw: SimpleNamespace(
            classifier_only_reason="test",
            baseline_eval_ids=(),
            objectives={},
            slacks={},
            left_out={},
        ),
    )
    monkeypatch.setattr(
        models, "densify_lengthscales", lambda m, kept: np.ones(len(kept))
    )
    out = tmp_path / "incomplete"
    partial = comparison.run_bounded_comparison(
        "branin_currin",
        comparison.PARTITION,
        seed=0,
        budget=16,
        morris_r=10,
        sobol_factor=1,
        contribution_origins=ORIGINS,
        measured_origins=ORIGINS,
        out=out,
    )
    assert partial.summary["stop_rule"] is None and partial.summary["paid"] == 15
    assert partial.run_record["provenance"]["status"] == "incomplete"
    assert partial.run_record["design_prefix_end_eval_id"] == 15
    assert (
        partial.run_record["proposals"][-1]["attempts"][0]["reason"]
        == "no feasible start observed"
    )
    assert not any(r["origin"] == "densify" for r in partial.rows)
    assert len((out / "rows.jsonl").read_text().splitlines()) == len(partial.rows)


def test_constrained_optimum_honors_all_ancestors_and_held_axes(
    numeric_env, monkeypatch
):
    from fractions import Fraction

    import torch
    from sklearn.svm import SVC

    from sketch2sim.optim.engine import acquisition
    from sketch2sim.optim.engine.harness.partition import Leaf, constrained_candidate

    class Target(torch.nn.Module):
        def forward(self, x):
            target = torch.tensor([0.98, 0.8], dtype=x.dtype)
            return -(x.squeeze(-2) - target).square().sum(-1)

    monkeypatch.setattr(acquisition, "LogNEHVIWithFeasibility", lambda _: Target())
    x = np.array([[i, 0.25] for i in np.linspace(0, 1, 21)])
    first = SVC(C=10, gamma="scale").fit(x, x[:, 0] > 0.25)
    second = SVC(C=10, gamma="scale").fit(x, x[:, 0] > 0.60)
    # The first ranked leaf lies entirely outside the current box. The second leaf is
    # the intersection of two different ancestor constraints.
    absent = Leaf("0", ((first, False),), np.arange(3), 3, "test", Fraction(1), 0.0)
    valid = Leaf(
        "10",
        ((first, True), (second, False)),
        np.arange(4, 10),
        6,
        "test",
        Fraction(1),
        0.0,
    )
    lo, hi = np.array([0.40, 0.25]), np.array([0.90, 0.25])
    physical, _, attempts = constrained_candidate(
        object(),
        [absent, valid],
        x,
        lo,
        hi,
        {1: 0.25},
        47,
        lambda pt: (dict(x=pt.tolist()), pt.copy()),
    )
    pt = np.array(physical["x"])
    assert attempts[0]["feasible_starts"] == 0
    assert attempts[1]["feasible_starts"] > 0
    assert pt[1] == 0.25 and 0.4 <= pt[0] <= 0.9 and valid.contains(pt[None, :])[0]


def test_boundary_membership_rechecked_after_physical_roundtrip(
    numeric_env, monkeypatch
):
    from fractions import Fraction

    import torch
    from sklearn.svm import SVC

    from sketch2sim.optim.engine import acquisition
    from sketch2sim.optim.engine.harness.partition import (
        Leaf,
        NoLeafCandidate,
        constrained_candidate,
    )

    class Target(torch.nn.Module):
        def forward(self, x):
            return -x.squeeze(-2).square().sum(-1)

    monkeypatch.setattr(acquisition, "LogNEHVIWithFeasibility", lambda _: Target())
    x = np.array([[0.1], [0.2], [0.8], [0.9]])
    svm = SVC(C=10, gamma="scale").fit(x, [0, 0, 1, 1])
    low = Leaf("0", ((svm, False),), np.array([0, 1]), 2, "test", Fraction(1), 0.0)
    with pytest.raises(NoLeafCandidate) as error:
        constrained_candidate(
            object(),
            [low],
            x,
            np.array([0.1]),
            np.array([0.9]),
            {},
            50,
            lambda pt: ({"x": 0.8}, np.array([0.8])),
        )
    assert error.value.attempts[0]["feasible_starts"] > 0
    assert "after restoration" in error.value.attempts[0]["reason"]


def test_tied_root_falls_back_to_shared_acquisition_in_both_arms(
    numeric_env, monkeypatch
):
    from types import SimpleNamespace

    from sketch2sim.optim.engine import acquisition, models

    called = []
    genuine_types = SimpleNamespace(
        classifier_only_reason="missing outcome GP",
        baseline_eval_ids=(),
        objectives={},
        slacks={},
        left_out={"f1": "test missing"},
    )
    monkeypatch.setattr(models, "fit_densify_models", lambda *a, **kw: genuine_types)
    monkeypatch.setattr(models, "densify_lengthscales", lambda m, k: np.ones(len(k)))

    def propose(m, lo, hi, fixed, seed):
        called.append(seed)
        return lo + (hi - lo) * 0.618, -0.4

    monkeypatch.setattr(acquisition, "propose_densify", propose)

    def no_leaf(*args):
        pytest.fail("the root is unsplit")

    monkeypatch.setattr(comparison, "constrained_candidate", no_leaf)
    one = run_diag("branin_currin", comparison.PLAIN, 11)
    two = run_diag("branin_currin", comparison.PARTITION, 11)
    a = one.run_record["proposals"][0]
    b = two.run_record["proposals"][0]
    assert called and a["seed"] == b["seed"] and a["x"] == b["x"]
    assert (
        b["classifier_only_reason"]
        and len(b["leaves"]) == 1
        and b["leaves"][0]["path"] == ""
    )
    assert any(r["x"] == b["x"] and r["origin"] == "densify" for r in two.rows)


def test_many_dimension_constrained_prefix_preserves_crash_and_signed_slack():
    result = run_diag("c2dtlz2", comparison.PLAIN, 18)
    observed = [r for r in result.rows if r["gate"]["status"] == "ok"]
    failed = [r for r in result.rows if r["gate"]["status"] == "failed"]
    assert result.summary["paid"] == 18 and not result.summary["prefix_complete"]
    assert observed and failed and all(r["metrics"] is None for r in failed)
    assert all(
        r["gate"]["slacks"].keys() == r["gate"]["scaled_slacks"].keys()
        and r["gate"]["slacks"]
        for r in observed
    )


def test_bounded_diagnostic_cli_reports_real_terminal_prefix(tmp_path, capsys):
    assert (
        comparison.main(
            [
                "branin_currin",
                comparison.PLAIN,
                "--seed",
                "4",
                "--budget",
                "1",
                "--contribution-origins",
                "base",
                "init",
                "densify",
                "--measured-origins",
                "base",
                "densify",
                "--out",
                str(tmp_path / "arm"),
            ]
        )
        == 0
    )
    import json

    summary = json.loads(capsys.readouterr().out)
    assert summary["scope"] == "bounded analytical diagnostic"
    assert summary["paid"] == 1 and not summary["prefix_complete"]


def test_real_classifier_only_proposal_with_two_observations(numeric_env):
    """One measured objective tuple cannot fit per-objective or slack GPs."""
    from sketch2sim.optim.engine.config import OptimizerSettings
    from sketch2sim.optim.engine.harness.provenance import begin_harness_run
    from sketch2sim.optim.engine.loop import _DensifyPopulations
    from sketch2sim.optim.engine.reference import search_reference
    from sketch2sim.optim.engine.trust_region import TrustRegion
    from sketch2sim.optim.evaluator import Request

    prob = comparison.PROBLEMS["branin_currin"]
    opts = OptimizerSettings(
        solve_budget=2,
        morris_r=2,
        sobol_factor=1,
        hv_plateau_pct=1.0,
        hv_window=30,
        seed=0,
    )
    with begin_harness_run(
        prob, arm="sparse-diagnostic", seed=0, settings={"solve_budget": 2}
    ) as store:
        search = comparison._AnalyticalSearch(
            prob,
            store,
            comparison.PARTITION,
            opts,
            _DensifyPopulations(ORIGINS, ORIGINS),
        )
        base = search.base_row()
        bad = search.evaluate(
            Request(x=search.space.x_from_unit([0.5, 0.5]), origin="init")
        ).row
        assert base["gate"]["status"] == "ok" and bad["gate"]["status"] == "failed"
        rows = search.backend.rows
        search.reference, search.frame = search_reference(
            rows, search.base_case_id, search.spec.objectives, required_slacks=()
        )
        x, _ = search._proposal(rows, base, TrustRegion(2), search.frame, (), 2134)
        info = search.proposals[0]
        assert set(x) == {"x1", "x2"} and info["classifier_only_reason"]
        assert info["classifier_search_rows"] == 2 and info["objective_models"] == []
        assert len(info["leaves"]) == 1 and info["leaves"][0]["labelled"] == 1
        store.finish(
            rows,
            {"scope": "sparse component diagnostic"},
            {"proposals": search.proposals},
        )


def test_tiny_positive_leaf_ratios_are_reported_without_underflow():
    # The root volume is 2**-1200, below the binary64 range. A lower strip has a
    # strictly positive exact fraction even when both rounded physical volumes are zero.
    z = 2.0**-400
    x = np.linspace(0.0, 1.0, 12)[:, None]
    y = np.array([[-z, -z * (1 - i / 16), -z * (1 - i / 16)] for i in range(len(x))])
    leaves, _ = fit_leaves(x, y, np.zeros(3), kept_count=1)
    assert len(leaves) > 1
    root = exact_covered_volume(y, np.zeros(3))
    assert float(root) == 0
    for leaf in leaves:
        expected = exact_covered_volume(y[leaf.indices], np.zeros(3)) / root
        assert leaf.reward == expected and leaf.reward > 0
        num, den = leaf.evidence()["reward_fraction"]
        assert Fraction(int(num), int(den)) == expected


def test_leaf_rank_tie_uses_stable_binary_path():
    xs = np.linspace(0.05, 0.95, 8)[:, None]
    scores = np.column_stack((xs[:, 0], xs[:, 0]))
    leaves, _ = fit_leaves(xs, scores, np.array([-2.0, -2.0]), kept_count=1)
    assert len(leaves) > 1 and all(leaf.reward == 0 for leaf in leaves)
    paths = [leaf.path for leaf in leaves]
    assert paths == [
        leaf.path for leaf in sorted(leaves, key=lambda leaf: (-leaf.score, leaf.path))
    ]


def test_attainable_inward_restoration_on_mixed_axes_and_exact_rejection():
    from sketch2sim.optim.engine.space import (
        Candidate,
        ObjectiveSpec,
        SearchSpec,
        Space,
        to_u,
    )

    u = 0.006518007655188007
    spec = SearchSpec(
        (
            Candidate("x1", 1, 3, 2),
            Candidate("dropped", -4, 4, 1),
            Candidate("log", 1, 100, 4),
            Candidate("negative", -3, -1, -2),
            Candidate("constant", 0, 4, 3, False),
        ),
        (ObjectiveSpec("f1"), ObjectiveSpec("f2")),
        (),
    )
    space = Space(spec, kept=("negative", "x1", "log"), log=frozenset({"log"}))
    held = space.unit_inputs(spec.held)
    raw = held.copy()
    raw[[0, 2, 3]] = u
    lo = held.copy()
    hi = held.copy()
    lo[[0, 2, 3]] = [u, 0, 0]
    hi[[0, 2, 3]] = [1, u, u]
    uncorrected = space.x_from_unit(raw[space.kept_indices()])
    assert space.unit_inputs(uncorrected)[0] == 0.006518007655187951
    fixed, restored = comparison._restore_in_box(space, raw, lo, hi)
    assert np.all((restored >= lo) & (restored <= hi))
    assert fixed["dropped"] == 1 and fixed["constant"] == 3
    for i in (0, 2, 3):
        name = space.searched[i]
        assert fixed[name] != uncorrected[name]
        previous = np.nextafter(fixed[name], uncorrected[name])
        var = spec.candidate(name)
        prev = to_u(previous, var.lower, var.upper, name in space.log)
        assert not lo[i] <= prev <= hi[i]
    narrow = Space(
        SearchSpec(
            (Candidate("x", 1.0, np.nextafter(1.0, 2.0), 1.0),),
            (ObjectiveSpec("f1"), ObjectiveSpec("f2")),
            (),
        )
    )
    _, actual = comparison._restore_in_box(
        narrow, np.array([0.5]), np.array([0.4]), np.array([0.6])
    )
    assert not 0.4 <= actual[0] <= 0.6


@pytest.mark.parametrize("upper_threshold,first_works", [(0.2, True), (0.52, False)])
def test_mixed_nonfinite_scores_do_not_discard_other_starts_or_leaves(
    numeric_env, monkeypatch, upper_threshold, first_works
):
    import torch
    from sklearn.svm import SVC

    from sketch2sim.optim.engine import acquisition, designs
    from sketch2sim.optim.engine.harness.partition import Leaf, constrained_candidate

    class LogScore(torch.nn.Module):
        def forward(self, X):
            x = X.squeeze(-2)[..., 0]
            value = -(x - 0.5471032723).square()
            return torch.where(
                x < upper_threshold, torch.full_like(value, float("-inf")), value
            )

    monkeypatch.setattr(acquisition, "LogNEHVIWithFeasibility", lambda m: LogScore())
    cloud = np.array(
        [[0.05], [0.14], [0.23], [0.32], [0.41], [0.5], [0.59], [0.68], [0.77], [0.86]]
    )
    monkeypatch.setattr(designs, "sobol_points", lambda *a: cloud)
    training = np.array([[0.1], [0.3], [0.75], [0.95]])
    svm = SVC(C=10, gamma="scale").fit(training, [0, 0, 1, 1])
    leaves = [
        Leaf(str(i), ((svm, bool(i)),), np.array([i]), 2, "test", Fraction(1), 0)
        for i in (0, 1)
    ]
    x, _, attempts = constrained_candidate(
        object(),
        leaves,
        np.empty((0, 1)),
        np.array([0.0]),
        np.array([1.0]),
        {},
        123,
        lambda p: ({"x": float(p[0])}, p.copy()),
    )
    assert attempts[0]["feasible_starts"] == 6
    assert attempts[0]["finite_starts"] == (4 if first_works else 0)
    assert len(attempts[0]["invalid_starts"]) == (2 if first_works else 6)
    assert all(v["value"] == "-inf" for v in attempts[0]["invalid_starts"])
    assert attempts[-1]["path"] == ("0" if first_works else "1")
    assert leaves[0 if first_works else 1].contains(np.array([[x["x"]]]))[0]
    if not first_works:
        assert x["x"] == pytest.approx(0.5471032723, abs=2e-7)


def test_all_observed_start_values_invalid_is_distinct_from_an_invalid_model(
    numeric_env, monkeypatch
):
    import torch
    from sklearn.svm import SVC

    from sketch2sim.optim.engine import acquisition, designs
    from sketch2sim.optim.engine.harness.partition import (
        Leaf,
        NoLeafCandidate,
        constrained_candidate,
    )

    class Invalid(torch.nn.Module):
        def forward(self, X):
            return torch.full(X.shape[:-2], float("nan"), dtype=X.dtype)

    x = np.array([[0.1], [0.2], [0.8], [0.9]])
    svm = SVC(C=10, gamma="scale").fit(x, [0, 0, 1, 1])
    leaves = [
        Leaf(str(i), ((svm, bool(i)),), np.array([i]), 2, "test", Fraction(1), 0)
        for i in (0, 1)
    ]
    monkeypatch.setattr(designs, "sobol_points", lambda *a: x)
    args = (
        object(),
        leaves,
        np.empty((0, 1)),
        np.array([0.0]),
        np.array([1.0]),
        {},
        12,
        lambda p: (p, p),
    )
    monkeypatch.setattr(acquisition, "LogNEHVIWithFeasibility", lambda m: Invalid())
    with pytest.raises(
        NoLeafCandidate, match="no finite acquisition at any observed"
    ) as error:
        constrained_candidate(*args)
    assert [a["finite_starts"] for a in error.value.attempts] == [0, 0]

    def broken(_):
        raise ValueError("invalid model construction")

    monkeypatch.setattr(acquisition, "LogNEHVIWithFeasibility", broken)
    with pytest.raises(ValueError, match="invalid model construction"):
        constrained_candidate(*args)


@pytest.mark.parametrize("power", [-600, 600])
def test_public_dyadic_union_is_axis_invariant_for_extreme_rectangles(power):
    from itertools import permutations

    widths = np.array([2.0**power, 2.0**power, 2.0**-power])
    for order in permutations(range(3)):
        w = widths[list(order)]
        ref = 3 * w
        origin = ref - w
        assert (
            exact_covered_volume([origin, origin + w / 2], ref) == Fraction(2) ** power
        )
    assert exact_covered_volume([], [1.0, -1.0]) == 0
    assert exact_covered_volume([[-3.0, 2.0], [-2.0, 1.0]], [-1, 3]) == 3


@pytest.mark.parametrize(
    "front,reference",
    [
        ([[0, 1], [np.nan, 0]], [0, 0]),
        ([[0, 1]], [0, np.inf]),
        ([[False, True]], [1, 2]),
        ([[0, 1, 2]], [1, 2]),
        ([], [1]),
        ([1, 2], [1, 2]),
        ([[0, 1]], ["1", "2"]),
    ],
)
def test_public_dyadic_union_refuses_unusable_inputs(front, reference):
    with pytest.raises(ValueError):
        exact_covered_volume(front, reference)


def _scripted_decision11_source(
    name,
    arm,
    seed,
    *,
    paid=1000,
    improvement=1,
    native_payoff=5.0,
    summary=None,
    sealed=True,
    problem=None,
    changed_controls=None,
    truncated_design=False,
):
    """Seal scripted values on seed-derived design coordinates. Never call an objective."""
    from sketch2sim.optim.engine.harness.provenance import begin_harness_run
    from sketch2sim.optim.engine.harness.results import BenchmarkRun
    from sketch2sim.optim.engine.reference import search_reference

    problem = problem or comparison.PROBLEMS[name]
    spec = problem.spec()
    initial = {c.id: c.initial for c in spec.candidates}
    objectives = [o.id for o in spec.objectives]
    required = spec.gp_slacks if spec.required_slacks is None else spec.required_slacks
    slacks = dict.fromkeys(required, 1.0)
    gate = {"status": "ok", "slacks": slacks, "scaled_slacks": slacks}
    native = arm == "nsga2"
    settings = comparison.OptimizerSettings(
        solve_budget=1000,
        morris_r=10,
        sobol_factor=2,
        hv_window=30,
        hv_plateau_pct=1.0,
        seed=seed,
    )
    if native:
        controls = comparison._native_controls(problem, 1000)
    else:
        controls = comparison._bo_controls(
            settings, comparison._DensifyPopulations(ORIGINS, ORIGINS), arm
        )
    controls.update(changed_controls or {})
    rows = []
    with begin_harness_run(problem, arm=arm, seed=seed, settings=controls) as manifest:

        def add(x, origin, value):
            row = {
                "eval_id": len(rows) + 1,
                "base_case_id": manifest.problem_sha256,
                "run_id": manifest.source_run_id,
                "origin": origin,
                "x": x,
                "gate": gate,
                "metrics": dict.fromkeys(objectives, value),
            }
            rows.append(row)
            return row

        details = {"evidence_kind": "scripted arithmetic fixture"}
        if native:
            if paid:
                base = add(initial, "nsga2", 10.0)
                base["design_role"] = "base"
        else:
            seen = {}

            def design_row(request):
                key = tuple(request.x[k] for k in initial)
                if key in seen:
                    return comparison.Evaluation(seen[key], served=True)
                row = add(request.x, request.origin, 10.0 if not rows else 11.0)
                seen[key] = row
                return comparison.Evaluation(row, served=False)

            recipe = comparison._AnalyticalDesign(
                design_row,
                lambda: rows,
                base_case_id=manifest.problem_sha256,
                spec=spec,
                settings=settings,
                record=comparison.SearchRecord(None),
                screening_metric_ids=objectives,
            )
            recipe.build_design()
            if truncated_design:
                del rows[2:]
            reference, frame = search_reference(
                rows, manifest.problem_sha256, spec.objectives, required_slacks=required
            )
            details.update(
                terminal="scripted budget" if paid == 1000 else "scripted early stop",
                design_prefix_end_eval_id=rows[-1]["eval_id"],
                design_inputs={
                    "candidate_order": list(initial),
                    "searched_order": list(recipe.space.searched),
                    "kept_order": list(recipe.space.kept),
                    "log_axes": [
                        k for k in recipe.space.searched if k in recipe.space.log
                    ],
                },
                e4=recipe.e4.as_json(),
                reference=reference.as_json(),
                frame=frame.as_json(),
            )
        # Distinct fixture coordinates after the design. The native comparator beats both BO arms.
        payoff = (
            native_payoff
            if native
            else 7.0
            if arm == comparison.PLAIN
            else 7.0 - improvement
        )
        origin = "nsga2" if native else "densify"
        design_count = len(rows)
        first = spec.candidates[0]
        for index in range(design_count, paid):
            x = {
                **initial,
                first.id: first.lower
                + (first.upper - first.lower) * (index + 0.314) / 1002,
            }
            row = add(x, origin, payoff)
            if index == design_count:
                row.update(
                    gate={"status": "failed", "slacks": None, "scaled_slacks": None},
                    metrics={},
                )
            if not native and index == design_count + 1:
                rows.append({**row, "eval_id": len(rows) + 1, "origin": "eps_pair"})
        for row in rows:
            manifest.observe(row)
        _, _, record = manifest.finish(rows, summary or {}, details, complete=sealed)
    return BenchmarkRun(record, rows, True)


@pytest.fixture(scope="module")
def scripted_decision11():
    # Freeze the installed sources and versions for the scripted arithmetic fixture.
    from sketch2sim.optim.engine.harness import provenance

    with pytest.MonkeyPatch.context() as fixed:
        captured_sources = provenance._sources()
        captured_versions = provenance._versions()
        fixed.setattr(provenance, "_sources", lambda: captured_sources)
        fixed.setattr(provenance, "_versions", lambda: captured_versions)
        runs = {}
        roster = {name: {} for name in comparison.PROBLEMS}
        for name in comparison.PROBLEMS:
            for seed in comparison.DECISION11_SEEDS:
                for arm in (comparison.PLAIN, comparison.PARTITION, "nsga2"):
                    improvement = 1 if name != "c2dtlz2" and seed < 3 else -1
                    run = _scripted_decision11_source(
                        name, arm, seed, improvement=improvement
                    )
                    runs[name, arm, seed] = run
                    roster[name][arm, seed] = run.run_record["provenance"][
                        "input_sha256"
                    ]
        yield runs, roster


def test_provisional_decision11_votes_on_measured_endpoints_in_problem_units(
    scripted_decision11,
):
    runs, roster = scripted_decision11
    result = comparison.provisional_decision11(
        list(reversed(runs.values())), expected=roster
    )
    assert result["provisional"] and result["entire_roster_has_endpoints"]
    assert result["evidence_basis"] == "scripted arithmetic fixture"
    assert result["roster_coverage"] == {
        "scheduled": 45,
        "paid_to_budget": 45,
        "measured_hv": 45,
    }
    assert result["bo_pairs_with_endpoint"] == result["bo_pairs_scheduled"] == 15
    assert result["outcome"] == "no_replacement" and result["winner"] is None
    assert result["primary_arms"] == [comparison.PARTITION, comparison.PLAIN, "nsga2"]
    assert "not paired" in result["seed_pairing"]["nsga2"]
    assert result["comparisons"]["nsga2"]["vote_counts"]["nsga2"] == 3
    assert result["comparisons"]["nsga2"]["pairs_with_endpoint"] == 15
    assert result["comparisons"][comparison.PLAIN]["pairs_with_endpoint"] == 15
    assert result["vote_counts"] == {
        comparison.PARTITION: 2,
        comparison.PLAIN: 1,
        "tie": 0,
        "incomplete": 0,
    }
    positive = 0
    for name, problem in result["problems"].items():
        assert problem["reference"]["values"] == dict.fromkeys(
            comparison.PROBLEMS[name].objective_ids, 11.1
        )
        design_rows = sum(
            row["origin"] in ("base", "screening", "init")
            or row.get("design_role") == "base"
            for (problem_name, _, _), run in runs.items()
            if problem_name == name
            for row in run.rows
        )
        assert len(problem["reference_sources"]) == design_rows
        assert problem["paired_bo"]["status"] == "matched"
        assert problem["arms"] == dict.fromkeys(
            (comparison.PARTITION, comparison.PLAIN, "nsga2"),
            {"scheduled": 5, "paid_to_budget": 5, "measured_hv": 5},
        )
        differences = [s["partition_minus_plain_hv"] for s in problem["seeds"]]
        assert sorted(differences)[2] == problem["median_partition_minus_plain_hv"]
        native_differences = [s["partition_minus_nsga2_hv"] for s in problem["seeds"]]
        native = problem["comparisons"]["nsga2"]
        assert native["vote"] == "nsga2" and native["pairs_with_endpoint"] == 5
        assert native["median_difference"] == sorted(native_differences)[2] < 0
        assert problem["population_scope"] == "plan"
        positive += sum(d > 0 for d in differences)
        for pair in problem["seeds"]:
            assert pair["arms"][comparison.PLAIN]["paid"] == 1000
            assert pair["common_prefix_diagnostic"] is None
            native = pair["arms"]["nsga2"]["pooled_hv_at_budget"]
            assert all(
                native > pair["arms"][arm]["pooled_hv_at_budget"]
                for arm in (comparison.PLAIN, comparison.PARTITION)
            )
            assert pair["partition_minus_nsga2_hv"] == (
                pair["arms"][comparison.PARTITION]["pooled_hv_at_budget"] - native
            )
            assert pair["arms"][comparison.PARTITION]["source_status"] == "complete"
    assert (
        positive == 6
    )  # The two plain-BO problem wins came from six positive seed differences.


def test_provisional_decision11_short_endpoints_and_full_denominators(
    scripted_decision11,
):
    runs, roster = scripted_decision11
    altered = runs.copy()
    native_summary = {"stop_rule": comparison.nsga2.STOP_NO_OFFSPRING}
    short = _scripted_decision11_source(
        "vehicle_safety", "nsga2", 4, paid=930, summary=native_summary
    )
    altered["vehicle_safety", "nsga2", 4] = short
    source_id = short.run_record["provenance"]["source_run_id"]
    result = comparison.provisional_decision11(
        list(altered.values()), expected=roster, summaries={source_id: native_summary}
    )
    baseline = result["problems"]["vehicle_safety"]
    assert (
        result["bo_pairs_with_endpoint"] == 15
        and not result["entire_roster_has_endpoints"]
    )
    assert result["winner"] is None and result["outcome"] == "inconclusive_incomplete"
    native = baseline["seeds"][4]["arms"]["nsga2"]
    assert native["design_complete"] and native["paid"] == 930
    assert native["terminal"] == comparison.nsga2.STOP_NO_OFFSPRING
    assert comparison.nsga2.STOP_NO_OFFSPRING in native["endpoint_reason"]
    assert baseline["seeds"][4]["partition_minus_nsga2_hv"] is None
    assert baseline["comparisons"]["nsga2"]["vote"] == "incomplete"
    assert baseline["comparisons"][comparison.PLAIN]["vote"] == comparison.PARTITION
    assert result["comparisons"]["nsga2"]["pairs_with_endpoint"] == 14
    assert any(s["source_run_id"] == source_id for s in baseline["reference_sources"])
    with pytest.raises(ValueError, match="summary"):
        comparison.provisional_decision11(
            [short], expected=roster, summaries={source_id: {"stop_rule": "changed"}}
        )
    assert baseline["arms"]["nsga2"] == {
        "scheduled": 5,
        "paid_to_budget": 4,
        "measured_hv": 4,
    }
    assert baseline["seeds"][4]["arms"]["nsga2"]["pooled_hv_at_budget"] is None

    altered["branin_currin", comparison.PARTITION, 0] = _scripted_decision11_source(
        "branin_currin", comparison.PARTITION, 0, paid=930
    )
    partial = comparison.provisional_decision11(list(altered.values()), expected=roster)
    assert partial["winner"] is None and partial["outcome"] == "inconclusive_incomplete"
    assert (
        partial["bo_pairs_with_endpoint"] == 14 and partial["bo_pairs_scheduled"] == 15
    )
    no_summary = partial["problems"]["vehicle_safety"]["seeds"][4]["arms"]["nsga2"]
    assert no_summary["paid"] == 930 and no_summary["terminal"] is None
    assert "stop rule unavailable" in no_summary["endpoint_reason"]
    p = partial["problems"]["branin_currin"]
    assert p["bo_pairs_paid_to_budget"] == p["bo_pairs_with_endpoint"] == 4
    assert p["median_partition_minus_plain_hv"] is None
    pair = p["seeds"][0]
    a, b = pair["arms"][comparison.PARTITION], pair["arms"][comparison.PLAIN]
    assert pair["partition_minus_plain_hv"] is None
    assert a["paid"] == 930 and a["terminal"] == "scripted early stop"
    assert a["pooled_hv_at_budget"] is a["published_hv_at_budget"] is None
    assert b["paid"] == 1000 and b["pooled_hv_at_budget"] > 0
    prefix = pair["common_prefix_diagnostic"]
    assert (
        prefix["paid"] == 930
        and prefix["pooled_hv"][comparison.PARTITION]
        > prefix["pooled_hv"][comparison.PLAIN]
    )


def test_provisional_decision11_missing_design_withholds_reference_and_seal_is_checked(
    scripted_decision11,
):
    runs, roster = scripted_decision11
    key = "branin_currin", "nsga2", 0
    sample = runs[key]
    remaining = [r for slot, r in runs.items() if slot != key and slot[0] == key[0]]
    result = comparison.provisional_decision11(remaining, expected=roster)
    p = result["problems"][key[0]]
    assert (
        p["reference"] is None
        and p["bo_pairs_paid_to_budget"] == 5
        and p["bo_pairs_with_endpoint"] == 0
    )
    assert p["arms"][comparison.PLAIN] == {
        "scheduled": 5,
        "paid_to_budget": 5,
        "measured_hv": 0,
    }
    pair = p["seeds"][0]
    assert (
        pair["arms"]["nsga2"]["source_status"] == "missing"
        and pair["arms"]["nsga2"]["paid"] is None
    )
    assert pair["arms"][comparison.PLAIN]["published_hv_at_budget"] is not None
    assert pair["common_prefix_diagnostic"] is None
    assert (
        result["bo_pairs_scheduled"] == 15
        and result["outcome"] == "inconclusive_incomplete"
    )

    unsealed = _scripted_decision11_source(*key, paid=8, sealed=False)
    rejected = comparison.provisional_decision11([unsealed], expected=roster)
    incomplete = rejected["problems"][key[0]]["seeds"][0]["arms"]["nsga2"]
    assert incomplete["source_status"] == "incomplete" and incomplete["paid"] is None
    assert incomplete["unverified_retained_rows"] == 8

    bad_rows = list(sample.rows)
    bad_rows[-1] = {**bad_rows[-1], "metrics": {}}
    bad = comparison.BenchmarkRun(sample.run_record, bad_rows, True)
    with pytest.raises(ValueError, match="provenance"):
        comparison.provisional_decision11([bad], expected=roster)
    with pytest.raises(ValueError, match="multiple scheduled executions"):
        comparison.provisional_decision11([sample, sample], expected=roster)
    wrong_roster = {name: slots.copy() for name, slots in roster.items()}
    del wrong_roster["vehicle_safety"][comparison.PLAIN, 4]
    with pytest.raises(ValueError, match="declare all three arms"):
        comparison.provisional_decision11([], expected=wrong_roster)


@pytest.mark.parametrize(
    ("plain", "native", "outcome"),
    [
        ((2, 0, 1, 0), (2, 0, 1, 0), "winner"),
        ((3, 0, 0, 0), (3, 0, 0, 0), "winner"),
        ((2, 1, 0, 0), (3, 0, 0, 0), "no_replacement"),
        ((3, 0, 0, 0), (2, 1, 0, 0), "no_replacement"),
        ((0, 0, 3, 0), (3, 0, 0, 0), "no_replacement"),
        ((3, 0, 0, 0), (0, 3, 0, 0), "no_replacement"),
        ((1, 0, 2, 0), (2, 0, 1, 0), "no_replacement"),
        ((2, 0, 1, 0), (2, 0, 0, 1), "inconclusive_incomplete"),
        ((1, 2, 0, 0), (2, 0, 0, 1), "inconclusive_incomplete"),
    ],
)
def test_provisional_decision11_whole_problem_votes(plain, native, outcome):
    votes = {
        arm: dict(zip((comparison.PARTITION, arm, "tie", "incomplete"), counts))
        for arm, counts in ((comparison.PLAIN, plain), ("nsga2", native))
    }
    assert comparison._decision11_outcome(votes) == outcome


def test_provisional_decision11_wins_both_comparisons_via_registered_endpoints(
    scripted_decision11,
):
    runs, roster = scripted_decision11
    qualifying = runs.copy()
    for name in comparison.PROBLEMS:
        for seed in comparison.DECISION11_SEEDS:
            # Two strictly positive medians and one exact tie against both arms.
            delta = 0 if name == "c2dtlz2" else 1
            qualifying[name, comparison.PARTITION, seed] = _scripted_decision11_source(
                name, comparison.PARTITION, seed, improvement=delta
            )
            qualifying[name, "nsga2", seed] = _scripted_decision11_source(
                name, "nsga2", seed, native_payoff=7.0
            )
    result = comparison.provisional_decision11(
        list(qualifying.values()), expected=roster
    )
    assert (
        result["provisional"]
        and result["evidence_basis"] == "scripted arithmetic fixture"
    )
    assert result["outcome"] == "winner" and result["winner"] == comparison.PARTITION
    for arm in (comparison.PLAIN, "nsga2"):
        counts = result["comparisons"][arm]["vote_counts"]
        assert counts == {comparison.PARTITION: 2, arm: 0, "tie": 1, "incomplete": 0}
    assert result["requires_owner_review"]


def test_provisional_decision11_rejects_genuine_small_budget_as_1000(
    scripted_decision11,
):
    run = run_diag("branin_currin", comparison.PLAIN, 3)
    assert run.summary["paid"] == 3
    _, fixture_roster = scripted_decision11
    roster = {name: slots.copy() for name, slots in fixture_roster.items()}
    roster["branin_currin"][comparison.PLAIN, 0] = run.run_record["provenance"][
        "input_sha256"
    ]
    with pytest.raises(ValueError, match="frozen evaluation limit"):
        comparison.provisional_decision11([run.benchmark_run()], expected=roster)


def test_provisional_decision11_exact_median_tie_and_nearby_vote(scripted_decision11):
    runs, roster = scripted_decision11
    # The arithmetic endpoints at two adjacent binary64 coordinates remain distinct.
    # Earlier stored observations are above both, so each endpoint moves the front.
    name = "branin_currin"
    cohort = {(a, s): r for (n, a, s), r in runs.items() if n == name}
    near = 7.0 - float(np.nextafter(7.0, 0.0))
    for seed, delta in enumerate([-1.0, -1.0, 0.0, 1.0, 1.0]):
        cohort[comparison.PARTITION, seed] = _scripted_decision11_source(
            name, comparison.PARTITION, seed, improvement=delta
        )
    tied = comparison.provisional_decision11(list(cohort.values()), expected=roster)
    p = tied["problems"][name]
    assert p["vote"] == "tie" and p["median_partition_minus_plain_hv"] == 0.0
    trace = p["seeds"][2]["arms"][comparison.PARTITION]
    assert trace["endpoint_status"] == "measured"
    assert (
        tied["settings_by_sha256"][trace["settings_sha256"]]["scope"]
        == "bounded analytical diagnostic"
    )
    cohort[comparison.PARTITION, 2] = _scripted_decision11_source(
        name, comparison.PARTITION, 2, improvement=near
    )
    partial = comparison.provisional_decision11(list(cohort.values()), expected=roster)
    p = partial["problems"][name]
    assert (
        p["vote"] == comparison.PARTITION and p["median_partition_minus_plain_hv"] > 0.0
    )
    assert partial["outcome"] == "inconclusive_incomplete"


def test_provisional_decision11_rejects_same_named_problem_and_coherent_wrong_methods(
    scripted_decision11,
):
    from dataclasses import replace

    _, roster = scripted_decision11
    name = "branin_currin"
    altered_problem = replace(comparison.PROBLEMS[name], failure=None)
    examples = [
        (
            "nsga2",
            {"paid": 0, "changed_controls": {"base_first": False, "pop_size": 4}},
            "registered decision-11 method",
        ),
        (
            "nsga2",
            {"paid": 2, "changed_controls": {"operators": {"sampling": "other"}}},
            "registered decision-11 method",
        ),
        (
            comparison.PLAIN,
            {"paid": 50, "problem": altered_problem},
            "registered scientific definition",
        ),
        (
            comparison.PLAIN,
            {"paid": 50, "changed_controls": {"morris_r": 2}},
            "registered decision-11 method",
        ),
        (
            comparison.PARTITION,
            {"paid": 50, "changed_controls": {"partition": {"kernel": "linear"}}},
            "registered decision-11 method",
        ),
    ]
    for arm, options, message in examples:
        run = _scripted_decision11_source(name, arm, 0, **options)
        attempted = {problem: slots.copy() for problem, slots in roster.items()}
        attempted[name][arm, 0] = run.run_record["provenance"]["input_sha256"]
        with pytest.raises(ValueError, match=message):
            comparison.provisional_decision11([run], expected=attempted)


def test_provisional_decision11_requires_observed_registered_design_on_all_arms(
    scripted_decision11,
):
    runs, roster = scripted_decision11
    name = "branin_currin"
    cohort = {(a, s): r for (n, a, s), r in runs.items() if n == name}
    for arm in (comparison.PLAIN, comparison.PARTITION):
        cohort[arm, 0] = _scripted_decision11_source(
            name, arm, 0, truncated_design=True
        )
    report = comparison.provisional_decision11(list(cohort.values()), expected=roster)[
        "problems"
    ][name]
    assert report["reference"] is None and not report["all_designs_complete"]
    for arm in (comparison.PLAIN, comparison.PARTITION):
        row = report["seeds"][0]["arms"][arm]
        assert row["paid"] == 1000 and row["endpoint_status"] == "reference_unavailable"
        assert "registered base/Morris/Sobol" in row["design_issue"]
        assert (
            row["published_hv_at_budget"] is not None
            and row["pooled_hv_at_budget"] is None
        )

    cohort = {(a, s): r for (n, a, s), r in runs.items() if n == name}
    cohort["nsga2", 0] = _scripted_decision11_source(name, "nsga2", 0, paid=0)
    absent_base = comparison.provisional_decision11(
        list(cohort.values()), expected=roster
    )["problems"][name]
    row = absent_base["seeds"][0]["arms"]["nsga2"]
    assert absent_base["reference"] is None and row["paid"] == 0
    assert row["design_issue"] == "the native arm has no observed initial base"
    assert row["last_observed"] is None and row["record_seal_present"]

    cohort[comparison.PARTITION, 1] = _scripted_decision11_source(
        name, comparison.PARTITION, 1, paid=80, sealed=False
    )
    interrupted = comparison.provisional_decision11(
        list(cohort.values()), expected=roster
    )["problems"][name]
    row = interrupted["seeds"][1]["arms"][comparison.PARTITION]
    assert row["source_status"] == "incomplete" and row["record_seal_present"]
    assert row["unverified_retained_rows"] == 81  # Includes a check.
    assert row["paid"] is None and row["last_observed"] is None


def test_provisional_decision11_preserves_both_unequal_observed_short_terminals(
    scripted_decision11,
):
    runs, roster = scripted_decision11
    name = "branin_currin"
    cohort = {(a, s): r for (n, a, s), r in runs.items() if n == name}
    for arm, end in (
        (comparison.PLAIN, 910),
        (comparison.PARTITION, 930),
        ("nsga2", 875),
    ):
        cohort[arm, 0] = _scripted_decision11_source(name, arm, 0, paid=end)
    report = comparison.provisional_decision11(list(cohort.values()), expected=roster)
    assert report["roster_coverage"] == {
        "scheduled": 45,
        "paid_to_budget": 12,
        "measured_hv": 12,
    }
    pair = report["problems"][name]["seeds"][0]
    assert pair["common_prefix_diagnostic"]["paid"] == 910
    for arm, end in (
        (comparison.PLAIN, 910),
        (comparison.PARTITION, 930),
        ("nsga2", 875),
    ):
        source = pair["arms"][arm]
        assert source["pooled_hv_at_budget"] is source["published_hv_at_budget"] is None
        assert source["last_observed"]["paid"] == end
        assert source["last_observed"]["pooled_hv"] > 0
        assert source["last_observed"]["published_hv"] is not None


def test_restricted_population_is_a_labelled_analytical_alternative(
    scripted_decision11,
):
    runs, roster = scripted_decision11
    name = "branin_currin"
    altered_roster = {n: slots.copy() for n, slots in roster.items()}
    cohort = []
    for (problem, arm, seed), run in runs.items():
        if problem != name:
            continue
        if arm != "nsga2":
            run = _scripted_decision11_source(
                name,
                arm,
                seed,
                changed_controls={"measured_origins": ["base", "init", "densify"]},
            )
            altered_roster[name][arm, seed] = run.run_record["provenance"][
                "input_sha256"
            ]
        cohort.append(run)
    result = comparison.provisional_decision11(cohort, expected=altered_roster)
    assert (
        result["problems"][name]["population_scope"]
        == "restricted analytical alternative"
    )
    assert result["problems"][name]["bo_pairs_with_endpoint"] == 5
    assert result["outcome"] == "analytical_alternative" and result["winner"] is None


def test_native_producer_stop_reason_survives_artifact_roundtrip(
    scripted_decision11, tmp_path, monkeypatch
):
    # Exercise the real native recorder on its analytical problem. Inject an exhausted
    # ask after two genuine evaluations, never a scheduled 1,000-evaluation experiment.
    native = comparison.nsga2
    original_factory = native._algorithm

    def early_stop_algorithm(*args):
        algorithm = original_factory(*args)
        original_ask = algorithm.ask
        calls = 0

        def ask():
            nonlocal calls
            calls += 1
            return original_ask()[:2] if calls == 1 else None

        monkeypatch.setattr(algorithm, "ask", ask)
        return algorithm

    monkeypatch.setattr(native, "_algorithm", early_stop_algorithm)
    name, seed = "branin_currin", 0
    folder = tmp_path / "native"
    native.run_nsga2(comparison.PROBLEMS[name], seed, 1000, out=folder)
    record = json.loads((folder / "run.json").read_text(encoding="utf-8"))
    rows = [
        json.loads(line)
        for line in (folder / "rows.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    summary = json.loads((folder / "summary.json").read_text(encoding="utf-8"))
    assert "terminal" not in record and summary["stop_rule"] == native.STOP_NO_OFFSPRING
    assert record["provenance"]["status"] == "complete" and len(rows) == 2
    _, roster = scripted_decision11
    source_id = record["provenance"]["source_run_id"]
    report = comparison.provisional_decision11(
        [comparison.BenchmarkRun(record, rows, True)],
        expected=roster,
        summaries={source_id: summary},
    )
    endpoint = report["problems"][name]["seeds"][seed]["arms"]["nsga2"]
    assert endpoint["design_complete"] and endpoint["paid"] == 2
    assert endpoint["terminal"] == native.STOP_NO_OFFSPRING
    assert endpoint["pooled_hv_at_budget"] is None
    assert report["outcome"] == "inconclusive_incomplete"
