"""Tests of phase 0's screening (sketch2sim.optim.engine.screening): the elementary
effects, mu*, the normalization, the screening metrics and W8's ``one_signed`` (point 6
(b) and (c) of ``orch_decisions_m_optimizer.md``), on hand-built Morris trajectories and
plain rows in E1's shape whose metrics are known functions, so every effect is exact."""

from __future__ import annotations

import copy
import dataclasses
import math

import numpy as np
import pytest

from sketch2sim.optim.engine.designs import MORRIS_DELTA, Trajectory
from sketch2sim.optim.engine.rows import RowError
from sketch2sim.optim.engine.screening import (
    PURITY_METRIC,
    RECORDED_EXTRAS,
    SCREENING_METRICS,
    Metric,
    ScreeningError,
    ScreeningResult,
    metric_value,
    one_signed,
    screen,
    screening_metrics,
)
from sketch2sim.optim.engine.space import ObjectiveSpec

CAPEX, OPEX, CO2E, ENERGY = "capex_MUSD", "opex_MUSD_y", "co2e_kg_t", "energy_GJ_t"
IDS = ("a", "b", "c")
COEF = {  # per variable a, b, c: the metric's effect on it, in every trajectory
    CAPEX: (3.0, -2.0, 0.5),
    OPEX: (1.5, 4.0, -1.0),
    CO2E: (0.25, 0.75, -6.0),
}
OBJECTIVES = tuple(ObjectiveSpec(m) for m in COEF)
RANKED = tuple(Metric(m) for m in COEF)
NULL = "null on every converged screening row"
FLAT = "its range over the converged screening rows is 0"


def _trajectory(start, moves):
    """Grid levels 0..3 (u = level / 3); each move (index, +1 or -1) is two levels, so
    every point lies on {0, 1/3, 2/3, 1} and every step is +-2/3."""
    levels = [list(start)]
    for i, sign in moves:
        levels.append(list(levels[-1]))
        levels[-1][i] += 2 * sign
    assert all(0 <= level <= 3 for point in levels for level in point)
    return Trajectory(np.array(levels, dtype=float) / 3.0, tuple(i for i, _ in moves))


FOUR = (  # each variable is raised in two trajectories and lowered in the other two
    _trajectory((0, 1, 2), ((0, 1), (1, 1), (2, -1))),
    _trajectory((3, 3, 0), ((2, 1), (0, -1), (1, -1))),
    _trajectory((1, 0, 1), ((1, 1), (2, 1), (0, 1))),
    _trajectory((2, 2, 3), ((0, -1), (2, -1), (1, -1))),
)


def _linear(u):
    return {m: 10.0 + math.fsum(c * x for c, x in zip(cs, u)) for m, cs in COEF.items()}


def _row(eval_id, metrics, scaled=None):
    """A converged screening row in E1's shape; its unscaled slacks are 1000 x the
    scaled ones, which the screening never reads."""
    slacks = scaled and {k: None if v is None else 1e3 * v for k, v in scaled.items()}
    gate = dict(status="ok", failure_label=None, slacks=slacks, scaled_slacks=scaled)
    row = dict(eval_id=eval_id, base_case_id="bc-1", origin="screening", x={})
    return {**row, "gate": gate, "metrics": metrics}


def _fail(row):
    """Stage 1 failed; the row keeps its values, to show a failure is never a value."""
    row["gate"].update(status="failed", failure_label="column_unconverged")


def _rows(trajectories, metrics_of=_linear, scaled_of=lambda u: None):
    """The rows of every trajectory's points, numbered 1, 2, ... in order."""
    ids = iter(range(1, 1000))
    return [
        [_row(next(ids), metrics_of(u), scaled_of(u)) for u in t.points.tolist()]
        for t in trajectories
    ]


def _span(trajectories, metric, failed=()):
    """max - min of a linear metric over the points whose rows converged."""
    values = [
        _linear(p)[metric]
        for j, t in enumerate(trajectories)
        for k, p in enumerate(t.points)
        if (j, k) not in failed
    ]
    return max(values) - min(values)


def _result(effects):
    """A result of one variable "v" with the given effects (one per trajectory)."""
    r, e = len(next(iter(effects.values()))), {"v": {}}
    head = dict(r=r, variables=("v",), metrics=(), usable=(), skipped={}, ranges={})
    tail = dict(effects={"v": effects}, survived={"v": r}, mu_star=e, normalized=e)
    return ScreeningResult(**head, **tail, score={"v": None}, trajectory_eval_ids=())


def test_the_effects_of_a_linear_metric_are_its_coefficients_either_way() -> None:
    assert MORRIS_DELTA == pytest.approx(2 / 3)
    for k in range(3):  # the premise: each variable is raised and lowered
        ups = {t.step_is_up(s) for t in FOUR for s, i in enumerate(t.moved) if i == k}
        assert ups == {True, False}
    rows = _rows(FOUR)
    before = copy.deepcopy(rows)
    result = screen(list(FOUR), rows, list(IDS), list(RANKED))
    assert rows == before  # the screening changes no row
    assert (result.r, result.variables, result.metrics) == (4, IDS, RANKED)
    eval_ids = tuple(tuple(range(k, k + 4)) for k in (1, 5, 9, 13))
    assert result.trajectory_eval_ids == eval_ids
    spans = {m: _span(FOUR, m) for m in COEF}
    assert result.usable == tuple(COEF) and result.skipped == {}
    assert result.ranges == pytest.approx(spans)
    for i, v in enumerate(IDS):
        assert result.survived[v] == 4 and not result.undersampled(v)
        for m, coef in COEF.items():
            assert result.effects[v][m] == pytest.approx((coef[i],) * 4)
            assert result.mu_star[v][m] == pytest.approx(abs(coef[i]))
            assert result.normalized[v][m] == pytest.approx(abs(coef[i]) / spans[m])
        best = max(abs(coef[i]) / spans[m] for m, coef in COEF.items())
        assert result.score[v] == pytest.approx(best)  # the largest normalized mu*


# d = 1, r = 3: u is raised from 0 to 2/3, lowered from 1 to 1/3, raised from 1/3 to 1
ONE = tuple(_trajectory((s,), ((0, d),)) for s, d in ((0, 1), (3, -1), (1, 1)))
VALUES = (  # (m, n) at the two points of each: effects of m -3, +9, +3 (high - low)
    ((4.0, 0.0), (2.0, 0.5)),
    ((7.0, 1.0), (1.0, 0.0)),
    ((0.0, 0.25), (2.0, 0.75)),
)
MN = (Metric("m"), Metric("n"))


def _one_rows():
    ids = iter(range(1, 7))
    return [[_row(next(ids), {"m": m, "n": n}) for m, n in pair] for pair in VALUES]


def test_effects_mu_star_and_the_range_over_the_converged_rows() -> None:
    rows = _one_rows()
    result = screen(ONE, rows, ("v",), MN)
    assert result.effects["v"]["m"] == pytest.approx((-3.0, 9.0, 3.0))
    assert result.effects["v"]["n"] == pytest.approx((0.75, 1.5, 0.75))
    assert result.mu_star["v"] == pytest.approx({"m": 5.0, "n": 1.0})  # mean |effect|
    assert result.ranges == pytest.approx({"m": 7.0, "n": 1.0})
    assert result.normalized["v"] == pytest.approx({"m": 5.0 / 7.0, "n": 1.0})
    assert result.score["v"] == pytest.approx(1.0)
    rows[2][1]["metrics"] = {"m": 100.0, "n": -100.0}
    _fail(rows[2][1])  # drops the third effect; its value leaves the range
    result = screen(ONE, rows, ("v",), MN)
    assert result.effects["v"]["m"] == pytest.approx((-3.0, 9.0, None))
    assert result.effects["v"]["n"] == pytest.approx((0.75, 1.5, None))
    assert result.survived["v"] == 2 and not result.undersampled("v")
    assert result.mu_star["v"] == pytest.approx({"m": 6.0, "n": 1.125})
    # the converged row of the dropped effect (m = 0.0) stays in the range
    assert result.ranges == pytest.approx({"m": 7.0, "n": 1.0})
    assert result.normalized["v"] == pytest.approx({"m": 6.0 / 7.0, "n": 1.125})
    assert result.score["v"] == pytest.approx(1.125)
    _fail(rows[1][0])  # the high point of the lowering step (m 7.0, n 1.0)
    result = screen(ONE, rows, ("v",), MN)
    assert result.survived["v"] == 1 and result.undersampled("v")  # 1 < 3 / 2
    assert result.mu_star["v"] == pytest.approx({"m": 3.0, "n": 0.75})
    assert result.ranges == pytest.approx({"m": 4.0, "n": 0.5})
    assert result.score["v"] == pytest.approx(1.5)


def test_failed_endpoints_drop_the_effects_of_their_steps_only() -> None:
    rows = _rows(FOUR)
    failed = ((0, 1), (1, 3), (2, 0))  # T0's row 1 ends a's step, starts b's; then b's
    for j, k in failed:
        rows[j][k]["metrics"] = dict.fromkeys(COEF, 1e9)
        _fail(rows[j][k])
    result = screen(FOUR, rows, IDS, RANKED)
    assert result.survived == {"a": 3, "b": 1, "c": 4}
    assert [result.undersampled(v) for v in IDS] == [False, True, False]
    for m, coef in COEF.items():
        assert result.effects["a"][m] == pytest.approx((None, *(coef[0],) * 3))
        assert result.effects["b"][m] == pytest.approx((None, None, None, coef[1]))
        assert result.effects["c"][m] == pytest.approx((coef[2],) * 4)
        assert result.mu_star["b"][m] == pytest.approx(abs(coef[1]))
        assert result.ranges[m] == pytest.approx(_span(FOUR, m, failed))
    for row in (row for these in rows for row in these):
        _fail(row)
    result = screen(FOUR, rows, IDS, RANKED)  # every row failed
    assert result.usable == () and result.ranges == {}
    assert result.skipped == dict.fromkeys(COEF, NULL)
    assert result.survived == dict.fromkeys(IDS, 0)
    assert all(result.undersampled(v) for v in IDS)
    assert all(result.score[v] is None and result.normalized[v] == {} for v in IDS)
    assert all(mu is None for v in IDS for mu in result.mu_star[v].values())


def test_a_null_metric_at_an_endpoint_gives_no_value_but_the_effect_survives() -> None:
    rows = _rows(FOUR)
    rows[0][2]["metrics"][CAPEX] = None  # ends T0's step of b, starts c's
    del rows[3][0]["metrics"][OPEX]  # starts T3's step of a
    rows[1][1]["metrics"][CO2E] = math.nan  # ends T1's step of c, starts a's
    result = screen(FOUR, rows, IDS, RANKED)
    assert result.survived == {"a": 4, "b": 4, "c": 4}
    assert result.effects["b"][CAPEX] == pytest.approx((None, -2.0, -2.0, -2.0))
    for v, m, j in (("c", CAPEX, 0), ("a", OPEX, 3), ("c", CO2E, 1), ("a", CO2E, 1)):
        assert result.effects[v][m][j] is None
    assert result.effects["b"][OPEX][0] == pytest.approx(4.0)  # the other metrics stay
    assert result.mu_star["b"][CAPEX] == pytest.approx(2.0)  # over the three left


def test_a_metric_null_on_every_converged_row_and_a_flat_one_are_skipped() -> None:
    rows = _rows(FOUR, lambda u: {**_linear(u), PURITY_METRIC: 0.995})
    rows[3][3]["metrics"][ENERGY] = 5.9
    _fail(rows[3][3])  # a value on a failed row does not make the metric usable
    metrics = (Metric(CAPEX), Metric(ENERGY), Metric(PURITY_METRIC), Metric(OPEX))
    result = screen(FOUR, rows, IDS, metrics)
    assert result.usable == (CAPEX, OPEX)
    assert result.skipped == {ENERGY: NULL, PURITY_METRIC: FLAT}
    assert set(result.ranges) == {CAPEX, OPEX, PURITY_METRIC}
    assert result.ranges[PURITY_METRIC] == 0.0
    spans = {m: _span(FOUR, m, ((3, 3),)) for m in (CAPEX, OPEX)}
    for i, v in enumerate(IDS):
        assert set(result.normalized[v]) == {CAPEX, OPEX}
        assert result.mu_star[v][ENERGY] is None
        assert result.mu_star[v][PURITY_METRIC] == 0.0
        best = max(abs(COEF[m][i]) / spans[m] for m in spans)
        assert result.score[v] == pytest.approx(best)


def test_extras_get_effects_and_mu_star_but_never_rank() -> None:
    assert RECORDED_EXTRAS == ("recovery", "co2e_annual_t_y")
    assert not set(RECORDED_EXTRAS) & set(SCREENING_METRICS)
    rows = _rows(FOUR, lambda u: {**_linear(u), "recovery": 1e3 * u[2]})
    plain = screen(FOUR, rows, IDS, RANKED[:2])
    extras = [Metric(m) for m in RECORDED_EXTRAS] + [Metric(CAPEX), Metric(CO2E)]
    result = screen(FOUR, rows, IDS, RANKED[:2], extras)
    assert result.metrics == RANKED[:2] and result.usable == plain.usable
    assert result.skipped == {} and set(result.ranges) == {CAPEX, OPEX}
    assert result.normalized == plain.normalized and result.score == plain.score
    assert result.mu_star["c"]["recovery"] == pytest.approx(1e3)  # would outrank all
    assert result.mu_star["a"]["co2e_annual_t_y"] is None  # null on every row
    assert result.effects["c"][CO2E] == pytest.approx((-6.0,) * 4)
    assert result.effects["a"][CAPEX] == plain.effects["a"][CAPEX]
    unranked = screen(FOUR, rows, IDS, (), extras)
    assert unranked.usable == () and set(unranked.score.values()) == {None}
    assert unranked.mu_star["c"]["recovery"] == pytest.approx(1e3)


def test_the_purity_min_slack_is_screened_from_the_scaled_slacks() -> None:
    def scaled(u):  # c moves no metric at all
        return {"pur_min": 0.5 - 0.25 * u[0]}

    def values(u):  # with a flat decoy "pur_min" in metrics
        return {CAPEX: 1.0 + u[1], PURITY_METRIC: 0.99 + 0.001 * u[0], "pur_min": -9.0}

    slack = Metric("pur_min", slack=True)
    metrics = screening_metrics("pur_min", (CAPEX, PURITY_METRIC))
    assert metrics == (Metric(CAPEX), Metric(PURITY_METRIC), slack)
    extra = [Metric("pur_min")]  # an extra of a ranked id: the ranked one is screened
    result = screen(FOUR, _rows(FOUR, values, scaled), IDS, metrics, extra)
    assert result.usable == (CAPEX, PURITY_METRIC, "pur_min")
    assert result.effects["a"]["pur_min"] == pytest.approx((-0.25,) * 4)
    assert result.ranges["pur_min"] == pytest.approx(0.25)  # u of a spans [0, 1]
    assert result.mu_star["a"][PURITY_METRIC] == pytest.approx(0.001)
    assert result.normalized["a"]["pur_min"] == pytest.approx(1.0)
    assert result.mu_star["c"] == dict.fromkeys(result.usable, 0.0)
    assert result.score["c"] == 0.0  # a variable without effect scores 0, not None


def test_the_screening_metrics_leave_out_a_pinned_purity() -> None:
    assert SCREENING_METRICS == (CAPEX, OPEX, CO2E, ENERGY, PURITY_METRIC)
    four = tuple(Metric(m) for m in (CAPEX, OPEX, CO2E, ENERGY))
    assert screening_metrics(None) == four
    slack = Metric("purity_min_T101", slack=True)
    assert screening_metrics(slack.id) == (*four, Metric(PURITY_METRIC), slack)
    assert screening_metrics(None, ("f", PURITY_METRIC)) == (Metric("f"),)
    assert screening_metrics("s", ("f",)) == (Metric("f"), Metric("s", slack=True))
    assert screening_metrics(None, ()) == ()


@pytest.mark.parametrize(
    ("purity_min", "ids"),
    [
        (None, (CAPEX, OPEX, CAPEX)),
        ("s", ("f", "f")),
        (CAPEX, SCREENING_METRICS),  # the slack's id is a metric's id
        (PURITY_METRIC, SCREENING_METRICS),  # unpinned: the slack repeats purity
    ],
)
def test_repeated_screening_metrics_are_refused(purity_min, ids) -> None:
    with pytest.raises(ScreeningError, match="repeat"):
        screening_metrics(purity_min, ids)


def test_a_repeated_purity_is_refused_where_it_is_pinned_too() -> None:
    with pytest.raises(ScreeningError, match="repeat"):
        screening_metrics(None, (CAPEX, PURITY_METRIC, PURITY_METRIC))


def test_metric_value_of_converged_failed_and_null_rows() -> None:
    metrics = {CAPEX: 3, OPEX: None, CO2E: True, ENERGY: math.inf, PURITY_METRIC: "1"}
    row = _row(1, metrics, {"s": -0.25, "t": None, "u": math.nan})
    value = metric_value(row, Metric(CAPEX))
    assert value == 3.0 and isinstance(value, float)
    for m in (OPEX, CO2E, ENERGY, PURITY_METRIC, "absent", "s"):
        assert metric_value(row, Metric(m)) is None  # "s" is no key of metrics
    assert metric_value(row, Metric("s", slack=True)) == -0.25  # scaled, not -250
    for s in ("t", "u", "absent", CAPEX):
        assert metric_value(row, Metric(s, slack=True)) is None
    _fail(row)
    assert metric_value(row, Metric(CAPEX)) is None
    assert metric_value(row, Metric("s", slack=True)) is None
    assert metric_value(_row(2, None), Metric(CAPEX)) is None
    assert metric_value(_row(3, {CAPEX: 1.0}), Metric("s", slack=True)) is None
    rows = _rows(FOUR)
    del rows[2][1]["gate"]  # a row without a gate record is refused
    with pytest.raises(RowError):
        metric_value(rows[2][1], Metric(CAPEX))
    with pytest.raises(RowError):
        screen(FOUR, rows, IDS, RANKED)


def test_one_signed_through_the_screening() -> None:
    rows = _rows(FOUR)
    result = screen(FOUR, rows, IDS, RANKED)
    assert one_signed(result, "a", OBJECTIVES) == (True, None)  # 3, 1.5, 0.25
    assert one_signed(result, "b", OBJECTIVES) == (False, None)  # -2, 4, 0.75
    assert one_signed(result, "c", OBJECTIVES) == (False, None)  # 0.5, -1, -6
    capex_max = (ObjectiveSpec(CAPEX, "max"), *OBJECTIVES[1:])
    assert one_signed(result, "b", capex_max) == (True, None)  # minimized: 2, 4, 0.75
    assert one_signed(result, "a", capex_max) == (False, None)
    other = (*OBJECTIVES[:2], ObjectiveSpec("tac_MUSD_y"))  # no effect recorded
    assert one_signed(result, "a", other) == (None, "not evaluated: tac_MUSD_y missing")
    rows[1][1]["metrics"][OPEX] = None  # ends T1's step of c, starts a's
    _fail(rows[3][3])  # ends T3's step of b: no objective has an effect of b there
    extras = [Metric(m) for m in COEF]  # the objectives, not ranked
    result = screen(FOUR, rows, IDS, (Metric(ENERGY),), extras)
    opex_missing = (None, f"not evaluated: {OPEX} missing")
    assert one_signed(result, "a", OBJECTIVES) == opex_missing  # else True
    assert one_signed(result, "c", OBJECTIVES) == opex_missing  # else False
    all_three = f"not evaluated: {CAPEX}, {OPEX}, {CO2E} missing"
    assert one_signed(result, "b", OBJECTIVES) == (None, all_three)


@pytest.mark.parametrize(
    ("effects", "directions", "expected"),
    [
        (((1.0, 2.0), (0.5, 3.0), (4.0, 1e-9)), "min min min", True),
        (((-1.0, -2.0), (-0.5, -3.0), (-4.0, -1e-9)), "min min min", True),
        # a sign that changes between trajectories, objectives that disagree, a 0
        (((1.0, -2.0), (0.5, 3.0), (4.0, 1.0)), "min min min", False),
        (((1.0, 2.0), (-0.5, -3.0), (4.0, 1.0)), "min min min", False),
        (((1.0, 2.0), (0.5, 0.0), (4.0, 1.0)), "min min min", False),
        (((0.0, 0.0), (0.0, 0.0), (0.0, 0.0)), "min min min", False),
        # a max objective is read in the minimization convention
        (((1.0, 2.0), (0.5, 3.0), (-1.0, -0.25)), "min min max", True),
        (((1.0, 2.0), (0.5, 3.0), (-1.0, -0.25)), "min min min", False),
        (((1.0, 2.0), (0.5, 3.0), (-1.0, -0.25)), "max max max", False),
    ],
)
def test_one_signed_needs_one_strict_sign_on_all_three(effects, directions, expected):
    objectives = [ObjectiveSpec(m, d) for m, d in zip(COEF, directions.split())]
    result = _result(dict(zip(COEF, effects)))
    assert one_signed(result, "v", objectives) == (expected, None)


def test_one_signed_is_none_with_its_reason_when_not_evaluated() -> None:
    gaps = _result({CAPEX: (1.0, None), OPEX: (2.0, 3.0), CO2E: (None, None)})
    reason = f"not evaluated: {CAPEX}, {CO2E} missing"
    assert one_signed(gaps, "v", OBJECTIVES) == (None, reason)
    mixed = _result({CAPEX: (1.0, 2.0), OPEX: (-2.0, 3.0), CO2E: (4.0, 5.0)})
    other = (*OBJECTIVES[:2], ObjectiveSpec("tac_MUSD_y"))  # missing comes first
    assert one_signed(mixed, "v", other) == (None, "not evaluated: tac_MUSD_y missing")
    # fewer than three objectives: never evaluated, one sign on those present or not
    for objectives in ((OBJECTIVES[0], OBJECTIVES[2]), (OBJECTIVES[0],)):
        value, reason = one_signed(mixed, "v", objectives)
        assert value is None
        assert reason.startswith("not evaluated: ") and reason.endswith(" missing")
    value, reason = one_signed(gaps, "v", OBJECTIVES[:2])
    assert value is None and CAPEX in reason
    value, reason = one_signed(mixed, "v", (*OBJECTIVES, ObjectiveSpec(ENERGY)))
    assert value is None and reason.startswith("not evaluated: ")  # four objectives


@pytest.mark.parametrize(
    ("r", "survived", "under"),
    [(1, 0, True), (1, 1, False), (3, 1, True), (3, 2, False), (4, 1, True)]
    + [(4, 2, False), (5, 2, True), (5, 3, False)],
)
def test_undersampled_is_fewer_than_half_of_r(r, survived, under) -> None:
    result = dataclasses.replace(_result({"m": (1.0,) * r}), survived={"v": survived})
    assert result.undersampled("v") is under


_R = _rows(FOUR)


@pytest.mark.parametrize(
    ("trajectories", "rows", "variables"),
    [
        ((), (), IDS),
        (FOUR, _R[:3], IDS),
        (FOUR[:3], _R, IDS),
        (FOUR, _R, IDS[:2]),
        (FOUR, _R, (*IDS, "d")),
        (FOUR, [_R[0][:3], *_R[1:]], IDS),
        (FOUR, [[*_R[0], _R[1][0]], *_R[1:]], IDS),
    ],
    ids=["none", "3 lists", "3 trajectories", "d 2", "d 4", "short", "long"],
)
def test_mismatched_trajectories_and_rows_are_refused(trajectories, rows, variables):
    with pytest.raises(ScreeningError):
        screen(trajectories, rows, variables, RANKED)


def _two(levels, moved):
    return Trajectory(np.array(levels, dtype=float) / 3.0, moved)


@pytest.mark.parametrize(
    ("trajectory", "variables"),
    [
        (_two([[0, 0], [0, 2], [2, 2]], (0, 1)), ("a", "b")),  # b moves first, not a
        (_two([[0, 0], [2, 0], [0, 0]], (0, 0)), ("a", "b")),  # a moved twice, b never
        (_two([[0, 0], [2, 0], [2, 2]], (0,)), ("a", "b")),  # one step named of two
        (_two([[0, 0], [2, 0], [2, 2]], (0, 1, 0)), ("a", "b")),  # three named of two
        (_two([[0, 0], [1, 0], [1, 1]], (0, 1)), ("a", "b")),  # steps of 1/3, not 2/3
        (_two([[0, 0], [2, 0], [2, 2]], (0, 1)), ("a", "a")),  # a variable named twice
    ],
    ids=["moved wrong", "moved twice", "moved short", "moved long", "step 1/3", "ids"],
)
def test_a_trajectory_that_is_no_morris_one_is_refused(trajectory, variables) -> None:
    rows = _rows([trajectory], lambda u: {CAPEX: 5.0 * u[0] + u[1]})
    with pytest.raises(ScreeningError):
        screen([trajectory], rows, variables, (Metric(CAPEX),))
