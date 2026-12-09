from __future__ import annotations

import json
import threading
from collections.abc import Callable, Iterable
from typing import Any

import pytest

from sketch2sim import llm
from sketch2sim.optim.agents import _harness

DUMMY_KEY = "sk-test-offline-agents"


def refuse_live_llm(*args: Any, **kwargs: Any) -> Any:
    raise AssertionError("live LLM call in a test")


def refuse_real_wait(seconds: float) -> None:
    raise AssertionError(f"a real wait of {seconds:g} s in a test: replace _harness._sleep")


@pytest.fixture
def no_live_llm(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(llm, "complete", refuse_live_llm)
    monkeypatch.setattr(llm, "chat", refuse_live_llm)
    monkeypatch.setattr(llm, "get_client", refuse_live_llm)
    monkeypatch.setattr(_harness, "_sleep", refuse_real_wait)
    monkeypatch.setenv("OPENAI_API_KEY", DUMMY_KEY)
    monkeypatch.delenv("S2S_OPTIM_LIVE_LLM", raising=False)
    yield


def result(
    text: str | dict,
    *,
    usage: dict | None = None,
    stripped: Iterable[str] = (),
    omitted: Iterable[str] = ("temperature",),
    model: str = "fake-model",
    finish: str = "completed",
    duration_s: float = 0.01,
) -> llm.LLMResult:
    """An ``LLMResult`` as the fork's model layer returns it (a dict becomes JSON text)."""
    return llm.LLMResult(
        text=json.dumps(text) if isinstance(text, dict) else text,
        model=model,
        api="responses",
        usage=usage if usage is not None else {"input_tokens": 100, "output_tokens": 20, "total_tokens": 120,
                                                 "output_tokens_details": {"reasoning_tokens": 8}},
        stripped_params=list(stripped),
        omitted_params=list(omitted),
        finish=finish,
        duration_s=duration_s,
    )


class ScriptedModel:
    """A fake ``llm.complete``: one script item per try, every call recorded."""

    def __init__(self, *script: Any):
        self.script = list(script)
        self.calls: list[dict[str, Any]] = []
        self.release = threading.Event()  # for items that block until the test ends

    def __call__(self, model, system_prompt, user_prompt, **kwargs) -> llm.LLMResult:
        self.calls.append(
            {"model": model, "system_prompt": system_prompt, "user_prompt": user_prompt, **kwargs}
        )
        if not self.script:
            raise AssertionError("the scripted model has no answer left")
        item = self.script.pop(0)
        if isinstance(item, BaseException):
            raise item
        if isinstance(item, type) and issubclass(item, BaseException):
            raise item("scripted failure")
        if callable(item) and not isinstance(item, llm.LLMResult):
            item = item(self)
        if isinstance(item, (str, dict)):
            return result(item, model=model)
        return item

    def block(self, then: Any) -> Callable[[ScriptedModel], Any]:
        """A script item that waits until ``release`` is set (past any deadline of a
        test), then answers ``then``."""

        def waiter(fake: ScriptedModel) -> Any:
            fake.release.wait(10.0)
            return result(then) if isinstance(then, (str, dict)) else then

        return waiter
