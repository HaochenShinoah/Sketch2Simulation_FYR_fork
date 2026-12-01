"""The thirteen approved OpEx inputs through C0, including fills and project copies."""

from __future__ import annotations

import json
from copy import deepcopy

import openpyxl
import pytest

from sketch2sim.optim.settings import (
    Fill,
    FillError,
    SettingsError,
    apply_fills,
    load_settings,
    run_c0,
    settings_identity_sha256,
)
from sketch2sim.optim.settings.model import validate_resolved

from .conftest import FIXED_NOW, WorkbookEditor

STEAM = {"HP Steam": 1699.3, "MP Steam": 1999.4, "LP Steam": 2085.5}
COMPONENTS = {
    "Hydrogen": (285.830, 1984, "liquid water"),
    "Methane": (890.7, 1972, "Pittam and Pilcher"),
    "Benzene": (3300.9, 2026, "3267"),
    "Toluene": (3957, 2026, "3920"),
}
DRIVES = {
    "electric_drive_efficiency_compressor": (0.90, "49.1 kW"),
    "electric_drive_efficiency_pump": (0.86, "14.2 kW"),
}


def test_excel_dropdowns_cover_only_their_emissions_table(template_copy):
    book = openpyxl.load_workbook(template_copy)
    try:
        ws = book["emissions"]
        validations = ws.data_validations.dataValidation

        def lists_at(cell):
            return [rule.formula1 for rule in validations if cell in rule]

        for row in range(9, 13):
            assert lists_at(f"D{row}") == ['"NCV,HHV"']
            assert lists_at(f"E{row}") == []
            assert lists_at(f"C{row}") == ['"kJ/mol"']
        for row in range(3, 7):
            assert lists_at(f"D{row}") == ['"kg CO2e/GJ,kg CO2e/kWh"']
            assert lists_at(f"E{row}") == ['"NCV,HHV,location-based"']
        for row in (7, 8):
            assert lists_at(f"D{row}") == lists_at(f"E{row}") == []
    finally:
        book.close()


def test_approved_utility_properties_and_their_sources(cs4_workbook):
    utilities = load_settings(cs4_workbook).data["utilities"]
    for name, row in utilities.items():
        assert row["latent_heat_kJ_kg"] == STEAM.get(name)
        assert row["heat_capacity_kJ_kgK"] == (
            4.18 if name == "Cooling Water" else None
        )
        assert row["density_kg_m3"] == (1000 if name == "Cooling Water" else None)
        if name in STEAM or name == "Cooling Water":
            assert row["source_year"] == 2006
            assert "Ulrich" in row["source"]
    assert "6.01325 bar" in utilities["LP Steam"]["source"]
    assert "11.01325 bar" in utilities["MP Steam"]["source"]
    assert "Example 8.9(a)" in utilities["HP Steam"]["source"]
    for example in ("Example 8.9(b)", "Example 20.5"):
        assert example in utilities["Cooling Water"]["source"]


def test_component_heating_values_round_trip_through_freeze(
    cs4_workbook, image, runs_root
):
    frozen = run_c0(image, cs4_workbook, runs_root=runs_root, now=FIXED_NOW)
    data = frozen.data
    assert data["loader_version"] == "0.3"
    assert (
        json.loads(frozen.path.read_text(encoding="utf-8"))["heating_values"]
        == data["heating_values"]
    )
    assert list(data["heating_values"]) == sorted(COMPONENTS)
    for component, (value, year, source_text) in COMPONENTS.items():
        row = data["heating_values"][component]
        assert set(row) == {
            "value",
            "unit",
            "basis",
            "source",
            "source_year",
            "provenance",
        }
        assert (row["value"], row["unit"], row["basis"], row["source_year"]) == (
            value,
            "kJ/mol",
            "HHV",
            year,
        )
        assert row["provenance"] == f"workbook:heating_values.{component}"
        assert source_text in row["source"]
        if component in {"Benzene", "Toluene"}:
            assert "K's calculation of 2026-11-28" in row["source"]
            assert "NIST average date is unknown" in row["source"]


def test_approved_prices_and_drive_efficiencies(cs4_workbook):
    loaded = load_settings(cs4_workbook)
    data = loaded.data
    assert data["basis_flags"] == ["prices.hydrogen", "prices.toluene"]
    for material, value in {"toluene": 1033, "hydrogen": 973.5}.items():
        row = data["prices"][material]
        assert (
            row["value"],
            row["unit"],
            row["role"],
            row["region"],
            row["source_year"],
        ) == (value, "USD/t", "raw_material", "US", 2008)
        assert row["heating_value"] is None
        assert row["basis"] == "spot"
    assert "not yet verified" in data["prices"]["toluene"]["source"]
    assert "whole hydrogen feed" in data["prices"]["hydrogen"]["source"]
    assert "inferred" in data["prices"]["hydrogen"]["source"]
    for key, (value, operating_point) in DRIVES.items():
        row = data["sizing"][key]
        assert (row["value"], row["unit"], row["source_year"]) == (value, "-", 2012)
        assert operating_point in row["source"]
        assert loaded.ranges[f"sizing.{key}"] == (0.0, 1.0)


def test_supported_price_bases_are_independent(cs4_workbook):
    loaded = load_settings(cs4_workbook)
    for toluene in ("annual average", "contract", "spot"):
        for hydrogen in ("annual average", "contract", "spot"):
            data = deepcopy(loaded.data)
            data["prices"]["toluene"]["basis"] = toluene
            data["prices"]["hydrogen"]["basis"] = hydrogen
            validate_resolved(data, ranges=loaded.ranges, origins=loaded.origins)


@pytest.mark.parametrize(
    "materials", [("hydrogen",), ("toluene",), ("hydrogen", "toluene")]
)
def test_priced_materials_without_a_basis_are_named(cs4_workbook, materials):
    with WorkbookEditor(cs4_workbook) as editor:
        for material in materials:
            editor.set_wide("tbl_prices", {"material": material}, "basis", None)
    with pytest.raises(SettingsError) as info:
        load_settings(cs4_workbook)
    assert len(info.value.problems) == len(materials)
    for material in materials:
        assert any(
            f"prices.{material}.basis" in p.where
            and p.message == "required on a row with a price"
            for p in info.value.problems
        )


@pytest.mark.parametrize(
    ("name", "column", "value", "message"),
    [
        ("LP Steam", "latent_heat_kJ_kg", None, "required on this row"),
        ("MP Steam", "latent_heat_kJ_kg", 0, "must be > 0"),
        ("HP Steam", "latent_heat_kJ_kg", -1, "must be > 0"),
        ("Cooling Water", "heat_capacity_kJ_kgK", None, "required on this row"),
        ("Cooling Water", "density_kg_m3", 0, "must be > 0"),
        ("Fired Heat", "latent_heat_kJ_kg", 1, "must be blank on this row"),
        ("HP Steam", "heat_capacity_kJ_kgK", 1, "must be blank on this row"),
        ("Electricity", "density_kg_m3", 1, "must be blank on this row"),
    ],
)
def test_utility_conversion_property_validation(
    cs4_workbook, name, column, value, message
):
    with WorkbookEditor(cs4_workbook) as editor:
        editor.set_wide("tbl_utilities", {"utility": name}, column, value)
    with pytest.raises(SettingsError) as info:
        load_settings(cs4_workbook)
    assert any(
        f"utilities.{name}.{column}" in p.where and message in p.message
        for p in info.value.problems
    )


@pytest.mark.parametrize(
    ("column", "value", "message"),
    [
        ("component", None, "row without its key"),
        ("component", " methane ", "duplicate row"),
        ("value", 0, "must be > 0"),
        ("value", None, "required cell is blank"),
        ("unit", "J/mol", "is not one of"),
        ("basis", "LHV", "is not one of"),
        ("basis", "NCV", "one basis"),
        ("source", None, "required cell is blank"),
        ("source_year", None, "required cell is blank"),
    ],
)
def test_component_heating_value_validation(cs4_workbook, column, value, message):
    with WorkbookEditor(cs4_workbook) as editor:
        editor.set_wide("tbl_heating_values", {"component": "Hydrogen"}, column, value)
    with pytest.raises(SettingsError) as info:
        load_settings(cs4_workbook)
    assert any(message in p.message for p in info.value.problems), info.value.problems


@pytest.mark.parametrize(
    ("name", "message"),
    [
        ("", "a HYSYS component name is required"),
        ("  methane ", "duplicate component"),
    ],
)
def test_resolved_component_names_are_required_and_unique(cs4_workbook, name, message):
    loaded = load_settings(cs4_workbook)
    values = loaded.data["heating_values"]
    values[name] = values.pop("Hydrogen")
    with pytest.raises(SettingsError) as info:
        validate_resolved(loaded.data, ranges=loaded.ranges, origins=loaded.origins)
    assert any(message in p.message for p in info.value.problems)


def test_resolved_heating_value_requires_source_text(cs4_workbook):
    loaded = load_settings(cs4_workbook)
    loaded.data["heating_values"]["Hydrogen"]["source"] = "    "
    with pytest.raises(SettingsError) as info:
        validate_resolved(loaded.data, ranges=loaded.ranges, origins=loaded.origins)
    assert len(info.value.problems) == 1
    problem = info.value.problems[0]
    assert (
        "heating_values.Hydrogen.source" in problem.where
        and problem.message == "required cell is blank"
    )


def test_mixed_heating_bases_identify_a_component_from_each_group(cs4_workbook):
    loaded = load_settings(cs4_workbook)
    with WorkbookEditor(cs4_workbook) as editor:
        editor.set_wide("tbl_heating_values", {"component": "Hydrogen"}, "basis", "NCV")

    with pytest.raises(SettingsError) as error:
        load_settings(cs4_workbook)
    (problem,) = error.value.problems
    assert problem.where == "heating_values"
    assert "NCV at emissions!D9 [heating_values.Hydrogen.basis]" in problem.message
    assert any(
        f"HHV at emissions!D{row} [heating_values.{name}.basis]" in problem.message
        for row, name in [(10, "Methane"), (11, "Benzene"), (12, "Toluene")]
    )

    loaded.data["heating_values"]["Hydrogen"]["basis"] = "NCV"
    with pytest.raises(SettingsError) as error:
        validate_resolved(loaded.data, ranges=loaded.ranges, origins={})
    (problem,) = error.value.problems
    assert "NCV at heating_values.Hydrogen.basis" in problem.message
    assert any(
        f"HHV at heating_values.{name}.basis" in problem.message
        for name in ("Benzene", "Methane", "Toluene")
    )


def test_component_heating_values_allow_a_common_ncv_basis(cs4_workbook):
    with WorkbookEditor(cs4_workbook) as editor:
        for component in COMPONENTS:
            editor.set_wide(
                "tbl_heating_values", {"component": component}, "basis", "NCV"
            )
    assert {
        row["basis"]
        for row in load_settings(cs4_workbook).data["heating_values"].values()
    } == {"NCV"}


@pytest.mark.parametrize("key", DRIVES)
def test_drive_efficiency_missing_row_and_keyed_blank_are_distinct(cs4_workbook, key):
    with WorkbookEditor(cs4_workbook) as editor:
        editor.set("sizing", key, None)
    loaded = load_settings(cs4_workbook)
    target = f"sizing.{key}"
    assert loaded.blank_required == [target]

    def drive_fill(value):
        return Fill(target, value, "-", "kb:drive_test", "synthetic motor test", 2026)

    filled = apply_fills(loaded, [drive_fill(0.8)])
    assert filled.data["sizing"][key]["value"] == 0.8
    with pytest.raises(FillError, match="must be > 0"):
        apply_fills(loaded, [drive_fill(0.0)])
    with pytest.raises(FillError, match="must be <= 1"):
        apply_fills(loaded, [drive_fill(1.01)])
    with WorkbookEditor(cs4_workbook) as editor:
        editor.clear_row("tbl_sizing", {"key": key})
    with pytest.raises(SettingsError, match=f"row '{key}' is missing"):
        load_settings(cs4_workbook)


def test_every_approved_number_is_in_the_search_identity(cs4_workbook):
    data = load_settings(cs4_workbook).data
    original = settings_identity_sha256(data)
    locations = [("utilities", n, "latent_heat_kJ_kg") for n in STEAM]
    locations.extend(
        [
            ("utilities", "Cooling Water", "heat_capacity_kJ_kgK"),
            ("utilities", "Cooling Water", "density_kg_m3"),
        ]
    )
    locations.extend(("heating_values", c, "value") for c in COMPONENTS)
    locations.extend(("prices", m, "value") for m in ("hydrogen", "toluene"))
    locations.extend(("sizing", k, "value") for k in DRIVES)
    assert len(locations) == 13
    for section, key, field in locations:
        changed = deepcopy(data)
        changed[section][key][field] *= 0.99
        assert settings_identity_sha256(changed) != original, (section, key, field)
