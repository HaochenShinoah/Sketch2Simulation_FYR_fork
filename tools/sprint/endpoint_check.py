"""The endpoint check: can the model endpoint make tool calls, and can it search the web?

    python tools/sprint/endpoint_check.py [--runs-dir DIR] [--timeout-s S] [--dry-run]

Stream C-R (BRIEF_C-R_chain.md, task 3; STRUCTURE.md, section 12, point 7: how the builder
reaches the web). Run it from the repository's root, the folder that holds the key file.

One live call through the fork's own client (``sketch2sim.llm.get_client``, the same key,
address and organisation, with the SDK's own retries switched off, so that no call is
repeated behind the count) and the fork's one configured model (the model that every role
of ``sketch2sim.config`` names; the agents' harness pins the same one). The call offers one
function tool and the endpoint's web-search tool. If the endpoint refuses that call because
of the web-search tool, one second call without it answers the tool-call question. At most
two calls. Both are logged in ``<runs dir>/c_endpoint_<n>/`` (the next free n):

  endpoint_check.json  the run record: commit and git status of this checkout, the path of
                       the imported sketch2sim, the SDK version, the model, the transport,
                       the answers, the exit code (written at the start and at the end)
  calls.jsonl          one line per call: the request as sent (model, instructions, input,
                       tools, settings) and what came back (the output items, the function
                       calls, the web-search calls, the URL citations, the text, the usage),
                       or the error

It prints one line per call, then:

  tool calls: yes | no | not known
  web search: yes | no | not known

"yes" for tool calls: an answer holds a call of the offered function whose arguments read
as a JSON object. "yes" for web search: an answer holds a completed web-search call (the
Responses API), or a URL citation (the Chat Completions API, which has no search item).
"no": the endpoint refused the tool, or the answer did not use it; the reason follows in
brackets. "not known": the call ended for another reason (its error class is printed).

``--dry-run`` prints what call 1 would send (the model, the transport, the tools offered,
the settings; never the key) and stops: no call and no run folder. It is the dry run that
amendment 16, 16.3 asks for before the paid call of a proof: it must show the model that the
proof is about.

The key is never printed, logged or copied. An error is recorded by its class, HTTP status,
code, type and param; its message only after every key-like text is removed, and not at all
for an error of authentication or permission. The prompt names no case, and the check
fetches no page itself: the endpoint's own search runs on the provider's side, and its
queries and sources are logged.

The transport follows the fork's configuration (``S2S_OPENAI_API_MODE``): the Responses
API offers ``{"type": "web_search"}`` in ``tools``; the Chat Completions API offers
``web_search_options``. The settings of the call are the builder's pin entry (STRUCTURE.md,
section 12, point 5): reasoning effort medium (sent only to a reasoning model) and an
output cap of 32000 tokens; nothing is stored on the provider's side.

Exit codes: 0 both questions answered (yes or no); 1 a question is not known; 2 refused
before any call (no key, the fork's configuration does not name one model, the runs folder
cannot be made, or under pytest without an injected client).
"""

from __future__ import annotations

import argparse
import datetime as dt
import importlib.util
import json
import re
import subprocess
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

REPO = Path(__file__).resolve().parents[2]
FORMAT = "s2s-endpoint-check-1"
RUN_PREFIX = "c_endpoint_"
MAX_CALLS = 2
EFFORT = "medium"
MAX_OUTPUT_TOKENS = 32000
TIMEOUT_S = 600.0
FUNCTION_NAME = "report_page"
REFUSAL_STATUS = (400, 422)
AUTH_STATUS = (401, 403)
AUTH_CLASSES = ("AuthenticationError", "PermissionDeniedError")

INSTRUCTIONS = (
    "You are taking part in a check of the tools that this endpoint offers. "
    "Follow the user's steps exactly and keep the answer short."
)
PROMPT = (
    "Step 1: if you have a web search tool, use it to find the page of the official Python "
    "documentation that describes the standard-library module json. "
    f"Step 2: call the function {FUNCTION_NAME} with the title and the address of that page. "
    "If you have no web search tool, call the function with the title and the address that "
    "you know for that page. Do not answer in plain text."
)
FUNCTION_DESCRIPTION = "Report one web page: its title and its address."
FUNCTION_PARAMETERS: dict[str, Any] = {
    "type": "object",
    "properties": {
        "title": {"type": "string", "description": "the title of the page"},
        "url": {"type": "string", "description": "the address of the page"},
    },
    "required": ["title", "url"],
    "additionalProperties": False,
}

WEB_SEARCH_TEXT = re.compile(r"web[\s_-]?search|tools\[1\]", re.IGNORECASE)
FUNCTION_TEXT = re.compile(r"tools\[0\]", re.IGNORECASE)
TOOL_TEXT = re.compile(r"\btools?\b|tool_choice", re.IGNORECASE)
KEY_LIKE = re.compile(
    r"(?i)\b(?:sk|pk|rk|sess|key|api[_-]?key|bearer|token)[-_:= ]+"
    r"(?=[A-Za-z0-9*._\-]*[0-9*])[A-Za-z0-9*._\-]{6,}"
    r"|\bsk-[A-Za-z0-9*._\-]{4,}"
)


class Refused(ValueError):
    """The check is refused before any call."""


def utc() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def write_json(path: Path, data: Any) -> None:
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=str) + "\n", encoding="utf-8", newline="\n")


def append_jsonl(path: Path, data: Mapping[str, Any]) -> None:
    with open(path, "a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(dict(data), ensure_ascii=False, default=str) + "\n")


def git(args: Sequence[str]) -> str | None:
    """A git command in this checkout; None when it fails."""
    try:
        done = subprocess.run(["git", *args], cwd=REPO, capture_output=True, timeout=60, check=False)
    except (OSError, subprocess.SubprocessError):
        return None
    if done.returncode != 0:
        return None
    return done.stdout.decode("utf-8", "replace").strip()


def sketch2sim_file() -> str | None:
    """Where ``import sketch2sim`` resolves (RULES.md section 6), found without importing it."""
    spec = importlib.util.find_spec("sketch2sim")
    return None if spec is None else spec.origin


def sdk_version() -> str | None:
    try:
        import openai
    except ImportError:
        return None
    return getattr(openai, "__version__", None)


def configured_model(table: Mapping[str, str]) -> str:
    """The one model id that the fork's configuration names for its language-model roles."""
    ids = sorted({model for role, model in table.items() if role != "embeddings" and model})
    if len(ids) != 1:
        raise Refused(f"the fork's configuration names {len(ids)} model ids for its roles, not one: {ids}")
    return ids[0]


def is_reasoning_model(model: str) -> bool:
    """The fork's own test (``sketch2sim.llm.is_reasoning_model``), repeated so that a test
    of this file needs no import of the fork's client module."""
    name = (model or "").lower().rsplit("/", 1)[-1]
    for prefix in ("azure-", "openai-", "oai-"):
        if name.startswith(prefix):
            name = name[len(prefix):]
    if "chat" in name:
        return False
    return name.startswith(("gpt-5", "gpt-6", "o1", "o3", "o4"))


def next_run_folder(runs_dir: Path) -> Path:
    """``<runs dir>/c_endpoint_<n>`` for the smallest free n from 1, made here."""
    runs_dir.mkdir(parents=True, exist_ok=True)
    n = 1
    while True:
        folder = runs_dir / f"{RUN_PREFIX}{n}"
        try:
            folder.mkdir()
        except FileExistsError:
            n += 1
            continue
        return folder


def redact(text: str | None, key: str | None) -> str | None:
    """The text without the key and without anything that looks like a key."""
    if text is None:
        return None
    text = KEY_LIKE.sub("[removed]", text)
    if key:
        text = text.replace(key, "[removed]")
        for size in (12, 8):
            if len(key) > size:
                text = text.replace(key[-size:], "[removed]")
    return text


# --------------------------------------------------------------------------- the request


def function_tool(api: str) -> dict[str, Any]:
    if api == "chat":
        return {
            "type": "function",
            "function": {
                "name": FUNCTION_NAME,
                "description": FUNCTION_DESCRIPTION,
                "parameters": FUNCTION_PARAMETERS,
                "strict": True,
            },
        }
    return {
        "type": "function",
        "name": FUNCTION_NAME,
        "description": FUNCTION_DESCRIPTION,
        "parameters": FUNCTION_PARAMETERS,
        "strict": True,
    }


def request(api: str, model: str, *, web: bool) -> dict[str, Any]:
    """The keyword arguments of one call (the key is in the client, never here)."""
    reasoning = is_reasoning_model(model)
    if api == "chat":
        kwargs: dict[str, Any] = {
            "model": model,
            "messages": [
                {"role": "system", "content": INSTRUCTIONS},
                {"role": "user", "content": PROMPT},
            ],
            "tools": [function_tool(api)],
            "tool_choice": "auto",
            "max_completion_tokens": MAX_OUTPUT_TOKENS,
        }
        if reasoning:
            kwargs["reasoning_effort"] = EFFORT
        if web:
            kwargs["web_search_options"] = {}
        return kwargs
    tools = [function_tool(api)]
    if web:
        tools.append({"type": "web_search"})
    kwargs = {
        "model": model,
        "instructions": INSTRUCTIONS,
        "input": [{"role": "user", "content": [{"type": "input_text", "text": PROMPT}]}],
        "tools": tools,
        "tool_choice": "auto",
        "max_output_tokens": MAX_OUTPUT_TOKENS,
        "store": False,
    }
    if reasoning:
        kwargs["reasoning"] = {"effort": EFFORT}
    return kwargs


def offered(kwargs: Mapping[str, Any]) -> list[str]:
    names = []
    for tool in kwargs.get("tools", []):
        names.append("function" if tool.get("type") == "function" else str(tool.get("type")))
    if "web_search_options" in kwargs:
        names.append("web_search_options")
    return names


# --------------------------------------------------------------------------- the answer


def _get(obj: Any, name: str, default: Any = None) -> Any:
    if isinstance(obj, Mapping):
        return obj.get(name, default)
    return getattr(obj, name, default)


def _dump(obj: Any) -> Any:
    if obj is None or isinstance(obj, (str, int, float, bool)):
        return obj
    if isinstance(obj, Mapping):
        return {str(k): _dump(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_dump(v) for v in obj]
    if hasattr(obj, "model_dump"):
        try:
            return obj.model_dump(exclude_none=True)
        except Exception:  # noqa: BLE001 - a record is best effort
            pass
    if hasattr(obj, "__dict__"):
        return {k: _dump(v) for k, v in vars(obj).items() if not k.startswith("_")}
    return str(obj)


def _arguments(text: Any) -> tuple[bool, Any]:
    try:
        value = json.loads(text) if isinstance(text, str) else text
    except (TypeError, ValueError):
        return False, None
    return isinstance(value, dict), value


@dataclass
class Answer:
    """What one answered call holds."""

    status: str | None = None
    served_model: str | None = None
    item_types: list[str] = field(default_factory=list)
    function_calls: list[dict[str, Any]] = field(default_factory=list)
    web_search_calls: list[dict[str, Any]] = field(default_factory=list)
    citations: list[dict[str, Any]] = field(default_factory=list)
    text: str = ""
    usage: Any = None

    def called_function(self) -> bool:
        return any(c["name"] == FUNCTION_NAME and c["arguments_ok"] for c in self.function_calls)

    def searched(self, api: str) -> bool:
        if api == "chat":
            return bool(self.citations)
        return any(c.get("status") == "completed" for c in self.web_search_calls)


def _citations(annotations: Any) -> list[dict[str, Any]]:
    found = []
    for note in annotations or []:
        if _get(note, "type") != "url_citation":
            continue
        inner = _get(note, "url_citation", note)
        found.append({"url": _get(inner, "url"), "title": _get(inner, "title")})
    return found


def read_responses(raw: Any) -> Answer:
    answer = Answer(status=_get(raw, "status"), served_model=_get(raw, "model"), usage=_dump(_get(raw, "usage")))
    texts = []
    for item in _get(raw, "output", None) or []:
        kind = _get(item, "type")
        answer.item_types.append(str(kind))
        if kind == "function_call":
            ok, args = _arguments(_get(item, "arguments"))
            answer.function_calls.append({"name": _get(item, "name"), "arguments_ok": ok, "arguments": args})
        elif kind == "web_search_call":
            action = _get(item, "action")
            sources = [_get(s, "url") for s in (_get(action, "sources", None) or [])]
            answer.web_search_calls.append({
                "status": _get(item, "status"),
                "action": _get(action, "type"),
                "query": _get(action, "query"),
                "queries": _dump(_get(action, "queries")),
                "url": _get(action, "url"),
                "sources": sources,
            })
        elif kind == "message":
            for part in _get(item, "content", None) or []:
                if _get(part, "type") == "output_text":
                    texts.append(_get(part, "text") or "")
                    answer.citations.extend(_citations(_get(part, "annotations")))
    answer.text = "\n".join(t for t in texts if t)
    return answer


def read_chat(raw: Any) -> Answer:
    choices = _get(raw, "choices", None) or []
    answer = Answer(served_model=_get(raw, "model"), usage=_dump(_get(raw, "usage")))
    if not choices:
        return answer
    choice = choices[0]
    answer.status = _get(choice, "finish_reason")
    message = _get(choice, "message")
    for call in _get(message, "tool_calls", None) or []:
        answer.item_types.append(str(_get(call, "type")))
        function = _get(call, "function")
        ok, args = _arguments(_get(function, "arguments"))
        answer.function_calls.append({"name": _get(function, "name"), "arguments_ok": ok, "arguments": args})
    answer.citations = _citations(_get(message, "annotations"))
    answer.text = _get(message, "content") or ""
    return answer


def error_record(error: BaseException, key: str | None) -> dict[str, Any]:
    """The error by its class, status, code, type and param; the message only redacted."""
    name = type(error).__name__
    status = getattr(error, "status_code", None)
    record: dict[str, Any] = {
        "class": name,
        "status": status,
        "code": redact(str(getattr(error, "code", None) or "") or None, key),
        "type": redact(str(getattr(error, "type", None) or "") or None, key),
        "param": redact(str(getattr(error, "param", None) or "") or None, key),
    }
    if status in AUTH_STATUS or name in AUTH_CLASSES:
        record["message"] = None
        record["message_dropped"] = "an error of authentication or permission"
    else:
        record["message"] = redact(str(getattr(error, "message", None) or error), key)
    return record


def refused_tool(error: BaseException) -> str | None:
    """Which offered tool the endpoint refused: "web_search", "function", "tools" (a tool,
    not said which), or None (the call failed for another reason)."""
    if getattr(error, "status_code", None) not in REFUSAL_STATUS:
        return None
    text = " ".join(
        str(getattr(error, name, None) or "") for name in ("param", "code", "type", "message")
    ) + " " + str(error)
    if WEB_SEARCH_TEXT.search(text):
        return "web_search"
    if FUNCTION_TEXT.search(text):
        return "function"
    if TOOL_TEXT.search(text):
        return "tools"
    return None


# --------------------------------------------------------------------------- the check


@dataclass
class Call:
    seq: int
    kwargs: dict[str, Any]
    answer: Answer | None = None
    error: BaseException | None = None
    refused: str | None = None


class Check:
    def __init__(self, client: Any, model: str, api: str, folder: Path, key: str | None):
        self.client = client
        self.model = model
        self.api = api
        self.folder = folder
        self.key = key
        self.calls: list[Call] = []

    def call(self, *, web: bool) -> Call:
        if len(self.calls) >= MAX_CALLS:
            raise RuntimeError(f"the check makes at most {MAX_CALLS} calls")
        kwargs = request(self.api, self.model, web=web)
        call = Call(seq=len(self.calls) + 1, kwargs=kwargs)
        self.calls.append(call)
        start = utc()
        try:
            if self.api == "chat":
                raw = self.client.chat.completions.create(**kwargs)
                call.answer = read_chat(raw)
            else:
                raw = self.client.responses.create(**kwargs)
                call.answer = read_responses(raw)
        except Exception as error:  # noqa: BLE001 - every failure of a call is recorded
            call.error = error
            call.refused = refused_tool(error)
        line: dict[str, Any] = {
            "seq": call.seq,
            "start_utc": start,
            "end_utc": utc(),
            "api": self.api,
            "offered": offered(kwargs),
            "request": kwargs,
        }
        if call.answer is not None:
            a = call.answer
            line.update({
                "outcome": "answered",
                "status": a.status,
                "served_model": a.served_model,
                "item_types": a.item_types,
                "function_calls": a.function_calls,
                "web_search_calls": a.web_search_calls,
                "citations": a.citations,
                "text": redact(a.text, self.key),
                "usage": a.usage,
            })
        else:
            line.update({"outcome": "error", "refused_tool": call.refused, "error": error_record(call.error, self.key)})
        append_jsonl(self.folder / "calls.jsonl", line)
        return call


def describe(call: Call) -> str:
    tools = "+".join(offered(call.kwargs))
    if call.answer is not None:
        a = call.answer
        return (
            f"call {call.seq}: offered {tools}; answered (status {a.status}; items {', '.join(a.item_types) or 'none'};"
            f" function calls {len(a.function_calls)}; web-search calls {len(a.web_search_calls)};"
            f" citations {len(a.citations)})"
        )
    status = getattr(call.error, "status_code", None)
    why = f"; refused for its tool ({call.refused})" if call.refused else ""
    return f"call {call.seq}: offered {tools}; error {type(call.error).__name__} (status {status}){why}"


def answers(check: Check) -> tuple[tuple[str, str], tuple[str, str]]:
    """(tool calls, reason), (web search, reason) from the calls made; makes call 2 if due."""
    api = check.api
    first = check.call(web=True)
    if first.answer is not None:
        a = first.answer
        tool = ("yes", f"call 1 called {FUNCTION_NAME}") if a.called_function() else (
            "no", "call 1 answered without a call of the offered function")
        web = ("yes", "call 1 searched the web") if a.searched(api) else (
            "no", "the endpoint took the tool; the answer did not search")
        return tool, web
    error_name = type(first.error).__name__
    if first.refused == "function":
        return ("no", f"call 1 was refused for its function tool ({error_name})"), (
            "not known", "call 1 was refused for its function tool before any search")
    if first.refused not in ("web_search", "tools"):
        reason = f"call 1 failed: {error_name}"
        return ("not known", reason), ("not known", reason)
    second = check.call(web=False)
    if second.answer is not None:
        a = second.answer
        tool = ("yes", f"call 2 called {FUNCTION_NAME}") if a.called_function() else (
            "no", "call 2 answered without a call of the offered function")
        return tool, ("no", f"call 1 was refused for the web-search tool ({error_name})")
    second_name = type(second.error).__name__
    if second.refused in ("function", "tools"):
        return ("no", f"call 2 was refused for its function tool ({second_name})"), (
            "no", f"call 1 was refused for its tools ({error_name})")
    web = ("no", f"call 1 was refused for the web-search tool ({error_name})") if first.refused == "web_search" else (
        "not known", f"call 1 was refused for a tool ({error_name}); call 2 failed: {second_name}")
    return ("not known", f"call 2 failed: {second_name}"), web


# --------------------------------------------------------------------------- the command


def dry_run(model: str, api: str, base_url: str | None, timeout_s: float) -> dict[str, Any]:
    """What call 1 would send, without the key (``--dry-run``)."""
    kwargs = request(api, model, web=True)
    return {
        "dry_run": True,
        "calls": 0,
        "model": model,
        "request_model": kwargs["model"],
        "api": api,
        "base_url_set": bool(base_url),
        "base_url_host": urlsplit(base_url).hostname if base_url else None,
        "offered": offered(kwargs),
        "settings": {"effort": EFFORT if is_reasoning_model(model) else None, "max_output_tokens": MAX_OUTPUT_TOKENS,
                     "timeout_s": timeout_s, "sdk_retries": 0, "store": False},
    }


def parse(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="python tools/sprint/endpoint_check.py",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--runs-dir", type=Path, default=REPO / "runs", help="where c_endpoint_<n> is made (default: runs/ of this checkout)")
    parser.add_argument("--timeout-s", type=float, default=TIMEOUT_S, help=f"the timeout of one call in seconds (default {TIMEOUT_S:.0f})")
    parser.add_argument("--dry-run", action="store_true", help="show what call 1 would send (never the key), then stop: no call, no run folder")
    return parser.parse_args(argv)


def main(
    argv: Sequence[str] | None = None,
    *,
    client: Any = None,
    model: str | None = None,
    api: str | None = None,
    key: str | None = None,
    base_url: str | None = None,
) -> int:
    args = parse(argv)
    try:
        if client is None:
            if "pytest" in sys.modules:
                raise Refused("a live call under pytest without an injected client: tests never call the model")
            import os

            from sketch2sim import config, llm

            try:
                key = llm.require_api_key()
            except OSError as error:
                raise Refused(f"no key ({type(error).__name__})") from None
            model = configured_model(config.model_table())
            api = (config.OPENAI_API_MODE or "responses").lower()
            base_url = os.getenv("OPENAI_BASE_URL", "").strip() or None
            if not args.dry_run:
                client = llm.get_client().with_options(max_retries=0, timeout=args.timeout_s)
        if not key:
            raise Refused("no key")
        if not model:
            raise Refused("no model")
        if api not in ("responses", "chat"):
            raise Refused(f"unknown transport {api!r}; expected 'responses' or 'chat'")
        if args.dry_run:
            print(json.dumps(dry_run(model, api, base_url, args.timeout_s), ensure_ascii=False))
            return 0
        try:
            folder = next_run_folder(args.runs_dir)
        except OSError as error:
            raise Refused(f"the runs folder cannot be made ({type(error).__name__})") from None
    except Refused as refusal:
        print(f"refused: {refusal}")
        return 2

    record: dict[str, Any] = {
        "format": FORMAT,
        "run_folder": folder.name,
        "start_utc": utc(),
        "end_utc": None,
        "commit": git(["rev-parse", "HEAD"]),
        "git_status": git(["status", "--porcelain"]),
        "sketch2sim_file": sketch2sim_file(),
        "python": sys.executable,
        "openai_sdk": sdk_version(),
        "model": model,
        "api": api,
        "base_url_set": bool(base_url),
        "base_url_host": urlsplit(base_url).hostname if base_url else None,
        "settings": {"effort": EFFORT if is_reasoning_model(model) else None, "max_output_tokens": MAX_OUTPUT_TOKENS,
                     "timeout_s": args.timeout_s, "sdk_retries": 0, "store": False},
        "max_calls": MAX_CALLS,
        "calls": 0,
        "tool_calls": None,
        "web_search": None,
        "exit_code": None,
    }
    write_json(folder / "endpoint_check.json", record)
    print(f"endpoint check: run folder {folder}; model {model}; transport {api}")
    check = Check(client, model, api, folder, key)
    try:
        (tool, tool_why), (web, web_why) = answers(check)
    except Exception as error:  # noqa: BLE001 - an error of the check itself
        (tool, tool_why), (web, web_why) = ("not known", f"the check failed: {type(error).__name__}"), (
            "not known", f"the check failed: {type(error).__name__}")
    for call in check.calls:
        print(describe(call))
    code = 0 if tool in ("yes", "no") and web in ("yes", "no") else 1
    record.update({
        "end_utc": utc(),
        "calls": len(check.calls),
        "tool_calls": {"answer": tool, "reason": tool_why},
        "web_search": {"answer": web, "reason": web_why},
        "exit_code": code,
    })
    write_json(folder / "endpoint_check.json", record)
    print(f"tool calls: {tool} ({tool_why})")
    print(f"web search: {web} ({web_why})")
    return code


if __name__ == "__main__":
    sys.exit(main())
