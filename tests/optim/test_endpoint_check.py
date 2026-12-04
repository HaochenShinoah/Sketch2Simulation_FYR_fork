"""The endpoint check ``tools/sprint/endpoint_check.py`` (stream C-R, task 3) on a stand-in
client: no network, no key file, made-up answers and errors. The stand-in counts the calls,
so that every case shows at most two calls, and keeps every request it got.
"""

from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path
from types import SimpleNamespace

import httpx
import openai
import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "tools" / "sprint" / "endpoint_check.py"
MADE_UP_KEY = "sk-proj-madeUpKey0123456789abcdefMADEUP9876"
MODEL = "made-up-model-1"


def _load():
    spec = importlib.util.spec_from_file_location("c_r_endpoint_check", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules["c_r_endpoint_check"] = module
    spec.loader.exec_module(module)
    return module


ec = _load()


# --------------------------------------------------------------------------- stand-ins


def api_error(cls, status: int, message: str, *, param=None, code=None, kind="invalid_request_error"):
    request = httpx.Request("POST", "https://made-up.invalid/v1/responses")
    response = httpx.Response(status, request=request)
    body = {"message": message, "type": kind, "param": param, "code": code}
    return cls(message, response=response, body=body)


def connection_error():
    return openai.APIConnectionError(request=httpx.Request("POST", "https://made-up.invalid/v1/responses"))


def responses_answer(*, function=True, search="completed", arguments=None, text=""):
    output = [SimpleNamespace(type="reasoning", id="rs_1")]
    if search:
        output.append(SimpleNamespace(
            type="web_search_call", id="ws_1", status=search,
            action=SimpleNamespace(type="search", query="made-up query", queries=None,
                                   sources=[SimpleNamespace(type="url", url="https://made-up.invalid/a")]),
        ))
    if text:
        output.append(SimpleNamespace(type="message", content=[SimpleNamespace(
            type="output_text", text=text,
            annotations=[SimpleNamespace(type="url_citation", url="https://made-up.invalid/a", title="A page")],
        )]))
    if function:
        args = arguments if arguments is not None else json.dumps({"title": "A page", "url": "https://made-up.invalid/a"})
        output.append(SimpleNamespace(type="function_call", name=ec.FUNCTION_NAME, arguments=args, call_id="call_1"))
    return SimpleNamespace(id="resp_1", status="completed", model=MODEL, output=output,
                           usage=SimpleNamespace(input_tokens=10, output_tokens=20))


def chat_answer(*, function=True, citations=True):
    tool_calls = []
    if function:
        tool_calls.append(SimpleNamespace(type="function", id="call_1", function=SimpleNamespace(
            name=ec.FUNCTION_NAME, arguments=json.dumps({"title": "A page", "url": "https://made-up.invalid/a"}))))
    annotations = [SimpleNamespace(type="url_citation", url_citation=SimpleNamespace(
        url="https://made-up.invalid/a", title="A page"))] if citations else []
    message = SimpleNamespace(content=None, tool_calls=tool_calls, annotations=annotations)
    return SimpleNamespace(model=MODEL, choices=[SimpleNamespace(finish_reason="tool_calls", message=message)],
                           usage=SimpleNamespace(prompt_tokens=10, completion_tokens=20))


class StandInClient:
    """Answers each call from a list: a response object, or an exception to raise."""

    def __init__(self, *replies):
        self.replies = list(replies)
        self.requests: list[dict] = []
        self.responses = SimpleNamespace(create=self._create)
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, **kwargs):
        self.requests.append(kwargs)
        if len(self.requests) > 2:
            raise AssertionError("more than two calls")
        reply = self.replies.pop(0)
        if isinstance(reply, BaseException):
            raise reply
        return reply


def run(tmp_path, client, *, api="responses", key=MADE_UP_KEY, model=MODEL, capsys=None):
    code = ec.main(["--runs-dir", str(tmp_path / "runs")], client=client, model=model, api=api, key=key)
    folders = sorted((tmp_path / "runs").glob("c_endpoint_*")) if (tmp_path / "runs").exists() else []
    return code, folders


def lines(folder: Path) -> list[dict]:
    return [json.loads(x) for x in (folder / "calls.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]


def record(folder: Path) -> dict:
    return json.loads((folder / "endpoint_check.json").read_text(encoding="utf-8"))


def no_key_anywhere(folder: Path, printed: str) -> None:
    for path in folder.rglob("*"):
        if path.is_file():
            text = path.read_text(encoding="utf-8")
            assert MADE_UP_KEY not in text, path
            assert MADE_UP_KEY[-12:] not in text, path
    assert MADE_UP_KEY not in printed
    assert MADE_UP_KEY[-12:] not in printed


# --------------------------------------------------------------------------- the answers


def test_both_tools_answered_in_one_call(tmp_path, capsys):
    client = StandInClient(responses_answer(text="done"))
    code, folders = run(tmp_path, client)
    out = capsys.readouterr().out
    assert code == 0
    assert [f.name for f in folders] == ["c_endpoint_1"]
    assert len(client.requests) == 1
    sent = client.requests[0]
    assert [t["type"] for t in sent["tools"]] == ["function", "web_search"]
    assert sent["tools"][0]["name"] == ec.FUNCTION_NAME and sent["tools"][0]["strict"] is True
    assert sent["store"] is False and sent["tool_choice"] == "auto"
    assert "tool calls: yes" in out and "web search: yes" in out
    rec = record(folders[0])
    assert rec["calls"] == 1 and rec["exit_code"] == 0
    assert rec["tool_calls"]["answer"] == "yes" and rec["web_search"]["answer"] == "yes"
    assert rec["format"] == ec.FORMAT and rec["model"] == MODEL and rec["api"] == "responses"
    assert rec["settings"]["sdk_retries"] == 0
    assert "sketch2sim_file" in rec and "commit" in rec and "git_status" in rec
    (line,) = lines(folders[0])
    assert line["outcome"] == "answered" and line["offered"] == ["function", "web_search"]
    assert line["web_search_calls"][0]["status"] == "completed"
    assert line["web_search_calls"][0]["sources"] == ["https://made-up.invalid/a"]
    assert line["function_calls"][0]["arguments_ok"] is True
    assert line["citations"] == [{"url": "https://made-up.invalid/a", "title": "A page"}]
    no_key_anywhere(folders[0], out)


def test_refused_for_web_search_then_one_call_without_it(tmp_path, capsys):
    refusal = api_error(openai.BadRequestError, 400, "Tool 'web_search' is not supported with this model.",
                        param="tools[1].type", code="unsupported_value")
    client = StandInClient(refusal, responses_answer(search=None))
    code, folders = run(tmp_path, client)
    out = capsys.readouterr().out
    assert code == 0
    assert len(client.requests) == 2
    assert [t["type"] for t in client.requests[1]["tools"]] == ["function"]
    assert "tool calls: yes" in out
    assert "web search: no" in out and "BadRequestError" in out
    first, second = lines(folders[0])
    assert first["outcome"] == "error" and first["refused_tool"] == "web_search"
    assert first["error"]["class"] == "BadRequestError" and first["error"]["status"] == 400
    assert first["error"]["param"] == "tools[1].type"
    assert second["offered"] == ["function"] and second["outcome"] == "answered"
    no_key_anywhere(folders[0], out)


def test_refused_for_tools_in_general_then_function_accepted(tmp_path, capsys):
    refusal = api_error(openai.BadRequestError, 400, "One of the tools is not available for this model.", param="tools")
    client = StandInClient(refusal, responses_answer(search=None))
    code, folders = run(tmp_path, client)
    out = capsys.readouterr().out
    assert code == 0 and len(client.requests) == 2
    assert "tool calls: yes" in out and "web search: no" in out


def test_no_tools_at_all(tmp_path, capsys):
    refusal = api_error(openai.BadRequestError, 400, "tools are not supported", param="tools")
    client = StandInClient(refusal, api_error(openai.BadRequestError, 400, "tools are not supported", param="tools"))
    code, _ = run(tmp_path, client)
    out = capsys.readouterr().out
    assert code == 0 and len(client.requests) == 2
    assert "tool calls: no" in out and "web search: no" in out


def test_second_call_answers_in_text_only(tmp_path, capsys):
    refusal = api_error(openai.BadRequestError, 400, "web search is not enabled", param="tools[1]")
    client = StandInClient(refusal, responses_answer(function=False, search=None, text="plain text"))
    code, _ = run(tmp_path, client)
    out = capsys.readouterr().out
    assert code == 0
    assert "tool calls: no (call 2 answered without a call of the offered function)" in out
    assert "web search: no" in out


def test_search_without_a_function_call(tmp_path, capsys):
    client = StandInClient(responses_answer(function=False, text="the page is A page"))
    code, _ = run(tmp_path, client)
    out = capsys.readouterr().out
    assert code == 0 and len(client.requests) == 1
    assert "tool calls: no" in out and "web search: yes" in out


def test_tool_accepted_but_no_search(tmp_path, capsys):
    client = StandInClient(responses_answer(search=None))
    code, _ = run(tmp_path, client)
    out = capsys.readouterr().out
    assert code == 0 and len(client.requests) == 1
    assert "tool calls: yes" in out
    assert "web search: no (the endpoint took the tool; the answer did not search)" in out


def test_failed_search_is_not_a_search(tmp_path, capsys):
    client = StandInClient(responses_answer(search="failed"))
    code, _ = run(tmp_path, client)
    assert code == 0
    assert "web search: no" in capsys.readouterr().out


def test_arguments_that_are_not_an_object_are_no_tool_call(tmp_path, capsys):
    client = StandInClient(responses_answer(arguments="not json"))
    code, _ = run(tmp_path, client)
    assert code == 0
    assert "tool calls: no" in capsys.readouterr().out


def test_refused_for_the_function_tool(tmp_path, capsys):
    refusal = api_error(openai.BadRequestError, 400, "Invalid schema for function", param="tools[0].parameters")
    client = StandInClient(refusal)
    code, folders = run(tmp_path, client)
    out = capsys.readouterr().out
    assert code == 1 and len(client.requests) == 1
    assert "tool calls: no" in out and "web search: not known" in out
    assert record(folders[0])["exit_code"] == 1


# --------------------------------------------------------------------------- errors and the key


def test_authentication_error_drops_the_message(tmp_path, capsys):
    error = api_error(openai.AuthenticationError, 401, f"Incorrect API key provided: {MADE_UP_KEY}.",
                      code="invalid_api_key")
    client = StandInClient(error)
    code, folders = run(tmp_path, client)
    out = capsys.readouterr().out
    assert code == 1 and len(client.requests) == 1
    assert "tool calls: not known (call 1 failed: AuthenticationError)" in out
    assert "web search: not known" in out
    (line,) = lines(folders[0])
    assert line["error"]["message"] is None and line["error"]["message_dropped"]
    assert line["error"]["status"] == 401 and line["error"]["code"] == "invalid_api_key"
    no_key_anywhere(folders[0], out)


def test_a_key_in_another_error_message_is_removed(tmp_path, capsys):
    masked = "sk-proj-********************************************9876"
    error = api_error(openai.BadRequestError, 400, f"bad request for key {MADE_UP_KEY} ({masked})", param="input")
    client = StandInClient(error)
    code, folders = run(tmp_path, client)
    out = capsys.readouterr().out
    assert code == 1 and len(client.requests) == 1
    (line,) = lines(folders[0])
    assert line["refused_tool"] is None
    assert "[removed]" in line["error"]["message"]
    assert "****9876" not in line["error"]["message"]
    no_key_anywhere(folders[0], out)


def test_connection_error_is_not_known_and_not_repeated(tmp_path, capsys):
    client = StandInClient(connection_error())
    code, _ = run(tmp_path, client)
    out = capsys.readouterr().out
    assert code == 1 and len(client.requests) == 1
    assert "tool calls: not known (call 1 failed: APIConnectionError)" in out


def test_second_call_fails_for_another_reason(tmp_path, capsys):
    refusal = api_error(openai.BadRequestError, 400, "web_search is not supported", param="tools[1]")
    client = StandInClient(refusal, connection_error())
    code, _ = run(tmp_path, client)
    out = capsys.readouterr().out
    assert code == 1 and len(client.requests) == 2
    assert "tool calls: not known (call 2 failed: APIConnectionError)" in out
    assert "web search: no" in out


def test_not_a_refusal_when_the_status_is_not_400(tmp_path, capsys):
    error = api_error(openai.NotFoundError, 404, "The model made-up-model-1 does not exist (web_search)")
    client = StandInClient(error)
    code, _ = run(tmp_path, client)
    assert code == 1 and len(client.requests) == 1


# --------------------------------------------------------------------------- the chat transport


def test_chat_transport_offers_web_search_options(tmp_path, capsys):
    client = StandInClient(chat_answer())
    code, folders = run(tmp_path, client, api="chat")
    out = capsys.readouterr().out
    assert code == 0 and len(client.requests) == 1
    sent = client.requests[0]
    assert sent["web_search_options"] == {}
    assert sent["tools"][0]["type"] == "function" and sent["tools"][0]["function"]["name"] == ec.FUNCTION_NAME
    assert sent["messages"][0]["role"] == "system"
    assert "tool calls: yes" in out and "web search: yes" in out
    assert lines(folders[0])[0]["offered"] == ["function", "web_search_options"]


def test_chat_transport_refused_for_web_search_options(tmp_path, capsys):
    refusal = api_error(openai.BadRequestError, 400, "web_search_options is not supported with this model",
                        param="web_search_options")
    client = StandInClient(refusal, chat_answer(citations=False))
    code, _ = run(tmp_path, client, api="chat")
    out = capsys.readouterr().out
    assert code == 0 and len(client.requests) == 2
    assert "web_search_options" not in client.requests[1]
    assert "tool calls: yes" in out and "web search: no" in out


# --------------------------------------------------------------------------- refusals before a call


def test_no_key_is_refused_before_any_call(tmp_path, capsys):
    client = StandInClient()
    code, folders = run(tmp_path, client, key="")
    assert code == 2 and folders == [] and client.requests == []
    assert "refused: no key" in capsys.readouterr().out


def test_under_pytest_without_a_client_is_refused(tmp_path, capsys):
    code = ec.main(["--runs-dir", str(tmp_path / "runs")])
    assert code == 2
    assert not (tmp_path / "runs").exists()
    assert "tests never call the model" in capsys.readouterr().out


def test_a_dry_run_shows_the_model_and_makes_no_call(tmp_path, capsys):
    client = StandInClient()
    code = ec.main(["--runs-dir", str(tmp_path / "runs"), "--dry-run"], client=client, model="gpt-6.2-made-up",
                   api="responses", key=MADE_UP_KEY)
    out = capsys.readouterr().out
    shown = json.loads(out.strip().splitlines()[-1])
    assert code == 0 and client.requests == [] and not (tmp_path / "runs").exists()
    assert shown["dry_run"] is True and shown["calls"] == 0
    assert shown["model"] == shown["request_model"] == "gpt-6.2-made-up" and shown["api"] == "responses"
    assert shown["offered"] == ["function", "web_search"] and shown["settings"]["effort"] == ec.EFFORT
    assert MADE_UP_KEY not in out and MADE_UP_KEY[-12:] not in out


def test_unknown_transport_is_refused(tmp_path, capsys):
    code, folders = run(tmp_path, StandInClient(), api="grpc")
    assert code == 2 and folders == []


def test_the_next_free_run_folder(tmp_path, capsys):
    (tmp_path / "runs" / "c_endpoint_1").mkdir(parents=True)
    code, folders = run(tmp_path, StandInClient(responses_answer()))
    assert code == 0
    assert [f.name for f in folders] == ["c_endpoint_1", "c_endpoint_2"]
    assert (folders[1] / "calls.jsonl").exists()
    assert not (folders[0] / "calls.jsonl").exists()


def test_configured_model_is_the_one_model_of_the_roles():
    assert ec.configured_model({"descriptor": "m", "basis": "m", "embeddings": "e"}) == "m"
    with pytest.raises(ec.Refused):
        ec.configured_model({"descriptor": "m", "basis": "n", "embeddings": "e"})
    with pytest.raises(ec.Refused):
        ec.configured_model({"embeddings": "e"})


def test_effort_only_for_a_reasoning_model():
    assert ec.request("responses", "gpt-6-astra", web=True)["reasoning"] == {"effort": "medium"}
    assert "reasoning" not in ec.request("responses", "made-up-model-1", web=True)
    assert ec.request("chat", "gpt-6-astra", web=False)["reasoning_effort"] == "medium"
    assert "temperature" not in ec.request("responses", "gpt-6-astra", web=True)


def test_the_prompt_names_no_case():
    text = (ec.INSTRUCTIONS + ec.PROMPT + ec.FUNCTION_DESCRIPTION + json.dumps(ec.FUNCTION_PARAMETERS)).lower()
    for word in ("cs4", "oracle", "hysys", "toluene", "benzene", "pentane", "hexane", "heptane", "column"):
        assert word not in text
    assert re.findall(r"\d+", ec.PROMPT) == ["1", "2"]  # the step numbers only


def test_redact_removes_the_key_and_key_like_texts():
    text = f"key {MADE_UP_KEY} and Bearer abc123def456 and sk-proj-****abcd but plain words stay"
    cleaned = ec.redact(text, MADE_UP_KEY)
    assert MADE_UP_KEY not in cleaned and "abc123def456" not in cleaned and "****abcd" not in cleaned
    assert "plain words stay" in cleaned
    assert ec.redact("the token budget is fine", None) == "the token budget is fine"
