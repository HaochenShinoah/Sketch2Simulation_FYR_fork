"""Stand-in tests of FIX-COND: the utility of a column's condenser at the export.

A condenser is isothermal: the screening sizing takes it at one temperature, its top
product's, against both ends of its utility (``screening_sizing._exchanger``), and the
plan's own rule for a cooling duty takes cooling water only when both ends clear the
cooling water's supply and its return by ``sizing.dT_min_C``
(``screening_sizing.utility_for_duty``). The export chose the condenser's utility by
``d0_driver.utility_for``, which tests the outlet end against the supply alone. So a
condenser that lay less than ``dT_min`` above the cooling water's return kept cooling
water in the base's manifest, and the search, which holds that one utility for every
row, could not size the condenser in a row whose top drifted onto the return.

``d0_driver.condenser_utility_for`` takes the plan's two-end rule for the condenser; the
export calls it for the condenser and keeps ``utility_for`` for the reboiler, and
``utility_for`` itself keeps its outlet rule for coolers and heaters. The utility rows
are made up (cooling water from 30 to 40 C, a refrigeration row, a steam row; ``dT_min``
10 K), and the column and its products have made-up names. No HYSYS, no model call.
"""

from __future__ import annotations

import json
from types import SimpleNamespace

import pytest

from sketch2sim.optim.spec_loop import d0_driver as drv
from sketch2sim.optim.spec_loop import stage as stg

DT_MIN = 10.0
UNIT = "made-up column"
TOP, BOTTOM = "made-up top product", "made-up bottom product"


def _rows(
    *, cw_return: float | None = 40.0, refrigeration: bool = True
) -> dict[str, drv.Utility]:
    """Made-up utility rows in the form that ``utilities_from_workbook`` gives."""
    rows = {
        "Cooling Water": drv.Utility(
            "Cooling Water", "made-up tag", True, 30.0, cw_return
        ),
        "Made-up Steam": drv.Utility("Made-up Steam", "made-up tag", True, 250.0, None),
    }
    if refrigeration:
        rows["Refrigeration"] = drv.Utility(
            "Refrigeration", "made-up tag", True, None, None
        )
    return rows


# -- the rule: d0_driver.condenser_utility_for ----------------------------------------


@pytest.mark.parametrize("temperature_C", [39.9998, 40.0, 49.99])
def test_a_condenser_less_than_dT_min_above_the_return_takes_refrigeration(
    temperature_C,
):
    """(a) Below the cooling water's return plus dT_min, cooling water cannot serve the
    isothermal condenser by the approach rule: the refrigeration row, a fallback."""
    name, rule = drv.condenser_utility_for(temperature_C, _rows(), DT_MIN)
    assert name == "Refrigeration"
    assert "utility_fallback" in rule
    assert str(temperature_C) in rule and str(DT_MIN) in rule


@pytest.mark.parametrize("temperature_C", [50.0, 59.998])
def test_a_condenser_at_least_dT_min_above_the_return_keeps_cooling_water(
    temperature_C,
):
    """(b) At or above the return plus dT_min, both ends clear it: cooling water, with a
    rule text that names the temperature, the supply, the return and dT_min."""
    name, rule = drv.condenser_utility_for(temperature_C, _rows(), DT_MIN)
    assert name == "Cooling Water"
    for number in (temperature_C, 30.0, 40.0, DT_MIN):
        assert str(number) in rule
    assert "utility_fallback" not in rule


def test_a_cooling_water_row_with_a_blank_return_is_tested_on_its_supply_alone():
    """(c) A row without a return temperature is tested on its supply alone, as
    ``utility_for`` tests it: today's outlet-only result."""
    rows = _rows(cw_return=None)
    assert drv.condenser_utility_for(45.0, rows, DT_MIN)[0] == "Cooling Water"
    assert (
        drv.condenser_utility_for(45.0, rows, DT_MIN)[0]
        == drv.utility_for(drv.COOLING, 45.0, rows, DT_MIN)[0]
    )
    assert (
        drv.condenser_utility_for(39.9998, rows, DT_MIN)[0]
        == drv.utility_for(drv.COOLING, 39.9998, rows, DT_MIN)[0]
        == "Refrigeration"
    )


def test_without_a_refrigeration_row_the_condenser_stops_as_utility_for_stops():
    """(d) No row serves the condenser: the stop that ``utility_for`` raises when no
    cooling row serves, with the same question."""
    rows = _rows(refrigeration=False)
    with pytest.raises(drv.NoUtility) as stop:
        drv.condenser_utility_for(45.0, rows, DT_MIN, unit=UNIT)
    with pytest.raises(drv.NoUtility) as today:
        drv.utility_for(drv.COOLING, 39.9998, rows, DT_MIN, unit=UNIT)
    assert type(stop.value) is type(today.value)
    assert stop.value.code == today.value.code == "no_utility"
    assert stop.value.questions == today.value.questions
    question = stop.value.questions[0]
    assert question["about"] == UNIT and question["kind"] == drv.COOLING


@pytest.mark.parametrize("unit", [None, UNIT])
def test_without_a_temperature_the_condenser_stops_as_utility_for_stops(unit):
    """(e) No temperature: the stop that ``utility_for`` raises, word for word."""
    rows = _rows()
    with pytest.raises(drv.NoUtility) as stop:
        drv.condenser_utility_for(None, rows, DT_MIN, unit=unit)
    with pytest.raises(drv.NoUtility) as today:
        drv.utility_for(drv.COOLING, None, rows, DT_MIN, unit=unit)
    assert type(stop.value) is type(today.value)
    assert str(stop.value) == str(today.value)
    assert stop.value.questions == today.value.questions


def test_utility_for_keeps_its_outlet_rule_for_coolers():
    """Coolers, heaters and the reboiler keep today's rule: ``utility_for`` tests a
    cooler's outlet against the supply alone, so it keeps cooling water between the
    return and the return plus dT_min."""
    rows = _rows()
    for outlet_C in (40.0, 49.99, 50.0):
        assert (
            drv.utility_for(drv.COOLING, outlet_C, rows, DT_MIN)[0] == "Cooling Water"
        )
    assert drv.utility_for(drv.COOLING, 39.9998, rows, DT_MIN)[0] == "Refrigeration"


# -- (f) at the export: stage.export_parts ---------------------------------------------


def _export(folder, monkeypatch, top_C: float, bottom_C: float) -> dict:
    """``stage.export_parts`` on a made-up column whose top and bottom products read
    ``top_C`` and ``bottom_C``; every other part of the export is a stand-in. Returns
    the column's ``energy_streams`` from the written ``spec_manifest.json``."""
    temperatures = {TOP: top_C, BOTTOM: bottom_C}
    column = SimpleNamespace(
        name=UNIT,
        label=UNIT,
        hysys_type="distillation",
        energy=None,
        products=[TOP, BOTTOM],
    )
    case = SimpleNamespace(
        plan=SimpleNamespace(unit=lambda name: column),
        column=UNIT,
        units=[column],
        feeds={},
        component_order=[],
    )
    claim = SimpleNamespace(extra_reads=(), model_dump=lambda mode: {})
    monkeypatch.setattr(stg, "gate_claim", lambda *a, **k: claim)
    monkeypatch.setattr(stg, "lookup_for", lambda *a, **k: {"names": {}})
    monkeypatch.setattr(stg, "load_defaults", lambda: {})
    monkeypatch.setattr(stg, "column_cap", lambda *a, **k: None)
    monkeypatch.setattr(stg, "physical_for", lambda *a, **k: {})
    monkeypatch.setattr(stg, "beds_from_steps", lambda *a, **k: [])
    monkeypatch.setattr(
        stg,
        "read_streams",
        lambda lookup, wanted: {
            s: {"Temperature": temperatures[s]} for s in wanted if s in temperatures
        },
    )
    monkeypatch.setattr(stg, "column_pressures", lambda *a, **k: {})
    monkeypatch.setattr(stg, "base_reads_for", lambda *a, **k: ({}, []))
    paths = stg.export_parts(
        folder / "export",
        lookup=lambda kind, name: None,
        registry=None,
        folder=SimpleNamespace(path=folder),
        deps=None,
        case=case,
        record={"run_id": "made-up run"},
        product_stream=TOP,
        product_key=None,
        component="made-up component",
        purity=0.5,
        weights={},
        weight_sources={},
        utilities=_rows(),
        dT_min=DT_MIN,
        proposals=(),
        trays=None,
        log=lambda event, data: None,
    )
    manifest = json.loads(paths["spec_manifest"].read_text(encoding="utf-8"))
    return manifest["units"][UNIT]["energy_streams"]


def test_at_the_export_the_condenser_takes_the_two_end_rule_and_the_reboiler_stays(
    tmp_path, monkeypatch
):
    """(f) A column whose coldest product lies below the return plus dT_min gets the
    refrigeration row for its condenser, with the new rule text; a column well above it
    keeps cooling water; the reboiler's entry is today's rule on the hottest product."""
    rows = _rows()
    cold = _export(tmp_path / "cold", monkeypatch, 45.0, 120.0)
    assert cold["condenser"]["utility"] == "Refrigeration"
    assert "utility_fallback" in cold["condenser"]["rule"]
    assert cold["condenser"] == {
        "hysys_name": stg.COLUMN_ENERGY_NAMES[0],
        "utility": "Refrigeration",
        "rule": drv.condenser_utility_for(45.0, rows, DT_MIN)[1],
    }
    warm = _export(tmp_path / "warm", monkeypatch, 80.0, 150.0)
    assert warm["condenser"] == {
        "hysys_name": stg.COLUMN_ENERGY_NAMES[0],
        "utility": "Cooling Water",
        "rule": drv.condenser_utility_for(80.0, rows, DT_MIN)[1],
    }
    for entry, hottest_C in ((cold, 120.0), (warm, 150.0)):
        utility, rule = drv.utility_for(drv.HEATING, hottest_C, rows, DT_MIN)
        assert entry["reboiler"] == {
            "hysys_name": stg.COLUMN_ENERGY_NAMES[1],
            "utility": utility,
            "rule": rule,
        }
