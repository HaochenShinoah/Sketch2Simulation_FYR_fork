"""The reference point and the ideal-nadir frame of a search (point 13 of
``orch_decisions_m_optimizer.md``, 2026-11-28, auto mode, for Haochen's confirmation).

* **The point** is A15's rule over E1's :func:`~sketch2sim.optim.evaluator.reference_rows`
  (the rows of origin ``base``, ``screening`` and ``init`` before the first backbone
  or densification row; the feasible ones when at least 10 are feasible, else the converged ones): per
  objective, the worst value plus :data:`REFERENCE_MARGIN` x the range (max - min over the
  same rows), "an additive margin, because OpEx can be negative" (plan 7.2). It is frozen
  when phase 1 ends and each search (each seed) uses its own point in the loop.
* **The frame** is the ideal and the nadir over the same rows of phases 0 and 1 and the
  base row, from the converged rows when fewer than :data:`FRAME_MIN_FEASIBLE` are
  feasible (B5, as plan 9.6 keeps it), fixed when phase 2 starts. An objective whose range
  is 0 is not normalized (divisor 1), which the frame records.
* **No converged row when phase 1 ends**: no point and no frame; the first converged row
  of phase 2 sets both by these rules (:func:`from_rows` over that one row), and they are
  frozen from then on.

Values are in each objective's own unit; :func:`minimized` turns a ``max`` objective
into the minimization convention the rules use. numpy-free; the standard library only.
"""

from __future__ import annotations

import math
import numbers
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from sketch2sim.optim.engine.feasibility import measured_scaled_slack
from sketch2sim.optim.engine.space import ObjectiveSpec
from sketch2sim.optim.evaluator import (
    REFERENCE_ORIGINS,
    converged,
    is_feasible,
    reference_cutoff,
    reference_rows,
)

__all__ = [
    "A15_MIN_FEASIBLE",
    "FRAME_MIN_FEASIBLE",
    "REFERENCE_MARGIN",
    "Frame",
    "ReferencePoint",
    "frame_from_rows",
    "from_rows",
    "measured_feasible",
    "minimized",
    "objective_value",
    "reference_from_rows",
    "search_reference",
]

REFERENCE_MARGIN = 0.1
"""A15: the worst value "plus 10 % of the range" (plan 7.2; schemas section 3)."""

A15_MIN_FEASIBLE = 10
"""A15: with fewer than 10 feasible rows the converged rows set the point; the same
number as E1's ``REFERENCE_MIN_FEASIBLE``, which :func:`reference_rows` applies (a test
checks that the two agree)."""

FRAME_MIN_FEASIBLE = 2
"""B5, kept by decision 14: with fewer than two feasible rows the ideal and the nadir
come from the converged rows."""


def objective_value(row: Mapping[str, Any], objective_id: str) -> float | None:
    """A row's value of one objective from its ``metrics`` block, or ``None``."""
    metrics = row.get("metrics") if isinstance(row, Mapping) else None
    if not isinstance(metrics, Mapping):
        return None
    value = metrics.get(objective_id)
    if value is None or isinstance(value, bool) or not isinstance(value, numbers.Real):
        return None
    try:
        value = float(value)
    except (OverflowError, ValueError):  # an int too large for a float
        return None
    return value if math.isfinite(value) else None


def minimized(value: float, objective: ObjectiveSpec) -> float:
    """The value in the minimization convention: negated for a ``max`` objective."""
    return -value if objective.direction == "max" else value


@dataclass(frozen=True)
class ReferencePoint:
    """A15's point, per objective in the objective's own unit, with the rule that set it
    (``feasible``, ``converged`` or ``first converged row``) and its row count."""

    values: Mapping[str, float]
    rule: str
    n_rows: int

    def as_json(self) -> dict[str, Any]:
        return {"values": dict(self.values), "rule": self.rule, "n_rows": self.n_rows}


@dataclass(frozen=True)
class Frame:
    """The ideal and the nadir per objective, in its own unit; ``flat`` names the
    objectives whose range is 0 and which are therefore not normalized."""

    ideal: Mapping[str, float]
    nadir: Mapping[str, float]
    rule: str
    n_rows: int
    flat: tuple[str, ...] = ()

    def normalize(self, value: float, objective: ObjectiveSpec) -> float:
        """0 at the ideal, 1 at the nadir, lower is better, for either direction; an
        objective with a flat range is shifted only (divisor 1)."""
        ideal = minimized(self.ideal[objective.id], objective)
        nadir = minimized(self.nadir[objective.id], objective)
        span = nadir - ideal
        if objective.id in self.flat or span == 0:
            span = 1.0
        return (minimized(value, objective) - ideal) / span

    def as_json(self) -> dict[str, Any]:
        return {
            "ideal": dict(self.ideal),
            "nadir": dict(self.nadir),
            "rule": self.rule,
            "n_rows": self.n_rows,
            "flat": list(self.flat),
        }


def _values(
    rows: Sequence[Mapping[str, Any]], objective: ObjectiveSpec
) -> list[float] | None:
    values = [objective_value(r, objective.id) for r in rows]
    found = [minimized(v, objective) for v in values if v is not None]
    return found or None


def reference_from_rows(
    rows: Sequence[Mapping[str, Any]],
    objectives: Sequence[ObjectiveSpec],
    rule: str,
) -> ReferencePoint | None:
    """A15's arithmetic over given rows: per objective the worst value plus the margin
    times the range; ``None`` when an objective has no value on any of them."""
    point: dict[str, float] = {}
    for objective in objectives:
        found = _values(rows, objective)
        if found is None:
            return None
        worst, best = max(found), min(found)
        value = worst + REFERENCE_MARGIN * (worst - best)
        point[objective.id] = minimized(
            value, objective
        )  # back to the objective's sign
    return ReferencePoint(point, rule, len(rows))


def frame_from_rows(
    rows: Sequence[Mapping[str, Any]],
    objectives: Sequence[ObjectiveSpec],
    rule: str,
) -> Frame | None:
    """The ideal and the nadir over given rows; ``None`` when an objective has no
    value on any of them."""
    ideal: dict[str, float] = {}
    nadir: dict[str, float] = {}
    flat = []
    for objective in objectives:
        found = _values(rows, objective)
        if found is None:
            return None
        best, worst = min(found), max(found)
        ideal[objective.id] = minimized(best, objective)
        nadir[objective.id] = minimized(worst, objective)
        if worst == best:
            flat.append(objective.id)
    return Frame(ideal, nadir, rule, len(rows), tuple(flat))


def measured_feasible(row: Mapping[str, Any], required: Sequence[str]) -> bool:
    """A passing E1 gate with a measured nonnegative pair for every required outcome."""
    gate = row["gate"]
    raw, scaled = gate.get("slacks"), gate.get("scaled_slacks")
    return (
        is_feasible(row)
        and isinstance(raw, Mapping)
        and isinstance(scaled, Mapping)
        and raw.keys() == scaled.keys()
        and set(required) <= raw.keys()
        and all(measured_scaled_slack(row, key) is not None for key in raw)
    )


def search_reference(
    rows: Sequence[Mapping[str, Any]],
    base_case_id: str,
    objectives: Sequence[ObjectiveSpec],
    *,
    required_slacks: Sequence[str] | None = None,
) -> tuple[ReferencePoint | None, Frame | None]:
    """Freeze A15 and B5 on complete objective vectors from the returned design.

    A declared constraint set uses signed, measured raw/scaled pairs. The
    historical standalone call keeps E1's original reference-row semantics.
    """
    if required_slacks is None:
        pool = reference_rows(rows, base_case_id)
        feasible = [r for r in pool if is_feasible(r)]
    else:
        cutoff = reference_cutoff(rows)
        pool = [
            r
            for r in rows
            if r.get("base_case_id") == base_case_id
            and r.get("origin") in REFERENCE_ORIGINS
            and r["eval_id"] < cutoff
            and converged(r)
            and all(objective_value(r, obj.id) is not None for obj in objectives)
        ]
        feasible = [r for r in pool if measured_feasible(r, required_slacks)]
    if not pool:
        return None, None
    if len(feasible) >= A15_MIN_FEASIBLE:
        pool, point_rule = feasible, "feasible"
    else:
        point_rule = "converged"
    if len(feasible) >= FRAME_MIN_FEASIBLE:
        frame_rows, frame_rule = feasible, "feasible"
    else:
        frame_rows, frame_rule = pool, "converged"
    return (
        reference_from_rows(pool, objectives, point_rule),
        frame_from_rows(frame_rows, objectives, frame_rule),
    )


def from_rows(
    row: Mapping[str, Any], objectives: Sequence[ObjectiveSpec]
) -> tuple[ReferencePoint | None, Frame | None]:
    """The point and the frame set by the first converged row of phase 2, by the same
    rules over that one row (a range of 0: no margin, no normalization)."""
    rule = "first converged row"
    return (
        reference_from_rows([row], objectives, rule),
        frame_from_rows([row], objectives, rule),
    )
