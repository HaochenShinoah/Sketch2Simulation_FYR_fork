from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from sketch2sim.optim.evaluator import CHECK_ORIGINS, SEARCH_ORIGINS

__all__ = [
    "RowError",
    "check_rows",
    "converged",
    "failure_label",
    "search_rows",
    "stage1_label",
]

Row = Mapping[str, Any]


class RowError(ValueError):
    """A row E3 cannot read: no origin of the seven, or no gate record."""


def _origin(row: Row) -> str:
    origin = row.get("origin")
    if origin not in SEARCH_ORIGINS and origin not in CHECK_ORIGINS:
        raise RowError(f"row {row.get('eval_id')!r}: origin {origin!r} is unknown")
    return origin


def _gate(row: Row) -> Mapping[str, Any]:
    gate = row.get("gate")
    if not isinstance(gate, Mapping) or gate.get("status") not in ("ok", "failed"):
        raise RowError(
            f"row {row.get('eval_id')!r}: the gate record has no status 'ok' or "
            "'failed'"
        )
    return gate


def search_rows(
    rows: Iterable[Row], base_case_id: str, origins: Sequence[str] | None = None
) -> list[Row]:
    """The search rows of one base case, in ledger order; ``origins`` narrows them to
    some of the four search origins."""
    wanted = tuple(SEARCH_ORIGINS if origins is None else origins)
    unknown = [o for o in wanted if o not in SEARCH_ORIGINS]
    if unknown:
        raise RowError(
            f"{unknown} are not search origins ({', '.join(SEARCH_ORIGINS)})"
        )
    return [
        row
        for row in rows
        if _origin(row) in wanted and row.get("base_case_id") == base_case_id
    ]


def check_rows(rows: Iterable[Row], base_case_id: str) -> list[Row]:
    """The check rows of one base case, in ledger order: they are never counted and
    never train a model (B2)."""
    return [
        row
        for row in rows
        if _origin(row) in CHECK_ORIGINS and row.get("base_case_id") == base_case_id
    ]


def stage1_label(row: Row) -> int:
    """1 when stage 1 of the gate passed (``status`` ``ok``), 0 when it failed."""
    return 1 if _gate(row)["status"] == "ok" else 0


def converged(row: Row) -> bool:
    """Whether stage 1 passed: the row carries stage-2 slacks and results."""
    return stage1_label(row) == 1


def failure_label(row: Row) -> str | None:
    """The stage-1 failure label of a failed row (``None`` on a row that passed)."""
    gate = _gate(row)
    return None if gate["status"] == "ok" else gate.get("failure_label")
