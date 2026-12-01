"""The harness's single-objective runs (point 14 of ``orch_decisions_m_optimizer.md``):
the base row, a Sobol design of 2 (d + 1) points over all d variables, the ε pairs, the
frozen reference point, then phase 2 until a stop, at a budget of a given number of
evaluations per variable. The empty phase 0 exists only here: the runner calls the
shared initial design and its own qLogNEI predecessor. Production uses the four-phase
configuration of decision 17.

A run writes ``rows.jsonl``, ``summary.json`` and ``run.json`` (and E3's own
``search.json``, ``optimizer_config.json`` and ``screening.json``) into its folder,
``benchmarks/m2/<problem>/qlognei_b<budget>/seed_<k>/`` (the budget in evaluations per
variable is part of the arm's folder, so that the runs at 10 and 25 per variable never share
one). Re-entry verifies a complete record before serving it. Occupied or incomplete folders are refused.
"""

from __future__ import annotations

import math
import sys
import time
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import numpy as np

from sketch2sim.optim.engine.config import (
    _CLASSIFIER,
    E4Fields,
    OptimizerSettings,
    _config_fields,
    _design_phases,
)
from sketch2sim.optim.engine.feasibility import (
    is_feasible,
    scaled_slack,
    total_violation,
)
from sketch2sim.optim.engine.harness.problems import (
    OBJECTIVE_ID,
    HarnessProblem,
    all_problems,
)
from sketch2sim.optim.engine.harness.provenance import begin_harness_run
from sketch2sim.optim.engine.harness.results import REPORT_SEARCH_ORIGINS
from sketch2sim.optim.engine.harness.standin import StandInEvaluator
from sketch2sim.optim.engine.hypervolume import plateau
from sketch2sim.optim.engine.loop import (
    DRIFT_EVERY,
    OBJECTIVE_GAP,
    STOP_BUDGET,
    STOP_COLLAPSE,
    STOP_PLATEAU,
    ObjectiveMissing,
    Row,
    Search,
    SearchResult,
    _named,
)
from sketch2sim.optim.engine.record import SearchRecord
from sketch2sim.optim.engine.reference import from_rows, objective_value
from sketch2sim.optim.engine.rows import converged, search_rows, stage1_label
from sketch2sim.optim.engine.screening import ScreeningResult
from sketch2sim.optim.engine.space import ObjectiveSpec, SearchSpec, stream_seed
from sketch2sim.optim.engine.trust_region import (
    TrustRegion,
    box,
    choose_centre,
    eligible_rows,
    incumbent,
    is_success,
)
from sketch2sim.optim.evaluator import BudgetSpent, Request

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
    "scalar_reference",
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


def scalar_reference(problem: HarnessProblem, best: float | None) -> dict[str, Any]:
    """Describe the observed best value against this analytical problem's reference."""
    optimum = None if math.isnan(problem.optimum) else problem.optimum
    gap = None if best is None or optimum is None else best - optimum
    result = {
        "optimum": optimum,
        "gap": gap,
        "within_tolerance": gap <= BRANIN_TOLERANCE
        if problem.name.startswith("branin") and gap is not None
        else None,
    }
    if problem.name == "cstr_pid":
        result["bounds_note"] = (
            "The lab benchmark uses [-7, 7] for all 32 gains. The project's declared "
            "start is the box centre. The repository's supplied start lies outside it."
        )
    elif problem.name == "williams_otto_noisy":
        result["gap_reference"] = "noiseless constrained Williams-Otto optimum"
        result["gap_note"] = (
            "Negative gap from constraint noise."
            if gap is not None and gap < 0
            else None
        )
    else:
        return result
    result["owner_input"] = "Haochen has not set a pass mark for this benchmark."
    return result


def summarize(
    problem: HarnessProblem,
    rows: list[dict[str, Any]],
    stop: str | None,
    collapses: int,
    wall_s: float,
) -> dict[str, Any]:
    """The run's summary: best feasible value and its gap to the constrained optimum,
    the best-so-far per search row, crashes, collapses, the least violation, ``acq_s``."""
    search = [r for r in rows if r["origin"] in REPORT_SEARCH_ORIGINS]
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
        if r["origin"] in ("densify", "bayes") and r.get("acq_s") is not None
    ]
    finite_best = None if best == math.inf else best
    return {
        "problem": problem.name,
        "search_rows": len(search),
        "check_rows": len(rows) - len(search),
        "crashed_rows": sum(1 for r in search if not converged(r)),
        "feasible_rows": sum(1 for r in search if is_feasible(r)),
        "best_feasible": finite_best,
        **scalar_reference(problem, finite_best),
        "least_violation": min((v for v in violations if v is not None), default=None),
        "best_so_far": trajectory,
        "stop_rule": stop,
        "collapses": collapses,
        "acq_s_mean": sum(acq) / len(acq) if acq else None,
        "acq_s_max": max(acq) if acq else None,
        "acq_s": acq,
        "wall_s": wall_s,
    }


_PREDECESSOR_WORKBOOK = (
    "solve_budget",
    "morris_r",
    "sobol_factor",
    "hv_plateau_pct",
    "hv_window",
    "seed",
)


class _SingleObjectiveHarness(Search):
    """The parked one-objective algorithm; only the analytic harness instantiates it."""

    @staticmethod
    def _validate_spec(spec: SearchSpec) -> None:
        if len(spec.objectives) != 1:
            raise ValueError("the analytic qLogNEI harness requires one objective")

    def _validate_e1_access(self) -> None:
        """The analytic run has a harness label and a single objective."""
        self._validate_spec(self.spec)

    def choose_kept(self, result: ScreeningResult | None) -> E4Fields:
        """Only the single-objective benchmark may request its empty screening phase."""
        return self._choose_kept(result)

    def _config(self, e4: E4Fields) -> dict[str, Any]:
        return {
            **_config_fields(
                self.settings, e4, self.spec.gp_slacks, self.settings_sha256
            ),
            "engine": "single-objective analytic predecessor: screening -> sobol -> trust_region_qlognei",
            "objectives": [self.objective.id],
            "from_workbook": list(_PREDECESSOR_WORKBOOK),
            "phases": [
                *(
                    p.model_dump(mode="json")
                    for p in _design_phases(self.settings, len(e4.active_variables))
                ),
                {
                    "name": "bayes",
                    "acquisition": "qLogNEI",
                    "classifier": _CLASSIFIER,
                    "trust_region": "SCBO",
                    "q": 1,
                    "budget_solves": "remainder",
                    "normalization": (
                        "ideal-nadir frame of the archive over the base row and the rows of phases 0 and 1 "
                        "(from the converged rows when fewer than two of them are feasible; B5), frozen when "
                        "this phase starts; objectives and the reference point of search.json (objective "
                        "units) mapped into it and negated for BoTorch; slacks divided by their slack_scale; "
                        "TAC never in the loop"
                    ),
                },
            ],
        }

    def run(
        self, *, screen: bool, search_id: str | None = None, missing: Any = None
    ) -> SearchResult:
        """Run the analytic predecessor. Its benchmark has an empty screening design."""
        named = _named(missing, self.objective.id)
        if named:
            raise ObjectiveMissing(
                "the metrics engine names the objective among its gaps ("
                + "; ".join(named)
                + "): "
                + OBJECTIVE_GAP.format(objective=self.objective.id)
            )
        record = self.record
        if (
            record.get("stop_rule")
            and record.get("stop_limits") == self.settings.stop_limits()
        ):
            return SearchResult(record.get("stop_rule"), entered=False)
        if search_id is not None:
            record.set("search_id", search_id)
        record.set("seed", self.settings.seed)
        record.set("stop_limits", self.settings.stop_limits())
        record.set("stop_rule", None)
        try:
            self.base_row()
            self.choose_kept(self.screening() if screen else None)
            self.initial_design()
            self.eps_pairs()
            self.freeze_reference()
            stop = self.bayes()
        except BudgetSpent:
            stop = STOP_BUDGET
        record.set("stop_rule", stop)
        return SearchResult(
            stop, True, self.e4, self.reference, self.frame, self.events
        )

    def _training(self, search: Sequence[Row]) -> tuple[np.ndarray, ...]:
        x = self.space.unit_matrix([r["x"] for r in search])
        labels = np.asarray([stage1_label(r) for r in search], dtype=float)
        objective = np.full(len(search), np.nan)
        if self.frame is not None:
            for i, r in enumerate(search):
                value = objective_value(r, self.objective.id)
                if converged(r) and value is not None:
                    objective[i] = -self.frame.normalize(value, self.objective)
        slacks = {
            s: np.asarray(
                [
                    v if (v := scaled_slack(r, s)) is not None else np.nan
                    for r in search
                ],
                dtype=float,
            )
            for s in self.spec.gp_slacks
        }
        return x, labels, objective, slacks

    def _propose(self, index: int) -> tuple[dict[str, float], float, dict[str, Any]]:
        if self.proposer is not None:
            x, info = self.proposer(self, index)
            return x, math.nan, info
        from sketch2sim.optim.engine.acquisition import propose
        from sketch2sim.optim.engine.models import fit_models, lengthscales

        rows = self.rows()
        search = search_rows(rows, self.base_case_id)
        centre = choose_centre(eligible_rows(rows, self.base_case_id), self.objective)
        seed = stream_seed(self.settings.seed, "densify", index)
        x, labels, objective, slacks = self._training(search)
        models = fit_models(x, labels, objective, slacks, seed)
        kept_idx = self.space.kept_indices()
        centre_u = self.space.unit_inputs(centre["x"])
        scales = (
            lengthscales(models.objective, kept_idx)
            if models.objective is not None
            else None
        )
        lo_k, up_k = box(centre_u[kept_idx], self._region.length, scales)
        lower, upper = centre_u.copy(), centre_u.copy()
        lower[kept_idx], upper[kept_idx] = lo_k, up_k
        fixed = {
            i: float(centre_u[i])
            for i in range(len(centre_u))
            if i not in set(kept_idx)
        }
        # dropped variables are held at initial: their coordinate is the base row's
        held_u = self.space.unit_inputs(self.spec.held)
        for i in fixed:
            fixed[i] = float(held_u[i])
            lower[i] = upper[i] = held_u[i]
        u, value = (self.acquire or propose)(models, lower, upper, fixed, seed)
        coords = {self.space.searched[i]: float(u[i]) for i in kept_idx}
        info = {
            "centre": centre["eval_id"],
            "length": self._region.length,
            "acquisition": value,
            "models_left_out": dict(models.left_out),
        }
        return self.space.x_from_unit(coords), value, info

    def bayes(self) -> str:
        """Phase 2 until a stop; returns the stop rule (``BudgetSpent`` propagates)."""
        self._region = TrustRegion(d=len(self.space.kept))
        settings = self.settings
        start = incumbent(
            eligible_rows(self.rows(), self.base_case_id),
            self.objective,
            self.reference_value,
        ).hypervolume
        history: list[float] = []
        new_densify = 0
        index = 0
        while True:
            before = incumbent(
                eligible_rows(self.rows(), self.base_case_id),
                self.objective,
                self.reference_value,
            )
            started = self.clock()
            x, _, info = self._propose(index)
            acq_s = max(0.0, self.clock() - started)
            index += 1
            evaluation = self.evaluate(Request(x=x, origin="densify", acq_s=acq_s))
            row, served = evaluation.row, evaluation.served
            success = (not served) and is_success(
                before, row, self.objective, self.reference_value
            )
            event = self._region.record(success, served)
            self.events.append(
                {
                    "eval_id": row.get("eval_id"),
                    "served": served,
                    "success": success,
                    "event": event,
                    **info,
                }
            )
            if event == "stop":
                return STOP_COLLAPSE
            if served:
                continue
            new_densify += 1
            if self.reference is None and converged(row):
                self._set_reference(*from_rows(row, [self.objective]))
                start = 0.0
            if is_feasible(row):
                history.append(
                    incumbent(
                        eligible_rows(self.rows(), self.base_case_id),
                        self.objective,
                        self.reference_value,
                    ).hypervolume
                )
                if plateau(history, start, settings.hv_window, settings.hv_plateau_pct):
                    return STOP_PLATEAU
            if new_densify % DRIFT_EVERY == 0:
                self._drift_check()

    def _drift_check(self) -> None:
        """A drift check of the current centre, only when it is a converged row (point
        12); E1 runs the test and switches itself to cold-per-evaluation."""
        centre = choose_centre(
            eligible_rows(self.rows(), self.base_case_id), self.objective
        )
        if centre is None or not converged(centre):
            self.events.append(
                {"drift_check": "skipped: the centre is not a converged row"}
            )
            return
        evaluation = self.evaluate(
            Request(x=centre["x"], origin="drift_check", verifies=centre["eval_id"])
        )
        self.events.append(
            {
                "drift_check": evaluation.row.get("eval_id"),
                "verifies": centre["eval_id"],
                "warm_start_noise": evaluation.row.get("warm_start_noise"),
            }
        )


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
    workbook = {name: getattr(settings, name) for name in _PREDECESSOR_WORKBOOK}
    inputs = {
        "settings": workbook,
        "budget_per_variable": int(budget_per_variable),
        "screen": False,
    }
    with begin_harness_run(
        problem,
        arm=ARM,
        seed=settings.seed,
        settings=inputs,
        out=out,
        extra_files=("search.json", "optimizer_config.json", "screening.json"),
    ) as provenance:
        if provenance.replay is not None:
            return provenance.replay[1]
        standin = StandInEvaluator(problem, solve_budget=settings.solve_budget)
        provenance.track(standin.rows)

        def evaluate(request):
            result = standin.evaluate(request)
            if not result.served:
                provenance.observe(result.row)
            return result

        search = _SingleObjectiveHarness(
            evaluate,
            lambda: standin.rows,
            base_case_id=standin.base_case_id,
            spec=standin.spec,
            settings=settings,
            objective=ObjectiveSpec(OBJECTIVE_ID),
            record=SearchRecord(provenance.folder),
            screening_metric_ids=(OBJECTIVE_ID,),
            settings_sha256=provenance.settings_sha256,
        )
        started = time.perf_counter()
        result = search.run(screen=False)
        region = getattr(search, "_region", None)
        summary = summarize(
            problem,
            standin.rows,
            result.stop_rule,
            region.collapses if region else 0,
            time.perf_counter() - started,
        )
        summary["input_sha256"] = provenance.input_sha256
        summary["source_run_id"] = provenance.source_run_id
        snapshot = provenance.evidence
        provenance.finish(
            standin.rows,
            summary,
            {
                "command": list(sys.argv),
                "problem": problem_name,
                "arm": ARM,
                "seed": seed,
                "budget_per_variable": budget_per_variable,
                "settings": workbook,
                "python": snapshot["python"],
                "packages": {p: snapshot["packages"][p] for p in _PACKAGES},
                "engine_sha256": snapshot["engine_sha256"],
                "events": search.events,
            },
        )
        return summary
