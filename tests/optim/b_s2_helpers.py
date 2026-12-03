"""Stand-in models for tests of the agents' callers (stream B-S2's test helper).

``ObedientModel`` stands in for ``llm.complete`` like ``agents_guard.ScriptedModel``, but
needs no script: it reads the prompt of A1, A2 or A3 and answers so that the agent's
checks in code accept the answer on try 1. It is for the stand-in tests of the code that
calls the agents (A-S1's launcher hooks, A-S3's integration, B-S2's end-to-end test):
pass it as ``AgentContext(call=ObedientModel())``. It makes no choice worth reporting:

- A1: every variable that is not held is kept, opposed by the first two objectives; its
  bounds are the base value +- 10 % (a split, a recovery or a fraction +- a twentieth,
  a temperature +- 10 K); a structural entry gets the base value +- 2; class ``guess``.
- A2: the first six of the ranked list plus the must-keep ones, or every variable when
  d <= 6; no log scale.
- A3: the selection's recommended point (else the first verified point), one trade-off
  that cites one cell and writes no number, no relation.

Any other agent gets an ``LLMError``, which the harness counts as a failed try.
"""

from __future__ import annotations

import json
from typing import Any

from sketch2sim import llm
from tests.optim.agents_guard import result

_DECODER = json.JSONDecoder()


def _json_after(text: str, header: str) -> Any:
    """The JSON value on the first line after ``header`` that starts one (A3's format 2 puts
    two lines of text between the line of its tables and the tables)."""
    start = text.index(header)
    start = text.index("\n", start) + 1
    while not text.startswith(("{", "["), start):
        start = text.index("\n", start) + 1
    value, _ = _DECODER.raw_decode(text, start)
    return value


def _line_after(text: str, header: str) -> str | None:
    for line in text.splitlines():
        if line.startswith(header):
            return line[len(header):].strip()
    return None


def _ids(listing: str) -> list[str]:
    return [part.strip() for part in listing.rstrip(".").split(",") if part.strip()]


def _a1(prompt: str) -> dict[str, Any]:
    objectives = [o["id"] for o in _json_after(prompt, "Objectives (")]
    variables = _json_after(prompt, "Variables (the candidate slots")
    structural = _json_after(prompt, "Structural entries (")
    answer_vars = []
    for v in variables:
        base = float(v["base_value"])
        quantity = v.get("quantity")
        if quantity in ("split_fraction", "recovery", "mole_fraction"):
            half = min(0.05, base / 2, (1 - base) / 2)
        elif quantity == "temperature":
            half = 10.0
        else:
            half = max(abs(base) * 0.1, 1e-6)
        keep = not v.get("held")
        answer_vars.append({
            "id": v["id"],
            "keep": keep,
            "lower": base - half,
            "upper": base + half,
            "class": "guess",
            "handbook_row": None,
            "justification": "Stand-in answer around the base value.",
            "confidence": 0.5,
            "opposed_by": objectives[:2] if keep else [],
        })
    answer: dict[str, Any] = {"variables": answer_vars}
    if structural:  # A1's schema has no structural list when the case has none
        answer["structural"] = [
            {"id": s["id"], "lower": max(1, int(s["base_value"]) - 2), "upper": int(s["base_value"]) + 2}
            for s in structural
        ]
    return answer


def _a2(prompt: str) -> dict[str, Any]:
    offer = _line_after(prompt, "May choose from (ranked, highest first):")
    if offer is None:
        keep = [line[2:].split(":", 1)[0] for line in prompt.splitlines()
                if line.startswith("- ") and ": score " in line]
    else:
        keep = _ids(offer)[:6]
        must = _line_after(prompt, "Keep ")
        if must and "every one of these:" in must:
            keep += [v for v in _ids(must.split("every one of these:", 1)[1]) if v not in keep]
    return {"active_variables": keep, "log_variables": [],
            "reason": "Stand-in answer: the strongest variables stay active."}


def _a3(prompt: str) -> dict[str, Any]:
    front = [int(i) for i in _ids(_line_after(prompt, "Verified front points (eval ids):") or "")]
    selection = json.loads(_line_after(prompt, "Selection:") or "{}")
    recommended = next((int(i) for i in selection.get("recommended_ids") or [] if int(i) in front),
                       front[0] if front else 0)
    tables = _json_after(prompt, "Tables (table -> key -> value)")
    table, cells = next(((t, c) for t, c in tables.items() if c), (None, {}))
    key, value = next(iter(cells.items())) if cells else (None, None)
    tradeoffs = [{"text": "The verified front shows the trade-off the tables give.",
                  "cites": [{"table": table, "key": key, "value": value}]}] if table else []
    return {"tradeoffs": tradeoffs, "relations": [], "recommended_eval_id": recommended,
            "reason": "Stand-in answer: the selection's recommended point."}


class ObedientModel:
    """A fake ``llm.complete`` that answers A1, A2 and A3 from their prompts."""

    def __init__(self) -> None:
        self.calls: list[dict[str, Any]] = []

    def __call__(self, model, system_prompt, user_prompt, **kwargs) -> llm.LLMResult:
        self.calls.append({"model": model, "system_prompt": system_prompt,
                           "user_prompt": user_prompt, **kwargs})
        system = system_prompt or ""
        for agent, answer in (("agent A1 ", _a1), ("agent A2 ", _a2), ("agent A3 ", _a3)):
            if agent in system:
                return result(answer(user_prompt), model=model)
        raise llm.LLMError("the obedient stand-in answers A1, A2 and A3 only")


__all__ = ["ObedientModel"]
