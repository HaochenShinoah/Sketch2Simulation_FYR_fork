"""Stand-in tests of R35 and R39 (amendment 22, 22.8, item 9; task H9 of ``B-S1.md``).

**R35, the keys of the start pair.** ``stage.keys_of(component, boiling, feed_z)``: the
light key is the product component. The heavy key is the component that boils next above
it among the components present in the column's feed (``feed_z[c] > 0``, the column
feed's mole fractions as the stage reads them before the start pair), as
``start_rule.bottom_keys`` takes its keys. A component of the case that is absent from
the feed (fraction 0, or not given) is never the heavy key. When no component of the
feed boils above the product, the stop is ``no_heavy_key``, as before.

**R39, the free rounds' try length.** ``stage.builder_try_s()`` is the harness pin's
``deadline_s`` for ``builder``. When ``sketch2sim.optim.agents._harness`` cannot be
imported, it raises ``stage.HarnessMissing``, a ``RuntimeError``: it returns 0.0 in no
tree (the advising session's ruling of 2 Dec, about 23:59 UTC). ``LoopDeps.builder_try_s``
(default None), when given, is the try length. When it is None and the agents are on,
the stage asks ``builder_try_s()``. With the agents off, the try length is 0 and the
harness is not read. ``__main__.agent_seam`` passes the pin's value.

The tests follow B-S1's interface (``B-S1.md``, section H9, at ``cbd074b``) and come
before B-S1's code. On the code of ``cbd074b`` each test fails at its own assertion of
the new rule, after its controls pass. So a name that the code does not have yet is read
with ``getattr``, and today's ``keys_of(component, boiling)`` is called without
``feed_z``: no test fails at a ``TypeError`` or an ``AttributeError``.

Stand-ins only: made-up components with neutral names and made-up boiling points; a
stand-in harness put in ``sys.modules``; the stage on the stand-ins of
``test_spec_loop_stage.py`` and ``test_spec_loop_general_case.py``, imported and not
edited. No test needs the real harness pin, so none skips. No HYSYS, no model call.
"""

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
"""The stage test's chain as a fixture of this module: stages ``fork`` and ``d0`` run on
its stand-ins, and its loop stand-ins hold a stand-in ``run_agent`` (the agents on)."""

# -- R35: made-up components and boiling points (C) ----------------------------------------

TB_C = {"c1": 10.0, "c2": 40.0, "c3": 60.0, "c4": 90.0, "c5": 130.0}
TRACE = 1e-6  # made up: a fraction that is small, and present all the same


def keys_with_feed(component: str, feed_z: dict[str, float]) -> tuple[str, str]:
    """``stage.keys_of`` as R35's interface calls it, ``keys_of(component, boiling,
    feed_z)``. Today's ``keys_of(component, boiling)`` takes no ``feed_z``: it is then
    called without it, so that the test fails at its own assertion of the rule."""
    if "feed_z" in inspect.signature(stage.keys_of).parameters:
        return stage.keys_of(component, TB_C, feed_z)
    return stage.keys_of(component, TB_C)


def keys_of_signature() -> str:
    """For the assertion messages: the signature of the ``keys_of`` under test."""
    return f"keys_of{inspect.signature(stage.keys_of)}"


def stop_of(call: Callable[[], Any]) -> stage.LoopStop | None:
    """The ``LoopStop`` that ``call`` raises, or None when it raises none."""
    try:
        call()
    except stage.LoopStop as stop:
        return stop
    return None


# -- R39: the stand-in harness and what the stage gives FreeRounds -------------------------

AGENTS = "sketch2sim.optim.agents"
HARNESS = "sketch2sim.optim.agents._harness"
PIN_S = 123.0  # made up: the stand-in pin's deadline_s for builder
DEPS_S = 45.0  # made up: a try length given in the deps


def stand_in_harness(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """B-S2's harness as a stand-in module in ``sys.modules``, as
    ``test_spec_loop_command.py`` puts it there. Its pin gives ``deadline_s`` 123.0 to
    any agent. Returns the agents whose pin entry is asked, in turn."""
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
    """The harness cannot be imported, on any tree: its module (``"module"``, the form of
    B-S1's interface), its package (``"package"``) or both are None in ``sys.modules``,
    and an import of a name set to None raises ``ImportError``."""
    if form == "package":
        monkeypatch.delitem(sys.modules, HARNESS, raising=False)
    else:
        monkeypatch.setitem(sys.modules, HARNESS, None)
    if form != "module":
        monkeypatch.setitem(sys.modules, AGENTS, None)


def free_rounds_seen(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    """The ``try_s`` that the stage gives each ``free_rounds.FreeRounds`` it makes, seen
    by wrapping the class in the stage's module."""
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
    """One run of stage ``loop`` on a chain: its exit, its own lines of the run folder's
    log, and its own loop folder (None when it made none)."""
    loop = chain.folder / "loop"
    before = set(loop.iterdir()) if loop.is_dir() else set()
    lines = len(log_of(chain.folder))
    code = command.main([*chain.argv, "--stage", "loop"], hooks=chain.hooks)
    new = sorted((set(loop.iterdir()) if loop.is_dir() else set()) - before)
    return code, log_of(chain.folder)[lines:], (new[0] if new else None)


def errors_of(lines: list[dict]) -> list[tuple[Any, Any]]:
    """The class and the text of each error that a run's log lines name."""
    return [(e.get("class"), e.get("error")) for e in lines if "class" in e]


# -- the tests: R35 ------------------------------------------------------------------------

ABSENT = {
    # c3 boils next above the product c2 (60 C against 40 C). Each feed leaves c3 out,
    # so the heavy key is the next component above c2 that the feed holds.
    "fraction_0": ({"c1": 0.25, "c2": 0.35, "c3": 0.0, "c4": 0.40}, "c4"),
    "not_given": ({"c1": 0.25, "c2": 0.35, "c4": 0.40}, "c4"),
    "two_in_turn": ({"c2": 0.60, "c3": 0.0, "c5": 0.40}, "c5"),  # nor c4, not given
}


@pytest.mark.parametrize("form", sorted(ABSENT))
def test_a_component_absent_from_the_column_feed_is_never_the_heavy_key(form):
    """Rule (R35): the heavy key is the component that boils next above the product among
    the components present in the column's feed. A component absent from it (fraction 0,
    or not given) is passed over for the next heavier one present. The control: the same
    component present at a trace (1e-6) is the heavy key, with no threshold."""
    feed, heavy = ABSENT[form]
    # control: c3 at a trace is present, and it boils next above c2
    assert keys_with_feed("c2", {**feed, "c3": TRACE}) == ("c2", "c3")
    # c3 absent: by hand, the next component above c2's 40 C that the feed holds is c4
    # (90 C), or c5 (130 C) when c4 is not in the feed either
    assert keys_with_feed("c2", feed) == ("c2", heavy), keys_of_signature()


def test_no_component_of_the_feed_above_the_product_is_the_stop_no_heavy_key():
    """Rule (R35): when no component of the column's feed boils above the product, the
    start pair has no heavy key: the named stop ``no_heavy_key``, a ``LoopStop``, as
    before. Components of the case that boil above it but are absent from the feed do not
    count. The control: c5, the case's highest boiling component, as the product."""
    control = stop_of(lambda: keys_with_feed("c5", {"c4": 0.5, "c5": 0.5}))
    assert isinstance(control, stage.LoopStop) and control.code == "no_heavy_key"
    # c3, c4 and c5 boil above c2 (60, 90 and 130 C against 40 C), and the feed holds
    # none of them: c3 at 0, c4 and c5 not given
    stop = stop_of(lambda: keys_with_feed("c2", {"c1": 0.40, "c2": 0.60, "c3": 0.0}))
    assert getattr(stop, "code", None) == "no_heavy_key", keys_of_signature()
    assert isinstance(stop, stage.LoopStop)


def test_the_stage_takes_the_heavy_key_among_the_components_of_the_column_feed(
    tmp_path,
):
    """Rule (R35, in the stage): ``feed_z`` is the column feed's mole fractions as the
    stage reads them before the start pair. H8's neutral case with three components:
    Alpha (20 C) is the product, Beta (70 C) and Gamma (120 C) boil above it. The feed
    holds no Beta (fraction 0), so the heavy key is Gamma, not Beta, which boils next
    above Alpha among the case's components. The rest of the start pair follows."""
    chain = neutral_chain(tmp_path, THREE, {"Alpha": 0.38, "Gamma": 0.62, "Beta": 0.0})
    code, lines, out = run_loop(chain)
    # control: the stage reached the start pair, with the product as the light key
    assert out is not None and (out / "start_pair.json").is_file(), (code, lines[-6:])
    start = json.loads((out / "start_pair.json").read_text(encoding="utf-8"))
    assert start["keys"][0] == "Alpha"
    assert start["keys"] == ["Alpha", "Gamma"]
    assert start["boiling_points_C"] == {"Alpha": 20.0, "Gamma": 120.0}
    # by hand, with H8's stand-in case_basis: alpha = 1 + (120 - 20) / 50 = 3, and
    # R = 1.5 / (3 - 1) = 0.75 (with Beta it would be alpha = 2 and R = 1.5)
    assert start["alpha"] == pytest.approx(3.0)
    assert start["reflux_ratio"] == pytest.approx(0.75)
    assert ("alpha_from_boiling_points", 20.0, 120.0, 250.0) in chain.basis.calls
    # D = F z / x_D = 100 * 0.38 / 0.95 = 40 kgmole/h, with z Alpha's fraction
    assert start["z_light"] == pytest.approx(0.38)
    assert start["distillate_kgmole_h"] == pytest.approx(40.0)


# -- the tests: R39 ------------------------------------------------------------------------


@pytest.mark.parametrize("form", ["module", "package"])
def test_builder_try_s_is_the_pins_deadline_and_without_the_harness_harness_missing(
    monkeypatch, form
):
    """Rule (R39): ``builder_try_s()`` is the harness pin's ``deadline_s`` for
    ``builder`` (the control, with the stand-in harness: 123.0). When the harness cannot
    be imported (its module, or its package, None in ``sys.modules``), it raises
    ``stage.HarnessMissing``, a ``RuntimeError``, and does not return 0.0."""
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
    """Rule (R39): ``LoopDeps`` has the field ``builder_try_s`` (``float | None``), None
    unless the deps give it."""
    fields = {f.name: f for f in dataclasses.fields(stage.LoopDeps)}
    assert "builder_try_s" in fields, sorted(fields)
    assert fields["builder_try_s"].default is None


def test_a_try_length_given_in_the_deps_is_the_free_rounds_try_s(
    stage_chain, monkeypatch
):
    """Rule (R39): ``LoopDeps.builder_try_s``, when given, is the free rounds' try length,
    and the pin is not read. The control (B-S1's third test of R39): with the agents on
    and none given, the stage asks ``builder_try_s()``, and ``FreeRounds`` gets the
    pin's 123.0. Each value reaches the stage as the command passes the stage test's
    stand-ins, through ``hooks.loop``."""
    chain = stage_chain
    asked = stand_in_harness(monkeypatch)
    seen = free_rounds_seen(monkeypatch)
    chain.hooks.loop.pop("builder_try_s", None)  # none given, whatever the chain gives
    assert chain.hooks.loop.get("run_agent") is not None  # the agents on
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
    """Rule (R39, as ruled: it returns 0.0 in no tree): with the agents on, no try length
    in the deps and the harness missing, the stage gives ``FreeRounds`` no try length of
    0. It stops on ``HarnessMissing`` before any round, at the command's error exit. The
    control: with the agents off, the try length is 0 and the pin is not read."""
    chain = stage_chain
    chain.hooks.loop.pop("builder_try_s", None)
    asked = stand_in_harness(monkeypatch)
    seen = free_rounds_seen(monkeypatch)
    run_agent = chain.hooks.loop.pop("run_agent")  # the agents off
    code, lines, out = run_loop(chain)
    assert seen == [0.0], (code, errors_of(lines))
    assert asked == []
    assert "HarnessMissing" not in [c for c, _ in errors_of(lines)]
    # the agents on, and the harness missing
    chain.hooks.loop["run_agent"] = run_agent
    harness_missing(monkeypatch)
    code, lines, out = run_loop(chain)
    assert seen == [0.0], f"a FreeRounds was made with try_s {seen[1:]}"
    assert code == command.EXIT["error"]
    assert "HarnessMissing" in [c for c, _ in errors_of(lines)], errors_of(lines)
    # before any round: no pass test and no rounds.jsonl in this run
    assert [e for e in lines if e.get("event") == "pass_test"] == []
    assert out is None or not (out / "rounds.jsonl").exists()
    assert asked == []


def test_agent_seam_passes_the_pins_try_length(tmp_path, monkeypatch):
    """Rule (R39): with ``--agents on``, ``__main__.agent_seam`` passes the pin's value,
    as the deps' ``builder_try_s``: the stand-in pin's 123.0. The control: the seam's
    ``run_agent`` is the harness's."""
    asked = stand_in_harness(monkeypatch)
    seam = command.agent_seam(command.RunFolder(tmp_path / "runs", "r1"), live=False)
    assert seam["run_agent"] is sys.modules[HARNESS].run_agent
    assert seam.get("builder_try_s") == PIN_S, sorted(seam)
    assert asked == ["builder"]
