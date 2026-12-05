"""Decision 17 phase 2, on E1's sequential request/lookup port.

Only rows returned to this entry of phases 0–2 enter the frames, warm starts and
front. The stored ledger checks the prefix identity and numbers drift checkpoints.
COBYQA works in kept, normalized variables. Its constraint callbacks share the
objective's E1 row, including null measurements and terminal stage-1 failures.
See decision 17 (plan §7.1), schemas §5 and orch_decisions_X10_backbone.md.
"""

from __future__ import annotations

import copy
import hashlib
import math
import sys
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from fractions import Fraction
from functools import cache
from itertools import combinations
from pathlib import Path
from typing import Any

import numpy as np

from sketch2sim.optim.engine.config import OptimizerSettings, require_process_objectives
from sketch2sim.optim.engine.feasibility import (
    is_feasible,
    measured_scaled_slack,
    total_violation,
)
from sketch2sim.optim.engine.reference import (
    FRAME_MIN_FEASIBLE,
    Frame,
    frame_from_rows,
    objective_value,
)
from sketch2sim.optim.engine.rows import converged, failure_label
from sketch2sim.optim.engine.space import ObjectiveSpec, Space
from sketch2sim.optim.engine.trust_region import ELIGIBLE_ORIGINS, eligible_rows
from sketch2sim.optim.evaluator import (
    OPTIMIZATION_ORIGINS,
    SEARCH_ORIGINS,
    BudgetSpent,
    Evaluation,
    Request,
)

Row = Mapping[str, Any]
Objectives = Sequence[ObjectiveSpec]
Evaluate = Callable[[Request], Evaluation]
Rows = Callable[[], Sequence[Row]]
VehicleConstraintWitness = Callable[[dict[str, Any]], None]
VEHICLE_CONSTRAINT_POLICY = "vehicle-constraint-vector-v1"


@dataclass(frozen=True)
class RunPoint:
    """A returned E1 row with physical feasibility and feasibility for this run's caps."""

    row: Row
    physical_feasible: bool
    subproblem_feasible: bool
    measurements_complete: bool


@dataclass(frozen=True)
class DriftCheck:
    """The E1 evidence for one persisted search-row checkpoint (checks are free)."""

    checkpoint_eval_id: int
    ordinal: int
    subject_eval_id: int | None
    check_eval_id: int | None
    evidence: str


@dataclass(frozen=True)
class NumericalIdentity:
    """The solver reread could not be associated with one measured objective request."""

    context: str
    coordinates: tuple[float, ...]
    candidate_eval_ids: tuple[int, ...]
    reason: str


class _UnknownPoint(Exception):
    def __init__(
        self, diagnostic: NumericalIdentity, bounded_keys: tuple[bytes, ...] = ()
    ) -> None:
        super().__init__(diagnostic.reason)
        self.diagnostic = diagnostic
        self.bounded_keys = bounded_keys


def _key(point: np.ndarray) -> bytes:
    # Include every bit of each normalized binary64 coordinate, including signed zero.
    return np.asarray(point, dtype=np.float64).tobytes()


@dataclass
class BackboneRun:
    """One in-memory outcome. A native solution can be infeasible or precede a failure."""

    name: str
    caps: dict[str, float]
    allowance: int
    requested_radii: tuple[float, float]
    effective_radii: tuple[float, float]
    reason: str = ""
    selected_start: Row | None = None
    start_unit: tuple[float, ...] | None = None
    first_unit: tuple[float, ...] | None = None
    first_x: dict[str, float] | None = None
    first_evaluation: Evaluation | None = None
    objective_calls: int = 0
    new_rows: int = 0
    served_calls: int = 0
    solver_status: int | None = None
    solver_success: bool | None = None
    solver_maxcv: float | None = None
    solver_message: str | None = None
    numerical_identity: NumericalIdentity | None = None
    solver_solution: RunPoint | None = None
    best: RunPoint | None = None
    least_maxcv: tuple[float, int] | None = None
    failure_row: Row | None = None
    failure_label: str | None = None
    drift: list[DriftCheck] = field(default_factory=list)
    skipped_start_eval_ids: list[int] = field(default_factory=list)

    @property
    def completed(self) -> bool:
        """Whether this subproblem has a disposition that permits the search to continue."""
        return self.reason in {
            "call_limit",
            "allowance_spent",
            "solver_finished",
            "native_radius_exit_without_feasible_point",
            "hidden_failure",
        }

    @property
    def remaining_calls(self) -> int:
        return self.allowance - self.objective_calls

    @property
    def start_moved(self) -> bool | None:
        return None if self.first_unit is None else self.first_unit != self.start_unit

    @property
    def unsupported_caps(self) -> dict[str, float]:
        return {name: value for name, value in self.caps.items() if value <= 0}

    def report(self, index: int) -> dict[str, Any]:
        """Evidence for M2's existing invocation events, including the two start coordinates."""
        start = self.selected_start
        first = self.first_evaluation
        event = {
            "backbone_run": index,
            "name": self.name,
            "caps": dict(self.caps),
            "reason": self.reason,
            "allowance": self.allowance,
            "objective_calls": self.objective_calls,
            "remaining_calls": self.remaining_calls,
            "new_rows": self.new_rows,
            "served_calls": self.served_calls,
            "selected_start_eval_id": start["eval_id"] if start else None,
            "selected_start_x": dict(start["x"]) if start else None,
            "selected_start_unit": list(self.start_unit)
            if self.start_unit is not None
            else None,
            "first_x": self.first_x,
            "first_unit": list(self.first_unit)
            if self.first_unit is not None
            else None,
            "start_moved": self.start_moved,
            "first_eval_id": first.row["eval_id"] if first else None,
            "first_served": first.served if first else None,
            "solver_status": self.solver_status,
            "solver_success": self.solver_success,
            "solver_message": self.solver_message,
            "solver_maxcv": self.solver_maxcv,
            "solver_eval_id": self.solver_solution.row["eval_id"]
            if self.solver_solution
            else None,
            "best_eval_id": self.best.row["eval_id"] if self.best else None,
            "least_violating_eval_id": self.least_maxcv[1]
            if self.least_maxcv
            else None,
            "least_violating_maxcv": self.least_maxcv[0] if self.least_maxcv else None,
        }
        if self.skipped_start_eval_ids:
            event["skipped_start_eval_ids"] = list(self.skipped_start_eval_ids)
        if self.solver_maxcv is not None and not math.isfinite(self.solver_maxcv):
            event.update(
                solver_maxcv=None, solver_maxcv_nonfinite=str(self.solver_maxcv)
            )
        if self.reason == "unsupported_nonpositive_cap":
            event["unsupported_caps"] = self.unsupported_caps
        elif (
            self.caps
            and (self.new_rows or self.served_calls)
            and (self.best is None or not self.best.subproblem_feasible)
        ):
            event["cap_outcome"] = (
                "no cap-feasible point found, not proof that the caps cannot be met"
            )
        return event


@dataclass
class BackboneResult:
    """Five independent dispositions and the physical first front of the replayed archive."""

    initial_frame: Frame | None = None
    refreshed_frame: Frame | None = None
    runs: list[BackboneRun] = field(default_factory=list)
    archive: tuple[Row, ...] = ()
    front: tuple[Row, ...] = ()

    @property
    def completed(self) -> bool:
        """Five supported, disposed runs. Inspect individual rows for feasibility."""
        return len(self.runs) == 5 and all(run.completed for run in self.runs)


class BackboneBudgetSpent(BudgetSpent):
    """E1 refused another new row. The caller can inspect the interrupted phase."""

    def __init__(self, message: str, partial: BackboneResult) -> None:
        super().__init__(message)
        self.partial = partial


class BackboneIdentityError(ValueError):
    """The replay prefix, evaluation port or returned row identifies another evaluation."""


def _require_base(row: Row, base_case_id: str, where: str) -> None:
    if row.get("base_case_id") != base_case_id:
        raise BackboneIdentityError(
            f"{where} row {row.get('eval_id')} belongs to base {row.get('base_case_id')!r}, expected {base_case_id!r}"
        )


def _check_bound_base(port: Callable, base_case_id: str) -> None:
    owner = getattr(port, "__self__", port)
    declared = getattr(owner, "base_case_id", None)
    if declared is not None and declared != base_case_id:
        raise BackboneIdentityError(
            f"port belongs to base {declared!r}, expected {base_case_id!r}"
        )


def _same_observation(left: Any, right: Any) -> bool:
    """Match recorded JSON values, including the sign of a measured zero."""
    if left is right:
        return True
    if isinstance(left, Mapping):
        return (
            isinstance(right, Mapping)
            and left.keys() == right.keys()
            and all(_same_observation(value, right[key]) for key, value in left.items())
        )
    if isinstance(left, (list, tuple)):
        return (
            isinstance(right, (list, tuple))
            and len(left) == len(right)
            and all(_same_observation(a, b) for a, b in zip(left, right, strict=True))
        )
    if isinstance(left, bool) or isinstance(right, bool):
        # A Boolean has a different meaning from the JSON numbers 0 and 1.
        return False
    if isinstance(left, float) and math.isnan(left):
        # E1 writes finite JSON. Analytical invalid-reading fixtures can carry NaN.
        return isinstance(right, float) and math.isnan(right)
    if (
        isinstance(left, (int, float))
        and isinstance(right, (int, float))
        and left == right == 0
    ):
        return math.copysign(1.0, left) == math.copysign(1.0, right)
    return left == right


def _validated_prefix(
    prefix: Sequence[Row], stored: Sequence[Row], base_case_id: str
) -> dict[int, Row]:
    # A combined store can legitimately contain other bases and overlapping local IDs.
    wanted = {row["eval_id"] for row in prefix}
    current = {}
    for row in stored:
        row_id = row["eval_id"]
        if row.get("base_case_id") == base_case_id and row_id in wanted:
            if row_id in current:
                raise BackboneIdentityError(
                    f"ledger repeats row {row_id} for base {base_case_id!r}"
                )
            current[row_id] = row
    archive = {}
    for row in prefix:
        _require_base(row, base_case_id, "prefix")
        row_id = row["eval_id"]
        if row["origin"] not in SEARCH_ORIGINS:
            raise BackboneIdentityError(
                f"prefix row {row_id} is not a search evaluation"
            )
        original = current.get(row_id)
        if original is None or not _same_observation(row, original):
            raise BackboneIdentityError(
                f"prefix row {row_id} does not match the ledger for base {base_case_id!r}"
            )
        # Return E1's recorded payload, preserving the isolation of E1's own copies.
        archive[row_id] = copy.deepcopy(original)
    return archive


def _bound_evaluation(
    evaluate: Evaluate, base_case_id: str, objectives: Objectives
) -> Evaluate:
    def checked(request: Request) -> Evaluation:
        result = evaluate(request)
        row = result.row
        _require_base(row, base_case_id, "returned")
        if row.get("x") != request.x:
            raise BackboneIdentityError(
                f"returned row {row.get('eval_id')} has a different requested x"
            )
        if request.is_check:
            if (row.get("origin"), row.get("verifies")) != (
                request.origin,
                request.verifies,
            ):
                raise BackboneIdentityError(
                    f"returned check row {row.get('eval_id')} has a different subject or origin"
                )
        elif row.get("origin") not in SEARCH_ORIGINS:
            raise BackboneIdentityError(
                f"returned row {row.get('eval_id')} is not a search evaluation"
            )
        _validate_objectives(row, objectives)
        return result

    return checked


def _value(row: Row, metric: str) -> float:
    value = objective_value(row, metric)
    if value is None:
        raise ValueError(
            f"row {row['eval_id']} ({row['origin']}): missing finite {metric} "
            "on a converged row is a settings gap"
        )
    return value


def _validate_objectives(row: Row, objectives: Objectives) -> None:
    if converged(row):
        for obj in objectives:
            _value(row, obj.id)


def _complete(row: Row, required: Sequence[str]) -> bool:
    """The raw and scaled maps have the same IDs and finite values for every reading."""
    if not converged(row):
        return False
    gate = row["gate"]
    raw, scaled = gate.get("slacks"), gate.get("scaled_slacks")
    return (
        isinstance(raw, Mapping)
        and isinstance(scaled, Mapping)
        and set(raw) == set(scaled)
        and set(required) <= set(raw)
        and all(measured_scaled_slack(row, name) is not None for name in raw)
    )


def _eligible(row: Row, required: Sequence[str]) -> bool:
    return is_feasible(row) and _complete(row, required) and total_violation(row) == 0


def _pool(rows: Sequence[Row], required: Sequence[str] = ()) -> tuple[list[Row], str]:
    done = [row for row in rows if converged(row)]
    feasible = [row for row in done if _eligible(row, required)]
    if len(feasible) >= FRAME_MIN_FEASIBLE:
        return feasible, "feasible"
    return done, "converged"


def archive_frame(
    rows: Sequence[Row], objectives: Objectives, required: Sequence[str] = ()
) -> Frame | None:
    pool, rule = _pool(rows, required)
    return frame_from_rows(pool, objectives, rule) if pool else None


_frame = (
    archive_frame  # Historical private spelling used by the focused arithmetic tests.
)


def _nondominated(rows: Sequence[Row], objectives: Objectives) -> list[Row]:
    """Three minimized physical objectives. Equal points do not dominate each other."""
    values = np.asarray([[_value(row, obj.id) for obj in objectives] for row in rows])
    return [
        row
        for row, point in zip(rows, values, strict=True)
        if not np.any(np.all(values <= point, axis=1) & np.any(values < point, axis=1))
    ]


def _gap_caps(
    rows: Sequence[Row],
    objectives: Objectives,
    frame: Frame,
    required: Sequence[str] = (),
) -> dict[str, float]:
    """Physical midpoint of the longest edge of the normalized projection's MST.

    Compute the full three-dimensional first front before collapsing identical pairs.
    Kruskal orders by Euclidean length, then lexicographically by the ordered
    endpoints. The lexicographically first longest accepted edge wins ties.
    """
    pool, _ = _pool(rows, required)
    capex, _, carbon = objectives
    projections: dict[tuple[float, float], tuple[float, float]] = {}
    for row in _nondominated(pool, objectives):
        cost, co2 = _value(row, capex.id), _value(row, carbon.id)
        point = (frame.normalize(cost, capex), frame.normalize(co2, carbon))
        projections.setdefault(point, (cost, co2))

    if len(projections) == 1:
        cost, co2 = next(iter(projections.values()))
    else:
        points = sorted(projections)
        parent = {p: p for p in points}

        def root(p: tuple[float, float]) -> tuple[float, float]:
            while p != parent[p]:
                parent[p] = parent[parent[p]]
                p = parent[p]
            return p

        edges = sorted((math.dist(a, b), a, b) for a, b in combinations(points, 2))
        tree = []
        for length, a, b in edges:
            a_root, b_root = root(a), root(b)
            if a_root != b_root:
                parent[a_root] = b_root
                tree.append((length, a, b))
                if len(tree) == len(points) - 1:
                    break
        _, a, b = min(tree, key=lambda item: (-item[0], item[1], item[2]))
        cost = 0.5 * projections[a][0] + 0.5 * projections[b][0]
        co2 = 0.5 * projections[a][1] + 0.5 * projections[b][1]
    return {capex.id: cost, carbon.id: co2}


@dataclass(frozen=True)
class _Subproblem:
    objectives: Objectives
    primary: int
    delta: float
    frame: Frame
    caps: Mapping[str, float]
    required: tuple[str, ...] = ()

    def score(self, row: Row) -> float:
        def normalized(index: int) -> float:
            obj = self.objectives[index]
            return self.frame.normalize(_value(row, obj.id), obj)

        primary = normalized(self.primary)
        if self.caps:
            return primary
        return primary + self.delta * math.fsum(
            normalized(index) for index in range(3) if index != self.primary
        )

    def cap_slacks(self, row: Row) -> list[float]:
        return [1.0 - _value(row, metric) / cap for metric, cap in self.caps.items()]

    def point(self, row: Row) -> RunPoint:
        physical = is_feasible(row)
        complete = _complete(row, self.required)
        satisfied = (
            physical
            and complete
            and total_violation(row) == 0
            and all(slack >= 0 for slack in self.cap_slacks(row))
        )
        return RunPoint(row, physical, satisfied, complete)

    def measured_violation(self, row: Row) -> float:
        if not _complete(row, self.required):
            return math.inf
        value = total_violation(row)
        assert value is not None
        return value

    def rank(self, row: Row) -> tuple[bool, float, float, int]:
        # Called only on stage-1-ok rows. A null measured slack has infinite violation.
        measured = self.measured_violation(row)
        cap_violation = math.fsum(max(0.0, -slack) for slack in self.cap_slacks(row))
        return (
            not (is_feasible(row) and measured == 0 and cap_violation == 0),
            measured + cap_violation,
            self.score(row),
            row["eval_id"],
        )

    def start(self, eligible: Sequence[Row]) -> Row:
        physical = [row for row in eligible if _eligible(row, self.required)]
        if physical:
            return min(physical, key=self.rank)
        # B5 gives the measured physical violation priority even on capped runs.
        return min(
            eligible, key=lambda row: (self.measured_violation(row), self.rank(row))
        )


def required_slack_ids(rows: Sequence[Row], space: Space) -> tuple[str, ...]:
    """Native constraint IDs. A production spec includes every configured outlet.

    Historical synthetic specs declared only their GP outputs. For those alone,
    observed rows can supply the other IDs exposed by their analytical fixture.
    """
    if space.spec.required_slacks is not None:
        return space.spec.required_slacks
    names = set(space.spec.gp_slacks)
    for row in rows:
        if converged(row):
            gate = row["gate"]
            for key in ("slacks", "scaled_slacks"):
                names.update(gate.get(key) or {})
    return tuple(sorted(names))


class _Checkpoints:
    def __init__(self, rows: Rows, base_case_id: str, evaluate: Evaluate) -> None:
        self.rows = rows
        self.base_case_id = base_case_id
        self.evaluate = evaluate
        self.seen: set[int] = set()

    def after_row(
        self,
        row: Row,
        history: Mapping[bytes, Row],
        subproblem: _Subproblem,
        run: BackboneRun,
    ) -> None:
        """Reconstruct each persisted checkpoint on its request prefix, including a
        checkpoint whose E1 append succeeded just before an earlier interruption.
        """
        row_id = row["eval_id"]
        # A lookup of a phase-3 row cannot recreate that phase's drift subject.
        if row["origin"] != "backbone" or row_id in self.seen:
            return
        self.seen.add(row_id)
        ordinal = sum(
            1
            for stored in self.rows()
            if stored["base_case_id"] == self.base_case_id
            and stored["eval_id"] <= row_id
            and stored["origin"] in OPTIMIZATION_ORIGINS
        )
        if ordinal == 0 or ordinal % 25:
            return
        eligible = (
            candidate
            for candidate in history.values()
            if candidate["eval_id"] <= row_id
            and candidate["origin"] in ELIGIBLE_ORIGINS
            and converged(candidate)
        )
        subject = min(eligible, key=subproblem.rank, default=None)
        if subject is None:
            check = DriftCheck(
                row_id, ordinal, None, None, "no eligible converged run point"
            )
        else:
            _require_base(subject, self.base_case_id, "drift subject")
            result = self.evaluate(
                Request(
                    x=subject["x"], origin="drift_check", verifies=subject["eval_id"]
                )
            )
            evidence = "reused E1 evidence" if result.served else "new cold check"
            check = DriftCheck(
                row_id, ordinal, subject["eval_id"], result.row["eval_id"], evidence
            )
        run.drift.append(check)


# Files of the installed SciPy 1.18.1 callback and interpolation path audited for
# decisions 9 and 10. A different installation can still return direct measurements.
_AUDITED_SOURCES = {
    "optimize/_optimize.py": "2333b2f730c1cbf97f5d93d74a9157e23d3856ae43489e3053ad467690366ffa",
    "optimize/_minimize.py": "1e557fd87a76a768bef65a8191f9e81a56edf7b96d3e0eddafb452dfe6fdb895",
    "optimize/_cobyqa_py.py": "7d2172c81d9283a557e691d59f329f012da4dafce074372ac291fabc1519ad1d",
    "optimize/_constraints.py": "b490e0e96ca59cfb4ffaafb11e3ccb7b398680b34abb01c43c7ddd7644d89809",
    "optimize/_differentiable_functions.py": "2f62c728fa4daed54d783601726107d6c287e0c00e5c17016d7e3afba5c7bef6",
    "_external/cobyqa/main.py": "1d78a1cdf176bc2446507b018310493b363b17b79c166ac3a98b361f0cda12b4",
    "_external/cobyqa/models.py": "ba644ec323fa7c2c2103e21aa0961040c4baafc97f5af6d164b6b0a9015022e4",
    "_external/cobyqa/problem.py": "ad9c9426a20972cb8091e8d02bfc493043df90c8ce13cb879355ff941ea66fc0",
    "_external/cobyqa/framework.py": "9c8cec29e94a2fcfb16bf40cbfc40a4eb6ddbd2b24e5f2d198238ec7a6328578",
    "_external/cobyqa/settings.py": "7d6bb434fc8588113ef0da3847d078a542928c46ee4a569ad005ad1c8cc76e50",
}


@cache
def _audited_files(root: Path) -> bool:
    try:
        return all(
            hashlib.sha256((root / name).read_bytes()).hexdigest() == expected
            for name, expected in _AUDITED_SOURCES.items()
        )
    except OSError:
        return False


def _authenticated_native(minimize: Callable, constraint_type: type) -> bool:
    """Only the audited driver receives the already-measured-reread guarantee."""
    import scipy

    if scipy.__version__ != "1.18.1" or scipy.__file__ is None:
        return False
    try:
        from scipy._external import cobyqa
        from scipy._external.cobyqa import framework, main, models, problem
        from scipy.optimize import (
            _cobyqa_py,
            _constraints,
            _differentiable_functions,
            _minimize,
            _optimize,
        )
    except ImportError:
        return False

    root = Path(scipy.__file__).resolve().parent
    if not (
        _audited_files(root)
        and minimize is _minimize.minimize
        and _minimize._minimize_cobyqa is _cobyqa_py._minimize_cobyqa
        and _minimize._wrap_callback is _optimize._wrap_callback
        and cobyqa.minimize is main.minimize
        and main.Problem is problem.Problem
        and main.NonlinearConstraints is problem.NonlinearConstraints
        and main.TrustRegion is framework.TrustRegion
        and framework.Models is models.Models
        and problem.PreparedConstraint is _constraints.PreparedConstraint
        and _constraints.VectorFunction is _differentiable_functions.VectorFunction
        and constraint_type
        is main.NonlinearConstraint
        is _constraints.NonlinearConstraint
    ):
        return False
    # An injected wrapper can have a copied name; check the actual executing
    # functions' source files, including the callback, cache and shift paths.
    functions = (
        (minimize, "optimize/_minimize.py"),
        (_optimize._wrap_callback, "optimize/_optimize.py"),
        (_cobyqa_py._minimize_cobyqa, "optimize/_cobyqa_py.py"),
        (_constraints.PreparedConstraint.violation, "optimize/_constraints.py"),
        (
            _differentiable_functions.VectorFunction.fun,
            "optimize/_differentiable_functions.py",
        ),
        (
            _differentiable_functions.VectorFunction._update_x,
            "optimize/_differentiable_functions.py",
        ),
        (main.minimize, "_external/cobyqa/main.py"),
        (main._eval, "_external/cobyqa/main.py"),
        (main._build_result, "_external/cobyqa/main.py"),
        (problem.Problem.__call__, "_external/cobyqa/problem.py"),
        (problem.Problem.build_x, "_external/cobyqa/problem.py"),
        (problem.Problem.maxcv, "_external/cobyqa/problem.py"),
        (problem.NonlinearConstraints.__call__, "_external/cobyqa/problem.py"),
        (problem.NonlinearConstraints.violation, "_external/cobyqa/problem.py"),
        (framework.TrustRegion.set_best_index, "_external/cobyqa/framework.py"),
        (framework.TrustRegion.shift_x_base, "_external/cobyqa/framework.py"),
        (models.Interpolation.point, "_external/cobyqa/models.py"),
        (models.Models.update_interpolation, "_external/cobyqa/models.py"),
        (models.Models.shift_x_base, "_external/cobyqa/models.py"),
    )
    if any(
        getattr(fn, "__code__", None) is None
        or Path(fn.__code__.co_filename).resolve() != root / source
        for fn, source in functions
    ):
        return False
    one = np.float64(1)
    higher = np.nextafter(one, np.inf)
    half = np.float64(2**-53)
    return (
        np.finfo(np.float64).nmant == 52
        and sys.float_info.rounds == 1
        and one + half == one
        and higher + half == np.nextafter(higher, np.inf)
    )


def _all_shift_enclosure(
    raw_max: float, iterations: int
) -> tuple[Fraction, Fraction] | None:
    """Enclose the absolute error from any allowed sequence of native base shifts.

    The exact sum of floating base and offset changes only by their two rounding
    errors: the same rounded displacement cancels. There is one further rounding
    at each end, insertion and reconstruction. See decision 10's complete proof.
    """
    if not math.isfinite(raw_max) or iterations < 1:
        return None
    mantissa, power = math.frexp(max(1.0, raw_max))
    try:
        magnitude = math.ldexp(1.0, power - (mantissa == 0.5))
    except OverflowError:
        return None
    slab = 8 * magnitude
    if not math.isfinite(slab):
        return None
    unit = Fraction.from_float(math.ulp(slab))
    if (2 * iterations + 5) * unit >= Fraction.from_float(magnitude):
        return None
    return Fraction.from_float(magnitude), (2 * iterations + 2) * unit


class _SolverCalls:
    """The objective is the single writer through E1. Other solver entry points read it."""

    def __init__(
        self,
        evaluate: Evaluate,
        space: Space,
        subproblem: _Subproblem,
        run: BackboneRun,
        archive: dict[int, Row],
        checkpoints: _Checkpoints,
        native: bool,
        *,
        vehicle_constraint_witness: VehicleConstraintWitness | None = None,
    ) -> None:
        self.native = native
        self.evaluate = evaluate
        self.space = space
        self.subproblem = subproblem
        self.run = run
        self.archive = archive
        self.checkpoints = checkpoints
        self.slacks = tuple(sorted(subproblem.required))
        self.evaluations: dict[bytes, Row] = {}
        self.raw_points: set[bytes] = set()
        self.raw_by_point: dict[bytes, set[bytes]] = {}
        self.pending: bytes | None = None
        self.last_read: bytes | None = None
        self.raw_complete = True
        self.confirmed_calls = 0
        self.raw_max = 1.0
        self.iteration_limit = 1000 * len(space.kept)
        self.dyadic: dict[bytes, tuple[Fraction, ...]] = {}
        self.vehicle_constraint_witness = vehicle_constraint_witness
        self.constraint_ordinal = 0
        self.raw_history: list[tuple[bytes, bytes, int]] = []

    def objective(self, u: np.ndarray) -> float:
        run = self.run
        run.objective_calls += 1
        if run.failure_row is not None:
            return math.nan
        point = tuple(map(float, u))
        assert run.selected_start is not None
        x = (
            run.selected_start["x"]
            if point == run.start_unit
            else self.space.x_from_unit(u)
        )
        if run.first_unit is None:
            run.first_unit, run.first_x = point, dict(x)
        evaluation = self.evaluate(Request(x=x, origin="backbone"))
        row = evaluation.row
        if run.first_evaluation is None:
            run.first_evaluation = evaluation
        if evaluation.served:
            run.served_calls += 1
        else:
            run.new_rows += 1
        previous = self.archive.get(row["eval_id"])
        if previous is not None and (previous["origin"], previous["x"]) != (
            row["origin"],
            row["x"],
        ):
            raise BackboneIdentityError(
                f"row {row['eval_id']} identifies two different search evaluations"
            )
        self.archive[row["eval_id"]] = row
        if self.pending is not None:
            self.raw_complete = False
        self.pending = _key(u)
        self.evaluations[self.pending] = row
        if converged(row):
            gate = row["gate"]
            unknown = (
                set(gate.get("slacks") or {}) | set(gate.get("scaled_slacks") or {})
            ) - set(self.slacks)
            if unknown:
                raise ValueError(
                    f"row {row['eval_id']} introduces unconfigured native constraints {sorted(unknown)}"
                )
            score = self.subproblem.score(row)
            if _complete(row, self.slacks):
                values = self._constraint_values(row)
                if all(math.isfinite(value) for value in values):
                    # Bounds hold on each E1 input. Record the smallest observed
                    # maximum violation of the native constraints, apart from B5's sum.
                    maximum = max(0.0, -min(values, default=0.0))
                    observed = (maximum, row["eval_id"])
                    if run.least_maxcv is None or observed < run.least_maxcv:
                        run.least_maxcv = observed
            rank = self.subproblem.rank
            if run.best is None or rank(row) < rank(run.best.row):
                run.best = self.subproblem.point(row)
        else:
            run.failure_row = row
            run.failure_label = failure_label(row)
            score = math.nan
        self.checkpoints.after_row(row, self.evaluations, self.subproblem, run)
        return score

    def _unresolved(
        self,
        u: np.ndarray,
        context: str,
        keys: Sequence[bytes],
        reason: str,
        *,
        certified_multirow: bool = False,
    ) -> None:
        raise _UnknownPoint(
            NumericalIdentity(
                context,
                tuple(map(float, np.ravel(u))),
                tuple(self.evaluations[k]["eval_id"] for k in keys),
                reason,
            ),
            tuple(keys) if certified_multirow else (),
        )

    def _bounded_candidates(self, u: np.ndarray) -> list[bytes] | None:
        if (
            not self.native
            or not self.raw_complete
            or self.confirmed_calls != self.run.objective_calls
        ):
            return None
        enclosure = _all_shift_enclosure(self.raw_max, self.iteration_limit)
        if enclosure is None:
            return None
        magnitude, bound = enclosure
        bounds = []
        for v in u:
            raw = Fraction.from_float(float(v))
            if abs(raw) > magnitude + bound:
                return None
            projected = min(max(raw, 0), 1)
            bounds.append((projected - bound, projected + bound))
        result = []
        for key in self.evaluations:
            if key not in self.dyadic:
                self.dyadic[key] = tuple(
                    Fraction.from_float(float(v))
                    for v in np.frombuffer(key, dtype=np.float64)
                )
            if all(
                lo <= val <= hi
                for (lo, hi), val in zip(bounds, self.dyadic[key], strict=True)
            ):
                result.append(key)
        return result

    def _unshifted_base(self) -> np.ndarray | None:
        """The first objective establishes the adjusted initial interpolation base.

        During initial interpolation the base has not moved. Later it is still
        established if every possible preceding x_best is strictly inside the
        smallest distance that can trigger the first shift. Do not substitute
        the public callback's filter incumbent for a model base.
        """
        if self.run.first_unit is None:
            return None
        b = np.array(self.run.first_unit)
        if self.run.objective_calls < 2 * len(b) + 1:
            return b
        limit = 10.0 * self.run.effective_radii[1]
        for key in self.raw_points:
            p = np.frombuffer(key, dtype=np.float64)
            if max(np.linalg.norm(p - b), np.linalg.norm((b + (p - b)) - b)) >= limit:
                return None
        return b

    def reread(self, u: np.ndarray, *, context: str) -> Row:
        u = np.asarray(u, dtype=np.float64)
        if u.shape != (len(self.space.kept),) or not np.isfinite(u).all():
            self._unresolved(
                u, context, (), "nonfinite or wrong-dimensional native reread"
            )
        key = _key(u)
        if not self.native:
            self._unresolved(
                u,
                context,
                [key] if key in self.evaluations else [],
                f"unauthenticated source for the {context} reread",
            )
        if context == "returned solution":
            # SciPy 1.18.1 main._build_result selects raw x from its objective
            # filter and repeats Problem.build_x. That projection is unchanged.
            if key in self.evaluations:
                return self.evaluations[key]
            self._unresolved(
                u,
                context,
                (),
                "returned point is absent from the objective filter keys",
            )

        projected = _key(np.clip(u, 0.0, 1.0))
        if self.pending is not None:
            # The direct nonlinear vector and its raw maxcv are queried inside
            # the same Problem.__call__ before its end-of-evaluation callback.
            if projected != self.pending:
                self.raw_complete = False
                self._unresolved(
                    u,
                    context,
                    (),
                    "reread did not share the active native objective's projection",
                )
            return self.evaluations[self.pending]
        if not self.raw_complete or self.confirmed_calls != self.run.objective_calls:
            self._unresolved(u, context, (), "the raw coordinate history is incomplete")
        base = self._unshifted_base()
        if base is not None:
            exact = []
            for measured, raw_keys in self.raw_by_point.items():
                if measured == key or any(
                    raw == key
                    or _key(base + (np.frombuffer(raw, dtype=np.float64) - base)) == key
                    for raw in raw_keys
                ):
                    exact.append(measured)
            if len(exact) == 1:
                return self.evaluations[exact[0]]
            if len(exact) > 1:
                self._unresolved(
                    u,
                    context,
                    exact,
                    "several genuine keys have the same bitwise reconstruction",
                )
        candidates = self._bounded_candidates(u)
        if candidates is None:
            self._unresolved(u, context, (), "no certified finite all-shift enclosure")
        if len(candidates) == 1:
            return self.evaluations[candidates[0]]
        self._unresolved(
            u,
            context,
            candidates,
            "no possible measured origin"
            if not candidates
            else "several possible measured origins in the all-shift enclosure",
            certified_multirow=len(candidates) > 1,
        )

    def _constraint_values(self, row: Row) -> list[float]:
        values = []
        for name in self.slacks:
            value = measured_scaled_slack(row, name)
            values.append(np.nan if value is None else value)
        values.extend(self.subproblem.cap_slacks(row))
        return values

    def constraints(self, u: np.ndarray) -> np.ndarray:
        # SciPy can re-read constraints many times at old points. Never solve here.
        self.constraint_ordinal += 1
        if self.run.failure_row is not None:
            return np.full(len(self.slacks) + len(self.subproblem.caps), np.nan)
        try:
            row = self.reread(u, context="constraint")
        except _UnknownPoint as error:
            if self.vehicle_constraint_witness is None or not error.bounded_keys:
                raise
            vector = self._vehicle_common_constraints(
                u, error.bounded_keys, self.vehicle_constraint_witness
            )
            if vector is None:
                raise
        else:
            vector = np.asarray(self._constraint_values(row))
        self.last_read = _key(u)
        return vector

    def _vehicle_common_constraints(
        self,
        query: np.ndarray,
        keys: tuple[bytes, ...],
        witness: VehicleConstraintWitness,
    ) -> np.ndarray | None:
        """Return only the common vector from the complete certified candidates."""
        if len(self.raw_history) != self.confirmed_calls:
            return None
        common = None
        for key in keys:
            row = self.evaluations[key]
            if not _complete(row, self.slacks) or any(
                objective_value(row, metric) is None for metric in self.subproblem.caps
            ):
                return None
            vector = np.asarray(self._constraint_values(row), dtype=np.float64)
            if not vector.size or not np.isfinite(vector).all():
                return None
            if common is not None and vector.tobytes() != common.tobytes():
                return None
            common = vector

        # Persist exactly what the constraint function can prove. Every raw read
        # that closed an objective callback is available to an independent replay.
        enclosure = _all_shift_enclosure(self.raw_max, self.iteration_limit)
        assert enclosure is not None  # the authenticated resolver supplied these keys
        magnitude, radius = enclosure
        witness(
            {
                "constraint_ordinal": self.constraint_ordinal,
                "objective_calls": self.run.objective_calls,
                "query_hex": [float(x).hex() for x in query],
                "slack_ids": list(self.slacks),
                "caps": [[k, float(v).hex()] for k, v in self.subproblem.caps.items()],
                "vector_hex": [float(x).hex() for x in common],
                "candidates": [
                    {
                        "eval_id": self.evaluations[k]["eval_id"],
                        "projected_key": k.hex(),
                    }
                    for k in keys
                ],
                "raw_history": [
                    {
                        "eval_id": eval_id,
                        "projected_key": projected.hex(),
                        "raw_key": raw.hex(),
                    }
                    for projected, raw, eval_id in self.raw_history
                ],
                "raw_max_hex": self.raw_max.hex(),
                "maxiter": self.iteration_limit,
                "magnitude": [magnitude.numerator, magnitude.denominator],
                "enclosure_radius": [radius.numerator, radius.denominator],
                "kept": list(self.space.kept),
                "scipy_version": "1.18.1",
                "scipy_sources": dict(_AUDITED_SOURCES),
            }
        )
        return common

    def callback(self, _incumbent: np.ndarray) -> None:
        # SciPy may pass its previous best. B7 always has priority.
        if self.run.failure_row is not None:
            self.pending = None
            raise StopIteration
        # VectorFunction's last cached argument here is raw z: nonlinear(p)
        # then violation(z). If both hit the cache, retain the previous actual
        # read. A projected endpoint by itself cannot establish the raw bound.
        if self.native and (self.slacks or self.subproblem.caps):
            if self.last_read is None or self.pending is None:
                self.raw_complete = False
            else:
                raw = np.frombuffer(self.last_read, dtype=np.float64)
                if (
                    not np.isfinite(raw).all()
                    or _key(np.clip(raw, 0.0, 1.0)) != self.pending
                ):
                    self.raw_complete = False
                else:
                    self.raw_points.add(self.last_read)
                    self.raw_by_point.setdefault(self.pending, set()).add(
                        self.last_read
                    )
                    self.raw_max = max(self.raw_max, float(np.max(np.abs(raw))))
                    self.confirmed_calls += 1
                    if self.vehicle_constraint_witness is not None:
                        self.raw_history.append(
                            (
                                self.pending,
                                self.last_read,
                                self.evaluations[self.pending]["eval_id"],
                            )
                        )
        self.pending = None


def _solve(
    evaluate: Evaluate,
    space: Space,
    subproblem: _Subproblem,
    run: BackboneRun,
    archive: dict[int, Row],
    checkpoints: _Checkpoints,
    *,
    vehicle_constraint_witness: VehicleConstraintWitness | None = None,
) -> None:
    from scipy.optimize import NonlinearConstraint, minimize

    assert run.selected_start is not None
    start = space.unit_inputs(run.selected_start["x"])[space.kept_indices()]
    run.start_unit = tuple(map(float, start))
    native = _authenticated_native(minimize, NonlinearConstraint)
    driver = _SolverCalls(
        evaluate,
        space,
        subproblem,
        run,
        archive,
        checkpoints,
        native,
        vehicle_constraint_witness=vehicle_constraint_witness,
    )
    constraints = []
    if driver.slacks or subproblem.caps:
        constraints.append(NonlinearConstraint(driver.constraints, 0.0, np.inf))
    result = minimize(
        driver.objective,
        start,
        method="COBYQA",
        bounds=[(0.0, 1.0)] * len(start),
        constraints=constraints,
        callback=driver.callback,
        options={
            "maxfev": run.allowance,
            "maxiter": driver.iteration_limit,
            "scale": False,
            "feasibility_tol": 0.0,
            "initial_tr_radius": run.requested_radii[0],
            "final_tr_radius": run.requested_radii[1],
        },
    )
    run.solver_status = int(result.status)
    run.solver_success = bool(result.success)
    run.solver_message = str(result.message)
    run.solver_maxcv = float(result.maxcv)
    if run.failure_row is not None:
        # A B7 stop still outranks an unknown final-return path.
        returned = (
            driver.evaluations.get(_key(result.x))
            if native and np.shape(result.x) == start.shape
            else None
        )
    else:
        returned = driver.reread(result.x, context="returned solution")
    if returned is not None:
        run.solver_solution = subproblem.point(returned)
    if run.failure_row is not None:
        run.reason = "hidden_failure"
    elif result.status == 5:  # SciPy COBYQA maximum function evaluations
        run.reason = "call_limit"
    elif result.status == 6 and run.remaining_calls == 0:
        # For a short interpolation set SciPy can report its iteration limit
        # even though it used every allowed objective call. Preserve both facts.
        run.reason = "allowance_spent"
    elif (
        result.status == 0
        and run.caps
        and (run.best is None or not run.best.subproblem_feasible)
    ):
        run.reason = "native_radius_exit_without_feasible_point"
    elif result.status == 0 or run.solver_success:
        run.reason = "solver_finished"
    else:
        run.reason = "solver_unsuccessful"


def _initial_set_failure(run: BackboneRun) -> bool:
    """Whether the run ended on a hidden failure inside COBYQA's initial interpolation set:
    SciPy's first 2n + 1 calls, n the kept variables (as _SolverCalls._unshifted_base takes
    it). From the run's start SciPy builds the same set in the same order, so E1 would serve
    a later run from that start the same failed row at the same call."""
    return (
        run.reason == "hidden_failure"
        and run.start_unit is not None
        and run.objective_calls <= 2 * len(run.start_unit) + 1
    )


def run_backbone(
    evaluate: Evaluate,
    rows: Rows,
    *,
    base_case_id: str,
    space: Space,
    settings: OptimizerSettings,
    returned_rows: Sequence[Row],
    _vehicle_constraint_witness: VehicleConstraintWitness | None = None,
) -> BackboneResult:
    """Run the three augmented anchors and the two epsilon-constrained OpEx problems.

    The caller supplies the base row and actual screening/init returns in replay order.
    Lookups preserve the stored row's origin. Native results and drift evidence stay
    in memory. If E1 spends its global budget, BackboneBudgetSpent.partial preserves
    the current run as well as the returned prefix. Genuine evaluation errors propagate.
    A run passes over a start from which an earlier run ended on a hidden failure
    inside COBYQA's initial interpolation set while another eligible start remains;
    its report names the starts it passed over.
    """
    objectives = space.spec.objectives
    if _vehicle_constraint_witness is not None and base_case_id != "vehicle_safety":
        raise ValueError("constraint-vector evidence requires VehicleSafety")
    require_process_objectives([objective.id for objective in objectives])
    if any(obj.direction != "min" for obj in objectives):
        raise ValueError("the backbone minimizes the three physical objectives")
    _check_bound_base(evaluate, base_case_id)
    _check_bound_base(rows, base_case_id)
    archive = _validated_prefix(returned_rows, rows(), base_case_id)
    for row in archive.values():
        _validate_objectives(row, objectives)
    required = required_slack_ids(list(archive.values()), space)
    result = BackboneResult(
        initial_frame=archive_frame(list(archive.values()), objectives, required)
    )
    evaluate = _bound_evaluation(evaluate, base_case_id, objectives)
    checkpoints = _Checkpoints(rows, base_case_id, evaluate)
    capex = objectives[0].id
    names = ["min " + obj.id + " (augmented)" for obj in objectives] + [
        "min OpEx under CapEx cap",
        "min OpEx under CapEx and CO2e caps",
    ]
    radii = (settings.cobyqa_radius_init, settings.cobyqa_radius_final)
    # SciPy's interpolation set limits both radii to half the smallest box width.
    effective = (min(0.5, radii[0]), min(0.5, radii[1]))
    held = {
        name: space.spec.held[name]
        for name in (*space.dropped, *space.spec.not_searched)
    }
    set_aside: set[int] = set()  # the starts of _initial_set_failure runs

    def finish() -> BackboneResult:
        result.archive = tuple(archive.values())
        result.front = tuple(
            _nondominated(
                [row for row in result.archive if _eligible(row, required)], objectives
            )
        )
        return result

    for index, name in enumerate(names):
        prefix = list(archive.values())
        if index == 3:
            result.refreshed_frame = archive_frame(prefix, objectives, required)
        frame = result.initial_frame if index < 3 else result.refreshed_frame
        run = BackboneRun(name, {}, settings.backbone_evals_per_run, radii, effective)
        result.runs.append(run)
        eligible = [
            row
            for row in eligible_rows(prefix, base_case_id)
            if converged(row) and all(row["x"].get(k) == v for k, v in held.items())
        ]
        if frame is None or not eligible:
            run.reason = "no_eligible_converged_start"
            continue
        if index == 3:
            lo, hi = frame.ideal[capex], frame.nadir[capex]
            run.caps = {capex: lo + settings.cap_fraction_capex * (hi - lo)}
        elif index == 4:
            run.caps = _gap_caps(prefix, objectives, frame, required)
        if run.unsupported_caps:
            run.reason = "unsupported_nonpositive_cap"
            return finish()
        subproblem = _Subproblem(
            objectives,
            index if index < 3 else 1,
            settings.augmentation_delta,
            frame,
            run.caps,
            required,
        )
        run.selected_start = subproblem.start(eligible)
        pool = eligible
        while run.selected_start["eval_id"] in set_aside and any(
            row["eval_id"] not in set_aside for row in pool
        ):
            run.skipped_start_eval_ids.append(run.selected_start["eval_id"])
            pool = [row for row in pool if row is not run.selected_start]
            run.selected_start = subproblem.start(pool)
        try:
            solve_options = {}
            if _vehicle_constraint_witness is not None:

                def record_vector(event, number=index + 1):
                    _vehicle_constraint_witness({**event, "subproblem": number})

                solve_options["vehicle_constraint_witness"] = record_vector
            _solve(
                evaluate, space, subproblem, run, archive, checkpoints, **solve_options
            )
        except _UnknownPoint as error:
            run.reason = "numerical_identity_unresolved"
            run.numerical_identity = error.diagnostic
            return finish()
        except BudgetSpent as error:
            run.reason = "solve_budget"
            raise BackboneBudgetSpent(str(error), finish()) from error
        if _initial_set_failure(run):
            set_aside.add(run.selected_start["eval_id"])
    return finish()
