"""Nominal F1 verification from the E1 ledger and E3's frozen phase-1 evidence."""

from __future__ import annotations

import hashlib
import json
import math
import os
from collections.abc import Collection, Mapping, Sequence
from contextlib import ExitStack, contextmanager
from dataclasses import asdict, dataclass, field, replace
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock
from typing import Any, Protocol

from sketch2sim.optim.constraints import ConstraintError, PurityMinConstraint
from sketch2sim.optim.engine.config import optimizer_settings
from sketch2sim.optim.engine.feasibility import (
    is_null,
    measured_scaled_slack,
    total_violation,
)
from sketch2sim.optim.engine.record import (
    CONFIG_JSON,
    SCREENING_JSON,
    SEARCH_JSON,
    SearchRecord,
    read_json,
)
from sketch2sim.optim.engine.reference import (
    measured_feasible,
    objective_value,
)
from sketch2sim.optim.engine.space import SearchSpec
from sketch2sim.optim.evaluator import (
    CHECK_ORIGINS,
    CHECK_SUBJECTS,
    LEDGER_NAME,
    LOCK_NAME,
    REFERENCE_ORIGINS,
    SEARCH_ORIGINS,
    TOLERANCES,
    Evaluation,
    Evaluator,
    EvaluatorError,
    Ledger,
    Request,
    SearchIdentity,
    _Lock,
    converged,
    search_identity,
)
from sketch2sim.optim.gate import SENTINEL
from sketch2sim.optim.hysys import RestartLimit
from sketch2sim.optim.run_folder import RunFolder, sha256_file
from sketch2sim.optim.search_evidence import (
    SearchEvidenceError,
    ordinary_path,
    terminal_invocation_settings,
    verified_invocation_settings,
    verified_presentation_settings,
)
from sketch2sim.optim.variables import VariablesFile, parse_variables

Row = Mapping[str, Any]
PROCESS_OBJECTIVES = ("capex_MUSD", "opex_MUSD_y", "co2e_kg_t")
PRESENTATION_METRICS = (*PROCESS_OBJECTIVES, "energy_GJ_t", "purity")


class VerificationError(ValueError):
    """The observed ledger or its provenance does not support F1 verification."""


def _stopped_at_restart_limit(
    error: RestartLimit, subject: int, rows: Sequence[Row]
) -> VerificationError:
    """F1's own stop when HYSYS refuses a restart during a verify (the advising session's
    order of 5 Dec, about 17:45 UTC). On machine C's search of 5 Dec cold verifies ran into
    the solve limit, each point tried twice, and at the seventh such point in a row the
    session refused the restart for its second try (``RestartLimit``); the error left F1 as
    a HYSYS error, so the run ended by its error exit, which no later invocation can turn
    into a run of record, though every verify row and saved case stood. Raised in its place,
    this error ends the run as F1's failure (the launcher's exit 9, a stop): the verify rows
    written so far stay, and the same command on the same build continues F1 with a new
    HYSYS session, verifying only the subjects still pending. Every other HYSYS error leaves
    F1 as before."""
    checks = [row for row in rows if row.get("origin") == "verify"]
    solved = sum(1 for row in checks if converged(row))
    return VerificationError(
        f"F1 stopped at the session's restart limit ({error}) during the verify of "
        f"subject {subject}; the verify rows written before it stay in the ledger "
        f"({len(checks)}, {solved} of them converged), and the same command on the same "
        "build continues F1 with a new HYSYS session, verifying only the subjects still "
        "pending"
    )


class CheckEvaluator(Protocol):
    """The only E1 operations F1 uses. F1 never opens a simulator or saves a case."""

    base_case_id: str
    run_id: str
    settings_sha256: str
    search_identity: SearchIdentity
    inputs_sha256: str
    ledger: Ledger

    def check_request(self, origin: str, verifies: int) -> Request: ...
    def evaluate(self, request: Request) -> Evaluation: ...


@dataclass(frozen=True)
class VerifiedPoint:
    """The search row, the linked reporting-tolerance row, and its near-limit outcomes."""

    subject: Row
    verify: Row
    at_limit: tuple[str, ...]


@dataclass(frozen=True)
class VerificationGeneration:
    """Observation-time content pins, including every successful E1 verification case."""

    files: tuple[tuple[str, str | None], ...]
    cases: tuple[tuple[int, str], ...]
    invocations: tuple[tuple[str, str], ...]
    result_sha256: str


@dataclass(frozen=True)
class VerificationResult:
    """F1's detached evidence for point delivery and reporting, indexed by search subject."""

    search_id: str
    base_case_id: str
    phase1_complete: bool
    status: str
    rows: tuple[Row, ...]
    front: tuple[VerifiedPoint, ...]
    archive_ranges: dict[str, float]
    dispositions: dict[int, str]
    membership_changed: tuple[int, ...]
    diagnostic: dict[str, Any]
    epsilon: dict[str, float] = field(default_factory=dict)
    epsilon_g: dict[str, float] = field(default_factory=dict)
    epsilon_g_units: dict[str, dict[str, Any]] = field(default_factory=dict)
    pair_evidence: dict[str, Any] = field(default_factory=dict)
    estimator_comparison: dict[str, Any] = field(default_factory=dict)
    estimator_disclosure: dict[str, Any] = field(default_factory=dict)
    identity: SearchIdentity | None = None
    generation: VerificationGeneration | None = None


def _checked_links(
    rows: Sequence[Row], spec: SearchSpec, identity: SearchIdentity
) -> dict:
    """Check E1's exact decision vectors and check subjects before using any stored result."""
    observed: dict[int, Row] = {}
    paid_coordinates = set()
    checks: dict[tuple[str, int], Row] = {}
    inputs = rows[0].get("evaluator_inputs_sha256") if rows else None
    if (
        not isinstance(inputs, str)
        or len(inputs) != 64
        or any(c not in "0123456789abcdef" for c in inputs)
    ):
        raise VerificationError("ledger has no valid E1 input digest")
    for row in rows:
        index = row["eval_id"]
        origin = row.get("origin")
        if type(index) is not int or index != len(observed) + 1:
            raise VerificationError(
                "the ledger IDs must be consecutive positive integers"
            )
        if origin not in TOLERANCES or row.get("tolerances") != TOLERANCES[origin]:
            raise VerificationError(f"row {index} has the wrong origin or tolerances")
        if (
            row.get("manifest_sha256") != identity.manifest_sha256
            or row.get("evaluator_inputs_sha256") != inputs
        ):
            raise VerificationError(
                f"row {index} belongs to a different manifest or E1 inputs"
            )
        settings_sha = row.get("settings_sha256")
        if (
            not isinstance(settings_sha, str)
            or len(settings_sha) != 64
            or any(c not in "0123456789abcdef" for c in settings_sha)
            or not isinstance(row.get("run_id"), str)
            or not row["run_id"].strip()
        ):
            raise VerificationError(
                f"row {index} lacks its originating invocation or frozen settings digest"
            )
        vector = row.get("x")
        if (
            not isinstance(vector, Mapping)
            or set(vector) != set(spec.held)
            or any(is_null(x) for x in vector.values())
        ):
            raise VerificationError(
                f"row {index} has an incomplete or invalid decision vector"
            )
        for candidate in spec.candidates:
            value = vector[candidate.id]
            if not candidate.lower <= value <= candidate.upper or (
                not candidate.searched and value != candidate.initial
            ):
                raise VerificationError(
                    f"row {index} is outside the physical domain of {candidate.id}"
                )
        if origin in SEARCH_ORIGINS:
            coordinates = tuple(vector[name] for name in spec.held)
            if coordinates in paid_coordinates:
                raise VerificationError(
                    f"paid search row {index} repeats a previously served decision vector"
                )
            paid_coordinates.add(coordinates)
        gate = row.get("gate")
        if not isinstance(gate, Mapping) or gate.get("status") not in ("ok", "failed"):
            raise VerificationError(f"row {index} has no observed stage-1 result")
        if gate["status"] == "ok" and (
            is_null(row.get("scale_factor")) or row["scale_factor"] <= 0
        ):
            raise VerificationError(f"row {index} has no positive product scale")
        if origin in CHECK_ORIGINS:
            if row.get("recovery_rung", 0) != 0 or row.get("recovery") is not None:
                raise VerificationError(
                    f"check row {index} contains an E1 recovery ladder"
                )
            target = row.get("verifies")
            subject = observed.get(target) if type(target) is int else None
            if (
                subject is None
                or subject["origin"] not in CHECK_SUBJECTS[origin]
                or not converged(subject)
                or vector != subject["x"]
            ):
                raise VerificationError(
                    f"{origin} row {index} is not linked to the matching earlier search subject"
                )
            if (origin, target) in checks:
                raise VerificationError(
                    f"multiple {origin} receipts for subject {target}"
                )
            checks[origin, target] = row
        elif "verifies" in row:
            raise VerificationError(
                f"search row {index} unexpectedly verifies another row"
            )
        observed[index] = row
    return checks


def _check_identity(record: SearchRecord, identity: SearchIdentity) -> None:
    if record.folder is None:
        raise VerificationError("F1 needs the durable nominal search folder")
    if record.get("search_id") != identity.search_id:
        raise VerificationError(
            "the calculated A11b search identity does not match search.json"
        )
    if (
        record.folder.parent.name.casefold() == "search"
        and record.folder.name != identity.search_id
    ):
        raise VerificationError("the physical search folder and its identity disagree")
    for key, value in identity.as_dict().items():
        if key in record.data and record.data[key] != value:
            raise VerificationError(
                f"the recorded {key} differs from the authenticated inputs"
            )
    keys = set(identity.as_dict()).intersection(record.data)
    if keys and keys != set(identity.as_dict()):
        raise VerificationError(
            "search.json contains only part of its A11b source identity"
        )


def _check_port(
    port: CheckEvaluator,
    folder: Path,
    identity: SearchIdentity,
    base: str,
    rows: Sequence[Row],
) -> None:
    if (
        not isinstance(port.search_identity, SearchIdentity)
        or port.search_identity != identity
    ):
        raise VerificationError("E1 is bound to a different search identity")
    if (
        port.base_case_id != base
        or Path(port.ledger.folder).resolve() != folder.resolve()
    ):
        raise VerificationError("E1 is bound to a different base or search folder")
    if port.inputs_sha256 != rows[0][
        "evaluator_inputs_sha256"
    ] or port.ledger.rows != list(rows):
        raise VerificationError("E1 has different input or ledger evidence")


def _invalid_purity(row, name, constraint):
    """Recognize the specific unpinned E1 catalogue error from this product's observed raw value."""
    if not isinstance(constraint, PurityMinConstraint):
        return False
    gate = row["gate"]
    hidden = gate.get("hidden")
    errors = gate.get("slack_errors")
    if (
        not isinstance(hidden, Mapping)
        or "purity_spec_met" not in hidden
        or hidden["purity_spec_met"] is not None
    ):
        return False
    if not isinstance(errors, Mapping) or name not in errors:
        return False
    for family in ("slacks", "scaled_slacks"):
        if (
            not isinstance(gate.get(family), Mapping)
            or name not in gate[family]
            or gate[family][name] is not None
        ):
            return False
    if (
        constraint.read.object != "stream"
        or constraint.read.member != "ComponentMolarFractionValue"
    ):
        return False
    component = constraint.read.components[0]
    raw = row.get("raw")
    product = raw.get("product") if isinstance(raw, Mapping) else None
    if not isinstance(product, Mapping):
        return False
    measured = product.get(f"x_{component.lower()}")
    if is_null(measured) or measured == SENTINEL or 0 <= measured <= 1:
        return False
    # Reproduce the source's stream, member, component, raw value and error message.
    try:
        constraint.signed_slack(lambda read: {component: measured})
    except ConstraintError as error:
        return list(error.problems) == errors[name]
    return False


def _below_tolerance(row: Row, name: str, width: float) -> bool:
    scaled = measured_scaled_slack(row, name)
    return scaled is not None and (
        scaled < -width or (width == 0.0 and row["gate"]["slacks"][name] < 0)
    )


def _status(
    row: Row, tolerance: Mapping[str, float], constraints: Mapping
) -> str | None:
    if not converged(row):
        return "stage1_failed"
    gate = row["gate"]
    if not isinstance(gate.get("scaled_slacks"), Mapping) or not isinstance(
        gate.get("slacks"), Mapping
    ):
        return "unmeasured_slack"
    unknown = False
    for name, width in tolerance.items():
        scaled = measured_scaled_slack(row, name)
        if scaled is None:
            if _invalid_purity(row, name, constraints[name]):
                return "invalid_purity"
            unknown = True
            continue
        # A negative raw slack may underflow to signed zero after division.
        if _below_tolerance(row, name, width):
            return "slack_below_tolerance"
    if unknown:
        return "unmeasured_slack"
    if any(objective_value(row, k) is None for k in PROCESS_OBJECTIVES):
        return "missing_objective"
    return None


def _candidate_ids(
    pool: Mapping[int, Row], epsilon: Mapping[str, float]
) -> tuple[int, ...]:
    """A competitor must improve every objective by strictly more than its own epsilon."""
    vectors = {
        idx: [row["metrics"][name] for name in PROCESS_OBJECTIVES]
        for idx, row in pool.items()
    }
    widths = tuple(epsilon[k] for k in PROCESS_OBJECTIVES)

    def beats(other, target):
        return all(
            a < b and b - a > e for a, b, e in zip(other, target, widths, strict=True)
        )

    return tuple(
        idx
        for idx, target in vectors.items()
        if not any(beats(other, target) for other in vectors.values())
    )


UNCLAIMED_DIR = "verified_unclaimed"
"""Where a case file that no ledger row claims is moved before its point is solved again (the
advising session's order of 4 Dec, 98.3, item 2): ``<eval_id>.<n>.hsc``, n the first number not
yet taken, in the search folder beside ``verified``."""
UNCLAIMED_RECORD = "verified_unclaimed.jsonl"
"""The record of such moves in the search folder: one line before each move, and one more if
the move fails."""
UNSAVED_RECORD = "verified_unsaved.jsonl"
"""The record of the verify solves whose case was not written (B-S1's request (10): a save that
returned without an error and wrote no file stopped F1 after 45 good saves): one line, written
and synced in the search folder when a converged verify row of this verification finds nothing
under its case's name, or an empty file, before its subject is set aside as not verified
(:data:`UNSAVED`) in place of a stop. A later verification accepts a converged verify row
without its case only where a line names that row, by its subject and its eval id; any other
missing case stops the verification as before."""
UNSAVED = "verify_unsaved"
"""The disposition of a subject whose converged verify row lacks its saved case: not verified,
so neither on the front nor a competitor there, as after a failed verify."""


def _append_record_line(record_file: Path, line: Mapping[str, Any]) -> None:
    """Append one JSON line to :data:`UNCLAIMED_RECORD`, flushed and synced to the disk. A last
    line torn by a stop is closed first, so it stays one unreadable line of its own and never
    joins the new one."""
    data = (json.dumps(line, sort_keys=True) + "\n").encode("utf-8")
    with record_file.open("a+b") as stream:
        if stream.seek(0, os.SEEK_END) > 0:
            stream.seek(-1, os.SEEK_END)
            if stream.read(1) != b"\n":
                data = b"\n" + data
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())


def _set_aside_unclaimed(
    folder: Path, case: Path, index: int, rows: Sequence[Row], run_id: Any
) -> dict[str, Any]:
    """Move aside a case that no ledger row claims (98.3, item 2), with its line in the record.

    A verify solve saves ``verified/<eval_id>.hsc`` before E1 appends its ledger row, so a stop
    between the two, a save that failed after writing part of the file, or a failed append
    leaves a case that no row claims; every later verification refused it, and the run could
    not be resumed without a hand edit. Called just before the point's verify solve: the line
    of :data:`UNCLAIMED_RECORD` (the case's size and SHA-256 and its new name) is written and
    synced first, then the file is moved, unchanged, into :data:`UNCLAIMED_DIR`, so no move
    goes unrecorded. A stop between the line and the move leaves the case in place, and the
    next verification writes a second line for the same move and makes it. A move that fails
    adds a line that says so and stops the verification. A case that a ledger row claims, and
    one that is not one ordinary file, are refused as before, with nothing written. Each line
    names the invocation that verifies and sets the case aside (``verifying_run_id``); the one
    that saved the case is not known, since no row names it (113.3, point (c))."""
    if any(r.get("origin") == "verify" and r.get("verifies") == index for r in rows):
        raise VerificationError(
            f"refusing to set aside the case of subject {index}: a ledger row claims it"
        )
    if case.is_symlink() or not case.is_file() or case.stat().st_nlink != 1:
        raise VerificationError(
            f"refusing an aliased verify destination for subject {index}"
        )
    ordinary_path(case)  # also a redirect that is not a symbolic link
    aside = ordinary_path(folder / UNCLAIMED_DIR, directory=True, allow_missing=True)
    if aside.resolve() != folder.resolve() / UNCLAIMED_DIR or (
        aside.exists() and not aside.is_dir()
    ):
        raise VerificationError(
            f"refusing an aliased folder for the unclaimed case {index}"
        )
    record_file = ordinary_path(folder / UNCLAIMED_RECORD, allow_missing=True)
    try:
        data = case.read_bytes()
    except OSError as error:  # e.g. a case that another process holds open
        raise VerificationError(
            f"the unclaimed case of subject {index} could not be read: {error}"
        ) from error
    aside.mkdir(exist_ok=True)
    n = 1
    target = aside / f"{index}.{n}.hsc"
    while target.exists() or target.is_symlink():
        n += 1
        target = aside / f"{index}.{n}.hsc"
    line = {
        "event": "unclaimed_case_set_aside",
        "subject": index,
        "case": f"verified/{case.name}",
        "moved_to": f"{UNCLAIMED_DIR}/{target.name}",
        "bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        "verifying_run_id": run_id,
        "at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "why": "no ledger row claims it: a verify solve saved it and no row followed (a stop "
        "between the save and the row, a failed save or a failed append); it is moved "
        "aside before the point is solved again",
    }
    _append_record_line(record_file, line)
    try:
        case.rename(target)
    except OSError as error:  # e.g. a case that another process still holds open
        _append_record_line(
            record_file,
            {
                "event": "unclaimed_case_not_moved",
                "subject": index,
                "case": line["case"],
                "moved_to": line["moved_to"],
                "error": str(error),
                "verifying_run_id": run_id,
                "at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            },
        )
        raise VerificationError(
            f"the unclaimed case of subject {index} could not be moved aside: {error}"
        ) from error
    return line


def _verified_case_exists(folder: Path, subject_id: int) -> bool:
    case = folder / "verified" / f"{subject_id}.hsc"
    return (
        case.resolve() == folder.resolve() / "verified" / case.name
        and case.is_file()
        and case.stat().st_nlink == 1
        and case.stat().st_size > 0
    )


def _case_unwritten(folder: Path, subject_id: int) -> bool:
    """True when nothing stands under the subject's case name, or one ordinary empty file: what
    a save leaves that returned without writing its file. A link, a folder or a second name for
    the file is no such save, and its verification stops as before."""
    case = folder / "verified" / f"{subject_id}.hsc"
    if case.is_symlink():
        return False
    if not case.exists():
        return True
    return (
        case.resolve() == folder.resolve() / "verified" / case.name
        and case.is_file()
        and case.stat().st_nlink == 1
        and case.stat().st_size == 0
    )


def _unsaved_rows(folder: Path) -> frozenset[tuple[int, int]]:
    """The (subject, verify eval id) pairs that :data:`UNSAVED_RECORD` names. A line that cannot
    be read (a stop in the middle of a line) names nothing, so its row's missing case still
    stops the verification."""
    record_file = ordinary_path(folder / UNSAVED_RECORD, allow_missing=True)
    if not record_file.exists():
        return frozenset()
    pairs = set()
    for raw in record_file.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            line = json.loads(raw)
        except ValueError:
            continue
        if (
            isinstance(line, Mapping)
            and line.get("event") == "verified_case_missing"
            and type(line.get("subject")) is int
            and type(line.get("verify_eval_id")) is int
        ):
            pairs.add((line["subject"], line["verify_eval_id"]))
    return frozenset(pairs)


def _unsaved_subjects(folder: Path, rows: Sequence[Row]) -> set[int]:
    """The subjects whose converged verify row a line of :data:`UNSAVED_RECORD` names."""
    pairs = _unsaved_rows(folder)
    return {
        row["verifies"]
        for row in rows
        if row.get("origin") == "verify"
        and converged(row)
        and (row.get("verifies"), row.get("eval_id")) in pairs
    }


def _record_unsaved(folder: Path, check: Row, run_id: Any) -> None:
    """The line of :data:`UNSAVED_RECORD` for a converged verify row whose case was not
    written, flushed and synced before its subject is set aside."""
    _append_record_line(
        ordinary_path(folder / UNSAVED_RECORD, allow_missing=True),
        {
            "event": "verified_case_missing",
            "subject": check["verifies"],
            "verify_eval_id": check["eval_id"],
            "case": f"verified/{check['verifies']}.hsc",
            "verifying_run_id": run_id,
            "at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "why": "the verify solve converged and E1 appended its row, but its case was not "
            "written (nothing under its name, or an empty file); the subject is set aside as "
            "not verified, in place of a stop",
        },
    )


def _read_new_verify(
    port: CheckEvaluator,
    subject: Row,
    record: SearchRecord,
    rows: list[Row],
    spec: SearchSpec,
    identity: SearchIdentity,
    base: str,
    invocation: tuple[str, str],
    unsaved: set[int] | None = None,
) -> Row:
    """Ask E1 once and prove that the returned row is the actual new ledger tail. Where
    ``unsaved`` is given, a converged row whose case was not written (:func:`_case_unwritten`)
    is recorded in :data:`UNSAVED_RECORD` and its subject added to ``unsaved``, in place of a
    stop (B-S1's request (10))."""
    assert record.folder is not None
    _check_port(port, record.folder, identity, base, rows)
    index = subject["eval_id"]
    case_folder = ordinary_path(
        record.folder / "verified", directory=True, allow_missing=True
    )
    case = case_folder / f"{index}.hsc"
    if (
        case_folder.resolve() != record.folder.resolve() / "verified"
        or (case_folder.exists() and not case_folder.is_dir())
        or case.is_symlink()
    ):
        raise VerificationError(
            f"refusing an aliased verify destination for subject {index}"
        )
    request = port.check_request("verify", index)
    if not isinstance(request, Request) or (
        request.origin,
        request.verifies,
        request.x,
    ) != ("verify", index, subject["x"]):
        raise VerificationError("E1 returned a request for a different subject")
    if (port.run_id, port.settings_sha256) != invocation:
        raise VerificationError(
            "the bound C0 invocation changed before the verify solve"
        )
    # an unclaimed case: recorded and moved aside after every check of this side, just
    # before its point is solved again (98.3, item 2)
    if case.exists():
        _set_aside_unclaimed(record.folder, case, index, rows, port.run_id)
    try:
        result = port.evaluate(request)
    except RestartLimit as error:  # F1's own stop, not the run's error exit
        raise _stopped_at_restart_limit(error, index, rows) from error
    fresh = record.producing_rows(base, spec.held)
    if (
        not isinstance(result, Evaluation)
        or result.served
        or len(fresh) != len(rows) + 1
        or fresh[:-1] != rows
        or fresh[-1] != result.row
    ):
        raise VerificationError(
            "E1 did not return one durably appended matching verification row"
        )
    check = fresh[-1]
    if (check.get("run_id"), check.get("settings_sha256")) != invocation:
        raise VerificationError(
            "E1 appended a verify receipt from a different C0 invocation"
        )
    if check.get("origin") != "verify" or check.get("verifies") != index:
        raise VerificationError("E1 appended a different origin or subject")
    _checked_links(fresh, spec, identity)
    if converged(check) and not _verified_case_exists(record.folder, index):
        if unsaved is None or not _case_unwritten(record.folder, index):
            raise VerificationError(f"successful verify {index} lacks its saved case")
        _record_unsaved(record.folder, check, port.run_id)
        unsaved.add(index)
    rows.append(check)
    return check


def _classify(
    subjects: Mapping[int, Row],
    verifies: Mapping[int, Row],
    epsilon: Mapping[str, float],
    epsilon_g: Mapping[str, float],
    constraints: Mapping,
    unsaved: Collection[int] = (),
) -> tuple[tuple[int, ...], dict[int, str]]:
    pool = {}
    disposition = {}
    for index, row in subjects.items():
        if index in unsaved:
            disposition[index] = UNSAVED
            continue
        current = verifies.get(index, row)
        status = _status(current, epsilon_g, constraints)
        if status is None:
            pool[index] = current
            disposition[index] = "dominated"
        elif index in verifies:
            disposition[index] = (
                "verify_failed" if status == "stage1_failed" else "verified_" + status
            )
        else:
            disposition[index] = status
    candidates = _candidate_ids(pool, epsilon)
    for index in candidates:
        disposition[index] = (
            "verified_front" if index in verifies else "awaiting_verification"
        )
    return candidates, disposition


_CONVENTIONS = ("nearest_rank", "linear", "higher")
_MIN_PAIRS = 20


def _quantiles(values: Sequence[float]) -> dict[str, float]:
    ordered = sorted(values)
    n = len(ordered)
    left, remainder = divmod(95 * (n - 1), 100)
    right = left + bool(remainder)
    return {
        "nearest_rank": ordered[(95 * n - 1) // 100],
        "linear": ordered[left] + remainder / 100 * (ordered[right] - ordered[left]),
        "higher": ordered[right],
    }


def _digest(row: Row) -> str:
    text = json.dumps(row, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(text.encode("ascii")).hexdigest()


def _metric(row: Row, name: str) -> float | None:
    value = objective_value(row, name)
    if name == "purity" and value is not None and not 0.0 <= value <= 1.0:
        return None
    return value


def _calibrate(
    subjects: Mapping[int, Row],
    checks: Mapping[tuple[str, int], Row],
    constraints: Mapping,
) -> tuple[dict, dict, dict, bool]:
    metrics = {name: {} for name in PRESENTATION_METRICS}
    slacks = {name: {} for name in constraints}
    links = []
    for index, row in subjects.items():
        if row["origin"] not in REFERENCE_ORIGINS or not converged(row):
            continue
        receipt = checks.get(("eps_pair", index))
        link = {
            "subject": index,
            "subject_sha256": _digest(row),
            "check": None,
            "check_sha256": None,
            "status": "missing_receipt",
        }
        links.append(link)
        if receipt is None:
            continue
        link.update(
            check=receipt["eval_id"],
            check_sha256=_digest(receipt),
            status="failed_receipt",
        )
        if not converged(receipt):
            continue
        link["status"] = "observed"
        for channels, read in ((metrics, _metric), (slacks, measured_scaled_slack)):
            for name, differences in channels.items():
                a, b = read(row, name), read(receipt, name)
                if a is not None and b is not None and math.isfinite(d := abs(a - b)):
                    differences[index] = d

    def measure(channels):
        out = {method: {} for method in _CONVENTIONS}
        evidence = {}
        for name, values in channels.items():
            evidence[name] = {
                "usable_subjects": list(values),
                "missing_read_subjects": [
                    r["subject"]
                    for r in links
                    if r["status"] == "observed" and r["subject"] not in values
                ],
                "n": len(values),
            }
            if len(values) >= _MIN_PAIRS:
                for method, width in _quantiles(list(values.values())).items():
                    out[method][name] = width
        return out, evidence

    widths, metric_evidence = measure(metrics)
    slack_widths, slack_evidence = measure(slacks)
    evidence = {
        "estimator": "nearest_rank",
        "percentile": 95,
        "minimum_usable": _MIN_PAIRS,
        "slack_difference": "absolute_scaled",
        "links": links,
        "metrics": metric_evidence,
        "constraints": slack_evidence,
        "alternative_metric_widths": {m: widths[m] for m in _CONVENTIONS[1:]},
        "alternative_scaled_slack_widths": {
            m: slack_widths[m] for m in _CONVENTIONS[1:]
        },
    }
    ready = (
        all(link["status"] != "missing_receipt" for link in links)
        and set(PROCESS_OBJECTIVES) <= widths["nearest_rank"].keys()
        and constraints.keys() <= slack_widths["nearest_rank"].keys()
    )
    return widths, slack_widths, evidence, ready


def _diagnostic(
    subjects: Mapping[int, Row],
    verifies: Mapping[int, Row],
    variables: VariablesFile,
    reason: str,
) -> dict:
    constraints = variables.outcome_constraints()
    stats = {
        name: {
            "unit": constraint.slack_unit,
            "violation_count": 0,
            "unknown_count": 0,
            "stage1_failed_count": 0,
            "best_slack": None,
        }
        for name, constraint in constraints.items()
    }
    least = None
    ties = []
    for idx, subject in subjects.items():
        row = verifies.get(idx, subject)
        if not converged(row):
            for stat in stats.values():
                stat["stage1_failed_count"] += 1
            continue
        complete = True
        for name, stat in stats.items():
            if measured_scaled_slack(row, name) is None:
                if _invalid_purity(row, name, constraints[name]):
                    stat["invalid_purity_count"] = (
                        stat.get("invalid_purity_count", 0) + 1
                    )
                else:
                    stat["unknown_count"] += 1
                complete = False
                continue
            value = row["gate"]["slacks"][name]
            stat["violation_count"] += int(value < 0)
            previous = stat["best_slack"]
            stat["best_slack"] = value if previous is None else max(previous, value)
        score = total_violation(row) if complete else None
        if score is None or not math.isfinite(score):
            continue
        if least is None or score < least:
            least, ties = score, [idx]
        elif score == least:
            ties.append(idx)
    bounds = {}
    for index in ties:
        found = []
        for var in variables.variables:
            low, high = var.numeric_bounds()
            value = subjects[index]["x"][var.id]
            for label, limit in (("lower", low), ("upper", high)):
                if limit == value:
                    found.append(
                        {
                            "id": var.id,
                            "bound": label,
                            "value": value,
                            "unit": var.unit,
                            "source": var.provenance,
                        }
                    )
        bounds[index] = found
    return {
        "reason": reason,
        "constraints": stats,
        "least_violating_eval_ids": tuple(ties),
        "least_total_violation": least,
        "bound_variables": bounds,
    }


def _ranges(subjects: Mapping[int, Row], constraints: Mapping) -> dict[str, float]:
    eligible = [
        r
        for r in subjects.values()
        if converged(r) and measured_feasible(r, tuple(constraints))
    ]
    ranges = {}
    for name in PRESENTATION_METRICS:
        readings = [value for r in eligible if (value := _metric(r, name)) is not None]
        if readings and math.isfinite(span := max(readings) - min(readings)):
            ranges[name] = span
    return ranges


_source_owners: set[Evaluator] = set()
_source_owners_guard = Lock()


@contextmanager
def verification_source_lock(
    folder: Path,
    evaluator: CheckEvaluator | None = None,
    *,
    allow_evaluate: bool = False,
):
    """Protect one authentic nominal folder, reusing the genuine E1 writer when supplied."""
    folder = ordinary_path(folder, directory=True)
    if folder.parent.name.casefold() != "search":
        raise VerificationError(
            "a nominal search must live in its run's search directory"
        )
    for name in (
        LEDGER_NAME,
        SEARCH_JSON,
        CONFIG_JSON,
        SCREENING_JSON,
        "variables.json",
        LOCK_NAME,
        SEARCH_JSON + ".tmp",
    ):
        try:
            ordinary_path(folder / name, allow_missing=True)
        except SearchEvidenceError as error:
            raise VerificationError(str(error)) from error
    if isinstance(evaluator, Evaluator):
        if (
            ordinary_path(evaluator.ledger.folder, directory=True) != folder
            or evaluator._closed
            or evaluator._lock is None
            or evaluator._lock._handle is None
        ):
            raise VerificationError(
                "the supplied E1 must own this search folder and hold its writer lock"
            )
        # The already-open E1 owns the OS lock. Only one F1/F2 caller may borrow it.
        with _source_owners_guard:
            if evaluator in _source_owners:
                raise VerificationError(
                    "another publisher already uses this E1 writer lock"
                )
            _source_owners.add(evaluator)
        try:
            with ExitStack() as lease:
                try:
                    lease.enter_context(
                        evaluator.source_lease(allow_evaluate=allow_evaluate)
                    )
                except EvaluatorError as error:
                    raise VerificationError(
                        "E1 cannot lend its writer lock for this operation"
                    ) from error
                yield
        finally:
            with _source_owners_guard:
                _source_owners.remove(evaluator)
    else:
        # Offline reads and atomic epsilon publication share the existing writer lock.
        lock = _Lock(folder / LOCK_NAME)
        try:
            yield
        finally:
            lock.release()


def _check_measured_slacks(rows, constraints):
    for row in rows:
        if not converged(row):
            continue
        gate = row["gate"]
        for family in ("slacks", "scaled_slacks"):
            present = gate.get(family)
            if isinstance(present, Mapping) and set(present) - constraints.keys():
                raise VerificationError(
                    f"row {row['eval_id']} contains an undeclared {family} entry"
                )
        for name, constraint in constraints.items():
            value = measured_scaled_slack(row, name)
            if value is not None and value != constraint.scale(gate["slacks"][name]):
                raise VerificationError(
                    f"row {row['eval_id']} has inconsistent signed and scaled slack for {name}"
                )


def _compare_recorded_calibration(record, fields, ready):
    prior = set(fields).intersection(record.data)
    if prior:
        if (
            not ready
            or prior != set(fields)
            or any(
                _digest({"value": record.get(k)}) != _digest({"value": v})
                for k, v in fields.items()
            )
        ):
            raise VerificationError(
                "the previous calibration is partial or inconsistent with its ledger receipts"
            )
    return bool(prior)


def verify_front(
    record: SearchRecord,
    variables: VariablesFile,
    settings: Mapping,
    *,
    base_case_id: str,
    manifest_sha256: str,
    evaluator: CheckEvaluator | None = None,
    expected_stop_limits: Mapping[str, int | float] | None = None,
) -> VerificationResult:
    """Recompute nominal F1 against authenticated files. Omit E1 for a zero-solve read.

    A missing reporting-tolerance receipt may be obtained only through the supplied E1.
    Unfinished searches, insufficient evidence, and estimator-sensitive fronts have distinct
    statuses. Their records can still supply a diagnostic. A selected-stop-limits precondition
    compares the caller’s frozen limits under the same source lease as any cold check.
    """
    if (
        record.folder is None
        or not isinstance(base_case_id, str)
        or not base_case_id.strip()
    ):
        raise VerificationError(
            "F1 requires an existing nominal search folder and base identity"
        )
    with verification_source_lock(record.folder, evaluator, allow_evaluate=True):
        current = SearchRecord(record.folder)
        if expected_stop_limits is not None and (
            not isinstance(expected_stop_limits, Mapping)
            or set(expected_stop_limits)
            != {"solve_budget", "hv_window", "hv_plateau_pct"}
            or any(isinstance(value, bool) for value in expected_stop_limits.values())
            or dict(expected_stop_limits) != current.get("stop_limits")
        ):
            raise VerificationError(
                "selected stop limits differ from the current protected E3 search"
            )
        detached = parse_variables(variables.as_json())
        identity = search_identity(manifest_sha256, detached, settings)
        _check_identity(current, identity)
        variables_path = record.folder / "variables.json"
        if (
            variables_path.exists()
            and search_identity(manifest_sha256, read_json(variables_path), settings)
            != identity
        ):
            raise VerificationError(
                "the search folder's answered variables differ from the authenticated source"
            )
        try:
            return _verify_current(
                current, detached, identity, base_case_id, evaluator, settings
            )
        finally:
            record.data = current.data.copy()


def _comparison(
    subjects, verifies, widths, slack_widths, initial_sets, constraints, unsaved=()
) -> dict:
    out = {}
    by_width = {}
    for method in _CONVENTIONS:
        eps, eps_g = widths[method], slack_widths[method]
        key = (tuple(eps[name] for name in PROCESS_OBJECTIVES), tuple(eps_g.items()))
        if key in by_width:
            out[method] = by_width[key]
            continue
        if key not in initial_sets:
            initial_sets[key], _ = _classify(subjects, {}, eps, eps_g, constraints)
        initial = initial_sets[key]
        candidates, dispositions = _classify(
            subjects, verifies, eps, eps_g, constraints, unsaved
        )
        limits = {}
        for idx in candidates:
            if idx not in verifies:
                continue
            gate = verifies[idx]["gate"]
            limits[idx] = tuple(
                name
                for name, tol in eps_g.items()
                if (
                    gate["slacks"][name] == 0
                    if tol == 0
                    else abs(gate["scaled_slacks"][name]) <= tol
                )
            )
        out[method] = {
            "initial_candidates": initial,
            "membership_changed": tuple(sorted(set(initial) ^ set(candidates))),
            "candidates": candidates,
            "pending": tuple(i for i in candidates if i not in verifies),
            "at_limit": limits,
            "dispositions": dispositions,
        }
        by_width[key] = out[method]
    return out


def _stable_front(
    rows,
    subjects,
    verifies,
    widths,
    slack_widths,
    variables,
    record,
    spec,
    identity,
    base,
    evaluator,
    case_pins,
    unsaved,
):
    """Cold-verify the union required for the official front and its linear comparison.
    ``unsaved`` holds the subjects set aside because their case was not written; a fresh
    verify adds to it (:func:`_read_new_verify`)."""
    invocation = (
        (evaluator.run_id, evaluator.settings_sha256) if evaluator is not None else None
    )
    initial_sets = {}
    constraints = variables.outcome_constraints()
    while True:
        comparison = _comparison(
            subjects, verifies, widths, slack_widths, initial_sets, constraints, unsaved
        )
        nominal = comparison["nearest_rank"]
        compared = (nominal, comparison["linear"])
        pending = sorted({idx for c in compared for idx in c["pending"]})
        gaps = {
            "missing_objective",
            "unmeasured_slack",
            "verified_missing_objective",
            "verified_unmeasured_slack",
        }
        if any(gaps.intersection(c["dispositions"].values()) for c in compared):
            return (), "incomplete_evidence", comparison
        if not pending or evaluator is None:
            break
        for idx in pending:
            check = _read_new_verify(
                evaluator,
                subjects[idx],
                record,
                rows,
                spec,
                identity,
                base,
                invocation,
                unsaved,
            )
            _check_measured_slacks([check], variables.outcome_constraints())
            case_pins.update(_observed_cases(record.folder, [check]))
            verifies[idx] = check
    if pending:
        return (), "verification_required", comparison
    front = tuple(
        VerifiedPoint(subjects[idx], verifies[idx], nominal["at_limit"][idx])
        for idx in nominal["candidates"]
    )
    return front, "verified_front" if front else "diagnostic_no_feasible", comparison


def _estimator_disclosure(
    variables, subjects, verifies, comparison, widths, slack_widths, evidence, status
):
    """Describe the paired thresholds and every change on the same cold observations."""
    official, alternative = "nearest_rank", "linear"
    constraints = variables.outcome_constraints()
    objective_units = {o.id: o.unit for o in variables.objectives or ()}
    objectives = {
        name: {
            "count": evidence["metrics"][name]["n"],
            "unit": objective_units.get(name),
            official: widths[official].get(name),
            alternative: widths[alternative].get(name),
        }
        for name in PROCESS_OBJECTIVES
    }

    def physical_width(width, scale):
        if width is None:
            return None
        value = width * scale
        return value if math.isfinite(value) else None

    slacks = {
        name: {
            "count": evidence["constraints"][name]["n"],
            "unit": "-",
            "physical_unit": constraint.slack_unit,
            "physical_scale": constraint.slack_scale.value,
            "physical_widths": {
                method: physical_width(
                    slack_widths[method].get(name), constraint.slack_scale.value
                )
                for method in (official, alternative)
            },
            official: slack_widths[official].get(name),
            alternative: slack_widths[alternative].get(name),
        }
        for name, constraint in constraints.items()
    }
    complete = status in ("verified_front", "diagnostic_no_feasible") and bool(
        comparison
    )
    result = {
        "official_estimator": official,
        "alternative_estimator": alternative,
        "percentile": 95,
        "status": "complete" if complete else "unavailable",
        "reason": None if complete else status,
        "components": {"objectives": objectives, "constraints": slacks},
        "differences": [],
    }
    if not complete:
        return result
    classes = {method: comparison[method] for method in (official, alternative)}
    rows = {idx: verifies.get(idx, row) for idx, row in subjects.items()}

    def changed_constraints(idx):
        row = rows[idx]
        return {
            name
            for name in constraints
            if _below_tolerance(row, name, slack_widths[official][name])
            != _below_tolerance(row, name, slack_widths[alternative][name])
        }

    def thresholds(peer, idx, method):
        return {
            name
            for name in PROCESS_OBJECTIVES
            if rows[idx]["metrics"][name] - rows[peer]["metrics"][name]
            > widths[method][name]
        }

    for idx in sorted(
        set(classes[official]["candidates"]) | set(classes[alternative]["candidates"])
    ):
        states = {
            method: {
                "on_front": c["dispositions"][idx] == "verified_front",
                "at_limit": list(c["at_limit"].get(idx, ())),
                "disposition": c["dispositions"][idx],
            }
            for method, c in classes.items()
        }
        a, b = states[official], states[alternative]
        if (a["on_front"], a["at_limit"]) == (b["on_front"], b["at_limit"]):
            continue
        affected_slacks = set(a["at_limit"]) ^ set(b["at_limit"])
        affected_objectives = set()
        if a["on_front"] != b["on_front"]:
            affected_slacks.update(changed_constraints(idx))
            absent, present = (
                (alternative, official) if a["on_front"] else (official, alternative)
            )
            if states[absent]["disposition"] == "dominated":
                # Name the width changes on actual dominating pairs, including a
                # competitor admitted only under one of the two slack tolerances.
                for peer, verdict in classes[absent]["dispositions"].items():
                    if verdict not in {"dominated", "verified_front"} or peer == idx:
                        continue
                    if len(thresholds(peer, idx, absent)) != len(PROCESS_OBJECTIVES):
                        continue
                    affected_slacks.update(changed_constraints(peer))
                    affected_objectives.update(
                        set(PROCESS_OBJECTIVES) - thresholds(peer, idx, present)
                    )
        result["differences"].append(
            {
                "eval_id": idx,
                **states,
                "affected_objectives": sorted(affected_objectives),
                "affected_constraints": sorted(affected_slacks),
            }
        )
    return result


def _verify_current(record, variables, identity, base, evaluator, settings):
    from sketch2sim.optim.engine.loop import STOP_BUDGET, STOP_COLLAPSE, STOP_PLATEAU

    spec = SearchSpec.from_variables(variables)
    if tuple((o.id, o.direction) for o in spec.objectives) != tuple(
        (k, "min") for k in PROCESS_OBJECTIVES
    ):
        raise VerificationError(
            "nominal F1 requires the three decided minimization objectives in order"
        )
    assert record.folder is not None
    initial_files = dict(_observed_files(record.folder))
    rows = record.producing_rows(base, spec.held)
    checks = _checked_links(rows, spec, identity)
    if evaluator is not None:
        _check_port(evaluator, record.folder, identity, base, rows)
    run_path = record.folder.parent.parent
    run = RunFolder(run_path.parent, run_path.name)
    config = read_json(record.folder / CONFIG_JSON)
    if config is not None and not isinstance(config, dict):
        raise VerificationError("invalid E3 configuration")
    verified_presentation_settings(run, settings["sha256"], identity)
    producing, actual, terminal = _producing_settings(
        run, rows, identity, base, record, config
    )
    if evaluator is not None:
        bound = verified_invocation_settings(
            run, (), identity, current_run_id=evaluator.run_id, base_case_id=base
        )
        if bound[evaluator.run_id]["sha256"] != evaluator.settings_sha256:
            raise VerificationError(
                "the bound E1 settings digest differs from its publishing C0 invocation"
            )
    from sketch2sim.optim.engine.loop import inspect_search_history

    history = inspect_search_history(
        record,
        spec,
        optimizer_settings(actual),
        base_case_id=base,
        search_identity=identity,
        settings_sha256=actual["sha256"],
    )
    phase1 = history.phase1_complete
    e4 = record.get("e4")
    if e4 is not None:
        kept = set(e4["active_variables"])
        for row in rows:
            if row["origin"] in ("init", "backbone", "densify") and any(
                row["x"][c.id] != c.initial for c in spec.candidates if c.id not in kept
            ):
                raise VerificationError(
                    f"row {row['eval_id']} moved a variable held by the accepted E4 domain"
                )
    constraints = variables.outcome_constraints()
    _check_measured_slacks(rows, constraints)
    subjects = {row["eval_id"]: row for row in rows if row["origin"] in SEARCH_ORIGINS}
    verifies = {idx: row for (origin, idx), row in checks.items() if origin == "verify"}
    unsaved = _unsaved_subjects(record.folder, rows)
    for idx, check in verifies.items():
        if idx in unsaved:
            # the record names its row: its case must still be an unwritten one (amendment
            # 180, 180.5, item 1 (a)); a case there now and the record disagree
            if not _case_unwritten(record.folder, idx):
                raise VerificationError(
                    f"{UNSAVED_RECORD} names the verify row {check['eval_id']} of subject "
                    f"{idx} as unsaved, but verified/{idx}.hsc is not an unwritten case "
                    "(nothing, or one ordinary empty file)"
                )
            continue  # its case was not written, and the record names its row
        if converged(check) and not _verified_case_exists(record.folder, idx):
            raise VerificationError(f"successful verify {idx} lacks its saved case")

    case_pins = dict(_observed_cases(record.folder, rows))
    stop = record.get("stop_rule")
    if stop not in (None, STOP_BUDGET, STOP_PLATEAU, STOP_COLLAPSE):
        raise VerificationError("the recorded search has an unknown stop rule")
    if stop not in (None, STOP_BUDGET) and not phase1:
        raise VerificationError("a post-phase-1 stop has no frozen phase-1 boundary")
    statuses = {
        idx: "awaiting_calibration" if converged(r) else "stage1_failed"
        for idx, r in subjects.items()
    }
    front, changed, comparison = (), (), {}
    calibration_subjects = {
        idx: subjects[idx] for idx in history.phase1_subject_ids if idx in subjects
    }
    widths, slack_widths, evidence, ready = _calibrate(
        calibration_subjects, checks, constraints
    )
    fields = {
        "epsilon": widths["nearest_rank"],
        "epsilon_g": slack_widths["nearest_rank"],
        "epsilon_pairs": evidence,
    }
    previously_measured = _compare_recorded_calibration(
        record, fields, ready and phase1
    )
    if stop is None:
        status = "search_incomplete"
    elif not phase1:
        status = "diagnostic_before_phase1"
    elif not any(converged(r) for r in subjects.values()):
        status = "diagnostic_no_feasible"
    elif not ready:
        status = "insufficient_calibration"
    else:
        # The complete authenticated calibration survives an interrupted verify batch.
        if not previously_measured:
            record.update(fields)
        front, status, comparison = _stable_front(
            rows,
            subjects,
            verifies,
            widths,
            slack_widths,
            variables,
            record,
            spec,
            identity,
            base,
            evaluator,
            case_pins,
            unsaved,
        )
        nominal = comparison["nearest_rank"]
        statuses = dict(nominal["dispositions"])
        if status == "incomplete_evidence":
            statuses = {
                idx: "verified_candidate"
                if disposition == "verified_front"
                else disposition
                for idx, disposition in statuses.items()
            }
        changed = nominal["membership_changed"]
    scaled = fields["epsilon_g"] if phase1 else {}
    physical = {}
    for name, width in scaled.items():
        magnitude = width * constraints[name].slack_scale.value
        physical[name] = {
            "value": magnitude if math.isfinite(magnitude) else None,
            "unit": constraints[name].slack_unit,
        }
    result = VerificationResult(
        search_id=identity.search_id,
        base_case_id=base,
        phase1_complete=phase1,
        status=status,
        rows=tuple(rows),
        front=front,
        archive_ranges=_ranges(subjects, constraints),
        dispositions=statuses,
        membership_changed=changed,
        diagnostic=_diagnostic(subjects, verifies, variables, status),
        epsilon=fields["epsilon"] if phase1 else {},
        epsilon_g=scaled,
        epsilon_g_units=physical,
        pair_evidence=evidence if phase1 else {},
        estimator_comparison=comparison,
        estimator_disclosure=_estimator_disclosure(
            variables,
            subjects,
            verifies,
            comparison,
            widths,
            slack_widths,
            evidence,
            status,
        ),
        identity=identity,
    )
    if (
        SearchRecord(record.folder).data != record.data
        or record.producing_rows(base, spec.held) != rows
    ):
        raise VerificationError(
            "the E3 state or E1 ledger changed during front verification"
        )
    final_settings, _, final_terminal = _producing_settings(
        run, rows, identity, base, record, config
    )
    if final_terminal != terminal or any(
        run_id not in final_settings or final_settings[run_id] != data
        for run_id, data in producing.items()
    ):
        raise VerificationError(
            "C0 producing sources changed during front verification"
        )
    generation = _generation(record.folder, result, final_settings, terminal)
    if any(
        sha != initial_files[name]
        for name, sha in generation.files
        if name not in (SEARCH_JSON, LEDGER_NAME)
    ):
        raise VerificationError("an E3 source file changed during front verification")
    if dict(generation.cases) != case_pins:
        raise VerificationError(
            "a verified case changed after F1 observed its reporting receipt"
        )
    return replace(result, generation=generation)


def _producing_settings(run, rows, identity, base, record, config):
    authenticated = verified_invocation_settings(
        run,
        rows,
        identity,
        base_case_id=base,
        settings_digests=() if config is None else (config.get("settings_sha256"),),
    )
    configured = (
        None
        if config is None
        else next(
            data
            for data in authenticated.values()
            if data["sha256"] == config["settings_sha256"]
        )
    )
    # An archived configuration identifies settings contents, not every C0 invocation
    # that froze those identical bytes. Publish proven row and terminal producers only.
    sources = {r["run_id"]: authenticated[r["run_id"]] for r in rows}
    if record.get("stop_rule") is None:
        return sources, configured or next(iter(sources.values())), None

    def matches(candidate):
        opt = optimizer_settings(candidate)
        return opt.seed == record.get("seed") and opt.stop_limits() == record.get(
            "stop_limits"
        )

    if configured is not None and not matches(configured):
        raise VerificationError(
            "the historical E3 stop limits disagree with its recorded four-phase configuration"
        )
    # A reporting/verify invocation can share the search, economics and even the
    # full budget. Only paid search rows and a recorded optimizer stop corroborate it.
    funding = tuple(r["run_id"] for r in rows if r["origin"] in SEARCH_ORIGINS)
    closing = dict(
        terminal_invocation_settings(
            run, identity, base, record.get("stop_rule"), paid_run_ids=funding
        )
    )
    if not closing or not all(matches(candidate) for candidate in closing.values()):
        raise VerificationError(
            "no producing C0 invocation corroborates the historical E3 stop limits"
        )
    sources.update(closing)
    # Several agreeing zero-row closes prove the stop jointly, without identifying
    # which finished last. Bind their whole set and keep the single-closer proof.
    ids = tuple(sorted(closing))
    terminal = (ids[0] if len(ids) == 1 else ids, len(funding))
    return sources, configured or next(iter(closing.values())), terminal


_GEN_FILES = (SEARCH_JSON, CONFIG_JSON, SCREENING_JSON, LEDGER_NAME, "variables.json")


def _observed_files(folder: Path) -> tuple:
    return tuple(
        (name, sha256_file(path) if path.exists() else None)
        for name in _GEN_FILES
        for path in [ordinary_path(folder / name, allow_missing=True)]
    )


def _observed_cases(folder, rows):
    unsaved = _unsaved_rows(folder)
    cases = []
    for row in rows:
        if row["origin"] == "verify" and converged(row):
            idx = row["verifies"]
            if (idx, row["eval_id"]) in unsaved:
                continue  # set aside: its case was not written (UNSAVED_RECORD)
            path = ordinary_path(folder / "verified" / f"{idx}.hsc")
            if path.stat().st_size == 0:
                raise VerificationError(
                    f"successful verify {idx} lacks its nonempty saved case"
                )
            cases.append((idx, sha256_file(path)))
    return tuple(sorted(cases))


def _generation(
    folder: Path, result: VerificationResult, states: Mapping[str, dict], terminal
) -> VerificationGeneration:
    files = _observed_files(folder)
    cases = _observed_cases(folder, result.rows)
    invocations = tuple(
        sorted((run_id, data["sha256"]) for run_id, data in states.items())
    )
    digest = _generation_digest(result, files, cases, invocations, terminal)
    return VerificationGeneration(files, cases, invocations, digest)


def _generation_digest(result, files, cases, invocations, terminal):
    return _digest(
        {
            "result": asdict(replace(result, generation=None)),
            "files": files,
            "cases": cases,
            "invocations": invocations,
            "terminal": terminal,
        }
    )


def assert_verification_current(
    search_folder: Path, result: VerificationResult
) -> None:
    """Recheck observed source bytes and F1's returned evidence without a solve or write.

    The calling publisher holds the nominal source lock. Old E1 rows have no save-time
    hash; this guards the bytes F1 could observe and cannot authenticate an earlier file.
    """
    folder = ordinary_path(search_folder, directory=True)
    prior = result.generation
    if (
        prior is None
        or result.identity is None
        or folder.name != result.search_id
        or folder.parent.name.casefold() != "search"
    ):
        raise VerificationError(
            "no matching authenticated F1 generation for this search"
        )
    if prior.files != _observed_files(folder) or prior.cases != _observed_cases(
        folder, result.rows
    ):
        raise VerificationError(
            "the E3 terminal, calibration, ledger, or verified cases changed since F1 observed them"
        )
    if (
        not result.rows
        or tuple(
            SearchRecord(folder).producing_rows(
                result.base_case_id, result.rows[0]["x"]
            )
        )
        != result.rows
    ):
        raise VerificationError(
            "the supplied F1 receipt rows differ from the producing E1 ledger"
        )
    run_path = folder.parent.parent
    states, _, terminal = _producing_settings(
        RunFolder(run_path.parent, run_path.name),
        result.rows,
        result.identity,
        result.base_case_id,
        SearchRecord(folder),
        read_json(folder / CONFIG_JSON),
    )
    if (
        tuple(sorted((run_id, state["sha256"]) for run_id, state in states.items()))
        != prior.invocations
    ):
        raise VerificationError("the producing C0 generation changed")
    if (
        _generation_digest(
            result, prior.files, prior.cases, prior.invocations, terminal
        )
        != prior.result_sha256
    ):
        raise VerificationError(
            "the supplied F1 result or terminal is different from its observed generation"
        )
