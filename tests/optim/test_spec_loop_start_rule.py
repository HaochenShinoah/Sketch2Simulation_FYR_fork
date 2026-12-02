"""Stand-in tests of the start rule for a product at the bottom (task H6; amendment 20,
20.3, R1 (b); the interface of ``progress/B-S1.md``, section "H6", with B-S1's answer to the
helper's question 5).

No HYSYS, no model call, no file of a case. Every expected number is worked by hand in the
comments beside it, from made-up inputs: no number of a development case or of a test
(``RULES.md`` rules 4 and 18). The components are named c1 to c6 and say nothing of their
role. ``case_basis.py`` is not on B-S1's branch (it is in the builds of ``sprint/int-gen-1``):
the tests that need it skip where it is absent; the others pass a stand-in that records its
calls.
"""

from __future__ import annotations

import ast
import importlib.util
import re
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from sketch2sim.optim.spec_loop import start_rule as sr

ROOT = Path(__file__).resolve().parents[2]
MODULE = ROOT / "sketch2sim" / "optim" / "spec_loop" / "start_rule.py"
NO_CS4 = ROOT / "tools" / "paper" / "audit_no_cs4.py"
NO_CS4_TOKENS = ROOT / "tools" / "paper" / "no_cs4_tokens.txt"

# Made-up normal boiling points, degrees C, from c6 (lowest) to c4 (highest).
BOILING = {
    "c6": -80.0,
    "c1": -40.0,
    "c2": 25.0,
    "c5": 60.0,
    "c3": 95.0,
    "c4": 130.0,
}


class StandInBasis:
    """A stand-in for ``case_basis``: records each call of ``default_reflux`` and answers a
    fixed ratio with the rule's name, as ``case_basis.RefluxEstimate`` carries them."""

    def __init__(self, ratio: float = 2.0) -> None:
        self.ratio = ratio
        self.calls: list[tuple[float, float, float]] = []

    def default_reflux(self, alpha: float, x_feed: float, x_distillate: float):
        self.calls.append((alpha, x_feed, x_distillate))
        return SimpleNamespace(
            reflux_ratio=self.ratio, rule="case_basis.default_reflux", r_min=None
        )


@pytest.fixture
def real_basis():
    """C-CB's ``case_basis``, as it is (in the builds of ``sprint/int-gen-1``)."""
    return pytest.importorskip("sketch2sim.optim.case_basis")


def _code(error_info) -> str:
    error = error_info.value
    assert isinstance(error, sr.StartRuleError)
    assert isinstance(error, ValueError)
    assert error.code in sr.CODES
    return error.code


def _start(
    feed, z_light, z_heavy, x_bottoms, z_lighter, z_heavier, alpha=2.0, basis=None
):
    return sr.bottom_start(
        feed,
        z_light,
        z_heavy,
        x_bottoms,
        z_lighter=z_lighter,
        z_heavier=z_heavier,
        alpha=alpha,
        case_basis=basis if basis is not None else StandInBasis(),
    )


# -- bottom_keys ------------------------------------------------------------------------------


def test_the_light_key_is_the_next_lower_boiling_point_among_the_feeds_components():
    # c3 is the product, drawn at the bottom. In the feed, c2 (25 C) and c1 (-40 C) boil
    # below c3 (95 C); the nearer is c2. So the keys are (c2, c3).
    z = {"c1": 0.2, "c2": 0.3, "c3": 0.5}
    assert sr.bottom_keys("c3", z, BOILING) == ("c2", "c3")


def test_a_component_absent_from_the_feed_is_not_a_key():
    # c2 boils between c1 and c3 but its fraction in the column's feed is 0, and c5 (60 C)
    # is a component of the case that the feed does not name. Among the components present
    # (c1, c3), the next lower boiling point below c3 is c1's.
    z = {"c1": 0.4, "c2": 0.0, "c3": 0.6}
    assert sr.bottom_keys("c3", z, BOILING) == ("c1", "c3")


def test_a_component_heavier_than_the_product_is_not_a_key():
    # The product c5 (60 C) leaves at the bottom with c4 (130 C), which boils above it. The
    # light key is c2 (25 C), the next lower boiling point; c4 is neither key.
    z = {"c1": 0.1, "c2": 0.3, "c5": 0.4, "c4": 0.2}
    assert sr.bottom_keys("c5", z, BOILING) == ("c2", "c5")


def test_the_order_of_the_feed_does_not_matter():
    # The feed of the first test (c1 0.2, c2 0.3, c3 0.5), in two other orders. The rule
    # orders the present components by their boiling points, not by the feed: below c3
    # (95 C) the nearer is still c2 (25 C), so the keys are still (c2, c3).
    z = {"c3": 0.5, "c1": 0.2, "c2": 0.3}
    assert sr.bottom_keys("c3", z, BOILING) == ("c2", "c3")
    assert sr.bottom_keys("c3", dict(reversed(z.items())), BOILING) == ("c2", "c3")


@pytest.mark.parametrize(
    "z",
    [
        {"c1": 0.4, "c2": 0.6, "c3": 0.0},  # named, with a fraction of 0
        {"c1": 0.4, "c2": 0.6},  # not named at all
    ],
)
def test_a_product_not_in_the_feed_is_a_named_stop(z):
    with pytest.raises(sr.StartRuleError) as info:
        sr.bottom_keys("c3", z, BOILING)
    assert _code(info) == "product_not_in_feed"
    assert "c3" in str(info.value)


@pytest.mark.parametrize(
    ("product", "z"),
    [
        # c1 is the lightest component of the feed: nothing boils below it
        ("c1", {"c1": 0.5, "c2": 0.3, "c3": 0.2}),
        # c1 boils below c2 but is not in the feed
        ("c2", {"c1": 0.0, "c2": 0.7, "c3": 0.3}),
        # the feed is the product alone
        ("c3", {"c3": 1.0}),
    ],
)
def test_a_product_with_nothing_lighter_in_the_feed_is_a_named_stop(product, z):
    with pytest.raises(sr.StartRuleError) as info:
        sr.bottom_keys(product, z, BOILING)
    assert _code(info) == "no_light_key"
    assert product in str(info.value)


def test_two_light_keys_at_one_boiling_point_are_a_named_stop():
    # c1 and c2 both boil at 25 C, next below c3: the light key is not one component.
    boiling = {"c1": 25.0, "c2": 25.0, "c3": 95.0}
    with pytest.raises(sr.StartRuleError) as info:
        sr.bottom_keys("c3", {"c1": 0.3, "c2": 0.3, "c3": 0.4}, boiling)
    assert _code(info) == "light_key_tie"
    assert "c1" in str(info.value) and "c2" in str(info.value)


def test_a_component_at_the_products_boiling_point_is_a_named_stop():
    # c4 boils at c3's own point (95 C): it is neither lighter nor heavier than the product,
    # so the heavy key is not one component.
    boiling = {"c1": -40.0, "c3": 95.0, "c4": 95.0}
    with pytest.raises(sr.StartRuleError) as info:
        sr.bottom_keys("c3", {"c1": 0.2, "c3": 0.4, "c4": 0.4}, boiling)
    assert _code(info) == "heavy_key_tie"
    assert "c4" in str(info.value)


@pytest.mark.parametrize(
    ("z", "boiling"),
    [
        # a fraction that is not a number in 0 to 1: not a number, below 0, above 1, a
        # truth value, a text
        ({"c1": float("nan"), "c3": 0.5}, BOILING),
        ({"c1": -0.1, "c3": 0.5}, BOILING),
        ({"c1": 1.5, "c3": 0.5}, BOILING),
        ({"c1": True, "c3": 0.5}, BOILING),
        ({"c1": "0.5", "c3": 0.5}, BOILING),
        # a component of the feed without a boiling point
        ({"c1": 0.5, "c3": 0.5}, {"c3": 95.0}),
        # the product without a boiling point
        ({"c1": 0.5, "c3": 0.5}, {"c1": -40.0}),
        # a boiling point that is not finite
        ({"c1": 0.5, "c3": 0.5}, {"c1": float("inf"), "c3": 95.0}),
    ],
)
def test_bad_inputs_of_bottom_keys_are_a_named_stop(z, boiling):
    with pytest.raises(sr.StartRuleError) as info:
        sr.bottom_keys("c3", z, boiling)
    assert _code(info) == "bad_inputs"


def test_an_absent_component_needs_no_boiling_point():
    # c2 is named with a fraction of 0 and has no boiling point: it is not read.
    boiling = {"c1": -40.0, "c3": 95.0}
    keys = sr.bottom_keys("c3", {"c1": 0.4, "c2": 0.0, "c3": 0.6}, boiling)
    assert keys == ("c1", "c3")


# -- bottom_sides -------------------------------------------------------------------------------


def test_the_sides_sum_the_fractions_beyond_each_key():
    # Keys (c2, c5). c1 (-40 C) boils below the light key c2 (25 C): z_lighter = 0.1.
    # c4 (130 C) boils above the heavy key c5 (60 C): z_heavier = 0.2. The keys are in
    # neither sum.
    z = {"c1": 0.1, "c2": 0.3, "c5": 0.4, "c4": 0.2}
    assert sr.bottom_sides(z, BOILING, "c2", "c5") == (0.1, 0.2)


def test_the_sides_are_summed_from_the_fractions_as_given():
    # Keys (c2, c3). Lighter than c2: c6 (0.05) and c1 (0.1), so z_lighter = 0.15; c5 is
    # named with 0 and is not present; nothing boils above c3, so z_heavier = 0 exactly
    # (a sum of nothing, not 1 minus the rest).
    z = {"c6": 0.05, "c1": 0.1, "c2": 0.25, "c5": 0.0, "c3": 0.6}
    lighter, heavier = sr.bottom_sides(z, BOILING, "c2", "c3")
    assert lighter == pytest.approx(0.15, rel=1e-15)
    assert heavier == 0.0
    # the sum does not depend on the order of the feed (math.fsum)
    assert sr.bottom_sides(dict(reversed(z.items())), BOILING, "c2", "c3") == (
        lighter,
        heavier,
    )


def test_a_feed_of_the_two_keys_has_no_side():
    # Keys (c2, c3), and the feed holds nothing else: no component boils below c2 or above
    # c3, so each side is a sum of nothing, 0.
    assert sr.bottom_sides({"c2": 0.4, "c3": 0.6}, BOILING, "c2", "c3") == (0.0, 0.0)


@pytest.mark.parametrize(
    ("z", "light", "heavy", "code"),
    [
        # a key not in the feed
        ({"c1": 0.4, "c3": 0.6}, "c2", "c3", "bad_inputs"),
        ({"c2": 0.4, "c3": 0.0, "c4": 0.6}, "c2", "c3", "bad_inputs"),
        # the light key does not boil below the heavy key
        ({"c2": 0.4, "c3": 0.6}, "c3", "c2", "bad_inputs"),
        # c5 (60 C) boils between the keys c2 (25 C) and c3 (95 C): they are not adjacent
        ({"c2": 0.3, "c5": 0.2, "c3": 0.5}, "c2", "c3", "bad_inputs"),
    ],
)
def test_keys_that_do_not_fit_the_feed_are_a_named_stop(z, light, heavy, code):
    with pytest.raises(sr.StartRuleError) as info:
        sr.bottom_sides(z, BOILING, light, heavy)
    assert _code(info) == code


@pytest.mark.parametrize(
    ("boiling", "code"),
    [
        # c1 boils at the light key c2's own point, 25 C: on neither side of it
        ({"c1": 25.0, "c2": 25.0, "c3": 95.0, "c4": 130.0}, "light_key_tie"),
        # c4 boils at the heavy key c3's own point, 95 C: on neither side of it
        ({"c1": -40.0, "c2": 25.0, "c3": 95.0, "c4": 95.0}, "heavy_key_tie"),
    ],
)
def test_a_tie_with_a_key_is_a_named_stop_in_the_sides_too(boiling, code):
    z = {"c1": 0.1, "c2": 0.3, "c3": 0.4, "c4": 0.2}
    with pytest.raises(sr.StartRuleError) as info:
        sr.bottom_sides(z, boiling, "c2", "c3")
    assert _code(info) == code


# -- bottom_start, with the stand-in ------------------------------------------------------------


def test_the_bottoms_take_the_heavy_keys_whole_flow_and_the_light_key_the_rest():
    # F = 120 kgmole/h; feed: c1 0.25 (lighter than the light key), c2 0.25 (the light
    # key), c3 0.5 (the heavy key, the product); nothing heavier; the purity x_B = 0.96.
    #   B = F z_H / x_B = 120 x 0.5 / 0.96 = 60 / 0.96 = 62.5 kgmole/h
    #   D = F - B = 120 - 62.5 = 57.5 kgmole/h
    #   the distillate holds c1 (F z_lighter = 30) and light key (57.5 - 30 = 27.5), so
    #   x_D = 1 - F z_lighter / D = 1 - 30/57.5 = 1 - 12/23 = 11/23 = 0.47826
    #   (the light key in the bottoms: 62.5 - 60 - 0 = 2.5 = (1 - 0.96) x 62.5; and
    #    27.5 + 2.5 = 30 = F z_L: the light key balances)
    basis = StandInBasis(ratio=2.0)
    start = _start(120.0, 0.25, 0.5, 0.96, z_lighter=0.25, z_heavier=0.0, basis=basis)
    assert start["bottoms_kgmole_h"] == pytest.approx(62.5, rel=1e-12)
    assert start["distillate_kgmole_h"] == pytest.approx(57.5, rel=1e-12)
    assert start["x_distillate_light"] == pytest.approx(11 / 23, rel=1e-12)
    # the reflux ratio is case_basis.default_reflux's, called once with (alpha, z_L, x_D)
    assert start["reflux_ratio"] == 2.0
    assert len(basis.calls) == 1
    alpha, x_feed, x_distillate = basis.calls[0]
    assert (alpha, x_feed) == (2.0, 0.25)
    assert x_distillate == start["x_distillate_light"]
    # the rules' texts, as templates.start_pair gives them for the top rule
    assert start["rules"] == {
        "distillate_rate": "D = F - B, B = F z / x_B",
        "x_distillate_light": "x_D = 1 - F z_lighter / D",
        "reflux_ratio": "case_basis.default_reflux",
    }
    assert set(start) == {
        "bottoms_kgmole_h",
        "distillate_kgmole_h",
        "x_distillate_light",
        "reflux_ratio",
        "rules",
    }


def test_a_heavier_component_leaves_at_the_bottom_and_does_not_change_x_d():
    # F = 200 kgmole/h; feed: c1 0.1 (lighter), c2 0.3 (the light key), c5 0.5 (the
    # product), c4 0.1 (heavier than the product); x_B = 0.8; alpha = 3, as given.
    #   the purity's reach: z_H / (z_H + z_heavier) = 0.5 / 0.6 = 0.8333 >= 0.8
    #   B = 200 x 0.5 / 0.8 = 125;  D = 200 - 125 = 75 kgmole/h
    #   the bottoms: c5 100 + c4 20 + light key 5 = 125
    #   the distillate: c1 20 + light key 55 = 75 (55 + 5 = 60 = F z_L)
    #   x_D = 1 - 20/75 = 11/15 = 0.73333
    #   default_reflux is called with (alpha, z_L) = (3, 0.3), and x_D
    basis = StandInBasis()
    start = _start(
        200.0, 0.3, 0.5, 0.8, z_lighter=0.1, z_heavier=0.1, alpha=3.0, basis=basis
    )
    assert start["bottoms_kgmole_h"] == pytest.approx(125.0, rel=1e-12)
    assert start["distillate_kgmole_h"] == pytest.approx(75.0, rel=1e-12)
    assert start["x_distillate_light"] == pytest.approx(11 / 15, rel=1e-12)
    assert basis.calls[0][:2] == (3.0, 0.3)


def test_a_purity_at_the_reach_of_the_feed_puts_no_light_key_in_the_bottoms():
    # F = 100; feed: c1 0.1 (lighter), c2 0.4 (the light key), c3 0.4 (the product),
    # c4 0.1 (heavier); x_B = 0.8 = z_H / (z_H + z_heavier) = 0.4 / 0.5, the reach itself:
    #   B = 100 x 0.4 / 0.8 = 50 = c3 40 + c4 10, no light key in the bottoms
    #   D = 50 = c1 10 + light key 40;  x_D = 1 - 10/50 = 0.8
    start = _start(100.0, 0.4, 0.4, 0.8, z_lighter=0.1, z_heavier=0.1)
    assert start["bottoms_kgmole_h"] == pytest.approx(50.0, rel=1e-12)
    assert start["x_distillate_light"] == pytest.approx(0.8, rel=1e-12)


def test_a_purity_beyond_the_reach_of_the_feed_is_a_named_stop():
    # F = 100; feed: c1 0.1, c2 0.3 (the light key), c3 0.4 (the product), c4 0.2
    # (heavier); x_B = 0.9. The bottoms hold all of c3 (40) and of c4 (20), so c3 is at most
    # 40/60 = 2/3 of them: the reach z_H / (z_H + z_heavier) = 0.4 / 0.6 = 0.6667 < 0.9.
    basis = StandInBasis()
    with pytest.raises(sr.StartRuleError) as info:
        _start(100.0, 0.3, 0.4, 0.9, z_lighter=0.1, z_heavier=0.2, basis=basis)
    assert _code(info) == "bottoms_purity_out_of_reach"
    assert basis.calls == []


@pytest.mark.parametrize(
    ("z_light", "z_heavy", "x_bottoms", "z_heavier"),
    [
        # the two keys alone: c2 0.4, c3 0.6; x_B = 0.95
        (0.4, 0.6, 0.95, 0.0),
        # the keys and a heavier component, nothing lighter: c2 0.3, c3 0.5, c4 0.2;
        # x_B = 0.7 <= the reach 0.5 / 0.7 = 0.714
        (0.3, 0.5, 0.7, 0.2),
    ],
)
def test_a_feed_with_nothing_lighter_than_the_light_key_is_a_named_stop(
    z_light, z_heavy, x_bottoms, z_heavier
):
    # Nothing but light key leaves at the top: x_D = 1 - 0 / D = 1, which
    # case_basis.default_reflux refuses. Decided from the feed (z_lighter == 0), before
    # default_reflux is called.
    basis = StandInBasis()
    with pytest.raises(sr.StartRuleError) as info:
        _start(
            70.0,
            z_light,
            z_heavy,
            x_bottoms,
            z_lighter=0.0,
            z_heavier=z_heavier,
            basis=basis,
        )
    assert _code(info) == "pure_distillate"
    assert basis.calls == []


@pytest.mark.parametrize(
    ("feed", "z_heavy", "x_bottoms"),
    [
        # the purity equals the feed's fraction: B = F, D = 0
        (50.0, 0.75, 0.75),
        # the feed is purer than the sheet asks: B = 50 x 0.9 / 0.8 = 56.25 > F = 50
        (50.0, 0.9, 0.8),
    ],
)
def test_no_distillate_is_a_named_stop(feed, z_heavy, x_bottoms):
    basis = StandInBasis()
    with pytest.raises(sr.StartRuleError) as info:
        _start(
            feed, 0.05, z_heavy, x_bottoms, z_lighter=0.05, z_heavier=0.0, basis=basis
        )
    assert _code(info) == "no_distillate"
    assert basis.calls == []


@pytest.mark.parametrize(
    ("z_light", "z_lighter"),
    [
        # F = 100; c3 0.4, x_B = 0.8: B = 50, D = 50. The lighter components (55) alone
        # exceed the distillate (50): x_D = 1 - 55/50 = -0.1
        (0.05, 0.55),
        # a trace of a lighter component: F z_lighter / D = 1e-18 / 50 = 2e-20, far below
        # a float's step at 1 (about 2.2e-16), so x_D = 1 - 2e-20 rounds to 1
        (0.6, 1e-20),
    ],
)
def test_a_light_fraction_outside_zero_to_one_is_a_named_stop(z_light, z_lighter):
    basis = StandInBasis()
    with pytest.raises(sr.StartRuleError) as info:
        _start(
            100.0, z_light, 0.4, 0.8, z_lighter=z_lighter, z_heavier=0.0, basis=basis
        )
    assert _code(info) == "light_fraction_out_of_range"
    assert basis.calls == []


@pytest.mark.parametrize(
    ("feed", "z_light", "z_heavy", "x_bottoms", "z_lighter", "z_heavier"),
    [
        # Each row breaks one input of a good start (F 100, z_L 0.3, z_H 0.5, x_B 0.9,
        # z_lighter 0.2, z_heavier 0: B = 50/0.9 = 55.6, D = 44.4, x_D = 1 - 20/44.4
        # = 0.55), in the order of the arguments:
        # F not a number above 0 (0, below 0, not a number, infinite, a truth value, a
        # text); z_L and z_H not strictly between 0 and 1 (0, 1, not a number); x_B not in
        # (0, 1] (0, 1.2, None); z_lighter and z_heavier not in [0, 1) (below 0, 1, not a
        # number, a truth value)
        (0.0, 0.3, 0.5, 0.9, 0.2, 0.0),
        (-10.0, 0.3, 0.5, 0.9, 0.2, 0.0),
        (float("nan"), 0.3, 0.5, 0.9, 0.2, 0.0),
        (float("inf"), 0.3, 0.5, 0.9, 0.2, 0.0),
        (True, 0.3, 0.5, 0.9, 0.2, 0.0),
        ("100", 0.3, 0.5, 0.9, 0.2, 0.0),
        (100.0, 0.0, 0.5, 0.9, 0.2, 0.0),
        (100.0, 1.0, 0.5, 0.9, 0.2, 0.0),
        (100.0, 0.3, 0.0, 0.9, 0.2, 0.0),
        (100.0, 0.3, 1.0, 0.9, 0.2, 0.0),
        (100.0, 0.3, float("nan"), 0.9, 0.2, 0.0),
        (100.0, 0.3, 0.5, 0.0, 0.2, 0.0),
        (100.0, 0.3, 0.5, 1.2, 0.2, 0.0),
        (100.0, 0.3, 0.5, None, 0.2, 0.0),
        (100.0, 0.3, 0.5, 0.9, -0.1, 0.0),
        (100.0, 0.3, 0.5, 0.9, 1.0, 0.0),
        (100.0, 0.3, 0.5, 0.9, float("nan"), 0.0),
        (100.0, 0.3, 0.5, 0.9, 0.2, -0.1),
        (100.0, 0.3, 0.5, 0.9, 0.2, 1.0),
        (100.0, 0.3, 0.5, 0.9, 0.2, False),
    ],
)
def test_bad_inputs_of_bottom_start_are_a_named_stop(
    feed, z_light, z_heavy, x_bottoms, z_lighter, z_heavier
):
    basis = StandInBasis()
    with pytest.raises(sr.StartRuleError) as info:
        _start(feed, z_light, z_heavy, x_bottoms, z_lighter, z_heavier, basis=basis)
    assert _code(info) == "bad_inputs"
    assert basis.calls == []


def test_a_pure_product_at_the_bottom_is_allowed():
    # x_B = 1: F = 100; feed c1 0.2, c2 0.3, c3 0.5, nothing heavier (the reach is 1):
    #   B = 100 x 0.5 / 1 = 50;  D = 50;  x_D = 1 - 20/50 = 0.6
    start = _start(100.0, 0.3, 0.5, 1.0, z_lighter=0.2, z_heavier=0.0)
    assert start["bottoms_kgmole_h"] == pytest.approx(50.0, rel=1e-12)
    assert start["x_distillate_light"] == pytest.approx(0.6, rel=1e-12)


def test_the_z_lighter_and_z_heavier_arguments_are_required_by_name():
    with pytest.raises(TypeError):
        sr.bottom_start(120.0, 0.25, 0.5, 0.96, alpha=2.0, case_basis=StandInBasis())
    with pytest.raises(TypeError):
        sr.bottom_start(120.0, 0.25, 0.5, 0.96, 0.25, 0.0, 2.0, StandInBasis())


def test_case_basis_errors_pass_through_unchanged():
    class Refused(ValueError):
        pass

    class RefusingBasis:
        def default_reflux(self, alpha, x_feed, x_distillate):
            raise Refused("the separation cannot be served")

    with pytest.raises(Refused):
        _start(120.0, 0.25, 0.5, 0.96, 0.25, 0.0, basis=RefusingBasis())


def test_keys_sides_and_start_together():
    # The stage's order of calls: the keys, the sides, then the start. The feed of the
    # sides test above (c1 0.1, c2 0.3, c5 0.4, c4 0.2), with the product c5:
    #   keys (c2, c5); z_lighter = 0.1 (c1); z_heavier = 0.2 (c4)
    #   F = 100, x_B = 0.6: reach 0.4 / 0.6 = 0.6667 >= 0.6
    #   B = 100 x 0.4 / 0.6 = 66.667;  D = 33.333
    #   x_D = 1 - 10/33.333 = 1 - 0.3 = 0.7
    z = {"c1": 0.1, "c2": 0.3, "c5": 0.4, "c4": 0.2}
    light, heavy = sr.bottom_keys("c5", z, BOILING)
    lighter, heavier = sr.bottom_sides(z, BOILING, light, heavy)
    start = _start(100.0, z[light], z[heavy], 0.6, lighter, heavier)
    assert start["distillate_kgmole_h"] == pytest.approx(100 / 3, rel=1e-12)
    assert start["x_distillate_light"] == pytest.approx(0.7, rel=1e-12)


# -- bottom_start, with case_basis as it is ------------------------------------------------------


def test_the_reflux_ratio_is_default_reflux_as_it_is(real_basis):
    # The inputs of the first stand-in test: x_F = z_L = 0.25, x_D = 11/23, alpha = 2.
    #   s = 1 + (alpha - 1) x_F = 1.25;  theta = alpha / s = 1.6
    #   r_min = (x_D s - alpha x_F) / ((alpha - 1) x_F (1 - x_F))
    #         = (55/92 - 46/92) / (3/16) = (9/92) x (16/3) = 12/23 = 0.52174
    #   (Underwood's unsimplified form: 2 (11/23) / 0.4 + (12/23) / (-0.6) - 1
    #    = 55/23 - 20/23 - 23/23 = 12/23)
    #   R = REFLUX_FACTOR x r_min = 1.3 x 12/23 = 15.6/23 = 0.67826
    start = _start(120.0, 0.25, 0.5, 0.96, 0.25, 0.0, alpha=2.0, basis=real_basis)
    assert start["reflux_ratio"] == pytest.approx(15.6 / 23, rel=1e-9)
    assert start["rules"]["reflux_ratio"] == "case_basis.default_reflux"
    assert real_basis.REFLUX_FACTOR == 1.3


def test_the_reflux_ratio_of_a_feed_with_a_heavier_component(real_basis):
    # The inputs of the second stand-in test: x_F = 0.3, x_D = 11/15, alpha = 3.
    #   s = 1 + 2 x 0.3 = 1.6;  theta = 3 / 1.6 = 1.875
    #   r_min = (11/15 x 1.6 - 3 x 0.3) / (2 x 0.3 x 0.7)
    #         = (17.6/15 - 13.5/15) / 0.42 = (4.1/15) / 0.42 = 4.1 / 6.3 = 41/63 = 0.65079
    #   (unsimplified: 3 (11/15) / 1.125 + (4/15) / (-0.875) - 1
    #    = 1.95556 - 0.30476 - 1 = 0.65079)
    #   R = 1.3 x 41/63 = 53.3/63 = 0.84603
    start = _start(200.0, 0.3, 0.5, 0.8, 0.1, 0.1, alpha=3.0, basis=real_basis)
    assert start["reflux_ratio"] == pytest.approx(53.3 / 63, rel=1e-9)


@pytest.mark.parametrize(
    ("feed", "z_light", "z_heavy", "x_bottoms", "z_lighter", "z_heavier", "alpha"),
    [
        # x_D = 11/15 = 0.733 is below the vapour in equilibrium with the feed at alpha = 8:
        # y = 8 x 0.3 / (1 + 7 x 0.3) = 2.4 / 3.1 = 0.774, so r_min is not positive
        (200.0, 0.3, 0.5, 0.8, 0.1, 0.1, 8.0),
        # x_D not above z_L: F = 100; c1 0.5 (lighter), c2 0.2, c3 0.3; x_B = 0.75:
        #   B = 40, D = 60; x_D = 1 - 50/60 = 1/6 = 0.167 < z_L = 0.2
        (100.0, 0.2, 0.3, 0.75, 0.5, 0.0, 2.0),
    ],
)
def test_default_reflux_refuses_a_separation_it_cannot_serve(
    real_basis, feed, z_light, z_heavy, x_bottoms, z_lighter, z_heavier, alpha
):
    with pytest.raises(real_basis.SeparationError):
        _start(
            feed, z_light, z_heavy, x_bottoms, z_lighter, z_heavier, alpha, real_basis
        )


def test_the_pure_distillate_is_the_case_that_default_reflux_refuses(real_basis):
    # Why the stop exists: the two keys alone, c2 0.4 and c3 0.6, x_B = 0.95, give x_D = 1,
    # and default_reflux as it is needs x_D strictly below 1.
    with pytest.raises(real_basis.FractionError):
        real_basis.default_reflux(2.0, 0.4, 1.0)
    with pytest.raises(sr.StartRuleError) as info:
        _start(100.0, 0.4, 0.6, 0.95, 0.0, 0.0, basis=real_basis)
    assert _code(info) == "pure_distillate"


# -- the module ----------------------------------------------------------------------------------


def test_every_stop_of_the_module_has_a_listed_code():
    tree = ast.parse(MODULE.read_text(encoding="utf-8"))
    raised = {
        node.args[0].value
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and getattr(node.func, "id", None) == "StartRuleError"
        and node.args
        and isinstance(node.args[0], ast.Constant)
    }
    assert raised == set(sr.CODES)
    assert len(sr.CODES) == len(set(sr.CODES))


def test_the_module_imports_only_the_standard_library_and_holds_no_number_of_its_own():
    """Pure code: no import of HYSYS, of a model, of ``case_basis`` or of a module of the
    chain (``case_basis`` is passed in); and no number but 0 and 1, so no hand-chosen
    constant hides in the rule (``RULES.md`` rules 5 and 19; no new DEFAULT row)."""
    tree = ast.parse(MODULE.read_text(encoding="utf-8"))
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported |= {alias.name.split(".")[0] for alias in node.names}
        elif isinstance(node, ast.ImportFrom):
            assert node.level == 0, "no relative import"
            imported.add((node.module or "").split(".")[0])
    assert imported <= {"__future__", "math", "numbers", "collections", "typing"}
    numbers_ = [
        node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant)
        and isinstance(node.value, (int, float))
        and not isinstance(node.value, bool)
    ]
    assert set(numbers_) <= {0, 1}


def test_the_module_holds_no_token_of_p_s1s_list_when_the_tree_has_it(monkeypatch):
    """P-S1's ``audit_no_cs4`` searches every module that the chain reaches, docstrings
    included; once B-S1's stage calls the rule, this module is one. The list is not on
    every branch."""
    if not (NO_CS4.is_file() and NO_CS4_TOKENS.is_file()):
        pytest.skip("tools/paper/audit_no_cs4.py or its token list is not in this tree")
    spec = importlib.util.spec_from_file_location("_h6_audit_no_cs4", NO_CS4)
    audit = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, "_h6_audit_no_cs4", audit)
    spec.loader.exec_module(audit)
    if not hasattr(audit, "_word_pattern"):
        pytest.skip("audit_no_cs4.py has no _word_pattern in this tree")
    tokens, _ = audit.read_tokens(NO_CS4_TOKENS)
    patterns = [(token.line, audit._word_pattern(token.text)) for token in tokens]
    assert patterns
    text = MODULE.read_text(encoding="utf-8")
    # (the module's line, the token's line in the list): never a token's own text
    found = [
        (n, token_line)
        for n, line in enumerate(text.splitlines(), start=1)
        for token_line, pattern in patterns
        if pattern.search(line)
    ]
    assert found == []


def test_the_module_names_no_case():
    text = MODULE.read_text(encoding="utf-8").lower()
    words = (
        "cs4",
        "hda",
        "oracle",
        "turton",
        "benzene",
        "toluene",
        "methane",
        "hydrogen",
    )
    assert [w for w in words if re.search(rf"\b{w}\b", text)] == []
