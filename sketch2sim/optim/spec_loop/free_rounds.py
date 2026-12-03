"""Free rounds: the builder agent repairs a part of the build that failed its pass test.

``STRUCTURE.md`` sections 6.1 to 6.5; ``BRIEF_B-S1_builder.md``, task 3. The build stage
runs its parts in a fixed order (:class:`Part`: a fixed action in code, then a pass test
in code). When a part fails its pass test after its fixed action, free rounds begin.
Each round is one model call (the harness name ``builder``; at most three tries inside
it): the answer is one action of the closed menu (:data:`MENU`), each with its ``reason``
and ``expect``. A refused answer costs a try, not a round. Code checks the action, does
it through the door (``writer.Door``) or a step, reads the status, runs the part's pass
test again and writes a line of ``rounds.jsonl``. A checkpoint
``checkpoints/<part>.hsc`` is saved each time a part passes (``d0`` at the start).

The limits (6.4): the wall deadline of the stage, less the end reserve; at most
:data:`CALL_LIMIT` model calls of ``reader`` and ``builder`` in this run, counted by the
run's own call ids. A limit reached ends the stage unsolved, with its reason.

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
import shutil
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from ..hysys import SessionError, SessionTimeout
from .proposals import SOURCES, Proposal
from .step_calls import REACTION_PARTS, RECYCLE_PART, StepCallError, step_ok
from .values_agent import citation_problems
from .writer import Door, DoorItem

MENU = ("write", "call_step", "reset", "set_cap", "stop")
STEPS = ("reaction", "column", "recycle")
BUILDER = "builder"
CALL_LIMIT = 40
"""At most this many model calls of ``reader`` and ``builder`` per run of the build
stage (amendment 10, item 9.1)."""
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
    raises every column's cap, and the part's last result stays as it was."""

    name: str
    action: Callable[[], Any] | None
    passed: Callable[[Any], tuple[bool, dict[str, Any]]]
    raise_cap: Callable[[], Any] | None = None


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
    round 0 (``values_agent.citation_problems``); an origin with no lines cites nothing."""

    by_id: Mapping[str, Any]
    cited: Mapping[str, Mapping[str, Mapping[str, Any]]] = field(default_factory=dict)
    composition_order: Sequence[str] = ()

    def item(
        self, entry: Mapping[str, Any], call_id: str
    ) -> tuple[DoorItem | None, list[str]]:
        inst = self.by_id.get(str(entry.get("slot_id")))
        if inst is None:
            return None, [
                f"{entry.get('slot_id')!r}: no slot of the case (a write on a member with no"
                " template slot is refused: STRUCTURE.md, section 12, point 6)"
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
    read_recycles: Callable[[], Sequence[Mapping[str, Any]]] = lambda: ()
    io_s: float = 120.0
    """The deadline of each save, close and open of a checkpoint or a reset (the stage
    gives ``stage.OPEN_S``)."""
    try_s: float = 0.0
    """The longest that one try of the builder's call may take (the harness pin's
    ``deadline_s`` for ``builder``; the harness bounds only the tries after the first). A
    free round starts only when one try fits before the deadline less the end reserve;
    0 where no harness pin is known (a stand-in)."""
    """Per Recycle, ``state``, ``ignored`` and ``iterations``: the ``recycles`` of each
    line's ``report`` (4.6). The short order has no Recycle: none."""
    images_b64: tuple[str, ...] = ()
    """The drawing for the builder's calls: only in an open-book run with
    ``--drawing-to-builder`` (``STRUCTURE.md`` section 9; the harness refuses an image for
    ``builder`` unless the context's ``book`` is ``"open"``)."""
    last: Any = None
    calling: dict[str, Any] = field(default_factory=dict)
    """Who calls the step that runs now (``by``, ``call_id``): a step gives its writes
    that origin (the rule's, or the builder's call)."""
    round_: int = 0
    step_count: int = 0
    resets: int = 0
    """How many times the working case was replaced by a checkpoint (a part's tally of
    writes starts again after each)."""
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
        """Save the working case (solver free) and copy it to ``checkpoints/<name>.hsc``."""
        with self.session.deadline(self.io_s):
            self.session.save_as(self.work_case)
        path = self.out_dir / "checkpoints" / f"{name}.hsc"
        shutil.copy2(self.work_case, path)
        self.checkpoints[name] = path
        self.log("checkpoint", {"name": name, "path": str(path)})
        return path

    def reset(self, name: str) -> None:
        """The working case becomes a copy of the checkpoint: close, copy, open, each
        under its deadline (a timeout ends the build unsolved: :meth:`run`)."""
        with self.session.deadline(self.io_s):
            self.session.close()
        shutil.copy2(self.checkpoints[name], self.work_case)
        with self.session.deadline(self.io_s):
            self.session.open(self.work_case)
        self.resets += 1
        self.log("reset", {"checkpoint": name})

    # -- limits -----------------------------------------------------------------------
    def limit(self) -> str | None:
        if self.clock() >= self.deadline_at:
            return "wall deadline (less the end reserve)"
        if len(self.call_ids) >= self.call_limit:
            return f"call limit: {len(self.call_ids)} of {self.call_limit} model calls used"
        return None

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
                        f"{item.proposal.slot}: {p}" for p in self.door.problems(item)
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
            step = parsed.get("step")
            if step not in self.steps:
                problems.append(
                    f"step {step!r} is not available here ({sorted(self.steps)})"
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
                form = self.step_forms.get(step)
                if form is not None:  # the builder's scalars to the step's own form
                    params, more = form(params)
                    problems += more
                problems += self.step_checks.get(step, lambda _p: [])(params)
                checked.update(step=step, params=params)
        elif action == "reset":
            name = parsed.get("checkpoint")
            if name not in self.checkpoints:
                problems.append(
                    f"checkpoint {name!r} does not exist ({sorted(self.checkpoints)})"
                )
            checked["checkpoint"] = name
        elif action == "set_cap":
            obj, value = parsed.get("object"), parsed.get("value")
            bounds = self.cap_range(str(obj)) if obj else None
            if bounds is None:
                problems.append(f"{obj!r}: no column or Recycle with a cap range")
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

    # -- one free round ---------------------------------------------------------------
    def ask(
        self, part: str, detail: Mapping[str, Any], report: Any
    ) -> tuple[dict[str, Any] | None, str | None, list[str]]:
        """One model call; (the checked answer, the call id, the refused tries' problems)."""
        minutes = max(0.0, (self.deadline_at - self.clock()) / 60.0)
        prompt = json.dumps(
            {
                "part": part,
                "pass_test": dict(detail),
                "status": report.record() if hasattr(report, "record") else report,
                "checkpoints": sorted(self.checkpoints),
                "steps": sorted(self.steps),
                "step_params": {
                    s: self.step_help[s]
                    for s in sorted(self.steps)
                    if s in self.step_help
                },
                "slots": sorted(self.slots.by_id),
                "minutes_left": round(minutes, 1),
                "calls_left": self.call_limit - len(self.call_ids),
                "menu": list(MENU),
            },
            indent=1,
            default=str,
        )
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

    def apply(self, answer: Mapping[str, Any], part: str, call_id: str | None) -> Any:
        """The effect of one checked action (6.3)."""
        action = answer["action"]
        if action == "write":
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
            cap = Proposal(
                "column_flowsheet",
                answer["object"],
                "MaximumIterations",
                "put",
                int(answer["value"]),
                "",
                "repair",
                call_id or "set_cap",
                "cap",
            )
            return self.door.write(
                [
                    DoorItem(
                        cap, None, answer.get("reason", ""), by=BUILDER, call_id=call_id
                    )
                ],
                part=part,
                round_=self.round_,
                by=BUILDER,
                call_id=call_id,
                held=False,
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
    ) -> dict[str, Any]:
        """Run a step and write its record ``steps/<n>_<step>.json`` (4.6). The step
        returns ``(result, ok)``, or ``(result, ok, error)`` with its own error record. A
        session error (HYSYS gone, or a call past its deadline) is recorded and then
        raised: it ends the stage."""
        self.step_count += 1
        first = self.door.seq + 1
        began = self.clock()
        error = None
        result: dict[str, Any] = {}
        ok = False
        fatal: BaseException | None = None
        self.calling = {"by": by, "call_id": call_id}
        try:
            out = self.steps[step](params)
            result, ok = out[0], out[1]
            error = out[2] if len(out) > 2 else None
        except SessionError as exc:
            fatal = exc
            error = {"class": type(exc).__name__, "text": str(exc)[:300], "fatal": True}
        except Exception as exc:  # noqa: BLE001 - recorded; the part's pass test decides
            error = {"class": type(exc).__name__, "text": str(exc)[:300]}
        record = {
            "step": step,
            "n": self.step_count,
            "round": self.round_,
            "params": dict(params),
            "by": by,
            "call_id": call_id,
            "write_seq": [first, self.door.seq] if self.door.seq >= first else None,
            "result": result,
            "ok": bool(ok),
            "seconds": round(self.clock() - began, 3),
            "error": error,
        }
        path = self.out_dir / "steps" / f"{self.step_count}_{step}.json"
        path.write_text(
            json.dumps(record, indent=2, default=str) + "\n",
            encoding="utf-8",
            newline="\n",
        )
        if fatal is not None:
            raise fatal
        return record

    # -- the fixed menu (6.5) -----------------------------------------------------------
    def fixed(self, part: Part, n: int) -> str:
        kind = self.fixed_order[min(n, len(self.fixed_order) - 1)]
        if kind == "reset_and_run":
            last = list(self.checkpoints)[-1]
            self.reset(last)
            if part.action is not None:
                self.last = part.action()
        elif kind == "raise_cap_once" and part.raise_cap is not None:
            self.last = part.raise_cap()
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
                self.door.write(
                    items, part=part.name, round_=self.round_, by="fallback", held=False
                )
        return kind

    # -- the run --------------------------------------------------------------------------
    def run(self, parts: Sequence[Part]) -> FreeResult:
        if "d0" not in self.checkpoints:
            self.checkpoint("d0")
        last_part = None
        try:
            for part in parts:
                last_part = part.name
                self.last = part.action() if part.action is not None else None
                ok, detail = part.passed(self.last)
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
                    reason = self.limit()
                    if reason:
                        raise Stop(reason)
                    left = self.deadline_at - self.clock()
                    if self.mode == "on" and left < self.try_s:
                        raise Stop(
                            "wall deadline (less the end reserve): "
                            f"{max(left, 0.0):.0f} s left, less than one try of the"
                            f" builder ({self.try_s:g} s)"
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
                        self.last = self.apply(answer, part.name, call_id)
                        ok, detail = part.passed(self.last)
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
                name = self.checkpoint(part.name).stem
                self._round_line(
                    part.name, "passed", "code", self.read_status(), checkpoint=name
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


def pass_column(result: Mapping[str, Any] | None) -> tuple[bool, dict[str, Any]]:
    """Converged; 0 degrees of freedom; products known; the final pair active. Takes the
    column's reads, or a step record (its ``result``). ``products_known`` is true when
    every product reads known: a mapping of product to True, or True itself."""
    r = dict(result or {}) if isinstance(result, Mapping) else {}
    if "step" in r and "result" in r:
        r = dict(r.get("result") or {})
    known = r.get("products_known")
    products_known = (
        bool(known) and all(v is True for v in known.values())
        if isinstance(known, Mapping)
        else known is True
    )
    ok = (
        bool(r.get("converged"))
        and r.get("degrees_of_freedom") == 0
        and products_known
        and r.get("final_pair_active") is True
    )
    return ok, {
        "converged": r.get("converged"),
        "degrees_of_freedom": r.get("degrees_of_freedom"),
        "products_known": known,
        "final_pair_active": r.get("final_pair_active"),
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
    ``result``. It is ``step_calls.step_ok``, which reads R-S1's words: every bed
    ``solved`` and the result's ``met`` true (``sizings_met`` in part 6; ``met`` alone in
    part 9), never after an error. (It read a bed's ``outlet_known`` before, a word no
    record of R-S1 holds; the advising session's word of 2 Dec, about 21:30.)"""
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


def finite(value: Any) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
    )
