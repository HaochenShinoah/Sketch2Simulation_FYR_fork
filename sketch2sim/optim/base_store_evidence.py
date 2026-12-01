"""Publish or reuse a permanent base using the independently verified Run 6 producer."""

from __future__ import annotations

import json
import re
from contextlib import ExitStack, contextmanager
from pathlib import Path

from . import base_store as store
from . import m2_driver, spec_manifest
from . import m2_run6_evidence as run6
from .m2_invocation import (
    own_invocation,
    require,
    safe,
    single_invocation,
    stable_reader,
)
from .run_folder import RunFolder, write_json_atomic

_RUNS = run6.ROOT / "runs"
_D0_JOURNAL = run6.ROOT / "tools/hysys_probes/results/run2_20261128_223209.jsonl"
# The original journal at cef9fd9, both its Git blob's LF bytes and its CRLF checkout.
_JOURNAL_DIGESTS = frozenset(
    {
        "a28301e8516409ed9e6415acaaab950fce88d1196536d7fd1aa27c646a566dd6",
        "13b23fbf052304cd89653fe8ed70bad60c99510f203fca44be445845a773f176",
    }
)
_FORK = "fork/outputs/Toluene Hydrodealkylation.hsc"
_UNIT_VIEW = "fork/logs/step7_unit_view.json"
_TOPOLOGY = "fork/logs/step9_topology.json"


def _json(raw):
    return json.loads(
        raw.decode("utf-8-sig"),
        object_pairs_hook=spec_manifest._pairs,
        parse_constant=spec_manifest._no_constant,
        parse_float=spec_manifest._finite_float,
        parse_int=spec_manifest._fitting_int,
    )


class _Sources:
    """Track source fingerprints while their original handles deny changes."""

    def __init__(self, held):
        self.held = held
        self.sources = {}

    def read(self, role, path, *, expected=None, digest=None):
        stream = self.held.enter_context(stable_reader(path))
        identity = run6.identity(stream)
        if expected is not None:
            require(
                identity == dict(expected), f"changed original file identity: {role}"
            )
        if digest is not None:
            require(
                identity["sha256"] == digest, f"changed original file bytes: {role}"
            )
        self.sources[role] = {"path": str(path), **identity}
        stream.seek(0)
        return stream.read()


def _opening(raw, original, d0_path, fork_path):
    """Identify the one pre-completion read in the recorded D0 execution."""
    require(store._sha(raw) in _JOURNAL_DIGESTS, "unverified Run 2 opening journal")
    rows = [_json(line) for line in raw.splitlines()]
    events = {}
    for i, row in enumerate(rows):
        step = row.get("step")
        if row.get("event") == "d0" and step in ("inputs", "open", "read", "record"):
            require(step not in events, f"ambiguous D0 journal step: {step}")
            events[step] = i
    require(
        list(events) == ["inputs", "open", "read", "record"]
        and rows[-1].get("event") == "summary"
        and rows[-1].get("status") == "D0 completed"
        and type(rows[-1].get("exit_code")) is int
        and rows[-1]["exit_code"] == 0
        and rows[-1].get("purpose_met") is True,
        "opening journal has no ordered, completed D0 execution",
    )
    inputs, opened, read, recorded = (rows[i] for i in events.values())
    require(
        all(inputs.get(k) == v for k, v in original["inputs"].items())
        and Path(opened["path"]) == fork_path
        and Path(recorded["path"]) == d0_path
        and recorded["completed_case"] == original["completed_case"],
        "opening inventory belongs to another D0 execution",
    )
    return read["reading"]["material_streams"]


@contextmanager
def _qualified(study):
    m1 = _RUNS / "m1_cs4"
    hosts = run6.HOST_LOGS
    # Native entry has no caller-supplied audit, stand-in or alternative storage path.
    with ExitStack() as held:
        src = _Sources(held)
        requested = _json(
            src.read("study/answered_manifest", study / "spec_manifest.json")
        )
        requested_sha = spec_manifest.parse_manifest(requested).manifest_sha256
        material = held.enter_context(run6.closed_material(m1, hosts))
        base = m2_driver.AcceptedBase(**material)
        require(
            isinstance(base.profile, run6.Run6Profile), "unsupported acceptance profile"
        )
        gated_sha = spec_manifest.parse_manifest(base.manifest).manifest_sha256
        require(
            requested_sha == gated_sha,
            "no native acceptance for this answered manifest",
        )
        plan = m2_driver.reconstruct_d1_plan(base, **base.profile.d1_files)
        inputs = base.record["inputs"]
        require(
            m2_driver.d1._thaw(plan.inputs) == inputs
            and inputs["manifest_sha256"] == requested_sha,
            "D1 reconstructed inputs differ from the producing record",
        )
        files = base.profile.d1_files
        d0_path = files["d0_record"]
        d0 = _json(
            src.read(
                "d0_record",
                d0_path,
                expected=base.profile.files[d0_path],
                digest=base.inputs["d0"],
            )
        )
        d0_id, d1_id = d0["run_id"], base.record["run_id"]
        require(
            isinstance(d0_id, str)
            and re.fullmatch(run6.RUN_ID, d0_id)
            and isinstance(d1_id, str)
            and re.fullmatch(run6.RUN_ID, d1_id)
            and d0_id == inputs["d0_run_id"] == base.record["d0_run_id"]
            and d0["run_name"] == base.record["run_name"] == "m1_cs4"
            and d0_path == m1 / "d0" / d0_id / "d0_record.json"
            and store._sha(spec_manifest.canonical_json(d0))
            == inputs["d0_record_sha256"],
            "D0 original record or producing execution differs",
        )
        stage = d0["inputs"]
        hashes = stage["hashes"]
        recorded = inputs["base_key_inputs"]
        require(
            stage["case_path"] == _FORK
            and stage["sha256"]
            == store._sha(
                spec_manifest.canonical_json(
                    {"inputs": hashes, "d0_version": stage["d0_version"]}
                )
            )
            and recorded
            == {
                "fork_case_sha256": hashes["case"],
                "manifest_sha256": requested_sha,
                "ir_hashes": {
                    "unit_view": hashes["unit_view"],
                    "topology": hashes["topology"],
                },
                "d0_version": stage["d0_version"],
                "d1_version": base.record["d1_version"],
            },
            "D1 base inputs do not bind the D0 stage and gated manifest",
        )
        completed = d0["completed_case"]
        completed_path = m1 / "d0" / d0_id / "completed.hsc"
        require(
            files["completed"] == completed_path
            and Path(completed["path"]) == completed_path.relative_to(m1)
            and completed["sha256"]
            == inputs["completed_case_sha256"]
            == base.inputs["case"],
            "completed D0 case does not match the D1 source",
        )
        src.read(
            "d0_completed",
            completed_path,
            expected=base.profile.files[completed_path],
            digest=completed["sha256"],
        )
        require(
            src.sources["d0_completed"]["size"] == completed["size"],
            "wrong completed D0 size",
        )
        fork = m1 / _FORK
        src.read("fork_case", fork, digest=hashes["case"])
        # Check the calling study's own fork. Successful historical evidence alone
        # cannot assert that a different study contains those same original inputs.
        for path, role in (
            (_FORK, "case"),
            (_UNIT_VIEW, "unit_view"),
            (_TOPOLOGY, "topology"),
        ):
            src.read("study/" + role, study / path, digest=hashes[role])
        unit_view = _json(
            src.read("unit_view", m1 / _UNIT_VIEW, digest=hashes["unit_view"])
        )
        topology = _json(
            src.read("topology", m1 / _TOPOLOGY, digest=hashes["topology"])
        )
        streams = _opening(src.read("opening_journal", _D0_JOURNAL), d0, d0_path, fork)
        names = store.resolved_names(unit_view, topology, streams)
        key = store._key(
            hashes["case"],
            names,
            gated_sha,
            stage["d0_version"],
            base.record["d1_version"],
        )

        claim = _json(src.read("host_claim", hosts / "x2_run6_attempt.json"))
        registration = claim["registration_uuid"]
        batch = Path(claim["log_dir"])
        require(
            claim["d1_run_id"] == d1_id
            and re.fullmatch(run6.UUID4, registration)
            and batch.parent == hosts
            and run6.REGISTERED.fullmatch(batch.name)
            and base.path == m1 / "d1" / d1_id / "base.hsc",
            "registered D1 original or host location differs",
        )
        # closed_material checked both measured endpoints and verified the independent
        # owner publication. Retain fingerprints of the actual records of that execution.
        for leaf in (
            "registration.json",
            "verified_closeout.json",
            "closeout.json",
            "host_finish.json",
            "owner_exit.json",
            "child_claim.json",
            "run6.jsonl",
            "consumed_sources.json",
            "publication_observation.json",
            "preflight.json",
            "producer_report.json",
            "reopened_report.json",
        ):
            src.read("host/" + leaf, batch / leaf)
        measurement = _json(src.read("host_measurement", batch / "measurement.json"))
        reopened = src.read(
            "d1/independent_reopen",
            m1 / "run6/persistence/reopen_check.hsc",
            expected=measurement["reopen_identity"],
            digest=base.sha256,
        )
        require(len(reopened) == base.size, "independently reopened case size differs")
        original = base.path.parent
        artifacts = {
            leaf: src.read(
                "d1/" + leaf, original / leaf, expected=measurement["d1_outputs"][leaf]
            )
            for leaf in run6.OUTPUTS
        }
        gate = _json(artifacts["gate_record.json"])
        require(
            _json(artifacts["d1_record.json"]) == base.record
            and _json(artifacts["match_report.json"]) == base.match
            and _json(artifacts["spec_manifest.json"]) == base.manifest
            and base.record["outcome"]["status"] == gate["status"] == "ok"
            and gate["failure_label"] is None
            and all(gate[k] == v for k, v in base.record["gate"].items()),
            "D1 output, gate or manifest differs from the accepted producer",
        )
        saved = src.read(
            "d1/base.hsc",
            base.path,
            expected=base.profile.base_identity,
            digest=base.sha256,
        )
        require(len(saved) == base.size and base.size > 0, "wrong accepted base size")
        custody = {
            "producer": "Run 6",
            "d0_run_id": d0_id,
            "d1_run_id": d1_id,
            "registration_uuid": registration,
            "d12_mode": "absent",
            "resolved_names": names,
            "opening_stream_inventory": {
                "source": "opening_journal",
                "event": "d0",
                "step": "read",
                "member": "reading.material_streams",
                "sha256": store._sha(spec_manifest.canonical_json(streams)),
            },
            "sources": src.sources,
            "registered_plan_sha256": base.profile.plan_digest,
            "registered_input_fingerprints": {
                str(path): dict(item) for path, item in base.profile.files.items()
            },
        }
        # A zero-row history gives F2 an available history. Its execution state is
        # attested separately above by this M1 profile, which did not run D1.2.
        yield store._Bundle(
            key,
            custody,
            {
                "base.hsc": saved,
                "gate_record.json": artifacts["gate_record.json"],
                "spec_manifest.json": artifacts["spec_manifest.json"],
                "spec_edits.jsonl": b"",
            },
        )


def publish_run6_base(run_name: str) -> store.StoredBase:
    """Verify original native acceptance and publish exclusively in this study's base/."""
    study = store._study(_RUNS, run_name)
    with _qualified(study) as bundle:
        return store._use(study, bundle, publish=True)


def lookup_run6_base(run_name: str) -> store.StoredBase:
    """Requalify the original build and recheck all stored files before reuse."""
    study = store._study(_RUNS, run_name)
    with _qualified(study) as bundle:
        return store._use(study, bundle, publish=False)


def bind_run6_invocation(folder: RunFolder) -> store.StoredBase:
    """Attach a requalified store key and M2 identity to the active consuming C0 record."""
    require(
        type(folder) is RunFolder
        and safe(folder.path) == store._study(_RUNS, folder.run_name),
        "permanent base requires this study's own C0 folder",
    )
    with _qualified(folder.path) as bundle:
        stored = store._use(folder.path, bundle, publish=False)
        fields = {
            "base_key": stored.base_key,
            "base_case_id": stored.binding.base_case_id,
            "manifest_sha256": stored.binding.manifest_sha256,
        }
        with own_invocation(folder) as active, active.manifest_transaction():
            manifest = active.read_manifest()
            entry = single_invocation(manifest, active.run_id)
            require(
                not entry.get("ended"),
                "cannot attach a base after the C0 invocation ended",
            )
            m2 = entry.get("m2") or {}
            require(isinstance(m2, dict), "malformed existing M2 invocation")
            for k, v in fields.items():
                require(
                    all(source.get(k) in (None, v) for source in (entry, m2)),
                    f"conflicting producing C0 {k}",
                )
            if any(entry.get(k) != v for k, v in fields.items()):
                entry.update(fields)
                write_json_atomic(active.manifest_path, manifest)
        return stored
