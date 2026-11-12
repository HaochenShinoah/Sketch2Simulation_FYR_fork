"""Every value rule of the settings model and every rule of C1.1's fills (C0).

One case per rule, each asserting the rule's own message: a phrase of the
Problem's ``message``, never of its ``where``, so a column name in a sibling
check's cell path cannot satisfy it. Where several rules share a message
("required cell is blank", "required on this row (...)"), the case also names
the settings path the problem is about. The workbook cases edit the shipped
template with the run sheet filled for cs4, which C0 accepts as is.

Pinned here, with the review findings each case closes in brackets:

* the model's value rules (model.py ``check_values``) [44]: one fuel row per
  region; fx_to_USD = 1 on a USD carbon price; cooling-water return above
  supply; x_min below x_max on an Ulrich-Vasudevan row; the grid factor in
  kg CO2e/kWh and location-based; the fuel factor in kg CO2e/GJ, on a
  heating-value basis and with its ncv_over_gcv, and an efficiency with its
  NCV / HHV [34]; C1-C3 all or none and B1 / B2 both or neither; a required
  wide cell; the HYSYS utility tag; basis, source and source_year on a priced
  row; the material id; a text key without a unit; the Ulrich-Vasudevan
  constants (every one on a UV row, none on the market row); the
  refrigeration supply temperature; the columns of the Fired Heat and
  cooling-water rows; an unknown utility or emission stream; a blank U by
  service; a run_name ending in '.'; two emission rows for one stream; the
  fuel priced per GJ with its combustion factor [3]; the row's max, and a max
  blanked to widen it [33];
* the model's structure: extra='forbid' at every level [32], strict types and
  finite numbers [23], and the kind of each long-form value;
* records rather than refusals: a market utility price and a workbook price
  dated outside the cost year join basis_flags [39]; a long-form row carries
  its source_year [40];
* C1.1's fills (loader.py ``check_fills`` / ``apply_fills``): a non-finite
  value is a FillError, never a ValueError [5, 23]; the row's min and the
  fill's source and source_year [30]; a target filled twice [45]; the other
  check_fills messages (test_settings_c0.py pins the provenance one); a fuel
  fill priced per tonne [3]; a prices row kept with a blank value is accepted
  and completed by a fill without a role [38].
"""

from __future__ import annotations

import copy
import math

import pytest

from sketch2sim.optim.settings import (
    Fill,
    FillError,
    Problem,
    SettingsError,
    apply_fills,
    load_settings,
)
from sketch2sim.optim.settings.model import validate_resolved

from .conftest import FIXED_NOW, WorkbookEditor

MIXER = "Agitators, blenders, & mixers: Impeller mixer"  # a correlation row
EU_ETS = "EU ETS allowance, 2025 average"  # a reference carbon price (EUR)
# The Ulrich-Vasudevan columns of a utility row (MANIFEST_SCHEMAS.md section 10).
UV_COLUMNS = (
    "a0",
    "a1",
    "ax",
    "at",
    "b0",
    "b1",
    "by",
    "bt",
    "x_quantity",
    "x_min",
    "x_max",
)
SOURCE = "illustrative row for the test"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def load(path):
    return load_settings(path, now=FIXED_NOW)


def refused(path) -> list[Problem]:
    with pytest.raises(SettingsError) as info:
        load(path)
    return info.value.problems


def has_problem(problems: list[Problem], message: str, path: str | None = None):
    """One problem carries the message (about the settings path, when given)."""
    return any(
        message in p.message
        and (path is None or p.where == path or p.where.endswith(f" [{path}]"))
        for p in problems
    )


def cells(table: str, match: dict, **values):
    """An edit setting cells of the row of a wide Table that matches."""

    def edit(wb: WorkbookEditor) -> None:
        for column, value in values.items():
            wb.set_wide(table, match, column, value)

    return edit


def utility(name: str, **values):
    return cells("tbl_utilities", {"utility": name}, **values)


def price(material: str, **values):
    return cells("tbl_prices", {"material": material}, **values)


def emission(stream: str, **values):
    return cells("tbl_emissions", {"stream": stream}, **values)


def mixer(**values):
    return cells("tbl_correlations", {"equipment_class": MIXER}, **values)


def key(sheet: str, name: str, value, column: str = "value"):
    return lambda wb: wb.set(sheet, name, value, column=column)


def new_row(table: str, **values):
    return lambda wb: wb.add_row(table, {"source": SOURCE, **values})


# ---------------------------------------------------------------------------
# The model's value rules, one workbook edit each
# ---------------------------------------------------------------------------

MODEL_RULES = {
    # prices and emissions
    "two fuel rows in the run's region": (
        new_row(
            "tbl_prices",
            material="fuel_oil",
            role="fuel",
            value=10.0,
            unit="USD/GJ",
            heating_value="HHV",
            basis="annual average",
            source_year=2024,
            region="US",
        ),
        "more than one fuel row for region 'US'",
        "prices",
    ),
    "a fuel priced per tonne": (
        price("natural_gas", value=180.0, unit="USD/t"),
        "the fuel 'natural_gas' is priced per GJ",
        "prices.natural_gas.unit",
    ),
    "a fuel without its combustion factor": (
        lambda wb: wb.clear_row("tbl_emissions", {"stream": "natural_gas_combustion"}),
        "the fuel 'natural_gas' needs 'natural_gas_combustion' in the emissions sheet",
        "prices.natural_gas",
    ),
    "a material id with a hyphen": (
        new_row(
            "tbl_prices",
            material="crude-toluene",
            role="raw_material",
            value=950.0,
            unit="USD/t",
            basis="spot",
            source_year=2024,
            region="US",
        ),
        "material id 'crude-toluene': lower-case letters, digits and '_' only",
        "prices.crude-toluene",
    ),
    "a priced row without its basis": (
        price("natural_gas", basis=None),
        "required on a row with a price",
        "prices.natural_gas.basis",
    ),
    "a priced row without its source": (
        price("natural_gas", source=None),
        "required on a row with a price",
        "prices.natural_gas.source",
    ),
    "a priced row without its source_year": (
        price("natural_gas", source_year=None),
        "required on a row with a price",
        "prices.natural_gas.source_year",
    ),
    "a grid factor per GJ": (
        emission("grid_electricity", unit="kg CO2e/GJ"),
        "the grid factor is in kg CO2e/kWh",
        "emissions.grid_electricity.unit",
    ),
    "a grid factor on a heating-value basis": (
        emission("grid_electricity", basis="NCV"),
        "the grid factor is location-based",
        "emissions.grid_electricity.basis",
    ),
    "a fuel factor per kWh": (
        emission("natural_gas_combustion", unit="kg CO2e/kWh"),
        "a fuel factor is in kg CO2e/GJ",
        "emissions.natural_gas_combustion.unit",
    ),
    "a fuel factor that is location-based": (
        emission("natural_gas_combustion", basis="location-based"),
        "a fuel factor declares its heating value (NCV or HHV)",
        "emissions.natural_gas_combustion.basis",
    ),
    "a fuel factor without ncv_over_gcv, of a fuel not priced": (
        new_row(
            "tbl_emissions",
            stream="fuel_oil_combustion",
            region="global",
            value=74.1,
            unit="kg CO2e/GJ",
            basis="NCV",
            year=2006,
            gwp_basis="AR5 GWP100",
        ),
        "required on a fuel factor",
        "emissions.fuel_oil_combustion.ncv_over_gcv",
    ),
    "two emission rows for one stream": (
        new_row(
            "tbl_emissions",
            stream="natural_gas_combustion",
            region="US",
            value=56.15,
            unit="kg CO2e/GJ",
            basis="NCV",
            ncv_over_gcv=0.9025,
            year=2006,
            gwp_basis="AR5 GWP100",
        ),
        "two rows of 'natural_gas_combustion' apply to this run; keep one",
        None,
    ),
    "an emission stream of no known kind": (
        new_row(
            "tbl_emissions",
            stream="flare",
            region="US",
            value=1.0,
            unit="kg CO2e/kWh",
            basis="location-based",
            year=2023,
            gwp_basis="AR5 GWP100",
        ),
        "stream 'flare': use <fuel>_combustion, grid_electricity or process_vent",
        "emissions.flare",
    ),
    # utilities
    "cooling water returning at its supply temperature": (
        utility("Cooling Water", supply_T_C=30.0, return_T_C=30.0),
        "return temperature must exceed supply",
        "utilities.Cooling Water.return_T_C",
    ),
    "cooling water without a return temperature": (
        utility("Cooling Water", return_T_C=None),
        "required on this row (cooling-water levels)",
        "utilities.Cooling Water.return_T_C",
    ),
    "an Ulrich-Vasudevan range with x_min at x_max": (
        utility("LP Steam", x_min=40.0, x_max=40.0),
        "x_max must exceed x_min",
        "utilities.LP Steam.x_max",
    ),
    "cooling water with an efficiency but no heating value": (
        utility("Cooling Water", efficiency=0.9, heating_value=None),
        "declare NCV or HHV for the efficiency",
        "utilities.Cooling Water.heating_value",
    ),
    "a utility without its HYSYS tag": (
        utility("LP Steam", hysys_utility_tag=None),
        "required on this row (the HYSYS utility E2 joins on)",
        "utilities.LP Steam.hysys_utility_tag",
    ),
    "refrigeration without its supply temperature": (
        utility("Refrigeration", supply_T_C=None),
        "required on this row (T of the Ulrich-Vasudevan formula)",
        "utilities.Refrigeration.supply_T_C",
    ),
    "fired heat without its heating value": (
        utility("Fired Heat", heating_value=None),
        "required on this row (duty / furnace efficiency at the fuel price)",
        "utilities.Fired Heat.heating_value",
    ),
    "fired heat with a price of its own": (
        utility("Fired Heat", price=0.01),
        "must be blank on this row (priced at the fuel price)",
        "utilities.Fired Heat.price",
    ),
    "a utility row of no known utility": (
        new_row(
            "tbl_utilities",
            utility="Hot Oil",
            hysys_utility_tag="Hot Oil",
            source_year=2026,
        ),
        "unknown utility 'Hot Oil'",
        "utilities.Hot Oil",
    ),
    # wide Tables of the economics, sizing and correlations sheets
    "a USD carbon price with an exchange rate": (
        cells(
            "tbl_reference_carbon_prices",
            {"label": EU_ETS},
            unit="USD/t CO2e",
            fx_to_USD=1.13,
        ),
        "a USD row takes fx_to_USD = 1",
        f"economics.reference_carbon_prices.{EU_ETS}.fx_to_USD",
    ),
    "a blank U by service": (
        cells("tbl_u_by_service", {"service": "gas-gas"}, U_W_m2K=None),
        "required cell is blank",
        "sizing.u_by_service_W_m2K.gas-gas",
    ),
    "a U by service without its source year": (
        cells("tbl_u_by_service", {"service": "gas-gas"}, source_year=None),
        "required cell is blank",
        "sizing.u_by_service_W_m2K.gas-gas.source_year",
    ),
    "a correlation without K1": (
        mixer(K1=None),
        "required cell is blank",
        f"correlations.{MIXER}.K1",
    ),
    "C1 without C2 and C3": (
        mixer(C1=0.1, C2=None, C3=None),
        "give all three of C1, C2, C3 or none",
        f"correlations.{MIXER}.C1",
    ),
    "B1 without B2": (
        mixer(B1=1.89, B2=None),
        "give both B1 and B2 or neither",
        f"correlations.{MIXER}.B1",
    ),
    # long-form keys
    "a unit on a text key": (
        key("run", "region", "-", column="unit"),
        "a text key takes no unit; leave the unit cell blank",
        "run.region.unit",
    ),
    "a run_name ending in '.'": (
        key("run", "run_name", "cs4_v12."),
        "run_name 'cs4_v12.' is not a valid Windows folder name",
        "run.run_name",
    ),
    "a value above the row's max": (
        key("sizing", "tray_spacing_m", 2.0),  # row max 1.5; the hard limit is > 0
        "2.0 is above the row's max 1.5",
        "sizing.tray_spacing_m",
    ),
}


@pytest.mark.parametrize("name", sorted(MODEL_RULES))
def test_a_workbook_breaking_a_value_rule_is_refused_with_that_rules_message(
    cs4_workbook, name
):
    edit, message, path = MODEL_RULES[name]
    with WorkbookEditor(cs4_workbook) as wb:
        edit(wb)
    problems = refused(cs4_workbook)
    assert has_problem(problems, message, path), problems


def test_an_ulrich_vasudevan_row_needs_every_constant_its_range_and_unit(
    cs4_workbook,
):
    columns = (*UV_COLUMNS, "unit")
    with WorkbookEditor(cs4_workbook) as wb:
        utility("LP Steam", **dict.fromkeys(columns))(wb)
    problems = refused(cs4_workbook)
    for column in columns:
        assert has_problem(
            problems,
            "required on this row (Ulrich-Vasudevan price)",
            f"utilities.LP Steam.{column}",
        ), column


def test_the_market_row_takes_no_ulrich_vasudevan_constant(cs4_workbook):
    given = dict.fromkeys(UV_COLUMNS, 1.0) | {"x_quantity": "the plant's power, kW"}
    with WorkbookEditor(cs4_workbook) as wb:
        utility("Electricity", **given)(wb)
    problems = refused(cs4_workbook)
    for column in UV_COLUMNS:
        assert has_problem(
            problems,
            "must be blank on this row (market price)",
            f"utilities.Electricity.{column}",
        ), column


def test_a_value_above_the_shipped_max_is_accepted_once_the_max_is_blanked(
    cs4_workbook,
):
    with WorkbookEditor(cs4_workbook) as wb:
        budget = 2 * int(wb.long_cell("optimizer", "solve_budget", "max").value)
        wb.set("optimizer", "solve_budget", budget)
    assert has_problem(
        refused(cs4_workbook),
        f"{budget} is above the row's max",
        "optimizer.solve_budget",
    )
    with WorkbookEditor(cs4_workbook) as wb:
        wb.set("optimizer", "solve_budget", None, column="max")
    assert load(cs4_workbook).data["optimizer"]["solve_budget"]["value"] == budget


# ---------------------------------------------------------------------------
# The model's structure: what the catalogue does not declare never validates
# ---------------------------------------------------------------------------

RESOLVED_CASES = {
    "a top-level key the catalogue does not declare": (
        lambda d: d.update(surprise=1),
        "Extra inputs are not permitted",
        "surprise",
    ),
    "a nested key the catalogue does not declare": (
        lambda d: d["optimizer"].update(tr_collapses=dict(d["optimizer"]["seed"])),
        "Extra inputs are not permitted",
        "optimizer.tr_collapses",
    ),
    "a number given as text": (
        lambda d: d["correlations"][0].update(K1="3.8511"),
        "Input should be a valid number",
        "correlations.0.K1",
    ),
    "a number that is not finite": (
        lambda d: d["correlations"][0].update(K1=math.inf),
        "Input should be a finite number",
        "correlations.0.K1",
    ),
    "an integer key holding a fraction": (
        lambda d: d["optimizer"]["seed"].update(value=1.5),
        "integer expected, found 1.5",
        "optimizer.seed",
    ),
    "a number key holding an int": (
        lambda d: d["run"]["operating_hours"].update(value=8000),
        "number expected, found 8000",
        "run.operating_hours",
    ),
    "a text key holding a number": (
        lambda d: d["run"]["product_name"].update(value=5),
        "text expected, found 5",
        "run.product_name",
    ),
    "a price row of another region": (
        lambda d: d["prices"]["natural_gas"].update(region="UK"),
        "region 'UK' differs from run.region 'US'",
        "prices.natural_gas.region",
    ),
}


@pytest.mark.parametrize("name", sorted(RESOLVED_CASES))
def test_the_model_refuses_a_resolved_dict_that_breaks_it(cs4_workbook, name):
    edit, message, path = RESOLVED_CASES[name]
    loaded = load(cs4_workbook)
    data = copy.deepcopy(loaded.data)
    edit(data)
    with pytest.raises(SettingsError) as info:
        validate_resolved(data, ranges=loaded.ranges, origins=loaded.origins)
    assert has_problem(info.value.problems, message, path), info.value.problems


# ---------------------------------------------------------------------------
# Recorded, not refused: basis_flags; required: the source_year
# ---------------------------------------------------------------------------


def test_prices_dated_outside_the_cost_year_are_flagged_not_refused(cs4_workbook):
    # Shipped: Electricity and natural_gas are dated in the cost year 2024; the
    # Ulrich-Vasudevan rows, dated 2006, carry no market price and are not flagged.
    assert load(cs4_workbook).data["basis_flags"] == []
    with WorkbookEditor(cs4_workbook) as wb:
        utility("Electricity", source_year=2023)(wb)
        price("natural_gas", source_year=2025)(wb)
    assert load(cs4_workbook).data["basis_flags"] == [
        "prices.natural_gas",
        "utilities.Electricity",
    ]


def test_a_long_form_row_without_its_source_year_is_refused(cs4_workbook):
    with WorkbookEditor(cs4_workbook) as wb:
        wb.set("economics", "cepci_target", None, column="source_year")
    assert [p.message for p in refused(cs4_workbook)] == [
        "economics.cepci_target: every row carries a source_year"
    ]


# ---------------------------------------------------------------------------
# C1.1's fills
# ---------------------------------------------------------------------------


def blank(path, *row_ids: str):
    """Blank required long-form rows (C1.1's to fill) and load the workbook."""
    with WorkbookEditor(path) as wb:
        for row_id in row_ids:
            sheet, name = row_id.split(".")
            wb.set(sheet, name, None)
    return load(path)


def fill(target: str = "run.purity_min", **change) -> Fill:
    base = {
        "target": target,
        "value": 0.999,
        "unit": "mol fraction",
        "provenance": "lit:<standard grade, filled by C1.1>",
        "source": "illustrative fill for the test",
        "source_year": 2024,
    }
    return Fill(**{**base, **change})


def fill_refused(loaded, fills) -> list[Problem]:
    with pytest.raises(FillError) as info:
        apply_fills(loaded, fills)
    return info.value.problems


NON_FINITE_TARGETS = {
    "a number row": ("run.purity_min", {}),
    "an integer row": ("economics.n_life", {"unit": "y"}),
    "a price": (
        "prices.toluene",
        {"unit": "USD/t", "role": "raw_material", "basis": "spot"},
    ),
}


@pytest.mark.parametrize(
    "value", [math.nan, math.inf, -math.inf], ids=["nan", "inf", "-inf"]
)
@pytest.mark.parametrize("kind", sorted(NON_FINITE_TARGETS))
def test_a_non_finite_fill_is_a_fill_error_never_a_value_error(
    cs4_workbook, kind, value
):
    target, change = NON_FINITE_TARGETS[kind]
    rows = () if target.startswith("prices.") else (target,)  # blank C1.1's row
    loaded = blank(cs4_workbook, *rows)
    problems = fill_refused(loaded, [fill(target, value=value, **change)])
    assert has_problem(problems, "finite number", f"fill {target}"), problems


def test_a_fill_below_the_rows_min_is_refused(cs4_workbook):
    with WorkbookEditor(cs4_workbook) as wb:
        wb.set("run", "purity_min", 0.99, column="min")
    loaded = blank(cs4_workbook, "run.purity_min")
    problems = fill_refused(loaded, [fill(value=0.95)])
    assert has_problem(problems, "0.95 is below the row's min 0.99", "run.purity_min")
    filled = apply_fills(loaded, [fill(value=0.995)])
    assert filled.data["run"]["purity_min"]["value"] == 0.995


@pytest.mark.parametrize(
    ("change", "message"),
    [
        pytest.param({"source": ""}, "source", id="empty source"),
        pytest.param({"source": "   "}, "source", id="source of spaces"),
        pytest.param({"source": None}, "source", id="no source"),
        pytest.param({"source_year": None}, "source_year", id="no source_year"),
        pytest.param({"source_year": "2024"}, "source_year", id="source_year text"),
    ],
)
def test_a_fill_carries_its_source_and_source_year(cs4_workbook, change, message):
    loaded = blank(cs4_workbook, "run.purity_min")
    # Compared whole: the source message is a prefix of the source_year message.
    assert [p.message for p in fill_refused(loaded, [fill(**change)])] == [
        f"a C1.1 fill carries its {message}"
    ]


def test_a_target_filled_twice_in_one_call_is_refused(cs4_workbook):
    loaded = blank(cs4_workbook, "run.purity_min")
    problems = fill_refused(loaded, [fill(), fill(value=0.995)])
    assert has_problem(problems, "filled twice", "fill run.purity_min")


def test_a_target_filled_again_in_a_later_call_is_refused(cs4_workbook):
    filled = apply_fills(blank(cs4_workbook, "run.purity_min"), [fill()])
    problems = fill_refused(filled, [fill(value=0.995)])
    assert has_problem(problems, "filled twice", "fill run.purity_min")


FILL_RULES = {
    "a fraction on an integer row": (
        ("economics.n_life",),
        fill("economics.n_life", value=10.5, unit="y"),
        "a whole number is expected, found 10.5",
    ),
    "a number on a text row": (
        ("run.product_name",),
        fill("run.product_name", value=5, unit=None),
        "text is expected, found 5",
    ),
    "a row the workbook does not have": (
        (),
        fill("run.purity"),
        "not a workbook row; C1.1 fills blank required rows and prices",
    ),
    "an optional row": (
        (),
        fill("economics.tax_rate", value=0.25, unit="-"),
        "not a blank required row; C1.1 fills only those",
    ),
    "a price per kilogram": (
        (),
        fill("prices.toluene", value=0.95, unit="USD/kg", role="raw_material"),
        "unit 'USD/kg': use USD/t or USD/GJ",
    ),
    "a price with a role of no kind": (
        (),
        fill("prices.toluene", value=950, unit="USD/t", role="feed"),
        "role 'feed' is not raw_material, by_product or fuel",
    ),
    "a price of a material id in capitals": (
        (),
        fill("prices.Toluene", value=950, unit="USD/t", role="raw_material"),
        "material id 'Toluene': lower-case letters, digits and '_'",
    ),
}


@pytest.mark.parametrize("name", sorted(FILL_RULES))
def test_a_fill_breaking_a_fill_rule_is_refused_with_that_rules_message(
    cs4_workbook, name
):
    rows, bad_fill, message = FILL_RULES[name]
    loaded = blank(cs4_workbook, *rows)
    problems = fill_refused(loaded, [bad_fill])
    assert has_problem(problems, message, f"fill {bad_fill.target}"), problems


def test_a_fuel_fill_priced_per_tonne_stops_at_c11(cs4_workbook):
    with WorkbookEditor(cs4_workbook) as wb:
        price("natural_gas", value=None)(wb)  # a blank price: C1.1's to fill
    loaded = load(cs4_workbook)
    gas = fill("prices.natural_gas", value=180.0, unit="USD/t")  # role: the row's
    assert has_problem(
        fill_refused(loaded, [gas]),
        "the fuel 'natural_gas' is priced per GJ",
        "prices.natural_gas.unit",
    )


def test_a_price_row_kept_with_a_blank_value_is_accepted_and_completed_by_a_fill(
    cs4_workbook,
):
    with WorkbookEditor(cs4_workbook) as wb:
        wb.add_row(
            "tbl_prices",
            {
                "material": "toluene",
                "role": "raw_material",
                "unit": "USD/t",
                "basis": "spot",
                "region": "US",
            },
        )
    loaded = load(cs4_workbook)
    assert loaded.data["prices"]["toluene"]["value"] is None
    toluene = fill("prices.toluene", value=950, unit="USD/t")  # no role, no basis
    filled = apply_fills(loaded, [toluene])
    row = filled.data["prices"]["toluene"]
    assert (row["value"], row["role"], row["basis"]) == (950.0, "raw_material", "spot")
    assert filled.data["blank_rows_filled_by_C11"] == ["prices.toluene"]
