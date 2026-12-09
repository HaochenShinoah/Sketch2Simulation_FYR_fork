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

BOILING = {
    "c6": -80.0,
    "c1": -40.0,
    "c2": 25.0,
    "c5": 60.0,
    "c3": 95.0,
    "c4": 130.0,
}


class StandInBasis:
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


def test_the_light_key_is_the_next_lower_boiling_point_among_the_feeds_components():
    z = {"c1": 0.2, "c2": 0.3, "c3": 0.5}
    assert sr.bottom_keys("c3", z, BOILING) == ("c2", "c3")


def test_a_component_absent_from_the_feed_is_not_a_key():
    z = {"c1": 0.4, "c2": 0.0, "c3": 0.6}
    assert sr.bottom_keys("c3", z, BOILING) == ("c1", "c3")


def test_a_component_heavier_than_the_product_is_not_a_key():
    z = {"c1": 0.1, "c2": 0.3, "c5": 0.4, "c4": 0.2}
    assert sr.bottom_keys("c5", z, BOILING) == ("c2", "c5")


def test_the_order_of_the_feed_does_not_matter():
    z = {"c3": 0.5, "c1": 0.2, "c2": 0.3}
    assert sr.bottom_keys("c3", z, BOILING) == ("c2", "c3")
    assert sr.bottom_keys("c3", dict(reversed(z.items())), BOILING) == ("c2", "c3")


@pytest.mark.parametrize(
    "z",
    [
        {"c1": 0.4, "c2": 0.6, "c3": 0.0},
        {"c1": 0.4, "c2": 0.6},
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
        ("c1", {"c1": 0.5, "c2": 0.3, "c3": 0.2}),
        ("c2", {"c1": 0.0, "c2": 0.7, "c3": 0.3}),
        ("c3", {"c3": 1.0}),
    ],
)
def test_a_product_with_nothing_lighter_in_the_feed_is_a_named_stop(product, z):
    with pytest.raises(sr.StartRuleError) as info:
        sr.bottom_keys(product, z, BOILING)
    assert _code(info) == "no_light_key"
    assert product in str(info.value)


def test_two_light_keys_at_one_boiling_point_are_a_named_stop():
    boiling = {"c1": 25.0, "c2": 25.0, "c3": 95.0}
    with pytest.raises(sr.StartRuleError) as info:
        sr.bottom_keys("c3", {"c1": 0.3, "c2": 0.3, "c3": 0.4}, boiling)
    assert _code(info) == "light_key_tie"
    assert "c1" in str(info.value) and "c2" in str(info.value)


def test_a_component_at_the_products_boiling_point_is_a_named_stop():
    boiling = {"c1": -40.0, "c3": 95.0, "c4": 95.0}
    with pytest.raises(sr.StartRuleError) as info:
        sr.bottom_keys("c3", {"c1": 0.2, "c3": 0.4, "c4": 0.4}, boiling)
    assert _code(info) == "heavy_key_tie"
    assert "c4" in str(info.value)


@pytest.mark.parametrize(
    ("z", "boiling"),
    [
        ({"c1": float("nan"), "c3": 0.5}, BOILING),
        ({"c1": -0.1, "c3": 0.5}, BOILING),
        ({"c1": 1.5, "c3": 0.5}, BOILING),
        ({"c1": True, "c3": 0.5}, BOILING),
        ({"c1": "0.5", "c3": 0.5}, BOILING),
        ({"c1": 0.5, "c3": 0.5}, {"c3": 95.0}),
        ({"c1": 0.5, "c3": 0.5}, {"c1": -40.0}),
        ({"c1": 0.5, "c3": 0.5}, {"c1": float("inf"), "c3": 95.0}),
    ],
)
def test_bad_inputs_of_bottom_keys_are_a_named_stop(z, boiling):
    with pytest.raises(sr.StartRuleError) as info:
        sr.bottom_keys("c3", z, boiling)
    assert _code(info) == "bad_inputs"


def test_an_absent_component_needs_no_boiling_point():
    boiling = {"c1": -40.0, "c3": 95.0}
    keys = sr.bottom_keys("c3", {"c1": 0.4, "c2": 0.0, "c3": 0.6}, boiling)
    assert keys == ("c1", "c3")


def test_the_sides_sum_the_fractions_beyond_each_key():
    z = {"c1": 0.1, "c2": 0.3, "c5": 0.4, "c4": 0.2}
    assert sr.bottom_sides(z, BOILING, "c2", "c5") == (0.1, 0.2)


def test_the_sides_are_summed_from_the_fractions_as_given():
    z = {"c6": 0.05, "c1": 0.1, "c2": 0.25, "c5": 0.0, "c3": 0.6}
    lighter, heavier = sr.bottom_sides(z, BOILING, "c2", "c3")
    assert lighter == pytest.approx(0.15, rel=1e-15)
    assert heavier == 0.0
    assert sr.bottom_sides(dict(reversed(z.items())), BOILING, "c2", "c3") == (
        lighter,
        heavier,
    )


def test_a_feed_of_the_two_keys_has_no_side():
    assert sr.bottom_sides({"c2": 0.4, "c3": 0.6}, BOILING, "c2", "c3") == (0.0, 0.0)


@pytest.mark.parametrize(
    ("z", "light", "heavy", "code"),
    [
        ({"c1": 0.4, "c3": 0.6}, "c2", "c3", "bad_inputs"),
        ({"c2": 0.4, "c3": 0.0, "c4": 0.6}, "c2", "c3", "bad_inputs"),
        ({"c2": 0.4, "c3": 0.6}, "c3", "c2", "bad_inputs"),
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
        ({"c1": 25.0, "c2": 25.0, "c3": 95.0, "c4": 130.0}, "light_key_tie"),
        ({"c1": -40.0, "c2": 25.0, "c3": 95.0, "c4": 95.0}, "heavy_key_tie"),
    ],
)
def test_a_tie_with_a_key_is_a_named_stop_in_the_sides_too(boiling, code):
    z = {"c1": 0.1, "c2": 0.3, "c3": 0.4, "c4": 0.2}
    with pytest.raises(sr.StartRuleError) as info:
        sr.bottom_sides(z, boiling, "c2", "c3")
    assert _code(info) == code


def test_the_bottoms_take_the_heavy_keys_whole_flow_and_the_light_key_the_rest():
    basis = StandInBasis(ratio=2.0)
    start = _start(120.0, 0.25, 0.5, 0.96, z_lighter=0.25, z_heavier=0.0, basis=basis)
    assert start["bottoms_kgmole_h"] == pytest.approx(62.5, rel=1e-12)
    assert start["distillate_kgmole_h"] == pytest.approx(57.5, rel=1e-12)
    assert start["x_distillate_light"] == pytest.approx(11 / 23, rel=1e-12)
    assert start["reflux_ratio"] == 2.0
    assert len(basis.calls) == 1
    alpha, x_feed, x_distillate = basis.calls[0]
    assert (alpha, x_feed) == (2.0, 0.25)
    assert x_distillate == start["x_distillate_light"]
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
    basis = StandInBasis()
    start = _start(
        200.0, 0.3, 0.5, 0.8, z_lighter=0.1, z_heavier=0.1, alpha=3.0, basis=basis
    )
    assert start["bottoms_kgmole_h"] == pytest.approx(125.0, rel=1e-12)
    assert start["distillate_kgmole_h"] == pytest.approx(75.0, rel=1e-12)
    assert start["x_distillate_light"] == pytest.approx(11 / 15, rel=1e-12)
    assert basis.calls[0][:2] == (3.0, 0.3)


def test_a_purity_at_the_reach_of_the_feed_puts_no_light_key_in_the_bottoms():
    start = _start(100.0, 0.4, 0.4, 0.8, z_lighter=0.1, z_heavier=0.1)
    assert start["bottoms_kgmole_h"] == pytest.approx(50.0, rel=1e-12)
    assert start["x_distillate_light"] == pytest.approx(0.8, rel=1e-12)


def test_a_purity_beyond_the_reach_of_the_feed_is_a_named_stop():
    basis = StandInBasis()
    with pytest.raises(sr.StartRuleError) as info:
        _start(100.0, 0.3, 0.4, 0.9, z_lighter=0.1, z_heavier=0.2, basis=basis)
    assert _code(info) == "bottoms_purity_out_of_reach"
    assert basis.calls == []


@pytest.mark.parametrize(
    ("z_light", "z_heavy", "x_bottoms", "z_heavier"),
    [
        (0.4, 0.6, 0.95, 0.0),
        (0.3, 0.5, 0.7, 0.2),
    ],
)
def test_a_feed_with_nothing_lighter_than_the_light_key_is_a_named_stop(
    z_light, z_heavy, x_bottoms, z_heavier
):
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
        (50.0, 0.75, 0.75),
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
        (0.05, 0.55),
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
    z = {"c1": 0.1, "c2": 0.3, "c5": 0.4, "c4": 0.2}
    light, heavy = sr.bottom_keys("c5", z, BOILING)
    lighter, heavier = sr.bottom_sides(z, BOILING, light, heavy)
    start = _start(100.0, z[light], z[heavy], 0.6, lighter, heavier)
    assert start["distillate_kgmole_h"] == pytest.approx(100 / 3, rel=1e-12)
    assert start["x_distillate_light"] == pytest.approx(0.7, rel=1e-12)


def test_the_reflux_ratio_is_default_reflux_as_it_is(real_basis):
    start = _start(120.0, 0.25, 0.5, 0.96, 0.25, 0.0, alpha=2.0, basis=real_basis)
    assert start["reflux_ratio"] == pytest.approx(15.6 / 23, rel=1e-9)
    assert start["rules"]["reflux_ratio"] == "case_basis.default_reflux"
    assert real_basis.REFLUX_FACTOR == 1.3


def test_the_reflux_ratio_of_a_feed_with_a_heavier_component(real_basis):
    start = _start(200.0, 0.3, 0.5, 0.8, 0.1, 0.1, alpha=3.0, basis=real_basis)
    assert start["reflux_ratio"] == pytest.approx(53.3 / 63, rel=1e-9)


@pytest.mark.parametrize(
    ("feed", "z_light", "z_heavy", "x_bottoms", "z_lighter", "z_heavier", "alpha"),
    [
        (200.0, 0.3, 0.5, 0.8, 0.1, 0.1, 8.0),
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
    with pytest.raises(real_basis.FractionError):
        real_basis.default_reflux(2.0, 0.4, 1.0)
    with pytest.raises(sr.StartRuleError) as info:
        _start(100.0, 0.4, 0.6, 0.95, 0.0, 0.0, basis=real_basis)
    assert _code(info) == "pure_distillate"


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
