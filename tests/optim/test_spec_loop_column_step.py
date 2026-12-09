from __future__ import annotations

import json
import math
import tempfile
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import pytest

from sketch2sim.optim.hysys.com_facts import load_registry
from sketch2sim.optim.spec_loop import column_step as cs
from sketch2sim.optim.spec_loop import templates as tpl
from sketch2sim.optim.spec_loop.case import CaseObjects
from sketch2sim.optim.spec_loop.free_rounds import pass_column
from sketch2sim.optim.spec_loop.stage import LoopStop
from sketch2sim.optim.spec_loop.status import CasePlan, UnitPlan
from sketch2sim.optim.spec_loop.templates import load_defaults
from sketch2sim.optim.spec_loop.writer import Door

from . import b_s1_helpers as helpers
from .test_spec_loop_stage import _Column, _Session, _Spec

NAMES = [
    "Reflux Ratio",
    "Distillate Rate",
    "Ovhd Vap Rate",
    "Reflux Rate",
    "Btms Prod Rate",
    "A Purity",
    "A Recovery",
]


class _Goal:
    def __init__(self):
        self.value = None

    def SetValue(self, value, unit):  # noqa: N802 - the COM name
        self.value = float(value)

    def GetValue(self, unit):  # noqa: N802 - the COM name
        return -32767.0 if self.value is None else self.value


class _StepSpec(_Spec):
    def __init__(self, name, active=False):
        super().__init__(name, active)
        self.GoalValue, self.Goal, self.ErrorValue = None, _Goal(), 0.0


class _StepColumn(_Column):
    def __init__(self, names):
        super().__init__(names)
        self.specs = {n: _StepSpec(n, active=True) for n in names}
        self.runs, self.CfsConverged, self.DegreesOfFreedom = 0, False, 1

    def _add(self, name, kind):
        self.added.append((name, kind))
        self.specs[name] = _StepSpec(name)
        return self.specs[name]

    def Run(self):  # noqa: N802 - the COM name
        self.runs += 1
        active = [n for n, s in self.specs.items() if s.IsActive]
        self.CfsConverged = len(active) == 3
        self.DegreesOfFreedom = 3 - len(active)


class _PuritySpec(_StepSpec):
    def __init__(self, name, column):
        super().__init__(name, active=True)
        self.column = column

    @property
    def CurrentValue(self):  # noqa: N802 - the COM name
        if self.column.purity is None:
            raise RuntimeError("a made-up E_FAIL: the column has not solved")
        return self.column.purity


class _RampColumn(_StepColumn):
    def __init__(
        self, names, *, start_purity=0.9, step_limit=2.0, reach=1.0, spoil=False
    ):
        super().__init__(names)
        self.specs["A Purity"] = _PuritySpec("A Purity", self)
        self.start_purity, self.step_limit, self.reach = start_purity, step_limit, reach
        self.purity, self.goals_run, self.spoil = None, [], spoil

    def Run(self):  # noqa: N802 - the COM name
        self.runs += 1
        active = [n for n, s in self.specs.items() if s.IsActive]
        self.DegreesOfFreedom = 3 - len(active)
        ok = len(active) == 3
        spec = self.specs["A Purity"]
        if ok and spec.IsActive:
            goal = spec.GoalValue
            self.goals_run.append(goal)
            ok = (
                goal is not None
                and self.purity is not None
                and goal <= self.reach
                and _factor(self.purity, goal) <= self.step_limit
            )
            if ok:
                self.purity = goal
            elif self.spoil:
                self.purity = None
        elif ok:
            self.purity = self.start_purity
        self.CfsConverged = ok


def _factor(a, b):
    ia, ib = 1.0 - a, 1.0 - b
    return max(ia / ib, ib / ia)


def _setup(names=NAMES, make=None):
    column = (make or _StepColumn)(names)

    def lookup(word, name):
        if word == "column_flowsheet":
            return column
        if word == "condenser":
            return column.condenser
        if word == "column_specification":
            return column.specs[name.rsplit("/", 1)[1]]
        if word == "stream":
            return SimpleNamespace(
                Temperature=SimpleNamespace(IsKnown=column.CfsConverged)
            )
        raise LookupError(word)

    case = CaseObjects(
        CasePlan((UnitPlan("T-1 Column", "distillation", ("F",), ("D", "B")),)),
        [],
        {},
        column="T-1 Column",
        column_label="T-1",
        spec_names={
            "reflux_ratio": "Reflux Ratio",
            "distillate_rate": "Distillate Rate",
            "purity": "A Purity",
            "recovery": "A Recovery",
            "condenser_temperature": "Condenser Temperature",
        },
        partial=True,
    )
    events = []
    out = Path(tempfile.mkdtemp())
    door = Door(
        _Session(),
        lookup,
        out,
        registry=load_registry(),
        defaults=load_defaults(),
        log=lambda e, r: events.append((e, r)),
        release_deadline_s=60.0,
    )
    return column, lookup, case, door, events, out


PARAMS = {
    "start_pair": ["reflux_ratio", "distillate_rate"],
    "final_pair": ["purity", "reflux_ratio"],
    "start_goals": {"reflux_ratio": 2.0, "distillate_rate": 100.0},
    "condenser_temperature_C": 40.0,
    "iteration_cap": 1000,
}


def _at_sheet() -> float:
    return 0.99


def test_the_step_runs_the_start_pair_then_the_final_pair():
    column, lookup, case, door, events, out = _setup()
    record = cs.run(
        door,
        door.session,
        lookup,
        case,
        PARAMS,
        purity=0.99,
        product_fraction=_at_sheet,
        source="llm",
        ref="c-1",
        call_id="c-1",
        log=door.log,
    )
    assert record["error"] is None and record["ok"] is True
    result = record["result"]
    assert result["converged"] is True and result["runs"] == 2
    assert set(result["active"]) == {
        "A Purity",
        "Reflux Ratio",
        "Condenser Temperature",
    }
    assert result["degrees_of_freedom"] == 0
    assert result["products_known"] == {"D": True, "B": True}
    assert column.runs == 2 and column.MaximumIterations == 1000
    specs = column.specs
    assert specs["Reflux Ratio"].GoalValue == 2.0
    assert specs["Distillate Rate"].Goal.value == 100.0
    assert specs["Condenser Temperature"].Goal.value == 40.0
    assert specs["A Purity"].GoalValue == 0.99
    lines = [
        json.loads(x)
        for x in (out / "write_log.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    first, last = record["write_seq"]
    assert first == 1 and last == lines[-1]["seq"]
    runs = [x for x in lines if x["member"] == "Run"]
    assert [x["block"] for x in runs] == ["run the column", "run the column"]
    assert all(x["ok"] for x in lines)
    purity = [
        x
        for x in lines
        if x["object_name"].endswith("/A Purity") and x["member"] == "GoalValue"
    ]
    assert purity and purity[0]["source"] == "answer"


def test_refused_parameters_make_no_call():
    column, lookup, case, door, events, out = _setup()
    bad = {
        "start_pair": ["reflux_ratio", "boil_up"],
        "final_pair": ["purity", "recovery"],
        "start_goals": {"reflux_ratio": -1.0},
        "condenser_temperature_C": "warm",
        "iteration_cap": 5,
        "web_page": "x",
    }
    record = cs.run(door, door.session, lookup, case, bad, purity=0.99)
    assert record["error"]["class"] == "refused" and record["ok"] is False
    text = " ".join(record["error"]["problems"])
    for part in ("start_pair", "iteration_cap", "condenser_temperature_C", "web_page"):
        assert part in text
    assert column.runs == 0 and not (out / "write_log.jsonl").exists()


def test_a_final_pair_with_a_role_that_has_no_goal_is_refused():
    column, lookup, case, door, events, out = _setup()
    params = {**PARAMS, "final_pair": ["purity", "recovery"]}
    problems = cs.check_params(
        params, case=case, registry=door.registry, defaults=door.defaults, purity=0.99
    )
    assert any("'recovery' has no goal" in p for p in problems)


def test_a_goal_out_of_its_range_is_refused():
    column, lookup, case, door, events, out = _setup()
    params = {**PARAMS, "start_goals": {"reflux_ratio": 2.0, "distillate_rate": -5.0}}
    problems = cs.check_params(
        params, case=case, registry=door.registry, defaults=door.defaults, purity=0.99
    )
    assert any(p.startswith("start_goals['distillate_rate']") for p in problems)


def test_the_fallback_is_the_stage_rule():
    params = cs.fallback_params(
        flow=100.0,
        z=0.5,
        purity=0.99,
        alpha=2.5,
        case_basis=helpers.STUB_CASE_BASIS,
        defaults=load_defaults(),
        condenser_temperature_C=40.0,
    )
    assert params["start_pair"] == ["reflux_ratio", "distillate_rate"]
    assert params["final_pair"] == ["purity", "reflux_ratio"]
    assert params["start_goals"]["distillate_rate"] == pytest.approx(100.0 * 0.5 / 0.99)
    assert params["iteration_cap"] == 1000 and params["condenser_temperature_C"] == 40.0


def test_a_session_error_ends_the_step_as_fatal():
    from sketch2sim.optim.hysys import SessionError

    column, lookup, case, door, events, out = _setup()

    def dead():
        raise SessionError("HYSYS is gone")

    column.Run = dead
    record = cs.run(door, door.session, lookup, case, PARAMS, purity=0.99)
    assert record["ok"] is False and record["error"]["fatal"] is True
    assert record["error"]["class"] == "SessionError"


@pytest.mark.parametrize("ratio", [5000.0, 0.0, True])
def test_a_reflux_ratio_out_of_its_range_is_refused_before_any_call(ratio):
    column, lookup, case, door, events, out = _setup()
    params = {
        **PARAMS,
        "start_goals": {"reflux_ratio": ratio, "distillate_rate": 100.0},
    }
    record = cs.run(door, door.session, lookup, case, params, purity=0.99)
    assert record["error"]["class"] == "refused"
    assert any("reflux_ratio" in p for p in record["error"]["problems"])
    assert not (out / "write_log.jsonl").exists()


def test_the_sheets_purity_and_a_start_purity_are_checked():
    column, lookup, case, door, events, out = _setup()
    kw = {"case": case, "registry": door.registry, "defaults": door.defaults}
    assert any(
        "sheet's purity" in p for p in cs.check_params(PARAMS, purity=99.5, **kw)
    )
    both = {
        **PARAMS,
        "start_pair": ["purity", "reflux_ratio"],
        "start_goals": {"purity": 0.5, "reflux_ratio": 2.0},
    }
    assert any(
        "is not the sheet's purity" in p
        for p in cs.check_params(both, purity=0.995, **kw)
    )


def test_the_fallback_passes_the_check():
    column, lookup, case, door, events, out = _setup()
    params = cs.fallback_params(
        flow=100.0,
        z=0.5,
        purity=0.99,
        alpha=2.5,
        case_basis=helpers.STUB_CASE_BASIS,
        defaults=door.defaults,
    )
    params["condenser_temperature_C"] = 40.0
    assert (
        cs.check_params(
            params,
            case=case,
            registry=door.registry,
            defaults=door.defaults,
            purity=0.99,
        )
        == []
    )


def test_a_condenser_temperature_with_no_goal_stops_by_name():
    column, lookup, case, door, events, out = _setup()
    params = {k: v for k, v in PARAMS.items() if k != "condenser_temperature_C"}
    record = cs.run(door, door.session, lookup, case, params, purity=0.99, log=door.log)
    assert record["error"]["class"] == "stop"
    assert record["error"]["code"] == "condenser_temperature_unknown"
    assert column.runs == 0


def test_a_com_error_is_recorded_not_raised():
    column, lookup, case, door, events, out = _setup()

    def com_error():
        raise OSError(-2147467259, "Unspecified error")

    column.Run = com_error
    record = cs.run(door, door.session, lookup, case, PARAMS, purity=0.99)
    assert record["ok"] is False and record["error"]["class"] == "OSError"
    assert record["error"]["fatal"] is False


def test_a_first_run_that_does_not_converge_keeps_its_readings():
    column, lookup, case, door, events, out = _setup(names=[*NAMES, "Extra"])
    real_run = column.Run

    def never(self=column):
        real_run()
        column.CfsConverged = False

    column.Run = never
    record = cs.run(door, door.session, lookup, case, PARAMS, purity=0.99)
    assert record["ok"] is False and record["error"] is None
    assert record["result"]["converged"] is False and record["result"]["runs"] == 1


def test_purity_with_the_distillate_rate_held_is_a_pair_of_the_step():
    column, lookup, case, door, events, out = _setup()
    params = {**PARAMS, "final_pair": ["purity", "distillate_rate"]}
    assert (
        cs.check_params(
            params,
            case=case,
            registry=door.registry,
            defaults=door.defaults,
            purity=0.99,
        )
        == []
    )
    record = cs.run(
        door,
        door.session,
        lookup,
        case,
        params,
        purity=0.99,
        product_fraction=_at_sheet,
    )
    assert record["ok"] is True and record["result"]["runs"] == 2
    active = set(record["result"]["active"])
    assert active == {"A Purity", "Distillate Rate", "Condenser Temperature"}
    assert column.specs["Distillate Rate"].Goal.value == 100.0


def test_the_column_state_names_the_active_pair():
    column, lookup, case, door, events, out = _setup()
    record = cs.run(
        door,
        door.session,
        lookup,
        case,
        PARAMS,
        purity=0.99,
        product_fraction=_at_sheet,
        source="llm",
        ref="c-1",
        call_id="c-1",
        log=door.log,
    )
    assert record["result"]["active_pair"] == ["purity", "reflux_ratio"]
    assert record["result"]["final_pair_active"] is True
    state = cs.column_state(lookup, case)
    assert state["active_pair"] == ["purity", "reflux_ratio"]
    assert state["final_pair_active"] is True and state["converged"] is True
    start = {"Reflux Ratio", "Distillate Rate", "Condenser Temperature"}
    for name, spec in column.specs.items():
        spec.IsActive = name in start
    state = cs.column_state(lookup, case)
    assert state["active_pair"] == ["reflux_ratio", "distillate_rate"]
    assert state["final_pair_active"] is False
    for (
        name,
        spec,
    ) in column.specs.items():
        spec.IsActive = name in ("A Purity", "Reflux Ratio")
    assert cs.column_state(lookup, case)["active_pair"] is None


def test_a_column_that_cannot_be_read_is_unread():
    _, _, case, *_ = _setup()

    def gone(word, name):
        raise RuntimeError("the column is gone")

    state = cs.column_state(gone, case)
    assert state["active_pair"] is None and state["final_pair_active"] is False
    assert (
        state["converged"] is None
        and "the column is gone" in state["read_errors"]["column"]
    )


class _UnreadGoalSpec(_PuritySpec):
    @property
    def GoalValue(self):  # noqa: N802 - the COM name
        raise RuntimeError("a made-up E_FAIL on the goal's read")

    @GoalValue.setter
    def GoalValue(self, value):  # noqa: N802 - the COM name
        self.__dict__["goal"] = value


class _UnreadConvergence(_RampColumn):
    @property
    def CfsConverged(self):  # noqa: N802 - the COM name
        raise RuntimeError("a made-up E_FAIL on the convergence read")

    @CfsConverged.setter
    def CfsConverged(self, value):  # noqa: N802 - the COM name
        self.__dict__["converged"] = value


def test_a_read_that_fails_inside_the_column_state_is_unknown_and_the_rest_stands():
    column, lookup, case, door, events, out = _ramped()
    _final(door, lookup, case)
    before = cs.column_state(lookup, case, purity=0.99)
    assert (
        before["final_pair_active"] is True and before["purity_goal_is_sheet"] is True
    )
    spec = column.specs["A Purity"]
    spec.__dict__["goal"] = spec.__dict__.pop("GoalValue")
    spec.__class__ = _UnreadGoalSpec
    state = cs.column_state(lookup, case, purity=0.99)
    assert state["purity_goal"] is None and state["purity_goal_is_sheet"] is None
    assert state["converged"] is True and "read_errors" not in state
    assert state["active_pair"] == before["active_pair"]
    assert state["final_pair_active"] is True
    column.__class__ = _UnreadConvergence
    state = cs.column_state(lookup, case, purity=0.99)
    assert state["converged"] is None
    assert "made-up E_FAIL" in state["read_errors"]["CfsConverged"]
    assert state["degrees_of_freedom"] == before["degrees_of_freedom"]
    assert state["active_pair"] == before["active_pair"]
    assert state["final_pair_active"] is True


def test_the_step_keeps_each_goals_own_origin():
    column, lookup, case, door, events, out = _setup()
    record = cs.run(
        door,
        door.session,
        lookup,
        case,
        PARAMS,
        purity=0.99,
        product_fraction=_at_sheet,
        ref="column step",
        source="rule",
        log=door.log,
        condenser_origin=("answer", "a23"),
        goal_refs={"reflux_ratio": "COLUMN-RR-START"},
    )
    assert record["ok"] is True
    lines = [
        json.loads(x)
        for x in (out / "write_log.jsonl").read_text(encoding="utf-8").splitlines()
    ]

    def origin(spec):
        found = [
            (x["source"], x["ref"])
            for x in lines
            if x["object_name"].endswith(f"/{spec}")
            and x["member"] in ("Goal.SetValue", "GoalValue")
        ]
        assert found, spec
        return found[0]

    assert origin("Condenser Temperature") == ("answer", "a23")
    assert origin("Reflux Ratio") == ("rule", "COLUMN-RR-START")
    assert origin("Distillate Rate") == ("rule", "column step")


def test_the_fills_estimate_of_the_condenser_temperature_goes_under_the_fills_call():
    column, lookup, case, door, events, out = _setup()
    record = cs.run(
        door,
        door.session,
        lookup,
        case,
        PARAMS,
        purity=0.99,
        product_fraction=_at_sheet,
        ref="column step",
        source="rule",
        log=door.log,
        condenser_origin=("llm", "c-7"),
        condenser_call=("builder", "c-7"),
    )
    assert record["ok"] is True, record["error"]
    lines = [
        json.loads(x)
        for x in (out / "write_log.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    goals = [
        (
            x["object_name"].rsplit("/", 1)[1],
            x["source"],
            x["ref"],
            x["by"],
            x["call_id"],
        )
        for x in lines
        if x["member"] in ("Goal.SetValue", "GoalValue") and x["ok"]
    ]
    assert ("Condenser Temperature", "llm", "c-7", "builder", "c-7") in goals
    others = [g for g in goals if g[0] != "Condenser Temperature"]
    assert others and all(g[3:] == ("rule", None) for g in others)


def test_without_its_call_the_fills_estimate_of_the_condenser_is_refused():
    column, lookup, case, door, events, out = _setup()
    record = cs.run(
        door,
        door.session,
        lookup,
        case,
        PARAMS,
        purity=0.99,
        ref="column step",
        source="rule",
        log=door.log,
        condenser_origin=("llm", "c-7"),
    )
    assert record["ok"] is False
    assert record["error"]["code"] == "start_pair_switch"
    assert "names no model call" in record["error"]["problems"][0]


FLAT = {
    "start_pair": "reflux_ratio+distillate_rate",
    "final_pair": "purity+reflux_ratio",
    "start_goal_reflux_ratio": 2.0,
    "start_goal_distillate_rate": 100.0,
    "condenser_temperature_C": 40.0,
    "iteration_cap": 1000.0,
}


def test_the_flat_form_gives_the_steps_own_parameters():
    column, lookup, case, door, events, out = _setup()
    params, problems = cs.from_flat(FLAT)
    assert problems == [] and params == PARAMS
    assert isinstance(params["iteration_cap"], int)
    kw = {"case": case, "registry": door.registry, "defaults": door.defaults}
    assert cs.check_params(params, purity=0.99, **kw) == []
    assert cs.from_flat(PARAMS) == (PARAMS, [])


def test_the_flat_form_leaves_its_faults_to_the_check():
    column, lookup, case, door, events, out = _setup()
    kw = {"case": case, "registry": door.registry, "defaults": door.defaults}
    params, problems = cs.from_flat({**FLAT, "start_goals": "both forms"})
    assert problems == [
        "start_goals and start_goal_<role> are two forms of one parameter: give one"
    ]
    odd = {
        **FLAT,
        "start_pair": "reflux_ratio, distillate_rate",
        "iteration_cap": 1000.5,
        "start_goal_boil_up": 3.0,
        "web_page": "x",
    }
    params, problems = cs.from_flat(odd)
    assert problems == [] and params["iteration_cap"] == 1000.5
    text = " ".join(cs.check_params(params, purity=0.99, **kw))
    for part in (
        "start_pair is one of",
        "iteration_cap",
        "unknown parameter 'web_page'",
    ):
        assert part in text


def test_the_column_that_the_prompt_shows_may_come_back_as_a_parameter():
    column, lookup, case, door, events, out = _setup()
    kw = {"case": case, "registry": door.registry, "defaults": door.defaults}
    params, problems = cs.from_flat({**FLAT, "column": case.column})
    assert problems == [] and cs.check_params(params, purity=0.99, **kw) == []
    params, _ = cs.from_flat({**FLAT, "column": "T-2 Column"})
    assert cs.check_params(params, purity=0.99, **kw) == [
        "column is 'T-1 Column', the column of this step: give it or leave it out"
    ]


def test_the_prompt_shows_the_columns_own_pairs_goals_and_ranges():
    column, lookup, case, door, events, out = _setup()
    shown = cs.flat_help(case, door.defaults)
    assert shown["column"] == "T-1 Column"
    assert shown["start_pair"][0] == "reflux_ratio+distillate_rate"
    assert set(shown["start_pair"]) == {
        "reflux_ratio+distillate_rate",
        "purity+reflux_ratio",
        "purity+recovery",
        "purity+distillate_rate",
    }
    assert shown["start_goal_distillate_rate"]["unit"] == "kgmole/h"
    assert shown["condenser_temperature_C"]["optional"] is True
    lo, hi = (int(door.defaults[k].value) for k in ("COLUMN-CAP-MIN", "COLUMN-CAP-MAX"))
    assert shown["iteration_cap"] == {"whole number in": [lo, hi]}
    total = CaseObjects(
        case.plan,
        [],
        {},
        column=case.column,
        column_label=case.column_label,
        spec_names={k: v for k, v in case.spec_names.items() if k != "recovery"},
        partial=False,
    )
    shown = cs.flat_help(total, door.defaults)
    assert "purity+recovery" not in shown["start_pair"]
    assert "start_goal_recovery" not in shown
    assert "condenser_temperature_C" not in shown


def _lines(out):
    return [
        json.loads(x)
        for x in (out / "write_log.jsonl").read_text(encoding="utf-8").splitlines()
    ]


def test_the_start_half_runs_the_start_pair_and_does_not_switch():
    column, lookup, case, door, events, out = _setup()
    record = cs.run(door, door.session, lookup, case, PARAMS, purity=0.99, half="start")
    assert record["error"] is None and record["ok"] is True
    result = record["result"]
    assert result["runs"] == 1 and column.runs == 1
    assert result["active_pair"] == ["reflux_ratio", "distillate_rate"]
    assert result["final_pair_active"] is False
    assert set(result["active"]) == {
        "Reflux Ratio",
        "Distillate Rate",
        "Condenser Temperature",
    }
    assert column.specs["A Purity"].GoalValue is None
    assert "not_written" not in result


def test_the_final_half_switches_to_the_final_pair_and_runs_once():
    column, lookup, case, door, events, out = _setup()
    cs.run(door, door.session, lookup, case, PARAMS, purity=0.99, half="start")
    first = len(_lines(out))
    final = {**PARAMS, "iteration_cap": 1500}
    record = cs.run(
        door,
        door.session,
        lookup,
        case,
        final,
        purity=0.99,
        half="final",
        product_fraction=lambda: 0.99,
    )
    assert record["error"] is None and record["ok"] is True
    result = record["result"]
    assert result["runs"] == 1 and column.runs == 2
    assert result["final_pair_active"] is True
    assert set(result["active"]) == {
        "A Purity",
        "Reflux Ratio",
        "Condenser Temperature",
    }
    assert column.specs["A Purity"].GoalValue == 0.99
    assert column.MaximumIterations == 1500
    lines = _lines(out)[first:]
    assert record["write_seq"] == [lines[0]["seq"], lines[-1]["seq"]]
    assert lines[0]["member"] == "MaximumIterations" and lines[0]["hold"] == 0
    assert [x["member"] for x in lines if x["member"] == "Run"] == ["Run"]
    assert not [x for x in lines if x["member"] == "Reset"]
    goals = [(x["member"], x["object_name"]) for x in lines if "Goal" in x["member"]]
    assert goals == [("GoalValue", f"{case.column}/A Purity")]
    assert result["not_written"] == {
        "names": ["start_pair", "start_goals", "condenser_temperature_C"],
        "why": cs.FINAL_HALF_WRITES,
    }
    ramp = result["ramp"]
    assert ramp["read"] is None
    assert ramp["read_why"].startswith("the purity could not be read")
    assert (ramp["from_source"], ramp["from"], ramp["stream_fraction"]) == (
        "stream",
        0.99,
        0.99,
    )
    assert ramp["goals"] == [] and ramp["reached"] == 0.99


def test_a_final_half_that_stops_still_names_what_it_did_not_write():
    column, lookup, case, door, events, out = _setup()
    cs.run(door, door.session, lookup, case, PARAMS, purity=0.99, half="start")

    def run():
        raise RuntimeError("a made-up COM error of the run")

    column.Run = run
    record = cs.run(
        door,
        door.session,
        lookup,
        case,
        PARAMS,
        purity=0.99,
        half="final",
        product_fraction=lambda: 0.99,
    )
    assert record["ok"] is False and record["error"] is not None
    assert record["error"]["class"] != "stop"
    assert record["result"]["not_written"]["names"] == [
        "start_pair",
        "start_goals",
        "condenser_temperature_C",
    ]
    assert cs.not_written_by_final({"iteration_cap": 1500}) is None
    assert cs.not_written_by_final({"start_goals": {}, "start_pair": None}) is None
    text = (Path(cs.__file__).parent / "instructions" / "builder.md").read_text(
        encoding="utf-8"
    )
    assert "`not_written`" in text


def test_an_unknown_half_is_refused_before_any_call():
    column, lookup, case, door, events, out = _setup()
    with pytest.raises(ValueError, match="half"):
        cs.run(door, door.session, lookup, case, PARAMS, purity=0.99, half="middle")
    assert column.runs == 0 and not (out / "write_log.jsonl").exists()


STOPPED_NAMES = ["start_pair", "start_goals", "condenser_temperature_C"]


def _ramped(**column):
    made = _setup(make=lambda names: _RampColumn(names, **column))
    col, lookup, case, door, events, out = made
    record = cs.run(door, door.session, lookup, case, PARAMS, purity=0.99, half="start")
    assert record["ok"] is True and col.purity == col.start_purity
    return made


def _purity_writes(out, first=0):
    return [
        (x["value"], x["source"], x["ref"], x["by"], x["call_id"])
        for x in _lines(out)[first:]
        if x["object_name"].endswith("/A Purity") and x["member"] == "GoalValue"
    ]


def _final(door, lookup, case, **kwargs):
    return cs.run(
        door, door.session, lookup, case, PARAMS, purity=0.99, half="final", **kwargs
    )


def test_the_ramps_goals_are_geometric_in_the_impurity_and_end_on_the_sheets():
    goals = cs.ramp_goals(0.9, 0.99, 4)
    assert len(goals) == 4 and goals[-1] == 0.99
    factors = [(1 - a) / (1 - b) for a, b in zip([0.9, *goals], goals)]
    assert factors == pytest.approx([10**0.25] * 4)
    assert cs.ramp_goals(0.99, 0.9, 2) == pytest.approx([1 - 0.01 * 10**0.5, 0.9])
    assert cs.ramp_goals(1.0, 0.99, 2) == pytest.approx([0.995, 0.99])
    assert cs.ramp_goals(0.99, 0.99, 4) == []
    with pytest.raises(ValueError, match="at least one step"):
        cs.ramp_goals(0.9, 0.99, 0)


def test_the_number_of_steps_is_a_row_of_the_defaults_that_the_fill_does_not_see():
    rows = tpl.load_defaults()
    row = rows[tpl.PURITY_STEPS]
    assert (row.label, row.value, row.unit, row.rule) == (
        "DEFAULT",
        4.0,
        "steps",
        "value",
    )
    assert row.source == "operational limit" and tpl.purity_steps(rows) == 4
    assert tpl.PURITY_STEPS in tpl.RUN_ROWS
    for value in (0.0, -1.0, 2.5, None):
        bad = {**rows, tpl.PURITY_STEPS: replace(row, value=value)}
        with pytest.raises(ValueError, match="whole number of at least 1"):
            tpl.purity_steps(bad)
    with pytest.raises(ValueError, match="no row"):
        tpl.purity_steps({k: v for k, v in rows.items() if k != tpl.PURITY_STEPS})


def test_the_final_half_switches_at_the_purity_read_then_steps_to_the_sheets():
    column, lookup, case, door, events, out = _ramped()
    first = len(_lines(out))
    record = _final(door, lookup, case, time_left=lambda: 1e6)
    assert record["error"] is None and record["ok"] is True
    result = record["result"]
    goals = cs.ramp_goals(0.9, 0.99, 4)
    assert column.goals_run == [0.9, *goals] and column.purity == 0.99
    assert result["runs"] == 5 and column.runs == 6
    ramp = result["ramp"]
    assert (ramp["from"], ramp["target"], ramp["steps"], ramp["done"]) == (
        0.9,
        0.99,
        4,
        4,
    )
    assert ramp["goals"] == goals and ramp["reached"] == 0.99
    assert not {"failed_at", "out_of_time", "left_on"} & set(ramp)
    writes = _purity_writes(out, first)
    assert [w[0] for w in writes] == [0.9, *goals]
    assert [w[1] for w in writes] == ["rule"] * 4 + ["answer"]
    assert [w[2] for w in writes] == [
        f"{cs.RAMP_REF}: the purity read before the switch",
        f"{cs.RAMP_REF}: step 1 of 4",
        f"{cs.RAMP_REF}: step 2 of 4",
        f"{cs.RAMP_REF}: step 3 of 4",
        "product.purity",
    ]
    runs = [x for x in _lines(out)[first:] if x["member"] == "Run"]
    assert len(runs) == 5 and all(x["ok"] for x in _lines(out)[first:])
    assert result["purity_goal"] == 0.99 and result["purity_goal_is_sheet"] is True
    assert pass_column(result)[0] is True
    assert result["not_written"]["names"] == STOPPED_NAMES


def test_a_step_that_does_not_converge_stops_the_half_on_its_last_converged_state():
    column, lookup, case, door, events, out = _ramped(reach=0.975)
    _no_halving(door)
    record = _final(door, lookup, case)
    g = cs.ramp_goals(0.9, 0.99, 4)
    assert record["ok"] is False
    assert (record["error"]["class"], record["error"]["code"]) == (
        "stop",
        cs.RAMP_STOPPED,
    )
    [text] = record["error"]["problems"]
    assert "converged, and 2 of 4 steps" in text
    assert "case_changed" not in record["error"]
    assert f"the step to {g[2]:.6g} did not converge" in text
    assert f"stands on the purity goal {g[1]:.6g}, set back" in text
    assert column.goals_run == [0.9, g[0], g[1], g[2], g[1]]
    assert column.purity == g[1] and column.CfsConverged is True
    result = record["result"]
    assert result["runs"] == 5
    ramp = result["ramp"]
    assert (ramp["done"], ramp["reached"], ramp["failed_at"]) == (2, g[1], g[2])
    assert (ramp["left_on"], ramp["set_back"], ramp["left_converged"]) == (
        g[1],
        True,
        True,
    )
    assert result["converged"] is True and result["final_pair_active"] is True
    assert result["purity_goal"] == g[1] and result["purity_goal_is_sheet"] is False
    assert pass_column(result)[0] is False
    assert result["not_written"]["names"] == STOPPED_NAMES


def test_with_one_step_the_step_after_the_switch_is_the_sheets_purity():
    column, lookup, case, door, events, out = _ramped()
    row = door.defaults[tpl.PURITY_STEPS]
    door.defaults[tpl.PURITY_STEPS] = replace(row, value=1.0)
    _no_halving(door)
    record = _final(door, lookup, case)
    assert record["error"]["code"] == cs.RAMP_STOPPED
    assert "0 of 1 steps" in record["error"]["problems"][0]
    assert column.goals_run == [0.9, 0.99, 0.9] and column.purity == 0.9
    ramp = record["result"]["ramp"]
    assert (ramp["steps"], ramp["done"], ramp["failed_at"], ramp["left_on"]) == (
        1,
        0,
        0.99,
        0.9,
    )


def test_a_switch_that_does_not_converge_sets_the_column_back_on_its_start_pair():
    column, lookup, case, door, events, out = _ramped(step_limit=0.5)
    record = _final(door, lookup, case)
    assert record["error"]["code"] == cs.RAMP_STOPPED
    [text] = record["error"]["problems"]
    assert (
        "the switch to the final pair at the purity read (0.9) did not converge" in text
    )
    assert "stands on the specifications active before the switch" in text
    assert column.goals_run == [0.9] and column.CfsConverged is True
    result = record["result"]
    assert result["active_pair"] == ["reflux_ratio", "distillate_rate"]
    assert result["final_pair_active"] is False and result["runs"] == 2
    ramp = result["ramp"]
    assert (ramp["done"], ramp["reached"], ramp["failed_at"]) == (0, None, 0.9)
    assert ramp["left_on"] == "the specifications active before the switch"
    assert ramp["set_back"] is True and ramp["left_converged"] is True
    assert "case_changed" not in record["error"]


def test_a_set_back_run_that_does_not_converge_is_said_in_the_result():
    column, lookup, case, door, events, out = _ramped(reach=0.975, spoil=True)
    record = _final(door, lookup, case)
    g = cs.ramp_goals(0.9, 0.99, 4)
    assert record["error"]["code"] == cs.RAMP_STOPPED
    [text] = record["error"]["problems"]
    assert "converged False" in text
    assert column.goals_run == [0.9, g[0], g[1], g[2], g[1]]
    ramp = record["result"]["ramp"]
    assert (ramp["left_on"], ramp["set_back"], ramp["left_converged"]) == (
        g[1],
        True,
        False,
    )
    assert record["result"]["converged"] is False
    assert record["error"]["case_changed"] is True


def test_a_set_back_that_does_not_take_runs_no_more_and_says_so():
    column, lookup, case, door, events, out = _ramped(reach=0.975)
    spec = column.specs["A Purity"]

    class _NoLower(type(spec)):
        @property
        def GoalValue(self):  # noqa: N802 - the COM name
            return self.__dict__.get("goal")

        @GoalValue.setter
        def GoalValue(self, value):  # noqa: N802 - the COM name
            held = self.__dict__.get("goal")
            if value is not None and held is not None and value < held:
                raise RuntimeError("a made-up E_FAIL: the goal is not taken")
            self.__dict__["goal"] = value

    spec.__dict__["goal"] = spec.__dict__.pop("GoalValue")
    spec.__class__ = _NoLower
    record = _final(door, lookup, case)
    g = cs.ramp_goals(0.9, 0.99, 4)
    assert record["error"]["code"] == cs.RAMP_STOPPED
    [text] = record["error"]["problems"]
    assert "the set back did not take (" in text
    assert column.goals_run == [0.9, g[0], g[1], g[2]]
    ramp = record["result"]["ramp"]
    assert (ramp["failed_at"], ramp["left_on"], ramp["set_back"]) == (
        g[2],
        cs.SET_BACK_LEFT,
        False,
    )
    assert "A Purity" in ramp["set_back_failed"] and ramp["left_converged"] is False
    assert record["result"]["converged"] is False
    assert record["error"]["case_changed"] is True


def test_a_step_that_the_door_refuses_is_not_written_and_stops_the_ramp(monkeypatch):
    column, lookup, case, door, events, out = _ramped()
    monkeypatch.setattr(cs, "ramp_goals", lambda a, b, n: [0.95, 1.5, 0.97, 0.99][:n])
    record = _final(door, lookup, case)
    assert record["error"]["code"] == cs.RAMP_STOPPED
    [text] = record["error"]["problems"]
    assert "the door refused the step to 1.5:" in text
    assert column.goals_run == [0.9, 0.95] and column.purity == 0.95
    ramp = record["result"]["ramp"]
    assert (ramp["done"], ramp["failed_at"], ramp["left_on"], ramp["set_back"]) == (
        1,
        1.5,
        0.95,
        False,
    )
    assert ramp["left_converged"] is True and ramp["write_refused"]
    assert record["result"]["converged"] is True


def test_a_call_of_both_whose_start_half_fails_says_its_final_half_did_not_run():
    class _NoStart(_StepColumn):
        def Run(self):  # noqa: N802 - the COM name
            super().Run()
            self.CfsConverged = False

    column, lookup, case, door, events, out = _setup(make=_NoStart)
    record = cs.run(door, door.session, lookup, case, PARAMS, purity=0.99, half="both")
    assert record["ok"] is False and record["error"] is None
    assert record["result"]["final_half"] == cs.FINAL_NOT_RUN
    assert record["result"]["final_pair_active"] is False


def test_a_call_of_both_whose_start_half_stops_says_its_final_half_did_not_run():
    column, lookup, case, door, events, out = _setup()
    params = {k: v for k, v in PARAMS.items() if k != "condenser_temperature_C"}
    seen = []
    record = cs.run(
        door,
        door.session,
        lookup,
        case,
        params,
        purity=0.99,
        half="both",
        log=lambda e, r: seen.append((e, r)),
    )
    assert record["error"]["code"] == "condenser_temperature_unknown"
    assert record["result"]["final_half"] == cs.FINAL_NOT_RUN_STOP
    [line] = [r for e, r in seen if e == "column_step"]
    assert line["half"] == "both" and line["final_half"] == cs.FINAL_NOT_RUN_STOP

    column, lookup, case, door, events, out = _setup()

    def com_error():
        raise OSError(-2147467259, "Unspecified error")

    column.Run = com_error
    record = cs.run(door, door.session, lookup, case, PARAMS, purity=0.99, half="both")
    assert record["error"]["class"] == "OSError"
    assert record["result"]["final_half"] == cs.FINAL_NOT_RUN_STOP

    column, lookup, case, door, events, out = _ramped()
    record = _final(door, lookup, case)
    assert "final_half" not in (record["result"] or {})


def test_the_steps_log_line_names_the_half_that_ran_and_not_written():
    column, lookup, case, door, events, out = _ramped()
    seen = []
    _final(door, lookup, case, log=lambda e, r: seen.append((e, r)))
    [line] = [r for e, r in seen if e == "column_step"]
    assert line["half"] == "final" and line["not_written"] == STOPPED_NAMES
    assert line["ok"] is True


def test_the_ramp_stops_before_a_step_that_the_time_left_does_not_hold():
    column, lookup, case, door, events, out = _ramped()
    first = len(_lines(out))
    record = _final(door, lookup, case, time_left=lambda: 0.0)
    assert record["error"]["code"] == cs.RAMP_STOPPED
    assert "does not hold step 1 of 4" in record["error"]["problems"][0]
    ramp = record["result"]["ramp"]
    assert ramp["out_of_time"] == {
        "before": "step 1 of 4 with the set back it may need",
        "left_s": 0.0,
        "needed_s": 2 * (door.release_deadline_s + door.read_back_s + cs.RUN_S),
    }
    assert (ramp["done"], ramp["left_on"], ramp["set_back"]) == (0, 0.9, False)
    assert column.goals_run == [0.9]
    assert [w[0] for w in _purity_writes(out, first)] == [0.9]
    assert "case_changed" not in record["error"]


def test_the_ramps_clock_counts_the_doors_own_deadline_while_it_is_raised():
    column, lookup, case, door, events, out = _ramped()
    own = door.release_deadline_s
    need = 2 * (own + door.read_back_s + cs.RUN_S)
    door.own_release_deadline_s = own
    door.release_deadline_s = door.loop_deadline_s = 10 * own
    try:
        record = _final(door, lookup, case, time_left=lambda: need)
    finally:
        door.release_deadline_s, door.loop_deadline_s = own, None
        door.own_release_deadline_s = None
    ramp = record["result"]["ramp"]
    assert record["ok"] is True and "out_of_time" not in ramp, ramp
    assert need < 2 * (10 * own + door.read_back_s + 10 * own)


def test_a_call_of_the_builder_ramps_under_its_own_call():
    column, lookup, case, door, events, out = _setup(make=_RampColumn)
    record = cs.run(
        door,
        door.session,
        lookup,
        case,
        PARAMS,
        purity=0.99,
        source="llm",
        ref="c-7",
        call_id="c-7",
        by="builder",
        log=door.log,
    )
    assert record["error"] is None and record["ok"] is True
    result = record["result"]
    assert result["runs"] == 6 and result["ramp"]["done"] == 4
    writes = _purity_writes(out)
    assert len(writes) == 5 and {(w[3], w[4]) for w in writes} == {("builder", "c-7")}
    assert [w[1] for w in writes] == ["rule"] * 4 + ["answer"]
    assert result["purity_goal_is_sheet"] is True and pass_column(result)[0] is True


def test_a_final_half_on_a_column_that_has_not_converged_is_refused_before_any_write():
    column, lookup, case, door, events, out = _ramped()
    column.CfsConverged = False
    first, runs = len(_lines(out)), column.runs
    record = _final(door, lookup, case, product_fraction=lambda: 0.9)
    assert record["ok"] is False
    error = record["error"]
    assert (error["class"], error["code"]) == ("refused", cs.FINAL_ON_UNCONVERGED)
    assert error["case_changed"] is False
    assert error["problems"] == [cs.FINAL_ON_UNCONVERGED_TEXT]
    assert "call both halves" in cs.FINAL_ON_UNCONVERGED_TEXT
    assert record["result"]["converged"] is False
    assert "ramp" not in record["result"]
    assert len(_lines(out)) == first and column.runs == runs
    assert column.goals_run == []


def test_the_help_and_the_instructions_say_the_final_half_needs_a_converged_column():
    from sketch2sim.optim.spec_loop import stage

    help_text = stage.HALF_HELP["final"]
    assert cs.FINAL_ON_UNCONVERGED in help_text and "call both" in help_text
    assert "case_changed" in help_text
    text = (Path(cs.__file__).parent / "instructions" / "builder.md").read_text(
        encoding="utf-8"
    )
    [line] = [x for x in text.splitlines() if f"`{cs.FINAL_ON_UNCONVERGED}`" in x]
    assert "call `both`" in line and "`case_changed`" in line


@pytest.mark.parametrize("value", [-32767.0, 0.0, 1.5, float("nan")])
def test_a_purity_read_outside_0_to_1_starts_the_ramp_from_the_stream(value):
    column, lookup, case, door, events, out = _ramped()
    column.purity = value
    why = f"the purity read {value!r}, no fraction inside (0, 1]"
    assert cs.read_purity(lookup, case) == (None, why)
    ramp = cs.plan_ramp(
        lookup,
        case,
        {"converged": True},
        0.99,
        4,
        final=PARAMS["final_pair"],
        fraction=lambda: 0.9,
    )
    assert (ramp["from_source"], ramp["from"], ramp["read"]) == ("stream", 0.9, None)
    assert ramp["read_why"] == why and ramp["goals"] == cs.ramp_goals(0.9, 0.99, 4)
    for fraction in (None, lambda: None, lambda: 1.5):
        with pytest.raises(LoopStop) as stop:
            cs.plan_ramp(
                lookup,
                case,
                {"converged": True},
                0.99,
                4,
                final=PARAMS["final_pair"],
                fraction=fraction,
            )
        assert stop.value.code == cs.RAMP_NO_START and why in str(stop.value)


def test_the_ramp_starts_from_the_read_only_where_the_stream_agrees_or_is_unknown():
    column, lookup, case, door, events, out = _ramped()

    def plan(fraction=None):
        return cs.plan_ramp(
            lookup,
            case,
            {"converged": True},
            0.99,
            4,
            final=PARAMS["final_pair"],
            fraction=fraction,
        )

    agree = plan(lambda: 0.9 + 1e-12)
    assert (agree["from_source"], agree["from"]) == ("specification", 0.9)
    assert agree["stream_fraction"] == 0.9 + 1e-12 and "stream_why" not in agree
    alone = plan()
    assert (alone["from_source"], alone["from"], alone["stream_fraction"]) == (
        "specification",
        0.9,
        None,
    )
    assert alone["stream_why"] == "the product stream's fraction is not read here"

    def broken():
        raise RuntimeError("a made-up E_FAIL of the stream")

    assert plan(broken)["stream_why"].startswith(
        "the product stream's fraction could not be read (RuntimeError"
    )
    away = plan(lambda: 0.93)
    assert (away["from_source"], away["from"], away["read"]) == ("stream", 0.93, 0.9)
    assert away["goals"] == cs.ramp_goals(0.93, 0.99, 4)
    first = len(_lines(out))
    record = _final(
        door, lookup, case, product_fraction=lambda: 0.93, time_left=lambda: 1e6
    )
    assert record["error"] is None and record["ok"] is True
    assert column.goals_run[0] == 0.93 and column.purity == 0.99
    writes = _purity_writes(out, first)
    assert writes[0][:3] == (
        0.93,
        "rule",
        f"{cs.RAMP_REF}: the product stream's fraction before the switch",
    )
    assert writes[-1][:3] == (0.99, "answer", "product.purity")
    assert record["result"]["ramp"]["from_source"] == "stream"


def test_a_final_half_on_the_final_pair_at_the_sheets_purity_makes_no_step():
    column, lookup, case, door, events, out = _ramped()
    assert _final(door, lookup, case, time_left=lambda: 1e6)["ok"] is True
    first, ran = len(_lines(out)), list(column.goals_run)
    record = _final(door, lookup, case, time_left=lambda: 1e6)
    assert record["error"] is None and record["ok"] is True
    assert record["result"]["ramp"] == {"skipped": cs.RAMP_AT_SHEET, "target": 0.99}
    assert record["result"]["runs"] == 1 and column.goals_run == [*ran, 0.99]
    writes = _purity_writes(out, first)
    assert [w[:3] for w in writes] == [(0.99, "answer", "product.purity")]


def test_a_final_half_whose_ramp_has_no_start_stops_before_any_write():
    column, lookup, case, door, events, out = _ramped()
    column.purity = None
    first, runs = len(_lines(out)), column.runs
    record = _final(door, lookup, case)
    assert record["ok"] is False
    error = record["error"]
    assert (error["class"], error["code"]) == ("stop", cs.RAMP_NO_START)
    assert "case_changed" not in error
    assert len(_lines(out)) == first and column.runs == runs
    assert record["write_seq"] is None and column.goals_run == []


class _DroppedPurity(_PuritySpec):
    def __init__(self, name, column, dropped):
        self._goal, self.dropped, self.spoiled = None, dropped, False
        super().__init__(name, column)

    @property
    def GoalValue(self):  # noqa: N802 - the COM name
        return self._goal

    @GoalValue.setter
    def GoalValue(self, value):  # noqa: N802 - the COM name
        self.spoiled = self.spoiled or value == self.dropped
        self._goal = None if self.spoiled else value


class _DroppedColumn(_RampColumn):
    def __init__(self, names, **kwargs):
        super().__init__(names, **kwargs)
        self.specs["A Purity"] = _DroppedPurity("A Purity", self, dropped=0.96)


def test_a_step_whose_write_and_set_back_both_fail_leaves_the_case_changed(
    monkeypatch,
):
    column, lookup, case, door, events, out = _setup(make=_DroppedColumn)
    start = cs.run(door, door.session, lookup, case, PARAMS, purity=0.99, half="start")
    assert start["ok"] is True
    monkeypatch.setattr(cs, "ramp_goals", lambda a, b, n: [0.95, 0.96, 0.97, 0.99][:n])
    record = _final(door, lookup, case)
    error = record["error"]
    assert (error["class"], error["code"]) == ("stop", cs.RAMP_STOPPED)
    assert error["case_changed"] is True
    ramp = record["result"]["ramp"]
    assert (ramp["done"], ramp["failed_at"], ramp["set_back"]) == (1, 0.96, False)
    assert ramp["left_converged"] is True and ramp["write_failed"]
    assert ramp["set_back_failed"].startswith("failed [")
    assert column.goals_run == [0.9, 0.95]


def test_the_column_state_reads_the_purity_goal_only_on_the_final_pair():
    column, lookup, case, door, events, out = _ramped()
    state = cs.column_state(lookup, case, purity=0.99)
    assert state["final_pair_active"] is False and "purity_goal" not in state
    _final(door, lookup, case)
    state = cs.column_state(lookup, case, purity=0.99)
    assert state["purity_goal"] == 0.99 and state["purity_goal_is_sheet"] is True
    assert cs.column_state(lookup, case, purity=0.98)["purity_goal_is_sheet"] is False
    assert "purity_goal" not in cs.column_state(lookup, case)


def test_the_help_says_the_final_pairs_other_goal_keeps_the_start_halfs():
    from sketch2sim.optim.spec_loop import stage

    text = (Path(cs.__file__).parent / "instructions" / "builder.md").read_text(
        encoding="utf-8"
    )
    said = "the final pair's other specification keeps the goal that the start half"
    assert said in text and said in stage.HALF_HELP["final"]
    assert "(from)" in stage.HALF_HELP["final"]
    assert "(goals)" in stage.HALF_HELP["final"]


def test_the_builders_instructions_say_reaction_closed_ends_on_a_reaction_call():
    text = (Path(cs.__file__).parent / "instructions" / "builder.md").read_text(
        encoding="utf-8"
    )
    [line] = [x for x in text.splitlines() if "`reaction_closed`" in x]
    assert "fails until a call of `reaction` comes last again" in line
    assert "with the column and the Recycles as they then stand" in line


def test_the_builders_instructions_name_the_ramps_stop_and_its_result():
    text = (Path(cs.__file__).parent / "instructions" / "builder.md").read_text(
        encoding="utf-8"
    )
    assert f"`{cs.RAMP_STOPPED}`" in text and "`ramp`" in text


def _no_halving(door):
    row = door.defaults[tpl.PURITY_HALVINGS]
    door.defaults[tpl.PURITY_HALVINGS] = replace(row, value=0.0)


def _between(a, b, t):
    to_x, to_p = cs.ramp_measure(a, b)
    return to_p(to_x(a) + t * (to_x(b) - to_x(a)))


def test_the_halvings_are_a_row_of_the_defaults_that_the_fill_does_not_see():
    rows = tpl.load_defaults()
    row = rows[tpl.PURITY_HALVINGS]
    assert (row.label, row.value, row.unit, row.rule) == (
        "DEFAULT",
        3.0,
        "halvings",
        "value",
    )
    assert row.source == "operational limit" and tpl.purity_halvings(rows) == 3
    assert "89.3, item 3" in row.note and tpl.PURITY_HALVINGS in tpl.RUN_ROWS
    assert (
        tpl.purity_halvings({**rows, tpl.PURITY_HALVINGS: replace(row, value=0.0)}) == 0
    )
    for value in (-1.0, 2.5, None):
        bad = {**rows, tpl.PURITY_HALVINGS: replace(row, value=value)}
        with pytest.raises(ValueError, match="whole number of at least 0"):
            tpl.purity_halvings(bad)
    with pytest.raises(ValueError, match="no row"):
        tpl.purity_halvings({k: v for k, v in rows.items() if k != tpl.PURITY_HALVINGS})


def test_the_ramps_measure_is_the_logarithm_of_the_impurity():
    to_x, to_p = cs.ramp_measure(0.9, 0.99)
    assert to_x(0.9) == pytest.approx(math.log(0.1))
    assert to_p(to_x(0.95)) == pytest.approx(0.95)
    assert _between(0.9, 0.99, 0.5) == pytest.approx(1.0 - math.sqrt(0.1 * 0.01))
    to_x, to_p = cs.ramp_measure(0.0, 1.0)
    assert (to_x(0.25), to_p(0.75)) == (0.25, 0.75)


def test_a_halved_step_that_converges_lets_the_ramp_go_on_to_the_sheets_purity():
    column, lookup, case, door, events, out = _ramped()
    row = door.defaults[tpl.PURITY_STEPS]
    door.defaults[tpl.PURITY_STEPS] = replace(row, value=1.0)
    first = len(_lines(out))
    record = _final(door, lookup, case)
    assert record["error"] is None and record["ok"] is True
    half, quarters = (
        _between(0.9, 0.99, 0.5),
        [_between(0.9, 0.99, t) for t in (0.25, 0.5, 0.75)],
    )
    assert column.goals_run == pytest.approx(
        [0.9, 0.99, 0.9, half, 0.9, *quarters, 0.99]
    )
    assert column.purity == 0.99
    ramp = record["result"]["ramp"]
    assert ramp["halvings"] == 3 and len(ramp["halved"]) == 2
    assert ramp["halved"][0] == {"failed_at": 0.99, "step": 0.5}
    assert ramp["halved"][1]["failed_at"] == pytest.approx(half)
    assert ramp["halved"][1]["step"] == 0.25
    assert (ramp["done"], ramp["position"], ramp["reached"]) == (4, 1.0, 0.99)
    assert not {"failed_at", "out_of_time", "left_on"} & set(ramp)
    writes = _purity_writes(out, first)
    assert [w[2] for w in writes] == [
        f"{cs.RAMP_REF}: the purity read before the switch",
        "product.purity",
        f"{cs.RAMP_REF}: the purity read before the switch",
        f"{cs.RAMP_REF}: step 0.5 of 1",
        f"{cs.RAMP_REF}: the purity read before the switch",
        f"{cs.RAMP_REF}: step 0.25 of 1",
        f"{cs.RAMP_REF}: step 0.5 of 1",
        f"{cs.RAMP_REF}: step 0.75 of 1",
        "product.purity",
    ]
    assert record["result"]["purity_goal_is_sheet"] is True
    assert pass_column(record["result"])[0] is True


class _LinearColumn(_RampColumn):
    def __init__(self, names, *, move, **kwargs):
        super().__init__(names, **kwargs)
        self.move = move

    def Run(self):  # noqa: N802 - the COM name
        self.runs += 1
        active = [n for n, s in self.specs.items() if s.IsActive]
        self.DegreesOfFreedom = 3 - len(active)
        ok = len(active) == 3
        spec = self.specs["A Purity"]
        if ok and spec.IsActive:
            goal = spec.GoalValue
            self.goals_run.append(goal)
            ok = (
                goal is not None
                and self.purity is not None
                and abs(goal - self.purity) <= self.move
            )
            if ok:
                self.purity = goal
        elif ok:
            self.purity = self.start_purity
        self.CfsConverged = ok


def test_a_halved_step_on_the_linear_measure_is_half_a_step_in_the_purity():
    made = _setup(make=lambda names: _LinearColumn(names, move=0.004, start_purity=1.0))
    column, lookup, case, door, events, out = made
    start = cs.run(door, door.session, lookup, case, PARAMS, purity=0.99, half="start")
    assert start["ok"] is True and column.purity == 1.0
    assert cs.ramp_measure(1.0, 0.99)[0](0.995) == 0.995
    row = door.defaults[tpl.PURITY_STEPS]
    door.defaults[tpl.PURITY_STEPS] = replace(row, value=1.0)
    record = _final(door, lookup, case)
    assert record["error"] is None and record["ok"] is True
    half, quarters = 1.0 - 0.01 / 2, [1.0 - 0.01 * t for t in (0.25, 0.5, 0.75)]
    assert column.goals_run == pytest.approx(
        [1.0, 0.99, 1.0, half, 1.0, *quarters, 0.99]
    )
    assert column.purity == 0.99
    ramp = record["result"]["ramp"]
    assert ramp["from"] == 1.0 and len(ramp["halved"]) == 2
    assert ramp["halved"][0] == {"failed_at": 0.99, "step": 0.5}
    assert ramp["halved"][1]["failed_at"] == pytest.approx(half)
    assert ramp["halved"][1]["step"] == 0.25
    assert (ramp["done"], ramp["position"], ramp["reached"]) == (4, 1.0, 0.99)
    assert record["result"]["purity_goal_is_sheet"] is True


def test_the_ramp_stops_only_where_a_step_of_the_last_halved_size_fails():
    column, lookup, case, door, events, out = _ramped(reach=0.975)
    record = _final(door, lookup, case)
    g = cs.ramp_goals(0.9, 0.99, 4)
    assert record["ok"] is False and record["error"]["code"] == cs.RAMP_STOPPED
    p = {t: _between(0.9, 0.99, t / 4) for t in (2.25, 2.375, 2.5)}
    assert column.goals_run == pytest.approx(
        [0.9, g[0], g[1], g[2], g[1], p[2.5], g[1], p[2.25], p[2.5], p[2.25]]
        + [p[2.375], p[2.5], p[2.375]]
    )
    ramp = record["result"]["ramp"]
    assert [h["step"] for h in ramp["halved"]] == [0.5, 0.25, 0.125]
    assert [h["failed_at"] for h in ramp["halved"]] == pytest.approx(
        [g[2], p[2.5], p[2.5]]
    )
    assert ramp["position"] == 2.375 and ramp["done"] == 4
    assert ramp["failed_at"] == pytest.approx(p[2.5])
    assert ramp["left_on"] == pytest.approx(p[2.375])
    assert ramp["left_converged"] is True
    [text] = record["error"]["problems"]
    assert "converged, and 4 steps, to 2.375 of 4 planned steps" in text
    assert "the step was halved 3 of 3 times" in text
    assert "case_changed" not in record["error"]
    assert pass_column(record["result"])[0] is False


class _PairColumn(_RampColumn):
    def __init__(self, names, *, reach_by, start_again=True, **kwargs):
        super().__init__(names, **kwargs)
        self.reach_by, self.start_again = reach_by, start_again

    def Run(self):  # noqa: N802 - the COM name
        held = [n for n in self.reach_by if self.specs[n].IsActive]
        self.reach = self.reach_by[held[0]] if held else 1.0
        on_purity = self.specs["A Purity"].IsActive
        super().Run()
        if not on_purity and not self.start_again and self.goals_run:
            self.CfsConverged = False


FLOW_HELD = {"Reflux Ratio": 0.975, "Distillate Rate": 1.0}


def _paired(**column):
    made = _setup(make=lambda names: _PairColumn(names, **column))
    col, lookup, case, door, events, out = made
    record = cs.run(door, door.session, lookup, case, PARAMS, purity=0.99, half="start")
    assert record["ok"] is True and col.purity == col.start_purity
    return made


def test_the_order_of_the_purity_pairs_is_the_briefs_with_goals_the_rule_knows():
    assert [p for p in tpl.SPEC_PAIRS if "purity" in p] == [
        ("purity", "reflux_ratio"),
        ("purity", "recovery"),
        ("purity", "distillate_rate"),
    ]
    names = {
        "reflux_ratio": "R",
        "distillate_rate": "D",
        "purity": "P",
        "recovery": "Q",
    }
    start = ("reflux_ratio", "distillate_rate")
    after = [("purity", "distillate_rate")]
    assert cs.next_pairs(("purity", "reflux_ratio"), start, names) == after
    assert cs.next_pairs(("reflux_ratio", "purity"), start, names) == after
    assert cs.next_pairs(("purity", "recovery"), start, names) == after
    assert cs.next_pairs(("purity", "distillate_rate"), start, names) == []
    assert cs.next_pairs(start, start, names) == []
    no_rate = {k: v for k, v in names.items() if k != "distillate_rate"}
    assert cs.next_pairs(("purity", "reflux_ratio"), start, no_rate) == []
    assert cs.next_pairs(("purity", "reflux_ratio"), ("reflux_ratio",), names) == []


def test_a_rules_call_takes_the_next_purity_pair_where_the_ramp_stops():
    column, lookup, case, door, events, out = _paired(reach_by=FLOW_HELD)
    record = _final(door, lookup, case, in_order=True)
    assert record["error"] is None and record["ok"] is True
    result = record["result"]
    first, second = result["pairs_tried"]
    assert first["pair"] == ["purity", "reflux_ratio"]
    assert len(first["ramp"]["halved"]) == 3 and first["ramp"]["left_converged"]
    assert first["start_set_back"] == {"took": True, "converged": True, "run": True}
    assert second["pair"] == ["purity", "distillate_rate"]
    assert second["ramp"] == result["ramp"] and result["ramp"]["reached"] == 0.99
    assert column.goals_run[-5:] == pytest.approx([0.9, *cs.ramp_goals(0.9, 0.99, 4)])
    assert column.purity == 0.99 and column.specs["Distillate Rate"].IsActive
    assert not column.specs["Reflux Ratio"].IsActive
    assert sorted(result["active_pair"]) == ["distillate_rate", "purity"]
    assert pass_column(result)[0] is True


def test_a_builders_call_keeps_the_pair_it_names_where_the_ramp_stops():
    column, lookup, case, door, events, out = _paired(reach_by=FLOW_HELD)
    record = _final(door, lookup, case)
    assert record["error"]["code"] == cs.RAMP_STOPPED
    [text] = record["error"]["problems"]
    assert "on the pair" not in text and "the step was halved 3 of 3 times" in text
    assert (
        "pairs_tried" not in record["result"] and "case_changed" not in record["error"]
    )
    assert sorted(record["result"]["active_pair"]) == ["purity", "reflux_ratio"]
    assert column.specs["Reflux Ratio"].IsActive


def test_where_every_pair_of_the_order_stops_the_call_stops_naming_each():
    reach = {"Reflux Ratio": 0.975, "Distillate Rate": 0.975}
    column, lookup, case, door, events, out = _paired(reach_by=reach)
    record = _final(door, lookup, case, in_order=True)
    error = record["error"]
    assert (error["class"], error["code"]) == ("stop", cs.RAMP_STOPPED)
    [text] = error["problems"]
    assert text.startswith("on the pair purity+reflux_ratio: the switch at")
    said = "; set back on the start pair and run: converged True; then on the pair"
    assert f"{said} purity+distillate_rate: the switch at" in text
    assert text.count("the step was halved 3 of 3 times") == 2
    tried = record["result"]["pairs_tried"]
    assert [t["pair"] for t in tried] == [
        ["purity", "reflux_ratio"],
        ["purity", "distillate_rate"],
    ]
    assert "start_set_back" not in tried[1] and "case_changed" not in error
    assert sorted(record["result"]["active_pair"]) == ["distillate_rate", "purity"]


def test_a_start_pair_that_does_not_converge_again_stops_with_the_case_changed():
    column, lookup, case, door, events, out = _paired(
        reach_by=FLOW_HELD, start_again=False
    )
    record = _final(door, lookup, case, in_order=True)
    error = record["error"]
    assert error["code"] == cs.RAMP_STOPPED and error["case_changed"] is True
    [tried] = record["result"]["pairs_tried"]
    assert tried["start_set_back"] == {"took": True, "converged": False, "run": True}
    assert "set back on the start pair and run: converged False" in error["problems"][0]
    assert not column.specs["A Purity"].IsActive and column.CfsConverged is False


def test_a_pair_whose_set_back_did_not_converge_still_lets_the_order_go_on():
    column, lookup, case, door, events, out = _paired(reach_by=FLOW_HELD, spoil=True)
    record = _final(door, lookup, case, in_order=True)
    assert record["error"] is None and record["ok"] is True
    first, second = record["result"]["pairs_tried"]
    assert first["ramp"]["left_converged"] is False and not first["ramp"]["halved"]
    assert first["start_set_back"] == {"took": True, "converged": True, "run": True}
    assert second["ramp"]["reached"] == 0.99 and column.purity == 0.99


def test_a_column_that_its_ramp_set_back_on_the_start_pair_is_not_run_again():
    column, lookup, case, door, events, out = _paired(
        reach_by=FLOW_HELD, step_limit=0.5
    )
    record = _final(door, lookup, case, in_order=True)
    assert record["error"]["code"] == cs.RAMP_STOPPED
    [text] = record["error"]["problems"]
    assert "it stood converged on the start pair after its own set back" in text
    first, second = record["result"]["pairs_tried"]
    assert first["start_set_back"] == {"took": True, "converged": True, "run": False}
    assert second["pair"] == ["purity", "distillate_rate"]
    assert record["result"]["runs"] == 4 and column.goals_run == [0.9, 0.9]
    assert sorted(record["result"]["active_pair"]) == [
        "distillate_rate",
        "reflux_ratio",
    ]


def test_the_order_takes_no_next_pair_that_the_time_left_does_not_hold(monkeypatch):
    column, lookup, case, door, events, out = _paired(reach_by=FLOW_HELD)
    asked = []
    real = cs._goes_on

    def goes_on(ramp):
        asked.append(True)
        return real(ramp)

    monkeypatch.setattr(cs, "_goes_on", goes_on)
    record = _final(
        door, lookup, case, in_order=True, time_left=lambda: 1.0 if asked else 1e6
    )
    error = record["error"]
    assert error["code"] == cs.RAMP_STOPPED and "case_changed" not in error
    assert "does not hold the next pair of the order" in error["problems"][0]
    ramp = record["result"]["ramp"]
    assert ramp["out_of_time"]["before"] == "the next pair of the order"
    assert sorted(record["result"]["active_pair"]) == ["purity", "reflux_ratio"]
    assert column.CfsConverged is True


def test_the_builders_instructions_say_a_rules_call_takes_the_next_pair():
    text = (Path(cs.__file__).parent / "instructions" / "builder.md").read_text(
        encoding="utf-8"
    )
    assert "`pairs_tried`" in text and "Your own call keeps the pair you name." in text


def _on_rate(column, lookup, case, door):
    on_rate = {**PARAMS, "final_pair": ["purity", "distillate_rate"]}
    record = cs.run(
        door,
        door.session,
        lookup,
        case,
        on_rate,
        purity=0.99,
        half="final",
        time_left=lambda: 1e6,
    )
    assert record["error"] is None and record["ok"] is True and column.purity == 0.99
    state = cs.column_state(lookup, case, purity=0.99)
    assert state["active_pair"] == ["purity", "distillate_rate"]
    assert state["final_pair_active"] is True and state["purity_goal_is_sheet"] is True
    return state


def test_a_final_half_from_another_purity_pair_at_the_sheets_purity_plans_its_ramp():
    column, lookup, case, door, events, out = _paired(reach_by=FLOW_HELD)
    before = _on_rate(column, lookup, case, door)
    record = _final(door, lookup, case, time_left=lambda: 1e6)
    ramp = record["result"]["ramp"]
    assert "skipped" not in ramp
    assert (ramp["from"], ramp["from_source"], ramp["goals"]) == (0.99, "goal", [])
    assert (ramp["failed_at"], ramp["set_back"], ramp["left_converged"]) == (
        0.99,
        True,
        True,
    )
    assert ramp["left_on"] == "the specifications active before the switch"
    after = cs.column_state(lookup, case, purity=0.99)
    assert after["converged"] is True and after["active"] == before["active"]
    assert after["active_pair"] == ["purity", "distillate_rate"]
    assert record["ok"] is False and record["error"]["code"] == cs.RAMP_STOPPED
    assert "case_changed" not in record["error"]


def test_a_final_half_from_another_purity_pair_whose_switch_converges_passes():
    reach = {"Reflux Ratio": 1.0, "Distillate Rate": 1.0}
    column, lookup, case, door, events, out = _paired(reach_by=reach)
    _on_rate(column, lookup, case, door)
    first = len(_lines(out))
    record = _final(door, lookup, case, time_left=lambda: 1e6)
    assert record["error"] is None and record["ok"] is True
    ramp = record["result"]["ramp"]
    assert "skipped" not in ramp and ramp["goals"] == [] and ramp["reached"] == 0.99
    assert record["result"]["active_pair"] == ["purity", "reflux_ratio"]
    assert record["result"]["runs"] == 1
    writes = _purity_writes(out, first)
    assert [w[:3] for w in writes] == [(0.99, "answer", "product.purity")]


OFF = 1e-5


class _OffPurity(_PuritySpec):
    @property
    def CurrentValue(self):  # noqa: N802 - the COM name
        return super().CurrentValue - OFF


@pytest.mark.parametrize("in_order", [False, True])
def test_a_failed_switch_from_another_purity_pair_keeps_the_column_passing(in_order):
    column, lookup, case, door, events, out = _paired(reach_by=FLOW_HELD)
    _on_rate(column, lookup, case, door)
    column.specs["A Purity"].__class__ = _OffPurity
    assert cs.read_purity(lookup, case)[0] == pytest.approx(0.99 - OFF, abs=1e-12)
    first = len(_lines(out))
    record = _final(door, lookup, case, in_order=in_order, time_left=lambda: 1e6)
    error = record["error"]
    assert error["code"] == cs.RAMP_STOPPED and "case_changed" not in error
    ramp = record["result"]["ramp"]
    assert (ramp["from"], ramp["from_source"], ramp["goals"]) == (0.99, "goal", [])
    assert ramp["read"] == pytest.approx(0.99 - OFF, abs=1e-12)
    assert (ramp["set_back"], ramp["left_converged"]) == (True, True)
    assert [w[:3] for w in _purity_writes(out, first)] == [
        (0.99, "answer", "product.purity")
    ]
    after = cs.column_state(lookup, case, purity=0.99)
    assert after["active_pair"] == ["purity", "distillate_rate"]
    assert (after["purity_goal"], after["purity_goal_is_sheet"]) == (0.99, True)
    assert pass_column(after)[0] is True
    [text] = error["problems"]
    assert "at the purity goal that stood (0.99) did not converge" in text
    assert "pairs_tried" not in record["result"]
    assert ("order_ended" in ramp, cs.ORDER_AT_SHEET in text) == (in_order, in_order)


class _Stubborn(_StepSpec):
    @property
    def IsActive(self):  # noqa: N802 - the COM name
        return self.__dict__["on"]

    @IsActive.setter
    def IsActive(self, value):  # noqa: N802 - the COM name
        on, held = bool(value), self.__dict__
        if (not on and held.get("on") and held.get("no_off")) or (
            on and held.get("was_off") and held.get("no_on_again")
        ):
            raise RuntimeError("a made-up E_FAIL: the switch is not taken")
        held["was_off"] = held.get("was_off") or not on
        held["on"] = on


def _stubborn(column, name, **how):
    spec = column.specs[name]
    spec.__dict__.update(on=spec.__dict__.pop("IsActive"), **how)
    spec.__class__ = _Stubborn


def test_a_later_switch_that_does_not_take_after_its_writes_says_the_case_changed():
    column, lookup, case, door, events, out = _paired(reach_by=FLOW_HELD)
    _stubborn(column, "Reflux Ratio", no_off=True)
    record = _final(door, lookup, case, in_order=True)
    error = record["error"]
    assert error["code"] == "final_pair_switch" and error["case_changed"] is True
    assert "Reflux Ratio" in error["problems"][0]
    first, then = record["result"]["pairs_tried"]
    assert first["start_set_back"] == {"took": True, "converged": True, "run": True}
    assert then == {"pair": ["purity", "distillate_rate"]}
    on = {n for n, s in column.specs.items() if s.IsActive}
    assert {"A Purity", "Reflux Ratio", "Distillate Rate"} <= on


class _GoalSpec(_PuritySpec):
    @property
    def GoalValue(self):  # noqa: N802 - the COM name
        return self.__dict__.get("goal")

    @GoalValue.setter
    def GoalValue(self, value):  # noqa: N802 - the COM name
        held, takes = self.__dict__.get("goal"), self.__dict__.get("takes")
        if value is not None and takes is not None and not takes(held, value):
            raise RuntimeError("a made-up E_FAIL: the goal is not taken")
        self.__dict__["goal"] = value


def _goal_rule(column, takes):
    spec = column.specs["A Purity"]
    spec.__dict__.update(goal=spec.__dict__.pop("GoalValue"), takes=takes)
    spec.__class__ = _GoalSpec


def _by_clock(column, monkeypatch):
    asked = []

    def time_left():
        asked.append(True)
        return 0.0 if len(asked) == 1 else 1e6

    return {"time_left": time_left}


def _by_refusal(column, monkeypatch):
    monkeypatch.setattr(cs, "ramp_goals", lambda a, b, n: [0.95, 1.5, 0.97, 0.99][:n])
    return {}


def _by_failed_write(column, monkeypatch):
    bad = cs.ramp_goals(0.9, 0.99, 4)[0]
    _goal_rule(column, lambda held, value: not math.isclose(value, bad))
    return {}


def _by_failed_set_back(column, monkeypatch):
    _goal_rule(
        column,
        lambda held, value: not column.goals_run or held is None or value >= held,
    )
    return {}


@pytest.mark.parametrize(
    ("stop", "make"),
    [
        ("out_of_time", _by_clock),
        ("write_refused", _by_refusal),
        ("write_failed", _by_failed_write),
        ("set_back_failed", _by_failed_set_back),
    ],
)
def test_a_rules_call_takes_no_next_pair_after_a_stop_that_ends_the_order(
    monkeypatch, stop, make
):
    column, lookup, case, door, events, out = _paired(reach_by=FLOW_HELD)
    kwargs = make(column, monkeypatch)
    record = _final(door, lookup, case, in_order=True, **kwargs)
    assert record["error"]["code"] == cs.RAMP_STOPPED
    assert record["result"]["ramp"][stop]
    assert "pairs_tried" not in record["result"]
    assert sorted(record["result"]["active_pair"]) == ["purity", "reflux_ratio"]
    assert column.specs["Reflux Ratio"].IsActive
    assert not column.specs["Distillate Rate"].IsActive


def test_a_set_back_on_the_start_pair_that_does_not_take_stops_with_the_case_changed():
    column, lookup, case, door, events, out = _paired(reach_by=FLOW_HELD)
    _stubborn(column, "Distillate Rate", no_on_again=True)
    record = _final(door, lookup, case, in_order=True)
    error = record["error"]
    assert error["code"] == cs.RAMP_STOPPED and error["case_changed"] is True
    [tried] = record["result"]["pairs_tried"]
    assert tried["start_set_back"]["took"] is False
    assert "Distillate Rate" in tried["start_set_back"]["why"]
    assert "the set back on the start pair did not take" in error["problems"][0]


def test_a_stop_by_the_clock_after_a_halving_says_the_column_was_set_back():
    column, lookup, case, door, events, out = _ramped(reach=0.975)
    g = cs.ramp_goals(0.9, 0.99, 4)

    def time_left():
        return 1.0 if column.goals_run[3:] == [g[2], g[1]] else 1e6

    record = _final(door, lookup, case, time_left=time_left)
    error = record["error"]
    assert error["code"] == cs.RAMP_STOPPED and "case_changed" not in error
    ramp = record["result"]["ramp"]
    assert ramp["halved"] == [{"failed_at": g[2], "step": 0.5}]
    assert (
        ramp["out_of_time"]["before"] == "step 2.5 of 4 with the set back it may need"
    )
    assert (ramp["left_on"], ramp["set_back"], ramp["left_converged"]) == (
        g[1],
        True,
        True,
    )
