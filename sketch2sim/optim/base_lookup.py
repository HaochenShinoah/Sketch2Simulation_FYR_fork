from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from sketch2sim.optim import plain_base as pb

__all__ = ["GATE_WORDS", "REGISTRY_MEMBERS", "case_lookup"]

GATE_WORDS: tuple[str, ...] = (
    "stream",
    "energy_stream",
    "column_flowsheet",
    "recycle",
    "operation",
)

REGISTRY_MEMBERS: tuple[tuple[str, str, str], ...] = (
    ("simulation_case", "Flowsheet", "get"),
    ("collection", "Item", "get"),
    ("flowsheet", "EnergyStreams.Item", "get"),
    ("flowsheet", "Operations.Item", "get"),
    ("column", "ColumnFlowsheet", "get"),
    ("column_flowsheet", "EnergyStreams.Item", "get"),
)


def case_lookup(session: Any, plan: pb.LookupPlan) -> Any:
    if not isinstance(plan, pb.LookupPlan):
        raise TypeError(f"plan must be a plain_base.LookupPlan, not {type(plan).__name__}")
    names: Mapping[str, frozenset[str]] = plan.lookup_names
    column_energy = names.get("column_energy_stream", frozenset())
    own = plan.energy_columns
    if any(not (own.get(name) or plan.column) for name in column_energy):
        raise ValueError(
            "lookup.json lists column energy streams but names no column to reach them"
        )

    def lookup(word: str, name: str) -> Any:
        if word not in GATE_WORDS:
            raise LookupError(
                f"the base folder's lookup serves no object word {word!r} "
                f"(only {', '.join(GATE_WORDS)})"
            )
        if name not in names.get(word, frozenset()):
            raise LookupError(f"the base folder's lookup serves no {word} named {name!r}")
        case = getattr(session, "case", None)
        if case is None:
            raise LookupError("no case is open: the session's HYSYS is gone")
        flowsheet = case.Flowsheet
        if word == "stream":
            return flowsheet.MaterialStreams.Item(name)
        if word == "energy_stream":
            if name in column_energy:
                column = flowsheet.Operations.Item(own.get(name) or plan.column)
                return column.ColumnFlowsheet.EnergyStreams.Item(name)
            return flowsheet.EnergyStreams.Item(name)
        operation = flowsheet.Operations.Item(name)
        if word == "column_flowsheet":
            return operation.ColumnFlowsheet
        return operation

    return lookup
