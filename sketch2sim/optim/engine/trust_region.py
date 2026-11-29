"""The trust region of phase 2 (plan section 5, row E3; plan 9.4, rows B4 and A14b; point
10 of ``orch_decisions_m_optimizer.md``, 2026-11-28, auto mode, for Haochen's
confirmation).

Decided and built here:

* **Counters** (B4): "success tolerance 3 and failure tolerance max(4, d) are TuRBO's
  published constants and stay in code"; the failures are consecutive (A14b: "each
  after max(4, d) consecutive failures at q = 1"), so a success sets the failure count to
  zero and a failure the success count, as TuRBO's own code does.
* **Lengths**, on the unit cube of the kept variables: the length starts at
  :data:`INITIAL_LENGTH` (0.8) and is halved after max(4, d) consecutive failures; a
  halving below :data:`MIN_LENGTH` (0.5^7) is a collapse (A14b: "seven halvings from 0.8
  to below 0.5^7"). It is doubled (:data:`EXPANSION_FACTOR`) after 3 consecutive
  successes, up to :data:`MAX_LENGTH` (1.6): TuRBO's values (Eriksson et al. 2019,
  Appendix D), not the plan's. d is the kept count.
* **A collapse**: "the length returns to its initial value and the counters to zero, the
  centre is chosen again ... and the models keep every row" (A14b); a collapse during
  which no new row was written ends the loop (B4). A served proposal is a failure (B4).
* **The box** is TuRBO-1's: centred on the centre, side L x w_i with w_i = lambda_i /
  (prod lambda_j)^(1/d) from the objective GP's ARD lengthscales over the kept variables
  (geometric mean 1, so the volume stays L^d), clipped to the unit cube.
* **The centre and B4's success** are read on the 1-D hypervolume of the eligible rows
  (:data:`ELIGIBLE_ORIGINS`: ``base``, ``init``, ``bayes``; B3). Centre: the feasible
  eligible row with the lowest objective; with none feasible, the converged one with the
  least total violation, ties by the objective (SCBO's rule); with none converged, the
  base row. Success: the first feasible eligible row, a feasible row that raises the
  eligible rows' hypervolume by more than a relative 1e-3 or from zero, or, while none is
  feasible, a row that lowers their least total violation. A14a's plateau reads the same
  hypervolume (:func:`incumbent`).
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Literal

import numpy as np

from sketch2sim.optim.engine.feasibility import is_feasible, total_violation
from sketch2sim.optim.engine.hypervolume import hypervolume_1d, raises_hypervolume
from sketch2sim.optim.engine.reference import minimized, objective_value
from sketch2sim.optim.engine.rows import converged, search_rows
from sketch2sim.optim.engine.space import ObjectiveSpec

__all__ = [
    "ELIGIBLE_ORIGINS",
    "EXPANSION_FACTOR",
    "INITIAL_LENGTH",
    "MAX_LENGTH",
    "MIN_LENGTH",
    "SHRINK_FACTOR",
    "SUCCESS_TOLERANCE",
    "Counters",
    "Incumbent",
    "TrustRegion",
    "TrustRegionError",
    "box",
    "choose_centre",
    "eligible_rows",
    "failure_tolerance",
    "incumbent",
    "is_success",
]

SUCCESS_TOLERANCE = 3
"""TuRBO's success tolerance (B4): this many consecutive successes expand the region."""

_FAILURE_TOLERANCE_FLOOR = 4
"""The 4 of TuRBO's failure tolerance max(4, d) (B4)."""

INITIAL_LENGTH = 0.8
"""The initial length (A14b's arithmetic; TuRBO, Appendix D)."""

MIN_LENGTH = 0.5**7
"""A halving below this length is a collapse (A14b's arithmetic; TuRBO, Appendix D)."""

MAX_LENGTH = 1.6
"""The largest length (TuRBO, Appendix D; not in the plan)."""

EXPANSION_FACTOR = 2.0
"""The factor of an expansion (TuRBO; not in the plan)."""

SHRINK_FACTOR = 0.5
"""The factor of a shrink, the halving (A14b)."""

ELIGIBLE_ORIGINS: tuple[str, ...] = ("base", "init", "bayes")
"""The origins of the rows that may be centres, and whose hypervolume B4 and A14a read
(B3; point 10)."""

Event = Literal["expand", "shrink", "collapse", "stop"]


class TrustRegionError(ValueError):
    """A dimension, an outcome or a box the trust region refuses."""


def failure_tolerance(d: int) -> int:
    """TuRBO's failure tolerance at q = 1: max(4, d) (B4)."""
    if isinstance(d, bool) or not isinstance(d, int) or d < 1:
        raise TrustRegionError(f"d must be an integer of at least 1, not {d!r}")
    return max(_FAILURE_TOLERANCE_FLOOR, d)


@dataclass
class Counters:
    """The consecutive successes and failures of one trust region of dimension ``d``."""

    d: int
    successes: int = 0
    failures: int = 0

    def __post_init__(self) -> None:
        failure_tolerance(self.d)  # checks d

    @property
    def failure_tolerance(self) -> int:
        return failure_tolerance(self.d)

    def record(self, success: bool) -> Literal["expand", "shrink"] | None:
        """Count one row's outcome; return ``"expand"`` when the successes reach
        :data:`SUCCESS_TOLERANCE` and ``"shrink"`` when the failures reach max(4, d),
        and set that count to zero."""
        if not isinstance(success, bool):
            raise TrustRegionError(f"an outcome is True or False, not {success!r}")
        if success:
            self.successes += 1
            self.failures = 0
            if self.successes >= SUCCESS_TOLERANCE:
                self.successes = 0
                return "expand"
            return None
        self.failures += 1
        self.successes = 0
        if self.failures >= self.failure_tolerance:
            self.failures = 0
            return "shrink"
        return None

    def reset(self) -> None:
        """A collapse: "the counters [return] to zero" (A14b)."""
        self.successes = 0
        self.failures = 0


@dataclass
class TrustRegion:
    """The length and the counters of the one trust region, and its collapses."""

    d: int
    length: float = INITIAL_LENGTH
    collapses: int = 0
    new_rows: int = 0
    counters: Counters = field(init=False)

    def __post_init__(self) -> None:
        self.counters = Counters(self.d)

    def record(self, success: bool, served: bool) -> Event | None:
        """Count one proposal's outcome (a served one is a failure, B4) and return what
        the region did: ``expand``, ``shrink``, ``collapse``, or ``stop`` for a collapse
        during which no new row was written."""
        if not isinstance(served, bool):
            raise TrustRegionError(f"served is True or False, not {served!r}")
        if not isinstance(success, bool):
            raise TrustRegionError(f"an outcome is True or False, not {success!r}")
        if not served:
            self.new_rows += 1
        event = self.counters.record(success and not served)
        if event == "expand":
            self.length = min(self.length * EXPANSION_FACTOR, MAX_LENGTH)
            return "expand"
        if event == "shrink":
            self.length *= SHRINK_FACTOR
            if self.length < MIN_LENGTH:
                no_new_row = self.new_rows == 0
                self.length = INITIAL_LENGTH
                self.counters.reset()
                self.collapses += 1
                self.new_rows = 0
                return "stop" if no_new_row else "collapse"
            return "shrink"
        return None


def box(
    centre: Sequence[float],
    length: float,
    lengthscales: Sequence[float] | None = None,
) -> tuple[np.ndarray, np.ndarray]:
    """TuRBO-1's box around ``centre`` (unit coordinates of the kept variables): side
    ``length`` x w_i, w_i the lengthscales over their geometric mean, clipped to [0, 1]."""
    c = np.asarray(centre, dtype=float)
    if c.ndim != 1 or c.size == 0 or not np.all(np.isfinite(c)):
        raise TrustRegionError(
            "the centre must be a non-empty vector of finite numbers"
        )
    if isinstance(length, bool) or not isinstance(length, (int, float)):
        raise TrustRegionError(f"the length must be a number, not {length!r}")
    if not (math.isfinite(length) and length > 0):
        raise TrustRegionError(f"the length must be above 0, not {length!r}")
    if lengthscales is None:
        weights = np.ones_like(c)
    else:
        lam = np.asarray(lengthscales, dtype=float)
        if lam.shape != c.shape or not np.all(np.isfinite(lam)) or np.any(lam <= 0):
            raise TrustRegionError(
                "lengthscales must be finite, above 0, one per input"
            )
        weights = lam / np.exp(np.mean(np.log(lam)))
    half = length * weights / 2.0
    return np.clip(c - half, 0.0, 1.0), np.clip(c + half, 0.0, 1.0)


def eligible_rows(
    rows: Sequence[Mapping[str, Any]], base_case_id: str
) -> list[Mapping[str, Any]]:
    """The search rows of the base case that may be centres (:data:`ELIGIBLE_ORIGINS`)."""
    return search_rows(rows, base_case_id, ELIGIBLE_ORIGINS)


def _rank(row: Mapping[str, Any], objective: ObjectiveSpec) -> float:
    value = objective_value(row, objective.id)
    return math.inf if value is None else minimized(value, objective)


def choose_centre(
    eligible: Sequence[Mapping[str, Any]], objective: ObjectiveSpec
) -> Mapping[str, Any] | None:
    """The centre among eligible rows (point 10): the feasible one with the lowest
    objective; else the converged one with the least total violation, ties by the
    objective; else the base row. Remaining ties go to the earlier ``eval_id``."""
    feasible = [r for r in eligible if is_feasible(r)]
    if feasible:
        return min(feasible, key=lambda r: (_rank(r, objective), r["eval_id"]))
    done = [r for r in eligible if converged(r)]
    if done:
        return min(
            done,
            key=lambda r: (total_violation(r), _rank(r, objective), r["eval_id"]),
        )
    base = [r for r in eligible if r.get("origin") == "base"]
    return min(base, key=lambda r: r["eval_id"]) if base else None


@dataclass(frozen=True)
class Incumbent:
    """What B4 compares a new row with: whether an eligible row is feasible, the eligible
    rows' 1-D hypervolume against the reference value, and their least total violation
    (+inf when no eligible row converged)."""

    any_feasible: bool
    hypervolume: float
    least_violation: float


def incumbent(
    eligible: Sequence[Mapping[str, Any]],
    objective: ObjectiveSpec,
    reference: float | None,
) -> Incumbent:
    """The incumbent of eligible rows; the hypervolume is 0 while no reference value
    exists (point 13: no converged row when phase 1 ended)."""
    feasible = [r for r in eligible if is_feasible(r)]
    values = [
        minimized(v, objective)
        for v in (objective_value(r, objective.id) for r in feasible)
        if v is not None
    ]
    hv = (
        0.0
        if reference is None
        else hypervolume_1d(values, minimized(reference, objective))
    )
    violations = [total_violation(r) for r in eligible if converged(r)]
    least = min((v for v in violations if v is not None), default=math.inf)
    return Incumbent(bool(feasible), hv, least)


def is_success(
    before: Incumbent,
    row: Mapping[str, Any],
    objective: ObjectiveSpec,
    reference: float | None,
) -> bool:
    """B4 read on the eligible rows (point 10) for a new eligible row (not served)."""
    if not converged(row):
        return False
    if is_feasible(row):
        if not before.any_feasible:
            return True  # the first feasible eligible row
        value = objective_value(row, objective.id)
        if reference is None or value is None:
            return False
        after = max(
            before.hypervolume,
            hypervolume_1d(
                [minimized(value, objective)], minimized(reference, objective)
            ),
        )
        return raises_hypervolume(before.hypervolume, after)
    if before.any_feasible:
        return False
    violation = total_violation(row)
    return violation is not None and violation < before.least_violation
