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
PER_PART = 96
CAP = 110
OLD_PER_PART, OLD_CAP = 48, 55
FORM = 2 + PER_PART * 3
REFUSED = "a whole number of at least 1"


@pytest.fixture(autouse=True)
def no_override(monkeypatch):
    monkeypatch.delenv(fr.CALL_LIMIT_ENV, raising=False)


def test_the_form_is_the_calls_before_the_first_round_and_calls_per_part_per_part():
    assert fr.call_limit(2, 3, 13, cap=1000)["form"] == 41
    assert fr.call_limit(2, 4, 13, cap=1000)["form"] == 54
    assert fr.call_limit(2, 9, 13, cap=1000)["form"] == 119
    for parts in range(1, 12):
        assert fr.call_limit(2, parts, 13, cap=1000)["limit"] == 2 + 13 * parts


def test_the_limit_is_never_above_the_cap_of_200_1():
    assert fr.CALL_LIMIT == CAP
    assert fr.call_limit(2, 3, PER_PART) == {
        "limit": CAP,
        "form": FORM,
        "fill_calls": 2,
        "parts": 3,
        "calls_per_part": PER_PART,
        "cap": CAP,
    }
    assert fr.call_limit(2, 9, PER_PART)["limit"] == CAP
    assert fr.call_limit(0, 1, PER_PART)["limit"] == PER_PART
    assert fr.call_limit(2, 3, 13)["limit"] == 41
    assert all(
        fr.call_limit(calls, parts, PER_PART)["limit"] <= CAP
        for calls in range(5)
        for parts in range(1, 12)
    )


def test_the_loops_budget_of_calls_is_doubled_by_amendment_200():
    assert (fr.CALL_LIMIT, tpl.calls_per_part(tpl.load_defaults())) == (110, 96)
    assert (CAP, PER_PART) == (2 * OLD_CAP, 2 * OLD_PER_PART)
    assert fr.call_limit(2, 1, PER_PART)["limit"] == 98
    assert fr.call_limit(2, 2, PER_PART) == {
        "limit": 110,
        "form": 194,
        "fill_calls": 2,
        "parts": 2,
        "calls_per_part": 96,
        "cap": 110,
    }
    assert all(
        fr.call_limit(calls, parts, OLD_PER_PART, cap=OLD_CAP)["limit"]
        < fr.call_limit(calls, parts, PER_PART)["limit"]
        for calls in range(5)
        for parts in range(1, 12)
    )


def test_defaults_csv_holds_calls_per_part_96_with_its_measure():
    row = tpl.load_defaults()[ROW]
    assert (row.label, row.value, row.rule) == ("DEFAULT", float(PER_PART), "value")
    assert "twice 48 (amendment 200, 200.1, item 2" in row.source
    assert "110 since amendment 200, 200.1, item 2; 55 before it" in row.note
    assert "137.3" in row.source and "rule 24" in row.source
    assert "16 calls in part reaction_closed" in row.source
    assert "20261205T002218Z-00557c" in row.source and "62b6ced" in row.source
    assert "20261204T224808Z-77d15e" in row.source
    assert tpl.calls_per_part(tpl.load_defaults()) == PER_PART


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


@pytest.fixture
def chain(tmp_path):
    return neutral_chain(tmp_path)


def _row_value(monkeypatch, value, row=ROW) -> None:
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


def test_the_order_that_ran_gets_the_cap_with_its_terms_in_loop_result(
    chain, tmp_path, monkeypatch
):
    made = _limits(monkeypatch)

    code, out, _ = _web_run(chain, tmp_path, _harness(), web=False)

    assert code == command.EXIT["ok"], _events(chain.folder, "stage_error")
    result = json.loads((out / "loop_result.json").read_text(encoding="utf-8"))
    assert result["call_limit"] == {
        "limit": CAP,
        "form": FORM,
        "fill_calls": 2,
        "parts": 3,
        "calls_per_part": PER_PART,
        "cap": CAP,
    }
    assert made == [CAP]


def test_below_the_cap_the_engine_takes_the_forms_limit(chain, tmp_path, monkeypatch):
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


@pytest.mark.parametrize(
    ("given", "value"),
    [(None, None), ("", None), ("  ", None), ("1", 1), ("120", 120), (" 120 ", 120)],
)
def test_the_override_is_a_whole_number_of_at_least_1_or_none(given, value):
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
    assert fr.call_limit(2, 3, 13, override=120) == {
        "limit": 120,
        "form": 41,
        "fill_calls": 2,
        "parts": 3,
        "calls_per_part": 13,
        "cap": CAP,
        "override": 120,
        "override_from": "S2S_LOOP_CALL_LIMIT",
    }
    assert fr.call_limit(2, 3, 13, override=7)["limit"] == 7
    assert fr.call_limit(2, 3, 13, override=None) == fr.call_limit(2, 3, 13)
    assert fr.CALL_LIMIT == CAP


def _kind(chain, kind) -> None:
    if kind is not None:
        (chain.folder / "run_case_command.json").write_text(
            json.dumps({"kind": kind}), encoding="utf-8"
        )


def test_a_development_trys_override_is_the_engines_limit_in_loop_result(
    chain, tmp_path, monkeypatch
):
    _kind(chain, "development")
    monkeypatch.setenv(fr.CALL_LIMIT_ENV, "120")
    made = _limits(monkeypatch)

    code, out, _ = _web_run(chain, tmp_path, _harness(), web=False)

    assert code == command.EXIT["ok"], _events(chain.folder, "stage_error")
    result = json.loads((out / "loop_result.json").read_text(encoding="utf-8"))
    assert result["call_limit"] == {
        "limit": 120,
        "form": FORM,
        "fill_calls": 2,
        "parts": 3,
        "calls_per_part": PER_PART,
        "cap": CAP,
        "override": 120,
        "override_from": fr.CALL_LIMIT_ENV,
    }
    assert made == [120]
    [said] = _events(chain.folder, "call_limit_override")
    assert (said["from"], said["taken"], said["refused"]) == (
        fr.CALL_LIMIT_ENV,
        120,
        None,
    )


@pytest.mark.parametrize("kind", ["test", None])
def test_a_test_or_a_run_that_names_no_development_keeps_the_builds_default(
    chain, tmp_path, monkeypatch, kind
):
    _kind(chain, kind)
    monkeypatch.setenv(fr.CALL_LIMIT_ENV, "120")
    made = _limits(monkeypatch)

    code, out, _ = _web_run(chain, tmp_path, _harness(), web=False)

    assert code == command.EXIT["ok"], _events(chain.folder, "stage_error")
    terms = json.loads((out / "loop_result.json").read_text(encoding="utf-8"))[
        "call_limit"
    ]
    assert terms["limit"] == CAP and "override" not in terms
    refused = terms["override_refused"]
    assert (refused["value"], refused["kind"]) == ("120", kind)
    assert made == [CAP]
    [said] = _events(chain.folder, "call_limit_override")
    assert said["taken"] is None and said["refused"] == refused


def test_a_run_of_another_kind_refuses_any_override_as_it_was_given(
    chain, tmp_path, monkeypatch
):
    _kind(chain, "test")
    monkeypatch.setenv(fr.CALL_LIMIT_ENV, " forty ")
    made = _limits(monkeypatch)

    code, out, _ = _web_run(chain, tmp_path, _harness(), web=False)

    assert code == command.EXIT["ok"], _events(chain.folder, "stage_error")
    terms = json.loads((out / "loop_result.json").read_text(encoding="utf-8"))[
        "call_limit"
    ]
    assert terms["limit"] == CAP and "override" not in terms
    assert terms["override_refused"]["value"] == "forty"
    assert made == [CAP]


@pytest.mark.parametrize(
    ("text", "kind"),
    [
        (None, None),
        ("", None),
        ("{", None),
        ("[]", None),
        ('"development"', None),
        ("{}", None),
        ('{"kind": null}', None),
        ('{"kind": 1}', None),
        ('{"kind": ["development"]}', None),
        ('{"kind": "development"}', "development"),
        ('{"kind": "test"}', "test"),
        ('{"kind": "Development"}', "Development"),
        ('{"kind": " development"}', " development"),
    ],
)
def test_the_runs_kind_is_read_as_written_and_none_where_it_is_no_string(
    tmp_path, text, kind
):
    if text is not None:
        (tmp_path / "run_case_command.json").write_text(text, encoding="utf-8")
    assert stage.run_kind(tmp_path) == kind


@pytest.mark.parametrize(
    ("written", "read"),
    [("Development", "Development"), (" development", " development"), (1, None)],
)
def test_a_run_whose_kind_is_odd_refuses_the_override_with_the_kind_as_read(
    chain, tmp_path, monkeypatch, written, read
):
    _kind(chain, written)
    monkeypatch.setenv(fr.CALL_LIMIT_ENV, "120")
    made = _limits(monkeypatch)

    code, out, _ = _web_run(chain, tmp_path, _harness(), web=False)

    assert code == command.EXIT["ok"], _events(chain.folder, "stage_error")
    terms = json.loads((out / "loop_result.json").read_text(encoding="utf-8"))[
        "call_limit"
    ]
    assert terms["limit"] == CAP and "override" not in terms
    assert terms["override_refused"] == {
        "value": "120",
        "kind": read,
        "why": "a test and a run of record take their build's default",
    }
    assert made == [CAP]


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
    assert terms["limit"] == CAP
    assert "override" not in terms and "override_refused" not in terms
    assert made == [CAP]


def test_a_bad_override_ends_the_stage_before_hysys(chain, monkeypatch):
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
    text = (Path(__file__).parents[1] / "conftest.py").read_text(encoding="utf-8")
    assert f'monkeypatch.delenv("{fr.CALL_LIMIT_ENV}", raising=False)' in text


def test_the_fills_prompt_shows_every_row_but_the_one_that_sets_the_run():
    defaults = tpl.load_defaults()
    shown = json.loads(va.filler_prompt([], [], [], defaults))["defaults"]
    run_rows = (
        ROW,
        tpl.PURITY_STEPS,
        tpl.PURITY_HALVINGS,
        tpl.REFLUX_RAISE,
        tpl.REFLUX_RAISES,
    )
    assert all(r in defaults for r in run_rows)
    assert [r["id"] for r in shown] == [k for k in defaults if k not in run_rows]
    assert tpl.RUN_ROWS == set(run_rows)


def test_the_builder_is_not_shown_the_row_in_a_run(chain, tmp_path):
    harness = _harness()

    code, _, _ = _web_run(chain, tmp_path, harness, web=False)

    assert code == command.EXIT["ok"], _events(chain.folder, "stage_error")
    prompt = harness.call_of("slot_values")["prompt"]
    shown = {r["id"] for r in json.loads(prompt)["defaults"]}
    assert ROW not in prompt
    assert shown and "CONDENSER-DP" in shown


@pytest.mark.parametrize("kind", ["development", "test"])
def test_a_stop_before_the_terms_keeps_the_override_in_loop_result(
    chain, tmp_path, monkeypatch, kind
):
    from sketch2sim.optim.hysys import HysysSession, SessionTimeout

    _kind(chain, kind)
    monkeypatch.setenv(fr.CALL_LIMIT_ENV, "120")

    def no_open(self, path):
        raise SessionTimeout("made up: no answer within the open's deadline")

    monkeypatch.setattr(HysysSession, "open", no_open)

    code, out, _ = _web_run(chain, tmp_path, _harness(), web=False)

    assert code == command.EXIT["unsolved"], _events(chain.folder, "stage_error")
    result = json.loads((out / "loop_result.json").read_text(encoding="utf-8"))
    assert result["stop_reason"].startswith("deadline before the parts")
    if kind == "development":
        assert result["call_limit"] == {
            "limit": 120,
            "override": 120,
            "override_from": fr.CALL_LIMIT_ENV,
        }
    else:
        terms = result["call_limit"]
        assert terms["limit"] is None and "override" not in terms
        refused = terms["override_refused"]
        assert (refused["value"], refused["kind"]) == ("120", kind)
