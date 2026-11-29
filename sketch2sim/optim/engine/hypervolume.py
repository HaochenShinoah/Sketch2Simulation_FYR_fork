"""The one-dimensional hypervolume of M2's loop and the arithmetic of the rules that read
it (the M2 cell of plan section 8: the trust-region rules (B4) and the plateau rule (A14a)
"use the one-dimensional hypervolume, OpEx against the OpEx of the reference point
(A15)").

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

__all__ = [
    "B4_RELATIVE_RISE",
    "HypervolumeError",
    "hypervolume_1d",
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
    number = float(value)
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
