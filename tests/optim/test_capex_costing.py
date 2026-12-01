"""Standalone E2 checks using synthetic point reads and the selected cs4 cost forms."""

from __future__ import annotations

import json
import math
from copy import deepcopy
from dataclasses import replace
from itertools import combinations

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


@pytest.fixture
def study_costs(settings):
    """Synthetic full-study binding; native measurements are at the reference feed."""
    settings["sizing"]["vessel_L_over_D"] = scalar(3, "-")
    rows = settings["capex_inputs"]["sizing"]
    for row in rows:
        if row["item_or_service"] == "V-101":
            row["value"] = 0.5
    for tag, name, value, unit in [
        ("V-101", "liquid_holdup_time", 30, "min"),
        ("V-103", "liquid_holdup_time", 5, "min"),
        ("R-101", "reference_shell_diameter", 2.3, "m"),
        ("R-101", "overall_to_bed_length_ratio", 1.42, "-"),
    ]:
        rows.append(
            dict(
                scope="cs4", item_or_service=tag, quantity=name, value=value, unit=unit
            )
        )
    point = cap.CostPoint("fixture search", "fixture run", 4, "recovered")
    ports = {}
    for item, port, name, phase, pressure in [
        ("V-101", "LiquidProduct", "Drum Liquid", "liquid", 190),
        ("V-101", "VapourProduct", "V-101 Vent", "vapour", 190),
        ("V-103", "LiquidProduct", "Liquid Feed", "liquid", 280),
        ("V-103", "VapourProduct", "Flash Gas", "vapour", 280),
        ("R-101", "first_bed_inlet", "Heated Feed", "bulk", 2500),
    ]:
        readings = {
            "pressure_kPa_abs": cap.Observation(
                pressure, "native P", pressure, "kPa absolute"
            )
        }
        if phase in ("liquid", "vapour"):
            density = 800 if phase == "liquid" else 2
            readings["volume_m3_h"] = cap.Observation(20, "native phase Q", 10, "m3/h")
            readings["mass_density_kg_m3"] = cap.Observation(
                density, "native rho", density, "kg/m3"
            )
        ports[item, port] = cap.StudyPort(
            point, item, port, name, phase, "fixture D0/D1 port", readings
        )
    capacity = cap.VapourCapacity(
        point,
        "verified fixture internals",
        "vertical",
        cap.Observation(0.03, "qualified K"),
        cap.Observation(0.75, "qualified operating envelope"),
        cap.Observation(0.9, "free area"),
        None,
        True,
        "matched candidate clearance",
        "no lower bound for this fixture service",
    )
    read = cap.Observation(2.3, "fixed reference-feed D1 diameter")
    study = cap.FullStudyInputs(point, 2, ports, capacity, {"bed1": read, "bed2": read})
    return settings, study


def study_price(study_costs, *tags, physical=None, volumes=(18, 12)):
    settings, study = study_costs
    items, sizes, flags = size(
        settings,
        table(*tags),
        scope="cs4_full_study",
        physical=physical or cap.PhysicalInputs(full_study=study),
        beds={"R-101": ("bed1", "bed2")},
        bed_volumes_m3=dict(zip(("bed1", "bed2"), volumes, strict=True)),
    )
    factors = {}
    total, parts, gaps = sizing.capex_or_missing(
        settings, items, flags_by_unit=flags, costing_factors=factors
    )
    return sizes, factors, total, parts, gaps


def test_study_feed_drum_uses_target_liquid_once_and_both_actual_pressures(study_costs):
    sizes, factors, total, _, gaps = study_price(study_costs, "V-101")
    drum = sizes["V-101"]
    assert drum["volume_m3"] == 20
    assert drum["length_m"] == pytest.approx(3 * drum["diameter_m"])
    assert drum["attained_holdup_min"] == 30
    assert (
        drum["ports"]["LiquidProduct"]["observations"]["volume_m3_h"]["raw_value"] == 10
    )
    assert factors["V-101"]["governing_pressure_barg"] == pytest.approx(
        (190 - 101.325) / 100
    )
    assert set(factors["V-101"]["side_readings"]) == {
        "LiquidProduct",
        "VapourProduct",
        "vessel",
    }
    assert total > 0 and not gaps


@pytest.mark.parametrize(
    "changes",
    [
        {"stream": "Drum Liquid"},
        {"port": "LiquidProduct"},
        {"item": "V-103"},
        {"phase": "liquid"},
        {"binding_source": ""},
        {"point": cap.CostPoint("fixture search", "fixture run", 4, "old")},
        {"point": cap.CostPoint("other", "fixture run", 4, "recovered")},
        {"point": cap.CostPoint("fixture search", "fixture run", True, "recovered")},
        {
            "readings": {
                "pressure_kPa_abs": cap.Observation(
                    191, "other pressure", 191, "kPa absolute"
                )
            }
        },
        {
            "readings": {
                "pressure_kPa_abs": cap.Observation(
                    190, "wrong unit", 190, "Pa absolute"
                )
            }
        },
        {
            "readings": {
                "pressure_kPa_abs": cap.Observation(
                    -32767, "unknown", -32767, "kPa absolute"
                )
            }
        },
        {
            "readings": {
                "pressure_kPa_abs": cap.Observation(
                    float("nan"), "unknown", 190, "kPa absolute"
                )
            }
        },
    ],
)
def test_study_crossed_missing_or_disagreeing_vent_cannot_price_drum(
    study_costs, changes
):
    _, study = study_costs
    key = ("V-101", "VapourProduct")
    study.ports[key] = replace(study.ports[key], **changes)
    fake = cap.PhysicalInputs(
        pressures={"V-101": observed_pressure("vessel", 2)}, full_study=study
    )
    _, evidence, total, _, gaps = study_price(study_costs, "V-101", physical=fake)
    assert total is None and gaps
    assert evidence["V-101"]["usable_factor"] is None


def test_study_can_use_independently_qualified_direct_drum_read(study_costs):
    _, study = study_costs
    del study.ports["V-101", "VapourProduct"]
    study.ports["V-101", "direct_vessel"] = cap.StudyPort(
        study.point,
        "V-101",
        "direct_vessel",
        "",
        "vessel",
        "qualified native tank operating measurement",
        {
            "pressure_kPa_abs": cap.Observation(
                191, "direct member", 191, "kPa absolute"
            )
        },
    )
    _, factors, total, _, _ = study_price(study_costs, "V-101")
    assert total > 0
    assert factors["V-101"]["side_readings"]["vessel"]["raw_value"] == 191


@pytest.mark.parametrize("is_mass", [True, False])
def test_study_target_phase_rate_from_matched_density(study_costs, is_mass):
    _, study = study_costs
    readings = study.ports["V-101", "LiquidProduct"].readings
    del readings["volume_m3_h"]
    if is_mass:
        readings["mass_kg_h"] = cap.Observation(
            16000, "native liquid mass", 8000, "kg/h"
        )
    else:
        readings["molar_kmol_h"] = cap.Observation(
            220, "native liquid molar flow", 110, "kgmole/h"
        )
        readings["molar_density_kmol_m3"] = cap.Observation(
            11, "native liquid molar density", 11, "kmol/m3"
        )
    assert study_price(study_costs, "V-101")[0]["V-101"]["volume_m3"] == 20


@pytest.mark.parametrize(
    "source",
    [
        cap.Observation(10, "has not been scaled", 10, "m3/h"),
        cap.Observation(40, "scaled twice", 10, "m3/h"),
        cap.Observation(20, "standard gas volume", 10, "std m3/h"),
        cap.Observation(20, "no raw provenance"),
        cap.Observation(20, "", 10, "m3/h"),
        cap.Observation(True, "Boolean", 0.5, "m3/h"),
    ],
)
def test_study_rejects_inconsistent_phase_flow_basis(study_costs, source):
    _, study = study_costs
    study.ports["V-101", "LiquidProduct"].readings["volume_m3_h"] = source
    sizes, _, total, _, _ = study_price(study_costs, "V-101")
    assert sizes["V-101"]["volume_m3"] is None and total is None


@pytest.mark.parametrize("gas_flow", [20, 20000])
def test_study_flash_drum_uses_governing_diameter_and_keeps_ld(study_costs, gas_flow):
    _, study = study_costs
    gas = study.ports["V-103", "VapourProduct"]
    gas.readings["volume_m3_h"] = cap.Observation(
        gas_flow, "native gas flow", gas_flow / 2, "m3/h"
    )
    sizes, _, total, _, gaps = study_price(study_costs, "V-103")
    drum = sizes["V-103"]
    dl = (4 * (20 * 5 / (60 * 0.5)) / (math.pi * 3)) ** (1 / 3)
    dg = math.sqrt(4 * gas_flow / (3600 * math.pi * 0.9 * 0.75 * 0.03 * math.sqrt(399)))
    assert drum["liquid_min_diameter_m"] == pytest.approx(dl)
    assert drum["vapour_min_diameter_m"] == pytest.approx(dg)
    assert drum["available_vapour_area_m2"] == pytest.approx(
        0.9 * math.pi * max(dl, dg) ** 2 / 4
    )
    assert drum["diameter_m"] == max(dl, dg) or drum["diameter_m"] == pytest.approx(
        max(dl, dg)
    )
    assert drum["length_m"] == 3 * drum["diameter_m"]
    assert drum["volume_m3"] == pytest.approx(
        math.pi * drum["diameter_m"] ** 2 / 4 * drum["length_m"]
    )
    assert drum["attained_holdup_min"] == pytest.approx(
        60 * 0.5 * drum["volume_m3"] / 20
    )
    assert total > 0 and not gaps


@pytest.mark.parametrize(
    "changes",
    [
        {"orientation": "horizontal"},
        {"internals": ""},
        {"disengagement_verified": False},
        {"k_m_s": cap.Observation(0.03, "")},
        {"k_m_s": cap.Observation(0.03, "wrong velocity unit", 0.03, "ft/s")},
        {"k_m_s": None},
        {"free_area_fraction": cap.Observation(0, "no area")},
        {"turndown_not_applicable_source": None},
        {
            "turndown_not_applicable_source": None,
            "minimum_loading_fraction": cap.Observation(0.3, "minimum velocity"),
        },
        {"minimum_loading_fraction": cap.Observation(0, "contradictory minimum")},
    ],
)
def test_study_flash_requires_applicable_capacity_and_turndown(study_costs, changes):
    settings, study = study_costs
    study = replace(study, v103_capacity=replace(study.v103_capacity, **changes))
    sizes, _, total, _, _ = study_price((settings, study), "V-103")
    assert sizes["V-103"]["volume_m3"] is None and total is None


def test_study_reactor_reprices_allowance_beside_a_null_plant_total(study_costs):
    settings, study = study_costs
    for row in settings["correlations"]:
        if row["equipment_class"] == "Pressure vessels: Vertical":
            row.update(K1=3.4974, K2=0.4485, K3=0.1074)
    settings["economics"]["cepci_target"]["value"] = 800.2
    archived_scale = 1.52302311124
    reactor = replace(study, scale_factor=archived_scale)
    sizes, evidence, total, parts, _ = study_price(
        (settings, reactor), "R-101", "C-101A/B", volumes=(47.27170, 18.92878)
    )
    assert total is None and parts is None
    assert sizes["R-101"]["diameter_m"] == pytest.approx(
        2.3 * math.sqrt(archived_scale)
    )
    assert evidence["R-101"]["governing_pressure_barg"] == pytest.approx(23.98675)
    bases = evidence["R-101"]["volume_bases"]
    assert bases["nominal"]["bare_module_MUSD"] == pytest.approx(4.06511, abs=1e-5)
    assert bases["overall_length_allowance"]["bare_module_MUSD"] == pytest.approx(
        5.48817, abs=1e-5
    )
    assert bases["nominal"]["total_module_contribution_MUSD"] == pytest.approx(
        4.79683, abs=1e-5
    )
    assert bases["nominal"]["incremental_contingency_and_fees_MUSD"] == pytest.approx(
        0.73172, abs=1e-5
    )
    assert "packed-bed" in bases["model_limitation"]
    assert bases["costing_gap"] == "costing_gap:R-101:shell_allowance"


def test_study_turton_drum_geometry_is_reproduced_only_with_independent_fixture_pressure(
    study_costs,
):
    settings, study = study_costs
    study = replace(study, scale_factor=1)
    for tag, raw in [("V-101", 13300 / 870), ("V-103", 11500 / 850)]:
        study.ports[tag, "LiquidProduct"].readings["volume_m3_h"] = cap.Observation(
            raw, "reference approximation", raw, "m3/h"
        )
    for port, density in [("LiquidProduct", 850), ("VapourProduct", 1.866)]:
        study.ports["V-103", port].readings["mass_density_kg_m3"] = cap.Observation(
            density, "reference approximation", density, "kg/m3"
        )
    study.ports["V-103", "VapourProduct"].readings["volume_m3_h"] = cap.Observation(
        37.512, "reference approximation", 37.512, "m3/h"
    )
    sizes, _, _, _, gaps = study_price((settings, study), "V-101", "V-103")
    assert not gaps
    for tag, length, diameter in [("V-101", 5.595, 1.865), ("V-103", 2.956, 0.985)]:
        assert sizes[tag]["length_m"] == pytest.approx(length, abs=0.0005)
        assert sizes[tag]["diameter_m"] == pytest.approx(diameter, abs=0.0005)
    # Turton's S17 (2.8 bar) and S18 (2.9 bar) cannot establish the study vessel pressure.
    study.ports["V-103", "LiquidProduct"].readings["pressure_kPa_abs"] = (
        cap.Observation(290, "S18", 290, "kPa absolute")
    )
    assert study_price((settings, study), "V-103")[2] is None


def test_study_unknown_direct_rate_can_use_separate_verified_phase_mass(study_costs):
    _, study = study_costs
    reads = study.ports["V-101", "LiquidProduct"].readings
    reads["volume_m3_h"] = cap.Observation(None, "unavailable", None, "m3/h")
    reads["mass_kg_h"] = cap.Observation(16000, "phase mass", 8000, "kg/h")
    partial = replace(study, v103_capacity=None)
    sizes, _, total, _, _ = study_price((study_costs[0], partial), "V-101")
    assert sizes["V-101"]["volume_m3"] == 20 and total > 0


def _phase_qty(value, unit, *, extensive=False):
    target = 2 * value if extensive else value
    return cap.Observation(target, f"same-phase native {unit}", value, unit)


@pytest.mark.parametrize("molecular_weight_source", ["phase_mw", "paired_flows"])
def test_flash_mass_density_from_same_phase_matches_direct_density(
    study_costs, molecular_weight_source
):
    _, study = study_costs
    expected, _, direct_price, _, _ = study_price(study_costs, "V-103")
    for port, molar_rho, mw in [
        ("LiquidProduct", 10.0, 80.0),
        ("VapourProduct", 0.1, 20.0),
    ]:
        reads = study.ports["V-103", port].readings
        del reads["mass_density_kg_m3"], reads["volume_m3_h"]
        reads["molar_kmol_h"] = _phase_qty(10 * molar_rho, "kgmole/h", extensive=True)
        reads["molar_density_kmol_m3"] = _phase_qty(molar_rho, "kgmole/m3")
        if molecular_weight_source == "phase_mw":
            reads["molecular_weight_kg_kmol"] = _phase_qty(mw, "kg/kmol")
        else:
            reads["mass_kg_h"] = _phase_qty(10 * molar_rho * mw, "kg/h", extensive=True)
    sizes, _, price, _, missing = study_price(study_costs, "V-103")
    assert not missing and price == direct_price
    vessel = sizes["V-103"]
    assert vessel["liquid_density_kg_m3"] == 800
    assert vessel["gas_density_kg_m3"] == 2
    assert vessel["volume_m3"] == expected["V-103"]["volume_m3"]
    assert vessel["volume_m3"] == pytest.approx(3.3333333333333335)
    assert "molar_density" in vessel["gas_density_basis"]


def test_zero_mass_molar_pair_cannot_establish_phase_mw(study_costs):
    _, study = study_costs
    gas = study.ports["V-103", "VapourProduct"].readings
    del gas["mass_density_kg_m3"], gas["volume_m3_h"]
    gas["molar_kmol_h"] = _phase_qty(0, "kgmole/h", extensive=True)
    gas["mass_kg_h"] = _phase_qty(0, "kg/h", extensive=True)
    gas["molar_density_kmol_m3"] = _phase_qty(0.1, "kgmole/m3")
    assert study_price(study_costs, "V-103")[2] is None
    gas["molecular_weight_kg_kmol"] = _phase_qty(20, "kg/kgmole")
    assert study_price(study_costs, "V-103")[2] is not None


@pytest.mark.parametrize("flow", [3500, 3501])
def test_gas_governing_diameter_accepts_inclusive_operating_minimum(study_costs, flow):
    settings, study = study_costs
    capacity = replace(
        study.v103_capacity,
        minimum_loading_fraction=cap.Observation(0.75, "applicable lower limit"),
        turndown_not_applicable_source=None,
    )
    gas = study.ports["V-103", "VapourProduct"].readings
    gas["volume_m3_h"] = _phase_qty(flow / 2, "m3/h", extensive=True)
    sizes, _, price, _, missing = study_price(
        (settings, replace(study, v103_capacity=capacity)), "V-103"
    )
    assert price is not None and not missing
    assert sizes["V-103"]["loading_fraction"] == 0.75
    assert sizes["V-103"]["reconstructed_loading_fraction"] == pytest.approx(0.75)


@pytest.mark.parametrize(
    ("direct", "molar", "contradiction"),
    [
        ((20, 10), None, "mass_kg_h"),
        ((30, 10), None, "volume_m3_h"),
        (None, 40, "molar_kmol_h"),
    ],
)
def test_phase_rate_conflicts_withhold_the_purchase_and_keep_all_evidence(
    study_costs, direct, molar, contradiction
):
    _, study = study_costs
    reads = study.ports["V-101", "LiquidProduct"].readings
    if direct:
        reads["volume_m3_h"] = cap.Observation(
            direct[0], "observed volume", direct[1], "m3/h"
        )
    else:
        del reads["volume_m3_h"]
    reads["mass_kg_h"] = _phase_qty(4000, "kg/h", extensive=True)
    if molar:
        reads["molar_kmol_h"] = _phase_qty(molar, "kmol/h", extensive=True)
        reads["molar_density_kmol_m3"] = _phase_qty(4, "kmol/m3")
    sizes, _, price, _, missing = study_price(study_costs, "V-101")
    assert price is None and missing
    vessel = sizes["V-101"]
    assert vessel["volume_m3"] is None
    assert contradiction in str(vessel["liquid_phase_evidence"]["conflicts"])
    assert vessel["scale_factor"] == study.scale_factor
    assert vessel["ports"]["LiquidProduct"]["point"]["eval_id"] == study.point.eval_id
    assert (
        vessel["ports"]["LiquidProduct"]["observations"]["mass_kg_h"]["raw_value"]
        == 4000
    )


def test_equivalent_phase_representations_allow_calculation_roundoff(study_costs):
    _, study = study_costs
    reads = study.ports["V-101", "LiquidProduct"].readings
    reads["mass_density_kg_m3"] = _phase_qty(800.002, "kg/m3")
    reads["mass_kg_h"] = _phase_qty(8000.02, "kg/h", extensive=True)
    assert reads["mass_kg_h"].value / reads["mass_density_kg_m3"].value != 20.0
    assert study_price(study_costs, "V-101")[2] is not None


def test_independent_one_step_difference_needs_evidence_beyond_a_numeric_band(
    study_costs,
):
    _, study = study_costs
    reads = study.ports["V-101", "LiquidProduct"].readings
    reads["volume_m3_h"] = _phase_qty(
        math.nextafter(10.0, math.inf), "m3/h", extensive=True
    )
    reads["mass_kg_h"] = _phase_qty(8000, "kg/h", extensive=True)
    sizes, _, price, _, missing = study_price(study_costs, "V-101")
    assert price is None and missing
    assert sizes["V-101"]["liquid_phase_evidence"]["conflicts"]


def test_phase_density_conflict_retains_measured_and_calculated_values(study_costs):
    _, study = study_costs
    reads = study.ports["V-103", "LiquidProduct"].readings
    reads["molar_density_kmol_m3"] = _phase_qty(10, "kmol/m3")
    reads["molecular_weight_kg_kmol"] = _phase_qty(40, "kg/kmol")
    sizes, _, price, _, missing = study_price(study_costs, "V-103")
    assert price is None and missing
    evidence = sizes["V-103"]["liquid_phase_evidence"]
    assert evidence["density_candidates_kg_m3"] == {
        "mass_density_kg_m3": 800,
        "molar_density_kmol_m3 * molecular_weight_kg_kmol": 400,
    }
    assert evidence["conflicts"]


def test_independent_molecular_weights_can_conflict_without_molar_density(study_costs):
    _, study = study_costs
    reads = study.ports["V-103", "LiquidProduct"].readings
    reads["mass_kg_h"] = _phase_qty(8000, "kg/h", extensive=True)
    reads["molar_kmol_h"] = _phase_qty(100, "kmol/h", extensive=True)
    reads["molecular_weight_kg_kmol"] = _phase_qty(40, "kg/kmol")
    sizes, _, price, _, missing = study_price(study_costs, "V-103")
    assert price is None and missing
    evidence = sizes["V-103"]["liquid_phase_evidence"]
    assert evidence["mw_candidates_kg_kmol"] == {
        "molecular_weight_kg_kmol": 40,
        "mass_kg_h/molar_kmol_h": 80,
        "volume_m3_h * mass_density_kg_m3/molar_kmol_h": 80,
    }
    assert evidence["conflicts"]


def test_vapour_conversion_cannot_borrow_liquid_molecular_weight(study_costs):
    _, study = study_costs
    liquid = study.ports["V-103", "LiquidProduct"].readings
    liquid["molecular_weight_kg_kmol"] = _phase_qty(80, "kg/kmol")
    gas = study.ports["V-103", "VapourProduct"].readings
    del gas["mass_density_kg_m3"]
    gas["molar_density_kmol_m3"] = _phase_qty(0.1, "kmol/m3")
    sizes, _, price, _, missing = study_price(study_costs, "V-103")
    assert price is None and missing
    evidence = sizes["V-103"]["gas_phase_evidence"]
    assert evidence["mass_density_kg_m3"] is None and not evidence["conflicts"]


_PHASE_FIXTURE = {
    "volume": ("volume_m3_h", "m3/h", True),
    "mass": ("mass_kg_h", "kg/h", True),
    "amount": ("molar_kmol_h", "kmol/h", True),
    "rho": ("mass_density_kg_m3", "kg/m3", False),
    "molar_rho": ("molar_density_kmol_m3", "kmol/m3", False),
    "mw": ("molecular_weight_kg_kmol", "kg/kmol", False),
}
_POSITIVE_VOLUME_BASES = (
    {"volume"},
    {"mass", "rho"},
    {"amount", "molar_rho"},
    {"mass", "mw", "molar_rho"},
    {"amount", "mw", "rho"},
)
_POSITIVE_DENSITY_BASES = (
    {"rho"},
    {"molar_rho", "mw"},
    {"mass", "volume"},
    {"mass", "amount", "molar_rho"},
    {"volume", "amount", "mw"},
)
_POSITIVE_MW_BASES = (
    {"mw"},
    {"mass", "amount"},
    {"rho", "molar_rho"},
    {"mass", "volume", "molar_rho"},
    {"rho", "volume", "amount"},
)


@pytest.mark.parametrize(
    "supplied",
    [frozenset(group) for n in range(7) for group in combinations(_PHASE_FIXTURE, n)],
    ids=lambda values: "+".join(sorted(values)) or "none",
)
@pytest.mark.parametrize("target_flow", [10.0, 0.0], ids=["positive", "zero"])
def test_phase_subsets_admit_only_independently_supported_quantities(
    study_costs, supplied, target_flow
):
    _, study = study_costs
    gas = study.ports["V-103", "VapourProduct"].readings
    pressure = gas["pressure_kPa_abs"]
    gas.clear()
    gas["pressure_kPa_abs"] = pressure
    native_flow = target_flow / study.scale_factor
    raw = {
        "volume": native_flow,
        "mass": 2 * native_flow,
        "amount": 0.1 * native_flow,
        "rho": 2,
        "molar_rho": 0.1,
        "mw": 20,
    }
    for key in supplied:
        quantity, unit, extensive = _PHASE_FIXTURE[key]
        gas[quantity] = _phase_qty(raw[key], unit, extensive=extensive)
    has_volume = any(basis <= supplied for basis in _POSITIVE_VOLUME_BASES)
    # Zero/zero rates cannot supply a density or molecular weight.
    density_bases = (
        _POSITIVE_DENSITY_BASES if target_flow else ({"rho"}, {"molar_rho", "mw"})
    )
    mw_bases = _POSITIVE_MW_BASES if target_flow else ({"mw"}, {"rho", "molar_rho"})
    has_density = any(basis <= supplied for basis in density_bases)
    has_mw = any(basis <= supplied for basis in mw_bases)
    sizes, _, price, _, _ = study_price(study_costs, "V-103")
    evidence = sizes["V-103"]["gas_phase_evidence"]
    assert not evidence["conflicts"]
    assert evidence["volume_m3_h"] == (target_flow if has_volume else None)
    assert evidence["mass_density_kg_m3"] == (2 if has_density else None)
    assert set(evidence["mw_candidates_kg_kmol"].values()) == (
        {20} if has_mw else set()
    )
    assert (price is not None) == (has_volume and has_density)


@pytest.mark.parametrize(
    ("positive", "zero"),
    [
        (first, second)
        for first in ("mass", "amount", "volume")
        for second in ("mass", "amount", "volume")
        if first != second
    ],
)
def test_zero_and_positive_phase_throughputs_conflict_without_intensives(
    study_costs, positive, zero
):
    _, study = study_costs
    liquid = study.ports["V-101", "LiquidProduct"].readings
    for key in ("volume_m3_h", "mass_density_kg_m3"):
        del liquid[key]
    for name, native in ((positive, 10.0), (zero, 0.0)):
        quantity, unit, extensive = _PHASE_FIXTURE[name]
        liquid[quantity] = _phase_qty(native, unit, extensive=extensive)
    sizes, _, price, _, missing = study_price(study_costs, "V-101")
    assert price is None and missing
    conflicts = " ".join(sizes["V-101"]["liquid_phase_evidence"]["conflicts"])
    assert "zero" in conflicts
    assert (
        _PHASE_FIXTURE[positive][0] in conflicts
        and _PHASE_FIXTURE[zero][0] in conflicts
    )


@pytest.mark.parametrize("direct", [False, True])
def test_amount_and_mw_with_mass_density_can_supply_or_contradict_volume(
    study_costs, direct
):
    _, study = study_costs
    liquid = study.ports["V-101", "LiquidProduct"].readings
    if not direct:
        del liquid["volume_m3_h"]
    liquid["molar_kmol_h"] = _phase_qty(50, "kmol/h", extensive=True)
    liquid["molecular_weight_kg_kmol"] = _phase_qty(80, "kg/kmol")
    sizes, _, price, _, _ = study_price(study_costs, "V-101")
    evidence = sizes["V-101"]["liquid_phase_evidence"]
    candidates = evidence["volume_candidates_m3_h"]
    assert set(candidates.values()) == ({10, 20} if direct else {10})
    assert (price is None) == direct
    assert sizes["V-101"]["volume_m3"] == (None if direct else 10)
    method = next(name for name, value in candidates.items() if value == 10)
    assert evidence["operand_paths"][method] == [
        {"quantity": "molar_kmol_h", "operation": "multiply"},
        {"quantity": "molecular_weight_kg_kmol", "operation": "multiply"},
        {"quantity": "mass_density_kg_m3", "operation": "divide"},
    ]
    assert json.loads(json.dumps(sizes["V-101"], allow_nan=False)) == sizes["V-101"]


@pytest.mark.parametrize(
    "cycle",
    [
        ("volume", "mass", "rho"),
        ("volume", "amount", "molar_rho"),
        ("mass", "amount", "mw"),
        ("rho", "molar_rho", "mw"),
        ("volume", "rho", "mw", "amount"),
        ("volume", "molar_rho", "mw", "mass"),
        ("mass", "rho", "molar_rho", "amount"),
    ],
)
def test_every_independent_phase_cycle_exposes_a_disagreement(study_costs, cycle):
    _, study = study_costs
    gas = study.ports["V-103", "VapourProduct"].readings
    pressure = gas["pressure_kPa_abs"]
    raw = {"volume": 5, "mass": 10, "amount": 0.5, "rho": 2, "molar_rho": 0.1, "mw": 20}
    for changed in cycle:
        gas.clear()
        gas["pressure_kPa_abs"] = pressure
        for key in cycle:
            quantity, unit, extensive = _PHASE_FIXTURE[key]
            gas[quantity] = _phase_qty(
                raw[key] * (2 if key == changed else 1), unit, extensive=extensive
            )
        sizes, _, price, _, missing = study_price(study_costs, "V-103")
        assert price is None and missing, changed
        evidence = sizes["V-103"]["gas_phase_evidence"]
        assert evidence["conflicts"] and evidence["operand_paths"], changed


@pytest.mark.parametrize(("mass", "rho"), [(1e300, 1e-200), (1e-200, 1e300)])
def test_complete_unrepresentable_route_cannot_disappear_behind_direct_flow(
    study_costs, mass, rho
):
    _, study = study_costs
    liquid = study.ports["V-101", "LiquidProduct"].readings
    liquid["mass_kg_h"] = _phase_qty(mass, "kg/h", extensive=True)
    liquid["mass_density_kg_m3"] = _phase_qty(rho, "kg/m3")
    sizes, _, price, _, missing = study_price(study_costs, "V-101")
    assert price is None and missing
    evidence = sizes["V-101"]["liquid_phase_evidence"]
    assert "mass_kg_h/mass_density_kg_m3" in evidence["operand_paths"]
    assert any("finite representable" in error for error in evidence["conflicts"])


@pytest.mark.parametrize("invalid", [True, None, float("nan"), float("inf"), -32767])
def test_study_invalid_written_bed_volume_is_missing_at_both_cost_bases(
    study_costs, invalid
):
    _, evidence, total, _, gaps = study_price(
        study_costs, "R-101", volumes=(invalid, 30)
    )
    bases = evidence["R-101"]["volume_bases"]
    assert total is None and gaps
    for name in ("nominal", "overall_length_allowance"):
        assert bases[name]["bare_module_MUSD"] is None and bases[name]["missing"]


@pytest.mark.parametrize(
    ("volumes", "nominal_valid", "alternative_valid"),
    [((200, 200), True, False), ((0.1, 0.16), False, True), ((200, 100), True, True)],
)
def test_study_reactor_costs_each_size_only_in_its_own_domain(
    study_costs, volumes, nominal_valid, alternative_valid
):
    _, factors, total, _, _ = study_price(study_costs, "R-101", volumes=volumes)
    bases = factors["R-101"]["volume_bases"]
    for item, valid in [
        (bases["nominal"], nominal_valid),
        (bases["overall_length_allowance"], alternative_valid),
    ]:
        assert (item["bare_module_MUSD"] is not None) is valid
        assert bool(item["missing"]) is not valid
    if nominal_valid:
        assert total == pytest.approx(1.18 * bases["nominal"]["bare_module_MUSD"])
    else:
        assert total is None


def test_study_with_stale_reactor_scale_or_wrong_reference_geometry_withholds_price(
    study_costs,
):
    settings, study = study_costs
    for invalid in (
        replace(study, scale_factor=True),
        replace(
            study, reference_bed_diameters_m={"bed1": cap.Observation(1.5, "unmatched")}
        ),
        replace(study, point=replace(study.point, eval_id=8)),
    ):
        _, _, total, _, gaps = study_price((settings, invalid), "R-101")
        assert total is None and gaps


def test_study_branch_never_admits_old_physical_shortcuts_or_changes_replay(
    study_costs,
):
    settings, study = study_costs
    legacy = cap.PhysicalInputs(
        diameters_m={
            "R-101": cap.Observation(2.3, "legacy"),
            "T-101": cap.Observation(1.5, "book"),
        },
        pressures={"R-101": observed_pressure("vessel", 23.98675)},
        separators={
            "V-103": cap.SeparatorFlow(
                cap.Observation(20, "synthetic"),
                "holdup_min_reflux",
                "known",
                "text only",
            )
        },
    )
    _, _, total, _, gaps = study_price(
        (settings, None), "V-103", "R-101", physical=legacy
    )
    assert total is None and gaps
    new, _, _ = size(
        settings,
        table("T-101"),
        scope="cs4_full_study",
        physical=replace(legacy, full_study=study),
        columns={"T-101": (25, True)},
    )
    old, _, _ = size(
        settings, table("T-101"), physical=legacy, columns={"T-101": (25, True)}
    )
    assert new[0].size is None and old[0].size is not None
    old, _, _ = size(settings, table("V-103"), physical=legacy)
    assert old[0].size == pytest.approx(20 / 6)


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
