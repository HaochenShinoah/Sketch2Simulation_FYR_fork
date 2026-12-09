"""E1, the Evaluator of M2 (plan section 5, row E1; section 7.1, the evaluation).

E1 is the only path from the search to HYSYS and the only writer of the search's ledger
``evaluations.jsonl`` (B1). For one request it looks the request up in the ledger, checks
the budget, writes the request's values through their handles with the solver held,
releases it, waits for quiescence, runs each column that did not converge, gates the point
in two stages with the exact feed scaling to the production target between them, calls
E2's engine when one is given, and appends one row for every point it solves, failures
included.

The renderings are the orchestrator's answers to session I's briefs, taken in auto mode for
Haochen's confirmation: ``orch_decisions_i_e1.md`` (points 1 to 14, cited "point n") and
``orch_decisions_i_e1_2.md`` (the second task, cited "second task, point n"), both in the
round's notes folder (2026-11-28), with the fixes of the review of E1
(``i_e1_review_note.md``, cited by finding id). Each default stands in one named place
below. Built and tested on the fake HYSYS backend (``tests/optim/fake_hysys.py``) only: no
HYSYS run of E1 has been made.

Not built here: the structural write (``T101_N``, point 6), G2's ladder itself (it is
injected, ``ladder``: session L's note, ``i_reply_to_l.md``) and E2 itself (an engine is
injected, second task point 1; its shape is provisional until session K's hand-back).

Code-side slots and files, which the schemas do not hold: the row's ``settings_sha256``,
``evaluator_inputs_sha256``, ``warm_start_noise``, ``e2_flags`` and ``recovery``, the whole
gate record in
``gate``, ``raw.outlet_flows_kgmole_h`` (:data:`CODE_SIDE_SLOTS`), and the lock file
:data:`LOCK_NAME` beside the ledger.
"""

from __future__ import annotations

import copy
import dis
import hashlib
import json
import math
import numbers
import os
import re
import threading
import time
import uuid
from collections.abc import Callable, Mapping, Sequence
from contextlib import ExitStack, contextmanager, nullcontext
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Protocol

from pydantic import ValidationError

from sketch2sim.optim import gate
from sketch2sim.optim import metrics as metrics_module
from sketch2sim.optim.constraints import ConstraintError, Read, Reader, read_value
from sketch2sim.optim.cost_engine import (
    READ_MEMBERS,
    SCREENING_SCOPE,
    SCREENING_VERSION,
    costing_read_members,
    scaled_costing,
)
from sketch2sim.optim.hysys import (
    HysysSession,
    SessionError,
    SessionTimeout,
    StartRefused,
    census,
)
from sketch2sim.optim.run_folder import _private_path, write_json_atomic
from sketch2sim.optim.settings import settings_identity_sha256, settings_sha256
from sketch2sim.optim.settings.loader import canonical_json
from sketch2sim.optim.variables import (
    Variable,
    VariablesError,
    VariablesFile,
    check_bounds,
    check_ready_for_search,
    parse_variables,
)

try:  # the lock of the second-writer guard (second task, point 4)
    import msvcrt
except ImportError:  # pragma: no cover - not Windows
    msvcrt = None
    import fcntl

__all__ = [
    "CHECK_ORIGINS",
    "CHECK_SUBJECTS",
    "CODE_SIDE_SLOTS",
    "CROSS_SECTION_REL_TOL",
    "DRIFT_FRACTION",
    "ENGINE_KEYS",
    "EVALUATION_CODE_VERSION",
    "EXTENSIVE_MEMBERS",
    "INTENSIVE_MEMBERS",
    "LADDER_RUNGS",
    "LEDGER_NAME",
    "LOCK_NAME",
    "OPTIMIZATION_ORIGINS",
    "ORIGINS",
    "QUIESCENCE_POLL_S",
    "REFERENCE_ORIGINS",
    "RAW_GROUPS",
    "SIZING_FAILED",
    "IMPLAUSIBLE_ENERGY",
    "ENERGY_PLAUSIBILITY_K",
    "RECYCLE_AFTER_OPENS",
    "ENERGY_BOUND_QUANTITY",
    "ENERGY_BOUND_OFF_NO_BASE",
    "ENERGY_BOUND_OFF_NO_ENERGY",
    "RPC_GONE",
    "SEARCH_ORIGINS",
    "SETTINGS_READ",
    "SETTING_MEMBERS",
    "TOLERANCES",
    "VERIFIED_DIR",
    "WRITE_KINDS",
    "BudgetSpent",
    "Evaluation",
    "EvaluationMonitor",
    "Evaluator",
    "EvaluatorError",
    "FirstE1AdmissionError",
    "EvaluatorStop",
    "LadderContext",
    "LadderStep",
    "Ledger",
    "Request",
    "SearchIdentity",
    "converged",
    "drifted",
    "energy_bound_record",
    "evaluator_inputs_sha256",
    "is_feasible",
    "metric_ranges",
    "reference_cutoff",
    "reference_rows",
    "scale_factor",
    "search_id",
    "search_identity",
    "target_kg_h",
    "write_kind",
]

# -- the named places of the renderings --------------------------------------------------

LEDGER_NAME = "evaluations.jsonl"
"""The ledger's name in its search folder (point 4; schemas section 12's layout)."""

LOCK_NAME = "evaluations.jsonl.lock"
"""The lock file beside the ledger, a code-side file (second task, point 4)."""

VERIFIED_DIR = "verified"
"""The folder of the cases the ``verify`` rows save, ``verified/<eval_id>.hsc`` (point 4,
point 12; A16d)."""

EVALUATION_CODE_VERSION = "4"
"""The version constant of the evaluation code in the search identity (point 13; A11b),
bumped by hand when a code change can change a row."""

QUIESCENCE_POLL_S = 0.5
"""The poll of the wait for quiescence, in seconds (point 7)."""

DRIFT_FRACTION = 0.01
"""A drift check's tested metric drifts when it differs by more than this fraction of the
metric's range (plan section 7.1, "Warm-start drift": "1 %"; second task, point 2)."""

CROSS_SECTION_REL_TOL = 1e-9
"""How far pi/4 x D^2 x N read from a bed may lie from the caller's cross-section, relative
(second task, point 3)."""

REFERENCE_ORIGINS: tuple[str, ...] = ("base", "screening", "init")
OPTIMIZATION_ORIGINS: tuple[str, ...] = ("backbone", "densify")
SEARCH_ORIGINS: tuple[str, ...] = REFERENCE_ORIGINS + OPTIMIZATION_ORIGINS
CHECK_ORIGINS: tuple[str, ...] = ("verify", "eps_pair", "drift_check")
ORIGINS: tuple[str, ...] = SEARCH_ORIGINS + CHECK_ORIGINS
"""The values of ``origin``: search rows and check rows (B2; schemas section 7)."""

REFERENCE_MIN_FEASIBLE = 10
"""A15: with fewer than this many feasible rows the converged rows are taken."""

CHECK_SUBJECTS: dict[str, tuple[str, ...]] = {
    "verify": SEARCH_ORIGINS,
    "eps_pair": REFERENCE_ORIGINS,
    "drift_check": ("base", "init", *OPTIMIZATION_ORIGINS),
}
"""The origins of the row a check row may check (point 2): a drift check's subject is a
row of origin ``base``, ``init``, ``backbone`` or ``densify`` (plan section 7.1), an
ε pair's a converged row of phases 0 and 1 or the base row (schemas section 7)."""

TOLERANCES: dict[str, str] = {
    **dict.fromkeys(SEARCH_ORIGINS, "search"),
    "drift_check": "search",
    "verify": "reporting",
    "eps_pair": "reporting",
}
"""The tolerances (and so the settings set) of each origin (A16a; schemas section 7)."""

EXTENSIVE_MEMBERS: tuple[str, ...] = (
    "MolarFlow",
    "MassFlow",
    "ComponentMolarFlowValue",
    "HeatFlow",
    "DutyValue",
)
INTENSIVE_MEMBERS: tuple[str, ...] = (
    "Temperature",
    "Pressure",
    "ComponentMolarFractionValue",
)
"""The closed member table of the scaling (point 8): an extensive read is multiplied by
s, an intensive one is not; a read whose member is not exactly one of these names is
refused when the Evaluator is built (R2.2)."""

SETTING_MEMBERS: dict[str, tuple[str, ...]] = {
    "column_flowsheet": ("MaximumIterations",),
    "recycle": (
        "MaximumIterationsValue",
        *(
            f"{s}SensitivityValue"
            for s in ("Flow", "Temp", "Pres", "Comp", "Enth", "VapFrac")
        ),
    ),
}
"""The members a settings set may write, by object word (point 11)."""

SIZING_FAILED = "sizing_failed"
"""Sprint A-S2, Haochen's rule 4 (1 Dec 2026): a point whose HYSYS solve passed stage 1
but whose screening CapEx cannot be sized or priced is a failed evaluation with this
failure class, its reasons kept in the gate record and its raw reads kept in the row
(the G2 ladder never runs on it). Only a screening engine produces it."""

IMPLAUSIBLE_ENERGY = "implausible_energy"
"""Amendment 47 (Haochen's word of 3 Dec 2026, about 18:10; sprint A-S2): E1's plausibility
bound. A point whose energy per tonne of product is more than
:data:`ENERGY_PLAUSIBILITY_K` times the base row's is not a design: a failed evaluation
with this failure class, the ratio in the gate record's ``energy_bound`` block, and no
objective values; its raw reads and its scale factor are kept as for a sizing failure.
The base row is exempt; the launcher's one-in-ten stop does not count this class (it
counts ``sizing_failed`` only); :func:`energy_bound_record` counts it."""

ENERGY_PLAUSIBILITY_K = 100.0
"""K of E1's plausibility bound (amendment 47, 47.2, item 2): one named constant, not a key
of the workbook."""

RECYCLE_AFTER_OPENS = 25
"""E1's planned restart of HYSYS (amendment 59, 59.4, items 3 and 4, with Haochen's word of
4 Dec 2026): before a reopen of ``base.hsc`` that comes anyway, E1 asks the session to end
its own process and start a new one (its ``recycle()``) once the session has opened this
many cases since its last start (its ``opens_since_start``). Each further open in one
process takes longer, and a start costs time and can fail. One named constant, not a key
of the workbook: a planned restart changes no row field and writes no G1 event, so the
evaluation code's version stays (:meth:`Evaluator._planned_restart`)."""

ENERGY_BOUND_QUANTITY = "energy_GJ_t"
"""The bound's quantity: the metric of E2's engine output that the bound compares, the
primary energy per tonne of product (amendment 47, 47.3, item 2)."""

ENERGY_BOUND_OFF_NO_BASE = "no base row of this base case is stored"
ENERGY_BOUND_OFF_NO_ENERGY = "the base row has no energy use to compare with"
"""Why :func:`energy_bound_record` finds the bound off (amendment 47, 47.2, item 5): no
stored base row, or a base row whose energy per tonne is missing, zero or below."""

RAW_GROUPS: tuple[str, ...] = (
    "duties_kW",
    "power_kW",
    "bed_T_out_C",
    "reflux_ratio",
    "outlet_flows_kgmole_h",
    "stream_T_C",
    "component_flows_kgmole_h",
)
"""The groups of ``raw`` filled from the caller's read plan (point 5); ``product``,
``bed_volumes_m3`` and ``utilities`` are E1's own. ``reflux_ratio`` waits for a member of
the scaling's table that reads it (R1.6)."""

SETTINGS_READ: tuple[str, ...] = (
    "run.production_target",
    "run.operating_hours",
    "optimizer.eval_timeout_s",
    "optimizer.solve_budget",
)
"""Every key of ``settings_resolved.json`` that E1 reads (point 13)."""

WRITE_KINDS: tuple[str, ...] = (
    "set_value",
    "tee_split",
    "spec_goal",
    "bed_length",
    "ratio_flow",
)
"""The closed table of write kinds (point 6), chosen by :func:`write_kind`."""

ENGINE_KEYS: tuple[str, ...] = ("metrics", "e2_breakdown", "prices_used", "flags")
"""The keys E2's engine returns, exactly (second task, point 1)."""

LADDER_RUNGS = 4
"""The highest rung a ladder's result may name: row G2's four rungs (re-solve, halve the
step, column, reopen); 0 is no cure (session L's note; the orchestrator's decision of
2026-11-28)."""

CODE_SIDE_SLOTS: tuple[str, ...] = (
    "settings_sha256",
    "evaluator_inputs_sha256",
    "warm_start_noise",
    "e2_flags",
    "recovery",
)
"""The row's slots that the schemas do not hold, written after ``tolerances``."""

RPC_GONE: tuple[int, ...] = (-2147023174, -2147023170)
"""RPC_S_SERVER_UNAVAILABLE and RPC_S_CALL_FAILED: the HRESULTs of a call to a HYSYS that
has gone (P15:42, :44). Without a deadline these identify a B7 crash."""

_HEX64 = re.compile(r"[0-9a-f]{64}")
_MEMBER = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_COM_MEMBER_ERROR = re.compile(
    r"(?:[\w <>-]+\.)+(\w+)|Property '(?:[\w <>-]+\.)+(\w+)' can not be set\."
)
# An isolated E_FAIL, DISP_E_UNKNOWNNAME or DISP_E_MEMBERNOTFOUND means this
# particular supplemental costing input is unavailable at this evaluation.
_COSTING_READ_UNAVAILABLE = {-2147467259, -2147352570, -2147352573}

_LOOKUP_MEMBERS = (
    "Flowsheet",
    "ColumnFlowsheet",
    "Operations",
    "MaterialStreams",
    "EnergyStreams",
    "Specifications",
    "Item",
)


# -- errors ----------------------------------------------------------------------------------


class EvaluatorError(ValueError):
    """A request, an input or a ledger E1 refuses, or a step that cannot go on: in a run it
    is the error exit (A9b)."""


class FirstPoint(Protocol):
    """A fixed first evaluation that a bench driver passes (``first_e1_point``), with the
    checks it carries. E1 imports no module of the bench for it (amendment 12, 12.3,
    stream A-S2, point 3): it asks for this interface, and turns a refusal of one of these
    checks (a ``ValueError``) into an :class:`EvaluatorError`, as it did before. The
    members that E1 reads at solve (the column's stage count and the quench split) are
    part of the interface, so an incomplete object is refused before any session call
    (the advising session's ruling of 2 December 2026)."""

    x: Mapping[str, float]
    stages: int
    quench_name: str
    quench_splits: tuple[float, ...]

    def check_catalogue(
        self, manifest_sha256: str, catalogue: Any, base_case_id: Any
    ) -> Any: ...

    def variables_identity(self, base_case_id: Any) -> str: ...

    def check_evaluator(
        self,
        inputs: Any,
        search: Any,
        reporting: Any,
        areas: Any,
        voids: Any,
        flows: Any,
    ) -> Any: ...

    def check_paths(
        self,
        run_id: Any,
        base_case_id: Any,
        search_folder: Any,
        base_case_path: Any,
        identity: Any,
        settings_sha256: Any,
        pin: Any,
    ) -> Any: ...

    def check_invocation(
        self, run_id: Any, base_case_id: Any, settings_digest: Any, identity: Any
    ) -> Any: ...


_FIRST_POINT_CHECKS: tuple[str, ...] = (
    "check_catalogue",
    "variables_identity",
    "check_evaluator",
    "check_paths",
    "check_invocation",
)


_FIRST_POINT_MEMBERS: tuple[tuple[str, type], ...] = (
    ("stages", int),
    ("quench_name", str),
    ("quench_splits", tuple),
)
"""The members that E1 reads at solve, each with its type."""


def _check_first_point(point: Any) -> None:
    """A first-E1 point has the interface of :class:`FirstPoint`, else E1 refuses it."""
    members = [getattr(point, name, None) for name, _ in _FIRST_POINT_MEMBERS]
    if (
        not isinstance(getattr(point, "x", None), Mapping)
        or not all(callable(getattr(point, name, None)) for name in _FIRST_POINT_CHECKS)
        or not all(
            isinstance(value, kind) and not isinstance(value, bool)
            for value, (_, kind) in zip(members, _FIRST_POINT_MEMBERS)
        )
    ):
        raise EvaluatorError("a verified first-E1 point is required")


class FirstE1AdmissionError(EvaluatorError):
    """The first fixed controls failed before any E1 variable write, release, or payment."""

    def __init__(self, evidence: dict):
        self.evidence = evidence
        super().__init__(
            "first-E1 admission refused before any E1 variable write or solve release; "
            f"zero paid evaluations. {json.dumps(evidence, sort_keys=True)}"
        )


def _first_e1_evidence(phase: str, member: str, error: Exception) -> dict:
    def describe(failure: BaseException) -> dict:
        codes = gate.com_codes(failure)
        return {
            "error_type": type(failure).__name__,
            "message": str(failure),
            "hresult": codes[0] if codes else None,
            "scode": codes[1] if codes else None,
        }

    evidence = {
        "phase": phase,
        "member": member,
        **describe(error),
        "timed_out": gate.is_timeout(error) or gate.is_timeout(error.__cause__),
    }
    if error.__cause__ is not None:
        evidence["cause"] = describe(error.__cause__)
    return evidence


class _FirstE1Recheck(EvaluatorError):
    """A previously admitted point could not verify its fixed controls on a later attempt."""

    def __init__(self, evidence: dict, cause: Exception):
        super().__init__(evidence["message"])
        self.evidence = evidence
        self.cause = cause


class EvaluatorStop(Exception):
    """A stop of the loop, not an error: the loop records the rule that ended it."""


class BudgetSpent(EvaluatorStop):
    """``solve_budget`` search rows are stored: the loop stops (A14a, B2; point 3)."""


class _SettingRefused(EvaluatorError):
    """A setting refusal whose COM failure can be diagnosed after its deadline settles."""


class _SessionCrash(SessionError):
    """A failed COM operation with positive evidence of a lost session."""

    def __init__(
        self,
        record: dict,
        operation: str,
        evidence: str,
        *,
        admission: dict | None = None,
    ) -> None:
        super().__init__(record["hidden"]["com_error"]["message"])
        self.admission = admission
        self.record = record
        self.operation = operation
        self.evidence = evidence
        self.solve_s: float | None = None


class _NoProduct(Exception):
    def __init__(self, snapshot: gate.Snapshot) -> None:
        super().__init__("the product flow gives no scale factor")
        self.snapshot = snapshot


class _DeadlinePassed(SessionTimeout):
    """E1's own clock passed a deadline that the session's alarm should have ended (R1.2):
    raised inside the deadline's block, so the session judges it."""


# -- small helpers ---------------------------------------------------------------------------


def _member(text: str) -> str:
    match = _MEMBER.match(text.strip())
    return match.group(0) if match else text.strip()


def _finite(value: Any, what: str) -> float:
    if isinstance(value, bool) or not isinstance(value, numbers.Real):
        raise EvaluatorError(f"{what} must be a number, not {value!r}")
    try:
        number = float(value)
    except OverflowError:  # R5.10
        raise EvaluatorError(f"{what} is too large for a float") from None
    if not math.isfinite(number):
        raise EvaluatorError(f"{what} must be finite, not {number!r}")
    return number


def _positive(value: Any, what: str) -> float:
    number = _finite(value, what)
    if not number > 0:
        raise EvaluatorError(f"{what} must be above 0, not {number!r}")
    return number


def _text(value: Any, what: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise EvaluatorError(f"{what} must be a non-blank string, not {value!r}")
    return value


def _flag(value: Any, what: str) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, numbers.Integral) and int(value) in (0, 1):
        return bool(value)
    raise EvaluatorError(f"{what}: expected a COM boolean, read {value!r}")


def _sha256(obj: Any) -> str:
    return hashlib.sha256(canonical_json(obj)).hexdigest()


def _as_floats(obj: Any) -> Any:
    """Every number as a float, so that a value hashes the same in every form (R2.1)."""
    if isinstance(obj, bool) or obj is None or isinstance(obj, str):
        return obj
    if isinstance(obj, numbers.Real):
        try:
            return float(obj) + 0.0  # -0.0 and 0 hash the same (V1)
        except OverflowError:
            raise EvaluatorError(f"{obj!r} is too large for a float") from None
    if isinstance(obj, Mapping):
        return {key: _as_floats(value) for key, value in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_as_floats(value) for value in obj]
    return obj


def _same_x(stored: Any, x: Mapping[str, float]) -> bool:
    if not isinstance(stored, Mapping) or set(stored) != set(x):
        return False
    try:
        return all(float(stored[k]) == v for k, v in x.items())
    except (TypeError, ValueError, OverflowError):
        return False


_SESSION_OPEN_CODE = HysysSession.open.__code__


def _internal_reopen_member(
    error: AttributeError, session: HysysSession, base: Path
) -> str | None:
    """Identify the actual proxy access in G1's signed open, excluding argument and log calls."""
    match = _COM_MEMBER_ERROR.fullmatch(str(error))
    member = (match[1] or match[2]) if match else None
    if member not in ("SimulationCases", "Open", "Activate"):
        return None
    trace = error.__traceback__
    while trace is not None:
        frame = trace.tb_frame
        if frame.f_code is _SESSION_OPEN_CODE:
            # M2's FirstPaidStart delegates to the underlying HysysSession. Its actual
            # open must have the same authenticated application, provider and base.
            owner = frame.f_locals["self"]
            if (
                owner.app is not session.app
                or owner.processes is not session.processes
                or (owner.own_pid, owner.own_started)
                != (session.own_pid, session.own_started)
                or frame.f_locals.get("full") != base
            ):
                return None
            instructions = list(dis.get_instructions(_SESSION_OPEN_CODE))
            index = max(
                i for i, op in enumerate(instructions) if op.offset <= trace.tb_lasti
            )
            active = instructions[index]
            if (
                active.opname in ("LOAD_ATTR", "LOAD_METHOD")
                and active.argval == member
            ):
                return member
            if active.opname not in ("CALL", "CALL_METHOD", "CALL_FUNCTION"):
                return None
            # In this method only SimulationCases.Open(...) assigns the local case.
            # The nested str(full) call does not. Activate() has no arguments, and
            # its member load immediately precedes CALL (or PRECALL and CALL).
            if member == "Open" and index + 1 < len(instructions):
                following = instructions[index + 1]
                if following.opname == "STORE_FAST" and following.argval == "case":
                    return member
            if member == "Activate":
                previous = next(
                    (
                        op
                        for op in reversed(instructions[:index])
                        if op.opname != "PRECALL"
                    ),
                    None,
                )
                if (
                    previous
                    and previous.opname in ("LOAD_ATTR", "LOAD_METHOD")
                    and previous.argval == member
                ):
                    return member
            return None
        trace = trace.tb_next
    return None


def _is_rpc_gone(error: BaseException) -> bool:
    codes = gate.com_codes(error)
    return codes is not None and codes[0] in RPC_GONE


def _finite_tree(obj: Any) -> None:
    """Raise OverflowError when a number in ``obj`` is not finite (ported R5 tests)."""
    if isinstance(obj, bool) or obj is None or isinstance(obj, str):
        return
    if isinstance(obj, numbers.Real):
        if not math.isfinite(obj):
            raise OverflowError("a scaled result is not finite")
        return
    if isinstance(obj, Mapping):
        for value in obj.values():
            _finite_tree(value)
    elif isinstance(obj, (list, tuple)):
        for value in obj:
            _finite_tree(value)


# -- the request (point 2) ------------------------------------------------------------------


@dataclass(frozen=True, eq=False)
class Request:
    """A request: ``x`` for every candidate variable, its ``origin`` and, for a check row,
    the ``eval_id`` it ``verifies``; ``acq_s`` is the optimizer's time to propose it."""

    x: Mapping[str, float]
    origin: str
    verifies: int | None = None
    acq_s: float | None = None

    def __post_init__(self) -> None:
        if self.origin not in ORIGINS:
            raise EvaluatorError(
                f"origin {self.origin!r} is none of {', '.join(ORIGINS)}"
            )
        if not isinstance(self.x, Mapping):
            raise EvaluatorError(f"x must be a mapping, not {type(self.x).__name__}")
        x = {
            _text(key, "an id of x"): _finite(value, f"x[{key!r}]")
            for key, value in self.x.items()
        }
        object.__setattr__(self, "x", x)
        if self.is_check:
            if isinstance(self.verifies, bool) or not isinstance(self.verifies, int):
                raise EvaluatorError(
                    f"a {self.origin} row names the eval_id it verifies, not "
                    f"{self.verifies!r}"
                )
        elif self.verifies is not None:
            raise EvaluatorError(f"a {self.origin} row verifies no row")
        if self.acq_s is not None:
            acq_s = _finite(self.acq_s, "acq_s")
            if acq_s < 0:
                raise EvaluatorError(f"acq_s must not be negative, not {acq_s!r}")
            object.__setattr__(self, "acq_s", acq_s)

    @property
    def is_check(self) -> bool:
        """Whether this is a check row (``verify``, ``eps_pair`` or ``drift_check``)."""
        return self.origin in CHECK_ORIGINS


@dataclass(frozen=True)
class Evaluation:
    """What :meth:`Evaluator.evaluate` returns: a copy of the row, and whether the ledger
    served it (B4: a proposal served from the ledger is a trust-region failure)."""

    row: Mapping[str, Any]
    served: bool


# -- identities (point 13) ----------------------------------------------------------------


def _parse_identity_variables(data: Mapping) -> VariablesFile:
    try:
        return parse_variables(data)
    except VariablesError as error:
        raise EvaluatorError(f"variables.json does not parse: {error}") from error


def _search_identity_inputs(
    manifest_sha256: str, variables_json: Any, settings: Mapping
) -> dict[str, str]:
    if isinstance(variables_json, Mapping):
        variables_json = _parse_identity_variables(variables_json)
    if isinstance(variables_json, VariablesFile):
        variables_json = variables_json.as_json()
    if not isinstance(manifest_sha256, str) or not _HEX64.fullmatch(manifest_sha256):
        raise EvaluatorError("manifest_sha256 must be 64 lowercase hex digits")
    if not isinstance(variables_json, Mapping) or not isinstance(settings, Mapping):
        raise EvaluatorError("variables.json and the settings are JSON objects")
    return {
        "evaluation_code_version": _evaluation_code_version(settings),
        "manifest_sha256": manifest_sha256,
        "settings_identity_sha256": settings_identity_sha256(dict(settings)),
        "variables_sha256": _sha256(_as_floats(dict(variables_json))),
    }


def _bind_search_sources(
    identity: SearchIdentity,
    manifest_sha256: str,
    variables_json: Any,
    settings: Mapping,
    *,
    point: FirstPoint | None = None,
    base_case_id: str | None = None,
) -> tuple[VariablesFile, dict]:
    """Initialize the identity and return the same detached inputs for a bound E1."""
    if isinstance(variables_json, VariablesFile):
        variables_json = variables_json.as_json()
    variables = _parse_identity_variables(variables_json)
    if point is None:
        try:
            check_ready_for_search(variables)
        except VariablesError as error:
            raise EvaluatorError(
                f"variables.json is not ready for a search: {error}"
            ) from error
        bounds_problems = check_bounds(variables)
        if bounds_problems:
            raise EvaluatorError("; ".join(bounds_problems))
    else:
        _check_first_point(point)
        try:
            point.check_catalogue(manifest_sha256, variables, base_case_id)
        except EvaluatorError:
            raise
        except ValueError as error:  # the point's refusal: a source is missing
            raise EvaluatorError(str(error)) from error
    if not isinstance(settings, Mapping):
        raise EvaluatorError("variables.json and the settings are JSON objects")
    frozen = copy.deepcopy(dict(settings))
    digest = frozen.get("sha256")
    if not isinstance(digest, str) or digest != settings_sha256(frozen):
        raise EvaluatorError(
            "the settings' sha256 is not the hash of their content: not the frozen settings_resolved.json"
        )
    fields = _search_identity_inputs(manifest_sha256, variables, frozen)
    if point is not None:
        if _setting(frozen, "optimizer.eval_timeout_s") != (60, "s"):
            raise EvaluatorError(
                "the fixed first-E1 evaluation requires its 60 s timeout"
            )
        fields["variables_sha256"] = point.variables_identity(base_case_id)
    for name, value in fields.items():
        object.__setattr__(identity, name, value)
    return variables, frozen


@dataclass(frozen=True, slots=True, init=False)
class SearchIdentity:
    """A11b inputs obtained from a gated manifest digest, answered variables and frozen settings."""

    manifest_sha256: str
    variables_sha256: str
    settings_identity_sha256: str
    evaluation_code_version: str

    def __init__(self, manifest_sha256: str, variables_json: Any, settings: Mapping):
        _bind_search_sources(self, manifest_sha256, variables_json, settings)

    @classmethod
    def _for_evaluator(
        cls,
        manifest_sha256: str,
        variables: VariablesFile,
        settings: Mapping,
        *,
        point: FirstPoint | None = None,
        base_case_id: str | None = None,
    ) -> tuple[SearchIdentity, VariablesFile, dict]:
        identity = object.__new__(cls)
        parsed, frozen = _bind_search_sources(
            identity,
            manifest_sha256,
            variables,
            settings,
            point=point,
            base_case_id=base_case_id,
        )
        return identity, parsed, frozen

    def as_dict(self) -> dict[str, str]:
        """A fresh mapping with the four keys used in the canonical aggregate."""
        return asdict(self)

    @property
    def search_id(self) -> str:
        """SHA-256 of the four canonical inputs required by schema §12."""
        return _sha256(self.as_dict())


def _costing_read_members() -> dict[str, tuple[str, str, str, str]]:
    """The costing read members that E1 knows (amendment 19, 19.3, D2): the chain
    engine's, and those of a registered costing, which win, so that a bench process keeps
    the members it had before D2."""
    members = dict(costing_read_members())
    registered = metrics_module.registered_costing()
    extra = None if registered is None else registered.get("costing_read_members")
    if extra is not None:
        members.update(extra())
    return members


def _evaluation_code_version(settings: Mapping[str, Any]) -> str:
    """The search's code label (amendment 19, 19.3, D2): the label that a registered
    costing gives the workbook (the bench engine registers the labels that E1 gave its
    workbooks before), else E1's own :data:`EVALUATION_CODE_VERSION`."""
    registered = metrics_module.registered_costing()
    label = None if registered is None else registered["search_label"](settings)
    return EVALUATION_CODE_VERSION if label is None else label


def search_identity(
    manifest_sha256: str, variables_json: Any, settings: Mapping
) -> SearchIdentity:
    """Derive verified A11b identity from original inputs supplied to the search."""
    return SearchIdentity(manifest_sha256, variables_json, settings)


def search_id(manifest_sha256: str, variables_json: Any, settings: Mapping) -> str:
    """Compute the original A11b digest, including for pre-search planning inputs."""
    return _sha256(_search_identity_inputs(manifest_sha256, variables_json, settings))


def _set_rows(settings_set: Mapping[tuple[str, str, str], Any]) -> list[list[Any]]:
    return sorted(
        [word, name, member, value]
        for (word, name, member), value in settings_set.items()
    )


RawReadPlan = Mapping[str, Mapping[str, Read]] | Sequence[Mapping[str, Any]]


def evaluator_inputs_sha256(
    *,
    search_settings: Mapping[tuple[str, str, str], Any],
    reporting_settings: Mapping[tuple[str, str, str], Any],
    bed_areas_m2: Mapping[str, float],
    reference_flows_kgmole_h: Mapping[str, float],
    raw_reads: RawReadPlan | None = None,
    utilities: Mapping[str, str] | None = None,
    gate_inputs: gate.GateInputs | None = None,
    bed_void_fractions: Mapping[str, float] | None = None,
    engine_version: str | None = None,
    engine_configuration_sha256: str | None = None,
    ladder_version: str | None = None,
) -> str:
    """The sha256 of the constructor inputs that can change a row and lie outside the
    search identity (point 13; R2.3; second task, points 1 and 3): the two settings sets,
    the bed cross-sections, the reference flows, the raw read plan, the utilities, the
    gate's inputs, the void fractions, E2's engine version and its optional configuration
    digest. An engine with only a version retains the original input hash."""
    groups = _check_raw_reads({} if raw_reads is None else raw_reads)
    inputs = {
        "bed_areas_m2": dict(bed_areas_m2),
        "bed_void_fractions": None
        if bed_void_fractions is None
        else dict(bed_void_fractions),
        "engine_version": engine_version,
        "ladder_version": ladder_version,
        "gate_inputs": None
        if gate_inputs is None
        else gate_inputs.model_dump(mode="json"),
        "raw_reads": {
            group: {key: read.model_dump(mode="json") for key, read in reads.items()}
            for group, reads in groups.items()
        },
        "reference_flows_kgmole_h": dict(reference_flows_kgmole_h),
        "reporting_settings": _set_rows(reporting_settings),
        "search_settings": _set_rows(search_settings),
        "utilities": None if utilities is None else dict(utilities),
    }
    if engine_configuration_sha256 is not None:
        if not isinstance(engine_configuration_sha256, str) or not _HEX64.fullmatch(
            engine_configuration_sha256
        ):
            raise EvaluatorError(
                "metrics_engine.configuration_sha256 must be 64 lowercase hex digits"
            )
        inputs["engine_configuration_sha256"] = engine_configuration_sha256
    return _sha256(inputs)


# -- settings (points 8, 9, 13) ------------------------------------------------------------


def _setting(settings: Mapping, path: str) -> tuple[Any, Any]:
    node: Any = settings
    for part in path.split("."):
        if not isinstance(node, Mapping) or part not in node:
            raise EvaluatorError(f"the settings have no {path}")
        node = node[part]
    if not isinstance(node, Mapping) or "value" not in node or "unit" not in node:
        raise EvaluatorError(f"{path} is not a setting {{value, unit, ...}}: {node!r}")
    if node["value"] is None:
        raise EvaluatorError(f"{path} has no value")
    return node["value"], node["unit"]


def target_kg_h(settings: Mapping) -> float:
    """The production target in kg/h: ``run.production_target`` in kg/h, or in t/y times
    1000 / ``run.operating_hours`` (point 8; the row as ``metrics.production_t_y`` reads
    it)."""
    value, unit = _setting(settings, "run.production_target")
    value = _positive(value, "run.production_target")
    if unit == "kg/h":
        return value
    if unit == "t/y":
        hours, hours_unit = _setting(settings, "run.operating_hours")
        if hours_unit != "h/y":
            raise EvaluatorError(f"run.operating_hours is in {hours_unit!r}, not h/y")
        return value * 1000.0 / _positive(hours, "run.operating_hours")
    raise EvaluatorError(f"run.production_target is in {unit!r}, not kg/h or t/y")


def scale_factor(
    target: float, flow_kgmole_h: float, molecular_weight: float
) -> float | None:
    """s = target (kg/h) / (the product's component flow (kgmole/h) x its molecular
    weight); None for a flow at or below 0, and for an s that is not a finite number above
    0 (R5.6): such a point has no scale factor (point 8; B1)."""
    if not flow_kgmole_h > 0:
        return None
    try:
        s = target / (flow_kgmole_h * molecular_weight)
    except (ZeroDivisionError, OverflowError):
        return None
    return s if math.isfinite(s) and s > 0 else None


def _scaling_reader(reader: Reader, s: float) -> Reader:
    """The reader over the solved values with every extensive read times s (point 8)."""

    def scaled(handle: Any) -> Any:
        value = reader(handle)
        if handle.member not in EXTENSIVE_MEMBERS:
            return value
        if isinstance(value, Mapping):
            return {key: v * s for key, v in value.items()}
        return value * s

    return scaled


def _check_member(handle: Any, where: str) -> None:
    if handle.member not in EXTENSIVE_MEMBERS + INTENSIVE_MEMBERS:
        raise EvaluatorError(
            f"{where}: the member {handle.member!r} is not exactly a name of the "
            "scaling's extensive or intensive table (point 8)"
        )


# -- the drift check's rules (second task, point 2) ----------------------------------------


def is_feasible(row: Mapping[str, Any]) -> bool:
    """Stage 1 ``ok`` and every slack at or above 0; a ``null`` slack is not feasible."""
    record = row.get("gate") if isinstance(row, Mapping) else None
    if not isinstance(record, Mapping) or record.get("status") != "ok":
        return False
    slacks = record.get("slacks")
    if not isinstance(slacks, Mapping):
        return False
    return all(
        isinstance(v, numbers.Real) and not isinstance(v, bool) and v >= 0
        for v in slacks.values()
    )


def converged(row: Mapping[str, Any]) -> bool:
    """Stage 1 ``ok``: the row's gate record has status ``ok`` (the orchestrator's answer to
    session M, 2026-11-28)."""
    record = row.get("gate") if isinstance(row, Mapping) else None
    return isinstance(record, Mapping) and record.get("status") == "ok"


def _fails_on_balance_alone(record: Any) -> bool:
    """Whether a gate record fails on the label ``balance`` alone (amendment 18, K7): the
    rule of the base check, ``plain_base.balance_only``, mirrored here, and compared with
    it by a test where the tree holds both. Its status is ``failed`` and its label
    ``balance``, so by the gate's precedence no label before ``balance`` applies; the
    pin's purity is not read as unmet (``spec_not_met``); and the product flow is not
    ``gate.no_product``."""
    if not isinstance(record, Mapping):
        return False
    if record.get("status") != "failed" or record.get("failure_label") != "balance":
        return False
    hidden = record.get("hidden") if isinstance(record.get("hidden"), Mapping) else {}
    if hidden.get("purity_spec_met") is False:
        return False
    flow = hidden.get("product_flow_kgmole_h")
    return not (
        isinstance(flow, (int, float))
        and not isinstance(flow, bool)
        and gate.no_product(flow)
    )


def reference_cutoff(rows: Sequence[Mapping[str, Any]]) -> int | float:
    """The first stored backbone or densification evaluation ends the reference set."""
    return min(
        (row["eval_id"] for row in rows if row.get("origin") in OPTIMIZATION_ORIGINS),
        default=math.inf,
    )


def reference_rows(
    rows: Sequence[Mapping[str, Any]], base_case_id: str
) -> list[Mapping[str, Any]]:
    """The drift check's row set (A15): the stored rows of ``base_case_id`` of origin
    ``base``, ``screening`` or ``init`` whose ``eval_id`` is below that of the ledger's
    first backbone or densification row (all of them before phase 2); the feasible ones when
    at least :data:`REFERENCE_MIN_FEASIBLE` are feasible, else the converged ones."""
    cut = reference_cutoff(rows)
    pool = [
        r
        for r in rows
        if r.get("base_case_id") == base_case_id
        and r.get("origin") in REFERENCE_ORIGINS
        and r.get("eval_id", math.inf) < cut
    ]
    feasible = [r for r in pool if is_feasible(r)]
    if len(feasible) >= REFERENCE_MIN_FEASIBLE:
        return feasible
    return [r for r in pool if converged(r)]


def _metric_values(row: Mapping[str, Any]) -> dict[str, float]:
    found = row.get("metrics") if isinstance(row, Mapping) else None
    if not isinstance(found, Mapping):
        return {}
    return {
        key: float(value)
        for key, value in found.items()
        if isinstance(value, numbers.Real)
        and not isinstance(value, bool)
        and math.isfinite(value)
    }


def metric_ranges(rows: Sequence[Mapping[str, Any]]) -> dict[str, float]:
    """Max - min of each metric that holds a finite number on at least two of ``rows``."""
    seen: dict[str, list[float]] = {}
    for row in rows:
        for key, value in _metric_values(row).items():
            seen.setdefault(key, []).append(value)
    return {
        key: max(values) - min(values)
        for key, values in seen.items()
        if len(values) >= 2
    }


def drifted(
    check_row: Mapping[str, Any],
    subject_row: Mapping[str, Any],
    ranges: Mapping[str, float],
) -> bool | None:
    """True when a tested metric of the drift check differs from the checked row's by more
    than :data:`DRIFT_FRACTION` x its range; False when at least one metric was tested and
    none drifted; None when nothing was tested. A metric is tested when it holds a finite
    number on both rows and its range is above 0."""
    mine, theirs = _metric_values(check_row), _metric_values(subject_row)
    tested = [
        key
        for key, span in ranges.items()
        if key in mine and key in theirs and math.isfinite(span) and span > 0
    ]
    if not tested:
        return None
    return any(
        abs(mine[key] - theirs[key]) > DRIFT_FRACTION * ranges[key] for key in tested
    )


# -- E1's plausibility bound (amendment 47; sprint A-S2) ------------------------------------


def _energy_value(holder: Any) -> float | None:
    """The bound's quantity of a row or of an engine output, ``metrics.energy_GJ_t``: a
    finite real number, else None."""
    found = holder.get("metrics") if isinstance(holder, Mapping) else None
    value = found.get(ENERGY_BOUND_QUANTITY) if isinstance(found, Mapping) else None
    if isinstance(value, bool) or not isinstance(value, numbers.Real):
        return None
    value = float(value)
    return value if math.isfinite(value) else None


def _energy_bound_base(
    rows: Sequence[Mapping[str, Any]], base_case_id: str
) -> tuple[Mapping[str, Any] | None, float | None]:
    """The stored base row of ``base_case_id`` (A13a: one per base case, its first row) and
    its energy per tonne when that is a number above 0; None in its place turns the bound
    off (amendment 47, 47.2, item 5)."""
    base = next(
        (
            row
            for row in rows
            if isinstance(row, Mapping)
            and row.get("origin") == "base"
            and row.get("base_case_id") == base_case_id
        ),
        None,
    )
    value = None if base is None else _energy_value(base)
    return base, (value if value is not None and value > 0 else None)


def energy_bound_record(
    rows: Sequence[Mapping[str, Any]], base_case_id: str
) -> dict[str, Any]:
    """The run's record of E1's plausibility bound (amendment 47, 47.2, items 4 and 5), from
    a ledger's rows only: K, the label, the quantity, the stored base row's eval id and
    value, whether the bound is on and why it is off, and the rows it failed (all of them,
    and the search rows among them) with their eval ids."""
    base, value = _energy_bound_base(rows, base_case_id)
    failed = [
        row
        for row in rows
        if isinstance(row, Mapping)
        and row.get("base_case_id") == base_case_id
        and isinstance(row.get("gate"), Mapping)
        and row["gate"].get("status") == "failed"
        and row["gate"].get("failure_label") == IMPLAUSIBLE_ENERGY
    ]
    if base is None:
        off = ENERGY_BOUND_OFF_NO_BASE
    elif value is None:
        off = ENERGY_BOUND_OFF_NO_ENERGY
    else:
        off = None
    return {
        "K": ENERGY_PLAUSIBILITY_K,
        "label": IMPLAUSIBLE_ENERGY,
        "quantity": ENERGY_BOUND_QUANTITY,
        "on": off is None,
        "off_reason": off,
        "base_eval_id": None if base is None else base.get("eval_id"),
        "base_energy_GJ_t": value,
        "failed": len(failed),
        "failed_search_rows": sum(
            1 for row in failed if row.get("origin") in SEARCH_ORIGINS
        ),
        "failed_eval_ids": [row.get("eval_id") for row in failed],
    }


# -- the ledger (point 4) ---------------------------------------------------------------------


def _refuse_constant(name: str) -> Any:
    raise ValueError(f"{name} is not a JSON number")


def _evidence_json(data: bytes | str) -> Any:
    """A ledger row or monitor record must have exactly one value for each JSON key."""

    def unique_fields(pairs: list[tuple[str, Any]]) -> dict:
        fields = dict(pairs)
        if len(fields) != len(pairs):
            raise ValueError("duplicate field in evaluation evidence")
        return fields

    return json.loads(
        data, parse_constant=_refuse_constant, object_pairs_hook=unique_fields
    )


class _Lock:
    """An operating-system lock on :data:`LOCK_NAME` (second task, point 4): released by
    :meth:`release` or when the process ends, so it leaves no stale lock."""

    def __init__(self, path: Path) -> None:
        handle = open(path, "a+b")
        try:
            handle.seek(0)
            if msvcrt is not None:
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:  # pragma: no cover - not Windows
                fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            handle.close()
            raise EvaluatorError(
                f"{path}: another Evaluator writes this ledger (E1 is its only writer)"
            ) from None
        self._handle = handle

    def release(self) -> None:
        handle, self._handle = self._handle, None
        if handle is None:
            return
        try:
            handle.seek(0)
            if msvcrt is not None:
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:  # pragma: no cover - not Windows
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
        finally:
            handle.close()


class EvaluationMonitor:
    """G1's per-evaluation evidence. E1 holds the search folder's single-writer lock.

    A crash checkpoint includes the failed row so an interrupted append can be finished
    without a solve. A successful scientific row may only come from the ledger.
    """

    def __init__(self, folder: Path, search_id: str) -> None:
        self.folder = folder / "g1"
        self.search_id = search_id

    def write(self, row: dict) -> None:
        path = _private_path(self.folder / f"{row['eval_id']}.json")
        _private_path(path.with_name(path.name + ".tmp"))
        body = {"search_id": self.search_id, "row": row}
        write_json_atomic(
            path, {**body, "sha256": hashlib.sha256(canonical_json(body)).hexdigest()}
        )

    def unfinished_restart(
        self, registration: dict, events: list[dict], error: BaseException
    ) -> None:
        """Preserve G1 crash and restart evidence separately when a request has no paid row."""
        attempt_id = uuid.uuid4().hex
        path = _private_path(self.folder / "restart_attempts" / f"{attempt_id}.json")
        _private_path(path.with_name(path.name + ".tmp"))
        write_json_atomic(
            path,
            {
                "attempt_id": attempt_id,
                "search_id": self.search_id,
                "registration": registration,
                "g1_events": events,
                "scientific_row": None,
                "error": {"type": type(error).__name__, "message": str(error)},
            },
        )

    def publications(self) -> tuple[dict[int, dict], set[int]]:
        """Validate final and flushed temporary evidence without changing either file."""
        folder = _private_path(self.folder)
        records: dict[int, dict] = {}
        temporary: dict[int, dict] = {}
        if folder.exists():
            for path in folder.iterdir():
                _private_path(path)
                if path.name == "restart_attempts" and path.is_dir():
                    continue  # Attempt UUIDs have no ledger row and are never replayed.
                row = self._read_publication(path)
                target = temporary if path.suffix == ".tmp" else records
                target[row["eval_id"]] = row
        for identity, later in temporary.items():
            earlier = records.get(identity)
            if earlier is not None and canonical_json(earlier) != canonical_json(later):
                # The journal changes only once for the same failed row, when the
                # outcome of its announced restart has actually become available.
                events = earlier["g1_events"]
                restart = events[-1]
                updated = later["g1_events"][-1]
                if not isinstance(restart, dict) or not isinstance(updated, dict):
                    raise EvaluatorError(
                        f"conflicting G1 publications for evaluation {identity}"
                    )
                before = restart.get("count_before")
                unknown = {
                    "event": "restart",
                    "trigger": "crash",
                    "outcome": "unknown",
                    "count_before": before,
                    "count_after": None,
                }
                expected = {**earlier, "g1_events": [*events[:-1], updated]}
                if (
                    canonical_json(restart) != canonical_json(unknown)
                    or type(before) is not int
                    or canonical_json(updated.get("count_before"))
                    != canonical_json(before)
                    or updated.get("event") != "restart"
                    or updated.get("trigger") != "crash"
                    or updated.get("outcome") not in ("failed", "reopened")
                    or canonical_json(expected) != canonical_json(later)
                ):
                    raise EvaluatorError(
                        f"conflicting G1 publications for evaluation {identity}"
                    )
            records[identity] = later
        return records, set(temporary)

    def _read_publication(self, path: Path) -> dict:
        try:
            payload = _evidence_json(path.read_bytes())
            checksum = payload.pop("sha256")
            row = payload["row"]
            identity = row["eval_id"]
            valid = (
                set(payload) == {"search_id", "row"}
                and payload["search_id"] == self.search_id
                and type(identity) is int
                and identity >= 1
                and path.name in (f"{identity}.json", f"{identity}.json.tmp")
                and checksum == hashlib.sha256(canonical_json(payload)).hexdigest()
                and isinstance(row.get("g1_events"), list)
                and bool(row["g1_events"])
            )
        except (OSError, ValueError, TypeError, KeyError, AttributeError) as error:
            raise EvaluatorError(
                f"unreadable G1 evaluation evidence: {path}"
            ) from error
        if not valid:
            raise EvaluatorError(
                f"G1 evaluation evidence does not match its identity: {path}"
            )
        return row

    def read(self) -> dict[int, dict]:
        """Read published records. Only the leased E1 writer can finish a pending rename."""
        records, temporary = self.publications()
        if temporary:
            raise EvaluatorError(
                "G1 has an interrupted publication; reopen E1 before reading"
            )
        return records

    def promote(self, identity: int) -> None:
        final = _private_path(self.folder / f"{identity}.json")
        os.replace(_private_path(final.with_suffix(".json.tmp")), final)


class Ledger:
    """``evaluations.jsonl`` in an existing search folder: every complete line one JSON
    object with a unique ``eval_id`` (point 4; R5.7). Reading it changes nothing: the
    truncated last line is cut by :meth:`cut_tail`, which the Evaluator calls once its
    checks have passed (R1.5) and before every append (R5.8)."""

    def __init__(self, folder: str | os.PathLike[str]) -> None:
        self.folder = Path(folder)
        if not self.folder.is_dir():
            raise EvaluatorError(
                f"{self.folder} is not a folder: the caller makes the search folder"
            )
        self.path = self.folder / LEDGER_NAME
        self.rows: list[dict[str, Any]] = []
        self.cut = b""
        self._broken = False
        if self.path.exists():
            self._read()

    def _read(self) -> None:
        data = self.path.read_bytes()
        end = data.rfind(b"\n") + 1
        rows, ids = [], set()
        for number, line in enumerate(data[:end].split(b"\n")[:-1], start=1):
            try:
                row = _evidence_json(line.decode("utf-8"))
            except (UnicodeDecodeError, ValueError) as error:
                raise EvaluatorError(
                    f"{self.path}, line {number}: not one JSON object ({error})"
                ) from None
            eval_id = row.get("eval_id") if isinstance(row, dict) else None
            if isinstance(eval_id, bool) or not isinstance(eval_id, int):
                raise EvaluatorError(
                    f"{self.path}, line {number}: not a ledger row with an eval_id"
                )
            if eval_id in ids:
                raise EvaluatorError(
                    f"{self.path}, line {number}: eval_id {eval_id} is repeated"
                )
            ids.add(eval_id)
            rows.append(row)
        self.rows = rows

    @staticmethod
    def _compatible_crash_tail(tail: bytes, expected: dict) -> bool:
        """An interrupted append must already identify the producer and physical request."""
        try:
            intact = _evidence_json(tail)
        except (UnicodeDecodeError, ValueError):
            identity = {
                key: expected[key]
                for key in (
                    "eval_id",
                    "run_id",
                    "base_case_id",
                    "manifest_sha256",
                    "origin",
                    "verifies",
                    "x",
                )
                if key in expected
            }

            def serial(value: dict) -> bytes:
                return json.dumps(
                    value, ensure_ascii=True, allow_nan=False, separators=(",", ":")
                ).encode("ascii")

            return tail.startswith(serial(identity)[:-1]) and serial(
                expected
            ).startswith(tail)
        return canonical_json(intact) == canonical_json(expected)

    def cut_tail(self, expected: dict | None = None) -> bytes:
        """Cut a last line without its line end from the file; returns what was cut."""
        if not self.path.exists():
            return b""
        with open(self.path, "r+b") as handle:
            size = handle.seek(0, os.SEEK_END)
            if size == 0:
                return b""
            handle.seek(size - 1)
            if handle.read(1) == b"\n":
                return b""
            handle.seek(0)
            data = handle.read()
            end = data.rfind(b"\n") + 1
            if expected is not None and not self._compatible_crash_tail(
                data[end:], expected
            ):
                raise EvaluatorError(
                    "unfinished ledger row conflicts with the pending G1 checkpoint"
                )
            handle.truncate(end)
            handle.flush()
            os.fsync(handle.fileno())
        cut = data[end:]
        self.cut += cut
        return cut

    def next_eval_id(self) -> int:
        """1 for the first row, then the largest stored ``eval_id`` + 1."""
        return max((row["eval_id"] for row in self.rows), default=0) + 1

    def append(self, row: Mapping[str, Any]) -> dict[str, Any]:
        """Cut a truncated last line, then append one row as one line of ASCII JSON,
        flushed and fsynced (R5.5, R5.8); returns the row as stored."""
        line = json.dumps(
            row, ensure_ascii=True, allow_nan=False, separators=(",", ":")
        )
        if self._broken:
            raise EvaluatorError(
                f"{self.path}: an earlier append failed; open the ledger again"
            )
        self.cut_tail()
        try:
            with open(self.path, "ab") as handle:
                handle.write((line + "\n").encode("ascii"))
                handle.flush()
                os.fsync(handle.fileno())
        except BaseException:
            self._broken = True  # the line may be on disk: never append again
            raise
        stored = json.loads(line)
        self.rows.append(stored)
        return stored

    def search_row_count(self) -> int:
        """The search rows stored, which ``solve_budget`` counts (B2)."""
        return sum(1 for row in self.rows if row.get("origin") in SEARCH_ORIGINS)

    def row(self, eval_id: int) -> dict[str, Any] | None:
        return next((row for row in self.rows if row.get("eval_id") == eval_id), None)


# -- writing through a handle (point 6) -------------------------------------------------------


def write_kind(variable: Variable) -> str:
    """The write kind of a candidate variable's handle, one of :data:`WRITE_KINDS`, from
    the handle's slots and the leading identifier of its member; any other handle is
    refused (point 6). No number is read from prose."""
    handle = variable.hysys_handle
    member = _member(handle.member)
    where = f"{variable.id}: handle {handle.object} {handle.name!r}, member {member}"
    if variable.kind != "continuous":
        raise EvaluatorError(f"{where}: only continuous candidates are written")
    if handle.written_as is not None:
        if (
            handle.object == "operation"
            and member == "TubeLengthValue"
            and variable.unit == "m3"
            and handle.index is None
            and handle.spec is None
        ):
            return "bed_length"
        if (
            handle.object == "stream"
            and member == "MolarFlow"
            and handle.setter == "SetValue"
            and variable.unit == "mol/mol"
            and handle.index is None
            and handle.spec is None
        ):
            return "ratio_flow"
        raise EvaluatorError(f"{where}: no write rule for this written_as handle")
    if handle.index is not None:
        if (
            handle.object == "operation"
            and member == "SplitsValue"
            and handle.index in (0, 1)
            and handle.spec is None
            and handle.setter is None
        ):
            return "tee_split"
        raise EvaluatorError(f"{where}: an index is written only into a two-outlet tee")
    if handle.spec is not None:
        if (
            handle.object == "column_spec"
            and member == "GoalValue"
            and handle.setter is None
        ):
            return "spec_goal"
        raise EvaluatorError(f"{where}: a spec is written only as its GoalValue")
    if handle.setter == "SetValue" and handle.object in ("stream", "tray_section"):
        if handle.object == "tray_section" and "/" not in handle.name:
            raise EvaluatorError(f"{where}: a tray section is named <column>/<section>")
        return "set_value"
    raise EvaluatorError(f"{where}: no write rule for this handle (point 6)")


def _check_per_bed(
    kinds: Mapping[str, str], given: Mapping[str, Any], kind: str, what: str
) -> dict[str, float]:
    needed = {vid for vid, k in kinds.items() if k == kind}
    if set(given) != needed:
        raise EvaluatorError(
            f"{what} is given exactly for {sorted(needed)}: missing "
            f"{sorted(needed - set(given))}, not needed {sorted(set(given) - needed)}"
        )
    return {k: _positive(v, f"{what} of {k}") for k, v in given.items()}


def _check_settings_set(
    settings_set: Any, name: str
) -> dict[tuple[str, str, str], Any]:
    if not isinstance(settings_set, Mapping):
        raise EvaluatorError(f"the {name} settings set is a mapping")
    out: dict[tuple[str, str, str], Any] = {}
    for key, value in settings_set.items():
        if not (
            isinstance(key, tuple)
            and len(key) == 3
            and all(isinstance(p, str) for p in key)
        ):
            raise EvaluatorError(
                f"{name}: a key is (object word, name, member), not {key!r}"
            )
        word, _, member = key
        if member not in SETTING_MEMBERS.get(word, ()):
            raise EvaluatorError(
                f"{name}: {word} {member} is not a settings member (point 11)"
            )
        if member == "MaximumIterations":
            if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                raise EvaluatorError(
                    f"{name}: a column cap is a whole number of at least 1"
                )
            out[key] = value
        else:
            out[key] = _finite(value, f"{name}: {key}")
    return out


def _metrics_read_plan(
    entries: Sequence[Mapping[str, Any]],
) -> dict[str, dict[str, Read]]:
    """Translate the physical entries returned by MetricsEngine.read_plan()."""
    groups: dict[str, dict[str, Read]] = {}
    fields = {"group", "key", "object", "name", "member", "unit", "components", "class"}
    for index, entry in enumerate(entries):
        if not isinstance(entry, Mapping) or set(entry) != fields:
            raise EvaluatorError(
                f"metrics read {index} requires the fields {sorted(fields)}"
            )
        group = _text(entry["group"], f"metrics read {index} group")
        key = _text(entry["key"], f"metrics read {index} key")
        members = {**READ_MEMBERS, **_costing_read_members()}
        if group not in members:
            raise EvaluatorError(f"unknown metrics read group {group!r}")
        physical = (entry["object"], entry["member"], entry["unit"], entry["class"])
        if physical != members[group]:
            raise EvaluatorError(
                f"raw {group}.{key} requires {members[group]}, got {physical}"
            )
        reads = groups.setdefault(group, {})
        if key in reads:
            raise EvaluatorError(f"duplicate metrics read {group}.{key}")
        try:
            read = Read.model_validate(
                {
                    field: entry[field]
                    for field in ("object", "name", "member", "unit", "components")
                }
            )
        except ValidationError as error:
            raise EvaluatorError(f"raw {group}.{key}: {error}") from error
        if group in ("duties_kW", "power_kW") and read.components is not None:
            raise EvaluatorError(f"raw {group}.{key} is a scalar energy-stream read")
        reads[key] = read
    return groups


def _check_stream_read(
    group: str, key: str, read: Read, stream_names: dict[str, str]
) -> None:
    word, member, unit, _ = READ_MEMBERS[group]
    if (read.object, read.member, read.unit) != (word, member, unit):
        raise EvaluatorError(f"raw {group}.{key} requires {word}.{member} in {unit}")
    if group == "stream_T_C":
        if key != read.name or read.components is not None:
            raise EvaluatorError(
                f"raw {group}.{key} requires the stream name as its key and no components"
            )
        return
    if not read.components or len(read.components) != 1:
        raise EvaluatorError(f"raw {group}.{key} requires exactly one component")
    suffix = "/" + read.components[0]
    flow_key = _text(key, f"a key of raw {group}")
    if not flow_key.endswith(suffix) or len(flow_key) == len(suffix):
        raise EvaluatorError(
            f"raw {group}.{key} requires a stream ID and the matching component"
        )
    stream = flow_key.removesuffix(suffix)
    name = stream_names.setdefault(stream, read.name)
    if read.name != name:
        raise EvaluatorError(
            f"raw {group}.{key}: stream {stream} names both {name!r} and {read.name!r}"
        )


def _check_raw_reads(raw_reads: Any) -> dict[str, dict[str, Read]]:
    if isinstance(raw_reads, Sequence) and not isinstance(raw_reads, (str, bytes)):
        raw_reads = _metrics_read_plan(raw_reads)
    if not isinstance(raw_reads, Mapping):
        raise EvaluatorError(
            "the raw read plan is a mapping of groups or a sequence of metrics reads"
        )
    out: dict[str, dict[str, Read]] = {}
    stream_names: dict[str, str] = {}
    supplemental = _costing_read_members()
    for group, reads in raw_reads.items():
        if group not in RAW_GROUPS and group not in supplemental:
            raise EvaluatorError(
                f"raw group {group!r} is none of {', '.join(RAW_GROUPS)}"
            )
        if not isinstance(reads, Mapping):
            raise EvaluatorError(f"raw group {group}: a mapping of key to read")
        for key, read in reads.items():
            if not isinstance(read, Read):
                raise EvaluatorError(f"raw {group}.{key}: a constraints.Read")
            if group in supplemental:
                if (read.object, read.member, read.unit) != supplemental[group][:3] or (
                    read.name != key or read.components is not None
                ):
                    raise EvaluatorError(
                        f"raw {group}.{key}: invalid scoped physical read"
                    )
            else:
                _check_member(read, f"raw {group}.{key}")
            if group in ("stream_T_C", "component_flows_kgmole_h"):
                _check_stream_read(group, key, read, stream_names)
        if reads:  # a group with no read is left out (R1.4)
            out[group] = {
                _text(k, f"a key of raw {group}"): r for k, r in reads.items()
            }
    # The hash sorts group and key names. Use the same order at the gate so
    # competing read failures cannot classify equal inputs differently.
    return {group: dict(sorted(reads.items())) for group, reads in sorted(out.items())}


# -- the evaluator -------------------------------------------------------------------------------


@dataclass
class _Attempt:
    record: dict[str, Any]
    timed_out: bool
    s: float | None = None
    raw: dict[str, Any] | None = None
    e2: dict[str, Any] = field(default_factory=dict)
    x: dict[str, float] | None = None
    caps: dict[str, Any] = field(default_factory=dict)
    cost_point: Any = None  # a registered costing's cost point (D2)
    # K7: s, raw and the costs come from a second read after a gate failure on balance alone
    balance_alone_read: bool = False


class LadderStep:
    """One step of G2's ladder: its gate record (``None`` for a reopen that did not time
    out), whether it outlasted its deadline (session L's note), and ``column_caps``, each
    reset column's ``MaximumIterations`` read after its ``Run()`` (I3)."""

    def __init__(
        self,
        record: dict[str, Any] | None,
        timed_out: bool,
        attempt: _Attempt | None = None,
    ) -> None:
        self.record = record
        self.timed_out = timed_out
        self.column_caps = dict(attempt.caps) if attempt is not None else {}
        self._attempt = attempt


class LadderContext:
    """What E1 passes to G2's ladder, read by attribute (``i_reply_to_l.md``): the row's
    ``request``, the failed attempt's ``label`` and ``record``, ``start_x`` and
    ``started_fresh``, E1's ``cold`` flag, the gate's ``columns``, and two calls,
    :meth:`solve` and :meth:`reopen`, valid only while the ladder runs."""

    def __init__(
        self,
        evaluator: Evaluator,
        request: Request,
        attempt: _Attempt,
        times: list[float],
    ) -> None:
        self.request = request
        self.label = attempt.record["failure_label"]
        self.record = copy.deepcopy(attempt.record)
        self.start_x = dict(evaluator._start_x)
        self.started_fresh = evaluator._started_fresh
        self.cold = evaluator.cold
        self.columns = tuple(evaluator._inputs.columns)
        self._evaluator = evaluator
        self._times = times
        self._closed = False
        self._dead = False
        self._fixed_control_failure: dict | None = None
        self._last: LadderStep | None = None
        self._steps: list[LadderStep] = []

    def _usable(self) -> Evaluator:
        evaluator = self._evaluator
        if self._closed:
            raise EvaluatorError("the ladder has returned: its context is spent")
        if self._fixed_control_failure is not None:
            raise EvaluatorError(
                "the first-E1 structural recheck refused further recovery"
            )
        if self._dead or evaluator.session.app is None:
            raise EvaluatorError("a ladder step timed out: the ladder must stop")
        return evaluator

    def solve(self, x: Mapping[str, float], *, reset_columns: Any = ()) -> LadderStep:
        """One step at x: an attempt without E1's reopen before it, each named column
        reset and run after the release; counted as an attempt is."""
        evaluator = self._usable()
        point = evaluator._checked_x(x)
        names = tuple(reset_columns)
        known = {column.name for column in self.columns}
        if set(names) - known or len(set(names)) != len(names):
            raise EvaluatorError(
                f"reset_columns names each of {sorted(known)} at most once, not {names!r}"
            )
        try:
            attempt = evaluator._run_point(point, "search", self._times, names)
        except _FirstE1Recheck as error:
            self._fixed_control_failure = error.evidence
            if gate.is_timeout(error.cause) or gate.is_com_error(error.cause):
                record = evaluator._failed_record(
                    gate.SolveOutcome(error=error.cause, step="read")
                )
            else:
                # This is a refused rung before a solve. The primary gate is the
                # observation on the paid row. No scientific gate label is invented.
                record = {"status": "refused", "failure_label": None}
            attempt = _Attempt(record, gate.is_timeout(error.cause))
        if names:  # I3: a reset may change what the case holds; write the set again
            evaluator._case_settings = "unknown"
        step = LadderStep(attempt.record, attempt.timed_out, attempt)
        self._dead = attempt.timed_out
        self._last = step
        self._steps.append(step)
        return step

    def reopen(self) -> LadderStep:
        """Reopen ``base.hsc`` as E1 does (the cross-section check included); no solve."""
        evaluator = self._usable()
        try:
            evaluator._open()
        except SessionTimeout as error:
            record = evaluator._failed_record(
                gate.SolveOutcome(error=error, step="write")
            )
            evaluator._state = "dead" if evaluator.session.app is None else "dirty"
            step = LadderStep(record, True)
            self._dead = True
        else:
            step = LadderStep(None, False)
        self._last = step
        self._steps.append(step)
        return step


class Evaluator:
    """E1 over one base case and one search folder.

    ``session`` is a started ``HysysSession`` (G1's); ``lookup`` the case's
    :data:`~sketch2sim.optim.gate.Lookup`, to which E1 adds the words ``column_spec`` and
    ``tray_section``; ``base_case_path`` the gated ``base.hsc``; ``search_folder`` an
    existing folder that holds the ledger; ``settings`` the frozen
    ``settings_resolved.json``; the two settings sets, the bed cross-sections (m2) and the
    reference flows (kgmole/h) are required inputs with no default number. The Evaluator
    accepts a group-to-Read mapping or the entries from MetricsEngine.read_plan() as
    the caller's explicit raw_reads. The Evaluator holds a lock on the search folder until :meth:`close` (or the end of a ``with``
    block); ``close`` never closes the case or ends HYSYS.
    """

    def __init__(
        self,
        *,
        session: HysysSession,
        lookup: gate.Lookup,
        base_case_path: str | os.PathLike[str],
        search_folder: str | os.PathLike[str],
        variables: VariablesFile,
        inputs: gate.GateInputs,
        settings: Mapping[str, Any],
        run_id: str,
        base_case_id: str,
        manifest_sha256: str,
        search_settings: Mapping[tuple[str, str, str], Any],
        reporting_settings: Mapping[tuple[str, str, str], Any],
        bed_areas_m2: Mapping[str, float] | None = None,
        reference_flows_kgmole_h: Mapping[str, float] | None = None,
        raw_reads: RawReadPlan | None = None,
        utilities: Mapping[str, str] | None = None,
        metrics_engine: Callable[..., Mapping[str, Any]] | None = None,
        bed_void_fractions: Mapping[str, float] | None = None,
        ladder: Callable[[Any], Any] | None = None,
        validate_history: Callable[[Sequence[Mapping[str, Any]]], None] | None = None,
        first_e1_point: FirstPoint | None = None,
        first_e1_pin: Any = None,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._lock: _Lock | None = None
        self._operation_lock = threading.RLock()
        self._lease_evaluate: bool | None = None
        self._evaluating = False
        self._closed = False
        # point 14: readiness before any HYSYS call
        if not isinstance(variables, VariablesFile):
            raise EvaluatorError("variables must be a parsed VariablesFile")
        if not isinstance(inputs, gate.GateInputs):
            raise EvaluatorError("inputs must be gate.GateInputs")
        if not isinstance(settings, Mapping):
            raise EvaluatorError("settings must be the frozen settings_resolved.json")
        if first_e1_pin is not None and first_e1_point is None:
            raise EvaluatorError("a first-E1 request pin requires its verified point")
        if first_e1_point is not None:
            # GateInputs is frozen, but its molecular-weight dictionary is mutable.
            # Authenticate, hash and use the same detached object for all E1 science.
            inputs = inputs.model_copy(deep=True)
        self._first_e1_point = first_e1_point
        self._first_e1_admitted = False
        self._search_identity, variables, settings = SearchIdentity._for_evaluator(
            manifest_sha256,
            variables,
            settings,
            point=first_e1_point,
            base_case_id=base_case_id,
        )
        self._settings = settings
        self.run_id = _text(run_id, "run_id")
        self.base_case_id = _text(base_case_id, "base_case_id")
        self.manifest_sha256 = self._search_identity.manifest_sha256
        self.settings_sha256 = self._settings["sha256"]
        self._variables = variables
        self._candidates = {v.id: v for v in variables.variables}
        self._structural = {v.id for v in variables.structural_tier}
        self._kinds = {v.id: write_kind(v) for v in variables.variables}
        self._areas = _check_per_bed(
            self._kinds, dict(bed_areas_m2 or {}), "bed_length", "a bed cross-section"
        )
        self._flows = _check_per_bed(
            self._kinds,
            dict(reference_flows_kgmole_h or {}),
            "ratio_flow",
            "a reference flow",
        )
        self._voids = (
            None
            if bed_void_fractions is None
            else {
                k: _finite(v, f"the void fraction of {k}")
                for k, v in _check_voids(self._kinds, bed_void_fractions).items()
            }
        )
        self._constraints = variables.outcome_constraints()
        for entry_id, constraint in self._constraints.items():
            for handle in constraint.reads():
                _check_member(handle, f"outcome entry {entry_id}")
        self._raw_reads = _check_raw_reads({} if raw_reads is None else raw_reads)
        for key, read in self._raw_reads.get("component_flows_kgmole_h", {}).items():
            if read.components[0] not in inputs.component_order:
                raise EvaluatorError(
                    f"component_flows_kgmole_h.{key}: component absent from the gate component order"
                )
        self._utilities = (
            None
            if utilities is None
            else {
                _text(k, "a utility's unit"): _text(v, "a utility")
                for k, v in utilities.items()
            }
        )
        self._sets = {
            "search": _check_settings_set(search_settings, "search"),
            "reporting": _check_settings_set(reporting_settings, "reporting"),
        }
        if set(self._sets["search"]) != set(self._sets["reporting"]):  # R6.2
            raise EvaluatorError(
                "the search and the reporting settings sets name different members: a "
                "member written by one set would stay on the case under the other"
            )
        if first_e1_point is not None:
            try:
                first_e1_point.check_evaluator(
                    inputs,
                    self._sets["search"],
                    self._sets["reporting"],
                    self._areas,
                    self._voids,
                    self._flows,
                )
                first_e1_point.check_paths(
                    run_id,
                    base_case_id,
                    search_folder,
                    base_case_path,
                    self._search_identity,
                    self.settings_sha256,
                    first_e1_pin,
                )
            except EvaluatorError:
                raise
            except ValueError as error:  # the point's refusal: a source is missing
                raise EvaluatorError(str(error)) from error
        self._engine = metrics_engine
        engine_version = None
        engine_configuration_sha256 = None
        if metrics_engine is not None:  # second task, point 1 (c)
            if not callable(metrics_engine):
                raise EvaluatorError("metrics_engine must be callable")
            engine_version = getattr(metrics_engine, "version", None)
            if not isinstance(engine_version, str) or not engine_version.strip():
                raise EvaluatorError(
                    "metrics_engine must declare a version (a non-blank string)"
                )
            engine_configuration_sha256 = getattr(
                metrics_engine, "configuration_sha256", None
            )
        self._ladder = ladder
        ladder_version = None
        if ladder is not None:  # G2's hook (session L's note)
            if not callable(ladder):
                raise EvaluatorError("ladder must be callable")
            ladder_version = getattr(ladder, "version", None)
            if not isinstance(ladder_version, str) or not ladder_version.strip():
                raise EvaluatorError(
                    "ladder must declare a version (a non-blank string)"
                )
        self.inputs_sha256 = evaluator_inputs_sha256(
            search_settings=self._sets["search"],
            reporting_settings=self._sets["reporting"],
            bed_areas_m2=self._areas,
            reference_flows_kgmole_h=self._flows,
            raw_reads=self._raw_reads,
            utilities=self._utilities,
            gate_inputs=inputs,
            bed_void_fractions=self._voids,
            engine_version=engine_version,
            engine_configuration_sha256=engine_configuration_sha256,
            ladder_version=ladder_version,
        )
        self._costing_reads = {
            group: self._raw_reads.pop(group)
            for group in _costing_read_members()
            if group in self._raw_reads
        }
        # Amendment 19, 19.3, D2: the scoped and the study engines are those of a
        # registered costing (the bench engine registers itself when it is loaded);
        # E1 names no bench module.
        registered = metrics_module.registered_costing()
        self._full_study = registered is not None and bool(
            registered["full_study_selected"](settings)
        )
        scoped_engine = (
            registered is not None
            and isinstance(metrics_engine, registered["engine_class"])
            and engine_version in registered["scoped_versions"]
        )
        # Sprint A-S2 (additive): the screening engine reads its port pressures
        # through the intensive costing group, bound to its own read plan and to
        # no costing binding of a study. D2: it is admitted by its declared scope and
        # version, not by its class.
        screening_engine = (
            engine_version == SCREENING_VERSION
            and getattr(metrics_engine, "costing_scope", None) == SCREENING_SCOPE
            and not self._full_study
        )
        self._screening = screening_engine
        if screening_engine:
            expected = _check_raw_reads(
                [
                    r
                    for r in metrics_engine.read_plan()
                    if r["group"] in _costing_read_members()
                ]
            )
            if self._costing_reads != expected:
                raise EvaluatorError(
                    "screening physical reads differ from the engine's port reads"
                )
        elif self._costing_reads or scoped_engine or self._full_study:
            if (
                not scoped_engine
                or "capex_inputs" not in settings
                or self._full_study
                != (engine_version == registered["full_study_version"])
                or metrics_engine.costing_manifest_sha256 != self.manifest_sha256
            ):
                raise EvaluatorError(
                    "scoped physical reads require an authenticated study costing plan"
                )
            expected = _check_raw_reads(
                [
                    r
                    for r in metrics_engine.read_plan()
                    if r["group"] in _costing_read_members()
                ]
            )
            if self._costing_reads != expected:
                raise EvaluatorError(
                    "scoped physical reads differ from the engine's bound ports"
                )
        self._target_kg_h = target_kg_h(settings)
        self._eval_timeout_s = _positive(
            _setting(settings, "optimizer.eval_timeout_s")[0],
            "optimizer.eval_timeout_s",
        )
        budget = _setting(settings, "optimizer.solve_budget")[0]
        if isinstance(budget, bool) or not isinstance(budget, int) or budget < 1:
            raise EvaluatorError(
                f"optimizer.solve_budget must be a whole number of at least 1, not {budget!r}"
            )
        self._solve_budget = budget
        # point 8: the product's reads; point 1: the raw reads join the snapshot
        product = inputs.product
        self._product_read = Read(
            object="stream",
            name=product.stream,
            member="ComponentMolarFlowValue",
            unit="kgmole/h",
            components=tuple(inputs.component_order),
        )
        self._purity_read = Read(
            object="stream",
            name=product.stream,
            member="ComponentMolarFractionValue",
            unit="mol fraction",
            components=(product.component,),
        )
        self._product_mw = inputs.molecular_weights[product.component]
        extra = [self._purity_read] + [
            read for reads in self._raw_reads.values() for read in reads.values()
        ]
        self._inputs = inputs.model_copy(
            update={"extra_reads": tuple(inputs.extra_reads) + tuple(extra)}
        )
        self._reads = tuple(h for c in self._constraints.values() for h in c.reads())
        self._snapshot_members = {
            part for _, path, _ in gate.SNAPSHOT_MEMBERS for part in path.split(".")
        } | {h.member for h in (*self._inputs.extra_reads, *self._reads)}
        self.session = session
        self._lookup = lookup
        self._base = Path(base_case_path).resolve()
        self._sleep = sleep
        self._clock = clock
        # second task, point 4: the lock, immediately before the ledger
        folder = Path(search_folder)
        if not folder.is_dir():
            raise EvaluatorError(
                f"{folder} is not a folder: the caller makes the search folder"
            )
        self._lock = _Lock(folder / LOCK_NAME)
        try:
            self.ledger = Ledger(folder)  # point 4; reading it changes nothing
            if first_e1_point is not None and self.ledger.path.exists():
                raise EvaluatorError(
                    "first-E1 requires a fresh ledger for its paid base"
                )
            for row in self.ledger.rows:  # point 13
                if row.get("origin") == "bayes":
                    raise EvaluatorError(
                        f"ledger row {row.get('eval_id')} uses the retired bayes origin"
                    )
                if row.get("evaluator_inputs_sha256") != self.inputs_sha256:
                    raise EvaluatorError(
                        f"ledger row {row.get('eval_id')} was solved under other "
                        "inputs (evaluator_inputs_sha256)"
                    )
            self._monitor = EvaluationMonitor(folder, self.search_identity.search_id)
            self._reconcile_monitor(validate_history)
        except BaseException:
            self._lock.release()
            raise
        # point 12: a ledger that holds a drift starts cold
        self._cold = any(
            row.get("origin") == "drift_check" and row.get("warm_start_noise") is True
            for row in self.ledger.rows
        )
        self._g1_events: list[dict] = []
        self._g1_unfinished = False
        self._state = "dirty"  # the first point opens base.hsc (point 10)
        self._case_settings = "saved"
        self._case_seen: Any = None
        self._solver: Any = None
        self._reset_caps: dict[str, Any] = {}
        self._deadline_at = math.inf
        self._base_x = dict(self.base_request().x)
        self._warm_x: dict[str, float] | None = None
        self._start_x = self._base_x
        self._started_fresh = True

    # -- public --------------------------------------------------------------------------

    @property
    def search_identity(self) -> SearchIdentity:
        """The verified A11b identity bound to this evaluator before any simulator call."""
        return self._search_identity

    @property
    def cold(self) -> bool:
        """Whether every point starts from a reopened ``base.hsc`` (point 12)."""
        return self._cold

    def cold_per_evaluation(self) -> None:
        """Switch to cold-per-evaluation for the rest of the run (one way; point 12)."""
        with self._operation_lock:
            if self._lease_evaluate is False:
                raise EvaluatorError("the Evaluator is borrowed read-only")
            self._cold = True

    @contextmanager
    def source_lease(self, *, allow_evaluate: bool = False):
        """Hold this live writer and its OS ledger lock throughout a single consumer's work."""
        with self._operation_lock:
            if self._closed or self._lease_evaluate is not None or self._evaluating:
                raise EvaluatorError("the Evaluator is closed or already in use")
            if type(allow_evaluate) is not bool:
                raise EvaluatorError("allow_evaluate must be a Boolean")
            self._lease_evaluate = allow_evaluate
            try:
                yield self
            finally:
                self._lease_evaluate = None

    def close(self) -> None:
        """Release the ledger's lock (second task, point 4). Never closes the case and
        never ends HYSYS; safe to call twice."""
        with self._operation_lock:
            if self._lease_evaluate is not None or self._evaluating:
                raise EvaluatorError(
                    "cannot close an Evaluator during its active operation"
                )
            self._closed = True
            if self._lock is not None:
                self._lock.release()

    def __enter__(self) -> Evaluator:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    def base_request(self) -> Request:
        """The base row's request: the file's ``initial`` values (A13a)."""
        return Request(
            x={v.id: v.initial for v in self._variables.variables}, origin="base"
        )

    def check_request(self, origin: str, verifies: int) -> Request:
        """A check row's request, with the x of the row it checks (point 2)."""
        if self._first_e1_point is not None:
            raise EvaluatorError(
                "the fixed first-E1 evaluation admits only the base origin"
            )
        subject = self.ledger.row(verifies)
        if subject is None:
            raise EvaluatorError(f"verifies {verifies!r}: no row has that eval_id")
        return Request(x=subject["x"], origin=origin, verifies=verifies)

    def evaluate(self, request: Request) -> Evaluation:
        """Look up, check the budget, solve and append one row (plan section 7.1)."""
        with self._operation_lock:
            if self._closed:
                raise EvaluatorError("the Evaluator is closed")
            if self._lease_evaluate is False or self._evaluating:
                raise EvaluatorError(
                    "the Evaluator is borrowed read-only or already evaluating"
                )
            self._evaluating = True
            try:
                return self._evaluate_locked(request)
            finally:
                self._evaluating = False

    def _evaluate_locked(self, request: Request) -> Evaluation:
        if self._g1_unfinished:
            raise EvaluatorError(
                "reopen E1 to reconcile an interrupted G1 evaluation before solving"
            )
        if not isinstance(request, Request):
            raise EvaluatorError("evaluate takes a Request")
        self._check_request(request)
        if self._first_e1_point is not None:
            try:
                self._first_e1_point.check_invocation(
                    self.run_id,
                    self.base_case_id,
                    self.settings_sha256,
                    self._search_identity,
                )
            except EvaluatorError:
                raise
            except ValueError as error:  # the point's refusal: a source is missing
                raise EvaluatorError(str(error)) from error
            # Detach the checked inputs before a caller or a recovery callback can edit x.
            request = Request(self._first_e1_point.x, "base", acq_s=request.acq_s)
            object.__setattr__(request, "x", self._first_e1_point.x)
        stored = self._find(request)
        if stored is not None:
            return Evaluation(row=copy.deepcopy(stored), served=True)  # R1.3
        if (
            not request.is_check
            and self.ledger.search_row_count() >= self._solve_budget
        ):
            raise BudgetSpent(
                f"{self.ledger.search_row_count()} search rows are stored: solve_budget "
                f"{self._solve_budget} is spent"
            )
        self._g1_events = []
        self._first_e1_admitted = False
        try:
            row = self._solve(request)
        except BaseException as error:
            if self._g1_events and not self._g1_unfinished:
                # Timeout-only and startup errors retain their previous no-row exit.
                try:
                    self._monitor.unfinished_restart(
                        {
                            "run_id": self.run_id,
                            "base_case_id": self.base_case_id,
                            "manifest_sha256": self.manifest_sha256,
                            "settings_sha256": self.settings_sha256,
                            "evaluator_inputs_sha256": self.inputs_sha256,
                            "attempted_eval_id": self.ledger.next_eval_id(),
                            "origin": request.origin,
                            "x": dict(request.x),
                            "verifies": request.verifies,
                        },
                        self._g1_events,
                        error,
                    )
                except Exception as diagnostic_error:
                    error.add_note(
                        f"G1 could not record the unfinished restart: {diagnostic_error}"
                    )
            raise
        if self._g1_events:
            row["g1_events"] = self._g1_events
            self._g1_unfinished = True
        stored = self.ledger.append(row)
        if self._g1_events:
            # A crash's final proof was written before append. Timeout-only successful
            # retries are mirrored from the paid ledger, never reconstructed from G1.
            if not any(event["event"] == "crash" for event in self._g1_events):
                self._monitor.write(stored)
            self._g1_unfinished = False
        return Evaluation(row=copy.deepcopy(stored), served=False)

    # -- the request's rules (point 2) ---------------------------------------------------

    def _reconcile_monitor(self, validate_history) -> None:
        """Check both files under the ledger lease before repairing either one."""
        records, temporary = self._monitor.publications()
        if self._first_e1_point is not None and (records or temporary):
            raise EvaluatorError("first-E1 requires a fresh monitor for its paid base")
        missing = []
        for stored in self.ledger.rows:
            identity = stored["eval_id"]
            observed = records.pop(identity, None)
            if observed is not None and canonical_json(observed) != canonical_json(
                stored
            ):
                raise EvaluatorError(
                    f"G1 evidence conflicts with evaluation {identity}"
                )
            if observed is None and stored.get("g1_events"):
                missing.append(stored)
        if len(records) > 1:
            raise EvaluatorError("more than one uncommitted G1 evaluation")
        pending = next(iter(records.values()), None)
        if pending is not None:
            self._check_pending_crash(pending, validate_history is not None)
        history = self.ledger.rows + ([] if pending is None else [pending])
        if validate_history is not None:
            # The normal M2 caller authenticates the original C0 invocation and its inputs.
            validate_history(tuple(copy.deepcopy(history)))
        self.ledger.cut_tail(expected=pending)
        for identity in sorted(temporary):
            self._monitor.promote(identity)
        if pending is not None:
            self.ledger.append(pending)
        for stored in missing:
            self._monitor.write(stored)

    def _check_pending_crash(self, row: dict, authenticates_invocation: bool) -> None:
        try:
            request = Request(
                x=row["x"],
                origin=row["origin"],
                verifies=row.get("verifies"),
                acq_s=row.get("acq_s"),
            )
            self._check_request(request)
            event, restart = row["g1_events"][-2:]
            actual_error = row["gate"]["hidden"]["com_error"]
            positive_crash = (
                event["evidence"] == "rpc_disconnect"
                and actual_error["hresult"] in RPC_GONE
                or event["evidence"]
                in {"owned_pid_absent", "owned_pid_ended", "owned_pid_reused"}
                and actual_error["hresult"] is None
                and actual_error["scode"] is None
                and type(event["pid"]) is int
                and type(event["started"]) is int
            )
            before = restart["count_before"]
            after = restart["count_after"]
            outcome = restart["outcome"]
            observed_restart = (
                type(before) is int
                and before >= 0
                and (
                    outcome == "unknown"
                    and after is None
                    or outcome == "failed"
                    and type(after) is int
                    and after in (before, before + 1)
                    and isinstance(restart.get("error_type"), str)
                    and isinstance(restart.get("error"), str)
                    or outcome == "reopened"
                    and type(after) is int
                    and after == before + 1
                    and restart["base_case_id"] == self.base_case_id
                    and type(restart["pid"]) is int
                    and type(restart["started"]) is int
                )
            )
            valid = (
                row["eval_id"] == self.ledger.next_eval_id()
                and row["base_case_id"] == self.base_case_id
                and row["manifest_sha256"] == self.manifest_sha256
                and row["evaluator_inputs_sha256"] == self.inputs_sha256
                and (
                    authenticates_invocation
                    or (
                        row["run_id"] == self.run_id
                        and row["settings_sha256"] == self.settings_sha256
                    )
                )
                and row["gate"]["status"] == "failed"
                and row["gate"]["failure_label"] == "com_error"
                and event["event"] == "crash"
                and positive_crash
                and restart["event"] == "restart"
                and restart["trigger"] == "crash"
                and observed_restart
                and event["prior_ledger_sha256"] == _sha256(self.ledger.rows)
                and event["error"] == row["gate"]["hidden"]["com_error"]
                and event["request"]
                == {
                    "run_id": row["run_id"],
                    "eval_id": row["eval_id"],
                    "origin": request.origin,
                    "x": request.x,
                    "verifies": request.verifies,
                }
                and row["tolerances"] == TOLERANCES[request.origin]
                and row["recovery"] is None
                and row["recovery_rung"] == 0
                and all(
                    row[k] is None
                    for k in (
                        "raw",
                        "scale_factor",
                        "metrics",
                        "derived",
                        "e2_breakdown",
                        "e2_flags",
                    )
                )
                and self._find(request) is None
            )
        except (KeyError, ValueError, TypeError) as error:
            raise EvaluatorError(
                "G1 checkpoint cannot identify an interrupted failed evaluation"
            ) from error
        if not valid:
            raise EvaluatorError(
                "G1 checkpoint cannot identify an interrupted failed evaluation"
            )

    def _check_request(self, request: Request) -> None:
        """Every refusal of point 2, in one place: nothing is written and HYSYS is not
        called when one applies."""
        if self._first_e1_point is not None:
            if request.origin != "base":
                raise EvaluatorError(
                    "the fixed first-E1 evaluation admits only the base origin"
                )
            self._check_bounds(request.x)
            return
        keys, wanted = set(request.x), set(self._candidates)
        structural = sorted(keys & self._structural)
        if structural:
            raise EvaluatorError(
                f"x names structural variables {structural}: round one writes none (point 6)"
            )
        if keys != wanted:
            raise EvaluatorError(
                f"x names exactly the candidates: missing {sorted(wanted - keys)}, "
                f"unknown {sorted(keys - wanted)}"
            )
        if request.is_check:
            subject = self.ledger.row(request.verifies)
            if subject is None:
                raise EvaluatorError(
                    f"verifies {request.verifies}: no row has that eval_id"
                )
            if subject.get("origin") not in SEARCH_ORIGINS:
                raise EvaluatorError(
                    f"verifies {request.verifies}: a check row is never checked"
                )
            if subject.get("base_case_id") != self.base_case_id:
                raise EvaluatorError(
                    f"verifies {request.verifies}: a row of another base case"
                )
            if not converged(subject):
                raise EvaluatorError(
                    f"verifies {request.verifies}: a failed row is not checked"
                )
            if subject["origin"] not in CHECK_SUBJECTS[request.origin]:
                raise EvaluatorError(
                    f"a {request.origin} row checks a row of origin "
                    f"{', '.join(CHECK_SUBJECTS[request.origin])}, not {subject['origin']}"
                )
            if not _same_x(subject.get("x"), request.x):
                raise EvaluatorError(
                    f"a check row's x is the x of row {request.verifies}"
                )
            return
        self._check_bounds(request.x)
        has_base = any(
            row.get("origin") == "base" and row.get("base_case_id") == self.base_case_id
            for row in self.ledger.rows
        )
        if request.origin == "base":
            if request.x != self.base_request().x:
                raise EvaluatorError(
                    "a base row's x is the file's initial values (A13a)"
                )
        elif not has_base:
            raise EvaluatorError(
                "the first request on a base case is its base row (A13a)"
            )

    def _check_bounds(self, x: Mapping[str, float]) -> None:
        if self._first_e1_point is not None:
            if x != self._first_e1_point.x:
                raise EvaluatorError(
                    "first-E1 requires exactly the eight measured Run 6 coordinates"
                )
            return
        for vid, value in x.items():
            lower, upper = self._candidates[vid].numeric_bounds()
            if not lower <= value <= upper:
                raise EvaluatorError(
                    f"x[{vid!r}] = {value!r} lies outside [{lower!r}, {upper!r}]"
                )

    def _checked_x(self, x: Any) -> dict[str, float]:
        """A ladder step's x: exactly the candidates, finite, inside the bounds."""
        if not isinstance(x, Mapping) or set(x) != set(self._candidates):
            raise EvaluatorError("a ladder step's x names exactly the candidates")
        out = {vid: _finite(value, f"x[{vid!r}]") for vid, value in x.items()}
        self._check_bounds(out)
        return out

    def _find(self, request: Request) -> dict[str, Any] | None:
        """The lookup (A12a; point 3)."""
        for row in self.ledger.rows:
            if row.get("base_case_id") != self.base_case_id:
                continue
            if request.is_check:
                if (
                    row.get("origin") == request.origin
                    and row.get("verifies") == request.verifies
                ):
                    return row
            elif row.get("origin") in SEARCH_ORIGINS and _same_x(
                row.get("x"), request.x
            ):
                return row
        return None

    # -- time (point 9) -------------------------------------------------------------------

    def _deadline_s(self, step: str) -> float:
        """The time limit of each step E1 sets, in one place (point 9): ``solve``,
        ``read`` and ``save`` take ``eval_timeout_s``, a ``reopen`` the session's
        ``open_timeout_s``. A restart's own start and reopen run under the session's
        limits (``start_timeout_s``, ``open_timeout_s``), which are not set here (R3.3)."""
        if step == "reopen":
            return self.session.open_timeout_s
        return self._eval_timeout_s

    # -- one point -------------------------------------------------------------------------

    def _solve(self, request: Request) -> dict[str, Any]:
        times: list[float] = []
        recovery: tuple[int, Any] | None = None
        try:
            attempt = self._attempt(request, times)
            # B7: a timed-out point is retried once; F1's verify solve is not (amendment
            # 180, 180.5, item 2: one try a point, so one restart a point in a row)
            if attempt.timed_out and request.origin != "verify":
                try:
                    attempt = self._attempt(request, times)
                except _FirstE1Recheck as error:
                    # The retry made no physical writes or release. Its control
                    # evidence supplements the prior admitted primary gate.
                    recovery = (
                        0,
                        {
                            "ended": "fixed_control_refused",
                            "first_e1_control_failure": error.evidence,
                        },
                    )
            if self._ladder_applies(request, attempt):
                attempt, recovery = self._run_ladder(request, attempt, times)
        except _SessionCrash as crash:
            return self._recover_crash(request, times, crash)
        except EvaluatorError:
            self._state = "dirty"  # an error exit in the middle of a point (R6.7)
            raise
        self._energy_bound(request, attempt)  # amendment 47: E1's plausibility bound
        ok = attempt.record["status"] == "ok" and attempt.s is not None
        if self.session.app is None:
            self._state = "dead"
        elif attempt.timed_out or not ok:
            self._state = "dirty"  # point 10
        else:
            self._state = "warm"
            self._warm_x = dict(attempt.x or request.x)
        row = self._row(request, attempt, times, recovery)
        if row.get("warm_start_noise") is True:
            self._cold = True  # point 12; second task, point 2
        return row

    def _ladder_applies(self, request: Request, attempt: _Attempt) -> bool:
        """Row G2's rule: a search row whose last attempt failed stage 1 with a label other
        than ``timeout`` and ``no_product`` and did not time out (session L's note)."""
        return (
            self._ladder is not None
            and request.origin in SEARCH_ORIGINS
            and not attempt.timed_out
            and attempt.record["status"] == "failed"
            and attempt.record["failure_label"]
            not in ("timeout", "no_product", SIZING_FAILED)
        )

    def _run_ladder(
        self, request: Request, attempt: _Attempt, times: list[float]
    ) -> tuple[_Attempt, tuple[int, Any]]:
        """Call G2's ladder once; a cure is a last step at exactly ``request.x`` whose
        stage 1 passed; with rung 0 a ``row_step`` may name a solve at ``request.x``
        labelled ``no_product`` (I2) whose record the row carries; anything else is the
        error exit (``i_reply_to_l.md``)."""
        context = LadderContext(self, request, attempt, times)
        try:
            result = self._ladder(context)
        except (EvaluatorError, SessionError):
            raise
        except Exception as error:
            raise EvaluatorError(f"the ladder failed: {error}") from error
        finally:
            context._closed = True
        rung = getattr(result, "rung", None)
        history = getattr(result, "history", None)
        if (
            isinstance(rung, bool)
            or not isinstance(rung, int)
            or not 0 <= rung <= LADDER_RUNGS
        ):
            raise EvaluatorError(
                f"a ladder's rung is a whole number from 0 to {LADDER_RUNGS}, not {rung!r}"
            )
        try:
            if not isinstance(history, Mapping):
                raise TypeError(f"{type(history).__name__} is not a mapping")
            history = json.loads(json.dumps(history, allow_nan=False))
        except (TypeError, ValueError) as error:
            raise EvaluatorError(
                f"a ladder's history is a JSON mapping: {error}"
            ) from None
        if context._fixed_control_failure is not None:
            history["first_e1_control_failure"] = context._fixed_control_failure
        row_step = getattr(result, "row_step", None)
        if row_step is not None:  # I2: the row may carry a no_product step at its x
            chosen = row_step._attempt if isinstance(row_step, LadderStep) else None
            if (
                rung != 0
                or not any(step is row_step for step in context._steps)
                or chosen is None
                or chosen.x != request.x
                or chosen.record["failure_label"] != "no_product"
            ):
                raise EvaluatorError(
                    "a ladder's row_step is a solve at the row's x labelled no_product, "
                    "with rung 0"
                )
            return chosen, (0, history)
        if rung == 0:
            return attempt, (0, history)
        last = context._last
        cure = None if last is None else last._attempt
        if (
            cure is None
            or last.timed_out
            or cure.x != request.x
            or cure.record["status"] != "ok"
            or cure.s is None
        ):
            raise EvaluatorError(
                f"rung {rung}: the ladder's last step is not a solve at the row's x "
                "whose stage 1 passed"
            )
        cure.e2 = self._cost_attempt(cure)
        return cure, (rung, history)

    def _timed_out(
        self, record: dict[str, Any], caps: Mapping[str, Any] | None = None
    ) -> _Attempt:
        self._state = "dead" if self.session.app is None else "dirty"  # R2.4
        return _Attempt(record, True, caps=dict(caps or {}))

    def _attempt(self, request: Request, times: list[float]) -> _Attempt:
        try:
            self._prepare(fresh=request.is_check or self._cold)
        except _SessionCrash:
            raise  # _recover_crash preserves the observed G1 event, including an unpaid one.
        except (SessionError, EvaluatorError, AttributeError) as error:
            if isinstance(error, AttributeError) and not hasattr(
                error, "_e1_member_failure_at"
            ):
                raise
            if self._first_e1_point is not None and not self._first_e1_admitted:
                raise FirstE1AdmissionError(
                    _first_e1_evidence(
                        "initial preparation", "base.hsc open and bed geometry", error
                    )
                ) from error
            if isinstance(error, SessionTimeout):
                return self._timed_out(
                    self._failed_record(gate.SolveOutcome(error=error, step="write"))
                )
            raise
        self._started_fresh = self._state == "fresh"
        self._start_x = (
            self._base_x
            if self._started_fresh or self._warm_x is None
            else self._warm_x
        )
        # K7: the keyword is passed only where it applies, so that every other call is
        # the call it was (a stand-in that replaces the step takes no new keyword)
        k7 = {"second_read": True} if self._balance_alone_read_applies(request) else {}
        attempt = self._run_point(request.x, TOLERANCES[request.origin], times, **k7)
        if attempt.timed_out or attempt.s is None:
            return attempt
        attempt.e2 = self._cost_attempt(attempt)
        if request.origin == "verify" and attempt.record["status"] == "ok":
            try:
                self._save(request.verifies)
            except SessionTimeout as error:
                return self._timed_out(
                    self._failed_record(gate.SolveOutcome(error=error, step="solve"))
                )
        return attempt

    def _run_point(
        self,
        x: dict[str, float],
        tolerances: str,
        times: list[float],
        reset_columns: tuple[str, ...] = (),
        *,
        second_read: bool = False,
    ) -> _Attempt:
        """One solve at x on the open case, and its gate: an attempt's core and a ladder
        step's whole. ``second_read`` lets the gate step read the case once more after a
        failure on balance alone (K7; :meth:`_balance_alone_read_applies`). Scaled results
        that overflow leave no usable scale factor: the point is ``no_product`` (R5.6,
        the ported R5 tests)."""
        if self._first_e1_point is not None:
            self._check_bounds(x)
            x = dict(self._first_e1_point.x)
        try:
            outcome, solve_s = self._solve_phase(x, tolerances, reset_columns)
        except _SessionCrash as crash:
            if crash.solve_s is not None:
                times.append(crash.solve_s)
            raise
        if solve_s is not None:
            times.append(solve_s)
        if outcome is not None:
            record = self._failed_record(outcome)
            if gate.is_timeout(outcome.error):
                return self._timed_out(record, self._reset_caps)  # V3.1
            if _is_rpc_gone(outcome.error):
                raise _SessionCrash(record, outcome.step, "rpc_disconnect")
            return _Attempt(record, False, x=x, caps=dict(self._reset_caps))
        # K7: as in _attempt, the keyword only where it applies
        record, snapshot, s, costing = (
            self._gate(second_read=True) if second_read else self._gate()
        )
        if record["failure_label"] == "timeout":
            return self._timed_out(record, self._reset_caps)
        read_error = record["hidden"]["com_error"]
        if read_error is not None and read_error.get("step") == "read":
            if read_error.get("hresult") in RPC_GONE:  # I1: a crash at the read
                raise _SessionCrash(record, "gate read", "rpc_disconnect")
        else:
            self.session.completed_solve()  # I1: only after a read that returned
        # K7: a failed record comes with a snapshot only from the second read
        alone = snapshot is not None and record["status"] != "ok"
        attempt = _Attempt(
            record,
            False,
            s=s,
            x=x,
            caps=dict(self._reset_caps),
            balance_alone_read=alone,
        )
        if snapshot is not None and s is not None:
            try:
                attempt.raw = self._raw(x, snapshot, s)
                self._merge_costing(attempt.raw, costing, s)
                if self._full_study:
                    cost_point = metrics_module.registered_costing()["cost_point"]
                    attempt.cost_point = cost_point(
                        self.search_identity.search_id,
                        self.run_id,
                        self.ledger.next_eval_id(),
                        uuid.uuid4().hex,
                    )
                    attempt.raw["costing_point"] = asdict(attempt.cost_point)
                _finite_tree(attempt.raw)
            except (ConstraintError, OverflowError):
                if alone:  # K7: the gate's record stays as the gate wrote it, uncosted
                    return _Attempt(record, False, x=x, caps=dict(self._reset_caps))
                stage1 = gate.classify(None, snapshot, self._inputs)
                failed = gate.Stage1(
                    status="failed", failure_label="no_product", hidden=stage1.hidden
                )
                return _Attempt(
                    gate.gate_record(failed), False, x=x, caps=dict(self._reset_caps)
                )
        return attempt

    def _failed_record(self, outcome: gate.SolveOutcome) -> dict[str, Any]:
        return gate.run_gate(
            lookup=self._lookup, solver=None, inputs=self._inputs, outcome=outcome
        )

    @contextmanager
    def _com_access(self, *members: str):
        """Mark a failed member of this specific COM access, before its timer settles."""
        try:
            yield
        except AttributeError as error:
            match = _COM_MEMBER_ERROR.fullmatch(str(error))
            if match and (match[1] or match[2]) in members:
                error._e1_member_failure_at = self._clock()
            raise

    def _raise_if_crashed(
        self,
        error: Exception,
        operation: str,
        step: str,
        *,
        observed_member: bool = False,
        admission: dict | None = None,
    ) -> None:
        """Recognize the two P15 RPC codes or a corroborated pywin32 lookup failure."""
        if _is_rpc_gone(error):
            record = self._failed_record(gate.SolveOutcome(error=error, step=step))
            raise _SessionCrash(
                record, operation, "rpc_disconnect", admission=admission
            ) from error
        if admission is not None:
            # This first structural check has no process census in its deadline.
            # A missing property by itself supplies no evidence of an exited process.
            return
        if not isinstance(error, AttributeError) or not (
            observed_member or hasattr(error, "_e1_member_failure_at")
        ):
            return
        pid, birth = self.session.own_pid, self.session.own_started
        if pid is None or birth is None:
            return
        observed = census(self.session.processes)
        if observed.error is not None or observed.unreadable:
            return
        if pid not in observed.listed:
            evidence = "owned_pid_absent"
        elif pid in observed.ended:
            evidence = "owned_pid_ended"
        elif pid in observed.running and observed.started.get(pid) not in (None, birth):
            evidence = "owned_pid_reused"
        else:
            return
        hidden = gate._empty_hidden(
            self._inputs
        )  # Same unevaluated flags as the RPC form; no fabricated HRESULT.
        hidden["com_error"] = {
            "step": step,
            "hresult": None,
            "scode": None,
            "message": str(error),
        }
        raise _SessionCrash(
            gate.gate_record(gate.Stage1("failed", "com_error", hidden)),
            operation,
            evidence,
        ) from error

    def _recover_crash(
        self, request: Request, times: list[float], crash: _SessionCrash
    ) -> dict:
        """Record the observed loss. Only an admitted point can be checkpointed and paid."""
        self._state = "dead"
        pid, birth = self.session.own_pid, self.session.own_started
        refusal = None
        if self._first_e1_point is not None and not self._first_e1_admitted:
            cause = crash.__cause__ if isinstance(crash.__cause__, Exception) else crash
            refusal = FirstE1AdmissionError(
                crash.admission
                or _first_e1_evidence("initial preparation", crash.operation, cause)
            )
            if type(pid) is not int or type(birth) is not int:
                raise refusal from crash  # No established process identity to publish.
        self._g1_events.append(
            {
                "event": "crash",
                "operation": crash.operation,
                "evidence": crash.evidence,
                "pid": pid,
                "started": birth,
                "error": copy.deepcopy(crash.record["hidden"]["com_error"]),
                "prior_ledger_sha256": _sha256(self.ledger.rows),
                "request": {
                    "run_id": self.run_id,
                    "eval_id": self.ledger.next_eval_id(),
                    "origin": request.origin,
                    "x": dict(request.x),
                    "verifies": request.verifies,
                },
            }
        )
        if refusal is not None:
            # _evaluate_locked publishes exactly one attempt with scientific_row=None.
            raise refusal from crash
        row = self._row(request, _Attempt(crash.record, False), times)
        restart = self._restart_event("crash")
        self._g1_events.append(restart)
        row["g1_events"] = self._g1_events
        self._g1_unfinished = True
        self._monitor.write(row)
        try:
            self._restart_base(restart)
        except BaseException:
            # An interrupt can leave the restart's outcome unknown. The older on-disk
            # checkpoint already records that possibility if this write is interrupted.
            self._monitor.write(row)
            self.ledger.append(row)
            raise
        self._monitor.write(row)
        if request.origin == "drift_check":
            self._cold = True
        return row

    def _restart_event(self, trigger: str) -> dict:
        return {
            "event": "restart",
            "trigger": trigger,
            "outcome": "unknown",
            "count_before": self.session.restarts_without_solve,
            "count_after": None,
        }

    def _restart_base(self, event: dict) -> None:
        """Use G1's normal start check, counter and authenticated original-base reopen."""
        previous = self.session.own_pid, self.session.own_started
        try:
            try:
                self.session.restart()
            except AttributeError as error:
                current = self.session.own_pid, self.session.own_started
                if current != previous and all(type(value) is int for value in current):
                    member = _internal_reopen_member(error, self.session, self._base)
                    if member is not None:
                        self._raise_if_crashed(
                            error,
                            f"restart reopen {member}",
                            "write",
                            observed_member=True,
                        )
                raise
            if self.session.case is None or self.session.case_path != self._base:
                self._open()
            else:
                try:
                    with self.session.deadline(self._deadline_s("reopen")):
                        self._check_beds()
                except AttributeError as error:
                    self._raise_if_crashed(error, "restart bed check", "read")
                    raise
                self._opened()
        except Exception as error:
            event.update(
                outcome="failed",
                count_after=self.session.restarts_without_solve,
                error_type=type(error).__name__,
                error=str(error),
            )
            crash = error if isinstance(error, _SessionCrash) else None
            if _is_rpc_gone(error):
                current = self.session.own_pid, self.session.own_started
                if current == previous or not all(
                    type(value) is int for value in current
                ):
                    raise SessionError(
                        f"G1 lost an unverified startup during restart: {error}"
                    ) from error
                record = self._failed_record(
                    gate.SolveOutcome(error=error, step="write")
                )
                crash = _SessionCrash(record, "restart", "rpc_disconnect")
            if crash is not None:
                if self._first_e1_point is not None and not self._first_e1_admitted:
                    # FirstPaidStart opens the initial case through this method. Surface
                    # the observed loss once, without claiming a restart or a paid row.
                    if crash is error:
                        raise
                    raise crash from error
                event["crash_during_restart"] = {
                    "operation": crash.operation,
                    "evidence": crash.evidence,
                    "error": crash.record["hidden"]["com_error"],
                    "pid": self.session.own_pid,
                    "started": self.session.own_started,
                }
                # Only the original evaluation's crash enters _recover_crash. Losing
                # the process during recovery ends this attempt without another restart.
                if event["trigger"] != "crash":
                    raise SessionError(
                        f"base.hsc could not be reopened after a restart: {error}"
                    ) from error
                if crash is not error:
                    raise crash from error
            if isinstance(error, SessionTimeout):
                raise SessionError(
                    f"base.hsc could not be reopened after a restart: {error}"
                ) from error
            raise
        event.update(
            outcome="reopened",
            count_after=self.session.restarts_without_solve,
            pid=self.session.own_pid,
            started=self.session.own_started,
            base_case_id=self.base_case_id,
        )

    def _prepare(self, *, fresh: bool) -> None:
        """Restart a dead session, or reopen ``base.hsc`` after a failed row, for a check
        row, when cold, and when someone else restarted or reopened the case (points 10
        and 12; R6.1). Before such a reopen, a planned restart of HYSYS when one is due
        (:meth:`_planned_restart`). One whose start is refused or times out leaves no
        application, and G1's restart below takes over with its event and its count. The
        session's False (its own process not found running) leaves the process as it was,
        and the reopen meets a crash as it would without the planned restart."""
        recycle = self._planned_restart(fresh)
        if recycle is not None:
            try:
                recycle()
            except (StartRefused, SessionTimeout):
                pass  # no application now: G1's restart below, with its event and count
        if self.session.app is None:
            event = self._restart_event("session_unavailable")
            try:
                self._restart_base(event)
            finally:
                # M2's lazy initial start uses this same interface without a restart.
                if (
                    self.session.restarts_without_solve > event["count_before"]
                    or event.get("error_type") == "RestartLimit"
                ):
                    self._g1_events.append(event)
            return
        if self._reopen_due(fresh):
            self._open()

    def _reopen_due(self, fresh: bool) -> bool:
        """Whether :meth:`_prepare` reopens ``base.hsc``: the one condition for the reopen
        and for a planned restart before it."""
        return (
            self.session.case is None
            or self.session.case is not self._case_seen
            or self.session.case_path != self._base
            or self._state in ("dirty", "dead")
            or (fresh and self._state != "fresh")
        )

    def _planned_restart(self, fresh: bool) -> Callable[[], Any] | None:
        """The session's ``recycle`` when a planned restart of HYSYS comes before this
        reopen (:data:`RECYCLE_AFTER_OPENS`), else None. Only before a reopen that comes
        anyway (:meth:`_reopen_due`), and never before M2's first E1 point is admitted (its
        start opens the case through :meth:`_restart_base`). Only on a session whose
        application is there, that has opened at least K cases since its last start (an
        int ``opens_since_start``) and that offers a callable ``recycle``. Each name is read
        once, and a session without them (a fake, a session of an older build, a wrapper
        that does not pass them through) has no planned restart. G2's ladder reopens
        through :meth:`_open` and so never has one."""
        if self.session.app is None or not self._reopen_due(fresh):
            return None
        if self._first_e1_point is not None and not self._first_e1_admitted:
            return None
        opens = getattr(self.session, "opens_since_start", None)
        if type(opens) is not int or opens < RECYCLE_AFTER_OPENS:
            return None
        recycle = getattr(self.session, "recycle", None)
        return recycle if callable(recycle) else None

    def _open(self) -> None:
        operation, step = "reopen", "write"
        try:
            with self.session.deadline(self._deadline_s("reopen")):
                with self._com_access("Close", "SimulationCases", "Open", "Activate"):
                    self.session.open(self._base)
                if self._first_e1_point is not None and not self._first_e1_admitted:
                    operation, step = "base.hsc bed geometry", "read"
                self._check_beds()
        except SessionTimeout:
            raise
        except Exception as error:
            self._raise_if_crashed(error, operation, step)
            if gate.is_com_error(error):
                raise SessionError(f"base.hsc could not be opened: {error}") from error
            raise
        self._opened()

    def _opened(self) -> None:
        self._state = "fresh"
        self._case_settings = "saved"
        self._case_seen = self.session.case

    def _check_beds(self) -> None:
        """The bed cross-section check after every open (second task, point 3)."""
        for vid, area in self._areas.items():
            handle = self._candidates[vid].hysys_handle
            where = f"{vid}: bed {handle.name!r}"
            with self._com_access(*_LOOKUP_MEMBERS, "TubeDiameterValue"):
                bed = self._lookup(handle.object, handle.name)
                diameter = bed.TubeDiameterValue
            if (
                isinstance(diameter, bool)
                or not isinstance(diameter, numbers.Real)
                or gate.is_sentinel(diameter)
                or not math.isfinite(diameter)
                or not diameter > 0
            ):
                raise EvaluatorError(
                    f"{where}: TubeDiameterValue reads {diameter!r}, not a diameter"
                )
            with self._com_access("NumberOfTubes"):
                tubes = bed.NumberOfTubes
            if (
                isinstance(tubes, bool)
                or not isinstance(tubes, numbers.Real)
                or not math.isfinite(tubes)
                or not float(tubes).is_integer()
                or tubes < 1
            ):
                raise EvaluatorError(
                    f"{where}: NumberOfTubes reads {tubes!r}, not a whole count"
                )
            found = math.pi / 4.0 * float(diameter) ** 2 * float(tubes)
            if abs(found - area) > CROSS_SECTION_REL_TOL * area:
                raise EvaluatorError(
                    f"{where}: pi/4 x {diameter!r}^2 x {tubes!r} = {found!r} m2, not the "
                    f"given cross-section {area!r} m2"
                )
            if self._voids is not None:
                with self._com_access("VoidFraction"):
                    void = bed.VoidFraction
                if void != self._voids[vid]:
                    raise EvaluatorError(
                        f"{where}: VoidFraction reads {void!r}, not {self._voids[vid]!r}"
                    )

    def _solve_phase(
        self,
        x: Mapping[str, float],
        tolerances: str,
        reset_columns: tuple[str, ...] = (),
    ) -> tuple[gate.SolveOutcome | None, float | None]:
        """Hold, the settings set, the writes, release, the wait, ``cf.Run()`` on each
        column not converged, the wait again, under one deadline (point 7). Returns the
        outcome of a raise (or None) and the attempt's solve time of point 5 (a): the
        flag waits after the release and after each ``cf.Run()``, a timed-out one counted
        to the deadline, the confirmations left out; None before the release."""
        step, released, solve_s, started = "write", False, 0.0, None
        self._reset_caps = {}
        checking = None
        try:
            self._deadline_at = self._clock() + self._deadline_s("solve")
            with self.session.deadline(self._deadline_s("solve")):
                if self._first_e1_point is not None:
                    point = self._first_e1_point
                    tray = self._variables.structural_tier[0].hysys_handle
                    checking = f"{tray.name}.NumberOfTrays"
                    with self._com_access(*_LOOKUP_MEMBERS, "NumberOfTrays"):
                        count = self._resolve(tray).NumberOfTrays
                    if count != point.stages:
                        raise EvaluatorError(
                            f"fixed column stage count or quench split differs: read {count!r}, expected {point.stages}"
                        )
                    checking = f"{point.quench_name}.SplitsValue"
                    with self._com_access(*_LOOKUP_MEMBERS, "SplitsValue"):
                        splits = tuple(
                            self._lookup("operation", point.quench_name).SplitsValue
                        )
                    if splits != point.quench_splits:
                        raise EvaluatorError(
                            f"fixed column stage count or quench split differs: read {splits!r}, expected {point.quench_splits!r}"
                        )
                    if self._clock() >= self._deadline_at:
                        raise _DeadlinePassed(
                            "first-E1 fixed controls returned after the solve deadline"
                        )
                    self._first_e1_admitted = True
                    checking = None
                with self._com_access("Solver", "CanSolve"):
                    self.session.hold()
                self._write_settings(tolerances)
                for vid, value in x.items():
                    variable = self._candidates[vid]
                    with self._com_access(
                        *_LOOKUP_MEMBERS,
                        _member(variable.hysys_handle.member),
                        "SetValue",
                    ):
                        self._write(variable, value)
                step = "solve"
                started = self._clock()
                released = True
                with self._com_access("Solver", "CanSolve"):
                    self.session.release()
                self._wait_flags()
                solve_s += self._clock() - started
                started = None
                self._confirm_quiescent()
                for name in reset_columns:  # a ladder's column rung (session L's note)
                    with self._com_access(*_LOOKUP_MEMBERS):
                        flowsheet = self._lookup("column_flowsheet", name)
                    started = self._clock()
                    with self._com_access("Reset", "Run"):
                        flowsheet.Reset()
                        flowsheet.Run()
                    self._wait_flags()
                    solve_s += self._clock() - started
                    started = None
                    self._confirm_quiescent()
                    with self._com_access("MaximumIterations"):
                        self._reset_caps[name] = flowsheet.MaximumIterations  # I3
                for column in self._inputs.columns:
                    if column.name in reset_columns:
                        continue
                    with self._com_access(*_LOOKUP_MEMBERS, "CfsConverged"):
                        flowsheet = self._lookup("column_flowsheet", column.name)
                        converged = flowsheet.CfsConverged
                    if not _flag(converged, f"{column.name} CfsConverged"):
                        started = self._clock()
                        with self._com_access("Run"):
                            flowsheet.Run()
                        self._wait_flags()
                        solve_s += self._clock() - started
                        started = None
                        self._confirm_quiescent()
                with self._com_access("Solver"):
                    self._solver = self.session.case.Solver  # for the gate (R6.8)
        except Exception as error:
            if checking is not None:
                phase = (
                    ("G2 column reset" if reset_columns else "B7 retry")
                    if self._first_e1_admitted
                    else "initial admission"
                )
                evidence = _first_e1_evidence(phase, checking, error)
                if not self._first_e1_admitted:
                    self._raise_if_crashed(error, checking, "read", admission=evidence)
                    raise FirstE1AdmissionError(evidence) from error
                # Preserve ordinary owned-process crash detection and G1's recovery.
                self._raise_if_crashed(
                    error, f"fixed-control recheck {checking}", "read"
                )
                raise _FirstE1Recheck(evidence, error) from error
            end = getattr(error, "_e1_member_failure_at", None)
            if end is None:
                end = self._clock()
            if gate.is_timeout(error):
                end = min(end, self._deadline_at)
            if started is not None:
                solve_s += max(end - started, 0.0)
            elapsed = solve_s if released else None
            if isinstance(error, _SettingRefused):
                self._raise_if_crashed(error.__cause__, "setting write", "write")
                raise
            if not (gate.is_timeout(error) or gate.is_com_error(error)):
                try:
                    self._raise_if_crashed(error, step, step)
                except _SessionCrash as crash:
                    crash.solve_s = elapsed
                    raise
                raise
            return gate.SolveOutcome(error=error, step=step), elapsed
        finally:
            self._deadline_at = math.inf
        return None, solve_s

    def _write_settings(self, needed: str) -> None:
        """Write the settings set the row needs when the case holds another (point 11):
        a refused write is the error exit, never a row of that x; a write that hangs until
        the deadline kills HYSYS is the point's timeout (R3.4)."""
        if self._case_settings == needed:
            return
        for (word, name, member), value in self._sets[needed].items():
            try:
                with self._com_access(*_LOOKUP_MEMBERS, member):
                    setattr(self._lookup(word, name), member, value)
            except Exception as error:
                raise _SettingRefused(
                    f"the {needed} setting {word} {name!r} {member} = {value!r} was "
                    f"refused: {error}"
                ) from error
        self._case_settings = needed

    def _resolve(self, handle: Any) -> Any:
        """The handle's object over the lookup, with E1's two words (point 6)."""
        if handle.object == "column_spec":
            flowsheet = self._lookup("column_flowsheet", handle.name)
            return flowsheet.Specifications.Item(handle.spec)
        return self._read_object(handle.object, handle.name)

    def _read_object(self, word: str, name: str) -> Any:
        if word == "tray_section":
            column, _, section = name.rpartition("/")
            return self._lookup("column_flowsheet", column).Operations.Item(section)
        return self._lookup(word, name)

    def _write(self, variable: Variable, value: float) -> None:
        """Write one value through its handle (point 6)."""
        handle, kind = variable.hysys_handle, self._kinds[variable.id]
        member = _member(handle.member)
        obj = self._resolve(handle)
        if kind == "set_value":
            getattr(obj, member).SetValue(value, variable.unit)
        elif kind == "ratio_flow":
            getattr(obj, member).SetValue(value * self._flows[variable.id], "kgmole/h")
        elif kind == "tee_split":
            current = tuple(getattr(obj, member))
            if len(current) != 2:
                raise EvaluatorError(
                    f"{variable.id}: the tee has {len(current)} splits; E1 writes two"
                )
            pair = [1.0 - value, 1.0 - value]
            pair[handle.index] = value
            setattr(obj, member, tuple(pair))
        elif kind == "spec_goal":
            setattr(obj, member, value)
        else:  # bed_length
            setattr(obj, member, value / self._areas[variable.id])

    def _check_deadline(self) -> None:
        """End a wait whose deadline has passed though no call failed (R1.2): inside the
        deadline's block, so the session judges it (a kill that failed is its
        ``SessionError``)."""
        if (
            self._clock() >= self._deadline_at + QUIESCENCE_POLL_S
        ):  # a poll's grace (V1.1)
            raise _DeadlinePassed("the wait passed its deadline")

    def _busy(self) -> bool:
        with self._com_access("Solver", "IsSolving"):
            busy = self.session.case.Solver.IsSolving
        if _flag(busy, "IsSolving"):
            return True
        for column in self._inputs.columns:
            with self._com_access(*_LOOKUP_MEMBERS, "SolvingStatus"):
                busy = self._lookup("column_flowsheet", column.name).SolvingStatus
            if _flag(busy, f"{column.name} SolvingStatus"):
                return True
        return False

    def _wait_flags(self) -> None:
        """Poll until ``IsSolving`` and every column's ``SolvingStatus`` read False."""
        while self._busy():
            self._sleep(QUIESCENCE_POLL_S)
            self._check_deadline()

    def _snapshot_json(self) -> dict[str, Any]:
        with self._com_access(*_LOOKUP_MEMBERS, "Solver", *self._snapshot_members):
            snapshot = gate.read_snapshot(
                self._lookup, self.session.case.Solver, self._inputs, self._reads
            )
        return snapshot.to_json()

    def _confirm_quiescent(self) -> None:
        """Two snapshots one poll apart are equal (point 7); kept out of ``solve_s``."""
        first = self._snapshot_json()
        while True:
            self._sleep(QUIESCENCE_POLL_S)
            self._check_deadline()
            self._wait_flags()
            second = self._snapshot_json()
            if second == first:
                return
            first = second

    def _costing_observations(self):
        """Read qualified costing operands at the reference feed after stage 1."""
        reader = gate.live_reader(self._read_object, self._inputs.component_order)
        observations = {}
        issues = {}
        member_error = None
        for group, reads in self._costing_reads.items():
            group_values = {}
            for key, read in reads.items():
                # P14 established molar density on a solved SRK vapour stream.
                # A zero-flow vent has no measured flowing vapour phase.
                if group == "costing_vapour_molar_density_kgmole_m3":
                    flow = observations.get(
                        "costing_vapour_molar_flow_kgmole_h", {}
                    ).get(key)
                    if flow is None or flow <= 0:
                        group_values[key] = None
                        issues.setdefault(group, {})[key] = (
                            "no positive measured vapour flow at this outlet"
                        )
                        continue
                value = None
                members = (*_LOOKUP_MEMBERS, read.member, "IsKnown", "GetValue")
                try:
                    with self._com_access(*members):
                        observed = reader(read)
                    if not gate.is_sentinel(observed):
                        value = observed
                    elif self._full_study:
                        issues.setdefault(group, {})[key] = (
                            "native read unknown, nonfinite or sentinel"
                        )
                except AttributeError as error:
                    if not (
                        hasattr(error, "_e1_member_failure_at") or error.name in members
                    ):
                        raise
                    member_error = error
                    if self._full_study:
                        issues.setdefault(group, {})[key] = (
                            "native COM member unavailable"
                        )
                except Exception as error:
                    codes = gate.com_codes(error)
                    if (
                        not codes
                        or _is_rpc_gone(error)
                        or not (_COSTING_READ_UNAVAILABLE & set(codes))
                    ):
                        raise
                    if self._full_study:
                        issues.setdefault(group, {})[key] = (
                            f"native COM read unavailable; HRESULTs {sorted(codes)}"
                        )
                group_values[key] = value
            observations[group] = group_values
        if self._full_study:
            observations["costing_read_issues"] = issues
        return observations, member_error

    def _gate(
        self, *, second_read: bool = False
    ) -> tuple[dict[str, Any], gate.Snapshot | None, float | None, dict]:
        """The gate with the scaling between its stages (points 1 and 8); the solver
        object was taken under the solve's deadline (R6.8). With ``second_read``, a gate
        that fails on balance alone is followed by :meth:`_read_for_balance_alone` (K7);
        its record is returned as the gate wrote it."""
        captured: dict[str, Any] = {}
        component = self._inputs.product.component

        def stage2_reader(snapshot: gate.Snapshot) -> Reader:
            flow = snapshot.find(self._product_read).value[component]
            s = scale_factor(self._target_kg_h, flow, self._product_mw)
            if s is None:
                raise _NoProduct(snapshot)
            captured.update(snapshot=snapshot, s=s)
            return _scaling_reader(snapshot.reader(), s)

        observations = {}
        member_error = None
        try:
            with ExitStack() as outer:

                @contextmanager
                def read_guard():
                    timer = self.session.deadline(self._deadline_s("read"))
                    if self._costing_reads:
                        # Keep this same timer for supplemental reads. Its final timeout
                        # supersedes any COM failure produced by the deadline's kill.
                        outer.enter_context(timer)
                        timer = nullcontext()
                    with (
                        timer,
                        self._com_access(*_LOOKUP_MEMBERS, *self._snapshot_members),
                    ):
                        yield

                record = gate.run_gate(
                    lookup=self._lookup,
                    solver=self._solver,
                    inputs=self._inputs,
                    constraints=self._constraints,
                    read_guard=read_guard,
                    stage2_reader=stage2_reader,
                )
                if second_read and not captured and _fails_on_balance_alone(record):
                    try:
                        self._read_for_balance_alone(captured)
                    except Exception as error:
                        if not (gate.is_timeout(error) or gate.is_com_error(error)):
                            raise
                        # K7, the ruling's condition 5: as for the gate's own read, the
                        # read's COM error or timeout is the row's outcome
                        outcome = gate.SolveOutcome(error=error, step="read")
                        return self._failed_record(outcome), None, None, {}
                if self._costing_reads and (
                    record["status"] == "ok" or "snapshot" in captured
                ):
                    observations, member_error = self._costing_observations()
            if member_error is not None:
                # PID evidence is obtained after the COM read timer has settled.
                self._raise_if_crashed(
                    member_error, "costing read", "read", observed_member=True
                )
        except AttributeError as error:
            self._raise_if_crashed(error, "gate read", "read")
            raise
        except _NoProduct as stop:  # a flow below 0 passes stage 1: no scale factor
            stage1 = gate.classify(None, stop.snapshot, self._inputs)
            failed = gate.Stage1(
                status="failed", failure_label="no_product", hidden=stage1.hidden
            )
            return gate.gate_record(failed), None, None, {}
        except Exception as error:
            if not self._costing_reads or not (
                gate.is_timeout(error) or gate.is_com_error(error)
            ):
                raise
            return (
                self._failed_record(gate.SolveOutcome(error=error, step="read")),
                None,
                None,
                {},
            )
        return record, captured.get("snapshot"), captured.get("s"), observations

    def _balance_alone_read_applies(self, request: Request) -> bool:
        """K7 (amendment 18; the advising session's ruling of 2 December 2026, way (a),
        condition 3, first choice): the second read is taken only for the base row of a
        search, the row from which the launcher makes its frame, and only where there is
        a cost to take: a cost engine, outside the full study and outside a fixed
        first-E1 point."""
        return (
            request.origin == "base"
            and self._engine is not None
            and not self._full_study
            and self._first_e1_point is None
        )

    def _read_for_balance_alone(self, captured: dict[str, Any]) -> None:
        """K7: the gate measures no stage 2 after a failed stage 1, so a row whose gate
        fails on balance alone has no snapshot and no scale factor. Read the solved case
        once more, as the gate's own read does (under the read's deadline, or under the
        timer that the costing reads keep open), and take the scale factor as the stage-2
        reader does. The gate's record is not touched; a product flow that gives no
        scale factor leaves the row uncosted."""
        reads = [h for c in (self._constraints or {}).values() for h in c.reads()]
        timer = (
            nullcontext()
            if self._costing_reads
            else self.session.deadline(self._deadline_s("read"))
        )
        with timer, self._com_access(*_LOOKUP_MEMBERS, *self._snapshot_members):
            snapshot = gate.read_snapshot(
                self._lookup, self._solver, self._inputs, reads
            )
        flow = snapshot.find(self._product_read).value[self._inputs.product.component]
        s = scale_factor(self._target_kg_h, flow, self._product_mw)
        if s is not None:
            captured.update(snapshot=snapshot, s=s)

    def _merge_costing(self, raw, costing, scale):
        """Use the same checked conversion for E1 and independently observed W9 reads."""
        if self._full_study:
            reference = {g: v for g, v in costing.items() if g != "costing_read_issues"}
            target = scaled_costing(
                reference, self._costing_reads, scale, members=_costing_read_members()
            )
            raw.update(
                target,
                costing_reference=copy.deepcopy(reference),
                costing_scale_factor=scale,
                costing_read_issues=copy.deepcopy(costing["costing_read_issues"]),
            )
        else:
            raw.update(costing)

    def _cost_attempt(self, attempt: _Attempt) -> dict[str, Any]:
        if not self._full_study:
            # Brief A-S2 (cost, general), task 2: a screening engine that holds bed volumes
            # of the base folder scales them by the point's own factor. Every other engine
            # is called exactly as before (a stand-in or a wrapped _run_engine included).
            if getattr(self, "_screening", False) and getattr(
                self._engine, "base_bed_volumes_m3", None
            ):
                return self._sizing_outcome(
                    attempt, self._run_engine(attempt.raw, scale_factor=attempt.s)
                )
            return self._sizing_outcome(attempt, self._run_engine(attempt.raw))
        # Only the admitting attempt reaches E2; ladder intermediates do not
        # supply their scale or native observations to the final cure.
        return self._run_engine(
            attempt.raw, scale_factor=attempt.s, cost_point=attempt.cost_point
        )

    def _sizing_outcome(self, attempt: _Attempt, e2: dict[str, Any]) -> dict[str, Any]:
        """Rule 4 of 1 Dec 2026 (sprint A-S2): a converged point the screening estimate
        cannot price becomes a failed evaluation of class ``sizing_failed``."""
        found = e2.get("metrics") if isinstance(e2, Mapping) else None
        breakdown = e2.get("e2_breakdown") if isinstance(e2, Mapping) else None
        marked = list((breakdown or {}).get("screening_failed") or ())
        if (
            getattr(self, "_screening", False)
            and attempt.record["status"] == "ok"
            and isinstance(found, Mapping)
            and (found.get("capex_MUSD") is None or marked)
        ):
            flags = e2.get("e2_flags") or {}
            capex_null = found.get("capex_MUSD") is None
            attempt.record = {
                **attempt.record,
                "status": "failed",
                "failure_label": SIZING_FAILED,
                "sizing_failure": {
                    "objective": "capex_MUSD" if capex_null else "co2e_kg_t",
                    "reasons": [
                        *(flags.get("capex_MUSD", ()) if capex_null else ()),
                        *marked,
                    ],
                },
            }
        return e2

    def _energy_bound(self, request: Request, attempt: _Attempt) -> None:
        """Amendment 47 (Haochen's word of 3 Dec 2026, about 18:10; sprint A-S2): E1's
        plausibility bound. A costed point of any origin but ``base`` (the checks too),
        of any engine, whose ``energy_GJ_t`` is more than :data:`ENERGY_PLAUSIBILITY_K`
        times the stored base row's is not a design: its record fails with
        :data:`IMPLAUSIBLE_ENERGY` and the ratio, and it carries no objective values
        (``metrics`` and ``derived`` null). The base row's value is read from this
        search's ledger, so a resumed E1 and a check use it too. A sizing failure above
        the bound takes the bound's class and keeps its reasons; a stage-1 failure is
        left as it is; a point without the quantity is not compared; the bound is off
        when the base row has no energy use. :meth:`_solve` calls it after the ladder and
        before E1's next state, so the ladder never runs on such a point and the next
        point reopens the base case (point 10)."""
        if request.origin == "base" or attempt.timed_out:
            return
        record = attempt.record
        if not (
            record.get("status") == "ok" or record.get("failure_label") == SIZING_FAILED
        ):
            return
        e2 = attempt.e2 if isinstance(attempt.e2, Mapping) else {}
        value = _energy_value(e2)
        if value is None:
            return
        base, base_value = _energy_bound_base(self.ledger.rows, self.base_case_id)
        if base_value is None or not value > ENERGY_PLAUSIBILITY_K * base_value:
            return
        ratio = value / base_value
        attempt.record = {
            **record,
            "status": "failed",
            "failure_label": IMPLAUSIBLE_ENERGY,
            "energy_bound": {
                "K": ENERGY_PLAUSIBILITY_K,
                "quantity": ENERGY_BOUND_QUANTITY,
                "energy_GJ_t": value,
                "base_energy_GJ_t": base_value,
                "base_eval_id": base.get("eval_id"),
                "ratio": ratio if math.isfinite(ratio) else None,
            },
        }
        attempt.e2 = {**e2, "metrics": None, "derived": None}

    def _run_engine(
        self, raw: dict[str, Any], *, scale_factor=None, cost_point=None
    ) -> dict[str, Any]:
        """E2's engine on a point whose stage 1 passed, and ``derived`` from its result
        (second task, point 1); any error is the error exit, never a ``null``."""
        if self._engine is None:
            return {}
        try:
            kwargs = (
                {"scale_factor": scale_factor, "cost_point": cost_point}
                if self._full_study
                else {}
            )
            if not self._full_study and scale_factor is not None:
                kwargs = {"scale_factor": scale_factor}  # the screening engine (A-S2)
            out = self._engine(
                results=copy.deepcopy(raw),
                utilities=None if self._utilities is None else dict(self._utilities),
                settings=self._settings,
                **kwargs,
            )
            _check_engine_output(out)
            found, breakdown = out["metrics"], out["e2_breakdown"]
            derived = metrics_module.ledger_derived(
                self._settings,
                capex_MUSD=found["capex_MUSD"],
                opex_MUSD_y=found["opex_MUSD_y"],
                capex_by_unit_MUSD=breakdown["capex_by_unit_MUSD"],
                prices_used=out["prices_used"],
            )
        except EvaluatorError:
            raise
        except Exception as error:
            raise EvaluatorError(
                f"E2's engine or ledger_derived failed: {error}"
            ) from error
        return {
            "metrics": copy.deepcopy(found),
            "e2_breakdown": copy.deepcopy(breakdown),
            "derived": derived,
            "e2_flags": copy.deepcopy(out["flags"]),
        }

    def _save(self, verifies: int) -> None:
        """A ``verify`` row's case, saved before its row is appended (point 12; A16d); a
        save error other than a timeout is the error exit (R6.4)."""
        folder = self.ledger.folder / VERIFIED_DIR
        try:
            folder.mkdir(exist_ok=True)
            with self.session.deadline(self._deadline_s("save")):
                with self._com_access("SaveAs"):
                    self.session.save_as(folder / f"{verifies}.hsc")
        except SessionTimeout:
            raise
        except OSError as error:  # V1.3: a folder that cannot be made
            raise EvaluatorError(
                f"{folder} cannot hold the verify case: {error}"
            ) from error
        except Exception as error:
            self._raise_if_crashed(error, "verification save", "solve")
            if gate.is_com_error(error):
                raise EvaluatorError(
                    f"the verify case {verifies}.hsc could not be saved: {error}"
                ) from error
            raise

    # -- the row (point 5) -----------------------------------------------------------------

    def _raw(
        self, x: Mapping[str, float], snapshot: gate.Snapshot, s: float
    ) -> dict[str, Any]:
        reader = _scaling_reader(snapshot.reader(), s)
        raw: dict[str, Any] = {
            group: {key: read_value(read, reader) for key, read in reads.items()}
            for group, reads in self._raw_reads.items()
        }
        component = self._inputs.product.component
        name = component.lower()
        raw["product"] = {
            f"{name}_mass_flow_kg_h": reader(self._product_read)[component]
            * self._product_mw,
            f"x_{name}": read_value(self._purity_read, reader),
        }
        beds = {
            v.hysys_handle.name: x[v.id] * s
            for v in self._variables.variables
            if self._kinds[v.id] == "bed_length"
        }
        if beds:
            raw["bed_volumes_m3"] = beds
        if self._utilities is not None:
            raw["utilities"] = dict(self._utilities)
        return raw

    def _row(
        self,
        request: Request,
        attempt: _Attempt,
        times: list[float],
        recovery: tuple[int, Any] | None = None,
    ) -> dict[str, Any]:
        record = attempt.record
        ok = record["status"] == "ok" and attempt.s is not None
        # A sizing failure keeps its solved reads (rule 4, sprint A-S2), and so do a row
        # read again after a gate failure on balance alone (K7) and a row that E1's
        # plausibility bound failed (amendment 47).
        kept = attempt.s is not None and (
            ok
            or record.get("failure_label") in (SIZING_FAILED, IMPLAUSIBLE_ENERGY)
            or attempt.balance_alone_read
        )
        row: dict[str, Any] = {
            "eval_id": self.ledger.next_eval_id(),
            "run_id": self.run_id,
            "base_case_id": self.base_case_id,
            "manifest_sha256": self.manifest_sha256,
            "origin": request.origin,
        }
        if request.is_check:
            row["verifies"] = request.verifies
        row["x"] = dict(request.x)
        row["gate"] = record
        row["recovery_rung"] = 0 if recovery is None else recovery[0]
        row["n_solves"] = len(times)
        row["solve_s"] = math.fsum(times) / len(times) if times else None
        row["acq_s"] = request.acq_s
        row["scale_factor"] = attempt.s if kept else None
        row["raw"] = attempt.raw if kept else None
        row["e2_breakdown"] = attempt.e2.get("e2_breakdown")
        row["metrics"] = attempt.e2.get("metrics")
        row["derived"] = attempt.e2.get("derived")
        row["tolerances"] = TOLERANCES[request.origin]
        row["settings_sha256"] = self.settings_sha256
        row["evaluator_inputs_sha256"] = self.inputs_sha256
        if request.origin == "drift_check":
            row["warm_start_noise"] = self._drift(row, request) if ok else True
        row["e2_flags"] = attempt.e2.get("e2_flags")
        row["recovery"] = None if recovery is None else recovery[1]
        if attempt.balance_alone_read:
            # K7, the ruling's condition 4: the scale factor, the raw reads and the metrics
            # come from a second read after a gate failure on balance alone
            row["balance_alone_second_read"] = True
        return row

    def _drift(self, row: dict[str, Any], request: Request) -> bool | None:
        subject = self.ledger.row(request.verifies)
        reference = reference_rows(self.ledger.rows, self.base_case_id)
        return drifted(row, subject, metric_ranges(reference))


def _check_voids(kinds: Mapping[str, str], given: Any) -> dict[str, Any]:
    if not isinstance(given, Mapping):
        raise EvaluatorError("bed_void_fractions is a mapping of variable id to value")
    needed = {vid for vid, k in kinds.items() if k == "bed_length"}
    if set(given) != needed:
        raise EvaluatorError(
            f"a void fraction is given exactly for {sorted(needed)}: missing "
            f"{sorted(needed - set(given))}, not needed {sorted(set(given) - needed)}"
        )
    return dict(given)


def _check_engine_output(out: Any) -> None:
    """The one place that checks what E2's engine returns (second task, point 1)."""
    if not isinstance(out, Mapping) or set(out) != set(ENGINE_KEYS):
        keys = sorted(out) if isinstance(out, Mapping) else type(out).__name__
        raise EvaluatorError(
            f"E2's engine returns exactly the keys {', '.join(ENGINE_KEYS)}, not {keys}"
        )
    if not isinstance(out["metrics"], Mapping) or not isinstance(
        out["e2_breakdown"], Mapping
    ):
        raise EvaluatorError("E2's metrics and e2_breakdown are mappings")
    try:
        json.dumps(out, allow_nan=False)
    except (TypeError, ValueError) as error:
        raise EvaluatorError(f"E2's engine returned no plain JSON: {error}") from error
