"""Stand-in tests of part ``column_final``'s distillate retake (amendment 214, part A;
Haochen's word "Both A and B", relayed by the advising session on 7 December 2026):
T2 to T4 of the order. T1, the golden tests of the calls of today, stand in
``test_spec_loop_column_goals_again.py`` and stay unchanged.

The retake (``stage.column_retake``): where the rule's first call of part
``column_final`` ends with ``purity_ramp_stopped`` and every gate holds, one second call
of the rule, half ``both`` without a reset, in which the distillate rate's start goal
alone is new, D = (F z - V y_V) / x_D (``stage.RETAKE_RULE``); else the first call's
record, with the event ``column_retake_skipped`` and its reason where a gate after the
first or a guard fails.

Every test runs on the long-order stand-in chain of ``test_spec_loop_long_order.py``
(the stage tests' answer sheet, a development case). Its first call of part
``column_final`` stops on the ramp by a made-up record, with no write, so that the
column stands converged on the start pair as part ``column_start`` left it. The reads
that a test makes up are made from the stand-in's own reads at run time (a factor, a
fraction set to 0, the slot's own bound); no number, name or species of the case is
written here. No HYSYS, no model call."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from sketch2sim.optim.spec_loop import __main__ as command
from sketch2sim.optim.spec_loop import column_step, d0_driver, free_rounds, stage
from sketch2sim.optim.spec_loop.templates import slot as template_slot

from . import test_spec_loop_stage as stage_tests
from .standin_fork_build import no_real_hysys  # noqa: F401 - the autouse guard
from .test_spec_loop_column_goals_again import RETAKE_EVENTS, _recorded
from .test_spec_loop_long_order import (  # noqa: F401
    _before_the_cure,
    _final_fails,
    _own_goals,
    _start_in_rcy1,
    _steps,
    long_chain,
    stage_chain,
)
from .test_spec_loop_long_order import _run as long_run

MADE_UP_STOP = "made up: the ramp of the purity goal stopped"
FEED_CHANGE = 0.8
"""Made up: the factor on the column feed's flow that the retake reads, against the
stand-in's (the feed has changed since part ``column_start``)."""
RETAKE_CALL = ("column_final", "both", False)
"""The retake's call of the column step: part, half, reset."""


def _ramp_stops(monkeypatch, folder: Path, times: int = 1) -> dict[str, Any]:
    """Made up: the first ``times`` calls of the column step in part ``column_final``
    stop as ``purity_ramp_stopped`` without a write, so that the column stands as it
    stood. The state returned counts them and keeps the bytes of ``start_pair.json`` as
    they stood at the first."""
    real = column_step.run
    state: dict[str, Any] = {"stopped": 0, "start_pair": None}

    def run(*args, **kwargs):
        if kwargs.get("part") == "column_final" and state["stopped"] < times:
            if state["start_pair"] is None:
                path = next((folder / "loop").glob("*/start_pair.json"))
                state["start_pair"] = path.read_bytes()
            state["stopped"] += 1
            return {
                "result": {},
                "ok": False,
                "error": {
                    "class": "stop",
                    "code": column_step.RAMP_STOPPED,
                    "problems": [MADE_UP_STOP],
                },
            }
        return real(*args, **kwargs)

    monkeypatch.setattr(column_step, "run", run)
    return state


def _feed_reads(monkeypatch, made_up=None) -> list[tuple[str, Any]]:
    """Each read of ``stage.read_feed``: the stream and what the stage got. The column
    feed is the first stream read (part ``column_start``'s); ``made_up``, where given,
    makes each later read of it (the retake's) from the stand-in's, and may raise."""
    real = stage.read_feed
    reads: list[tuple[str, Any]] = []

    def read(lookup, stream, component, order):
        got = real(lookup, stream, component, order)
        if made_up is not None and reads and stream == reads[0][0]:
            got = made_up(got)
        reads.append((stream, got))
        return got

    monkeypatch.setattr(stage, "read_feed", read)
    return reads


def _no_vapour(monkeypatch, state: dict[str, Any]) -> None:
    """Made up: the retake finds no vapour product of the column (the first read of the
    column's top products after the first stop, the retake's); the stage's other reads
    of them keep it."""
    real = stage.top_products_of

    def top(build, column):
        got = real(build, column)
        if state["stopped"] and not state.get("vapour_dropped"):
            state["vapour_dropped"] = True
            return {k: v for k, v in got.items() if k != "overhead_vapour"}
        return got

    monkeypatch.setattr(stage, "top_products_of", top)


def _starts(monkeypatch) -> list[dict[str, Any]]:
    """The record that each part's fixed action returned (the engine's ``start`` entry):
    its step, number, origin and error code."""
    seen: list[dict[str, Any]] = []
    real = free_rounds.FreeRounds.remember

    def remember(self, action, by, passed, answer=None):
        last = self.last
        if action == "start" and isinstance(last, dict) and "n" in last:
            error = last.get("error")
            seen.append(
                {
                    "step": last.get("step"),
                    "n": last["n"],
                    "by": last.get("by"),
                    "code": error.get("code") if isinstance(error, dict) else None,
                }
            )
        return real(self, action, by, passed, answer)

    monkeypatch.setattr(free_rounds.FreeRounds, "remember", remember)
    return seen


def _x_d(folder: Path) -> float:
    """The sheet's purity, as part ``column_start`` wrote it in ``start_pair.json``."""
    path = next((folder / "loop").glob("*/start_pair.json"))
    return json.loads(path.read_text(encoding="utf-8"))["x_distillate"]


def _events(log: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [e for e in log if e.get("event") in RETAKE_EVENTS]


def _first_stop(out: Path) -> dict[str, Any]:
    """The step record of the made-up first stop."""
    (first,) = [
        s
        for s in _steps(out)
        if s["step"] == "column" and MADE_UP_STOP in str(s.get("error"))
    ][:1]
    return first


def _fixed_menu(chain) -> None:
    chain.argv = [*chain.argv, "--free-rounds", "off"]


# -- T2 and T4: the retake ---------------------------------------------------------------


@pytest.mark.parametrize("vapour", [True, False], ids=["with_vapour", "without_vapour"])
def test_t2_a_first_call_that_stops_on_the_ramp_is_taken_again_on_a_new_distillate_rate(
    long_chain,  # noqa: F811 - the long order tests' fixture
    monkeypatch,
    vapour,
):
    """T2 and T4: the first call of part ``column_final`` stops on the ramp (made up)
    and the column feed that the retake reads has changed (made up: its flow times
    :data:`FEED_CHANGE`). One second call of the rule follows: half ``both``, no reset,
    the first call's parameters with the distillate rate's start goal alone new, by
    D = (F z - V y_V) / x_D on the reads that the stage got (V and y_V the stand-in's
    vapour product's; without one, made up, V y_V is 0). Its record is the part's
    result, and the part passes. ``start_pair_retake.json`` holds the reads, the old
    goals and the new, and the refs; ``start_pair.json`` stays as it stood; the D goal's
    write in part ``column_final`` names the retake. The cure's switch and ramp in part
    ``reaction_closed`` follow as before (``_before_the_cure``)."""
    state = _ramp_stops(monkeypatch, long_chain.folder)
    if not vapour:
        _no_vapour(monkeypatch, state)
    reads = _feed_reads(
        monkeypatch, made_up=lambda got: (got[0] * FEED_CHANGE, got[1], got[2])
    )
    calls = _recorded(monkeypatch)
    starts = _starts(monkeypatch)
    code, out = long_run(long_chain)
    log = stage_tests._log(long_chain.folder)
    assert code == command.EXIT["ok"], log[-8:]
    assert [(c["part"], c["half"], c["reset"]) for c in calls] == [
        ("column_start", "start", True),
        ("column_final", "final", False),
        RETAKE_CALL,
        ("reaction_closed", "start", False),
        ("reaction_closed", "final", False),
    ]
    start, first, again = (c["params"] for c in calls[:3])
    assert first == start
    # the retake's reads, as the stage got them: the column feed's (made up) and the
    # vapour product's (the stand-in's), each read once by the retake
    entry = json.loads((out / stage.RETAKE_FILE).read_text(encoding="utf-8"))
    feed = reads[0][0]
    [(flow, z, _)] = [got for stream, got in reads[1:] if stream == feed]
    if vapour:
        assert entry["vapour"] is not None
        [(v, y_v, _)] = [got for stream, got in reads if stream == entry["vapour"]]
        assert v > 0.0 and y_v > 0.0
    else:
        assert entry["vapour"] is None
        v, y_v = 0.0, 0.0
    d_new = (flow * z - v * y_v) / _x_d(long_chain.folder)
    goals = again["start_goals"]
    assert goals["distillate_rate"] == pytest.approx(d_new, rel=1e-12)
    assert goals["distillate_rate"] != first["start_goals"]["distillate_rate"]
    # the reflux ratio's goal, the condenser temperature, the cap and both pairs are
    # the first call's
    assert goals["reflux_ratio"] == first["start_goals"]["reflux_ratio"]
    assert {k: x for k, x in again.items() if k != "start_goals"} == {
        k: x for k, x in first.items() if k != "start_goals"
    }
    # the record beside the start pair's, which stays as part column_start wrote it
    assert entry["part"] == "column_final"
    assert entry["first_error"] == column_step.RAMP_STOPPED
    assert (entry["F_kgmole_h"], entry["z"]) == (flow, z)
    assert (entry["V_kgmole_h"], entry["y_V"]) == (v, y_v)
    assert entry["D_new"] == goals["distillate_rate"]
    assert entry["old_goals"] == first["start_goals"]
    assert entry["new_goals"] == goals
    assert entry["refs"]["distillate_rate"] == stage.RETAKE_REF
    assert (out / "start_pair.json").read_bytes() == state["start_pair"]
    assert sorted(p.name for p in out.glob("start_pair*.json")) == [
        "start_pair.json",
        stage.RETAKE_FILE,
    ]
    assert [e["event"] for e in _events(log)] == ["column_retake"]
    # the D goal's write in part column_final names the retake; the reflux ratio's
    # names the rule that part column_start's named
    lines = stage_tests._jsonl(out / "write_log.jsonl")

    def goal_writes(part: str, role: str) -> list[tuple[Any, str, str]]:
        return [
            (x["value"], x["ref"], x["source"])
            for x in lines
            if x["part"] == part and str(x.get("slot", "")).endswith(f":start_{role}")
        ]

    assert goal_writes("column_final", "distillate_rate") == [
        (goals["distillate_rate"], stage.RETAKE_REF, "rule")
    ]
    [(_, reflux_ref, _)] = goal_writes("column_start", "reflux_ratio")
    assert goal_writes("column_final", "reflux_ratio") == [
        (goals["reflux_ratio"], reflux_ref, "rule")
    ]
    # the part's result is the retake's record; the steps before the cure are part
    # column_start's call, the first stop and the retake (T4)
    columns = [s for s in _steps(out) if s["step"] == "column"]
    before = _before_the_cure(columns)
    assert [(s["by"], s["params"].get("half")) for s in before] == [
        ("rule", None),
        ("rule", "final"),
        ("rule", "both"),
    ]
    retake = before[2]
    assert retake["ok"] is True
    assert {"step": "column", "n": retake["n"], "by": "rule", "code": None} in starts


# -- T3: each gate and each guard ----------------------------------------------------------


def _skipped(ran, out: Path, calls, starts, reason: str) -> dict[str, Any]:
    """The checks of a skip: no second call in the first call's part action, one event
    ``column_retake_skipped`` with its reason, part and round (the first call's), no
    ``column_retake`` event and no record of a retake; the part's result is the first
    call's record."""
    log = stage_tests._log(ran.folder)
    assert RETAKE_CALL not in [(c["part"], c["half"], c["reset"]) for c in calls]
    events = _events(log)
    assert [e["event"] for e in events] == ["column_retake_skipped"], log[-8:]
    [event] = events
    first = _first_stop(out)
    assert (event["part"], event["round"], event["reason"]) == (
        "column_final",
        first["round"],
        reason,
    )
    assert event["why"] == stage.RETAKE_SKIPS[reason]
    assert not list(out.glob("start_pair_retake*.json"))
    assert {
        "step": "column",
        "n": first["n"],
        "by": "rule",
        "code": column_step.RAMP_STOPPED,
    } in starts
    return event


def _read_failure(got):
    raise RuntimeError("made up: the read failed")


GUARDS = {
    # made up from the stand-in's read (F, z, the fractions) and the sheet's purity
    "read_unknown": lambda got, x_d, hi: (None, got[1], got[2]),
    "read_failed": lambda got, x_d, hi: _read_failure(got),
    # every component but the light key reads 0: nothing boils above it
    "no_heavy_key_left": lambda got, x_d, hi: (
        got[0],
        got[1],
        {c: (x if x == got[1] else 0.0) for c, x in got[2].items()},
    ),
    # the light key at the sheet's purity: D = F - V y_V / x_D leaves no bottoms where
    # y_V is under x_D
    "no_bottoms": lambda got, x_d, hi: (got[0], x_d, got[2]),
    # a flow that puts D at about twice the slot's upper bound
    "outside_slot_range": lambda got, x_d, hi: (
        2.0 * hi * x_d / got[1],
        got[1],
        got[2],
    ),
}


@pytest.mark.parametrize("reason", sorted(GUARDS))
def test_t3_a_guard_skips_the_retake_with_its_reason(
    long_chain,  # noqa: F811 - the long order tests' fixture
    monkeypatch,
    reason,
):
    """T3, the guards (A4): the first call stops on the ramp (made up) and the column
    feed that the retake reads (made up from the stand-in's) fails one guard: a read
    unknown; a read that raises; no heavy key left for a bottoms; no bottoms; D outside
    the range of the slot ``start_distillate_rate``. No second call; the skip with its
    reason; the part's result is the first call's record. The fixed menu's reset and
    run then passes the part as before."""
    _fixed_menu(long_chain)
    _ramp_stops(monkeypatch, long_chain.folder)
    hi = template_slot(
        "distillation", column_step.GOAL_SLOTS["start"]["distillate_rate"]
    ).hi
    _feed_reads(
        monkeypatch,
        made_up=lambda got: GUARDS[reason](got, _x_d(long_chain.folder), hi),
    )
    calls = _recorded(monkeypatch)
    starts = _starts(monkeypatch)
    code, out = long_run(long_chain)
    event = _skipped(long_chain, out, calls, starts, reason)
    assert code == command.EXIT["ok"]
    if reason == "read_failed":
        assert "made up: the read failed" in event["error"]
    if reason in ("no_heavy_key_left", "no_bottoms", "outside_slot_range"):
        assert event["z_heavier"] >= 0.0 and "D_new" in event


def test_t3_a_distillate_rate_equal_to_the_goal_that_stands_skips_the_retake(
    long_chain,  # noqa: F811 - the long order tests' fixture
    monkeypatch,
):
    """T3, the last guard: where the column feed reads as part ``column_start`` read
    it and the column has no vapour product (made up), D = F z / x_D is the goal that
    stands: the skip ``same_goal``, no second call."""
    _fixed_menu(long_chain)
    state = _ramp_stops(monkeypatch, long_chain.folder)
    _no_vapour(monkeypatch, state)
    calls = _recorded(monkeypatch)
    starts = _starts(monkeypatch)
    code, out = long_run(long_chain)
    event = _skipped(long_chain, out, calls, starts, "same_goal")
    assert code == command.EXIT["ok"]
    assert event["V_kgmole_h"] == 0.0


def test_t3_a_first_call_that_ends_otherwise_makes_no_retake_and_no_event(
    long_chain,  # noqa: F811 - the long order tests' fixture
    monkeypatch,
):
    """T3, gate (a): a first call that stops by another name (made up) is the part's
    result as before, with no retake and no event of one."""
    _fixed_menu(long_chain)
    failed = _final_fails(monkeypatch, 1)
    calls = _recorded(monkeypatch)
    code, out = long_run(long_chain)
    log = stage_tests._log(long_chain.folder)
    assert code == command.EXIT["ok"], log[-8:]
    assert failed == ["column_final"]
    assert RETAKE_CALL not in [(c["part"], c["half"], c["reset"]) for c in calls]
    assert _events(log) == []
    assert not list(out.glob("start_pair_retake*.json"))


def test_t3_a_column_that_does_not_read_converged_skips_the_retake(
    long_chain,  # noqa: F811 - the long order tests' fixture
    monkeypatch,
):
    """T3, gate (b): after the first stop the column reads unconverged (made up: at the
    retake's read only): the skip ``column_not_converged``."""
    _fixed_menu(long_chain)
    state = _ramp_stops(monkeypatch, long_chain.folder)
    real = column_step.column_state

    def unconverged_once(lookup, case, *, purity=None):
        got = real(lookup, case, purity=purity)
        if state["stopped"] and not state.get("read_unconverged"):
            state["read_unconverged"] = True
            return {**got, "converged": False}
        return got

    monkeypatch.setattr(column_step, "column_state", unconverged_once)
    calls = _recorded(monkeypatch)
    starts = _starts(monkeypatch)
    code, out = long_run(long_chain)
    _skipped(long_chain, out, calls, starts, "column_not_converged")
    assert code == command.EXIT["ok"]


def test_t3_a_builders_start_call_that_stands_skips_the_retake(
    long_chain,  # noqa: F811 - the long order tests' fixture
    monkeypatch,
):
    """T3, gate (c): the start half's last call is the builder's (in part
    ``recycle:RCY-1``, on start goals of its own; the setup of
    ``test_the_rules_both_runs_on_its_own_parameters_after_a_builders_start_half``), so
    part ``column_final``'s first call runs on the builder's parameters; where it stops
    on the ramp (made up), the skip ``not_the_rules_start``."""
    builder: list = []
    harness = stage_tests.Harness(free=_start_in_rcy1(long_chain, builder, _own_goals))
    long_chain.hooks.loop = {**long_chain.hooks.loop, "run_agent": harness}
    _ramp_stops(monkeypatch, long_chain.folder)
    calls = _recorded(monkeypatch)
    starts = _starts(monkeypatch)
    _, out = long_run(long_chain)
    _skipped(long_chain, out, calls, starts, "not_the_rules_start")
    first = _first_stop(out)
    mine = [s for s in _steps(out) if s["by"] == "builder" and s["step"] == "column"]
    own = {k: v for k, v in mine[0]["params"].items() if k != "half"}
    assert first["params"] == {**own, "half": "final"}


def test_t3_a_second_stop_before_a_reset_makes_no_second_retake(
    long_chain,  # noqa: F811 - the long order tests' fixture
    monkeypatch,
):
    """T3, gate (d): the retake's own call stops too (made up), and the part ends on
    its record, with no third call; the fixed menu's reset and run (made up: a reset
    that the rounds do not count, so that no reset stands between) runs the part's
    action again, whose first call stops (made up): the skip
    ``retaken_since_reset``."""
    _fixed_menu(long_chain)
    _ramp_stops(monkeypatch, long_chain.folder, times=3)
    real = free_rounds.FreeRounds.reset

    def uncounted(self, name, *, why=None):
        real(self, name, why=why)
        self.resets -= 1

    monkeypatch.setattr(free_rounds.FreeRounds, "reset", uncounted)
    calls = _recorded(monkeypatch)
    starts = _starts(monkeypatch)
    _, out = long_run(long_chain)
    log = stage_tests._log(long_chain.folder)
    finals = [(c["half"], c["reset"]) for c in calls if c["part"] == "column_final"]
    assert finals[:3] == [("final", False), ("both", False), ("final", False)]
    events = _events(log)
    assert [e["event"] for e in events[:2]] == [
        "column_retake",
        "column_retake_skipped",
    ]
    assert events[1]["reason"] == "retaken_since_reset"
    assert events[1]["round"] == 1
    assert len(list(out.glob("start_pair_retake*.json"))) == 1
    # round 0's action ended on the retake's record, which stopped as well
    columns = [s for s in _steps(out) if s["step"] == "column"]
    stops = [s for s in columns if MADE_UP_STOP in str(s.get("error"))]
    assert [s["params"].get("half") for s in stops] == ["final", "both", "final"]
    assert {
        "step": "column",
        "n": stops[1]["n"],
        "by": "rule",
        "code": column_step.RAMP_STOPPED,
    } in starts


def test_t3_a_product_at_the_bottom_skips_the_retake(
    long_chain,  # noqa: F811 - the long order tests' fixture
    monkeypatch,
):
    """T3, gate (e): from part ``column_final`` on the product's role reads as a bottom
    role (made up: the stand-in's product leaves at the top, and the bottom tests'
    neutral case takes the short order, which has no part ``column_final``): the skip
    ``bottom_product``."""
    _fixed_menu(long_chain)
    state = _ramp_stops(monkeypatch, long_chain.folder)
    roles = (*stage.BOTTOM_PRODUCT_ROLES, *d0_driver.TOP_PRODUCT_ROLES)
    real = column_step.run

    def run(*args, **kwargs):
        if kwargs.get("part") == "column_final" and not state["stopped"]:
            monkeypatch.setattr(stage, "BOTTOM_PRODUCT_ROLES", roles)
        return real(*args, **kwargs)

    monkeypatch.setattr(column_step, "run", run)
    calls = _recorded(monkeypatch)
    starts = _starts(monkeypatch)
    code, out = long_run(long_chain)
    _skipped(long_chain, out, calls, starts, "bottom_product")
    assert code == command.EXIT["ok"]


def test_t3_a_part_with_too_little_time_left_skips_the_retake(
    long_chain,  # noqa: F811 - the long order tests' fixture
    monkeypatch,
):
    """T3, gate (f): one call of both halves without a reset needs more than the time
    left (made up: its deadlines, which no other place of the stage counts): the skip
    ``no_time``, with the time left and the call's seconds."""
    _fixed_menu(long_chain)
    _ramp_stops(monkeypatch, long_chain.folder)
    real = stage.column_call_s

    def call_s(half, write_s, *, reset=True):
        if (half, reset) == ("both", False):
            return float("inf")
        return real(half, write_s, reset=reset)

    monkeypatch.setattr(stage, "column_call_s", call_s)
    calls = _recorded(monkeypatch)
    starts = _starts(monkeypatch)
    code, out = long_run(long_chain)
    event = _skipped(long_chain, out, calls, starts, "no_time")
    assert code == command.EXIT["ok"]
    assert event["call_s"] == float("inf") and event["time_left_s"] > 0.0
