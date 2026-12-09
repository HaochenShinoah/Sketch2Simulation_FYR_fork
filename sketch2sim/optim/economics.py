"""Capital-recovery helpers for the derived reporting columns (decision 12).

The optimizer never sees these numbers: CapEx stays the total module cost in
the cost year and OpEx the annual variable operating cost. The annualized
CapEx, the straight-line charge, TAC and the cost per tonne are derived columns
that E2 computes for every converged point and F1 recomputes for every
verified point; C0 stores the capital recovery factors of the workbook's
interest rates in ``settings_resolved.json`` (plan section 9.3).

:func:`real_trays` is the one sizing helper here: the tray count E2 costs a
column with (W13). It is not a derived column, since the column's cost is part
of CapEx; the rest of E2 is built at M2.
"""

from __future__ import annotations

import math


def crf(interest_rate: float, years: float) -> float:
    """Capital recovery factor i (1 + i)^n / ((1 + i)^n - 1).

    The closed form is 0 / 0 at i = 0, so that case returns 1 / n, the
    straight-line limit. (1 + i)^n - 1 is evaluated as expm1(n log1p(i)) so
    that small rates keep their precision.
    """
    if years <= 0:
        raise ValueError(f"years must be positive, got {years!r}")
    if interest_rate <= -1.0:
        raise ValueError(f"interest_rate must exceed -1, got {interest_rate!r}")
    if interest_rate == 0:
        return 1.0 / years
    growth_minus_one = math.expm1(years * math.log1p(interest_rate))
    return interest_rate * (growth_minus_one + 1.0) / growth_minus_one


def payback_charge(payback_years: float) -> float:
    """Annual capital charge of a simple payback period: 1 / n_payback."""
    if payback_years <= 0:
        raise ValueError(f"payback_years must be positive, got {payback_years!r}")
    return 1.0 / payback_years


# Relative width of the band above a whole number in which N / efficiency counts
# as that number. The binary 0.7 lies a few parts in 1e17 below 0.7, so 42 / 0.7
# evaluates to 60.00000000000001; the error of one division is far below 1e-12,
# and no tray efficiency is known to twelve digits.
_WHOLE_NUMBER_REL_TOL = 1e-12


def real_trays(n_stages: int, efficiency: float) -> int:
    """Real trays of a tray section: N / efficiency, rounded up.

    N is the stage count of the tray section, condenser and reboiler excluded;
    column height and tray cost use the result (W13). The division is guarded
    against floating-point error: a quotient that lies above a whole number by
    less than a relative 1e-12 is that number, so 42 stages at an efficiency of
    0.7 are 60 trays and 21 stages are 30 (``math.ceil`` of the two quotients
    gives 61 and 31). A stage count that is not a whole number of at least 1
    (a bool included), an efficiency outside (0, 1] and a quotient that is not
    finite raise ValueError.
    """
    if isinstance(n_stages, bool) or n_stages < 1 or n_stages % 1 != 0:
        raise ValueError(f"n_stages must be a whole number >= 1, got {n_stages!r}")
    if not 0.0 < efficiency <= 1.0:
        raise ValueError(f"efficiency must be in (0, 1], got {efficiency!r}")
    quotient = n_stages / efficiency
    if not math.isfinite(quotient):
        raise ValueError(
            f"n_stages / efficiency is not finite: {n_stages!r} / {efficiency!r}"
        )
    nearest = round(quotient)
    if quotient > nearest and math.isclose(
        quotient, nearest, rel_tol=_WHOLE_NUMBER_REL_TOL, abs_tol=0.0
    ):
        return nearest
    return math.ceil(quotient)
