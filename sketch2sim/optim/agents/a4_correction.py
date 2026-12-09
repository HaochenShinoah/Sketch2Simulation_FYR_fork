from __future__ import annotations

import dataclasses
import hashlib
import json
import os
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

__all__ = [
    "AGENT",
    "BASE_MENU",
    "CHECK_PHASE",
    "CLOSING_EVENTS",
    "EVENTS_FILE",
    "LAST_PHASE",
    "LAST_PHASE_REASONS",
    "MENU",
    "SCHEMA",
    "SCHEMA_NAME",
    "STOP_WITHHELD",
    "STOP_WITHHELD_BASE",
    "STOP_WITHHELD_CHECK",
    "STOP_WITHHELD_CRASH",
    "STOP_WITHHELD_RESUME",
    "SUMMARY_FILE",
    "SYSTEM_PROMPT",
    "TIER",
    "TRIGGER_KINDS",
    "WITHHELD_CASES",
    "WITHHELD_EVENT",
    "A4Decider",
    "A4Decision",
    "A4State",
    "EventsLog",
    "Trigger",
    "VariableView",
    "available_actions",
    "build_prompt",
    "fallback",
    "make_decider",
    "trigger_id",
    "validate",
    "withheld_actions",
    "withheld_case",
    "withheld_reason",
]

MENU: tuple[str, ...] = (
    "continue",
    "reset",
    "restart",
    "shrink_bound",
    "relax_limit",
    "stop",
)

BASE_MENU: tuple[str, ...] = ("continue", "reset", "restart", "stop")

RESET_MODES: tuple[str, ...] = ("once", "cold_rest_of_run")

TRIGGER_KINDS: tuple[str, ...] = ("crash", "cluster", "base_unconverged")

LAST_PHASE = "trust-region BO"

CHECK_PHASE = "check rows"

STOP_WITHHELD = (
    "stop is not offered at this cluster: the search has reached its last phase "
    f"({LAST_PHASE}), where a stop would stop the search before the engine's own stop "
    "rule, and until that rule ends the search the points found are not checked"
)

STOP_WITHHELD_CHECK = (
    "stop is not offered at this cluster: it is decided at a check point, whose phase "
    "is not the phase the search goes on in; at a cluster stop is offered only at a "
    f"search point of a phase before the last one ({LAST_PHASE})"
)

STOP_WITHHELD_RESUME = (
    "stop is not offered at this cluster: it is decided at the first point after a "
    "resume, a replayed point, whose phase is not the phase the search goes on in; at "
    "a cluster stop is offered only at a search point of a phase before the last one "
    f"({LAST_PHASE}), other than the first point after a resume"
)

WITHHELD_CASES: Mapping[str, str] = {
    "resume": STOP_WITHHELD_RESUME,
    "check point": STOP_WITHHELD_CHECK,
    "last phase": STOP_WITHHELD,
}

STOP_WITHHELD_CRASH = (
    "stop is not offered at this crash: the search has reached its last phase "
    f"({LAST_PHASE}), where a stop would stop the search before the engine's own stop "
    "rule, and until that rule ends the search the points found are not checked"
)

STOP_WITHHELD_BASE = (
    "stop is not offered at this unconverged base: the search has reached its last "
    f"phase ({LAST_PHASE}), where a stop would stop the search before the engine's own "
    "stop rule, and until that rule ends the search the points found are not checked"
)

LAST_PHASE_REASONS: Mapping[str, str] = {
    "cluster": STOP_WITHHELD,
    "crash": STOP_WITHHELD_CRASH,
    "base_unconverged": STOP_WITHHELD_BASE,
}

WITHHELD_EVENT = "action_withheld"

TIER = 2

EVENTS_FILE = "a4_events.jsonl"
SUMMARY_FILE = "a4_summary.json"
SPEC_EDITS_FILE = "spec_edits.jsonl"


def shrunk_ids(search_folder: str | os.PathLike[str]) -> tuple[str, ...]:
    path = Path(search_folder) / SPEC_EDITS_FILE
    if not path.exists():
        return ()
    ids = []
    for text in path.read_text(encoding="utf-8").splitlines():
        if text.strip():
            ids.append(str(json.loads(text).get("variable_id")))
    return tuple(ids)


def e4_chosen(search_folder: str | os.PathLike[str]) -> bool:
    path = Path(search_folder) / "search.json"
    if not path.exists():
        return False
    data = json.loads(path.read_text(encoding="utf-8"))
    return isinstance(data, dict) and "e4" in data


def write_shrink(
    search_folder: str | os.PathLike[str], trigger: Trigger, decision: A4Decision
) -> dict[str, Any]:
    edit = {
        "edit_id": f"{trigger.trigger_id[:12]}:{decision.variable_id}",
        "trigger_id": trigger.trigger_id,
        "variable_id": decision.variable_id,
        "old_u": [0.0, 1.0],
        "new_u": [float(decision.new_lower_u), float(decision.new_upper_u)],
        "boundary": "after_screening",
        "source": decision.source,
        "call_id": decision.call_id,
        "utc": utc_now(),
    }
    path = Path(search_folder) / SPEC_EDITS_FILE
    with open(path, "ab") as handle:
        handle.write((json.dumps(edit, ensure_ascii=True) + "\n").encode("ascii"))
        handle.flush()
        os.fsync(handle.fileno())
    return edit


CLOSING_EVENTS: tuple[str, ...] = ("decision", "not_asked", "not_decided", "a4_error")


def trigger_id(kind: str, eval_ids: Iterable[int]) -> str:
    text = kind + ":" + ",".join(str(i) for i in sorted(int(i) for i in eval_ids))
    return hashlib.sha256(text.encode("ascii")).hexdigest()


@dataclass(frozen=True)
class Trigger:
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
    id: str
    unit: str
    cls: str | None
    lower: float
    upper: float
    initial: float
    searched: bool

    def fraction(self, value: Any) -> float | None:
        try:
            x, lo, up = float(value), float(self.lower), float(self.upper)
        except (TypeError, ValueError):
            return None
        if not (x == x and lo == lo and up == up) or not up > lo:
            return None
        return min(1.0, max(0.0, (x - lo) / (up - lo)))


def variable_views(source: Any) -> tuple[VariableView, ...]:
    if source is None:
        raise ValueError("A4 needs the run's variables")
    if isinstance(source, Sequence) and all(
        isinstance(v, VariableView) for v in source
    ):
        return tuple(source)
    if hasattr(source, "candidates"):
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
    tier: int = 1
    max_restarts_without_solve: int = 3
    phase_now: str | None = None
    resumed: bool = False
    last_phase_stored: bool = False


@dataclass(frozen=True)
class A4Decision:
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
        return {
            k: getattr(self, k) for k in self.ARGUMENTS if getattr(self, k) is not None
        }


def fallback(reason: str) -> A4Decision:
    return A4Decision(
        "continue",
        reason="labelled fallback: the G2 ladder only",
        source="fallback",
        fallback_reason=str(reason),
    )


def _shrinkable(view: VariableView) -> bool:
    base = view.fraction(view.initial)
    return (
        view.searched
        and view.cls not in (None, "", "hard")
        and base is not None
        and 0.0 < base < 1.0
    )


def withheld_case(trigger: Trigger, state: A4State) -> str | None:
    now = state.phase_now if state.phase_now is not None else state.phase
    if trigger.kind != "cluster":
        if state.last_phase_stored or LAST_PHASE in (state.phase, now):
            return "last phase"
        return None
    if state.resumed:
        return "resume"
    if now == CHECK_PHASE:
        return "check point"
    if LAST_PHASE in (state.phase, now):
        return "last phase"
    return None


def withheld_reason(trigger: Trigger, case: str) -> str:
    if case == "last phase":
        return LAST_PHASE_REASONS[trigger.kind]
    return WITHHELD_CASES[case]


def withheld_actions(trigger: Trigger, state: A4State) -> dict[str, str]:
    case = withheld_case(trigger, state)
    return {} if case is None else {"stop": withheld_reason(trigger, case)}


def available_actions(trigger: Trigger, state: A4State) -> dict[str, dict[str, Any]]:
    menu: dict[str, dict[str, Any]] = {"continue": {}}
    modes = ["once"] + ([] if state.cold else ["cold_rest_of_run"])
    menu["reset"] = {"reset_mode": modes}
    if (
        trigger.kind != "crash"
        and state.restarts_without_solve <= state.max_restarts_without_solve - 2
        and state.restarts_by_a4 < state.max_restarts_by_a4
    ):
        menu["restart"] = {
            "restarts_left_for_a4": state.max_restarts_by_a4 - state.restarts_by_a4
        }
    if trigger.kind != "base_unconverged":
        shrinkable = [
            v.id for v in state.variables if _shrinkable(v) and v.id not in state.shrunk
        ]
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
    withheld = withheld_actions(trigger, state)
    return {
        action: menu[action]
        for action in MENU
        if action in menu and action not in withheld
    }


AGENT = "A4"
SCHEMA_NAME = "a4_decision"
MAX_REASON = 300
MIN_SHRUNK_WIDTH = 0.5
MAX_RELAX = (
    0.10
)

SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "action": {"type": "string", "enum": list(MENU)},
        "reset_mode": {"type": ["string", "null"], "enum": [*RESET_MODES, None]},
        "variable_id": {"type": ["string", "null"]},
        "new_lower_u": {"type": ["number", "null"]},
        "new_upper_u": {"type": ["number", "null"]},
        "limit_id": {"type": ["string", "null"]},
        "relax_fraction": {"type": ["number", "null"]},
        "reason": {
            "type": "string",
            "description": f"why, in plain words; at most {MAX_REASON} characters",
        },
    },
    "required": [
        "action",
        "reset_mode",
        "variable_id",
        "new_lower_u",
        "new_upper_u",
        "limit_id",
        "relax_fraction",
        "reason",
    ],
    "additionalProperties": False,
}

USES: Mapping[str, tuple[str, ...]] = {
    "continue": (),
    "reset": ("reset_mode",),
    "restart": (),
    "shrink_bound": ("variable_id", "new_lower_u", "new_upper_u"),
    "relax_limit": ("limit_id", "relax_fraction"),
    "stop": (),
}

SYSTEM_PROMPT = f"""\
You are A4, the self-correction agent of an optimization run. The run searches the inputs
of a process simulation for good trade-offs between its objectives; each point of the
search is one solve of the flowsheet by a process simulator. A point can fail: a unit
that does not converge, a check that fails, or the simulator process that ends. Code
treats every failed point first (a ladder of retries). You are asked only at a trigger:
the simulator process ended (crash), several recent points failed (cluster), or the base
case did not converge. You choose one action from the list you are given; code checks
your choice and applies it.

What the actions do:
- continue: nothing beyond what code already does. Choose it when the failures look
  isolated or the run has recovered.
- reset, reset_mode "once": the next point starts from the stored base case instead of
  from the last solved point. Useful when a failed point may have left a bad state behind.
- reset, reset_mode "cold_rest_of_run": every later point starts from the stored base
  case. Slower; useful when failures keep following each other.
- restart: end the simulator process, start a new one and reopen the base case. Offered
  only while a restart is in reserve.
- stop: stop the search now; it can be resumed later by the same command. Choose it only
  when the run cannot make progress. It is not offered once the search has reached its
  last phase ({LAST_PHASE}), where a stop would stop the search before the engine's own
  stop rule, and until that rule ends the search the points found are not checked. At a
  cluster it is offered only when the cluster is decided at a search point of a phase
  before the last one, other than the first point after a resume: not at a check point
  (one that checks an earlier result) or at the first point after a resume (one that
  replays a stored point), whose phase is not the phase the search goes on in. The
  phase shown is that of the trigger's last row, so the point at which the trigger is
  decided can lie in a later phase.
- shrink_bound: narrow one searched variable's interval for the rest of the search, from
  the next phase on: new_lower_u and new_upper_u are the new ends as fractions of the
  current interval; the base point stays strictly inside, at least half of the width
  stays, each variable at most once. Offered only before the screening phase ends.
- relax_limit: only when it is listed for this trigger.

Rules:
- Choose only an action listed under "Actions you may choose now", within its limits.
- Every argument that your action does not use is null.
- Positions are fractions of a variable's interval: 0 is its lower bound, 1 its upper.
- reason: one or two plain sentences, at most {MAX_REASON} characters, saying why.
- Answer with one JSON object that follows the schema; nothing else.
"""

_TRIGGER_TEXT = {
    "crash": (
        "the simulator process of the run ended while the last row of the window was "
        "being solved. Code has already started a new simulator and reopened the base "
        "case; that row stays one failed point and is not solved again."
    ),
    "cluster": "several recent search rows failed (see the rows of the window).",
    "base_unconverged": (
        "the base row (every variable at its base point) failed. The search cannot "
        "compare its points with a base that did not converge."
    ),
}

_TRIED = ("failed", "cured", "timeout", "no_product")


def _fraction(value: float | None) -> float | None:
    return None if value is None else round(float(value), 3)


def _row_for_prompt(row: Mapping[str, Any], variables: Sequence[VariableView]) -> dict:
    x = row.get("x") if isinstance(row.get("x"), Mapping) else {}
    gate = row.get("gate") if isinstance(row.get("gate"), Mapping) else {}
    ok = gate.get("status") == "ok"
    out: dict[str, Any] = {
        "eval_id": row.get("eval_id"),
        "origin": row.get("origin"),
        "x": {
            v.id: _fraction(v.fraction(x.get(v.id)))
            for v in variables
            if v.searched and v.fraction(x.get(v.id)) is not None
        },
        "converged": ok,
        "failure_label": None if ok else gate.get("failure_label"),
    }
    recovery = row.get("recovery")
    if isinstance(recovery, Mapping):
        rungs = recovery.get("rungs") if isinstance(recovery.get("rungs"), list) else []
        out["ladder"] = {
            "ended": recovery.get("ended"),
            "rungs_tried": [
                f"{r.get('name')}: {r.get('result')}"
                for r in rungs
                if isinstance(r, Mapping) and r.get("result") in _TRIED
            ],
        }
    events = row.get("g1_events")
    if isinstance(events, list) and events:
        out["g1_events"] = [
            f"{e.get('event')}: {e.get('outcome')}"
            if e.get("event") == "restart"
            else str(e.get("event"))
            for e in events
            if isinstance(e, Mapping)
        ]
    return out


def build_prompt(
    trigger: Trigger, state: A4State, available: Mapping[str, Mapping[str, Any]]
) -> tuple[str, str]:
    variables = [
        {
            "id": v.id,
            "unit": v.unit,
            "class": v.cls or "none",
            "searched": v.searched,
            "base": _fraction(v.fraction(v.initial)),
        }
        for v in state.variables
    ]
    total = state.budget_total
    budget = (
        f"{state.budget_used} used of {total} ({max(0, total - state.budget_used)} left)"
        if isinstance(total, int)
        else f"{state.budget_used} used"
    )
    earlier = [
        {
            k: line.get(k)
            for k in ("kind", "action", "args", "source", "applied", "outcome")
        }
        for line in state.earlier
    ]
    parts = [
        f"Trigger: {trigger.kind}: {_TRIGGER_TEXT[trigger.kind]}",
        f"Phase of the search: {state.phase}.",
        f"Search rows: {budget}.",
        "Restarts of the simulator since its last completed solve: "
        f"{state.restarts_without_solve} (the session refuses "
        + (
            "a fourth"
            if state.max_restarts_without_solve == 3
            else f"restart number {state.max_restarts_without_solve + 1}"
        )
        + " in a row).",
        f"Restarts made by you in this run: {state.restarts_by_a4} of "
        f"{state.max_restarts_by_a4}.",
        "Every later point starts from the base case already: "
        + ("yes." if state.cold else "no."),
        "",
        "Variables (base: the base point as a fraction of the variable's interval):",
        json.dumps(variables, indent=1),
        "",
        "Rows of the window, oldest first (x: each searched variable as a fraction of "
        "its interval):",
        json.dumps(
            [_row_for_prompt(r, state.variables) for r in state.window], indent=1
        ),
        "",
        "Your earlier decisions in this run:",
        json.dumps(earlier, indent=1) if earlier else "none",
        "",
        "Actions you may choose now, with their limits:",
        json.dumps(available, indent=1),
    ]
    return SYSTEM_PROMPT, "\n".join(parts)


def _why_not_available(action: str, trigger: Trigger, state: A4State) -> str:
    withheld = withheld_actions(trigger, state)
    if action in withheld:
        return withheld[action]
    if action == "restart":
        if trigger.kind == "crash":
            return (
                "restart is not offered at a crash trigger: code has restarted the "
                "simulator already"
            )
        if state.restarts_without_solve > state.max_restarts_without_solve - 2:
            return (
                "restart is not offered now: no restart is left in reserve before the "
                "session's limit"
            )
        return "restart is not offered now: you have used your restarts in this run"
    if action == "shrink_bound":
        if trigger.kind == "base_unconverged":
            return "shrink_bound is not offered when the base case did not converge"
        if state.tier < 2:
            return "shrink_bound is not offered in this run"
        if not state.before_boundary:
            return "shrink_bound is offered only before the Morris-to-Sobol boundary"
        return "shrink_bound has no variable left to shrink"
    if action == "relax_limit":
        if trigger.kind == "base_unconverged":
            return "relax_limit is not offered when the base case did not converge"
        if not state.heuristic_limits:
            return "relax_limit has no target: no limit of class heuristic exists"
        return "relax_limit is not built yet: it is not offered"
    return f"{action} is not offered for this trigger"


def validate(
    answer: Mapping[str, Any], trigger: Trigger, state: A4State
) -> tuple[A4Decision | None, list[str]]:
    if not isinstance(answer, Mapping):
        return None, ["the answer must be one JSON object"]
    problems: list[str] = []
    action = answer.get("action")
    available = available_actions(trigger, state)
    if action not in MENU:
        problems.append(f"{action!r} is not an action of the menu {list(MENU)}")
    elif action not in available:
        problems.append(
            _why_not_available(action, trigger, state)
            + f"; choose one of {list(available)}"
        )
    uses = USES.get(action, ()) if isinstance(action, str) else ()
    for name in A4Decision.ARGUMENTS:
        if name not in uses and answer.get(name) is not None:
            problems.append(f"{name} must be null for the action {action}")
    if action == "reset":
        modes = available.get("reset", {}).get("reset_mode", list(RESET_MODES))
        mode = answer.get("reset_mode")
        if mode not in RESET_MODES:
            problems.append(f"reset needs reset_mode, one of {list(RESET_MODES)}")
        elif mode not in modes:
            problems.append(
                "reset_mode cold_rest_of_run is not available: every later point "
                "starts from the base case already"
            )
    if action == "shrink_bound":
        problems.extend(shrink_problems(answer, state))
    if action == "relax_limit":
        problems.extend(_relax_problems(answer, state))
    reason = answer.get("reason")
    if not isinstance(reason, str) or not reason.strip():
        problems.append("the reason is blank: give one plain sentence")
    elif len(reason) > MAX_REASON:
        problems.append(
            f"the reason has {len(reason)} characters; at most {MAX_REASON}"
        )
    if problems:
        return None, problems
    return (
        A4Decision(
            str(action),
            **{name: answer.get(name) for name in USES[str(action)]},
            reason=reason.strip(),
            source="llm",
        ),
        [],
    )


def _number(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    value = float(value)
    return value if value == value and abs(value) != float("inf") else None


def shrink_problems(answer: Mapping[str, Any], state: A4State) -> list[str]:
    problems: list[str] = []
    name = answer.get("variable_id")
    view = next((v for v in state.variables if v.id == name), None)
    if view is None:
        return [f"variable_id {name!r} is not a variable of the run"]
    if not view.searched:
        problems.append(
            f"{name} is not searched: only a searched variable can be shrunk"
        )
    if view.cls == "hard":
        problems.append(f"{name} is of class hard: its bounds are never shrunk")
    elif not view.cls:
        problems.append(f"{name} has no class: its bounds are never shrunk")
    if name in state.shrunk:
        problems.append(f"{name} has been shrunk once in this run already")
    lo, hi = _number(answer.get("new_lower_u")), _number(answer.get("new_upper_u"))
    base = view.fraction(view.initial)
    if lo is None or hi is None:
        return [*problems, "new_lower_u and new_upper_u must both be numbers"]
    if not (0.0 <= lo < hi <= 1.0):
        problems.append(
            "the new interval must lie inside the old one: 0 <= new_lower_u < new_upper_u <= 1"
        )
    elif base is None or not (lo < base < hi):
        problems.append("the base point must lie strictly inside the new interval")
    if lo == 0.0 and hi == 1.0:
        problems.append("a shrink moves at least one side of the interval")
    if hi - lo < MIN_SHRUNK_WIDTH:
        problems.append(
            f"the new interval keeps {hi - lo:.3f} of the old width; at least "
            f"{MIN_SHRUNK_WIDTH} must stay"
        )
    return problems


def _relax_problems(answer: Mapping[str, Any], state: A4State) -> list[str]:
    problems: list[str] = []
    limit = answer.get("limit_id")
    if limit not in state.heuristic_limits:
        problems.append(
            f"limit_id {limit!r} is not a limit of class heuristic; only such a limit "
            "can be relaxed, never a hard or measured limit or a solver tolerance"
        )
    fraction = _number(answer.get("relax_fraction"))
    if fraction is None or not 0.0 < fraction <= MAX_RELAX:
        problems.append(
            f"relax_fraction must be above 0 and at most {MAX_RELAX}, moving the limit "
            "outward"
        )
    return problems


class A4Decider:
    def __init__(
        self,
        ctx: Any,
        run_agent: Callable[..., Any],
        record_outcome: Callable[[Any, str, Mapping[str, Any]], None] | None,
    ) -> None:
        self.ctx = ctx
        self._run_agent = run_agent
        self._record_outcome = record_outcome

    def __call__(self, trigger: Trigger, state: A4State) -> A4Decision:
        available = available_actions(trigger, state)
        system, user = build_prompt(trigger, state, available)
        outcome = self._run_agent(
            agent=AGENT,
            ctx=self.ctx,
            system_prompt=system,
            user_prompt=user,
            schema=SCHEMA,
            schema_name=SCHEMA_NAME,
            validate=lambda parsed: validate(parsed, trigger, state),
            fallback=fallback,
        )
        value = outcome.value
        if not isinstance(value, A4Decision):
            raise TypeError(
                f"the harness returned {type(value).__name__} for A4, not an A4Decision"
            )
        return dataclasses.replace(
            value,
            source=outcome.source,
            fallback_reason=outcome.fallback_reason,
            call_id=outcome.call_id,
            tries=int(outcome.tries),
        )

    def record_outcome(self, call_id: str | None, outcome: Mapping[str, Any]) -> None:
        if call_id and self._record_outcome is not None:
            self._record_outcome(self.ctx, call_id, outcome)


def make_decider(
    ctx: Any,
    *,
    run_agent: Callable[..., Any] | None = None,
    record_outcome: Callable[[Any, str, Mapping[str, Any]], None] | None = None,
) -> A4Decider:
    if run_agent is None:
        from sketch2sim.optim.agents import _harness

        run_agent = _harness.run_agent
        record_outcome = record_outcome or _harness.record_outcome
    return A4Decider(ctx, run_agent, record_outcome)


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


class EventsLog:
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
        return {
            str(line.get("trigger_id"))
            for line in self.of(*CLOSING_EVENTS)
            if line.get("trigger_id")
        }


def event_counts(lines: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    def of(*events: str) -> list[Mapping[str, Any]]:
        return [line for line in lines if line.get("event") in events]

    def by(items: Iterable[Mapping[str, Any]], *keys: str) -> dict[str, int]:
        counts: dict[str, int] = {}
        for item in items:
            key = ": ".join(str(item.get(k)) for k in keys)
            counts[key] = counts.get(key, 0) + 1
        return counts

    def once(items: Iterable[Mapping[str, Any]], *keys: str) -> list[Mapping[str, Any]]:
        seen: set[tuple[str, ...]] = set()
        first = []
        for item in items:
            key = tuple(str(item.get(k)) for k in keys)
            if key not in seen:
                seen.add(key)
                first.append(item)
        return first

    decisions = of("decision")
    fallbacks = [d for d in decisions if d.get("source") != "llm"]
    return {
        "triggers": by(of("trigger"), "kind"),
        "decisions_by_source": by(decisions, "source"),
        "decisions_by_action": by(decisions, "action"),
        "fallbacks": [
            {"kind": d.get("kind"), "reason": d.get("fallback_reason")}
            for d in fallbacks
        ],
        "fallbacks_by_kind_and_reason": by(fallbacks, "kind", "fallback_reason"),
        "errors_by_kind": by(of("a4_error"), "kind"),
        "not_asked": by(of("not_asked"), "kind", "reason"),
        "not_decided": by(of("not_decided"), "kind", "reason"),
        "withheld": by(
            once(of(WITHHELD_EVENT), "trigger_id", "action"), "kind", "action"
        ),
        "applied": by(of("applied"), "action"),
        "apply_failed": len(of("apply_failed")),
        "outcomes": [dict(line) for line in of("outcome")],
    }


STOP_RULES = ("solve_budget", "plateau", "collapse with no new row")

OTHER_TRIGGER_ENDS = ("call cap", "time cap", "reserved for the crash trigger")

MIN_CONVERGED_AFTER = 10


def _read_lines(path: Path) -> list[dict[str, Any]]:
    out = []
    for number, text in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if text.strip():
            item = json.loads(text)
            if not isinstance(item, dict):
                raise ValueError(f"{path}, line {number}: not one JSON object")
            out.append(item)
    return out


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _search_row(row: Mapping[str, Any]) -> bool:
    return row.get("origin") in ("base", "screening", "init", "backbone", "densify")


def _converged(row: Mapping[str, Any]) -> bool:
    gate = row.get("gate")
    return isinstance(gate, Mapping) and gate.get("status") == "ok"


def _crash_of(row: Mapping[str, Any]) -> Mapping[str, Any] | None:
    events = row.get("g1_events") or []
    return next(
        (e for e in events if isinstance(e, Mapping) and e.get("event") == "crash"),
        None,
    )


def _restart_of(row: Mapping[str, Any]) -> Mapping[str, Any] | None:
    events = row.get("g1_events") or []
    return next(
        (
            e
            for e in events
            if isinstance(e, Mapping)
            and e.get("event") == "restart"
            and e.get("trigger") == "crash"
        ),
        None,
    )


def _budget(folder: Path, search: Mapping[str, Any]) -> int | None:
    limits = search.get("stop_limits")
    if isinstance(limits, Mapping) and isinstance(limits.get("solve_budget"), int):
        return int(limits["solve_budget"])
    for name, path in (
        ("optimizer_config.json", ("solve_budget",)),
        ("paper_summary.json", ("crash_drill", "budget")),
    ):
        if not (folder / name).exists():
            continue
        value: Any = _read_json(folder / name)
        for key in path:
            value = value.get(key) if isinstance(value, Mapping) else None
        if isinstance(value, int) and not isinstance(value, bool):
            return value
    return None


def _live_accepted(run: Path, call_id: Any) -> tuple[bool, str]:
    if not call_id:
        return False, "no call id"
    agents = run / "agents"
    try:
        pin = _read_json(agents / "model_pin.json")
        tries = _read_lines(agents / "llm_calls.jsonl")
    except (OSError, ValueError) as error:
        return False, f"the call log cannot be read ({type(error).__name__})"
    model = ((pin.get("agents") or {}).get(AGENT) or {}).get("model")
    ok = model is not None and any(
        t.get("call_id") == call_id
        and t.get("agent") == AGENT
        and t.get("outcome") == "accepted"
        and t.get("live") is True
        and t.get("requested_model") == model
        for t in tries
    )
    if ok:
        return True, "a live accepted try with the pinned model"
    return False, "no live accepted try with the pinned model"


def check_a4(
    search_folder: str | os.PathLike[str],
    *,
    run_folder: str | os.PathLike[str] | None = None,
) -> list[tuple[str, bool, str]]:
    folder = Path(search_folder)
    run = Path(run_folder) if run_folder is not None else folder.parent.parent
    results: list[tuple[str, bool, str]] = []
    try:
        rows = sorted(
            _read_lines(folder / "evaluations.jsonl"),
            key=lambda r: r.get("eval_id", 0),
        )
        events = _read_lines(folder / EVENTS_FILE)
        search = (
            _read_json(folder / "search.json")
            if (folder / "search.json").exists()
            else {}
        )
        if not isinstance(search, Mapping):
            raise ValueError("search.json does not hold one JSON object")
        budget = _budget(folder, search)
    except (OSError, ValueError) as error:
        why = f"the search folder cannot be read: {type(error).__name__}: {error}"
        return [(f"A4 line {n}", False, why) for n in range(1, 7)]

    drills = [e for e in events if e.get("event") == "crash_drill"]
    drill = drills[0] if len(drills) == 1 else None
    morris = sum(1 for r in rows if r.get("origin") in ("base", "screening"))
    design = sum(1 for r in rows if r.get("origin") == "init")
    if drill is None:
        results.append(
            (
                "A4 line 1: crash drill",
                False,
                f"{len(drills)} crash_drill lines, not one",
            )
        )
    else:
        count = drill.get("search_rows")
        recorded = all(
            isinstance(drill.get(k), int) and not isinstance(drill.get(k), bool)
            for k in ("pid", "started", "before_eval_id")
        ) and isinstance(drill.get("utc"), str)
        inside = (
            isinstance(count, int)
            and not isinstance(count, bool)
            and morris < count < morris + design
        )
        results.append(
            (
                "A4 line 1: crash drill",
                recorded and inside,
                f"at search row {count} of a budget of {budget}; the base and Morris "
                f"rows end at row {morris}, the initial design's {design} rows at row "
                f"{morris + design} (inside the design: {inside}); pid, start time, "
                "next eval_id and UTC " + ("recorded" if recorded else "missing"),
            )
        )

    before = (drill or {}).get("before_eval_id")
    if isinstance(before, bool) or not isinstance(before, int):
        before = None
    crash_row = next(
        (r for r in rows if before is not None and r.get("eval_id") == before), None
    )
    crash = _crash_of(crash_row) if crash_row is not None else None
    restart = _restart_of(crash_row) if crash_row is not None else None
    label = ((crash_row or {}).get("gate") or {}).get("failure_label")
    induced = crash is not None and crash.get("pid") == (drill or {}).get("pid")
    others = [r for r in rows if r is not crash_row and _crash_of(r) is not None]
    recovered = all((_restart_of(r) or {}).get("outcome") == "reopened" for r in others)
    named = "; ".join(
        f"eval_id {r.get('eval_id')} ({r.get('origin')}, label "
        f"{(r.get('gate') or {}).get('failure_label')}, restart "
        f"{(_restart_of(r) or {}).get('outcome')})"
        for r in others
    )
    results.append(
        (
            "A4 line 2: crash row",
            crash_row is not None
            and crash_row.get("origin") == "init"
            and induced
            and restart is not None
            and restart.get("outcome") == "reopened"
            and label in ("com_error", "timeout")
            and recovered,
            (
                f"{len(drills)} crash_drill lines, not one"
                if drill is None
                else f"the drill's row eval_id {before}: "
                + (
                    f"origin {crash_row.get('origin')}, label {label}, the crash of "
                    f"the drill's process {induced}, restart "
                    f"{(restart or {}).get('outcome')}"
                    if crash_row is not None
                    else "not in the ledger"
                )
            )
            + f"; {len(others)} {'other ' if crash_row is not None else ''}crash rows"
            + (f": {named}" if others else ""),
        )
    )

    old, new = (drill or {}).get("pid"), (restart or {}).get("pid")
    session_events: list[dict[str, Any]] = []
    for path in sorted(run.rglob("session_log.jsonl")) if run.is_dir() else []:
        try:
            session_events.extend(_read_lines(path))
        except (OSError, ValueError):
            continue
    ended = any(
        e.get("event") in ("restart", "exit") and e.get("pid") == old
        for e in session_events
    )
    begun = any(
        e.get("event") == "start" and e.get("pid") == new for e in session_events
    )
    seen_gone = next(
        (
            e
            for e in events
            if e.get("event") == "crash_drill_ended" and e.get("pid") == old
        ),
        None,
    )
    results.append(
        (
            "A4 line 3: session log",
            old is not None and new is not None and old != new and ended and begun,
            f"{len(session_events)} session events; the old PID ended: {ended}; the "
            f"new PID started: {begun}"
            + (
                f"; the drill saw it end after {seen_gone.get('wait_s')} s"
                if seen_gone
                else ""
            ),
        )
    )

    crash_id = (crash_row or {}).get("eval_id")
    triggers = {
        e.get("trigger_id")
        for e in events
        if e.get("event") == "trigger"
        and e.get("kind") == "crash"
        and crash_id is not None
        and e.get("at_eval_id") == crash_id
    }
    tid = next(iter(triggers)) if len(triggers) == 1 else None
    own = [e for e in events if tid is not None and e.get("trigger_id") == tid]
    decision = next((e for e in own if e.get("event") == "decision"), None)
    applied = any(e.get("event") == "applied" for e in own)
    outcome = any(e.get("event") == "outcome" for e in own)
    other_ends = [
        str(e.get("event"))
        for e in own
        if e.get("event") in ("a4_error", "not_asked", "not_decided")
    ]
    live, live_text = _live_accepted(run, (decision or {}).get("call_id"))
    results.append(
        (
            "A4 line 4: the crash decided by the model",
            tid is not None
            and decision is not None
            and decision.get("source") == "llm"
            and applied
            and outcome
            and not other_ends
            and live,
            f"{len(triggers)} crash triggers at the drill's row; decision "
            + (
                f"{decision.get('action')} from {decision.get('source')}"
                if decision
                else "none"
            )
            + f"; applied {applied}; outcome {outcome}"
            + (f"; also {', '.join(other_ends)}" if other_ends else "")
            + f"; {live_text}",
        )
    )

    counts = event_counts(events)
    unusual = [
        e
        for e in events
        if e.get("trigger_id") != tid
        and (
            (
                e.get("event") == "not_asked"
                and e.get("reason") not in OTHER_TRIGGER_ENDS
            )
            or (e.get("event") == "not_decided" and e.get("reason") != "search ended")
        )
    ]
    agrees, summary_text = False, "a4_summary.json is missing"
    if (folder / SUMMARY_FILE).exists():
        summary = _read_json(folder / SUMMARY_FILE)
        keys = (
            "fallbacks_by_kind_and_reason",
            "errors_by_kind",
            "not_asked",
            "not_decided",
        )
        agrees = all(summary.get(k) == counts[k] for k in keys)
        summary_text = "a4_summary.json agrees" if agrees else "a4_summary.json differs"
    results.append(
        (
            "A4 line 5: other triggers counted",
            agrees,
            f"fallbacks {counts['fallbacks_by_kind_and_reason'] or 'none'}; errors "
            f"{counts['errors_by_kind'] or 'none'}; not asked "
            f"{counts['not_asked'] or 'none'}; not decided "
            f"{counts['not_decided'] or 'none'}; {summary_text}"
            + (f"; {len(unusual)} other ends" if unusual else ""),
        )
    )

    after = [
        r
        for r in rows
        if crash_id is not None
        and r.get("eval_id", 0) > crash_id
        and _search_row(r)
        and _converged(r)
    ]
    stop = search.get("stop_rule")
    results.append(
        (
            "A4 line 6: the search went on",
            len(after) >= MIN_CONVERGED_AFTER and stop in STOP_RULES,
            f"{len(after)} converged search rows after the crash row; stop rule {stop}",
        )
    )
    return results


LIVE_ENV = "S2S_OPTIM_LIVE_LLM"
MAX_LIVE_CHECK_CALLS = 3


def replay(search_folder: str | os.PathLike[str]) -> list[Trigger]:
    from sketch2sim.optim import monitor

    rows = _read_lines(Path(search_folder) / "evaluations.jsonl")
    return monitor.TriggerScanner(monitor.A4Settings()).scan_all(rows)


def stored_state(
    trigger: Trigger,
    rows: Sequence[Mapping[str, Any]],
    variables: Any,
    budget: int | None,
    *,
    max_restarts_without_solve: int | None = None,
) -> A4State:
    from sketch2sim.optim import monitor
    from sketch2sim.optim.hysys import MAX_RESTARTS_WITHOUT_SOLVE

    if max_restarts_without_solve is None:
        max_restarts_without_solve = MAX_RESTARTS_WITHOUT_SOLVE
    by_id = {r["eval_id"]: r for r in rows if "eval_id" in r}
    upto = [r for r in by_id.values() if r["eval_id"] <= trigger.at_eval_id]
    at = by_id.get(trigger.at_eval_id, {})
    later = [r for r in by_id.values() if r["eval_id"] > trigger.at_eval_id]
    following = min(later, key=lambda r: r["eval_id"]) if later else None
    now = str(following.get("origin")) if following is not None else None
    return A4State(
        trigger=trigger,
        window=tuple(by_id[i] for i in trigger.eval_ids if i in by_id),
        variables=variable_views(variables),
        phase=monitor.PHASES.get(str(at.get("origin")), str(at.get("origin"))),
        budget_used=sum(1 for r in upto if _search_row(r)),
        budget_total=budget,
        restarts_without_solve=0,
        restarts_by_a4=0,
        max_restarts_by_a4=monitor.A4Settings().max_restarts_by_a4,
        cold=False,
        before_boundary=not any(
            r.get("origin") in ("init", "backbone", "densify") for r in upto
        ),
        max_restarts_without_solve=max_restarts_without_solve,
        phase_now=monitor.PHASES.get(now, now) if now is not None else None,
        last_phase_stored=any(
            monitor.PHASES.get(str(r.get("origin"))) == LAST_PHASE for r in upto
        ),
    )


def _windows(triggers: Sequence[Trigger], count: int) -> list[Trigger]:
    chosen: list[Trigger] = []
    for kind in TRIGGER_KINDS:
        chosen.extend([t for t in triggers if t.kind == kind][:1])
    chosen.extend(t for t in triggers if t not in chosen)
    return chosen[:count]


def _print(payload: Mapping[str, Any]) -> None:
    print(json.dumps(payload, indent=2, default=str))


def _live_check(args: Any, run_agent: Callable[..., Any] | None) -> int:
    from sketch2sim.optim.hysys import MAX_RESTARTS_WITHOUT_SOLVE

    folder, run = Path(args.live_check), Path(args.run_folder)
    restart_limit = getattr(args, "restart_limit", None)
    if restart_limit is None:
        restart_limit = MAX_RESTARTS_WITHOUT_SOLVE
    try:
        from sketch2sim.optim.variables import load_variables

        rows = _read_lines(folder / "evaluations.jsonl")
        variables = load_variables(folder / "variables.json")
        search = (
            _read_json(folder / "search.json")
            if (folder / "search.json").exists()
            else {}
        )
        if not isinstance(search, Mapping):
            raise ValueError("search.json does not hold one JSON object")
        budget = _budget(folder, search)
    except (OSError, ValueError) as error:
        _print(
            {"check": AGENT, "refused": f"the search folder cannot be read: {error}"}
        )
        return 2
    windows = _windows(replay(folder), min(args.windows, MAX_LIVE_CHECK_CALLS))
    if not windows:
        _print(
            {
                "check": AGENT,
                "refused": "the stored ledger holds no failure window: point the check "
                "at the search folder of the kill check H0, whose crash row is one",
            }
        )
        return 2
    plan = {
        "check": AGENT,
        "search_folder": str(folder),
        "run_folder": str(run),
        "windows": [{"kind": t.kind, "rows": len(t.eval_ids)} for t in windows],
        "restart_limit": restart_limit,
        "calls_at_most": len(windows),
        "working_folder": str(Path.cwd()),
        "key_file_in_working_folder": (Path.cwd() / ".env").is_file(),
        "live_flag_set": os.environ.get(LIVE_ENV, "").strip() == "1",
    }
    if not args.live:
        _print({**plan, "live": False})
        return 0
    agents = run / "agents"
    if list(agents.glob(f"{AGENT}_*.json")) and not args.again:
        _print(
            {
                "check": AGENT,
                "refused": f"{agents} holds an A4 call already; give --again",
            }
        )
        return 2
    record = None
    ctx: Any = None
    if run_agent is None:
        try:
            from sketch2sim import config
            from sketch2sim.optim.agents import _harness
        except ImportError as error:
            _print(
                {
                    "check": AGENT,
                    "refused": "B-S2's harness is not in this tree (run from the branch "
                    f"after merge 1 or the integration tree): {error}",
                }
            )
            return 2
        problems = []
        if not plan["live_flag_set"]:
            problems.append(f"set {LIVE_ENV}=1 in the shell")
        limit = float(config.LLM_TIMEOUT)
        deadline = _harness.pin_entry_for(AGENT).deadline_s
        if limit > deadline:
            problems.append(
                f"the client's time limit ({limit:g} s, S2S_LLM_TIMEOUT) exceeds A4's "
                f"deadline per try ({deadline:g} s): set S2S_LLM_TIMEOUT to {deadline:g}"
            )
        if problems:
            _print({"check": AGENT, "refused": "; ".join(problems)})
            return 2
        ctx = _harness.AgentContext(log_dir=agents, live=True)
        run_agent, record = _harness.run_agent, _harness.record_outcome
    else:
        ctx = SimpleContext(agents)
    agents.mkdir(parents=True, exist_ok=True)
    decide = make_decider(ctx, run_agent=run_agent, record_outcome=record)
    reports = []
    for trigger in windows:
        made = decide(
            trigger,
            stored_state(
                trigger,
                rows,
                variables,
                budget,
                max_restarts_without_solve=restart_limit,
            ),
        )
        reports.append(
            {
                "kind": trigger.kind,
                "call_id": made.call_id,
                "source": made.source,
                "fallback_reason": made.fallback_reason,
                "tries": _tries(agents, made.call_id) or made.tries,
                "answer_fields": sorted(SCHEMA["properties"])
                if made.source == "llm"
                else [],
            }
        )
    _print(
        {
            "check": AGENT,
            "run_folder": str(run),
            "restart_limit": restart_limit,
            "calls": len(reports),
            "windows": reports,
        }
    )
    return 0 if all(r["source"] == "llm" for r in reports) else 1


class SimpleContext:
    def __init__(self, log_dir: Path) -> None:
        self.log_dir = Path(log_dir)


def _tries(agents: Path, call_id: str | None) -> list[dict[str, Any]]:
    path = agents / "llm_calls.jsonl"
    if not call_id or not path.exists():
        return []
    return [
        {
            "try": t.get("try"),
            "outcome": t.get("outcome"),
            "error_class": t.get("error_class"),
        }
        for t in _read_lines(path)
        if t.get("call_id") == call_id
    ]


def main(
    argv: Sequence[str] | None = None,
    *,
    run_agent: Callable[..., Any] | None = None,
) -> int:
    import argparse

    parser = argparse.ArgumentParser(
        prog="python -m sketch2sim.optim.agents.a4_correction",
        description="Agent A4: replay its trigger rules on a stored ledger, check a run "
        "folder's A4 lines, or ask A4 on stored windows (the model check without HYSYS).",
    )
    what = parser.add_mutually_exclusive_group(required=True)
    what.add_argument("--replay", type=Path, metavar="SEARCH_FOLDER")
    what.add_argument("--check", type=Path, metavar="SEARCH_FOLDER")
    what.add_argument("--live-check", type=Path, metavar="SEARCH_FOLDER")
    parser.add_argument("--run-folder", type=Path, help="the run folder (full path)")
    parser.add_argument(
        "--live", action="store_true", help="call the model (else the plan)"
    )
    parser.add_argument("--again", action="store_true", help="allow a second A4 check")
    parser.add_argument(
        "--windows",
        type=int,
        default=MAX_LIVE_CHECK_CALLS,
        help=f"stored windows to ask (at most {MAX_LIVE_CHECK_CALLS})",
    )
    parser.add_argument(
        "--restart-limit",
        type=int,
        metavar="N",
        help="with --live-check: the limit of restarts in a row that A4 is shown, the "
        "one the run's session was made with (the session's default 3 when not given)",
    )
    args = parser.parse_args(argv)
    if args.restart_limit is not None:
        if args.live_check is None:
            parser.error("--restart-limit belongs to --live-check")
        if args.restart_limit < 1:
            parser.error("--restart-limit is a whole number of at least 1")
    if args.replay is not None:
        triggers = replay(args.replay)
        kinds: dict[str, list[int]] = {}
        for t in triggers:
            kinds.setdefault(t.kind, []).append(t.at_eval_id)
        _print(
            {
                "replay": str(args.replay),
                "settings": "amendment 6, decision 9",
                "triggers": {k: len(v) for k, v in kinds.items()},
                "at_eval_ids": kinds,
            }
        )
        return 0
    if args.check is not None:
        lines = check_a4(args.check, run_folder=args.run_folder)
        _print(
            {"check_a4": [{"line": n, "passed": ok, "text": t} for n, ok, t in lines]}
        )
        return 0 if all(ok for _, ok, _ in lines) else 1
    if args.run_folder is None:
        parser.error("--live-check needs --run-folder")
    if not 1 <= args.windows <= MAX_LIVE_CHECK_CALLS:
        parser.error(f"--windows is 1 to {MAX_LIVE_CHECK_CALLS}")
    return _live_check(args, run_agent)


if __name__ == "__main__":
    from sketch2sim.optim.agents.a4_correction import main as _main

    raise SystemExit(_main())
