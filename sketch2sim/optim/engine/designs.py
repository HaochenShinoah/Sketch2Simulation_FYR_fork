"""The designs of phases 0 and 1: Morris trajectories and the scrambled Sobol design, on
the unit cube (points 6 and 7 of ``orch_decisions_m_optimizer.md``, 2026-11-28, auto
mode, for Haochen's confirmation).

* **Morris** (point 6): SALib 1.6.0's ``SALib.sample.morris.sample`` with
  :data:`MORRIS_LEVELS` = 4 levels, so the step is Delta = p / (2 (p - 1)) = 2/3
  (:data:`MORRIS_DELTA`), and r random trajectories with no optimal selection; every
  coordinate lies in {0, 1/3, 2/3, 1}. SALib gets a plain int seed (it spawns its own
  generator from ``default_rng(seed)``). SALib's ``analyze`` is not used: E3 computes the
  effects itself (:mod:`sketch2sim.optim.engine.screening`), because "an elementary
  effect with a failed endpoint is dropped" and SALib has no missing-value handling.
* **Sobol** (point 7): ``scipy.stats.qmc.Sobol(d, scramble=True, rng=<int>)`` and
  ``random(n)`` with n = ``sobol_factor`` x (d_kept + 1), never rounded to a power of two;
  SciPy's warning about that is filtered by its message in one place
  (:data:`SOBOL_POWER_OF_TWO_WARNING`). The keyword is ``rng=``: the same int under the
  old ``seed=`` gives another scramble.

SALib and SciPy are imported inside the two functions (point 1). The points are unit
coordinates; :meth:`~sketch2sim.optim.engine.space.Space.x_from_unit` maps them through
the one clipping map.
"""

from __future__ import annotations

import numbers
import warnings
from dataclasses import dataclass

import numpy as np

__all__ = [
    "MORRIS_DELTA",
    "MORRIS_LEVELS",
    "SOBOL_POWER_OF_TWO_WARNING",
    "DesignError",
    "Trajectory",
    "morris_trajectories",
    "sobol_points",
]

MORRIS_LEVELS = 4
"""The number of grid levels p of the Morris design (SALib's default; point 6)."""

MORRIS_DELTA = MORRIS_LEVELS / (2 * (MORRIS_LEVELS - 1))
"""The Morris step Delta = p / (2 (p - 1)) = 2/3 (SALib 1.6.0, ``util/__init__.py``)."""

SOBOL_POWER_OF_TWO_WARNING = "The balance properties of Sobol' points require"
"""The start of SciPy's warning for a count that is no power of two (point 7)."""


class DesignError(ValueError):
    """A design that cannot be drawn or does not have the shape the engine needs."""


def _count(value: int, what: str, minimum: int) -> int:
    if isinstance(value, bool) or not isinstance(value, numbers.Integral):
        raise DesignError(f"{what} must be an integer, not {value!r}")
    if value < minimum:
        raise DesignError(f"{what} must be at least {minimum}, not {value}")
    return int(value)


@dataclass(frozen=True)
class Trajectory:
    """One Morris trajectory: ``d + 1`` unit points, and the index of the variable each
    step moves (each variable once)."""

    points: np.ndarray
    moved: tuple[int, ...]

    def step_is_up(self, step: int) -> bool:
        """Whether step ``step`` raises its variable (point ``step + 1`` is the high one)."""
        if isinstance(step, bool) or not 0 <= step < len(self.moved):
            raise DesignError(f"step {step!r} is not a step of the trajectory")
        i = self.moved[step]
        return bool(self.points[step + 1, i] > self.points[step, i])


def morris_trajectories(d: int, r: int, seed: int) -> list[Trajectory]:
    """r Morris trajectories over d unit variables (point 6)."""
    d = _count(d, "d", 1)
    r = _count(r, "r", 1)
    seed = _count(seed, "the seed", 0)
    from SALib.sample import morris as morris_sample  # point 1: imported here only

    problem = {
        "num_vars": d,
        "names": [f"u{i}" for i in range(d)],
        "bounds": [[0.0, 1.0]] * d,
    }
    samples = np.asarray(
        morris_sample.sample(
            problem, N=r, num_levels=MORRIS_LEVELS, optimal_trajectories=None, seed=seed
        ),
        dtype=float,
    )
    if samples.shape != (r * (d + 1), d):
        raise DesignError(
            f"SALib returned shape {samples.shape}, not {(r * (d + 1), d)}"
        )
    trajectories = []
    for j in range(r):
        points = samples[j * (d + 1) : (j + 1) * (d + 1)].copy()
        moved = []
        for k in range(d):
            changed = np.flatnonzero(points[k + 1] != points[k])
            if changed.size != 1:
                raise DesignError(
                    f"trajectory {j}, step {k}: {changed.size} variables moved, not 1"
                )
            moved.append(int(changed[0]))
        if sorted(moved) != list(range(d)):
            raise DesignError(f"trajectory {j} does not move every variable once")
        trajectories.append(Trajectory(points, tuple(moved)))
    return trajectories


def sobol_points(n: int, d: int, seed: int) -> np.ndarray:
    """n scrambled Sobol points over d unit variables (point 7), shape (n, d)."""
    n = _count(n, "n", 1)
    d = _count(d, "d", 1)
    seed = _count(seed, "the seed", 0)
    from scipy.stats import qmc  # point 1: imported here only

    with warnings.catch_warnings():
        warnings.filterwarnings(
            "ignore", message=SOBOL_POWER_OF_TWO_WARNING, category=UserWarning
        )
        engine = qmc.Sobol(d=d, scramble=True, rng=seed)
        points = np.asarray(engine.random(n), dtype=float)
    if points.shape != (n, d):
        raise DesignError(f"SciPy returned shape {points.shape}, not {(n, d)}")
    return points
