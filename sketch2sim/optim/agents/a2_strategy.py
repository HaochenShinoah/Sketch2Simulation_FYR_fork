"""A2, the strategy agent (stream B-S2; brief section 4, step 2).

After the Morris screening (phase 0) the engine's E4 fixes two fields for the rest of
the search: which searched variables stay active and which of them are searched on a
log scale (``engine.config.E4Fields``; decision 17 fixes the four phases, so there is no
other choice). ``default_e4`` decides them by rule. A2 lets the model decide them inside
the same rules, from the screening's own numbers:

- with d <= ``KEEP_DEFAULT`` searched variables, every one stays active;
- with more, the model keeps 6, 7 or 8 of the default's ranked first ``E4_OFFER``
  (fewer when fewer have a mu*), and always every variable the default must keep: one
  with fewer than half of its r effects, or one with no mu* on any usable metric;
- a log scale only for an active variable whose lower bound is above 0.

Every rule is checked in code; a breach is fed back and the model tries again (three
tries, the harness). The fallback is ``default_e4``'s choice, labelled ``source``
"fallback" and ``rules["a2_fallback"]``. With no screening result, or no usable metric,
A2 is not called and the default is returned as it is (``source`` "default") with
``rules["a2_not_called"]``.

The model sees variable ids, bounds, the screening's counts and normalized mu*, the
default's ranking and its choice; no drawing, no case text and no hand-written bound
(with a skeleton file the bounds are A1's too).
"""

from __future__ import annotations

import math
from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from typing import Any

from sketch2sim.optim.agents._harness import (
    AGENT_ERROR,
    AgentContext,
    AgentOutcome,
    LiveCallRefused,
    record_agent_error,
    run_agent,
)
from sketch2sim.optim.engine.config import (
    E4_OFFER,
    KEEP_DEFAULT,
    LOG_RATIO,
    NO_MU_RULE,
    E4Fields,
    default_e4,
)
from sketch2sim.optim.engine.screening import ScreeningResult
from sketch2sim.optim.engine.space import SearchSpec

AGENT = "A2"
SCHEMA_NAME = "a2_e4_fields"
REASON_MAX = 300
UNDERSAMPLED_RULE = "fewer than half of its r effects: kept"  # default_e4's own text

SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "active_variables": {"type": "array", "items": {"type": "string"}},
        "log_variables": {"type": "array", "items": {"type": "string"}},
        "reason": {"type": "string"},
    },
    "required": ["active_variables", "log_variables", "reason"],
    "additionalProperties": False,
}

SYSTEM_PROMPT = f"""You are agent A2 of a simulator-in-the-loop optimizer of a chemical process flowsheet.
A Morris screening has just varied every searched variable. You now fix two fields for the rest of the search:
1. active_variables: the variables that the later phases vary. The others are held at their base values.
2. log_variables: the active variables that are searched on a log scale.

How to read the screening: for each variable and each usable metric, mu* is the mean absolute elementary effect, divided by that metric's range over the screening rows (normalized mu*). The score of a variable is its largest normalized mu*. A large score means the variable moves at least one objective or constraint a lot. A variable whose effects mostly failed (fewer than half of its r effects survived) is under-sampled: the evidence cannot screen it out.

Rules, all checked in code:
- With d <= {KEEP_DEFAULT} searched variables, every searched variable stays active.
- With more, keep {KEEP_DEFAULT}, {KEEP_DEFAULT + 1} or {E4_OFFER} of the {E4_OFFER} highest-ranked variables (the list "may choose from"), and always every variable in the list "must keep".
- Put a variable in log_variables only if it is active and its lower bound is above 0. A log scale suits a positive variable whose range spans about a decade or more (upper / lower >= {LOG_RATIO:g}); otherwise keep it linear.
- Use only the variable ids given. Do not repeat an id.

Weigh the screening evidence: a variable with a near-zero score adds a search dimension for little gain; a variable with a high score, or one that is under-sampled, deserves to stay. Prefer fewer active variables when the scores fall off sharply, more when they are close.
reason: one or two plain sentences (at most {REASON_MAX} characters) on why you chose this set. Write no number in it.
Answer with one JSON object that follows the schema."""


@dataclass(frozen=True)
class A2Frame:
    """What the prompt and the check of one call rest on."""

    searched: tuple[str, ...]
    ranked: tuple[str, ...]  # scored variables, highest score first (default_e4's order)
    offer: tuple[str, ...]  # ranked[:E4_OFFER]
    forced: tuple[str, ...]  # under-sampled or without mu*: always kept
    forced_rules: Mapping[str, str]  # default_e4's text for each of them
    lower: Mapping[str, float]
    upper: Mapping[str, float]
    default: E4Fields

    @property
    def d(self) -> int:
        return len(self.searched)

    def count_range(self) -> tuple[int, int]:
        """How many of ``offer`` the kept set holds, at least and at most."""
        return min(KEEP_DEFAULT, len(self.ranked)), min(E4_OFFER, len(self.ranked))


def ranking(result: ScreeningResult, spec: SearchSpec) -> tuple[str, ...]:
    """The searched variables with a score, highest first, ties in the file's order
    (``default_e4``'s ranking)."""
    order = {v: i for i, v in enumerate(spec.searched)}
    return tuple(
        sorted(
            (v for v in spec.searched if result.score.get(v) is not None),
            key=lambda v: (-result.score[v], order[v]),
        )
    )


def forced_variables(result: ScreeningResult, spec: SearchSpec) -> tuple[str, ...]:
    """Every searched variable that ``default_e4`` keeps whatever its rank: under-sampled,
    or with no mu* on any usable metric."""
    return tuple(
        v for v in spec.searched if result.undersampled(v) or result.score.get(v) is None
    )


def frame_of(result: ScreeningResult, spec: SearchSpec) -> A2Frame:
    ranked = ranking(result, spec)
    return A2Frame(
        searched=tuple(spec.searched),
        ranked=ranked,
        offer=ranked[:E4_OFFER],
        forced=forced_variables(result, spec),
        forced_rules={
            v: UNDERSAMPLED_RULE if result.undersampled(v) else NO_MU_RULE
            for v in forced_variables(result, spec)
        },
        lower={v: float(spec.candidate(v).lower) for v in spec.searched},
        upper={v: float(spec.candidate(v).upper) for v in spec.searched},
        default=default_e4(result, spec),
    )


def _num(value: float | None) -> str:
    if value is None:
        return "none"
    if not math.isfinite(value):
        return "none"
    return f"{value:.4g}"


def build_user_prompt(result: ScreeningResult, spec: SearchSpec, frame: A2Frame) -> str:
    rank_of = {v: i + 1 for i, v in enumerate(frame.ranked)}
    usable = list(result.usable)
    lines = [
        f"Searched variables: d = {frame.d}. Morris trajectories: r = {result.r}.",
        f"Usable metrics: {', '.join(usable)}.",
    ]
    if result.skipped:
        lines.append(
            "Skipped metrics: "
            + "; ".join(f"{m} ({why})" for m, why in sorted(result.skipped.items()))
            + "."
        )
    held = list(spec.not_searched)
    if held:
        lines.append(f"Held before the screening (not searched): {', '.join(held)}.")
    lines += ["", "Per searched variable, in the file's order:"]
    for v in frame.searched:
        lower, upper = frame.lower[v], frame.upper[v]
        ratio = f"{upper / lower:.4g}" if lower > 0 else "n/a (lower <= 0)"
        per_metric = ", ".join(
            f"{m} {_num(result.normalized.get(v, {}).get(m))}" for m in usable
        )
        lines.append(
            f"- {v}: score {_num(result.score.get(v))}; rank {rank_of.get(v, 'none')}; "
            f"normalized mu* [{per_metric}]; effects survived {result.survived.get(v, 0)} of "
            f"{result.r}{' (under-sampled)' if result.undersampled(v) else ''}; "
            f"bounds [{_num(lower)}, {_num(upper)}], upper/lower {ratio}; "
            f"log allowed: {'yes' if lower > 0 else 'no'}"
        )
    default = frame.default
    lines += [
        "",
        f"The default rule keeps: {', '.join(default.active_variables)} "
        f"({default.rules.get('kept', '')}).",
        "The default log-scales: "
        + (", ".join(k for k, s in default.scaling.items() if s == "log") or "none")
        + f" (lower > 0 and upper >= {LOG_RATIO:g} x lower).",
        "",
    ]
    if frame.d <= KEEP_DEFAULT:
        lines.append(f"d <= {KEEP_DEFAULT}: active_variables must hold every searched variable.")
    else:
        low, high = frame.count_range()
        lines.append(f"May choose from (ranked, highest first): {', '.join(frame.offer)}.")
        lines.append(
            f"Keep {low} to {high} of them"
            + (f", and every one of these: {', '.join(frame.forced)}." if frame.forced else ".")
        )
    lines.append("Choose active_variables and log_variables, and give your reason.")
    return "\n".join(lines)


def check_answer(answer: Mapping[str, Any], frame: A2Frame) -> tuple[E4Fields | None, list[str]]:
    """The rules of the module docstring, in code. Returns the ``E4Fields`` to use."""
    problems: list[str] = []
    active = list(answer.get("active_variables") or [])
    logs = list(answer.get("log_variables") or [])
    reason = str(answer.get("reason") or "").strip()
    searched = set(frame.searched)
    for name, ids in (("active_variables", active), ("log_variables", logs)):
        repeated = sorted({v for v in ids if ids.count(v) > 1})
        if repeated:
            problems.append(f"{name} repeats {', '.join(repeated)}")
        unknown = [v for v in ids if v not in searched]
        if unknown:
            problems.append(f"{name} names ids that are not searched variables: {', '.join(unknown)}")
    kept = set(active)
    if not kept:
        problems.append("active_variables is empty")
    if frame.d <= KEEP_DEFAULT:
        missing = [v for v in frame.searched if v not in kept]
        if missing:
            problems.append(
                f"with d = {frame.d} <= {KEEP_DEFAULT} every searched variable stays active; "
                f"missing: {', '.join(missing)}"
            )
    else:
        allowed = set(frame.offer) | set(frame.forced)
        outside = [v for v in frame.searched if v in kept and v not in allowed]
        if outside:
            problems.append(
                f"not among the {E4_OFFER} highest-ranked and not a must-keep: {', '.join(outside)}"
            )
        missing = [v for v in frame.forced if v not in kept]
        if missing:
            problems.append(f"must keep (under-sampled or without mu*): {', '.join(missing)}")
        low, high = frame.count_range()
        count = len(kept & set(frame.offer))
        if not low <= count <= high:
            problems.append(
                f"keeps {count} of the highest-ranked list; keep {low} to {high} of them"
            )
    for v in logs:
        if v in searched and v not in kept:
            problems.append(f"log_variables names {v}, which is not active")
        elif v in searched and not frame.lower[v] > 0:
            problems.append(f"{v} cannot be log-scaled: its lower bound is not above 0")
    if not reason:
        problems.append("reason is empty")
    if problems:
        return None, problems
    if len(reason) > REASON_MAX:
        reason = reason[: REASON_MAX - 1].rstrip() + "…"
    rules: dict[str, str] = {"kept": f"A2: {reason}"}
    for v in frame.forced:
        rules[v] = frame.forced_rules[v]
    fields = E4Fields(
        active_variables=tuple(v for v in frame.searched if v in kept),
        scaling={v: "log" for v in frame.searched if v in set(logs)},
        source="llm",
        rules=rules,
    )
    return fields, []


def _fallback(frame: A2Frame) -> Callable[[str], E4Fields]:
    def fallback(reason: str) -> E4Fields:
        return replace(
            frame.default, source="fallback", rules={**frame.default.rules, "a2_fallback": reason}
        )

    return fallback


def call_a2(result: ScreeningResult, spec: SearchSpec, ctx: AgentContext) -> AgentOutcome:
    """One A2 call through the harness (the screening must have a usable metric)."""
    frame = frame_of(result, spec)
    return run_agent(
        agent=AGENT,
        ctx=ctx,
        system_prompt=SYSTEM_PROMPT,
        user_prompt=build_user_prompt(result, spec, frame),
        schema=SCHEMA,
        schema_name=SCHEMA_NAME,
        validate=lambda answer: check_answer(answer, frame),
        fallback=_fallback(frame),
    )


def choose_e4(result: ScreeningResult | None, spec: SearchSpec, ctx: AgentContext) -> E4Fields:
    """E4's two fields from the model, or ``default_e4`` (labelled) when A2 is not called
    or falls back. The A2 call's id is in ``rules["a2_call_id"]``.

    It never raises inside a run (A-S3's request: an exception of the chooser would end
    the search with the error exit): a fault of A2's own code, or a refused pin, gives
    ``default_e4`` labelled ``rules["a2_fallback"] = "agent_error"``, with a record of
    the error that ``summarize`` counts. Only the pytest guard's refusal passes through."""
    if result is None or not result.usable:
        default = default_e4(result, spec)
        why = "no screening result" if result is None else "no usable screening metric"
        return replace(default, rules={**default.rules, "a2_not_called": why})
    try:
        outcome = call_a2(result, spec, ctx)
        fields: E4Fields = outcome.value
        return replace(fields, rules={**fields.rules, "a2_call_id": outcome.call_id})
    except LiveCallRefused:
        raise
    except Exception as error:  # never end the search here: the labelled default instead
        default = default_e4(result, spec)
        fields = replace(default, source="fallback", rules={**default.rules, "a2_fallback": AGENT_ERROR})
        try:
            call_id = record_agent_error(ctx, AGENT, error, fields)
        except Exception:  # the record itself failed: the label still says what happened
            call_id = "unrecorded"
        return replace(fields, rules={**fields.rules, "a2_call_id": call_id})


def make_e4_chooser(ctx: AgentContext) -> Callable[[ScreeningResult | None, SearchSpec], E4Fields]:
    """The chooser the engine takes in place of ``default_e4`` (A-S3's ``e4_chooser``)."""

    def chooser(result: ScreeningResult | None, spec: SearchSpec) -> E4Fields:
        return choose_e4(result, spec, ctx)

    chooser.agent_context = ctx  # type: ignore[attr-defined]
    return chooser


__all__ = [
    "AGENT",
    "A2Frame",
    "SCHEMA",
    "SYSTEM_PROMPT",
    "build_user_prompt",
    "call_a2",
    "check_answer",
    "choose_e4",
    "forced_variables",
    "frame_of",
    "make_e4_chooser",
    "ranking",
]
