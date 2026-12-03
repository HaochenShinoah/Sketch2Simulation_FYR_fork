"""A proposed value for one slot, and its check against the registry and the template.

Brief B-S1, step 5 (section 7 gives :class:`Proposal`). :func:`check_proposal` lists the
problems of one proposal: the member must be verified in the COM registry for that kind
of object and access (or the slot names the probe it waits for), the unit must be the
slot's, the value must lie inside the slot's physical range, the source must be one of
``drawing``, ``answer``, ``DEFAULT``, ``llm`` and ``repair``, and a DEFAULT must name a
row of ``defaults.csv`` whose value it carries. Given the call id of the model call that
gives the value, a value of source ``llm`` must name exactly that id as its reference
(amendment 26, 26.5, item 6 (a)): the code sets it, never the model.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from ..hysys.com_facts import Registry, UnverifiedMember
from .templates import DefaultRow, Slot

SOURCES = (
    "drawing",
    "answer",
    "DEFAULT",
    "rule",
    "llm",
    "repair",
    "web",
    "user_added",
)
"""The closed list of origins (``STRUCTURE.md`` section 7): ``answer`` (the user
sheet), ``drawing`` (a kept drawing value), ``DEFAULT`` (a row of a defaults
table), ``rule`` (a named rule of the code), ``llm`` (an agent's estimate, its call
id as the reference), ``repair`` (a switch, an activation, a cap: not a physical
value), ``web`` (a saved page: open-book runs only), ``user_added`` (an answer added
after a failure, fallback A)."""
FRACTION_TOLERANCE = 1e-6
_NO_CALL_GIVEN: Any = object()
"""``check_proposal``'s ``call_id`` left out: an llm value's reference is held against no
call id (a check made inside the call, before its id is known; the door holds it against
its write's call id)."""


@dataclass(frozen=True)
class Proposal:
    object_kind: str
    object_name: str
    member: str
    access: str
    value: float | list[float] | str | bool | None
    unit: str
    source: str
    ref: str
    slot: str = ""

    def record(self) -> dict[str, Any]:
        return {
            "object_kind": self.object_kind,
            "object_name": self.object_name,
            "member": self.member,
            "access": self.access,
            "value": self.value,
            "unit": self.unit,
            "source": self.source,
            "ref": self.ref,
            "slot": self.slot,
        }


def _number(value: Any) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
    )


def _range_problems(slot: Slot, value: Any) -> list[str]:
    if slot.quantity == "condenser_type":
        return (
            [] if value in (0, 1) else [f"condenser type code {value!r} is not 0 or 1"]
        )
    if slot.name in ("composition", "splits"):
        if (
            not isinstance(value, (list, tuple))
            or not value
            or not all(_number(v) for v in value)
        ):
            return [f"{slot.name} must be a list of numbers"]
        problems = [
            f"{slot.name} item {v} lies outside [0, 1]"
            for v in value
            if not 0.0 <= v <= 1.0
        ]
        if abs(sum(value) - 1.0) > FRACTION_TOLERANCE:
            problems.append(f"{slot.name} sums to {sum(value)}, not 1")
        return problems
    if not _number(value):
        return [f"value {value!r} is not a finite number"]
    lo, hi = slot.lo, slot.hi
    if (lo is not None and value < lo) or (hi is not None and value > hi):
        return [
            f"value {value} lies outside the physical range [{lo}, {hi}] of {slot.name}"
        ]
    return []


def check_proposal(
    proposal: Proposal,
    registry: Registry,
    slot: Slot,
    defaults: Mapping[str, DefaultRow],
    *,
    call_id: Any = _NO_CALL_GIVEN,
) -> list[str]:
    """The problems of one proposal for ``slot`` (empty: it may be written).

    ``call_id``: the harness's call id of the model call that gives the value, or None
    when no model call gives it (amendment 26, 26.5, item 6 (a)). A value of source
    ``llm`` names exactly that id as its reference, which the code sets and the model
    never chooses: any other reference is refused, and so is an llm value that no call
    gives. Left out, the reference of an llm value is held against no call id."""
    problems: list[str] = []
    if (proposal.object_kind, proposal.member, proposal.access) != (
        slot.object_kind,
        slot.member,
        slot.access,
    ):
        problems.append(
            f"{proposal.object_kind}.{proposal.member} ({proposal.access}) is not the slot's"
            f" {slot.object_kind}.{slot.member} ({slot.access})"
        )
    if slot.pending:
        problems.append(
            f"{slot.object_kind}.{slot.member} waits for probe {slot.pending}"
        )
    else:
        try:
            registry.require_verified(
                proposal.object_kind, proposal.member, proposal.access
            )
        except UnverifiedMember as error:
            problems.append(str(error))
    if proposal.unit != slot.unit:
        problems.append(f"unit {proposal.unit!r} is not the slot's {slot.unit!r}")
    if proposal.source not in SOURCES:
        problems.append(f"source {proposal.source!r} is not one of {SOURCES}")
    if proposal.source == "DEFAULT":
        row = defaults.get(proposal.ref)
        if row is None:
            problems.append(f"DEFAULT {proposal.ref!r} is no row of defaults.csv")
        elif row.value is None:
            problems.append(
                f"DEFAULT {proposal.ref!r} writes no value (rule {row.rule})"
            )
        elif (
            not _number(proposal.value)
            or abs(float(proposal.value) - row.value) > 1e-12
        ):
            problems.append(
                f"DEFAULT {proposal.ref!r} is {row.value}, not {proposal.value!r}"
            )
        elif proposal.ref not in slot.default_rows:
            others = slot.default_rows[1:]
            also = f" (or by service {', '.join(map(repr, others))})" if others else ""
            problems.append(
                f"slot {slot.name} takes DEFAULT {slot.default!r}{also}, not "
                f"{proposal.ref!r}"
            )
    if not proposal.ref:
        problems.append(
            "the proposal names no reference (answer id, defaults row or call id)"
        )
    if proposal.source == "llm" and call_id is not _NO_CALL_GIVEN:
        if call_id is None:
            problems.append(
                "an llm value's reference is the call id of its model call, and this"
                f" write names no model call (its reference is {proposal.ref!r})"
            )
        elif proposal.ref != call_id:
            problems.append(
                f"an llm value's reference is its call id {call_id!r}, set by the code,"
                f" not {proposal.ref!r}"
            )
    problems += _range_problems(slot, proposal.value)
    return problems


def check_all(
    proposals: Sequence[tuple[Proposal, Slot]],
    registry: Registry,
    defaults: Mapping[str, DefaultRow],
) -> list[tuple[Proposal, list[str]]]:
    return [(p, check_proposal(p, registry, s, defaults)) for p, s in proposals]
