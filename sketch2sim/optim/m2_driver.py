"""Admission of a checked cs4 D1 base and the common M2 first-base/search invocation.

The ordinary commands currently have no host release or base-store binding. Their
only execution port is the explicitly separate test harness. No module imports
a COM factory. The registered Run 6 historical audit uses an isolated interpreter.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
import time
from collections.abc import Callable, Mapping
from contextlib import ExitStack
from dataclasses import asdict, dataclass
from pathlib import Path
from threading import Lock
from typing import Any, Literal

from . import (
    basis_check,
    gate,
    m2_regression,
    metrics_engine,
    monitor,
    recovery,
    spec_manifest,
    specification_exec,
    variables,
)
from . import evaluator as e1
from . import m2_first_e1_attestation as first_only
from . import m2_first_e1_point as fixed
from . import (
    m2_run4_evidence as run4,
)
from . import m2_run6_evidence as run6
from . import specification as d1
from .engine.config import optimizer_settings
from .engine.loop import run_search
from .engine.record import SearchRecord
from .engine.space import SearchSpec
from .hysys import HysysSession
from .m2_invocation import (
    MissingSource,
    atomic_copy,
    checked_bytes,
    earlier_first,
    has_m2_claim,
    match_register,
    own_invocation,
    register_attribution,
    require,
    row_sha,
    signature,
    single_invocation,
    stable_reader,
    verify_history,
)
from .m2_invocation import safe as _safe
from .m2_invocation import safe_tree as _safe_history
from .m2_run3_evidence import (
    Run3Profile,
    oracle_inputs,
    validate_producer,
    verify_sources,
)
from .run_folder import RunFolder, RunFolderError
from .settings import settings_sha256

Purpose = Literal["first-e1", "search"]
PROJECT = Path(__file__).resolve().parents[2]
HOST_LOGS = Path("C:/work/S2S_codex_work/runs")
OUTPUTS = run4.D1_OUTPUTS
PROTOCOL = ("summary.json", "run3.jsonl")
READ_POINT = "after_first_release_quiescence"
REQUIRED_INPUTS = {
    "case",
    "d0",
    "manifest",
    "completion",
    "basis",
    "register",
    "workbook",
    "registry",
    "oracle11",
    "oracle16",
    "oracle_record",
}
VALIDATOR_INPUTS = ("case", "d0", "basis", "register", "manifest", "completion")
REQUIRED_TERMS = {
    "representation:V-101:add_outlets": {
        "V-101:VapourProduct:attached",
        "V-101:VapourProduct:no_flow",
    },
    "representation:R-101:two_beds": {
        f"R-101:{term}"
        for term in (
            "bed_1:connections",
            "quench_mixer:connections",
            "bed_2:connections",
            "bed_1:energy_stream",
            "bed_1:adiabatic",
            "bed_2:energy_stream",
            "bed_2:adiabatic",
            "quench_mixer:balance",
        )
    },
}


def _digest(text: Any) -> bool:
    return isinstance(text, str) and re.fullmatch(r"[0-9a-f]{64}", text) is not None


@dataclass(frozen=True)
class Run3Custody:
    """Values taken by the gate from its independent, checked post-run hand-back.

    No production CLI builds this object from sidecars, user-provided digests, a
    claimed exit in the summary, or an alternative run directory. The host's
    observed exit and terminal census belong to the named host registration.
    """

    run_id: str
    registration: str
    observed_exit: int | None
    terminal_census: Mapping[str, Any]
    sha256: Mapping[str, str]
    profile: Run3Profile


def _clear(census: Mapping[str, Any]) -> bool:
    return (
        census["running"] == []
        and census["unreadable"] == []
        and census["error"] is None
        and census["may_start"] is True
    )


def _verified_json(path: Path, digest: str) -> dict:
    raw = checked_bytes(path, digest)
    doc = json.loads(raw.decode("utf-8-sig"))
    require(isinstance(doc, dict), f"{path.name} must contain an object")
    return doc


def _file_sha(path: Path) -> tuple[str, int]:
    with stable_reader(path) as stream:
        return signature(stream)


def _same(a: Any, b: Any) -> bool:
    return spec_manifest.canonical_json(a) == spec_manifest.canonical_json(b)


def _measured(value) -> bool:
    return (
        type(value) in (float, int) and math.isfinite(value) and value != gate.SENTINEL
    )


def _check_validator(report, coverage, input_hashes) -> None:
    typed = basis_check.Report.model_validate_json(json.dumps(report))
    require(
        typed.validator == basis_check.VALIDATOR
        and typed.verdict == "pass"
        and [item.sha256 for item in typed.inputs]
        == [input_hashes[k] for k in VALIDATOR_INPUTS],
        "validator verdict or source inputs disagree with D1",
    )
    terms = coverage["terms"]
    require(
        set(terms) == set(REQUIRED_TERMS)
        and coverage["failed"] == []
        and coverage["missing"] == []
        and coverage["supplemental_findings"] == []
        and coverage["mixer_energy_streams"] == []
        and coverage["quench_consumers"] == ["R-101 Quench Mixer"]
        and coverage["basis_unknown_accepted"] is True
        and coverage["rate_basis"] != "unknown"
        and set(coverage["bed_void_fractions"]) == {"R-101 Bed 1", "R-101 Bed 2"}
        and all(
            _measured(v) and 0 < v <= 1 for v in coverage["bed_void_fractions"].values()
        ),
        "incomplete independent validator coverage",
    )
    for entry, keys in REQUIRED_TERMS.items():
        require(
            set(terms[entry]) == keys
            and all(t["status"] == "passed" for t in terms[entry].values())
            and bool(typed.checks.get(entry))
            and all(item.status == "passed" for item in typed.checks[entry])
            and not any(item.entry == entry for item in typed.not_checked),
            f"missing or contradictory validator observations for {entry}",
        )
    require(
        any(
            item.trigger == "basis_unknown" and item.status == "accepted"
            for item in typed.checks.get("uncertain_physics:HDA:kinetics", ())
        ),
        "missing validator kinetics acceptance",
    )


def _check_readings(match) -> None:
    seen = set()
    for row in match["readings"]:
        name = row["reading"]
        require(
            isinstance(name, str) and name and name not in seen,
            "duplicated or empty oracle reading",
        )
        seen.add(name)
        value, target, tolerance = row["d1"], row["oracle"], row["tolerance"]
        require(
            all(_measured(v) for v in (value, target, tolerance))
            and row["result"] == "within"
            and _measured(row["distance"])
            and row["distance"] == abs(value - target) <= tolerance,
            f"unconfirmed oracle reading {name}",
        )


def _check_law(observed, compared, rows, expected_manifest, record, summary, completed):
    require(
        observed["read_point"] == READ_POINT
        and observed["run_id"] == record["run_id"]
        and observed["d0_run_id"] == record["d0_run_id"]
        and observed["manifest_sha256"] == expected_manifest
        and observed["completed_case_sha256"] == summary["inputs"]["case"]
        and Path(observed["case_path"]) == completed,
        "first-release law belongs to another case, manifest or observation",
    )
    first = record["solves"][0]
    require(
        first["kind"] == "release"
        and first["outcome"] == "ok"
        and first["label"] == "open loop"
        and first["block"] == "release"
        and type(first["polls"]) is int
        and first["polls"] >= 2
        and type(first["wait_s"]) in (int, float)
        and math.isfinite(first["wait_s"])
        and first["wait_s"] >= 0,
        "missing successful first-release quiescence",
    )
    law = observed["law"]
    keys = (
        set(d1.ORACLE_LAW_MEMBERS)
        | set(d1.ORACLE_LAW_VECTORS)
        | {
            "reactants",
            "base_component",
            "basis_code",
            "phase",
            "basis_units",
            "rate_units",
            "basis",
        }
    )
    beds = observed["bed_sets"]
    require(
        set(beds) == {"R-101 Bed 1", "R-101 Bed 2"}
        and all(name == observed["reaction_set"] for name in beds.values())
        and observed["active_reactions"] == [observed["reaction"]]
        and type(observed["heat_of_reaction_value"]) in (int, float)
        and math.isfinite(observed["heat_of_reaction_value"])
        and observed["heat_of_reaction_value"] != -32767,
        "incomplete first-release bed, active reaction or heat evidence",
    )
    require(
        set(law) == keys and set(compared) == keys, "incomplete compared reaction law"
    )
    values = {
        **law,
        **{k: observed[k] for k in ("reaction", "reaction_set", "active_reactions")},
        **{f"set of {name}": value for name, value in beds.items()},
    }
    require(set(rows) == set(values), "missing observed law comparisons")
    for key, value in values.items():
        row = rows[key]
        field = (
            "law." + key
            if key in law
            else "bed_sets." + key[7:]
            if key.startswith("set of ")
            else key
        )
        require(
            row["source"] == "d1_record.observed_law." + field
            and row["timing"] == READ_POINT
            and _same(row["observed"], value)
            and d1.same_law_value(key, value, row["oracle"]),
            f"unconfirmed observed law member {key}",
        )
        if key in law:
            require(
                (
                    all(_measured(v) for v in value)
                    if key in d1.ORACLE_LAW_VECTORS
                    else _measured(value)
                    if key in d1.ORACLE_LAW_MEMBERS
                    else bool(value) or key in ("basis_code", "phase")
                ),
                f"unreadable or sentinel law member {key}",
            )
            check = compared[key]
            require(
                check["same"] is True
                and _same(check["d1"], value)
                and _same(row["oracle"], check["oracle"]),
                f"match report disagrees on {key}",
            )


@dataclass(frozen=True)
class AcceptedBase:
    path: Path
    sha256: str
    size: int
    manifest: dict
    record: dict
    inputs: dict
    observed_voids: dict
    match: dict
    profile: Run3Profile | run4.Run4Profile | run6.Run6Profile


def _admit(
    m1: Path,
    host: Path,
    custody: Run3Custody | run4.Run4Custody | run6.Run6StandinCustody,
    evidence: str,
) -> AcceptedBase:
    if isinstance(custody, run6.Run6StandinCustody):
        require(
            evidence == "stand-in", "native Run 6 requires the registered owner receipt"
        )
        return _accepted_run6(
            m1, host, standin=custody, scratch=PROJECT / "logs/codex_work/scratch"
        )
    if isinstance(custody, run4.Run4Custody):
        require(
            evidence == "stand-in", "native Run 4 requires the registered owner receipt"
        )
    return _read_d1(m1, host, custody, evidence)


def _read_d1(m1, host, custody, evidence) -> AcceptedBase:
    is_run4 = isinstance(custody, run4.Run4Custody)
    version = 4 if is_run4 else 3
    reservation = f"run{version}"
    journal_name = f"{reservation}.jsonl"
    try:
        require(
            (is_run4 and isinstance(custody.profile, run4.Run4Profile))
            or (
                isinstance(custody, Run3Custody)
                and isinstance(custody.profile, Run3Profile)
            ),
            "wrong D1 custody profile",
        )
        require(
            re.fullmatch(r"[0-9]{8}T[0-9]{6}Z-[0-9a-f]{6}", custody.run_id) is not None
            and re.fullmatch(
                rf"x2_{reservation}_[0-9]{{8}}T[0-9]{{9}}", custody.registration
            )
            is not None,
            f"invalid Run {version} or host registration identity",
        )
        require(
            type(custody.observed_exit) is int
            and custody.observed_exit == 0
            and _clear(custody.terminal_census),
            "missing successful observed host exit and terminal census",
        )
        names = {*OUTPUTS, "summary.json", journal_name}
        pins = dict(custody.sha256)
        require(
            set(pins) == names and all(_digest(x) for x in pins.values()),
            "incomplete independently recorded post-run digests",
        )
        directory = _safe(m1 / "d1" / custody.run_id)
        protocol = _safe(host / custody.registration / "protocol")
        summary = _verified_json(protocol / "summary.json", pins["summary.json"])
        journal_hash, journal_size = _file_sha(protocol / journal_name)
        require(
            journal_size > 0 and journal_hash == pins[journal_name],
            "changed or empty host journal",
        )
        require(
            not (protocol / "watchdog.json").exists(),
            "conflicting emergency terminal evidence",
        )
        base = directory / "base.hsc"
        digest, size = _file_sha(base)
        require(
            size > 0
            and digest == pins["base.hsc"]
            and _same(summary["base_after_close"], {"sha256": digest, "size": size}),
            "closed base size or SHA-256 does not match the accepted source",
        )
        manifest, gate_doc, record, match, validator = (
            _verified_json(directory / name, pins[name]) for name in OUTPUTS[1:]
        )
        parsed = spec_manifest.parse_manifest(manifest)
        spec_manifest.check_ready(parsed)
        require(
            summary["evidence"] == evidence
            and summary["requires_matching_child_exit"] is True
            and type(summary["exit_code"]) is int
            and summary["exit_code"] == 0
            and summary["purpose_met"] is True
            and summary["run_id"] == custody.run_id
            and Path(summary["d1_directory"]) == directory
            and _clear(summary["census_after"])
            and summary["cleanup_errors"] == []
            and summary["deadline_events"] == []
            and _same(
                summary["acceptance"], {"missing": [], "failed": [], "complete": True}
            ),
            f"Run {version} terminal summary does not record a complete native-purpose acceptance",
        )
        before, after = summary["inputs"], summary["inputs_after"]
        require(
            set(before) == REQUIRED_INPUTS
            and all(_digest(h) for h in before.values())
            and _same(after["sha256"], before)
            and bool(summary["d1_source_sha256"])
            and _same(after["d1_source_sha256"], summary["d1_source_sha256"])
            and after["problems"] == {},
            f"Run {version} input or driver integrity failed",
        )
        require(
            record["run_id"] == custody.run_id
            and record["base_case"]["path"] == str(base)
            and type(record["base_case"]["size"]) is int
            and record["base_case"]["size"] == size
            and type(summary["d1_saved_base_size"]) is int
            and summary["d1_saved_base_size"] == size
            and record["outcome"]["status"] == "ok"
            and record["outcome"]["error"] is None
            and _same(summary["gate"], gate_doc)
            and gate_doc["status"] == "ok"
            and gate_doc["failure_label"] is None
            and _same(
                record["gate"],
                {k: gate_doc[k] for k in ("status", "failure_label", "hidden")},
            )
            and record["inputs"]["base_key_inputs"]["manifest_sha256"]
            == parsed.manifest_sha256
            and record["d1_version"]
            == (d1.CS4_PARTIAL_STOICH_VERSION if is_run4 else d1.RUN3_D1_VERSION),
            "D1 provenance or gate mismatch",
        )
        require(
            set(gate_doc) == set(gate.RECORD_KEYS)
            and set(gate_doc["hidden"]) == set(gate.HIDDEN_KEYS)
            and all(
                gate_doc[k] is None for k in ("slacks", "scaled_slacks", "slack_errors")
            )
            and gate_doc["plausibility_flags"] == [],
            f"incomplete Run {version} stage-1 gate record",
        )
        hidden = gate_doc["hidden"]
        require(
            hidden["solver_idle"] is True
            and hidden["timeout"] is False
            and hidden["com_error"] is None
            and hidden["over_specified"] is False
            and hidden["unknown"] == []
            and type(hidden["sentinels"]) is int
            and hidden["sentinels"] == 0
            and hidden["purity_spec_met"] is True
            and _measured(hidden["product_flow_kgmole_h"])
            and not gate.no_product(hidden["product_flow_kgmole_h"])
            and _measured(hidden["balance_rel_error"])
            and 0 <= hidden["balance_rel_error"] <= gate.BALANCE_REL_TOL
            and bool(hidden["columns"])
            and all(v is True for v in hidden["columns"].values())
            and set(hidden["columns"]) == set(hidden["degrees_of_freedom"])
            and all(
                type(v) is int and v >= 0 for v in hidden["degrees_of_freedom"].values()
            )
            and bool(hidden["recycles"])
            and all(
                v == gate.recycle_state(gate.CONVERGED)
                for v in hidden["recycles"].values()
            ),
            "an ok gate contradicts its stored stage-1 measurements",
        )
        matched, coverage = summary["match"], summary["validator"]
        require(
            match["verdict"] == "pass"
            and match["record_exists"] is True
            and match["failed"] == []
            and match["waits"] == []
            and matched["failed"] == []
            and matched["missing"] == []
            and _same(record["reactor_check"], match["reactor_check"])
            and match["reactor_check"]["passed"] is True
            and record["oracle_record"]["sha256"] == before["oracle_record"]
            and _same(record["oracle_record"], match["oracle_record_read"])
            and match["oracle_record"] == record["oracle_record"]["path"]
            and matched["reading_count"] == len(match["readings"]) > 0
            and all(row["result"] == "within" for row in match["readings"]),
            "incomplete or disagreeing oracle comparison",
        )
        read_oracle = run4.oracle_inputs if is_run4 else oracle_inputs
        oracle, oracle_identity = read_oracle(
            custody.profile,
            summary,
            evidence,
            protocol.parent / "probe16_cs4_oracle.json",
            m1 / reservation / "probe16_cs4_oracle.json",
            manifest,
        )
        _check_readings(match)
        law = matched["observed_law"]
        require(law["failed"] == [] and law["missing"] == [], "incomplete observed law")
        _check_law(
            record["observed_law"],
            match["reaction_set"],
            law["rows"],
            parsed.manifest_sha256,
            record,
            summary,
            m1 / reservation / "completed.hsc",
        )
        _check_validator(validator, coverage, before)
        accepted = AcceptedBase(
            base,
            digest,
            size,
            manifest,
            record,
            before,
            coverage["bed_void_fractions"],
            match,
            custody.profile,
        )
        plan = reconstruct_d1_plan(accepted, **custody.profile.d1_files)
        replay = (
            accepted,
            plan,
            summary,
            gate_doc,
            match,
            validator,
            oracle,
            oracle_identity,
        )
        if is_run4:
            journal = checked_bytes(protocol / journal_name, pins[journal_name])
            run4.validate_producer(*replay, journal)
        else:
            validate_producer(*replay)
        return accepted
    except (
        KeyError,
        IndexError,
        TypeError,
        AttributeError,
        OSError,
        ValueError,
    ) as exc:
        if isinstance(exc, MissingSource):
            raise
        raise MissingSource(
            f"Run {version} source is missing or malformed: {exc}"
        ) from exc


def read_accepted_run3(custody: Run3Custody) -> AcceptedBase:
    """Read-only validation of independent host custody at the genuine project locations."""
    require(isinstance(custody, Run3Custody), "Run 3 requires its historical custody")
    return _admit(PROJECT / "runs/m1_cs4", HOST_LOGS, custody, "HYSYS")


def read_accepted_run4() -> AcceptedBase:
    """Admit the one registered host Run 4 after its final publication, without starting E1."""
    with run4.native_custody() as (m1, hosts, custody):
        return _read_d1(m1, hosts, custody, "HYSYS")


def _accepted_run6(m1, hosts, *, standin=None, scratch=None):
    with run6.closed_material(m1, hosts, standin=standin, scratch=scratch) as evidence:
        return AcceptedBase(**evidence)


def read_accepted_run6() -> AcceptedBase:
    """Admit only the published Run 6 at its fixed paths. This does not authorize E1."""
    return _accepted_run6(PROJECT / "runs/m1_cs4", HOST_LOGS)


def reconstruct_d1_plan(
    base: AcceptedBase,
    *,
    d0_record: Path,
    completed: Path,
    design_basis: Path,
    registry: Path,
    workbook: Path,
) -> d1.D1Plan:
    """Rebuild the accepted D1 case lookup from its pinned original, non-oracle inputs."""
    for path, expected_name in (
        (d0_record, "d0_record.json"),
        (completed, "completed.hsc"),
        (design_basis, "design_basis.json"),
        (registry, "hysys_com_facts.json"),
        (workbook, "optim_settings.xlsx"),
    ):
        require(
            path.name == expected_name,
            f"unexpected D1 source file for {expected_name}",
        )
    is_run4 = isinstance(base.profile, run4.Run4Profile)
    is_run6 = isinstance(base.profile, run6.Run6Profile)
    if is_run4:
        run4.verify_sources(base.profile)
    elif not is_run6:
        verify_sources(base.profile)
    from .design_basis import parse_design_basis
    from .hysys.com_facts import load_registry
    from .settings.catalogue import UTILITY_RULES
    from .settings.loader import read_workbook

    with ExitStack() as locks:
        if is_run6:
            run6.check_paths(
                base.profile,
                dict(
                    d0_record=d0_record,
                    completed=completed,
                    design_basis=design_basis,
                    registry=registry,
                    workbook=workbook,
                ),
                locks,
            )
        original = _verified_json(d0_record, base.inputs["d0"])
        basis = parse_design_basis(_verified_json(design_basis, base.inputs["basis"]))
        workbook_bytes = checked_bytes(workbook, base.inputs["workbook"])
        entries = read_workbook(workbook, data=workbook_bytes).wide["tbl_utilities"]
        utilities = {
            row.get("utility"): {
                "hysys_utility_tag": row.get("hysys_utility_tag"),
                "needs_tag": UTILITY_RULES[row.get("utility")].needs_tag,
            }
            for row in entries
        }
        # Keep pathname consumers on the same input objects throughout reconstruction.
        for role, path in (("case", completed), ("registry", registry)):
            stream = locks.enter_context(stable_reader(path))
            require(
                signature(stream)[0] == base.inputs[role], f"changed original D1 {role}"
            )
        plan = d1.plan_d1(
            base.manifest,
            original,
            basis,
            product=("S15", "Benzene"),
            registry=load_registry(registry),
            utilities=utilities,
            case_file=completed,
            run3_acceptance=True,
            partial_held_stoichiometry=is_run4 or is_run6,
            conditioned_cs4=is_run6,
        )
        if is_run6:
            require(
                run6.plan_sha256(plan) == base.profile.plan_digest,
                "Run 6 historical acceptance is retained; the complete live D1Plan differs from the qualified offline reconstruction",
            )
    require(
        _same(d1._thaw(plan.inputs), base.record["inputs"]),
        f"the reconstructed Run {6 if is_run6 else 4 if is_run4 else 3} plan differs from the accepted D1 provenance",
    )
    return plan


@dataclass(frozen=True)
class BaseBinding:
    """Existing base store's attestation. D15 still reserves its source/format."""

    base_case_id: str
    d1_run_id: str
    base_sha256: str
    manifest_sha256: str


@dataclass(frozen=True)
class PhysicalInputs:
    """Inputs supplied by their existing owners. A real D15/physical reader is held.

    d1_files contains the original D0, basis, registry and workbook paths for reconstruct_d1_plan.
    Source binding is checked against the already-accepted D1 record on every use.
    Maps are keyed by their E1 variable IDs (area m², feed flow kgmole/h).
    """

    binding: BaseBinding | None
    d1_files: Mapping[str, Path]
    variables: variables.VariablesFile
    search_settings: Mapping
    reporting_settings: Mapping
    bed_areas_m2: Mapping[str, float]
    bed_void_fractions: Mapping[str, float]
    reference_flows_kgmole_h: Mapping[str, float]
    feed_materials: Mapping[str, str]
    credited_stream_ids: tuple[str, ...] | None
    first_e1_pin: first_only.FirstE1Pin | None = None
    first_e1_point: fixed.FirstE1Point | None = None


class _Application:
    """Bound the Visible assignment G1 makes after dispatch and PID identification."""

    def __init__(self, raw, session, seconds):
        self.raw, self.session, self.seconds = raw, session, seconds

    def __getattr__(self, name):
        return getattr(self.raw, name)

    @property
    def Visible(self):  # noqa: N802 - HYSYS name
        return self.raw.Visible

    @Visible.setter
    def Visible(self, value):  # noqa: N802
        with self.session.deadline(self.seconds):
            self.raw.Visible = value


class M2Session(HysysSession):
    """G1 owns every process. Its normal restart also calls this authenticated open."""

    def __init__(
        self,
        processes,
        dispatch,
        *,
        base,
        copy_path,
        visible_seconds,
        standin_open=None,
        **settings,
    ):
        require(
            _measured(visible_seconds) and visible_seconds > 0,
            "missing visibility deadline",
        )
        self.accepted = base
        self.working = copy_path
        self.standin_open = standin_open

        def dispatch_application(prog_id):
            application = dispatch(prog_id)
            if application is None:
                return None
            return _Application(application, self, visible_seconds)

        super().__init__(processes, dispatch_application, **settings)

    def open(self, path):
        require(
            _safe(Path(path)) == self.working, "G1 was asked to open a different case"
        )
        with stable_reader(self.working) as stream:
            require(
                signature(stream) == (self.accepted.sha256, self.accepted.size),
                "working case changed before open",
            )
            if self.standin_open is not None:
                stream.seek(0)
                self.standin_open(self.working, stream.read())
            return super().open(self.working)


class FirstPaidStart:
    """Use start once on a fresh session. All subsequent restarts are ordinary G1 restarts."""

    def __init__(self, session: HysysSession, prepare_copy: Callable[[], None]):
        require(
            session.app is None
            and session.case is None
            and session.case_path is None
            and session.own_pid is None
            and session.own_started is None
            and session.restarts_without_solve == 0
            and not session.held,
            "M2 requires a pristine session",
        )
        self.session = session
        self.prepare_copy = prepare_copy
        self.attempted = False

    def __getattr__(self, name: str):
        return getattr(self.session, name)

    def restart(self):
        if self.attempted:
            return self.session.restart()
        self.attempted = True
        self.prepare_copy()
        return self.session.start()


def _copy_base(base: AcceptedBase, dest: Path) -> None:
    if isinstance(base.profile, run6.Run6Profile):
        with stable_reader(base.path) as source:
            require(
                run6.same(run6.identity(source), dict(base.profile.base_identity)),
                "Run 6 saved producer identity changed before the M2 copy",
            )
            atomic_copy(base, dest)
    else:
        atomic_copy(base, dest)


def _frozen(folder: RunFolder, *, terminal=False) -> dict:
    """Retrieve the canonical settings of the selected active or explicitly closed C0."""
    data = folder.read_manifest()
    require(data is not None and bool(folder.run_id), "missing C0 invocation")
    selected = [r for r in data["invocations"] if r["run_id"] == folder.run_id]
    require(
        len(selected) == 1 and bool(selected[0].get("ended")) == terminal,
        "C0 invocation is missing, duplicated or ended",
    )
    key = selected[0].get("settings_sha256")
    require(_digest(key), "C0 invocation has no frozen settings")
    _safe(folder.state_path(key))
    settings = folder.read_state(key)
    require(
        settings is not None
        and settings.get("sha256") == key
        and settings_sha256(settings) == key,
        "C0 frozen settings do not match their invocation",
    )
    return settings


def _check_handle(plan, mark, variable):
    """Compare each cs4 marked physical slot with the name/selection passed to E1."""
    path = mark["path"]
    group, uid, *fields = path
    handle = variable.hysys_handle
    member = handle.member.split(" ", 1)[0]
    if group == "streams" and fields == ["molar_flow"]:
        expected = ("stream", plan.d0.streams[uid], "MolarFlow")
    elif (
        group == "units"
        and fields[:1] == ["beds"]
        and fields[2:] == ["specs", "volume"]
    ):
        expected = ("operation", plan.beds[fields[1]].hysys_name, "TubeLengthValue")
    elif group == "units":
        name = plan.d0.operation_of(uid)[0]
        if fields == ["specs", "product_temperature"]:
            outlets = plan.d0.operations[name].products
            require(len(outlets) == 1, f"{uid} has no single temperature outlet")
            expected = ("stream", outlets[0], "Temperature")
        elif fields[:1] == ["splits"] and fields[2:] == ["fraction"]:
            require(
                type(handle.index) is int and handle.index >= 0,
                f"invalid tee index for {variable.id}",
            )
            expected = ("operation", name, "SplitsValue")
        elif fields == ["pressures", "top"]:
            expected = ("tray_section", name + "/Main Tower", "TopStagePressure")
        elif fields == ["stages"]:
            expected = ("tray_section", name + "/Main Tower", "NumberOfTrays")
        elif fields[:1] == ["specs"] and fields[2:] == ["goal"]:
            require(
                handle.spec == plan.spec.units[uid].specs[fields[1]].name,
                f"wrong column specification for {variable.id}",
            )
            expected = ("column_spec", name, "GoalValue")
        else:
            raise MissingSource(f"no cs4 M2 handle binding for {path}")
    else:
        raise MissingSource(f"no cs4 M2 handle binding for {path}")
    require(
        (handle.object, handle.name, member) == expected,
        f"wrong cs4 case handle for {variable.id}",
    )


def _check_physical(base: AcceptedBase, phys: PhysicalInputs, plan: d1.D1Plan) -> None:
    binding = phys.binding
    require(
        isinstance(binding, BaseBinding)
        and isinstance(binding.base_case_id, str)
        and bool(binding.base_case_id.strip())
        and binding.d1_run_id == base.record["run_id"]
        and binding.base_sha256 == base.sha256
        and binding.manifest_sha256 == base.manifest["manifest_sha256"],
        "D15 accepted-base identity binding is missing or belongs to another base",
    )
    require(
        isinstance(plan, d1.D1Plan)
        and plan.manifest_sha256 == binding.manifest_sha256
        and plan.d0.run_id == base.record["d0_run_id"]
        and plan.d0.completed_case["sha256"] == base.inputs["case"]
        and _same(d1._thaw(plan.inputs), base.record["inputs"]),
        "D1 plan, name map or D0 provenance mismatch",
    )
    require(
        _same(base.record["law"], plan.law.as_json())
        and all(
            d1.same_law_value(k, value, getattr(plan.law, k))
            for k, value in base.record["observed_law"]["law"].items()
        )
        and base.record["observed_law"]["reaction"] == plan.law.reaction
        and base.record["observed_law"]["reaction_set"] == plan.set_name,
        "the accepted observed law disagrees with its D1 plan",
    )
    point = phys.first_e1_point
    if point is None:
        variables.check_ready_for_search(phys.variables)
    else:
        require(
            type(point) is fixed.FirstE1Point and phys.first_e1_pin is not None,
            "unregistered E1 fixed point",
        )
        point.check_catalogue(
            binding.manifest_sha256, phys.variables, binding.base_case_id
        )
        point.check_evaluator(
            plan.gate_inputs,
            phys.search_settings,
            phys.reporting_settings,
            phys.bed_areas_m2,
            phys.bed_void_fractions,
            phys.reference_flows_kgmole_h,
        )
    marks = spec_manifest.marks(plan.spec, feeds=phys.feed_materials)
    problems = variables.check_against_manifest(phys.variables, marks)
    require(not problems, "variables/manifest mismatch: " + ", ".join(problems))
    require(
        bool(phys.search_settings)
        and set(phys.search_settings) == set(phys.reporting_settings),
        "both matching search and reporting COM settings are required",
    )
    for mark in marks:
        variable = phys.variables.variable(mark["variable_id"])
        _check_handle(plan, mark, variable)
        if mark["path"][2:3] == ["beds"]:
            name = variable.hysys_handle.name
            require(
                phys.bed_void_fractions.get(variable.id) == base.observed_voids[name],
                f"bed void fraction does not match the accepted validator evidence for {name}",
            )
    m2_regression.check_vector(base, phys, plan, marks)
    reference = base.manifest["streams"]["S1"]["molar_flow"]
    require(
        reference["unit"] == "kgmole/h"
        and reference["value"] == phys.reference_flows_kgmole_h.get("H2_to_tol_fresh"),
        "missing or inconsistent cs4 reference feed in kgmole/h",
    )
    for kind, name, _member in phys.search_settings:
        require(
            name in plan.lookup_names.get(kind, ()),
            f"unknown settings object {kind} {name}",
        )
    require(
        bool(phys.bed_void_fractions)
        and set(phys.bed_areas_m2) == set(phys.bed_void_fractions),
        "missing per-bed area or void fraction",
    )


def _identity(phys, catalogue, settings):
    if phys.first_e1_point is None:
        return e1.search_identity(phys.binding.manifest_sha256, catalogue, settings)
    return phys.first_e1_point.search_identity(
        phys.binding.base_case_id, catalogue, settings
    )


def _stored_variables(search_dir, phys, identity, settings, *, write=False):
    path = _safe(search_dir / "variables.json")
    if path.exists():
        original = variables.load_variables(path)
        require(
            _identity(phys, original, settings) == identity,
            "the stored answered variables differ from this search",
        )
    elif write:
        # This is under E1's exclusive search-folder lock.
        from .run_folder import write_json_atomic

        write_json_atomic(path, phys.variables.as_json())


def _science_reads(engine, plan):
    from .constraints import Read

    reads = list(engine.read_plan())
    raw_plan = e1._check_raw_reads(reads)
    raw_plan["bed_T_out_C"] = {
        b.hysys_name: Read(
            object="stream", name=b.outlet, member="Temperature", unit="C"
        )
        for b in plan.beds
    }
    reads.extend(
        dict(
            group="bed_T_out_C",
            key=b.hysys_name,
            object="stream",
            name=b.outlet,
            member="Temperature",
            unit="C",
            components=None,
            **{"class": "intensive"},
        )
        for b in plan.beds
    )
    return raw_plan, reads


def _closed_subproblems(parts, stop):
    from .engine.loop import STOP_BUDGET

    return isinstance(parts, list) and (
        not parts
        or (
            stop == STOP_BUDGET
            and len(parts) == 1
            and isinstance(parts[0], dict)
            and parts[0].get("reason") == STOP_BUDGET
            and "solver_status" in parts[0]
            and parts[0]["solver_status"] is None
        )
    )


def _search_control(result, record, paid, opts, *, paid_before=None, paid_here=None):
    from .engine.loop import STOP_BUDGET

    parts = (
        []
        if result.backbone is None
        else [
            {
                "name": r.name,
                "reason": r.reason,
                "new_rows": r.new_rows,
                "served": r.served_calls,
                "solver_status": r.solver_status,
            }
            for r in result.backbone.runs
            if not r.completed
        ]
    )
    durable_stop = record.get("stop_rule")
    agrees = result.stop_rule is not None and result.stop_rule == durable_stop
    if durable_stop == STOP_BUDGET:
        agrees = (
            agrees
            and (
                paid == opts.solve_budget
                or paid_before == paid > opts.solve_budget
                and paid_here == 0
            )
            and record.get("stop_limits") == opts.stop_limits()
        )
    return parts, agrees and _closed_subproblems(parts, result.stop_rule)


def _own_checked_terminal(old, account, previous, prior, generation):
    """An interrupted paying invocation can recover a previously checked, durable close."""
    return (
        previous is not None
        and prior is not None
        and not prior.incomplete_objectives
        and old.get("purpose") == "search"
        and old.get("disposition") == "measuring"
        and old.get("entered") is True
        and "observed_terminal" not in old
        and old.get("terminal_generation_sha256") == generation
        and old.get("stop_rule") == prior.stop_rule == account["stop_rule"]
        and account["paid_this_invocation"] > 0
        and all(
            old.get(key) == account[key]
            for key in ("paid_before", "paid_after", "paid_this_invocation")
        )
        and isinstance(old.get("events"), list)
        and _closed_subproblems(old.get("incomplete_subproblems"), prior.stop_rule)
    )


class _ForeignInvocation(MissingSource):
    """The immutable existing C0 claim belongs to a different caller."""


def _claimed(entry, fields):
    receipt = entry.get("m2", {})
    if not isinstance(receipt, dict):
        raise _ForeignInvocation("the existing C0 M2 claim is malformed")
    for key, expected in fields.items():
        if any(
            key in source and source[key] != expected for source in (entry, receipt)
        ):
            raise _ForeignInvocation(
                f"the immutable C0 invocation claims a different {key}"
            )


def _invoke(purpose, base, phys, folder, make_session, clock, sleep):
    with ExitStack() as locks:
        try:
            base, folder = locks.enter_context(
                first_only.dispatch_guard(purpose, base, phys, folder)
            )
        except (AttributeError, KeyError, OSError, TypeError, ValueError) as exc:
            # A foreign or changed request must never claim/close the original invocation.
            raise _ForeignInvocation(str(exc)) from exc
        return _invoke_paid(purpose, base, phys, folder, make_session, clock, sleep)


def _invoke_paid(
    purpose: Purpose,
    base: AcceptedBase,
    phys: PhysicalInputs,
    folder: RunFolder,
    make_session: Callable[[Path], HysysSession],
    clock,
    sleep,
    *,
    qualified_plan=None,
):
    require(folder is not None, "M2 evaluation requires its C0 invocation")
    settings = _frozen(folder)
    with ExitStack() as sources:
        if metrics_engine.full_study_selected(settings):
            entry = single_invocation(folder.read_manifest(), folder.run_id)
            try:
                match_register(
                    entry, base, metrics_engine.FULL_STUDY_VERSION, new_account=True
                )
                stream = sources.enter_context(stable_reader(base.profile.register))
                require(
                    signature(stream)[0] == base.inputs["register"],
                    "the admitted modelling register bytes changed",
                )
            except (OSError, MissingSource) as exc:
                if has_m2_claim(entry):
                    raise _ForeignInvocation(str(exc)) from exc
                raise
        return _run_paid(
            purpose,
            base,
            phys,
            folder,
            make_session,
            clock,
            sleep,
            settings,
            qualified_plan,
        )


def _run_paid(
    purpose, base, phys, folder, make_session, clock, sleep, settings, qualified_plan
):
    require(purpose in ("first-e1", "search"), "unknown M2 purpose")
    require(
        set(phys.d1_files)
        == {"d0_record", "completed", "design_basis", "registry", "workbook"},
        "missing authenticated D1 plan sources",
    )
    plan = qualified_plan or reconstruct_d1_plan(base, **phys.d1_files)
    _check_physical(base, phys, plan)
    _safe(folder.path)
    require(
        isinstance(folder.run_id, str)
        and re.fullmatch(r"[a-zA-Z0-9_-]+", folder.run_id) is not None,
        "invalid C0 invocation path component",
    )
    identity = _identity(phys, phys.variables, settings)
    search_dir = folder.path / "search" / identity.search_id
    _safe_history(search_dir)
    _stored_variables(search_dir, phys, identity, settings)
    copy_path = _safe(folder.path / "m2_work" / folder.run_id / "base.hsc")
    _safe_history(copy_path.parent)
    m2_regression.check_economics(phys, settings, plan)
    study_costing = (
        {"full_study": True, "modelling_register_sha256": base.inputs["register"]}
        if metrics_engine.full_study_selected(settings)
        else {}
    )
    energy_plan = metrics_engine.plan_from_manifest(
        base.manifest,
        product=plan.gate_inputs.product.component,
        components=plan.gate_inputs.component_order,
        molecular_weights=plan.gate_inputs.molecular_weights,
        feeds=phys.feed_materials,
        credited_streams=phys.credited_stream_ids,
        cs4_d1_plan=plan if "capex_inputs" in settings else None,
        **study_costing,
    )
    engine = metrics_engine.MetricsEngine(settings=settings, plan=energy_plan)
    raw_plan, reads = _science_reads(engine, plan)

    def science_inputs(raw_for_run, engine_for_run=None):
        """Bind E1's physical inputs and, for a producing row, its actual E2 configuration."""
        return e1.evaluator_inputs_sha256(
            search_settings=phys.search_settings,
            reporting_settings=phys.reporting_settings,
            bed_areas_m2=phys.bed_areas_m2,
            reference_flows_kgmole_h=phys.reference_flows_kgmole_h,
            bed_void_fractions=phys.bed_void_fractions,
            raw_reads=raw_for_run,
            utilities={s.key: s.utility for s in energy_plan.energy_streams},
            gate_inputs=plan.gate_inputs,
            engine_version=None if engine_for_run is None else engine_for_run.version,
            engine_configuration_sha256=None
            if engine_for_run is None
            else engine_for_run.configuration_sha256,
            ladder_version=recovery.LADDER_VERSION,
        )

    def prior_comparison(row, producing_settings):
        original_engine = metrics_engine.MetricsEngine(
            settings=producing_settings, plan=energy_plan
        )
        original_raw, historic_reads = _science_reads(original_engine, plan)
        require(
            row.get("evaluator_inputs_sha256")
            == science_inputs(original_raw, original_engine),
            "the observed first E1 physical inputs do not reproduce under its producing C0 settings",
        )
        require(
            physical_settings(producing_settings) == physical_settings(settings),
            "the two C0 invocations have different first-E1 physical policy",
        )
        return m2_regression.comparison(
            row,
            base,
            plan,
            energy_plan,
            historic_reads,
            producing_settings,
            phys.search_settings,
        )

    point = phys.first_e1_point
    require(
        point is None or purpose == "first-e1", "the fixed point cannot enter a search"
    )
    spec = SearchSpec.from_variables(phys.variables) if point is None else None
    opts = optimizer_settings(settings)
    search_dir.mkdir(parents=True, exist_ok=True)
    entry = single_invocation(folder.read_manifest(), folder.run_id)
    require(
        all(
            entry.get(k, v) == v
            for k, v in (
                ("base_case_id", phys.binding.base_case_id),
                ("search_id", identity.search_id),
                ("manifest_sha256", identity.manifest_sha256),
            )
        ),
        "the current C0 base or search attribution conflicts",
    )
    old = entry.get("m2") or {}
    from .engine.loop import _named, _process_objectives

    gaps = spec is not None and any(
        _named(engine.missing_by_objective, k) for k in _process_objectives(spec)
    )

    def physical_settings(frozen):
        # Solve budget limits admission. Timeout and product scaling can alter the observation.
        keys = (
            "run.product_name",
            "run.purity_min",
            "run.production_target",
            "run.operating_hours",
            "optimizer.eval_timeout_s",
        )
        return {key: e1._setting(frozen, key) for key in keys}

    comparison_inputs = row_sha(
        {
            "first_e1_settings": physical_settings(settings),
            "com": science_inputs(raw_plan),
            "evaluator_version": identity.evaluation_code_version,
        }
    )
    previous = None
    observed_terminal = None
    predecessor_terminal = None
    prior_terminal = None

    def terminal_generation(rows):
        from .search_evidence import terminal_generation_sha256

        return terminal_generation_sha256(
            folder, identity, phys.binding.base_case_id, rows
        )

    def check_history(ledger):
        nonlocal previous, observed_terminal, predecessor_terminal, prior_terminal
        if phys.first_e1_pin is not None:
            # The evaluator holds the ledger lease here. A row or partial appearing
            # since the initial study check cannot be served or repaired into this run.
            require(
                not ledger.rows and not ledger.path.exists(),
                "first-E1-only authority requires a fresh paid evaluation on an empty ledger",
            )
            if point is not None:
                require(
                    set(search_dir.parent.iterdir()) == {search_dir}
                    and {p.name for p in search_dir.iterdir()}
                    <= {e1.LOCK_NAME, "variables.json"},
                    "foreign history in the dedicated first-E1 study",
                )
                _stored_variables(search_dir, phys, identity, settings)
                return  # This separate study has no earlier E1 or E3 history to reuse.
        if old and "paid_before" in old:
            paid = [
                r["run_id"] for r in ledger.rows if r.get("origin") in e1.SEARCH_ORIGINS
            ]
            before = old["paid_before"]
            if (
                type(before) is not int
                or not 0 <= before <= len(paid)
                or any(r != folder.run_id for r in paid[before:])
            ):
                raise _ForeignInvocation(
                    "the interrupted invocation has a foreign paid baseline"
                )
        prior_sources = []
        prior_terminal = verify_history(
            folder,
            ledger,
            base,
            phys.binding,
            identity,
            phys.variables,
            settings,
            folder.evidence,
            recovering=old.get("purpose") == "search"
            and old.get("disposition") == "measuring",
            terminal_sources=prior_sources,
        )
        # E3's completed-config branch returns entered=False when its three
        # frozen limits match. Early pre-E4 budget stops are explicitly re-entered.
        if (
            purpose == "search"
            and prior_sources
            and prior_terminal is not None
            and prior_terminal.stop_rule
            and not prior_terminal.incomplete_objectives
        ):
            from .engine.record import CONFIG_JSON

            prior_record = SearchRecord(search_dir)
            changed_limits = prior_record.get("stop_limits") != opts.stop_limits()
            if changed_limits or (search_dir / CONFIG_JSON).is_file():
                generation = terminal_generation(ledger.rows)
                prior_manifest = folder.read_manifest()
                receipts = [
                    single_invocation(prior_manifest, run_id)["m2"]
                    for run_id in prior_sources
                ]
                for receipt in receipts:
                    require(
                        receipt.get("entered") is not False
                        and "observed_terminal" not in receipt
                        and receipt.get("terminal_generation_sha256", generation)
                        == generation,
                        "the original E3 closer contradicts the protected terminal generation",
                    )
                target = {
                    "source_run_ids": sorted(prior_sources),
                    "stop_rule": prior_terminal.stop_rule,
                    "generation_sha256": generation,
                }
                if not changed_limits:
                    observed_terminal = target
                elif all("terminal_generation_sha256" in r for r in receipts):
                    # Each named closer independently registered this generation
                    # before the next E3 entry can replace its terminal files.
                    predecessor_terminal = target
        previous = earlier_first(
            folder,
            base,
            phys.binding,
            identity,
            folder.evidence,
            prior_comparison,
            same_search=purpose == "first-e1",
            comparison_inputs=comparison_inputs,
        )
        if purpose == "search":
            require(
                gaps or previous is not None,
                "full search requires a completed first-E1 regression",
            )
        if purpose == "first-e1":
            requested_x = {v.id: v.initial for v in phys.variables.variables}
            cached = next(
                (
                    row
                    for row in ledger.rows
                    if row.get("origin") in e1.SEARCH_ORIGINS
                    and e1._same_x(row.get("x"), requested_x)
                ),
                None,
            )
            if cached is not None:
                resumed = (
                    old.get("purpose") == purpose
                    and old.get("disposition") == "measuring"
                    and cached["run_id"] == folder.run_id
                    and cached["origin"] == "base"
                )
                require(
                    resumed
                    or (
                        previous is not None
                        and previous["row_sha256"] == row_sha(cached)
                    ),
                    "a served first E1 row has no prior checked first-purpose observation",
                )

    account = folder.account
    account.update(
        comparison_inputs_sha256=comparison_inputs,
        design_basis_sha256=base.inputs["basis"],
        design_basis_path=str(base.profile.d1_files["design_basis"]),
        **register_attribution(base),
        base_case_id=phys.binding.base_case_id,
        base_sha256=base.sha256,
        d1_run_id=base.record["run_id"],
        manifest_sha256=identity.manifest_sha256,
        search_id=identity.search_id,
        variables_sha256=identity.variables_sha256,
        settings_sha256=settings["sha256"],
    )
    incomplete = None
    with monitor.error_exit(folder) as guard, ExitStack() as accounting:
        session = make_session(copy_path)

        def prepare_copy():
            _copy_base(base, copy_path)

        lazy = FirstPaidStart(session, prepare_copy)
        guard.register(session=session)

        def protected_history(rows):
            from types import SimpleNamespace

            check_history(
                SimpleNamespace(
                    folder=search_dir, path=search_dir / e1.LEDGER_NAME, rows=rows
                )
            )

        evaluator = e1.Evaluator(
            validate_history=protected_history,
            first_e1_point=point,
            first_e1_pin=phys.first_e1_pin if point is not None else None,
            session=lazy,
            lookup=specification_exec.case_lookup(lazy, plan),
            base_case_path=copy_path,
            search_folder=search_dir,
            variables=phys.variables,
            inputs=plan.gate_inputs,
            settings=settings,
            run_id=folder.run_id,
            base_case_id=phys.binding.base_case_id,
            manifest_sha256=base.manifest["manifest_sha256"],
            search_settings=phys.search_settings,
            reporting_settings=phys.reporting_settings,
            bed_areas_m2=phys.bed_areas_m2,
            bed_void_fractions=phys.bed_void_fractions,
            reference_flows_kgmole_h=phys.reference_flows_kgmole_h,
            raw_reads=raw_plan,
            utilities={s.key: s.utility for s in energy_plan.energy_streams},
            metrics_engine=engine,
            ladder=recovery.Ladder(hysys_gone=lambda: session.app is None, clock=clock),
            clock=clock,
            sleep=sleep,
        )
        guard.register(evaluator=evaluator)

        def capture_budget():
            account["paid_after"] = evaluator.ledger.search_row_count()
            account["paid_this_invocation"] = sum(
                r.get("origin") in e1.SEARCH_ORIGINS
                and r.get("run_id") == folder.run_id
                for r in evaluator.ledger.rows
            )

        if purpose == "first-e1":
            accounting.callback(capture_budget)
        _stored_variables(search_dir, phys, identity, settings, write=True)
        account.update(
            disposition="measuring",
            paid_before=old.get("paid_before", evaluator.ledger.search_row_count()),
            evaluator_inputs_sha256=evaluator.inputs_sha256,
        )
        account.pop("observed_terminal", None)
        account.pop("predecessor_terminal", None)
        if observed_terminal is not None or predecessor_terminal is not None:
            capture_budget()
            if observed_terminal is not None:
                account["observed_terminal"] = observed_terminal
            else:
                account["predecessor_terminal"] = predecessor_terminal
        folder.update_invocation(
            m2=account,
            base_case_id=phys.binding.base_case_id,
            search_id=identity.search_id,
            manifest_sha256=identity.manifest_sha256,
            settings_identity_sha256=identity.settings_identity_sha256,
        )
        require(
            evaluator.search_identity == identity,
            "E1 verified a different search identity",
        )
        if purpose == "first-e1":
            request = evaluator.base_request()
            result = evaluator.evaluate(request)
            regression = m2_regression.comparison(
                result.row,
                base,
                plan,
                energy_plan,
                reads,
                settings,
                phys.search_settings,
                first_e1_point=point,
            )
            account.update(
                paid_after=evaluator.ledger.search_row_count(),
                first_eval_id=result.row["eval_id"],
                first_producer=result.row["run_id"],
                first_row_sha256=row_sha(result.row),
                served=result.served,
                regression=regression,
                metrics=result.row["metrics"],
                gate=result.row["gate"],
                prior_first=previous,
            )
            if not regression["complete"]:
                incomplete = f"first E1 regression incomplete: {regression['missing']}; {regression['failed']}"
            elif regression["d1_differences"]:
                incomplete = (
                    "first E1 difference requiring Haochen's disposition: "
                    + ", ".join(regression["d1_differences"])
                )
        else:
            account["prior_first"] = previous

            def captured_search(evaluate, rows, **kwargs):
                nonlocal incomplete
                try:
                    result = run_search(evaluate, rows, **kwargs)
                    require(
                        type(result.entered) is bool,
                        "E3 did not report its search entry disposition",
                    )
                    record = SearchRecord(search_dir)
                    capture_budget()
                    partial, closed = _search_control(
                        result,
                        record,
                        account["paid_after"],
                        opts,
                        paid_before=account["paid_before"],
                        paid_here=account["paid_this_invocation"],
                    )
                    generation = (
                        terminal_generation(evaluator.ledger.rows) if closed else None
                    )
                    if result.entered:
                        account.pop("observed_terminal", None)
                    if not result.entered or account["paid_this_invocation"]:
                        # New paid rows identify their own writer. A predecessor
                        # link only orders two true closes at the same paid extent.
                        account.pop("predecessor_terminal", None)
                    account.update(
                        entered=result.entered,
                        stop_rule=result.stop_rule,
                        reference_point=record.get("reference_point"),
                        incomplete_subproblems=partial,
                        events=result.events,
                    )
                    if not closed:
                        account.pop("observed_terminal", None)
                        incomplete = f"search incomplete: stop={result.stop_rule}, durable={record.get('stop_rule')}, subproblems={partial}"
                    elif not result.entered:
                        if observed_terminal is None and _own_checked_terminal(
                            old, account, previous, prior_terminal, generation
                        ):
                            # E3 returned a read-only replay on this attempt. The same
                            # C0 invocation already paid for and recorded its own close.
                            account.update(
                                entered=True,
                                incomplete_subproblems=old["incomplete_subproblems"],
                                events=old["events"],
                                terminal_generation_sha256=generation,
                            )
                        elif (
                            observed_terminal is None
                            or prior_terminal is None
                            or prior_terminal.incomplete_objectives
                            or previous is None
                            or observed_terminal["generation_sha256"] != generation
                            or observed_terminal["stop_rule"] != result.stop_rule
                            or account["paid_before"] != account["paid_after"]
                            or account["paid_this_invocation"] != 0
                        ):
                            account.pop("observed_terminal", None)
                            incomplete = "search replay lacks an unchanged independently authenticated terminal"
                    else:
                        terminal = verify_history(
                            folder,
                            evaluator.ledger,
                            base,
                            phys.binding,
                            identity,
                            phys.variables,
                            settings,
                            folder.evidence,
                            publishing=result.entered,
                            recovering=bool(
                                old.get("purpose") == "search"
                                and old.get("disposition") == "measuring"
                            ),
                        )
                        if (
                            terminal is None
                            or terminal.incomplete_objectives
                            or previous is None
                        ):
                            incomplete = "search incomplete: missing corroborated objectives, durable stop or first regression"
                        else:
                            account["terminal_generation_sha256"] = generation
                            # Keep the checked outcome if cleanup or final C0 publication
                            # is interrupted. The ordinary "ended" status is still pending.
                            folder.update_invocation(m2=account)
                    return result
                except BaseException:
                    target = account.pop("observed_terminal", None)
                    capture_budget()
                    if account["paid_this_invocation"]:
                        account.pop("predecessor_terminal", None)
                    if (
                        target is not None
                        and account["paid_this_invocation"] == 0
                        and account["paid_before"] == account["paid_after"]
                    ):
                        try:
                            generation = terminal_generation(evaluator.ledger.rows)
                        except (ValueError, OSError):
                            pass  # Preserve the original failure without claiming an unchanged terminal.
                        else:
                            if generation == target["generation_sha256"]:
                                account["observed_terminal"] = target
                    raise

            result = monitor.guarded_search(
                guard,
                evaluator,
                captured_search,
                base_case_id=phys.binding.base_case_id,
                spec=spec,
                settings=opts,
                record=SearchRecord(search_dir),
                search_id=identity.search_id,
                search_identity=identity,
                settings_sha256=settings["sha256"],
                missing=engine.missing_by_objective,
            )
    if incomplete is not None:
        account["disposition"] = "incomplete"
        raise MissingSource(incomplete)
    return result


# The checked X61 C0 snapshot is distinct from the workbook used by D1.
_FIRST_SETTINGS = (
    "bac153e8b6562b2daa8ec851f160c6d23badc8dfc21d76d8c3bd7ca1bad2223e",
    "eb5eb4511cde955563d6197acb2b084533efafc37178a6112eeb942b5655681c",
    "4b39a30466f0f53a64ddf72c402919b05292ab75e65efb01e938583cb50b467a",
    "fc965d07c756af06bf8c758ab501f09faad4296c2d586270ccb1ae858470fb25",
)
_FIRST_EVIDENCE = "HYSYS"


@dataclass(frozen=True, eq=False)
class _FirstE1Material:
    base: AcceptedBase
    plan: d1.D1Plan
    physical: PhysicalInputs
    folder: RunFolder
    search_identity: e1.SearchIdentity


@dataclass(frozen=True, eq=False)
class _FirstE1Grant:
    material: _FirstE1Material
    stack: ExitStack
    historical: object
    registration_uuid: str
    host: object
    evidence_sha256: str
    once: Lock


_first_grant: _FirstE1Grant | None = None


def _first_host():
    host, _ = run6.first_e1_owner()
    return host


def _first_evidence_hash(base):
    # AcceptedBase contains mutable JSON objects shared with the scientific report.
    return row_sha(
        dict(
            record=base.record,
            match=base.match,
            inputs=base.inputs,
            manifest=base.manifest,
            voids=base.observed_voids,
        )
    )


def _first_settings(folder, locks, terminal):
    resolved, settings_identity, file_hash, workbook_hash = _FIRST_SETTINGS
    entry = single_invocation(folder.read_manifest(), folder.run_id)
    require(
        entry.get("settings_sha256") == resolved
        and entry.get("settings_identity_sha256") == settings_identity
        and entry.get("workbook_sha256") == workbook_hash,
        "the first-E1 original workbook or C0 settings identity differs",
    )
    for path, expected in (
        (folder.settings_path, file_hash),
        (folder.state_path(resolved), file_hash),
        (folder.workbook_copy, workbook_hash),
    ):
        require(
            signature(locks.enter_context(stable_reader(path)))[0] == expected,
            "a first-E1 frozen C0 input differs",
        )
    return _frozen(folder, terminal=terminal)


def _first_material(pin, historical, folder, locks, context, *, terminal):
    phase = "closeout" if terminal else "qualify"
    host = _first_host()
    host.check_context(context, phase)
    require(
        type(locks) is ExitStack
        and context.locks is locks
        and context.historical_receipt is historical
        and type(folder) is RunFolder
        and folder.path == context.study == first_only.STUDY
        and folder.run_id == context.registration["c0_run_id"]
        and type(pin) is first_only.FirstE1Pin
        and asdict(pin) == context.registration["first_e1_pin"],
        "the first-E1 C0, receipt, stack or request pin differs from its registration",
    )
    # That separate context validates the signed auditor, the source loader and the
    # registered host events. Both qualify and closeout consume its held evidence.
    base = AcceptedBase(
        **locks.enter_context(run6.closed_first_e1_material(context, historical))
    )
    if not terminal:
        owner = locks.enter_context(own_invocation(folder))
        folder = locks.enter_context(first_only.paid_manifest(owner, True))
    binding = locks.enter_context(
        first_only.registered_binding(pin, folder, fresh=not terminal)
    )
    settings = _first_settings(folder, locks, terminal)
    require(
        len(folder.read_manifest()["invocations"]) == 1,
        "the original dedicated C0 is no longer unique",
    )
    plan = reconstruct_d1_plan(base, **base.profile.d1_files)
    point = fixed.build_first_e1_point(base, plan)
    physical = PhysicalInputs(
        binding,
        base.profile.d1_files,
        point.variables,
        point.search_settings,
        point.reporting_settings,
        point.bed_areas_m2,
        point.bed_void_fractions,
        point.reference_flows_kgmole_h,
        point.feed_materials,
        point.credited_stream_ids,
        pin,
        point,
    )
    _check_physical(base, physical, plan)
    m2_regression.check_economics(physical, settings, plan)
    identity = _identity(physical, physical.variables, settings)
    require(
        identity.settings_identity_sha256 == _FIRST_SETTINGS[1],
        "the fixed-point A11b differs from its registered C0 settings",
    )
    host.check_context(context, phase)
    return _FirstE1Material(base, plan, physical, folder, identity)


def qualify_first_e1_owner(pin, historical_receipt, folder, locks, *, host_context):
    """Keep the checked original producer, controls and unused C0 in the owner's stack."""
    global _first_grant
    require(_first_grant is None, "a first-E1 admission is already active")
    material = _first_material(
        pin, historical_receipt, folder, locks, host_context, terminal=False
    )
    grant = _FirstE1Grant(
        material,
        locks,
        historical_receipt,
        host_context.registration["registration_uuid"],
        _first_host(),
        _first_evidence_hash(material.base),
        Lock(),
    )

    def release():
        global _first_grant
        if _first_grant is grant:
            _first_grant = None

    locks.callback(release)
    _first_grant = grant
    return material


def inspect_first_e1_owner(pin, historical_receipt, folder, locks, *, host_context):
    """Reconstruct the consumed original C0 and its sources in the read-only supervisor."""
    return _first_material(
        pin, historical_receipt, folder, locks, host_context, terminal=True
    )


def run_first_e1_owner(admission, make_session, *, host_context):
    """Drive one ordinary paid base in the live private worker of its registered host."""
    grant = _first_grant
    require(
        grant is not None
        and admission is grant.material
        and grant.host is _first_host(),
        "missing, expired or read-only first-E1 admission",
    )
    grant.host.check_context(host_context, "live")
    require(
        host_context.locks is grant.stack
        and host_context.historical_receipt is grant.historical
        and host_context.registration["registration_uuid"] == grant.registration_uuid
        and host_context.registration["c0_run_id"] == admission.folder.run_id
        and host_context.registration["first_e1_pin"]
        == asdict(admission.physical.first_e1_pin)
        and grant.evidence_sha256 == _first_evidence_hash(admission.base)
        and run6.plan_sha256(admission.plan) == admission.base.profile.plan_digest,
        "the live first-E1 context, retained producer or qualification changed",
    )
    require(
        grant.once.acquire(blocking=False),
        "the authorized first E1 was already consumed",
    )
    folder, phys = admission.folder, admission.physical
    first_only._study(folder, fresh=True, expected_id=phys.binding.base_case_id)
    folder.evidence = _FIRST_EVIDENCE
    folder.account = dict(
        purpose="first-e1",
        evidence=folder.evidence,
        disposition="preflight",
        paid_before=0,
        paid_after=0,
        paid_this_invocation=0,
    )

    def registered_session(copy_path):
        session = make_session(copy_path)
        require(
            isinstance(session, M2Session)
            and session.working == copy_path
            and session.accepted is admission.base,
            "unregistered first-E1 session or working case",
        )
        grant.host.check_session(host_context, session)
        return session

    try:
        _invoke_paid(
            "first-e1",
            admission.base,
            phys,
            folder,
            registered_session,
            time.monotonic,
            time.sleep,
            qualified_plan=admission.plan,
        )
    except Exception as error:
        entry = single_invocation(folder.read_manifest(), folder.run_id)
        folder.account.update(
            cause=str(error), failed_during=folder.account["disposition"]
        )
        if folder.account["disposition"] != "incomplete":
            folder.account["disposition"] = "failed"
        folder.update_invocation(
            ended=entry.get("ended") or f"M2 first-e1: {error}", m2=folder.account
        )
        return 1
    folder.account["disposition"] = "complete"
    folder.update_invocation(ended="M2 first-e1 complete", m2=folder.account)
    return 0


@dataclass(frozen=True)
class StandinInvocation:
    m1: Path
    hosts: Path
    custody: Run3Custody | run4.Run4Custody | run6.Run6StandinCustody
    physical: PhysicalInputs
    folder: RunFolder
    world: Any


def command(
    purpose: Purpose, argv=None, *, standin: StandinInvocation | None = None
) -> int:
    """Common terminal behavior. No native binding or CLI option releases a gate."""
    parser = argparse.ArgumentParser(
        description=f"Prepare the cs4 M2 {purpose} invocation."
    )
    parser.parse_args(argv)
    try:
        if standin is None:
            m1 = PROJECT / "runs/m1_cs4/d1"
            reason = (
                "no Run 3, Run 4 or Run 6 D1 directory"
                if not m1.is_dir()
                else "awaiting checked host custody and a separately released M2 entry"
            )
            raise MissingSource(
                f"{reason}; D15 base binding, {purpose} bounds and its own steps 0 and 6 required"
            )
        from tests.optim.fake_hysys import FakeHysys, FakeProcessTable

        world = standin.world
        require(
            type(world) is FakeHysys and type(world.table) is FakeProcessTable,
            "the M2 exercise requires the project's fake process table",
        )
        tmp = _safe(PROJECT / "logs/codex_work/scratch")
        for path in (standin.m1, standin.hosts, standin.folder.path):
            require(
                tmp in _safe(path).parents,
                "stand-in I/O must be under the project test temporary root",
            )
        destination = standin.folder.path.resolve()
        protected_roots = [standin.m1 / "d1", standin.hosts]
        if isinstance(standin.custody, run6.Run6StandinCustody):
            protected_roots.append(standin.m1 / "run6")
        for protected in protected_roots:
            require(
                not destination.is_relative_to(protected.resolve()),
                "M2 output folder overlaps D1 evidence",
            )
        scoped = first_only.check_scope(purpose, standin.physical, standin.folder)
        with (
            own_invocation(standin.folder) as owner,
            first_only.paid_manifest(owner, scoped) as folder,
        ):
            # Foreign evidence cannot close the single reserved C0 invocation.
            scoped_base = (
                _admit(standin.m1, standin.hosts, standin.custody, "stand-in")
                if scoped
                else None
            )
            entry = single_invocation(folder.read_manifest(), folder.run_id)
            folder.evidence = "stand-in"
            _claimed(entry, {"purpose": purpose, "evidence": folder.evidence})
            binding = standin.physical.binding
            if entry.get("m2") or any(
                k in entry for k in ("base_case_id", "manifest_sha256", "search_id")
            ):
                if not isinstance(binding, BaseBinding):
                    raise _ForeignInvocation(
                        "cannot authenticate the existing base claim"
                    )
                if (
                    binding.d1_run_id != standin.custody.run_id
                    or binding.base_sha256 != standin.custody.sha256.get("base.hsc")
                ):
                    raise _ForeignInvocation(
                        "the previous C0 base claim conflicts with the supplied custody"
                    )
                point = standin.physical.first_e1_point
                if point is None:
                    named_domain = e1._search_identity_inputs(
                        binding.manifest_sha256, standin.physical.variables, {}
                    )["variables_sha256"]
                else:
                    point.check_catalogue(
                        binding.manifest_sha256,
                        standin.physical.variables,
                        binding.base_case_id,
                    )
                    named_domain = point.variables_identity(binding.base_case_id)
                _claimed(
                    entry,
                    {
                        "base_case_id": binding.base_case_id,
                        "variables_sha256": named_domain,
                        "d1_run_id": standin.custody.run_id,
                        "manifest_sha256": binding.manifest_sha256,
                        "base_sha256": standin.custody.sha256.get("base.hsc"),
                        "settings_sha256": entry.get("settings_sha256"),
                    },
                )
            folder.account = {
                **(entry.get("m2") or {"paid_this_invocation": 0}),
                "purpose": purpose,
                "evidence": folder.evidence,
                "disposition": "preflight",
            }
            try:
                settings = _frozen(folder)
                require(
                    settings["run"]["run_name"]["value"] == folder.run_name,
                    "frozen C0 settings belong to a different run folder",
                )
                if entry.get("m2") or "search_id" in entry:
                    identity = _identity(
                        standin.physical, standin.physical.variables, settings
                    )
                    _claimed(
                        entry,
                        {
                            "search_id": identity.search_id,
                            "variables_sha256": identity.variables_sha256,
                        },
                    )
                try:
                    accepted = scoped_base or _admit(
                        standin.m1, standin.hosts, standin.custody, folder.evidence
                    )
                except (OSError, MissingSource) as exc:
                    if metrics_engine.full_study_selected(settings) and has_m2_claim(
                        entry
                    ):
                        raise _ForeignInvocation(
                            f"cannot authenticate the admitted sources of the existing full-study account: {exc}"
                        ) from exc
                    raise

                def fake_session(path: Path):
                    def install(working, raw):
                        data = json.loads(raw)
                        require(
                            data.get("format") == "cs4-synthetic-case-1",
                            "unknown stand-in case format",
                        )
                        saved = world._base()
                        for key in ("x", "trays", "feed_stage", "lengths", "p_bottom"):
                            saved[key] = data[key]
                        world.files[str(working.resolve())] = saved

                    return M2Session(
                        world.table,
                        world.dispatch,
                        base=accepted,
                        copy_path=path,
                        visible_seconds=10,
                        standin_open=install,
                        timer=world.clock.timer,
                        clock=world.clock,
                        sleep=world.clock.sleep,
                    )

                result = _invoke(
                    purpose,
                    accepted,
                    standin.physical,
                    folder,
                    fake_session,
                    world.clock,
                    world.clock.sleep,
                )
            except _ForeignInvocation:
                raise
            except Exception as error:
                current = single_invocation(folder.read_manifest(), folder.run_id)
                folder.account["cause"] = str(error)
                folder.account["failed_during"] = folder.account["disposition"]
                if folder.account["failed_during"] == "preflight":
                    folder.account["starts_this_attempt"] = 0
                if folder.account["disposition"] != "incomplete":
                    folder.account["disposition"] = "failed"
                folder.update_invocation(
                    ended=current.get("ended")
                    or f"M2 {folder.account['disposition']}: {error}",
                    m2=folder.account,
                )
                raise
            folder.account["disposition"] = "complete"
            folder.update_invocation(ended=f"M2 {purpose} complete", m2=folder.account)
        if purpose == "first-e1":
            print(
                json.dumps(
                    {
                        "evidence": "stand-in",
                        "served": result.served,
                        "eval_id": result.row["eval_id"],
                        "status": result.row["gate"]["status"],
                    }
                )
            )
        else:
            print(json.dumps({"evidence": "stand-in", "stop_rule": result.stop_rule}))
        return 0
    except (
        MissingSource,
        monitor.ErrorExit,
        RunFolderError,
        e1.EvaluatorStop,
        OSError,
        ValueError,
    ) as exc:
        print(f"{purpose}: {exc}", file=sys.stderr)
        return getattr(exc, "exit_code", 1)
