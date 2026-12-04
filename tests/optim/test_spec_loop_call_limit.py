"""The call limit of one run of stage ``loop`` (amendment 29, 29.3; capped by amendment
31, 31.5): the calls made before the first round plus ``CALLS_PER_PART`` (a row of
``defaults.csv``) times the parts of the run's order, one pool for the run, never above
40 until Haochen's word (``RULES.md``, section 9). ``loop_result.json`` gives the limit
and its terms. A development try may set the run's limit by its own line (amendment 96,
96.4: ``S2S_LOOP_CALL_LIMIT``); a test and a run of record keep their build's default. A
made-up case; no HYSYS, no model call."""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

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


@pytest.fixture(autouse=True)
def no_override(monkeypatch):
    """The tests of this file do not take the override from the shell that runs them;
    the tests of the override set it themselves."""
    monkeypatch.delenv(fr.CALL_LIMIT_ENV, raising=False)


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


def _row_value(monkeypatch, value, row=ROW) -> None:
    """The stage reads ``defaults.csv`` with ``row`` (``CALLS_PER_PART`` unless named)
    of ``value`` (None: no value; ``"drop"``: no row)."""
    real = stage.load_defaults

    def rows():
        out = dict(real())
        if value == "drop":
            out.pop(row, None)
        else:
            out[row] = replace(out[row], value=value)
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


@pytest.mark.parametrize(
    ("row", "value"),
    [
        (tpl.PURITY_STEPS, 0.0),
        (tpl.PURITY_STEPS, "drop"),
        (tpl.PURITY_HALVINGS, -1.0),
        (tpl.PURITY_HALVINGS, 2.5),
        (tpl.PURITY_HALVINGS, "drop"),
    ],
)
def test_a_bad_row_of_the_ramp_ends_the_stage_before_hysys(
    chain, monkeypatch, row, value
):
    """The rows of the column step's ramp of the purity goal, its steps (amendment 80,
    80.3, item 3) and its halvings (89.3, item 3), are read when the stage reads
    ``defaults.csv``, before its session: a bad one ends the stage there, no HYSYS, no
    model call (the review of 89.3, nit 7)."""
    _row_value(monkeypatch, value, row=row)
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
    assert row in json.dumps(error) and "a whole number of at least" in json.dumps(
        error
    )
    assert sessions == [] and harness.calls == []


# -- a development try's override (amendment 96, 96.4) ---------------------------------


@pytest.mark.parametrize(
    ("given", "value"),
    [(None, None), ("", None), ("  ", None), ("1", 1), ("120", 120), (" 120 ", 120)],
)
def test_the_override_is_a_whole_number_of_at_least_1_or_none(given, value):
    """96.4, item 1: a try's own line sets ``S2S_LOOP_CALL_LIMIT``; unset or empty, the
    build's limit stands."""
    assert fr.CALL_LIMIT_ENV == "S2S_LOOP_CALL_LIMIT"
    environ = {} if given is None else {fr.CALL_LIMIT_ENV: given}
    assert fr.call_limit_override(environ) == value


@pytest.mark.parametrize(
    "given", ["0", "-5", "2.5", "1e3", "forty", "040", "+5", "\u00b2"]
)
def test_an_override_that_is_not_a_whole_number_of_at_least_1_is_refused(given):
    with pytest.raises(ValueError, match=REFUSED):
        fr.call_limit_override({fr.CALL_LIMIT_ENV: given})


def test_the_override_is_the_limit_with_its_name_beside_the_terms():
    """96.4: the override is the run's limit, above the cap or below the form, and the
    terms name it and where it came from; without one the terms are as before."""
    assert fr.call_limit(2, 3, 13, override=120) == {
        "limit": 120,
        "form": 41,
        "fill_calls": 2,
        "parts": 3,
        "calls_per_part": 13,
        "cap": 40,
        "override": 120,
        "override_from": "S2S_LOOP_CALL_LIMIT",
    }
    assert fr.call_limit(2, 3, 13, override=7)["limit"] == 7
    assert fr.call_limit(2, 3, 13, override=None) == fr.call_limit(2, 3, 13)
    assert fr.CALL_LIMIT == 40  # the default stays (96.4, item 2)


def _kind(chain, kind) -> None:
    """The run folder's ``run_case_command.json`` as ``tools/sprint/run_case.py`` writes
    it, with its ``kind`` only (None: no such file)."""
    if kind is not None:
        (chain.folder / "run_case_command.json").write_text(
            json.dumps({"kind": kind}), encoding="utf-8"
        )


def test_a_development_trys_override_is_the_engines_limit_in_loop_result(
    chain, tmp_path, monkeypatch
):
    """96.4, item 1: in a development try (``run_case_command.json`` names the kind
    ``development``) the try's own line sets the run's limit: the engine takes it, and
    ``loop_result.json`` names it beside the terms."""
    _kind(chain, "development")
    monkeypatch.setenv(fr.CALL_LIMIT_ENV, "120")
    made = _limits(monkeypatch)

    code, out, _ = _web_run(chain, tmp_path, _harness(), web=False)

    assert code == command.EXIT["ok"], _events(chain.folder, "stage_error")
    result = json.loads((out / "loop_result.json").read_text(encoding="utf-8"))
    assert result["call_limit"] == {
        "limit": 120,
        "form": 41,
        "fill_calls": 2,
        "parts": 3,
        "calls_per_part": 13,
        "cap": 40,
        "override": 120,
        "override_from": fr.CALL_LIMIT_ENV,
    }
    assert made == [120]
    [said] = _events(chain.folder, "call_limit_override")  # the review's nit 3
    assert (said["from"], said["taken"], said["refused"]) == (
        fr.CALL_LIMIT_ENV,
        120,
        None,
    )


@pytest.mark.parametrize("kind", ["test", None])
def test_a_test_or_a_run_that_names_no_development_keeps_the_builds_default(
    chain, tmp_path, monkeypatch, kind
):
    """96.4, item 2: a test and a run of record take their build's default, never an
    override: the engine takes 40, and the record says that the override was refused,
    with the kind that the run folder names (none here without the file)."""
    _kind(chain, kind)
    monkeypatch.setenv(fr.CALL_LIMIT_ENV, "120")
    made = _limits(monkeypatch)

    code, out, _ = _web_run(chain, tmp_path, _harness(), web=False)

    assert code == command.EXIT["ok"], _events(chain.folder, "stage_error")
    terms = json.loads((out / "loop_result.json").read_text(encoding="utf-8"))[
        "call_limit"
    ]
    assert terms["limit"] == 40 and "override" not in terms
    refused = terms["override_refused"]
    assert (refused["value"], refused["kind"]) == ("120", kind)
    assert made == [40]
    [said] = _events(chain.folder, "call_limit_override")  # the review's nit 3
    assert said["taken"] is None and said["refused"] == refused


def test_a_run_of_another_kind_refuses_any_override_as_it_was_given(
    chain, tmp_path, monkeypatch
):
    """The review of 96.4, nit 3: the stage reads the run's kind first and parses the
    override only in a development try; a test refuses any value as it was given, also
    one that is no whole number, and runs on with its build's default."""
    _kind(chain, "test")
    monkeypatch.setenv(fr.CALL_LIMIT_ENV, " forty ")
    made = _limits(monkeypatch)

    code, out, _ = _web_run(chain, tmp_path, _harness(), web=False)

    assert code == command.EXIT["ok"], _events(chain.folder, "stage_error")
    terms = json.loads((out / "loop_result.json").read_text(encoding="utf-8"))[
        "call_limit"
    ]
    assert terms["limit"] == 40 and "override" not in terms
    assert terms["override_refused"]["value"] == "forty"
    assert made == [40]


def test_a_development_try_without_the_override_keeps_the_builds_default(
    chain, tmp_path, monkeypatch
):
    _kind(chain, "development")
    made = _limits(monkeypatch)

    code, out, _ = _web_run(chain, tmp_path, _harness(), web=False)

    assert code == command.EXIT["ok"], _events(chain.folder, "stage_error")
    terms = json.loads((out / "loop_result.json").read_text(encoding="utf-8"))[
        "call_limit"
    ]
    assert terms["limit"] == 40
    assert "override" not in terms and "override_refused" not in terms
    assert made == [40]


def test_a_bad_override_ends_the_stage_before_hysys(chain, monkeypatch):
    """In a development try a value that is not a whole number of at least 1 is refused
    when the stage reads it, before its session: no HYSYS, no model call (a run of
    another kind refuses any value and runs on: the review of 96.4, nit 3)."""
    _kind(chain, "development")
    monkeypatch.setenv(fr.CALL_LIMIT_ENV, "forty")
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
    assert fr.CALL_LIMIT_ENV in json.dumps(error) and REFUSED in json.dumps(error)
    assert sessions == [] and harness.calls == []


def test_no_test_takes_the_override_from_the_shell_that_runs_it():
    """The review of 96.4, nit 2: ``tests/conftest.py`` clears the override before
    every test of the suite, so that a value in the shell, or in the ``.env`` that
    ``config`` loads, reaches no test's stage."""
    text = (Path(__file__).parents[1] / "conftest.py").read_text(encoding="utf-8")
    assert f'monkeypatch.delenv("{fr.CALL_LIMIT_ENV}", raising=False)' in text


# -- the fill's prompt ------------------------------------------------------------------


def test_the_fills_prompt_shows_every_row_but_the_one_that_sets_the_run():
    """34.2, item 4: the fill's prompt lists the rows of ``defaults.csv``; the row
    ``CALLS_PER_PART`` sets the run and is no value of a flowsheet, so it stays out, and
    so do ``COLUMN-PURITY-STEPS``, the steps of the column step's ramp of the purity
    goal (amendment 80, 80.3, item 3), and ``COLUMN-PURITY-HALVINGS``, how many times
    that ramp may halve its step (amendment 89, 89.3, item 3). Every other row is shown
    as before ff8e30c."""
    defaults = tpl.load_defaults()
    shown = json.loads(va.filler_prompt([], [], [], defaults))["defaults"]
    run_rows = (ROW, tpl.PURITY_STEPS, tpl.PURITY_HALVINGS)
    assert all(r in defaults for r in run_rows)
    assert [r["id"] for r in shown] == [k for k in defaults if k not in run_rows]
    assert tpl.RUN_ROWS == set(run_rows)


def test_the_builder_is_not_shown_the_row_in_a_run(chain, tmp_path):
    """The prompt of the fill's values call, as the stage sends it to the builder."""
    harness = _harness()

    code, _, _ = _web_run(chain, tmp_path, harness, web=False)

    assert code == command.EXIT["ok"], _events(chain.folder, "stage_error")
    prompt = harness.call_of("slot_values")["prompt"]
    shown = {r["id"] for r in json.loads(prompt)["defaults"]}
    assert ROW not in prompt
    assert shown and "CONDENSER-DP" in shown
