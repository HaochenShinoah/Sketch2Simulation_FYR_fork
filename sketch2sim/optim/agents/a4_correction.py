"""Agent A4: the self-correction of a run (stream A-S3; ``BRIEF_A-S3_self_correction.md``).

A4 reacts to three triggers that the observer of a run (``monitor.A4Observer``) finds in
E1's rows: a crash of HYSYS (``crash``), a cluster of failed points (``cluster``) and a
base case that does not converge (``base_unconverged``). It chooses one action from a
closed menu; a check in code accepts or refuses the choice; code applies it. Tier 1 of
the menu is ``continue``, ``reset``, ``restart`` and ``stop``; ``shrink_bound`` (tier 2)
and ``relax_limit`` (tier 3) are never offered until they are built.

This module holds what both the observer and the agent use: the menu, the trigger and the
decision, the actions available for a trigger (worked out in code), the labelled fallback
and the events log of a search folder (``a4_events.jsonl``). It imports no harness at
module level, so the observer runs with the agents off and before B-S2's harness is
merged.

What reaches the model is built from fractions of an interval, counts and ids only: no
value or bound in natural units, no drawing and no text of any case (amendment 6, list
"A-S3", item 10; RULES.md rule 16).
"""

from __future__ import annotations

import hashlib
import json
import os
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

__all__ = [
    "BASE_MENU",
    "CLOSING_EVENTS",
    "EVENTS_FILE",
    "MENU",
    "SUMMARY_FILE",
    "TIER",
    "TRIGGER_KINDS",
    "A4Decision",
    "A4State",
    "EventsLog",
    "Trigger",
    "VariableView",
    "available_actions",
    "fallback",
    "trigger_id",
]

MENU: tuple[str, ...] = (
    "continue",
    "reset",
    "restart",
    "shrink_bound",
    "relax_limit",
    "stop",
)
"""The closed menu (brief section 1). Structural changes and "mark region" are not built
(RULES.md section 10)."""

BASE_MENU: tuple[str, ...] = ("continue", "reset", "restart", "stop")
"""The menu of the trigger ``base_unconverged`` (brief step 3)."""

RESET_MODES: tuple[str, ...] = ("once", "cold_rest_of_run")

TRIGGER_KINDS: tuple[str, ...] = ("crash", "cluster", "base_unconverged")

TIER = 1
"""The highest tier of the menu that is built: 1 (``shrink_bound`` waits for tier 2,
``relax_limit`` for tier 3 and Haochen's answer to question 2)."""

EVENTS_FILE = "a4_events.jsonl"
SUMMARY_FILE = "a4_summary.json"

CLOSING_EVENTS: tuple[str, ...] = ("decision", "not_asked", "not_decided", "a4_error")
"""The lines that close a trigger: it is never asked again (brief step 2)."""


def trigger_id(kind: str, eval_ids: Iterable[int]) -> str:
    """SHA-256 of the kind and the sorted ``eval_id`` s of the trigger's window."""
    text = kind + ":" + ",".join(str(i) for i in sorted(int(i) for i in eval_ids))
    return hashlib.sha256(text.encode("ascii")).hexdigest()


@dataclass(frozen=True)
class Trigger:
    """One trigger: its kind, the ``eval_id`` s of its window (ledger order) and the
    ``eval_id`` of the row whose arrival found it."""

    kind: str
    eval_ids: tuple[int, ...]
    at_eval_id: int
    trigger_id: str = field(init=False)

    def __post_init__(self) -> None:
        if self.kind not in TRIGGER_KINDS:
            raise ValueError(f"trigger kind {self.kind!r} is none of {TRIGGER_KINDS}")
        if not self.eval_ids or self.at_eval_id not in self.eval_ids:
            raise ValueError("a trigger's window holds the row that found it")
        object.__setattr__(self, "trigger_id", trigger_id(self.kind, self.eval_ids))


@dataclass(frozen=True)
class VariableView:
    """What A4 may know of a candidate variable: its id, unit and class, whether it is
    searched, and its interval and base point (used in code to make fractions; never
    shown to the model in natural units)."""

    id: str
    unit: str
    cls: str | None
    lower: float
    upper: float
    initial: float
    searched: bool

    def fraction(self, value: Any) -> float | None:
        """``value`` as a fraction of the interval, clipped to [0, 1]; None when it is not
        a finite number or the interval is empty."""
        try:
            x, lo, up = float(value), float(self.lower), float(self.upper)
        except (TypeError, ValueError):
            return None
        if not (x == x and lo == lo and up == up) or not up > lo:
            return None
        return min(1.0, max(0.0, (x - lo) / (up - lo)))


def variable_views(source: Any) -> tuple[VariableView, ...]:
    """The variables of a parsed ``variables.json`` (``VariablesFile``), of a
    ``SearchSpec``, or a sequence of :class:`VariableView`."""
    if source is None:
        raise ValueError("A4 needs the run's variables")
    if isinstance(source, Sequence) and all(
        isinstance(v, VariableView) for v in source
    ):
        return tuple(source)
    if hasattr(source, "candidates"):  # a SearchSpec: no unit and no class
        return tuple(
            VariableView(c.id, "-", None, c.lower, c.upper, c.initial, bool(c.searched))
            for c in source.candidates
        )
    views = []
    for v in source.variables:
        bounds = v.numeric_bounds()
        if bounds is None or v.initial is None:
            raise ValueError(f"{v.id}: A4 needs its bounds and initial value")
        views.append(
            VariableView(
                v.id,
                str(v.unit),
                v.class_,
                bounds[0],
                bounds[1],
                float(v.initial),
                bool(v.opposed_by),
            )
        )
    return tuple(views)


@dataclass(frozen=True)
class A4State:
    """What the observer knows when a trigger is decided (built in code)."""

    trigger: Trigger
    window: tuple[Mapping[str, Any], ...]
    variables: tuple[VariableView, ...]
    phase: str
    budget_used: int
    budget_total: int | None
    restarts_without_solve: int
    restarts_by_a4: int
    max_restarts_by_a4: int
    cold: bool
    earlier: tuple[Mapping[str, Any], ...] = ()
    shrunk: tuple[str, ...] = ()
    before_boundary: bool = False
    heuristic_limits: tuple[str, ...] = ()
    tier: int = TIER


@dataclass(frozen=True)
class A4Decision:
    """One decision: the action, its arguments (null when unused), the reason, and where
    it came from (``llm`` or ``fallback``, with the harness's call id and tries)."""

    action: str
    reset_mode: str | None = None
    variable_id: str | None = None
    new_lower_u: float | None = None
    new_upper_u: float | None = None
    limit_id: str | None = None
    relax_fraction: float | None = None
    reason: str = ""
    source: str = "llm"
    fallback_reason: str | None = None
    call_id: str | None = None
    tries: int = 0

    ARGUMENTS = (
        "reset_mode",
        "variable_id",
        "new_lower_u",
        "new_upper_u",
        "limit_id",
        "relax_fraction",
    )

    def args(self) -> dict[str, Any]:
        """The arguments that are set."""
        return {
            k: getattr(self, k) for k in self.ARGUMENTS if getattr(self, k) is not None
        }


def fallback(reason: str) -> A4Decision:
    """The labelled fallback: ``continue``, so that only the G2 ladder acts (brief step 3)."""
    return A4Decision(
        "continue",
        reason="labelled fallback: the G2 ladder only",
        source="fallback",
        fallback_reason=str(reason),
    )


def available_actions(trigger: Trigger, state: A4State) -> dict[str, dict[str, Any]]:
    """The actions open for this trigger, each with its limits (brief step 3), worked out
    in code from the state; the model sees exactly these."""
    menu: dict[str, dict[str, Any]] = {"continue": {}}
    modes = ["once"] + ([] if state.cold else ["cold_rest_of_run"])
    menu["reset"] = {"reset_mode": modes}
    if (
        trigger.kind != "crash"  # G1 restarted HYSYS already
        and state.restarts_without_solve <= 1  # one restart stays in reserve under 3
        and state.restarts_by_a4 < state.max_restarts_by_a4
    ):
        menu["restart"] = {
            "restarts_left_for_a4": state.max_restarts_by_a4 - state.restarts_by_a4
        }
    if trigger.kind != "base_unconverged":
        searched = [v.id for v in state.variables if v.searched and v.cls != "hard"]
        shrinkable = [v for v in searched if v not in state.shrunk]
        if state.tier >= 2 and state.before_boundary and shrinkable:
            menu["shrink_bound"] = {
                "variable_id": shrinkable,
                "min_width_fraction": 0.5,
            }
        if state.tier >= 3 and state.heuristic_limits:
            menu["relax_limit"] = {
                "limit_id": list(state.heuristic_limits),
                "max_fraction": 0.10,
            }
    menu["stop"] = {}
    return {action: menu[action] for action in MENU if action in menu}


# -- the events log of a search folder (brief step 4) -----------------------------------------


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


class EventsLog:
    """``<search folder>/a4_events.jsonl``: one JSON object per line, appended, flushed and
    synced. A torn last line (a stop in the middle of a write) is cut when the file is
    opened; every complete line is kept."""

    def __init__(self, path: str | os.PathLike[str]) -> None:
        self.path = Path(path)
        self.lines: list[dict[str, Any]] = []
        if self.path.exists():
            data = self.path.read_bytes()
            end = data.rfind(b"\n") + 1
            for number, line in enumerate(data[:end].split(b"\n")[:-1], start=1):
                try:
                    item = json.loads(line.decode("utf-8"))
                except (UnicodeDecodeError, ValueError) as error:
                    raise ValueError(f"{self.path}, line {number}: {error}") from None
                if not isinstance(item, dict) or "event" not in item:
                    raise ValueError(f"{self.path}, line {number}: not an A4 event")
                self.lines.append(item)
            if end < len(data):
                with open(self.path, "r+b") as handle:
                    handle.truncate(end)

    def append(self, event: Mapping[str, Any]) -> dict[str, Any]:
        item = {**event}
        item.setdefault("utc", utc_now())
        text = json.dumps(item, ensure_ascii=True, allow_nan=False, default=str)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.path, "ab") as handle:
            handle.write((text + "\n").encode("ascii"))
            handle.flush()
            os.fsync(handle.fileno())
        stored = json.loads(text)
        self.lines.append(stored)
        return stored

    def of(self, *events: str) -> list[dict[str, Any]]:
        return [line for line in self.lines if line.get("event") in events]

    def closed(self) -> set[str]:
        """The trigger ids that have a closing line."""
        return {
            str(line.get("trigger_id"))
            for line in self.of(*CLOSING_EVENTS)
            if line.get("trigger_id")
        }
