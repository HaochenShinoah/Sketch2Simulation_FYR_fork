"""Stand-in tests of ``spec_loop.column_step`` (stream B-S1, task 8): the column step on a
recording column (the stage tests' stand-in, with goals, errors and a run). Every number
is made up. No HYSYS, no model call."""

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
    """It converges when exactly three specifications are active (a partial condenser:
    the pair and the condenser temperature)."""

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
    """The purity specification of :class:`_RampColumn`: its current value is the purity
    of the column's last converged state (``CurrentValue``; it raises before any)."""

    def __init__(self, name, column):
        super().__init__(name, active=True)
        self.column = column

    @property
    def CurrentValue(self):  # noqa: N802 - the COM name
        if self.column.purity is None:
            raise RuntimeError("a made-up E_FAIL: the column has not solved")
        return self.column.purity


class _RampColumn(_StepColumn):
    """A column whose purity moves only by small steps (every number made up). On its
    start pair it converges with the purity ``start_purity``. With the purity
    specification active it converges where the goal lies at or below ``reach`` and its
    impurity (one minus the purity) is within a factor ``step_limit`` of the last
    converged state's, which then takes the goal; ``goals_run`` lists the purity goal of
    each such run. With ``spoil`` a run on the purity that does not converge loses the
    last converged state (its purity reads none), so no later run converges."""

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
    """How many times the impurity grows or shrinks from purity ``a`` to ``b``."""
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
    """The product stream's fraction of the component as the stand-in gives it: the
    sheet's purity. The stand-in's purity specification reads none, and the ramp starts
    from this fraction (amendment 85, 85.3, (r2)), so the switch takes the sheet's goal
    and the ramp makes no step."""
    return 0.99


def test_the_step_runs_the_start_pair_then_the_final_pair():
    column, lookup, case, door, events, out = _setup()
    record = cs.run(  # the builder's call c-1 gave the parameters (26.5, item 6 (a))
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


# -- the review of the column step ------------------------------------------------------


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
    """The general option (the reflux ratio floats): the step switches to it after the
    start pair and keeps the distillate rate's start goal."""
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


# -- task 9: the column part's reads and the origins of the step's writes -------------------


def test_the_column_state_names_the_active_pair():
    column, lookup, case, door, events, out = _setup()
    record = cs.run(  # the builder's call c-1 gave the parameters (26.5, item 6 (a))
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
    ) in column.specs.items():  # a partial condenser without its temperature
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
    """A purity specification whose goal's read raises (made up: as ``GoalValue.get``
    does while the specification is empty or the column unsolved)."""

    @property
    def GoalValue(self):  # noqa: N802 - the COM name
        raise RuntimeError("a made-up E_FAIL on the goal's read")

    @GoalValue.setter
    def GoalValue(self, value):  # noqa: N802 - the COM name
        self.__dict__["goal"] = value


class _UnreadConvergence(_RampColumn):
    """The ramp's column whose convergence read raises (made up), its other reads
    standing."""

    @property
    def CfsConverged(self):  # noqa: N802 - the COM name
        raise RuntimeError("a made-up E_FAIL on the convergence read")

    @CfsConverged.setter
    def CfsConverged(self, value):  # noqa: N802 - the COM name
        self.__dict__["converged"] = value


def test_a_read_that_fails_inside_the_column_state_is_unknown_and_the_rest_stands():
    """114.2, item 3 (a test gap): a read that fails inside ``column_state``, where the
    column itself is reached (the test above has the column unreachable). On the final
    pair, a purity goal whose read raises reads as unknown (None), and so does whether
    it is the sheet's, never as a goal that differs from it; a convergence read that
    raises reads as unknown (None) with its error under ``read_errors``; the active pair
    is named in both."""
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
    """The condenser temperature keeps its answer's origin; a start goal its rule's ref."""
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
    """A partial condenser's temperature that the fill gave as the model's own estimate
    (origin ``llm``, its ref the fill's call id) is written under the fill's call
    (``condenser_call``) when the rule calls the step: the door takes an llm value only
    under its own model call (amendment 26, 26.5, item 6 (a)). The step's other goals
    stay the rule's, with no call id."""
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
    """The door's rule that makes ``condenser_call`` needed: an llm value written under
    no model call is refused, and the step stops before its run."""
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


# -- review T9-r, finding 1: the builder's flat form ----------------------------------------

FLAT = {
    "start_pair": "reflux_ratio+distillate_rate",
    "final_pair": "purity+reflux_ratio",
    "start_goal_reflux_ratio": 2.0,
    "start_goal_distillate_rate": 100.0,
    "condenser_temperature_C": 40.0,
    "iteration_cap": 1000.0,
}


def test_the_flat_form_gives_the_steps_own_parameters():
    """A free round's params hold scalars only (free_rounds.ANSWER_SCHEMA): the pairs as
    two roles joined by "+", one start_goal_<role> per role, a whole cap written 1000.0."""
    column, lookup, case, door, events, out = _setup()
    params, problems = cs.from_flat(FLAT)
    assert problems == [] and params == PARAMS
    assert isinstance(params["iteration_cap"], int)
    kw = {"case": case, "registry": door.registry, "defaults": door.defaults}
    assert cs.check_params(params, purity=0.99, **kw) == []
    # the step's own form is kept as it is (the rule's calls)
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
        "start_pair": "reflux_ratio, distillate_rate",  # not joined by "+"
        "iteration_cap": 1000.5,  # no whole number
        "start_goal_boil_up": 3.0,  # no role of the start pair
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
    """The prompt's ``step_params`` show the column's name under ``column``
    (:func:`flat_help`). A builder that gives it back names this step's column: in the
    rerun of NG1 (a), round 3's first try did so and was refused as an unknown parameter
    (amendment 51, 51.9, item 2). It passes now; any other column is refused by name."""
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
    # a total condenser without a recovery specification: neither is shown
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


# -- task 11: the step in two halves (STRUCTURE.md 6.1, parts 3 and 7; section 8) ----------


def _lines(out):
    return [
        json.loads(x)
        for x in (out / "write_log.jsonl").read_text(encoding="utf-8").splitlines()
    ]


def test_the_start_half_runs_the_start_pair_and_does_not_switch():
    """Part ``column_start`` of the long order: the step on its start pair only, one run,
    no switch to the final pair (the purity is not written)."""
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
    assert "not_written" not in result  # the start half writes what it is given


def test_the_final_half_switches_to_the_final_pair_and_runs_once():
    """Part ``column_final``: on the column that part ``column_start`` left, the call's
    cap (solver free), the switch to the final pair with the sheet's purity, one run. No
    reset, no start goal written again."""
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
    assert goals == [("GoalValue", f"{case.column}/A Purity")]  # no start goal again
    # request 13, item (3) (amendment 80, 80.3, item 2): the result names the values
    # of the call that this half did not write
    assert result["not_written"] == {
        "names": ["start_pair", "start_goals", "condenser_temperature_C"],
        "why": cs.FINAL_HALF_WRITES,
    }
    # the ramp (amendment 80, 80.3, item 3; 85.3, (r2)): this column gives no purity to
    # read, so the ramp starts from the product stream's fraction, here the sheet's
    # purity already: the switch takes it in one run, with no step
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
    """Request 13, item (3): where the final half stops (here its run raises a made-up
    COM error), its result still names the values of the call that it did not
    write; a call that gives none of them names nothing; the builder's instructions
    name the key."""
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
    assert record["error"]["class"] != "stop"  # the run's error, not the ramp's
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


# -- the ramp of the purity goal (amendment 80, 80.3, item 3) ------------------------------

STOPPED_NAMES = ["start_pair", "start_goals", "condenser_temperature_C"]


def _ramped(**column):
    """The ramp's column (:class:`_RampColumn`) as part ``column_start`` leaves it: on
    its start pair, converged, at the purity ``start_purity``."""
    made = _setup(make=lambda names: _RampColumn(names, **column))
    col, lookup, case, door, events, out = made
    record = cs.run(door, door.session, lookup, case, PARAMS, purity=0.99, half="start")
    assert record["ok"] is True and col.purity == col.start_purity
    return made


def _purity_writes(out, first=0):
    """The purity goals written after the write log's line ``first``: (value, source,
    ref, by, call id) of each."""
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
    """From the purity read to the sheet's, each step shrinks (or grows) the impurity
    by the same factor, and the last goal is the sheet's exactly; where an impurity is
    0 or 1 the steps are even in the purity."""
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
    """80.3, item 3: the number of steps comes from a row of ``defaults.csv``; it sets
    the run, so the fill's prompt does not show it (``RUN_ROWS``). A value that is not a
    whole number of at least 1, or no row, is refused."""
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
    """Part ``column_final`` on a column that moves its purity only by small steps: the
    switch at the purity that the converged column reads (it does not move the column),
    then the steps to the sheet's purity, each one write and one run from the last
    converged state; only the last goal is the sheet's, under the sheet's reference. The
    result's ``ramp`` says how far it got, and the column's pass test holds."""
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
    """Where a step does not converge (here the column reaches no purity above 0.975)
    and no halving is left (the row ``COLUMN-PURITY-HALVINGS`` at 0 here), the half
    writes the last converged goal back, runs once more and stops as
    ``purity_ramp_stopped``, its words saying how far it got: the column stands
    converged on the final pair short of the sheet's purity, so its pass test fails."""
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
    # the set back converged, so the case is sound and no reset follows (85.3, (r1))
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
    """With the row at 1 the switch at the purity read is followed by one step, to the
    sheet's purity; where that step does not converge, the column is set back on the
    purity read (no halving left: the row ``COLUMN-PURITY-HALVINGS`` at 0 here)."""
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
    """Where the switch itself does not converge at the purity read (here no purity
    converges), the half writes back the specifications active before the switch, runs
    once more and stops by name: the column stands converged on its start pair."""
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
    assert "case_changed" not in record["error"]  # set back converged (85.3, (r1))


def test_a_set_back_run_that_does_not_converge_is_said_in_the_result():
    """Where the step that did not converge spoiled the column (made up: no later run
    converges), the set back is written and run once more as always, and the result
    says that the column is left unconverged there (``left_converged``)."""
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
    # amendment 85, 85.3, (r1): the stop says that the case changed, so the free round
    # resets it to the part's checkpoint before another call, and no call of the final
    # half finds the column unconverged
    assert record["error"]["case_changed"] is True


def test_a_set_back_that_does_not_take_runs_no_more_and_says_so():
    """Where the write of the set back fails (made up: the purity specification takes
    no lower goal), no run follows: the half stops by name, its words say that the set
    back did not take, and the result says what the failed step left."""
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
    assert record["error"]["case_changed"] is True  # 85.3, (r1)


def test_a_step_that_the_door_refuses_is_not_written_and_stops_the_ramp(monkeypatch):
    """A step whose goal the door refuses (made up: a goal outside the slot's range) is
    neither written nor run, and needs no set back: the half stops by name, its words
    naming the refusal, the column converged on the last step that converged."""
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
    """Amendment 82, 82.4, item 8: where the start half of a call of ``both`` does not
    converge (made up: a column that converges on no pair), the final half does not run,
    and the result says so."""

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
    """The review of 82.4, (p4) to (p7), should-fix 3 and note 8: where the start half of
    a call of ``both`` stops by name (made up: no condenser temperature for a partial
    condenser) or fails (a made-up COM error of the run), the final half does not run,
    and the result and the step's log line say so; a stop of the final half alone, or
    of a call that ran its final half, carries no such word."""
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
    """Amendment 82, 82.4, (p6): the step's log line names the half that ran and,
    for the final half, the values of the call that it did not write."""
    column, lookup, case, door, events, out = _ramped()
    seen = []
    _final(door, lookup, case, log=lambda e, r: seen.append((e, r)))
    [line] = [r for e, r in seen if e == "column_step"]
    assert line["half"] == "final" and line["not_written"] == STOPPED_NAMES
    assert line["ok"] is True


def test_the_ramp_stops_before_a_step_that_the_time_left_does_not_hold():
    """Each step, with the set back that it may need, must hold within the time left
    before the deadline (the stage counts the switch alone); where it does not, the half
    stops by name before the step's write, the column converged on the switch."""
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
    assert "case_changed" not in record["error"]  # converged on the switch (85.3, (r1))


def test_the_ramps_clock_counts_the_doors_own_deadline_while_it_is_raised():
    """The review of 87.3, must-fix 1: while the stage raises the door's release
    deadline (a Recycle iterates: ``stage.LoopDeadline`` keeps the door's own in
    ``own_release_deadline_s``), each ramp step's clock check counts the door's own
    deadline and ``RUN_S``, as the round's clock checks do: a ramp whose time left holds
    each step at those deadlines runs to the sheet's purity, though no step would hold
    at the raised one."""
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
    """A call of the builder (half ``both``, the step in one call): the start pair,
    then the switch and the ramp; every write of the ramp names the builder's call, and
    only the last goal is the sheet's."""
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
    """Amendment 85, 85.3, (r1): a call of the final half on a column that has not
    converged (made up: as if a Recycle's close had moved its feed) is refused by its
    true name before any write or run, the case as it was, and the call is told to run
    both halves; it no longer jumps to the sheet's purity in one run."""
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
    """Amendment 85, 85.3, (r1): one sentence each in the step's help and in
    ``builder.md`` names the refusal and says to call both halves, and that a stop
    whose set back does not converge resets the case to the part's checkpoint."""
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
    """Amendment 85, 85.3, (r2): a purity read outside (0, 1] is no start, so the ramp
    starts from the product stream's fraction of the component; where that is not known
    either, the half stops by its true name. The ramp is never skipped silently."""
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
    """Amendment 85, 85.3, (r2): the ramp starts from the purity specification's read
    where the product stream's fraction of the component agrees with it within the pass
    test's tolerance, or is not known; else from the stream's fraction. Both reads, and
    why one is not known, stand in the ramp's record; the switch's reference names the
    start, and the half ramps from it."""
    column, lookup, case, door, events, out = _ramped()  # the read: 0.9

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
    """Amendment 85, 85.3, (r3): a call of the final half on a column that already
    holds the final pair with the sheet's purity as its goal, within the pass test's
    tolerance, makes no step of the ramp: its record says so, the sheet's goal is
    written once and run once."""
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
    """The review of (r1) to (r5), note 13: where neither the purity specification's
    read nor the product stream's fraction is known (made up: the read raises, and no
    reader of the stream is given), the final half stops as ``purity_ramp_no_start``
    before any write or run, since its ramp is planned before its writes: the case is
    as it was, and the stop says no ``case_changed``."""
    column, lookup, case, door, events, out = _ramped()
    column.purity = None  # the read raises, as on a column that has not solved
    first, runs = len(_lines(out)), column.runs
    record = _final(door, lookup, case)
    assert record["ok"] is False
    error = record["error"]
    assert (error["class"], error["code"]) == ("stop", cs.RAMP_NO_START)
    assert "case_changed" not in error
    assert len(_lines(out)) == first and column.runs == runs
    assert record["write_seq"] is None and column.goals_run == []


class _DroppedPurity(_PuritySpec):
    """A purity specification whose goal, from the put of ``dropped`` on, reads empty
    after every put (made up: the column drops the goal, so the door reads back none
    and the write fails), the set back's included."""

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
    """The review of (r1) to (r5), should-fix 3: where a step's write fails (made up:
    from the second step's goal on, the column drops every purity goal) and the set
    back on the last converged goal fails too, a goal may stand written and unrun, so
    the stop says ``case_changed`` (the free round resets the case to the part's
    checkpoint, amendment 85, 85.3, (r1)), though the last run converged."""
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
    """Amendment 82, 82.4, (p5): the help of the final half and the builder's
    instructions say that the final pair's other specification keeps the goal that
    the start half gave it, and where the ramp shows the purity read at the
    converged start and the goals written."""
    from sketch2sim.optim.spec_loop import stage

    text = (Path(cs.__file__).parent / "instructions" / "builder.md").read_text(
        encoding="utf-8"
    )
    said = "the final pair's other specification keeps the goal that the start half"
    assert said in text and said in stage.HALF_HELP["final"]
    assert "(from)" in stage.HALF_HELP["final"]
    assert "(goals)" in stage.HALF_HELP["final"]


def test_the_builders_instructions_say_reaction_closed_ends_on_a_reaction_call():
    """Amendment 82, 82.4, (p7): one clause of the builder's instructions says that
    part ``reaction_closed`` passes on a call of step ``reaction``, so that call comes
    last; it also reads the column and the Recycles (the review of (p4) to (p7), note
    6)."""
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


# -- the halved step (amendment 89, 89.3, item 3) ----------------------------------


def _no_halving(door):
    """The row ``COLUMN-PURITY-HALVINGS`` at 0: a step that does not converge stops the
    ramp at once, as before the halved step."""
    row = door.defaults[tpl.PURITY_HALVINGS]
    door.defaults[tpl.PURITY_HALVINGS] = replace(row, value=0.0)


def _between(a, b, t):
    """The purity at the share ``t`` of the way from ``a`` to ``b`` in the ramp's
    measure (the logarithm of the impurity)."""
    to_x, to_p = cs.ramp_measure(a, b)
    return to_p(to_x(a) + t * (to_x(b) - to_x(a)))


def test_the_halvings_are_a_row_of_the_defaults_that_the_fill_does_not_see():
    """89.3, item 3: how many times the ramp may halve its step comes from a row of
    ``defaults.csv`` (an operational limit until the bench's need is measured); it sets
    the run, so the fill's prompt does not show it (``RUN_ROWS``). A value that is not a
    whole number of at least 0, or no row, is refused."""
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
    # halfway in it is the geometric mean of the impurities
    assert _between(0.9, 0.99, 0.5) == pytest.approx(1.0 - math.sqrt(0.1 * 0.01))
    # an impurity outside (0, 1): the purity itself
    to_x, to_p = cs.ramp_measure(0.0, 1.0)
    assert (to_x(0.25), to_p(0.75)) == (0.25, 0.75)


def test_a_halved_step_that_converges_lets_the_ramp_go_on_to_the_sheets_purity():
    """89.3, item 3: with one planned step (the row ``COLUMN-PURITY-STEPS`` at 1) the
    step from the purity read to the sheet's does not converge on a column that moves
    its impurity by at most a factor 2 a run; the column is set back and the step tried
    again at half its size, which does not converge either, then at a quarter, which
    does; the ramp goes on in quarters to the sheet's purity, the last on the sheet's
    goal under the sheet's reference, and the call passes. ``halved`` lists the two
    halvings, ``done`` the four steps that converged."""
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
    """The ramp's column that moves its purity by at most ``move`` a run (made up), in
    the purity itself, for a ramp on the linear measure; otherwise as its parent."""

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
    """114.2, item 3 (a test gap), and 89.3, item 3, on the ramp's other measure: where
    the purity read before the switch has no impurity (made up: 1.0), the ramp's measure
    is the purity itself (``ramp_measure``), so a halved step is half the step in the
    purity. With one planned step from 1.0 to the sheet's 0.99, on a column that moves
    its purity by at most 0.004 a run (made up), the step and its half do not converge,
    the quarter does, and the ramp goes on in quarters of the purity to the sheet's
    goal; ``halved`` lists the two halvings."""
    made = _setup(make=lambda names: _LinearColumn(names, move=0.004, start_purity=1.0))
    column, lookup, case, door, events, out = made
    start = cs.run(door, door.session, lookup, case, PARAMS, purity=0.99, half="start")
    assert start["ok"] is True and column.purity == 1.0
    assert cs.ramp_measure(1.0, 0.99)[0](0.995) == 0.995  # the purity itself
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
    """89.3, item 3: where the column reaches no purity above 0.975 (made up), the ramp
    halves its step three times (the row's default), each after the column is set back
    on the last converged goal and run; it stops as ``purity_ramp_stopped`` only where a
    step of the last halved size does not converge, set back on the last converged
    goal, its words naming the halvings and how far it got."""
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


# -- the purity pairs in the brief's order (amendment 89, 89.3, item 4) --------------


class _PairColumn(_RampColumn):
    """:class:`_RampColumn` whose reach (the highest purity at which a run converges)
    depends on the specification held beside the purity: ``reach_by`` maps that
    specification's name to its reach (every number made up). With ``start_again``
    False the start pair no longer converges once a run has held the purity."""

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
"""Made up: with the reflux ratio held the column reaches no purity above 0.975, with
the distillate rate held it reaches the sheet's."""


def _paired(**column):
    """The column of :class:`_PairColumn` as part ``column_start`` leaves it: on its
    start pair, converged."""
    made = _setup(make=lambda names: _PairColumn(names, **column))
    col, lookup, case, door, events, out = made
    record = cs.run(door, door.session, lookup, case, PARAMS, purity=0.99, half="start")
    assert record["ok"] is True and col.purity == col.start_purity
    return made


def test_the_order_of_the_purity_pairs_is_the_briefs_with_goals_the_rule_knows():
    """89.3, item 4: after a purity pair, the later purity pairs of
    ``templates.SPEC_PAIRS`` whose goal beside the purity the start pair holds and
    whose specifications the column has; purity with recovery is left out (its goal is
    not the start pair's)."""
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
    """89.3, item 4: where the ramp on purity with the reflux ratio stops short of the
    sheet's purity after its halvings, a rule's call (``in_order``) sets the column
    back on its start pair, runs it, and takes the next purity pair of the brief's
    order, purity with the distillate rate; its ramp, from the purity read on the
    start pair, reaches the sheet's purity, the call passes, and the result names each
    pair tried and how far its ramp got."""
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
    """89.3, item 4: a call without ``in_order`` (the builder's) stops as before where
    its ramp stops: the column stays on the pair it names, and its result and words
    name no other pair."""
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
    """89.3, item 4: where the ramp stops on purity with the distillate rate as well
    (made up: the column reaches no purity above 0.975 on either pair), the call stops
    by the true name after the last pair, its words naming each pair, how far its ramp
    got and the set back on the start pair between them; the column stands converged
    on the last pair, so no reset follows."""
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
    """89.3, item 4: where the column does not converge back on its start pair (made
    up: once a run has held the purity, the start pair no longer converges), the call
    stops there by name and takes no next pair; the stop says ``case_changed``, so
    that the free round resets the case to the part's checkpoint (85.3, (r1))."""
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
    """89.3, item 4: where the step that did not converge spoiled the column on purity
    with the reflux ratio (made up: its set back does not converge either), the call
    does not stop there: the set back on the start pair decides, converges, and purity
    with the distillate rate reaches the sheet's purity."""
    column, lookup, case, door, events, out = _paired(reach_by=FLOW_HELD, spoil=True)
    record = _final(door, lookup, case, in_order=True)
    assert record["error"] is None and record["ok"] is True
    first, second = record["result"]["pairs_tried"]
    assert first["ramp"]["left_converged"] is False and not first["ramp"]["halved"]
    assert first["start_set_back"] == {"took": True, "converged": True, "run": True}
    assert second["ramp"]["reached"] == 0.99 and column.purity == 0.99


def test_a_column_that_its_ramp_set_back_on_the_start_pair_is_not_run_again():
    """89.3, item 4: where the switch itself did not converge (made up: no purity
    converges on either pair), the ramp's own set back leaves the column converged on
    its start pair, so the order writes and runs nothing more before the next pair's
    switch; the call stops after the last pair, each pair's switch run and set back
    run counted (four runs)."""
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
    """89.3, item 4: the set back on the start pair and the next pair's switch, each a
    write and a run, are made only where the time left holds them (made up: the clock
    runs short once the first pair's ramp has stopped); else the call stops on the
    first pair, the column converged there, its words saying what the time did not
    hold."""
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


# -- the ramp's skip on the call's own final pair only (amendment 99, 99.3, item 1) ----


def _on_rate(column, lookup, case, door):
    """The column of :func:`_paired` moved by a call of the final half to purity with
    the distillate rate, whose ramp reaches the sheet's purity: converged there, with
    the sheet's purity as its goal. Returns its state."""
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
    """Amendment 99, 99.3, item 1: the ramp is skipped only where the column's active
    pair is the call's own final pair. On a column that stands converged on purity with
    the distillate rate at the sheet's purity, a call of the final half on purity with
    the reflux ratio plans its ramp, from that goal (the review's must-fix 1); its
    switch does not converge
    (made up: with the reflux ratio held the column reaches no purity above 0.975), so
    it is set back on the specifications active before it and the column converges
    there again; the call stops by the ramp's true name, the case not changed."""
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
    """Amendment 99, 99.3, item 1: where the switch from another purity pair at the
    sheet's purity converges (made up: with either specification held the column
    reaches the sheet's purity), the planned ramp has no step left, and the call passes
    on its own final pair at the sheet's purity with one run and one write of the
    purity goal."""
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


# -- the review of 88.3/89.3/96.4/99.3, item 1 (b-s1-r15 at 82b7c546) ----------------


OFF = 1e-5
"""Made up: how far the purity read lies below its goal, within HYSYS's tolerance of a
specification and outside the pass test's."""


class _OffPurity(_PuritySpec):
    """The purity specification of :class:`_PairColumn` whose read lies :data:`OFF`
    below the column's purity."""

    @property
    def CurrentValue(self):  # noqa: N802 - the COM name
        return super().CurrentValue - OFF


@pytest.mark.parametrize("in_order", [False, True])
def test_a_failed_switch_from_another_purity_pair_keeps_the_column_passing(in_order):
    """The review of 99.3, item 1, must-fix 1 and should-fix 3: on a column that stands
    converged on purity with the distillate rate at the sheet's purity, whose purity
    read lies off its goal by more than the pass test's tolerance (made up), a call of
    the final half on purity with the reflux ratio switches at the goal that stood, not
    at the read; its switch does not converge, the set back puts the specifications
    that stood back on, and the column's own test holds there again. A rule's call
    (``in_order``) ends there too and takes no next pair, so nothing moves the passing
    column to the start pair. Either stops by the ramp's true name, the case not
    changed."""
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
    """A specification whose switch HYSYS does not take (made up: the write raises):
    with ``no_off`` it is not turned off, with ``no_on_again`` not turned on again once
    it was turned off."""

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
    """The review of 89.3, item 4, should-fix 1: where the switch to the order's next
    pair does not take (made up: the reflux ratio's specification is not turned off)
    after its other writes went in (the purity's specification on, its goal written and
    not run), the call stops by name and says ``case_changed``, so that the free round
    resets the case to the part's checkpoint before another call."""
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
    """The purity specification of :class:`_PairColumn` whose goal write raises where
    its ``takes(held, value)`` (made up) says no."""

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
        # made up: short at the ramp's first step only, so that the order's own count
        # of the time would hold its next pair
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
    # made up: once the column has run on the purity, it takes no lower goal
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
    """89.3, item 4; the review's should-fix 2: where the clock, the door's refusal or
    a failed write of a step's goal, or a set back that did not take stopped the ramp
    on purity with the reflux ratio (each made up), a rule's call (``in_order``) does
    not go on: one pair tried, no set back on the start pair, the column still on that
    pair."""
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
    """89.3, item 4; the review's should-fix 2: where the set back on the start pair
    does not take (made up: the distillate rate's specification is not turned on again
    once it was turned off), the call stops there, takes no next pair, and says
    ``case_changed``."""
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
    """89.3, item 3; the review's nit 4: where the clock stops the ramp after the set
    back of a halving (written, run and converged; made up: the clock runs short once
    the step has halved), ``set_back`` says that the column was set back."""
    column, lookup, case, door, events, out = _ramped(reach=0.975)
    g = cs.ramp_goals(0.9, 0.99, 4)

    def time_left():
        # made up: short once the step to g[2] failed and its set back to g[1] ran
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
