"""The harness's waits after a connection error, and the cause of a try's error (amendment 140, 140.6,
item 2 (3); the advising session's message of about 01:42 UTC on Sat 5 Dec, item 2 (a) to (d);
Haochen's approval of about 02:07 UTC and amendment 146: the table ``CONNECTION_WAITS_S``, with
120 s and 240 s for A1, A2 and A3 and no wait for any other agent).

No real sleep and no network: the harness's clock and sleep are replaced (``FakeTime``), and the
calls are scripted; the guard ``no_live_llm`` refuses a real wait in a test that does not replace
the sleep. The connection errors are the SDK's own classes, raised as the SDK raises them
(``raise APIConnectionError(request=request) from err``, with ``err`` an exception of the SDK's
transport module: ``httpx2`` in openai 3.x, ``httpx`` before)."""

from __future__ import annotations

import json
import time
from pathlib import Path

import pytest

from sketch2sim import llm
from sketch2sim.optim.agents import _harness as h
from sketch2sim.optim.agents._harness import AgentContext, HarnessError, run_agent
from tests.optim.agents_guard import (
    DUMMY_KEY,
    ScriptedModel,
    no_live_llm,  # noqa: F401
    result,
)

openai = pytest.importorskip("openai")
_sdk_errors = pytest.importorskip("openai._exceptions")
transport = getattr(_sdk_errors, "httpx2", None) or getattr(_sdk_errors, "httpx")
"""The transport module that the installed SDK imports: its exceptions are the causes it keeps."""

pytestmark = pytest.mark.usefixtures("no_live_llm")

SCHEMA = {
    "type": "object",
    "properties": {
        "choice": {"type": "string", "enum": ["left", "right"]},
        "size": {"type": "number"},
        "note": {"type": ["string", "null"]},
    },
    "required": ["choice", "size", "note"],
    "additionalProperties": False,
}
GOOD = {"choice": "left", "size": 2.0, "note": None}
BAD = {"choice": "left", "size": -1.0, "note": None}
USER = "Pick a side and a size between 0 and 10."
REQUEST = transport.Request("POST", "https://api.example.invalid/v1/responses")
NAME_LOOKUP = "[Errno 11001] getaddrinfo failed"
TABLE = (120.0, 240.0)
WAITING = ("A1", "A2", "A3")
NOT_WAITING = ("A4", "basis", "reviewer", "builder", "reader")


def validate(answer):
    problems = []
    if answer["size"] <= 0:
        problems.append("size must be positive")
    return (answer["choice"], answer["size"]), problems


def fallback(reason):
    return ("fallback", reason)


def call(ctx, **kwargs):
    args = dict(
        agent="A2",
        ctx=ctx,
        system_prompt="You pick a side and a size.",
        user_prompt=USER,
        schema=SCHEMA,
        schema_name="pick",
        validate=validate,
        fallback=fallback,
    )
    args.update(kwargs)
    return run_agent(**args)


def lines(log_dir: Path) -> list[dict]:
    return [json.loads(x) for x in (log_dir / h.LOG_FILE).read_text(encoding="utf-8").splitlines()]


def record_text(log_dir: Path, outcome) -> str:
    return (log_dir / f"{outcome.agent}_{outcome.call_id}.json").read_text(encoding="utf-8")


def _raised(error: BaseException, cause: BaseException) -> BaseException:
    """``error`` as ``raise error from cause`` leaves it (the SDK's ``_base_client``)."""
    try:
        raise error from cause
    except type(error) as raised:
        return raised


def connection_error(text: str = NAME_LOOKUP):
    """The SDK's error of a transport failure that is not a timeout, with the transport's exception as its cause."""
    return _raised(openai.APIConnectionError(request=REQUEST), transport.ConnectError(text))


def timeout_error():
    """The SDK's timeout, a subclass of ``APIConnectionError`` with a class name of its own."""
    return _raised(openai.APITimeoutError(request=REQUEST), transport.ConnectTimeout("timed out"))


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


class TimeOf:
    """The ``time`` module as the harness sees it, with ``monotonic`` read from a ``FakeTime``."""

    def __init__(self, fake: FakeTime):
        self._fake = fake

    def monotonic(self) -> float:
        return self._fake.now

    def __getattr__(self, name: str):
        return getattr(time, name)


@pytest.fixture
def log_dir(tmp_path: Path) -> Path:
    return tmp_path / "run" / "agents"


@pytest.fixture
def fake_time(monkeypatch) -> FakeTime:
    fake = FakeTime()
    monkeypatch.setattr(h, "_clock", fake.clock)
    monkeypatch.setattr(h, "_sleep", fake.sleep)
    return fake


# -- the table: A1, A2 and A3 wait; no other agent does ------------------------------------------


def test_the_table_gives_a1_a2_and_a3_their_waits_and_no_other_agent_any():
    assert dict(h.CONNECTION_WAITS_S) == {agent: TABLE for agent in WAITING}
    assert all(h._connection_waits(waits) == waits for waits in h.CONNECTION_WAITS_S.values())
    assert not set(NOT_WAITING) & set(h.CONNECTION_WAITS_S)
    assert {"CONNECTION_ERROR_CLASS", "CONNECTION_WAITS_S", "LINE_EXTRA_FIELDS"} <= set(h.__all__)
    assert (h.CONNECTION_ERROR_CLASS, h.LINE_EXTRA_FIELDS) == ("APIConnectionError", ("wait_before_s", "error_cause"))


def test_a_real_wait_in_a_test_is_refused_by_the_guard(log_dir):
    fake = ScriptedModel(connection_error(), GOOD)
    with pytest.raises(AssertionError, match="a real wait of 120 s in a test"):
        call(AgentContext(log_dir=log_dir, call=fake))
    assert len(fake.calls) == 1  # the try after the wait was not made


@pytest.mark.parametrize("kwargs", [{}, {"connection_waits_s": None}], ids=["left_out", "None"])
@pytest.mark.parametrize("agent", WAITING)
def test_a1_a2_and_a3_wait_by_the_table_and_send_the_same_message(log_dir, fake_time, agent, kwargs):
    fake = ScriptedModel(connection_error(), connection_error(), GOOD)
    out = call(AgentContext(log_dir=log_dir, call=fake), agent=agent, **kwargs)
    assert (out.source, out.fallback_reason, out.tries) == ("llm", None, 3)
    assert fake_time.slept == [120.0, 240.0]
    assert [c["user_prompt"] for c in fake.calls] == [USER] * 3  # no feedback block
    got = lines(log_dir)
    assert [x["agent"] for x in got] == [agent] * 3
    assert [x.get("wait_before_s") for x in got] == [None, 120.0, 240.0]
    assert len({x["user_prompt_sha256"] for x in got}) == 1
    assert tuple(got[0]) == h.TRY_FIELDS + ("error_cause",)
    assert tuple(got[1]) == h.TRY_FIELDS + ("wait_before_s", "error_cause")
    assert tuple(got[2]) == h.TRY_FIELDS + ("wait_before_s",)
    text = record_text(log_dir, out)
    assert "wait_before_s" not in text and "error_cause" not in text  # the call record keeps its keys


@pytest.mark.parametrize("agent", NOT_WAITING)
def test_an_agent_without_an_entry_never_waits(log_dir, fake_time, agent):
    fake = ScriptedModel(connection_error(), connection_error(), connection_error())
    out = call(AgentContext(log_dir=log_dir, call=fake), agent=agent)
    assert (out.source, out.fallback_reason, out.tries) == ("fallback", "llm_error", 3)
    assert fake_time.slept == []
    for n, sent in enumerate(fake.calls[1:], start=1):
        assert f"try {n} of 3" in sent["user_prompt"]
        assert "The call failed before an answer arrived (APIConnectionError: Connection error.)" in sent["user_prompt"]
    assert all(tuple(x) == h.TRY_FIELDS + ("error_cause",) for x in lines(log_dir))


# -- (c) the cause of a try's error -------------------------------------------------------------


def test_a_connection_errors_line_holds_its_cause(log_dir, fake_time):
    fake = ScriptedModel(connection_error(), GOOD)
    out = call(AgentContext(log_dir=log_dir, call=fake), agent="A4")
    assert (out.source, out.tries) == ("llm", 2)
    first, second = lines(log_dir)
    assert (first["outcome"], first["error_class"]) == ("llm_error", "APIConnectionError")
    assert first["error_cause"] == {"class": "ConnectError", "text": NAME_LOOKUP}
    assert tuple(first) == h.TRY_FIELDS + ("error_cause",)
    assert tuple(second) == h.TRY_FIELDS  # the accepted try's line is what it was


def test_an_error_without_a_cause_holds_error_cause_null(log_dir, fake_time):
    fake = ScriptedModel(OSError("OPENAI_API_KEY is not set"), lambda _fake: None, GOOD)
    call(AgentContext(log_dir=log_dir, call=fake))
    got = lines(log_dir)
    assert [x["error_class"] for x in got] == ["OSError", "NoneType", None]
    assert [x.get("error_cause", "absent") for x in got] == [None, None, "absent"]
    assert fake_time.slept == []


def test_the_cause_text_holds_no_key_no_header_value_and_no_query(log_dir, fake_time):
    text = (
        f"connect to https://proxy.example.invalid/v1/responses?api_key={DUMMY_KEY}1234&x=1 failed; "
        f"Authorization: Bearer abc.def; OpenAI-Organization: org-secret; key {DUMMY_KEY}5678"
    )
    fake = ScriptedModel(connection_error(text), GOOD)
    call(AgentContext(log_dir=log_dir, call=fake))
    cause = lines(log_dir)[0]["error_cause"]
    assert cause["class"] == "ConnectError"
    assert "https://proxy.example.invalid/v1/responses?<redacted>" in cause["text"]
    for secret in (DUMMY_KEY, "abc.def", "org-secret", "x=1", "Bearer"):
        assert secret not in cause["text"], secret
    for path in [log_dir / h.LOG_FILE, *log_dir.glob("*.json")]:
        assert DUMMY_KEY not in path.read_text(encoding="utf-8"), path.name


# -- (a) and (b) the waits, the message sent again, the budget and the duration ----------------------


def test_the_resent_message_is_the_one_of_the_try_before_with_its_feedback(log_dir, fake_time):
    fake = ScriptedModel(BAD, connection_error(), GOOD)
    out = call(AgentContext(log_dir=log_dir, call=fake))
    assert (out.source, out.tries) == ("llm", 3)
    assert fake_time.slept == [120.0]  # after the connection error only
    first, second, third = (c["user_prompt"] for c in fake.calls)
    assert first == USER and "size must be positive" in second and third == second
    assert [x.get("wait_before_s") for x in lines(log_dir)] == [None, None, 120.0]


@pytest.mark.parametrize(
    "schedule, slept, written",
    [([30], [30.0, 30.0], [None, 30.0, 30.0]), ((0,), [], [None, 0.0, 0.0])],
)
def test_past_the_schedules_end_its_last_wait_comes_again(log_dir, fake_time, schedule, slept, written):
    fake = ScriptedModel(connection_error(), connection_error(), GOOD)
    out = call(AgentContext(log_dir=log_dir, call=fake), connection_waits_s=schedule)
    assert (out.source, out.tries) == ("llm", 3)
    assert fake_time.slept == slept
    assert [x.get("wait_before_s") for x in lines(log_dir)] == written
    assert [c["user_prompt"] for c in fake.calls] == [USER] * 3


@pytest.mark.parametrize(
    "kwargs, deadline_s, budget, tries, slept",
    [
        ({"connection_waits_s": (100.0,)}, 60.0, 150.0, 1, []),
        ({"connection_waits_s": (100.0,)}, 60.0, 200.0, 2, [100.0]),
        ({}, None, 500.0, 2, [120.0]),
    ],
    ids=["no_room_for_the_first_wait", "room_for_one_wait", "the_table_and_A2s_pin"],
)
def test_a_wait_is_counted_in_the_budget(log_dir, fake_time, kwargs, deadline_s, budget, tries, slept):
    """With waits of 100 s and a deadline of 60 s, try 2 needs 0 + 100 + 60 s: it does not fit 150 s,
    and is not started, with no wait made; it fits 200 s, and try 3 needs 100 + 100 + 60 s, which does
    not. With A2's table and its pinned deadline of 300 s, try 2 needs 0 + 120 + 300 s, which fits
    500 s, and try 3 needs 120 + 240 + 300 s, which does not."""
    fake = ScriptedModel(connection_error(), connection_error(), GOOD)
    out = call(AgentContext(log_dir=log_dir, call=fake, deadline_s=deadline_s), budget_s=budget, **kwargs)
    assert (out.source, out.fallback_reason, out.tries) == ("fallback", "deadline", tries)
    assert out.value == ("fallback", "deadline")
    assert fake_time.slept == slept
    rec = json.loads(record_text(log_dir, out))
    assert rec["budget"] == {"budget_s": budget, "stopped": True} and rec["tries"] == tries
    assert len(lines(log_dir)) == tries


def test_with_an_empty_schedule_the_same_budget_starts_every_try(log_dir, fake_time):
    fake = ScriptedModel(connection_error(), connection_error(), connection_error())
    out = call(AgentContext(log_dir=log_dir, call=fake, deadline_s=60.0), budget_s=150.0, connection_waits_s=())
    assert (out.source, out.fallback_reason, out.tries) == ("fallback", "llm_error", 3)
    assert fake_time.slept == []


def test_the_wait_is_no_part_of_the_trys_duration(log_dir, fake_time, monkeypatch):
    monkeypatch.setattr(h, "time", TimeOf(fake_time))  # the try's own clock reads the fake time too
    fake = ScriptedModel(connection_error(), GOOD)
    out = call(AgentContext(log_dir=log_dir, call=fake))
    assert (out.source, out.tries) == ("llm", 2) and fake_time.slept == [120.0]
    first, second = lines(log_dir)
    assert second["wait_before_s"] == 120.0
    assert (first["duration_s"], second["duration_s"]) == (0.0, 0.0)  # 120.0 if the wait were in the try


# -- every other outcome keeps its path, with A2's waits in force -------------------------------------


@pytest.mark.parametrize(
    "first, feedback, deadline_s",
    [
        (BAD, "size must be positive", None),
        (llm.LLMError("truncated"), "The call failed before an answer arrived (LLMError", None),
        ("timeout", "The call failed before an answer arrived (APITimeoutError", None),
        (OSError("no key file"), "The call failed before an answer arrived (OSError", None),
        (result(GOOD, stripped=["reasoning:high->medium"]), "did not keep the pinned settings", None),
        ("blocked", "No answer arrived within 0.05 s", 0.05),
    ],
    ids=["rejected", "LLMError", "APITimeoutError", "OSError", "pin_not_kept", "deadline"],
)
def test_every_other_outcome_keeps_its_path(log_dir, fake_time, first, feedback, deadline_s):
    fake = ScriptedModel()
    if first == "timeout":
        first = timeout_error()
    elif first == "blocked":
        first = fake.block(GOOD)
    fake.script = [first, GOOD]
    try:
        out = call(AgentContext(log_dir=log_dir, call=fake, deadline_s=deadline_s))
    finally:
        fake.release.set()
    assert (out.source, out.tries) == ("llm", 2)
    assert fake_time.slept == []
    second = fake.calls[1]["user_prompt"]
    assert second.startswith(USER) and second != USER and feedback in second
    assert all("wait_before_s" not in x for x in lines(log_dir))


# -- an empty schedule: the behaviour before the waits ----------------------------------------------


@pytest.mark.parametrize("empty", [(), []], ids=["tuple", "list"])
def test_with_an_empty_schedule_a_connection_error_takes_the_path_it_took_before(log_dir, fake_time, empty):
    fake = ScriptedModel(connection_error(), connection_error(), connection_error())
    out = call(AgentContext(log_dir=log_dir, call=fake), connection_waits_s=empty)
    assert (out.source, out.fallback_reason, out.tries) == ("fallback", "llm_error", 3)
    assert fake_time.slept == []
    for n, sent in enumerate(fake.calls[1:], start=1):
        assert f"try {n} of 3" in sent["user_prompt"]
        assert "The call failed before an answer arrived (APIConnectionError: Connection error.)" in sent["user_prompt"]
    got = lines(log_dir)
    assert all(tuple(x) == h.TRY_FIELDS + ("error_cause",) for x in got)  # the one new key, on error lines only
    text = record_text(log_dir, out)
    assert "error_cause" not in text and "wait_before_s" not in text  # the call record keeps its keys


@pytest.mark.parametrize("schedule", [[-1.0], [True], ["60"], [float("nan")], [float("inf")], "60", 60])
def test_a_schedule_that_is_not_seconds_is_refused_before_any_try(log_dir, schedule):
    fake = ScriptedModel(GOOD)
    with pytest.raises(HarnessError, match="connection_waits_s"):
        call(AgentContext(log_dir=log_dir, call=fake), connection_waits_s=schedule)
    assert fake.calls == [] and not (log_dir / h.LOG_FILE).exists()
