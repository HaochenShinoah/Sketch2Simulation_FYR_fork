"""The pydantic model's ranges, unit allow-lists and relations (C0 row of plan section 5)."""

from __future__ import annotations

import pytest

from sketch2sim.optim.settings import SettingsError, load_settings
from sketch2sim.optim.settings.model import validate_resolved

from .conftest import WorkbookEditor


def problems_after(path, edit) -> list[str]:
    with WorkbookEditor(path) as wb:
        edit(wb)
    with pytest.raises(SettingsError) as info:
        load_settings(path)
    return [str(p) for p in info.value.problems]


CASES = {
    # units
    "unit not allowed": (
        lambda wb: wb.set("run", "production_target", "t/d", column="unit"),
        "unit 't/d' is not allowed",
    ),
    "unit missing": (
        lambda wb: wb.set("run", "operating_hours", None, column="unit"),
        "unit missing",
    ),
    # ranges: the workbook's min / max and the hard limits
    "below the row's min": (
        lambda wb: (
            wb.set("optimizer", "solve_budget", 50, column="min"),
            wb.set("optimizer", "solve_budget", 10),
        ),
        "below the row's min",
    ),
    "interest rate of 1": (
        lambda wb: wb.set("economics", "interest_rate", 1.0),
        "must be < 1",
    ),
    "negative interest rate": (
        lambda wb: wb.set("economics", "interest_rate", -0.01),
        "must be >= 0",
    ),
    "operating hours above 8760": (
        lambda wb: wb.set("run", "operating_hours", 8761),
        "must be <= 8760",
    ),
    "purity of 0": (lambda wb: wb.set("run", "purity_min", 0), "must be > 0"),
    "zero production": (
        lambda wb: wb.set("run", "production_target", 0),
        "must be > 0",
    ),
    # relations
    "n_dep above n_life": (
        lambda wb: wb.set("economics", "n_dep", 12),
        "n_dep 12 exceeds n_life 10",
    ),
    "radii inverted": (
        lambda wb: wb.set("optimizer", "cobyqa_radius_final", 0.2),
        "cobyqa_radius_final must be below cobyqa_radius_init",
    ),
    "radii equal": (
        lambda wb: wb.set("optimizer", "cobyqa_radius_final", 0.1),
        "cobyqa_radius_final must be below cobyqa_radius_init",
    ),
    "all weights zero": (
        lambda wb: [
            wb.set("run", k, 0) for k in ("weight_capex", "weight_opex", "weight_co2e")
        ],
        "the three weights are all zero",
    ),
    # run name
    "reserved run name": (
        lambda wb: wb.set("run", "run_name", "CON"),
        "not a valid Windows folder name",
    ),
    "run name with a slash": (
        lambda wb: wb.set("run", "run_name", "cs4/v12"),
        "cannot name a folder",
    ),
    # utilities: the price method is fixed per row
    "price method changed": (
        lambda wb: wb.set_wide(
            "tbl_utilities",
            {"utility": "Electricity"},
            "price_method",
            "ulrich_vasudevan",
        ),
        "the price method of 'Electricity' is fixed: market",
    ),
    "steam without boiler efficiency": (
        lambda wb: wb.set_wide(
            "tbl_utilities", {"utility": "HP Steam"}, "efficiency", None
        ),
        "required on this row (steam level and boiler)",
    ),
    "efficiency without heating value": (
        lambda wb: wb.set_wide(
            "tbl_utilities", {"utility": "Fired Heat"}, "heating_value", None
        ),
        "heating_value",
    ),
    "market row without price": (
        lambda wb: wb.set_wide(
            "tbl_utilities", {"utility": "Electricity"}, "price", None
        ),
        "required on this row (dated market price)",
    ),
    "UV row with a price": (
        lambda wb: wb.set_wide(
            "tbl_utilities", {"utility": "Cooling Water"}, "price", 0.01
        ),
        "must be blank on this row",
    ),
    "steam price unit": (
        lambda wb: wb.set_wide(
            "tbl_utilities", {"utility": "LP Steam"}, "unit", "USD/GJ"
        ),
        "unit 'USD/GJ' is not allowed; use USD/kg",
    ),
    "utility row deleted": (
        lambda wb: wb.clear_row("tbl_utilities", {"utility": "Refrigeration"}),
        "the row 'Refrigeration' is missing",
    ),
    # heating-value bases
    "per-GJ fuel price without basis": (
        lambda wb: wb.set_wide(
            "tbl_prices", {"material": "natural_gas"}, "heating_value", None
        ),
        "a USD/GJ price declares its heating value",
    ),
    "fuel factor without ncv_over_gcv": (
        lambda wb: wb.set_wide(
            "tbl_emissions", {"stream": "natural_gas_combustion"}, "ncv_over_gcv", None
        ),
        "ncv_over_gcv",
    ),
    "fuel factor not global": (
        lambda wb: wb.set_wide(
            "tbl_emissions", {"stream": "natural_gas_combustion"}, "region", "US"
        ),
        "fuel factors are global",
    ),
    # one region across prices and grid emission factors
    "region without a grid factor": (
        lambda wb: wb.set("run", "region", "UK"),
        "no grid_electricity row for region 'UK'",
    ),
    # wide-table choices and limits
    "price role misspelled": (
        lambda wb: wb.set_wide(
            "tbl_prices", {"material": "natural_gas"}, "role", "fuels"
        ),
        "'fuels' is not one of raw_material, by_product, fuel",
    ),
    "efficiency above 1": (
        lambda wb: wb.set_wide(
            "tbl_utilities", {"utility": "Fired Heat"}, "efficiency", 1.2
        ),
        "must be <= 1",
    ),
    "correlation range inverted": (
        lambda wb: wb.set_wide("tbl_correlations", {}, "s_min", 1e9),
        "s_max must exceed s_min",
    ),
}


@pytest.mark.parametrize("name", sorted(CASES))
def test_values_are_validated(cs4_workbook, name):
    edit, expected = CASES[name]
    problems = problems_after(cs4_workbook, edit)
    assert any(expected in p for p in problems), problems


@pytest.mark.parametrize("key", ["cobyqa_radius_init", "cobyqa_radius_final"])
def test_resolved_radius_with_the_wrong_type_reports_its_field(cs4_workbook, key):
    loaded = load_settings(cs4_workbook)
    loaded.data["optimizer"][key]["value"] = "invalid"

    with pytest.raises(SettingsError) as info:
        validate_resolved(loaded.data, ranges=loaded.ranges, origins=loaded.origins)

    path = f"optimizer.{key}"
    assert [str(p) for p in info.value.problems] == [
        f"{loaded.origins[path]} [{path}]: number expected, found 'invalid'"
    ]


def test_a_blank_run_name_is_refused(template_copy):
    """Decided 2026-11-12: C0 refuses a blank run_name; the shipped template is refused."""
    with pytest.raises(SettingsError) as info:
        load_settings(template_copy)
    problems = [str(p) for p in info.value.problems]
    assert len(problems) == 1
    assert "run.run_name" in problems[0] and "run_name is blank" in problems[0]


def test_choices_are_matched_without_case(cs4_workbook):
    with WorkbookEditor(cs4_workbook) as wb:
        wb.set_wide("tbl_prices", {"material": "natural_gas"}, "heating_value", "hhv")
    loaded = load_settings(cs4_workbook)
    assert loaded.data["prices"]["natural_gas"]["heating_value"] == "HHV"


def test_rows_of_another_region_are_left_out(cs4_workbook):
    with WorkbookEditor(cs4_workbook) as wb:
        gas = next(
            r for r in wb.wide_rows("tbl_prices") if r["material"] == "natural_gas"
        )
        wb.add_row("tbl_prices", {**gas, "region": "UK", "value": 9.99})
        grid = next(
            r
            for r in wb.wide_rows("tbl_emissions")
            if r["stream"] == "grid_electricity"
        )
        wb.add_row("tbl_emissions", {**grid, "region": "UK", "value": 0.177})
    loaded = load_settings(cs4_workbook)
    assert loaded.data["prices"]["natural_gas"]["region"] == "US"
    assert loaded.data["prices"]["natural_gas"]["value"] != 9.99
    assert loaded.data["emissions"]["grid_electricity"]["region"] == "US"
    # left out by design, but listed, so a misspelt region does not vanish silently
    assert len(loaded.left_out) == 2
    assert all("of region 'UK'" in line for line in loaded.left_out)


def test_price_dated_outside_the_cost_year_is_flagged_not_refused(cs4_workbook):
    with WorkbookEditor(cs4_workbook) as wb:
        wb.set_wide("tbl_prices", {"material": "natural_gas"}, "source_year", 2025)
    loaded = load_settings(cs4_workbook)
    assert "prices.natural_gas" in loaded.data["basis_flags"]


def test_widened_min_max_are_honoured(cs4_workbook):
    with WorkbookEditor(cs4_workbook) as wb:
        wb.set("optimizer", "solve_budget", None, column="max")
        wb.set("optimizer", "solve_budget", 5000)
    assert (
        load_settings(cs4_workbook).data["optimizer"]["solve_budget"]["value"] == 5000
    )
