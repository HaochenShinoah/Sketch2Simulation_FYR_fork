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
import hashlib
import json
import math
import numbers
import os
import re
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from sketch2sim.optim import gate
from sketch2sim.optim import metrics as metrics_module
from sketch2sim.optim.constraints import ConstraintError, Read, Reader, read_value
from sketch2sim.optim.hysys import HysysSession, SessionError, SessionTimeout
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
    "ORIGINS",
    "QUIESCENCE_POLL_S",
    "RAW_GROUPS",
    "RPC_GONE",
    "SEARCH_ORIGINS",
    "SETTINGS_READ",
    "SETTING_MEMBERS",
    "TOLERANCES",
    "VERIFIED_DIR",
    "WRITE_KINDS",
    "BudgetSpent",
    "Evaluation",
    "Evaluator",
    "EvaluatorError",
    "EvaluatorStop",
    "LadderContext",
    "LadderStep",
    "Ledger",
    "Request",
    "converged",
    "drifted",
    "evaluator_inputs_sha256",
    "is_feasible",
    "metric_ranges",
    "reference_rows",
    "scale_factor",
    "search_id",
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

EVALUATION_CODE_VERSION = "1"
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

SEARCH_ORIGINS: tuple[str, ...] = ("base", "screening", "init", "bayes")
CHECK_ORIGINS: tuple[str, ...] = ("verify", "eps_pair", "drift_check")
ORIGINS: tuple[str, ...] = SEARCH_ORIGINS + CHECK_ORIGINS
"""The values of ``origin``: search rows and check rows (B2; schemas section 7)."""

REFERENCE_ORIGINS: tuple[str, ...] = ("base", "screening", "init")
"""The origins of the drift check's row set: the base row and phases 0 and 1 (second task,
point 2)."""

REFERENCE_MIN_FEASIBLE = 10
"""A15: with fewer than this many feasible rows the converged rows are taken."""

CHECK_SUBJECTS: dict[str, tuple[str, ...]] = {
    "verify": SEARCH_ORIGINS,
    "eps_pair": REFERENCE_ORIGINS,
    "drift_check": ("base", "init", "bayes"),
}
"""The origins of the row a check row may check (point 2): a drift check's subject is a
row of origin ``base``, ``init`` or ``bayes`` (plan section 7.1, "Warm-start drift"), an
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

RAW_GROUPS: tuple[str, ...] = (
    "duties_kW",
    "power_kW",
    "bed_T_out_C",
    "reflux_ratio",
    "outlet_flows_kgmole_h",
)
"""The groups of ``raw`` filled from the caller's read plan (point 5); ``product``,
``bed_volumes_m3`` and ``utilities`` are E1's own. ``reflux_ratio`` waits for a member of
the scaling's table that reads it (R1.6; for session K)."""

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
has gone (P15:42, :44). When no deadline fired, it is a crash: the error exit (A9b; R3.1)."""

_HEX64 = re.compile(r"[0-9a-f]{64}")
_MEMBER = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


# -- errors ----------------------------------------------------------------------------------


class EvaluatorError(ValueError):
    """A request, an input or a ledger E1 refuses, or a step that cannot go on: in a run it
    is the error exit (A9b)."""


class EvaluatorStop(Exception):
    """A stop of the loop, not an error: the loop records the rule that ended it."""


class BudgetSpent(EvaluatorStop):
    """``solve_budget`` search rows are stored: the loop stops (A14a, B2; point 3)."""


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


def search_id(manifest_sha256: str, variables_json: Any, settings: Mapping) -> str:
    """The search identity (schemas section 12, A11b): the sha256 of the canonical JSON of
    the gated manifest's sha256, the sha256 of ``variables.json`` as answered (its numbers
    taken by value, so the dict and the parsed file give one id, R2.1), the settings
    identity (``settings_identity_sha256``) and :data:`EVALUATION_CODE_VERSION`."""
    if isinstance(variables_json, Mapping):  # one form for every spelling (V1.2)
        try:
            variables_json = parse_variables(variables_json)
        except VariablesError as error:
            raise EvaluatorError(f"variables.json does not parse: {error}") from error
    if isinstance(variables_json, VariablesFile):
        variables_json = variables_json.as_json()
    if not isinstance(manifest_sha256, str) or not _HEX64.fullmatch(manifest_sha256):
        raise EvaluatorError("manifest_sha256 must be 64 lowercase hex digits")
    if not isinstance(variables_json, Mapping) or not isinstance(settings, Mapping):
        raise EvaluatorError("variables.json and the settings are JSON objects")
    return _sha256(
        {
            "evaluation_code_version": EVALUATION_CODE_VERSION,
            "manifest_sha256": manifest_sha256,
            "settings_identity_sha256": settings_identity_sha256(dict(settings)),
            "variables_sha256": _sha256(_as_floats(dict(variables_json))),
        }
    )


def _set_rows(settings_set: Mapping[tuple[str, str, str], Any]) -> list[list[Any]]:
    return sorted(
        [word, name, member, value]
        for (word, name, member), value in settings_set.items()
    )


def evaluator_inputs_sha256(
    *,
    search_settings: Mapping[tuple[str, str, str], Any],
    reporting_settings: Mapping[tuple[str, str, str], Any],
    bed_areas_m2: Mapping[str, float],
    reference_flows_kgmole_h: Mapping[str, float],
    raw_reads: Mapping[str, Mapping[str, Read]] | None = None,
    utilities: Mapping[str, str] | None = None,
    gate_inputs: gate.GateInputs | None = None,
    bed_void_fractions: Mapping[str, float] | None = None,
    engine_version: str | None = None,
    ladder_version: str | None = None,
) -> str:
    """The sha256 of the constructor inputs that can change a row and lie outside the
    search identity (point 13; R2.3; second task, points 1 and 3): the two settings sets,
    the bed cross-sections, the reference flows, the raw read plan, the utilities, the
    gate's inputs, the void fractions and E2's engine version. Every row records it; a
    ledger whose rows hold another is refused."""
    return _sha256(
        {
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
                group: {
                    key: read.model_dump(mode="json") for key, read in reads.items()
                }
                for group, reads in (raw_reads or {}).items()
            },
            "reference_flows_kgmole_h": dict(reference_flows_kgmole_h),
            "reporting_settings": _set_rows(reporting_settings),
            "search_settings": _set_rows(search_settings),
            "utilities": None if utilities is None else dict(utilities),
        }
    )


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


def reference_rows(
    rows: Sequence[Mapping[str, Any]], base_case_id: str
) -> list[Mapping[str, Any]]:
    """The drift check's row set (A15): the stored rows of ``base_case_id`` of origin
    ``base``, ``screening`` or ``init`` whose ``eval_id`` is below that of the ledger's
    first ``bayes`` row (all of them while no ``bayes`` row exists); the feasible ones when
    at least :data:`REFERENCE_MIN_FEASIBLE` are feasible, else the converged ones."""
    bayes = [r["eval_id"] for r in rows if r.get("origin") == "bayes"]
    cut = min(bayes) if bayes else math.inf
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


# -- the ledger (point 4) ---------------------------------------------------------------------


def _refuse_constant(name: str) -> Any:
    raise ValueError(f"{name} is not a JSON number")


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
                row = json.loads(line.decode("utf-8"), parse_constant=_refuse_constant)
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

    def cut_tail(self) -> bytes:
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


def _check_raw_reads(raw_reads: Any) -> dict[str, dict[str, Read]]:
    if not isinstance(raw_reads, Mapping):
        raise EvaluatorError("the raw read plan is a mapping of groups")
    out: dict[str, dict[str, Read]] = {}
    for group, reads in raw_reads.items():
        if group not in RAW_GROUPS:
            raise EvaluatorError(
                f"raw group {group!r} is none of {', '.join(RAW_GROUPS)}"
            )
        if not isinstance(reads, Mapping):
            raise EvaluatorError(f"raw group {group}: a mapping of key to read")
        for key, read in reads.items():
            if not isinstance(read, Read):
                raise EvaluatorError(f"raw {group}.{key}: a constraints.Read")
            _check_member(read, f"raw {group}.{key}")
        if reads:  # a group with no read is left out (R1.4)
            out[group] = {
                _text(k, f"a key of raw {group}"): r for k, r in reads.items()
            }
    return out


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
        self._last: LadderStep | None = None
        self._steps: list[LadderStep] = []

    def _usable(self) -> Evaluator:
        evaluator = self._evaluator
        if self._closed:
            raise EvaluatorError("the ladder has returned: its context is spent")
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
        attempt = evaluator._run_point(point, "search", self._times, names)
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
    holds a lock on the search folder until :meth:`close` (or the end of a ``with``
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
        raw_reads: Mapping[str, Mapping[str, Read]] | None = None,
        utilities: Mapping[str, str] | None = None,
        metrics_engine: Callable[..., Mapping[str, Any]] | None = None,
        bed_void_fractions: Mapping[str, float] | None = None,
        ladder: Callable[[Any], Any] | None = None,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._lock: _Lock | None = None
        self._closed = False
        # point 14: readiness before any HYSYS call
        if not isinstance(variables, VariablesFile):
            raise EvaluatorError("variables must be a parsed VariablesFile")
        try:
            check_ready_for_search(variables)
        except VariablesError as error:
            raise EvaluatorError(
                f"variables.json is not ready for a search: {error}"
            ) from error
        problems = check_bounds(variables)
        if problems:
            raise EvaluatorError("; ".join(problems))
        if not isinstance(inputs, gate.GateInputs):
            raise EvaluatorError("inputs must be gate.GateInputs")
        # point 5: the settings are the frozen file, whose hash is its content's
        if not isinstance(settings, Mapping):
            raise EvaluatorError("settings must be the frozen settings_resolved.json")
        digest = settings.get("sha256")
        if not isinstance(digest, str) or digest != settings_sha256(dict(settings)):
            raise EvaluatorError(
                "the settings' sha256 is not the hash of their content: not the frozen "
                "settings_resolved.json"
            )
        self.run_id = _text(run_id, "run_id")
        self.base_case_id = _text(base_case_id, "base_case_id")
        if not isinstance(manifest_sha256, str) or not _HEX64.fullmatch(
            manifest_sha256
        ):
            raise EvaluatorError("manifest_sha256 must be 64 lowercase hex digits")
        self.manifest_sha256 = manifest_sha256
        self.settings_sha256 = digest
        self._settings = settings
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
        self._raw_reads = _check_raw_reads(raw_reads or {})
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
        self._engine = metrics_engine
        engine_version = None
        if metrics_engine is not None:  # second task, point 1 (c)
            if not callable(metrics_engine):
                raise EvaluatorError("metrics_engine must be callable")
            engine_version = getattr(metrics_engine, "version", None)
            if not isinstance(engine_version, str) or not engine_version.strip():
                raise EvaluatorError(
                    "metrics_engine must declare a version (a non-blank string)"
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
            ladder_version=ladder_version,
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
            for row in self.ledger.rows:  # point 13
                if row.get("evaluator_inputs_sha256") != self.inputs_sha256:
                    raise EvaluatorError(
                        f"ledger row {row.get('eval_id')} was solved under other "
                        "inputs (evaluator_inputs_sha256)"
                    )
            self.ledger.cut_tail()  # only once every check has passed (R1.5)
        except BaseException:
            self._lock.release()
            raise
        # point 12: a ledger that holds a drift starts cold
        self._cold = any(
            row.get("origin") == "drift_check" and row.get("warm_start_noise") is True
            for row in self.ledger.rows
        )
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
    def cold(self) -> bool:
        """Whether every point starts from a reopened ``base.hsc`` (point 12)."""
        return self._cold

    def cold_per_evaluation(self) -> None:
        """Switch to cold-per-evaluation for the rest of the run (one way; point 12)."""
        self._cold = True

    def close(self) -> None:
        """Release the ledger's lock (second task, point 4). Never closes the case and
        never ends HYSYS; safe to call twice."""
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
        subject = self.ledger.row(verifies)
        if subject is None:
            raise EvaluatorError(f"verifies {verifies!r}: no row has that eval_id")
        return Request(x=subject["x"], origin=origin, verifies=verifies)

    def evaluate(self, request: Request) -> Evaluation:
        """Look up, check the budget, solve and append one row (plan section 7.1)."""
        if self._closed:
            raise EvaluatorError("the Evaluator is closed")
        if not isinstance(request, Request):
            raise EvaluatorError("evaluate takes a Request")
        self._check_request(request)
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
        row = self._solve(request)
        return Evaluation(row=copy.deepcopy(self.ledger.append(row)), served=False)

    # -- the request's rules (point 2) ---------------------------------------------------

    def _check_request(self, request: Request) -> None:
        """Every refusal of point 2, in one place: nothing is written and HYSYS is not
        called when one applies."""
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
            for _ in range(2):  # B7: a timed-out point is retried once
                attempt = self._attempt(request, times)
                if not attempt.timed_out:
                    break
            if self._ladder_applies(request, attempt):
                attempt, recovery = self._run_ladder(request, attempt, times)
        except EvaluatorError:
            self._state = "dirty"  # an error exit in the middle of a point (R6.7)
            raise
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
            and attempt.record["failure_label"] not in ("timeout", "no_product")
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
        cure.e2 = self._run_engine(cure.raw)
        return cure, (rung, history)

    def _timed_out(
        self, record: dict[str, Any], caps: Mapping[str, Any] | None = None
    ) -> _Attempt:
        self._state = "dead" if self.session.app is None else "dirty"  # R2.4
        return _Attempt(record, True, caps=dict(caps or {}))

    def _attempt(self, request: Request, times: list[float]) -> _Attempt:
        try:
            self._prepare(fresh=request.is_check or self._cold)
        except SessionTimeout as error:
            return self._timed_out(
                self._failed_record(gate.SolveOutcome(error=error, step="write"))
            )
        self._started_fresh = self._state == "fresh"
        self._start_x = (
            self._base_x
            if self._started_fresh or self._warm_x is None
            else self._warm_x
        )
        attempt = self._run_point(request.x, TOLERANCES[request.origin], times)
        if attempt.timed_out or attempt.s is None:
            return attempt
        attempt.e2 = self._run_engine(attempt.raw)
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
    ) -> _Attempt:
        """One solve at x on the open case, and its gate: an attempt's core and a ladder
        step's whole. Scaled results that overflow leave no usable scale factor: the
        point is ``no_product`` (R5.6, the ported R5 tests)."""
        outcome, solve_s = self._solve_phase(x, tolerances, reset_columns)
        if solve_s is not None:
            times.append(solve_s)
        if outcome is not None:
            record = self._failed_record(outcome)
            if gate.is_timeout(outcome.error):
                return self._timed_out(record, self._reset_caps)  # V3.1
            return _Attempt(record, False, x=x, caps=dict(self._reset_caps))
        record, snapshot, s = self._gate()
        if record["failure_label"] == "timeout":
            return self._timed_out(record, self._reset_caps)
        read_error = record["hidden"]["com_error"]
        if read_error is not None and read_error.get("step") == "read":
            if read_error.get("hresult") in RPC_GONE:  # I1: a crash at the read
                raise SessionError(
                    "HYSYS stopped answering at the gate's read when no deadline "
                    f"fired: {read_error.get('message')}"
                )
        else:
            self.session.completed_solve()  # I1: only after a read that returned
        attempt = _Attempt(record, False, s=s, x=x, caps=dict(self._reset_caps))
        if snapshot is not None and s is not None:
            try:
                attempt.raw = self._raw(x, snapshot, s)
                _finite_tree(attempt.raw)
            except (ConstraintError, OverflowError):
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

    def _prepare(self, *, fresh: bool) -> None:
        """Restart a dead session, or reopen ``base.hsc`` after a failed row, for a check
        row, when cold, and when someone else restarted or reopened the case (points 10
        and 12; R6.1)."""
        if self.session.app is None:
            try:
                self.session.restart()  # its errors are the error exit (point 9)
                if self.session.case is None or self.session.case_path != self._base:
                    self._open()
                else:
                    with self.session.deadline(self._deadline_s("reopen")):
                        self._check_beds()
                    self._opened()
            except SessionTimeout as error:  # R3.7: a restart that cannot reopen
                raise SessionError(
                    f"base.hsc could not be reopened after a restart: {error}"
                ) from error
            return
        if (
            self.session.case is None
            or self.session.case is not self._case_seen
            or self.session.case_path != self._base
            or self._state in ("dirty", "dead")
            or (fresh and self._state != "fresh")
        ):
            self._open()

    def _open(self) -> None:
        try:
            with self.session.deadline(self._deadline_s("reopen")):
                self.session.open(self._base)
                self._check_beds()
        except SessionTimeout:
            raise
        except Exception as error:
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
            bed = self._lookup(handle.object, handle.name)
            where = f"{vid}: bed {handle.name!r}"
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
        try:
            self._deadline_at = self._clock() + self._deadline_s("solve")
            with self.session.deadline(self._deadline_s("solve")):
                self.session.hold()
                self._write_settings(tolerances)
                for vid, value in x.items():
                    self._write(self._candidates[vid], value)
                step = "solve"
                started = self._clock()
                released = True
                self.session.release()
                self._wait_flags()
                solve_s += self._clock() - started
                started = None
                self._confirm_quiescent()
                for name in reset_columns:  # a ladder's column rung (session L's note)
                    flowsheet = self._lookup("column_flowsheet", name)
                    started = self._clock()
                    flowsheet.Reset()
                    flowsheet.Run()
                    self._wait_flags()
                    solve_s += self._clock() - started
                    started = None
                    self._confirm_quiescent()
                    self._reset_caps[name] = flowsheet.MaximumIterations  # I3
                for column in self._inputs.columns:
                    if column.name in reset_columns:
                        continue
                    flowsheet = self._lookup("column_flowsheet", column.name)
                    if not _flag(flowsheet.CfsConverged, f"{column.name} CfsConverged"):
                        started = self._clock()
                        flowsheet.Run()
                        self._wait_flags()
                        solve_s += self._clock() - started
                        started = None
                        self._confirm_quiescent()
                self._solver = self.session.case.Solver  # for the gate (R6.8)
        except Exception as error:
            if not (gate.is_timeout(error) or gate.is_com_error(error)):
                raise
            if gate.is_com_error(error) and _is_rpc_gone(error):
                raise SessionError(  # a crash: the error exit (A9b; R3.1)
                    f"HYSYS stopped answering when no deadline fired: {error}"
                ) from error
            if not released:
                return gate.SolveOutcome(error=error, step=step), None
            if started is not None:
                end = self._clock()
                if gate.is_timeout(error):
                    end = min(end, self._deadline_at)
                solve_s += max(end - started, 0.0)
            return gate.SolveOutcome(error=error, step=step), solve_s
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
                setattr(self._lookup(word, name), member, value)
            except Exception as error:
                raise EvaluatorError(
                    f"the {needed} setting {word} {name!r} {member} = {value!r} was "
                    f"refused: {error}"
                ) from error
        self._case_settings = needed

    def _resolve(self, handle: Any) -> Any:
        """The handle's object over the lookup, with E1's two words (point 6)."""
        if handle.object == "column_spec":
            flowsheet = self._lookup("column_flowsheet", handle.name)
            return flowsheet.Specifications.Item(handle.spec)
        if handle.object == "tray_section":
            column, _, section = handle.name.rpartition("/")
            return self._lookup("column_flowsheet", column).Operations.Item(section)
        return self._lookup(handle.object, handle.name)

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
        if _flag(self.session.case.Solver.IsSolving, "IsSolving"):
            return True
        return any(
            _flag(
                self._lookup("column_flowsheet", column.name).SolvingStatus,
                f"{column.name} SolvingStatus",
            )
            for column in self._inputs.columns
        )

    def _wait_flags(self) -> None:
        """Poll until ``IsSolving`` and every column's ``SolvingStatus`` read False."""
        while self._busy():
            self._sleep(QUIESCENCE_POLL_S)
            self._check_deadline()

    def _snapshot_json(self) -> dict[str, Any]:
        return gate.read_snapshot(
            self._lookup, self.session.case.Solver, self._inputs, self._reads
        ).to_json()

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

    def _gate(self) -> tuple[dict[str, Any], gate.Snapshot | None, float | None]:
        """The gate with the scaling between its stages (points 1 and 8); the solver
        object was taken under the solve's deadline (R6.8)."""
        captured: dict[str, Any] = {}
        component = self._inputs.product.component

        def stage2_reader(snapshot: gate.Snapshot) -> Reader:
            flow = snapshot.find(self._product_read).value[component]
            s = scale_factor(self._target_kg_h, flow, self._product_mw)
            if s is None:
                raise _NoProduct(snapshot)
            captured.update(snapshot=snapshot, s=s)
            return _scaling_reader(snapshot.reader(), s)

        try:
            record = gate.run_gate(
                lookup=self._lookup,
                solver=self._solver,
                inputs=self._inputs,
                constraints=self._constraints,
                read_guard=lambda: self.session.deadline(self._deadline_s("read")),
                stage2_reader=stage2_reader,
            )
        except _NoProduct as stop:  # a flow below 0 passes stage 1: no scale factor
            stage1 = gate.classify(None, stop.snapshot, self._inputs)
            failed = gate.Stage1(
                status="failed", failure_label="no_product", hidden=stage1.hidden
            )
            return gate.gate_record(failed), None, None
        return record, captured.get("snapshot"), captured.get("s")

    def _run_engine(self, raw: dict[str, Any]) -> dict[str, Any]:
        """E2's engine on a point whose stage 1 passed, and ``derived`` from its result
        (second task, point 1); any error is the error exit, never a ``null``."""
        if self._engine is None:
            return {}
        try:
            out = self._engine(
                results=copy.deepcopy(raw),
                utilities=None if self._utilities is None else dict(self._utilities),
                settings=self._settings,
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
                self.session.save_as(folder / f"{verifies}.hsc")
        except SessionTimeout:
            raise
        except OSError as error:  # V1.3: a folder that cannot be made
            raise EvaluatorError(
                f"{folder} cannot hold the verify case: {error}"
            ) from error
        except Exception as error:
            if gate.is_com_error(error) and _is_rpc_gone(error):
                raise SessionError(
                    f"HYSYS stopped answering at the save when no deadline fired: {error}"
                ) from error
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
        row["scale_factor"] = attempt.s if ok else None
        row["raw"] = attempt.raw if ok else None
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
