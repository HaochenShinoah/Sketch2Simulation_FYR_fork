"""Exact hypervolume for phase 3, the scalar predecessor, and B4/A14a arithmetic.

Decided and built here:

* :func:`hypervolume_1d`: on one minimized objective, the hypervolume of a set of feasible
  values against a reference value is ``max(0, reference - min(values))``, and 0 for no
  value.
* :func:`raises_hypervolume`: B4's test "raises the current base case's hypervolume by
  more than a relative 1e-3 or from zero" (:data:`B4_RELATIVE_RISE`).
* :func:`plateau`: A14a's arithmetic. "The improvement is the rise in hypervolume across
  the window, relative to its value before the window. A rise from zero counts as
  improving. Zero before and after the window is a plateau"; it is tested "not before
  ``hv_window`` of them exist" (plan section 9.4, row A14).

Not here: which rows the hypervolume is computed over, and the reference point itself
(points 10 and 13 of ``m_optimizer_brief.md``). The callers give the values.
"""

from __future__ import annotations

import math
import numbers
from collections.abc import Iterable, Sequence
from fractions import Fraction
from itertools import chain, pairwise

import numpy as np

__all__ = [
    "B4_RELATIVE_RISE",
    "HypervolumeError",
    "exact_hypervolume_contributions",
    "hypervolume",
    "hypervolume_1d",
    "hypervolume_contributions",
    "plateau",
    "raises_hypervolume",
]

B4_RELATIVE_RISE = 1e-3
"""B4: a success "raises the current base case's hypervolume by more than a relative
1e-3 or from zero" (plan section 9.4, row B4)."""


class HypervolumeError(ValueError):
    """A value or a limit the arithmetic refuses."""


def _number(value: object, what: str) -> float:
    if isinstance(value, bool) or not isinstance(value, numbers.Real):
        raise HypervolumeError(f"{what} must be a number, not {value!r}")
    try:
        number = float(value)
    except OverflowError as exc:
        raise HypervolumeError(f"{what} must be finite") from exc
    if not math.isfinite(number):
        raise HypervolumeError(f"{what} must be finite, not {number!r}")
    return number


def _hypervolume(value: object, what: str) -> float:
    number = _number(value, what)
    if number < 0:
        raise HypervolumeError(f"{what} must not be negative, not {number!r}")
    return number


def hypervolume_1d(values: Iterable[float], reference: float) -> float:
    """The hypervolume of feasible values of one minimized objective against the
    reference value: ``max(0, reference - min(values))``, 0 when there is none."""
    ref = _number(reference, "the reference value")
    best = math.inf
    for i, value in enumerate(values):
        best = min(best, _number(value, f"value {i}"))
    return 0.0 if best == math.inf else max(0.0, ref - best)


def _points_and_reference(
    points: Sequence[Sequence[float]], reference: Sequence[float]
) -> tuple[np.ndarray, np.ndarray]:
    """Validate the original numeric values before converting them to float."""
    ref = np.asarray(reference, dtype=object)
    if ref.ndim != 1 or ref.size < 2:
        raise HypervolumeError("the reference must contain at least two objectives")
    values = np.asarray(points, dtype=object)
    if values.shape == (0,):
        values = values.reshape(0, len(ref))
    if values.ndim != 2 or values.shape[1] != len(ref):
        raise HypervolumeError("each point must have one value per reference objective")
    ref = np.array([_number(v, "reference coordinate") for v in ref])
    values = np.fromiter((_number(v, "point coordinate") for v in values.flat), float)
    return values.reshape(-1, len(ref)), ref


def hypervolume(points: Sequence[Sequence[float]], reference: Sequence[float]) -> float:
    """Exact dominated volume for minimized points in the supplied reference's units.

    A box contributes only if it has positive width in every objective. The caller
    supplies the row population and maps both points and reference into the same frame.
    """
    import moocore

    values, ref = _points_and_reference(points, reference)
    inside = values[np.all(values < ref, axis=1)]
    if not len(inside):
        return 0.0
    return _hypervolume(moocore.hypervolume(inside, ref=ref), "dominated hypervolume")


def exact_hypervolume_contributions(
    points: Sequence[Sequence[float]], reference: Sequence[float]
) -> tuple[Fraction, ...]:
    """Measure each box's exclusively covered volume without subtracting two unions.

    Every finite float is an integer divided by a power of two. Map each axis onto its
    own exact integer lattice, sweep the exclusively covered cells, then restore the
    volume unit. The integer sums retain small positive losses and exact ties.
    """
    values, ref = _points_and_reference(points, reference)
    inside = np.flatnonzero(np.all(values < ref, axis=1)).tolist()
    totals = [0] * len(values)
    if not inside:
        return (Fraction(0),) * len(values)

    axes = []
    denominator = 1
    for axis in np.vstack((values[inside], ref)).T:
        ratios = [value.as_integer_ratio() for value in axis]
        axis_unit = max(d for _, d in ratios)
        axes.append([n << (axis_unit.bit_length() - d.bit_length()) for n, d in ratios])
        denominator *= axis_unit
    coordinates = list(zip(*axes, strict=True))
    upper = coordinates.pop()
    ordered = sorted(zip(coordinates, inside, strict=True))  # ascending x throughout

    def sweep(
        active: list[tuple[tuple[int, ...], int]], dim: int, thickness: int
    ) -> None:
        if dim > 2:
            # Within a slab the active lower-dimensional boxes stay the same.
            k = dim - 1
            levels = sorted({p[k] for p, _ in active}) + [upper[k]]
            for start, end in pairwise(levels):
                lower = [(p, i) for p, i in active if p[k] <= start]
                sweep(lower, k, thickness * (end - start))
            return

        # Over one x interval only the lowest y can be covered by a single box.
        # Its exclusive strip runs to the second-lowest y (including duplicates).
        lowest = second = upper[1]
        owner = -1
        for (p, i), (following, _) in pairwise(chain(active, [(upper, -1)])):
            if p[1] < lowest:
                second, lowest, owner = lowest, p[1], i
            elif p[1] < second:
                second = p[1]
            totals[owner] += (following[0] - p[0]) * (second - lowest) * thickness

    sweep(ordered, len(ref), 1)
    return tuple(Fraction(n, denominator) for n in totals)


def hypervolume_contributions(
    points: Sequence[Sequence[float]], reference: Sequence[float]
) -> tuple[float, ...]:
    """Exclusive losses rounded to float for reporting, in the original input order.

    The decision path uses the exact losses directly so rounding cannot change a centre.
    """
    return tuple(
        _hypervolume(value, "exclusive hypervolume")
        for value in exact_hypervolume_contributions(points, reference)
    )


def raises_hypervolume(before: float, after: float) -> bool:
    """B4: whether ``after`` raises ``before`` by more than a relative 1e-3, or from
    zero."""
    hv_before = _hypervolume(before, "the hypervolume before")
    hv_after = _hypervolume(after, "the hypervolume after")
    if hv_before == 0.0:
        return hv_after > 0.0
    return hv_after - hv_before > B4_RELATIVE_RISE * hv_before


def plateau(
    hypervolumes: Sequence[float],
    start: float,
    hv_window: int,
    hv_plateau_pct: float,
) -> bool:
    """A14a: whether the hypervolume has reached a plateau.

    ``hypervolumes[k]`` is the hypervolume after the ``k + 1``-th feasible row the rule
    counts (in order), and ``start`` the hypervolume before the first of them. The rule
    is tested only when ``hv_window`` of them exist; before that this returns False. The
    window is the last ``hv_window`` rows; its "value before the window" is the
    hypervolume after the row just before it, or ``start`` when the window begins with
    the first row. A rise from zero is improving; zero before and after is a plateau;
    otherwise the rise relative to the value before the window is compared with
    ``hv_plateau_pct`` percent.
    """
    if isinstance(hv_window, bool) or not isinstance(hv_window, int) or hv_window < 1:
        raise HypervolumeError(
            f"hv_window must be an integer of at least 1, not {hv_window!r}"
        )
    pct = _number(hv_plateau_pct, "hv_plateau_pct")
    if not pct > 0:
        raise HypervolumeError(f"hv_plateau_pct must be above 0, not {pct!r}")
    values = [_hypervolume(v, f"hypervolume {i}") for i, v in enumerate(hypervolumes)]
    first = _hypervolume(start, "the hypervolume before the first row")
    if len(values) < hv_window:
        return False
    before = values[-hv_window - 1] if len(values) > hv_window else first
    now = values[-1]
    if before == 0.0:
        return now == 0.0
    return (now - before) / before < pct / 100.0
