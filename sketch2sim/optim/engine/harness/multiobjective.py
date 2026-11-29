"""The multi-objective harness problems of M2 (plan 7.1, "Before HYSYS (M2 first week)":
decision 11's LaMOO test "on BraninCurrin, VehicleSafety and C2-DTLZ2 with a synthetic
20 % failure region", and the VehicleSafety sequence; point 14 of
``orch_decisions_m_optimizer.md`` and of ``m_optimizer_brief.md``, 2026-11-28, auto
mode, for Haochen's confirmation).

**Source.** BoTorch 0.18.1, ``botorch/test_functions/multi_objective.py`` (the classes
``VehicleSafety``, ``BraninCurrin``, ``DTLZ``, ``DTLZ2`` and ``C2DTLZ2``) and
``botorch/test_functions/synthetic.py`` (``Branin``), read in the fork's ``.venv`` on
2026-11-28; MIT licence, copyright Meta Platforms, Inc. and affiliates. The numbers here
are the values BoTorch's ``forward`` gives with ``negate=False`` and no noise: every
objective is minimized.

* **VehicleSafety** (d = 5 on [1, 3]^5; f1, f2, f3): BoTorch's three polynomials
  (:data:`VEHICLE_SAFETY_POLYNOMIALS`); BoTorch cites R. Tanabe and H. Ishibuchi, "An
  easy-to-use real-world multi-objective optimization problem suite", Applied Soft
  Computing 89, 2020.
* **BraninCurrin** (d = 2 on [0, 1]^2; f1, f2): f1 is Branin at (15 x1 - 5, 15 x2), with
  the engine's :func:`~sketch2sim.optim.engine.problems.branin`; f2 is Currin,
  (1 - exp(-1 / (2 x2))) (2300 x1^3 + 1900 x1^2 + 2092 x1 + 60) / (100 x1^3 + 500 x1^2 +
  4 x1 + 20). This follows BoTorch's code, not its docstring: the docstring's Branin has
  "- 5" where the code (and Branin) has "- 6" and leaves out Branin's "+ 10", and its
  Currin has no brackets around the denominator. At x2 = 0 the factor is its limit 1, as
  torch's exp(-inf) = 0 gives.
* **C2DTLZ2** (d = 12, M = 2, so k = d - M + 1 = 11; f1, f2): DTLZ2, f1 = (1 + g)
  cos(x1 pi / 2), f2 = (1 + g) sin(x1 pi / 2), g = the sum over x2..x12 of (x - 0.5)^2,
  with BoTorch's C2 constraint of radius r = 0.2 as one slack ``"c"``, >= 0 met
  (BoTorch's sign: a positive ``evaluate_slack`` is feasible): c = -min(min1, min2),
  min1 = the least over i of (f_i - 1)^2 + the sum over j != i of (f_j^2 - r^2), min2 =
  the sum over i of ((f_i - 1 / sqrt(M))^2 - r^2). At M = 2 BoTorch's min2 subtracts
  2 r^2 where pymoo 0.6.2's ``constraint_c2`` (read in ``.venv``) subtracts r^2 once;
  the code here is BoTorch's, whose published maximum hypervolume belongs to it. The
  slack's scale is r^2 = 0.04 (:data:`C2DTLZ2_SLACK_SCALE`, chosen here: the harness's
  Branin disc slack is scaled by its squared radius, 50). Every feasible point has g <=
  sqrt(2) r = 0.2828.

**Failure regions** (point 14: a stage-1 failure, ``Outcome(crashed=True)``, no
objective and no slack; each about :data:`FAILURE_SHARE` of the box, "placed off the
fronts"). Each is an open set, so its boundary converges:

* BraninCurrin: the central disc ||u - 0.5||_2 < 0.2523 in unit coordinates (its area
  is pi 0.2523^2 = 0.19998);
* VehicleSafety: the central ball ||u - 0.5||_2 < 0.5201 in unit inputs u = (x - 1) / 2
  (the share is 0.2002 by a Monte Carlo of 4 x 10^6 seeded points, done here);
* C2DTLZ2: g > 1.1251 (0.1995 by the same Monte Carlo). It holds no feasible point.

Each problem's ``*_nofail`` variant (:data:`NOFAIL_SUFFIX`) is the same problem without
its failure region. Checked here on samples, not proven: no non-dominated point of a
2001 x 2001 grid of BraninCurrin, nor of 300 000 random VehicleSafety points, lies in
the failure region (the nearest lie 0.492 and 0.770 from the centre).

**The base point** is u = 0.25 in every coordinate (``BASE_U`` of the harness's
problems). It never fails: ||u - 0.5|| = 0.3536 > 0.2523 and 0.5590 > 0.5201, and g =
11 / 16 = 0.6875 < 1.1251. C2DTLZ2's base point is infeasible (c = -0.6496).

**The protocol** of the harness (``harness/problems.py``): each problem has a ``name``,
``dim``, ``optimum`` (nan: a multi-objective problem has no single optimum), ``spec()``
(x1..xd on the box, ``initial`` at the base point, all searched; the objectives f1..fm
minimized; ``gp_slacks`` the slack ids, ``("c",)`` for C2DTLZ2 and none otherwise) and
``evaluate(x)``, which gives ``Outcome(crashed=True)`` in the failure region and else
``objectives={"f1": .., "f2": .., ("f3": ..)}`` with ``slacks`` and ``scaled_slacks`` by
id (empty for an unconstrained problem). :data:`PROBLEMS` registers them for
``all_problems()``.

**Literature numbers**, shown "only for comparison with the literature" (point 14: the
reported hypervolumes use point 13's pooled reference point): BoTorch's ``_ref_point``
and ``_max_hv`` of the problems without a failure region. VehicleSafety: [1864.72022,
11.81993945, 0.2903999384] ("1.1 * the nadir point" of Tanabe and Ishibuchi's
approximate front) and 246.81607081187002 (from that front). BraninCurrin: [18, 6] and
59.36011874867746 ("approximated using NSGA-II"). C2DTLZ2: 1.1 per objective (DTLZ2's
``_ref_val``) and 0.3996406303723544 ("approximate from nsga-ii").

**Box minima** (plan 7.1: the best value found on each objective is read "against that
objective's minimum over the box outside the failure region"). VehicleSafety:
(1661.707822, 6.142800, 0.039400), point 14's numbers, at the corners x = (1, 1, 1, 1,
1), (1, 3, 3, 1, 1) and (1, 1, 3, 3, 3) (found here among the 32 corners; 300 L-BFGS-B
starts per objective found nothing lower). Added here for the other two: BraninCurrin,
Branin's 5 / (4 pi) at its three minimizers mapped onto the unit square, and Currin's
3 (1 - exp(-1/2)) at (0, 1); C2DTLZ2, 0 and 0 at (1, 0.5, ..., 0.5) and (0, 0.5, ...,
0.5) (cos(pi / 2) is 6.1e-17 in floating point). Every failure region misses every one
of them.

numpy only: torch and BoTorch appear in the tests alone.
"""

from __future__ import annotations

import dataclasses
import math
from collections.abc import Callable
from dataclasses import dataclass, field

import numpy as np

from sketch2sim.optim.engine.harness.problems import BASE_U, Outcome
from sketch2sim.optim.engine.problems import BRANIN, ProblemError, branin
from sketch2sim.optim.engine.space import Candidate, ObjectiveSpec, SearchSpec

__all__ = [
    "BRANIN_CURRIN",
    "BRANIN_CURRIN_BOX_MINIMA",
    "BRANIN_CURRIN_BOX_MINIMIZERS",
    "BRANIN_CURRIN_FAILURE_RADIUS",
    "BRANIN_CURRIN_MAX_HV",
    "BRANIN_CURRIN_REF_POINT",
    "C2DTLZ2",
    "C2DTLZ2_BOX_MINIMA",
    "C2DTLZ2_BOX_MINIMIZERS",
    "C2DTLZ2_DIM",
    "C2DTLZ2_FAILURE_LIMIT",
    "C2DTLZ2_MAX_HV",
    "C2DTLZ2_OBJECTIVES",
    "C2DTLZ2_RADIUS",
    "C2DTLZ2_REF_POINT",
    "C2DTLZ2_SLACK_ID",
    "C2DTLZ2_SLACK_SCALE",
    "FAILURE_SHARE",
    "NOFAIL_SUFFIX",
    "PROBLEMS",
    "UNIT_CENTRE",
    "VEHICLE_SAFETY",
    "VEHICLE_SAFETY_BOX_MINIMA",
    "VEHICLE_SAFETY_BOX_MINIMIZERS",
    "VEHICLE_SAFETY_FAILURE_RADIUS",
    "VEHICLE_SAFETY_MAX_HV",
    "VEHICLE_SAFETY_POLYNOMIALS",
    "VEHICLE_SAFETY_REF_POINT",
    "CentralBall",
    "DistanceSumAbove",
    "MultiObjectiveProblem",
    "branin_currin",
    "c2dtlz2_slack",
    "dtlz2",
    "objective_ids",
    "vehicle_safety",
]

UNIT_LOWER = 0.0
UNIT_UPPER = 1.0
"""BraninCurrin's and C2DTLZ2's box, [0, 1] in every coordinate (BoTorch's ``_bounds``),
and the unit cube."""

UNIT_CENTRE = 0.5
"""The centre of the unit cube in every coordinate: the centre of the failure balls."""

FAILURE_SHARE = 0.2
"""The share of the box each failure region takes (point 14: "20 % failure regions")."""

NOFAIL_SUFFIX = "_nofail"
"""The name suffix of a problem's variant without its failure region."""

OBJECTIVE_PREFIX = "f"
"""The objectives' ids are ``f1``, ``f2`` (and ``f3``)."""


def objective_ids(count: int) -> tuple[str, ...]:
    """The ids of ``count`` objectives: ``f1`` .. ``f<count>``."""
    return tuple(f"{OBJECTIVE_PREFIX}{i + 1}" for i in range(count))


# -- VehicleSafety ---------------------------------------------------------------------

VEHICLE_SAFETY_LOWER = 1.0
VEHICLE_SAFETY_UPPER = 3.0
VEHICLE_SAFETY_DIM = 5
"""BoTorch's ``_bounds = [(1.0, 3.0)] * 5``."""

VEHICLE_SAFETY_POLYNOMIALS: tuple[tuple[tuple[float, tuple[int, ...]], ...], ...] = (
    (
        (1640.2823, ()),
        (2.3573285, (1,)),
        (2.3220035, (2,)),
        (4.5688768, (3,)),
        (7.7213633, (4,)),
        (4.4559504, (5,)),
    ),
    (
        (6.5856, ()),
        (1.15, (1,)),
        (-1.0427, (2,)),
        (0.9738, (3,)),
        (0.8364, (4,)),
        (-0.3695, (1, 4)),
        (0.0861, (1, 5)),
        (0.3628, (2, 4)),
        (-0.1106, (1, 1)),
        (-0.3437, (3, 3)),
        (0.1764, (4, 4)),
    ),
    (
        (-0.0551, ()),
        (0.0181, (1,)),
        (0.1024, (2,)),
        (0.0421, (3,)),
        (-0.0073, (1, 2)),
        (0.024, (2, 3)),
        (-0.0118, (2, 4)),
        (-0.0204, (3, 4)),
        (-0.008, (3, 5)),
        (-0.0241, (2, 2)),
        (0.0109, (4, 4)),
    ),
)
"""f1, f2 and f3 of BoTorch's ``VehicleSafety._evaluate_true``, term by term in
BoTorch's order: (coefficient, the numbers of the variables X1..X5 it multiplies), so
``(-0.3695, (1, 4))`` is ``- 0.3695 * X1 * X4`` and ``(-0.1106, (1, 1))`` is
``- 0.1106 * X1.pow(2)``."""

VEHICLE_SAFETY_REF_POINT = (1864.72022, 11.81993945, 0.2903999384)
VEHICLE_SAFETY_MAX_HV = 246.81607081187002
"""BoTorch's ``_ref_point`` and ``_max_hv``: only for comparison with the literature."""

VEHICLE_SAFETY_FAILURE_RADIUS = 0.5201
"""The failure ball's radius in unit inputs (point 14)."""

VEHICLE_SAFETY_BOX_MINIMA = (1661.707822, 6.142800, 0.039400)
"""Each objective's minimum over the box outside the failure region (point 14)."""

VEHICLE_SAFETY_BOX_MINIMIZERS: tuple[tuple[tuple[float, ...], ...], ...] = (
    ((1.0, 1.0, 1.0, 1.0, 1.0),),
    ((1.0, 3.0, 3.0, 1.0, 1.0),),
    ((1.0, 1.0, 3.0, 3.0, 3.0),),
)
"""Where the box minima lie, per objective (corners of the box, found here)."""


def _polynomial(
    x: np.ndarray, terms: tuple[tuple[float, tuple[int, ...]], ...]
) -> np.ndarray:
    total = np.zeros(x.shape[0])
    for coefficient, variables in terms:
        term = np.full(x.shape[0], coefficient)
        for number in variables:
            term = term * x[:, number - 1]
        total = total + term
    return total


def vehicle_safety(x: np.ndarray) -> np.ndarray:
    """VehicleSafety on ``(n, 5)`` points of [1, 3]^5: the ``(n, 3)`` values f1, f2,
    f3."""
    return np.stack(
        [_polynomial(x, terms) for terms in VEHICLE_SAFETY_POLYNOMIALS], axis=1
    )


# -- BraninCurrin ----------------------------------------------------------------------

BRANIN_CURRIN_DIM = 2
"""BoTorch's ``_bounds = [(0.0, 1.0), (0.0, 1.0)]``."""

BRANIN_SPAN = 15.0
BRANIN_SHIFT = 5.0
"""BoTorch's ``_rescaled_branin``: Branin at ``(15 X0 - 5, 15 X1)``."""

CURRIN_NUMERATOR = (2300.0, 1900.0, 2092.0, 60.0)
CURRIN_DENOMINATOR = (100.0, 500.0, 4.0, 20.0)
"""Currin's cubics in x1, the coefficients of x1^3, x1^2, x1 and 1 (BoTorch's
``_currin``)."""

CURRIN_EXPONENT_FACTOR = 2.0
"""Currin's factor ``1 - exp(-1 / (2 x2))``."""

BRANIN_CURRIN_REF_POINT = (18.0, 6.0)
BRANIN_CURRIN_MAX_HV = 59.36011874867746
"""BoTorch's ``_ref_point`` and ``_max_hv``: only for comparison with the literature."""

BRANIN_CURRIN_FAILURE_RADIUS = 0.2523
"""The failure disc's radius in unit coordinates (point 14)."""

_BRANIN_MINIMUM = 5.0 / (4.0 * math.pi)
"""Branin's minimum, 5 / (4 pi) = 0.397887 (BoTorch's ``_optimal_value``, rounded)."""

_CURRIN_MINIMIZER = (UNIT_LOWER, UNIT_UPPER)
_CURRIN_MINIMUM = (
    CURRIN_NUMERATOR[-1]
    / CURRIN_DENOMINATOR[-1]
    * (1.0 - math.exp(-1.0 / (CURRIN_EXPONENT_FACTOR * _CURRIN_MINIMIZER[1])))
)
"""Currin's minimum on the box, 3 (1 - exp(-1/2)) = 1.180408 at (0, 1): the factor
falls with x2, and the ratio of the cubics is least, 60 / 20, at x1 = 0."""

BRANIN_CURRIN_BOX_MINIMA = (_BRANIN_MINIMUM, _CURRIN_MINIMUM)
BRANIN_CURRIN_BOX_MINIMIZERS: tuple[tuple[tuple[float, ...], ...], ...] = (
    tuple(tuple(float(v) for v in BRANIN.to_unit(m)) for m in BRANIN.minimizers),
    (_CURRIN_MINIMIZER,),
)
"""The box minima and where they lie: Branin's three minimizers (the engine's
``BRANIN.minimizers``) mapped onto the unit square, and Currin's (0, 1)."""


def _cubic(
    coefficients: tuple[float, float, float, float], x: np.ndarray
) -> np.ndarray:
    a, b, c, d = coefficients
    return a * x**3 + b * x**2 + c * x + d


def branin_currin(x: np.ndarray) -> np.ndarray:
    """BraninCurrin on ``(n, 2)`` points of [0, 1]^2: the ``(n, 2)`` values, Branin at
    ``(15 x1 - 5, 15 x2)`` and Currin (BoTorch's code)."""
    x1, x2 = x[:, 0], x[:, 1]
    f1 = branin(np.stack([BRANIN_SPAN * x1 - BRANIN_SHIFT, BRANIN_SPAN * x2], axis=1))
    with np.errstate(divide="ignore", over="ignore"):
        factor = np.where(
            x2 > 0.0, 1.0 - np.exp(-1.0 / (CURRIN_EXPONENT_FACTOR * x2)), 1.0
        )
    f2 = factor * _cubic(CURRIN_NUMERATOR, x1) / _cubic(CURRIN_DENOMINATOR, x1)
    return np.stack([f1, f2], axis=1)


# -- C2DTLZ2 ---------------------------------------------------------------------------

C2DTLZ2_DIM = 12
C2DTLZ2_OBJECTIVES = 2
"""d = 12 and M = 2 (point 14), so k = d - M + 1 = 11 distance inputs x2..x12."""

DTLZ2_CENTRE = 0.5
"""DTLZ2's g sums (x - 0.5)^2 over the distance inputs."""

C2DTLZ2_RADIUS = 0.2
"""BoTorch's ``C2DTLZ2._r``."""

C2DTLZ2_SLACK_ID = "c"
C2DTLZ2_SLACK_SCALE = C2DTLZ2_RADIUS**2
"""The slack's id and its scale, r^2 = 0.04 (chosen here; see the module docstring)."""

C2DTLZ2_REF_VALUE = 1.1
C2DTLZ2_REF_POINT = (C2DTLZ2_REF_VALUE,) * C2DTLZ2_OBJECTIVES
C2DTLZ2_MAX_HV = 0.3996406303723544
"""BoTorch's ``_ref_val`` per objective and ``C2DTLZ2._max_hv``: only for comparison
with the literature."""

C2DTLZ2_FAILURE_LIMIT = 1.1251
"""A point fails when g, over its last 11 inputs, exceeds this (point 14)."""

_C2DTLZ2_K = C2DTLZ2_DIM - C2DTLZ2_OBJECTIVES + 1
_C2DTLZ2_CENTRES = (DTLZ2_CENTRE,) * _C2DTLZ2_K
C2DTLZ2_BOX_MINIMA = (0.0, 0.0)
C2DTLZ2_BOX_MINIMIZERS: tuple[tuple[tuple[float, ...], ...], ...] = (
    ((UNIT_UPPER, *_C2DTLZ2_CENTRES),),
    ((UNIT_LOWER, *_C2DTLZ2_CENTRES),),
)
"""The box minima, 0 and 0, at x1 = 1 and x1 = 0 with g = 0."""


def dtlz2(x: np.ndarray, m: int) -> np.ndarray:
    """DTLZ2 with ``m`` objectives on ``(n, d)`` points of [0, 1]^d: the ``(n, m)``
    values, as BoTorch's ``DTLZ2._evaluate_true`` computes them."""
    k = x.shape[1] - m + 1
    g_plus_one = 1.0 + np.sum((x[:, -k:] - DTLZ2_CENTRE) ** 2, axis=1)
    half_pi = math.pi / 2
    values = []
    for i in range(m):
        last = m - 1 - i
        value = g_plus_one * np.prod(np.cos(x[:, :last] * half_pi), axis=1)
        if i > 0:
            value = value * np.sin(x[:, last] * half_pi)
        values.append(value)
    return np.stack(values, axis=1)


def c2dtlz2_slack(f: np.ndarray, r: float = C2DTLZ2_RADIUS) -> np.ndarray:
    """The C2 constraint's slack on ``(n, M)`` objective values, >= 0 met: the ``(n,)``
    values ``-min(min1, min2)`` of BoTorch's ``C2DTLZ2._evaluate_slack_true``."""
    m = f.shape[1]
    others = np.array([[j for j in range(m) if j != i] for i in range(m)], dtype=int)
    term1 = (f - 1.0) ** 2
    term2 = np.sum(f[:, others] ** 2 - r**2, axis=2)
    min1 = np.min(term1 + term2, axis=1)
    min2 = np.sum((f - 1.0 / math.sqrt(m)) ** 2 - r**2, axis=1)
    return -np.minimum(min1, min2)


def _c2dtlz2(x: np.ndarray) -> np.ndarray:
    return dtlz2(x, C2DTLZ2_OBJECTIVES)


def _c2dtlz2_constraint(x: np.ndarray, f: np.ndarray) -> np.ndarray:
    return c2dtlz2_slack(f)[:, np.newaxis]


# -- the failure regions ---------------------------------------------------------------


@dataclass(frozen=True)
class CentralBall:
    """A failure region: the open ball ``||u - 0.5||_2 < radius`` of the unit cube."""

    radius: float

    def __call__(self, u: np.ndarray) -> np.ndarray:
        """Whether each of ``(n, d)`` unit points fails: ``(n,)`` booleans."""
        return np.linalg.norm(u - UNIT_CENTRE, axis=-1) < self.radius


@dataclass(frozen=True)
class DistanceSumAbove:
    """A failure region: the sum over the last ``count`` unit coordinates of
    ``(u - 0.5)^2`` exceeds ``limit`` (C2DTLZ2's g > ``limit``)."""

    count: int
    limit: float

    def __call__(self, u: np.ndarray) -> np.ndarray:
        """Whether each of ``(n, d)`` unit points fails: ``(n,)`` booleans."""
        tail = u[..., -self.count :]
        return np.sum((tail - UNIT_CENTRE) ** 2, axis=-1) > self.limit


# -- the problems ----------------------------------------------------------------------


@dataclass(frozen=True)
class MultiObjectiveProblem:
    """A minimized multi-objective harness problem with an optional failure region.

    ``function`` maps ``(n, d)`` points of the box to ``(n, m)`` objective values, and
    ``constraint`` maps the points and those values to ``(n, k)`` signed slacks (>= 0
    met), one per ``slack_ids`` entry, each divided by its ``slack_scales`` entry for
    the scaled slack. ``failure`` takes ``(n, d)`` unit points. ``literature_ref_point``
    and ``literature_max_hv`` are BoTorch's published numbers, only for comparison with
    the literature; ``box_minima`` holds each objective's minimum over the box outside
    the failure region and ``box_minimizers`` where it lies (one tuple of points per
    objective). ``optimum`` is nan: a multi-objective problem has no single optimum.
    """

    name: str
    lower: tuple[float, ...]
    upper: tuple[float, ...]
    objective_ids: tuple[str, ...]
    function: Callable[[np.ndarray], np.ndarray] = field(repr=False)
    slack_ids: tuple[str, ...] = ()
    slack_scales: tuple[float, ...] = ()
    constraint: Callable[[np.ndarray, np.ndarray], np.ndarray] | None = field(
        default=None, repr=False
    )
    failure: CentralBall | DistanceSumAbove | None = None
    literature_ref_point: tuple[float, ...] = ()
    literature_max_hv: float = math.nan
    box_minima: tuple[float, ...] = ()
    box_minimizers: tuple[tuple[tuple[float, ...], ...], ...] = ()
    source: str = ""
    optimum: float = math.nan

    def __post_init__(self) -> None:
        d, m = len(self.lower), len(self.objective_ids)
        if not d or len(self.upper) != d:
            raise ProblemError(f"{self.name}: lower and upper must have one length")
        if not all(lo < up for lo, up in zip(self.lower, self.upper, strict=True)):
            raise ProblemError(
                f"{self.name}: every lower bound must be below its upper"
            )
        if not m or len(set(self.objective_ids)) != m:
            raise ProblemError(f"{self.name}: the objective ids must be unique")
        k = len(self.slack_ids)
        if len(set(self.slack_ids)) != k or len(self.slack_scales) != k:
            raise ProblemError(f"{self.name}: one unique id and one scale per slack")
        if not all(math.isfinite(s) and s > 0 for s in self.slack_scales):
            raise ProblemError(f"{self.name}: every slack scale must be above 0")
        if (self.constraint is None) != (not self.slack_ids):
            raise ProblemError(
                f"{self.name}: slack ids need a constraint, and only they"
            )
        for what in ("literature_ref_point", "box_minima", "box_minimizers"):
            if len(getattr(self, what)) not in (0, m):
                raise ProblemError(f"{self.name}: {what} needs one entry per objective")
        for minimizers in self.box_minimizers:
            for point in minimizers:
                self._inside(self._points(point)[0])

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

    def _inside(self, array: np.ndarray) -> np.ndarray:
        if np.any(array < np.asarray(self.lower)) or np.any(
            array > np.asarray(self.upper)
        ):
            raise ProblemError(f"{self.name}: a point lies outside the box")
        return array

    def from_unit(self, u: object) -> np.ndarray:
        """Map points of the unit cube ``[0, 1]^d`` onto the problem's box."""
        array, single = self._points(u)
        lower, upper = np.asarray(self.lower), np.asarray(self.upper)
        mapped = lower + array * (upper - lower)
        return mapped[0] if single else mapped

    def to_unit(self, x: object) -> np.ndarray:
        """Map points of the box onto the unit cube (the inverse of
        :meth:`from_unit`)."""
        array, single = self._points(x)
        lower, upper = np.asarray(self.lower), np.asarray(self.upper)
        mapped = (array - lower) / (upper - lower)
        return mapped[0] if single else mapped

    def objective_values(self, x: object) -> np.ndarray:
        """The objectives at one point ``(d,)`` -> ``(m,)``, or at ``(n, d)`` ->
        ``(n, m)``; a point outside the box is refused. These are the functions
        themselves: only :meth:`evaluate` applies the failure region."""
        array, single = self._points(x)
        values = self.function(self._inside(array))
        return values[0] if single else values

    def slack_values(self, x: object) -> np.ndarray:
        """The signed slacks at one point ``(d,)`` -> ``(k,)``, or at ``(n, d)`` ->
        ``(n, k)`` (k = 0 for an unconstrained problem), failure region or not."""
        array, single = self._points(x)
        array = self._inside(array)
        if self.constraint is None:
            values = np.zeros((array.shape[0], 0))
        else:
            values = self.constraint(array, self.function(array))
        return values[0] if single else values

    def crashes(self, u: object) -> bool | np.ndarray:
        """Whether unit point(s) lie in the failure region (a stage-1 failure): a bool
        for one point ``(d,)``, ``(n,)`` booleans for ``(n, d)``."""
        array, single = self._points(u)
        if self.failure is None:
            failed = np.zeros(array.shape[0], dtype=bool)
        else:
            failed = np.asarray(self.failure(array), dtype=bool)
        return bool(failed[0]) if single else failed

    def spec(self) -> SearchSpec:
        """The search spec: x1..xd on the box, initial at :data:`BASE_U` in every unit
        coordinate, the objectives minimized, the slacks as the GP's slacks."""
        base = self.from_unit(np.full(self.dim, BASE_U))
        candidates = tuple(
            Candidate(f"x{i + 1}", lo, up, float(base[i]), True)
            for i, (lo, up) in enumerate(zip(self.lower, self.upper, strict=True))
        )
        objectives = tuple(ObjectiveSpec(i, "min") for i in self.objective_ids)
        return SearchSpec(candidates, objectives, self.slack_ids)

    def evaluate(self, x: np.ndarray) -> Outcome:
        """The outcome at one point ``(d,)`` of the box: crashed in the failure region,
        else the objectives and the signed and scaled slacks by id."""
        point = np.asarray(x, dtype=float)
        if point.ndim != 1:
            raise ProblemError(f"{self.name}: evaluate takes one point of shape (d,)")
        array = self._inside(self._points(point)[0])
        if self.crashes(self.to_unit(array[0])):
            return Outcome(True)
        values = self.function(array)
        objectives = {
            i: float(v) for i, v in zip(self.objective_ids, values[0], strict=True)
        }
        slacks: dict[str, float] = {}
        if self.constraint is not None:
            signed = self.constraint(array, values)[0]
            slacks = {i: float(v) for i, v in zip(self.slack_ids, signed, strict=True)}
        scaled = {
            i: slacks[i] / s
            for i, s in zip(self.slack_ids, self.slack_scales, strict=True)
        }
        return Outcome(
            False, slacks=slacks, scaled_slacks=scaled, objectives=objectives
        )


_SOURCE = "BoTorch 0.18.1, botorch/test_functions/multi_objective.py"

VEHICLE_SAFETY = MultiObjectiveProblem(
    name="vehicle_safety",
    lower=(VEHICLE_SAFETY_LOWER,) * VEHICLE_SAFETY_DIM,
    upper=(VEHICLE_SAFETY_UPPER,) * VEHICLE_SAFETY_DIM,
    objective_ids=objective_ids(len(VEHICLE_SAFETY_POLYNOMIALS)),
    function=vehicle_safety,
    failure=CentralBall(VEHICLE_SAFETY_FAILURE_RADIUS),
    literature_ref_point=VEHICLE_SAFETY_REF_POINT,
    literature_max_hv=VEHICLE_SAFETY_MAX_HV,
    box_minima=VEHICLE_SAFETY_BOX_MINIMA,
    box_minimizers=VEHICLE_SAFETY_BOX_MINIMIZERS,
    source=f"{_SOURCE}, VehicleSafety",
)
"""VehicleSafety with its failure ball."""

BRANIN_CURRIN = MultiObjectiveProblem(
    name="branin_currin",
    lower=(UNIT_LOWER,) * BRANIN_CURRIN_DIM,
    upper=(UNIT_UPPER,) * BRANIN_CURRIN_DIM,
    objective_ids=objective_ids(len(BRANIN_CURRIN_REF_POINT)),
    function=branin_currin,
    failure=CentralBall(BRANIN_CURRIN_FAILURE_RADIUS),
    literature_ref_point=BRANIN_CURRIN_REF_POINT,
    literature_max_hv=BRANIN_CURRIN_MAX_HV,
    box_minima=BRANIN_CURRIN_BOX_MINIMA,
    box_minimizers=BRANIN_CURRIN_BOX_MINIMIZERS,
    source=f"{_SOURCE}, BraninCurrin (its code, not its docstring)",
)
"""BraninCurrin with its failure disc."""

C2DTLZ2 = MultiObjectiveProblem(
    name="c2dtlz2",
    lower=(UNIT_LOWER,) * C2DTLZ2_DIM,
    upper=(UNIT_UPPER,) * C2DTLZ2_DIM,
    objective_ids=objective_ids(C2DTLZ2_OBJECTIVES),
    function=_c2dtlz2,
    slack_ids=(C2DTLZ2_SLACK_ID,),
    slack_scales=(C2DTLZ2_SLACK_SCALE,),
    constraint=_c2dtlz2_constraint,
    failure=DistanceSumAbove(_C2DTLZ2_K, C2DTLZ2_FAILURE_LIMIT),
    literature_ref_point=C2DTLZ2_REF_POINT,
    literature_max_hv=C2DTLZ2_MAX_HV,
    box_minima=C2DTLZ2_BOX_MINIMA,
    box_minimizers=C2DTLZ2_BOX_MINIMIZERS,
    source=f"{_SOURCE}, C2DTLZ2(dim=12, num_objectives=2)",
)
"""C2DTLZ2 (d = 12, M = 2) with its constraint and its failure region."""


def _nofail(problem: MultiObjectiveProblem) -> MultiObjectiveProblem:
    return dataclasses.replace(
        problem, name=f"{problem.name}{NOFAIL_SUFFIX}", failure=None
    )


PROBLEMS: dict[str, MultiObjectiveProblem] = {
    p.name: p
    for base in (VEHICLE_SAFETY, BRANIN_CURRIN, C2DTLZ2)
    for p in (base, _nofail(base))
}
"""The multi-objective harness problems by name, each with its ``*_nofail`` variant
(picked up by :func:`~sketch2sim.optim.engine.harness.problems.all_problems`)."""
