"""One agent call through the harness, without HYSYS (stream B-S2; amendment 6, B-S2 item 7).

Subcommands:

- ``smoke``: L0, the harness smoke of brief B-S2 section 5. One call with a tiny strict
  schema (an enum, an integer, a nullable number, an array of objects) and no case data
  at all. It shows that the pinned model takes the strict schema at the pinned effort
  with nothing stripped, and returns usage. Its call fixes the pin of the agent ``L0``.

Without ``--live`` a subcommand only prints what it would send (the pin, the checks) and
calls nothing. With ``--live`` it also needs the environment flag ``S2S_OPTIM_LIVE_LLM=1``,
a key that the fork's configuration finds (the key file in the folder the command runs
from, which only Haochen copies), and a client time limit (``S2S_LLM_TIMEOUT``) no longer
than the agent's deadline per try. It refuses to run a second live smoke into the same
folder unless ``--again`` is given.

It prints one JSON object: the outcome, the error classes, the field names and the
numbers of the call (tokens, seconds). It never prints a prompt, a key or a header.
Exit codes: 0 accepted with the pin kept; 1 the call ended in the fallback; 2 refused
before any call.

One command for L0, run from the stream's working folder (``progress/B-S2.md``)::

    $env:S2S_OPTIM_LIVE_LLM='1'; $env:S2S_LLM_TIMEOUT='600'; <FORK>\\.venv\\Scripts\\python.exe -m sketch2sim.optim.agents.live_check smoke --live --log-dir <FORK>\\logs\\notes_A\\b-s2_L0
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

from sketch2sim import config
from sketch2sim.optim.agents import _harness as h

SMOKE_AGENT = "L0"
SMOKE_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "status": {"type": "string", "enum": ["ok"]},
        "sum": {"type": "integer"},
        "half": {"type": ["number", "null"]},
        "items": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"name": {"type": "string"}, "value": {"type": "number"}},
                "required": ["name", "value"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["status", "sum", "half", "items"],
    "additionalProperties": False,
}
SMOKE_SYSTEM = (
    "You are the test of a structured-output harness. Answer with one JSON object that "
    "follows the schema exactly."
)
SMOKE_USER = (
    'Set "status" to "ok". Set "sum" to the sum of 2 and 3. Set "half" to null. Set '
    '"items" to two entries in this order: name "a" with value 1, then name "b" with value 2.'
)
EXPECTED_ITEMS = [{"name": "a", "value": 1}, {"name": "b", "value": 2}]


def check_smoke(answer: dict[str, Any]) -> tuple[Any, list[str]]:
    problems: list[str] = []
    if answer.get("status") != "ok":
        problems.append('"status" must be "ok"')
    if answer.get("sum") != 5:
        problems.append('"sum" must be the sum of 2 and 3')
    if answer.get("half") is not None:
        problems.append('"half" must be null')
    items = [{"name": i.get("name"), "value": i.get("value")} for i in answer.get("items") or []]
    if items != EXPECTED_ITEMS:
        problems.append('"items" must be a with 1, then b with 2')
    return dict(answer), problems


def smoke_fallback(reason: str) -> dict[str, Any]:
    return {"status": "fallback", "reason": reason}


def _refuse(message: str) -> int:
    print(json.dumps({"check": SMOKE_AGENT, "refused": message}, indent=2))
    return 2


def _live_problems(entry: h.PinEntry) -> list[str]:
    """What keeps a live call from starting, named by the setting to change."""
    problems: list[str] = []
    if os.environ.get(h.LIVE_ENV, "").strip() != "1":
        problems.append(f"the environment flag {h.LIVE_ENV}=1 is not set in this shell")
    if not os.environ.get("OPENAI_API_KEY", "").strip():
        problems.append(
            f"no key: the key file is not in {Path.cwd()} (the folder this command runs "
            "from) and the environment holds none; only Haochen copies it"
        )
    if float(config.LLM_TIMEOUT) > entry.deadline_s:
        problems.append(
            f"the client time limit is {float(config.LLM_TIMEOUT):g} s, longer than the "
            f"deadline per try of {entry.deadline_s:g} s: set S2S_LLM_TIMEOUT to "
            f"{entry.deadline_s:g} or less in this shell"
        )
    return problems


def _earlier_live_smoke(log_dir: Path) -> bool:
    return any(
        record.get("agent") == SMOKE_AGENT and record.get("live") is True
        for record in h.read_records(log_dir)
    )


def _try_summary(line: dict[str, Any]) -> dict[str, Any]:
    return {
        "try": line.get("try"),
        "outcome": line.get("outcome"),
        "error_class": line.get("error_class"),
        "finish": line.get("finish"),
        "stripped_params": line.get("stripped_params"),
        "omitted_params": line.get("omitted_params"),
        "duration_s": line.get("duration_s"),
        "tokens": h.usage_tokens(line.get("usage")),
        "usage_fields": sorted((line.get("usage") or {}).keys()),
        "validation_errors": line.get("validation_errors"),
    }


def run_smoke(args: argparse.Namespace, call: Callable[..., Any] | None) -> int:
    log_dir = Path(args.log_dir)
    entry = h.pin_entry_for(SMOKE_AGENT)
    plan = {
        "check": SMOKE_AGENT,
        "log_dir": str(log_dir),
        "working_folder": str(Path.cwd()),
        "key_file_in_working_folder": (Path.cwd() / ".env").is_file(),
        "pin": {
            "model": _model_or_problem(),
            "effort": entry.effort,
            "max_output_tokens": entry.max_output_tokens,
            "deadline_s": entry.deadline_s,
            "api": config.OPENAI_API_MODE,
            "background": bool(config.LLM_BACKGROUND),
            "client_timeout_s": float(config.LLM_TIMEOUT),
            "harness_version": h.HARNESS_VERSION,
        },
        "schema_name": "l0_smoke",
        "schema_sha256": h._sha256(h._canonical(SMOKE_SCHEMA)),
    }
    if not args.live:
        plan["live"] = False
        plan["would_refuse"] = _live_problems(entry)
        print(json.dumps(plan, indent=2))
        return 0
    if call is None:
        problems = _live_problems(entry)
        if problems:
            return _refuse("; ".join(problems))
    if _earlier_live_smoke(log_dir) and not args.again:
        return _refuse(f"{log_dir} already holds a live L0 call; give --again to make another")
    ctx = h.AgentContext(log_dir=log_dir, live=True, call=call)
    try:
        outcome = h.run_agent(
            agent=SMOKE_AGENT,
            ctx=ctx,
            system_prompt=SMOKE_SYSTEM,
            user_prompt=SMOKE_USER,
            schema=SMOKE_SCHEMA,
            schema_name="l0_smoke",
            validate=check_smoke,
            fallback=smoke_fallback,
        )
    except (h.PinMismatch, h.HarnessError, h.LiveCallRefused) as error:
        return _refuse(f"{type(error).__name__}: {error}")
    lines, _ = h.read_tries(log_dir)
    mine = [line for line in lines if line.get("call_id") == outcome.call_id]
    pin = h.read_pin(log_dir)["agents"].get(SMOKE_AGENT, {})
    accepted = outcome.source == "llm"
    report = {
        "check": SMOKE_AGENT,
        "log_dir": str(log_dir),
        "call_id": outcome.call_id,
        "source": outcome.source,
        "fallback_reason": outcome.fallback_reason,
        "tries": [_try_summary(line) for line in mine],
        "pin": {key: pin.get(key) for key in (*h.PIN_KEYS, "api", "background", "client_timeout_s", "fixed_at_utc")},
        "verdict": (
            "accepted on try {} with the strict schema kept and nothing stripped".format(
                next((t["try"] for t in mine if t.get("outcome") == h.ACCEPTED), "?")
            )
            if accepted
            else f"NOT accepted: fallback {outcome.fallback_reason}; see the tries"
        ),
    }
    print(json.dumps(report, indent=2))
    return 0 if accepted else 1


def _model_or_problem() -> str:
    try:
        return h.configured_model()
    except h.PinMismatch as error:
        return f"(no single model: {error})"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m sketch2sim.optim.agents.live_check",
        description="One agent call through the harness, without HYSYS.",
    )
    sub = parser.add_subparsers(dest="command", required=True)
    smoke = sub.add_parser("smoke", help="L0: one call with a tiny strict schema")
    smoke.add_argument("--log-dir", required=True, help="folder of the call log (made if missing)")
    smoke.add_argument("--live", action="store_true", help="call the model (else print the plan)")
    smoke.add_argument("--again", action="store_true", help="allow a second live L0 in the folder")
    return parser


def main(argv: Sequence[str] | None = None, *, call: Callable[..., Any] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "smoke":
        return run_smoke(args, call)
    return 2  # argparse refuses an unknown subcommand before this


if __name__ == "__main__":
    sys.exit(main())
