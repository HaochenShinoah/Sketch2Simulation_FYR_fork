"""Tests of the trust region of phase 2 (sketch2sim.optim.engine.trust_region): the
counters, the lengths and the collapse, the box, the eligible rows, the centre and B4's
success (point 10 of orch_decisions_m_optimizer.md), on plain rows of E1's shape."""

from __future__ import annotations

import copy
import math

import numpy as np
import pytest

from sketch2sim.optim.engine.hypervolume import plateau
from sketch2sim.optim.engine.reference import Frame, ReferencePoint
from sketch2sim.optim.engine.rows import RowError
from sketch2sim.optim.engine.space import ObjectiveSpec
from sketch2sim.optim.engine.trust_region import (
    ELIGIBLE_ORIGINS,
    EXPANSION_FACTOR,
    INITIAL_LENGTH,
    MAX_LENGTH,
    MIN_LENGTH,
    SHRINK_FACTOR,
    SUCCESS_TOLERANCE,
    Counters,
    DensifyGeometry,
    Incumbent,
    TrustRegion,
    TrustRegionError,
    box,
    choose_centre,
    eligible_rows,
    failure_tolerance,
    incumbent,
    is_success,
)


def test_turbo_constants() -> None:
    assert SUCCESS_TOLERANCE == 3
    assert [failure_tolerance(d) for d in (1, 2, 3, 4, 5, 6, 8)] == [
        4,
        4,
        4,
        4,
        5,
        6,
        8,
    ]


@pytest.mark.parametrize("bad", [0, -1, 1.0, True, "6"])
def test_failure_tolerance_refuses_a_bad_d(bad) -> None:
    with pytest.raises(TrustRegionError):
        failure_tolerance(bad)
    with pytest.raises(TrustRegionError):
        Counters(d=bad)


def test_max_4_d_consecutive_failures_shrink() -> None:
    counters = Counters(d=6)
    assert [counters.record(False) for _ in range(5)] == [None] * 5
    assert counters.record(False) == "shrink"
    assert counters.failures == 0  # counted again from zero
    assert [counters.record(False) for _ in range(6)] == [None] * 5 + ["shrink"]


def test_a_success_breaks_the_run_of_failures() -> None:
    counters = Counters(d=4)
    for _ in range(3):
        counters.record(False)
    assert counters.record(True) is None
    assert counters.failures == 0
    assert [counters.record(False) for _ in range(4)] == [None] * 3 + ["shrink"]


def test_three_consecutive_successes_expand() -> None:
    counters = Counters(d=6)
    assert [counters.record(True) for _ in range(3)] == [None, None, "expand"]
    assert counters.successes == 0
    counters.record(True)
    counters.record(True)
    assert counters.record(False) is None  # a failure breaks the run of successes
    assert counters.successes == 0
    assert [counters.record(True) for _ in range(3)] == [None, None, "expand"]


def test_a_collapse_sets_both_counters_to_zero() -> None:
    counters = Counters(d=2)
    counters.record(True)
    counters.record(True)
    counters.reset()
    assert (counters.successes, counters.failures) == (0, 0)
    counters.record(False)
    counters.reset()
    assert (counters.successes, counters.failures) == (0, 0)


def test_an_outcome_is_a_bool() -> None:
    with pytest.raises(TrustRegionError):
        Counters(d=2).record(1)


# -- the lengths and the collapse (B4, A14b) -------------------------------------------


def _run(region, n, success=False, served=False):
    """``n`` proposals of one outcome; the events the region returned."""
    return [region.record(success, served) for _ in range(n)]


def _halving(d):
    return [None] * (max(4, d) - 1) + ["shrink"]


def test_named_lengths_and_origins_and_a_new_region() -> None:
    assert (INITIAL_LENGTH, MAX_LENGTH) == (0.8, 1.6)
    assert (EXPANSION_FACTOR, SHRINK_FACTOR) == (2.0, 0.5)
    assert MIN_LENGTH == 0.5**7 == 0.0078125
    assert ELIGIBLE_ORIGINS == ("base", "init", "backbone", "densify")
    # "seven halvings from 0.8 to below 0.5^7" (A14b): the sixth is not below it
    assert INITIAL_LENGTH * SHRINK_FACTOR**6 >= MIN_LENGTH
    assert INITIAL_LENGTH * SHRINK_FACTOR**7 < MIN_LENGTH
    assert INITIAL_LENGTH * EXPANSION_FACTOR == MAX_LENGTH
    region = TrustRegion(d=6)
    assert (region.length, region.collapses, region.new_rows) == (0.8, 0, 0)
    assert region.counters == Counters(d=6)
    with pytest.raises(TrustRegionError):
        TrustRegion(d=0)


def test_three_consecutive_successes_double_the_length_up_to_1_6() -> None:
    region = TrustRegion(d=2)
    assert _run(region, 3, True) == [None, None, "expand"] and region.length == 1.6
    assert _run(region, 3, True) == [None, None, "expand"] and region.length == 1.6
    assert _run(region, 8) == _halving(2) * 2 and region.length == 0.4
    assert _run(region, 3, True)[-1] == "expand" and region.length == 0.8


@pytest.mark.parametrize("d", [1, 4, 6, 9])
def test_max_4_d_consecutive_failures_halve_the_length(d) -> None:
    region = TrustRegion(d=d)
    assert _run(region, max(4, d)) == _halving(d) and region.length == 0.4
    assert region.counters.failures == 0
    # a success restarts the run of failures
    assert _run(region, max(4, d) - 1) + _run(region, 1, True) == [None] * max(4, d)
    assert _run(region, max(4, d)) == _halving(d) and region.length == 0.2


def test_a_served_proposal_is_a_failure_and_no_new_row() -> None:
    region = TrustRegion(d=2)
    assert _run(region, 4, True, True) == _halving(2)  # served "successes"
    assert (region.length, region.new_rows) == (0.4, 0)
    assert _run(region, 2, True) + _run(region, 1, True, True) == [None] * 3
    assert (region.counters.successes, region.counters.failures) == (0, 1)
    assert _run(region, 3, True) == [None, None, "expand"]
    assert (region.length, region.new_rows) == (0.8, 5)
    for served in (0, 1, None, "no"):  # refused, and nothing is counted
        with pytest.raises(TrustRegionError):
            region.record(False, served)
    assert (region.new_rows, region.counters) == (5, Counters(d=2))


@pytest.mark.parametrize("d", [2, 6])
def test_the_seventh_halving_from_0_8_is_a_collapse(d) -> None:
    region = TrustRegion(d=d)
    seen = []
    for _ in range(7 * max(4, d)):  # 7 x max(4, d) consecutive failures
        event = region.record(False, False)
        if event is not None:
            seen.append((event, region.length))
    halvings = [("shrink", 0.8 * 0.5**k) for k in range(1, 7)]
    assert event == "collapse" and seen == [*halvings, ("collapse", 0.8)]
    assert region.counters == Counters(d=d)  # both counters at zero
    assert (region.collapses, region.new_rows) == (1, 0)
    # the region goes on from 0.8, its failures counted from zero
    assert _run(region, max(4, d)) == _halving(d) and region.length == 0.4


def test_a_collapse_needs_a_halving_below_0_5_to_the_7() -> None:
    region = TrustRegion(d=1, length=2 * MIN_LENGTH)
    assert _run(region, 4)[-1] == "shrink" and region.length == MIN_LENGTH
    assert _run(region, 4)[-1] == "collapse" and region.length == 0.8
    # from 1.6 the eighth halving collapses; a success just before it postpones it
    region = TrustRegion(d=2)
    _run(region, 3, True)
    events = _run(region, 31) + _run(region, 1, True) + _run(region, 4)
    assert events.count("shrink") == 7 and events.index("collapse") == len(events) - 1


def test_a_collapse_with_no_new_row_is_a_stop() -> None:
    region = TrustRegion(d=2)  # phase 2 begins
    events = _run(region, 28, True, True)
    assert events.count("shrink") == 6 and events[-1] == "stop"
    assert (region.length, region.collapses, region.counters) == (0.8, 1, Counters(d=2))
    # one new row since the last collapse, the collapsing row or an earlier one
    assert (_run(region, 27, served=True) + _run(region, 1))[-1] == "collapse"
    assert (_run(region, 1) + _run(region, 27, served=True))[-1] == "collapse"
    assert _run(region, 28, served=True)[-1] == "stop" and region.collapses == 4


@pytest.mark.parametrize("success", [1, None])
def test_the_region_refuses_an_outcome_that_is_not_a_bool(success) -> None:
    with pytest.raises(TrustRegionError):  # as Counters.record and served do
        TrustRegion(d=2).record(success, False)


# -- the box (TuRBO-1) -----------------------------------------------------------------


def test_box_side_is_l_times_the_lengthscales_over_their_geometric_mean() -> None:
    lower, upper = box([0.5, 0.25], 0.4)  # no lengthscales: a cube of side L
    assert lower.tolist() == pytest.approx([0.3, 0.05])
    assert upper.tolist() == pytest.approx([0.7, 0.45])
    assert box([0.5, 0.25], 0.4, [3.0, 3.0])[0].tolist() == pytest.approx([0.3, 0.05])
    lower, upper = box([0.5, 0.5, 0.5], 0.2, [1.0, 2.0, 4.0])  # geometric mean 2
    assert (upper - lower).tolist() == pytest.approx([0.1, 0.2, 0.4])
    assert lower.tolist() == pytest.approx([0.45, 0.4, 0.3])
    lower, upper = box([0.5, 0.5, 0.5], 0.2, [10.0, 20.0, 40.0])  # only the ratios
    assert (upper - lower).tolist() == pytest.approx([0.1, 0.2, 0.4])
    lower, upper = box([0.5] * 6, 0.01, [0.3, 1.7, 0.05, 2.2, 0.9, 4.0])
    assert 0.0 < lower.min() and upper.max() < 1.0  # not clipped: the volume is L^d
    assert float(np.prod(upper - lower)) == pytest.approx(0.01**6, rel=1e-9)
    # clipped to the unit cube
    lower, upper = box([0.1, 0.95, 0.0, 1.0], 0.8)
    assert lower.tolist() == pytest.approx([0.0, 0.55, 0.0, 0.6])
    assert upper.tolist() == pytest.approx([0.5, 1.0, 0.4, 1.0])
    assert [a.tolist() for a in box([0.5], MAX_LENGTH)] == [[0.0], [1.0]]
    lower, upper = box([0.9, 0.5], 0.2, [4.0, 1.0])  # weights 2 and 0.5
    assert lower.tolist() == pytest.approx([0.7, 0.45])
    assert upper.tolist() == pytest.approx([1.0, 0.55])
    centre, scales = np.array([0.5, 0.5]), np.array([1.0, 4.0])
    box(centre, 0.5, scales)
    assert (centre.tolist(), scales.tolist()) == ([0.5, 0.5], [1.0, 4.0])


def test_box_refuses_a_bad_centre_length_or_lengthscales() -> None:
    for centre in ([], [[0.5, 0.5]], 0.5, [0.5, math.nan], [0.5, math.inf]):
        with pytest.raises(TrustRegionError):
            box(centre, 0.8)
    for length in (0.0, -0.1, math.nan, math.inf):
        with pytest.raises(TrustRegionError):
            box([0.5], length)
    for scales in ([1.0], [1.0, 2.0, 3.0], [1.0, 0.0], [1.0, -2.0], [1.0, math.nan]):
        with pytest.raises(TrustRegionError):
            box([0.5, 0.5], 0.8, scales)
    with pytest.raises(TrustRegionError):
        box([0.5, 0.5], 0.8, [math.inf, 1.0])


@pytest.mark.parametrize("length", [True, None])
def test_box_refuses_a_length_that_is_not_a_number(length) -> None:
    with pytest.raises(TrustRegionError):  # True gives a box of side 1, None TypeError
        box([0.5], length)


# -- the eligible rows, the centre and B4's success (point 10) -------------------------

OPEX = ObjectiveSpec("opex_MUSD_y")
RECOVERY = ObjectiveSpec("recovery", "max")
SCALE = {"purity": 100.0, "duty": 0.01}  # a slack is its scaled slack x its scale


def _row(eval_id, origin, value, status="ok", base="bc-1", key=OPEX.id, **scaled):
    """A row; ``scaled`` sets scaled slacks (default 0.5 each), None a null slack."""
    row = {"eval_id": eval_id, "base_case_id": base, "origin": origin, "x": {"a": 0.5}}
    if status == "failed":
        gate = {"status": "failed", "failure_label": "timeout", "slacks": None}
        return {**row, "gate": {**gate, "scaled_slacks": None}, "metrics": None}
    scaled = {"purity": 0.5, "duty": 0.5, **scaled}
    slacks = {k: None if v is None else v * SCALE[k] for k, v in scaled.items()}
    gate = {"status": "ok", "failure_label": None, "slacks": slacks}
    return {**row, "gate": {**gate, "scaled_slacks": scaled}, "metrics": {key: value}}


def _rec(eval_id, origin, value, **scaled):
    return _row(eval_id, origin, value, key=RECOVERY.id, **scaled)


def _failed(eval_id, origin):  # a failed row, here with a stray OpEx
    return {**_row(eval_id, origin, None, status="failed"), "metrics": {OPEX.id: -9.0}}


LEDGER = [
    _row(1, "base", 10.0),
    _row(2, "screening", 1.0),  # the best feasible OpEx of the search: a Morris row
    _row(3, "screening", None, status="failed"),
    _row(4, "init", 5.0),
    _row(5, "init", 2.0, purity=-0.1),  # a lower OpEx, but infeasible
    _row(6, "init", None),  # feasible without an OpEx: ranks last
    _row(7, "eps_pair", 0.5),
    _failed(8, "backbone"),
    _row(9, "densify", 5.0),  # ties with 4: the earlier eval_id
    _row(10, "drift_check", 0.5),
    _row(11, "base", 3.0, base="bc-2"),
    _row(12, "verify", 0.1, base="bc-2"),
    _row(13, "densify", 4.0, base="bc-2"),
]


def _centre(rows, objective=OPEX):
    centre = choose_centre(rows, objective)
    return None if centre is None else centre["eval_id"]


def test_eligible_rows_include_backbone_and_densify_of_the_base_case() -> None:
    assert [r["eval_id"] for r in eligible_rows(LEDGER, "bc-1")] == [1, 4, 5, 6, 8, 9]
    assert [r["eval_id"] for r in eligible_rows(LEDGER, "bc-2")] == [11, 13]
    assert eligible_rows(LEDGER, "bc-3") == [] == eligible_rows([], "bc-1")
    with pytest.raises(RowError):
        eligible_rows([_row(1, "bayes", 1.0)], "bc-1")


def test_the_centre_is_the_feasible_row_with_the_lowest_objective() -> None:
    eligible = eligible_rows(LEDGER, "bc-1")
    assert _centre(eligible) == _centre(eligible[::-1]) == 4
    assert _centre([*eligible, _row(14, "densify", -2.0)]) == 14  # a negative OpEx
    assert _centre([LEDGER[5], LEDGER[7]]) == 6  # the one feasible row has no OpEx
    recovery = [_rec(1, "base", 0.90), _rec(2, "init", 0.96)]
    recovery.append(_rec(3, "densify", 0.99, duty=-0.2))
    assert _centre(recovery, RECOVERY) == 2  # a max objective: the highest


def test_a_morris_row_with_the_best_feasible_opex_is_not_the_centre() -> None:
    unchanged = copy.deepcopy(LEDGER)
    eligible = eligible_rows(LEDGER, "bc-1")
    assert _centre(eligible) == 4 and _centre(LEDGER[:6]) == 2
    # B4 and A14a read the eligible rows' hypervolume (12 - 5), not the Morris best's
    before = incumbent(eligible, OPEX, 12.0)
    assert before == Incumbent(True, 7.0, 0.0)
    assert incumbent(LEDGER[:6], OPEX, 12.0).hypervolume == 11.0
    new = _row(14, "densify", 4.0)  # beats the eligible rows only
    assert is_success(before, new, OPEX, 12.0)
    eligible = eligible_rows([*LEDGER, new], "bc-1")
    assert incumbent(eligible, OPEX, 12.0).hypervolume == 8.0
    assert _centre(eligible) == 14
    assert LEDGER == unchanged  # the readers change no row


def test_with_none_feasible_least_violation_then_the_base_row() -> None:
    rows = [
        _row(1, "base", 3.0, purity=-0.3),
        _row(2, "init", 9.0, duty=-0.2),  # raw slack -0.002: the least only unscaled
        _row(3, "init", 5.0, purity=-0.1),  # 0.1 on the scaled slacks (raw -10)
        _row(4, "densify", 0.2, purity=-0.05, duty=-0.06),  # 0.11: the entries add up
        _row(5, "densify", 0.1, purity=None),  # a null slack: +inf
        _failed(6, "densify"),
    ]
    assert _centre(rows) == 3
    ties = [_row(8, "densify", 4.0, purity=-0.1), _row(7, "densify", 4.0, duty=-0.1)]
    assert _centre(rows + ties) == 7  # ties by the objective, then the eval_id
    recovery = [_rec(1, "base", 0.8, duty=-0.1), _rec(2, "init", 0.9, purity=-0.1)]
    assert _centre(recovery, RECOVERY) == 2
    nulls = [_failed(1, "base"), _row(2, "init", 3.0, purity=None)]
    nulls.append(_row(3, "densify", 2.0, duty=None))
    assert _centre(nulls) == 3  # converged, so before the failed base row
    # none converged: the base row (the earliest), else none
    assert _centre([_failed(2, "init"), _failed(3, "base"), _failed(1, "base")]) == 1
    assert _centre([_failed(2, "init")]) is None and _centre([]) is None


def test_the_incumbent_of_the_eligible_rows() -> None:
    eligible = eligible_rows(LEDGER, "bc-1")
    assert incumbent(eligible, OPEX, 12.0) == Incumbent(True, 7.0, 0.0)
    assert incumbent(eligible, OPEX, None) == Incumbent(True, 0.0, 0.0)  # no point
    assert incumbent(eligible, OPEX, 5.0) == Incumbent(True, 0.0, 0.0)  # none below
    infeasible = [LEDGER[4], _row(14, "densify", 1.0, duty=-0.3), LEDGER[7]]
    assert incumbent(infeasible, OPEX, 12.0) == Incumbent(False, 0.0, 0.1)
    null = [_row(1, "base", 5.0, duty=None), LEDGER[7]]
    assert incumbent(null, OPEX, 12.0) == Incumbent(False, 0.0, math.inf)
    assert incumbent([], OPEX, None) == Incumbent(False, 0.0, math.inf)
    assert incumbent([LEDGER[5]], OPEX, 12.0) == Incumbent(True, 0.0, 0.0)
    recovery = [_rec(1, "base", 0.5), _rec(2, "init", 0.75)]
    assert incumbent(recovery, RECOVERY, 0.25) == Incumbent(True, 0.5, 0.0)


def test_a_success_raises_the_hypervolume_by_more_than_a_relative_1e_3() -> None:
    before = incumbent([_row(1, "base", 0.0), _row(2, "init", 5.0)], OPEX, 1000.0)
    assert before == Incumbent(True, 1000.0, 0.0)  # a relative 1e-3 of it is 1.0
    values = (-1.5, -1.0, -0.5, 0.0, 3.0, None)  # -1.0: by exactly 1e-3, not more
    outcomes = [is_success(before, _row(3, "densify", v), OPEX, 1000.0) for v in values]
    assert outcomes == [True, False, False, False, False, False]
    before = incumbent([_rec(1, "base", 1000.0)], RECOVERY, 0.0)
    assert before.hypervolume == 1000.0
    assert is_success(before, _rec(2, "densify", 1001.5), RECOVERY, 0.0)
    assert not is_success(before, _rec(2, "densify", 1001.0), RECOVERY, 0.0)
    # a rise from zero: the feasible incumbent lies above the point
    before = incumbent([_row(1, "base", 12.0)], OPEX, 10.0)
    assert before == Incumbent(True, 0.0, 0.0)
    values = (9.999, 10.0, 11.0)  # 10.0: at the point, the hypervolume stays zero
    outcomes = [is_success(before, _row(2, "densify", v), OPEX, 10.0) for v in values]
    assert outcomes == [True, False, False]


def test_while_none_is_feasible_a_first_feasible_or_lower_violation_succeeds() -> None:
    eligible = [_row(1, "base", 5.0, purity=-0.3), _row(2, "init", 4.0, duty=-0.2)]
    before = incumbent(eligible, OPEX, 10.0)
    assert before == Incumbent(False, 0.0, 0.2) == incumbent(eligible, OPEX, None)
    assert is_success(before, _row(3, "densify", 11.0), OPEX, 10.0)  # above the point
    assert is_success(before, _row(3, "densify", None), OPEX, 10.0)  # no OpEx
    assert is_success(before, _row(3, "densify", 11.0), OPEX, None)  # no point
    assert is_success(before, _row(3, "densify", 9.0, purity=-0.1), OPEX, 10.0)
    assert not is_success(before, _row(3, "densify", 1.0, duty=-0.2), OPEX, 10.0)
    assert not is_success(before, _row(3, "densify", 1.0, purity=-0.25), OPEX, 10.0)
    assert not is_success(before, _row(3, "densify", 1.0, duty=None), OPEX, 10.0)
    nothing = incumbent([_failed(1, "base")], OPEX, None)  # no converged row, no point
    assert nothing == Incumbent(False, 0.0, math.inf)
    assert is_success(nothing, _row(2, "densify", 5.0, purity=-9.0), OPEX, None)
    assert not is_success(nothing, _row(2, "densify", 5.0, purity=None), OPEX, None)
    # once an eligible row is feasible, an infeasible row is never a success, and
    # with no point neither is a better feasible row
    feasible = incumbent([_row(1, "base", 5.0)], OPEX, 10.0)
    assert not is_success(feasible, _row(2, "densify", 1.0, purity=-0.01), OPEX, 10.0)
    feasible = incumbent([_row(1, "base", 5.0)], OPEX, None)
    assert not is_success(feasible, _row(2, "densify", -100.0), OPEX, None)


def test_a_failed_row_is_never_a_success() -> None:
    for rows in ([], [LEDGER[4]], [LEDGER[5]], [LEDGER[0]]):  # each kind of incumbent
        for point in (12.0, None):
            before = incumbent(rows, OPEX, point)
            assert not is_success(before, _failed(14, "densify"), OPEX, point)


AXES = (ObjectiveSpec("cost"), ObjectiveSpec("loss"))
UNIT_FRAME = Frame({"cost": 0, "loss": 0}, {"cost": 1, "loss": 1}, "fixture", 3)
FROZEN_POINT = ReferencePoint({"cost": 6, "loss": 6}, "fixture", 3)


def _geometry() -> DensifyGeometry:
    return DensifyGeometry("bc-1", AXES, UNIT_FRAME, FROZEN_POINT)


def _point(eval_id, origin, x, y, **slacks):
    row = _row(eval_id, origin, x, **slacks)
    row["metrics"] = {"cost": x, "loss": y}
    return row


def test_explicit_centre_population_changes_loss_but_screening_cannot_be_centre() -> (
    None
):
    a = _point(1, "base", 0, 3)
    b = _point(2, "init", 4, 0)
    replacement = _point(3, "backbone", 0.1, 3.1)
    morris = _point(4, "screening", 0, 0)
    eligible = [a, b, replacement]
    all_search = [*eligible, morris]
    g = _geometry()
    assert g.centre(eligible) is b  # exclusive losses 0.69, 6, 0
    assert g.centre(all_search) is a  # all eligible losses zero; sums 3, 4, 3.2
    assert g.centre(all_search[::-1]) is a
    assert g.centre([morris]) is None
    assert g.incumbent(eligible).hypervolume == 24
    assert g.incumbent(all_search).hypervolume == 36


def test_geometry_filters_base_and_origin_and_rejects_duplicate_evaluation_ids() -> (
    None
):
    a = _point(7, "base", 4, 1)
    other_base = {**_point(7, "init", 0, 0), "base_case_id": "bc-2"}
    check = _point(8, "drift_check", 0, 0)
    verify = _point(9, "verify", 0, 0)
    eps = _point(10, "eps_pair", 0, 0)
    pool = [other_base, a, check, verify, eps]
    g = _geometry()
    assert g.centre(pool) is a
    assert g.incumbent(pool).hypervolume == 10
    for reader in (g.centre, g.incumbent):
        with pytest.raises(TrustRegionError, match="repeated"):
            reader([a, dict(a)])
        with pytest.raises(RowError, match="bayes"):
            reader([_point(99, "bayes", 1, 1)])


def test_multiobjective_ties_use_the_frozen_frame_direction_and_eval_id() -> None:
    axes = (ObjectiveSpec("cost"), ObjectiveSpec("loss", "max"))
    frame = Frame({"cost": 0, "loss": 50}, {"cost": 100, "loss": 0}, "fixture", 3)
    # Both candidates are outside the fixed reference on cost. B has smaller
    # normalized sum (1.2 + 0 vs 1 + 1) despite its larger physical cost.
    ref = ReferencePoint({"cost": 90, "loss": 0}, "fixture", 3)
    a = _point(1, "base", 100, 0)
    b = _point(3, "init", 120, 50)
    duplicate = _point(2, "densify", 120, 50)
    population = [a, b, duplicate]
    g = DensifyGeometry("bc-1", axes, frame, ref)
    assert g.centre(population) is duplicate
    assert g.centre(population[::-1]) is duplicate
    assert g.incumbent(population) == Incumbent(True, 0, 0)
    p = _point(4, "densify", 10, 40)
    # Width 0.8 on both normalized axes, using one maximized physical objective.
    assert g.incumbent([p]).hypervolume == pytest.approx(0.64)
    frame.ideal["cost"] = -300
    ref.values["loss"] = 4000
    assert g.incumbent([p]).hypervolume == pytest.approx(0.64)


def test_one_flat_axis_uses_the_existing_shift_and_unit_divisor() -> None:
    axes = (*AXES, ObjectiveSpec("third"))
    frame = Frame(
        {"cost": 0, "loss": 0, "third": 7},
        {"cost": 1, "loss": 1, "third": 7},
        "fixture",
        4,
        ("third",),
    )
    ref = ReferencePoint({"cost": 6, "loss": 6, "third": 9}, "fixture", 4)
    a = _point(1, "base", 0, 3)
    b = _point(2, "init", 4, 0)
    for row in (a, b):
        row["metrics"]["third"] = 7
    g = DensifyGeometry("bc-1", axes, frame, ref)
    assert g.incumbent([a, b]).hypervolume == 48
    assert g.centre([a, b]) is a


def test_least_scaled_violation_and_no_measured_centre() -> None:
    g = _geometry()
    failed = _failed(1, "base")
    higher_violation = _point(2, "backbone", 0, 0, purity=-0.6)
    worse_objectives = _point(3, "densify", 5, 4, duty=-0.5)
    best = _point(5, "init", 1, 1, purity=-0.5)
    tied = _point(4, "init", 1, 1, duty=-0.5)
    null = _point(6, "base", -20, -20, duty=None)
    morris = _point(7, "screening", -10, -10)
    rows = [failed, higher_violation, worse_objectives, best, tied, null, morris]
    assert g.centre(rows) is tied
    assert g.centre([null]) is null
    assert g.incumbent([null]) == Incumbent(False, 0, math.inf)
    assert g.centre([failed, morris]) is None
    startup = DensifyGeometry("bc-1", AXES, None, None)
    assert startup.centre([failed]) is None
    assert startup.incumbent([failed]) == Incumbent(False, 0, math.inf)
    with pytest.raises(TrustRegionError, match="frozen frame"):
        startup.centre([failed, best])


def test_b4_compares_actual_union_from_the_same_supplied_row_population() -> None:
    g = _geometry()
    before = g.incumbent([])
    bad = _point(1, "base", 1, 1, duty=-0.8)
    improved = _point(2, "densify", 3, 2, duty=-0.6)
    beyond = _point(3, "densify", 6, 6)
    first_box = _point(4, "densify", 0, 3)  # area 18
    other_box = _point(5, "densify", 4, 0)  # area 12; union is 24
    rows = []
    for point in [bad, improved, beyond, first_box, other_box]:
        rows.append(point)
        after = g.incumbent(rows)
        assert g.success(before, after, served=False)
        assert not g.success(before, after, served=True)
        assert not g.success(after, after, served=False)
        before = after
    assert not g.success(
        before, g.incumbent([*rows, _failed(6, "densify")]), served=False
    )
    assert not g.success(
        Incumbent(True, 1000, 0), Incumbent(True, 1001, 0), served=False
    )
    assert g.success(Incumbent(True, 1000, 0), Incumbent(True, 1001.5, 0), served=False)
    with pytest.raises(TrustRegionError):
        g.success(before, before, served=1)


def test_scaled_null_is_ineligible_and_a_missing_converged_objective_raises() -> None:
    g = _geometry()
    corrupt = _point(1, "base", 0, 0)
    corrupt["gate"]["scaled_slacks"]["duty"] = None
    good = _point(2, "init", 5, 5)
    assert g.incumbent([corrupt, good]) == Incumbent(True, 1, 0)
    assert g.centre([corrupt, good]) is good
    missing = _point(3, "densify", 0, None, duty=-100)
    for reader in (g.centre, g.incumbent):
        with pytest.raises(TrustRegionError, match="converged row 3.*loss"):
            reader([good, missing])


@pytest.mark.parametrize(
    ("axes", "frame", "ref"),
    [
        ((AXES[0], AXES[0]), UNIT_FRAME, FROZEN_POINT),
        (AXES[:1], UNIT_FRAME, FROZEN_POINT),
        (AXES, None, FROZEN_POINT),
        (AXES, UNIT_FRAME, None),
        (AXES, UNIT_FRAME, ReferencePoint({"cost": 0}, "fixture", 1)),
        (
            AXES,
            Frame({"cost": 0, "loss": 5}, {"cost": 1, "loss": 4}, "fixture", 2),
            FROZEN_POINT,
        ),
    ],
)
def test_refuse_damaged_frozen_geometry(axes, frame, ref) -> None:
    with pytest.raises(TrustRegionError):
        DensifyGeometry("bc-1", axes, frame, ref)


def test_a14a_uses_measured_hv_at_feasible_densify_rows_and_the_phase_entry_value() -> (
    None
):
    g = _geometry()
    start = [_point(1, "base", 0, 3)]
    morris = _point(2, "screening", 0, 0)
    rows = [
        _point(3, "densify", 4, 0),
        _failed(4, "densify"),
        _point(5, "densify", -10, -10, duty=-2),
        _point(6, "densify", 5, 5),
    ]
    # The same two eligible clock ticks and a supplied window of two. If the
    # dominating Morris observation is included, measured HV is constant.
    for population, expected_plateau in (
        (start.copy(), False),
        ([*start, morris], True),
    ):
        entry = g.incumbent(population).hypervolume
        history = []
        for row in rows:
            population.append(row)
            if row["eval_id"] in (3, 6):
                history.append(g.incumbent(population).hypervolume)
        assert not plateau(history[:1], entry, 2, 1)
        assert plateau(history, entry, 2, 1) is expected_plateau


def test_outside_reference_sums_above_float_range_are_still_orderable() -> None:
    g = _geometry()
    a = _point(1, "base", 1e308, 1.5e308)
    b = _point(2, "init", 1e308, 1.2e308)
    assert g.incumbent([a, b]) == Incumbent(True, 0, 0)
    assert g.centre([a, b]) is b
    with pytest.raises(TrustRegionError, match="base-case ID"):
        DensifyGeometry("", AXES, UNIT_FRAME, FROZEN_POINT)


def test_tiny_3d_loss_determines_the_centre_with_two_duplicate_competitors() -> None:
    axes = (*AXES, ObjectiveSpec("third"))
    frame = Frame(
        dict.fromkeys([o.id for o in axes], 0),
        dict.fromkeys([o.id for o in axes], 1),
        "fixture",
        4,
    )
    ref = ReferencePoint(dict.fromkeys([o.id for o in axes], 1), "fixture", 4)
    p = (0.375,) * 3
    s = 2.0**-9
    b = (0.8125, 0.125, 0.0625)
    pts = [b, b, p] + [
        tuple(v + (s if i == j else 0) for i, v in enumerate(p)) for j in range(3)
    ]
    rows = []
    for i, (x, y, z) in enumerate(pts, 1):
        row = _point(i, "init", x, y)
        row["metrics"]["third"] = z
        rows.append(row)
    assert DensifyGeometry("bc-1", axes, frame, ref).centre(rows) is rows[2]


def test_equal_rounded_sums_retain_exact_order_for_a_zero_contribution_tie() -> None:
    # The Morris observation dominates both eligible points. A one-ULP smaller
    # second objective is lost when both normalized sums round to 1.0.
    g = _geometry()
    first = _point(1, "base", 0.6, 0.4)
    better = _point(2, "init", 0.6, math.nextafter(0.4, 0))
    screening = _point(3, "screening", 0, 0)
    assert math.fsum((0.6, 0.4)) == math.fsum((0.6, better["metrics"]["loss"]))
    assert g.centre([first, better, screening]) is better


@pytest.mark.parametrize(
    "change",
    [
        "missing_both",
        "missing_scaled",
        "opposite",
        "zero_scaled_positive",
        "optional_one_sided",
    ],
)
def test_required_pair_errors_have_infinite_violation_and_never_gain_hypervolume(
    change,
) -> None:
    g = DensifyGeometry(
        "bc-1", AXES, UNIT_FRAME, FROZEN_POINT, required_slacks=("purity", "duty")
    )
    row = _point(4, "densify", 0, 0)
    raw, scaled = row["gate"]["slacks"], row["gate"]["scaled_slacks"]
    if change == "missing_both":
        del raw["duty"], scaled["duty"]
    elif change == "missing_scaled":
        del scaled["duty"]
    elif change == "opposite":
        raw["duty"], scaled["duty"] = -1, 1
    elif change == "zero_scaled_positive":
        raw["duty"], scaled["duty"] = 0, 1
    else:
        scaled["extra"] = 2
    after = g.incumbent([row])
    assert after == Incumbent(False, 0, math.inf)
    assert not g.success(Incumbent(False, 0, 0.5), after, served=False)


def test_required_pair_endpoints_extra_evidence_and_underflow() -> None:
    g = DensifyGeometry(
        "bc-1", AXES, UNIT_FRAME, FROZEN_POINT, required_slacks=("duty",)
    )
    a = _point(1, "base", 2, 3)
    raw, scaled = a["gate"]["slacks"], a["gate"]["scaled_slacks"]
    del raw["purity"], scaled["purity"]  # outside this synthetic required family
    for pair in (
        (0.0, 0.0),
        (-0.0, -0.0),
        (float.fromhex("0x0.0000000000001p-1022"), 0.0),
    ):
        raw["duty"], scaled["duty"] = pair
        assert g.incumbent([a]) == Incumbent(True, 12, 0)
    raw["duty"], scaled["duty"] = -float.fromhex("0x0.0000000000001p-1022"), -0.0
    assert g.incumbent([a]) == Incumbent(False, 0, 0)
    raw["extra"], scaled["extra"] = -0.2, -0.1
    assert g.incumbent([a]) == Incumbent(False, 0, 0.1)
    del raw["duty"], scaled["duty"]
    assert g.incumbent([a]) == Incumbent(False, 0, math.inf)
    empty = DensifyGeometry("bc-1", AXES, UNIT_FRAME, FROZEN_POINT, required_slacks=())
    assert empty.incumbent([a]) == Incumbent(False, 0, 0.1)


@pytest.mark.parametrize("required", ["duty", ("",), ("duty", "duty"), (42,)])
def test_geometry_rejects_malformed_required_slack_family(required) -> None:
    with pytest.raises(TrustRegionError, match="required slack"):
        DensifyGeometry(
            "bc-1", AXES, UNIT_FRAME, FROZEN_POINT, required_slacks=required
        )
