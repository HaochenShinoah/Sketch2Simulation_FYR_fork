"""Standalone E2 checks using synthetic point reads and the selected cs4 cost forms."""

from __future__ import annotations

import math
from copy import deepcopy
from dataclasses import replace

import pytest

from sketch2sim.optim import capex_costing as cap
from sketch2sim.optim import metrics, sizing


def scalar(value, unit):
    return {"value": value, "unit": unit}


def assignment(key, cls, form, profile=None, coefficients=(), factors=()):
    installed, base = factors or (None, None)
    b1, b2, fm = coefficients or (None, None, None)
    return {
        "scope": "cs4",
        "item": key,
        "equipment_class": cls,
        "form": form,
        "material": "scoped test construction",
        "pressure_profile": profile,
        "B1": b1,
        "B2": b2,
        "F_M": fm,
        "F_BM": installed,
        "F_BM0": base,
        "basis": "synthetic binding for approved cs4 form",
        "source": "Table A.4 or A.5",
        "base_source": "base condition in the same purchase",
    }


def branch(profile, side, key, lower, upper, coeffs=None):
    c1, c2, c3 = coeffs or (0, 0, 0)
    return {
        "pressure_profile": profile,
        "side": side,
        "branch": key,
        "lower_barg": lower,
        "upper_barg": upper,
        "mode": "equation_a3" if coeffs else "unity",
        "C1": c1,
        "C2": c2,
        "C3": c3,
        "source": "Turton 4e Table A.2",
    }


@pytest.fixture
def settings():
    pump = "Pumps: Centrifugal"
    compressor = sizing.CS4_COST_TABLE["C-101A/B"][0].equipment_class
    motor = sizing.CS4_COST_TABLE["C-101A/B"][1].equipment_class
    heater = sizing.CS4_COST_TABLE["H-101"][0].equipment_class
    floating = "Heat exchangers: Floating head"
    multiple = "Heat exchangers: Multiple pipe"
    tray = "Trays: Sieve"
    vertical, horizontal, tower = (
        "Pressure vessels: Vertical",
        "Pressure vessels: Horizontal",
        "Towers: Tray and packed",
    )
    items = [
        assignment("C-101A/B", compressor, "direct_module", factors=(2.75, 2.75)),
        assignment("C-101A/B drive", motor, "direct_module", factors=(1.5, 1.5)),
        assignment(
            "H-101", heater, "fired_heater", "fired_heater", factors=(2.8, 2.15)
        ),
        assignment("T-101 trays", tray, "sieve_trays", factors=(1.85, 1.0)),
        assignment(
            "P-101A/B", pump, "equation_a4", "centrifugal_pump", (1.89, 1.35, 1.55)
        ),
    ]
    for key in ("E-101", "E-102", "T-101/cond", "T-101/reb"):
        items.append(
            assignment(
                key,
                floating,
                "equation_a4",
                "floating_head",
                (1.63, 1.66, 2.7 if key.startswith("E-") else 1),
            )
        )
    for key in ("E-103", "E-105"):
        items.append(
            assignment(key, multiple, "equation_a4", "multiple_pipe", (1.74, 1.55, 1))
        )
    for key, cls in (
        ("R-101", vertical),
        ("V-101", horizontal),
        ("V-102", vertical),
        ("V-103", vertical),
        ("T-101", tower),
    ):
        items.append(
            assignment(
                key,
                cls,
                "equation_a4",
                "vessel_a2",
                (1.49, 1.52, 1)
                if key == "V-101"
                else (2.25, 1.82, 3.10 if key == "R-101" else 1),
            )
        )
    pressure = [
        branch("floating_head", "both_or_tubes", "low", None, 5),
        branch(
            "floating_head",
            "shell_and_tubes",
            "high",
            5,
            140,
            (0.03881, -0.11272, 0.08183),
        ),
        branch(
            "floating_head", "tubes_only", "high", 5, 140, (-0.00164, -0.00627, 0.0123)
        ),
        branch("multiple_pipe", "governing", "low", None, 40),
        branch(
            "multiple_pipe", "governing", "middle", 40, 100, (0.6072, -0.9120, 0.3327)
        ),
        branch(
            "multiple_pipe", "governing", "high", 100, 300, (13.1467, -12.6574, 3.0705)
        ),
        branch("centrifugal_pump", "governing", "low", None, 10),
        branch(
            "centrifugal_pump",
            "governing",
            "high",
            10,
            100,
            (-0.3935, 0.3957, -0.00226),
        ),
        branch("fired_heater", "process_tubes", "low", None, 10),
        branch(
            "fired_heater", "process_tubes", "high", 10, 200, (0.1347, -0.2368, 0.1021)
        ),
    ]
    sizing_rows = []
    for key, value, required_f, scope in (
        ("E-103", 285, 1, "cs4"),
        ("E-105", 850, None, "cs4"),
        ("compressed_gas_gas", None, None, "cs4"),
        ("gas_gas", 30, None, "generic"),
        ("V-101", None, None, "cs4"),
        ("V-102", 0.5, None, "cs4"),
        ("V-103", 0.5, None, "cs4"),
    ):
        fill = key.startswith("V-")
        sizing_rows.append(
            {
                "scope": scope,
                "item_or_service": key,
                "quantity": "working_fill_fraction"
                if fill
                else "overall_heat_transfer_coefficient",
                "value": value,
                "required_F": required_f,
                "unit": "fraction" if fill else "W/(m²·K)",
                "basis": "synthetic scope",
                "source": "Turton worked example or recorded assumption",
            }
        )
    # Synthetic Cp0=1000 USD for every purchase, with real selected size ranges.
    classes = {
        compressor: ("kW", 450, 3000),
        motor: ("kW", 75, 2600),
        heater: ("kW", 1000, 100000),
        pump: ("kW", 1, 300),
        floating: ("m2", 10, 1000),
        multiple: ("m2", 10, 100),
        tray: ("m2", 0.07, 12.3),
        tower: ("m3", 0.3, 520),
        vertical: ("m3", 0.3, 520),
        horizontal: ("m3", 0.1, 628),
        "Heat exchangers: Fixed tube": ("m2", 10, 1000),
        "Heat exchangers: Kettle reboiler": ("m2", 10, 100),
    }
    correlations = [
        {
            "equipment_class": cls,
            "size_unit": unit,
            "s_min": lo,
            "s_max": hi,
            "K1": 3,
            "K2": 0,
            "K3": 0,
            "cepci": 397,
            "cost_year": 2001,
            "B1": None,
            "B2": None,
            "F_M": None,
            "C1": None,
            "C2": None,
            "C3": None,
        }
        for cls, (unit, lo, hi) in classes.items()
    ]
    return {
        "capex_inputs": {
            "items": items,
            "pressure_branches": pressure,
            "sizing": sizing_rows,
        },
        "correlations": correlations,
        "economics": {
            "cepci_target": scalar(397, "-"),
            "contingency_fee_factor": scalar(1.18, "-"),
        },
        "sizing": {
            "tray_efficiency_distillation": scalar(0.6, "-"),
            "tray_spacing_m": scalar(0.6, "m"),
            "column_top_allowance_m": scalar(1.27, "m"),
            "column_bottom_allowance_m": scalar(3, "m"),
            "holdup_min_reflux": scalar(5, "min"),
            "u_by_service_W_m2K": {
                service: scalar(250, "W/m2/K")
                for service in (
                    "steam-light organics",
                    "gas-cooling water",
                    "condensing organic-cooling water",
                )
            },
        },
        "utilities": {
            "LP Steam": {"supply_T_C": 160, "return_T_C": None},
            "MP Steam": {"supply_T_C": 190, "return_T_C": None},
            "Cooling Water": {"supply_T_C": 30, "return_T_C": 40},
        },
    }


def table(*keys):
    return {key: sizing.CS4_COST_TABLE[key] for key in keys}


def size(settings, cost_table, *, scope="cs4", **kwargs):
    args = {
        "duties_kW": {},
        "powers_kW": {},
        "utilities": {},
        "stream_T_C": {},
        "bed_volumes_m3": {},
        "beds": {},
        "compressor_efficiency": {},
        "columns": {},
        **kwargs,
    }
    return sizing.size_items(settings, cost_table, scope=scope, **args)


def observed_pressure(side, value):
    return cap.OperatingPressure(
        {side: cap.Observation(value, "synthetic endpoint")},
        side,
        "verified side and representative endpoint",
    )


def floating_pressure(regime="shell_and_tubes", value=50):
    return cap.OperatingPressure(
        {
            "shell": cap.Observation(
                0 if regime == "tubes_only" else 42, "shell gauge"
            ),
            "tubes": cap.Observation(value, "tube gauge"),
        },
        "tubes",
        "specified controlling side",
        regime,
        "verified utility/stream mapping",
    )


def evaluate_pressure(settings, item, measurement, d=None):
    return cap.pressure_factors(
        settings, cap.purchase(settings, "cs4", item), measurement, d
    )


@pytest.mark.parametrize(
    ("regime", "expected"), [("shell_and_tubes", 1.212005), ("tubes_only", 1.054900)]
)
def test_floating_head_selects_evidenced_side_and_keeps_both_observations(
    settings, regime, expected
):
    evidence = evaluate_pressure(settings, "E-101", floating_pressure(regime))
    assert evidence["disposition"] == "fitted"
    assert evidence["raw_factor"] == pytest.approx(expected, abs=0.0000006)
    assert evidence["usable_factor"] == evidence["raw_factor"]
    assert set(evidence["side_readings"]) == {"shell", "tubes"}
    assert evidence["governing_pressure_barg"] == 50
    assert evidence["branch_side"] == regime


def test_unknown_gauge_retains_source_raw_pressure_and_no_governing_rule_is_inferred(
    settings,
):
    absolute = cap.Observation(None, "E101 inlet", 280, "kPa absolute")
    measurement = cap.OperatingPressure({"tubes": absolute}, "tubes", "inlet binding")
    raw = evaluate_pressure(settings, "E-101", measurement)
    assert raw["side_readings"]["tubes"] == {
        "operating_barg": None,
        "source": "E101 inlet",
        "raw_unit": "kPa absolute",
        "raw_value": 280,
    }
    conflicting = floating_pressure()
    no_selection = cap.OperatingPressure(
        conflicting.readings,
        None,
        None,
        conflicting.side_regime,
        conflicting.regime_source,
    )
    only_tubes = cap.OperatingPressure(
        {"tubes": conflicting.readings["tubes"]}, "tubes", "inlet", "tubes_only", "tag"
    )
    for evidence in [raw] + [
        evaluate_pressure(settings, "E-101", p) for p in [no_selection, only_tubes]
    ]:
        assert (
            evidence["disposition"] == "missing_input"
            and evidence["usable_factor"] is None
        )


@pytest.mark.parametrize(
    ("key", "p", "disposition"),
    [
        ("H-101", 0, "unity"),
        ("H-101", -1, "outside_range"),
        ("H-101", 10, "outside_range"),
        ("H-101", 200, "outside_range"),
        ("P-101A/B", 10, "outside_range"),
        ("E-103", 40, "outside_range"),
        ("E-103", 100, "outside_range"),
        ("E-103", 300, "outside_range"),
        ("E-101", 5, "outside_range"),
        ("E-101", 140, "outside_range"),
        ("E-101", 5.005, "fit_below_one"),
        ("P-101A/B", 10.001, "fit_below_one"),
        ("H-101", 14.44, "fit_below_one"),
        ("H-101", 25, "fitted"),
        ("E-103", 50, "fitted"),
    ],
)
def test_strict_pressure_branches_and_rejected_subunity(settings, key, p, disposition):
    side = {"P-101A/B": "outlet", "H-101": "process_tubes", "E-103": "tubes"}
    measurement = (
        floating_pressure("tubes_only", p)
        if key == "E-101"
        else observed_pressure(side[key], p)
    )
    evidence = evaluate_pressure(settings, key, measurement)
    assert evidence["disposition"] == disposition
    if disposition == "outside_range":
        assert evidence["intervals"] and evidence["raw_factor"] is None
    elif disposition == "fit_below_one":
        assert 0 < evidence["raw_factor"] < 1 and evidence["usable_factor"] is None
        if key == "H-101":
            assert evidence["raw_factor"] == pytest.approx(0.994026, abs=0.000001)


@pytest.mark.parametrize(
    ("p", "d", "raw", "usable"),
    [
        (-0.6, 2, 1.25, 1.25),
        (0, 2, (2 / (2 * (850 - 0.6)) + 0.00315) / 0.0063, 1),
        (
            25,
            2,
            (26 * 2 / (2 * (850 - 0.6 * 26)) + 0.00315) / 0.0063,
            (26 * 2 / (2 * (850 - 0.6 * 26)) + 0.00315) / 0.0063,
        ),
    ],
)
def test_vessel_a2_uses_supported_diameter_with_its_own_floor_and_vacuum(
    settings, p, d, raw, usable
):
    measurement = observed_pressure("vessel", p)
    if p < 0:
        measurement = replace(
            measurement, gauge_reference_kPa_abs=cap.Observation(98, "local barometer")
        )
    record = evaluate_pressure(
        settings, "R-101", measurement, cap.Observation(d, "vessel diameter")
    )
    assert record["raw_factor"] == pytest.approx(raw)
    assert record["usable_factor"] == pytest.approx(usable)
    assert record["diameter_source"] == "vessel diameter"


def test_vessel_with_missing_diameter_or_sentinel_does_not_infer_a_pressure_factor(
    settings,
):
    measured = observed_pressure("vessel", 25)
    for diameter in [None, cap.Observation(2, ""), cap.Observation(-32767, "source")]:
        assert (
            evaluate_pressure(settings, "R-101", measured, diameter)["usable_factor"]
            is None
        )
    for p in [math.nan, math.inf, -32767]:
        assert (
            evaluate_pressure(
                settings,
                "R-101",
                observed_pressure("vessel", p),
                cap.Observation(2, "diameter"),
            )["usable_factor"]
            is None
        )


def test_in_range_restricted_topology_prices_the_motor_separately_without_pressure(
    settings,
):
    group = table("C-101A/B")
    items, sizes, flags = size(
        settings,
        group,
        powers_kW={"C-101A/B": 600},
        compressor_efficiency={"C-101A/B": 0.75},
    )
    record = {}
    total, breakdown, missing = sizing.capex_or_missing(
        settings, items, flags_by_unit=flags, costing_factors=record
    )
    assert sizes["C-101A/B"] == {"fluid_power_kW": 450, "drive_shaft_power_kW": 600}
    assert missing == () and total == pytest.approx(1.18 * 0.00425)
    assert breakdown["C-101A/B"] == pytest.approx(
        {"bare_module": 0.00425, "base_bare_module": 0.00425}
    )
    assert set(record) == {"C-101A/B", "C-101A/B drive"}
    assert all(
        r["disposition"] == "not_applicable" and r["usable_factor"] is None
        for r in record.values()
    )
    assert not sizing.cost_table_gaps(settings, group, scope="cs4")


def test_outside_size_holds_entire_total_and_retains_other_costing_evidence(settings):
    items, sizes, flags = size(
        settings,
        table("C-101A/B", "H-101"),
        powers_kW={"C-101A/B": 599},
        compressor_efficiency={"C-101A/B": 0.75},
        duties_kW={"H-101": 4500},
        physical=cap.PhysicalInputs(
            pressures={"H-101": observed_pressure("process_tubes", 14.44)}
        ),
    )
    record = {}
    total, by_unit, missing = sizing.capex_or_missing(
        settings, items, flags_by_unit=flags, costing_factors=record
    )
    assert (total, by_unit) == (None, None)
    assert any("outside" in reason for reason in missing)
    assert metrics.FLAG_SIZE_BELOW_S_MIN in flags["C-101A/B"]
    assert sizes["H-101"]["duty_kW"] == 4500
    assert record["H-101"]["raw_factor"] == pytest.approx(0.994026, abs=0.000001)
    assert record["C-101A/B drive"]["disposition"] == "not_applicable"


def test_heater_uses_separate_reference_factor_and_actual_pressure_only(settings):
    items, _, _ = size(
        settings,
        table("H-101"),
        duties_kW={"H-101": 5000},
        physical=cap.PhysicalInputs(
            pressures={"H-101": observed_pressure("process_tubes", 50)}
        ),
    )
    record = {}
    total, by_unit, missing = sizing.capex_or_missing(
        settings, items, costing_factors=record
    )
    assert not missing and record["H-101"]["raw_factor"] > 1
    assert by_unit["H-101"]["base_bare_module"] == pytest.approx(0.00215)
    assert total == pytest.approx(1.18 * 0.0028 * record["H-101"]["usable_factor"])


@pytest.mark.parametrize("n", [1, 12, 19, 20, 25])
def test_tray_quantity_applies_to_both_material_conditions(settings, n):
    assignment = cap.purchase(settings, "cs4", "T-101 trays")
    record = evaluate_pressure(settings, "T-101 trays", None)
    factors, gap = cap.module_factors(assignment, record, n)
    fq = (
        10 ** (0.4771 + 0.08516 * math.log10(n) - 0.3473 * (math.log10(n)) ** 2)
        if n < 20
        else 1
    )
    assert not gap and factors == pytest.approx((1.85 * n * fq, n * fq))


def test_conditional_u_and_null_compressed_service(settings):
    coef = "overall_heat_transfer_coefficient"
    assert cap.sizing_value(settings, "cs4", "E-103", coef, correction=0.9)[0] is None
    assert sizing.area_coefficient(settings, "E-103", "LP Steam", scope="cs4")[0] == 285
    assert (
        sizing.area_coefficient(settings, "E-103", "Cooling Water", scope="cs4")[0]
        is None
    )
    assert (
        sizing.area_coefficient(settings, "E-105", "Cooling Water", scope="cs4")[0]
        == 850
    )
    assert (
        sizing.area_coefficient(settings, "E-105", "LP Steam", scope="cs4")[0] is None
    )
    assert cap.sizing_value(settings, "generic", "gas_gas", coef)[0] == 30
    assert cap.sizing_value(settings, "cs4", "compressed_gas_gas", coef)[0] is None


def test_scoped_areas_select_each_purchase_and_use_existing_f(settings):
    items, sizes, _ = size(
        settings,
        table("E-103", "E-105"),
        duties_kW={"E-103": 500, "E-105": 1000},
        utilities={"E-103": "LP Steam", "E-105": "Cooling Water"},
        stream_T_C={
            "Liquid Feed": 60,
            "Column Feed": 100,
            "Benzene Product": 90,
            "Benzene": 60,
        },
    )
    assert all(
        item.spec.equipment_class == "Heat exchangers: Multiple pipe" for item in items
    )
    assert sizes["E-103"]["area_m2"] == pytest.approx(
        500e3 / (285 * sizing.lmtd(60, 100))
    )
    assert sizes["E-105"]["area_m2"] == pytest.approx(
        1000e3 / (850 * sizing.lmtd(50, 30))
    )


def test_half_fill_requires_supported_inventory_and_vapour_capacity(settings):
    flow = cap.SeparatorFlow(
        cap.Observation(60, "scaled liquid outlet m3/h"),
        "holdup_min_reflux",
        "synthetic site-specific holdup assignment",
        "vapour capacity checked for this point",
    )
    invalid = cap.SeparatorFlow(
        flow.liquid_m3_h, flow.holdup_setting, flow.holdup_source, ""
    )
    physical = cap.PhysicalInputs(
        separators={"V-101": flow, "V-102": flow, "V-103": invalid}
    )
    _, sizes, flags = size(
        settings, table("V-101", "V-102", "V-103"), physical=physical
    )
    assert sizes["V-102"]["volume_m3"] == pytest.approx(10)
    assert sizes["V-101"]["volume_m3"] is None and sizes["V-103"]["volume_m3"] is None
    assert any("capacity" in flag for flag in flags["V-103"])


def test_column_purchases_use_two_distinct_floating_head_duties(settings):
    reads = cap.PhysicalInputs(
        diameters_m={"T-101": cap.Observation(1.25, "synthetic supported diameter")},
        exchanger_ends_C={
            "T-101/cond": (
                cap.Observation(100, "process vapour"),
                cap.Observation(80, "condensate"),
            )
        },
        pressures={
            "T-101": observed_pressure("vessel", 2),
            "T-101/cond": floating_pressure(),
            "T-101/reb": floating_pressure(),
        },
    )
    items, sizes, flags = size(
        settings,
        table("T-101"),
        columns={"T-101": (25, True)},
        physical=reads,
        stream_T_C={"Column Bottoms": 140},
        duties_kW={"T-101/cond": 500, "T-101/reb": 500},
        utilities={"T-101/cond": "Cooling Water", "T-101/reb": "MP Steam"},
    )
    assert {
        i.spec.key
        for i in items
        if i.spec.equipment_class == "Heat exchangers: Floating head"
    } == {"T-101/cond", "T-101/reb"}
    record = {}
    total, detail, missing = sizing.capex_or_missing(
        settings, items, flags_by_unit=flags, costing_factors=record
    )
    assert not missing and total > 0 and set(detail) == {"T-101"}
    assert sizes["T-101"]["diameter_m"] == 1.25
    assert record["T-101 trays"]["disposition"] == "not_applicable"


def test_missing_item_never_falls_back_to_a_class_or_another_material(settings):
    settings["capex_inputs"]["items"] = [
        r for r in settings["capex_inputs"]["items"] if r["item"] != "R-101"
    ]
    group = table("R-101")
    assert sizing.cost_table_gaps(settings, group, scope="cs4") == (
        "capex_inputs.items.cs4.R-101",
    )
    items, _, _ = size(
        settings, group, bed_volumes_m3={"a": 2, "b": 3}, beds={"R-101": ["a", "b"]}
    )
    evidence = {}
    assert sizing.capex_or_missing(settings, items, costing_factors=evidence)[:2] == (
        None,
        None,
    )
    assert evidence["R-101"]["disposition"] == "missing_input"


def test_full_cs4_without_physical_data_remains_incomplete(settings):
    items, _, _ = size(settings, sizing.CS4_COST_TABLE)
    evidence = {}
    total, detail, missing = sizing.capex_or_missing(
        settings, items, costing_factors=evidence
    )
    assert (total, detail) == (None, None) and missing
    assert set(evidence) == {item.spec.key for item in items}
    assert evidence["H-101"]["disposition"] == "missing_input"
    assert evidence["C-101A/B"]["disposition"] == "not_applicable"


def test_no_scope_or_unrelated_study_keeps_historical_behavior_for_lookalike_equipment(
    settings,
):
    legacy = deepcopy(settings)
    legacy.pop("capex_inputs")
    group = table("C-101A/B")
    kwargs = {
        "powers_kW": {"C-101A/B": 600},
        "compressor_efficiency": {"C-101A/B": 0.75},
    }
    expected = size(legacy, group, scope=None, **kwargs)
    for scope in (None, "another_plant"):
        items, sizes, flags = size(settings, group, scope=scope, **kwargs)
        assert (items, sizes, flags) == expected
        record = {}
        assert sizing.capex_or_missing(
            settings, items, costing_factors=record
        ) == sizing.capex_or_missing(legacy, expected[0])
        assert not record


def test_joint_actual_and_baseline_required_even_for_pressureless_purchase(settings):
    cap.purchase(settings, "cs4", "C-101A/B drive")["F_BM0"] = None
    assert sizing.cost_table_gaps(settings, table("C-101A/B"), scope="cs4") == (
        "capex_inputs.items.cs4.C-101A/B drive.F_BM0",
    )
    items, _, _ = size(
        settings,
        table("C-101A/B"),
        powers_kW={"C-101A/B": 600},
        compressor_efficiency={"C-101A/B": 0.75},
    )
    evidence = {}
    assert sizing.capex_or_missing(settings, items, costing_factors=evidence)[:2] == (
        None,
        None,
    )
    assert evidence["C-101A/B drive"]["disposition"] == "not_applicable"


def test_purchase_class_change_after_sizing_withholds_total(settings):
    items, _, _ = size(
        settings,
        table("C-101A/B"),
        powers_kW={"C-101A/B": 600},
        compressor_efficiency={"C-101A/B": 0.75},
    )
    cap.purchase(settings, "cs4", "C-101A/B drive")["equipment_class"] = items[
        0
    ].spec.equipment_class
    total, by_unit, reasons = sizing.capex_or_missing(settings, items)
    assert (total, by_unit) == (None, None)
    assert any("class changed since sizing" in why for why in reasons)


def test_wrong_unit_or_size_kind_cannot_claim_another_cs4_purchase(settings):
    spec = sizing.CS4_COST_TABLE["H-101"][0]
    group = {"C-101A/B": (spec,)}
    expected = ("capex_inputs.items.cs4.H-101",)
    assert sizing.cost_table_gaps(settings, group, scope="cs4") == expected
    items, _, flags = size(settings, group, duties_kW={"H-101": 5000})
    total, by_unit, reasons = sizing.capex_or_missing(settings, items)
    assert (total, by_unit) == (None, None) and reasons
    assert items[0].size is None
    assert any("authenticated cs4" in t for t in flags["C-101A/B"])


def test_column_duty_mapping_requires_the_matching_utility(settings):
    assert (
        sizing.area_coefficient(settings, "T-101/cond", "MP Steam", scope="cs4")[0]
        is None
    )
    assert (
        sizing.area_coefficient(settings, "T-101/reb", "Cooling Water", scope="cs4")[0]
        is None
    )


def test_reboiler_records_an_isothermal_bottoms_assumption_for_the_same_measurement(
    settings,
):
    bottoms = cap.Observation(140, "bound column bottoms stream")
    _, sizes, flags = size(
        settings,
        table("T-101"),
        duties_kW={"T-101/reb": 500},
        utilities={"T-101/reb": "MP Steam"},
        physical=cap.PhysicalInputs(exchanger_ends_C={"T-101/reb": (bottoms, bottoms)}),
    )
    assert sizes["T-101"]["reb_area_m2"] > 0
    assert any("isothermal at the column bottoms" in t for t in flags["T-101"])


def test_governing_scalar_needs_a_selection_source_and_a_pressure_term(settings):
    reading = {"vessel": cap.Observation(5, "measured")}
    no_source = cap.OperatingPressure(reading, "vessel", "")
    partial = evaluate_pressure(
        settings, "V-102", no_source, cap.Observation(2, "sized")
    )
    assert (
        partial["governing_pressure_barg"] is None and partial["usable_factor"] is None
    )
    assert partial["side_readings"]["vessel"]["operating_barg"] == 5
    irrelevant = evaluate_pressure(
        settings, "C-101A/B", cap.OperatingPressure(reading, "vessel", "source")
    )
    assert (
        irrelevant["disposition"] == "not_applicable"
        and irrelevant["governing_side"] is None
    )
    assert irrelevant["governing_pressure_barg"] is None


@pytest.mark.parametrize(
    ("gauge", "absolute", "reference", "expected"),
    [
        (-25, None, None, "missing_input"),
        (-25, None, 98, "outside_range"),
        (-0.5, -0.1, None, "outside_range"),
        (-0.75, None, 98, "vessel_vacuum"),
        (-0.75, 23, None, "missing_input"),
        (-25, 25, None, "missing_input"),
        (-0.75, 23, 98, "vessel_vacuum"),
        (-0.75, 20, 98, "missing_input"),
        (-1.01, 0, 101, "vessel_vacuum"),
        (-1, None, 98, "outside_range"),
        (-0.98, None, 98, "vessel_vacuum"),
        (-0.9008, 0, 90.08, "vessel_vacuum"),
        (math.nextafter(-0.9008, -math.inf), 0, 90.08, "outside_range"),
        (-0.75, None, None, "missing_input"),
        (0, 0, None, "outside_range"),
        (25, 2500, None, "outside_range"),
        (0, 100, None, "vessel_a2"),
        (25, 2600, None, "vessel_a2"),
        (1, -100, None, "outside_range"),
        (1, 5, None, "outside_range"),
        (1, None, 0, "missing_input"),
    ],
)
def test_physical_vessel_pressure_controls_cost_without_assuming_atmosphere(
    settings, gauge, absolute, reference, expected
):
    read = cap.Observation(
        gauge,
        "vessel pressure point",
        absolute,
        None if absolute is None else "kPa absolute",
    )
    pressure = cap.OperatingPressure(
        {"vessel": read},
        "vessel",
        "vessel operating point",
        gauge_reference_kPa_abs=(
            None if reference is None else cap.Observation(reference, "site barometer")
        ),
    )
    physical = cap.PhysicalInputs(
        pressures={"R-101": pressure},
        diameters_m={"R-101": cap.Observation(2, "vessel diameter")},
    )
    items, sizes, flags = size(
        settings,
        table("R-101"),
        physical=physical,
        beds={"R-101": ["bed"]},
        bed_volumes_m3={"bed": 1.5},
    )
    evidence = {}
    total, by_unit, gaps = sizing.capex_or_missing(
        settings,
        items,
        flags_by_unit=flags,
        costing_factors=evidence,
    )
    record = evidence["R-101"]
    assert sizes["R-101"]["volume_m3"] == 1.5
    assert record["disposition"] == expected
    assert record["side_readings"]["vessel"]["operating_barg"] == gauge
    if absolute is not None:
        assert record["side_readings"]["vessel"]["raw_value"] == absolute
    if reference is not None:
        assert record["gauge_reference_kPa_abs"] == reference
        assert record["gauge_reference_source"] == "site barometer"
    if expected in ("vessel_vacuum", "vessel_a2"):
        if expected == "vessel_vacuum":
            assert record["raw_factor"] == record["usable_factor"] == 1.25
        else:
            assert record["usable_factor"] == max(1, record["raw_factor"])
        assert total > 0 and by_unit["R-101"] and not gaps
    else:
        assert record["raw_factor"] is record["usable_factor"] is None
        assert total is by_unit is None and gaps and record["reason"]


@pytest.mark.parametrize(
    ("shell", "reference", "expected"),
    [
        (cap.Observation(-25, "shell gauge"), None, "missing_input"),
        (cap.Observation(5, "shell gauge", -1, "kPa absolute"), None, "outside_range"),
        (cap.Observation(-0.75, "shell gauge", 25, "kPa absolute"), 100, "fitted"),
        (cap.Observation(42, "shell gauge"), None, "fitted"),
    ],
)
def test_floating_head_requires_physical_pressure_on_the_non_governing_side(
    settings, shell, reference, expected
):
    pressure = floating_pressure()
    pressure = replace(
        pressure,
        readings={**pressure.readings, "shell": shell},
        gauge_reference_kPa_abs=(
            None if reference is None else cap.Observation(reference, "local barometer")
        ),
    )
    items, sizes, flags = size(
        settings,
        table("E-101"),
        duties_kW={"E-101": 500},
        utilities={"E-101": "LP Steam"},
        stream_T_C={"Mixer outlet to E-101": 60, "Preheated Feed": 100},
        physical=cap.PhysicalInputs(pressures={"E-101": pressure}),
    )
    record = {}
    total, by_unit, gaps = sizing.capex_or_missing(
        settings,
        items,
        flags_by_unit=flags,
        costing_factors=record,
    )
    measured = record["E-101"]
    assert 10 <= sizes["E-101"]["area_m2"] <= 1000
    assert measured["disposition"] == expected
    assert measured["side_readings"]["shell"]["operating_barg"] == shell.value
    assert measured["governing_side"] == "tubes"
    assert measured["governing_pressure_barg"] == 50
    if expected == "fitted":
        assert measured["usable_factor"] == pytest.approx(1.21200474604)
        assert total > 0 and by_unit["E-101"] and not gaps
    else:
        assert measured["usable_factor"] is None
        assert total is by_unit is None and gaps and "shell" in measured["reason"]


@pytest.mark.parametrize(
    ("item", "inlet", "outlet", "available"),
    [
        ("E-103", 60, 100, True),
        ("E-103", 100, 60, False),
        ("E-103", 80, 80, False),
        ("E-105", 90, 60, True),
        ("E-105", 60, 90, False),
        ("E-105", 70, 70, False),
    ],
)
@pytest.mark.parametrize("bound_ends", [False, True])
def test_sensible_service_requires_its_process_temperature_direction_for_cost(
    settings, item, inlet, outlet, available, bound_ends
):
    ends = sizing.CS4_EXCHANGER_STREAMS[item]
    temperatures = dict(zip(ends, (inlet, outlet), strict=True))
    physical = cap.PhysicalInputs(
        pressures={item: observed_pressure("tubes", 2)},
        exchanger_ends_C={
            item: (cap.Observation(inlet, ends[0]), cap.Observation(outlet, ends[1]))
        }
        if bound_ends
        else {},
    )
    items, sizes, flags = size(
        settings,
        table(item),
        duties_kW={item: 500 if item == "E-103" else -1000},
        utilities={item: "LP Steam" if item == "E-103" else "Cooling Water"},
        stream_T_C={} if bound_ends else temperatures,
        physical=physical,
    )
    pressure = {}
    total, by_unit, gaps = sizing.capex_or_missing(
        settings,
        items,
        flags_by_unit=flags,
        costing_factors=pressure,
    )
    assert pressure[item]["usable_factor"] == 1
    if available:
        assert 10 <= sizes[item]["area_m2"] <= 100
        assert total > 0 and by_unit[item] and not gaps
    else:
        assert sizes[item]["area_m2"] is total is by_unit is None
        assert gaps
        assert any(
            f"inlet {inlet} to outlet {outlet} °C" in reason for reason in flags[item]
        )


@pytest.mark.parametrize(
    ("unit", "raw"),
    [
        ("Pa absolute", 23000),
        ("kPa absolute", 23),
        ("MPa absolute", 0.023),
        ("bar absolute", 0.23),
    ],
)
def test_supported_absolute_unit_is_preserved_and_matches_the_pressure_reference(
    settings, unit, raw
):
    pressure = cap.OperatingPressure(
        {"vessel": cap.Observation(-0.75, "vessel tap", raw, unit)},
        "vessel",
        "bound operating point",
        gauge_reference_kPa_abs=cap.Observation(98, "local reference"),
    )
    record = evaluate_pressure(
        settings, "V-102", pressure, cap.Observation(2, "diameter")
    )
    assert record["usable_factor"] == 1.25
    assert record["side_readings"]["vessel"]["raw_unit"] == unit
    assert record["side_readings"]["vessel"]["raw_value"] == raw


@pytest.mark.parametrize(
    ("raw", "expected"), [(-1, "outside_range"), (50, "missing_input")]
)
def test_unknown_absolute_unit_does_not_hide_physical_or_conversion_gap(
    settings, raw, expected
):
    pressure = cap.OperatingPressure(
        {"vessel": cap.Observation(1, "vessel tap", raw, "psi absolute")},
        "vessel",
        "bound operating point",
    )
    record = evaluate_pressure(
        settings, "V-102", pressure, cap.Observation(2, "diameter")
    )
    assert record["disposition"] == expected and record["usable_factor"] is None
    assert record["side_readings"]["vessel"]["raw_value"] == raw


@pytest.mark.parametrize(
    ("reference_kPa", "reference_raw", "raw_unit", "expected"),
    [
        (100, -100, "kPa absolute", "outside_range"),
        (None, 100000, "Pa absolute", "missing_input"),
        (100, 100000, "Pa absolute", "vessel_vacuum"),
        (100, 1.0, "bar absolute", "vessel_vacuum"),
        (100, 99, "kPa absolute", "missing_input"),
        (100, 0, "kPa absolute", "outside_range"),
        (100, 14.5, "psi absolute", "missing_input"),
        (100, 100000, None, "missing_input"),
        (100, None, "kPa absolute", "missing_input"),
    ],
)
def test_vessel_datum_checks_and_preserves_every_supplied_representation(
    settings, reference_kPa, reference_raw, raw_unit, expected
):
    ref = cap.Observation(reference_kPa, "barometer", reference_raw, raw_unit)
    pressure = replace(observed_pressure("vessel", -1.0), gauge_reference_kPa_abs=ref)
    items, sizes, flags = size(
        settings,
        table("R-101"),
        physical=cap.PhysicalInputs(
            pressures={"R-101": pressure},
            diameters_m={"R-101": cap.Observation(2, "diameter")},
        ),
        beds={"R-101": ["bed"]},
        bed_volumes_m3={"bed": 1.5},
    )
    evidence = {}
    total, by_unit, gaps = sizing.capex_or_missing(
        settings, items, flags_by_unit=flags, costing_factors=evidence
    )
    record = evidence["R-101"]
    assert sizes["R-101"]["volume_m3"] == 1.5
    assert record["disposition"] == expected
    assert record["gauge_reference_kPa_abs"] == reference_kPa
    assert record["gauge_reference_source"] == "barometer"
    assert record["gauge_reference_raw_value"] == reference_raw
    assert record["gauge_reference_raw_unit"] == raw_unit
    if expected == "vessel_vacuum":
        assert record["raw_factor"] == record["usable_factor"] == 1.25
        assert total > 0 and by_unit["R-101"] and not gaps
    else:
        assert record["raw_factor"] is record["usable_factor"] is None
        assert total is by_unit is None and gaps
