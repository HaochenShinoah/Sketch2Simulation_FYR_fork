"""Stand-in tests of case_basis (stream C-CB; amendment 4).

Every input is made up: components A, B and C with round molecular weights,
round flows, fractions, pressures and boiling points that belong to no case.
Each expected value is a hand calculation written beside it.
"""

from __future__ import annotations

import ast
import inspect
import math

import pytest

from sketch2sim.optim import case_basis
from sketch2sim.optim.case_basis import (
    CONSTANTS,
    DEFAULT_RULES,
    CaseBasisError,
    FractionError,
    InputValueError,
    SeparationError,
    UnknownUnitError,
    VolatilityError,
    alpha_from_boiling_points,
    default_reflux,
    default_stages,
    mass_to_molar_feed,
    to_kpa_abs,
)

MW = {"A": 20.0, "B": 50.0, "C": 80.0}  # kg/kmol, made up


# --------------------------------------------------------------------------
# mass_to_molar_feed


def test_mass_feed_in_kg_h_to_kmol_h():
    # 1000 kg/h at 40 % A, 60 % B by mass:
    # A 400 / 20 = 20 kmol/h, B 600 / 50 = 12 kmol/h; total 32 kmol/h;
    # x_A = 20 / 32 = 0.625, x_B = 0.375; mean MW = 1000 / 32 = 31.25 kg/kmol.
    feed = mass_to_molar_feed(1000.0, "kg/h", {"A": 0.4, "B": 0.6}, "mass", MW)
    assert feed.flow_kmol_h == pytest.approx(32.0)
    assert feed.mole_fractions == pytest.approx({"A": 0.625, "B": 0.375})
    assert feed.mean_molecular_weight == pytest.approx(31.25)
    assert feed.composition_sum == pytest.approx(1.0)


def test_mass_feed_back_to_mass_flows():
    # The other way, by hand: each component's kmol/h times its MW gives back
    # its kg/h; 0.625 * 32 * 20 = 400 kg/h of A, 0.375 * 32 * 50 = 600 kg/h of B.
    feed = mass_to_molar_feed(1000.0, "kg/h", {"A": 0.4, "B": 0.6}, "mass", MW)
    kg_h = {n: x * feed.flow_kmol_h * MW[n] for n, x in feed.mole_fractions.items()}
    assert kg_h == pytest.approx({"A": 400.0, "B": 600.0})
    assert feed.flow_kmol_h * feed.mean_molecular_weight == pytest.approx(1000.0)


def test_tonnes_per_hour_are_thousand_kg_per_hour():
    # 1 t/h = 1000 kg/h: the same 32 kmol/h as above.
    feed = mass_to_molar_feed(1.0, "t/h", {"A": 0.4, "B": 0.6}, "mass", MW)
    assert feed.flow_kmol_h == pytest.approx(32.0)
    assert feed.mole_fractions == pytest.approx({"A": 0.625, "B": 0.375})


def test_mole_composition_with_a_mass_flow():
    # 700 kg/h at 50 % A, 50 % B by mole: mean MW = 0.5 * 20 + 0.5 * 50 = 35;
    # 700 / 35 = 20 kmol/h; the mole fractions stay as given.
    feed = mass_to_molar_feed(700.0, "kg/h", {"A": 0.5, "B": 0.5}, "mole", MW)
    assert feed.flow_kmol_h == pytest.approx(20.0)
    assert feed.mole_fractions == pytest.approx({"A": 0.5, "B": 0.5})
    assert feed.mean_molecular_weight == pytest.approx(35.0)
    # Back: 20 kmol/h * 35 kg/kmol = 700 kg/h.
    assert feed.flow_kmol_h * feed.mean_molecular_weight == pytest.approx(700.0)


def test_mass_composition_with_a_molar_flow():
    # 10 kmol/h whose composition is printed by mass: the flow keeps its value;
    # x_A = (0.4 / 20) / (0.4 / 20 + 0.6 / 50) = 0.02 / 0.032 = 0.625.
    feed = mass_to_molar_feed(10.0, "kmol/h", {"A": 0.4, "B": 0.6}, "mass", MW)
    assert feed.flow_kmol_h == pytest.approx(10.0)
    assert feed.mole_fractions == pytest.approx({"A": 0.625, "B": 0.375})


def test_molar_flow_and_mole_composition_pass_through():
    feed = mass_to_molar_feed(
        10.0, "kmol/h", {"A": 0.2, "B": 0.3, "C": 0.5}, "mole", MW
    )
    assert feed.flow_kmol_h == pytest.approx(10.0)
    assert feed.mole_fractions == pytest.approx({"A": 0.2, "B": 0.3, "C": 0.5})
    # Mean MW = 0.2 * 20 + 0.3 * 50 + 0.5 * 80 = 4 + 15 + 40 = 59.
    assert feed.mean_molecular_weight == pytest.approx(59.0)


def test_three_component_mass_feed():
    # 2000 kg/h at 10 % A, 40 % B, 50 % C by mass:
    # A 200 / 20 = 10, B 800 / 50 = 16, C 1000 / 80 = 12.5; total 38.5 kmol/h;
    # x = 10 / 38.5, 16 / 38.5, 12.5 / 38.5.
    feed = mass_to_molar_feed(
        2000.0, "kg/h", {"A": 0.1, "B": 0.4, "C": 0.5}, "mass", MW
    )
    assert feed.flow_kmol_h == pytest.approx(38.5)
    assert feed.mole_fractions == pytest.approx(
        {"A": 10.0 / 38.5, "B": 16.0 / 38.5, "C": 12.5 / 38.5}
    )
    assert list(feed.mole_fractions) == ["A", "B", "C"]


def test_a_rounded_composition_is_divided_by_its_sum():
    # 0.333 three times adds up to 0.999; each fraction may be off by 0.0005,
    # so the sum may miss one by 0.0015: accepted, and divided by 0.999 to
    # 1/3 each. 1000 kg/h: A 333.333 / 20 = 16.6667, B 333.333 / 50 = 6.6667,
    # C 333.333 / 80 = 4.1667; total 27.5 kmol/h; x_A = 16.6667 / 27.5 = 0.606061,
    # x_B = 0.242424, x_C = 0.151515; mean MW = 1000 / 27.5 = 36.3636.
    feed = mass_to_molar_feed(
        1000.0, "kg/h", {"A": 0.333, "B": 0.333, "C": 0.333}, "mass", MW
    )
    assert feed.composition_sum == pytest.approx(0.999)
    assert feed.flow_kmol_h == pytest.approx(27.5)
    assert feed.mole_fractions == pytest.approx(
        {"A": 0.606061, "B": 0.242424, "C": 0.151515}, rel=1e-5
    )
    assert feed.mean_molecular_weight == pytest.approx(36.3636, rel=1e-5)


def test_computed_fractions_pass_within_float_rounding():
    # 1/3 three times, as a computation gives it: the sum is one to the last bit.
    feed = mass_to_molar_feed(
        30.0, "kmol/h", {"A": 1 / 3, "B": 1 / 3, "C": 1 / 3}, "mole", MW
    )
    assert feed.mole_fractions == pytest.approx({"A": 1 / 3, "B": 1 / 3, "C": 1 / 3})
    # Whole-number fractions are exact: a pure feed.
    pure = mass_to_molar_feed(30.0, "kmol/h", {"A": 1, "B": 0}, "mole", MW)
    assert pure.mole_fractions == {"A": 1.0, "B": 0.0}


@pytest.mark.parametrize(
    "composition",
    [
        {"A": 0.2, "B": 0.3},  # sums to 0.5; one decimal each allows 0.1
        {"A": 0.9, "B": 0.9},  # sums to 1.8
        {"A": 0.48, "B": 0.49},  # sums to 0.97; two decimals each allow 0.01
        {"A": 1, "B": 1},  # whole numbers are exact: sums to 2
    ],
)
def test_a_composition_that_misses_one_beyond_its_rounding(composition):
    with pytest.raises(FractionError, match="misses one"):
        mass_to_molar_feed(1000.0, "kg/h", composition, "mass", MW)


def test_a_zero_fraction_stays_zero_and_extra_weights_are_not_used():
    feed = mass_to_molar_feed(
        1000.0, "kg/h", {"A": 0.4, "B": 0.6, "C": 0.0}, "mass", MW
    )
    assert feed.mole_fractions["C"] == 0.0
    assert feed.flow_kmol_h == pytest.approx(32.0)
    more = dict(MW, D=999.0)
    assert mass_to_molar_feed(
        1000.0, "kg/h", {"A": 0.4, "B": 0.6}, "mass", more
    ).flow_kmol_h == (pytest.approx(32.0))


@pytest.mark.parametrize("unit", ["lb/h", "kmol/s", "KG/H", "kg/hr", "", None, 5])
def test_unknown_flow_unit(unit):
    with pytest.raises(UnknownUnitError):
        mass_to_molar_feed(1000.0, unit, {"A": 1.0}, "mass", MW)


@pytest.mark.parametrize("basis", ["volume", "Mole", "molar", None])
def test_unknown_composition_basis(basis):
    with pytest.raises(UnknownUnitError):
        mass_to_molar_feed(1000.0, "kg/h", {"A": 1.0}, basis, MW)


@pytest.mark.parametrize("value", [-0.1, 1.2, math.nan, math.inf, "0.5", None, True])
def test_a_fraction_outside_0_to_1_or_not_a_number(value):
    with pytest.raises(FractionError):
        mass_to_molar_feed(1000.0, "kg/h", {"A": value, "B": 0.5}, "mass", MW)


@pytest.mark.parametrize("flow", [0.0, -5.0, math.nan, math.inf, "1000", None])
def test_a_flow_that_is_not_a_positive_number(flow):
    with pytest.raises(InputValueError):
        mass_to_molar_feed(flow, "kg/h", {"A": 1.0}, "mass", MW)


def test_a_missing_or_bad_molecular_weight():
    with pytest.raises(InputValueError, match="no molecular weight"):
        mass_to_molar_feed(1000.0, "kg/h", {"A": 0.5, "X": 0.5}, "mass", MW)
    for weight in (0.0, -20.0, math.nan, "20"):
        with pytest.raises(InputValueError):
            mass_to_molar_feed(1000.0, "kg/h", {"A": 1.0}, "mass", {"A": weight})


@pytest.mark.parametrize(
    "composition", [{}, {"A": 0.0, "B": 0.0}, [("A", 1.0)], None, {"": 1.0}]
)
def test_a_composition_that_is_empty_zero_or_not_a_mapping(composition):
    with pytest.raises(InputValueError):
        mass_to_molar_feed(1000.0, "kg/h", composition, "mass", MW)


def test_results_beyond_the_range_of_a_float_are_refused():
    # 1e306 t/h of a component of 1e-5 kg/kmol is 1e314 kmol/h: beyond a float.
    with pytest.raises(InputValueError, match="range of a float"):
        mass_to_molar_feed(1e306, "t/h", {"A": 1.0}, "mass", {"A": 1e-5})
    # A molecular weight of 1e-320 kg/kmol: 1 / 1e-320 moles per kg overflows.
    with pytest.raises(InputValueError, match="range of a float"):
        mass_to_molar_feed(1000.0, "kg/h", {"A": 1.0}, "mass", {"A": 1e-320})


# --------------------------------------------------------------------------
# to_kpa_abs


def test_absolute_pressures_in_each_unit():
    # 250 kPa = 2.5 bar = 0.25 MPa.
    assert to_kpa_abs(250.0, "kPa", False) == pytest.approx(250.0)
    assert to_kpa_abs(2.5, "bar", False) == pytest.approx(250.0)
    assert to_kpa_abs(0.25, "MPa", False) == pytest.approx(250.0)


def test_gauge_pressures_get_the_standard_atmosphere():
    # 5 bar gauge = 500 kPa + 101.325 kPa = 601.325 kPa absolute.
    assert to_kpa_abs(5.0, "bar", True) == pytest.approx(601.325)
    # 0 kPa gauge is one atmosphere; 0.1 MPa gauge = 100 + 101.325.
    assert to_kpa_abs(0.0, "kPa", True) == pytest.approx(101.325)
    assert to_kpa_abs(0.1, "MPa", True) == pytest.approx(201.325)
    # A vacuum gauge reading: -50 kPa gauge = 51.325 kPa absolute.
    assert to_kpa_abs(-50.0, "kPa", True) == pytest.approx(51.325)


def test_gauge_pressure_back_by_hand():
    # The other way: (601.325 - 101.325) / 100 = 5 bar gauge.
    absolute = to_kpa_abs(5.0, "bar", True)
    assert (absolute - 101.325) / 100.0 == pytest.approx(5.0)
    assert to_kpa_abs(absolute, "kPa", False) == pytest.approx(absolute)


def test_pressure_basis_strings_of_the_answer_sheet():
    assert to_kpa_abs(5.0, "bar", "gauge") == pytest.approx(601.325)
    assert to_kpa_abs(5.0, "bar", "absolute") == pytest.approx(500.0)


@pytest.mark.parametrize("unit", ["psi", "atm", "kpa", "barg", "Pa", "", None])
def test_unknown_pressure_unit(unit):
    with pytest.raises(UnknownUnitError):
        to_kpa_abs(1.0, unit, False)


@pytest.mark.parametrize("gauge", [1, 0, "yes", "Gauge", "abs", None])
def test_gauge_flag_that_is_not_a_bool_or_a_basis(gauge):
    with pytest.raises(UnknownUnitError):
        to_kpa_abs(1.0, "bar", gauge)


@pytest.mark.parametrize(
    ("value", "unit", "gauge"),
    [
        (0.0, "kPa", False),
        (-1.0, "bar", False),
        (-2.0, "bar", True),
        (math.nan, "kPa", False),
        (math.inf, "kPa", True),
        ("5", "bar", False),
        (1e308, "MPa", False),
    ],
)
def test_a_pressure_that_is_not_a_positive_finite_number_absolute(value, unit, gauge):
    # -2 bar gauge = -200 + 101.325 = -98.675 kPa absolute: refused.
    # 1e308 MPa = 1e311 kPa: beyond a float, refused.
    with pytest.raises(InputValueError):
        to_kpa_abs(value, unit, gauge)


# --------------------------------------------------------------------------
# default_stages


def test_fenske_multiple_and_kirkbride_on_a_symmetric_split():
    # alpha 2.4, x_D 0.95, x_B 0.05, x_F 0.5.
    # Fenske: ln[(0.95/0.05)(0.95/0.05)] / ln 2.4 = ln 361 / ln 2.4
    #       = 5.888878 / 0.875469 = 6.726543; times 2 = 13.453086 -> 14 stages.
    # Kirkbride: B/D = (0.95-0.5)/(0.5-0.05) = 1; (1-x_F)/x_F = 1;
    # (x_B/(1-x_D))^2 = (0.05/0.05)^2 = 1; ratio = 1^0.206 = 1;
    # above the feed 14 * 1/2 = 7; feed stage 8.
    est = default_stages(2.4, 0.95, 0.05, 0.5)
    assert est.n_min == pytest.approx(6.726543, rel=1e-6)
    assert est.n_from_multiple == pytest.approx(13.453086, rel=1e-6)
    assert est.n_stages == 14
    assert est.clipped is None
    assert est.kirkbride_ratio == pytest.approx(1.0)
    assert est.n_above_feed == 7
    assert est.feed_stage == 8
    assert est.rule == "case_basis.default_stages"


def test_fenske_multiple_and_kirkbride_on_an_uneven_split():
    # alpha 3, x_D 0.98, x_B 0.02, x_F 0.4.
    # Fenske: ln[(0.98/0.02)(0.98/0.02)] / ln 3 = ln 2401 / ln 3
    #       = 7.783641 / 1.098612 = 7.084975; times 2 = 14.169950 -> 15 stages.
    # Kirkbride: B/D = (0.98-0.4)/(0.4-0.02) = 0.58/0.38 = 1.526316;
    # (1-x_F)/x_F = 0.6/0.4 = 1.5; (0.02/0.02)^2 = 1; product 2.289474;
    # ratio = 2.289474^0.206 = exp(0.206 * 0.828322) = 1.186057;
    # above the feed 15 * 1.186057 / 2.186057 = 8.138 -> 8; feed stage 9.
    est = default_stages(3.0, 0.98, 0.02, 0.4)
    assert est.n_min == pytest.approx(7.084975, rel=1e-6)
    assert est.n_stages == 15
    assert est.clipped is None
    assert est.kirkbride_ratio == pytest.approx(1.186057, rel=1e-6)
    assert est.n_above_feed == 8
    assert est.feed_stage == 9


def test_clip_at_the_low_end_of_the_range():
    # alpha 10, x_D 0.9, x_B 0.1, x_F 0.5: ln 81 / ln 10 = 4.394449 / 2.302585
    # = 1.908485; times 2 = 3.816970 -> 4, below 10: clipped to 10.
    # Kirkbride ratio 1 (symmetric): 10 * 1/2 = 5 above the feed; feed stage 6.
    est = default_stages(10.0, 0.9, 0.1, 0.5)
    assert est.n_min == pytest.approx(1.908485, rel=1e-6)
    assert est.n_stages == 10
    assert est.clipped == "low"
    assert est.feed_stage == 6


def test_clip_at_the_high_end_of_the_range():
    # alpha 1.1, x_D 0.95, x_B 0.05, x_F 0.5: ln 361 / ln 1.1 = 5.888878 / 0.095310
    # = 61.786453; times 2 = 123.572906 -> 124, above 100: clipped to 100.
    # Kirkbride ratio 1: 50 above the feed; feed stage 51.
    est = default_stages(1.1, 0.95, 0.05, 0.5)
    assert est.n_min == pytest.approx(61.786453, rel=1e-6)
    assert est.n_stages == 100
    assert est.clipped == "high"
    assert est.feed_stage == 51


def test_the_ends_of_the_range_are_inside_it():
    # alpha 2, x_D 0.84, x_B 0.16: ln[(0.84/0.16)^2] / ln 2 = ln 27.5625 / ln 2
    # = 3.316456 / 0.693147 = 4.784635; times 2 = 9.569 -> 10, not clipped.
    low = default_stages(2.0, 0.84, 0.16, 0.5)
    assert low.n_min == pytest.approx(4.784635, rel=1e-6)
    assert (low.n_stages, low.clipped) == (10, None)
    # alpha 1.1, x_D 0.915, x_B 0.085: ln[(0.915/0.085)^2] / ln 1.1
    # = ln 115.879 / 0.095310 = 4.752546 / 0.095310 = 49.86; times 2 = 99.73
    # -> 100, not clipped.
    high = default_stages(1.1, 0.915, 0.085, 0.5)
    assert high.n_min == pytest.approx(49.86, rel=1e-3)
    assert (high.n_stages, high.clipped) == (100, None)


def test_a_minimum_just_below_the_range_end_is_clipped():
    # x_D 0.99, x_B 0.01: (0.99/0.01)^2 = 9801. With alpha = 9801^(1/99.5),
    # n_min = ln 9801 / ln alpha = 99.5 (by construction): kept, clipped to 100.
    est = default_stages(9801 ** (1 / 99.5), 0.99, 0.01, 0.5)
    assert est.n_min == pytest.approx(99.5)
    assert (est.n_stages, est.clipped) == (100, "high")
    assert est.feed_stage == 51


def test_a_minimum_at_or_beyond_the_range_end_is_refused():
    # alpha 1.05, x_D 0.99, x_B 0.01: ln 9801 / ln 1.05 = 9.190240 / 0.048790
    # = 188.36 stages at total reflux, beyond 100.
    with pytest.raises(SeparationError, match="Fenske minimum"):
        default_stages(1.05, 0.99, 0.01, 0.5)
    # With alpha = 9801^(1/100.5), n_min = 100.5 (by construction): refused.
    with pytest.raises(SeparationError, match="Fenske minimum"):
        default_stages(9801 ** (1 / 100.5), 0.99, 0.01, 0.5)


def test_feed_stage_kept_below_the_top_stage():
    # alpha 2, x_D 0.9, x_B 0.01, x_F 0.89999 (a feed almost as rich as the top):
    # Fenske ln[(0.9/0.1)(0.99/0.01)] / ln 2 = ln 891 / ln 2 = 9.799282;
    # times 2 = 19.598563 -> 20 stages.
    # Kirkbride: B/D = 0.00001/0.88999 = 1.123608e-5; (1-x_F)/x_F = 0.111123;
    # (0.01/0.1)^2 = 0.01; product 1.248592e-8; ratio 0.023543;
    # above the feed 20 * 0.023543 / 1.023543 = 0.46 -> 0, kept at 1: stage 2.
    est = default_stages(2.0, 0.9, 0.01, 0.89999)
    assert est.n_stages == 20
    assert est.kirkbride_ratio == pytest.approx(0.023543, rel=1e-4)
    assert est.n_above_feed == 1
    assert est.feed_stage == 2


def test_feed_stage_kept_above_the_reboiler():
    # alpha 2, x_D 0.9, x_B 0.01, x_F 0.010001 (a feed almost as lean as the
    # bottoms): 20 stages as above. Kirkbride: B/D = 0.889999/0.000001 = 889999;
    # (1-x_F)/x_F = 98.99; times 0.01: product 881010; ratio 16.775136;
    # above the feed 20 * 16.775136 / 17.775136 = 18.87 -> 19, kept at
    # 20 - 2 = 18: feed stage 19, one above the reboiler (stage 20).
    est = default_stages(2.0, 0.9, 0.01, 0.010001)
    assert est.n_stages == 20
    assert est.kirkbride_ratio == pytest.approx(16.775136, rel=1e-5)
    assert est.n_above_feed == 18
    assert est.feed_stage == 19


def test_extreme_fractions_give_a_result_or_a_named_error():
    # Products that would overflow are summed as logarithms.
    est = default_stages(1e300, 0.9, 1e-300, 2e-300)
    assert est.clipped == "low"
    assert 2 <= est.feed_stage <= est.n_stages - 1
    # A distillate of 1 - 1e-16 and a bottoms of 1e-300 need about 1050 stages.
    with pytest.raises(SeparationError):
        default_stages(2.0, 1.0 - 1e-16, 1e-300, 0.5)


@pytest.mark.parametrize(
    "alpha", [1.0, 0.8, -2.0, math.nan, math.inf, True, "2.5", None]
)
def test_stages_refuse_a_relative_volatility_of_1_or_less(alpha):
    with pytest.raises(VolatilityError):
        default_stages(alpha, 0.95, 0.05, 0.5)


@pytest.mark.parametrize(
    ("x_d", "x_b", "x_f"),
    [
        (1.0, 0.05, 0.5),
        (0.95, 0.0, 0.5),
        (1.2, 0.05, 0.5),
        (0.95, -0.1, 0.5),
        (0.95, 0.05, 1.5),
        (math.nan, 0.05, 0.5),
        ("0.95", 0.05, 0.5),
    ],
)
def test_stages_refuse_a_fraction_outside_0_to_1(x_d, x_b, x_f):
    with pytest.raises(FractionError):
        default_stages(2.5, x_d, x_b, x_f)


@pytest.mark.parametrize(
    ("x_d", "x_b", "x_f"),
    [
        (0.95, 0.5, 0.5),
        (0.5, 0.05, 0.5),
        (0.05, 0.95, 0.5),
        (0.9, 0.2, 0.1),
        (0.4, 0.05, 0.6),
    ],
)
def test_stages_refuse_fractions_out_of_order(x_d, x_b, x_f):
    with pytest.raises(SeparationError):
        default_stages(2.5, x_d, x_b, x_f)


# --------------------------------------------------------------------------
# default_reflux


def test_underwood_minimum_reflux_against_the_pinch_by_hand():
    # alpha 2.5, x_F 0.5, x_D 0.95, saturated liquid (q = 1).
    # Underwood: theta = 2.5 / (1 + 1.5 * 0.5) = 2.5 / 1.75 = 1.428571;
    # r_min = 2.5*0.95/(2.5-1.428571) + 0.05/(1-1.428571) - 1
    #       = 2.216667 - 0.116667 - 1 = 1.1.
    # The same by the pinch at the feed: y* = 2.5*0.5/1.75 = 0.714286;
    # (x_D - y*)/(y* - x_F) = 0.235714 / 0.214286 = 1.1.
    # Start: 1.3 * 1.1 = 1.43.
    est = default_reflux(2.5, 0.5, 0.95)
    assert est.theta == pytest.approx(1.428571, rel=1e-6)
    assert est.r_min == pytest.approx(1.1)
    assert est.reflux_ratio == pytest.approx(1.43)
    assert est.rule == "case_basis.default_reflux"


def test_underwood_minimum_reflux_second_case():
    # alpha 4, x_F 0.25, x_D 0.9: theta = 4 / (1 + 3 * 0.25) = 2.285714;
    # by the pinch: y* = 4*0.25/1.75 = 0.571429;
    # r_min = (0.9 - 0.571429)/(0.571429 - 0.25) = 0.328571/0.321429 = 1.022222.
    # Start: 1.3 * 1.022222 = 1.328889.
    est = default_reflux(4.0, 0.25, 0.9)
    assert 1.0 < est.theta < 4.0
    assert est.theta == pytest.approx(2.285714, rel=1e-6)
    assert est.r_min == pytest.approx(1.022222, rel=1e-6)
    assert est.reflux_ratio == pytest.approx(1.328889, rel=1e-6)


def test_no_positive_minimum_reflux_is_refused():
    # alpha 4, x_F 0.5, x_D 0.75: y* = 4*0.5/2.5 = 0.8 > 0.75, so
    # r_min = (0.75 - 0.8)/(0.8 - 0.5) = -0.1667: no start reflux from the rule.
    with pytest.raises(SeparationError, match="not positive"):
        default_reflux(4.0, 0.5, 0.75)


def test_reflux_with_alpha_just_above_1():
    # alpha one bit above 1: no division by zero; a very large, finite start.
    est = default_reflux(math.nextafter(1.0, 2.0), 0.5, 0.95)
    assert math.isfinite(est.reflux_ratio) and est.r_min > 1e10
    # With a feed of 1e-300 the minimum reflux is beyond a float: refused.
    with pytest.raises(SeparationError, match="range of a float"):
        default_reflux(math.nextafter(1.0, 2.0), 1e-300, 0.5)
    # With the smallest float as the feed, (alpha - 1) x_F (1 - x_F) is zero.
    with pytest.raises(SeparationError, match="range of a float"):
        default_reflux(math.nextafter(1.0, 2.0), 5e-324, 0.5)


@pytest.mark.parametrize(("x_f", "x_d"), [(0.5, 0.5), (0.6, 0.5)])
def test_reflux_refuses_a_distillate_no_richer_than_the_feed(x_f, x_d):
    with pytest.raises(SeparationError):
        default_reflux(2.5, x_f, x_d)


@pytest.mark.parametrize("alpha", [1.0, 0.5, math.nan, "3", None])
def test_reflux_refuses_a_relative_volatility_of_1_or_less(alpha):
    with pytest.raises(VolatilityError):
        default_reflux(alpha, 0.5, 0.95)


@pytest.mark.parametrize(
    ("x_f", "x_d"), [(0.0, 0.9), (0.5, 1.0), (-0.1, 0.9), (0.5, 1.1)]
)
def test_reflux_refuses_a_fraction_outside_0_to_1(x_f, x_d):
    with pytest.raises(FractionError):
        default_reflux(2.5, x_f, x_d)


# --------------------------------------------------------------------------
# alpha_from_boiling_points


def test_alpha_at_one_atmosphere():
    # Boiling points 50 C and 100 C: 323.15 K and 373.15 K. At one atmosphere
    # the top and bottom temperatures are the boiling points themselves:
    # ln alpha_top = 10 * 50 / 323.15 = 1.547269; ln alpha_bottom = 10 * 50 /
    # 373.15 = 1.339944; geometric mean: ln alpha = 1.443606; alpha = 4.235945.
    assert alpha_from_boiling_points(50.0, 100.0, 101.325) == pytest.approx(
        4.235945, rel=1e-6
    )


def test_alpha_falls_with_the_pressure():
    # At 10 atm (1013.25 kPa) each boiling point is divided by
    # 1 - ln 10 / 10 = 0.76974149: top 323.15 / 0.76974149 = 419.8163 K,
    # bottom 373.15 / 0.76974149 = 484.7731 K; ln alpha_top = 10 * 50 / 419.8163
    # = 1.190997, ln alpha_bottom = 10 * 50 / 484.7731 = 1.031410; mean 1.111204;
    # alpha = 3.038013.
    # At 0.5 atm (50.6625 kPa): 1 - ln 0.5 / 10 = 1.06931472; top 302.2029 K,
    # bottom 348.9618 K; ln alpha_top = 1.654518, ln alpha_bottom = 1.432822;
    # mean 1.543670; alpha = 4.681739.
    high = alpha_from_boiling_points(50.0, 100.0, 1013.25)
    low = alpha_from_boiling_points(50.0, 100.0, 50.6625)
    assert high == pytest.approx(3.038013, rel=1e-6)
    assert low == pytest.approx(4.681739, rel=1e-6)
    assert 1.0 < high < alpha_from_boiling_points(50.0, 100.0, 101.325) < low


def test_alpha_feeds_the_column_rules():
    # The estimate is above 1, so the two column rules accept it.
    alpha = alpha_from_boiling_points(50.0, 100.0, 101.325)
    assert default_stages(alpha, 0.95, 0.05, 0.5).n_stages >= 10
    assert default_reflux(alpha, 0.5, 0.95).r_min > 0.0


@pytest.mark.parametrize(("light", "heavy"), [(100.0, 100.0), (100.0, 50.0)])
def test_alpha_refuses_a_light_key_that_does_not_boil_first(light, heavy):
    with pytest.raises(VolatilityError):
        alpha_from_boiling_points(light, heavy, 101.325)


def test_alpha_that_rounds_to_1_is_refused():
    # Near the reach of the estimate the slope 10 - ln(P/P_atm) is 1e-6; with
    # boiling points 1e-9 K apart, ln alpha is about 3e-18 and alpha is 1.0.
    with pytest.raises(VolatilityError):
        alpha_from_boiling_points(100.0, 100.0 + 1e-9, 101.325 * math.exp(9.999999))


@pytest.mark.parametrize(
    ("light", "heavy", "pressure"),
    [
        (-300.0, 100.0, 101.325),
        (-273.15, 100.0, 101.325),
        (50.0, 100.0, 0.0),
        (50.0, 100.0, -10.0),
        (math.nan, 100.0, 101.325),
        (50.0, 100.0, math.inf),
        ("50", 100.0, 101.325),
        (50.0, 100.0, 3.0e6),
        (-270.0, 726.85, 101.325),
    ],
)
def test_alpha_refuses_bad_temperatures_and_pressures(light, heavy, pressure):
    # 3.0e6 kPa is beyond 101.325 * e^10 = 2.23e6 kPa, where the slope
    # 10 - ln(P/P_atm) of the estimate reaches zero. Boiling points of 3.15 K
    # and 1000 K give ln alpha of about 1600: beyond a float.
    with pytest.raises(InputValueError):
        alpha_from_boiling_points(light, heavy, pressure)


# --------------------------------------------------------------------------
# The constants, the rules and the file


def test_every_error_is_a_named_case_basis_error():
    for error in (
        UnknownUnitError,
        FractionError,
        VolatilityError,
        SeparationError,
        InputValueError,
    ):
        assert issubclass(error, CaseBasisError)
        assert issubclass(error, ValueError)


def test_the_default_values_are_the_cited_ones():
    # Fixed before any function was run on any case (RULES.md rule 19).
    expected = {
        "ATMOSPHERE_KPA": 101.325,
        "TROUTON_RATIO": 10.0,
        "STAGE_MULTIPLE": 2.0,
        "REFLUX_FACTOR": 1.3,
        "STAGE_RANGE_MIN": 10,
        "STAGE_RANGE_MAX": 100,
    }
    defaults = {name: c.value for name, c in CONSTANTS.items() if c.kind == "DEFAULT"}
    assert defaults == expected


def test_every_constant_has_a_book_and_a_locator():
    assert CONSTANTS
    for name, constant in CONSTANTS.items():
        assert constant.name == name
        assert constant.kind in ("DEFAULT", "equation", "unit")
        assert (
            constant.book.strip()
            and constant.locator.strip()
            and constant.meaning.strip()
        )
        assert "p. " in constant.locator  # a page is named
        assert getattr(case_basis, name) == constant.value


def test_default_rules_name_every_default_each_rule_reads():
    # Each rule's entry in DEFAULT_RULES equals the DEFAULT constants that its
    # function's code names; together they cover every DEFAULT of the file.
    defaults = {n for n, c in CONSTANTS.items() if c.kind == "DEFAULT"}
    used = set()
    for rule, names in DEFAULT_RULES.items():
        module, function = rule.split(".")
        assert module == "case_basis"
        tree = ast.parse(inspect.getsource(getattr(case_basis, function)))
        read = {
            node.id for node in ast.walk(tree) if isinstance(node, ast.Name)
        } & defaults
        assert read == set(names), rule
        used |= read
    assert used == defaults


def test_the_file_is_pure():
    # No HYSYS, no model call, no file read: the module imports only these, and
    # calls no open().
    tree = ast.parse(inspect.getsource(case_basis))
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            imported.add(node.module)
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            assert node.func.id not in ("open", "exec", "eval", "__import__")
    assert imported <= {
        "__future__",
        "decimal",
        "math",
        "numbers",
        "collections.abc",
        "dataclasses",
    }
