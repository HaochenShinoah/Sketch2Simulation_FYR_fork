"""Analytical COBYQA comparisons using the same native call/constraint binding as E3.

The scalar arm is one subproblem at the problem's declared start. The
VehicleSafety diagnostic ends at phase 2. The standalone four-phase entry uses
the same role adapter. Both retain the native objective order in their ledgers.
"""

from __future__ import annotations

import hashlib
import json
import time
from collections.abc import Mapping
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import Any, ClassVar

from sketch2sim.optim.engine import backbone
from sketch2sim.optim.engine.config import _PROCESS_OBJECTIVES
from sketch2sim.optim.engine.feasibility import (
    is_feasible,
    measured_scaled_slack,
    total_violation,
)
from sketch2sim.optim.engine.harness.multiobjective import VEHICLE_SAFETY
from sketch2sim.optim.engine.harness.runner import (
    harness_settings,
    scalar_reference,
    single_objective_problems,
)
from sketch2sim.optim.engine.harness.standin import StandInEvaluator
from sketch2sim.optim.engine.loop import Search
from sketch2sim.optim.engine.record import SearchRecord
from sketch2sim.optim.engine.reference import objective_value
from sketch2sim.optim.engine.rows import converged
from sketch2sim.optim.engine.space import ObjectiveSpec, Space
from sketch2sim.optim.evaluator import Evaluation, Request

SCALAR_LEVELS = ("2d+1", "5d", "10d")
VEHICLE_LEVELS = (11, 25, 50)
NATIVE_AXES = ("f1", "f2", "f3")
FULL_SEQUENCE_HOLDS: tuple[str, ...] = ()


def scalar_allowance(level: str, dim: int) -> int:
    """Return the decided native-call allowance for one standalone subproblem."""
    if level not in SCALAR_LEVELS or type(dim) is not int or dim < 1:
        raise ValueError("use 2d+1, 5d or 10d and a positive integer dimension")
    return {"2d+1": 2 * dim + 1, "5d": 5 * dim, "10d": 10 * dim}[level]


class _StandaloneEvaluator(StandInEvaluator):
    """There is no design phase or prepaid base row in a standalone subproblem."""

    def _check(self, request: Request) -> None:
        if request.is_check:
            return super()._check(request)
        if request.origin != "backbone" or set(request.x) != set(self.spec.held):
            raise ValueError("the standalone arm expects a complete backbone point")
        for candidate in self.spec.candidates:
            if not candidate.lower <= request.x[candidate.id] <= candidate.upper:
                raise ValueError(f"{candidate.id} outside its analytical bounds")


@dataclass(frozen=True)
class _ScalarObjective:
    """The raw scalar and its measured constraints for X10's native solver binding."""

    objective: str
    required: tuple[str, ...]
    caps: ClassVar[tuple] = ()

    def score(self, row: Mapping) -> float:
        value = objective_value(row, self.objective)
        if value is None or set(row["metrics"]) != {self.objective}:
            raise ValueError(
                f"missing observed {self.objective} for row {row['eval_id']}"
            )
        gate = row["gate"]
        if any(
            not isinstance(gate.get(key), Mapping)
            or set(gate[key]) != set(self.required)
            for key in ("slacks", "scaled_slacks")
        ) or any(measured_scaled_slack(row, key) is None for key in self.required):
            raise ValueError(
                f"incomplete measured constraints for row {row['eval_id']}"
            )
        return value

    def cap_slacks(self, row: Mapping) -> tuple:
        return ()

    def point(self, row: Mapping) -> backbone.RunPoint:
        feasible = is_feasible(row) and total_violation(row) == 0
        return backbone.RunPoint(row, feasible, feasible, True)

    def rank(self, row: Mapping) -> tuple:
        return (
            not self.point(row).subproblem_feasible,
            total_violation(row),
            self.score(row),
            row["eval_id"],
        )


def _run_diagnostics(native: backbone.BackboneRun, index: int) -> dict:
    """Use the M2 event and retain the harness's existing analytical output keys."""
    event = native.report(index)
    unobserved = native.objective_calls - native.new_rows - native.served_calls
    return {
        **event,
        "selected_start": event["selected_start_x"],
        "native_calls": native.objective_calls,
        "distinct_observations": native.new_rows,
        "calls_without_observation": unobserved,
        "calls_after_failure": unobserved if native.failure_row is not None else 0,
        "unspent_calls": native.remaining_calls,
        "stop_reason": native.reason,
        "solver_point_feasible": native.solver_solution.subproblem_feasible
        if native.solver_solution
        else None,
        "failed_eval_id": native.failure_row["eval_id"] if native.failure_row else None,
        "failure_label": native.failure_label,
        "identity_failure": asdict(native.numerical_identity)
        if native.numerical_identity
        else None,
        "drift": [asdict(check) for check in native.drift],
    }


def _trajectory_sha256(rows: list[dict], requests: list[dict]) -> str:
    # Compare paid observations in proposal order, independent of run IDs and timings.
    by_id = {row["eval_id"]: row for row in rows}
    points = []
    for request in requests:
        row = by_id[request["eval_id"]]
        points.append(
            (
                request["origin"],
                request["x"],
                request["served"],
                row["gate"],
                row["metrics"],
            )
        )
    data = json.dumps(points, separators=(",", ":"), sort_keys=True, allow_nan=False)
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def distinct_scalar_trajectories(results: list[tuple]) -> int:
    """Count measured paths across authenticated runs at one matched experiment level."""
    from sketch2sim.optim.engine.harness.provenance import validate_provenance

    prior = None
    paths = set()
    for rows, _summary, record in results:
        evidence = validate_provenance(record, rows=rows)
        if evidence["arm"] != "cobyqa_scalar":
            raise ValueError("only scalar COBYQA runs have comparable trajectories")
        match = tuple(
            evidence[key]
            for key in (
                "problem_sha256",
                "settings_sha256",
                "code_sha256",
                "python",
                "packages",
            )
        )
        if prior is not None and match != prior:
            raise ValueError(
                "scalar trajectories require matching problem, settings and source inputs"
            )
        prior = match
        paths.add(_trajectory_sha256(rows, record["requests"]))
    return len(paths)


def run_scalar_cobyqa(
    problem_name: str, *, seed: int, level: str, out: str | Path | None = None
) -> tuple:
    """Run or replay one registered scalar problem at a native COBYQA allowance."""
    from sketch2sim.optim.engine.harness.provenance import begin_harness_run

    if type(seed) is not int or seed < 0:
        raise ValueError("the seed must be a nonnegative integer")
    problems = single_objective_problems()
    if problem_name not in problems:
        raise ValueError(
            f"{problem_name!r} is not a registered scalar analytical problem"
        )
    problem = problems[problem_name]
    spec = problem.spec()
    (obj,) = spec.objectives
    if obj.direction != "min":
        raise ValueError("the standalone scalar problems minimize their objective")
    allowance = scalar_allowance(level, problem.dim)
    settings = replace(
        harness_settings(problem.dim, 1, seed),
        solve_budget=allowance,
        backbone_evals_per_run=allowance,
    )
    radii = (settings.cobyqa_radius_init, settings.cobyqa_radius_final)
    identity = {
        "level": level,
        "allowance": allowance,
        "declared_start": spec.held,
        "objective": obj.id,
        "signed_slacks": list(spec.gp_slacks),
        "radii": list(radii),
        "optimizer_seed_used": False,
        "solver": "scipy.optimize.minimize, COBYQA",
        "input_scaling": "linear unit box",
    }
    with begin_harness_run(
        problem, arm="cobyqa_scalar", seed=seed, settings=identity, out=out
    ) as run:
        if run.replay is not None:
            return run.replay
        port = _StandaloneEvaluator(
            problem,
            solve_budget=allowance,
            base_case_id=problem.name,
            run_id=run.source_run_id,
        )
        run.track(port.rows)
        requests = []

        def observe(request: Request) -> Evaluation:
            started = time.perf_counter()
            result = port.evaluate(request)
            observed = time.perf_counter()
            if not result.served:
                run.observe(result.row)
            appended = time.perf_counter()
            requests.append(
                {
                    "origin": request.origin,
                    "x": dict(request.x),
                    "eval_id": result.row["eval_id"],
                    "served": result.served,
                    "observation_s": observed - started,
                    "output_append_s": appended - observed
                    if not result.served
                    else 0.0,
                }
            )
            return result

        native = backbone.BackboneRun(
            obj.id,
            {},
            allowance,
            radii,
            tuple(min(0.5, r) for r in radii),
            # This declared scalar start has no prepaid ledger row.
            selected_start={"x": spec.held, "eval_id": None},
        )
        scalar = _ScalarObjective(obj.id, spec.gp_slacks)
        checkpoints = backbone._Checkpoints(
            lambda: port.rows, port.base_case_id, observe
        )
        started = time.perf_counter()
        try:
            backbone._solve(observe, Space(spec), scalar, native, {}, checkpoints)
        except backbone._UnknownPoint as error:
            native.reason = "numerical_identity_unresolved"
            native.numerical_identity = error.diagnostic
        wall = time.perf_counter() - started
        search = [r for r in port.rows if r["origin"] == "backbone"]
        best = None
        best_so_far = []
        violations = [total_violation(row) for row in search if converged(row)]
        for row in search:
            if is_feasible(row):
                value = scalar.score(row)
                best = value if best is None else min(best, value)
            best_so_far.append(best)
        reference = (
            scalar_reference(problem, best)
            if problem.name in {"cstr_pid", "williams_otto_noisy"}
            else {"owner_input": None}
        )
        summary = {
            **_run_diagnostics(native, 1),
            "scope": "one standalone scalar subproblem",
            "declared_start": spec.held,
            "problem": problem.name,
            "level": level,
            "seed": seed,
            "input_sha256": run.input_sha256,
            "trajectory_sha256": _trajectory_sha256(port.rows, requests),
            "search_rows": len(search),
            "check_rows": len(port.rows) - len(search),
            "failed_rows": sum(not converged(r) for r in search),
            "feasible_rows": sum(is_feasible(r) for r in search),
            "best_feasible": best,
            "best_so_far": best_so_far,
            "least_violation": min(violations, default=None),
            "wall_s": wall,
            **reference,
            "observation_s": sum(r["observation_s"] for r in requests),
            "output_append_s": sum(r["output_append_s"] for r in requests),
            "completed_subproblem": native.completed,
        }
        return run.finish(
            port.rows,
            summary,
            details={"requests": requests},
            complete=summary["completed_subproblem"],
        )


@dataclass(frozen=True)
class VehicleSafetyRoles:
    """An ordinal view of the registered failure-masked VehicleSafety problem only."""

    problem: Any = VEHICLE_SAFETY

    def __post_init__(self) -> None:
        if self.problem is not VEHICLE_SAFETY:
            raise ValueError(
                "only the registered, failure-masked VehicleSafety problem has this binding"
            )
        spec = self.problem.spec()
        if tuple((o.id, o.direction) for o in spec.objectives) != tuple(
            (k, "min") for k in NATIVE_AXES
        ):
            raise ValueError(
                "VehicleSafety requires f1, f2, f3, minimized in that order"
            )

    @property
    def spec(self):
        return replace(
            self.problem.spec(),
            objectives=tuple(ObjectiveSpec(k) for k in _PROCESS_OBJECTIVES),
        )

    def role_row(self, row: Mapping) -> dict:
        metrics = row.get("metrics")
        if not converged(row):
            if metrics is not None:
                raise ValueError(
                    "a failed VehicleSafety observation cannot carry objectives"
                )
            return dict(row)
        if not isinstance(metrics, Mapping) or tuple(metrics) != NATIVE_AXES:
            raise ValueError(
                "VehicleSafety observation lacks its three exact native objective names"
            )
        values = {}
        for native, role in zip(NATIVE_AXES, _PROCESS_OBJECTIVES, strict=True):
            value = objective_value(row, native)
            if value is None:
                raise ValueError(f"missing finite VehicleSafety objective {native}")
            values[role] = value
        return {**row, "metrics": values}

    def native_values(self, values: Mapping[str, float]) -> dict[str, float]:
        """Translate a complete metric vector or a partial set of native-run caps."""
        aliases = dict(zip(_PROCESS_OBJECTIVES, NATIVE_AXES, strict=True))
        return {aliases[key]: value for key, value in values.items()}

    def subproblem_report(self, sub: backbone.BackboneRun, index: int) -> dict:
        event = _run_diagnostics(sub, index)
        objective = NATIVE_AXES[index - 1] if index <= 3 else "f2"
        names = (
            "min f1 (augmented)",
            "min f2 (augmented)",
            "min f3 (augmented)",
            "min f2 under f1 cap",
            "min f2 under f1 and f3 caps",
        )
        event.update(
            name=names[index - 1],
            objective=objective,
            caps=self.native_values(sub.caps),
        )
        if sub.unsupported_caps:
            event.update(
                unsupported_caps=self.native_values(sub.unsupported_caps),
                awaiting_review="Haochen",
            )
        return event

    def identity(self) -> dict:
        return {
            "roles": list(zip(NATIVE_AXES, _PROCESS_OBJECTIVES, strict=True)),
            "directions": ["min"] * 3,
            "units": "original VehicleSafety objective scales",
            "objective_source": self.problem.source,
            "box_minima": list(self.problem.box_minima),
            "box_minimizers": self.problem.box_minimizers,
            "failure_radius": self.problem.failure.radius,
        }


def run_vehicle_backbone(
    *, seed: int, calls_per_subproblem: int, out: str | Path | None = None
) -> tuple:
    """Measure the registered analytical base, designs and five native subproblems only."""
    from sketch2sim.optim.engine.harness.provenance import begin_harness_run

    if type(seed) is not int or seed < 0:
        raise ValueError("the seed must be a nonnegative integer")
    if (
        type(calls_per_subproblem) is not int
        or calls_per_subproblem not in VEHICLE_LEVELS
    ):
        raise ValueError("VehicleSafety has 11, 25 or 50 native calls per subproblem")
    adapter = VehicleSafetyRoles()
    problem = adapter.problem
    settings = replace(
        harness_settings(problem.dim, 1, seed),
        solve_budget=400,
        backbone_evals_per_run=calls_per_subproblem,
    )
    identity = {
        "solve_budget": settings.solve_budget,
        "optimizer": asdict(settings),
        "binding": adapter.identity(),
        "phase_range": [0, 2],
    }
    with begin_harness_run(
        problem,
        arm="vehicle_backbone_diagnostic",
        seed=seed,
        settings=identity,
        out=out,
    ) as run:
        if run.replay is not None:
            return run.replay
        port = StandInEvaluator(
            problem,
            solve_budget=settings.solve_budget,
            base_case_id=problem.name,
            run_id=run.source_run_id,
        )
        run.track(port.rows)
        prefix = {}

        def role_rows():
            return [adapter.role_row(row) for row in port.rows]

        def observe(request: Request) -> Evaluation:
            observation = port.evaluate(request)
            if not observation.served:
                run.observe(observation.row)
            row = adapter.role_row(observation.row)
            if request.origin in {"base", "screening", "init"}:
                prefix[row["eval_id"]] = row
            return Evaluation(row, observation.served)

        search = Search(
            observe,
            role_rows,
            base_case_id=port.base_case_id,
            spec=adapter.spec,
            settings=settings,
            record=SearchRecord(None),
            search_id=run.input_sha256,
            settings_sha256=run.settings_sha256,
            screening_metric_ids=_PROCESS_OBJECTIVES,
        )
        started = time.perf_counter()
        search.base_row()
        search.choose_kept(search.screening())
        search.initial_design()
        search.eps_pairs()
        search.freeze_reference()
        design_ended = time.perf_counter()
        result = backbone.run_backbone(
            observe,
            role_rows,
            base_case_id=port.base_case_id,
            space=search.space,
            returned_rows=tuple(prefix.values()),
            settings=settings,
        )
        backbone_ended = time.perf_counter()
        runs = [
            adapter.subproblem_report(sub, index)
            for index, sub in enumerate(result.runs, 1)
        ]
        drift = [check.evidence for sub in result.runs for check in sub.drift]
        summary = {
            "scope": "VehicleSafety through phase 2",
            "phase_2_completed": result.completed,
            "complete_four_phase_sequence": False,
            "full_sequence_holds": list(FULL_SEQUENCE_HOLDS),
            "cs4_m2_owner_question": (
                "How the cs4 M2 run ends after the fifth backbone subproblem "
                "when solve budget remains"
            ),
            "drift_check_counts": {
                "fresh": drift.count("new cold check"),
                "served": drift.count("reused E1 evidence"),
            },
            "runs": runs,
            "seed": seed,
            "wall_s": backbone_ended - started,
            "design_s": design_ended - started,
            "backbone_s": backbone_ended - design_ended,
            "prefix_eval_ids": list(prefix),
            "front_eval_ids": [row["eval_id"] for row in result.front],
            "reference_point": adapter.native_values(search.reference.values)
            if search.reference
            else None,
        }
        return run.finish(
            port.rows,
            summary,
            details={
                "binding": adapter.identity(),
                "design_prefix_end_eval_id": max(prefix),
            },
            complete=result.completed,
        )
