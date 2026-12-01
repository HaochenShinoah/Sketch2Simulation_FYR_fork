"""Scientific callbacks for one cs4 D1 conditioning and file-persistence experiment.

The owner supervisor supplies an already opened case, locked inputs, the event
journal and deadlines. This module neither launches HYSYS nor opens a case.
"""

from __future__ import annotations

import ast
import hashlib
import json
import math
import os
import re
import sys
from collections import defaultdict, deque
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from types import ModuleType, SimpleNamespace
from uuid import UUID

PROFILE = "run6-cs4-d1-conditioned-persistence-v1"
D1_VERSION = "m1-d1-3-cs4-conditioned-reopen"
# Ordered native read signatures on a passing cs4 stage-1 gate, from R4's
# protocol/run4.jsonl and independently checked with both Run 6 memory openings.
GATE_READ_COUNT = 181
GATE_ROSTER_SHA = "edda3aedb711ce9e95f5e329445f6f96efa765933f97fe2de303f8982da15d62"
ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "tools/hysys_probes/results"
D0_HASH = "1d0309f90da040c129aa1d8cbb02d95675ec804fce34b134bf6a3fa21f6aca20"
P16_HASH = "7e2160c545fc4639c91d114e0982b6bf3a0890fda8aaf3a499f9a6cc6dc4027e"
SCIENCE_INPUT_PINS = {
    "case": D0_HASH,
    "d0": "b493803617efa96e179033f28e07265d34043b216d957e93650e7ea902a39197",
    "manifest": "814c500fea14f987134d74ca192b7da24d7f2cfd01ddfc865f7556dbfea07b07",
    "completion": "06ac351393b8538b8b1cc64d71b2a474947a838ecc30fc6b999c3226824312d8",
    "basis": "2b8d5a87ea8430353b5fba3948a0001380b7b5df2aac5b1b0e2b34387d00ea4b",
    "register": "67b4ea56fbbfda9eb3839149a4e292ecb59261de201f91ee1495dbe7e9c99f9b",
    "workbook": "7d6eb14088fc4e0a62ca0c52183b52756fe3a8590aa64eda3c300583628973cf",
    "registry": "3b00a545bfb650ee0ea4b411ac6bb3dd07ff6b9519183b8c646a88014c3ec64d",
}
HELPER_PINS = {
    "run4_source": "a1dca53c36df0b9119540cefc64e3f56265a2a1039533f0613f11cb09430e8f0",
    "run5_source": "ce5c5a21df0853d97e141a1cb98098394492afcb4177fd722d85e99d7f2be186",
    "p16_source": "332a3d9b5f3ab216f6f87397f6d174c75ed488af83c4708f80b1e1081b0bb972",
    "p16_journal": "5618dbf3f3aabee770090027a6037910d7cd7e8202b0bddcf56cd3b1c4f2bdf2",
}
BEDS = ("R-101 Bed 1", "R-101 Bed 2")
RECYCLES = ("RCY-1", "RCY-2")
COMPONENTS = ("Toluene", "Hydrogen", "Methane", "Benzene")
IDENTITY_KEYS = ("device", "file_id", "size", "mtime_ns", "sha256")
INPUTS = (
    "case",
    "d0",
    "basis",
    "register",
    "manifest",
    "completion",
    "workbook",
    "registry",
)


class ScienceStop(ValueError):
    """A failed operating gate (7), procedural interruption (9) or incomplete evidence (10)."""

    def __init__(self, message, code=10):
        super().__init__(message)
        self.code = code


def require(ok, message, code=10):
    if not ok:
        raise ScienceStop(message, code)


def number(value):
    return type(value) in (int, float) and math.isfinite(value) and value != -32767


def same(left, right):
    """Compare serialized scientific evidence, preserving boolean/numeric distinctions."""
    return json.dumps(left, sort_keys=True, allow_nan=False) == json.dumps(
        right, sort_keys=True, allow_nan=False
    )


def digest(body):
    return hashlib.sha256(body).hexdigest()


def file_identity(stream):
    st = os.fstat(stream.fileno())
    return {
        "device": st.st_dev,
        "file_id": st.st_ino,
        "size": st.st_size,
        "mtime_ns": st.st_mtime_ns,
    }


def read_bytes(path, expected, declared=None):
    path = Path(path)
    with path.open("rb") as stream:
        before = file_identity(stream)
        body = stream.read()
        observed = dict(**file_identity(stream), sha256=digest(body))
    require(
        all(observed[k] == v for k, v in before.items()),
        f"Changed during reading: {path}",
    )
    require(observed["sha256"] == expected, f"Wrong content digest: {path}")
    if declared is not None:
        require(
            all(
                type(declared.get(k)) is type(v) and declared[k] == v
                for k, v in observed.items()
            ),
            f"Wrong registered file identity: {path}",
        )
    return body


def content(context, name):
    item = context["materials"][name]
    return read_bytes(item["path"], HELPER_PINS.get(name, item["sha256"]), item)


def identity(item):
    require(isinstance(item, dict), "Missing case identity")
    for key in IDENTITY_KEYS[:-1]:
        require(
            type(item.get(key)) is int and item[key] >= 0,
            "Incomplete case identity: " + key,
        )
    require(item["file_id"] > 0 and item["size"] > 0, "Empty or unidentifiable case")
    value = item.get("sha256")
    require(
        isinstance(value, str)
        and len(value) == 64
        and all(c in "0123456789abcdef" for c in value),
        "Missing case SHA-256",
    )
    return {key: item[key] for key in IDENTITY_KEYS}


def binding(context, phase):
    require(
        context["profile"] == PROFILE
        and context["phase"] == phase
        and phase in ("producer", "reopened"),
        "Wrong Run 6 operating phase",
    )
    reg = context["registration_uuid"]
    require(str(UUID(reg)) == reg, "Invalid Run 6 registration")
    attempt = Path(context["attempt_dir"]).resolve()
    d1dir = Path(context["d1_dir"]).resolve()
    require(
        attempt == ROOT / "runs/m1_cs4/run6"
        and d1dir.parent == attempt.parent / "d1"
        and d1dir.name == context["d1_run_id"]
        and re.fullmatch(r"[0-9]{8}T[0-9]{6}Z-[0-9a-f]{6}", d1dir.name),
        "Unexpected D1 output tree",
    )
    opened = Path(context["opened_path"]).resolve()
    expected = attempt / (
        "d0_copy.hsc" if phase == "producer" else "persistence/reopen_check.hsc"
    )
    require(
        opened == expected
        and Path(context["reference_copy"]).resolve()
        == attempt / "probe16_reference.json",
        "Unexpected scientific opening or reference copy",
    )
    observed, source = (
        identity(context[k]) for k in ("open_identity", "source_case_identity")
    )
    require(
        observed["sha256"] == source["sha256"]
        and observed["size"] == source["size"]
        and (observed["device"], observed["file_id"])
        != (source["device"], source["file_id"]),
        "Opening does not identify a distinct copy of the registered source",
    )
    if phase == "producer":
        require(
            source["sha256"] == D0_HASH
            and source == identity(context["materials"]["case"]),
            "Producer did not open the registered completed D0 case",
        )
    return {
        "profile": PROFILE,
        "registration_uuid": reg,
        "phase": phase,
        "d1_run_id": d1dir.name,
        "d1_dir": str(d1dir),
        "opened_path": str(opened),
        "open_identity": observed,
        "source_case_identity": source,
        "saved_case_path": str(d1dir / "base.hsc"),
    }


@lru_cache(maxsize=1)
def run5_helpers(body):
    require(
        digest(body) == HELPER_PINS["run5_source"], "Run 5 scientific helpers changed"
    )
    # Its signed module contains definitions and literals only, with native entry fenced by __main__.
    module = ModuleType("_run6_pinned_run5_science")
    sys.modules[module.__name__] = module
    exec(compile(body, "signed Run 5 scientific helpers", "exec"), module.__dict__)  # noqa: S102
    return module


@lru_cache(maxsize=1)
def run4_helpers(body):
    """Select the invariant reader and pure checks. No prior run profile or entry is executed."""
    from sketch2sim.optim import basis_check, completion_exec, gate
    from sketch2sim.optim import specification as sp
    from sketch2sim.optim import specification_exec as sx
    from sketch2sim.optim.hysys import SessionTimeout

    require(
        digest(body) == HELPER_PINS["run4_source"], "Run 4 validation helpers changed"
    )
    wanted = {
        "recheck",
        "validation",
        "finite_number",
        "diagnostic_json",
        "reactor_evidence",
        "stage1_hidden",
        "stage1_shape",
        "checked_gate_observations",
        "numeric_gate_read",
        "GateReadback",
        "Refusal",
        "Exit",
        "checked_held_stoichiometry",
    }
    from enum import IntEnum

    namespace = {
        "basis_check": basis_check,
        "completion_exec": completion_exec,
        "gate": gate,
        "sp": sp,
        "sx": sx,
        "SessionTimeout": SessionTimeout,
        "json": json,
        "math": math,
        "defaultdict": defaultdict,
        "deque": deque,
        "IntEnum": IntEnum,
    }
    nodes = []
    for node in ast.parse(body).body:
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)) and node.name in wanted:
            nodes.append(node)
        if (
            isinstance(node, ast.Assign)
            and len(node.targets) == 1
            and isinstance(node.targets[0], ast.Name)
        ) and node.targets[0].id in ("INVARIANTS", "KINETICS"):
            namespace[node.targets[0].id] = ast.literal_eval(node.value)
    from sketch2sim.optim import spec_manifest

    namespace["spec_manifest"] = spec_manifest
    exec(  # noqa: S102 — only the listed definitions from the pinned source
        compile(ast.Module(body=nodes, type_ignores=[]), "signed Run 4 checks", "exec"),
        namespace,
    )
    require(wanted <= namespace.keys(), "Missing signed Run 4 validation helper")
    return SimpleNamespace(**namespace)


@dataclass
class Reference:
    probe: dict
    targets: dict
    hot: dict
    record: dict


def reference(context, r5):
    path = Path(context["reference_copy"]).resolve()
    for name in (
        "probe11_cs4_oracle.hsc",
        "probe16_cs4_oracle.hsc",
        "probe16_cs4_oracle.json",
    ):
        original = RESULTS / name
        require(
            path != original.resolve() and not path.samefile(original),
            "Protected original supplied as numerical input",
        )
    record = json.loads(read_bytes(path, P16_HASH))
    require(
        record["stamp"] == "20261129_203638"
        and record["script_sha256"] == HELPER_PINS["p16_source"],
        "Unexpected P16 numerical reference",
    )
    p = record["snapshot"]
    bands = record["acceptance_tolerance"]["per_reading"]["tightened"]
    labels = ["conversion", *("bed_exit_T_C:" + b for b in BEDS)]
    for stream in p["streams"]:
        labels.extend(f"stream:{stream}:{k}" for k in ("T_C", "P_kPa", "F_kgmole_h"))
        labels.extend(f"stream:{stream}:flow:{k}" for k in COMPONENTS)
    labels.extend("duty_kW:" + k for k in p["duties_kW"])
    flat = r5.flatten(p)
    targets = {}
    for label in labels:
        key = r5.key_for(label)
        values, saved = bands[key]["values"], flat[key]
        require(
            key not in targets
            and isinstance(values, list)
            and len(values) == bands[key]["n"] == 9
            and all(number(x) for x in values)
            and number(saved)
            and saved == values[0] == bands[key]["oracle"],
            "Incomplete or inconsistent P16 anchor: " + key,
        )
        width = max(abs(x - saved) for x in values)
        require(
            width == bands[key]["max_abs_from_oracle"], "Inconsistent P16 band: " + key
        )
        targets[key] = {
            "label": label,
            "saved": saved,
            "first_return": values[1],
            "band": width,
        }
    require(
        set(targets) == set(flat)
        and len(targets) == 208
        and sum(t["band"] == 0 for t in targets.values()) == 55,
        "Incomplete P16 acceptance roster",
    )
    history = [json.loads(s) for s in content(context, "p16_journal").splitlines()]
    events = [
        e
        for e in history
        if e.get("step") == "8.warm"
        and e.get("block") in ("8.move.tightened.1.1", "8.move.tightened.1.2")
    ]
    require(
        len(events) == 2
        and [e["value"] for e in events] == [605, 600]
        and all(
            e["round"] == 1 and e["kind"] == "T" and e["setting"] == "sensitivity 1"
            for e in events
        )
        and [e["at_oracle_inputs"] for e in events] == [False, True],
        "P16 hot/return ordering differs",
    )
    for lab in ("conversion", *BEDS):
        key = "conversion" if lab == "conversion" else f"bed/{lab}/T_out_C"
        observations = [
            event["conversion"] if lab == "conversion" else event["exits"][lab]
            for event in events
        ]
        require(
            number(observations[0]) and observations[1] == targets[key]["first_return"],
            "Missing P16 hot reading or unmatched first return",
        )
    return Reference(p, targets, events[0], record)


def differences(value, target, band):
    delta = value - target if number(value) else None
    return {
        "target": target,
        "signed_delta": delta,
        "distance": abs(delta) if delta is not None else None,
        "within": abs(delta) <= band if delta is not None else None,
    }


def comparison(snapshot, refs, r5):
    flat = r5.flatten(snapshot)
    rows = []
    for key, t in refs.targets.items():
        value = flat.get(key)
        row = {
            "key": key,
            "label": t["label"],
            "observed": value if number(value) else None,
            "raw": value,
            "band": t["band"],
        }
        unavailable = snapshot.get("unavailable_readings", {}).get(key)
        if not number(value) and unavailable:
            row.update(source=unavailable["source"], raw=unavailable["raw"])
        for k in ("saved", "first_return"):
            row[k] = differences(value, t[k], t["band"])
        rows.append(row)
    return rows


def margins(exits):
    return {
        bed: 655.0 - value if number(value) else None
        for bed, value in ((bed, exits.get(bed)) for bed in BEDS)
    }


def flow_source(name):
    return f"Flowsheet.MaterialStreams.Item({name!r}).MolarFlow.GetValue('kgmole/h')"


def valid_flow(raw):
    # Both finite HYSYS unknown sentinels are genuine, readable control results.
    return type(raw) in (int, float) and math.isfinite(raw)


def sweep_evidence(snapshot, controls, r5):
    """Validate the final P16 sweep without borrowing any of the primary flow sensors."""
    actual = snapshot.get("unknown_streams")
    observed = snapshot.get("unknown_stream_flow_reads", {})
    streams = snapshot.get("streams", {})
    errors = {}
    if (
        not isinstance(actual, list)
        or not isinstance(observed, dict)
        or not isinstance(streams, dict)
        or not streams
        or set(observed) != set(streams)
    ):
        errors["unknown_streams"] = (
            "Flowsheet.MaterialStreams.Names / final MolarFlow sweep",
            actual,
            "Incomplete final material stream sweep",
        )
    if isinstance(observed, dict):
        for name, row in observed.items():
            source = flow_source(name)
            raw = row.get("raw") if isinstance(row, dict) else None
            if (
                not isinstance(row, dict)
                or row.get("source") != source
                or not valid_flow(raw)
            ):
                errors["unknown_streams/" + name] = (
                    source,
                    raw,
                    "Unavailable final stream flow",
                )
    if not errors:
        unknown = sorted(
            n for n, row in observed.items() if not r5.available(row["raw"])
        )
        if not same(actual, unknown):
            errors["unknown_streams"] = (
                "Flowsheet.MaterialStreams / final MolarFlow sweep",
                actual,
                "Unknown stream names contradict the final individual readings",
            )
    for key, (source, raw, message) in errors.items():
        controls.setdefault("read_errors", {})[key] = {
            "source": source,
            "raw": raw,
            "error": message,
            "disconnected": False,
        }


def snapshot_errors(snapshot, controls):
    col = snapshot.get("column", {})
    sources = {
        "active": "T-101 ColumnFlowsheet.ActiveSpecifications.Names",
        "products_known": "T-101 product streams' MolarFlow.GetValue('kgmole/h')",
    }
    active = col.get("active")
    valid = {
        "active": isinstance(active, list)
        and all(isinstance(n, str) and n for n in active),
        "products_known": type(col.get("products_known")) is bool,
    }
    for field, good in valid.items():
        if not good:
            value = col.get(field)
            controls.setdefault("read_errors", {}).setdefault(
                field,
                {
                    "source": sources[field],
                    "raw": value,
                    "error": "Unavailable required native reading",
                    "disconnected": False,
                },
            )


def final_product_reads(raw, known, r5):
    require(
        isinstance(raw, dict)
        and raw
        and set(raw) <= {"Benzene Product", "Drum Gas", "Column Bottoms"}
        and all(type(v) in (int, float) and math.isfinite(v) for v in raw.values()),
        "Missing or unreadable individual T-101 product-flow reading",
    )
    if all(r5.available(v) for v in raw.values()):
        require(
            len(raw) == 3 and known is True,
            "Incomplete or contradictory positive T-101 product read",
        )
    else:
        require(known is False, "Unknown product flow was reported as known")


def survey(plant, case, label, refs, r5, log):
    snapshot, controls = plant.snapshot(case, label)
    snapshot_errors(snapshot, controls)
    sweep_evidence(snapshot, controls, r5)
    readings = comparison(snapshot, refs, r5)
    raw_active = snapshot.get("column", {}).get("active")
    invalid_active = "active" in controls.get("read_errors", {})
    comparable = (
        {**snapshot, "column": {**snapshot.get("column", {}), "active": []}}
        if invalid_active
        else snapshot
    )
    problems = r5.baseline_problems(comparable, refs, controls)
    if invalid_active:
        for item in problems:
            if item["field"] == "column active":
                item["observed"] = raw_active
    field = {
        "snapshot": snapshot,
        "controls": controls,
        "readings": readings,
        "problems": problems,
        "counts": {k: r5.counts(readings, k) for k in ("saved", "first_return")},
    }
    beds = snapshot.get("reactor", {}).get("beds", {})
    field["bed_margins_C"] = margins({b: beds.get(b, {}).get("T_out_C") for b in BEDS})
    log(label, field)
    errors = controls.get("read_errors", {})
    require(
        not errors and field["counts"]["saved"]["missing"] == 0,
        "Incomplete " + label + " survey",
        9 if any(e.get("disconnected") for e in errors.values()) else 10,
    )
    final_product_reads(
        snapshot["column"].get("product_flow_reads"),
        snapshot["column"].get("products_known"),
        r5,
    )
    return field


def make_inputs(context):
    from sketch2sim.optim import spec_manifest
    from sketch2sim.optim import specification as sp
    from sketch2sim.optim.completion_run import read_block
    from sketch2sim.optim.design_basis import load_design_basis
    from sketch2sim.optim.hysys.com_facts import load_registry
    from sketch2sim.optim.register import load_register
    from sketch2sim.optim.settings import loader
    from sketch2sim.optim.settings.catalogue import UTILITY_RULES

    paths = {k: Path(context["materials"][k]["path"]) for k in INPUTS}
    hashes = {k: context["materials"][k]["sha256"] for k in INPUTS}
    require(
        hashes == SCIENCE_INPUT_PINS,
        "Unregistered cs4 source, design input, workbook or registry",
    )
    # The host holds these inputs throughout all their path-based consumers.
    for key in INPUTS:
        content(context, key)
    completion = spec_manifest.load_json(paths["completion"])
    rest = spec_manifest.load_json(paths["manifest"])
    block = read_block(completion)
    spec_manifest.check_completion(
        spec_manifest.parse_specification(rest),
        beds=block.beds,
        tears=block.recycles,
        energy_units=block.energy_units,
    )
    manifest = spec_manifest.assemble(rest, completion)
    d0 = spec_manifest.load_json(paths["d0"])
    basis = load_design_basis(paths["basis"])
    register = load_register(paths["register"])
    utilities = {
        row.get("utility"): {
            "hysys_utility_tag": row.get("hysys_utility_tag"),
            "needs_tag": UTILITY_RULES[row.get("utility")].needs_tag,
        }
        for row in loader.read_workbook(paths["workbook"]).wide["tbl_utilities"]
    }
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
        plan.inputs["base_key_inputs"]["d1_version"] == D1_VERSION, "Wrong D1 procedure"
    )
    r5 = run5_helpers(content(context, "run5_source"))
    refs = reference(context, r5)
    oracle = sp.oracle_match_inputs(refs.record)
    off_roster = set(
        refs.record["acceptance_tolerance"]["per_reading"]["tightened"]
    ) - set(refs.targets)
    require(
        not oracle.bad
        and len(off_roster) == 22
        and set(oracle.unmapped) == off_roster
        and len(oracle.readings) == 208
        and all(
            oracle.readings[t["label"]] == t["saved"]
            and oracle.tolerances[t["label"]] == t["band"]
            for t in refs.targets.values()
        ),
        "D1 and P16 reference roster differ",
    )
    r4 = run4_helpers(content(context, "run4_source"))
    return SimpleNamespace(
        paths=paths,
        hashes=hashes,
        plan=plan,
        d0=d0,
        basis=basis,
        register=register,
        refs=refs,
        r5=r5,
        r4=r4,
        oracle=oracle,
        reference_copy=Path(context["reference_copy"]),
    )


def plant_for(data, context, log):
    path = Path(context["materials"]["p16_source"]["path"])
    content(context, "p16_source")
    probe = data.r5.new_reference_module(path, log)
    trigger = {}
    last_products = {}
    last_sweep = {}

    def read_control_flow(fs, name, record):
        try:
            raw = probe.safe(
                lambda: fs.MaterialStreams.Item(name).MolarFlow.GetValue("kgmole/h")
            )
        except data.r5.DiagnosticStop as err:
            record[name] = {"error": str(err)}
            raise
        record[name] = raw
        return raw

    def product_check(fs):
        # This short-circuit control is independent of each primary P16 sensor.
        if isinstance(fs, data.r5.ReadView):
            fs = fs.recording("product_control")
        last_products.clear()
        for name in probe.COLUMN_PRODUCTS:
            value = read_control_flow(fs, name, last_products)
            if not valid_flow(value):
                return {"error": "Unreadable product flow for " + name, "raw": value}
            if not data.r5.available(value):
                return False
        return True

    def unknown_streams(fs):
        # P16 checks every named total once, in collection order, then sorts the unknowns.
        if isinstance(fs, data.r5.ReadView):
            fs = fs.recording("unknown_streams")
        last_sweep.clear()
        return sorted(
            name
            for name in probe.names(fs.MaterialStreams)
            if not data.r5.available(read_control_flow(fs, name, last_sweep))
        )

    def attach_flow_reads(snapshot):
        snapshot["unknown_stream_flow_reads"] = {
            name: {"source": flow_source(name), "raw": raw}
            for name, raw in last_sweep.items()
        }
        if "column" in snapshot:
            snapshot["column"]["product_flow_reads"] = dict(last_products)

    signed_snapshot = probe.snapshot

    def observed_snapshot(case, comps, label):
        snapshot = signed_snapshot(case, comps, label)
        attach_flow_reads(snapshot)
        return snapshot

    probe.products_known = product_check
    probe.unknown_streams = unknown_streams
    probe.snapshot = observed_snapshot

    def conditional(case, label):
        fs = case.Flowsheet
        cf = fs.Operations.Item(probe.COLUMN).ColumnFlowsheet
        trigger.clear()
        raw = probe.safe(lambda: cf.CfsConverged)
        data.r5.live(probe)
        trigger.update(column_converged=raw, product_flows={})
        if type(raw) is not bool and not (number(raw) and raw in (0, 1, -1)):
            log("tower_trigger", {"label": label, **trigger})
            raise data.r5.DiagnosticStop(
                data.r5.Exit.INCOMPLETE,
                "Unreadable column flag before optional tower solve",
            )
        trigger["column_converged"] = bool(raw)
        for name in probe.COLUMN_PRODUCTS:
            value = probe.safe(
                lambda n=name: fs.MaterialStreams.Item(n).MolarFlow.GetValue("kgmole/h")
            )
            data.r5.live(probe)
            trigger["product_flows"][name] = value
            if type(value) not in (int, float) or not math.isfinite(value):
                log("tower_trigger", {"label": label, **trigger})
                raise data.r5.DiagnosticStop(
                    data.r5.Exit.INCOMPLETE, "Unreadable tower product flow: " + name
                )
        trigger["products_known"] = all(
            data.r5.available(v) for v in trigger["product_flows"].values()
        )
        log("tower_trigger", {"label": label, **trigger})
        if trigger["column_converged"] and trigger["products_known"]:
            return None
        ran = probe.column_run(cf, case.Solver, f"cf.Run() after the release ({label})")
        ran["after_release"] = {
            "converged": trigger["column_converged"],
            "products_known": trigger["products_known"],
        }
        return ran

    probe.column_follow_up = conditional

    class Plant(data.r5.Plant):
        def snapshot(self, case, label):
            last_products.clear()
            last_sweep.clear()
            snapshot, controls = super().snapshot(case, label)
            if "unknown_stream_flow_reads" not in snapshot:
                # P16 may have lost the connection partway through its final sweep.
                attach_flow_reads(snapshot)
            return snapshot, controls

        def move(self, case, target):
            trigger.clear()
            last_products.clear()
            try:
                row = super().move(case, target)
            except data.r5.DiagnosticStop as error:
                if hasattr(error, "observed_move"):
                    error.observed_move["tower_trigger"] = dict(trigger)
                    error.observed_move["product_flow_reads"] = dict(last_products)
                raise
            row["tower_trigger"] = dict(trigger)
            row["product_flow_reads"] = dict(last_products)
            return row

    return Plant(probe, log)


def timeouts():
    from sketch2sim.optim import specification as sp

    # Individual blocks from the reviewed D1 protocol. The host independently bounds
    # each science stage and sets the separate, run-specific maximum after review.
    return sp.D1Timeouts(
        read_s=120,
        tags_s=120,
        segments_s=330,
        reaction_set_s=120,
        writes_s=120,
        release_s=330,
        column_s=330,
        final_specs_s=330,
        recycle_settings_s=120,
        gate_s=120,
        save_s=120,
        save_wait_s=30,
        snapshot_s=120,
    )


def verify_move(row, target, r5):
    require(
        isinstance(row, dict)
        and row.get("checkpoint_reached") is True
        and row.get("held") is False
        and r5.move_complete(row, target),
        f"Incomplete heater checkpoint at {target} °C",
    )
    require(
        "column" in row and "release" in row and row["target_C"] == target,
        "A commanded heater setpoint differs from the registered move",
    )
    trigger = row["tower_trigger"]
    flows = trigger["product_flows"]
    require(
        set(flows) == {"Benzene Product", "Drum Gas", "Column Bottoms"}
        and all(type(x) in (float, int) and math.isfinite(x) for x in flows.values())
        and type(trigger["column_converged"]) is bool
        and trigger["products_known"] is all(r5.available(v) for v in flows.values()),
        "Missing pre-tower evidence",
    )
    final_product_reads(row.get("product_flow_reads"), row.get("products_known"), r5)
    needed = not (trigger["column_converged"] and trigger["products_known"])
    require(
        (row["column"] is not None) == needed,
        "Conditional tower solve contradicts pre-solve observations",
    )
    if needed:
        active = row["column"].get("active")
        require(
            isinstance(active, list) and all(isinstance(n, str) and n for n in active),
            "Unreadable active specifications after the conditional tower solve",
        )
        before = {
            "converged": trigger["column_converged"],
            "products_known": trigger["products_known"],
        }
        require(
            same(row["column"]["after_release"], before),
            "Conditional tower record has different initiating flags",
        )
    release = row["release"]
    require(
        all(
            number(release.get(k)) and release[k] >= 0
            for k in ("call_s", "idle_s", "total_s")
        ),
        "Missing observed release/idle times",
    )
    require(
        row["bed_margins_C"] == margins(row["exits"]),
        "Hot/return bed margin contradicts sensor",
    )


def condition(session, request, *, context, data, plant, log, stage, evidence_type):
    case = session.case
    require(
        request.registration_uuid == context["registration_uuid"]
        and request.run_id == context["d1_run_id"]
        and request.manifest_sha256 == data.plan.manifest_sha256
        and Path(request.opened_path).resolve()
        == Path(context["opened_path"]).resolve(),
        "Wrong D1 run or case at recycle-closure hook",
    )
    with stage("baseline", session):
        baseline = survey(plant, case, "baseline", data.refs, data.r5, log)
        verified_survey(baseline, data, operational=True)
    moves = []
    for label, target in (("hot", 605.0), ("return", 600.0)):
        with stage(label, session):
            try:
                row = plant.move(case, target)
            except data.r5.DiagnosticStop as err:
                raw = getattr(err, "observed_move", {"target_C": target})
                raw["bed_margins_C"] = margins(raw.get("exits", {}))
                if label == "hot":
                    raw["hot_vs_P16"] = data.r5.read_hot(raw, data.refs.hot)
                log(label + "_incomplete", data.r4.diagnostic_json(raw))
                raise ScienceStop(str(err), int(err.code)) from err
            row["bed_margins_C"] = margins(row.get("exits", {}))
            if label == "hot":
                row["hot_vs_P16"] = data.r5.read_hot(row, data.refs.hot)
            log(label + "_checkpoint", row)
            verify_move(row, target, data.r5)
            moves.append(row)
            if label == "return":
                returned = survey(plant, case, "returned", data.refs, data.r5, log)
                verified_survey(returned, data, operational=True)
    return evidence_type(
        request=request,
        baseline=baseline,
        hot_move=moves[0],
        return_move=moves[1],
        returned=returned,
    )


class Journal:
    """Observe D1's native gate-call records while the owner durably journals them."""

    def __init__(self, write, phase):
        self.write = write
        self.gate_block = "gate" if phase == "producer" else "reopened_gate"
        self.gate_reads = []
        self.held_reads = []
        self.closure_reads = []
        self.law_reads = {}
        self.partial = None
        self.previous = {}

    def interrupted(self, context, error):
        from sketch2sim.optim.specification import SpecificationError

        self.write(
            context["phase"] + "_d1_interrupted",
            {
                **event_identity(context),
                "error": type(error).__name__ + ": " + str(error),
                "complete": False,
                "gate_reads": self.gate_reads,
                "law_reads": self.law_reads,
                "held_stoichiometry_reads": self.held_reads,
                "partial": self.partial,
            },
        )
        if self.partial is None:
            return
        partial = self.partial
        require(
            partial.get("registration_uuid") == context["registration_uuid"]
            and partial.get("run_id") == context["d1_run_id"]
            and partial.get("phase") == context["phase"]
            and partial.get("opened_path") == context["opened_path"]
            and isinstance(partial.get("observations"), dict),
            "Partial D1 evidence does not identify the interrupted endpoint",
        )
        if isinstance(error, SpecificationError) and partial.get("failed_at") in (
            "law",
            "snapshot",
            "reactor_check",
            "comparison",
        ):
            raise ScienceStop(
                "Incomplete endpoint at " + partial["failed_at"] + ": " + str(error)
            ) from error

    def __call__(self, event, record):
        self.write(event, record)
        if event == "d1_endpoint_partial":
            self.partial = record
        if event != "d1":
            return
        if record.get("block") == self.gate_block:
            self.gate_reads.append(dict(record))
        use = record.get("use", "")
        if use == "kinetic_reaction.ReactantStoichCoefValue.get@after_end":
            self.held_reads.append([record.get("handle"), record.get("result")])
        if (
            use == "recycle.RecycleConvergence.get"
            and record.get("step") == "read"
            and record.get("block") in {"column:RCY-1", "column:RCY-2"}
        ):
            self.closure_reads.append(dict(record))
        member, _, tag = use.partition("@")
        if tag in ("producer_endpoint", "first_release", "reopened_endpoint"):
            group = self.law_reads.setdefault(tag, [])
            if member == "reaction_set.ActiveReactions.Names.get":
                group.append(dict(self.previous))
            group.append(dict(record))
        elif use == "reaction_set.name.get":
            earlier, _, which = self.previous.get("use", "").partition("@")
            if earlier == "pfr.ReactionSet.get" and which in self.law_reads:
                self.law_reads[which].append(dict(record))
        self.previous = record


def check_case(session, context, phase):
    stamp = binding(context, phase)
    require(
        session.case is not None
        and session.case_path is not None
        and Path(session.case_path).resolve() == Path(stamp["opened_path"]),
        "Scientific entry did not receive the case opened by its host",
    )
    return stamp


def output_files(d1dir):
    names = (
        "base.hsc",
        "d1_record.json",
        "gate_record.json",
        "spec_manifest.json",
        "match_report.json",
    )
    receipts = {}
    identities = set()
    for name in names:
        path = d1dir / name
        if path.is_file():
            with path.open("rb") as stream:
                info = os.fstat(stream.fileno())
                key = (info.st_dev, info.st_ino)
                require(
                    info.st_nlink == 1
                    and info.st_ino > 0
                    and key not in identities
                    and not (getattr(path.lstat(), "st_file_attributes", 0) & 0x400),
                    "Aliased or unidentifiable D1 output: " + name,
                )
                identities.add(key)
                start = file_identity(stream)
                result = digest(stream.read())
                require(
                    start == file_identity(stream) and start["size"] > 0,
                    "D1 output changed or empty: " + name,
                )
            receipts[name] = dict(**start, sha256=result)
    return receipts


def read_output(d1dir, items, filename):
    record = items[filename]
    return json.loads(read_bytes(d1dir / filename, record["sha256"], record))


def endpoint_operating(survey):
    """The repeated solver, column and recycle readings must still permit this endpoint."""
    mandatory = {
        "solver free",
        "solver idle",
        "complete converged case",
        "column converged",
        "column products known",
        "unknown streams",
    }
    mandatory.update(
        name + " " + field for name in RECYCLES for field in ("ignored", "converged")
    )
    failed = [p for p in survey["problems"] if p["field"] in mandatory]
    for p in failed:
        expected, observed = p["expected"], p["observed"]
        readable = (
            number(observed)
            if type(expected) is float
            else type(observed) is type(expected)
        )
        require(readable, "Missing endpoint operating read: " + p["field"])
    require(
        not failed,
        "Endpoint operating reads contradict the passed stage-1 gate: "
        + ", ".join(p["field"] for p in failed),
        7,
    )


def physical_endpoint(session, context, data, log, stage, phase, core, gate_reads):
    prefix = "producer" if phase == "producer" else "reopen"
    label = "producer_endpoint" if phase == "producer" else "reopen_controls"
    event = event_identity(context)
    with stage(label, session):
        survey_data = survey(
            plant_for(data, context, log),
            session.case,
            phase + "_physical_reads",
            data.refs,
            data.r5,
            log,
        )
        log(phase + "_survey", {**event, "survey": survey_data})
        endpoint_operating(survey_data)
    with stage(prefix + "_c31", session):
        validation, coverage = data.r4.validation(session, data, log)
        log(
            phase + "_c31_observed",
            {**event, "validator_report": validation, "coverage": coverage},
        )
    return {
        "core": core,
        "survey": survey_data,
        "validator_report": validation,
        "coverage": coverage,
        "gate_reads": gate_reads,
    }


def build_open_case(session, *, context, log, stage):
    from sketch2sim.optim import specification_exec as sx

    stamp = check_case(session, context, "producer")
    d1dir = Path(stamp["d1_dir"])
    with stage("d0_recheck", session):
        require(
            not d1dir.exists(), "A D1 output directory already exists for this attempt"
        )
        data = make_inputs(context)
        data.r4.recheck(session, data, log)
        plant = plant_for(data, context, log)
    recorder = Journal(log, "producer")
    payload = []

    def hook(current, request):
        require(
            current is session and not payload,
            "Duplicate conditioning or wrong native session",
        )
        evidence = condition(
            current,
            request,
            context=context,
            data=data,
            plant=plant,
            log=log,
            stage=stage,
            evidence_type=sx.ConditioningEvidence,
        )
        payload.append(evidence)
        return evidence

    opts = sx.CS4Conditioning(
        registration_uuid=context["registration_uuid"],
        opened_path=stamp["opened_path"],
        reference_copy=data.reference_copy,
        observe=hook,
    )
    try:
        result = sx.run_d1(
            session,
            data.plan,
            out_dir=d1dir,
            timeouts=timeouts(),
            log=recorder,
            conditioning=opts,
        )
    except Exception as error:
        recorder.interrupted(context, error)
        raise
    finally:
        # Capture before any further COM read or D1-to-host phase transition.
        artifacts = output_files(d1dir)
        log("d1_files_at_return", artifacts)
    if result.status != "ok":
        log(
            "producer_d1_stopped",
            {
                **event_identity(context),
                "status": result.status,
                "verdict": result.verdict,
                "failure_label": result.failure_label,
                "gate_reads": recorder.gate_reads,
                "law_reads": recorder.law_reads,
                "complete": False,
            },
        )
        if result.verdict == "incomplete" or result.base_case is not None:
            raise ScienceStop("D1 saved forensic bytes but its endpoint is incomplete")
        raise ScienceStop("D1 stopped before a stage-1-passing new base", 7)
    require(
        result.base_case is not None and Path(result.base_case) == d1dir / "base.hsc",
        "D1 returned the wrong saved base",
    )
    require(
        len(artifacts) == 5 and len(payload) == 1,
        "D1 did not produce its five files and one excursion",
    )
    gate = read_output(d1dir, artifacts, "gate_record.json")
    matched = read_output(d1dir, artifacts, "match_report.json")
    rec = read_output(d1dir, artifacts, "d1_record.json")
    core = {
        k: matched[k]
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
    require(
        recorder.partial is None,
        "D1 returned a complete producer outcome alongside partial evidence",
    )
    core.update(gate=gate, match_report=matched)
    gate_event(context, gate, recorder.gate_reads, log)
    log("producer_core_observed", {**event_identity(context), "core": core})
    report = {
        **stamp,
        **physical_endpoint(
            session, context, data, log, stage, "producer", core, recorder.gate_reads
        ),
        "law_reads": recorder.law_reads,
        "held_stoichiometry_reads": recorder.held_reads,
        "recycle_test_reads": recorder.closure_reads,
    }
    e = payload[0]
    report.update(
        conditioning={
            "baseline": e.baseline,
            "hot_move": e.hot_move,
            "return_move": e.return_move,
            "returned": e.returned,
        },
        d1_outputs=artifacts,
        first_release_law=rec.get("observed_law"),
        saved_case_sha256=artifacts["base.hsc"]["sha256"],
    )
    with stage("producer_evidence", session):
        verdict = verify_data(report, context, data)
        log(
            "producer_scientific_verdict",
            {
                **event_identity(context),
                "result": verdict,
                "report_sha256": report_sha(report),
            },
        )
    return report


def check_open_saved_case(session, *, context, log, stage):
    from sketch2sim.optim import specification_exec as sx

    stamp = check_case(session, context, "reopened")
    recorder = Journal(log, "reopened")
    with stage("reopen_endpoint", session):
        data = make_inputs(context)
        try:
            core = sx.observe_d1_endpoint(
                session,
                data.plan,
                registration_uuid=stamp["registration_uuid"],
                run_id=stamp["d1_run_id"],
                opened_path=stamp["opened_path"],
                reference_copy=data.reference_copy,
                phase="reopened",
                timeouts=timeouts(),
                log=recorder,
            )
        except Exception as error:
            recorder.interrupted(context, error)
            raise
        gate_event(context, core["gate"], recorder.gate_reads, log)
        require(
            core["gate"]["status"] == "ok",
            "Reopened case failed the fresh stage-1 gate",
            7,
        )
        require(
            recorder.partial is None,
            "D1 returned a complete reopened outcome alongside partial evidence",
        )
        log("reopened_core_observed", {**event_identity(context), "core": core})
    report = {
        **stamp,
        **physical_endpoint(
            session, context, data, log, stage, "reopened", core, recorder.gate_reads
        ),
        "law_reads": recorder.law_reads,
        "saved_case_sha256": stamp["source_case_identity"]["sha256"],
    }
    with stage("reopen_evidence", session):
        verdict = verify_data(report, context, data)
        log(
            "reopened_scientific_verdict",
            {
                **event_identity(context),
                "result": verdict,
                "report_sha256": report_sha(report),
            },
        )
    return report


def event_identity(context):
    return {
        k: str(context[k])
        for k in ("registration_uuid", "d1_run_id", "phase", "opened_path")
    }


def report_sha(report):
    body = (
        json.dumps(
            report,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=True,
            allow_nan=False,
        )
        + "\n"
    )
    return digest(body.encode("ascii"))


def verified_survey(section, data, *, operational):
    snap, controls = section["snapshot"], section["controls"]
    sweep_controls = {}
    sweep_evidence(snap, sweep_controls, data.r5)
    require(
        not controls.get("read_errors") and not sweep_controls,
        "Scientific controls were unreadable",
    )
    col = snap["column"]
    require(
        isinstance(col["active"], list)
        and all(isinstance(v, str) and v for v in col["active"]),
        "Unreadable T-101 active names",
    )
    final_product_reads(
        col.get("product_flow_reads"), col.get("products_known"), data.r5
    )
    rows = comparison(snap, data.refs, data.r5)
    require(
        same(section["readings"], rows)
        and all(number(row["observed"]) for row in rows),
        "Missing or inconsistent full 208-row comparison",
    )
    for target in ("saved", "first_return"):
        require(
            same(section["counts"][target], data.r5.counts(rows, target)),
            "Contradictory scientific counts",
        )
    problems = data.r5.baseline_problems(snap, data.refs, controls)
    require(
        same(problems, section["problems"]),
        "Control problems differ from physical observations",
    )
    for problem in problems:
        expected, observed = problem["expected"], problem["observed"]
        valid = (
            number(observed)
            if type(expected) is float
            else type(observed) is type(expected)
        )
        require(valid, "Unavailable fixed setting: " + problem["field"])
    require(
        same(
            section["bed_margins_C"],
            margins({b: snap["reactor"]["beds"][b]["T_out_C"] for b in BEDS}),
        ),
        "Reported margin differs from the two observed bed exits",
    )
    if operational:
        require(not problems, "Conditioning operating check did not pass", 7)
    return rows, problems


def native_law(law, rows, tag):
    """Corroborate each scientific law field with its new phase's native reading."""
    from sketch2sim.optim import specification as sp

    expected = {
        **sp.ORACLE_LAW_MEMBERS,
        **sp.ORACLE_LAW_VECTORS,
        "reactants": "Reactants.Names",
        "base_component": "BaseComponent",
        "basis_code": "Basis",
        "basis_units": "BasisUnits",
        "rate_units": "RateUnits",
        "phase": "ReactionPhase",
        "heat_of_reaction_value": "HeatOfReactionValue",
    }
    require(
        len(rows) == len(expected) + 6
        and all(
            isinstance(r, dict) and "result" in r and "error" not in r for r in rows
        ),
        "Missing native reads for " + tag,
    )

    def names(raw):
        return [raw] if isinstance(raw, str) else raw

    require(
        rows[0]["use"] == "reaction_set.name.get"
        and rows[0]["result"] == law["reaction_set"]
        and rows[1]["use"] == "reaction_set.ActiveReactions.Names.get@" + tag
        and same(names(rows[1]["result"]), law["active_reactions"]),
        "Active reaction set differs from its native reads",
    )
    for i, bed in enumerate(BEDS):
        attached, named = rows[-4 + 2 * i :][:2]
        require(
            attached["use"] == "pfr.ReactionSet.get@" + tag
            and attached["name"] == bed
            and attached["result"] is not None
            and named["use"] == "reaction_set.name.get"
            and named["result"] == law["bed_sets"][bed],
            "Missing native set attachment: " + bed,
        )
    by_use = {r["use"]: r for r in rows[2:-4]}
    require(len(by_use) == len(expected), "Duplicate fresh native law reading")
    for key, member in expected.items():
        r = by_use["kinetic_reaction." + member + ".get@" + tag]
        raw = names(r["result"]) if key == "reactants" else r["result"]
        declared = (
            law["heat_of_reaction_value"]
            if key == "heat_of_reaction_value"
            else law["law"][key]
        )
        require(
            same(raw, declared)
            and r["reaction"] == law["reaction"]
            and r["reaction_set"] == law["reaction_set"],
            "Observed law differs from native " + member,
        )
    require(
        law["law"]["basis"]
        == next(
            (
                name
                for name, n in sp.BASIS_CODES.items()
                if n == law["law"]["basis_code"]
            ),
            None,
        ),
        "Named rate basis differs from its observed code",
    )


def checked_law(law, stamp, data, when):
    from sketch2sim.optim import specification as sp

    expected_path = Path(stamp["opened_path"])
    require(
        law["run_id"] == stamp["d1_run_id"]
        and law["d0_run_id"] == data.d0["run_id"]
        and law["manifest_sha256"] == data.plan.manifest_sha256
        and law["completed_case_sha256"] == data.hashes["case"]
        and law["read_point"] == when
        and Path(law["case_path"]).resolve() == expected_path
        and number(law["heat_of_reaction_value"]),
        "Law observation does not identify this case, checkpoint, inputs and run",
    )
    actual = law["law"]
    expected = data.oracle.law
    require(
        isinstance(actual, dict) and set(actual) >= set(expected),
        "Incomplete kinetic law",
    )
    passed = True
    for key, target in expected.items():
        val = actual[key]
        if isinstance(target, (tuple, list)):
            require(
                isinstance(val, (tuple, list))
                and len(val) == len(target)
                and all(
                    bool(item) and isinstance(item, str)
                    if isinstance(wanted, str)
                    else number(item)
                    for item, wanted in zip(val, target, strict=True)
                ),
                "Incomplete law vector: " + key,
            )
        elif isinstance(target, str):
            require(isinstance(val, str) and val, "Missing law member: " + key)
        else:
            require(number(val), "Unobserved law member: " + key)
        if not sp.same_law_value(key, val, target):
            passed = False
    names = data.refs.record["basis"]["R-101"]
    require(
        isinstance(law["reaction_set"], str)
        and law["reaction_set"]
        and isinstance(law["reaction"], str)
        and law["reaction"]
        and isinstance(law["active_reactions"], list)
        and all(isinstance(x, str) and x for x in law["active_reactions"])
        and set(law["bed_sets"]) == set(BEDS)
        and all(isinstance(v, str) and v for v in law["bed_sets"].values()),
        "Incomplete fresh reaction/set membership",
    )
    return (
        passed
        and law["reaction_set"] == names["reaction_set"]
        and law["reaction"] == names["reaction"]
        and law["active_reactions"] == [names["reaction"]]
        and all(v == names["reaction_set"] for v in law["bed_sets"].values())
    )


def check_coverage(report, data):
    from sketch2sim.optim import basis_check

    model = report["validator_report"]
    basis_check.Report.model_validate_json(json.dumps(model, allow_nan=False))
    want = [
        {"path": str(data.paths[k]), "sha256": data.hashes[k]}
        for k in ("case", "d0", "basis", "register", "manifest", "completion")
    ]
    require(model["inputs"] == want, "C3.1 cites different inputs or digests")
    c = report["coverage"]
    require(
        isinstance(c["missing"], list)
        and not c["missing"]
        and isinstance(c["failed"], list),
        "Incomplete C3.1 evidence",
    )
    mandatory = set(data.r4.INVARIANTS) | {data.r4.KINETICS}
    checks = model["checks"]
    require(
        set(checks) == {entry.id for entry in data.register.entries}
        and all(checks.values()),
        "C3.1 left a registered check unreported",
    )
    omissions = {row["entry"] for row in model["not_checked"]}
    require(
        None not in omissions
        and omissions <= set(checks)
        and not mandatory.intersection(omissions),
        "A required C3.1 finding is unchecked",
    )
    for om in model["not_checked"]:
        group = checks[om["entry"]]
        require(
            om["what"] in basis_check.TRIGGERS
            and any(item["status"] != "passed" for item in group),
            "Unchecked C3.1 item contradicts its registered check",
        )
    stopped = False
    for name, group in checks.items():
        statuses = {item["status"] for item in group}
        require(
            "unknown" not in statuses
            and not (
                "not_checked" in statuses
                and (name in mandatory or name not in omissions)
            ),
            "Unreconciled C3.1 check for " + name,
        )
        stopped |= "stop" in statuses
    require(set(c["terms"]) == set(data.r4.INVARIANTS), "Missing C3.1 invariant group")
    failure = False
    for group, terms in data.r4.INVARIANTS.items():
        found = c["terms"][group]
        require(
            set(found) == terms and bool(model["checks"].get(group)),
            "Incomplete C3.1 terms: " + group,
        )
        for v in found.values():
            require(
                v["status"] in ("passed", "failed")
                and isinstance(v["detail"], str)
                and v["detail"],
                "Missing C3.1 term reading",
            )
            failure |= v["status"] == "failed"
    require(
        c["basis_unknown_accepted"] is True
        and data.register.get(data.r4.KINETICS).decision.covers(
            "basis_unknown",
            data.basis.reaction("HDA").kinetics.nominal_set.id,
            ["fitted_range"],
        )
        and c["rate_basis"] == data.basis.reaction("HDA").kinetics.rate_basis
        and any(
            x.get("trigger") == "basis_unknown" and x.get("status") == "accepted"
            for x in model["checks"][data.r4.KINETICS]
        ),
        "Missing approved kinetic-basis disposition",
    )
    reads = c["solved_bed_reads"]
    require(
        len(reads) == 2 and {x["bed"] for x in reads} == set(BEDS),
        "Incomplete physical C3.1 bed reads",
    )
    for row in reads:
        b = row["bed"]
        value = row.get("raw")
        require(
            row["member"] == "VoidFraction"
            and row["units"] == "1"
            and row["unit"] == data.basis.reaction("HDA").kinetics.reactor.unit_id
            and "error" not in row
            and number(value)
            and same(float(value), report["core"]["void_fractions"][b]),
            "Conflicting C3.1 and endpoint void read for " + b,
        )
        failure |= not 0 < value <= 1
    require(
        same(c["bed_void_fractions"], {r["bed"]: float(r["raw"]) for r in reads}),
        "C3.1 void map differs from the complete two-bed native measurement",
    )
    require(
        isinstance(c["mixer_energy_streams"], list)
        and isinstance(c["quench_consumers"], list),
        "Unreadable mixer connections",
    )
    failure |= bool(c["mixer_energy_streams"]) or c["quench_consumers"] != [
        "R-101 Quench Mixer"
    ]
    require(
        model["verdict"] in ("pass", "stop")
        and (model["verdict"] == "stop") == bool(c["failed"]),
        "Incomplete or conflicting C3.1 verdict",
    )
    require(
        (stopped or failure) == (model["verdict"] == "stop"),
        "C3.1 item statuses contradict the measured verdict",
    )
    return model["verdict"] == "pass"


def checked_gate_roster(rows, phase):
    block = "gate" if phase == "producer" else "reopened_gate"
    require(
        isinstance(rows, list)
        and len(rows) == GATE_READ_COUNT
        and all(
            isinstance(row, dict)
            and row.get("block") == block
            and "result" in row
            and "error" not in row
            for row in rows
        ),
        "Native stage-1 records do not identify this complete gate",
    )
    signatures = [
        {k: v for k, v in row.items() if k not in {"block", "result"}} for row in rows
    ]
    require(
        report_sha(signatures) == GATE_ROSTER_SHA,
        "Native stage-1 observations differ from the complete ordered roster",
    )


def gate_event(context, gate, rows, log):
    log(
        context["phase"] + "_gate_observed",
        {
            **event_identity(context),
            "gate": gate,
            "gate_read_count": len(rows),
            "gate_reads_sha256": report_sha(rows),
        },
    )
    if gate["status"] == "ok":
        checked_gate_roster(rows, context["phase"])


def check_core(report, stamp, data, rows):
    from sketch2sim.optim import specification as sp

    core = report["core"]
    gate = core["gate"]
    match = core["match_report"]
    require(data.r4.stage1_shape(gate, data.plan.gate_inputs), "Malformed stage-1 gate")
    require(
        gate["status"] == "ok" and gate["failure_label"] is None,
        "Operational D1.1 gate failed",
        7,
    )
    checked_gate_roster(report["gate_reads"], stamp["phase"])
    logged = SimpleNamespace(
        gate_reads=report["gate_reads"], last_native_failure_gate=None
    )
    data.r4.checked_gate_observations(gate, data.plan, logged)
    require(
        all(
            same(core[k], match[k])
            for k in (
                "registration_uuid",
                "run_id",
                "phase",
                "opened_path",
                "observed_law",
                "reactor_check",
                "reactor_inputs",
                "void_fractions",
            )
        ),
        "Contradictory endpoint reports",
    )
    require(
        core["phase"] == stamp["phase"]
        and core["registration_uuid"] == stamp["registration_uuid"]
        and core["run_id"] == stamp["d1_run_id"]
        and Path(core["opened_path"]).resolve() == Path(stamp["opened_path"]),
        "Observed endpoint identifies another phase, case or registration",
    )
    require(
        Path(match["oracle_record"]).resolve() == data.reference_copy.resolve()
        and Path(match["oracle_record_read"]["path"]).resolve()
        == data.reference_copy.resolve()
        and match["oracle_record_read"]["sha256"] == P16_HASH
        and match["oracle_keys_unmapped"] == list(data.oracle.unmapped)
        and match["oracle_readings_bad"] == list(data.oracle.bad),
        "Wrong or malformed endpoint reference",
    )
    tag = stamp["phase"] + "_endpoint"
    require(
        set(report["law_reads"])
        == ({"first_release", tag} if stamp["phase"] == "producer" else {tag}),
        "The law readback contains an unexpected operating phase",
    )
    native_law(core["observed_law"], report["law_reads"][tag], tag)
    law_ok = checked_law(core["observed_law"], stamp, data, tag)
    snap = match["snapshot"]
    raw = report["survey"]["snapshot"]
    require(
        snap["components"] == raw["components"] == list(COMPONENTS)
        and set(snap["beds"]) == set(BEDS)
        and set(core["void_fractions"]) == set(BEDS),
        "Missing bed or component identities",
    )
    for bed in data.plan.beds:
        b = bed.hysys_name
        s = snap["beds"][b]
        p = raw["reactor"]["beds"][b]
        require(
            s["planned_V_m3"] == bed.volume
            and all(
                number(s.get(k)) and number(p.get(k)) and s[k] == p[k]
                for k in ("V_m3", "L_m", "dP_kPa", "segments", "void_fraction")
            )
            and number(core["void_fractions"][b])
            and s["void_fraction"] == core["void_fractions"][b]
            and p["reaction_set"] == core["observed_law"]["bed_sets"][b],
            "Missing or contradictory measured bed geometry: " + b,
        )
        for key in (bed.inlet, bed.outlet):
            state = core["reactor_inputs"][key]
            ss = snap["streams"][key]
            require(
                same(state["flows"], ss["flows_kgmole_h"])
                and all(
                    number(state.get(k)) and state[k] == ss[k] for k in ("T_C", "P_kPa")
                )
                and number(state.get("molar_density"))
                and state["molar_density"] > 0,
                "Corrupted reactor inputs: " + key,
            )
    missing, failed = data.r4.reactor_evidence(data, core["reactor_check"], snap)
    require(not missing, "Incomplete two-bed reactor fixture")
    prediction = sp.reactor_check(data.plan.law, data.plan.beds, core["reactor_inputs"])
    require(
        same(prediction, core["reactor_check"]),
        "Reactor fixture not reproduced from the raw streams",
    )
    law = core["observed_law"]["law"]
    rebuilt = sp.match_report(
        snap,
        oracle=data.oracle.readings,
        tolerances=data.oracle.tolerances,
        record_exists=True,
        reactor=prediction,
        law=law,
        oracle_law=data.oracle.law,
        observed_bed_sets=core["observed_law"]["bed_sets"],
        expected_bed_sets={b: data.plan.set_name for b in BEDS},
    )
    for k in ("statistic", "record_exists", "reaction_set", "bed_sets", "verdict"):
        require(same(match[k], rebuilt[k]), "Stored oracle report contradicts raw " + k)
    for k in ("waits", "not_compared", "failed"):
        require(
            isinstance(match[k], list)
            and all(isinstance(v, str) for v in match[k])
            and same(sorted(match[k]), sorted(rebuilt[k])),
            "Stored oracle report contradicts raw " + k,
        )

    def registered_rows(compared):
        roster = {row["reading"]: row for row in compared}
        require(
            len(compared) == len(roster) == 208
            and set(roster) == set(data.oracle.readings),
            "Incomplete, repeated or unregistered core comparison",
        )
        return roster

    by_label = registered_rows(match["readings"])
    require(
        same(by_label, registered_rows(rebuilt["readings"])),
        "Stored oracle report contradicts its raw readings",
    )
    for row in rows:
        result = by_label[row["label"]]
        require(
            number(result["d1"])
            and result["d1"] == row["observed"]
            and result["oracle"] == row["saved"]["target"]
            and result["tolerance"] == row["band"]
            and result["distance"] == row["saved"]["distance"]
            and result["result"]
            == ("within" if row["saved"]["within"] else "failed: outside"),
            "Independent sensor survey disagrees with D1: " + row["label"],
        )
    return law_ok and not failed and match["verdict"] == "pass"


def check_producer(report, stamp, data):
    from sketch2sim.optim import spec_manifest
    from sketch2sim.optim import specification as sp

    s = report["conditioning"]
    require(
        set(s) == {"baseline", "hot_move", "return_move", "returned"},
        "Incomplete conditioning sequence",
    )
    for lab in ("baseline", "returned"):
        require(
            s[lab]["snapshot"]["label"] == lab,
            "Conditioning snapshot identifies another checkpoint",
        )
        verified_survey(s[lab], data, operational=True)
    for lab, t in (("hot_move", 605), ("return_move", 600)):
        verify_move(s[lab], t, data.r5)
    require(
        same(
            s["hot_move"]["hot_vs_P16"], data.r5.read_hot(s["hot_move"], data.refs.hot)
        ),
        "Hot observations not compared with P16",
    )
    native_law(
        report["first_release_law"],
        report["law_reads"]["first_release"],
        "first_release",
    )
    require(
        checked_law(
            report["first_release_law"], stamp, data, "after_first_release_quiescence"
        ),
        "D1's required first-release observed law did not match",
    )
    items = report["d1_outputs"]
    directory = Path(stamp["d1_dir"])
    require(
        same(items, output_files(directory)) and len(items) == 5,
        "Original D1 saved case or scientific outputs differ",
    )
    record = read_output(directory, items, "d1_record.json")
    try:
        data.r4.checked_held_stoichiometry(
            data,
            record,
            SimpleNamespace(
                held_stoichiometry_reads=report["held_stoichiometry_reads"]
            ),
        )
    except data.r4.Refusal as err:
        raise ScienceStop(str(err), int(err.code)) from err
    gate = read_output(directory, items, "gate_record.json")
    match = read_output(directory, items, "match_report.json")
    manifest = read_output(directory, items, "spec_manifest.json")
    require(
        spec_manifest.canonical_json(manifest)
        == spec_manifest.canonical_json(sp._thaw(data.plan.manifest))
        and same(record["inputs"], sp._thaw(data.plan.inputs))
        and same(record["reactor_check"], report["core"]["reactor_check"]),
        "The gated manifest, registered base inputs or reactor record differs from this plan",
    )
    closure_blocks = [key + ":" + n for n in RECYCLES for key in ("close", "column")]
    actual = [r for r in record["blocks"] if r["block"] in closure_blocks]
    require(
        [r["block"] for r in actual] == closure_blocks
        and all(r["outcome"] == "ok" for r in actual),
        "Missing, failed or reordered D1 recycle closure/test blocks",
    )
    closures = [
        r for r in record["solves"] if r["block"] in ("close:RCY-1", "close:RCY-2")
    ]
    require(
        len(closures) == len(RECYCLES), "D1 did not report its two recycle releases"
    )
    for n, r in zip(RECYCLES, closures, strict=True):
        require(
            r["label"] == "close " + n
            and r["block"] == "close:" + n
            and r["kind"] == "release"
            and r["outcome"] == "ok"
            and type(r["polls"]) is int
            and r["polls"] >= 1
            and same(
                record["objects"][n]["reads"]["column:" + n + ".RecycleConvergence"], 1
            ),
            "D1 did not close and test " + n,
        )
    require(
        same(
            report["recycle_test_reads"],
            [
                {
                    "block": "column:" + n,
                    "step": "read",
                    "use": "recycle.RecycleConvergence.get",
                    "name": n,
                    "result": 1,
                }
                for n in RECYCLES
            ],
        ),
        "Missing ordered native recycle convergence tests",
    )
    first = record["solves"][0]
    require(
        first["kind"] == "release"
        and first["block"] == "release"
        and type(first["polls"]) is int
        and first["polls"] >= 1
        and first["label"] == "open loop"
        and first["outcome"] == "ok",
        "The original observed kinetic law lacks a successful first release",
    )
    require(
        same(record["observed_law"], report["first_release_law"])
        and same(match, report["core"]["match_report"])
        and same(gate, report["core"]["gate"])
        and record["run_id"] == stamp["d1_run_id"]
        and same(
            record["gate"], {k: gate[k] for k in ("status", "failure_label", "hidden")}
        )
        and record["outcome"]
        == {"status": "ok", "stopped_at": None, "stop_reason": None, "error": None}
        and record["d1_version"] == D1_VERSION
        and record["inputs"]["manifest_sha256"] == data.plan.manifest_sha256
        and record["inputs"]["completed_case_sha256"] == data.hashes["case"]
        and record["oracle_record"] == match["oracle_record_read"],
        "Producer report contradicts D1's independently retained files",
    )
    cond = record["conditioning"]
    require(
        cond["registration_uuid"] == stamp["registration_uuid"]
        and cond["run_id"] == stamp["d1_run_id"]
        and cond["manifest_sha256"] == data.plan.manifest_sha256
        and Path(cond["opened_path"]).resolve() == Path(stamp["opened_path"])
        and all(same(cond[k], s[k]) for k in s),
        "Cannot authenticate conditioning evidence",
    )
    require(
        all(
            (items["base.hsc"]["device"], items["base.hsc"]["file_id"])
            != (v["device"], v["file_id"])
            for v in (stamp["source_case_identity"], stamp["open_identity"])
        ),
        "Saved D1 output aliases its input",
    )
    require(
        report["saved_case_sha256"] == items["base.hsc"]["sha256"]
        and Path(record["base_case"]["path"]).resolve()
        == Path(stamp["saved_case_path"])
        and record["base_case"]["size"] == items["base.hsc"]["size"],
        "Producer saved bytes differ",
    )
    state, first = s["returned"]["snapshot"], s["return_move"]
    require(
        first["conversion"] == state["reactor"]["conversion"]
        and all(
            first["exits"][b] == state["reactor"]["beds"][b]["T_out_C"] for b in BEDS
        ),
        "Returned move contradicts the nominal survey",
    )


def verify_data(report, context, data):
    phase = context["phase"]
    stamp = binding(context, phase)
    require(
        all(same(report[k], v) for k, v in stamp.items()),
        "Endpoint opening or phase mismatch",
    )
    require(
        isinstance(report.get("saved_case_sha256"), str)
        and len(report["saved_case_sha256"]) == 64,
        "Missing saved D1 digest",
    )
    if phase == "producer":
        check_producer(report, stamp, data)
    else:
        saved = Path(stamp["saved_case_path"])
        read_bytes(
            saved,
            stamp["source_case_identity"]["sha256"],
            stamp["source_case_identity"],
        )
        require(
            report["saved_case_sha256"] == stamp["source_case_identity"]["sha256"]
            and not {
                "conditioning",
                "first_release_law",
                "d1_outputs",
                "held_stoichiometry_reads",
                "recycle_test_reads",
            }.intersection(report),
            "Persistence report borrows producer evidence or identifies different saved bytes",
        )
    require(
        report["survey"]["snapshot"]["label"] == phase + "_physical_reads",
        "Physical survey identifies another endpoint",
    )
    rows, problems = verified_survey(report["survey"], data, operational=False)
    endpoint_operating(report["survey"])
    try:
        core_ok = check_core(report, stamp, data, rows)
        c31_ok = check_coverage(report, data)
    except data.r4.Refusal as err:
        raise ScienceStop(str(err), int(err.code)) from err
    return "matched" if not problems and core_ok and c31_ok else "mismatch"


def verify_endpoint(report, *, phase, context):
    """Read-only independent recomputation. A complete discrepancy differs from missing proof."""
    try:
        binding(context, phase)
        data = make_inputs(context)
        return verify_data(report, context, data)
    except ScienceStop:
        raise
    except (
        AttributeError,
        KeyError,
        TypeError,
        ValueError,
        OSError,
        IndexError,
    ) as error:
        raise ScienceStop(
            "Malformed or inaccessible scientific evidence: " + str(error)
        ) from error


if __name__ == "__main__":
    raise SystemExit("Run 6 science requires its separately gated owner supervisor.")
