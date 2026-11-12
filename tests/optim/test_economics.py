"""Capital recovery factor and payback charge (plan section 9.3)."""

from __future__ import annotations

import math

import pytest

from sketch2sim.optim.economics import crf, payback_charge


@pytest.mark.parametrize(
    ("rate", "years", "expected"),
    [
        (0.10, 10, 0.16275),  # the shipped default (plan section 9.3)
        (0.15, 10, 0.19925),  # sensitivity row, Towler's illustration
        (0.03, 20, 0.06722),  # sensitivity row, Green Book social rate
        (0.08, 10, 0.149),  # Turton problem 14.9
    ],
)
def test_crf_matches_the_plan(rate, years, expected):
    assert crf(rate, years) == pytest.approx(expected, abs=5e-5)


def test_crf_at_zero_rate_is_straight_line():
    assert crf(0.0, 10) == pytest.approx(0.1)
    assert crf(0.0, 4) == pytest.approx(0.25)


def test_crf_keeps_precision_for_tiny_rates():
    rate, years = 1e-12, 10
    assert math.isfinite(crf(rate, years))
    assert crf(rate, years) == pytest.approx(1 / years, rel=1e-9)


def test_crf_closed_form():
    rate, years = 0.07, 25
    growth = (1 + rate) ** years
    assert crf(rate, years) == pytest.approx(rate * growth / (growth - 1), rel=1e-12)


@pytest.mark.parametrize(
    ("rate", "years"), [(0.1, 0), (0.1, -2), (-1.0, 10), (-1.5, 10)]
)
def test_crf_refuses_meaningless_inputs(rate, years):
    with pytest.raises(ValueError):
        crf(rate, years)


def test_payback_charge():
    assert payback_charge(3) == pytest.approx(0.33333, abs=5e-6)
    with pytest.raises(ValueError):
        payback_charge(0)
