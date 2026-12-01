"""Publish or reuse a permanent base using the independently verified Run 6 producer."""

from __future__ import annotations

import json
import re
import stat
from contextlib import ExitStack, contextmanager
from pathlib import Path
from typing import Annotated, Any, Literal, get_args

from pydantic import (
    ConfigDict,
    Field,
    FiniteFloat,
    NonNegativeInt,
    PositiveInt,
    TypeAdapter,
    ValidationError,
)
from typing_extensions import Required, TypedDict

from . import base_store as store
from . import m2_driver, search_evidence, spec_manifest
from . import m2_run6_evidence as run6
from .engine.loop import STOP_BUDGET, STOP_COLLAPSE, STOP_PLATEAU
from .m2_invocation import (
    MissingSource,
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


def _published_manifest(study, held):
    """Read the consuming fingerprint from published entries, independent of today's key."""
    root = safe(study / "base")
    try:
        entries = sorted(root.iterdir())
    except FileNotFoundError:
        return None
    baseline = None
    for entry in entries:
        if not re.fullmatch(r"[0-9a-f]{64}", entry.name):
            continue  # Publication stages have private, non-key names.
        index_path = safe(entry / "custody.json")
        try:
            stream = held.enter_context(stable_reader(index_path))
            index = _json(stream.read())
            expected = index["custody"]["sources"]["study/answered_manifest"]
            require(
                index["base_case_id"] == entry.name
                and store._sha(spec_manifest.canonical_json(index["key"])) == entry.name
                and isinstance(expected, dict)
                and expected.keys()
                == {"path", "device", "file_id", "size", "mtime_ns", "sha256"}
                and Path(expected["path"]) == study / "spec_manifest.json"
                and all(
                    type(expected[field]) is int
                    for field in ("device", "file_id", "size", "mtime_ns")
                )
                and expected["file_id"] > 0
                and expected["size"] >= 0
                and re.fullmatch(r"[0-9a-f]{64}", expected["sha256"]),
                "invalid consuming manifest reference",
            )
        except (KeyError, TypeError, ValueError, FileNotFoundError) as exc:
            raise MissingSource(
                f"incomplete or conflicting permanent base custody.json: {index_path} ({exc})"
            ) from exc
        if baseline is None:
            baseline = (entry.name, expected)
        else:
            require(
                expected == baseline[1],
                "conflicting consuming manifest identities in stored custody.json files",
            )
    return baseline


def _unreadable_manifest(path, error, prior):
    """Preserve the open's observation before consulting a possibly restored path."""
    if isinstance(error, FileNotFoundError) and (
        error.filename is None or Path(error.filename) in (path, *path.parents)
    ):
        return {"path": str(path), "state": "missing"}
    if isinstance(error, MissingSource):
        # These are the exact path-specific custody failures from safe() and
        # stable_reader(). An unrelated validation refusal proves no change.
        condition, _, filename = str(error).partition(": ")
        if filename and Path(filename) in (path, *path.parents):
            if condition == "changed identity":
                return {"path": str(path), "state": "identity_changed"}
            if condition in ("aliased file", "reparse point", "redirected path"):
                return {"path": str(path), "state": "unsafe"}
    if prior is not None:
        return prior
    try:
        info = path.lstat()
    except FileNotFoundError:
        return {"path": str(path), "state": "missing"}
    unsafe = (
        not stat.S_ISREG(info.st_mode)
        or info.st_nlink != 1
        or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    )
    return {
        "path": str(path),
        "state": "unsafe" if unsafe else "unreadable",
        "device": info.st_dev,
        "file_id": info.st_ino,
        "size": info.st_size,
        "mtime_ns": info.st_mtime_ns,
    }


def _answered_manifest(study, src):
    path = study / "spec_manifest.json"
    with store._manifest_observation(study):
        read_error = None
        try:
            raw = src.read("study/answered_manifest", path)
            observed = src.sources["study/answered_manifest"]
        except (OSError, MissingSource) as exc:
            read_error = exc
            observed = _unreadable_manifest(
                path, exc, src.sources.get("study/answered_manifest")
            )
        # The successful read handle stays held by the caller through publication
        # or C0 commit. Inspect the index after taking that handle so a concurrent
        # first publication cannot hide a prior generation.
        baseline = _published_manifest(study, src.held)
        if baseline is not None:
            key, expected = baseline
            if observed.get("state") in (
                "missing",
                "unsafe",
                "identity_changed",
            ) or any(
                observed[k] != expected[k]
                for k in ("device", "file_id", "size", "mtime_ns", "sha256")
                if k in observed
            ):
                store._record_manifest_hold(study, key, expected, observed, read_error)
        if read_error is not None:
            raise read_error
    return _json(raw)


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
    study = safe(study)
    m1 = _RUNS / "m1_cs4"
    hosts = run6.HOST_LOGS
    # Native entry has no caller-supplied audit, stand-in or alternative storage path.
    with ExitStack() as held:
        src = _Sources(held)
        requested = _answered_manifest(study, src)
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
    with _qualified(study) as bundle, ExitStack() as held:
        return store._use(study, bundle, publish=True, held=held)


def lookup_run6_base(run_name: str) -> store.StoredBase:
    """Requalify the original build and recheck all stored files before reuse."""
    study = store._study(_RUNS, run_name)
    with _qualified(study) as bundle, ExitStack() as held:
        return store._use(study, bundle, publish=False, held=held)


# These are read-side projections of the fields M2 actually emits. A legacy
# receipt may omit fields. Present fields must have their original JSON types.
_Name = Annotated[str, Field(pattern=r"\S")]
_Digest = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
_STOPS = (STOP_BUDGET, STOP_COLLAPSE, STOP_PLATEAU)
# BackboneRun.completed distinguishes these five terminal dispositions from the
# incomplete paths assigned in engine.backbone._solve and run_backbone.
_COMPLETED_RUN = {
    "call_limit",
    "allowance_spent",
    "solver_finished",
    "native_radius_exit_without_feasible_point",
    "hidden_failure",
}
_INCOMPLETE_RUN = {
    "solve_budget",
    "no_eligible_converged_start",
    "unsupported_nonpositive_cap",
    "numerical_identity_unresolved",
    "solver_unsuccessful",
}
_State = Literal["preflight", "measuring", "incomplete", "failed", "complete"]


class _Record(TypedDict, total=False):
    __pydantic_config__ = ConfigDict(extra="forbid")


class _COMError(_Record, total=False):
    hresult: int
    scode: int | None
    message: str
    step: Literal["write", "solve", "read"]


class _UnknownRead(_Record):
    object: _Name
    name: _Name
    member: _Name


class _Hidden(_Record, total=False):
    solver_idle: bool | None
    sentinels: NonNegativeInt | None
    unknown: list[_UnknownRead] | None
    columns: dict[_Name, bool | None]
    degrees_of_freedom: dict[_Name, int | None]
    recycles: dict[_Name, str | None]
    balance_rel_error: FiniteFloat | None
    purity_spec_met: bool | None
    product_flow_kgmole_h: FiniteFloat | None
    over_specified: bool | None
    com_error: _COMError | None
    timeout: bool


class _Gate(_Record, total=False):
    status: Required[Literal["ok", "failed"]]
    failure_label: str | None
    hidden: _Hidden
    slacks: dict[_Name, FiniteFloat | None] | None
    scaled_slacks: dict[_Name, FiniteFloat | None] | None
    slack_errors: dict[_Name, list[_Name]] | None
    plausibility_flags: list[_Name]


class _ComparisonRow(_Record, total=False):
    unit: _Name
    e1: FiniteFloat
    d1: FiniteFloat
    oracle: FiniteFloat
    tolerance: Annotated[FiniteFloat, Field(ge=0)]
    e1_minus_d1: FiniteFloat
    e1_minus_oracle: FiniteFloat
    within: bool


class _CapObservation(_Record, total=False):
    rung: NonNegativeInt
    step: PositiveInt
    value: FiniteFloat


class _ColumnCap(_Record, total=False):
    column: _Name
    d1_observed: PositiveInt
    e1_search_requested: PositiveInt
    e1_reporting_requested: PositiveInt
    e1_initial_observed: None
    e1_initial_status: Literal["unmeasured"]
    e1_after_reset_observations: list[_CapObservation]


class _SolverSettings(_Record, total=False):
    e1_search: list[list[Any]]
    d1_recycles: dict[_Name, dict[_Name, FiniteFloat]]
    column_cap: _ColumnCap


class _UtilityCost(_Record, total=False):
    utility: _Name
    scaled_kW: FiniteFloat | None
    drive_efficiency: FiniteFloat | None
    reported_MUSD_y: FiniteFloat
    recomputed_MUSD_y: FiniteFloat | None


class _Regression(_Record, total=False):
    complete: Required[bool]
    rows: dict[_Name, _ComparisonRow]
    missing: list[_Name]
    failed: list[_Name]
    d1_differences: list[_Name]
    basis: _Name
    solver_settings: _SolverSettings
    reference_toluene_kgmole_h: FiniteFloat
    utility_costs: dict[_Name, _UtilityCost]


class _PriorFirst(_Record):
    run_id: _Name
    producer: _Name
    search_id: _Digest
    eval_id: PositiveInt
    row_sha256: _Digest


class _Reference(_Record):
    values: dict[_Name, FiniteFloat]
    rule: Literal["feasible", "converged", "first converged row"]
    n_rows: PositiveInt


class _AbsentReference(_Record):
    absent: Literal["no converged row"]


class _Subproblem(_Record, total=False):
    name: _Name
    reason: _Name
    new_rows: NonNegativeInt
    served: NonNegativeInt
    solver_status: int | None


class _BlockingRun(_Record, total=False):
    # E3 enumerates the five backbone runs. Every emitted blocker names its run.
    subproblem: Required[Annotated[int, Field(ge=1, le=5)]]
    name: Required[_Name]
    reason: Required[_Name]
    unsupported_caps: dict[_Name, Annotated[FiniteFloat, Field(le=0)]]
    awaiting_review: Literal["Haochen"]


class _DriftCounts(_Record, total=False):
    fresh: NonNegativeInt
    served: NonNegativeInt


class _Event(TypedDict, total=False):
    # E3 allows a proposer to add its own diagnostics to a proposal event.
    __pydantic_config__ = ConfigDict(extra="ignore")
    backbone_run: PositiveInt
    name: _Name
    reason: _Name
    caps: dict[_Name, FiniteFloat]
    allowance: NonNegativeInt
    objective_calls: NonNegativeInt
    remaining_calls: NonNegativeInt
    new_rows: NonNegativeInt
    served_calls: NonNegativeInt
    selected_start_eval_id: PositiveInt | None
    selected_start_x: dict[_Name, FiniteFloat] | None
    selected_start_unit: list[FiniteFloat] | None
    first_x: dict[_Name, FiniteFloat] | None
    first_unit: list[FiniteFloat] | None
    start_moved: bool | None
    first_eval_id: PositiveInt | None
    first_served: bool | None
    solver_status: int | None
    solver_success: bool | None
    solver_message: str | None
    solver_maxcv: FiniteFloat | None
    solver_maxcv_nonfinite: Literal["nan", "inf", "-inf"]
    solver_eval_id: PositiveInt | None
    best_eval_id: PositiveInt | None
    least_violating_eval_id: PositiveInt | None
    least_violating_maxcv: FiniteFloat | None
    unsupported_caps: dict[_Name, FiniteFloat]
    cap_outcome: _Name
    backbone: Literal["incomplete"]
    blocking_runs: list[_BlockingRun]
    drift_check_counts: _DriftCounts
    drift_check: PositiveInt | _Name
    subproblem: PositiveInt
    checkpoint_eval_id: PositiveInt
    ordinal: PositiveInt
    verifies: PositiveInt | None
    warm_start_noise: bool | None
    evidence: Literal["new", "reused"]
    eval_id: PositiveInt
    proposal_index: NonNegativeInt
    seed: int
    served: bool
    success: bool
    event: str | None
    acq_s: Annotated[FiniteFloat, Field(ge=0)]
    acquisition: FiniteFloat | None
    classifier_only_reason: str | None
    models_left_out: dict[_Name, str]
    baseline_eval_ids: list[PositiveInt]
    centre: PositiveInt
    length: FiniteFloat
    budget_miss: NonNegativeInt
    x: dict[_Name, FiniteFloat]
    densify: str
    proposer: str
    replay: str


class _M2Receipt(TypedDict, total=False):
    # Preserve extensions in the original C0 object. The projection tells us
    # which established account fields were actually declared.
    __pydantic_config__ = ConfigDict(extra="ignore")
    base_key: _Digest
    base_case_id: _Digest
    d1_run_id: _Name
    base_sha256: _Digest
    manifest_sha256: _Digest
    purpose: m2_driver.Purpose
    evidence: Literal["stand-in", "HYSYS"]
    disposition: _State
    failed_during: Literal["preflight", "measuring", "incomplete"]
    stop_rule: _Name | None
    paid_before: NonNegativeInt
    paid_after: NonNegativeInt
    paid_this_invocation: NonNegativeInt
    starts_this_attempt: NonNegativeInt
    first_eval_id: PositiveInt
    entered: bool
    served: bool
    search_id: _Digest
    variables_sha256: _Digest
    settings_identity_sha256: _Digest
    settings_sha256: _Digest
    terminal_generation_sha256: _Digest
    comparison_inputs_sha256: _Digest
    design_basis_sha256: _Digest
    modelling_register_sha256: _Digest
    evaluator_inputs_sha256: _Digest
    first_row_sha256: _Digest
    design_basis_path: _Name
    modelling_register_path: _Name
    first_producer: _Name
    cause: str
    gate: _Gate
    regression: _Regression
    metrics: dict[_Name, FiniteFloat | None] | None
    reference_point: _Reference | _AbsentReference | None
    prior_first: _PriorFirst | None
    events: list[_Event]
    incomplete_subproblems: list[_Subproblem]
    observed_terminal: dict
    predecessor_terminal: dict


_RECEIPT_SHAPE = TypeAdapter(_M2Receipt)


def _check_gate(gate):
    status = gate["status"]
    if "failure_label" in gate:
        label = gate["failure_label"]
        require(
            label is None if status == "ok" else label in m2_driver.gate.FAILURE_LABELS,
            "M2 gate status and failure label disagree",
        )
    hidden = gate.get("hidden", {})
    if hidden.get("unknown") is not None and hidden.get("sentinels") is not None:
        require(
            len(hidden["unknown"]) == hidden["sentinels"],
            "M2 gate sentinel count disagrees",
        )
    if hidden.get("timeout") is True or hidden.get("solver_idle") is False:
        require(
            status == "failed" and gate.get("failure_label", "timeout") == "timeout",
            "M2 gate timeout has the wrong disposition",
        )
    if status == "ok":
        require(
            not (
                hidden.get("timeout")
                or hidden.get("com_error") is not None
                or hidden.get("sentinels")
                or hidden.get("unknown")
                or hidden.get("over_specified")
                or any(
                    n is not None and n < 0
                    for n in hidden.get("degrees_of_freedom", {}).values()
                )
                or any(
                    v not in (None, "Converged")
                    for v in hidden.get("recycles", {}).values()
                )
                or hidden.get("balance_rel_error") is not None
                and hidden["balance_rel_error"] > m2_driver.gate.BALANCE_REL_TOL
                or hidden.get("product_flow_kgmole_h") is not None
                and m2_driver.gate.no_product(hidden["product_flow_kgmole_h"])
            )
            and hidden.get("solver_idle") is not False
            and hidden.get("purity_spec_met") is not False,
            "M2 successful gate declares a stage-1 failure",
        )
    stage2 = ("slacks", "scaled_slacks", "slack_errors")
    present = [gate[k] for k in stage2 if k in gate]
    if any(item is not None for item in present):
        require(
            status == "ok" and all(item is not None for item in present),
            "M2 gate has inconsistent stage-2 fields",
        )
    slacks, scaled, errors = (gate.get(key) for key in stage2)
    if slacks is not None and scaled is not None:
        require(
            slacks.keys() == scaled.keys()
            and all((v is None) == (scaled[k] is None) for k, v in slacks.items()),
            "M2 gate slack identities disagree",
        )
    for values in (slacks, scaled):
        if values is not None and errors is not None:
            require(
                {k for k, v in values.items() if v is None} == errors.keys(),
                "M2 gate slack errors disagree",
            )


def _regression_unit(key):
    # The reading names are constructed in m2_regression.comparison.
    if re.fullmatch(r"duty_kW:.+", key):
        return m2_driver.metrics_engine.READ_MEMBERS["duties_kW"][2]
    if re.fullmatch(r"bed_exit_T_C:.+|stream:.+:T_C", key):
        return m2_driver.metrics_engine.READ_MEMBERS["stream_T_C"][2]
    if re.fullmatch(r"stream:.+:flow:.+", key):
        return m2_driver.metrics_engine.READ_MEMBERS["component_flows_kgmole_h"][2]
    if re.fullmatch(r"stream:.+:P_kPa", key):
        return m2_driver.metrics_engine.COSTING_READ_MEMBERS["costing_stream_P_kPa"][2]
    raise MissingSource(f"unrecognized M2 regression reading {key}")


def _check_regression(regression):
    rows = regression.get("rows", {})
    for key, row in rows.items():
        unit = _regression_unit(key)
        require(
            row and row.get("unit", unit) == unit,
            f"M2 regression has wrong unit or empty row for {key}",
        )
    if regression["complete"]:
        require(
            rows
            and not regression.get("failed")
            and not regression.get("missing")
            and all(row.get("within") is not False for row in rows.values()),
            "M2 complete regression has missing or failed evidence",
        )
    elif {"rows", "failed", "missing"} <= regression.keys():
        require(
            not rows or regression["failed"] or regression["missing"],
            "M2 regression completion disagrees with its evidence",
        )
    if "rows" in regression:
        require(
            set(regression.get("d1_differences", ())) <= rows.keys(),
            "M2 regression names an absent D1 difference",
        )
    for item in regression.get("solver_settings", {}).get("e1_search", ()):
        require(
            len(item) == 2
            and isinstance(item[0], list)
            and len(item[0]) == 3
            and all(isinstance(k, str) and k.strip() for k in item[0])
            and m2_driver.m2_regression.finite(item[1]),
            "malformed M2 regression solver setting",
        )


def _check_blocking_summary(receipt, markers, runs):
    """Compare the unfinished-loop event with the other reports E3 and M2 supplied."""
    require(
        len(markers) == 1
        and "backbone_run" not in markers[0]
        and receipt.get("stop_rule") is None
        and receipt.get("entered") is not False
        and receipt.get("disposition") != "complete",
        "M2 blocking event contradicts the search disposition",
    )
    marker = markers[0]
    if "blocking_runs" not in marker:
        return
    require(
        marker.get("backbone") == "incomplete"
        and not any(
            "backbone_run" in event
            for event in receipt["events"][receipt["events"].index(marker) + 1 :]
        ),
        "M2 blocking list must follow its native reports in an incomplete event",
    )
    blocks = marker["blocking_runs"]
    indices = [block["subproblem"] for block in blocks]
    require(
        blocks
        and indices == sorted(set(indices))
        and len({block["name"] for block in blocks}) == len(blocks),
        "M2 blocking list contains missing, repeated or unordered runs",
    )
    for block in blocks:
        reason = block["reason"]
        # A global budget refusal leaves the loop by exception before this list.
        require(
            reason in _INCOMPLETE_RUN and reason != STOP_BUDGET,
            "M2 blocking run does not have an unfinished backbone reason",
        )
        cap_hold = reason == "unsupported_nonpositive_cap"
        require(
            ("unsupported_caps" in block) == cap_hold
            and ("awaiting_review" in block) == cap_hold
            and (not cap_hold or block["unsupported_caps"]),
            "M2 blocking run has inconsistent unsupported-cap evidence",
        )
    if runs:
        unfinished = [run for run in runs if run["reason"] in _INCOMPLETE_RUN]
        require(
            len({run["backbone_run"] for run in runs}) == len(runs)
            and [run["backbone_run"] for run in unfinished] == indices,
            "M2 blocking list identifies different native runs",
        )
        for block, run in zip(blocks, unfinished, strict=True):
            require(
                block["reason"] == run["reason"]
                and block["name"] == run.get("name", block["name"]),
                "M2 blocking run disagrees with its native identity or reason",
            )
            if "unsupported_caps" in run:
                require(
                    run["unsupported_caps"] == block.get("unsupported_caps"),
                    "M2 blocking run disagrees with its reported unsupported caps",
                )
            if "caps" in run:
                unsupported = {k: v for k, v in run["caps"].items() if v <= 0}
                require(
                    unsupported == block.get("unsupported_caps", {}),
                    "M2 blocking run disagrees with its native caps",
                )
    if "incomplete_subproblems" in receipt:
        partial = receipt["incomplete_subproblems"]
        require(
            len(blocks) == len(partial)
            and all(
                block[key] == part[key]
                for block, part in zip(blocks, partial, strict=True)
                for key in ("reason", "name")
                if key in part
            ),
            "M2 blocking runs disagree with the incomplete-subproblem summary",
        )


def _check_search_account(entry, receipt):
    stop = receipt.get("stop_rule")
    require(stop is None or stop in _STOPS, "malformed existing M2 stop_rule")
    before, after, here = (
        receipt.get(k) for k in ("paid_before", "paid_after", "paid_this_invocation")
    )
    if after is not None:
        require(
            all(value is None or value <= after for value in (before, here)),
            "inconsistent M2 paid counts",
        )
        if before is not None and here is not None:
            # _at_paid_extent requires every row after 'before' to belong to this
            # writer. The same invocation can also own rows from an earlier attempt.
            require(
                after - before <= here,
                "M2 paid counts cannot cover the new ledger rows",
            )
    for key in ("observed_terminal", "predecessor_terminal"):
        if key in receipt:
            _, linked_stop, _ = search_evidence._terminal_reference(
                entry["run_id"], receipt[key]
            )
            require(linked_stop in _STOPS, f"invalid stop in M2 {key}")
    if "observed_terminal" in receipt:
        require(
            not (
                {"predecessor_terminal", "terminal_generation_sha256"} & receipt.keys()
            )
            and receipt.get("disposition", "measuring")
            in ("measuring", "failed", "complete")
            and not receipt.get("entered")
            and not here
            and not receipt.get("events")
            and not receipt.get("incomplete_subproblems")
            and (before is None or after is None or before == after)
            and (
                "stop_rule" not in receipt
                or stop == receipt["observed_terminal"]["stop_rule"]
            ),
            "contradictory M2 observed terminal",
        )
    events = receipt.get("events", [])
    runs = [event for event in events if "backbone_run" in event]
    for run in runs:
        require(
            run.get("reason") in (_COMPLETED_RUN | _INCOMPLETE_RUN)
            and search_evidence._native_termination_agrees(run),
            "M2 backbone event contradicts its native return",
        )
    partial = receipt.get("incomplete_subproblems", [])
    require(
        all(item.get("reason") in _INCOMPLETE_RUN for item in partial),
        "M2 incomplete subproblem is missing a reason",
    )
    markers = [e for e in events if "backbone" in e or "blocking_runs" in e]
    if markers:
        _check_blocking_summary(receipt, markers, runs)
    if receipt.get("disposition") == "complete":
        require(
            not search_evidence._blocking_subproblems(
                receipt, receipt.get("stop_rule", STOP_BUDGET)
            ),
            "M2 completion claims a blocking subproblem",
        )
    if (
        "events" in receipt
        and "incomplete_subproblems" in receipt
        and (runs or not markers)
    ):
        # A partial unfinished account can carry only its blocking summary.
        # If native rows are available, compare their counts and solver status too.
        require(
            search_evidence._events_agree(
                {"events": runs, "incomplete_subproblems": partial}
            ),
            "M2 native event and subproblem summary disagree",
        )


def _check_m2_receipt(entry):
    """Check declarations at bind time. M2 still authenticates output against the ledger."""
    shared = {
        "purpose": get_args(m2_driver.Purpose).__contains__,
        "evidence": ("stand-in", m2_driver._FIRST_EVIDENCE).__contains__,
        "search_id": m2_driver._digest,
        "variables_sha256": m2_driver._digest,
        "settings_identity_sha256": m2_driver._digest,
    }
    for key, valid in shared.items():
        if key in entry:
            require(valid(entry[key]), f"malformed existing C0 {key}")
    if entry.get("settings_sha256") is not None:
        require(
            m2_driver._digest(entry["settings_sha256"]),
            "malformed existing C0 settings_sha256",
        )
    if "m2" not in entry:
        return
    receipt = entry["m2"]
    try:
        recognized = _RECEIPT_SHAPE.validate_python(receipt, strict=True)
    except ValidationError as exc:
        raise MissingSource(f"malformed existing M2 receipt: {exc}") from exc
    require(recognized, "existing M2 object contains no recognized account field")
    if "gate" in receipt:
        _check_gate(receipt["gate"])
    if "regression" in receipt:
        _check_regression(receipt["regression"])
    if receipt.get("metrics") is not None:
        metrics = receipt["metrics"]
        require(
            metrics and metrics.keys() <= set(m2_driver.metrics_engine.METRIC_KEYS),
            "unrecognized or empty M2 metrics",
        )
    reference = receipt.get("reference_point")
    if reference is not None and "values" in reference:
        require(reference["values"], "M2 reference point has no objective")
    _check_search_account(entry, receipt)
    common = {key: entry[key] for key in shared if key in entry}
    m2_driver._claimed(
        entry, {**common, "settings_sha256": entry.get("settings_sha256")}
    )


def bind_run6_invocation(folder: RunFolder) -> store.StoredBase:
    """Attach a requalified store key and M2 identity to the active consuming C0 record."""
    require(
        type(folder) is RunFolder
        and safe(folder.path) == store._study(_RUNS, folder.run_name),
        "permanent base requires this study's own C0 folder",
    )
    with _qualified(folder.path) as bundle, ExitStack() as held:
        stored = store._use(folder.path, bundle, publish=False, held=held)
        fields = {
            "base_key": stored.base_key,
            "base_case_id": stored.binding.base_case_id,
            "manifest_sha256": stored.binding.manifest_sha256,
        }
        with own_invocation(folder) as active, active.manifest_transaction():
            # Pin one file generation for strict JSON and the ordinary C0 metadata
            # checks. The transaction stays locked when the handle closes for replace.
            with stable_reader(active.manifest_path) as stream:
                manifest = _json(stream.read())
                require(
                    manifest == active.read_manifest(),
                    "C0 manifest changed during validation",
                )
            entry = single_invocation(manifest, active.run_id)
            require(
                not entry.get("ended"),
                "cannot attach a base after the C0 invocation ended",
            )
            _check_m2_receipt(entry)
            m2_driver._claimed(
                entry,
                {
                    **fields,
                    "d1_run_id": stored.binding.d1_run_id,
                    "base_sha256": stored.binding.base_sha256,
                },
            )
            if any(entry.get(k) != v for k, v in fields.items()):
                entry.update(fields)
                write_json_atomic(active.manifest_path, manifest)
        return stored
