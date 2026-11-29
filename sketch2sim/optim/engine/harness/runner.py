"""The harness's single-objective runs (point 14 of ``orch_decisions_m_optimizer.md``):
the base row, a Sobol design of 2 (d + 1) points over all d variables, the ε pairs, the
frozen reference point, then phase 2 until a stop, at a budget of a given number of
evaluations per variable. The empty phase 0 exists only here: the runner calls the
phase 1 and phase 2 methods of :class:`~sketch2sim.optim.engine.loop.Search` directly.

A run writes ``rows.jsonl``, ``summary.json`` and ``run.json`` (and E3's own
``search.json``, ``optimizer_config.json`` and ``screening.json``) into its folder,
``benchmarks/m2/<problem>/qlognei_b<budget>/seed_<k>/`` (the budget in evaluations per
variable is part of the arm's folder, so that the runs at 10 and 25 per variable never share
one). A run refuses a folder that already holds a run's files.
"""

from __future__ import annotations

import hashlib
import json
import math
import platform
import sys
import time
from importlib import metadata
from pathlib import Path
from typing import Any

from sketch2sim.optim.engine.config import OptimizerSettings
from sketch2sim.optim.engine.feasibility import is_feasible, total_violation
from sketch2sim.optim.engine.harness.problems import (
    OBJECTIVE_ID,
    HarnessProblem,
    all_problems,
)
from sketch2sim.optim.engine.harness.standin import StandInEvaluator
from sketch2sim.optim.engine.loop import STOP_BUDGET, Search
from sketch2sim.optim.engine.record import SearchRecord, write_json_atomic
from sketch2sim.optim.engine.reference import objective_value
from sketch2sim.optim.engine.rows import converged
from sketch2sim.optim.engine.space import ObjectiveSpec
from sketch2sim.optim.evaluator import SEARCH_ORIGINS, BudgetSpent

__all__ = [
    "ARM",
    "BRANIN_TOLERANCE",
    "RUN_FILES",
    "arm_folder",
    "single_objective_problems",
    "HARNESS_MORRIS_R",
    "HARNESS_SOBOL_FACTOR",
    "harness_settings",
    "run_single_objective",
    "summarize",
]

ARM = "qlognei"
"""The arm of the single-objective runs; its folder carries the budget (:func:`arm_folder`)."""

BRANIN_TOLERANCE = 0.05
"""Point 14: on Branin, "the best feasible value within 0.05 of 0.397887 on each seed" at
25 evaluations per variable (the summary's ``within_tolerance``)."""

RUN_FILES: tuple[str, ...] = (
    "rows.jsonl",
    "summary.json",
    "run.json",
    "search.json",
    "optimizer_config.json",
    "screening.json",
)
"""The files of one run: a folder holding any of them is refused."""


def arm_folder(budget_per_variable: int) -> str:
    """The arm's folder name: the arm and the budget, ``qlognei_b25``."""
    return f"{ARM}_b{int(budget_per_variable)}"


def single_objective_problems() -> dict[str, Any]:
    """The harness problems with one objective (the single-objective runs' choices)."""
    return {k: p for k, p in all_problems().items() if len(p.spec().objectives) == 1}


"""The arm of the single-objective runs."""

HARNESS_MORRIS_R = 10
HARNESS_SOBOL_FACTOR = 2
"""The workbook's shipped values (schemas section 10), used by the harness."""

_PACKAGES = (
    "numpy",
    "scipy",
    "torch",
    "botorch",
    "gpytorch",
    "linear_operator",
    "SALib",
)


def harness_settings(d: int, budget_per_variable: int, seed: int) -> OptimizerSettings:
    """The optimizer settings of one run: a budget of ``budget_per_variable`` x d search
    rows and the workbook's shipped values otherwise."""
    return OptimizerSettings(
        solve_budget=int(budget_per_variable) * int(d),
        morris_r=HARNESS_MORRIS_R,
        sobol_factor=HARNESS_SOBOL_FACTOR,
        hv_plateau_pct=1.0,
        hv_window=30,
        seed=int(seed),
    )


def summarize(
    problem: HarnessProblem,
    rows: list[dict[str, Any]],
    stop: str | None,
    collapses: int,
    wall_s: float,
) -> dict[str, Any]:
    """The run's summary: best feasible value and its gap to the constrained optimum,
    the best-so-far per search row, crashes, collapses, the least violation, ``acq_s``."""
    search = [r for r in rows if r["origin"] in SEARCH_ORIGINS]
    best, trajectory = math.inf, []
    for r in search:
        value = objective_value(r, OBJECTIVE_ID)
        if is_feasible(r) and value is not None:
            best = min(best, value)
        trajectory.append(None if best == math.inf else best)
    violations = [total_violation(r) for r in search if converged(r)]
    acq = [
        r["acq_s"]
        for r in search
        if r["origin"] == "bayes" and r.get("acq_s") is not None
    ]
    finite_best = None if best == math.inf else best
    return {
        "problem": problem.name,
        "search_rows": len(search),
        "check_rows": len(rows) - len(search),
        "crashed_rows": sum(1 for r in search if not converged(r)),
        "feasible_rows": sum(1 for r in search if is_feasible(r)),
        "best_feasible": finite_best,
        "optimum": None if math.isnan(problem.optimum) else problem.optimum,
        "gap": None
        if finite_best is None or math.isnan(problem.optimum)
        else finite_best - problem.optimum,
        "within_tolerance": None
        if not problem.name.startswith("branin")
        or finite_best is None
        or math.isnan(problem.optimum)
        else finite_best - problem.optimum <= BRANIN_TOLERANCE,
        "least_violation": min((v for v in violations if v is not None), default=None),
        "best_so_far": trajectory,
        "stop_rule": stop,
        "collapses": collapses,
        "acq_s_mean": sum(acq) / len(acq) if acq else None,
        "acq_s_max": max(acq) if acq else None,
        "acq_s": acq,
        "wall_s": wall_s,
    }


def _code_sha256() -> dict[str, str]:
    root = Path(__file__).resolve().parents[1]
    return {
        str(p.relative_to(root)).replace("\\", "/"): hashlib.sha256(
            p.read_bytes()
        ).hexdigest()
        for p in sorted(root.rglob("*.py"))
    }


def run_single_objective(
    problem_name: str,
    seed: int,
    budget_per_variable: int,
    out: str | Path | None = None,
) -> dict[str, Any]:
    """One single-objective run; writes its files into ``out`` when given."""
    problems = single_objective_problems()
    if problem_name not in problems:
        raise ValueError(f"{problem_name!r} is not a single-objective harness problem")
    problem = problems[problem_name]
    settings = harness_settings(problem.dim, budget_per_variable, seed)
    standin = StandInEvaluator(problem, solve_budget=settings.solve_budget)
    folder = None if out is None else Path(out)
    if folder is not None:
        used = [name for name in RUN_FILES if (folder / name).exists()]
        if used:
            raise FileExistsError(f"{folder} already holds a run ({', '.join(used)})")
        folder.mkdir(parents=True, exist_ok=True)
    record = SearchRecord(folder)
    search = Search(
        standin.evaluate,
        lambda: standin.rows,
        base_case_id=standin.base_case_id,
        spec=standin.spec,
        settings=settings,
        objective=ObjectiveSpec(OBJECTIVE_ID),
        record=record,
        screening_metric_ids=(OBJECTIVE_ID,),
    )
    record.set("seed", settings.seed)
    record.set("stop_limits", settings.stop_limits())
    started = time.perf_counter()
    try:
        search.base_row()
        search.choose_kept(None)
        search.initial_design()
        search.eps_pairs()
        search.freeze_reference()
        stop = search.bayes()
    except BudgetSpent:
        stop = STOP_BUDGET
    wall = time.perf_counter() - started
    record.set("stop_rule", stop)
    region = getattr(search, "_region", None)
    summary = summarize(
        problem, standin.rows, stop, region.collapses if region else 0, wall
    )
    if folder is not None:
        with open(folder / "rows.jsonl", "w", encoding="utf-8", newline="\n") as handle:
            for row in standin.rows:
                handle.write(json.dumps(row, ensure_ascii=True) + "\n")
        write_json_atomic(folder / "summary.json", summary)
        write_json_atomic(
            folder / "run.json",
            {
                "command": sys.argv,
                "problem": problem_name,
                "arm": ARM,
                "seed": seed,
                "budget_per_variable": budget_per_variable,
                "settings": settings.__dict__,
                "python": platform.python_version(),
                "packages": {p: metadata.version(p) for p in _PACKAGES},
                "engine_sha256": _code_sha256(),
                "events": search.events,
            },
        )
    return summary
