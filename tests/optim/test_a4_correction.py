"""Stream A-S3: the ``e4_chooser`` hook that agent A2 needs, and (later steps) agent A4.

Stand-ins only: no test starts HYSYS (``fake_hysys.no_real_hysys``) and no test makes a
live model call. The search here is the analytic stand-in of the four-phase tests, with
three made-up candidates on [0, 1]; no number of a case is used.
"""

from __future__ import annotations

import json
from dataclasses import replace
from types import SimpleNamespace

import pytest

from sketch2sim.optim import monitor
from sketch2sim.optim.agents import a4_correction as a4
from sketch2sim.optim.engine import loop
from sketch2sim.optim.engine.config import ConfigError, E4Fields, default_e4
from sketch2sim.optim.engine.harness.standin import StandInEvaluator
from sketch2sim.optim.engine.record import SearchRecord
from sketch2sim.optim.engine.screening import ScreeningResult
from sketch2sim.optim.engine.space import Candidate
from sketch2sim.optim.evaluator import EvaluatorStop
from sketch2sim.optim.hysys import SessionError

from .a_s3_helpers import (
    VARIABLES,
    Clock,
    FakeEvaluator,
    FakeSession,
    ScriptedDecider,
    decision,
    request,
    row,
    spending,
)
from .fake_hysys import no_real_hysys  # noqa: F401 (autouse guard: no real HYSYS)
from .test_engine_backbone import _Problem
from .test_engine_four_phase import SETTINGS, bytes_in, dispatch, scripted, untouched

# -- the e4_chooser hook (brief step 1) ------------------------------------------------------

HOOK_VARIABLES = ("x", "y", "z")
HOOK_SETTINGS = replace(SETTINGS, solve_budget=40, hv_window=1, hv_plateau_pct=1e8)
CHOSEN = E4Fields(("x", "y"), {}, "llm", {"kept": "A2: the fake chooser of this test"})
LATER = (
    "init",
    "backbone",
    "densify",
)  # the origins after E4, where a dropped candidate is held


def _port() -> StandInEvaluator:
    """Three candidates on [0, 1], each starting at 0.5; three smooth objectives."""
    problem = _Problem(
        candidates=tuple(Candidate(v, 0.0, 1.0, 0.5) for v in HOOK_VARIABLES),
        values=lambda x: (
            2 + x[0] + 0.1 * x[1],
            (x[0] - 0.55) ** 2 + 1 + 0.05 * x[2],
            3 - x[0],
        ),
    )
    return StandInEvaluator(problem, solve_budget=HOOK_SETTINGS.solve_budget)


def _proposals(monkeypatch):
    """Scripted densify proposals (no acquisition model), the same in every run."""
    return scripted(
        monkeypatch,
        lambda i, search: search.space.x_from_unit(
            [0.31 + 0.01 * i] * len(search.space.kept)
        ),
    )


class _Chooser:
    """A fake A2: it records each call and returns the fields it was given."""

    def __init__(self, fields):
        self.fields, self.calls = fields, []

    def __call__(self, result, spec):
        self.calls.append((result, spec))
        if isinstance(self.fields, BaseException):
            raise self.fields
        return self.fields


class _PowerCut(RuntimeError):
    """The process stops after E4 was stored (the launcher's wall deadline, say)."""


def _search_json(folder):
    return json.loads((folder / "search.json").read_text(encoding="utf-8"))


def _folder(tmp_path, name):
    folder = tmp_path / name
    folder.mkdir()
    return folder


def test_the_chooser_decides_e4_once_with_the_morris_result_and_is_stored(
    monkeypatch, tmp_path
):
    port, chooser = _port(), _Chooser(CHOSEN)
    _proposals(monkeypatch)
    result = dispatch(
        port,
        SearchRecord(tmp_path),
        HOOK_SETTINGS,
        clock=lambda: 0.0,
        e4_chooser=chooser,
    )
    assert result.entered and result.stop_rule in (loop.STOP_PLATEAU, loop.STOP_BUDGET)
    assert len(chooser.calls) == 1
    screening, spec = chooser.calls[0]
    assert isinstance(screening, ScreeningResult) and spec is port.spec
    assert (
        screening.variables == HOOK_VARIABLES and screening.r == HOOK_SETTINGS.morris_r
    )
    # The chooser's fields, source "llm" included, are written and read back unchanged.
    assert result.e4 == CHOSEN
    stored = _search_json(tmp_path)["e4"]
    assert stored == CHOSEN.as_json() and E4Fields.from_json(stored) == CHOSEN
    config = json.loads((tmp_path / "optimizer_config.json").read_text("utf-8"))
    assert config["active_variables"] == ["x", "y"]
    report = json.loads((tmp_path / "screening.json").read_text("utf-8"))
    assert report["kept"] == ["x", "y"] and report["rules"] == dict(CHOSEN.rules)
    later = [row for row in port.rows if row["origin"] in LATER]
    assert later and {row["x"]["z"] for row in later} == {0.5}  # dropped: held
    assert len({row["x"]["y"] for row in later}) > 1  # kept: searched
    # A second run on the same finished record asks nothing and writes nothing.
    before = bytes_in(tmp_path)
    again = dispatch(
        port,
        SearchRecord(tmp_path),
        HOOK_SETTINGS,
        evaluate=untouched,
        rows=untouched,
        e4_chooser=chooser,
    )
    assert not again.entered and again.stop_rule == result.stop_rule
    assert len(chooser.calls) == 1 and bytes_in(tmp_path) == before


def test_a_resume_after_e4_reuses_the_stored_choice_and_never_asks_again(
    monkeypatch, tmp_path
):
    port, chooser = _port(), _Chooser(CHOSEN)

    def cut_at_the_first_sobol_point(request):
        if request.origin == "init":
            raise _PowerCut("stopped at the first Sobol point")
        return port.evaluate(request)

    with pytest.raises(_PowerCut):
        dispatch(
            port,
            SearchRecord(tmp_path),
            HOOK_SETTINGS,
            evaluate=cut_at_the_first_sobol_point,
            e4_chooser=chooser,
        )
    assert len(chooser.calls) == 1
    assert _search_json(tmp_path)["e4"] == CHOSEN.as_json()
    assert _search_json(tmp_path)["stop_rule"] is None
    _proposals(monkeypatch)
    # The re-entry replays the stored Morris report against the stored choice (the
    # check that F1's replay also runs) before it goes on; the chooser is not asked.
    other = _Chooser(E4Fields(("z",), {}, "llm", {"kept": "A2: never asked"}))
    result = dispatch(
        port, SearchRecord(tmp_path), HOOK_SETTINGS, clock=lambda: 0.0, e4_chooser=other
    )
    assert other.calls == [] and result.entered and result.e4 == CHOSEN
    assert result.stop_rule in (loop.STOP_PLATEAU, loop.STOP_BUDGET)
    assert {row["x"]["z"] for row in port.rows if row["origin"] in LATER} == {0.5}


def test_without_a_chooser_the_search_writes_what_default_e4_writes(
    monkeypatch, tmp_path
):
    plain, through = _folder(tmp_path, "plain"), _folder(tmp_path, "through")
    _proposals(monkeypatch)
    first = dispatch(_port(), SearchRecord(plain), HOOK_SETTINGS, clock=lambda: 0.0)
    _proposals(monkeypatch)
    second = dispatch(
        _port(),
        SearchRecord(through),
        HOOK_SETTINGS,
        clock=lambda: 0.0,
        e4_chooser=default_e4,
    )
    assert first.e4 == second.e4 and first.e4.source == "default"
    assert first.stop_rule == second.stop_rule
    assert bytes_in(plain) == bytes_in(through)
    assert set(bytes_in(plain)) == {
        "evaluations.jsonl",
        "optimizer_config.json",
        "screening.json",
        "search.json",
    }


@pytest.mark.parametrize(
    "fields, refusal",
    [
        ({"active_variables": ["x"], "scaling": {}}, "not E4's fields"),
        (E4Fields((), {}, "llm", {}), "not readable"),
        (E4Fields(("x",), {"x": "cubic"}, "llm", {}), "not readable"),
        (E4Fields(("x",), {}, 7, {}), "not readable"),
        (E4Fields(("w",), {}, "llm", {}), "not searched candidates"),
        (E4Fields(("x", "x"), {}, "llm", {}), "repeat"),
    ],
)
def test_fields_a_resume_could_not_use_are_refused_before_e4_is_written(
    tmp_path, fields, refusal
):
    chooser = _Chooser(fields)
    with pytest.raises(ValueError, match=refusal):
        dispatch(_port(), SearchRecord(tmp_path), HOOK_SETTINGS, e4_chooser=chooser)
    assert len(chooser.calls) == 1
    assert "e4" not in _search_json(tmp_path)
    assert not (tmp_path / "optimizer_config.json").exists()
    assert not (tmp_path / "screening.json").exists()


def test_an_exception_of_the_chooser_passes_through_before_e4_is_written(tmp_path):
    chooser = _Chooser(RuntimeError("a bug in the chooser"))
    with pytest.raises(RuntimeError, match="a bug in the chooser"):
        dispatch(_port(), SearchRecord(tmp_path), HOOK_SETTINGS, e4_chooser=chooser)
    assert "e4" not in _search_json(tmp_path)
    assert not (tmp_path / "optimizer_config.json").exists()


def test_a_chooser_error_is_a_config_error():
    with pytest.raises(ConfigError, match="not E4's fields"):
        loop._chosen_e4(None)


# -- the observer: its frame, the crash trigger, A4Stop and the limits (brief step 2a) -----------


def _observer(tmp_path, evaluator, *, decide=None, session=None, **kwargs):
    return monitor.A4Observer(
        session=session or FakeSession(),
        evaluator=evaluator,
        events_path=tmp_path / a4.EVENTS_FILE,
        decide=decide,
        variables=VARIABLES,
        solve_budget=40,
        **kwargs,
    )


def _events(folder):
    path = folder / a4.EVENTS_FILE
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text("utf-8").splitlines()]


def _kinds(folder):
    return [line["event"] for line in _events(folder)]


def test_a4_settings_are_the_decided_values_and_refuse_bad_ones():
    s = monitor.A4Settings()
    assert (s.cluster_window, s.cluster_threshold, s.cooldown_rows) == (10, 3, 10)
    assert (s.max_calls, s.max_restarts_by_a4, s.a4_wall_cap_s) == (6, 2, 600.0)
    assert (s.outcome_window, s.try_deadline_s, s.tries_per_call) == (10, 120.0, 3)
    for bad in ({"max_calls": 0}, {"cluster_threshold": 11}, {"a4_wall_cap_s": 0}):
        with pytest.raises(ValueError):
            monitor.A4Settings(**bad)
    assert issubclass(monitor.A4Stop, EvaluatorStop)
    assert str(monitor.A4Stop("why")) == "A4: why"


def test_a_crash_row_is_decided_at_the_start_of_the_next_call(tmp_path):
    evaluator = FakeEvaluator(
        [row(1, "base")], script=[row(2, crash=True, restart_pid=77), row(3)]
    )
    stored_when_asked = []

    def decide(trigger, state):
        stored_when_asked.append(len(evaluator.ledger.rows))
        return decision("continue")

    pids = []
    observer = _observer(
        tmp_path, evaluator, decide=ScriptedDecider(decide), on_restart=pids.append
    )
    evaluate = observer.wrap(evaluator.evaluate)
    assert evaluate.__self__ is evaluator  # the engine checks its E1 port as before
    evaluate(request())
    assert stored_when_asked == [] and pids == [77] and _kinds(tmp_path) == ["trigger"]
    evaluate(request())
    assert stored_when_asked == [2]  # decided before row 3 was solved
    assert _kinds(tmp_path) == ["trigger", "decision", "applied"]
    trigger, made, applied = _events(tmp_path)
    assert trigger["kind"] == "crash" and trigger["eval_ids"] == [1, 2]
    assert trigger["at_eval_id"] == 2
    assert trigger["failure_labels"] == [None, "com_error"]
    assert trigger["trigger_id"] == a4.trigger_id("crash", [2, 1])
    assert (made["source"], made["action"]) == ("llm", "continue")
    assert made["call_id"] == "c-stand-in" and made["called"] is True
    assert made["trigger_id"] == trigger["trigger_id"]
    assert (applied["action"], applied["before_eval_id"]) == ("continue", 3)
    assert observer.calls == 1


def test_the_state_shows_the_window_phase_budget_and_variables(tmp_path):
    rows = [row(1, "base")] + [row(i, "screening") for i in range(2, 13)]
    evaluator = FakeEvaluator(
        rows, script=[row(13, "init", crash=True), row(14, "init")]
    )
    decider = ScriptedDecider(decision("continue"))
    observer = _observer(tmp_path, evaluator, decide=decider)
    evaluate = observer.wrap(evaluator.evaluate)
    evaluate(request("init"))
    evaluate(request("init"))
    trigger, state = decider.asked[0]
    assert trigger.eval_ids == tuple(range(4, 14))  # the last ten rows, any origin
    assert [r["eval_id"] for r in state.window] == list(range(4, 14))
    assert state.phase == "Sobol initial design" and state.budget_used == 13
    assert state.budget_total == 40 and state.variables == VARIABLES
    assert state.restarts_without_solve == 0 and state.cold is False
    assert not state.before_boundary
    assert set(a4.available_actions(trigger, state)) == {"continue", "reset", "stop"}


def test_a_served_row_fires_nothing(tmp_path):
    evaluator = FakeEvaluator([row(1, "base")])
    observer = _observer(tmp_path, evaluator, decide=ScriptedDecider())
    observer._after(SimpleNamespace(row=row(5, crash=True), served=True))
    assert observer._pending is None and _events(tmp_path) == []


def test_the_call_cap_and_the_time_cap_give_not_asked(tmp_path):
    script = []
    for i in range(7):
        script += [row(2 + 2 * i, crash=True), row(3 + 2 * i)]
    evaluator = FakeEvaluator([row(1, "base")], script=script)
    decider = ScriptedDecider(*[decision("continue") for _ in range(6)])
    observer = _observer(tmp_path, evaluator, decide=decider)
    evaluate = observer.wrap(evaluator.evaluate)
    for _ in range(len(script)):
        evaluate(request())
    assert len(evaluator.calls) == 14 and len(decider.asked) == 6
    not_asked = [e for e in _events(tmp_path) if e["event"] == "not_asked"]
    assert len(not_asked) == 1 and not_asked[0]["reason"] == monitor.NOT_ASKED_CALLS
    assert not_asked[0]["detail"] == "6 calls made, the cap is 6"

    clock, folder = Clock(), tmp_path / "time"
    folder.mkdir()
    evaluator = FakeEvaluator(
        [row(1, "base")],
        script=[row(2, crash=True), row(3), row(4, crash=True), row(5)],
    )
    decider = ScriptedDecider(spending(clock, 600.0, decision("continue")))
    observer = _observer(folder, evaluator, decide=decider, clock=clock)
    evaluate = observer.wrap(evaluator.evaluate)
    for _ in range(4):
        evaluate(request())
    assert len(decider.asked) == 1 and observer.a4_seconds == 600.0
    reasons = [e["reason"] for e in _events(folder) if e["event"] == "not_asked"]
    assert reasons == [monitor.NOT_ASKED_TIME]


def test_an_exception_in_the_decider_is_logged_and_the_next_trigger_is_asked(tmp_path):
    evaluator = FakeEvaluator(
        [row(1, "base")],
        script=[row(2, crash=True), row(3), row(4, crash=True), row(5)],
    )
    decider = ScriptedDecider(
        RuntimeError("a fault in the prompt"), decision("continue")
    )
    observer = _observer(tmp_path, evaluator, decide=decider)
    evaluate = observer.wrap(evaluator.evaluate)
    for _ in range(4):
        evaluate(request())
    assert _kinds(tmp_path) == [
        "trigger",
        "a4_error",
        "trigger",
        "decision",
        "applied",
    ]
    error = _events(tmp_path)[1]
    assert error["error_class"] == "RuntimeError" and error["called"] is True
    assert "a fault in the prompt" in error["traceback"]
    assert observer.calls == 2 and len(evaluator.calls) == 4  # the search went on


def test_an_answer_the_trigger_does_not_offer_is_an_a4_error_and_nothing_is_applied(
    tmp_path,
):
    session = FakeSession()
    evaluator = FakeEvaluator([row(1, "base")], script=[row(2, crash=True), row(3)])
    decider = ScriptedDecider(decision("restart"))  # never offered at a crash trigger
    observer = _observer(tmp_path, evaluator, decide=decider, session=session)
    evaluate = observer.wrap(evaluator.evaluate)
    evaluate(request())
    evaluate(request())
    assert _kinds(tmp_path) == ["trigger", "a4_error"]
    assert "'restart' is not available" in _events(tmp_path)[1]["error"]
    assert session.log == [] and len(evaluator.calls) == 2


def test_a_session_error_inside_an_applied_action_passes_through(tmp_path):
    session = FakeSession(fail="close")
    evaluator = FakeEvaluator([row(1, "base")], script=[row(2, crash=True), row(3)])
    decider = ScriptedDecider(decision("reset", reset_mode="once"))
    observer = _observer(tmp_path, evaluator, decide=decider, session=session)
    evaluate = observer.wrap(evaluator.evaluate)
    evaluate(request())
    with pytest.raises(SessionError, match="could not be closed"):
        evaluate(request())
    assert _kinds(tmp_path) == ["trigger", "decision", "apply_failed"]
    assert len(evaluator.calls) == 1  # the next point was never solved


@pytest.mark.parametrize("switch", [True, False])
@pytest.mark.parametrize(
    "how, why",
    [
        ("fallback", "fallback: rejected_3"),
        ("error", "a4_error: RuntimeError"),
        ("off", "not asked: agents off"),
    ],
)
def test_the_switch_stops_before_the_next_point_when_the_crash_is_not_decided_by_the_model(
    tmp_path, switch, how, why
):
    evaluator = FakeEvaluator([row(1, "base")], script=[row(2, crash=True), row(3)])
    decide = {
        "fallback": ScriptedDecider(a4.fallback("rejected_3")),
        "error": ScriptedDecider(RuntimeError("bug")),
        "off": None,
    }[how]
    observer = _observer(tmp_path, evaluator, decide=decide, stop_on_fallback=switch)
    evaluate = observer.wrap(evaluator.evaluate)
    evaluate(request())
    if switch:
        with pytest.raises(monitor.A4Stop) as stopped:
            evaluate(request())
        assert stopped.value.reason == f"crash trigger not decided by the model: {why}"
        assert len(evaluator.calls) == 1  # no HYSYS time is spent after it
        assert "applied" not in _kinds(tmp_path)
    else:
        evaluate(request())
        assert len(evaluator.calls) == 2
        if how == "fallback":
            assert _kinds(tmp_path) == ["trigger", "decision", "applied"]
            assert _events(tmp_path)[1]["source"] == "fallback"


def test_the_action_stop_raises_a4stop_before_the_next_point(tmp_path):
    evaluator = FakeEvaluator([row(1, "base")], script=[row(2, crash=True), row(3)])
    decider = ScriptedDecider(decision("stop", reason="the restarts do not cure it"))
    observer = _observer(tmp_path, evaluator, decide=decider)
    evaluate = observer.wrap(evaluator.evaluate)
    evaluate(request())
    with pytest.raises(monitor.A4Stop) as stopped:
        evaluate(request())
    assert stopped.value.reason == (
        "stop chosen at the crash trigger: the restarts do not cure it"
    )
    assert _kinds(tmp_path) == ["trigger", "decision", "applied"]
    assert _events(tmp_path)[2]["action"] == "stop" and len(evaluator.calls) == 1


def test_a_resume_decides_an_open_trigger_once_and_never_asks_a_closed_one(tmp_path):
    evaluator = FakeEvaluator([row(1, "base")], script=[row(2, crash=True)])
    first = _observer(tmp_path, evaluator, decide=ScriptedDecider())
    first.wrap(evaluator.evaluate)(request())
    first.close(search_returned=False)  # a resumable stop: the trigger stays open
    assert _kinds(tmp_path) == ["trigger"]
    assert (tmp_path / a4.SUMMARY_FILE).is_file()

    evaluator.script = [1, 2, row(3)]  # the resumed search: two served rows, one new
    decider = ScriptedDecider(decision("continue"))
    second = _observer(tmp_path, evaluator, decide=decider)
    assert second._pending is not None and second._pending.kind == "crash"
    evaluate = second.wrap(evaluator.evaluate)
    evaluate(request())
    assert len(decider.asked) == 1  # decided at the first call, before anything else
    evaluate(request())
    evaluate(request())
    second.close(search_returned=True)
    assert _kinds(tmp_path) == ["trigger", "decision", "applied"]

    evaluator.script = [1, 2, 3]
    third_decider = ScriptedDecider()
    third = _observer(tmp_path, evaluator, decide=third_decider)
    assert third._pending is None and third.calls == 1
    evaluate = third.wrap(evaluator.evaluate)
    for _ in range(3):
        evaluate(request())
    assert third_decider.asked == []
    assert _kinds(tmp_path) == ["trigger", "decision", "applied"]


def test_a_trigger_open_when_the_search_returns_is_not_decided_and_counted(tmp_path):
    evaluator = FakeEvaluator([row(1, "base")], script=[row(2, crash=True)])
    observer = _observer(tmp_path, evaluator, decide=ScriptedDecider())
    observer.wrap(evaluator.evaluate)(request())
    observer.close(search_returned=True)
    assert _kinds(tmp_path) == ["trigger", "not_decided"]
    assert _events(tmp_path)[1]["reason"] == monitor.NOT_DECIDED_END
    summary = json.loads((tmp_path / a4.SUMMARY_FILE).read_text("utf-8"))
    assert summary["triggers"] == {"crash": 1} and summary["calls"] == 0
    assert summary["not_decided"] == {"crash: search ended": 1}
    assert summary["restarts_by_g1"] == 1 and summary["settings"]["max_calls"] == 6


class _Guard:
    def __init__(self):
        self.noted, self.registered = [], []

    def register(self, **kwargs):
        self.registered.append(kwargs)


def test_guarded_search_without_an_observer_hands_the_search_evaluate_itself():
    evaluator, seen = FakeEvaluator(), {}

    def search(evaluate, rows, **kwargs):
        seen.update(evaluate=evaluate, rows=rows(), kwargs=kwargs)
        return "done"

    assert monitor.guarded_search(_Guard(), evaluator, search, budget=3) == "done"
    assert seen["evaluate"] == evaluator.evaluate and seen["kwargs"] == {"budget": 3}
    assert evaluator.closed == 1


def test_guarded_search_wraps_evaluate_and_closes_the_observer_first(tmp_path):
    evaluator = FakeEvaluator([row(1, "base")], script=[row(2, crash=True), row(3)])
    observer = _observer(
        tmp_path, evaluator, decide=ScriptedDecider(decision("continue"))
    )

    def search(evaluate, rows, **kwargs):
        evaluate(request())
        evaluate(request())
        return "done"

    guard = _Guard()
    assert monitor.guarded_search(guard, evaluator, search, observer=observer) == "done"
    assert _kinds(tmp_path) == ["trigger", "decision", "applied"]
    assert evaluator.closed == 1 and (tmp_path / a4.SUMMARY_FILE).is_file()
    assert guard.noted == []

    folder = tmp_path / "stopped"
    folder.mkdir()
    evaluator = FakeEvaluator([row(1, "base")], script=[row(2, crash=True), row(3)])
    observer = _observer(
        folder, evaluator, decide=ScriptedDecider(decision("stop", reason="enough"))
    )
    with pytest.raises(monitor.A4Stop):
        monitor.guarded_search(_Guard(), evaluator, search, observer=observer)
    assert evaluator.closed == 1 and (folder / a4.SUMMARY_FILE).is_file()
    assert "not_decided" not in _kinds(folder)


class _NoDrill:
    """A drill that is set but never due (the drill itself is step 5)."""

    def run_if_due(self, observer):
        return None


@pytest.mark.parametrize(
    "calls, seconds, drill, asked",
    [
        (5, 0.0, _NoDrill(), False),  # one call left: kept for the crash trigger
        (0, 240.0, _NoDrill(), False),  # 240 s + 3 x 120 s reaches the 600 s cap
        (4, 239.0, _NoDrill(), True),
        (5, 0.0, None, True),  # without a drill nothing is reserved
        (0, 240.0, None, True),
    ],
)
def test_the_reserve_keeps_a_call_and_time_for_the_crash_trigger(
    tmp_path, calls, seconds, drill, asked
):
    evaluator = FakeEvaluator(
        [row(1, "base"), row(2, ok=False), row(3, ok=False), row(4, ok=False)],
        script=[row(5, crash=True), row(6)],
    )
    decider = ScriptedDecider(decision("continue"), decision("continue"))
    observer = _observer(tmp_path, evaluator, decide=decider, drill=drill)
    observer.calls, observer.a4_seconds = calls, seconds
    cluster = a4.Trigger("cluster", (2, 3, 4), 4)
    observer._pending = cluster
    evaluate = observer.wrap(evaluator.evaluate)
    evaluate(request())  # the cluster trigger first, then row 5 (a crash)
    evaluate(request())  # the crash trigger
    lines = [e for e in _events(tmp_path) if e["event"] != "trigger"]
    first = next(e for e in lines if e["kind"] == "cluster")
    crash = next(e for e in lines if e["kind"] == "crash")
    if asked:
        assert first["event"] == "decision"
    else:
        assert first["event"] == "not_asked"
        assert first["reason"] == monitor.NOT_ASKED_RESERVE
    if drill is not None:  # the reserve kept a call and the time for the crash trigger
        assert crash["event"] == "decision"
    elif calls == 5:  # without a drill the cap can be reached before a crash
        assert (crash["event"], crash["reason"]) == (
            "not_asked",
            monitor.NOT_ASKED_CALLS,
        )
