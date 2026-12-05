"""One agent call through the harness, without HYSYS (stream B-S2; amendment 6, B-S2 item 7).

Subcommands:

- ``smoke``: L0, the harness smoke of brief B-S2 section 5. One call with a tiny strict
  schema (an enum, an integer, a nullable number, an array of objects) and no case data
  at all. It shows that the pinned model takes the strict schema at the pinned effort
  with nothing stripped, and returns usage. Its call fixes the pin of the agent ``L0``.
- ``a1 --base <plain base folder> [--skeleton <variables file>] --run-folder <folder>
  [--cards a1]``: A1 once; writes ``<run folder>/variables.json`` and ``<run folder>/agents/``.
  With ``--cards a1`` A1's handbook cards are on (``briefs/HANDBOOK_RAG_2026-12-04.md``,
  section 5, step 2; section 6, item 4: its off and on calls), and the report adds the counts
  of the cards (``cards``: the retrieval's mode, the ids shown, the ids named). Without
  ``--skeleton`` A1 takes its slots from the base folder (``a1_slots``; the presented
  path), with or without ``handover.json``; the skeleton is a bench test only. Without
  ``--live`` it prints the slots' counts and the names and reasons of the slots that got
  none, with no call and no file written. After a call it also prints the reactor
  variables and the problems that the layer's own checks find in the written file.
- ``a2 --search-folder <stored search folder> --run-folder <folder>``: A2 once on the
  stored ``screening.json`` and ``variables.json`` (read only).
- ``a3 --search-folder <stored search folder> --run-folder <folder>``: A3 once on a copy
  of the stored ``pareto_front.json`` and ``hv_history.csv`` in ``<run folder>/search``,
  with the stored ``evaluations.jsonl`` (read only); then A3's check again.

The agents' checks (A-S1's model checks without HYSYS, amendment 6, A-S1 item 6) print
the outcome, the error classes, the count of problems per try and the field names of the
answer: no value of the case and no validation text. Each refuses a run folder that
already holds a record of its agent, unless ``--again`` is given.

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
import re
import sys
from collections.abc import Callable, Mapping, Sequence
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


ANSWERED_FILE = "answered_model.json"
ANSWERED_FORMAT = "b-s2-answered-model-1"


class AnsweredModel:
    """The model ids that the API answered with while the block runs, read from the
    response objects that the fork's model layer receives (its ``LLMResult`` names only
    the requested model). For L0 as the proof of a model (amendment 16, 16.3). No file of
    the fork changes: two functions of ``sketch2sim.llm`` are wrapped for this process
    only, and restored on exit; the request itself is unchanged."""

    NAMES = ("_invoke_with_param_fallback", "_wait_for_background_response")

    def __init__(self) -> None:
        self.ids: list[str] = []
        self._saved: dict[str, Any] = {}
        self._llm: Any = None

    def _note(self, response: Any) -> None:
        model = getattr(response, "model", None)
        if isinstance(model, str) and model and model not in self.ids:
            self.ids.append(model)

    def __enter__(self) -> AnsweredModel:
        from sketch2sim import llm

        self._llm = llm
        invoke = llm._invoke_with_param_fallback
        wait = llm._wait_for_background_response
        self._saved = {"_invoke_with_param_fallback": invoke, "_wait_for_background_response": wait}

        def invoke_and_note(call: Any, kwargs: dict[str, Any], model: str) -> Any:
            raw, stripped = invoke(call, kwargs, model)
            self._note(raw)
            return raw, stripped

        def wait_and_note(client: Any, response: Any, model: str, log_label: Any, started: Any) -> Any:
            raw = wait(client, response, model, log_label, started)
            self._note(raw)
            return raw

        llm._invoke_with_param_fallback = invoke_and_note
        llm._wait_for_background_response = wait_and_note
        return self

    def __exit__(self, *exc: Any) -> None:
        for name, function in self._saved.items():
            setattr(self._llm, name, function)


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
        with AnsweredModel() as answered:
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
    (log_dir / ANSWERED_FILE).write_text(
        json.dumps(
            {
                "format": ANSWERED_FORMAT,
                "call_id": outcome.call_id,
                "requested_model": pin.get("model"),
                "answered_models": answered.ids,
            },
            indent=1,
        )
        + "\n",
        encoding="utf-8",
    )
    report = {
        "check": SMOKE_AGENT,
        "log_dir": str(log_dir),
        "call_id": outcome.call_id,
        "source": outcome.source,
        "fallback_reason": outcome.fallback_reason,
        "answered_models": answered.ids,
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


# -- the agents' checks (A-S1's model checks without HYSYS; amendment 6, A-S1 item 6) ----
#
# Each reads its stored inputs read-only, writes only into the check's own run folder,
# and prints the outcome, the error classes, the count of problems per try and the field
# names of the answer: never a value of the case, never a validation text (it may quote
# one), never a prompt.


def _agent_try(line: dict[str, Any]) -> dict[str, Any]:
    return {
        "try": line.get("try"),
        "outcome": line.get("outcome"),
        "error_class": line.get("error_class"),
        "n_problems": len(line.get("validation_errors") or []),
        "finish": line.get("finish"),
        "stripped_params": line.get("stripped_params"),
        "duration_s": line.get("duration_s"),
        "tokens": h.usage_tokens(line.get("usage")),
    }


def field_names(value: Any, prefix: str = "") -> list[str]:
    """The field names of an answer, nested names joined by dots, lists as ``[]``."""
    names: set[str] = set()
    if isinstance(value, dict):
        for key, item in value.items():
            name = f"{prefix}{key}"
            names.add(name)
            names.update(field_names(item, f"{name}."))
    elif isinstance(value, list):
        for item in value:
            names.update(field_names(item, prefix.rstrip(".") + "[]." if prefix else "[]."))
    return sorted(names)


def _agent_plan(agent: str, args: argparse.Namespace) -> dict[str, Any]:
    entry = h.pin_entry_for(agent)
    return {
        "check": agent,
        "run_folder": str(args.run_folder),
        "working_folder": str(Path.cwd()),
        "key_file_in_working_folder": (Path.cwd() / ".env").is_file(),
        "key_in_environment": bool(os.environ.get("OPENAI_API_KEY", "").strip()),
        "pin": {"model": _model_or_problem(), "effort": entry.effort,
                "max_output_tokens": entry.max_output_tokens, "deadline_s": entry.deadline_s},
    }


def _agent_context(agent: str, args: argparse.Namespace, call: Callable[..., Any] | None):
    """The context of a live check, or the exit code of a plan or a refusal."""
    entry = h.pin_entry_for(agent)
    if not args.live:
        plan = _agent_plan(agent, args)
        plan["live"] = False
        plan["would_refuse"] = _live_problems(entry)
        print(json.dumps(plan, indent=2))
        return None, 0
    if call is None:
        problems = _live_problems(entry)
        if problems:
            return None, _refuse_agent(agent, "; ".join(problems))
    log_dir = Path(args.run_folder) / "agents"
    earlier = [r for r in h.read_records(log_dir) if r.get("agent") == agent]
    if earlier and not args.again:
        return None, _refuse_agent(agent, f"{log_dir} already holds an {agent} call; give --again")
    # the handbook switch: only the a1 subcommand takes --cards; a2 and a3 get none, as before
    cards = getattr(args, "cards", frozenset())
    return h.AgentContext(log_dir=log_dir, live=True, call=call, cards=cards, handbook=getattr(args, "handbook", None)), None


def _refuse_agent(agent: str, message: str) -> int:
    print(json.dumps({"check": agent, "refused": message}, indent=2))
    return 2


def _agent_report(agent: str, args: argparse.Namespace, call_id: str | None, source: str,
                  reason: str | None, answer: Any, extra: dict[str, Any]) -> int:
    log_dir = Path(args.run_folder) / "agents"
    lines, _ = h.read_tries(log_dir)
    mine = [line for line in lines if call_id is not None and line.get("call_id") == call_id]
    report = {
        "check": agent,
        "run_folder": str(args.run_folder),
        "call_id": call_id,
        "source": source,
        "fallback_reason": reason,
        "tries": [_agent_try(line) for line in mine],
        "answer_fields": field_names(answer) if source == "llm" else [],
        **extra,
    }
    print(json.dumps(report, indent=2))
    return 0 if source == "llm" else 1


BED_MEMBER = "TubeLengthValue"
"""The member of a bed-volume variable's handle: A1's reactor slot (E1's ``bed_length``)."""


def _is_bed(handle: Any) -> bool:
    return isinstance(handle, Mapping) and handle.get("member") == BED_MEMBER


def _a1_slots(args: argparse.Namespace):
    """The base folder's inputs, A1's slots and the slots that got none, with the registry
    that A1 checks them against: no model call and no file written. Without
    ``--skeleton`` these are the slots of the presented path (``a1_slots.slots_for``)."""
    from sketch2sim.optim.agents import a1_slots
    from sketch2sim.optim.agents import a1_variables as a1
    from sketch2sim.optim.hysys.com_facts import load_registry

    inputs = a1.load_base_inputs(args.base, skeleton=args.skeleton)
    registry = load_registry()
    if inputs.skeleton is None:
        slots, no_slot = a1_slots.slots_for(inputs, None, registry)
    else:
        slots, no_slot = a1.skeleton_slots(inputs, None, registry), ()
    return inputs, list(slots), tuple(no_slot), registry


_STANDALONE_NUMBER = re.compile(r"(?<![A-Za-z0-9_.\-])-?\d+(?:[.,]\d+)?(?:[eE][-+]?\d+)?(?![A-Za-z0-9_])")
"""A number that stands alone in a text (not a digit of a name such as ``S12`` or ``RCY-1``)."""


def masked_reason(text: str) -> str:
    """A slot's no-slot text with every standalone number of its reason replaced by ``#``:
    the name before the first ``": "`` stays, and no value can reach the printed plan."""
    label, sep, reason = str(text).partition(": ")
    return label + sep + _STANDALONE_NUMBER.sub("#", reason) if sep else _STANDALONE_NUMBER.sub("#", label)


def _a1_shape(inputs: Any, slots: Sequence[Any], no_slot: Sequence[str]) -> dict[str, Any]:
    """Counts and names only: the path, the note, the slots, the reactor slots, the texts of
    the slots that got none and of the slots that the candidate list leaves out (amendment
    159, 159.2, item 1 (a)): names and reasons, each standalone number of a reason masked;
    never a value."""
    from sketch2sim.optim.agents import a1_variables as a1

    return {
        "path": "slots" if inputs.skeleton is None else "skeleton (bench test only)",
        "hand_over_note": "handover.json" if inputs.handover is not None else a1.BENCH_NOTE,
        "slots": sum(1 for s in slots if not s.structural),
        "structural_slots": sum(1 for s in slots if s.structural),
        "reactor_slots": sum(1 for s in slots if _is_bed(s.handle)),
        "no_slot": [masked_reason(t) for t in no_slot],
        "not_offered": [masked_reason(t) for t in a1.offered_slots(slots)[1]],
    }


def _a1_cards(
    log_dir: Path, call_id: str | None, answer: Any, written: Any = None, rows: Sequence[str] = ()
) -> dict[str, Any]:
    """Counts only, when A1's cards are on (``--cards a1``): the retrieval's mode, how many ids
    it showed, how many distinct ids the accepted answer names, how many of the ids shown stand
    in a variable's justification of ``variables.json`` (``written``; the card lines say never
    there, and no answer is refused for it: a count, for A-S1's note line, the readers'
    e_a1cards-4), and the class of a failed retrieval's error. No card id and no text.

    The count ``in_justification`` leaves out the ids of the table's rows (``rows``, the row ids
    of the table that A1 read): those rows are cards too, with the same ids, and A1's base prompt
    shows them by id and asks for them in ``handbook_row``, so a justification may cite one
    without naming a card (amendment 133, 133.4, item 2 (a); the readers' j_agents-1 on 413532e).
    ``shown`` and ``named`` keep them."""
    record = next((r for r in h.read_records(log_dir) if call_id is not None and r.get("call_id") == call_id), {})
    retrievals = record.get("retrievals") if isinstance(record.get("retrievals"), Mapping) else {}
    variables = answer.get("variables") if isinstance(answer, Mapping) else None
    named = {c for v in variables or [] if isinstance(v, Mapping) for c in v.get("cards") or [] if isinstance(c, str)}
    out = {"mode": retrievals.get("mode"), "shown": len(retrievals.get("ids") or []), "named": len(named)}
    ids = retrievals.get("ids")
    if isinstance(ids, (list, tuple)):
        left_out = {row_id for row_id in rows if isinstance(row_id, str)}
        ids = [i for i in ids if not (isinstance(i, str) and i in left_out)]
    out["in_justification"] = in_justification(ids, written)
    if retrievals.get("error_class"):
        out["error_class"] = retrievals["error_class"]
    return out


def in_justification(ids: Any, written: Any) -> int:
    """How many distinct ids of ``ids`` stand, as a whole id, in the justification of any variable
    of ``written`` (``variables.json``'s mapping); 0 for anything else."""
    variables = written.get("variables") if isinstance(written, Mapping) else None
    texts = [v["justification"] for v in variables or [] if isinstance(v, Mapping) and isinstance(v.get("justification"), str)]
    shown = dict.fromkeys(i for i in ids or [] if isinstance(i, str) and i) if isinstance(ids, (list, tuple)) else {}
    return sum(
        1 for card_id in shown
        if any(re.search(rf"(?<![\w-]){re.escape(card_id)}(?![\w-])", text) for text in texts)
    )


def run_a1(args: argparse.Namespace, call: Callable[..., Any] | None) -> int:
    from sketch2sim.optim.agents import a1_variables as a1

    if args.cards and a1.CARD_SWITCH not in h.WIRED_CARD_AGENTS:  # refused, never ignored (amendment 126)
        return _refuse_agent(
            "A1",
            "--cards a1: A1's handbook cards are not wired in this build (_harness.WIRED_CARD_AGENTS; step 2"
            " of briefs/HANDBOOK_RAG_2026-12-04.md)",
        )
    if not args.live:
        # the plan, and A1's slots on this base folder, built without a call or a write
        plan = _agent_plan("A1", args)
        plan["live"] = False
        plan["would_refuse"] = _live_problems(h.pin_entry_for("A1"))
        if args.cards:
            plan["cards"] = sorted(args.cards)
        try:
            inputs, slots, no_slot, _ = _a1_slots(args)
            plan.update(_a1_shape(inputs, slots, no_slot))
            a1.candidate_list(slots)  # A1's refusal when no slot is offered, as with --live
        except (a1.A1InputError, OSError) as error:
            plan["refused"] = f"{type(error).__name__}: {error}"
        print(json.dumps(plan, indent=2))
        return 0
    ctx, code = _agent_context("A1", args, call)
    if ctx is None:
        return code
    try:
        inputs, slots, no_slot, registry = _a1_slots(args)
        result = a1.propose(inputs, ctx, reader=None, registry=registry)
    except (a1.A1InputError, OSError, h.PinMismatch, h.HarnessError, h.LiveCallRefused) as error:
        return _refuse_agent("A1", f"{type(error).__name__}: {error}")
    out = Path(args.run_folder) / "variables.json"
    out.write_text(json.dumps(result.variables_json, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    variables = result.variables_json.get("variables", [])
    shape = _a1_shape(inputs, slots, result.no_slot)
    extra = {
        "variables_json": str(out),
        "path": shape["path"],
        "hand_over_note": shape["hand_over_note"],
        "variables": len(variables),
        "kept": sum(1 for v in variables if v.get("opposed_by")),
        "structural": len(result.variables_json.get("structural_tier", [])),
        "reactor_variables": sum(1 for v in variables if _is_bed(v.get("hysys_handle"))),
        "reactor_kept": sum(1 for v in variables if _is_bed(v.get("hysys_handle")) and v.get("opposed_by")),
        "no_slot": len(result.no_slot),
        "not_offered": len(result.not_offered),  # left out of the candidate list (159.2, item 1 (a))
        # the written file through the layer's own checks again: parse_variables,
        # check_ready_for_search, check_bounds, the registry (P13's pass test)
        "file_problems": len(a1.check_file(result.variables_json, inputs, registry)),
        "held_by_fallback": len(result.held_by_fallback),
        "fallback_problems": len(result.fallback_problems),
    }
    answer = None
    if result.outcome.source == "llm":
        answer = next((r.get("answer") for r in h.read_records(ctx.log_dir)
                       if r.get("call_id") == result.outcome.call_id), None)
    if h.cards_on(ctx, "a1"):
        rows = [row.row_id for row in a1.load_handbook()]  # the table that a1.propose read (handbook=None)
        extra["cards"] = _a1_cards(ctx.log_dir, result.outcome.call_id, answer, result.variables_json, rows)
    return _agent_report("A1", args, result.outcome.call_id, result.outcome.source,
                         result.outcome.fallback_reason, answer, extra)


def screening_from_folder(folder: Path):
    """The ``ScreeningResult`` and ``SearchSpec`` of a stored search folder, from its
    ``screening.json`` and ``variables.json``. The stored file holds the effects' counts,
    not the effects, so ``effects`` is left empty (A2 reads none)."""
    from sketch2sim.optim.engine.screening import Metric, ScreeningResult
    from sketch2sim.optim.engine.space import SearchSpec
    from sketch2sim.optim.variables import load_variables

    folder = Path(folder)
    data = json.loads((folder / "screening.json").read_text(encoding="utf-8"))
    spec = SearchSpec.from_variables(load_variables(folder / "variables.json"))
    per = data["variables"]
    variables = tuple(per)
    r = int(data["r"])
    usable = tuple(data.get("metrics_used") or ())
    skipped = dict(data.get("metrics_skipped") or {})
    result = ScreeningResult(
        r=r,
        variables=variables,
        metrics=tuple(Metric(m) for m in (*usable, *skipped)),
        usable=usable,
        skipped=skipped,
        ranges=dict(data.get("ranges") or {}),
        effects={v: {m: (None,) * r for m in usable} for v in variables},
        survived={v: int(per[v]["effects_survived"]) for v in variables},
        mu_star={v: dict(per[v].get("mu_star") or {}) for v in variables},
        normalized={v: dict(per[v].get("normalized_mu_star") or {}) for v in variables},
        score={v: per[v].get("score") for v in variables},
        trajectory_eval_ids=tuple(tuple(t) for t in data.get("trajectories") or ()),
    )
    return result, spec


def run_a2(args: argparse.Namespace, call: Callable[..., Any] | None) -> int:
    from sketch2sim.optim.agents import a2_strategy as a2

    ctx, code = _agent_context("A2", args, call)
    if ctx is None:
        return code
    try:
        result, spec = screening_from_folder(Path(args.search_folder))
        fields = a2.choose_e4(result, spec, ctx)
    except (h.PinMismatch, h.HarnessError, h.LiveCallRefused, OSError, KeyError, ValueError) as error:
        return _refuse_agent("A2", f"{type(error).__name__}: {error}")
    call_id = fields.rules.get("a2_call_id")
    if call_id is None:
        return _agent_report("A2", args, None, "not_called", fields.rules.get("a2_not_called"), None, {})
    answer = next((r.get("answer") for r in h.read_records(ctx.log_dir) if r.get("call_id") == call_id), None)
    source = "llm" if fields.source == "llm" else "fallback"
    extra = {"searched": len(spec.searched), "kept": len(fields.active_variables),
             "log_scaled": sum(1 for s in fields.scaling.values() if s == "log")}
    return _agent_report("A2", args, call_id, source, fields.rules.get("a2_fallback"), answer, extra)


def read_ledger(path: Path) -> list[dict[str, Any]]:
    """The rows of an ``evaluations.jsonl``, read only (a cut last line is left out)."""
    rows = []
    for raw in Path(path).read_text(encoding="utf-8").splitlines():
        if not raw.strip():
            continue
        try:
            row = json.loads(raw)
        except ValueError:
            continue
        if isinstance(row, dict):
            rows.append(row)
    return rows


def run_a3(args: argparse.Namespace, call: Callable[..., Any] | None) -> int:
    import shutil

    from sketch2sim.optim.agents import a3_tradeoff as a3

    ctx, code = _agent_context("A3", args, call)
    if ctx is None:
        return code
    source_folder = Path(args.search_folder)
    work = Path(args.run_folder) / "search"
    try:
        work.mkdir(parents=True, exist_ok=True)
        for name in (a3.FRONT_FILE, a3.HV_FILE):
            if (source_folder / name).is_file() and not (work / name).exists():
                shutil.copyfile(source_folder / name, work / name)
        front = json.loads((work / a3.FRONT_FILE).read_text(encoding="utf-8"))
        rows = read_ledger(source_folder / "evaluations.jsonl")
        base = str(front.get("base_case_id"))
        result = a3.write_tradeoff(work, rows, base, ctx)
        recheck = a3.recheck(work, rows, base)
    except (a3.A3InputError, h.PinMismatch, h.HarnessError, h.LiveCallRefused, OSError, ValueError) as error:
        return _refuse_agent("A3", f"{type(error).__name__}: {error}")
    extra = {
        "output": str(result.json_path),
        "tradeoffs": len(result.answer.get("tradeoffs") or []),
        "relations": len(result.answer.get("relations") or []),
        "recheck_problems": len(recheck),
    }
    return _agent_report("A3", args, result.outcome.call_id, result.outcome.source,
                         result.outcome.fallback_reason, result.answer, extra)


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
    for name, text in (("a1", "A1 on a plain base folder (its slots; a skeleton is a bench test only)"),
                       ("a2", "A2 on a stored search folder's Morris result"),
                       ("a3", "A3 on a stored search folder's verified front")):
        agent = sub.add_parser(name, help=text)
        agent.add_argument("--run-folder", required=True, type=Path,
                           help="the check's own folder (agents\\ and the outputs go here)")
        agent.add_argument("--live", action="store_true", help="call the model (else print the plan)")
        agent.add_argument("--again", action="store_true", help="allow a second live call in the folder")
        if name == "a1":
            agent.add_argument("--base", required=True, type=Path, help="the plain base folder (read only)")
            agent.add_argument("--skeleton", type=Path,
                               help="the skeleton variables file (a bench test only; without it A1 takes the base's slots)")
            agent.add_argument(
                "--cards",
                type=lambda text: h.card_switch(text, ("a1",)),
                default=frozenset(),
                metavar="AGENTS",
                help=(
                    "the agents whose handbook cards are on, comma-separated; this subcommand takes only 'a1'"
                    " (briefs/HANDBOOK_RAG_2026-12-04.md, section 4); left out: none"
                ),
            )
        else:
            agent.add_argument("--search-folder", required=True, type=Path,
                               help="the stored search folder (read only)")
    return parser


def main(
    argv: Sequence[str] | None = None,
    *,
    call: Callable[..., Any] | None = None,
    handbook: Callable[..., Any] | None = None,
) -> int:
    """The command. ``call`` (a fake model) and ``handbook`` (a stand-in retrieval) are for tests only."""
    args = build_parser().parse_args(argv)
    args.handbook = handbook
    runners = {"smoke": run_smoke, "a1": run_a1, "a2": run_a2, "a3": run_a3}
    return runners[args.command](args, call)


if __name__ == "__main__":
    sys.exit(main())
