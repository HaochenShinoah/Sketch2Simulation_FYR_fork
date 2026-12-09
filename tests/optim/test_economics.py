from __future__ import annotations

import math

import pytest

from sketch2sim.optim.economics import crf, payback_charge, real_trays


@pytest.mark.parametrize(
    ("rate", "years", "expected"),
    [
        (0.10, 10, 0.16275),
        (0.15, 10, 0.19925),
        (0.03, 20, 0.06722),
        (0.08, 10, 0.149),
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


@pytest.mark.parametrize(
    ("n_stages", "efficiency", "expected"),
    [
        (
            42,
            0.7,
            60,
        ),
        (21, 0.7, 30),
        (25, 0.6, 42),
        (42, 0.6, 70),
        (30, 0.6, 50),
        (10, 0.15, 67),
        (42, 1.0, 42),
        (1, 1.0, 1),
    ],
)
def test_real_trays(n_stages, efficiency, expected):
    trays = real_trays(n_stages, efficiency)
    assert trays == expected
    assert type(trays) is int


def test_real_trays_is_guarded_where_the_plain_ceiling_is_one_tray_too_many():
    assert (math.ceil(42 / 0.7), math.ceil(21 / 0.7)) == (61, 31)
    assert (real_trays(42, 0.7), real_trays(21, 0.7)) == (60, 30)


def test_real_trays_agrees_with_whole_number_arithmetic_for_two_decimal_efficiencies():
    plain_ceiling_wrong = 0
    for hundredths in range(1, 101):
        efficiency = hundredths / 100
        for n_stages in range(1, 201):
            exact = -(-100 * n_stages // hundredths)
            assert real_trays(n_stages, efficiency) == exact, (n_stages, efficiency)
            if math.ceil(n_stages / efficiency) != exact:
                plain_ceiling_wrong += 1
    assert plain_ceiling_wrong


def test_real_trays_forgives_floating_point_error_only():
    assert real_trays(60, 60 / 60.000001) == 61
    assert real_trays(60, 0.999) == 61
    assert real_trays(10, 0.3) == 34
    assert math.ceil(5 / (1 - 0.9)) == 51
    assert real_trays(5, 1 - 0.9) == 50


@pytest.mark.parametrize(
    ("n_stages", "efficiency"),
    [
        (0, 0.7),
        (-3, 0.7),
        (42.5, 0.7),
        (42, 0.0),
        (42, -0.1),
        (42, 1.0000001),
        (42, 1.5),
        (42, math.nan),
        (42, math.inf),
        (42, 1e-307),
        (True, 0.7),
    ],
)
def test_real_trays_refuses_meaningless_inputs(n_stages, efficiency):
    with pytest.raises(ValueError):
        real_trays(n_stages, efficiency)
