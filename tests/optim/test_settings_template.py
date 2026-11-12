"""The shipped template against MANIFEST_SCHEMAS.md section 10, written out here.

The sheets, the Table columns and the bracketed defaults are literal data taken
from the schemas (and the decisions of 2026-11-12), not read from the catalogue
that the template builder also uses, so the template and the catalogue cannot
drift together away from the contract.
"""

from __future__ import annotations

import openpyxl
import pytest
from openpyxl.utils import range_boundaries

from sketch2sim.optim.settings import TEMPLATE_PATH, SettingsError, load_settings
from sketch2sim.optim.settings.catalogue import (
    README_REFUSALS,
    README_RULES,
    readme_rows,
)

from .conftest import fill_run

SECTION_10_SHEETS = [
    "readme",
    "run",
    "economics",
    "utilities",
    "prices",
    "emissions",
    "sizing",
    "correlations",
    "optimizer",
]
LONG = ["key", "value", "unit", "category", "required", "min", "max", "source",
        "source_year", "note"]  # fmt: skip
SECTION_10_COLUMNS = {
    "tbl_run": LONG,
    "tbl_economics": LONG,
    "tbl_sizing": LONG,
    "tbl_optimizer": LONG,
    "tbl_annualization_sensitivity": ["label", "interest_rate", "n_life", "source",
                                      "source_year"],
    "tbl_reference_carbon_prices": ["label", "value", "unit", "fx_to_USD", "fx_date",
                                    "year", "basis", "source"],
    "tbl_prices": ["material", "role", "value", "unit", "heating_value", "basis",
                   "source_year", "region", "source"],
    "tbl_emissions": ["stream", "region", "value", "unit", "basis", "ncv_over_gcv",
                      "year", "revision", "gwp_basis", "source"],
    "tbl_u_by_service": ["service", "U_W_m2K", "source", "source_year"],
    "tbl_correlations": ["equipment_class", "size_basis", "size_unit", "s_min", "s_max",
                         "K1", "K2", "K3", "C1", "C2", "C3", "B1", "B2", "F_M",
                         "cost_year", "cepci", "source", "note"],
    # the schemas name the utilities columns loosely ("supply and return
    # temperature or pressure", "efficiency with its heating_value basis")
    "tbl_utilities": ["utility", "hysys_utility_tag", "price_method", "supply_T_C",
                      "return_T_C", "pressure_barg", "a0", "a1", "ax", "at", "b0", "b1",
                      "by", "bt", "x_quantity", "x_min", "x_max", "price", "unit",
                      "efficiency", "heating_value", "source", "source_year"],
}  # fmt: skip
SECTION_10_DEFAULTS = {
    "run": {"operating_hours": 8000, "weight_capex": 1, "weight_opex": 1,
            "weight_co2e": 1},
    "economics": {"cost_year": 2024, "cepci_target": 800.2,
                  "contingency_fee_factor": 1.18, "grassroots_factor": 0.50,
                  "interest_rate": 0.10, "n_life": 10, "n_dep": 10, "salvage_MUSD": 0,
                  "n_payback": 3},
    "sizing": {"tray_spacing_m": 0.6, "column_top_allowance_m": 1.27,
               "column_bottom_allowance_m": 3, "flooding_fraction": 0.80,
               "vessel_L_over_D": 3, "holdup_min_reflux": 5, "holdup_min_feed": 10,
               "design_pressure_margin_fraction": 0.10,
               "design_pressure_margin_kPa": 170, "dT_min_C": 10,
               "refrigeration_cop_fraction": 0.6,
               "primary_energy_factor_electricity": 1.9},
    "optimizer": {"solve_budget": 400, "morris_r": 10, "sobol_factor": 2,
                  "backbone_evals_per_run": 30, "augmentation_delta": 0.001,
                  "cap_fraction_capex": 0.5, "cobyqa_radius_init": 0.1,
                  "cobyqa_radius_final": 0.001, "hv_plateau_pct": 1.0, "hv_window": 30,
                  "eval_timeout_s": 60, "seed": 0},
}  # fmt: skip
# the run inputs with no default (run_name is required; a blank one is refused)
RUN_BLANK = ["run_name", "production_target", "product_name", "purity_min", "notes",
             "answers_file"]  # fmt: skip
UTILITIES = {  # name -> price method (fixed per row)
    "LP Steam": "ulrich_vasudevan",
    "MP Steam": "ulrich_vasudevan",
    "HP Steam": "ulrich_vasudevan",
    "Cooling Water": "ulrich_vasudevan",
    "Refrigeration": "ulrich_vasudevan",
    "Electricity": "market",
    "Fired Heat": None,
}


@pytest.fixture(scope="module")
def template():
    wb = openpyxl.load_workbook(TEMPLATE_PATH)
    yield wb
    wb.close()


def table_rows(wb, name):
    for ws in wb.worksheets:
        if name in ws.tables:
            min_col, min_row, max_col, max_row = range_boundaries(ws.tables[name].ref)
            header = [ws.cell(min_row, c).value for c in range(min_col, max_col + 1)]
            return [
                dict(
                    zip(
                        header,
                        (ws.cell(r, c).value for c in range(min_col, max_col + 1)),
                    )
                )
                for r in range(min_row + 1, max_row + 1)
            ]
    raise KeyError(name)


def long_values(wb, sheet):
    return {r["key"]: r for r in table_rows(wb, f"tbl_{sheet}")}


def test_template_is_package_data():
    assert TEMPLATE_PATH.name == "optim_settings.xlsx"
    assert TEMPLATE_PATH.parent.name == "settings"
    assert TEMPLATE_PATH.is_file()


def test_every_sheet_and_table_of_section_10(template):
    assert template.sheetnames == SECTION_10_SHEETS
    found = {name for ws in template.worksheets for name in ws.tables}
    assert found == set(SECTION_10_COLUMNS)
    for name, columns in SECTION_10_COLUMNS.items():
        rows = table_rows(template, name)
        assert rows, name
        assert list(rows[0]) == columns, name


def test_the_bracketed_defaults_of_section_10(template):
    for sheet, defaults in SECTION_10_DEFAULTS.items():
        rows = long_values(template, sheet)
        for key, expected in defaults.items():
            assert rows[key]["value"] == pytest.approx(expected), f"{sheet}.{key}"
    run = long_values(template, "run")
    for key in RUN_BLANK:
        assert run[key]["value"] is None, key
    assert run["run_name"]["required"] is True
    assert long_values(template, "economics")["tax_rate"]["value"] is None
    optimizer = long_values(template, "optimizer")
    assert optimizer["eval_timeout_s"]["unit"] == "s"  # B7; the 60 s placeholder
    assert "tr_collapses" not in optimizer  # deleted by A14b


def test_the_tables_of_section_10(template):
    sensitivity = table_rows(template, "tbl_annualization_sensitivity")
    assert sorted((r["interest_rate"], r["n_life"]) for r in sensitivity) == [
        (0.03, 20),
        (0.15, 10),
    ]
    carbon = table_rows(template, "tbl_reference_carbon_prices")
    assert sorted((r["unit"], r["value"]) for r in carbon) == [
        ("EUR/t CO2e", 74),
        ("GBP/t CO2e", 49.41),
        ("GBP/t CO2e", 312.19),
    ]
    assert all(r["fx_to_USD"] and r["fx_date"] for r in carbon)
    assert len(table_rows(template, "tbl_u_by_service")) == 4
    correlations = table_rows(template, "tbl_correlations")
    assert len(correlations) == 94  # every Turton Table A.1 row of the seed
    assert all(r["cost_year"] == 2001 and r["cepci"] == 397 for r in correlations)
    emissions = table_rows(template, "tbl_emissions")
    assert all(r["gwp_basis"] == "AR5 GWP100" for r in emissions)
    assert {r["stream"] for r in emissions} >= {
        "natural_gas_combustion",
        "grid_electricity",
    }
    gas = next(r for r in table_rows(template, "tbl_prices") if r["role"] == "fuel")
    assert (gas["material"], gas["unit"], gas["heating_value"]) == (
        "natural_gas",
        "USD/GJ",
        "HHV",
    )


def test_the_utilities_rows_and_the_decided_ulrich_vasudevan_row(template):
    rows = {r["utility"]: r for r in table_rows(template, "tbl_utilities")}
    assert {name: r["price_method"] for name, r in rows.items()} == UTILITIES
    # process-module row of Ulrich & Vasudevan's Table 1 (decided 2026-11-12)
    assert rows["LP Steam"]["a1"] == pytest.approx(2.7e-5)
    assert (rows["Cooling Water"]["a0"], rows["Cooling Water"]["a1"]) == pytest.approx(
        (1.0e-4, 3.0e-5)
    )
    assert rows["Refrigeration"]["a1"] == pytest.approx(0.6)
    assert rows["Fired Heat"]["hysys_utility_tag"] == "Fired Heat (1000)"
    assert rows["Electricity"]["unit"] == "USD/kWh"


def test_no_sheet_is_protected(template):
    assert not any(ws.protection.sheet for ws in template.worksheets)


def test_no_formula_and_no_percent_format(template):
    for ws in template.worksheets:
        for row in ws.iter_rows():
            for cell in row:
                assert cell.data_type != "f", f"{ws.title}!{cell.coordinate}"
                if cell.value is not None:
                    assert "%" not in cell.number_format, (
                        f"{ws.title}!{cell.coordinate}"
                    )


def test_every_default_carries_a_source_and_a_year(template):
    user_inputs = {"run_name", "production_target", "product_name", "purity_min",
                   "notes", "answers_file"}  # fmt: skip
    for name in SECTION_10_COLUMNS:
        for row in table_rows(template, name):
            if "key" in row and (row["value"] is None or row["key"] in user_inputs):
                continue
            assert row.get("source"), (name, row)
            year = row.get("source_year", row.get("year", row.get("cost_year")))
            assert isinstance(year, int), (name, row)


def test_the_readme_sheet_is_rendered_from_the_schema(template):
    ws = template["readme"]
    rows = {
        tuple(
            cell.value or None for cell in row[:8]
        )  # an empty string reads back blank
        for row in ws.iter_rows()
        if row[0].value is not None
    }
    for row in readme_rows():
        expected = tuple(
            value or None
            for value in (
                row.sheet,
                row.table,
                row.key,
                row.kind,
                row.units,
                row.required,
                row.limits,
                row.meaning,
            )
        )
        assert expected in rows, expected
    texts = {c.value for row in ws.iter_rows() for c in row if isinstance(c.value, str)}
    for line in README_RULES + README_REFUSALS:
        assert line in texts, line


def test_the_template_is_refused_until_the_run_is_named(template_copy):
    with pytest.raises(SettingsError, match="run_name is blank"):
        load_settings(template_copy)


def test_the_template_with_a_named_run_routes_its_blank_run_inputs(template_copy):
    fill_run(template_copy, production_target=None, product_name=None, purity_min=None)
    loaded = load_settings(template_copy)
    assert loaded.blank_required == [
        "run.production_target",
        "run.product_name",
        "run.purity_min",
    ]


def test_the_filled_template_is_accepted(cs4_workbook):
    data = load_settings(cs4_workbook).data
    assert data["blank_required"] == []
    assert data["run"]["region"]["value"] == "US"
    assert list(data["utilities"]) == list(UTILITIES)
    assert data["prices"]["natural_gas"]["role"] == "fuel"
    assert set(data["emissions"]) == {"natural_gas_combustion", "grid_electricity"}
    assert len(data["correlations"]) == 94
