"""The trust region for phase 3 and the scalar predecessor (plan 7.1, B4/A14b; point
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
  (:data:`ELIGIBLE_ORIGINS`: ``base``, ``init``, ``backbone``, ``densify``; B3). Centre: the feasible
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
from fractions import Fraction
from typing import Any, Literal

import numpy as np

from sketch2sim.optim.engine.feasibility import (
    is_feasible,
    is_null,
    measured_scaled_slack,
    total_violation,
)
from sketch2sim.optim.engine.hypervolume import (
    exact_hypervolume_contributions,
    hypervolume,
    hypervolume_1d,
    raises_hypervolume,
)
from sketch2sim.optim.engine.reference import (
    Frame,
    ReferencePoint,
    minimized,
    objective_value,
)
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
    "DensifyGeometry",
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

ELIGIBLE_ORIGINS: tuple[str, ...] = ("base", "init", "backbone", "densify")
"""The origins that can supply centres (B3). The scalar predecessor also uses them for B4/A14a."""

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
    """B4 state over a supplied population, with its feasibility, hypervolume and least
    total violation (positive infinity if no measured violation is available)."""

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


@dataclass(frozen=True)
class _GeometryRow:
    row: Mapping[str, Any]
    point: tuple[float, ...]
    violation: float | None
    feasible: bool


class DensifyGeometry:
    """Phase-3 geometry for a single base in one frozen, lower-is-better frame.

    Pass the chosen contribution population to `centre` and the chosen B4/A14a
    population to `incumbent`. Both arguments contain ledger rows before filtering for
    feasibility. Neither method chooses which eligible search origins the caller includes.
    Production supplies its complete frozen required_slacks, including outlet slacks.
    """

    def __init__(
        self,
        base_case_id: str,
        objectives: Sequence[ObjectiveSpec],
        frame: Frame | None,
        reference: ReferencePoint | None,
        *,
        required_slacks: Sequence[str] | None = None,
    ) -> None:
        if not isinstance(base_case_id, str) or not base_case_id.strip():
            raise TrustRegionError("phase 3 needs a nonempty base-case ID")
        self._base_case_id = base_case_id
        if isinstance(required_slacks, (str, bytes)):
            raise TrustRegionError("required slacks must be a sequence of nonempty IDs")
        slack_ids = tuple(() if required_slacks is None else required_slacks)
        if any(not isinstance(name, str) or not name.strip() for name in slack_ids):
            raise TrustRegionError("required slack IDs must be nonempty strings")
        self._required_slacks = frozenset(slack_ids)
        if len(self._required_slacks) != len(slack_ids):
            raise TrustRegionError("required slack IDs must be distinct")
        self._objectives = tuple(objectives)
        ids = [o.id for o in self._objectives]
        if len(ids) < 2 or len(set(ids)) != len(ids):
            raise TrustRegionError("phase 3 needs at least two distinct objectives")
        if (frame is None) != (reference is None):
            raise TrustRegionError(
                "a frozen frame and its reference must be supplied together"
            )
        self._frame = None
        self._reference = None
        if frame is not None and reference is not None:
            ideal = {}
            nadir = {}
            ref_values = []
            for obj in self._objectives:
                lo = frame.ideal.get(obj.id)
                hi = frame.nadir.get(obj.id)
                ref = reference.values.get(obj.id)
                if any(is_null(v) for v in (lo, hi, ref)):
                    raise TrustRegionError(
                        f"{obj.id}: incomplete frozen frame or reference"
                    )
                span = minimized(hi, obj) - minimized(lo, obj)
                if (
                    not math.isfinite(span)
                    or span < 0
                    or (obj.id in frame.flat and span != 0)
                ):
                    raise TrustRegionError(
                        f"{obj.id}: invalid frozen ideal-nadir range"
                    )
                ideal[obj.id], nadir[obj.id] = float(lo), float(hi)
                ref_values.append(float(ref))
            self._frame = Frame(
                ideal, nadir, frame.rule, frame.n_rows, tuple(frame.flat)
            )
            self._reference = self._normalize(ref_values)

    def _normalize(self, values: Sequence[float]) -> tuple[float, ...]:
        if self._frame is None:
            raise TrustRegionError(
                "a converged phase-3 observation needs the frozen frame and reference"
            )
        point = tuple(
            self._frame.normalize(v, obj)
            for v, obj in zip(values, self._objectives, strict=True)
        )
        if not all(math.isfinite(x) for x in point):
            raise TrustRegionError(
                "phase-3 normalization produced a nonfinite coordinate"
            )
        return point

    def _measure(self, population: Sequence[Mapping[str, Any]]) -> list[_GeometryRow]:
        seen_ids = set()
        measurements = []
        for row in search_rows(population, self._base_case_id):
            eval_id = row.get("eval_id")
            if (
                isinstance(eval_id, bool)
                or not isinstance(eval_id, int)
                or eval_id in seen_ids
            ):
                raise TrustRegionError(
                    f"invalid or repeated phase-3 evaluation ID {eval_id!r}"
                )
            seen_ids.add(eval_id)
            if not converged(row):
                continue
            values = []
            for obj in self._objectives:
                value = objective_value(row, obj.id)
                if value is None:
                    raise TrustRegionError(
                        f"converged row {eval_id} lacks finite objective {obj.id}"
                    )
                values.append(value)
            raw_slacks = row["gate"].get("slacks")
            if (
                not isinstance(raw_slacks, Mapping)
                or not self._required_slacks.issubset(raw_slacks)
                or any(measured_scaled_slack(row, name) is None for name in raw_slacks)
            ):
                violation = math.inf
            else:
                # Includes every recorded optional outcome and detects unpaired keys.
                violation = total_violation(row)
            measurements.append(
                _GeometryRow(
                    row,
                    self._normalize(values),
                    violation,
                    is_feasible(row) and violation == 0,
                )
            )
        return measurements

    def incumbent(self, measured_rows: Sequence[Mapping[str, Any]]) -> Incumbent:
        """Measured B4/A14a state over the caller's current-base population."""
        observations = self._measure(measured_rows)
        points = [item.point for item in observations if item.feasible]
        hv = hypervolume(points, self._reference) if points else 0.0
        least = min(
            (item.violation for item in observations if item.violation is not None),
            default=math.inf,
        )
        return Incumbent(bool(points), hv, least)

    def centre(
        self, contribution_rows: Sequence[Mapping[str, Any]]
    ) -> Mapping[str, Any] | None:
        """Select a measured centre by exclusive loss, normalized sum and evaluation ID.

        All feasible members of the supplied population affect contribution. The selected
        row must also have a centre-eligible origin. If no such row is feasible, return
        the least-violating converged candidate. There is no measured centre if none
        converged.
        """
        observations = self._measure(contribution_rows)
        candidates = [
            item for item in observations if item.row["origin"] in ELIGIBLE_ORIGINS
        ]
        if not candidates:
            return None

        def ties(item: _GeometryRow) -> tuple[Fraction, int]:
            # Even a finite, rounded sum can conceal a one-ULP dominance difference.
            return sum(map(Fraction, item.point), Fraction()), item.row["eval_id"]

        if any(item.feasible for item in candidates):
            feasible = [item for item in observations if item.feasible]
            losses = exact_hypervolume_contributions(
                [item.point for item in feasible], self._reference
            )
            eligible = (
                (item, loss)
                for item, loss in zip(feasible, losses, strict=True)
                if item.row["origin"] in ELIGIBLE_ORIGINS
            )
            item, _ = min(eligible, key=lambda pair: (-pair[1], *ties(pair[0])))
            return item.row
        return min(candidates, key=lambda item: (item.violation, *ties(item))).row

    @staticmethod
    def success(before: Incumbent, after: Incumbent, *, served: bool) -> bool:
        """B4 for one proposal, using the same explicit population before and after it."""
        if not isinstance(served, bool):
            raise TrustRegionError("served must be a Boolean")
        if served:
            return False
        if before.any_feasible:
            return after.any_feasible and raises_hypervolume(
                before.hypervolume, after.hypervolume
            )
        return after.any_feasible or after.least_violation < before.least_violation
