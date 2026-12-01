"""Repeat the cs4 Run 3 producer's comparison on host-authenticated artifacts."""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace

from . import basis_check, spec_manifest, specification
from .design_basis import parse_design_basis
from .m2_invocation import (
    MissingSource,
    checked_bytes,
    require,
    signature,
    stable_reader,
)
from .register import parse_register


def _load_run3_producer():
    # The frozen Run 3 program installs its own import path. Only its historical
    # callers need it. Preserve their shared module identity on first access.
    global producer
    if "producer" not in globals():
        from tools.hysys_probes import hysys_cs4_run3_d1 as producer
    return producer


def __getattr__(name):
    if name == "producer":
        return _load_run3_producer()
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


@dataclass(frozen=True)
class Run3Profile:
    """Independent host hand-back; no consumer here reads an original oracle."""

    inputs: Mapping[str, str]
    d1_sources: Mapping[str, str]
    oracle_copy: Path
    oracle_copy_bytes: bytes
    d1_files: Mapping[str, Path]
    register: Path
    producer_sha256: str
    source_manifest: Path
    completion: Path
    registration_uuid: str | None = None


def verify_sources(profile):
    _load_run3_producer()
    # M1 run-plan 搂4.1, tier-1 reviewed driver and independent host hand-back.
    with stable_reader(Path(producer.__file__)) as stream:
        require(
            signature(stream)[0]
            == profile.producer_sha256
            == "67625107e4bbc066722e597495bcab525e2d237330828edff7e490c026ba669f",
            "the Run 3 producer differs from the gate's reviewed source",
        )
    live = producer.LIVE_PROFILE
    require(
        isinstance(live, producer.Bounds), "the reviewed Run 3 live profile is disabled"
    )
    try:
        # This pure check binds every individual deadline and the two-recycle
        # 5,832 s main alarm plus the approved 250 s emergency tail.
        live.check_live(2)
    except producer.Refusal as error:
        raise MissingSource(
            "the Run 3 live profile differs from its reviewed bounds"
        ) from error
    for name, module in (
        ("D1_planner_source", producer.sp),
        ("D1_executor_source", producer.sx),
    ):
        with stable_reader(Path(module.__file__)) as stream:
            require(
                signature(stream)[0] == profile.d1_sources[name],
                f"changed actual {name} used to reconstruct the acceptance",
            )
    require(
        dict(profile.d1_sources) == producer.D1_SOURCE_PINS,
        "unreviewed D1 source profile",
    )


def oracle_inputs(profile, summary, evidence, registered, internal, emitted_manifest):
    require(isinstance(profile, Run3Profile), "missing independent Run 3 profile")
    require(
        dict(profile.inputs) == summary["inputs"]
        and dict(profile.d1_sources) == summary["d1_source_sha256"],
        "unbound Run 3 input or source profile",
    )
    verify_sources(profile)
    if (
        evidence == "HYSYS"
        or profile.registration_uuid is not None
        or "registration_uuid" in summary
        or "registered_oracle_copy" in summary
    ):
        require(
            isinstance(profile.registration_uuid, str)
            and re.fullmatch(
                r"[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}",
                profile.registration_uuid,
            )
            and summary.get("registration_uuid") == profile.registration_uuid
            and summary.get("registered_oracle_copy") == str(registered)
            and summary.get("watchdog_s") == producer.LIVE_PROFILE.watchdog_s,
            "Run 3's host UUID, registered oracle copy or main watchdog does not match its reviewed registration",
        )
    if evidence == "HYSYS":
        require(
            dict(profile.inputs) == producer.PINS
            and profile.source_manifest == producer.ROOT / producer.FILES["manifest"]
            and profile.completion == producer.ROOT / producer.FILES["completion"],
            "the host profile differs from Run 3's reviewed inputs or checked oracle copy",
        )
        require(
            profile.register == producer.ROOT / producer.FILES["register"]
            and all(
                profile.d1_files[key] == producer.ROOT / producer.FILES[role]
                for key, role in (
                    ("d0_record", "d0"),
                    ("completed", "case"),
                    ("design_basis", "basis"),
                    ("workbook", "workbook"),
                    ("registry", "registry"),
                )
            ),
            "unregistered Run 3 sources",
        )
    require(
        profile.oracle_copy == registered
        and Path(summary["oracle_working_copy"]) == internal
        and registered != internal,
        "Run 3 registered or D1 working oracle copy differs from the measured run",
    )
    rest = json.loads(
        checked_bytes(profile.source_manifest, profile.inputs["manifest"])
    )
    completion = json.loads(
        checked_bytes(profile.completion, profile.inputs["completion"])
    )
    block = producer.read_block(completion)
    spec_manifest.check_completion(
        spec_manifest.parse_specification(rest),
        beds=block.beds,
        tears=block.recycles,
        energy_units=block.energy_units,
    )
    require(
        spec_manifest.canonical_json(spec_manifest.assemble(rest, completion))
        == spec_manifest.canonical_json(emitted_manifest),
        "the emitted manifest differs from the separately authenticated specification and completion",
    )
    require(
        isinstance(profile.oracle_copy_bytes, bytes)
        and profile.oracle_copy_bytes
        == checked_bytes(registered, profile.inputs["oracle_record"])
        and profile.oracle_copy_bytes
        == checked_bytes(internal, profile.inputs["oracle_record"])
        and hashlib.sha256(profile.oracle_copy_bytes).hexdigest()
        == profile.inputs["oracle_record"],
        "the checked oracle copy bytes differ from independent host custody",
    )
    document = json.loads(profile.oracle_copy_bytes)
    oracle = specification.oracle_match_inputs(document)
    require(
        not oracle.bad
        and len(oracle.readings) == 208
        and set(oracle.readings) == set(oracle.tolerances)
        and sum(t == 0 for t in oracle.tolerances.values()) == 55,
        "Run 3 needs all 208 named oracle observations, including 55 exact tolerances",
    )
    return oracle, producer.oracle_set_identity(document)


def validate_producer(
    base, plan, summary, gate, match, validator, oracle, oracle_identity
):
    _load_run3_producer()
    profile = base.profile
    require(
        plan.inputs["registry_sha256"]
        == base.record["inputs"]["registry_sha256"]
        == producer.REGISTRY_CANONICAL_SHA256,
        "the producing and reconstructed D1 canonical registry do not match Run 3",
    )
    hidden = gate["hidden"]
    require(
        set(hidden["columns"]) == {c.name for c in plan.gate_inputs.columns}
        and set(hidden["recycles"]) == {r.name for r in plan.gate_inputs.recycles},
        "the named gate columns and recycles differ from the reconstructed plan",
    )
    snapshot = match["snapshot"]
    require(
        snapshot["components"] == list(plan.d0.component_order)
        and set(snapshot["beds"]) == {b.hysys_name for b in plan.beds}
        and set(snapshot["recycles"]) == set(plan.recycles)
        and all(
            type(r["convergence"]) is int and r["convergence"] == 1
            for r in snapshot["recycles"].values()
        ),
        "incomplete named Run 3 snapshot",
    )
    require(
        set(specification.snapshot_readings(snapshot)) == set(oracle.readings),
        "the snapshot and the 208 required named observations disagree",
    )
    data = SimpleNamespace(
        oracle=oracle,
        oracle_identity=oracle_identity,
        oracle_copy=Path(summary["oracle_working_copy"]),
        hashes=profile.inputs,
        d0={"run_id": plan.d0.run_id},
        plan=plan,
    )
    try:
        repeated = producer.checked_match(data, base.record, match)
    except producer.Refusal as exc:
        raise ValueError(f"producer comparison failed: {exc}") from exc
    require(
        repeated == summary["match"]
        and not repeated["failed"]
        and not repeated["missing"]
        and not repeated["observed_law"]["failed"]
        and not repeated["observed_law"]["missing"],
        "Run 3 summary differs from the independent comparison",
    )
    basis = parse_design_basis(
        json.loads(
            checked_bytes(profile.d1_files["design_basis"], profile.inputs["basis"])
        )
    )
    register = parse_register(
        json.loads(checked_bytes(profile.register, profile.inputs["register"]))
    )
    report = basis_check.Report.model_validate_json(json.dumps(validator))
    require(
        set(report.checks) == {e.id for e in register.entries}
        and all(
            items
            and all(i.status in ("passed", "accepted", "not_checked") for i in items)
            for items in report.checks.values()
        ),
        "a validator entry contradicts its pass verdict",
    )
    coverage = summary["validator"]
    kinetics = basis.reaction("HDA").kinetics
    fractions = {"R-101": coverage["bed_void_fractions"]}
    require(
        coverage["rate_basis"] == kinetics.rate_basis
        and not basis_check.rate_basis_mismatches(kinetics, fractions),
        "validator bed void fractions do not support the recorded rate basis",
    )
    for name, value in coverage["bed_void_fractions"].items():
        observed = base.record["objects"][name]["reads"]
        require(
            observed.get("VoidFraction") == value,
            f"{name} void fraction contradicts D1",
        )
    from .spec_manifest import void_fractions

    require(
        void_fractions(plan.spec) == fractions,
        "rate basis or void differs from the accepted specification",
    )
    d0 = json.loads(checked_bytes(profile.d1_files["d0_record"], profile.inputs["d0"]))
    baseline = basis_check.validate(
        basis, register, void_fractions=fractions, d0_record=d0
    )
    allowed = {(n.entry, n.what, n.reason) for n in baseline.not_checked}
    actual = {(n.entry, n.what, n.reason) for n in report.not_checked}
    for name, items in report.checks.items():
        allowed_acceptance = {
            i.trigger for i in baseline.checks[name] if i.status == "accepted"
        }
        require(
            all(
                i.trigger in allowed_acceptance for i in items if i.status == "accepted"
            ),
            f"no recorded decision covers the {name} validator acceptance",
        )
    stream = snapshot["streams"][plan.gate_inputs.product.stream]
    require(
        specification.same_value(
            hidden["product_flow_kgmole_h"],
            stream["flows_kgmole_h"][plan.gate_inputs.product.component],
        ),
        "stage-1 product observation disagrees with the accepted snapshot",
    )
    require(
        actual <= allowed
        and all(
            any(n[0] == name for n in actual)
            for name, items in report.checks.items()
            if any(i.status == "not_checked" for i in items)
        ),
        "validator not_checked has no source-backed disposition",
    )
