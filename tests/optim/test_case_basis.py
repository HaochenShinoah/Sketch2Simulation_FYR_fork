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

MW = {"A": 20.0, "B": 50.0, "C": 80.0}


def test_mass_feed_in_kg_h_to_kmol_h():
    feed = mass_to_molar_feed(1000.0, "kg/h", {"A": 0.4, "B": 0.6}, "mass", MW)
    assert feed.flow_kmol_h == pytest.approx(32.0)
    assert feed.mole_fractions == pytest.approx({"A": 0.625, "B": 0.375})
    assert feed.mean_molecular_weight == pytest.approx(31.25)
    assert feed.composition_sum == pytest.approx(1.0)


def test_mass_feed_back_to_mass_flows():
    feed = mass_to_molar_feed(1000.0, "kg/h", {"A": 0.4, "B": 0.6}, "mass", MW)
    kg_h = {n: x * feed.flow_kmol_h * MW[n] for n, x in feed.mole_fractions.items()}
    assert kg_h == pytest.approx({"A": 400.0, "B": 600.0})
    assert feed.flow_kmol_h * feed.mean_molecular_weight == pytest.approx(1000.0)


def test_tonnes_per_hour_are_thousand_kg_per_hour():
    feed = mass_to_molar_feed(1.0, "t/h", {"A": 0.4, "B": 0.6}, "mass", MW)
    assert feed.flow_kmol_h == pytest.approx(32.0)
    assert feed.mole_fractions == pytest.approx({"A": 0.625, "B": 0.375})


def test_mole_composition_with_a_mass_flow():
    feed = mass_to_molar_feed(700.0, "kg/h", {"A": 0.5, "B": 0.5}, "mole", MW)
    assert feed.flow_kmol_h == pytest.approx(20.0)
    assert feed.mole_fractions == pytest.approx({"A": 0.5, "B": 0.5})
    assert feed.mean_molecular_weight == pytest.approx(35.0)
    assert feed.flow_kmol_h * feed.mean_molecular_weight == pytest.approx(700.0)


def test_mass_composition_with_a_molar_flow():
    feed = mass_to_molar_feed(10.0, "kmol/h", {"A": 0.4, "B": 0.6}, "mass", MW)
    assert feed.flow_kmol_h == pytest.approx(10.0)
    assert feed.mole_fractions == pytest.approx({"A": 0.625, "B": 0.375})


def test_molar_flow_and_mole_composition_pass_through():
    feed = mass_to_molar_feed(
        10.0, "kmol/h", {"A": 0.2, "B": 0.3, "C": 0.5}, "mole", MW
    )
    assert feed.flow_kmol_h == pytest.approx(10.0)
    assert feed.mole_fractions == pytest.approx({"A": 0.2, "B": 0.3, "C": 0.5})
    assert feed.mean_molecular_weight == pytest.approx(59.0)


def test_three_component_mass_feed():
    feed = mass_to_molar_feed(
        2000.0, "kg/h", {"A": 0.1, "B": 0.4, "C": 0.5}, "mass", MW
    )
    assert feed.flow_kmol_h == pytest.approx(38.5)
    assert feed.mole_fractions == pytest.approx(
        {"A": 10.0 / 38.5, "B": 16.0 / 38.5, "C": 12.5 / 38.5}
    )
    assert list(feed.mole_fractions) == ["A", "B", "C"]


def test_a_rounded_composition_is_divided_by_its_sum():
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
    feed = mass_to_molar_feed(
        30.0, "kmol/h", {"A": 1 / 3, "B": 1 / 3, "C": 1 / 3}, "mole", MW
    )
    assert feed.mole_fractions == pytest.approx({"A": 1 / 3, "B": 1 / 3, "C": 1 / 3})
    pure = mass_to_molar_feed(30.0, "kmol/h", {"A": 1, "B": 0}, "mole", MW)
    assert pure.mole_fractions == {"A": 1.0, "B": 0.0}


@pytest.mark.parametrize(
    "composition",
    [
        {"A": 0.2, "B": 0.3},
        {"A": 0.9, "B": 0.9},
        {"A": 0.48, "B": 0.49},
        {"A": 1, "B": 1},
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
    with pytest.raises(InputValueError, match="range of a float"):
        mass_to_molar_feed(1e306, "t/h", {"A": 1.0}, "mass", {"A": 1e-5})
    with pytest.raises(InputValueError, match="range of a float"):
        mass_to_molar_feed(1000.0, "kg/h", {"A": 1.0}, "mass", {"A": 1e-320})


def test_absolute_pressures_in_each_unit():
    assert to_kpa_abs(250.0, "kPa", False) == pytest.approx(250.0)
    assert to_kpa_abs(2.5, "bar", False) == pytest.approx(250.0)
    assert to_kpa_abs(0.25, "MPa", False) == pytest.approx(250.0)


def test_gauge_pressures_get_the_standard_atmosphere():
    assert to_kpa_abs(5.0, "bar", True) == pytest.approx(601.325)
    assert to_kpa_abs(0.0, "kPa", True) == pytest.approx(101.325)
    assert to_kpa_abs(0.1, "MPa", True) == pytest.approx(201.325)
    assert to_kpa_abs(-50.0, "kPa", True) == pytest.approx(51.325)


def test_gauge_pressure_back_by_hand():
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
    with pytest.raises(InputValueError):
        to_kpa_abs(value, unit, gauge)


def test_fenske_multiple_and_kirkbride_on_a_symmetric_split():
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
    est = default_stages(3.0, 0.98, 0.02, 0.4)
    assert est.n_min == pytest.approx(7.084975, rel=1e-6)
    assert est.n_stages == 15
    assert est.clipped is None
    assert est.kirkbride_ratio == pytest.approx(1.186057, rel=1e-6)
    assert est.n_above_feed == 8
    assert est.feed_stage == 9


def test_clip_at_the_low_end_of_the_range():
    est = default_stages(10.0, 0.9, 0.1, 0.5)
    assert est.n_min == pytest.approx(1.908485, rel=1e-6)
    assert est.n_stages == 10
    assert est.clipped == "low"
    assert est.feed_stage == 6


def test_clip_at_the_high_end_of_the_range():
    est = default_stages(1.1, 0.95, 0.05, 0.5)
    assert est.n_min == pytest.approx(61.786453, rel=1e-6)
    assert est.n_stages == 100
    assert est.clipped == "high"
    assert est.feed_stage == 51


def test_the_ends_of_the_range_are_inside_it():
    low = default_stages(2.0, 0.84, 0.16, 0.5)
    assert low.n_min == pytest.approx(4.784635, rel=1e-6)
    assert (low.n_stages, low.clipped) == (10, None)
    high = default_stages(1.1, 0.915, 0.085, 0.5)
    assert high.n_min == pytest.approx(49.86, rel=1e-3)
    assert (high.n_stages, high.clipped) == (100, None)


def test_a_minimum_just_below_the_range_end_is_clipped():
    est = default_stages(9801 ** (1 / 99.5), 0.99, 0.01, 0.5)
    assert est.n_min == pytest.approx(99.5)
    assert (est.n_stages, est.clipped) == (100, "high")
    assert est.feed_stage == 51


def test_a_minimum_at_or_beyond_the_range_end_is_refused():
    with pytest.raises(SeparationError, match="Fenske minimum"):
        default_stages(1.05, 0.99, 0.01, 0.5)
    with pytest.raises(SeparationError, match="Fenske minimum"):
        default_stages(9801 ** (1 / 100.5), 0.99, 0.01, 0.5)


def test_feed_stage_kept_below_the_top_stage():
    est = default_stages(2.0, 0.9, 0.01, 0.89999)
    assert est.n_stages == 20
    assert est.kirkbride_ratio == pytest.approx(0.023543, rel=1e-4)
    assert est.n_above_feed == 1
    assert est.feed_stage == 2


def test_feed_stage_kept_above_the_reboiler():
    est = default_stages(2.0, 0.9, 0.01, 0.010001)
    assert est.n_stages == 20
    assert est.kirkbride_ratio == pytest.approx(16.775136, rel=1e-5)
    assert est.n_above_feed == 18
    assert est.feed_stage == 19


def test_extreme_fractions_give_a_result_or_a_named_error():
    est = default_stages(1e300, 0.9, 1e-300, 2e-300)
    assert est.clipped == "low"
    assert 2 <= est.feed_stage <= est.n_stages - 1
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


def test_underwood_minimum_reflux_against_the_pinch_by_hand():
    est = default_reflux(2.5, 0.5, 0.95)
    assert est.theta == pytest.approx(1.428571, rel=1e-6)
    assert est.r_min == pytest.approx(1.1)
    assert est.reflux_ratio == pytest.approx(1.43)
    assert est.rule == "case_basis.default_reflux"


def test_underwood_minimum_reflux_second_case():
    est = default_reflux(4.0, 0.25, 0.9)
    assert 1.0 < est.theta < 4.0
    assert est.theta == pytest.approx(2.285714, rel=1e-6)
    assert est.r_min == pytest.approx(1.022222, rel=1e-6)
    assert est.reflux_ratio == pytest.approx(1.328889, rel=1e-6)


def test_no_positive_minimum_reflux_is_refused():
    with pytest.raises(SeparationError, match="not positive"):
        default_reflux(4.0, 0.5, 0.75)


def test_reflux_with_alpha_just_above_1():
    est = default_reflux(math.nextafter(1.0, 2.0), 0.5, 0.95)
    assert math.isfinite(est.reflux_ratio) and est.r_min > 1e10
    with pytest.raises(SeparationError, match="range of a float"):
        default_reflux(math.nextafter(1.0, 2.0), 1e-300, 0.5)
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


def test_alpha_at_one_atmosphere():
    assert alpha_from_boiling_points(50.0, 100.0, 101.325) == pytest.approx(
        4.235945, rel=1e-6
    )


def test_alpha_falls_with_the_pressure():
    high = alpha_from_boiling_points(50.0, 100.0, 1013.25)
    low = alpha_from_boiling_points(50.0, 100.0, 50.6625)
    assert high == pytest.approx(3.038013, rel=1e-6)
    assert low == pytest.approx(4.681739, rel=1e-6)
    assert 1.0 < high < alpha_from_boiling_points(50.0, 100.0, 101.325) < low


def test_alpha_feeds_the_column_rules():
    alpha = alpha_from_boiling_points(50.0, 100.0, 101.325)
    assert default_stages(alpha, 0.95, 0.05, 0.5).n_stages >= 10
    assert default_reflux(alpha, 0.5, 0.95).r_min > 0.0


@pytest.mark.parametrize(("light", "heavy"), [(100.0, 100.0), (100.0, 50.0)])
def test_alpha_refuses_a_light_key_that_does_not_boil_first(light, heavy):
    with pytest.raises(VolatilityError):
        alpha_from_boiling_points(light, heavy, 101.325)


def test_alpha_that_rounds_to_1_is_refused():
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
    with pytest.raises(InputValueError):
        alpha_from_boiling_points(light, heavy, pressure)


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
        assert "p. " in constant.locator
        assert getattr(case_basis, name) == constant.value


def test_default_rules_name_every_default_each_rule_reads():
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
