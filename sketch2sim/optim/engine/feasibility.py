"""Feasibility and violation of a ledger row, for E3 (point 9 of
``orch_decisions_m_optimizer.md``, 2026-11-28, auto mode, for Haochen's confirmation).

* **Feasible** is one definition for E1 and E3: E1's :func:`~sketch2sim.optim.evaluator.
  is_feasible` ("stage 1 ``ok`` and every slack at or above 0; a ``null`` slack is not
  feasible"), imported here and nowhere redefined.
* **Total violation** of a converged row is the sum of max(0, -scaled slack) over every
  entry of ``scaled_slacks``, the completion outlets included (they count in "the trust
  region's violation incumbent", ``constraints_outlet_brief.md``, point 5). It is +inf
  when any entry of ``slacks`` or ``scaled_slacks`` is ``null`` (:func:`is_null`, the one
  null test). A row that failed stage 1 has no violation (``None``) and is never a centre.
* Scaled slacks, because "Everything the engine decides on is dimensionless" (plan 7.1,
  "Scale discipline"); a scaled slack has its slack's sign (``slack_scale.value`` > 0).
"""

from __future__ import annotations

import math
import numbers
from collections.abc import Mapping
from typing import Any

from sketch2sim.optim.evaluator import is_feasible

__all__ = [
    "is_feasible",
    "is_null",
    "measured_scaled_slack",
    "scaled_slack",
    "total_violation",
]


def is_null(value: Any) -> bool:
    """The one null test of a slack: ``None``, a bool or anything that is not a finite
    real number counts as null."""
    if value is None or isinstance(value, bool) or not isinstance(value, numbers.Real):
        return True
    try:
        return not math.isfinite(float(value))
    except (OverflowError, ValueError):  # an int too large for a float
        return True


def _gate(row: Mapping[str, Any]) -> Mapping[str, Any] | None:
    gate = row.get("gate") if isinstance(row, Mapping) else None
    return gate if isinstance(gate, Mapping) else None


def total_violation(row: Mapping[str, Any]) -> float | None:
    """The total violation of a converged row (0 when feasible); ``None`` for a row whose
    stage 1 failed; +inf when a slack or a scaled slack is null, a map is missing, or the
    two maps do not name the same entries (a scaled slack that is absent is null)."""
    gate = _gate(row)
    if gate is None or gate.get("status") != "ok":
        return None
    slacks, scaled = gate.get("slacks"), gate.get("scaled_slacks")
    if not isinstance(slacks, Mapping) or not isinstance(scaled, Mapping):
        return math.inf
    if set(slacks) != set(scaled):
        return math.inf
    if any(is_null(v) for v in slacks.values()) or any(
        is_null(v) for v in scaled.values()
    ):
        return math.inf
    try:
        return math.fsum(max(0.0, -float(v)) for v in scaled.values())
    except OverflowError:  # finite entries whose sum exceeds a float
        return math.inf


def scaled_slack(row: Mapping[str, Any], entry_id: str) -> float | None:
    """One scaled slack of a converged row, or ``None`` when it is null or absent."""
    gate = _gate(row)
    if gate is None or gate.get("status") != "ok":
        return None
    scaled = gate.get("scaled_slacks")
    if not isinstance(scaled, Mapping) or entry_id not in scaled:
        return None
    value = scaled[entry_id]
    return None if is_null(value) else float(value)


def measured_scaled_slack(row: Mapping[str, Any], entry_id: str) -> float | None:
    """Read a stage-1-passing row's finite signed and scaled slack as a pair.

    The divisor is positive. A raw zero can only yield zero. A nonzero raw value
    keeps its sign, including when division underflows to signed zero. The caller
    retains the raw comparison for physical feasibility in that case.
    """
    value = scaled_slack(row, entry_id)
    if value is None:
        return None
    signed = row["gate"].get("slacks")
    if not isinstance(signed, Mapping) or is_null(raw := signed.get(entry_id)):
        return None
    if raw == 0:
        return value if value == 0 else None
    if math.copysign(1.0, raw) != math.copysign(1.0, value):
        return None
    return value
