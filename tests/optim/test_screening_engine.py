"""The engine's screening scope (sprint stream A-S2, step 6) on stand-ins.

Two plants: a small plant of another shape, and a plant of the development
case's shape whose unit ids are those of the shipped cs4 fixture manifest (so
the strict class path runs beside it). Every reading is a round invented
number; no oracle or test-case value is used.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from sketch2sim.optim import metrics, metrics_engine
from sketch2sim.optim import screening_sizing as ss
from sketch2sim.optim.metrics_engine import EnergyStreamPlan, EnginePlan, StreamPlan
from sketch2sim.optim.settings import settings_sha256

from . import a_s2_helpers as h
from .fake_hysys import no_real_hysys  # noqa: F401  (the autouse guard)

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "tests" / "optim" / "fixtures" / "cs4_inputs" / "spec_manifest.json"
COMPONENTS = ("Toluene", "Hydrogen", "Methane", "Benzene")
MW = {
    "Toluene": 7 * 12.011 + 8 * 1.008,
    "Hydrogen": 2 * 1.008,
    "Methane": 12.011 + 4 * 1.008,
    "Benzene": 6 * 12.011 + 6 * 1.008,
}
# The development-shaped stand-in's made-up unit ids, renamed to the fixture
# manifest's unit ids so that plan_from_manifest and the strict table apply.
RENAME = {
    "DRUM": "V-101", "PUMP": "P-101A/B", "MIX": "MIXER_TO_E-101", "PREHEAT": "E-101",
    "FURNACE": "H-101", "REACTOR": "R-101", "COMP": "C-101A/B",
    "SPLIT1": "TEE_FROM_C-101A/B", "COOL1": "E-102", "FLASH1": "V-102",
    "SPLIT2": "TEE_FROM_V-102_OVERHEAD", "FLASH2": "V-103", "COLPRE": "E-103",
    "COLUMN": "T-101", "COOL2": "E-105", "LOOP1": "RCY-1", "LOOP2": "RCY-2",
}  # fmt: skip


@pytest.fixture(scope="module")
def frozen(tmp_path_factory) -> dict:
    data = h.loaded_template(tmp_path_factory.mktemp("a_s2_engine"))
    data["sha256"] = settings_sha256(data)
    return data


# -- the small plant -------------------------------------------------------------------


def small_plan() -> EnginePlan:
    return EnginePlan(
        product="Light",
        components=("Light", "Heavy"),
        molecular_weights=dict(h.SMALL_WEIGHTS),
        energy_streams=(
            EnergyStreamPlan("PUMP", "PUMP", "Q-P", "Electricity", "power_kW", "pumpop"),
            EnergyStreamPlan("HEATER", "HEATER", "Q-H", "LP Steam", "duties_kW"),
            EnergyStreamPlan("COMP", "COMP", "Q-K", "Electricity", "power_kW", "compressor"),
            EnergyStreamPlan("COOLER", "COOLER", "Q-C", "Cooling Water", "duties_kW"),
            EnergyStreamPlan("COLUMN/cond", "COLUMN", "Q-Cond", "Cooling Water", "duties_kW"),
            EnergyStreamPlan("COLUMN/reb", "COLUMN", "Q-Reb", "LP Steam", "duties_kW"),
        ),
        feeds=(StreamPlan("FEED", "Feed", ("Heavy", "Light"), "made_up_feed"),),
        credited_streams=(),
        units=("COLUMN", "COMP", "COOLER", "FLASH", "HEATER", "PUMP", "VALVE"),
        columns=dict(h.SMALL_COLUMNS),
        compressor_efficiency={"COMP": 0.75},
    )


def small_engine(frozen, plan=None):
    table = ss.build_cost_table(ss.units_from_d0(h.small_plant_record()))
    return metrics_engine.MetricsEngine(
        settings=frozen, plan=plan or small_plan(), cost_table=table,
        costing_scope="screening",
    )


def raw_for(engine, *, temperatures, pressures, flows, duties, powers, product, beds=None):
    """A raw row with every read of the engine's plan, from the given values."""
    raw = {
        "duties_kW": dict(duties),
        "power_kW": dict(powers),
        "stream_T_C": {},
        "component_flows_kgmole_h": {},
        "costing_stream_P_kPa": {},
        "product": product,
        "utilities": {},
    }
    for entry in engine.read_plan():
        group, key, name = entry["group"], entry["key"], entry["name"]
        if group in ("stream_T_C", "costing_stream_T_C"):
            raw.setdefault(group, {})[key] = temperatures.get(name, 25.0)  # stand-in
        elif group == "costing_stream_P_kPa":
            raw[group][key] = pressures(name)
        elif group == "component_flows_kgmole_h":
            raw[group][key] = flows.get(name, {}).get(entry["components"][0], 0.0)
    if beds is not None:
        raw["bed_volumes_m3"] = beds
    return raw


def small_raw(engine):
    return raw_for(
        engine,
        temperatures=h.SMALL_T,
        pressures=lambda name: h.SMALL_P.get(name, 320.0),
        flows={**h.SMALL_FLOWS, "Feed": {"Light": 90.0, "Heavy": 50.0}},
        duties=h.SMALL_DUTIES,
        powers=h.SMALL_POWERS,
        product={"light_mass_flow_kg_h": 2000.0, "x_light": 0.98},
    )


def test_the_screening_engine_prices_a_small_plant_of_another_shape(frozen):
    engine = small_engine(frozen)
    assert engine.version == metrics_engine.SCREENING_VERSION == "e2-6-screening"
    assert engine.costing_scope == "screening"
    assert "capex_MUSD" not in engine.missing_by_objective
    out = engine(results=small_raw(engine), utilities=None, settings=frozen)
    assert set(out) == set(metrics_engine.ENGINE_KEYS)
    capex = out["metrics"]["capex_MUSD"]
    assert capex is not None and capex > 0
    breakdown = out["e2_breakdown"]
    assert breakdown["capex_basis"] == "screening_estimate"
    assert breakdown["capex_screening_by_unit_MUSD"] == breakdown["capex_by_unit_MUSD"]
    total = sum(unit["bare_module"] for unit in breakdown["capex_by_unit_MUSD"].values())
    assert capex == pytest.approx(1.18 * total, rel=1e-12)
    assert breakdown["screening_defaults_sha256"] == ss.screening_defaults_sha256()
    assert breakdown["capex_strict_MUSD"] is None
    assert breakdown["capex_strict_missing"] == [metrics_engine.FLAG_STRICT_NO_TABLE]
    assert "COMP" in breakdown["capex_screening_edge_items"]
    assert ss.CAPEX_LABEL in out["flags"]["capex_MUSD"]
    assert any(ss.FLAG_EDGE_BELOW in f for f in out["flags"]["COMP"])
    # E1's derived block accepts the screening breakdown (CapEx = 1.18 x its sum).
    metrics._breakdown(frozen, capex, breakdown["capex_by_unit_MUSD"])
    json.dumps(out, allow_nan=False)


def test_the_screening_read_plan_carries_temperatures_pressures_and_flows(frozen):
    engine = small_engine(frozen)
    groups: dict[str, set[str]] = {}
    for entry in engine.read_plan():
        groups.setdefault(entry["group"], set()).add(entry["key"])
    assert {"Feed P", "Feed hot", "Gas out", "Gas product", "Flash gas", "Light",
            "Heavy"} <= groups["costing_stream_T_C"]  # fmt: skip
    assert "stream_T_C" not in groups  # read after stage 1, never in the gate
    assert "Heavy" in groups["costing_stream_P_kPa"]
    assert "screening:Flash liq/Light" in groups["component_flows_kgmole_h"]
    assert "FEED/Light" in groups["component_flows_kgmole_h"]
    keys = [(e["group"], e["key"]) for e in engine.read_plan()]
    assert len(keys) == len(set(keys))


def test_a_missing_read_gives_a_null_capex_with_reasons_not_an_error(frozen):
    engine = small_engine(frozen)
    raw = small_raw(engine)
    raw["component_flows_kgmole_h"] = {
        k: v for k, v in raw["component_flows_kgmole_h"].items()
        if not k.startswith("screening:Flash gas/")
    }  # fmt: skip
    out = engine(results=raw, utilities=None, settings=frozen)
    assert out["metrics"]["capex_MUSD"] is None
    assert any("Flash gas" in f for f in out["flags"]["capex_MUSD"])
    # An unread pressure takes F_P = 1 and says so; CapEx still computes.
    raw = small_raw(engine)
    raw["costing_stream_P_kPa"]["Feed P"] = None
    out = engine(results=raw, utilities=None, settings=frozen)
    assert out["metrics"]["capex_MUSD"] is not None


def test_static_gaps_are_listed_at_build(frozen):
    plan = small_plan()
    no_condenser = EnginePlan(
        **{**plan.__dict__,
           "energy_streams": tuple(s for s in plan.energy_streams if s.key != "COLUMN/cond")}
    )  # fmt: skip
    engine = small_engine(frozen, no_condenser)
    assert "COLUMN/cond: no planned duty read for this item" in (
        engine.missing_by_objective["capex_MUSD"]
    )
    no_stages = EnginePlan(**{**plan.__dict__, "columns": {}})
    engine = small_engine(frozen, no_stages)
    assert "COLUMN: the stage count is not in the plan" in (
        engine.missing_by_objective["capex_MUSD"]
    )


def test_an_item_whose_utility_contradicts_its_class_is_refused(frozen):
    plan = small_plan()
    fired = EnginePlan(
        **{**plan.__dict__,
           "energy_streams": tuple(
               EnergyStreamPlan("HEATER", "HEATER", "Q-H", "Fired Heat", "duties_kW")
               if s.key == "HEATER" else s for s in plan.energy_streams)}
    )  # fmt: skip
    with pytest.raises(metrics.MetricsError, match="give build_cost_table"):
        small_engine(frozen, fired)
    # A record without tags takes the units' utilities: the heater is then a
    # fired heater; a given utility that contradicts a tag is refused.
    record = h.small_plant_record()
    with pytest.raises(ss.ScreeningInputError, match="HEATER"):
        ss.build_cost_table(ss.units_from_d0(record), utilities={"HEATER": "Fired Heat"})
    del record["tags"]
    table = ss.build_cost_table(ss.units_from_d0(record), utilities={"HEATER": "Fired Heat"})
    assert table["HEATER"][0].equipment_class == ss.FIRED_HEATER
    engine = metrics_engine.MetricsEngine(
        settings=frozen, plan=fired, cost_table=table, costing_scope="screening"
    )
    assert "capex_MUSD" not in engine.missing_by_objective


def test_the_scope_is_refused_with_a_foreign_table_or_an_unknown_name(frozen):
    with pytest.raises(metrics.MetricsError, match="costing_scope"):
        metrics_engine.MetricsEngine(settings=frozen, plan=small_plan(),
                                     cost_table={}, costing_scope="cheap")
    table = {"PUMP": (ss.cost_engine.CostSpec("PUMP", ss.PUMP, "shaft_power", "x"),)}
    plan = EnginePlan(**{**small_plan().__dict__, "units": ("PUMP",)})
    with pytest.raises(metrics.MetricsError, match="build_cost_table"):
        metrics_engine.MetricsEngine(settings=frozen, plan=plan, cost_table=table,
                                     costing_scope="screening")


def test_the_configuration_hash_names_the_scope_and_the_defaults(frozen, monkeypatch):
    first = small_engine(frozen).configuration_sha256
    assert small_engine(frozen).configuration_sha256 == first
    changed = dict(ss.SCREENING_DEFAULTS)
    value, unit, status, source = changed["liquid_density"]
    changed["liquid_density"] = (value + 1, unit, status, source)
    monkeypatch.setattr(ss, "SCREENING_DEFAULTS", changed)
    assert small_engine(frozen).configuration_sha256 != first


# -- the development-shaped plant, with the strict class path beside it --------------


def development_table():
    """The development-shaped plant's screening table, under the fixture's unit ids."""
    record = h.development_shaped_record()
    units = record["handle_table"]["units"]
    record["handle_table"]["units"] = {RENAME[k]: v for k, v in units.items()}
    record["tags"] = {RENAME[k]: v for k, v in record["tags"].items()}
    return ss.build_cost_table(ss.units_from_d0(record))


def development_engine(frozen, module=metrics_engine):
    """The development-shaped plant on the bench engine (``metrics_engine``, the
    default) or on the chain's engine (``cost_engine``)."""
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    plan = module.plan_from_manifest(
        manifest, product="Benzene", components=COMPONENTS, molecular_weights=MW,
        feeds={"S1": "toluene", "S3": "hydrogen"}, credited_streams=None,
    )  # fmt: skip
    return module.MetricsEngine(
        settings=frozen, plan=plan, cost_table=development_table(),
        costing_scope="screening",
    )  # fmt: skip


DEV_T = {
    "Mixed": 100.0, "Warm": 220.0, "Effluent": 587.0, "Cooled": 45.0,
    "LP Liquid": 43.0, "Column In": 100.0, "Top Product": 80.0, "Top Gas": 80.0,
    "Product": 45.0, "Bottoms": 143.0, "Flash Vapour": 45.0, "LP Gas": 43.0,
    "Drum Vent": 30.0,
    "Bed 1 Out": 27.0, "Bed 2 In": 27.0, "Bottoms Return": 27.0, "Compressed": 27.0,
    "Drum Out": 27.0, "Flash Liquid": 27.0, "Fresh Liquid": 27.0, "Gas Loop In": 27.0,
    "Hot": 27.0, "Pumped": 27.0,
}  # fmt: skip
DEV_FLOWS = {
    "Drum Out": {"Toluene": 100.0, "Hydrogen": 0.01, "Methane": 0.07, "Benzene": 1.3},
    "Drum Vent": {"Toluene": 0.01, "Hydrogen": 0.09, "Methane": 0.11, "Benzene": 0.07},
    "Flash Liquid": {"Toluene": 31.0, "Hydrogen": 1.3, "Methane": 5.0, "Benzene": 90.0},
    "Flash Vapour": {"Toluene": 2.0, "Hydrogen": 1000.0, "Methane": 1000.0, "Benzene": 5.0},
    "LP Liquid": {"Toluene": 31.0, "Hydrogen": 0.01, "Methane": 1.3, "Benzene": 88.0},
    "LP Gas": {"Toluene": 0.1, "Hydrogen": 1.3, "Methane": 4.0, "Benzene": 2.0},
    "Top Product": {"Toluene": 0.2, "Hydrogen": 0.01, "Methane": 0.1, "Benzene": 87.0},
    "Top Gas": {"Toluene": 0.01, "Hydrogen": 0.01, "Methane": 0.5, "Benzene": 0.5},
    "Toluene": {"Toluene": 0.01},
    "Hydrogen": {"Hydrogen": 0.01, "Methane": 0.01},
}  # fmt: skip
DEV_DUTIES = {"E-101": 3000.0, "H-101": 5000.0, "E-102": -8000.0, "E-103": 600.0,
              "E-105": -150.0, "T-101/cond": -2000.0, "T-101/reb": 2200.0}  # fmt: skip


def development_raw(engine):
    high = {"Pumped", "Mixed", "Warm", "Hot", "Bed 1 Out", "Bed 2 In", "Effluent",
            "Cooled", "Flash Vapour", "Flash Liquid", "Gas Loop", "Purge", "Gas Loop In",
            "Compressed", "Gas Return", "Quench", "Gas Feed"}  # fmt: skip
    return raw_for(
        engine,
        temperatures=DEV_T,
        pressures=lambda name: 2500.0 if name in high else 283.0,
        flows=DEV_FLOWS,
        duties=DEV_DUTIES,
        powers={"P-101A/B": 15.0, "C-101A/B": 60.0},
        product={"benzene_mass_flow_kg_h": 6000.0, "x_benzene": 0.997},
        beds={"Bed 1": 20.0, "Bed 2": 10.0},
    )


def test_a_development_shaped_plant_gets_a_screening_capex_and_the_strict_column(frozen):
    engine = development_engine(frozen)
    assert "capex_MUSD" not in engine.missing_by_objective
    out = engine(results=development_raw(engine), utilities=None, settings=frozen)
    capex = out["metrics"]["capex_MUSD"]
    assert capex is not None and capex > 0, out["flags"].get("capex_MUSD")
    breakdown = out["e2_breakdown"]
    items = breakdown["capex_screening_items"]
    assert set(items) == {
        "V-101", "P-101A/B", "E-101", "H-101", "R-101", "C-101A/B", "C-101A/B drive",
        "E-102", "V-102", "V-103", "E-103", "T-101", "T-101 trays", "T-101/cond",
        "T-101/reb", "E-105"}  # fmt: skip
    assert items["R-101"]["size"] == pytest.approx(30.0)
    assert any(ss.FLAG_CATALYST in f for f in out["flags"]["R-101"])
    # The high-pressure drum's pressure factor comes from Eq. A.2 at 2500 kPa.
    assert items["V-102"]["pressure_rule"] == "equation_a2"
    assert items["V-102"]["governing_pressure_barg"] == pytest.approx((2500 - 101.325) / 100)
    assert items["V-102"]["F_P"] > 1
    # The strict class path runs beside it: null, with its static reasons.
    assert breakdown["capex_strict_MUSD"] is None
    assert breakdown["capex_strict_missing"]
    assert any("correlations." in m for m in breakdown["capex_strict_missing"])
    edge = set(breakdown["capex_screening_edge_items"])
    assert {"C-101A/B", "C-101A/B drive"} <= edge
    assert 0 < breakdown["capex_screening_edge_share"] < 1


# -- the strict path is unchanged ------------------------------------------------------

# The digest of the strict engine (scope None, the default class table) on the
# fixture manifest and two invented raw rows: version, configuration hash, read
# plan, gaps and both outputs. Computed with metrics_engine.py of commit 075121c
# (sprint/dec7, before A-S2) by the one-off check recorded in progress/A-S2.md.
STRICT_GOLDEN = "d5ef93ecdba91aa3d2a6c8e2e4b536f2c71748e472acbfd53957d5089297ff72"


def strict_digest(settings) -> str:
    import hashlib

    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    plan = metrics_engine.plan_from_manifest(
        manifest, product="Benzene", components=COMPONENTS, molecular_weights=MW,
        feeds={"S1": "toluene", "S3": "hydrogen"}, credited_streams=["S16"],
    )  # fmt: skip
    engine = metrics_engine.MetricsEngine(settings=settings, plan=plan)
    reads = engine.read_plan()
    outputs = []
    for k, scale in enumerate((1.0, 1.7)):
        raw = {"utilities": {},
               "product": {"benzene_mass_flow_kg_h": 5000.0 * scale, "x_benzene": 0.99}}
        for i, entry in enumerate(reads):
            value = (37.0 + 13.0 * ((i * 7 + k) % 11)) * (
                scale if entry["class"] == "extensive" else 1.0)
            if entry["group"] == "duties_kW" and i % 2:
                value = -value
            raw.setdefault(entry["group"], {})[entry["key"]] = value
        raw["bed_volumes_m3"] = {"R-101 Bed 1": 20.0 * scale, "R-101 Bed 2": 10.0 * scale}
        outputs.append(engine(results=raw, utilities=None, settings=settings))
    blob = {
        "version": engine.version,
        "configuration_sha256": engine.configuration_sha256,
        "read_plan": list(reads),
        "missing": list(engine.missing),
        "missing_by_objective": {k: list(v) for k, v in engine.missing_by_objective.items()},
        "conditional": {
            k: list(v) for k, v in engine.conditional_missing_by_objective.items()},
        "outputs": outputs,
    }  # fmt: skip
    text = json.dumps(blob, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(text.encode()).hexdigest()


def test_the_strict_path_gives_the_same_outputs_as_before_the_screening_scope(frozen):
    assert strict_digest(frozen) == STRICT_GOLDEN


# -- E1 on the fake backend: admission of the port reads and one evaluation -----------


def test_e1_evaluates_a_point_with_the_screening_engine_on_the_stand_in(tmp_path, frozen):
    from . import test_capex_evaluator_integration as integ
    from . import test_evaluator as plant
    from .test_specification import make_plan

    (tmp_path / "plan").mkdir()
    plant_plan = make_plan(tmp_path / "plan", run3_acceptance=True)
    energy = integ.energy_plan(plant_plan, bind=False)
    table = ss.build_cost_table(ss.units_from_d0(plant_plan.d0.record))
    engine = metrics_engine.MetricsEngine(
        settings=frozen, plan=energy, cost_table=table, costing_scope="screening"
    )

    def lookup(world):
        return integ.standin_lookup(
            world, plant_plan, optional_pressure=integ.Reading(250.0, "kPa"),
            optional_top=integ.Reading(118.0, "C"),
        )  # fmt: skip

    utilities = {row.key: row.utility for row in energy.energy_streams}
    reads = engine.read_plan()
    without_pressures = [r for r in reads if r["group"] != "costing_stream_P_kPa"]
    with pytest.raises(plant.ev.EvaluatorError, match="screening physical reads"):
        plant.build(tmp_path / "refused", metrics_engine=engine, settings_data=frozen,
                    raw_reads=without_pressures, utilities=utilities, lookup=lookup)
    world, evaluator = plant.build(
        tmp_path, metrics_engine=engine, settings_data=frozen, raw_reads=reads,
        utilities=utilities, lookup=lookup,
    )  # fmt: skip
    with evaluator:
        row = evaluator.evaluate(evaluator.base_request()).row
    assert row["gate"]["status"] == "ok"
    breakdown = row["e2_breakdown"]
    assert breakdown["capex_basis"] == "screening_estimate"
    assert row["raw"]["costing_stream_P_kPa"]["Liquid Feed"] == 250.0
    assert any(k.startswith("screening:") for k in row["raw"]["component_flows_kgmole_h"])
    # The stand-in's drum outlets carry no flow: zero sizes priced at the edge.
    assert row["metrics"]["capex_MUSD"] is not None, row["e2_flags"].get("capex_MUSD")
    assert row["derived"] is not None or row["metrics"]["opex_MUSD_y"] is None
    assert "V-102" in breakdown["capex_screening_edge_items"]
    assert ss.CAPEX_LABEL in row["e2_flags"]["capex_MUSD"]


def test_a_point_the_estimate_cannot_price_is_a_failed_evaluation(tmp_path, frozen, monkeypatch):
    """Haochen's rule 4 (1 Dec 2026): failure class sizing_failed, reasons and reads kept."""
    from sketch2sim.optim.engine.rows import converged

    from . import test_capex_evaluator_integration as integ
    from . import test_evaluator as plant
    from .test_specification import make_plan

    (tmp_path / "plan").mkdir()
    plant_plan = make_plan(tmp_path / "plan", run3_acceptance=True)
    energy = integ.energy_plan(plant_plan, bind=False)
    table = ss.build_cost_table(ss.units_from_d0(plant_plan.d0.record))
    engine = metrics_engine.MetricsEngine(
        settings=frozen, plan=energy, cost_table=table, costing_scope="screening"
    )
    monkeypatch.setattr(
        ss, "price_screening",
        lambda settings, items, **kw: ss.ScreeningCapex(None, None, {}, {}, ("X: stand-in gap",)),
    )  # fmt: skip

    class NoLadder:
        version = "test"

        def __call__(self, context):
            raise AssertionError("the ladder must not run on a sizing failure")

    world, evaluator = plant.build(
        tmp_path, metrics_engine=engine, settings_data=frozen, raw_reads=engine.read_plan(),
        utilities={row.key: row.utility for row in energy.energy_streams},
        lookup=lambda world: integ.standin_lookup(
            world, plant_plan, optional_pressure=integ.Reading(250.0, "kPa"),
            optional_top=integ.Reading(118.0, "C")),
        ladder=NoLadder(),
    )  # fmt: skip
    with evaluator:
        row = evaluator.evaluate(evaluator.base_request()).row
    assert row["gate"]["status"] == "failed"
    assert row["gate"]["failure_label"] == "sizing_failed"
    assert "missing: X: stand-in gap" in row["gate"]["sizing_failure"]["reasons"]
    assert row["raw"] is not None and row["scale_factor"] is not None
    assert row["metrics"]["capex_MUSD"] is None and not converged(row)


# -- rule 1 (Haochen, 1 Dec 2026): one material class per unit for the whole run ------


def test_the_material_class_is_decided_once_at_the_first_point_and_kept(frozen):
    engine = development_engine(frozen)
    assert engine.material_classes is None
    first = engine(results=development_raw(engine), utilities=None, settings=frozen)
    classes = first["e2_breakdown"]["screening_material_classes"]
    assert first["e2_breakdown"]["screening_material_basis"] == "decided at this point"
    # The cooler and the reactor see the 587 C stand-in effluent: stainless steel.
    assert classes["E-102"] == classes["R-101"] == ss.STAINLESS_STEEL
    assert classes["E-105"] == classes["V-103"] == ss.CARBON_STEEL
    items = first["e2_breakdown"]["capex_screening_items"]
    assert items["E-102"]["material"] == ss.STAINLESS_STEEL and items["E-102"]["F_M"] == 2.70
    assert items["R-101"]["F_M"] == 3.10 and items["E-105"]["F_M"] == 1.0
    # A later point keeps the run's classes, whatever its temperatures.
    raw = development_raw(engine)
    assert raw["costing_stream_T_C"]  # the reads the classes are decided from
    raw["costing_stream_T_C"] = {k: 30.0 for k in raw["costing_stream_T_C"]}
    second = engine(results=raw, utilities=None, settings=frozen)
    assert second["e2_breakdown"]["screening_material_classes"] == classes
    assert second["e2_breakdown"]["screening_material_basis"] == "decided at an earlier point"
    assert engine.material_classes == classes


def test_given_material_classes_are_used_and_written_once(frozen, tmp_path):
    table = ss.build_cost_table(ss.units_from_d0(h.small_plant_record()))
    given = {unit: ss.STAINLESS_STEEL for unit, specs in table.items()
             if not isinstance(specs, str)}  # fmt: skip
    engine = metrics_engine.MetricsEngine(
        settings=frozen, plan=small_plan(), cost_table=table, costing_scope="screening",
        material_classes=given,
    )  # fmt: skip
    out = engine(results=small_raw(engine), utilities=None, settings=frozen)
    breakdown = out["e2_breakdown"]
    assert breakdown["screening_material_basis"] == "given"
    assert breakdown["capex_screening_items"]["COMP"]["F_BM"] == 5.75
    assert breakdown["capex_screening_items"]["COMP drive"]["F_BM"] == 1.5
    path = tmp_path / "screening_basis.json"
    digest = ss.write_screening_basis(path, engine)
    stored = json.loads(path.read_text(encoding="utf-8"))
    assert stored["material_classes"] == given and len(digest) == 64
    import hashlib

    assert hashlib.sha256(path.read_bytes()).hexdigest() == digest  # delta review, item 2
    assert b"\r\n" not in path.read_bytes()
    with pytest.raises(FileExistsError):
        ss.write_screening_basis(path, engine)
    fresh = small_engine(frozen)
    with pytest.raises(ss.ScreeningError, match="not decided"):
        ss.write_screening_basis(tmp_path / "other.json", fresh)
    with pytest.raises(metrics.MetricsError, match="screening scope"):
        metrics_engine.MetricsEngine(settings=frozen, plan=small_plan(), cost_table=table,
                                     material_classes=given)



# -- amendment 3 (Haochen, 1 Dec 2026) ------------------------------------------------

# The development-shaped screening outputs at commit 8d1be05 (before amendment 3),
# on the invented reads of development_raw: version, hash, read plan, gaps, two rows;
# re-pinned for R55 on new invented readings (the digest run on an extract of 8d1be05).
DEVELOPMENT_GOLDEN = "00a0795ecea4ec3641fd5f84f1eb01e579ed0f3b9a4355817f77d4ccd18348c0"


def development_digest(settings) -> str:
    """The SHA-256 of the development-shaped plant's screening outputs at two points, with
    the engine's version, configuration hash, read plan and gaps."""
    import hashlib

    engine = development_engine(settings)
    outs = []
    for k in range(2):
        raw = development_raw(engine)
        if k:
            raw["duties_kW"] = {key: v * 1.3 for key, v in raw["duties_kW"].items()}
        outs.append(engine(results=raw, utilities=None, settings=settings))
    blob = {"version": engine.version, "configuration_sha256": engine.configuration_sha256,
            "read_plan": list(engine.read_plan()), "missing": list(engine.missing),
            "missing_by_objective": {k: list(v) for k, v in engine.missing_by_objective.items()},
            "outputs": outs}  # fmt: skip
    text = json.dumps(blob, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(text.encode()).hexdigest()


def test_the_development_case_outputs_do_not_change_with_amendment_3(frozen):
    assert development_digest(frozen) == DEVELOPMENT_GOLDEN


def test_a_feed_without_a_price_row_is_left_out_of_opex_and_flagged(frozen):
    engine = small_engine(frozen)  # its feed material "made_up_feed" has no price row
    assert not any("made_up_feed" in gap for gap in engine.missing_by_objective.get(
        "opex_MUSD_y", ()))  # fmt: skip
    out = engine(results=small_raw(engine), utilities=None, settings=frozen)
    assert any(f.startswith("feed_cost_excluded_no_price: FEED")
               for f in out["flags"]["opex_MUSD_y"])
    assert "made_up_feed" not in json.dumps(out["e2_breakdown"]["raw_material_cost_MUSD_y"])


def test_a_temperature_cross_at_a_converged_point_is_a_sizing_gap(frozen):
    engine = small_engine(frozen)
    raw = small_raw(engine)
    # The heater on LP steam (160 C) asked to reach 170 C: a terminal difference
    # below 0. The point gives a null CapEx with the reason; E1 then records the
    # row as a sizing failure (rule 4).
    raw["costing_stream_T_C"]["Feed hot"] = 170.0
    out = engine(results=raw, utilities=None, settings=frozen)
    assert out["metrics"]["capex_MUSD"] is None
    assert any("terminal difference at or below 0" in f for f in out["flags"]["capex_MUSD"])



def refrigerated_small_engine(frozen):
    plan = small_plan()
    cold = EnginePlan(
        **{**plan.__dict__,
           "energy_streams": tuple(
               EnergyStreamPlan("COOLER", "COOLER", "Q-C", "Refrigeration", "duties_kW")
               if s.key == "COOLER" else s for s in plan.energy_streams)}
    )  # fmt: skip
    record = h.small_plant_record()
    record["tags"]["COOLER"] = {"utility": "Refrigeration"}
    table = ss.build_cost_table(ss.units_from_d0(record))
    engine = metrics_engine.MetricsEngine(
        settings=frozen, plan=cold, cost_table=table, costing_scope="screening"
    )
    raw = small_raw(engine)
    raw["costing_stream_T_C"].update({"Gas out": 30.0, "Gas product": 5.0})
    return cold, engine, raw


def test_two_coolers_either_side_of_the_cooling_water_limit(frozen):
    """Amendment 3 (b): the first cooler takes cooling water, the second the
    refrigeration row (flagged in the engine's row, as the test above shows)."""
    assert ss.utility_for_duty(frozen, 150.0, 60.0, heating=False) == "Cooling Water"
    assert ss.utility_for_duty(frozen, 60.0, 35.0, heating=False) == "Refrigeration"


def test_a_refrigeration_point_is_failed_while_its_co2e_rule_is_switched_off(frozen, monkeypatch):
    monkeypatch.setattr(metrics_engine, "REFRIGERATION_CO2E_APPROVED", False)
    cold, engine, raw = refrigerated_small_engine(frozen)
    assert "capex_MUSD" not in engine.missing_by_objective
    out = engine(results=raw, utilities=None, settings=frozen)
    assert out["metrics"]["capex_MUSD"] is not None and out["metrics"]["opex_MUSD_y"] is not None
    assert out["metrics"]["co2e_kg_t"] is None
    assert out["e2_breakdown"]["screening_failed"]
    assert any(f.startswith("utility_fallback: COOLER") for f in out["flags"]["COOLER"])
    assert out["e2_breakdown"]["utility_cost_by_unit_MUSD_y"]["COOLER"] > 0
    # The strict scope still refuses a refrigeration load at build.
    with pytest.raises(metrics.MetricsError, match="Refrigeration"):
        metrics_engine.MetricsEngine(settings=frozen, plan=cold)


def test_with_the_approved_rule_every_objective_is_a_number(frozen):
    assert metrics_engine.REFRIGERATION_CO2E_APPROVED  # Haochen, 1 Dec 2026, about 22:45
    _, engine, raw = refrigerated_small_engine(frozen)
    out = engine(results=raw, utilities=None, settings=frozen)
    values = out["metrics"]
    assert all(values[k] is not None for k in ("capex_MUSD", "opex_MUSD_y", "co2e_kg_t"))
    assert "screening_failed" not in out["e2_breakdown"]
    # COP = 0.6 x 253.15 / (323.15 - 253.15) with the template's rows.
    assert any("COP 2.17" in f for f in out["flags"]["COOLER"])
    assert any(f.startswith("utility_fallback: COOLER") for f in out["flags"]["COOLER"])


def test_the_switch_is_in_the_configuration_hash_only_with_a_refrigeration_load(
    frozen, monkeypatch
):  # delta review, item 3
    _, on, _ = refrigerated_small_engine(frozen)
    plain_on = small_engine(frozen).configuration_sha256
    monkeypatch.setattr(metrics_engine, "REFRIGERATION_CO2E_APPROVED", False)
    _, off, _ = refrigerated_small_engine(frozen)
    assert on.configuration_sha256 != off.configuration_sha256
    assert small_engine(frozen).configuration_sha256 == plain_on


def test_the_cop_inputs_are_checked_at_build_and_a_missing_lift_never_divides(frozen):
    import copy  # delta review, item 4

    settings = copy.deepcopy(frozen)
    del settings["sizing"]["refrigeration_cop_fraction"]
    cold, engine, raw = refrigerated_small_engine(settings)
    gaps = engine.missing_by_objective["co2e_kg_t"]
    assert any(g.startswith("sizing.refrigeration_cop_fraction") for g in gaps)
    settings = copy.deepcopy(frozen)
    settings["utilities"]["Refrigeration"]["supply_T_C"] = 60.0  # above the water return
    cold, engine, raw = refrigerated_small_engine(settings)
    assert any("no temperature lift" in g for g in engine.missing_by_objective["co2e_kg_t"])
    out = engine(results=raw, utilities=None, settings=settings)  # no ZeroDivisionError
    assert out["metrics"]["co2e_kg_t"] is None
    assert any("no temperature lift" in f for f in out["flags"]["COOLER"])


def test_given_material_classes_must_fit_the_table(frozen):  # delta review, item 5
    table = small_engine(frozen)._cost_table  # the small plant's table, as built
    first = small_engine(frozen)
    first(results=small_raw(first), utilities=None, settings=frozen)
    classes = dict(first.material_classes)
    rebuilt = ss.build_cost_table(ss.units_from_d0(h.small_plant_record()))
    assert set(classes) <= set(table)
    for given, why in (
        ({k: v for k, v in list(classes.items())[1:]}, "no class for"),
        ({**classes, "NOT A UNIT": ss.CARBON_STEEL}, "not in the table"),
        ({**classes, next(iter(classes)): "bronze"}, "unknown classes"),
    ):
        with pytest.raises(metrics.MetricsError, match=why):
            metrics_engine.MetricsEngine(
                settings=frozen, plan=small_plan(), cost_table=rebuilt,
                costing_scope="screening", material_classes=given,
            )  # fmt: skip



def two_feed_case(frozen, *, product_price=False):
    """The small plant with a second, priced feed (a made-up material priced like the
    template's first raw-material row), optionally a price row under the product's name."""
    import copy

    from sketch2sim.optim.settings import settings_sha256

    data = copy.deepcopy(frozen)
    template_row = next(r for r in data["prices"].values()
                        if isinstance(r, dict) and r.get("role") == "raw_material")  # fmt: skip
    data["prices"]["made_up_priced"] = dict(template_row)
    if product_price:
        data["prices"]["light"] = dict(template_row)
    data["sha256"] = settings_sha256(data)
    plan = small_plan()
    plan = EnginePlan(**{**plan.__dict__, "feeds": (
        *plan.feeds, StreamPlan("FEED2", "Second feed", ("Heavy", "Light"), "made_up_priced"))})
    table = ss.build_cost_table(ss.units_from_d0(h.small_plant_record()))
    engine = metrics_engine.MetricsEngine(settings=data, plan=plan, cost_table=table,
                                          costing_scope="screening")  # fmt: skip
    return data, engine


def test_two_feeds_one_without_a_price_row(frozen):
    data, engine = two_feed_case(frozen)
    outs = []
    for scale in (1.0, 1.4):
        raw = small_raw(engine)
        raw["component_flows_kgmole_h"].update(
            {"FEED2/Light": 10.0 * scale, "FEED2/Heavy": 5.0 * scale})
        outs.append(engine(results=raw, utilities=None, settings=data))
    for out in outs:
        assert out["metrics"]["opex_MUSD_y"] is not None
        assert set(out["e2_breakdown"]["raw_material_cost_MUSD_y"]) == {"FEED2"}
        assert any(f.startswith("feed_cost_excluded_no_price: FEED ")
                   for f in out["flags"]["opex_MUSD_y"])  # fmt: skip
    # The priced feed's cost scales with its flow; the unpriced one never enters.
    first, second = (o["e2_breakdown"]["raw_material_cost_MUSD_y"]["FEED2"] for o in outs)
    assert second == pytest.approx(1.4 * first)
    # A price row under the product's name changes nothing.
    data_p, engine_p = two_feed_case(frozen, product_price=True)
    raw = small_raw(engine_p)
    raw["component_flows_kgmole_h"].update({"FEED2/Light": 10.0, "FEED2/Heavy": 5.0})
    with_product = engine_p(results=raw, utilities=None, settings=data_p)
    assert with_product["metrics"] == outs[0]["metrics"]


def test_the_product_name_join_on_another_shape(frozen):
    """E1 writes raw.product as <component.lower()>_mass_flow_kg_h and x_<component.lower()>
    (evaluator.Evaluator._raw); the engine reads them with the plan's product. The small
    plant has other names, one column, no reactor and no recycle."""
    plan = EnginePlan(**{**small_plan().__dict__, "product": "Heavy"})
    table = ss.build_cost_table(ss.units_from_d0(h.small_plant_record()))
    engine = metrics_engine.MetricsEngine(settings=frozen, plan=plan, cost_table=table,
                                          costing_scope="screening")  # fmt: skip
    component = "Heavy"  # the component the base folder names for the product
    raw = small_raw(engine)
    raw["product"] = {f"{component.lower()}_mass_flow_kg_h": 3000.0,
                      f"x_{component.lower()}": 0.97}  # fmt: skip
    out = engine(results=raw, utilities=None, settings=frozen)
    assert out["metrics"]["purity"] == 0.97 and out["metrics"]["co2e_kg_t"] is not None
    raw["product"] = {"light_mass_flow_kg_h": 3000.0, "x_light": 0.97}
    out = engine(results=raw, utilities=None, settings=frozen)
    assert out["metrics"]["purity"] is None
    assert "read missing: raw.product.x_heavy" in out["flags"]["purity"]


def test_e1_turns_a_point_the_engine_marks_into_a_sizing_failure():
    """Rule 4 for the pending refrigeration CO2e rule: CapEx priced, the point failed."""
    from types import SimpleNamespace

    from sketch2sim.optim import evaluator as e1

    attempt = SimpleNamespace(record={"status": "ok", "failure_label": None})
    e2 = {
        "metrics": {"capex_MUSD": 1.0, "co2e_kg_t": None},
        "e2_breakdown": {"screening_failed": ["COOLER: the CO2e rule awaits approval"]},
        "e2_flags": {},
    }
    e1.Evaluator._sizing_outcome(SimpleNamespace(_screening=True), attempt, e2)
    assert attempt.record["status"] == "failed"
    assert attempt.record["failure_label"] == e1.SIZING_FAILED
    assert attempt.record["sizing_failure"] == {
        "objective": "co2e_kg_t", "reasons": ["COOLER: the CO2e rule awaits approval"]}
    unmarked = SimpleNamespace(record={"status": "ok", "failure_label": None})
    e1.Evaluator._sizing_outcome(
        SimpleNamespace(_screening=True), unmarked,
        {"metrics": {"capex_MUSD": 1.0}, "e2_breakdown": {}, "e2_flags": {}})
    assert unmarked.record["status"] == "ok"


# -- a plug-flow bed with no bed variable (brief A-S2, cost general, tasks 1 and 2) ----

# Before task 2, E1 put a bed volume into the row only from a variable of kind
# bed_length (evaluator.Evaluator._raw), so a bed that no variable moves had no size:
# "the bed volume of ... is not in the row", and E1 marked the point sizing_failed (the
# two tests below were committed as expected failures for that reason). Task 2: every
# point takes the base folder's volume_m3 (STRUCTURE.md, 4.6 and 4.8, change 4) times
# the point's scale factor, flagged; a bed variable's point value replaces it.


def chain_engine(settings, plan, d0_record, physical):
    """The launcher's screening factory (``run_search._default_engine``) over a base
    folder, with the one keyword of A-S2's request to A-S1: the D0 record's cost table,
    the screening scope and the base folder's bed volumes (``physical.json``)."""
    table = ss.build_cost_table(ss.units_from_d0(d0_record))
    return metrics_engine.MetricsEngine(
        settings=settings, plan=plan, cost_table=table, costing_scope="screening",
        base_bed_volumes_m3=ss.base_bed_volumes(physical),
    )  # fmt: skip


def reactor_plan() -> EnginePlan:
    return EnginePlan(
        product="Heavy",
        components=("Light", "Heavy"),
        molecular_weights=dict(h.SMALL_WEIGHTS),
        energy_streams=(
            EnergyStreamPlan("PUMP", "PUMP", "Q-CP", "Electricity", "power_kW", "pumpop"),
            EnergyStreamPlan("HEATER", "HEATER", "Q-CH", "LP Steam", "duties_kW"),
            EnergyStreamPlan("CHILLER", "CHILLER", "Q-PC", "Cooling Water", "duties_kW"),
        ),
        feeds=(StreamPlan("FEED", "Charge", ("Heavy", "Light"), "made_up_feed"),),
        credited_streams=(),
        units=("CHILLER", "CONVERTER", "HEATER", "KNOCKOUT", "PUMP"),
    )


def reactor_raw(engine):
    """A point of the reactor plant: every read of the engine's plan, and no
    ``bed_volumes_m3`` group (no variable of kind bed_length)."""
    return raw_for(
        engine,
        temperatures=h.REACTOR_T,
        pressures=lambda name: h.REACTOR_P.get(name, 800.0),
        flows={**h.REACTOR_FLOWS, "Charge": {"Light": 40.0, "Heavy": 60.0}},
        duties=h.REACTOR_DUTIES,
        powers=h.REACTOR_POWERS,
        product={"heavy_mass_flow_kg_h": 6000.0, "x_heavy": 0.97},
    )


REACTOR_PHYSICAL = h.stand_in_physical(
    [{"hysys_name": h.REACTOR_BED, "outlet": "Converted", "area_m2": 0.8,
      "void_fraction": 0.5, "volume_m3": h.REACTOR_BED_VOLUME_M3}]
)  # fmt: skip


def test_a_bed_no_variable_moves_is_priced_from_the_base_folder_volume(frozen):
    engine = chain_engine(frozen, reactor_plan(), h.small_reactor_record(), REACTOR_PHYSICAL)
    raw = reactor_raw(engine)
    assert "bed_volumes_m3" not in raw
    # E1 passes the point's scale factor to the screening engine (task 2).
    out = engine(results=raw, utilities=None, settings=frozen, scale_factor=1.25)
    capex = out["metrics"]["capex_MUSD"]
    assert capex is not None and capex > 0, out["flags"].get("capex_MUSD")
    item = out["e2_breakdown"]["capex_screening_items"]["CONVERTER"]
    assert item["size"] == pytest.approx(h.REACTOR_BED_VOLUME_M3 * 1.25)
    assert any("held at the base folder's value" in f for f in out["flags"]["CONVERTER"])
    # R-S1's request 5: the price reads the bed's volume only; the vessel's diameter
    # for Eq. A.2 comes from that volume at the workbook's L/D, never from the bed.
    assert any("from the bed volume at L/D" in f for f in out["flags"]["CONVERTER"])


def test_e1_prices_the_beds_without_a_bed_variable_on_the_stand_in(tmp_path, frozen):
    from . import fake_hysys as fake
    from . import test_capex_evaluator_integration as integ
    from . import test_evaluator as plant
    from .test_specification import make_plan

    (tmp_path / "plan").mkdir()
    plant_plan = make_plan(tmp_path / "plan", run3_acceptance=True)
    energy = integ.energy_plan(plant_plan, bind=False)
    data = plant.cs4_json()
    bed_ids = set(fake.BED_VOLUMES.values())
    data["variables"] = [v for v in data["variables"] if v["id"] not in bed_ids]
    base = {v.id: v.base for v in fake.CS4_VARIABLES}
    volumes = {name: base[vid] for name, vid in fake.BED_VOLUMES.items()}
    physical = h.stand_in_physical(
        [{"hysys_name": name, "outlet": f"{name} outlet", "area_m2": 1.0,
          "void_fraction": 1.0, "volume_m3": volume} for name, volume in volumes.items()]
    )  # fmt: skip
    engine = chain_engine(frozen, energy, plant_plan.d0.record, physical)
    world, evaluator = plant.build(
        tmp_path, data=data, metrics_engine=engine, settings_data=frozen,
        raw_reads=engine.read_plan(), bed_areas_m2={},
        utilities={row.key: row.utility for row in energy.energy_streams},
        lookup=lambda world: integ.standin_lookup(
            world, plant_plan, optional_pressure=integ.Reading(250.0, "kPa"),
            optional_top=integ.Reading(118.0, "C")),
    )  # fmt: skip
    assert "bed_length" not in evaluator._kinds.values()
    with evaluator:
        row = evaluator.evaluate(evaluator.base_request()).row
    assert row["gate"]["status"] == "ok", row["gate"].get("sizing_failure")
    assert row["metrics"]["capex_MUSD"] is not None
    table = ss.build_cost_table(ss.units_from_d0(plant_plan.d0.record))
    (unit,) = [
        u for u, specs in table.items() if not isinstance(specs, str) and specs[0].kind == "pfr"
    ]
    item = row["e2_breakdown"]["capex_screening_items"][unit]
    assert item["size"] == pytest.approx(sum(volumes.values()) * row["scale_factor"])
    assert any("held at the base folder's value" in f for f in row["e2_flags"][unit])


def test_a_bed_variable_replaces_the_held_value(frozen):
    engine = chain_engine(frozen, reactor_plan(), h.small_reactor_record(), REACTOR_PHYSICAL)
    raw = {**reactor_raw(engine), "bed_volumes_m3": {h.REACTOR_BED: 20.0}}
    out = engine(results=raw, utilities=None, settings=frozen, scale_factor=1.25)
    assert out["e2_breakdown"]["capex_screening_items"]["CONVERTER"]["size"] == 20.0
    assert not any(ss.FLAG_BED_HELD in f for f in out["flags"]["CONVERTER"])


def test_a_held_bed_without_the_scale_factor_is_not_sized(frozen):
    engine = chain_engine(frozen, reactor_plan(), h.small_reactor_record(), REACTOR_PHYSICAL)
    out = engine(results=reactor_raw(engine), utilities=None, settings=frozen)
    assert out["metrics"]["capex_MUSD"] is None
    assert (
        "missing: CONVERTER: the bed volume of Converter bed is held at the base "
        "folder's value, but the point's scale factor is not given"
    ) in out["flags"]["capex_MUSD"]


def test_the_base_bed_volumes_are_read_from_physical_json():
    physical = h.stand_in_physical([
        {"hysys_name": "Bed A", "outlet": "A out", "area_m2": 1.0, "void_fraction": 0.4,
         "volume_m3": 3},
        {"hysys_name": "Bed B", "outlet": "B out", "area_m2": 1.0, "void_fraction": 0.4},
    ])  # fmt: skip
    assert ss.base_bed_volumes(physical) == {"Bed A": 3.0}
    assert ss.base_bed_volumes(h.stand_in_physical([])) == {}
    for bad in (0, -1.0, float("nan"), True, "3"):
        beds = [{"hysys_name": "Bed A", ss.BED_VOLUME_FIELD: bad}]
        with pytest.raises(ss.ScreeningInputError, match="finite number above 0"):
            ss.base_bed_volumes(h.stand_in_physical(beds))
    with pytest.raises(ss.ScreeningInputError, match="named twice"):
        ss.base_bed_volumes(h.stand_in_physical([{"hysys_name": "X"}, {"hysys_name": "X"}]))
    with pytest.raises(ss.ScreeningInputError, match="hysys_name"):
        ss.base_bed_volumes(h.stand_in_physical([{"volume_m3": 1.0}]))
    with pytest.raises(ss.ScreeningInputError, match="beds must be a list"):
        ss.base_bed_volumes({"beds": "Bed A"})


def test_the_base_bed_volumes_are_checked_and_hashed_at_build(frozen):
    plain = chain_engine(frozen, reactor_plan(), h.small_reactor_record(), h.stand_in_physical([]))
    held = chain_engine(frozen, reactor_plan(), h.small_reactor_record(), REACTOR_PHYSICAL)
    table = ss.build_cost_table(ss.units_from_d0(h.small_reactor_record()))
    none = metrics_engine.MetricsEngine(settings=frozen, plan=reactor_plan(), cost_table=table,
                                        costing_scope="screening")  # fmt: skip
    # A base without bed volumes keeps its configuration hash; held volumes enter it.
    assert plain.configuration_sha256 == none.configuration_sha256
    assert held.configuration_sha256 != none.configuration_sha256
    assert held.base_bed_volumes_m3 == {h.REACTOR_BED: h.REACTOR_BED_VOLUME_M3}
    with pytest.raises(metrics.MetricsError, match="no plug-flow item"):
        metrics_engine.MetricsEngine(settings=frozen, plan=reactor_plan(), cost_table=table,
                                     costing_scope="screening",
                                     base_bed_volumes_m3={"Another bed": 1.0})  # fmt: skip
    with pytest.raises(metrics.MetricsError, match="must be positive"):
        metrics_engine.MetricsEngine(settings=frozen, plan=reactor_plan(), cost_table=table,
                                     costing_scope="screening",
                                     base_bed_volumes_m3={h.REACTOR_BED: 0.0})  # fmt: skip
    with pytest.raises(metrics.MetricsError, match="belongs to the screening scope"):
        metrics_engine.MetricsEngine(settings=frozen, plan=small_plan(),
                                     base_bed_volumes_m3={h.REACTOR_BED: 1.0})  # fmt: skip


# -- the workbook split (brief A-S2, cost general, tasks 3 and 4; part P12b) ------------

BUILDER = ROOT / "tools" / "optim" / "build_settings_template.py"


def build_template(target: Path, **kw) -> Path:
    """A fresh build of the template builder: the general template, or a bench build."""
    import runpy
    import sys

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(sys, "path", sys.path.copy())
        runpy.run_path(str(BUILDER))["build"](target, **kw)
    return target


@pytest.fixture(scope="module")
def general_template(tmp_path_factory) -> Path:
    return build_template(
        tmp_path_factory.mktemp("general") / "optim_settings.xlsx", cs4_bench=False
    )


def test_the_bench_build_reproduces_the_bench_workbook(tmp_path):
    from .test_capex_settings import package_equal

    package_equal(build_template(tmp_path / "bench.xlsx", cs4_bench=True), h.BENCH_WORKBOOK)


def test_the_general_template_holds_no_row_written_for_cs4(general_template, tmp_path):
    """No scoped purchase or sizing input of a study, no price or heating value of the
    case's species, and no cell that names the case, one of its unit tags or one of its
    species, the readme included (its last such text went with decision D5 of task 6)."""
    import re

    import openpyxl

    from tools.bench import cs4_settings_rows as bench

    data = h.loaded_template(tmp_path, general_template)
    assert data["capex_inputs"]["items"] == []
    assert {row["scope"] for row in data["capex_inputs"]["sizing"]} == {"generic"}
    assert len(data["capex_inputs"]["pressure_branches"]) == 10
    assert sorted(data["prices"]) == ["natural_gas"]
    assert data["heating_values"] == {}
    items = bench.capex_items("", "")
    tags = {re.match(r"[A-Z]+-\d+", row["item"]).group(0) for row in items}
    species = {row["component"] for row in bench.HEATING_VALUES}
    words = {items[0]["scope"], *tags, *species}
    pattern = re.compile(
        "|".join(rf"(?<![A-Za-z0-9]){re.escape(w)}(?![A-Za-z0-9])" for w in sorted(words)),
        re.IGNORECASE,
    )
    book = openpyxl.load_workbook(general_template)
    found = [
        f"{ws.title}!{cell.coordinate}"
        for ws in book.worksheets
        for row in ws.iter_rows()
        for cell in row
        if isinstance(cell.value, str) and pattern.search(cell.value)
    ]
    assert found == []


def test_the_development_outputs_are_the_same_with_the_general_template_and_the_case_rows(
    frozen, general_template, tmp_path
):
    """Task 4, point 5: the general template plus the case's rows (made by the bench tool
    of point 3 from the bench workbook) gives the development-shaped plant the screening
    outputs of the old workbook, digest for digest, without one scoped CapEx row."""
    from sketch2sim.optim.settings import load_settings
    from tools.bench import p12b_price_sheet as sheet

    from .conftest import FIXED_NOW, fill_run

    case = tmp_path / "case.xlsx"
    case.write_bytes(h.BENCH_WORKBOOK.read_bytes())
    fill_run(case)
    out = tmp_path / "general_plus_case.xlsx"
    log = sheet.make(general_template, case, out)
    assert sum(line.startswith("left out tbl_capex_items") for line in log) == 16
    # The one ruled difference (Haochen, 3 Dec, about 00:01, point 9): the case keeps
    # its HP steam latent heat, and the log names the ruling.
    (steam,) = [line for line in log if line.startswith("copied tbl_utilities ('HP Steam',)")]
    assert "over the general row" in steam and "point 9" in steam
    data = load_settings(out, now=FIXED_NOW).data
    data["sha256"] = settings_sha256(data)
    assert data["capex_inputs"]["items"] == []
    assert development_digest(data) == development_digest(frozen) == DEVELOPMENT_GOLDEN


def test_the_sources_test_skips_only_a_row_whose_every_cell_is_blank(tmp_path):
    """Haochen's word of 2 Dec 2026 (relayed by the advising session): the frozen test
    test_settings_template.py::test_every_default_carries_a_source_and_a_year skips a row
    whose every cell is blank (the one blank row that an empty Table keeps in the general
    template, which C0 skips too), and only that: a row with one filled cell and no source
    still fails it."""
    import shutil

    import openpyxl

    from sketch2sim.optim.settings import TEMPLATE_PATH

    from . import test_settings_template as sources
    from .conftest import WorkbookEditor

    def run(path):
        book = openpyxl.load_workbook(path)
        try:
            sources.test_every_default_carries_a_source_and_a_year(book)
        finally:
            book.close()

    general = tmp_path / "general.xlsx"
    shutil.copyfile(TEMPLATE_PATH, general)
    run(general)  # the shipped template passes it with its blank rows
    for table, cell in (
        ("tbl_heating_values", {"component": "Made-up gas"}),
        ("tbl_capex_items", {"scope": "made_up_study"}),
    ):
        path = tmp_path / f"{table}.xlsx"
        shutil.copyfile(TEMPLATE_PATH, path)
        with WorkbookEditor(path) as book:
            book.add_row(table, cell)
        with pytest.raises(AssertionError):
            run(path)


# -- the review before task 5 (one agent, 1a8380c..b94b87c, 2 Dec 2026) -------------


def _case_copy(tmp_path, edit):
    """A case workbook: the bench workbook, with one edit."""
    from contextlib import closing

    import openpyxl

    case = tmp_path / "case.xlsx"
    case.write_bytes(h.BENCH_WORKBOOK.read_bytes())
    with closing(openpyxl.load_workbook(case)) as book:
        edit(book)
        book.save(case)
    return case


def _first_row(book, table, sheet, where=lambda values: True):
    """The sheet, row number, header columns and values of a Table's first matching row."""
    from sketch2sim.optim.settings.catalogue import TABLES

    spec = next(t for t in TABLES if t.name == table)
    ws, _, _, headers = sheet._frame(book, table)
    for key, (row, values) in sheet._rows(book, spec).items():
        if where(values):
            return ws, row, headers, key, values
    raise AssertionError(f"no row of {table}")


def test_the_price_sheet_refuses_a_shared_row_whose_basis_differs(general_template, tmp_path):
    """Review finding 1: ``basis`` holds a value (NCV or HHV, the price basis, a sizing
    basis), so a shared wide row whose basis differs is refused, not taken as a text."""
    from tools.bench import p12b_price_sheet as sheet

    def other_basis(book):
        ws, row, headers, _, values = _first_row(book, "tbl_emissions", sheet)
        ws.cell(row, headers["basis"]).value = "HHV" if values["basis"] != "HHV" else "NCV"

    case = _case_copy(tmp_path, other_basis)
    with pytest.raises(sheet.Refused, match=r"tbl_emissions .*\['basis'\] differ"):
        sheet.make(general_template, case, tmp_path / "out.xlsx")
    assert "basis" not in sheet.TEXT_COLUMNS


def test_the_price_sheet_compares_a_long_row_on_its_unit_and_bounds(general_template, tmp_path):
    """Review finding 1 (its lesser point): a long row is the case's own when its value,
    unit, min or max differs, and is then copied with all of them; a source text alone
    is not a difference; a catalogue column that differs is refused."""
    from tools.bench import p12b_price_sheet as sheet

    def has_unit(values):
        return isinstance(values.get("unit"), str) and values["unit"].strip()

    found = {}

    def other_unit_and_source(book):
        ws, row, headers, key, values = _first_row(book, "tbl_sizing", sheet, has_unit)
        ws.cell(row, headers["unit"]).value = f"{values['unit']} per made-up case"
        ws.cell(row, headers["max"]).value = 123456
        found["unit"] = (key[0], f"{values['unit']} per made-up case")
        ws, row, headers, key, _ = _first_row(
            book, "tbl_sizing", sheet, lambda v: has_unit(v) and v["key"] != values["key"]
        )
        ws.cell(row, headers["source"]).value = "another wording of the same source"
        found["text"] = key[0]

    case = _case_copy(tmp_path, other_unit_and_source)
    out = tmp_path / "out.xlsx"
    log = sheet.make(general_template, case, out)
    key, unit = found["unit"]
    assert any(line.startswith(f"copied tbl_sizing {key} = ") for line in log)
    assert not any(line.startswith(f"copied tbl_sizing {found['text']} = ") for line in log)
    with closing_book(out) as book:
        ws, row, headers, _, values = _first_row(
            book, "tbl_sizing", sheet, lambda v: v.get("key") == key
        )
        assert values["unit"] == unit and values["max"] == 123456

    def other_category(book):
        ws, row, headers, _, values = _first_row(book, "tbl_sizing", sheet, has_unit)
        ws.cell(row, headers["category"]).value = f"{values['category']} (made up)"

    case = _case_copy(tmp_path, other_category)
    with pytest.raises(sheet.Refused, match=r"the catalogue columns \['category'\] differ"):
        sheet.make(general_template, case, tmp_path / "out2.xlsx")


def closing_book(path):
    from contextlib import closing

    import openpyxl

    return closing(openpyxl.load_workbook(path))


def test_readme_only_refuses_the_bench_workbook(capsys):
    """Review nit: ``--readme-only`` would write the general readme into the bench
    workbook; a bench build rewrites that workbook whole, so the command refuses it."""
    import runpy
    import sys

    before = h.BENCH_WORKBOOK.read_bytes()
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(sys, "path", sys.path.copy())
        main = runpy.run_path(str(BUILDER))["main"]
        with pytest.raises(SystemExit) as stop:
            main(["--readme-only", "--out", str(h.BENCH_WORKBOOK)])
    assert stop.value.code == 2
    assert "rebuild it whole with --cs4-bench" in capsys.readouterr().err
    assert h.BENCH_WORKBOOK.read_bytes() == before


def test_the_shipped_template_names_no_part_of_the_project():
    """Review nit: no cell of the shipped template names a part, a stream or a session of
    the sprint (a source says where a value comes from, not who proposed what)."""
    import re

    from sketch2sim.optim.settings import TEMPLATE_PATH

    pattern = re.compile(r"\bP12b?\b|\bA-S2\b|sprint stream|advising session", re.I)
    with closing_book(TEMPLATE_PATH) as book:
        found = [
            f"{ws.title}!{cell.coordinate}"
            for ws in book.worksheets
            for row in ws.iter_rows()
            for cell in row
            if isinstance(cell.value, str) and pattern.search(cell.value)
        ]
    assert found == []


def test_the_readme_words_the_scope_without_the_case_and_the_bench_keeps_its_text(
    general_template,
):
    """Amendment 19, 19.3, D5: the catalogue's text of ``tbl_capex_items.scope`` names no
    case, and ``readme_rows`` takes ``full_study=``; the two bench builds keep the
    original text, so the bench workbook stays the template's own bytes."""
    from sketch2sim.optim.settings.catalogue import readme_rows
    from tools.bench import cs4_settings_rows as bench

    key = ("tbl_capex_items", "scope")
    (scope,) = [row for row in readme_rows() if (row.table, row.key) == key]
    assert "cs4" not in scope.meaning.lower()
    assert len(readme_rows(full_study=True)) == len(readme_rows(full_study=False))
    with pytest.raises(TypeError):
        readme_rows(cs4_full_study=True)

    def meaning(path):
        with closing_book(path) as book:
            for row in book["readme"].iter_rows(values_only=True):
                if row[1:3] == key:
                    return row[7]
        raise AssertionError(f"no readme row {key} in {path}")

    assert meaning(general_template) == scope.meaning
    assert meaning(h.BENCH_WORKBOOK) == bench.README_MEANINGS[key] != scope.meaning


# -- the first point's interface (the advising session's ruling of 2 Dec 2026) --------

ABSENT = object()


def stand_in_point(**members):
    """A made-up first point with every member of E1's ``FirstPoint`` interface; a
    member given as ``ABSENT`` is left out, any other given member replaces the
    default."""
    from types import SimpleNamespace

    complete = {
        "x": {"made_up_variable": 1.0},
        "stages": 12,
        "quench_name": "Made-up tee",
        "quench_splits": (0.25, 0.75),
        "check_catalogue": lambda *args: None,
        "variables_identity": lambda *args: "0" * 64,
        "check_evaluator": lambda *args: None,
        "check_paths": lambda *args: None,
        "check_invocation": lambda *args: None,
    }
    complete.update(members)
    return SimpleNamespace(**{k: v for k, v in complete.items() if v is not ABSENT})


def construct_with_point(tmp_path, point):
    """Make E1 on the stand-in plant with a first point: the error that E1 raised (None
    when it was made), and the backend's calls after the session had started."""
    from sketch2sim.optim import evaluator as ev
    from sketch2sim.optim.variables import parse_variables

    from . import fake_hysys as fake
    from . import test_evaluator as plant

    backend = fake.FakeHysys()
    backend.add_case(plant.BASE)
    session = backend.session()
    session.start()
    started = len(backend.calls)
    folder = tmp_path / "search"
    folder.mkdir(parents=True, exist_ok=True)
    error = None
    try:
        ev.Evaluator(
            session=session, lookup=plant.stand_in(backend), base_case_path=plant.BASE,
            search_folder=folder, variables=parse_variables(plant.cs4_json()),
            inputs=plant.INPUTS, settings=plant.settings(), run_id="r-test",
            base_case_id="bc-test", manifest_sha256=plant.SHA,
            sleep=backend.clock.sleep, clock=backend.clock,
            search_settings=plant.SEARCH_SET, reporting_settings=plant.REPORTING_SET,
            bed_areas_m2=plant.AREAS, reference_flows_kgmole_h=plant.FLOWS,
            raw_reads=plant.RAW, first_e1_point=point,
        )  # fmt: skip
    except Exception as caught:  # noqa: BLE001 - the test reads what E1 raised
        error = caught
    return error, backend.calls[started:]


def test_a_fresh_interpreter_that_imports_evaluator_loads_no_m2_module():
    """Amendment 12, 12.3, point 3 (cc26aed): E1 imports no ``m2_*`` module."""
    import os
    import subprocess
    import sys

    code = (
        "import sys, sketch2sim.optim.evaluator\n"
        "names = [m.rsplit('.', 1)[-1] for m in sys.modules]\n"
        "print(sorted(n for n in names if n.startswith('m2_')))"
    )
    done = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, check=True,
        cwd=ROOT, env={**os.environ, "PYTHONPATH": str(ROOT)},
    )  # fmt: skip
    assert done.stdout.strip() == "[]", done.stdout


@pytest.mark.parametrize(
    "member",
    ["x", "stages", "quench_name", "quench_splits", "check_catalogue",
     "variables_identity", "check_evaluator", "check_paths", "check_invocation"],
)  # fmt: skip
def test_a_first_point_that_lacks_a_member_is_refused_before_any_backend_call(
    tmp_path, member
):
    """The ruling's condition (a): the three members that E1 reads at solve belong to
    the interface, so an object without one of them, or without any other member, is
    refused when E1 is made, before E1 makes any call of the backend."""
    from sketch2sim.optim import evaluator as ev

    error, calls = construct_with_point(tmp_path, stand_in_point(**{member: ABSENT}))
    assert isinstance(error, ev.EvaluatorError), error
    assert "a verified first-E1 point is required" in str(error)
    assert calls == []


@pytest.mark.parametrize(
    "wrong",
    [{"stages": True}, {"stages": "12"}, {"quench_name": 3},
     {"quench_splits": [0.25, 0.75]}],
)  # fmt: skip
def test_a_first_point_whose_solve_member_has_another_type_is_refused(tmp_path, wrong):
    from sketch2sim.optim import evaluator as ev

    error, calls = construct_with_point(tmp_path, stand_in_point(**wrong))
    assert isinstance(error, ev.EvaluatorError), error
    assert "a verified first-E1 point is required" in str(error)
    assert calls == []


def test_a_type_error_inside_a_points_check_passes_through(tmp_path):
    """The ruling's condition (b), third test: only a refusal (a ValueError) of a
    point's own check becomes an EvaluatorError; a TypeError there is a fault and
    passes."""
    from sketch2sim.optim import evaluator as ev

    def broken(*args):
        raise TypeError("made-up fault inside the point's check")

    def refusing(*args):
        raise ValueError("made-up refusal: a source is missing")

    point = stand_in_point(check_catalogue=broken)
    error, calls = construct_with_point(tmp_path, point)
    assert type(error) is TypeError and "made-up fault" in str(error)
    assert calls == []
    error, _ = construct_with_point(tmp_path, stand_in_point(check_catalogue=refusing))
    assert isinstance(error, ev.EvaluatorError) and "made-up refusal" in str(error)


# -- K7: a base row that fails on balance alone is costed by a second read --------------
# Amendment 18, K7, and the advising session's ruling of 2 Dec 2026, way (a): the gate
# measures no stage 2 after a failed stage 1, so E1 reads the solved case once more for
# the base row of a search whose gate fails on the label balance alone, and costs it; the
# gate's record stays as the gate wrote it.

BALANCE_ALONE_RECORDS = [
    ({"status": "ok", "failure_label": None, "hidden": {}}, False),
    (
        {
            "status": "failed",
            "failure_label": "balance",
            "hidden": {"purity_spec_met": True, "product_flow_kgmole_h": 4.0},
        },
        True,
    ),
    (
        {
            "status": "failed",
            "failure_label": "balance",
            "hidden": {"purity_spec_met": None, "product_flow_kgmole_h": -2.0},
        },
        True,
    ),
    ({"status": "failed", "failure_label": "balance", "hidden": {}}, True),
    ({"status": "failed", "failure_label": "balance"}, True),
    ({"status": "failed", "failure_label": "balance", "hidden": "no mapping"}, True),
    (
        {
            "status": "failed",
            "failure_label": "balance",
            "hidden": {"purity_spec_met": False, "product_flow_kgmole_h": 4.0},
        },
        False,
    ),
    (
        {
            "status": "failed",
            "failure_label": "balance",
            "hidden": {"purity_spec_met": True, "product_flow_kgmole_h": 0.0},
        },
        False,
    ),
    (
        {
            "status": "failed",
            "failure_label": "balance",
            "hidden": {"product_flow_kgmole_h": True},
        },
        True,
    ),
    ({"status": "failed", "failure_label": "sentinel", "hidden": {}}, False),
    ({"status": "failed", "failure_label": "spec_not_met", "hidden": {}}, False),
    ({"status": "ok", "failure_label": "balance", "hidden": {}}, False),
    ("not a record", False),
    (None, False),
]


@pytest.mark.parametrize(("record", "expected"), BALANCE_ALONE_RECORDS)
def test_e1s_rule_of_a_gate_that_fails_on_balance_alone(record, expected):
    """The ruling's condition 1: A-S1's four conditions (`plain_base.balance_only`)."""
    from sketch2sim.optim import evaluator as ev

    assert ev._fails_on_balance_alone(record) is expected


def test_e1s_rule_is_plain_bases_rule_where_the_tree_holds_both():
    """The ruling's condition 1: the same answer as A-S1's rule, in a tree that holds it."""
    from sketch2sim.optim import evaluator as ev

    plain_base = pytest.importorskip("sketch2sim.optim.plain_base")
    balance_only = getattr(plain_base, "balance_only", None)
    if balance_only is None:
        pytest.skip("this tree's plain_base holds no balance_only")
    for record, _ in BALANCE_ALONE_RECORDS:
        assert ev._fails_on_balance_alone(record) == balance_only(record), record


def three_objective_engine():
    """The stand-in cost engine of `test_evaluator`, with the third objective of the
    fixed frame added (made-up numbers)."""
    from . import test_evaluator as plant

    class Engine(plant.StubEngine):
        def __call__(self, **kwargs):
            out = super().__call__(**kwargs)
            out["metrics"]["co2e_kg_t"] = 409.0
            return out

    return Engine()


def evaluate_on_the_plant(folder, kind, *, request=None, before=None, engine=True):
    """One row of E1 on the stand-in plant, in the fake's region ``kind`` (None: no
    region): the base request unless ``request(backend, e)`` names another;
    ``before(backend, e)`` runs after E1 is made and before the evaluation."""
    from . import test_evaluator as plant

    regions = () if kind is None else (plant.region(kind),)
    extra = {"metrics_engine": three_objective_engine()} if engine else {}
    backend, e = plant.build(folder, regions=regions, **extra)
    try:
        if before is not None:
            before(backend, e)
        wanted = e.base_request() if request is None else request(backend, e)
        return e.evaluate(wanted).row
    finally:
        e.close()


def test_a_base_row_that_fails_on_balance_alone_is_costed_by_a_second_read(
    tmp_path, monkeypatch
):
    """The ruling's conditions 2 and 4: the row is costed, its record says so, and the
    gate's record is exactly the one the gate wrote; the launcher's frame takes it."""
    from sketch2sim.optim import evaluator as ev
    from sketch2sim.optim import hv_frame

    row = evaluate_on_the_plant(tmp_path / "k7", "balance_off")
    assert row["origin"] == "base"
    assert row["gate"]["status"] == "failed"
    assert row["gate"]["failure_label"] == "balance"
    assert row["balance_alone_second_read"] is True
    assert row["scale_factor"] > 0 and isinstance(row["raw"], dict)
    assert row["metrics"]["co2e_kg_t"] == 409.0
    hv_frame.fixed_frame(row["metrics"])  # the launcher's frame: no FrameError
    assert not ev.is_feasible(row) and not ev.converged(row)
    # the same row with the second read left out: the same gate record, and no costs
    monkeypatch.setattr(ev, "_fails_on_balance_alone", lambda record: False)
    plain = evaluate_on_the_plant(tmp_path / "plain", "balance_off")
    assert plain["gate"] == row["gate"]
    assert plain["scale_factor"] is None and plain["raw"] is None
    assert plain["metrics"] is None and "balance_alone_second_read" not in plain


@pytest.mark.parametrize(
    ("kind", "label"),
    [
        ("recycle_max_iterations", "recycle_unconverged"),
        ("column_cap", "column_unconverged"),
        ("no_product", "no_product"),
    ],
)
def test_a_base_row_that_fails_on_another_label_stays_uncosted(tmp_path, kind, label):
    row = evaluate_on_the_plant(tmp_path, kind)
    assert row["origin"] == "base" and row["gate"]["failure_label"] == label
    assert row["scale_factor"] is None and row["raw"] is None and row["metrics"] is None
    assert "balance_alone_second_read" not in row


def test_a_search_row_that_fails_on_balance_alone_stays_uncosted(tmp_path):
    """The ruling's condition 3, first choice: only the base row of a search."""
    from . import test_evaluator as plant

    def healthy_base(backend, e):
        assert e.evaluate(e.base_request()).row["gate"]["status"] == "ok"
        backend.regions = (plant.region("balance_off"),)

    row = evaluate_on_the_plant(
        tmp_path,
        None,
        before=healthy_base,
        request=lambda backend, e: plant.moved(e, origin="screening", H101_Tout=630.0),
    )
    assert row["origin"] == "screening" and row["gate"]["failure_label"] == "balance"
    assert row["scale_factor"] is None and row["raw"] is None and row["metrics"] is None
    assert "balance_alone_second_read" not in row


def test_a_base_row_without_a_cost_engine_gets_no_second_read(tmp_path):
    """With no cost engine there is nothing to cost, so E1 reads nothing more."""
    row = evaluate_on_the_plant(tmp_path, "balance_off", engine=False)
    assert row["gate"]["failure_label"] == "balance"
    assert row["scale_factor"] is None and row["raw"] is None
    assert "balance_alone_second_read" not in row


def test_a_com_error_of_the_second_read_gives_the_row_of_a_first_read_error(
    tmp_path, monkeypatch
):
    """The ruling's condition 5: the second read's COM error is the row's error, as the
    same error of the gate's own read is. A read is told by its caller: the gate's own
    read is made by ``run_gate``, the second by E1's ``_read_for_balance_alone`` (the
    solve's quiescence check reads snapshots too, and is left alone)."""
    import sys

    from sketch2sim.optim import gate

    from . import fake_hysys as fake

    real = gate.read_snapshot

    def failing_in(caller):
        def arm(backend, e):
            def read_snapshot(*args, **kwargs):
                if sys._getframe(1).f_code.co_name == caller:
                    raise fake.hysys_error(fake.E_FAIL)
                return real(*args, **kwargs)

            monkeypatch.setattr(gate, "read_snapshot", read_snapshot)

        return arm

    second = evaluate_on_the_plant(
        tmp_path / "second", "balance_off", before=failing_in("_read_for_balance_alone")
    )
    monkeypatch.setattr(gate, "read_snapshot", real)
    first = evaluate_on_the_plant(
        tmp_path / "first", "balance_off", before=failing_in("run_gate")
    )
    assert first["gate"]["failure_label"] == "com_error"
    assert first["gate"]["hidden"]["com_error"]["step"] == "read"
    assert second["gate"] == first["gate"]
    for row in (first, second):
        assert row["scale_factor"] is None and row["raw"] is None
        assert row["metrics"] is None and "balance_alone_second_read" not in row


# -- the chain's cost engine (amendment 19, 19.3, D1 and D6) ----------------------------


def without_bench_paths(out):
    """An engine output without the two entries that only the bench engine computes: the
    combustion potential of a purge (D6) and the strict class path beside the screening
    value."""
    out = json.loads(json.dumps(out))
    breakdown = out["e2_breakdown"]
    breakdown["co2e_kg_h"].pop("purge_combustion")
    breakdown.pop("capex_strict_MUSD")
    breakdown.pop("capex_strict_missing")
    out["flags"].pop("purge_combustion", None)
    return out


def assert_the_chain_engine_equals_the_bench_engine(chain, bench, b_out, c_out):
    from sketch2sim.optim import cost_engine

    assert without_bench_paths(c_out) == without_bench_paths(b_out)
    assert b_out["metrics"]["capex_MUSD"] is not None  # the comparison is not vacuous
    for key in ("capex_MUSD", "opex_MUSD_y", "co2e_kg_t"):
        if b_out["metrics"][key] is None:
            assert c_out["metrics"][key] is None
        else:
            assert c_out["metrics"][key] == pytest.approx(
                b_out["metrics"][key], rel=1e-6
            )
    assert c_out["e2_breakdown"]["co2e_kg_h"]["purge_combustion"] is None
    assert c_out["flags"]["purge_combustion"] == [cost_engine.FLAG_PURGE_NOT_COMPUTED]
    assert c_out["e2_breakdown"]["capex_strict_MUSD"] is None
    assert c_out["e2_breakdown"]["capex_strict_missing"] == [
        cost_engine.FLAG_STRICT_NO_TABLE
    ]
    assert chain.version == bench.version == cost_engine.SCREENING_VERSION
    assert list(chain.read_plan()) == list(bench.read_plan())
    assert chain.missing == bench.missing
    assert dict(chain.missing_by_objective) == dict(bench.missing_by_objective)
    assert dict(chain.conditional_missing_by_objective) == dict(
        bench.conditional_missing_by_objective
    )


def test_the_chain_engine_equals_the_bench_engine_on_the_development_plant(frozen):
    """D1: the chain's engine gives the development-shaped plant the bench engine's read
    plan, gaps and outputs at two points, but for the purge potential (D6: null and
    flagged) and the strict class path beside (a bench path)."""
    from sketch2sim.optim import cost_engine

    bench = development_engine(frozen)
    chain = development_engine(frozen, cost_engine)
    for k in range(2):
        raw = development_raw(bench)
        if k:
            raw["duties_kW"] = {key: v * 1.3 for key, v in raw["duties_kW"].items()}
        b_out = bench(results=raw, utilities=None, settings=frozen)
        c_out = chain(results=raw, utilities=None, settings=frozen)
        assert_the_chain_engine_equals_the_bench_engine(chain, bench, b_out, c_out)
    # The plan holds no binding or purge stream: the hash is not the bench engine's.
    assert chain.configuration_sha256 != bench.configuration_sha256


BENCH_RUNS = Path(os.environ.get("S2S_BENCH_RUNS", ROOT / "runs"))
"""The bench run folders (git-ignored; on machine A in the fork's ``runs``)."""


@pytest.mark.skipif(
    not (BENCH_RUNS / "cs4_s1_e1").is_dir() or not (BENCH_RUNS / "cs4_base_run6").is_dir(),
    reason="the stored bench point (row S1 and run 6's base folder) is not on this machine",
)
def test_the_chain_engine_equals_the_bench_engine_on_the_stored_bench_point():
    """D1: row S1's base row (``runs/cs4_s1_e1``, its frozen settings and run 6's base
    folder, read only) gives the bench engine its stored numbers again, and the chain's
    engine the same outputs but for D6 and the strict path beside."""
    import glob

    from sketch2sim.optim import cost_engine

    def load(path):
        return json.loads(Path(path).read_text(encoding="utf-8"))

    run, base = BENCH_RUNS / "cs4_s1_e1", BENCH_RUNS / "cs4_base_run6"
    (ledger,) = glob.glob(str(run / "search" / "*" / "evaluations.jsonl"))
    row = json.loads(Path(ledger).read_text(encoding="utf-8").splitlines()[0])
    assert row["origin"] == "base" and row["gate"]["status"] == "ok"
    settings = load(run / "settings_resolved.json")
    manifest, gate = load(base / "spec_manifest.json"), load(base / "gate_inputs.json")
    physical, record = load(base / "physical.json"), load(base / "d0_record.json")
    outs, engines = [], []
    for module in (metrics_engine, cost_engine):
        plan = module.plan_from_manifest(
            manifest,
            product=gate["product"]["component"],
            components=gate["component_order"],
            molecular_weights=gate["molecular_weights"],
            feeds=physical["feed_materials"],
            credited_streams=physical["credited_stream_ids"],
        )
        engine = module.MetricsEngine(
            settings=settings,
            plan=plan,
            cost_table=ss.build_cost_table(ss.units_from_d0(record)),
            costing_scope="screening",
            base_bed_volumes_m3=ss.base_bed_volumes(physical) or None,
        )
        utilities = {stream.key: stream.utility for stream in plan.energy_streams}
        outs.append(
            engine(
                results=row["raw"],
                utilities=utilities,
                settings=settings,
                scale_factor=row["scale_factor"],
            )
        )
        engines.append(engine)
    (b_out, c_out), (bench, chain) = outs, engines
    for key in ("capex_MUSD", "opex_MUSD_y", "co2e_kg_t"):
        assert b_out["metrics"][key] == pytest.approx(row["metrics"][key], rel=1e-6)
    assert_the_chain_engine_equals_the_bench_engine(chain, bench, b_out, c_out)


# -- the registry of a costing from outside the chain (amendment 19, 19.3, D2, way (a)) --


def test_the_registry_ships_empty_and_the_chain_engine_loads_no_bench_engine():
    """The advising session's ruling of 2 Dec 2026, 18:45, condition 1: in a fresh
    interpreter, importing ``metrics`` and the chain's ``cost_engine`` loads no
    ``metrics_engine``, and the registry is empty."""
    import os
    import subprocess
    import sys

    code = (
        "import sys\n"
        "from sketch2sim.optim import cost_engine, metrics\n"
        "print('sketch2sim.optim.metrics_engine' in sys.modules)\n"
        "print(metrics.registered_costing() is None)"
    )
    done = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, check=True,
        cwd=ROOT, env={**os.environ, "PYTHONPATH": str(ROOT)},
    )  # fmt: skip
    assert done.stdout.split() == ["False", "True"], done.stdout


def test_the_bench_engine_registers_its_labels_and_its_classes_at_import():
    """The ruling of 18:45: ``metrics_engine`` registers, at import, its search labels (the
    labels that E1 gives its workbooks today), its rule that selects a study's workbook,
    its engine class and its cost point."""
    from sketch2sim.optim import capex_costing

    registered = metrics.registered_costing()
    assert registered is not None
    label = registered["search_label"]
    study = {"run": {"run_name": {"value": "cs4_full_study"}}}
    assert label(study) == metrics_engine.FULL_STUDY_VERSION
    assert label({"capex_inputs": {}}) == metrics_engine.SCOPED_VERSION
    assert label({"run": {}}) is None
    assert registered["full_study_selected"] is metrics_engine.full_study_selected
    assert registered["engine_class"] is metrics_engine.MetricsEngine
    assert registered["cost_point"] is capex_costing.CostPoint
    assert registered["full_study_version"] == metrics_engine.FULL_STUDY_VERSION
    assert set(registered["scoped_versions"]) == {
        metrics_engine.SCOPED_VERSION,
        metrics_engine.FULL_STUDY_VERSION,
    }
    with pytest.raises(metrics.MetricsError):
        metrics.register_costing("not a mapping")


# -- D2: E1 reads the registry and names no bench module (amendment 19, 19.3, step (3)) --

STUDY_WORKBOOK = {"run": {"run_name": {"value": "cs4_full_study"}}}
"""The run name by which the bench engine's rule selects the study's workbook."""


def test_a_fresh_interpreter_with_evaluator_and_cost_engine_labels_as_the_chain():
    """The ruling of 18:45, condition 3, first test: importing ``evaluator`` and
    ``cost_engine`` loads no ``metrics_engine`` (nor the strict kernels), the registry is
    empty, and E1's label of a workbook is the chain's, its own ``EVALUATION_CODE_VERSION``,
    also for a workbook with ``capex_inputs`` and for the study's workbook."""
    import os
    import subprocess
    import sys

    code = (
        "import sys\n"
        "from sketch2sim.optim import cost_engine, evaluator, metrics\n"
        "strict = ('metrics_engine', 'sizing', 'capex_costing', 'column_hydraulics')\n"
        "print(sorted(m for m in strict if 'sketch2sim.optim.' + m in sys.modules))\n"
        "print(metrics.registered_costing() is None)\n"
        "print(evaluator._evaluation_code_version({'capex_inputs': {}}))\n"
        "print(evaluator._evaluation_code_version("
        "{'run': {'run_name': {'value': 'cs4_full_study'}}}))\n"
        "print(evaluator.EVALUATION_CODE_VERSION)"
    )
    done = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, check=True,
        cwd=ROOT, env={**os.environ, "PYTHONPATH": str(ROOT)},
    )  # fmt: skip
    loaded, empty, scoped, study, own = done.stdout.split("\n")[:5]
    assert loaded == "[]" and empty == "True", done.stdout
    assert scoped == study == own, done.stdout


def test_with_the_bench_engine_loaded_e1s_labels_are_the_present_ones():
    """The ruling of 18:45, condition 3, second test: with ``metrics_engine`` loaded, E1
    labels a workbook as it did before D2 (the frozen tests that pin the label hold)."""
    from sketch2sim.optim import evaluator as ev

    assert ev._evaluation_code_version({"capex_inputs": {}}) == metrics_engine.SCOPED_VERSION
    assert ev._evaluation_code_version(STUDY_WORKBOOK) == metrics_engine.FULL_STUDY_VERSION
    assert ev._evaluation_code_version({"run": {}}) == ev.EVALUATION_CODE_VERSION


def test_e1_admits_a_screening_engine_by_its_declared_scope_and_version(tmp_path, frozen):
    """D2: E1 admits a screening engine by its declared scope and version, not by its
    class; here an engine that is no instance of the bench engine's class (a stand-in that
    forwards to one) is admitted, and its row is costed as the bench engine's."""
    from . import test_capex_evaluator_integration as integ
    from . import test_evaluator as plant
    from .test_specification import make_plan

    (tmp_path / "plan").mkdir()
    plant_plan = make_plan(tmp_path / "plan", run3_acceptance=True)
    energy = integ.energy_plan(plant_plan, bind=False)
    table = ss.build_cost_table(ss.units_from_d0(plant_plan.d0.record))
    inner = metrics_engine.MetricsEngine(
        settings=frozen, plan=energy, cost_table=table, costing_scope="screening"
    )

    class Declared:
        """Not a ``metrics_engine.MetricsEngine``: it declares the scope and version."""

        def __getattr__(self, name):
            return getattr(inner, name)

        def __call__(self, **kwargs):
            return inner(**kwargs)

    engine = Declared()
    assert not isinstance(engine, metrics_engine.MetricsEngine)

    def lookup(world):
        return integ.standin_lookup(
            world, plant_plan, optional_pressure=integ.Reading(250.0, "kPa"),
            optional_top=integ.Reading(118.0, "C"),
        )  # fmt: skip

    utilities = {row.key: row.utility for row in energy.energy_streams}
    _, evaluator = plant.build(
        tmp_path / "e1", metrics_engine=engine, settings_data=frozen,
        raw_reads=inner.read_plan(), utilities=utilities, lookup=lookup,
    )  # fmt: skip
    with evaluator:
        row = evaluator.evaluate(evaluator.base_request()).row
    assert row["gate"]["status"] == "ok"
    assert row["e2_breakdown"]["capex_basis"] == "screening_estimate"
    assert row["metrics"]["capex_MUSD"] is not None


# -- D2, way 1 (the advising session's ruling of 2 Dec 2026, after 21:41): E1 knows the read
# groups of the chain's engine and those of a registered costing ------------------------

MADE_UP_READ = {
    "group": "made_up_liquid_volume_m3_h",
    "key": "made-up outlet",
    "object": "stream",
    "name": "Made-up outlet",
    "member": "MadeUpLiquidVolume",
    "unit": "m3/h",
    "components": None,
    "class": "extensive",
}
"""A read of a group that no engine knows (made-up names)."""


def test_a_chain_process_refuses_a_read_group_the_chain_engine_does_not_know():
    """The ruling's condition 2, first test: in a fresh interpreter that has loaded
    ``evaluator`` and ``cost_engine`` and no strict module, a read group that the chain's
    engine does not know is refused, as before D2."""
    import os
    import subprocess
    import sys

    code = (
        "import json, sys\n"
        "from sketch2sim.optim import cost_engine, evaluator\n"
        "strict = ('metrics_engine', 'sizing', 'capex_costing', 'column_hydraulics')\n"
        "print(sorted(m for m in strict if 'sketch2sim.optim.' + m in sys.modules))\n"
        "try:\n"
        "    evaluator._metrics_read_plan([json.loads(sys.argv[1])])\n"
        "    print('accepted')\n"
        "except evaluator.EvaluatorError as error:\n"
        "    print('refused' if 'unknown metrics read group' in str(error) else error)\n"
    )
    done = subprocess.run(
        [sys.executable, "-c", code, json.dumps(MADE_UP_READ)],
        capture_output=True, text=True, check=True,
        cwd=ROOT, env={**os.environ, "PYTHONPATH": str(ROOT)},
    )  # fmt: skip
    assert done.stdout.split("\n")[:2] == ["[]", "refused"], done.stdout


def test_a_bench_process_accepts_the_read_groups_its_engine_registers(monkeypatch):
    """The ruling's condition 2, second test: with the bench engine loaded, a group of its
    registered read members is accepted (here a made-up phase read added to its table, as
    the frozen study test adds one); without that group the same read is refused."""
    from sketch2sim.optim import evaluator as ev

    with pytest.raises(ev.EvaluatorError, match="unknown metrics read group"):
        ev._metrics_read_plan([MADE_UP_READ])
    monkeypatch.setitem(
        metrics_engine.PHASE_READS,
        MADE_UP_READ["group"],
        metrics_engine.PhaseRead(
            "liquid", "volume_m3_h", "MadeUpLiquidVolume", "m3/h", "extensive",
            "made-up test read", None,
        ),
    )  # fmt: skip
    plan = ev._metrics_read_plan([MADE_UP_READ])
    assert set(plan) == {MADE_UP_READ["group"]}
    from sketch2sim.optim import cost_engine

    assert MADE_UP_READ["group"] not in cost_engine.costing_read_members()


# -- D4 (amendment 19, 19.3; 19A, C2; the advising session's ruling (a) of 2 Dec, about
# 21:53): the approvals of the cs4 study moved from the loader's C0 to the bench check
# tools/bench/cs4_settings_rows.py::check_cs4_purchases, which every bench build runs on the
# workbook it wrote; no chain module calls it.


def test_the_bench_workbooks_keep_every_approval_of_the_cs4_study(tmp_path):
    """The bench workbook, loaded through C0 and read as a file, and a fresh full-study
    build break no approval; every scoped purchase of the bench has an approved class."""
    from tools.bench import cs4_settings_rows as bench

    assert bench.cs4_purchase_problems(h.loaded_template(tmp_path)) == []
    rows = bench.workbook_capex_rows(h.BENCH_WORKBOOK)["capex_inputs"]
    assert (len(rows["items"]), len(rows["sizing"])) == (16, 7)
    assert {r["item"] for r in rows["items"] if r["scope"] == "cs4"} == set(
        bench.CS4_PURCHASE_CLASSES
    )
    assert bench.check_built_workbook(h.BENCH_WORKBOOK) is None
    study = build_template(tmp_path / "study.xlsx", cs4_full_study=True)
    assert bench.cs4_purchase_problems(bench.workbook_capex_rows(study)) == []


def test_c0_accepts_a_broken_cs4_approval_that_the_bench_check_refuses(tmp_path):
    """The stated limit of the bench path (ruling (a)): C0 no longer refuses a hand-edited
    cs4 row for an approval. The bench check refuses it, in the loaded data and in the
    file, with the texts that C0 gave before D4 and a header of its own."""
    from sketch2sim.optim import settings
    from tools.bench import cs4_settings_rows as bench

    from .test_capex_settings import TIME, cell, fill

    def edit(book):
        # V-101 bought as a vertical vessel (the same form and pressure profile, so every
        # general check holds) and a worked fill of V-103 (an approved assumption).
        cell(book, "tbl_capex_items", {"item": "V-101"}, "equipment_class").value = (
            "Pressure vessels: Vertical"
        )
        fill_row = {"item_or_service": "V-103", "quantity": "working_fill_fraction"}
        cell(book, "tbl_capex_sizing", fill_row, "basis").value = "worked"

    path = fill(h.BENCH_WORKBOOK, tmp_path / "edited.xlsx", edit)
    data = settings.load_settings(path, now=TIME).data
    for check, argument in (
        (bench.check_cs4_purchases, data),
        (bench.check_built_workbook, path),
    ):
        with pytest.raises(bench.Cs4ApprovalError) as refused:
            check(argument)
        assert [problem.message for problem in refused.value.problems] == [
            "the selected cs4 purchase V-101 uses Pressure vessels: Horizontal",
            "the approved sizing basis for this service is working_fill_fraction, "
            "project_assumption",
        ]
        assert str(refused.value).startswith(bench.Cs4ApprovalError.header)
        assert isinstance(refused.value, settings.SettingsError)


def test_the_bench_build_refuses_a_broken_cs4_row_and_keeps_the_last_good_workbook(
    tmp_path,
):
    """The bench build checks the workbook it wrote before it moves it into place: with
    the bench rows as they are it writes the workbook; with two purchases whose classes
    are swapped (the set of classes stays the checked one) it raises the bench check's
    error, and the last good workbook stays as it was, with no file left beside it."""
    import runpy
    import sys

    from tools.bench import cs4_settings_rows as bench

    original = bench.capex_items

    def swapped_vessels(*args):
        rows = original(*args)
        by_item = {row["item"]: row for row in rows}
        first, second = by_item["V-101"], by_item["V-102"]
        first["equipment_class"], second["equipment_class"] = (
            second["equipment_class"],
            first["equipment_class"],
        )
        return rows

    out = tmp_path / "bench.xlsx"
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(sys, "path", sys.path.copy())
        main = runpy.run_path(str(BUILDER))["main"]
        assert main(["--cs4-bench", "--out", str(out)]) == 0
        good = out.read_bytes()
        patch.setattr(bench, "capex_items", swapped_vessels)
        with pytest.raises(
            bench.Cs4ApprovalError,
            match="the selected cs4 purchase V-101 uses Pressure vessels: Horizontal",
        ):
            main(["--cs4-bench", "--out", str(out)])
    assert out.read_bytes() == good
    assert sorted(path.name for path in tmp_path.iterdir()) == ["bench.xlsx"]


def test_the_bench_check_reads_a_file_as_c0_reads_it(tmp_path):
    """Review finding 1: the bench check reads a workbook file through C0's own reader,
    so a spelling that C0 accepts (a basis in capitals) reads in its canonical form, and
    the file and the loaded data give the same verdict."""
    from sketch2sim.optim import settings
    from tools.bench import cs4_settings_rows as bench

    from .test_capex_settings import TIME, cell, fill

    key = ("V-103", "working_fill_fraction")

    def spelled(book):
        row = {"item_or_service": key[0], "quantity": key[1]}
        cell(book, "tbl_capex_sizing", row, "basis").value = "PROJECT_ASSUMPTION"

    path = fill(h.BENCH_WORKBOOK, tmp_path / "spelled.xlsx", spelled)
    loaded = settings.load_settings(path, now=TIME).data
    read = bench.workbook_capex_rows(path)
    (row,) = [
        r
        for r in read["capex_inputs"]["sizing"]
        if (r["item_or_service"], r["quantity"]) == key
    ]
    assert row["basis"] == "project_assumption"
    assert bench.cs4_purchase_problems(read) == bench.cs4_purchase_problems(loaded) == []
    assert bench.check_built_workbook(path) is None


def test_no_chain_module_names_or_loads_the_bench_check():
    """Ruling (a): the bench check is called by the bench build, A-S2's bench tools and
    the bench tests, never by a chain module. No module of the package names the bench
    module or its check, and a fresh interpreter that loads the settings loader (C0), E1
    and the chain's cost engine loads no bench module; C0's module keeps no cs4 name."""
    import subprocess
    import sys

    words = (b"cs4_settings_rows", b"check_cs4_purchases", b"CS4_PURCHASE_CLASSES")
    named = [
        str(path.relative_to(ROOT))
        for path in sorted((ROOT / "sketch2sim").rglob("*.py"))
        if any(word in path.read_bytes() for word in words)
    ]
    assert named == []
    code = (
        "import sys\n"
        "from sketch2sim.optim import cost_engine, evaluator, settings\n"
        "from sketch2sim.optim.settings import capex_inputs\n"
        "print(sorted(m for m in sys.modules if m == 'tools' or m.startswith('tools.')))\n"
        "print(sorted(n for n in vars(capex_inputs) if 'cs4' in n.lower()))"
    )
    done = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, check=True,
        cwd=ROOT, env={**os.environ, "PYTHONPATH": str(ROOT)},
    )  # fmt: skip
    assert done.stdout.split("\n")[:2] == ["[]", "[]"], done.stdout


def test_the_rows_put_to_a_ruling_carry_their_mark_in_the_shipped_template():
    """Review R48 (REVIEW_C at 182f17f) and the advising session's word of 2 Dec, about
    23:58, item 1 (a): the source cells of the two drive efficiencies (``sizing!H17`` and
    ``H18``) carry the mark for a ruling that c652aa7 had deleted (without the names of the
    sprint's parts, which ``test_the_shipped_template_names_no_part_of_the_project`` keeps
    out), and their values stay as shipped (ruled, item 1 (b)). The HP steam latent heat
    (the HP Steam row of ``tbl_utilities``) is ruled by Haochen's word of 3 Dec, about
    00:01 (point 9): the value of the steam table that its source cell cites, with no
    mark left; the bench workbook keeps its own value."""
    from sketch2sim.optim.settings import TEMPLATE_PATH

    from .test_capex_settings import cell

    keys = ("electric_drive_efficiency_compressor", "electric_drive_efficiency_pump")
    with closing_book(TEMPLATE_PATH) as book:
        drives = [cell(book, "tbl_sizing", {"key": key}, "source") for key in keys]
        values = [cell(book, "tbl_sizing", {"key": key}, "value").value for key in keys]
        steam = {
            column: cell(book, "tbl_utilities", {"utility": "HP Steam"}, column).value
            for column in ("source", "latent_heat_kJ_kg")
        }
    assert [(one.parent.title, one.coordinate) for one in drives] == [
        ("sizing", "H17"),
        ("sizing", "H18"),
    ]
    for one in drives:
        assert "a rule by shaft power is proposed for a ruling" in one.value
    assert values == [0.90, 0.86]
    assert "saturation enthalpy difference at 42.013 bar absolute" in steam["source"]
    assert "for a ruling" not in steam["source"]
    assert steam["latent_heat_kJ_kg"] == 1698.0
    with closing_book(h.BENCH_WORKBOOK) as book:
        bench = cell(book, "tbl_utilities", {"utility": "HP Steam"}, "latent_heat_kJ_kg")
        assert bench.value == 1699.3


def test_the_general_scope_is_the_loaders_constant_and_the_templates_value():
    """Review R50 (A-S1's request of 3 Dec, about 00:17): the settings loader names the
    general scope in one constant, ``capex_inputs.GENERIC_SCOPE``, its general sizing
    basis uses it, and the shipped template's general rows carry it."""
    from sketch2sim.optim.settings import TEMPLATE_PATH, capex_inputs

    from .test_capex_settings import table, values

    assert capex_inputs.GENERIC_SCOPE == "generic"
    assert {key[0] for key in capex_inputs.SIZING_BASIS} == {capex_inputs.GENERIC_SCOPE}
    with closing_book(TEMPLATE_PATH) as book:
        sheet, region = table(book, "tbl_capex_sizing")
        rows = values(sheet, region.ref)
    assert {row["scope"] for row in rows} == {capex_inputs.GENERIC_SCOPE}


# -- review R54 and R55 (amendment 23, 23.4 items 21 and 22, and 23.8, A-S2 items 3 and
# 4; the advising session's ruling of 3 Dec 2026, about 02:35): E1 on an empty registry
# with the chain's engine, and the two engines compared off cs4's shape, tags and bench
# workbook ------------------------------------------------------------------------------

R54_CHILD = r'''
import json
import math
import shutil
import sys
from pathlib import Path
from types import SimpleNamespace

from sketch2sim.optim import cost_engine, metrics, specification
from sketch2sim.optim import evaluator as e1
from sketch2sim.optim import screening_sizing as ss
from sketch2sim.optim.settings import TEMPLATE_PATH, load_settings, settings_sha256
from tests.optim import fake_hysys as fake
from tests.optim import test_evaluator as plant
from tests.optim.conftest import FIXED_NOW, fill_run
from tests.optim.test_specification import make_plan

# The autouse guard of the test modules does not reach this process: it enters the guard
# itself before E1 is built and closes it at its end.
guard = fake.guard_real_hysys()
next(guard)
try:
    folder, study_run_name = Path(sys.argv[1]), sys.argv[2]
    (folder / "plan").mkdir()
    plant_plan = make_plan(folder / "plan", run3_acceptance=True)

    # The shipped general template, its run named as the study by the bench engine's
    # rule; a made-up purity floor in place of conftest's.
    workbook = folder / "optim_settings.xlsx"
    shutil.copyfile(TEMPLATE_PATH, workbook)
    fill_run(workbook, run_name=study_run_name, purity_min=0.991)
    settings = load_settings(workbook, now=FIXED_NOW).data
    settings["sha256"] = settings_sha256(settings)

    energy = cost_engine.plan_from_manifest(
        specification._thaw(plant_plan.manifest),
        product="Benzene",
        components=plant_plan.gate_inputs.component_order,
        molecular_weights=plant_plan.gate_inputs.molecular_weights,
        feeds={"S1": "toluene", "S3": "hydrogen"},
        credited_streams=("S16", "S17", "S19"),
    )
    engine = cost_engine.MetricsEngine(
        settings=settings,
        plan=energy,
        cost_table=ss.build_cost_table(ss.units_from_d0(plant_plan.d0.record)),
        costing_scope="screening",
    )

    class Reading:
        def __init__(self, value, unit):
            self.value, self.unit, self.IsKnown = value, unit, True

        def GetValue(self, unit):
            assert unit == self.unit
            return self.value

    class WithRead:
        def __init__(self, original, **readings):
            object.__setattr__(self, "original", original)
            object.__setattr__(self, "readings", readings)

        def __getattr__(self, name):
            if name in self.readings:
                return self.readings[name]
            return getattr(self.original, name)

        def __setattr__(self, name, value):
            setattr(self.original, name, value)

    def lookup_for(world):
        # The shape of test_capex_evaluator_integration.standin_lookup (that module loads
        # the bench engine, so this process does not import it), with made-up readings.
        original = plant.stand_in(world)

        def lookup(word, name):
            if word == "column_flowsheet":
                column = original(word, name)

                def tray(key):
                    assert key == "Main Tower"
                    return WithRead(
                        column.Operations.Item(key),
                        TopStageTemperature=Reading(118.0, "C"),
                    )

                return WithRead(
                    column,
                    Operations=SimpleNamespace(Item=tray),
                    EnergyStreams=SimpleNamespace(
                        Item=lambda n: world.lookup("energy_stream", n)
                    ),
                )
            if word == "energy_stream" and name not in fake.ENERGY_STREAMS:
                return SimpleNamespace(HeatFlow=Reading(0.0, "kW"))
            if word != "stream":
                return original(word, name)
            assert name in plant_plan.lookup_names["stream"]
            if name in fake.STREAMS:
                stream = original(word, name)
            else:
                stream = SimpleNamespace(
                    MolarFlow=Reading(0.0, "kgmole/h"),
                    Temperature=Reading(27.0, "C"),
                    ComponentMolarFlowValue=(0.0,) * 4,
                    ComponentMolarFractionValue=(0.0,) * 4,
                )
            reads = {
                "Pressure": Reading(253.0, "kPa")
                if name == "Liquid Feed"
                else Reading(100.0, "kPa")
            }
            temperatures = {
                "Liquid Feed": 65.0,
                "Column Feed": 92.0,
                "Benzene Product": 80.0,
                "Benzene": 44.0,
            }
            if name in temperatures:
                reads["Temperature"] = Reading(temperatures[name], "C")
            return WithRead(stream, **reads)

        return lookup

    _, evaluator = plant.build(
        folder / "e1",
        metrics_engine=engine,
        settings_data=settings,
        raw_reads=engine.read_plan(),
        utilities={row.key: row.utility for row in energy.energy_streams},
        lookup=lookup_for,
    )
    with evaluator:
        row = evaluator.evaluate(evaluator.base_request()).row
    out = {
        "bench_modules": sorted(m for m in sys.modules if m.endswith("metrics_engine")),
        "registered": metrics.registered_costing() is not None,
        "full_study": evaluator._full_study,
        "status": row["gate"]["status"],
        "capex_basis": row["e2_breakdown"]["capex_basis"],
        "capex": row["metrics"]["capex_MUSD"],
        "label": evaluator.search_identity.evaluation_code_version,
        "own": e1.EVALUATION_CODE_VERSION,
    }
    print(json.dumps(out))
    assert out["bench_modules"] == [], out
    assert metrics.registered_costing() is None, out
    assert out["full_study"] is False, out
    assert out["status"] == "ok", out
    assert out["capex_basis"] == "screening_estimate", out
    capex = out["capex"]
    assert isinstance(capex, float) and math.isfinite(capex) and capex > 0, out
    assert out["label"] == out["own"], out
finally:
    guard.close()
'''


def test_e1_in_a_chain_process_takes_the_chain_engine_and_no_study(tmp_path):
    """Review R54. In a fresh interpreter that never loads the bench engine, so that no
    costing is registered (how the chain runs once the bench engine leaves the search),
    E1 takes the chain's own engine, ``cost_engine.MetricsEngine``, costs the base row
    with the screening estimate, and takes a workbook named as the study for no study:
    the search keeps E1's own label. The child asserts this itself. An E1 whose screening
    admission required a registered costing refuses that engine here, so this test fails
    on it.

    A part test on bench input (the ruling of 3 Dec, about 02:35, point 2): E1 runs on
    the one E1 stand-in world, ``test_evaluator``'s cs4-shaped fake HYSYS plant (cs4's
    unit and component names; ``build`` reads the fixture
    ``tests/optim/fixtures/cs4_inputs/variables.json``; the D0 record is the tracked cs4
    sample). The small plant of ``a_s2_helpers.py`` has no E1 world. The full-study run
    name is the bench engine's rule, which the test shows to be without effect in a chain
    process."""
    import subprocess
    import sys

    study_name = STUDY_WORKBOOK["run"]["run_name"]["value"]
    # In a bench process this workbook is the study's, by the bench engine's rule.
    assert metrics_engine.full_study_selected(STUDY_WORKBOOK)
    done = subprocess.run(
        [sys.executable, "-c", R54_CHILD, str(tmp_path), study_name],
        capture_output=True, text=True, cwd=ROOT,
        env={**os.environ, "PYTHONPATH": str(ROOT)},
    )  # fmt: skip
    assert done.returncode == 0, done.stderr[-4000:]
    out = json.loads(done.stdout.strip().splitlines()[-1])
    assert out["bench_modules"] == [] and out["registered"] is False, out
    assert out["full_study"] is False and out["status"] == "ok", out
    assert out["capex_basis"] == "screening_estimate" and out["capex"] > 0, out
    assert out["label"] == out["own"], out


SMALL_ENERGY = (
    ("PUMP", "PUMP", "Q-P", "Electricity", "power_kW", "pumpop"),
    ("HEATER", "HEATER", "Q-H", "LP Steam", "duties_kW"),
    ("COMP", "COMP", "Q-K", "Electricity", "power_kW", "compressor"),
    ("COOLER", "COOLER", "Q-C", "Cooling Water", "duties_kW"),
    ("COLUMN/cond", "COLUMN", "Q-Cond", "Cooling Water", "duties_kW"),
    ("COLUMN/reb", "COLUMN", "Q-Reb", "LP Steam", "duties_kW"),
)
REACTOR_ENERGY = (
    ("PUMP", "PUMP", "Q-CP", "Electricity", "power_kW", "pumpop"),
    ("HEATER", "HEATER", "Q-CH", "LP Steam", "duties_kW"),
    ("CHILLER", "CHILLER", "Q-PC", "Cooling Water", "duties_kW"),
)
MADE_UP_HEATING_VALUES = (("Light", 800.0), ("Heavy", 1500.0))
"""Made-up molar heating values (kJ/mol, on HHV, the basis of the template's fuel price) of
the small plants' two made-up components; the general template holds no heating value."""
R55_RUN = {
    "run_name": "small_plants",
    "production_target": 20_000,
    "product_name": "Light",
    "purity_min": 0.93,
}
"""R55's made-up run inputs (all four, so that none of conftest's is left)."""
R55_STAND_IN_T_C = 27.0
R55_STAND_IN_FLOW_KMOL_H = 0.13
"""R55's own stand-ins for a stream that its readings do not name, in place of the
defaults of ``raw_for``."""


def general_settings(folder):
    """The shipped general template, passed to ``loaded_template`` explicitly (its default
    is the cs4 bench workbook), with R55's made-up run inputs and heating values in the
    temporary copy only, loaded through C0: the engines' frozen settings."""
    from sketch2sim.optim.settings import TEMPLATE_PATH

    rows = [
        {"component": component, "value": value, "unit": "kJ/mol", "basis": "HHV",
         "source": "Made-up value of a test.", "source_year": 2026}
        for component, value in MADE_UP_HEATING_VALUES
    ]  # fmt: skip
    data = h.loaded_template(
        folder, TEMPLATE_PATH, run=R55_RUN, rows={"tbl_heating_values": rows}
    )
    data["sha256"] = settings_sha256(data)
    assert set(data["heating_values"]) == {"Light", "Heavy"}
    return data


def small_plan_of(module, *, credited=True):
    gas = module.StreamPlan("GAS", "Gas product", ("Light", "Heavy"))
    return module.EnginePlan(
        product="Light",
        components=("Light", "Heavy"),
        molecular_weights=dict(h.SMALL_WEIGHTS),
        energy_streams=tuple(module.EnergyStreamPlan(*row) for row in SMALL_ENERGY),
        feeds=(module.StreamPlan("FEED", "Feed", ("Heavy", "Light"), "made_up_feed"),),
        credited_streams=(gas,) if credited else (),
        units=("COLUMN", "COMP", "COOLER", "FLASH", "HEATER", "PUMP", "VALVE"),
        columns={"COLUMN": (21, True)},
        compressor_efficiency={"COMP": 0.73},
    )


def reactor_plan_of(module):
    return module.EnginePlan(
        product="Heavy",
        components=("Light", "Heavy"),
        molecular_weights=dict(h.SMALL_WEIGHTS),
        energy_streams=tuple(module.EnergyStreamPlan(*row) for row in REACTOR_ENERGY),
        feeds=(module.StreamPlan("FEED", "Charge", ("Heavy", "Light"), "made_up_feed"),),
        credited_streams=(),
        units=("CHILLER", "CONVERTER", "HEATER", "KNOCKOUT", "PUMP"),
    )


def r55_point(engine, *, temperatures, pressures, default_kPa, flows, duties, powers, product):
    """A point of R55: every read of the engine's plan from R55's own readings, and R55's
    stand-ins where they name no stream (no default reading of ``raw_for`` is used)."""
    reads = list(engine.read_plan())
    stand_in_t = {
        e["name"]: R55_STAND_IN_T_C
        for e in reads
        if e["group"] in ("stream_T_C", "costing_stream_T_C")
    }
    every_flow: dict[str, dict[str, float]] = {}
    for e in reads:
        if e["group"] == "component_flows_kgmole_h":
            every_flow.setdefault(e["name"], {})[e["components"][0]] = R55_STAND_IN_FLOW_KMOL_H
    for stream, components in flows.items():
        every_flow.setdefault(stream, {}).update(components)
    return raw_for(
        engine, temperatures={**stand_in_t, **temperatures},
        pressures=lambda name: pressures.get(name, default_kPa), flows=every_flow,
        duties=duties, powers=powers, product=product,
    )  # fmt: skip


def small_point(engine):
    """The small plant's readings (``a_s2_helpers``' SMALL_* constants), with R55's own
    made-up values where the match check of the ruling's point 12 named a constant."""
    return r55_point(
        engine,
        temperatures={**h.SMALL_T, "Gas out": 151.0, "Gas product": 49.0},
        pressures={**h.SMALL_P, "Feed P": 1101.0}, default_kPa=320.0,
        flows={**h.SMALL_FLOWS, "Light": {"Light": 49.0, "Heavy": 1.3},
               "Feed": {"Light": 90.0, "Heavy": 50.0},
               "Gas product": {"Light": 38.0, "Heavy": 2.0}},
        duties=h.SMALL_DUTIES, powers=h.SMALL_POWERS,
        product={"light_mass_flow_kg_h": 2000.0, "x_light": 0.97},
    )  # fmt: skip


def reactor_point(engine):
    """The small reactor plant's readings (REACTOR_* constants), with R55's own made-up
    values where the match check named a constant."""
    return r55_point(
        engine,
        temperatures={**h.REACTOR_T, "Converted": 153.0},
        pressures=dict(h.REACTOR_P), default_kPa=800.0,
        flows={**h.REACTOR_FLOWS, "Crude": {"Light": 37.0, "Heavy": 60.0},
               "Charge": {"Light": 40.0, "Heavy": 60.0}},
        duties=h.REACTOR_DUTIES, powers={"PUMP": 4.3},
        product={"heavy_mass_flow_kg_h": 6000.0, "x_heavy": 0.97},
    )  # fmt: skip


def test_the_chain_engine_equals_the_bench_engine_off_cs4s_shape_and_workbook(tmp_path):
    """Review R55: D1's one comparison also off cs4's shape, tags and bench workbook, on
    the two invented plants (the small plant has no bed, and a held bed needs one). On the
    shipped general template (with made-up run inputs and heating values), the chain's
    engine gives the bench engine's outputs, but for the purge potential (D6) and the
    strict path beside: on the small plant with the utilities given, a credited stream and
    given material classes, and on the small reactor plant with a bed held at the base
    folder's volume and a scale factor, at two points each. The credit is taken off the
    small plant's OpEx. The comparison fails when the copied branch of ``cost_engine.py``
    for any of these four inputs is changed."""
    from sketch2sim.optim import cost_engine

    settings = general_settings(tmp_path)
    small = ss.build_cost_table(ss.units_from_d0(h.small_plant_record()))
    given = {u: ss.STAINLESS_STEEL for u, specs in small.items() if not isinstance(specs, str)}
    reactor = ss.build_cost_table(ss.units_from_d0(h.small_reactor_record()))
    held = ss.base_bed_volumes(
        h.stand_in_physical(
            [{"hysys_name": h.REACTOR_BED, "outlet": "Converted", "area_m2": 0.8,
              "void_fraction": 0.47, "volume_m3": h.REACTOR_BED_VOLUME_M3}]
        )
    )  # fmt: skip
    cases = (
        (small_plan_of, small_point, small, {"material_classes": given}, (None, None)),
        (reactor_plan_of, reactor_point, reactor, {"base_bed_volumes_m3": held}, (1.25, 0.8)),
    )
    first_small = None
    for plan_of, point, table, keywords, scales in cases:
        bench, chain = (
            module.MetricsEngine(
                settings=settings, plan=plan_of(module), cost_table=table,
                costing_scope="screening", **keywords,
            )
            for module in (metrics_engine, cost_engine)
        )  # fmt: skip
        utilities = {s.key: s.utility for s in plan_of(cost_engine).energy_streams}
        for k, scale in enumerate(scales):
            raw = point(bench)
            if k:
                raw["duties_kW"] = {key: v * 1.3 for key, v in raw["duties_kW"].items()}
            b_out, c_out = (
                engine(results=raw, utilities=utilities, settings=settings,
                       scale_factor=scale)
                for engine in (bench, chain)
            )  # fmt: skip
            assert_the_chain_engine_equals_the_bench_engine(chain, bench, b_out, c_out)
            assert "plan" not in c_out["flags"]  # the utilities were given
            if plan_of is small_plan_of:
                assert c_out["e2_breakdown"]["screening_material_basis"] == "given"
                assert c_out["metrics"]["opex_MUSD_y"] is not None, c_out["flags"]
                if not k:
                    first_small = c_out
            else:
                item = c_out["e2_breakdown"]["capex_screening_items"]["CONVERTER"]
                assert item["size"] == pytest.approx(h.REACTOR_BED_VOLUME_M3 * scale)
    # The credited stream's heating value at the fuel price is taken off the small plant's
    # OpEx: the same point without the credited stream costs that credit more.
    credit = first_small["e2_breakdown"]["credit_MUSD_y"]
    assert set(credit) == {"GAS"} and credit["GAS"] > 0, credit
    plain = cost_engine.MetricsEngine(
        settings=settings, plan=small_plan_of(cost_engine, credited=False),
        cost_table=small, costing_scope="screening", material_classes=given,
    )  # fmt: skip
    utilities = {s.key: s.utility for s in small_plan_of(cost_engine).energy_streams}
    without = plain(results=small_point(plain), utilities=utilities, settings=settings)
    assert without["e2_breakdown"]["credit_MUSD_y"] == {}
    assert first_small["metrics"]["opex_MUSD_y"] == pytest.approx(
        without["metrics"]["opex_MUSD_y"] - credit["GAS"], rel=1e-9
    )


# -- E1's plausibility bound, K = 100 (amendment 47; Haochen's word of 3 Dec 2026) ------
#
# On the fake plant of `test_evaluator` with its stub cost engine, whose energy per tonne
# is set before each evaluation. Every number is made up.


def energy_engine():
    """The stub cost engine of `test_evaluator`, its ``energy_GJ_t`` set by the test."""
    from . import test_evaluator as plant

    class Engine(plant.StubEngine):
        version = "a-s2-energy-bound-1"
        energy = 5.9

        def __call__(self, **kwargs):
            out = super().__call__(**kwargs)
            out["metrics"]["energy_GJ_t"] = self.energy
            return out

    return Engine()


def bound_plant(tmp_path, *, base_energy=2.0, **kw):
    """E1 on the fake plant with the energy stand-in, and its base row evaluated with
    ``base_energy`` (None: the engine gives no energy for it)."""
    from . import test_evaluator as plant

    engine = energy_engine()
    backend, e = plant.build(tmp_path, metrics_engine=engine, **kw)
    engine.energy = base_energy
    base = e.evaluate(e.base_request()).row
    return backend, e, engine, base


def at(e, engine, energy, *, origin="screening", **x):
    """One row at a moved x (H101_Tout 630 when no variable is named) with ``energy``."""
    from . import test_evaluator as plant

    engine.energy = energy
    return e.evaluate(plant.moved(e, origin=origin, **(x or {"H101_Tout": 630.0}))).row


def check(e, engine, energy, origin, verifies):
    """One check row of ``verifies`` with ``energy``."""
    engine.energy = energy
    return e.evaluate(e.check_request(origin, verifies)).row


def test_the_bound_keeps_k_times_the_base_and_fails_a_point_above_it(tmp_path):
    import math

    from sketch2sim.optim import evaluator as ev

    assert ev.ENERGY_PLAUSIBILITY_K == 100.0
    above = math.nextafter(200.0, math.inf)
    _, e, engine, base = bound_plant(tmp_path, base_energy=2.0)
    with e:
        kept = at(e, engine, 200.0, H101_Tout=630.0)
        failed = at(e, engine, above, H101_Tout=620.0)
    assert base["gate"]["status"] == "ok" and "energy_bound" not in base["gate"]
    assert kept["gate"]["status"] == "ok" and "energy_bound" not in kept["gate"]
    assert kept["metrics"]["energy_GJ_t"] == 200.0 and kept["derived"] is not None
    gate = failed["gate"]
    assert gate["status"] == "failed"
    assert gate["failure_label"] == ev.IMPLAUSIBLE_ENERGY == "implausible_energy"
    assert ev.IMPLAUSIBLE_ENERGY != ev.SIZING_FAILED
    assert gate["energy_bound"] == {
        "K": 100.0,
        "quantity": "energy_GJ_t",
        "energy_GJ_t": above,
        "base_energy_GJ_t": 2.0,
        "base_eval_id": base["eval_id"],
        "ratio": above / 2.0,
    }
    assert gate["energy_bound"]["ratio"] > 100.0
    # the rest of the gate record stays as the gate wrote it
    assert isinstance(gate["slacks"], dict) and isinstance(gate["hidden"], dict)
    # no objective value; the reads, the scale factor and E2's breakdown kept as evidence
    assert failed["metrics"] is None and failed["derived"] is None
    assert isinstance(failed["raw"], dict) and failed["raw"]["duties_kW"]
    assert failed["scale_factor"] > 0 and failed["e2_breakdown"] is not None


def test_the_base_row_is_exempt_and_a_check_of_it_is_compared(tmp_path, monkeypatch):
    from sketch2sim.optim import evaluator as ev

    # A stored base value far below the base row's own: only the origin exempts it.
    real = ev._energy_bound_base
    monkeypatch.setattr(ev, "_energy_bound_base", lambda rows, case: ({"eval_id": 0}, 1e-9))
    _, e, engine, base = bound_plant(tmp_path, base_energy=1e6)
    monkeypatch.setattr(ev, "_energy_bound_base", real)
    with e:
        same = at(e, engine, 1e6)
        verify = check(e, engine, 1.5e8, "verify", base["eval_id"])
    assert base["origin"] == "base" and base["gate"]["status"] == "ok"
    assert base["metrics"]["energy_GJ_t"] == 1e6 and "energy_bound" not in base["gate"]
    assert same["gate"]["status"] == "ok"
    assert verify["verifies"] == base["eval_id"]
    assert verify["gate"]["failure_label"] == ev.IMPLAUSIBLE_ENERGY
    assert verify["gate"]["energy_bound"]["ratio"] == 150.0


@pytest.mark.parametrize("base_energy", [0.0, None, -1.0])
def test_the_bound_is_off_when_the_base_row_has_no_energy_use(tmp_path, base_energy):
    from sketch2sim.optim import evaluator as ev

    _, e, engine, base = bound_plant(tmp_path, base_energy=base_energy)
    with e:
        far = at(e, engine, 1e9)
        rows = list(e.ledger.rows)
    assert far["gate"]["status"] == "ok" and far["metrics"]["energy_GJ_t"] == 1e9
    record = ev.energy_bound_record(rows, "bc-test")
    assert record["on"] is False and record["off_reason"] == ev.ENERGY_BOUND_OFF_NO_ENERGY
    assert record["base_eval_id"] == base["eval_id"] and record["base_energy_GJ_t"] is None
    assert record["failed"] == 0 and record["failed_eval_ids"] == []


def test_the_record_of_a_search_without_its_base_row_says_the_bound_is_off():
    from sketch2sim.optim import evaluator as ev

    assert ev.energy_bound_record([], "bc-test") == {
        "K": 100.0,
        "label": "implausible_energy",
        "quantity": "energy_GJ_t",
        "on": False,
        "off_reason": ev.ENERGY_BOUND_OFF_NO_BASE,
        "base_eval_id": None,
        "base_energy_GJ_t": None,
        "failed": 0,
        "failed_search_rows": 0,
        "failed_eval_ids": [],
    }
    other = [{"eval_id": 1, "origin": "base", "base_case_id": "other",
              "metrics": {"energy_GJ_t": 2.0}, "gate": {"status": "ok"}}]  # fmt: skip
    assert ev.energy_bound_record(other, "bc-test")["off_reason"] == ev.ENERGY_BOUND_OFF_NO_BASE


def test_the_label_has_a_count_of_its_own_in_the_record(tmp_path):
    from sketch2sim.optim import evaluator as ev

    _, e, engine, base = bound_plant(tmp_path, base_energy=2.0)
    with e:
        at(e, engine, 3.0, H101_Tout=630.0)
        failed = at(e, engine, 900.0, H101_Tout=620.0)
        verify = check(e, engine, 300.0, "verify", base["eval_id"])
        rows = list(e.ledger.rows)
    record = ev.energy_bound_record(rows, "bc-test")
    assert record["on"] is True and record["off_reason"] is None
    assert record["base_eval_id"] == base["eval_id"] and record["base_energy_GJ_t"] == 2.0
    assert record["failed"] == 2 and record["failed_search_rows"] == 1
    assert record["failed_eval_ids"] == [failed["eval_id"], verify["eval_id"]]
    assert record["K"] == 100.0 and record["label"] == ev.IMPLAUSIBLE_ENERGY


def test_the_one_in_ten_stop_does_not_count_the_label(tmp_path):
    run_search = pytest.importorskip(
        "sketch2sim.optim.run_search", reason="the launcher is A-S1's file, in the builds"
    )
    _, e, engine, base = bound_plant(tmp_path, base_energy=2.0)
    with e:
        at(e, engine, 3.0, H101_Tout=630.0)
        failed = at(e, engine, 900.0, H101_Tout=620.0)
        rows = list(e.ledger.rows)
    assert run_search.unsized_share(rows) == (0, 3)
    assert run_search.engine_view(failed) is failed


def test_the_bounds_label_replaces_sizing_failed_and_leaves_other_failures():
    """A point the estimate could not price and whose energy is above K takes the bound's
    label (so the one-in-ten stop does not count it), with its sizing reasons kept; a row
    that failed stage 1 is left as it is."""
    from types import SimpleNamespace

    from sketch2sim.optim import evaluator as ev

    base_row = {"eval_id": 1, "origin": "base", "base_case_id": "bc",
                "metrics": {"energy_GJ_t": 2.0}, "gate": {"status": "ok"}}  # fmt: skip
    host = SimpleNamespace(ledger=SimpleNamespace(rows=[base_row]), base_case_id="bc")
    sizing = {"objective": "capex_MUSD", "reasons": ["missing: X: a stand-in gap"]}
    e2 = {"metrics": {"capex_MUSD": None, "energy_GJ_t": 900.0}, "e2_breakdown": {},
          "derived": None, "e2_flags": {}}  # fmt: skip
    unsized = ev._Attempt(
        {"status": "failed", "failure_label": ev.SIZING_FAILED, "sizing_failure": sizing},
        False, s=1.5, raw={}, e2=dict(e2),
    )  # fmt: skip
    ev.Evaluator._energy_bound(host, SimpleNamespace(origin="screening"), unsized)
    assert unsized.record["failure_label"] == ev.IMPLAUSIBLE_ENERGY
    assert unsized.record["sizing_failure"] == sizing
    assert unsized.record["energy_bound"]["ratio"] == 450.0
    assert unsized.e2["metrics"] is None and unsized.e2["e2_breakdown"] == {}
    balance = ev._Attempt(
        {"status": "failed", "failure_label": "balance"}, False, s=1.5, raw={}, e2=dict(e2)
    )
    ev.Evaluator._energy_bound(host, SimpleNamespace(origin="screening"), balance)
    assert balance.record == {"status": "failed", "failure_label": "balance"}
    assert balance.e2["metrics"]["energy_GJ_t"] == 900.0


def test_a_row_the_bound_fails_leaves_the_reference_rows_and_the_ranges(tmp_path):
    from sketch2sim.optim import evaluator as ev
    from sketch2sim.optim.engine import rows as engine_rows

    _, e, engine, base = bound_plant(tmp_path, base_energy=2.0)
    with e:
        kept = at(e, engine, 3.0, H101_Tout=630.0)
        failed = at(e, engine, 900.0, H101_Tout=620.0)
        stored = list(e.ledger.rows)
    pool = ev.reference_rows(stored, "bc-test")
    assert {r["eval_id"] for r in pool} == {base["eval_id"], kept["eval_id"]}
    assert ev.metric_ranges(pool)["energy_GJ_t"] == 1.0
    assert not ev.converged(failed) and not ev.is_feasible(failed)
    assert not engine_rows.converged(failed)
    assert engine_rows.failure_label(failed) == ev.IMPLAUSIBLE_ENERGY


def test_the_ladder_never_runs_on_such_a_point_and_the_next_point_reopens_the_base(tmp_path):
    from sketch2sim.optim import evaluator as ev

    from . import test_evaluator as plant

    class NoLadder:
        version = "test"

        def __call__(self, context):
            raise AssertionError("the ladder must not run on a point the bound fails")

    backend, e, engine, base = bound_plant(tmp_path, base_energy=2.0, ladder=NoLadder())
    with e:
        at(e, engine, 3.0, H101_Tout=630.0)
        assert e._state == "warm"
        warm = plant.opens(backend)
        failed = at(e, engine, 900.0, H101_Tout=620.0)
        assert failed["gate"]["failure_label"] == ev.IMPLAUSIBLE_ENERGY
        assert e._state == "dirty" and plant.opens(backend) == warm
        after = at(e, engine, 3.0, H101_Tout=610.0)
        assert after["gate"]["status"] == "ok" and plant.opens(backend) == warm + 1


@pytest.mark.parametrize("origin", ["screening", "init", "backbone", "densify"])
def test_the_bound_holds_for_every_search_origin(tmp_path, origin):
    from sketch2sim.optim import evaluator as ev

    _, e, engine, _ = bound_plant(tmp_path, base_energy=2.0)
    with e:
        row = at(e, engine, 201.0, origin=origin, H101_Tout=630.0)
    assert row["origin"] == origin and row["gate"]["failure_label"] == ev.IMPLAUSIBLE_ENERGY


@pytest.mark.parametrize("origin", ["verify", "eps_pair", "drift_check"])
def test_the_bound_holds_for_every_check_origin(tmp_path, origin):
    from sketch2sim.optim import evaluator as ev

    _, e, engine, base = bound_plant(tmp_path, base_energy=2.0)
    with e:
        row = check(e, engine, 201.0, origin, base["eval_id"])
    assert row["origin"] == origin and row["gate"]["failure_label"] == ev.IMPLAUSIBLE_ENERGY
    if origin == "drift_check":
        assert row["warm_start_noise"] is True


def test_a_resumed_e1_and_its_checks_take_the_base_value_from_the_stored_base_row(tmp_path):
    from sketch2sim.optim import evaluator as ev

    from . import test_evaluator as plant

    folder = tmp_path / "search"
    _, e, engine, base = bound_plant(tmp_path, base_energy=2.0, folder=folder)
    with e:
        kept = at(e, engine, 150.0, H101_Tout=630.0)
    engine = energy_engine()  # a new E1 on the same search folder: the resume
    _, again = plant.build(tmp_path, metrics_engine=engine, folder=folder)
    with again:
        engine.energy = 7.0
        served = again.evaluate(again.base_request())
        failed = at(again, engine, 201.0, H101_Tout=620.0)
        verify = check(again, engine, 250.0, "verify", kept["eval_id"])
        eps = check(again, engine, 190.0, "eps_pair", kept["eval_id"])
    assert served.served and served.row["metrics"]["energy_GJ_t"] == 2.0
    for row in (failed, verify):
        assert row["gate"]["failure_label"] == ev.IMPLAUSIBLE_ENERGY
        assert row["gate"]["energy_bound"]["base_eval_id"] == base["eval_id"]
        assert row["gate"]["energy_bound"]["base_energy_GJ_t"] == 2.0
    assert eps["gate"]["status"] == "ok" and eps["metrics"]["energy_GJ_t"] == 190.0


def test_the_bound_raises_e1s_own_version_so_a_chain_search_gets_a_new_id(monkeypatch):
    """47.2, item 7, with Haochen's word on the pins (3 Dec 2026, about 18:29): the bound
    can change a row, so E1's own ``EVALUATION_CODE_VERSION`` rises from "3" to "4". A
    workbook that no registered costing labels, as a chain search's, takes it, and its
    search id moves: a search begun on a build without the bound is not resumed on a build
    with it."""
    from sketch2sim.optim import evaluator as ev

    from . import test_evaluator as plant

    data, workbook = plant.cs4_json(), plant.settings()
    assert ev.EVALUATION_CODE_VERSION == "4"
    assert ev._evaluation_code_version(workbook) == "4"
    now = ev.search_identity(plant.SHA, data, workbook)
    assert now.evaluation_code_version == "4"
    monkeypatch.setattr(ev, "EVALUATION_CODE_VERSION", "3")
    before = ev.search_identity(plant.SHA, data, workbook)
    assert before.evaluation_code_version == "3"
    assert before.search_id != now.search_id


# -- E1's planned restart of HYSYS before a reopen (amendment 59, 59.4, items 3 and 4) ---------
# On the fake plant of `test_evaluator`. The session's part is built in `hysys/session.py`
# by another stream; the stand-in session here has only the two names agreed for it, with
# the agreed answers. Every number is made up.


def recycling_session():
    """A stand-in session class with the two names agreed for the session's part.
    ``opens_since_start``: the cases opened since the last start. ``recycle()``: True when
    the own process was ended and a new one started; False, with nothing done, when the own
    process is not found running; otherwise what ``restart()`` raises. An error set in
    ``stand_in_fail`` makes the next recycle end the own process and raise it in place of
    the start; ``stand_in_recycled`` keeps the count at each recycle that went ahead. The
    count is the stand-in's own, also in a build whose session keeps one (that session's
    writes to it are ignored), so the tests read the same in every build."""
    from sketch2sim.optim.hysys import HysysSession

    class RecyclingSession(HysysSession):
        def __init__(self, *args, **kwargs):
            self._stand_in_opens = 0
            super().__init__(*args, **kwargs)
            self.stand_in_recycled: list[int] = []
            self.stand_in_fail: Exception | None = None

        @property
        def opens_since_start(self):
            return self._stand_in_opens

        @opens_since_start.setter
        def opens_since_start(self, value):
            pass  # a build's own session keeps a count too: the stand-in's governs

        def start(self):
            super().start()
            self._stand_in_opens = 0

        def open(self, path):
            case = super().open(path)
            self._stand_in_opens += 1
            return case

        def recycle(self):
            if self._own_state() is None:
                return False
            self.stand_in_recycled.append(self._stand_in_opens)
            self._end_own_process(quit_first=True, event="recycle")
            if self.stand_in_fail is not None:
                error, self.stand_in_fail = self.stand_in_fail, None
                raise error
            self.start()
            return True

    return RecyclingSession


def recycle_plant(tmp_path, monkeypatch, k=None, **kw):
    """E1 on the fake plant, made by `test_evaluator`'s ``build``. ``k`` None: the session
    of today, without the two names. ``k`` "built": the stand-in session, with E1's
    ``RECYCLE_AFTER_OPENS`` as built. A number: the stand-in session, with E1's constant set
    to it for the test. Returns the backend, E1 and the session."""
    from sketch2sim.optim import evaluator as ev

    from . import fake_hysys as fake
    from . import test_evaluator as plant

    if k is None:
        backend, e = plant.build(tmp_path, **kw)
        return backend, e, e.session
    if k != "built":
        monkeypatch.setattr(ev, "RECYCLE_AFTER_OPENS", k)
    stand_in = recycling_session()

    def session(backend, **options):
        return stand_in(
            processes=backend.table, dispatch=backend.dispatch,
            sleep=backend.clock.sleep, clock=backend.clock, timer=backend.clock.timer,
            **{"poll_s": 1.0, **options},
        )  # fmt: skip

    with monkeypatch.context() as patch:
        patch.setattr(fake.FakeHysys, "session", session)
        backend, e = plant.build(tmp_path, **kw)
    return backend, e, e.session


def metric_engine():
    """The stub cost engine of `test_evaluator`, with one more metric ``m`` that the test
    sets before each row (the drift check compares it)."""
    from . import test_evaluator as plant

    class Engine(plant.StubEngine):
        version = "a-s2-recycle-1"
        m = 1.0

        def __call__(self, **kwargs):
            out = super().__call__(**kwargs)
            out["metrics"]["m"] = self.m
            return out

    return Engine()


TIME_FIELDS = ("solve_s",)
"""A row's fields that hold times: the only fields a planned restart may change."""


def without_times(row):
    return {key: value for key, value in row.items() if key not in TIME_FIELDS}


def saved_cases(backend):
    """The cases the fake holds in the search folder's verified folder, by file name."""
    from sketch2sim.optim import evaluator as ev

    return {
        Path(key).name: case
        for key, case in backend.files.items()
        if Path(key).parent.name == ev.VERIFIED_DIR
    }


def recycle_sequence(tmp_path, monkeypatch, k):
    """One request sequence on the fake plant: warm rows, a failed row, check rows, a drift
    check that turns E1 cold, cold rows, and verify rows with their saved cases. Returns
    the backend, E1, the session, the rows, the backend's calls in each `_prepare`, and
    the search id."""
    from . import test_evaluator as plant

    engine = metric_engine()
    backend, e, session = recycle_plant(tmp_path, monkeypatch, k, metrics_engine=engine)
    real, prepares, rows = e._prepare, [], []

    def watched(*, fresh):
        before = len(backend.calls)
        try:
            real(fresh=fresh)
        finally:
            prepares.append(backend.calls[before:])

    def run(m, request):
        engine.m = m
        rows.append(e.evaluate(request).row)

    monkeypatch.setattr(e, "_prepare", watched)
    with e:
        run(1.0, e.base_request())  # 1: the first open of the process
        run(2.0, plant.moved(e, origin="init", H101_Tout=630.0))  # 2: warm
        run(2.0, plant.moved(e, origin="init", H101_Tout=631.0))  # 3: warm
        backend.regions = (plant.region("column_cap"),)
        run(2.0, plant.moved(e, origin="init", H101_Tout=632.0))  # 4: fails
        backend.regions = ()
        run(2.0, plant.moved(e, origin="init", H101_Tout=633.0))  # 5: reopens after 4
        run(2.0, e.check_request("verify", 2))  # 6: a check, its case saved
        run(2.0, e.check_request("eps_pair", 3))  # 7: a check
        run(100.0, plant.moved(e, origin="densify", H101_Tout=634.0))  # 8: warm
        run(1.5, e.check_request("drift_check", 1))  # 9: drifts, E1 turns cold
        run(100.0, plant.moved(e, origin="densify", H101_Tout=635.0))  # 10: cold
        run(100.0, plant.moved(e, origin="densify", H101_Tout=636.0))  # 11: cold
        run(100.0, e.check_request("verify", 10))  # 12: a check, its case saved
        search_id = e.search_identity.search_id
    return backend, e, session, rows, prepares, search_id


@pytest.mark.parametrize("k", [1, 3])
def test_planned_restarts_change_no_row_and_no_saved_case(tmp_path, monkeypatch, k):
    """A-S2's proof (b) 1 for amendment 59, 59.4: one request sequence with a planned
    restart before every reopen that comes anyway (k = 1, the strongest case) or before
    some (k = 3), against the session of today. The rows are equal field by field but the
    times, so are the saved cases and the number of opens. Every planned restart quits the
    old process and is followed by the open of ``base.hsc`` in the same `_prepare`; none
    comes before a warm row; none writes a G1 event; the search id stays."""
    from sketch2sim.optim import evaluator as ev

    from . import fake_hysys as fake
    from . import test_evaluator as plant

    old, _, _, rows_old, _, id_old = recycle_sequence(tmp_path / "today", monkeypatch, None)
    backend, e, session, rows, prepares, search_id = recycle_sequence(
        tmp_path / "planned", monkeypatch, k
    )
    # the sequence holds what it is meant to hold
    assert [row["gate"]["status"] for row in rows].count("failed") == 1
    assert rows[3]["gate"]["status"] == "failed" and rows[8]["warm_start_noise"] is True
    assert e.cold and sorted(saved_cases(backend)) == ["10.hsc", "2.hsc"]
    # planned restarts ran, each after k opens at least
    opens = plant.opens(backend)
    assert session.stand_in_recycled and min(session.stand_in_recycled) >= k
    assert len(session.stand_in_recycled) == (opens - 1 if k == 1 else 2)
    # each in a `_prepare` that quits the old process and then opens base.hsc, and solves
    # nothing; a `_prepare` that opens nothing starts and quits nothing
    base, with_start = fake._key(plant.BASE), 0
    for calls in prepares:
        kinds = [call.kind for call in calls]
        if "open" not in kinds:
            assert "start" not in kinds and "quit" not in kinds
            continue
        if "start" in kinds:
            with_start += 1
            at = kinds.index("start")
            assert "quit" in kinds[:at] and "solve" not in kinds
            assert [call.value for call in calls[at:] if call.kind == "open"] == [base]
    assert with_start == len(session.stand_in_recycled)
    # nothing else changes
    assert [without_times(row) for row in rows] == [without_times(row) for row in rows_old]
    assert saved_cases(backend) == saved_cases(old)
    assert opens == plant.opens(old)
    assert not any("g1_events" in row for row in rows + rows_old)
    assert search_id == id_old and ev.EVALUATION_CODE_VERSION == "4"


def test_the_built_planned_restart_comes_before_the_reopen_after_25_opens(
    tmp_path, monkeypatch
):
    """K is one named constant, 25, not a key of the workbook: with E1 cold, every row
    reopens, and the session started once has its first planned restart before the
    twenty-sixth open, and no other."""
    from sketch2sim.optim import evaluator as ev

    from . import test_evaluator as plant

    assert ev.RECYCLE_AFTER_OPENS == 25 and type(ev.RECYCLE_AFTER_OPENS) is int
    assert "RECYCLE_AFTER_OPENS" in ev.__all__
    backend, e, session = recycle_plant(tmp_path, monkeypatch, "built")
    with e:
        e.evaluate(e.base_request())
        e.cold_per_evaluation()
        for i in range(26):
            row = e.evaluate(plant.moved(e, H101_Tout=600.0 + i)).row
            assert row["gate"]["status"] == "ok"
            assert session.stand_in_recycled == ([] if i < 24 else [25])
    assert plant.opens(backend) == 27 and session.opens_since_start == 2


@pytest.mark.parametrize("error", ["StartRefused", "SessionTimeout"])
def test_a_planned_restart_whose_start_fails_hands_over_to_g1s_restart(
    tmp_path, monkeypatch, error
):
    """A planned restart whose start is refused or times out leaves no application, and
    `_prepare`'s branch for a dead session runs G1's restart in the same `_prepare`, with
    its event and its count; the row is solved on the new process at its first attempt
    (a timeout's one retry, B7, is not spent on it)."""
    from sketch2sim.optim import hysys

    from . import test_evaluator as plant

    backend, e, session = recycle_plant(tmp_path, monkeypatch, 1)
    with e:
        e.evaluate(e.base_request())
        e.evaluate(plant.moved(e, origin="init", H101_Tout=630.0))
        first = backend.pid
        session.stand_in_fail = getattr(hysys, error)("a made-up failed start")
        real, prepares = e._prepare, []

        def watched(*, fresh):
            before = len(backend.calls)
            try:
                real(fresh=fresh)
            finally:
                prepares.append([call.kind for call in backend.calls[before:]])

        monkeypatch.setattr(e, "_prepare", watched)
        row = e.evaluate(e.check_request("verify", 2)).row
    assert session.stand_in_recycled == [1] and row["gate"]["status"] == "ok"
    assert prepares == [["quit", "start", "setting", "open"]]  # G1's start and reopen
    (event,) = row["g1_events"]
    assert (event["event"], event["trigger"], event["outcome"]) == (
        "restart", "session_unavailable", "reopened",
    )  # fmt: skip
    assert (event["count_before"], event["count_after"]) == (0, 1)
    assert event["pid"] == backend.pid != first


def test_a_planned_restart_that_cannot_end_the_old_process_is_the_error_exit(
    tmp_path, monkeypatch
):
    """A SessionError that says the own process could not be ended is not caught: the run
    ends in the error exit (A9b), with no row and no G1 restart."""
    from sketch2sim.optim.hysys import SessionError

    from . import test_evaluator as plant

    backend, e, session = recycle_plant(tmp_path, monkeypatch, 1)
    with e:
        e.evaluate(e.base_request())
        e.evaluate(plant.moved(e, origin="init", H101_Tout=630.0))
        session.stand_in_fail = SessionError("made up: the own process could not be ended")
        with pytest.raises(SessionError) as info:
            e.evaluate(e.check_request("verify", 2))
        assert type(info.value) is SessionError
        assert len(e.ledger.rows) == 2 and session.restarts_without_solve == 0


def test_a_process_gone_before_a_planned_restart_is_the_crash_of_today(tmp_path, monkeypatch):
    """The own process dies between rows, and the next row reopens with a planned restart
    due: the session finds no process of its own and does nothing (False), and the reopen
    meets the crash as today, with the same row and the same G1 events."""
    from . import test_evaluator as plant

    rows, recycled = {}, None
    for name, k in (("today", None), ("planned", 1)):
        backend, e, session = recycle_plant(tmp_path / name, monkeypatch, k)
        with e:
            e.evaluate(e.base_request())
            e.evaluate(plant.moved(e, origin="init", H101_Tout=630.0))
            pid = backend.pid
            backend.table.kill(pid, backend.table.processes[pid].started)
            rows[name] = e.evaluate(e.check_request("verify", 2)).row
        if k is not None:
            recycled = (session.stand_in_recycled, session.opens_since_start)
    assert recycled == ([], 1)
    assert rows["planned"] == rows["today"]
    crash, restart = rows["planned"]["g1_events"]
    assert (crash["event"], crash["operation"]) == ("crash", "reopen")
    assert (restart["trigger"], restart["outcome"]) == ("crash", "reopened")


def test_the_ladders_reopen_never_has_a_planned_restart(tmp_path, monkeypatch):
    """G2's ladder reopens through `_open`, not through `_prepare`: no planned restart in a
    ladder, even with one due before every reopen."""
    from . import test_evaluator as plant

    seen = {}

    def plan(context):
        seen["before"] = (len(session.stand_in_recycled), session.opens_since_start)
        context.reopen()
        seen["after"] = (len(session.stand_in_recycled), session.opens_since_start)
        return 0

    backend, e, session = recycle_plant(
        tmp_path, monkeypatch, 1, regions=(plant.region("column_cap"),),
        ladder=plant.StubLadder(plan),
    )  # fmt: skip
    with e:
        e.evaluate(e.base_request())
    assert seen == {"before": (0, 1), "after": (0, 2)}


def test_no_planned_restart_without_its_conditions(tmp_path, monkeypatch):
    """A planned restart is due only before a reopen that comes anyway, on a session whose
    application is there and that offers an int count of at least K and a callable
    ``recycle``, each read once, and never before M2's first E1 point is admitted."""
    from types import SimpleNamespace

    from sketch2sim.optim import evaluator as ev

    from . import test_evaluator as plant

    backend, e, session = recycle_plant(tmp_path, monkeypatch, 1)
    stand_in = type(session)  # its count is a property of the class
    with e:
        e.evaluate(e.base_request())
        e.evaluate(plant.moved(e, origin="init", H101_Tout=630.0))
        assert e._state == "warm" and session.opens_since_start == 1
        assert e._planned_restart(False) is None  # a warm row: no reopen comes
        assert e._planned_restart(True) == session.recycle  # a check row: one is due
        for target, name, value in (
            (ev, "RECYCLE_AFTER_OPENS", 2),  # the count below K
            (stand_in, "opens_since_start", True),  # a bool is no count
            (stand_in, "opens_since_start", 1.0),
            (stand_in, "opens_since_start", None),
            (session, "recycle", None),  # no method
            (session, "recycle", 1),
            (session, "app", None),  # no application: G1's branch, not a planned restart
            (e, "_first_e1_point", object()),  # M2's first E1 point not admitted
            (e, "session", SimpleNamespace(  # a session with neither name
                app=session.app, case=session.case, case_path=session.case_path)),
        ):  # fmt: skip
            with monkeypatch.context() as patch:
                patch.setattr(target, name, value)
                assert e._planned_restart(True) is None, (name, value)
        with monkeypatch.context() as patch:
            patch.delattr(stand_in, "opens_since_start")  # a session without the count
            assert e._planned_restart(True) is None
        assert e._planned_restart(True) == session.recycle
        assert session.stand_in_recycled == []
