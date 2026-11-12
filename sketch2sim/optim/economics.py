"""Capital-recovery helpers for the derived reporting columns (decision 12).

The optimizer never sees these numbers: CapEx stays the total module cost in
the cost year and OpEx the annual variable operating cost. The annualized
CapEx, the straight-line charge, TAC and the cost per tonne are derived columns
that E2 computes for every converged point and F1 recomputes for every
verified point; C0 stores the capital recovery factors of the workbook's
interest rates in ``settings_resolved.json`` (plan section 9.3).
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
