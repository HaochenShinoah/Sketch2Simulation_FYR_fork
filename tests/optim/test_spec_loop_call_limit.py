"""The call limit of one run of stage ``loop`` (amendment 29, 29.3; capped by amendment
31, 31.5): the calls made before the first round plus ``CALLS_PER_PART`` (a row of
``defaults.csv``) times the parts of the run's order, one pool for the run, never above
40 until Haochen's word (``RULES.md``, section 9). ``loop_result.json`` gives the limit
and its terms. A made-up case; no HYSYS, no model call."""

from __future__ import annotations

import json
from dataclasses import replace

import pytest

from sketch2sim.optim.spec_loop import __main__ as command
from sketch2sim.optim.spec_loop import free_rounds as fr
from sketch2sim.optim.spec_loop import stage
from sketch2sim.optim.spec_loop import templates as tpl
from sketch2sim.optim.spec_loop import values_agent as va

from .standin_fork_build import no_real_hysys  # noqa: F401 - the autouse guard
from .test_spec_loop_general_case import CONDENSER_GOAL_C, neutral_chain
from .test_spec_loop_web_step import (
    CONDENSER,
    ESTIMATE,
    SLOT,
    Harness,
    _events,
    _web_run,
)

ROW = "CALLS_PER_PART"
REFUSED = "a whole number of at least 1"


# -- the form and its cap --------------------------------------------------------------


def test_the_form_is_the_calls_before_the_first_round_and_calls_per_part_per_part():
    """29.3, item 1: the calls made before the first round plus ``CALLS_PER_PART``
    times the parts of the run's order; B-S1's note gives 41 for the order that has run
    (2 + 13 x 3), 54 for a short order with a bed, 119 for a long order with a bed and
    two Recycles."""
    assert fr.call_limit(2, 3, 13, cap=1000)["form"] == 41
    assert fr.call_limit(2, 4, 13, cap=1000)["form"] == 54
    assert fr.call_limit(2, 9, 13, cap=1000)["form"] == 119
    for parts in range(1, 12):
        assert fr.call_limit(2, parts, 13, cap=1000)["limit"] == 2 + 13 * parts


def test_the_limit_is_never_above_40_until_haochens_word():
    """31.5, item 2: the form capped at 40 (``CALL_LIMIT``, ``RULES.md``, section 9);
    below the cap the form is the limit. The terms go with it."""
    assert fr.CALL_LIMIT == 40
    assert fr.call_limit(2, 3, 13) == {
        "limit": 40,
        "form": 41,
        "fill_calls": 2,
        "parts": 3,
        "calls_per_part": 13,
        "cap": 40,
    }
    assert fr.call_limit(2, 9, 13)["limit"] == 40
    assert fr.call_limit(0, 2, 13)["limit"] == 26
    assert all(
        fr.call_limit(calls, parts, 13)["limit"] <= 40
        for calls in range(5)
        for parts in range(1, 12)
    )


# -- the row of defaults.csv -----------------------------------------------------------


def test_defaults_csv_holds_calls_per_part_13_with_its_source():
    """29.3, item 2: the new row, working value 13, whose source says in words that it
    is a working value of the sprint that rule 24 replaces once a run is measured."""
    row = tpl.load_defaults()[ROW]
    assert (row.label, row.value, row.rule) == ("DEFAULT", 13.0, "value")
    assert "working value" in row.source and "rule 24" in row.source
    assert tpl.calls_per_part(tpl.load_defaults()) == 13


@pytest.mark.parametrize("value", [0.0, -1.0, 2.5, None])
def test_a_calls_per_part_that_is_not_a_whole_number_of_at_least_1_is_refused(value):
    rows = dict(tpl.load_defaults())
    rows[ROW] = replace(rows[ROW], value=value)
    with pytest.raises(ValueError, match=REFUSED):
        tpl.calls_per_part(rows)


def test_a_defaults_csv_without_calls_per_part_is_refused():
    rows = dict(tpl.load_defaults())
    rows.pop(ROW)
    with pytest.raises(ValueError, match=REFUSED):
        tpl.calls_per_part(rows)


# -- the stage -------------------------------------------------------------------------


@pytest.fixture
def chain(tmp_path):
    return neutral_chain(tmp_path)


def _row_value(monkeypatch, value) -> None:
    """The stage reads ``defaults.csv`` with ``CALLS_PER_PART`` of ``value`` (None: no
    value; ``"drop"``: no row)."""
    real = stage.load_defaults

    def rows():
        out = dict(real())
        if value == "drop":
            out.pop(ROW, None)
        else:
            out[ROW] = replace(out[ROW], value=value)
        return out

    monkeypatch.setattr(stage, "load_defaults", rows)


def _limits(monkeypatch) -> list:
    """The ``call_limit`` that the stage gives the engine, each time it makes one."""
    made: list = []
    real = stage.FreeRounds

    def recording(**fields):
        made.append(fields.get("call_limit"))
        return real(**fields)

    monkeypatch.setattr(stage, "FreeRounds", recording)
    return made


def _harness() -> Harness:
    return Harness(
        estimates={SLOT: (ESTIMATE, "kPa"), CONDENSER: (CONDENSER_GOAL_C, "C")}
    )


def test_the_order_that_ran_gets_40_with_its_terms_in_loop_result(
    chain, tmp_path, monkeypatch
):
    """The short order without a bed (round 0, the column, the open loop) after the
    fill's 2 calls: the form gives 2 + 13 x 3 = 41, the cap 40. The engine takes 40, and
    ``loop_result.json`` gives the limit with its terms."""
    made = _limits(monkeypatch)

    code, out, _ = _web_run(chain, tmp_path, _harness(), web=False)

    assert code == command.EXIT["ok"], _events(chain.folder, "stage_error")
    result = json.loads((out / "loop_result.json").read_text(encoding="utf-8"))
    assert result["call_limit"] == {
        "limit": 40,
        "form": 41,
        "fill_calls": 2,
        "parts": 3,
        "calls_per_part": 13,
        "cap": 40,
    }
    assert made == [40]


def test_below_the_cap_the_engine_takes_the_forms_limit(chain, tmp_path, monkeypatch):
    """With ``CALLS_PER_PART`` 1 the form gives 2 + 1 x 3 = 5, below the cap: the engine
    takes 5, the limit of this run."""
    _row_value(monkeypatch, 1.0)
    made = _limits(monkeypatch)

    code, out, _ = _web_run(chain, tmp_path, _harness(), web=False)

    assert code == command.EXIT["ok"], _events(chain.folder, "stage_error")
    result = json.loads((out / "loop_result.json").read_text(encoding="utf-8"))
    assert result["call_limit"]["limit"] == 5 and result["call_limit"]["form"] == 5
    assert made == [5]


@pytest.mark.parametrize("value", [0.0, 2.5, None, "drop"])
def test_a_bad_calls_per_part_ends_the_stage_before_hysys(
    chain, tmp_path, monkeypatch, value
):
    """A row that does not read as a whole number of at least 1 is refused when the
    stage reads ``defaults.csv``, before its session: no HYSYS, no model call."""
    _row_value(monkeypatch, value)
    sessions: list = []
    factory = chain.hooks.session_factory

    def counting(*args, **kwargs):
        sessions.append(1)
        return factory(*args, **kwargs)

    chain.hooks.session_factory = counting
    harness = _harness()
    chain.hooks.loop["run_agent"] = harness
    chain.hooks.loop["builder_try_s"] = 0.0

    code = command.main(
        [*chain.argv, "--stage", "loop", "--agents", "on"], hooks=chain.hooks
    )

    assert code == command.EXIT["error"]
    [error] = _events(chain.folder, "stage_error")
    assert ROW in json.dumps(error) and REFUSED in json.dumps(error)
    assert sessions == [] and harness.calls == []


# -- the fill's prompt ------------------------------------------------------------------


def test_the_fills_prompt_shows_every_row_but_the_one_that_sets_the_run():
    """34.2, item 4: the fill's prompt lists the rows of ``defaults.csv``; the row
    ``CALLS_PER_PART`` sets the run and is no value of a flowsheet, so it stays out, and
    so does ``COLUMN-PURITY-STEPS``, the steps of the column step's ramp of the purity
    goal (amendment 80, 80.3, item 3). Every other row is shown as before ff8e30c."""
    defaults = tpl.load_defaults()
    shown = json.loads(va.filler_prompt([], [], [], defaults))["defaults"]
    assert ROW in defaults and tpl.PURITY_STEPS in defaults
    assert [r["id"] for r in shown] == [
        k for k in defaults if k not in (ROW, tpl.PURITY_STEPS)
    ]
    assert tpl.RUN_ROWS == {ROW, tpl.PURITY_STEPS}


def test_the_builder_is_not_shown_the_row_in_a_run(chain, tmp_path):
    """The prompt of the fill's values call, as the stage sends it to the builder."""
    harness = _harness()

    code, _, _ = _web_run(chain, tmp_path, harness, web=False)

    assert code == command.EXIT["ok"], _events(chain.folder, "stage_error")
    prompt = harness.call_of("slot_values")["prompt"]
    shown = {r["id"] for r in json.loads(prompt)["defaults"]}
    assert ROW not in prompt
    assert shown and "CONDENSER-DP" in shown
