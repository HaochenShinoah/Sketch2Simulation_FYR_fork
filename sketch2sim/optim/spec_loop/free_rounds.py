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
STEPS = ("reaction", "column", "recycle")
BUILDER = "builder"
CALL_LIMIT = 110
CALL_LIMIT_ENV = "S2S_LOOP_CALL_LIMIT"
SAME_STOP_LIMIT = 8
HISTORY_SHOWN = 12


def shown_history(history: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    if len(history) <= HISTORY_SHOWN:
        return [dict(h) for h in history]
    return [dict(history[0]), *(dict(h) for h in history[-(HISTORY_SHOWN - 1) :])]


def call_limit_override(environ: Mapping[str, str]) -> int | None:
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


@dataclass
class Part:
    name: str
    action: Callable[[], Any] | None
    passed: Callable[[Any], tuple[bool, dict[str, Any]]]
    raise_cap: Callable[[], Any] | None = None
    repair: Callable[[], Any] | None = None


StepFn = Callable[[Mapping[str, Any]], Sequence[Any]]


@dataclass
class StepTable:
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
    return _NOT_IN_A_FILE_NAME.sub("_", str(name))


@dataclass
class WriteTally:
    expected: frozenset[str]
    results: list[Any] = field(default_factory=list)
    by_slot: dict[str, dict[str, Any]] = field(default_factory=dict)
    generation: int = 0

    def __post_init__(self) -> None:
        self.expected = frozenset(str(s) for s in self.expected)

    def add(self, result: Any, generation: int = 0) -> None:
        if generation != self.generation:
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
    pass


@dataclass
class FreeRounds:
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
    step_forms: Mapping[
        str, Callable[[Mapping[str, Any]], tuple[dict[str, Any], list[str]]]
    ] = field(default_factory=dict)
    step_help: Mapping[str, Any] = field(default_factory=dict)
    part_steps: Mapping[str, StepTable] = field(default_factory=dict)
    read_recycles: Callable[[], Sequence[Mapping[str, Any]]] = lambda: ()
    recycles: Sequence[str] = ()
    io_s: float = 120.0
    try_s: float = 0.0
    round_hysys_s: Callable[[str, str], float] = lambda part, kind: 0.0
    loop_deadline: (
        Callable[[str, str, tuple[str, int] | None], AbstractContextManager[Any]] | None
    ) = None
    images_b64: tuple[str, ...] = ()
    last: Any = None
    acted: Any = None
    calling: dict[str, Any] = field(default_factory=dict)
    round_: int = 0
    step_count: int = 0
    resets: int = 0
    changed: str | None = None
    undone: str | None = None
    history: list[dict[str, Any]] = field(default_factory=list)
    kept: Any = None
    same_stop: tuple[str, int] | None = None
    started: float = field(default=0.0)

    def __post_init__(self) -> None:
        if self.mode not in ("on", "off"):
            raise ValueError(f"free rounds are on or off, not {self.mode!r}")
        if self.run_agent is None:
            self.mode = "off"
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

    def _append(self, name: str, record: Mapping[str, Any]) -> None:
        with open(self.out_dir / name, "a", encoding="utf-8", newline="\n") as handle:
            handle.write(json.dumps(dict(record), default=str) + "\n")

    def _round_line(
        self, part: str, action: str, by: str, report: Any, **extra: Any
    ) -> None:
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

    def checkpoint(self, name: str) -> Path:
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
        self.checkpoints.pop(name, None)
        self.checkpoints[name] = path
        self.changed = None
        self.log("checkpoint", {"name": name, "path": str(path)})
        return Path(path)

    def reset_target(self) -> str | None:
        return list(self.checkpoints)[-1] if self.checkpoints else None

    def reset(self, name: str, *, why: str | None = None) -> None:
        with self.session.deadline(self.io_s):
            self.session.close()
        shutil.copy2(self.checkpoints[name], self.work_case)
        with self.session.deadline(self.io_s):
            self.session.open(self.work_case)
        self.resets += 1
        self.changed = None
        self.acted = None
        self.log("reset", {"checkpoint": name, **({"why": why} if why else {})})

    def _undo_changed(self, fixed_rounds: int) -> bool:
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

    def table(self, part: str) -> StepTable:
        own = self.part_steps.get(part)
        if own is not None:
            return own
        return StepTable(self.steps, self.step_checks, self.step_forms, self.step_help)

    def limit(self) -> str | None:
        if self.clock() >= self.deadline_at:
            return "wall deadline (less the end reserve)"
        if len(self.call_ids) >= self.call_limit:
            return f"call limit: {len(self.call_ids)} of {self.call_limit} model calls used"
        return None

    def count_same_stop(
        self, answer: Mapping[str, Any], part: str, passed: bool
    ) -> str | None:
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

    def check(
        self, parsed: Any, part: str, call_id: str
    ) -> tuple[dict[str, Any] | None, list[str]]:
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
                if form is not None:
                    params, more = form(params)
                    problems += more
                problems += table.checks.get(step, lambda _p: [])(params)
                checked.update(step=step, params=params)
        elif action == "reset":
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

    def ask(
        self, part: str, detail: Mapping[str, Any], report: Any
    ) -> tuple[dict[str, Any] | None, str | None, list[str]]:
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
            payload["composition_values_order"] = list(self.slots.composition_order)
        splits = {
            slot_id: list(inst.products)
            for slot_id, inst in sorted(self.slots.by_id.items())
            if getattr(inst, "products", ())
        }
        if splits:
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
        ):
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
        if self.loop_deadline is None or what == RECYCLE:
            return nullcontext()
        return self.loop_deadline(what, part, cap)

    def apply(self, answer: Mapping[str, Any], part: str, call_id: str | None) -> Any:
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
        first = self.door.seq + 1
        began = self.clock()
        out: Sequence[Any] = ({}, False)
        fatal: BaseException | None = None
        self.calling = {"by": by, "call_id": call_id, "part": part}
        try:
            with self.iterating(step, part):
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

    def remember(
        self,
        action: str,
        by: str,
        passed: bool,
        answer: Mapping[str, Any] | None = None,
    ) -> None:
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

    def fixed(self, part: Part, n: int) -> str:
        kind = self.fixed_order[min(n, len(self.fixed_order) - 1)]
        if kind == "reset_and_run" and part.repair is not None and self.changed is None:
            self.last = self.acted = part.repair()
        elif kind == "reset_and_run":
            last = list(self.checkpoints)[-1]
            self.reset(last)
            if part.action is not None:
                self.last = self.acted = part.action()
        elif kind == "raise_cap_once" and part.raise_cap is not None:
            self.last = self.acted = part.raise_cap()
        elif kind == "raise_cap_once":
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
                with self.iterating("write", part.name):
                    self.acted = self.door.write(
                        items,
                        part=part.name,
                        round_=self.round_,
                        by="fallback",
                        held=False,
                    )
        return kind

    def _clock_before_fixed(self, part: str) -> None:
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
                self.history, self.kept = [], None
                self.same_stop = None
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
                            self.mode = "switched_back"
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
                        if answer["action"] == "stop":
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
                        if same is not None:
                            raise Stop(same)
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
                self.checkpoint(part.name)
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
            reason = f"a deadline: {type(error).__name__}: {error}"
            self.log("free_rounds_stop", {"reason": reason, "part": last_part})
            return self.result(False, reason, last_part)
        return self.result(True, None, last_part)

    def note(self, part: str, action: str, by: str, report: Any, **extra: Any) -> None:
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


def pass_round0(result: Any) -> tuple[bool, dict[str, Any]]:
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
    r = dict(result or {}) if isinstance(result, Mapping) else {}
    if "step" in r and "result" in r:
        r = dict(r.get("result") or {})
    return r


def _products_known(known: Any) -> bool:
    if isinstance(known, Mapping):
        return bool(known) and all(v is True for v in known.values())
    return known is True


def pass_column(result: Mapping[str, Any] | None) -> tuple[bool, dict[str, Any]]:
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
    return False, {
        "part": part,
        "record": None if last is None else type(last).__name__,
    }


def pass_reaction(
    record: Any, *, part: str = "reaction"
) -> tuple[bool, dict[str, Any]]:
    if part not in REACTION_PARTS:
        raise StepCallError(f"part {part!r} is not a part of step reaction")
    if not isinstance(record, Mapping):
        return _no_step_record(part, record)
    return step_ok(part, record)


def pass_open_loop(
    report: Any, recycles: Sequence[Mapping[str, Any]]
) -> tuple[bool, dict[str, Any]]:
    solved = bool(getattr(report, "solved", False))
    ignored = all(bool(r.get("ignored")) for r in recycles)
    return solved and ignored, {"solved": solved, "every_recycle_ignored": ignored}


def pass_recycle(
    uid: str, record: Any, *, closed: Sequence[str] = ()
) -> tuple[bool, dict[str, Any]]:
    part = f"{RECYCLE_PART}{uid}"
    if not isinstance(record, Mapping):
        return _no_step_record(part, record)
    return step_ok(part, record, closed=closed)


ERROR_VIEW = ("class", "code", "problems", "text", "fatal", "case_changed")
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
RECYCLE_VIEW = (
    "recycle",
    "state",
    "iterations",
    "max_iterations",
    "others",
    "columns_converged",
    "recycles",
)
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


def _is_step_record(last: Any) -> bool:
    return isinstance(last, Mapping) and "step" in last and "n" in last


def last_result(last: Any) -> Any:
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
    seen = last_result(last)
    if not isinstance(seen, Mapping) or "step" not in seen or seen.get("ok"):
        return None
    error = seen.get("error")
    code = error.get("code") if isinstance(error, Mapping) else None
    return code if isinstance(code, str) and code else None


def _view(entry: Mapping[str, Any], keys: Sequence[str]) -> dict[str, Any]:
    return {k: entry[k] for k in keys if k in entry}


def _error_view(error: Mapping[str, Any], *, wrote: bool) -> dict[str, Any]:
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
