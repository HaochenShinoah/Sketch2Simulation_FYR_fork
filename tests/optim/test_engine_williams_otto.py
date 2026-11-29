"""Tests of the Williams-Otto problem of the M2 harness
(sketch2sim.optim.engine.harness.williams_otto): the balances against the repository's
six lines, the steady state, the objective and the slacks by hand, the crash paths, the
noise, the spec, the registry and the optimum constant.

No HYSYS; SciPy for every solve (``pytest.importorskip`` at the top of those tests)."""

from __future__ import annotations

import dataclasses
import math

import numpy as np
import pytest

from sketch2sim.optim.engine.harness import williams_otto as wo
from sketch2sim.optim.engine.harness.problems import Outcome, all_problems
from sketch2sim.optim.engine.problems import ProblemError
from sketch2sim.optim.engine.space import Candidate, ObjectiveSpec

START = (6.9, 83.0)

# The steady state at the start point, solved on 2026-11-28 (numpy 2.5.4, SciPy 1.18.1).
START_FRACTIONS = (
    0.0792622589863436,
    0.5524684217241825,
    0.016309207936643685,
    0.2160053198981405,
    0.09402659419626061,
    0.04192819725842897,
)
START_OBJECTIVE = 65.68525421407651
PIN_TOLERANCE = 1e-10

# The corners of the box, the start point and the optimum.
POINTS = [(4.0, 70.0), (4.0, 100.0), (7.0, 70.0), (7.0, 100.0), START, wo.OPTIMUM_POINT]

# A steady state closes every balance to far less than the module's 1e-10 (largest on
# the 301 x 301 grid: 1.1e-13), per kg/s fed.
CLOSED = 1e-12
GRID = 41


def repository_balances(x, fb: float, tr: float) -> list[float]:
    """The six lines of ``DAE_system``'s ``Aeq`` with the repository's numbers."""
    xa, xb, xc, xe, xp, xg = x
    fa, mt = 1.8275, 2105.2
    k1 = 1.6599e6 * math.exp(-6666.7 / (tr + 273.15))
    k2 = 7.2117e8 * math.exp(-8333.3 / (tr + 273.15))
    k3 = 2.6745e12 * math.exp(-11111.0 / (tr + 273.15))
    fr = fa + fb
    r1 = k1 * xa * xb * mt
    r2 = k2 * xb * xc * mt
    r3 = k3 * xc * xp * mt
    return [
        (fa - r1 - fr * xa) / mt,
        (fb - r1 - r2 - fr * xb) / mt,
        (2 * r1 - 2 * r2 - r3 - fr * xc) / mt,
        (2 * r2 - fr * xe) / mt,
        (r2 - 0.5 * r3 - fr * xp) / mt,
        (1.5 * r3 - fr * xg) / mt,
    ]


@pytest.fixture(scope="module")
def grid_outcomes() -> list[tuple[float, float, Outcome]]:
    """The noiseless outcome at every point of a 41 x 41 grid on the bounds."""
    pytest.importorskip("scipy")
    return [
        (fb, tr, wo.WILLIAMS_OTTO.evaluate(np.array([fb, tr])))
        for fb in np.linspace(4.0, 7.0, GRID)
        for tr in np.linspace(70.0, 100.0, GRID)
    ]


# -- the repository's numbers ----------------------------------------------------------


def test_the_docstring_names_the_source_first() -> None:
    doc = wo.__doc__
    source = doc.index("Source")
    assert source < doc.index("The rules")
    for name in (
        "OptiMaL-PSE-Lab",
        "DDO-4-ChemEng",
        "23331e55584070387e5e50fe2ba9440459ed6cab",
        "Benchmarking/02_constrained",
        "WO.py",
        "test_function_constr.py",
        "03_WO_con_quantitative_benchmarking.ipynb",
        "248 (2022) 117135",
        "arXiv:2412.13948",
        "arXiv:2009.08819",
        "eq. (16)",
        "arXiv:2602.24252",
        "eqs. (26a-f)",
    ):
        assert source < doc.index(name) < doc.index("The rules"), name


def test_the_repository_constants() -> None:
    assert wo.SPECIES == ("A", "B", "C", "E", "P", "G")
    assert wo.FEED_A == 1.8275
    assert wo.HOLDUP == 2105.2
    assert wo.PRE_EXPONENTIAL == (1.6599e6, 7.2117e8, 2.6745e12)
    assert wo.ACTIVATION_TEMPERATURE == (6666.7, 8333.3, 11111.0)
    assert wo.INITIAL_GUESS == (
        0.114805,
        0.525604,
        0.0260265,
        0.207296,
        0.0923376,
        0.0339309,
    )
    assert (wo.PRICE_P, wo.PRICE_E, wo.COST_A, wo.COST_B) == (
        1043.38,
        20.92,
        79.23,
        118.34,
    )
    assert (wo.XA_MAX, wo.XG_MAX) == (0.12, 0.08)
    assert wo.NOISE_SIGMA == 5e-4
    assert wo.LOWER == (4.0, 70.0) and wo.UPPER == (7.0, 100.0)
    assert wo.BASE_POINT == (6.9, 83.0)
    assert wo.SLACK_IDS == ("xa_max", "xg_max")
    assert wo.SLACK_SCALES == {"xa_max": 0.12, "xg_max": 0.08}


def test_the_stoichiometry_conserves_mass() -> None:
    expected = [
        [-1.0, 0.0, 0.0],
        [-1.0, -1.0, 0.0],
        [2.0, -2.0, -1.0],
        [0.0, 2.0, 0.0],
        [0.0, 1.0, -0.5],
        [0.0, 0.0, 1.5],
    ]
    assert wo.STOICHIOMETRY.tolist() == expected
    assert wo.STOICHIOMETRY.sum(axis=0).tolist() == [0.0, 0.0, 0.0]
    assert not wo.STOICHIOMETRY.flags.writeable


def test_the_rate_constants_by_hand() -> None:
    tr = 83.0
    expected = [
        1.6599e6 * math.exp(-6666.7 / (tr + 273.15)),
        7.2117e8 * math.exp(-8333.3 / (tr + 273.15)),
        2.6745e12 * math.exp(-11111.0 / (tr + 273.15)),
    ]
    assert wo.rate_constants(tr) == pytest.approx(expected, rel=1e-14)


def test_the_balances_are_the_repositorys_six_lines() -> None:
    rng = np.random.default_rng(20261128)
    for fb, tr in [(4.0, 70.0), (5.5, 85.0), (7.0, 100.0), START]:
        for _ in range(5):
            x = rng.random(6)
            expected = repository_balances(x, fb, tr)
            assert wo.balances(x, fb, tr) == pytest.approx(
                expected, rel=1e-12, abs=1e-15
            )


def test_the_jacobian_matches_central_differences() -> None:
    # the balances are quadratic in X, so a central difference is exact but for rounding
    x = np.asarray(START_FRACTIONS)
    fb, tr = START
    step = 1e-4
    numeric = np.empty((6, 6))
    for j in range(6):
        e = np.zeros(6)
        e[j] = step
        numeric[:, j] = (wo.balances(x + e, fb, tr) - wo.balances(x - e, fb, tr)) / (
            2 * step
        )
    analytic = wo.balance_jacobian(x, fb, tr)
    assert np.max(np.abs(analytic - numeric)) <= 1e-9 * np.max(np.abs(analytic))


# -- the steady state ------------------------------------------------------------------


@pytest.mark.parametrize("point", POINTS)
def test_the_mass_balances_close(point: tuple[float, float]) -> None:
    pytest.importorskip("scipy")
    fb, tr = point
    state = wo.steady_state(fb, tr)
    assert state.converged and state.failure is None
    residuals = repository_balances(state.fractions, fb, tr)
    assert max(abs(r) for r in residuals) * 2105.2 / (1.8275 + fb) <= CLOSED
    assert state.closure <= CLOSED


@pytest.mark.parametrize("point", POINTS)
def test_the_mass_fractions_sum_to_one(point: tuple[float, float]) -> None:
    pytest.importorskip("scipy")
    state = wo.steady_state(*point)
    assert len(state.fractions) == 6
    assert math.fsum(state.fractions) == pytest.approx(1.0, abs=1e-12)
    assert all(0.0 < v < 1.0 for v in state.fractions)


def test_a_plain_newton_iteration_reaches_the_same_root() -> None:
    # the repository solves with CasADi's Newton rootfinder from the same guess
    pytest.importorskip("scipy")
    newton_steps = 20
    for fb, tr in [*POINTS, (5.5, 85.0), (4.0, 85.0), (5.5, 70.0), (5.5, 100.0)]:
        x = np.asarray(wo.INITIAL_GUESS)
        for _ in range(newton_steps):
            x = x - np.linalg.solve(
                wo.balance_jacobian(x, fb, tr), wo.balances(x, fb, tr)
            )
        assert x == pytest.approx(wo.steady_state(fb, tr).fractions, abs=1e-12)


def test_the_steady_state_at_the_start_point() -> None:
    pytest.importorskip("scipy")
    state = wo.steady_state(*START)
    assert state.fractions == pytest.approx(START_FRACTIONS, abs=PIN_TOLERANCE)


def test_the_objective_and_slacks_at_the_start_point_by_hand() -> None:
    pytest.importorskip("scipy")
    xa, xb, xc, xe, xp, xg = wo.steady_state(*START).fractions
    fb = 6.9
    fr = 1.8275 + fb
    f = -(1043.38 * xp * fr + 20.92 * xe * fr - 79.23 * 1.8275 - 118.34 * fb)
    outcome = wo.WILLIAMS_OTTO.evaluate(np.array(START))
    assert not outcome.crashed
    assert outcome.objectives == {"f": f}
    assert outcome.slacks == {"xa_max": 0.12 - xa, "xg_max": 0.08 - xg}
    assert outcome.scaled_slacks == {
        "xa_max": (0.12 - xa) / 0.12,
        "xg_max": (0.08 - xg) / 0.08,
    }
    assert (outcome.objective, outcome.slack, outcome.scaled_slack) == (None,) * 3
    assert f == pytest.approx(START_OBJECTIVE, abs=1e-8)
    # the start point is feasible: X_A = 0.0793 and X_G = 0.0419
    assert min(outcome.slacks.values()) > 0.0
    assert outcome.metrics() == {"f": f}
    assert outcome.slack_maps() == (outcome.slacks, outcome.scaled_slacks)


# -- crashes ---------------------------------------------------------------------------


def test_no_point_of_the_box_crashes(grid_outcomes) -> None:
    pytest.importorskip("scipy")
    assert len(grid_outcomes) == GRID * GRID
    assert not any(outcome.crashed for _, _, outcome in grid_outcomes)
    least = min(
        min(wo.steady_state(fb, tr).fractions)
        for fb in (4.0, 5.5, 7.0)
        for tr in (70.0, 85.0, 100.0)
    )
    assert least == pytest.approx(0.0074447825503026, abs=PIN_TOLERANCE)


def test_a_forced_non_convergence_is_a_crash() -> None:
    pytest.importorskip("scipy")
    state = wo.steady_state(*START, max_evaluations=1)
    assert state.failure == wo.NOT_CONVERGED and not state.converged
    assert state.closure > wo.BALANCE_TOLERANCE
    problem = dataclasses.replace(wo.WILLIAMS_OTTO, max_evaluations=1)
    outcome = problem.evaluate(np.array(START))
    assert outcome == Outcome(True)
    assert outcome.objectives is None and outcome.slacks is None


def test_a_negative_root_is_a_crash() -> None:
    pytest.importorskip("scipy")
    # outside the box (a negative feed of B) the solver converges to a root with
    # negative fractions
    state = wo.steady_state(-0.1, 83.0)
    assert state.failure == wo.NEGATIVE_FRACTION
    assert state.closure <= CLOSED
    assert min(state.fractions) < -0.1
    assert math.fsum(state.fractions) == pytest.approx(1.0, abs=1e-12)
    assert wo.WILLIAMS_OTTO.evaluate(np.array([-0.1, 83.0])) == Outcome(True)


def test_a_non_finite_solve_is_a_crash(monkeypatch: pytest.MonkeyPatch) -> None:
    optimize = pytest.importorskip("scipy.optimize")

    class Unfinished:
        x = np.full(6, np.nan)
        success = True

    monkeypatch.setattr(optimize, "root", lambda *args, **kwargs: Unfinished())
    state = wo.steady_state(*START)
    assert state.failure == wo.NOT_FINITE
    assert wo.WILLIAMS_OTTO.evaluate(np.array(START)) == Outcome(True)
    assert wo.WILLIAMS_OTTO_NOISY.evaluate(np.array(START)) == Outcome(True)


# -- the noise -------------------------------------------------------------------------


def test_the_noise_is_deterministic_in_x() -> None:
    pytest.importorskip("scipy")
    draws = wo.standard_normal_draws(START)
    assert draws == wo.standard_normal_draws(np.array(START))
    assert draws == wo.standard_normal_draws([6.9, 83.0])
    assert draws == pytest.approx((-0.4087348150493931, 1.0396532795617925), abs=1e-12)
    assert wo.standard_normal_draws((0.0, 83.0)) == wo.standard_normal_draws(
        (-0.0, 83.0)
    )
    assert wo.standard_normal_draws((math.nextafter(6.9, 7.0), 83.0)) != draws
    noisy = wo.WILLIAMS_OTTO_NOISY.evaluate(np.array(START))
    assert noisy == wo.WILLIAMS_OTTO_NOISY.evaluate(np.array(START))
    noiseless = wo.WILLIAMS_OTTO.evaluate(np.array(START))
    assert noisy.objectives == noiseless.objectives
    for slack_id, z in zip(wo.SLACK_IDS, draws, strict=True):
        assert noisy.slacks[slack_id] == noiseless.slacks[slack_id] - 5e-4 * z
        assert noisy.scaled_slacks[slack_id] == (
            noisy.slacks[slack_id] / wo.SLACK_SCALES[slack_id]
        )


def test_the_draws_are_standard_normal() -> None:
    n = 100
    z = np.array(
        [
            wo.standard_normal_draws((fb, tr))
            for fb in np.linspace(4.0, 7.0, n)
            for tr in np.linspace(70.0, 100.0, n)
        ]
    )
    assert z.shape == (n * n, 2)
    assert len({tuple(row) for row in z.tolist()}) == n * n
    # four standard errors: 0.04 on the mean, 0.03 on the standard deviation, 0.02 on
    # the share within one standard deviation (0.6827), 0.04 on the correlation
    assert np.all(np.abs(z.mean(axis=0)) < 0.04)
    assert np.all(np.abs(z.std(axis=0, ddof=1) - 1.0) < 0.03)
    assert np.all(np.abs(np.mean(np.abs(z) < 1.0, axis=0) - 0.6827) < 0.02)
    assert abs(np.corrcoef(z.T)[0, 1]) < 0.04


def test_the_noisy_slacks_have_the_repositorys_sigma() -> None:
    pytest.importorskip("scipy")
    n = 31
    differences = []
    for fb in np.linspace(4.0, 7.0, n):
        for tr in np.linspace(70.0, 100.0, n):
            x = np.array([fb, tr])
            noiseless = wo.WILLIAMS_OTTO.evaluate(x)
            noisy = wo.WILLIAMS_OTTO_NOISY.evaluate(x)
            differences.append(
                [noiseless.slacks[k] - noisy.slacks[k] for k in wo.SLACK_IDS]
            )
    d = np.asarray(differences)
    assert wo.WILLIAMS_OTTO_NOISY.noise_sigma == 5e-4
    # n^2 = 961 points: the sample standard deviation within 10 % (4.4 standard errors)
    # of 5e-4, the mean within four standard errors of 0
    assert np.all(np.abs(d.std(axis=0, ddof=1) / 5e-4 - 1.0) < 0.10)
    assert np.all(np.abs(d.mean(axis=0)) < 4 * 5e-4 / n)


# -- the spec and the registry ---------------------------------------------------------


def test_spec_and_problems() -> None:
    assert wo.PROBLEMS == {
        "williams_otto": wo.WILLIAMS_OTTO,
        "williams_otto_noisy": wo.WILLIAMS_OTTO_NOISY,
    }
    assert all(name == p.name for name, p in wo.PROBLEMS.items())
    assert wo.WILLIAMS_OTTO.noise_sigma == 0.0
    assert wo.WILLIAMS_OTTO_NOISY.noise_sigma == 5e-4
    for problem in wo.PROBLEMS.values():
        assert problem.dim == 2
        assert problem.optimum == wo.OPTIMUM_VALUE
        spec = problem.spec()
        assert spec.candidates == (
            Candidate("x1", 4.0, 7.0, 6.9, True),
            Candidate("x2", 70.0, 100.0, 83.0, True),
        )
        assert spec.objectives == (ObjectiveSpec("f", "min"),)
        assert spec.gp_slacks == ("xa_max", "xg_max")
        assert spec.held == {"x1": 6.9, "x2": 83.0}
        assert spec.searched == ("x1", "x2")
    found = all_problems()
    assert found["williams_otto"] is wo.WILLIAMS_OTTO
    assert found["williams_otto_noisy"] is wo.WILLIAMS_OTTO_NOISY


@pytest.mark.parametrize(
    "fields",
    [
        {"noise_sigma": -1e-4},
        {"noise_sigma": math.nan},
        {"noise_sigma": math.inf},
        {"noise_sigma": True},
        {"max_evaluations": 0},
        {"max_evaluations": 1.5},
        {"max_evaluations": True},
    ],
)
def test_a_bad_problem_is_refused(fields: dict) -> None:
    with pytest.raises(ProblemError):
        wo.WilliamsOttoProblem("williams_otto", **fields)


@pytest.mark.parametrize(
    "bad", [(6.9,), (6.9, 83.0, 1.0), [[6.9, 83.0]], (6.9, math.nan), (math.inf, 83.0)]
)
def test_a_bad_point_is_refused(bad) -> None:
    with pytest.raises(ProblemError):
        wo.WILLIAMS_OTTO.evaluate(np.asarray(bad, dtype=float))


def test_the_stand_in_stores_a_williams_otto_row() -> None:
    pytest.importorskip("scipy")
    from sketch2sim.optim.engine.harness.standin import StandInEvaluator
    from sketch2sim.optim.evaluator import Request

    standin = StandInEvaluator(wo.WILLIAMS_OTTO_NOISY, solve_budget=2)
    request = Request(x=standin.spec.held, origin="base")
    first = standin.evaluate(request)
    outcome = wo.WILLIAMS_OTTO_NOISY.evaluate(np.array(START))
    assert not first.served
    assert first.row["gate"]["status"] == "ok"
    assert first.row["gate"]["slacks"] == dict(outcome.slacks)
    assert first.row["gate"]["scaled_slacks"] == dict(outcome.scaled_slacks)
    assert first.row["metrics"] == {"f": outcome.objectives["f"]}
    again = standin.evaluate(request)
    assert again.served and again.row == first.row
    assert standin.solves == 1


# -- the optimum -----------------------------------------------------------------------


def test_the_optimum_constant() -> None:
    pytest.importorskip("scipy")
    assert wo.OPTIMUM_VALUE == -75.81995320162184
    assert wo.OPTIMUM_POINT == (4.389358031320128, 80.49481940850568)
    outcome = wo.WILLIAMS_OTTO.evaluate(np.array(wo.OPTIMUM_POINT))
    assert outcome.objectives["f"] == pytest.approx(wo.OPTIMUM_VALUE, abs=1e-9)
    # both limits hold with equality: X_A = 0.12 and X_G = 0.08
    assert all(abs(v) <= 1e-9 for v in outcome.scaled_slacks.values())


def test_the_optimum_is_a_kkt_point() -> None:
    pytest.importorskip("scipy")
    centre = np.array(wo.OPTIMUM_POINT)
    steps = (1e-6, 1e-5)

    def values(x: np.ndarray) -> np.ndarray:
        outcome = wo.WILLIAMS_OTTO.evaluate(x)
        return np.array(
            [outcome.objectives["f"], *(outcome.scaled_slacks[k] for k in wo.SLACK_IDS)]
        )

    gradients = np.empty((3, 2))
    for i, step in enumerate(steps):
        e = np.zeros(2)
        e[i] = step
        gradients[:, i] = (values(centre + e) - values(centre - e)) / (2 * step)
    # grad f = lambda_1 grad s_1 + lambda_2 grad s_2 with both multipliers positive
    multipliers = np.linalg.solve(gradients[1:].T, gradients[0])
    assert multipliers == pytest.approx([8.668, 76.527], rel=1e-3)
    assert np.all(multipliers > 0.0)


def test_compute_optimum_reproduces_the_constant() -> None:
    pytest.importorskip("scipy")
    value, point = wo.compute_optimum(21)
    assert value == pytest.approx(wo.OPTIMUM_VALUE, abs=1e-9)
    assert point == pytest.approx(wo.OPTIMUM_POINT, abs=1e-9)


@pytest.mark.parametrize("bad", [1, 0, 2.0, True])
def test_compute_optimum_refuses_a_bad_grid(bad) -> None:
    pytest.importorskip("scipy")
    with pytest.raises(ProblemError):
        wo.compute_optimum(bad)


def test_no_feasible_grid_point_beats_the_optimum(grid_outcomes) -> None:
    feasible = [
        outcome.objectives["f"]
        for _, _, outcome in grid_outcomes
        if min(outcome.slacks.values()) >= 0.0
    ]
    # 769 of the 41 x 41 points are feasible; the best of them is -74.745
    assert len(feasible) == 769
    assert min(feasible) > wo.OPTIMUM_VALUE
    assert min(feasible) == pytest.approx(-74.74536986941393, abs=1e-8)
