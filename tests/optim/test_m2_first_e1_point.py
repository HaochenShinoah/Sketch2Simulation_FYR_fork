"""Guarded stand-ins for the one-point Run 6 capability and ordinary E1 calls."""

from __future__ import annotations

import hashlib
import json
import math
import subprocess
from dataclasses import dataclass, replace
from pathlib import Path
from types import SimpleNamespace

import pytest

from sketch2sim.optim import evaluator as e1
from sketch2sim.optim import m2_first_e1_point as fixed
from sketch2sim.optim import m2_run6_evidence as r6
from sketch2sim.optim import monitor, recovery, variables
from sketch2sim.optim import specification as sp
from sketch2sim.optim.m2_invocation import MissingSource
from sketch2sim.optim.run_folder import RunFolder

from . import fake_hysys as fake
from . import test_evaluator as plant
from .fake_hysys import no_real_hysys  # noqa: F401 - denies native process and COM access
from .test_variables import V101_ITEM

BASE_ID = "cs4-first-e1-only-75eb98ad-1562-4dc9-83a1-3496f62d1f49"
OTHER_ID = "cs4-first-e1-only-d3671912-55ca-4923-a244-f1ea1dcf400a"
PURGE = "TEE_FROM_V-102_OVERHEAD"
QUENCH = "TEE_FROM_C-101A/B"


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def refuse(*args, **kwargs):
        pytest.fail("a fixed-point test attempted to start a process")

    monkeypatch.setattr(subprocess, "Popen", refuse)


@dataclass(frozen=True)
class MeasuredD0:
    streams: dict
    energy_streams: dict
    record: dict

    def operation_of(self, uid):
        return {PURGE: ("Tee from V-102 (overhead)",), QUENCH: ("Tee from C-101AB",)}[
            uid
        ]


@dataclass(frozen=True)
class DeskPlan:
    d0: MeasuredD0
    beds: tuple
    gate_inputs: object
    recycles: tuple
    manifest: dict
    manifest_sha256: str


def write(path, data):
    raw = json.dumps(data, sort_keys=True).encode()
    path.write_bytes(raw)
    return hashlib.sha256(raw).hexdigest()


@pytest.fixture
def source(tmp_path, monkeypatch):
    """An independent signed pair of surveys at the fake plant's supported operating point."""
    root = tmp_path / "reports"
    root.mkdir()
    d0 = MeasuredD0(
        {
            "S1": "Toluene",
            "S3": "Hydrogen",
            "S8": "Separator Gas",
            "S16": "S16",
            "S5": "Recycle Gas",
            "S7": "Quench Gas",
        },
        {"H-101": "Q-H-101", "E-102": "Q-E-102"},
        {"completion": {"add_outlets": [V101_ITEM]}},
    )
    pairs = {PURGE: (("S8", "S16"), 0.125), QUENCH: (("S5", "S7"), 0.0625)}
    units, objects = {}, {}
    for uid, (ports, fraction) in pairs.items():
        fractions = [1 - fraction, fraction]
        units[uid] = {
            "splits": [
                {
                    "to": port,
                    "fraction": f,
                    "role": "fixed" if uid == QUENCH else "tunable",
                }
                for port, f in zip(ports, fractions, strict=True)
            ]
        }
        objects[d0.operation_of(uid)[0]] = {
            "writes": [
                {
                    "member": "SplitsValue",
                    "ok": True,
                    "products": [d0.streams[p] for p in ports],
                    "read_back": fractions,
                }
            ]
        }
    manifest_sha = "0" * 64
    manifest = {"manifest_sha256": manifest_sha, "units": units}
    base_path = tmp_path / "base.hsc"
    record = {"run_id": "20300101T010203Z-abcdef", "objects": objects}
    record_sha = write(base_path.with_name("d1_record.json"), record)
    diameter = 2.3
    area = math.pi / 4 * diameter**2
    beds = tuple(
        sp.BedPlan(
            f"R-101 Bed {i}", "inlet", "outlet", length * area, diameter, 50.0, 20
        )
        for i, length in enumerate((7.470491953825809, 2.991373497192691), 1)
    )
    plan = DeskPlan(d0, beds, plant.INPUTS, ("RCY-1", "RCY-2"), manifest, manifest_sha)
    measured_beds = {
        bed.hysys_name: dict(
            D_m=diameter,
            L_m=length,
            V_m3=bed.volume,
            tubes=1.0,
            void_fraction=1.0,
            segments=20.0,
            dP_kPa=50.0,
            heat_flow_kW=0.0,
        )
        for bed, length in zip(
            beds, (7.470491953825809, 2.991373497192691), strict=True
        )
    }
    streams = {
        "Toluene": {"F_kgmole_h": 108.7},
        "Hydrogen": {"F_kgmole_h": 301.0},
        "Heated Feed": {"T_C": 600.0},
        "Cooled Reactor Effluent": {"T_C": 38.0},
        "Drum Liquid": {"F_kgmole_h": 138.17738131929679},
        "V-101 Vent": {"F_kgmole_h": 0.0},
    }
    for ports, f in pairs.values():
        streams[d0.streams[ports[0]]] = {"F_kgmole_h": 1 - f}
        streams[d0.streams[ports[1]]] = {"F_kgmole_h": f}
    snapshot = {
        "streams": streams,
        "column": {
            "cap": 10_000,
            "trays": 25,
            "top_kPa": 250.0,
            "specs": {"Benzene Recovery": {"goal": 0.99, "active": True}},
        },
        "reactor": {"beds": measured_beds},
        "duties_kW": {"Q-H-101": 7352.695305980535, "Q-E-102": 12702.41320668365},
        "recycles": {
            name: {
                "max": 100.0,
                "sensitivities": dict.fromkeys(
                    ("Flow", "Temp", "Pres", "Comp", "Enth", "VapFrac"), 1.0
                ),
            }
            for name in plan.recycles
        },
    }
    saved = {"size": 3, "sha256": hashlib.sha256(b"sim").hexdigest()}
    voids = dict.fromkeys(measured_beds, 1.0)
    match = {"verdict": "pass", "snapshot": snapshot}

    def report(phase):
        counts = {"missing": 0, "outside": 0, "within": 208}
        return dict(
            phase=phase,
            profile=r6.PROFILE,
            registration_uuid="c5b1a5fd-fa17-48c7-b74b-c88cc945a40a",
            d1_run_id=record["run_id"],
            saved_case_path=str(base_path),
            saved_case_sha256=saved["sha256"],
            d1_outputs={
                "base.hsc": saved,
                "d1_record.json": {"sha256": record_sha},
                "spec_manifest.json": {"sha256": "a" * 64},
            },
            core={"match_report": match, "void_fractions": voids},
            survey={
                "counts": {"saved": counts, "first_return": counts},
                "problems": [],
                "snapshot": snapshot,
            },
        )

    sha = {
        phase: write(root / f"{phase}_report.json", report(phase))
        for phase in ("producer", "reopened")
    }
    digest = r6.plan_sha256(plan)
    base = SimpleNamespace(
        path=base_path,
        size=saved["size"],
        sha256=saved["sha256"],
        manifest=manifest,
        record=record,
        observed_voids=voids,
        match=match,
        profile=r6.Run6Profile({}, tmp_path / "register", {}, saved, digest),
    )
    monkeypatch.setattr(r6, "REGISTERED_PLAN_SHA256", digest)
    monkeypatch.setattr(fixed, "_REPORTS", root)
    monkeypatch.setattr(fixed, "_REPORT_SHA", sha)
    monkeypatch.setattr(fixed.attestation, "STUDY", tmp_path / "study")
    study = fixed.attestation.STUDY
    c0 = RunFolder(study.parent, study.name)
    workbook = b"fixed point stand-in"
    c0.begin_invocation(
        inputs={},
        workbook_bytes=workbook,
        workbook_sha256=hashlib.sha256(workbook).hexdigest(),
        loader_version="stand-in",
        run_id="test",
    )
    settings = plant.settings(timeout=60.0)
    c0.write_settings(settings)
    c0.update_invocation(
        base_case_id=BASE_ID,
        settings_sha256=settings["sha256"],
        settings_identity_sha256=e1.settings_identity_sha256(settings),
    )
    (study / "inputs").mkdir()

    def directory(path):
        found = path.stat()
        return found.st_dev, found.st_ino

    monkeypatch.setattr(
        fixed.attestation,
        "_REGISTERED_STUDY",
        fixed.attestation.FirstE1StudyRegistration(
            "test", directory(study), directory(study / "inputs")
        ),
    )
    return base, plan


@pytest.fixture
def point(source):
    return fixed.build_first_e1_point(*source)


class FixedControls:
    def __init__(self, point):
        self.SplitsValue = point.quench_splits  # noqa: N815
        self.vent = SimpleNamespace(
            MolarFlow=SimpleNamespace(IsKnown=True, GetValue=lambda unit: 0.0)
        )


def plant_arguments(point, controls):
    study = fixed.attestation.STUDY
    settings = plant.settings(timeout=60.0)
    identity = point.search_identity(BASE_ID, point.variables, settings)
    path = study / "m2_work" / "test" / "base.hsc"
    folder = study / "search" / identity.search_id
    folder.mkdir(parents=True, exist_ok=True)
    inputs_dir = study / "inputs"
    inputs_dir.mkdir(exist_ok=True)
    note = inputs_dir / fixed.attestation.FILENAME
    if not note.exists():
        write(
            note,
            {
                "version": 1,
                "purpose": "first-e1",
                "run6_registration_uuid": point.registration,
                "saved_producer": str(point.base_path),
                "saved_size": point.base_size,
                "manifest_file_sha256": point.manifest_file_sha256,
                "binding": {
                    "base_case_id": BASE_ID,
                    "d1_run_id": point.d1_run_id,
                    "base_sha256": point.base_sha256,
                    "manifest_sha256": point.manifest_sha256,
                },
                "study": {
                    "path": str(study),
                    "c0_run_id": "test",
                    "directory": fixed.attestation._directory_id(study),
                    "inputs_directory": fixed.attestation._directory_id(inputs_dir),
                },
            },
        )
    with note.open("rb") as stream:
        pin = fixed.attestation.FirstE1Pin(str(note), **r6.identity(stream))
    backend = fake.FakeHysys()
    backend.add_case(path)
    session = backend.session()
    lookup = plant.stand_in(
        backend,
        diameters={"R-101 Bed 1": 2.3, "R-101 Bed 2": 2.3},
        extra={
            ("operation", "Tee from C-101AB"): controls,
            ("stream", "V-101 Vent"): controls.vent,
        },
    )
    args = dict(
        session=session,
        lookup=lookup,
        search_folder=folder,
        base_case_path=path,
        variables=point.variables,
        inputs=plant.INPUTS,
        settings=settings,
        run_id="test",
        base_case_id=BASE_ID,
        manifest_sha256=point.manifest_sha256,
        search_settings=point.search_settings,
        reporting_settings=point.reporting_settings,
        bed_areas_m2=point.bed_areas_m2,
        bed_void_fractions=point.bed_void_fractions,
        reference_flows_kgmole_h=point.reference_flows_kgmole_h,
        first_e1_point=point,
        first_e1_pin=pin,
        sleep=backend.clock.sleep,
        clock=backend.clock,
    )
    return backend, args


def test_fixed_catalogue_is_sourced_and_keeps_study_ranges_open(point):
    catalogue = point.variables
    assert set(point.x) == {
        "H101_Tout",
        "purge",
        "H2_to_tol_fresh",
        "T101_rec",
        "T101_P",
        "E102_Tout",
        "R101_V1",
        "R101_V2",
    }
    assert point.x["H2_to_tol_fresh"] == 301 / 108.7
    assert point.x["purge"] == 0.125 and point.quench_splits == (0.9375, 0.0625)
    assert point.stages == catalogue.structural_tier[0].initial == 25
    assert [v.initial for v in catalogue.variables] == [
        point.x[v.id] for v in catalogue.variables
    ]
    assert all(v.numeric_bounds() is None for v in catalogue.all_variables())
    assert len(catalogue.constraints) == 10
    outcomes = catalogue.outcome_constraints()
    assert set(outcomes) == {
        "reactor_bed1_T_max",
        "reactor_bed2_T_max",
        "h2_ratio",
        "condenser_utility",
        "outlet_V-101_vapour",
        "h101_duty_sign",
        "e102_duty_sign",
    }
    for bid in ("reactor_bed1_T_max", "reactor_bed2_T_max"):
        assert (
            outcomes[bid].limit.value == 655 and outcomes[bid].slack_scale.value == 10
        )
    vent = outcomes["outlet_V-101_vapour"]
    assert vent.slack_scale.value == vent.limit.value == 0.0001381773813192968
    assert outcomes["h101_duty_sign"].slack_scale.value == 7352.695305980535
    assert outcomes["e102_duty_sign"].slack_scale.value == 12702.41320668365
    assert all(
        outcomes[key].limit.sign == "positive"
        for key in ("h101_duty_sign", "e102_duty_sign")
    )
    assert dict(point.feed_materials) == {"S1": "toluene", "S3": "hydrogen"}
    assert point.credited_stream_ids == ("S16", "S17", "S19")
    assert point.d1_column_cap == 10_000
    assert len(point.search_settings) == len(point.reporting_settings) == 15
    assert (
        point.search_settings[fixed._COLUMN] == 1000
        and point.reporting_settings[fixed._COLUMN] == 10000
    )
    assert all(
        point.search_settings[k] == v
        for k, v in point.reporting_settings.items()
        if k != fixed._COLUMN
    )


def test_general_search_and_changed_id_cannot_reuse_fixed_identity(point):
    s = plant.settings(timeout=60)
    identity = point.search_identity(BASE_ID, point.variables, s)
    assert identity != point.search_identity(OTHER_ID, point.variables, s)
    assert identity.search_id != e1.search_id(point.manifest_sha256, point.variables, s)
    with pytest.raises(e1.EvaluatorError, match="not ready"):
        e1.search_identity(point.manifest_sha256, point.variables, s)
    for wrong in (
        "general",
        "cs4-first-e1-only-bad",
        "cs4-first-e1-only-" + point.registration,
    ):
        with pytest.raises(e1.EvaluatorError, match="first-E1"):
            point.search_identity(wrong, point.variables, s)
    with pytest.raises(e1.EvaluatorError, match="60 s"):
        point.search_identity(BASE_ID, point.variables, plant.settings(timeout=61))
    altered = point.variables.as_json()
    altered["structural_tier"][0]["initial"] = 26
    with pytest.raises(e1.EvaluatorError, match="catalogue"):
        point.search_identity(BASE_ID, variables.parse_variables(altered), s)


@pytest.mark.parametrize(
    "attribute",
    ["size", "sha256", "record", "match", "observed_voids", "profile", "plan"],
)
def test_reject_wrong_producer_evidence(source, attribute):
    base, plan = source
    if attribute == "plan":
        plan = replace(plan, manifest_sha256="1" * 64)
    else:
        setattr(
            base,
            attribute,
            {
                "size": 2,
                "sha256": "0" * 64,
                "record": {},
                "match": {},
                "observed_voids": {},
                "profile": None,
            }[attribute],
        )
    with pytest.raises(MissingSource):
        fixed.build_first_e1_point(base, plan)


@pytest.mark.parametrize(
    "change", ["raw_bytes", "scope", "flows", "recycle", "column", "count"]
)
def test_both_endpoint_sources_and_measured_controls_are_required(source, change):
    path = fixed._REPORTS / "reopened_report.json"
    report = json.loads(path.read_bytes())
    survey = report["survey"]
    if change == "scope":
        report["registration_uuid"] = "unrelated"
    elif change == "flows":
        survey["snapshot"]["streams"]["S16"]["F_kgmole_h"] = 0.2
    elif change == "recycle":
        survey["snapshot"]["recycles"]["RCY-2"]["sensitivities"]["Comp"] = 2.0
    elif change == "column":
        survey["snapshot"]["column"]["cap"] = 1000
    elif change == "count":
        survey["counts"]["saved"]["outside"] = 1
    if change == "raw_bytes":
        path.write_bytes(path.read_bytes() + b" ")
    else:
        fixed._REPORT_SHA["reopened"] = write(path, report)
    with pytest.raises(MissingSource):
        fixed.build_first_e1_point(*source)


@pytest.mark.parametrize(
    "key",
    [
        "search_settings",
        "reporting_settings",
        "bed_areas_m2",
        "bed_void_fractions",
        "reference_flows_kgmole_h",
        "manifest_sha256",
        "base_case_id",
        "base_case_path",
        "search_folder",
        "first_e1_point",
        "inputs",
    ],
)
def test_no_lookup_or_start_for_substituted_inputs(point, key):
    backend, args = plant_arguments(point, FixedControls(point))
    if key in ("search_settings", "reporting_settings"):
        values = dict(args[key])
        values[fixed._COLUMN] += 1
        args[key] = values
    elif key in ("bed_areas_m2", "bed_void_fractions", "reference_flows_kgmole_h"):
        values = dict(args[key])
        values[next(iter(values))] = 0.4
        args[key] = values
    elif key in ("base_case_path", "search_folder"):
        args[key] = Path(args[key]).with_name("wrong")
    elif key == "first_e1_point":
        args[key] = True
    elif key == "inputs":
        args[key] = plant.INPUTS.model_copy(update={"energy_streams": ()})
    elif key == "base_case_id":
        args[key] = OTHER_ID
    else:
        args[key] = "b" * 64
    with pytest.raises(e1.EvaluatorError):
        e1.Evaluator(**args)
    assert backend.calls == [] and backend.pid is None


def test_only_base_origin_and_exact_point_even_at_cache_or_ladder(point, monkeypatch):
    backend, args = plant_arguments(point, FixedControls(point))
    with e1.Evaluator(**args) as evaluator:

        def no_lookup(request):
            pytest.fail("refusal reached the cache")

        monkeypatch.setattr(evaluator, "_find", no_lookup)
        for origin in set(e1.ORIGINS) - {"base"}:
            req = e1.Request(
                point.x, origin, verifies=1 if origin in e1.CHECK_ORIGINS else None
            )
            with pytest.raises(e1.EvaluatorError, match="base origin"):
                evaluator.evaluate(req)
        for key in point.x:
            moved = dict(point.x)
            moved[key] = math.nextafter(moved[key], math.inf)
            with pytest.raises(e1.EvaluatorError, match="exactly"):
                evaluator.evaluate(e1.Request(moved, "base"))
            with pytest.raises(e1.EvaluatorError, match="exactly"):
                evaluator._checked_x(moved)  # same check used by each G2 step
        with pytest.raises(e1.EvaluatorError, match="exactly"):
            evaluator.evaluate(e1.Request({**point.x, "T101_N": 25}, "base"))
        with pytest.raises(e1.EvaluatorError, match="base origin"):
            evaluator.check_request("verify", 1)
        assert not evaluator.ledger.path.exists() and not backend.calls


def test_fixed_point_uses_the_ordinary_e1_row_and_charges_once(point):
    backend, args = plant_arguments(point, FixedControls(point))
    session = args["session"]
    session.start()
    try:
        with e1.Evaluator(**args) as evaluator:
            result = evaluator.evaluate(evaluator.base_request())
            row = result.row
            assert (
                not result.served and row["n_solves"] == 1 and row["origin"] == "base"
            )
            assert row["gate"]["status"] == "ok" and row["scale_factor"] > 0
            assert set(row["gate"]["slacks"]) == set(
                point.variables.outcome_constraints()
            )
            assert row["x"] == dict(point.x) and row["base_case_id"] == BASE_ID
            assert row["evaluator_inputs_sha256"] == evaluator.inputs_sha256
            assert {
                "raw",
                "metrics",
                "e2_breakdown",
                "tolerances",
                "solve_s",
                "recovery",
                "gate",
            } <= row.keys()
            assert (
                row["tolerances"] == "search"
                and evaluator.ledger.search_row_count() == 1
            )
            again = evaluator.evaluate(evaluator.base_request())
            assert again.served and again.row == row
        with pytest.raises(e1.EvaluatorError, match="fresh ledger"):
            e1.Evaluator(**args)
    finally:
        session.quit()


@pytest.mark.parametrize("wrong", ["stages", "quench", "order"])
def test_fixed_structure_and_unmarked_split_precede_every_write(point, wrong):
    controls = FixedControls(point)
    backend, args = plant_arguments(point, controls)
    if wrong == "quench":
        controls.SplitsValue = (0.9, 0.1)
    elif wrong == "order":
        controls.SplitsValue = tuple(reversed(point.quench_splits))
    else:
        backend.files[str(Path(args["base_case_path"]).resolve())]["trays"] = 26
    session = args["session"]
    session.start()
    try:
        with e1.Evaluator(**args) as evaluator:
            with pytest.raises(e1.EvaluatorError, match="stage count or quench"):
                evaluator.evaluate(evaluator.base_request())
            assert not evaluator.ledger.path.exists()
            assert not backend.writes() and not any(
                c.kind == "setting"
                and c.member in {k[2] for k in point.search_settings}
                for c in backend.calls
            )
    finally:
        session.quit()


@pytest.mark.parametrize(
    "broken",
    [
        "pin",
        "different_uuid_and_folder",
        "c0_run_id",
        "changed_pin_file",
        "producer",
        "ledger",
        "orphan_pin",
    ],
)
def test_fixed_evaluator_binds_independent_pin_to_base_invocation_and_directory(
    point, broken
):
    backend, args = plant_arguments(point, FixedControls(point))
    pin = args["first_e1_pin"]
    if broken == "pin":
        args["first_e1_pin"] = replace(pin, file_id=pin.file_id + 1)
    elif broken == "orphan_pin":
        args["first_e1_point"] = None
    elif broken == "different_uuid_and_folder":
        args["base_case_id"] = OTHER_ID
        identity = point.search_identity(OTHER_ID, point.variables, args["settings"])
        args["search_folder"] = fixed.attestation.STUDY / "search" / identity.search_id
        args["search_folder"].mkdir()
    elif broken == "c0_run_id":
        args["run_id"] = "other"
        args["base_case_path"] = fixed.attestation.STUDY / "m2_work/other/base.hsc"
    elif broken == "changed_pin_file":
        path = Path(pin.path)
        path.write_bytes(path.read_bytes() + b" ")
    elif broken == "producer":
        path = Path(pin.path)
        data = json.loads(path.read_bytes())
        data["saved_producer"] = "wrong"
        write(path, data)
        with path.open("rb") as stream:
            args["first_e1_pin"] = fixed.attestation.FirstE1Pin(
                str(path), **r6.identity(stream)
            )
    else:
        (args["search_folder"] / e1.LEDGER_NAME).write_bytes(b"")
    with pytest.raises(e1.EvaluatorError, match="first-E1"):
        e1.Evaluator(**args)
    assert not backend.calls and backend.pid is None


def test_recovery_cannot_actuate_or_record_a_perturbed_point(point):
    backend, args = plant_arguments(point, FixedControls(point))
    backend.regions = (plant.region("recycle_max_iterations"),)
    calls = []

    def ladder(context):
        before = list(backend.writes())
        with pytest.raises(TypeError):
            context.request.x["purge"] = 0.09
        displaced = dict(context.request.x, purge=0.09)
        with pytest.raises(e1.EvaluatorError, match="exactly"):
            context.solve(displaced)
        assert before == backend.writes()
        calls.append(True)
        return SimpleNamespace(rung=0, history={"outcome": "unrecovered"})

    ladder.version = "guarded-off-point-recovery-test"
    args["ladder"] = ladder
    session = args["session"]
    session.start()
    try:
        with e1.Evaluator(**args) as evaluator:
            row = evaluator.evaluate(evaluator.base_request()).row
            assert calls == [True] and row["n_solves"] == 1
            assert row["gate"]["status"] == "failed" and row["x"] == point.x
            assert evaluator.ledger.search_row_count() == 1
    finally:
        session.quit()


def test_negative_bed_slack_is_an_observation_on_a_stage_one_passing_base(point):
    backend, args = plant_arguments(point, FixedControls(point))
    original = args["lookup"]

    def lookup(word, name):
        if (word, name) == ("stream", "R-101 Bed 1 Outlet"):
            return SimpleNamespace(
                Temperature=SimpleNamespace(IsKnown=True, GetValue=lambda unit: 655.003)
            )
        return original(word, name)

    args["lookup"] = lookup
    session = args["session"]
    session.start()
    try:
        with e1.Evaluator(**args) as evaluator:
            row = evaluator.evaluate(evaluator.base_request()).row
            assert row["gate"]["status"] == "ok" and not e1.is_feasible(row)
            assert row["gate"]["slacks"]["reactor_bed1_T_max"] == pytest.approx(-0.003)
            assert row["gate"]["scaled_slacks"]["reactor_bed1_T_max"] == pytest.approx(
                -0.0003
            )
            assert evaluator.ledger.search_row_count() == 1
    finally:
        session.quit()


@pytest.mark.parametrize(
    "change",
    [
        "missing_c0",
        "foreign_uuid",
        "wrong_original_invocation",
        "replaced_inputs",
        "replaced_study",
    ],
)
def test_direct_entry_requires_original_registered_c0(point, tmp_path, change):
    backend, args = plant_arguments(point, FixedControls(point))
    study = fixed.attestation.STUDY
    assert tmp_path.resolve() in study.resolve().parents
    manifest = study / "run_manifest.json"
    if change == "missing_c0":
        manifest.rename(study / "original.json")
    elif change in ("foreign_uuid", "wrong_original_invocation"):
        data = json.loads(manifest.read_bytes())
        data["invocations"][0][
            "base_case_id" if change == "foreign_uuid" else "run_id"
        ] = OTHER_ID if change == "foreign_uuid" else "replacement"
        write(manifest, data)
    else:
        # The claimant can copy every editable file, recalculate the sidecar's
        # directory fingerprint and supply a matching, newly computed six-field pin.
        import shutil

        source = study if change == "replaced_study" else study / "inputs"
        archive = tmp_path / "old"
        source.rename(archive)
        shutil.copytree(archive, source)
        pinfile = study / "inputs" / fixed.attestation.FILENAME
        note = json.loads(pinfile.read_bytes())
        note["study"]["directory"] = fixed.attestation._directory_id(study)
        note["study"]["inputs_directory"] = fixed.attestation._directory_id(
            pinfile.parent
        )
        write(pinfile, note)
        with pinfile.open("rb") as opened:
            args["first_e1_pin"] = fixed.attestation.FirstE1Pin(
                str(pinfile), **r6.identity(opened)
            )
    with pytest.raises(e1.EvaluatorError, match="original C0"):
        e1.Evaluator(**args)
    assert not backend.calls and backend.pid is None


def test_paid_gate_uses_frozen_molecular_weights_after_caller_mutation(point):
    backend, args = plant_arguments(point, FixedControls(point))
    given = plant.INPUTS.model_copy(deep=True)
    args["inputs"] = given
    session = args["session"]
    session.start()
    try:
        with e1.Evaluator(**args) as evaluator:
            original = evaluator.inputs_sha256
            given.molecular_weights["Hydrogen"] = 1e12
            given.molecular_weights["Benzene"] = 1e-9
            row = evaluator.evaluate(evaluator.base_request()).row
            assert (
                row["gate"]["status"] == "ok"
                and row["evaluator_inputs_sha256"] == original
            )
            assert row["gate"]["hidden"]["balance_rel_error"] < 1e-6
            assert evaluator._inputs.molecular_weights == plant.INPUTS.molecular_weights
    finally:
        session.quit()


def install_control_script(args, backend, controls, actions):
    original = args["lookup"]
    reads = []

    class Survey:
        @property
        def SplitsValue(self):  # noqa: N802
            action = actions[len(reads)]
            reads.append(action)
            if action == "match":
                return controls.SplitsValue
            if action == "cure":
                backend.regions = ()
                return controls.SplitsValue
            if action == "wrong":
                return (0.9, 0.1)
            if action == "com":
                raise fake.hysys_error(fake.E_FAIL)
            if action == "crash":
                backend.table.kill(
                    backend.pid, backend.table.processes[backend.pid].started
                )
                raise fake.call_failed()
            assert action == "timeout"
            backend.stall = "test.first_e1_quench"
            backend.stall_point(backend.stall)
            pytest.fail("a synthetic timeout did not stop the live fake call")

    survey = Survey()

    def lookup(word, name):
        if (word, name) == ("operation", "Tee from C-101AB"):
            return survey
        return original(word, name)

    args["lookup"] = lookup
    return reads


def releases(backend):
    return sum(call.kind == "release" for call in backend.calls)


@pytest.mark.parametrize("failure", ["wrong", "com", "timeout"])
def test_initial_qualification_failure_is_monitored_without_any_payment(point, failure):
    controls = FixedControls(point)
    backend, args = plant_arguments(point, controls)
    reads = install_control_script(args, backend, controls, [failure])
    study = fixed.attestation.STUDY
    c0 = RunFolder(study.parent, study.name)
    c0.run_id = args["run_id"]
    session = args["session"]
    session.start()
    with pytest.raises(monitor.ErrorExit) as caught:
        with monitor.error_exit(c0) as guard:
            evaluator = e1.Evaluator(**args)
            guard.register(session=session, evaluator=evaluator)
            evaluator.evaluate(evaluator.base_request())
    assert isinstance(caught.value.__cause__, e1.FirstE1AdmissionError)
    assert reads == [failure] and not backend.writes() and releases(backend) == 0
    assert (
        evaluator.ledger.search_row_count() == 0 and not evaluator.ledger.path.exists()
    )
    ended = c0.read_manifest()["invocations"][0]["ended"]
    assert "zero paid evaluations" in ended and "Tee from C-101AB.SplitsValue" in ended
    if failure == "com":
        assert str(fake.E_FAIL) in ended
    elif failure == "timeout":
        assert "SessionTimeout" in ended and "60.0 s" in ended
    else:
        assert "(0.9, 0.1)" in ended and str(point.quench_splits) in ended


@pytest.mark.parametrize("second", ["wrong", "com", "timeout", "cure"])
def test_rung3_keeps_the_paid_primary_and_observed_recheck_cause(point, second):
    controls = FixedControls(point)
    backend, args = plant_arguments(point, controls)
    reads = install_control_script(args, backend, controls, ["match", second])
    backend.regions = (plant.region("column_cap"),)
    session = args["session"]
    args["ladder"] = recovery.Ladder(
        hysys_gone=lambda: session.app is None, clock=backend.clock
    )
    session.start()
    try:
        with e1.Evaluator(**args) as evaluator:
            row = evaluator.evaluate(evaluator.base_request()).row
            assert reads == ["match", second]
            assert evaluator.ledger.search_row_count() == 1 and row["origin"] == "base"
            if second == "cure":
                assert row["gate"]["status"] == "ok" and row["recovery_rung"] == 3
                assert (
                    row["n_solves"] == releases(backend) == 2
                    and len(backend.writes()) == 16
                )
                assert "first_e1_control_failure" not in row["recovery"]
            else:
                assert (
                    row["gate"]["failure_label"] == "column_unconverged"
                    and row["recovery_rung"] == 0
                )
                assert (
                    row["n_solves"] == releases(backend) == 1
                    and len(backend.writes()) == 8
                )
                info = row["recovery"]["first_e1_control_failure"]
                assert info["phase"] == "G2 column reset" and info["member"].endswith(
                    ".SplitsValue"
                )
                assert info["timed_out"] == (second == "timeout")
                assert info["scode"] == (fake.E_FAIL if second == "com" else None)
                assert "rungs" in row["recovery"]
                if second == "wrong":
                    assert "(0.9, 0.1)" in info["message"]
    finally:
        session.quit()


@pytest.mark.parametrize("second", ["wrong", "com", "timeout"])
@pytest.mark.parametrize(
    "stall,expected_releases", [("solver.IsSolving", 1), ("solver.CanSolve", 0)]
)
def test_b7_retry_preserves_the_first_timed_out_solve_and_actual_cause(
    point, second, stall, expected_releases
):
    controls = FixedControls(point)
    backend, args = plant_arguments(point, controls)
    reads = install_control_script(args, backend, controls, ["match", second])
    # The first primary releases the solver first, then its structural controls
    # must qualify again after G1 reopens the case for B7.
    backend.stall = stall
    session = args["session"]
    session.start()
    try:
        with e1.Evaluator(**args) as evaluator:
            row = evaluator.evaluate(evaluator.base_request()).row
            assert (
                reads == ["match", second] and row["gate"]["failure_label"] == "timeout"
            )
            assert row["gate"]["hidden"]["timeout"] is True
            assert evaluator.ledger.search_row_count() == 1
            assert len(backend.writes()) == 8 * expected_releases
            assert releases(backend) == row["n_solves"] == expected_releases
            assert len([e for e in row["g1_events"] if e["event"] == "restart"]) == 1
            info = row["recovery"]["first_e1_control_failure"]
            assert info["phase"] == "B7 retry" and info["timed_out"] == (
                second == "timeout"
            )
            assert info["scode"] == (fake.E_FAIL if second == "com" else None)
    finally:
        session.quit()


@pytest.mark.parametrize("cause", ["com", "timeout"])
def test_unreadable_initial_stage_count_precedes_even_the_quench_read(
    point, monkeypatch, cause
):
    controls = FixedControls(point)
    backend, args = plant_arguments(point, controls)
    reads = install_control_script(args, backend, controls, [])
    original = e1.Evaluator._resolve

    class UnreadableTower:
        @property
        def NumberOfTrays(self):  # noqa: N802
            if cause == "com":
                raise fake.hysys_error(fake.E_FAIL)
            backend.stall = "test.trays"
            backend.stall_point(backend.stall)

    def resolve(evaluator, handle):
        if handle.member == "NumberOfTrays":
            return UnreadableTower()
        return original(evaluator, handle)

    monkeypatch.setattr(e1.Evaluator, "_resolve", resolve)
    session = args["session"]
    session.start()
    try:
        with e1.Evaluator(**args) as evaluator:
            with pytest.raises(e1.FirstE1AdmissionError) as caught:
                evaluator.evaluate(evaluator.base_request())
            info = caught.value.evidence
            assert info["member"].endswith(".NumberOfTrays")
            assert info["timed_out"] == (cause == "timeout")
            assert not reads and not backend.writes() and releases(backend) == 0
            assert evaluator.ledger.search_row_count() == 0
            if cause == "timeout":
                assert info["cause"]["hresult"] == fake.RPC_S_CALL_FAILED
    finally:
        session.quit()


def test_owned_crash_on_admitted_rung_keeps_one_paid_row_and_g1_monitor(point):
    controls = FixedControls(point)
    backend, args = plant_arguments(point, controls)
    reads = install_control_script(args, backend, controls, ["match", "crash"])
    backend.regions = (plant.region("column_cap"),)
    session = args["session"]
    args["ladder"] = recovery.Ladder(
        hysys_gone=lambda: session.app is None, clock=backend.clock
    )
    session.start()
    try:
        with e1.Evaluator(**args) as evaluator:
            row = evaluator.evaluate(evaluator.base_request()).row
            assert (
                reads == ["match", "crash"]
                and row["gate"]["failure_label"] == "com_error"
            )
            assert (
                evaluator.ledger.search_row_count()
                == row["n_solves"]
                == releases(backend)
                == 1
            )
            assert len(backend.writes()) == 8
            crash, restart = row["g1_events"]
            assert (
                crash["event"] == "crash"
                and crash["error"]["hresult"] == fake.RPC_S_CALL_FAILED
            )
            assert (
                "SplitsValue" in crash["operation"] and restart["outcome"] == "reopened"
            )
            assert evaluator._monitor.read()[row["eval_id"]] == row
    finally:
        session.quit()


@pytest.mark.parametrize("replacement", ["production_target", "budget"])
def test_direct_entry_cannot_substitute_its_frozen_c0_settings(point, replacement):
    backend, args = plant_arguments(point, FixedControls(point))
    original = args["settings"]
    settings = (
        plant.settings(timeout=60.0, target=(plant.TARGET * 2, "kg/h"))
        if replacement == "production_target"
        else plant.settings(timeout=60.0, budget=27)
    )
    assert settings["sha256"] != original["sha256"]
    changed_identity = e1.settings_identity_sha256(
        settings
    ) != e1.settings_identity_sha256(original)
    assert changed_identity == (replacement == "production_target")
    args["settings"] = settings
    identity = point.search_identity(BASE_ID, point.variables, settings)
    args["search_folder"] = fixed.attestation.STUDY / "search" / identity.search_id
    args["search_folder"].mkdir(parents=True, exist_ok=True)
    with pytest.raises(e1.EvaluatorError, match="original frozen settings"):
        e1.Evaluator(**args)
    assert not backend.calls and not (args["search_folder"] / e1.LEDGER_NAME).exists()


@pytest.mark.parametrize("boundary", ["construction", "before_spend", "before_cache"])
@pytest.mark.parametrize(
    "change",
    [
        "ended",
        "second_invocation",
        "edited_history",
        "a11b",
        "search_claim",
        "m2_claim",
    ],
)
def test_original_active_settings_are_required_at_constructor_and_lookup(
    point, boundary, change
):
    backend, args = plant_arguments(point, FixedControls(point))
    study = fixed.attestation.STUDY
    c0 = RunFolder(study.parent, study.name)
    c0.run_id = args["run_id"]
    c0.update_invocation(
        m2={"stage": "evaluation"}, search_id=args["search_folder"].name
    )

    def change_c0():
        if change == "ended":
            c0.update_invocation(ended="completed")
        elif change == "second_invocation":
            manifest = c0.read_manifest()
            manifest["invocations"].append(
                dict(manifest["invocations"][0], run_id="later")
            )
            write(c0.manifest_path, manifest)
        elif change == "edited_history":
            frozen = dict(args["settings"])
            frozen["basis_flags"] = ["stand-in history corruption"]
            write(c0.state_path(frozen["sha256"]), frozen)
        elif change == "a11b":
            c0.update_invocation(settings_identity_sha256="c" * 64)
        elif change == "search_claim":
            c0.update_invocation(search_id="c" * 64)
        else:
            c0.update_invocation(m2={"settings_sha256": "c" * 64})

    if boundary == "construction":
        change_c0()
        with pytest.raises(e1.EvaluatorError, match="original C0"):
            e1.Evaluator(**args)
        assert (
            not backend.calls and not (args["search_folder"] / e1.LEDGER_NAME).exists()
        )
        return
    session = args["session"]
    session.start()
    try:
        with e1.Evaluator(**args) as evaluator:
            req = evaluator.base_request()
            cached = boundary == "before_cache"
            if cached:
                assert not evaluator.evaluate(req).served
                assert evaluator.evaluate(req).served
            before = list(backend.calls)
            change_c0()
            with pytest.raises(e1.EvaluatorError, match="original C0"):
                evaluator.evaluate(req)
            assert backend.calls == before
            assert evaluator.ledger.search_row_count() == int(cached)
    finally:
        session.quit()


@pytest.mark.parametrize(
    "failure",
    [
        "owned_crash",
        "owned_attribute",
        "timeout",
        "bad_diameter",
        "com",
        "live_attribute",
    ],
)
def test_prestarted_geometry_failure_retains_cause_without_payment(point, failure):
    backend, args = plant_arguments(point, FixedControls(point))
    original = args["lookup"]
    observed = []

    class BrokenBed:
        @property
        def TubeDiameterValue(self):  # noqa: N802
            observed.append("diameter")
            if failure in ("owned_crash", "owned_attribute"):
                backend.table.kill(
                    backend.pid, backend.table.processes[backend.pid].started
                )
                if failure == "owned_attribute":
                    raise fake.member_lookup_failed("<unknown>.TubeDiameterValue")
                raise fake.call_failed()
            if failure == "live_attribute":
                raise fake.member_lookup_failed("<unknown>.TubeDiameterValue")
            if failure == "timeout":
                backend.stall = "test.first_e1_geometry"
                backend.stall_point(backend.stall)
                pytest.fail("the guard did not stop the fake stalled geometry read")
            if failure == "com":
                raise fake.hysys_error(fake.E_FAIL)
            return -32767

    def lookup(word, name):
        if (word, name) == ("operation", "R-101 Bed 1"):
            return BrokenBed()
        return original(word, name)

    args["lookup"] = lookup
    session = args["session"]
    session.start()
    pid = session.own_pid
    birth = session.own_started
    try:
        with e1.Evaluator(**args) as evaluator:
            with pytest.raises(e1.FirstE1AdmissionError) as result:
                evaluator.evaluate(evaluator.base_request())
            evidence = result.value.evidence
            assert (
                evidence["phase"] == "initial preparation"
                and "bed geometry" in evidence["member"]
            )
            assert evidence["timed_out"] == (failure == "timeout")
            assert (
                observed == ["diameter"]
                and not backend.writes()
                and not releases(backend)
            )
            assert (
                evaluator.ledger.search_row_count() == 0
                and not evaluator.ledger.path.exists()
            )
            assert (
                evaluator._monitor.read() == {} and session.restarts_without_solve == 0
            )
            publications = list(
                (args["search_folder"] / "g1/restart_attempts").glob("*.json")
            )
            if failure in ("owned_crash", "owned_attribute"):
                expected_code = (
                    fake.RPC_S_CALL_FAILED if failure == "owned_crash" else None
                )
                assert evidence["hresult"] == expected_code and len(publications) == 1
                diagnostic = json.loads(publications[0].read_bytes())
                assert diagnostic["scientific_row"] is None
                assert diagnostic["registration"]["x"] == point.x
                (crash,) = diagnostic["g1_events"]
                assert (
                    crash["event"],
                    crash["evidence"],
                    crash["pid"],
                    crash["started"],
                ) == (
                    "crash",
                    "rpc_disconnect" if failure == "owned_crash" else "owned_pid_ended",
                    pid,
                    birth,
                )
                assert (
                    crash["error"]["step"] == "read"
                    and crash["error"]["hresult"] == expected_code
                )
            else:
                assert not publications
                if failure == "timeout":
                    assert evidence["error_type"] == "SessionTimeout"
                    assert evidence["cause"]["hresult"] == fake.RPC_S_CALL_FAILED
                elif failure == "com":
                    assert evidence["cause"]["scode"] == fake.E_FAIL
                elif failure == "live_attribute":
                    assert evidence["error_type"] == "AttributeError"
                    assert "TubeDiameterValue" in evidence["message"]
                else:
                    assert (
                        "TubeDiameterValue" in evidence["message"]
                        and "-32767" in evidence["message"]
                    )
    finally:
        session.quit()


@pytest.mark.parametrize("entry", ["prestarted", "lazy"])
@pytest.mark.parametrize(
    "member,failure",
    [
        (member, failure)
        for member in ("Open", "TubeDiameterValue", "NumberOfTrays", "SplitsValue")
        for failure in (
            "rpc_failed",
            "rpc_unavailable",
            "e_fail",
            "timeout",
            "attribute_live",
        )
    ]
    + [("Open", "attribute_ended"), ("TubeDiameterValue", "attribute_ended")],
)
def test_unpaid_process_evidence_at_each_first_admission_boundary(
    point, monkeypatch, entry, member, failure
):
    from uuid import UUID

    from sketch2sim.optim.m2_driver import FirstPaidStart

    controls = FixedControls(point)
    backend, args = plant_arguments(point, controls)
    session = args["session"]
    observed = []
    censuses = []
    original_census = e1.census

    def census(table):
        censuses.append(True)
        return original_census(table)

    monkeypatch.setattr(e1, "census", census)

    def read():
        observed.append((session.own_pid, session.own_started))
        if failure in ("rpc_failed", "rpc_unavailable", "attribute_ended"):
            backend.table.kill(*observed[-1])
        if failure == "rpc_failed":
            raise fake.call_failed()
        if failure == "rpc_unavailable":
            raise fake.server_unavailable()
        if failure in ("attribute_live", "attribute_ended"):
            raise fake.member_lookup_failed("<unknown>." + member)
        if failure == "e_fail":
            raise fake.hysys_error(fake.E_FAIL)
        assert failure == "timeout"
        backend.stall = "test.first_e1_" + member
        backend.stall_point(backend.stall)
        pytest.fail("the fake native operation outlived the admission deadline")

    class ReadMember:
        def __getattr__(self, name):
            assert name == member
            return read()

    if member == "Open":
        monkeypatch.setattr(session, "open", lambda path: read())
    elif member == "NumberOfTrays":
        original_resolve = e1.Evaluator._resolve

        def resolve(evaluator, handle):
            if handle.member == member:
                return ReadMember()
            return original_resolve(evaluator, handle)

        monkeypatch.setattr(e1.Evaluator, "_resolve", resolve)
    else:
        target = "R-101 Bed 1" if member == "TubeDiameterValue" else point.quench_name
        original_lookup = args["lookup"]

        def lookup(kind, name):
            if (kind, name) == ("operation", target):
                return ReadMember()
            return original_lookup(kind, name)

        args["lookup"] = lookup

    if entry == "prestarted":
        session.start()
    else:
        args["session"] = FirstPaidStart(session, lambda: None)
    study = fixed.attestation.STUDY
    c0 = RunFolder(study.parent, study.name)
    c0.run_id = args["run_id"]
    with pytest.raises(monitor.ErrorExit) as caught:
        with monitor.error_exit(c0) as guard:
            evaluator = e1.Evaluator(**args)
            guard.register(session=session, evaluator=evaluator)
            evaluator.evaluate(evaluator.base_request())
    refusal = caught.value.__cause__
    assert isinstance(refusal, e1.FirstE1AdmissionError)
    assert str(refusal) in c0.read_manifest()["invocations"][0]["ended"]
    assert len(observed) == 1 and all(type(n) is int for n in observed[0])
    assert evaluator.ledger.rows == [] and not evaluator.ledger.path.exists()
    assert (
        not backend.writes()
        and not releases(backend)
        and session.restarts_without_solve == 0
    )
    assert sum(call.kind == "start" for call in backend.calls) == 1
    # Only the existing Open/geometry lookup diagnosis runs a process census. A
    # structural property failure never adds a census to its reviewed duration.
    existing_census = failure.startswith("attribute_") and member in (
        "Open",
        "TubeDiameterValue",
    )
    assert len(censuses) == int(existing_census)
    assert evaluator._monitor.read() == {}
    records = list((args["search_folder"] / "g1/restart_attempts").glob("*.json"))
    if failure not in ("rpc_failed", "rpc_unavailable", "attribute_ended"):
        assert not records
        assert refusal.evidence["timed_out"] == (failure == "timeout")
        return

    (record,) = records
    diagnostic = json.loads(record.read_bytes())
    assert diagnostic["error"] == {
        "type": "FirstE1AdmissionError",
        "message": str(refusal),
    }
    assert (
        diagnostic["scientific_row"] is None
        and diagnostic["search_id"] == args["search_folder"].name
    )
    assert diagnostic["attempt_id"] == record.stem and UUID(record.stem).version == 4
    assert diagnostic["registration"] == {
        "run_id": c0.run_id,
        "base_case_id": BASE_ID,
        "manifest_sha256": point.manifest_sha256,
        "settings_sha256": args["settings"]["sha256"],
        "evaluator_inputs_sha256": evaluator.inputs_sha256,
        "attempted_eval_id": 1,
        "origin": "base",
        "x": point.x,
        "verifies": None,
    }
    (crash,) = diagnostic["g1_events"]
    assert (crash["pid"], crash["started"]) == observed[0]
    assert crash["event"] == "crash"
    assert crash["request"] == dict(
        run_id=c0.run_id, eval_id=1, origin="base", x=point.x, verifies=None
    )
    assert crash["prior_ledger_sha256"] == hashlib.sha256(b"[]").hexdigest()
    assert crash["evidence"] == (
        "owned_pid_ended" if failure == "attribute_ended" else "rpc_disconnect"
    )
    expected_code = {
        "rpc_failed": fake.RPC_S_CALL_FAILED,
        "rpc_unavailable": fake.RPC_S_SERVER_UNAVAILABLE,
        "attribute_ended": None,
    }[failure]
    assert crash["error"] == {
        "step": "write" if member == "Open" else "read",
        "hresult": expected_code,
        "scode": None,
        "message": refusal.evidence["message"],
    }
    if member in ("SplitsValue", "NumberOfTrays"):
        assert refusal.evidence["phase"] == "initial admission"
        assert crash["operation"].endswith("." + member)
    else:
        assert refusal.evidence["phase"] == "initial preparation"
