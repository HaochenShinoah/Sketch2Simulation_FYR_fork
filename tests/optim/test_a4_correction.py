"""Stream A-S3: the ``e4_chooser`` hook that agent A2 needs, agent A4 with the crash drill
and the restart, the session's limit of restarts in a row, and the engine's opt-in after an
unresolved backbone run.

Stand-ins only: no test starts HYSYS (``fake_hysys.no_real_hysys``) and no test makes a
live model call. Three kinds of input (the outside reviewer's R52, 2 December):

- most tests run the analytic stand-in of the four-phase tests, three made-up candidates
  on [0, 1] with made-up objectives: no number of a case;
- the tests on E1 over FakeHysys take the evaluator tests' stand-in files: the cs4
  fixture's variable handles (``cs4_json``) with the fake's own test boxes and base values;
- the tests through A-S1's launcher (``_through_launcher``, the H1-shape tests and
  ``test_the_rehearsals_profile_goes_on_to_phase_3_on_the_stand_in``) read A-S1's launcher
  fixtures, whose workbook is a copy of the cs4 bench workbook where the tree has it
  (``a_s1_helpers.workbook_source``): bench part tests under RULES.md rule 21, never a
  result.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import replace
from pathlib import Path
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

from . import fake_hysys as fake
from .a_s3_helpers import (
    VARIABLES,
    Clock,
    FakeEvaluator,
    FakeHarness,
    FakeSession,
    RecordingHarness,
    ScriptedDecider,
    answer,
    at_fraction,
    decision,
    e1,
    kill_own,
    killing,
    opens,
    request,
    row,
    spending,
)
from .fake_hysys import no_real_hysys  # noqa: F401 (autouse guard: no real HYSYS)
from .test_engine_backbone import _Problem
from .test_engine_four_phase import (
    SETTINGS,
    bytes_in,
    dispatch,
    resolved_for,
    scripted,
    settings_for,
    untouched,
)
from .test_evaluator import StubEngine, cs4_json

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


# a phase before the last one, where a crash keeps today's menu, stop included (amendment
# 96, 96.5, item 3): the tests of a crash's mechanics run their crash there, since the
# stand-in's rows and requests are of the last phase by default
EARLY = "backbone"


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
        [row(1, "base")],
        script=[row(2, EARLY, crash=True, restart_pid=77), row(3, EARLY)],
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
    evaluate(request(EARLY))
    assert stored_when_asked == [] and pids == [77] and _kinds(tmp_path) == ["trigger"]
    evaluate(request(EARLY))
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
    assert state.phase == "initial design (Sobol or random points)"
    assert state.budget_used == 13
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


def test_a4_takes_the_cs4_caps_from_its_caller_and_keeps_its_own_defaults(tmp_path):
    """Haochen's word of 2 December, about 22:39, point 3 (amendment 22, 22.3, items 10
    and 11): on cs4 A4 may make 30 calls and use 1000 s per run. The values reach the
    observer only from its caller (A-S1's launcher, ``settings``); without them the
    observer keeps 6 calls and 600 s."""
    defaults = monitor.A4Settings()
    assert (defaults.max_calls, defaults.a4_wall_cap_s) == (6, 600.0)
    cs4 = monitor.A4Settings(max_calls=30, a4_wall_cap_s=1000.0)

    script = []
    for i in range(31):
        script += [row(2 + 2 * i, crash=True), row(3 + 2 * i)]
    evaluator = FakeEvaluator([row(1, "base")], script=script)
    decider = ScriptedDecider(*[decision("continue") for _ in range(30)])
    observer = _observer(tmp_path, evaluator, decide=decider, settings=cs4)
    evaluate = observer.wrap(evaluator.evaluate)
    for _ in range(len(script)):
        evaluate(request())
    assert len(decider.asked) == 30
    not_asked = [e for e in _events(tmp_path) if e["event"] == "not_asked"]
    assert [e["detail"] for e in not_asked] == ["30 calls made, the cap is 30"]

    clock, folder = Clock(), tmp_path / "time"
    folder.mkdir()
    evaluator = FakeEvaluator(
        [row(1, "base")],
        script=[row(2, crash=True), row(3), row(4, crash=True), row(5)]
        + [row(6, crash=True), row(7)],
    )
    decider = ScriptedDecider(
        spending(clock, 600.0, decision("continue")),  # past the default cap of 600 s
        spending(clock, 400.0, decision("continue")),  # now at the cs4 cap of 1000 s
    )
    observer = _observer(folder, evaluator, decide=decider, clock=clock, settings=cs4)
    evaluate = observer.wrap(evaluator.evaluate)
    for _ in range(6):
        evaluate(request())
    assert len(decider.asked) == 2 and observer.a4_seconds == 1000.0
    reasons = [e["reason"] for e in _events(folder) if e["event"] == "not_asked"]
    assert reasons == [monitor.NOT_ASKED_TIME]


def test_an_exception_in_the_decider_is_logged_and_the_next_trigger_is_asked(tmp_path):
    evaluator = FakeEvaluator(
        [row(1, "base")],
        script=[
            row(2, EARLY, crash=True),
            row(3, EARLY),
            row(4, EARLY, crash=True),
            row(5, EARLY),
        ],
    )
    decider = ScriptedDecider(
        RuntimeError("a fault in the prompt"), decision("continue")
    )
    observer = _observer(tmp_path, evaluator, decide=decider)
    evaluate = observer.wrap(evaluator.evaluate)
    for _ in range(4):
        evaluate(request(EARLY))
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
    evaluator = FakeEvaluator(
        [row(1, "base")], script=[row(2, EARLY, crash=True), row(3, EARLY)]
    )
    decider = ScriptedDecider(decision("restart"))  # never offered at a crash trigger
    observer = _observer(tmp_path, evaluator, decide=decider, session=session)
    evaluate = observer.wrap(evaluator.evaluate)
    evaluate(request(EARLY))
    evaluate(request(EARLY))
    assert _kinds(tmp_path) == ["trigger", "a4_error"]
    assert "'restart' is not available" in _events(tmp_path)[1]["error"]
    assert session.log == [] and len(evaluator.calls) == 2


def test_a_session_error_inside_an_applied_action_passes_through(tmp_path):
    session = FakeSession(fail="close")
    evaluator = FakeEvaluator(
        [row(1, "base")], script=[row(2, EARLY, crash=True), row(3, EARLY)]
    )
    decider = ScriptedDecider(decision("reset", reset_mode="once"))
    observer = _observer(tmp_path, evaluator, decide=decider, session=session)
    evaluate = observer.wrap(evaluator.evaluate)
    evaluate(request(EARLY))
    with pytest.raises(SessionError, match="could not be closed"):
        evaluate(request(EARLY))
    assert _kinds(tmp_path) == ["trigger", "decision", "apply_failed"]
    assert len(evaluator.calls) == 1  # the next point was never solved


class _LineDrill:
    """The drill's line alone, written as ``CrashDrill`` writes it: once per search
    folder, when ``after_rows`` search rows are stored, before the call of the next row,
    with that row's eval_id as ``before_eval_id``. It ends no process: the stand-in's next
    scripted row is the crash. When the model gives no decision at a crash, only the
    drill's own crash, the crash trigger whose ``at_eval_id`` is that eval_id, ends a try
    of record (amendment 155, 155.3, item 2); the action ``stop``, where the menu offers
    it and the model chooses it, ends one as before."""

    def __init__(self, after_rows):
        self.after_rows = after_rows

    def run_if_due(self, observer):
        ledger = observer.evaluator.ledger
        rows = ledger.search_row_count()
        if observer.events.of("crash_drill") or rows < self.after_rows:
            return False
        observer.events.append(
            {
                "event": "crash_drill",
                "pid": observer.session.own_pid,
                "started": observer.session.own_started,
                "before_eval_id": ledger.next_eval_id(),
                "search_rows": rows,
                "after_rows": self.after_rows,
            }
        )
        return True


@pytest.mark.parametrize("switch", [True, False])
@pytest.mark.parametrize(
    "how, why",
    [
        ("fallback", "fallback: rejected_3"),
        ("error", "a4_error: RuntimeError"),
        ("off", "not asked: agents off"),
        # the only not-asked paths that a try of record can reach (amendment 162,
        # 162.1, item 3): a natural crash before the drill's row, which the model
        # decides, uses up the cap, and the drill's own crash is then not asked
        ("calls", "not asked: call cap"),
        ("time", "not asked: time cap"),
    ],
)
def test_the_switch_stops_before_the_next_point_when_the_crash_is_not_decided_by_the_model(
    tmp_path, switch, how, why
):
    clock = Clock()
    capped = how in ("calls", "time")
    # with a cap: a natural crash (row 2) and a row after it come before the drill
    early = [row(2, crash=True, restart_pid=33), row(3)] if capped else []
    at = len(early) + 2  # the drill's crash row
    evaluator = FakeEvaluator(
        [row(1, "base")], script=[*early, row(at, crash=True), row(at + 1)]
    )
    decide = {
        "fallback": ScriptedDecider(a4.fallback("rejected_3")),
        "error": ScriptedDecider(RuntimeError("bug")),
        "off": None,
        # the natural crash's one call, decided by the model, uses up the cap: the
        # one call of max_calls 1, or the 600 s of the time cap
        "calls": ScriptedDecider(decision("continue")),
        "time": ScriptedDecider(spending(clock, 600.0, decision("continue"))),
    }[how]
    # the drill's line at the crash row: the crash is the drill's own (amendment 155,
    # 155.3, item 2)
    observer = _observer(
        tmp_path,
        evaluator,
        decide=decide,
        stop_on_fallback=switch,
        drill=_LineDrill(at - 1),
        settings=monitor.A4Settings(max_calls=1 if how == "calls" else 6),
        clock=clock,
    )
    evaluate = observer.wrap(evaluator.evaluate)
    for _ in range(len(early) + 1):  # up to the drill's crash row
        evaluate(request())
    assert observer.events.of("crash_drill")[0]["before_eval_id"] == at
    if capped:  # the natural crash was decided by the model and applied
        [made] = [e for e in _events(tmp_path) if e["event"] == "decision"]
        assert made["source"] == "llm" and "applied" in _kinds(tmp_path)
    # the crash lies in the last phase (the stand-in's rows), where stop is withheld
    # from A4's menu (amendment 96, 96.5, item 3); the switch still ends a try of
    # record at the drill's crash when the model did not decide it, whatever the menu
    # holds (the stated limit of 96.5, item 3)
    if switch:
        with pytest.raises(monitor.A4Stop) as stopped:
            evaluate(request())
        assert stopped.value.reason == f"crash trigger not decided by the model: {why}"
        assert len(evaluator.calls) == len(early) + 1  # no HYSYS time after it
        [tid] = [
            e["trigger_id"]
            for e in _events(tmp_path)
            if e["event"] == "trigger" and e["at_eval_id"] == at
        ]
        own = [e["event"] for e in _events(tmp_path) if e.get("trigger_id") == tid]
        assert "applied" not in own
        asked = how in ("fallback", "error")  # the menu is worked out only when asked
        assert (a4.WITHHELD_EVENT in own) == asked
        if capped:
            [line] = [e for e in _events(tmp_path) if e["event"] == "not_asked"]
            assert line["trigger_id"] == tid and why.endswith(line["reason"])
    else:
        evaluate(request())
        assert len(evaluator.calls) == len(early) + 2
        if how == "fallback":
            assert _kinds(tmp_path) == [
                "crash_drill",
                "trigger",
                a4.WITHHELD_EVENT,
                "decision",
                "applied",
            ]
            assert _events(tmp_path)[3]["source"] == "fallback"


@pytest.mark.parametrize(
    "how, key, count",
    [
        ("fallback", "fallbacks_by_kind_and_reason", {"crash: rejected_3": 1}),
        ("error", "errors_by_kind", {"crash": 1}),
        ("calls", "not_asked", {"crash: call cap": 1}),
        ("time", "not_asked", {"crash: time cap": 1}),
    ],
)
def test_a_natural_crash_the_model_does_not_decide_lets_a_switched_run_go_on(
    tmp_path, how, key, count
):
    """Amendment 155, 155.3, item 2 (failing first): in a try of record only the drill's
    own crash ends the search when the model gives no decision. A crash that HYSYS
    suffers of itself after the drill's, left to the fallback, ended by an ``a4_error``
    or not asked under the caps, lets the search go on, and it is counted. The test is
    the drill line's eval_id, never "at or above" it (``_reserve_held``'s test)."""
    clock = Clock()
    script = [
        row(2, EARLY, crash=True),  # the drill's crash: its line after 1 search row
        row(3, EARLY),
        row(4, EARLY),
        row(5, EARLY, crash=True, restart_pid=33),  # a natural crash after it
        row(6, EARLY),
        row(7, EARLY),
    ]
    evaluator = FakeEvaluator([row(1, "base")], script=script)
    # the drill's crash is decided by the model: in the time case it spends the cap
    drill_crash = spending(clock, 600.0 if how == "time" else 1.0, decision("continue"))
    natural = {
        "fallback": [a4.fallback("rejected_3")],
        "error": [RuntimeError("bug")],
        "calls": [],  # not asked: the one call went to the drill's crash
        "time": [],  # not asked: the drill's crash spent the 600 s
    }[how]
    decider = ScriptedDecider(drill_crash, *natural)
    settings = monitor.A4Settings(max_calls=1 if how == "calls" else 6)
    observer = _observer(
        tmp_path,
        evaluator,
        decide=decider,
        stop_on_fallback=True,
        drill=_LineDrill(1),
        settings=settings,
        clock=clock,
    )
    _run(observer, evaluator, len(script))  # no A4Stop
    observer.close(search_returned=True)
    assert len(evaluator.calls) == len(script)  # the search went on to its end
    triggers = [e for e in _events(tmp_path) if e["event"] == "trigger"]
    assert [t["at_eval_id"] for t in triggers] == [2, 5]
    decisions = [e for e in _events(tmp_path) if e["event"] == "decision"]
    assert decisions[0]["trigger_id"] == triggers[0]["trigger_id"]
    assert decisions[0]["source"] == "llm"  # the drill's crash, from the model
    assert len(decider.asked) == (2 if natural else 1)
    summary = json.loads((tmp_path / a4.SUMMARY_FILE).read_text("utf-8"))
    assert summary["triggers"] == {"crash": 2}
    assert summary[key] == count  # the natural crash is counted


@pytest.mark.parametrize("resume", [False, True])
def test_the_drill_s_own_crash_still_stops_a_switched_run_after_a_natural_crash(
    tmp_path, resume
):
    """Amendment 155, 155.3, item 2 (failing first): a natural crash before the drill's,
    left to the fallback, does not end a try of record; the drill's own crash, the crash
    trigger whose ``at_eval_id`` is the drill line's ``before_eval_id``, still does when
    the model gives no decision: live, and on a resume, where an earlier invocation left
    the drill's crash trigger open and the resume's first request decides it."""
    script = [
        row(2, EARLY, crash=True, restart_pid=33),  # a natural crash before the drill
        row(3, EARLY),
        row(4, EARLY),
        row(5, EARLY, crash=True),  # the drill's crash: its line after 4 search rows
        row(6, EARLY),
    ]
    evaluator = FakeEvaluator([row(1, "base")], script=script)
    decider = ScriptedDecider(a4.fallback("rejected_3"), a4.fallback("rejected_3"))
    first = _observer(
        tmp_path, evaluator, decide=decider, stop_on_fallback=True, drill=_LineDrill(4)
    )
    evaluate = first.wrap(evaluator.evaluate)
    for _ in range(4):  # rows 2 to 5; the natural crash is decided at row 3's call
        evaluate(request(EARLY))
    assert len(evaluator.calls) == 4 and len(decider.asked) == 1
    assert decider.asked[0][0].at_eval_id == 2  # the natural crash: the search went on
    assert first.events.of("crash_drill")[0]["before_eval_id"] == 5
    if resume:
        # a resumable stop: the drill's crash trigger stays open
        first.close(search_returned=False)
        evaluator.script = [1, 2, 3, 4, 5, row(6, EARLY)]  # the same command again
        decider = ScriptedDecider(a4.fallback("rejected_3"))
        second = _observer(
            tmp_path,
            evaluator,
            decide=decider,
            stop_on_fallback=True,
            drill=_LineDrill(4),
        )
        assert second._pending is not None and second._pending.at_eval_id == 5
        evaluate = second.wrap(evaluator.evaluate)
    with pytest.raises(monitor.A4Stop) as stopped:
        evaluate(request(EARLY))
    assert stopped.value.reason == (
        "crash trigger not decided by the model: fallback: rejected_3"
    )
    assert len(evaluator.calls) == 4  # nothing was solved after the drill's crash
    assert decider.asked[-1][0].at_eval_id == 5
    assert decider.asked[-1][1].resumed == resume
    events = [e["event"] for e in _events(tmp_path)]
    acted = [e for e in events if e in ("decision", "applied")]
    assert acted == ["decision", "applied", "decision"]  # the drill's: not applied


@pytest.mark.parametrize("before", [None, True])
def test_with_no_drill_line_for_a_crash_no_crash_ends_a_switched_run(tmp_path, before):
    """Amendment 155, 155.3, item 2 (failing first): with no ``crash_drill`` line the
    switch ends a try of record at no crash that the model does not decide; a line whose
    ``before_eval_id`` is a bool names no row (True would match eval_id 1)."""
    if before is not None:
        _write_lines(
            tmp_path / a4.EVENTS_FILE,
            [
                {
                    "event": "crash_drill",
                    "pid": 11,
                    "started": 1,
                    "before_eval_id": before,
                    "search_rows": 0,
                    "after_rows": 1,
                    "utc": "2026-12-05T07:00:00+00:00",
                }
            ],
        )
    script = [row(1, "base", crash=True), row(2), row(3)]
    evaluator = FakeEvaluator([], script=script)
    decider = ScriptedDecider(a4.fallback("rejected_3"))
    observer = _observer(tmp_path, evaluator, decide=decider, stop_on_fallback=True)
    _run(observer, evaluator, len(script))  # no A4Stop
    observer.close(search_returned=True)
    assert len(evaluator.calls) == len(script) and len(decider.asked) == 1
    assert decider.asked[0][0].at_eval_id == 1
    summary = json.loads((tmp_path / a4.SUMMARY_FILE).read_text("utf-8"))
    assert summary["fallbacks_by_kind_and_reason"] == {"crash: rejected_3": 1}


def test_a_natural_crash_left_open_by_an_earlier_invocation_does_not_end_the_resume(
    tmp_path,
):
    """The review of amendment 155's change (nit 4; a guard written after the code): a
    natural crash after the drill's that an earlier invocation left open is decided at
    the resume's first request, with the drill's line read from the file; left to the
    fallback there, it does not end the switched run either, and it is counted."""
    script = [
        row(2, EARLY, crash=True),  # the drill's crash: its line after 1 search row
        row(3, EARLY),
        row(4, EARLY, crash=True, restart_pid=33),  # a natural crash after it
    ]
    evaluator = FakeEvaluator([row(1, "base")], script=script)
    first = _observer(
        tmp_path,
        evaluator,
        decide=ScriptedDecider(decision("continue")),
        stop_on_fallback=True,
        drill=_LineDrill(1),
    )
    _run(first, evaluator, len(script))  # the drill's crash is decided by the model
    first.close(search_returned=False)  # a resumable stop: the natural crash is open

    evaluator.script = [1, 2, 3, 4, row(5, EARLY)]  # the same command again
    again = ScriptedDecider(a4.fallback("rejected_3"))
    second = _observer(
        tmp_path, evaluator, decide=again, stop_on_fallback=True, drill=_LineDrill(1)
    )
    assert second._pending is not None and second._pending.at_eval_id == 4
    _run(second, evaluator, len(evaluator.script))  # no A4Stop
    second.close(search_returned=True)
    assert len(again.asked) == 1 and again.asked[0][1].resumed
    assert evaluator.ledger.rows[-1]["eval_id"] == 5  # the search went on
    summary = json.loads((tmp_path / a4.SUMMARY_FILE).read_text("utf-8"))
    assert summary["fallbacks_by_kind_and_reason"] == {"crash: rejected_3": 1}


def test_the_action_stop_raises_a4stop_before_the_next_point(tmp_path):
    evaluator = FakeEvaluator(
        [row(1, "base")], script=[row(2, EARLY, crash=True), row(3, EARLY)]
    )
    decider = ScriptedDecider(decision("stop", reason="the restarts do not cure it"))
    observer = _observer(tmp_path, evaluator, decide=decider)
    evaluate = observer.wrap(evaluator.evaluate)
    evaluate(request(EARLY))
    with pytest.raises(monitor.A4Stop) as stopped:
        evaluate(request(EARLY))
    assert stopped.value.reason == (
        "stop chosen at the crash trigger: the restarts do not cure it"
    )
    assert _kinds(tmp_path) == ["trigger", "decision", "applied"]
    assert _events(tmp_path)[2]["action"] == "stop" and len(evaluator.calls) == 1


def test_a_resume_decides_an_open_trigger_once_and_never_asks_a_closed_one(tmp_path):
    evaluator = FakeEvaluator([row(1, "base")], script=[row(2, EARLY, crash=True)])
    first = _observer(tmp_path, evaluator, decide=ScriptedDecider())
    first.wrap(evaluator.evaluate)(request(EARLY))
    first.close(search_returned=False)  # a resumable stop: the trigger stays open
    assert _kinds(tmp_path) == ["trigger"]
    assert (tmp_path / a4.SUMMARY_FILE).is_file()

    evaluator.script = [1, 2, row(3, EARLY)]  # the resumed search: two served rows, one new
    decider = ScriptedDecider(decision("continue"))
    second = _observer(tmp_path, evaluator, decide=decider)
    assert second._pending is not None and second._pending.kind == "crash"
    evaluate = second.wrap(evaluator.evaluate)
    evaluate(request(EARLY))
    assert len(decider.asked) == 1  # decided at the first call, before anything else
    evaluate(request(EARLY))
    evaluate(request(EARLY))
    second.close(search_returned=True)
    assert _kinds(tmp_path) == ["trigger", "decision", "applied", "outcome"]

    evaluator.script = [1, 2, 3]
    third_decider = ScriptedDecider()
    third = _observer(tmp_path, evaluator, decide=third_decider)
    assert third._pending is None and third.calls == 1
    evaluate = third.wrap(evaluator.evaluate)
    for _ in range(3):
        evaluate(request(EARLY))
    assert third_decider.asked == []
    assert _kinds(tmp_path) == ["trigger", "decision", "applied", "outcome"]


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
    evaluator = FakeEvaluator(
        [row(1, "base")], script=[row(2, EARLY, crash=True), row(3, EARLY)]
    )
    observer = _observer(
        tmp_path, evaluator, decide=ScriptedDecider(decision("continue"))
    )

    def search(evaluate, rows, **kwargs):
        evaluate(request(EARLY))
        evaluate(request(EARLY))
        return "done"

    guard = _Guard()
    assert monitor.guarded_search(guard, evaluator, search, observer=observer) == "done"
    assert _kinds(tmp_path) == ["trigger", "decision", "applied", "outcome"]
    assert evaluator.closed == 1 and (tmp_path / a4.SUMMARY_FILE).is_file()
    assert guard.noted == []

    folder = tmp_path / "stopped"
    folder.mkdir()
    evaluator = FakeEvaluator(
        [row(1, "base")], script=[row(2, EARLY, crash=True), row(3, EARLY)]
    )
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
        [row(1, "base")],
        script=[
            row(2, ok=False),
            row(3, ok=False),
            row(4, ok=False),  # the third failure: a cluster trigger
            row(5, crash=True),  # in the cluster's cooldown: a crash trigger only
            row(6),
        ],
    )
    decider = ScriptedDecider(decision("continue"), decision("continue"))
    observer = _observer(tmp_path, evaluator, decide=decider, drill=drill)
    observer.calls, observer.a4_seconds = calls, seconds
    evaluate = observer.wrap(evaluator.evaluate)
    for _ in range(5):
        evaluate(request())
    triggers = [e for e in _events(tmp_path) if e["event"] == "trigger"]
    assert [(t["kind"], t["at_eval_id"]) for t in triggers] == [
        ("cluster", 4),
        ("crash", 5),
    ]
    # the rows are densify rows: an asked cluster also has its line action_withheld
    lines = [
        e for e in _events(tmp_path) if e["event"] not in ("trigger", a4.WITHHELD_EVENT)
    ]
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


# -- the cluster and base triggers with the cooldown (brief step 2, part 2b) -------------------


def _fail(eval_id, origin="densify"):
    return row(eval_id, origin, ok=False, label="column_unconverged")


def _triggers(folder):
    return [
        (e["kind"], e["at_eval_id"]) for e in _events(folder) if e["event"] == "trigger"
    ]


def _run(observer, evaluator, n):
    evaluate = observer.wrap(evaluator.evaluate)
    for _ in range(n):
        evaluate(_next_request(evaluator))


def _next_request(evaluator):
    """The request for the next scripted row, of the row's own origin, as the engine
    stores a row at a request of its origin (densify for a served or a raising item; a
    check row's request names the base row)."""
    from sketch2sim.optim.evaluator import CHECK_ORIGINS, ORIGINS, Request

    item = evaluator.script[0] if evaluator.script else None
    origin = item.get("origin") if isinstance(item, dict) else None
    if origin not in ORIGINS:
        return request()
    verifies = 1 if origin in CHECK_ORIGINS else None
    return Request(x=request().x, origin=origin, verifies=verifies)


def test_a_cluster_fires_at_its_third_failure_and_check_rows_are_left_out(tmp_path):
    script = [
        row(2, "screening"),
        _fail(3, "screening"),
        _fail(4, "eps_pair"),  # a check row: left out
        _fail(5, "verify"),  # a check row: left out
        _fail(6, "init"),
        row(7, "init"),
        _fail(8, "init"),  # the third failure among the search rows
        row(9, "init"),
        row(10, "init"),
    ]
    evaluator = FakeEvaluator([row(1, "base")], script=script)
    decider = ScriptedDecider(decision("continue"))
    observer = _observer(tmp_path, evaluator, decide=decider)
    _run(observer, evaluator, len(script))
    assert _triggers(tmp_path) == [("cluster", 8)]
    trigger, state = decider.asked[0]
    assert len(decider.asked) == 1  # a cluster gives exactly one A4 call
    assert trigger.eval_ids == (1, 2, 3, 6, 7, 8)  # the search rows only
    assert len(evaluator.calls) == len(
        script
    )  # decided before row 9; the search went on
    assert list(a4.available_actions(trigger, state)) == [
        "continue",
        "reset",
        "restart",
        "stop",
    ]


def test_the_cooldown_holds_ten_search_rows(tmp_path):
    script = [_fail(i) for i in range(2, 16)]  # every search row fails
    evaluator = FakeEvaluator([row(1, "base")], script=script)
    decider = ScriptedDecider(*[decision("continue")] * 3)
    observer = _observer(tmp_path, evaluator, decide=decider)
    _run(observer, evaluator, len(script))
    # the third failure at row 4 (four search rows); the next window ends at row 14
    assert _triggers(tmp_path) == [("cluster", 4), ("cluster", 14)]
    assert len(decider.asked) == 2


def test_a_crash_wins_over_a_cluster_which_starts_its_cooldown(tmp_path):
    script = [_fail(2), _fail(3), row(4, crash=True), _fail(5), _fail(6), row(7)]
    evaluator = FakeEvaluator([row(1, "base")], script=script)
    decider = ScriptedDecider(decision("continue"))
    observer = _observer(tmp_path, evaluator, decide=decider)
    _run(observer, evaluator, len(script))
    assert _triggers(tmp_path) == [("crash", 4)]  # rows 5 and 6 fall in the cooldown
    assert [t.kind for t, _ in decider.asked] == ["crash"]


def test_a_failed_base_row_is_a_trigger_with_the_base_menu(tmp_path):
    session = FakeSession()
    evaluator = FakeEvaluator(
        [], script=[_fail(1, "base"), row(2, "screening"), row(3, "screening")]
    )
    decider = ScriptedDecider(decision("restart"))
    observer = _observer(tmp_path, evaluator, decide=decider, session=session)
    _run(observer, evaluator, 3)
    assert _triggers(tmp_path) == [("base_unconverged", 1)]
    trigger, state = decider.asked[0]
    assert trigger.eval_ids == (1,)
    assert list(a4.available_actions(trigger, state)) == [
        "continue",
        "reset",
        "restart",
        "stop",
    ]
    tier2 = replace(state, tier=2, before_boundary=True)
    assert "shrink_bound" not in a4.available_actions(trigger, tier2)
    assert session.log == ["restart"] and observer.restarts_by_a4 == 1


@pytest.mark.parametrize("switch", [True, False])
def test_a_fallback_at_a_cluster_trigger_never_stops_the_run_and_is_counted(
    tmp_path, switch
):
    script = [_fail(2), _fail(3), _fail(4), row(5), row(6)]
    evaluator = FakeEvaluator([row(1, "base")], script=script)
    decider = ScriptedDecider(a4.fallback("rejected_3"))
    observer = _observer(tmp_path, evaluator, decide=decider, stop_on_fallback=switch)
    _run(observer, evaluator, len(script))
    observer.close(search_returned=True)
    assert len(evaluator.calls) == len(script)  # the run went on
    kinds = _kinds(tmp_path)
    # densify rows: the last phase, where the cluster's stop is withheld and logged
    assert kinds[:4] == ["trigger", a4.WITHHELD_EVENT, "decision", "applied"]
    summary = json.loads((tmp_path / a4.SUMMARY_FILE).read_text("utf-8"))
    assert summary["fallbacks_by_kind_and_reason"] == {"cluster: rejected_3": 1}
    assert summary["triggers"] == {"cluster": 1}


def test_a_resume_finds_the_same_cluster_and_base_triggers(tmp_path):
    script = [_fail(1, "base"), row(2), _fail(3), _fail(4), row(5), row(6)]
    evaluator = FakeEvaluator([], script=script)
    first = _observer(
        tmp_path, evaluator, decide=ScriptedDecider(*[decision("continue")] * 2)
    )
    _run(first, evaluator, len(script))
    first.close(search_returned=True)
    found = _triggers(tmp_path)
    assert found == [("base_unconverged", 1), ("cluster", 4)]
    again = ScriptedDecider()
    second = _observer(tmp_path, evaluator, decide=again)
    assert [(t.kind, t.at_eval_id) for t in second._found] == found
    assert second._pending is None and again.asked == []


# -- the agent: the schema, the prompt, the check and the decider (brief step 3) ----------------

CRASH = a4.Trigger("crash", (3, 4, 5), 5)
CLUSTER = a4.Trigger("cluster", (2, 3, 4, 5), 5)
BASE = a4.Trigger("base_unconverged", (1,), 1)
TIER2 = {"tier": 2, "before_boundary": True}


def _state(trigger, **changes):
    values = dict(
        window=(),
        variables=VARIABLES,
        phase="trust-region BO",
        budget_used=12,
        budget_total=40,
        restarts_without_solve=0,
        restarts_by_a4=0,
        max_restarts_by_a4=2,
        cold=False,
    )
    values.update(changes)
    return a4.A4State(trigger=trigger, **values)


def test_the_schema_is_strict_and_closed():
    properties = a4.SCHEMA["properties"]
    assert a4.SCHEMA["additionalProperties"] is False
    assert a4.SCHEMA["required"] == list(properties)
    assert properties["action"]["enum"] == list(a4.MENU)
    assert properties["reset_mode"]["enum"] == ["once", "cold_rest_of_run", None]
    for name in a4.A4Decision.ARGUMENTS:
        assert "null" in properties[name]["type"]
    harness = pytest.importorskip("sketch2sim.optim.agents._harness")  # from merge 1
    assert harness.strict_schema_problems(a4.SCHEMA) == []


def test_the_actions_open_for_each_trigger_are_worked_out_in_code():
    def menu(trigger, **changes):
        return list(a4.available_actions(trigger, _state(trigger, **changes)))

    backbone = {"phase": "COBYQA backbone"}  # before the last phase
    base = {"phase": "base row"}  # the base row's own phase
    assert menu(CRASH, **backbone) == ["continue", "reset", "stop"]  # G1 restarted
    assert menu(CRASH) == ["continue", "reset"]  # the last phase: no stop (96.5)
    assert menu(CLUSTER, **backbone) == ["continue", "reset", "restart", "stop"]
    assert menu(CLUSTER) == ["continue", "reset", "restart"]  # the last phase: no stop
    assert menu(BASE, **base) == ["continue", "reset", "restart", "stop"]
    assert menu(BASE) == ["continue", "reset", "restart"]  # shown in the last phase
    assert "restart" not in menu(CLUSTER, restarts_without_solve=2)
    assert "restart" not in menu(CLUSTER, restarts_by_a4=2)
    assert "shrink_bound" in menu(CLUSTER, **TIER2)
    assert "shrink_bound" not in menu(CLUSTER, tier=2)  # after the boundary
    assert menu(BASE, **base, **TIER2) == ["continue", "reset", "restart", "stop"]
    assert "relax_limit" not in menu(CLUSTER, tier=3)  # no limit of class heuristic
    cold = a4.available_actions(CLUSTER, _state(CLUSTER, cold=True))
    assert cold["reset"] == {"reset_mode": ["once"]}
    assert cold["restart"] == {"restarts_left_for_a4": 2}


SHRINK_A = {"variable_id": "a", "new_lower_u": 0.1, "new_upper_u": 0.9}


@pytest.mark.parametrize(
    "trigger, changes, given, problem",
    [
        (CLUSTER, {}, answer("jump"), "'jump' is not an action of the menu"),
        (
            CLUSTER,
            {"before_boundary": True},  # the default tier 1 of a run
            answer("shrink_bound", **SHRINK_A),
            "shrink_bound is not offered in this run",
        ),
        (
            CLUSTER,
            {"tier": 2},  # after the boundary
            answer("shrink_bound", **SHRINK_A),
            "offered only before the Morris-to-Sobol boundary",
        ),
        (
            BASE,
            TIER2,
            answer("shrink_bound", **SHRINK_A),
            "not offered when the base case did not converge",
        ),
        (
            CLUSTER,
            TIER2,
            answer("shrink_bound", **{**SHRINK_A, "variable_id": "c"}),
            "c is not searched",
        ),
        (
            CLUSTER,
            TIER2,
            answer("shrink_bound", **{**SHRINK_A, "variable_id": "c"}),
            "c is of class hard",
        ),
        (
            CLUSTER,
            TIER2,
            answer("shrink_bound", **{**SHRINK_A, "new_lower_u": -0.1}),
            "must lie inside the old one",
        ),
        (
            CLUSTER,
            TIER2,
            answer(
                "shrink_bound", **{**SHRINK_A, "new_lower_u": 0.6, "new_upper_u": 1}
            ),
            "the base point must lie strictly inside",
        ),
        (
            CLUSTER,
            TIER2,
            answer(
                "shrink_bound", **{**SHRINK_A, "new_lower_u": 0.3, "new_upper_u": 0.7}
            ),
            "at least 0.5 must stay",
        ),
        (
            CLUSTER,
            {**TIER2, "shrunk": ("a",)},
            answer("shrink_bound", **SHRINK_A),
            "has been shrunk once",
        ),
        (
            CLUSTER,
            {"tier": 3},
            answer("relax_limit", limit_id="L", relax_fraction=0.05),
            "relax_limit has no target",
        ),
        (
            CLUSTER,
            {"tier": 3, "heuristic_limits": ("L",)},
            answer("relax_limit", limit_id="L", relax_fraction=0.2),
            "at most 0.1",
        ),
        (
            CLUSTER,
            {"restarts_without_solve": 2},
            answer("restart"),
            "no restart is left in reserve",
        ),
        (
            CLUSTER,
            {"restarts_by_a4": 2},
            answer("restart"),
            "you have used your restarts",
        ),
        (CRASH, {}, answer("restart"), "restart is not offered at a crash trigger"),
        (CLUSTER, {}, answer("continue", reason="  "), "the reason is blank"),
        (CLUSTER, {}, answer("continue", reason="x" * 301), "at most 300"),
        (
            CLUSTER,
            {},
            answer("continue", reset_mode="once"),
            "reset_mode must be null for the action continue",
        ),
        (CLUSTER, {}, answer("reset"), "reset needs reset_mode"),
        (
            CLUSTER,
            {"cold": True},
            answer("reset", reset_mode="cold_rest_of_run"),
            "cold_rest_of_run is not available",
        ),
    ],
)
def test_each_illegal_answer_is_refused_with_its_problem(
    trigger, changes, given, problem
):
    made, problems = a4.validate(given, trigger, _state(trigger, **changes))
    assert made is None and any(problem in p for p in problems), problems


def test_legal_answers_become_decisions_from_the_model():
    made, problems = a4.validate(
        answer("reset", reset_mode="cold_rest_of_run", reason=" r "),
        CLUSTER,
        _state(CLUSTER),
    )
    assert problems == [] and made == a4.A4Decision(
        "reset", reset_mode="cold_rest_of_run", reason="r", source="llm"
    )
    made, problems = a4.validate(
        answer("shrink_bound", **SHRINK_A), CLUSTER, _state(CLUSTER, **TIER2)
    )
    assert problems == [] and made.args() == SHRINK_A
    for trigger in (CRASH, CLUSTER, BASE):  # before the last phase (a cluster's stop
        # is withheld there: test_the_prompt_and_the_check_hold_the_withheld_stop)
        shown = _state(trigger, phase="COBYQA backbone")
        made, problems = a4.validate(answer("stop"), trigger, shown)
        assert problems == [] and made.action == "stop"


def _decider(harness):
    return a4.make_decider(
        "agents folder",
        run_agent=harness.run_agent,
        record_outcome=harness.record_outcome,
    )


def test_a_refused_answer_is_fed_back_once_and_the_next_try_is_accepted():
    harness = FakeHarness(answer("restart"), answer("reset", reset_mode="once"))
    made = _decider(harness)(CRASH, _state(CRASH))
    assert (made.action, made.reset_mode, made.source) == ("reset", "once", "llm")
    assert (made.tries, made.call_id, made.fallback_reason) == (2, "call-1", None)
    call = harness.calls[0]
    assert call["agent"] == "A4" and call["schema"] is a4.SCHEMA
    assert call["schema_name"] == a4.SCHEMA_NAME and call["images"] == 0
    assert call["outcomes"] == ["rejected", "accepted"]
    assert "restart is not offered at a crash trigger" in call["prompts"][1]
    assert call["system_prompt"] == a4.SYSTEM_PROMPT


def test_three_refusals_give_the_labelled_fallback_continue():
    harness = FakeHarness(
        answer("restart"), answer("jump"), answer("continue", reason="")
    )
    made = _decider(harness)(CRASH, _state(CRASH))
    assert (made.action, made.source, made.fallback_reason, made.tries) == (
        "continue",
        "fallback",
        "rejected_3",
        3,
    )
    assert made.call_id == "call-1"
    failed = _decider(FakeHarness(*(RuntimeError("no answer"),) * 3))(
        CRASH, _state(CRASH)
    )
    assert (failed.source, failed.fallback_reason) == ("fallback", "llm_error")


def test_an_outcome_goes_to_the_record_of_its_call():
    harness = FakeHarness()
    decide = _decider(harness)
    decide.record_outcome("call-7", {"action_outcome": {"failures_after": 0}})
    decide.record_outcome(None, {"action_outcome": {}})
    assert harness.records == {"call-7": [{"action_outcome": {"failures_after": 0}}]}


_NUMBER = re.compile(r"(?<![A-Za-z_\d.])-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?")


def test_the_prompt_holds_fractions_counts_and_ids_only():
    """No value in natural units reaches A4: the made-up bounds, values, process ids and
    error texts below are all left out; every number is a count, an id or a fraction."""
    variables = (
        a4.VariableView("a", "C", "guess", 12.5, 87.25, 41.75, True),
        a4.VariableView("b", "kPa", "heuristic", 101.3, 287.9, 215.7, True),
        a4.VariableView("c", "-", "hard", 0.0, 7.5, 3.25, False),
    )
    natural = {"a": 61.9, "b": 133.3, "c": 3.25}
    window = (
        row(4, "densify", x=natural),
        row(
            5,
            "densify",
            ok=False,
            label="column_unconverged",
            x=natural,
            rungs=((1, "resolve", "failed"), (2, "halve", "cured")),
            ended="cured",
        ),
        row(6, "densify", crash=True, restart_pid=4711, x=natural),
    )
    window[2]["g1_events"][0].update(
        pid=4711, started=98765, error={"message": "E 77.7"}
    )
    trigger = a4.Trigger("crash", (4, 5, 6), 6)
    state = _state(
        trigger,
        window=window,
        variables=variables,
        earlier=(
            {
                "kind": "cluster",
                "action": "reset",
                "args": {"reset_mode": "once"},
                "source": "llm",
                "applied": True,
                "outcome": {
                    "failures_before": 3,
                    "failures_after": 1,
                    "rows_after": 10,
                },
            },
        ),
    )
    system, user = a4.build_prompt(trigger, state, a4.available_actions(trigger, state))
    for text in (system, user):
        for match in _NUMBER.finditer(text):
            value = float(match.group())
            assert value.is_integer() or 0.0 <= value <= 1.0, match.group()
    for leak in ("12.5", "87.25", "41.75", "101.3", "287.9", "215.7", "7.5", "3.25"):
        assert leak not in user
    for leak in ("61.9", "133.3", "4711", "98765", "77.7", "start_x", "pid"):
        assert leak not in user
    a_x = round((61.9 - 12.5) / (87.25 - 12.5), 3)
    b_x = round((133.3 - 101.3) / (287.9 - 101.3), 3)
    assert f'"x": {{\n   "a": {a_x},\n   "b": {b_x}\n  }}' in user  # fractions of x
    assert f'"base": {round((41.75 - 12.5) / (87.25 - 12.5), 3)}' in user
    assert "resolve: failed" in user and "halve: cured" in user
    assert "restart: reopened" in user and '"c"' in user


def test_the_decider_through_the_observer_logs_its_call_and_the_switch_holds(tmp_path):
    evaluator = FakeEvaluator(
        [row(1, "base")], script=[row(2, EARLY, crash=True), row(3, EARLY)]
    )
    harness = FakeHarness(answer("reset", reset_mode="once"))
    observer = _observer(tmp_path, evaluator, decide=_decider(harness))
    evaluate = observer.wrap(evaluator.evaluate)
    evaluate(request(EARLY))
    evaluate(request(EARLY))
    made = _events(tmp_path)[1]
    assert (made["event"], made["source"], made["call_id"]) == (
        "decision",
        "llm",
        "call-1",
    )
    assert made["args"] == {"reset_mode": "once"} and made["tries"] == 1

    folder = tmp_path / "switch"
    folder.mkdir()
    evaluator = FakeEvaluator([row(1, "base")], script=[row(2, crash=True), row(3)])
    harness = FakeHarness(answer("restart"), answer("restart"), answer("restart"))
    # the crash is the drill's own (amendment 155, 155.3, item 2)
    observer = _observer(
        folder,
        evaluator,
        decide=_decider(harness),
        stop_on_fallback=True,
        drill=_LineDrill(1),
    )
    evaluate = observer.wrap(evaluator.evaluate)
    evaluate(request())
    with pytest.raises(monitor.A4Stop, match="fallback: rejected_3"):
        evaluate(request())
    assert len(evaluator.calls) == 1


# -- the tier-1 actions on E1 over the fake backend, and the outcome lines (brief step 4) ------


def _on_e1(tmp_path, decide, **kwargs):
    """E1 on FakeHysys with an observer whose next decision is ``decide``'s; a cluster
    trigger over the stored rows is set pending by the caller (the cluster rule itself
    is part 2b)."""
    backend, evaluator = e1(tmp_path)
    observer = monitor.A4Observer(
        session=evaluator.session,
        evaluator=evaluator,
        events_path=evaluator.ledger.folder / a4.EVENTS_FILE,
        decide=decide,
        **kwargs,
    )
    return backend, evaluator, observer


def _pending_cluster(observer, evaluator):
    ids = tuple(r["eval_id"] for r in evaluator.ledger.rows)
    observer._pending = a4.Trigger("cluster", ids, ids[-1])


def test_reset_once_after_a_converged_point_reopens_the_base_before_the_next_point(
    tmp_path,
):
    decider = ScriptedDecider(decision("reset", reset_mode="once"))
    backend, evaluator, observer = _on_e1(tmp_path, decider)
    with evaluator:
        evaluate = observer.wrap(evaluator.evaluate)
        assert evaluate(evaluator.base_request()).row["gate"]["status"] == "ok"
        warm = evaluate(at_fraction(evaluator, 0.4)).row
        assert warm["gate"]["status"] == "ok"
        before = opens(backend)
        evaluate(at_fraction(evaluator, 0.45))  # warm: E1 does not reopen by itself
        assert opens(backend) == before
        _pending_cluster(observer, evaluator)
        row = evaluate(at_fraction(evaluator, 0.5)).row
        assert opens(backend) == before + 1 and row["gate"]["status"] == "ok"
        assert evaluator.session.case is not None
        evaluate(at_fraction(evaluator, 0.55))
        assert opens(backend) == before + 1  # once: warm again afterwards
    applied = [e for e in _events(evaluator.ledger.folder) if e["event"] == "applied"]
    assert applied[0]["detail"].startswith("the case was closed")


def test_reset_cold_rest_of_run_makes_every_later_point_start_cold(tmp_path):
    decider = ScriptedDecider(decision("reset", reset_mode="cold_rest_of_run"))
    backend, evaluator, observer = _on_e1(tmp_path, decider)
    with evaluator:
        evaluate = observer.wrap(evaluator.evaluate)
        evaluate(evaluator.base_request())
        evaluate(at_fraction(evaluator, 0.4))
        _pending_cluster(observer, evaluator)
        before = opens(backend)
        for i, fraction in enumerate((0.45, 0.5, 0.55), start=1):
            assert (
                evaluate(at_fraction(evaluator, fraction)).row["gate"]["status"] == "ok"
            )
            assert opens(backend) == before + i  # every point reopens base.hsc
        assert evaluator.cold


def test_restart_gives_a_new_process_and_the_next_point_solves(tmp_path):
    pids = []
    decider = ScriptedDecider(decision("restart"))
    backend, evaluator, observer = _on_e1(tmp_path, decider, on_restart=pids.append)
    with evaluator:
        evaluate = observer.wrap(evaluator.evaluate)
        evaluate(evaluator.base_request())
        old = evaluator.session.own_pid
        _pending_cluster(observer, evaluator)
        row = evaluate(at_fraction(evaluator, 0.4)).row
        new = evaluator.session.own_pid
        assert new != old and pids == [new] and backend.pid == new
        assert row["gate"]["status"] == "ok" and "g1_events" not in row
        assert evaluator.session.restarts_without_solve == 0  # the solve completed
    applied = [e for e in _events(evaluator.ledger.folder) if e["event"] == "applied"]
    assert (applied[0]["detail"]["old_pid"], applied[0]["detail"]["new_pid"]) == (
        old,
        new,
    )
    assert observer.restarts_by_a4 == 1


def test_an_outcome_line_follows_ten_search_rows_and_reaches_the_record(tmp_path):
    harness = FakeHarness(answer("reset", reset_mode="once"))
    decider = a4.make_decider(
        "agents folder",
        run_agent=harness.run_agent,
        record_outcome=harness.record_outcome,
    )
    backend, evaluator, observer = _on_e1(tmp_path, decider)
    with evaluator:
        evaluate = observer.wrap(evaluator.evaluate)
        evaluate(evaluator.base_request())
        _pending_cluster(observer, evaluator)
        for i in range(10):
            evaluate(at_fraction(evaluator, 0.3 + 0.02 * i))
            outcomes = [
                e for e in _events(evaluator.ledger.folder) if e["event"] == "outcome"
            ]
            assert len(outcomes) == (1 if i == 9 else 0)
    outcome = outcomes[0]
    assert (outcome["rows_before"], outcome["failures_before"]) == (1, 0)
    assert (outcome["rows_after"], outcome["failures_after"]) == (10, 0)
    assert outcome["next_converged_eval_id"] == 2 and outcome["at_end"] is False
    assert outcome["call_id"] == "call-1"
    record = harness.records["call-1"][0]  # kept under the record's action_outcome
    assert record["action"] == "reset" and record["rows_after"] == 10


def _engine(tmp_path, folder=None):
    """E1 on FakeHysys with a three-objective stand-in metrics engine, and the engine's
    arguments, as ``test_engine_four_phase``'s real-E1 test runs them."""
    from sketch2sim.optim.engine.space import SearchSpec
    from sketch2sim.optim.evaluator import search_id
    from sketch2sim.optim.variables import parse_variables

    class Metrics(StubEngine):
        def __call__(self, **kwargs):
            out = super().__call__(**kwargs)
            out["metrics"]["co2e_kg_t"] = 3.0
            return out

    data = cs4_json()
    settings = replace(SETTINGS, hv_window=1, hv_plateau_pct=1e8)
    frozen = resolved_for(settings)
    backend, evaluator = e1(
        tmp_path,
        data=data,
        settings_data=frozen,
        metrics_engine=Metrics(),
        folder=folder,
    )
    args = dict(
        base_case_id=evaluator.base_case_id,
        spec=SearchSpec.from_variables(parse_variables(data)),
        settings=settings,
        record=SearchRecord(evaluator.ledger.folder),
        search_id=search_id(evaluator.manifest_sha256, data, frozen),
        search_identity=evaluator.search_identity,
        settings_sha256=evaluator.settings_sha256,
    )
    return backend, evaluator, args


def test_stop_ends_the_engine_search_and_a_rerun_resumes_without_asking_again(
    monkeypatch, tmp_path
):
    _proposals(monkeypatch)
    backend, evaluator, args = _engine(tmp_path)
    folder = evaluator.ledger.folder
    decider = ScriptedDecider(decision("stop", reason="stand-in stop"))
    observer = monitor.A4Observer(
        session=evaluator.session,
        evaluator=evaluator,
        events_path=folder / a4.EVENTS_FILE,
        decide=decider,
    )
    crash = killing(evaluator.evaluate, evaluator, backend, after=5)
    with pytest.raises(monitor.A4Stop, match="stand-in stop"):
        monitor.guarded_search(
            _Guard(),
            evaluator,
            lambda e, r, **k: loop.run_search(observer.wrap(crash), r, **k),
            **args,
        )
    assert crash.killed and len(decider.asked) == 1
    assert decider.asked[0][0].kind == "crash"
    assert _search_json(folder)["stop_rule"] is None  # no new stop rule of the engine
    crash_rows = [r for r in evaluator.ledger.rows if r.get("g1_events")]
    assert (
        len(crash_rows) == 1 and crash_rows[0]["gate"]["failure_label"] == "com_error"
    )
    stored = len(evaluator.ledger.rows)
    assert stored == crash_rows[0]["eval_id"]  # nothing was solved after the decision

    _proposals(monkeypatch)
    backend, evaluator, args = _engine(tmp_path, folder=folder)
    again = ScriptedDecider()
    observer = monitor.A4Observer(
        session=evaluator.session,
        evaluator=evaluator,
        events_path=folder / a4.EVENTS_FILE,
        decide=again,
    )
    result = monitor.guarded_search(
        _Guard(),
        evaluator,
        lambda e, r, **k: loop.run_search(observer.wrap(e), r, **k),
        **args,
    )
    assert result.stop_rule in (loop.STOP_PLATEAU, loop.STOP_BUDGET)
    assert again.asked == []  # the crash trigger has its decision line
    kinds = _kinds(folder)
    assert kinds.count("trigger") == 1 and kinds.count("decision") == 1
    assert kinds.count("applied") == 1 and kinds[-1] == "outcome"
    assert len(evaluator.ledger.rows) > stored


# -- the crash drill (brief step 5) ----------------------------------------------------------------


class _Deadline(EvaluatorStop):
    """The stand-in of the launcher's wall deadline (a resumable stop)."""


def _drilled(tmp_path, monkeypatch, *, decide, after=6, folder=None, stop_at=None):
    """The engine over E1 on FakeHysys with an observer and the drill; ``stop_at`` stops
    the search like the wall deadline once that many rows are stored."""
    _proposals(monkeypatch)
    backend, evaluator, args = _engine(tmp_path, folder=folder)
    pids = []
    observer = monitor.A4Observer(
        session=evaluator.session,
        evaluator=evaluator,
        events_path=evaluator.ledger.folder / a4.EVENTS_FILE,
        decide=decide,
        drill=monitor.CrashDrill(after),
        on_restart=pids.append,
    )

    def search(evaluate, rows, **kwargs):
        def deadline(request):
            if stop_at is not None and len(evaluator.ledger.rows) >= stop_at:
                raise _Deadline("the stand-in wall deadline")
            return evaluate(request)

        return loop.run_search(deadline if stop_at else evaluate, rows, **kwargs)

    return (
        backend,
        evaluator,
        observer,
        pids,
        lambda: monitor.guarded_search(
            _Guard(), evaluator, search, observer=observer, **args
        ),
    )


def _g1_rows(evaluator):
    return [r for r in evaluator.ledger.rows if r.get("g1_events")]


@pytest.mark.parametrize("form", ["unavailable", "cache"])
def test_the_drill_ends_the_own_hysys_once_and_a4_decides_the_crash(
    monkeypatch, tmp_path, form
):
    decider = ScriptedDecider(decision("reset", reset_mode="once"))
    backend, evaluator, observer, pids, run = _drilled(
        tmp_path, monkeypatch, decide=decider
    )
    backend.post_kill = form
    first = evaluator.session.own_pid
    result = run()
    assert result.stop_rule in (loop.STOP_PLATEAU, loop.STOP_BUDGET)
    assert backend.table.killed == [first]  # once, and only the own process
    drills = [
        e for e in _events(evaluator.ledger.folder) if e["event"] == "crash_drill"
    ]
    assert len(drills) == 1 and (drills[0]["pid"], drills[0]["search_rows"]) == (
        first,
        6,
    )
    kinds = _kinds(evaluator.ledger.folder)
    assert kinds.index("crash_drill_ended") == kinds.index("crash_drill") + 1
    ended = _events(evaluator.ledger.folder)[kinds.index("crash_drill_ended")]
    assert ended["pid"] == first and ended["wait_s"] >= 0  # the census saw it gone
    crashed = _g1_rows(evaluator)
    assert len(crashed) == 1 and crashed[0]["gate"]["failure_label"] == "com_error"
    assert crashed[0]["eval_id"] == drills[0]["before_eval_id"]
    events = crashed[0]["g1_events"]
    assert [e["event"] for e in events] == ["crash", "restart"]
    assert events[1]["outcome"] == "reopened" and events[1]["pid"] != first
    assert pids == [events[1]["pid"]]  # the new PID goes to the marker
    assert len(decider.asked) == 1
    trigger, state = decider.asked[0]
    assert trigger.kind == "crash" and crashed[0]["eval_id"] in trigger.eval_ids
    kinds = _kinds(evaluator.ledger.folder)
    assert kinds.count("decision") == 1 and kinds.count("applied") == 1
    assert "outcome" in kinds and "a4_error" not in kinds
    converged_after = [
        r
        for r in evaluator.ledger.rows
        if r["eval_id"] > crashed[0]["eval_id"] and r["gate"]["status"] == "ok"
    ]
    assert converged_after  # the search went on and solved again


def test_a_kill_during_a_pending_gate_read_is_one_crash_that_a4_decides(
    monkeypatch, tmp_path
):
    from sketch2sim.optim import gate

    decider = ScriptedDecider(decision("continue"))
    _proposals(monkeypatch)
    backend, evaluator, args = _engine(tmp_path)
    backend.post_kill = "cache"
    observer = monitor.A4Observer(
        session=evaluator.session,
        evaluator=evaluator,
        events_path=evaluator.ledger.folder / a4.EVENTS_FILE,
        decide=decider,
    )
    real, reads = gate.run_gate, []

    def run_gate(**kwargs):
        if kwargs.get("outcome") is None:
            reads.append(1)
            if len(reads) == 8:  # the gate's read of a later point (a SYNTHETIC kill)
                backend.table.kill(
                    backend.pid, backend.table.processes[backend.pid].started
                )
        return real(**kwargs)

    monkeypatch.setattr(gate, "run_gate", run_gate)
    result = monitor.guarded_search(
        _Guard(),
        evaluator,
        lambda e, r, **k: loop.run_search(e, r, **k),
        observer=observer,
        **args,
    )
    assert result.stop_rule in (loop.STOP_PLATEAU, loop.STOP_BUDGET)
    crashed = _g1_rows(evaluator)
    assert len(crashed) == 1 and crashed[0]["gate"]["failure_label"] == "com_error"
    assert [e["event"] for e in crashed[0]["g1_events"]] == ["crash", "restart"]
    assert len(decider.asked) == 1 and decider.asked[0][0].kind == "crash"


def test_a_resume_after_a_deadline_kills_nothing_and_asks_nothing_twice(
    monkeypatch, tmp_path
):
    decider = ScriptedDecider(decision("continue"))
    backend, evaluator, observer, _, run = _drilled(
        tmp_path, monkeypatch, decide=decider, stop_at=10
    )
    with pytest.raises(_Deadline):
        run()
    folder = evaluator.ledger.folder
    assert len(backend.table.killed) == 1 and len(decider.asked) == 1
    assert "not_decided" not in _kinds(folder)

    again = ScriptedDecider()
    backend, evaluator, observer, _, run = _drilled(
        tmp_path, monkeypatch, decide=again, folder=folder
    )
    result = run()
    assert result.stop_rule in (loop.STOP_PLATEAU, loop.STOP_BUDGET)
    assert backend.table.killed == [] and again.asked == []  # nothing twice
    kinds = _kinds(folder)
    assert kinds.count("crash_drill") == 1 and kinds.count("decision") == 1
    assert len(_g1_rows(evaluator)) == 1


class _Table:
    """A process table whose own process does not end, or whose identity check fails."""

    def __init__(self, *, kill_ok=True):
        from sketch2sim.optim.hysys.processes import Entry

        self.kill_ok, self.entry = kill_ok, Entry(4, 7)
        self.killed = []

    def listed(self):
        return frozenset({11})

    def entries(self, pids):
        return {11: self.entry}

    def kill(self, pid, started):
        self.killed.append(pid)
        return self.kill_ok


@pytest.mark.parametrize("kill_ok", [True, False])
def test_the_drill_is_the_error_exit_when_the_own_process_does_not_end(
    tmp_path, kill_ok
):
    session = FakeSession()
    session.own_pid, session.own_started = 11, 7
    session.processes, session.kill_wait_s = _Table(kill_ok=kill_ok), 3.0
    clock = Clock()
    evaluator = FakeEvaluator(
        [row(i, "screening") for i in range(1, 7)], script=[row(7)]
    )
    observer = _observer(
        tmp_path,
        evaluator,
        session=session,
        drill=monitor.CrashDrill(
            6, clock=clock, sleep=lambda s: setattr(clock, "now", clock.now + s)
        ),
    )
    with pytest.raises(SessionError, match="crash drill"):
        observer.wrap(evaluator.evaluate)(request())
    assert session.processes.killed == [11] and evaluator.calls == []
    assert _kinds(tmp_path) == ["crash_drill"]  # logged before it acted
    if kill_ok:
        assert clock.now >= 3.0


def test_the_drill_waits_for_its_row_count_and_refuses_a_bad_one(tmp_path):
    with pytest.raises(ValueError):
        monitor.CrashDrill(0)
    session = FakeSession()
    session.processes = _Table()
    evaluator = FakeEvaluator(
        [row(i, "screening") for i in range(1, 6)], script=[row(6)]
    )
    observer = _observer(
        tmp_path, evaluator, session=session, drill=monitor.CrashDrill(6)
    )
    observer.wrap(evaluator.evaluate)(request())  # five rows stored: not due
    assert session.processes.killed == [] and _kinds(tmp_path) == []


# -- the check of a run folder (brief step 7) ------------------------------------------------------

PINNED = "stand-in-model"


def _write_lines(path, items):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(i) + "\n" for i in items), encoding="utf-8")


def _record(
    tmp_path, *, drill_at=18, budget=220, morris=17, init=20, after=18, cluster=False
):
    """A stand-in run folder of an agent-driven run as the launcher lays it out:
    ``<run>/search/<id>`` with the ledger, the A4 events and summary and search.json;
    ``<run>/work/<run id>/session_log.jsonl``; ``<run>/agents`` with the pin and the
    call log. Made-up rows: ``morris`` base and Morris rows, then ``init`` rows of the
    initial design and densify rows after them; the drill after ``drill_at`` search
    rows, the crash row, and ``after`` converged rows. By default the base row, 16
    Morris rows and 20 rows of the design (eval_ids 18 to 37) at a budget of 220: the
    drill after 18 stored search rows, so its crash falls on the design's second row
    (eval_id 19), as the launcher places it (amendment 146), and the design's other 18
    rows follow it."""
    run = tmp_path / "run"
    folder = run / "search" / ("a" * 64)

    def origin(i):  # the initial design's rows follow the Morris rows, then densify's
        return "init" if i <= morris + init else "densify"

    rows = [row(1, "base")] + [row(i, "screening") for i in range(2, morris + 1)]
    rows += [row(i, origin(i)) for i in range(morris + 1, drill_at + 1)]
    crash_id = drill_at + 1
    rows.append(row(crash_id, origin(crash_id), crash=True, restart_pid=22))
    rows += [row(crash_id + i, origin(crash_id + i)) for i in range(1, after + 1)]
    window = list(range(crash_id - 9, crash_id + 1))
    tid = a4.trigger_id("crash", window)
    events = [
        {
            "event": "crash_drill",
            "pid": 11,
            "started": 1,
            "before_eval_id": crash_id,
            "search_rows": drill_at,
            "after_rows": drill_at,
            "utc": "2026-12-04T10:00:00+00:00",
        },
        {
            "event": "trigger",
            "trigger_id": tid,
            "kind": "crash",
            "eval_ids": window,
            "at_eval_id": crash_id,
        },
        {
            "event": "decision",
            "trigger_id": tid,
            "kind": "crash",
            "call_id": "c1",
            "action": "continue",
            "source": "llm",
            "fallback_reason": None,
        },
        {"event": "applied", "trigger_id": tid, "kind": "crash", "action": "continue"},
        {"event": "outcome", "trigger_id": tid, "kind": "crash", "rows_after": 10},
    ]
    if cluster:
        cid = a4.trigger_id("cluster", [2, 3, 4])
        events += [
            {"event": "trigger", "trigger_id": cid, "kind": "cluster"},
            {
                "event": "decision",
                "trigger_id": cid,
                "kind": "cluster",
                "call_id": "c2",
                "action": "continue",
                "source": "fallback",
                "fallback_reason": "rejected_3",
            },
            {"event": "applied", "trigger_id": cid, "kind": "cluster"},
        ]
    _write_lines(folder / "evaluations.jsonl", rows)
    _write_lines(folder / a4.EVENTS_FILE, events)
    (folder / a4.SUMMARY_FILE).write_text(
        json.dumps({"format": monitor.SUMMARY_FORMAT, **a4.event_counts(events)}),
        encoding="utf-8",
    )
    (folder / "search.json").write_text(
        json.dumps(
            {"stop_rule": "solve_budget", "stop_limits": {"solve_budget": budget}}
        ),
        encoding="utf-8",
    )
    _write_lines(
        run / "work" / "r1" / "session_log.jsonl",
        [
            {"event": "start", "pid": 11},
            {"event": "restart", "pid": 11, "killed": False},
            {"event": "start", "pid": 22},
        ],
    )
    (run / "agents").mkdir(parents=True)
    (run / "agents" / "model_pin.json").write_text(
        json.dumps({"agents": {"A4": {"model": PINNED}}}), encoding="utf-8"
    )
    _write_lines(
        run / "agents" / "llm_calls.jsonl",
        [
            {"call_id": "c1", "agent": "A4", "try": 1, "outcome": "rejected"},
            {
                "call_id": "c1",
                "agent": "A4",
                "try": 2,
                "outcome": "accepted",
                "live": True,
                "requested_model": PINNED,
            },
        ],
    )
    return run, folder


def _passed(folder):
    return [ok for _, ok, _ in a4.check_a4(folder)]


def test_a_run_folder_that_holds_every_a4_line_passes(tmp_path):
    _, folder = _record(tmp_path)
    lines = a4.check_a4(folder)
    assert [name for name, _, _ in lines][0].startswith("A4 line 1")
    assert all(ok for _, ok, _ in lines), lines
    assert "at search row 18 of a budget of 220" in lines[0][2]
    assert "the drill's row eval_id 19: origin init" in lines[1][2]
    assert "0 other crash rows" in lines[1][2]
    assert "18 converged search rows after the crash row" in lines[5][2]


def test_a_fallback_at_a_cluster_trigger_passes_and_is_counted(tmp_path):
    _, folder = _record(tmp_path, cluster=True)
    lines = a4.check_a4(folder)
    assert all(ok for _, ok, _ in lines), lines
    assert "'cluster: rejected_3': 1" in lines[4][2]


def _edit_lines(path, change):
    items = [json.loads(t) for t in path.read_text("utf-8").splitlines()]
    _write_lines(path, change(items))


def _set_drill(folder, **fields):
    """Change fields of the drill line; a field given as None is taken out."""

    def changed(line):
        line = {**line, **fields}
        return {k: v for k, v in line.items() if v is not None}

    _edit_lines(
        folder / a4.EVENTS_FILE,
        lambda e: [changed(x) if x["event"] == "crash_drill" else x for x in e],
    )


def _crash_without_restart(eval_id):
    """A ledger row with G1's crash and no restart after it."""
    crashed = row(eval_id, crash=True)
    return {**crashed, "g1_events": crashed["g1_events"][:1]}


@pytest.mark.parametrize(
    "line, damage",
    [
        (1, lambda run, folder: _record(run.parent / "x", drill_at=45)),  # after design
        (1, lambda run, folder: _set_drill(folder, search_rows=10)),  # inside Morris
        (
            1,
            lambda run, folder: _edit_lines(
                folder / a4.EVENTS_FILE,
                lambda e: [e[0], *e],  # two drill lines
            ),
        ),
        (1, lambda run, folder: _set_drill(folder, utc=None)),  # no UTC time
        (1, lambda run, folder: _set_drill(folder, pid=True)),  # not a process id
        (2, lambda run, folder: _set_drill(folder, before_eval_id=999)),  # no such row
        (2, lambda run, folder: _set_drill(folder, before_eval_id=True)),  # not an id
        (
            2,  # the drill's row failed with a label that is not a crash's
            lambda run, folder: _edit_lines(
                folder / "evaluations.jsonl",
                lambda rows: [
                    {**r, "gate": {"status": "failed", "failure_label": "column_cap"}}
                    if r["eval_id"] == 19
                    else r
                    for r in rows
                ],
            ),
        ),
        (
            2,  # another crash row, without G1's restart after it
            lambda run, folder: _edit_lines(
                folder / "evaluations.jsonl",
                lambda rows: [*rows, _crash_without_restart(200)],
            ),
        ),
        (
            2,  # the drill's row is not a row of the initial design
            lambda run, folder: _edit_lines(
                folder / "evaluations.jsonl",
                lambda rows: [
                    {**r, "origin": "densify"} if r["eval_id"] == 19 else r
                    for r in rows
                ],
            ),
        ),
        (
            2,  # the crash row is not the next row after the drill
            lambda run, folder: _edit_lines(
                folder / a4.EVENTS_FILE,
                lambda e: [
                    {**x, "before_eval_id": x["before_eval_id"] - 5}
                    if x["event"] == "crash_drill"
                    else x
                    for x in e
                ],
            ),
        ),
        (
            2,  # the crash is not of the process the drill ended
            lambda run, folder: _edit_lines(
                folder / a4.EVENTS_FILE,
                lambda e: [
                    {**x, "pid": 99} if x["event"] == "crash_drill" else x for x in e
                ],
            ),
        ),
        (
            2,  # G1's restart after the crash failed; an earlier restart is not it
            lambda run, folder: _edit_lines(
                folder / "evaluations.jsonl",
                lambda rows: [
                    {
                        **r,
                        "g1_events": [
                            {
                                "event": "restart",
                                "trigger": "session_unavailable",
                                "outcome": "reopened",
                                "pid": 20,
                            },
                            r["g1_events"][0],
                            {**r["g1_events"][1], "outcome": "failed"},
                        ],
                    }
                    if r.get("g1_events")
                    else r
                    for r in rows
                ],
            ),
        ),
        (3, lambda run, folder: (run / "work" / "r1" / "session_log.jsonl").unlink()),
        (
            4,
            lambda run, folder: _edit_lines(
                folder / a4.EVENTS_FILE,
                lambda e: [
                    {**x, "source": "fallback", "fallback_reason": "rejected_3"}
                    if x["event"] == "decision"
                    else x
                    for x in e
                ],
            ),
        ),
        (
            4,
            lambda run, folder: _edit_lines(
                run / "agents" / "llm_calls.jsonl",
                lambda t: [{**x, "live": False} for x in t],
            ),
        ),
        (
            4,
            lambda run, folder: _edit_lines(
                folder / a4.EVENTS_FILE,
                lambda e: [x for x in e if x["event"] != "outcome"],
            ),
        ),
        (
            4,  # A4's action at the drill's trigger was never applied
            lambda run, folder: _edit_lines(
                folder / a4.EVENTS_FILE,
                lambda e: [x for x in e if x["event"] != "applied"],
            ),
        ),
        (
            5,
            lambda run, folder: (folder / a4.SUMMARY_FILE).write_text(
                json.dumps({"errors_by_kind": {"cluster": 1}}), encoding="utf-8"
            ),
        ),
        (6, lambda run, folder: _record(run.parent / "x", after=9)),
        (
            6,
            lambda run, folder: (folder / "search.json").write_text(
                json.dumps({"stop_rule": None, "stop_limits": {"solve_budget": 150}}),
                encoding="utf-8",
            ),
        ),
    ],
)
def test_a_folder_that_breaks_one_a4_line_fails_that_line(tmp_path, line, damage):
    run, folder = _record(tmp_path)
    made = damage(run, folder)
    if isinstance(made, tuple):  # a folder made anew with one change
        run, folder = made
    passed = _passed(folder)
    assert passed[line - 1] is False, a4.check_a4(folder)
    assert sum(not ok for ok in passed) >= 1


def test_a_fallback_at_the_crash_trigger_fails_line_4_only(tmp_path):
    _, folder = _record(tmp_path)
    _edit_lines(
        folder / a4.EVENTS_FILE,
        lambda e: [
            {**x, "source": "fallback", "fallback_reason": "llm_error"}
            if x["event"] == "decision"
            else x
            for x in e
        ],
    )
    events = [json.loads(t) for t in (folder / a4.EVENTS_FILE).read_text().splitlines()]
    (folder / a4.SUMMARY_FILE).write_text(
        json.dumps(a4.event_counts(events)), encoding="utf-8"
    )
    assert _passed(folder) == [True, True, True, False, True, True]


def test_a_baseline_arms_folder_is_read_without_the_engines_record(tmp_path):
    """The random arm (H1) writes no ``search.json``: the budget, which line 1 shows and
    no longer judges (amendment 146), comes from the drill's plan in
    ``paper_summary.json``, and only line 6 needs the engine's stop rule."""
    _, folder = _record(tmp_path)
    (folder / "search.json").unlink()
    lines = a4.check_a4(folder)
    assert [ok for _, ok, _ in lines] == [True, True, True, True, True, False], lines
    assert "a budget of None" in lines[0][2]  # no budget known
    (folder / "paper_summary.json").write_text(
        json.dumps({"crash_drill": {"after_rows": 18, "budget": 220}}), encoding="utf-8"
    )
    lines = a4.check_a4(folder)
    assert [ok for _, ok, _ in lines] == [True, True, True, True, True, False], lines
    assert "a budget of 220" in lines[0][2] and "stop rule None" in lines[5][2]


def test_an_unreadable_search_folder_fails_every_line(tmp_path):
    lines = a4.check_a4(tmp_path / "missing")
    assert len(lines) == 6 and not any(ok for _, ok, _ in lines)


# -- the drill in the initial design, and a natural crash beside it (the advising
# -- session's order of 5 December, about 02:04, on Haochen's word; amendment 146) ----


def _natural_crash(folder, eval_id, *, restart, old_pid, new_pid, source="llm"):
    """A natural crash of HYSYS at the ledger row ``eval_id`` beside the drill's: the
    crash of process ``old_pid`` and, unless ``restart`` is None, G1's restart with that
    outcome (``reopened``: as ``new_pid``, in the row and in the session log), and its
    own crash trigger (window the 10 rows up to it, ``at_eval_id`` the row), decided
    from ``source``, applied, with its outcome; the summary counts every line again."""
    events = [{"event": "crash", "operation": "write", "pid": old_pid}]
    if restart is not None:
        events.append(
            {
                "event": "restart",
                "trigger": "crash",
                "outcome": restart,
                "pid": new_pid,
            }
        )
    _edit_lines(
        folder / "evaluations.jsonl",
        lambda rows: [
            {
                **r,
                "gate": {"status": "failed", "failure_label": "com_error"},
                "g1_events": events,
            }
            if r["eval_id"] == eval_id
            else r
            for r in rows
        ],
    )
    window = list(range(eval_id - 9, eval_id + 1))
    tid = a4.trigger_id("crash", window)
    fallback = None if source == "llm" else "llm_error"
    lines = [
        {
            "event": "trigger",
            "trigger_id": tid,
            "kind": "crash",
            "eval_ids": window,
            "at_eval_id": eval_id,
        },
        {
            "event": "decision",
            "trigger_id": tid,
            "kind": "crash",
            "call_id": "c3",
            "action": "continue",
            "source": source,
            "fallback_reason": fallback,
        },
        {"event": "applied", "trigger_id": tid, "kind": "crash", "action": "continue"},
        {"event": "outcome", "trigger_id": tid, "kind": "crash", "rows_after": 10},
    ]
    _edit_lines(folder / a4.EVENTS_FILE, lambda e: [*e, *lines])
    every = [json.loads(t) for t in (folder / a4.EVENTS_FILE).read_text().splitlines()]
    (folder / a4.SUMMARY_FILE).write_text(
        json.dumps({"format": monitor.SUMMARY_FORMAT, **a4.event_counts(every)}),
        encoding="utf-8",
    )
    if restart == "reopened":
        log = folder.parent.parent / "work" / "r1" / "session_log.jsonl"
        _edit_lines(
            log,
            lambda e: [
                *e,
                {"event": "restart", "pid": old_pid, "killed": False},
                {"event": "start", "pid": new_pid},
            ],
        )


@pytest.mark.parametrize(
    "count, budget, inside",
    [
        (18, 220, True),  # the design's second row; the middle third (74 to 146) gone
        (36, 220, True),  # the design's last row
        (17, 50, False),  # the Morris rows' last count: no row of the design stored
        (37, 60, False),  # the Morris rows and the whole design: the crash after it
    ],
)
def test_line_1_wants_the_drills_count_inside_the_initial_design(
    tmp_path, count, budget, inside
):
    """Line 1 reads the initial design from the ledger's origins: the stored base and
    Morris rows (17) are fewer than the drill's count, and the count is fewer than those
    rows plus the stored rows of the design (17 + 20 = 37). The budget is shown, no
    longer judged: at 50 and at 60 the middle third would hold 17 and 37."""
    _, folder = _record(tmp_path, budget=budget)
    _set_drill(folder, search_rows=count)
    lines = a4.check_a4(folder)
    assert lines[0][1] is inside, lines[0]
    assert "the initial design's 20 rows at row 37" in lines[0][2], lines[0]
    assert [ok for _, ok, _ in lines][1:] == [True] * 5, lines


@pytest.mark.parametrize(
    "restart, passed", [("reopened", True), ("failed", False), (None, False)]
)
def test_line_2_judges_the_drills_row_and_names_another_crash_row(
    tmp_path, restart, passed
):
    """A natural crash on Morris row 10, before the drill, of a process that G1 opened
    before the drill's: its row must show G1's restart reopened too. It is named on
    line 2 in every case; with its restart reopened it fails nothing, and with a failed
    restart or none line 2 fails."""
    _, folder = _record(tmp_path)
    _natural_crash(folder, 10, restart=restart, old_pid=7, new_pid=11)
    lines = a4.check_a4(folder)
    assert lines[1][1] is passed, lines[1]
    named = "1 other crash rows: eval_id 10 (screening, label com_error, restart "
    assert named + f"{restart})" in lines[1][2], lines[1]
    assert [ok for _, ok, _ in lines][2:] == [True] * 4, lines


@pytest.mark.parametrize("source", ["llm", "fallback"])
def test_line_4_takes_the_drills_trigger_by_its_row_beside_a_second_crash(
    tmp_path, source
):
    """A natural crash on the design's row 22, after the drill's, of the process that
    G1 opened after the drill's crash: its crash trigger's window (rows 13 to 22) also
    holds the drill's row 19. Line 4 takes the trigger whose ``at_eval_id`` is the
    drill's row; the other, decided by the model or by the fallback, is counted on line
    5."""
    _, folder = _record(tmp_path)
    _natural_crash(
        folder, 22, restart="reopened", old_pid=22, new_pid=33, source=source
    )
    lines = a4.check_a4(folder)
    assert all(ok for _, ok, _ in lines), lines
    taken = "1 crash triggers at the drill's row; decision continue from llm"
    assert taken in lines[3][2], lines[3]
    assert "eval_id 22 (init, label com_error, restart reopened)" in lines[1][2]
    assert ("'crash: llm_error': 1" in lines[4][2]) is (source == "fallback")


def test_a_trigger_line_that_stands_twice_is_one_trigger_on_line_4(tmp_path):
    """The monitor writes a trigger's line once, also on a resume; should the drill's
    trigger line still stand twice with its one id, it is one trigger, and line 4 takes
    it with its decision."""
    _, folder = _record(tmp_path)
    _edit_lines(folder / a4.EVENTS_FILE, lambda e: [*e[:2], e[1], *e[2:]])
    lines = a4.check_a4(folder)
    assert all(ok for _, ok, _ in lines), lines
    assert "1 crash triggers at the drill's row; decision continue" in lines[3][2]


# -- the replay and the model check without HYSYS, on stand-ins (brief step 9) ----------------


def _stored(tmp_path, rows):
    """A stored search folder: its ledger, the stand-in variables file of the
    evaluator tests, and search.json with a budget."""
    folder = tmp_path / "search"
    _write_lines(folder / "evaluations.jsonl", rows)
    (folder / "variables.json").write_text(json.dumps(cs4_json()), encoding="utf-8")
    (folder / "search.json").write_text(
        json.dumps({"stop_rule": "solve_budget", "stop_limits": {"solve_budget": 40}}),
        encoding="utf-8",
    )
    return folder


FAILURES = [row(1, "base"), _fail(2), _fail(3), _fail(4), row(5, crash=True), row(6)]


def test_the_replay_finds_what_the_observer_finds_and_prints_ids_only(tmp_path, capsys):
    folder = _stored(tmp_path, FAILURES)
    assert a4.main(["--replay", str(folder)]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["triggers"] == {"cluster": 1, "crash": 1}
    assert out["at_eval_ids"] == {"cluster": [4], "crash": [5]}
    evaluator = FakeEvaluator(FAILURES)
    observer = _observer(tmp_path, evaluator, decide=None)
    assert [(t.kind, t.at_eval_id) for t in observer._found] == [
        ("cluster", 4),
        ("crash", 5),
    ]


def test_the_check_command_prints_the_a4_lines(tmp_path, capsys):
    _, folder = _record(tmp_path)
    assert a4.main(["--check", str(folder)]) == 0
    out = json.loads(capsys.readouterr().out)["check_a4"]
    assert len(out) == 6 and all(line["passed"] for line in out)
    (folder / "search.json").write_text(json.dumps({"stop_rule": None}), "utf-8")
    assert a4.main(["--check", str(folder)]) == 1


def test_the_live_check_without_live_prints_its_plan_and_calls_nothing(
    tmp_path, capsys
):
    folder = _stored(tmp_path, FAILURES)
    run = tmp_path / "run"
    harness = FakeHarness()
    code = a4.main(
        ["--live-check", str(folder), "--run-folder", str(run)],
        run_agent=harness.run_agent,
    )
    plan = json.loads(capsys.readouterr().out)
    assert code == 0 and plan["live"] is False and harness.calls == []
    assert plan["windows"] == [
        {"kind": "crash", "rows": 5},
        {"kind": "cluster", "rows": 4},
    ]
    assert plan["calls_at_most"] == 2 and not run.exists()


def test_the_live_check_asks_one_call_per_window_and_prints_no_value(tmp_path, capsys):
    folder = _stored(tmp_path, FAILURES)
    run = tmp_path / "run"
    harness = FakeHarness(
        answer("restart"),  # refused at the crash trigger, fed back
        answer("continue"),
        answer("reset", reset_mode="once"),
    )
    code = a4.main(
        ["--live-check", str(folder), "--run-folder", str(run), "--live"],
        run_agent=harness.run_agent,
    )
    text = capsys.readouterr().out
    report = json.loads(text)
    assert code == 0 and report["calls"] == 2 and len(harness.calls) == 2
    assert [w["kind"] for w in report["windows"]] == ["crash", "cluster"]
    assert all(w["source"] == "llm" for w in report["windows"])
    assert set(report["windows"][0]) == {
        "kind",
        "call_id",
        "source",
        "fallback_reason",
        "tries",
        "answer_fields",
    }
    assert report["windows"][0]["tries"] == 2  # the fake writes no call log
    assert "reset_mode" in report["windows"][1]["answer_fields"]
    assert '"action": ' not in text and '"x": ' not in text  # names, no values
    for call in harness.calls:
        for number in _NUMBER.finditer(call["prompts"][0]):
            value = float(number.group())
            assert value.is_integer() or 0.0 <= value <= 1.0, number.group()


def test_the_live_check_refuses_without_a_window_a_flag_or_a_fresh_folder(
    tmp_path, capsys, monkeypatch
):
    monkeypatch.delenv(a4.LIVE_ENV, raising=False)
    quiet = _stored(tmp_path / "quiet", [row(1, "base"), row(2), row(3)])
    run = tmp_path / "run"
    args = ["--live-check", str(quiet), "--run-folder", str(run), "--live"]
    assert a4.main(args) == 2
    assert "no failure window" in json.loads(capsys.readouterr().out)["refused"]
    folder = _stored(tmp_path, FAILURES)
    args = ["--live-check", str(folder), "--run-folder", str(run), "--live"]
    assert a4.main(args) == 2  # no harness in this tree yet, or the flag is not set
    assert "refused" in json.loads(capsys.readouterr().out)
    (run / "agents").mkdir(parents=True)
    (run / "agents" / "A4_earlier.json").write_text("{}", encoding="utf-8")
    harness = FakeHarness()
    assert a4.main(args, run_agent=harness.run_agent) == 2
    assert "holds an A4 call already" in capsys.readouterr().out
    assert harness.calls == []
    with pytest.raises(SystemExit):
        a4.main([*args, "--windows", "4"])


# -- the review's fixes (2 December) -----------------------------------------------------------


@pytest.mark.parametrize("action", ["reset once", "restart"])
def test_a_trigger_found_at_the_drills_row_is_decided_before_the_drill(
    tmp_path, action
):
    made = (
        decision("reset", reset_mode="once")
        if action == "reset once"
        else decision("restart")
    )
    decider = ScriptedDecider(made, decision("continue"))
    backend, evaluator, observer = _on_e1(
        tmp_path, decider, drill=monitor.CrashDrill(4)
    )
    backend.post_kill = "unavailable"
    folder = evaluator.ledger.folder
    with evaluator:
        evaluate = observer.wrap(evaluator.evaluate)
        evaluate(evaluator.base_request())
        backend.regions = (fake.Region("column_cap", {}),)
        for fraction in (0.4, 0.45, 0.5):  # rows 2 to 4 fail: a cluster at row 4
            assert evaluate(at_fraction(evaluator, fraction)).row["gate"]["status"] == (
                "failed"
            )
        backend.regions = ()
        evaluate(at_fraction(evaluator, 0.55))  # the cluster, then the drill: row 5
        evaluate(at_fraction(evaluator, 0.6))  # the crash trigger, then row 6
    kinds = _kinds(folder)
    assert "apply_failed" not in kinds and "a4_error" not in kinds
    first = kinds.index("crash_drill")
    applied = [i for i, k in enumerate(kinds) if k == "applied"]
    assert applied[0] < first  # the cluster's action met the living HYSYS
    drill = _events(folder)[first]
    crashed = _g1_rows(evaluator)
    assert len(crashed) == 1 and crashed[0]["eval_id"] == drill["before_eval_id"] == 5
    assert crashed[0]["g1_events"][0]["pid"] == drill["pid"]
    assert [t.kind for t, _ in decider.asked] == ["cluster", "crash"]
    assert backend.table.killed == [drill["pid"]]


def test_the_drill_waits_while_hysys_has_gone_already(tmp_path):
    from sketch2sim.optim.hysys.processes import Entry

    session = FakeSession()
    session.own_pid, session.own_started = 11, 7
    session.processes, session.app = _Table(), None
    evaluator = FakeEvaluator(
        [row(i, "screening") for i in range(1, 7)], script=[row(7), row(8), row(9)]
    )
    clock = Clock()
    drill = monitor.CrashDrill(
        6, clock=clock, sleep=lambda s: setattr(clock, "now", clock.now + s)
    )
    observer = _observer(tmp_path, evaluator, session=session, drill=drill)
    evaluate = observer.wrap(evaluator.evaluate)
    evaluate(request())  # no application: G1 restarts at this point; no drill
    session.app = object()
    session.processes.entry = Entry(0, 7)  # the own process has ended already
    evaluate(request())
    waiting = ["crash_drill_waiting"]  # one line while it waits (delta review, nit 6)
    assert session.processes.killed == [] and _kinds(tmp_path) == waiting
    session.processes.entry = Entry(4, 7)  # a running own process: the drill acts
    with pytest.raises(SessionError, match="still runs"):
        evaluate(request())
    assert session.processes.killed == [11]
    assert _kinds(tmp_path) == [*waiting, "crash_drill"]


def test_a_row_that_breaks_the_scan_on_a_resume_is_a_fault_not_a_stop(tmp_path):
    def view(r):
        if r["eval_id"] == 2:
            raise KeyError("a row the view cannot read")
        return r

    evaluator = FakeEvaluator([row(1, "base"), row(2), row(3)], script=[row(4)])
    observer = _observer(tmp_path, evaluator, decide=ScriptedDecider(), view=view)
    assert any("scan of row 2" in p for p in observer.problems)
    observer.wrap(evaluator.evaluate)(request())
    assert len(evaluator.calls) == 1


# -- through A-S1's launcher (brief step 6, on stand-ins) ------------------------------------------
#
# These run A-S1's ``run_search.run`` (its step 7 seam, ``origin/sprint/a-s1-launcher`` at
# e4f8e48) with the agents on: A-S1's stand-ins of A1 to A3 (``StubAgents``), the real
# observer, drill and A4 of this stream, and a fake model (``RecordingHarness``). They
# are skipped where the launcher is not in the tree (this branch before merge 1) and run
# on the integration tree and after the re-cut.


def _through_launcher(
    tmp_path, harness, *, budget, drill_after, failing=(), natural=None
):
    rs = pytest.importorskip("sketch2sim.optim.run_search")
    trs = pytest.importorskip("tests.optim.test_run_search")
    s1 = pytest.importorskip("tests.optim.a_s1_helpers")
    case = trs.Case(tmp_path, budget=budget)
    standin = s1.StandIn(fake.FakeHysys(post_kill="unavailable"))
    backend = standin.backend

    def make_observer(**kwargs):
        observer = monitor.A4Observer(**kwargs)
        # the stand-in's points of the search rows ``failing`` fail (a cluster); before
        # the call of search row ``natural`` its HYSYS ends once by itself (a natural
        # crash, beside the drill's)
        if failing or natural is not None:
            observed = observer.wrap
            ended = []

            def wrap(evaluate):
                inner = observed(evaluate)

                def call(request):
                    n = kwargs["evaluator"].ledger.search_row_count() + 1
                    region = (fake.Region("column_cap", {}),) if n in failing else ()
                    backend.regions = region
                    if n == natural and not ended:
                        ended.append(kill_own(backend))
                    return inner(request)

                return call

            observer.wrap = wrap
        return observer

    hooks = rs.A4Hooks(
        make_observer=make_observer,
        make_drill=monitor.CrashDrill,
        make_decider=lambda ctx: a4.make_decider(
            ctx, run_agent=harness.run_agent, record_outcome=harness.record_outcome
        ),
        stop_type=monitor.A4Stop,
    )

    def make_session(copy_path):
        """A-S1's stand-in session, with the session's own log where ``copy_session``
        writes it (``<run>/work/<run id>/session_log.jsonl``, beside the copy)."""
        session = standin.session(copy_path)
        log = Path(copy_path).parent / "session_log.jsonl"

        def sink(event, fields):
            line = {"at": "stand-in", "event": event, **fields}
            with open(log, "a", encoding="utf-8") as handle:
                handle.write(json.dumps(line, default=str) + "\n")

        session._log_sink = sink
        return session

    on = {**trs.agents_on(trs.StubAgents()), "a4_hooks": hooks}
    code = case.run(
        arm="engine",
        standin=standin,
        make_session=make_session,
        crash_drill_after=drill_after,
        try_of_record=True,
        **on,
    )
    return code, case, case.runs / "cs4_s1_test"


def _h1_shape(tmp_path, monkeypatch, form):
    """H1's shape (arm random, budget 12, the drill after search row 5, the agents
    off) through A-S1's launcher with its own ``copy_session`` (the ``CopySession`` that
    checks the copy's hash before each open, with the session's own log) over the fake
    backend; from the scratch test of the review of H1's path (2 December)."""
    rs = pytest.importorskip("sketch2sim.optim.run_search")
    pb = pytest.importorskip("sketch2sim.optim.plain_base")
    trs = pytest.importorskip("tests.optim.test_run_search")
    s1 = pytest.importorskip("tests.optim.a_s1_helpers")
    case = trs.Case(tmp_path, budget=12)
    backend = fake.FakeHysys(post_kill=form)
    standin = s1.StandIn(backend)
    base = pb.check_folder(case.base)
    markers = []
    real_close = rs.LightGate.close

    def close(self, *args, **kwargs):  # the marker's text as the run leaves it
        # every argument passes through (A-S1's close(left_behind=...) since bc1d5d7)
        if self.marker.is_file():
            markers.append(self.marker.read_text(encoding="utf-8"))
        return real_close(self, *args, **kwargs)

    monkeypatch.setattr(rs.LightGate, "close", close)

    def make_session(copy_path):
        backend.add_case(str(copy_path))
        return rs.copy_session(
            copy_path,
            base.base_sha256,
            Path(copy_path).parent / "session_log.jsonl",
            processes=backend.table,
            dispatch=backend.dispatch,
            sleep=backend.clock.sleep,
            clock=backend.clock,
            timer=backend.clock.timer,
            poll_s=1.0,
        )

    def run(**kwargs):
        return case.run(
            arm="random",
            crash_drill_after=5,
            standin=standin,
            make_session=make_session,
            hv_frame=case.frame,
            **kwargs,
        )

    return case, backend, markers, run


@pytest.mark.parametrize("form", ["cache", "unavailable", "lookup"])
def test_h1s_shape_through_the_launchers_own_session(tmp_path, monkeypatch, form):
    case, backend, markers, run = _h1_shape(tmp_path, monkeypatch, form)
    assert run() == 0, case.output
    lines = a4.check_a4(case.search_dir(), run_folder=case.runs / "cs4_s1_test")
    assert [ok for _, ok, _ in lines][:3] == [True, True, True], lines
    assert "the drill saw it end after" in lines[2][2]
    events = _events(case.search_dir())
    [drill] = [e for e in events if e["event"] == "crash_drill"]
    [ended] = [e for e in events if e["event"] == "crash_drill_ended"]
    assert ended["pid"] == drill["pid"] and backend.table.killed == [drill["pid"]]
    assert markers and markers[0].count("- hysys_pid: ") == 2  # the first, G1's restart
    assert [p for p, e in backend.table.processes.items() if e.threads >= 1] == []


@pytest.mark.parametrize("minutes", [3.0, 4.0])
def test_h1_resumed_after_its_deadline_kills_nothing_more(
    tmp_path, monkeypatch, minutes
):
    import itertools

    case, backend, markers, run = _h1_shape(tmp_path, monkeypatch, "cache")
    ticks = itertools.count(0.0, 10.0)  # every reading of the wall clock 10 s later
    assert run(wall=lambda: next(ticks), deadline_min=minutes) == 6, case.output
    assert run() == 0, case.output  # the same command again
    kinds = _kinds(case.search_dir())
    assert kinds.count("crash_drill") == 1 and len(backend.table.killed) == 1
    crashed = [r for r in case.rows() if r.get("g1_events")]
    assert len(crashed) == 1
    assert crashed[0]["g1_events"][-1]["outcome"] == "reopened"
    assert [p for p, e in backend.table.processes.items() if e.threads >= 1] == []


DESIGN_ROW_2 = 8
"""The drill's count on the launcher's stand-in (budget 36: the base row, 6 Morris rows,
3 rows of the initial design): 2 + the Morris rows, so the crash falls on the design's
second row, as the launcher places it (amendment 146)."""


def test_the_switch_ends_a_run_whose_crash_the_model_did_not_decide(tmp_path):
    bad = answer("restart")  # never offered at a crash trigger: refused three times
    harness = RecordingHarness(bad, bad, bad)
    code, case, run = _through_launcher(
        tmp_path, harness, budget=36, drill_after=DESIGN_ROW_2
    )
    assert code == 10, case.output  # A4's stop: resumable, not a run of record
    ended = case.manifest()["invocations"][-1]["ended"]
    assert ended == (
        "stop: A4: crash trigger not decided by the model: fallback: rejected_3; "
        "resumable"
    )
    rows = case.rows()
    assert rows[-1].get("g1_events")  # nothing was solved after the crash row
    lines = a4.check_a4(case.search_dir(), run_folder=run)
    assert [ok for _, ok, _ in lines] == [True, True, True, False, True, False]


def test_a_fallback_at_a_cluster_does_not_end_a_switched_run(tmp_path):
    bad = answer("restart", reason="")
    # the drill's crash on the design's second row comes first, the cluster after it
    harness = RecordingHarness(answer("continue"), bad, bad, bad)
    code, case, run = _through_launcher(
        tmp_path, harness, budget=36, drill_after=DESIGN_ROW_2, failing=(15, 16, 17)
    )
    assert code == 0, case.output
    lines = a4.check_a4(case.search_dir(), run_folder=run)
    assert [ok for _, ok, _ in lines] == [True, True, True, False, True, True], lines
    assert "'cluster: rejected_3': 1" in lines[4][2]


NATURAL_ROW = 21
"""A natural crash on the launcher's stand-in: its HYSYS ends by itself before search row
21, after the drill's crash (search row 9) and the 10 rows that watch its outcome."""


def test_a_natural_crash_beside_the_drill_does_not_end_a_switched_run(tmp_path):
    """Amendment 155, 155.3, item 2 (failing first): through the launcher's stand-in, a
    crash that HYSYS suffers of itself after the drill's, which the model does not decide
    (three answers refused, so the fallback), lets the try of record go on to exit 0; the
    check names its row on line 2 and counts its fallback on line 5."""
    bad = answer("restart")  # never offered at a crash trigger: refused three times
    harness = RecordingHarness(answer("continue"), bad, bad, bad)
    code, case, run = _through_launcher(
        tmp_path, harness, budget=36, drill_after=DESIGN_ROW_2, natural=NATURAL_ROW
    )
    assert code == 0, case.output
    crashed = [r for r in case.rows() if r.get("g1_events")]
    assert len(crashed) == 2  # the drill's and the natural one, each with its restart
    events = _events(case.search_dir())
    [drill] = [e for e in events if e["event"] == "crash_drill"]
    assert crashed[0]["eval_id"] == drill["before_eval_id"]
    lines = a4.check_a4(case.search_dir(), run_folder=run)
    assert [ok for _, ok, _ in lines] == [True, True, True, False, True, True], lines
    assert f"1 other crash rows: eval_id {crashed[1]['eval_id']} (" in lines[1][2]
    assert lines[1][2].endswith("restart reopened)"), lines[1][2]
    assert "'crash: rejected_3': 1" in lines[4][2]


# -- tier 2: the bound shrink before the Morris-to-Sobol boundary (brief step 10) ---------


def _edits(folder, *lines):
    folder.mkdir(parents=True, exist_ok=True)
    (folder / loop.SPEC_EDITS).write_text(
        "".join(json.dumps(x) + "\n" for x in lines), encoding="utf-8"
    )
    return SearchRecord(folder)


def _shrink(variable_id="x", new_u=(0.25, 0.75)):
    return {
        "edit_id": f"t:{variable_id}",
        "variable_id": variable_id,
        "old_u": [0.0, 1.0],
        "new_u": list(new_u),
        "boundary": "after_screening",
    }


def test_the_engine_reads_the_shrinks_and_keeps_the_exact_ends(tmp_path):
    assert a4.SPEC_EDITS_FILE == loop.SPEC_EDITS  # one file name on both sides
    spec = _port().spec  # x, y, z on [0, 1], base 0.5
    assert loop._spec_edits(SearchRecord(None)) == ()
    assert loop._shrunk(spec, ()) is spec
    record = _edits(
        tmp_path / "a", _shrink("x", (0.25, 0.75)), _shrink("y", (0.0, 0.6))
    )
    shrunk = loop._shrunk(spec, loop._spec_edits(record))
    bounds = {c.id: (c.lower, c.upper) for c in shrunk.candidates}
    assert bounds == {"x": (0.25, 0.75), "y": (0.0, 0.6), "z": (0.0, 1.0)}
    assert shrunk.held == spec.held and shrunk.searched == spec.searched
    for bad in (
        [_shrink("x", (0.75, 0.25))],
        [_shrink("x", (-0.1, 0.5))],
        [{**_shrink(), "boundary": "later"}],
        [_shrink("x"), _shrink("x")],
    ):
        with pytest.raises(ConfigError):
            loop._spec_edits(_edits(tmp_path / str(len(str(bad))), *bad))
    with pytest.raises(ConfigError, match="not candidates"):
        loop._shrunk(spec, loop._spec_edits(_edits(tmp_path / "w", _shrink("w"))))


def test_the_shrink_is_offered_and_written_only_before_the_boundary(tmp_path):
    rows = [row(1, "base")] + [row(i, "screening") for i in range(2, 5)]
    script = [_fail(5, "screening"), _fail(6, "screening"), _fail(7, "screening")]
    evaluator = FakeEvaluator(rows, script=[*script, row(8, "screening")])
    harness = FakeHarness(
        answer("shrink_bound", variable_id="a", new_lower_u=0.3, new_upper_u=0.8)
    )
    decide = a4.make_decider("ctx", run_agent=harness.run_agent)
    observer = _observer(tmp_path, evaluator, decide=decide, menu_tier=2)
    _run(observer, evaluator, 4)
    edits = [
        json.loads(t)
        for t in (tmp_path / a4.SPEC_EDITS_FILE).read_text("utf-8").splitlines()
    ]
    assert [(e["variable_id"], e["new_u"]) for e in edits] == [("a", [0.3, 0.8])]
    assert edits[0]["boundary"] == "after_screening" and edits[0]["source"] == "llm"
    applied = [e for e in _events(tmp_path) if e["event"] == "applied"]
    assert applied[0]["detail"] == {"variable_id": "a", "new_u": [0.3, 0.8]}
    assert a4.shrunk_ids(tmp_path) == ("a",)
    assert "shrink_bound" in harness.calls[0]["prompts"][0]
    # once E4 is chosen the shrink is no longer offered, and not written if asked for
    (tmp_path / "search.json").write_text(json.dumps({"e4": {}}), encoding="utf-8")
    trigger = a4.Trigger("cluster", (5, 6, 7), 7)
    state = observer.state(trigger)
    assert not state.before_boundary and state.shrunk == ("a",)
    assert "shrink_bound" not in a4.available_actions(trigger, state)
    late = decision("shrink_bound", variable_id="b", new_lower_u=0.2, new_upper_u=0.9)
    observer._apply_shrink(trigger, late)
    assert a4.shrunk_ids(tmp_path) == ("a",)
    assert _events(tmp_path)[-1]["event"] == "a4_error"
    assert "boundary has passed" in _events(tmp_path)[-1]["error"]


def test_a_shrink_during_the_morris_rows_holds_for_every_later_phase(
    monkeypatch, tmp_path
):
    _proposals(monkeypatch)
    backend, evaluator, args = _engine(tmp_path)
    folder = evaluator.ledger.folder
    variable = next(
        v
        for v in evaluator._variables.variables
        if v.opposed_by and v.class_ != "hard" and v.numeric_bounds()
    )
    lower, upper = variable.numeric_bounds()
    base_u = (variable.initial - lower) / (upper - lower)
    new_u = (0.4 * base_u, base_u + 0.6 * (1 - base_u))  # 0.6 of the width kept
    harness = FakeHarness(
        answer(
            "shrink_bound",
            variable_id=variable.id,
            new_lower_u=new_u[0],
            new_upper_u=new_u[1],
        )
    )
    observer = monitor.A4Observer(
        session=evaluator.session,
        evaluator=evaluator,
        events_path=folder / a4.EVENTS_FILE,
        decide=a4.make_decider("ctx", run_agent=harness.run_agent),
        menu_tier=2,
    )

    def keep_all(result, spec):  # A2's stand-in: every searched candidate kept
        return E4Fields(tuple(spec.searched), {}, "llm", {"kept": "A2: all (test)"})

    def search(evaluate, rows, **kwargs):
        def failing(request):  # search rows 3 to 5 fail: a cluster in the Morris rows
            n = evaluator.ledger.search_row_count() + 1
            backend.regions = (fake.Region("column_cap", {}),) if 3 <= n <= 5 else ()
            return evaluate(request)

        return loop.run_search(failing, rows, **kwargs)

    result = monitor.guarded_search(
        _Guard(), evaluator, search, observer=observer, e4_chooser=keep_all, **args
    )
    assert result.stop_rule in (loop.STOP_PLATEAU, loop.STOP_BUDGET)
    assert a4.shrunk_ids(folder) == (variable.id,)
    assert observer._found[0].kind == "cluster"  # the failures of the Morris rows
    lo = lower + new_u[0] * (upper - lower)
    hi = lower + new_u[1] * (upper - lower)
    later = [
        r
        for r in evaluator.ledger.rows
        if r["origin"] in ("init", "backbone", "densify")
    ]
    assert later and all(lo <= r["x"][variable.id] <= hi for r in later)
    assert len({r["x"][variable.id] for r in later}) > 1  # still searched
    # F1's replay (inspect_search_history) reads the same file, and needs it
    history = loop.inspect_search_history(
        SearchRecord(folder),
        args["spec"],
        args["settings"],
        base_case_id=args["base_case_id"],
        search_identity=args["search_identity"],
        settings_sha256=args["settings_sha256"],
    )
    assert history.stop_rule == result.stop_rule
    (folder / loop.SPEC_EDITS).rename(folder / "spec_edits.moved")
    with pytest.raises(ConfigError, match="differs from the bound shrinks that E4"):
        loop.inspect_search_history(
            SearchRecord(folder),
            args["spec"],
            args["settings"],
            base_case_id=args["base_case_id"],
            search_identity=args["search_identity"],
            settings_sha256=args["settings_sha256"],
        )


def test_by_default_the_observer_offers_tier_1_only(tmp_path):
    rows = [row(1, "base")] + [row(i, "screening") for i in range(2, 5)]
    script = [_fail(5, "screening"), _fail(6, "screening"), _fail(7, "screening")]
    evaluator = FakeEvaluator(rows, script=[*script, row(8, "screening")])
    shrink = answer("shrink_bound", variable_id="a", new_lower_u=0.3, new_upper_u=0.8)
    harness = FakeHarness(shrink, shrink, shrink)
    observer = _observer(
        tmp_path, evaluator, decide=a4.make_decider("ctx", run_agent=harness.run_agent)
    )
    _run(observer, evaluator, 4)
    assert "shrink_bound" not in harness.calls[0]["prompts"][0].split("Actions you")[1]
    assert harness.calls[0]["outcomes"] == ["rejected"] * 3  # not offered: refused
    assert not (tmp_path / a4.SPEC_EDITS_FILE).exists()
    with pytest.raises(ValueError, match="menu_tier"):
        _observer(tmp_path / "x", FakeEvaluator(), menu_tier=3)


# -- the delta review's fixes (2 December, afternoon): should-fix 1 and 2, nit 3 ------------


def test_the_model_check_shows_the_tier_1_menu_of_a_run(tmp_path, capsys):
    """Should-fix 1: the model check L4 (``--live-check``) shows A4 the menu of a run as
    it is reviewed, tier 1: a cluster before the Morris-to-Sobol boundary lists no bound
    shrink, and a shrink asked for is refused and fed back, never accepted."""
    from sketch2sim.optim.variables import load_variables

    rows = [row(1, "base"), *(_fail(i, "screening") for i in (2, 3, 4))]
    folder = _stored(tmp_path, [*rows, row(5, "screening")])
    (trigger,) = a4.replay(folder)
    assert trigger.kind == "cluster" and trigger.at_eval_id == 4
    variables = load_variables(folder / "variables.json")
    state = a4.stored_state(trigger, rows, variables, 40)
    assert state.before_boundary and state.tier == 1
    assert "shrink_bound" not in a4.available_actions(trigger, state)
    name = state.variables[0].id
    shrink = answer("shrink_bound", variable_id=name, new_lower_u=0.0, new_upper_u=0.9)
    harness = FakeHarness(shrink, answer("continue"))
    args = ["--live-check", str(folder), "--run-folder", str(tmp_path / "run"), "--live"]
    assert a4.main(args, run_agent=harness.run_agent) == 0
    (call,) = harness.calls
    assert "shrink_bound" not in call["prompts"][0].split("Actions you")[1]
    assert call["outcomes"] == ["rejected", "accepted"]
    assert "shrink_bound is not offered in this run" in call["prompts"][1]
    assert json.loads(capsys.readouterr().out)["windows"][0]["source"] == "llm"


def _cut_after_sobol(port, n):
    """E1's port that stops the process at the Sobol point after the n-th (E4 is
    stored by then)."""
    seen = []

    def evaluate(request):
        if request.origin == "init":
            seen.append(request)
            if len(seen) > n:
                raise _PowerCut(f"stopped after {n} Sobol points")
        return port.evaluate(request)

    return evaluate


@pytest.mark.parametrize("shrunk_at_e4", [False, True])
def test_a_change_of_the_shrinks_after_e4_is_refused_never_applied(
    monkeypatch, tmp_path, shrunk_at_e4
):
    """Should-fix 2: the bound shrinks that E4 applied are frozen with it in
    ``search.json`` (the SHA-256 of ``spec_edits.jsonl``, only when there is one); a line
    appended or the file removed before a resume is refused (``ConfigError``) before
    anything is written, on the resume and in F1's replay, so that the later rows never
    mix two boxes."""
    port, folder = _port(), tmp_path
    if shrunk_at_e4:
        _edits(folder, _shrink("x", (0.25, 0.75)))
    with pytest.raises(_PowerCut):
        dispatch(
            port,
            SearchRecord(folder),
            HOOK_SETTINGS,
            evaluate=_cut_after_sobol(port, 2),  # of 3 Sobol points (two kept)
            e4_chooser=_Chooser(CHOSEN),  # x and y kept, z held
        )
    stored = _search_json(folder)
    assert "e4" in stored and stored["stop_rule"] is None
    if shrunk_at_e4:
        frozen = (folder / loop.SPEC_EDITS).read_bytes()
        assert stored[loop.SPEC_EDITS_SHA256] == hashlib.sha256(frozen).hexdigest()
    else:
        assert loop.SPEC_EDITS_SHA256 not in stored  # nothing new without a shrink
    with open(folder / loop.SPEC_EDITS, "a", encoding="utf-8") as handle:
        handle.write(json.dumps(_shrink("y", (0.0, 0.6))) + "\n")  # after E4
    args = settings_for(port, HOOK_SETTINGS)
    before = bytes_in(folder)
    _proposals(monkeypatch)
    with pytest.raises(ConfigError, match="spec_edits.jsonl"):
        dispatch(port, SearchRecord(folder), HOOK_SETTINGS, clock=lambda: 0.0)
    with pytest.raises(ConfigError, match="spec_edits.jsonl"):
        loop.inspect_search_history(
            SearchRecord(folder),
            args["spec"],
            args["settings"],
            base_case_id=args["base_case_id"],
            search_identity=args["search_identity"],
            settings_sha256=args["settings_sha256"],
        )
    assert bytes_in(folder) == before  # the refused resume wrote nothing
    (folder / loop.SPEC_EDITS).unlink()
    if shrunk_at_e4:
        with pytest.raises(ConfigError, match="spec_edits.jsonl"):
            dispatch(port, SearchRecord(folder), HOOK_SETTINGS, clock=lambda: 0.0)
        (folder / loop.SPEC_EDITS).write_bytes(frozen)  # as E4 applied it
    result = dispatch(port, SearchRecord(folder), HOOK_SETTINGS, clock=lambda: 0.0)
    assert result.entered and result.stop_rule in (loop.STOP_PLATEAU, loop.STOP_BUDGET)
    later = [r["x"] for r in port.rows if r["origin"] in LATER]
    assert later and {x["z"] for x in later} == {0.5}  # dropped at E4: held
    if shrunk_at_e4:
        assert all(0.25 <= x["x"] <= 0.75 for x in later)
    assert len({x["y"] for x in later}) > 1  # the unshrunk variable still ranges


def test_the_engine_checks_the_width_and_the_base_of_a_shrink(tmp_path):
    """Should-fix 2: the engine checks again what A4's check holds and the spec can
    tell: at least half of the width kept, the base point strictly inside (a variable's
    class is not in the spec; A4's check refuses a hard one)."""
    assert loop.SHRINK_MIN_WIDTH == a4.MIN_SHRUNK_WIDTH  # one rule on both sides
    spec = _port().spec  # x, y, z on [0, 1], base 0.5
    for n, (new_u, refusal) in enumerate(
        (
            ((0.2, 0.6), "at least 0.5 of its width"),
            ((0.5, 1.0), "the base point strictly inside"),
            ((0.0, 0.5), "the base point strictly inside"),
        )
    ):
        record = _edits(tmp_path / str(n), _shrink("x", new_u))
        with pytest.raises(ConfigError, match=refusal):
            loop._shrunk(spec, loop._spec_edits(record))
    record = _edits(tmp_path / "ok", _shrink("x", (0.1, 0.65)))
    shrunk = loop._shrunk(spec, loop._spec_edits(record))
    assert (shrunk.candidates[0].lower, shrunk.candidates[0].upper) == (0.1, 0.65)


def test_the_drill_waits_while_the_start_time_of_the_own_process_cannot_be_read(
    tmp_path,
):
    """Nit 3: the drill acts only on a census that shows the own process running with
    the own start time; a running process whose start time cannot be read is not told
    apart, so the drill ends nothing and waits for a later call (the identity-checked
    kill would refuse it, and the run would end in the error exit); while it waits it
    writes only its one waiting line (nit 6)."""
    from sketch2sim.optim.hysys.processes import Entry

    session = FakeSession()
    session.own_pid, session.own_started = 11, 7
    session.processes, session.kill_wait_s = _Table(kill_ok=False), 3.0
    session.processes.entry = Entry(4, None)  # running; no start time read
    evaluator = FakeEvaluator(
        [row(i, "screening") for i in range(1, 7)], script=[row(7), row(8), row(9)]
    )
    clock = Clock()
    drill = monitor.CrashDrill(
        6, clock=clock, sleep=lambda s: setattr(clock, "now", clock.now + s)
    )
    observer = _observer(tmp_path, evaluator, session=session, drill=drill)
    evaluate = observer.wrap(evaluator.evaluate)
    evaluate(request())  # not told apart: the point is solved, nothing is ended
    waiting = ["crash_drill_waiting"]
    assert session.processes.killed == [] and _kinds(tmp_path) == waiting
    assert len(evaluator.calls) == 1
    session.processes.entry = Entry(4, 8)  # another process's start time: not its own
    evaluate(request())
    assert session.processes.killed == [] and _kinds(tmp_path) == waiting
    session.processes.entry = Entry(4, 7)  # the own process, told apart: the drill acts
    with pytest.raises(SessionError, match="crash drill"):
        evaluate(request())
    assert session.processes.killed == [11]
    assert _kinds(tmp_path) == [*waiting, "crash_drill"]


# -- the delta review's other findings, fixed once (2 December, afternoon) ------------------


def test_tier_1_reads_no_record_of_the_search_folder_for_the_state(tmp_path):
    """Nit 4: on the default tier 1 the observer builds A4's state without reading
    ``search.json`` or ``spec_edits.jsonl``, so an unreadable one cannot turn a crash
    trigger into an ``a4_error``; on tier 2 it reads both."""
    (tmp_path / "search.json").write_text("{not json", encoding="utf-8")
    (tmp_path / a4.SPEC_EDITS_FILE).write_text("{not json\n", encoding="utf-8")
    trigger = a4.Trigger("crash", (1, 2), 2)
    state = _observer(tmp_path, FakeEvaluator()).state(trigger)
    assert state.tier == 1 and state.shrunk == () and state.before_boundary is False
    with pytest.raises(ValueError):
        _observer(tmp_path, FakeEvaluator(), menu_tier=2).state(trigger)


def test_a_shrink_is_offered_only_for_a_classed_variable_with_its_base_inside():
    """Nit 5: the bound shrink is offered for a searched variable of class guess or
    heuristic whose base point lies strictly inside its interval; a variable of unset
    class is neither offered nor accepted."""
    views = (
        a4.VariableView("a", "C", "guess", 0.0, 10.0, 5.0, True),
        a4.VariableView("u", "-", None, 0.0, 1.0, 0.5, True),
        a4.VariableView("e", "-", "heuristic", 0.0, 1.0, 1.0, True),
        a4.VariableView("h", "-", "hard", 0.0, 1.0, 0.5, True),
    )
    state = _state(CLUSTER, variables=views, **TIER2)
    offered = a4.available_actions(CLUSTER, state)["shrink_bound"]["variable_id"]
    assert offered == ["a"]
    unset = answer("shrink_bound", variable_id="u", new_lower_u=0.1, new_upper_u=0.9)
    made, problems = a4.validate(unset, CLUSTER, state)
    assert made is None and any("u has no class" in p for p in problems), problems
    edge = answer("shrink_bound", variable_id="e", new_lower_u=0.1, new_upper_u=0.9)
    assert a4.validate(edge, CLUSTER, state)[0] is None
    only_edge = _state(CLUSTER, variables=views[2:3], **TIER2)
    assert "shrink_bound" not in a4.available_actions(CLUSTER, only_edge)


def test_a_waiting_drill_writes_one_line_with_its_reason(tmp_path):
    """Nit 6: a drill that is due but waits writes one ``crash_drill_waiting`` line with
    its reason (once per search folder), so that a run whose drill never acts shows
    why; the drill then acts as before, and the summary holds the line."""
    from sketch2sim.optim.hysys.processes import Entry

    session = FakeSession()
    session.own_pid, session.own_started = 11, 7
    session.processes, session.app = _Table(), None
    evaluator = FakeEvaluator(
        [row(i, "screening") for i in range(1, 7)], script=[row(7), row(8), row(9)]
    )
    clock = Clock()
    drill = monitor.CrashDrill(
        6, clock=clock, sleep=lambda s: setattr(clock, "now", clock.now + s)
    )
    observer = _observer(tmp_path, evaluator, session=session, drill=drill)
    evaluate = observer.wrap(evaluator.evaluate)
    evaluate(request())  # no application: HYSYS has gone already
    session.app = object()
    session.processes.entry = Entry(4, None)  # running; its start time cannot be read
    evaluate(request())
    assert session.processes.killed == [] and _kinds(tmp_path) == ["crash_drill_waiting"]
    (waiting,) = _events(tmp_path)
    assert waiting["search_rows"] == 6 and "has gone already" in waiting["reason"]
    session.processes.entry = Entry(4, 7)
    with pytest.raises(SessionError, match="still runs"):
        evaluate(request())
    assert _kinds(tmp_path) == ["crash_drill_waiting", "crash_drill"]
    observer.close(search_returned=False)
    summary = json.loads((tmp_path / a4.SUMMARY_FILE).read_text("utf-8"))
    assert summary["drill_waiting"]["reason"] == waiting["reason"]
    assert summary["menu_tier"] == 1


def test_a_malformed_record_fails_every_line_of_the_check_instead_of_raising(tmp_path):
    """Nit 8: ``check_a4`` reads the budget inside its guard, so a malformed record
    gives six failed lines with the reason, never an exception in the check command."""
    _, folder = _record(tmp_path)
    (folder / "search.json").write_text(json.dumps({"stop_rule": None}), "utf-8")
    (folder / "optimizer_config.json").write_text("{broken", encoding="utf-8")
    lines = a4.check_a4(folder)
    assert len(lines) == 6 and not any(ok for _, ok, _ in lines)
    assert all("cannot be read" in text for _, _, text in lines)
    (folder / "search.json").write_text("[]", encoding="utf-8")
    assert not any(ok for _, ok, _ in a4.check_a4(folder))


def test_the_live_check_reads_a_random_arms_search_folder(tmp_path, capsys):
    """The model check L4 reads a search folder without the engine's record (a random
    arm's, as the crash-only smoke H1 wrote it): the budget comes from the drill's plan
    in ``paper_summary.json``, as in ``check_a4``, and the crash window is asked."""
    folder = _stored(tmp_path, FAILURES)
    (folder / "search.json").unlink()
    (folder / "paper_summary.json").write_text(
        json.dumps({"crash_drill": {"after_rows": 3, "budget": 12}}), encoding="utf-8"
    )
    run = tmp_path / "run"
    harness = FakeHarness(answer("continue"))
    args = ["--live-check", str(folder), "--run-folder", str(run), "--windows", "1"]
    assert a4.main(args, run_agent=harness.run_agent) == 0
    assert json.loads(capsys.readouterr().out)["windows"] == [{"kind": "crash", "rows": 5}]
    assert a4.main([*args, "--live"], run_agent=harness.run_agent) == 0
    (call,) = harness.calls
    assert "Search rows: 5 used of 12 (7 left)" in call["prompts"][0]
    assert json.loads(capsys.readouterr().out)["windows"][0]["source"] == "llm"


# -- the review of the crash smoke's path (2 December, afternoon) --------------------------


def test_reset_once_closes_the_case_under_the_sessions_deadline(tmp_path):
    """Review of the crash smoke's path, finding 2: ``reset once`` closes the case under
    the session's own deadline (``open_timeout_s``), so a ``Close`` that never returns
    ends the run's own HYSYS at that deadline and the error passes through (the guard's
    exit), logged ``apply_failed``; before, it waited with no limit and the run hung."""
    from sketch2sim.optim.hysys import SessionTimeout

    decider = ScriptedDecider(decision("reset", reset_mode="once"))
    backend, evaluator, observer = _on_e1(tmp_path, decider)
    with evaluator:
        evaluate = observer.wrap(evaluator.evaluate)
        evaluate(evaluator.base_request())
        evaluate(at_fraction(evaluator, 0.4))
        own = evaluator.session.own_pid
        _pending_cluster(observer, evaluator)
        backend.stall = "simulation_case.Close"  # the close never returns by itself
        try:
            with pytest.raises(SessionTimeout):
                evaluate(at_fraction(evaluator, 0.5))
        finally:
            backend.stall = None
        assert backend.table.killed == [own]  # only the run's own process, by its id
    failed = [e for e in _events(evaluator.ledger.folder) if e["event"] == "apply_failed"]
    assert len(failed) == 1 and failed[0]["error_class"] == "SessionTimeout"


def test_a_random_arms_rows_are_not_called_sobol_in_the_prompt():
    """Review of the crash smoke's path, nit 5: the origin ``init`` is the initial
    design, Sobol points in the engine and random points in the random arm, so A4 is
    shown "initial design", never a Sobol design that a random arm does not have."""
    assert monitor.PHASES["init"] == "initial design (Sobol or random points)"


# -- phase 3 after a backbone run that ended on an unresolved identity (2 Dec, 20:54) ----
#
# The advising session's word of 2 December, about 20:54: the search goes on to phase 3
# when the only backbone runs that did not complete ended on
# ``numerical_identity_unresolved``; a run that ended for any other reason, a cap held for
# review among them, still stops the search before phase 3, as before. ``search.json``
# names those runs under ``loop.DENSIFY_AFTER_UNRESOLVED``. The caller opts in
# (``densify_after_unresolved``); without it every caller keeps the old stop (the frozen
# VehicleSafety harness and its test pin it), and a resume follows the stored record.


def _scripted_densify(monkeypatch):
    """Scripted densify proposals inside the unit box, drawn from the engine's own seed of
    each densify index, so that a resume proposes the same points (no acquisition model:
    at the acquisition time measured on machine A, about 2 minutes a row, amendment
    21B.2, the real model would take hours for the rehearsal's 92 rows)."""

    def proposal(self, rows, centre, region, frame, required, seed):
        u = 0.2 + 0.6 * ((seed % 9973) / 9973)
        return self.space.x_from_unit([u] * len(self.space.kept)), {}

    monkeypatch.setattr(loop._FourPhaseSearch, "_proposal", proposal)


def _ending(monkeypatch, endings):
    """``backbone._solve`` as built, except for the subproblems (0-based, in the
    backbone's order) in ``endings``: after the real solve, "unresolved" raises the
    backbone's own ``_UnknownPoint`` (as a re-read that it cannot tie to one measured row
    does), and any other text becomes the run's reason. A replay ends the same way.
    Returns the names of the runs that reached the solver."""
    from sketch2sim.optim.engine import backbone

    real, seen = backbone._solve, []

    def solve(evaluate, space, subproblem, run, archive, checkpoints, **options):
        names = ["min " + o.id + " (augmented)" for o in space.spec.objectives] + [
            "min OpEx under CapEx cap",
            "min OpEx under CapEx and CO2e caps",
        ]
        index = names.index(run.name)
        seen.append(run.name)
        real(evaluate, space, subproblem, run, archive, checkpoints, **options)
        if endings.get(index) in ("unresolved", "unauthenticated"):
            why = (
                "a stand-in of this test"
                if endings[index] == "unresolved"
                else "unauthenticated source for the constraint reread"
            )
            raise backbone._UnknownPoint(
                backbone.NumericalIdentity("constraint", (0.0, 1.0, 0.5), (7, 9), why)
            )
        if index in endings:
            run.reason = endings[index]

    monkeypatch.setattr(backbone, "_solve", solve)
    return seen


def _origins(folder):
    from collections import Counter

    lines = (folder / "evaluations.jsonl").read_text(encoding="utf-8").splitlines()
    return Counter(json.loads(line)["origin"] for line in lines if line.strip())


# the names as literals, so that a build without the change fails on its behaviour
UNRESOLVED = "numerical_identity_unresolved"
DENSIFY_KEY = "densify_after_unresolved_backbone"
OPT_IN = {"densify_after_unresolved": True}
# the plateau rule as SETTINGS has it (window 30): it cannot end these short searches
PHASE3_SETTINGS = replace(HOOK_SETTINGS, hv_window=30, hv_plateau_pct=1.0)


def test_phase_3_follows_a_backbone_whose_only_incomplete_run_is_unresolved(
    tmp_path, monkeypatch
):
    """With the opt-in: run 4 ends on ``numerical_identity_unresolved`` and run 5 never
    starts. Before the change the search ended there with no stop rule and no densify
    row; now phase 3 starts, the search ends on its solve budget, and ``search.json``
    says why."""
    _scripted_densify(monkeypatch)
    seen = _ending(monkeypatch, {3: "unresolved"})
    result = dispatch(_port(), SearchRecord(tmp_path), PHASE3_SETTINGS, **OPT_IN)
    assert len(seen) == 4  # run 5 never reached the solver
    assert [run.reason for run in result.backbone.runs][3:] == [UNRESOLVED]
    assert result.stop_rule == loop.STOP_BUDGET
    assert _origins(tmp_path)["densify"] > 0
    record = _search_json(tmp_path)
    assert record["stop_rule"] == loop.STOP_BUDGET
    assert record[DENSIFY_KEY] == {
        "reason": "numerical_identity_unresolved",
        "runs": [
            {
                "subproblem": 4,
                "name": "min OpEx under CapEx cap",
                "reason": "numerical_identity_unresolved",
                "objective_calls": result.backbone.runs[3].objective_calls,
                "context": "constraint",
                "candidate_eval_ids": [7, 9],
                "identity_reason": "a stand-in of this test",
            }
        ],
        "not_started": [5],
    }
    # the marker of a search that stopped after its backbone is not written
    assert not any(e.get("backbone") == "incomplete" for e in result.events)
    assert (loop.UNRESOLVED_BACKBONE_RUN, loop.DENSIFY_AFTER_UNRESOLVED) == (
        UNRESOLVED,
        DENSIFY_KEY,
    )


def test_without_the_opt_in_an_unresolved_backbone_still_stops_the_search(
    tmp_path, monkeypatch
):
    """Without the opt-in (every caller before this change: the M2 driver, the frozen
    VehicleSafety harness and its tests) the same backbone stops the search as before:
    no stop rule, no densify row, the blocking run in the events, no record key."""
    _scripted_densify(monkeypatch)
    _ending(monkeypatch, {3: "unresolved"})
    result = dispatch(_port(), SearchRecord(tmp_path), PHASE3_SETTINGS)
    assert result.stop_rule is None and _origins(tmp_path)["densify"] == 0
    assert DENSIFY_KEY not in _search_json(tmp_path)
    (event,) = [e for e in result.events if e.get("backbone") == "incomplete"]
    assert [(i["subproblem"], i["reason"]) for i in event["blocking_runs"]] == [
        (4, UNRESOLVED)
    ]


def test_a_resume_follows_the_stored_record_with_or_without_the_opt_in(
    tmp_path, monkeypatch
):
    """A search that went on after an unresolved backbone and was cut off in phase 3
    resumes the same way from its record, also when the resuming call does not opt in:
    the replayed backbone ends on the same run, the key stays as written, and the search
    ends on its solve budget."""
    _scripted_densify(monkeypatch)
    _ending(monkeypatch, {3: "unresolved"})
    port, densify = _port(), []

    def cut_in_phase_3(request):
        if request.origin == "densify":
            densify.append(request)
            if len(densify) == 3:
                raise _PowerCut("stopped at the third densify point")
        return port.evaluate(request)

    with pytest.raises(_PowerCut):
        dispatch(
            port,
            SearchRecord(tmp_path),
            PHASE3_SETTINGS,
            evaluate=cut_in_phase_3,
            **OPT_IN,
        )
    first = _search_json(tmp_path)
    assert first["stop_rule"] is None and DENSIFY_KEY in first
    assert _origins(tmp_path)["densify"] == 2
    result = dispatch(port, SearchRecord(tmp_path), PHASE3_SETTINGS)
    assert result.stop_rule == loop.STOP_BUDGET
    assert _origins(tmp_path)["densify"] > 2
    assert _search_json(tmp_path)[DENSIFY_KEY] == first[DENSIFY_KEY]


@pytest.mark.parametrize(
    "endings, blocking",
    [
        ({3: "solver_unsuccessful"}, [(4, "solver_unsuccessful")]),
        (
            {1: "solver_unsuccessful", 3: "unresolved"},
            [(2, "solver_unsuccessful"), (4, "numerical_identity_unresolved")],
        ),
    ],
    ids=["another-reason", "another-reason-beside-unresolved"],
)
def test_a_backbone_run_that_ends_for_another_reason_still_stops_the_search(
    tmp_path, monkeypatch, endings, blocking
):
    """With the opt-in, a backbone run that ends for any other reason, alone or beside an
    unresolved one, stops the search before phase 3 as before: no stop rule, no densify
    row, the blocking runs in the events, and no ``DENSIFY_AFTER_UNRESOLVED`` in
    ``search.json``."""
    _scripted_densify(monkeypatch)
    _ending(monkeypatch, endings)
    result = dispatch(_port(), SearchRecord(tmp_path), PHASE3_SETTINGS, **OPT_IN)
    assert result.stop_rule is None
    assert _origins(tmp_path)["densify"] == 0
    record = _search_json(tmp_path)
    assert record["stop_rule"] is None
    assert DENSIFY_KEY not in record
    (event,) = [e for e in result.events if e.get("backbone") == "incomplete"]
    assert [(i["subproblem"], i["reason"]) for i in event["blocking_runs"]] == blocking


def test_the_rehearsals_profile_goes_on_to_phase_3_on_the_stand_in(
    tmp_path, monkeypatch
):
    """A-S1's stand-in reproduction (``logs/notes_A/test_zz_a_s1_backbone_incomplete.py``,
    2 Dec 20:56) of the rehearsal D1-1's profile as designed (amendment 21B.3): 7 searched
    variables (``purge`` held), budget 282, Morris r 10, 30 calls per backbone run, the
    plateau rule off, seed 1. Backbone run 4 ends after 19 calls on
    ``numerical_identity_unresolved``; before the change the search ended at 190 rows
    with no Bayesian row and no stop rule. With the launcher's engine call opted in (here
    patched, as the launcher's one line would do it) it ends on its solve budget with
    Bayesian rows. Through A-S1's launcher: runs where the launcher is in the tree.

    A bench part test under RULES.md rule 21 (the outside reviewer's R52): the profile's
    numbers are the rehearsal's, and A-S1's fixtures copy the cs4 bench workbook. The same
    rule on a neutral stand-in with made-up numbers is
    ``test_phase_3_follows_a_backbone_whose_only_incomplete_run_is_unresolved``."""
    import functools

    rs = pytest.importorskip("sketch2sim.optim.run_search")
    trs = pytest.importorskip("tests.optim.test_run_search")
    s1 = pytest.importorskip("tests.optim.a_s1_helpers")
    _scripted_densify(monkeypatch)
    monkeypatch.setattr(
        rs, "engine_search", functools.partial(loop.run_search, **OPT_IN)
    )
    case = trs.Case(tmp_path, budget=282, held=("purge",))
    case.workbook = s1.workbook(
        tmp_path, budget=282, morris_r=10, sobol_factor=2, backbone=30, name="design.xlsx"
    )
    code = case.run(
        arm="engine",
        seed=1,
        engine=trs.StandInEngine(),
        optimizer={"stopping.hv_window": "1000"},
    )
    line = case.line()
    origins = _origins(case.search_dir())
    record = _search_json(case.search_dir())
    assert code == 0 and line["stop_rule"] == loop.STOP_BUDGET
    assert (origins["base"], origins["screening"], origins["init"]) == (1, 80, 14)
    assert origins["backbone"] == 95 and origins["densify"] > 0
    unresolved = record[DENSIFY_KEY]
    assert unresolved["not_started"] == [5]
    assert [
        (r["subproblem"], r["name"], r["objective_calls"], r["candidate_eval_ids"])
        for r in unresolved["runs"]
    ] == [(4, "min OpEx under CapEx cap", 19, [261, 288])]
    assert [r["identity_reason"] for r in unresolved["runs"]] == [
        "several possible measured origins in the all-shift enclosure"
    ]


# -- the two follow-ups of the advising session's reviewer on eb53977 (2 Dec, 22:08) ----


def test_an_unauthenticated_solver_never_takes_the_opt_in(tmp_path, monkeypatch):
    """When the solver is not the audited SciPy, the backbone cannot tie any re-read to a
    measured row and ends on the same reason ("unauthenticated source ..."). The opt-in
    must not send such a search quietly into phase 3: it stops before phase 3 as
    without the opt-in."""
    _scripted_densify(monkeypatch)
    _ending(monkeypatch, {3: "unauthenticated"})
    result = dispatch(_port(), SearchRecord(tmp_path), PHASE3_SETTINGS, **OPT_IN)
    assert result.stop_rule is None and _origins(tmp_path)["densify"] == 0
    assert DENSIFY_KEY not in _search_json(tmp_path)
    (event,) = [e for e in result.events if e.get("backbone") == "incomplete"]
    assert [(i["subproblem"], i["reason"]) for i in event["blocking_runs"]] == [
        (4, UNRESOLVED)
    ]


def test_a_solver_that_is_not_the_audited_one_never_takes_the_opt_in(
    tmp_path, monkeypatch
):
    """Whatever the identity's reason says (another solver can end first on a nonfinite
    or wrong-dimensional re-read), the opt-in applies only when this process's COBYQA is
    the audited SciPy driver, asked as ``backbone._solve`` asks it."""
    _scripted_densify(monkeypatch)
    _ending(monkeypatch, {3: "unresolved"})
    monkeypatch.setattr(loop, "_audited_solver", lambda: False)
    result = dispatch(_port(), SearchRecord(tmp_path), PHASE3_SETTINGS, **OPT_IN)
    assert result.stop_rule is None and _origins(tmp_path)["densify"] == 0
    assert DENSIFY_KEY not in _search_json(tmp_path)


def test_the_audited_solver_is_asked_as_the_backbone_asks_it(monkeypatch):
    from sketch2sim.optim.engine import backbone

    asked = []

    def native(minimize, constraint_type):
        asked.append((minimize, constraint_type))
        return True

    monkeypatch.setattr(backbone, "_authenticated_native", native)
    from scipy.optimize import NonlinearConstraint, minimize

    assert loop._audited_solver() is True
    assert asked == [(minimize, NonlinearConstraint)]


def _cut_in_phase_3(tmp_path, monkeypatch):
    """A search opted in, cut off at its third densify point; returns its port."""
    _scripted_densify(monkeypatch)
    _ending(monkeypatch, {3: "unresolved"})
    port, densify = _port(), []

    def cut(request):
        if request.origin == "densify":
            densify.append(request)
            if len(densify) == 3:
                raise _PowerCut("stopped at the third densify point")
        return port.evaluate(request)

    with pytest.raises(_PowerCut):
        dispatch(port, SearchRecord(tmp_path), PHASE3_SETTINGS, evaluate=cut, **OPT_IN)
    return port


def _rewrite_key(folder, change):
    """Change the stored key through the engine's own record, so that the file keeps the
    engine's format (a resume rewrites ``search.json`` at its boundary)."""
    import copy

    record = SearchRecord(folder)
    key = copy.deepcopy(record.get(DENSIFY_KEY))
    change(key)
    record.set(DENSIFY_KEY, key)


def test_a_resume_stops_by_name_when_the_stored_key_differs(tmp_path, monkeypatch):
    """On a resume the stored key is compared with the replayed backbone's; a difference
    stops the search by name before phase 3 goes on. No file changes: the boundary's
    replay rewrites ``search.json`` with the same bytes, and the key is not written."""
    port = _cut_in_phase_3(tmp_path, monkeypatch)
    _rewrite_key(tmp_path, lambda key: key["runs"][0].update(candidate_eval_ids=[8]))
    before = bytes_in(tmp_path)
    with pytest.raises(ConfigError, match=f"the stored {DENSIFY_KEY} differs"):
        dispatch(port, SearchRecord(tmp_path), PHASE3_SETTINGS, **OPT_IN)
    assert bytes_in(tmp_path) == before


def test_a_resume_whose_backbone_completes_now_stops_by_name(tmp_path, monkeypatch):
    """The stored key says phase 3 followed an unresolved run 4; a replay in which run 4
    completes (here: the stand-in ending removed) allows no phase 3 after it, so the
    search stops by name, the key stays as stored and no densify row is added. (Rows that
    such a diverging replay solves for run 5 stay in the ledger, as for any replay.)"""
    port = _cut_in_phase_3(tmp_path, monkeypatch)
    stored = _search_json(tmp_path)[DENSIFY_KEY]
    monkeypatch.undo()  # the real backbone._solve again (and no scripted densify)
    with pytest.raises(ConfigError, match=f"the stored {DENSIFY_KEY} is not reproduced"):
        dispatch(port, SearchRecord(tmp_path), PHASE3_SETTINGS, **OPT_IN)
    assert _search_json(tmp_path)[DENSIFY_KEY] == stored
    assert _origins(tmp_path)["densify"] == 2


def test_a_key_written_before_the_identity_reason_still_resumes(tmp_path, monkeypatch):
    """A key in the form of eb53977 (no ``identity_reason``; the rehearsal D1-2 writes it)
    is compared without that field: the search resumes to its solve budget and the
    stored key is not rewritten."""
    port = _cut_in_phase_3(tmp_path, monkeypatch)
    _rewrite_key(tmp_path, lambda key: [run.pop("identity_reason") for run in key["runs"]])
    old = _search_json(tmp_path)[DENSIFY_KEY]
    result = dispatch(port, SearchRecord(tmp_path), PHASE3_SETTINGS)
    assert result.stop_rule == loop.STOP_BUDGET and _origins(tmp_path)["densify"] > 2
    assert _search_json(tmp_path)[DENSIFY_KEY] == old


# -- the session's limit of restarts in a row as a keyword, with a wait ------------------
#
# Haochen's word of 2 December, about 22:39, point 1 (amendment 22, 22.1 and 22.3, item 9):
# the frozen hysys/session.py takes the limit as a keyword, 3 by default as today; on
# cs4 A-S1's launcher passes 12 with a wait of 30 (n - 1) s, at most 120 s. The defaults
# keep today's behaviour (A-S3's note, section "Budgets and caps").


def _restarting_session(**options):
    from .test_hysys_session import FakeTable, make_session

    session, events = make_session(FakeTable(), **options)
    session.start()
    session.open("base.hsc")
    return session, events


def _waits(events):
    return [record["wait_s"] for event, record in events if event == "restart_wait"]


def test_the_session_keeps_todays_limit_and_waits_nothing_by_default():
    from sketch2sim.optim.hysys import RestartLimit

    session, events = _restarting_session()
    assert session.max_restarts_without_solve == 3
    for _ in range(3):
        session.restart()
    with pytest.raises(RestartLimit):
        session.restart()
    assert _waits(events) == [] and events[-1] == ("restart_limit", {"restarts": 3})


def test_twelve_restarts_in_a_row_wait_longer_each_time_and_the_thirteenth_is_refused():
    from sketch2sim.optim.hysys import RestartLimit

    session, events = _restarting_session(
        max_restarts_without_solve=12, restart_wait_step_s=30.0
    )
    for _ in range(12):
        session.restart()
    with pytest.raises(RestartLimit, match="12 consecutive restarts"):
        session.restart()
    # the n-th restart in a row waits 30 (n - 1) s, at most 120 s; the first waits nothing
    assert _waits(events) == [30.0, 60.0, 90.0] + [120.0] * 8
    assert events[-1] == ("restart_limit", {"restarts": 12})


def _restart_times(**options):
    """The session's own (fake) time that each of four restarts in a row takes."""
    session, events = _restarting_session(max_restarts_without_solve=12, **options)
    times = []
    for _ in range(4):
        before = session._clock()
        session.restart()
        times.append(session._clock() - before)
    return times, events


def test_the_wait_is_slept_after_the_old_process_ends_and_before_the_start():
    """Review of the proposal, finding 3: the wait is really slept on the session's own
    clock (the same restarts with no wait take exactly that much less time), and it falls
    between the end of the old process (the ``restart`` line) and the new ``start``."""
    plain, _ = _restart_times()
    waiting, events = _restart_times(restart_wait_step_s=30.0)
    assert [w - p for w, p in zip(waiting, plain)] == pytest.approx(
        [0.0, 30.0, 60.0, 90.0]
    )
    names = [event for event, _ in events]
    at = [i for i, name in enumerate(names) if name == "restart_wait"]
    assert len(at) == 3
    for i in at:
        assert names[i - 1] == "restart" and "start" in names[i + 1 :]


def test_a_completed_solve_starts_the_count_and_the_wait_again():
    session, events = _restarting_session(
        max_restarts_without_solve=12, restart_wait_step_s=30.0
    )
    session.restart()
    session.restart()
    session.completed_solve()
    session.restart()
    assert _waits(events) == [30.0] and session.restarts_without_solve == 1


@pytest.mark.parametrize(
    "options",
    [
        {"max_restarts_without_solve": 0},
        {"max_restarts_without_solve": True},
        {"max_restarts_without_solve": 2.5},
        {"restart_wait_step_s": -1.0},
        {"restart_wait_max_s": -1.0},
        {"restart_wait_step_s": float("inf")},
        {"restart_wait_step_s": float("nan")},
        {"restart_wait_max_s": "120"},
    ],
)
def test_the_session_refuses_a_limit_or_a_wait_it_cannot_keep(options):
    from .test_hysys_session import FakeTable, make_session

    with pytest.raises(ValueError):
        make_session(FakeTable(), **options)


def test_a4_keeps_one_restart_in_reserve_under_the_sessions_own_limit():
    def menu(**changes):
        return list(a4.available_actions(CLUSTER, _state(CLUSTER, **changes)))

    assert "restart" in menu(restarts_without_solve=1)  # today's limit 3
    assert "restart" not in menu(restarts_without_solve=2)
    assert "restart" in menu(restarts_without_solve=10, max_restarts_without_solve=12)
    assert "restart" not in menu(restarts_without_solve=11, max_restarts_without_solve=12)
    state = _state(CLUSTER, restarts_without_solve=11, max_restarts_without_solve=12)
    assert "no restart is left in reserve" in a4._why_not_available(
        "restart", CLUSTER, state
    )


@pytest.mark.parametrize(
    "limit, restarts, offered",
    [(None, 1, True), (None, 2, False), (12, 10, True), (12, 11, False)],
    ids=["default-1", "default-2", "cs4-10", "cs4-11"],
)
def test_the_observer_gives_a4_the_sessions_own_limit(tmp_path, limit, restarts, offered):
    """Review of 2 December (the proposal, finding 6): the observer builds A4's state
    from the session's own limit of restarts in a row (12 on cs4); a session without
    the attribute counts as today's 3. The restart is offered while one stays in
    reserve under that limit."""
    session = FakeSession()
    session.restarts_without_solve = restarts
    if limit is not None:
        session.max_restarts_without_solve = limit
    evaluator = FakeEvaluator(
        [row(1, "base")],
        script=[row(2, ok=False), row(3, ok=False), row(4, ok=False), row(5)],
    )
    decider = ScriptedDecider(decision("continue"))
    observer = _observer(tmp_path, evaluator, decide=decider, session=session)
    evaluate = observer.wrap(evaluator.evaluate)
    for _ in range(4):
        evaluate(request())
    ((trigger, state),) = decider.asked
    assert trigger.kind == "cluster"
    assert state.max_restarts_without_solve == (3 if limit is None else limit)
    assert ("restart" in a4.available_actions(trigger, state)) is offered


def test_a4s_prompt_names_the_sessions_limit_and_keeps_todays_words():
    def user(**changes):
        state = _state(CLUSTER, **changes)
        return a4.build_prompt(CLUSTER, state, a4.available_actions(CLUSTER, state))[1]

    assert "(the session refuses a fourth in a row)" in user()
    assert "(the session refuses restart number 13 in a row)" in user(
        max_restarts_without_solve=12
    )


# -- the review of the restart proposal: the points left for their owners (Haochen's yes,
# amendment 22, point 1; the advising session's list of 3 December, item h) --------------


def test_the_model_check_shows_a4_the_restart_limit_it_is_given(tmp_path, capsys):
    """The model check L4 (``--live-check``) showed A4 the session's default limit of
    restarts in a row (3) whatever the run's limit was. ``--restart-limit N`` gives it the
    run's limit (the limit the run's session was made with): the plan names the limit,
    and the prompt says that the session refuses restart number N + 1. Without the option
    the plan names 3 and the prompt keeps today's words."""
    folder = _stored(tmp_path, FAILURES)
    args = ["--live-check", str(folder), "--windows", "1"]
    run = ["--run-folder", str(tmp_path / "run")]
    assert a4.main([*args, *run, "--restart-limit", "12"]) == 0
    assert json.loads(capsys.readouterr().out)["restart_limit"] == 12
    harness = FakeHarness(answer("continue"))
    code = a4.main(
        [*args, *run, "--live", "--restart-limit", "12"], run_agent=harness.run_agent
    )
    (call,) = harness.calls
    assert code == 0
    assert "(the session refuses restart number 13 in a row)" in call["prompts"][0]
    capsys.readouterr()
    other = ["--run-folder", str(tmp_path / "run_default")]
    assert a4.main([*args, *other]) == 0
    assert json.loads(capsys.readouterr().out)["restart_limit"] == 3
    harness = FakeHarness(answer("continue"))
    assert a4.main([*args, *other, "--live"], run_agent=harness.run_agent) == 0
    (call,) = harness.calls
    assert "(the session refuses a fourth in a row)" in call["prompts"][0]


@pytest.mark.parametrize(
    "extra, words",
    [
        (["--restart-limit", "0"], "--restart-limit is a whole number of at least 1"),
        (["--restart-limit", "-2"], "--restart-limit is a whole number of at least 1"),
        (["--restart-limit", "12.5"], "argument --restart-limit: invalid int value"),
        (["--restart-limit", "twelve"], "argument --restart-limit: invalid int value"),
    ],
    ids=["zero", "negative", "fraction", "word"],
)
def test_the_model_check_refuses_a_restart_limit_the_session_would_refuse(
    tmp_path, capsys, extra, words
):
    """The session takes a whole number of at least 1 (``hysys/session.py``), and so
    does the model check; the option belongs to ``--live-check`` alone. Each refusal
    names its reason (review of 3 December, finding 2: an exit alone also came from a
    parser that did not know the option)."""
    folder = _stored(tmp_path, FAILURES)
    run = ["--run-folder", str(tmp_path / "run")]
    with pytest.raises(SystemExit):
        a4.main(["--live-check", str(folder), *run, *extra])
    said = capsys.readouterr().err
    assert words in said and "unrecognized arguments" not in said
    for other in (["--replay", str(folder)], ["--check", str(folder)]):
        with pytest.raises(SystemExit):
            a4.main([*other, "--restart-limit", "12"])
        said = capsys.readouterr().err
        assert "--restart-limit belongs to --live-check" in said
        assert "unrecognized arguments" not in said


def test_the_model_check_on_the_harness_path_shows_a4_the_restart_limit(
    tmp_path, capsys, monkeypatch
):
    """Review of 3 December, finding 1: on the path without an injected ``run_agent``
    (the real model call) the check put the client's time limit into the name that held
    the restart limit, so A4 was told that the session refuses "restart number 121.0"
    when the time limit was 120 s. The harness and the settings module are stand-ins here
    (no model is called and no key file is read): the prompt must name the restart limit
    given (3 without the option), and the check's report names the limit it showed."""
    import sys
    import types

    import sketch2sim
    import sketch2sim.optim.agents as agents_package

    harness = FakeHarness(answer("continue"), answer("continue"))
    stand_in = types.ModuleType("sketch2sim.optim.agents._harness")
    stand_in.run_agent = harness.run_agent
    stand_in.record_outcome = harness.record_outcome
    stand_in.AgentContext = lambda log_dir, live: SimpleNamespace(
        log_dir=Path(log_dir), live=live
    )
    stand_in.pin_entry_for = lambda agent: SimpleNamespace(deadline_s=120.0)
    settings = types.ModuleType("sketch2sim.config")
    settings.LLM_TIMEOUT = 120.0  # at A4's deadline per try, so the check goes on
    monkeypatch.setitem(sys.modules, stand_in.__name__, stand_in)
    monkeypatch.setattr(agents_package, "_harness", stand_in, raising=False)
    monkeypatch.setitem(sys.modules, settings.__name__, settings)
    monkeypatch.setattr(sketch2sim, "config", settings, raising=False)
    monkeypatch.setenv(a4.LIVE_ENV, "1")
    folder = _stored(tmp_path, FAILURES)
    args = ["--live-check", str(folder), "--windows", "1", "--live"]
    run = ["--run-folder", str(tmp_path / "run")]
    assert a4.main([*args, *run, "--restart-limit", "12"]) == 0
    given = json.loads(capsys.readouterr().out)
    other = ["--run-folder", str(tmp_path / "run_default")]
    assert a4.main([*args, *other]) == 0
    default = json.loads(capsys.readouterr().out)
    first, second = harness.calls
    assert "(the session refuses restart number 13 in a row)" in first["prompts"][0]
    assert "(the session refuses a fourth in a row)" in second["prompts"][0]
    assert (given["restart_limit"], default["restart_limit"]) == (12, 3)


@pytest.mark.parametrize(
    "limit, shown, source",
    [
        (None, 3, "default: the session names no limit"),
        (12, 12, "session"),
    ],
    ids=["no-attribute", "set-by-the-session"],
)
def test_a4s_summary_names_the_restart_limit_it_is_shown_and_where_it_came_from(
    tmp_path, limit, shown, source
):
    """The observer fell back to 3 without a word when the session named no limit of
    restarts in a row (an older session or a stand-in). The fallback stays, because it
    keeps the menu stricter, never looser; ``a4_summary.json`` now names the limit that
    A4 is shown and where it came from, so that a run's record says which one held."""
    session = FakeSession()
    if limit is not None:
        session.max_restarts_without_solve = limit
    evaluator = FakeEvaluator(
        [row(1, "base")],
        script=[row(2, ok=False), row(3, ok=False), row(4, ok=False), row(5)],
    )
    decider = ScriptedDecider(decision("continue"))
    observer = _observer(tmp_path, evaluator, decide=decider, session=session)
    evaluate = observer.wrap(evaluator.evaluate)
    for _ in range(4):
        evaluate(request())
    observer.close()
    ((trigger, state),) = decider.asked
    assert trigger.kind == "cluster" and state.max_restarts_without_solve == shown
    summary = json.loads((tmp_path / a4.SUMMARY_FILE).read_text("utf-8"))
    assert summary["restart_limit"] == {"value": shown, "source": source}
    assert summary["format"] == monitor.SUMMARY_FORMAT  # an added key; the format stays


# -- the planned restart of HYSYS, the recycle (Haochen's word of 4 December, 00:19:
# amendment 60, 60.9; the design in amendment 59, 59.4, items 3 and 4) -----------------
#
# The frozen hysys/session.py gets the count of reopens in one process
# (opens_since_start: raised in open() once Activate has returned, set to 0 in start()
# once the own process is identified) and recycle(): it ends the own process and
# starts a new one, only while the census shows the own process running with its start
# time. It returns False, and does nothing at all, when the own process is not found
# running, so that a crash between two rows is still met by E1 as a crash (A-S3's
# change 1 of its answer at 1bff9c4). A Quit that fails or that the watchdog ends is
# not a recycle: the process is ended, no new one is started, and SessionTimeout sends
# it down G1's path (the review's S1). No limit, no wait, and the count of restarts in
# a row is not touched. E1 decides when to call it and opens the case itself
# afterwards (A-S2's part).


def _recycling_session(factory_options=None, **options):
    from .test_hysys_session import DEAD, Factory, FakeTable, make_session

    table = FakeTable(DEAD)
    factory = Factory(table, **(factory_options or {}))
    session, events = make_session(table, factory, **options)
    return session, events, table, factory


def _names(events):
    return [event for event, _ in events]


def test_the_count_of_reopens_rises_with_each_open_and_starts_again_at_each_start():
    session, events, _, _ = _recycling_session()
    assert session.opens_since_start == 0 and type(session.opens_since_start) is int
    session.start()
    assert session.opens_since_start == 0
    for n in (1, 2, 3):
        session.open("base.hsc")
        assert session.opens_since_start == n
    session.restart()  # a new process, and its case reopened once
    assert session.opens_since_start == 1
    assert session.recycle() is True
    assert session.opens_since_start == 0
    # the records keep their keys: the count goes into neither "open" nor "start"
    assert {tuple(sorted(r)) for e, r in events if e == "open"} == {("path",)}
    assert {tuple(sorted(r)) for e, r in events if e == "start"} == {
        ("pid", "seconds", "started")
    }


def test_an_open_that_fails_is_not_counted():
    from .test_hysys_session import ComError

    session, _, _, factory = _recycling_session()
    session.start()
    session.open("base.hsc")
    cases = factory.apps[0].SimulationCases

    def refused(path):
        raise ComError("HYSYS refused the case")

    cases.Open = refused
    with pytest.raises(ComError):
        session.open("other.hsc")

    class NotActivated:
        def Activate(self):  # noqa: N802 - COM member name
            raise ComError("the case could not be activated")

    cases.Open = lambda path: NotActivated()
    with pytest.raises(ComError):
        session.open("other.hsc")
    assert session.opens_since_start == 1


def test_the_recycle_ends_its_own_process_starts_a_new_one_and_leaves_the_case_closed():
    session, events, table, factory = _recycling_session()
    session.start()
    for _ in range(3):
        session.open("base.hsc")
    seen = len(events)
    assert session.recycle() is True
    assert 5001 not in table.threads and not table.kill_calls  # its Quit ended it
    assert session.app is factory.apps[1] and session.own_pid == 5002
    assert session.own_started == table.started[5002]
    assert session.case is None and session.held is False
    # case_path is kept, as a restart keeps it
    assert session.case_path == Path("base.hsc").resolve()
    # the new HYSYS has opened nothing: E1 opens the case
    assert factory.apps[1].log == []
    new = events[seen:]
    # the start comes beside ended entries
    assert _names(new) == ["recycle", "ended_listed", "start"]
    assert new[0][1] == {"opens": 3, "quit": True, "killed": False, "pid": 5001}
    assert new[2][1]["pid"] == 5002 and new[2][1]["started"] == table.started[5002]
    session.open("base.hsc")  # E1's open after the recycle counts from 1 again
    assert session.opens_since_start == 1 and events[-1][0] == "open"


def test_the_recycle_checks_no_limit_waits_nothing_and_leaves_the_restarts_in_a_row():
    from sketch2sim.optim.hysys import RestartLimit

    session, events, _, _ = _recycling_session(restart_wait_step_s=30.0)
    session.start()
    session.open("base.hsc")
    for _ in range(3):
        session.restart()  # three in a row: a fourth is refused (3 by default)
    assert session.restarts_without_solve == 3
    before = session._clock()
    assert session.recycle() is True  # a restart here would be refused
    assert session._clock() == before  # nothing was waited
    assert session.restarts_without_solve == 3  # neither counted nor started again
    assert "restart_limit" not in _names(events)
    assert _names(events).count("restart_wait") == 2  # the restarts' own waits only
    with pytest.raises(RestartLimit):
        session.restart()  # the recycle did not stand in for a completed solve


def test_the_recycle_starts_through_the_sessions_own_start():
    """The launcher's session overrides ``start`` (the start under the run's watchdog);
    the recycle's start goes through the override, as the restart's does."""
    from sketch2sim.optim.hysys import HysysSession

    from .test_hysys_session import DEAD, Clock, Factory, FakeTable, Timers

    starts = []

    class Watched(HysysSession):
        def start(self):
            starts.append(len(starts) + 1)
            super().start()

    table = FakeTable(DEAD)
    clock = Clock()
    session = Watched(
        table, Factory(table), sleep=clock.sleep, clock=clock, timer=Timers()
    )
    session.start()
    session.open("base.hsc")
    assert session.recycle() is True
    assert starts == [1, 2] and session.own_pid == 5002


def test_a_recycle_whose_quit_leaves_the_process_kills_only_its_own():
    session, events, table, _ = _recycling_session({"quit_ends": False})
    session.start()
    session.open("base.hsc")
    started = session.own_started
    assert session.recycle() is True
    assert table.kill_calls == [(5001, started)] and table.killed == [5001]
    assert table.threads[16716] == 0 and table.threads[24848] == 0  # listed, untouched
    record = {"opens": 1, "quit": True, "killed": True, "pid": 5001}
    assert ("recycle", record) in events
    assert session.own_pid == 5002


@pytest.mark.parametrize("how", ["ended", "gone", "reused", "timed_out", "quit"])
def test_a_dead_own_process_is_not_recycled(how):
    """Change 1 of A-S3's answer (1bff9c4): a HYSYS that died between two rows (the
    crash drill's kill, a real crash) is met by E1's next COM call, which takes the
    crash path. A recycle due at that row must not hide it: it finds the own process
    not running, ends nothing, starts nothing, writes nothing and returns False."""
    from sketch2sim.optim.hysys import SessionTimeout

    from .test_hysys_session import START, ComError

    session, events, table, factory = _recycling_session()
    session.start()
    session.open("base.hsc")
    if how == "ended":  # killed, and still listed with no thread
        table.threads[5001] = 0
    elif how == "gone":
        table.leave(5001)
    elif how == "reused":  # the PID is another process's now
        table.leave(5001)
        table.spawn(5001, started=START + 999)
    elif how == "timed_out":  # a deadline killed it: the session holds no application
        with pytest.raises(SessionTimeout):
            with session.deadline(60.0):
                session._timer.made[-1].fire()
                raise ComError("the RPC server is unavailable")
    else:
        session.quit()
    app, pid = session.app, session.own_pid
    kills, seen = list(table.kill_calls), list(events)
    assert session.recycle() is False
    assert events == seen  # no record at all
    assert session.app is app and session.own_pid == pid
    assert table.kill_calls == kills and len(factory.apps) == 1
    assert factory.apps[0].quit_calls == (1 if how == "quit" else 0)


@pytest.mark.parametrize("fault", ["listing", "thread_count", "start_time"])
def test_a_census_that_cannot_tell_recycles_nothing(fault):
    """Only a census that shows the own process running with its start time lets the
    recycle end it (decision 16 and the crash drill read it so). A census that cannot
    tell gives False: nothing is ended or started, and E1 opens the case as today."""
    session, events, table, factory = _recycling_session()
    session.start()
    session.open("base.hsc")
    if fault == "listing":
        table.fail_list = True
    elif fault == "thread_count":
        table.fail_threads = True
    else:
        table.started[5001] = None
    seen = list(events)
    assert session.recycle() is False
    assert events == seen and session.app is factory.apps[0] and session.own_pid == 5001
    assert not table.kill_calls and factory.apps[0].quit_calls == 0
    assert len(factory.apps) == 1


def test_a_session_that_never_started_recycles_nothing():
    session, events, _, factory = _recycling_session()
    assert session.recycle() is False
    assert events == [] and factory.apps == [] and session.app is None


def test_a_recycle_whose_start_is_refused_raises_with_no_application():
    from sketch2sim.optim.hysys import StartRefused

    session, events, table, factory = _recycling_session()
    session.start()
    session.open("base.hsc")
    table.spawn(7777)  # a foreign HYSYS: the start check of decision 16 refuses
    with pytest.raises(StartRefused, match=r"is running \(PID 7777\)"):
        session.recycle()
    assert session.app is None and session.case is None and session.own_pid is None
    assert 5001 not in table.threads and not table.kill_calls
    assert 7777 in table.running()
    assert len(factory.apps) == 1 and session.restarts_without_solve == 0
    assert _names(events)[-2:] == ["recycle", "refused"]


def test_a_recycle_whose_start_times_out_raises_with_no_application():
    from sketch2sim.optim.hysys import SessionTimeout

    from .test_hysys_session import DEAD, Factory, FakeTable, Timers, make_session

    table = FakeTable(DEAD)
    timers = Timers()
    factory = Factory(table)

    def dispatch(prog_id):
        app = factory(prog_id)
        if app.pid != 5001:
            # the start timer acted just before DispatchEx returned
            timers.made[-1].fire()
        return app

    session, events = make_session(table, dispatch, timer=timers)
    session.start()
    session.open("base.hsc")
    with pytest.raises(SessionTimeout, match="nothing was killed"):
        session.recycle()
    assert session.app is None and session.own_pid is None
    assert table.running() == {5002} and not table.kill_calls  # left for the host check
    assert factory.apps[1].quit_calls == 0
    ends = ["recycle", "ended_listed", "start_timeout", "start_failed"]
    assert _names(events)[-4:] == ends


def test_a_recycle_whose_own_process_cannot_be_ended_is_the_error_exit():
    session, events, table, factory = _recycling_session({"quit_ends": False})
    session.start()
    session.open("base.hsc")
    table.kill_fails = True
    with pytest.raises(SessionError, match="could not be ended"):
        session.recycle()
    event, record = events[-1]
    assert event == "recycle" and record["opens"] == 1
    assert record["killed"] is False and "still running" in record["error"]
    # the PID is kept, so that quit() tries again
    assert session.app is None and session.own_pid == 5001
    assert len(factory.apps) == 1 and session.restarts_without_solve == 0


@pytest.mark.parametrize("how", ["dying", "died"])
def test_a_recycle_whose_quit_fails_starts_nothing_and_is_left_to_g1(how):
    """S1 of A-S3's review of this part: a process that the census shows running but
    whose Quit fails was not healthy (a crash that Windows still holds open, or a death
    between the census and the Quit). The recycle ends it, starts no new HYSYS and
    raises SessionTimeout, which E1 sends down G1's path: its restart is counted and
    reopens the case."""
    from sketch2sim.optim.hysys import SessionTimeout

    from .test_hysys_session import ComError

    session, events, table, factory = _recycling_session()
    session.start()
    session.open("base.hsc")
    started, app = session.own_started, factory.apps[0]

    def failing_quit():
        app.quit_calls += 1
        if how == "died":
            table.leave(5001)  # it died between the census and the Quit
        raise ComError("the RPC server is unavailable")

    app.Quit = failing_quit
    with pytest.raises(SessionTimeout, match="no new HYSYS was started"):
        session.recycle()
    event, record = events[-1]
    assert event == "recycle" and "by" not in record and record["opens"] == 1
    assert record["quit"] == "ComError: the RPC server is unavailable"
    assert record["killed"] is (how == "dying")
    assert table.kill_calls == ([(5001, started)] if how == "dying" else [])
    assert session.app is None and session.case is None and session.own_pid is None
    assert len(factory.apps) == 1 and 5001 not in table.running()
    assert session.case_path == Path("base.hsc").resolve()
    assert session.restarts_without_solve == 0
    # G1's path: its restart is counted, starts HYSYS and reopens the case
    session.restart()
    assert session.restarts_without_solve == 1 and session.own_pid == 5002
    assert session.case is not None and session.opens_since_start == 1


@pytest.mark.parametrize("quit_returns", [False, True])
def test_a_recycle_whose_quit_the_watchdog_ends_starts_nothing_and_is_left_to_g1(
    quit_returns,
):
    """A Quit that has not returned within ``quit_wait_s`` is a fault for G1, not a
    recycle (A-S2's answer, (a) 2): the watchdog kills the process, the record says
    ``by: "watchdog"``, no new HYSYS is started, and SessionTimeout is raised."""
    from sketch2sim.optim.hysys import SessionTimeout

    from .test_hysys_session import ComError

    session, events, table, factory = _recycling_session()
    session.start()
    session.open("base.hsc")
    started, app = session.own_started, factory.apps[0]

    def hung_quit():
        app.quit_calls += 1
        session._timer.made[-1].fire()  # the Quit watchdog kills the hung process
        if not quit_returns:
            raise ComError("the RPC server is unavailable")

    app.Quit = hung_quit
    with pytest.raises(SessionTimeout, match="killed by the watchdog"):
        session.recycle()
    event, record = events[-1]
    assert event == "recycle" and record["by"] == "watchdog"
    assert record["killed"] is True
    quit = True if quit_returns else "ComError: the RPC server is unavailable"
    assert record["quit"] == quit
    assert table.kill_calls == [(5001, started)]
    assert session.app is None and session.own_pid is None and len(factory.apps) == 1


@pytest.mark.parametrize("k", [1, 3, 25])
def test_with_e1s_rule_each_process_makes_k_opens_before_its_planned_restart(k):
    """The count includes the first open after a start (the advising session's question
    of about 01:15 on 4 December). E1 (A-S2's part) calls recycle() before a reopen when
    opens_since_start >= K, so each process makes exactly K opens: the record
    ``recycle`` comes after the K-th ``open`` of the old process and names ``opens`` K,
    and the next ``open`` is the first of the new process."""
    session, events, _, _ = _recycling_session()
    session.start()
    for _ in range(3 * k + 1):
        if session.opens_since_start >= k:  # E1's rule, before the reopen
            assert session.recycle() is True
        session.open("base.hsc")
    opens_per_process = []
    for event, _ in events:
        if event == "start":
            opens_per_process.append(0)
        elif event == "open":
            opens_per_process[-1] += 1
    assert opens_per_process == [k, k, k, 1]
    assert [r["opens"] for e, r in events if e == "recycle"] == [k, k, k]
    assert session.opens_since_start == 1


@pytest.mark.parametrize("how", ["quits", "stays_after_quit", "killed_before"])
def test_on_the_fake_backend_the_recycle_never_ends_a_process_not_its_own(how):
    """The fake E1 tests that open more than 25 cases in one process (among them
    test_pareto_verification.py and test_engine_four_phase.py) hold a real HysysSession
    over FakeHysys: the backend's own process table, which lists the two dead entries
    16716 and 24848 (machine A's, no thread), its dispatch and its virtual clock. The
    suite's autouse guard refuses the real Windows process table and DispatchEx. There
    the recycle is a planned restart inside the fake. It quits its own fake process,
    kills it only by its own PID and start time when it stays, and starts a new one.
    With its own process already killed, it returns False with nothing ended and nothing
    started. 16716 and 24848 are never passed to a kill."""
    from sketch2sim.optim.hysys import HysysSession

    with pytest.raises(fake.RealHysysRefused):
        HysysSession()  # the real Windows process table is refused under the guard
    backend = fake.FakeHysys(quit_frees=how != "stays_after_quit")
    kills = []
    real_kill = backend.table.kill

    def watched_kill(pid, started):
        kills.append(pid)
        return real_kill(pid, started)

    backend.table.kill = watched_kill
    base = backend.add_case("C:/fake/recycle_base.hsc")
    session = backend.session()
    assert session.processes is backend.table
    session.start()
    session.open(base)
    first, started, made = session.own_pid, session.own_started, backend.next_pid
    if how == "killed_before":  # the crash drill's kill, between two rows
        backend.table.kill(first, started)
        kills.clear()
        assert session.recycle() is False
        assert backend.next_pid == made and kills == []  # nothing started or ended
        assert session.own_pid == first
    else:
        assert session.recycle() is True
        assert session.own_pid == backend.pid != first
        assert kills == ([first] if how == "stays_after_quit" else [])
        assert backend.table.killed == kills
    for dead in (16716, 24848):
        assert backend.table.processes[dead].threads == 0  # listed, never killed
    assert 16716 not in kills and 24848 not in kills


# -- stop withheld at a cluster in the engine's last phase (the advising session's order of 4
# December, after a search on the bench that A4's stop ended in its last phase: the engine
# caught only BudgetSpent, so the search had no stop rule and no front, F1, F2 or A3); since
# its ruling of about 10:55 (amendment 87) one allow rule: a cluster's stop only where the
# cluster is decided at a live search request of a phase before the last one -------------

LAST = "trust-region BO"  # the phase that A4 is shown for a densify row (monitor.PHASES)
WITHHELD = "action_withheld"  # the event of its own
ACTIONS_NOW = "Actions you may choose now, with their limits:\n"


def _rows_in(origin, *, crash=False):
    """After the base row: three failed search rows of ``origin`` (a cluster at row 4) and
    one more, or one crash row of ``origin`` (a crash trigger at row 2) and one more."""
    if crash:
        return [row(2, origin, crash=True), row(3, origin)]
    return [_fail(2, origin), _fail(3, origin), _fail(4, origin), row(5, origin)]


def _asked_in(tmp_path, origin, decide, *, crash=False):
    script = _rows_in(origin, crash=crash)
    evaluator = FakeEvaluator([row(1, "base")], script=script)
    return _observer(tmp_path, evaluator, decide=decide), evaluator, script


def test_a_cluster_in_the_last_phase_offers_no_stop_and_logs_the_withheld_stop(tmp_path):
    decider = ScriptedDecider(decision("continue"))
    observer, evaluator, script = _asked_in(tmp_path, "densify", decider)
    _run(observer, evaluator, len(script))
    observer.close(search_returned=True)
    assert _triggers(tmp_path) == [("cluster", 4)]
    trigger, state = decider.asked[0]
    assert state.phase == LAST == monitor.PHASES["densify"] == a4.LAST_PHASE
    assert list(a4.available_actions(trigger, state)) == ["continue", "reset", "restart"]
    assert a4.withheld_actions(trigger, state) == {"stop": a4.STOP_WITHHELD}
    events = _events(tmp_path)
    assert [e["event"] for e in events][:4] == [
        "trigger",
        WITHHELD,
        "decision",
        "applied",
    ]
    line = events[1]
    assert (line["kind"], line["action"], line["phase"]) == ("cluster", "stop", LAST)
    assert line["phase_now"] == state.phase_now == LAST
    assert line["trigger_id"] == trigger.trigger_id
    assert line["reason"] == a4.STOP_WITHHELD == a4.WITHHELD_CASES["last phase"]
    assert "last phase" in line["reason"] and "are not checked" in line["reason"]
    assert (line["case"], line["resumed"]) == ("last phase", False)
    assert a4.withheld_case(trigger, state) == "last phase"
    assert len(evaluator.calls) == len(script)  # the run went on
    summary = json.loads((tmp_path / a4.SUMMARY_FILE).read_text("utf-8"))
    assert summary["withheld"] == {"cluster: stop": 1}


@pytest.mark.parametrize("origin", ["screening", "init", "backbone"])
def test_a_cluster_before_the_last_phase_still_offers_stop(tmp_path, origin):
    decider = ScriptedDecider(decision("stop", reason="stand-in stop"))
    observer, evaluator, script = _asked_in(tmp_path, origin, decider)
    with pytest.raises(monitor.A4Stop, match="stop chosen at the cluster trigger"):
        _run(observer, evaluator, len(script))
    trigger, state = decider.asked[0]
    assert trigger.kind == "cluster" and state.phase == monitor.PHASES[origin] != LAST
    assert state.phase_now == state.phase  # asked at a request of the same phase
    assert state.resumed is False  # a live request, not the first one of a resume
    assert a4.withheld_case(trigger, state) is None  # the case the allow rule allows
    assert list(a4.available_actions(trigger, state))[-1] == "stop"
    assert a4.withheld_actions(trigger, state) == {}
    assert _kinds(tmp_path) == ["trigger", "decision", "applied"]


def test_a_crash_in_the_last_phase_offers_no_stop_and_logs_the_withheld_stop(tmp_path):
    """The advising session's decision on Haochen's word (4 December, amendment 96, 96.5,
    item 3): in the last phase stop is withheld at a crash as well, by the same allow
    rule and with the same event, which names the case ``last phase`` and the crash's own
    reason. The crash's menu is otherwise today's: continue and reset (G1 has restarted
    the simulator already), and the run goes on."""
    decider = ScriptedDecider(decision("stop", reason="stand-in stop"))
    observer, evaluator, script = _asked_in(tmp_path, "densify", decider, crash=True)
    _run(observer, evaluator, len(script))  # no A4Stop: the stop is refused
    observer.close(search_returned=True)
    assert len(evaluator.calls) == len(script)
    trigger, state = decider.asked[0]
    assert (trigger.kind, trigger.at_eval_id) == ("crash", 2)
    assert (state.phase, state.phase_now, state.resumed) == (LAST, LAST, False)
    assert state.last_phase_stored is True  # the crash's own row is one of it
    assert a4.withheld_case(trigger, state) == "last phase"
    assert list(a4.available_actions(trigger, state)) == ["continue", "reset"]
    assert a4.withheld_actions(trigger, state) == {"stop": a4.STOP_WITHHELD_CRASH}
    kinds = _kinds(tmp_path)
    assert kinds[:3] == ["trigger", WITHHELD, "a4_error"] and "applied" not in kinds
    assert "'stop' is not available for this trigger" in _events(tmp_path)[2]["error"]
    line = _events(tmp_path)[1]
    assert (line["kind"], line["action"], line["case"]) == ("crash", "stop", "last phase")
    assert line["reason"] == a4.STOP_WITHHELD_CRASH == a4.LAST_PHASE_REASONS["crash"]
    assert "at this crash" in line["reason"] and "are not checked" in line["reason"]
    assert (line["phase"], line["phase_now"]) == (LAST, LAST)
    assert (line["resumed"], line["last_phase_stored"]) == (False, True)
    summary = json.loads((tmp_path / a4.SUMMARY_FILE).read_text("utf-8"))
    assert summary["withheld"] == {"crash: stop": 1}


def test_an_unconverged_base_in_the_last_phase_offers_no_stop(tmp_path):
    """Amendment 96, 96.5, item 3, at an unconverged base. The engine stores its base row
    first and asks next for a row of phase 0, so on HYSYS this trigger is decided before
    the last phase; the rule is the same at any request: here the stand-in asks at a
    request of the last phase, and then on a resume whose ledger holds a row of it."""
    decider = ScriptedDecider(decision("stop", reason="stand-in stop"))
    evaluator = FakeEvaluator([], script=[_fail(1, "base"), row(2, "densify")])
    observer = _observer(tmp_path, evaluator, decide=decider)
    _run(observer, evaluator, 2)  # no A4Stop: the stop is refused
    assert len(evaluator.calls) == 2
    trigger, state = decider.asked[0]
    assert (trigger.kind, trigger.at_eval_id) == ("base_unconverged", 1)
    assert (state.phase, state.phase_now) == ("base row", LAST)
    assert (state.resumed, state.last_phase_stored) == (False, False)
    assert a4.withheld_case(trigger, state) == "last phase"
    assert list(a4.available_actions(trigger, state)) == ["continue", "reset", "restart"]
    kinds = _kinds(tmp_path)
    assert kinds[:3] == ["trigger", WITHHELD, "a4_error"] and "applied" not in kinds
    line = _events(tmp_path)[1]
    assert (line["kind"], line["case"]) == ("base_unconverged", "last phase")
    assert line["reason"] == a4.STOP_WITHHELD_BASE
    assert line["reason"] == a4.LAST_PHASE_REASONS["base_unconverged"]
    assert "at this unconverged base" in line["reason"]
    observer.close(search_returned=True)
    summary = json.loads((tmp_path / a4.SUMMARY_FILE).read_text("utf-8"))
    assert summary["withheld"] == {"base_unconverged: stop": 1}
    # the base trigger left open, decided at a resume's replayed base request: the ledger
    # holds a row of the last phase, so the stored rows withhold its stop
    folder = tmp_path / "resume"
    folder.mkdir()
    decider = ScriptedDecider(decision("stop", reason="stand-in stop"))
    stored = [_fail(1, "base"), row(2, "backbone"), row(3, "densify")]
    evaluator = FakeEvaluator(stored, script=[1])
    observer = _observer(folder, evaluator, decide=decider)
    observer.wrap(evaluator.evaluate)(request("base"))  # no A4Stop: the stop is refused
    trigger, state = decider.asked[0]
    assert (trigger.kind, state.resumed) == ("base_unconverged", True)
    assert (state.phase, state.phase_now) == ("base row", "base row")
    assert state.last_phase_stored is True
    assert a4.withheld_case(trigger, state) == "last phase"
    line = _events(folder)[1]
    assert (line["event"], line["case"], line["reason"]) == (
        WITHHELD,
        "last phase",
        a4.STOP_WITHHELD_BASE,
    )
    assert (line["resumed"], line["last_phase_stored"]) == (True, True)


def test_the_prompt_and_the_check_hold_the_withheld_stop():
    state = _state(CLUSTER)
    assert state.phase == LAST
    user = a4.build_prompt(CLUSTER, state, a4.available_actions(CLUSTER, state))[1]
    assert list(json.loads(user.split(ACTIONS_NOW)[1])) == ["continue", "reset", "restart"]
    earlier = _state(CLUSTER, phase="COBYQA backbone")
    user = a4.build_prompt(CLUSTER, earlier, a4.available_actions(CLUSTER, earlier))[1]
    assert list(json.loads(user.split(ACTIONS_NOW)[1]))[-1] == "stop"
    # the system prompt says the allow rule in plain words, and why
    sentence = (
        "It is not offered once the search has reached its last phase "
        f"({LAST}), where a stop would stop the search before the engine's own stop "
        "rule, and until that rule ends the search the points found are not checked. "
        "At a cluster it is offered only when the cluster is decided at a search point "
        "of a phase before the last one, other than the first point after a resume: "
        "not at a check point (one that checks an earlier result) or at the first point "
        "after a resume (one that replays a stored point), whose phase is not the phase "
        "the search goes on in. The phase shown is that of the trigger's last row, so "
        "the point at which the trigger is decided can lie in a later phase."
    )
    assert sentence in " ".join(a4.SYSTEM_PROMPT.split())
    # the check refuses it with why, and keeps it where it is offered
    made, problems = a4.validate(answer("stop"), CLUSTER, state)
    assert made is None
    assert problems == [
        a4.STOP_WITHHELD + "; choose one of ['continue', 'reset', 'restart']"
    ]
    for trigger, shown in (
        (CLUSTER, earlier),
        (CRASH, _state(CRASH, phase="COBYQA backbone")),
        (BASE, _state(BASE, phase="base row")),
    ):
        made, problems = a4.validate(answer("stop"), trigger, shown)
        assert problems == [] and made.action == "stop"
    # a cluster of the backbone asked at the first request of the last phase: no stop
    boundary = _state(CLUSTER, phase="COBYQA backbone", phase_now=LAST)
    menu = a4.available_actions(CLUSTER, boundary)
    user = a4.build_prompt(CLUSTER, boundary, menu)[1]
    assert list(json.loads(user.split(ACTIONS_NOW)[1])) == ["continue", "reset", "restart"]
    assert "Phase of the search: COBYQA backbone." in user  # the row's phase, as before
    made, problems = a4.validate(answer("stop"), CLUSTER, boundary)
    assert made is None and problems[0].startswith(a4.STOP_WITHHELD)
    assert a4.withheld_case(CLUSTER, boundary) == "last phase"
    # a cluster of the backbone asked at a check request, or at the first request of a
    # resume: no stop either, each refused with its own case's reason
    assert a4.CHECK_PHASE == monitor.PHASES["drift_check"] == "check rows"
    for case, changes, why in (
        ("check point", {"phase_now": a4.CHECK_PHASE}, a4.STOP_WITHHELD_CHECK),
        ("resume", {"phase_now": "base row", "resumed": True}, a4.STOP_WITHHELD_RESUME),
    ):
        shown = _state(CLUSTER, phase="COBYQA backbone", **changes)
        assert a4.withheld_case(CLUSTER, shown) == case
        assert a4.WITHHELD_CASES[case] == why
        menu = list(a4.available_actions(CLUSTER, shown))
        assert menu == ["continue", "reset", "restart"]
        made, problems = a4.validate(answer("stop"), CLUSTER, shown)
        assert made is None and problems[0].startswith(why)
    # where two cases hold, the first in the allow rule's order is named (review of
    # the allow rule, should-fix 1): a cluster of the last phase at a resume or a check
    late = _state(CLUSTER, phase_now="base row", resumed=True)  # phase: the last one
    assert a4.withheld_case(CLUSTER, late) == "resume"
    late = _state(CLUSTER, phase_now=a4.CHECK_PHASE)
    assert a4.withheld_case(CLUSTER, late) == "check point"
    # a crash and an unconverged base (amendment 96, 96.5, item 3): before the last
    # phase today's menu, also at a check request and at the first request of a
    # resume; once the search has reached its last phase (the request, the row or a
    # stored row) no stop, the case named "last phase" with the kind's reason
    for changes in (
        {"phase": "COBYQA backbone"},
        {"phase": "COBYQA backbone", "phase_now": a4.CHECK_PHASE},
        {"phase": "COBYQA backbone", "phase_now": "base row", "resumed": True},
    ):
        for trigger in (CRASH, BASE):
            shown = _state(trigger, **changes)
            assert a4.withheld_case(trigger, shown) is None
            assert list(a4.available_actions(trigger, shown))[-1] == "stop"
    stored = {"last_phase_stored": True}
    for changes in (
        {"phase": LAST},
        {"phase": "COBYQA backbone", "phase_now": LAST},
        {"phase": LAST, "phase_now": a4.CHECK_PHASE},
        {"phase": LAST, "phase_now": "base row", "resumed": True},
        {"phase": a4.CHECK_PHASE, "phase_now": a4.CHECK_PHASE, **stored},
        {"phase": a4.CHECK_PHASE, "phase_now": "base row", "resumed": True, **stored},
    ):
        for trigger, why in (
            (CRASH, a4.STOP_WITHHELD_CRASH),
            (BASE, a4.STOP_WITHHELD_BASE),
        ):
            shown = _state(trigger, **changes)
            assert a4.withheld_case(trigger, shown) == "last phase"
            assert a4.withheld_actions(trigger, shown) == {"stop": why}
            assert "stop" not in a4.available_actions(trigger, shown)
            made, problems = a4.validate(answer("stop"), trigger, shown)
            assert made is None and problems[0].startswith(why)
    # through the decider: the refusal is fed back once and the next try is accepted
    harness = FakeHarness(answer("stop"), answer("continue"))
    made = _decider(harness)(CLUSTER, state)
    assert (made.action, made.source, made.tries) == ("continue", "llm", 2)
    call = harness.calls[0]
    assert call["outcomes"] == ["rejected", "accepted"]
    assert a4.STOP_WITHHELD in call["prompts"][1]


def test_a_stop_from_a_decider_that_ignores_the_menu_is_refused_and_the_run_goes_on(
    tmp_path,
):
    decider = ScriptedDecider(decision("stop", reason="stand-in stop"))
    observer, evaluator, script = _asked_in(tmp_path, "densify", decider)
    _run(observer, evaluator, len(script))  # no A4Stop
    assert len(evaluator.calls) == len(script)
    kinds = _kinds(tmp_path)
    assert kinds[:3] == ["trigger", WITHHELD, "a4_error"] and "applied" not in kinds
    assert "'stop' is not available for this trigger" in _events(tmp_path)[2]["error"]


def test_a_cluster_that_the_backbones_last_row_completes_is_asked_with_no_stop(tmp_path):
    """The review's should-fix (4 December): a trigger is decided at the request after its
    last row, so a cluster that the backbone's last row completes is decided at the first
    request of the last phase. A stop there would end the search in that phase with no
    stop rule, so it is withheld too; the phase A4 is shown stays the row's, and the
    record names both."""
    decider = ScriptedDecider(decision("stop", reason="stand-in stop"))
    script = [
        _fail(2, "backbone"),
        _fail(3, "backbone"),
        _fail(4, "backbone"),  # the backbone's last row completes the cluster
        row(5, "densify"),  # the first row of the last phase: A4 is asked at its request
    ]
    evaluator = FakeEvaluator([row(1, "base")], script=script)
    observer = _observer(tmp_path, evaluator, decide=decider)
    _run(observer, evaluator, len(script))  # no A4Stop: the stop is refused
    assert len(evaluator.calls) == len(script)
    trigger, state = decider.asked[0]
    assert (trigger.kind, trigger.at_eval_id) == ("cluster", 4)
    assert evaluator.calls[3][1].origin == "densify"
    assert (state.phase, state.phase_now) == ("COBYQA backbone", LAST)
    assert list(a4.available_actions(trigger, state)) == ["continue", "reset", "restart"]
    kinds = _kinds(tmp_path)
    assert kinds[:3] == ["trigger", WITHHELD, "a4_error"] and "applied" not in kinds
    line = _events(tmp_path)[1]
    assert (line["action"], line["phase"], line["phase_now"]) == (
        "stop",
        "COBYQA backbone",
        LAST,
    )
    assert (line["case"], line["reason"]) == ("last phase", a4.STOP_WITHHELD)
    # a stored state of the same ledger is asked in the next stored row's phase: the
    # same menu (the model check on stored windows)
    stored = a4.stored_state(trigger, evaluator.ledger.rows, VARIABLES, 40)
    assert (stored.phase, stored.phase_now) == ("COBYQA backbone", LAST)
    assert list(a4.available_actions(trigger, stored)) == ["continue", "reset", "restart"]
    # with no later row it is not known, and the row's phase decides
    alone = a4.stored_state(trigger, evaluator.ledger.rows[:4], VARIABLES, 40)
    assert alone.phase_now is None
    assert list(a4.available_actions(trigger, alone))[-1] == "stop"


def test_a_cluster_decided_at_a_check_request_offers_no_stop(tmp_path):
    """The advising session's ruling of about 10:55 on 4 December (amendment 87), case
    ``check point``: the backbone issues a drift check at its drift checkpoints
    (``engine/backbone.py``), so a cluster that a backbone row completes can be decided at
    a check request, after which the phase the search goes on in is not known. Its stop
    is withheld with the case's own reason; the check row stays out of the cluster, and
    the run goes on."""
    decider = ScriptedDecider(decision("stop", reason="stand-in stop"))
    script = [
        _fail(2, "backbone"),
        _fail(3, "backbone"),
        _fail(4, "backbone"),  # completes the cluster
        row(5, "drift_check"),  # a check row: A4 is asked at its request
        row(6, "backbone"),
    ]
    evaluator = FakeEvaluator([row(1, "base")], script=script)
    observer = _observer(tmp_path, evaluator, decide=decider)
    _run(observer, evaluator, len(script))  # no A4Stop: the stop is refused
    assert len(evaluator.calls) == len(script) and len(decider.asked) == 1
    trigger, state = decider.asked[0]
    assert (trigger.kind, trigger.at_eval_id) == ("cluster", 4)
    assert trigger.eval_ids == (1, 2, 3, 4)  # the base row and the three failures
    assert evaluator.calls[3][1].origin == "drift_check"
    assert (state.phase, state.phase_now, state.resumed) == (
        "COBYQA backbone",
        a4.CHECK_PHASE,
        False,
    )
    assert a4.withheld_case(trigger, state) == "check point"
    assert list(a4.available_actions(trigger, state)) == ["continue", "reset", "restart"]
    kinds = _kinds(tmp_path)
    assert kinds[:3] == ["trigger", WITHHELD, "a4_error"] and "applied" not in kinds
    line = _events(tmp_path)[1]
    assert (line["case"], line["reason"], line["resumed"]) == (
        "check point",
        a4.STOP_WITHHELD_CHECK,
        False,
    )
    assert (line["phase"], line["phase_now"]) == ("COBYQA backbone", a4.CHECK_PHASE)
    # the model check on stored windows asks in the next stored row's phase: the same case
    stored = a4.stored_state(trigger, evaluator.ledger.rows, VARIABLES, 40)
    assert (stored.phase_now, stored.resumed) == (a4.CHECK_PHASE, False)
    assert a4.withheld_case(trigger, stored) == "check point"


def test_a_cluster_carried_over_a_resume_loses_its_stop_once(tmp_path):
    """The advising session's ruling of about 10:55 on 4 December (amendment 87), case
    ``resume``: a cluster that an earlier invocation left open is decided at the resume's
    first request, a replayed one of an early phase, whose phase is not the phase the
    search goes on in. Its stop is withheld whether a row of the last phase is stored or
    not (a deadline just before the first densify request stores none: the launcher
    checks the deadline before the observer's pre-hook). The cost: an early cluster
    carried over a resume loses its stop once; the next cluster, decided live at a search
    request of an early phase, offers it again."""
    stored = [
        row(1, "base"),
        _fail(2, "backbone"),
        _fail(3, "backbone"),
        _fail(4, "backbone"),  # the cluster, left open: no closing line
    ]
    later = [
        *(row(i, "backbone") for i in range(5, 12)),
        # the next cluster, once the first one's cooldown has passed
        *(_fail(i, "backbone") for i in (12, 13, 14)),
        row(15, "backbone"),  # A4 is asked at its request
    ]
    for tail in ([row(5, "densify")], []):
        folder = tmp_path / ("with_densify" if tail else "without_densify")
        folder.mkdir()
        decider = ScriptedDecider(*[decision("stop", reason="stand-in stop")] * 2)
        script = [1] if tail else [1, 2, 3, 4, *later]  # served rows, then new ones
        evaluator = FakeEvaluator([*stored, *tail], script=script)
        observer = _observer(folder, evaluator, decide=decider)
        assert observer._pending is not None and observer._pending.at_eval_id == 4
        evaluate = observer.wrap(evaluator.evaluate)
        evaluate(request("base"))  # no A4Stop: the stop is refused
        trigger, state = decider.asked[0]
        assert (trigger.kind, trigger.at_eval_id) == ("cluster", 4)
        assert (state.phase, state.phase_now, state.resumed) == (
            "COBYQA backbone",
            "base row",
            True,
        )
        assert a4.withheld_case(trigger, state) == "resume"
        menu = list(a4.available_actions(trigger, state))
        assert menu == ["continue", "reset", "restart"]
        kinds = _kinds(folder)
        assert kinds[:3] == ["trigger", WITHHELD, "a4_error"] and "applied" not in kinds
        line = _events(folder)[1]
        assert (line["case"], line["reason"], line["resumed"]) == (
            "resume",
            a4.STOP_WITHHELD_RESUME,
            True,
        )
        assert (line["phase"], line["phase_now"]) == ("COBYQA backbone", "base row")
        if tail:
            continue
        # the run goes on: rows 2 to 4 served, rows 5 to 14 new; the next cluster, decided
        # live at the request of a backbone row, offers stop again
        for _ in range(len(later) + 2):
            evaluate(_next_request(evaluator))
        with pytest.raises(monitor.A4Stop, match="stop chosen at the cluster trigger"):
            evaluate(_next_request(evaluator))
        assert len(decider.asked) == 2
        again, shown = decider.asked[1]
        assert (again.kind, again.at_eval_id) == ("cluster", 14)
        assert (shown.phase, shown.phase_now, shown.resumed) == (
            "COBYQA backbone",
            "COBYQA backbone",
            False,
        )
        assert a4.withheld_case(again, shown) is None
        assert list(a4.available_actions(again, shown))[-1] == "stop"
        assert _kinds(folder) == [
            "trigger",
            WITHHELD,
            "a4_error",
            "trigger",
            "decision",
            "applied",
        ]


def test_a_last_phase_cluster_carried_over_a_resume_is_named_by_its_request(tmp_path):
    """The review of the allow rule (4 December), should-fix 1: where two cases hold, the
    first in the allow rule's order is named. A deadline just after a densify row
    completes a cluster leaves it open; on the resume it is decided at the replayed base
    request, so its line names the case ``resume`` with its reason, in step with the
    line's ``phase_now`` and ``resumed``."""
    stored = [
        row(1, "base"),
        row(2, "backbone"),
        _fail(3, "densify"),
        _fail(4, "densify"),
        _fail(5, "densify"),  # the cluster, left open: no closing line
    ]
    decider = ScriptedDecider(decision("stop", reason="stand-in stop"))
    evaluator = FakeEvaluator(stored, script=[1])  # the base row, served
    observer = _observer(tmp_path, evaluator, decide=decider)
    observer.wrap(evaluator.evaluate)(request("base"))  # no A4Stop: the stop is refused
    trigger, state = decider.asked[0]
    assert (trigger.kind, trigger.at_eval_id) == ("cluster", 5)
    assert (state.phase, state.phase_now, state.resumed) == (LAST, "base row", True)
    assert a4.withheld_case(trigger, state) == "resume"
    assert "stop" not in a4.available_actions(trigger, state)
    kinds = _kinds(tmp_path)
    assert kinds[:3] == ["trigger", WITHHELD, "a4_error"] and "applied" not in kinds
    line = _events(tmp_path)[1]
    assert (line["case"], line["reason"]) == ("resume", a4.STOP_WITHHELD_RESUME)
    assert (line["phase"], line["phase_now"], line["resumed"]) == (
        LAST,
        "base row",
        True,
    )
    # the same cluster decided live, at a request of its own phase: the last phase
    live = replace(state, phase_now=LAST, resumed=False)
    assert a4.withheld_case(trigger, live) == "last phase"


def test_the_summary_counts_a_withheld_action_once_per_trigger():
    """Review of 4 December, nit 2: a trigger asked again after an interruption has a
    line for each time it was asked; the summary counts the trigger once."""
    line = {"event": WITHHELD, "trigger_id": "t1", "kind": "cluster", "action": "stop"}
    lines = [line, dict(line), {**line, "trigger_id": "t2"}]
    assert a4.event_counts(lines)["withheld"] == {"cluster: stop": 2}


def test_failed_last_phase_rows_end_at_the_engines_own_stop_and_stay_in_the_record(
    monkeypatch, tmp_path
):
    """The bench search's shape on the stand-in: every densify row fails, and the model
    answers stop first at each cluster it is asked about. Stop is not on the menu, so the
    refusal goes back to it, and the search runs to the engine's own end with a stop rule
    (the launcher then runs F1, F2 and A3 on the rows found). Nothing is hidden: every
    failed row stays in the ledger, and A4's log keeps each trigger with its window."""
    _proposals(monkeypatch)
    backend, evaluator, args = _engine(tmp_path)
    folder = evaluator.ledger.folder
    harness = FakeHarness(*[answer("stop"), answer("continue")] * 20)
    observer = monitor.A4Observer(
        session=evaluator.session,
        evaluator=evaluator,
        events_path=folder / a4.EVENTS_FILE,
        decide=a4.make_decider("ctx", run_agent=harness.run_agent),
    )

    def search(evaluate, rows, **kwargs):
        def failing(request):  # every row of the last phase fails
            regions = (fake.Region("column_cap", {}),)
            backend.regions = regions if request.origin == "densify" else ()
            return evaluate(request)

        return loop.run_search(failing, rows, **kwargs)

    result = monitor.guarded_search(
        _Guard(), evaluator, search, observer=observer, **args
    )
    assert result.stop_rule in a4.STOP_RULES  # the engine's own end, not A4Stop
    assert _search_json(folder)["stop_rule"] == result.stop_rule
    densify = [r for r in evaluator.ledger.rows if r["origin"] == "densify"]
    assert len(densify) >= 3
    assert all(r["gate"]["status"] != "ok" for r in densify)  # each one kept
    events = _events(folder)
    clusters = [e for e in events if e["event"] == "trigger" and e["phase"] == LAST]
    asked = [e for e in events if e["event"] == "decision"]
    withheld = [e for e in events if e["event"] == WITHHELD]
    assert clusters and asked and len(withheld) == len(asked)
    assert {e["kind"] for e in clusters + asked + withheld} == {"cluster"}
    assert all((w["action"], w["phase"]) == ("stop", LAST) for w in withheld)
    assert all(
        (d["action"], d["source"], d["tries"]) == ("continue", "llm", 2) for d in asked
    )
    assert not [e for e in events if e["event"] == "applied" and e["action"] == "stop"]
    for call in harness.calls:
        assert "stop" not in json.loads(call["prompts"][0].split(ACTIONS_NOW)[1])
        assert call["outcomes"] == ["rejected", "accepted"]
    ledger = {r["eval_id"]: r for r in evaluator.ledger.rows}
    for trigger in clusters:  # each window names its rows and their failure labels
        assert all(i in ledger for i in trigger["eval_ids"])
        failed = [i for i in trigger["eval_ids"] if ledger[i]["gate"]["status"] != "ok"]
        assert len(failed) >= 3 and trigger["failure_labels"].count(None) == len(
            trigger["eval_ids"]
        ) - len(failed)


@pytest.mark.parametrize("origin", ["screening", "init", "backbone"])
def test_a_crash_and_an_unconverged_base_before_the_last_phase_keep_stop(tmp_path, origin):
    """Amendment 96, 96.5, item 3: outside the last phase a crash and an unconverged base
    keep today's menu, stop included, and a stop chosen there ends the search as before."""
    decider = ScriptedDecider(decision("stop", reason="stand-in stop"))
    observer, evaluator, script = _asked_in(tmp_path, origin, decider, crash=True)
    with pytest.raises(monitor.A4Stop, match="stop chosen at the crash trigger"):
        _run(observer, evaluator, len(script))
    trigger, state = decider.asked[0]
    assert trigger.kind == "crash"
    assert state.phase == state.phase_now == monitor.PHASES[origin] != LAST
    assert (state.resumed, state.last_phase_stored) == (False, False)
    assert a4.withheld_case(trigger, state) is None
    assert list(a4.available_actions(trigger, state)) == ["continue", "reset", "stop"]
    assert _kinds(tmp_path) == ["trigger", "decision", "applied"]
    folder = tmp_path / "base"
    folder.mkdir()
    decider = ScriptedDecider(decision("stop", reason="stand-in stop"))
    evaluator = FakeEvaluator([], script=[_fail(1, "base"), row(2, origin)])
    observer = _observer(folder, evaluator, decide=decider)
    with pytest.raises(monitor.A4Stop, match="stop chosen at the base_unconverged trigger"):
        _run(observer, evaluator, 2)
    trigger, state = decider.asked[0]
    assert (state.phase, state.phase_now) == ("base row", monitor.PHASES[origin])
    assert a4.withheld_case(trigger, state) is None
    menu = list(a4.available_actions(trigger, state))
    assert menu == ["continue", "reset", "restart", "stop"]
    assert _kinds(folder) == ["trigger", "decision", "applied"]


@pytest.mark.parametrize(
    "stored, script, seen, case",
    [
        # live: a crash of the backbone asked at a drift check request: today's menu
        (
            [],
            [row(2, "backbone", crash=True), row(3, "drift_check"), row(4, "backbone")],
            ("COBYQA backbone", a4.CHECK_PHASE, False, False),
            None,
        ),
        # live: a crash of the last phase asked at a drift check request
        (
            [],
            [row(2, "densify", crash=True), row(3, "drift_check"), row(4, "densify")],
            (LAST, a4.CHECK_PHASE, False, True),
            "last phase",
        ),
        # live: a crash at a drift check of the last phase, asked at the next densify request
        (
            [],
            [row(2, "densify"), row(3, "drift_check", crash=True), row(4, "densify")],
            (a4.CHECK_PHASE, LAST, False, True),
            "last phase",
        ),
        # on a resume: a crash at a drift check of the backbone, left open by a deadline
        (
            [row(2, "backbone"), row(3, "drift_check", crash=True)],
            [1],
            (a4.CHECK_PHASE, "base row", True, False),
            None,
        ),
        # on a resume: a crash at a drift check of the last phase, left open by a deadline
        (
            [row(2, "densify"), row(3, "drift_check", crash=True)],
            [1],
            (a4.CHECK_PHASE, "base row", True, True),
            "last phase",
        ),
        # the stated limit (review of this change, should-fix 1): a crash on the
        # backbone's last row, left open by a deadline at the first request of the last
        # phase, which the launcher checks before the observer's pre-hook; decided on the
        # resume with no row of the last phase stored, it keeps stop, though decided live
        # at that request it would lose it
        (
            [row(2, "backbone"), row(3, "backbone", crash=True)],
            [1],
            ("COBYQA backbone", "base row", True, False),
            None,
        ),
    ],
)
def test_a_crash_at_a_check_request_or_a_resume_keeps_or_loses_stop_by_its_phase_alone(
    tmp_path, stored, script, seen, case
):
    """Amendment 96, 96.5, item 3, where two cases would hold: the cases ``resume`` and
    ``check point`` are a cluster's, so at a crash only the last phase withholds stop, and
    its line names ``last phase`` whatever the request. Before the last phase a crash
    decided at a check request or at the first request of a resume keeps stop; in it, its
    stop is withheld at such a request too, by the crash's row, by the request or by a
    stored row of the last phase (a crash at a drift check, on a resume). The last case
    pins the stated limit of ``a4.withheld_case``: the stored rows show only a phase the
    search has reached."""
    decider = ScriptedDecider(decision("continue"))
    evaluator = FakeEvaluator([row(1, "base"), *stored], script=script)
    observer = _observer(tmp_path, evaluator, decide=decider)
    if stored:  # the same command again: the crash left open is decided first
        assert observer._pending is not None and observer._pending.kind == "crash"
        observer.wrap(evaluator.evaluate)(request("base"))
    else:
        _run(observer, evaluator, len(script))
    trigger, state = decider.asked[0]
    assert trigger.kind == "crash" and len(decider.asked) == 1
    assert (state.phase, state.phase_now, state.resumed, state.last_phase_stored) == seen
    assert a4.withheld_case(trigger, state) == case
    menu = list(a4.available_actions(trigger, state))
    assert menu == (["continue", "reset", "stop"] if case is None else ["continue", "reset"])
    withheld = [e for e in _events(tmp_path) if e["event"] == WITHHELD]
    if case is None:
        assert withheld == []
    else:
        assert [(w["case"], w["reason"]) for w in withheld] == [
            ("last phase", a4.STOP_WITHHELD_CRASH)
        ]
        assert (withheld[0]["resumed"], withheld[0]["last_phase_stored"]) == seen[2:]
    assert "a4_error" not in _kinds(tmp_path)  # continue is on every menu


def test_a_try_of_record_ended_at_an_undecided_crash_resumes_without_asking_again(
    tmp_path,
):
    """The stated limit of amendment 96, 96.5, item 3: in a try of record the drill's
    crash (the only crash that ends one when the model gives no decision, amendment 155,
    155.3, item 2), here of the last phase, ends the search before the next point when
    the model does not decide it,
    though stop is withheld from A4's menu there. The crash has its closing line, so the
    same command run again resumes: the resumed observer has nothing pending, asks
    nothing again for that crash, and the search goes on."""
    evaluator = FakeEvaluator([row(1, "base")], script=[row(2, crash=True), row(3)])
    decider = ScriptedDecider(a4.fallback("rejected_3"))
    first = _observer(
        tmp_path, evaluator, decide=decider, stop_on_fallback=True, drill=_LineDrill(1)
    )
    evaluate = first.wrap(evaluator.evaluate)
    evaluate(request())
    with pytest.raises(monitor.A4Stop, match="crash trigger not decided by the model"):
        evaluate(request())
    first.close(search_returned=False)
    assert _kinds(tmp_path) == ["crash_drill", "trigger", WITHHELD, "decision"]
    assert _events(tmp_path)[0]["before_eval_id"] == 2  # the drill's line, its row
    assert _events(tmp_path)[2]["case"] == "last phase"
    assert _events(tmp_path)[3]["source"] == "fallback"
    assert len(evaluator.calls) == 1  # row 3 was never solved

    evaluator.script = [1, 2, row(3)]  # the same command again: two served rows, one new
    again = ScriptedDecider()
    second = _observer(
        tmp_path, evaluator, decide=again, stop_on_fallback=True, drill=_LineDrill(1)
    )
    assert second._pending is None
    evaluate = second.wrap(evaluator.evaluate)
    for _ in range(3):
        evaluate(request())
    second.close(search_returned=True)
    assert again.asked == [] and evaluator.ledger.rows[-1]["eval_id"] == 3
    assert _kinds(tmp_path) == ["crash_drill", "trigger", WITHHELD, "decision"]


@pytest.mark.parametrize(
    "changes, case",
    [
        ({"resumed": True, "phase_now": a4.CHECK_PHASE}, "resume"),  # resume first
        ({"resumed": True, "phase_now": "base row"}, "resume"),  # its row: the last phase
        ({"phase_now": a4.CHECK_PHASE}, "check point"),  # its row: the last phase
        (
            {"resumed": True, "phase_now": a4.CHECK_PHASE, "last_phase_stored": True},
            "resume",
        ),
        (
            {
                "phase": "COBYQA backbone",
                "phase_now": "COBYQA backbone",
                "last_phase_stored": True,
            },
            None,
        ),
    ],
)
def test_where_two_cases_hold_at_a_cluster_the_first_in_the_rules_order_is_named(
    changes, case
):
    """Amendment 91, 91.3 (tests owed): at a cluster the cases are tried in the allow
    rule's order, resume, check point, last phase, and the first that holds is named with
    its own reason: resume before check point. The stored rows do not enter a cluster's
    rule (the ruling of about 10:55): in a live run a cluster is never decided at a search
    request of an early phase once a row of the last phase is stored."""
    shown = _state(CLUSTER, **changes)  # the cluster's row: the last phase, unless changed
    assert a4.withheld_case(CLUSTER, shown) == case
    if case is None:
        assert a4.withheld_actions(CLUSTER, shown) == {}
    else:
        assert a4.withheld_actions(CLUSTER, shown) == {"stop": a4.WITHHELD_CASES[case]}
        assert a4.withheld_reason(CLUSTER, case) == a4.WITHHELD_CASES[case]


@pytest.mark.parametrize("origin", ["eps_pair", "verify"])
def test_a_cluster_decided_at_any_check_request_offers_no_stop(tmp_path, origin):
    """Amendment 91, 91.3 (tests owed): every check request is the case ``check point``,
    not a drift check only: an ``eps_pair`` request (the engine's epsilon checks when
    phase 1 ends) and a ``verify`` request. Today's launcher runs the front's
    verification on an evaluator of its own, with no observer, so A4 never sees a
    ``verify`` request; the case pins the rule should one reach it."""
    decider = ScriptedDecider(decision("stop", reason="stand-in stop"))
    script = [
        _fail(2, "init"),
        _fail(3, "init"),
        _fail(4, "init"),  # completes the cluster
        row(5, origin),  # a check row: A4 is asked at its request
        row(6, "backbone"),
    ]
    evaluator = FakeEvaluator([row(1, "base")], script=script)
    observer = _observer(tmp_path, evaluator, decide=decider)
    _run(observer, evaluator, len(script))  # no A4Stop: the stop is refused
    assert len(evaluator.calls) == len(script) and len(decider.asked) == 1
    trigger, state = decider.asked[0]
    assert (trigger.kind, trigger.at_eval_id) == ("cluster", 4)
    assert evaluator.calls[3][1].origin == origin
    assert monitor.PHASES[origin] == a4.CHECK_PHASE
    assert (state.phase, state.phase_now, state.resumed) == (
        monitor.PHASES["init"],
        a4.CHECK_PHASE,
        False,
    )
    assert a4.withheld_case(trigger, state) == "check point"
    assert list(a4.available_actions(trigger, state)) == ["continue", "reset", "restart"]
    kinds = _kinds(tmp_path)
    assert kinds[:3] == ["trigger", WITHHELD, "a4_error"] and "applied" not in kinds
    line = _events(tmp_path)[1]
    assert (line["case"], line["reason"]) == ("check point", a4.STOP_WITHHELD_CHECK)
    assert (line["phase"], line["phase_now"]) == (monitor.PHASES["init"], a4.CHECK_PHASE)


def test_the_model_check_counts_rows_of_the_last_phase_only_up_to_the_trigger():
    """Review of amendment 96's change, should-fix 2: ``stored_state`` reads
    ``last_phase_stored`` from the rows up to the trigger's last row, as the live ledger
    holds them when A4 is asked. A crash of the backbone keeps stop in the model check
    though rows of the last phase follow it in the ledger, as a live observer offers it
    there; a crash at a drift check of the last phase with no row after it loses it by
    the stored rows alone, with the crash's reason."""
    rows = [
        row(1, "base"),
        row(2, "backbone", crash=True),  # a crash of the backbone; a backbone row follows
        row(3, "backbone"),
        row(4, "densify"),
        row(5, "drift_check", crash=True),  # a crash at a drift check of the last phase
        row(6, "densify"),
    ]
    triggers = monitor.TriggerScanner(monitor.A4Settings()).scan_all(rows)
    assert [(t.kind, t.at_eval_id) for t in triggers] == [("crash", 2), ("crash", 5)]
    early, late = triggers
    state = a4.stored_state(early, rows, VARIABLES, 40)
    assert (state.phase, state.phase_now) == ("COBYQA backbone", "COBYQA backbone")
    assert (state.resumed, state.last_phase_stored) == (False, False)
    assert a4.withheld_case(early, state) is None
    assert list(a4.available_actions(early, state)) == ["continue", "reset", "stop"]
    # the crash at the drift check with no row after it: neither its row nor a request
    # shows the last phase, and the stored densify row withholds its stop
    state = a4.stored_state(late, rows[:5], VARIABLES, 40)
    assert (state.phase, state.phase_now) == (a4.CHECK_PHASE, None)
    assert (state.resumed, state.last_phase_stored) == (False, True)
    assert a4.withheld_case(late, state) == "last phase"
    assert a4.withheld_actions(late, state) == {"stop": a4.STOP_WITHHELD_CRASH}
    assert list(a4.available_actions(late, state)) == ["continue", "reset"]
    # with the next densify row stored, the request of the last phase withholds it too
    state = a4.stored_state(late, rows, VARIABLES, 40)
    assert (state.phase_now, state.last_phase_stored) == (LAST, True)
    assert a4.withheld_case(late, state) == "last phase"
