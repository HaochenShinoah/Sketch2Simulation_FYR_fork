"""The scoped E2 bindings and the E1 ledger, using only guarded stand-in cases."""

from __future__ import annotations

import hashlib
import json
import math
from copy import deepcopy
from dataclasses import replace
from types import SimpleNamespace

import pytest

from sketch2sim.optim import evaluator as e1
from sketch2sim.optim import metrics_engine as e2
from sketch2sim.optim import specification
from sketch2sim.optim.metrics import MetricsError
from sketch2sim.optim.settings import load_settings, settings_sha256

from . import fake_hysys as fake
from . import test_capex_costing, test_capex_settings
from . import test_evaluator as plant
from .conftest import FIXED_NOW
from .fake_hysys import no_real_hysys  # noqa: F401 -- disable all native factories
from .test_m2_driver import guarded_m2_imports
from .test_specification import make_plan

purchase_settings = test_capex_costing.settings
study_workbook = test_capex_settings.full_study_book


@pytest.fixture
def plant_plan(tmp_path):
    return make_plan(tmp_path, run3_acceptance=True)


@pytest.fixture
def profiles(cs4_workbook, purchase_settings):
    historic = load_settings(cs4_workbook, now=FIXED_NOW).data
    historic.pop("capex_inputs", None)
    historic["sha256"] = settings_sha256(historic)
    scoped = deepcopy(historic)
    scoped["capex_inputs"] = purchase_settings["capex_inputs"]
    scoped["sha256"] = settings_sha256(scoped)
    return historic, scoped


def energy_plan(plan, *, bind=True, manifest=None, full_study=False):
    from . import standin_completed_case as st

    manifest = specification._thaw(plan.manifest) if manifest is None else manifest
    return e2.plan_from_manifest(
        manifest,
        product="Benzene",
        components=plan.gate_inputs.component_order,
        molecular_weights=plan.gate_inputs.molecular_weights,
        feeds={"S1": "toluene", "S3": "hydrogen"},
        credited_streams=("S16", "S17", "S19"),
        cs4_d1_plan=plan if bind else None,
        full_study=full_study,
        modelling_register_sha256=hashlib.sha256(
            st.BASIS_FILE.with_name("modelling_register.json").read_bytes()
        ).hexdigest()
        if full_study
        else None,
    )


def test_bound_costing_changes_only_the_scoped_identity(plant_plan, profiles):
    old, new = profiles
    bound, unbound = energy_plan(plant_plan), energy_plan(plant_plan, bind=False)
    historic = e2.MetricsEngine(settings=old, plan=unbound)
    old_with_plan = e2.MetricsEngine(settings=old, plan=bound)
    unrelated = e2.MetricsEngine(settings=new, plan=unbound)
    current = e2.MetricsEngine(settings=new, plan=bound)
    assert historic.version == old_with_plan.version == unrelated.version == "e2-3"
    assert (
        historic.configuration_sha256
        == old_with_plan.configuration_sha256
        == unrelated.configuration_sha256
    )
    assert historic.read_plan() == old_with_plan.read_plan() == unrelated.read_plan()
    assert current.version != historic.version
    assert current.configuration_sha256 != historic.configuration_sha256
    identities = [
        e1.search_identity(plant_plan.manifest_sha256, plant.cs4_json(), s)
        for s in (old, new)
    ]
    assert (
        identities[0].evaluation_code_version == "3"
        and identities[1].evaluation_code_version == current.version
    )
    assert identities[0].search_id != identities[1].search_id
    altered = deepcopy(new)
    altered["capex_inputs"]["items"][0]["F_BM"] = 13.0
    altered["sha256"] = settings_sha256(altered)
    assert (
        e1.search_id(plant_plan.manifest_sha256, plant.cs4_json(), altered)
        != identities[1].search_id
    )
    assert not any(r["group"] in e2.COSTING_READ_MEMBERS for r in historic.read_plan())
    optional = {
        r["group"] for r in current.read_plan()
    } & e2.COSTING_READ_MEMBERS.keys()
    assert optional == e2.COSTING_READ_MEMBERS.keys()
    assert all(
        r["class"] == "intensive" for r in current.read_plan() if r["group"] in optional
    )


@pytest.mark.parametrize(
    "change", ["foreign study", "manifest", "unrelated port", "swapped duty"]
)
def test_matching_equipment_names_do_not_authenticate_a_purchase(plant_plan, change):
    manifest = specification._thaw(plant_plan.manifest)
    if change == "foreign study":
        plant_plan = replace(plant_plan, d0=replace(plant_plan.d0, run_name="other"))
    elif change == "manifest":
        manifest["units"]["E-105"]["energy_stream"]["hysys_name"] = "some other duty"
    elif change == "unrelated port":
        raw = specification._thaw(plant_plan.d0.record)
        name, _ = plant_plan.d0.operation_of("E-105")
        raw["structure_operations"][name]["ports"]["FeedStream"] = ["Liquid Feed"]
        plant_plan = replace(plant_plan, d0=replace(plant_plan.d0, record=raw))
    else:
        slots = manifest["units"]["T-101"]["energy_streams"]
        slots["condenser"], slots["reboiler"] = slots["reboiler"], slots["condenser"]
        plant_plan = replace(plant_plan, manifest=manifest)
    with pytest.raises(MetricsError, match="cs4 CapEx binding"):
        energy_plan(plant_plan, manifest=manifest)


class Reading:
    def __init__(self, value, unit, known=True):
        self.value, self.unit, self.IsKnown = value, unit, known

    def GetValue(self, unit):
        assert unit == self.unit
        if isinstance(self.value, Exception):
            raise self.value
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


def standin_lookup(
    world, plan, *, optional_pressure, optional_top, native_regression=False
):
    original = plant.stand_in(world)

    def lookup(word, name):
        if word == "column_flowsheet":
            column = original(word, name)

            def tray(key):
                assert key == "Main Tower"
                return WithRead(
                    column.Operations.Item(key), TopStageTemperature=optional_top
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
        assert name in plan.lookup_names["stream"]
        if name in fake.STREAMS:
            stream = original(word, name)
        else:
            stream = SimpleNamespace(
                MolarFlow=Reading(0.0, "kgmole/h"),
                Temperature=Reading(25.0, "C"),
                ComponentMolarFlowValue=(0.0,) * 4,
                ComponentMolarFractionValue=(0.0,) * 4,
            )
        reads = {
            "Pressure": optional_pressure
            if name == "Liquid Feed"
            else Reading(100.0, "kPa")
        }
        if not native_regression and name in (
            "Liquid Feed",
            "Column Feed",
            "Benzene Product",
            "Benzene",
        ):
            t = {
                "Liquid Feed": 65.0,
                "Column Feed": 92.0,
                "Benzene Product": 80.0,
                "Benzene": 44.0,
            }
            reads["Temperature"] = Reading(t[name], "C")
        return WithRead(stream, **reads)

    return lookup


def bound_evaluator(tmp_path, plant_plan, settings, pressure, top):
    plan = energy_plan(plant_plan)
    engine = e2.MetricsEngine(settings=settings, plan=plan)
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(plant, "SHA", plant_plan.manifest_sha256)
        return plant.build(
            tmp_path,
            metrics_engine=engine,
            settings_data=settings,
            raw_reads=engine.read_plan(),
            utilities={row.key: row.utility for row in plan.energy_streams},
            lookup=lambda world: standin_lookup(
                world, plant_plan, optional_pressure=pressure, optional_top=top
            ),
        )


@pytest.mark.parametrize(
    "pressure",
    [Reading(250.0, "kPa"), Reading(-32767, "kPa"), Reading(101, "kPa", False)],
)
def test_paid_and_cached_point_preserve_partial_cost_evidence(
    tmp_path, plant_plan, profiles, pressure
):
    _, scoped = profiles
    top = Reading(118.0, "C")
    world, evaluator = bound_evaluator(tmp_path, plant_plan, scoped, pressure, top)
    with evaluator:
        result = evaluator.evaluate(evaluator.base_request())
        row = result.row
        assert row["gate"]["status"] == "ok" and row["metrics"]["capex_MUSD"] is None
        assert (
            row["metrics"]["opex_MUSD_y"] is not None
            and row["metrics"]["co2e_kg_t"] is not None
        )
        assert row["scale_factor"] != 1 and row["n_solves"] == 1
        factors = row["e2_breakdown"]["costing_factors"]
        assert (
            len(factors) == 16
            and factors["C-101A/B drive"]["disposition"] == "not_applicable"
        )
        inlet = factors["E-103"]["side_readings"]["process tubes inlet"]
        expected = (
            pressure.value if pressure.IsKnown and pressure.value != -32767 else None
        )
        assert (
            inlet["raw_value"]
            == row["raw"]["costing_stream_P_kPa"]["Liquid Feed"]
            == expected
        )
        assert inlet["operating_barg"] is None and inlet["raw_unit"] == "kPa absolute"
        assert (
            "Liquid Feed" in inlet["source"]
            and factors["E-103"]["usable_factor"] is None
        )
        top_key = f"{plant_plan.column}/Main Tower"
        assert row["raw"]["costing_top_stage_T_C"][top_key] == 118.0
        assert row["raw"]["costing_stream_T_C"]["Benzene Product"] == 80.0
        sizes = row["e2_breakdown"]["sizes"]
        assert (
            sizes["V-102"]["volume_m3"] is None and sizes["T-101"]["diameter_m"] is None
        )
        for item, t_in, t_out, u, service in (
            ("E-103", 65, 92, 285, "LP Steam"),
            ("E-105", 80, 44, 850, "Cooling Water"),
            (
                "T-101/cond",
                118,
                80,
                scoped["sizing"]["u_by_service_W_m2K"][
                    "condensing organic-cooling water"
                ]["value"],
                "Cooling Water",
            ),
        ):
            utility = scoped["utilities"][service]
            supply = utility["supply_T_C"]
            if service == "LP Steam":
                deltas = supply - t_out, supply - t_in
            else:
                deltas = t_in - utility["return_T_C"], t_out - supply
            lmtd = (deltas[0] - deltas[1]) / math.log(deltas[0] / deltas[1])
            expected_area = abs(row["raw"]["duties_kW"][item]) * 1000 / (u * lmtd)
            got = (
                sizes["T-101"]["cond_area_m2"]
                if item == "T-101/cond"
                else sizes[item]["area_m2"]
            )
            assert got == pytest.approx(expected_area)
        before = (len(world.solves()), evaluator.ledger.path.read_bytes())
        replay = evaluator.evaluate(evaluator.base_request())
        assert replay.served and replay.row == row
        assert (len(world.solves()), evaluator.ledger.path.read_bytes()) == before


def test_new_point_never_borrows_an_earlier_pressure(tmp_path, plant_plan, profiles):
    pressure = Reading(240.0, "kPa")
    _, evaluator = bound_evaluator(
        tmp_path, plant_plan, profiles[1], pressure, Reading(118, "C")
    )
    with evaluator:
        first = evaluator.evaluate(evaluator.base_request()).row
        pressure.IsKnown = False
        second = evaluator.evaluate(plant.moved(evaluator, H101_Tout=630.0)).row
        rows = evaluator.ledger.rows
        assert len(rows) == 2 and first["eval_id"] != second["eval_id"]
        assert rows[0]["raw"]["costing_stream_P_kPa"]["Liquid Feed"] == 240.0
        assert rows[1]["raw"]["costing_stream_P_kPa"]["Liquid Feed"] is None
        side = rows[1]["e2_breakdown"]["costing_factors"]["E-103"]["side_readings"][
            "process tubes inlet"
        ]
        assert side["raw_value"] is None and rows[1]["gate"]["status"] == "ok"


def test_failed_stage_one_never_attempts_optional_physical_reads(
    tmp_path, plant_plan, profiles
):
    forbidden = Reading(AssertionError("costing read on failed stage 1"), "kPa")
    world, evaluator = bound_evaluator(
        tmp_path, plant_plan, profiles[1], forbidden, Reading(118, "C")
    )
    world.regions = (plant.region("no_product"),)
    with evaluator:
        row = evaluator.evaluate(evaluator.base_request()).row
        assert row["gate"]["failure_label"] == "no_product"
        assert (
            row["raw"] is None
            and row["metrics"] is None
            and row["e2_breakdown"] is None
        )


def test_lost_optional_top_is_local(tmp_path, plant_plan, profiles):
    world, evaluator = bound_evaluator(
        tmp_path, plant_plan, profiles[1], Reading(260, "kPa"), Reading(-32767, "C")
    )
    with evaluator:
        row = evaluator.evaluate(evaluator.base_request()).row
        assert row["gate"]["status"] == "ok"
        assert row["raw"]["costing_top_stage_T_C"] == {
            f"{plant_plan.column}/Main Tower": None
        }
        assert (
            row["e2_breakdown"]["costing_factors"]
            and row["metrics"]["opex_MUSD_y"] is not None
        )
        assert len(world.solves()) == row["n_solves"]


@pytest.mark.parametrize(
    ("error", "label"),
    [
        (fake.hysys_error(fake.E_FAIL), None),
        (fake.call_failed(), "com_error"),
        (fake.type_mismatch(), "com_error"),
    ],
)
def test_optional_read_com_failure_dispositions(
    tmp_path, plant_plan, profiles, error, label
):
    _, evaluator = bound_evaluator(
        tmp_path, plant_plan, profiles[1], Reading(error, "kPa"), Reading(118, "C")
    )
    with evaluator:
        row = evaluator.evaluate(evaluator.base_request()).row
        assert row["gate"]["failure_label"] == label
        if label is None:
            assert row["raw"]["costing_stream_P_kPa"]["Liquid Feed"] is None
            assert row["metrics"]["opex_MUSD_y"] is not None
        else:
            assert (
                row["raw"] is None
                and row["metrics"] is None
                and row["e2_breakdown"] is None
            )
            assert row["gate"]["hidden"]["com_error"]["step"] == "read"
            assert row["gate"]["hidden"]["com_error"]["hresult"] == error.hresult
            crashes = [
                event for event in row.get("g1_events", []) if event["event"] == "crash"
            ]
            assert bool(crashes) == (error.hresult == fake.RPC_S_CALL_FAILED)


def test_costing_read_expires_under_the_existing_single_gate_timer(
    tmp_path, plant_plan, profiles
):
    top = Reading(118.0, "C")
    world, evaluator = bound_evaluator(
        tmp_path, plant_plan, profiles[1], Reading(100, "kPa"), top
    )
    original = top.GetValue

    def timed_out(unit):
        assert world.clock.next_deadline() is not None
        # A native answer that returns after the timer fires cannot become point evidence.
        world.clock.sleep(evaluator._deadline_s("read") + 1.0)
        return original(unit)

    top.GetValue = timed_out
    with evaluator:
        row = evaluator.evaluate(evaluator.base_request()).row
        assert row["gate"]["failure_label"] == "timeout" and row["raw"] is None
        # B7 retries the failed read once; both attempts exhaust the original read block.
        assert row["n_solves"] == 2 and row["metrics"] is None


def test_e1_refuses_unrelated_manifest_and_forced_scoped_raw_reads(
    tmp_path, plant_plan, profiles
):
    old, new = profiles
    energy = energy_plan(plant_plan)
    engine = e2.MetricsEngine(settings=new, plan=energy)
    # The fake harness normally supplies its own distinct historical manifest digest.
    with pytest.raises(e1.EvaluatorError, match="authenticated study costing plan"):
        plant.build(
            tmp_path,
            settings_data=new,
            metrics_engine=engine,
            raw_reads=engine.read_plan(),
        )
    legacy = e2.MetricsEngine(settings=old, plan=energy)
    with pytest.raises(e1.EvaluatorError, match="authenticated study costing plan"):
        plant.build(
            tmp_path,
            settings_data=old,
            metrics_engine=legacy,
            raw_reads=engine.read_plan(),
        )
    with pytest.raises(MetricsError, match="differ from D1"):
        loads = list(energy.energy_streams)
        loads[0] = replace(loads[0], hysys_name="Different load")
        e2.MetricsEngine(
            settings=new, plan=replace(energy, energy_streams=tuple(loads))
        )


def exercise_public_first(
    loaded, scratch, monkeypatch, capsys, *, scoped, check_registers=False
):
    """Call the normal first-E1 entry and read its stored regression and ledger."""
    from sketch2sim.optim import m2_driver as m
    from sketch2sim.optim.run_folder import RunFolder, write_json_atomic
    from sketch2sim.optim.settings import freeze_settings
    from sketch2sim.optim.variables import parse_variables
    from tests.optim.test_m2_driver import synthetic_run3
    from tools.hysys_probes import hysys_cs4_m2_first_e1 as first

    scratch.mkdir(parents=True)
    monkeypatch.setattr(fake.FakeHysys, "_band", lambda _self: 0.0)
    m1, hosts, custody, plan = synthetic_run3(scratch)
    world = fake.FakeHysys(quit_frees=False)
    full = scoped == "full"
    if check_registers:
        # The synthetic case admits these exact bytes. Keep the fixture used to
        # simulate later source replacement entirely inside the test directory.
        register = scratch / "study_register.json"
        register.write_bytes(custody.profile.register.read_bytes())
        custody = replace(custody, profile=replace(custody.profile, register=register))
    catalogue = plant.cs4_json()
    if full:
        split = next(v for v in catalogue["variables"] if v["id"] == "purge")
        cold = plan.spec.units["TEE_FROM_C-101A/B"].splits[1].fraction
        quench = SimpleNamespace(SplitsValue=(1 - cold, cold))
        catalogue["variables"].append(
            {
                **deepcopy(split),
                "id": "quench",
                "equipment": "TEE_FROM_C-101A/B",
                "lower": cold - 0.01,
                "upper": cold + 0.01,
                "initial": cold,
                "hysys_handle": {
                    "object": "operation",
                    "name": "Tee from C-101AB",
                    "member": "SplitsValue",
                    "index": 1,
                },
            }
        )
    lookup = standin_lookup(
        world,
        plan,
        optional_pressure=Reading(100.0, "kPa"),
        optional_top=Reading(118.0, "C"),
        native_regression=True,
    )

    def operation(name):
        if full and name == "Tee from C-101AB":
            return quench
        if name == fake.COLUMN:
            return SimpleNamespace(ColumnFlowsheet=lookup("column_flowsheet", name))
        if name in fake.RECYCLES:
            return lookup("recycle", name)
        obj = lookup("operation", name)
        if name in plant.DIAMETERS:
            return WithRead(obj, HeatFlow=Reading(0.0, "kW"))
        return obj

    fs = SimpleNamespace(
        Operations=SimpleNamespace(Item=operation),
        MaterialStreams=SimpleNamespace(Item=lambda n: lookup("stream", n)),
        EnergyStreams=SimpleNamespace(Item=lambda n: lookup("energy_stream", n)),
    )
    monkeypatch.setattr(
        fake.Case, "Flowsheet", property(lambda _self: fs), raising=False
    )
    physical = m.PhysicalInputs(
        m.BaseBinding(
            "standin-D15",
            custody.run_id,
            custody.sha256["base.hsc"],
            plan.manifest_sha256,
        ),
        custody.profile.d1_files,
        parse_variables(catalogue),
        plant.SEARCH_SET,
        plant.REPORTING_SET,
        plant.AREAS,
        {name: 1.0 for name in plant.AREAS},
        plant.FLOWS,
        {"S1": "toluene", "S3": "hydrogen"},
        ("S16", "S17", "S19"),
    )

    def reserve(name, root=None):
        folder = RunFolder(root or scratch / "runs", loaded.run_name)
        folder.begin_invocation(
            inputs={},
            workbook_bytes=loaded.workbook_bytes,
            workbook_sha256=loaded.workbook_sha256,
            loader_version="stand-in",
            run_id=name,
        )
        freeze_settings(loaded, folder)
        return folder

    def launch(folder):
        invocation = m.StandinInvocation(m1, hosts, custody, physical, folder, world)
        code = first.main([], standin=invocation)
        return code, capsys.readouterr()

    def invoke(name):
        folder = reserve(name)
        code, output = launch(folder)
        assert code == 0, output.err
        return folder, json.loads(output.out)

    folder, receipt = invoke("initial")
    assert receipt["status"] == "ok" and receipt["served"] is False
    [ledger] = (folder.path / "search").glob("*/evaluations.jsonl")
    before = ledger.read_bytes()
    row = json.loads(before)
    report = folder.read_manifest()["invocations"][-1]["m2"]["regression"]
    assert report["complete"] and not report["failed"] and not report["d1_differences"]
    frozen = m._frozen(folder, terminal=True)
    base = m._admit(m1, hosts, custody, "stand-in")
    ep = energy_plan(plan, bind=bool(scoped), full_study=full)
    engine = e2.MetricsEngine(settings=frozen, plan=ep)
    _, science = m._science_reads(engine, plan)
    producer = folder.read_manifest()["invocations"][0]["m2"]
    assert row["evaluator_inputs_sha256"] == producer["evaluator_inputs_sha256"]

    def compare(record, projection, reads):
        return m.m2_regression.comparison(
            record, base, plan, projection, reads, frozen, plant.SEARCH_SET
        )

    if scoped:
        key = f"{plan.column}/Main Tower"
        assert row["raw"]["costing_top_stage_T_C"] == {key: 118.0}
        assert row["raw"]["costing_stream_P_kPa"]["Liquid Feed"] == 100.0
        assert row["e2_breakdown"]["costing_factors"]["E-103"]["usable_factor"] is None
        for member, unit in (("P_kPa", "kPa"), ("T_C", "C")):
            compared = report["rows"][f"stream:Liquid Feed:{member}"]
            assert compared["e1"] == compared["d1"] and compared["unit"] == unit
        assert "costing_top_stage_T_C" in report["basis"] and "P16" in report["basis"]
        assert not any(key in name for name in report["rows"])
        if scoped == "full":
            assert row["e2_breakdown"]["costing_point"]["eval_id"] == row["eval_id"]
            assert (
                row["e2_breakdown"]["modelling_register_sha256"]
                == base.inputs["register"]
            )
            assert (
                row["e2_breakdown"]["com_registry_sha256"]
                == plan.inputs["registry_sha256"]
            )
            assert "stream:V-101 Vent:P_kPa" in report["rows"]
            for name in ("Drum Liquid", "V-101 Vent", "Liquid Feed", "Flash Gas"):
                assert report["rows"][f"stream:{name}:F_kgmole_h"]["unit"] == "kgmole/h"
            assert len(report["rows"]) == 58
            assert {r["quantity"] for r in report["additional_observations"]} == {
                "molar_density_kmol_m3",
                "temperature",
            }
            assert row["e2_breakdown"]["sizes"]["V-101"]["volume_m3"] is None
            for changes in (
                {"unit": "C"},
                {"group": "costing_liquid_unknown"},
                {"name": "Flash Gas"},
            ):
                altered = deepcopy(science)
                next(
                    r
                    for r in altered
                    if r["group"] == "costing_liquid_molar_flow_kgmole_h"
                ).update(changes)
                with pytest.raises(m.MissingSource, match="complete authenticated"):
                    compare(row, ep, altered)
            removed = deepcopy(row)
            del removed["raw"]["costing_stream_P_kPa"]["V-101 Vent"]
            incomplete = compare(removed, ep, science)
            assert (
                not incomplete["complete"]
                and "stream:V-101 Vent:P_kPa" in incomplete["missing"]
            )
        else:
            assert len(report["rows"]) == 53
    else:
        assert not (row["raw"].keys() & e2.COSTING_READ_MEMBERS.keys())
        assert "costing_factors" not in row["e2_breakdown"]
        assert (
            report["basis"]
            == "unscaled reference-feed quantities; D1 comparison and historical P16-centred tightened band"
        )
        assert "stream:Liquid Feed:P_kPa" not in report["rows"]
        projected_plan = SimpleNamespace(
            energy_streams=ep.energy_streams,
            feeds=ep.feeds,
            credited_streams=ep.credited_streams,
        )
        compact = [
            {k: v for k, v in r.items() if k not in ("object", "member")}
            for r in science
        ]
        assert compare(row, projected_plan, compact) == report
    solves = len(world.solves())
    assert solves == row["n_solves"] == 1
    _, replay_receipt = invoke("replay")
    assert (
        replay_receipt["served"]
        and len(world.solves()) == solves
        and ledger.read_bytes() == before
    )
    if check_registers:
        check_full_study_register_claims(
            scratch, folder, ledger, register, world, reserve, launch, monkeypatch
        )
    elif scoped is True:
        # Older C0s could legitimately omit the register pair. Reuse still
        # reproduces the historical engine and its 53 shared quantities.
        history = folder.read_manifest()
        for prior in history["invocations"]:
            for key in ("modelling_register_path", "modelling_register_sha256"):
                prior["m2"].pop(key)
        write_json_atomic(folder.manifest_path, history)
        _, old_replay = invoke("old-register-absent")
        assert old_replay["served"] and ledger.read_bytes() == before
    return row, report


def check_full_study_register_claims(
    scratch, folder, ledger, register, world, reserve, launch, monkeypatch
):
    from sketch2sim.optim import m2_regression
    from sketch2sim.optim.m2_invocation import row_sha
    from sketch2sim.optim.run_folder import write_json_atomic

    original = register.read_bytes()
    copy = scratch / "identical_register.json"
    copy.write_bytes(original)
    changed = scratch / "changed_register.json"
    changed.write_bytes(original + b"\n")
    alternate_digest = hashlib.sha256(changed.read_bytes()).hexdigest()
    path, digest = "modelling_register_path", "modelling_register_sha256"
    substitutions = (
        {path: str(copy)},
        {digest: alternate_digest},
        {path: str(changed), digest: alternate_digest},
        {path: None},
        {digest: None},
        {path: None, digest: None},
    )

    def amend(claim, changes):
        for name, value in changes.items():
            if value is None:
                del claim[name]
            else:
                claim[name] = value

    def refused(candidate):
        calls_before = len(world.solves())
        exit_code, result = launch(candidate)
        assert exit_code != 0 and "register" in result.err.lower(), result
        assert len(world.solves()) == calls_before

    # Both a paid producer and a later served C0 must attest the admitted register.
    # An alternative, byte-identical pathname also has a distinct source identity.
    initial = folder.read_manifest()
    paid = ledger.read_bytes()
    for index in (0, 1):
        for changes in substitutions:
            bad = deepcopy(initial)
            amend(bad["invocations"][index]["m2"], changes)
            write_json_atomic(folder.manifest_path, bad)
            refused(reserve("rejected-prior"))
            assert (
                folder.read_manifest()["invocations"][index]
                == bad["invocations"][index]
            )
            assert ledger.read_bytes() == paid
    # Even two matching receipts cannot endorse an E2 row with a different
    # modelling register. Every byte below belongs to this synthetic test.
    for value in (alternate_digest, None):
        changed_row = json.loads(paid)
        amend(changed_row["e2_breakdown"], {digest: value})
        changed_ledger = (json.dumps(changed_row) + "\n").encode()
        ledger.write_bytes(changed_ledger)
        bad = deepcopy(initial)
        for entry in bad["invocations"]:
            entry["m2"]["first_row_sha256"] = row_sha(changed_row)
        write_json_atomic(folder.manifest_path, bad)
        refused(reserve("rejected-e2"))
        assert folder.read_manifest()["invocations"][:2] == bad["invocations"]
        assert ledger.read_bytes() == changed_ledger
    ledger.write_bytes(paid)
    write_json_atomic(folder.manifest_path, initial)

    # Break after the real stand-in evaluator has durably published its row,
    # before the first-E1 regression closes its existing measuring account.
    active = reserve("interrupted", scratch / "interrupted-c0")

    def interrupt(*args, **kwargs):
        raise KeyboardInterrupt()

    with monkeypatch.context() as patch:
        patch.setattr(m2_regression, "comparison", interrupt)
        with pytest.raises(KeyboardInterrupt):
            launch(active)
    saved = active.read_manifest()
    [entry] = saved["invocations"]
    assert not entry.get("ended") and entry["m2"]["disposition"] == "measuring"
    [pending_ledger] = (active.path / "search").glob("*/evaluations.jsonl")
    pending_bytes = pending_ledger.read_bytes()
    for changes in substitutions:
        bad = deepcopy(saved)
        amend(bad["invocations"][0]["m2"], changes)
        write_json_atomic(active.manifest_path, bad)
        before = active.manifest_path.read_bytes()
        refused(active)
        assert active.manifest_path.read_bytes() == before
        assert pending_ledger.read_bytes() == pending_bytes
    write_json_atomic(active.manifest_path, saved)
    before = active.manifest_path.read_bytes()
    register.write_bytes(changed.read_bytes())
    try:
        refused(active)
        assert active.manifest_path.read_bytes() == before
        assert pending_ledger.read_bytes() == pending_bytes
        partial = deepcopy(saved)
        del partial["invocations"][0]["m2"]
        partial["invocations"][0][path] = str(copy)
        write_json_atomic(active.manifest_path, partial)
        before = active.manifest_path.read_bytes()
        refused(active)
        assert active.manifest_path.read_bytes() == before
        assert pending_ledger.read_bytes() == pending_bytes
    finally:
        register.write_bytes(original)
        write_json_atomic(active.manifest_path, saved)
    count = len(world.solves())
    code, output = launch(active)
    assert code == 0 and json.loads(output.out)["served"], output
    assert len(world.solves()) == count and pending_ledger.read_bytes() == pending_bytes


@pytest.mark.parametrize(
    "scoped", [False, True], ids=["historical", "purchase-specific"]
)
def test_public_first_e1_compares_only_the_shared_physical_measurements(
    tmp_path, monkeypatch, capsys, cs4_workbook, profiles, scoped
):
    from sketch2sim.optim import m2_driver as m

    monkeypatch.setattr(m, "PROJECT", tmp_path)
    loaded = load_settings(cs4_workbook, now=FIXED_NOW)
    # Controlled settings for this public-path regression are produced independently
    # of the project workbook release. The staged workbook also runs this same witness.
    supplied = replace(loaded, data=profiles[scoped])
    with guarded_m2_imports():
        exercise_public_first(
            supplied,
            tmp_path / "logs/codex_work/scratch/case",
            monkeypatch,
            capsys,
            scoped=scoped,
        )


def study_rest():
    from . import standin_completed_case as st

    rest = st.filled_rest()
    splits = rest["units"]["TEE_FROM_C-101A/B"]["splits"]
    next(s for s in splits if s["to"] == "S7").update(
        role="tunable", variable_id="quench"
    )
    return rest


@pytest.fixture
def study(tmp_path, study_workbook):
    plan = make_plan(tmp_path, rest=study_rest(), run3_acceptance=True)
    settings = load_settings(study_workbook, now=FIXED_NOW).data
    settings["sha256"] = settings_sha256(settings)
    return plan, settings


def test_full_study_admission_requires_the_selected_settings_manifest_and_added_vent(
    study,
    plant_plan,
    profiles,
):
    plan, settings = study
    bound = energy_plan(plan, full_study=True)
    engine = e2.MetricsEngine(settings=settings, plan=bound)
    assert engine.version == e2.FULL_STUDY_VERSION
    assert bound.costing_binding.com_registry_sha256 == plan.inputs["registry_sha256"]
    different = replace(bound.costing_binding, modelling_register_sha256="3" * 64)
    other = e2.MetricsEngine(
        settings=settings, plan=replace(bound, costing_binding=different)
    )
    assert engine.configuration_sha256 != other.configuration_sha256
    with pytest.raises(MetricsError, match="admitted modelling register"):
        e2.MetricsEngine(
            settings=settings,
            plan=replace(
                bound, costing_binding=replace(different, modelling_register_sha256="")
            ),
        )
    assert (
        e1.search_identity(
            plan.manifest_sha256, plant.cs4_json(), settings
        ).evaluation_code_version
        == engine.version
    )
    with pytest.raises(MetricsError, match="selected together"):
        e2.MetricsEngine(settings=profiles[1], plan=bound)
    with pytest.raises(MetricsError, match="selected together"):
        e2.MetricsEngine(settings=settings, plan=energy_plan(plan, bind=False))
    with pytest.raises(MetricsError, match="quench"):
        energy_plan(plant_plan, full_study=True)
    changed = deepcopy(settings)
    next(
        r
        for r in changed["capex_inputs"]["sizing"]
        if r["quantity"] == "reference_shell_diameter"
    )["value"] = 2.31
    changed["sha256"] = settings_sha256(changed)
    with pytest.raises(MetricsError, match="reference_shell_diameter"):
        e2.MetricsEngine(settings=changed, plan=bound)
    streams = dict(plan.d0.streams, other="V-101 Vent")
    missing = replace(plan.d0, streams=streams, added_outlets={})
    with pytest.raises(MetricsError, match="unique D0-added"):
        energy_plan(replace(plan, d0=missing), full_study=True)
    reads = engine.read_plan()
    assert not any(
        "liquid_density" in r["group"] or "volume_flow" in r["group"] for r in reads
    )
    assert {r["name"] for r in reads if r["member"] == "MolarDensity"} == {
        "V-101 Vent",
        "Flash Gas",
    }
    gaps = engine.missing_by_objective["capex_MUSD"]
    assert any("V-101: no qualified operating liquid" in g for g in gaps)
    assert any("V-103: no qualified candidate vapour" in g for g in gaps)
    assert not any(g.startswith("R-101: governing") for g in gaps)
    bad = [dict(r) for r in reads]
    next(r for r in bad if r["group"] == "costing_liquid_molar_flow_kgmole_h")[
        "class"
    ] = "intensive"
    with pytest.raises(e1.EvaluatorError, match="requires"):
        e1._check_raw_reads(bad)
    alternate = deepcopy(bound.costing_binding.study_ports)
    alternate["V-101"]["LiquidProduct"]["phase"] = "vapour"
    with pytest.raises(MetricsError, match="phase assignments"):
        e2.MetricsEngine(
            settings=settings,
            plan=replace(
                bound,
                costing_binding=replace(bound.costing_binding, study_ports=alternate),
            ),
        )


@pytest.mark.parametrize("recover", (False, True), ids=["ordinary", "ladder"])
def test_full_study_prices_only_the_admitting_attempt_at_its_own_scale(
    study,
    tmp_path,
    monkeypatch,
    recover,
):
    plan, settings = study
    group = "fixture_liquid_volume_m3_h"
    # Stand-in qualification only. No operating-liquid-volume COM member has
    # been qualified for production. Test the exact conversion without adding one.
    monkeypatch.setitem(
        e2.PHASE_READS,
        group,
        e2.PhaseRead(
            "liquid",
            "volume_m3_h",
            "FixtureLiquidVolume",
            "m3/h",
            "extensive",
            "test-only liquid measurement",
            None,
        ),
    )
    bound = energy_plan(plan, full_study=True)
    engine = e2.MetricsEngine(settings=settings, plan=bound)
    state = {"scale": 2.0, "flow": 10.0}
    monkeypatch.setattr(e1, "scale_factor", lambda *_: state["scale"])
    monkeypatch.setattr(plant, "SHA", plan.manifest_sha256)

    def lookup(world):
        old = standin_lookup(
            world,
            plan,
            optional_pressure=Reading(100, "kPa"),
            optional_top=Reading(118, "C"),
        )

        def current(word, name):
            obj = old(word, name)
            if word != "stream":
                return obj
            if name in ("Drum Liquid", "Liquid Feed"):
                # This synthetic positive liquid flow has a positive molar rate
                # on the same outlet. The vapour stand-in retains its measured zero.
                obj = WithRead(obj, MolarFlow=Reading(2.0 * state["flow"], "kgmole/h"))
            return WithRead(
                obj,
                FixtureLiquidVolume=Reading(state["flow"], "m3/h"),
                MolarDensity=Reading(0.3, "kgmole/m3"),
            )

        return current

    def cure(context):
        backend.regions = ()
        state.update(scale=3.0, flow=7.0)
        intermediate = dict(context.request.x, H101_Tout=625.0)
        assert context.solve(intermediate).record["status"] == "ok"
        state.update(scale=2.0, flow=10.0)
        assert context.solve(context.request.x).record["status"] == "ok"
        return 3

    backend, evaluator = plant.build(
        tmp_path,
        settings_data=settings,
        metrics_engine=engine,
        raw_reads=engine.read_plan(),
        utilities={s.key: s.utility for s in bound.energy_streams},
        lookup=lookup,
        regions=(plant.region("column_cap"),) if recover else (),
        ladder=plant.StubLadder(cure) if recover else None,
    )
    with evaluator:
        row = evaluator.evaluate(evaluator.base_request()).row
        assert row["recovery_rung"] == (3 if recover else 0)
        assert row["scale_factor"] == row["raw"]["costing_scale_factor"] == 2.0
        raw, breakdown = row["raw"], row["e2_breakdown"]
        assert raw["costing_reference"][group]["Drum Liquid"] == 10.0
        assert raw[group]["Drum Liquid"] == 20.0
        v101 = breakdown["sizes"]["V-101"]
        assert v101["liquid_flow_target_m3_h"] == v101["volume_m3"] == 20.0
        port = v101["ports"]["LiquidProduct"]
        assert port["point"] == breakdown["costing_point"]
        assert port["point"] == raw["costing_point"]
        assert port["point"]["eval_id"] == row["eval_id"]
        assert port["point"]["run_id"] == row["run_id"]
        assert port["point"]["search_id"] == evaluator.search_identity.search_id
        assert port["observations"]["pressure_kPa_abs"]["target_value"] == 100
        assert (
            breakdown["modelling_register_sha256"]
            == bound.costing_binding.modelling_register_sha256
        )
        assert breakdown["com_registry_sha256"] == plan.inputs["registry_sha256"]
        assert (
            raw["costing_read_issues"]["costing_vapour_molar_density_kgmole_m3"][
                "V-101 Vent"
            ]
            == "no positive measured vapour flow at this outlet"
        )
        assert breakdown["sizes"]["V-103"]["volume_m3"] is None
        assert breakdown["sizes"]["T-101"]["diameter_m"] is None
        bases = breakdown["costing_factors"]["R-101"]["volume_bases"]
        nominal = sum(raw["bed_volumes_m3"].values())
        assert bases["nominal"]["volume_m3"] == nominal
        assert bases["overall_length_allowance"]["volume_m3"] == pytest.approx(
            nominal * 1.42
        )
        assert row["metrics"]["capex_MUSD"] is None
        kwargs = dict(
            results=raw,
            utilities=None,
            settings=settings,
            cost_point=e2.capex_costing.CostPoint(**breakdown["costing_point"]),
        )
        contradictory = deepcopy(raw)
        molar = "costing_liquid_molar_flow_kgmole_h"
        contradictory["costing_reference"][molar]["Drum Liquid"] = 0.0
        contradictory[molar]["Drum Liquid"] = 0.0
        checked = engine(**{**kwargs, "results": contradictory}, scale_factor=2.0)
        withheld = checked["e2_breakdown"]["sizes"]["V-101"]
        assert withheld["volume_m3"] is None
        assert any(
            "zero phase throughput" in s
            for s in withheld["liquid_phase_evidence"]["conflicts"]
        )
        for invalid in (None, False, -1, 0, float("nan"), 3.0):
            with pytest.raises(MetricsError, match="scale"):
                engine(**kwargs, scale_factor=invalid)
        with pytest.raises(MetricsError, match="captured attempt"):
            engine(
                **{
                    **kwargs,
                    "cost_point": replace(
                        kwargs["cost_point"], attempt_id="another-attempt"
                    ),
                },
                scale_factor=2.0,
            )
        altered = deepcopy(raw)
        altered[group]["Drum Liquid"] *= 2
        with pytest.raises(MetricsError, match="reference-basis"):
            engine(**{**kwargs, "results": altered}, scale_factor=2.0)
        with pytest.raises(MetricsError, match="unqualified"):
            engine(
                **{
                    **kwargs,
                    "results": dict(raw, costing_liquid_unqualified={"Drum Liquid": 8}),
                },
                scale_factor=2.0,
            )
        assert evaluator.evaluate(evaluator.base_request()).served


def test_public_m2_dispatches_full_study_and_classifies_only_shared_quantities(
    tmp_path,
    monkeypatch,
    capsys,
    study_workbook,
):
    from sketch2sim.optim import m2_driver as m

    from . import standin_completed_case as st
    from . import test_m2_driver as synthetic

    answer = study_rest()
    monkeypatch.setattr(st, "filled_rest", lambda: deepcopy(answer))
    save = synthetic.save

    def save_producer_output(path, payload):
        # Give this synthetic producer an observed record for its ninth control
        # before freezing and hashing its fixture outputs. No paid case is reused.
        if path.name == "d1_record.json":
            splits = answer["units"]["TEE_FROM_C-101A/B"]["splits"]
            fractions = [s["fraction"] for s in splits]
            streams = answer["streams"]
            payload["objects"]["Tee from C-101AB"] = {
                "reads": {},
                "writes": [
                    {
                        "member": "SplitsValue",
                        "value": fractions,
                        "read_back": fractions,
                        "products": [streams[s["to"]]["hysys_name"] for s in splits],
                        "ok": True,
                    }
                ],
            }
        save(path, payload)

    monkeypatch.setattr(synthetic, "save", save_producer_output)
    monkeypatch.setattr(m, "PROJECT", tmp_path)
    loaded = load_settings(study_workbook, now=FIXED_NOW)
    with guarded_m2_imports():
        exercise_public_first(
            loaded,
            tmp_path / "logs/codex_work/scratch/case",
            monkeypatch,
            capsys,
            scoped="full",
            check_registers=True,
        )
