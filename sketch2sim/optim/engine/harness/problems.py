from __future__ import annotations

import math
from collections.abc import Callable, Mapping
from dataclasses import dataclass

import numpy as np

from sketch2sim.optim.engine.problems import BRANIN, HARTMANN6, AnalyticProblem
from sketch2sim.optim.engine.space import Candidate, ObjectiveSpec, SearchSpec

__all__ = [
    "BASE_U",
    "CRASH_RADIUS",
    "HARNESS_PROBLEMS",
    "OBJECTIVE_ID",
    "SLACK_ID",
    "HarnessProblem",
    "Outcome",
    "all_problems",
]

OBJECTIVE_ID = "f"
SLACK_ID = "g"
BASE_U = 0.25
"""The base point's unit coordinate in every dimension (point 14)."""

CRASH_RADIUS: dict[tuple[str, float], float] = {
    ("branin", 0.2): 0.5055,
    ("branin", 0.5): 0.3991,
    ("hartmann6", 0.2): 0.8093,
    ("hartmann6", 0.5): 0.7015,
}
"""r_c for a crash share of 20 % and 50 % (point 14; Monte Carlo, 2 x 10^6 points)."""

_BRANIN_Z = np.array([math.pi, 2.275])
_HARTMANN6_Z = np.array(HARTMANN6.minimizers[0])
_ZERO_U0 = 0.6


@dataclass(frozen=True)
class Outcome:
    """One evaluation: crashed, or the objective with the signed and scaled slack.

    A problem with several slacks gives them by id in ``slacks`` and ``scaled_slacks``
    (an empty pair for an unconstrained problem), and one with several objectives gives
    them by id in ``objectives``; the single fields then stay ``None``.
    """

    crashed: bool
    objective: float | None = None
    slack: float | None = None
    scaled_slack: float | None = None
    slacks: Mapping[str, float] | None = None
    scaled_slacks: Mapping[str, float] | None = None
    objectives: Mapping[str, float] | None = None

    def slack_maps(self) -> tuple[dict[str, float], dict[str, float]]:
        """The signed and the scaled slacks by id."""
        if self.slacks is not None:
            return dict(self.slacks), dict(self.scaled_slacks or {})
        return {SLACK_ID: self.slack}, {SLACK_ID: self.scaled_slack}

    def metrics(self) -> dict[str, float]:
        """The row's ``metrics`` block: every objective by id."""
        if self.objectives is not None:
            return dict(self.objectives)
        return {OBJECTIVE_ID: self.objective}


@dataclass(frozen=True)
class HarnessProblem:
    """A minimized analytic problem with one measurable constraint and a crash region."""

    name: str
    base: AnalyticProblem
    slack: Callable[[np.ndarray, np.ndarray], float]
    slack_scale: float
    crash_radius: float
    optimum: float

    @property
    def dim(self) -> int:
        return self.base.dim

    def spec(self) -> SearchSpec:
        """The search spec: x1..xd on the problem's box, initial at :data:`BASE_U`."""
        base_x = self.base.from_unit(np.full(self.dim, BASE_U))
        candidates = tuple(
            Candidate(f"x{i + 1}", lo, up, float(base_x[i]), True)
            for i, (lo, up) in enumerate(
                zip(self.base.lower, self.base.upper, strict=True)
            )
        )
        return SearchSpec(
            candidates, (ObjectiveSpec(OBJECTIVE_ID, "min"),), (SLACK_ID,)
        )

    def crashes(self, u: np.ndarray) -> bool:
        return (
            float(np.linalg.norm(np.asarray(u, dtype=float) - 0.5)) > self.crash_radius
        )

    def evaluate(self, x: np.ndarray) -> Outcome:
        """The outcome at x (the problem's own units)."""
        x = np.asarray(x, dtype=float)
        u = self.base.to_unit(x)
        if self.crashes(u):
            return Outcome(True)
        slack = float(self.slack(x, u))
        return Outcome(False, float(self.base(x)), slack, slack / self.slack_scale)


def _branin_disc(x: np.ndarray, u: np.ndarray) -> float:
    return 50.0 - ((x[0] - 2.5) ** 2 + (x[1] - 7.5) ** 2)


def _hartmann_ball(x: np.ndarray, u: np.ndarray) -> float:
    return 1.0 - float(np.linalg.norm(x))


_BRANIN_2PCT_R = math.sqrt(4.5 / math.pi)
_HARTMANN6_2PCT_R = 0.4242


def _branin_2pct(x: np.ndarray, u: np.ndarray) -> float:
    return _BRANIN_2PCT_R - float(np.linalg.norm(x - _BRANIN_Z))


def _hartmann_2pct(x: np.ndarray, u: np.ndarray) -> float:
    return _HARTMANN6_2PCT_R - float(np.linalg.norm(x - _HARTMANN6_Z))


def _zero(u0: float) -> Callable[[np.ndarray, np.ndarray], float]:
    def slack(x: np.ndarray, u: np.ndarray) -> float:
        return -0.1 - float(np.linalg.norm(u - u0))

    return slack


_B_OPT = 5.0 / (4.0 * math.pi)

HARNESS_PROBLEMS: dict[str, HarnessProblem] = {
    p.name: p
    for p in (
        HarnessProblem(
            "branin_c20",
            BRANIN,
            _branin_disc,
            50.0,
            CRASH_RADIUS[("branin", 0.2)],
            _B_OPT,
        ),
        HarnessProblem(
            "branin_c50",
            BRANIN,
            _branin_disc,
            50.0,
            CRASH_RADIUS[("branin", 0.5)],
            _B_OPT,
        ),
        HarnessProblem(
            "branin_2pct",
            BRANIN,
            _branin_2pct,
            _BRANIN_2PCT_R,
            CRASH_RADIUS[("branin", 0.2)],
            _B_OPT,
        ),
        HarnessProblem(
            "branin_0pct",
            BRANIN,
            _zero(_ZERO_U0),
            1.0,
            CRASH_RADIUS[("branin", 0.2)],
            math.nan,
        ),
        HarnessProblem(
            "hartmann6_c20",
            HARTMANN6,
            _hartmann_ball,
            1.0,
            CRASH_RADIUS[("hartmann6", 0.2)],
            HARTMANN6.optimum,
        ),
        HarnessProblem(
            "hartmann6_c50",
            HARTMANN6,
            _hartmann_ball,
            1.0,
            CRASH_RADIUS[("hartmann6", 0.5)],
            HARTMANN6.optimum,
        ),
        HarnessProblem(
            "hartmann6_2pct",
            HARTMANN6,
            _hartmann_2pct,
            _HARTMANN6_2PCT_R,
            CRASH_RADIUS[("hartmann6", 0.2)],
            HARTMANN6.optimum,
        ),
        HarnessProblem(
            "hartmann6_0pct",
            HARTMANN6,
            _zero(_ZERO_U0),
            1.0,
            CRASH_RADIUS[("hartmann6", 0.2)],
            math.nan,
        ),
    )
}
"""The single-objective harness problems by name (0 % cases have no optimum: nan)."""


def all_problems() -> dict[str, object]:
    """Every harness problem by name: the problems of this module, then those of the
    harness modules that add their own (Williams-Otto, the CSTR PID problem, the
    multi-objective problems), each imported here only when it exists."""
    import importlib

    found: dict[str, object] = dict(HARNESS_PROBLEMS)
    for name in ("williams_otto", "cstr_pid", "multiobjective"):
        try:
            module = importlib.import_module(f"sketch2sim.optim.engine.harness.{name}")
        except ModuleNotFoundError as error:
            if error.name != f"sketch2sim.optim.engine.harness.{name}":
                raise
            continue
        found.update(getattr(module, "PROBLEMS", {}))
    return found
