"""What the harness reports after its runs (point 13 of ``orch_decisions_m_optimizer.md``:
"reported hypervolume curves are computed after the runs from the stored rows. They use
one pooled A15 point per problem, taken over the base and initial-design rows of all
seeds and arms, in one named harness function"; point 1: "The harness's multi-objective
hypervolume sits in one named function: it uses BoTorch's exact ``Hypervolume`` until
moocore is installed, then moocore"; moocore 0.3.2 was installed on 2026-11-28).
"""

from __future__ import annotations

import json
import math
from collections.abc import Iterable, Sequence
from pathlib import Path
from typing import Any

import numpy as np

from sketch2sim.optim.engine.feasibility import is_feasible
from sketch2sim.optim.engine.hypervolume import hypervolume_1d
from sketch2sim.optim.engine.reference import (
    A15_MIN_FEASIBLE,
    REFERENCE_MARGIN,
    objective_value,
)
from sketch2sim.optim.engine.rows import converged
from sketch2sim.optim.evaluator import SEARCH_ORIGINS

__all__ = [
    "hypervolume_curve",
    "load_rows",
    "multi_objective_hypervolume",
    "pooled_reference",
]


def load_rows(folder: str | Path) -> list[dict[str, Any]]:
    """The rows of one run folder's ``rows.jsonl``."""
    path = Path(folder) / "rows.jsonl"
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line
    ]


def pooled_reference(
    runs: Iterable[Sequence[dict[str, Any]]], objective_id: str
) -> float | None:
    """The one pooled A15 point of a problem (minimized objective): over the base and
    initial-design rows of every run, the worst feasible value plus 10 % of the range,
    from the converged rows when fewer than 10 are feasible; None with no value."""
    pool = [
        r
        for rows in runs
        for r in rows
        if r.get("origin") in ("base", "init") and converged(r)
    ]
    feasible = [r for r in pool if is_feasible(r)]
    chosen = feasible if len(feasible) >= A15_MIN_FEASIBLE else pool
    values = [
        v for v in (objective_value(r, objective_id) for r in chosen) if v is not None
    ]
    if not values:
        return None
    worst, best = max(values), min(values)
    return worst + REFERENCE_MARGIN * (worst - best)


def hypervolume_curve(
    rows: Sequence[dict[str, Any]], objective_id: str, reference: float
) -> list[float]:
    """The 1-D hypervolume of the feasible search rows so far, after each search row."""
    best, curve = math.inf, []
    for r in rows:
        if r.get("origin") not in SEARCH_ORIGINS:
            continue
        value = objective_value(r, objective_id)
        if is_feasible(r) and value is not None:
            best = min(best, value)
        curve.append(hypervolume_1d([] if best == math.inf else [best], reference))
    return curve


def multi_objective_hypervolume(
    points: np.ndarray, reference: Sequence[float]
) -> float:
    """The exact hypervolume of minimized points against a reference point, with moocore
    (plan 7.1, "Toolchain to pin": "moocore (exact hypervolume ...)"; point 1: BoTorch's
    ``Hypervolume`` served until moocore was installed on 2026-11-28, point 15)."""
    import moocore

    p = np.asarray(points, dtype=float)
    ref = np.asarray(reference, dtype=float)
    if p.ndim != 2 or ref.ndim != 1 or p.shape[1] != ref.shape[0]:
        raise ValueError("points must be (n, m) with an m-vector reference")
    inside = p[np.all(p < ref, axis=1)]
    if inside.size == 0:
        return 0.0
    return float(moocore.hypervolume(inside, ref=ref))
