"""Pure functions for the input side of a new case (stream C-CB; amendments 4 and 6).

When an answer sheet gives a feed on a mass basis or a pressure as gauge, or
answers a column's stage count, feed stage or start reflux "not given", the
spec loop (stream B-S1) calls these functions. They read no file, start no
HYSYS and make no model call. A bad input raises a named error, a subclass of
:class:`CaseBasisError`.

Every number of this file is in :data:`CONSTANTS`, with its book, its table or
equation, and its page. A constant chosen by hand is marked ``DEFAULT``
(RULES.md rules 5 and 19); the others are a constant of a cited equation or
the definition of a unit. All of them were fixed in this file before any
function was run on any case. Molecular weights and boiling points are
arguments: the file holds no species list. No purity is converted here: the
settings workbook holds a mole fraction.

The column rules (:func:`default_stages`, :func:`default_reflux`) see the
column as a binary of its two key components: every ``x`` is the light key's
mole fraction, and the heavy key's is ``1 - x``. For a stream with more
components this is an approximation: the distillate-to-bottoms ratio of the
Kirkbride equation and the Underwood root are then those of the two keys
alone, and the non-key components are not counted.

Books, each read in place by stream C-CB on 1 December 2026:

- Perry's 8e: Green and Perry (eds.), Perry's Chemical Engineers' Handbook,
  8th ed., McGraw-Hill, 2008.
- Seider 4e: Seider, Lewin, Seader, Widagdo, Gani and Ng, Product and Process
  Design Principles: Synthesis, Analysis and Evaluation, 4th ed., Wiley, 2017.
- Towler and Sinnott 2008: Towler and Sinnott, Chemical Engineering Design:
  Principles, Practice and Economics of Plant and Process Design, Elsevier,
  2008.
- Turton 4e: Turton, Bailie, Whiting, Shaeiwitz and Bhattacharyya, Analysis,
  Synthesis, and Design of Chemical Processes, 4th ed., Prentice Hall, 2012.
  Its PDF prints no page numbers; the pages named are physical PDF pages.
- Couper 2e: Couper, Penney, Fair and Walas, Chemical Process Equipment:
  Selection and Design, 2nd ed., Elsevier, 2005.
"""

from __future__ import annotations

import decimal
import math
import numbers
from collections.abc import Mapping
from dataclasses import dataclass

__all__ = [
    "CONSTANTS",
    "COMPOSITION_BASES",
    "DEFAULT_RULES",
    "FLOW_UNITS",
    "KPA_PER_UNIT",
    "CaseBasisError",
    "Constant",
    "FractionError",
    "InputValueError",
    "MolarFeed",
    "RefluxEstimate",
    "SeparationError",
    "StageEstimate",
    "UnknownUnitError",
    "VolatilityError",
    "alpha_from_boiling_points",
    "default_reflux",
    "default_stages",
    "mass_to_molar_feed",
    "to_kpa_abs",
]

PERRY_8E = (
    "Green and Perry (eds.), Perry's Chemical Engineers' Handbook, 8th ed., "
    "McGraw-Hill, 2008"
)
SEIDER_4E = (
    "Seider, Lewin, Seader, Widagdo, Gani and Ng, Product and Process Design "
    "Principles: Synthesis, Analysis and Evaluation, 4th ed., Wiley, 2017"
)
TOWLER_2008 = (
    "Towler and Sinnott, Chemical Engineering Design: Principles, Practice and "
    "Economics of Plant and Process Design, Elsevier, 2008"
)


# --------------------------------------------------------------------------
# Constants


@dataclass(frozen=True)
class Constant:
    """One number of this file, with its source.

    ``kind`` is ``"DEFAULT"`` for a constant chosen by hand (a handbook value,
    RULES.md rule 19), ``"equation"`` for a constant of a cited equation, and
    ``"unit"`` for the definition of a unit or of a reference state.
    """

    name: str
    value: float
    unit: str
    kind: str
    meaning: str
    book: str
    locator: str


CONSTANTS: dict[str, Constant] = {}


def _constant(
    name: str, value: float, unit: str, kind: str, meaning: str, book: str, locator: str
) -> float:
    CONSTANTS[name] = Constant(name, value, unit, kind, meaning, book, locator)
    return value


# DEFAULT: a gauge reading is taken against the standard atmosphere.
ATMOSPHERE_KPA = _constant(
    "ATMOSPHERE_KPA",
    101.325,
    "kPa",
    "DEFAULT",
    "the atmospheric pressure added to a gauge reading: the standard atmosphere",
    PERRY_8E,
    "Table 1-14 (Fundamental physical constants), p. 1-20: 1 atm = 101,325 N/m2; "
    "Section 10, p. 10-8: the normal (standard) barometric pressure, 101.325 kPa",
)

# DEFAULT: Trouton's rule, for the relative volatility from boiling points.
TROUTON_RATIO = _constant(
    "TROUTON_RATIO",
    10.0,
    "-",
    "DEFAULT",
    "the latent heat of vaporization at the normal boiling point divided by "
    "R times the normal boiling point (Trouton's rule)",
    PERRY_8E,
    "Section 4, p. 4-13: Trouton's rule, the latent heat at the normal boiling "
    "point about 10 R Tn",
)

# DEFAULT: the stage count as a multiple of the Fenske minimum.
STAGE_MULTIPLE = _constant(
    "STAGE_MULTIPLE",
    2.0,
    "-",
    "DEFAULT",
    "the number of equilibrium stages as a multiple of the Fenske minimum",
    SEIDER_4E,
    "Section 13.2, Step 4, p. 388: N/Nmin about 2 at R/Rmin = 1.3. The same "
    "value: Turton 4e, Table 11.13, item 6 (PDF p. 387); Couper 2e, Rules of "
    "thumb, Distillation and gas absorption, item 6 (p. xii)",
)

# DEFAULT: the start reflux as a multiple of the Underwood minimum.
REFLUX_FACTOR = _constant(
    "REFLUX_FACTOR",
    1.3,
    "-",
    "DEFAULT",
    "the start reflux ratio as a multiple of the Underwood minimum reflux ratio",
    SEIDER_4E,
    "Section 13.2, Step 4, p. 388: R/Rmin typically 1.1 to 1.5, and N/Nmin about "
    "2 at R/Rmin = 1.3. Inside the 1.2 to 1.5 of Turton 4e, Table 11.13, item 5 "
    "(PDF p. 387)",
)

# DEFAULT: the declared range of the stage count (both ends included).
STAGE_RANGE_MIN = int(
    _constant(
        "STAGE_RANGE_MIN",
        10,
        "equilibrium stages",
        "DEFAULT",
        "the lower end of the declared range of the stage count. The book names "
        "the number as the bound of the easy separations when it chooses R/Rmin; "
        "using it as the end of a range is this file's choice",
        SEIDER_4E,
        "Section 13.2, Step 4, p. 388: easy separations, fewer than 10 equilibrium "
        "stages",
    )
)
STAGE_RANGE_MAX = int(
    _constant(
        "STAGE_RANGE_MAX",
        100,
        "equilibrium stages",
        "DEFAULT",
        "the upper end of the declared range of the stage count. The book names "
        "the number as the bound of the difficult separations when it chooses "
        "R/Rmin; using it as the end of a range is this file's choice",
        SEIDER_4E,
        "Section 13.2, Step 4, p. 388: difficult separations, more than 100 "
        "equilibrium stages",
    )
)

# Equation constant: the exponent of the Kirkbride equation.
KIRKBRIDE_EXPONENT = _constant(
    "KIRKBRIDE_EXPONENT",
    0.206,
    "-",
    "equation",
    "the exponent of the Kirkbride equation for the feed-stage location",
    TOWLER_2008,
    "Section 11.7, Eq. (11.62), p. 676",
)

# Reference state: the pressure at which a normal boiling point is measured.
NORMAL_BOILING_PRESSURE_KPA = _constant(
    "NORMAL_BOILING_PRESSURE_KPA",
    101.325,
    "kPa",
    "unit",
    "the vapour pressure of a liquid at its normal boiling point",
    PERRY_8E,
    "Section 2, p. 2-471: the normal boiling temperature, at which the vapor "
    "pressure equals 101.325 kPa",
)

# Unit definitions.
KG_PER_TONNE = _constant(
    "KG_PER_TONNE",
    1000.0,
    "kg/t",
    "unit",
    "the tonne",
    SEIDER_4E,
    "Chapter 16, p. 436: 1 tonne = 1,000 kg",
)
KPA_PER_BAR = _constant(
    "KPA_PER_BAR",
    100.0,
    "kPa/bar",
    "unit",
    "the bar",
    PERRY_8E,
    "Table 1-5 (Metric conversion factors), p. 1-12: bar = 1.00E+05 N/m2",
)
KPA_PER_MPA = _constant(
    "KPA_PER_MPA",
    1000.0,
    "kPa/MPa",
    "unit",
    "the SI prefixes mega (1E+06) and kilo (1E+03)",
    PERRY_8E,
    "Table 1-3 (SI prefixes), p. 1-2",
)
KELVIN_AT_0C = _constant(
    "KELVIN_AT_0C",
    273.15,
    "K",
    "unit",
    "the thermodynamic temperature of 0 C",
    PERRY_8E,
    "Table 1-11 (Temperature conversion formulas), p. 1-18: K = C + 273.15",
)

#: The DEFAULT rules of this file and the DEFAULT constants each one reads. A
#: value that one of them fills is logged as DEFAULT under the rule's name.
DEFAULT_RULES: dict[str, tuple[str, ...]] = {
    "case_basis.to_kpa_abs": ("ATMOSPHERE_KPA",),
    "case_basis.default_stages": (
        "STAGE_MULTIPLE",
        "STAGE_RANGE_MIN",
        "STAGE_RANGE_MAX",
    ),
    "case_basis.default_reflux": ("REFLUX_FACTOR",),
    "case_basis.alpha_from_boiling_points": ("TROUTON_RATIO",),
}

#: The flow units, composition bases and pressure units of ANSWERS_FORMAT.md.
FLOW_UNITS: tuple[str, ...] = ("kmol/h", "kg/h", "t/h")
COMPOSITION_BASES: tuple[str, ...] = ("mole", "mass")
KPA_PER_UNIT: dict[str, float] = {"kPa": 1.0, "bar": KPA_PER_BAR, "MPa": KPA_PER_MPA}

_KG_H_PER_UNIT = {"kg/h": 1.0, "t/h": KG_PER_TONNE}
_PRESSURE_BASES = {"gauge": True, "absolute": False}


# --------------------------------------------------------------------------
# Errors


class CaseBasisError(ValueError):
    """A bad input to a function of case_basis; the base of its named errors."""


class UnknownUnitError(CaseBasisError):
    """A unit, a composition basis or a pressure basis outside its closed list."""


class FractionError(CaseBasisError):
    """A mole or mass fraction outside 0 to 1, at 0 or 1 where a rule needs a
    value strictly between them, or a composition that does not add up to one
    within the rounding of its own digits."""


class VolatilityError(CaseBasisError):
    """A relative volatility of 1 or less, or boiling points that would give one."""


class SeparationError(CaseBasisError):
    """A separation that a column rule cannot serve: fractions out of the order
    x_bottoms < x_feed < x_distillate, an Underwood minimum reflux that is not
    a positive number, or a Fenske minimum at or beyond the declared stage
    range."""


class InputValueError(CaseBasisError):
    """A flow, composition, molecular weight, pressure or temperature that is
    missing, is not a finite number in its range, or gives a result beyond the
    range of a float."""


# --------------------------------------------------------------------------
# Results


@dataclass(frozen=True)
class MolarFeed:
    """A feed in kmol/h and mole fractions."""

    flow_kmol_h: float
    #: The components of the given composition, in its order.
    mole_fractions: dict[str, float]
    #: kg/kmol, the mean molecular weight of the feed.
    mean_molecular_weight: float
    #: The sum of the fractions as given, before they were divided by it.
    composition_sum: float


@dataclass(frozen=True)
class StageEstimate:
    """The DEFAULT stage count and feed stage of a column.

    Stages are equilibrium stages, counted as the Fenske equation counts them:
    the reboiler is one, a partial condenser is one, a total condenser is none.
    Stage 1 is the top stage and stage ``n_stages`` the reboiler. Under a total
    condenser stage 1 is the top tray; under a partial condenser it is the
    condenser itself.
    """

    #: The Fenske minimum number of equilibrium stages (total reflux).
    n_min: float
    #: STAGE_MULTIPLE times n_min, before rounding and clipping.
    n_from_multiple: float
    #: The stage count: n_from_multiple rounded up, then clipped to the range.
    n_stages: int
    #: None, "low" or "high": the end of the declared range that set n_stages.
    clipped: str | None
    #: Kirkbride's ratio of the stages above the feed to the stages below it.
    kirkbride_ratio: float
    #: The stages above the feed stage.
    n_above_feed: int
    #: The feed stage, counted from the top: n_above_feed + 1.
    feed_stage: int
    rule: str = "case_basis.default_stages"


@dataclass(frozen=True)
class RefluxEstimate:
    """The DEFAULT start reflux ratio of a column with a saturated-liquid feed."""

    #: The root of Underwood's feed equation, between 1 and alpha.
    theta: float
    #: The Underwood minimum reflux ratio.
    r_min: float
    #: REFLUX_FACTOR times r_min.
    reflux_ratio: float
    rule: str = "case_basis.default_reflux"


# --------------------------------------------------------------------------
# Checks of the inputs


def _number(value: object, what: str, error: type[CaseBasisError]) -> float:
    if isinstance(value, bool) or not isinstance(value, numbers.Real):
        raise error(f"{what} must be a number, got {value!r}")
    number = float(value)
    if not math.isfinite(number):
        raise error(f"{what} must be a finite number, got {value!r}")
    return number


def _choice(value: object, allowed: tuple[str, ...], what: str) -> str:
    if not isinstance(value, str) or value not in allowed:
        raise UnknownUnitError(f"{what} {value!r} is not one of {', '.join(allowed)}")
    return value


def _fraction(value: object, what: str) -> float:
    x = _number(value, what, FractionError)
    if not 0.0 <= x <= 1.0:
        raise FractionError(f"{what} = {x!r} lies outside 0 to 1")
    return x


def _inner_fraction(value: object, what: str) -> float:
    x = _fraction(value, what)
    if x in (0.0, 1.0):
        raise FractionError(
            f"{what} = {x!r}: the rule needs a value strictly between 0 and 1"
        )
    return x


def _alpha(value: object) -> float:
    alpha = _number(value, "the relative volatility alpha", VolatilityError)
    if not alpha > 1.0:
        raise VolatilityError(
            f"the relative volatility alpha = {alpha!r} must be above 1 (light key over heavy key)"
        )
    return alpha


def _rounding_of(value: object) -> float:
    """Half a unit in the last decimal place of a fraction as given.

    A fraction written with three decimals, 0.333, may be off by 0.0005. The
    digits are those of the shortest decimal that gives the float back (its
    repr), which are the digits the number was written with when it was read
    from text. An int fraction (0 or 1) is exact.
    """
    if isinstance(value, int):
        return 0.0
    exponent = decimal.Decimal(repr(float(value))).as_tuple().exponent
    return 0.5 * 10.0**exponent


def _finite_positive(value: float, what: str) -> float:
    if not (math.isfinite(value) and value > 0.0):
        raise InputValueError(f"{what} = {value!r} lies beyond the range of a float")
    return value


# --------------------------------------------------------------------------
# Feed and pressure


def mass_to_molar_feed(
    flow: float,
    unit: str,
    composition: Mapping[str, float],
    basis: str,
    molecular_weights: Mapping[str, float],
) -> MolarFeed:
    """Convert a feed to kmol/h and mole fractions.

    ``flow`` is the feed's total flow in ``unit``: ``"kmol/h"``, ``"kg/h"`` or
    ``"t/h"`` (the flow units of ANSWERS_FORMAT.md). ``composition`` maps each
    component to its fraction on ``basis``, ``"mole"`` or ``"mass"``.
    ``molecular_weights`` maps every component of ``composition`` to its
    molecular weight in kg/kmol; further entries are not used.

    The fractions must add up to one within the rounding of their own digits:
    the sum may miss one by at most half a unit in the last decimal place of
    each fraction as given (0.333 + 0.333 + 0.333 passes; 0.2 + 0.3 does not),
    plus the rounding of the floats. Beyond that the composition raises
    FractionError. Within it, the fractions are divided by their sum, and the
    sum as given is returned as ``composition_sum`` for the caller's log.

    On a mass basis the mole fraction of component i is
    (w_i / M_i) / sum_j (w_j / M_j). The mean molecular weight is
    sum_i x_i M_i, and a mass flow divided by it is the molar flow. A flow
    given in kmol/h keeps its value; only its fractions are converted.
    """
    unit = _choice(unit, FLOW_UNITS, "the flow unit")
    basis = _choice(basis, COMPOSITION_BASES, "the composition basis")
    flow = _number(flow, "the feed flow", InputValueError)
    if not flow > 0.0:
        raise InputValueError(f"the feed flow = {flow!r} must be above zero")
    if not isinstance(composition, Mapping) or not composition:
        raise InputValueError(
            "the composition must be a non-empty mapping of component to fraction"
        )
    if not isinstance(molecular_weights, Mapping):
        raise InputValueError(
            "the molecular weights must be a mapping of component to kg/kmol"
        )

    fractions: dict[str, float] = {}
    weights: dict[str, float] = {}
    for name, value in composition.items():
        if not isinstance(name, str) or not name:
            raise InputValueError(
                f"a component name must be a non-empty string, got {name!r}"
            )
        fractions[name] = _fraction(value, f"the fraction of {name}")
        if name not in molecular_weights:
            raise InputValueError(f"no molecular weight for the component {name}")
        weight = _number(
            molecular_weights[name], f"the molecular weight of {name}", InputValueError
        )
        if not weight > 0.0:
            raise InputValueError(
                f"the molecular weight of {name} = {weight!r} must be above zero"
            )
        weights[name] = weight

    total = math.fsum(fractions.values())
    if not total > 0.0:
        raise InputValueError("the fractions of the composition are all zero")
    rounding = math.fsum(_rounding_of(value) for value in composition.values())
    rounding += len(fractions) * math.ulp(1.0)
    if abs(total - 1.0) > rounding:
        raise FractionError(
            f"the fractions add up to {total!r}, which misses one by more than the "
            f"rounding of their digits ({rounding:.3g})"
        )
    given = {name: value / total for name, value in fractions.items()}

    if basis == "mole":
        mole_fractions = given
        mean_weight = math.fsum(given[n] * weights[n] for n in given)
    else:
        kmol_per_kg = _finite_positive(
            math.fsum(given[n] / weights[n] for n in given), "the moles per kilogram"
        )
        mean_weight = 1.0 / kmol_per_kg
        mole_fractions = {n: given[n] / weights[n] * mean_weight for n in given}
    _finite_positive(mean_weight, "the mean molecular weight")

    if unit == "kmol/h":
        flow_kmol_h = flow
    else:
        flow_kmol_h = _finite_positive(
            flow * _KG_H_PER_UNIT[unit] / mean_weight, "the molar flow"
        )
    return MolarFeed(
        flow_kmol_h=flow_kmol_h,
        mole_fractions=mole_fractions,
        mean_molecular_weight=mean_weight,
        composition_sum=total,
    )


def to_kpa_abs(value: float, unit: str, gauge: bool | str) -> float:
    """Convert a pressure to kPa absolute.

    ``unit`` is ``"kPa"``, ``"bar"`` or ``"MPa"`` (the pressure units of
    ANSWERS_FORMAT.md). ``gauge`` is True for a gauge reading and False for an
    absolute one; the ``pressure_basis`` strings of ANSWERS_FORMAT.md,
    ``"gauge"`` and ``"absolute"``, are taken too. A gauge reading gets
    ATMOSPHERE_KPA (DEFAULT, the standard atmosphere) added. The result must be
    above zero.

    A pressure drop is a difference and has no basis: convert its unit with
    ``KPA_PER_UNIT``, not with this function.
    """
    unit = _choice(unit, tuple(KPA_PER_UNIT), "the pressure unit")
    if isinstance(gauge, str):
        gauge = _PRESSURE_BASES.get(gauge, gauge)
    if not isinstance(gauge, bool):
        raise UnknownUnitError(
            f"gauge must be True or False (or 'gauge' or 'absolute'), got {gauge!r}"
        )
    kpa = _number(value, "the pressure", InputValueError) * KPA_PER_UNIT[unit]
    if gauge:
        kpa += ATMOSPHERE_KPA
    if not kpa > 0.0:
        raise InputValueError(f"the absolute pressure {kpa!r} kPa must be above zero")
    return _finite_positive(kpa, "the absolute pressure in kPa")


# --------------------------------------------------------------------------
# Column rules


def default_stages(
    alpha: float, x_distillate: float, x_bottoms: float, x_feed: float
) -> StageEstimate:
    """The DEFAULT stage count and feed stage of a column (rule case_basis.default_stages).

    ``alpha`` is the relative volatility of the light key over the heavy key;
    ``x_distillate``, ``x_bottoms`` and ``x_feed`` are the light key's mole
    fractions, each strictly between 0 and 1, with
    x_bottoms < x_feed < x_distillate.

    1. The Fenske minimum number of stages at total reflux (Towler and Sinnott
       2008, Eq. (11.58), p. 675, where it includes the reboiler; Seider 4e,
       Eq. (13.1), p. 387): n_min = ln[(x_D/(1-x_D)) ((1-x_B)/x_B)] / ln(alpha).
    2. n_from_multiple = STAGE_MULTIPLE * n_min (DEFAULT), rounded up to a whole
       stage, then clipped to the declared range STAGE_RANGE_MIN to
       STAGE_RANGE_MAX (DEFAULT). A separation whose n_min reaches
       STAGE_RANGE_MAX cannot be met in the range at any reflux: it raises
       SeparationError. When n_from_multiple lies within the rounding of a
       float of a whole number, the count may be one more than exact
       arithmetic gives. A count clipped at the high end is less than
       STAGE_MULTIPLE times n_min, so the start reflux of default_reflux, which
       goes with that multiple, is low for it.
    3. The feed stage by Kirkbride (Towler and Sinnott 2008, Eq. (11.62), p.
       676): N_r/N_s = [(B/D) (x_F,HK/x_F,LK) (x_B,LK/x_D,HK)^2]^0.206, where
       N_r counts the stages above the feed and N_s the stages below it, the
       reboiler included; every stage lies above or below the feed, so
       N_r + N_s = n_stages, and the feed enters the top stage of the lower
       section, stage N_r + 1. (The book's Example 11.8, p. 681, splits the
       stages without the reboiler instead; the definition is followed here.)
       For a binary, x_F,HK = 1-x_F, x_F,LK = x_F, x_B,LK = x_B and
       x_D,HK = 1-x_D, and the light key's balance gives
       B/D = (x_D-x_F)/(x_F-x_B). N_r = n_stages * r/(1+r) is rounded to the
       nearest whole stage (a tie within the rounding of a float may go either
       way) and kept between 1 and n_stages - 2, so that the feed stage lies
       between the top stage and the reboiler. The logarithms are summed, so
       that no product overflows.
    """
    alpha = _alpha(alpha)
    x_d = _inner_fraction(x_distillate, "x_distillate")
    x_b = _inner_fraction(x_bottoms, "x_bottoms")
    x_f = _inner_fraction(x_feed, "x_feed")
    if not x_b < x_f < x_d:
        raise SeparationError(
            "the light key's fractions must be in the order x_bottoms < x_feed < x_distillate, "
            f"got {x_b!r}, {x_f!r}, {x_d!r}"
        )

    ln_separation = (
        math.log(x_d) - math.log(1.0 - x_d) + math.log(1.0 - x_b) - math.log(x_b)
    )
    n_min = ln_separation / math.log(alpha)
    if not n_min < STAGE_RANGE_MAX:
        raise SeparationError(
            f"the Fenske minimum is {n_min:.1f} stages, at or beyond the declared range's "
            f"end of {STAGE_RANGE_MAX}: no column in the range meets the separation"
        )
    n_from_multiple = STAGE_MULTIPLE * n_min
    n_stages = math.ceil(n_from_multiple)
    clipped = None
    if n_stages < STAGE_RANGE_MIN:
        n_stages, clipped = STAGE_RANGE_MIN, "low"
    elif n_stages > STAGE_RANGE_MAX:
        n_stages, clipped = STAGE_RANGE_MAX, "high"

    ln_b_over_d = math.log(x_d - x_f) - math.log(x_f - x_b)
    ln_feed_keys = math.log(1.0 - x_f) - math.log(x_f)  # x_F,HK / x_F,LK
    ln_end_keys = math.log(x_b) - math.log(1.0 - x_d)  # x_B,LK / x_D,HK
    ln_ratio = KIRKBRIDE_EXPONENT * (ln_b_over_d + ln_feed_keys + 2.0 * ln_end_keys)
    share_above = 1.0 / (1.0 + math.exp(-ln_ratio))  # r / (1 + r)
    n_above = math.floor(n_stages * share_above + 0.5)
    n_above = min(max(n_above, 1), n_stages - 2)
    return StageEstimate(
        n_min=n_min,
        n_from_multiple=n_from_multiple,
        n_stages=n_stages,
        clipped=clipped,
        kirkbride_ratio=math.exp(ln_ratio),
        n_above_feed=n_above,
        feed_stage=n_above + 1,
    )


def default_reflux(alpha: float, x_feed: float, x_distillate: float) -> RefluxEstimate:
    """The DEFAULT start reflux ratio of a column (rule case_basis.default_reflux).

    ``alpha`` is the relative volatility of the light key over the heavy key;
    ``x_feed`` and ``x_distillate`` are the light key's mole fractions, each
    strictly between 0 and 1, with x_feed < x_distillate. The feed is a
    saturated liquid, q = 1 (q as defined by Towler and Sinnott 2008, Section
    11.5, p. 655).

    The Underwood equations (Towler and Sinnott 2008, Eqs. (11.60) and (11.61),
    pp. 675-676), with the heavy key as the reference (alpha_HK = 1):
    sum_i alpha_i x_F,i / (alpha_i - theta) = 1 - q = 0 gives, for the binary,
    theta = alpha / s with s = 1 + (alpha - 1) x_F, between 1 and alpha; and
    r_min = alpha x_D / (alpha - theta) + (1 - x_D) / (1 - theta) - 1, which
    simplifies to r_min = (x_D s - alpha x_F) / ((alpha - 1) x_F (1 - x_F)).
    The simplified form is computed, as it has no difference of two close
    numbers in a denominator. The start reflux ratio is REFLUX_FACTOR * r_min
    (DEFAULT).

    When the distillate is no richer than the vapour in equilibrium with the
    feed, r_min is not positive and the rule gives no start: SeparationError.
    So it does when r_min lies beyond the range of a float.
    """
    alpha = _alpha(alpha)
    x_f = _inner_fraction(x_feed, "x_feed")
    x_d = _inner_fraction(x_distillate, "x_distillate")
    if not x_f < x_d:
        raise SeparationError(
            f"the light key's fraction must be higher in the distillate than in the feed, "
            f"got x_feed = {x_f!r}, x_distillate = {x_d!r}"
        )
    s = 1.0 + (alpha - 1.0) * x_f
    theta = alpha / s
    denominator = (alpha - 1.0) * x_f * (1.0 - x_f)
    if not denominator > 0.0:
        raise SeparationError(
            "the Underwood minimum reflux ratio lies beyond the range of a float: alpha is "
            "too close to 1 for this feed"
        )
    r_min = (x_d * s - alpha * x_f) / denominator
    if not r_min > 0.0:
        raise SeparationError(
            f"the Underwood minimum reflux ratio is {r_min:.4g}, not positive: the distillate "
            "is no richer than the vapour in equilibrium with the feed"
        )
    reflux_ratio = REFLUX_FACTOR * r_min
    if not math.isfinite(reflux_ratio):
        raise SeparationError(
            "the Underwood minimum reflux ratio lies beyond the range of a float: alpha is "
            "too close to 1 for this feed"
        )
    return RefluxEstimate(theta=theta, r_min=r_min, reflux_ratio=reflux_ratio)


def alpha_from_boiling_points(
    tb_light: float, tb_heavy: float, pressure: float
) -> float:
    """A DEFAULT estimate of the relative volatility (rule case_basis.alpha_from_boiling_points).

    For use when no better value is at hand. ``tb_light`` and ``tb_heavy`` are
    the normal boiling points of the light and the heavy key in degrees C;
    ``pressure`` is the column pressure in kPa absolute. The mixture is taken
    as ideal: the relative volatility is the ratio of the vapour pressures
    (Turton 4e, Table 11.13, item 2, PDF p. 387).

    1. Vapour pressure: ln P = A - B/T (Perry's 8e, Eq. (4-141), p. 4-13),
       with B = dH/R and dH = TROUTON_RATIO * R * Tb (Trouton's rule, DEFAULT),
       and A such that P(Tb) is NORMAL_BOILING_PRESSURE_KPA, the pressure of a
       normal boiling point (Perry's 8e, Section 2, p. 2-471). So
       ln(P_i / P_nb) = TROUTON_RATIO (1 - Tb_i / T), and
       ln alpha(T) = TROUTON_RATIO (Tb_heavy - Tb_light) / T.
    2. The top of the column is at the light key's boiling point at the column
       pressure and the bottom at the heavy key's:
       T_i = Tb_i / (1 - ln(P / P_nb) / TROUTON_RATIO).
    3. alpha is the geometric mean of its values at the top and the bottom
       (Towler and Sinnott 2008, Section 11.7, p. 675):
       ln alpha = (TROUTON_RATIO - ln(P / P_nb)) (Tb_heavy - Tb_light)
       (1/Tb_light + 1/Tb_heavy) / 2, with the boiling points in kelvin.

    An estimate that is not above 1 in floating point raises VolatilityError;
    one beyond the range of a float raises InputValueError.
    """
    t_light = _number(tb_light, "tb_light", InputValueError) + KELVIN_AT_0C
    t_heavy = _number(tb_heavy, "tb_heavy", InputValueError) + KELVIN_AT_0C
    if not (t_light > 0.0 and t_heavy > 0.0):
        raise InputValueError("a boiling point lies at or below absolute zero")
    if not t_light < t_heavy:
        raise VolatilityError(
            "the light key must boil below the heavy key: equal boiling points give alpha = 1"
        )
    pressure = _number(pressure, "the pressure", InputValueError)
    if not pressure > 0.0:
        raise InputValueError(
            f"the pressure {pressure!r} kPa absolute must be above zero"
        )
    slope = TROUTON_RATIO - math.log(pressure / NORMAL_BOILING_PRESSURE_KPA)
    if not slope > 0.0:
        raise InputValueError(
            f"the pressure {pressure!r} kPa lies beyond the reach of the Trouton estimate"
        )
    ln_alpha = slope * (t_heavy - t_light) * (1.0 / t_light + 1.0 / t_heavy) / 2.0
    try:
        alpha = math.exp(ln_alpha)
    except OverflowError:
        alpha = math.inf
    if not math.isfinite(alpha):
        raise InputValueError("the estimate of alpha lies beyond the range of a float")
    if not alpha > 1.0:
        raise VolatilityError(
            "the boiling points are too close at this pressure: the estimate of alpha is 1"
        )
    return alpha
