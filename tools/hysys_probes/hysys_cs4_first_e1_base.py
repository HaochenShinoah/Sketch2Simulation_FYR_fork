"""Scientific worker for one host-authorized, paid first E1 of the accepted Run 6 point.

The owner host authenticates each phase, contains native processes and publishes
the terminal record. Importing or executing this file alone cannot start E1.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from threading import Lock
from uuid import UUID

PROFILE = "cs4-first-e1-run6-v1"
D1_CLAIM = "2c819138-3d9a-48ff-86b8-7f84ee3493bf"
D1_RUN = "20261130T202437Z-d2037d"
D1_CASE_SHA = "7eeda86b51312ef9641214b42dc6c658af2a8d6c21d7183d8a838638616dc7f7"
D1_MANIFEST_SHA = "4d9490d2532ce16b8072b22c61547342485a0077c0cf030aaaf4791e45defc45"
D1_BATCH = Path("C:/work/S2S_codex_work/runs/x2_run6_20261130T202437825")
HOST_MODULE = "hysys_owner_first_e1_host"


class ScienceEvidenceError(ValueError):
    """The scientific record cannot be authenticated for this attempt."""


def require(condition, why):
    if not condition:
        raise ScienceEvidenceError(why)


def digest_text(value):
    return type(value) is str and re.fullmatch(r"[a-f0-9]{64}", value) is not None


def same(left, right):
    """JSON types are evidence: True, 1 and 1.0 have distinct representations."""

    def canonical(value):
        return json.dumps(
            value,
            ensure_ascii=True,
            allow_nan=False,
            sort_keys=True,
            separators=(",", ":"),
        )

    return canonical(left) == canonical(right)


def host_phase(context, phase):
    host = sys.modules.get(HOST_MODULE)
    require(host is not None, "private first-E1 host is absent")
    host.check_context(context, phase)
    limit = context.deadline
    require(
        type(limit) in (int, float)
        and math.isfinite(limit)
        and time.monotonic() < limit,
        f"first-E1 {phase} deadline expired",
    )


def inputs(context, historical):
    from sketch2sim.optim import m2_first_e1_attestation as attestation
    from sketch2sim.optim.m2_invocation import safe
    from sketch2sim.optim.run_folder import RunFolder

    reg = context.registration
    require(
        reg["profile"] == PROFILE
        and UUID(reg["registration_uuid"]).version == 4
        and reg["registration_uuid"] != D1_CLAIM
        and digest_text(reg["script_sha256"])
        and digest_text(reg["host_sha256"])
        and safe(Path(reg["study"])) == safe(context.study) == attestation.STUDY
        and safe(Path(reg["log_dir"])) == safe(context.batch)
        and re.fullmatch(r"[a-zA-Z0-9_-]+", reg["c0_run_id"]) is not None,
        "wrong first-E1 registration, study, batch or release",
    )
    require(
        historical["verified"] is True
        and type(historical["run"]) is int
        and historical["run"] == 6
        and historical["registration_uuid"] == D1_CLAIM
        and historical["accepted_base"] is True
        and type(historical["child_exit"]) is int
        and historical["child_exit"] == 0
        and Path(historical["log_dir"]) == D1_BATCH
        and same(
            historical["endpoints"], {"producer": "matched", "reopened": "matched"}
        ),
        "the pre-marker historical audit did not accept both Run 6 endpoints",
    )
    pin = attestation.FirstE1Pin(**reg["first_e1_pin"])
    require(
        Path(pin.path) == attestation.STUDY / "inputs" / attestation.FILENAME
        and digest_text(pin.sha256),
        "unexpected first-E1 attestation",
    )
    folder = RunFolder(attestation.STUDY.parent, attestation.STUDY.name)
    folder.run_id = reg["c0_run_id"]
    return folder, pin


@dataclass(frozen=True)
class _Qualified:
    admission: object
    registration_uuid: str
    custody: object
    activation: object = field(default_factory=Lock, repr=False)

    @property
    def consumed(self):
        return self.activation.locked()


def check_material(admission, context):
    from sketch2sim.optim.m2_first_e1_point import FirstE1Point

    require(
        type(admission.physical.first_e1_point) is FirstE1Point,
        "native first E1 requires the verified fixed operating point",
    )
    bind = admission.physical.binding
    require(
        admission.base.sha256 == bind.base_sha256 == D1_CASE_SHA
        and admission.base.size == 717733
        and admission.base.record["run_id"] == bind.d1_run_id == D1_RUN
        and admission.base.manifest["manifest_sha256"]
        == bind.manifest_sha256
        == D1_MANIFEST_SHA
        and admission.folder.run_id == context.registration["c0_run_id"]
        and admission.folder.path == context.study,
        "admitted case, physical identity or invocation differs from the approved one",
    )


def qualify_first_e1(context, historical_receipt):
    """Return the live worker's single-use admission; this phase cannot start a session."""
    host_phase(context, "qualify")
    from sketch2sim.optim import m2_driver

    require(
        context.historical_receipt is historical_receipt,
        "worker historical receipt is not the host receipt",
    )
    folder, pin = inputs(context, historical_receipt)
    admission = m2_driver.qualify_first_e1_owner(
        pin, historical_receipt, folder, context.locks, host_context=context
    )
    check_material(admission, context)
    host_phase(context, "qualify")
    return _Qualified(
        admission, context.registration["registration_uuid"], context.locks
    )


class _Evidence:
    """Pin each durable output by its complete file bytes, including ledger framing."""

    def __init__(self, locks, study):
        self.locks = locks
        self.study = study
        self.sha256 = {}

    def read(self, path):
        from sketch2sim.optim.m2_invocation import safe, stable_reader

        root = self.study.parent.parent
        require(
            safe(path).is_relative_to(self.study),
            "evidence is outside the dedicated study",
        )
        stream = self.locks.enter_context(stable_reader(path))
        data = stream.read()
        self.sha256[path.relative_to(root).as_posix()] = hashlib.sha256(
            data
        ).hexdigest()
        return data


def _held_json(evidence, path):
    from sketch2sim.optim import evaluator

    return evaluator._evidence_json(evidence.read(path))


def _ledger(evidence, path):
    """Read an already committed row. Never repair a tail or enter the E1 writer."""
    from sketch2sim.optim import evaluator
    from sketch2sim.optim.m2_invocation import safe

    if not safe(path).exists():
        return None
    data = evidence.read(path)
    require(
        data.endswith(b"\n") and data.count(b"\n") == 1,
        "the dedicated ledger does not contain exactly one committed row",
    )
    row = evaluator._evidence_json(data[:-1])
    require(isinstance(row, dict), "the dedicated ledger row is not an object")
    return row


def _row_identity(row, material, settings, receipt):
    from sketch2sim.optim.evaluator import TOLERANCES
    from sketch2sim.optim.m2_invocation import row_sha

    physical = material.physical
    x = {v.id: v.initial for v in physical.variables.variables}
    require(
        len(x) == 8
        and set(row["x"]) == set(x)
        and all(
            type(row["x"][k]) in (int, float)
            and math.isfinite(row["x"][k])
            and row["x"][k] == v
            for k, v in x.items()
        ),
        "paid row has a different operating point",
    )
    require(
        type(row["eval_id"]) is int
        and row["eval_id"] == 1
        and row["origin"] == "base"
        and row["run_id"] == material.folder.run_id
        and row["base_case_id"] == physical.binding.base_case_id
        and row["manifest_sha256"] == material.base.manifest["manifest_sha256"]
        and row["settings_sha256"] == settings["sha256"]
        and digest_text(row["evaluator_inputs_sha256"])
        and receipt.get("evaluator_inputs_sha256") == row["evaluator_inputs_sha256"]
        and type(row["n_solves"]) is int
        and 0 <= row["n_solves"] <= 3
        and "verifies" not in row
        and row["tolerances"] == TOLERANCES["base"]
        and type(row["recovery_rung"]) is int
        and row["recovery_rung"] in (0, 3),
        "row attribution, evaluator configuration or solve count is inconsistent",
    )
    publication = {
        "first_row_sha256",
        "first_producer",
        "first_eval_id",
        "gate",
        "metrics",
    }
    if publication.intersection(receipt):
        require(
            publication <= receipt.keys()
            and row_sha(row) == receipt["first_row_sha256"]
            and receipt["first_producer"] == row["run_id"]
            and type(receipt["first_eval_id"]) is int
            and receipt["first_eval_id"] == row["eval_id"]
            and same(receipt["gate"], row["gate"])
            and same(receipt["metrics"], row["metrics"]),
            "committed row differs from its C0 first-result receipt",
        )


def _finite(value):
    return type(value) in (int, float) and math.isfinite(value)


def _hidden_stage(record, inputs):
    """Apply the gate's label order to its persisted observations."""
    from sketch2sim.optim import gate

    hidden = record["hidden"]
    require(set(hidden) == set(gate.HIDDEN_KEYS), "stage-1 detector roster differs")
    column_names = {c.name for c in inputs.columns}
    require(
        set(hidden["columns"]) == set(hidden["degrees_of_freedom"]) == column_names
        and set(hidden["recycles"]) == {r.name for r in inputs.recycles},
        "stage-1 column or recycle identity differs",
    )
    for item in ("solver_idle", "over_specified", "purity_spec_met", "timeout"):
        value = hidden[item]
        require(
            type(value) is bool or (item != "timeout" and value is None),
            f"invalid stage-1 {item} flag",
        )
    require(
        all(
            value is None or type(value) is bool for value in hidden["columns"].values()
        )
        and all(
            value is None or type(value) is int
            for value in hidden["degrees_of_freedom"].values()
        )
        and all(
            value is None or isinstance(value, str) and value
            for value in hidden["recycles"].values()
        ),
        "invalid stage-1 column or recycle observation",
    )
    unknown = hidden["unknown"]
    if unknown is None:
        require(
            hidden["sentinels"] is None, "stage-1 sentinel count lacks its observations"
        )
        unknown_reads = set()
    else:
        require(
            isinstance(unknown, list)
            and type(hidden["sentinels"]) is int
            and hidden["sentinels"] == len(unknown),
            "stage-1 sentinel observations differ",
        )
        unknown_reads = set()
        for read in unknown:
            require(
                isinstance(read, dict)
                and set(read) == {"object", "name", "member"}
                and all(isinstance(v, str) and v for v in read.values()),
                "invalid stage-1 unreadable member",
            )
            unknown_reads.add((read["object"], read["name"], read["member"]))
        require(
            len(unknown_reads) == len(unknown), "duplicate unreadable stage-1 member"
        )
    labels = set()
    if hidden["timeout"] or hidden["solver_idle"] is False:
        labels.add("timeout")
    error = hidden["com_error"]
    write_denied = False
    if error is not None:
        require(
            isinstance(error, dict)
            and set(error) == {"hresult", "scode", "message", "step"}
            and error["step"] in ("write", "read", "solve")
            and isinstance(error["message"], str)
            and all(
                error[k] is None or type(error[k]) is int for k in ("hresult", "scode")
            ),
            "invalid stage-1 COM observation",
        )
        write_denied = error["step"] == "write" and gate.E_ACCESSDENIED in (
            error["hresult"],
            error["scode"],
        )
        labels.add("over_specified" if write_denied else "com_error")
    negative = any(
        d is not None and d < 0 for d in hidden["degrees_of_freedom"].values()
    )
    if negative or write_denied:
        require(
            hidden["over_specified"] is True,
            "negative degree of freedom or refused write was lost",
        )
        labels.add("over_specified")
    else:
        require(
            hidden["over_specified"] is not True, "unexplained over-specification flag"
        )
    for c in inputs.columns:
        if hidden["columns"][c.name] is False and all(
            ("stream", feed, "MolarFlow") not in unknown_reads for feed in c.feeds
        ):
            labels.add("column_unconverged")
    if unknown_reads:
        labels.add("sentinel")
    if any(
        value not in (None, gate.recycle_state(gate.CONVERGED))
        for value in hidden["recycles"].values()
    ):
        labels.add("recycle_unconverged")
    balance = hidden["balance_rel_error"]
    flow = hidden["product_flow_kgmole_h"]
    require(
        (balance is None or _finite(balance) and balance >= 0)
        and (flow is None or _finite(flow)),
        "invalid stage-1 balance or product measurement",
    )
    if balance is not None and balance > gate.BALANCE_REL_TOL:
        labels.add("balance")
    # A complete snapshot with no unknown mass flows and a nonpositive feed has
    # no relative-error denominator; the ordinary gate labels it 'balance'.
    if balance is None and unknown == [] and hidden["solver_idle"] is not None:
        labels.add("balance")
    if hidden["purity_spec_met"] is False:
        labels.add("spec_not_met")
    if flow is not None and gate.no_product(flow):
        labels.add("no_product")
    label = next((name for name in gate.LABEL_PRECEDENCE if name in labels), None)
    if record["status"] == "ok":
        require(
            label is None
            and record["failure_label"] is None
            and hidden["solver_idle"] is True
            and unknown == []
            and hidden["over_specified"] is False
            and balance is not None
            and all(v is True for v in hidden["columns"].values())
            and all(v is not None for v in hidden["degrees_of_freedom"].values())
            and all(
                v == gate.recycle_state(gate.CONVERGED)
                for v in hidden["recycles"].values()
            )
            and hidden["purity_spec_met"] is (None if inputs.pin is None else True)
            and flow is not None
            and flow > 0,
            "stage-1 success contradicts its detector observations",
        )
    else:
        # Positive flows can still overflow the scaled raw quantities. E1 also
        # records that path as no_product; the missing raw cannot diagnose which.
        scaled_failure = (
            label is None
            and record["failure_label"] == "no_product"
            and flow is not None
        )
        require(
            (label is not None and record["failure_label"] == label) or scaled_failure,
            "stage-1 failure label contradicts the detector observations",
        )


def _observable_slacks(row, material, raw_plan, settings):
    from sketch2sim.optim import evaluator, gate
    from sketch2sim.optim.metrics_engine import COSTING_READ_MEMBERS

    inputs = material.plan.gate_inputs
    product = inputs.product
    mw = inputs.molecular_weights[product.component]
    flow = row["gate"]["hidden"]["product_flow_kgmole_h"]
    factor = evaluator.scale_factor(evaluator.target_kg_h(settings), flow, mw)
    require(
        factor is not None
        and _finite(row["scale_factor"])
        and row["scale_factor"] == factor,
        "applied product scale contradicts its observed component flow",
    )
    raw = row["raw"]
    fraction = raw["product"][f"x_{product.component.lower()}"]
    require(
        raw["product"][f"{product.component.lower()}_mass_flow_kg_h"]
        == flow * factor * mw,
        "scaled product mass contradicts its observed flow and molecular weight",
    )
    volumes = {
        v.hysys_handle.name: row["x"][v.id] * factor
        for v in material.physical.variables.variables
        if v.id in material.physical.bed_areas_m2
    }
    require(
        same(raw.get("bed_volumes_m3", {}), volumes),
        "scaled bed volumes contradict the fixed point",
    )
    values = {}

    def store(key, value):
        if key in values:
            require(
                same(values[key], value),
                "duplicate raw reads of the same member disagree",
            )
        values[key] = value

    for group, reads in raw_plan.items():
        for name, h in reads.items():
            if group in COSTING_READ_MEMBERS and raw[group][name] is None:
                continue  # Supplemental costing reads can be unavailable after a valid gate.
            if h.components is None or len(h.components) == 1:
                component = None if h.components is None else h.components[0]
                store((h.object, h.name, h.member, h.unit, component), raw[group][name])

    def key(h, component):
        # Ratio terms have no unit field. They need an unambiguous component
        # value of exactly the same member, with the numerator and denominator
        # on the same unit basis.
        units = {
            k[3]
            for k in values
            if k[:3] == (h.object, h.name, h.member) and k[4] == component
        }
        unit = getattr(h, "unit", None)
        return (
            h.object,
            h.name,
            h.member,
            unit or (next(iter(units)) if len(units) == 1 else None),
            component,
        )

    def recorded(h):
        if h.components is None:
            return values[key(h, None)]
        result = {}
        for component in h.components:
            if (h.object, h.name, h.member, component) == (
                "stream",
                product.stream,
                "ComponentMolarFractionValue",
                product.component,
            ):
                result[component] = fraction
            else:
                result[component] = values[key(h, component)]
        return result

    reproduced, reported = [], []
    for name, c in material.physical.variables.outcome_constraints().items():
        try:
            for h in c.reads():
                recorded(h)
        except KeyError:
            reported.append(name)
            continue
        check = gate.measure({name: c}, recorded)
        require(
            same(row["gate"]["slacks"][name], check.signed[name])
            and same(row["gate"]["scaled_slacks"][name], check.scaled[name])
            and same(row["gate"]["slack_errors"].get(name), check.errors.get(name)),
            f"stage-2 {name} contradicts its retained raw measurements",
        )
        reproduced.append(name)
    return {
        "reproduced_from_raw": sorted(reproduced),
        "reported_only": sorted(reported),
    }


def _stages(row, material):
    from sketch2sim.optim.evaluator import is_feasible

    gate = row["gate"]
    _hidden_stage(gate, material.plan.gate_inputs)
    passed = gate["status"] == "ok"
    require(gate["status"] in ("ok", "failed"), "unrecognized stage-1 outcome")
    if passed:
        slacks = gate["slacks"]
        require(
            gate["failure_label"] is None
            and row["n_solves"] > 0
            and row["raw"] is not None
            and set(slacks)
            == set(gate["scaled_slacks"])
            == set(material.physical.variables.outcome_constraints())
            and all(
                v is None or (type(v) in (int, float) and math.isfinite(v))
                for m in (slacks, gate["scaled_slacks"])
                for v in m.values()
            ),
            "stage-2 constraint evidence is incomplete or invalid",
        )
        constraints = material.physical.variables.outcome_constraints()
        missing = {key for key, slack in slacks.items() if slack is None}
        require(
            set(gate["slack_errors"]) == missing
            and all(
                isinstance(gate["slack_errors"][key], list)
                and gate["slack_errors"][key]
                for key in missing
            ),
            "null slack and its recorded observation error disagree",
        )
        for key, value in slacks.items():
            expected = None if value is None else constraints[key].scale(value)
            require(
                gate["scaled_slacks"][key] == expected,
                "scaled slack contradicts its catalogue scale",
            )
        stage2 = "feasible" if is_feasible(row) else "infeasible"
    else:
        require(
            bool(gate["failure_label"])
            and gate["slacks"] is None
            and gate["scaled_slacks"] is None
            and gate["slack_errors"] is None
            and row["scale_factor"] is None
            and all(
                row.get(k) is None
                for k in ("raw", "metrics", "e2_breakdown", "derived", "e2_flags")
            ),
            "failed stage-1 row claims stage-2 or economic evidence",
        )
        stage2 = "not_evaluated"
    return {
        "stage1": gate["status"],
        "failure_label": gate["failure_label"],
        "stage2": stage2,
        "slacks": gate["slacks"],
        "scaled_slacks": gate["scaled_slacks"],
        "slack_errors": gate["slack_errors"],
    }


def _reproduce(material, row, settings, *, receipt=None, stages=None, compare=True):
    from sketch2sim.optim import (
        evaluator,
        m2_driver,
        m2_regression,
        metrics,
        metrics_engine,
        recovery,
    )

    base, plan, physical = material.base, material.plan, material.physical
    energy = metrics_engine.plan_from_manifest(
        base.manifest,
        product=plan.gate_inputs.product.component,
        components=plan.gate_inputs.component_order,
        molecular_weights=plan.gate_inputs.molecular_weights,
        feeds=physical.feed_materials,
        credited_streams=physical.credited_stream_ids,
        cs4_d1_plan=plan if "capex_inputs" in settings else None,
    )
    engine = metrics_engine.MetricsEngine(settings=settings, plan=energy)
    raw_plan, reads = m2_driver._science_reads(engine, plan)
    config = dict(
        search_settings=physical.search_settings,
        reporting_settings=physical.reporting_settings,
        bed_areas_m2=physical.bed_areas_m2,
        reference_flows_kgmole_h=physical.reference_flows_kgmole_h,
        bed_void_fractions=physical.bed_void_fractions,
        raw_reads=raw_plan,
        utilities={s.key: s.utility for s in energy.energy_streams},
        gate_inputs=plan.gate_inputs,
        ladder_version=recovery.LADDER_VERSION,
    )
    expected = evaluator.evaluator_inputs_sha256(
        **config,
        engine_version=engine.version,
        engine_configuration_sha256=engine.configuration_sha256,
    )
    if receipt is not None:
        from sketch2sim.optim.m2_invocation import row_sha

        keys = (
            "run.product_name",
            "run.purity_min",
            "run.production_target",
            "run.operating_hours",
            "optimizer.eval_timeout_s",
        )
        comparison_hash = row_sha(
            {
                "first_e1_settings": {k: evaluator._setting(settings, k) for k in keys},
                "com": evaluator.evaluator_inputs_sha256(**config, engine_version=None),
                "evaluator_version": material.search_identity.evaluation_code_version,
            }
        )
        require(
            receipt.get("comparison_inputs_sha256") == comparison_hash
            and receipt.get("design_basis_sha256") == base.inputs["basis"]
            and receipt.get("modelling_register_sha256") == base.inputs["register"],
            "comparison source or signed evaluator settings differ",
        )
    require(
        expected
        == (
            row["evaluator_inputs_sha256"]
            if row is not None
            else receipt.get("evaluator_inputs_sha256")
        ),
        "measured row does not match the signed scientific inputs",
    )
    if row is None:
        return None
    if row["gate"]["status"] == "ok":
        if stages is not None:
            stages["slack_verification"] = _observable_slacks(
                row, material, raw_plan, settings
            )
        out = engine(
            results=row["raw"],
            utilities={s.key: s.utility for s in energy.energy_streams},
            settings=settings,
        )
        found = out["metrics"]
        derived = metrics.ledger_derived(
            settings,
            capex_MUSD=found["capex_MUSD"],
            opex_MUSD_y=found["opex_MUSD_y"],
            capex_by_unit_MUSD=out["e2_breakdown"]["capex_by_unit_MUSD"],
            prices_used=out["prices_used"],
        )
        for name, value in (
            ("metrics", found),
            ("e2_breakdown", out["e2_breakdown"]),
            ("e2_flags", out["flags"]),
            ("derived", derived),
        ):
            require(
                same(row[name], value),
                f"stored {name} do not reproduce from E1's frozen raw quantities",
            )
    if not compare:
        return None
    scope = (
        {"first_e1_point": physical.first_e1_point}
        if getattr(physical, "first_e1_point", None) is not None
        else {}
    )
    return m2_regression.comparison(
        row, base, plan, energy, reads, settings, physical.search_settings, **scope
    )


def _monitor_evidence(evidence, directory, material, row, receipt, settings_hash):
    """Hold the dedicated G1 evidence without replay or repair."""
    from itertools import islice

    from sketch2sim.optim.evaluator import canonical_json
    from sketch2sim.optim.m2_invocation import safe

    root = safe(directory / "g1")
    events = [] if row is None else row.get("g1_events", [])
    require(isinstance(events, list), "invalid G1 event list")
    if not root.exists():
        require(not events, "paid G1 events have no independent monitor record")
        return [], None
    publications = list(islice(root.iterdir(), 3))
    require(
        len(publications) <= 2
        and all(p.name in ("1.json", "restart_attempts") for p in publications),
        "pending, additional or foreign G1 publication in dedicated study",
    )
    monitor = safe(root / "1.json")
    attempt = safe(root / "restart_attempts")
    if monitor.exists():
        payload = _held_json(evidence, monitor)
        require(
            row is not None,
            "G1 checkpoint without committed ledger; spend is unresolved",
        )
        body = {"search_id": material.search_identity.search_id, "row": row}
        require(
            bool(events)
            and same(
                payload,
                {**body, "sha256": hashlib.sha256(canonical_json(body)).hexdigest()},
            ),
            "G1 monitor and committed row disagree",
        )
    else:
        require(not events, "paid G1 events have no independent monitor record")
    if not attempt.exists():
        return events, None
    records = list(islice(attempt.iterdir(), 2))
    require(
        len(records) == 1
        and row is None
        and re.fullmatch(r"[a-f0-9]{32}\.json", records[0].name),
        "pending, conflicting or unrelated G1 unfinished restart",
    )
    payload = _held_json(evidence, records[0])
    registration = payload["registration"]
    require(
        payload["attempt_id"] == records[0].stem
        and payload["search_id"] == material.search_identity.search_id
        and payload["scientific_row"] is None
        and bool(payload["g1_events"])
        and registration["run_id"] == material.folder.run_id
        and registration["base_case_id"] == material.physical.binding.base_case_id
        and registration["manifest_sha256"] == material.base.manifest["manifest_sha256"]
        and registration["settings_sha256"] == settings_hash
        and registration["evaluator_inputs_sha256"]
        == receipt.get("evaluator_inputs_sha256")
        and type(registration["attempted_eval_id"]) is int
        and registration["attempted_eval_id"] == 1
        and registration["origin"] == "base"
        and registration["verifies"] is None
        and same(
            registration["x"],
            {v.id: v.initial for v in material.physical.variables.variables},
        )
        and isinstance(payload["error"].get("type"), str)
        and payload["error"]["type"]
        and bool(payload["error"].get("message"))
        and payload["error"]["message"] in receipt.get("cause", ""),
        "unfinished G1 restart cannot be attributed to this evaluation",
    )
    return payload["g1_events"], payload["error"]


def _observed_crash(event):
    from sketch2sim.optim.evaluator import RPC_GONE

    error = event["error"]
    require(
        isinstance(event.get("operation"), str)
        and bool(event["operation"])
        and type(event.get("pid")) is int
        and event["pid"] > 0
        and type(event.get("started")) is int
        and event["started"] > 0
        and isinstance(error, dict)
        and set(error) == {"step", "hresult", "scode", "message"}
        and error["step"] in ("write", "read", "solve")
        and isinstance(error["message"], str)
        and (
            event["evidence"] == "rpc_disconnect"
            and error["hresult"] in RPC_GONE
            or event["evidence"]
            in {"owned_pid_absent", "owned_pid_ended", "owned_pid_reused"}
            and error["hresult"] is None
            and error["scode"] is None
        ),
        "G1 crash operation, observed error and owned identity disagree",
    )


def _attempt_evidence(material, row, events):
    """Check G1 chronology, E1 timing and the releases supported by durable observations."""
    from sketch2sim.optim.evaluator import RPC_GONE, canonical_json

    base_id = material.physical.binding.base_case_id
    restarts = []
    crash = None
    for index, event in enumerate(events):
        if event.get("event") == "crash":
            _observed_crash(event)
            expected_x = {
                v.id: v.initial for v in material.physical.variables.variables
            }
            request = {
                "run_id": material.folder.run_id,
                "eval_id": 1,
                "origin": "base",
                "x": expected_x,
                "verifies": None,
            }
            require(
                crash is None
                and same(event["request"], request)
                and event["prior_ledger_sha256"]
                == hashlib.sha256(canonical_json([])).hexdigest()
                and event["evidence"]
                in {
                    "rpc_disconnect",
                    "owned_pid_absent",
                    "owned_pid_ended",
                    "owned_pid_reused",
                }
                and type(event.get("pid")) is int
                and type(event.get("started")) is int,
                "G1 crash is out of order or addresses another point",
            )
            if row is None:
                require(
                    index == len(events) - 1 and isinstance(event.get("error"), dict),
                    "unpaid crash must end in its pre-admission evidence",
                )
            else:
                require(
                    row["gate"]["failure_label"] == "com_error"
                    and same(event["error"], row["gate"]["hidden"]["com_error"])
                    and index + 1 < len(events)
                    and events[index + 1].get("trigger") == "crash",
                    "paid crash lacks its observed failure and recovery",
                )
            crash = event
        else:
            require(
                event.get("event") == "restart"
                and event.get("trigger") in ("session_unavailable", "crash")
                and type(event.get("count_before")) is int
                and event["count_before"]
                in (0, restarts[-1]["count_after"] if restarts else 0),
                "unrecognized G1 restart event",
            )
            require(
                event["trigger"] == "session_unavailable"
                and index == 0
                or event["trigger"] == "crash"
                and crash is not None
                and index == len(events) - 1,
                "out-of-order G1 restart",
            )
            require(
                event.get("outcome") in ("failed", "reopened"),
                "G1 restart outcome is unresolved",
            )
            require(
                type(event.get("count_after")) is int
                and event["count_after"] == event["count_before"] + 1,
                "G1 restart counter contradicts its chronological transition",
            )
            if event["outcome"] == "reopened":
                require(
                    event.get("base_case_id") == base_id
                    and type(event.get("pid")) is int
                    and type(event.get("started")) is int
                    and not {
                        "error_type",
                        "error",
                        "crash_during_restart",
                    }.intersection(event),
                    "G1 restart lacks the authenticated base or generation",
                )
            else:
                require(
                    index == len(events) - 1
                    and isinstance(event.get("error_type"), str)
                    and bool(event["error_type"])
                    and isinstance(event.get("error"), str)
                    and not {"pid", "started", "base_case_id"}.intersection(event),
                    "failed G1 restart lacks its original exception or claims a reopen",
                )
                if "crash_during_restart" in event:
                    _observed_crash(event["crash_during_restart"])
            restarts.append(event)
    require(len(restarts) <= 2, "more than two G1 restart attempts")
    evidence = {
        "restarts": len(restarts),
        "reopened_generations": [
            [event["pid"], event["started"]]
            for event in restarts
            if event["outcome"] == "reopened"
        ],
    }
    if row is None:
        return evidence
    error = row["gate"]["hidden"]["com_error"] or {}
    if row["gate"]["failure_label"] == "com_error" and error.get("hresult") in RPC_GONE:
        require(
            crash is not None,
            "a disconnected paid row has no corroborating G1 crash monitor",
        )
    count, timing = row["n_solves"], row["solve_s"]
    require(
        (count == 0 and timing is None)
        or (count > 0 and _finite(timing) and timing >= 0),
        "solve time contradicts the counted releases",
    )
    recovery = row["recovery"] or {}
    steps = []
    for rung in recovery.get("rungs", []):
        for step in rung["steps"]:
            require(
                rung["rung"] == 3
                and step.get("call") == "solve"
                and step.get("to") == "x"
                and step.get("reset_columns") == [material.plan.column],
                "unexpected fixed-point recovery operation",
            )
            steps.append(step)
    require(len(steps) <= 1, "extra fixed-point recovery solve")
    if row["recovery_rung"] == 3:
        require(
            len(steps) == 1 and steps[0].get("status") == "ok",
            "column cure lacks its solve",
        )
    # A timeout/restart can occur in the initial open, before release. A crash
    # inside the ladder can discard its in-memory steps. In those branches the
    # scientific rows alone bound the number; the host witnesses release attempts.
    retry = int(any(event["trigger"] == "session_unavailable" for event in restarts))
    label = row["gate"]["failure_label"]
    primary = int(
        row["gate"]["status"] == "ok"
        or row["gate"]["hidden"]["solver_idle"] is not None
        or crash is not None
        and crash["operation"] in ("gate read", "costing read")
    )
    fixed_refusal = bool(recovery.get("first_e1_control_failure"))
    reset_min = int(
        bool(steps)
        and not fixed_refusal
        and (
            steps[0]["status"] == "ok" or steps[0].get("label") == "column_unconverged"
        )
    )
    lower = primary + reset_min
    upper = 1 + retry + len(steps) + int(crash is not None and not steps)
    if not retry and not steps and crash is None and label is None:
        lower = upper = 1
    require(
        lower <= count <= min(3, upper),
        "paid solve count contradicts G1 and recovery observations",
    )
    evidence.update(
        ledger_releases=count,
        minimum_from_scientific_records=lower,
        maximum_from_scientific_records=min(3, upper),
        solve_s_mean=timing,
        timing_basis="E1 mean wait over counted releases; per-release times are not retained",
    )
    return evidence


def _native_generations(pairs, releases, events):
    """The initially registered process precedes every restart in this dedicated study."""
    position = 0
    for index, event in enumerate(events):
        if event["event"] == "crash":
            require(
                position < len(pairs)
                and (event["pid"], event["started"]) == pairs[position],
                "G1 crash does not match its current native generation",
            )
            continue
        require(event["event"] == "restart", "foreign G1 event")
        previous = position
        if event["outcome"] == "reopened":
            position += 1
            require(
                position < len(pairs)
                and (event["pid"], event["started"]) == pairs[position],
                "G1 reopen does not match the next registered native generation",
            )
        else:
            require(
                event["outcome"] == "failed" and index == len(events) - 1,
                "an unfinished or failed G1 restart cannot report later operations",
            )
            # A restart may fail in the original process, or after it has started
            # its successor (for example while reopening the saved case).
            if position + 1 < len(pairs):
                position += 1
            nested = event.get("crash_during_restart")
            if nested is not None:
                require(
                    position != previous
                    and position < len(pairs)
                    and (nested["pid"], nested["started"]) == pairs[position],
                    "crash during failed reopen does not match its native generation",
                )
        if event["trigger"] == "crash" or event["outcome"] == "failed":
            # G1 can reopen the original base for a future evaluation. This
            # failed point receives no new release in the post-crash process.
            if position != previous:
                require(
                    not any(
                        (r["pid"], r["started"]) == pairs[position] for r in releases
                    ),
                    "failed point received a release after its final restart",
                )
    require(
        len(pairs) == position + 1 if pairs else not events,
        "native generations lack the corresponding G1 transition",
    )


def _admission_refusal(receipt, ended, row, starts, events, unfinished):
    """Match a pre-payment loss to its exact G1 registration and C0 diagnostic."""
    from sketch2sim.optim import evaluator

    prefix = "first-E1 admission refused before any E1 variable write or solve release; zero paid evaluations. "

    def detail(text):
        return text.removeprefix("M2 first-e1: ").removeprefix(
            "error exit: evaluator: FirstE1AdmissionError: "
        )

    message = detail(receipt.get("cause") or "")
    terminal = detail(ended)
    if message.startswith(prefix) or terminal.startswith(prefix):
        require(
            message == terminal, "C0 admission refusal and its terminal cause disagree"
        )
    if not message.startswith(prefix):
        require(
            unfinished is None, "unpaid G1 evidence lacks its first-E1 admission error"
        )
        return None
    diagnostic = evaluator._evidence_json(message[len(prefix) :].encode())
    phase, member = diagnostic["phase"], diagnostic["member"]
    require(
        row is None
        and phase in ("initial admission", "initial preparation")
        and isinstance(member, str)
        and bool(member)
        and bool(diagnostic["error_type"])
        and isinstance(diagnostic["message"], str)
        and type(diagnostic.get("timed_out")) is bool
        and (phase != "initial admission" or bool(starts)),
        "structural refusal does not match its native startup and zero release evidence",
    )
    # The producer gives a generic member for errors during preparation. A
    # member-specific preparation error comes from a diagnosed G1 loss. Initial
    # structural reads log direct RPC disconnects, but a timeout's chained COM
    # error is *not* sufficient: its existing timeout classification prevails.
    confirmed = (
        bool(starts)
        and not diagnostic["timed_out"]
        and (
            diagnostic["hresult"] in evaluator.RPC_GONE
            or phase == "initial preparation"
            and member != "base.hsc open and bed geometry"
            and diagnostic["error_type"] == "AttributeError"
        )
    )
    if not confirmed:
        require(
            not events and unfinished is None,
            "ordinary refusal or timeout claims an unpaid native crash",
        )
        return diagnostic
    require(
        len(starts) == 1
        and len(events) == 1
        and bool(unfinished)
        and same(unfinished, {"type": "FirstE1AdmissionError", "message": message}),
        "confirmed unpaid native crash lacks its registered G1 attempt",
    )
    event = events[0]
    err = event["error"]
    require(
        event["event"] == "crash"
        and event["operation"] == member
        and starts[0] == (event["pid"], event["started"])
        and (event["evidence"] == "rpc_disconnect")
        == (diagnostic["hresult"] in evaluator.RPC_GONE)
        and err.get("step")
        == (
            "write"
            if member in ("reopen", "restart") or member.startswith("restart reopen ")
            else "read"
        )
        and all(err.get(k) == diagnostic[k] for k in ("hresult", "scode", "message")),
        "unpaid crash operation, error or native generation differs from the admission refusal",
    )
    return diagnostic


def _counts(receipt, paid):
    for key, expected in (
        ("paid_before", 0),
        ("paid_after", paid),
        ("paid_this_invocation", paid),
    ):
        require(
            type(receipt.get(key)) is int and receipt[key] == expected,
            f"C0 {key} contradicts the dedicated ledger",
        )
    if "served" in receipt:
        require(type(receipt["served"]) is bool, "invalid cache disposition")


def _terminal(context, material, locks, *, evidence_kind="HYSYS", observe_host=False):
    """Independently read C0 and the first-only ledger using immutable handles."""
    from sketch2sim.optim import evaluator
    from sketch2sim.optim import settings as workbook
    from sketch2sim.optim.m2_invocation import row_sha, safe
    from sketch2sim.optim.variables import parse_variables

    folder = material.folder
    evidence = _Evidence(locks, folder.path)
    manifest = _held_json(evidence, folder.manifest_path)
    require(
        manifest["run_name"] == folder.run_name and len(manifest["invocations"]) == 1,
        "dedicated C0 invocation is missing or not unique",
    )
    entry = manifest["invocations"][0]
    require(
        entry["run_id"] == folder.run_id
        and isinstance(entry.get("ended"), str)
        and bool(entry["ended"])
        and entry["base_case_id"] == material.physical.binding.base_case_id,
        "first-E1 C0 invocation is neither its registered study nor a verified close",
    )
    settings_hash = entry["settings_sha256"]
    require(digest_text(settings_hash), "invalid settings receipt")
    frozen = _held_json(evidence, folder.state_path(settings_hash))
    require(
        workbook.settings_sha256(frozen) == frozen["sha256"] == settings_hash
        and frozen["optimizer"]["eval_timeout_s"]["value"] == 60,
        "E1 settings or 60-second operating limit differ",
    )
    ident = material.search_identity
    require(digest_text(ident.search_id), "invalid registered search identity")
    searches = safe(folder.path / "search")
    if searches.exists():
        require(
            all(p.name == ident.search_id for p in searches.iterdir()),
            "foreign search material under the dedicated first-E1 study",
        )
    directory = searches / ident.search_id
    row = _ledger(evidence, directory / evaluator.LEDGER_NAME)
    rec = entry["m2"]
    require(
        rec["purpose"] == "first-e1"
        and rec["evidence"] == evidence_kind
        and rec["disposition"] in ("complete", "failed", "incomplete"),
        "unrecognized terminal C0 receipt",
    )
    selected = {
        "base_case_id": material.physical.binding.base_case_id,
        "manifest_sha256": ident.manifest_sha256,
        "settings_sha256": settings_hash,
        "settings_identity_sha256": ident.settings_identity_sha256,
        "search_id": ident.search_id,
    }
    require(
        all(entry[k] == expected for k, expected in selected.items() if k in entry)
        and all(
            rec[k] == expected
            for k, expected in {
                **selected,
                "base_sha256": material.base.sha256,
                "variables_sha256": ident.variables_sha256,
                "d1_run_id": material.base.record["run_id"],
            }.items()
            if k in rec
        ),
        "terminal C0 identifies different scientific inputs",
    )
    charge = int(row is not None and row["run_id"] == folder.run_id)
    served = rec.get("served") is True
    _counts(rec, charge)
    events, unfinished = _monitor_evidence(
        evidence, directory, material, row, rec, settings_hash
    )
    result = {
        "registration_uuid": context.registration["registration_uuid"],
        "profile": PROFILE,
        "release": {
            "science": context.registration["script_sha256"],
            "host": context.registration["host_sha256"],
        },
        "evidence": rec["evidence"],
        "evidence_sha256": evidence.sha256,
        "c0_run_id": folder.run_id,
        "c0_end": entry["ended"],
        "c0_disposition": rec["disposition"],
        "cause": rec.get("cause"),
        "c0_entry_sha256": row_sha(entry),
        "base_case_id": material.physical.binding.base_case_id,
        "d1_run_id": material.base.record["run_id"],
        "d1_case_sha256": material.base.sha256,
        "manifest_sha256": material.base.manifest["manifest_sha256"],
        "settings_sha256": settings_hash,
        "search_id": ident.search_id,
        "paid_evaluations": charge,
        "served": served,
        "row": None,
        "row_sha256": None,
        "stages": None,
        "capex": {"status": "not_evaluated", "value_MUSD": None, "flags": None},
        "regression": None,
        "purpose_met": False,
        "exit_code": 1,
    }
    if evidence_kind == "HYSYS" or observe_host:
        native = sys.modules[HOST_MODULE].release_evidence(context)
        starts, releases = native["starts"], native["attempts"]
        pairs = [tuple(pair) for pair in starts]
        require(
            (not charge or pairs)
            and len(set(pairs)) == len(pairs) <= 3
            and len(releases) == (row["n_solves"] if row is not None else 0)
            and all(
                type(attempt["sequence"]) is int
                and attempt["sequence"] == i
                and (attempt["pid"], attempt["started"]) in pairs
                for i, attempt in enumerate(releases, 1)
            ),
            "registered native release attempts disagree with the paid row",
        )
        _native_generations(pairs, releases, events)
        restarts = [e for e in events if e["event"] == "restart"]
        counts = native["restart_counts"]
        require(
            len(counts) == len(restarts)
            and all(
                type(n) is int
                and type(event.get("count_before")) is int
                and type(event.get("count_after")) is int
                and n == event["count_after"] == event["count_before"] + 1
                for n, event in zip(counts, restarts, strict=True)
            ),
            "G1 restart counts do not match the authenticated native restart sequence",
        )
        diagnostic = _admission_refusal(
            rec, entry["ended"], row, pairs, events, unfinished
        )
        if diagnostic is not None:
            result["admission_failure"] = diagnostic
        result["host_release_evidence"] = native
    if row is None:
        require(
            not {
                "regression",
                "first_row_sha256",
                "first_producer",
                "first_eval_id",
                "metrics",
                "gate",
            }.intersection(rec),
            "C0 claims scientific output without a committed dedicated row",
        )
        require(
            isinstance(rec.get("cause"), str)
            and rec["cause"].strip()
            and (bool(rec.get("failed_during")) or rec["cause"] in entry["ended"]),
            "zero-spend claim lacks its terminal stage or cause",
        )
        if "evaluator_inputs_sha256" in rec:
            _reproduce(material, None, frozen, receipt=rec, compare=False)
        result["attempts"] = _attempt_evidence(material, None, events)
        result["unfinished_restart"] = unfinished
    if served:
        require(
            rec["disposition"] != "complete" and row is None,
            "a served row is claimed as a fresh payment",
        )
        result["served"] = None
        result["served_reported_by_c0"] = True
        result["disposition"] = "ineligible_cache_claim"
        return result
    if row is None:
        require(
            rec["disposition"] != "complete"
            and "regression" not in rec
            and "first_row_sha256" not in rec,
            "C0 claims a result absent from the dedicated ledger",
        )
        result["disposition"] = "no_paid_row"
        return result

    # The original producing invocation must name this one paid row. Do not
    # substitute an earlier search, another ledger or the reopened D1 copy.
    require(
        charge == 1
        and entry["search_id"] == rec["search_id"] == ident.search_id
        and rec["base_sha256"] == material.base.sha256
        and rec["d1_run_id"] == material.base.record["run_id"]
        and rec["base_case_id"] == material.physical.binding.base_case_id
        and entry["manifest_sha256"] == rec["manifest_sha256"] == ident.manifest_sha256
        and rec["settings_sha256"] == settings_hash
        and rec["variables_sha256"] == ident.variables_sha256,
        "C0 and the physical identity disagree",
    )
    stored = parse_variables(_held_json(evidence, directory / "variables.json"))
    require(
        same(stored.as_json(), material.physical.variables.as_json()),
        "stored operating-point variables differ",
    )
    _row_identity(row, material, frozen, rec)
    result.update(
        row=row,
        row_sha256=row_sha(row),
        stages=_stages(row, material),
        attempts=_attempt_evidence(material, row, events),
    )
    checked = _reproduce(
        material,
        row,
        frozen,
        receipt=rec,
        stages=result["stages"],
        compare="regression" in rec,
    )
    if row["gate"]["status"] == "ok":
        capex = row["metrics"]["capex_MUSD"]
        result["capex"] = {
            "status": "unavailable" if capex is None else "estimated_from_row",
            "value_MUSD": capex,
            "flags": row["e2_flags"].get("capex_MUSD", []),
        }
    if "regression" not in rec:
        require(
            rec["disposition"] != "complete",
            "C0 claims completion without its comparison",
        )
        result["disposition"] = "paid_without_a_completed_comparison"
        return result
    require(
        "first_row_sha256" in rec and rec.get("served") is False,
        "C0 comparison lacks its paid row receipt",
    )
    require(
        same(checked, rec["regression"]),
        "C0 comparison does not reproduce from native row and D1 producer",
    )
    # Keep the original C0 comparison untouched. Its existing basis text is also
    # where the owner-facing report distinguishes the draw from the final product.
    pin = material.plan.gate_inputs.pin
    product = material.plan.gate_inputs.product
    basis = checked["basis"]
    if pin is not None and pin.stream != product.stream:
        observed = row["gate"]["hidden"]["purity_spec_met"]
        fraction = (
            None
            if row["raw"] is None
            else row["raw"]["product"][f"x_{product.component.lower()}"]
        )
        basis += (
            f" Stage 1 records {observed!r} for the {pin.component} purity specification "
            f"on the {pin.stream} column draw, with a signed target of {pin.value:g} mol fraction. "
            f"The ledger omits the numeric draw fraction. The separate S15 {product.stream} "
            f"product fraction of {product.component} is {fraction!r}."
        )
    result["regression"] = {**checked, "basis": basis}
    if rec["disposition"] == "complete":
        require(
            row["gate"]["status"] == "ok"
            and checked["complete"] is True
            and checked["rows"]
            and not checked["missing"]
            and not checked["failed"]
            and not checked["d1_differences"],
            "C0 completion contradicts the comparison admission rule",
        )
        result.update(purpose_met=True, exit_code=0, disposition="complete_comparison")
    elif row["gate"]["status"] != "ok":
        result["disposition"] = "paid_stage1_failure"
    elif not checked["complete"]:
        result["disposition"] = "paid_incomplete_comparison"
    elif checked["d1_differences"]:
        result["disposition"] = "paid_d1_difference_for_review"
    else:
        result["disposition"] = "paid_with_operational_failure"
    return result


def run_first_e1(context, qualified, make_session):
    """Spend at most one admitted paid row through the ordinary scoped E1 entry."""
    host_phase(context, "live")
    from sketch2sim.optim import m2_driver

    require(
        type(qualified) is _Qualified
        and qualified.custody is context.locks
        and qualified.registration_uuid == context.registration["registration_uuid"]
        and not qualified.consumed,
        "foreign or already-consumed first-E1 qualification",
    )
    material = qualified.admission
    check_material(material, context)
    require(
        qualified.activation.acquire(blocking=False),
        "already-consumed first-E1 qualification",
    )

    def registered_session(copy_path):
        # Neither source paths nor COM factories come from an invocation argument.
        expected = (
            material.folder.path / "m2_work" / material.folder.run_id / "base.hsc"
        )
        require(copy_path == expected, "E1 requested an unregistered working copy")
        host_phase(context, "live")
        session = make_session(base=material.base, copy_path=copy_path, log=None)
        require(
            isinstance(session, m2_driver.M2Session)
            and session.working == expected
            and session.accepted is material.base,
            "host supplied an unregistered G1 session",
        )
        sys.modules[HOST_MODULE].check_session(context, session)
        return session

    native_code = m2_driver.run_first_e1_owner(
        material, registered_session, host_context=context
    )
    host_phase(context, "live")
    result = _terminal(context, material, context.locks)
    require(
        type(native_code) is int and native_code == result["exit_code"],
        "E1 return code disagrees with its committed C0 and ledger",
    )
    host_phase(context, "live")
    return result


def verify_first_e1(context, result):
    """The supervisor rebuilds the committed scientific result in its own context."""
    host_phase(context, "closeout")
    from sketch2sim.optim import m2_driver

    prior = context.historical_receipt
    folder, pin = inputs(context, prior)
    material = m2_driver.inspect_first_e1_owner(
        pin, prior, folder, context.locks, host_context=context
    )
    check_material(material, context)
    rebuilt = _terminal(context, material, context.locks)
    require(
        same(rebuilt, result),
        "scientific worker output differs from the independent closeout",
    )
    host_phase(context, "closeout")
    return rebuilt


if __name__ == "__main__":
    raise SystemExit(
        "The first E1 scientific worker requires its registered owner host."
    )
