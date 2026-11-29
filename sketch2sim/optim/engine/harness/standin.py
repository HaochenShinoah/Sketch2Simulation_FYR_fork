"""A stand-in for E1 on the harness's analytic problems (point 14 of
``orch_decisions_m_optimizer.md``: "The harness's stand-in evaluator applies E1's
refusals: bounds, base row first, x naming exactly the candidates, and check subjects
converged and of the allowed origins").

It keeps its rows in memory (``rows``, the list the loop reads), serves a request that is
already a row (same base case and x for a search row; same origin and ``verifies`` for a
check row), raises E1's ``BudgetSpent`` when ``solve_budget`` search rows are stored, and
writes each row in E1's shape. A crashed point is a stage-1 failure with the label
``column_unconverged``; a check row of an analytic problem solves to the same values.
"""

from __future__ import annotations

import copy
from typing import Any

import numpy as np

from sketch2sim.optim.engine.harness.problems import HarnessProblem
from sketch2sim.optim.evaluator import (
    CHECK_SUBJECTS,
    SEARCH_ORIGINS,
    BudgetSpent,
    Evaluation,
    EvaluatorError,
    Request,
)

__all__ = ["CRASH_LABEL", "StandInEvaluator"]

CRASH_LABEL = "column_unconverged"
"""The stage-1 label of a crashed point."""


class StandInEvaluator:
    """E1's refusals, lookup and budget over one harness problem."""

    def __init__(
        self,
        problem: HarnessProblem,
        *,
        solve_budget: int,
        base_case_id: str = "harness",
        run_id: str = "harness",
    ) -> None:
        self.problem = problem
        self.spec = problem.spec()
        self.solve_budget = int(solve_budget)
        self.base_case_id = base_case_id
        self.run_id = run_id
        self.rows: list[dict[str, Any]] = []
        self.solves = 0

    # -- E1's refusals --------------------------------------------------------------------

    def _check(self, request: Request) -> None:
        ids = {c.id for c in self.spec.candidates}
        if set(request.x) != ids:
            raise EvaluatorError("x names exactly the candidates")
        if request.is_check:
            subject = next(
                (r for r in self.rows if r["eval_id"] == request.verifies), None
            )
            if subject is None or subject["origin"] not in SEARCH_ORIGINS:
                raise EvaluatorError("a check row checks a stored search row")
            if subject["gate"]["status"] != "ok":
                raise EvaluatorError("a failed row is not checked")
            if subject["origin"] not in CHECK_SUBJECTS[request.origin]:
                raise EvaluatorError("a check row of a subject of the wrong origin")
            if any(float(subject["x"][k]) != v for k, v in request.x.items()):
                raise EvaluatorError("a check row's x is the x of the row it checks")
            return
        for c in self.spec.candidates:
            if not c.lower <= request.x[c.id] <= c.upper:
                raise EvaluatorError(f"x[{c.id!r}] lies outside its bounds")
        has_base = any(r["origin"] == "base" for r in self.rows)
        if request.origin == "base":
            if request.x != self.spec.held:
                raise EvaluatorError("a base row's x is the initial values")
        elif not has_base:
            raise EvaluatorError("the first request on a base case is its base row")

    def _find(self, request: Request) -> dict[str, Any] | None:
        for row in self.rows:
            if request.is_check:
                if (
                    row["origin"] == request.origin
                    and row.get("verifies") == request.verifies
                ):
                    return row
            elif row["origin"] in SEARCH_ORIGINS and all(
                float(row["x"][k]) == v for k, v in request.x.items()
            ):
                return row
        return None

    # -- one evaluation -------------------------------------------------------------------

    def evaluate(self, request: Request) -> Evaluation:
        self._check(request)
        stored = self._find(request)
        if stored is not None:
            return Evaluation(row=copy.deepcopy(stored), served=True)
        searched = sum(1 for r in self.rows if r["origin"] in SEARCH_ORIGINS)
        if not request.is_check and searched >= self.solve_budget:
            raise BudgetSpent(f"{searched} search rows are stored")
        self.solves += 1
        x = np.asarray([request.x[c.id] for c in self.spec.candidates], dtype=float)
        outcome = self.problem.evaluate(x)
        ok = not outcome.crashed
        slacks, scaled = outcome.slack_maps() if ok else (None, None)
        gate = {
            "status": "ok" if ok else "failed",
            "failure_label": None if ok else CRASH_LABEL,
            "slacks": slacks,
            "scaled_slacks": scaled,
            "slack_errors": {} if ok else None,
        }
        row: dict[str, Any] = {
            "eval_id": len(self.rows) + 1,
            "run_id": self.run_id,
            "base_case_id": self.base_case_id,
            "origin": request.origin,
        }
        if request.is_check:
            row["verifies"] = request.verifies
        row.update(
            {
                "x": dict(request.x),
                "gate": gate,
                "n_solves": 1,
                "acq_s": request.acq_s,
                "metrics": outcome.metrics() if ok else None,
            }
        )
        if request.origin == "drift_check":
            row["warm_start_noise"] = False
        self.rows.append(row)
        return Evaluation(row=copy.deepcopy(row), served=False)
