"""The shared harness of the optimizer's language-model agents (stream B-S2).

One agent call is up to ``MAX_TRIES`` tries of the fork's ``llm.complete`` (unchanged)
with a strict JSON schema. Each answer is parsed, checked against the schema's structure
in code, then checked by the agent's own validator in code. The problems of try n are put
into the prompt of try n+1. After ``MAX_TRIES`` failed tries the agent's labelled fallback
is returned. The model makes only closed, checkable choices; arithmetic stays in code.

A try fails as one of:

- ``rejected``: the answer is not JSON, not an object, does not fit the schema, or the
  agent's validator found problems;
- ``llm_error``: the model call raised (any exception: ``LLMError``, the ``OSError`` of a
  missing key, a client error passed on as it is);
- ``deadline``: no answer within the agent's deadline per try (the call runs in a daemon
  thread, so a call past its deadline cannot hold the process open);
- ``pin_not_kept``: the answer came back with a non-empty ``stripped_params`` (a lowered
  effort, a schema downgraded to ``json_object``, a clamped output cap, ...).

The fallback reason is the outcome of the last try: ``rejected_3``, ``llm_error``,
``deadline`` or ``pin_not_kept``; ``llm_disabled`` when no call was made at all (live
calls not switched on).

After a try that ended ``llm_error`` with a class of ``WAIT_ERROR_CLASSES`` (the SDK's connection
error and its request timeout), an agent of ``CONNECTION_WAITS_S`` (A1, A2 and A3) waits before its
next try, and that try sends the same message again (amendment 146; the request timeout since
FIX-AGENTS, task 1, of 6 December).

Files in ``ctx.log_dir`` (``<run folder>/agents``):

- ``llm_calls.jsonl``: one line per try (``TRY_FIELDS``, then ``LINE_EXTRA_FIELDS`` where they apply);
- ``llm_answers.jsonl``: one line per live try (``ANSWER_FIELDS``): the model name and the
  response id that the API answered with (amendment 57, 57.5). They are in a file of their
  own because the prompt audit searches ``llm_calls.jsonl`` and the ``*.json`` files of this
  folder as prompt text;
- ``<agent>_<call_id>.json``: one record per agent call (format ``RECORD_FORMAT``): the
  source (``llm`` or ``fallback``), the fallback reason, the tries, the accepted answer or
  the fallback value, and the transcript (system prompt, each try's user prompt and answer
  text); ``record_outcome`` adds an action's outcome to it later (A4);
- ``model_pin.json`` (format ``PIN_FORMAT``): ``{"format", "agents": {<agent>: entry}}``,
  one entry per agent, written at the agent's first call in the folder. A later call of
  that agent with another model, effort, output cap, deadline, harness version or live
  flag is refused (``PinMismatch``) before any try.

Live calls need three things: ``ctx.live``, the environment flag ``S2S_OPTIM_LIVE_LLM=1``,
and no pytest. Under pytest a call without an injected fake ``ctx.call`` raises
``LiveCallRefused`` before any network use. Without ``ctx.live`` and the flag the fallback
is taken with the reason ``llm_disabled`` and nothing is called.

The model is the one that the fork's configuration already uses (``configured_model``);
the harness names no model of its own (amendment 6). Images are passed on only for the
agent ``reader`` (the reader call of B-S1's value agent), and for the agent ``builder`` when
the call's context carries ``book`` = ``"open"`` (an open-book run, RULES.md rule 23);
every other agent refuses an image (RULES.md rule 16). The call record names the book.

The answered model and the response id: ``llm.complete`` returns an ``LLMResult`` that names
only the requested model and drops the response object. At the first live try of a process
(never at import), and again at each live try where they are gone, the harness puts a
pass-through wrapper on the two functions of the fork's ``sketch2sim.llm`` that receive the
response object (``ANSWER_WRAPPED``); no file of the fork changes. Each wrapper returns what
the wrapped function returned and raises what it raised. It reads ``model`` and ``id`` of
the response into the slot of the live try that runs in its thread, and leaves alone a
thread with no open slot (the fork's own pipeline, or any call outside a live try). In
background mode the create call gives the id and the polled final response the model. A
capture that fails, or a write of ``llm_answers.jsonl`` that fails, changes nothing else of
the call.

The log holds no key and no request header: prompts are the agents' own texts, and an
error text is cut short and has anything shaped like a key or a bearer token removed.

The handbook hook (``briefs/HANDBOOK_RAG_2026-12-04.md``, section 3, items 7, 8 and 11;
amendment 119). ``AgentContext.cards`` names the agents whose handbook cards are on (by
their switch names, ``CARD_AGENTS``; empty by default), and ``AgentContext.handbook`` is the
retrieval callable ``retrieve(ctx, agent, queries)`` or None. A wired agent asks
:func:`retrieve_cards`, which returns None and calls nothing while the switch does not name
the agent; with ``handbook`` None it imports ``agents.handbook`` inside the function (no
module imports it at module level). Once the agent is on it never raises: a failure of the
import or of the callable gives :func:`failed_retrieval` (amendment 123, 123.3). ``run_agent``
and :func:`record_agent_error` take ``retrievals`` only when the agent is on; the call record
then gets the keys ``cards`` (the switch) and ``retrievals`` beside ``book``, and only then.
A context without the two fields reads as off. :func:`keep_embedding_pin` writes the
folder's embedding model as the top-level key ``embedding`` of ``model_pin.json`` (never
under ``agents``) at the first
retrieval and refuses another model later (``PinMismatch``). With the switch left out, every
prompt, record and pin file is what it was before the hook.
"""

from __future__ import annotations

import argparse
import functools
import hashlib
import json
import math
import os
import re
import secrets
import statistics
import subprocess
import sys
import threading
import time
from collections import Counter
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, fields, is_dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from sketch2sim import config, llm

HARNESS_VERSION = "b-s2-1"
MAX_TRIES = 3

DEFAULT_EFFORT = "high"  # DEFAULT (brief B-S2 section 7; fixed at L0)
DEFAULT_MAX_OUTPUT_TOKENS = 32000  # DEFAULT (brief B-S2 section 5)
DEFAULT_DEADLINE_S = 600.0  # DEFAULT (brief B-S2 section 5: 600 s per try)

LIVE_ENV = "S2S_OPTIM_LIVE_LLM"
"""The environment flag a live call needs besides ``AgentContext.live``."""

IMAGE_AGENTS = frozenset({"reader"})
"""Agents that may send an image in any run: the reader call of B-S1's value agent."""

OPEN_BOOK_IMAGE_AGENTS = frozenset({"builder"})
"""Agents that may send an image only when the call's context carries ``book`` =
``"open"`` (``STRUCTURE.md`` section 9, switch 1; ``RULES.md`` rule 23)."""

BOOKS = ("closed", "open")
"""The values of ``AgentContext.book``; None is a closed-book run."""

LOG_FILE = "llm_calls.jsonl"
ANSWERS_FILE = "llm_answers.jsonl"
PIN_FILE = "model_pin.json"
RECORD_FORMAT = "b-s2-agent-record-1"
PIN_FORMAT = "b-s2-pin-1"
SUMMARY_FORMAT = "b-s2-summary-1"

ACCEPTED = "accepted"
REJECTED = "rejected"
LLM_ERROR = "llm_error"
DEADLINE = "deadline"
PIN_NOT_KEPT = "pin_not_kept"
TRY_OUTCOMES = (ACCEPTED, REJECTED, LLM_ERROR, DEADLINE, PIN_NOT_KEPT)

LLM_DISABLED = "llm_disabled"
AGENT_ERROR = "agent_error"
"""The fallback of an agent whose own code failed around the call (``record_agent_error``)."""
FALLBACK_REASONS = ("rejected_3", LLM_ERROR, DEADLINE, PIN_NOT_KEPT, LLM_DISABLED, AGENT_ERROR)
_REASON_OF_LAST_TRY = {
    REJECTED: "rejected_3",
    LLM_ERROR: LLM_ERROR,
    DEADLINE: DEADLINE,
    PIN_NOT_KEPT: PIN_NOT_KEPT,
}

TRY_FIELDS = (
    "call_id",
    "agent",
    "try",
    "timestamp_utc",
    "requested_model",
    "api",
    "reasoning_effort",
    "max_output_tokens",
    "deadline_s",
    "schema_name",
    "schema_sha256",
    "system_prompt_sha256",
    "user_prompt_sha256",
    "n_images",
    "usage",
    "duration_s",
    "llm_duration_s",
    "finish",
    "stripped_params",
    "omitted_params",
    "outcome",
    "error_class",
    "validation_errors",
    "code_commit",
    "harness_version",
    "live",
)
"""The fields of one line of ``llm_calls.jsonl`` (brief B-S2 section 6, plus
``deadline_s``, ``n_images``, ``llm_duration_s``, ``error_class`` and
``harness_version``). ``duration_s`` is the harness's wall time of the try;
``llm_duration_s`` is the model layer's own figure when an answer came back."""

ANSWER_FIELDS = ("call_id", "try", "answered_model", "response_id")
"""The fields of one line of ``llm_answers.jsonl`` (amendment 57, 57.5): the model name and
the response id that the API answered with, each null when no response object came back (a
deadline, an error before the response). A try that failed after a response came back (a
refusal, a cut answer, a failed status) keeps both."""

ANSWER_WRAPPED = ("_invoke_with_param_fallback", "_wait_for_background_response")
"""The two functions of the fork's ``sketch2sim.llm`` that receive the response object; the
first returns ``(response, stripped params)``, the second the polled final response."""

PIN_KEYS = ("model", "effort", "max_output_tokens", "deadline_s", "harness_version", "live")
"""The pin entry's fields that a later call of the same agent must repeat."""

CARD_AGENTS = ("basis", "a1", "reviewer", "builder")
"""The agents that may get handbook cards, by the switch's names, in the profile's order
(``briefs/HANDBOOK_RAG_2026-12-04.md``, sections 1, 4 and 8, item 4; amendment 119). A2, A3,
A4 and the reader get none. The harness calls A1 ``A1``; the switch calls it ``a1``."""

WIRED_CARD_AGENTS = ("basis", "a1", "reviewer")
"""The agents whose call site is in this build; each step's push adds its name (amendment
126; the readers' flags-1 and flags-2): the basis agent with step 1, A1 with step 2 and the
reviewer with step 3, in the order of ``CARD_AGENTS``; the builder comes with step 4
(B-S1). A command refuses ``--cards`` for an agent that this tuple does not hold, with exit
2 and nothing written; A-S1's search command reads it for ``--cards a1``."""

EMBEDDING_KEY = "embedding"
"""The top-level key of ``model_pin.json`` that holds the folder's embedding model
(``model``, ``fixed_at_utc``); written only when some agent is on (the page, section 3, item 8)."""

CARD_INPUT_KEYS = ("handbook_cards_sha256", "handbook_embedding_model")
"""The two keys that the ``inputs`` of a wired agent's output get when the agent is on (the
page, section 3, item 8): the card file's SHA-256 and the embedding model, None when no
embedding was used. K-S1's ``inputs_of`` names them so; :func:`card_inputs` reads them from the
retrieval's ``record`` (its keys ``card_file_sha256`` and ``embedding_model``)."""

_AGENT_NAME = re.compile(r"^[A-Za-z][A-Za-z0-9_-]{0,31}$")
_MAX_ECHO = 20000  # characters of a rejected answer quoted back to the model (amendment 22, 22.4, item 15)
_MAX_ERROR = 500  # characters of an error text kept in the log
_SECRET_SHAPES = (
    re.compile(r"sk-[A-Za-z0-9_\-\*\.]{4,}"),
    re.compile(r"(?i)bearer\s+[A-Za-z0-9_\-\.=]+"),
    re.compile(r"(?i)(api[_-]?key\s*[=:]\s*)\S+"),
)

_write_lock = threading.Lock()

_clock = time.monotonic
"""The clock of a call's wall budget (``run_agent``'s ``budget_s``); tests replace it."""

_sleep = time.sleep
"""The sleep of a wait before a try (``run_agent``'s ``connection_waits_s``); tests replace it."""

CONNECTION_ERROR_CLASS = "APIConnectionError"
"""The SDK's error for a transport failure that was not a timeout (amendment 140, 140.6, item 2;
the advising session's message of about 01:42 UTC on Sat 5 Dec): a class of
``WAIT_ERROR_CLASSES``."""
TIMEOUT_ERROR_CLASS = "APITimeoutError"
"""The SDK's request timeout of the transport, a subclass of ``CONNECTION_ERROR_CLASS`` with a
name of its own (for example a connect timeout after the SDK's own retries, while the network path
to the model's host is down): a class of ``WAIT_ERROR_CLASSES`` since FIX-AGENTS, task 1, of
Sunday 6 December (a search of record whose A3 got three such timeouts in a row; amendment 203)."""
WAIT_ERROR_CLASSES = (CONNECTION_ERROR_CLASS, TIMEOUT_ERROR_CLASS)
"""The recorded classes (``error_class``) of a try after which ``connection_waits_s`` waits. The
names are matched, as the record writes them; an error of the model layer that only carries such
an error as its cause (``LLMError``) is not one of them, and the harness's own deadline per try
(the outcome ``deadline``) is no error class at all."""
LINE_EXTRA_FIELDS = ("wait_before_s", "error_cause")
"""Keys that a line of ``llm_calls.jsonl`` holds after ``TRY_FIELDS``, each only where it applies:
``wait_before_s`` on a try made after a wait of ``connection_waits_s``, ``error_cause`` on a try
that ended ``llm_error``. A line without them is what it was before the waits."""
CONNECTION_WAITS_S: Mapping[str, tuple[float, ...]] = {
    "A1": (120.0, 240.0),
    "A2": (120.0, 240.0),
    "A3": (120.0, 240.0),
}
"""Each agent's waits after a connection error or a request timeout (``WAIT_ERROR_CLASSES``), keyed
by the agent's name as the harness takes it (Haochen's approval of about 02:07 UTC on Sat 5 Dec;
amendment 146): A1, A2 and A3 wait 120 s before the first try after such an error and 240 s
before the second. An agent without an entry
(A4, the basis agent, the reviewer, the builder, the reader) never waits. ``run_agent`` takes its
schedule from here when the caller gives none."""
_URL_QUERY = re.compile(r"(?i)\b((?:https?|wss?)://[^\s?#'\"<>]+)\?[^\s'\"<>]*")
_SENSITIVE_HEADER = re.compile(
    r"(?i)\b(proxy-authorization|authorization|set-cookie|cookie|x-api-key|api-key|openai-organization|openai-project)"
    r"(['\"]?\s*[:=]\s*['\"]?)[^'\",;}\r\n]+"
)


class LiveCallRefused(RuntimeError):
    """A model call was asked for under pytest without an injected fake."""


class PinMismatch(RuntimeError):
    """A call does not keep the folder's pin, or names another model than the
    fork's configuration."""


class HarnessError(ValueError):
    """A call the harness refuses before any try: a bad agent name, a schema that the
    strict mode cannot take, an image for an agent that may not send one."""


@dataclass(frozen=True)
class PinEntry:
    """What an agent's calls are pinned to: effort, output cap and deadline per try.

    The model is not part of it: it is the fork's configuration's (``configured_model``)."""

    effort: str
    max_output_tokens: int
    deadline_s: float


AGENT_PIN: Mapping[str, PinEntry] = {
    # DEFAULT values, proposed in progress/B-S2.md before L0 and fixed at L0
    # (amendment 6, B-S2 item 4). A2 and A4 are short: HYSYS is held while they think.
    "A1": PinEntry(effort="high", max_output_tokens=32000, deadline_s=600.0),
    "A2": PinEntry(effort="medium", max_output_tokens=32000, deadline_s=300.0),
    "A3": PinEntry(effort="high", max_output_tokens=32000, deadline_s=600.0),
    "A4": PinEntry(effort="low", max_output_tokens=16000, deadline_s=120.0),  # decision 9
    "L0": PinEntry(effort="high", max_output_tokens=32000, deadline_s=600.0),
    # Proposed in progress/B-S2.md (STRUCTURE.md section 12, point 5); the advising
    # session confirms. The basis agent runs before HYSYS starts; the builder thinks
    # while HYSYS stays open, once per round; the reviewer writes short remarks.
    "basis": PinEntry(effort="high", max_output_tokens=32000, deadline_s=600.0),
    "builder": PinEntry(effort="medium", max_output_tokens=32000, deadline_s=300.0),
    "reviewer": PinEntry(effort="medium", max_output_tokens=16000, deadline_s=300.0),
}
"""One entry per agent (amendment 6, B-S2 item 3 (c)). An agent not listed takes
``DEFAULT_EFFORT``, ``DEFAULT_MAX_OUTPUT_TOKENS`` and ``DEFAULT_DEADLINE_S``."""


def pin_entry_for(agent: str) -> PinEntry:
    return AGENT_PIN.get(
        agent,
        PinEntry(
            effort=DEFAULT_EFFORT,
            max_output_tokens=DEFAULT_MAX_OUTPUT_TOKENS,
            deadline_s=DEFAULT_DEADLINE_S,
        ),
    )


def configured_model() -> str:
    """The one model id that the fork's configuration uses for its language-model roles
    (``config.model_table()`` without the embeddings). Several ids: ``PinMismatch``,
    because the pin would then be a choice nobody made."""
    table = {role: model for role, model in config.model_table().items() if role != "embeddings"}
    ids = sorted({model for model in table.values() if model})
    if len(ids) != 1:
        raise PinMismatch(
            "the fork's configuration does not name one model for its roles "
            f"({', '.join(f'{role}={model}' for role, model in sorted(table.items()))}); "
            "the pin needs one: ask Haochen"
        )
    return ids[0]


@dataclass(frozen=True)
class AgentContext:
    """Where an agent logs and how it may call the model.

    ``model``, ``effort``, ``max_output_tokens`` and ``deadline_s`` left at ``None`` take
    the fork's configuration's model and the agent's own ``AGENT_PIN`` entry, so one
    context serves every agent of a run. ``call`` is a fake ``llm.complete`` for tests.
    ``book`` is ``"open"`` only in an open-book run (``STRUCTURE.md`` section 9): then,
    and only then, the ``builder`` may send the drawing as an image.

    ``cards`` names the agents whose handbook cards are on (a frozenset of names of
    ``CARD_AGENTS``; empty by default: no agent), and ``handbook`` is the retrieval callable
    ``retrieve(ctx, agent, queries)``, or None for the tool of ``agents.handbook``
    (``briefs/HANDBOOK_RAG_2026-12-04.md``, section 3, item 11). The search sets ``cards``
    with ``dataclasses.replace`` on the context it builds."""

    log_dir: Path
    live: bool = False
    model: str | None = None
    effort: str | None = None
    max_output_tokens: int | None = None
    deadline_s: float | None = None
    call: Callable[..., llm.LLMResult] | None = None
    book: str | None = None
    cards: frozenset[str] = frozenset()
    handbook: Callable[..., Any] | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.cards, frozenset) or not all(isinstance(name, str) for name in self.cards):
            raise HarnessError(f"cards must be a frozenset of agent names, not {self.cards!r}")
        unknown = sorted(self.cards - frozenset(CARD_AGENTS))
        if unknown:
            raise HarnessError(f"cards names no wired agent: {unknown}; the switch takes {list(CARD_AGENTS)}")
        if self.handbook is not None and not callable(self.handbook):
            raise HarnessError(f"handbook must be a callable or None, not {type(self.handbook).__name__}")

    def settings_for(self, agent: str, *, live: bool) -> dict[str, Any]:
        """The model, effort, output cap and deadline of one agent's call."""
        entry = pin_entry_for(agent)
        if live:
            model = configured_model()
            if self.model is not None and self.model != model:
                raise PinMismatch(
                    f"{agent}: a live call names the model {self.model!r}; the fork's "
                    f"configuration uses {model!r}, and no stream names another model"
                )
        elif self.model is not None:
            model = self.model
        else:
            try:
                model = configured_model()
            except PinMismatch:
                model = config.DEFAULT_REASONING_CODE_MODEL
        return {
            "model": model,
            "effort": self.effort if self.effort is not None else entry.effort,
            "max_output_tokens": int(
                self.max_output_tokens
                if self.max_output_tokens is not None
                else entry.max_output_tokens
            ),
            "deadline_s": float(
                self.deadline_s if self.deadline_s is not None else entry.deadline_s
            ),
        }


@dataclass(frozen=True)
class AgentOutcome:
    agent: str  # "A1" | "A2" | "A3" | "A4" | ...
    call_id: str
    value: Any
    source: str  # "llm" | "fallback"
    fallback_reason: str | None
    tries: int
    errors: tuple[tuple[str, ...], ...]


# -- schemas -------------------------------------------------------------------------

_STRICT_KEYWORDS = frozenset(
    {"type", "properties", "required", "additionalProperties", "items", "enum", "description", "anyOf"}
)
_JSON_TYPES = frozenset({"object", "array", "string", "number", "integer", "boolean", "null"})


def strict_schema_problems(schema: Mapping[str, Any], path: str = "$") -> list[str]:
    """What keeps ``schema`` from the strict mode that ``llm.py`` asks for: the root is an
    object; every object lists all its properties in ``required`` and sets
    ``additionalProperties: false``; every array has ``items``; only the keywords
    ``_STRICT_KEYWORDS`` are used (a conservative subset of what the strict mode takes).
    A nullable field is typed ``["number", "null"]``."""
    problems: list[str] = []
    if not isinstance(schema, Mapping):
        return [f"{path}: a schema must be a JSON object"]
    if path == "$" and schema.get("type") != "object":
        problems.append("$: the root schema must have type 'object'")
    unknown = sorted(set(schema) - _STRICT_KEYWORDS)
    if unknown:
        problems.append(f"{path}: keywords outside the strict subset: {', '.join(unknown)}")
    types = schema.get("type")
    type_list = [types] if isinstance(types, str) else list(types or [])
    for name in type_list:
        if name not in _JSON_TYPES:
            problems.append(f"{path}: unknown type {name!r}")
    if not type_list and "enum" not in schema and "anyOf" not in schema:
        problems.append(f"{path}: needs a type, an enum or anyOf")
    if "enum" in schema and (not isinstance(schema["enum"], list) or not schema["enum"]):
        problems.append(f"{path}: enum must be a non-empty list")
    if "object" in type_list:
        properties = schema.get("properties")
        if not isinstance(properties, Mapping):
            problems.append(f"{path}: an object needs 'properties'")
            properties = {}
        required = schema.get("required")
        if not isinstance(required, list):
            problems.append(f"{path}: an object needs 'required' listing every property")
        else:
            missing = sorted(set(properties) - set(required))
            extra = sorted(set(required) - set(properties))
            if missing:
                problems.append(f"{path}: not in 'required': {', '.join(missing)}")
            if extra:
                problems.append(f"{path}: 'required' names no property: {', '.join(extra)}")
        if schema.get("additionalProperties") is not False:
            problems.append(f"{path}: an object needs 'additionalProperties': false")
        for key, sub in properties.items():
            problems.extend(strict_schema_problems(sub, f"{path}.{key}"))
    if "array" in type_list:
        if "items" not in schema:
            problems.append(f"{path}: an array needs 'items'")
        else:
            problems.extend(strict_schema_problems(schema["items"], f"{path}[]"))
    if "anyOf" in schema:
        branches = schema["anyOf"]
        if not isinstance(branches, list) or not branches:
            problems.append(f"{path}: anyOf must be a non-empty list")
        else:
            for index, sub in enumerate(branches):
                problems.extend(strict_schema_problems(sub, f"{path}|{index}"))
    return problems


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _type_ok(value: Any, name: str) -> bool:
    if name == "object":
        return isinstance(value, dict)
    if name == "array":
        return isinstance(value, list)
    if name == "string":
        return isinstance(value, str)
    if name == "number":
        return _is_number(value)
    if name == "integer":
        return _is_number(value) and float(value).is_integer()
    if name == "boolean":
        return isinstance(value, bool)
    if name == "null":
        return value is None
    return False


def _same_json(a: Any, b: Any) -> bool:
    if isinstance(a, bool) or isinstance(b, bool):
        return isinstance(a, bool) and isinstance(b, bool) and a == b
    return a == b


def schema_problems(value: Any, schema: Mapping[str, Any], path: str = "$") -> list[str]:
    """Where ``value`` departs from ``schema`` (the subset of ``strict_schema_problems``).

    The strict mode should make these impossible, but ``llm.py`` may downgrade a schema
    (it would then be a ``pin_not_kept`` try) and a fake model obeys nothing, so the
    check in code never relies on the schema alone."""
    if "anyOf" in schema:
        for sub in schema["anyOf"]:
            if not schema_problems(value, sub, path):
                break
        else:
            return [f"{path}: matches none of the allowed forms"]
    if "enum" in schema and not any(_same_json(value, option) for option in schema["enum"]):
        return [f"{path}: {value!r} is not one of {schema['enum']!r}"]
    types = schema.get("type")
    if types is None:
        return []
    type_list = [types] if isinstance(types, str) else list(types)
    if not any(_type_ok(value, name) for name in type_list):
        return [f"{path}: expected {' or '.join(type_list)}, got {type(value).__name__}"]
    problems: list[str] = []
    if isinstance(value, dict) and "object" in type_list:
        properties = schema.get("properties") or {}
        for key in schema.get("required") or []:
            if key not in value:
                problems.append(f"{path}: missing key {key!r}")
        if schema.get("additionalProperties") is False:
            for key in value:
                if key not in properties:
                    problems.append(f"{path}: key {key!r} is not in the schema")
        for key, sub in properties.items():
            if key in value:
                problems.extend(schema_problems(value[key], sub, f"{path}.{key}"))
    if isinstance(value, list) and "array" in type_list and "items" in schema:
        for index, item in enumerate(value):
            problems.extend(schema_problems(item, schema["items"], f"{path}[{index}]"))
    return problems[:20]


# -- small helpers -------------------------------------------------------------------


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def new_call_id() -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    return f"{stamp}-{secrets.token_hex(3)}"


def redact(text: str) -> str:
    """Cut an error text short and remove anything shaped like a key or a token."""
    text = str(text)
    for shape in _SECRET_SHAPES:
        text = shape.sub(lambda m: (m.group(1) if m.groups() else "") + "<redacted>", text)
    return text[:_MAX_ERROR]


@functools.lru_cache(maxsize=1)
def code_commit() -> str:
    """The commit of the code that runs (``git rev-parse HEAD`` in the repository that
    holds this file), or ``unknown``."""
    root = Path(__file__).resolve().parents[3]
    try:
        done = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            timeout=20,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return "unknown"
    commit = done.stdout.strip()
    return commit if done.returncode == 0 and re.fullmatch(r"[0-9a-f]{40}", commit) else "unknown"


def to_jsonable(value: Any) -> Any:
    """A JSON-safe copy of ``value`` (dataclasses, mappings, sequences, paths)."""
    if value is None or isinstance(value, (bool, int, str)):
        return value
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    if is_dataclass(value) and not isinstance(value, type):
        return {f.name: to_jsonable(getattr(value, f.name)) for f in fields(value)}
    if isinstance(value, Mapping):
        return {str(key): to_jsonable(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [to_jsonable(item) for item in value]
    if isinstance(value, (set, frozenset)):
        return sorted((to_jsonable(item) for item in value), key=repr)
    if isinstance(value, Path):
        return str(value)
    item = getattr(value, "item", None)
    if callable(item):
        try:
            return to_jsonable(item())
        except Exception:  # not a numpy scalar after all
            pass
    return repr(value)


def _write_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(f".{path.name}.{secrets.token_hex(4)}.tmp")
    temp.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(temp, path)


def _append_line(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(payload, ensure_ascii=False) + "\n")


# -- the pin -------------------------------------------------------------------------


def read_pin(log_dir: Path) -> dict[str, Any]:
    path = Path(log_dir) / PIN_FILE
    if not path.is_file():
        return {"format": PIN_FORMAT, "agents": {}}
    pin = json.loads(path.read_text(encoding="utf-8"))
    if pin.get("format") != PIN_FORMAT or not isinstance(pin.get("agents"), dict):
        raise PinMismatch(f"{path}: not a pin file of format {PIN_FORMAT}")
    return pin


def _keep_pin(log_dir: Path, agent: str, entry: Mapping[str, Any]) -> None:
    """Write the agent's entry at its first call; refuse a call that differs from it."""
    with _write_lock:
        pin = read_pin(log_dir)
        old = pin["agents"].get(agent)
        if old is None:
            pin["agents"][agent] = dict(entry)
            _write_json(Path(log_dir) / PIN_FILE, pin)
            return
        differ = [key for key in PIN_KEYS if old.get(key) != entry.get(key)]
        if differ:
            shown = ", ".join(f"{key}: pinned {old.get(key)!r}, asked {entry.get(key)!r}" for key in differ)
            raise PinMismatch(f"{agent}: the call does not keep the folder's pin ({shown})")


def keep_embedding_pin(log_dir: Path, model: str) -> dict[str, Any]:
    """The folder's embedding model (``briefs/HANDBOOK_RAG_2026-12-04.md``, section 3, item 8).

    At the folder's first retrieval, ``model`` (as the tool resolved it for the call) is written
    into ``model_pin.json`` as the top-level key ``EMBEDDING_KEY``, ``{"model", "fixed_at_utc"}``,
    under the write lock and beside the agents' entries, never under ``agents``. A later
    retrieval with the same model gets the kept entry back; one with another model is refused
    with ``PinMismatch``, before any embedding call (the tool then ends ``exact_only``). The
    tool calls it only when some agent is on, so a run without cards has no such key."""
    if not isinstance(model, str) or not model.strip():
        raise HarnessError(f"the embedding model must be a non-empty string, not {model!r}")
    with _write_lock:
        pin = read_pin(log_dir)
        old = pin.get(EMBEDDING_KEY)
        if old is None:
            entry = {"model": model, "fixed_at_utc": _utc_now()}
            pin[EMBEDDING_KEY] = entry
            _write_json(Path(log_dir) / PIN_FILE, pin)
            return dict(entry)
        if not isinstance(old, dict) or old.get("model") != model:
            pinned = old.get("model") if isinstance(old, dict) else old
            raise PinMismatch(
                f"embedding: the retrieval does not keep the folder's pin (model: pinned {pinned!r}, asked {model!r})"
            )
        return dict(old)


# -- the handbook hook (briefs/HANDBOOK_RAG_2026-12-04.md, section 3, item 11) -------------


def card_switch(text: str, accepted: Sequence[str]) -> frozenset[str]:
    """The value of a command's ``--cards`` (``briefs/HANDBOOK_RAG_2026-12-04.md``, section 4,
    item 1): a comma-separated list of the agents whose cards are on, each one of ``accepted``
    (the command's own agents, names of ``CARD_AGENTS``), each once, none empty. Anything else
    is an ``argparse.ArgumentTypeError``, so the command's parser refuses it. The flag left out
    means no agent; a command gives ``frozenset()`` as its default."""
    if not set(accepted) <= set(CARD_AGENTS):
        raise HarnessError(f"accepted names no wired agent: {sorted(set(accepted) - set(CARD_AGENTS))}")
    names = [part.strip() for part in str(text).split(",")]
    if any(not name for name in names):
        raise argparse.ArgumentTypeError(f"{text!r} holds an empty name; give a comma-separated list of {list(accepted)}")
    unknown = [name for name in names if name not in accepted]
    if unknown:
        raise argparse.ArgumentTypeError(f"this command takes only {list(accepted)}, not {unknown}")
    if len(set(names)) != len(names):
        raise argparse.ArgumentTypeError(f"{text!r} names an agent twice")
    return frozenset(names)


def _switch(ctx: Any) -> frozenset[str] | tuple[()]:
    """The agents that the switch names: none for a context without the field (None, or a
    stand-in namespace; amendment 123, 123.3, item (b))."""
    return getattr(ctx, "cards", None) or ()


def cards_on(ctx: Any, agent: str) -> bool:
    """Whether the switch names ``agent`` (one of ``CARD_AGENTS``); off for a context without
    the field. A name that is no wired agent is refused."""
    if agent not in CARD_AGENTS:
        raise HarnessError(f"{agent!r} is no wired agent of the handbook; the switch takes {list(CARD_AGENTS)}")
    return agent in _switch(ctx)


EXACT_ONLY = "exact_only"
"""The ``mode`` of a retrieval whose stage 2 did not run, and of a failed one (K-S1's name)."""


@dataclass(frozen=True)
class FailedRetrieval:
    """A failed retrieval (the page, section 3, item 11, as amended at 123): the attributes of a
    retrieval with no card, so that the call runs with no card block and no field ``cards``. Its
    ``record``, the call record's ``retrievals``, has the keys of a retrieval's record, the mode
    ``exact_only`` and the error's class (``error_class``, as :func:`record_agent_error` names
    it), never its text. Its ``seqs`` are those of a retrieval that had returned before the
    exception at the call site, so that the tool's log lines and the call's record can be tied
    (the readers' e_a1cards-3, amendment 128), and none otherwise. A retrieval never fails a run
    (the page, section 3, item 5)."""

    error_class: str
    by_query: tuple[tuple[str, ...], ...]
    cards: tuple[Mapping[str, Any], ...] = ()
    ids: tuple[str, ...] = ()
    block: str = ""
    mode: str = EXACT_ONLY
    seqs: tuple[int, ...] = ()

    @property
    def record(self) -> dict[str, Any]:
        return {
            "seqs": list(self.seqs),
            "ids": [],
            "mode": self.mode,
            "card_file_sha256": None,
            "embedding_model": None,
            "error_class": self.error_class,
        }


def _returned_seqs(returned: Any) -> tuple[int, ...]:
    """The ``seqs`` of a retrieval that had returned, or () when there was none or when they are
    not a list or tuple of ints. It never raises: it runs in a call site's except branch."""
    if returned is None:
        return ()
    try:
        seqs = returned.seqs
        if isinstance(seqs, (list, tuple)) and all(type(seq) is int for seq in seqs):
            return tuple(seqs)
    except Exception:  # noqa: BLE001 - a retrieval of another shape keeps no seqs
        pass
    return ()


def failed_retrieval(error: BaseException | str, n_queries: int, returned: Any = None) -> FailedRetrieval:
    """The shape of a failed retrieval for a call of ``n_queries`` queries (amendment 123, 123.3,
    item (a)): it lives here, not in the tool, because the import of the tool may be the very
    thing that failed. ``error`` is the exception, or its class's name. ``returned`` is the
    retrieval that had returned before the exception at the call site, if any: the failed record
    keeps its ``seqs`` (the readers' e_a1cards-3, amendment 128)."""
    name = error if isinstance(error, str) else type(error).__name__
    return FailedRetrieval(name, tuple(() for _ in range(max(0, int(n_queries)))), seqs=_returned_seqs(returned))


def retrieve_cards(
    ctx: Any,
    agent: str,
    queries: Sequence[tuple[str | None, str | None, str | None]],
) -> Any | None:
    """The agent's retrieval when its cards are on, else None (and nothing is called).

    ``queries`` are tuples ``(unit_kind, hysys_type, decision)`` that the agent's code built
    from closed fields. The callable is the context's ``handbook`` (read as the switch is: None
    for a context without the field); when that is None the tool of ``agents.handbook`` is
    imported here, inside the function, so that no wired module imports it at module level. The
    returned ``Retrieval`` carries ``cards``, ``ids``, ``by_query``, ``block``, ``mode``,
    ``seqs`` and ``record`` (the mapping for ``run_agent``'s ``retrievals``).

    Once the agent is on, this function never raises (the page, section 3, item 11, as amended
    at 123): every exception of the lazy import and of the callable gives
    :func:`failed_retrieval` instead. A name that is no wired agent still raises. It checks no
    shape of what the callable returns: each wired call site wraps what follows in its own try."""
    if not cards_on(ctx, agent):
        return None
    queries = list(queries)
    try:
        retrieve = getattr(ctx, "handbook", None)
        if retrieve is None:
            from sketch2sim.optim.agents import handbook  # noqa: PLC0415 - imported only when on

            retrieve = handbook.retrieve
        return retrieve(ctx, agent, queries)
    except Exception as error:  # noqa: BLE001 - every exception of a retrieval (the page, section 3, item 11)
        return failed_retrieval(error, len(queries))


# What a wired agent does with a retrieval: its attributes only (the page, section 3, item 11),
# so that a stand-in of the tests drives an agent as the tool does. K-S1's module holds helpers of
# the same meaning (``ids_for``, ``cards_schema``, ``inputs_of``); B-S2's tests pin these against
# them wherever that module is in the tree.


def card_ids(retrieval: Any, indexes: Sequence[int] | None = None) -> tuple[str, ...]:
    """The ids shown for the queries ``indexes`` (every query when None), in query order, each
    once, from the retrieval's ``by_query``."""
    by_query = retrieval.by_query
    picked = range(len(by_query)) if indexes is None else indexes
    return tuple(dict.fromkeys(card_id for index in picked for card_id in by_query[index]))


def cards_field(ids: Sequence[str]) -> dict[str, Any] | None:
    """The strict schema fragment of an answer's field ``cards``: an array whose items are an
    enum of ``ids``, each once. None when ``ids`` is empty: the field is then left out (an enum
    is never empty), so a schema with no card shown is the off schema. An id that is not a text
    raises TypeError, inside the call site's try, so that the call runs as for a failed retrieval
    and the provider never sees a schema that it would refuse on every try (the readers'
    e_a1cards-2)."""
    if not ids:
        return None
    if not all(isinstance(card_id, str) for card_id in ids):
        raise TypeError("card ids must be texts")
    return {"type": "array", "items": {"type": "string", "enum": list(dict.fromkeys(ids))}}


def named_cards(given: Any, shown: Sequence[str]) -> list[str]:
    """The card ids that an answer names in a field ``cards``: those of ``shown``, each once, in
    the answer's order. Nothing is refused because of cards (the page, section 5): another value
    is left out, as the strict schema's enum already leaves it out of a live answer."""
    if not isinstance(given, list):
        return []
    allowed = set(shown)
    return list(dict.fromkeys(item for item in given if isinstance(item, str) and item in allowed))


def card_inputs(retrieval: Any) -> dict[str, Any]:
    """The keys :data:`CARD_INPUT_KEYS` for the ``inputs`` of an output whose agent is on: the
    card file's SHA-256 and the embedding model, from the retrieval's ``record``. Each is a text
    or None; any other value raises TypeError, inside the call site's try, so that the call runs
    as for a failed retrieval and nothing that JSON cannot write reaches the agent's output (the
    readers' e_a1cards-2)."""
    record = retrieval.record
    out = {
        CARD_INPUT_KEYS[0]: record.get("card_file_sha256"),
        CARD_INPUT_KEYS[1]: record.get("embedding_model"),
    }
    if not all(value is None or isinstance(value, str) for value in out.values()):
        raise TypeError("the card file's SHA-256 and the embedding model must be texts or None")
    return out


def with_card_lines(system_prompt: str, path: Path) -> str:
    """The system prompt of an agent whose cards are on: its instruction text, a blank line, then
    the card lines of its own file (the page, section 4, item 3). An agent that is off gets its
    instruction text alone, byte for byte as before."""
    return system_prompt.rstrip("\n") + "\n\n" + Path(path).read_text(encoding="utf-8")


def with_card_lines_where_read(system_prompt: str, path: Path) -> str:
    """The system prompt of an on call that ends as a failed retrieval: with the card lines where
    their file reads, else the instruction text alone. A build may hold a card instruction file
    out after an audit hit (the page, section 6, item 6), and a retrieval never fails a run: a
    file that is missing or cannot be read (``OSError``), or that is not UTF-8
    (``UnicodeDecodeError``, a ``ValueError``), gives the instruction text alone."""
    try:
        return with_card_lines(system_prompt, path)
    except (OSError, ValueError):
        return system_prompt


def wall_clock() -> float:
    """The clock of the calls' wall budgets, as :func:`run_agent` reads it: a call site that
    spends time before the call (a retrieval of handbook cards) takes it out of the budget that
    it passes, so that the fallback is still recorded before its command's cap."""
    return _clock()


# -- the answered model and the response id (amendment 57, 57.5) ----------------------

_ANSWER_RETURNS_PAIR = {"_invoke_with_param_fallback": True, "_wait_for_background_response": False}
_ANSWER_MARK = "_b_s2_answer_wrapper"
_answers = threading.local()
"""``slot``: the dict of the live try that runs in this thread, while its call runs."""
_answer_wrap_lock = threading.Lock()


def _note_answer(response: Any) -> None:
    """Read ``model`` and ``id`` of ``response`` into the open slot of this thread. A thread
    with no open slot is left alone; a field that cannot be read is not set."""
    slot = getattr(_answers, "slot", None)
    if slot is None:
        return
    for field, attribute in (("answered_model", "model"), ("response_id", "id")):
        try:
            value = getattr(response, attribute, None)
        except Exception:  # a property that raises: this field stays null
            continue
        if isinstance(value, str) and value:
            slot[field] = value


def _answer_wrapper(function: Callable[..., Any], returns_pair: bool) -> Callable[..., Any]:
    """A pass-through wrapper of one function of the model layer: it returns what ``function``
    returned and raises what it raised, untouched; a capture that fails changes nothing."""

    @functools.wraps(function)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        returned = function(*args, **kwargs)
        try:
            _note_answer(returned[0] if returns_pair else returned)
        except Exception:  # the capture never changes the call (57.5, item 4 (a))
            pass
        return returned

    setattr(wrapper, _ANSWER_MARK, True)
    return wrapper


def _ensure_answer_wrappers() -> None:
    """Put the wrappers on the model layer where they are not in place: at the first live try
    of a process and at each live try after it, because another wrapper (L0's
    ``live_check.AnsweredModel``) puts back what it found. Never at import."""
    with _answer_wrap_lock:
        for name in ANSWER_WRAPPED:
            found = getattr(llm, name, None)
            if callable(found) and not getattr(found, _ANSWER_MARK, False):
                setattr(llm, name, _answer_wrapper(found, _ANSWER_RETURNS_PAIR[name]))


def answer_wrappers_in_place() -> bool:
    """Whether both wrappers of the answered model are on the model layer now."""
    return all(getattr(getattr(llm, name, None), _ANSWER_MARK, False) for name in ANSWER_WRAPPED)


def _write_answer(log_dir: Path, call_id: str, attempt: int, slot: Mapping[str, Any]) -> None:
    """The line of ``ANSWERS_FILE`` for one live try. A write that fails is named on stderr
    and changes nothing else of the call (57.5, item 4 (a))."""
    try:
        seen = dict(slot)
        line = {
            "call_id": call_id,
            "try": attempt,
            "answered_model": seen.get("answered_model"),
            "response_id": seen.get("response_id"),
        }
        _append_line(log_dir / ANSWERS_FILE, line)
    except Exception as error:
        try:
            print(f"[optim harness] {ANSWERS_FILE} not written: {type(error).__name__}", file=sys.stderr)
        except Exception:
            pass


# -- the call ------------------------------------------------------------------------


def _invoke(fn: Callable[[], llm.LLMResult], deadline_s: float) -> tuple[str, Any]:
    """Run ``fn`` in a daemon thread; ("ok", result), ("error", exception) or
    ("deadline", None). A thread past its deadline is left to end on its own."""
    box: dict[str, Any] = {}
    done = threading.Event()

    def target() -> None:
        try:
            box["result"] = fn()
        except BaseException as error:  # every exception of a model call is a failed try
            box["error"] = error
        finally:
            done.set()

    worker = threading.Thread(target=target, name="optim-agent-call", daemon=True)
    worker.start()
    if not done.wait(max(0.0, float(deadline_s))):
        return "deadline", None
    if "error" in box:
        return "error", box["error"]
    return "ok", box.get("result")


def _connection_waits(value: Any) -> tuple[float, ...]:
    """``connection_waits_s`` as a tuple of seconds, each finite and at least 0; refused otherwise."""
    if isinstance(value, (str, bytes)) or not isinstance(value, Sequence):
        raise HarnessError(f"connection_waits_s must be a sequence of seconds, not {value!r}")
    waits = []
    for wait in value:
        if isinstance(wait, bool) or not isinstance(wait, (int, float)) or not math.isfinite(wait) or wait < 0:
            raise HarnessError(f"connection_waits_s holds finite seconds of at least 0, not {wait!r}")
        waits.append(float(wait))
    return tuple(waits)


def _cause_text(cause: BaseException) -> str:
    """The text of an error's cause for a log line: no query of a URL, no value of a header that
    carries a key or an identity, and nothing shaped like a key (``redact``)."""
    text = _URL_QUERY.sub(lambda m: f"{m.group(1)}?<redacted>", str(cause))
    text = _SENSITIVE_HEADER.sub(lambda m: f"{m.group(1)}{m.group(2)}<redacted>", text)
    return redact(text)


def _error_cause(error: BaseException) -> dict[str, str] | None:
    """The cause of a try's error (``__cause__``, else the context that Python kept), as its class
    and its redacted text; None for an error that has none. For the SDK's ``APIConnectionError``
    the cause is the httpx exception, whose text is the transport's own (for example a failed
    name lookup)."""
    cause = error.__cause__
    if cause is None and not error.__suppress_context__:
        cause = error.__context__
    if cause is None:
        return None
    return {"class": type(cause).__name__, "text": _cause_text(cause)}


def _line(entry: Mapping[str, Any]) -> dict[str, Any]:
    """A try's line of ``llm_calls.jsonl``: ``TRY_FIELDS``, then each of ``LINE_EXTRA_FIELDS`` that the try has."""
    line = {key: entry[key] for key in TRY_FIELDS}
    line.update({key: entry[key] for key in LINE_EXTRA_FIELDS if key in entry})
    return line


def _feedback(attempt: int, outcome: str, problems: Sequence[str], answer_text: str | None, deadline_s: float) -> str:
    lines = ["", "", f"--- Your previous answer (try {attempt} of {MAX_TRIES}) was not accepted. ---"]
    if outcome == DEADLINE:
        lines.append(f"No answer arrived within {deadline_s:g} s. Answer directly and briefly.")
    elif outcome == LLM_ERROR:
        lines.append(f"The call failed before an answer arrived ({'; '.join(problems)}).")
    elif outcome == PIN_NOT_KEPT:
        lines.append("The call did not keep the pinned settings; answer again in the same form.")
    else:
        lines.append("The checks in code found these problems:")
        lines.extend(f"- {problem}" for problem in problems)
        if answer_text:
            lines.append("Your previous answer was:")
            lines.append(answer_text[:_MAX_ECHO])
    lines.append("Answer again with one JSON object that follows the schema and fixes every problem above.")
    return "\n".join(lines)


def _mode(ctx: AgentContext) -> str:
    if ctx.call is not None:
        return "fake"
    if "PYTEST_CURRENT_TEST" in os.environ:
        raise LiveCallRefused(
            "a model call under pytest without an injected fake (AgentContext.call): "
            "tests never call the model"
        )
    if ctx.live and os.environ.get(LIVE_ENV, "").strip() == "1":
        return "live"
    return "disabled"


def run_agent(
    *,
    agent: str,
    ctx: AgentContext,
    system_prompt: str,
    user_prompt: str,
    schema: dict,
    schema_name: str,
    validate: Callable[[Any], tuple[Any | None, list[str]]],
    fallback: Callable[[str], Any],
    images_b64: tuple[str, ...] = (),
    budget_s: float | None = None,
    retrievals: Mapping[str, Any] | None = None,
    connection_waits_s: Sequence[float] | None = None,
) -> AgentOutcome:
    """One agent call: up to ``MAX_TRIES`` tries, then the labelled fallback.

    ``validate(parsed)`` gets the parsed JSON object (already checked against the
    schema's structure) and returns ``(value, problems)``; no problems means accepted.
    ``fallback(reason)`` returns the labelled default.

    ``budget_s`` (optional) is the call's wall budget for its tries: a try after the first
    starts only when the time used so far plus the try's deadline fits inside it. When it
    does not, the call ends at once in its labelled fallback with the reason ``deadline``,
    and its record is written (with ``budget``). A command whose process has a cap of its
    own passes a budget below that cap, so that the fallback is recorded before the cap
    ends the process. Without it, the tries run as before.

    ``retrievals`` (optional) is the handbook retrieval's ``record`` (its ``seq`` values and the
    card ids shown), passed only when the switch names the agent
    (``briefs/HANDBOOK_RAG_2026-12-04.md``, section 3, item 7): the call record then gets the
    keys ``cards`` (the switch, in ``CARD_AGENTS``'s order) and ``retrievals`` beside ``book``.
    Without it the record is what it was before the hook; the record's format name is the same.

    ``connection_waits_s`` (optional) is the call's schedule of waits after a connection error or
    a request timeout of the transport (amendment 140, 140.6, item 2; amendment 146; FIX-AGENTS,
    task 1). Left out or None, it is the agent's entry of ``CONNECTION_WAITS_S`` (no wait for an
    agent without one); an empty sequence means no wait, which is the behaviour before the waits.
    Only before a try that follows a try that ended ``llm_error`` with a class of
    ``WAIT_ERROR_CLASSES``, the harness waits the schedule's next
    number of seconds (past its end, its last again), and that try sends the message of the try
    before it, with no feedback block, since the model never saw that try. The wait is no part of
    the try's ``duration_s``; it is written in that try's line as ``wait_before_s`` and counted in
    the check against ``budget_s``: a try whose wait and deadline do not fit is not started (no
    wait is made) and the call ends in its fallback with the reason ``deadline``. Every other
    outcome takes the path it took before. With or without a schedule, a try's line that ends
    ``llm_error`` holds ``error_cause``: the error's cause as its class and its redacted text (no
    key, no header value and no query of a URL), or None."""
    on = _card_switch(agent, ctx, retrievals)
    if budget_s is not None and (
        isinstance(budget_s, bool) or not isinstance(budget_s, (int, float)) or not budget_s > 0
    ):
        raise HarnessError(f"budget_s must be a positive number of seconds or None, not {budget_s!r}")
    if not isinstance(agent, str) or not _AGENT_NAME.match(agent):
        raise HarnessError(f"agent name {agent!r}: letters, digits, '_' and '-', at most 32")
    waits = _connection_waits(CONNECTION_WAITS_S.get(agent, ()) if connection_waits_s is None else connection_waits_s)
    schema_issues = strict_schema_problems(schema)
    if schema_issues:
        raise HarnessError(f"{agent}: the schema is not strict: {'; '.join(schema_issues)}")
    if ctx.book is not None and ctx.book not in BOOKS:
        raise HarnessError(f"book must be one of {list(BOOKS)} or None, not {ctx.book!r}")
    images = tuple(images_b64 or ())
    open_book = ctx.book == "open" and agent in OPEN_BOOK_IMAGE_AGENTS
    if images and agent not in IMAGE_AGENTS and not open_book:
        raise HarnessError(
            f"{agent}: an agent that proposes values, variables or bounds gets no image "
            "(RULES.md rule 16); only the reader call may send one, and the builder in an "
            "open-book run (book = open; RULES.md rule 23)"
        )
    mode = _mode(ctx)
    live = mode == "live"
    log_dir = Path(ctx.log_dir)
    call_id = new_call_id()
    started = _utc_now()
    commit = code_commit()
    schema_sha = _sha256(_canonical(schema))
    system_sha = _sha256(system_prompt or "")
    inputs_sha = _sha256(_canonical({"system": system_prompt, "user": user_prompt, "schema": schema}))

    if mode == "disabled":
        value = fallback(LLM_DISABLED)
        record = _record(
            agent=agent, call_id=call_id, started=started, commit=commit, mode=mode,
            settings=None, schema=schema, schema_name=schema_name, schema_sha=schema_sha,
            inputs_sha=inputs_sha, system_prompt=system_prompt, user_prompt=user_prompt,
            n_images=len(images), source="fallback", reason=LLM_DISABLED, tries=[],
            value=value, answer=None, book=ctx.book, cards=on,
        )
        _write_json(log_dir / f"{agent}_{call_id}.json", record)
        return AgentOutcome(agent, call_id, value, "fallback", LLM_DISABLED, 0, ())

    settings = ctx.settings_for(agent, live=live)
    pin_entry = {
        **settings,
        "harness_version": HARNESS_VERSION,
        "live": live,
        "api": config.OPENAI_API_MODE if live else "fake",
        "client_timeout_s": float(config.LLM_TIMEOUT),
        "background": bool(config.LLM_BACKGROUND) if live else False,
        "fixed_at_utc": started,
        "first_call_id": call_id,
        "code_commit": commit,
    }
    _keep_pin(log_dir, agent, pin_entry)
    caller = ctx.call if ctx.call is not None else llm.complete

    tries: list[dict[str, Any]] = []
    accepted_value: Any = None
    accepted_answer: Any = None
    prompt = user_prompt
    budget_start = _clock()
    budget_stop = False
    after_connection_error = False  # the try before ended with a WAIT_ERROR_CLASSES class, and a schedule is set
    waits_made = 0
    for attempt in range(1, MAX_TRIES + 1):
        wait = waits[min(waits_made, len(waits) - 1)] if after_connection_error else None
        if (
            attempt > 1
            and budget_s is not None
            and _clock() - budget_start + (wait or 0.0) + settings["deadline_s"] > budget_s
        ):
            budget_stop = True  # this try (with its wait) could not end inside the call's budget
            break
        if wait is not None:
            if wait > 0:
                _sleep(wait)
            waits_made += 1
        answer_slot: dict[str, Any] | None = {} if live else None  # each try opens its slot empty
        if live:
            _ensure_answer_wrappers()
        stamp = _utc_now()
        clock = time.monotonic()

        def call_once(prompt_text: str = prompt, slot: dict[str, Any] | None = answer_slot) -> llm.LLMResult:
            _answers.slot = slot  # the try's own thread (``_invoke``): its slot, open while the call runs
            try:
                return caller(
                    settings["model"],
                    system_prompt,
                    prompt_text,
                    images_b64=images,
                    json_schema=schema,
                    schema_name=schema_name,
                    max_output_tokens=settings["max_output_tokens"],
                    reasoning_effort=settings["effort"],
                    log_label=f"optim_{agent}",
                )
            finally:
                _answers.slot = None

        kind, payload = _invoke(call_once, settings["deadline_s"])
        duration = round(time.monotonic() - clock, 3)
        result: llm.LLMResult | None = payload if kind == "ok" and isinstance(payload, llm.LLMResult) else None
        answer_text: str | None = None
        error_class: str | None = None
        error_cause: dict[str, str] | None = None
        problems: list[str] = []
        if kind == "deadline":
            outcome = DEADLINE
            problems = [f"no answer within {settings['deadline_s']:g} s"]
        elif kind == "error":
            outcome = LLM_ERROR
            error_class = type(payload).__name__
            error_cause = _error_cause(payload)
            problems = [f"{error_class}: {redact(payload)}"]
        elif result is None:  # a value that is not an LLMResult (None among them): a try with no answer
            outcome = LLM_ERROR
            error_class = type(payload).__name__
            problems = [f"the model layer returned {error_class}, not an LLMResult"]
        else:
            answer_text = result.text
            if result.stripped_params:
                outcome = PIN_NOT_KEPT
                problems = [f"stripped by the model layer: {', '.join(map(str, result.stripped_params))}"]
            else:
                outcome, problems, accepted_value, accepted_answer = _check(result.text, schema, validate)
        tries.append(
            {
                "call_id": call_id,
                "agent": agent,
                "try": attempt,
                "timestamp_utc": stamp,
                "requested_model": settings["model"],
                "api": (result.api if result is not None else pin_entry["api"]),
                "reasoning_effort": settings["effort"],
                "max_output_tokens": settings["max_output_tokens"],
                "deadline_s": settings["deadline_s"],
                "schema_name": schema_name,
                "schema_sha256": schema_sha,
                "system_prompt_sha256": system_sha,
                "user_prompt_sha256": _sha256(prompt),
                "n_images": len(images),
                "usage": to_jsonable(result.usage) if result is not None else {},
                "duration_s": duration,
                "llm_duration_s": result.duration_s if result is not None else None,
                "finish": result.finish if result is not None else None,
                "stripped_params": list(result.stripped_params) if result is not None else [],
                "omitted_params": list(result.omitted_params) if result is not None else [],
                "outcome": outcome,
                "error_class": error_class,
                "validation_errors": list(problems),
                "code_commit": commit,
                "harness_version": HARNESS_VERSION,
                "live": live,
                # transcript only (kept in the record, not in the log line)
                "_user_prompt": prompt,
                "_answer_text": answer_text,
            }
        )
        if wait is not None:
            tries[-1]["wait_before_s"] = wait
        if outcome == LLM_ERROR:
            tries[-1]["error_cause"] = error_cause
        with _write_lock:
            _append_line(log_dir / LOG_FILE, _line(tries[-1]))
            if answer_slot is not None:  # after the line of llm_calls.jsonl, under the same lock
                _write_answer(log_dir, call_id, attempt, answer_slot)
        if outcome == ACCEPTED:
            break
        after_connection_error = bool(waits) and outcome == LLM_ERROR and error_class in WAIT_ERROR_CLASSES
        if not after_connection_error:  # after a connection error the next try sends this try's message again
            prompt = user_prompt + _feedback(attempt, outcome, problems, answer_text, settings["deadline_s"])

    last = tries[-1]["outcome"]
    if last == ACCEPTED:
        source, reason, value = "llm", None, accepted_value
    else:
        source = "fallback"
        reason = DEADLINE if budget_stop else _REASON_OF_LAST_TRY[last]
        value = fallback(reason)
    record = _record(
        agent=agent, call_id=call_id, started=started, commit=commit, mode=mode,
        settings=settings, schema=schema, schema_name=schema_name, schema_sha=schema_sha,
        inputs_sha=inputs_sha, system_prompt=system_prompt, user_prompt=user_prompt,
        n_images=len(images), source=source, reason=reason, tries=tries, value=value,
        answer=accepted_answer, book=ctx.book,
        budget=(
            {"budget_s": float(budget_s), "stopped": budget_stop}
            if budget_s is not None
            else None
        ),
        cards=on,
    )
    _write_json(log_dir / f"{agent}_{call_id}.json", record)
    errors = tuple(tuple(t["validation_errors"]) for t in tries)
    return AgentOutcome(agent, call_id, value, source, reason, len(tries), errors)


def _check(
    text: str, schema: Mapping[str, Any], validate: Callable[[Any], tuple[Any | None, list[str]]]
) -> tuple[str, list[str], Any, Any]:
    """(outcome, problems, value, parsed answer) of one answer text."""
    try:
        parsed = json.loads(text)
    except (TypeError, ValueError) as error:
        return REJECTED, [f"the answer is not valid JSON ({error})"], None, None
    if not isinstance(parsed, dict):
        return REJECTED, [f"the answer must be one JSON object, not {type(parsed).__name__}"], None, None
    problems = schema_problems(parsed, schema)
    if problems:
        return REJECTED, problems, None, None
    try:
        value, problems = validate(parsed)
    except Exception as error:  # a failing check is a rejected answer, never a crash
        return REJECTED, [f"the check in code failed: {type(error).__name__}: {redact(error)}"], None, None
    problems = [str(problem) for problem in (problems or [])]
    if problems:
        return REJECTED, problems, None, None
    return ACCEPTED, [], value, parsed


def _record(
    *,
    agent: str,
    call_id: str,
    started: str,
    commit: str,
    mode: str,
    settings: Mapping[str, Any] | None,
    schema: Mapping[str, Any],
    schema_name: str,
    schema_sha: str,
    inputs_sha: str,
    system_prompt: str,
    user_prompt: str,
    n_images: int,
    source: str,
    reason: str | None,
    tries: Sequence[Mapping[str, Any]],
    value: Any,
    answer: Any,
    book: str | None = None,
    budget: Mapping[str, Any] | None = None,
    cards: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    record = _record_fields(
        agent=agent, call_id=call_id, started=started, commit=commit, mode=mode,
        settings=settings, schema=schema, schema_name=schema_name, schema_sha=schema_sha,
        inputs_sha=inputs_sha, system_prompt=system_prompt, user_prompt=user_prompt,
        n_images=n_images, source=source, reason=reason, tries=tries, value=value,
        answer=answer, book=book,
    )
    record = _after_book(record, cards)  # only a call whose agent's cards are on: ``cards`` and ``retrievals``
    if budget is not None:
        record["budget"] = dict(budget)  # only a call with a wall budget has the field
    return record


_SWITCH_NAME = {"basis": "basis", "A1": "a1", "reviewer": "reviewer", "builder": "builder"}
"""The harness's name of each wired agent -> its name in the switch (``CARD_AGENTS``)."""


def _card_switch(agent: str, ctx: AgentContext, retrievals: Mapping[str, Any] | None) -> dict[str, Any] | None:
    """The record's two keys of a call whose agent's cards are on, or None without
    ``retrievals``. ``retrievals`` for an agent that the switch does not name is refused
    before any try: an off call's record stays what it was before the hook."""
    if retrievals is None:
        return None
    if not isinstance(retrievals, Mapping):
        raise HarnessError(f"{agent}: retrievals must be a mapping (the retrieval's record), not {type(retrievals).__name__}")
    switch = _switch(ctx)
    name = _SWITCH_NAME.get(agent)
    if name is None or name not in switch:
        raise HarnessError(
            f"{agent}: retrievals are passed only when the switch names the agent "
            f"(cards: {[n for n in CARD_AGENTS if n in switch]})"
        )
    return {
        "cards": [n for n in CARD_AGENTS if n in switch],
        "retrievals": to_jsonable(dict(retrievals)),
    }


def _after_book(record: dict[str, Any], keys: Mapping[str, Any] | None) -> dict[str, Any]:
    """``record`` with ``keys`` (a call's ``cards`` and ``retrievals``) right after ``book``."""
    if keys is None:
        return record
    ordered: dict[str, Any] = {}
    for key, item in record.items():
        ordered[key] = item
        if key == "book":
            ordered.update(keys)
    return ordered


def _record_fields(
    *,
    agent: str,
    call_id: str,
    started: str,
    commit: str,
    mode: str,
    settings: Mapping[str, Any] | None,
    schema: Mapping[str, Any],
    schema_name: str,
    schema_sha: str,
    inputs_sha: str,
    system_prompt: str,
    user_prompt: str,
    n_images: int,
    source: str,
    reason: str | None,
    tries: Sequence[Mapping[str, Any]],
    value: Any,
    answer: Any,
    book: str | None = None,
) -> dict[str, Any]:
    return {
        "format": RECORD_FORMAT,
        "agent": agent,
        "call_id": call_id,
        "harness_version": HARNESS_VERSION,
        "code_commit": commit,
        "started_utc": started,
        "finished_utc": _utc_now(),
        "mode": mode,
        "live": mode == "live",
        "pin": dict(settings) if settings is not None else None,
        "schema_name": schema_name,
        "schema_sha256": schema_sha,
        "schema": to_jsonable(schema),
        "inputs_sha256": inputs_sha,
        "system_prompt_sha256": _sha256(system_prompt or ""),
        "user_prompt_sha256": _sha256(user_prompt),
        "n_images": n_images,
        "book": book,
        "source": source,
        "fallback_reason": reason,
        "tries": len(tries),
        "try_outcomes": [t["outcome"] for t in tries],
        "errors": [list(t["validation_errors"]) for t in tries],
        "accepted_try": next((t["try"] for t in tries if t["outcome"] == ACCEPTED), None),
        "answer": to_jsonable(answer),
        "value": to_jsonable(value),
        "transcript": {
            "system_prompt": system_prompt,
            "tries": [
                {
                    "try": t["try"],
                    "user_prompt": t["_user_prompt"],
                    "answer_text": t["_answer_text"],
                    "outcome": t["outcome"],
                    "problems": list(t["validation_errors"]),
                }
                for t in tries
            ],
        },
    }


# -- records and the summary ---------------------------------------------------------


def find_record(log_dir: Path, call_id: str) -> Path:
    matches = [
        path
        for path in Path(log_dir).glob(f"*_{call_id}.json")
        if _is_record(path) and _load(path).get("call_id") == call_id
    ]
    if len(matches) != 1:
        raise FileNotFoundError(f"{log_dir}: {len(matches)} agent records for call {call_id}")
    return matches[0]


def record_agent_error(
    ctx: AgentContext,
    agent: str,
    error: BaseException,
    value: Any,
    retrievals: Mapping[str, Any] | None = None,
) -> str:
    """Record an agent call that ended in its labelled fallback because the agent's own
    code failed around the call (a refused pin, a fault in building a prompt): source
    ``fallback``, reason ``agent_error``, no try, the error's class and short text.
    Returns the record's call id. For an agent that must never raise (A2 inside a run).

    ``retrievals``, which a call site passes only when its agent's cards are on, gives the
    record the same two keys as :func:`run_agent` right after ``book`` (``cards`` and
    ``retrievals``), so an on call that ends in an exception keeps its retrieval (amendment
    123, 123.3, item (d)). Without it the record is as before."""
    keys = _card_switch(agent, ctx, retrievals)
    call_id = new_call_id()
    now = _utc_now()
    record = {
        "format": RECORD_FORMAT,
        "agent": agent,
        "call_id": call_id,
        "harness_version": HARNESS_VERSION,
        "code_commit": code_commit(),
        "started_utc": now,
        "finished_utc": now,
        "mode": "error",
        "live": False,
        "pin": None,
        "n_images": 0,
        "book": ctx.book,
        "source": "fallback",
        "fallback_reason": AGENT_ERROR,
        "tries": 0,
        "try_outcomes": [],
        "errors": [],
        "accepted_try": None,
        "answer": None,
        "value": to_jsonable(value),
        "error_class": type(error).__name__,
        "error": redact(error),
        "transcript": {"system_prompt": None, "tries": []},
    }
    _write_json(Path(ctx.log_dir) / f"{agent}_{call_id}.json", _after_book(record, keys))
    return call_id


def record_outcome(ctx: AgentContext, call_id: str, outcome: Mapping[str, Any]) -> None:
    """Add an action's outcome to the record of call ``call_id`` (A4: after the action
    is applied). The latest is ``action_outcome``; every one is kept in order in
    ``action_outcomes``."""
    with _write_lock:
        path = find_record(Path(ctx.log_dir), call_id)
        record = _load(path)
        entry = {**to_jsonable(dict(outcome)), "recorded_utc": _utc_now()}
        record["action_outcome"] = entry
        record.setdefault("action_outcomes", []).append(entry)
        _write_json(path, record)


def _load(path: Path) -> dict[str, Any]:
    try:
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return payload if isinstance(payload, dict) else {}


def _is_record(path: Path) -> bool:
    return _load(path).get("format") == RECORD_FORMAT


def read_records(log_dir: Path) -> list[dict[str, Any]]:
    """Every agent record of ``log_dir``, oldest first."""
    records = [
        payload
        for path in sorted(Path(log_dir).glob("*.json"))
        if (payload := _load(path)).get("format") == RECORD_FORMAT
    ]
    return sorted(records, key=lambda r: (r.get("started_utc") or "", r.get("call_id") or ""))


def read_tries(log_dir: Path) -> tuple[list[dict[str, Any]], int]:
    """The lines of ``llm_calls.jsonl`` and the count of unreadable lines."""
    path = Path(log_dir) / LOG_FILE
    if not path.is_file():
        return [], 0
    lines: list[dict[str, Any]] = []
    bad = 0
    for raw in path.read_text(encoding="utf-8").splitlines():
        if not raw.strip():
            continue
        try:
            item = json.loads(raw)
        except ValueError:
            bad += 1
            continue
        if isinstance(item, dict):
            lines.append(item)
        else:
            bad += 1
    return lines, bad


def _first_number(*values: Any) -> int:
    for value in values:
        if _is_number(value):
            return int(value)
    return 0


def usage_tokens(usage: Mapping[str, Any] | None) -> dict[str, int]:
    """Input, output, reasoning and total tokens of one try, from either API's names."""
    usage = usage or {}
    details_out = usage.get("output_tokens_details") or usage.get("completion_tokens_details") or {}
    inp = _first_number(usage.get("input_tokens"), usage.get("prompt_tokens"))
    out = _first_number(usage.get("output_tokens"), usage.get("completion_tokens"))
    reasoning = _first_number(details_out.get("reasoning_tokens") if isinstance(details_out, Mapping) else None)
    total = _first_number(usage.get("total_tokens")) or inp + out
    return {"input": inp, "output": out, "reasoning": reasoning, "total": total}


def summarize(log_dir: Path) -> dict:
    """Per agent: calls, tries, accepted on try 1/2/3, fallbacks by reason, tokens, the
    median and the largest latency (brief B-S2 section 6). ``calls`` counts the distinct
    ``call_id`` of ``llm_calls.jsonl``; ``records`` counts the agent records, which also
    hold the calls that made no try (``llm_disabled``)."""
    lines, bad = read_tries(log_dir)
    records = read_records(log_dir)
    agents = sorted({str(line.get("agent")) for line in lines} | {str(r.get("agent")) for r in records})
    per_agent: dict[str, Any] = {}
    for agent in agents:
        mine = [line for line in lines if str(line.get("agent")) == agent]
        recs = [r for r in records if str(r.get("agent")) == agent]
        durations = [float(line["duration_s"]) for line in mine if _is_number(line.get("duration_s"))]
        tokens = Counter()
        for line in mine:
            tokens.update(usage_tokens(line.get("usage")))
        accepted = Counter(
            str(line.get("try")) for line in mine if line.get("outcome") == ACCEPTED
        )
        per_agent[agent] = {
            "calls": len({line.get("call_id") for line in mine}),
            "records": len(recs),
            "tries": len(mine),
            "live_tries": sum(1 for line in mine if line.get("live") is True),
            "accepted_on_try": {str(n): accepted.get(str(n), 0) for n in range(1, MAX_TRIES + 1)},
            "outcomes": {name: sum(1 for line in mine if line.get("outcome") == name) for name in TRY_OUTCOMES},
            "source_llm": sum(1 for r in recs if r.get("source") == "llm"),
            "fallbacks": {
                reason: sum(1 for r in recs if r.get("source") == "fallback" and r.get("fallback_reason") == reason)
                for reason in FALLBACK_REASONS
            },
            "tokens": {key: int(tokens.get(key, 0)) for key in ("input", "output", "reasoning", "total")},
            "latency_s": {
                "median": round(statistics.median(durations), 3) if durations else None,
                "max": round(max(durations), 3) if durations else None,
            },
        }
    return {
        "format": SUMMARY_FORMAT,
        "harness_version": HARNESS_VERSION,
        "log_dir": str(log_dir),
        "unreadable_lines": bad,
        "agents": per_agent,
        "totals": {
            "calls": sum(a["calls"] for a in per_agent.values()),
            "tries": sum(a["tries"] for a in per_agent.values()),
            "fallbacks": sum(sum(a["fallbacks"].values()) for a in per_agent.values()),
            "tokens": sum(a["tokens"]["total"] for a in per_agent.values()),
        },
    }


__all__ = [
    "ACCEPTED",
    "AGENT_ERROR",
    "AGENT_PIN",
    "ANSWERS_FILE",
    "ANSWER_FIELDS",
    "ANSWER_WRAPPED",
    "AgentContext",
    "AgentOutcome",
    "BOOKS",
    "CONNECTION_ERROR_CLASS",
    "CONNECTION_WAITS_S",
    "DEADLINE",
    "DEFAULT_DEADLINE_S",
    "DEFAULT_EFFORT",
    "DEFAULT_MAX_OUTPUT_TOKENS",
    "FALLBACK_REASONS",
    "FailedRetrieval",
    "HARNESS_VERSION",
    "HarnessError",
    "IMAGE_AGENTS",
    "LINE_EXTRA_FIELDS",
    "LIVE_ENV",
    "LLM_DISABLED",
    "LLM_ERROR",
    "LOG_FILE",
    "LiveCallRefused",
    "MAX_TRIES",
    "OPEN_BOOK_IMAGE_AGENTS",
    "PIN_FILE",
    "PIN_KEYS",
    "PIN_NOT_KEPT",
    "PinEntry",
    "PinMismatch",
    "REJECTED",
    "TIMEOUT_ERROR_CLASS",
    "TRY_FIELDS",
    "WAIT_ERROR_CLASSES",
    "WIRED_CARD_AGENTS",
    "answer_wrappers_in_place",
    "code_commit",
    "configured_model",
    "failed_retrieval",
    "find_record",
    "pin_entry_for",
    "read_pin",
    "read_records",
    "read_tries",
    "record_agent_error",
    "record_outcome",
    "redact",
    "run_agent",
    "schema_problems",
    "strict_schema_problems",
    "summarize",
    "to_jsonable",
    "usage_tokens",
]
