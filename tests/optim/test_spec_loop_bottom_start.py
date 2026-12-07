"""Stand-in tests of the start rule for a product drawn at the bottom, wired into stage
``loop`` (B-S1's helper, task H6; amendment 20, 20.3, R1 (b); amendment 30, 30.7, item 4
(e); amendment 32, 32.6, item 4).

The rule is ``start_rule`` (H6), tested alone in ``test_spec_loop_start_rule.py``. These
tests show its wiring into ``stage.py``, as the helper's note ``B-S1_H3.md`` sets it out
(section "How B-S1 wires H6"):

1. The check before HYSYS (``stage.overhead_draw``) passes a product drawn at the bottom
   and returns its role, ``bottoms``. A product at the top passes as before, and a side
   draw or a water draw is still the named stop ``product_not_overhead``.
2. The column part, for a product at the bottom: the keys by ``start_rule.bottom_keys``
   (the product is the heavy key) on the column feed's whole composition, the sides by
   ``start_rule.bottom_sides``, alpha from ``case_basis.alpha_from_boiling_points`` on the
   two keys at the top pressure, and the start by ``start_rule.bottom_start``. The start
   goals are its reflux ratio and its distillate rate, on the start pair as before (the
   reflux ratio and the distillate rate), with the rule's texts as their refs, and the
   top rule is not called. ``start_pair.json`` holds the bottom side's record.
3. A stop of the rule (``start_rule.StartRuleError``) is the named stop of its code, with
   one question for the start goals. An error of ``case_basis`` stays ``start_pair_basis``.
4. ``column_step.fallback_params`` takes the start goals it is given (``goals``), and then
   it does not call ``templates.start_pair``.

The interface is the helper's note, and these tests come before the code: at ff8e30c each
fails at its own assertion. A keyword the code does not take yet gives None, and so does a
stop that is not raised, so that no test stops at collection or on an exception of its
own.

Neutral ids only: the neutral case of ``test_spec_loop_general_case`` (H8: the heater N-Q2
and the column N-Q1 with a partial condenser; streams W1 to W5, their HYSYS names N1 to
N5; components Alpha, Beta and Gamma), with its sheet's product moved from W3, the
distillate, to W5, the bottoms. Every number is made up there or here, and every expected
value is worked by hand in a comment (``RULES.md`` rule 18). No HYSYS, no model call, no
web request.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from sketch2sim.optim.spec_loop import __main__ as command
from sketch2sim.optim.spec_loop import answers as fmt
from sketch2sim.optim.spec_loop import column_step, d0_driver
from sketch2sim.optim.spec_loop import stage as stg
from sketch2sim.optim.spec_loop.templates import load_defaults

from . import test_spec_loop_general_case as general
from .standin_fork_build import no_real_hysys  # noqa: F401 - the autouse guard

BOTTOMS = "W5"  # Q1's bottoms in the neutral build (HYSYS name N5)
NEUTRAL_SHEET = general.neutral_sheet  # H8's sheet: the product in W3, the distillate
START_GOALS = ["distillate_rate", "reflux_ratio"]
# the texts of the bottom rule's own steps (start_rule.RULES) and the stand-in's reflux
RULES = {
    "distillate_rate": "D = F - B, B = F z / x_B",
    "x_distillate_light": "x_D = 1 - F z_lighter / D",
    "reflux_ratio": "the H8 stand-in's default_reflux",
}


def bottom_sheet(
    components: tuple[str, ...] = general.TWO,
    z: dict[str, float] | None = None,
    *,
    product: str = "Alpha",
    heater_outlet_C: float | None = 85.0,
) -> dict:
    """H8's sheet with its product, and the place of the product's purity, moved from W3
    to W5, the bottoms."""
    sheet = NEUTRAL_SHEET(
        components, z, product=product, heater_outlet_C=heater_outlet_C
    )
    sheet["product"]["stream"] = BOTTOMS
    sheet["product"]["purity"]["location"]["label"] = BOTTOMS
    assert fmt.check_answers(sheet) == [], fmt.check_answers(sheet)
    return sheet


def bottom_chain(tmp_path, monkeypatch, components, z, product: str):
    """Stages ``fork`` and ``d0`` on the neutral case whose product is drawn at the
    bottom (``general.neutral_chain`` on :func:`bottom_sheet`); the loop's stand-ins
    ready."""
    monkeypatch.setattr(general, "neutral_sheet", bottom_sheet)
    return general.neutral_chain(tmp_path, components, z, product=product)


def _run_loop(chain) -> tuple[int, Path | None]:
    code = command.main([*chain.argv, "--stage", "loop"], hooks=chain.hooks)
    loop = chain.folder / "loop"
    outs = sorted(p for p in loop.iterdir() if p.is_dir()) if loop.is_dir() else []
    return code, (outs[0] if len(outs) == 1 else None)


def _json(path: Path | None) -> Any:
    if path is None or not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def _jsonl(path: Path | None) -> list[dict]:
    if path is None or not path.is_file():
        return []
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()]


def _stop(chain) -> dict:
    return _json(chain.folder / "questions.json") or {}


def _failed_start(chain, out: Path | None, code: str) -> list[dict]:
    """The column part's failed start (amendment 76, 76.4, item 2 (a)): a stop of the
    start rule no longer ends the stage by name; each column step record is failed,
    named by the rule's code, with what the status read, and the fixed menu (the
    agents off) takes the part. The records, one for each start of the part."""
    assert not (chain.folder / "questions.json").exists()
    column = _column_steps(out)
    assert column and all(
        not s["ok"]
        and s["error"]["class"] == "stop"
        and s["error"]["code"] == code
        and "unsolved" in s["result"]
        for s in column
    )
    return column


def _column_steps(out: Path | None) -> list[dict]:
    steps = sorted((out / "steps").glob("*.json")) if out is not None else []
    records = [json.loads(p.read_text(encoding="utf-8")) for p in steps]
    return [s for s in records if s.get("step") == "column"]


def _build(tmp_path: Path, extra: tuple[tuple[str, str, str], ...] = ()):
    """The neutral fork build (``general.neutral_script``), with ``extra`` products of
    Q1 (stream key, HYSYS name, role), read by ``d0_driver.read_fork_build``."""
    lines = [general.neutral_script()]
    for key, name, role in extra:
        lines.append(f"add_stream({key!r}, {name!r})\n")
        lines.append(f"connect_column_product('Q1', {key!r}, {role!r})\n")
    path = tmp_path / d0_driver.SCRIPT_NAME
    path.write_text("".join(lines), encoding="utf-8")
    return d0_driver.read_fork_build(path)


def _draw(build, stream: str, component: str) -> tuple[str | None, Any]:
    """``stage.overhead_draw``'s role for the sheet's product in ``stream``, or its
    stop."""
    product = {"stream": stream, "component": component, "purity": {"value": 0.95}}
    try:
        return stg.overhead_draw(build, "Q1", product), None
    except stg.LoopStop as stop:
        return None, stop


# -- 1. the check before HYSYS -------------------------------------------------------------


def test_a_product_drawn_at_the_bottom_passes_the_check_before_hysys(tmp_path):
    """Rule: ``stage.overhead_draw`` returns the role of the product's draw when a start
    rule holds for it: at the top (``templates.start_pair``) and at the bottom
    (``start_rule``, H6). The neutral build's W5 (N5) is Q1's bottoms. A side draw or a
    water draw is still the named stop ``product_not_overhead``, before HYSYS opens."""
    build = _build(tmp_path, (("W6", "N6", "side_draw"), ("W7", "N7", "water_draw")))
    # the controls: the top passes as before; the side and the water draw stop
    assert _draw(build, "N3", "Alpha") == ("distillate", None)
    assert _draw(build, "N4", "Alpha") == ("overhead_vapour", None)
    for stream, role in (("N6", "side_draw"), ("N7", "water_draw")):
        drawn, stop = _draw(build, stream, "Beta")
        assert drawn is None and stop.code == "product_not_overhead"
        [question] = stop.questions
        assert (question["role"], question["start_goals"]) == (role, START_GOALS)
    # the bottoms, by its HYSYS name and by its stream key as the sheet gives it
    for stream in ("N5", BOTTOMS):
        drawn, stop = _draw(build, stream, "Gamma")
        assert (drawn, getattr(stop, "code", None)) == ("bottoms", None)


# -- 2. the column part's start for a product at the bottom -------------------------------


def test_the_bottom_rule_starts_a_product_drawn_at_the_bottom(tmp_path, monkeypatch):
    """Rule: the column part (``stage`` column action) starts a product drawn at the
    bottom by ``start_rule``. Of the three components, Gamma (120 C) is the product in
    W5. Beta (70 C) boils next below it, so the keys are Beta and Gamma; Alpha (20 C)
    boils below the light key. The feed N2: 100 kgmole/h of Alpha 0.38, Gamma 0.20 and
    Beta 0.42 (the heater passes W1 on); the purity 0.95; the top 250 kPa."""
    chain = bottom_chain(tmp_path, monkeypatch, general.THREE, general.Z_THREE, "Gamma")
    code, out = _run_loop(chain)
    assert _stop(chain).get("stop") is None, _stop(chain).get("message")
    start = _json(None if out is None else out / "start_pair.json")
    assert start is not None and start.get("side") == "bottom", start
    assert start["feed"] == "N2"
    assert start["flow_kgmole_h"] == pytest.approx(100.0)
    assert start["feed_z"] == pytest.approx(general.Z_THREE)
    assert start["keys"] == ["Beta", "Gamma"]
    assert start["boiling_points_C"] == {"Beta": 70.0, "Gamma": 120.0}
    # z_lighter: Alpha's 0.38, below the light key; z_heavier: nothing boils above Gamma
    assert start["z_lighter"] == pytest.approx(0.38)
    assert start["z_heavier"] == 0.0
    assert start["x_bottoms"] == pytest.approx(0.95)
    assert start["top_kPa"] == pytest.approx(250.0)
    # the stand-in: alpha = 1 + (120 - 70) / 50 = 2; r_min = 1 / (2 - 1) = 1; R = 1.5
    assert start["alpha"] == pytest.approx(2.0)
    assert start["reflux_ratio"] == pytest.approx(1.5)
    # B = F z_H / x_B = 100 * 0.20 / 0.95 = 20 / 0.95 = 21.0526 kgmole/h
    assert start["bottoms_kgmole_h"] == pytest.approx(20.0 / 0.95)
    # D = F - B = 100 - 21.0526 = 78.9474 kgmole/h (= 1500 / 19)
    assert start["distillate_kgmole_h"] == pytest.approx(1500.0 / 19.0)
    # x_D = 1 - F z_lighter / D = 1 - 38 / 78.9474 = 1 - 0.48133 = 0.51867 (= 389 / 750)
    assert start["x_distillate_light"] == pytest.approx(389.0 / 750.0)
    assert start["rules"] == RULES
    # the names of the top rule's record would name the heavy key's fraction and the
    # bottoms' purity wrongly: the bottom side's record does not hold them
    assert "z_light" not in start and "x_distillate" not in start
    # case_basis: alpha on the keys' boiling points at the top pressure; the reflux of
    # the bottom rule alone, default_reflux(alpha, z_L, x_D) = (2, Beta's 0.42, 0.51867):
    # the top rule's call, (2, 0.20, 0.95), is not made
    calls = chain.basis.calls
    assert ("alpha_from_boiling_points", 70.0, 120.0, 250.0) in calls
    reflux = [c[1:] for c in calls if c[0] == "default_reflux"]
    assert reflux and all(
        c == pytest.approx((2.0, 0.42, 389.0 / 750.0)) for c in reflux
    ), reflux
    # the column step: the start pair as before, its goals the bottom rule's
    steps = _column_steps(out)
    assert steps, code
    params = steps[0]["params"]
    assert params["start_pair"] == ["reflux_ratio", "distillate_rate"]
    assert params["final_pair"] == ["purity", "reflux_ratio"]
    assert params["start_goals"] == {
        "reflux_ratio": pytest.approx(1.5),
        "distillate_rate": pytest.approx(1500.0 / 19.0),
    }
    # the two start goals go through the door with the rule as their origin and the
    # rule's texts as their refs
    goals = {
        w["slot"]: (w["value"], w["source"], w["ref"])
        for w in _jsonl(out / "proposals.jsonl")
        if w["slot"] in ("Q1:start_reflux_ratio", "Q1:start_distillate_rate")
    }
    assert goals["Q1:start_reflux_ratio"] == (
        pytest.approx(1.5),
        "rule",
        RULES["reflux_ratio"],
    )
    assert goals["Q1:start_distillate_rate"] == (
        pytest.approx(1500.0 / 19.0),
        "rule",
        RULES["distillate_rate"],
    )


def test_a_product_at_the_bottom_in_the_short_order_meets_no_retake(
    tmp_path, monkeypatch
):
    """Amendment 214, part A, T3: the retake of the distillate rate belongs to part
    ``column_final`` of the long order, and it is skipped for a product at the bottom
    (gate (e), tested on the long stand-in in ``test_spec_loop_column_retake.py``). The
    neutral case takes the short order: its column part starts the product at the
    bottom by the bottom rule as before, with one read of the feed, no event of a
    retake and no record of one."""
    chain = bottom_chain(tmp_path, monkeypatch, general.THREE, general.Z_THREE, "Gamma")
    code, out = _run_loop(chain)
    assert code == command.EXIT["ok"]
    names = [e["event"] for e in general._log(chain.folder)]
    assert names.count("column_feed") == 1
    assert not {"column_retake", "column_retake_skipped"} & set(names)
    assert out is not None and not list(out.glob("start_pair_retake*.json"))
    assert _json(out / "start_pair.json")["side"] == "bottom"


# -- 3. the stops of the rule ---------------------------------------------------------------


def test_a_bottom_draw_with_nothing_lighter_than_the_light_key_stops_pure_distillate(
    tmp_path, monkeypatch
):
    """Rule: ``start_rule``'s stop ``pure_distillate`` (the helper's question 5), named by
    its code after round 0, with one question for the start goals: the column part
    fails with a step record of that name, which keeps the question (amendment 76,
    76.4, item 2 (a); the stage once stopped by name). Of the two, Beta
    (70 C) is the product in W5 and Alpha (20 C) the light key; nothing boils below
    Alpha, so z_lighter = 0 and the distillate would be Alpha alone, x_D = 1. The rule
    decides it from the feed, before ``default_reflux``: B = 100 * 0.62 / 0.95 = 65.263
    and D = 100 - 65.263 = 34.737 kgmole/h, so the rule's earlier checks pass."""
    chain = bottom_chain(tmp_path, monkeypatch, general.TWO, general.Z_TWO, "Beta")
    code, out = _run_loop(chain)
    assert code == command.EXIT["unsolved"]
    column = _failed_start(chain, out, "pure_distillate")
    for record in column:
        assert "x_D = 1" in record["error"]["text"]
        [question] = record["result"]["questions"]
        assert question["id"] == "q_bottom_start_Q1" and question["about"] == "Q1"
        assert question["component"] == "Beta"
        assert question["start_goals"] == START_GOALS
    # the stop comes in the column part: the case was opened, round 0 ran, and alpha
    # was taken on the keys (Alpha 20 C, Beta 70 C) at the top, once for each start of
    # the part (its action and the fixed menu's reset_and_run); no reflux was asked
    assert out is not None and (out / "work.hsc").is_file()
    assert chain.basis.calls == [
        ("alpha_from_boiling_points", 20.0, 70.0, 250.0)
    ] * len(column)
    assert not (out / "start_pair.json").exists()
    assert not (out / "built.hsc").exists()


def test_a_bottom_product_with_nothing_boiling_below_it_stops_no_light_key(
    tmp_path, monkeypatch
):
    """Rule: ``start_rule.bottom_keys``'s stop ``no_light_key``: the product drawn at the
    bottom is the heavy key, and here it is Alpha, which boils lowest (20 C against
    Beta's 70 C). The keys come before the top pressure and ``case_basis``: no call of
    the stand-in is made. The column part fails with a step record of that name, which
    keeps the question (amendment 76, 76.4, item 2 (a))."""
    chain = bottom_chain(tmp_path, monkeypatch, general.TWO, general.Z_TWO, "Alpha")
    code, out = _run_loop(chain)
    assert code == command.EXIT["unsolved"]
    for record in _failed_start(chain, out, "no_light_key"):
        [question] = record["result"]["questions"]
        assert question["id"] == "q_bottom_start_Q1"
        assert (question["component"], question["start_goals"]) == (
            "Alpha",
            START_GOALS,
        )
    assert chain.basis.calls == []
    assert out is not None and not (out / "start_pair.json").exists()


class MadeUpBasisError(ValueError):
    """A made-up error of the stand-in ``case_basis`` (as its own errors are)."""


class RefusingBasis(general.CaseBasisStandIn):
    """H8's stand-in, whose ``default_reflux`` refuses every start."""

    def default_reflux(self, alpha, x_feed, x_distillate):
        self.calls.append(("default_reflux", alpha, x_feed, x_distillate))
        raise MadeUpBasisError("a made-up refusal of the reflux")


def test_an_error_of_case_basis_in_the_bottom_rule_stays_start_pair_basis(
    tmp_path, monkeypatch
):
    """Rule: an error of ``case_basis`` passes through ``start_rule`` unchanged and stays
    the stop ``start_pair_basis``, with its own question; only a ``StartRuleError`` (a
    ``ValueError`` too) is named by its code. The column part fails with a step record
    of that name, which keeps the question (amendment 76, 76.4, item 2 (a)), once for
    each start of the part. The case of the second test, with a
    stand-in whose ``default_reflux`` refuses: the rule's own checks pass, so the
    refusal comes from ``default_reflux(2, 0.42, 0.51867)``."""
    chain = bottom_chain(tmp_path, monkeypatch, general.THREE, general.Z_THREE, "Gamma")
    basis = RefusingBasis()
    chain.hooks.loop["case_basis"] = basis
    code, out = _run_loop(chain)
    assert code == command.EXIT["unsolved"]
    column = _failed_start(chain, out, "start_pair_basis")
    for record in column:
        assert "MadeUpBasisError" in record["error"]["text"]
        assert [q["id"] for q in record["result"]["questions"]] == ["q_start_pair"]
    reflux = [c[1:] for c in basis.calls if c[0] == "default_reflux"]
    assert reflux == [pytest.approx((2.0, 0.42, 389.0 / 750.0))] * len(column)
    assert out is not None and not (out / "start_pair.json").exists()


# -- 4. the start goals given to column_step.fallback_params -------------------------------


def _fallback(basis, **goals: Any) -> dict | None:
    """``column_step.fallback_params`` on made-up inputs (F 100 kgmole/h, z 0.20, the
    purity 0.95, alpha 2), with ``goals`` when given; None where the keyword is not
    taken."""
    try:
        return column_step.fallback_params(
            flow=100.0,
            z=0.20,
            purity=0.95,
            alpha=2.0,
            case_basis=basis,
            defaults=load_defaults(),
            **goals,
        )
    except TypeError:
        return None


def test_fallback_params_takes_the_start_goals_it_is_given():
    """Rule: ``column_step.fallback_params`` keeps the top rule when no goals are given
    (D = F z / x_D = 100 * 0.20 / 0.95 = 21.0526 kgmole/h; the stand-in's reflux 1.5),
    and takes the start goals it is given (here the bottom rule's start of the second
    test) without calling ``templates.start_pair``: no call of ``case_basis``."""
    basis = general.CaseBasisStandIn()
    top = _fallback(basis)
    assert top is not None
    assert top["start_goals"] == {
        "reflux_ratio": pytest.approx(1.5),
        "distillate_rate": pytest.approx(20.0 / 0.95),
    }
    assert [c[0] for c in basis.calls] == ["default_reflux"]
    given = {
        "bottoms_kgmole_h": 20.0 / 0.95,
        "distillate_kgmole_h": 1500.0 / 19.0,
        "x_distillate_light": 389.0 / 750.0,
        "reflux_ratio": 1.5,
        "rules": RULES,
    }
    basis = general.CaseBasisStandIn()
    params = _fallback(basis, goals=given)
    assert params is not None, "fallback_params takes no goals"
    assert params["start_goals"] == {
        "reflux_ratio": 1.5,
        "distillate_rate": pytest.approx(1500.0 / 19.0),
    }
    assert (
        params["start_pair"] == top["start_pair"] == ["reflux_ratio", "distillate_rate"]
    )
    assert params["final_pair"] == top["final_pair"] == ["purity", "reflux_ratio"]
    assert params["iteration_cap"] == top["iteration_cap"]
    assert basis.calls == []
