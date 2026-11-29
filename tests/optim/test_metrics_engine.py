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
from pathlib import Path

import pytest

from sketch2sim.optim import energy_co2e, gate, metrics_engine
from sketch2sim.optim.constraints import Read
from sketch2sim.optim.metrics import Load, MetricsError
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

    def test_the_shipped_gaps_are_listed_once_and_nothing_raises(
        self, frozen, manifest
    ):
        engine = metrics_engine.MetricsEngine(settings=frozen, plan=_plan(manifest))
        missing = set(engine.missing)
        assert "plan: the credited streams (H2)" in missing
        assert {"prices.toluene (C1.1)", "prices.hydrogen (C1.1)"} <= missing
        assert sum("(H1)" in m for m in missing) == 5
        assert sum("(H4)" in m for m in missing) == 10
        assert len(missing) == 18
        assert engine.version == metrics_engine.VERSION == "e2-1"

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


class TestCall:
    def test_the_shape_and_the_shipped_metrics(self, frozen, manifest, oracle):
        plan = _plan(manifest)
        engine = metrics_engine.MetricsEngine(settings=frozen, plan=plan)
        s = 12500.0 / (
            oracle["streams"]["Benzene"]["flows_kgmole_h"]["Benzene"] * MW["Benzene"]
        )
        out = engine(
            results=_raw(oracle, s), utilities=_utilities(plan), settings=frozen
        )
        assert tuple(out) == metrics_engine.ENGINE_KEYS
        assert tuple(out["metrics"]) == metrics_engine.METRIC_KEYS
        m = out["metrics"]
        assert (
            m["capex_MUSD"] is None
            and m["opex_MUSD_y"] is None
            and m["recovery"] is None
        )
        # energy and CO2e equal the module's own result on the same loads
        loads = [
            Load(k, u, out_kw)
            for k, u, out_kw in (
                (st.key, engine._resolved[st.key], (_raw(oracle, s)[st.group][st.key]))
                for st in plan.energy_streams
            )
        ]
        direct = energy_co2e.compute(
            engine._energy_rows,
            loads,
            product_kg_h=_raw(oracle, s)["product"]["benzene_mass_flow_kg_h"],
        )
        assert (
            m["co2e_kg_t"] == direct.co2e_kg_t
            and m["energy_GJ_t"] == direct.energy_GJ_t
        )
        assert m["co2e_kg_t"] == pytest.approx(
            405.194526, abs=1e-6
        )  # invariant under s
        assert m["purity"] == pytest.approx(0.9949998955856204)
        b = out["e2_breakdown"]
        assert b["capex_by_unit_MUSD"] is None
        assert set(b["utility_cost_by_unit_MUSD_y"]) == set(NAMES)
        assert b["sizes"]["T-101"]["height_m"] == pytest.approx(29.47)
        assert b["sizes"]["R-101"]["volume_m3"] == pytest.approx((29.82 + 11.19) * s)
        assert (
            b["energy_MW"]["basis"] == "NCV"
            and b["energy_MW"]["energy_GJ_t_is"] == "primary"
        )
        assert (
            b["prices_used"]
            == out["prices_used"]
            == ["prices.natural_gas", "utilities.Electricity"]
        )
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
        self, frozen, manifest, oracle
    ):
        plan = _plan(manifest)
        engine = metrics_engine.MetricsEngine(settings=frozen, plan=plan)
        raw = _raw(oracle, 1.0)
        del raw["duties_kW"]["E-101"]
        out = engine(results=raw, utilities=_utilities(plan), settings=frozen)
        assert (
            out["metrics"]["co2e_kg_t"] is None
            and out["metrics"]["energy_GJ_t"] is None
        )
        assert "read missing: raw.duties_kW.E-101" in out["flags"]["E-101"]

    def test_a_negative_duty_is_flagged_never_raised(self, frozen, manifest, oracle):
        plan = _plan(manifest)
        engine = metrics_engine.MetricsEngine(settings=frozen, plan=plan)
        raw = _raw(oracle, 1.0)
        a = engine(results=raw, utilities=_utilities(plan), settings=frozen)
        raw["duties_kW"]["H-101"] = -raw["duties_kW"]["H-101"]
        b = engine(results=raw, utilities=_utilities(plan), settings=frozen)
        assert b["metrics"]["co2e_kg_t"] == a["metrics"]["co2e_kg_t"]
        assert "duty_sign: negative read, |Q| counted" in b["flags"]["H-101"]

    def test_two_calls_on_one_point_give_one_row(self, frozen, manifest, oracle):
        plan = _plan(manifest)
        engine = metrics_engine.MetricsEngine(settings=frozen, plan=plan)
        raw = _raw(oracle, 1.0)
        assert engine(
            results=raw, utilities=_utilities(plan), settings=frozen
        ) == engine(
            results=copy.deepcopy(raw), utilities=_utilities(plan), settings=frozen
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

    def test_the_reads_the_fake_serves_pass_through_the_gate_reader(
        self, frozen, manifest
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
        engine = metrics_engine.MetricsEngine(settings=frozen, plan=plan)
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
        out = engine(results=raw, utilities=_utilities(plan), settings=frozen)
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

    allowed_optim = {"economics", "metrics", "opex", "energy_co2e", "sizing"}
    for module in ("metrics_engine", "opex", "energy_co2e", "sizing"):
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
