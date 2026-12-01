"""Tests of the one-dimensional hypervolume, B4's rise and A14a's plateau arithmetic
(sketch2sim.optim.engine.hypervolume)."""

from __future__ import annotations

from fractions import Fraction
from itertools import combinations
from math import prod
from random import Random

import pytest

from sketch2sim.optim.engine.hypervolume import (
    B4_RELATIVE_RISE,
    HypervolumeError,
    exact_hypervolume_contributions,
    hypervolume,
    hypervolume_1d,
    hypervolume_contributions,
    plateau,
    raises_hypervolume,
)


def test_hypervolume_1d() -> None:
    assert hypervolume_1d([5.0, 3.0, 4.0], 10.0) == 7.0
    assert hypervolume_1d([], 10.0) == 0.0
    assert hypervolume_1d([12.0], 10.0) == 0.0
    assert hypervolume_1d([-2.0], -1.0) == 1.0  # a negative OpEx (by-product credits)
    assert hypervolume_1d(iter([3.0]), 4.0) == 1.0


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), True, "1"])
def test_hypervolume_1d_refuses_a_value_that_is_not_a_finite_number(bad) -> None:
    with pytest.raises(HypervolumeError):
        hypervolume_1d([1.0, bad], 10.0)
    with pytest.raises(HypervolumeError):
        hypervolume_1d([1.0], bad)


def test_b4_rise() -> None:
    assert B4_RELATIVE_RISE == 1e-3
    assert not raises_hypervolume(0.0, 0.0)
    assert raises_hypervolume(0.0, 1e-12)  # from zero
    assert not raises_hypervolume(1.0, 1.0)
    assert not raises_hypervolume(2.0, 2.0 * (1 + 1e-3))  # by exactly 1e-3: not more
    assert raises_hypervolume(2.0, 2.0 * (1 + 1.01e-3))
    assert not raises_hypervolume(2.0, 1.5)
    with pytest.raises(HypervolumeError):
        raises_hypervolume(-1.0, 1.0)


def test_plateau_is_not_tested_before_hv_window_rows() -> None:
    assert not plateau([0.0] * 29, 0.0, 30, 1.0)
    assert plateau([0.0] * 30, 0.0, 30, 1.0)


def test_plateau_zero_before_and_after_and_a_rise_from_zero() -> None:
    assert plateau([0.0, 0.0, 0.0], 0.0, 3, 1.0)
    assert not plateau([0.0, 0.0, 5.0], 0.0, 3, 1.0)  # a rise from zero improves
    # the window is the last three rows; before it, the row just before
    assert not plateau([0.0, 0.0, 0.0, 0.0, 0.1], 0.0, 3, 1.0)


def test_plateau_relative_rise_across_the_window() -> None:
    # before the window (start): 100; after: 100.5 -> 0.5 % < 1 %: a plateau
    assert plateau([100.2, 100.4, 100.5], 100.0, 3, 1.0)
    # 100 -> 101.5: 1.5 % >= 1 %: no plateau
    assert not plateau([100.5, 101.0, 101.5], 100.0, 3, 1.0)
    # exactly 1 %: not below the limit
    assert not plateau([100.0, 100.0, 101.0], 100.0, 3, 1.0)
    # a later window: the value before it is the row just before it (101.5)
    assert plateau([100.5, 101.0, 101.5, 101.6, 101.7, 101.8], 100.0, 3, 1.0)


@pytest.mark.parametrize(
    ("window", "pct"), [(0, 1.0), (1.5, 1.0), (True, 1.0), (3, 0.0), (3, -1.0)]
)
def test_plateau_refuses_bad_limits(window, pct) -> None:
    with pytest.raises(HypervolumeError):
        plateau([1.0, 1.0, 1.0], 1.0, window, pct)


def test_plateau_refuses_a_negative_hypervolume() -> None:
    with pytest.raises(HypervolumeError):
        plateau([1.0, -1.0, 1.0], 1.0, 3, 1.0)
    with pytest.raises(HypervolumeError):
        plateau([1.0, 1.0, 1.0], -1.0, 3, 1.0)


def test_multidimensional_hypervolume_is_the_union_of_supplied_boxes() -> None:
    points = [(0, 3), (4, 0), (0.1, 3.1), (4, 0), (6, -10), (8, -11)]
    assert hypervolume(points, (6, 6)) == 24  # 18 + 12 - 6
    assert hypervolume([(*p, -1) for p in points], (6, 6, 2)) == 72
    assert hypervolume(points[::-1], (6, 6)) == 24
    assert hypervolume([], (6, 6)) == 0
    assert hypervolume([(7, -10), (-1, 6)], (6, 6)) == 0
    assert hypervolume(points + [(0, 0)], (6, 6)) == 36


@pytest.mark.parametrize(
    ("points", "ref"),
    [
        ([], [0]),
        ([], [True, 0]),
        ([], [0, float("nan")]),
        ([[1, 2]], [3, 4, 5]),
        ([[True, 1]], [3, 4]),
        ([[1, float("inf")]], [3, 4]),
        ([[1, "2"]], [3, 4]),
        ([[1, 2], [3]], [3, 4]),
        ([1, 2], [3, 4]),
    ],
)
def test_multidimensional_hypervolume_rejects_bad_geometry(points, ref) -> None:
    with pytest.raises(HypervolumeError):
        hypervolume(points, ref)


@pytest.mark.parametrize("layers", [(), (-1.0,)])
def test_exclusive_loss_keeps_dominated_replacements_and_distinct_duplicates(
    layers,
) -> None:
    points = [(0, 3), (4, 0), (0.1, 3.1), (6, -10), (8, -11)]
    ref = (6, 6, *((2,) if layers else ()))
    p = [(*point, *layers) for point in points]
    factor = 3 if layers else 1
    losses = hypervolume_contributions(p, ref)
    assert losses == pytest.approx([0.69 * factor, 6 * factor, 0, 0, 0])
    total = hypervolume(p, ref)
    for i, loss in enumerate(losses):
        assert loss == pytest.approx(total - hypervolume(p[:i] + p[i + 1 :], ref))
    duplicate = [*p, p[0]]
    assert hypervolume_contributions(duplicate, ref) == pytest.approx(
        [0, 6 * factor, 0, 0, 0, 0]
    )
    assert hypervolume_contributions(p[::-1], ref) == pytest.approx(losses[::-1])
    assert hypervolume_contributions([], ref) == ()


def test_no_contribution_on_or_beyond_an_objective_reference_boundary() -> None:
    assert hypervolume_contributions([(0, 1), (1, 0), (2, -1)], [1, 1]) == (0, 0, 0)
    with pytest.raises(HypervolumeError):
        hypervolume_contributions([[1, None]], [3, 4])


@pytest.mark.parametrize("power", [9, 19, 31])
def test_tiny_box_loss_between_dominated_3d_replacements_survives(power) -> None:
    p = (0.375, 0.375, 0.375)
    step = 2.0**-power
    backups = [
        tuple(v + (step if i == j else 0) for i, v in enumerate(p)) for j in range(3)
    ]
    duplicate = (0.8125, 0.125, 0.0625)
    rows = [p, *backups, duplicate, duplicate]
    assert hypervolume_contributions(rows, [1, 1, 1]) == (step**3, 0, 0, 0, 0, 0)


def test_tiny_2d_loss_is_measured_without_subtracting_two_rounded_union_volumes() -> (
    None
):
    step = 2.0**-28
    p = (0.5, 0.5)
    rows = [p, (p[0] + step, p[1]), (p[0], p[1] + step)]
    assert hypervolume(rows, (1, 1)) == hypervolume(rows[1:], (1, 1))
    assert hypervolume_contributions(rows, (1, 1)) == (step**2, 0, 0)


def test_exact_exclusive_volumes_match_independent_rational_inclusion_exclusion() -> (
    None
):
    rng = Random(13017)
    for dimensions in (2, 3):
        ref = (1,) * dimensions
        for _ in range(24):
            points = [
                tuple(
                    rng.randrange(-2, 9) / 8 + rng.randrange(4) * 2.0**-46 for _ in ref
                )
                for _ in range(5)
            ]
            points.append(points[0])
            # Inclusion–exclusion independently expresses the volume lost when each
            # index is removed. The products and cancellations are exact rationals.
            losses = [Fraction()] * len(points)
            for size in range(1, len(points) + 1):
                for subset in combinations(range(len(points)), size):
                    intersection = prod(
                        max(0, 1 - max(Fraction(points[i][axis]) for i in subset))
                        for axis in range(dimensions)
                    )
                    sign = 1 if size % 2 else -1
                    for i in subset:
                        losses[i] += sign * intersection
            assert exact_hypervolume_contributions(points, ref) == tuple(losses)


def test_exclusive_volume_keeps_positive_loss_below_float_reporting_range() -> None:
    step = 2.0**-400
    points = [(0, 0, 0), (step, 0, 0), (0, step, 0), (0, 0, step)]
    assert exact_hypervolume_contributions(points, [1, 1, 1])[0] == Fraction(1, 2**1200)
    assert hypervolume_contributions(points, [1, 1, 1]) == (0, 0, 0, 0)
