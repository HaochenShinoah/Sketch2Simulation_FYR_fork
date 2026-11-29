"""E3's loop driver: one engine in one order (plan section 5, row E3; plan 7.1; points 3,
12 and 13 of ``orch_decisions_m_optimizer.md``, 2026-11-28, auto mode, for Haochen's
confirmation).

:func:`run_search` takes E1's ``evaluate`` (``Evaluator.evaluate``, or a stand-in) and a
callable that returns the live ``Evaluator.ledger.rows``, read only: E3 never opens a
``Ledger``, never builds an ``Evaluator`` and never changes a row. It runs the base row,
phase 0 (Morris), E4's default, phase 1 (Sobol over the kept variables), the ``eps_pair``
rows right after phase 1 (B6), freezes the reference point and the frame, and runs phase
2 until a stop. ``BudgetSpent`` ends the loop with the rule ``solve_budget``; every other
exception passes through to the caller's error exit. A served proposal is a trust-region
failure (B4). ``acq_s`` is timed on ``bayes`` rows only (the models' fit, the classifier
and the acquisition's optimization).

The search never runs on a null objective (the orchestrator's request of 2026-11-28,
22:02): a converged search row whose objective is ``null`` is a settings gap, and the
first one raises :class:`ObjectiveMissing` before any model is fitted (in phases 0 and 1
it is the error exit before phase 2); when the caller passes the metrics engine's
``missing`` and it names the objective, :func:`run_search` refuses before the first
solve. A row that failed stage 1 carries no objective by design and does not count, so
the feasibility-only search of A13 and B5 (few feasible rows or none) stays.

The phases are methods of :class:`Search`, so that the harness's single-objective runs
can call phase 1 and phase 2 directly (point 14: their empty phase 0 exists only in the
harness runner, never in ``optimizer_config.json`` or a setting).
"""

from __future__ import annotations

import math
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

import numpy as np

from sketch2sim.optim.engine.config import (
    E4Fields,
    OptimizerSettings,
    build_config,
    check_runnable,
    default_e4,
)
from sketch2sim.optim.engine.designs import morris_trajectories, sobol_points
from sketch2sim.optim.engine.feasibility import is_feasible, scaled_slack
from sketch2sim.optim.engine.hypervolume import plateau
from sketch2sim.optim.engine.record import SearchRecord
from sketch2sim.optim.engine.reference import (
    Frame,
    ReferencePoint,
    from_rows,
    objective_value,
    search_reference,
)
from sketch2sim.optim.engine.rows import converged, search_rows, stage1_label
from sketch2sim.optim.engine.screening import (
    RECORDED_EXTRAS,
    SCREENING_METRICS,
    Metric,
    ScreeningResult,
    one_signed,
    screen,
    screening_metrics,
)
from sketch2sim.optim.engine.space import ObjectiveSpec, SearchSpec, Space, stream_seed
from sketch2sim.optim.engine.trust_region import (
    TrustRegion,
    box,
    choose_centre,
    eligible_rows,
    incumbent,
    is_success,
)
from sketch2sim.optim.evaluator import BudgetSpent, Evaluation, Request

__all__ = [
    "DRIFT_EVERY",
    "OBJECTIVE_GAP",
    "STOP_BUDGET",
    "STOP_COLLAPSE",
    "STOP_PLATEAU",
    "ObjectiveMissing",
    "Search",
    "SearchResult",
    "random_proposer",
    "run_search",
]

STOP_BUDGET = "solve_budget"
STOP_PLATEAU = "plateau"
STOP_COLLAPSE = "collapse with no new row"
"""The three stops (plan 7.1, "Stopping"; the M2 cell), recorded in ``search.json``."""

DRIFT_EVERY = 25
"""A drift check after every 25th new ``bayes`` row (plan 7.1, "Warm-start drift")."""

Row = Mapping[str, Any]

OBJECTIVE_GAP = (
    "the search does not run on a null objective: a converged row without {objective} is "
    "a settings gap (the metrics engine computes no {objective}), not a search condition"
)
"""The refusal of a null objective (the orchestrator's request of 2026-11-28, 22:02, from
``orch_decisions_k_e2_part2.md``): the run reaches the error exit, naming the metric."""


class ObjectiveMissing(ValueError):
    """The objective is null on a converged row, or the metrics engine names it among its
    gaps: the error exit, never a search on nulls. A row that failed stage 1 carries no
    objective by design and does not count (the feasibility-only search of A13 and B5)."""


def _named(missing: Any, metric: str) -> list[str]:
    """What the metrics engine's ``missing`` says of ``metric``: a mapping keyed by metric
    id, or an iterable of metric ids or of "metric: reason" strings."""
    if missing is None:
        return []
    if isinstance(missing, Mapping):
        return [f"{metric}: {missing[metric]}"] if metric in missing else []
    if isinstance(missing, str):
        missing = [missing]
    return [str(m) for m in missing if str(m).split(":", 1)[0].strip() == metric]


@dataclass
class SearchResult:
    """How a search ended, and what it recorded."""

    stop_rule: str | None
    entered: bool
    e4: E4Fields | None = None
    reference: ReferencePoint | None = None
    frame: Frame | None = None
    events: list[dict[str, Any]] = field(default_factory=list)


class Search:
    """One search over one base case: the phases as methods, the state between them."""

    def __init__(
        self,
        evaluate: Callable[[Request], Evaluation],
        rows: Callable[[], Sequence[Row]],
        *,
        base_case_id: str,
        spec: SearchSpec,
        settings: OptimizerSettings,
        objective: ObjectiveSpec,
        record: SearchRecord,
        settings_sha256: str = "…",
        screening_metric_ids: Sequence[str] = SCREENING_METRICS,
        clock: Callable[[], float] = time.perf_counter,
        acquire: Callable[..., tuple[np.ndarray, float]] | None = None,
        proposer: Callable[[Search, int], tuple[dict[str, float], dict[str, Any]]]
        | None = None,
    ) -> None:
        if objective.id not in [o.id for o in spec.objectives]:
            raise ValueError(f"{objective.id!r} is not an objective of the search")
        self.evaluate = evaluate
        self.rows = rows
        self.base_case_id = base_case_id
        self.spec = spec
        self.settings = settings
        self.objective = objective
        self.record = record
        self.settings_sha256 = settings_sha256
        self.screening_metric_ids = tuple(screening_metric_ids)
        self.clock = clock
        self.acquire = acquire
        self.proposer = proposer
        self.space = Space(spec)
        self.e4: E4Fields | None = None
        self.reference: ReferencePoint | None = None
        self.frame: Frame | None = None
        self.events: list[dict[str, Any]] = []

    # -- the base row and phase 0 ---------------------------------------------------------

    def _search_row(self, request: Request) -> Evaluation:
        """Evaluate a search request and refuse a converged row whose objective is null
        (:class:`ObjectiveMissing`); a failed row passes."""
        evaluation = self.evaluate(request)
        row = evaluation.row
        if converged(row) and objective_value(row, self.objective.id) is None:
            raise ObjectiveMissing(
                f"row {row.get('eval_id')} ({row.get('origin')}): "
                + OBJECTIVE_GAP.format(objective=self.objective.id)
            )
        return evaluation

    def base_row(self) -> Row:
        """The base row: every candidate at its ``initial`` (A13a)."""
        return self._search_row(Request(x=self.spec.held, origin="base")).row

    def screening(self) -> ScreeningResult:
        """Phase 0: r Morris trajectories over the searched candidates (point 6)."""
        searched = self.spec.searched
        linear = Space(self.spec)
        trajectories = morris_trajectories(
            len(searched),
            self.settings.morris_r,
            stream_seed(self.settings.seed, "morris"),
        )
        rows = []
        for trajectory in trajectories:
            these = []
            for point in trajectory.points:
                x = linear.x_from_unit(point, ids=searched)
                these.append(self._search_row(Request(x=x, origin="screening")).row)
            rows.append(these)
        metrics = screening_metrics(self.spec.purity_min, self.screening_metric_ids)
        extras = [Metric(m) for m in RECORDED_EXTRAS] + [
            Metric(o.id) for o in self.spec.objectives
        ]
        return screen(trajectories, rows, searched, metrics, extras)

    def choose_kept(self, result: ScreeningResult | None) -> E4Fields:
        """E4's two fields: stored ones are reused (A5); else the default (point 5). Writes
        ``search.json``, ``screening.json`` and ``optimizer_config.json``."""
        stored = self.record.get("e4")
        e4 = E4Fields.from_json(stored) if stored else default_e4(result, self.spec)
        self.e4 = e4
        self.space = Space(
            self.spec,
            kept=e4.active_variables,
            log=frozenset(k for k, v in e4.scaling.items() if v == "log"),
        )
        self.record.set("e4", e4.as_json())
        self.record.write_screening(self._screening_json(result))
        config = build_config(
            self.settings,
            e4,
            [self.objective.id],
            self.spec.gp_slacks,
            self.settings_sha256,
        )
        check_runnable(config)
        self.record.write_config(config.model_dump(mode="json"))
        return e4

    def _screening_json(self, result: ScreeningResult | None) -> dict[str, Any]:
        out: dict[str, Any] = {
            "not_searched": list(self.spec.not_searched),
            "kept": list(self.space.kept),
            "rules": dict(self.e4.rules) if self.e4 else {},
        }
        if result is None:
            out["phase_0"] = "empty (harness)"
            return out
        flags = {}
        for v in self.space.kept:
            value, reason = one_signed(result, v, self.spec.objectives)
            flags[v] = {"one_signed": value, "reason": reason}
        out.update(
            {
                "r": result.r,
                "metrics_used": list(result.usable),
                "metrics_skipped": dict(result.skipped),
                "ranges": dict(result.ranges),
                "variables": {
                    v: {
                        "effects_survived": result.survived[v],
                        "mu_star": dict(result.mu_star[v]),
                        "normalized_mu_star": dict(result.normalized[v]),
                        "score": result.score[v],
                        "kept": v in self.space.kept,
                        **flags.get(v, {}),
                    }
                    for v in result.variables
                },
                "trajectories": [list(ids) for ids in result.trajectory_eval_ids],
            }
        )
        return out

    # -- phase 1, the check rows after it, and the frozen point ---------------------------

    def initial_design(self) -> list[Row]:
        """Phase 1: ``sobol_factor`` x (d + 1) Sobol points over the kept variables."""
        kept = self.space.kept
        n = self.settings.sobol_factor * (len(kept) + 1)
        points = sobol_points(n, len(kept), stream_seed(self.settings.seed, "sobol"))
        return [
            self._search_row(Request(x=self.space.x_from_unit(p), origin="init")).row
            for p in points
        ]

    def _phase_rows(self) -> list[Row]:
        rows = list(self.rows())
        bayes = [r["eval_id"] for r in rows if r.get("origin") == "bayes"]
        cut = min(bayes) if bayes else math.inf
        return [
            r
            for r in search_rows(rows, self.base_case_id, ("base", "screening", "init"))
            if r["eval_id"] < cut
        ]

    def eps_pairs(self) -> None:
        """One ``eps_pair`` row per converged row of phases 0 and 1 and the base row, in
        ``eval_id`` order (B6; point 12)."""
        for row in sorted(self._phase_rows(), key=lambda r: r["eval_id"]):
            if converged(row):
                self.evaluate(
                    Request(x=row["x"], origin="eps_pair", verifies=row["eval_id"])
                )

    def freeze_reference(self) -> None:
        """The reference point and the frame when phase 1 ends (point 13). With no
        converged row of phases 0 and 1, a re-entered search keeps the point its phase 2
        set: the first converged ``bayes`` row already stored sets both, as it did."""
        rows = self.rows()
        point, frame = search_reference(rows, self.base_case_id, [self.objective])
        if point is None:
            stored = [
                r
                for r in search_rows(rows, self.base_case_id, ("bayes",))
                if converged(r)
            ]
            if stored:
                first = min(stored, key=lambda r: r["eval_id"])
                point, frame = from_rows(first, [self.objective])
        self._set_reference(point, frame)

    def _set_reference(self, point: ReferencePoint | None, frame: Frame | None) -> None:
        self.reference, self.frame = point, frame
        absent = {"absent": "no converged row"}
        self.record.set("reference_point", point.as_json() if point else absent)
        self.record.set("frame", frame.as_json() if frame else absent)

    @property
    def reference_value(self) -> float | None:
        return (
            None if self.reference is None else self.reference.values[self.objective.id]
        )

    # -- phase 2 --------------------------------------------------------------------------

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

    def region_box(self) -> tuple[Mapping[str, Any], np.ndarray, np.ndarray]:
        """The current centre row and the trust region's box over the kept variables,
        without lengthscales (the random proposer's box)."""
        rows = self.rows()
        centre = choose_centre(eligible_rows(rows, self.base_case_id), self.objective)
        centre_u = self.space.unit_inputs(centre["x"])[self.space.kept_indices()]
        lo, up = box(centre_u, self._region.length)
        return centre, lo, up

    def _propose(self, index: int) -> tuple[dict[str, float], float, dict[str, Any]]:
        if self.proposer is not None:
            x, info = self.proposer(self, index)
            return x, math.nan, info
        from sketch2sim.optim.engine.acquisition import propose
        from sketch2sim.optim.engine.models import fit_models, lengthscales

        rows = self.rows()
        search = search_rows(rows, self.base_case_id)
        centre = choose_centre(eligible_rows(rows, self.base_case_id), self.objective)
        seed = stream_seed(self.settings.seed, "bayes", index)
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
        new_bayes = 0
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
            evaluation = self._search_row(Request(x=x, origin="bayes", acq_s=acq_s))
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
            new_bayes += 1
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
            if new_bayes % DRIFT_EVERY == 0:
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


def run_search(
    evaluate: Callable[[Request], Evaluation],
    rows: Callable[[], Sequence[Row]],
    *,
    base_case_id: str,
    spec: SearchSpec,
    settings: OptimizerSettings,
    objective: ObjectiveSpec,
    record: SearchRecord,
    search_id: str | None = None,
    settings_sha256: str = "…",
    screening_metric_ids: Sequence[str] = SCREENING_METRICS,
    clock: Callable[[], float] = time.perf_counter,
    acquire: Callable[..., tuple[np.ndarray, float]] | None = None,
    proposer: Callable[[Search, int], tuple[dict[str, float], dict[str, Any]]]
    | None = None,
    missing: Any = None,
) -> SearchResult:
    """The whole sequence (plan 7.1): base row, Morris, E4's default, Sobol, the ε pairs,
    the frozen point, phase 2, a stop. A finished search whose stop limits are unchanged
    is not entered again (A12c)."""
    named = _named(missing, objective.id)
    if named:  # before the first solve
        raise ObjectiveMissing(
            "the metrics engine names the objective among its gaps ("
            + "; ".join(named)
            + "): "
            + OBJECTIVE_GAP.format(objective=objective.id)
        )
    if record.get("stop_rule") and record.get("stop_limits") == settings.stop_limits():
        return SearchResult(record.get("stop_rule"), entered=False)
    search = Search(
        evaluate,
        rows,
        base_case_id=base_case_id,
        spec=spec,
        settings=settings,
        objective=objective,
        record=record,
        settings_sha256=settings_sha256,
        screening_metric_ids=screening_metric_ids,
        clock=clock,
        acquire=acquire,
        proposer=proposer,
    )
    if search_id is not None:
        record.set("search_id", search_id)
    record.set("seed", settings.seed)
    record.set("stop_limits", settings.stop_limits())
    record.set("stop_rule", None)
    try:
        search.base_row()
        result = search.screening()
        search.choose_kept(result)
        search.initial_design()
        search.eps_pairs()
        search.freeze_reference()
        stop = search.bayes()
    except BudgetSpent:
        stop = STOP_BUDGET
    record.set("stop_rule", stop)
    return SearchResult(
        stop, True, search.e4, search.reference, search.frame, search.events
    )


def random_proposer(
    search: Search, index: int
) -> tuple[dict[str, float], dict[str, Any]]:
    """A seeded random proposer inside the trust region's box (the brief's "harness
    runner with a seeded random proposer"): uniform over the box of the kept variables,
    the dropped ones held. A test and a baseline, never the engine's phase 2."""
    centre, lo, up = search.region_box()
    rng = np.random.default_rng(stream_seed(search.settings.seed, "bayes", index))
    u = lo + rng.random(lo.shape) * (up - lo)
    coords = dict(zip(search.space.kept, (float(v) for v in u), strict=True))
    info = {
        "centre": centre["eval_id"],
        "length": search._region.length,
        "proposer": "random",
    }
    return search.space.x_from_unit(coords), info
