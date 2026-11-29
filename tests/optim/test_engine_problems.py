"""Tests of the analytic test functions of the M2 harness (sketch2sim.optim.engine.problems).

numpy only; no HYSYS, no optimizer package."""

from __future__ import annotations

import math

import numpy as np
import pytest

from sketch2sim.optim.engine.problems import (
    BRANIN,
    HARTMANN3,
    HARTMANN6,
    PROBLEMS,
    AnalyticProblem,
    ProblemError,
)

ALL = (BRANIN, HARTMANN3, HARTMANN6)

# The published optimal values and minimizers carry five to six significant digits, so
# the function at a published minimizer meets the published value to about 1e-6.
PUBLISHED_TOLERANCE = 1e-5


def test_problems_by_name() -> None:
    assert PROBLEMS == {
        "branin": BRANIN,
        "hartmann3": HARTMANN3,
        "hartmann6": HARTMANN6,
    }
    assert [p.dim for p in ALL] == [2, 3, 6]


@pytest.mark.parametrize("problem", ALL, ids=lambda p: p.name)
def test_published_optimum_at_every_published_minimizer(
    problem: AnalyticProblem,
) -> None:
    assert problem.minimizers
    for minimizer in problem.minimizers:
        assert problem(minimizer) == pytest.approx(
            problem.optimum, abs=PUBLISHED_TOLERANCE
        )


def test_published_values() -> None:
    assert BRANIN.optimum == 0.397887
    assert HARTMANN3.optimum == -3.86278
    assert HARTMANN6.optimum == -3.32237
    assert BRANIN.minimizers[:2] == ((-math.pi, 12.275), (math.pi, 2.275))
    assert BRANIN.lower == (-5.0, 0.0) and BRANIN.upper == (10.0, 15.0)
    assert HARTMANN6.lower == (0.0,) * 6 and HARTMANN6.upper == (1.0,) * 6


@pytest.mark.parametrize("problem", ALL, ids=lambda p: p.name)
def test_no_sampled_point_below_the_published_optimum(problem: AnalyticProblem) -> None:
    rng = np.random.default_rng(20261128)
    points = problem.from_unit(rng.random((20_000, problem.dim)))
    values = problem(points)
    assert values.shape == (20_000,)
    assert np.all(np.isfinite(values))
    assert values.min() >= problem.optimum - PUBLISHED_TOLERANCE


@pytest.mark.parametrize("problem", ALL, ids=lambda p: p.name)
def test_published_minimizers_are_local_minima(problem: AnalyticProblem) -> None:
    step = 1e-3
    for minimizer in problem.minimizers:
        centre = np.asarray(minimizer)
        value = problem(centre)
        for i in range(problem.dim):
            for sign in (-1.0, 1.0):
                moved = centre.copy()
                moved[i] += sign * step
                assert problem(moved) >= value - 1e-6


def test_branin_by_its_formula() -> None:
    # Surjanovic & Bingham's form at a point away from the minimizers
    x1, x2 = 1.0, 5.0
    b, c, r, s, t = 5.1 / (4 * math.pi**2), 5 / math.pi, 6.0, 10.0, 1 / (8 * math.pi)
    expected = (x2 - b * x1**2 + c * x1 - r) ** 2 + s * (1 - t) * math.cos(x1) + s
    assert BRANIN((x1, x2)) == pytest.approx(expected, rel=1e-15)


def test_one_point_gives_a_float_and_many_give_an_array() -> None:
    assert isinstance(HARTMANN3((0.5, 0.5, 0.5)), float)
    values = HARTMANN3(np.full((4, 3), 0.5))
    assert isinstance(values, np.ndarray) and values.shape == (4,)
    assert np.all(values == HARTMANN3((0.5, 0.5, 0.5)))


@pytest.mark.parametrize(
    "bad",
    [
        (0.5, 0.5),
        [[0.5, 0.5]],
        np.zeros((2, 2, 3)),
        (0.5, float("nan"), 0.5),
        (0.5, float("inf"), 0.5),
    ],
)
def test_a_point_of_the_wrong_shape_or_not_finite_is_refused(bad: object) -> None:
    with pytest.raises(ProblemError):
        HARTMANN3(bad)


@pytest.mark.parametrize("problem", ALL, ids=lambda p: p.name)
def test_the_unit_maps_round_trip(problem: AnalyticProblem) -> None:
    rng = np.random.default_rng(7)
    unit = rng.random((50, problem.dim))
    assert np.allclose(problem.to_unit(problem.from_unit(unit)), unit, atol=1e-12)
    assert np.allclose(problem.from_unit(np.zeros(problem.dim)), problem.lower)
    assert np.allclose(problem.from_unit(np.ones(problem.dim)), problem.upper)


def test_an_inconsistent_problem_is_refused() -> None:
    with pytest.raises(ProblemError):
        AnalyticProblem("bad", (0.0,), (0.0,), 0.0, (), "", BRANIN.function)
    with pytest.raises(ProblemError):
        AnalyticProblem("bad", (0.0, 0.0), (1.0,), 0.0, (), "", BRANIN.function)
    with pytest.raises(ProblemError):
        AnalyticProblem("bad", (0.0,), (1.0,), 0.0, ((0.5, 0.5),), "", BRANIN.function)
