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

BOTTOMS = "W5"
NEUTRAL_SHEET = general.neutral_sheet
START_GOALS = ["distillate_rate", "reflux_ratio"]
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
    sheet = NEUTRAL_SHEET(
        components, z, product=product, heater_outlet_C=heater_outlet_C
    )
    sheet["product"]["stream"] = BOTTOMS
    sheet["product"]["purity"]["location"]["label"] = BOTTOMS
    assert fmt.check_answers(sheet) == [], fmt.check_answers(sheet)
    return sheet


def bottom_chain(tmp_path, monkeypatch, components, z, product: str):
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
    lines = [general.neutral_script()]
    for key, name, role in extra:
        lines.append(f"add_stream({key!r}, {name!r})\n")
        lines.append(f"connect_column_product('Q1', {key!r}, {role!r})\n")
    path = tmp_path / d0_driver.SCRIPT_NAME
    path.write_text("".join(lines), encoding="utf-8")
    return d0_driver.read_fork_build(path)


def _draw(build, stream: str, component: str) -> tuple[str | None, Any]:
    product = {"stream": stream, "component": component, "purity": {"value": 0.95}}
    try:
        return stg.overhead_draw(build, "Q1", product), None
    except stg.LoopStop as stop:
        return None, stop


def test_a_product_drawn_at_the_bottom_passes_the_check_before_hysys(tmp_path):
    build = _build(tmp_path, (("W6", "N6", "side_draw"), ("W7", "N7", "water_draw")))
    assert _draw(build, "N3", "Alpha") == ("distillate", None)
    assert _draw(build, "N4", "Alpha") == ("overhead_vapour", None)
    for stream, role in (("N6", "side_draw"), ("N7", "water_draw")):
        drawn, stop = _draw(build, stream, "Beta")
        assert drawn is None and stop.code == "product_not_overhead"
        [question] = stop.questions
        assert (question["role"], question["start_goals"]) == (role, START_GOALS)
    for stream in ("N5", BOTTOMS):
        drawn, stop = _draw(build, stream, "Gamma")
        assert (drawn, getattr(stop, "code", None)) == ("bottoms", None)


def test_the_bottom_rule_starts_a_product_drawn_at_the_bottom(tmp_path, monkeypatch):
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
    assert start["z_lighter"] == pytest.approx(0.38)
    assert start["z_heavier"] == 0.0
    assert start["x_bottoms"] == pytest.approx(0.95)
    assert start["top_kPa"] == pytest.approx(250.0)
    assert start["alpha"] == pytest.approx(2.0)
    assert start["reflux_ratio"] == pytest.approx(1.5)
    assert start["bottoms_kgmole_h"] == pytest.approx(20.0 / 0.95)
    assert start["distillate_kgmole_h"] == pytest.approx(1500.0 / 19.0)
    assert start["x_distillate_light"] == pytest.approx(389.0 / 750.0)
    assert start["rules"] == RULES
    assert "z_light" not in start and "x_distillate" not in start
    calls = chain.basis.calls
    assert ("alpha_from_boiling_points", 70.0, 120.0, 250.0) in calls
    reflux = [c[1:] for c in calls if c[0] == "default_reflux"]
    assert reflux and all(
        c == pytest.approx((2.0, 0.42, 389.0 / 750.0)) for c in reflux
    ), reflux
    steps = _column_steps(out)
    assert steps, code
    params = steps[0]["params"]
    assert params["start_pair"] == ["reflux_ratio", "distillate_rate"]
    assert params["final_pair"] == ["purity", "reflux_ratio"]
    assert params["start_goals"] == {
        "reflux_ratio": pytest.approx(1.5),
        "distillate_rate": pytest.approx(1500.0 / 19.0),
    }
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


def test_a_bottom_draw_with_nothing_lighter_than_the_light_key_stops_pure_distillate(
    tmp_path, monkeypatch
):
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
    assert out is not None and (out / "work.hsc").is_file()
    assert chain.basis.calls == [
        ("alpha_from_boiling_points", 20.0, 70.0, 250.0)
    ] * len(column)
    assert not (out / "start_pair.json").exists()
    assert not (out / "built.hsc").exists()


def test_a_bottom_product_with_nothing_boiling_below_it_stops_no_light_key(
    tmp_path, monkeypatch
):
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
    pass


class RefusingBasis(general.CaseBasisStandIn):
    def default_reflux(self, alpha, x_feed, x_distillate):
        self.calls.append(("default_reflux", alpha, x_feed, x_distillate))
        raise MadeUpBasisError("a made-up refusal of the reflux")


def test_an_error_of_case_basis_in_the_bottom_rule_stays_start_pair_basis(
    tmp_path, monkeypatch
):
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


def _fallback(basis, **goals: Any) -> dict | None:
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
