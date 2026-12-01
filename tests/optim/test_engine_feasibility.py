"""Tests of feasibility and violation for E3 (sketch2sim.optim.engine.feasibility; point 9
of the orchestrator's answers to session M), on plain rows in E1's shape."""

from __future__ import annotations

import copy
import math
import re
from fractions import Fraction
from pathlib import Path

import numpy as np
import pytest

from sketch2sim.optim import evaluator
from sketch2sim.optim.engine import feasibility
from sketch2sim.optim.engine.feasibility import (
    is_feasible,
    is_null,
    scaled_slack,
    total_violation,
)
from sketch2sim.optim.variables import outlet_id

OUTLET = outlet_id("V-101", "vapour")  # a completion outlet's entry: not a GP output
TAU = 1.44e-4  # the outlet's tolerance and its scale, kgmole/h (outlet brief, point 2)


def _row(slacks, scaled, status="ok", label=None):
    """A ledger row in E1's shape, its gate record as gate.gate_record writes it."""
    return {
        "eval_id": 7,
        "base_case_id": "bc-1",
        "origin": "densify",
        "x": {"T_in": 600.0},
        "gate": {
            "status": status,
            "failure_label": label,
            "slacks": slacks,
            "scaled_slacks": scaled,
        },
        "metrics": {"opex_MUSD_y": 12.5} if status == "ok" else None,
    }


def _e1_row(entries):
    """A converged row as E1's stage 2 writes it (gate.measure): entry id -> (signed
    slack, slack_scale.value > 0); a slack that was not computed is None in both maps."""
    return _row(
        {k: s for k, (s, _) in entries.items()},
        {k: None if s is None else s / scale for k, (s, scale) in entries.items()},
    )


def _failed(label="column_unconverged"):
    return _row(None, None, status="failed", label=label)


def _without(row, key):
    out = copy.deepcopy(row)
    del out["gate"][key]
    return out


# -- feasible: E1's one definition ---------------------------------------------------------


def test_is_feasible_is_e1s_very_function() -> None:
    assert feasibility.is_feasible is evaluator.is_feasible
    assert is_feasible is evaluator.is_feasible
    assert is_feasible.__module__ == "sketch2sim.optim.evaluator"
    assert {"is_feasible", "is_null", "scaled_slack", "total_violation"} <= set(
        feasibility.__all__
    )


def test_no_engine_module_defines_is_feasible_again() -> None:
    engine = Path(feasibility.__file__).parent
    definition = re.compile(r"^\s*def is_feasible\b", re.MULTILINE)
    assert [
        path.name
        for path in sorted(engine.rglob("*.py"))
        if definition.search(path.read_text(encoding="utf-8", errors="replace"))
    ] == []


@pytest.mark.parametrize(
    ("row", "expected"),
    [
        pytest.param(_row({"a": 0.5, "b": 0.0}, {"a": 0.25, "b": 0.0}), True, id="ok"),
        pytest.param(_row({"a": -0.0}, {"a": -0.0}), True, id="minus-zero"),
        pytest.param(_row({}, {}), True, id="no-slack"),
        pytest.param(_row({"a": 0.5, "b": -1e-12}, {"a": 0.2, "b": -1e-9}), False),
        pytest.param(_row({"a": 0.5, "b": None}, {"a": 0.2, "b": None}), False),
        pytest.param(_row(None, None), False, id="stage-2-not-run"),
        pytest.param(_failed(), False, id="failed"),
        pytest.param(_row({"a": 1.0}, {"a": 0.5}, "failed", "timeout"), False),
    ],
)
def test_feasible_is_stage_1_ok_and_every_slack_at_or_above_zero(row, expected) -> None:
    assert is_feasible(row) is expected


# -- the one null test -------------------------------------------------------------------


NULLS = [None, True, False, np.bool_(True), np.bool_(False), "", "0.5", "nan", b"0"]
NULLS += [math.nan, math.inf, -math.inf, np.float64("nan"), np.float32("inf")]
NULLS += [-np.float64("inf"), 1 + 0j, [0.5], {"value": 0.5}]
FINITE = [0, 7, -3, 0.0, -0.0, 0.5, -2.5, 1e308, -1e308, 5e-324, Fraction(1, 3)]
FINITE += [np.float64(1.5), np.float32(-0.25), np.float16(2.0), np.int64(-4)]


@pytest.mark.parametrize("value", NULLS)
def test_is_null_on_none_bools_strings_and_what_is_not_a_finite_number(value) -> None:
    assert is_null(value) is True


@pytest.mark.parametrize("value", FINITE)
def test_is_null_is_false_on_finite_real_numbers(value) -> None:
    assert is_null(value) is False


def test_the_one_null_test_serves_both_maps_and_scaled_slack(monkeypatch) -> None:
    marked, real = 0.375, feasibility.is_null
    monkeypatch.setattr(feasibility, "is_null", lambda v: v == marked or real(v))
    assert total_violation(_row({"a": marked}, {"a": 0.5})) == math.inf
    assert total_violation(_row({"a": 1.0}, {"a": marked})) == math.inf
    assert scaled_slack(_row({"a": 1.0}, {"a": marked}), "a") is None
    assert total_violation(_row({"a": 1.0}, {"a": 0.5})) == 0.0


# -- total violation -----------------------------------------------------------------------


@pytest.mark.parametrize(
    "row",
    [
        pytest.param(_failed(), id="failed"),
        pytest.param(_failed("timeout"), id="timeout"),
        pytest.param(_row({"a": -1.0}, {"a": -0.5}, "failed", "no_product"), id="maps"),
        pytest.param(_row({"a": -1.0}, {"a": -0.5}, status="OK"), id="OK"),
        pytest.param(_row({"a": -1.0}, {"a": -0.5}, status=None), id="no-status"),
        pytest.param({"eval_id": 1, "origin": "densify", "x": {}}, id="no-gate"),
        pytest.param({"gate": None}, id="gate-none"),
        pytest.param({"gate": ["ok"]}, id="gate-list"),
        pytest.param(None, id="none"),
        pytest.param(["gate"], id="list"),
    ],
)
def test_a_row_that_did_not_converge_has_no_violation(row) -> None:
    assert total_violation(row) is None  # not 0, not +inf: it is never a centre
    assert scaled_slack(row, "a") is None
    assert not is_feasible(row)


def test_zero_for_a_feasible_row_and_for_a_converged_row_with_empty_maps() -> None:
    feasible = _e1_row(
        {"purity_min": (0.002, 0.005), "T_max": (0.0, 25.0), OUTLET: (TAU, TAU)}
    )
    assert is_feasible(feasible)
    assert total_violation(feasible) == 0.0
    empty = _row({}, {})
    assert is_feasible(empty)
    value = total_violation(empty)
    assert value == 0.0
    assert type(value) is float


def test_the_sum_of_the_violated_scaled_slacks_outlets_included() -> None:
    row = _row(
        {"purity_min": -0.0025, "T_max": 5.0, OUTLET: -TAU, "dT_cond": -2.0},
        {"purity_min": -0.5, "T_max": 0.2, OUTLET: -1.0, "dT_cond": -0.125},
    )
    # 0.5 + 1.0 + 0.125; the met entry (+0.2) offsets nothing
    assert total_violation(row) == 1.625


def test_an_outlet_counts_in_feasibility_and_in_the_violation() -> None:
    vented = _row(
        {"purity_min": 0.001, OUTLET: -TAU}, {"purity_min": 0.2, OUTLET: -1.0}
    )
    assert not is_feasible(vented)
    assert total_violation(vented) == 1.0
    at_limit = _row(
        {"purity_min": 0.001, OUTLET: 0.0}, {"purity_min": 0.2, OUTLET: 0.0}
    )
    assert is_feasible(at_limit)
    assert total_violation(at_limit) == 0.0


def test_the_violation_reads_the_scaled_slacks_not_the_raw_ones() -> None:
    row = _row(
        {"dT_cond": -100.0, "purity_min": -0.001},
        {"dT_cond": -0.5, "purity_min": -0.25},
    )
    assert total_violation(row) == 0.75


def test_any_real_number_type_gives_a_float() -> None:
    row = _row(
        {"a": -1, "b": -1.0, "c": 3},
        {"a": -1, "b": np.float32(-0.25), "c": np.float64(3.0)},
    )
    value = total_violation(row)
    assert value == 1.25
    assert type(value) is float


def test_many_small_violations_add_up() -> None:
    ids = [f"c{i}" for i in range(10)]
    row = _row(dict.fromkeys(ids, -0.01), dict.fromkeys(ids, -0.1))
    assert total_violation(row) == pytest.approx(1.0, rel=1e-15)


@pytest.mark.parametrize(
    ("slacks", "scaled"),
    [
        pytest.param({"a": None, "b": -2.0}, {"a": None, "b": -0.5}, id="E1-null"),
        pytest.param({"a": None, "b": 1.0}, {"a": 0.5, "b": 0.5}, id="slack-None"),
        pytest.param({"a": 1.0, "b": 1.0}, {"a": 0.5, "b": None}, id="scaled-None"),
        pytest.param({"a": math.nan}, {"a": -0.5}, id="slack-nan"),
        pytest.param({"a": -1.0}, {"a": math.nan}, id="scaled-nan"),
        pytest.param({"a": 1.0}, {"a": np.float64("nan")}, id="scaled-np-nan"),
        pytest.param({"a": True}, {"a": 0.5}, id="slack-bool"),
        pytest.param({"a": 1.0}, {"a": False}, id="scaled-False"),
        pytest.param({"a": 1.0}, {"a": np.bool_(False)}, id="scaled-np-bool"),
        pytest.param({"a": 1.0}, {"a": "0.5"}, id="scaled-str"),
        pytest.param({"a": 1.0}, {"a": math.inf}, id="scaled-inf"),
        pytest.param({"a": -1.0}, {"a": -math.inf}, id="scaled-minus-inf"),
        pytest.param({"a": math.inf}, {"a": 0.5}, id="slack-inf"),
        pytest.param({"a": 1.0, OUTLET: None}, {"a": 0.5, OUTLET: None}, id="outlet"),
    ],
)
def test_inf_when_any_slack_or_scaled_slack_is_null(slacks, scaled) -> None:
    assert total_violation(_row(slacks, scaled)) == math.inf


@pytest.mark.parametrize(
    "row",
    [
        pytest.param(_row(None, None), id="stage-2-not-run"),
        pytest.param(_row(None, {"a": 0.5}), id="slacks-None"),
        pytest.param(_row({"a": 1.0}, None), id="scaled-None"),
        pytest.param(_without(_row({"a": 1.0}, {"a": 0.5}), "slacks"), id="no-slacks"),
        pytest.param(
            _without(_row({"a": 1.0}, {"a": 0.5}), "scaled_slacks"), id="no-scaled"
        ),
        pytest.param(_row([1.0], {"a": 0.5}), id="slacks-list"),
        pytest.param(_row({"a": 1.0}, "0.5"), id="scaled-str"),
    ],
)
def test_inf_when_a_map_is_missing(row) -> None:
    assert total_violation(row) == math.inf


@pytest.mark.parametrize(
    "row",
    [
        _e1_row({"purity_min": (0.002, 0.005), OUTLET: (TAU, TAU)}),
        _e1_row({"purity_min": (0.0, 0.005)}),
        _e1_row({"purity_min": (-0.0, 0.005)}),
        _e1_row({"purity_min": (-0.001, 0.005), "dT_cond": (4.0, 10.0)}),
        _e1_row({OUTLET: (-TAU, TAU)}),
        _e1_row({"purity_min": (None, 0.005), "dT_cond": (4.0, 10.0)}),
        _e1_row({}),
    ],
)
def test_on_rows_in_e1s_shape_a_zero_violation_is_feasibility(row) -> None:
    value = total_violation(row)
    assert value >= 0.0
    assert (value == 0.0) is is_feasible(row)
    has_null = any(v is None for v in row["gate"]["slacks"].values())
    assert (value == math.inf) is has_null


def test_a_null_slack_is_never_the_least_violating_row() -> None:
    unknown = _e1_row({"purity_min": (None, 0.005)})
    huge = _e1_row({"purity_min": (-1.0, 1e-9)})
    small = _e1_row({"purity_min": (-0.0005, 0.005)})
    first, second, last = sorted([unknown, huge, small], key=total_violation)
    assert first is small and second is huge and last is unknown


# -- one scaled slack ----------------------------------------------------------------------


def test_scaled_slack_of_present_entries() -> None:
    row = _row(
        {"dT_cond": -100.0, "zero": 0.0, "n": 2, "f32": -1.0, OUTLET: TAU},
        {"dT_cond": -0.5, "zero": 0.0, "n": 2, "f32": np.float32(-0.25), OUTLET: 1.0},
    )
    assert scaled_slack(row, "dT_cond") == -0.5  # the scaled slack, not the raw -100
    assert scaled_slack(row, "zero") == 0.0  # zero is a value, not a null
    assert scaled_slack(row, OUTLET) == 1.0
    for entry_id, expected in (("n", 2.0), ("f32", -0.25)):
        value = scaled_slack(row, entry_id)
        assert value == expected
        assert type(value) is float


@pytest.mark.parametrize(
    "value",
    [None, math.nan, math.inf, -math.inf, True, False, "0.5", np.float64("nan")],
)
def test_scaled_slack_of_a_null_entry_is_none(value) -> None:
    assert scaled_slack(_row({"a": 1.0}, {"a": value}), "a") is None


def test_scaled_slack_of_an_absent_entry_or_a_missing_map_is_none() -> None:
    row = _row({"a": 1.0}, {"a": 0.5})
    assert scaled_slack(row, "b") is None
    assert scaled_slack(row, "A") is None  # ids match exactly
    assert scaled_slack(_row({"b": 1.0}, {"a": 0.5}), "b") is None  # raw: not read
    assert scaled_slack(_row(None, None), "a") is None  # stage 2 did not run
    assert scaled_slack(_without(row, "scaled_slacks"), "a") is None
    assert scaled_slack(_row({"a": 1.0}, [0.5]), "a") is None


def test_nothing_changes_a_row() -> None:
    rows = [
        _e1_row({"purity_min": (-0.001, 0.005), OUTLET: (TAU, TAU)}),
        _row({"purity_min": None}, {"purity_min": None}),
        _row(None, None),
        _failed(),
    ]
    before = copy.deepcopy(rows)
    for row in rows:
        total_violation(row)
        scaled_slack(row, "purity_min")
        is_feasible(row)
    assert rows == before


# -- edge cases the tests found, fixed in feasibility.py ------------------------------------------------------------------------


def test_is_null_answers_for_an_int_beyond_the_float_range() -> None:
    # json.loads reads such an int from a ledger line; E1's is_feasible takes it as >= 0
    assert isinstance(is_null(10**400), bool)


def test_violations_summing_past_the_float_range_give_inf() -> None:
    row = _e1_row({"a": (-1.0, 1e-308), "b": (-1.0, 1e-308)})  # scaled -1e308 each
    assert total_violation(row) == math.inf


def test_a_slack_without_its_scaled_entry_is_not_a_zero_violation() -> None:
    row = _row({"purity_min": -0.001, "dT_cond": 4.0}, {"dT_cond": 0.4})
    assert not is_feasible(row)
    assert scaled_slack(row, "purity_min") is None  # absent reads as null here
    assert total_violation(row) == math.inf
