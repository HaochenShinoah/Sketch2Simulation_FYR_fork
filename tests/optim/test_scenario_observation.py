"""W9 observations on an inert, file-backed process. No oracle or native dispatch."""

from __future__ import annotations

import hashlib
import json
import math
import shutil
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

import pytest
from openpyxl.utils import range_boundaries

from sketch2sim.optim import scenario_evidence as evidence
from sketch2sim.optim import scenario_observation as w
from sketch2sim.optim import specification as d1
from sketch2sim.optim import specification_exec as sx
from sketch2sim.optim.hysys import HysysSession
from sketch2sim.optim.settings import run_c0, settings_sha256
from sketch2sim.optim.settings.catalogue import CAPEX_TABLES
from tests.optim import fake_hysys as fake
from tests.optim import standin_completed_case as st
from tests.optim import test_evaluator as plant
from tests.optim import test_specification_exec as reference
from tests.optim.conftest import FIXED_NOW, WorkbookEditor


def pin(path):
    return w.PinnedFile(path, hashlib.sha256(path.read_bytes()).hexdigest())


def put(path, data):
    path.write_bytes(w.canonical_json(data))
    return pin(path)


@pytest.fixture(autouse=True)
def protected(tmp_path, monkeypatch):
    monkeypatch.setattr(w, "_WORKSPACE_ROOT", tmp_path)

    def forbidden(*args, **kw):
        raise AssertionError("protected oracle requested or genuine constructor used")

    monkeypatch.setattr(st, "oracle_values", forbidden)
    monkeypatch.setattr(sx, "_read_oracle", forbidden)
    original = Path.open

    def guarded(self, *args, **kwargs):
        assert self.name.casefold() not in w._PROTECTED
        return original(self, *args, **kwargs)

    monkeypatch.setattr(Path, "open", guarded)
    with contextmanager(st.guard_real_hysys)():
        yield


# Persist the inert physical state, independently of folder names and the next
# request. Opening different bytes therefore changes the plant read by D1/E1.
FIELDS = (
    "package",
    "components",
    "package_sets",
    "state",
    "values",
    "columns",
    "specified",
    "tags",
    "reaction_sets",
    "reactions",
    "solved",
    "column_ran",
    "column_converged",
    "held",
    "case_sets_hidden",
    "geometry",
)


def serialize(world):
    return {k: getattr(world, k) for k in FIELDS}


def disk_session(tmp_path, monkeypatch, inventory):
    base = fake.FakeHysys()
    values = {}
    for name in inventory["material_streams"]:
        if name in fake.STREAMS:
            flows = base.vector(name, False)
            temp = base.temperature(name)
        else:
            flows = [1e-12] * 4
            temp = 25
        values[name] = {
            "T_C": temp,
            "P_kPa": 2390,
            "flows": dict(zip(fake.COMPONENTS, flows, strict=True)),
        }
    data = {
        "streams": values,
        "duties": {
            name: 1.0
            for name in (*inventory["energy_streams"], "Q-Condenser", "Q-Reboiler")
        },
    }
    world = st.CompletedCase(inventory, values=data, bed_physics=False)
    world.geometry = st.d0_record()["structure_operations"]
    previous = st._Operation.__getattr__

    def read_physical(op, member):
        unit = world.geometry[op._name]
        if member == "name":
            return op._name
        if member == "TypeName":
            return unit["type"]
        if member in ("AttachedFeeds", "AttachedProducts"):
            return SimpleNamespace(
                Names=tuple(unit["feeds" if member == "AttachedFeeds" else "products"])
            )
        if member in unit["ports"]:
            names = unit["ports"][member]
            return (
                None
                if not names
                else SimpleNamespace(name=names[0], Names=tuple(names))
            )
        return previous(op, member)

    monkeypatch.setattr(st._Operation, "__getattr__", read_physical)
    initial_bytes = w.canonical_json(serialize(world))

    def save(case, path):
        assert not world.held
        put(Path(path), serialize(world))

    def load(cases, path):
        restored = json.loads(Path(path).read_bytes())
        if "case" in restored:
            # Interpret the independent D0 stand-in's complete saved file using the
            # layout understood by the D1/E1 stand-in. Geometry comes from its bytes.
            d0_saved = restored
            restored = json.loads(initial_bytes)
            assert {op["name"] for op in d0_saved["case"]["operations"]} == set(
                inventory["operations"]
            )
            restored.update(
                package=d0_saved["package"],
                components=d0_saved["components"],
                tags=d0_saved["utility_tags"],
            )
            restored["geometry"] = {
                unit["name"]: {
                    "type": unit["type"],
                    "feeds": unit["attached_feeds"],
                    "products": unit["attached_products"],
                    "ports": {
                        key: list(names)
                        if isinstance(names, list)
                        else [names]
                        if names
                        else []
                        for key, names in unit["ports"].items()
                    },
                }
                for unit in d0_saved["case"]["operations"]
            }
            for col, observed in d0_saved["columns"].items():
                restored["columns"][col].update(
                    trays=observed["trays"],
                    feed_stages=[f"{observed['feed_stage']}__Main Tower"],
                )
        for key in FIELDS:
            setattr(world, key, restored[key])
        world.closed = False
        return st._Case(world)

    monkeypatch.setattr(st._Case, "SaveAs", save)
    monkeypatch.setattr(st._Cases, "Open", load)

    def after(state):
        # The fixture's two-bed numerical model is a deterministic stand-in.
        # Its pressure law and objective duty depend on the changed case bytes.
        drop = state.state["V-103 Low-Pressure Phase Separator"].get(
            "VesselPressureDrop", 2110
        )
        for name in ("Flash Gas", "Liquid Feed"):
            state.values["streams"][name]["P_kPa"] = 2390 - drop
        seg = state.state["R-101 Bed 1"]["NumberOfSegments"]
        state.values["duties"]["Q-H-101"] = 100 + seg

    world.after_solve = after
    session = HysysSession(
        world.table,
        world.dispatch,
        sleep=world.clock.sleep,
        clock=world.clock,
        timer=world.timers,
        poll_s=1.0,
    )
    session.start()
    return session, world


def release(tmp_path, intent):
    uid = str(uuid4())
    return put(
        tmp_path / (uid + ".json"),
        {
            "attempt_id": uid,
            "authority_ref": "inert fixture authority",
            "intent_sha256": w._sha(intent),
            "workspace": str(tmp_path),
        },
    )


def host_inventory(root, authority):
    """Independently inventory the inert host's release, files and physical save paths."""
    root = Path(root)
    files = {}
    for name in (
        "w9_attempt.json",
        "w9_terminal.json",
        "verified_copy.hsc",
        "nominal_verified_copy.hsc",
        "completed_copy.hsc",
        "candidate_open.hsc",
        "scenario_base.hsc",
        "observation.jsonl",
        "isolated_search/" + w.e1.LEDGER_NAME,
    ):
        if (root / name).is_file():
            files[name] = pin(root / name).sha256
    verified = root / "isolated_search" / w.e1.VERIFIED_DIR
    for p in verified.glob("*.hsc"):
        files[p.relative_to(root).as_posix()] = pin(p).sha256
    checkpoints = {}
    for key, name in (
        ("nominal", "verified_copy.hsc"),
        ("open", "candidate_open.hsc"),
        ("closed_base", "scenario_base.hsc"),
    ):
        if name in files:
            checkpoints[key] = files[name]
    ledger = root / "isolated_search" / w.e1.LEDGER_NAME
    if ledger.is_file():
        for line in ledger.read_bytes().splitlines():
            row = json.loads(line)
            if row["origin"] == "verify" and w.e1.converged(row):
                name = f"isolated_search/{w.e1.VERIFIED_DIR}/{row['verifies']}.hsc"
                if name in files:
                    checkpoints["reporting"] = files[name]
    return w.inventory_observation(
        root,
        controls_sha256=pin(root / "w9_controls.json").sha256,
        checkpoints=checkpoints,
        inventory={
            "authority_path": str(authority.path),
            "authority_sha256": authority.sha256,
            "intent_sha256": authority.read_json()["intent_sha256"],
            "observation_sha256": pin(root / "w9_observation.json").sha256,
            "files": files,
        },
    )


def _study_settings(tmp_path, cs4_workbook, scoped, complete_economics):
    workbook = cs4_workbook
    if not scoped:
        workbook = tmp_path / "legacy.xlsx"
        shutil.copyfile(cs4_workbook, workbook)
        with WorkbookEditor(workbook) as book:
            old_citation = book.wide_cell(
                "tbl_correlations",
                {"equipment_class": "Agitators, blenders, & mixers: Impeller mixer"},
                "source",
            ).value
            for equipment in {
                r["equipment_class"] for r in book.wide_rows("tbl_capex_items")
            }:
                book.set_wide(
                    "tbl_correlations",
                    {"equipment_class": equipment},
                    "source",
                    old_citation,
                )
            for name in CAPEX_TABLES:
                sheet, table = book.table(name)
                c0, r0, c1, r1 = range_boundaries(table.ref)
                sheet.cell(r0 - 1, c0).value = None
                for row in sheet.iter_rows(
                    min_row=r0, max_row=r1, min_col=c0, max_col=c1
                ):
                    for cell in row:
                        cell.value = None
                del sheet.tables[name]
            if complete_economics:
                pump = {"equipment_class": "Pumps: Centrifugal"}
                for col, value in {"B1": 1.0, "B2": 0.0, "F_M": 1.0}.items():
                    book.set_wide("tbl_correlations", pump, col, value)
                for key in (
                    "electric_drive_efficiency_pump",
                    "electric_drive_efficiency_compressor",
                ):
                    book.set("sizing", key, 1.0)
    image = tmp_path / "w9_fixture.png"
    image.write_bytes(b"\x89PNG\r\n\x1a\nsynthetic W9 process")
    settings = run_c0(image, workbook, tmp_path / "c0", now=FIXED_NOW, echo=None).data
    assert settings["loader_version"] == ("0.3" if scoped else "0.2")
    assert ("capex_inputs" in settings) == scoped
    assert settings["workbook_sha256"] == pin(workbook).sha256
    assert settings["sha256"] == settings_sha256(settings)
    return settings


def make_setup(
    tmp_path,
    monkeypatch,
    cs4_workbook,
    choice,
    *,
    complete_economics=False,
    nominal_case_edit=None,
    scoped_costing=False,
    full_study=False,
    native_study_controls=False,
    native_study_top=None,
):
    # Each fixture models a fresh Windows boot despite identical fake PID numbers.
    monkeypatch.setattr(w, "_UNCERTAIN_HOSTS", set())
    inventory = st.load_inventory()
    session, world = disk_session(tmp_path, monkeypatch, inventory)
    rest = st.filled_rest()
    if native_study_top is not None:
        assert native_study_controls
        prior_solve = world.after_solve

        def linked_flash_result(state):
            top = state.columns["T-101 Benzene Column"].get("top_kPa")
            vessel = state.state["V-103 Low-Pressure Phase Separator"]
            if top in (250, 255) and vessel.get("VesselPressureDrop") != 2090:
                vessel["VesselPressureDrop"] = 2390 - (280 + top - 250)
            prior_solve(state)

        world.after_solve = linked_flash_result
    if full_study:
        assert scoped_costing
        from tools.optim.build_settings_template import build as build_workbook

        from .conftest import fill_run

        cs4_workbook = tmp_path / "full_study.xlsx"
        build_workbook(cs4_workbook, cs4_full_study=True)
        # The inert plant holds this product stream fixed. Set its study target
        # to twice its actual reference production to expose any second scaling.
        product = rest["streams"]["S15"]["hysys_name"]
        flows = world.values["streams"][product]["flows"]
        molecular_weight = d1.molecular_weights(fake.COMPONENTS)["Benzene"]
        fill_run(
            cs4_workbook,
            run_name="cs4_full_study",
            production_target=2 * flows["Benzene"] * molecular_weight * 8,
        )
        splits = rest["units"]["TEE_FROM_C-101A/B"]["splits"]
        next(v for v in splits if v["to"] == "S7").update(
            role="tunable", variable_id="quench"
        )
    if scoped_costing:
        from tests.optim import test_completion_run as completion

        # Produce the actual D0 stand-in record and saved bytes for the approved
        # LP steam service. The historical D0 sample uses a different utility.
        utility = rest["units"]["E-103"]["energy_stream"]["utility"]
        energy = completion.energy(
            **{"E-103": completion.energy_argument(utility, "Q-E-103")}
        )
        _, d0_session, _, _, arguments = completion.run(
            tmp_path / "scoped_d0", energy=energy
        )
        result = completion.run_d0(d0_session, **arguments)
        assert result.outcome == "completed"
        d0_session.quit()
        original = pin(result.case)
        nominal_d0 = pin(result.record).read_json()
    else:
        rest["units"]["E-103"]["energy_stream"]["utility"] = "MP Steam"
        original = put(tmp_path / "completed.hsc", serialize(world))
        nominal_d0 = st.d0_record(original.path)
    manifest = st.whole(rest)
    basis = st.load_json(st.BASIS_FILE)
    record = put(tmp_path / "nominal_d0.json", nominal_d0)
    nominal_d0 = record.read_json()
    plan = d1.plan_d1(
        manifest,
        nominal_d0,
        reference.BASIS,
        product=("S15", "Benzene"),
        registry=reference.REGISTRY,
        utilities=st.UTILITIES,
        case_file=original.path,
    )
    session.open(original.path)
    initial = w._new_run(
        session,
        plan,
        reference.TIMEOUTS,
        lambda *_: None,
        tmp_path,
        world.clock,
        world.clock.sleep,
    )
    for block in plan.blocks:
        w._execute_d1_block(initial, block)
    nominal = tmp_path / "nominal_candidate.hsc"
    session.save_as(nominal)
    session.close()
    variables = plant.cs4_json()
    if native_study_controls:
        assert full_study
        from sketch2sim.optim import cs4_study_controls as controls

        from .test_cs4_study_controls import catalogue_data

        variables = catalogue_data()
        for v in variables["variables"]:
            low, high, _ = controls.DOMAIN[v["id"]]
            v.update(
                initial=(low + high) / 2,
                provenance="derived:synthetic full-study controls",
                confidence=0.5,
                justification="stand-in for the reviewed domain",
                opposed_by=["a synthetic alternative"],
            )
            v["class"] = "heuristic"
        initial_values = {
            "H101_Tout": 600,
            "purge": 0.271984011627907,
            "H2_to_tol_fresh": 2.769089236430543,
            "T101_rec": 0.99,
            "T101_P": 250,
            "E102_Tout": 38,
            "quench": controls.QUENCH_BASE,
        }
        for v in variables["variables"]:
            v["initial"] = initial_values.get(v["id"], v["initial"])
        variables["structural_tier"][0]["initial"] = 25
    x = {v["id"]: v["initial"] for v in variables["variables"]}
    x["H101_Tout"] += 1
    if native_study_top is not None:
        x["T101_P"] = native_study_top
    settings = _study_settings(
        tmp_path, cs4_workbook, scoped_costing, complete_economics
    )
    if complete_economics:
        from sketch2sim.optim import sizing

        for name in sizing.CS4_COST_TABLE:
            if name != "P-101A/B":
                monkeypatch.setitem(
                    sizing.CS4_COST_TABLE, name, "existing synthetic equipment"
                )
    identity = w.e1.search_identity(
        plan.manifest_sha256, w.parse_variables(variables), settings
    )
    register = st.load_json(st.BASIS_FILE.with_name("modelling_register.json"))
    original_register = (
        put(tmp_path / "source_register.json", register) if full_study else None
    )
    v = next(v for v in evidence.scenario_variants(register) if v["choice"] == choice)
    metrics = {name: None for name in evidence.OBJECTIVES}
    point = {
        "verified": True,
        "eval_id": 3,
        "base_case_id": "nominal-base",
        "x": x,
        "scale_factor": 1.0,
        "metrics_verified": metrics,
        "slacks_verified": {},
    }
    row = {
        "origin": "verify",
        "tolerances": "reporting",
        "eval_id": 7,
        "verifies": 3,
        "base_case_id": "nominal-base",
        "run_id": "nominal-run",
        "x": x,
        "gate": {"status": "ok", "slacks": {}},
        "metrics": metrics,
        "scale_factor": 1.0,
        "manifest_sha256": plan.manifest_sha256,
        "settings_sha256": settings["sha256"],
        "evaluator_inputs_sha256": "b" * 64,
    }
    subject = w.Subject(
        identity.search_id,
        point,
        row,
        pin(nominal),
        register,
        v["key"],
        manifest,
        variables,
        settings,
        {"search_id": identity.search_id, **identity.as_dict()},
        [],
        {"source": "synthetic"},
        modelling_register=original_register,
    )
    build = w.PreparedBuild(
        record,
        w._plain(plan.inputs),
        basis,
        record,
        original,
        reference.REGISTRY,
        st.UTILITIES,
        original,
    )
    areas = {
        f"R101_V{i}": math.pi / 4 * bed["specs"]["diameter"]["value"] ** 2
        for i, bed in enumerate(rest["units"]["R-101"]["beds"], 1)
    }
    physical = w.PhysicalInputs(
        {("recycle", "RCY-1", "FlowSensitivityValue"): 1.0},
        {("recycle", "RCY-1", "FlowSensitivityValue"): 0.1},
        areas,
        {"H2_to_tol_fresh": rest["streams"]["S1"]["molar_flow"]["value"]},
        dict.fromkeys(areas, 1.0),
        {"S1": "toluene", "S3": "hydrogen"},
        ("S16", "S17", "S19"),
        ("S15", "Benzene"),
    )
    # Generate the delivered original through E1's own paid base/candidate and
    # cold reporting request so each source coordinate and metric is genuine.
    source_dir = tmp_path / "nominal_e1"
    source_dir.mkdir()
    with w._evaluator(
        session,
        initial,
        physical,
        w.parse_variables(variables),
        settings,
        nominal,
        source_dir,
        "nominal-run",
        "nominal-base",
        manifest,
        modelling_register_sha256=original_register.sha256
        if original_register
        else None,
    ) as ev:
        base = ev.evaluate(ev.base_request()).row
        local = ev.evaluate(w.e1.Request(x, "init")).row
        assert w.e1.converged(base) and w.e1.converged(local)
        rows = []
        if choice in ("both together", "40 segments per bed"):
            from sketch2sim.optim.pareto_verification import _calibrate

            candidates = [base, local]
            for k in range(2, 20):
                trial = dict(x)
                trial["H101_Tout"] += k / 10
                candidates.append(ev.evaluate(w.e1.Request(trial, "init")).row)
            sources = {r["eval_id"]: r for r in candidates}
            checks = {
                ("eps_pair", k): ev.evaluate(ev.check_request("eps_pair", k)).row
                for k in sources
            }
            _, widths, pairs, ready = _calibrate(
                sources, checks, w.parse_variables(variables).outcome_constraints()
            )
            assert (
                ready == complete_economics
            )  # Only the labelled synthetic scope supplies CapEx.
            assert set(widths["nearest_rank"]) == set(
                w.parse_variables(variables).outcome_constraints()
            )
            subject.search.update(epsilon_g=widths["nearest_rank"], epsilon_pairs=pairs)
            rows = [*sources.values(), *checks.values()]
        report = ev.evaluate(ev.check_request("verify", local["eval_id"])).row
        assert w.e1.converged(report)
    session.close()
    # Bind the actually produced base bytes and original D1 input identity to
    # the local subject before any independent variant D0 can open a fork.
    from sketch2sim.optim.m2_driver import BaseBinding

    d1_source = pin(
        sx._write_record(
            initial,
            status="ok",
            error=None,
            stop=None,
            gate_record=base["gate"],
            base=nominal,
            check=None,
        )
    )
    accepted = SimpleNamespace(
        path=nominal,
        sha256=pin(nominal).sha256,
        size=nominal.stat().st_size,
        record=d1_source.read_json(),
        manifest=manifest,
    )
    binding = w.NominalBase.from_accepted(
        accepted,
        BaseBinding(
            "nominal-base", initial.out.name, accepted.sha256, plan.manifest_sha256
        ),
        d1_source,
    )
    point.update(
        eval_id=local["eval_id"],
        metrics_verified={k: report["metrics"][k] for k in evidence.OBJECTIVES},
        slacks_verified=report["gate"]["slacks"],
        scale_factor=report["scale_factor"],
    )
    subject = replace(
        subject,
        point=point,
        verify_row=report,
        case=pin(source_dir / "verified" / f"{local['eval_id']}.hsc"),
        calibration_rows=rows,
        nominal_base=binding,
    )
    if nominal_case_edit is not None:
        delivered = subject.case.read_json()
        nominal_case_edit(delivered)
        subject = replace(subject, case=put(subject.case.path, delivered))
    if v["entry_id"] in (evidence._STAGES, evidence._PACKAGE):
        from tests.optim import standin_fork_build as fork
        from tests.optim import test_completion_run as completion

        unsolved = tmp_path / "unsolved_fork_original.hsc"
        unsolved.write_bytes(completion.BUILD_BYTES)
        source = w.ForkSource(
            pin(unsolved),
            *(pin(completion.FIXTURES / name) for name in completion.IR_FILES),
            record,
            basis,
            st.UTILITIES,
        )
        limits = completion.timeouts()
        authorized = release(tmp_path, w.completion_intent(subject, source, limits))
        d0_session, d0_world = fork.standin_session(opened=False)
        result, completed, receipt = w.prepare_completion(
            subject=subject,
            source=source,
            session=d0_session,
            authority=authorized,
            workspace=tmp_path,
            timeouts=limits,
            clock=d0_world.clock,
        )
        assert d0_world.opened and Path(d0_world.opened[0]) != unsolved
        assert unsolved.read_bytes() == completion.BUILD_BYTES
        built = result.read_json()
        assert built["basis_change"]["reaction_sets"] == []
        if choice == "Peng-Robinson":
            assert built["basis_change"]["package_after"] == "Peng-Robinson"
        else:
            n, feed = evidence._STAGE_FEEDS[choice]
            assert (
                built["columns"]["T-101"]["trays"] == n
                and built["columns"]["T-101"]["feed_stage"] == feed
            )
        build = replace(
            build, record=result, completed=completed, completion_observation=receipt
        )
    return subject, build, physical, session, world, plan


@pytest.mark.parametrize(
    "choice",
    [
        "40 segments per bed",
        "80 segments per bed",
        "RCY-2 first",
        "both together",
        "3.0 bar",
        "42 stages",
        "27 stages",
        "29 stages",
        "Peng-Robinson",
    ],
)
def test_isolated_observation(tmp_path, monkeypatch, cs4_workbook, choice):
    subject, build, physical, session, world, _ = make_setup(
        tmp_path, monkeypatch, cs4_workbook, choice
    )
    frozen = {
        p.path: p.path.read_bytes()
        for p in (subject.case, build.completed, build.record, build.nominal_record)
    }
    intent = w.observation_intent(
        subject, build=build, physical=physical, timeouts=reference.TIMEOUTS
    )
    authorized = release(tmp_path, intent)
    hand = w.observe_native(
        subject=subject,
        build=build,
        physical=physical,
        session=session,
        authority=authorized,
        workspace=tmp_path,
        timeouts=reference.TIMEOUTS,
        clock=world.clock,
        sleep=world.clock.sleep,
    )
    ctrl = json.loads((hand["root"] / "w9_controls.json").read_bytes())
    ob = json.loads((hand["root"] / "w9_observation.json").read_bytes())
    assert ob["row"]["gate"]["status"] == "ok"
    assert ob["row"]["x"] == subject.verify_row["x"]
    assert (
        ob["accounting"]["paid_search_rows"] == 2
        and ob["accounting"]["total_e1_rows"] == 3
    )
    assert (
        ob["row"]["origin"] == "verify"
        and ob["origin"]["scenario_base_sha256"] == ctrl["checkpoints"]["closed_base"]
    )
    assert (
        hashlib.sha256((hand["root"] / "observation.jsonl").read_bytes()).hexdigest()
        == ob["run_log_sha256"]
    )
    assert (ctrl["isolated_search_id"] == subject.search_id) == (
        choice == "both together"
    )
    assert ob["row"]["raw"] and ob["row"]["e2_breakdown"]
    assert "ledger.jsonl" not in [p.name for p in tmp_path.iterdir()]
    assert all(p.read_bytes() == data for p, data in frozen.items())
    variant = subject.variant()
    verified = evidence._verified_source(
        subject.point, subject.verify_row, subject.case.sha256
    )
    evidence._case_origin(
        ctrl,
        ob,
        verified,
        subject.verify_row,
        variant,
        w.manifests.manifest_sha256(ctrl["effective_manifest"]),
        False,
    )
    if subject.calibration_rows:
        reviewed = host_inventory(hand["root"], authorized)
        # E1 reports the real available scores. F1 cannot rank a complete economic result without capital inputs.
        assert ob["row"]["metrics"]["capex_MUSD"] is None
        with pytest.raises(ValueError, match="tolerance differs"):
            evidence._external_native(
                reviewed, variant, verified, subject.verify_row, subject.search_id
            )
    if not subject.calibration_rows:
        with pytest.raises(ValueError, match="no measured calibration rows"):
            evidence._external_native(
                host_inventory(hand["root"], authorized),
                variant,
                verified,
                subject.verify_row,
                subject.search_id,
            )
    if choice == "both together":
        assert evidence._joint_inputs(subject.manifest, ob) == {
            "closure_order": ["both together"]
        }
    assert ob["accounting"]["observation_wall_s"] >= ob["accounting"]["d1_seconds"]
    assert (build.completion_observation is not None) == (
        choice.endswith("stages") or choice == "Peng-Robinson"
    )
    with pytest.raises(FileExistsError):
        w.observe_native(
            subject=subject,
            build=build,
            physical=physical,
            session=session,
            authority=authorized,
            workspace=tmp_path,
            timeouts=reference.TIMEOUTS,
            clock=world.clock,
            sleep=world.clock.sleep,
        )


@pytest.mark.parametrize(
    "choice,raw_code,stage",
    [
        ("RCY-2 first", 3, "column:RCY-2"),
        ("both together", 3, "observed:both"),
        ("RCY-2 first", 0, "close:RCY-2"),
        ("both together", 0, "observed:both"),
    ],
)
def test_real_protocol_stop_before_local_e1(
    tmp_path, monkeypatch, cs4_workbook, choice, raw_code, stage
):
    subject, build, physical, session, world, _ = make_setup(
        tmp_path, monkeypatch, cs4_workbook, choice
    )
    open_owned = st._Cases.Open

    def limited_close(cases, path):
        current = open_owned(cases, path)
        if Path(path).name == "candidate_open.hsc":
            world.recycle_results["RCY-2"] = raw_code
        return current

    monkeypatch.setattr(st._Cases, "Open", limited_close)
    authority = release(
        tmp_path,
        w.observation_intent(
            subject, build=build, physical=physical, timeouts=reference.TIMEOUTS
        ),
    )
    hand = w.observe_native(
        subject=subject,
        build=build,
        physical=physical,
        session=session,
        authority=authority,
        workspace=tmp_path,
        timeouts=reference.TIMEOUTS,
        clock=world.clock,
        sleep=world.clock.sleep,
    )
    root = hand["root"]
    ob = json.loads((root / "w9_observation.json").read_bytes())
    assert ob["procedural_stop"]["stage"] == stage and "row" not in ob
    assert ob["procedural_stop"]["disposition"] == "failed"
    if raw_code == 0:
        last = ob["origin"]["closure_trace"][-1]
        states = last["recycles"] if choice == "RCY-2 first" else last["recycle_state"]
        assert states["RCY-2"] == {"ignored": False, "code": 0}
    assert ob["accounting"]["total_e1_rows"] == 0 and ob["accounting"]["d1_blocks"] > 0
    checked = host_inventory(root, authority)
    verified = evidence._verified_source(
        subject.point, subject.verify_row, subject.case.sha256
    )
    outcome, values, source, reason, at_limit = evidence._external_native(
        checked, subject.variant(), verified, subject.verify_row, subject.search_id
    )
    assert outcome == "failed" and not values and not at_limit and stage in reason
    assert (
        source["binding"] == verified and source["accounting"]["observation_wall_s"] > 0
    )

    # A numerical assertion cannot upgrade or conceal this stop.
    def receipt():
        return evidence.record_assessment(
            evidence_dir=tmp_path,
            register=subject.register,
            variant_key=subject.variant_key,
            point=subject.point,
            verify_row=subject.verify_row,
            case_sha256=subject.case.sha256,
            attempt=1,
            outcome="feasible",
            values={"opex_MUSD_y": 123},
            source={"route": "HYSYS"},
            search_id=subject.search_id,
            trusted_sources=checked,
        )

    first = receipt()
    assert receipt() == first
    stored = json.loads(first.read_bytes())["assessment"]
    assert stored["outcome"] == "failed" and not any(
        v is not None for v in stored["values"].values()
    )
    if choice == "both together":
        ctrl = json.loads((root / "w9_controls.json").read_bytes())
        # A grouped trace with a second release cannot report the joint alternative.
        ob["solves"].append(dict(ob["solves"][-1]))
        p = put(root / "w9_observation.json", ob)
        ctrl["observation_sha256"] = p.sha256
        checked["controls_sha256"] = put(root / "w9_controls.json", ctrl).sha256
        with pytest.raises(ValueError):
            evidence._external_native(
                checked,
                subject.variant(),
                verified,
                subject.verify_row,
                subject.search_id,
            )
        with pytest.raises(ValueError, match="already|conflict|different|exists"):
            receipt()


def test_synthetic_economic_scope_generates_complete_nominal_e1(
    tmp_path, monkeypatch, cs4_workbook
):
    subject, *_ = make_setup(
        tmp_path,
        monkeypatch,
        cs4_workbook,
        "40 segments per bed",
        complete_economics=True,
    )
    assert len(subject.calibration_rows) == 40
    assert all(
        subject.verify_row["metrics"][k] is not None for k in evidence.OBJECTIVES
    )


def test_tray_copy_recost_uses_the_observed_nominal_file(
    tmp_path, monkeypatch, cs4_workbook
):
    # Keep the operands that E1 actually hashed for this reporting row.
    with patch.object(
        w.e1, "evaluator_inputs_sha256", wraps=w.e1.evaluator_inputs_sha256
    ) as producing_digest:
        subject, _, physical, session, world, plan = make_setup(
            tmp_path, monkeypatch, cs4_workbook, "0.7"
        )
    producing_digest.assert_called_once()
    inputs = dict(producing_digest.call_args.kwargs)
    nominal_engine_version = inputs.pop("engine_version")
    nominal_configuration = inputs.pop("engine_configuration_sha256")
    evaluator_inputs = evidence.tray_evaluator_inputs(**inputs)
    before = subject.case.path.read_bytes()
    held = world.releases
    authority = release(
        tmp_path, w.observation_intent(subject, timeouts=reference.TIMEOUTS)
    )
    hand = w.observe_verified_trays(
        subject=subject,
        plan=plan,
        session=session,
        workspace=tmp_path,
        timeouts=reference.TIMEOUTS,
        authority=authority,
        clock=world.clock,
        sleep=world.clock.sleep,
    )
    root = hand["root"]
    assert (
        world.releases == held
        and not session.case
        and subject.case.path.read_bytes() == before
    )
    checked = host_inventory(root, authority)
    costs = w.plan_from_manifest(
        subject.manifest,
        product=plan.gate_inputs.product.component,
        components=plan.gate_inputs.component_order,
        molecular_weights=plan.gate_inputs.molecular_weights,
        feeds=physical.feeds,
        credited_streams=physical.credited_streams,
    )
    receipt = evidence.assess_tray_efficiency(
        evidence_dir=tmp_path,
        register=subject.register,
        point=subject.point,
        verify_row=subject.verify_row,
        case_sha256=subject.case.sha256,
        settings=subject.settings,
        plan=costs,
        stage_readback=checked,
        evaluator_inputs=evaluator_inputs,
        search_id=subject.search_id,
    )
    data = json.loads(receipt.read_bytes())["assessment"]
    assert data["outcome"] == "feasible", data.get("reason")
    assert data["source"]["real_trays"] == 36
    assert data["source"]["model_version"] == nominal_engine_version
    assert data["source"]["pins"]["nominal_e2_configuration"] == nominal_configuration
    assert data["source"]["evaluator_inputs"] == evaluator_inputs
    (root / "verified_copy.hsc").write_bytes(b"unrelated")
    with pytest.raises(ValueError):
        w.inventory_observation(
            root,
            controls_sha256=checked["controls_sha256"],
            checkpoints={"nominal": subject.case.sha256},
            inventory=checked["inventory"],
        )


def test_unanswered_and_changed_sources_never_become_candidates(
    tmp_path, monkeypatch, cs4_workbook
):
    subject, build, physical, session, world, _ = make_setup(
        tmp_path, monkeypatch, cs4_workbook, "80 segments per bed"
    )
    for variant in evidence.scenario_variants(subject.register):
        if variant["entry_id"] in evidence._NATIVE_READERS or variant["route"] == "E2":
            continue
        other = replace(subject, variant_key=variant["key"])
        with pytest.raises(ValueError, match="no native W9 recipe"):
            w.observe_native(
                subject=other,
                build=build,
                physical=physical,
                session=session,
                authority=None,
                workspace=tmp_path,
                timeouts=reference.TIMEOUTS,
                clock=world.clock,
                sleep=world.clock.sleep,
            )

    def run(point, phys, authority):
        return w.observe_native(
            subject=point,
            build=build,
            physical=phys,
            session=session,
            authority=authority,
            workspace=tmp_path,
            timeouts=reference.TIMEOUTS,
            clock=world.clock,
            sleep=world.clock.sleep,
        )

    def permit(point, phys):
        return release(
            tmp_path,
            w.observation_intent(
                point, build=build, physical=phys, timeouts=reference.TIMEOUTS
            ),
        )

    original = permit(subject, physical)
    altered = replace(physical, reference_flows_kgmole_h={"H2_to_tol_fresh": 1.0})
    with pytest.raises(ValueError, match="independent W9 release"):
        run(subject, altered, original)
    stopped = run(subject, altered, permit(subject, altered))
    ob = pin(stopped["root"] / "w9_observation.json").read_json()
    assert (
        ob["procedural_stop"]["disposition"] == "incomplete"
        and "physical inputs differ" in ob["procedural_stop"]["reason"]
    )
    unrelated = replace(subject, case=pin(tmp_path / "nominal_candidate.hsc"))
    stopped = run(unrelated, physical, permit(unrelated, physical))
    ob = pin(stopped["root"] / "w9_observation.json").read_json()
    assert (
        ob["procedural_stop"]["disposition"] == "incomplete"
        and "candidate coordinates differ" in ob["procedural_stop"]["reason"]
    )
    subject.case.path.write_bytes(b"replaced after approval")
    with pytest.raises(ValueError, match="changed or empty"):
        run(subject, physical, original)
    assert session.case is None


def attempt_native(tmp_path, setup):
    subject, build, physical, session, world, _ = setup
    intent = w.observation_intent(
        subject, build=build, physical=physical, timeouts=reference.TIMEOUTS
    )
    authority = release(tmp_path, intent)
    hand = w.observe_native(
        subject=subject,
        build=build,
        physical=physical,
        session=session,
        authority=authority,
        workspace=tmp_path,
        timeouts=reference.TIMEOUTS,
        clock=world.clock,
        sleep=world.clock.sleep,
    )
    return hand["root"], authority


@pytest.mark.parametrize("choice", ["3.0 bar", "42 stages"])
def test_scoped_physical_observations_use_the_reopened_case(
    tmp_path, monkeypatch, cs4_workbook, choice
):
    setup = make_setup(
        tmp_path,
        monkeypatch,
        cs4_workbook,
        choice,
        scoped_costing=True,
    )
    subject, build, *_ = setup
    if choice == "42 stages":
        original, rebuilt = build.nominal_record.read_json(), build.record.read_json()
        assert rebuilt["run_name"] == original["run_name"] == "m1_cs4"
        assert rebuilt["run_id"] != original["run_id"]
        assert build.completed.path != build.nominal_completed.path
    root, _ = attempt_native(tmp_path, setup)
    observation = pin(root / "w9_observation.json").read_json()
    assert "row" in observation, observation.get("procedural_stop")
    checks = observation["physical_checks"]
    nominal = checks["nominal"]["raw"]
    returned = checks["reporting"]["raw"]
    for phase in ("nominal", "reporting"):
        pump = checks[phase]["topology"]["P-101AB Toluene Feed Pumps"]
        assert pump["ports"]["ProductStream"] == ["Toluene Feed"]
        assert pump["energy"] == ["Q-P-101AB"]
    for group in (
        "costing_stream_P_kPa",
        "costing_stream_T_C",
        "costing_top_stage_T_C",
    ):
        assert nominal[group] == subject.verify_row["raw"][group]
        assert returned[group] == observation["row"]["raw"][group]
    assert nominal["costing_stream_P_kPa"]["Liquid Feed"] == 280
    assert returned["costing_stream_P_kPa"]["Liquid Feed"] == (
        300 if choice == "3.0 bar" else 280
    )
    assert (
        observation["row"]["evaluator_inputs_sha256"]
        != subject.verify_row["evaluator_inputs_sha256"]
    )
    controls = pin(root / "w9_controls.json").read_json()
    effective_hash = w.manifests.manifest_sha256(controls["effective_manifest"])
    assert observation["row"]["manifest_sha256"] == effective_hash
    verified = evidence._verified_source(
        subject.point, subject.verify_row, subject.case.sha256
    )
    evidence._case_origin(
        controls,
        observation,
        verified,
        subject.verify_row,
        subject.variant(),
        effective_hash,
        False,
    )
    assert returned["costing_top_stage_T_C"] == {
        "T-101 Benzene Column/Main Tower": None
    }
    assert observation["row"]["metrics"]["capex_MUSD"] is None


@pytest.mark.parametrize(
    ("change", "stream_name"),
    [
        ("pump_port", "Toluene Feed"),
        ("pressure", "Benzene"),
        ("unknown_pressure", "Benzene"),
        ("pressure", "Liquid Feed"),
        ("unknown_pressure", "Liquid Feed"),
    ],
)
def test_rejected_scoped_costing_observation_preserves_its_evidence(
    tmp_path, monkeypatch, cs4_workbook, change, stream_name
):
    def change_case(data):
        if change == "pump_port":
            pump = data["geometry"]["P-101AB Toluene Feed Pumps"]
            assert pump["ports"]["ProductStream"] == ["Toluene Feed"]
            pump["ports"]["ProductStream"] = ["Preheated Feed"]
            pump["products"] = ["Preheated Feed"]
        else:
            stream = data["values"]["streams"][stream_name]
            stream["P_kPa"] = (
                None if change == "unknown_pressure" else stream["P_kPa"] + 17.0
            )

    setup = make_setup(
        tmp_path,
        monkeypatch,
        cs4_workbook,
        "3.0 bar",
        scoped_costing=True,
        nominal_case_edit=change_case,
    )
    subject = setup[0]
    root, authority = attempt_native(tmp_path, setup)
    observation = pin(root / "w9_observation.json").read_json()
    stop = observation["procedural_stop"]
    assert stop["stage"] == "read verified nominal reactor on its copy"
    assert stop["disposition"] == "incomplete"
    assert "row" not in observation
    assert (
        observation["accounting"]["total_e1_rows"]
        == observation["accounting"]["paid_search_rows"]
        == 0
    )
    logs = w._log_records(root / "observation.jsonl")
    assert any(r["event"] == "w9.stop" and r["data"] == stop for r in logs)
    if change == "pump_port":
        stored = subject.case.read_json()
        pressure = stored["specified"]["Toluene Feed"]["P_kPa"]
        assert (
            pressure
            == subject.verify_row["raw"]["costing_stream_P_kPa"]["Toluene Feed"]
        )
        assert (
            "P-101A/B outlet" in stop["reason"]
            and "Toluene Feed" in stop["reason"]
            and "Preheated Feed" in stop["reason"]
        )
    else:
        expected = subject.verify_row["raw"]["costing_stream_P_kPa"][stream_name]
        early_flash = stream_name == "Liquid Feed"
        if early_flash:
            assert expected == 280
            assert "2390 kPa inlet and registered drop" in stop["reason"]
        delta = None if change == "unknown_pressure" else 17.0
        measured = None if delta is None else expected + delta
        mismatches = [
            entry["data"] for entry in logs if entry["event"] == "w9.costing_mismatch"
        ]
        assert mismatches == [
            {
                "phase": "nominal",
                "stream": stream_name,
                "group": "stream_pressures_kPa"
                if early_flash
                else "costing_stream_P_kPa",
                "field": "Pressure",
                "expected": expected,
                "observed": measured,
                "unit": "kPa",
                "observed_minus_expected": delta,
                "expected_present": True,
                "observed_present": True,
                **(
                    {"observed_raw": st.SENTINEL}
                    if early_flash and delta is None
                    else {}
                ),
            }
        ]
        assert (
            f"{stream_name} Pressure expected {mismatches[0]['expected']} kPa"
            in stop["reason"]
        )
        if early_flash and delta is None:
            assert f"unknown (raw {st.SENTINEL})" in stop["reason"]
        assert (
            "observed unknown" if delta is None else f"observed {measured} kPa"
        ) in stop["reason"]
        assert (
            "observed minus expected unavailable"
            if delta is None
            else "observed minus expected +17 kPa"
        ) in stop["reason"]
    verified = evidence._verified_source(
        subject.point, subject.verify_row, subject.case.sha256
    )
    outcome, values, source, reason, _ = evidence._external_native(
        host_inventory(root, authority),
        subject.variant(),
        verified,
        subject.verify_row,
        subject.search_id,
    )
    assert outcome == "unassessed" and values == {}
    assert source["procedural_stop"] == stop and stop["reason"] in reason


def test_flash_pressures_keep_the_independent_drop_tolerance():
    # Both absolute readings lie inside their comparison bands. Their difference
    # still exceeds the registered drop band.
    pressures = {"inlet": 2390.0000022, "Liquid Feed": 279.9999998}
    assert d1.same_value(pressures["inlet"], 2390)
    assert d1.same_value(pressures["Liquid Feed"], 280)
    assert not d1.same_value(pressures["inlet"] - pressures["Liquid Feed"], 2110)
    journal = []
    run = SimpleNamespace(log=lambda event, record: journal.append((event, record)))
    with pytest.raises(ValueError, match="2390 kPa inlet and registered drop"):
        w._check_flash_pressures(
            run, "nominal", pressures, "inlet", ["Liquid Feed"], 2110
        )
    [(event, record)] = journal
    assert event == "w9.costing_mismatch"
    assert record["expected"] == pressures["inlet"] - 2110
    assert record["observed"] == pressures["Liquid Feed"]
    assert record["observed_minus_expected"] == record["observed"] - record["expected"]


def change_physical(data, kind):
    col = data["columns"]["T-101 Benzene Column"]
    if kind == "coordinate":
        data["specified"]["Heated Feed"]["T_C"] -= 7
    elif kind == "package":
        data["package"] = "Peng-Robinson"
    elif kind == "component_order":
        data["components"][:2] = reversed(data["components"][:2])
    elif kind == "attachment":
        data["state"]["R-101 Bed 2"]["ReactionSet"] = None
    elif kind == "flash_drop":
        data["state"]["V-103 Low-Pressure Phase Separator"]["VesselPressureDrop"] = 2110
    elif kind == "shifted_flash":
        vessel = data["geometry"]["V-103 Low-Pressure Phase Separator"]
        for name in (*vessel["feeds"], *vessel["products"]):
            data["values"]["streams"][name]["P_kPa"] += 10
    elif kind == "nominal_drop":
        data["state"]["V-103 Low-Pressure Phase Separator"]["VesselPressureDrop"] = 2090
    elif kind == "segments":
        for name in ("R-101 Bed 1", "R-101 Bed 2"):
            data["state"][name]["NumberOfSegments"] = 80
    elif kind == "mixer":
        data["geometry"]["R-101 Quench Mixer"]["feeds"].remove("Quench Gas")
    elif kind == "column_unconverged":
        data["column_converged"] = False
    elif kind == "wrong_nominal_trays":
        col.update(trays=42, feed_stages=["20__Main Tower"])
    elif kind == "wrong_paid_trays":
        col.update(trays=25, feed_stages=["12__Main Tower"])
    elif kind == "heater_detached":
        data["geometry"]["E-103 Tower Feed Heater"]["ports"]["ProductStream"] = []
    elif kind == "column_feed":
        data["geometry"]["T-101 Benzene Column"]["feeds"] = ["Liquid Feed"]
    elif kind == "duty":
        data["values"]["duties"]["Q-H-101"] += 100
    else:
        raise AssertionError(kind)


@pytest.mark.parametrize(
    ("choice", "phase", "kind"),
    [
        ("80 segments per bed", "reporting", "coordinate"),
        ("Peng-Robinson", "nominal", "package"),
        ("Peng-Robinson", "reporting", "component_order"),
        ("80 segments per bed", "closed_base", "attachment"),
        ("3.0 bar", "nominal", "nominal_drop"),
        ("3.0 bar", "nominal", "shifted_flash"),
        ("3.0 bar", "reporting", "flash_drop"),
        ("3.0 bar", "closed_base", "shifted_flash"),
        ("80 segments per bed", "nominal", "segments"),
        ("80 segments per bed", "reporting", "mixer"),
        ("80 segments per bed", "reporting", "column_unconverged"),
        ("42 stages", "nominal", "wrong_nominal_trays"),
        ("42 stages", "closed_base", "wrong_paid_trays"),
        ("42 stages", "reporting", "heater_detached"),
        ("42 stages", "reporting", "column_feed"),
        ("80 segments per bed", "reporting", "duty"),
    ],
)
def test_physical_claim_requires_the_measured_saved_state(
    tmp_path, monkeypatch, cs4_workbook, choice, phase, kind
):
    subject, build, phys, session, world, plan = make_setup(
        tmp_path,
        monkeypatch,
        cs4_workbook,
        choice,
        nominal_case_edit=(lambda data: change_physical(data, kind))
        if phase == "nominal"
        else None,
    )
    if phase != "nominal":
        save = st._Case.SaveAs

        def changed(case, path):
            save(case, path)
            target = Path(path)
            if (
                phase == "closed_base"
                and target.name == "scenario_base.hsc"
                or phase == "reporting"
                and target.parent.name == w.e1.VERIFIED_DIR
            ):
                data = pin(target).read_json()
                change_physical(data, kind)
                put(target, data)

        monkeypatch.setattr(st._Case, "SaveAs", changed)
    root, authority = attempt_native(
        tmp_path, (subject, build, phys, session, world, plan)
    )
    observed = pin(root / "w9_observation.json").read_json()
    assert observed["procedural_stop"]["disposition"] in {"failed", "incomplete"}
    assert "row" not in observed and "effective_process_sha256" not in observed
    counts = observed["accounting"]
    assert counts["total_e1_rows"] == (3 if phase == "reporting" else 0)
    if phase == "nominal" and kind == "shifted_flash":
        assert not counts["e1_starts"]
        assert "open isolated D0 output" not in {b["block"] for b in observed["blocks"]}
    checked = host_inventory(root, authority)
    assert ("reporting" in checked["checkpoints"]) == (phase == "reporting")


def test_unrelated_fork_d0_cannot_spend_a_native_prepare(
    tmp_path, monkeypatch, cs4_workbook
):
    subject, build, _, session, world, _ = make_setup(
        tmp_path, monkeypatch, cs4_workbook, "42 stages"
    )
    original = build.nominal_record.read_json()
    foreign = put(tmp_path / "other-fork.hsc", {"inventory": "other"})
    original["inputs"]["hashes"]["case"] = foreign.sha256
    from tests.optim import test_completion_run as completion

    source = w.ForkSource(
        foreign,
        *(pin(completion.FIXTURES / name) for name in completion.IR_FILES),
        put(tmp_path / "foreign-d0.json", original),
        build.nominal_design_basis,
        build.utilities,
    )
    before = len(world.accesses)
    with pytest.raises(ValueError, match="original D1 base"):
        w.prepare_completion(
            subject=subject,
            source=source,
            session=session,
            authority=None,
            workspace=tmp_path,
            timeouts=completion.timeouts(),
            clock=world.clock,
        )
    assert len(world.accesses) == before


@pytest.mark.parametrize("entry", ["completion_intent", "prepare_completion"])
def test_separate_d0_rejects_a_foreign_nominal_design_basis_before_charge(
    tmp_path, monkeypatch, cs4_workbook, entry
):
    from tests.optim import standin_fork_build as fork
    from tests.optim import test_completion_run as completion

    subject, build, *_ = make_setup(tmp_path, monkeypatch, cs4_workbook, "42 stages")
    # The source may spell out optional defaults that D1's parsed model already contains.
    basis = w.parse_design_basis(build.nominal_design_basis).model_dump(mode="json")
    source = w.ForkSource(
        pin(tmp_path / "unsolved_fork_original.hsc"),
        *(pin(completion.FIXTURES / name) for name in completion.IR_FILES),
        build.nominal_record,
        basis,
        build.utilities,
    )
    limits = completion.timeouts()
    intent = w.completion_intent(subject, source, limits)
    basis["components"]["required"].append("Nitrogen")
    basis["components"]["feeds"].append("Nitrogen")
    # Even an authority with matching input bytes cannot make this the subject's design basis.
    intent["basis"] = w._sha(basis)
    authority = release(tmp_path, intent)
    session, world = fork.standin_session(opened=False)
    with pytest.raises(ValueError, match="design basis"):
        if entry == "completion_intent":
            w.completion_intent(subject, source, limits)
        else:
            w.prepare_completion(
                subject=subject,
                source=source,
                session=session,
                authority=authority,
                workspace=tmp_path,
                timeouts=limits,
                clock=world.clock,
            )
    assert not world.opened and not world.saved
    assert not (tmp_path / authority.read_json()["attempt_id"]).exists()


def test_borrowed_host_rejects_an_unknown_process_and_quarantines_failed_activation(
    tmp_path, monkeypatch, cs4_workbook
):
    _, _, _, session, world, _ = make_setup(tmp_path, monkeypatch, cs4_workbook, "0.7")
    original = session.own_started
    for wrong in (None, original + 1):
        session.own_started = wrong
        with pytest.raises(ValueError, match="PID and start"):
            w._IsolatedSession(session, tmp_path, lambda *_: None)
    session.own_started = original
    with monkeypatch.context() as mask:
        mask.setitem(world.table.threads, session.own_pid + 1, 2)
        with pytest.raises(ValueError, match="PID and start"):
            w._IsolatedSession(session, tmp_path, lambda *_: None)
    borrowed = w._IsolatedSession(session, tmp_path, lambda *_: None)
    source = pin(tmp_path / "nominal_candidate.hsc")
    borrowed.allow(source.path, source.sha256)

    def fail(case):
        raise st.StandinComError("lost reply to Activate")

    monkeypatch.setattr(st._Case, "Activate", fail)
    with pytest.raises(st.StandinComError):
        borrowed.open(source.path)
    assert session.case is None and not world.closed
    with pytest.raises(ValueError, match="quarantined"):
        w._IsolatedSession(session, tmp_path, lambda *_: None)
    with pytest.raises(ValueError, match="uncertain host"):
        borrowed.open(source.path)
    # A different wrapper cannot recover a quarantined PID and birth token.
    replacement = SimpleNamespace(
        app=session.app,
        case=None,
        own_pid=session.own_pid,
        own_started=original,
        processes=session.processes,
        open_timeout_s=session.open_timeout_s,
    )
    with pytest.raises(ValueError, match="quarantined"):
        w._IsolatedSession(replacement, tmp_path, lambda *_: None)


def test_out_of_range_deadline_is_rejected_by_the_release(
    tmp_path, monkeypatch, cs4_workbook
):
    subject, *_ = make_setup(tmp_path, monkeypatch, cs4_workbook, "0.7")
    with pytest.raises(ValueError, match="timer"):
        w.observation_intent(
            subject,
            timeouts=replace(reference.TIMEOUTS, read_s=2 * w.threading.TIMEOUT_MAX),
        )


@pytest.mark.parametrize("raw", [0, -1])
def test_inconsistent_outer_clock_keeps_subtotal_and_unknown_wall(raw):
    assert w._wall_read(raw, [0.8, 0.0]) is None
    assert w._wall_read(0.8, [0.8, 0.0]) == 0.8


@pytest.mark.parametrize(
    ("damage", "token"),
    [
        ("com", None),
        ("timeout", None),
        ("malformed", True),
        ("malformed", 1.5),
        ("early", None),
    ],
)
def test_ordered_closure_requires_each_integral_plateau_and_keeps_stopped_work(
    tmp_path, monkeypatch, cs4_workbook, damage, token
):
    setup = make_setup(tmp_path, monkeypatch, cs4_workbook, "RCY-2 first")
    _, _, _, _, world, _ = setup
    original = w._execute_d1_block

    def inject(run, block):
        if block.name == "close:RCY-2" and damage in {"com", "timeout"}:
            with w._block(run, block.name, run.timeouts.release_s):
                world.clock.sleep(0.4)
                if damage == "timeout":
                    raise w.e1.SessionTimeout("bounded closure timeout")
                raise st.StandinComError("closure write E_FAIL")
        original(run, block)
        if block.name == "close:RCY-2":
            if damage == "early":
                world.state["RCY-1"]["IsIgnored"] = False
            elif damage == "malformed":
                world.recycle_results["RCY-2"] = token

    monkeypatch.setattr(w, "_execute_d1_block", inject)
    root, authority = attempt_native(tmp_path, setup)
    ob = pin(root / "w9_observation.json").read_json()
    stop = ob["procedural_stop"]
    assert stop["stage"] == "close:RCY-2" and "row" not in ob
    assert stop["disposition"] == ("incomplete" if damage == "malformed" else "failed")
    assert ob["accounting"]["total_e1_rows"] == 0 and ob["accounting"]["d1_seconds"] > 0
    assert set(host_inventory(root, authority)["checkpoints"]) == {"open"}


@pytest.mark.parametrize(
    ("phase", "opens", "count"), [("e1_base", 2, 1), ("e1_verify", 3, 3)]
)
def test_failed_real_e1_row_is_paid_and_never_claims_a_saved_scientific_result(
    tmp_path, monkeypatch, cs4_workbook, phase, opens, count
):
    setup = make_setup(tmp_path, monkeypatch, cs4_workbook, "80 segments per bed")
    _, _, _, _, world, _ = setup
    original = st._Cases.Open
    n = 0

    def damaged(cases, path):
        nonlocal n
        result = original(cases, path)
        if Path(path).name == "scenario_base.hsc":
            n += 1
            if n >= opens:
                world.values["streams"]["Benzene Product"]["flows"]["Benzene"] = 0.0
        return result

    monkeypatch.setattr(st._Cases, "Open", damaged)
    root, authority = attempt_native(tmp_path, setup)
    ob = pin(root / "w9_observation.json").read_json()
    assert ob["procedural_stop"]["stage"] == phase, ob["procedural_stop"]
    assert ob["procedural_stop"]["disposition"] == "failed" and "row" not in ob, ob[
        "procedural_stop"
    ]
    rows = ob["accounting"]["rows"]
    assert len(rows) == count and rows[-1]["gate_status"] == "failed"
    assert ob["accounting"]["paid_search_rows"] == min(2, count)
    assert set(host_inventory(root, authority)["checkpoints"]) == {
        "open",
        "closed_base",
    }


@pytest.mark.parametrize("absent", ["w9_terminal.json", "w9_controls.json"])
def test_terminal_receipt_repair_only_publishes_the_existing_work(
    tmp_path, monkeypatch, cs4_workbook, absent
):
    setup = make_setup(tmp_path, monkeypatch, cs4_workbook, "80 segments per bed")
    subject, build, phys, session, world, _ = setup
    authority = release(
        tmp_path,
        w.observation_intent(
            subject, build=build, physical=phys, timeouts=reference.TIMEOUTS
        ),
    )
    root = tmp_path / authority.read_json()["attempt_id"]
    writer = w._write_once

    def full(path, bytes_):
        if path.name == absent:
            raise OSError("stand-in disk full")
        writer(path, bytes_)

    monkeypatch.setattr(w, "_write_once", full)
    with pytest.raises(OSError, match="disk full"):
        w.observe_native(
            subject=subject,
            build=build,
            physical=phys,
            session=session,
            authority=authority,
            workspace=tmp_path,
            timeouts=reference.TIMEOUTS,
            clock=world.clock,
            sleep=world.clock.sleep,
        )
    native_calls = len(world.accesses)
    ledger = pin(root / "isolated_search" / w.e1.LEDGER_NAME)
    log = pin(root / "observation.jsonl")
    if absent == "w9_terminal.json":
        partial = w.inspect_incomplete_attempt(
            root,
            authority=authority,
            attempt_sha256=pin(root / "w9_attempt.json").sha256,
            log_sha256=log.sha256,
            ledger_sha256=ledger.sha256,
        )
        assert partial["d1_blocks"] > 10 and partial["d1_seconds"] > 0
        assert (
            partial["disposition"] == "incomplete"
            and partial["observation_wall_s"] is None
        )
        assert partial["paid_search_rows"] == 2 and partial["total_e1_rows"] == 3
    else:
        monkeypatch.setattr(w, "_write_once", writer)
        terminal = pin(root / "w9_terminal.json")
        for _ in range(2):
            w.repair_publication(root, terminal_sha256=terminal.sha256)
        assert (
            host_inventory(root, authority)["inventory"]["files"]["observation.jsonl"]
            == log.sha256
        )
    assert len(world.accesses) == native_calls
    with pytest.raises(FileExistsError):
        w.observe_native(
            subject=subject,
            build=build,
            physical=phys,
            session=session,
            authority=authority,
            workspace=tmp_path,
            timeouts=reference.TIMEOUTS,
            clock=world.clock,
            sleep=world.clock.sleep,
        )


def test_independent_release_and_all_checkpoints_are_required_for_first_inventory(
    tmp_path, monkeypatch, cs4_workbook
):
    setup = make_setup(tmp_path, monkeypatch, cs4_workbook, "80 segments per bed")
    root, authority = attempt_native(tmp_path, setup)
    trusted = host_inventory(root, authority)
    for key in ("authority_sha256", "intent_sha256", "observation_sha256"):
        damaged = {**trusted, "inventory": {**trusted["inventory"], key: "1" * 64}}
        with pytest.raises(ValueError):
            w.inventory_observation(**damaged)
    incomplete = {**trusted["inventory"]["files"]}
    incomplete.pop("observation.jsonl")
    with pytest.raises(ValueError, match="inventory"):
        w.inventory_observation(
            **{**trusted, "inventory": {**trusted["inventory"], "files": incomplete}}
        )
    moved = tmp_path / "copied_controls_only"
    moved.mkdir()
    for name in ("w9_observation.json", "w9_controls.json"):
        (moved / name).write_bytes((root / name).read_bytes())
    with pytest.raises(ValueError):
        w.inventory_observation(**{**trusted, "root": moved})


def test_column_used_by_the_paid_e2_cannot_be_repaired_only_in_the_saved_case(
    tmp_path, monkeypatch, cs4_workbook
):
    setup = make_setup(tmp_path, monkeypatch, cs4_workbook, "42 stages")
    world = setup[4]
    price = w._ObservedEvaluator._run_engine

    def substituted(ev, raw):
        if ev.ledger.folder.name == "isolated_search" and len(ev.ledger.rows) == 1:
            col = world.columns["T-101 Benzene Column"]
            count, stages = col["trays"], col["feed_stages"]
            col.update(trays=25, feed_stages=["12__Main Tower"])
            try:
                return price(ev, raw)
            finally:
                col.update(trays=count, feed_stages=stages)
        return price(ev, raw)

    monkeypatch.setattr(w._ObservedEvaluator, "_run_engine", substituted)
    root, authority = attempt_native(tmp_path, setup)
    ob = pin(root / "w9_observation.json").read_json()
    assert ob["procedural_stop"]["stage"] == "e1_candidate"
    assert "observed stage count" in ob["procedural_stop"]["reason"] and "row" not in ob
    assert ob["accounting"]["total_e1_rows"] == 1
    assert len(ob["accounting"]["e1_starts"]) == 2
    assert "reporting" not in host_inventory(root, authority)["checkpoints"]


def test_interrupted_separate_d0_keeps_its_initial_authority_and_elapsed_work(
    tmp_path, monkeypatch, cs4_workbook
):
    subject, build, *_ = make_setup(tmp_path, monkeypatch, cs4_workbook, "42 stages")
    from tests.optim import standin_fork_build as fork
    from tests.optim import test_completion_run as completion

    source = w.ForkSource(
        pin(tmp_path / "unsolved_fork_original.hsc"),
        *(pin(completion.FIXTURES / name) for name in completion.IR_FILES),
        build.nominal_record,
        build.nominal_design_basis,
        build.utilities,
    )
    limits = completion.timeouts()
    authority = release(tmp_path, w.completion_intent(subject, source, limits))
    d0_session, world = fork.standin_session(opened=False, save_writes=False)
    monkeypatch.setattr(w.completion_run, "_clock", world.clock)
    monkeypatch.setattr(w.completion_run, "_pause", world.clock.sleep)
    with pytest.raises(Exception, match="saved|save|stopped|file"):
        w.prepare_completion(
            subject=subject,
            source=source,
            session=d0_session,
            authority=authority,
            workspace=tmp_path,
            timeouts=limits,
            clock=world.clock,
        )
    root = tmp_path / authority.read_json()["attempt_id"]
    receipt = pin(root / "completion_failure.json").read_json()
    assert receipt["authority_sha256"] == authority.sha256 and receipt["wall_s"] >= 0
    assert receipt["log_sha256"] == pin(root / "d0_observation.jsonl").sha256
    assert not (root / "completion_observation.json").exists()
    work = w.inspect_incomplete_attempt(
        root,
        authority=authority,
        attempt_sha256=pin(root / "w9_attempt.json").sha256,
        log_sha256=receipt["log_sha256"],
        ledger_sha256=None,
    )
    assert work["total_e1_rows"] == 0 and work["disposition"] == "incomplete"


@pytest.mark.parametrize("invalid", [0.0, -1.0])
def test_inconsistent_total_duration_preserves_the_real_work(
    tmp_path, monkeypatch, cs4_workbook, invalid
):
    setup = make_setup(tmp_path, monkeypatch, cs4_workbook, "80 segments per bed")
    account = w._account_native

    def ended(folder, ctrl, ob, run, _wall):
        account(folder, ctrl, ob, run, invalid)

    monkeypatch.setattr(w, "_account_native", ended)
    root, authority = attempt_native(tmp_path, setup)
    ob = pin(root / "w9_observation.json").read_json()
    assert ob["accounting"]["clock_observation_s"] == invalid
    assert ob["accounting"]["observation_wall_s"] is None
    assert (
        ob["accounting"]["d1_seconds"] >= 0.8
        and ob["accounting"]["paid_search_rows"] == 2
    )
    assert (
        host_inventory(root, authority)["inventory"]["files"]["observation.jsonl"]
        == ob["run_log_sha256"]
    )


def test_interrupted_cold_save_keeps_actual_file_without_promoting_it(
    tmp_path, monkeypatch, cs4_workbook
):
    setup = make_setup(tmp_path, monkeypatch, cs4_workbook, "80 segments per bed")
    world = setup[4]
    solve = w._ObservedEvaluator._solve_phase
    measured = []

    wait = w._ObservedEvaluator._wait_flags

    def timed_wait(ev):
        world.clock.sleep(0.2)
        return wait(ev)

    def timed_solve(ev, *args):
        outcome, seconds = solve(ev, *args)
        measured.append(seconds)
        return outcome, seconds

    monkeypatch.setattr(w._ObservedEvaluator, "_wait_flags", timed_wait)
    monkeypatch.setattr(w._ObservedEvaluator, "_solve_phase", timed_solve)
    save = st._Case.SaveAs

    def interrupted(case, path):
        save(case, path)
        if Path(path).parent.name == w.e1.VERIFIED_DIR:
            raise st.StandinComError("lost reply after writing the reporting file")

    monkeypatch.setattr(st._Case, "SaveAs", interrupted)
    root, authority = attempt_native(tmp_path, setup)
    ob = pin(root / "w9_observation.json").read_json()
    host = host_inventory(root, authority)
    assert ob["procedural_stop"]["stage"] == "e1_verify" and "row" not in ob
    assert (
        ob["accounting"]["total_e1_rows"] == 2
        and len(ob["accounting"]["e1_starts"]) == 3
    )
    rows = w._log_records(root / "isolated_search" / w.e1.LEDGER_NAME)
    assert measured == pytest.approx([0.2, 0.2, 0.2])
    assert w._spent_e1(rows) == pytest.approx(0.4)
    assert ob["accounting"]["e1_solve_s"] is None
    assert ob["accounting"]["observation_wall_s"] == pytest.approx(4.1)
    assert any(
        name.startswith("isolated_search/verified/")
        for name in host["inventory"]["files"]
    )
    assert "reporting" not in host["checkpoints"]

    terminal = root / "w9_terminal.json"
    terminal.rename(root / "simulated_lost_terminal")
    partial = w.inspect_incomplete_attempt(
        root,
        authority=authority,
        attempt_sha256=pin(root / "w9_attempt.json").sha256,
        log_sha256=ob["run_log_sha256"],
        ledger_sha256=host["inventory"]["files"][f"isolated_search/{w.e1.LEDGER_NAME}"],
    )
    assert partial["e1_starts"] == ob["accounting"]["e1_starts"]
    assert partial["total_e1_rows"] == 2 and partial["e1_solve_s"] is None


def test_served_e1_end_keeps_complete_solve_time_without_an_extra_ledger_row():
    row = {
        "eval_id": 7,
        "origin": "base",
        "gate": {"status": "ok"},
        "n_solves": 1,
        "solve_s": 0.2,
    }
    log = [
        {"event": "w9.e1.start", "data": {"stage": "e1_base", "origin": "base"}},
        {
            "event": "w9.e1.end",
            "data": {"stage": "e1_base", "eval_id": 7, "served": False},
        },
        {"event": "w9.e1.start", "data": {"stage": "e1_candidate", "origin": "init"}},
        {
            "event": "w9.e1.end",
            "data": {"stage": "e1_candidate", "eval_id": 7, "served": True},
        },
    ]
    assert w._paid_work(log, [row])["e1_solve_s"] == pytest.approx(0.2)
    assert w._paid_work(log[:-1], [row])["e1_solve_s"] is None


def test_paid_solve_time_uses_each_attempt_or_stays_unknown():
    assert (
        w._spent_e1([{"n_solves": 2, "solve_s": 1.5}, {"n_solves": 1, "solve_s": 1}])
        == 4.0
    )
    assert w._spent_e1([{"n_solves": 0, "solve_s": None}]) == 0
    for entry in (
        {"n_solves": 2, "solve_s": None},
        {"n_solves": True, "solve_s": 1},
        {"n_solves": 1, "solve_s": -1},
    ):
        assert w._spent_e1([entry]) is None


def test_same_search_cannot_open_another_base_or_claim_the_nominal_ledger(
    tmp_path, monkeypatch, cs4_workbook
):
    subject, build, physical, session, world, _ = make_setup(
        tmp_path, monkeypatch, cs4_workbook, "both together"
    )
    authority = release(
        tmp_path,
        w.observation_intent(
            subject, build=build, physical=physical, timeouts=reference.TIMEOUTS
        ),
    )
    hand = w.observe_native(
        subject=subject,
        build=build,
        physical=physical,
        session=session,
        authority=authority,
        workspace=tmp_path,
        timeouts=reference.TIMEOUTS,
        clock=world.clock,
        sleep=world.clock.sleep,
    )
    root = hand["root"]
    data = json.loads((root / "w9_observation.json").read_bytes())
    control = json.loads((root / "w9_controls.json").read_bytes())
    points = {
        "open": pin(root / "candidate_open.hsc").sha256,
        "closed_base": pin(root / "scenario_base.hsc").sha256,
        "reporting": pin(
            root / "isolated_search" / "verified" / f"{data['row']['verifies']}.hsc"
        ).sha256,
    }
    independent = host_inventory(root, authority)
    assert independent["checkpoints"] == points
    verified = evidence._verified_source(
        subject.point, subject.verify_row, subject.case.sha256
    )
    data["origin"]["reporting_open"]["sha256"] = subject.case.sha256
    control["origin_sha256"] = w._sha(data["origin"])
    with pytest.raises(ValueError, match="reopen the isolated base"):
        evidence._case_origin(
            control,
            data,
            verified,
            subject.verify_row,
            subject.variant(),
            subject.verify_row["manifest_sha256"],
            False,
        )
    (root / "isolated_search" / w.e1.LEDGER_NAME).write_bytes(
        (tmp_path / "nominal_e1" / w.e1.LEDGER_NAME).read_bytes()
    )
    with pytest.raises(ValueError, match="changed"):
        w.inventory_observation(
            root,
            controls_sha256=pin(root / "w9_controls.json").sha256,
            checkpoints=points,
            inventory=independent["inventory"],
        )


def test_full_study_native_prices_only_the_final_ladder_attempt(
    tmp_path, monkeypatch, cs4_workbook
):
    setup = make_setup(
        tmp_path,
        monkeypatch,
        cs4_workbook,
        "3.0 bar",
        scoped_costing=True,
        full_study=True,
        native_study_controls=True,
    )
    subject = setup[0]
    original = w._ObservedEvaluator._run_point
    attempts = []

    def fail_first_candidate(ev, x, *args, **kwargs):
        current = original(ev, x, *args, **kwargs)
        if ev.ledger.folder.name == "isolated_search" and len(ev.ledger.rows) == 1:
            if not attempts:
                attempts.append("failed")
                return replace(
                    current,
                    record={
                        **current.record,
                        "status": "failed",
                        "failure_label": "recycle_unconverged",
                    },
                    s=None,
                )
            if x == ev._base_x:
                # A restore has its own scale. It must never reach the observer or the price.
                attempts.append("restore")
                return replace(current, s=7, raw={"costing_scale_factor": 7})
            attempts.append("cure")
        return current

    monkeypatch.setattr(w._ObservedEvaluator, "_run_point", fail_first_candidate)
    # Inspect the private costing path against an inert, nine-control stand-in.
    # The public protocol eligibility check is exercised separately below.
    monkeypatch.setattr(w, "_require_native_recipe", lambda _: None)
    root, authority = attempt_native(tmp_path, setup)
    ob = pin(root / "w9_observation.json").read_json()
    assert "row" in ob, ob.get("procedural_stop")
    assert attempts == ["failed", "restore", "cure"]
    rows = [
        json.loads(line)
        for line in (root / "isolated_search" / w.e1.LEDGER_NAME)
        .read_bytes()
        .splitlines()
    ]
    controls = pin(root / "w9_controls.json").read_json()
    for stage, row in zip(("e1_base", "e1_candidate", "e1_verify"), rows, strict=True):
        state = ob["physical_checks"]["cost_" + stage]
        assert state["costing_point"] == row["e2_breakdown"]["costing_point"]
        assert state["costing_point"]["search_id"] == controls["isolated_search_id"]
        assert state["scale_factor"] == row["scale_factor"] == pytest.approx(2)
        assert w._same_reading(state["raw"], row["raw"])
        assert evidence._same_costing_reads(state["raw"], row["raw"])
    assert len({r["e2_breakdown"]["costing_point"]["attempt_id"] for r in rows}) == 3
    v = evidence._verified_source(
        subject.point, subject.verify_row, subject.case.sha256
    )
    evidence._observe_physics(controls, ob, subject.verify_row, rows, subject.variant())
    with pytest.raises(ValueError, match="pending Run 2a qualification"):
        evidence._external_native(
            host_inventory(root, authority),
            subject.variant(),
            v,
            subject.verify_row,
            subject.search_id,
        )
    wrong = w.deepcopy(ob)
    for checks in (wrong["physical_checks"], wrong["origin"]["physical_checks"]):
        checks["cost_e1_candidate"]["costing_point"]["attempt_id"] = rows[0][
            "e2_breakdown"
        ]["costing_point"]["attempt_id"]
    with pytest.raises(ValueError, match="producing attempt"):
        evidence._observe_physics(
            controls, wrong, subject.verify_row, rows, subject.variant()
        )


@pytest.mark.parametrize("change", ["scale", "attempt_port"])
def test_full_study_native_refuses_a_crossed_costing_point(
    tmp_path, monkeypatch, cs4_workbook, change
):
    def change_case(data):
        if change == "attempt_port":
            data["geometry"]["V-101 Toluene Storage Drum"]["ports"]["VapourProduct"] = [
                "Flash Gas"
            ]

    setup = make_setup(
        tmp_path,
        monkeypatch,
        cs4_workbook,
        "3.0 bar",
        scoped_costing=True,
        full_study=True,
        native_study_controls=True,
        nominal_case_edit=change_case,
    )
    if change == "scale":
        original = w._ObservedEvaluator._run_engine

        def crossed(ev, raw, *, scale_factor=None, cost_point=None):
            if ev.ledger.folder.name == "isolated_search":
                scale_factor *= 2
            return original(ev, raw, scale_factor=scale_factor, cost_point=cost_point)

        monkeypatch.setattr(w._ObservedEvaluator, "_run_engine", crossed)
    monkeypatch.setattr(w, "_require_native_recipe", lambda _: None)
    root, _ = attempt_native(tmp_path, setup)
    ob = pin(root / "w9_observation.json").read_json()
    assert "row" not in ob
    reason = ob["procedural_stop"]["reason"]
    assert "scale" in reason if change == "scale" else "VapourProduct" in reason


@pytest.mark.parametrize("nine", [False, True])
def test_public_native_full_study_checks_the_nine_controls_and_waits_for_qualification(
    tmp_path, monkeypatch, cs4_workbook, nine
):
    subject, build, physical, session, _, _ = make_setup(
        tmp_path,
        monkeypatch,
        cs4_workbook,
        "3.0 bar",
        scoped_costing=True,
        full_study=True,
        native_study_controls=nine,
    )
    monkeypatch.setattr(
        session, "open", lambda *args: pytest.fail("unqualified native case opened")
    )
    with pytest.raises(ValueError, match="pending Run 2a qualification") as stopped:
        w.observe_native(
            subject=subject,
            build=build,
            physical=physical,
            session=session,
            authority=None,
            workspace=tmp_path,
            timeouts=reference.TIMEOUTS,
        )
    assert ("exactly its nine continuous controls" in str(stopped.value)) != nine
    assert not list(tmp_path.rglob("w9_observation.json"))


@pytest.mark.parametrize("top, target", [(255, 285), (250, 280)])
def test_w9_observer_and_independent_replay_check_the_specific_moved_or_restored_target(
    tmp_path, monkeypatch, cs4_workbook, top, target
):
    setup = make_setup(
        tmp_path,
        monkeypatch,
        cs4_workbook,
        "3.0 bar",
        scoped_costing=True,
        full_study=True,
        native_study_controls=True,
        native_study_top=top,
    )
    subject = setup[0]
    # Only the inert plant runs here. W9's public qualification hold is tested separately.
    monkeypatch.setattr(w, "_require_native_recipe", lambda _: None)
    root, _ = attempt_native(tmp_path, setup)
    ob = pin(root / "w9_observation.json").read_json()
    assert "row" in ob, ob.get("procedural_stop")
    ctrl = pin(root / "w9_controls.json").read_json()
    rows = [
        json.loads(line)
        for line in (root / "isolated_search" / w.e1.LEDGER_NAME)
        .read_bytes()
        .splitlines()
    ]
    nominal = ob["physical_checks"]["nominal"]
    assert len(nominal["x"]) == 9 and nominal["x"]["T101_P"] == top
    assert nominal["stream_pressures_kPa"] == {
        "Separator Liquid": 2390,
        "Liquid Feed": target,
        "Flash Gas": target,
    }
    assert nominal["drop_kPa"] == 2390 - target
    assert (
        ob["physical_checks"]["reporting"]["stream_pressures_kPa"]["Flash Gas"] == 300
    )
    evidence._observe_physics(ctrl, ob, subject.verify_row, rows, subject.variant())
    for name in ("T101_P", "quench"):
        crossed = w.deepcopy(ob)
        for checks in (
            crossed["physical_checks"],
            crossed["origin"]["physical_checks"],
        ):
            value = checks["nominal"]["x"][name]
            checks["nominal"]["x"][name] = math.nextafter(value, math.inf)
        with pytest.raises(ValueError, match=f"{name} setting differs"):
            evidence._observe_physics(
                ctrl, crossed, subject.verify_row, rows, subject.variant()
            )
    wrong = 280 if top == 255 else 285
    for checks in (ob["physical_checks"], ob["origin"]["physical_checks"]):
        checks["nominal"]["stream_pressures_kPa"].update(
            {"Liquid Feed": wrong, "Flash Gas": wrong}
        )
        checks["nominal"]["drop_kPa"] = 2390 - wrong
    with pytest.raises(ValueError, match="full-study flash"):
        evidence._observe_physics(ctrl, ob, subject.verify_row, rows, subject.variant())
    # A fresh wrong plant read is rejected in the producing observer as well.
    path = tmp_path / "altered_nominal.hsc"
    source = subject.case.read_json()
    source["state"]["V-103 Low-Pressure Phase Separator"]["VesselPressureDrop"] = (
        2390 - wrong
    )
    for name in ("Liquid Feed", "Flash Gas"):
        source["values"]["streams"][name]["P_kPa"] = wrong
    altered = replace(subject, case=put(path, source))
    stopped, _ = attempt_native(tmp_path, (altered, *setup[1:]))
    result = pin(stopped / "w9_observation.json").read_json()
    assert (
        "row" not in result
        and "full-study flash" in result["procedural_stop"]["reason"]
    )
