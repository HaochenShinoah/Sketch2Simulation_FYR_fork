"""Route A science for a single owner-launched qualification of the full cs4 study.

An external reviewed host registers and opens both independent copies, authenticates
the COM identities and enforces the stage clocks. This module cannot launch HYSYS.
The three public operations are prepare_inputs, build_producer, and qualify_reopening.
verify_qualification replays the reports without a simulator or a paid evaluation.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import sys
import time
from contextlib import ExitStack, contextmanager
from copy import deepcopy
from importlib.metadata import version
from pathlib import Path
from types import SimpleNamespace
from uuid import UUID, uuid5

from sketch2sim.optim import (
    base_store,
    base_store_evidence,
    basis_check,
    completion_exec,
    completion_run,
    gate,
    spec_manifest,
)
from sketch2sim.optim import (
    m2_run6_evidence as plan_evidence,
)
from sketch2sim.optim import specification as sp
from sketch2sim.optim import specification_exec as sx
from sketch2sim.optim.design_basis import load_design_basis
from sketch2sim.optim.hysys.com_facts import load_registry
from sketch2sim.optim.m2_invocation import safe, stable_reader
from sketch2sim.optim.register import parse_register
from sketch2sim.optim.settings import loader
from sketch2sim.optim.settings.catalogue import UTILITY_RULES
from sketch2sim.optim.variables import parse_variables
from tools.hysys_probes import hysys_cs4_run6_conditioned_d1 as science

PROFILE = "cs4-full-study-2a-route-a-v1"
ROOT = Path(__file__).resolve().parents[2]
STUDY = ROOT / "runs/cs4_full_study"
M1 = ROOT / "runs/m1_cs4"
D0_ID = "20261128T223211Z-aa7563"
MANIFEST_SHA = "c51f0b0d4b293a28377735d5ec399b25f828742494253d9f2fc2126b7f417cb3"
ARGUMENTS_SHA = "53e238a0fcb97d015d1567cb428a2707e1b94652c713b8271a87ee0b3dbd0a0e"
STUDY_REGISTER_SHA = "14dce34fb0e046eb7a79ffeda0cba298413890a2822f78feacc899f83fbc6e81"
RUN6_SCIENCE_SHA = "ef210572c1aff8818faf4ce36138e2c9634683c4599817d96d0fa0da38da8d99"
PINS = {
    **science.SCIENCE_INPUT_PINS,
    **science.HELPER_PINS,
    "register": STUDY_REGISTER_SHA,
    "manifest": "30a2a5b075c87be314574144c5bf9d057ed6590894f6e8827f4cfe5faaa55484",
    "variables": "745ab5815aa2c9d72a49a71777f8c5cee02309213ef164fb2dfd5085a43b1694",
    "registry": "893bfd1ae7dee9dad1571d3b0fdc4877758a424446408229beb6b8a918a2bc41",
    "fork": "e4286f9fd70c3d36e7adf35406033e4e0a1579e682e395fcef9733351642d2ec",
    "unit_view": "57a5750155791aa7d508e1a4afe5d63679cbdfafc7fc90d6cb41d03b4c1c6171",
    "topology": "fe912f17d1f4d47b859edc64b2e14f0c87874fba4c142bb91b51033cff9e1fa5",
    "opening_journal": "13b23fbf052304cd89653fe8ed70bad60c99510f203fca44be445845a773f176",
    "run6_source": RUN6_SCIENCE_SHA,
    "linked_source": "8599180cb8f5a0ce7944daf0a49db005602fa69634d80ec3aafc2edc269140ab",
    "reference": science.P16_HASH,
}
# Actual prospective full-study plan and its pure calculator, independently reproducible
# before the owner paste. The permanent base-key formula does not include this witness.
REGISTERED_PLAN_SHA = "ad05beb0a5ab3ca7b47297d4a9155a5ba162a323790b0afe647b36192147bc6c"
PLAN_MATERIALS = (
    "case",
    "d0",
    "basis",
    "register",
    "completion",
    "manifest",
    "registry",
    "workbook",
)
PLAN_SOURCES = {
    **plan_evidence.PLANNER_RELEASE,
    "sketch2sim/optim/hysys/com_facts.py": "587547cf091b30dac6f75a3d733f30e7f67872500756f8d148137ea405ade663",
    "sketch2sim/optim/settings/capex_inputs.py": "3fddd4fc37a3513b6a8d55b72317e9ee770120f493ab6f83097f67e6146906b7",
    "sketch2sim/optim/settings/catalogue.py": "1ac6d005f3d223813c35ec31d891148ee08865b4873debd4bae4efdb76c61eaf",
    "sketch2sim/optim/m2_invocation.py": "d11464deea5c7a779fde68fcfc2b229bbda7b3a4f7088ea8944e58ce8e7480ba",
    "sketch2sim/optim/m2_run6_evidence.py": "9d7461b21a2052f20964efc185ca0ebdc60b8821e2779a28ea414d989dabd93e",
}
# All children are sublimits of these windows. The owner owns the wall clock.
STAGE_SECONDS = {
    "preflight": 155,
    "route_a_custody": 120,
    "start": 582,
    "producer_open": 330,
    "build": 4940,
    "producer_close": 120,
    "saved_custody": 120,
    "reopen": 330,
    "reopened_endpoint": 650,
    "move_held": 120,
    "move_release": 330,
    "move_reads": 360,
    "restore_held": 120,
    "restore_release": 330,
    "restore_reads": 360,
    "reopened_close": 120,
    "quit": 580,
    "postflight": 155,
}
SUBSTAGE_SECONDS = {
    "d0_recheck": 120,
    "baseline": 120,
    "hot": 330,
    "return": 330,
    "producer_endpoint": 120,
    "producer_c31": 120,
    "producer_evidence": 50,
    "reopen_endpoint": 360,
    "reopen_controls": 120,
    "reopen_c31": 120,
    "reopen_evidence": 50,
}
# Full native set inventory on Run 6's unchanged Run 2 D0 opening.
D0_COLUMN_SPECS = {
    "T-101": {
        "Benzene Purity": "clmcompfracspec",
        "Benzene Recovery": "clmcomprecoveryspec",
        "Btms Prod Rate": "clmdrawspec",
        "Distillate Rate": "clmdrawspec",
        "Ovhd Vap Rate": "clmdrawspec",
        "Reflux Rate": "clmliquidflowspec",
        "Reflux Ratio": "clmrefluxspec",
    }
}
POINT_IDS = ("move", "restore")
PRODUCTS = ("Benzene Product", "Drum Gas", "Column Bottoms")
require = science.require


def material_paths():
    """Exact inputs the owner registers. The issued manifest is a distinct study file."""
    d0 = M1 / "d0" / D0_ID
    fixture = ROOT / "tests/optim/fixtures"
    scripts = ROOT / "tools/hysys_probes"
    attempt = STUDY / "run2a"
    return {
        "case": d0 / "completed.hsc",
        "d0": d0 / "d0_record.json",
        "fork": M1 / "fork/outputs/Toluene Hydrodealkylation.hsc",
        "unit_view": M1 / "fork/logs/step7_unit_view.json",
        "topology": M1 / "fork/logs/step9_topology.json",
        "opening_journal": scripts / "results/run2_20261128_223209.jsonl",
        "basis": fixture / "cs4_inputs/design_basis.json",
        "register": STUDY / "modelling_register.json",
        "completion": fixture / "cs4/cs4_completion.json",
        "manifest": STUDY / "spec_manifest.json",
        "variables": STUDY / "variables.json",
        "registry": attempt / "materials/hysys_com_facts.json",
        "workbook": attempt / "materials/optim_settings.xlsx",
        "run4_source": scripts / "hysys_cs4_run4_d1.py",
        "run5_source": scripts / "hysys_cs4_run5_recycle_diagnostic.py",
        "run6_source": scripts / "hysys_cs4_run6_conditioned_d1.py",
        "linked_source": scripts / "run2a_linked_controls.py",
        "p16_source": scripts / "hysys_cs4_srk_beds_oracle.py",
        "p16_journal": scripts / "results/probe16_20261129_203638.jsonl",
        "reference": attempt / "probe16_reference.json",
    }


def study_uuid(value):
    require(isinstance(value, str), "Missing registered UUID")
    ident = UUID(value)
    require(ident.version == 4 and str(ident) == value, "Invalid registered UUID")
    return value


def file_receipt(stream):
    stream.seek(0)
    before = science.file_identity(stream)
    digest = science.digest(stream.read())
    require(before == science.file_identity(stream), "File changed while read")
    return {**before, "sha256": digest}


def check_file(path, declared, sha):
    with stable_reader(path) as stream:
        actual = file_receipt(stream)
    require(
        actual == science.identity(declared) and actual["sha256"] == sha,
        f"Registered file identity or digest differs: {path.name}",
    )
    return actual


def _register(context):
    require(context.get("profile") == PROFILE, "Wrong study or route")
    registration = study_uuid(context["registration_uuid"])
    ident = context["d1_run_id"]
    require(
        isinstance(ident, str)
        and re.fullmatch(r"[0-9]{8}T[0-9]{6}Z-[0-9a-f]{6}", ident),
        "Invalid D1 producer ID",
    )
    directory = safe(STUDY / "d1" / ident)
    require(
        safe(Path(context["d1_dir"])) == directory
        and safe(Path(context["attempt_dir"])) == safe(STUDY / "run2a")
        and safe(Path(context["reference_copy"])) == material_paths()["reference"],
        "Foreign output or numerical reference",
    )
    return registration, ident, directory


def _opening(context, data, phase, producer=None):
    registration, ident, directory = _register(context)
    require(
        data.active and (registration, ident, directory) == data.registration,
        "Input hold closed or foreign producer registration",
    )
    materials = context["materials"]
    require(
        isinstance(materials, dict)
        and set(materials) == set(data.files)
        and all(
            Path(materials[k]["path"]) == data.paths[k]
            and science.same(science.identity(materials[k]), v)
            for k, v in data.files.items()
        ),
        "Opening does not identify the held registered materials",
    )
    require(
        context["phase"] == phase and phase in ("producer", "reopened"),
        "Wrong scientific phase",
    )
    opening = study_uuid(context["opening_id"])
    require(opening != registration, "Case opening and registration share an identity")
    expected_path = (
        STUDY
        / "run2a"
        / ("d0_copy.hsc" if phase == "producer" else "persistence/reopen_check.hsc")
    )
    require(
        safe(Path(context["opened_path"])) == safe(expected_path),
        "Wrong native work copy",
    )
    source = (
        data.files["case"]
        if phase == "producer"
        else producer["d1_outputs"]["base.hsc"]
    )
    require(
        science.same(source, science.identity(context["source_case_identity"])),
        "Unrelated opening source",
    )
    if phase == "reopened":
        require(
            producer["registration_uuid"] == registration
            and producer["d1_run_id"] == ident
            and producer["opening_id"] != opening,
            "Wrong producer or reused opening identity",
        )
        check_file(directory / "base.hsc", source, source["sha256"])
    opened = check_file(expected_path, context["open_identity"], source["sha256"])
    require(
        source["size"] == opened["size"]
        and (source["device"], source["file_id"])
        != (opened["device"], opened["file_id"]),
        "Opening must be an independent, byte-identical copy",
    )
    return {
        "profile": PROFILE,
        "registration_uuid": registration,
        "d1_run_id": ident,
        "phase": phase,
        "opening_id": opening,
        "d1_dir": str(directory),
        "opened_path": str(expected_path),
        "open_identity": opened,
        "source_case_identity": source,
        "saved_case_path": str(directory / "base.hsc"),
    }


def _custody(raw, manifest, block, basis, utilities):
    d0 = json.loads(raw["d0"])
    original = d0["inputs"]
    sha = original["hashes"]
    completed = d0["completed_case"]
    arguments = spec_manifest.d0_arguments(
        manifest, energy_units=block.energy_units, utilities=utilities
    )
    expected_basis = {
        "components_required": list(basis.components.required),
        "property_package": basis.property_package.name,
    }
    require(
        d0["run_id"] == D0_ID
        and d0["run_name"] == "m1_cs4"
        and original["case_path"] == "fork/outputs/Toluene Hydrodealkylation.hsc"
        and original["d0_version"] == completion_run.D0_VERSION
        and Path(completed["path"]) == Path("d0") / D0_ID / "completed.hsc"
        and completed["size"] == len(raw["case"])
        and completed["sha256"] == PINS["case"],
        "D0 completed-case record, producer or version differs",
    )
    observed = {
        "case": science.digest(raw["fork"]),
        "unit_view": science.digest(raw["unit_view"]),
        "topology": science.digest(raw["topology"]),
        "completion_block": block.sha256,
        "design_basis": completion_run.canonical_sha256(expected_basis),
        "arguments": completion_run.canonical_sha256(arguments),
    }
    require(
        sha == observed
        and original["arguments"] == arguments
        and original["design_basis"] == expected_basis
        and sha["arguments"] == ARGUMENTS_SHA
        and original["sha256"]
        == completion_run.canonical_sha256(
            {"inputs": observed, "d0_version": completion_run.D0_VERSION}
        ),
        "D0 arguments, design basis, original fork or IR do not match the approved study",
    )
    paths = material_paths()
    streams = base_store_evidence._opening(
        raw["opening_journal"], d0, paths["d0"], paths["fork"]
    )
    names = base_store.resolved_names(
        json.loads(raw["unit_view"]), json.loads(raw["topology"]), streams
    )
    key = base_store._key(
        sha["case"],
        names,
        manifest.manifest_sha256,
        original["d0_version"],
        science.D1_VERSION,
    )
    return d0, {
        "d0_run_id": D0_ID,
        "d0_hashes": observed,
        "d0_input_key": original["sha256"],
        "resolved_names": names,
        "key_inputs": key,
        "candidate_base_key": science.digest(spec_manifest.canonical_json(key)),
    }


def _plan_release(locks, paths, files):
    """Hold the reviewed planning sources and record each of the eight actual inputs."""
    sources = {}
    for rel, expected in PLAN_SOURCES.items():
        source = locks.enter_context(stable_reader(safe(ROOT / rel)))
        actual = science.digest(source.read())
        require(
            actual == expected,
            "Different Run 2a plan calculator or planning source: " + rel,
        )
        sources[rel] = actual
    libraries = {name: version(name) for name in plan_evidence.PLANNER_LIBRARIES}
    python = ".".join(str(v) for v in sys.version_info[:3])
    require(
        sys.implementation.name == "cpython"
        and python == "3.13.17"
        and sys.maxsize.bit_length() == 63
        and libraries == plan_evidence.PLANNER_LIBRARIES,
        "Different Run 2a plan runtime",
    )
    return {
        "calculator": "sketch2sim.optim.m2_run6_evidence.plan_sha256",
        "sources": sources,
        "runtime": {
            "implementation": sys.implementation.name,
            "python": python,
            "bits": sys.maxsize.bit_length() + 1,
            "libraries": libraries,
        },
        "materials": {
            key: {"path": str(paths[key]), **files[key]} for key in PLAN_MATERIALS
        },
    }


def _checked_plan(data):
    plan = data.plan
    require(
        type(plan) is sp.D1Plan
        and plan_evidence.plan_sha256(plan)
        == data.proof["registered_plan_sha256"]
        == REGISTERED_PLAN_SHA,
        "The consumed full D1 plan differs from the registered Run 2a plan",
    )
    return plan


@contextmanager
def prepare_inputs(context):
    """Hold every source by Windows file identity until all its consumers have returned."""
    registration = _register(context)
    paths = material_paths()
    materials = context["materials"]
    require(
        set(materials) == set(paths) == set(PINS),
        "Incomplete or extra Route A material roster",
    )
    with ExitStack() as locks:
        files, raw = {}, {}
        for key, path in paths.items():
            item = materials[key]
            require(
                Path(item["path"]) == path,
                "Wrong registered " + key + " path",
            )
            stream = locks.enter_context(stable_reader(path))
            info = file_receipt(stream)
            require(
                info == science.identity(item) and info["sha256"] == PINS[key],
                "Wrong material: " + key,
            )
            files[key] = info
            stream.seek(0)
            raw[key] = stream.read()
        plan_release = _plan_release(locks, paths, files)
        manifest = json.loads(raw["manifest"])
        spec = spec_manifest.parse_manifest(manifest)
        require(
            spec.manifest_sha256 == MANIFEST_SHA, "Foreign or one-use study manifest"
        )
        completion = json.loads(raw["completion"])
        require(
            science.same(manifest["completion"], completion), "New D0 completion block"
        )
        block = completion_run.read_block(completion)
        spec_manifest.check_completion(
            spec, beds=block.beds, tears=block.recycles, energy_units=block.energy_units
        )
        variables = json.loads(raw["variables"])
        variables_sha = science.digest(spec_manifest.canonical_json(variables))
        require(
            variables_sha
            == "3efe901b3821d451789a866f06155cf54bd58c3f385fe43a1634edc9713d79b5",
            "Wrong variables canonical digest",
        )
        catalogue = parse_variables(variables)
        require(
            len(catalogue.variables) == 9 and len(catalogue.structural_tier) == 1,
            "Nine continuous and one structural control are required",
        )
        basis = load_design_basis(paths["basis"])
        utilities = {
            row.get("utility"): {
                "hysys_utility_tag": row.get("hysys_utility_tag"),
                "needs_tag": UTILITY_RULES[row.get("utility")].needs_tag,
            }
            for row in loader.read_workbook(paths["workbook"]).wide["tbl_utilities"]
        }
        d0, proof = _custody(raw, spec, block, basis, utilities)
        proof["issued_variables_canonical_sha256"] = variables_sha
        plan = sp.plan_d1(
            manifest,
            d0,
            basis,
            product=("S15", "Benzene"),
            run3_acceptance=True,
            partial_held_stoichiometry=True,
            conditioned_cs4=True,
            registry=load_registry(paths["registry"]),
            utilities=utilities,
            case_file=paths["case"],
        )
        require(
            plan.manifest_sha256 == MANIFEST_SHA
            and plan.inputs["base_key_inputs"]["d1_version"] == science.D1_VERSION
            and plan.inputs["completed_case_sha256"] == PINS["case"],
            "Wrong D1 plan or source",
        )
        proof["registered_plan_sha256"] = plan_evidence.plan_sha256(plan)
        require(
            type(plan) is sp.D1Plan
            and proof["registered_plan_sha256"] == REGISTERED_PLAN_SHA,
            "Reconstructed full D1 plan differs from the registered Run 2a plan",
        )
        proof["plan_release"] = plan_release
        r5 = science.run5_helpers(raw["run5_source"])
        refs = science.reference(context, r5)
        oracle = sp.oracle_match_inputs(refs.record)
        off = set(
            refs.record["acceptance_tolerance"]["per_reading"]["tightened"]
        ) - set(refs.targets)
        require(
            len(off) == 22
            and set(oracle.unmapped) == off
            and not oracle.bad
            and len(oracle.readings) == 208
            and sum(v == 0 for v in oracle.tolerances.values()) == 55
            and all(
                oracle.readings[v["label"]] == v["saved"]
                and oracle.tolerances[v["label"]] == v["band"]
                for v in refs.targets.values()
            ),
            "Unregistered P16 numerical target or band",
        )
        # This is the same authenticated journal as the opening map, but its
        # post-completion reading includes disconnected and subsequently added streams.
        completed = [
            row["reading"]
            for row in map(
                json.loads, raw["opening_journal"].decode("utf-8-sig").splitlines()
            )
            if row.get("event") == "d0" and row.get("step") == "read_completed"
        ]
        require(len(completed) == 1, "Missing or ambiguous completed D0 inventory")
        historical = completed[0]
        reference_reading = completion_exec.CaseReading(
            {
                n: completion_exec.OperationReading(name=n, **v)
                for n, v in historical["operations"].items()
            },
            tuple(historical["material_streams"]),
            tuple(historical["energy_streams"]),
            tuple(historical["components"]),
            historical["property_package"],
        )
        require(
            science.same(
                completion_exec.structure_operations(reference_reading),
                d0["structure_operations"],
            ),
            "Completed Run 2 journal disagrees with the recorded D0 operation connections",
        )
        inventory = {
            "operations": completion_exec._inventory_operations(reference_reading),
            "material_streams": sorted(reference_reading.material_streams),
            "energy_streams": sorted(reference_reading.energy_streams),
            "components": list(reference_reading.components),
            "property_package": reference_reading.property_package,
        }
        proof["completed_inventory_sha256"] = science.report_sha(inventory)
        # Parse the exact owner-issued bytes held by this opening and postflight.
        # The proposal donor and the inherited 13-row D0-era fixture are not operating inputs.
        register = parse_register(json.loads(raw["register"]))
        require(
            len(register.entries) == 25,
            "Run 2a requires the complete 25-entry study register",
        )
        proof["study_modelling_register"] = {
            "path": str(paths["register"]),
            "sha256": files["register"]["sha256"],
            "entry_count": len(register.entries),
        }
        data = SimpleNamespace(
            inventory=inventory,
            active=True,
            registration=registration,
            paths=paths,
            hashes=dict(PINS),
            files=files,
            proof=proof,
            catalogue=catalogue,
            plan=plan,
            d0=d0,
            basis=basis,
            register=register,
            refs=refs,
            oracle=oracle,
            r5=r5,
            r4=science.run4_helpers(raw["run4_source"]),
            reference_copy=paths["reference"],
        )
        try:
            yield data
        finally:
            data.active = False


def _native_open(session, stamp):
    require(
        session.case is not None
        and session.case_path is not None
        and safe(Path(session.case_path)) == Path(stamp["opened_path"])
        and not session.held,
        "Scientific callback received another case or a held solver",
    )


def _check_provenance(report, stamp, data):
    require(
        report["route_a_custody"]["registered_plan_sha256"]
        == data.proof["registered_plan_sha256"]
        == REGISTERED_PLAN_SHA,
        "Scientific report identifies a different full D1 plan",
    )
    require(
        all(science.same(report[k], v) for k, v in stamp.items())
        and science.same(report["route_a_custody"], data.proof)
        and science.same(report["registered_files"], data.files),
        "Report identifies different inputs, producer or opening",
    )


C31_EVENTS = {"d0.read", "d1", "solved_bed_void_fraction"}


class _RecordedC31Calls:
    """Service the production lookup from this endpoint's native records only."""

    def __init__(self, records):
        self.records = iter(records)

    def call(self, use, _native_function, *, step="read", **context):
        row = next(self.records, None)
        signature = {"use": use, "block": "lookup", "step": step, **context}
        require(
            isinstance(row, dict)
            and "result" in row
            and science.same(
                {k: v for k, v in row.items() if k != "result"}, signature
            ),
            "C3.1 native lookup is missing, failed, out of order or names another measurement: "
            + use,
        )
        if use == "simulation_case.Flowsheet.get" or use.endswith(".Item.get"):
            require(
                isinstance(row["result"], str) and row["result"],
                "C3.1 native lookup did not resolve a handle: " + use,
            )
        return row["result"]


def _replay_c31(report, data):
    """Reapply C3.1 to the actual endpoint's operation/typed sensor readings, offline."""
    native = report["c31_native"]
    require(
        native and all(name in C31_EVENTS for name, _ in native),
        "No complete native evidence for the C3.1 endpoint",
    )
    operation_reading = _inventory_reading([r for n, r in native if n == "d0.read"])
    ops = completion_exec.structure_operations(operation_reading)
    calls = _RecordedC31Calls(r for n, r in native if n == "d1")
    # All native call functions are deliberately discarded by the recorder. The ordinary
    # D1 lookup supplies the exact operation/stream, handles, known flag, units and order.
    lookup = sx.case_lookup(SimpleNamespace(case=object()), data.plan, _recorder=calls)
    args = sp.validator_arguments(data.plan, lookup=lookup, operations=ops)
    lookup_read = args["reader"]
    cache = {}

    def read(handle):
        key = handle.model_dump_json()
        if key not in cache:
            cache[key] = lookup_read(handle)
        return cache[key]

    coverage = report["coverage"]
    bed_reads = [r for n, r in native if n == "solved_bed_void_fraction"]
    require(
        science.same(bed_reads, coverage["solved_bed_reads"]),
        "C3.1 native bed readings disagree",
    )
    unit = data.basis.reaction("HDA").kinetics.reactor.unit_id
    args.update(
        reader=read,
        void_fractions={unit: {r["bed"]: float(r["raw"]) for r in bed_reads}},
        inputs=[
            basis_check.InputRecord(path=str(data.paths[k]), sha256=data.hashes[k])
            for k in ("case", "d0", "basis", "register", "manifest", "completion")
        ],
    )
    expected = basis_check.validate(data.basis, data.register, **args).as_json()
    # R4's positive supplemental mixer and two bed records accompany the actual C3.1
    # rows. An operating mismatch was already disqualified by check_coverage.
    topology = "representation:R-101:two_beds"
    energy = ops["R-101 Quench Mixer"]["energy"]
    consumers = [n for n, op in ops.items() if "Quench Gas" in op["feeds"]]
    require(
        energy == coverage["mixer_energy_streams"] == []
        and consumers == coverage["quench_consumers"] == ["R-101 Quench Mixer"]
        and coverage["supplemental_findings"] == [],
        "C3.1 mixer evidence disagrees with the physical topology",
    )
    expected["checks"][topology].append(
        {
            "trigger": None,
            "status": "passed",
            "found": "The quench mixer has no attached energy stream and is the only Quench Gas consumer.",
        }
    )
    for r in bed_reads:
        expected["checks"][data.r4.KINETICS].append(
            {
                "trigger": None,
                "status": "passed",
                "found": f"Solved observation: {r['unit']} / {r['bed']}.VoidFraction [1] = "
                + json.dumps(r["raw"], allow_nan=False, ensure_ascii=True),
            }
        )
    # Independently verify the individual measured terms in the two R4 coverage groups.
    for ident in data.r4.INVARIANTS:
        terms = basis_check.parse_terms(
            basis_check.resolve_terms(data.d0, data.register.entry(ident).invariant.key)
        )
        found = {}
        for term in terms:
            actual = basis_check.check_term(term, read, ops)
            found[term.id] = {"status": actual.status, "detail": actual.found}
        require(
            science.same(found, coverage["terms"][ident]),
            "C3.1 term record contradicts native inputs: " + ident,
        )
    require(
        next(calls.records, None) is None, "C3.1 native evidence has an extra lookup"
    )
    require(
        science.same(expected, report["validator_report"]),
        "C3.1 dispositions or unchecked reasons contradict the independently replayed native evidence",
    )


def _validated_endpoint(report, stamp, data):
    """Recompute the 208 comparisons, gate, observed law, reactor and C3.1 from raw evidence."""
    _check_provenance(report, stamp, data)
    phase = stamp["phase"]
    require(
        report["survey"]["snapshot"]["label"] == phase + "_physical_reads",
        "Wrong physical endpoint label",
    )
    if phase == "producer":
        _validate_prewrite(report["prewrite_native"], data)
        science.check_producer(report, stamp, data)
    else:
        require(
            report["saved_case_sha256"] == stamp["source_case_identity"]["sha256"]
            and not {
                "conditioning",
                "first_release_law",
                "d1_outputs",
                "held_stoichiometry_reads",
                "recycle_test_reads",
            }.intersection(report),
            "Reopened proof borrows producer observations",
        )
    rows, problems = science.verified_survey(report["survey"], data, operational=False)
    science.endpoint_operating(report["survey"])
    core_ok = science.check_core(report, stamp, data, rows)
    basis_ok = science.check_coverage(report, data)
    if basis_ok:
        _replay_c31(report, data)
    require(
        core_ok
        and basis_ok
        and not problems
        and all(x["saved"]["within"] for x in rows),
        phase + " native comparison or C3.1 failed",
        11,
    )


def _complete_endpoint(
    stamp, context, data, session, recorder, core, extra, log, stage
):
    phase = stamp["phase"]
    science.gate_event(context, core["gate"], recorder.gate_reads, log)
    require(core["gate"]["status"] == "ok", phase + " stage-1 gate failed", 7)
    require(recorder.partial is None, phase + " endpoint has partial observations")
    log(phase + "_core_observed", {**stamp, "core": core})
    c31_native = []
    collecting = False

    def record_c31(event, record):
        nonlocal collecting
        if event == phase + "_survey":
            collecting = True
        elif event == phase + "_c31_observed":
            collecting = False
        elif collecting and event in C31_EVENTS:
            c31_native.append([event, record])
        log(event, record)

    report = {
        **stamp,
        "route_a_custody": deepcopy(data.proof),
        "registered_files": data.files,
        **science.physical_endpoint(
            session, context, data, record_c31, stage, phase, core, recorder.gate_reads
        ),
        "c31_native": c31_native,
        "law_reads": recorder.law_reads,
        **extra,
    }
    with stage(
        "producer_evidence" if phase == "producer" else "reopen_evidence", session
    ):
        # Retain failed measurements before the disqualifying comparison raises.
        log(phase + "_complete_measurements", report)
        _validated_endpoint(report, stamp, data)
        log(
            phase + "_scientific_result",
            {
                **stamp,
                "matched": 208,
                "exact": 55,
                "report_sha256": science.report_sha(report),
            },
        )
    return report


def _before(cutoff):
    require(
        type(cutoff) in (float, int) and math.isfinite(cutoff) and cutoff > 0,
        "Host did not provide a registered absolute stage deadline",
    )
    require(
        time.monotonic() < cutoff, "Registered scientific stage deadline reached", 9
    )


def _additional_failure(primary, where, secondary):
    if secondary is primary:
        return
    extras = getattr(primary, "run2a_secondary_failures", None)
    if extras is None:
        extras = []
        primary.run2a_secondary_failures = extras
    extras.append({"while": where, "error": failure_evidence(secondary)})
    try:
        print(
            "Run 2a original and secondary errors "
            + json.dumps(failure_evidence(primary), ensure_ascii=True),
            file=sys.stderr,
            flush=True,
        )
    except Exception:
        # Even if stderr is unavailable, the raised original retains its diagnostic list.
        pass


def _attempt(primary, where, operation):
    """Make a best-effort diagnostic/cleanup call without replacing a native failure."""
    try:
        operation()
    except Exception as secondary:
        _additional_failure(primary, where, secondary)


def _bounded(host_stage):
    active = []
    windows = {**STAGE_SECONDS, **SUBSTAGE_SECONDS}

    @contextmanager
    def checked(name, session):
        primary = None
        try:
            with host_stage(name, session) as cutoff:
                try:
                    _before(cutoff)
                    require(
                        name in windows
                        and cutoff - time.monotonic() <= windows[name]
                        and (not active or cutoff <= active[-1]),
                        "Registered scientific stage deadline exceeds its parent or allowance",
                    )
                    active.append(cutoff)
                    try:
                        yield cutoff
                        _before(cutoff)
                    finally:
                        active.pop()
                except Exception as error:
                    primary = error
                    raise
        except Exception as cleanup:
            if primary is not None and cleanup is not primary:
                _additional_failure(primary, "leaving stage " + name, cleanup)
                raise primary
            raise
        if primary is not None:
            raise primary
        _before(cutoff)

    return checked


class _ScienceJournal:
    """Commit the exact ordered scientific channel while it is emitted to the external logger."""

    def __init__(self, write=None):
        self.write = write
        self.digest = hashlib.sha256()
        self.count = 0

    def __call__(self, name, value):
        primary = sys.exc_info()[1]
        try:
            raw = (
                json.dumps(
                    [name, value],
                    sort_keys=True,
                    separators=(",", ":"),
                    ensure_ascii=True,
                    allow_nan=False,
                ).encode("ascii")
                + b"\n"
            )
            if self.write is not None:
                self.write(name, value)
        except Exception as secondary:
            if primary is not None and secondary is not primary:
                _additional_failure(primary, "writing " + name, secondary)
                raise primary
            raise
        self.digest.update(raw)
        self.count += 1

    def receipt(self):
        return {"count": self.count, "sha256": self.digest.hexdigest()}


def build_producer(session, *, context, data, log, stage):
    """Build D1 once on a native D0 copy already opened and authenticated by the host."""
    trace = _ScienceJournal(log)
    bounded = _bounded(stage)
    try:
        with bounded("build", session):
            report = _produce(session, context, data, trace, bounded)
    except Exception as error:
        _attempt(
            error,
            "recording producer failure",
            lambda first=error: trace("producer_first_error", failure_evidence(first)),
        )
        raise
    return {**report, "science_journal": trace.receipt()}


def _produce(session, context, data, log, stage):
    stamp = _opening(context, data, "producer")
    _native_open(session, stamp)
    directory = Path(stamp["d1_dir"])
    with stage("d0_recheck", session):
        require(not directory.exists(), "D1 producer directory is already occupied")
        prewrite = []

        def before_d1(name, record):
            prewrite.append([name, record])
            log("producer_d0/" + name, record)

        data.r4.recheck(session, data, before_d1)
        _validate_prewrite(prewrite, data)
        log("route_a_d0_verified", {**stamp, "custody": data.proof})
        plant = science.plant_for(data, context, log)
    recorder = science.Journal(log, "producer")
    moves = []

    def condition(current, request):
        require(
            current is session and not moves, "Duplicate or foreign producer excursion"
        )
        evidence = science.condition(
            current,
            request,
            context=context,
            data=data,
            plant=plant,
            log=log,
            stage=stage,
            evidence_type=sx.ConditioningEvidence,
        )
        moves.append(evidence)
        return evidence

    control = sx.CS4Conditioning(
        registration_uuid=stamp["registration_uuid"],
        opened_path=stamp["opened_path"],
        reference_copy=data.reference_copy,
        observe=condition,
    )
    try:
        result = sx.run_d1(
            session,
            _checked_plan(data),
            out_dir=directory,
            timeouts=science.timeouts(),
            log=recorder,
            conditioning=control,
        )
    except Exception as error:
        _attempt(
            error,
            "collecting interrupted D1 outputs",
            lambda: log("d1_outputs_at_interruption", science.output_files(directory)),
        )
        _attempt(
            error,
            "recording D1 interruption",
            lambda first=error: recorder.interrupted(context, first),
        )
        raise
    artifacts = science.output_files(directory)
    log("d1_outputs_at_return", {"producer": stamp, "files": artifacts})
    if result.status != "ok":
        log(
            "producer_stopped",
            {
                **stamp,
                "status": result.status,
                "verdict": result.verdict,
                "failure_label": result.failure_label,
                "law_reads": recorder.law_reads,
                "gate_reads": recorder.gate_reads,
            },
        )
        raise science.ScienceStop(
            "D1 incomplete or stopped: " + str(result.failure_label),
            10 if result.verdict == "incomplete" or result.base_case is not None else 7,
        )
    require(
        result.base_case == directory / "base.hsc"
        and len(moves) == 1
        and len(artifacts) == 5,
        "Expected one conditioned D1 producer with all five outputs",
    )
    rec = science.read_output(directory, artifacts, "d1_record.json")
    match = science.read_output(directory, artifacts, "match_report.json")
    core = {
        k: match[k]
        for k in (
            "registration_uuid",
            "run_id",
            "phase",
            "opened_path",
            "observed_law",
            "void_fractions",
            "reactor_inputs",
            "reactor_check",
        )
    }
    core.update(
        gate=science.read_output(directory, artifacts, "gate_record.json"),
        match_report=match,
    )
    evidence = moves[0]
    return _complete_endpoint(
        stamp,
        context,
        data,
        session,
        recorder,
        core,
        {
            "prewrite_native": prewrite,
            "held_stoichiometry_reads": recorder.held_reads,
            "recycle_test_reads": recorder.closure_reads,
            "conditioning": {
                k: getattr(evidence, k)
                for k in ("baseline", "hot_move", "return_move", "returned")
            },
            "first_release_law": rec["observed_law"],
            "d1_outputs": artifacts,
            "saved_case_sha256": artifacts["base.hsc"]["sha256"],
        },
        log,
        stage,
    )


def _observe_reopening(
    session, stamp, context, data, log, stage, producer, producer_context
):
    recorder = science.Journal(log, "reopened")
    with stage("reopen_endpoint", session):
        consumed_plan = _checked_plan(data)
        original = _opening(producer_context, data, "producer")
        _validated_endpoint(producer, original, data)
        try:
            core = sx.observe_d1_endpoint(
                session,
                consumed_plan,
                registration_uuid=stamp["registration_uuid"],
                run_id=stamp["d1_run_id"],
                opened_path=stamp["opened_path"],
                reference_copy=data.reference_copy,
                phase="reopened",
                timeouts=science.timeouts(),
                log=recorder,
            )
        except Exception as error:
            _attempt(
                error,
                "recording reopened D1 interruption",
                lambda first=error: recorder.interrupted(context, first),
            )
            raise
    return _complete_endpoint(
        stamp,
        context,
        data,
        session,
        recorder,
        core,
        {"saved_case_sha256": stamp["source_case_identity"]["sha256"]},
        log,
        stage,
    )


def _flag(value):
    require(
        type(value) is bool or (type(value) is int and value in (0, -1, 1)),
        "Missing or malformed native Boolean",
    )
    return bool(value)


def _on_time(cutoff, call):
    _before(cutoff)
    result = call()
    _before(cutoff)
    return result


def _operating(case, column_name, cutoff):
    fs = _on_time(cutoff, lambda: case.Flowsheet)
    column = _on_time(cutoff, lambda: fs.Operations.Item(column_name).ColumnFlowsheet)
    flows = {
        n: _on_time(
            cutoff, lambda: fs.MaterialStreams.Item(n).MolarFlow.GetValue("kgmole/h")
        )
        for n in PRODUCTS
    }
    require(
        all(type(x) in (float, int) and math.isfinite(x) for x in flows.values()),
        "Missing T-101 product flow",
    )
    return {
        "can_solve": _flag(_on_time(cutoff, lambda: case.Solver.CanSolve)),
        "is_solving": _flag(_on_time(cutoff, lambda: case.Solver.IsSolving)),
        "column_converged": _flag(_on_time(cutoff, lambda: column.CfsConverged)),
        "product_kmol_h": flows,
        "recycles": {
            n: _on_time(cutoff, lambda: fs.Operations.Item(n).RecycleConvergence)
            for n in science.RECYCLES
        },
    }


def _needs_tower(row):
    require(
        set(row["product_kmol_h"]) == set(PRODUCTS)
        and all(
            type(v) in (int, float) and math.isfinite(v)
            for v in row["product_kmol_h"].values()
        )
        and type(row["column_converged"]) is bool,
        "Incomplete tower trigger",
    )
    return not row["column_converged"] or any(
        v <= -32766 for v in row["product_kmol_h"].values()
    )


def _check_release(row):
    before, after = row["after_release"], row["settled"]
    for obs in (before, after):
        require(
            obs["can_solve"] is True and obs["is_solving"] is False,
            "Solver was not free and idle",
            7,
        )
    require(
        row["ran_tower"] is _needs_tower(before)
        and (row["ran_tower"] or science.same(before, after)),
        "Tower invocation differs from its observed trigger",
    )
    require(
        not _needs_tower(after)
        and set(after["recycles"]) == set(science.RECYCLES)
        and all(type(v) is int and v == 1 for v in after["recycles"].values()),
        "Missing or unconverged column, product or recycle",
        7,
    )


def _wait_free(case, cutoff):
    while time.monotonic() < cutoff:
        if not _flag(_on_time(cutoff, lambda: case.Solver.IsSolving)):
            require(
                _flag(_on_time(cutoff, lambda: case.Solver.CanSolve)),
                "Solver remained held after release",
                7,
            )
            return
        time.sleep(min(0.10, max(0, cutoff - time.monotonic())))
    raise science.ScienceStop(
        "Linked control failed its release/quiescence deadline", 9
    )


def _release(session, cutoff, column_name, log):
    _on_time(cutoff, session.release)
    _wait_free(session.case, cutoff)
    before = _operating(session.case, column_name, cutoff)
    _on_time(cutoff, lambda: log("after_linked_release", before))
    run_tower = _needs_tower(before)
    if run_tower:
        tower = _on_time(
            cutoff,
            lambda: session.case.Flowsheet.Operations.Item(column_name).ColumnFlowsheet,
        )
        _on_time(cutoff, tower.Run)
        _wait_free(session.case, cutoff)
    after = _operating(session.case, column_name, cutoff) if run_tower else before
    evidence = {"after_release": before, "ran_tower": run_tower, "settled": after}
    _on_time(cutoff, lambda: log("after_linked_tower_check", evidence))
    _check_release(evidence)
    _before(cutoff)
    return evidence


def _point_gate(session, data, phase, log, cutoff):
    rows = []

    def collect(event, record):
        rows.append(record)
        log("gate_native", record)

    def remaining_read():
        _before(cutoff)
        return session.deadline(min(120, cutoff - time.monotonic()))

    recorder = sx._Recorder(collect)
    gate_record = gate.run_gate(
        lookup=sx.case_lookup(session, data.plan, _recorder=recorder),
        solver=sx._SeenSolver(recorder, lambda: session.case),
        inputs=data.plan.gate_inputs,
        read_guard=remaining_read,
    )
    log("gate", gate_record)
    _check_gate(gate_record, rows, data)
    return {"record": gate_record, "native_reads": rows}


def _check_gate(record, rows, data):
    require(
        data.r4.stage1_shape(record, data.plan.gate_inputs),
        "Malformed point stage-1 record",
    )
    require(
        record["status"] == "ok" and record["failure_label"] is None,
        "Linked point failed stage 1",
        7,
    )
    require(
        len(rows) == science.GATE_READ_COUNT
        and all(
            r.get("block") == "lookup" and "result" in r and "error" not in r
            for r in rows
        ),
        "Incomplete fresh linked stage-1 reads",
    )
    signatures = [
        {k: v for k, v in r.items() if k not in {"block", "result"}} for r in rows
    ]
    require(
        science.report_sha(signatures) == science.GATE_ROSTER_SHA,
        "Unregistered stage-1 signatures",
    )
    data.r4.checked_gate_observations(
        record,
        data.plan,
        SimpleNamespace(gate_reads=rows, last_native_failure_gate=None),
    )


def _linked_adapter():
    from tools.hysys_probes import run2a_linked_controls

    return run2a_linked_controls


def _point_token(stamp, phase):
    return str(uuid5(UUID(stamp["opening_id"]), PROFILE + "/" + phase))


def _point(session, context, stamp, data, phase, log, stage):
    controls = _linked_adapter()
    ids = {"opening_id": stamp["opening_id"], "attempt_id": _point_token(stamp, phase)}
    ticket = None

    def event(name, record):
        _on_time(
            cutoff, lambda: log(phase + "/" + name, {**ids, "measurement": record})
        )

    try:
        with stage(phase + "_held", session) as cutoff:
            _on_time(cutoff, lambda: _native_open(session, stamp))
            _on_time(cutoff, session.hold)
            require(
                _flag(_on_time(cutoff, lambda: session.case.Solver.CanSolve)) is False,
                "Linked write hold failed",
                7,
            )
            ticket = _on_time(
                cutoff,
                lambda: controls.apply_point(
                    session.case, data.catalogue, phase=phase, **ids
                ),
            )
            event("held", ticket.held)
        with stage(phase + "_release", session) as cutoff:
            release = _release(
                session,
                cutoff,
                data.plan.column,
                event,
            )
        with stage(phase + "_reads", session) as cutoff:
            gate_evidence = _on_time(
                cutoff, lambda: _point_gate(session, data, phase, event, cutoff)
            )
            observed = _on_time(
                cutoff, lambda: controls.inspect_point(session.case, ticket, **ids)
            )
            event("settled", observed)
            controls.verify_point_evidence(
                ticket.held, observed, data.catalogue, phase=phase, **ids
            )
            result = {
                "phase": phase,
                **ids,
                "held": ticket.held,
                "settled": observed,
                "release": release,
                "stage1": gate_evidence,
            }
            if phase == "restore":
                plant = _on_time(
                    cutoff, lambda: science.plant_for(data, context, event)
                )
                result["restored_reference"] = science.survey(
                    plant,
                    session.case,
                    "restored_physical_reads",
                    data.refs,
                    data.r5,
                    event,
                )
                _before(cutoff)
                _check_restored(result["restored_reference"], data)
            event("point_complete", result)
            _before(cutoff)
            return result
    except Exception as error:
        failure = {
            **failure_evidence(error),
            "native_evidence": getattr(error, "evidence", None),
            "held": None if ticket is None else ticket.held,
        }
        # A stopped receipt is allowed after the operating deadline. It is always non-accepting.
        _attempt(
            error,
            "recording " + phase + " failure",
            lambda: log(phase + "/point_stopped", {**ids, "measurement": failure}),
        )
        raise


def _check_restored(survey, data):
    require(
        survey["snapshot"].get("label") == "restored_physical_reads",
        "Wrong restored observation",
    )
    rows, _ = science.verified_survey(survey, data, operational=True)
    require(
        all(row["saved"]["within"] for row in rows),
        "Restored state failed a P16 band",
        11,
    )


def qualify_reopening(
    session, *, producer, producer_context, context, data, log, stage
):
    """Read the unopened-by-science saved copy before any experiment, then move and restore it."""
    trace = _ScienceJournal(log)
    bounded = _bounded(stage)
    try:
        result = _qualify_reopening(
            session, producer, producer_context, context, data, trace, bounded
        )
    except Exception as error:
        _attempt(
            error,
            "recording reopened failure",
            lambda first=error: trace("reopened_first_error", failure_evidence(first)),
        )
        raise
    return {**result, "science_journal": trace.receipt()}


def _qualify_reopening(session, producer, producer_context, context, data, log, stage):
    with stage("reopened_endpoint", session):
        stamp = _opening(context, data, "reopened", producer)
        _native_open(session, stamp)
        producer_digest = science.report_sha(producer)
        report = _observe_reopening(
            session, stamp, context, data, log, stage, producer, producer_context
        )
    points = []
    for phase in POINT_IDS:
        points.append(_point(session, context, stamp, data, phase, log, stage))
    return {
        "profile": PROFILE,
        "registration_uuid": stamp["registration_uuid"],
        "d1_run_id": stamp["d1_run_id"],
        "producer_report_sha256": producer_digest,
        "reopened": report,
        "points": points,
        "D1.2": {"invoked": False, "edits": 0},
        "paid_evaluations": 0,
    }


def verify_qualification(
    producer, qualification, *, producer_context, reopened_context, data, journal
):
    """Authenticate complete native reports at postflight, independently of their claimed result."""
    _checked_plan(data)
    first = _opening(producer_context, data, "producer")
    second = _opening(reopened_context, data, "reopened", producer)
    _validated_endpoint(producer, first, data)
    _validated_endpoint(qualification["reopened"], second, data)
    require(
        qualification["profile"] == PROFILE
        and qualification["registration_uuid"] == first["registration_uuid"]
        and qualification["d1_run_id"] == first["d1_run_id"]
        and qualification["producer_report_sha256"] == science.report_sha(producer)
        and science.same(qualification["D1.2"], {"invoked": False, "edits": 0})
        and type(qualification["paid_evaluations"]) is int
        and qualification["paid_evaluations"] == 0,
        "Different producer/study, D1.2 edit, or paid evaluation receipt",
    )
    points = qualification["points"]
    require(
        isinstance(points, list) and [p["phase"] for p in points] == list(POINT_IDS),
        "Linked controls missing, repeated or reordered",
    )
    controls = _linked_adapter()
    for phase, point in zip(POINT_IDS, points, strict=True):
        ids = {
            "attempt_id": _point_token(second, phase),
            "opening_id": second["opening_id"],
        }
        require(
            all(point[k] == v for k, v in ids.items())
            and (("restored_reference" in point) == (phase == "restore")),
            "Foreign point or reused restored evidence",
        )
        _check_release(point["release"])
        _check_gate(point["stage1"]["record"], point["stage1"]["native_reads"], data)
        controls.verify_point_evidence(
            point["held"], point["settled"], data.catalogue, phase=phase, **ids
        )
    _check_restored(points[-1]["restored_reference"], data)
    _verify_witnesses(journal, producer, qualification)
    return {
        "scientific_result": "qualified",
        "profile": PROFILE,
        "registration_uuid": first["registration_uuid"],
        "d1_run_id": first["d1_run_id"],
        "saved_case_sha256": producer["saved_case_sha256"],
        "candidate_base_key": data.proof["candidate_base_key"],
        "paid_evaluations": 0,
    }


def _verify_witnesses(journal, producer, qualification):
    """Compare reports with the independently retained, ordered scientific events of this registration."""
    journal = list(journal)
    # Each receipt was computed in the original worker, including each ancillary
    # COM reading in order. The original reports and journal are separately
    # authenticated and opened read-only by the owner's postflight reader.
    trace = _ScienceJournal()
    phase = "producer"
    replay = science.Journal(lambda *_: None, phase)
    c31_native = None
    for name, record in journal:
        require(
            isinstance(name, str)
            and isinstance(record, dict)
            and not name.endswith(
                (
                    "_first_error",
                    "_stopped",
                    "_interrupted",
                    "_incomplete",
                    "_at_interruption",
                    "_deadline",
                    "_timeout",
                    "_timed_out",
                    "_time_out",
                    "_late",
                )
            )
            and name != "d1_endpoint_partial",
            "An interrupted scientific journal cannot establish qualification",
        )
        trace(name, record)
        replay(name, record)
        if name == phase + "_survey":
            c31_native = []
        elif name == phase + "_c31_observed":
            endpoint = producer if phase == "producer" else qualification["reopened"]
            require(
                c31_native is not None
                and science.same(c31_native, endpoint["c31_native"]),
                "Endpoint C3.1 journal witnesses differ from the physical reads used in replay",
            )
            c31_native = None
        elif c31_native is not None and name in C31_EVENTS:
            c31_native.append([name, record])
        if name in ("producer_scientific_result", "reopened_scientific_result"):
            endpoint = producer if phase == "producer" else qualification["reopened"]
            require(
                name == phase + "_scientific_result"
                and replay.partial is None
                and science.same(replay.gate_reads, endpoint["gate_reads"])
                and science.same(replay.law_reads, endpoint["law_reads"])
                and science.same(
                    replay.held_reads, endpoint.get("held_stoichiometry_reads", [])
                )
                and science.same(
                    replay.closure_reads, endpoint.get("recycle_test_reads", [])
                ),
                "Native journal witnesses contradict the endpoint gate or observed law",
            )
            if phase == "producer":
                require(
                    science.same(trace.receipt(), producer["science_journal"]),
                    "Producer journal witnesses do not match the registered source",
                )
                trace = _ScienceJournal()
                phase = "reopened"
                replay = science.Journal(lambda *_: None, phase)
    require(
        phase == "reopened"
        and science.same(trace.receipt(), qualification["science_journal"]),
        "Reopened or linked journal witnesses do not match the registered source",
    )

    reopened = qualification["reopened"]
    producer = {key: val for key, val in producer.items() if key != "science_journal"}
    expected = [
        ("producer_d0/" + name, record) for name, record in producer["prewrite_native"]
    ]
    stamp_fields = (
        "profile",
        "registration_uuid",
        "d1_run_id",
        "phase",
        "opening_id",
        "d1_dir",
        "opened_path",
        "open_identity",
        "source_case_identity",
        "saved_case_path",
    )
    first_stamp = {key: producer[key] for key in stamp_fields}
    condition = producer["conditioning"]
    expected += [
        (
            "route_a_d0_verified",
            {**first_stamp, "custody": producer["route_a_custody"]},
        ),
        ("baseline", condition["baseline"]),
        (
            "tower_trigger",
            {"label": "move T 605.0", **condition["hot_move"]["tower_trigger"]},
        ),
        ("hot_checkpoint", condition["hot_move"]),
        (
            "tower_trigger",
            {"label": "move T 600.0", **condition["return_move"]["tower_trigger"]},
        ),
        ("return_checkpoint", condition["return_move"]),
        ("returned", condition["returned"]),
        (
            "d1_outputs_at_return",
            {"producer": first_stamp, "files": producer["d1_outputs"]},
        ),
    ]
    for role, report in (("producer", producer), ("reopened", reopened)):
        stamp = {key: report[key] for key in stamp_fields}
        observed = science.event_identity(stamp)
        expected.extend(
            [
                (
                    role + "_gate_observed",
                    {
                        **observed,
                        "gate": report["core"]["gate"],
                        "gate_read_count": len(report["gate_reads"]),
                        "gate_reads_sha256": science.report_sha(report["gate_reads"]),
                    },
                ),
                (role + "_core_observed", {**stamp, "core": report["core"]}),
                (role + "_physical_reads", report["survey"]),
                (role + "_survey", {**observed, "survey": report["survey"]}),
                (
                    role + "_c31_observed",
                    {
                        **observed,
                        "validator_report": report["validator_report"],
                        "coverage": report["coverage"],
                    },
                ),
                (role + "_complete_measurements", report),
                (
                    role + "_scientific_result",
                    {
                        "matched": 208,
                        "exact": 55,
                        "report_sha256": science.report_sha(report),
                        **stamp,
                    },
                ),
            ]
        )
    for point in qualification["points"]:
        phase = point["phase"]
        ids = {k: point[k] for k in ("opening_id", "attempt_id")}
        for name, raw in (
            ("held", point["held"]),
            ("after_linked_release", point["release"]["after_release"]),
            ("after_linked_tower_check", point["release"]),
            *(("gate_native", v) for v in point["stage1"]["native_reads"]),
            ("gate", point["stage1"]["record"]),
            ("settled", point["settled"]),
        ):
            expected.append((phase + "/" + name, {**ids, "measurement": raw}))
        if phase == "restore":
            expected.append(
                (
                    "restore/restored_physical_reads",
                    {**ids, "measurement": point["restored_reference"]},
                )
            )
        expected.append((phase + "/point_complete", {**ids, "measurement": point}))
    names = {name for name, _ in expected}
    observed = [(name, value) for name, value in journal if name in names]
    require(
        len(observed) == len(expected)
        and all(
            a == c and science.same(b, d)
            for (a, b), (c, d) in zip(observed, expected, strict=True)
        ),
        "Missing, different or out-of-order frozen scientific journal witnesses",
    )


def _inventory_reading(events):
    """Rebuild the normal completed-case reading from its recorded native calls."""
    raw = {}
    for record in events:
        if "read" in record:
            key = record["read"]
            require(
                key not in raw and "value" in record,
                "Incomplete or repeated D0 inventory member",
            )
            raw[key] = record["value"]
        else:
            require(record["result"] == "ok", "D0 navigation failed")

    inventory_fields = {
        "Operations.Names",
        "EnergyStreams.Names",
        "MaterialStreams.Names",
        "Components.Names",
        "PropertyPackageName",
    }
    require(
        set(raw)
        == inventory_fields | {"operation " + repr(n) for n in raw["Operations.Names"]},
        "D0 native read roster contains a missing or unaccounted operation",
    )
    operations = {
        name: completion_exec.OperationReading(
            name=name, **raw["operation " + repr(name)]
        )
        for name in raw["Operations.Names"]
    }
    require(
        len(operations) == len(raw["Operations.Names"]),
        "Repeated native operation identity",
    )
    return completion_exec.CaseReading(
        operations,
        tuple(raw["MaterialStreams.Names"]),
        tuple(raw["EnergyStreams.Names"]),
        tuple(raw["Components.Names"]),
        raw["PropertyPackageName"],
    )


def _validate_prewrite(events, data):
    """Replay the observed native inventory before the first D1 write."""
    require(
        all(
            n in ("d0.read", "reopen.column_specs", "reopen.recycle") for n, _ in events
        ),
        "Unexpected D0 recheck event",
    )
    reading = _inventory_reading([r for n, r in events if n == "d0.read"])
    columns = [r for n, r in events if n == "reopen.column_specs"]
    recycles = [r for n, r in events if n == "reopen.recycle"]
    require(
        set(reading.operations) == set(data.d0["structure_operations"])
        and list(reading.components) == data.d0["component_order"]
        and reading.property_package == data.d0["basis_change"]["package_after"],
        "Reopened D0 operation names, component order or basis disagree",
    )
    table = data.d0["handle_table"]
    require(
        len(columns) == 1 and science.same(columns[0], D0_COLUMN_SPECS),
        "Incomplete D0 named column specifications",
    )
    problems = completion_exec.inventory_diff(data.inventory, reading)
    problems += completion_exec.recheck_handle_table(table, reading, specs=columns[0])
    require(not problems, "D0 handle recheck differs: " + str(problems))
    require(
        [r["name"] for r in recycles] == list(science.RECYCLES)
        and all(sp.same_value(r["IsIgnored"], True) for r in recycles),
        "Missing D0 native ignored-recycle readings",
    )


def failure_evidence(error, *, _seen=()):
    """Portable first-error evidence including the underlying COM HRESULT and exception details."""

    def plain(value):
        if value is None or type(value) in (str, int, bool):
            return value
        if type(value) is float:
            return value if math.isfinite(value) else str(value)
        if isinstance(value, (tuple, list)):
            return [plain(x) for x in value]
        return str(value)

    item = {
        "error_type": type(error).__name__,
        "message": str(error),
        "arguments": plain(error.args),
    }
    for name in ("hresult", "winerror", "excepinfo", "argerror", "code"):
        val = getattr(error, name, None)
        if val is not None:
            item[name] = plain(val)
    extras = getattr(error, "run2a_secondary_failures", None)
    if extras:
        item["secondary_failures"] = list(extras)
    current = error.__cause__
    # Explicit native causes remain available even through multiple adapter layers.
    if current is not None and id(current) not in (*_seen, id(error)):
        item["native_cause"] = failure_evidence(current, _seen=(*_seen, id(error)))
    return item
