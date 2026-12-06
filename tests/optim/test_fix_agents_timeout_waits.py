"""FIX-AGENTS, task 1: a request timeout of the transport gets the waits of a connection error.

The fault (a search of record, amendment 203): the last agent call (A3) got three request timeouts
in a row while the network path to the model's host was down, took its fallback, and the run ended
not of record. The harness waited 120 s and 240 s only after the class ``APIConnectionError``,
matched by name, so its subclass ``APITimeoutError`` (the SDK's error of a transport timeout, for
example a connect timeout after the SDK's own retries) got no wait. The mend: such a timeout gets
the same waits for A1, A2 and A3, and the try after it sends the same message again; the deadline
per try, the number of tries and the record's fields stay as they were.

No real sleep and no network: the harness's clock and sleep are replaced, and the calls are
scripted. The errors are the SDK's own classes, raised as the SDK raises them
(``raise APITimeoutError(request=request) from err``, with ``err`` an exception of the SDK's
transport module). Every value here is made up for the test; no case is read."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from sketch2sim import llm
from sketch2sim.optim.agents import _harness as h
from sketch2sim.optim.agents._harness import AgentContext, run_agent
from tests.optim.agents_guard import ScriptedModel, no_live_llm  # noqa: F401

openai = pytest.importorskip("openai")
_sdk_errors = pytest.importorskip("openai._exceptions")
transport = getattr(_sdk_errors, "httpx2", None) or getattr(_sdk_errors, "httpx")

pytestmark = pytest.mark.usefixtures("no_live_llm")

SCHEMA = {
    "type": "object",
    "properties": {"side": {"type": "string", "enum": ["up", "down"]}, "count": {"type": "integer"}},
    "required": ["side", "count"],
    "additionalProperties": False,
}
GOOD = {"side": "up", "count": 3}
USER = "Pick a side and a count from 1 to 9."
REQUEST = transport.Request("POST", "https://api.example.invalid/v1/responses")
TIMED_OUT = "timed out"
WAITING = ("A1", "A2", "A3")
NOT_WAITING = ("A4", "basis", "reviewer", "builder", "reader")


def validate(answer):
    problems = [] if 1 <= answer["count"] <= 9 else ["count must lie from 1 to 9"]
    return (answer["side"], answer["count"]), problems


def fallback(reason):
    return ("fallback", reason)


def call(ctx, **kwargs):
    args = dict(
        agent="A3",
        ctx=ctx,
        system_prompt="You pick a side and a count.",
        user_prompt=USER,
        schema=SCHEMA,
        schema_name="side_count",
        validate=validate,
        fallback=fallback,
    )
    args.update(kwargs)
    return run_agent(**args)


def lines(log_dir: Path) -> list[dict]:
    return [json.loads(x) for x in (log_dir / h.LOG_FILE).read_text(encoding="utf-8").splitlines()]


def record(log_dir: Path, outcome) -> dict:
    return json.loads((log_dir / f"{outcome.agent}_{outcome.call_id}.json").read_text(encoding="utf-8"))


def _raised(error: BaseException, cause: BaseException) -> BaseException:
    try:
        raise error from cause
    except type(error) as raised:
        return raised


def timeout_error() -> BaseException:
    """The SDK's request timeout, as its base client raises it after a transport timeout."""
    return _raised(openai.APITimeoutError(request=REQUEST), transport.ConnectTimeout(TIMED_OUT))


def connection_error() -> BaseException:
    """The SDK's error of a transport failure that is not a timeout."""
    return _raised(openai.APIConnectionError(request=REQUEST), transport.ConnectError("name lookup failed"))


class FakeTime:
    """The harness's clock and sleep: the clock moves only when the harness sleeps."""

    def __init__(self):
        self.now = 0.0
        self.slept: list[float] = []

    def clock(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.slept.append(seconds)
        self.now += seconds


@pytest.fixture
def log_dir(tmp_path: Path) -> Path:
    return tmp_path / "run" / "agents"


@pytest.fixture
def fake_time(monkeypatch) -> FakeTime:
    fake = FakeTime()
    monkeypatch.setattr(h, "_clock", fake.clock)
    monkeypatch.setattr(h, "_sleep", fake.sleep)
    return fake


# -- the mend: a request timeout of the transport waits as a connection error does -------------------


@pytest.mark.parametrize("agent", WAITING)
def test_a1_a2_and_a3_wait_by_the_table_after_a_request_timeout(log_dir, fake_time, agent):
    fake = ScriptedModel(timeout_error(), timeout_error(), GOOD)
    out = call(AgentContext(log_dir=log_dir, call=fake), agent=agent)
    assert (out.source, out.fallback_reason, out.tries) == ("llm", None, 3)
    assert fake_time.slept == list(h.CONNECTION_WAITS_S[agent]) == [120.0, 240.0]
    assert [c["user_prompt"] for c in fake.calls] == [USER] * 3  # the same message, no feedback block
    got = lines(log_dir)
    assert [x["error_class"] for x in got] == ["APITimeoutError", "APITimeoutError", None]
    assert [x.get("wait_before_s") for x in got] == [None, 120.0, 240.0]
    assert got[0]["error_cause"] == {"class": "ConnectTimeout", "text": TIMED_OUT}


def test_three_request_timeouts_wait_twice_and_end_in_the_fallback_as_before(log_dir, fake_time):
    """The run of record's case: three tries, each a request timeout. The deadline per try, the
    number of tries, the fallback's reason and the record's keys stay as they were; only the two
    waits come between the tries, and the message is sent again unchanged."""
    fake = ScriptedModel(timeout_error(), timeout_error(), timeout_error())
    out = call(AgentContext(log_dir=log_dir, call=fake))
    assert (out.source, out.fallback_reason, out.tries) == ("fallback", "llm_error", h.MAX_TRIES)
    assert out.value == ("fallback", "llm_error")
    assert fake_time.slept == [120.0, 240.0]
    assert [c["user_prompt"] for c in fake.calls] == [USER] * 3
    got = lines(log_dir)
    assert [x["deadline_s"] for x in got] == [h.AGENT_PIN["A3"].deadline_s] * 3
    assert [x["outcome"] for x in got] == ["llm_error"] * 3
    assert tuple(got[0]) == h.TRY_FIELDS + ("error_cause",)
    assert tuple(got[1]) == tuple(got[2]) == h.TRY_FIELDS + ("wait_before_s", "error_cause")
    kept = record(log_dir, out)
    assert (kept["source"], kept["fallback_reason"], kept["tries"]) == ("fallback", "llm_error", 3)
    text = json.dumps(kept)
    assert "wait_before_s" not in text and "error_cause" not in text  # the call record keeps its keys


@pytest.mark.parametrize(
    "first, second",
    [(connection_error, timeout_error), (timeout_error, connection_error)],
    ids=["connection_then_timeout", "timeout_then_connection"],
)
def test_a_timeout_and_a_connection_error_take_one_schedule(log_dir, fake_time, first, second):
    fake = ScriptedModel(first(), second(), GOOD)
    out = call(AgentContext(log_dir=log_dir, call=fake), agent="A1")
    assert (out.source, out.tries) == ("llm", 3)
    assert fake_time.slept == [120.0, 240.0]
    assert [c["user_prompt"] for c in fake.calls] == [USER] * 3


@pytest.mark.parametrize(
    "budget, tries, slept",
    [(150.0, 1, []), (200.0, 2, [100.0])],
    ids=["no_room_for_the_wait", "room_for_one_wait"],
)
def test_a_timeouts_wait_is_counted_in_the_budget(log_dir, fake_time, budget, tries, slept):
    """With a wait of 100 s and a deadline of 60 s, try 2 needs 0 + 100 + 60 s: it does not fit
    150 s and is not started; it fits 200 s, and try 3 needs 100 + 100 + 60 s, which does not."""
    fake = ScriptedModel(timeout_error(), timeout_error(), GOOD)
    out = call(
        AgentContext(log_dir=log_dir, call=fake, deadline_s=60.0),
        agent="A2", budget_s=budget, connection_waits_s=(100.0,),
    )
    assert (out.source, out.fallback_reason, out.tries) == ("fallback", "deadline", tries)
    assert fake_time.slept == slept
    assert record(log_dir, out)["budget"] == {"budget_s": budget, "stopped": True}


def test_the_classes_that_wait_are_named_and_the_connection_class_is_kept():
    assert h.WAIT_ERROR_CLASSES == ("APIConnectionError", "APITimeoutError")
    assert (h.CONNECTION_ERROR_CLASS, h.TIMEOUT_ERROR_CLASS) == h.WAIT_ERROR_CLASSES
    assert {"CONNECTION_ERROR_CLASS", "TIMEOUT_ERROR_CLASS", "WAIT_ERROR_CLASSES"} <= set(h.__all__)
    sdk = {cls.__name__ for cls in openai.APITimeoutError.__mro__}
    assert set(h.WAIT_ERROR_CLASSES) <= sdk  # the SDK's own names, the timeout under the connection error


# -- what does not change ----------------------------------------------------------------------------


@pytest.mark.parametrize("agent", NOT_WAITING)
def test_an_agent_without_an_entry_never_waits_after_a_timeout(log_dir, fake_time, agent):
    fake = ScriptedModel(timeout_error(), timeout_error(), timeout_error())
    out = call(AgentContext(log_dir=log_dir, call=fake), agent=agent)
    assert (out.source, out.fallback_reason, out.tries) == ("fallback", "llm_error", 3)
    assert fake_time.slept == []
    for n, sent in enumerate(fake.calls[1:], start=1):
        assert f"try {n} of 3" in sent["user_prompt"]
        assert "The call failed before an answer arrived (APITimeoutError" in sent["user_prompt"]
    assert all("wait_before_s" not in x for x in lines(log_dir))


def test_with_an_empty_schedule_a_timeout_takes_the_path_it_took_before(log_dir, fake_time):
    fake = ScriptedModel(timeout_error(), GOOD)
    out = call(AgentContext(log_dir=log_dir, call=fake), connection_waits_s=())
    assert (out.source, out.tries) == ("llm", 2)
    assert fake_time.slept == []
    assert "The call failed before an answer arrived (APITimeoutError" in fake.calls[1]["user_prompt"]


@pytest.mark.parametrize(
    "error",
    [
        lambda: _raised(llm.LLMError("could not poll the response"), timeout_error()),
        lambda: TimeoutError("a timeout that is not the SDK's"),
    ],
    ids=["LLMError_caused_by_a_timeout", "builtin_TimeoutError"],
)
def test_only_the_sdks_own_classes_wait(log_dir, fake_time, error):
    """The class of the try's error decides, as before: an error of the model layer that only
    carries a timeout as its cause, or a timeout that is not the SDK's, keeps the feedback path."""
    fake = ScriptedModel(error(), GOOD)
    out = call(AgentContext(log_dir=log_dir, call=fake))
    assert (out.source, out.tries) == ("llm", 2)
    assert fake_time.slept == []
    assert fake.calls[1]["user_prompt"] != USER
