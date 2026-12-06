"""Stand-in tests of the tall column's cap (FIX-D0E's third task, from the advising
session of 6 December 2026; a build ahead of Haochen's word: on the branch and in a
trial integration only): a column whose tray count in the D0 record is above the row
``COLUMN-STAGES-MAX`` keeps the row ``COLUMN-CAP-START`` as the upper end of its
iteration cap, in the step's check (``column_step.check_params``), the builder's help
(``flat_help``), the step (``run``) and the stage's cap range, and the fixed menu
raises no cap there; on every other column nothing changes. On very many stages one
solve at a high cap can outlast the deadline of one ``Run``, and its timeout ends the
session.

The tall count is the row's value plus 1; every cap is a row's own value; every other
number is made up. No HYSYS, no model call."""

from __future__ import annotations

import json

import pytest

from sketch2sim.optim.spec_loop import __main__ as command
from sketch2sim.optim.spec_loop import column_step as cs
from sketch2sim.optim.spec_loop import templates as tpl

from . import test_spec_loop_stage as stage_tests
from .standin_fork_build import no_real_hysys  # noqa: F401 - the autouse guard
from .test_spec_loop_column_step import PARAMS, _at_sheet, _lines, _setup
from .test_spec_loop_stage import chain  # noqa: F401 - the fixture

ROWS = tpl.load_defaults()
STAGES_MAX = int(ROWS["COLUMN-STAGES-MAX"].value)
TALL = STAGES_MAX + 1
CAP_MIN = int(ROWS["COLUMN-CAP-MIN"].value)
CAP_MAX = int(ROWS["COLUMN-CAP-MAX"].value)
CAP_START = int(ROWS["COLUMN-CAP-START"].value)
CAP_FINAL = int(ROWS["COLUMN-CAP-FINAL"].value)


def _range(hi: int) -> str:
    """The check's words for a cap outside the range up to ``hi``."""
    return f"iteration_cap is a whole number in [{CAP_MIN}, {hi}]"


def _normal(lines):
    """The write log's lines without their time."""
    return [{k: v for k, v in x.items() if k != "time_utc"} for x in lines]


# -- the step: its check, its help, its run --------------------------------------------


def test_a_cap_above_the_start_cap_is_refused_on_a_tall_column():
    """On a tall column a cap of ``COLUMN-CAP-START`` plus 1 is refused, as a cap out of
    its range is today, and the start cap is taken; the step refuses the call before
    any write (it costs the builder a try and writes nothing)."""
    column, lookup, case, door, events, out = _setup()
    kw = {
        "case": case,
        "registry": door.registry,
        "defaults": door.defaults,
        "purity": 0.99,
    }
    above = {**PARAMS, "iteration_cap": CAP_START + 1}
    assert cs.check_params(above, stages=TALL, **kw) == [_range(CAP_START)]
    at_start = {**PARAMS, "iteration_cap": CAP_START}
    assert cs.check_params(at_start, stages=TALL, **kw) == []
    record = cs.run(door, door.session, lookup, case, above, purity=0.99, stages=TALL)
    assert record["error"] == {"class": "refused", "problems": [_range(CAP_START)]}
    assert column.runs == 0 and not (out / "write_log.jsonl").exists()


def test_at_the_rows_own_count_the_top_cap_is_taken_as_today():
    """At the row's own count, and where no count is known, the cap's range is today's:
    ``COLUMN-CAP-MAX`` is taken, one more is refused with today's words."""
    column, lookup, case, door, events, out = _setup()
    kw = {
        "case": case,
        "registry": door.registry,
        "defaults": door.defaults,
        "purity": 0.99,
    }
    top, above = (
        {**PARAMS, "iteration_cap": CAP_MAX},
        {**PARAMS, "iteration_cap": CAP_MAX + 1},
    )
    for stages in (STAGES_MAX, None):
        assert cs.check_params(top, stages=stages, **kw) == []
        assert cs.check_params(above, stages=stages, **kw) == [_range(CAP_MAX)]
        assert cs.check_params(above, stages=stages, **kw) == cs.check_params(
            above, **kw
        )
    assert cs.cap_top(ROWS) == CAP_MAX and cs.cap_top(ROWS, STAGES_MAX) == CAP_MAX
    assert cs.cap_top(ROWS, TALL) == CAP_START


def test_the_help_shows_the_range_of_the_column_at_hand():
    """The builder's help (``flat_help``) shows the cap's range of the column at hand,
    and nothing else of it changes."""
    column, lookup, case, door, events, out = _setup()
    today = cs.flat_help(case, door.defaults)
    tall = cs.flat_help(case, door.defaults, stages=TALL)
    assert today["iteration_cap"] == {"whole number in": [CAP_MIN, CAP_MAX]}
    assert tall["iteration_cap"] == {"whole number in": [CAP_MIN, CAP_START]}
    assert {k: v for k, v in tall.items() if k != "iteration_cap"} == {
        k: v for k, v in today.items() if k != "iteration_cap"
    }
    assert cs.flat_help(case, door.defaults, stages=STAGES_MAX) == today


def test_the_rules_call_at_the_start_cap_writes_the_same_on_a_tall_column():
    """A call at the rule's start cap passes on a tall column with the same caps, the
    same writes and the same result as with no count given."""
    tall, today = _setup(), _setup()
    records = [
        cs.run(
            made[3],
            made[3].session,
            made[1],
            made[2],
            PARAMS,
            purity=0.99,
            product_fraction=_at_sheet,
            **extra,
        )
        for made, extra in ((tall, {"stages": TALL}), (today, {}))
    ]
    assert all(r["error"] is None and r["ok"] is True for r in records)
    assert (records[0]["result"], records[0]["params"]) == (
        records[1]["result"],
        records[1]["params"],
    )
    lines = _normal(_lines(tall[-1]))
    assert lines == _normal(_lines(today[-1]))
    caps = [x["value"] for x in lines if x["member"] == "MaximumIterations"]
    assert caps and set(caps) == {CAP_START}


# -- through the stage ------------------------------------------------------------------


def _with_trays(made, trays):
    """The D0 record of the stand-in ``made`` (the stage tests' ``chain``) with its one
    column's tray count at ``trays``."""
    (label,) = made.record["columns"]
    made.record["columns"][label]["trays"] = trays
    path = next((made.folder / "d0").glob("*/d0_record.json"))
    path.write_text(json.dumps(made.record), encoding="utf-8")


def _out_of_reach(fake):
    """Made up: the column reaches the sheet's purity on neither purity pair, at any
    goal, so that the rule's call stops."""
    purity = next(n for n, s in fake.specs.items() if s["type"] == "clmcompfracspec")
    return [(purity, "Reflux Ratio"), (purity, "Distillate Rate")]


def _column_records(out):
    steps = sorted(
        (out / "steps").glob("*_column.json"), key=lambda p: int(p.name.split("_")[0])
    )
    return [json.loads(p.read_text("utf-8")) for p in steps]


class _Problems(stage_tests.Harness):
    """The stage tests' harness that keeps the problems of each free round's answer."""

    def __init__(self, free):
        super().__init__(free=free)
        self.problems: list[list[str]] = []

    def __call__(self, **kwargs):
        if kwargs["schema_name"] == "free_round_action":
            check = kwargs["validate"]

            def validate(answer):
                value, problems = check(answer)
                self.problems.append(list(problems))
                return value, problems

            kwargs["validate"] = validate
        return super().__call__(**kwargs)


def test_on_a_tall_column_the_builder_is_shown_and_held_to_the_start_cap(
    chain,  # noqa: F811 - the stage tests' fixture
):
    """The rule's call stops (made up); the builder's free round is shown the tall
    column's range, and its call at ``COLUMN-CAP-START`` plus 1 is refused by the
    step's check: no write above the start cap."""
    _with_trays(chain, TALL)
    chain.fake.out_of_reach = _out_of_reach(chain.fake)
    shown = []

    def answer(prompt):
        shown.append(json.loads(prompt)["step_params"]["column"])
        start = json.loads(
            next((chain.folder / "loop").glob("*/start_pair.json")).read_text("utf-8")
        )
        return {
            **stage_tests.STOP,
            "action": "call_step",
            "reason": "made up: the column needs more iterations",
            "expect": "the column converges",
            "step": "column",
            "params": [
                {"name": "start_pair", "value": "reflux_ratio+distillate_rate"},
                {"name": "final_pair", "value": "purity+reflux_ratio"},
                {"name": "start_goal_reflux_ratio", "value": start["reflux_ratio"]},
                {
                    "name": "start_goal_distillate_rate",
                    "value": start["distillate_kgmole_h"],
                },
                {"name": "iteration_cap", "value": float(CAP_START + 1)},
            ],
        }

    harness = _Problems(free=[answer])
    chain.hooks.loop["run_agent"] = harness
    code = command.main([*chain.argv, "--stage", "loop"], hooks=chain.hooks)
    assert code == command.EXIT["unsolved"]
    assert shown[0]["iteration_cap"] == {"whole number in": [CAP_MIN, CAP_START]}
    assert any(_range(CAP_START) in p for p in harness.problems[0])
    out, _ = stage_tests._result(chain)
    assert all(r["params"]["iteration_cap"] == CAP_START for r in _column_records(out))
    lines = stage_tests._jsonl(out / "write_log.jsonl")
    caps = [x["value"] for x in lines if x["member"] == "MaximumIterations"]
    assert caps and max(caps) == CAP_START


@pytest.mark.parametrize("trays", [TALL, STAGES_MAX])
def test_the_fixed_menu_raises_no_cap_on_a_tall_column(
    chain,  # noqa: F811 - the stage tests' fixture
    trays,
):
    """The rule's call stops (made up) and no builder is called: on a tall column the
    fixed menu's raise makes no call of the step at ``COLUMN-CAP-FINAL``; its write of
    the column's cap stays at the top of the tall column's range, the start cap. At the
    row's own count the raise is today's: the step again at ``COLUMN-CAP-FINAL``."""
    _with_trays(chain, trays)
    chain.fake.out_of_reach = _out_of_reach(chain.fake)
    del chain.hooks.loop["run_agent"]
    code = command.main([*chain.argv, "--stage", "loop"], hooks=chain.hooks)
    assert code == command.EXIT["unsolved"]
    out, _ = stage_tests._result(chain)
    rounds = stage_tests._jsonl(out / "rounds.jsonl")
    assert [r["action"] for r in rounds if r["part"] == "column"] == [
        "fixed",
        "reset_and_run",
        "raise_cap_once",
        "stop",
    ]
    records = _column_records(out)
    lines = stage_tests._jsonl(out / "write_log.jsonl")
    if trays == TALL:
        assert [r["params"]["iteration_cap"] for r in records] == [CAP_START] * 2
        assert [r["by"] for r in records] == ["rule", "rule"]
        raised = [
            (x["ref"], x["value"])
            for x in lines
            if x["member"] == "MaximumIterations" and x["by"] == "fallback"
        ]
        assert raised == [("raise_cap_once", CAP_START)]
    else:
        assert [r["params"]["iteration_cap"] for r in records] == [
            CAP_START,
            CAP_START,
            CAP_FINAL,
        ]
        assert [r["by"] for r in records] == ["rule", "rule", "fallback"]


def test_the_stage_gives_the_step_the_columns_tray_count(
    chain,  # noqa: F811 - the stage tests' fixture
    monkeypatch,
):
    """Each call of the step that the stage makes carries the D0 record's tray count."""
    _with_trays(chain, TALL)
    seen = []
    real = cs.run

    def recording(*args, **kwargs):
        seen.append(kwargs.get("stages"))
        return real(*args, **kwargs)

    monkeypatch.setattr(cs, "run", recording)
    code = command.main([*chain.argv, "--stage", "loop"], hooks=chain.hooks)
    assert code == command.EXIT["ok"]
    assert seen == [TALL]


def test_a_column_that_passes_by_the_rule_alone_writes_the_same_when_tall(
    chain,  # noqa: F811 - the stage tests' fixture
    tmp_path,
):
    """A column part that passes by the rule alone (no parameter of the builder, no
    raise of the fixed menu) gets the same caps and the same writes on a tall column as
    on the stand-in's own column, whose count is not tall: the guard changes nothing on
    that path."""
    other = tmp_path / "not_tall"
    other.mkdir()
    not_tall = stage_tests.chain.__wrapped__(other)
    _with_trays(chain, TALL)
    logs = []
    for made in (chain, not_tall):
        code = command.main([*made.argv, "--stage", "loop"], hooks=made.hooks)
        assert code == command.EXIT["ok"]
        out, result = stage_tests._result(made)
        assert result["solved"] and result["rounds"] == 0
        calls = made.hooks.loop["run_agent"].calls
        assert all(c["schema"] != "free_round_action" for c in calls)
        logs.append(_normal(stage_tests._jsonl(out / "write_log.jsonl")))
    assert logs[0] == logs[1]
    caps = [x["value"] for x in logs[0] if x["member"] == "MaximumIterations"]
    assert caps and set(caps) == {CAP_START}
