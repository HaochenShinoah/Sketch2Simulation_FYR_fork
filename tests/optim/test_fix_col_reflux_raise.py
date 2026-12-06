"""Stand-in tests of the reflux raise of the column step (FIX-D0E's second task, from the
advising session on Haochen's approval of 6 December 2026): where a rule's call of half
``both`` that asks for it (``reflux_raise``) has seen the ramp stop on purity with the
reflux ratio and then on purity with the distillate rate, it puts the start pair on again
with the reflux ratio's goal at its start goal times the row ``COLUMN-REFLUX-RAISE`` to the
power k, runs it, and ramps purity with the reflux ratio once more, up to the row
``COLUMN-REFLUX-RAISES`` times; else the call stops as before.

The column is a stand-in whose reach on purity with the reflux ratio depends on the
reflux ratio's goal (:class:`_RaiseColumn`); the stage's tests run on the stage tests'
stand-in flowsheet. Every number is made up; the rows' values are the two that Haochen
approved. No HYSYS, no model call."""

from __future__ import annotations

import json
from dataclasses import replace

import pytest

from sketch2sim.optim.spec_loop import __main__ as command
from sketch2sim.optim.spec_loop import column_step as cs
from sketch2sim.optim.spec_loop import stage
from sketch2sim.optim.spec_loop import templates as tpl
from sketch2sim.optim.spec_loop import values_agent as va
from sketch2sim.optim.spec_loop.free_rounds import pass_column

from . import test_spec_loop_stage as stage_tests
from .standin_fork_build import no_real_hysys  # noqa: F401 - the autouse guard
from .test_spec_loop_column_step import PARAMS, _lines, _PairColumn, _setup
from .test_spec_loop_long_order import _run as long_run
from .test_spec_loop_long_order import long_chain, stage_chain  # noqa: F401 - fixtures
from .test_spec_loop_stage import chain  # noqa: F401 - the fixture

ROW_FACTOR = "COLUMN-REFLUX-RAISE"
ROW_COUNT = "COLUMN-REFLUX-RAISES"
ON_RATIO = ["purity", "reflux_ratio"]
ON_RATE = ["purity", "distillate_rate"]
RAISED = "reflux raise"


class _RaiseColumn(_PairColumn):
    """:class:`_PairColumn` whose reach with the reflux ratio held depends on that
    specification's goal: ``ratio_reach(goal)`` is the highest purity at which a run
    converges there; with the distillate rate held the reach is ``rate_reach``. With
    ``start_limit`` the start pair converges only at a reflux ratio goal up to it. Every
    number made up."""

    def __init__(
        self, names, *, ratio_reach, rate_reach=0.975, start_limit=None, **kwargs
    ):
        super().__init__(
            names,
            reach_by={"Reflux Ratio": 1.0, "Distillate Rate": rate_reach},
            **kwargs,
        )
        self.ratio_reach, self.start_limit = ratio_reach, start_limit

    def Run(self):  # noqa: N802 - the COM name
        ratio = self.specs["Reflux Ratio"].GoalValue
        self.reach_by["Reflux Ratio"] = self.ratio_reach(ratio)
        on_purity = self.specs["A Purity"].IsActive
        super().Run()
        if (
            not on_purity
            and self.start_limit is not None
            and ratio is not None
            and ratio > self.start_limit
        ):
            self.CfsConverged = False


def _needs(ratio):
    """Made up: with the reflux ratio held the column reaches any purity once that
    ratio's goal is at least ``ratio``, else no purity above 0.975."""
    return lambda goal: 1.0 if goal is not None and goal >= ratio else 0.975


def _never(goal):
    """Made up: with the reflux ratio held no goal of it lets the column reach a purity
    above 0.975."""
    return 0.975


def _column(**column):
    return _setup(make=lambda names: _RaiseColumn(names, **column))


def _call(made, *, params=PARAMS, **kwargs):
    """A call of the step on the column of ``made`` (``_setup``): half ``both`` and the
    sheet's purity 0.99 unless named."""
    column, lookup, case, door, events, out = made
    return cs.run(door, door.session, lookup, case, params, purity=0.99, **kwargs)


def _normal(lines):
    """The write log's lines without their time."""
    return [{k: v for k, v in x.items() if k != "time_utc"} for x in lines]


def _raise_writes(out):
    return [x for x in _lines(out) if str(x.get("ref") or "").startswith(RAISED)]


def _with_and_without(column, *, prepare=None, **kwargs):
    """The same call on two fresh stand-ins of the same column: first with
    ``reflux_raise``, then without the keyword, today's path, which the existing tests of
    the column step pin. ``prepare(made)`` runs on each stand-in first. Returns both
    records and both write logs."""
    asked, today = _column(**column), _column(**column)
    for made in (asked, today):
        if prepare is not None:
            prepare(made)
    record = _call(asked, reflux_raise=True, **kwargs)
    before = _call(today, **kwargs)
    return record, before, _normal(_lines(asked[-1])), _normal(_lines(today[-1]))


def _no_raise(record, before, lines, before_lines):
    """No raise is made, and the call writes and ends as today's, line by line."""
    assert "reflux_raises" not in (record["result"] or {})
    assert not [x for x in lines if str(x.get("ref") or "").startswith(RAISED)]
    assert lines == before_lines
    assert (record["error"], record["result"]) == (before["error"], before["result"])


# -- failing before, passing after ----------------------------------------------------


def test_t1_a_rules_call_raises_the_reflux_ratio_once_and_passes():
    """T1: a rule's call (half ``both``, ``in_order``, ``reflux_raise``); the ramp stops
    on both pairs, and the column reaches the sheet's purity at 1.5 times the start
    goal of the reflux ratio (made up): one raise, one write under the ref ``reflux
    raise 1 of 4``, the call passes on purity with the reflux ratio."""
    made = _column(ratio_reach=_needs(3.0))
    column, lookup, case, door, events, out = made
    record = _call(made, in_order=True, reflux_raise=True)
    assert record["error"] is None and record["ok"] is True
    result = record["result"]
    [raised] = result["reflux_raises"]
    assert (raised["k"], raised["of"], raised["value"]) == (1, 4, 3.0)
    assert (raised["took"], raised["converged"]) == (True, True)
    assert raised["ramp"]["reached"] == 0.99
    assert raised["ramp"]["done"] == raised["ramp"]["steps"]
    [write] = _raise_writes(out)
    assert (
        write["object_name"],
        write["member"],
        write["value"],
        write["source"],
        write["ref"],
    ) == (
        f"{case.column}/Reflux Ratio",
        "GoalValue",
        3.0,
        "rule",
        "reflux raise 1 of 4",
    )
    assert sorted(result["active_pair"]) == ["purity", "reflux_ratio"]
    assert [t["pair"] for t in result["pairs_tried"]] == [ON_RATIO, ON_RATE, ON_RATIO]
    assert result["pairs_tried"][1]["reflux_raise"]["k"] == 1
    assert column.specs["Reflux Ratio"].GoalValue == 3.0 and column.purity == 0.99
    # the distillate rate's goal is not written again: the start half's write only
    rates = [
        x
        for x in _lines(out)
        if x["object_name"].endswith("/Distillate Rate") and "Goal" in x["member"]
    ]
    assert [x["value"] for x in rates] == [100.0]
    assert pass_column(result)[0] is True


def test_t2_a_second_raise_follows_where_the_first_ramp_stops():
    """T2: the column reaches the sheet's purity only at 1.5 squared times the start goal
    (made up): the first raise's ramp stops, the second's passes."""
    made = _column(ratio_reach=_needs(4.5))
    column, lookup, case, door, events, out = made
    record = _call(made, in_order=True, reflux_raise=True)
    assert record["error"] is None and record["ok"] is True
    first, second = record["result"]["reflux_raises"]
    assert [(r["k"], r["value"]) for r in (first, second)] == [(1, 3.0), (2, 4.5)]
    assert first["ramp"]["reached"] < 0.99 and second["ramp"]["reached"] == 0.99
    assert [w["ref"] for w in _raise_writes(out)] == [
        "reflux raise 1 of 4",
        "reflux raise 2 of 4",
    ]
    assert [w["value"] for w in _raise_writes(out)] == [3.0, 4.5]
    tried = record["result"]["pairs_tried"]
    assert [t["pair"] for t in tried] == [ON_RATIO, ON_RATE, ON_RATIO, ON_RATIO]
    assert column.specs["Reflux Ratio"].GoalValue == 4.5 and column.purity == 0.99


def test_t3_where_no_raise_is_enough_the_call_stops_after_four_naming_each():
    """T3: no goal of the reflux ratio lets the column reach the sheet's purity (made
    up): four raises, then ``purity_ramp_stopped`` as today; its words name each raise;
    the column stands converged, so the case is not changed."""
    made = _column(ratio_reach=_never)
    column, lookup, case, door, events, out = made
    record = _call(made, in_order=True, reflux_raise=True)
    error = record["error"]
    assert (error["class"], error["code"]) == ("stop", cs.RAMP_STOPPED)
    assert "case_changed" not in error
    [text] = error["problems"]
    for k in range(1, 5):
        assert f"reflux raise {k} of 4" in text
    result = record["result"]
    raises = result["reflux_raises"]
    assert [r["value"] for r in raises] == [3.0, 4.5, 6.75, 10.125]
    assert all(r["took"] and r["converged"] for r in raises)
    assert all(r["ramp"]["reached"] < 0.99 for r in raises)
    assert [t["pair"] for t in result["pairs_tried"]] == [
        ON_RATIO,
        ON_RATE,
        *4 * [ON_RATIO],
    ]
    assert result["converged"] is True and column.CfsConverged is True
    assert len(_raise_writes(out)) == 4


def test_t4_a_raise_whose_start_run_does_not_converge_says_the_case_changed():
    """T4: the start pair does not converge at the raised goal (made up: not above
    2.5): the call stops by the ramp's true name with ``case_changed``, so that the free
    round resets the case to the part's checkpoint."""
    made = _column(ratio_reach=_never, start_limit=2.5)
    column, lookup, case, door, events, out = made
    record = _call(made, in_order=True, reflux_raise=True)
    error = record["error"]
    assert error["code"] == cs.RAMP_STOPPED and error["case_changed"] is True
    [raised] = record["result"]["reflux_raises"]
    assert (raised["k"], raised["value"], raised["took"]) == (1, 3.0, True)
    assert raised["converged"] is False and raised["ramp"] is None
    assert "reflux raise 1 of 4" in error["problems"][0]
    assert "converged False" in error["problems"][0]
    assert column.CfsConverged is False


def _needs_a_higher_reflux_ratio(fake, ratio=1.25):
    """Made up, on the stage tests' stand-in flowsheet: with the purity held beside
    either specification of the start pair, the column reaches no purity beyond half the
    impurity of the first purity goal it ran, unless the reflux ratio's goal is at least
    ``ratio`` times the one it first ran the purity with (the rule's start goal)."""
    real = fake.run_column
    purity = next(n for n, s in fake.specs.items() if s["type"] == "clmcompfracspec")
    seen: dict = {}

    def run_column():
        spec = fake.specs[purity]
        out = []
        if spec["active"] and spec["goal"] is not None:
            first = seen.setdefault("goal", spec["goal"])
            base = seen.setdefault("reflux", fake.specs["Reflux Ratio"]["goal"])
            reflux = fake.specs["Reflux Ratio"]["goal"]
            if spec["goal"] > 1.0 - (1.0 - first) / 2.0:
                out.append((purity, "Distillate Rate"))
                if reflux is None or reflux < ratio * base:
                    out.append((purity, "Reflux Ratio"))
        fake.out_of_reach = out
        real()

    fake.run_column = run_column


def _keywords(monkeypatch):
    """Each call of the column step that the stage makes: (part, half, in_order,
    reflux_raise)."""
    seen = []
    real = cs.run

    def recording(*args, **kwargs):
        seen.append(
            (
                kwargs.get("part"),
                kwargs.get("half"),
                kwargs.get("in_order"),
                kwargs.get("reflux_raise", False),
            )
        )
        return real(*args, **kwargs)

    monkeypatch.setattr(cs, "run", recording)
    return seen


def test_t5_through_the_stage_a_column_that_needs_a_higher_reflux_ratio_ends_solved(
    chain,  # noqa: F811 - the stage tests' fixture
    monkeypatch,
):
    """T5: the short order on the stage's stand-in, whose column reaches the sheet's
    purity on neither pair at the rule's start goal of the reflux ratio (made up): the
    column part's own call raises it once and passes; the stage ends solved with no
    free round and no builder's call."""
    _needs_a_higher_reflux_ratio(chain.fake)
    asked = _keywords(monkeypatch)
    code = command.main([*chain.argv, "--stage", "loop"], hooks=chain.hooks)
    assert code == command.EXIT["ok"], stage_tests._log(chain.folder)[-6:]
    out = next((chain.folder / "loop").glob("*/loop_result.json")).parent
    result = json.loads((out / "loop_result.json").read_text(encoding="utf-8"))
    assert result["solved"] and result["rounds"] == 0
    calls = chain.hooks.loop["run_agent"].calls
    assert calls and all(c["schema"] != "free_round_action" for c in calls)
    assert asked == [("column", "both", True, True)]
    [step] = [
        json.loads(p.read_text("utf-8")) for p in (out / "steps").glob("*_column.json")
    ]
    assert step["by"] == "rule" and step["ok"] is True
    [raised] = step["result"]["reflux_raises"]
    start = step["params"]["start_goals"]["reflux_ratio"]
    assert raised["k"] == 1 and raised["value"] == pytest.approx(1.5 * start)
    assert step["result"]["active_pair"] == ["purity", "reflux_ratio"]
    refs = [x["ref"] for x in stage_tests._jsonl(out / "write_log.jsonl")]
    assert [r for r in refs if str(r).startswith(RAISED)] == ["reflux raise 1 of 4"]


def test_t6_the_rows_of_the_raise_and_their_readers():
    """T6: the two rows of ``defaults.csv`` (label DEFAULT, quantity other, rule value,
    source operational limit, directly after the ramp's two rows), at the values that
    Haochen approved; the readers refuse a count below 0 or not whole and a factor of 1
    or less, and no row; both rows set the run (``RUN_ROWS``), so the fill's prompt
    shows neither."""
    rows = tpl.load_defaults()
    factor, count = rows[ROW_FACTOR], rows[ROW_COUNT]
    for row, value in ((factor, 1.5), (count, 4.0)):
        assert (row.label, row.quantity, row.value, row.rule, row.source) == (
            "DEFAULT",
            "other",
            value,
            "value",
            "operational limit",
        )
    ids = list(rows)
    at = ids.index(tpl.PURITY_STEPS)
    assert ids[at : at + 4] == [
        tpl.PURITY_STEPS,
        tpl.PURITY_HALVINGS,
        ROW_FACTOR,
        ROW_COUNT,
    ]
    assert tpl.reflux_raise_factor(rows) == 1.5 and tpl.reflux_raise_count(rows) == 4
    assert tpl.reflux_raise_count({**rows, ROW_COUNT: replace(count, value=0.0)}) == 0
    for value in (-1.0, 2.5, None):
        with pytest.raises(ValueError, match="whole number of at least 0"):
            tpl.reflux_raise_count({**rows, ROW_COUNT: replace(count, value=value)})
    for value in (1.0, 0.5, None, float("inf"), float("nan")):
        with pytest.raises(ValueError, match="a number above 1"):
            tpl.reflux_raise_factor({**rows, ROW_FACTOR: replace(factor, value=value)})
    for row, reader in (
        (ROW_COUNT, tpl.reflux_raise_count),
        (ROW_FACTOR, tpl.reflux_raise_factor),
    ):
        with pytest.raises(ValueError, match="no row"):
            reader({k: v for k, v in rows.items() if k != row})
    assert {ROW_FACTOR, ROW_COUNT} <= tpl.RUN_ROWS
    shown = json.loads(va.filler_prompt([], [], [], rows))["defaults"]
    assert {ROW_FACTOR, ROW_COUNT}.isdisjoint(r["id"] for r in shown)


def _row_value(monkeypatch, row, value):
    """The stage reads ``defaults.csv`` with ``row`` of ``value`` (``"drop"``: no row)."""
    real = stage.load_defaults

    def rows():
        out = dict(real())
        if value == "drop":
            out.pop(row, None)
        else:
            made = tpl.DefaultRow(
                row, "DEFAULT", "other", None, "", "value", "operational limit", ""
            )
            out[row] = replace(out.get(row, made), value=value)
        return out

    monkeypatch.setattr(stage, "load_defaults", rows)


@pytest.mark.parametrize(
    ("row", "value", "said"),
    [
        (ROW_COUNT, -1.0, "a whole number of at least 0"),
        (ROW_COUNT, 2.5, "a whole number of at least 0"),
        (ROW_COUNT, "drop", "a whole number of at least 0"),
        (ROW_FACTOR, 1.0, "a number above 1"),
        (ROW_FACTOR, "drop", "a number above 1"),
    ],
)
def test_t6_a_bad_row_of_the_raise_ends_the_stage_before_hysys(
    chain,  # noqa: F811 - the stage tests' fixture
    monkeypatch,
    row,
    value,
    said,
):
    """T6: the rows of the raise are read when the stage reads ``defaults.csv``,
    before its session, as the ramp's rows are: a bad one ends the stage there, no
    HYSYS, no model call."""
    _row_value(monkeypatch, row, value)
    sessions: list = []
    factory = chain.hooks.loop["session_factory"]

    def counting(*args, **kwargs):
        sessions.append(1)
        return factory(*args, **kwargs)

    chain.hooks.loop["session_factory"] = counting
    code = command.main([*chain.argv, "--stage", "loop"], hooks=chain.hooks)
    assert code == command.EXIT["error"]
    [error] = [e for e in stage_tests._log(chain.folder) if e["event"] == "stage_error"]
    assert row in json.dumps(error) and said in json.dumps(error)
    assert sessions == [] and chain.hooks.loop["run_agent"].calls == []


# -- guards: no raise, and the write log is today's line by line ---------------------


def test_g1_with_the_count_row_at_0_no_raise_is_made():
    def no_raise(made):
        door = made[3]
        door.defaults[ROW_COUNT] = replace(door.defaults[ROW_COUNT], value=0.0)

    _no_raise(
        *_with_and_without(
            {"ratio_reach": _needs(3.0)}, prepare=no_raise, in_order=True
        )
    )


def test_g2_without_the_keyword_no_raise_is_made():
    """G2: a rule's call that does not ask stops after both pairs as today, though a
    raise would let it pass; ``reflux_raise=False`` gives the same."""
    made, off = _column(ratio_reach=_needs(3.0)), _column(ratio_reach=_needs(3.0))
    record = _call(made, in_order=True)
    assert record["error"]["code"] == cs.RAMP_STOPPED
    assert [t["pair"] for t in record["result"]["pairs_tried"]] == [ON_RATIO, ON_RATE]
    assert made[0].specs["Reflux Ratio"].GoalValue == 2.0
    said_off = _call(off, in_order=True, reflux_raise=False)
    _no_raise(said_off, record, _normal(_lines(off[-1])), _normal(_lines(made[-1])))


def test_g3_a_builders_call_and_a_final_half_make_no_raise():
    """G3: a call without ``in_order`` (the builder's) keeps the pair it names and makes
    no raise, though it asks; nor does a call of the final half (part ``column_final``
    of the long order), which writes no start goal."""
    record, before, lines, before_lines = _with_and_without(
        {"ratio_reach": _needs(3.0)}, in_order=False
    )
    _no_raise(record, before, lines, before_lines)
    assert "pairs_tried" not in record["result"]

    def started(made):
        column, lookup, case, door, events, out = made
        first = cs.run(
            door, door.session, lookup, case, PARAMS, purity=0.99, half="start"
        )
        assert first["ok"] is True

    _no_raise(
        *_with_and_without(
            {"ratio_reach": _needs(3.0)}, prepare=started, half="final", in_order=True
        )
    )


def test_g4_a_first_ramp_that_goes_down_makes_no_raise():
    """G4: the column reads a purity above the sheet's on its start pair, so the first
    ramp goes down (made up: its steps never converge, the switch does)."""
    column = {
        "ratio_reach": lambda goal: 1.0,
        "rate_reach": 1.0,
        "start_purity": 0.995,
        "step_limit": 1.01,
    }
    record, before, lines, before_lines = _with_and_without(column, in_order=True)
    _no_raise(record, before, lines, before_lines)
    first = record["result"]["pairs_tried"][0]["ramp"]
    assert first["target"] < first["from"] and first["reached"] is not None
    assert record["error"]["code"] == cs.RAMP_STOPPED


def test_g5_a_switch_to_purity_with_the_reflux_ratio_that_did_not_converge():
    """G5: the last ramp on purity with the reflux ratio has no converged switch (made
    up: no purity goal converges)."""
    record, before, lines, before_lines = _with_and_without(
        {"ratio_reach": _needs(3.0), "step_limit": 0.5}, in_order=True
    )
    _no_raise(record, before, lines, before_lines)
    assert record["result"]["pairs_tried"][0]["ramp"]["reached"] is None


def test_g6_a_raise_that_the_time_left_does_not_hold_is_not_made():
    """G6: the time left holds no two writes and two runs once both pairs have stopped
    (made up: short from the first read of the clock after today's last): the call
    stops as today with ``out_of_time`` before the raise, and writes nothing more."""
    reads: list = []
    today = _column(ratio_reach=_needs(3.0))
    before = _call(today, in_order=True, time_left=lambda: reads.append(1) or 1e6)
    n, asked = len(reads), []

    def short_after():
        asked.append(1)
        return 1e6 if len(asked) <= n else 1.0

    made = _column(ratio_reach=_needs(3.0))
    record = _call(made, in_order=True, reflux_raise=True, time_left=short_after)
    error = record["error"]
    assert error["code"] == cs.RAMP_STOPPED and "case_changed" not in error
    late = record["result"]["ramp"]["out_of_time"]
    assert late["before"] == "reflux raise 1 of 4" and late["left_s"] == 1.0
    assert "does not hold reflux raise 1 of 4" in error["problems"][0]
    assert "reflux_raises" not in record["result"]
    assert _normal(_lines(made[-1])) == _normal(_lines(today[-1]))
    assert before["error"]["code"] == cs.RAMP_STOPPED


def test_g7_a_raised_goal_above_the_slots_range_is_not_made():
    """G7: the start goal of the reflux ratio is so high that 1.5 times it lies above
    the slot's range (0.01 to 1000): no raise, the stop of today."""
    high = {**PARAMS, "start_goals": {"reflux_ratio": 700.0, "distillate_rate": 100.0}}
    record, before, lines, before_lines = _with_and_without(
        {"ratio_reach": _never}, params=high, in_order=True
    )
    _no_raise(record, before, lines, before_lines)
    assert "out_of_time" not in record["result"]["ramp"]


def test_g8_where_the_second_pair_passes_no_raise_is_made():
    """G8: the ramp stops on purity with the reflux ratio and passes on purity with the
    distillate rate (the path of whole cs4 and of the two opened sets): no raise."""
    record, before, lines, before_lines = _with_and_without(
        {"ratio_reach": _never, "rate_reach": 1.0}, in_order=True
    )
    _no_raise(record, before, lines, before_lines)
    assert record["ok"] is True
    assert sorted(record["result"]["active_pair"]) == ["distillate_rate", "purity"]


def test_g8b_a_call_whose_first_purity_pair_holds_the_distillate_rate():
    """Item 3 (b): a call whose first purity pair is purity with the distillate rate
    has no pair after it; its ramp stops (made up), and no raise is made."""
    on_rate = {**PARAMS, "final_pair": ON_RATE}
    record, before, lines, before_lines = _with_and_without(
        {"ratio_reach": _needs(3.0)}, params=on_rate, in_order=True
    )
    _no_raise(record, before, lines, before_lines)
    assert record["error"]["code"] == cs.RAMP_STOPPED


def test_g9_through_the_stage_the_long_orders_rule_calls_ask_no_raise(
    long_chain,  # noqa: F811 - the long order tests' fixture
    monkeypatch,
):
    """G9: the long order (parts ``column_start``, ``column_final``,
    ``reaction_closed``) calls the column step without asking for the raise."""
    asked = _keywords(monkeypatch)
    code, out = long_run(long_chain)
    assert code == command.EXIT["ok"]
    assert asked and all(raise_ is False for *_, raise_ in asked)
    assert {"column_start", "column_final", "reaction_closed"} <= {
        part for part, *_ in asked
    }
    assert any(in_order for _, _, in_order, _ in asked)
