"""Tests of the one-dimensional hypervolume, B4's rise and A14a's plateau arithmetic
(sketch2sim.optim.engine.hypervolume)."""

from __future__ import annotations

import pytest

from sketch2sim.optim.engine.hypervolume import (
    B4_RELATIVE_RISE,
    HypervolumeError,
    hypervolume_1d,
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
