"""One analytical VehicleSafety run of the production four-phase optimizer (plan §7.1)."""

from __future__ import annotations

import os
import time
from collections import Counter
from contextlib import ExitStack
from dataclasses import asdict, replace
from pathlib import Path

from sketch2sim.optim.engine import loop
from sketch2sim.optim.engine.backbone import VEHICLE_CONSTRAINT_POLICY
from sketch2sim.optim.engine.harness.backbone_arms import (
    NATIVE_AXES,
    VEHICLE_LEVELS,
    VehicleSafetyRoles,
)
from sketch2sim.optim.engine.harness.provenance import begin_harness_run
from sketch2sim.optim.engine.harness.runner import harness_settings
from sketch2sim.optim.engine.harness.standin import StandInEvaluator
from sketch2sim.optim.engine.hypervolume import hypervolume
from sketch2sim.optim.engine.record import SearchRecord
from sketch2sim.optim.engine.reference import measured_feasible
from sketch2sim.optim.engine.rows import converged, search_rows
from sketch2sim.optim.evaluator import BudgetSpent, Evaluation, search_identity
from sketch2sim.optim.settings.loader import canonical_json, settings_sha256

SOLVE_BUDGET = 400
SEEDS = range(5)


def _analytical_variables(adapter):
    """Map the published coordinates and ordinal objective roles to the A11b catalogue."""
    spec = adapter.spec
    objective_ids = [objective.id for objective in spec.objectives]
    return {
        "variables": [
            {
                "id": c.id,
                "equipment": adapter.problem.name,
                "kind": "continuous",
                "unit": "benchmark coordinate",
                "lower": c.lower,
                "upper": c.upper,
                "initial": c.initial,
                "provenance": "lit:" + adapter.problem.source,
                "confidence": 1.0,
                "class": "hard",
                "justification": "Published VehicleSafety box",
                "opposed_by": list(objective_ids) if c.searched else [],
                "hysys_handle": {
                    "object": "analytical argument",
                    "name": adapter.problem.name,
                    "member": c.id,
                },
            }
            for c in spec.candidates
        ],
        "structural_tier": [],
        "constraints": [],
        "objectives": [
            {
                "id": obj.id,
                "direction": obj.direction,
                "unit": native + " benchmark units",
            }
            for obj, native in zip(spec.objectives, NATIVE_AXES, strict=True)
        ],
    }


def _trajectory(paid, adapter, local_ref):
    """Index physical hypervolume by paid evaluations, including failed observations."""
    published = adapter.problem.literature_ref_point
    frozen = [local_ref[k] for k in NATIVE_AXES] if local_ref is not None else None
    feasible = []
    history = []
    volume = 0.0
    local = 0.0 if frozen is not None else None
    for ordinal, row in enumerate(paid, 1):
        if measured_feasible(row, adapter.problem.slack_ids):
            feasible.append([row["metrics"][key] for key in NATIVE_AXES])
            volume = hypervolume(feasible, published)
            if frozen is not None:
                local = hypervolume(feasible, frozen)
        history.append(
            {
                "paid": ordinal,
                "eval_id": row["eval_id"],
                "origin": row["origin"],
                "published_hv": volume,
                "phase_1_reference_hv": local,
            }
        )
    return history


def _budget_endpoint(trajectory, reason):
    if len(trajectory) > SOLVE_BUDGET:
        raise ValueError("analytical sequence exceeded its paid evaluation ceiling")
    if len(trajectory) == SOLVE_BUDGET:
        return {"exact_400_endpoint": trajectory[-1], "missing_400_reason": None}
    return {"exact_400_endpoint": None, "missing_400_reason": reason}


def _disposition(result, paid_count, design_complete):
    backbone = result.backbone
    if backbone is not None and not design_complete:
        raise ValueError("VehicleSafety backbone has no completed design")
    if backbone is not None and backbone.completed:
        phase = 3
    elif design_complete:
        phase = 2
    else:
        phase = 1 if result.e4 is not None else 0
    if result.stop_rule == loop.STOP_BUDGET and paid_count != SOLVE_BUDGET:
        raise ValueError("production budget stop has no matching paid row count")
    if result.stop_rule is not None:
        if result.stop_rule in (loop.STOP_PLATEAU, loop.STOP_COLLAPSE):
            if phase != 3:
                raise ValueError("phase-3 stop requires a completed backbone")
        elif result.stop_rule != loop.STOP_BUDGET:
            raise ValueError(f"unknown production stop rule: {result.stop_rule}")
        return phase, result.stop_rule
    if backbone is not None:
        reasons = [s.reason for s in backbone.runs if not s.completed]
        if reasons:
            return phase, ", ".join(reasons)
    reason = next((e["densify"] for e in result.events if "densify" in e), None)
    return phase, reason or "production search returned without a terminal stop"


def run_vehicle_sequence(
    *,
    seed: int,
    calls_per_subproblem: int,
    out: str | Path,
    constraint_policy: str | None = None,
) -> tuple:
    """Run or reopen one authenticated analytical slot in a dedicated directory."""
    if type(seed) is not int or seed not in SEEDS:
        raise ValueError("VehicleSafety sequence seeds are 0 through 4")
    if (
        type(calls_per_subproblem) is not int
        or calls_per_subproblem not in VEHICLE_LEVELS
    ):
        raise ValueError("VehicleSafety has 11, 25 or 50 native calls per subproblem")
    if out is None or not str(out).strip():
        raise ValueError("a dedicated output folder is required")
    if constraint_policy is not None:
        if constraint_policy != VEHICLE_CONSTRAINT_POLICY:
            raise ValueError("unknown VehicleSafety constraint policy")
        if seed == 0 and calls_per_subproblem in (11, 25):
            raise ValueError(
                "the two occupied seed-zero slots are excluded from this continuation"
            )
    adapter = VehicleSafetyRoles()
    problem, spec = adapter.problem, adapter.spec
    settings = replace(
        harness_settings(problem.dim, 1, seed),
        solve_budget=SOLVE_BUDGET,
        backbone_evals_per_run=calls_per_subproblem,
    )
    inputs = {
        "solve_budget": SOLVE_BUDGET,
        "optimizer": asdict(settings),
        "binding": adapter.identity(),
        "phase_range": [0, 3],
    }
    extra_files = ("execution.json",)
    if constraint_policy is not None:
        inputs["constraint_policy"] = constraint_policy
        extra_files += ("constraint_vectors.jsonl",)
    with begin_harness_run(
        problem,
        arm=f"vehicle_sequence_{calls_per_subproblem}",
        seed=seed,
        settings=inputs,
        out=out,
        extra_files=extra_files,
    ) as run:
        if run.replay is not None:
            return run.replay
        worker_pid = os.getpid()
        execution = {
            "worker_pid": worker_pid,
            "source_run_id": run.source_run_id,
            "input_sha256": run.input_sha256,
            "problem_sha256": run.problem_sha256,
            "seed": seed,
            "calls_per_subproblem": calls_per_subproblem,
            "phase_range": [0, 3],
        }
        if constraint_policy is not None:
            execution["constraint_policy"] = constraint_policy
        execution_bytes = canonical_json(execution) + b"\n"
        execution_path = run.folder / "execution.json"
        with execution_path.open("xb") as receipt:
            receipt.write(execution_bytes)
            receipt.flush()
            os.fsync(receipt.fileno())
        frozen = {**inputs, "sha256": settings_sha256(inputs)}
        variables = _analytical_variables(adapter)
        identity = search_identity(run.problem_sha256, variables, frozen)
        port = StandInEvaluator(
            problem,
            solve_budget=SOLVE_BUDGET,
            base_case_id=problem.name,
            run_id=run.source_run_id,
        )
        run.track(port.rows)
        record = SearchRecord(None)
        paid_count = 0
        acquisition = []
        served = Counter()

        def check_owner():
            if os.getpid() != worker_pid:
                raise ValueError("VehicleSafety reservation belongs to another process")

        def observe(request):
            nonlocal paid_count
            check_owner()
            timing = None
            if request.origin == "densify":
                timing = {
                    "proposal_index": len(acquisition),
                    "paid_before": paid_count,
                    "acq_s": request.acq_s,
                }
            try:
                observation = port.evaluate(request)
            except BudgetSpent:
                if timing is not None:
                    acquisition.append(
                        {**timing, "disposition": "budget_miss", "eval_id": None}
                    )
                raise
            row = observation.row
            if (
                row.get("run_id") != run.source_run_id
                or row.get("base_case_id") != problem.name
            ):
                raise ValueError(
                    "VehicleSafety observation belongs to another run or base"
                )
            if observation.served:
                served[request.origin] += 1
            else:
                run.observe(row)
                if not request.is_check:
                    paid_count += 1
            if timing is not None:
                acquisition.append(
                    {
                        **timing,
                        "disposition": "served" if observation.served else "paid",
                        "eval_id": row["eval_id"],
                    }
                )
            return Evaluation(adapter.role_row(row), observation.served)

        def role_rows():
            check_owner()
            return [adapter.role_row(row) for row in port.rows]

        started = time.perf_counter()
        vector_uses = []
        with ExitStack() as evidence:
            options = {}
            if constraint_policy is not None:
                witness_path = run.folder / "constraint_vectors.jsonl"
                journal = evidence.enter_context(witness_path.open("xb"))

                def record_vector(event):
                    check_owner()
                    entry = {
                        **event,
                        "constraint_policy": constraint_policy,
                        "source_run_id": run.source_run_id,
                        "input_sha256": run.input_sha256,
                        "seed": seed,
                        "calls_per_subproblem": calls_per_subproblem,
                    }
                    journal.write(canonical_json(entry) + b"\n")
                    journal.flush()
                    os.fsync(journal.fileno())
                    vector_uses.append(entry)

                options["_vehicle_constraint_witness"] = record_vector
            result = loop.run_search(
                observe,
                role_rows,
                base_case_id=port.base_case_id,
                spec=spec,
                settings=settings,
                record=record,
                search_id=identity.search_id,
                search_identity=identity,
                settings_sha256=frozen["sha256"],
                screening_metric_ids=tuple(o.id for o in spec.objectives),
                **options,
            )
        elapsed = time.perf_counter() - started
        check_owner()
        paid = search_rows(port.rows, problem.name)
        if len(paid) != paid_count or execution_path.read_bytes() != execution_bytes:
            raise ValueError(
                "VehicleSafety ledger or execution identity changed during the run"
            )
        design_complete = "reference_point" in record.data
        phase, reason = _disposition(result, len(paid), design_complete)
        local_ref = (
            adapter.native_values(result.reference.values) if result.reference else None
        )
        trajectory = _trajectory(paid, adapter, local_ref)
        runs = (
            [
                adapter.subproblem_report(item, index)
                for index, item in enumerate(result.backbone.runs, 1)
            ]
            if result.backbone is not None
            else []
        )
        complete = result.stop_rule is not None
        summary = {
            "scope": "VehicleSafety four-phase analytical sequence",
            "seed": seed,
            "calls_per_subproblem": calls_per_subproblem,
            "solve_budget": SOLVE_BUDGET,
            "paid": len(paid),
            "checks": len(port.rows) - len(paid),
            "served_by_origin": dict(served),
            "search_rows_by_origin": dict(Counter(row["origin"] for row in paid)),
            "failed_paid_eval_ids": [
                row["eval_id"] for row in paid if not converged(row)
            ],
            "last_phase": phase,
            "stop_rule": result.stop_rule,
            "reason": reason,
            "phase_2_completed": bool(result.backbone and result.backbone.completed),
            "complete_four_phase_sequence": complete and phase == 3,
            "prefix_complete": design_complete,
            **_budget_endpoint(trajectory, reason),
            "published_reference": dict(
                zip(NATIVE_AXES, problem.literature_ref_point, strict=True)
            ),
            "phase_1_reference": local_ref,
            "trajectory": trajectory,
            "acquisition": acquisition,
            "runs": runs,
            "wall_s": elapsed,
        }
        if constraint_policy is not None:
            if witness_path.read_bytes() != b"".join(
                canonical_json(event) + b"\n" for event in vector_uses
            ):
                raise ValueError(
                    "the VehicleSafety constraint witnesses changed during this run"
                )
            summary.update(
                constraint_policy=constraint_policy,
                constraint_vector_uses=vector_uses,
                first_constraint_vector_use=vector_uses[0] if vector_uses else None,
            )
        details = {
            "worker_pid": worker_pid,
            "binding": adapter.identity(),
            "variables": variables,
            "search": record.data,
            "optimizer_config": record.memory_config,
            "events": result.events,
        }
        if design_complete:
            details["design_prefix_end_eval_id"] = max(
                row["eval_id"]
                for row in paid
                if row["origin"] in {"base", "screening", "init"}
            )
        return run.finish(port.rows, summary, details, complete=complete)
