"""Tests of the read-only row views of E3 (sketch2sim.optim.engine.rows), on plain rows."""

from __future__ import annotations

import copy

import pytest

from sketch2sim.optim.engine.rows import (
    RowError,
    check_rows,
    converged,
    failure_label,
    search_rows,
    stage1_label,
)


def _row(eval_id, origin, status="ok", base="bc-1", label=None, **extra):
    row = {
        "eval_id": eval_id,
        "base_case_id": base,
        "origin": origin,
        "x": {"a": float(eval_id)},
        "gate": {"status": status, "failure_label": label},
    }
    row.update(extra)
    return row


ROWS = [
    _row(1, "base"),
    _row(2, "screening"),
    _row(3, "screening", "failed", label="column_unconverged"),
    _row(4, "init"),
    _row(5, "eps_pair", verifies=1),
    _row(6, "densify", "failed", label="timeout"),
    _row(7, "drift_check", verifies=4),
    _row(8, "densify"),
    _row(9, "base", base="bc-2"),
    _row(10, "verify", base="bc-2", verifies=9),
]


def test_search_rows_of_one_base_case_in_ledger_order() -> None:
    assert [r["eval_id"] for r in search_rows(ROWS, "bc-1")] == [1, 2, 3, 4, 6, 8]
    assert [r["eval_id"] for r in search_rows(ROWS, "bc-2")] == [9]
    assert search_rows(ROWS, "bc-3") == []


def test_search_rows_narrowed_by_origin() -> None:
    assert [r["eval_id"] for r in search_rows(ROWS, "bc-1", ("densify",))] == [6, 8]
    assert [r["eval_id"] for r in search_rows(ROWS, "bc-1", ("base", "init"))] == [1, 4]
    with pytest.raises(RowError):
        search_rows(ROWS, "bc-1", ("verify",))


def test_check_rows_are_apart() -> None:
    assert [r["eval_id"] for r in check_rows(ROWS, "bc-1")] == [5, 7]
    assert [r["eval_id"] for r in check_rows(ROWS, "bc-2")] == [10]


def test_stage1_labels_and_failure_labels() -> None:
    labels = {r["eval_id"]: stage1_label(r) for r in ROWS}
    assert labels == {1: 1, 2: 1, 3: 0, 4: 1, 5: 1, 6: 0, 7: 1, 8: 1, 9: 1, 10: 1}
    assert converged(ROWS[0]) and not converged(ROWS[2])
    assert failure_label(ROWS[2]) == "column_unconverged"
    assert failure_label(ROWS[5]) == "timeout"
    assert failure_label(ROWS[0]) is None


def test_views_change_no_row() -> None:
    before = copy.deepcopy(ROWS)
    search_rows(ROWS, "bc-1")
    check_rows(ROWS, "bc-1")
    [stage1_label(r) for r in ROWS]
    assert ROWS == before


@pytest.mark.parametrize(
    "row",
    [
        _row(1, "bayes"),
        _row(1, None),
        {"eval_id": 1, "base_case_id": "bc-1", "origin": "base"},
        _row(1, "base", status="unknown"),
    ],
)
def test_an_unreadable_row_is_refused(row) -> None:
    with pytest.raises(RowError):
        search_rows([row], "bc-1")
        stage1_label(row)
