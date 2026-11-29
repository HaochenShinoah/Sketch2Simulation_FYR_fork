"""Phase 0, screening: the elementary effects of the Morris rows, mu*, and the flag
``one_signed`` (plan 7.1, the engine table, row 0; point 6 of
``orch_decisions_m_optimizer.md``, 2026-11-28, auto mode, for Haochen's confirmation).

* **Effects** are computed by E3 from the trajectories and the returned rows: an effect
  is (value at the high point - value at the low point) / Delta, as SALib signs it; an
  effect with a failed endpoint is dropped ("a failure is a label, never a value"), and a
  metric ``null`` at an endpoint gives no value for that metric. mu* of a metric is the
  mean |effect| over the surviving ones, with their count.
* **The screening metrics** are one named list, :data:`SCREENING_METRICS`: the five
  metrics of plan 7.2 (CapEx, OpEx, CO2e per tonne, energy, purity), purity left out where
  it is pinned, plus the scaled ``purity_min`` slack where no pin exists (A1).
  :data:`RECORDED_EXTRAS` (``recovery``, ``co2e_annual_t_y``) are recorded, never ranked.
  A metric ``null`` on every converged screening row, or whose range over them is 0, is
  skipped and named. mu* is divided by the metric's range (max - min) over the converged
  screening rows.
* **The kept set** is E4's default (:mod:`sketch2sim.optim.engine.config`), over the
  ranking this module gives: each variable's largest normalized mu*.
* **``one_signed``** (W8): ``True`` only when each of the three objectives has a surviving
  effect in every trajectory and all of them share one strict sign (in the minimization
  convention: "no modelled penalty opposes it"); ``False`` when they are all present and
  the signs differ or an effect is 0; otherwise ``None``, with "not evaluated:
  <objectives> missing".

numpy and the standard library only.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

import numpy as np

from sketch2sim.optim.engine.designs import MORRIS_DELTA, Trajectory
from sketch2sim.optim.engine.feasibility import scaled_slack
from sketch2sim.optim.engine.reference import objective_value
from sketch2sim.optim.engine.rows import converged
from sketch2sim.optim.engine.space import ObjectiveSpec

__all__ = [
    "PURITY_METRIC",
    "RECORDED_EXTRAS",
    "SCREENING_METRICS",
    "Metric",
    "ScreeningError",
    "ScreeningResult",
    "metric_value",
    "one_signed",
    "screen",
    "screening_metrics",
]

SCREENING_METRICS: tuple[str, ...] = (
    "capex_MUSD",
    "opex_MUSD_y",
    "co2e_kg_t",
    "energy_GJ_t",
    "purity",
)
"""The five metrics of plan 7.2, by the ids ``variables.json`` and the ledger use
(point 6 (b))."""

PURITY_METRIC = "purity"
"""The metric left out where the purity is pinned (its range is then solver noise)."""

RECORDED_EXTRAS: tuple[str, ...] = ("recovery", "co2e_annual_t_y")
"""Recorded in ``screening.json``, never ranked (point 6 (b))."""


class ScreeningError(ValueError):
    """Trajectories and rows that do not match, or a metric list the screening refuses."""


@dataclass(frozen=True)
class Metric:
    """A screening metric: a key of the row's ``metrics``, or a scaled slack of its gate
    record (the ``purity_min`` slack)."""

    id: str
    slack: bool = False


def screening_metrics(
    purity_min: str | None, metric_ids: Sequence[str] = SCREENING_METRICS
) -> tuple[Metric, ...]:
    """The metrics the keep rule ranks on: ``metric_ids`` with purity left out where the
    purity is pinned (``purity_min`` is None), plus the ``purity_min`` slack where no pin
    exists. The harness passes its own problem's metric ids."""
    given = list(metric_ids) + ([] if purity_min is None else [purity_min])
    if len(set(given)) != len(given):
        raise ScreeningError(f"screening metrics repeat: {given}")
    pinned = purity_min is None
    metrics = [Metric(m) for m in metric_ids if not (pinned and m == PURITY_METRIC)]
    if not pinned:
        metrics.append(Metric(purity_min, slack=True))
    ids = [m.id for m in metrics]
    if len(set(ids)) != len(ids):
        raise ScreeningError(f"screening metrics repeat: {ids}")
    return tuple(metrics)


def metric_value(row: Mapping[str, Any], metric: Metric) -> float | None:
    """A metric of a converged row, or None (a failed row, or a ``null`` value)."""
    if not converged(row):
        return None
    if metric.slack:
        return scaled_slack(row, metric.id)
    return objective_value(row, metric.id)


@dataclass(frozen=True)
class ScreeningResult:
    """What phase 0 found, per searched variable (in the file's order).

    ``effects[v][m]`` holds one entry per trajectory: the effect, or None when it was
    dropped or the metric was ``null`` at an endpoint. ``survived[v]`` counts the effects
    whose endpoints both converged. ``mu_star[v][m]`` is mu* in the metric's own unit,
    ``normalized[v][m]`` mu* over the metric's range for a usable metric, ``score[v]`` the
    largest normalized mu* (None when there is none).
    """

    r: int
    variables: tuple[str, ...]
    metrics: tuple[Metric, ...]
    usable: tuple[str, ...]
    skipped: Mapping[str, str]
    ranges: Mapping[str, float]
    effects: Mapping[str, Mapping[str, tuple[float | None, ...]]]
    survived: Mapping[str, int]
    mu_star: Mapping[str, Mapping[str, float | None]]
    normalized: Mapping[str, Mapping[str, float | None]]
    score: Mapping[str, float | None]
    trajectory_eval_ids: tuple[tuple[int, ...], ...]

    def undersampled(self, variable_id: str) -> bool:
        """Fewer than half of its r effects survived: the evidence cannot screen it out."""
        return self.survived[variable_id] < self.r / 2


def _effect(
    trajectory: Trajectory,
    rows: Sequence[Mapping[str, Any]],
    step: int,
    metric: Metric,
) -> float | None:
    low, high = rows[step], rows[step + 1]
    if not trajectory.step_is_up(step):
        low, high = high, low
    y_low, y_high = metric_value(low, metric), metric_value(high, metric)
    if y_low is None or y_high is None:
        return None
    return (y_high - y_low) / MORRIS_DELTA


def _check_trajectory(j: int, trajectory: Trajectory, d: int) -> None:
    """A trajectory E3 can read: d + 1 points, each step moves the variable ``moved``
    names by exactly +-Delta and no other, every variable once."""
    points = np.asarray(trajectory.points, dtype=float)
    if points.shape != (d + 1, d):
        raise ScreeningError(
            f"trajectory {j}: points of shape {points.shape} for d = {d}"
        )
    if len(trajectory.moved) != d or sorted(trajectory.moved) != list(range(d)):
        raise ScreeningError(
            f"trajectory {j}: moved {trajectory.moved} is no order of 0..{d - 1}"
        )
    for step, i in enumerate(trajectory.moved):
        change = points[step + 1] - points[step]
        others = np.delete(change, i)
        if np.any(others != 0) or not math.isclose(
            abs(change[i]), MORRIS_DELTA, rel_tol=1e-12
        ):
            raise ScreeningError(
                f"trajectory {j}, step {step}: the move is not +-Delta on variable {i} alone"
            )


def screen(
    trajectories: Sequence[Trajectory],
    rows: Sequence[Sequence[Mapping[str, Any]]],
    variables: Sequence[str],
    metrics: Sequence[Metric],
    extra_metrics: Sequence[Metric] = (),
) -> ScreeningResult:
    """Phase 0's effects and mu* over r trajectories and the rows returned to their
    requests (``rows[j][k]`` is the row of point k of trajectory j). ``extra_metrics``
    (the recorded extras and the objectives, where they are not screening metrics) get
    effects and mu* but are never ranked."""
    variables = tuple(variables)
    d, r = len(variables), len(trajectories)
    if len(set(variables)) != d:
        raise ScreeningError(f"variable ids repeat: {list(variables)}")
    if r == 0 or len(rows) != r:
        raise ScreeningError(f"{len(rows)} row lists for {r} trajectories")
    ids = [m.id for m in list(metrics)]
    if len(set(ids)) != len(ids):
        raise ScreeningError(f"screening metrics repeat: {ids}")
    for j, (trajectory, these) in enumerate(zip(trajectories, rows, strict=True)):
        _check_trajectory(j, trajectory, d)
        if len(these) != d + 1:
            raise ScreeningError(f"trajectory {j}: {len(these)} rows for d = {d}")
    ranked_ids = [m.id for m in metrics]
    every = list(metrics) + [m for m in extra_metrics if m.id not in ranked_ids]
    effects: dict[str, dict[str, list[float | None]]] = {
        v: {m.id: [None] * r for m in every} for v in variables
    }
    survived = dict.fromkeys(variables, 0)
    for j, (trajectory, these) in enumerate(zip(trajectories, rows, strict=True)):
        for step, i in enumerate(trajectory.moved):
            variable = variables[i]
            if not (converged(these[step]) and converged(these[step + 1])):
                continue  # a failed endpoint: the effect is dropped
            survived[variable] += 1
            for metric in every:
                effects[variable][metric.id][j] = _effect(
                    trajectory, these, step, metric
                )
    # the metric ranges over the converged screening rows
    all_rows = [row for these in rows for row in these]
    usable, skipped, ranges = [], {}, {}
    for metric in metrics:
        values = [metric_value(row, metric) for row in all_rows]
        found = [v for v in values if v is not None]
        if not found:
            skipped[metric.id] = "null on every converged screening row"
            continue
        span = max(found) - min(found)
        ranges[metric.id] = span
        if not (span > 0 and math.isfinite(span)):
            skipped[metric.id] = "its range over the converged screening rows is 0"
            continue
        usable.append(metric.id)
    mu_star: dict[str, dict[str, float | None]] = {}
    normalized: dict[str, dict[str, float | None]] = {}
    score: dict[str, float | None] = {}
    for variable in variables:
        mu_star[variable], normalized[variable] = {}, {}
        for metric in every:
            values = [abs(e) for e in effects[variable][metric.id] if e is not None]
            mu = math.fsum(values) / len(values) if values else None
            mu_star[variable][metric.id] = mu
            if metric.id in usable:
                normalized[variable][metric.id] = (
                    None if mu is None else mu / ranges[metric.id]
                )
        found = [v for v in normalized[variable].values() if v is not None]
        score[variable] = max(found) if found else None
    eval_ids = tuple(tuple(int(row["eval_id"]) for row in these) for these in rows)
    return ScreeningResult(
        r=r,
        variables=variables,
        metrics=tuple(metrics),
        usable=tuple(usable),
        skipped=skipped,
        ranges=ranges,
        effects={v: {m: tuple(e) for m, e in by.items()} for v, by in effects.items()},
        survived=survived,
        mu_star=mu_star,
        normalized=normalized,
        score=score,
        trajectory_eval_ids=eval_ids,
    )


def one_signed(
    result: ScreeningResult,
    variable_id: str,
    objectives: Sequence[ObjectiveSpec],
) -> tuple[bool | None, str | None]:
    """W8's flag for one kept variable, with the reason when it is not evaluated."""
    effects = result.effects[variable_id]
    missing = [
        o.id
        for o in objectives
        if o.id not in effects or any(e is None for e in effects[o.id])
    ]
    if len(objectives) > 3:
        return None, f"not evaluated: {len(objectives)} objectives, not three"
    if len(objectives) < 3:
        missing.append(f"{3 - len(objectives)} of the three objectives")
    if missing:
        return None, f"not evaluated: {', '.join(missing)} missing"
    signed = [
        (-e if o.direction == "max" else e) for o in objectives for e in effects[o.id]
    ]
    if all(e > 0 for e in signed) or all(e < 0 for e in signed):
        return True, None
    return False, None
