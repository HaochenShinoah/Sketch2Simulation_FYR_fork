"""Published analytic test functions of the M2 harness (plan section 7.1, "Before HYSYS
(M2 first week)": "a Branin / Hartmann with a masked 20–50 % crash region and a
measurable constraint").

Only the published functions are here, minimized on their published domains, with their
published minimizers and optimal values. The crash regions, the measurable constraints,
Hartmann's dimension in the harness and the cases at about 2 % and 0 % feasible are point
14 of ``m_optimizer_brief.md`` and are not built until it is answered.

Sources (the constants were checked against both):

* Surjanovic, S. & Bingham, D., *Virtual Library of Simulation Experiments: Test Functions
  and Datasets*, Simon Fraser University (``https://www.sfu.ca/~ssurjano/``), the pages
  ``branin.html``, ``hart3.html`` and ``hart6.html``.
* BoTorch 0.18.1, ``botorch/test_functions/synthetic.py``, classes ``Branin`` and
  ``Hartmann`` (``_optimal_value``, ``_optimizers``, ``ALPHA``, ``A``, ``P``), read in the
  fork's ``.venv`` on 2026-11-28.

numpy only: no module of the optimizer's packages is imported here.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass, field

import numpy as np

__all__ = [
    "BRANIN",
    "HARTMANN3",
    "HARTMANN6",
    "PROBLEMS",
    "AnalyticProblem",
    "ProblemError",
    "branin",
    "hartmann",
]


class ProblemError(ValueError):
    """A point an analytic problem refuses: wrong shape or a value that is not finite."""


@dataclass(frozen=True)
class AnalyticProblem:
    """A published test function on its published box, minimized.

    ``function`` maps an ``(n, d)`` array of points in the problem's own domain to an
    ``(n,)`` array of values; :meth:`__call__` checks the shape first and also takes one
    point of shape ``(d,)``, for which it returns a float.
    """

    name: str
    lower: tuple[float, ...]
    upper: tuple[float, ...]
    optimum: float
    minimizers: tuple[tuple[float, ...], ...]
    source: str
    function: Callable[[np.ndarray], np.ndarray] = field(repr=False)

    def __post_init__(self) -> None:
        if len(self.lower) != len(self.upper) or not self.lower:
            raise ProblemError(f"{self.name}: lower and upper must have one length")
        if not all(lo < up for lo, up in zip(self.lower, self.upper, strict=True)):
            raise ProblemError(
                f"{self.name}: every lower bound must be below its upper"
            )
        if any(len(m) != len(self.lower) for m in self.minimizers):
            raise ProblemError(f"{self.name}: a minimizer has the wrong length")

    @property
    def dim(self) -> int:
        """The number of variables."""
        return len(self.lower)

    def _points(self, x: object) -> tuple[np.ndarray, bool]:
        array = np.asarray(x, dtype=float)
        single = array.ndim == 1
        if single:
            array = array[np.newaxis, :]
        if array.ndim != 2 or array.shape[1] != self.dim:
            raise ProblemError(
                f"{self.name}: points must have shape (d,) or (n, d) with d = "
                f"{self.dim}, not {np.shape(x)}"
            )
        if not np.all(np.isfinite(array)):
            raise ProblemError(f"{self.name}: every coordinate must be finite")
        return array, single

    def __call__(self, x: object) -> np.ndarray | float:
        """The function's value at one point ``(d,)`` or at ``n`` points ``(n, d)``."""
        array, single = self._points(x)
        values = self.function(array)
        return float(values[0]) if single else values

    def from_unit(self, u: object) -> np.ndarray:
        """Map points of the unit cube ``[0, 1]^d`` onto the problem's box."""
        array, single = self._points(u)
        lower, upper = np.asarray(self.lower), np.asarray(self.upper)
        mapped = lower + array * (upper - lower)
        return mapped[0] if single else mapped

    def to_unit(self, x: object) -> np.ndarray:
        """Map points of the problem's box onto the unit cube (the inverse of
        :meth:`from_unit`)."""
        array, single = self._points(x)
        lower, upper = np.asarray(self.lower), np.asarray(self.upper)
        mapped = (array - lower) / (upper - lower)
        return mapped[0] if single else mapped


# -- Branin ---------------------------------------------------------------------------------

_BRANIN_B = 5.1 / (4.0 * math.pi**2)
_BRANIN_C = 5.0 / math.pi
_BRANIN_R = 6.0
_BRANIN_S = 10.0
_BRANIN_T = 1.0 / (8.0 * math.pi)


def branin(x: np.ndarray) -> np.ndarray:
    """Branin on ``(n, 2)`` points: ``(x2 - b x1^2 + c x1 - r)^2 + s (1 - t) cos(x1) + s``
    with ``b = 5.1 / (4 pi^2)``, ``c = 5 / pi``, ``r = 6``, ``s = 10``, ``t = 1 / (8 pi)``."""
    x1, x2 = x[:, 0], x[:, 1]
    term = x2 - _BRANIN_B * x1**2 + _BRANIN_C * x1 - _BRANIN_R
    return term**2 + _BRANIN_S * (1.0 - _BRANIN_T) * np.cos(x1) + _BRANIN_S


BRANIN = AnalyticProblem(
    name="branin",
    lower=(-5.0, 0.0),
    upper=(10.0, 15.0),
    optimum=0.397887,
    minimizers=((-math.pi, 12.275), (math.pi, 2.275), (9.42478, 2.475)),
    source="Surjanovic & Bingham, branin.html; BoTorch 0.18.1 synthetic.Branin",
    function=branin,
)
"""Branin on ``[-5, 10] x [0, 15]``: three global minimizers, minimum 0.397887."""


# -- Hartmann -------------------------------------------------------------------------------

_HARTMANN_ALPHA = np.array([1.0, 1.2, 3.0, 3.2])
_HARTMANN_A = {
    3: np.array(
        [[3.0, 10.0, 30.0], [0.1, 10.0, 35.0], [3.0, 10.0, 30.0], [0.1, 10.0, 35.0]]
    ),
    6: np.array(
        [
            [10.0, 3.0, 17.0, 3.5, 1.7, 8.0],
            [0.05, 10.0, 17.0, 0.1, 8.0, 14.0],
            [3.0, 3.5, 1.7, 10.0, 17.0, 8.0],
            [17.0, 8.0, 0.05, 10.0, 0.1, 14.0],
        ]
    ),
}
_HARTMANN_P = {
    3: 1e-4
    * np.array(
        [
            [3689.0, 1170.0, 2673.0],
            [4699.0, 4387.0, 7470.0],
            [1091.0, 8732.0, 5547.0],
            [381.0, 5743.0, 8828.0],
        ]
    ),
    6: 1e-4
    * np.array(
        [
            [1312.0, 1696.0, 5569.0, 124.0, 8283.0, 5886.0],
            [2329.0, 4135.0, 8307.0, 3736.0, 1004.0, 9991.0],
            [2348.0, 1451.0, 3522.0, 2883.0, 3047.0, 6650.0],
            [4047.0, 8828.0, 8732.0, 5743.0, 1091.0, 381.0],
        ]
    ),
}


def hartmann(x: np.ndarray) -> np.ndarray:
    """Hartmann on ``(n, d)`` points, d = 3 or 6:
    ``-sum_i alpha_i exp(-sum_j A_ij (x_j - P_ij)^2)``."""
    d = x.shape[1]
    if d not in _HARTMANN_A:
        raise ProblemError(f"hartmann is defined here for d = 3 or 6, not {d}")
    diff = x[:, np.newaxis, :] - _HARTMANN_P[d][np.newaxis, :, :]
    inner = np.sum(_HARTMANN_A[d][np.newaxis, :, :] * diff**2, axis=2)
    return -np.sum(_HARTMANN_ALPHA[np.newaxis, :] * np.exp(-inner), axis=1)


HARTMANN3 = AnalyticProblem(
    name="hartmann3",
    lower=(0.0,) * 3,
    upper=(1.0,) * 3,
    optimum=-3.86278,
    minimizers=((0.114614, 0.555649, 0.852547),),
    source="Surjanovic & Bingham, hart3.html; BoTorch 0.18.1 synthetic.Hartmann(dim=3)",
    function=hartmann,
)
"""Hartmann in 3 dimensions on ``[0, 1]^3``: minimum -3.86278."""

HARTMANN6 = AnalyticProblem(
    name="hartmann6",
    lower=(0.0,) * 6,
    upper=(1.0,) * 6,
    optimum=-3.32237,
    minimizers=((0.20169, 0.150011, 0.476874, 0.275332, 0.311652, 0.6573),),
    source="Surjanovic & Bingham, hart6.html; BoTorch 0.18.1 synthetic.Hartmann(dim=6)",
    function=hartmann,
)
"""Hartmann in 6 dimensions on ``[0, 1]^6``: minimum -3.32237."""

PROBLEMS: dict[str, AnalyticProblem] = {
    p.name: p for p in (BRANIN, HARTMANN3, HARTMANN6)
}
"""The analytic problems by name."""
