"""The start rule for a column whose product leaves at the bottom (task H6).

Amendment 20, 20.3, R1 (b), with B-S1's interface (``progress/B-S1.md``, section "H6") and
its answer to the helper's question 5. The top rule (``templates.start_pair``) starts a
column whose product is drawn at the top: the product is the light key, the distillate takes
its whole flow at the sheet's purity, D = F z / x_D, and the reflux ratio is
``case_basis.default_reflux``. This module turns that rule over for a product drawn at the
bottom. The top rule stays as it is.

Pure code: it reads no file, starts no HYSYS and makes no model call. It holds no number of
its own and adds no DEFAULT: every number comes from its inputs or from ``case_basis``, which
the caller passes in. So ``case_basis.py`` is used as it is, and it is not imported here.

The keys (:func:`bottom_keys`). They are adjacent in volatility among the components that
are present in the column's feed (a mole fraction above 0), in the order of their normal
boiling points. The product is the heavy key. The light key is the present component with
the next lower normal boiling point.

The sides (:func:`bottom_sides`). ``z_lighter`` sums the feed's fractions of the present
components that boil below the light key, and ``z_heavier`` those that boil above the heavy
key. Each is summed from the fractions as given, never as one minus the keys.

The start (:func:`bottom_start`), under the sharp split of the top rule: only the keys are
split between the two products.

- The bottoms take the heavy key's whole flow at the sheet's purity: B = F z_H / x_B. The
  distillate rate is D = F - B.
- The components heavier than the heavy key leave at the bottom, and the lighter ones at the
  top. The light key makes up the rest of each product.
- The light key in the bottoms is B - F z_H - F z_heavier = F (z_H / x_B - z_H - z_heavier).
  It is not below 0 only when x_B <= z_H / (z_H + z_heavier). Above that reach, the heavier
  components alone keep the bottoms below the sheet's purity.
- The distillate holds the lighter components and the light key. So the light key's
  fraction in it is x_D = 1 - F z_lighter / D. A heavier component does not change it.
- The reflux ratio is ``case_basis.default_reflux(alpha, z_L, x_D)``, as it is. It needs x_D
  strictly below 1. Take a feed with no component lighter than the light key: the two keys
  alone, or the keys with heavier components only. Its distillate is the light key alone, so
  x_D = 1. That is the named stop ``pure_distillate``, the first stated limit below. It is
  decided from the feed (``z_lighter == 0``) before ``default_reflux`` is called.
- The start pair stays the distillate rate and the reflux ratio.

Stops. A stop of the rule is a :class:`StartRuleError`, a ``ValueError``, with its ``code``
(one of :data:`CODES`) and a text that names the components or the numbers. The errors of
``case_basis`` pass through unchanged, as they do from the top rule:

- a ``SeparationError`` when x_D is not above z_L, or when the Underwood minimum is not
  positive;
- a ``VolatilityError`` for an alpha not above 1.

Stated limits. The rule keeps the interface's balance and states these two limits, on the
advising session's word through B-S1 (the helper's question 5):

- A pure distillate. A column whose feed holds nothing lighter than the light key, a binary
  column among them, is not started: it stops with ``pure_distillate``. Its distillate
  would be the light key alone, and ``default_reflux`` as it is needs x_D strictly below 1.
- The two keys of the reflux rule. Like the top rule, the reflux rule sees the column as its
  two keys (``case_basis``: every x is the light key's fraction, and the heavy key's is
  1 - x). The lighter components in the distillate lower x_D as if they were heavy key. So
  with many of them, ``default_reflux`` may refuse the start (``SeparationError``).
"""

from __future__ import annotations

import math
import numbers
from collections.abc import Mapping
from typing import Any

__all__ = [
    "CODES",
    "RULES",
    "StartRuleError",
    "bottom_keys",
    "bottom_sides",
    "bottom_start",
]

CODES = (
    "bad_inputs",
    "product_not_in_feed",
    "heavy_key_tie",
    "no_light_key",
    "light_key_tie",
    "no_distillate",
    "bottoms_purity_out_of_reach",
    "pure_distillate",
    "light_fraction_out_of_range",
)
"""The codes of :class:`StartRuleError`, in the order in which the rule checks them."""

RULES = {
    "distillate_rate": "D = F - B, B = F z / x_B",
    "x_distillate_light": "x_D = 1 - F z_lighter / D",
}
"""The texts of the rule's own steps; ``bottom_start`` adds the reflux ratio's rule, as
``case_basis.default_reflux`` names it."""


class StartRuleError(ValueError):
    """A named stop of the bottom rule. ``code`` (one of :data:`CODES`) names it, and the
    text says why."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


def _number(value: Any, what: str) -> float:
    if isinstance(value, bool) or not isinstance(value, numbers.Real):
        raise StartRuleError("bad_inputs", f"{what} must be a number, got {value!r}")
    number = float(value)
    if not math.isfinite(number):
        raise StartRuleError(
            "bad_inputs", f"{what} must be a finite number, got {value!r}"
        )
    return number


def _feed(
    z: Mapping[str, float], boiling_C: Mapping[str, float]
) -> tuple[dict[str, float], dict[str, float]]:
    """The fractions of the components present in the feed (above 0) and their normal
    boiling points, each checked. A component with a fraction of 0 needs no boiling point."""
    present: dict[str, float] = {}
    for name, value in z.items():
        x = _number(value, f"the feed's fraction of {name}")
        if not 0.0 <= x <= 1.0:
            raise StartRuleError(
                "bad_inputs",
                f"the feed's fraction of {name} = {x!r} lies outside 0 to 1",
            )
        if x > 0.0:
            present[name] = x
    tb: dict[str, float] = {}
    for name in present:
        if name not in boiling_C:
            raise StartRuleError(
                "bad_inputs",
                f"{name} is in the column's feed but has no normal boiling point",
            )
        tb[name] = _number(boiling_C[name], f"the normal boiling point of {name}")
    return present, tb


def _ties(names: list[str], key: str, which: str) -> str:
    return (
        f"{', '.join(names)} boil(s) at the normal boiling point of the {which} {key}"
        f" ({which}: the column's feed holds more than one component at that point)"
    )


def bottom_keys(
    product: str, z: Mapping[str, float], boiling_C: Mapping[str, float]
) -> tuple[str, str]:
    """(light key, heavy key) for a product drawn at the bottom.

    ``z`` holds the mole fractions of the column's feed by component, and ``boiling_C`` the
    normal boiling points in degrees C. The product is the heavy key. The light key is the
    component present in the feed (``z[c] > 0``) with the next lower normal boiling point.
    Stops, in this order: ``bad_inputs`` (a fraction that is not a number in 0 to 1, or a
    present component without a finite boiling point); ``product_not_in_feed`` (``z`` gives
    the product no fraction above 0); ``heavy_key_tie`` (another present component boils at
    the product's own point); ``no_light_key`` (no present component boils below the
    product); ``light_key_tie`` (two present components share the next lower boiling
    point)."""
    present, tb = _feed(z, boiling_C)
    if product not in present:
        raise StartRuleError(
            "product_not_in_feed",
            f"the product {product} is not in the column's feed (its fraction:"
            f" {z.get(product)!r}), so it cannot be the heavy key",
        )
    same = sorted(c for c, t in tb.items() if c != product and t == tb[product])
    if same:
        raise StartRuleError("heavy_key_tie", _ties(same, product, "heavy key"))
    lighter = {c: t for c, t in tb.items() if t < tb[product]}
    if not lighter:
        raise StartRuleError(
            "no_light_key",
            f"no component of the column's feed boils below the product {product}:"
            " the bottom rule has no light key",
        )
    nearest = max(lighter.values())
    light = sorted(c for c, t in lighter.items() if t == nearest)
    if len(light) > 1:
        raise StartRuleError(
            "light_key_tie",
            f"{', '.join(light)} boil at the same point, next below the product {product}:"
            " the light key is not one component",
        )
    return light[0], product


def bottom_sides(
    z: Mapping[str, float], boiling_C: Mapping[str, float], light: str, heavy: str
) -> tuple[float, float]:
    """(z_lighter, z_heavier): the sums of the feed's fractions of the present components
    that boil below the light key and above the heavy key, summed from the fractions as
    given (``math.fsum``, so the order of ``z`` does not matter). The keys are in neither.

    The keys must fit the feed as :func:`bottom_keys` gives them. Each must be present, the
    light key must boil below the heavy key, and no present component may boil between them
    (``bad_inputs``). A present component at a key's own boiling point is ``light_key_tie``
    or ``heavy_key_tie``."""
    present, tb = _feed(z, boiling_C)
    for key in (light, heavy):
        if key not in present:
            raise StartRuleError(
                "bad_inputs", f"the key {key} is not in the column's feed"
            )
    if not tb[light] < tb[heavy]:
        raise StartRuleError(
            "bad_inputs",
            f"the light key {light} does not boil below the heavy key {heavy}",
        )
    for name, t in sorted(tb.items()):
        if name in (light, heavy):
            continue
        if t == tb[light]:
            raise StartRuleError("light_key_tie", _ties([name], light, "light key"))
        if t == tb[heavy]:
            raise StartRuleError("heavy_key_tie", _ties([name], heavy, "heavy key"))
        if tb[light] < t < tb[heavy]:
            raise StartRuleError(
                "bad_inputs",
                f"{name} boils between the keys {light} and {heavy}: they are not adjacent",
            )
    lighter = math.fsum(x for c, x in present.items() if tb[c] < tb[light])
    heavier = math.fsum(x for c, x in present.items() if tb[c] > tb[heavy])
    return lighter, heavier


def bottom_start(
    feed_kgmole_h: float,
    z_light: float,
    z_heavy: float,
    x_bottoms: float,
    *,
    z_lighter: float,
    z_heavier: float,
    alpha: float,
    case_basis: Any,
) -> dict[str, Any]:
    """The start of a column whose product, the heavy key, leaves at the bottom.

    ``feed_kgmole_h`` is the column feed's molar flow. ``z_light`` and ``z_heavy`` are the
    keys' mole fractions in it. ``x_bottoms`` is the sheet's purity of the product in the
    bottoms. ``z_lighter`` and ``z_heavier`` come from :func:`bottom_sides`. ``alpha`` is
    the light key's volatility over the heavy key's. ``case_basis`` is C-CB's module, as it
    is.

    It returns ``bottoms_kgmole_h`` (B = F z_H / x_B), ``distillate_kgmole_h``
    (D = F - B), ``x_distillate_light`` (x_D = 1 - F z_lighter / D), ``reflux_ratio``
    (``case_basis.default_reflux(alpha, z_light, x_D)``) and ``rules`` (the text of each,
    keyed as ``templates.start_pair`` keys them).

    Stops, in this order (:data:`CODES`):

    - ``bad_inputs``: a feed not above 0; a key's fraction not strictly inside 0 to 1; a
      purity not in (0, 1]; a side's fraction not in [0, 1); anything not a finite number.
    - ``no_distillate``: D not above 0 (the heavy key's fraction is not below the purity).
    - ``bottoms_purity_out_of_reach``: x_B above z_H / (z_H + z_heavier).
    - ``pure_distillate``: ``z_lighter == 0``. The distillate is the light key alone,
      x_D = 1, which ``default_reflux`` refuses. Nothing is called.
    - ``light_fraction_out_of_range``: x_D not strictly inside 0 to 1. That happens when
      the lighter components alone fill the distillate, or when they are so few that x_D
      rounds to 1.

    ``default_reflux`` is called only after every check has passed. Its own errors pass
    through unchanged."""
    feed = _number(feed_kgmole_h, "the feed's molar flow")
    z_l = _number(z_light, "the light key's fraction in the feed")
    z_h = _number(z_heavy, "the heavy key's fraction in the feed")
    x_b = _number(x_bottoms, "the product's purity in the bottoms")
    z_up = _number(
        z_lighter, "the fraction of the components lighter than the light key"
    )
    z_down = _number(
        z_heavier, "the fraction of the components heavier than the heavy key"
    )
    if not feed > 0.0:
        raise StartRuleError(
            "bad_inputs", f"the feed's molar flow {feed!r} kgmole/h must be above 0"
        )
    for value, what in ((z_l, "light key's"), (z_h, "heavy key's")):
        if not 0.0 < value < 1.0:
            raise StartRuleError(
                "bad_inputs",
                f"the {what} fraction in the feed = {value!r} must lie strictly between 0"
                " and 1",
            )
    for value, what in ((z_up, "lighter"), (z_down, "heavier")):
        if not 0.0 <= value < 1.0:
            raise StartRuleError(
                "bad_inputs",
                f"the fraction of the {what} components = {value!r} must lie in [0, 1)",
            )
    if not 0.0 < x_b <= 1.0:
        raise StartRuleError(
            "bad_inputs", f"the product's purity {x_b!r} must lie in (0, 1]"
        )

    bottoms = feed * z_h / x_b
    distillate = feed - bottoms
    if not distillate > 0.0:
        raise StartRuleError(
            "no_distillate",
            f"B = F z / x_B = {bottoms!r} kgmole/h takes the whole feed of {feed!r}: the"
            f" heavy key's fraction {z_h!r} is not below the purity {x_b!r}, so"
            f" D = F - B = {distillate!r} is not above 0",
        )
    reach = z_h / (z_h + z_down)
    if x_b > reach:
        raise StartRuleError(
            "bottoms_purity_out_of_reach",
            f"the purity {x_b!r} lies above the reach of the feed, z_H / (z_H + z_heavier)"
            f" = {reach!r}: the components heavier than the product ({z_down!r} of the"
            " feed) leave at the bottom with it",
        )
    if z_up == 0.0:
        raise StartRuleError(
            "pure_distillate",
            "no component of the column's feed boils below the light key: the distillate"
            f" (D = {distillate!r} kgmole/h) is the light key alone, x_D = 1, and"
            " case_basis.default_reflux needs x_D below 1",
        )
    x_d = 1.0 - feed * z_up / distillate
    if not 0.0 < x_d < 1.0:
        raise StartRuleError(
            "light_fraction_out_of_range",
            f"the light key's fraction in the distillate, x_D = 1 - F z_lighter / D ="
            f" {x_d!r} (F z_lighter = {feed * z_up!r}, D = {distillate!r} kgmole/h), does"
            " not lie strictly between 0 and 1",
        )
    reflux = case_basis.default_reflux(alpha, z_l, x_d)
    return {
        "bottoms_kgmole_h": bottoms,
        "distillate_kgmole_h": distillate,
        "x_distillate_light": x_d,
        "reflux_ratio": float(reflux.reflux_ratio),
        "rules": {**RULES, "reflux_ratio": reflux.rule},
    }
