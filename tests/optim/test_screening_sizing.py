"""The screening CapEx by equipment class (sprint stream A-S2, steps 1 to 5).

Stand-in readings only: round invented numbers, no oracle or test-case value.
The hand check's numbers are written in ``docs/optimization/sprint/A-S2_hand_check.md``
with their Turton tables and pages; the code must agree within 0.5 %.
"""

from __future__ import annotations

import math
import re
from pathlib import Path

import pytest

from sketch2sim.optim import metrics
from sketch2sim.optim import screening_sizing as ss

from . import a_s2_helpers as h

MODULE = Path(ss.__file__)
CASE_TAGS = ("V-101", "T-101", "C-101", "R-101", "E-10", "P-101", "H-101", "HDA",
             "Benzene", "Toluene")  # fmt: skip


@pytest.fixture(scope="module")
def settings(tmp_path_factory):
    return h.loaded_template(tmp_path_factory.mktemp("a_s2_settings"))


def spec(key, cls, size, kind, role="main", ports=()):
    return ss.ScreeningSpec(key, cls, size, "test", kind=kind, role=role, ports=ports)


def item(key, cls, size_kind, size, kind, *, pressure=None, diameter=None, trays=None):
    unit_of = {"area": "m2", "shaft_power": "kW", "fluid_power": "kW", "fired_duty": "kW",
               "vessel_volume": "m3", "tower_volume": "m3", "tray_area": "m2",
               "bed_volume": "m3"}  # fmt: skip
    return ss.ScreenItem(
        key, spec(key, cls, size_kind, kind), size, unit_of[size_kind],
        pressure_barg=pressure, pressure_source=None if pressure is None else "stand-in",
        diameter_m=diameter, tray_count=trays,
    )


# -- the file itself -----------------------------------------------------------------


def test_screening_module_holds_no_case_tag():
    text = MODULE.read_text(encoding="utf-8")
    assert [tag for tag in CASE_TAGS if tag in text] == []


def test_every_constant_is_one_default_row_with_a_source():
    for name, entry in ss.SCREENING_DEFAULTS.items():
        assert len(entry) == 4, name
        value, unit, status, source = entry
        assert status == ss.DEFAULT, name
        assert isinstance(unit, str) and unit, name
        assert isinstance(source, str) and len(source) > 20, name
        assert value is not None, name
    for cls, row in ss.CLASS_ROWS.items():
        assert row["form"] in ("equation_a4", "direct_module", "fired_heater", "sieve_trays")
        source = ss.SCREENING_DEFAULTS[f"class:{cls}"][3]
        assert "Table A." in source and "Turton" in source


def test_defaults_hash_is_canonical_and_follows_a_value(monkeypatch):
    first = ss.screening_defaults_sha256()
    assert first == ss.screening_defaults_sha256() and len(first) == 64
    changed = dict(ss.SCREENING_DEFAULTS)
    value, unit, status, source = changed["drum_k"]
    changed["drum_k"] = (value * 2, unit, status, source)
    monkeypatch.setattr(ss, "SCREENING_DEFAULTS", changed)
    assert ss.screening_defaults_sha256() != first


def test_every_screening_class_has_its_table_a1_row_in_the_template(settings):
    units = {
        ss.EXCHANGER: "m2", ss.REBOILER: "m2", ss.PUMP: "kW", ss.COMPRESSOR: "kW",
        ss.DRIVE: "kW", ss.FIRED_HEATER: "kW", ss.VERTICAL_VESSEL: "m3",
        ss.HORIZONTAL_VESSEL: "m3", ss.TOWER: "m3", ss.SIEVE_TRAYS: "m2",
    }  # fmt: skip
    assert set(units) == set(ss.CLASS_ROWS)
    for cls, unit in units.items():
        row = metrics.correlation_row(settings, cls)
        assert row["size_unit"] == unit and row["cepci"] == 397, cls
    # The workbook values the screening reads instead of repeating them.
    for key in ("dT_min_C", "holdup_min_reflux", "holdup_min_feed", "vessel_L_over_D",
                "flooding_fraction"):  # fmt: skip
        assert metrics.setting_number(settings, "sizing", key) > 0
    for service in (ss.SERVICE_CONDENSER, ss.SERVICE_REBOILER):
        u, _ = ss.cost_engine.service_u(settings, service)
        assert u is not None


# -- step 1: the hand check (docs/optimization/sprint/A-S2_hand_check.md) --------------

HAND_CEPCI_RATIO = 800.2 / 397  # the workbook's target index over Table A.1's basis


def close(value, hand):
    assert value == pytest.approx(hand, rel=0.005), (value, hand)


def test_hand_check_workbook_rows_are_the_ones_the_hand_check_used(settings):
    assert metrics.setting_number(settings, "economics", "cepci_target") == 800.2
    assert metrics.setting_number(settings, "economics", "contingency_fee_factor") == 1.18
    water = metrics.wide_row(settings, "utilities", "Cooling Water")
    assert (water["supply_T_C"], water["return_T_C"]) == (30, 40)
    row = metrics.correlation_row(settings, ss.EXCHANGER)
    assert (row["K1"], row["K2"], row["K3"], row["s_min"], row["s_max"]) == (
        4.3247, -0.303, 0.1634, 10, 1000)
    row = metrics.correlation_row(settings, ss.PUMP)
    assert (row["K1"], row["K2"], row["K3"], row["s_min"], row["s_max"]) == (
        3.3892, 0.0536, 0.1538, 1, 300)


def test_hand_check_fixed_tube_cooler(settings):
    # 1000 kW cooled from 150 to 60 C on cooling water 30 -> 40 C; 10 barg.
    area, flags = ss.exchanger_area(
        1000.0, ss.default("u_liquid_cooling_water"), 150.0, 60.0, 30.0, 40.0,
        heating=False, dt_min_K=10.0,
    )
    assert flags == []
    close(ss.cost_engine.lmtd(110.0, 30.0), 61.5724)
    close(area, 32.4821)
    priced = ss.price_screening(
        settings, [item("X", ss.EXCHANGER, "area", area, "cooler", pressure=10.0)]
    )
    detail = priced.items["X"]
    close(detail["cp0_basis_USD"], 17380.1)
    close(detail["cp0_USD"] / detail["cp0_basis_USD"], HAND_CEPCI_RATIO)
    close(detail["cp0_USD"], 35031.6)
    close(detail["F_P"], 1.018404)
    close(detail["bare_module_factor"], 3.320550)
    close(detail["bare_module_MUSD"] * 1e6, 116324.2)
    close(priced.capex_MUSD * 1e6, 137262.5)
    assert detail["edge"] is None


def test_hand_check_centrifugal_pump(settings):
    # 10 kW shaft power at 20 barg, carbon steel.
    priced = ss.price_screening(
        settings, [item("P", ss.PUMP, "shaft_power", 10.0, "pump", pressure=20.0)]
    )
    detail = priced.items["P"]
    close(detail["cp0_basis_USD"], 3950.03)
    close(detail["cp0_USD"], 7961.74)
    close(detail["F_P"], 1.310666)
    close(detail["bare_module_factor"], 4.632569)
    close(detail["bare_module_MUSD"] * 1e6, 36883.3)
    close(priced.capex_MUSD * 1e6, 43522.3)


# -- step 3: the cost table by class ---------------------------------------------------


def test_development_shaped_record_maps_every_unit_by_class():
    table = ss.build_cost_table(ss.units_from_d0(h.development_shaped_record()))
    classes = {
        unit: tuple((s.key, s.equipment_class, s.size) for s in specs)
        for unit, specs in table.items()
        if not isinstance(specs, str)
    }
    assert classes == {
        "DRUM": (("DRUM", ss.HORIZONTAL_VESSEL, "vessel_volume"),),
        "PUMP": (("PUMP", ss.PUMP, "shaft_power"),),
        "PREHEAT": (("PREHEAT", ss.EXCHANGER, "area"),),
        "FURNACE": (("FURNACE", ss.FIRED_HEATER, "fired_duty"),),
        "REACTOR": (("REACTOR", ss.VERTICAL_VESSEL, "bed_volume"),),
        "COMP": (("COMP", ss.COMPRESSOR, "fluid_power"),
                 ("COMP drive", ss.DRIVE, "shaft_power")),
        "COOL1": (("COOL1", ss.EXCHANGER, "area"),),
        "FLASH1": (("FLASH1", ss.VERTICAL_VESSEL, "vessel_volume"),),
        "FLASH2": (("FLASH2", ss.VERTICAL_VESSEL, "vessel_volume"),),
        "COLPRE": (("COLPRE", ss.EXCHANGER, "area"),),
        "COLUMN": (("COLUMN", ss.TOWER, "tower_volume"),
                   ("COLUMN trays", ss.SIEVE_TRAYS, "tray_area"),
                   ("COLUMN/cond", ss.EXCHANGER, "area"),
                   ("COLUMN/reb", ss.REBOILER, "area")),
        "COOL2": (("COOL2", ss.EXCHANGER, "area"),),
    }  # fmt: skip
    for unit in ("MIX", "SPLIT1", "SPLIT2", "LOOP1", "LOOP2"):
        assert table[unit].startswith(ss.NO_COST_ITEM)
    reactor = table["REACTOR"][0]
    assert reactor.operations == ("Bed 1", "Bed 2") and ss.FLAG_CATALYST in reactor.flags
    assert table["COLUMN"][0].streams("TopLiquidProduct", "TopVapourProduct") == (
        "Top Product", "Top Gas")


def test_small_plant_of_another_shape_maps_every_unit():
    table = ss.build_cost_table(ss.units_from_d0(h.small_plant_record()))
    assert set(table) == {"PUMP", "HEATER", "VALVE", "FLASH", "COMP", "COOLER", "COLUMN"}
    assert table["VALVE"].startswith(ss.NO_COST_ITEM)
    assert [s.key for s in table["COLUMN"]] == [
        "COLUMN", "COLUMN trays", "COLUMN/cond", "COLUMN/reb"]


def test_an_unknown_type_raises_a_named_error():
    record = h.small_plant_record()
    record["structure_operations"]["Letdown"]["type"] = "mysteryop"
    record["handle_table"]["units"]["VALVE"]["type"] = "mysteryop"
    with pytest.raises(ss.ScreeningTypeError, match="mysteryop"):
        ss.build_cost_table(ss.units_from_d0(record))


def test_a_record_that_disagrees_with_itself_is_refused():
    record = h.small_plant_record()
    del record["structure_operations"]["Flash"]
    with pytest.raises(ss.ScreeningInputError, match="Flash"):
        ss.units_from_d0(record)
    record = h.small_plant_record()
    record["handle_table"]["units"]["FLASH"]["type"] = "tankop"
    with pytest.raises(ss.ScreeningInputError, match="handle table"):
        ss.units_from_d0(record)
    with pytest.raises(ss.ScreeningInputError):
        ss.units_from_d0({"structure_operations": {}})


# -- the utility the cost reads: the manifest's (amendment 19, 19.2) ------------------

PROVISIONAL_FIRED = {
    "utility": "Fired Heat",
    "rule": "utility_without_outlet",
    "provisional": True,
}
AS_EXCHANGER = [(ss.EXCHANGER, "area", "heater")]
AS_FIRED_HEATER = [(ss.FIRED_HEATER, "fired_duty", "fired_heater")]


def _heater_tagged(utility):
    """The small plant's units, its heater tagged ``utility`` by D0."""
    record = h.small_plant_record()
    record["tags"]["HEATER"] = {"utility": utility}
    return ss.units_from_d0(record)


def _manifest(**entries):
    """A stand-in spec_manifest.json: unit id -> its energy_stream entry."""
    units = {uid: {"energy_stream": entry} for uid, entry in entries.items()}
    return {"units": units, "streams": {}}


def _chosen(utility, d0_tag=None):
    """The heater's energy_stream entry, as the export writes it."""
    entry = {"hysys_name": "Q-H", "utility": utility}
    if d0_tag is not None:
        entry["d0_tag"] = d0_tag
    return entry


def _classes(table, unit):
    return [(s.equipment_class, s.size, s.kind) for s in table[unit]]


def test_a_provisional_fired_heat_tag_yields_to_the_manifests_lp_steam():
    units = _heater_tagged("Fired Heat")
    manifest = _manifest(HEATER=_chosen("LP Steam", PROVISIONAL_FIRED))
    utilities, provisional = ss.utilities_from_manifest(manifest)
    assert utilities == {"HEATER": "LP Steam"}
    assert provisional == {"HEATER": "Fired Heat"}
    table = ss.build_cost_table(units, utilities=utilities, provisional=provisional)
    assert _classes(table, "HEATER") == AS_EXCHANGER
    # D0's provisional tag alone would make it a fired heater
    assert _classes(ss.build_cost_table(units), "HEATER") == AS_FIRED_HEATER


def test_a_provisional_hp_steam_tag_yields_to_the_manifests_fired_heat():
    units = _heater_tagged("HP Steam")
    hp_tag = {**PROVISIONAL_FIRED, "utility": "HP Steam"}
    manifest = _manifest(HEATER=_chosen("Fired Heat", hp_tag))
    utilities, provisional = ss.utilities_from_manifest(manifest)
    table = ss.build_cost_table(units, utilities=utilities, provisional=provisional)
    assert _classes(table, "HEATER") == AS_FIRED_HEATER
    assert _classes(ss.build_cost_table(units), "HEATER") == AS_EXCHANGER


def test_a_differing_tag_without_a_provisional_d0_tag_is_refused():
    units = _heater_tagged("Fired Heat")
    not_provisional = {**PROVISIONAL_FIRED, "provisional": False}
    differs = "HEATER: D0 tags 'Fired Heat', the given utility is 'LP Steam'"
    for manifest in (
        _manifest(HEATER=_chosen("LP Steam")),  # no d0_tag
        _manifest(HEATER=_chosen("LP Steam", not_provisional)),
    ):
        utilities, provisional = ss.utilities_from_manifest(manifest)
        assert utilities == {"HEATER": "LP Steam"} and provisional == {}
        with pytest.raises(ss.ScreeningInputError, match=re.escape(differs)):
            ss.build_cost_table(units, utilities=utilities, provisional=provisional)


def test_a_provisional_tag_that_is_not_d0s_tag_is_refused():
    units = _heater_tagged("Fired Heat")
    named = re.escape(
        "HEATER: the manifest names D0's provisional tag 'HP Steam', "
        "D0 tags 'Fired Heat'"
    )
    hp_tag = {**PROVISIONAL_FIRED, "utility": "HP Steam"}
    for chosen in ("LP Steam", "Fired Heat"):  # the utilities differ, or they agree
        manifest = _manifest(HEATER=_chosen(chosen, hp_tag))
        utilities, provisional = ss.utilities_from_manifest(manifest)
        with pytest.raises(ss.ScreeningInputError, match=named):
            ss.build_cost_table(units, utilities=utilities, provisional=provisional)
    # a unit that D0 did not tag has no provisional tag to yield
    record = h.small_plant_record()
    del record["tags"]["HEATER"]
    with pytest.raises(ss.ScreeningInputError, match="D0 tags None"):
        ss.build_cost_table(
            ss.units_from_d0(record),
            utilities={"HEATER": "LP Steam"},
            provisional={"HEATER": "Fired Heat"},
        )
    # a provisional tag needs the utility that the export chose instead
    with pytest.raises(ss.ScreeningInputError, match="HEATER: .*no utility is given"):
        ss.build_cost_table(units, provisional={"HEATER": "Fired Heat"})


def test_a_manifest_that_repeats_d0s_tags_leaves_the_table_unchanged():
    record = h.development_shaped_record()
    units = ss.units_from_d0(record)
    manifest = _manifest(
        **{
            uid: {"hysys_name": f"Q-{uid}", "utility": tag["utility"]}
            for uid, tag in record["tags"].items()
        }
    )
    utilities, provisional = ss.utilities_from_manifest(manifest)
    assert utilities and provisional == {}
    table = ss.build_cost_table(units, utilities=utilities, provisional=provisional)
    assert table == ss.build_cost_table(units)
    # a provisional tag that the export chose again changes nothing
    kept = _manifest(HEATER=_chosen("Fired Heat", PROVISIONAL_FIRED))
    utilities, provisional = ss.utilities_from_manifest(kept)
    fired = _heater_tagged("Fired Heat")
    table = ss.build_cost_table(fired, utilities=utilities, provisional=provisional)
    assert table == ss.build_cost_table(fired)


def _heater_entry(entry):
    return {"units": {"HEATER": {"energy_stream": entry}}}


def test_utilities_from_manifest_reads_energy_streams_and_refuses_bad_shapes():
    manifest = {
        "units": {
            "COLUMN": {
                "energy_streams": {
                    "condenser": {"hysys_name": "Q-Cond", "utility": "Cooling Water"}
                }
            },
            "VALVE": {},
            "HEATER": {"energy_stream": _chosen("LP Steam", PROVISIONAL_FIRED)},
        }
    }
    assert ss.utilities_from_manifest(manifest) == (
        {"HEATER": "LP Steam"},
        {"HEATER": "Fired Heat"},
    )
    where = "units.HEATER.energy_stream"
    for bad, named in (
        ({}, "units"),
        ({"units": {"HEATER": "Q-H"}}, "units.HEATER is not a mapping"),
        (_heater_entry("Q-H"), f"{where} is not a mapping"),
        (_heater_entry({"hysys_name": "Q-H"}), f"{where}.utility"),
        (_heater_entry(_chosen("LP Steam", "Fired Heat")), f"{where}.d0_tag is not"),
        (
            _heater_entry(_chosen("LP Steam", {"provisional": True})),
            f"{where}.d0_tag.utility",
        ),
    ):
        with pytest.raises(ss.ScreeningInputError, match=re.escape(named)):
            ss.utilities_from_manifest(bad)


# -- step 4: the kernels, with hand values ---------------------------------------------


def test_exchanger_area_refuses_a_crossing_and_flags_a_tight_approach():
    # Process 38 -> 32 C against water returning at 40 C: 38 - 40 = -2 K.
    area, flags = ss.exchanger_area(100.0, 500.0, 38.0, 32.0, 30.0, 40.0, heating=False)
    assert area is None and "at or below 0" in flags[0]
    area, flags = ss.exchanger_area(100.0, 500.0, 80.0, 38.0, 30.0, 40.0,
                                    heating=False, dt_min_K=10.0)
    assert area is not None and "below the minimum" in flags[0]
    # A condensing utility: terminal differences 150-120 = 30 and 150-100 = 50.
    area, _ = ss.exchanger_area(500.0, 750.0, 100.0, 120.0, 150.0, None, heating=True)
    close(area, 500e3 / (750.0 * (50 - 30) / math.log(50 / 30)))


def test_ideal_gas_density_by_hand():
    close(ss.ideal_gas_density(101.325, 0.0, 28.97), 101.325 * 28.97 / (8.314462618 * 273.15))
    with pytest.raises(metrics.MetricsError):
        ss.ideal_gas_density(-1.0, 20.0, 30.0)


def test_drum_from_liquid_holdup_and_from_the_gas_check():
    # 8000 kg/h of liquid at 800 kg/m3, 5 min, half full: 10 m3/h -> 1.6667 m3.
    geometry, flags = ss.drum_size(
        liquid_kg_h=8000.0, vapour_kg_h=0.0, rho_L=800.0, rho_V=None, holdup_min=5.0,
        fill=0.5, l_over_d=3.0, k=0.11, velocity_fraction=0.75, vapour_area_fraction=1.0,
    )
    close(geometry["volume_m3"], 10.0 * 5 / 60 / 0.5)
    assert flags == []
    # 3600 kg/h of vapour at 2 kg/m3: 0.5 m3/s at u = 0.75 x 0.11 x sqrt(399).
    geometry, flags = ss.drum_size(
        liquid_kg_h=800.0, vapour_kg_h=3600.0, rho_L=800.0, rho_V=2.0, holdup_min=5.0,
        fill=0.5, l_over_d=3.0, k=0.11, velocity_fraction=0.75, vapour_area_fraction=1.0,
    )
    u = 0.75 * 0.11 * math.sqrt(399.0)
    d = math.sqrt(4 * 0.5 / (math.pi * u))
    close(geometry["diameter_m"], d)
    close(geometry["volume_m3"], math.pi * d**2 / 4 * 3 * d)
    assert flags == ["diameter set by the gas-velocity check"]
    geometry, flags = ss.drum_size(
        liquid_kg_h=0.0, vapour_kg_h=0.0, rho_L=800.0, rho_V=None, holdup_min=5.0,
        fill=0.5, l_over_d=3.0, k=0.11, velocity_fraction=0.75, vapour_area_fraction=1.0,
    )
    assert geometry["volume_m3"] == 0.0 and "zero size" in flags[0]
    for kwargs, text in (
        ({"liquid_kg_h": -1.0, "vapour_kg_h": 0.0}, "negative"),
        ({"liquid_kg_h": 1.0, "vapour_kg_h": 1.0, "rho_V": None}, "no vapour density"),
        ({"liquid_kg_h": 1.0, "vapour_kg_h": 1.0, "rho_V": 900.0}, "not below"),
    ):
        base = dict(rho_L=800.0, rho_V=2.0, holdup_min=5.0, fill=0.5, l_over_d=3.0, k=0.11,
                    velocity_fraction=0.75, vapour_area_fraction=1.0)  # fmt: skip
        base.update(kwargs)
        geometry, flags = ss.drum_size(**base)
        assert geometry is None and text in flags[0]


def test_column_vapour_rate_and_diameter_by_hand():
    # 1000 kW at 76.85 C: L_v = 100 x 350 = 35000 kJ/kmol, V = 3.6e6 / 35000.
    close(ss.column_vapour_rate_kmol_h(-1000.0, 76.85), 3.6e6 / 35000.0)
    close(ss.column_vapour_rate_kmol_h(-1000.0, 76.85, 10.0), 3.6e6 / 35000.0 + 10.0)
    assert ss.column_vapour_rate_kmol_h(None, 50.0, 12.0) == 12.0
    # 100 kmol/h of MW 80 at 3 kg/m3: 0.74074 m3/s; u = 0.8 x 0.075 x sqrt(797 / 3).
    d = ss.column_diameter(100.0, 80.0, 3.0, 800.0, 0.075, 0.8)
    flow = 100.0 * 80.0 / 3.0 / 3600.0
    close(d, math.sqrt(4 * flow / (math.pi * 0.8 * 0.075 * math.sqrt(797.0 / 3.0))))
    with pytest.raises(ss.ScreeningError):
        ss.column_diameter(100.0, 80.0, 900.0, 800.0, 0.075, 0.8)


def test_pressure_factors_by_hand(settings):
    pump = ss.a3_branches(settings, "centrifugal_pump", ("governing",))
    assert pump == ((None, 10.0, (0.0, 0.0, 0.0)), (10.0, 100.0, (-0.3935, 0.3957, -0.00226)))
    assert ss.fp_equation_a3(5.0, pump) == (1.0, [])
    assert ss.fp_equation_a3(-0.5, pump) == (1.0, [])
    close(ss.fp_equation_a3(20.0, pump)[0], 1.310666)
    fp, flags = ss.fp_equation_a3(150.0, pump)
    assert fp > 1 and "above the Eq. A.3 range" in flags[0]
    fp, flags = ss.fp_equation_a3(10.001, pump)
    assert fp == 1.0 and "below 1" in flags[0]
    # Eq. A.2 at 20 barg and D = 2 m: t = 21 x 2 / (2 (850 - 12.6)) + 0.00315.
    wall = 21 * 2 / (2 * (850 - 0.6 * 21)) + 0.00315
    close(ss.fp_equation_a2(20.0, 2.0)[0], wall / 0.0063)
    assert ss.fp_equation_a2(0.5, 1.0) == (1.0, [])
    assert ss.fp_equation_a2(-0.8, 1.0)[0] == 1.25


def test_governing_pressure_is_the_highest_port_read():
    assert ss.governing_pressure_barg({"a": 201.325, "b": 501.325, "c": None},
                                      ["a", "b", "c"]) == (4.0, "b")
    assert ss.governing_pressure_barg({}, ["a"]) == (None, None)


def test_utility_for_duty_picks_the_cheapest_row_that_clears(settings):
    assert ss.utility_for_duty(settings, 100.0, 140.0, heating=True) == "LP Steam"
    assert ss.utility_for_duty(settings, 100.0, 155.0, heating=True) == "MP Steam"
    assert ss.utility_for_duty(settings, 100.0, 300.0, heating=True) == "Fired Heat"
    assert ss.utility_for_duty(settings, 150.0, 60.0, heating=False) == "Cooling Water"
    # Amendment 3 (b): cooling water cannot serve 60 -> 35 C; the refrigeration row.
    assert ss.utility_for_duty(settings, 60.0, 35.0, heating=False) == "Refrigeration"
    with pytest.raises(ss.ScreeningError):
        ss.utility_for_duty(settings, 60.0, 35.0, heating=True)


# -- step 5: pricing -------------------------------------------------------------------


def test_sizes_outside_the_curve_are_priced_at_its_edge_and_flagged(settings):
    below = item("K", ss.COMPRESSOR, "fluid_power", 50.0, "compressor")
    above = item("X", ss.EXCHANGER, "area", 2500.0, "cooler", pressure=2.0)
    inside = item("Y", ss.EXCHANGER, "area", 100.0, "cooler", pressure=2.0)
    priced = ss.price_screening(settings, [below, above, inside])
    assert priced.capex_MUSD is not None
    k, x = priced.items["K"], priced.items["X"]
    assert (k["edge"], k["size"], k["priced_size"]) == (ss.FLAG_EDGE_BELOW, 50.0, 450.0)
    # Above the curve: ceil(2500 / 1000) = 3 equal units of 833.3 m2 (Haochen, 1 Dec).
    assert (x["edge"], x["size"], x["parallel_units"]) == (None, 2500.0, 3)
    close(x["priced_size"], 2500.0 / 3)
    each = metrics.purchased_cost(settings, ss.EXCHANGER, 2500.0 / 3, "m2").cp0_USD
    close(x["bare_module_MUSD"], 3 * each * (1.63 + 1.66) / 1e6)
    assert priced.edge_items == ("K",) and priced.parallel_items == ("X",)
    assert any(ss.FLAG_EDGE_BELOW in f for f in priced.flags_by_unit["K"])
    assert any(ss.FLAG_PARALLEL in f and "3 equal units" in f
               for f in priced.flags_by_unit["X"])
    edge = priced.by_item_bare_module_MUSD["K"]
    close(priced.edge_share, edge / sum(priced.by_item_bare_module_MUSD.values()))
    close(k["cp0_USD"], metrics.purchased_cost(settings, ss.COMPRESSOR, 450.0, "kW").cp0_USD)


def test_one_item_without_a_size_makes_the_total_null_with_reasons(settings):
    priced = ss.price_screening(
        settings,
        [item("A", ss.PUMP, "shaft_power", 5.0, "pump"),
         ss.ScreenItem("B", spec("B", ss.VERTICAL_VESSEL, "vessel_volume", "flash_drum"),
                       None, "m3", missing=("no liquid and no vapour flow",))],
    )
    assert priced.capex_MUSD is None and priced.by_unit_MUSD is None
    assert priced.missing == ("B: no liquid and no vapour flow",)
    assert ss.price_screening(settings, []).missing == ("no cost item",)


def test_forms_outside_equation_a4(settings):
    factor = 1.18
    drive = ss.price_screening(settings, [item("D", ss.DRIVE, "shaft_power", 100.0, "compressor")])
    cp = metrics.purchased_cost(settings, ss.DRIVE, 100.0, "kW").cp0_USD
    close(drive.capex_MUSD, factor * cp * 1.5 / 1e6)
    fired = ss.price_screening(
        settings, [item("F", ss.FIRED_HEATER, "fired_duty", 5000.0, "fired_heater", pressure=20.0)]
    )
    cp = metrics.purchased_cost(settings, ss.FIRED_HEATER, 5000.0, "kW").cp0_USD
    lg = math.log10(20.0)
    fp = 10 ** (0.1347 - 0.2368 * lg + 0.1021 * lg * lg)
    close(fired.capex_MUSD, factor * cp * 2.15 * fp / 1e6)
    trays = ss.price_screening(
        settings, [item("T", ss.SIEVE_TRAYS, "tray_area", 2.0, "column", trays=10)]
    )
    cp = metrics.purchased_cost(settings, ss.SIEVE_TRAYS, 2.0, "m2").cp0_USD
    fq = 10 ** (0.4771 + 0.08516 * 1.0 - 0.3473 * 1.0)
    close(trays.capex_MUSD, factor * cp * 1.0 * 10 * fq / 1e6)
    vessel = ss.price_screening(
        settings, [item("V", ss.VERTICAL_VESSEL, "vessel_volume", 10.0, "flash_drum",
                        pressure=20.0, diameter=2.0)]
    )
    cp = metrics.purchased_cost(settings, ss.VERTICAL_VESSEL, 10.0, "m3").cp0_USD
    fp = (21 * 2 / (2 * (850 - 0.6 * 21)) + 0.00315) / 0.0063
    close(vessel.capex_MUSD, factor * cp * (2.25 + 1.82 * fp) / 1e6)
    # Without a diameter, Eq. A.2 takes it from the priced volume at L/D 3.
    no_diameter = ss.price_screening(
        settings, [item("V", ss.VERTICAL_VESSEL, "vessel_volume", 10.0, "flash_drum",
                        pressure=20.0)]
    )
    d = (4 * 10.0 / (math.pi * 3.0)) ** (1 / 3)
    fp = (21 * d / (2 * (850 - 0.6 * 21)) + 0.00315) / 0.0063
    close(no_diameter.capex_MUSD, factor * cp * (2.25 + 1.82 * fp) / 1e6)
    assert any("from the priced volume" in f for f in no_diameter.flags_by_unit["V"])
    # A drum with no flow is a zero size, priced at the curve's smallest size.
    empty = ss.price_screening(
        settings, [item("E", ss.VERTICAL_VESSEL, "vessel_volume", 0.0, "flash_drum",
                        pressure=1.0)]
    )
    assert empty.items["E"]["edge"] == ss.FLAG_EDGE_BELOW and empty.capex_MUSD > 0


def test_unread_pressure_takes_ambient_and_says_so(settings):
    priced = ss.price_screening(settings, [item("P", ss.PUMP, "shaft_power", 10.0, "pump")])
    assert priced.items["P"]["F_P"] == 1.0
    assert ss.FLAG_NO_PRESSURE in priced.flags_by_unit["P"]


# -- steps 3 to 5 together: a small plant of another shape on invented reads ---------


def small_plant_items(settings, **changes):
    table = ss.build_cost_table(ss.units_from_d0(h.small_plant_record()))
    reads = dict(
        duties_kW=h.SMALL_DUTIES, powers_kW=h.SMALL_POWERS, utilities=h.SMALL_UTILITIES,
        stream_T_C=h.SMALL_T, stream_P_kPa=h.SMALL_P, stream_flows_kmol_h=h.SMALL_FLOWS,
        molecular_weights=h.SMALL_WEIGHTS, bed_volumes_m3=None, columns=h.SMALL_COLUMNS,
        compressor_efficiency={},
    )  # fmt: skip
    reads.update(changes)
    return table, ss.size_screening(settings, table, **reads)


def test_small_plant_gets_a_screening_capex(settings):
    table, (items, sizes, flags) = small_plant_items(settings)
    assert {i.spec.key for i in items} == {
        "PUMP", "HEATER", "FLASH", "COMP", "COMP drive", "COOLER", "COLUMN",
        "COLUMN trays", "COLUMN/cond", "COLUMN/reb"}
    assert all(i.size is not None for i in items), [(i.spec.key, i.missing) for i in items]
    priced = ss.price_screening(settings, items)
    assert priced.capex_MUSD is not None and priced.capex_MUSD > 0
    total = sum(part["bare_module"] for part in priced.by_unit_MUSD.values())
    close(priced.capex_MUSD, 1.18 * total)
    # The compressor (200 kW x 0.75) lies below the 450 kW curve: edge, flagged.
    assert "COMP" in priced.edge_items
    assert any("DEFAULT" in f for f in flags["COMP"])
    assert sizes["COLUMN"]["trays"] == math.ceil(20 / 0.6)
    assert sizes["FLASH"]["volume_m3"] > 0
    requests = ss.read_requests(table)
    assert "Flash gas" in requests["flows"] and "Light" in requests["temperature"]
    assert "Heavy" in requests["pressure"]


def test_a_mix_of_held_and_unheld_beds_names_each_unsized_bed(settings):
    """Review nit: each bed that is not sized is named with its own reason; with no bed
    held at the base folder's value, the text is as before task 2 (every bed named)."""
    spec = ss.ScreeningSpec("R", ss.VERTICAL_VESSEL, "bed_volume", "test", kind="pfr",
                            operations=("Bed A", "Bed B"))  # fmt: skip
    reads = dict(
        duties_kW={}, powers_kW={}, utilities={}, stream_T_C={}, stream_P_kPa={},
        stream_flows_kmol_h={}, molecular_weights={}, bed_volumes_m3=None, columns={},
        compressor_efficiency={}, base_bed_volumes_m3={"Bed A": 2.0},
    )  # fmt: skip
    held = ("the bed volume of Bed A is held at the base folder's value, but the "
            "point's scale factor is not given")  # fmt: skip
    (item,), _, _ = ss.size_screening(settings, {"R": (spec,)}, **reads, scale_factor=1.5)
    assert item.size is None
    assert item.missing == ("the bed volume of Bed B is not in the row",)
    (item,), _, _ = ss.size_screening(settings, {"R": (spec,)}, **reads)
    assert item.missing == (held, "the bed volume of Bed B is not in the row")
    reads["base_bed_volumes_m3"] = None
    (item,), _, _ = ss.size_screening(settings, {"R": (spec,)}, **reads, scale_factor=1.5)
    assert item.missing == ("the bed volume of Bed A, Bed B is not in the row",)


def test_small_plant_without_flow_reads_waits_with_reasons(settings):
    _, (items, _, flags) = small_plant_items(settings, stream_flows_kmol_h=None)
    priced = ss.price_screening(settings, items)
    assert priced.capex_MUSD is None
    assert any("component flows not read" in m for m in priced.missing)
    assert any("missing:" in f for f in flags["FLASH"])


def test_material_classes_from_the_hottest_port(settings):
    table = ss.build_cost_table(ss.units_from_d0(h.small_plant_record()))
    classes = ss.material_classes(table, {"Feed hot": 420.0, "Feed P": 30.0, "Gas out": 150.0})
    assert classes["HEATER"] == {"material": ss.STAINLESS_STEEL, "hottest_C": 420.0,
                                 "stream": "Feed hot"}  # fmt: skip
    assert classes["COOLER"]["material"] == ss.CARBON_STEEL
    assert classes["COLUMN"] == {"material": ss.CARBON_STEEL, "hottest_C": None, "stream": None}
    assert "VALVE" not in classes
    edge = ss.material_classes(table, {"Feed hot": 400.0})
    assert edge["HEATER"]["material"] == ss.CARBON_STEEL  # 400 C itself is not above


def test_stainless_steel_rows_price_the_same_size_higher(settings):
    exchanger = item("X", ss.EXCHANGER, "area", 100.0, "cooler", pressure=2.0)
    carbon = ss.price_screening(settings, [exchanger])
    stainless = ss.price_screening(settings, [exchanger], materials={"X": ss.STAINLESS_STEEL})
    cp = carbon.items["X"]["cp0_USD"]
    close(carbon.items["X"]["bare_module_MUSD"], cp * (1.63 + 1.66) / 1e6)
    close(stainless.items["X"]["bare_module_MUSD"], cp * (1.63 + 1.66 * 2.70) / 1e6)
    assert stainless.items["X"]["material"] == ss.STAINLESS_STEEL
    with pytest.raises(ss.ScreeningError, match="material class"):
        ss.price_screening(settings, [exchanger], materials={"X": "brass"})


def test_every_eq_a3_class_finds_its_branches_in_the_workbook(settings):
    for rows in (ss.CLASS_ROWS, ss.CLASS_ROWS_SS):
        for cls, row in rows.items():
            if row["pressure"] == "equation_a3":
                branches = ss.a3_branches(settings, row["pressure_profile"], row["pressure_sides"])
                assert branches[0][0] is None and len(branches) == 2, cls
    with pytest.raises(ss.ScreeningError):
        ss.a3_branches(settings, "floating_head", ("no such side",))
