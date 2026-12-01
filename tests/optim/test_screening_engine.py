"""The engine's screening scope (sprint stream A-S2, step 6) on stand-ins.

Two plants: a small plant of another shape, and a plant of the development
case's shape whose unit ids are those of the shipped cs4 fixture manifest (so
the strict class path runs beside it). Every reading is a round invented
number; no oracle or test-case value is used.
"""

from __future__ import annotations

import json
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
    table = {"PUMP": (ss.sizing.CostSpec("PUMP", ss.PUMP, "shaft_power", "x"),)}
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


def development_engine(frozen):
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    plan = metrics_engine.plan_from_manifest(
        manifest, product="Benzene", components=COMPONENTS, molecular_weights=MW,
        feeds={"S1": "toluene", "S3": "hydrogen"}, credited_streams=None,
    )  # fmt: skip
    record = h.development_shaped_record()
    units = record["handle_table"]["units"]
    record["handle_table"]["units"] = {RENAME[k]: v for k, v in units.items()}
    record["tags"] = {RENAME[k]: v for k, v in record["tags"].items()}
    table = ss.build_cost_table(ss.units_from_d0(record))
    return metrics_engine.MetricsEngine(
        settings=frozen, plan=plan, cost_table=table, costing_scope="screening"
    )


DEV_T = {
    "Mixed": 100.0, "Warm": 220.0, "Effluent": 600.0, "Cooled": 45.0,
    "LP Liquid": 40.0, "Column In": 100.0, "Top Product": 80.0, "Top Gas": 80.0,
    "Product": 45.0, "Bottoms": 150.0, "Flash Vapour": 45.0, "LP Gas": 40.0,
    "Drum Vent": 30.0,
}  # fmt: skip
DEV_FLOWS = {
    "Drum Out": {"Toluene": 100.0, "Hydrogen": 0.0, "Methane": 0.0, "Benzene": 1.0},
    "Drum Vent": {"Toluene": 0.0, "Hydrogen": 0.0, "Methane": 0.0, "Benzene": 0.0},
    "Flash Liquid": {"Toluene": 30.0, "Hydrogen": 1.0, "Methane": 5.0, "Benzene": 90.0},
    "Flash Vapour": {"Toluene": 2.0, "Hydrogen": 1000.0, "Methane": 1000.0, "Benzene": 5.0},
    "LP Liquid": {"Toluene": 30.0, "Hydrogen": 0.0, "Methane": 1.0, "Benzene": 88.0},
    "LP Gas": {"Toluene": 0.1, "Hydrogen": 1.0, "Methane": 4.0, "Benzene": 2.0},
    "Top Product": {"Toluene": 0.2, "Hydrogen": 0.0, "Methane": 0.1, "Benzene": 87.0},
    "Top Gas": {"Toluene": 0.0, "Hydrogen": 0.0, "Methane": 0.5, "Benzene": 0.5},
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
        pressures=lambda name: 2500.0 if name in high else 280.0,
        flows=DEV_FLOWS,
        duties=DEV_DUTIES,
        powers={"P-101A/B": 15.0, "C-101A/B": 60.0},
        product={"benzene_mass_flow_kg_h": 6000.0, "x_benzene": 0.995},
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
    # The cooler and the reactor see the 600 C stand-in effluent: stainless steel.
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
# on the invented reads of development_raw: version, hash, read plan, gaps, two rows.
DEVELOPMENT_GOLDEN = "51d893af70133b280f7ce17dce67dd04f0470f6f4800386e9ae0aa70ac2695a9"


def test_the_development_case_outputs_do_not_change_with_amendment_3(frozen):
    import hashlib

    engine = development_engine(frozen)
    outs = []
    for k in range(2):
        raw = development_raw(engine)
        if k:
            raw["duties_kW"] = {key: v * 1.3 for key, v in raw["duties_kW"].items()}
        outs.append(engine(results=raw, utilities=None, settings=frozen))
    blob = {"version": engine.version, "configuration_sha256": engine.configuration_sha256,
            "read_plan": list(engine.read_plan()), "missing": list(engine.missing),
            "missing_by_objective": {k: list(v) for k, v in engine.missing_by_objective.items()},
            "outputs": outs}  # fmt: skip
    text = json.dumps(blob, sort_keys=True, separators=(",", ":"), allow_nan=False)
    assert hashlib.sha256(text.encode()).hexdigest() == DEVELOPMENT_GOLDEN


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



# -- the step-8 driver (tools/hysys_probes/screening_e1_cs4.py) on stand-ins ----------


def load_driver():
    import importlib.util

    path = ROOT / "tools" / "hysys_probes" / "screening_e1_cs4.py"
    spec = importlib.util.spec_from_file_location("screening_e1_driver", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_driver_light_gate_refuses_before_any_hysys(tmp_path, monkeypatch):
    drv = load_driver()
    notes = tmp_path / "notes"
    notes.mkdir()
    (notes / "HYSYS_IN_USE_OTHER.md").write_text("x", encoding="utf-8")
    protected = tmp_path / "oracle.hsc"
    protected.write_bytes(b"stand-in")
    monkeypatch.setattr(drv, "NOTES", notes)
    monkeypatch.setattr(drv, "MARKER", notes / "HYSYS_IN_USE_A-S2.md")
    monkeypatch.setattr(drv, "PROTECTED", {protected: drv.sha256_file(protected)})
    monkeypatch.setattr(drv, "FORK", tmp_path)
    assert drv.main([]) == drv.EXIT_REFUSED  # another run holds HYSYS
    (notes / "HYSYS_IN_USE_OTHER.md").unlink()
    assert drv.main(["--deadline-min", "0"]) == drv.EXIT_REFUSED  # no deadline
    assert drv.main(["--deadline-min", "90"]) == drv.EXIT_REFUSED  # above an hour
    monkeypatch.setattr(drv, "PROTECTED", {protected: "0" * 64})
    assert drv.main([]) == drv.EXIT_HASH  # a protected hash differs
    assert not (notes / "HYSYS_IN_USE_A-S2.md").exists()
    assert not (tmp_path / "runs").exists()


def test_driver_reads_a_plain_base_folder_and_checks_its_hashes(tmp_path):
    drv = load_driver()
    folder = tmp_path / "base"
    folder.mkdir()
    files = {"gate_inputs": "gate_inputs.json", "lookup": "lookup.json",
             "physical": "physical.json", "manifest": "spec_manifest.json",
             "d0_record": "d0_record.json", "gate_record": "gate_record.json"}  # fmt: skip
    from . import test_evaluator as plant

    contents = {
        "gate_inputs": plant.INPUTS.model_dump(mode="json"),
        "lookup": {"names": {"stream": ["A"], "column_flowsheet": []}, "column": None},
        "physical": {"search_settings": [], "reporting_settings": [], "beds": [],
                     "reference_flows_kgmole_h": {}, "feed_materials": {},
                     "credited_stream_ids": []},  # fmt: skip
        "manifest": {"units": {}, "streams": {}},
        "d0_record": h.small_plant_record(),
        "gate_record": {"status": "ok"},
    }
    digests = {}
    for key, name in files.items():
        (folder / name).write_text(json.dumps(contents[key]), encoding="utf-8")
        digests[name] = drv.sha256_file(folder / name)
    (folder / "base.hsc").write_bytes(b"stand-in case")
    index = {"case_name": "made_up", "files": files, "sha256": digests, "gate_status": "ok",
             "manifest_sha256": "a" * 64,
             "base": {"file": "base.hsc", "sha256": drv.sha256_file(folder / "base.hsc")}}
    (folder / "plain_base.json").write_text(json.dumps(index), encoding="utf-8")
    base = drv.read_base(folder)
    assert base.base_case_id.startswith("made_up-") and base.lookup_plan.column is None
    assert base.lookup_plan.lookup_names["stream"] == frozenset({"A"})
    (folder / "physical.json").write_text("{}", encoding="utf-8")
    with pytest.raises(drv.Refused, match="physical.json"):
        drv.read_base(folder)


def driver_world(tmp_path, frozen):
    """The stand-in plant (FakeHysys) as the driver meets it: a working copy on disk that
    the fake holds, the driver's own session over the fake's table, and its E1."""
    import threading
    from types import SimpleNamespace

    from sketch2sim.optim.variables import parse_variables

    from . import fake_hysys as fake
    from . import test_capex_evaluator_integration as integ
    from . import test_evaluator as plant
    from .test_specification import make_plan

    drv = load_driver()
    (tmp_path / "plan").mkdir()
    plant_plan = make_plan(tmp_path / "plan", run3_acceptance=True)
    energy = integ.energy_plan(plant_plan, bind=False)
    engine = metrics_engine.MetricsEngine(
        settings=frozen, plan=energy,
        cost_table=ss.build_cost_table(ss.units_from_d0(plant_plan.d0.record)),
        costing_scope="screening",
    )  # fmt: skip
    backend = fake.FakeHysys()
    run = tmp_path / "run"
    run.mkdir()
    copy_path = run / "base.hsc"
    copy_path.write_bytes(b"the stand-in's working copy")
    backend.add_case(str(copy_path))
    timed_out = threading.Event()
    session = drv.copy_session(
        copy_path, drv.sha256_file(copy_path), run / "session_log.jsonl", timed_out,
        processes=backend.table, dispatch=backend.dispatch, sleep=backend.clock.sleep,
        clock=backend.clock, timer=backend.clock.timer, poll_s=1.0,
    )  # fmt: skip
    base = SimpleNamespace(
        gate_inputs=plant.INPUTS, base_case_id="bc-test", manifest_sha256=plant.SHA,
        physical={
            "search_settings": [[*key, value] for key, value in plant.SEARCH_SET.items()],
            "reporting_settings": [[*key, value] for key, value in plant.REPORTING_SET.items()],
            "reference_flows_kgmole_h": dict(plant.FLOWS),
        },
        beds=[
            SimpleNamespace(hysys_name="R-101 Bed 1", area_m2=plant.AREAS["R101_V1"],
                            void_fraction=1.0, outlet="R-101 Bed 1 Outlet"),
            SimpleNamespace(hysys_name="R-101 Bed 2", area_m2=plant.AREAS["R101_V2"],
                            void_fraction=1.0, outlet="Reactor Effluent"),
        ],
    )  # fmt: skip
    lookup = integ.standin_lookup(
        backend, plant_plan, optional_pressure=integ.Reading(250.0, "kPa"),
        optional_top=integ.Reading(118.0, "C"),
    )  # fmt: skip
    evaluator = drv.build_evaluator(
        session=session, lookup=lookup, base=base, settings=frozen,
        variables=parse_variables(plant.cs4_json()), plan=energy, engine=engine,
        copy_path=copy_path, run_folder=run, run_id="r-test",
        extra={"sleep": backend.clock.sleep, "clock": backend.clock},
    )  # fmt: skip
    return SimpleNamespace(drv=drv, backend=backend, session=session, evaluator=evaluator,
                           engine=engine, run=run, copy_path=copy_path,
                           timed_out=timed_out)  # fmt: skip


def test_driver_evaluates_the_base_on_the_stand_in_with_its_own_session_and_e1(tmp_path, frozen):
    w = driver_world(tmp_path, frozen)
    assert (w.run / "search").is_dir()  # E1 refuses a search folder its caller did not make
    first = w.backend.next_pid
    w.session.start()
    try:
        row = w.drv.evaluate_base(w.evaluator)
    finally:
        w.session.quit()
    assert w.session.own_pid is None and w.backend.next_pid == first + 4  # one start
    assert row["gate"]["status"] == "ok"
    assert row["e2_breakdown"]["capex_basis"] == ss.CAPEX_BASIS
    assert set(row["raw"]["bed_T_out_C"]) == {"R-101 Bed 1", "R-101 Bed 2"}
    assert row["metrics"]["capex_MUSD"] is not None, row["e2_flags"].get("capex_MUSD")
    assert (w.run / "session_log.jsonl").read_text(encoding="utf-8").strip()
    summary = w.drv.summarize(row, w.engine)
    assert summary["gate_status"] == "ok" and summary["capex_basis"] == ss.CAPEX_BASIS
    assert summary["engine_version"] == metrics_engine.SCREENING_VERSION


def test_after_the_deadline_the_driver_restarts_no_hysys(tmp_path, frozen):
    w = driver_world(tmp_path, frozen)
    first = w.backend.next_pid
    w.session.start()
    w.timed_out.set()  # the deadline passed: the watchdog ends the own process
    assert w.backend.table.kill(w.session.own_pid, w.session.own_started)
    with pytest.raises(Exception) as caught:  # noqa: B017 - E1's crash path, then the refusal
        w.drv.evaluate_base(w.evaluator)
    chain, error = [], caught.value
    while error is not None and len(chain) < 10:
        chain.append(f"{type(error).__name__}: {error}")
        error = error.__cause__ or error.__context__
    assert any("wall deadline" in text for text in chain), chain
    w.session.quit()
    assert w.backend.next_pid == first + 4  # no second HYSYS
    with pytest.raises(Exception, match="wall deadline"):
        w.session.start()


def test_the_copy_session_opens_only_the_unchanged_copy(tmp_path, frozen):
    from sketch2sim.optim.hysys import SessionError

    w = driver_world(tmp_path, frozen)
    w.session.start()
    try:
        with pytest.raises(SessionError, match="not the working copy"):
            w.session.open(tmp_path / "plan" / "other.hsc")
        w.copy_path.write_bytes(b"changed")
        with pytest.raises(SessionError, match="changed before its open"):
            w.session.open(w.copy_path)
    finally:
        w.session.quit()
        w.evaluator.close()


def test_the_wall_watchdog_ends_only_the_own_process_after_the_deadline():
    import threading
    from types import SimpleNamespace

    drv = load_driver()
    kills = []
    finished, timed_out = threading.Event(), threading.Event()

    def kill(pid, born):
        kills.append((pid, born))
        if len(kills) == 2:
            finished.set()
        return True

    session = SimpleNamespace(own_pid=7, own_started=11, processes=SimpleNamespace(kill=kill))
    finished.set()
    drv.wall_watchdog(session, 0.0, finished, timed_out, poll_s=0.0)
    assert not timed_out.is_set() and kills == []  # E1 returned first: nothing
    finished.clear()
    drv.wall_watchdog(session, 0.0, finished, timed_out, poll_s=0.0)
    assert timed_out.is_set() and kills == [(7, 11), (7, 11)]  # its own PID and start
    kills.clear()
    finished.clear()
    session.own_pid = None  # no own process recorded: nothing is killed
    threading.Timer(0.05, finished.set).start()
    drv.wall_watchdog(session, 0.0, finished, timed_out, poll_s=0.01)
    assert kills == []
