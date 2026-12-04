"""Stand-in tests of ``spec_loop.column_step`` (stream B-S1, task 8): the column step on a
recording column (the stage tests' stand-in, with goals, errors and a run). Every number
is made up. No HYSYS, no model call."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path
from types import SimpleNamespace

import pytest

from sketch2sim.optim.hysys.com_facts import load_registry
from sketch2sim.optim.spec_loop import column_step as cs
from sketch2sim.optim.spec_loop.case import CaseObjects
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


def _setup(names=NAMES):
    column = _StepColumn(names)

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


def test_the_step_runs_the_start_pair_then_the_final_pair():
    column, lookup, case, door, events, out = _setup()
    record = cs.run(  # the builder's call c-1 gave the parameters (26.5, item 6 (a))
        door,
        door.session,
        lookup,
        case,
        PARAMS,
        purity=0.99,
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
    record = cs.run(door, door.session, lookup, case, params, purity=0.99)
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
    record = cs.run(door, door.session, lookup, case, final, purity=0.99, half="final")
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
    record = cs.run(door, door.session, lookup, case, PARAMS, purity=0.99, half="final")
    assert record["ok"] is False and record["error"] is not None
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
