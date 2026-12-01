"""Tests of A15's reference point and the ideal-nadir frame of a search
(sketch2sim.optim.engine.reference; point 13 of ``orch_decisions_m_optimizer.md``), on
plain ledger rows in E1's shape."""

from __future__ import annotations

import copy
import dataclasses
import json
import math
from fractions import Fraction

import numpy as np
import pytest

from sketch2sim.optim.engine.reference import (
    A15_MIN_FEASIBLE,
    FRAME_MIN_FEASIBLE,
    REFERENCE_MARGIN,
    Frame,
    ReferencePoint,
    frame_from_rows,
    from_rows,
    minimized,
    objective_value,
    reference_from_rows,
    search_reference,
)
from sketch2sim.optim.engine.space import ObjectiveSpec

OPEX = ObjectiveSpec("opex_MUSD_y")
YIELD = ObjectiveSpec("yield_pct", "max")
BOTH = (OPEX, YIELD)
OP, YI = OPEX.id, YIELD.id
FIRST = "first converged row"


def _row(eval_id, origin="init", opex=None, yld=None, *, slack=1.0, **extra):
    """A row in E1's shape: converged when ``status`` is ok (the default), feasible when
    its one slack is also at or above 0 (``None``: a null slack); a value of None is left
    out of ``metrics``."""
    status, base = extra.pop("status", "ok"), extra.pop("base", "bc-1")
    ok = status == "ok"
    metrics = {k: v for k, v in ((OP, opex), (YI, yld)) if v is not None}
    row = {
        "eval_id": eval_id,
        "base_case_id": base,
        "origin": origin,
        "x": {"a": float(eval_id)},
        "gate": {
            "status": status,
            "failure_label": None if ok else "column_unconverged",
            "slacks": {"dT_min": slack} if ok else None,
            "scaled_slacks": (
                {"dT_min": None if slack is None else slack / 10} if ok else None
            ),
        },
        "metrics": metrics or None,
    }
    row.update(extra)
    return row


def _point(opex, rule, n_rows):
    return ReferencePoint({OP: opex}, rule, n_rows)


def _frame(ideal, nadir, rule, n_rows, flat=()):
    return Frame({OP: ideal}, {OP: nadir}, rule, n_rows, flat)


# OpEx: best 10 (row 1), worst 30 (row 3); yield (max): best 90 (row 2), worst 50 (row 1)
THREE = [
    _row(1, "base", 10.0, 50.0),
    _row(2, "screening", 20.0, 90.0),
    _row(3, "init", 30.0, 70.0),
]
NON_VALUES = (None, True, False, np.True_, "1.0", 1j, math.nan, math.inf, -math.inf)


def test_the_constants() -> None:
    from sketch2sim.optim.evaluator import REFERENCE_MIN_FEASIBLE

    assert A15_MIN_FEASIBLE == REFERENCE_MIN_FEASIBLE == 10
    assert FRAME_MIN_FEASIBLE == 2
    assert REFERENCE_MARGIN == 0.1


@pytest.mark.parametrize(
    "value", [2.5, -7.25, 0, 3, Fraction(1, 4), np.float64(1.5), np.int64(4)]
)
def test_objective_value_is_a_finite_real_number_as_a_float(value) -> None:
    found = objective_value({"metrics": {"f": value}}, "f")
    assert found == value
    assert type(found) is float


@pytest.mark.parametrize(
    "row",
    [{"metrics": {"f": v}} for v in NON_VALUES]
    + [
        {"metrics": {"g": 1.0}},
        {"metrics": {}},
        {"metrics": None},
        {"eval_id": 1},
        {"metrics": [("f", 1.0)]},
        None,
        [("metrics", {"f": 1.0})],
    ],
)
def test_objective_value_is_none_for_anything_else(row) -> None:
    assert objective_value(row, "f") is None


def test_objective_value_of_an_int_beyond_float_range_is_none() -> None:
    assert objective_value({"metrics": {"f": 10**400}}, "f") is None


def test_minimized_negates_a_max_objective_only() -> None:
    assert minimized(3.0, OPEX) == 3.0
    assert minimized(-3.0, OPEX) == -3.0
    assert minimized(3.0, YIELD) == -3.0
    assert minimized(-2.0, YIELD) == 2.0
    assert minimized(minimized(0.75, YIELD), YIELD) == 0.75
    assert minimized(5.0, ObjectiveSpec("f")) == 5.0  # "min" is the default


def test_the_point_is_the_worst_value_plus_a_tenth_of_the_range() -> None:
    # OpEx: 30 + 0.1 x 20; yield: 50 - 0.1 x 40, back in the objective's own unit
    point = reference_from_rows(THREE, BOTH, "converged")
    assert point == ReferencePoint({OP: 32.0, YI: 46.0}, "converged", 3)
    assert reference_from_rows(THREE, [YIELD], "feasible").values == {YI: 46.0}


def test_the_margin_is_additive_for_negative_values() -> None:
    rows = [
        _row(1, "base", -30.0, -20.0),
        _row(2, opex=-10.0, yld=-40.0),
        _row(3, opex=-20.0, yld=-30.0),
    ]
    # OpEx -10 + 2 = -8 lies beyond the worst value, where 1.1 x (-10) would not
    assert reference_from_rows(rows, BOTH, "r").values == {OP: -8.0, YI: -42.0}


@pytest.mark.parametrize("values", [[7.0], [7.0, 7.0, 7.0], [-3.0, -3.0]])
def test_a_range_of_zero_gives_no_margin(values) -> None:
    rows = [_row(k, opex=v, yld=v) for k, v in enumerate(values, 1)]
    point = reference_from_rows(rows, BOTH, "r")
    assert point.values == {OP: values[0], YI: values[0]}
    assert point.n_rows == len(values)


def test_rows_without_a_finite_value_are_skipped() -> None:
    rows = [
        _row(1, "base", 30.0),
        _row(2),
        _row(3, opex=math.nan),
        _row(4, opex=math.inf),
        _row(5, opex=10.0),
    ]
    assert reference_from_rows(rows, [OPEX], "r").values == {OP: 32.0}
    frame = frame_from_rows(rows, [OPEX], "r")
    assert (frame.ideal, frame.nadir, frame.flat) == ({OP: 10.0}, {OP: 30.0}, ())


@pytest.mark.parametrize(
    "rows",
    [
        [],
        [_row(1), _row(2, status="failed")],
        [_row(1, opex=5.0), _row(2, opex=6.0)],  # no yield on any row
    ],
    ids=["no rows", "no metrics", "one objective missing"],
)
def test_no_point_and_no_frame_when_an_objective_has_no_value(rows) -> None:
    assert reference_from_rows(rows, BOTH, "r") is None
    assert frame_from_rows(rows, BOTH, "r") is None


def test_the_frame_is_the_ideal_and_the_nadir_in_own_units() -> None:
    frame = frame_from_rows(THREE, BOTH, "feasible")
    assert frame == Frame({OP: 10.0, YI: 90.0}, {OP: 30.0, YI: 50.0}, "feasible", 3, ())


def test_normalize_is_0_at_the_ideal_and_1_at_the_nadir_in_both_directions() -> None:
    frame = frame_from_rows(THREE, BOTH, "r")
    got = [frame.normalize(v, OPEX) for v in (10.0, 30.0, 20.0, 0.0, 50.0)]
    assert got == [0.0, 1.0, 0.5, -0.5, 2.0]
    # max: lower is better too, so a higher yield gives a lower number
    got = [frame.normalize(v, YIELD) for v in (90.0, 50.0, 80.0, 100.0, 30.0)]
    assert got == [0.0, 1.0, 0.25, -0.25, 1.5]


def test_a_flat_objective_is_named_and_shifted_only() -> None:
    rows = [_row(1, opex=7.0, yld=60.0), _row(2, opex=7.0, yld=80.0)]
    assert frame_from_rows(rows, BOTH, "r").flat == (OP,)
    frame = frame_from_rows([_row(1, opex=7.0, yld=80.0)] * 2, BOTH, "r")
    assert frame.flat == (OP, YI)
    assert [frame.normalize(v, OPEX) for v in (7.0, 9.0, 5.0)] == [0.0, 2.0, -2.0]
    assert [frame.normalize(v, YIELD) for v in (80.0, 85.0, 70.0)] == [0.0, -5.0, 10.0]
    # divisor 1 also for a frame built with a zero span, or with a range it names flat
    assert Frame({OP: 2.0}, {OP: 2.0}, "r", 1).normalize(5.0, OPEX) == 3.0
    assert Frame({OP: 0.0}, {OP: 4.0}, "r", 2, (OP,)).normalize(2.0, OPEX) == 2.0


def test_as_json_and_frozen() -> None:
    point = reference_from_rows(THREE, BOTH, "converged")
    rows = [_row(1, opex=7.0, yld=60.0), _row(2, opex=7.0, yld=80.0)]
    frame = frame_from_rows(rows, BOTH, "feasible")
    assert point.as_json() == {
        "values": {OP: 32.0, YI: 46.0},
        "rule": "converged",
        "n_rows": 3,
    }
    assert frame.as_json() == {
        "ideal": {OP: 7.0, YI: 80.0},
        "nadir": {OP: 7.0, YI: 60.0},
        "rule": "feasible",
        "n_rows": 2,
        "flat": [OP],
    }
    json.dumps([point.as_json(), frame.as_json()], allow_nan=False)
    point.as_json()["values"][OP] = 0.0
    frame.as_json()["ideal"][OP] = 0.0
    assert point.values[OP] == 32.0 and frame.ideal[OP] == 7.0
    with pytest.raises(dataclasses.FrozenInstanceError):
        point.rule = "feasible"
    with pytest.raises(dataclasses.FrozenInstanceError):
        frame.flat = ()


def _feasible_twelve():
    """The base row and 11 rows of phases 0 and 1, all feasible: OpEx 20 to 120."""
    values = [50.0, 20.0, 120.0, 30.0, 40.0, 60.0, 70.0, 80.0, 90.0, 100.0, 110.0, 50.0]
    origins = ["base"] + ["screening"] * 8 + ["init"] * 3
    return [_row(k, o, v) for k, (o, v) in enumerate(zip(origins, values), 1)]


NOISE = [
    _row(13, "init", 1000.0, slack=-1.0),  # converged, infeasible
    _row(14, "screening", 500.0, slack=None),  # converged, a null slack
    _row(15, "screening", -777.0, status="failed"),
    _row(16, "eps_pair", -1000.0, verifies=1),
    _row(17, "init", -9999.0, base="bc-2"),
    _row(18, "backbone", -500.0),
    _row(19, "init", 2000.0),  # after the first backbone row
    _row(20, "drift_check", -500.0, verifies=18),
]


def test_ten_or_more_feasible_rows_set_the_point_and_the_frame() -> None:
    point, frame = search_reference(_feasible_twelve() + NOISE, "bc-1", [OPEX])
    assert point == _point(130.0, "feasible", 12)  # 120 + 0.1 x 100
    assert frame == _frame(20.0, 120.0, "feasible", 12)


def test_below_ten_feasible_rows_the_converged_rows_set_the_point() -> None:
    rows = [
        _row(1, "base", 40.0),
        _row(2, "screening", 30.0),
        _row(3, "screening", 100.0, slack=-0.5),
        _row(4, "screening", 0.0, slack=None),
        _row(5, "screening", -777.0, status="failed"),
        _row(6, "init", 60.0),
        _row(7, "eps_pair", -1000.0, verifies=1),
        _row(8, "densify", -50.0),
        _row(9, "init", -2000.0),
    ]
    point, frame = search_reference(rows, "bc-1", [OPEX])
    # the converged rows 1, 2, 3, 4 and 6: 100 + 0.1 x 100
    assert point == _point(110.0, "converged", 5)
    # three of them (1, 2 and 6) are feasible: the frame is theirs
    assert frame == _frame(30.0, 60.0, "feasible", 3)


@pytest.mark.parametrize(
    ("n", "extra", "point", "frame"),
    [
        (10, True, _point(110.0, "feasible", 10), _frame(0.0, 100.0, "feasible", 10)),
        (9, True, _point(1100.0, "converged", 10), _frame(0.0, 100.0, "feasible", 9)),
        # nine rows, every one feasible: still fewer than ten, so the converged rule
        (9, False, _point(110.0, "converged", 9), _frame(0.0, 100.0, "feasible", 9)),
    ],
)
def test_the_point_rule_turns_at_ten_feasible_rows(n, extra, point, frame) -> None:
    values = [0.0, 100.0] + [50.0] * (n - 2)  # n feasible rows
    rows = [_row(1, "base", values[0])]
    rows += [_row(k, "screening", v) for k, v in enumerate(values[1:], 2)]
    if extra:  # one more converged row, infeasible
        rows.append(_row(n + 1, "init", 1000.0, slack=-1.0))
    assert search_reference(rows, "bc-1", [OPEX]) == (point, frame)


@pytest.mark.parametrize(
    ("slacks", "frame"),
    [
        ((1.0, 0.0, -1.0), _frame(10.0, 30.0, "feasible", 2)),  # a slack of 0 is met
        ((1.0, -1.0, -1.0), _frame(10.0, 110.0, "converged", 3)),
        ((-1.0, -1.0, -1.0), _frame(10.0, 110.0, "converged", 3)),
        ((1.0, None, -1.0), _frame(10.0, 110.0, "converged", 3)),  # null: not feasible
    ],
)
def test_the_frame_takes_the_converged_rows_below_two_feasible(slacks, frame) -> None:
    origins, values = ("base", "screening", "init"), (10.0, 30.0, 110.0)
    rows = [
        _row(k, o, v, slack=s)
        for k, (o, v, s) in enumerate(zip(origins, values, slacks), 1)
    ]
    rows.append(_row(4, "screening", status="failed"))
    point, found = search_reference(rows, "bc-1", [OPEX])
    assert point == _point(120.0, "converged", 3)
    assert found == frame


@pytest.mark.parametrize(
    "extra",
    [
        [_row(4, "densify", 1000.0)],
        [_row(4, "densify", 15.0), _row(5, "init", 1000.0), _row(6, "screening", -1e3)],
        [_row(4, "eps_pair", 1000.0, verifies=1)],
        [_row(4, "verify", -1000.0, verifies=3)],
        [_row(4, "drift_check", 1000.0, verifies=1)],
        [_row(4, "init", 1000.0, base="bc-2"), _row(5, "base", -1e3, base="bc-2")],
        [_row(4, "screening", -1000.0, status="failed")],
    ],
    ids=[
        "densify",
        "after densify",
        "eps_pair",
        "verify",
        "drift_check",
        "bc-2",
        "failed",
    ],
)
def test_rows_outside_the_row_set_are_left_out(extra) -> None:
    point, frame = search_reference(THREE + extra, "bc-1", [OPEX])
    assert point == _point(32.0, "converged", 3)
    assert frame == _frame(10.0, 30.0, "feasible", 3)


def test_the_row_set_of_another_base_case() -> None:
    # bc-2's rows are bc-1's with OpEx negated; bc-1's rows are left out
    rows = [
        _row(k, r["origin"], -r["metrics"][OP], base="bc-2")
        for k, r in enumerate(THREE, 4)
    ]
    point, frame = search_reference(THREE + rows, "bc-2", [OPEX])
    assert point == _point(-8.0, "converged", 3)  # -10 + 0.1 x 20
    assert frame == _frame(-30.0, -10.0, "feasible", 3)


def test_search_reference_is_component_wise_in_both_directions() -> None:
    point, frame = search_reference(THREE, "bc-1", BOTH)
    assert point == ReferencePoint({OP: 32.0, YI: 46.0}, "converged", 3)
    assert frame == Frame({OP: 10.0, YI: 90.0}, {OP: 30.0, YI: 50.0}, "feasible", 3)
    # an objective that no row carries: neither
    missing = [OPEX, ObjectiveSpec("co2e_kg_t")]
    assert search_reference(THREE, "bc-1", missing) == (None, None)


@pytest.mark.parametrize(
    "rows",
    [
        [],
        [
            _row(1, "base", 10.0, status="failed"),
            _row(2, "screening", 20.0, status="failed"),
            _row(3, "densify", 30.0),
            _row(4, "init", 40.0, base="bc-2"),
        ],
        [_row(1, "base", 10.0, base="bc-2"), _row(2, "init", 20.0, base="bc-2")],
        [_row(1, "base"), _row(2, "init")],  # converged, but no row carries OpEx
    ],
    ids=["empty", "none converged", "another base case", "no value"],
)
def test_no_converged_row_gives_no_point_and_no_frame(rows) -> None:
    assert search_reference(rows, "bc-1", [OPEX]) == (None, None)


def test_search_reference_and_from_rows_change_no_row() -> None:
    rows = _feasible_twelve() + NOISE
    before = copy.deepcopy(rows)
    search_reference(rows, "bc-1", BOTH)
    search_reference(rows, "bc-1", [OPEX])
    from_rows(rows[0], [OPEX])
    assert rows == before


@pytest.mark.parametrize(
    "raw,scaled",
    [
        ({}, {}),
        ({"outlet": 1}, {}),
        ({}, {"outlet": 1}),
        ({"outlet": None}, {"outlet": 1}),
        ({"outlet": 0}, {"outlet": 0.5}),
        ({"outlet": 2}, {"outlet": -1}),
        ({"outlet": -5e-324}, {"outlet": -0.0}),
        ({"outlet": -1}, {"outlet": -0.1}),
    ],
)
def test_canonical_outlet_excludes_outlier_from_a15_and_b5(raw, scaled):
    rows = [
        _row(i, "base" if i == 1 else "init", 2.0 if i % 2 else 3.0)
        for i in range(1, 21)
    ]
    for row in rows:
        row["gate"].update(slacks={"outlet": 1.0}, scaled_slacks={"outlet": 1.0})
    outlier = _row(21, opex=1000.0)
    outlier["gate"].update(slacks=raw, scaled_slacks=scaled)
    point, frame = search_reference(
        [*rows, outlier], "bc-1", [OPEX], required_slacks=("outlet",)
    )
    assert point == _point(3.1, "feasible", 20)
    assert frame == _frame(2.0, 3.0, "feasible", 20)


@pytest.mark.parametrize(
    "n,frame_pool", [(1, "converged"), (2, "feasible"), (9, "feasible")]
)
def test_incomplete_measurements_keep_a15_and_b5_converged_fallback_distinct(
    n, frame_pool
):
    good = [_row(i + 1, opex=float(i)) for i in range(n)]
    high = _row(n + 1, opex=1000.0)
    high["gate"].update(slacks={}, scaled_slacks={})
    point, frame = search_reference(
        [*good, high], "bc-1", [OPEX], required_slacks=("dT_min",)
    )
    assert point == _point(1100.0, "converged", n + 1)
    assert frame.rule == frame_pool
    assert frame.nadir[OP] == (1000.0 if n == 1 else n - 1)


def test_explicit_empty_canonical_gate_accepts_measured_no_outlet_and_whole_vectors_only():
    data = [
        _row(1, "base", 2.0, 90.0),
        _row(2, opex=3.0, yld=70.0),
        _row(3, opex=1000.0),
    ]
    for row in data:
        row["gate"].update(slacks={}, scaled_slacks={})
    point, frame = search_reference(data, "bc-1", BOTH, required_slacks=())
    assert point.n_rows == frame.n_rows == 2 and frame.rule == "feasible"
    assert point.values == {OP: 3.1, YI: 68.0}
    assert frame.ideal == {OP: 2.0, YI: 90.0}


def test_from_rows_sets_both_from_one_row() -> None:
    # converged but infeasible: the rule is the first converged row, not the first feasible
    point, frame = from_rows(_row(30, "densify", 12.0, 80.0, slack=-2.0), BOTH)
    values = {OP: 12.0, YI: 80.0}
    assert point == ReferencePoint(values, FIRST, 1)
    assert frame == Frame(values, values, FIRST, 1, (OP, YI))
    assert frame.normalize(12.0, OPEX) == 0.0
    assert frame.normalize(15.0, OPEX) == 3.0
    assert frame.normalize(90.0, YIELD) == -10.0
    # a range of 0: no margin, also on a negative OpEx
    point, frame = from_rows(_row(31, "densify", -4.5), [OPEX])
    assert point == _point(-4.5, FIRST, 1)
    assert frame == _frame(-4.5, -4.5, FIRST, 1, (OP,))


@pytest.mark.parametrize(
    "row",
    [
        _row(30, "densify", status="failed"),
        _row(30, "densify"),
        _row(30, "densify", 12.0),
    ],
    ids=["failed", "no metrics", "no yield"],
)
def test_from_rows_without_every_objective_sets_neither(row) -> None:
    assert from_rows(row, BOTH) == (None, None)
