"""Free rounds: the builder agent repairs a part of the build that failed its pass test.

``STRUCTURE.md`` sections 6.1 to 6.5; ``BRIEF_B-S1_builder.md``, task 3. The build stage
runs its parts in a fixed order (:class:`Part`: a fixed action in code, then a pass test
in code). When a part fails its pass test after its fixed action, free rounds begin.
Each round is one model call (the harness name ``builder``; at most three tries inside
it): the answer is one action of the closed menu (:data:`MENU`), each with its ``reason``
and ``expect``. A refused answer costs a try, not a round. Code checks the action, does
it through the door (``writer.Door``) or a step, reads the status, runs the part's pass
test again and writes a line of ``rounds.jsonl``. After a builder's ``write`` that does
not pass a part whose fixed action may run again (:attr:`Part.again`), code runs that
action once more in the same round, with no model call
(:meth:`FreeRounds.start_again`). A checkpoint
``checkpoints/<part>.hsc`` is saved each time a part passes (``d0`` at the start; for a
part ``recycle:<name>`` the file uses the Recycle's name: :func:`checkpoint_stem`).

The long order (``STRUCTURE.md`` 6.1; task 11): a part may offer steps of its own
(:class:`StepTable`), since a step of R-S1 is another call in each part. R-S1's record
stays whole under the step record's ``result`` (no merge; H4, question 2), and the flags
of its ``error`` act (R-S1's request, lines 4 and 5): ``fatal`` ends the stage once the
record is written; ``case_changed`` sends the case back to the part's checkpoint before
another try. A step that runs outside ``call_step`` (round 0's seed) gets its record
through :meth:`FreeRounds.note_step`. The builder sees the last action's result
(:func:`last_result`).

The limits (6.4): the wall deadline of the stage, less the end reserve; at most
the run's call limit of model calls of ``reader`` and ``builder``, counted by the run's
own call ids (:func:`call_limit`: the calls before the first round and
``CALLS_PER_PART`` for each part of the run's order, never above :data:`CALL_LIMIT`;
in a development try, the override that its own lines set, :data:`CALL_LIMIT_ENV`). The
builder's tries on a column have an end of their own: :data:`SAME_STOP_LIMIT` calls in a
row of step ``column`` by the builder in one part, each stopping under the same error
code. A limit reached ends the stage unsolved, with its reason.

The switch back to the fixed menu (6.5): with the agents off, with free rounds off, or
when a free round's call ends without an accepted answer, whatever the harness's reason
for its fallback: the last try refused (``rejected_3``), the last try past its deadline or
a later try stopped by the call's budget (``deadline``), a model error (``llm_error``), a
pinned parameter not kept (``pin_not_kept``), or the model disabled (``llm_disabled``).
``free_rounds`` then reads ``"switched_back"``, a fallback, for the rest of the run (B-S1's
list "Budgets and caps"; amendment 22, 22.4, item 8). The fixed menu without a model is
the plain chooser's order: reset to the part's last checkpoint and run its fixed action
again, raise the cap once, stop; at most three fixed rounds per part.

What is not decided here: open point 6 of ``STRUCTURE.md`` (a ``write`` on a member that
has no template slot). Until it is decided such a write is refused: a ``write`` names
slots of the case only. This module holds no case name, unit tag or number of a case.
"""

from __future__ import annotations

import json
import math
import re
import shutil
import time
from collections.abc import Callable, Mapping, Sequence
from contextlib import AbstractContextManager, nullcontext
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from ..hysys import SessionError, SessionTimeout
from .proposals import SOURCES, Proposal
from .step_calls import (
    REACTION_PARTS,
    RECYCLE,
    RECYCLE_PART,
    StepCallError,
    step_ok,
)
from .values_agent import answer_conflict, citation_problems
from .writer import Door, DoorItem

MENU = ("write", "call_step", "reset", "set_cap", "stop")
LOOP_SLOTS = ("final_purity",)
"""The template slots that a free round's ``write`` may not name (amendment 82,
82.4, (p2)): a column's final purity is the loop's slot, not the builder's; the
column step's final half writes it (the ramp's goals, then the sheet's purity), and
the column's pass test reads the goal that stands. The prompt's ``slots`` leave them
out."""
STEPS = ("reaction", "column", "recycle")
BUILDER = "builder"
CALL_LIMIT = 110
"""At most this many model calls of ``reader`` and ``builder`` per run of the build
stage, the cap of :func:`call_limit` (amendment 10, item 9.1; ``RULES.md``, section 9,
which leaves its raise to the advising session): twice 55 (amendment 200, 200.1, item 2:
the loop's budget doubled, in calls and, by amendment 201, in time; a rule that looks at
no case). The 55 before it was three times the largest count of calls among the solved
loop stages of the whole case, rounded up to a multiple of 5 and at least 45 (amendment
137, 137.3, item 3). The measures, each ``calls_used`` of the run's
``loop_result.json``: loop 20261204T224808Z-77d15e, build b11c722, 15 calls (the
seventh try); loop 20261205T002218Z-00557c, build 62b6ced, 18 calls (the whole chain in
one line). Three times 18 is 54, rounded up to 55. The cap was 40 before (amendment
31, 31.5).

A test and a run of record take it (96.4, item 2; 137.3, item 4); a development try of a
whole case may set the run's limit otherwise by :data:`CALL_LIMIT_ENV` (96.4, item 1)."""
CALL_LIMIT_ENV = "S2S_LOOP_CALL_LIMIT"
"""The environment variable by which a development try's own lines set its run's call
limit (amendment 96, 96.4, item 1): a whole number of at least 1. The stage takes it
only where the run folder's ``run_case_command.json`` names the kind ``development``;
for any other run, and for a test, the limit stays :func:`call_limit`'s and the record
says that the override was refused (96.4, item 2). ``loop_result.json`` names it under
``call_limit`` (``override``, ``override_from``)."""
SAME_STOP_LIMIT = 18
"""How many calls in a row of step ``column`` by the builder in one part, each failing
under the same error code (the step record's error ``code``, as :func:`last_result`
reads it), end the build: after the last one's round line, unsolved, with the reason
"the same stop N times in a row on part P: step column, CODE", which the stage reads as
it reads a call limit reached (FIX-AGENTS, the advising session's task
of 6 December, on Haochen's approval of 17:38 UTC: the builder's tries on a column that
stop the same way again and again get an end of their own before the call limit). The
count starts again at a pass, at a call of step ``column`` with another code or none,
and in the next part; another action between two such calls (a write, a reset, a change
of the cap, a call of another step) leaves it as it is. Only mode ``on`` counts: the
fixed menu's calls are code's. A rule that looks at no case.

The number is three times the measured need (``RULES.md``, rule 24; the advising
session's order of the evening of 6 December): in the committed logs of the solved
development runs, the longest row of equal stops of the builder on a column is 2 at a
build of today's family and 6 in the seventh try of the whole case at an older build.
Three times 6 is 18. It was 8 when first built."""
HISTORY_SHOWN = 12
"""The free-round prompt's ``history`` shows at most this many of the part's actions
(request 8, answered by amendment 62, 62.11, item 2): the first and the latest
(:func:`shown_history`)."""


def shown_history(history: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """The free-round prompt's ``history``: the part's latest actions, at most
    :data:`HISTORY_SHOWN`, with its first one always among them, the part's own action
    by code (``start``, with a step's parameters), so that the fixed action's start
    parameters stay in the builder's view however many rounds follow (amendment 82,
    82.4, item 8)."""
    if len(history) <= HISTORY_SHOWN:
        return [dict(h) for h in history]
    return [dict(history[0]), *(dict(h) for h in history[-(HISTORY_SHOWN - 1) :])]


def call_limit_override(environ: Mapping[str, str]) -> int | None:
    """The call limit that :data:`CALL_LIMIT_ENV` sets in ``environ`` (amendment 96,
    96.4), or None where it is unset or empty. A value that is not a whole number of at
    least 1, written plainly, raises :class:`ValueError` (the stage ends before its
    session)."""
    raw = str(environ.get(CALL_LIMIT_ENV) or "").strip()
    if not raw:
        return None
    if re.fullmatch("[1-9][0-9]*", raw) is None:
        raise ValueError(
            f"{CALL_LIMIT_ENV}={raw!r} is refused: the call limit must be a whole"
            " number of at least 1"
        )
    return int(raw)


def call_limit(
    fill_calls: int,
    parts: int,
    calls_per_part: int,
    *,
    cap: int = CALL_LIMIT,
    override: int | None = None,
) -> dict[str, Any]:
    """The call limit of one run of stage ``loop`` (amendment 29, 29.3; capped by
    amendment 31, 31.5): the calls made before the first round (the fill's, and the web
    step's with ``--web``) plus ``calls_per_part`` (``templates.calls_per_part``) times
    the parts of the run's order; one pool for the run; never above ``cap``. Returns the
    limit with its terms, as ``loop_result.json`` gives them: ``limit``, ``form`` (the
    form's value before the cap), ``fill_calls``, ``parts``, ``calls_per_part`` and
    ``cap``. ``override`` (a development try's, :func:`call_limit_override`) is the
    limit instead, named beside the terms (``override``, ``override_from``; amendment
    96, 96.4)."""
    form = fill_calls + calls_per_part * parts
    terms: dict[str, Any] = {
        "limit": min(form, cap),
        "form": form,
        "fill_calls": fill_calls,
        "parts": parts,
        "calls_per_part": calls_per_part,
        "cap": cap,
    }
    if override is not None:
        terms.update(
            limit=int(override), override=int(override), override_from=CALL_LIMIT_ENV
        )
    return terms


FIXED_ORDER = ("reset_and_run", "raise_cap_once", "stop")
"""The fixed menu's order (6.5) when no other is given; the stage gives
``stage.PlainChooser().order``, the same."""
INSTRUCTIONS = Path(__file__).with_name("instructions") / "builder.md"

_NULLABLE_TEXT = {"type": ["string", "null"]}
ANSWER_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": [
        "action",
        "reason",
        "expect",
        "proposals",
        "step",
        "params",
        "checkpoint",
        "object",
        "value",
    ],
    "properties": {
        "action": {"type": "string", "enum": list(MENU)},
        "reason": {"type": "string"},
        "expect": {"type": "string"},
        "proposals": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": [
                    "slot_id",
                    "value",
                    "values",
                    "unit",
                    "source",
                    "ref",
                    "reason",
                ],
                "properties": {
                    "slot_id": {"type": "string"},
                    "value": {"type": ["number", "null"]},
                    "values": {"type": ["array", "null"], "items": {"type": "number"}},
                    "unit": {"type": "string"},
                    "source": {"type": "string", "enum": list(SOURCES)},
                    "ref": {"type": "string"},
                    "reason": {"type": "string"},
                },
            },
        },
        "step": {"type": ["string", "null"], "enum": [*STEPS, None]},
        "params": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["name", "value"],
                "properties": {
                    "name": {"type": "string"},
                    "value": {"type": ["number", "string", "boolean", "null"]},
                },
            },
        },
        "checkpoint": _NULLABLE_TEXT,
        "object": _NULLABLE_TEXT,
        "value": {"type": ["integer", "null"]},
    },
}
"""The builder's answer in a free round: one action of the menu, with its fields; the
fields that the action does not use are null or empty."""


@dataclass
class Part:
    """One part of the build: its fixed action (code; None for a part with no action)
    and its pass test, which gets the last action's result and returns (passed, detail).
    ``raise_cap`` is the fixed menu's "raise the cap once" for this part (the column part:
    its step again with the cap at the top of its range); without it, the fixed menu
    raises every column's cap, and the part's last result stays as it was. ``repair``,
    where given, is the fixed menu's first action in place of "reset and run" (X4 of the
    panel of 4 Dec, part ``reaction_closed``: no case reset), unless the last step said
    ``case_changed``: then the reset and the part's action come as before. ``again``,
    where given, says after a builder's ``write`` that does not pass the part whether
    the part's fixed action is to run once more (the column's parts, where the start
    rule stopped on a feed that the write may have made known: FIX-AGENTS, task 5, B;
    :meth:`FreeRounds.start_again`)."""

    name: str
    action: Callable[[], Any] | None
    passed: Callable[[Any], tuple[bool, dict[str, Any]]]
    raise_cap: Callable[[], Any] | None = None
    repair: Callable[[], Any] | None = None
    again: Callable[[], bool] | None = None


StepFn = Callable[[Mapping[str, Any]], Sequence[Any]]
"""A step: ``fn(params) -> (result, ok)`` or ``(result, ok, error)``."""


@dataclass
class StepTable:
    """The steps of one part (``STRUCTURE.md`` 6.1, the long order): what ``call_step``
    runs in it, each step's check, the step's form of the builder's flat ``params`` and
    what the prompt shows of them. A step of the same name is another call in another
    part: step ``reaction`` takes the part's mode, step ``recycle`` in part
    ``recycle:<id>`` closes that Recycle (``step_calls.make_steps``), and step ``column``
    runs its start half in part ``column_start`` and, from ``column_final`` on, the half
    that the call names or the column's state gives (``stage.half_by_state``)."""

    steps: Mapping[str, StepFn]
    checks: Mapping[str, Callable[[Mapping[str, Any]], list[str]]] = field(
        default_factory=dict
    )
    forms: Mapping[
        str, Callable[[Mapping[str, Any]], tuple[dict[str, Any], list[str]]]
    ] = field(default_factory=dict)
    help: Mapping[str, Any] = field(default_factory=dict)


_NOT_IN_A_FILE_NAME = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


def checkpoint_stem(name: str) -> str:
    """The file name, without ``.hsc``, of a part's checkpoint (``STRUCTURE.md`` 6.1):
    the part's name; for a part ``recycle:<name>``, ``recycle_<name>``, which uses the
    Recycle's name. Each character that a Windows file name cannot hold (the colon among
    them) becomes ``_``."""
    return _NOT_IN_A_FILE_NAME.sub("_", str(name))


@dataclass
class WriteTally:
    """The pass test of a part whose action writes values (round 0): each of the part's
    slots (``expected``: the values its fixed action writes) has a write since the
    part's last reset, and each one's latest write reads ``ok`` and does not read back
    different (a later write of a slot replaces its earlier outcome). A write of
    anything else (a cap, a column's specification) is not the part's and is not
    counted. Each door result counts once; a refused item counts as a failed write of
    its slot. After a reset the case holds none of them: every slot is missing again."""

    expected: frozenset[str]
    results: list[Any] = field(default_factory=list)
    by_slot: dict[str, dict[str, Any]] = field(default_factory=dict)
    generation: int = 0

    def __post_init__(self) -> None:
        self.expected = frozenset(str(s) for s in self.expected)

    def add(self, result: Any, generation: int = 0) -> None:
        if generation != self.generation:  # a reset: the case holds none of them now
            self.results.clear()
            self.by_slot.clear()
            self.generation = generation
        if not hasattr(result, "lines") or any(r is result for r in self.results):
            return
        self.results.append(result)
        for item, line in zip(getattr(result, "passed", []) or [], result.lines):
            if str(item.proposal.slot) in self.expected:
                self.by_slot[str(item.proposal.slot)] = {
                    "seq": line["seq"],
                    "ok": bool(line["ok"]) and line["read_back_ok"] is not False,
                }
        for item, problems in getattr(result, "refused", []) or []:
            if str(item.proposal.slot) in self.expected:
                self.by_slot[str(item.proposal.slot)] = {
                    "seq": None,
                    "ok": False,
                    "problems": list(problems),
                }

    def test(self, result: Any, generation: int = 0) -> tuple[bool, dict[str, Any]]:
        self.add(result, generation)
        failed = sorted(s for s, o in self.by_slot.items() if not o["ok"])
        missing = sorted(self.expected - set(self.by_slot))
        return not failed and not missing, {
            "slots": len(self.by_slot),
            "failed_slots": failed,
            "missing_slots": missing,
            "failed_seq": sorted(
                o["seq"] for o in self.by_slot.values() if not o["ok"] and o["seq"]
            ),
            "refused": sum(1 for o in self.by_slot.values() if "problems" in o),
        }


@dataclass
class Slots:
    """The slots a ``write`` may name: slot id to (template slot, object kind, object
    name), as ``values_agent.instances_for`` binds them. ``cited`` holds the run's lines
    by origin (``answer``: the sheet's entries with the converted and derived ones;
    ``drawing``: the reader's kept values): a value that cites one must equal it, as in
    round 0 (``values_agent.citation_problems``); an origin with no lines cites nothing.
    ``answers_by_slot`` (slot id -> answer entry): a composition, whatever its source,
    equals its slot's answer, as in round 0 (``values_agent.answer_conflict``)."""

    by_id: Mapping[str, Any]
    cited: Mapping[str, Mapping[str, Mapping[str, Any]]] = field(default_factory=dict)
    composition_order: Sequence[str] = ()
    answers_by_slot: Mapping[str, Mapping[str, Any]] = field(default_factory=dict)

    def item(
        self, entry: Mapping[str, Any], call_id: str
    ) -> tuple[DoorItem | None, list[str]]:
        inst = self.by_id.get(str(entry.get("slot_id")))
        if inst is None:
            return None, [
                f"{entry.get('slot_id')!r}: no slot of the case (a write on a member with no"
                " template slot is refused: STRUCTURE.md, section 12, point 6)"
            ]
        if inst.slot.name in LOOP_SLOTS:
            return None, [
                f"{entry.get('slot_id')!r}: a column's final purity is not the"
                " builder's slot: the column step's final half writes it"
            ]
        value = (
            entry.get("values")
            if entry.get("values") is not None
            else entry.get("value")
        )
        proposal = Proposal(
            inst.object_kind,
            inst.object_name,
            inst.slot.member,
            inst.slot.access,
            value,
            str(entry.get("unit", "")),
            str(entry.get("source", "")),
            call_id if entry.get("source") == "llm" else str(entry.get("ref", "")),
            inst.id,
        )
        return DoorItem(
            proposal,
            inst.slot,
            str(entry.get("reason", "")),
            by=BUILDER,
            call_id=call_id,
        ), citation_problems(
            proposal,
            inst.slot,
            self.cited,
            composition_order=self.composition_order,
            label=inst.id,
        ) + answer_conflict(
            proposal,
            inst.slot,
            self.answers_by_slot.get(inst.id),
            composition_order=self.composition_order,
            label=inst.id,
        )


@dataclass
class FreeResult:
    solved: bool
    stop_reason: str | None
    free_rounds: str
    rounds: int
    calls_used: int
    call_ids: list[str]
    last_part: str | None
    checkpoints: dict[str, str]

    def record(self) -> dict[str, Any]:
        return {
            "solved": self.solved,
            "stop_reason": self.stop_reason,
            "free_rounds": self.free_rounds,
            "rounds": self.rounds,
            "calls_used": self.calls_used,
            "call_ids": list(self.call_ids),
            "last_part": self.last_part,
            "checkpoints": dict(self.checkpoints),
        }


class Stop(RuntimeError):
    """A limit or a ``stop`` ends the build unsolved."""


@dataclass
class FreeRounds:
    """The engine of the parts and their free rounds (see the module's text)."""

    session: Any
    door: Door
    out_dir: Path
    work_case: Path
    slots: Slots
    read_status: Callable[[], Any]
    steps: Mapping[str, Callable[[Mapping[str, Any]], tuple[dict[str, Any], bool]]]
    step_checks: Mapping[str, Callable[[Mapping[str, Any]], list[str]]]
    cap_range: Callable[[str], tuple[int, int] | None]
    deadline_at: float
    log: Callable[[str, dict], None]
    run_agent: Callable[..., Any] | None = None
    agent_ctx: Any = None
    mode: str = "on"
    call_ids: list[str] = field(default_factory=list)
    call_limit: int = CALL_LIMIT
    clock: Callable[[], float] = time.monotonic
    instructions: str | None = None
    checkpoints: dict[str, Path] = field(default_factory=dict)
    columns: Sequence[str] = ()
    fixed_order: tuple[str, ...] = FIXED_ORDER
    """The fixed menu's actions in turn (6.5), from the plain chooser: each of
    :data:`FIXED_ORDER`, ending with ``stop``."""
    step_forms: Mapping[
        str, Callable[[Mapping[str, Any]], tuple[dict[str, Any], list[str]]]
    ] = field(default_factory=dict)
    """Per step, the builder's flat ``params`` (scalars, by :data:`ANSWER_SCHEMA`) to the
    step's own form, with the conversion's problems (the column: ``column_step.from_flat``).
    The converted form is what the step's check gets and what the records hold."""
    step_help: Mapping[str, Any] = field(default_factory=dict)
    """Per step, what the builder's prompt shows of its parameters (``step_params``)."""
    part_steps: Mapping[str, StepTable] = field(default_factory=dict)
    """Per part, its own steps (the long order: :class:`StepTable`); a part without them
    has ``steps``, ``step_checks``, ``step_forms`` and ``step_help``."""
    read_recycles: Callable[[], Sequence[Mapping[str, Any]]] = lambda: ()
    """Per Recycle, ``state``, ``ignored`` and ``iterations``: the ``recycles`` of each
    line's ``report`` (4.6). The short order has no Recycle: none."""
    recycles: Sequence[str] = ()
    """The Recycles by HYSYS name: a ``set_cap`` that names one writes its
    ``MaximumIterationsValue`` (in ``cap_range``'s range: R-S1's rows) under a hold of
    its own, then releases, as the registry verifies it; any other object of ``set_cap``
    is a column, and :meth:`FreeRounds.check` refuses it before the door would write its
    ``MaximumIterations`` (B-S1's request 9; amendment 67, ``STRUCTURE.md`` 6.3)."""
    io_s: float = 120.0
    """The deadline of each save, close and open of a checkpoint or a reset (the stage
    gives ``stage.OPEN_S``)."""
    try_s: float = 0.0
    """The longest that one try of the builder's call may take (the harness pin's
    ``deadline_s`` for ``builder``; the harness bounds only the tries after the first). A
    free round starts only when one try fits before the deadline less the end reserve;
    0 where no harness pin is known (a stand-in)."""
    round_hysys_s: Callable[[str, str], float] = lambda part, kind: 0.0
    """The HYSYS deadlines of one round of ``part`` by its kind (amendment 24, 24.8,
    item 1): ``free`` (one action of a free round), ``reset_and_run`` or
    ``raise_cap_once`` (the fixed menu's), ``fixed`` (a part's own action before any
    round, amendment 76, 76.4, item 2 (d)): the sum of the deadlines of the calls the
    round may make, with the checkpoint's save after a pass. A round starts only when
    the time left before :attr:`deadline_at` also holds them (beside one try of the
    builder in a free round), so the build ends by its own end, unsolved with the
    reason, and not by the wall. The stage gives ``stage.RoundDeadlines``, read from
    the constants the calls run under; 0 for a stand-in."""
    loop_deadline: (
        Callable[[str, str, tuple[str, int] | None], AbstractContextManager[Any]] | None
    ) = None
    """The raised release deadline while a Recycle iterates (amendment 87, 87.3;
    amendment 85, 85.4, item 3): the stage's context manager (``stage.LoopDeadline``),
    entered with what is done (``write``, ``set_cap`` or the step's name) and the part,
    and for a ``set_cap`` its object and new cap, around each write of the door (the
    builder's, a cap's, the fixed menu's raise of the columns' caps) and each call of a
    step other than R-S1's close (``recycle``), which raises its own (:meth:`iterating`).
    None: no raise (the short order, a stand-in)."""
    images_b64: tuple[str, ...] = ()
    """The drawing for the builder's calls: only in an open-book run with
    ``--drawing-to-builder`` (``STRUCTURE.md`` section 9; the harness refuses an image for
    ``builder`` unless the context's ``book`` is ``"open"``)."""
    last: Any = None
    acted: Any = None
    """What the part's last action gave: a step's record, a write's result, or None
    after a reset. The fixed menu's raise of the caps in a part with no raise of its own
    writes them and leaves :attr:`last` as it was, so the stage's test of part
    ``reaction_closed`` passes only where its record is this last action (amendment 88,
    88.3 (b))."""
    calling: dict[str, Any] = field(default_factory=dict)
    """Who calls the step that runs now (``by``, ``call_id``): a step gives its writes
    that origin (the rule's, or the builder's call)."""
    round_: int = 0
    step_count: int = 0
    resets: int = 0
    """How many times the working case was replaced by a checkpoint (a part's tally of
    writes starts again after each)."""
    changed: str | None = None
    """The record of the last step whose error says ``case_changed`` (R-S1's word: the
    step wrote to the case), until the case goes back to a checkpoint: :meth:`run` resets
    it to the part's checkpoint before another try (R-S1's request, lines 4 and 5)."""
    undone: str | None = None
    """The checkpoint that this round's reset for ``case_changed`` went back to; the
    builder's prompt says so (``last_result``, ``reset_to``)."""
    history: list[dict[str, Any]] = field(default_factory=list)
    """The part's record of its actions since it began, one entry each: the round, the
    action, who took it (``by``), what it named and whether the part passed after it
    (request 8, answered by amendment 62, 62.11, item 2). The free-round prompt shows
    :data:`HISTORY_SHOWN` of them as ``history``, the first always among them
    (:func:`shown_history`)."""
    kept: Any = None
    """The record of the part's last step call whose step ran (its result is not
    empty): the prompt shows it as ``last_step_result`` while the last action is another
    one, a reset among them (R-S1's proposal 1; 62.11, item 2)."""
    same_stop: tuple[str, int] | None = None
    """The builder's calls in a row of step ``column`` in this part that stopped under one
    error code: the code and how many, or None (:meth:`count_same_stop`;
    :data:`SAME_STOP_LIMIT`). Each part's start empties it."""
    started: float = field(default=0.0)

    def __post_init__(self) -> None:
        if self.mode not in ("on", "off"):
            raise ValueError(f"free rounds are on or off, not {self.mode!r}")
        if self.run_agent is None:
            self.mode = "off"  # the agents are off: the fixed menu (6.5, case a)
        self.fixed_order = tuple(self.fixed_order)
        if (
            not self.fixed_order
            or self.fixed_order[-1] != "stop"
            or not set(self.fixed_order) <= set(FIXED_ORDER)
        ):
            raise ValueError(f"no fixed menu: {self.fixed_order!r}")
        self.out_dir = Path(self.out_dir)
        (self.out_dir / "checkpoints").mkdir(parents=True, exist_ok=True)
        (self.out_dir / "steps").mkdir(parents=True, exist_ok=True)
        self.started = self.clock()

    # -- records ----------------------------------------------------------------------
    def _append(self, name: str, record: Mapping[str, Any]) -> None:
        with open(self.out_dir / name, "a", encoding="utf-8", newline="\n") as handle:
            handle.write(json.dumps(dict(record), default=str) + "\n")

    def _round_line(
        self, part: str, action: str, by: str, report: Any, **extra: Any
    ) -> None:
        """A line of ``rounds.jsonl`` with the fields that ``STRUCTURE.md`` 4.6 names, and
        nothing else (section 4: a writer adds a field only after the page names it). The
        pass test's verdict and what it found (``passed``, ``detail``) go to the event
        log as ``pass_test``, by round, part and action (review T9-r, finding 5)."""
        record = report.record() if hasattr(report, "record") else report
        if isinstance(record, Mapping) and "recycles" not in record:
            record = {**record, "recycles": list(self.read_recycles())}
        if "passed" in extra or "detail" in extra:
            self.log(
                "pass_test",
                {
                    "round": self.round_,
                    "part": part,
                    "action": action,
                    "by": by,
                    "passed": extra.pop("passed", None),
                    "detail": extra.pop("detail", None),
                },
            )
        self._append(
            "rounds.jsonl",
            {
                "round": self.round_,
                "seconds": round(self.clock() - self.started, 3),
                "action": action,
                "part": part,
                "by": by,
                "call_id": extra.pop("call_id", None),
                "answer": extra.pop("answer", None),
                "refused": extra.pop("refused", []),
                "checkpoint": extra.pop("checkpoint", None),
                "calls_used": len(self.call_ids),
                "report": record,
                **extra,
            },
        )

    # -- checkpoints ------------------------------------------------------------------
    def checkpoint(self, name: str) -> Path:
        """Save the working case (solver free) and copy it to
        ``checkpoints/<file>.hsc``, the file named by :func:`checkpoint_stem` (``_2``,
        ``_3`` and so on added when another checkpoint's file has that name). The
        checkpoint keeps ``name``: a reset names it so. The case saved is accepted as it
        is: no reset for ``case_changed`` is owed after it."""
        with self.session.deadline(self.io_s):
            self.session.save_as(self.work_case)
        path = self.checkpoints.get(name)
        if path is None:
            folder, stem = self.out_dir / "checkpoints", checkpoint_stem(name)
            taken = {Path(p) for p in self.checkpoints.values()}
            path, n = folder / f"{stem}.hsc", 1
            while path in taken:
                n += 1
                path = folder / f"{stem}_{n}.hsc"
        shutil.copy2(self.work_case, path)
        # a name saved again moves to the end: the reset target is the last one saved
        # (:meth:`reset_target`; the review of amendment 82, 82.4, (p1) to (p3), note 2)
        self.checkpoints.pop(name, None)
        self.checkpoints[name] = path
        self.changed = None
        self.log("checkpoint", {"name": name, "path": str(path)})
        return Path(path)

    def reset_target(self) -> str | None:
        """The one checkpoint that a reset of a free round may go to: the last one saved,
        the checkpoint of the last part that passed (``d0`` before any part passed;
        :meth:`checkpoint`). A reset to an earlier one is refused (amendment 82, 82.4,
        (p3)): it would take back what the later parts built, and their pass tests are
        not read again."""
        return list(self.checkpoints)[-1] if self.checkpoints else None

    def reset(self, name: str, *, why: str | None = None) -> None:
        """The working case becomes a copy of the checkpoint: close, copy, open, each
        under its deadline (a timeout ends the build unsolved: :meth:`run`). ``why``,
        when given, goes into the event (a reset for ``case_changed``)."""
        with self.session.deadline(self.io_s):
            self.session.close()
        shutil.copy2(self.checkpoints[name], self.work_case)
        with self.session.deadline(self.io_s):
            self.session.open(self.work_case)
        self.resets += 1
        self.changed = None
        self.acted = None  # the reset is the last action until another is taken
        self.log("reset", {"checkpoint": name, **({"why": why} if why else {})})

    def _undo_changed(self, fixed_rounds: int) -> bool:
        """R-S1's ``case_changed`` (its request, lines 4 and 5): the last step wrote to the
        case, so the case goes back to the part's checkpoint (the last one saved) before
        another try. The fixed menu's ``reset_and_run`` makes that reset itself, and its
        ``stop`` needs none. True when it reset."""
        if self.changed is None:
            return False
        if self.mode != "on":
            kind = self.fixed_order[min(fixed_rounds, len(self.fixed_order) - 1)]
            if kind in ("reset_and_run", "stop"):
                return False
        self.undone = list(self.checkpoints)[-1]
        self.reset(self.undone, why=f"case_changed: {self.changed}")
        self.history.append(
            {
                "round": self.round_,
                "action": "reset",
                "by": "code",
                "checkpoint": self.undone,
                "passed": False,
            }
        )
        return True

    # -- the steps of a part ------------------------------------------------------------
    def table(self, part: str) -> StepTable:
        """The steps of ``part``: its own :class:`StepTable` (``part_steps``), else the
        engine's ``steps``, ``step_checks``, ``step_forms`` and ``step_help``."""
        own = self.part_steps.get(part)
        if own is not None:
            return own
        return StepTable(self.steps, self.step_checks, self.step_forms, self.step_help)

    # -- limits -----------------------------------------------------------------------
    def limit(self) -> str | None:
        if self.clock() >= self.deadline_at:
            return "wall deadline (less the end reserve)"
        if len(self.call_ids) >= self.call_limit:
            return f"call limit: {len(self.call_ids)} of {self.call_limit} model calls used"
        return None

    def count_same_stop(
        self, answer: Mapping[str, Any], part: str, passed: bool
    ) -> str | None:
        """The count of :data:`SAME_STOP_LIMIT` after the builder's action ``answer`` in
        ``part`` (``passed``: the part's pass test after it), and the reason that ends the
        build once the count reaches the limit (else None). A call of step ``column``
        whose record fails under an error code (:func:`stop_code`) counts one more where
        the builder's previous call of that step in the part failed under the same code,
        else it starts the count at 1; a pass, or a call with another code or none, empties
        it. Any other action leaves it as it is (:attr:`same_stop`)."""
        if answer.get("action") != "call_step" or answer.get("step") != "column":
            return None
        code = None if passed else stop_code(self.last)
        if code is None:
            self.same_stop = None
            return None
        same = self.same_stop is not None and self.same_stop[0] == code
        count = self.same_stop[1] + 1 if same else 1
        self.same_stop = (code, count)
        if count < SAME_STOP_LIMIT:
            return None
        return (
            f"the same stop {count} times in a row on part {part}: step column, {code}"
        )

    # -- the check of an answer -------------------------------------------------------
    def check(
        self, parsed: Any, part: str, call_id: str
    ) -> tuple[dict[str, Any] | None, list[str]]:
        """The code's check of one answer (the harness's ``validate``)."""
        if not isinstance(parsed, Mapping):
            return None, ["the answer is not an object"]
        problems: list[str] = []
        action = parsed.get("action")
        if action not in MENU:
            return None, [f"action {action!r} is not on the menu {MENU}"]
        for key in ("reason", "expect"):
            if not str(parsed.get(key) or "").strip():
                problems.append(f"{key} is empty")
        checked: dict[str, Any] = {
            "action": action,
            "reason": parsed.get("reason"),
            "expect": parsed.get("expect"),
        }
        if action == "write":
            entries = parsed.get("proposals") or []
            if not entries:
                problems.append("a write names at least one proposal")
            items = []
            for entry in entries:
                item, more = self.slots.item(entry, call_id)
                problems += more
                if item is not None:
                    problems += [
                        f"{item.proposal.slot}: {p}"
                        for p in self.door.problems(item, read_case=False)
                    ]
                    if (
                        entry.get("source") in ("llm", "repair")
                        and not str(entry.get("reason", "")).strip()
                    ):
                        problems.append(
                            f"{item.proposal.slot}: an estimate needs its reason"
                        )
                    items.append(item)
            checked["items"] = items
        elif action == "call_step":
            table = self.table(part)
            step = parsed.get("step")
            if step not in table.steps:
                problems.append(
                    f"step {step!r} is not available here ({sorted(table.steps)})"
                )
            else:
                entries = [
                    p for p in parsed.get("params") or [] if isinstance(p, Mapping)
                ]
                names = [str(p.get("name")) for p in entries]
                twice = sorted({n for n in names if names.count(n) > 1})
                if twice:
                    problems.append(f"params name {twice} more than once")
                params: dict[str, Any] = {
                    str(p.get("name")): p.get("value") for p in entries
                }
                form = table.forms.get(step)
                if form is not None:  # the builder's scalars to the step's own form
                    params, more = form(params)
                    problems += more
                problems += table.checks.get(step, lambda _p: [])(params)
                checked.update(step=step, params=params)
        elif action == "reset":
            # a reset goes no further back than the checkpoint of the last part that
            # passed: an earlier one would take back what the parts after it built,
            # which their pass tests do not read again (amendment 82, 82.4, (p3))
            name, last = parsed.get("checkpoint"), self.reset_target()
            if name not in self.checkpoints:
                problems.append(
                    f"checkpoint {name!r} does not exist; a reset goes to {last!r}, the"
                    " checkpoint of the last part that passed (d0 before any part"
                    " passed)"
                )
            elif name != last:
                problems.append(
                    f"checkpoint {name!r} lies behind {last!r}, the checkpoint of the"
                    " last part that passed: a reset goes no further back"
                )
            checked["checkpoint"] = name
        elif action == "set_cap":
            obj, value = parsed.get("object"), parsed.get("value")
            bounds = self.cap_range(str(obj)) if obj else None
            if bounds is None:
                problems.append(f"{obj!r}: no column or Recycle with a cap range")
            elif obj not in self.recycles:
                problems.append(self._column_cap_problem(str(obj), part))
            elif not (
                isinstance(value, int)
                and not isinstance(value, bool)
                and bounds[0] <= value <= bounds[1]
            ):
                problems.append(
                    f"cap {value!r} is no whole number in [{bounds[0]}, {bounds[1]}]"
                )
            checked.update(object=obj, value=value)
        return (None, problems) if problems else (checked, [])

    def _column_cap_problem(self, column: str, part: str) -> str:
        """``set_cap`` on a column is refused in the free rounds, in every part (B-S1's
        request 9; amendment 67, 67.2, item 2, and ``STRUCTURE.md`` 6.3). The door would
        write the cap and run nothing, so the column's state could not change: in the
        run for NG3 from 6da4cf3 the builder wrote the same cap in 38 rounds with no
        change. The column runs again only through its step, whose own parameter
        ``iteration_cap`` sets the cap, as the fixed menu's raise does
        (``stage.column_raise_cap``). In a part that does not offer that step the
        problem says so."""
        offered = "column" in self.table(part).steps
        return (
            f"{column!r} is a column: set_cap would write its cap and run nothing; a"
            " column's cap is the parameter iteration_cap of the step column"
            + (
                ", which runs the column"
                if offered
                else ", which this part does not offer"
            )
        )

    # -- one free round ---------------------------------------------------------------
    def ask(
        self, part: str, detail: Mapping[str, Any], report: Any
    ) -> tuple[dict[str, Any] | None, str | None, list[str]]:
        """One model call; (the checked answer, the call id, the refused tries' problems).
        The prompt holds the part's steps (:meth:`table`), the status with its Recycles
        (4.6) and the result of the last action (:func:`last_result`; R-S1's request,
        line 5), with the checkpoint that a reset for ``case_changed`` went back to."""
        minutes = max(0.0, (self.deadline_at - self.clock()) / 60.0)
        table = self.table(part)
        status = report.record() if hasattr(report, "record") else report
        if isinstance(status, Mapping) and "recycles" not in status:
            status = {**status, "recycles": list(self.read_recycles())}
        shown = last_result(self.last)
        if self.undone is not None:
            shown = {**(shown or {}), "reset_to": self.undone}
        kept = (
            last_result(self.kept)
            if self.kept is not None and self.kept is not self.last
            else None
        )
        payload: dict[str, Any] = {
            "part": part,
            "pass_test": dict(detail),
            "status": status,
            "last_result": shown,
            "last_step_result": kept,
            "history": shown_history(self.history),
            # the one checkpoint that a reset may go to (82.4, (p3))
            "checkpoints": [c for c in [self.reset_target()] if c is not None],
            "steps": sorted(table.steps),
            "step_params": {
                s: table.help[s] for s in sorted(table.steps) if s in table.help
            },
            "slots": sorted(
                i
                for i, inst in self.slots.by_id.items()
                if getattr(getattr(inst, "slot", None), "name", None) not in LOOP_SLOTS
            ),
        }
        if self.slots.composition_order:
            # the order of a composition's values, which carry no names (as in round 0)
            payload["composition_values_order"] = list(self.slots.composition_order)
        splits = {
            slot_id: list(inst.products)
            for slot_id, inst in sorted(self.slots.by_id.items())
            if getattr(inst, "products", ())
        }
        if splits:
            # the order of each tee's split fractions: its products (as in round 0)
            payload["splits_values_order"] = splits
        payload.update(
            {
                "minutes_left": round(minutes, 1),
                "calls_left": self.call_limit - len(self.call_ids),
                "menu": list(MENU),
            }
        )
        prompt = json.dumps(payload, indent=1, default=str)
        current: dict[str, str] = {}

        def validate(parsed: Any) -> tuple[Any, list[str]]:
            return self.check(parsed, part, current.get("call_id", "builder"))

        outcome = self.run_agent(
            agent=BUILDER,
            ctx=self.agent_ctx,
            system_prompt=self.instructions
            if self.instructions is not None
            else INSTRUCTIONS.read_text(encoding="utf-8"),
            user_prompt=prompt,
            schema=ANSWER_SCHEMA,
            schema_name="free_round_action",
            validate=validate,
            fallback=lambda reason: None,
            images_b64=tuple(self.images_b64),
            # a try after the first starts only when it fits before the deadline
            budget_s=max(1.0, self.deadline_at - self.clock()),
        )
        call_id = getattr(outcome, "call_id", None)
        if call_id:
            self.call_ids.append(call_id)
        refused = [str(e) for e in getattr(outcome, "errors", []) or []]
        if getattr(outcome, "source", None) != "llm" or outcome.value is None:
            return None, call_id, refused
        answer = dict(outcome.value)
        if (
            answer.get("action") == "write"
        ):  # the reference of an estimate is the call id
            answer["items"] = [
                DoorItem(
                    _with_ref(i.proposal, call_id)
                    if i.proposal.source == "llm"
                    else i.proposal,
                    i.slot,
                    i.reason,
                    by=BUILDER,
                    call_id=call_id,
                )
                for i in answer.get("items", [])
            ]
        return answer, call_id, refused

    def iterating(
        self, what: str, part: str, cap: tuple[str, int] | None = None
    ) -> AbstractContextManager[Any]:
        """The raised release deadline around one write or one call of a step while a
        Recycle iterates (:attr:`loop_deadline`); none around R-S1's close, which raises
        the door's deadline for its own cap (``recycle_step.close``), or where the stage
        gives no :attr:`loop_deadline`."""
        if self.loop_deadline is None or what == RECYCLE:
            return nullcontext()
        return self.loop_deadline(what, part, cap)

    def apply(self, answer: Mapping[str, Any], part: str, call_id: str | None) -> Any:
        """The effect of one checked action (6.3)."""
        action = answer["action"]
        if action == "write":
            with self.iterating("write", part):
                return self.door.write(
                    list(answer["items"]),
                    part=part,
                    round_=self.round_,
                    by=BUILDER,
                    call_id=call_id,
                )
        if action == "call_step":
            return self.call_step(
                answer["step"], answer["params"], part, by=BUILDER, call_id=call_id
            )
        if action == "reset":
            self.reset(answer["checkpoint"])
            return None
        if action == "set_cap":
            # a Recycle's cap is verified written under the hold only (registry
            # recycle.MaximumIterationsValue.put); a column's either way, free as before
            recycle = answer["object"] in self.recycles
            cap = Proposal(
                "recycle" if recycle else "column_flowsheet",
                answer["object"],
                "MaximumIterationsValue" if recycle else "MaximumIterations",
                "put",
                int(answer["value"]),
                "",
                "repair",
                call_id or "set_cap",
                "cap",
            )
            # its release under the raised deadline for the new cap where the Recycle
            # iterates (87.3; 85.4, item 3)
            with self.iterating(
                "set_cap", part, (str(answer["object"]), int(answer["value"]))
            ):
                return self.door.write(
                    [
                        DoorItem(
                            cap,
                            None,
                            answer.get("reason", ""),
                            by=BUILDER,
                            call_id=call_id,
                        )
                    ],
                    part=part,
                    round_=self.round_,
                    by=BUILDER,
                    call_id=call_id,
                    held=recycle,
                )
        raise Stop(f"the builder stopped: {answer.get('reason')}")

    def call_step(
        self,
        step: str,
        params: Mapping[str, Any],
        part: str,
        *,
        by: str,
        call_id: str | None,
        fn: StepFn | None = None,
    ) -> dict[str, Any]:
        """Run a step of the part (:meth:`table`) and write its record
        ``steps/<n>_<step>.json`` (4.6). The step returns ``(result, ok)``, or ``(result,
        ok, error)`` with its own error record (R-S1's steps: their whole record as the
        result, no merge, and its ``error``). A session error (HYSYS gone, or a call past
        its deadline) is recorded and then raised: it ends the stage. So does a returned
        error that says ``fatal``; one that says ``case_changed`` sends the case back to
        the part's checkpoint before another try (:meth:`note_step`). ``fn``, where
        given, runs in place of the part's step of that name: a rule's own call of a
        step in a form that the part does not offer the builder (the stage's switch of
        the column in part ``reaction_closed``), numbered and recorded as a call of
        ``step``."""
        first = self.door.seq + 1
        began = self.clock()
        out: Sequence[Any] = ({}, False)
        fatal: BaseException | None = None
        self.calling = {"by": by, "call_id": call_id, "part": part}
        try:
            with self.iterating(step, part):  # 87.3: none around R-S1's close
                out = (fn or self.table(part).steps[step])(params)
        except SessionError as exc:
            fatal = exc
            error = {"class": type(exc).__name__, "text": str(exc)[:300], "fatal": True}
            out = ({}, False, error)
        except Exception as exc:  # noqa: BLE001 - recorded; the part's pass test decides
            out = ({}, False, {"class": type(exc).__name__, "text": str(exc)[:300]})
        if fatal is not None:
            self._step_file(
                step,
                params,
                out,
                by=by,
                call_id=call_id,
                write_seq=[first, self.door.seq] if self.door.seq >= first else None,
                seconds=self.clock() - began,
            )
            raise fatal
        return self.note_step(
            step,
            params,
            out,
            by=by,
            call_id=call_id,
            write_seq=[first, self.door.seq] if self.door.seq >= first else None,
            seconds=self.clock() - began,
        )

    def note_step(
        self,
        step: str,
        params: Mapping[str, Any],
        out: Sequence[Any],
        *,
        by: str,
        call_id: str | None,
        write_seq: Sequence[int] | None,
        seconds: float,
    ) -> dict[str, Any]:
        """The record ``steps/<n>_<step>.json`` (4.6) of a step's call: ``out`` is what
        the step returned, ``(result, ok)`` or ``(result, ok, error)``. :meth:`call_step`
        writes it so; the stage writes so a step that runs outside it, round 0's seed
        inside the door's write under round 0's own hold (``STRUCTURE.md`` 6.1, part 1),
        numbered with the others. R-S1's flags in ``error`` (its request, lines 4 and
        5): ``fatal`` (the case cannot be used) raises :class:`SessionError`, or
        :class:`SessionTimeout` for a deadline, once the record is written: it ends the
        stage, a deadline the build unsolved. ``case_changed`` (the step wrote to the
        case) sends the case back to the part's checkpoint before another try
        (:meth:`run`)."""
        record = self._step_file(
            step,
            params,
            out,
            by=by,
            call_id=call_id,
            write_seq=write_seq,
            seconds=seconds,
        )
        error = record["error"]
        if isinstance(error, Mapping) and error.get("fatal"):
            problems = "; ".join(str(p) for p in error.get("problems") or ())
            text = str(error.get("text") or problems or error.get("class"))
            timeout = error.get("class") == SessionTimeout.__name__
            raise (SessionTimeout if timeout else SessionError)(text)
        if isinstance(error, Mapping) and error.get("case_changed"):
            self.changed = f"steps/{record['n']}_{step}.json"
            self.log(
                "case_changed",
                {"step": step, "n": record["n"], "round": record["round"]},
            )
        return record

    def _step_file(
        self,
        step: str,
        params: Mapping[str, Any],
        out: Sequence[Any],
        *,
        by: str,
        call_id: str | None,
        write_seq: Sequence[int] | None,
        seconds: float,
    ) -> dict[str, Any]:
        self.step_count += 1
        record = {
            "step": step,
            "n": self.step_count,
            "round": self.round_,
            "params": dict(params),
            "by": by,
            "call_id": call_id,
            "write_seq": list(write_seq) if write_seq else None,
            "result": out[0],
            "ok": bool(out[1]),
            "seconds": round(seconds, 3),
            "error": out[2] if len(out) > 2 else None,
        }
        path = self.out_dir / "steps" / f"{self.step_count}_{step}.json"
        path.write_text(
            json.dumps(record, indent=2, default=str) + "\n",
            encoding="utf-8",
            newline="\n",
        )
        return record

    # -- the part's record (request 8) ------------------------------------------------
    def remember(
        self,
        action: str,
        by: str,
        passed: bool,
        answer: Mapping[str, Any] | None = None,
    ) -> None:
        """One entry of the part's record for the action just taken (:attr:`history`),
        and the step result kept in view (:attr:`kept`). A step's record gives the
        step, its parameters, whether it was ok and its error's class; a write gives
        its slots, a cap its object and value, each with the failed lines and the
        refused slots; a reset gives its checkpoint."""
        entry: dict[str, Any] = {"round": self.round_, "action": action, "by": by}
        last = self.last
        if _is_step_record(last):
            view = last_result(last)
            error = view.get("error")
            entry.update(
                step=last.get("step"),
                params=dict(last.get("params") or {}),
                step_ok=bool(last.get("ok")),
                error_class=error.get("class") if isinstance(error, Mapping) else None,
            )
            # the step ran and reported something; a refusal ran nothing, so the last
            # step that did stays kept (the review of (r1) to (r5), note 10)
            if view.get("result") and not (
                isinstance(error, Mapping) and error.get("class") == "refused"
            ):
                self.kept = last
        elif action in ("write", "set_cap") and answer is not None:
            if action == "write":
                entry["slots"] = [
                    str(item.proposal.slot) for item in answer.get("items") or []
                ]
            else:
                entry.update(object=answer.get("object"), value=answer.get("value"))
            lines = list(getattr(last, "lines", []) or [])
            entry["failed"] = sum(
                1
                for line in lines
                if not line.get("ok") or line.get("read_back_ok") is False
            )
            entry["refused"] = [
                str(item.proposal.slot)
                for item, _problems in getattr(last, "refused", []) or []
            ]
        elif action == "reset" and answer is not None:
            entry["checkpoint"] = answer.get("checkpoint")
        entry["passed"] = bool(passed)
        self.history.append(entry)

    # -- the fixed menu (6.5) -----------------------------------------------------------
    def fixed(self, part: Part, n: int) -> str:
        kind = self.fixed_order[min(n, len(self.fixed_order) - 1)]
        if kind == "reset_and_run" and part.repair is not None and self.changed is None:
            # the part's own repair in place of the reset and run (X4: no case reset)
            self.last = self.acted = part.repair()
        elif kind == "reset_and_run":
            last = list(self.checkpoints)[-1]
            self.reset(last)
            if part.action is not None:
                self.last = self.acted = part.action()
        elif kind == "raise_cap_once" and part.raise_cap is not None:
            self.last = self.acted = part.raise_cap()
        elif kind == "raise_cap_once":
            # a cap is no value of this part: its last result stays (a cap write must not
            # read as a passed round 0)
            columns = [c for c in self.columns if self.cap_range(c)]
            items = [
                DoorItem(
                    Proposal(
                        "column_flowsheet",
                        c,
                        "MaximumIterations",
                        "put",
                        self.cap_range(c)[1],
                        "",
                        "repair",
                        "raise_cap_once",
                        "cap",
                    ),
                    None,
                    "the fixed menu: raise the cap once",
                    by="fallback",
                )
                for c in columns
            ]
            if items:
                # the part's last action, though its last result stays (88.3 (b)); its
                # release under the raised deadline where a Recycle iterates (87.3)
                with self.iterating("write", part.name):
                    self.acted = self.door.write(
                        items,
                        part=part.name,
                        round_=self.round_,
                        by="fallback",
                        held=False,
                    )
        return kind

    # -- the run --------------------------------------------------------------------------
    def _clock_before_fixed(self, part: str) -> None:
        """The clock before a part's fixed action (amendment 76, 76.4, item 2 (d)): the
        action starts only when the time left before :attr:`deadline_at` holds its
        HYSYS deadlines (:attr:`round_hysys_s` of kind ``fixed``), as a round starts
        only when it holds the round's; else the build stops here, unsolved with the
        reason, and not by the wall in the middle of the action."""
        left = self.deadline_at - self.clock()
        if left <= 0.0:
            raise Stop("wall deadline (less the end reserve)")
        need = self.round_hysys_s(part, "fixed")
        if left < need:
            raise Stop(
                "wall deadline (less the end reserve): "
                f"{left:.0f} s left, less than the HYSYS deadlines of part {part}'s"
                f" fixed action ({need:g} s)"
            )

    def start_again(self, part: Part) -> tuple[bool, dict[str, Any]] | None:
        """The part's fixed action once more, after a builder's ``write`` that did not
        pass the part (FIX-AGENTS, task 5, B: the advising session's order of the evening
        of 6 December). It runs where the part says so (:attr:`Part.again`) and the time
        left before :attr:`deadline_at` holds the action's HYSYS deadlines
        (:attr:`round_hysys_s` of kind ``fixed``), in the same round and with no model
        call: the action by code, the part's pass test, the part's record's entry
        ``start`` and the line ``fixed`` by ``code``, as at the part's start. The call is
        the rule's, no try of the builder: :meth:`count_same_stop` does not see it.
        Returns the pass test's verdict and detail, or None where nothing ran; a short
        time raises no stop (the round goes on as today)."""
        if part.again is None or part.action is None or not part.again():
            return None
        left = self.deadline_at - self.clock()
        if left <= 0.0 or left < self.round_hysys_s(part.name, "fixed"):
            return None
        self.last = self.acted = part.action()
        ok, detail = part.passed(self.last)
        by = self.last.get("by") if _is_step_record(self.last) else None
        self.remember("start", str(by or "code"), ok)
        self._round_line(
            part.name, "fixed", "code", self.read_status(), passed=ok, detail=detail
        )
        return ok, detail

    def run(self, parts: Sequence[Part]) -> FreeResult:
        if "d0" not in self.checkpoints:
            self.checkpoint("d0")
        last_part = None
        try:
            for part in parts:
                last_part = part.name
                if part.action is not None:
                    self._clock_before_fixed(part.name)
                self.last = part.action() if part.action is not None else None
                self.acted = self.last
                ok, detail = part.passed(self.last)
                self.history, self.kept = [], None  # the part's own record
                self.same_stop = None  # SAME_STOP_LIMIT counts in one part
                by = self.last.get("by") if _is_step_record(self.last) else None
                self.remember("start", str(by or "code"), ok)
                self._round_line(
                    part.name,
                    "fixed",
                    "code",
                    self.read_status(),
                    passed=ok,
                    detail=detail,
                )
                fixed_rounds = 0
                while not ok:
                    self.undone = None
                    reason = self.limit()
                    if reason is None and self._undo_changed(fixed_rounds):
                        reason = self.limit()  # the reset took its time
                    if reason:
                        raise Stop(reason)
                    left = self.deadline_at - self.clock()
                    if self.mode == "on" and left < self.try_s:
                        raise Stop(
                            "wall deadline (less the end reserve): "
                            f"{max(left, 0.0):.0f} s left, less than one try of the"
                            f" builder ({self.try_s:g} s)"
                        )
                    # the round's own HYSYS deadlines must end before the
                    # reserve too (24.8, item 1); the menu's stop makes none
                    kind = (
                        "free"
                        if self.mode == "on"
                        else self.fixed_order[
                            min(fixed_rounds, len(self.fixed_order) - 1)
                        ]
                    )
                    need = (
                        0.0 if kind == "stop" else self.round_hysys_s(part.name, kind)
                    )
                    tries = self.try_s if self.mode == "on" else 0.0
                    if need and left < tries + need:
                        if self.mode == "on":
                            raise Stop(
                                "wall deadline (less the end reserve): "
                                f"{max(left, 0.0):.0f} s left, less than one round:"
                                f" one try of the builder ({self.try_s:g} s) and the"
                                f" round's HYSYS deadlines ({need:g} s)"
                            )
                        raise Stop(
                            "wall deadline (less the end reserve): "
                            f"{max(left, 0.0):.0f} s left, less than the HYSYS"
                            f" deadlines of the fixed menu's {kind} ({need:g} s)"
                        )
                    self.round_ += 1
                    if self.mode == "on":
                        answer, call_id, refused = self.ask(
                            part.name, detail, self.read_status()
                        )
                        if answer is None:
                            self.mode = "switched_back"  # the call ended in its fallback (6.5, c)
                            self.log(
                                "switched_back", {"part": part.name, "refused": refused}
                            )
                            self._round_line(
                                part.name,
                                "refused",
                                "fallback",
                                self.read_status(),
                                call_id=call_id,
                                refused=refused,
                            )
                            continue
                        shown = {k: v for k, v in answer.items() if k != "items"}
                        if "items" in answer:
                            shown["proposals"] = [
                                i.proposal.record() for i in answer["items"]
                            ]
                        if answer["action"] == "stop":  # its line, then the end
                            self._round_line(
                                part.name,
                                "stop",
                                "llm",
                                self.read_status(),
                                call_id=call_id,
                                answer=shown,
                                refused=refused,
                                passed=False,
                                detail=detail,
                            )
                        self.last = self.acted = self.apply(answer, part.name, call_id)
                        ok, detail = part.passed(self.last)
                        self.remember(answer["action"], BUILDER, ok, answer)
                        self._round_line(
                            part.name,
                            answer["action"],
                            "llm",
                            self.read_status(),
                            call_id=call_id,
                            answer=shown,
                            refused=refused,
                            passed=ok,
                            detail=detail,
                        )
                        same = self.count_same_stop(answer, part.name, ok)
                        if same is not None:  # its round's line stands, then the end
                            raise Stop(same)
                        if answer["action"] == "write" and not ok:
                            # the builder's write is finished (its pass test, its entry,
                            # its line); then the part's fixed action may run once more
                            again = self.start_again(part)
                            if again is not None:
                                ok, detail = again
                    else:
                        if (
                            fixed_rounds >= len(self.fixed_order)
                            or self.fixed_order[
                                min(fixed_rounds, len(self.fixed_order) - 1)
                            ]
                            == "stop"
                        ):
                            self._round_line(
                                part.name,
                                "stop",
                                "fallback",
                                self.read_status(),
                                passed=False,
                                detail=detail,
                            )
                            raise Stop(f"the fixed menu ended on part {part.name}")
                        kind = self.fixed(part, fixed_rounds)
                        fixed_rounds += 1
                        ok, detail = part.passed(self.last)
                        self._round_line(
                            part.name,
                            kind,
                            "fallback",
                            self.read_status(),
                            passed=ok,
                            detail=detail,
                        )
                self.checkpoint(part.name)  # rounds.jsonl names it as a reset does
                self._round_line(
                    part.name,
                    "passed",
                    "code",
                    self.read_status(),
                    checkpoint=part.name,
                )
        except Stop as stop:
            self.log("free_rounds_stop", {"reason": str(stop), "part": last_part})
            return self.result(False, str(stop), last_part)
        except SessionTimeout as error:
            # a release or a call past its own deadline: a limit of 6.4, so the build
            # ends unsolved with the reason (any other session error ends the stage)
            reason = f"a deadline: {type(error).__name__}: {error}"
            self.log("free_rounds_stop", {"reason": reason, "part": last_part})
            return self.result(False, reason, last_part)
        return self.result(True, None, last_part)

    def note(self, part: str, action: str, by: str, report: Any, **extra: Any) -> None:
        """A line of ``rounds.jsonl`` written by the stage (the part ``done``)."""
        self._round_line(part, action, by, report, **extra)

    def result(
        self, solved: bool, reason: str | None, last_part: str | None
    ) -> FreeResult:
        return FreeResult(
            solved,
            reason,
            self.mode,
            self.round_,
            len(self.call_ids),
            list(self.call_ids),
            last_part,
            {k: str(v) for k, v in self.checkpoints.items()},
        )


def _with_ref(proposal: Proposal, call_id: str | None) -> Proposal:
    from dataclasses import replace

    return replace(proposal, ref=call_id or proposal.ref)


# -- the pass tests of the parts (6.1) ----------------------------------------------------


def pass_round0(result: Any) -> tuple[bool, dict[str, Any]]:
    """Every write of round 0 reads ok, and no read-back differs (a read the registry
    does not verify, or records as failing under a condition, is null)."""
    lines = list(getattr(result, "lines", []) or [])
    failed = [
        line["seq"] for line in lines if not line["ok"] or line["read_back_ok"] is False
    ]
    refused = len(getattr(result, "refused", []) or [])
    return (bool(lines) and not failed and not refused), {
        "writes": len(lines),
        "failed_seq": failed,
        "refused": refused,
    }


def _column_reads(result: Any) -> dict[str, Any]:
    """The column's reads, or a step record's ``result``."""
    r = dict(result or {}) if isinstance(result, Mapping) else {}
    if "step" in r and "result" in r:
        r = dict(r.get("result") or {})
    return r


def _products_known(known: Any) -> bool:
    """Every product reads known: a mapping of product to True, or True itself."""
    if isinstance(known, Mapping):
        return bool(known) and all(v is True for v in known.values())
    return known is True


def pass_column(result: Mapping[str, Any] | None) -> tuple[bool, dict[str, Any]]:
    """Converged; 0 degrees of freedom; products known; the final pair active; and where
    the reads hold ``purity_goal_is_sheet`` (``column_step.column_state`` given the
    sheet's purity), the purity goal the sheet's: a ramp of the purity goal that stopped
    leaves the column converged on the final pair short of it (amendment 80, 80.3, item
    3). Takes the column's reads, or a step record (its ``result``). ``products_known``
    is true when every product reads known: a mapping of product to True, or True
    itself."""
    r = _column_reads(result)
    known = r.get("products_known")
    ok = (
        bool(r.get("converged"))
        and r.get("degrees_of_freedom") == 0
        and _products_known(known)
        and r.get("final_pair_active") is True
        and r.get("purity_goal_is_sheet", True) is True
    )
    shown = {
        "converged": r.get("converged"),
        "degrees_of_freedom": r.get("degrees_of_freedom"),
        "products_known": known,
        "final_pair_active": r.get("final_pair_active"),
    }
    if "purity_goal_is_sheet" in r:
        shown["purity_goal_is_sheet"] = r.get("purity_goal_is_sheet")
    return ok, shown


def pass_column_start(
    result: Mapping[str, Any] | None, start: Sequence[str]
) -> tuple[bool, dict[str, Any]]:
    """Part ``column_start`` of the long order (``STRUCTURE.md`` 6.1, part 3): converged
    on the start pair; 0 degrees of freedom; products known. ``start`` is the start pair
    of the step's call (its roles), which must be the active pair (``active_pair``, in
    any order): the final pair is part 7's. Takes the column's reads, or a step record
    (its ``result``)."""
    r = _column_reads(result)
    known, pair = r.get("products_known"), r.get("active_pair")
    on_start = isinstance(pair, (list, tuple)) and sorted(pair) == sorted(start)
    ok = (
        bool(r.get("converged"))
        and r.get("degrees_of_freedom") == 0
        and _products_known(known)
        and on_start
    )
    return ok, {
        "converged": r.get("converged"),
        "degrees_of_freedom": r.get("degrees_of_freedom"),
        "products_known": known,
        "active_pair": pair,
        "start_pair": list(start),
    }


def _no_step_record(part: str, last: Any) -> tuple[bool, dict[str, Any]]:
    """A part's last result that is no step's record (none yet, or a ``write``'s door
    results) passes nothing."""
    return False, {
        "part": part,
        "record": None if last is None else type(last).__name__,
    }


def pass_reaction(
    record: Any, *, part: str = "reaction"
) -> tuple[bool, dict[str, Any]]:
    """The pass test of a part of R-S1's step ``reaction`` (``STRUCTURE.md`` 6.1: part 2
    ``reaction``, part 6 ``reaction_resize``, part 9 ``reaction_closed``) on its step's
    record, R-S1's own or :meth:`FreeRounds.call_step`'s with R-S1's whole under
    ``result``. It is ``step_calls.step_ok``, which reads R-S1's words: at least one
    bed, every bed ``solved`` and the result's ``met`` true (``sizings_met`` in part 6;
    part 9 as part 2 since amendment 85, 85.3, (r5)), never after an error; in parts 6
    and 9 under the guard also each bed met or bound on a whole loop (amendment 127,
    127.3, item 1 (c); amendment 115, 115.4, item 5). (It read a
    bed's ``outlet_known`` before, a word no record of R-S1 holds; the advising
    session's word of 2 Dec, about 21:30.)"""
    if part not in REACTION_PARTS:
        raise StepCallError(f"part {part!r} is not a part of step reaction")
    if not isinstance(record, Mapping):
        return _no_step_record(part, record)
    return step_ok(part, record)


def pass_open_loop(
    report: Any, recycles: Sequence[Mapping[str, Any]]
) -> tuple[bool, dict[str, Any]]:
    """The status reads solved while every Recycle is still ignored."""
    solved = bool(getattr(report, "solved", False))
    ignored = all(bool(r.get("ignored")) for r in recycles)
    return solved and ignored, {"solved": solved, "every_recycle_ignored": ignored}


def pass_recycle(
    uid: str, record: Any, *, closed: Sequence[str] = ()
) -> tuple[bool, dict[str, Any]]:
    """The pass test of part ``recycle:<uid>`` (``STRUCTURE.md`` 6.1, parts 5 and 8) on
    its step's record, R-S1's own or :meth:`FreeRounds.call_step`'s with R-S1's whole
    under ``result``. It is ``step_calls.step_ok``, which reads R-S1's words: the record
    is of this Recycle and its ``state`` reads ``converged``, so does each Recycle of
    ``closed`` (closed before it, read from the result's ``others``), and every column
    of ``columns_converged`` is converged; never after an error. (It compared
    ``"Converged"``, HYSYS's word and not R-S1's, before; the advising session's word of
    2 Dec, about 21:30.)"""
    part = f"{RECYCLE_PART}{uid}"
    if not isinstance(record, Mapping):
        return _no_step_record(part, record)
    return step_ok(part, record, closed=closed)


# -- what the builder sees of the last action -----------------------------------------------

ERROR_VIEW = ("class", "code", "problems", "text", "fatal", "case_changed")
"""The keys of a step's error that the builder sees (R-S1's request, line 5)."""
BED_VIEW = (
    "name",
    "solved",
    "met",
    "sizing_met",
    "volume_m3",
    "outlet_temperature_C",
    "conversion",
    "search_end",
    "short_of_band",
    "trial_budget",
)
"""The keys of each bed of a reaction step's result that the builder sees
(``search_end``: why the bed's sizing search ended, R-S1's entry; amendment 62, 62.11,
item 3; ``short_of_band``: why a bed is met short of its band, amendment 79, (j); and
``trial_budget``, the budget its search had: amendment 85, 85.3, (r4))."""
RECYCLE_VIEW = (
    "recycle",
    "state",
    "iterations",
    "max_iterations",
    "others",
    "columns_converged",
    "recycles",
)
"""The keys of a recycle step's result that the builder sees (``recycles``: the
seed's)."""
LINE_VIEW = (
    "seq",
    "slot",
    "object_name",
    "member",
    "value",
    "unit",
    "ok",
    "error",
    "read_back",
    "read_back_ok",
)
"""The keys of a failed write's line that the builder sees."""


def _is_step_record(last: Any) -> bool:
    """A step's record (:meth:`FreeRounds._step_file`), not a write's door result."""
    return isinstance(last, Mapping) and "step" in last and "n" in last


def last_result(last: Any) -> Any:
    """What the builder sees of the last action's result (``STRUCTURE.md`` section 5:
    "the result of the last action, the failed writes"; R-S1's request, line 5). A
    step's record: ``step``, ``n``, ``ok``, its error (:data:`ERROR_VIEW`: the class,
    the problems that name the next parameters, ``fatal`` and ``case_changed``, the last
    as :func:`_error_view` gives it) and its
    result: R-S1's record read whole under ``result`` (no merge; H4, question 2), the
    reaction step's ``met``, ``sizings_met`` and each bed's :data:`BED_VIEW`, the
    recycle step's :data:`RECYCLE_VIEW`, any other step's result as it is. A write's
    door result: the number of writes, the failed lines (:data:`LINE_VIEW`) and the
    refused values with their problems. None before any action and for a reset."""
    if isinstance(last, Mapping) and "step" in last and "n" in last:
        result = last.get("result")
        own = (
            result
            if isinstance(result, Mapping) and "step" in result and "result" in result
            else None
        )
        error = last.get("error")
        if error is None and own is not None:
            error = own.get("error")
        return {
            "step": last.get("step"),
            "n": last.get("n"),
            "ok": last.get("ok"),
            "error": (
                _error_view(error, wrote=bool(last.get("write_seq")))
                if isinstance(error, Mapping)
                else error
            ),
            "result": _result_view(
                last.get("step"), own.get("result") if own is not None else result
            ),
        }
    if hasattr(last, "lines"):
        lines = list(last.lines or [])
        return {
            "writes": len(lines),
            "failed": [
                _view(line, LINE_VIEW)
                for line in lines
                if not line.get("ok") or line.get("read_back_ok") is False
            ],
            "refused": [
                {"slot": item.proposal.slot, "problems": list(problems)}
                for item, problems in getattr(last, "refused", []) or []
            ],
        }
    return None


def stop_code(last: Any) -> str | None:
    """The error code of a step's record that failed (``ok`` false), as the builder sees
    it (:func:`last_result`: the record's own error, else R-S1's under its ``result``);
    None for a record that passed, an error without a code, or anything else
    (:data:`SAME_STOP_LIMIT`)."""
    seen = last_result(last)
    if not isinstance(seen, Mapping) or "step" not in seen or seen.get("ok"):
        return None
    error = seen.get("error")
    code = error.get("code") if isinstance(error, Mapping) else None
    return code if isinstance(code, str) and code else None


def _view(entry: Mapping[str, Any], keys: Sequence[str]) -> dict[str, Any]:
    return {k: entry[k] for k in keys if k in entry}


def _error_view(error: Mapping[str, Any], *, wrote: bool) -> dict[str, Any]:
    """A step's error as the builder sees it (:data:`ERROR_VIEW`), with ``case_changed``
    as the step says it (true: code has reset the case to the part's checkpoint). Where
    the step does not say it, false when its record holds no write of the door
    (``wrote`` False): a refused call that left the case as it was says so, and no reset
    is owed for it (B-S1's answer to amendment 73, 73.4, item 9); and left out when the
    step wrote (a column step's stop after its preparation's writes, a step that
    raised after a write), since the case then changed and code made no reset for it:
    neither value would be true (the review's point 1)."""
    shown = _view(error, ERROR_VIEW)
    said = shown.pop("case_changed", None)
    if said is not None:
        shown["case_changed"] = bool(said)
    elif not wrote:
        shown["case_changed"] = False
    return shown


def _result_view(step: Any, result: Any) -> Any:
    if not isinstance(result, Mapping):
        return result
    if step == "reaction":
        shown = _view(result, ("met", "sizings_met"))
        beds = result.get("beds")
        if isinstance(beds, Sequence) and not isinstance(beds, str):
            shown["beds"] = [
                _view(bed, BED_VIEW) if isinstance(bed, Mapping) else bed
                for bed in beds
            ]
        return shown
    if step == "recycle":
        return _view(result, RECYCLE_VIEW)
    return dict(result)


def finite(value: Any) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
    )
