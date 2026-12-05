"""The model of every agent (amendment 17; RULES.md, section 3, rules 10 and 14): the fork's
model layer, ``sketch2sim/llm.py``, treats ``gpt-6.2-astra`` as it treated ``gpt-6-astra``,
on each of its paths (the Responses API with and without background mode, and the Chat
API). Since Haochen's table of 5 December 2026 (amendment 185) three of the fork's roles
run on ``gpt-6.2-sol``, and the layer treats it the same way. A fake client only: no model
is called, and no key is used or sent."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from sketch2sim import config, llm

NEW, OLD = "gpt-6.2-astra", "gpt-6-astra"
SOL = "gpt-6.2-sol"  # the fork's basis, instantiation and description validator (amendment 185)
SCHEMA = {
    "type": "object",
    "properties": {"ok": {"type": "boolean"}},
    "required": ["ok"],
    "additionalProperties": False,
}
ANSWER = '{"ok": true}'


def _response(model: str, status: str) -> SimpleNamespace:
    return SimpleNamespace(
        id="resp_1",
        status=status,
        output_text=ANSWER if status == "completed" else "",
        incomplete_details=None,
        output=[],
        error=None,
        usage=None,
        model=model,
    )


class FakeClient:
    """A client for both APIs that records every request, poll and delete."""

    def __init__(self) -> None:
        self.requests: list[dict] = []
        self.polls: list[str] = []
        self.deleted: list[str] = []
        self.model = ""
        self.responses = SimpleNamespace(
            create=self._create,
            retrieve=self._retrieve,
            delete=self.deleted.append,
            cancel=lambda response_id: None,
        )
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._chat))

    def _create(self, **kwargs):
        self.requests.append(kwargs)
        self.model = kwargs["model"]
        return _response(
            self.model, "queued" if kwargs.get("background") else "completed"
        )

    def _retrieve(self, response_id):
        self.polls.append(response_id)
        return _response(self.model, "completed")

    def _chat(self, **kwargs):
        self.requests.append(kwargs)
        message = SimpleNamespace(content=ANSWER, refusal=None)
        return SimpleNamespace(
            choices=[SimpleNamespace(message=message, finish_reason="stop")],
            usage=None,
            model=kwargs["model"],
        )


SETTINGS = [
    # the pins of the agents: a strict schema at effort high with a cap of 32000 (L0, A1,
    # A3, basis), and medium with 16000 (the reviewer); then the layer's own defaults
    {
        "reasoning_effort": "high",
        "max_output_tokens": 32000,
        "json_schema": SCHEMA,
        "schema_name": "pick",
    },
    {
        "reasoning_effort": "medium",
        "max_output_tokens": 16000,
        "json_schema": SCHEMA,
        "schema_name": "pick",
    },
    {},
]
PATHS = [("responses", False), ("responses", True), ("chat", False)]


@pytest.mark.parametrize(
    ("api", "background"), PATHS, ids=["responses", "responses-background", "chat"]
)
@pytest.mark.parametrize(
    "settings", SETTINGS, ids=["high-32000", "medium-16000", "defaults"]
)
def test_the_model_layer_treats_gpt_6_2_astra_as_gpt_6_astra(
    monkeypatch, api, background, settings
):
    _treated_as_gpt_6_astra(monkeypatch, api, background, settings, NEW)


@pytest.mark.parametrize(
    ("api", "background"), PATHS, ids=["responses", "responses-background", "chat"]
)
@pytest.mark.parametrize(
    "settings", SETTINGS, ids=["high-32000", "medium-16000", "defaults"]
)
def test_the_model_layer_treats_gpt_6_2_sol_as_gpt_6_astra(
    monkeypatch, api, background, settings
):
    _treated_as_gpt_6_astra(monkeypatch, api, background, settings, SOL)


def _treated_as_gpt_6_astra(monkeypatch, api, background, settings, new_id):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-not-a-key")
    monkeypatch.setattr(config, "OPENAI_API_MODE", api)
    monkeypatch.setattr(config, "LLM_BACKGROUND", background)
    monkeypatch.setattr(config, "LLM_POLL_INTERVAL", 0.0)
    monkeypatch.setattr(config, "OPENAI_STORE", False)
    assert llm.is_reasoning_model(new_id) is llm.is_reasoning_model(OLD) is True
    clients, results = {}, {}
    for model in (OLD, new_id):
        llm.reset_client()
        client = clients[model] = FakeClient()
        monkeypatch.setattr(llm, "get_client", lambda client=client: client)
        results[model] = llm.complete(model, "SYSTEM", "USER", **settings)
    llm.reset_client()
    old, new = clients[OLD], clients[new_id]
    assert len(old.requests) == len(new.requests) == 1  # one request each, no retry
    assert (old.requests[0]["model"], new.requests[0]["model"]) == (OLD, new_id)
    # the same request but the model's id: the same effort, cap, schema, background mode
    # and omitted parameters
    same = {k: v for k, v in old.requests[0].items() if k != "model"}
    assert same == {k: v for k, v in new.requests[0].items() if k != "model"}
    assert (len(old.polls), old.deleted) == (len(new.polls), new.deleted)
    assert bool(new.polls) is background  # background mode polls; the others do not
    for name in ("text", "api", "stripped_params", "omitted_params", "finish"):
        assert getattr(results[OLD], name) == getattr(results[new_id], name), name
    assert results[new_id].model == new_id and results[new_id].text == ANSWER
