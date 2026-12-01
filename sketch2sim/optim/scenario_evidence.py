"""Isolated, report-only W9 evidence for verified designs. No simulator dispatch."""

from __future__ import annotations

import hashlib
import itertools
import json
import math
import os
import stat
import tempfile
import threading
import time
from collections.abc import Mapping
from copy import deepcopy
from dataclasses import asdict
from pathlib import Path
from uuid import UUID

from sketch2sim.optim import cs4_study_controls, metrics_engine
from sketch2sim.optim import evaluator as e1
from sketch2sim.optim.capex_costing import CostPoint
from sketch2sim.optim.constraints import Read
from sketch2sim.optim.design_basis import parse_design_basis
from sketch2sim.optim.engine.feasibility import measured_scaled_slack
from sketch2sim.optim.evaluator import REFERENCE_ORIGINS, TOLERANCES, search_identity
from sketch2sim.optim.gate import GateInputs
from sketch2sim.optim.metrics import MetricsError, column_size, ledger_derived
from sketch2sim.optim.metrics_engine import (
    CostingBinding,
    EnergyStreamPlan,
    EnginePlan,
    MetricsEngine,
    StreamPlan,
)
from sketch2sim.optim.pareto_verification import _calibrate
from sketch2sim.optim.register import parse_register
from sketch2sim.optim.run_folder import sha256_file
from sketch2sim.optim.search_evidence import _matches_claims
from sketch2sim.optim.settings import settings_identity_sha256, settings_sha256
from sketch2sim.optim.settings.loader import canonical_json
from sketch2sim.optim.spec_manifest import manifest_sha256
from sketch2sim.optim.specification import (
    ORACLE_LAW_MEMBERS,
    ORACLE_LAW_VECTORS,
    same_law_value,
    same_value,
)
from sketch2sim.optim.variables import parse_variables

W9_PROCEDURE_VERSION = "w9-cs4-isolated-1"
OBJECTIVES = ("capex_MUSD", "opex_MUSD_y", "co2e_kg_t")
TAC = "tac_MUSD_y"
UNITS = dict(zip((*OBJECTIVES, TAC), ("MUSD", "MUSD/y", "kg CO2e/t", "MUSD/y")))
_TRAYS = "uncertain_physics:T-101:tray_efficiency"
_EFF = "tray_efficiency_distillation"
_FREE_CONDENSER = "Let the condenser temperature solve freely instead of setting it from the column top pressure."
# Bind a numerical interpretation to the actual register statement. New text
# still appears in coverage and cannot accidentally inherit an old override.
_CS4 = {
    "a903b53914e0fe4ea52c1c7c1222e3d295aad2bce00770fe254a1cdd78de4715": (
        "representation:V-103:letdown",
        ("3.0 bar",),
    ),
    "0a52002371682fa035d5d2ed7763c6aab52fa3f5301a69e347dbd11e9c253e5f": (
        "design_alternative:T-101:condenser_temperature",
        ("free temperature", "pressure-dependent temperature"),
    ),
    hashlib.sha256(_FREE_CONDENSER.encode()).hexdigest(): (
        "design_alternative:T-101:condenser_temperature",
        ("free temperature",),
    ),
    "ab9b18ee18bc011b22e49bf1dcb6884b4834436e7050ec9631656d0e48699662": (
        _TRAYS,
        ("0.7",),
    ),
    "dc5cbbe366e28521a0be507f8773243589cc67d8e5da4096d005acc1881ab61a": (
        "uncertain_physics:Basis-1:property_package",
        ("Peng-Robinson",),
    ),
    "35e36f84e9e8328a186224f7c3fa93b6b0e9a7ee63e173f55c69f4b36f0e3260": (
        "numerical_method:R-101:segments",
        ("40 segments per bed", "80 segments per bed"),
    ),
    "0bbdc275eaaeee4e07cf4384dd81056b0415cfc55cf4e0842bac144c03bb6518": (
        "numerical_method:RCY-1:closure_order",
        ("RCY-2 first", "both together"),
    ),
    "f7ede7deec2715200854222058e5e0b752034c918126d1314fdfd20ca211f123": (
        "design_alternative:R-101:reactor_type",
        ("W12/luyben_2002", "W12/luyben_tyreus_luyben_1999", "W12/turton_table_23_1"),
    ),
    "9a08cceebd0b24ed4bc5649529b440a7c41ee80201bf794405c22064d3a1db60": (
        "design_alternative:T-101:T101_N",
        ("42 stages",),
    ),
    "9a40dcbac2e14fdb6c020e39206be6217135cb58fe1b93fb8a68211d07be7857": (
        "design_alternative:T-101:T101_N",
        ("27 stages", "29 stages"),
    ),
}


def _digest(value):
    return hashlib.sha256(canonical_json(value)).hexdigest()


def _pin(value):
    return (
        isinstance(value, str)
        and len(value) == 64
        and all(c in "0123456789abcdef" for c in value)
    )


def _finite(value):
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
    )


def _frame_values(value, name):
    values = (
        [value[k] for k in OBJECTIVES] if isinstance(value, Mapping) else list(value)
    )
    if len(values) != 3 or not all(_finite(v) for v in values):
        raise ValueError(f"{name} requires three finite values")
    return dict(zip(OBJECTIVES, values))


def scenario_variants(register: Mapping) -> list[dict]:
    """Keep each compound variant and its register identity in publication order."""
    variants = []
    entries = register["entries"]
    if any(
        e.get("class") == "costing_gap"
        or str(e.get("id", "")).startswith("costing_gap:")
        for e in entries
    ):
        # The register reader enforces empty alternatives and unique costing-gap IDs.
        parse_register(register)
    register_hash = _digest(register)
    for entry in entries:
        for index, item in enumerate(entry.get("alternatives", ())):
            text, uid, route = item["statement"], entry["id"], item["needs"]
            known = _CS4.get(hashlib.sha256(text.encode()).hexdigest())
            recognized = bool(
                known
                and known[0] == uid
                and route == ("E2" if uid == _TRAYS else "HYSYS")
            )
            for choice in known[1] if recognized else (text,):
                ref = {
                    "entry_id": uid,
                    "record_index": index,
                    "statement": text,
                    "route": route,
                    "choice": choice,
                    "register_sha256": register_hash,
                }
                variants.append({**ref, "key": _digest(ref), "recognized": recognized})
    return variants


def _point_values(point):
    return {
        **{k: point["metrics_verified"].get(k) for k in OBJECTIVES},
        TAC: (point.get("derived") or {}).get(TAC),
    }


def _cohort(points, anchors, ideal, nadir):
    by_id = {}
    for p in points:
        i = p["eval_id"]
        if type(i) is not int or i in by_id or p.get("verified") is not True:
            raise ValueError(
                "front points require unique verified search evaluation IDs"
            )
        if not all(_finite(p["metrics_verified"].get(k)) for k in OBJECTIVES):
            raise ValueError("nominal front point has incomplete objectives")
        by_id[i] = p
    active = [k for k in OBJECTIVES if nadir[k] > ideal[k]]
    roles = {}
    for role, ids in anchors.items():
        for i in ids:
            if i not in by_id:
                raise ValueError(f"{role} anchor {i} is absent from the verified front")
            roles.setdefault(i, []).append(role)
    neighbours = {}
    for i in roles:
        centre = by_id[i]["metrics_verified"]
        distances = {
            j: math.sqrt(
                math.fsum(
                    ((p["metrics_verified"][k] - centre[k]) / (nadir[k] - ideal[k]))
                    ** 2
                    for k in active
                )
            )
            for j, p in by_id.items()
            if j != i
        }
        for j, distance in distances.items():
            if distance == min(distances.values()):
                neighbours.setdefault(j, []).append({"anchor": i, "distance": distance})
    selected = sorted(roles.keys() | neighbours.keys())
    return {i: by_id[i] for i in selected}, [
        {
            "eval_id": i,
            "roles": roles.get(i, []),
            "nearest_to": neighbours.get(i, []),
            "nominal": _point_values(by_id[i]),
            "at_limit": by_id[i].get("at_limit", []),
        }
        for i in selected
    ]


def _verified_source(point, row, case_sha256):
    if not _pin(case_sha256):
        raise ValueError("pinned delivered verified case missing")
    if not isinstance(row, Mapping):
        raise ValueError("verified reporting row missing or ambiguous")
    if (
        point.get("verified") is not True
        or row.get("origin") != "verify"
        or row.get("tolerances") != "reporting"
        or row.get("verifies") != point["eval_id"]
        or type(row.get("eval_id")) is not int
        or row.get("base_case_id") != point.get("base_case_id")
        or row.get("x") != point.get("x")
        or (row.get("gate") or {}).get("status") != "ok"
        or not _finite(point.get("scale_factor"))
        or point["scale_factor"] <= 0
        or row.get("scale_factor") != point["scale_factor"]
    ):
        raise ValueError(
            "point and reporting verify row do not identify the same converged design"
        )
    for k in OBJECTIVES:
        if point["metrics_verified"].get(k) != (row.get("metrics") or {}).get(k):
            raise ValueError(f"verified point differs from verify row on {k}")
    if row["gate"].get("slacks") != point.get("slacks_verified"):
        raise ValueError("point and reporting row differ on physical slacks")
    for k in ("settings_sha256", "manifest_sha256", "evaluator_inputs_sha256"):
        if not _pin(row.get(k)):
            raise ValueError(f"missing verified {k}")
    # Weight edits can change delivered point JSON without changing the assessment.
    core = {
        k: point[k]
        for k in ("eval_id", "base_case_id", "x", "scale_factor", "slacks_verified")
    }
    core["metrics_verified"] = {k: point["metrics_verified"][k] for k in OBJECTIVES}
    return {
        "core_sha256": _digest(core),
        "case_sha256": case_sha256,
        "verify_row_sha256": _digest(row),
        "verify_id": row["eval_id"],
        "eval_id": point["eval_id"],
        "run_id": row.get("run_id"),
        **(
            {
                "modelling_register_sha256": row["e2_breakdown"][
                    "modelling_register_sha256"
                ]
            }
            if "modelling_register_sha256" in (row.get("e2_breakdown") or {})
            else {}
        ),
        **{
            k: row[k]
            for k in (
                "base_case_id",
                "manifest_sha256",
                "settings_sha256",
                "evaluator_inputs_sha256",
            )
        },
    }


def _directory(folder, identity):
    return Path(folder) / "w9" / identity["variant_key"] / _digest(identity)


def _ordinary(path, *, missing=False):
    """Fail closed on links/reparse points in every existing component."""
    path = Path(path).absolute()
    for item in (*reversed(path.parents), path):
        try:
            info = item.lstat()
        except FileNotFoundError:
            if missing:
                return False
            raise
        if (
            stat.S_ISLNK(info.st_mode)
            or getattr(info, "st_file_attributes", 0)
            & stat.FILE_ATTRIBUTE_REPARSE_POINT
        ):
            raise ValueError(f"linked scenario evidence path: {item}")
        if item != path and not stat.S_ISDIR(info.st_mode):
            raise ValueError(f"non-directory scenario evidence ancestor: {item}")
        if item == path and not (
            stat.S_ISREG(info.st_mode) or stat.S_ISDIR(info.st_mode)
        ):
            raise ValueError(f"nonordinary scenario evidence path: {item}")
    return True


def _read_bytes(path):
    _ordinary(path)
    with path.open("rb") as stream:
        return stream.read()


def _read_attempt(path):
    body = _read_bytes(path)
    envelope = json.loads(body)
    if (
        not isinstance(envelope, dict)
        or set(envelope) != {"assessment", "sha256"}
        or envelope["sha256"] != _digest(envelope["assessment"])
        or body != canonical_json(envelope) + b"\n"
    ):
        raise ValueError(f"scenario evidence content hash differs: {path.name}")
    return envelope, hashlib.sha256(body).hexdigest()


def _json_lines(body):
    return [json.loads(line) for line in body.splitlines() if line]


def _inventory_proof(proof, kind, expected):
    """Recheck escrowed release, original file digests and the terminal observation."""
    ctrl, ob, custody = _decode_package(
        proof["controls_json"].encode(),
        expected,
        kind,
        lambda: proof["observation_json"].encode(),
    )
    inv = proof["host_inventory"]
    files = inv["files"]
    texts = proof["source_text"]
    required = {"w9_attempt.json", "w9_terminal.json"}
    if kind == "isolated_native":
        required.add("observation.jsonl")
        if "isolated_search/" + e1.LEDGER_NAME in files:
            required.add("isolated_search/" + e1.LEDGER_NAME)
    if set(texts) != required or any(
        hashlib.sha256(texts[name].encode()).hexdigest() != files[name]
        for name in required
    ):
        raise ValueError(
            "archived native ledger, log, attempt or terminal differs from host inventory"
        )
    authority_body = proof["authority_json"].encode()
    if hashlib.sha256(authority_body).hexdigest() != inv["authority_sha256"]:
        raise ValueError(
            "archived pre-run authority differs from independently observed bytes"
        )
    authority, attempt, terminal = (
        json.loads(body)
        for body in (
            authority_body,
            texts["w9_attempt.json"],
            texts["w9_terminal.json"],
        )
    )
    intent = attempt["intent"]
    if (
        ctrl.get("evidence_version") != 2
        or attempt.get("evidence_version") != 2
        or terminal.get("evidence_version") != 2
        or authority != attempt["control"]
        or attempt["authority_sha256"] != inv["authority_sha256"]
        or ctrl["authority_sha256"] != inv["authority_sha256"]
        or not authority.get("authority_ref")
        or authority["authority_ref"] != ctrl["authority_ref"]
        or authority["attempt_id"] != ctrl["attempt_id"]
        or terminal["attempt_id"] != ctrl["attempt_id"]
        or str(UUID(ctrl["attempt_id"])) != ctrl["attempt_id"]
        or inv["intent_sha256"] != _digest(intent)
        or authority["intent_sha256"] != inv["intent_sha256"]
        or ctrl["intent_sha256"] != inv["intent_sha256"]
        or intent["subject"] != ctrl["subject"]
        or intent["source_pins"]["verified_case"] != ctrl["subject"]["case_sha256"]
        or inv["observation_sha256"] != custody["observation_sha256"]
        or terminal["controls"] != ctrl
        or terminal["observation"] != ob
        or proof["checkpoints"] != ctrl["checkpoints"]
    ):
        raise ValueError(
            "pre-run authority, subject, terminal or checkpoint inventory is inconsistent"
        )
    if kind == "verified_tray_read":
        if (
            proof["checkpoints"] != {"nominal": files["verified_copy.hsc"]}
            or files["verified_copy.hsc"] != ctrl["subject"]["case_sha256"]
        ):
            raise ValueError(
                "the escrowed tray observation did not use the delivered case bytes"
            )
    else:
        expected_science = _digest(
            {
                "manifest": ctrl["nominal_manifest"],
                "variables": ctrl["nominal_variables"],
                "settings": ctrl["settings"],
                "search": ctrl["nominal_search"],
                "calibration": ctrl.get("nominal_calibration_rows"),
                "calibration_c0": ctrl.get("calibration_c0"),
                "uncertainty_basis": ctrl.get("uncertainty_basis"),
            }
        )
        if (
            intent.get("procedure_version") != W9_PROCEDURE_VERSION
            or intent.get("scientific_inputs_sha256") != expected_science
            or not _pin(intent.get("physical_inputs_sha256"))
            or not isinstance(intent.get("d1_timeouts"), dict)
            or not all(_finite(t) and t > 0 for t in intent["d1_timeouts"].values())
        ):
            raise ValueError(
                "the nominal search, settings, variables or calibrated input rows differ from the pre-run intent"
            )
        expected = {
            "w9_attempt.json",
            "w9_terminal.json",
            "observation.jsonl",
            "nominal_verified_copy.hsc",
            "completed_copy.hsc",
            "candidate_open.hsc",
            "scenario_base.hsc",
            "isolated_search/" + e1.LEDGER_NAME,
        }
        unknown = set(files) - expected
        if (
            any(
                not (
                    name.startswith("isolated_search/" + e1.VERIFIED_DIR + "/")
                    and name.removeprefix("isolated_search/" + e1.VERIFIED_DIR + "/")
                    .removesuffix(".hsc")
                    .isdecimal()
                    and name.endswith(".hsc")
                )
                for name in unknown
            )
            or any(not _pin(digest) for digest in files.values())
            or "nominal_verified_copy.hsc" in files
            and files["nominal_verified_copy.hsc"] != ctrl["subject"]["case_sha256"]
            or "completed_copy.hsc" in files
            and files["completed_copy.hsc"] != intent["source_pins"]["completed"]
            or "row" in ob
            and not {
                "nominal_verified_copy.hsc",
                "completed_copy.hsc",
                "candidate_open.hsc",
                "scenario_base.hsc",
            }
            <= set(files)
        ):
            raise ValueError(
                "archive does not identify the actual copied nominal, D0 or checkpoint case bytes"
            )
        if (
            files["observation.jsonl"] != ob["run_log_sha256"]
            or {key: files[name] for key, name in ctrl["checkpoint_files"].items()}
            != ctrl["checkpoints"]
            or files.get("isolated_search/" + e1.LEDGER_NAME)
            != ctrl.get("ledger_sha256")
        ):
            raise ValueError(
                "the archived native checkpoint, log or paid ledger differs"
            )
    custody.update(
        {
            key: proof[key]
            for key in (
                "host_inventory",
                "source_text",
                "authority_json",
                "checkpoints",
            )
        }
    )
    return ctrl, ob, custody


def _package(handoff, kind, *, evidence_dir=None):
    """Authenticate the first import using original files and an independent host inventory."""
    if not isinstance(handoff, Mapping) or not _pin(handoff.get("controls_sha256")):
        raise ValueError(
            "no independently pinned controls and observation for this verified subject"
        )
    pin = handoff["controls_sha256"]
    seal = (
        Path(evidence_dir) / "w9" / "batches" / "packets" / pin / "source.json"
        if evidence_dir
        else None
    )
    if seal is not None and _ordinary(seal, missing=True):
        return _inventory_proof(json.loads(_read_bytes(seal)), kind, pin)
    if (
        not handoff.get("root")
        or not isinstance(handoff.get("inventory"), Mapping)
        or not isinstance(handoff.get("checkpoints"), Mapping)
    ):
        raise ValueError(
            "first import needs independent pre-run authority, original case checkpoints and host file inventory"
        )
    from .scenario_observation import inventory_observation

    root = Path(handoff["root"])
    for name in ("w9_controls.json", "w9_observation.json"):
        _ordinary(root / name)
    try:
        checked = inventory_observation(
            root,
            controls_sha256=pin,
            checkpoints=handoff["checkpoints"],
            inventory=handoff["inventory"],
        )
    except (
        RuntimeError,
        OSError,
        ValueError,
        KeyError,
        TypeError,
        AttributeError,
    ) as error:
        raise ValueError(f"independent W9 source inventory failed: {error}") from error
    inv = checked["inventory"]
    ctrl, ob, proof = _decode_package(
        _read_bytes(root / "w9_controls.json"),
        pin,
        kind,
        lambda: _read_bytes(root / "w9_observation.json"),
    )
    proof.update(
        host_inventory=inv,
        checkpoints=checked["checkpoints"],
        authority_json=_read_bytes(Path(inv["authority_path"])).decode(),
        source_text={
            name: _read_bytes(root / name).decode()
            for name in inv["files"]
            if name
            in {
                "w9_attempt.json",
                "w9_terminal.json",
                "observation.jsonl",
                "isolated_search/" + e1.LEDGER_NAME,
            }
        },
    )
    verified = _inventory_proof(proof, kind, pin)
    if seal is not None:
        _publish_immutable(seal, canonical_json(proof) + b"\n")
    return verified


def _decode_package(ctrl_bytes, approved_sha256, kind, read_observation):
    ctrl_sha = hashlib.sha256(ctrl_bytes).hexdigest()
    if ctrl_sha != approved_sha256:
        raise ValueError(
            "external controls bytes differ from their independent approval/inventory pin"
        )
    ctrl = json.loads(ctrl_bytes)
    expected = (
        {"sketch2sim.optim.specification_exec._Run.check"}
        if kind == "verified_tray_read"
        else {
            "sketch2sim.optim.evaluator.Evaluator",
            "sketch2sim.optim.specification_exec._Run",
        }
    )
    if (
        not isinstance(ctrl, dict)
        or ctrl.get("kind") != kind
        or ctrl.get("producer") not in expected
        or not isinstance(ctrl.get("subject"), dict)
        or not ctrl.get("authority_ref")
        or not _pin(ctrl.get("observation_sha256"))
    ):
        raise ValueError(
            "external controls do not identify a generated observation of the required kind"
        )
    ob_bytes = read_observation()
    ob_sha = hashlib.sha256(ob_bytes).hexdigest()
    if ob_sha != ctrl["observation_sha256"]:
        raise ValueError(
            "external observation bytes differ from the authorized inventory"
        )
    ob = json.loads(ob_bytes)
    if (
        not isinstance(ob, dict)
        or ob.get("kind") != kind
        or ob.get("subject") != ctrl["subject"]
    ):
        raise ValueError("generated observation and control subjects differ")
    return (
        ctrl,
        ob,
        {
            "controls_sha256": ctrl_sha,
            "observation_sha256": ob_sha,
            "controls_json": ctrl_bytes.decode("utf-8"),
            "observation_json": ob_bytes.decode("utf-8"),
        },
    )


def _receipt_bundle(
    handoff, *, kind, search_id, variant, verified, archived=None, evidence_dir=None
):
    ctrl, ob, custody = (
        _package(handoff, kind, evidence_dir=evidence_dir)
        if archived is None
        else archived
    )
    binding = {
        "search_id": search_id,
        "register_sha256": variant["register_sha256"],
        "variant_key": variant["key"],
        **{
            k: verified[k]
            for k in (
                "eval_id",
                "verify_id",
                "run_id",
                "base_case_id",
                "case_sha256",
                "verify_row_sha256",
                "manifest_sha256",
                "settings_sha256",
                "evaluator_inputs_sha256",
            )
        },
    }
    if ctrl["subject"] != binding:
        raise ValueError(
            "external controls are for a different variant, verified subject, case or source row"
        )
    if "modelling_register_sha256" in verified:
        pin = verified["modelling_register_sha256"]
        intent = json.loads(custody["source_text"]["w9_attempt.json"])["intent"]
        if not _pin(pin) or intent["source_pins"].get("modelling_register") != pin:
            raise ValueError(
                "the W9 source register differs from the producing full-study E1 register"
            )
    return ctrl, ob, custody


def _preserve_claim(handoff, kind, *, evidence_dir=None):
    try:
        return _package(handoff, kind, evidence_dir=evidence_dir)[2]
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None


def _source_pin(filename):
    return sha256_file(Path(__file__).with_name(filename))


def _stage_count(
    handoff, search_id, variant, verified, *, archived=None, evidence_dir=None
):
    ctrl, ob, custody = _receipt_bundle(
        handoff,
        kind="verified_tray_read",
        search_id=search_id,
        variant=variant,
        verified=verified,
        archived=archived,
        evidence_dir=evidence_dir,
    )
    if (
        ctrl.get("producer") != "sketch2sim.optim.specification_exec._Run.check"
        or ctrl.get("producer_sha256") != _source_pin("specification_exec.py")
        or ob.get("access") != "tray_section.NumberOfTrays.get"
        or ob.get("column_id") != "T-101"
        or ob.get("tray_section") != "Main Tower"
        or not isinstance(ctrl.get("column_hysys_name"), str)
        or not ctrl["column_hysys_name"]
        or ob.get("observed_case_sha256") != verified["case_sha256"]
    ):
        raise ValueError(
            "stage producer or direct observation of the exact saved verify case is missing"
        )
    nominal = ctrl.get("nominal_manifest")
    if (
        not isinstance(nominal, dict)
        or manifest_sha256(nominal) != verified["manifest_sha256"]
        or nominal["units"]["T-101"]["hysys_name"] != ctrl["column_hysys_name"]
    ):
        raise ValueError(
            "T-101 observed target differs from the authenticated nominal manifest"
        )
    stages = ob["objects"][ctrl["column_hysys_name"]]["reads"]["NumberOfTrays"]
    if type(stages) is not int or stages <= 0:
        raise ValueError("observed tray-section count is not a positive integer")
    return stages, custody


_DIRECTORY_LOCK = threading.Lock()


def _publish_immutable(dest, body):
    directory = dest.parent
    # Concurrent Windows directory creation can briefly report access denied
    # or path-not-found while another publisher is making a parent visible.
    with _DIRECTORY_LOCK:
        _ordinary(dest, missing=True)
        for retry in range(3):
            try:
                directory.mkdir(parents=True, exist_ok=True)
                break
            except (PermissionError, FileNotFoundError):
                if _ordinary(directory, missing=True) and directory.is_dir():
                    break
                if retry == 2:
                    raise
                time.sleep(0.01)
        _ordinary(directory)
    if _ordinary(dest, missing=True):
        if _read_bytes(dest) != body:
            raise ValueError(f"immutable evidence conflict for {dest.name}")
        return dest
    fd, tmp = tempfile.mkstemp(dir=directory, prefix=".preparing-")
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(body)
            stream.flush()
            os.fsync(stream.fileno())
        try:
            # Windows rename fails atomically if the fully written destination
            # already exists. POSIX rename replaces it, so publish by link there.
            if os.name == "nt":
                os.rename(tmp, dest)
            else:
                os.link(tmp, dest)
        except FileExistsError:
            if _read_bytes(dest) != body:
                raise ValueError(
                    f"immutable evidence conflict for {dest.name}"
                ) from None
        return dest
    finally:
        Path(tmp).unlink(missing_ok=True)


def _save_attempt(directory, record):
    attempt = record["attempt"]
    if type(attempt) is not int or attempt < 1:
        raise ValueError("attempt must be a positive integer")
    body = canonical_json({"assessment": record, "sha256": _digest(record)}) + b"\n"
    return _publish_immutable(directory / f"attempt_{attempt}.json", body)


def publish_scenario_report(evidence_dir, report, *, validate=None):
    """Keep the full selection inputs and verified generated receipts under the target."""
    snapshot = deepcopy(report)
    custody = snapshot["custody"]
    documents = custody.pop("attempt_documents")
    for item in custody.get("materiality_sources", {}).values():
        generation = item["generation_sha256"]
        if not _pin(generation):
            raise ValueError("invalid original uncertainty source generation")
        for envelope in item["inventories"]:
            pin = envelope.get("inventory_sha256")
            if (
                not _pin(pin)
                or hashlib.sha256(envelope[_STUDY_FILES[0]].encode()).hexdigest() != pin
            ):
                raise ValueError("invalid original uncertainty inventory")
            _publish_immutable(
                Path(evidence_dir)
                / "w9"
                / "economic_studies"
                / generation
                / (pin + ".json"),
                canonical_json(envelope) + b"\n",
            )
    inventory = {}
    root = Path(evidence_dir)
    for variant in snapshot["variants"]:
        for cell in variant["cells"]:
            for interruption in cell.get("interrupted_attempts", []):
                env = interruption["source"]
                if (
                    _digest(env) != interruption["source_sha256"]
                    or _partial_source(env, cell["partial_subject"])
                    != interruption["accounting"]
                ):
                    raise ValueError(
                        "interrupted native custody changed during report publication"
                    )
                _publish_immutable(
                    root
                    / "w9"
                    / "interrupted"
                    / _digest(cell["partial_subject"])
                    / (interruption["source_sha256"] + ".json"),
                    canonical_json(env) + b"\n",
                )
            for link in cell["attempts"]:
                pin = link["sha256"]
                envelope = documents.get(pin)
                if not isinstance(envelope, dict) or set(envelope) != {
                    "sha256",
                    "assessment",
                }:
                    raise ValueError(
                        "referenced generated W9 attempt is unavailable for publication"
                    )
                record = envelope["assessment"]
                body = canonical_json(envelope) + b"\n"
                if (
                    hashlib.sha256(body).hexdigest() != pin
                    or envelope["sha256"] != _digest(record)
                    or record["variant"] != {k: variant[k] for k in record["variant"]}
                    or record["attempt"] != link["attempt"]
                    or record["identity"]["variant_key"] != variant["key"]
                    or record["point"]["eval_id"] != cell["eval_id"]
                ):
                    raise ValueError(
                        "checked attempt differs from the report variant, subject, number or file digest"
                    )
                dest = Path("w9") / "objects" / f"{pin}.json"
                _publish_immutable(root / dest, body)
                identity = record["identity"]
                if not _pin(identity["variant_key"]):
                    raise ValueError("invalid variant identity on a generated attempt")
                ref = {"sha256": pin, "attempt": record["attempt"]}
                _publish_immutable(
                    _directory(root, identity) / f"archive_{pin}.json",
                    canonical_json(ref) + b"\n",
                )
                link["source_file"] = link["file"]
                link["file"] = dest.as_posix()
                inventory[pin] = link["file"]
    custody["attempt_files"] = inventory
    body = canonical_json(snapshot) + b"\n"
    digest = hashlib.sha256(body).hexdigest()
    if validate is not None:
        validate()
    return _publish_immutable(root / "w9" / "reports" / f"{digest}.json", body)


def _record(
    *,
    evidence_dir,
    variant,
    point,
    verify_row,
    verified,
    attempt,
    outcome,
    values,
    source,
    reason,
    at_limit,
    search_id,
    point_file_sha256,
):
    if point_file_sha256 is not None and not _pin(point_file_sha256):
        raise ValueError("invalid delivered point file hash")
    identity = {
        "search_id": search_id,
        "variant_key": variant["key"],
        "verified": verified,
    }
    record = {
        "evidence_version": 6,
        "identity": identity,
        "variant": variant,
        "attempt": attempt,
        "outcome": outcome,
        "values": {k: values.get(k) for k in UNITS},
        "units": UNITS,
        "reason": reason,
        "at_limit": list(at_limit),
        "source": source,
        "point": point,
        "point_content_sha256": _digest(point),
        "point_file_sha256": point_file_sha256,
        "verify_row": verify_row,
    }
    directory = _directory(evidence_dir, identity)
    if variant["route"] == "HYSYS" and source.get("accounting"):
        charge = source["accounting"]
        uid = charge["source_attempt_id"]
        origin = Path(evidence_dir) / "w9" / "source_attempts" / (uid + ".json")
        receipt = {
            "subject": identity,
            "controls_sha256": charge["controls_sha256"],
            "observation_sha256": charge["observation_sha256"],
            "attempt": attempt,
        }
        if not _ordinary(origin, missing=True):
            proposed = directory / f"attempt_{attempt}.json"
            if _ordinary(proposed, missing=True):
                old, _ = _read_attempt(proposed)
                older = old["assessment"]["source"].get("accounting", {})
                if older.get("source_attempt_id") != uid:
                    raise ValueError(
                        "immutable evidence conflict for this local attempt number"
                    )
            try:
                _publish_immutable(origin, canonical_json(receipt) + b"\n")
            except ValueError:
                if not _ordinary(origin, missing=True):
                    raise
        reference = json.loads(_read_bytes(origin))
        if (
            reference["subject"] != identity
            or reference["controls_sha256"] != charge["controls_sha256"]
            or reference["observation_sha256"] != charge["observation_sha256"]
        ):
            raise ValueError(
                "conflicting subject or observations for this native source attempt"
            )
        record["attempt"] = reference["attempt"]
        prior = directory / f"attempt_{reference['attempt']}.json"
        if _ordinary(prior, missing=True):
            earlier, _ = _read_attempt(prior)
            if (
                earlier["assessment"]["source"]
                .get("accounting", {})
                .get("observation_sha256")
                != charge["observation_sha256"]
            ):
                raise ValueError(
                    "immutable evidence conflict for the reserved scientific attempt"
                )
            return prior
    return _save_attempt(directory, record)


_SEGMENTS = "numerical_method:R-101:segments"
_PRESSURE = "representation:V-103:letdown"
_PACKAGE = "uncertain_physics:Basis-1:property_package"
_STAGES = "design_alternative:T-101:T101_N"
_CLOSURE = "numerical_method:RCY-1:closure_order"
# Probe 13, HYSYS_COM_OPTIMIZATION_FACTS section 16. These are observed
# stage/feed pairs and impose no interpolation rule on other configurations.
_STAGE_FEEDS = {"42 stages": (42, 20), "27 stages": (27, 13), "29 stages": (29, 14)}
_NATIVE_READERS = {
    _SEGMENTS: ("specification_exec", "_Run.check"),
    _PRESSURE: ("specification_exec", "_snapshot"),
    _PACKAGE: ("completion_exec", "read_case"),
    _STAGES: ("specification_exec", "_Run.check"),
    _CLOSURE: ("specification_exec", "_Run.recycle_test"),
}


def _native_reader(variant):
    if variant["entry_id"] == _CLOSURE and variant["choice"] == "both together":
        return "scenario_observation", "_joint_close"
    return _NATIVE_READERS[variant["entry_id"]]


def _checked_write(record, member, value, unit):
    writes = [item for item in record["writes"] if item["member"] == member]
    return (
        len(writes) == 1
        and writes[0].get("ok") is True
        and writes[0].get("unit") == unit
        and type(writes[0].get("value")) is not bool
        and _finite(writes[0].get("read_back"))
        and same_value(writes[0]["value"], value)
        and same_value(writes[0]["read_back"], value)
    )


def _segment_inputs(expected, ob, choice):
    count = {"40 segments per bed": 40, "80 segments per bed": 80}[choice]
    beds = {}
    for bed in expected["units"]["R-101"]["beds"]:
        beds[bed["hysys_name"]] = count
        bed["specs"]["segments"]["value"] = count
    if len(expected["units"]["R-101"]["beds"]) != 2 or len(beds) != 2:
        raise ValueError(
            "the segment variant needs the two distinct authenticated cs4 beds"
        )
    if ob.get("access") != "pfr.NumberOfSegments.get" or any(
        ob["objects"][name]["reads"].get("NumberOfSegments") != count for name in beds
    ):
        raise ValueError(
            "effective process read of either bed differs from the registered segment count"
        )
    return {"bed_segments": beds}


_STUDY_NATIVE_PENDING = (
    "Full-study native W9 assessment is pending Run 2a qualification and a reviewed "
    "W9 procedure for the actual nine-control point. It needs same-attempt held and "
    "settled evidence for the linked flash and column pressures, actual receiving tray, "
    "nominal pressure-linked condenser and named S5/S7 quench fractions and flows. "
    "An alternative that changes one of these controls also needs its own qualified specification."
)


def _require_full_study_native(variables, x, stages):
    try:
        cs4_study_controls.StudyAttempt(variables, x, stages)
    except cs4_study_controls.StudyControlError as exc:
        raise ValueError(f"{exc}. {_STUDY_NATIVE_PENDING}") from exc
    # Run 2a's physical tolerances cover its qualification points only. The
    # current W9 producer has no qualified same-attempt port for these reads.
    raise ValueError(_STUDY_NATIVE_PENDING)


def _study_flash_attempt(variables, requested, observed, stages):
    attempt = cs4_study_controls.StudyAttempt(variables, requested, stages)
    # A solved pressure relationship must use the requested operating point.
    # Keep the underlying primary setting/branch readings separately observable.
    for name in ("T101_P", "quench"):
        if observed.get(name) != attempt.x[name]:
            raise ValueError(
                f"full-study {name} setting differs from its requested operating point"
            )
    return attempt


def _study_flash_check(attempt, variant, nominal, pressures, inlet, products, drop):
    """Check the measured flash subset. A matching subset cannot qualify native W9."""
    if (
        len(products) != 2
        or len({inlet, *products}) != 3
        or set(pressures) != {inlet, *products}
    ):
        raise ValueError(
            "full-study flash readings do not identify one inlet and both exits"
        )
    if any(not _finite(p) or p <= 0 for p in (*pressures.values(), drop)):
        raise ValueError(
            "full-study flash pressures and the vessel drop must be positive fresh kPa readings"
        )
    if not nominal and (
        not isinstance(variant, Mapping)
        or not variant.get("recognized")
        or variant.get("route") != "HYSYS"
        or variant.get("entry_id") not in _NATIVE_READERS
    ):
        raise ValueError(
            "full-study flash checkpoint lacks its registered physical alternative"
        )
    source = pressures[inlet]
    alternative = not nominal and variant["entry_id"] == _PRESSURE
    if alternative:
        if variant["choice"] != "3.0 bar" or source != 2390:
            raise ValueError(
                "the isolated 3.0-bar comparison requires its registered 2390 kPa inlet"
            )
        target = 300.0
    else:
        target = 280.0 + (attempt.x["T101_P"] - 250.0)
    expected_drop = source - target
    if (
        expected_drop <= 0
        or drop != expected_drop
        or any(pressures[name] != target for name in products)
    ):
        raise ValueError(
            f"full-study flash at top target {attempt.x['T101_P']} kPa requires "
            f"{target} kPa at both outlets and {expected_drop} kPa drop from its "
            f"{source} kPa inlet. Observed outlets {[pressures[name] for name in products]} and drop {drop}. "
            "No W9 tolerance for a nonzero residual has been approved."
        )


def _pressure_inputs(expected, ob):
    vessel = expected["units"]["V-103"]
    drop = vessel["specs"]["VesselPressureDrop"]
    if drop["unit"] != "kPa" or drop["value"] != 2110:
        raise ValueError(
            "nominal manifest does not identify the registered V-103 vessel drop"
        )
    drop["value"] = 2090
    names = [
        expected["streams"][k]["hysys_name"] for k in ("Separator liquid", "S17", "S18")
    ]
    if len(set(names)) != len(names) or not _checked_write(
        ob["objects"][vessel["hysys_name"]], "VesselPressureDrop", 2090, "kPa"
    ):
        raise ValueError("V-103 lacks its held, measured 2090 kPa vessel-drop readback")
    pressures = (ob.get("snapshot") or {}).get("streams") or {}
    for name, target in zip(names, (2390, 300, 300), strict=True):
        observed = pressures.get(name, {}).get("P_kPa")
        if not _finite(observed) or not same_value(observed, target):
            raise ValueError(
                f"solved V-103 stream {name!r} lacks its registered {target} kPa pressure"
            )
    return {"vessel_drop_kPa": 2090, "flash_pressure_kPa": 300}


def _package_inputs(expected, ob, ctrl):
    # The property-package choice lives in the design basis. An assembled spec
    # also carries D0's package destination. D1 records the parsed design hash.
    if "completion" in expected:
        change = expected["completion"]["property_package"]
        if change["fluid_package"] != "Basis-1" or change["to"] != "SRK":
            raise ValueError(
                "nominal completion does not identify the SRK basis of Basis-1"
            )
        change["to"] = "Peng-Robinson"
    nominal = parse_design_basis(ctrl["nominal_design_basis"]).model_dump(mode="json")
    effective = parse_design_basis(ctrl["effective_design_basis"]).model_dump(
        mode="json"
    )
    for basis, inputs, manifest in (
        (nominal, ctrl["nominal_d1_inputs"], ctrl["nominal_manifest"]),
        (effective, ob["d1_inputs"], ctrl["effective_manifest"]),
    ):
        if inputs.get("manifest_sha256") != manifest_sha256(manifest) or inputs.get(
            "design_basis_sha256"
        ) != _digest(basis):
            raise ValueError(
                "case-specific D1 input hashes do not bind the manifest and design basis"
            )
    if (
        nominal["property_package"]["name"] != "SRK"
        or effective["property_package"]["name"] != "Peng-Robinson"
    ):
        raise ValueError(
            "the design bases do not describe the registered SRK to Peng-Robinson change"
        )
    nominal["property_package"] = effective["property_package"]
    if nominal != effective:
        raise ValueError("another design-basis input changed with the property package")
    reading = ob["case_reading"]
    components = reading["components"]
    required = effective["components"]["required"]
    if (
        reading.get("property_package") != "Peng-Robinson"
        or not isinstance(components, list)
        or sorted(components) != sorted(required)
        or len(set(components)) != len(components)
        or (
            expected.get("component_order") is not None
            and expected["component_order"] != components
        )
    ):
        raise ValueError(
            "the saved case does not read Peng-Robinson and its unchanged design components"
        )
    return {"package": "Peng-Robinson", "components": components}


def _stage_inputs(expected, ob, ctrl, choice):
    count, feed = _STAGE_FEEDS[choice]
    column = expected["units"]["T-101"]
    column["stages"]["value"] = count
    column["feed_stage"]["value"] = feed
    reads = ob["objects"][column["hysys_name"]]["reads"]
    if (
        type(reads.get("NumberOfTrays")) is not int
        or reads["NumberOfTrays"] != count
        or reads.get("FeedStages") != [f"{feed}__Main Tower"]
    ):
        raise ValueError(
            f"the actual column lacks the registered {count}-stage / feed-{feed} observation"
        )
    # E1 accepts continuous x only: the altered structural value is in its base.
    if column["stages"]["variable_id"] in ob["row"]["x"]:
        raise ValueError(
            "structural stage count was supplied as an E1 continuous coordinate"
        )
    if ob["row"]["gate"].get("status") == "ok":
        settings = ctrl["settings"]
        if settings["sizing"][_EFF]["value"] != 0.6:
            raise ValueError(
                "the registered structural stage sweep retains nominal 0.6 tray efficiency"
            )
        size = column_size(settings, n_stages=count, has_condenser_or_reboiler=True)
        height = (
            (ob["row"].get("e2_breakdown") or {})
            .get("sizes", {})
            .get("T-101", {})
            .get("height_m")
        )
        has_cost = (
            ob["row"].get("metrics", {}).get("capex_MUSD") is not None
            or (ob["row"].get("derived") or {}).get(TAC) is not None
        )
        if (has_cost or height is not None) and (
            not _finite(height) or not same_value(height, size.height_m)
        ):
            raise ValueError(
                "the structural case's E2 column size does not use the observed stages at 0.6 efficiency"
            )
    return {"column_stages": count, "feed_stage": feed}


def _closure_inputs(expected, ob):
    order = expected["solve_order"]
    gas, liquid = "close:RCY-1", "close:RCY-2"
    if [s for s in order if s.startswith("close:")] != [gas, liquid]:
        raise ValueError(
            "nominal closure sequence differs from the registered two-loop order"
        )
    a, b = order.index(gas), order.index(liquid)
    order[a], order[b] = liquid, gas
    uids = ("RCY-2", "RCY-1")
    sequence = [f"{prefix}:{uid}" for uid in uids for prefix in ("close", "column")]
    blocks = [b for b in ob["blocks"] if b["block"].startswith(("close:", "column:"))]
    stop = ob.get("startup_outcome") or {}
    stopped = stop.get("status") == "failed"
    if stopped and "row" in ob and ob["row"]["gate"].get("status") != "failed":
        raise ValueError(
            "D1 reports a stopped startup but the external assessment claims a solved case"
        )
    reached = uids
    if stopped and len(blocks) in (2, 4):
        reached = uids[: len(blocks) // 2]
        last = blocks[-1]
        if (
            not stop.get("stop_reason")
            or stop.get("stopped_at") != last["block"]
            or last.get("outcome") != f"stopped: {stop['stop_reason']}"
        ):
            raise ValueError(
                "the closure stop does not match D1's recording of its final block"
            )
    if [b["block"] for b in blocks] != sequence[: 2 * len(reached)] or any(
        b.get("outcome") != "ok" for b in (blocks[:-1] if stopped else blocks)
    ):
        raise ValueError(
            "D1 lacks the chronological RCY-2 then RCY-1 closure and column blocks"
        )
    releases = [
        s
        for s in ob["solves"]
        if s["kind"] == "release" and s["block"].startswith("close:")
    ]
    if [s["block"] for s in releases] != [f"close:{uid}" for uid in reached] or any(
        s.get("label") != f"close {uid}"
        or s.get("outcome") != "ok"
        or type(s.get("polls")) is not int
        or s["polls"] < 2
        for uid, s in zip(reached, releases, strict=True)
    ):
        raise ValueError(
            "separate, successful quiescence waits for the two releases are missing"
        )
    seen = ob["objects"]
    for uid in uids:
        rec = seen[uid]
        reads = rec["reads"]
        writes = [w for w in rec["writes"] if w["member"] == "IsIgnored"]
        if reads.get("IsIgnored") is not True or reads.get("RecycleConvergence") != 2:
            raise ValueError(f"{uid} lacks its initial open/ignored state")
        if uid not in reached:
            if writes or f"column:{uid}.RecycleConvergence" in reads:
                raise ValueError(f"closure evidence for {uid} occurs after D1 stopped")
            continue
        if (
            len(writes) != 1
            or any(writes[0].get(k) is not False for k in ("value", "read_back"))
            or writes[0].get("ok") is not True
        ):
            raise ValueError(f"{uid} lacks the readback of its own closure")
        code = reads.get(f"column:{uid}.RecycleConvergence")
        if stopped and uid == reached[-1]:
            col = expected["units"]["T-101"]["hysys_name"]
            column_failed = (
                seen.get(col, {}).get("reads", {}).get(f"column:{uid}.converged")
                is False
            )
            if not column_failed and not (type(code) is int and code in (0, 2, 3)):
                raise ValueError(
                    "the protocol stop has no observed column or recycle convergence failure"
                )
        elif type(code) is not int or code != 1:
            raise ValueError(f"{uid} lacks its measured convergence")
    return {"closure_order": list(uids)}


def _closed_flow(ob, manifest):
    column = manifest["units"]["T-101"]["hysys_name"]
    hidden = ob["row"]["gate"].get("hidden") or {}
    if (
        hidden.get("solver_idle") is not True
        or (hidden.get("columns") or {}).get(column) is not True
        or hidden.get("recycles") != {"RCY-1": "Converged", "RCY-2": "Converged"}
    ):
        raise ValueError(
            "the reporting gate lacks the idle solver, converged column and both closed recycles"
        )


def _native_identity(data, variables, settings, row, expected_id):
    # E1 derives A11b from the answered variables, gated manifest, frozen
    # economic/physical settings and evaluation-code version. Ids stay distinct
    # from the originating invocation and its verified physical case.
    identity = search_identity(row["manifest_sha256"], variables, settings)
    parts = identity.as_dict()
    recorded = {k: data[k] for k in parts if isinstance(data, dict) and k in data}
    vector = row.get("x")
    if (
        not isinstance(data, dict)
        or identity.search_id != expected_id
        or data.get("search_id") != expected_id
        or (recorded and recorded != parts)
        or not isinstance(vector, dict)
        or set(vector) != {v.id for v in variables.variables}
        or any(
            not _finite(vector[v.id]) or not v.lower <= vector[v.id] <= v.upper
            for v in variables.variables
        )
        or row.get("search_id", expected_id) != expected_id
        or any(
            data.get(k, row.get(k)) != row.get(k) for k in ("run_id", "base_case_id")
        )
    ):
        raise ValueError(
            "typed variables or explicit search identity differ from the producing search, run or base"
        )
    return identity


def _measured_scale(row, name, constraint):
    raw = (row["gate"].get("slacks") or {}).get(name)
    claimed = (row["gate"].get("scaled_slacks") or {}).get(name)
    return (
        _finite(raw)
        and _finite(claimed)
        and measured_scaled_slack(row, name) is not None
        and claimed == constraint.scale(raw)
    )


def _calibration_invocations(ctrl, rows, nominal, identity):
    """Resolve each immutable original row to its producing C0 setting snapshot."""
    needed = {}
    for row in [nominal, *rows]:
        run_id, digest = row.get("run_id"), row.get("settings_sha256")
        if (
            not isinstance(run_id, str)
            or not run_id.strip()
            or not _pin(digest)
            or needed.setdefault(run_id, digest) != digest
        ):
            raise ValueError(
                "calibration rows lack one coherent C0 settings digest per invocation"
            )
    current = {nominal["run_id"]: nominal["settings_sha256"]}
    evidence = ctrl.get("calibration_c0")
    # A single original invocation shares the already authenticated verified
    # subject's complete snapshot. Another invocation needs its own C0 entry.
    if evidence is None and needed == current:
        return needed
    if not isinstance(evidence, dict) or not isinstance(
        evidence.get("invocations"), list
    ):
        raise ValueError(
            "the original calibration producers lack their C0 invocation and frozen settings records"
        )
    entries = {}
    for entry in evidence["invocations"]:
        run_id = entry.get("run_id") if isinstance(entry, dict) else None
        if not isinstance(run_id, str) or not run_id.strip() or run_id in entries:
            raise ValueError(
                "the original C0 calibration records contain a duplicate or unnamed invocation"
            )
        entries[run_id] = entry
    states = evidence.get("settings_by_sha256") or {}
    for run_id, digest in needed.items():
        entry, state = entries.get(run_id), states.get(digest)
        if (
            not isinstance(entry, dict)
            or entry.get("settings_sha256") != digest
            or not _matches_claims(entry, identity, nominal["base_case_id"])
            or entry.get("settings_identity_sha256", identity.settings_identity_sha256)
            != identity.settings_identity_sha256
            or not isinstance(state, dict)
            or state.get("sha256") != digest
            or settings_sha256(state) != digest
            or settings_identity_sha256(state) != identity.settings_identity_sha256
        ):
            raise ValueError(
                f"calibration producer {run_id!r} differs from its C0 source or the original physical search"
            )
        run_name = state.get("run", {}).get("run_name")
        if run_name is not None and (
            not isinstance(run_name, dict)
            or run_name.get("value") != evidence.get("run_name")
        ):
            raise ValueError(
                f"calibration producer {run_id!r} names a different C0 run folder"
            )
    return needed


def _nominal_tolerances(ctrl, variables, nominal, identity):
    search_id = identity.search_id
    record = ctrl["nominal_search"]
    rows = ctrl.get("nominal_calibration_rows")
    if not isinstance(rows, list) or not rows:
        raise ValueError(
            "the frozen nominal F1 tolerance has no measured calibration rows"
        )
    if any(not isinstance(row, dict) for row in rows):
        raise ValueError("nominal F1 calibration contains an invalid row")
    producers = _calibration_invocations(ctrl, rows, nominal, identity)
    subjects, checks, indices = {}, {}, set()
    constraints = variables.outcome_constraints()
    for row in rows:
        idx, origin = row.get("eval_id"), row.get("origin")
        if (
            type(idx) is not int
            or idx <= 0
            or idx in indices
            or origin not in (*REFERENCE_ORIGINS, "eps_pair")
            or row.get("tolerances") != TOLERANCES[origin]
            or row.get("search_id", search_id) != search_id
            or not isinstance(row.get("run_id"), str)
            or not row["run_id"].strip()
            or producers[row["run_id"]] != row["settings_sha256"]
            or any(
                row.get(k) != nominal.get(k)
                for k in (
                    "base_case_id",
                    "manifest_sha256",
                    "evaluator_inputs_sha256",
                )
            )
        ):
            raise ValueError(
                "F1 calibration rows do not belong to the supplied nominal search and physical base"
            )
        indices.add(idx)
        gate = row.get("gate") or {}
        if gate.get("status") == "ok":
            for name, constraint in constraints.items():
                raw = (gate.get("slacks") or {}).get(name)
                scaled = (gate.get("scaled_slacks") or {}).get(name)
                if (
                    raw is not None
                    and scaled is not None
                    and not _measured_scale(row, name, constraint)
                ):
                    raise ValueError(
                        f"F1 calibration slack {name} differs from its declared scale"
                    )
        if origin == "eps_pair":
            ref = row.get("verifies")
            if type(ref) is not int or ref >= idx or ("eps_pair", ref) in checks:
                raise ValueError("F1 calibration has an invalid or repeated pair")
            checks["eps_pair", ref] = row
        else:
            subjects[idx] = row
    if any(
        ref not in subjects or check.get("x") != subjects[ref].get("x")
        for (_, ref), check in checks.items()
    ):
        raise ValueError(
            "F1 calibration check is not linked to its originally measured coordinates"
        )
    _, widths, evidence, ready = _calibrate(subjects, checks, constraints)
    eps = widths["nearest_rank"]
    if (
        not ready
        or set(eps) != set(constraints)
        or record.get("epsilon_pairs") != evidence
        or record.get("epsilon_g") != eps
        or ctrl.get("epsilon_g") != eps
    ):
        raise ValueError(
            "the stated tolerance differs from the frozen F1 search and its measured pairs"
        )
    return widths


def _constraint_evidence(
    ctrl, original_row, scenario_row, settings, search_id, variant
):
    original = parse_variables(ctrl["nominal_variables"])
    scenario = parse_variables(ctrl["variables"])
    nominal_id = _native_identity(
        ctrl["nominal_search"], original, settings, original_row, search_id
    )
    scenario_id = _native_identity(
        ctrl["scenario_search"],
        scenario,
        settings,
        scenario_row,
        ctrl["isolated_search_id"],
    )
    expected = original.as_json()
    actual = scenario.as_json()
    if variant["entry_id"] == _STAGES:
        # The registered structural sweep may restate the established stage
        # count in the structural initial. Every physical constraint stays fixed.
        stages = _STAGE_FEEDS[variant["choice"]][0]
        for prior, after in zip(expected["structural_tier"], actual["structural_tier"]):
            if (
                prior["id"] == after["id"] == "T101_N"
                and after.get("initial") == stages
            ):
                prior["initial"] = stages
    if expected != actual:
        raise ValueError(
            "nominal and scenario typed variables differ outside the registered change to the physical specification"
        )
    constraints = scenario.outcome_constraints()
    gate = scenario_row["gate"]
    failed = gate.get("status") == "failed" and bool(gate.get("failure_label"))
    if (
        not constraints
        or set(constraints) != set(original_row["gate"].get("slacks") or {})
        or set(constraints) != set(original_row["gate"].get("scaled_slacks") or {})
        or any(not _measured_scale(original_row, k, c) for k, c in constraints.items())
        or (
            not failed
            and (
                not isinstance(ctrl.get("uncertainty_basis"), dict)
                or not ctrl["uncertainty_basis"]
            )
        )
    ):
        raise ValueError(
            "the complete nominal outcome constraints or the common uncertainty basis are missing"
        )
    # A known protocol stop carries no score or limit judgement. Its observed
    # failure can still be retained when no numerical tolerance was supplied.
    eps = (
        None
        if (
            failed
            and ctrl.get("epsilon_g") is None
            and not ctrl.get("nominal_calibration_rows")
        )
        else _nominal_tolerances(ctrl, original, original_row, nominal_id)
    )
    return (
        constraints,
        eps,
        {"nominal": nominal_id.as_dict(), "scenario": scenario_id.as_dict()},
    )


def _measured_equal(left, right):
    if isinstance(right, dict):
        return (
            isinstance(left, dict)
            and left.keys() == right.keys()
            and all(_measured_equal(left[k], v) for k, v in right.items())
        )
    if isinstance(right, list):
        return (
            isinstance(left, list)
            and len(left) == len(right)
            and all(_measured_equal(a, b) for a, b in zip(left, right, strict=True))
        )
    if _finite(right):
        return _finite(left) and same_value(left, right)
    return type(left) is type(right) and left == right


# Both producing versions recorded the subtotal of the persisted E1 rows as the
# total after a paid request lost its end event. The pre-run intent pins the code.
_LEGACY_E1_SUBTOTAL_PRODUCERS = {
    "567b0d5feb8dc8adca0cbb40ed920888e5f6ad1a663f281afb2d5a375b7ae637",
    "d9b81af864a84f755e9ea381429b651daef2faf0b21241f0310b3c1b2eb75cf9",
}


def _solve_timing(log, rows, *, log_observed=True):
    """Use the producing protocol's matched requests and actual ledger durations."""
    from .scenario_observation import _paid_work, _spent_e1

    work = _paid_work(log, rows)
    if not log_observed:
        work["e1_solve_s"] = None
    subtotal = _spent_e1(rows)
    if work["e1_solve_s"] is None:
        work.update(
            e1_ledger_solve_s=subtotal,
            e1_solve_time_status="unknown because E1 requests or their solve durations are incompletely recorded",
        )
    return work, subtotal


def _verified_old_subtotal(ob, custody, log, rows, claimed, subtotal):
    """Recover one superseded value only when the detached original exhibits the old bug."""
    if (
        "row" in ob
        or ob.get("procedural_stop", {}).get("disposition")
        not in ("failed", "incomplete")
        or not _finite(claimed)
        or not _finite(subtotal)
        or claimed != subtotal
    ):
        return False
    release = json.loads(custody["source_text"]["w9_attempt.json"])
    producer = release["intent"].get("source_code", {}).get("scenario_observation.py")
    calls = [
        (idx, event)
        for idx, event in enumerate(log)
        if event["event"] in ("w9.e1.start", "w9.e1.end")
    ]
    if (
        producer not in _LEGACY_E1_SUBTOTAL_PRODUCERS
        or not calls
        or calls[-1][1]["event"] != "w9.e1.start"
    ):
        return False
    # Earlier starts, including served requests, must still witness every durable row.
    cutoff, last = calls[-1]
    earlier, _ = _solve_timing(log[:cutoff], rows)
    return (
        earlier["e1_solve_s"] == subtotal
        and isinstance(last["data"].get("stage"), str)
        and last["data"]["stage"] == ob["procedural_stop"].get("stage")
    )


def _partial_source(envelope, identity):
    inventory = envelope["inventory"]
    texts = envelope["files"]

    def checked(name, pin):
        body = texts.get(name)
        if pin is None and body is None:
            return None
        if (
            not _pin(pin)
            or not isinstance(body, str)
            or hashlib.sha256(body.encode()).hexdigest() != pin
        ):
            raise ValueError(
                "interrupted native attempt changed in its independent inventory"
            )
        return body

    control = json.loads(checked("authority", inventory["authority_sha256"]))
    release = json.loads(checked("attempt", inventory["attempt_sha256"]))
    if (
        release["control"] != control
        or release["authority_sha256"] != inventory["authority_sha256"]
        or release["evidence_version"] != 2
        or control["intent_sha256"] != _digest(release["intent"])
        or release["intent"]["subject"] != identity
        or not control.get("authority_ref")
        or str(UUID(control["attempt_id"])) != control["attempt_id"]
    ):
        raise ValueError(
            "interrupted native attempt has a different pre-run authority or subject"
        )
    logs = _json_lines(checked("log", inventory["log_sha256"]) or "")
    rows = _json_lines(checked("ledger", inventory["ledger_sha256"]) or "")
    uid = control["attempt_id"]
    if any(r["run_id"] != uid or r["base_case_id"] != uid for r in rows):
        raise ValueError(
            "interrupted work includes a different local run, ledger or base"
        )
    blocks = [r["data"] for r in logs if r["event"] == "w9.block"]
    dt = [b["seconds"] for b in blocks]
    d0_only = release["intent"].get("operation") == "independent W9 D0 completion"
    work, _ = _solve_timing(
        logs, rows, log_observed=inventory["log_sha256"] is not None or d0_only
    )
    return {
        "source_attempt_id": uid,
        "operation": release["intent"].get("operation", "native D1 and E1"),
        "authority_sha256": inventory["authority_sha256"],
        "observation_sha256": None,
        "ledger_sha256": inventory["ledger_sha256"],
        "run_log_sha256": inventory["log_sha256"],
        "observation_wall_s": None,
        "duration_status": "incomplete attempt; end time unknown",
        **work,
        "d1_blocks": len(blocks),
        "d1_seconds": sum(dt) if all(_finite(v) and v >= 0 for v in dt) else None,
    }


def record_interrupted_attempt(
    evidence_dir,
    identity,
    *,
    root,
    authority_path,
    authority_sha256,
    attempt_sha256,
    log_sha256,
    ledger_sha256,
):
    """Import an independently inventoried, unrecoverable-without-terminal native attempt."""
    from .scenario_observation import PinnedFile, inspect_incomplete_attempt

    root = Path(root)
    observed = inspect_incomplete_attempt(
        root,
        authority=PinnedFile(Path(authority_path), authority_sha256),
        attempt_sha256=attempt_sha256,
        log_sha256=log_sha256,
        ledger_sha256=ledger_sha256,
    )
    if identity != observed["subject"]:
        raise ValueError(
            "interrupted native attempt is outside this delivered cohort or variant"
        )
    inv = {
        "authority_sha256": authority_sha256,
        "attempt_sha256": attempt_sha256,
        "log_sha256": log_sha256,
        "ledger_sha256": ledger_sha256,
    }
    attempt_body = _read_bytes(root / "w9_attempt.json").decode()
    d0 = (
        json.loads(attempt_body)["intent"].get("operation")
        == "independent W9 D0 completion"
    )
    log_name = "d0_observation.jsonl" if d0 else "observation.jsonl"
    texts = {
        "authority": _read_bytes(Path(authority_path)).decode(),
        "attempt": attempt_body,
        "log": _read_bytes(root / log_name).decode() if log_sha256 else None,
        "ledger": _read_bytes(root / "isolated_search" / e1.LEDGER_NAME).decode()
        if ledger_sha256
        else None,
    }
    env = {"inventory": inv, "files": texts}
    _partial_source(env, identity)
    dest = (
        Path(evidence_dir)
        / "w9"
        / "interrupted"
        / _digest(identity)
        / (_digest(env) + ".json")
    )
    return _publish_immutable(dest, canonical_json(env) + b"\n")


def _interrupted_history(folder, subject):
    if folder is None:
        return []
    directory = Path(folder) / "w9" / "interrupted" / _digest(subject)
    if not _ordinary(directory, missing=True):
        return []
    results = []
    for path in sorted(directory.glob("*.json")):
        env = json.loads(_read_bytes(path))
        if _digest(env) != path.stem:
            raise ValueError("interrupted attempt inventory digest differs")
        results.append(
            {
                "source_sha256": path.stem,
                "source": env,
                "accounting": _partial_source(env, subject),
            }
        )
    return results


def _native_charges(ctrl, ob, custody):
    """Reassemble actual spent work from the signed original isolated process log and ledger."""
    log = _json_lines(custody["source_text"]["observation.jsonl"])
    rows = _json_lines(
        custody["source_text"].get("isolated_search/" + e1.LEDGER_NAME, "")
    )
    paid = ob["accounting"]
    if (
        any(
            type(r["eval_id"]) is not int
            or type(r["n_solves"]) is not int
            or r["n_solves"] < 0
            for r in rows
        )
        or len({r["eval_id"] for r in rows}) != len(rows)
        or any(
            r["run_id"] != ctrl["isolated_run_id"]
            or r["base_case_id"] != ctrl["isolated_base_id"]
            for r in rows
        )
    ):
        raise ValueError(
            "the local ledger contains an unrelated or invalid paid request"
        )
    blocks = [r["data"] for r in log if r["event"] == "w9.block"]
    if blocks != ob.get("blocks", []) or any(b.get("seconds") is None for b in blocks):
        raise ValueError("isolated D1 block provenance differs from its log")
    d1_times = [b["seconds"] for b in blocks]
    d1_s = sum(d1_times) if all(_finite(t) and t >= 0 for t in d1_times) else None
    work, subtotal = _solve_timing(log, rows)
    values = {**work, "d1_blocks": len(blocks), "d1_seconds": d1_s}
    if (
        any(
            type(paid.get(k)) is not int or paid[k] != values[k]
            for k in ("paid_search_rows", "total_e1_rows", "d1_blocks")
        )
        or _digest(paid.get("rows")) != _digest(work["rows"])
        or _digest(paid.get("e1_starts")) != _digest(work["e1_starts"])
    ):
        raise ValueError(
            "declared isolated charges differ from the actual native activity"
        )
    if d1_s is not None and (
        not _finite(paid.get("d1_seconds")) or not same_value(paid["d1_seconds"], d1_s)
    ):
        raise ValueError("isolated D1 duration differs from its original evidence")
    total = work["e1_solve_s"]
    if "e1_solve_s" not in paid:
        raise ValueError("isolated E1 solve duration is missing")
    claimed = paid["e1_solve_s"]
    if total is None:
        if claimed is not None and not _verified_old_subtotal(
            ob, custody, log, rows, claimed, subtotal
        ):
            raise ValueError(
                "an unsupported E1 solve total differs from the original isolated activity"
            )
    elif not _finite(claimed) or not same_value(claimed, total):
        raise ValueError("isolated E1 duration differs from its original evidence")
    clock = paid.get("clock_observation_s")
    wall = paid.get("observation_wall_s")
    supported = (
        _finite(clock)
        and clock >= 0
        and d1_s is not None
        and subtotal is not None
        and (clock > 0 or d1_s + subtotal == 0)
        and clock + 1e-4 >= d1_s + subtotal
        and _finite(wall)
        and same_value(clock, wall)
    )
    wall_status = "unknown or inconsistent with measured stage durations"
    if supported:
        wall_status = (
            "measured"
            if total is not None
            else "wall measured with an unknown total E1 solve duration"
        )
    return (
        {
            **values,
            "source_attempt_id": ctrl["attempt_id"],
            "controls_sha256": custody["controls_sha256"],
            "authority_sha256": ctrl["authority_sha256"],
            "observation_sha256": custody["observation_sha256"],
            "ledger_sha256": ctrl.get("ledger_sha256"),
            "run_log_sha256": ob["run_log_sha256"],
            "observation_wall_s": wall if supported else None,
            "clock_observation_s": clock if _finite(clock) else None,
            "duration_status": wall_status,
            "d0_wall_s": paid.get("d0_wall_s")
            if _finite(paid.get("d0_wall_s")) and paid["d0_wall_s"] >= 0
            else None,
        },
        rows,
        log,
    )


def _closed_recycles(states, open_names=(), *, after_unignore=False):
    return (
        isinstance(states, dict)
        and set(states) == {"RCY-1", "RCY-2"}
        and all(
            isinstance(item, dict)
            and item.get("ignored") is (name in open_names)
            and type(item.get("code")) is int
            and item["code"]
            in ((2,) if name in open_names else (1, 3) if after_unignore else (1,))
            for name, item in states.items()
        )
    )


def _observe_physics(ctrl, ob, primary, rows, variant):
    """Replay measured nominal, costing, paid and saved observations against the true ledger."""
    checks = ob.get("physical_checks") or {}
    if checks != ob["origin"].get("physical_checks") or "nominal" not in checks:
        raise ValueError(
            "no matching fresh physical reads on the delivered verified copy"
        )
    nominal = ctrl["nominal_manifest"]
    effective = ctrl["effective_manifest"]
    nominal_state = checks["nominal"]
    law = ob["origin"]["nominal_observed_law"]
    if not isinstance(nominal_state["law"], dict) or not _same_reactor(
        law, nominal_state["law"]
    ):
        raise ValueError(
            "the independently observed nominal reactor differs from the verified copy"
        )
    completed = "row" in ob
    accounts = ob["accounting"]
    by_id = {r["eval_id"]: r for r in rows}
    candidate = by_id.get(
        ctrl.get("scenario_subject_id", accounts.get("candidate_eval_id"))
    )
    paid_verify = ob.get("row")
    base = next((r for r in rows if r["origin"] == "base"), None)
    expected = {
        "nominal": primary,
        "closed_base": None,
        "paid_candidate": candidate,
        "paid_verify": paid_verify,
        "reporting": paid_verify,
        "cost_e1_base": base,
        "cost_e1_candidate": candidate,
        "cost_e1_verify": paid_verify,
    }
    needed = {
        "nominal",
        "closed_base",
        "paid_candidate",
        "paid_verify",
        "reporting",
        "cost_e1_base",
        "cost_e1_verify",
    }
    if not accounts.get("candidate_served"):
        needed.add("cost_e1_candidate")
    if completed and (
        not needed <= set(checks) or not candidate or paid_verify not in rows
    ):
        raise ValueError(
            "the native alternative is missing a paid, costed or reopened physical observation"
        )
    if set(checks) - set(expected):
        raise ValueError("unknown native physical checkpoint")
    for stage, state in checks.items():
        data = nominal if stage == "nominal" else effective
        variables = parse_variables(
            ctrl["nominal_variables" if stage == "nominal" else "variables"]
        )
        units = data["units"]
        witness = expected[stage]
        # A failed/partially published cost may precede its durable row.
        x = witness["x"] if witness else primary["x"]
        if stage == "cost_e1_base" and witness is None:
            x = {v.id: v.initial for v in variables.variables}
        if (
            not _same_coordinates(state["x"], x)
            or state["units"] != {v.id: v.unit for v in variables.variables}
            or not _same_reactor(law, state["law"])
            or not _finite(state["law"].get("heat_of_reaction_value"))
            or not same_value(
                law["heat_of_reaction_value"], state["law"]["heat_of_reaction_value"]
            )
            or not _closed_recycles(state["recycles"])
            or state["gate"].get("status") != "ok"
        ):
            raise ValueError(
                f"{stage} coordinates, units, reactor law, attachments or physical gate differ"
            )
        _closed_flow({"row": state}, data)
        if witness:
            if metrics_engine.full_study_selected(ctrl["settings"]):
                scope = (
                    ctrl["nominal_search"]["search_id"]
                    if stage == "nominal"
                    else ctrl["isolated_search_id"]
                )
                paid = _paid_costing_operands(witness, scope, state["scale_factor"])
                if _digest(state.get("costing_point")) != _digest(
                    asdict(paid["cost_point"])
                ) or not _same_costing_reads(state["raw"], witness["raw"]):
                    raise ValueError(
                        f"{stage} full-study costing observations differ from the producing attempt"
                    )
            if any(
                not _measured_equal(state[k], witness.get(k))
                for k in ("gate", "raw", "scale_factor")
            ):
                raise ValueError(
                    f"{stage} observed gate, scaled raw or production scaling differs from the producing E1 row"
                )
            if (
                stage in ("nominal", "paid_candidate", "paid_verify", "reporting")
                and state["eval_id"] != witness["eval_id"]
            ):
                raise ValueError(f"{stage} is for a different producing E1 ID")
        if (
            not isinstance(state["raw"], dict)
            or not state["raw"]
            or not _finite(state["scale_factor"])
            or state["scale_factor"] <= 0
        ):
            raise ValueError(f"{stage} lacks measured scaled raw data")
        expected_beds = {
            b["hysys_name"]: b["specs"]["segments"]["value"]
            for b in units["R-101"]["beds"]
        }
        col = units["T-101"]
        vessel = units["V-103"]
        topo = state["topology"]
        col_name = col["hysys_name"]
        pressure = state["stream_pressures_kPa"]
        flash = topo[vessel["hysys_name"]]
        drop = vessel["specs"]["VesselPressureDrop"]["value"]
        inlet = data["streams"]["Separator liquid"]["hysys_name"]
        products = [data["streams"][k]["hysys_name"] for k in ("S17", "S18")]
        full_study = metrics_engine.full_study_selected(ctrl["settings"])
        if full_study:
            attempt = _study_flash_attempt(
                variables, x, state["x"], state["column_stages"]
            )
            _study_flash_check(
                attempt,
                variant,
                stage == "nominal",
                pressure,
                inlet,
                products,
                state["drop_kPa"],
            )
        bed1, bed2 = [b["hysys_name"] for b in units["R-101"]["beds"]]
        heaters = [
            name
            for name, item in topo.items()
            if name != col_name and state["column_feed"] in item["products"]
        ]
        mixers = [
            name
            for name, item in topo.items()
            if len(item["feeds"]) == 2
            and set(topo[bed1]["products"]) & set(item["feeds"])
            and set(topo[bed2]["feeds"]) <= set(item["products"])
        ]
        expected_components = (
            (ctrl.get("nominal_design_basis") or {}).get("components") or {}
        ).get("required")
        if (
            len(heaters) != 1
            or topo[heaters[0]]["feeds"] != [products[1]]
            or len(mixers) != 1
            or expected_components is not None
            and set(expected_components) != set(state["components"])
        ):
            raise ValueError(
                f"{stage} physical flash/heater/column, quench/beds or component inventory differs"
            )
        if (
            state["property_package"] != data["completion"]["property_package"]["to"]
            or not isinstance(state["components"], list)
            or not state["components"]
            or state["components"]
            != (data.get("component_order") or nominal_state["components"])
            or len(set(state["components"])) != len(state["components"])
            or topo != nominal_state["topology"]
            or len(topo) < 6
            or not {col_name, vessel["hysys_name"], *expected_beds} <= set(topo)
            or any(
                not isinstance(item.get("ports"), dict)
                or not item.get("feeds")
                or not item.get("products")
                for item in topo.values()
            )
            or topo[col_name]["feeds"] != [state["column_feed"]]
            or state["column_feed"] != nominal_state["column_feed"]
            or not any(
                op != col_name and state["column_feed"] in t["products"]
                for op, t in topo.items()
            )
            or state["bed_segments"] != expected_beds
            or any(type(n) is not int for n in state["bed_segments"].values())
            or type(state["column_stages"]) is not int
            or state["column_stages"] != col["stages"]["value"]
            or state["feed_stages"]
            != [str(col["feed_stage"]["value"]) + "__Main Tower"]
            or not _finite(state["drop_kPa"])
            or (not full_study and not same_value(state["drop_kPa"], drop))
            or flash["feeds"] != [inlet]
            or set(flash["products"]) != set(products)
            or set(pressure) != {inlet, *products}
            or not all(_finite(v) for v in pressure.values())
            or (
                not full_study
                and (
                    not same_value(pressure[inlet], 2390)
                    or any(
                        not same_value(pressure[inlet] - pressure[p], drop)
                        for p in products
                    )
                )
            )
        ):
            raise ValueError(
                f"{stage} package, components, observed connections, stage geometry or flash pressures differ"
            )
    if variant["entry_id"] == _CLOSURE:
        trace = ob.get("joint_trace", [])
        if variant["choice"] == "both together" and completed:
            if not _closed_recycles(trace[-1].get("recycle_state")):
                raise ValueError(
                    "joint release did not measure both recycles active and converged"
                )
        elif variant["choice"] == "RCY-2 first":
            plateaus = [event for event in trace if event.get("event") == "plateau"]
            expect = ["close:RCY-2", "column:RCY-2", "close:RCY-1", "column:RCY-1"]
            if (
                [e.get("stage") for e in plateaus] != expect[: len(plateaus)]
                or (completed and len(plateaus) != 4)
                or any(
                    not _closed_recycles(
                        e["recycles"],
                        ("RCY-1",) if i < 2 else (),
                        after_unignore=e["stage"].startswith("close:"),
                    )
                    for i, e in enumerate(plateaus)
                )
            ):
                raise ValueError(
                    "ordered recycle closure lacks its measured single-loop and two-loop plateaux"
                )


def _partial_native(ctrl, ob, proof, verified, charges, logs):
    stop = ob.get("procedural_stop") or {}
    if (
        stop.get("disposition") not in ("failed", "incomplete")
        or not stop.get("reason")
        or not stop.get("stage")
        or not stop.get("exception_type")
        or not any(r["event"] == "w9.stop" and r["data"] == stop for r in logs)
        or any(
            k in ob
            for k in ("row", "scenario_case_sha256", "readback_case_sha256", "metrics")
        )
    ):
        raise ValueError(
            "missing attributable terminal disposition or an incomplete attempt claims a final result"
        )
    return (
        "failed" if stop["disposition"] == "failed" else "unassessed",
        {},
        {
            "route": "HYSYS",
            "scope": "isolated native attempt stopped during processing",
            "model_version": ctrl["producer_sha256"],
            "binding": verified,
            "authority_ref": ctrl["authority_ref"],
            "pins": {
                "comparison_basis": _digest(
                    [
                        ctrl["effective_manifest"],
                        ctrl["variables"],
                        ctrl["settings"]["sha256"],
                    ]
                ),
                "controls": proof["controls_sha256"],
                "observation": proof["observation_sha256"],
                "run_log": ob["run_log_sha256"],
            },
            "custody": proof,
            "accounting": charges,
            "procedural_stop": stop,
        },
        f"{stop['disposition']} {stop['stage']}: {stop['reason']}",
        [],
    )


def _native_source_matches(filename, pin, ctrl, custody):
    if pin == _source_pin(filename):
        return True
    if metrics_engine.full_study_selected(ctrl.get("settings", {})):
        return False
    release = json.loads(custody["source_text"]["w9_attempt.json"])["intent"]
    original = release.get("source_code", {})
    if original.get(filename) != pin:
        return False
    if filename == "evaluator.py" and pin == _PRE_STUDY_SOURCES[filename]:
        # Check both original modules against their independently retained copy.
        _verify_tray_sources(
            {k: original.get(k) for k in _PRE_STUDY_SOURCES}, metrics_engine.VERSION
        )
        return True
    # The joint-recycle reader's body, procedure and physical evidence checks
    # were unchanged when full-study costing was added to the observation module.
    return (
        filename == "scenario_observation.py"
        and pin == "2b31fab8ce0f13d07f4625b375310a9fe01cc1d4ed506b2372e69661c19535d3"
    )


def _external_native(
    handoff, variant, verified, row, search_id, *, archived=None, evidence_dir=None
):
    key = variant["entry_id"]
    if not variant["recognized"] or key not in _NATIVE_READERS:
        raise ValueError(_absent(variant))
    ctrl, ob, custody = _receipt_bundle(
        handoff,
        kind="isolated_native",
        archived=archived,
        evidence_dir=evidence_dir,
        search_id=search_id,
        variant=variant,
        verified=verified,
    )
    nominal, effective = ctrl.get("nominal_manifest"), ctrl.get("effective_manifest")
    if (
        not isinstance(nominal, dict)
        or not isinstance(effective, dict)
        or manifest_sha256(nominal) != verified["manifest_sha256"]
    ):
        raise ValueError(
            "frozen scenario or nominal manifest is missing or differs from the verify row"
        )
    module, method = _native_reader(variant)
    rowless = (
        "row" not in ob
        and key == _CLOSURE
        and (ob.get("startup_outcome") or {}).get("status") == "failed"
    )
    producer = (
        "sketch2sim.optim.specification_exec._Run"
        if rowless
        else "sketch2sim.optim.evaluator.Evaluator"
    )
    producer_file = "specification_exec.py" if rowless else "evaluator.py"
    if (
        ctrl.get("reader") != f"sketch2sim.optim.{module}.{method}"
        or not _native_source_matches(
            f"{module}.py", ctrl.get("reader_sha256"), ctrl, custody
        )
        or ctrl.get("producer") != producer
        or not _native_source_matches(
            producer_file, ctrl.get("producer_sha256"), ctrl, custody
        )
    ):
        raise ValueError(
            "the effective process reader or external E1 producer differs from the reviewed implementation"
        )
    charges, paid_rows, logs = _native_charges(ctrl, ob, custody)
    if "row" in ob and charges["e1_solve_s"] is None:
        # A missing row duration alone does not disqualify a completed scientific
        # read. Reconcile the calls as well, including an open intermediate start.
        calls = [
            (r["event"], r["data"].get("stage"))
            for r in logs
            if r["event"] in ("w9.e1.start", "w9.e1.end")
        ]
        expected = [
            (event, start.get("stage"))
            for start in charges["e1_starts"]
            for event in ("w9.e1.start", "w9.e1.end")
        ]
        if charges["e1_ledger_solve_s"] is not None or calls != expected:
            raise ValueError(
                "the isolated process claims a final reporting result after an unfinished E1 request"
            )
    if "row" not in ob and not rowless:
        nominal_var = parse_variables(ctrl["nominal_variables"])
        _native_identity(
            ctrl["nominal_search"], nominal_var, ctrl["settings"], row, search_id
        )
        if (
            ctrl["settings"]["sha256"] != verified["settings_sha256"]
            or settings_sha256(ctrl["settings"]) != verified["settings_sha256"]
            or ctrl["isolated_run_id"] != ctrl["attempt_id"]
            or ctrl["isolated_run_id"] == verified["run_id"]
            or ctrl["isolated_base_id"] == verified["base_case_id"]
        ):
            raise ValueError(
                "incomplete attempt lacks its distinct process identity and original frozen settings"
            )
        return _partial_native(ctrl, ob, custody, verified, charges, logs)
    if "modelling_register_sha256" in verified or metrics_engine.full_study_selected(
        ctrl["settings"]
    ):
        _require_full_study_native(
            parse_variables(ctrl["nominal_variables"]),
            row["x"],
            nominal["units"]["T-101"]["stages"]["value"],
        )
    _observe_physics(ctrl, ob, row, paid_rows, variant)
    expected = deepcopy(nominal)
    if key == _SEGMENTS:
        overrides = _segment_inputs(expected, ob, variant["choice"])
    elif key == _PRESSURE:
        overrides = _pressure_inputs(expected, ob)
    elif key == _PACKAGE:
        overrides = _package_inputs(expected, ob, ctrl)
    elif key == _STAGES:
        overrides = _stage_inputs(expected, ob, ctrl, variant["choice"])
    else:
        overrides = (
            _joint_inputs(expected, ob)
            if variant["choice"] == "both together"
            else _closure_inputs(expected, ob)
        )
    effective_hash = manifest_sha256(effective)
    if effective_hash != manifest_sha256(expected) or effective.get(
        "component_order"
    ) != expected.get("component_order"):
        raise ValueError(
            "effective process manifest differs beyond the registered change"
        )
    common = ctrl.get("common_process")
    if (
        not isinstance(common, dict)
        or any(common.get(k) != v for k, v in overrides.items())
        or ob.get("effective_process_sha256") != _digest(common)
    ):
        raise ValueError(
            "effective process configuration does not identify the registered variant"
        )

    obs = ob.get("row") or {}
    scenario_case = ob.get("scenario_case_sha256")
    matched_case = (
        _pin(scenario_case)
        and ob.get("readback_case_sha256") == scenario_case
        and ctrl.get("saved_scenario_case_sha256") == scenario_case
    )
    # A certified startup failure can end before any output case exists.
    # Accept only the direct verified input copy and the actual stopped D1 trace.
    stopped_on_input = (
        key == _CLOSURE
        and (ob.get("startup_outcome") or {}).get("status") == "failed"
        and obs.get("gate", {}).get("status") == "failed"
        and scenario_case is None
        and ob.get("readback_case_sha256") is None
        and ctrl.get("saved_scenario_case_sha256") is None
        and ob.get("input_case_sha256")
        == ctrl.get("isolated_input_case_sha256")
        == verified["case_sha256"]
    )
    if rowless or not stopped_on_input:
        _case_origin(ctrl, ob, verified, row, variant, effective_hash, rowless)
    if rowless:
        return _stopped_before_e1(
            ctrl,
            ob,
            custody,
            verified,
            row,
            search_id,
            variant,
            overrides,
            effective_hash,
        )
    same_science = key == _CLOSURE and variant["choice"] == "both together"
    if (
        not (matched_case or stopped_on_input)
        or ctrl.get("scenario_row_sha256") != _digest(obs)
        or obs.get("x") != row["x"]
        or obs.get("tolerances") != "reporting"
        or obs.get("origin") != "verify"
        or obs.get("manifest_sha256") != effective_hash
        or not _pin(ctrl.get("scenario_evaluator_inputs_sha256"))
        or obs.get("evaluator_inputs_sha256")
        != ctrl["scenario_evaluator_inputs_sha256"]
        or not ctrl.get("isolated_search_id")
        or ((ctrl["isolated_search_id"] == search_id) != same_science)
        or not ctrl.get("isolated_run_id")
        or ctrl["isolated_run_id"] == verified["run_id"]
        or obs.get("run_id") != ctrl["isolated_run_id"]
        or ctrl.get("isolated_base_id") in (None, "", verified["base_case_id"])
        or obs.get("base_case_id") != ctrl["isolated_base_id"]
        or type(ctrl.get("scenario_subject_id")) is not int
        or obs.get("verifies") != ctrl["scenario_subject_id"]
        or not _pin(ob.get("run_log_sha256"))
    ):
        raise ValueError(
            "native E1 row lacks a matching isolated search, manifest, subject, physical inputs, log or reporting tolerances"
        )
    settings = ctrl.get("settings")
    if (
        not isinstance(settings, dict)
        or settings.get("sha256") != verified["settings_sha256"]
        or settings_sha256(settings) != settings["sha256"]
        or obs.get("settings_sha256") != settings["sha256"]
    ):
        raise ValueError(
            "scenario and selected verify point do not have the authenticated frozen settings"
        )
    constraints, widths, identities = _constraint_evidence(
        ctrl, row, obs, settings, search_id, variant
    )
    units = {name: constraint.slack_unit for name, constraint in constraints.items()}
    common_basis = {
        "process": common,
        "manifest_sha256": effective_hash,
        "settings": settings_identity_sha256(settings),
        "constraints": {k: c.as_entry() for k, c in constraints.items()},
        "search_inputs": identities,
        "epsilon_g": None if widths is None else widths["nearest_rank"],
        "epsilon_g_estimator": "nearest_rank" if widths is not None else None,
        "epsilon_g_by_estimator": widths,
        "calibration_pairs_sha256": None
        if widths is None
        else _digest(ctrl["nominal_search"]["epsilon_pairs"]),
        "uncertainty": ctrl.get("uncertainty_basis"),
        "producer_sha256": ctrl["producer_sha256"],
        "reader_sha256": ctrl["reader_sha256"],
    }
    source = {
        "route": "HYSYS",
        "scope": "external isolated assessment",
        "model_version": ctrl["producer_sha256"],
        "authority_ref": ctrl["authority_ref"],
        "binding": verified,
        "overrides": overrides,
        "pins": {
            "comparison_basis": _digest(common_basis),
            "controls": custody["controls_sha256"],
            "observation": custody["observation_sha256"],
            "run_log": ob["run_log_sha256"],
        },
        "accounting": charges,
        "custody": custody,
        "common_basis": common_basis,
    }
    gate = obs.get("gate") or {}
    if gate.get("status") == "failed" and gate.get("failure_label"):
        return "failed", {}, source, f"failed protocol: {gate['failure_label']}", []
    _closed_flow(ob, effective)
    signed, scaled = gate.get("slacks"), gate.get("scaled_slacks")
    if (
        gate.get("status") != "ok"
        or not isinstance(signed, dict)
        or not isinstance(scaled, dict)
        or set(signed) != set(constraints)
        or set(scaled) != set(constraints)
        or ob.get("slack_units") != units
        or any(not _measured_scale(obs, k, c) for k, c in constraints.items())
        or not _finite(obs.get("scale_factor"))
        or obs["scale_factor"] <= 0
        or ob.get("objective_units") != UNITS
    ):
        raise ValueError(
            "complete native measured slacks, scalings, units or objective evidence is missing"
        )
    assessments = {}
    for method, eps in widths.items():
        near = [
            k
            for k, width in eps.items()
            if (signed[k] == 0 if width == 0 else abs(scaled[k]) <= width)
        ]
        feasible = all(
            (signed[k] >= 0 if width == 0 else scaled[k] >= -width)
            for k, width in eps.items()
        )
        assessments[method] = {
            "outcome": "feasible" if feasible else "infeasible",
            "at_limit": near,
            "epsilon_g": eps,
        }
    source["estimator_comparison"] = assessments
    outcomes = {a["outcome"] for a in assessments.values()}
    official = assessments["nearest_rank"]
    outcome, limit = official["outcome"], official["at_limit"]
    source["official_estimator"] = "nearest_rank"
    reason = (
        "classified using the measured nearest-rank F1 widths on the signed constraints"
    )
    if len(outcomes) > 1:
        reason += "; linear interpolation gives a different feasibility classification"
    elif any(result["at_limit"] != limit for result in assessments.values()):
        reason += "; linear interpolation gives different at-limit membership"
    metrics = obs.get("metrics")
    if not isinstance(metrics, dict):
        raise ValueError("external E1 assessment lacks its metrics record")
    values = {
        **{k: metrics.get(k) for k in OBJECTIVES},
        TAC: (obs.get("derived") or {}).get(TAC),
    }
    if any(v is not None and not _finite(v) for v in values.values()):
        raise ValueError("external observation contains a nonfinite objective")
    return (
        outcome,
        values,
        source,
        reason,
        limit,
    )


def tray_evaluator_inputs(
    *,
    search_settings,
    reporting_settings,
    bed_areas_m2,
    reference_flows_kgmole_h,
    bed_void_fractions,
    raw_reads,
    utilities,
    gate_inputs,
    ladder_version,
):
    """Serialize the producing E1 constructor inputs for offline nominal E2 verification.

    Supply the same physical operands used by the original evaluator, including
    the complete raw read plan. The original row's independent input digest is
    the authority. The original E2 engine configuration is derived separately.
    """
    groups = e1._check_raw_reads(raw_reads)
    return {
        "sources": {
            name: sha256_file(Path(__file__).with_name(name))
            for name in ("evaluator.py", "metrics_engine.py")
        },
        "search_settings": e1._set_rows(
            e1._check_settings_set(search_settings, "search")
        ),
        "reporting_settings": e1._set_rows(
            e1._check_settings_set(reporting_settings, "reporting")
        ),
        "bed_areas_m2": dict(bed_areas_m2),
        "reference_flows_kgmole_h": dict(reference_flows_kgmole_h),
        "bed_void_fractions": None
        if bed_void_fractions is None
        else dict(bed_void_fractions),
        "raw_reads": {
            group: {key: read.model_dump(mode="json") for key, read in reads.items()}
            for group, reads in groups.items()
        },
        "utilities": None if utilities is None else dict(utilities),
        "gate_inputs": None
        if gate_inputs is None
        else gate_inputs.model_dump(mode="json"),
        "ladder_version": ladder_version,
    }


def verify_tray_economics(settings, plan, witness, verify_row):
    """Return the nominal configuration digest only when the producing E1 digest proves it."""
    return _verified_tray_engine(
        settings, plan, witness, verify_row
    ).configuration_sha256


# Before full-study costing, the host retained the two source files used by
# both historical E2 signatures. Recheck both original files before reuse.
_PRE_STUDY_ARCHIVE = (
    Path(__file__).resolve().parents[2]
    / "runs/first_e1_host_run6_attempt3/registered_sources/sketch2sim/optim"
)
_PRE_STUDY_SOURCES = {
    "evaluator.py": "4804e297d3290d0adae82572eeb6587dc48487559ace6753fe3bdede90853583",
    "metrics_engine.py": "fe5498eaa4d18b3c4ad06b924c1d023cdb7c3f9a57b7c6305bd4b2af81b1f502",
}


def _verify_tray_sources(sources, version):
    names = ("evaluator.py", "metrics_engine.py")
    current = {name: _source_pin(name) for name in names}
    if sources == current:
        return
    if (
        version in (metrics_engine.VERSION, metrics_engine.SCOPED_VERSION)
        and sources == _PRE_STUDY_SOURCES
        and all(
            _ordinary(_PRE_STUDY_ARCHIVE / name, missing=True)
            and sha256_file(_PRE_STUDY_ARCHIVE / name) == sources[name]
            for name in names
        )
    ):
        return
    raise ValueError("the producing E1 or E2 source is unavailable or differs")


def _verified_tray_engine(settings, plan, witness, verify_row):
    if not isinstance(witness, Mapping):
        raise ValueError(
            "the original E1 constructor inputs for the tray economic plan are unavailable"
        )
    if settings_sha256(settings) != settings.get("sha256") or settings.get(
        "sha256"
    ) != verify_row.get("settings_sha256"):
        raise ValueError(
            "the original frozen E1 settings do not match this verification"
        )
    # E2 copies these mappings with dict() and discards the drive subtype for
    # heat duties. Validate the supplied representation before either operation.
    if not isinstance(plan, EnginePlan):
        raise ValueError("tray economics requires an E2 engine plan")
    for key in ("molecular_weights", "compressor_efficiency", "beds", "columns"):
        if not isinstance(getattr(plan, key), Mapping):
            raise ValueError(f"the E2 tray plan requires an object for {key}")
    if not isinstance(plan.energy_streams, (tuple, list)):
        raise ValueError("the E2 tray plan requires an array of energy streams")
    for stream in plan.energy_streams:
        if not isinstance(stream, EnergyStreamPlan) or (
            stream.unit_type is not None and not isinstance(stream.unit_type, str)
        ):
            raise ValueError(
                "each E2 energy stream requires an optional string unit_type"
            )
    if plan.costing_binding is not None and "capex_inputs" not in settings:
        raise ValueError(
            "historical E1 costing inputs cannot authenticate a D0 purchase binding"
        )
    engine = MetricsEngine(settings=settings, plan=plan)
    if engine.version == metrics_engine.FULL_STUDY_VERSION:
        paid = verify_row.get("e2_breakdown") or {}
        if any(
            getattr(plan.costing_binding, field) != paid.get(field)
            for field in ("modelling_register_sha256", "com_registry_sha256")
        ):
            raise ValueError(
                "the E2 plan has a different producing modelling or COM register"
            )
    try:
        fields = dict(witness)
        sources = fields.pop("sources")
        _verify_tray_sources(sources, engine.version)
        if set(fields) != {
            "search_settings",
            "reporting_settings",
            "bed_areas_m2",
            "reference_flows_kgmole_h",
            "bed_void_fractions",
            "raw_reads",
            "utilities",
            "gate_inputs",
            "ladder_version",
        }:
            raise ValueError(
                "the historical record lacks the complete original E1 constructor inputs"
            )
        for key in ("search_settings", "reporting_settings"):
            rows = fields[key]
            parsed = {tuple(row[:3]): row[3] for row in rows if len(row) == 4}
            if len(parsed) != len(rows):
                raise ValueError("invalid or duplicated original evaluator setting")
            fields[key] = parsed
        fields["raw_reads"] = {
            group: {key: Read.model_validate(entry) for key, entry in reads.items()}
            for group, reads in fields["raw_reads"].items()
        }
        fields["gate_inputs"] = GateInputs.model_validate(fields["gate_inputs"])
        original = e1.evaluator_inputs_sha256(
            **fields,
            engine_version=engine.version,
            engine_configuration_sha256=engine.configuration_sha256,
        )
    except (TypeError, KeyError, AttributeError, IndexError) as exc:
        raise ValueError(f"incomplete original E1 constructor evidence: {exc}") from exc
    if original != verify_row.get("evaluator_inputs_sha256"):
        raise ValueError(
            "the economic plan does not reproduce the producing E1 evaluator inputs digest"
        )
    return engine


def _plan_from_evidence(data):
    def array(values):
        if not isinstance(values, (list, tuple)):
            raise ValueError("the archived E2 plan requires an array for this field")
        return tuple(values)

    if not isinstance(data, Mapping):
        raise ValueError("the archived E2 plan must be an object")
    plan = deepcopy(data)
    for key in ("components", "units"):
        plan[key] = array(plan[key])
    plan["energy_streams"] = tuple(
        EnergyStreamPlan(**item) for item in array(plan["energy_streams"])
    )
    for key in ("feeds", "credited_streams"):
        if plan[key] is not None:
            plan[key] = tuple(
                StreamPlan(**{**item, "components": array(item["components"])})
                for item in array(plan[key])
            )
    for key in ("beds", "columns"):
        if key in plan:
            plan[key] = {name: array(values) for name, values in plan[key].items()}
    binding = plan.get("costing_binding")
    if binding is not None:
        for key in ("duties", "temperatures"):
            if not isinstance(binding[key], Mapping):
                raise ValueError(
                    f"the archived costing binding requires an object for {key}"
                )
            binding[key] = {
                name: array(values) for name, values in binding[key].items()
            }
        binding["bed_names"] = array(binding["bed_names"])
        if "study_ports" in binding or "reference_bed_diameters_m" in binding:
            ports = binding.get("study_ports")
            if not isinstance(ports, Mapping) or not all(
                isinstance(roles, Mapping)
                and all(isinstance(info, Mapping) for info in roles.values())
                for roles in ports.values()
            ):
                raise ValueError(
                    "the archived full-study ports require a mapping of named physical bindings"
                )
            plan["costing_binding"] = metrics_engine.FullStudyCostingBinding(**binding)
        else:
            plan["costing_binding"] = CostingBinding(**binding)
    restored = EnginePlan(**plan)
    # Scoped receipts contain the full dataclass. A JSON object used in place
    # of an array could otherwise be coerced into the same tuple of keys.
    if binding is not None and _digest(asdict(restored)) != _digest(data):
        raise ValueError("the archived scoped E2 plan has a different JSON structure")
    return restored


def record_assessment(
    *,
    evidence_dir,
    register,
    variant_key,
    point,
    verify_row,
    case_sha256,
    attempt,
    outcome,
    values,
    source,
    reason=None,
    at_limit=(),
    search_id=None,
    point_file_sha256=None,
    trusted_sources=None,
):
    """Import an external claim. Only independent, subject-bound evidence can resolve it."""
    variant = next(
        (v for v in scenario_variants(register) if v["key"] == variant_key), None
    )
    if variant is None:
        raise ValueError("variant is absent from the frozen register")
    if not isinstance(source, Mapping) or source.get("route") != variant["route"]:
        raise ValueError("assessment route differs from its register")
    if (
        outcome not in {"feasible", "infeasible", "failed", "unassessed"}
        or not isinstance(values, Mapping)
        or set(values) - UNITS.keys()
        or any(v is not None and not _finite(v) for v in values.values())
    ):
        raise ValueError("invalid asserted disposition or metric")
    verified = _verified_source(point, verify_row, case_sha256)
    claimed = {
        "outcome": outcome,
        "values": dict(values),
        "reason": reason,
        "at_limit": list(at_limit),
        "source": dict(source),
    }
    try:
        if variant["route"] == "E2":
            if (
                source.get("binding") != verified
                or source.get("override")
                != {"sizing.tray_efficiency_distillation": 0.7}
                or source.get("pins", {}).get("scaled_raw")
                != _digest(verify_row.get("raw"))
                or not isinstance(trusted_sources, Mapping)
                or source.get("stage_evidence", {}).get("controls_sha256")
                != trusted_sources.get("controls_sha256")
            ):
                raise ValueError(
                    "external E2 evidence does not bind the subject, scaled raw, case, stage authority and exact registered override"
                )
            outcome, values, source, reason = _calculate_tray(
                variant,
                point,
                verify_row,
                verified,
                source["nominal_settings"],
                _plan_from_evidence(source["plan"]),
                trusted_sources,
                search_id,
                source.get("evaluator_inputs"),
                evidence_dir=evidence_dir,
            )
            if outcome == "feasible" and any(
                claimed["source"].get(k) != source[k]
                for k in ("model_version", "alternate_settings_sha256")
            ):
                raise ValueError(
                    "external E2 model version or alternate settings differ from the authenticated calculation"
                )
            at_limit = point.get("at_limit", ()) if outcome == "feasible" else ()
        else:
            outcome, values, source, reason, at_limit = _external_native(
                trusted_sources,
                variant,
                verified,
                verify_row,
                search_id,
                evidence_dir=evidence_dir,
            )
        source["asserted"] = {
            "outcome": claimed["outcome"],
            "values": claimed["values"],
            "reason": claimed["reason"],
        }
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        outcome, values, reason, at_limit = "unassessed", {}, str(exc), ()
        source = {
            "route": variant["route"],
            "scope": "retained unverified claim",
            "provided_artifacts": _preserve_claim(
                trusted_sources,
                "verified_tray_read" if variant["route"] == "E2" else "isolated_native",
                evidence_dir=evidence_dir,
            ),
            "asserted": claimed,
        }
        if variant["route"] == "HYSYS":
            try:
                ctrl, ob, proof = _receipt_bundle(
                    trusted_sources,
                    kind="isolated_native",
                    search_id=search_id,
                    variant=variant,
                    verified=verified,
                    evidence_dir=evidence_dir,
                )
                source["provided_artifacts"] = proof
                source["accounting"] = _native_charges(ctrl, ob, proof)[0]
            except (OSError, ValueError, KeyError, TypeError, AttributeError):
                pass
    return _record(
        evidence_dir=evidence_dir,
        variant=variant,
        point=point,
        verify_row=verify_row,
        verified=verified,
        attempt=attempt,
        outcome=outcome,
        values=values,
        source=source,
        reason=reason,
        at_limit=at_limit,
        search_id=search_id,
        point_file_sha256=point_file_sha256,
    )


def assess_tray_efficiency(
    *,
    evidence_dir,
    register,
    point,
    verify_row,
    case_sha256,
    settings,
    plan: EnginePlan,
    stage_readback,
    evaluator_inputs=None,
    attempt=1,
    search_id=None,
    point_file_sha256=None,
):
    """Run E2 on the original production-scaled reads, changing only tray efficiency.

    stage_readback points to the independent, pre-pinned external observation
    package (root and controls_sha256). The real read producer must have observed
    NumberOfTrays on this precise saved verify case.
    """
    variants = [
        v
        for v in scenario_variants(register)
        if v["entry_id"] == _TRAYS and v["recognized"] and v["route"] == "E2"
    ]
    if len(variants) != 1:
        raise ValueError("exact registered E2 tray alternative missing or ambiguous")
    verified = _verified_source(point, verify_row, case_sha256)
    outcome, values, source, reason = _calculate_tray(
        variants[0],
        point,
        verify_row,
        verified,
        settings,
        plan,
        stage_readback,
        search_id,
        evaluator_inputs,
        evidence_dir=evidence_dir,
    )
    return _record(
        evidence_dir=evidence_dir,
        variant=variants[0],
        point=point,
        verify_row=verify_row,
        verified=verified,
        attempt=attempt,
        outcome=outcome,
        values=values,
        source=source,
        reason=reason,
        at_limit=point.get("at_limit", ()) if outcome == "feasible" else (),
        search_id=search_id,
        point_file_sha256=point_file_sha256,
    )


def _tray_common_basis(
    plan, settings, model_version, *, calculator_sha256, recorded_plan=None
):
    # Archived layouts may omit fields whose historical defaults the decoder restores.
    common_plan = asdict(plan) if recorded_plan is None else deepcopy(recorded_plan)
    common_plan["columns"] = {
        k: {"has_condenser_or_reboiler": v[1]} for k, v in plan.columns.items()
    }
    return {
        "model": model_version,
        "calculator_source_sha256": calculator_sha256,
        "settings": settings_identity_sha256(settings),
        "override": {"sizing.tray_efficiency_distillation": 0.7},
        "common_plan": common_plan,
        "units": UNITS,
    }


def _alternate_tray_settings(settings):
    alternate = deepcopy(dict(settings))
    tray = alternate.get("sizing", {}).get(_EFF)
    if not isinstance(tray, dict) or tray.get("value") != 0.6:
        raise ValueError("registered nominal efficiency is not established as 0.6")
    tray["value"] = 0.7
    alternate["sha256"] = settings_sha256(alternate)
    return alternate


def _tray_values(metrics, derived):
    values = {key: metrics[key] for key in OBJECTIVES}
    values[TAC] = None if derived is None else derived[TAC]
    if any(value is not None and not _finite(value) for value in values.values()):
        raise ValueError("tray economics contains a nonfinite or nonnumeric value")
    missing_cost = values["capex_MUSD"] is None or values["opex_MUSD_y"] is None
    if missing_cost != (derived is None) or (
        derived is not None and values[TAC] is None
    ):
        raise ValueError("tray TAC availability differs from its saved cost inputs")
    return values


def _same_costing_reads(actual, expected):
    """The supplemental evidence keeps exact native units, targets, nulls and scale."""
    fields = (
        *metrics_engine.costing_read_members(),
        "costing_reference",
        "costing_scale_factor",
        "costing_read_issues",
        "costing_point",
    )
    return all(
        (k in actual) == (k in expected)
        and _digest(actual.get(k)) == _digest(expected.get(k))
        for k in fields
    )


def _verify_observed_costing_binding(engine_plan, stage):
    binding = engine_plan.costing_binding
    if isinstance(binding, metrics_engine.FullStudyCostingBinding):
        signed = json.loads(stage["controls_json"]).get("full_study_costing_binding")
        if _digest(signed) != _digest(asdict(binding)):
            raise ValueError(
                "the verified tray observation has different full-study D0/D1 costing ports or registries"
            )


def _paid_costing_operands(row, search_id, observed_scale):
    """Recover the producing final attempt and its solved scale from its signed row."""
    breakdown = row.get("e2_breakdown")
    raw = row.get("raw")
    if not isinstance(breakdown, Mapping) or not isinstance(raw, Mapping):
        raise ValueError(
            "the full-study costing row needs its producing breakdown and captured raw reads"
        )
    recorded = breakdown.get("costing_point")
    if not isinstance(recorded, Mapping) or set(recorded) != {
        "search_id",
        "run_id",
        "eval_id",
        "attempt_id",
    }:
        raise ValueError("the full-study costing point is missing or incomplete")
    cost_point = CostPoint(**recorded)
    if (
        not cost_point.valid()
        or not _pin(search_id)
        or cost_point.search_id != search_id
        or cost_point.run_id != row.get("run_id")
        or type(row.get("eval_id")) is not int
        or cost_point.eval_id != row["eval_id"]
        or UUID(cost_point.attempt_id).hex != cost_point.attempt_id
        or _digest(raw.get("costing_point")) != _digest(recorded)
    ):
        raise ValueError(
            "the full-study costing point differs from the producing evaluation"
        )
    scales = (
        observed_scale,
        row.get("scale_factor"),
        breakdown.get("costing_scale_factor"),
        raw.get("costing_scale_factor"),
    )
    if not all(
        _finite(value) and value > 0 and value == observed_scale for value in scales
    ):
        raise ValueError(
            "the full-study costing scale differs from the producing evaluation"
        )
    return {"scale_factor": observed_scale, "cost_point": cost_point}


def _calculate_tray(
    variant,
    point,
    verify_row,
    verified,
    settings,
    plan,
    stage_readback,
    search_id,
    evaluator_inputs,
    *,
    evidence_dir=None,
):
    source = {
        "route": "E2",
        "scope": "E2 replay on verified production-scaled reads",
        "pins": {"verify_row": verified["verify_row_sha256"]},
        "override": {"sizing.tray_efficiency_distillation": 0.7},
    }
    if isinstance(stage_readback, Mapping) and stage_readback.get(
        "execution_start_sha256"
    ):
        pin = stage_readback["execution_start_sha256"]
        if not _pin(pin):
            raise ValueError("invalid E2 execution start digest")
        source["execution_start_sha256"] = pin
    values = {}
    outcome = "unassessed"
    try:
        if (
            not isinstance(settings, Mapping)
            or settings.get("sha256") != verified["settings_sha256"]
            or settings_sha256(dict(settings)) != settings["sha256"]
        ):
            raise ValueError(
                "nominal frozen settings do not match verify content digest"
            )
        if (
            not isinstance(plan, EnginePlan)
            or "T-101" not in plan.units
            or {u for u, (_, d) in plan.columns.items() if d} != {"T-101"}
        ):
            raise ValueError("global distillation efficiency must affect only T-101")
        stages, _ = plan.columns["T-101"]
        observed_stages, stage_files = _stage_count(
            stage_readback, search_id, variant, verified, evidence_dir=evidence_dir
        )
        if observed_stages != stages or point["x"].get("T101_N", stages) != stages:
            raise ValueError(
                "T-101 stage read-back differs from actual E2 plan or candidate"
            )
        raw = verify_row.get("raw")
        if not isinstance(raw, Mapping) or not isinstance(
            raw.get("utilities"), Mapping
        ):
            raise ValueError("verified scaled raw inputs or their utility plan missing")
        if not isinstance(verify_row.get("e2_breakdown"), Mapping):
            raise ValueError("verified nominal E2 breakdown missing")
        source.update(
            binding=verified,
            stage_evidence=stage_files,
            plan=asdict(plan),
            nominal_settings=settings,
            scale_factor=point["scale_factor"],
        )
        source["pins"].update(
            plan=_digest(asdict(plan)),
            scaled_raw=_digest(raw),
            stage_readback=stage_files["observation_sha256"],
            settings=settings["sha256"],
        )
        nominal = _verified_tray_engine(settings, plan, evaluator_inputs, verify_row)
        _verify_observed_costing_binding(plan, stage_files)
        source["model_version"] = nominal.version
        source["evaluator_inputs"] = deepcopy(evaluator_inputs)
        operands = {}
        if nominal.version == metrics_engine.FULL_STUDY_VERSION:
            operands = _paid_costing_operands(
                verify_row, search_id, point["scale_factor"]
            )
            source["costing_point"] = asdict(operands["cost_point"])
        original = nominal(
            results=raw, utilities=raw["utilities"], settings=settings, **operands
        )
        if (
            original["metrics"] != verify_row["metrics"]
            or original["e2_breakdown"] != verify_row["e2_breakdown"]
        ):
            raise ValueError(
                "nominal E2 replay does not reproduce verified readings and breakdown"
            )
        alternate = _alternate_tray_settings(settings)
        engine = MetricsEngine(settings=alternate, plan=plan)
        output = engine(
            results=raw, utilities=raw["utilities"], settings=alternate, **operands
        )
        observed = output["metrics"]
        derived = ledger_derived(
            alternate,
            capex_MUSD=observed["capex_MUSD"],
            opex_MUSD_y=observed["opex_MUSD_y"],
            capex_by_unit_MUSD=output["e2_breakdown"]["capex_by_unit_MUSD"],
            prices_used=output["prices_used"],
        )
        values = _tray_values(observed, derived)
        common_basis = _tray_common_basis(
            plan,
            settings,
            nominal.version,
            calculator_sha256=evaluator_inputs["sources"]["metrics_engine.py"],
        )
        source["common_basis"] = common_basis
        source["pins"]["comparison_basis"] = _digest(common_basis)
        source.update(
            e2_result=output,
            derived=derived,
            alternate_settings_sha256=alternate["sha256"],
            real_trays=column_size(
                alternate, n_stages=stages, has_condenser_or_reboiler=True
            ).trays,
        )
        source["pins"].update(
            e2_configuration=engine.configuration_sha256,
            nominal_e2_configuration=nominal.configuration_sha256,
        )
        outcome = "feasible"
        reason = "physical feasibility carried from the verified point; the alternative changes only costing"
    except (
        OSError,
        MetricsError,
        KeyError,
        ValueError,
        TypeError,
        AttributeError,
    ) as exc:
        reason = str(exc)
        source["provided_artifacts"] = _preserve_claim(
            stage_readback, "verified_tray_read"
        )
    return outcome, values, source, reason


def _absent(variant):
    key = variant["entry_id"]
    if not variant["recognized"]:
        return "no implemented physical mapping for this register alternative"
    if "condenser_temperature" in key:
        if variant["statement"] == _FREE_CONDENSER:
            return "missing the isolated column specification and degree-of-freedom check for a freely solved condenser temperature"
        if variant["choice"] == "free temperature":
            return "missing a source-assigned candidate temperature for the free condenser variable"
        return "missing the source-defined pressure-temperature mapping and its applicable pressure range"
    if "reactor_type" in key:
        return "missing single-reactor geometry and quench mapping and isolated native evidence"
    if key == _STAGES:
        return "missing saved-case stage and feed observations for the registered pair and its isolated closed-flow assessment"
    if key == _PRESSURE:
        return "missing held V-103 drop and solved inlet, flash-gas and liquid-outlet pressures on the isolated case"
    if key == _PACKAGE:
        return "missing matched design-basis, package/component readback and isolated closed-flow assessment"
    if key == _CLOSURE:
        if variant["choice"] == "both together":
            return "missing the candidate-specific joint-release observation and its isolated case history"
        return "missing chronological RCY-2/RCY-1 releases, quiescence and closed-flow observations"
    if variant["route"] == "HYSYS":
        return "no compatible isolated native assessment with its approved run evidence"
    return "no compatible assessment of the verified E2 inputs"


def _historical_native(data, variant, verified, row, search_id):
    """Reclassify an earlier native packet from its original controlled bytes."""
    source = data["source"]
    old = source.get("custody") or source.get("provided_artifacts")
    charges = None
    try:
        if not isinstance(old, dict):
            raise ValueError(
                "historical native evidence has no original controlled packet"
            )
        archived = _inventory_proof(
            old,
            "isolated_native",
            (source.get("pins") or {}).get("controls", old["controls_sha256"]),
        )
        charges = _native_charges(*archived)[0]
        outcome, values, new_source, reason, marks = _external_native(
            None, variant, verified, row, search_id, archived=archived
        )
        return {
            **data,
            "evidence_version": 6,
            "outcome": outcome,
            "values": {k: values.get(k) for k in UNITS},
            "source": new_source,
            "reason": reason,
            "at_limit": marks,
        }
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        return {
            **data,
            "evidence_version": 6,
            "outcome": "unassessed",
            "values": dict.fromkeys(UNITS),
            "at_limit": [],
            "source": {"accounting": charges} if charges else {},
            "reason": f"historical native evidence is unassessed: {error}",
        }


def _historical_tray(data, row, point=None):
    """Reauthenticate the full producing configuration without evaluating E2 again."""
    if data["outcome"] == "unassessed":
        return {**data, "values": dict.fromkeys(UNITS), "source": {}, "at_limit": []}
    try:
        if data["outcome"] != "feasible":
            raise ValueError(
                "E2 tray recost cannot establish a new physical disposition"
            )
        source = data["source"]
        settings = source["nominal_settings"]
        plan = _plan_from_evidence(source["plan"])
        nominal = _verified_tray_engine(
            settings, plan, source.get("evaluator_inputs"), row
        )
        proof = source["stage_evidence"]
        archived = _inventory_proof(
            proof, "verified_tray_read", proof["controls_sha256"]
        )
        stages, observed = _stage_count(
            None,
            data["identity"]["search_id"],
            data["variant"],
            data["identity"]["verified"],
            archived=archived,
        )
        _verify_observed_costing_binding(plan, observed)
        basis = _tray_common_basis(
            plan,
            settings,
            nominal.version,
            recorded_plan=source["plan"],
            calculator_sha256=source["evaluator_inputs"]["sources"][
                "metrics_engine.py"
            ],
        )
        alternate = _alternate_tray_settings(settings)
        derived = source["derived"]
        values = _tray_values(source["e2_result"]["metrics"], derived)
        # The register broker authenticates data['point'] against its original
        # front. A report cell supplies its independently verified point here.
        verified_point = data["point"] if point is None else point
        if nominal.version == metrics_engine.FULL_STUDY_VERSION:
            scale = verified_point.get("scale_factor")
            operands = _paid_costing_operands(row, data["identity"]["search_id"], scale)
            trial = source["e2_result"]["e2_breakdown"]
            saved = asdict(operands["cost_point"])
            if (
                not all(
                    _finite(v) and v == scale
                    for v in (
                        source.get("scale_factor"),
                        data["point"].get("scale_factor"),
                        trial.get("costing_scale_factor"),
                    )
                )
                or _digest(source.get("costing_point")) != _digest(saved)
                or _digest(trial.get("costing_point")) != _digest(saved)
                or trial.get("modelling_register_sha256")
                != plan.costing_binding.modelling_register_sha256
                or trial.get("com_registry_sha256")
                != plan.costing_binding.com_registry_sha256
                or source["pins"]["e2_configuration"]
                != MetricsEngine(settings=alternate, plan=plan).configuration_sha256
            ):
                raise ValueError(
                    "the saved full-study scale, costing point or alternate plan differs from the verified row"
                )
        if (
            source["override"] != basis["override"]
            or source["alternate_settings_sha256"] != alternate["sha256"]
        ):
            raise ValueError(
                "the saved alternative differs from the registered 0.6 to 0.7 tray change"
            )
        if (
            derived is not None
            and derived["annualization"]["settings_sha256"] != alternate["sha256"]
        ):
            raise ValueError("the saved TAC uses different frozen alternate settings")
        if data["units"] != UNITS or _digest(data["values"]) != _digest(values):
            raise ValueError(
                "the displayed values or units differ from the saved E2 metrics and TAC"
            )
        if data["at_limit"] != verified_point.get("at_limit", []) or data[
            "at_limit"
        ] != data["point"].get("at_limit", []):
            raise ValueError(
                "the saved tray at-limit marks differ from the verified physical point"
            )
        if (
            plan.columns["T-101"][0] != stages
            or source.get("model_version") != nominal.version
            or source["pins"]["settings"] != settings["sha256"]
            or source["pins"]["stage_readback"] != observed["observation_sha256"]
            or source["pins"]["nominal_e2_configuration"]
            != nominal.configuration_sha256
            or source["pins"]["scaled_raw"] != _digest(row["raw"])
            or source["pins"]["plan"] != _digest(source["plan"])
            or source["pins"]["comparison_basis"] != _digest(basis)
            or _digest(source["common_basis"]) != _digest(basis)
        ):
            raise ValueError(
                "stored E2 calculations do not identify the verified original inputs"
            )
    except (OSError, ValueError, KeyError, AttributeError, TypeError) as exc:
        return {
            **data,
            "outcome": "unassessed",
            "values": dict.fromkeys(UNITS),
            "source": {},
            "at_limit": [],
            "reason": f"historical E2 evidence is unassessed: {exc}",
        }
    return data


def _cell(variant, point, row, pin, folder, search_id, documents):
    cell = {
        "eval_id": point["eval_id"],
        "outcome": "unassessed",
        "values": dict.fromkeys(UNITS),
        "reason": _absent(variant),
        "at_limit": [],
        "attempts": [],
    }
    if variant["route"] == "HYSYS" and (row.get("e2_breakdown") or {}).get(
        "modelling_register_sha256"
    ):
        cell["reason"] = f"{cell['reason']}. {_STUDY_NATIVE_PENDING}"
    if not folder:
        return cell
    try:
        verified = _verified_source(point, row, pin)
    except (ValueError, KeyError) as exc:
        cell["reason"] += f"; {exc}"
        return cell
    identity = {
        "search_id": search_id,
        "variant_key": variant["key"],
        "verified": verified,
    }
    binding = {
        k: verified[k]
        for k in (
            "eval_id",
            "verify_id",
            "run_id",
            "base_case_id",
            "case_sha256",
            "verify_row_sha256",
            "manifest_sha256",
            "settings_sha256",
            "evaluator_inputs_sha256",
        )
    }
    subject = {
        "search_id": search_id,
        "variant_key": variant["key"],
        "register_sha256": variant["register_sha256"],
        **binding,
    }
    if variant["route"] == "HYSYS" and (
        partial := _interrupted_history(folder, subject)
    ):
        cell["interrupted_attempts"] = partial
        cell["partial_subject"] = subject
        cell["reason"] = (
            "independently observed native work ended without a terminal or scientific result"
        )
    observed = []
    try:
        directory = _directory(folder, identity)
        if not _ordinary(directory, missing=True):
            return cell
        inputs = [(p, None, None) for p in directory.glob("attempt_*.json")]
        for refpath in directory.glob("archive_*.json"):
            pin = refpath.stem.removeprefix("archive_")
            ref = json.loads(_read_bytes(refpath))
            if (
                not _pin(pin)
                or not isinstance(ref, dict)
                or ref.get("sha256") != pin
                or type(ref.get("attempt")) is not int
            ):
                raise ValueError("incorrect local archive index")
            inputs.append(
                (Path(folder) / "w9" / "objects" / f"{pin}.json", pin, ref["attempt"])
            )
        seen = set()
        for path, expected, number in inputs:
            envelope, digest = _read_attempt(path)
            data = envelope["assessment"]
            if (
                data["identity"] != identity
                or data["variant"] != variant
                or (expected is None and path.name != f"attempt_{data['attempt']}.json")
                or (
                    expected is not None
                    and (digest != expected or data["attempt"] != number)
                )
            ):
                raise ValueError(f"evidence identity differs: {path.name}")
            if digest in seen:
                continue
            seen.add(digest)
            documents[digest] = envelope
            if (
                data.get("evidence_version") in (3, 4, 5, 6)
                and variant["route"] == "HYSYS"
            ):
                data = _historical_native(data, variant, verified, row, search_id)
            if variant["route"] == "E2":
                data = _historical_tray(data, row, point)
            current = data.get("evidence_version") == 6 or (
                data.get("evidence_version") in (2, 3, 4, 5)
                and variant["route"] == "E2"
            )
            if not current or (
                (
                    data["outcome"] != "unassessed"
                    or data["source"].get("estimator_comparison")
                )
                and data["source"].get("binding") != verified
            ):
                data = {
                    **data,
                    "outcome": "unassessed",
                    "values": dict.fromkeys(UNITS),
                    "at_limit": [],
                    "source": {},
                    "reason": "historical claim lacks the current authenticated subject or native variables, tolerance and closed-flow evidence",
                }
            observed.append((data, path.relative_to(folder).as_posix(), digest))
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        cell["reason"] = f"unreadable or altered scenario evidence: {exc}"
        return cell
    observed.sort(key=lambda p: (p[0]["attempt"], p[2]))
    cell["attempts"] = [
        {
            "attempt": d["attempt"],
            "outcome": d["outcome"],
            "file": p,
            "sha256": h,
            "assessment_sha256": documents[h]["sha256"],
            **(
                {"native_accounting": d["source"]["accounting"]}
                if d["source"].get("accounting")
                else {}
            ),
        }
        for d, p, h in observed
    ]
    if observed:
        completed = [
            d
            for d, _, _ in observed
            if d["outcome"] in ("feasible", "infeasible")
            or d["source"].get("estimator_comparison")
        ]
        known = [*completed, *(d for d, _, _ in observed if d["outcome"] == "failed")]
        bases = {
            _digest(
                [d["source"]["model_version"], d["source"]["pins"]["comparison_basis"]]
            )
            for d in known
        }
        if completed and any(d["outcome"] == "failed" for d in known):
            cell["reason"] = (
                "both completed and failed protocol attempts; repeatability unresolved"
            )
        elif (
            len(bases) > 1
            or len(
                {
                    _digest(
                        [
                            d["outcome"],
                            d["values"],
                            d["at_limit"],
                            d["source"].get("estimator_comparison"),
                        ]
                    )
                    for d in completed
                }
            )
            > 1
        ):
            cell["reason"] = (
                "completed attempts disagree in basis or results; comparison unresolved"
            )
        else:
            data = completed[-1] if completed else observed[-1][0]
            cell.update(
                {
                    k: data[k]
                    for k in ("outcome", "values", "reason", "at_limit", "attempt")
                }
            )
            if estimates := data["source"].get("estimator_comparison"):
                cell["estimator_comparison"] = estimates
                cell["estimator_sensitive"] = (
                    len(
                        {
                            _digest([a["outcome"], a["at_limit"]])
                            for a in estimates.values()
                        }
                    )
                    > 1
                )
            cell["comparison_basis_sha256"] = next(iter(bases), None)
    return cell


def _winners(scores):
    best = min(scores.values())
    return sorted(i for i, s in scores.items() if s == best)


def _comparison(anchors, cells, mode, ideal, nadir, weights):
    out = {
        "nominal_ids": sorted(anchors),
        "alternative_ids": [],
        "status": "unresolved",
        "retained_ids": sorted(anchors),
        "scores": {},
    }
    if not cells:
        return {**out, "status": "no_verified_candidate"}
    if any(c["outcome"] not in ("feasible", "infeasible") for c in cells):
        return {**out, "reason": "unresolved candidate feasibility or protocol"}
    feasible = [c for c in cells if c["outcome"] == "feasible"]
    if not feasible:
        return {
            **out,
            "status": "no_feasible_choice",
            "reason": "every assessed candidate is infeasible",
        }
    if mode == "tac":
        if any(c["values"][TAC] is None for c in feasible):
            return {**out, "reason": "missing alternative TAC"}
        scores = {c["eval_id"]: c["values"][TAC] for c in feasible}
    else:
        active = [key for key in OBJECTIVES if weights[key] > 0]
        if any(c["values"][k] is None for c in feasible for k in active):
            return {**out, "reason": "missing alternative objective"}
        if any(
            ideal[k] == nadir[k] and len({c["values"][k] for c in feasible}) > 1
            for k in active
        ):
            return {
                **out,
                "reason": "formerly constant objective separates alternative candidates outside the frozen frame",
            }
        pref = _preferences(
            {c["eval_id"]: c["values"] for c in feasible}, ideal, nadir, weights
        )
        out["preference_readings"] = pref["asf_alternatives"]
        alternative = pref["recommended_ids"]
        if not alternative:
            return {
                **out,
                "reason": "alternative minimizing sets depend on the unresolved preference-weight convention",
            }
        scores = {int(i): v for i, v in pref["asf_scores"].items()}
    if mode == "tac":
        alternative = _winners(scores)
    ids = {c["eval_id"] for c in feasible}
    if not anchors:
        status = "unresolved"
    elif len(alternative) > 1:
        status = "tied"
    elif set(alternative) == set(anchors):
        status = "unchanged"
    elif any(i not in ids for i in anchors):
        status = "feasibility_driven_change"
    else:
        status = "objective_driven_change"
    return {
        **out,
        "scores": scores,
        "alternative_ids": alternative,
        "status": status,
        "nominal_anchor_infeasible": sorted(set(anchors) - ids),
        "alternative_tie": len(alternative) > 1,
        "nominal_tie": len(anchors) > 1,
    }


def _paired(gaps, intervals, a, b):
    if (
        not isinstance(intervals, Mapping)
        or not intervals.get("common_terms")
        or not intervals.get("design_specific_terms")
        or not _pin(intervals.get("source_sha256"))
    ):
        return "paired uncertainty unestablished"
    if intervals.get("pair") != [a, b]:
        return "paired uncertainty identifies another pair"
    for period, gap in gaps.items():
        bounds = intervals.get(period)
        if (
            not _finite(gap)
            or not isinstance(bounds, (tuple, list))
            or len(bounds) != 2
            or not all(_finite(v) for v in bounds)
            or not bounds[0] <= gap <= bounds[1]
        ):
            return "paired interval missing or inconsistent with observed gap"
    if intervals["nominal"][1] < 0 < intervals["alternative"][0]:
        return "the supplied intervals place the paired gaps on opposite sides of zero; an independently inventoried economic study is required"
    return "paired ranges do not resolve the reversal"


def _bands_and_gaps(points, cells, spread):
    bands, gaps = {}, []
    for k in UNITS:
        vals = [
            c["values"][k]
            for c in cells
            if c["outcome"] == "feasible" and c["values"][k] is not None
        ]
        bands[k] = {
            "min": min(vals) if vals else None,
            "max": max(vals) if vals else None,
            "assessed_feasible_with_metric": len(vals),
            "selected": len(cells),
            "unit": UNITS[k],
        }
    for a, b in itertools.combinations(cells, 2):
        a0, b0 = (
            _point_values(points[a["eval_id"]]),
            _point_values(points[b["eval_id"]]),
        )
        differences = {}
        for k in UNITS:
            old = a0[k] - b0[k] if None not in (a0[k], b0[k]) else None
            x, y = a["values"][k], b["values"][k]
            new = (
                x - y
                if a["outcome"] == b["outcome"] == "feasible"
                and x is not None
                and y is not None
                else None
            )
            delta = None if old is None or new is None else new - old
            differences[k] = {
                "nominal": old,
                "alternative": new,
                "change": delta,
                "change_over_nominal_spread": delta / spread[k]
                if delta is not None and spread[k]
                else None,
            }
        gaps.append({"pair": [a["eval_id"], b["eval_id"]], "differences": differences})
    return bands, gaps


def _preferences(selected, ideal, nadir, weights):
    from sketch2sim.optim.pareto_delivery import achievement_choices

    coords = {
        i: [
            (vals[k] - ideal[k]) / (nadir[k] - ideal[k])
            if vals[k] is not None and nadir[k] > ideal[k]
            else 0.0
            for k in OBJECTIVES
        ]
        for i, vals in selected.items()
    }
    result = achievement_choices(coords, weights)
    if any(
        weights[k] == 0
        and (
            any(vals[k] is None for vals in selected.values())
            or ideal[k] == nadir[k]
            and len({vals[k] for vals in selected.values()}) > 1
        )
        for k in OBJECTIVES
    ):
        result["asf_alternatives"]["division"] = {
            "ids": [],
            "scores": {},
            "reason": "a dropped objective has no usable value or scale for the historical reciprocal comparison",
        }
    return result


def _scenario_summary(cells, parents, spreads, anchors, ideal, nadir, weights, paired):
    for cell in cells:
        nominal = _point_values(parents[cell["eval_id"]])
        cell["differences_from_nominal"] = {
            k: cell["values"][k] - nominal[k]
            if cell["outcome"] == "feasible"
            and cell["values"][k] is not None
            and nominal[k] is not None
            else None
            for k in UNITS
        }
        cell["missing_metrics"] = [
            k
            for k in UNITS
            if cell["outcome"] == "feasible" and cell["values"][k] is None
        ]
    bases = {
        c["comparison_basis_sha256"]
        for c in cells
        if c["outcome"] in ("feasible", "infeasible") or c.get("estimator_comparison")
    }
    comparable = (
        cells if len(bases) <= 1 else [{**c, "outcome": "unassessed"} for c in cells]
    )
    for cell in cells:
        cell["comparison_eligible"] = len(bases) <= 1 and cell["outcome"] in (
            "feasible",
            "infeasible",
        )
    bands, gaps = _bands_and_gaps(parents, comparable, spreads)
    coverage = {
        s: sum(c["outcome"] == s for c in cells)
        for s in ("feasible", "infeasible", "failed", "unassessed")
    }
    coverage.update(
        selected=len(cells),
        missing_metric=sum(bool(c["missing_metrics"]) for c in cells),
        comparable=sum(c["comparison_eligible"] for c in cells),
        comparison_basis_sha256s=sorted(bases),
    )
    choices = {}
    for mode, anchor in (
        ("recommended", anchors["recommended"]),
        ("tac", anchors["tac_minimal"]),
    ):
        result = _comparison(anchor, comparable, mode, ideal, nadir, weights)
        if len(bases) > 1:
            result["reason"] = (
                "the cohort's model versions or comparison assumptions differ"
            )
        result.update(
            materiality="official materiality unestablished",
            uncertainty="no unique objective-driven reversal",
        )
        if (
            result["status"] == "objective_driven_change"
            and len(anchor) == len(result["alternative_ids"]) == 1
        ):
            a, b = anchor[0], result["alternative_ids"][0]
            first, second = _point_values(parents[a]), _point_values(parents[b])
            if mode == "tac":
                old = (
                    first[TAC] - second[TAC]
                    if _finite(first[TAC]) and _finite(second[TAC])
                    else None
                )
            else:
                nom = _preferences({a: first, b: second}, ideal, nadir, weights)
                scores = nom["asf_scores"]
                old = (
                    scores[str(a)] - scores[str(b)]
                    if all(_finite(scores[str(i)]) for i in (a, b))
                    else None
                )
            alt_scores = result["scores"]
            new = (
                alt_scores[a] - alt_scores[b]
                if all(_finite(alt_scores[i]) for i in (a, b))
                else None
            )
            diff = {"nominal": old, "alternative": new}

            evidence = paired.get(mode)
            result["paired_evidence"] = evidence
            result["selection_gap"] = {"pair": [a, b], **diff}
            result["uncertainty"] = _paired(diff, evidence, a, b)
        choices[mode] = result
    return {"coverage": coverage, "bands": bands, "gaps": gaps, "choices": choices}


def _estimator_results(cells, parents, spreads, anchors, ideal, nadir, weights, paired):
    methods = next(
        (
            tuple(c["estimator_comparison"])
            for c in cells
            if c.get("estimator_comparison")
        ),
        (),
    )
    result = {}
    for method in methods:
        projected = []
        for cell in cells:
            estimate = cell.get("estimator_comparison", {}).get(method, {})
            projected.append({**cell, **estimate})
        summary = _scenario_summary(
            projected, parents, spreads, anchors, ideal, nadir, weights, paired
        )
        summary["cells"] = [
            {
                k: c.get(k)
                for k in (
                    "eval_id",
                    "outcome",
                    "at_limit",
                    "epsilon_g",
                    "comparison_eligible",
                )
            }
            for c in projected
        ]
        result[method] = summary
    return result


_STUDY_FILES = ("w9_study_inventory.json", "w9_paired_study.json", "w9_estimate.json")


def _study_source(report, variant, envelope):
    from .scenario_materiality import materiality_basis

    inventory, study, estimate = (
        envelope[name].encode("utf-8") for name in _STUDY_FILES
    )
    record = json.loads(inventory)
    pin = hashlib.sha256(inventory).hexdigest()
    estimate_data = json.loads(estimate)
    context = {**report, "estimate_basis": estimate_data}
    producer = record.get("producer")
    if (
        envelope["inventory_sha256"] != pin
        or record.get("kind") != "w9_paired_uncertainty_inventory"
        or not isinstance(producer, str)
        or not producer.strip()
        or record.get("search_id") != report["search_id"]
        or record.get("variant_key") != variant["key"]
        or record.get("basis_sha256") != materiality_basis(context, variant)
        or hashlib.sha256(study).hexdigest() != record.get("study_sha256")
        or hashlib.sha256(estimate).hexdigest() != record.get("estimate_sha256")
        or not isinstance(estimate_data, dict)
    ):
        raise ValueError(
            "study or estimate differs from the independently inventoried producing source and current comparison"
        )
    return record, study, estimate_data


def accept_materiality_study(evidence_dir, report, variant, *, root, inventory_sha256):
    """Archive the separately inventoried project study and estimate for this exact variant.

    An external custodian supplies the original inventory digest. Each file has
    a fixed name. Published tables or a collection of caller-declared intervals
    cannot be substituted for the source documents.
    """
    from .scenario_materiality import materiality_basis

    if not _pin(inventory_sha256):
        raise ValueError("missing independent economic study inventory digest")
    envelope = {
        name: _read_bytes(Path(root) / name).decode("utf-8") for name in _STUDY_FILES
    }
    envelope["inventory_sha256"] = inventory_sha256
    record, study, _ = _study_source(report, variant, envelope)
    if json.loads(study).get("basis_sha256") != record["basis_sha256"]:
        raise ValueError(
            "the economic study was produced for a different source generation"
        )
    generation = materiality_basis({**report, "estimate_basis": None}, variant)
    dest = (
        Path(evidence_dir)
        / "w9"
        / "economic_studies"
        / generation
        / (inventory_sha256 + ".json")
    )
    return _publish_immutable(dest, canonical_json(envelope) + b"\n")


def _materiality_report(report, evidence_dir):
    from .scenario_materiality import materiality_basis, variant_materiality

    archived = {}
    estimates = {}
    for variant in report["variants"]:
        for cell in variant["cells"]:
            if cell.get("missing_metrics"):
                status = "missing_metric"
            elif cell["outcome"] == "failed":
                status = "failed_protocol"
            elif cell["outcome"] == "unassessed" and cell.get("interrupted_attempts"):
                status = "incomplete_attempt"
            elif cell["outcome"] == "unassessed" and not cell.get("attempts"):
                status = "unmeasured"
            else:
                status = cell["outcome"]
            cell["assessment_status"] = status
        definition = variant["recognized"] and variant["entry_id"] in {
            "design_alternative:T-101:condenser_temperature",
            "design_alternative:R-101:reactor_type",
        }
        if definition:
            for cell in variant["cells"]:
                if cell["outcome"] == "unassessed":
                    cell["assessment_status"] = "missing_definition"
        generation = materiality_basis({**report, "estimate_basis": None}, variant)
        records = []
        if evidence_dir:
            folder = Path(evidence_dir) / "w9" / "economic_studies" / generation
            if _ordinary(folder, missing=True):
                for path in sorted(folder.glob("*.json")):
                    envelope = json.loads(_read_bytes(path))
                    if envelope.get("inventory_sha256") != path.stem:
                        raise ValueError(
                            "altered archived economic study inventory reference"
                        )
                    record, study, estimate = _study_source(report, variant, envelope)
                    records.append((record, study, envelope))
                    estimates[record["estimate_sha256"]] = estimate
        archived[variant["key"]] = (generation, records)
    if report.get("estimate_basis") is None and len(estimates) == 1:
        report["estimate_basis"] = next(iter(estimates.values()))
    sources = {}
    for variant in report["variants"]:
        generation, entries = archived[variant["key"]]
        entries = [
            e
            for e in entries
            if materiality_basis(report, variant) == e[0]["basis_sha256"]
        ]
        pins = {(r["study_sha256"], r["estimate_sha256"]) for r, _, _ in entries}
        if len(pins) == 1:
            record, study, envelope = entries[0]
            qualified = variant_materiality(
                report,
                variant,
                study_bytes=study,
                expected_study_sha256=record["study_sha256"],
            )
            if qualified["study_sha256"] is not None:
                qualified["custody"] = {
                    **{
                        k: record[k]
                        for k in (
                            "producer",
                            "study_sha256",
                            "estimate_sha256",
                            "basis_sha256",
                        )
                    },
                    "inventory_sha256": envelope["inventory_sha256"],
                    "generation_sha256": generation,
                }
            sources[variant["key"]] = {
                "generation_sha256": generation,
                "inventories": [entry[2] for entry in entries],
            }
        else:
            qualified = variant_materiality(report, variant)
            if len(pins) > 1:
                qualified["study_conflict"] = sorted(p[0] for p in pins)
                sources[variant["key"]] = {
                    "generation_sha256": generation,
                    "inventories": [entry[2] for entry in entries],
                }
        variant["materiality"] = qualified
        if qualified.get("custody"):
            for mode, selection in qualified["selections"].items():
                variant["choices"][mode]["materiality"] = selection["status"]
        variant["testability"] = qualified["testability"]
        variant["coverage"]["not_testable"] = sum(
            c["assessment_status"] == "missing_definition" for c in variant["cells"]
        )
    report["custody"]["materiality_sources"] = sources
    return report


def scenario_report(
    *,
    points,
    recommended_ids,
    tac_minimal_ids,
    ideal,
    nadir,
    weights,
    register,
    evidence_dir=None,
    verify_rows=(),
    epsilon=None,
    search_id=None,
    case_hashes=None,
    nominal_root=None,
    paired_uncertainty=None,
    asf_alternatives=None,
    estimate_basis=None,
) -> dict:
    """Build JSON-ready F2 tables without invoking a physics model or E2.

    points and anchors are the current FrontDelivery. case_hashes accepts the
    delivery's files_sha256 mapping or {search_eval_id: file_sha256}. A changed
    weight selects neighbours anew while all attempts remain frozen and reusable.
    """
    points = list(points)
    anchors = {
        "recommended": sorted(set(recommended_ids)),
        "tac_minimal": sorted(set(tac_minimal_ids)),
    }
    if not anchors["recommended"] and asf_alternatives:
        for reading in ("multiplication", "division"):
            ids = asf_alternatives.get(reading, {}).get("ids", ())
            anchors[f"possible_recommended_{reading}"] = sorted(set(ids))
    variants = scenario_variants(register)
    subjects = {p["eval_id"]: p for p in points}
    source_rows = (
        verify_rows.values() if isinstance(verify_rows, Mapping) else verify_rows
    )
    selected_rows = [
        r
        for r in source_rows
        if r.get("origin") == "verify"
        and r.get("verifies") in subjects
        and r.get("base_case_id") == subjects[r["verifies"]].get("base_case_id")
    ]
    source_pins = case_hashes or {}
    custody = {
        "register": deepcopy(register),
        "verified_population": deepcopy(points),
        "verify_rows": deepcopy(selected_rows),
        "verified_files": {
            f"pareto/point_{i}.{ext}": source_pins.get(
                f"pareto/point_{i}.{ext}", source_pins.get(i) if ext == "hsc" else None
            )
            for i in subjects
            for ext in ("hsc", "json")
        },
        "attempt_documents": {},
    }
    if nominal_root:
        for name, expected in custody["verified_files"].items():
            delivered = Path(nominal_root) / name
            try:
                actual = (
                    sha256_file(delivered)
                    if _ordinary(delivered, missing=True) and delivered.is_file()
                    else None
                )
            except (OSError, ValueError):
                actual = None
            custody["verified_files"][name] = (
                actual if expected in (None, actual) else None
            )
    if not points and not any(anchors.values()):
        return _materiality_report(
            {
                "custody": custody,
                "estimate_basis": estimate_basis,
                "cohort": [],
                "frame": {
                    "ideal": ideal,
                    "nadir": nadir,
                    "weights": weights,
                    **anchors,
                },
                "variants": [
                    {
                        **v,
                        "cells": [],
                        "coverage": {"selected": 0},
                        "bands": {},
                        "gaps": [],
                        "choices": {},
                        "reason": "no nominal verified candidate",
                    }
                    for v in variants
                ],
                "nominal_spread": dict.fromkeys(UNITS),
                "epsilon": epsilon,
                "search_id": search_id,
                "status": "no_verified_candidate",
                "uncertainty": "no verified candidate comparison",
            },
            evidence_dir,
        )
    ideal, nadir, weights = (
        _frame_values(data, name)
        for data, name in ((ideal, "ideal"), (nadir, "nadir"), (weights, "weights"))
    )
    if (
        any(nadir[k] < ideal[k] for k in OBJECTIVES)
        or any(w < 0 for w in weights.values())
        or not any(weights.values())
    ):
        raise ValueError("invalid nominal normalization or objective weights")
    parents, cohort = _cohort(points, anchors, ideal, nadir)
    if not parents:
        raise ValueError("the nonempty verified front has no current selection anchor")
    spreads = {}
    for k in UNITS:
        nominal = [_point_values(p)[k] for p in parents.values()]
        spreads[k] = (
            max(nominal) - min(nominal) if all(_finite(v) for v in nominal) else None
        )
    rows = selected_rows
    verify = {}
    for row in rows:
        if (
            row.get("origin") == "verify"
            and row.get("verifies") in parents
            and row.get("base_case_id") == parents[row["verifies"]].get("base_case_id")
        ):
            # An ambiguous verify is not pinned by the current delivered point.
            idx = row["verifies"]
            if idx in verify and verify[idx] != row:
                verify[idx] = None
            else:
                verify[idx] = row
    pins = {}
    for item in cohort:
        idx = item["eval_id"]
        pins[idx] = custody["verified_files"][f"pareto/point_{idx}.hsc"]
        item.update(
            case_sha256=pins[idx],
            point_content_sha256=_digest(parents[idx]),
            point_file_sha256=custody["verified_files"].get(f"pareto/point_{idx}.json"),
            verify_row_sha256=_digest(verify[idx]) if verify.get(idx) else None,
        )
    results = []
    for v in variants:
        cells = [
            _cell(
                v,
                p,
                verify.get(i),
                pins[i],
                evidence_dir,
                search_id,
                custody["attempt_documents"],
            )
            for i, p in parents.items()
        ]
        paired = (paired_uncertainty or {}).get(v["key"], {})
        summary = _scenario_summary(
            cells, parents, spreads, anchors, ideal, nadir, weights, paired
        )
        estimator_results = _estimator_results(
            cells, parents, spreads, anchors, ideal, nadir, weights, paired
        )
        if estimator_results:
            summary["coverage"]["estimator_sensitive"] = sum(
                bool(c.get("estimator_sensitive")) for c in cells
            )
            summary["coverage"]["conditional_feasibility"] = sum(
                len(
                    {
                        reading["outcome"]
                        for reading in c.get("estimator_comparison", {}).values()
                    }
                )
                > 1
                for c in cells
            )
            summary["official_estimator"] = "nearest_rank"
        results.append(
            {**v, **summary, "cells": cells, "estimator_comparison": estimator_results}
        )
    return _materiality_report(
        {
            "search_id": search_id,
            "status": "reported",
            "custody": custody,
            "cohort": cohort,
            "frame": {
                "objective_order": list(OBJECTIVES),
                "ideal": ideal,
                "nadir": nadir,
                "weights": weights,
                **anchors,
            },
            "variants": results,
            "nominal_spread": spreads,
            "epsilon": epsilon,
            "estimate_basis": estimate_basis,
            "uncertainty": "epsilon describes nominal numerical discrepancies; paired scenario uncertainty is separately sourced",
        },
        evidence_dir,
    )


def scenario_admission(
    *,
    variants,
    candidate_ids,
    remaining_s,
    protected_s,
    costs,
    approved_native=(),
    operational_stop=None,
):
    """Plan complete cohorts within M4's remaining time, without running a job.

    For each variant provide the route-specific source, kind ('measured' or
    'reviewed_bound'), setup_s, assessment_s and close_s. Candidate_input_pins
    maps every cohort ID to the digest of its assessed readiness evidence,
    including its physical mappings and constraints. Native timing also needs
    checks_s, reopen_s and the enclosing watchdog_s. No fixed W9 allowance.
    """
    if not all(_finite(v) and v >= 0 for v in (remaining_s, protected_s)):
        raise ValueError(
            "remaining and protected time must be nonnegative finite seconds"
        )
    ids = sorted(set(candidate_ids))
    left = max(0.0, remaining_s - protected_s)
    queue = []
    for variant in sorted(variants, key=lambda v: v["route"] != "E2"):
        key = variant["key"]
        native = variant["route"] == "HYSYS"
        cost = costs.get(key) or {}
        needed = ["setup_s", "assessment_s", "close_s"]
        if native:
            needed.extend(("checks_s", "reopen_s", "watchdog_s"))
        reason = operational_stop
        bound = None
        if not reason:
            if not ids:
                reason = "empty cohort"
            elif variant["route"] not in {"HYSYS", "E2"} or not variant["recognized"]:
                reason = "assessment route or mapping unresolved"
            elif native and key not in approved_native:
                reason = "no approved native assessment"
            elif not all(
                _pin(
                    (cost.get("candidate_input_pins") or {}).get(
                        i, (cost.get("candidate_input_pins") or {}).get(str(i))
                    )
                )
                for i in ids
            ):
                reason = "candidate inputs, physical mapping or constraints have no complete cohort pins"
            elif (
                cost.get("kind") not in {"measured", "reviewed_bound"}
                or not cost.get("source")
                or not all(_finite(cost.get(k)) and cost[k] >= 0 for k in needed)
            ):
                reason = "applicable complete cohort timing or reviewed bound missing"
            else:
                bound = (
                    cost["setup_s"] + len(ids) * cost["assessment_s"] + cost["close_s"]
                )
                if native:
                    bound += cost["checks_s"] + len(ids) * cost["reopen_s"]
                    if cost["watchdog_s"] < bound:
                        reason = "enclosing watchdog is shorter than the reviewed native component sum"
                    else:
                        bound = cost["watchdog_s"]
                if not _finite(bound):
                    reason = "total assessment timing is not finite"
                elif not reason:
                    if bound > left:
                        reason = "complete cohort exceeds unreserved M4 time"
                    else:
                        left -= bound
        queue.append(
            {
                "variant_key": key,
                "candidate_ids": ids,
                "admitted": not bool(reason),
                "reason": reason,
                "required_s": bound,
                "charged_s": bound if not reason else 0.0,
                "remaining_s": left,
                "source": cost.get("source"),
            }
        )
    return {
        "remaining_s": remaining_s,
        "protected_s": protected_s,
        "after_admissions_s": left,
        "variants": queue,
    }


def _joint_inputs(expected, ob):
    """P11's single release from the checked open checkpoint for this candidate."""
    names = ["RCY-1", "RCY-2"]
    if [s for s in expected["solve_order"] if s.startswith("close:")] != [
        "close:" + x for x in names
    ]:
        raise ValueError("unknown nominal two-loop protocol")
    events = ob.get("joint_trace") or []
    if [item.get("event") for item in events] != [
        "held",
        "unignore",
        "unignore",
        "release",
        "read",
    ]:
        raise ValueError(
            "missing chronological joint-release trace from the open checkpoint"
        )
    if events[0].get("recycles_ignored") != names:
        raise ValueError("joint-release initial ignored recycles missing")
    for name, event in zip(names, events[1:3], strict=True):
        rec = ob["objects"][name]
        writes = [w for w in rec["writes"] if w["member"] == "IsIgnored"]
        if (
            event.get("name") != name
            or event.get("held") is not True
            or event.get("read_back") is not False
            or rec["reads"].get("IsIgnored") is not True
            or rec["reads"].get("RecycleConvergence") != 2
            or len(writes) != 1
            or any(writes[0].get(k) is not False for k in ("value", "read_back"))
            or writes[0].get("ok") is not True
        ):
            raise ValueError(
                "joint-release lacks both individually checked writes under one hold"
            )
    blocks = [
        b
        for b in ob["blocks"]
        if b["block"].startswith(("close:", "column:", "observed:"))
    ]
    releases = [
        s
        for s in ob["solves"]
        if s["block"].startswith(("close:", "column:", "observed:"))
    ]
    if (
        [b["block"] for b in blocks] != ["close:both", "observed:both"]
        or blocks[0]["outcome"] != "ok"
        or len(releases) != 1
        or releases[0]["block"] != "close:both"
        or releases[0]["kind"] != "release"
        or releases[0]["label"] != "close both recycles"
        or releases[0]["outcome"] != "ok"
        or events[3].get("outcome") != "ok"
        or type(events[3].get("polls")) is not int
        or events[3]["polls"] < 2
        or events[3]["polls"] != releases[0]["polls"]
    ):
        raise ValueError(
            "joint-release requires one measured release and quiescence wait"
        )
    last = events[-1]
    states = last.get("recycle_codes") or {}
    column = ob["objects"][expected["units"]["T-101"]["hysys_name"]]["reads"]
    if (
        set(states) != set(names)
        or any(
            type(states[name]) is not int
            or states[name] not in (0, 1, 2, 3)
            or ob["objects"][name]["reads"].get("observed:both.RecycleConvergence")
            != states[name]
            for name in names
        )
        or type(last.get("column_converged")) is not bool
        or type(last.get("solver_idle")) is not bool
        or column.get("observed:both.converged") is not last["column_converged"]
    ):
        raise ValueError(
            "joint-release lacks both actual recycle codes and the observed column"
        )
    stop = ob.get("startup_outcome") or {}
    good = (
        all(v == 1 for v in states.values())
        and last["solver_idle"]
        and last["column_converged"]
    )
    if good:
        if stop or blocks[-1]["outcome"] != "ok":
            raise ValueError("joint-release stop disagrees with measured convergence")
    elif (
        stop.get("status") != "failed"
        or stop.get("stopped_at") != "observed:both"
        or not stop.get("stop_reason")
        or blocks[-1]["outcome"] != "stopped: " + stop["stop_reason"]
    ):
        raise ValueError(
            "joint-release convergence failure lacks the exact stopped D1 block"
        )
    return {"closure_order": ["both together"]}


def _case_origin(ctrl, ob, verified, row, variant, effective_hash, rowless):
    origin = ob.get("origin") or {}
    source = origin.get("procedure") or {}
    uid = ctrl.get("attempt_id")
    try:
        valid_id = str(UUID(uid)) == uid
    except (ValueError, TypeError, AttributeError):
        valid_id = False
    if (
        not valid_id
        or uid != ctrl.get("isolated_run_id")
        or uid == verified["run_id"]
        or ctrl.get("isolated_base_id") in (None, "", verified["base_case_id"])
        or ctrl.get("procedure_version") != W9_PROCEDURE_VERSION
        or not _pin(ctrl.get("authority_sha256"))
        or not _pin(ctrl.get("intent_sha256"))
        or not _pin(ob.get("run_log_sha256"))
        or ctrl.get("origin_sha256") != _digest(origin)
        or source.get("attempt_id") != uid
        or source.get("version") != ctrl["procedure_version"]
        or source.get("variant_key") != variant["key"]
        or source.get("ledger") != "isolated_search"
        or Path(str(source.get("workspace", ""))).name != uid
        or source.get("candidate_open_path") != "candidate_open.hsc"
    ):
        raise ValueError(
            "isolated candidate procedure, attempt directory, identity or controlled ancestry missing"
        )
    pins = ctrl.get("checkpoints") or {}
    if (
        origin.get("mode") != "isolated_D0_D1_rebuild"
        or origin.get("nominal_case_sha256") != verified["case_sha256"]
        or origin.get("observed_nominal_copy_sha256") != verified["case_sha256"]
        or origin.get("nominal_evaluator_inputs_sha256")
        != verified["evaluator_inputs_sha256"]
        or not _same_coordinates(origin.get("observed_nominal_x"), row["x"])
        or origin.get("verified_candidate_x") != row["x"]
        or not _same_coordinates(origin.get("candidate_x"), row["x"])
        or not _same_coordinates(origin.get("reopened_candidate_x"), row["x"])
        or not _pin(origin.get("open_checkpoint_sha256"))
        or pins.get("open") != origin["open_checkpoint_sha256"]
    ):
        raise ValueError(
            "candidate-specific verified copy, replayed coordinates or open checkpoint differs"
        )
    fork = origin.get("nominal_fork_inputs") or {}
    if (
        set(fork) != {"case", "unit_view", "topology"}
        or not all(map(_pin, fork.values()))
        or origin.get("isolated_fork_inputs") != fork
    ):
        raise ValueError("isolated case does not descend from the nominal fork and IR")
    for side, manifest in (
        ("nominal", verified["manifest_sha256"]),
        ("isolated", effective_hash),
    ):
        inputs = origin.get(side + "_d1_inputs") or {}
        base = inputs.get("base_key_inputs") or {}
        if (
            inputs.get("manifest_sha256") != manifest
            or not _pin(inputs.get("d0_record_sha256"))
            or inputs["d0_record_sha256"] != origin.get(side + "_d0_record_sha256")
            or not _pin(inputs.get("completed_case_sha256"))
            or base.get("fork_case_sha256") != fork["case"]
            or base.get("ir_hashes") != {k: fork[k] for k in ("unit_view", "topology")}
            or (side == "nominal" and inputs != ctrl.get("nominal_d1_inputs"))
            or (
                side == "isolated"
                and (
                    inputs != ob.get("d1_inputs")
                    or not (
                        inputs["completed_case_sha256"]
                        == origin.get("isolated_completed_sha256")
                        == origin.get("opened_completed_sha256")
                    )
                )
            )
        ):
            raise ValueError(
                "a D1 plan does not bind its actual D0 fork, saved case and manifest"
            )
    left, right = (
        origin.get("nominal_observed_law") or {},
        origin.get("observed_law") or {},
    )
    keys = {
        *ORACLE_LAW_MEMBERS,
        *ORACLE_LAW_VECTORS,
        "reactants",
        "base_component",
        "basis_code",
        "basis_units",
        "rate_units",
        "phase",
        "basis",
    }
    beds = [b["hysys_name"] for b in ctrl["nominal_manifest"]["units"]["R-101"]["beds"]]
    if (
        set(left.get("law") or {}) != keys
        or len(set(beds)) != 2
        or set(left.get("bed_sets") or {}) != set(beds)
        or not isinstance(left.get("reaction_set"), str)
        or not left["reaction_set"]
        or set(left["bed_sets"].values()) != {left["reaction_set"]}
        or not isinstance(left.get("active_reactions"), list)
        or len(left["active_reactions"]) != 1
        or left.get("read_point") != "delivered_verified_case_copy"
        or left.get("verified_case_sha256") != verified["case_sha256"]
        or right.get("read_point") != "after_first_release_quiescence"
        or not _same_reactor(left, right)
        or not _finite(left.get("heat_of_reaction_value"))
        or not _finite(right.get("heat_of_reaction_value"))
    ):
        raise ValueError(
            "isolated rebuild lacks the case-specific measured nominal and rebuilt reaction law"
        )
    opens = origin.get("case_opens") or []
    expected_opens = [
        {"path": "nominal_verified_copy.hsc", "sha256": verified["case_sha256"]},
        {"path": "completed_copy.hsc", "sha256": origin["isolated_completed_sha256"]},
        {"path": "candidate_open.hsc", "sha256": pins["open"]},
    ]
    if opens[:3] != expected_opens:
        raise ValueError(
            "the source and candidate checkpoint were not reopened in the recorded isolated attempt"
        )
    if rowless:
        if opens != expected_opens:
            raise ValueError("a pre-E1 stop claims additional case openings")
        return
    reported = ob.get("scenario_case_sha256")
    local = origin.get("local_subject") or {}
    base = origin.get("scenario_base_sha256")
    base_open = {"path": "scenario_base.hsc", "sha256": base}
    saved_open = {
        "path": f"isolated_search/verified/{local.get('eval_id')}.hsc",
        "sha256": reported,
    }
    if (
        not _pin(base)
        or not _pin(reported)
        or not _pin(ctrl.get("ledger_sha256"))
        or pins.get("closed_base") != base
        or pins.get("reporting") != reported
        or origin.get("reporting_open") != base_open
        or origin.get("reported_case_sha256") != reported
        or len(opens) < 5
        or opens[-2:] != [base_open, saved_open]
        or any(o != base_open for o in opens[3:-1])
        or local.get("run_id") != uid
        or local.get("base_case_id") != ctrl["isolated_base_id"]
        or local.get("eval_id") != ctrl.get("scenario_subject_id")
        or local.get("x") != row["x"]
        or local.get("gate_status") != "ok"
        or local.get("origin") not in ("base", "init")
    ):
        raise ValueError(
            "reporting verify did not reopen the isolated base or lacks its converged local E1 subject"
        )


def _same_reactor(original, observed):
    law = original["law"]
    other = observed["law"]
    return (
        law.keys() == other.keys()
        and all(same_law_value(k, other[k], v) for k, v in law.items())
        and all(
            original.get(k) == observed.get(k)
            for k in ("bed_sets", "active_reactions", "reaction_set")
        )
    )


def _same_coordinates(observed, expected):
    return (
        isinstance(observed, dict)
        and observed.keys() == expected.keys()
        and all(
            _finite(observed[k]) and same_value(observed[k], v)
            for k, v in expected.items()
        )
    )


def _stopped_before_e1(
    ctrl, ob, custody, verified, row, search_id, variant, overrides, effective_hash
):
    charges, _, _ = _native_charges(ctrl, ob, custody)
    stop = ob["startup_outcome"]
    fields = (
        "row",
        "scenario_case_sha256",
        "readback_case_sha256",
        "metrics",
        "objective_units",
        "slack_units",
    )
    if (
        any(k in ob for k in fields)
        or any(
            k in ctrl
            for k in (
                "scenario_row_sha256",
                "scenario_subject_id",
                "saved_scenario_case_sha256",
                "scenario_evaluator_inputs_sha256",
            )
        )
        or (ctrl.get("checkpoints") or {}).get("closed_base") is not None
        or charges.get("total_e1_rows") != 0
        or charges.get("paid_search_rows") != 0
        or charges.get("d1_blocks") != len(ob["blocks"])
        or not ob["blocks"]
        or not _finite(charges.get("d1_seconds"))
        or not same_value(
            charges["d1_seconds"], sum(b["seconds"] for b in ob["blocks"])
        )
    ):
        raise ValueError(
            "pre-E1 protocol stop cannot claim a reporting subject, plant metrics or a saved closed case"
        )
    variables = parse_variables(ctrl["nominal_variables"])
    settings = ctrl["settings"]
    _native_identity(ctrl["nominal_search"], variables, settings, row, search_id)
    effective = search_identity(
        effective_hash, parse_variables(ctrl["variables"]), settings
    )
    if (
        settings.get("sha256") != verified["settings_sha256"]
        or settings_sha256(settings) != settings["sha256"]
        or ctrl["variables"] != ctrl["nominal_variables"]
        or ctrl["isolated_search_id"] != effective.search_id
        or ctrl["scenario_search"].get("search_id") != effective.search_id
    ):
        raise ValueError(
            "failed D1 protocol did not use the supplied physical candidate and search identity"
        )
    return (
        "failed",
        {},
        {
            "route": "HYSYS",
            "scope": "isolated candidate-specific D1 stop before E1",
            "model_version": ctrl["producer_sha256"],
            "binding": verified,
            "authority_ref": ctrl["authority_ref"],
            "overrides": overrides,
            "pins": {
                "comparison_basis": _digest(
                    [effective.as_dict(), overrides, ctrl["producer_sha256"]]
                ),
                "controls": custody["controls_sha256"],
                "observation": custody["observation_sha256"],
                "run_log": ob["run_log_sha256"],
            },
            "custody": custody,
            "accounting": charges,
        },
        f"failed {stop['stopped_at']}: {stop['stop_reason']}",
        [],
    )
