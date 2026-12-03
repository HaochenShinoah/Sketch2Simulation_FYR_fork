"""G2, the recovery ladder (sketch2sim/optim/recovery.py), and G1's error exit
(sketch2sim/optim/monitor.py), on stand-ins and on the fake HYSYS backend.

Every number is a fixture, never a HYSYS result. No test waits in real time: the backend's
clock is virtual. No test can start HYSYS: the fake's guard is autouse, and every
HysysSession comes from FakeHysys.session(). The renderings tested are those of
orch_decisions_l_ladder.md (auto mode, for Haochen's confirmation).

What no test here can show: that any rung cures a failed point on HYSYS. A failure region of
the fake is deterministic in x and a Reset "cures nothing inside" it
(orch_decisions_g_fake_backend.md, point 10). The cures shown below come from stand-ins
marked SYNTHETIC: ScriptedContext (a scripted LadderContext) and PathFake (a fake whose
failure depends on the path). No probe records any of their behaviours.

The fake serves neither a bed's TubeDiameterValue, NumberOfTubes nor VoidFraction, so this
file wraps the beds in a stand-in, as tests/optim/test_evaluator.py does (copied, not
imported). TestItems checks session I's items I1 to I3, built in evaluator.py.
"""

from __future__ import annotations

import ast
import json
import math
from pathlib import Path
from types import SimpleNamespace

import pytest

from sketch2sim.optim import evaluator as ev
from sketch2sim.optim import gate, monitor, recovery
from sketch2sim.optim.constraints import Read
from sketch2sim.optim.evaluator import CHECK_ORIGINS, SEARCH_ORIGINS
from sketch2sim.optim.gate import FAILURE_LABELS
from sketch2sim.optim.hysys import (
    RestartLimit,
    SessionError,
    SessionTimeout,
    StartRefused,
    census,
)
from sketch2sim.optim.hysys.com_facts import load_registry
from sketch2sim.optim.run_folder import RunFolder, RunFolderError
from sketch2sim.optim.settings import settings_sha256
from sketch2sim.optim.variables import parse_variables

from . import fake_hysys as fake
from .fake_hysys import no_real_hysys  # noqa: F401  (the autouse guard)

LADDER_LABELS = tuple(
    label for label in FAILURE_LABELS if label not in ("timeout", "no_product")
)

# The pins of item I4, keyed by the pair (Ladder.version, EVALUATION_CODE_VERSION): a
# change of the ladder's table must come with a bump of both versions and a new entry here.
# Keep historical entries. E1-only bumps retain the same ladder and digest.
PINS = {
    ("1", "1"): "1e772f5315e1761f55aba64fd02facc93200cf143b000732516bb0c1b353b961",
    ("1", "2"): "1e772f5315e1761f55aba64fd02facc93200cf143b000732516bb0c1b353b961",
    ("1", "3"): "1e772f5315e1761f55aba64fd02facc93200cf143b000732516bb0c1b353b961",
    ("1", "4"): "1e772f5315e1761f55aba64fd02facc93200cf143b000732516bb0c1b353b961",
}


def never_gone() -> bool:
    return False


# == the table, the rule and the registry =====================================================


class TestNoLadder:
    """Row G2: the ladder serves search rows only; a check row, a no_product point and a
    timeout point get none (decided; orch_brief_L_ladder.md, "Decided, not asked
    again")."""

    @pytest.mark.parametrize("origin", CHECK_ORIGINS)
    @pytest.mark.parametrize("label", FAILURE_LABELS)
    def test_a_check_row_gets_no_ladder(self, origin, label):
        assert recovery.ladder_applies(origin=origin, label=label) is False

    @pytest.mark.parametrize("origin", SEARCH_ORIGINS)
    @pytest.mark.parametrize("label", ["timeout", "no_product"])
    def test_timeout_and_no_product_get_no_ladder(self, origin, label):
        assert recovery.ladder_applies(origin=origin, label=label) is False

    @pytest.mark.parametrize("origin", SEARCH_ORIGINS)
    @pytest.mark.parametrize("label", LADDER_LABELS)
    def test_every_other_failed_search_row_reaches_the_ladder(self, origin, label):
        assert recovery.ladder_applies(origin=origin, label=label) is True

    @pytest.mark.parametrize("origin", SEARCH_ORIGINS + CHECK_ORIGINS)
    def test_a_point_whose_stage_1_passed_gets_none(self, origin):
        assert recovery.ladder_applies(origin=origin, label=None) is False

    def test_the_seven_labels_are_the_nine_but_two(self):
        assert len(FAILURE_LABELS) == 9 and len(LADDER_LABELS) == 7
        assert recovery.NO_LADDER_LABELS == ("timeout", "no_product")

    @pytest.mark.parametrize(
        ("origin", "label"),
        [
            ("bayes", "sentinel"),  # a retired decision-14 origin
            ("Bayes", "sentinel"),
            ("screening", "unconverged"),
            ("screening", ""),
            ("screening", "Timeout"),
        ],
    )
    def test_an_origin_or_a_label_outside_the_lists_is_refused(self, origin, label):
        with pytest.raises(ValueError):
            recovery.ladder_applies(origin=origin, label=label)

    def test_the_arguments_are_keywords(self):
        with pytest.raises(TypeError):
            recovery.ladder_applies("screening", "sentinel")  # type: ignore[misc]


class TestTable:
    """Points 1 to 3 and item I4 of orch_decisions_l_ladder.md."""

    def test_the_label_table(self):
        assert recovery.LABEL_RUNGS == {
            "column_unconverged": (1, 2, 3, 4),
            "recycle_unconverged": (1, 2, 4),
            "sentinel": (1, 2, 4),
            "balance": (1, 2, 4),
            "over_specified": (),
            "spec_not_met": (),
            "com_error": (),
        }
        assert set(recovery.LABEL_RUNGS) == set(LADDER_LABELS)

    def test_the_budgets_the_halvings_and_the_cold_mode_rungs(self):
        assert recovery.RUNG_NAMES == {
            1: "resolve",
            2: "halve",
            3: "column",
            4: "reopen",
        }
        assert recovery.RUNG_ACTIONS == {
            1: "resolve",
            2: "halve",
            3: "column_reset",
            4: "reopen",
        }
        assert recovery.RUNG_STEPS == {1: 2, 2: 3, 3: 1, 4: 1}
        assert sum(recovery.RUNG_STEPS.values()) == 7  # at most 7 solves per point
        assert recovery.RUNG_REOPENS == {1: 0, 2: 0, 3: 0, 4: 1}
        assert recovery.HALVINGS == 1
        assert recovery.COLD_MODE_RUNGS == (1, 2, 3)

    def test_the_table_digest_is_pinned_to_the_version_pair(self):
        pair = (
            recovery.Ladder(hysys_gone=never_gone).version,
            ev.EVALUATION_CODE_VERSION,
        )
        assert pair in PINS, (
            f"no pin for the versions {pair}: a new Ladder.version needs a new "
            "EVALUATION_CODE_VERSION from session I (through the orchestrator) before its "
            "pin is added (item I4)"
        )
        assert recovery.table_digest() == PINS[pair], (
            "the ladder's table changed without its versions: bump recovery.LADDER_VERSION, "
            "ask session I for a bump of EVALUATION_CODE_VERSION, then pin the new pair"
        )

    def test_each_ladder_version_pins_one_table_and_each_evaluator_one_ladder(self):
        ladders = {ladder for ladder, _ in PINS}
        evaluator_versions = {evaluation for _, evaluation in PINS}
        ladder_tables = {(ladder, digest) for (ladder, _), digest in PINS.items()}
        assert len(ladder_tables) == len(ladders)
        assert len(evaluator_versions) == len(PINS)

    def test_the_table_must_be_the_one_climb_runs(self, monkeypatch):
        recovery._check_table()  # the built table passes
        swapped = {1: "halve", 2: "resolve", 3: "column", 4: "reopen"}
        monkeypatch.setattr(recovery, "RUNG_NAMES", swapped)
        with pytest.raises(RuntimeError, match="change of the code"):
            recovery._check_table()
        monkeypatch.undo()
        actions = {**recovery.RUNG_ACTIONS, 3: "column_clear_estimates"}
        monkeypatch.setattr(recovery, "RUNG_ACTIONS", actions)
        with pytest.raises(RuntimeError, match="change of the code"):
            recovery._check_table()
        monkeypatch.undo()
        rungs = tuple(
            recovery.Action(a.rung, a.name, a.members, True, a.reason)
            if a.name == "column_clear_estimates"
            else a
            for a in recovery.RUNGS
        )
        monkeypatch.setattr(recovery, "RUNGS", rungs)
        with pytest.raises(RuntimeError, match="marked built"):
            recovery._check_table()

    def test_the_ladder_declares_its_version(self):
        assert recovery.Ladder(hysys_gone=never_gone).version == recovery.LADDER_VERSION
        ladder = recovery.Ladder(hysys_gone=never_gone, integer_ids=["b", "a", "a"])
        assert ladder.version == f"{recovery.LADDER_VERSION};integer_ids=a,b"
        assert ladder.integer_ids == ("a", "b")

    @pytest.mark.parametrize(
        ("name", "value"),
        [
            ("RUNG_STEPS", {1: 2, 2: 3, 3: 1, 4: 2}),
            ("RUNG_REOPENS", {1: 0, 2: 0, 3: 0, 4: 2}),
            ("COLD_MODE_RUNGS", ()),
            ("HALVINGS", 2),
            ("NO_LADDER_LABELS", ("timeout",)),
            ("RUNG_NAMES", {1: "halve", 2: "resolve", 3: "column", 4: "reopen"}),
            (
                "RUNG_ACTIONS",
                {1: "halve", 2: "resolve", 3: "column_reset", 4: "reopen"},
            ),
        ],
    )
    def test_the_digest_moves_with_each_part_of_the_table(
        self, monkeypatch, name, value
    ):
        before = recovery.table_digest()
        monkeypatch.setattr(recovery, name, value)
        assert recovery.table_digest() != before

    def test_the_digest_moves_with_the_label_table_and_the_actions(self, monkeypatch):
        before = recovery.table_digest()
        table = dict(recovery.LABEL_RUNGS, balance=())
        monkeypatch.setattr(recovery, "LABEL_RUNGS", table)
        assert recovery.table_digest() != before
        monkeypatch.undo()
        rungs = tuple(
            recovery.Action(a.rung, a.name, a.members, False, "x")
            if a.name == "column_reset"
            else a
            for a in recovery.RUNGS
        )
        monkeypatch.setattr(recovery, "RUNGS", rungs)
        assert recovery.table_digest() != before

    @pytest.mark.parametrize(
        "kwargs",
        [
            {"integer_ids": [""]},
            {"integer_ids": [3]},
            {"integer_ids": "ab"},  # one string would split into ids "a" and "b"
            {"clock": 1.0},
            {"hysys_gone": True},
        ],
    )
    def test_the_ladder_refuses_bad_arguments(self, kwargs):
        kwargs = {"hysys_gone": never_gone, **kwargs}
        with pytest.raises(ValueError):
            recovery.Ladder(**kwargs)

    def test_the_hysys_probe_is_required(self):
        with pytest.raises(TypeError):
            recovery.Ladder()  # type: ignore[call-arg]

    def test_the_midpoint_halves_continuous_values_and_keeps_integer_ones(self):
        start = {"a": 0.0, "b": 10.0, "n": 25.0}
        x = {"a": 1.0, "b": 4.0, "n": 25.0}
        assert recovery.midpoint(start, x, ["n"]) == {"a": 0.5, "b": 7.0, "n": 25.0}
        assert recovery.midpoint(start, x, (), 0.25) == {"a": 0.25, "b": 8.5, "n": 25.0}
        assert recovery.midpoint(start, x, (), 1.0) == x

    def test_the_midpoint_stays_on_the_segment(self):
        tiny = 5e-324  # 0.5 * tiny rounds to 0: only the clamp keeps the point at tiny
        assert recovery.midpoint({"a": tiny}, {"a": tiny})["a"] == tiny
        assert recovery.midpoint({"a": 0.995}, {"a": 0.995})["a"] == 0.995
        assert 0.0 <= recovery.midpoint({"a": 0.0}, {"a": tiny})["a"] <= tiny
        assert recovery.midpoint({"a": -1e308}, {"a": 1e308})["a"] == 0.0

    def test_failed_columns_leaves_out_a_victim(self):
        columns = [
            SimpleNamespace(name="C1", feeds=("F1",)),
            SimpleNamespace(name="C2", feeds=("F2",)),
            SimpleNamespace(name="C3", feeds=("F3",)),
        ]
        record = {
            "hidden": {
                "columns": {"C1": False, "C2": False, "C3": True},
                "unknown": [{"object": "stream", "name": "F2", "member": "MolarFlow"}],
            }
        }
        assert recovery.failed_columns(record, columns) == ["C1"]
        assert recovery.failed_columns({"hidden": {}}, columns) == []
        assert recovery.failed_columns({}, columns) == []

    def test_a_column_with_one_unknown_feed_of_two_is_a_victim(self):
        columns = [SimpleNamespace(name="C1", feeds=("F1", "F2"))]
        record = {
            "hidden": {
                "columns": {"C1": False},
                "unknown": [{"object": "stream", "name": "F2", "member": "MolarFlow"}],
            }
        }
        assert recovery.failed_columns(record, columns) == []
        record["hidden"]["unknown"] = []
        assert recovery.failed_columns(record, columns) == ["C1"]


class TestRegistry:
    """Each action of a rung names the COM members it adds beyond E1's own writes; a built
    action rests only on members the registry lists as verified."""

    def test_every_built_action_rests_on_verified_members(self):
        registry = load_registry()
        built = [a for a in recovery.RUNGS if a.built]
        assert {a.name for a in built} == recovery.BUILT_ACTIONS
        assert recovery.BUILT_ACTIONS == {
            "resolve",
            "halve",
            "column_reset",
            "reopen",
        }
        for action in built:
            assert registry.check(action.members) == [], action.name

    def test_every_refused_action_names_its_reason(self):
        registry = load_registry()
        refused = [a for a in recovery.RUNGS if not a.built]
        assert {a.name for a in refused} == {
            "column_clear_estimates",
            "column_lower_damping",
            "column_switch_algorithm",
            "column_chapter8_choice",
        }
        for action in refused:
            assert action.rung == 3 and action.reason.startswith("waits for a probe")
            if action.name == "column_chapter8_choice":
                # both reads are verified, on a converged column only (P2): refused
                # because a read on a failed column is a first execution
                assert registry.check(action.members) == []
                assert "first execution" in action.reason
            else:
                assert registry.check(action.members) != [], action.name

    def test_the_table_is_row_g2s_ladder_in_its_order(self):
        assert [(a.rung, a.name) for a in recovery.RUNGS] == [
            (1, "resolve"),
            (2, "halve"),
            (3, "column_reset"),
            (3, "column_clear_estimates"),
            (3, "column_lower_damping"),
            (3, "column_switch_algorithm"),
            (3, "column_chapter8_choice"),
            (4, "reopen"),
        ]

    def test_the_members_are_those_of_the_brief(self):
        members = {a.name: set(a.members) for a in recovery.RUNGS}
        assert members["resolve"] == members["halve"] == set()  # E1's own writes
        assert members["column_reset"] == {
            ("column_flowsheet", "Reset", "call"),
            ("column_flowsheet", "Run", "call"),
            ("column_flowsheet", "MaximumIterations", "get"),  # item I3's read
        }
        assert members["column_clear_estimates"] == {
            ("column_flowsheet", "ClearAllEstimates", "call")
        }
        assert ("column_flowsheet", "DampingFactor", "put") in members[
            "column_lower_damping"
        ]
        assert ("column_flowsheet", "ColumnAlgorithm", "put") in members[
            "column_switch_algorithm"
        ]
        assert members["reopen"] == {
            ("simulation_case", "Close", "call"),
            ("application", "SimulationCases.Open", "call"),
            ("simulation_case", "Activate", "call"),
        }

    def test_the_registry_statuses_the_brief_records(self):
        """The statuses on which point 1 rests (the registry, read only)."""
        registry = load_registry()
        verified = {
            ("column_flowsheet", "Reset", "call"),
            ("column_flowsheet", "Run", "call"),
            ("column_flowsheet", "MaximumIterations", "get"),
            ("column_flowsheet", "ColumnAlgorithm", "get"),
            ("column_flowsheet", "EquilibriumError", "get"),
            ("column_flowsheet", "HeatSpecError", "get"),
            ("simulation_case", "Close", "call"),
            ("application", "SimulationCases.Open", "call"),
            ("simulation_case", "Activate", "call"),
        }
        type_library_only = {
            ("column_flowsheet", "ClearAllEstimates", "call"),
            ("column_flowsheet", "UpdateFromSolution", "call"),
            ("column_flowsheet", "DampingFactor", "get"),
        }
        no_entry = {
            ("column_flowsheet", "DampingFactor", "put"),
            ("column_flowsheet", "ColumnAlgorithm", "put"),
        }
        for member in verified:
            assert registry.is_verified(*member), member
        for member in type_library_only:
            assert {m.status for m in registry.find(*member)} == {"tlb"}, member
        for member in no_entry:
            assert registry.find(*member) == [], member

    def test_every_member_names_a_kind_the_registry_knows(self):
        kinds = set(load_registry().kinds)
        for action in recovery.RUNGS:
            for kind, member, access in action.members:
                assert kind in kinds and member and access in ("get", "put", "call")


# == the policy on a scripted LadderContext (SYNTHETIC) =======================================

COLUMNS = (
    gate.Column(name="T-101", feeds=["Feed"], products=["Top", "Bottom"]),
    gate.Column(name="T-102", feeds=["Side"], products=["Top2", "Bottom2"]),
)
START = {"a": 0.0, "b": 10.0}
X = {"a": 1.0, "b": 4.0}
MID = {"a": 0.5, "b": 7.0}


def record(label: str | None, *, columns=None, unknown=()) -> dict:
    """A gate record as the ladder reads it (status, label, hidden.columns, unknown)."""
    if columns is None:
        columns = {"T-101": label != "column_unconverged", "T-102": True}
    return {
        "status": "ok" if label is None else "failed",
        "failure_label": label,
        "hidden": {"columns": columns, "unknown": list(unknown)},
    }


class ScriptedContext:
    """A LadderContext stand-in, SYNTHETIC: each step's outcome comes from ``rule(where,
    reset, reopened, visits, previous)``, which returns None (stage 1 passed), a label, or
    "timeout". ``where`` is "start", "x", "mid" or "reopen"; ``previous`` is the ``where``
    of the call before (None for the first). It refuses every call after a step that timed
    out, as E1's context does. A step with reset columns carries ``column_caps`` when
    ``caps`` is given (item I3's read); ``steps`` keeps every step it returned."""

    def __init__(
        self,
        rule,
        *,
        label="column_unconverged",
        origin="screening",
        start=START,
        x=X,
        fresh=False,
        cold=False,
        failed=None,
        caps=None,
    ):
        self.caps = caps
        self.request = SimpleNamespace(x=dict(x), origin=origin)
        self.label = label
        self.record = failed or record(label)
        self.start_x = dict(start)
        self.started_fresh = fresh
        self.cold = cold
        self.columns = COLUMNS
        self.rule = rule
        self.calls: list[tuple] = []
        self.steps: list[SimpleNamespace] = []
        self.visits: dict[str, int] = {}
        self.reopened = False
        self.dead = False

    def _where(self, point) -> str:
        if point == self.request.x:
            return "x"
        if point == self.start_x:
            return "start"
        return "mid"

    def _previous(self):
        return self.calls[-1][1] if self.calls else None

    def solve(self, x, *, reset_columns=()):
        if self.dead:
            raise AssertionError("the ladder called after a step that timed out")
        where = self._where(dict(x))
        previous = self._previous()
        self.calls.append(("solve", where, tuple(reset_columns), dict(x)))
        self.visits[where] = self.visits.get(where, 0) + 1
        out = self.rule(
            where, tuple(reset_columns), self.reopened, self.visits[where], previous
        )
        if out == "timeout":
            self.dead = True
            step = SimpleNamespace(record=record("timeout"), timed_out=True)
        else:
            step = SimpleNamespace(record=record(out), timed_out=False)
            if reset_columns and self.caps is not None:
                step.column_caps = dict(self.caps)
        self.steps.append(step)
        return step

    def reopen(self):
        if self.dead:
            raise AssertionError("the ladder called after a step that timed out")
        previous = self._previous()
        self.calls.append(("reopen", "reopen", (), None))
        out = self.rule("reopen", (), True, 1, previous)
        if out == "timeout":
            self.dead = True
            return SimpleNamespace(record=record("timeout"), timed_out=True)
        self.reopened = True
        return SimpleNamespace(record=None, timed_out=False)


def fails_everywhere_but_start(where, reset, reopened, visits, previous):
    return None if where in ("start", "mid", "reopen") else "column_unconverged"


def run(context, **kwargs):
    ticks = iter(range(1000))
    kwargs.setdefault("hysys_gone", never_gone)
    ladder = recovery.Ladder(clock=lambda: float(next(ticks)), **kwargs)
    result = ladder(context)
    json.dumps(result.history, allow_nan=False)  # what E1 does with it
    return result


def results(history) -> list:
    return [(r["rung"], r["result"]) for r in history["rungs"]]


def calls(context) -> list:
    return [(c[0], c[1], c[2]) for c in context.calls]


class TestPolicy:
    def test_nothing_cures_every_rung_runs_in_order_within_its_budget(self):
        context = ScriptedContext(fails_everywhere_but_start)
        result = run(context)
        assert result.rung == 0 and result.history["ended"] == "exhausted"
        assert result.row_step is None
        assert calls(context) == [
            ("solve", "start", ()),
            ("solve", "x", ()),  # rung 1
            ("solve", "start", ()),
            ("solve", "mid", ()),
            ("solve", "x", ()),  # rung 2
            ("solve", "x", ("T-101",)),  # rung 3: the column that failed by itself
            ("reopen", "reopen", ()),
            ("solve", "x", ()),  # rung 4
        ]
        assert results(result.history) == [
            (1, "failed"),
            (2, "failed"),
            (3, "failed"),
            (4, "failed"),
        ]
        steps = {r["rung"]: len(r["steps"]) for r in result.history["rungs"]}
        assert steps == {1: 2, 2: 3, 3: 1, 4: 2}  # rung 4: the reopen and its step

    def test_the_midpoint_is_halfway(self):
        context = ScriptedContext(fails_everywhere_but_start)
        run(context)
        assert context.calls[3][3] == MID

    def test_the_climb_follows_the_numbers_not_the_mappings_order(self, monkeypatch):
        names = {4: "reopen", 3: "column", 2: "halve", 1: "resolve"}
        monkeypatch.setattr(recovery, "RUNG_NAMES", names)
        context = ScriptedContext(fails_everywhere_but_start)
        result = run(context)
        assert [r["rung"] for r in result.history["rungs"]] == [1, 2, 3, 4]
        assert calls(context)[0] == ("solve", "start", ())

    def test_halvings_drive_rung_2(self, monkeypatch):
        monkeypatch.setattr(recovery, "HALVINGS", 2)
        monkeypatch.setattr(recovery, "RUNG_STEPS", {1: 2, 2: 5, 3: 1, 4: 1})
        context = ScriptedContext(fails_everywhere_but_start, label="sentinel")
        result = run(context)
        rung2 = result.history["rungs"][1]
        assert [s["to"] for s in rung2["steps"]] == [
            "start",
            "step 1/4",
            "step 2/4",
            "step 3/4",
            "x",
        ]
        points = [c[3] for c in context.calls if c[1] == "mid"]
        assert points == [
            {"a": 0.25, "b": 8.5},
            {"a": 0.5, "b": 7.0},
            {"a": 0.75, "b": 5.5},
        ]

    def test_a_budget_below_a_rungs_steps_is_refused(self, monkeypatch):
        monkeypatch.setattr(recovery, "RUNG_STEPS", {1: 2, 2: 2, 3: 1, 4: 1})
        with pytest.raises(RuntimeError, match="exceeded"):
            run(ScriptedContext(fails_everywhere_but_start))
        with pytest.raises(RuntimeError, match="budget"):
            recovery._check_table()

    def test_a_rung_whose_action_is_not_built_is_refused(self, monkeypatch):
        rungs = tuple(
            recovery.Action(a.rung, a.name, a.members, False, "waits for a probe: x")
            if a.name == "column_reset"
            else a
            for a in recovery.RUNGS
        )
        monkeypatch.setattr(recovery, "RUNGS", rungs)
        context = ScriptedContext(fails_everywhere_but_start)
        result = run(context)
        assert all(not c[2] for c in context.calls)  # no column is reset
        rung3 = result.history["rungs"][2]
        assert rung3["result"] == "refused" and rung3["reason"].startswith("waits")

    @pytest.mark.parametrize(
        ("rule", "rung"),
        [
            # x passes when the restore came just before it (rung 1's path)
            (lambda w, r, o, v, p: None if w != "x" or p == "start" else "failed!", 1),
            # x passes when the midpoint came just before it (rung 2's path)
            (lambda w, r, o, v, p: None if w != "x" or p == "mid" else "failed!", 2),
            # x passes with its column reset (rung 3), or after a reopen (rung 4)
            (lambda w, r, o, v, p: None if w != "x" or r else "failed!", 3),
            (lambda w, r, o, v, p: None if w != "x" or o else "failed!", 4),
        ],
    )
    def test_a_cure_at_each_rung_is_the_ladders_last_call(self, rule, rung):
        def labelled(*args):
            out = rule(*args)
            return "column_unconverged" if out == "failed!" else out

        context = ScriptedContext(labelled)
        result = run(context)
        assert result.rung == rung and result.history["ended"] == "cured"
        last = context.calls[-1]
        assert last[0] == "solve" and last[3] == X  # the requested x, exactly
        outcomes = dict(results(result.history))
        assert outcomes[rung] == "cured"
        assert all(outcomes[r] == "not_reached" for r in range(rung + 1, 5))

    def test_a_failed_restore_ends_its_rung_with_no_step_at_x(self):
        def rule(where, reset, reopened, visits, previous):
            return "recycle_unconverged" if where != "mid" else None

        context = ScriptedContext(rule)
        result = run(context)
        rungs = {r["rung"]: r for r in result.history["rungs"]}
        assert [s["to"] for s in rungs[1]["steps"]] == ["start"]
        assert [s["to"] for s in rungs[2]["steps"]] == ["start"]
        assert rungs[1]["reason"] == rungs[2]["reason"]
        assert "restore" in rungs[1]["reason"]
        assert rungs[3]["result"] == "failed" and rungs[4]["result"] == "failed"

    def test_a_failed_midpoint_ends_rung_2(self):
        def rule(where, reset, reopened, visits, previous):
            return None if where in ("start", "reopen") else "column_unconverged"

        result = run(ScriptedContext(rule))
        rung2 = result.history["rungs"][1]
        assert [s["to"] for s in rung2["steps"]] == ["start", "midpoint"]
        assert rung2["result"] == "failed" and rung2["reason"] == "the midpoint failed"

    @pytest.mark.parametrize("at", range(8))
    def test_a_timed_out_step_ends_the_ladder_with_no_further_call(self, at):
        count = {"n": 0}

        def rule(where, reset, reopened, visits, previous):
            count["n"] += 1
            if count["n"] == at + 1:
                return "timeout"
            return fails_everywhere_but_start(where, reset, reopened, visits, previous)

        context = ScriptedContext(rule)
        result = run(context)  # ScriptedContext raises on any call after the timeout
        assert result.rung == 0 and result.history["ended"] == "timeout"
        assert len(context.calls) == at + 1
        outcomes = [r["result"] for r in result.history["rungs"]]
        assert outcomes.count("timeout") == 1
        after = outcomes[outcomes.index("timeout") + 1 :]
        assert all(o == "not_reached" for o in after)
        assert result.history["rungs"][outcomes.index("timeout")]["steps"][-1][
            "timed_out"
        ]

    def test_a_no_product_step_at_x_ends_the_ladder(self):
        def rule(where, reset, reopened, visits, previous):
            return None if where != "x" else "no_product"

        context = ScriptedContext(rule)
        result = run(context)
        assert result.rung == 0 and result.history["ended"] == "no_product"
        assert calls(context) == [("solve", "start", ()), ("solve", "x", ())]
        assert results(result.history)[0] == (1, "no_product")
        assert result.row_step is context.steps[1]  # the step itself (item I2)

    def test_row_step_names_the_no_product_step_in_any_rung(self):
        def rule(where, reset, reopened, visits, previous):
            if where == "x" and reopened:
                return "no_product"
            return fails_everywhere_but_start(where, reset, reopened, visits, previous)

        context = ScriptedContext(rule)
        result = run(context)
        assert result.history["ended"] == "no_product" and result.rung == 0
        assert len(context.calls) == 8 and result.row_step is context.steps[-1]

    def test_a_reset_step_copies_the_caps_e1_reads_back(self):
        context = ScriptedContext(fails_everywhere_but_start, caps={"T-101": 1000})
        result = run(context)
        step = result.history["rungs"][2]["steps"][0]
        assert step["reset_columns"] == ["T-101"]
        assert step["column_caps"] == {"T-101": 1000}
        without = run(ScriptedContext(fails_everywhere_but_start))
        assert without.history["rungs"][2]["steps"][0]["column_caps"] is None
        others = [s for r in result.history["rungs"] for s in r["steps"]]
        assert sum("column_caps" in s for s in others) == 1

    @pytest.mark.parametrize(
        ("caps", "kept"),
        [
            ({"T-101": math.nan}, "{'T-101': nan}"),  # no NaN reaches the history
            ({"T-101": object}, "{'T-101': <class 'object'>}"),
            ({"T-101": 10000}, {"T-101": 10000}),
        ],
    )
    def test_caps_that_are_no_json_are_kept_as_text(self, caps, kept):
        result = run(ScriptedContext(fails_everywhere_but_start, caps=caps))
        assert result.history["rungs"][2]["steps"][0]["column_caps"] == kept

    def test_a_no_product_midpoint_is_only_a_failed_midpoint(self):
        def rule(where, reset, reopened, visits, previous):
            if where == "mid":
                return "no_product"
            return None if where == "start" else "column_unconverged"

        result = run(ScriptedContext(rule))
        assert result.history["ended"] == "exhausted"
        assert result.history["rungs"][1]["result"] == "failed"

    @pytest.mark.parametrize("label", ["recycle_unconverged", "sentinel", "balance"])
    def test_labels_with_no_column_rung_never_reset_a_column(self, label):
        context = ScriptedContext(fails_everywhere_but_start, label=label)
        result = run(context)
        assert all(not c[2] for c in context.calls)
        assert dict(results(result.history))[3] == "not_applicable"
        assert [c[0] for c in context.calls].count("solve") == 6  # 2 + 3 + 1

    @pytest.mark.parametrize("label", ["over_specified", "spec_not_met", "com_error"])
    def test_labels_with_no_rung_make_no_call(self, label):
        context = ScriptedContext(fails_everywhere_but_start, label=label)
        result = run(context)
        assert context.calls == [] and result.rung == 0
        assert all(r == "not_applicable" for _, r in results(result.history))
        assert result.history["ended"] == "no_rung"

    @pytest.mark.parametrize(
        ("origin", "label"),
        [
            ("verify", "column_unconverged"),
            ("drift_check", "sentinel"),
            ("screening", "timeout"),
            ("backbone", "no_product"),
        ],
    )
    def test_a_point_the_ladder_does_not_serve_gets_no_call(self, origin, label):
        context = ScriptedContext(
            fails_everywhere_but_start, origin=origin, label=label
        )
        result = run(context)
        assert context.calls == [] and result.rung == 0
        assert result.history["ended"] == "no_rung"

    def test_an_unknown_label_is_refused(self):
        context = ScriptedContext(fails_everywhere_but_start, label="unconverged")
        with pytest.raises(ValueError):
            run(context)

    def test_rung_4_is_skipped_after_a_fresh_start(self):
        context = ScriptedContext(fails_everywhere_but_start, fresh=True)
        result = run(context)
        assert ("reopen", "reopen", ()) not in calls(context)
        rung4 = result.history["rungs"][3]
        assert rung4["result"] == "skipped" and "reopened" in rung4["reason"]
        assert result.history["start"] == "fresh"

    def test_cold_mode_runs_rungs_1_to_3(self):
        context = ScriptedContext(fails_everywhere_but_start, fresh=True, cold=True)
        result = run(context)
        assert results(result.history) == [
            (1, "failed"),
            (2, "failed"),
            (3, "failed"),
            (4, "skipped"),
        ]
        assert "cold" in result.history["rungs"][3]["reason"]
        assert result.history["cold"] is True

    def test_cold_mode_obeys_its_one_constant(self, monkeypatch):
        monkeypatch.setattr(recovery, "COLD_MODE_RUNGS", ())
        context = ScriptedContext(fails_everywhere_but_start, fresh=True, cold=True)
        result = run(context)
        assert context.calls == [] and result.rung == 0
        assert all(r == "skipped" for _, r in results(result.history))
        assert result.history["ended"] == "no_rung"

    def test_the_base_row_skips_rungs_1_and_2(self):
        context = ScriptedContext(fails_everywhere_but_start, start=X, fresh=True)
        result = run(context)
        assert calls(context) == [("solve", "x", ("T-101",))]
        assert results(result.history) == [
            (1, "skipped"),
            (2, "skipped"),
            (3, "failed"),
            (4, "skipped"),
        ]

    def test_an_integer_candidate_that_differs_makes_rung_2_not_applicable(self):
        start, x = {"a": 0.0, "n": 25.0}, {"a": 1.0, "n": 30.0}
        context = ScriptedContext(fails_everywhere_but_start, start=start, x=x)
        result = run(context, integer_ids=["n"])
        rung2 = result.history["rungs"][1]
        assert rung2["result"] == "not_applicable" and "integer" in rung2["reason"]
        assert ("solve", "mid", ()) not in calls(context)

    def test_an_integer_candidate_that_stays_lets_rung_2_run(self):
        start, x = {"a": 0.0, "n": 25.0}, {"a": 1.0, "n": 25.0}
        context = ScriptedContext(fails_everywhere_but_start, start=start, x=x)
        run(context, integer_ids=["n"])
        mid = [c[3] for c in context.calls if c[1] == "mid"]
        assert mid == [{"a": 0.5, "n": 25.0}]

    def test_an_integer_id_that_is_no_candidate_is_refused(self):
        context = ScriptedContext(fails_everywhere_but_start)
        with pytest.raises(ValueError, match="not candidates"):
            run(context, integer_ids=["T101_N"])
        assert context.calls == []

    def test_rung_3_resets_only_the_columns_that_failed_by_themselves(self):
        failed = record(
            "column_unconverged",
            columns={"T-101": False, "T-102": False},
            unknown=[{"object": "stream", "name": "Side", "member": "MolarFlow"}],
        )
        context = ScriptedContext(fails_everywhere_but_start, failed=failed)
        result = run(context)
        resets = [c[2] for c in context.calls if c[2]]
        assert resets == [("T-101",)]  # T-102's feed is unknown: a victim
        rung3 = result.history["rungs"][2]
        assert rung3["columns"] == ["T-101"]
        assert {r["action"] for r in rung3["refused"]} == {
            "column_clear_estimates",
            "column_lower_damping",
            "column_switch_algorithm",
            "column_chapter8_choice",
        }

    def test_rung_3_resets_every_column_that_failed_by_itself(self):
        failed = record("column_unconverged", columns={"T-101": False, "T-102": False})
        context = ScriptedContext(fails_everywhere_but_start, failed=failed)
        run(context)
        assert [c[2] for c in context.calls if c[2]] == [("T-101", "T-102")]

    def test_rung_3_is_not_applicable_when_no_column_failed_by_itself(self):
        failed = record(
            "column_unconverged",
            columns={"T-101": False, "T-102": True},
            unknown=[{"object": "stream", "name": "Feed", "member": "MolarFlow"}],
        )
        context = ScriptedContext(fails_everywhere_but_start, failed=failed)
        result = run(context)
        assert dict(results(result.history))[3] == "not_applicable"
        assert all(not c[2] for c in context.calls)

    def test_the_history_records_each_steps_time_label_timeout_and_hysys(self):
        gone = iter([False, False, True, False, False, False, False, False])
        context = ScriptedContext(fails_everywhere_but_start)
        result = run(context, hysys_gone=lambda: next(gone))
        steps = [s for r in result.history["rungs"] for s in r["steps"]]
        assert len(steps) == 8
        assert all(s["seconds"] == 1.0 for s in steps)  # one tick per call
        assert [s["hysys_gone"] for s in steps][:3] == [False, False, True]
        assert steps[1]["label"] == "column_unconverged" and steps[0]["label"] is None
        assert steps[0]["status"] == "ok" and steps[1]["status"] == "failed"
        assert all(s["timed_out"] is False for s in steps)
        reopen = [s for s in steps if s["call"] == "reopen"]
        assert reopen == [
            {
                "call": "reopen",
                "to": "base",
                "status": None,
                "label": None,
                "timed_out": False,
                "hysys_gone": False,
                "seconds": 1.0,
            }
        ]
        history = result.history
        assert history["ladder"] == recovery.LADDER_VERSION
        assert history["label"] == "column_unconverged"
        assert history["start"] == "warm" and history["start_x"] == START

    def test_a_probe_that_fails_records_null(self):
        def broken():
            raise RuntimeError("cannot tell")

        result = run(ScriptedContext(fails_everywhere_but_start), hysys_gone=broken)
        steps = [s for r in result.history["rungs"] for s in r["steps"]]
        assert {s["hysys_gone"] for s in steps} == {None}

    def test_a_non_finite_time_is_recorded_as_null(self):
        values = iter([0.0, math.inf] * 10)
        ladder = recovery.Ladder(clock=lambda: next(values), hysys_gone=never_gone)
        result = ladder(ScriptedContext(fails_everywhere_but_start))
        json.dumps(result.history, allow_nan=False)
        assert result.history["rungs"][0]["steps"][0]["seconds"] is None

    def test_the_budgets_hold_in_every_scripted_path(self):
        for at in range(9):
            count = {"n": 0}

            def rule(where, reset, reopened, visits, previous, at=at, count=count):
                count["n"] += 1
                return None if count["n"] == at else "column_unconverged"

            context = ScriptedContext(rule)
            result = run(context)
            for entry in result.history["rungs"]:
                solves = sum(s["call"] == "solve" for s in entry["steps"])
                reopens = sum(s["call"] == "reopen" for s in entry["steps"])
                assert solves <= recovery.RUNG_STEPS[entry["rung"]]
                assert reopens <= recovery.RUNG_REOPENS[entry["rung"]]


# == through E1 on the fake ===================================================================

BASE = "C:/fake/cs4_base.hsc"  # a case the fake holds; no file is read or written
CS4_FILE = Path(__file__).parent / "fixtures" / "cs4_inputs" / "variables.json"
SHA = "0" * 64  # a fixture manifest sha256

# Copied from tests/optim/test_evaluator.py (its INPUTS, AREAS, DIAMETERS, FLOWS, the two
# settings sets and RAW): the gate's inputs over the fake's cs4-named flowsheet.
INPUTS = gate.GateInputs(
    columns=[
        {
            "name": fake.COLUMN,
            "feeds": ["Column Feed"],
            "products": ["Benzene Product", "Column Bottoms"],
        }
    ],
    recycles=[
        {"name": name, "inlet": inlet, "outlet": outlet}
        for name, (inlet, outlet) in fake.RECYCLE_STREAMS.items()
    ],
    feeds=["Toluene", "Hydrogen"],
    products=["Benzene", "S16"],
    energy_streams=list(fake.ENERGY_STREAMS),
    product={"stream": "Benzene", "component": "Benzene"},
    component_order=list(fake.COMPONENTS),
    molecular_weights=fake.MOLECULAR_WEIGHTS,
)
BOXES = {v.id: v for v in fake.CS4_VARIABLES}
AREAS = {"R101_V1": 29.82 / 10.0, "R101_V2": 11.19 / 5.0}  # the fake's proportion, m2
DIAMETERS = {
    "R-101 Bed 1": math.sqrt(4.0 * AREAS["R101_V1"] / math.pi),
    "R-101 Bed 2": math.sqrt(4.0 * AREAS["R101_V2"] / math.pi),
}
FLOWS = {"H2_to_tol_fresh": fake.TOLUENE_FEED_KGMOLE_H}  # kgmole/h
SEARCH_SET = {
    ("column_flowsheet", fake.COLUMN, "MaximumIterations"): 1000,
    ("recycle", "RCY-1", "FlowSensitivityValue"): 1.0,
    ("recycle", "RCY-1", "TempSensitivityValue"): 1.0,
}
REPORTING_SET = {
    ("column_flowsheet", fake.COLUMN, "MaximumIterations"): 10000,
    ("recycle", "RCY-1", "FlowSensitivityValue"): 1.0,
    ("recycle", "RCY-1", "TempSensitivityValue"): 1.0,
}
RAW = {
    "duties_kW": {
        "H-101": Read(
            object="energy_stream", name="Q-H-101", member="HeatFlow", unit="kW"
        ),
    },
}
LOW_T = {"H101_Tout": (0.0, 0.3)}  # a box of the unit H101_Tout: 580 to 598 C (fixture)
AT_LOW_T = 590.0  # inside LOW_T; the base, 627.5 C, and the midpoint lie outside


def cs4_json() -> dict:
    """The cs4 fixture's handles, with the fake's test boxes as bounds and its base values
    as initial (fixtures), as tests/optim/test_evaluator.py builds it."""
    data = json.loads(CS4_FILE.read_text(encoding="utf-8"))
    for v in data["variables"]:
        box = BOXES[v["id"]]
        v.update(
            lower=box.lower,
            upper=box.upper,
            initial=box.base,
            provenance="derived:the fake backend's test box (fake_hysys.CS4_VARIABLES)",
            confidence=0.5,
            justification="a test box",
            opposed_by=["a test"],
        )
        v["class"] = "heuristic"
    for v in data["structural_tier"]:
        v.update(lower=15, upper=45, initial=25)  # the schemas example (section 3)
    return data


def settings(*, budget: int = 400, timeout: float = 30.0) -> dict:
    data = {
        "run": {
            "production_target": {"value": 10000.0, "unit": "kg/h"},
            "operating_hours": {"value": 8000.0, "unit": "h/y"},
        },
        "optimizer": {
            "eval_timeout_s": {"value": timeout, "unit": "s"},
            "solve_budget": {"value": budget, "unit": "-"},
        },
    }
    data["sha256"] = settings_sha256(data)
    return data


class BedStandIn:
    """A bed as the fake gives it, plus the three reads the fake does not serve."""

    def __init__(self, pfr, diameter: float) -> None:
        object.__setattr__(self, "_pfr", pfr)
        object.__setattr__(self, "TubeDiameterValue", diameter)
        object.__setattr__(self, "NumberOfTubes", 1)
        object.__setattr__(self, "VoidFraction", 1.0)

    def __getattr__(self, name):
        return getattr(self._pfr, name)

    def __setattr__(self, name, value) -> None:
        setattr(self._pfr, name, value)


def stand_in(backend):
    def lookup(word: str, name: str):
        obj = backend.lookup(word, name)
        if word == "operation" and name in DIAMETERS:
            return BedStandIn(obj, DIAMETERS[name])
        return obj

    return lookup


class PathFake(fake.FakeHysys):
    """The fake with a failure that depends on the path: SYNTHETIC, no probe records it.

    Inside ``box`` (unit coordinates of the variables), one release decides whether the
    point fails, by ``rule``: ``first_visit`` (only the first release at that x),
    ``long_step`` (a step longer than ``threshold`` from the last converged x),
    ``until_reset`` (until a column ``Reset`` at that release), ``warm_only`` (any release
    after the first of the case's open). A failure is the region kind ``kind`` (default
    ``column_cap``, T-101 at its cap) until the next release; ``later`` gives the kind of
    every visit after the first (``first_visit`` only). With ``reset_cap`` a ``Reset``
    also sets the column's cap to that value (SYNTHETIC: no probe read the cap after a
    Reset)."""

    RULES = ("first_visit", "long_step", "until_reset", "warm_only")

    def __init__(
        self,
        rule,
        box,
        *,
        threshold=0.5,
        kind="column_cap",
        later=None,
        reset_cap=None,
        **kw,
    ):
        if rule not in self.RULES:
            raise ValueError(rule)
        self.rule = rule
        self.poison = fake.Region(kind, box)
        self.later = later
        self.threshold = threshold
        self.reset_cap = reset_cap
        self.poison_now: str | None = None
        self.visits: dict[tuple, int] = {}
        self.from_x: dict | None = None
        self.since_open = 0
        super().__init__(**kw)

    def _decide(self) -> str | None:
        if not self.poison.contains(self.unit_x()):
            return None
        if self.rule == "first_visit":
            key = tuple(sorted(self.x.items()))
            seen = self.visits.get(key, 0)
            self.visits[key] = seen + 1
            if seen == 0:
                return self.poison.kind
            return self.later
        if self.rule == "long_step":
            if self.from_x is None:
                return None
            step = max(
                abs(self.x[k] - self.from_x[k]) / (v.upper - v.lower)
                for k, v in self.variables.items()
            )
            return self.poison.kind if step > self.threshold else None
        if self.rule == "until_reset":
            return self.poison.kind
        return self.poison.kind if self.since_open > 0 else None  # warm_only

    def _evaluate(self, conversion=None):
        kind = getattr(self, "poison_now", None)
        if kind is None:
            return super()._evaluate(conversion)
        regions = self.regions
        self.regions = regions + (fake.Region(kind, self.poison.box),)
        try:
            return super()._evaluate(conversion)
        finally:
            self.regions = regions

    def solve(self) -> None:
        self.poison_now = self._decide()
        super().solve()
        self.since_open += 1
        if self.poison_now is None:
            self.from_x = dict(self.x)

    def column_run(self, cf) -> None:
        super().column_run(cf)
        if self.poison_now is None:
            self.from_x = dict(self.x)

    def column_reset(self, cf) -> None:
        if self.rule == "until_reset":
            self.poison_now = None
        if self.reset_cap is not None:
            self.settings["column_cap"] = self.reset_cap
        super().column_reset(cf)

    def _load(self, saved: dict) -> None:
        self.poison_now = None
        super()._load(saved)
        self.from_x = dict(self.x)
        self.since_open = 0


def build(
    tmp_path,
    *,
    backend=None,
    regions=(),
    ladder="default",
    settings_data=None,
    folder=None,
):
    backend = backend or fake.FakeHysys(regions=regions)
    backend.add_case(BASE)
    session = backend.session()
    session.start()
    folder = folder or tmp_path / "search"
    folder.mkdir(parents=True, exist_ok=True)
    if ladder == "default":
        ladder = recovery.Ladder(
            clock=backend.clock, hysys_gone=lambda: session.app is None
        )
    evaluator = ev.Evaluator(
        session=session,
        lookup=stand_in(backend),
        base_case_path=BASE,
        search_folder=folder,
        variables=parse_variables(cs4_json()),
        inputs=INPUTS,
        settings=settings_data or settings(),
        run_id="r-test",
        base_case_id="bc-test",
        manifest_sha256=SHA,
        sleep=backend.clock.sleep,
        clock=backend.clock,
        search_settings=SEARCH_SET,
        reporting_settings=REPORTING_SET,
        bed_areas_m2=AREAS,
        reference_flows_kgmole_h=FLOWS,
        raw_reads=RAW,
        ladder=ladder,
    )
    return backend, session, evaluator


def moved(evaluator, origin="screening", **changes) -> ev.Request:
    x = dict(evaluator.base_request().x)
    x.update(changes)
    return ev.Request(x=x, origin=origin)


def lines(evaluator) -> list[dict]:
    text = evaluator.ledger.path.read_bytes().decode("ascii")
    return [json.loads(line) for line in text.split("\n") if line]


def kinds(backend, kind: str, since: int = 0) -> list:
    return [c for c in backend.calls[since:] if c.kind == kind]


class TestThroughE1:
    """The rows through E1's hook on the fake (orch_decisions_l_ladder.md, point 8)."""

    def test_a_point_no_rung_cures_is_one_row_with_every_solve_counted(self, tmp_path):
        backend, _, e = build(tmp_path, regions=(fake.Region("column_cap", LOW_T),))
        e.evaluate(e.base_request())
        since = len(backend.calls)
        request = moved(e, H101_Tout=AT_LOW_T)
        row = e.evaluate(request).row
        assert len(lines(e)) == 2 and e.ledger.search_row_count() == 2
        assert row["x"] == request.x  # the requested point, never a halfway one
        assert row["gate"]["failure_label"] == "column_unconverged"
        assert row["recovery_rung"] == 0 and row["scale_factor"] is None
        assert row["n_solves"] == 1 + 2 + 3 + 1 + 1  # the attempt and the 4 rungs
        history = row["recovery"]
        assert history["ended"] == "exhausted" and history["start"] == "warm"
        assert [r["result"] for r in history["rungs"]] == ["failed"] * 4
        assert {s["hysys_gone"] for r in history["rungs"] for s in r["steps"]} == {
            False
        }
        rungs = kinds(backend, "rung", since)
        assert [(c.object, c.member) for c in rungs] == [(fake.COLUMN, "Reset")]

    def test_the_ladder_writes_no_tolerance_and_no_other_setting(self, tmp_path):
        backend, _, e = build(tmp_path, regions=(fake.Region("column_cap", LOW_T),))
        e.evaluate(e.base_request())
        since = len(backend.calls)
        e.evaluate(moved(e, H101_Tout=AT_LOW_T))
        written = {
            (c.object, c.member, c.value) for c in kinds(backend, "setting", since)
        }
        search = {
            (name, member, value) for (_, name, member), value in SEARCH_SET.items()
        }
        assert written == search  # only E1's search set (after the reset, the reopen)

    def test_a_label_without_a_column_rung_resets_nothing(self, tmp_path):
        region = fake.Region("recycle_max_iterations", LOW_T)
        backend, _, e = build(tmp_path, regions=(region,))
        e.evaluate(e.base_request())
        since = len(backend.calls)
        row = e.evaluate(moved(e, H101_Tout=AT_LOW_T)).row
        assert row["gate"]["failure_label"] == "recycle_unconverged"
        assert kinds(backend, "rung", since) == []
        assert row["n_solves"] == 1 + 2 + 3 + 1
        assert [r["result"] for r in row["recovery"]["rungs"]] == [
            "failed",
            "failed",
            "not_applicable",
            "failed",
        ]

    def test_a_label_with_no_rung_costs_no_solve(self, tmp_path):
        backend, _, e = build(tmp_path, regions=(fake.Region("negative_dof", LOW_T),))
        e.evaluate(e.base_request())
        row = e.evaluate(moved(e, H101_Tout=AT_LOW_T)).row
        assert row["gate"]["failure_label"] == "over_specified"
        assert row["n_solves"] == 1 and row["recovery_rung"] == 0
        assert {r["result"] for r in row["recovery"]["rungs"]} == {"not_applicable"}
        assert row["recovery"]["ended"] == "no_rung"

    def test_no_product_gets_no_ladder(self, tmp_path):
        backend, _, e = build(tmp_path, regions=(fake.Region("no_product", LOW_T),))
        e.evaluate(e.base_request())
        row = e.evaluate(moved(e, H101_Tout=AT_LOW_T)).row
        assert row["gate"]["failure_label"] == "no_product"
        assert row["recovery"] is None and row["n_solves"] == 1

    def test_an_ok_row_and_a_served_row_carry_no_history(self, tmp_path):
        backend, _, e = build(tmp_path)
        row = e.evaluate(e.base_request()).row
        assert row["recovery"] is None and row["recovery_rung"] == 0
        again = e.evaluate(e.base_request())
        assert again.served and len(lines(e)) == 1

    def test_without_a_ladder_e1_is_unchanged(self, tmp_path):
        backend, _, e = build(
            tmp_path, regions=(fake.Region("column_cap", LOW_T),), ladder=None
        )
        e.evaluate(e.base_request())
        row = e.evaluate(moved(e, H101_Tout=AT_LOW_T)).row
        assert row["recovery"] is None and row["n_solves"] == 1

    def test_cold_mode_through_e1_skips_rung_4(self, tmp_path):
        backend, _, e = build(tmp_path, regions=(fake.Region("column_cap", LOW_T),))
        e.evaluate(e.base_request())
        e.cold_per_evaluation()
        row = e.evaluate(moved(e, H101_Tout=AT_LOW_T)).row
        history = row["recovery"]
        assert history["cold"] is True and history["start"] == "fresh"
        assert [r["result"] for r in history["rungs"]] == [
            "failed",
            "failed",
            "failed",
            "skipped",
        ]
        assert row["n_solves"] == 1 + 2 + 3 + 1

    def test_a_step_that_times_out_ends_the_ladder_and_the_next_point_restarts(
        self, tmp_path
    ):
        backend, session, e = build(
            tmp_path, regions=(fake.Region("column_cap", LOW_T),)
        )
        e.evaluate(e.base_request())
        pid = backend.pid
        backend.stall = "column_flowsheet.Reset"  # rung 3's Reset hangs (SYNTHETIC)
        row = e.evaluate(moved(e, H101_Tout=AT_LOW_T)).row
        backend.stall = None
        history = row["recovery"]
        assert history["ended"] == "timeout" and row["recovery_rung"] == 0
        assert [r["result"] for r in history["rungs"]] == [
            "failed",
            "failed",
            "timeout",
            "not_reached",
        ]
        step = history["rungs"][2]["steps"][-1]
        assert step["timed_out"] is True and step["hysys_gone"] is True
        assert row["gate"]["failure_label"] == "column_unconverged"  # the attempt's
        healthy = e.evaluate(moved(e, H101_Tout=630.0)).row
        assert healthy["gate"]["status"] == "ok" and backend.pid != pid

    def test_a_ledger_of_another_ladder_is_refused(self, tmp_path):
        backend, session, e = build(tmp_path)
        e.evaluate(e.base_request())
        e.close()
        session.quit()

        class Other(recovery.Ladder):
            @property
            def version(self) -> str:
                return "another"

        with pytest.raises(ev.EvaluatorError, match="evaluator_inputs_sha256"):
            build(tmp_path, ladder=Other(hysys_gone=never_gone))

    @pytest.mark.parametrize(
        ("rule", "rung", "solves"),
        [
            ("first_visit", 1, 1 + 2),
            ("long_step", 2, 1 + 2 + 3),
            ("until_reset", 3, 1 + 2 + 3 + 1),
            ("warm_only", 4, 1 + 2 + 3 + 1 + 1),
        ],
    )
    def test_a_synthetic_cure_at_each_rung(self, tmp_path, rule, rung, solves):
        backend, _, e = build(tmp_path, backend=PathFake(rule, LOW_T))
        e.evaluate(e.base_request())
        request = moved(e, H101_Tout=AT_LOW_T)
        row = e.evaluate(request).row
        assert row["gate"]["status"] == "ok" and row["recovery_rung"] == rung
        assert row["scale_factor"] is not None and row["x"] == request.x
        assert row["n_solves"] == solves
        assert row["recovery"]["ended"] == "cured"
        opened = len(kinds(backend, "open"))
        nxt = e.evaluate(moved(e, H101_Tout=630.0)).row  # warm after a cure: no reopen
        assert len(kinds(backend, "open")) == opened
        assert nxt["gate"]["status"] == "ok" and nxt["recovery"] is None

    def test_the_cure_is_counted_once_by_solve_budget(self, tmp_path):
        backend, _, e = build(
            tmp_path,
            backend=PathFake("long_step", LOW_T),
            settings_data=settings(budget=2),
        )
        e.evaluate(e.base_request())
        e.evaluate(moved(e, H101_Tout=AT_LOW_T))
        assert e.ledger.search_row_count() == 2
        with pytest.raises(ev.BudgetSpent):
            e.evaluate(moved(e, H101_Tout=630.0))


# == items I1 to I3 (session I, built in evaluator.py) ======================================


class TestItems:
    """The three tests of orch_decisions_l_ladder.md, point 8, one per item of session I:
    I1 the read-step error exit, I2 the no_product row, I3 the settings after a reset."""

    def test_i1_a_hysys_gone_at_the_gate_read_records_the_crash(
        self, tmp_path, monkeypatch
    ):
        backend, _, e = build(tmp_path, backend=fake.FakeHysys(post_kill="unavailable"))
        e.evaluate(e.base_request())
        real = gate.run_gate
        armed = {"on": True}

        def run_gate(**kwargs):
            if armed["on"] and kwargs.get("outcome") is None:
                armed["on"] = False  # the gate's read of the point (SYNTHETIC kill)
                pid = backend.pid
                backend.table.kill(pid, backend.table.processes[pid].started)
            return real(**kwargs)

        monkeypatch.setattr(gate, "run_gate", run_gate)
        row = e.evaluate(moved(e, H101_Tout=630.0)).row
        assert row["gate"]["failure_label"] == "com_error"
        assert row["g1_events"][0]["operation"] == "gate read"
        assert lines(e)[1] == row

    def test_i2_a_no_product_step_at_x_gives_the_row_its_label(self, tmp_path):
        path = PathFake("first_visit", LOW_T, later="no_product")
        backend, _, e = build(tmp_path, backend=path)
        e.evaluate(e.base_request())
        row = e.evaluate(moved(e, H101_Tout=AT_LOW_T)).row
        assert row["recovery"]["ended"] == "no_product"
        assert row["gate"]["failure_label"] == "no_product"
        assert row["recovery_rung"] == 0 and row["scale_factor"] is None
        assert row["n_solves"] == 1 + 2  # the attempt, the restore and the step at x

    def test_i3_the_search_set_is_written_again_after_a_reset(self, tmp_path):
        path = PathFake("until_reset", LOW_T, reset_cap=10000)  # SYNTHETIC
        backend, _, e = build(tmp_path, backend=path)
        e.evaluate(e.base_request())
        row = e.evaluate(moved(e, H101_Tout=AT_LOW_T)).row
        assert row["recovery_rung"] == 3
        step = row["recovery"]["rungs"][2]["steps"][-1]
        assert step["column_caps"] == {fake.COLUMN: 10000}  # read after the reset's Run
        since = len(backend.calls)
        e.evaluate(moved(e, H101_Tout=630.0))  # warm after the cure: no reopen
        caps = [
            c.value
            for c in kinds(backend, "setting", since)
            if c.member == "MaximumIterations"
        ]
        assert caps == [1000]  # the search set's cap, written again
        assert len(kinds(backend, "setting", since)) == len(SEARCH_SET)


# == the error exit (monitor.py) ============================================================


def run_folder(tmp_path) -> RunFolder:
    """A run folder whose invocation C0 began (only under tmp_path)."""
    folder = RunFolder(tmp_path / "run_root", "cs4_test")
    folder.begin_invocation(
        inputs={},
        workbook_bytes=b"a fixture workbook",
        workbook_sha256="0" * 64,
        loader_version="test",
        run_id="r-test",
    )
    return folder


def ended(folder: RunFolder):
    manifest = folder.read_manifest()
    entry = [i for i in manifest["invocations"] if i["run_id"] == folder.run_id][-1]
    return entry.get("ended")


def no_own_process(backend, session) -> bool:
    return session.own_pid is None and census(backend.table).running == frozenset()


def lock_is_free(tmp_path, backend, session) -> bool:
    """A second Evaluator can be built on the search folder: the first released its lock.
    The constructor makes no HYSYS call, so the run's own session object serves."""
    build_on(tmp_path, backend, session).close()
    return True


def cleaned(tmp_path, backend, session) -> bool:
    """No own HYSYS runs and the ledger's lock is free."""
    return no_own_process(backend, session) and lock_is_free(tmp_path, backend, session)


def build_on(tmp_path, backend, session):
    return ev.Evaluator(
        session=session,
        lookup=stand_in(backend),
        base_case_path=BASE,
        search_folder=tmp_path / "search",
        variables=parse_variables(cs4_json()),
        inputs=INPUTS,
        settings=settings(),
        run_id="r-test",
        base_case_id="bc-test",
        manifest_sha256=SHA,
        sleep=backend.clock.sleep,
        clock=backend.clock,
        search_settings=SEARCH_SET,
        reporting_settings=REPORTING_SET,
        bed_areas_m2=AREAS,
        reference_flows_kgmole_h=FLOWS,
        raw_reads=RAW,
        ladder=recovery.Ladder(clock=backend.clock, hysys_gone=never_gone),
    )


class Recorder:
    """A stand-in session and Evaluator that record the guard's calls (SYNTHETIC)."""

    def __init__(self, log, name, *, fails=None):
        self.log, self.name, self.fails = log, name, fails

    def quit(self):
        self.log.append(("quit", self.name))
        if self.fails is not None:
            raise self.fails

    def close(self):
        self.log.append(("close", self.name))
        if self.fails is not None:
            raise self.fails


class TestErrorExit:
    """Point 7 of orch_decisions_l_ladder.md, with its amendments (a) to (c)."""

    def test_three_restarts_with_no_completed_solve_end_in_the_error_exit(
        self, tmp_path
    ):
        folder = run_folder(tmp_path)
        backend, session, e = build(tmp_path)
        backend.stall = "solver.CanSolve"
        with pytest.raises(monitor.ErrorExit) as caught:
            with monitor.error_exit(folder) as guard:
                guard.register(session=session, evaluator=e)
                e.evaluate(e.base_request())
                e.evaluate(moved(e, H101_Tout=630.0))
                e.evaluate(moved(e, H101_Tout=631.0))
        exit_ = caught.value
        assert exit_.kind == "restart_limit" and exit_.exit_code == 5
        assert isinstance(exit_.__cause__, RestartLimit)
        assert ended(folder).startswith("error exit: restart_limit: RestartLimit: ")
        backend.stall = None
        assert cleaned(tmp_path, backend, session)
        assert not (folder.path / "questions.json").exists()
        assert not (folder.path / "report.md").exists()

    def test_guard_records_a_crash_and_continues_from_the_base(self, tmp_path):
        folder = run_folder(tmp_path)
        backend, session, e = build(tmp_path)
        with monitor.error_exit(folder) as guard:
            guard.register(session=session, evaluator=e)
            e.evaluate(e.base_request())
            pid = backend.pid
            backend.table.kill(pid, backend.table.processes[pid].started)
            row = e.evaluate(moved(e, H101_Tout=630.0)).row
            assert row["gate"]["failure_label"] == "com_error"
            journal = monitor.EvaluationMonitor(
                e.ledger.folder, e.search_identity.search_id
            )
            assert journal.read() == {2: row}
            assert session.case_path == e._base
        assert ended(folder) is None
        assert len(lines(e)) == 2 and lock_is_free(tmp_path, backend, session)

    def test_a_refused_evaluator_is_the_error_exit(self, tmp_path):
        folder = run_folder(tmp_path)
        backend, session, e = build(tmp_path)
        with pytest.raises(monitor.ErrorExit) as caught:
            with monitor.error_exit(folder) as guard:
                guard.register(session=session, evaluator=e)
                build_on(tmp_path, backend, session)  # a second Evaluator: the lock
        assert caught.value.kind == "evaluator"
        assert ended(folder).startswith("error exit: evaluator: EvaluatorError: ")
        assert no_own_process(backend, session)

    def test_a_start_refused_is_its_own_kind(self, tmp_path):
        folder = run_folder(tmp_path)
        with pytest.raises(monitor.ErrorExit) as caught:
            with monitor.error_exit(folder):
                raise StartRefused("a foreign AspenHysys.exe runs (a fixture)")
        assert caught.value.kind == "start_refused"
        assert ended(folder) == (
            "error exit: start_refused: StartRefused: a foreign AspenHysys.exe runs "
            "(a fixture)"
        )

    def test_any_other_exception_is_unexpected(self, tmp_path):
        folder = run_folder(tmp_path)
        with pytest.raises(monitor.ErrorExit) as caught:
            with monitor.error_exit(folder):
                raise KeyError("x")
        assert caught.value.kind == "unexpected"
        assert ended(folder) == "error exit: unexpected: KeyError: 'x'"

    def test_an_error_with_no_message_is_named_by_its_class(self, tmp_path):
        folder = run_folder(tmp_path)
        with pytest.raises(monitor.ErrorExit):
            with monitor.error_exit(folder):
                raise AssertionError()
        assert ended(folder) == "error exit: unexpected: AssertionError"

    def test_an_interrupt_writes_nothing_and_leaves_no_process_and_no_lock(
        self, tmp_path
    ):
        folder = run_folder(tmp_path)
        backend, session, e = build(tmp_path)
        interrupt = KeyboardInterrupt()
        with pytest.raises(KeyboardInterrupt) as caught:
            with monitor.error_exit(folder) as guard:
                guard.register(session=session, evaluator=e)
                e.evaluate(e.base_request())
                raise interrupt
        assert caught.value is interrupt  # raised again unchanged
        assert ended(folder) is None
        assert cleaned(tmp_path, backend, session)

    def test_an_interrupt_whose_cleanup_failed_says_so_on_stderr(
        self, tmp_path, capsys
    ):
        folder = run_folder(tmp_path)
        log = []
        interrupt = KeyboardInterrupt()
        stuck = Recorder(log, "s", fails=SessionError("stuck (a fixture)"))
        with pytest.raises(KeyboardInterrupt) as caught:
            with monitor.error_exit(folder) as guard:
                guard.register(session=stuck, evaluator=Recorder(log, "e"))
                raise interrupt
        assert caught.value is interrupt and ended(folder) is None
        assert log == [("quit", "s"), ("close", "e")]
        assert "stuck (a fixture)" in capsys.readouterr().err

    def test_an_interrupt_during_quit_still_closes_the_evaluator(
        self, tmp_path, capsys
    ):
        folder = run_folder(tmp_path)
        log = []
        second = KeyboardInterrupt()
        with pytest.raises(KeyboardInterrupt) as caught:
            with monitor.error_exit(folder) as guard:
                guard.register(session=Recorder(log, "s", fails=second))
                guard.register(evaluator=Recorder(log, "e"))
                raise RestartLimit("3 consecutive restarts (a fixture)")
        assert caught.value is second
        assert log == [("quit", "s"), ("close", "e")]
        err = capsys.readouterr().err  # the line comes before the interrupt leaves
        assert "could not be ended" in err and "Task Manager" in err

    def test_the_line_names_the_task_manager_only_for_a_hysys_left_running(
        self, tmp_path, capsys
    ):
        folder = run_folder(tmp_path)
        with pytest.raises(KeyboardInterrupt):
            with monitor.error_exit(folder) as guard:
                guard.register(evaluator=Recorder([], "e", fails=OSError("lock")))
                raise KeyboardInterrupt()
        err = capsys.readouterr().err
        assert "could not be closed" in err and "Task Manager" not in err

    def test_the_cleanup_ends_hysys_before_it_closes_the_evaluator(self, tmp_path):
        folder = run_folder(tmp_path)
        log = []
        with monitor.error_exit(folder) as guard:
            guard.register(evaluator=Recorder(log, "e1"))
            guard.register(session=Recorder(log, "s"))
            guard.register(evaluator=Recorder(log, "e2"))
        assert log == [("quit", "s"), ("close", "e1"), ("close", "e2")]

    def test_a_second_registration_is_ended_once(self, tmp_path):
        folder = run_folder(tmp_path)
        log = []
        session, evaluator = Recorder(log, "s"), Recorder(log, "e")
        with monitor.error_exit(folder) as guard:
            guard.register(session=session, evaluator=evaluator)
            guard.register(session=session, evaluator=evaluator)
        assert log == [("quit", "s"), ("close", "e")]

    def test_a_recorded_end_is_never_overwritten(self, tmp_path):
        folder = run_folder(tmp_path)
        with pytest.raises(monitor.ErrorExit) as caught:
            with monitor.error_exit(folder):
                folder.update_invocation(ended="stop (b): a fixture stop")
                raise RuntimeError("a Close that raised after the stop (a fixture)")
        assert ended(folder) == "stop (b): a fixture stop"
        assert caught.value.recorded_end == "stop (b): a fixture stop"
        assert caught.value.kind == "unexpected"
        assert "already ended: stop (b): a fixture stop" in str(caught.value)

    def test_an_unreadable_manifest_writes_nothing(self, tmp_path):
        folder = run_folder(tmp_path)
        with pytest.raises(monitor.ErrorExit) as caught:
            with monitor.error_exit(folder):
                folder.update_invocation(ended="stop (c): a fixture stop")
                text = folder.manifest_path.read_text(encoding="utf-8")
                folder.manifest_path.write_text(text + "}", encoding="utf-8")
                raise ev.EvaluatorError("a fixture")
        assert caught.value.kind == "evaluator"
        assert any(p.startswith("ended was not written") for p in caught.value.problems)
        repaired = folder.manifest_path.read_text(encoding="utf-8")[:-1]
        folder.manifest_path.write_text(repaired, encoding="utf-8")
        assert ended(folder) == "stop (c): a fixture stop"  # not overwritten

    def test_a_manifest_read_that_fails_once_never_overwrites_a_recorded_end(
        self, tmp_path, monkeypatch
    ):
        folder = run_folder(tmp_path)
        folder.update_invocation(ended="stop (b): a fixture stop")
        real = folder.read_manifest
        reads = {"n": 0}

        def flaky():
            reads["n"] += 1
            if reads["n"] == 1:
                raise RunFolderError("a read that fails once (a fixture)")
            return real()

        with pytest.raises(monitor.ErrorExit) as caught:
            with monitor.error_exit(folder):
                monkeypatch.setattr(folder, "read_manifest", flaky)
                raise RuntimeError("a fixture")
        monkeypatch.undo()
        assert ended(folder) == "stop (b): a fixture stop"  # never overwritten
        assert any(p.startswith("ended was not written") for p in caught.value.problems)
        assert reads["n"] == 1  # no second read: no write was tried

    def test_a_stop_of_the_loop_passes_through_and_writes_nothing(self, tmp_path):
        folder = run_folder(tmp_path)
        backend, session, e = build(tmp_path, settings_data=settings(budget=1))
        with pytest.raises(ev.BudgetSpent):
            with monitor.error_exit(folder) as guard:
                guard.register(session=session, evaluator=e)
                e.evaluate(e.base_request())
                e.evaluate(moved(e, H101_Tout=630.0))
        assert ended(folder) is None
        assert cleaned(tmp_path, backend, session)

    def test_a_stop_whose_cleanup_failed_is_the_error_exit(self, tmp_path):
        folder = run_folder(tmp_path)
        stop = ev.BudgetSpent("a fixture stop")
        with pytest.raises(monitor.ErrorExit) as caught:
            with monitor.error_exit(folder) as guard:
                guard.register(session=Recorder([], "s", fails=SessionError("stuck")))
                raise stop
        assert caught.value.kind == "hysys" and caught.value.__cause__ is stop
        assert "could not be ended" in ended(folder)

    def test_a_normal_end_writes_nothing_and_cleans_up(self, tmp_path):
        folder = run_folder(tmp_path)
        backend, session, e = build(tmp_path)
        with monitor.error_exit(folder) as guard:
            guard.register(session=session, evaluator=e)
            e.evaluate(e.base_request())
        assert ended(folder) is None
        assert cleaned(tmp_path, backend, session)

    def test_an_llm_rejection_is_recorded_as_given(self, tmp_path):
        folder = run_folder(tmp_path)
        inner = monitor.ErrorExit(
            monitor.LLM_REJECTED, "C2 rejected three times", problems=["a note"]
        )
        with pytest.raises(monitor.ErrorExit) as caught:
            with monitor.error_exit(folder):
                raise inner
        assert caught.value.kind == "llm_rejected" and caught.value.__cause__ is inner
        assert caught.value.problems == ("a note",)
        assert ended(folder) == (
            "error exit: llm_rejected: C2 rejected three times (problems: a note)"
        )

    @pytest.mark.parametrize("kind", ["", "  ", None])
    def test_an_error_exit_needs_a_kind(self, kind):
        with pytest.raises(ValueError):
            monitor.ErrorExit(kind, "m")  # type: ignore[arg-type]

    def test_an_error_exits_problems_are_texts(self, tmp_path):
        with pytest.raises(ValueError):
            monitor.ErrorExit("llm_rejected", "m", problems="a note")
        exit_ = monitor.ErrorExit("llm_rejected", "m", problems=[1, None])
        assert exit_.problems == ("1", "None")
        folder = run_folder(tmp_path)
        with pytest.raises(monitor.ErrorExit) as caught:
            with monitor.error_exit(folder):
                raise exit_
        assert caught.value.kind == "llm_rejected"
        assert ended(folder) == "error exit: llm_rejected: m (problems: 1; None)"

    @pytest.mark.parametrize(
        ("fails", "kind"),
        [
            (
                SessionError("the own HYSYS (PID 1) could not be ended (a fixture)"),
                "hysys",
            ),
            (OSError("the lock could not be released (a fixture)"), "evaluator"),
        ],
    )
    def test_a_cleanup_that_fails_on_a_normal_end_is_the_error_exit(
        self, tmp_path, fails, kind
    ):
        folder = run_folder(tmp_path)
        role = "session" if kind == "hysys" else "evaluator"
        with pytest.raises(monitor.ErrorExit) as caught:
            with monitor.error_exit(folder) as guard:
                guard.register(**{role: Recorder([], "x", fails=fails)})
        assert caught.value.kind == kind
        assert "could not be" in ended(folder)

    def test_a_cleanup_problem_rides_along_with_the_original_error(self, tmp_path):
        folder = run_folder(tmp_path)
        log = []
        with pytest.raises(monitor.ErrorExit) as caught:
            with monitor.error_exit(folder) as guard:
                guard.register(
                    session=Recorder(log, "s", fails=SessionError("stuck (a fixture)")),
                    evaluator=Recorder(log, "e", fails=OSError("lock (a fixture)")),
                )
                raise RestartLimit("3 consecutive restarts (a fixture)")
        assert caught.value.kind == "restart_limit" and len(caught.value.problems) == 2
        assert log == [("quit", "s"), ("close", "e")]
        text = ended(folder)
        assert "problems: the own HYSYS could not be ended" in text
        assert "an Evaluator could not be closed" in text

    def test_a_failed_record_is_kept_on_the_exit(self, tmp_path):
        folder = run_folder(tmp_path)
        folder.run_id = "r-not-begun"  # an invocation the manifest does not hold
        with pytest.raises(monitor.ErrorExit) as caught:
            with monitor.error_exit(folder):
                raise ev.EvaluatorError("a fixture")
        assert caught.value.kind == "evaluator"
        assert any("ended could not be written" in p for p in caught.value.problems)
        assert isinstance(caught.value.__cause__, ev.EvaluatorError)

    def test_the_guard_needs_the_invocations_run_id(self, tmp_path):
        with pytest.raises(ValueError, match="run_id"):
            with monitor.error_exit(RunFolder(tmp_path / "run_root", "cs4_test")):
                pass

    @pytest.mark.parametrize(
        ("error", "kind"),
        [
            (RestartLimit("r"), "restart_limit"),
            (StartRefused("s"), "start_refused"),
            (SessionTimeout("t"), "hysys"),  # a SessionError subclass
            (SessionError("h"), "hysys"),
            (ev.EvaluatorError("e"), "evaluator"),
            (
                ev.EvaluatorError.__new__(type("Sub", (ev.EvaluatorError,), {})),
                "evaluator",
            ),
            (gate.GateError("g"), "gate"),
            (RunFolderError("f"), "run_folder"),
            (ValueError("v"), "unexpected"),
            (monitor.ErrorExit("llm_rejected", "m"), "llm_rejected"),
            (ev.BudgetSpent("b"), None),
            (KeyboardInterrupt(), None),
            (SystemExit(2), None),
        ],
    )
    def test_exit_kind(self, error, kind):
        assert monitor.exit_kind(error) == kind

    def test_guarded_search_runs_the_search_over_e1_and_closes_it(self, tmp_path):
        folder = run_folder(tmp_path)
        backend, session, e = build(tmp_path)
        seen = {}

        def search(evaluate, rows, *, label):
            evaluate(e.base_request())
            seen.update(label=label, rows=len(rows()))
            return "a fixture result"

        with monitor.error_exit(folder) as guard:
            guard.register(session=session)
            result = monitor.guarded_search(guard, e, search, label="fixture")
            # the Evaluator is closed before the guard ends
            assert lock_is_free(tmp_path, backend, session)
        assert result == "a fixture result" and seen == {"label": "fixture", "rows": 1}
        assert ended(folder) is None

    def test_guarded_search_closes_the_evaluator_when_the_search_raises(self, tmp_path):
        folder = run_folder(tmp_path)
        backend, session, e = build(tmp_path)
        guard = monitor.Guard(folder)  # not entered: only guarded_search closes

        def search(evaluate, rows):
            raise RuntimeError("a fixture failure of the search")

        with pytest.raises(RuntimeError, match="a fixture failure"):
            monitor.guarded_search(guard, e, search)
        assert lock_is_free(tmp_path, backend, session)
        session.quit()

    def test_a_close_that_fails_after_a_search_that_returned_is_kind_evaluator(
        self, tmp_path
    ):
        folder = run_folder(tmp_path)
        evaluator = SimpleNamespace(
            evaluate=None,
            ledger=SimpleNamespace(rows=[]),
            close=Recorder([], "e", fails=PermissionError("lock (a fixture)")).close,
        )
        with pytest.raises(monitor.ErrorExit) as caught:
            with monitor.error_exit(folder) as guard:
                result = monitor.guarded_search(guard, evaluator, lambda e, r: "done")
                assert result == "done"  # the search's result is returned
        assert caught.value.kind == "evaluator"
        assert "an Evaluator could not be closed" in ended(folder)

    def test_a_close_that_fails_after_a_raising_search_keeps_the_search_error(
        self, tmp_path
    ):
        folder = run_folder(tmp_path)
        evaluator = SimpleNamespace(
            evaluate=None,
            ledger=SimpleNamespace(rows=[]),
            close=Recorder([], "e", fails=OSError("lock (a fixture)")).close,
        )

        def search(evaluate, rows):
            raise RestartLimit("3 consecutive restarts (a fixture)")

        with pytest.raises(monitor.ErrorExit) as caught:
            with monitor.error_exit(folder) as guard:
                monitor.guarded_search(guard, evaluator, search)
        assert caught.value.kind == "restart_limit"
        assert any("could not be closed" in p for p in caught.value.problems)


class TestImports:
    """Point 9: neither module is imported by evaluator.py, the engine or any __init__.py
    of the package, in any form (absolute, relative, or ``from . import name``)."""

    FORBIDDEN = {"sketch2sim.optim.recovery", "sketch2sim.optim.monitor"}

    @staticmethod
    def imported(path: Path, root: Path) -> set[str]:
        # a module's package is its folder, an __init__.py's too
        package = path.relative_to(root.parent).with_suffix("").parts[:-1]
        names = set()
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Import):
                names.update(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                base = list(package[: len(package) - node.level + 1])
                if node.level == 0:
                    base = []
                parts = base + (node.module.split(".") if node.module else [])
                names.add(".".join(parts))
                names.update(".".join(parts + [a.name]) for a in node.names)
        return names

    def test_no_one_imports_the_two_modules(self):
        root = Path(__file__).resolve().parents[2] / "sketch2sim"
        optim = root / "optim"
        sources = sorted(root.rglob("__init__.py"))
        sources += [optim / "evaluator.py"]
        sources += sorted((optim / "engine").rglob("*.py"))
        assert len([p for p in sources if p.name == "__init__.py"]) >= 9
        for path in sources:
            assert not (self.imported(path, root) & self.FORBIDDEN), path

    def test_the_check_sees_every_import_form(self, tmp_path):
        root = tmp_path / "sketch2sim"
        (root / "optim" / "engine").mkdir(parents=True)
        cases = {
            "optim/__init__.py": "from .recovery import Ladder\n",
            "optim/engine/__init__.py": "from ..monitor import error_exit\n",
            "optim/engine/a.py": "from .. import recovery\n",
            "optim/engine/b.py": "import sketch2sim.optim.monitor as m\n",
            "optim/engine/c.py": "from sketch2sim.optim import recovery\n",
        }
        for name, text in cases.items():
            path = root / name
            path.write_text(text, encoding="utf-8")
            assert self.imported(path, root) & self.FORBIDDEN, name
