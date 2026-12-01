"""Import isolated W9 observations and run admitted E2 tray recosts on a published F1 front.

This offline entry accepts an existing FrontDelivery. It neither verifies a point again
nor opens a simulator case. A packet's detached control digest comes from its trusted
run inventory, independently of the two files being imported.
"""

from __future__ import annotations

import json
import re
from collections.abc import Mapping, Sequence
from copy import deepcopy
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from time import monotonic
from uuid import uuid4

from . import scenario_evidence as w9
from .metrics_engine import (
    FullStudyCostingBinding,
    full_study_selected,
    plan_from_manifest,
)
from .nominal_report import ReportError, ReportSourcesUnavailable, bind_report_sources
from .pareto_delivery import FrontDelivery, _generation_digest, presentation_lock
from .pareto_verification import assert_verification_current
from .run_folder import RunFolder, sha256_bytes, sha256_file
from .search_evidence import ordinary_path, verified_invocation_settings
from .settings.loader import canonical_json
from .spec_manifest import manifest_sha256


@dataclass(frozen=True)
class TrayEconomics:
    """The actual product, stream and credit inputs to the nominal E2 plan builder."""

    product: str
    components: tuple[str, ...]
    molecular_weights: Mapping[str, float]
    feeds: Mapping[str, str]
    credited_streams: tuple[str, ...] | None


@dataclass(frozen=True)
class ScenarioPacket:
    """An observation directory and its independent release pin for one W9 attempt."""

    eval_id: int
    variant_key: str
    root: Path
    controls_sha256: str
    attempt: int = 1
    tray_economics: TrayEconomics | None = None
    evaluator_inputs: Mapping | None = None
    checkpoints: Mapping | None = None
    inventory: Mapping | None = None

    def handoff(self):
        return {
            "root": self.root,
            "controls_sha256": self.controls_sha256,
            "checkpoints": self.checkpoints,
            "inventory": self.inventory,
        }

    def input_sha256(self) -> str:
        """Identify the planned candidate inputs in a reviewed E2 timing allocation."""
        contents = {
            "eval_id": self.eval_id,
            "variant_key": self.variant_key,
            "evaluator_inputs": self.evaluator_inputs,
            "controls_sha256": self.controls_sha256,
            "tray_economics": asdict(self.tray_economics)
            if self.tray_economics
            else None,
        }
        return sha256_bytes(canonical_json(contents))


@dataclass(frozen=True)
class ScenarioInterruption:
    """A pre-run approval and independently pinned surviving log and ledger after a lost terminal."""

    eval_id: int
    variant_key: str
    root: Path
    authority_path: Path
    authority_sha256: str
    attempt_sha256: str
    log_sha256: str | None
    ledger_sha256: str | None


@dataclass(frozen=True)
class ScenarioStudy:
    """A project-produced paired study and estimate with a separate custodian's inventory pin."""

    variant_key: str
    root: Path
    inventory_sha256: str


@dataclass(frozen=True)
class ScenarioTime:
    """Actual remaining and reserved seconds and route costs for this call."""

    remaining_s: float
    protected_s: float
    costs: Mapping[str, Mapping] = field(default_factory=dict)
    operational_stop: str | None = None


@dataclass(frozen=True)
class ScenarioOutcome:
    """The familiar W9 matrix, its immutable receipt, and work undertaken by this call."""

    matrix: dict
    receipt: Path
    batch_receipt: Path
    admission: dict
    attempts: tuple[dict, ...]


def _matrix(folder, delivery, sources):
    for observed in delivery.verification.front:
        row = observed.verify
        breakdown = row.get("e2_breakdown") or {}
        if "modelling_register_sha256" in breakdown and (
            not sources.register_origin.get("path")
            or breakdown["modelling_register_sha256"]
            != sources.register_origin["sha256"]
        ):
            raise ValueError(
                "the original full-study E1 register differs from the frozen C0 register"
            )
    selected = delivery.selection
    matrix = w9.scenario_report(
        points=delivery.points,
        recommended_ids=delivery.recommended_ids,
        tac_minimal_ids=delivery.tac_minimal_ids,
        ideal=selected["ideal"],
        nadir=selected["nadir"],
        weights=selected["weights"],
        register=sources.register,
        evidence_dir=folder / "report_evidence",
        verify_rows=delivery.verification.rows,
        epsilon=delivery.verification.epsilon,
        search_id=delivery.search_id,
        case_hashes=delivery.files_sha256,
        nominal_root=folder,
        asf_alternatives=selected.get("asf_alternatives"),
    )
    matrix["custody"]["source_register"] = sources.register_origin
    return matrix


def _requests(packets, variants, cohort):
    result = {}
    for packet in packets:
        if not isinstance(packet, ScenarioPacket):
            raise ValueError(
                "expected a ScenarioPacket with its independent control digest"
            )
        if type(packet.eval_id) is not int or packet.eval_id not in cohort:
            raise ValueError("the requested subject is outside the selected W9 cohort")
        if packet.variant_key not in variants:
            raise ValueError(
                "the requested variant is absent from this frozen register"
            )
        if type(packet.attempt) is not int or packet.attempt < 1:
            raise ValueError("an assessment attempt must be a positive integer")
        if not isinstance(packet.controls_sha256, str) or not re.fullmatch(
            r"[a-f0-9]{64}", packet.controls_sha256
        ):
            raise ValueError("an independent SHA-256 of the controls is required")
        key = (packet.variant_key, packet.eval_id)
        if key in result and result[key] != packet:
            raise ValueError(
                "conflicting requests for the same candidate and variant in one batch"
            )
        result[key] = packet
    return result


def _bound_control(packet, search_id, variant, row, case_pin, evidence_dir):
    """Check the pin, candidate and both external file digests before charging E2."""
    kind = "verified_tray_read" if variant["route"] == "E2" else "isolated_native"
    ctrl, ob, _ = w9._package(packet.handoff(), kind, evidence_dir=evidence_dir)
    subject = {
        "search_id": search_id,
        "register_sha256": variant["register_sha256"],
        "variant_key": packet.variant_key,
        "eval_id": packet.eval_id,
        "verify_id": row["eval_id"],
        "case_sha256": case_pin,
        "verify_row_sha256": sha256_bytes(canonical_json(row)),
        **{
            k: row[k]
            for k in (
                "run_id",
                "base_case_id",
                "manifest_sha256",
                "settings_sha256",
                "evaluator_inputs_sha256",
            )
        },
    }
    kind = "verified_tray_read" if variant["route"] == "E2" else "isolated_native"
    if (
        ctrl.get("kind") != kind
        or not ctrl.get("authority_ref")
        or ctrl.get("subject") != subject
    ):
        raise ValueError(
            "the released W9 packet does not identify this candidate, case, or variant"
        )
    if (
        kind == "isolated_native"
        and "row" in ob
        and (row.get("e2_breakdown") or {}).get("modelling_register_sha256")
    ):
        w9._require_full_study_native(
            w9.parse_variables(ctrl["nominal_variables"]),
            row["x"],
            ctrl["nominal_manifest"]["units"]["T-101"]["stages"]["value"],
        )
    return ctrl


def _original_plan(ctrl, packet, settings=None, row=None, register_origin=None):
    if not isinstance(packet.tray_economics, TrayEconomics):
        raise ValueError(
            "the E2 packet needs its nominal product, components and economic stream mappings"
        )
    manifest = ctrl.get("nominal_manifest")
    if (
        not isinstance(manifest, dict)
        or manifest_sha256(manifest) != ctrl["subject"]["manifest_sha256"]
    ):
        raise ValueError("the E2 tray reading has no matching nominal source manifest")
    plan = plan_from_manifest(manifest, **asdict(packet.tray_economics))
    archived = ctrl.get("full_study_costing_binding")
    if not full_study_selected(settings or {}):
        if archived is not None:
            raise ValueError(
                "historical tray settings cannot use a full-study costing binding"
            )
        return plan
    if not isinstance(row, Mapping) or not isinstance(register_origin, Mapping):
        raise ValueError(
            "the full-study tray observation needs its producing E1 row and C0 register"
        )
    digest = register_origin.get("sha256")
    source = row.get("e2_breakdown") or {}
    if (
        not register_origin.get("path")
        or not w9._pin(digest)
        or digest != source.get("modelling_register_sha256")
        or not isinstance(archived, Mapping)
        or archived.get("modelling_register_sha256") != digest
        or archived.get("com_registry_sha256") != source.get("com_registry_sha256")
        or archived.get("manifest_sha256") != ctrl["subject"]["manifest_sha256"]
    ):
        raise ValueError(
            "the full-study tray binding differs from its producing E1 row, C0 register or manifest"
        )
    restored = w9._plan_from_evidence({**asdict(plan), "costing_binding": archived})
    if not isinstance(restored.costing_binding, FullStudyCostingBinding):
        raise ValueError(
            "the authenticated tray observation lacks its full-study purchase bindings"
        )
    return restored


def _packet_proof(data):
    source = data["source"]
    return next(
        (
            source[name]
            for name in ("stage_evidence", "custody", "provided_artifacts")
            if isinstance(source.get(name), dict)
            and source[name].get("controls_sha256")
        ),
        None,
    )


def _archived_packet(
    packet, cell, documents, settings, row, register_origin, *, control=None
):
    """Deduplicate native *measurements* and authenticate E2 input when reusing it."""
    matches = [link for link in cell["attempts"] if link["attempt"] == packet.attempt]
    if len(matches) > 1:
        raise ValueError(
            "the existing W9 history has conflicting receipts for this attempt number"
        )
    if matches:
        link = matches[0]
        record = documents[link["sha256"]]["assessment"]
        proof = _packet_proof(record)
        if not proof or proof.get("controls_sha256") != packet.controls_sha256:
            raise ValueError(
                "this immutable W9 attempt belongs to a different packet; use its own attempt number"
            )
        if record["variant"]["route"] == "E2" and record["source"].get("plan"):
            original = _original_plan(
                json.loads(proof["controls_json"]),
                packet,
                settings,
                row,
                register_origin,
            )
            if canonical_json(asdict(original)) != canonical_json(
                record["source"]["plan"]
            ):
                raise ValueError(
                    "the existing E2 attempt used different economic plan inputs"
                )
            if link["outcome"] == "feasible":
                w9.verify_tray_economics(
                    settings, original, packet.evaluator_inputs, row
                )
        return link
    for link in cell["attempts"]:
        record = documents[link["sha256"]]["assessment"]
        if record["variant"]["route"] != "HYSYS":
            continue
        proof = _packet_proof(record)
        if not proof:
            continue
        if proof["controls_sha256"] == packet.controls_sha256:
            return link
        if control is not None:
            prior = json.loads(proof["controls_json"])
            same_origin = control.get("attempt_id") and control[
                "attempt_id"
            ] == prior.get("attempt_id")
            if (
                same_origin
                and proof["observation_sha256"] != control["observation_sha256"]
            ):
                raise ValueError(
                    "the same native source attempt has conflicting observations"
                )
            if (
                same_origin
                or proof["observation_sha256"] == control["observation_sha256"]
            ):
                return link
    return None


def _event(packet, status, detail, **extra):
    return {
        "variant_key": packet.variant_key,
        "eval_id": packet.eval_id,
        "attempt": packet.attempt,
        "status": status,
        "detail": detail,
        "charge_status": "no_new_charge",
        **extra,
    }


def _complete(cell):
    return cell["outcome"] in {"feasible", "infeasible", "failed"} or bool(
        cell.get("estimator_comparison")
    )


def _save_batch(folder, category, fields):
    body = canonical_json(fields) + b"\n"
    digest = sha256_bytes(body)
    return w9._publish_immutable(
        folder / "report_evidence" / "w9" / "batches" / category / f"{digest}.json",
        body,
    )


def _item_dir(folder, search_id, variant, point, row, case_pin, attempt):
    subject = w9._verified_source(point, row, case_pin)
    key = sha256_bytes(canonical_json([search_id, variant["key"], subject]))
    return folder / "report_evidence" / "w9" / "batches" / "items" / key / str(attempt)


def _item_record(path, doc):
    return w9._publish_immutable(path, canonical_json(doc) + b"\n")


def _remember_source(directory, packet):
    _item_record(
        directory / "requested.json",
        {
            "eval_id": packet.eval_id,
            "variant_key": packet.variant_key,
            "attempt": packet.attempt,
            "controls_sha256": packet.controls_sha256,
        },
    )


def _execution_history(directory, evidence):
    path = ordinary_path(directory, directory=True, allow_missing=True)
    if not path.is_dir():
        return []
    result = []
    for start_file in sorted(path.glob("start_*.json")):
        start_body = ordinary_path(start_file).read_bytes()
        started = json.loads(start_body)
        start_pin = sha256_bytes(start_body)
        plan_pin = started["plan_sha256"]
        plan = json.loads(
            _pinned_bytes(
                evidence / "w9" / "batches" / "plans" / (plan_pin + ".json"), plan_pin
            )
        )
        expected = {
            "eval_id": started["eval_id"],
            "variant_key": started["variant_key"],
            "attempt": started["attempt"],
            "controls_sha256": started["controls_sha256"],
            "candidate_input_sha256": started["input_sha256"],
        }
        if expected not in plan["requests"] or not all(
            re.fullmatch(r"[a-f0-9]{64}", started[k])
            for k in ("variant_key", "subject_identity_sha256")
        ):
            raise ValueError("E2 start differs from its planned scientific item")
        target = ordinary_path(
            evidence
            / "w9"
            / started["variant_key"]
            / started["subject_identity_sha256"]
            / f"attempt_{started['attempt']}.json",
            allow_missing=True,
        )
        stop = ordinary_path(
            path / ("completed_" + start_file.name[6:]), allow_missing=True
        )
        if stop.exists():
            item = json.loads(stop.read_bytes())
            if not target.exists():
                target = (
                    evidence / "w9" / "objects" / (item["assessment_sha256"] + ".json")
                )
            scientific = json.loads(_pinned_bytes(target, item["assessment_sha256"]))[
                "assessment"
            ]
            if (
                item["start_sha256"] != start_pin
                or scientific["source"].get("execution_start_sha256") != start_pin
            ):
                raise ValueError(
                    "an E2 completion lost the original item start receipt"
                )
        else:
            item = {
                "charge_status": "unknown_in_flight",
                "elapsed_s": None,
                "assessment_sha256": None,
            }
            if target.exists():
                envelope, digest = w9._read_attempt(target)
                if (
                    envelope["assessment"]["source"].get("execution_start_sha256")
                    == start_pin
                ):
                    item.update(
                        charge_status="sealed_e2_duration_unknown",
                        assessment_sha256=digest,
                    )
        result.append({**started, **item})
    return result


def _now():
    return datetime.now(timezone.utc).isoformat()


def _physical_front(folder, delivery):
    for point in delivery.points:
        for suffix in ("hsc", "json"):
            name = f"pareto/point_{point['eval_id']}.{suffix}"
            if sha256_file(ordinary_path(folder / name)) != delivery.files_sha256[name]:
                raise ValueError(
                    f"delivered candidate {name} changed before W9 publication"
                )


def _register_fields(document):
    # Omitting an unknown path preserves the content-addressed legacy plan and scope.
    fields = {"register_sha256": document["sha256"]}
    if "origin_path" in document:
        fields["register_path"] = document["origin_path"]
    return fields


def _store_register_scope(
    folder, delivery, document, plan, packet, front_pin, path=None
):
    """Record the register used at this item. Only a sound, sealed assessment can confirm it."""
    category = "register_intents"
    completed = {}
    if path is not None:
        envelope, pin = w9._read_attempt(path)
        record = envelope["assessment"]
        if not _packet_proof(record) or (
            record["outcome"] == "unassessed"
            and not record["source"].get("estimator_comparison")
        ):
            return
        category = "register_scopes"
        completed["assessment_sha256"] = pin
    base = folder / "report_evidence" / "w9" / "batches"
    register_bytes = document["text"].encode("utf-8")
    if sha256_bytes(register_bytes) != document["sha256"]:
        raise ValueError("the producing register bytes changed before the W9 item")
    w9._publish_immutable(
        base / "registers" / document["sha256"] / "modelling_register.json",
        register_bytes,
    )
    front = _pinned_bytes(folder / "pareto_front.json", front_pin)
    w9._publish_immutable(base / "fronts" / (front_pin + ".json"), front)
    _save_batch(
        folder,
        category,
        {
            "verification_sha256": delivery.verification_sha256,
            "front_sha256": front_pin,
            "search_id": delivery.search_id,
            "base_case_id": delivery.base_case_id,
            **_register_fields(document),
            "plan_sha256": plan.stem,
            "eval_id": packet.eval_id,
            "variant_key": packet.variant_key,
            "attempt": packet.attempt,
            "controls_sha256": packet.controls_sha256,
            **completed,
        },
    )


def _register_records(folder):
    base = folder / "report_evidence" / "w9" / "batches"
    for category in ("register_scopes", "register_intents"):
        directory = ordinary_path(base / category, directory=True, allow_missing=True)
        yield from directory.glob("*.json")


def _pinned_bytes(path, pin):
    if not isinstance(pin, str) or not re.fullmatch(r"[0-9a-f]{64}", pin):
        raise ValueError("invalid W9 source digest")
    data = ordinary_path(path).read_bytes()
    if sha256_bytes(data) != pin:
        raise ValueError("the immutable W9 source changed")
    return data


def _scoped_register(folder, verification, generation_pin, scope):
    evidence = folder / "report_evidence"
    batches = evidence / "w9" / "batches"
    register_pin, front_pin, plan_pin = (
        scope[k] for k in ("register_sha256", "front_sha256", "plan_sha256")
    )
    register_path = batches / "registers" / register_pin / "modelling_register.json"
    register = json.loads(_pinned_bytes(register_path, register_pin))
    front = json.loads(
        _pinned_bytes(batches / "fronts" / (front_pin + ".json"), front_pin)
    )
    plan = json.loads(_pinned_bytes(batches / "plans" / (plan_pin + ".json"), plan_pin))
    i = scope["eval_id"]
    variant = next(
        (v for v in w9.scenario_variants(register) if v["key"] == scope["variant_key"]),
        None,
    )
    old_point = next((p for p in front["points"] if p["eval_id"] == i), None)
    row = next(
        (p.verify for p in verification.front if p.subject["eval_id"] == i),
        None,
    )
    if not old_point or not row or not variant:
        raise ValueError(
            "W9 register evidence has no matching F1 candidate or alternative"
        )
    if type(scope["attempt"]) is not int or scope["attempt"] < 1:
        raise ValueError(
            "the W9 register source has an invalid scientific attempt number"
        )
    case_name = f"pareto/point_{i}.hsc"
    # The verified case and its row identify the science across F1 weight changes.
    case_pin = dict(verification.generation.cases).get(i)
    verified = w9._verified_source(old_point, row, case_pin)
    request = {
        key: scope[key]
        for key in ("eval_id", "variant_key", "attempt", "controls_sha256")
    }
    if (
        front["verification_sha256"] != generation_pin
        or front["search_id"] != verification.search_id
        or front["base_case_id"] != verification.base_case_id
        or front["files_sha256"][case_name] != case_pin
        or any(
            plan[key] != scope[key]
            for key in ("front_sha256", "register_sha256", "search_id", "base_case_id")
        )
        or plan.get("register_path") != scope.get("register_path")
        or not any(
            all(p.get(k) == value for k, value in request.items())
            for p in plan["requests"]
        )
    ):
        raise ValueError(
            "W9 register scope no longer binds its original front, candidate or authorized request"
        )
    identity = {
        "search_id": verification.search_id,
        "variant_key": variant["key"],
        "verified": verified,
    }
    live = w9._directory(evidence, identity) / f"attempt_{scope['attempt']}.json"
    known = scope.get("assessment_sha256")
    if known is not None and not w9._pin(known):
        raise ValueError("the W9 register source has an invalid scientific digest")
    if not ordinary_path(live, allow_missing=True).exists():
        if not known:
            return None
        live = evidence / "w9" / "objects" / (known + ".json")
    envelope, pin = w9._read_attempt(live)
    record = envelope["assessment"]
    proof = _packet_proof(record)
    if not known and (
        not proof
        or (
            record["outcome"] == "unassessed"
            and not record["source"].get("estimator_comparison")
        )
    ):
        return None
    if (
        (known is not None and pin != known)
        or record["identity"] != identity
        or record["variant"] != variant
        or record["attempt"] != scope["attempt"]
        or record["verify_row"] != row
        or record["point"] != old_point
        or record["point_content_sha256"] != sha256_bytes(canonical_json(old_point))
        or record["point_file_sha256"]
        != front["files_sha256"][f"pareto/point_{i}.json"]
        or not proof
        or proof["controls_sha256"] != scope["controls_sha256"]
    ):
        raise ValueError(
            "W9 register scope differs from its scientific attempt or detached packet"
        )
    kind = "verified_tray_read" if variant["route"] == "E2" else "isolated_native"
    archived = w9._inventory_proof(proof, kind, scope["controls_sha256"])
    w9._receipt_bundle(
        None,
        kind=kind,
        search_id=verification.search_id,
        variant=variant,
        verified=verified,
        archived=archived,
    )
    if variant["route"] == "E2":
        if w9._historical_tray(record, row)["outcome"] != "feasible":
            raise ValueError(
                "W9 register scope has no proven original E2 configuration"
            )
    else:
        observed, values, source, _, _ = w9._external_native(
            None, variant, verified, row, verification.search_id, archived=archived
        )
        if (
            observed != record["outcome"]
            or any(record["values"].get(k) != values.get(k) for k in w9.UNITS)
            or source["pins"] != record["source"]["pins"]
        ):
            raise ValueError(
                "W9 register scope cannot reproduce the historical native evidence"
            )
    return register_path


def authenticated_register_source(folder, verification):
    """Find the original register in authenticated W9 assessments of this scientific search."""
    generation_pin = _generation_digest(verification)
    identity = (verification.search_id, verification.base_case_id, generation_pin)
    archives, origins = set(), set()
    proven = set()
    for index in _register_records(folder):
        try:
            scope = json.loads(_pinned_bytes(index, index.stem))
            if (
                scope["search_id"],
                scope["base_case_id"],
                scope["verification_sha256"],
            ) != identity:
                continue
            origin = scope.get("register_path")
            if origin is not None and (
                not isinstance(origin, str)
                or Path(origin).name != "modelling_register.json"
                or ".." in Path(origin).parts
            ):
                raise ValueError("invalid original register path in W9 scope")
            claim = (scope["register_sha256"], origin)
            if claim in proven:
                continue
            archive = _scoped_register(folder, verification, generation_pin, scope)
            if archive is not None:
                proven.add(claim)
                archives.add(archive)
                if origin is not None:
                    origins.add(origin)
        except (OSError, KeyError, TypeError, ValueError) as error:
            raise ReportError(
                f"W9 register source {index.stem} could not be authenticated: {error}"
            ) from error
    if len(archives) > 1 or len(origins) > 1:
        raise ReportError(
            "earlier authenticated W9 assessments identify conflicting register bytes or original paths"
        )
    if not archives:
        return None
    return archives.pop(), next(iter(origins), None)


def _register_source(folder, delivery):
    try:
        return bind_report_sources(
            folder,
            delivery.verification,
            required_documents=("modelling_register.json",),
        )
    except ReportSourcesUnavailable as exc:
        _save_batch(
            folder,
            "missing_sources",
            {
                "search_id": delivery.search_id,
                "base_case_id": delivery.base_case_id,
                "verification_sha256": delivery.verification_sha256,
                "issues": list(exc.issues),
            },
        )
        raise


def _admit(variants, pending, packets, valid, time):
    # Existing observations consume no new simulation or assessment allowance.
    # For a partially assessed cohort, reserve all remaining assessments together.
    w9.scenario_admission(
        variants=(),
        candidate_ids=(),
        remaining_s=time.remaining_s,
        protected_s=time.protected_s,
        costs={},
    )
    remaining = time.remaining_s
    queue = []
    for variant in sorted(variants, key=lambda v: v["route"] != "E2"):
        key = variant["key"]
        ids = pending[key]
        cost = dict(time.costs.get(key, {}))
        pins = cost.get("candidate_input_pins") or {}
        if variant["route"] == "E2":
            cost["candidate_input_pins"] = {
                i: packets[key, i].input_sha256()
                for i in ids
                if (key, i) in valid
                and pins.get(i, pins.get(str(i))) == packets[key, i].input_sha256()
            }
        planned = w9.scenario_admission(
            variants=[variant],
            candidate_ids=ids,
            remaining_s=remaining,
            protected_s=time.protected_s,
            costs={key: cost},
            approved_native=(),
            operational_stop=time.operational_stop,
        )["variants"][0]
        if variant["route"] == "E2":
            planned["missing_inputs"] = [
                {
                    "eval_id": i,
                    "required": "A pinned verified-case T-101 NumberOfTrays observation and the original E2 product, stream and E1 constructor evidence.",
                }
                for i in sorted(ids)
                if (key, i) not in valid
            ]
        if not ids:
            planned["reason"] = "no outstanding candidate assessment"
        remaining -= planned["charged_s"]
        queue.append(planned)
    return {
        "remaining_s": time.remaining_s,
        "protected_s": time.protected_s,
        "after_admissions_s": max(0.0, remaining - time.protected_s),
        "variants": queue,
    }


def run_scenarios(
    search_folder: str | Path,
    delivery: FrontDelivery,
    *,
    packets: Sequence[ScenarioPacket] = (),
    studies: Sequence[ScenarioStudy] = (),
    interrupted: Sequence[ScenarioInterruption] = (),
    time: ScenarioTime | None = None,
    publication_owner=None,
) -> ScenarioOutcome:
    """Use authenticated external observations on the currently published nominal cohort.

    Pass a ScenarioPacket per candidate/variant to import. The product/stream inputs
    on a tray packet come from the nominal E2 plan. Its reviewed cost record names
    that packet's input_sha256() for each unassessed candidate. Without a time
    allocation the function can replay existing evidence and import an already
    measured native packet; it performs no new E2 assessment.

    A distinct E2 attempt requests a new assessment. Reassigning the local number
    of an already measured native packet reuses its scientific attempt. An archived
    attempt is reused even if its external files have since moved. The optional
    owner lends the already-open E1 publication lease and is never asked to solve.
    """
    if not isinstance(delivery, FrontDelivery):
        raise ValueError("the published FrontDelivery from F1 is required")
    allocation = deepcopy(time) if time is not None else ScenarioTime(0.0, 0.0)
    # A reviewed cost record can come from JSON or an in-memory planning call.
    for cost in allocation.costs.values():
        if not isinstance(cost, dict) or "candidate_input_pins" not in cost:
            continue
        normalized = {}
        for raw_id, pin in cost["candidate_input_pins"].items():
            subject = str(raw_id)
            if subject in normalized and normalized[subject] != pin:
                raise ValueError(
                    "conflicting candidate readiness pins in the timing allocation"
                )
            normalized[subject] = pin
        cost["candidate_input_pins"] = normalized
    start = monotonic()
    folder = ordinary_path(Path(search_folder), directory=True)
    verification = delivery.verification
    with presentation_lock(folder, expected=delivery, evaluator=publication_owner):
        sources = _register_source(folder, delivery)
        register = sources.register
        index = ordinary_path(folder / "pareto_front.json")
        front_pin = sha256_file(index)
        presentation = canonical_json(delivery.as_json())

        def check_generation():
            assert_verification_current(folder, verification)
            current = _register_source(folder, delivery)
            if (
                sources.register_origin != current.register_origin
                or sources.binding != current.binding
                or sources.anchors != current.anchors
                or sha256_file(index) != front_pin
                or canonical_json(delivery.as_json()) != presentation
            ):
                raise ValueError(
                    "the producing front or W9 source attribution changed during assessment"
                )

        matrix = _matrix(folder, delivery, sources)
        cohort = {c["eval_id"]: c for c in matrix["cohort"]}
        variants = {v["key"]: v for v in matrix["variants"]}
        requested = _requests(deepcopy(tuple(packets)), variants, cohort)
        points = {p["eval_id"]: p for p in delivery.points}
        verified = {p.subject["eval_id"]: p.verify for p in verification.front}
        run = RunFolder(folder.parents[2], folder.parents[1].name)
        for item in interrupted:
            if (
                not isinstance(item, ScenarioInterruption)
                or item.eval_id not in cohort
                or item.variant_key not in variants
                or variants[item.variant_key]["route"] != "HYSYS"
            ):
                raise ValueError(
                    "interrupted native work needs a member of this published cohort and register"
                )
            i = item.eval_id
            source = w9._verified_source(
                points[i], verified[i], cohort[i]["case_sha256"]
            )
            binding = {
                "search_id": delivery.search_id,
                "register_sha256": variants[item.variant_key]["register_sha256"],
                "variant_key": item.variant_key,
                **{
                    k: source[k]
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
            w9.record_interrupted_attempt(
                folder / "report_evidence",
                binding,
                **{
                    k: v
                    for k, v in asdict(item).items()
                    if k not in ("eval_id", "variant_key")
                },
            )
        snapshots = verified_invocation_settings(
            run, verification.rows, verification.identity
        )
        cells = {
            (v["key"], c["eval_id"]): c for v in variants.values() for c in v["cells"]
        }
        docs = matrix["custody"]["attempt_documents"]
        valid, results, items = {}, [], {}
        batches = folder / "report_evidence" / "w9" / "batches"
        pending = {v["key"]: set(cohort) for v in variants.values()}
        for key, cell in cells.items():
            if _complete(cell):
                pending[key[0]].discard(key[1])
        for key, packet in requested.items():
            cell = cells[key]
            variant, i = variants[key[0]], key[1]
            settings = snapshots[verified[i]["run_id"]]
            item = _item_dir(
                folder,
                delivery.search_id,
                variant,
                points[i],
                verified[i],
                cohort[i]["case_sha256"],
                packet.attempt,
            )
            items[key] = item
            if ordinary_path(item / "requested.json", allow_missing=True).exists():
                _remember_source(item, packet)
            previous = _archived_packet(
                packet, cell, docs, settings, verified[i], sources.register_origin
            )
            if previous is not None:
                status = (
                    "unassessed"
                    if previous["outcome"] == "unassessed"
                    and not cell.get("estimator_comparison")
                    else "reused"
                )
                results.append(
                    _event(
                        packet,
                        status,
                        previous["outcome"],
                        sha256=previous["sha256"],
                        scientific_attempt=previous["attempt"],
                    )
                )
                continue
            pending[key[0]].add(i)
            try:
                ctrl = _bound_control(
                    packet,
                    delivery.search_id,
                    variant,
                    verified[i],
                    cohort[i]["case_sha256"],
                    folder / "report_evidence",
                )
                previous = _archived_packet(
                    packet,
                    cell,
                    docs,
                    settings,
                    verified[i],
                    sources.register_origin,
                    control=ctrl,
                )
                if previous is not None:
                    results.append(
                        _event(
                            packet,
                            "reused",
                            previous["outcome"],
                            sha256=previous["sha256"],
                            scientific_attempt=previous["attempt"],
                        )
                    )
                    if _complete(cell):
                        pending[key[0]].discard(i)
                    continue
                _remember_source(item, packet)
                plan = None
                if variant["route"] == "E2":
                    plan = _original_plan(
                        ctrl, packet, settings, verified[i], sources.register_origin
                    )
                    if full_study_selected(settings):
                        w9._paid_costing_operands(
                            verified[i],
                            delivery.search_id,
                            points[i].get("scale_factor"),
                        )
                    w9.verify_tray_economics(
                        settings, plan, packet.evaluator_inputs, verified[i]
                    )
                    observed, _ = w9._stage_count(
                        packet.handoff(),
                        delivery.search_id,
                        variant,
                        w9._verified_source(
                            points[i], verified[i], cohort[i]["case_sha256"]
                        ),
                        evidence_dir=folder / "report_evidence",
                    )
                    if (
                        plan.columns.get("T-101") != (observed, True)
                        or points[i]["x"].get("T101_N", observed) != observed
                    ):
                        raise ValueError(
                            "observed T-101 tray-section count differs from the nominal E2 plan or verified candidate"
                        )
                valid[key] = (plan, packet)
            except FileNotFoundError as exc:
                _remember_source(item, packet)
                results.append(
                    _event(
                        packet,
                        "unassessed",
                        f"pinned external packet is temporarily unavailable: {exc}",
                        controls_sha256=packet.controls_sha256,
                    )
                )
            except (OSError, ValueError, TypeError, KeyError) as exc:
                results.append(_event(packet, "unassessed", str(exc)))

        admission = _admit(variants.values(), pending, requested, valid, allocation)
        grants = {a["variant_key"]: a for a in admission["variants"]}
        check_generation()
        plan_receipt = _save_batch(
            folder,
            "plans",
            {
                "search_id": delivery.search_id,
                "base_case_id": delivery.base_case_id,
                "front_sha256": front_pin,
                **_register_fields(sources.documents["modelling_register.json"]),
                "admission": admission,
                "allocation": asdict(allocation),
                "native_dispatch": False,
                "invocation": uuid4().hex,
                "requests": [
                    {
                        "eval_id": p.eval_id,
                        "variant_key": p.variant_key,
                        "attempt": p.attempt,
                        "controls_sha256": p.controls_sha256,
                        "candidate_input_sha256": p.input_sha256(),
                    }
                    for p in requested.values()
                ],
            },
        )
        e2_remaining = {
            row["variant_key"]: len(row["candidate_ids"])
            for row in admission["variants"]
        }

        for key, (plan, packet) in sorted(
            valid.items(), key=lambda pair: variants[pair[0][0]]["route"] != "E2"
        ):
            variant, i = variants[key[0]], key[1]
            if variant["route"] == "E2" and not grants[key[0]]["admitted"]:
                results.append(_event(packet, "deferred", grants[key[0]]["reason"]))
                continue
            check_generation()
            common = dict(
                evidence_dir=folder / "report_evidence",
                register=register,
                point=points[i],
                verify_row=verified[i],
                case_sha256=cohort[i]["case_sha256"],
                point_file_sha256=cohort[i]["point_file_sha256"],
                attempt=packet.attempt,
                search_id=delivery.search_id,
            )
            handoff = packet.handoff()
            _store_register_scope(
                folder,
                delivery,
                sources.documents["modelling_register.json"],
                plan_receipt,
                packet,
                front_pin,
            )
            call_start = monotonic()
            if plan is not None:
                cost = allocation.costs[key[0]]
                reserved = cost["close_s"] + e2_remaining[key[0]] * cost["assessment_s"]
                if (
                    call_start - start + reserved
                    > allocation.remaining_s - allocation.protected_s
                ):
                    results.append(
                        _event(
                            packet,
                            "deferred",
                            "elapsed preparation or assessment time reached the reserved report interval",
                        )
                    )
                    continue
                e2_remaining[key[0]] -= 1
            timing = {}
            if variant["route"] == "E2":
                token = uuid4().hex
                item = items[key]
                started = {
                    "execution": token,
                    "subject_identity_sha256": w9._directory(
                        folder / "report_evidence",
                        {
                            "search_id": delivery.search_id,
                            "variant_key": packet.variant_key,
                            "verified": w9._verified_source(
                                points[i], verified[i], cohort[i]["case_sha256"]
                            ),
                        },
                    ).name,
                    "started_at_utc": _now(),
                    "plan_sha256": plan_receipt.stem,
                    "search_id": delivery.search_id,
                    "base_case_id": delivery.base_case_id,
                    "variant_key": packet.variant_key,
                    "eval_id": i,
                    "attempt": packet.attempt,
                    "controls_sha256": packet.controls_sha256,
                    "input_sha256": packet.input_sha256(),
                    "reviewed_assessment_s": allocation.costs[key[0]]["assessment_s"],
                }
                start_path = _item_record(item / f"start_{token}.json", started)
                handoff["execution_start_sha256"] = sha256_file(start_path)
                call_start = monotonic()
                path = w9.assess_tray_efficiency(
                    **common,
                    plan=plan,
                    evaluator_inputs=packet.evaluator_inputs,
                    stage_readback=handoff,
                    settings=snapshots[verified[i]["run_id"]],
                )
                timing = {
                    "completed_at_utc": _now(),
                    "elapsed_s": monotonic() - call_start,
                    "start_sha256": sha256_file(start_path),
                    "assessment_sha256": sha256_file(path),
                    "charge_status": "completed_e2",
                }
                _item_record(item / f"completed_{token}.json", timing)
            else:
                path = w9.record_assessment(
                    **common,
                    variant_key=packet.variant_key,
                    outcome="unassessed",
                    values={},
                    source={"route": variant["route"]},
                    trusted_sources=handoff,
                )
            if not timing:
                timing = {
                    "elapsed_s": monotonic() - call_start,
                    "charge_status": "existing_native_observation",
                }
            _store_register_scope(
                folder,
                delivery,
                sources.documents["modelling_register.json"],
                plan_receipt,
                packet,
                front_pin,
                path,
            )
            observed = json.loads(path.read_bytes())["assessment"]
            results.append(
                _event(
                    packet,
                    "recosted" if plan else "imported",
                    observed["outcome"],
                    reason=observed["reason"],
                    elapsed_s=timing["elapsed_s"],
                    charge_status=timing["charge_status"],
                    sha256=sha256_file(path),
                )
            )

        final = _matrix(folder, delivery, sources)
        if studies:
            definitions = {v["key"]: v for v in final["variants"]}
            for study in studies:
                if (
                    not isinstance(study, ScenarioStudy)
                    or study.variant_key not in definitions
                ):
                    raise ValueError(
                        "a registered variant and independent paired-study inventory are required"
                    )
                w9.accept_materiality_study(
                    folder / "report_evidence",
                    final,
                    definitions[study.variant_key],
                    root=study.root,
                    inventory_sha256=study.inventory_sha256,
                )
            final = _matrix(folder, delivery, sources)
        for subject in final["cohort"]:
            i = subject["eval_id"]
            for ext, field_name in (
                ("hsc", "case_sha256"),
                ("json", "point_file_sha256"),
            ):
                if (
                    subject[field_name]
                    != delivery.files_sha256[f"pareto/point_{i}.{ext}"]
                ):
                    raise ValueError(
                        "a delivered candidate file changed before W9 publication"
                    )

        def validate_projection():
            check_generation()
            _physical_front(folder, delivery)

        receipt = w9.publish_scenario_report(
            folder / "report_evidence", final, validate=validate_projection
        )
        native_work = {}
        for variant in final["variants"]:
            for cell in variant["cells"]:
                for attempt in cell["attempts"]:
                    charges = attempt.get("native_accounting")
                    if not charges:
                        continue
                    uid = charges["source_attempt_id"]
                    item = {
                        **charges,
                        "variant_key": variant["key"],
                        "eval_id": cell["eval_id"],
                        "outcome": attempt["outcome"],
                    }
                    if uid in native_work and native_work[uid] != item:
                        raise ValueError(
                            "one native attempt was attributed to conflicting measurements"
                        )
                    native_work[uid] = item
        for variant in final["variants"]:
            for cell in variant["cells"]:
                for partial in cell.get("interrupted_attempts", []):
                    charge = partial["accounting"]
                    uid = charge["source_attempt_id"]
                    prior = native_work.get(uid)
                    if prior is not None:
                        if (
                            prior["authority_sha256"] != charge["authority_sha256"]
                            or prior["variant_key"] != variant["key"]
                            or prior["eval_id"] != cell["eval_id"]
                        ):
                            raise ValueError(
                                "interrupted work conflicts with a different native attempt"
                            )
                        if (
                            prior["total_e1_rows"] >= charge["total_e1_rows"]
                            and prior["rows"][: len(charge["rows"])] == charge["rows"]
                        ):
                            continue
                        if (
                            prior["outcome"] != "incomplete"
                            or charge["rows"][: len(prior["rows"])] != prior["rows"]
                        ):
                            raise ValueError(
                                "the paid rows in interrupted terminal histories disagree"
                            )
                    native_work[uid] = {
                        **charge,
                        "variant_key": variant["key"],
                        "eval_id": cell["eval_id"],
                        "outcome": "incomplete",
                    }
        completed = _save_batch(
            folder,
            "results",
            {
                "plan_sha256": plan_receipt.stem,
                "matrix_sha256": receipt.stem,
                "native_calls": 0,
                "native_executions": list(native_work.values()),
                "materiality": {
                    v["key"]: {
                        "testability": v["testability"],
                        "study_sha256": v["materiality"]["study_sha256"],
                        "custody": v["materiality"].get("custody"),
                        "selections": {
                            k: item["status"]
                            for k, item in v["materiality"]["selections"].items()
                        },
                    }
                    for v in final["variants"]
                },
                "e2_executions": [
                    execution
                    for directory in sorted((batches / "items").glob("*/*"))
                    for execution in _execution_history(
                        directory, folder / "report_evidence"
                    )
                    if execution["search_id"] == delivery.search_id
                    and execution["base_case_id"] == delivery.base_case_id
                ],
                "attempts": results,
                "outstanding": {
                    v["key"]: [c["eval_id"] for c in v["cells"] if not _complete(c)]
                    for v in final["variants"]
                },
            },
        )
        return ScenarioOutcome(final, receipt, completed, admission, tuple(results))
