"""The NSGA-II arm of the M2 harness: pymoo's NSGA-II on a harness problem, with exactly
``n_evals`` evaluations, one row per evaluation and the runner's three files.

Sources: plan 7.1, the engine table's row "baselines": "pymoo **NSGA-II** (population
40–60, feasibility-first survival) and random search, at equal solve budget and at equal
wall time"; plan 7.1, "Before HYSYS (M2 first week)": decision 11's LaMOO test runs
"against plain qLogNEHVI and NSGA-II"; plan 7.1, after the cost table: "The M2 harness
measures acquisition time versus the number of points for qLogNEHVI and NSGA-II"; points
1, 2, 13, 14 and 15 of ``orch_decisions_m_optimizer.md`` with Haochen's "Yes, install" of
2026-11-28 (pymoo 0.6.2 with moocore 0.3.2); NSGA-II is Deb, Pratap, Agarwal and
Meyarivan (2002), IEEE TEVC 6(2), 182-197; pymoo 0.6.2's own source for its defaults
(``pymoo/algorithms/moo/nsga2.py``, ``core/survival.py``, ``core/individual.py``).

Rules:

* **The problem.** Any object of the harness protocol (``problems.py``): ``name``,
  ``dim``, ``optimum``, ``spec()`` (the candidates, the objectives, the slack ids
  ``gp_slacks``) and ``evaluate(x) -> Outcome``. Every objective is minimized: a ``max``
  objective is refused. A converged outcome gives exactly the spec's slack ids in
  ``slacks`` and ``scaled_slacks``, every objective id in its metrics, and only finite
  numbers; anything else is refused (``ValueError``), since a harness problem is
  analytic.
* **The unit cube.** pymoo searches u in [0, 1]^d over the searched candidates; each u is
  mapped to x through :func:`~sketch2sim.optim.engine.space.to_x` on the candidate's
  bounds (linear); a candidate that is not searched stays at its ``initial``.
* **Constraints, feasibility first.** pymoo meets a constraint at G <= 0 and sums
  max(0, G) into its violation CV; a point is feasible at CV = 0 (``core/individual.py``).
  A converged point's slack s becomes G = -(scaled slack), capped at
  :data:`FAILED_VIOLATION`, and one more column, the crash column, is 0. A crashed point
  (``Outcome(crashed=True)``) gets every G, the crash column included, at
  :data:`FAILED_VIOLATION` and every objective at :data:`FAILED_OBJECTIVE`. Its CV,
  (n + 1) x FAILED_VIOLATION for n slacks, exceeds every converged point's (at most
  n x FAILED_VIOLATION), so pymoo's default survival (``RankAndCrowding``: the feasible
  points first, by rank and crowding, then the infeasible ones by ascending CV,
  ``core/survival.py``) and its binary tournament (CV first) rank a crashed point below
  every converged point; the crash column keeps that true on a problem without slacks.
* **The algorithm.** pymoo's ``NSGA2`` with :data:`POP_SIZE` = 50 (the plan's 40–60),
  ``n_offsprings`` = the population, its defaults passed by name (:data:`SBX_ETA`,
  :data:`SBX_PROB`, :data:`PM_ETA`), binary tournament, rank-and-crowding survival and
  duplicate elimination as pymoo ships them.
* **The base point first** (:data:`BASE_FIRST`). The initial population is pymoo's
  ``FloatRandomSampling`` with its first member replaced by the base point (``to_u`` of
  every ``initial``), so this arm starts at the base row like every arm of the harness;
  ``base_first=False`` keeps pymoo's sampling unchanged.
* **Exactly n_evals.** Generations of ``pop_size`` points run until fewer evaluations
  remain; the last generation is cut to its first ``n_evals - done`` members in pymoo's
  order (the initial one when ``n_evals < pop_size``), evaluated and told as it is. A
  mating that yields no new offspring (pymoo's duplicate elimination) ends the run early
  with :data:`STOP_NO_OFFSPRING`; otherwise the stop is :data:`STOP_BUDGET`.
* **The seed.** pymoo's own generator, ``numpy.random.default_rng(seed)``, is the only
  source of random numbers, so a seed repeats every row; only the times differ.
* **Rows.** One per evaluation in E1's row shape as the stand-in writes it, with origin
  :data:`ORIGIN` (a harness-only label: these rows never go through E1 or the stand-in),
  ``eval_id`` 1, 2, ... in evaluation order, ``run_id`` and ``base_case_id``
  :data:`RUN_ID` and :data:`BASE_CASE_ID`, ``n_solves`` :data:`N_SOLVES`, a crashed point
  a stage-1 failure with the stand-in's label, and ``acq_s`` = the pymoo time of its
  generation (``ask``, the sampling or mating, plus ``tell``, the survival; the
  evaluations left out) over the generation's size.
* **The summary.** After each evaluation, the hypervolume of the feasible rows so far
  (E1's ``is_feasible``) with :func:`~sketch2sim.optim.engine.harness.results.
  multi_objective_hypervolume` (moocore), against the problem's published reference point
  (its attribute ``literature_ref_point``, as ``multiobjective.py`` names BoTorch's
  ``_ref_point``; absent or empty: none) and against a reference passed in (point 13's
  pooled point is computed after the runs and passed in); the problem's
  ``literature_max_hv`` beside them; the best feasible value per objective; the crashed,
  converged and feasible counts; each generation's size, wall time and pymoo time; the
  run's non-dominated feasible rows and the final population's first front (feasible
  members of rank 0). :func:`hypervolume_after_each` recomputes a curve from the stored
  rows against any reference (point 13: "reported hypervolume curves are computed after
  the runs from the stored rows"), since ``results.hypervolume_curve`` and
  ``results.pooled_reference`` take E1's origins only.
* **Files** (point 2). ``rows.jsonl``, ``summary.json`` and ``run.json`` (seed, pop size,
  n_evals, the operators, the constants, package versions) into ``out`` when given; the
  command line's default is ``benchmarks/m2/<problem>/nsga2/seed_<k>/``.

numpy at module level; pymoo (and moocore, through the results module) inside the
functions that need them.
"""

from __future__ import annotations

import argparse
import json
import math
import numbers
import sys
import time
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from sketch2sim.optim.engine.feasibility import is_feasible
from sketch2sim.optim.engine.harness.provenance import begin_harness_run
from sketch2sim.optim.engine.harness.results import multi_objective_hypervolume
from sketch2sim.optim.engine.harness.standin import CRASH_LABEL
from sketch2sim.optim.engine.reference import objective_value
from sketch2sim.optim.engine.space import SearchSpec, to_u, to_x

__all__ = [
    "ARM",
    "BASE_CASE_ID",
    "BASE_FIRST",
    "FAILED_OBJECTIVE",
    "FAILED_VIOLATION",
    "MIN_POP_SIZE",
    "N_SOLVES",
    "ORIGIN",
    "PACKAGES",
    "PM_ETA",
    "POP_SIZE",
    "PUBLISHED_MAX_HV_ATTRIBUTE",
    "PUBLISHED_REFERENCE_ATTRIBUTE",
    "RUN_ID",
    "SBX_ETA",
    "SBX_PROB",
    "STOP_BUDGET",
    "STOP_NO_OFFSPRING",
    "Nsga2Run",
    "hypervolume_after_each",
    "main",
    "objectives_and_constraints",
    "run_nsga2",
]

ARM = "nsga2"
"""The arm's name in ``benchmarks/m2/<problem>/<arm>/seed_<k>/`` (point 2)."""

ORIGIN = "nsga2"
"""The origin of this arm's rows: a harness-only label, none of E1's seven origins."""

POP_SIZE = 50
"""The population (plan 7.1: "population 40–60"; the middle of the range)."""

MIN_POP_SIZE = 2
"""The smallest population: pymoo's binary tournament draws two parents."""

FAILED_VIOLATION = 1.0e6
"""Every G of a crashed point, and the cap of a converged point's G."""

FAILED_OBJECTIVE = 1.0e6
"""Every objective of a crashed point in pymoo (never in a row): the survival reads only
the CV of an infeasible point, so the value only has to be finite."""

SBX_ETA = 15.0
SBX_PROB = 0.9
PM_ETA = 20.0
"""pymoo 0.6.2's NSGA2 defaults, ``SBX(eta=15, prob=0.9)`` and ``PM(eta=20)``
(``pymoo/algorithms/moo/nsga2.py``), passed by name so that ``run.json`` states them."""

BASE_FIRST = True
"""The base point is the first member of the initial population."""

RUN_ID = "harness"
BASE_CASE_ID = "harness"
"""The stand-in's ``run_id`` and ``base_case_id`` (``standin.py``)."""

N_SOLVES = 1
"""An analytic problem solves once per evaluation."""

STOP_BUDGET = "n_evals"
STOP_NO_OFFSPRING = "no_new_offspring"
"""The stop of a run: ``n_evals`` evaluations, or a mating with no new offspring."""

PUBLISHED_REFERENCE_ATTRIBUTE = "literature_ref_point"
PUBLISHED_MAX_HV_ATTRIBUTE = "literature_max_hv"
"""A problem's published reference point and maximum hypervolume, under the names of
``multiobjective.py`` (BoTorch's ``_ref_point`` and ``_max_hv``)."""

PACKAGES = ("numpy", "scipy", "pymoo", "moocore")
"""The packages whose versions ``run.json`` records."""

_EVAL_ID = "eval_id"
"""The key that carries a row's ``eval_id`` onto pymoo's individuals."""

_CURVES = (
    "hv_published",
    "hv_passed",
    "generation_sizes",
    "generation_s",
    "generation_acq_s",
    "front_eval_ids",
    "final_front_eval_ids",
)
"""The summary's lists, left out of the command line's printout."""


@dataclass(frozen=True)
class Nsga2Run:
    """One run: its rows, ``summary.json`` and ``run.json``."""

    rows: list[dict[str, Any]]
    summary: dict[str, Any]
    run: dict[str, Any]


# -- one outcome --------------------------------------------------------------------------


@dataclass(frozen=True)
class _Values:
    crashed: bool
    slacks: dict[str, float] | None = None
    scaled: dict[str, float] | None = None
    metrics: dict[str, float] | None = None


def _finite(value: Any, what: str) -> float:
    if isinstance(value, bool) or not isinstance(value, numbers.Real):
        raise ValueError(f"{what} must be a real number, not {value!r}")
    number = float(value)
    if not math.isfinite(number):
        raise ValueError(f"{what} must be finite, not {number!r}")
    return number


def _check_spec(spec: SearchSpec) -> None:
    turned = [o.id for o in spec.objectives if o.direction != "min"]
    if turned:
        raise ValueError(f"the NSGA-II arm minimizes every objective; {turned} are max")


def _values(outcome: Any, spec: SearchSpec) -> _Values:
    """The checked values of one outcome (the rules of a converged outcome)."""
    if outcome.crashed:
        return _Values(True)
    slacks, scaled = outcome.slack_maps()
    wanted = set(spec.gp_slacks)
    if set(slacks) != wanted or set(scaled) != wanted:
        raise ValueError(
            f"a converged outcome gives the slacks {sorted(slacks)} and the scaled "
            f"slacks {sorted(scaled)}; the spec names {sorted(wanted)}"
        )
    metrics = outcome.metrics()
    missing = [o.id for o in spec.objectives if o.id not in metrics]
    if missing:
        raise ValueError(f"a converged outcome gives no value of {missing}")
    return _Values(
        False,
        {k: _finite(v, f"slack {k!r}") for k, v in slacks.items()},
        {k: _finite(v, f"scaled slack {k!r}") for k, v in scaled.items()},
        {k: _finite(v, f"metric {k!r}") for k, v in metrics.items()},
    )


def _pymoo_values(values: _Values, spec: SearchSpec) -> tuple[np.ndarray, np.ndarray]:
    n = len(spec.gp_slacks)
    if values.crashed:
        return (
            np.full(len(spec.objectives), FAILED_OBJECTIVE, dtype=float),
            np.full(n + 1, FAILED_VIOLATION, dtype=float),
        )
    f = np.array([values.metrics[o.id] for o in spec.objectives], dtype=float)
    g = [min(-values.scaled[s], FAILED_VIOLATION) for s in spec.gp_slacks]
    return f, np.array([*g, 0.0], dtype=float)


def objectives_and_constraints(
    outcome: Any, spec: SearchSpec
) -> tuple[np.ndarray, np.ndarray]:
    """pymoo's F and G of one outcome: the objectives in the spec's order, then G of each
    slack in ``gp_slacks`` order and the crash column last (the rules above)."""
    _check_spec(spec)
    return _pymoo_values(_values(outcome, spec), spec)


def _row(eval_id: int, x: dict[str, float], values: _Values) -> dict[str, Any]:
    """One row in E1's shape as the stand-in writes it; ``acq_s`` comes after the
    generation."""
    ok = not values.crashed
    return {
        "eval_id": eval_id,
        "run_id": RUN_ID,
        "base_case_id": BASE_CASE_ID,
        "origin": ORIGIN,
        "x": dict(x),
        "gate": {
            "status": "ok" if ok else "failed",
            "failure_label": None if ok else CRASH_LABEL,
            "slacks": values.slacks,
            "scaled_slacks": values.scaled,
            "slack_errors": {} if ok else None,
        },
        "n_solves": N_SOLVES,
        "acq_s": None,
        "metrics": values.metrics,
    }


class _Evaluations:
    """The rows of one run and the map from a unit point to its row."""

    def __init__(
        self, problem: Any, spec: SearchSpec, provenance, *, base_first: bool
    ) -> None:
        self.problem = problem
        self.spec = spec
        self.searched = [spec.candidate(i) for i in spec.searched]
        self.rows: list[dict[str, Any]] = []
        self.generation = 1
        self.base_first = base_first
        self.provenance = provenance

    def base_unit(self) -> np.ndarray:
        return np.array(
            [to_u(c.initial, c.lower, c.upper) for c in self.searched], dtype=float
        )

    def __call__(self, u: np.ndarray) -> tuple[np.ndarray, np.ndarray, int]:
        # The native unit point sent by our base-first sampler identifies the exact
        # declared physical initial, even when converting back would round by one ulp.
        base = self.base_first and not self.rows and np.array_equal(u, self.base_unit())
        if self.base_first and not self.rows and not base:
            raise ValueError("native NSGA-II did not return the declared first base")
        x = self.spec.held
        if not base:
            for c, value in zip(self.searched, u, strict=True):
                x[c.id] = to_x(float(value), c.lower, c.upper)
        point = np.array([x[c.id] for c in self.spec.candidates], dtype=float)
        values = _values(self.problem.evaluate(point), self.spec)
        f, g = _pymoo_values(values, self.spec)
        eval_id = len(self.rows) + 1
        row = _row(eval_id, x, values)
        row["generation"] = self.generation
        row["design_role"] = "base" if base else None
        self.rows.append(row)
        self.provenance.observe(row)
        return f, g, eval_id


# -- pymoo ----------------------------------------------------------------------------------


def _pymoo_problem(evaluations: _Evaluations) -> Any:
    """The pymoo problem on the unit cube that evaluates through ``evaluations``."""
    from pymoo.core.problem import Problem

    spec = evaluations.spec
    n_var, n_obj, n_ieq = len(spec.searched), len(spec.objectives), len(spec.gp_slacks)

    class UnitCubeProblem(Problem):
        def __init__(self) -> None:
            super().__init__(
                n_var=n_var, n_obj=n_obj, n_ieq_constr=n_ieq + 1, xl=0.0, xu=1.0
            )

        def _evaluate(self, X: np.ndarray, out: dict, *args: Any, **kwargs: Any):
            units = np.asarray(X, dtype=float)
            f = np.empty((len(units), n_obj))
            g = np.empty((len(units), n_ieq + 1))
            ids = np.empty(len(units))
            for k, u in enumerate(units):
                f[k], g[k], ids[k] = evaluations(u)
            out["F"], out["G"], out[_EVAL_ID] = f, g, ids

    return UnitCubeProblem()


def _sampling(base_unit: np.ndarray | None) -> Any:
    """pymoo's ``FloatRandomSampling``, its first member the base point when given."""
    from pymoo.operators.sampling.rnd import FloatRandomSampling

    if base_unit is None:
        return FloatRandomSampling()

    class BaseFirstSampling(FloatRandomSampling):
        def _do(self, problem, n_samples, *args, random_state=None, **kwargs):
            units = super()._do(
                problem, n_samples, *args, random_state=random_state, **kwargs
            )
            units[0] = base_unit
            return units

    return BaseFirstSampling()


def _algorithm(pop_size: int, seed: int, base_unit: np.ndarray | None) -> Any:
    from pymoo.algorithms.moo.nsga2 import NSGA2
    from pymoo.operators.crossover.sbx import SBX
    from pymoo.operators.mutation.pm import PM

    return NSGA2(
        pop_size=pop_size,
        sampling=_sampling(base_unit),
        crossover=SBX(eta=SBX_ETA, prob=SBX_PROB),
        mutation=PM(eta=PM_ETA),
        seed=seed,
    )


def _front_ids(population: Any) -> list[int]:
    """The ``eval_id`` of the feasible members of rank 0 of a pymoo population."""
    if population is None or len(population) == 0:
        return []
    ids = []
    for member in population:
        if bool(np.all(member.FEAS)) and member.get("rank") == 0:
            ids.append(int(member.get(_EVAL_ID)))
    return sorted(ids)


# -- the summary ----------------------------------------------------------------------------


def _reference(value: Any, n_obj: int, what: str) -> list[float] | None:
    if value is None:
        return None
    if hasattr(value, "tolist"):
        value = value.tolist()
    if isinstance(value, (str, bytes)) or not isinstance(value, Sequence):
        raise ValueError(f"{what} must be a sequence of {n_obj} numbers")
    point = [_finite(v, what) for v in value]
    if len(point) != n_obj:
        raise ValueError(f"{what} has {len(point)} values for {n_obj} objectives")
    return point


def _published_reference(problem: Any, n_obj: int) -> list[float] | None:
    """The problem's published reference point; None when it has none (absent, None or
    empty)."""
    value = getattr(problem, PUBLISHED_REFERENCE_ATTRIBUTE, None)
    if value is not None and hasattr(value, "tolist"):
        value = value.tolist()
    if value is None or (isinstance(value, Sequence) and len(value) == 0):
        return None
    return _reference(value, n_obj, f"the problem's {PUBLISHED_REFERENCE_ATTRIBUTE}")


def _finite_or_none(value: Any) -> float | None:
    """A finite number as a float; None for None, nan or anything else."""
    if value is None or isinstance(value, bool) or not isinstance(value, numbers.Real):
        return None
    number = float(value)
    return number if math.isfinite(number) else None


def _feasible_points(
    rows: Sequence[dict[str, Any]], objective_ids: Sequence[str]
) -> list[np.ndarray | None]:
    """Each row's objective vector when the row is feasible and has every objective,
    else None (the rule of ``results.hypervolume_curve``)."""
    points: list[np.ndarray | None] = []
    for row in rows:
        values = [objective_value(row, i) for i in objective_ids]
        if is_feasible(row) and all(v is not None for v in values):
            points.append(np.array(values, dtype=float))
        else:
            points.append(None)
    return points


def _fronts(
    points: list[np.ndarray | None],
) -> tuple[list[np.ndarray | None], list[int]]:
    """For each evaluation, the non-dominated set of the feasible points so far when it
    changed at that evaluation (None when it did not), and the indices of the final set.
    A point weakly dominated by the set changes nothing; the first of equal points
    stays."""
    front = np.empty((0, 0))
    members: list[int] = []
    changes: list[np.ndarray | None] = []
    for k, p in enumerate(points):
        if p is None:
            changes.append(None)
            continue
        if front.size == 0:
            front = np.empty((0, p.size))
        if np.any(np.all(front <= p, axis=1)):
            changes.append(None)
            continue
        kept = ~np.all(p <= front, axis=1)
        front = np.vstack([front[kept], p])
        members = [m for m, keep in zip(members, kept, strict=True) if keep] + [k]
        changes.append(front.copy())
    return changes, members


def _curve(
    changes: list[np.ndarray | None], reference: list[float] | None
) -> list[float] | None:
    """The hypervolume after each evaluation against ``reference`` (None without one)."""
    if reference is None:
        return None
    value, curve = 0.0, []
    for front in changes:
        if front is not None:
            value = multi_objective_hypervolume(front, reference)
        curve.append(value)
    return curve


def hypervolume_after_each(
    rows: Sequence[dict[str, Any]],
    objective_ids: Sequence[str],
    reference: Sequence[float],
) -> list[float]:
    """The hypervolume of this arm's feasible rows so far, after each row, against
    ``reference``: the summary's curves, recomputed from stored rows (``load_rows``)
    with any reference, such as point 13's pooled point found after the runs. Only rows
    of origin :data:`ORIGIN` are taken."""
    others = sorted({str(r.get("origin")) for r in rows if r.get("origin") != ORIGIN})
    if others:
        raise ValueError(f"only {ORIGIN!r} rows are taken, not {others}")
    if reference is None:
        raise ValueError("a curve needs a reference point")
    point = _reference(reference, len(objective_ids), "the reference")
    changes, _ = _fronts(_feasible_points(rows, objective_ids))
    return _curve(changes, point)


def _summary(
    problem: Any,
    spec: SearchSpec,
    rows: list[dict[str, Any]],
    *,
    published: list[float] | None,
    passed: list[float] | None,
    generations: list[tuple[int, float, float]],
    final_front: list[int],
    stop: str,
    wall_s: float,
) -> dict[str, Any]:
    points = _feasible_points(rows, [o.id for o in spec.objectives])
    changes, members = _fronts(points)
    best = {
        o.id: min((float(p[i]) for p in points if p is not None), default=None)
        for i, o in enumerate(spec.objectives)
    }
    acq = [r["acq_s"] for r in rows if r["acq_s"] is not None]
    return {
        "problem": problem.name,
        "arm": ARM,
        "objectives": [o.id for o in spec.objectives],
        "rows": len(rows),
        "crashed_rows": sum(1 for r in rows if r["gate"]["status"] != "ok"),
        "converged_rows": sum(1 for r in rows if r["gate"]["status"] == "ok"),
        "feasible_rows": sum(1 for p in points if p is not None),
        "best_feasible": best,
        "optimum": _finite_or_none(getattr(problem, "optimum", None)),
        "reference_published": published,
        "hv_published": _curve(changes, published),
        "max_hv_published": _finite_or_none(
            getattr(problem, PUBLISHED_MAX_HV_ATTRIBUTE, None)
        ),
        "reference_passed": passed,
        "hv_passed": _curve(changes, passed),
        "front_eval_ids": sorted(rows[m]["eval_id"] for m in members),
        "final_front_eval_ids": final_front,
        "generations": len(generations),
        "generation_sizes": [n for n, _, _ in generations],
        "generation_s": [wall for _, wall, _ in generations],
        "generation_acq_s": [acq_s for _, _, acq_s in generations],
        "acq_s_mean": sum(acq) / len(acq) if acq else None,
        "stop_rule": stop,
        "wall_s": wall_s,
    }


# -- one run --------------------------------------------------------------------------------


def _count(value: Any, what: str, least: int) -> int:
    if isinstance(value, bool) or not isinstance(value, numbers.Integral):
        raise ValueError(f"{what} must be an integer, not {value!r}")
    if value < least:
        raise ValueError(f"{what} must be at least {least}, not {value!r}")
    return int(value)


def run_nsga2(
    problem: Any,
    seed: int,
    n_evals: int,
    out: str | Path | None = None,
    pop_size: int = POP_SIZE,
    *,
    reference: Sequence[float] | None = None,
    base_first: bool = BASE_FIRST,
) -> Nsga2Run:
    """One NSGA-II run of exactly ``n_evals`` evaluations on ``problem``, seeded by
    ``seed``; ``reference`` is the reference point passed in (point 13's pooled point);
    writes ``rows.jsonl``, ``summary.json`` and ``run.json`` into ``out`` when given."""
    seed = _count(seed, "the seed", 0)
    n_evals = _count(n_evals, "n_evals", 1)
    pop_size = _count(pop_size, "pop_size", MIN_POP_SIZE)
    spec = problem.spec()
    _check_spec(spec)
    n_obj = len(spec.objectives)
    passed = _reference(reference, n_obj, "the reference passed in")
    published = _published_reference(problem, n_obj)

    inputs = {
        "pop_size": pop_size,
        "n_offsprings": pop_size,
        "n_evals": n_evals,
        "base_first": bool(base_first),
        "operators": {
            "sampling": "FloatRandomSampling"
            + (", the base point first" if base_first else ""),
            "selection": "binary tournament (pymoo NSGA2 default)",
            "crossover": {"name": "SBX", "eta": SBX_ETA, "prob": SBX_PROB},
            "mutation": {"name": "PM", "eta": PM_ETA},
            "survival": "RankAndCrowding, feasible first (pymoo NSGA2 default)",
            "eliminate_duplicates": True,
        },
        "failed_violation": FAILED_VIOLATION,
        "failed_objective": FAILED_OBJECTIVE,
        "reference_published": published,
        "reference_passed": passed,
    }
    with begin_harness_run(
        problem, arm=ARM, seed=seed, settings=inputs, out=out
    ) as provenance:
        if provenance.replay is not None:
            return Nsga2Run(*provenance.replay)
        evaluations = _Evaluations(problem, spec, provenance, base_first=base_first)
        provenance.track(evaluations.rows)
        pymoo_problem = _pymoo_problem(evaluations)
        algorithm = _algorithm(
            pop_size, seed, evaluations.base_unit() if base_first else None
        )
        algorithm.setup(pymoo_problem, termination=("n_eval", n_evals))

        generations: list[tuple[int, float, float]] = []
        stop = STOP_BUDGET
        started = time.perf_counter()
        while len(evaluations.rows) < n_evals:
            begin = time.perf_counter()
            infills = algorithm.ask()
            asked = time.perf_counter()
            if infills is None or len(infills) == 0:
                stop = STOP_NO_OFFSPRING
                break
            remaining = n_evals - len(evaluations.rows)
            if len(infills) > remaining:
                infills = infills[:remaining]
            first = len(evaluations.rows)
            evaluations.generation = len(generations) + 1
            algorithm.evaluator.eval(pymoo_problem, infills)
            evaluated = time.perf_counter()
            algorithm.tell(infills=infills)
            told = time.perf_counter()
            size = len(evaluations.rows) - first
            acq_s = (asked - begin) + (told - evaluated)
            for row in evaluations.rows[first:]:
                row["acq_s"] = acq_s / size
                provenance.finalize_nsga_acquisition(row["eval_id"], row["acq_s"])
            generations.append((size, told - begin, acq_s))
        wall_s = time.perf_counter() - started

        rows = evaluations.rows
        summary = _summary(
            problem,
            spec,
            rows,
            published=published,
            passed=passed,
            generations=generations,
            final_front=_front_ids(algorithm.opt),
            stop=stop,
            wall_s=wall_s,
        )
        snapshot = provenance.evidence
        details = {
            "command": list(sys.argv),
            "problem": problem.name,
            "arm": ARM,
            "seed": seed,
            **inputs,
            "python": snapshot["python"],
            "packages": {p: snapshot["packages"][p] for p in PACKAGES},
            "engine_sha256": snapshot["engine_sha256"],
            "module_sha256": snapshot["engine_sha256"]["harness/nsga2.py"],
        }
        return Nsga2Run(*provenance.finish(rows, summary, details))


# -- the command line -----------------------------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    """``python -m sketch2sim.optim.engine.harness.nsga2 <problem> --seed K --n-evals N
    [--pop-size P] [--reference R1 R2 ...] [--out DIR]``: one NSGA-II run, written to
    ``benchmarks/m2/<problem>/nsga2/seed_<K>/`` under the current folder without
    ``--out``. No harness run is a test."""
    from sketch2sim.optim.engine.harness.problems import all_problems

    problems = all_problems()
    parser = argparse.ArgumentParser(
        prog="python -m sketch2sim.optim.engine.harness.nsga2"
    )
    parser.add_argument("problem", choices=sorted(problems))
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--n-evals", type=int, required=True)
    parser.add_argument("--pop-size", type=int, default=POP_SIZE)
    parser.add_argument("--reference", type=float, nargs="+", default=None)
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args(argv)
    out = (
        args.out or Path("benchmarks") / "m2" / args.problem / ARM / f"seed_{args.seed}"
    )
    result = run_nsga2(
        problems[args.problem],
        args.seed,
        args.n_evals,
        out,
        args.pop_size,
        reference=args.reference,
    )
    shown = {k: v for k, v in result.summary.items() if k not in _CURVES}
    print(json.dumps(shown, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
