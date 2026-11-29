"""Tests of the multi-objective harness problems
(sketch2sim.optim.engine.harness.multiobjective).

numpy and the harness's stand-in; torch and BoTorch 0.18.1 (each test that needs them
skips when absent) for the comparisons with BoTorch's own classes; SciPy and moocore
(skipped when absent) for two checks of the module's claims. No HYSYS, no Evaluator."""

from __future__ import annotations

import dataclasses
import itertools
import math

import numpy as np
import pytest

from sketch2sim.optim.engine.feasibility import is_feasible, total_violation
from sketch2sim.optim.engine.harness.multiobjective import (
    BRANIN_CURRIN,
    BRANIN_CURRIN_MAX_HV,
    BRANIN_CURRIN_REF_POINT,
    C2DTLZ2,
    C2DTLZ2_DIM,
    C2DTLZ2_MAX_HV,
    C2DTLZ2_OBJECTIVES,
    C2DTLZ2_RADIUS,
    C2DTLZ2_REF_POINT,
    C2DTLZ2_SLACK_SCALE,
    FAILURE_SHARE,
    NOFAIL_SUFFIX,
    PROBLEMS,
    VEHICLE_SAFETY,
    VEHICLE_SAFETY_BOX_MINIMA,
    VEHICLE_SAFETY_BOX_MINIMIZERS,
    VEHICLE_SAFETY_MAX_HV,
    VEHICLE_SAFETY_REF_POINT,
    CentralBall,
    DistanceSumAbove,
    MultiObjectiveProblem,
    objective_ids,
    vehicle_safety,
)
from sketch2sim.optim.engine.harness.problems import BASE_U, Outcome, all_problems
from sketch2sim.optim.engine.harness.standin import CRASH_LABEL, StandInEvaluator
from sketch2sim.optim.engine.problems import ProblemError
from sketch2sim.optim.engine.space import Candidate, ObjectiveSpec
from sketch2sim.optim.evaluator import Request

BASES = (VEHICLE_SAFETY, BRANIN_CURRIN, C2DTLZ2)
ALL = tuple(PROBLEMS.values())
SEED = 20261128

# numpy against torch, both in double precision: a few ulps apart (measured: 6e-16
# relative on 2000 points), and C2DTLZ2's f1 is about 6e-17 at x1 = 1
BOTORCH_TOLERANCE = 1e-12
# point 14 gives VehicleSafety's box minima to six decimals (f1 is 1661.7078225)
ROUNDED_MINIMUM = 1e-6
MONTE_CARLO_POINTS = 200_000
# each failure share within 0.02 of 0.2; 2 x 10^5 points give a standard error of 0.0009
SHARE_TOLERANCE = 0.02

# (dim, lower, upper, initial at u = 0.25, objective ids, GP slacks)
EXPECTED_SPEC = {
    "vehicle_safety": (5, 1.0, 3.0, 1.5, ("f1", "f2", "f3"), ()),
    "branin_currin": (2, 0.0, 1.0, 0.25, ("f1", "f2"), ()),
    "c2dtlz2": (12, 0.0, 1.0, 0.25, ("f1", "f2"), ("c",)),
}


def _base_name(problem: MultiObjectiveProblem) -> str:
    return problem.name.removesuffix(NOFAIL_SUFFIX)


def _botorch():
    torch = pytest.importorskip("torch")
    pytest.importorskip("botorch")
    from botorch.test_functions import multi_objective

    return torch, multi_objective


def _botorch_problem(classes, name: str):
    if name == "vehicle_safety":
        return classes.VehicleSafety()
    if name == "branin_currin":
        return classes.BraninCurrin()
    return classes.C2DTLZ2(dim=C2DTLZ2_DIM, num_objectives=C2DTLZ2_OBJECTIVES)


def _at_g(g: float, x1: np.ndarray) -> np.ndarray:
    """C2DTLZ2 points at position x1 whose 11 distance inputs give g."""
    x = np.empty((len(x1), C2DTLZ2_DIM))
    x[:, 0] = x1
    x[:, 1:] = 0.5 + math.sqrt(g / (C2DTLZ2_DIM - 1))
    return x


# -- the registry and the spec ---------------------------------------------------------


def test_problems_by_name_and_their_nofail_variants() -> None:
    assert list(PROBLEMS) == [
        "vehicle_safety",
        "vehicle_safety_nofail",
        "branin_currin",
        "branin_currin_nofail",
        "c2dtlz2",
        "c2dtlz2_nofail",
    ]
    for base in BASES:
        assert PROBLEMS[base.name] is base
        nofail = PROBLEMS[base.name + NOFAIL_SUFFIX]
        assert base.failure is not None and nofail.failure is None
        for f in dataclasses.fields(base):
            if f.name not in ("name", "failure"):
                assert getattr(nofail, f.name) is getattr(base, f.name)
    assert all(math.isnan(p.optimum) for p in ALL)
    assert objective_ids(3) == ("f1", "f2", "f3")


def test_all_problems_picks_up_the_module() -> None:
    found = all_problems()
    for name, problem in PROBLEMS.items():
        assert found[name] is problem


@pytest.mark.parametrize("problem", ALL, ids=lambda p: p.name)
def test_spec_lists_the_candidates_objectives_and_gp_slacks(
    problem: MultiObjectiveProblem,
) -> None:
    dim, lower, upper, initial, objectives, slacks = EXPECTED_SPEC[_base_name(problem)]
    spec = problem.spec()
    assert problem.dim == dim
    assert spec.candidates == tuple(
        Candidate(f"x{i + 1}", lower, upper, initial, True) for i in range(dim)
    )
    assert spec.objectives == tuple(ObjectiveSpec(i, "min") for i in objectives)
    assert spec.gp_slacks == slacks
    assert spec.purity_min is None
    assert spec.held == {f"x{i + 1}": initial for i in range(dim)}
    assert np.array_equal(
        problem.from_unit(np.full(dim, BASE_U)), np.full(dim, initial)
    )


# -- the objectives and the constraint against BoTorch ---------------------------------


@pytest.mark.parametrize("problem", BASES, ids=lambda p: p.name)
def test_objectives_match_botorch_at_20_seeded_points(
    problem: MultiObjectiveProblem,
) -> None:
    torch, classes = _botorch()
    theirs = _botorch_problem(classes, problem.name)
    assert problem.lower == tuple(theirs.bounds[0].tolist())
    assert problem.upper == tuple(theirs.bounds[1].tolist())
    rng = np.random.default_rng(SEED)
    x = problem.from_unit(rng.random((20, problem.dim)))
    # forward with noise_std None and negate False: the noiseless, minimized values
    expected = theirs(torch.tensor(x, dtype=torch.double)).numpy()
    assert expected.shape == (20, len(problem.objective_ids))
    np.testing.assert_allclose(
        problem.objective_values(x),
        expected,
        rtol=BOTORCH_TOLERANCE,
        atol=BOTORCH_TOLERANCE,
    )
    nofail = PROBLEMS[problem.name + NOFAIL_SUFFIX]
    for point, values in zip(x, expected, strict=True):
        outcome = nofail.evaluate(point)
        got = [outcome.objectives[i] for i in problem.objective_ids]
        np.testing.assert_allclose(
            got, values, rtol=BOTORCH_TOLERANCE, atol=BOTORCH_TOLERANCE
        )


def test_branin_currin_matches_botorch_on_the_edges_of_the_box() -> None:
    torch, classes = _botorch()
    # x2 = 0 is Currin's limit 1 of 1 - exp(-1 / (2 x2)), which torch's exp(-inf) gives
    x = np.array([[0.3, 0.0], [0.0, 0.0], [1.0, 0.0], [0.0, 1.0], [1.0, 1.0]])
    expected = classes.BraninCurrin()(torch.tensor(x, dtype=torch.double)).numpy()
    np.testing.assert_allclose(
        BRANIN_CURRIN.objective_values(x),
        expected,
        rtol=BOTORCH_TOLERANCE,
        atol=BOTORCH_TOLERANCE,
    )
    assert BRANIN_CURRIN.objective_values((0.0, 0.0))[1] == 3.0


def test_branin_currin_follows_botorchs_code_not_its_docstring() -> None:
    # at (0.5, 0.5) the docstring's two Branin misprints almost cancel; here they do not
    x1, x2 = 0.2, 0.8
    z1, z2 = 15 * x1 - 5, 15 * x2
    b, c, t = 5.1 / (4 * math.pi**2), 5 / math.pi, 1 / (8 * math.pi)
    branin = (z2 - b * z1**2 + c * z1 - 6) ** 2 + 10 * (1 - t) * math.cos(z1) + 10
    factor = 1 - math.exp(-1 / (2 * x2))
    numerator = 2300 * x1**3 + 1900 * x1**2 + 2092 * x1 + 60
    denominator = 100 * x1**3 + 500 * x1**2 + 4 * x1 + 20
    currin = factor * numerator / denominator
    values = BRANIN_CURRIN.objective_values((x1, x2))
    assert values == pytest.approx([branin, currin], rel=1e-14)
    # the docstring's "- 5" without "+ 10", and its denominator without brackets
    docstring_branin = (z2 - b * z1**2 + c * z1 - 5) ** 2 + 10 * (1 - t) * math.cos(z1)
    docstring_currin = factor * numerator / 100 * x1**3 + 500 * x1**2 + 4 * x1 + 20
    assert abs(values[0] - docstring_branin) > 1.0
    assert abs(values[1] - docstring_currin) > 1.0


def test_c2dtlz2_slack_and_its_sign_match_botorchs_evaluate_slack() -> None:
    torch, classes = _botorch()
    theirs = classes.C2DTLZ2(dim=C2DTLZ2_DIM, num_objectives=C2DTLZ2_OBJECTIVES)
    rng = np.random.default_rng(SEED)
    on_front = _at_g(0.0, np.linspace(0.0, 1.0, 21))
    x = np.vstack([rng.random((20, C2DTLZ2_DIM)), on_front])
    expected = theirs.evaluate_slack(torch.tensor(x, dtype=torch.double)).numpy()
    mine = C2DTLZ2.slack_values(x)
    assert mine.shape == expected.shape == (41, 1)
    np.testing.assert_allclose(
        mine, expected, rtol=BOTORCH_TOLERANCE, atol=BOTORCH_TOLERANCE
    )
    # BoTorch's sign: a slack >= 0 is met
    assert np.array_equal(mine >= 0, expected >= 0)
    assert np.array_equal(
        theirs.is_feasible(torch.tensor(x, dtype=torch.double)).numpy(),
        mine[:, 0] >= 0,
    )
    assert 0 < int(np.sum(expected >= 0)) < len(x)
    nofail = PROBLEMS["c2dtlz2_nofail"]
    for point, (slack,) in zip(x, mine, strict=True):
        # one point against a batch: numpy may sum g in another order (an ulp)
        outcome = nofail.evaluate(point)
        assert outcome.slacks == {"c": pytest.approx(slack, rel=1e-14, abs=1e-15)}
        assert outcome.scaled_slacks == {"c": outcome.slacks["c"] / C2DTLZ2_SLACK_SCALE}


def test_c2dtlz2_feasible_arcs_on_the_front_are_botorchs() -> None:
    # on g = 0, f = (cos q, sin q) with q = x1 pi / 2: min1 <= 0 near either end, for q
    # up to acos(1 - r^2 / 2); BoTorch's min2 subtracts 2 r^2, so the central arc is
    # |q - pi / 4| <= acos(1 - r^2) (pymoo's single r^2 would give acos(1 - r^2 / 2))
    r = C2DTLZ2_RADIUS
    end = math.acos(1 - r**2 / 2) / (math.pi / 2)
    centre = math.acos(1 - r**2) / (math.pi / 2)
    assert end == pytest.approx(0.12753, abs=1e-5)
    assert centre == pytest.approx(0.18067, abs=1e-5)
    x1 = np.linspace(0.0, 1.0, 1001)
    edges = np.array([end, 0.5 - centre, 0.5 + centre, 1 - end])
    clear = np.min(np.abs(x1[:, np.newaxis] - edges), axis=1) > 1e-6
    inside = (x1 <= end) | (np.abs(x1 - 0.5) <= centre) | (x1 >= 1 - end)
    feasible = C2DTLZ2.slack_values(_at_g(0.0, x1))[:, 0] >= 0
    assert np.array_equal(feasible[clear], inside[clear])


def test_c2dtlz2_failure_region_holds_no_feasible_point() -> None:
    # a feasible point has g <= sqrt(2) r, and the bound is tight at x1 = 0.5
    bound = math.sqrt(2) * C2DTLZ2_RADIUS
    x1 = np.linspace(0.0, 1.0, 1001)
    assert np.max(C2DTLZ2.slack_values(_at_g(bound - 1e-3, x1))) > 0
    for g in (bound + 1e-6, C2DTLZ2.failure.limit + 1e-6, 1.5, 2.0, 2.75):
        assert np.max(C2DTLZ2.slack_values(_at_g(g, x1))) < 0
    assert np.all(C2DTLZ2.crashes(_at_g(C2DTLZ2.failure.limit + 1e-6, x1)))
    assert not np.any(C2DTLZ2.crashes(_at_g(bound, x1)))


# -- the failure regions ---------------------------------------------------------------


def test_failure_regions_are_point_14s_open_regions() -> None:
    assert VEHICLE_SAFETY.failure == CentralBall(0.5201)
    assert BRANIN_CURRIN.failure == CentralBall(0.2523)
    assert C2DTLZ2.failure == DistanceSumAbove(11, 1.1251)
    assert FAILURE_SHARE == 0.2
    # the boundary converges: |(1, 0.5) - 0.5| = 0.5 exactly, (0 - 0.5)^2 = 0.25 exactly
    assert not CentralBall(0.5)(np.array([[1.0, 0.5]]))[0]
    assert CentralBall(0.5)(np.array([[0.9, 0.5]]))[0]
    assert not DistanceSumAbove(1, 0.25)(np.array([[0.0]]))[0]
    assert DistanceSumAbove(1, 0.24)(np.array([[0.0]]))[0]


@pytest.mark.parametrize("problem", BASES, ids=lambda p: p.name)
def test_failure_share_by_monte_carlo_is_a_fifth(
    problem: MultiObjectiveProblem,
) -> None:
    rng = np.random.default_rng(SEED)
    u = rng.random((MONTE_CARLO_POINTS, problem.dim))
    share = float(np.mean(problem.crashes(u)))
    assert abs(share - FAILURE_SHARE) <= SHARE_TOLERANCE
    assert not np.any(PROBLEMS[problem.name + NOFAIL_SUFFIX].crashes(u))


@pytest.mark.parametrize("problem", BASES, ids=lambda p: p.name)
def test_failure_regions_miss_the_box_minima_and_the_base_point(
    problem: MultiObjectiveProblem,
) -> None:
    assert len(problem.box_minima) == len(problem.box_minimizers)
    assert len(problem.box_minima) == len(problem.objective_ids)
    for j, minimizers in enumerate(problem.box_minimizers):
        assert minimizers
        for point in minimizers:
            assert not problem.crashes(problem.to_unit(point))
            assert not problem.evaluate(np.asarray(point)).crashed
            value = problem.objective_values(point)[j]
            assert value == pytest.approx(problem.box_minima[j], abs=ROUNDED_MINIMUM)
    base_u = np.full(problem.dim, BASE_U)
    assert not problem.crashes(base_u)
    assert not problem.evaluate(problem.from_unit(base_u)).crashed


@pytest.mark.parametrize("problem", BASES, ids=lambda p: p.name)
def test_no_sampled_point_lies_below_the_box_minima(
    problem: MultiObjectiveProblem,
) -> None:
    rng = np.random.default_rng(SEED)
    values = problem.objective_values(
        problem.from_unit(rng.random((100_000, problem.dim)))
    )
    assert np.all(
        values.min(axis=0) >= np.asarray(problem.box_minima) - ROUNDED_MINIMUM
    )


def test_vehicle_safety_box_minima_hold_against_a_local_search() -> None:
    optimize = pytest.importorskip("scipy.optimize")
    assert VEHICLE_SAFETY_BOX_MINIMA == (1661.707822, 6.1428, 0.0394)
    corners = np.array(list(itertools.product((1.0, 3.0), repeat=5)))
    at_corners = VEHICLE_SAFETY.objective_values(corners)
    rng = np.random.default_rng(SEED)
    starts = VEHICLE_SAFETY.from_unit(rng.random((30, 5)))
    bounds = list(zip(VEHICLE_SAFETY.lower, VEHICLE_SAFETY.upper, strict=True))
    for j, minimum in enumerate(VEHICLE_SAFETY_BOX_MINIMA):
        best = corners[int(np.argmin(at_corners[:, j]))]
        assert (tuple(best),) == VEHICLE_SAFETY_BOX_MINIMIZERS[j]
        assert at_corners[:, j].min() == pytest.approx(minimum, abs=ROUNDED_MINIMUM)
        for start in starts:
            result = optimize.minimize(
                lambda z, j=j: float(vehicle_safety(z[np.newaxis, :])[0, j]),
                start,
                method="L-BFGS-B",
                bounds=bounds,
            )
            assert result.fun >= minimum - ROUNDED_MINIMUM


def test_branin_currins_front_on_a_grid_misses_its_failure_disc() -> None:
    grid = np.linspace(0.0, 1.0, 401)
    u = np.stack(np.meshgrid(grid, grid, indexing="ij"), axis=-1).reshape(-1, 2)
    f = BRANIN_CURRIN.objective_values(u)
    order = np.lexsort((f[:, 1], f[:, 0]))
    running = np.minimum.accumulate(f[order, 1])
    kept = np.concatenate([[True], f[order[1:], 1] < running[:-1]])
    front = order[kept]
    assert len(front) >= 100
    assert not np.any(BRANIN_CURRIN.crashes(u[front]))


def test_vehicle_safetys_sampled_front_misses_its_failure_ball() -> None:
    moocore = pytest.importorskip("moocore")
    rng = np.random.default_rng(SEED)
    u = rng.random((50_000, 5))
    f = VEHICLE_SAFETY.objective_values(VEHICLE_SAFETY.from_unit(u))
    front = np.asarray(moocore.is_nondominated(f), dtype=bool)
    assert int(front.sum()) >= 10
    assert not np.any(VEHICLE_SAFETY.crashes(u[front]))


# -- the outcomes ----------------------------------------------------------------------


def test_evaluate_gives_the_harness_outcome() -> None:
    outcome = VEHICLE_SAFETY.evaluate(np.full(5, 1.5))
    assert outcome.crashed is False
    assert outcome.objectives == pytest.approx(
        {"f1": 1672.42058375, "f2": 9.015225, "f3": 0.106225}, rel=1e-12
    )
    assert all(type(v) is float for v in outcome.objectives.values())
    assert (outcome.slacks, outcome.scaled_slacks) == ({}, {})
    assert outcome.slack_maps() == ({}, {})
    assert outcome.metrics() == dict(outcome.objectives)
    assert {outcome.objective, outcome.slack, outcome.scaled_slack} == {None}

    c2 = C2DTLZ2.evaluate(np.full(12, 0.25))
    assert set(c2.objectives) == {"f1", "f2"}
    assert c2.slacks["c"] == pytest.approx(-0.6495628277744071, rel=1e-12)
    assert c2.scaled_slacks == {"c": c2.slacks["c"] / C2DTLZ2_SLACK_SCALE}
    assert C2DTLZ2_SLACK_SCALE == C2DTLZ2_RADIUS**2


@pytest.mark.parametrize(
    ("name", "inside"),
    [
        ("vehicle_safety", np.full(5, 2.0)),
        ("branin_currin", np.full(2, 0.5)),
        ("c2dtlz2", np.array([0.25] + [0.0] * 11)),
    ],
)
def test_a_point_in_the_failure_region_crashes(name: str, inside: np.ndarray) -> None:
    assert PROBLEMS[name].evaluate(inside) == Outcome(crashed=True)
    outcome = PROBLEMS[name + NOFAIL_SUFFIX].evaluate(inside)
    assert outcome.crashed is False
    assert len(outcome.objectives) == len(PROBLEMS[name].objective_ids)


@pytest.mark.parametrize(
    "bad",
    [
        (1.5,) * 4,
        [[1.5] * 4],
        np.zeros((2, 2, 5)),
        (1.5, float("nan"), 1.5, 1.5, 1.5),
        (1.5, float("inf"), 1.5, 1.5, 1.5),
        (0.5, 1.5, 1.5, 1.5, 1.5),
        (1.5, 1.5, 1.5, 1.5, 3.5),
    ],
)
def test_a_point_of_the_wrong_shape_not_finite_or_outside_the_box_is_refused(
    bad: object,
) -> None:
    with pytest.raises(ProblemError):
        VEHICLE_SAFETY.objective_values(bad)
    with pytest.raises(ProblemError):
        VEHICLE_SAFETY.evaluate(np.asarray(bad, dtype=float))


def test_evaluate_takes_one_point() -> None:
    with pytest.raises(ProblemError):
        VEHICLE_SAFETY.evaluate(np.full((2, 5), 1.5))
    assert VEHICLE_SAFETY.objective_values(np.full((2, 5), 1.5)).shape == (2, 3)
    assert BRANIN_CURRIN.slack_values(np.full((4, 2), 0.25)).shape == (4, 0)
    assert C2DTLZ2.slack_values(np.full(12, 0.25)).shape == (1,)
    assert isinstance(BRANIN_CURRIN.crashes((0.5, 0.5)), bool)


def test_rows_through_the_standin_have_e1s_shape() -> None:
    standin = StandInEvaluator(VEHICLE_SAFETY, solve_budget=2)
    base = standin.evaluate(Request(x=standin.spec.held, origin="base"))
    assert base.served is False
    assert base.row["gate"] == {
        "status": "ok",
        "failure_label": None,
        "slacks": {},
        "scaled_slacks": {},
        "slack_errors": {},
    }
    assert base.row["metrics"] == VEHICLE_SAFETY.evaluate(np.full(5, 1.5)).objectives
    assert is_feasible(base.row) and total_violation(base.row) == 0.0
    centre = {c.id: 2.0 for c in standin.spec.candidates}
    failed = standin.evaluate(Request(x=centre, origin="init")).row
    assert failed["gate"] == {
        "status": "failed",
        "failure_label": CRASH_LABEL,
        "slacks": None,
        "scaled_slacks": None,
        "slack_errors": None,
    }
    assert failed["metrics"] is None
    assert not is_feasible(failed) and total_violation(failed) is None

    standin = StandInEvaluator(C2DTLZ2, solve_budget=1)
    row = standin.evaluate(Request(x=standin.spec.held, origin="base")).row
    outcome = C2DTLZ2.evaluate(np.full(12, 0.25))
    assert row["gate"]["slacks"] == outcome.slacks
    assert row["gate"]["scaled_slacks"] == outcome.scaled_slacks
    assert row["metrics"] == outcome.objectives
    assert not is_feasible(row)
    assert total_violation(row) == -outcome.scaled_slacks["c"]


# -- the published numbers -------------------------------------------------------------


def test_literature_numbers_are_botorchs_published_ones() -> None:
    assert VEHICLE_SAFETY_REF_POINT == (1864.72022, 11.81993945, 0.2903999384)
    assert VEHICLE_SAFETY_MAX_HV == 246.81607081187002
    assert BRANIN_CURRIN_REF_POINT == (18.0, 6.0)
    assert BRANIN_CURRIN_MAX_HV == 59.36011874867746
    assert C2DTLZ2_REF_POINT == (1.1, 1.1)
    assert C2DTLZ2_MAX_HV == 0.3996406303723544
    expected = {
        "vehicle_safety": (VEHICLE_SAFETY_REF_POINT, VEHICLE_SAFETY_MAX_HV),
        "branin_currin": (BRANIN_CURRIN_REF_POINT, BRANIN_CURRIN_MAX_HV),
        "c2dtlz2": (C2DTLZ2_REF_POINT, C2DTLZ2_MAX_HV),
    }
    for problem in ALL:
        ref, hv = expected[_base_name(problem)]
        assert problem.literature_ref_point == ref
        assert problem.literature_max_hv == hv


def test_literature_numbers_match_botorchs_classes() -> None:
    _, classes = _botorch()
    assert classes.VehicleSafety._ref_point == list(VEHICLE_SAFETY_REF_POINT)
    assert classes.VehicleSafety._max_hv == VEHICLE_SAFETY_MAX_HV
    assert classes.BraninCurrin._ref_point == list(BRANIN_CURRIN_REF_POINT)
    assert classes.BraninCurrin._max_hv == BRANIN_CURRIN_MAX_HV
    c2 = classes.C2DTLZ2(dim=C2DTLZ2_DIM, num_objectives=C2DTLZ2_OBJECTIVES)
    assert c2.ref_point.tolist() == list(C2DTLZ2_REF_POINT)
    assert c2.max_hv == C2DTLZ2_MAX_HV
    assert (c2._r, c2.k, c2.dim, c2.num_objectives) == (C2DTLZ2_RADIUS, 11, 12, 2)


# -- an inconsistent problem -----------------------------------------------------------


def _with(**changes: object) -> MultiObjectiveProblem:
    return dataclasses.replace(BRANIN_CURRIN, **changes)


@pytest.mark.parametrize(
    "changes",
    [
        {"lower": (0.0,)},
        {"upper": (1.0, 0.0)},
        {"objective_ids": ("f1", "f1")},
        {"objective_ids": ()},
        {"slack_ids": ("c",), "slack_scales": (1.0,)},
        {"constraint": lambda x, f: np.zeros((len(x), 0))},
        {"slack_ids": ("c",), "slack_scales": (), "constraint": lambda x, f: f},
        {"slack_ids": ("c",), "slack_scales": (0.0,), "constraint": lambda x, f: f},
        {"literature_ref_point": (18.0,)},
        {"box_minima": (0.0,)},
        {"box_minimizers": (((0.0, 1.5),), ((0.0, 1.0),))},
    ],
)
def test_an_inconsistent_problem_is_refused(changes: dict[str, object]) -> None:
    with pytest.raises(ProblemError):
        _with(**changes)
