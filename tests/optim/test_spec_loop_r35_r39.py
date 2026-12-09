from __future__ import annotations

import dataclasses
import inspect
import json
import sys
import types
from collections.abc import Callable
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from sketch2sim.optim.spec_loop import __main__ as command
from sketch2sim.optim.spec_loop import stage

from . import test_spec_loop_stage as stage_tests
from .standin_fork_build import no_real_hysys  # noqa: F401 - the autouse guard
from .test_spec_loop_general_case import THREE, neutral_chain

stage_chain = stage_tests.chain

TB_C = {"c1": 10.0, "c2": 40.0, "c3": 60.0, "c4": 90.0, "c5": 130.0}
TRACE = 1e-6


def keys_with_feed(component: str, feed_z: dict[str, float]) -> tuple[str, str]:
    if "feed_z" in inspect.signature(stage.keys_of).parameters:
        return stage.keys_of(component, TB_C, feed_z)
    return stage.keys_of(component, TB_C)


def keys_of_signature() -> str:
    return f"keys_of{inspect.signature(stage.keys_of)}"


def stop_of(call: Callable[[], Any]) -> stage.LoopStop | None:
    try:
        call()
    except stage.LoopStop as stop:
        return stop
    return None


AGENTS = "sketch2sim.optim.agents"
HARNESS = "sketch2sim.optim.agents._harness"
PIN_S = 123.0
DEPS_S = 45.0


def stand_in_harness(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    asked: list[str] = []

    def pin_entry_for(agent: str) -> SimpleNamespace:
        asked.append(agent)
        return SimpleNamespace(deadline_s=PIN_S)

    @dataclasses.dataclass(frozen=True)
    class AgentContext:
        log_dir: Path
        live: bool = False
        book: str = "closed"

    def run_agent(**kwargs: Any) -> None:
        return None

    package = types.ModuleType(AGENTS)
    harness = types.ModuleType(HARNESS)
    harness.pin_entry_for = pin_entry_for
    harness.AgentContext = AgentContext
    harness.run_agent = run_agent
    package._harness = harness
    monkeypatch.setitem(sys.modules, AGENTS, package)
    monkeypatch.setitem(sys.modules, HARNESS, harness)
    return asked


def harness_missing(monkeypatch: pytest.MonkeyPatch, form: str = "both") -> None:
    if form == "package":
        monkeypatch.delitem(sys.modules, HARNESS, raising=False)
    else:
        monkeypatch.setitem(sys.modules, HARNESS, None)
    if form != "module":
        monkeypatch.setitem(sys.modules, AGENTS, None)


def free_rounds_seen(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    seen: list[float] = []
    real = stage.FreeRounds
    signature = inspect.signature(real)

    class Seen(real):
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            bound = signature.bind(*args, **kwargs)
            bound.apply_defaults()
            seen.append(bound.arguments["try_s"])
            super().__init__(*args, **kwargs)

    monkeypatch.setattr(stage, "FreeRounds", Seen)
    return seen


def log_of(folder: Path) -> list[dict]:
    path = folder / "spec_loop_log.jsonl"
    if not path.is_file():
        return []
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()]


def run_loop(chain: SimpleNamespace) -> tuple[int, list[dict], Path | None]:
    loop = chain.folder / "loop"
    before = set(loop.iterdir()) if loop.is_dir() else set()
    lines = len(log_of(chain.folder))
    code = command.main([*chain.argv, "--stage", "loop"], hooks=chain.hooks)
    new = sorted((set(loop.iterdir()) if loop.is_dir() else set()) - before)
    return code, log_of(chain.folder)[lines:], (new[0] if new else None)


def errors_of(lines: list[dict]) -> list[tuple[Any, Any]]:
    return [(e.get("class"), e.get("error")) for e in lines if "class" in e]


ABSENT = {
    "fraction_0": ({"c1": 0.25, "c2": 0.35, "c3": 0.0, "c4": 0.40}, "c4"),
    "not_given": ({"c1": 0.25, "c2": 0.35, "c4": 0.40}, "c4"),
    "two_in_turn": ({"c2": 0.60, "c3": 0.0, "c5": 0.40}, "c5"),
}


@pytest.mark.parametrize("form", sorted(ABSENT))
def test_a_component_absent_from_the_column_feed_is_never_the_heavy_key(form):
    feed, heavy = ABSENT[form]
    assert keys_with_feed("c2", {**feed, "c3": TRACE}) == ("c2", "c3")
    assert keys_with_feed("c2", feed) == ("c2", heavy), keys_of_signature()


def test_no_component_of_the_feed_above_the_product_is_the_stop_no_heavy_key():
    control = stop_of(lambda: keys_with_feed("c5", {"c4": 0.5, "c5": 0.5}))
    assert isinstance(control, stage.LoopStop) and control.code == "no_heavy_key"
    stop = stop_of(lambda: keys_with_feed("c2", {"c1": 0.40, "c2": 0.60, "c3": 0.0}))
    assert getattr(stop, "code", None) == "no_heavy_key", keys_of_signature()
    assert isinstance(stop, stage.LoopStop)


def test_the_stage_takes_the_heavy_key_among_the_components_of_the_column_feed(
    tmp_path,
):
    chain = neutral_chain(tmp_path, THREE, {"Alpha": 0.38, "Gamma": 0.62, "Beta": 0.0})
    code, lines, out = run_loop(chain)
    assert out is not None and (out / "start_pair.json").is_file(), (code, lines[-6:])
    start = json.loads((out / "start_pair.json").read_text(encoding="utf-8"))
    assert start["keys"][0] == "Alpha"
    assert start["keys"] == ["Alpha", "Gamma"]
    assert start["boiling_points_C"] == {"Alpha": 20.0, "Gamma": 120.0}
    assert start["alpha"] == pytest.approx(3.0)
    assert start["reflux_ratio"] == pytest.approx(0.75)
    assert ("alpha_from_boiling_points", 20.0, 120.0, 250.0) in chain.basis.calls
    assert start["z_light"] == pytest.approx(0.38)
    assert start["distillate_kgmole_h"] == pytest.approx(40.0)


@pytest.mark.parametrize("form", ["module", "package"])
def test_builder_try_s_is_the_pins_deadline_and_without_the_harness_harness_missing(
    monkeypatch, form
):
    asked = stand_in_harness(monkeypatch)
    assert stage.builder_try_s() == PIN_S
    assert asked == ["builder"]
    harness_missing(monkeypatch, form)
    try:
        got: Any = stage.builder_try_s()
    except Exception as error:  # noqa: BLE001 - the test looks at what was raised
        got = error
    assert type(got).__name__ == "HarnessMissing", got
    missing = getattr(stage, "HarnessMissing", None)
    assert isinstance(missing, type) and issubclass(missing, RuntimeError)
    assert isinstance(got, missing)
    assert asked == ["builder"]


def test_loop_deps_takes_a_builder_try_s_whose_default_is_none():
    fields = {f.name: f for f in dataclasses.fields(stage.LoopDeps)}
    assert "builder_try_s" in fields, sorted(fields)
    assert fields["builder_try_s"].default is None


def test_a_try_length_given_in_the_deps_is_the_free_rounds_try_s(
    stage_chain, monkeypatch
):
    chain = stage_chain
    asked = stand_in_harness(monkeypatch)
    seen = free_rounds_seen(monkeypatch)
    chain.hooks.loop.pop("builder_try_s", None)
    assert chain.hooks.loop.get("run_agent") is not None
    code, lines, out = run_loop(chain)
    assert seen == [PIN_S], (code, errors_of(lines))
    assert asked == ["builder"]
    chain.hooks.loop["builder_try_s"] = DEPS_S
    code, lines, out = run_loop(chain)
    assert seen == [PIN_S, DEPS_S], (code, errors_of(lines))
    assert asked == ["builder"]


def test_with_the_agents_on_and_no_harness_the_stage_stops_before_any_round(
    stage_chain, monkeypatch
):
    chain = stage_chain
    chain.hooks.loop.pop("builder_try_s", None)
    asked = stand_in_harness(monkeypatch)
    seen = free_rounds_seen(monkeypatch)
    run_agent = chain.hooks.loop.pop("run_agent")
    code, lines, out = run_loop(chain)
    assert seen == [0.0], (code, errors_of(lines))
    assert asked == []
    assert "HarnessMissing" not in [c for c, _ in errors_of(lines)]
    chain.hooks.loop["run_agent"] = run_agent
    harness_missing(monkeypatch)
    code, lines, out = run_loop(chain)
    assert seen == [0.0], f"a FreeRounds was made with try_s {seen[1:]}"
    assert code == command.EXIT["error"]
    assert "HarnessMissing" in [c for c, _ in errors_of(lines)], errors_of(lines)
    assert [e for e in lines if e.get("event") == "pass_test"] == []
    assert out is None or not (out / "rounds.jsonl").exists()
    assert asked == []


def test_agent_seam_passes_the_pins_try_length(tmp_path, monkeypatch):
    asked = stand_in_harness(monkeypatch)
    seam = command.agent_seam(command.RunFolder(tmp_path / "runs", "r1"), live=False)
    assert seam["run_agent"] is sys.modules[HARNESS].run_agent
    assert seam.get("builder_try_s") == PIN_S, sorted(seam)
    assert asked == ["builder"]
