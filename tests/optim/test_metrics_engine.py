"""E2's engine, the callable E1 calls (sketch2sim/optim/metrics_engine.py).

Test data: the shipped workbook frozen in memory (its sha256 from the settings
package), the hand-written cs4 manifest, probe 11's oracle record (old basis,
arithmetic data only), and the fake HYSYS backend (tests/optim/fake_hysys.py), whose
numbers are fixtures, never HYSYS results. No test starts HYSYS: the fake's autouse
guard refuses the real one.
"""

from __future__ import annotations

import copy
import json
import math
from collections import UserDict
from dataclasses import replace
from pathlib import Path

import pytest

from sketch2sim.optim import gate, metrics_engine
from sketch2sim.optim.constraints import Read
from sketch2sim.optim.metrics import MetricsError
from sketch2sim.optim.settings import load_settings, settings_sha256
from sketch2sim.optim.settings.catalogue import UTILITY_RULES

from . import fake_hysys as fake
from .conftest import FIXED_NOW
from .fake_hysys import no_real_hysys  # noqa: F401  (the autouse guard)

ROOT = Path(__file__).resolve().parents[2]
ORACLE = ROOT / "tools" / "hysys_probes" / "results" / "probe11_cs4_oracle.json"
MANIFEST = ROOT / "tests" / "optim" / "fixtures" / "cs4_inputs" / "spec_manifest.json"
COMPONENTS = ("Toluene", "Hydrogen", "Methane", "Benzene")
MW = {
    "Toluene": 7 * 12.011 + 8 * 1.008,
    "Hydrogen": 2 * 1.008,
    "Methane": 12.011 + 4 * 1.008,
    "Benzene": 6 * 12.011 + 6 * 1.008,
}
NAMES = {
    "P-101A/B": "Q-P-101AB",
    "E-101": "Q-E-101",
    "H-101": "Q-H-101",
    "C-101A/B": "Q-C-101AB",
    "E-102": "Q-E-102",
    "E-103": "Q-E-103",
    "E-105": "Q-E-105",
    "T-101/cond": "Q-Condenser",
    "T-101/reb": "Q-Reboiler",
}


@pytest.fixture(scope="module")
def oracle() -> dict:
    return json.loads(ORACLE.read_text(encoding="utf-8"))["snapshot"]


@pytest.fixture(scope="module")
def manifest() -> dict:
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


@pytest.fixture
def frozen(cs4_workbook: Path) -> dict:
    data = load_settings(cs4_workbook, now=FIXED_NOW).data
    data["sha256"] = settings_sha256(data)
    return data


@pytest.fixture
def earlier_settings(frozen):
    """A frozen pre-OpEx input, independent of which complete workbook now ships."""
    for machine in ("compressor", "pump"):
        frozen["sizing"].pop(f"electric_drive_efficiency_{machine}", None)
    for name in ("toluene", "hydrogen"):
        frozen["prices"].pop(name, None)
    for level in ("LP Steam", "MP Steam", "HP Steam"):
        frozen["utilities"][level].pop("latent_heat_kJ_kg", None)
    for key in ("heat_capacity_kJ_kgK", "density_kg_m3"):
        frozen["utilities"]["Cooling Water"].pop(key, None)
    frozen.pop("heating_values", None)
    frozen["sha256"] = settings_sha256(frozen)
    return frozen


def _with_drives(data: dict, *, compressor: float, pump: float) -> dict:
    out = copy.deepcopy(data)
    for machine, value in (("compressor", compressor), ("pump", pump)):
        out["sizing"][f"electric_drive_efficiency_{machine}"] = {
            "value": value,
            "unit": "-",
        }
    out["sha256"] = settings_sha256(out)
    return out


@pytest.fixture
def frozen_drives(frozen):
    return _with_drives(frozen, compressor=0.90, pump=0.86)


def _cs4_arithmetic_settings(data: dict) -> dict:
    """K's approved 13 values (28 Nov); the arithmetic uses no transaction category."""
    result = _with_drives(data, compressor=0.90, pump=0.86)
    for level, latent in (
        ("HP Steam", 1699.3),
        ("MP Steam", 1999.4),
        ("LP Steam", 2085.5),
    ):
        result["utilities"][level]["latent_heat_kJ_kg"] = latent
    result["utilities"]["Cooling Water"].update(
        heat_capacity_kJ_kgK=4.18, density_kg_m3=1000
    )
    result["heating_values"] = {
        component: {"value": value, "unit": "kJ/mol", "basis": "HHV"}
        for component, value in (
            ("Hydrogen", 285.830),
            ("Methane", 890.7),
            ("Benzene", 3300.9),
            ("Toluene", 3957.0),
        )
    }
    for name, price in (("toluene", 1033.0), ("hydrogen", 973.5)):
        result["prices"][name] = {
            "role": "raw_material",
            "unit": "USD/t",
            "value": price,
            "source_year": 2008,
        }
    result["sha256"] = settings_sha256(result)
    return result


def _plan(manifest: dict, *, credited=None) -> metrics_engine.EnginePlan:
    return metrics_engine.plan_from_manifest(
        manifest,
        product="Benzene",
        components=COMPONENTS,
        molecular_weights=MW,
        feeds={"S1": "toluene", "S3": "hydrogen"},
        credited_streams=credited,
    )


def _raw(oracle: dict, s: float) -> dict:
    duties = {
        k: oracle["duties_kW"][n] * s
        for k, n in NAMES.items()
        if k not in ("P-101A/B", "C-101A/B")
    }
    power = {k: oracle["duties_kW"][NAMES[k]] * s for k in ("P-101A/B", "C-101A/B")}
    benzene = oracle["streams"]["Benzene"]
    return {
        "duties_kW": duties,
        "power_kW": power,
        "product": {
            "benzene_mass_flow_kg_h": benzene["flows_kgmole_h"]["Benzene"]
            * MW["Benzene"]
            * s,
            "x_benzene": benzene["flows_kgmole_h"]["Benzene"] / benzene["F_kgmole_h"],
        },
        "bed_volumes_m3": {"R-101 Bed 1": 29.82 * s, "R-101 Bed 2": 11.19 * s},
        "utilities": {},
    }


def _scaled_cs4_raw(oracle, plan):
    scale = 1.5259706966389304
    raw = _raw(oracle, scale)
    raw["component_flows_kgmole_h"] = {
        f"{stream.stream}/{name}": oracle["streams"][stream.hysys_name][
            "flows_kgmole_h"
        ][name]
        * scale
        for stream in (*plan.feeds, *plan.credited_streams)
        for name in stream.components
    }
    return raw


def _utilities(plan) -> dict:
    return {stream.key: stream.utility for stream in plan.energy_streams}


class TestBuild:
    def test_the_cs4_plan_from_the_manifest(self, manifest):
        plan = _plan(manifest)
        assert {s.key for s in plan.energy_streams} == set(NAMES)
        assert {s.key: s.hysys_name for s in plan.energy_streams} == NAMES
        assert {s.key for s in plan.energy_streams if s.group == "power_kW"} == {
            "P-101A/B",
            "C-101A/B",
        }
        assert plan.columns == {"T-101": (25, True)}
        assert plan.beds == {"R-101": ("R-101 Bed 1", "R-101 Bed 2")}
        assert plan.compressor_efficiency == {"C-101A/B": 0.75}
        assert [(f.stream, f.material, f.components) for f in plan.feeds] == [
            ("S1", "toluene", ("Toluene",)),
            ("S3", "hydrogen", ("Hydrogen", "Methane")),
        ]
        assert plan.credited_streams is None

    def test_earlier_settings_gaps_are_listed_once(self, earlier_settings, manifest):
        engine = metrics_engine.MetricsEngine(
            settings=earlier_settings, plan=_plan(manifest)
        )
        missing = set(engine.missing)
        assert "plan: the credited streams (H2)" in missing
        assert {"prices.toluene (C1.1)", "prices.hydrogen (C1.1)"} <= missing
        assert sum("(H1)" in m for m in missing) == 5
        assert sum("(H4)" in m for m in missing) == 10
        assert {
            "sizing.electric_drive_efficiency_pump",
            "sizing.electric_drive_efficiency_compressor",
        } <= missing
        assert len(missing) == 20
        assert engine.version == metrics_engine.VERSION == "e2-3"

    def test_a_tag_resolves_like_a_name(self, frozen, manifest):
        plan = _plan(manifest)
        tagged = [
            metrics_engine.EnergyStreamPlan(
                s.key, s.unit, s.hysys_name, "Fired Heat (1000)", s.group
            )
            if s.key == "H-101"
            else s
            for s in plan.energy_streams
        ]
        engine = metrics_engine.MetricsEngine(
            settings=frozen,
            plan=metrics_engine.EnginePlan(
                **{**plan.__dict__, "energy_streams": tuple(tagged)}
            ),
        )
        assert engine._resolved["H-101"] == "Fired Heat"

    def test_resolve_utility(self, frozen):
        utilities = frozen["utilities"]
        assert metrics_engine.resolve_utility("LP Steam", utilities) == "LP Steam"
        assert (
            metrics_engine.resolve_utility("Refrigerant 1", utilities)
            == "Refrigeration"
        )
        assert metrics_engine.resolve_utility("Power", utilities) == "Electricity"
        with pytest.raises(MetricsError, match="neither a utility row"):
            metrics_engine.resolve_utility("Hot Oil", utilities)

    def test_a_row_name_that_is_another_rows_tag_is_refused(self, frozen, manifest):
        bad = copy.deepcopy(frozen)
        bad["utilities"]["Fired Heat"]["hysys_utility_tag"] = "LP Steam"
        with pytest.raises(MetricsError, match="also the hysys_utility_tag"):
            metrics_engine.MetricsEngine(settings=bad, plan=_plan(manifest))

    @pytest.mark.parametrize("reverse", [False, True])
    @pytest.mark.parametrize("alias", ["HP Steam", "Shared tag"])
    def test_ambiguous_utility_identifiers_are_refused_everywhere(
        self, frozen, manifest, alias, reverse
    ):
        utilities = frozen["utilities"]
        utilities["LP Steam"]["hysys_utility_tag"] = alias
        utilities["HP Steam"]["hysys_utility_tag"] = alias
        if reverse:
            utilities = dict(reversed(utilities.items()))
        for value in (alias, "Electricity"):
            with pytest.raises(MetricsError, match="two rows"):
                metrics_engine.resolve_utility(value, utilities)
        with pytest.raises(MetricsError, match="two rows"):
            metrics_engine.MetricsEngine(
                settings={**frozen, "utilities": utilities}, plan=_plan(manifest)
            )

    @pytest.mark.parametrize("tag", ["Power", "Site electric supply"])
    def test_manifest_electricity_tag_reads_the_same_power_as_the_row_name(
        self, frozen_drives, manifest, oracle, tag
    ):
        frozen_drives["utilities"]["Electricity"]["hysys_utility_tag"] = tag
        named = _plan(manifest)
        tagged_manifest = copy.deepcopy(manifest)
        tagged_manifest["units"]["P-101A/B"]["energy_stream"]["utility"] = tag
        tagged = _plan(tagged_manifest)
        by_name = metrics_engine.MetricsEngine(settings=frozen_drives, plan=named)
        by_tag = metrics_engine.MetricsEngine(settings=frozen_drives, plan=tagged)
        assert by_tag.read_plan() == by_name.read_plan()
        raw = _raw(oracle, 1.0)
        assert by_tag(
            results=raw, utilities=_utilities(tagged), settings=frozen_drives
        ) == (by_name(results=raw, utilities=_utilities(named), settings=frozen_drives))

    def test_a_refrigeration_load_is_refused_at_build(self, frozen, manifest):
        plan = _plan(manifest)
        cold = [
            metrics_engine.EnergyStreamPlan(
                s.key, s.unit, s.hysys_name, "Refrigeration", s.group
            )
            if s.key == "E-105"
            else s
            for s in plan.energy_streams
        ]
        with pytest.raises(MetricsError, match="hot-side temperature"):
            metrics_engine.MetricsEngine(
                settings=frozen,
                plan=metrics_engine.EnginePlan(
                    **{**plan.__dict__, "energy_streams": tuple(cold)}
                ),
            )

    def test_a_feed_without_a_material_is_refused(self, frozen, manifest):
        plan = _plan(manifest)
        feeds = (metrics_engine.StreamPlan("S1", "Toluene", ("Toluene",), None),)
        with pytest.raises(MetricsError, match="no material id"):
            metrics_engine.MetricsEngine(
                settings=frozen,
                plan=metrics_engine.EnginePlan(**{**plan.__dict__, "feeds": feeds}),
            )

    def test_omitting_a_priced_fresh_feed_is_refused_while_parsing(self, manifest):
        with pytest.raises(MetricsError, match="feed S3 has no material id"):
            metrics_engine.plan_from_manifest(
                manifest,
                product="Benzene",
                components=COMPONENTS,
                molecular_weights=MW,
                feeds={"S1": "toluene"},
                credited_streams=None,
            )

    def test_draw_composition_does_not_require_a_material_price(self, manifest):
        data = copy.deepcopy(manifest)
        data["streams"]["S15"]["composition"] = {"Benzene": 1.0}
        plan = _plan(data)
        assert {f.stream for f in plan.feeds} == {"S1", "S3"}

    def test_a_draw_with_composition_cannot_be_added_to_the_feed_price_map(
        self, manifest
    ):
        data = copy.deepcopy(manifest)
        data["streams"]["S15"]["composition"] = {"Benzene": 1.0}
        with pytest.raises(MetricsError, match="S15.*external feed"):
            metrics_engine.plan_from_manifest(
                data,
                product="Benzene",
                components=COMPONENTS,
                molecular_weights=MW,
                feeds={"S1": "toluene", "S3": "hydrogen", "S15": "benzene"},
                credited_streams=None,
            )

    def test_missing_feed_molecular_weight_is_refused_before_the_first_row(
        self, frozen, manifest
    ):
        plan = _plan(manifest)
        weights = dict(MW)
        del weights["Methane"]
        with pytest.raises(MetricsError, match=r"S3.*molecular weight.*Methane"):
            metrics_engine.MetricsEngine(
                settings=frozen, plan=replace(plan, molecular_weights=weights)
            )

    def test_a_unit_missing_from_the_cost_table_is_refused(self, frozen, manifest):
        plan = _plan(manifest)
        with pytest.raises(MetricsError, match="cost table lacks"):
            metrics_engine.MetricsEngine(
                settings=frozen,
                plan=metrics_engine.EnginePlan(
                    **{**plan.__dict__, "units": (*plan.units, "X-9")}
                ),
            )

    def test_co2_among_the_components_is_refused(self, frozen, manifest):
        plan = _plan(manifest)
        with pytest.raises(MetricsError, match="process CO2"):
            metrics_engine.MetricsEngine(
                settings=frozen,
                plan=metrics_engine.EnginePlan(
                    **{**plan.__dict__, "components": (*COMPONENTS, "CO2")}
                ),
            )

    @pytest.mark.parametrize("component", ["Carbon Dioxide", "CARBONDIOXIDE", "co2"])
    def test_co2_identity_ignores_case_and_reports_the_original_name(
        self, frozen, manifest, component
    ):
        plan = replace(
            _plan(manifest),
            components=(*COMPONENTS, component),
            molecular_weights={**MW, component: 44.009},
        )
        with pytest.raises(MetricsError, match=rf"{component}.*process CO2"):
            metrics_engine.MetricsEngine(settings=frozen, plan=plan)

    def test_similar_names_are_not_co2_aliases(self, frozen, manifest):
        component = "CO2 tracer"
        plan = replace(
            _plan(manifest),
            components=(*COMPONENTS, component),
            molecular_weights={**MW, component: 44.009},
        )
        metrics_engine.MetricsEngine(settings=frozen, plan=plan)

    def test_unfrozen_settings_are_refused(self, frozen, manifest):
        with pytest.raises(MetricsError, match="not frozen"):
            metrics_engine.MetricsEngine(
                settings={**frozen, "sha256": None}, plan=_plan(manifest)
            )

    def test_an_electricity_load_must_be_a_power_read(self, frozen, manifest):
        plan = _plan(manifest)
        wrong = [
            metrics_engine.EnergyStreamPlan(
                s.key, s.unit, s.hysys_name, s.utility, "duties_kW"
            )
            if s.key == "P-101A/B"
            else s
            for s in plan.energy_streams
        ]
        with pytest.raises(MetricsError, match="power_kW"):
            metrics_engine.MetricsEngine(
                settings=frozen,
                plan=metrics_engine.EnginePlan(
                    **{**plan.__dict__, "energy_streams": tuple(wrong)}
                ),
            )


class TestConfigurationIdentity:
    def test_configuration_distinguishes_materials_credits_weights_and_costs(
        self, frozen, manifest
    ):
        from sketch2sim.optim import sizing

        plan = _plan(manifest)

        def digest(candidate, costs=sizing.CS4_COST_TABLE):
            return metrics_engine.MetricsEngine(
                settings=frozen, plan=candidate, cost_table=costs
            ).configuration_sha256

        identity = digest(plan)
        assert len(bytes.fromhex(identity)) == 32
        assert (
            digest(replace(plan, molecular_weights=dict(reversed(MW.items()))))
            == identity
        )
        assert digest(_plan(manifest, credited=[])) != identity
        assert digest(_plan(manifest, credited=["S16"])) != digest(
            _plan(manifest, credited=["S17"])
        )
        assert digest(replace(plan, components=plan.components[::-1])) != identity
        reassigned = replace(plan.feeds[1], material="toluene")
        assert digest(replace(plan, feeds=(plan.feeds[0], reassigned))) != identity
        assert (
            digest(replace(plan, molecular_weights={**MW, "Methane": 20.0})) != identity
        )
        assert digest(replace(plan, cs4_purge_stream=None)) != identity
        no_pump = {
            **sizing.CS4_COST_TABLE,
            "P-101A/B": "no cost item in this configuration",
        }
        assert digest(plan, no_pump) != identity
        assert digest(plan, {**sizing.CS4_COST_TABLE, "unused": "unused"}) == identity

    @pytest.mark.parametrize("change", ["unit map", "feed composition"])
    def test_equivalent_manifest_maps_give_the_same_reads_row_and_digest(
        self, frozen, manifest, oracle, change
    ):
        reordered = copy.deepcopy(manifest)
        if change == "unit map":
            reordered["units"] = dict(reversed(reordered["units"].items()))
        else:
            feed = reordered["streams"]["S3"]
            feed["composition"] = dict(reversed(feed["composition"].items()))
        named = _plan(manifest, credited=["S16", "S17", "S19"])
        other = _plan(reordered, credited=["S16", "S17", "S19"])
        a = metrics_engine.MetricsEngine(settings=frozen, plan=named)
        b = metrics_engine.MetricsEngine(settings=frozen, plan=other)
        raw = _raw(oracle, 1.0)
        raw["component_flows_kgmole_h"] = {
            f"{stream.stream}/{component}": value
            for stream in (*named.feeds, *named.credited_streams)
            for component, value in oracle["streams"][stream.hysys_name][
                "flows_kgmole_h"
            ].items()
        }
        assert a(results=raw, utilities=_utilities(named), settings=frozen) == b(
            results=raw, utilities=_utilities(other), settings=frozen
        )
        assert a.configuration_sha256 == b.configuration_sha256
        assert a.read_plan() == b.read_plan()
        # Bed order is the reactor's physical sequence.
        reordered["units"]["R-101"]["beds"].reverse()
        reversed_beds = metrics_engine.MetricsEngine(
            settings=frozen, plan=_plan(reordered, credited=["S16", "S17", "S19"])
        )
        assert reversed_beds.configuration_sha256 != a.configuration_sha256

    def test_settings_and_plan_mutation_cannot_change_an_existing_row(
        self, frozen, manifest, oracle
    ):
        plan = _plan(manifest)
        engine = metrics_engine.MetricsEngine(settings=frozen, plan=plan)
        digest = engine.configuration_sha256
        raw = _raw(oracle, 1.0)
        first = engine(results=raw, utilities=_utilities(plan), settings=frozen)
        # Caller-owned mappings can still change after construction.
        plan.beds["R-101"] = ("other bed",)
        plan.molecular_weights["Hydrogen"] = 200.0
        frozen["sizing"]["tray_spacing_m"]["value"] = 3.0
        assert engine.configuration_sha256 == digest
        assert engine(results=raw, utilities=_utilities(plan), settings=frozen) == first
        with pytest.raises(AttributeError):
            engine.configuration_sha256 = "0" * 64


class TestCall:
    def test_shape_and_metrics_on_earlier_settings(
        self, earlier_settings, manifest, oracle
    ):
        plan = _plan(manifest)
        engine = metrics_engine.MetricsEngine(settings=earlier_settings, plan=plan)
        s = 12500.0 / (
            oracle["streams"]["Benzene"]["flows_kgmole_h"]["Benzene"] * MW["Benzene"]
        )
        out = engine(
            results=_raw(oracle, s),
            utilities=_utilities(plan),
            settings=earlier_settings,
        )
        assert tuple(out) == metrics_engine.ENGINE_KEYS
        assert tuple(out["metrics"]) == metrics_engine.METRIC_KEYS
        m = out["metrics"]
        assert (
            m["capex_MUSD"] is None
            and m["opex_MUSD_y"] is None
            and m["recovery"] is None
        )
        assert m["co2e_kg_t"] is None and m["co2e_annual_t_y"] is None
        assert m["energy_GJ_t"] is None
        assert m["purity"] == pytest.approx(0.9949998955856204)
        b = out["e2_breakdown"]
        assert b["capex_by_unit_MUSD"] is None
        assert b["energy_MW"]["final_thermal"] > 0
        assert b["energy_MW"]["final_electrical"] is None
        assert b["co2e_kg_h"]["scope1_fired"] > 0 and b["co2e_kg_h"]["scope1_steam"] > 0
        assert b["co2e_kg_h"]["scope2"] is None
        assert set(b["utility_cost_by_unit_MUSD_y"]) == set(NAMES)
        assert b["sizes"]["T-101"]["height_m"] == pytest.approx(29.47)
        assert b["sizes"]["R-101"]["volume_m3"] == pytest.approx((29.82 + 11.19) * s)
        assert (
            b["energy_MW"]["basis"] == "NCV"
            and b["energy_MW"]["energy_GJ_t_is"] == "primary"
        )
        assert b["prices_used"] == out["prices_used"] == ["prices.natural_gas"]
        f = out["flags"]
        assert f["derived"] == [
            "not computed: capex_MUSD null",
            "not computed: opex_MUSD_y null",
        ]
        assert f["recovery"] == [metrics_engine.FLAG_RECOVERY]
        assert all(isinstance(v, list) and v == sorted(v) and v for v in f.values())
        json.dumps(out, allow_nan=False)  # plain JSON

    def test_ledger_derived_gives_none_for_the_shipped_case(
        self, frozen, manifest, oracle
    ):
        from sketch2sim.optim import metrics

        plan = _plan(manifest)
        engine = metrics_engine.MetricsEngine(settings=frozen, plan=plan)
        out = engine(
            results=_raw(oracle, 1.0), utilities=_utilities(plan), settings=frozen
        )
        assert (
            metrics.ledger_derived(
                frozen,
                capex_MUSD=out["metrics"]["capex_MUSD"],
                opex_MUSD_y=out["metrics"]["opex_MUSD_y"],
                capex_by_unit_MUSD=out["e2_breakdown"]["capex_by_unit_MUSD"],
                prices_used=out["prices_used"],
            )
            is None
        )

    def test_no_utilities_take_the_build_table_with_a_flag(
        self, frozen, manifest, oracle
    ):
        engine = metrics_engine.MetricsEngine(settings=frozen, plan=_plan(manifest))
        out = engine(results=_raw(oracle, 1.0), utilities=None, settings=frozen)
        assert out["flags"]["plan"] == [metrics_engine.FLAG_UTILITIES_FROM_BUILD]

    def test_other_utilities_are_refused(self, frozen, manifest, oracle):
        plan = _plan(manifest)
        engine = metrics_engine.MetricsEngine(settings=frozen, plan=plan)
        with pytest.raises(MetricsError, match="utilities differ"):
            engine(
                results=_raw(oracle, 1.0),
                utilities={**_utilities(plan), "E-101": "MP Steam"},
                settings=frozen,
            )

    def test_other_settings_are_refused(self, frozen, manifest, oracle):
        plan = _plan(manifest)
        engine = metrics_engine.MetricsEngine(settings=frozen, plan=plan)
        other = {**frozen, "sha256": "f" * 64}
        with pytest.raises(MetricsError, match="not the frozen settings"):
            engine(
                results=_raw(oracle, 1.0), utilities=_utilities(plan), settings=other
            )

    @pytest.mark.parametrize("bad", [float("nan"), float("inf"), "12", True])
    def test_a_present_read_that_is_not_a_finite_number_is_refused(
        self, frozen, manifest, oracle, bad
    ):
        plan = _plan(manifest)
        engine = metrics_engine.MetricsEngine(settings=frozen, plan=plan)
        raw = _raw(oracle, 1.0)
        raw["duties_kW"]["E-101"] = bad
        with pytest.raises(MetricsError):
            engine(results=raw, utilities=_utilities(plan), settings=frozen)

    def test_a_missing_read_makes_its_metrics_null_and_flagged(
        self, frozen_drives, manifest, oracle
    ):
        plan = _plan(manifest)
        engine = metrics_engine.MetricsEngine(settings=frozen_drives, plan=plan)
        raw = _raw(oracle, 1.0)
        del raw["duties_kW"]["E-101"]
        out = engine(results=raw, utilities=_utilities(plan), settings=frozen_drives)
        assert (
            out["metrics"]["co2e_kg_t"] is None
            and out["metrics"]["energy_GJ_t"] is None
        )
        assert "read missing: raw.duties_kW.E-101" in out["flags"]["E-101"]

    def test_a_negative_duty_is_flagged_never_raised(
        self, frozen_drives, manifest, oracle
    ):
        plan = _plan(manifest)
        engine = metrics_engine.MetricsEngine(settings=frozen_drives, plan=plan)
        raw = _raw(oracle, 1.0)
        a = engine(results=raw, utilities=_utilities(plan), settings=frozen_drives)
        raw["duties_kW"]["H-101"] = -raw["duties_kW"]["H-101"]
        b = engine(results=raw, utilities=_utilities(plan), settings=frozen_drives)
        assert b["metrics"]["co2e_kg_t"] == a["metrics"]["co2e_kg_t"]
        assert "duty_sign: negative read, |Q| counted" in b["flags"]["H-101"]

    @pytest.mark.parametrize("fraction", [-0.01, 0.0, 0.42, 1.0, 1.2])
    def test_purity_preserves_raw_fraction_and_flags_only_physical_errors(
        self, frozen, manifest, oracle, fraction
    ):
        plan = _plan(manifest)
        engine = metrics_engine.MetricsEngine(settings=frozen, plan=plan)
        raw = _raw(oracle, 1.0)
        raw["product"]["x_benzene"] = fraction
        out = engine(results=raw, utilities=_utilities(plan), settings=frozen)
        assert out["metrics"]["purity"] == fraction
        if 0 <= fraction <= 1:
            assert "purity" not in out["flags"]
        else:
            assert any(
                "raw.product.x_benzene" in f and str(fraction) in f and "[0, 1]" in f
                for f in out["flags"]["purity"]
            )

    @pytest.mark.parametrize("nonfinite", [float("nan"), float("inf")])
    @pytest.mark.parametrize("missing_first", [False, True])
    def test_present_nonfinite_component_is_refused_even_with_a_missing_component(
        self, frozen, manifest, oracle, nonfinite, missing_first
    ):
        plan = _plan(manifest)
        bad = "Methane" if missing_first else "Hydrogen"
        engine = metrics_engine.MetricsEngine(settings=frozen, plan=plan)
        raw = _raw(oracle, 1.0)
        raw["component_flows_kgmole_h"] = {f"S3/{bad}": nonfinite}
        with pytest.raises(
            MetricsError, match=rf"raw.component_flows_kgmole_h.S3/{bad}"
        ):
            engine(results=raw, utilities=_utilities(plan), settings=frozen)

    def test_partial_feed_purge_and_credit_retain_missing_and_negative_evidence(
        self, frozen_drives, manifest, oracle
    ):
        plan = _plan(manifest, credited=["S16", "S17"])
        engine = metrics_engine.MetricsEngine(settings=frozen_drives, plan=plan)
        raw = _raw(oracle, 1.0)
        raw["component_flows_kgmole_h"] = {
            "S3/Hydrogen": -1.0,
            "S16/Hydrogen": -2.0,
            "S17/Hydrogen": -3.0,
        }
        out = engine(results=raw, utilities=_utilities(plan), settings=frozen_drives)
        for subject, stream, value in [
            ("S3", "S3", -1.0),
            ("S16", "S16", -2.0),
            ("purge_combustion", "S16", -2.0),
            ("S17", "S17", -3.0),
        ]:
            flags = out["flags"][subject]
            assert any("missing" in f and f"{stream}/Methane" in f for f in flags)
            assert any(f"{stream}/Hydrogen" in f and str(value) in f for f in flags)
        breakdown = out["e2_breakdown"]
        assert breakdown["raw_material_cost_MUSD_y"]["S3"] is None
        assert breakdown["credit_MUSD_y"] == {"S16": None, "S17": None}
        assert breakdown["co2e_kg_h"]["purge_combustion"] is None
        assert out["metrics"]["opex_MUSD_y"] is None
        assert out["metrics"]["co2e_kg_t"] is not None

    @pytest.mark.parametrize("exponent, active", [(0.05, True), (0.0, False)])
    def test_required_uv_pressure_is_reported_at_build_without_losing_energy(
        self, frozen_drives, manifest, oracle, exponent, active
    ):
        for name in ("LP Steam", "MP Steam", "HP Steam"):
            frozen_drives["utilities"][name]["latent_heat_kJ_kg"] = 2000.0  # synthetic
        hp = frozen_drives["utilities"]["HP Steam"]
        hp.update(pressure_barg=None, by=exponent)
        plan = _plan(manifest)
        engine = metrics_engine.MetricsEngine(settings=frozen_drives, plan=plan)
        path = "utilities.HP Steam.pressure_barg"
        assert (path in engine.missing) is active
        out = engine(
            results=_raw(oracle, 1.0),
            utilities=_utilities(plan),
            settings=frozen_drives,
        )
        cost = out["e2_breakdown"]["utility_cost_by_unit_MUSD_y"]["E-101"]
        assert (cost is None) is active
        if active:
            assert any(path in f for f in out["flags"]["opex_MUSD_y"])
        assert out["metrics"]["energy_GJ_t"] is not None

    def test_item_costing_flags_reach_the_engine_report(self, frozen, manifest, oracle):
        from sketch2sim.optim import metrics

        plan = replace(_plan(manifest), units=("R-101",))
        row = metrics.correlation_row(frozen, "Pressure vessels: Vertical")
        row.update(B1=1.0, B2=2.0, F_M=1.0)  # synthetic applied only in this test
        engine = metrics_engine.MetricsEngine(settings=frozen, plan=plan)
        out = engine(
            results=_raw(oracle, 1.0), utilities=_utilities(plan), settings=frozen
        )
        assert out["metrics"]["capex_MUSD"] > 0
        assert metrics.FLAG_PRESSURE_FACTOR_GAP_EQ_A2 in out["flags"]["R-101"]

    def test_two_calls_on_one_point_give_one_row(self, frozen, manifest, oracle):
        plan = _plan(manifest)
        engine = metrics_engine.MetricsEngine(settings=frozen, plan=plan)
        raw = _raw(oracle, 1.0)
        assert engine(
            results=raw, utilities=_utilities(plan), settings=frozen
        ) == engine(
            results=copy.deepcopy(raw), utilities=_utilities(plan), settings=frozen
        )


class TestDriveEfficiency:
    def test_calculations_cannot_read_the_hydrogen_price_transaction_basis(
        self, frozen, manifest, oracle
    ):
        class GuardedPrice(UserDict):
            def __getitem__(self, key):
                assert key != "basis", "E2 read the hydrogen transaction basis"
                return super().__getitem__(key)

        # C0 has already frozen an unmodified copy of the shipped numerical rows.
        # Keep its stored identity and forbid reading the reporting label from E2.
        guarded = GuardedPrice()
        guarded.data = frozen["prices"]["hydrogen"]
        frozen["prices"]["hydrogen"] = guarded
        plan = _plan(manifest, credited=["S16", "S17", "S19"])
        engine = metrics_engine.MetricsEngine(settings=frozen, plan=plan)
        assert set(engine.missing_by_objective) == {"capex_MUSD"}
        assert not engine.conditional_missing_by_objective
        out = engine(
            results=_scaled_cs4_raw(oracle, plan),
            utilities=_utilities(plan),
            settings=frozen,
        )
        assert out["e2_breakdown"]["raw_material_cost_MUSD_y"]["S3"] > 0
        assert tuple(
            out["metrics"][key] for key in ("opex_MUSD_y", "energy_GJ_t", "co2e_kg_t")
        ) == pytest.approx(
            (135.1454984147, 7.2276560772, 405.5303772537), rel=0, abs=5e-8
        )

    def test_probe11_cs4_whole_feed_and_three_credits_with_both_drive_scenarios(
        self, frozen, manifest, oracle
    ):
        # Archived probe-11 JSON is arithmetic input on its recorded basis.
        # N13's independent predictions use the approved conversion rows.
        approved = _cs4_arithmetic_settings(frozen)
        unity = _with_drives(approved, compressor=1.0, pump=1.0)
        plan = _plan(manifest, credited=["S16", "S17", "S19"])
        raw = _scaled_cs4_raw(oracle, plan)
        results = []
        for settings, expected in (
            (unity, (135.1376903806, 7.2210869563, 405.1945261450)),
            (approved, (135.1454984147, 7.2276560772, 405.5303772537)),
        ):
            engine = metrics_engine.MetricsEngine(settings=settings, plan=plan)
            out = engine(results=raw, utilities=_utilities(plan), settings=settings)
            actual = tuple(
                out["metrics"][key]
                for key in ("opex_MUSD_y", "energy_GJ_t", "co2e_kg_t")
            )
            assert actual == pytest.approx(expected, abs=5e-8, rel=0)
            results.append(out)
        before, after = results
        assert after["metrics"]["opex_MUSD_y"] - before["metrics"][
            "opex_MUSD_y"
        ] == pytest.approx(0.0078080340689, abs=5e-10, rel=0)
        b, a = before["e2_breakdown"], after["e2_breakdown"]
        for key, efficiency in (("P-101A/B", 0.86), ("C-101A/B", 0.90)):
            assert a["utility_cost_by_unit_MUSD_y"][key] == pytest.approx(
                b["utility_cost_by_unit_MUSD_y"][key] / efficiency
            )
        assert a["sizes"] == b["sizes"]
        assert a["sizes"]["P-101A/B"]["shaft_power_kW"] == pytest.approx(
            raw["power_kW"]["P-101A/B"]
        )
        assert a["energy_MW"]["final_thermal"] == b["energy_MW"]["final_thermal"]
        assert a["raw_material_cost_MUSD_y"] == b["raw_material_cost_MUSD_y"]
        assert a["credit_MUSD_y"] == b["credit_MUSD_y"]

    @pytest.mark.parametrize("problem", ["absent", "blank", "unsupported kind"])
    def test_a_drive_gap_preserves_available_costs_thermal_emissions_and_shaft_sizing(
        self, frozen, manifest, oracle, problem
    ):
        settings = _cs4_arithmetic_settings(frozen)
        data = copy.deepcopy(manifest)
        row = "electric_drive_efficiency_pump"
        gap = "sizing." + row
        if problem == "absent":
            del settings["sizing"][row]
        elif problem == "blank":
            settings["sizing"][row]["value"] = None
        else:
            data["units"]["P-101A/B"]["type"] = "unidentified motor"
            gap = "units.P-101A/B.type"
        settings["sha256"] = settings_sha256(settings)
        plan = _plan(data, credited=[])
        engine = metrics_engine.MetricsEngine(settings=settings, plan=plan)
        assert any(gap in item for item in engine.missing)
        raw = _raw(oracle, 1.0)
        raw["component_flows_kgmole_h"] = {
            "S1/Toluene": 108.7,
            "S3/Hydrogen": 286,
            "S3/Methane": 15,
        }
        out = engine(results=raw, utilities=_utilities(plan), settings=settings)
        assert any(gap in f for f in out["flags"]["P-101A/B"])
        assert all(
            out["metrics"][key] is None
            for key in ("opex_MUSD_y", "energy_GJ_t", "co2e_kg_t", "co2e_annual_t_y")
        )
        assert out["metrics"]["purity"] > 0
        by_unit = out["e2_breakdown"]["utility_cost_by_unit_MUSD_y"]
        assert by_unit["P-101A/B"] is None and all(
            v is not None for k, v in by_unit.items() if k != "P-101A/B"
        )
        assert out["e2_breakdown"]["co2e_kg_h"]["scope1_steam"] > 0
        assert out["e2_breakdown"]["co2e_kg_h"]["scope2"] is None
        assert out["e2_breakdown"]["sizes"]["P-101A/B"][
            "shaft_power_kW"
        ] == pytest.approx(raw["power_kW"]["P-101A/B"])
        if problem == "unsupported kind":
            original = metrics_engine.MetricsEngine(
                settings=settings, plan=_plan(manifest, credited=[])
            )
            assert original.configuration_sha256 != engine.configuration_sha256

    @pytest.mark.parametrize(
        "bad",
        [
            {"value": 86, "unit": "%"},
            {"value": 0, "unit": "-"},
            {"value": 1.01, "unit": "-"},
            {"value": "0.86", "unit": "-"},
            {"unit": "-"},
            0.86,
        ],
    )
    def test_malformed_present_drive_row_fails_at_build(
        self, frozen_drives, manifest, bad
    ):
        key = "electric_drive_efficiency_pump"
        frozen_drives["sizing"][key] = bad
        with pytest.raises(MetricsError, match="sizing.electric_drive_efficiency_pump"):
            metrics_engine.MetricsEngine(settings=frozen_drives, plan=_plan(manifest))


class TestPurgePotential:
    @pytest.mark.parametrize("credited", [None, [], ["S16", "S17", "S19"]])
    def test_only_the_cs4_purge_carbon_enters_the_conditional_kg_h(
        self, frozen_drives, manifest, oracle, credited
    ):
        plan = _plan(manifest, credited=credited)
        assert plan.cs4_purge_stream == "S16"
        engine = metrics_engine.MetricsEngine(settings=frozen_drives, plan=plan)
        raw = _raw(oracle, 1.0)
        no_purge = engine(
            results=raw, utilities=_utilities(plan), settings=frozen_drives
        )
        flows = {
            "S16/Hydrogen": 5.0,
            "S16/Methane": 1.0,
            "S16/Benzene": 2.0,
            "S16/Toluene": 3.0,
        }
        for outlet in ("S17", "S19"):
            flows.update({f"{outlet}/{c}": 10000.0 for c in COMPONENTS})
        raw["component_flows_kgmole_h"] = flows
        out = engine(results=raw, utilities=_utilities(plan), settings=frozen_drives)
        potential = out["e2_breakdown"]["co2e_kg_h"]["purge_combustion"]
        assert potential == pytest.approx((1 + 2 * 6 + 3 * 7) * 44.009)
        assert out["metrics"]["co2e_kg_t"] == no_purge["metrics"]["co2e_kg_t"]
        assert (
            out["metrics"]["co2e_annual_t_y"] == no_purge["metrics"]["co2e_annual_t_y"]
        )
        assert out["flags"]["purge_combustion"] == [metrics_engine.FLAG_PURGE_CO2]
        assert (
            "S16" in metrics_engine.FLAG_PURGE_CO2
            and "kg CO2/h" in metrics_engine.FLAG_PURGE_CO2
        )
        raw["component_flows_kgmole_h"] = {k: 0.0 for k in flows}
        zero = engine(results=raw, utilities=_utilities(plan), settings=frozen_drives)
        assert zero["e2_breakdown"]["co2e_kg_h"]["purge_combustion"] == 0.0

    def test_historical_input_is_scaled_once_for_s16_alone(
        self, frozen, manifest, oracle
    ):
        plan = _plan(manifest, credited=["S16", "S17", "S19"])
        engine = metrics_engine.MetricsEngine(settings=frozen, plan=plan)
        for scale in (1.0, 1.5):
            raw = _raw(oracle, scale)
            raw["component_flows_kgmole_h"] = {
                f"{stream.stream}/{component}": value * scale
                for stream in plan.credited_streams
                for component, value in oracle["streams"][stream.hysys_name][
                    "flows_kgmole_h"
                ].items()
            }
            out = engine(results=raw, utilities=_utilities(plan), settings=frozen)
            # Stoichiometric prediction from the old probe-11 JSON, at reference feed.
            assert out["e2_breakdown"]["co2e_kg_h"][
                "purge_combustion"
            ] == pytest.approx(6094.896987375 * scale, abs=1e-8)

    def test_unrepresentable_purge_potential_leaves_the_other_metrics_available(
        self, frozen_drives, manifest, oracle
    ):
        plan = _plan(manifest)
        engine = metrics_engine.MetricsEngine(settings=frozen_drives, plan=plan)
        raw = _raw(oracle, 1.0)
        raw["component_flows_kgmole_h"] = {f"S16/{c}": 1e308 for c in COMPONENTS}
        out = engine(results=raw, utilities=_utilities(plan), settings=frozen_drives)
        assert out["e2_breakdown"]["co2e_kg_h"]["purge_combustion"] is None
        assert any("numeric range" in f for f in out["flags"]["purge_combustion"])
        assert out["metrics"]["co2e_kg_t"] is not None

    @pytest.mark.parametrize("missing", [True, False])
    def test_missing_and_negative_component_flows_leave_a_named_null(
        self, frozen_drives, manifest, oracle, missing
    ):
        plan = _plan(manifest, credited=["S17", "S19"])
        engine = metrics_engine.MetricsEngine(settings=frozen_drives, plan=plan)
        raw = _raw(oracle, 1.0)
        flows = {f"S16/{c}": 1.0 for c in COMPONENTS}
        if missing:
            del flows["S16/Hydrogen"]
        else:
            flows["S16/Hydrogen"] = -1.0
        raw["component_flows_kgmole_h"] = flows
        out = engine(results=raw, utilities=_utilities(plan), settings=frozen_drives)
        assert out["e2_breakdown"]["co2e_kg_h"]["purge_combustion"] is None
        assert any(
            "raw.component_flows_kgmole_h.S16/Hydrogen" in f
            and ("missing" in f if missing else "-1.0" in f)
            for f in out["flags"]["purge_combustion"]
        )
        assert out["metrics"]["co2e_kg_t"] is not None

    def test_an_s16_label_and_fuel_credit_alone_do_not_identify_the_physical_purge(
        self, frozen, manifest, oracle
    ):
        changed = copy.deepcopy(manifest)
        changed["units"]["TEE_FROM_V-102_OVERHEAD"]["splits"][1]["variable_id"] = (
            "another_split"
        )
        plan = _plan(changed, credited=["S16"])
        assert plan.cs4_purge_stream is None
        raw = _raw(oracle, 1.0)
        raw["component_flows_kgmole_h"] = {f"S16/{c}": 5.0 for c in COMPONENTS}
        engine = metrics_engine.MetricsEngine(settings=frozen, plan=plan)
        out = engine(results=raw, utilities=_utilities(plan), settings=frozen)
        assert out["e2_breakdown"]["co2e_kg_h"]["purge_combustion"] is None
        assert any("unidentified" in f for f in out["flags"]["purge_combustion"])

    def test_unrecognized_purge_component_has_no_assumed_carbon_count(
        self, frozen, manifest, oracle
    ):
        plan = replace(_plan(manifest), components=(*COMPONENTS, "Other species"))
        raw = _raw(oracle, 1.0)
        raw["component_flows_kgmole_h"] = {f"S16/{c}": 5.0 for c in plan.components}
        engine = metrics_engine.MetricsEngine(settings=frozen, plan=plan)
        out = engine(results=raw, utilities=_utilities(plan), settings=frozen)
        assert out["e2_breakdown"]["co2e_kg_h"]["purge_combustion"] is None
        assert any("Other species" in f for f in out["flags"]["purge_combustion"])

    def test_carbon_counts_and_co2_mass_match_the_established_formula_table(self):
        from sketch2sim.optim.specification import ATOMIC_WEIGHTS, FORMULAS

        assert metrics_engine._CS4_CARBON_ATOMS == {
            name: dict(atoms).get("C", 0) for name, atoms in FORMULAS.items()
        }
        assert (
            metrics_engine._CO2_KG_PER_KGMOLE
            == ATOMIC_WEIGHTS["C"] + 2 * ATOMIC_WEIGHTS["O"]
        )


class TestReadPlan:
    def test_every_entry_is_in_the_closed_table(self, frozen, manifest):
        engine = metrics_engine.MetricsEngine(settings=frozen, plan=_plan(manifest))
        entries = engine.read_plan()
        for e in entries:
            word, member, unit, cls = metrics_engine.READ_MEMBERS[e["group"]]
            assert (e["object"], e["member"], e["unit"], e["class"]) == (
                word,
                member,
                unit,
                cls,
            )
        groups = {e["group"] for e in entries}
        assert groups == set(metrics_engine.READ_MEMBERS)
        assert sum(e["group"] in ("duties_kW", "power_kW") for e in entries) == 9

    def test_temperatures_are_read_only_for_active_exchanger_services(
        self, frozen, manifest
    ):
        plan = _plan(manifest)
        engine = metrics_engine.MetricsEngine(settings=frozen, plan=plan)
        required = {
            "Mixer outlet to E-101",
            "Preheated Feed",
            "Reactor Effluent",
            "Cooled Reactor Effluent",
            "Column Bottoms",
        }
        reads = engine.read_plan()
        assert {r["name"] for r in reads if r["group"] == "stream_T_C"} == required
        assert {r["key"] for r in reads if r["group"] == "duties_kW"} >= {
            "E-102",
            "E-103",
            "E-105",
        }
        subset = metrics_engine.MetricsEngine(
            settings=frozen, plan=replace(plan, units=("E-101",))
        )
        assert {
            r["name"] for r in subset.read_plan() if r["group"] == "stream_T_C"
        } == {"Mixer outlet to E-101", "Preheated Feed"}

    def test_missing_u_is_visible_at_build_and_does_not_require_temperatures(
        self, frozen_drives, manifest, oracle
    ):
        service = "gas-cooling water"
        del frozen_drives["sizing"]["u_by_service_W_m2K"][service]
        plan = _plan(manifest)
        engine = metrics_engine.MetricsEngine(settings=frozen_drives, plan=plan)
        missing = f"sizing.u_by_service_W_m2K.{service}"
        assert missing in engine.missing
        reads = engine.read_plan()
        assert not {"Reactor Effluent", "Cooled Reactor Effluent"} & {
            r["name"] for r in reads if r["group"] == "stream_T_C"
        }
        assert any(r["key"] == "E-102" and r["group"] == "duties_kW" for r in reads)
        out = engine(
            results=_raw(oracle, 1.0),
            utilities=_utilities(plan),
            settings=frozen_drives,
        )
        assert out["e2_breakdown"]["sizes"]["E-102"]["area_m2"] is None
        assert any(missing in flag for flag in out["flags"]["E-102"])
        assert out["metrics"]["energy_GJ_t"] is not None

    def test_the_reads_the_fake_serves_pass_through_the_gate_reader(
        self, frozen_drives, manifest
    ):
        # The fake backend, a session on it, the gate's live reader: the read plan's
        # entries for what the fake serves become constraints.Read and are read.
        backend = fake.FakeHysys()
        base = "C:/fake/cs4_base.hsc"
        backend.add_case(base)
        session = backend.session()
        session.start()
        session.open(base)
        reader = gate.live_reader(backend.lookup, fake.COMPONENTS)
        plan = _plan(manifest)
        engine = metrics_engine.MetricsEngine(settings=frozen_drives, plan=plan)
        raw: dict = {g: {} for g in metrics_engine.READ_MEMBERS}
        served = 0
        for e in engine.read_plan():
            if e["object"] == "stream" and e["name"] not in fake.STREAMS:
                continue
            read = Read(
                object=e["object"],
                name=e["name"],
                member=e["member"],
                unit=e["unit"],
                components=e["components"],
            )
            value = reader(read)
            raw[e["group"]][e["key"]] = (
                sum(value.values()) if isinstance(value, dict) else value
            )
            served += 1
        assert served >= 9
        for key, name in NAMES.items():
            group = "power_kW" if key in ("P-101A/B", "C-101A/B") else "duties_kW"
            assert raw[group][key] == pytest.approx(fake.ENERGY_STREAMS[name][1])
        raw["product"] = {"benzene_mass_flow_kg_h": 12500.0, "x_benzene": 0.995}
        raw["bed_volumes_m3"] = {"R-101 Bed 1": 29.82, "R-101 Bed 2": 11.19}
        out = engine(results=raw, utilities=_utilities(plan), settings=frozen_drives)
        assert out["metrics"]["co2e_kg_t"] is not None and math.isfinite(
            out["metrics"]["co2e_kg_t"]
        )


def test_the_family_table_equals_the_catalogue():
    from sketch2sim.optim import metrics

    assert metrics.UTILITY_FAMILIES == {
        name: rule.family for name, rule in UTILITY_RULES.items()
    }


def test_the_engine_imports_only_k_modules_metrics_and_economics():
    import ast

    allowed_optim = {
        "economics",
        "metrics",
        "opex",
        "energy_co2e",
        "sizing",
        "capex_costing",
        "column_hydraulics",
    }
    for module in (
        "metrics_engine",
        "opex",
        "energy_co2e",
        "sizing",
        "capex_costing",
        "column_hydraulics",
    ):
        path = ROOT / "sketch2sim" / "optim" / f"{module}.py"
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if (
                isinstance(node, ast.ImportFrom)
                and node.module
                and node.module.startswith("sketch2sim")
            ):
                if node.module == "sketch2sim.optim":
                    names = {a.name for a in node.names}
                else:
                    names = {node.module.rsplit(".", 1)[-1]}
                assert names <= allowed_optim, (module, names)
            if isinstance(node, ast.Import):
                assert not any(a.name.startswith("sketch2sim") for a in node.names), (
                    module
                )


class TestObjectivePreflight:
    @staticmethod
    def engine(data, plan):
        data["sha256"] = settings_sha256(data)
        return metrics_engine.MetricsEngine(settings=data, plan=plan)

    @pytest.fixture
    def costable_case(self, frozen, manifest):
        from sketch2sim.optim import metrics

        # Reuse the synthetic vessel correlation of test_item_costing_flags_reach_the_engine_report.
        # Uninstalled classes retain their shipped missing factors.
        metrics.correlation_row(frozen, "Pressure vessels: Vertical").update(
            B1=1.0, B2=2.0, F_M=1.0
        )
        frozen["sha256"] = settings_sha256(frozen)
        plan = replace(
            _plan(manifest, credited=["S16", "S17", "S19"]), units=("R-101",)
        )
        return frozen, plan

    def test_costable_plan_has_no_blocker_and_runtime_loss_is_local(
        self, costable_case, oracle
    ):
        data, plan = costable_case
        engine = self.engine(data, plan)
        assert (
            engine.missing_by_objective == engine.conditional_missing_by_objective == {}
        )
        raw = _scaled_cs4_raw(oracle, plan)

        def point():
            return engine(results=raw, utilities=_utilities(plan), settings=data)[
                "metrics"
            ]

        initial = point()
        assert all(
            initial[name] is not None
            for name in ("capex_MUSD", "opex_MUSD_y", "co2e_kg_t")
        )
        del raw["component_flows_kgmole_h"]["S3/Hydrogen"]
        assert point()["opex_MUSD_y"] is None
        del raw["product"]["benzene_mass_flow_kg_h"]
        assert point()["co2e_kg_t"] is None
        assert point()["capex_MUSD"] > 0
        assert not engine.missing_by_objective

    def test_released_cs4_only_capital_is_blocked(self, frozen, manifest, oracle):
        plan = _plan(manifest, credited=["S16", "S17", "S19"])
        engine = metrics_engine.MetricsEngine(settings=frozen, plan=plan)
        previous = engine.missing, engine.configuration_sha256, engine.read_plan()
        known = engine.missing_by_objective
        assert set(known) == {"capex_MUSD"}
        assert any("Pumps: Centrifugal" in g for g in known["capex_MUSD"])
        assert known["capex_MUSD"] == tuple(sorted(set(known["capex_MUSD"])))
        with pytest.raises(TypeError):
            known["co2e_kg_t"] = ("a bogus blocker",)
        row = engine(
            results=_scaled_cs4_raw(oracle, plan),
            utilities=_utilities(plan),
            settings=frozen,
        )
        assert row["metrics"]["capex_MUSD"] is None
        assert row["metrics"]["opex_MUSD_y"] == pytest.approx(135.1454984147)
        assert row["metrics"]["co2e_kg_t"] == pytest.approx(405.5303772537)
        assert previous == (
            engine.missing,
            engine.configuration_sha256,
            engine.read_plan(),
        )

    @pytest.mark.parametrize("omission", ["drive", "feed"])
    def test_real_workbook_blank_goes_to_only_the_affected_objectives(
        self, cs4_workbook, manifest, oracle, omission
    ):
        from .conftest import WorkbookEditor

        with WorkbookEditor(cs4_workbook) as workbook:
            if omission == "drive":
                workbook.set("sizing", "electric_drive_efficiency_pump", None)
            else:
                workbook.set_wide("tbl_prices", {"material": "hydrogen"}, "value", None)
        loaded = load_settings(cs4_workbook, now=FIXED_NOW)
        data = loaded.data
        plan = _plan(manifest, credited=["S16", "S17", "S19"])
        engine = self.engine(data, plan)
        if omission == "drive":
            gap = "sizing.electric_drive_efficiency_pump"
            assert gap in loaded.blank_required
            assert engine.missing_by_objective["co2e_kg_t"] == (gap,)
        else:
            gap = "prices.hydrogen (C1.1)"
            assert "co2e_kg_t" not in engine.missing_by_objective
        assert engine.missing_by_objective["opex_MUSD_y"] == (gap,)
        assert gap not in engine.missing_by_objective["capex_MUSD"]
        row = engine(
            results=_scaled_cs4_raw(oracle, plan),
            utilities=_utilities(plan),
            settings=data,
        )
        assert row["metrics"]["opex_MUSD_y"] is None
        assert (row["metrics"]["co2e_kg_t"] is None) == (omission == "drive")

    @pytest.mark.parametrize(
        ("table", "row", "field", "affected"),
        [
            ("emissions", "grid_electricity", "value", "co2e_kg_t"),
            ("emissions", "natural_gas_combustion", "value", "co2e_kg_t"),
            ("utilities", "HP Steam", "latent_heat_kJ_kg", "opex_MUSD_y"),
            ("utilities", "Cooling Water", "density_kg_m3", "opex_MUSD_y"),
            ("heating_values", "Methane", "value", "opex_MUSD_y"),
            ("run", "production_target", "value", None),
            ("sizing", "primary_energy_factor_electricity", "value", None),
        ],
    )
    def test_single_omission_matches_all_three_normal_outputs(
        self, costable_case, oracle, table, row, field, affected
    ):
        data, plan = costable_case
        data[table][row][field] = None
        engine = self.engine(data, plan)
        expected = set() if affected is None else {affected}
        assert set(engine.missing_by_objective) == expected
        point = engine(
            results=_scaled_cs4_raw(oracle, plan),
            utilities=_utilities(plan),
            settings=data,
        )
        assert {
            name
            for name in ("capex_MUSD", "opex_MUSD_y", "co2e_kg_t")
            if point["metrics"][name] is None
        } == expected

    @pytest.mark.parametrize(
        ("utility", "field", "key"),
        [
            ("HP Steam", "b1", "E-101"),
            ("Electricity", "price", "P-101A/B"),
            ("Fired Heat", "efficiency", "H-101"),
        ],
    )
    def test_zero_duty_prices_can_be_conditional(
        self, costable_case, oracle, utility, field, key
    ):
        data, plan = costable_case
        plan = replace(
            plan, energy_streams=tuple(s for s in plan.energy_streams if s.key == key)
        )
        data["utilities"][utility][field] = None
        engine = self.engine(data, plan)
        gap = f"utilities.{utility}.{field}"
        assert engine.conditional_missing_by_objective["opex_MUSD_y"] == (gap,)
        with pytest.raises(TypeError):
            engine.conditional_missing_by_objective["opex_MUSD_y"] = ()
        assert "opex_MUSD_y" not in engine.missing_by_objective
        raw = _scaled_cs4_raw(oracle, plan)

        def cost():
            return engine(results=raw, utilities=_utilities(plan), settings=data)[
                "metrics"
            ]["opex_MUSD_y"]

        assert cost() is None
        raw[plan.energy_streams[0].group][key] = 0.0
        assert cost() is not None

    def test_no_inactive_utility_or_credit_dependency(self, costable_case, oracle):
        data, plan = costable_case
        plan = replace(plan, energy_streams=(), credited_streams=(), feeds=())
        del data["emissions"]["grid_electricity"]
        del data["prices"]["natural_gas"]
        del data["heating_values"]
        engine = self.engine(data, plan)
        assert engine.missing
        assert (
            engine.missing_by_objective == engine.conditional_missing_by_objective == {}
        )
        raw = _raw(oracle, 1.0)
        out = engine(results=raw, utilities={}, settings=data)["metrics"]
        assert out["capex_MUSD"] > 0
        assert out["opex_MUSD_y"] == out["co2e_kg_t"] == 0.0

    def test_heating_value_ratio_follows_the_actual_combustion_basis(
        self, costable_case, oracle
    ):
        data, plan = costable_case
        plan = replace(
            plan,
            energy_streams=tuple(s for s in plan.energy_streams if s.key == "H-101"),
        )
        combustion = data["emissions"]["natural_gas_combustion"]
        combustion["ncv_over_gcv"] = None
        source = data["utilities"]["Fired Heat"]["heating_value"]
        for basis in (source, "NCV" if source == "HHV" else "HHV"):
            combustion["basis"] = basis
            engine = self.engine(data, plan)
            out = engine(
                results=_scaled_cs4_raw(oracle, plan),
                utilities=_utilities(plan),
                settings=data,
            )["metrics"]
            assert (
                ("co2e_kg_t" in engine.missing_by_objective)
                == (out["co2e_kg_t"] is None)
                == (basis != source)
            )

    def test_fuel_credit_plan_unset_and_explicitly_empty_differ(
        self, costable_case, oracle
    ):
        data, plan = costable_case
        del data["heating_values"]
        raw = _scaled_cs4_raw(oracle, plan)
        for credited, expected in (
            (None, ("plan: the credited streams (H2)",)),
            ((), ()),
        ):
            changed = replace(plan, credited_streams=credited)
            engine = self.engine(data, changed)
            assert engine.missing_by_objective.get("opex_MUSD_y", ()) == expected
            out = engine(results=raw, utilities=_utilities(plan), settings=data)[
                "metrics"
            ]
            assert (out["opex_MUSD_y"] is None) == bool(expected)

    def test_a_missing_fuel_price_has_different_paths_for_credits_and_zero_heat(
        self, costable_case, oracle
    ):
        data, plan = costable_case
        data["prices"]["natural_gas"]["value"] = None
        gap = "prices.natural_gas.value"
        raw = _scaled_cs4_raw(oracle, plan)
        for selection, guaranteed in ((plan.credited_streams, True), ((), False)):
            current = replace(plan, credited_streams=selection)
            engine = self.engine(data, current)
            assert (
                gap in engine.missing_by_objective.get("opex_MUSD_y", ())
            ) == guaranteed
            assert (
                gap in engine.conditional_missing_by_objective.get("opex_MUSD_y", ())
            ) != guaranteed
            assert "co2e_kg_t" not in engine.missing_by_objective
            zero = copy.deepcopy(raw)
            zero["duties_kW"] = {k: 0.0 for k in zero["duties_kW"]}
            actual = engine(results=zero, utilities=_utilities(current), settings=data)[
                "metrics"
            ]
            assert (actual["opex_MUSD_y"] is None) == guaranteed

    def test_known_credit_basis_mismatch_without_consuming_hydrogen_price_label(
        self, costable_case, oracle
    ):
        data, plan = costable_case
        fuel_basis = data["prices"]["natural_gas"]["heating_value"]
        for value in data["heating_values"].values():
            value["basis"] = "NCV" if fuel_basis == "HHV" else "HHV"
        engine = self.engine(data, plan)
        gap = f"heating_values on the fuel price's basis ({fuel_basis})"
        assert engine.missing_by_objective == {"opex_MUSD_y": (gap,)}
        raw = _scaled_cs4_raw(oracle, plan)
        raw["component_flows_kgmole_h"] = {
            k: 0.0 for k in raw["component_flows_kgmole_h"]
        }
        out = engine(results=raw, utilities=_utilities(plan), settings=data)
        assert out["metrics"]["opex_MUSD_y"] is None
        assert any(gap in message for message in out["flags"]["opex_MUSD_y"])

    def test_a_blank_efficiency_does_not_hide_a_known_furnace_basis(
        self, costable_case
    ):
        data, plan = costable_case
        plan = replace(
            plan,
            energy_streams=tuple(s for s in plan.energy_streams if s.key == "H-101"),
            credited_streams=(),
        )
        utility = data["utilities"]["Fired Heat"]
        combustion = data["emissions"]["natural_gas_combustion"]
        basis = data["prices"]["natural_gas"]["heating_value"]
        utility.update(efficiency=None, heating_value=basis)
        combustion.update(ncv_over_gcv=None, basis=basis)
        engine = self.engine(data, plan)
        assert engine.missing_by_objective == {
            "co2e_kg_t": ("utilities.Fired Heat.efficiency",)
        }
        assert engine.conditional_missing_by_objective == {
            "opex_MUSD_y": ("utilities.Fired Heat.efficiency",)
        }

    def test_a_reactor_and_an_unsized_vessel_with_the_same_class(
        self, costable_case, oracle
    ):
        from sketch2sim.optim import sizing

        data, plan = costable_case
        base = sizing.CS4_COST_TABLE["R-101"][0]
        raw = _scaled_cs4_raw(oracle, plan)
        for kind, expected in (("bed_volume", False), ("vessel_volume", True)):
            charge = {"R-101": (replace(base, size=kind),)}
            engine = metrics_engine.MetricsEngine(
                settings=data, plan=plan, cost_table=charge
            )
            assert ("capex_MUSD" in engine.missing_by_objective) == expected
            out = engine(results=raw, utilities=_utilities(plan), settings=data)
            assert (out["metrics"]["capex_MUSD"] is None) == expected
            if expected:
                assert engine.missing_by_objective["capex_MUSD"] == (
                    f"R-101: {sizing.FLAG_VESSEL_WAITS}",
                )
                assert sizing.FLAG_VESSEL_WAITS in out["flags"]["R-101"]

    @pytest.mark.parametrize(
        "kind", ["no_terms", "power", "feed", "credit", "credit_unspecified"]
    )
    def test_missing_hours_with_empty_and_active_cost_terms(
        self, costable_case, oracle, kind
    ):
        from sketch2sim.optim import sizing

        data, source = costable_case
        data["run"]["operating_hours"]["value"] = None
        data["sha256"] = settings_sha256(data)
        raw = _scaled_cs4_raw(oracle, source)
        plan = replace(
            source,
            energy_streams=tuple(
                s for s in source.energy_streams if s.key == "P-101A/B"
            )
            if kind == "power"
            else (),
            feeds=source.feeds if kind == "feed" else (),
            credited_streams=source.credited_streams
            if kind == "credit"
            else (None if kind == "credit_unspecified" else ()),
        )
        engine = metrics_engine.MetricsEngine(
            settings=data, plan=plan, cost_table={"R-101": ()}
        )
        assert engine.missing_by_objective["capex_MUSD"] == (sizing.NO_COST_ITEM,)
        gaps = engine.missing_by_objective.get("opex_MUSD_y", ())
        if kind == "credit_unspecified":
            assert gaps == ("plan: the credited streams (H2)",)
        elif kind == "no_terms":
            assert gaps == ()
        else:
            assert gaps == ("run.operating_hours",)
        result = engine(results=raw, utilities=_utilities(plan), settings=data)[
            "metrics"
        ]
        assert result["capex_MUSD"] is None
        assert (result["opex_MUSD_y"] is None) == (kind != "no_terms")
        assert result["co2e_kg_t"] is not None

    def test_missing_frozen_temperature_is_distinct_from_live_terminal_difference(
        self, frozen, manifest, oracle
    ):
        from sketch2sim.optim import metrics, sizing

        # The existing floating-head fixture in test_sizing supplies the costing rows.
        name = "Heat exchangers: Floating head"
        metrics.correlation_row(frozen, name).update(B1=1.63, B2=1.66, F_M=1.0)
        plan = replace(_plan(manifest, credited=()), units=("E-102",))
        spec = replace(sizing.CS4_COST_TABLE["E-102"][0], equipment_class=name)
        table = {"E-102": (spec,)}
        frozen["sha256"] = settings_sha256(frozen)
        engine = metrics_engine.MetricsEngine(
            settings=frozen, plan=plan, cost_table=table
        )
        assert "capex_MUSD" not in engine.missing_by_objective
        raw = _scaled_cs4_raw(oracle, plan)
        inlet, outlet = sizing.CS4_EXCHANGER_STREAMS["E-102"]
        # A synthetic physical row exercises each sign of the terminal differences.
        raw["stream_T_C"] = {inlet: 120.0, outlet: 85.0}
        good = engine(results=raw, utilities=_utilities(plan), settings=frozen)
        assert good["metrics"]["capex_MUSD"] > 0
        raw["stream_T_C"][outlet] = -100.0
        blocked = engine(results=raw, utilities=_utilities(plan), settings=frozen)
        assert blocked["metrics"]["capex_MUSD"] is None
        assert any(
            "terminal difference at or below 0" in f for f in blocked["flags"]["E-102"]
        )
        assert not engine.missing_by_objective
        frozen["utilities"]["Cooling Water"]["supply_T_C"] = None
        frozen["sha256"] = settings_sha256(frozen)
        absent = metrics_engine.MetricsEngine(
            settings=frozen, plan=plan, cost_table=table
        )
        assert absent.missing_by_objective["capex_MUSD"] == (
            "utilities.Cooling Water.supply_T_C",
        )
        assert (
            absent(results=raw, utilities=_utilities(plan), settings=frozen)["metrics"][
                "capex_MUSD"
            ]
            is None
        )

    def test_static_cs4_equipment_reasons_match_the_sizing_report(
        self, frozen, manifest, oracle
    ):
        from sketch2sim.optim import sizing

        plan = _plan(manifest, credited=())
        engine = self.engine(frozen, plan)
        row = engine(
            results=_scaled_cs4_raw(oracle, plan),
            utilities=_utilities(plan),
            settings=frozen,
        )
        gaps = engine.missing_by_objective["capex_MUSD"]
        for key, partial in (
            ("E-103", "no shipped U service fits"),
            ("E-105", "no shipped U service fits"),
            ("T-101/cond", "no reachable read of the inlet"),
            ("T-101", sizing.FLAG_DIAMETER_NOT_PINNED),
            ("T-101 trays", sizing.FLAG_DIAMETER_NOT_PINNED),
        ):
            unit = "T-101" if key.startswith("T-101") else key
            assert any(key in gap and partial in gap for gap in gaps)
            assert any(partial in flag for flag in row["flags"][unit])

    def test_an_unsupported_equipment_class_is_still_a_setup_error(self, costable_case):
        from sketch2sim.optim import sizing

        data, plan = costable_case
        invalid = replace(
            sizing.CS4_COST_TABLE["R-101"][0], equipment_class="unknown equipment"
        )
        with pytest.raises(MetricsError, match="no correlation row"):
            metrics_engine.MetricsEngine(
                settings=data, plan=plan, cost_table={"R-101": (invalid,)}
            )

    def test_open_plan_with_no_credit_components_has_a_proven_opex_gap(
        self, costable_case, oracle
    ):
        data, initial = costable_case
        plan = replace(
            initial,
            credited_streams=tuple(
                replace(s, components=()) for s in initial.credited_streams
            ),
        )
        engine = self.engine(data, plan)
        assert set(engine.missing_by_objective) == {"opex_MUSD_y"}
        assert (
            "no heating-value components"
            in engine.missing_by_objective["opex_MUSD_y"][0]
        )
        out = engine(
            results=_scaled_cs4_raw(oracle, plan),
            utilities=_utilities(plan),
            settings=data,
        )
        assert out["metrics"]["opex_MUSD_y"] is None

    def test_feed_and_fuel_identifiers_with_a_shared_prefix_stay_independent(
        self, costable_case, oracle
    ):
        data, before = costable_case
        data["prices"]["gas"] = data["prices"].pop("hydrogen")
        data["prices"]["gas.local"] = data["prices"].pop("natural_gas")
        data["prices"]["gas.local"]["value"] = None
        data["emissions"]["gas.local_combustion"] = data["emissions"].pop(
            "natural_gas_combustion"
        )
        plan = replace(
            before,
            credited_streams=(),
            feeds=tuple(
                replace(s, material="gas") if s.material == "hydrogen" else s
                for s in before.feeds
            ),
        )
        engine = self.engine(data, plan)
        assert "opex_MUSD_y" not in engine.missing_by_objective
        assert engine.conditional_missing_by_objective.get("opex_MUSD_y") == (
            "prices.gas.local.value",
        )
        raw = _scaled_cs4_raw(oracle, plan)
        raw["duties_kW"] = {key: 0.0 for key in raw["duties_kW"]}
        assert (
            engine(results=raw, utilities=_utilities(plan), settings=data)["metrics"][
                "opex_MUSD_y"
            ]
            is not None
        )
