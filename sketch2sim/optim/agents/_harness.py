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

IMAGE_AGENTS = frozenset({"reader"})

OPEN_BOOK_IMAGE_AGENTS = frozenset({"builder"})

BOOKS = ("closed", "open")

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

ANSWER_FIELDS = ("call_id", "try", "answered_model", "response_id")

ANSWER_WRAPPED = ("_invoke_with_param_fallback", "_wait_for_background_response")

PIN_KEYS = ("model", "effort", "max_output_tokens", "deadline_s", "harness_version", "live")

CARD_AGENTS = ("basis", "a1", "reviewer", "builder")

WIRED_CARD_AGENTS = ("basis", "a1", "reviewer")

EMBEDDING_KEY = "embedding"

CARD_INPUT_KEYS = ("handbook_cards_sha256", "handbook_embedding_model")

_AGENT_NAME = re.compile(r"^[A-Za-z][A-Za-z0-9_-]{0,31}$")
_MAX_ECHO = 20000
_MAX_ERROR = 500
_SECRET_SHAPES = (
    re.compile(r"sk-[A-Za-z0-9_\-\*\.]{4,}"),
    re.compile(r"(?i)bearer\s+[A-Za-z0-9_\-\.=]+"),
    re.compile(r"(?i)(api[_-]?key\s*[=:]\s*)\S+"),
)

_write_lock = threading.Lock()

_clock = time.monotonic

_sleep = time.sleep

CONNECTION_ERROR_CLASS = "APIConnectionError"
TIMEOUT_ERROR_CLASS = "APITimeoutError"
WAIT_ERROR_CLASSES = (CONNECTION_ERROR_CLASS, TIMEOUT_ERROR_CLASS)
LINE_EXTRA_FIELDS = ("wait_before_s", "error_cause")
CONNECTION_WAITS_S: Mapping[str, tuple[float, ...]] = {
    "A1": (120.0, 240.0),
    "A2": (120.0, 240.0),
    "A3": (120.0, 240.0),
}
_URL_QUERY = re.compile(r"(?i)\b((?:https?|wss?)://[^\s?#'\"<>]+)\?[^\s'\"<>]*")
_SENSITIVE_HEADER = re.compile(
    r"(?i)\b(proxy-authorization|authorization|set-cookie|cookie|x-api-key|api-key|openai-organization|openai-project)"
    r"(['\"]?\s*[:=]\s*['\"]?)[^'\",;}\r\n]+"
)


class LiveCallRefused(RuntimeError):
    pass


class PinMismatch(RuntimeError):
    pass


class HarnessError(ValueError):
    pass


@dataclass(frozen=True)
class PinEntry:
    effort: str
    max_output_tokens: int
    deadline_s: float


AGENT_PIN: Mapping[str, PinEntry] = {
    "A1": PinEntry(effort="high", max_output_tokens=32000, deadline_s=600.0),
    "A2": PinEntry(effort="medium", max_output_tokens=32000, deadline_s=300.0),
    "A3": PinEntry(effort="high", max_output_tokens=32000, deadline_s=600.0),
    "A4": PinEntry(effort="low", max_output_tokens=16000, deadline_s=120.0),
    "L0": PinEntry(effort="high", max_output_tokens=32000, deadline_s=600.0),
    "basis": PinEntry(effort="high", max_output_tokens=32000, deadline_s=600.0),
    "builder": PinEntry(effort="medium", max_output_tokens=32000, deadline_s=300.0),
    "reviewer": PinEntry(effort="medium", max_output_tokens=16000, deadline_s=300.0),
}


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
    agent: str
    call_id: str
    value: Any
    source: str
    fallback_reason: str | None
    tries: int
    errors: tuple[tuple[str, ...], ...]


_STRICT_KEYWORDS = frozenset(
    {"type", "properties", "required", "additionalProperties", "items", "enum", "description", "anyOf"}
)
_JSON_TYPES = frozenset({"object", "array", "string", "number", "integer", "boolean", "null"})


def strict_schema_problems(schema: Mapping[str, Any], path: str = "$") -> list[str]:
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
    text = str(text)
    for shape in _SECRET_SHAPES:
        text = shape.sub(lambda m: (m.group(1) if m.groups() else "") + "<redacted>", text)
    return text[:_MAX_ERROR]


@functools.lru_cache(maxsize=1)
def code_commit() -> str:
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
        except Exception:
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


def read_pin(log_dir: Path) -> dict[str, Any]:
    path = Path(log_dir) / PIN_FILE
    if not path.is_file():
        return {"format": PIN_FORMAT, "agents": {}}
    pin = json.loads(path.read_text(encoding="utf-8"))
    if pin.get("format") != PIN_FORMAT or not isinstance(pin.get("agents"), dict):
        raise PinMismatch(f"{path}: not a pin file of format {PIN_FORMAT}")
    return pin


def _keep_pin(log_dir: Path, agent: str, entry: Mapping[str, Any]) -> None:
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


def card_switch(text: str, accepted: Sequence[str]) -> frozenset[str]:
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
    return getattr(ctx, "cards", None) or ()


def cards_on(ctx: Any, agent: str) -> bool:
    if agent not in CARD_AGENTS:
        raise HarnessError(f"{agent!r} is no wired agent of the handbook; the switch takes {list(CARD_AGENTS)}")
    return agent in _switch(ctx)


EXACT_ONLY = "exact_only"


@dataclass(frozen=True)
class FailedRetrieval:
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
    name = error if isinstance(error, str) else type(error).__name__
    return FailedRetrieval(name, tuple(() for _ in range(max(0, int(n_queries)))), seqs=_returned_seqs(returned))


def retrieve_cards(
    ctx: Any,
    agent: str,
    queries: Sequence[tuple[str | None, str | None, str | None]],
) -> Any | None:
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


def card_ids(retrieval: Any, indexes: Sequence[int] | None = None) -> tuple[str, ...]:
    by_query = retrieval.by_query
    picked = range(len(by_query)) if indexes is None else indexes
    return tuple(dict.fromkeys(card_id for index in picked for card_id in by_query[index]))


def cards_field(ids: Sequence[str]) -> dict[str, Any] | None:
    if not ids:
        return None
    if not all(isinstance(card_id, str) for card_id in ids):
        raise TypeError("card ids must be texts")
    return {"type": "array", "items": {"type": "string", "enum": list(dict.fromkeys(ids))}}


def named_cards(given: Any, shown: Sequence[str]) -> list[str]:
    if not isinstance(given, list):
        return []
    allowed = set(shown)
    return list(dict.fromkeys(item for item in given if isinstance(item, str) and item in allowed))


def card_inputs(retrieval: Any) -> dict[str, Any]:
    record = retrieval.record
    out = {
        CARD_INPUT_KEYS[0]: record.get("card_file_sha256"),
        CARD_INPUT_KEYS[1]: record.get("embedding_model"),
    }
    if not all(value is None or isinstance(value, str) for value in out.values()):
        raise TypeError("the card file's SHA-256 and the embedding model must be texts or None")
    return out


def with_card_lines(system_prompt: str, path: Path) -> str:
    return system_prompt.rstrip("\n") + "\n\n" + Path(path).read_text(encoding="utf-8")


def with_card_lines_where_read(system_prompt: str, path: Path) -> str:
    try:
        return with_card_lines(system_prompt, path)
    except (OSError, ValueError):
        return system_prompt


def wall_clock() -> float:
    return _clock()


_ANSWER_RETURNS_PAIR = {"_invoke_with_param_fallback": True, "_wait_for_background_response": False}
_ANSWER_MARK = "_b_s2_answer_wrapper"
_answers = threading.local()
_answer_wrap_lock = threading.Lock()


def _note_answer(response: Any) -> None:
    slot = getattr(_answers, "slot", None)
    if slot is None:
        return
    for field, attribute in (("answered_model", "model"), ("response_id", "id")):
        try:
            value = getattr(response, attribute, None)
        except Exception:
            continue
        if isinstance(value, str) and value:
            slot[field] = value


def _answer_wrapper(function: Callable[..., Any], returns_pair: bool) -> Callable[..., Any]:
    @functools.wraps(function)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        returned = function(*args, **kwargs)
        try:
            _note_answer(returned[0] if returns_pair else returned)
        except Exception:
            pass
        return returned

    setattr(wrapper, _ANSWER_MARK, True)
    return wrapper


def _ensure_answer_wrappers() -> None:
    with _answer_wrap_lock:
        for name in ANSWER_WRAPPED:
            found = getattr(llm, name, None)
            if callable(found) and not getattr(found, _ANSWER_MARK, False):
                setattr(llm, name, _answer_wrapper(found, _ANSWER_RETURNS_PAIR[name]))


def answer_wrappers_in_place() -> bool:
    return all(getattr(getattr(llm, name, None), _ANSWER_MARK, False) for name in ANSWER_WRAPPED)


def _write_answer(log_dir: Path, call_id: str, attempt: int, slot: Mapping[str, Any]) -> None:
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


def _invoke(fn: Callable[[], llm.LLMResult], deadline_s: float) -> tuple[str, Any]:
    box: dict[str, Any] = {}
    done = threading.Event()

    def target() -> None:
        try:
            box["result"] = fn()
        except BaseException as error:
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
    if isinstance(value, (str, bytes)) or not isinstance(value, Sequence):
        raise HarnessError(f"connection_waits_s must be a sequence of seconds, not {value!r}")
    waits = []
    for wait in value:
        if isinstance(wait, bool) or not isinstance(wait, (int, float)) or not math.isfinite(wait) or wait < 0:
            raise HarnessError(f"connection_waits_s holds finite seconds of at least 0, not {wait!r}")
        waits.append(float(wait))
    return tuple(waits)


def _cause_text(cause: BaseException) -> str:
    text = _URL_QUERY.sub(lambda m: f"{m.group(1)}?<redacted>", str(cause))
    text = _SENSITIVE_HEADER.sub(lambda m: f"{m.group(1)}{m.group(2)}<redacted>", text)
    return redact(text)


def _error_cause(error: BaseException) -> dict[str, str] | None:
    cause = error.__cause__
    if cause is None and not error.__suppress_context__:
        cause = error.__context__
    if cause is None:
        return None
    return {"class": type(cause).__name__, "text": _cause_text(cause)}


def _line(entry: Mapping[str, Any]) -> dict[str, Any]:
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
    after_connection_error = False
    waits_made = 0
    for attempt in range(1, MAX_TRIES + 1):
        wait = waits[min(waits_made, len(waits) - 1)] if after_connection_error else None
        if (
            attempt > 1
            and budget_s is not None
            and _clock() - budget_start + (wait or 0.0) + settings["deadline_s"] > budget_s
        ):
            budget_stop = True
            break
        if wait is not None:
            if wait > 0:
                _sleep(wait)
            waits_made += 1
        answer_slot: dict[str, Any] | None = {} if live else None
        if live:
            _ensure_answer_wrappers()
        stamp = _utc_now()
        clock = time.monotonic()

        def call_once(prompt_text: str = prompt, slot: dict[str, Any] | None = answer_slot) -> llm.LLMResult:
            _answers.slot = slot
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
        elif result is None:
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
            if answer_slot is not None:
                _write_answer(log_dir, call_id, attempt, answer_slot)
        if outcome == ACCEPTED:
            break
        after_connection_error = bool(waits) and outcome == LLM_ERROR and error_class in WAIT_ERROR_CLASSES
        if not after_connection_error:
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
    except Exception as error:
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
    record = _after_book(record, cards)
    if budget is not None:
        record["budget"] = dict(budget)
    return record


_SWITCH_NAME = {"basis": "basis", "A1": "a1", "reviewer": "reviewer", "builder": "builder"}


def _card_switch(agent: str, ctx: AgentContext, retrievals: Mapping[str, Any] | None) -> dict[str, Any] | None:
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
    records = [
        payload
        for path in sorted(Path(log_dir).glob("*.json"))
        if (payload := _load(path)).get("format") == RECORD_FORMAT
    ]
    return sorted(records, key=lambda r: (r.get("started_utc") or "", r.get("call_id") or ""))


def read_tries(log_dir: Path) -> tuple[list[dict[str, Any]], int]:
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
    usage = usage or {}
    details_out = usage.get("output_tokens_details") or usage.get("completion_tokens_details") or {}
    inp = _first_number(usage.get("input_tokens"), usage.get("prompt_tokens"))
    out = _first_number(usage.get("output_tokens"), usage.get("completion_tokens"))
    reasoning = _first_number(details_out.get("reasoning_tokens") if isinstance(details_out, Mapping) else None)
    total = _first_number(usage.get("total_tokens")) or inp + out
    return {"input": inp, "output": out, "reasoning": reasoning, "total": total}


def summarize(log_dir: Path) -> dict:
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
