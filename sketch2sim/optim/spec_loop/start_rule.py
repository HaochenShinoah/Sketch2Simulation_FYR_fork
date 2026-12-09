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

RULES = {
    "distillate_rate": "D = F - B, B = F z / x_B",
    "x_distillate_light": "x_D = 1 - F z_lighter / D",
}


class StartRuleError(ValueError):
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
