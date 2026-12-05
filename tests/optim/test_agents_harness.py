"""The shared harness of the agents (stream B-S2, brief section 4 step 1; amendment 6,
B-S2 item 3). A fake model only: no test calls the model (``no_live_llm``)."""

from __future__ import annotations

import fnmatch
import inspect
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

from sketch2sim import config, llm
from sketch2sim.optim.agents import _harness as h
from sketch2sim.optim.agents import live_check
from sketch2sim.optim.agents._harness import (
    AgentContext,
    HarnessError,
    LiveCallRefused,
    PinMismatch,
    run_agent,
    strict_schema_problems,
    summarize,
)
from tests.optim.agents_guard import (
    DUMMY_KEY,
    ScriptedModel,
    no_live_llm,  # noqa: F401
    result,
)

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


def validate(answer):
    problems = []
    if answer["size"] <= 0:
        problems.append("size must be positive")
    if answer["size"] > 10:
        problems.append("size must be at most 10")
    return (answer["choice"], answer["size"]), problems


def fallback(reason):
    return ("fallback", reason)


def call(ctx, agent="A2", **kwargs):
    args = dict(
        agent=agent,
        ctx=ctx,
        system_prompt="You pick a side and a size.",
        user_prompt="Pick a side and a size between 0 and 10.",
        schema=SCHEMA,
        schema_name="pick",
        validate=validate,
        fallback=fallback,
    )
    args.update(kwargs)
    return run_agent(**args)


def lines(log_dir: Path):
    return [json.loads(x) for x in (log_dir / h.LOG_FILE).read_text(encoding="utf-8").splitlines()]


def record(log_dir: Path, outcome) -> dict:
    return json.loads((log_dir / f"{outcome.agent}_{outcome.call_id}.json").read_text(encoding="utf-8"))


@pytest.fixture
def log_dir(tmp_path: Path) -> Path:
    return tmp_path / "run" / "agents"


def test_accepted_on_try_1_writes_one_line_a_record_and_the_pin(log_dir):
    fake = ScriptedModel(GOOD)
    out = call(AgentContext(log_dir=log_dir, call=fake))
    assert out.source == "llm" and out.fallback_reason is None and out.tries == 1
    assert out.value == ("left", 2.0)
    assert out.errors == ((),)
    (line,) = lines(log_dir)
    assert set(h.TRY_FIELDS) == set(line)
    assert line["outcome"] == "accepted" and line["try"] == 1 and line["live"] is False
    assert line["call_id"] == out.call_id and line["agent"] == "A2"
    assert line["reasoning_effort"] == "medium" and line["deadline_s"] == 300.0  # A2's pin entry
    assert line["usage"]["input_tokens"] == 100
    rec = record(log_dir, out)
    assert rec["format"] == h.RECORD_FORMAT and rec["source"] == "llm" and rec["accepted_try"] == 1
    assert rec["answer"] == GOOD and rec["transcript"]["tries"][0]["answer_text"] == json.dumps(GOOD)
    assert rec["transcript"]["system_prompt"] == "You pick a side and a size."
    pin = h.read_pin(log_dir)
    entry = pin["agents"]["A2"]
    assert entry["effort"] == "medium" and entry["max_output_tokens"] == 32000
    assert entry["harness_version"] == h.HARNESS_VERSION and entry["live"] is False
    assert entry["first_call_id"] == out.call_id
    # the call itself carried the pin and the strict schema
    (sent,) = fake.calls
    assert sent["json_schema"] == SCHEMA and sent["schema_name"] == "pick"
    assert sent["reasoning_effort"] == "medium" and sent["max_output_tokens"] == 32000
    assert sent["images_b64"] == ()


def test_invalid_json_then_valid_is_accepted_on_try_2_with_the_errors_fed_back(log_dir):
    fake = ScriptedModel("this is not json {", GOOD)
    out = call(AgentContext(log_dir=log_dir, call=fake))
    assert out.source == "llm" and out.tries == 2
    first, second = lines(log_dir)
    assert first["outcome"] == "rejected" and "not valid JSON" in first["validation_errors"][0]
    assert second["outcome"] == "accepted" and second["try"] == 2
    prompt_2 = fake.calls[1]["user_prompt"]
    assert prompt_2.startswith("Pick a side and a size between 0 and 10.")
    assert "try 1 of 3" in prompt_2 and "not valid JSON" in prompt_2
    assert "this is not json {" in prompt_2  # the rejected answer is quoted back
    assert first["user_prompt_sha256"] != second["user_prompt_sha256"]


def _rejected_answer(chars: int) -> str:
    """A rejected answer (its size is above 10) whose JSON text is exactly ``chars`` long."""
    shell = json.dumps({"choice": "left", "size": 50.0, "note": ""})
    text = json.dumps({"choice": "left", "size": 50.0, "note": "x" * (chars - len(shell))})
    assert len(text) == chars
    return text


def test_a_rejected_answer_of_up_to_20000_characters_is_quoted_back_whole(log_dir):
    # amendment 22, 22.4, item 15: A1's answers reached 6107 characters, and 6000 cut them
    rejected = _rejected_answer(15000)
    fake = ScriptedModel(rejected, GOOD)
    out = call(AgentContext(log_dir=log_dir, call=fake))
    assert out.tries == 2 and out.source == "llm"
    prompt_2 = fake.calls[1]["user_prompt"]
    assert "size must be at most 10" in prompt_2
    assert rejected in prompt_2


def test_a_rejected_answer_longer_than_20000_characters_is_cut_at_20000(log_dir):
    rejected = _rejected_answer(25000)
    fake = ScriptedModel(rejected, GOOD)
    out = call(AgentContext(log_dir=log_dir, call=fake))
    assert out.tries == 2 and out.source == "llm"
    prompt_2 = fake.calls[1]["user_prompt"]
    assert rejected[:20000] in prompt_2
    assert rejected[:20001] not in prompt_2


def test_errors_of_try_n_appear_in_the_prompt_of_try_n_plus_1(log_dir):
    fake = ScriptedModel(
        {"choice": "left", "size": -1.0, "note": None},
        {"choice": "left", "size": 50.0, "note": None},
        GOOD,
    )
    out = call(AgentContext(log_dir=log_dir, call=fake))
    assert out.tries == 3 and out.source == "llm"
    assert out.errors == (("size must be positive",), ("size must be at most 10",), ())
    assert "size must be positive" in fake.calls[1]["user_prompt"]
    assert "size must be at most 10" in fake.calls[2]["user_prompt"]
    assert "size must be positive" not in fake.calls[2]["user_prompt"]  # only the last try's


def test_schema_valid_but_code_invalid_three_times_gives_the_fallback_rejected_3(log_dir):
    bad = {"choice": "right", "size": 99.0, "note": "too big"}
    fake = ScriptedModel(bad, bad, bad)
    out = call(AgentContext(log_dir=log_dir, call=fake))
    assert out.source == "fallback" and out.fallback_reason == "rejected_3"
    assert out.value == ("fallback", "rejected_3") and out.tries == 3
    assert [x["outcome"] for x in lines(log_dir)] == ["rejected"] * 3
    rec = record(log_dir, out)
    assert rec["source"] == "fallback" and rec["value"] == ["fallback", "rejected_3"]
    assert rec["try_outcomes"] == ["rejected"] * 3 and rec["answer"] is None


def test_a_schema_misfit_is_rejected_before_the_validator(log_dir):
    seen = []

    def spy(answer):
        seen.append(answer)
        return validate(answer)

    fake = ScriptedModel({"choice": "up", "size": 1.0, "note": None}, {"choice": "left", "size": 1.0}, GOOD)
    out = call(AgentContext(log_dir=log_dir, call=fake), validate=spy)
    assert out.source == "llm" and out.tries == 3 and seen == [GOOD]
    assert "not one of" in out.errors[0][0]
    assert "missing key 'note'" in out.errors[1][0]


def test_a_list_or_an_extra_key_is_rejected(log_dir):
    fake = ScriptedModel("[1, 2]", {**GOOD, "extra": 1}, GOOD)
    out = call(AgentContext(log_dir=log_dir, call=fake))
    assert out.tries == 3 and "one JSON object" in out.errors[0][0]
    assert "'extra' is not in the schema" in out.errors[1][0]


def test_llm_error_on_every_try_gives_the_fallback_llm_error(log_dir):
    fake = ScriptedModel(llm.LLMError("refused"), llm.LLMError("refused"), llm.LLMError("truncated"))
    out = call(AgentContext(log_dir=log_dir, call=fake))
    assert out.source == "fallback" and out.fallback_reason == "llm_error" and out.tries == 3
    got = lines(log_dir)
    assert [x["outcome"] for x in got] == ["llm_error"] * 3
    assert all(x["error_class"] == "LLMError" for x in got)
    assert "The call failed before an answer arrived" in fake.calls[1]["user_prompt"]


def test_every_exception_of_a_call_is_a_failed_try(log_dir):
    """Amendment 6, B-S2 item 3 (a): a missing key raises OSError in llm.py."""
    fake = ScriptedModel(OSError("OPENAI_API_KEY is not set"), RuntimeError("client"), GOOD)
    out = call(AgentContext(log_dir=log_dir, call=fake))
    assert out.source == "llm" and out.tries == 3
    assert [x["error_class"] for x in lines(log_dir)] == ["OSError", "RuntimeError", None]


@pytest.mark.parametrize("returned", [42, ["x"], SimpleNamespace(text="{}")], ids=["int", "list", "object"])
def test_a_value_that_is_not_an_llmresult_is_a_failed_try(log_dir, returned):
    """A value from the model layer that is neither an ``LLMResult`` nor None ends its try as
    ``llm_error``, as a returned None does, with the value's class as ``error_class`` and no new field
    (the advising session's message after Haochen's approval of about 02:07 UTC, item 4)."""
    fake = ScriptedModel(lambda _fake: returned, GOOD)
    out = call(AgentContext(log_dir=log_dir, call=fake))
    assert (out.source, out.tries) == ("llm", 2)
    first, second = lines(log_dir)
    name = type(returned).__name__
    assert (first["outcome"], first["error_class"], first["error_cause"]) == ("llm_error", name, None)
    assert first["validation_errors"] == [f"the model layer returned {name}, not an LLMResult"]
    assert (first["api"], first["usage"], first["llm_duration_s"], first["finish"]) == ("fake", {}, None, None)
    assert (first["stripped_params"], first["omitted_params"]) == ([], [])
    assert tuple(first) == h.TRY_FIELDS + ("error_cause",) and second["outcome"] == "accepted"
    assert f"The call failed before an answer arrived (the model layer returned {name}" in fake.calls[1]["user_prompt"]


def test_an_error_text_is_logged_without_anything_shaped_like_a_key(log_dir):
    fake = ScriptedModel(
        OSError(f"Incorrect API key provided: {DUMMY_KEY}1234 and Bearer abc.def"), GOOD
    )
    call(AgentContext(log_dir=log_dir, call=fake))
    text = (log_dir / h.LOG_FILE).read_text(encoding="utf-8")
    assert DUMMY_KEY not in text and "abc.def" not in text and "<redacted>" in text
    for path in log_dir.glob("*.json"):
        assert DUMMY_KEY not in path.read_text(encoding="utf-8")


def test_a_deadline_overrun_is_a_failed_try_and_ends_in_the_fallback(log_dir):
    fake = ScriptedModel()
    fake.script = [fake.block(GOOD), fake.block(GOOD), fake.block(GOOD)]
    try:
        out = call(AgentContext(log_dir=log_dir, call=fake, deadline_s=0.05))
    finally:
        fake.release.set()
    assert out.source == "fallback" and out.fallback_reason == "deadline" and out.tries == 3
    got = lines(log_dir)
    assert [x["outcome"] for x in got] == ["deadline"] * 3
    assert all(x["duration_s"] < 5 for x in got)
    assert "No answer arrived within 0.05 s" in fake.calls[1]["user_prompt"]


def test_a_late_answer_of_a_timed_out_try_is_not_used(log_dir):
    fake = ScriptedModel()
    fake.script = [fake.block({"choice": "right", "size": 3.0, "note": None}), GOOD]
    try:
        out = call(AgentContext(log_dir=log_dir, call=fake, deadline_s=0.05))
    finally:
        fake.release.set()
    assert out.source == "llm" and out.tries == 2 and out.value == ("left", 2.0)


def test_a_try_with_stripped_params_is_pin_not_kept(log_dir):
    """Amendment 6, B-S2 item 3 (d): a lowered effort or a downgraded schema."""
    downgraded = result(GOOD, stripped=["text:json_schema->json_object"])
    lowered = result(GOOD, stripped=["reasoning:high->medium"])
    fake = ScriptedModel(downgraded, lowered, downgraded)
    out = call(AgentContext(log_dir=log_dir, call=fake))
    assert out.source == "fallback" and out.fallback_reason == "pin_not_kept"
    got = lines(log_dir)
    assert [x["outcome"] for x in got] == ["pin_not_kept"] * 3
    assert got[1]["stripped_params"] == ["reasoning:high->medium"]


def test_a_stripped_try_then_a_clean_one_is_accepted(log_dir):
    fake = ScriptedModel(result(GOOD, stripped=["background"]), GOOD)
    out = call(AgentContext(log_dir=log_dir, call=fake))
    assert out.source == "llm" and out.tries == 2
    assert lines(log_dir)[1]["stripped_params"] == []


def test_a_validator_that_raises_is_a_rejected_try(log_dir):
    def broken(answer):
        raise KeyError("oops")

    fake = ScriptedModel(GOOD, GOOD, GOOD)
    out = call(AgentContext(log_dir=log_dir, call=fake), validate=broken)
    assert out.fallback_reason == "rejected_3"
    assert "the check in code failed: KeyError" in out.errors[0][0]


def test_the_pin_refuses_another_model_effort_or_cap_in_the_same_folder(log_dir):
    call(AgentContext(log_dir=log_dir, call=ScriptedModel(GOOD), model="model-a"))
    with pytest.raises(PinMismatch, match="model"):
        call(AgentContext(log_dir=log_dir, call=ScriptedModel(GOOD), model="model-b"))
    with pytest.raises(PinMismatch, match="effort"):
        call(AgentContext(log_dir=log_dir, call=ScriptedModel(GOOD), model="model-a", effort="high"))
    with pytest.raises(PinMismatch, match="max_output_tokens"):
        call(AgentContext(log_dir=log_dir, call=ScriptedModel(GOOD), model="model-a", max_output_tokens=10))
    # the same settings again are kept; another agent adds its own entry
    call(AgentContext(log_dir=log_dir, call=ScriptedModel(GOOD), model="model-a"))
    call(AgentContext(log_dir=log_dir, call=ScriptedModel(GOOD), model="model-a"), agent="A3")
    pin = h.read_pin(log_dir)
    assert set(pin["agents"]) == {"A2", "A3"}
    assert pin["agents"]["A3"]["effort"] == "high" and pin["agents"]["A3"]["deadline_s"] == 600.0


def test_a_refused_pin_makes_no_try(log_dir):
    h.AGENT_PIN  # noqa: B018 -- the table exists
    (log_dir).mkdir(parents=True)
    (log_dir / h.PIN_FILE).write_text(
        json.dumps({"format": h.PIN_FORMAT, "agents": {"A2": {"model": "other", "effort": "medium",
                    "max_output_tokens": 32000, "deadline_s": 300.0, "harness_version": h.HARNESS_VERSION,
                    "live": False}}}),
        encoding="utf-8",
    )
    fake = ScriptedModel(GOOD)
    with pytest.raises(PinMismatch):
        call(AgentContext(log_dir=log_dir, call=fake, model="mine"))
    assert fake.calls == [] and not (log_dir / h.LOG_FILE).exists()


def test_each_agent_has_its_own_pin_entry():
    assert h.pin_entry_for("A4").deadline_s == 120.0  # decision 9
    assert h.pin_entry_for("A2").deadline_s < h.pin_entry_for("A1").deadline_s
    other = h.pin_entry_for("reader")
    assert (other.effort, other.max_output_tokens, other.deadline_s) == (
        h.DEFAULT_EFFORT, h.DEFAULT_MAX_OUTPUT_TOKENS, h.DEFAULT_DEADLINE_S)


def test_under_pytest_a_call_without_a_fake_is_refused_before_any_network_use(log_dir, monkeypatch):
    monkeypatch.setenv(h.LIVE_ENV, "1")
    for live in (True, False):
        with pytest.raises(LiveCallRefused):
            call(AgentContext(log_dir=log_dir, live=live))
    assert not log_dir.exists()


def test_without_the_live_switches_the_fallback_is_llm_disabled(log_dir, monkeypatch):
    monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)  # as outside pytest
    out = call(AgentContext(log_dir=log_dir, live=False))
    assert out.source == "fallback" and out.fallback_reason == "llm_disabled" and out.tries == 0
    out = call(AgentContext(log_dir=log_dir, live=True))  # the flag is not set
    assert out.fallback_reason == "llm_disabled"
    assert not (log_dir / h.LOG_FILE).exists() and not (log_dir / h.PIN_FILE).exists()
    rec = record(log_dir, out)
    assert rec["mode"] == "disabled" and rec["tries"] == 0 and rec["value"] == ["fallback", "llm_disabled"]


def test_with_both_live_switches_the_call_goes_to_llm_complete(log_dir, monkeypatch):
    """Outside pytest, live and the flag: llm.complete is called (here the guard's
    refusal, which the harness logs as a failed try)."""
    monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)
    monkeypatch.setenv(h.LIVE_ENV, "1")
    fork_table_of_two_ids(monkeypatch)
    out = call(AgentContext(log_dir=log_dir, live=True))
    assert out.fallback_reason == "llm_error"
    got = lines(log_dir)
    assert all(x["live"] is True and x["requested_model"] == h.OPTIM_MODEL for x in got)
    assert all("live LLM call in a test" in x["validation_errors"][0] for x in got)
    assert h.read_pin(log_dir)["agents"]["A2"]["live"] is True


def test_a_live_call_naming_another_model_is_refused(log_dir, monkeypatch):
    monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)
    monkeypatch.setenv(h.LIVE_ENV, "1")
    fork_table_of_two_ids(monkeypatch)
    with pytest.raises(PinMismatch, match="no stream names another model"):
        call(AgentContext(log_dir=log_dir, live=True, model="another-model"))
    # an id of the fork's table is another model too
    with pytest.raises(PinMismatch, match="no stream names another model"):
        call(AgentContext(log_dir=log_dir, live=True, model="fork-model-2"))


def fork_table_of_two_ids(monkeypatch):
    """The fork's seven roles on two ids, as in Haochen's table of 5 December 2026 (amendment
    185): four on one id, three on another."""
    for name in ("DESCRIPTOR_MODEL", "EXTRACTOR_MODEL", "CONFIGURATION_MODEL", "FIXER_MODEL"):
        monkeypatch.setattr(config, name, "fork-model-1")
    for name in ("DESCRIPTION_VALIDATOR_MODEL", "BASIS_MODEL", "INSTANTIATION_MODEL"):
        monkeypatch.setattr(config, name, "fork-model-2")


def test_configured_model_is_optim_model_under_a_table_of_two_ids(monkeypatch):
    """Our agents keep the harness's one model when the fork's roles name two ids (amendment
    185): ``configured_model`` returns ``OPTIM_MODEL`` and reads no setting of the fork."""
    fork_table_of_two_ids(monkeypatch)
    assert len({m for role, m in config.model_table().items() if role != "embeddings"}) == 2
    assert h.configured_model() == "gpt-6.2-astra"
    assert h.OPTIM_MODEL == "gpt-6.2-astra"
    # nor does a table of one other id move it (the old rule returned that id)
    for name in ("DESCRIPTION_VALIDATOR_MODEL", "BASIS_MODEL", "INSTANTIATION_MODEL"):
        monkeypatch.setattr(config, name, "fork-model-1")
    assert h.configured_model() == h.OPTIM_MODEL


def test_only_the_reader_call_may_send_an_image(log_dir):
    fake = ScriptedModel(GOOD)
    out = call(AgentContext(log_dir=log_dir, call=fake), agent="reader", images_b64=("aGVsbG8=",))
    assert out.source == "llm" and fake.calls[0]["images_b64"] == ("aGVsbG8=",)
    assert lines(log_dir)[0]["n_images"] == 1
    for agent in ("A1", "A2", "A3", "A4", "filler"):
        with pytest.raises(HarnessError, match="rule 16"):
            call(AgentContext(log_dir=log_dir, call=ScriptedModel(GOOD)), agent=agent,
                 images_b64=("aGVsbG8=",))


def test_the_builder_sends_an_image_only_in_an_open_book_run(log_dir):
    """STRUCTURE.md section 9, switch 1; RULES.md rule 23."""
    fake = ScriptedModel(GOOD)
    out = call(AgentContext(log_dir=log_dir, call=fake, book="open"), agent="builder", images_b64=("aGVsbG8=",))
    assert out.source == "llm" and fake.calls[0]["images_b64"] == ("aGVsbG8=",)
    assert lines(log_dir)[0]["n_images"] == 1
    (record,) = [r for r in h.read_records(log_dir) if r["agent"] == "builder"]
    assert record["book"] == "open" and record["n_images"] == 1
    for book in (None, "closed"):
        with pytest.raises(HarnessError, match="rule 23"):
            call(AgentContext(log_dir=log_dir, call=ScriptedModel(GOOD), book=book), agent="builder",
                 images_b64=("aGVsbG8=",))
    for agent in ("basis", "reviewer", "A1", "A2", "A3", "A4"):  # open book opens nothing else
        with pytest.raises(HarnessError, match="rule 16"):
            call(AgentContext(log_dir=log_dir, call=ScriptedModel(GOOD), book="open"), agent=agent,
                 images_b64=("aGVsbG8=",))
    with pytest.raises(HarnessError, match="book must be one of"):
        call(AgentContext(log_dir=log_dir, call=ScriptedModel(GOOD), book="half"), agent="builder")


def test_the_calls_of_a1_to_a3_carry_no_image(log_dir):
    for agent in ("A1", "A2", "A3"):
        fake = ScriptedModel(GOOD)
        call(AgentContext(log_dir=log_dir, call=fake), agent=agent)
        assert fake.calls[0]["images_b64"] == ()
    assert {x["n_images"] for x in lines(log_dir)} == {0}


def test_a_schema_that_is_not_strict_is_refused_before_any_call(log_dir):
    fake = ScriptedModel(GOOD)
    loose = {**SCHEMA, "required": ["choice"]}
    with pytest.raises(HarnessError, match="not strict"):
        call(AgentContext(log_dir=log_dir, call=fake), schema=loose)
    assert fake.calls == []


def test_strict_schema_problems_flags_required_and_additional_properties():
    assert strict_schema_problems(SCHEMA) == []
    no_required = {k: v for k, v in SCHEMA.items() if k != "required"}
    assert any("required" in p for p in strict_schema_problems(no_required))
    partial = {**SCHEMA, "required": ["choice", "size"]}
    assert any("not in 'required': note" in p for p in strict_schema_problems(partial))
    open_object = {k: v for k, v in SCHEMA.items() if k != "additionalProperties"}
    assert any("additionalProperties" in p for p in strict_schema_problems(open_object))
    nested = {
        "type": "object",
        "properties": {"items": {"type": "array", "items": {"type": "object", "properties": {"a": {"type": "number"}}}}},
        "required": ["items"],
        "additionalProperties": False,
    }
    found = strict_schema_problems(nested)
    assert any(p.startswith("$.items[]") and "required" in p for p in found)
    assert any(p.startswith("$.items[]") and "additionalProperties" in p for p in found)
    assert any("root" in p for p in strict_schema_problems({"type": "array", "items": {"type": "number"}}))
    assert any("strict subset: minLength" in p for p in strict_schema_problems(
        {**SCHEMA, "properties": {**SCHEMA["properties"], "choice": {"type": "string", "minLength": 1}}}))


def test_record_outcome_adds_the_action_outcome(log_dir):
    out = call(AgentContext(log_dir=log_dir, call=ScriptedModel(GOOD)), agent="A4")
    ctx = AgentContext(log_dir=log_dir)
    h.record_outcome(ctx, out.call_id, {"applied": True, "action": "restart"})
    h.record_outcome(ctx, out.call_id, {"outcome": "reopened"})
    rec = record(log_dir, out)
    assert rec["action_outcome"]["outcome"] == "reopened"
    assert [x.get("action") for x in rec["action_outcomes"]] == ["restart", None]
    with pytest.raises(FileNotFoundError):
        h.record_outcome(ctx, "no-such-call", {})


def test_summarize_counts_calls_tries_fallbacks_tokens_and_latency(log_dir, monkeypatch):
    bad = {"choice": "left", "size": 99.0, "note": None}
    call(AgentContext(log_dir=log_dir, call=ScriptedModel(GOOD)), agent="A1")
    call(AgentContext(log_dir=log_dir, call=ScriptedModel(bad, GOOD)), agent="A2")
    call(AgentContext(log_dir=log_dir, call=ScriptedModel(bad, bad, bad)), agent="A3")
    call(AgentContext(log_dir=log_dir, call=ScriptedModel(llm.LLMError("x"), bad, GOOD)), agent="A3")
    monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)
    call(AgentContext(log_dir=log_dir, live=False), agent="A4")
    summary = summarize(log_dir)
    a = summary["agents"]
    assert a["A1"]["calls"] == 1 and a["A1"]["tries"] == 1 and a["A1"]["accepted_on_try"] == {"1": 1, "2": 0, "3": 0}
    assert a["A2"]["accepted_on_try"]["2"] == 1 and a["A2"]["outcomes"]["rejected"] == 1
    assert a["A3"]["calls"] == 2 and a["A3"]["tries"] == 6 and a["A3"]["fallbacks"]["rejected_3"] == 1
    assert a["A3"]["accepted_on_try"]["3"] == 1 and a["A3"]["source_llm"] == 1
    assert a["A3"]["outcomes"]["llm_error"] == 1
    assert a["A4"]["calls"] == 0 and a["A4"]["records"] == 1 and a["A4"]["fallbacks"]["llm_disabled"] == 1
    # tokens: 100 in, 20 out, 8 reasoning, 120 total per answered try; the LLMError try has none
    assert a["A1"]["tokens"] == {"input": 100, "output": 20, "reasoning": 8, "total": 120}
    assert a["A3"]["tokens"]["total"] == 5 * 120
    assert a["A1"]["latency_s"]["median"] is not None and a["A1"]["latency_s"]["max"] >= a["A1"]["latency_s"]["median"]
    assert summary["totals"]["calls"] == 4 and summary["totals"]["tries"] == 1 + 2 + 3 + 3
    assert summary["totals"]["fallbacks"] == 2 and summary["unreadable_lines"] == 0


def test_usage_tokens_reads_both_apis():
    assert h.usage_tokens({"prompt_tokens": 5, "completion_tokens": 7,
                           "completion_tokens_details": {"reasoning_tokens": 3}}) == {
        "input": 5, "output": 7, "reasoning": 3, "total": 12}
    assert h.usage_tokens({}) == {"input": 0, "output": 0, "reasoning": 0, "total": 0}


def test_a_bad_agent_name_is_refused(log_dir):
    with pytest.raises(HarnessError):
        call(AgentContext(log_dir=log_dir, call=ScriptedModel(GOOD)), agent="../A1")


# -- a call's wall budget (the review of 2 Dec, finding 2) ----------------------------------


class StepClock:
    """A fake clock for the budget: each reading is ``step`` seconds after the last."""

    def __init__(self, step):
        self.now, self.step = 0.0, step

    def __call__(self):
        value, self.now = self.now, self.now + self.step
        return value


BAD = {"choice": "left", "size": -1.0, "note": None}


def test_a_try_that_cannot_end_inside_the_budget_is_not_started(log_dir, monkeypatch):
    monkeypatch.setattr(h, "_clock", StepClock(100.0))  # 100 s pass before try 2 is weighed
    ctx = AgentContext(log_dir=log_dir, call=ScriptedModel(BAD, GOOD), deadline_s=60.0)
    out = call(ctx, budget_s=120.0)
    assert (out.source, out.fallback_reason, out.tries) == ("fallback", "deadline", 1)
    assert out.value == ("fallback", "deadline")
    rec = record(log_dir, out)
    assert rec["budget"] == {"budget_s": 120.0, "stopped": True} and rec["tries"] == 1
    assert len(lines(log_dir)) == 1  # the one try is logged; the call record is written


def test_a_budget_that_fits_changes_nothing(log_dir, monkeypatch):
    monkeypatch.setattr(h, "_clock", StepClock(1.0))
    out = call(AgentContext(log_dir=log_dir, call=ScriptedModel(BAD, GOOD), deadline_s=60.0), budget_s=600.0)
    assert (out.source, out.tries) == ("llm", 2)
    assert record(log_dir, out)["budget"] == {"budget_s": 600.0, "stopped": False}


def test_without_a_budget_the_record_has_no_budget_field(log_dir):
    out = call(AgentContext(log_dir=log_dir, call=ScriptedModel(GOOD)))
    assert "budget" not in record(log_dir, out)


@pytest.mark.parametrize("budget", [0, -5.0, True, "600"])
def test_a_budget_that_is_not_a_positive_number_is_refused(log_dir, budget):
    with pytest.raises(HarnessError, match="budget_s"):
        call(AgentContext(log_dir=log_dir, call=ScriptedModel(GOOD)), budget_s=budget)


def test_an_agent_error_record_names_its_book_and_no_image(log_dir):
    call_id = h.record_agent_error(AgentContext(log_dir=log_dir, book="closed"), "reviewer", ValueError("x"), [])
    data = json.loads((log_dir / f"reviewer_{call_id}.json").read_text(encoding="utf-8"))
    assert (data["book"], data["n_images"], data["fallback_reason"]) == ("closed", 0, "agent_error")


def test_the_guard_blocks_the_model_layer():
    with pytest.raises(AssertionError, match="live LLM call in a test"):
        llm.complete("m", None, "u")
    with pytest.raises(AssertionError, match="live LLM call in a test"):
        llm.chat("m", None, "u")
    with pytest.raises(AssertionError, match="live LLM call in a test"):
        llm.get_client()


# -- the answered model and the response id: agents/llm_answers.jsonl (amendment 57, 57.5) ------

REAL_COMPLETE = llm.complete  # the fork's own, taken at import (the guard replaces it in each test)
REPO_ROOT = Path(__file__).resolve().parents[2]
LAYER = ("_invoke_with_param_fallback", "_wait_for_background_response")
RESPONSE = SimpleNamespace(model="model-z-2026-01-01", id="resp_1")
TOO_BIG = {"choice": "left", "size": 20.0, "note": None}


@pytest.fixture(autouse=True)
def _layer_left_as_found(monkeypatch):
    """Each test of this file leaves the two functions of the model layer that the answers'
    wrappers wrap as it found them: monkeypatch puts back what it found."""
    for name in LAYER:
        monkeypatch.setattr(llm, name, getattr(llm, name))


def as_live(monkeypatch, complete=None):
    """Both live switches, as outside pytest, under a fork table of two ids;
    ``complete`` stands in for ``llm.complete``."""
    monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)
    monkeypatch.setenv(h.LIVE_ENV, "1")
    fork_table_of_two_ids(monkeypatch)
    if complete is not None:
        monkeypatch.setattr(llm, "complete", complete)


def layer_stand_ins(monkeypatch):
    """Stand-ins for the layer's two functions that see the response object, so that no test
    wraps the fork's own: the first returns what its ``call`` returns; the second returns its
    ``client`` argument, where the stand-in of ``complete`` passes the final response."""

    def invoke(call, kwargs, model):
        return call(**kwargs), []

    def wait(client, response, model, log_label, started):
        return client

    monkeypatch.setattr(llm, "_invoke_with_param_fallback", invoke)
    monkeypatch.setattr(llm, "_wait_for_background_response", wait)
    return invoke, wait


def step(create=None, final=None, answer=GOOD, error=None, before=None):
    """One try of ``through_layer``: ``create`` is the response of the create call (None: the
    try never reaches the layer), ``final`` the polled final response (background mode),
    ``error`` an exception raised after the layer, ``before`` a callable run first."""
    return SimpleNamespace(create=create, final=final, answer=answer, error=error, before=before)


def through_layer(*steps):
    """A stand-in for ``llm.complete``: each try passes its response objects through the
    layer's two functions in the order of ``complete``, then answers or raises."""
    queue, lock = list(steps), threading.Lock()

    def complete(model, system_prompt, user_prompt, **kwargs):
        with lock:
            item = queue.pop(0)
        if item.before is not None:
            item.before()
        if item.create is not None:
            raw, _ = llm._invoke_with_param_fallback(lambda **_: item.create, {}, model)
            if item.final is not None:
                llm._wait_for_background_response(item.final, raw, model, None, 0.0)
        if item.error is not None:
            raise item.error
        return result(item.answer, model=model)

    return complete


def answers(log_dir: Path):
    path = log_dir / "llm_answers.jsonl"
    if not path.exists():
        return []
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()]


def answer_line(out, attempt, model, response_id):
    return {"call_id": out.call_id, "try": attempt, "answered_model": model, "response_id": response_id}


class Watched:
    """A response object that records each attribute read of ``model`` and ``id``."""

    def __init__(self, **values):
        self.values, self.read = values, []

    def __getattr__(self, name):
        self.read.append(name)
        if name in self.values:
            return self.values[name]
        raise AttributeError(name)


class Unreadable:
    """A response object whose model cannot be read."""

    id = "resp_u"

    @property
    def model(self):
        raise RuntimeError("no model here")


def test_the_answers_file_its_fields_and_the_two_functions_of_the_layer():
    assert h.ANSWERS_FILE == "llm_answers.jsonl" and h.ANSWERS_FILE != h.LOG_FILE
    assert not fnmatch.fnmatch(h.ANSWERS_FILE, "*.json")  # the prompt audit reads llm_calls.jsonl and agents/*.json
    assert h.ANSWER_FIELDS == ("call_id", "try", "answered_model", "response_id")
    assert not {"answered_model", "response_id"} & set(h.TRY_FIELDS)
    assert (h.HARNESS_VERSION, h.RECORD_FORMAT) == ("b-s2-1", "b-s2-agent-record-1")  # pins kept (57.5, item 7)
    assert h.ANSWER_WRAPPED == LAYER
    assert list(inspect.signature(llm._invoke_with_param_fallback).parameters) == ["call", "kwargs", "model"]
    assert list(inspect.signature(llm._wait_for_background_response).parameters) == [
        "client", "response", "model", "log_label", "started"]


def test_the_wrappers_are_not_put_in_place_at_import():
    """A fresh process that imports every module of the agents' package finds the layer's two
    functions as the fork has them."""
    code = (
        "import importlib, pkgutil\n"
        "import sketch2sim.optim.agents as package\n"
        "for module in pkgutil.iter_modules(package.__path__):\n"
        "    importlib.import_module(f'sketch2sim.optim.agents.{module.name}')\n"
        "from sketch2sim import llm\n"
        "from sketch2sim.optim.agents import _harness as h\n"
        "print(h.answer_wrappers_in_place(), [getattr(llm, n).__qualname__ for n in h.ANSWER_WRAPPED])\n"
    )
    env = {**os.environ, "PYTHONPATH": str(REPO_ROOT)}
    done = subprocess.run([sys.executable, "-c", code], cwd=REPO_ROOT, env=env, capture_output=True,
                          text=True, timeout=120, check=False)
    assert done.returncode == 0, done.stderr[-2000:]
    assert done.stdout.strip() == "False ['_invoke_with_param_fallback', '_wait_for_background_response']"


def test_the_wrappers_go_in_place_at_the_first_live_try_and_not_by_a_fake_call(tmp_path, monkeypatch):
    invoke, wait = layer_stand_ins(monkeypatch)
    assert not h.answer_wrappers_in_place()
    fake_dir = tmp_path / "fake" / "agents"
    call(AgentContext(log_dir=fake_dir, call=ScriptedModel(GOOD)))
    assert not h.answer_wrappers_in_place()
    assert not (fake_dir / "llm_answers.jsonl").exists()  # a fake call writes no line
    as_live(monkeypatch, through_layer(step(RESPONSE)))
    live_dir = tmp_path / "live" / "agents"
    out = call(AgentContext(log_dir=live_dir, live=True))
    assert out.source == "llm" and h.answer_wrappers_in_place()
    assert llm._invoke_with_param_fallback.__wrapped__ is invoke
    assert llm._wait_for_background_response.__wrapped__ is wait
    assert answers(live_dir) == [answer_line(out, 1, "model-z-2026-01-01", "resp_1")]


def test_the_harness_puts_its_wrappers_back_at_each_live_try(log_dir, monkeypatch):
    layer_stand_ins(monkeypatch)
    as_live(monkeypatch, through_layer(step(RESPONSE), step(SimpleNamespace(model="model-y", id="resp_2"))))
    first = call(AgentContext(log_dir=log_dir, live=True))
    layer_stand_ins(monkeypatch)  # the layer's functions are put back, as AnsweredModel's exit does
    assert not h.answer_wrappers_in_place()
    second = call(AgentContext(log_dir=log_dir, live=True))
    assert h.answer_wrappers_in_place()
    assert answers(log_dir) == [answer_line(first, 1, "model-z-2026-01-01", "resp_1"),
                                answer_line(second, 1, "model-y", "resp_2")]


def test_a_wrapper_returns_and_raises_what_the_wrapped_function_does(monkeypatch):
    pair, final, error, seen = (RESPONSE, ["reasoning"]), SimpleNamespace(model="m-final"), RuntimeError("boom"), []

    def invoke(call, kwargs, model):
        seen.append((call, kwargs, model))
        if model == "raise":
            raise error
        return pair

    def wait(client, response, model, log_label, started):
        seen.append((client, response, model, log_label, started))
        if model == "raise":
            raise error
        return final

    monkeypatch.setattr(llm, "_invoke_with_param_fallback", invoke)
    monkeypatch.setattr(llm, "_wait_for_background_response", wait)
    h._ensure_answer_wrappers()  # as at a live try
    assert h.answer_wrappers_in_place()
    a_call, a_kwargs = object(), {"k": 1}
    assert llm._invoke_with_param_fallback(a_call, a_kwargs, "m") is pair
    assert seen[-1][0] is a_call and seen[-1][1] is a_kwargs and seen[-1][2] == "m"
    assert llm._invoke_with_param_fallback(call=a_call, kwargs=a_kwargs, model="m") is pair
    assert llm._wait_for_background_response(a_call, RESPONSE, "m", "label", 1.5) is final
    assert seen[-1] == (a_call, RESPONSE, "m", "label", 1.5)
    with pytest.raises(RuntimeError) as raised:
        llm._invoke_with_param_fallback(a_call, a_kwargs, "raise")
    assert raised.value is error
    with pytest.raises(RuntimeError) as raised:
        llm._wait_for_background_response(a_call, RESPONSE, "raise", None, 0.0)
    assert raised.value is error


def test_a_thread_with_no_open_slot_is_left_alone(log_dir, monkeypatch):
    layer_stand_ins(monkeypatch)
    h._ensure_answer_wrappers()
    response = Watched(model="model-w", id="resp_w")
    assert llm._invoke_with_param_fallback(lambda **_: response, {}, "m")[0] is response
    assert llm._wait_for_background_response(response, response, "m", None, 0.0) is response
    assert response.read == []  # no try runs in this thread: the response is not read
    watched = Watched(model="model-w", id="resp_w")
    as_live(monkeypatch, through_layer(step(watched)))
    out = call(AgentContext(log_dir=log_dir, live=True))
    assert watched.read == ["model", "id"]
    assert answers(log_dir) == [answer_line(out, 1, "model-w", "resp_w")]


def test_each_try_opens_its_slot_empty(log_dir, monkeypatch):
    layer_stand_ins(monkeypatch)
    as_live(monkeypatch, through_layer(step(RESPONSE, answer=TOO_BIG), step(None)))
    out = call(AgentContext(log_dir=log_dir, live=True))
    assert out.source == "llm" and out.tries == 2
    assert answers(log_dir) == [answer_line(out, 1, "model-z-2026-01-01", "resp_1"), answer_line(out, 2, None, None)]


def test_a_capture_that_raises_leaves_the_call_as_it_was(tmp_path, monkeypatch):
    layer_stand_ins(monkeypatch)
    as_live(monkeypatch, through_layer(step(Unreadable()), step(RESPONSE)))
    first_dir, second_dir = tmp_path / "a" / "agents", tmp_path / "b" / "agents"
    first = call(AgentContext(log_dir=first_dir, live=True))

    def broken(response):
        raise RuntimeError("the capture failed")

    monkeypatch.setattr(h, "_note_answer", broken)
    second = call(AgentContext(log_dir=second_dir, live=True))
    for out, folder in ((first, first_dir), (second, second_dir)):
        assert out.source == "llm" and out.value == ("left", 2.0) and out.tries == 1
        (line,) = lines(folder)
        assert set(line) == set(h.TRY_FIELDS) and line["outcome"] == "accepted" and line["validation_errors"] == []
        assert record(folder, out)["source"] == "llm"
    assert answers(first_dir) == [answer_line(first, 1, None, "resp_u")]  # the field that can be read is kept
    assert answers(second_dir) == [answer_line(second, 1, None, None)]


def test_a_failed_write_of_the_answers_file_leaves_the_call_as_it_was(log_dir, monkeypatch, capsys):
    layer_stand_ins(monkeypatch)
    as_live(monkeypatch, through_layer(step(RESPONSE)))
    append = h._append_line

    def refuse_answers(path, payload):
        if Path(path).name == "llm_answers.jsonl":
            raise OSError("disk full")
        append(path, payload)

    monkeypatch.setattr(h, "_append_line", refuse_answers)
    out = call(AgentContext(log_dir=log_dir, live=True))
    assert out.source == "llm" and out.value == ("left", 2.0)
    (line,) = lines(log_dir)
    assert line["outcome"] == "accepted" and set(line) == set(h.TRY_FIELDS)
    assert record(log_dir, out)["source"] == "llm"
    assert not (log_dir / "llm_answers.jsonl").exists()
    assert "llm_answers.jsonl not written: OSError" in capsys.readouterr().err


def test_the_answers_line_is_written_under_the_lock_after_the_line_of_llm_calls(log_dir, monkeypatch):
    layer_stand_ins(monkeypatch)
    as_live(monkeypatch, through_layer(step(RESPONSE, answer=TOO_BIG), step(RESPONSE)))
    append, order = h._append_line, []

    def watched_append(path, payload):
        order.append((Path(path).name, h._write_lock.locked()))
        append(path, payload)

    monkeypatch.setattr(h, "_append_line", watched_append)
    call(AgentContext(log_dir=log_dir, live=True))
    assert order == [("llm_calls.jsonl", True), ("llm_answers.jsonl", True)] * 2


def test_the_answered_model_and_the_response_id_reach_their_own_file(log_dir, monkeypatch):
    layer_stand_ins(monkeypatch)
    as_live(monkeypatch, through_layer(step(RESPONSE)))
    out = call(AgentContext(log_dir=log_dir, live=True))
    (line,) = answers(log_dir)
    assert line == answer_line(out, 1, "model-z-2026-01-01", "resp_1")
    assert list(line) == list(h.ANSWER_FIELDS)
    (calls_line,) = lines(log_dir)
    assert set(calls_line) == set(h.TRY_FIELDS)  # the lines of llm_calls.jsonl keep their keys
    for path in [log_dir / h.LOG_FILE, *log_dir.glob("*.json")]:  # what the prompt audit reads
        text = path.read_text(encoding="utf-8")
        assert "resp_1" not in text and "model-z-2026-01-01" not in text, path.name


def test_in_background_mode_the_id_of_the_create_call_and_the_model_of_the_final_response(log_dir, monkeypatch):
    layer_stand_ins(monkeypatch)
    create = SimpleNamespace(model="model-z", id="resp_bg", status="queued")
    final = SimpleNamespace(model="model-z-2026-01-01", status="completed")  # no id here
    as_live(monkeypatch, through_layer(step(create, final)))
    out = call(AgentContext(log_dir=log_dir, live=True))
    assert answers(log_dir) == [answer_line(out, 1, "model-z-2026-01-01", "resp_bg")]


def test_without_a_response_object_both_fields_are_null(log_dir, monkeypatch):
    """An error before the layer, a deadline and a try that never reaches the layer: each try
    gets its line, with both fields null. The late response of the timed-out try goes into
    that try's own slot and into no line."""
    layer_stand_ins(monkeypatch)
    release, late = threading.Event(), Watched(model="model-late", id="resp_late")
    as_live(monkeypatch, through_layer(
        step(None, error=llm.LLMError("connection refused")),
        step(late, before=lambda: release.wait(10)),
        step(None),
    ))
    try:
        out = call(AgentContext(log_dir=log_dir, live=True, deadline_s=0.2))
    finally:
        release.set()
    assert [x["outcome"] for x in lines(log_dir)] == ["llm_error", "deadline", "accepted"]
    deadline = time.monotonic() + 10
    while late.read != ["model", "id"] and time.monotonic() < deadline:
        time.sleep(0.01)
    assert late.read == ["model", "id"]  # the late response was read, into the timed-out try's slot
    assert answers(log_dir) == [answer_line(out, n, None, None) for n in (1, 2, 3)]


def test_a_try_that_fails_after_a_response_came_back_keeps_both_fields(log_dir, monkeypatch):
    layer_stand_ins(monkeypatch)
    as_live(monkeypatch, through_layer(step(RESPONSE, error=llm.LLMError("the model refused")),
                                       step(SimpleNamespace(model="model-y", id="resp_2"))))
    out = call(AgentContext(log_dir=log_dir, live=True))
    assert [x["outcome"] for x in lines(log_dir)] == ["llm_error", "accepted"]
    assert answers(log_dir) == [answer_line(out, 1, "model-z-2026-01-01", "resp_1"),
                                answer_line(out, 2, "model-y", "resp_2")]


def test_two_calls_in_two_threads_keep_their_own_values(tmp_path, monkeypatch):
    layer_stand_ins(monkeypatch)
    both_created = threading.Barrier(2, timeout=10)
    responses = {
        "Call L.": (SimpleNamespace(model="model-l", id="resp_l"), SimpleNamespace(model="model-l-final")),
        "Call R.": (SimpleNamespace(model="model-r", id="resp_r"), SimpleNamespace(model="model-r-final")),
    }

    def complete(model, system_prompt, user_prompt, **kwargs):
        create, final = responses[user_prompt]
        raw, _ = llm._invoke_with_param_fallback(lambda **_: create, {}, model)
        both_created.wait()  # each thread has noted its create call before either polls
        llm._wait_for_background_response(final, raw, model, None, 0.0)
        return result(GOOD, model=model)

    as_live(monkeypatch, complete)
    outs, errors = {}, []

    def run(prompt):
        try:
            outs[prompt] = call(AgentContext(log_dir=tmp_path / prompt[5] / "agents", live=True), user_prompt=prompt)
        except BaseException as error:  # noqa: BLE001 - shown by the assert below
            errors.append(error)

    threads = [threading.Thread(target=run, args=(prompt,)) for prompt in responses]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(30)
    assert errors == []
    assert answers(tmp_path / "L" / "agents") == [answer_line(outs["Call L."], 1, "model-l-final", "resp_l")]
    assert answers(tmp_path / "R" / "agents") == [answer_line(outs["Call R."], 1, "model-r-final", "resp_r")]


@pytest.mark.parametrize("earlier_call", [False, True])
def test_a_call_while_answered_model_is_in_place_and_a_later_call_after_its_block(log_dir, monkeypatch, earlier_call):
    """L0's AnsweredModel wraps the same two functions for one block and puts back what it
    found. The harness's wrappers work inside the block and again after it, whether or not
    they were in place when the block began."""
    layer_stand_ins(monkeypatch)
    steps = [step(SimpleNamespace(model="model-0", id="resp_0"))] if earlier_call else []
    steps += [step(SimpleNamespace(model="model-1", id="resp_1"), SimpleNamespace(model="model-1-final")),
              step(SimpleNamespace(model="model-2", id="resp_2"))]
    as_live(monkeypatch, through_layer(*steps))
    outs = [call(AgentContext(log_dir=log_dir, live=True))] if earlier_call else []
    with live_check.AnsweredModel() as answered:
        outs.append(call(AgentContext(log_dir=log_dir, live=True)))
    assert answered.ids == ["model-1", "model-1-final"]
    outs.append(call(AgentContext(log_dir=log_dir, live=True)))
    assert h.answer_wrappers_in_place()
    expected = [("model-0", "resp_0")] if earlier_call else []
    expected += [("model-1-final", "resp_1"), ("model-2", "resp_2")]
    assert answers(log_dir) == [answer_line(out, 1, m, r) for out, (m, r) in zip(outs, expected)]


def fake_response(**values):
    """A response object of the Responses API as the fork's ``complete`` reads it."""
    base = {"output_text": json.dumps(GOOD), "status": "completed", "incomplete_details": None,
            "output": [], "usage": None, "error": None}
    return SimpleNamespace(**{**base, **values})


@pytest.mark.parametrize("api, background", [("responses", False), ("responses", True), ("chat", False)])
def test_through_the_forks_own_complete_with_a_stand_in_client(log_dir, monkeypatch, api, background):
    """The fork's own ``llm.complete`` passes its response objects through the two wrapped
    functions, on both APIs and in background mode (a stand-in client: nothing leaves the
    process)."""
    deleted = []
    final = fake_response(id="resp_real", model="model-z-2026-01-01")
    create = fake_response(id="resp_real", model="model-z", status="queued", output_text="") if background else final
    chat_answer = SimpleNamespace(
        id="chatcmpl_real", model="model-z-2026-01-01", usage=None,
        choices=[SimpleNamespace(message=SimpleNamespace(content=json.dumps(GOOD), refusal=None),
                                 finish_reason="stop")],
    )
    client = SimpleNamespace(
        responses=SimpleNamespace(create=lambda **_: create, retrieve=lambda response_id: final,
                                  delete=deleted.append, cancel=lambda response_id: None),
        chat=SimpleNamespace(completions=SimpleNamespace(create=lambda **_: chat_answer)),
    )
    as_live(monkeypatch, REAL_COMPLETE)
    monkeypatch.setattr(llm, "get_client", lambda: client)
    monkeypatch.setattr(llm, "_call_log_path", None)
    monkeypatch.setattr(config, "OPENAI_API_MODE", api)
    monkeypatch.setattr(config, "LLM_BACKGROUND", background)
    monkeypatch.setattr(config, "OPENAI_STORE", False)
    monkeypatch.setattr(config, "LLM_POLL_INTERVAL", 0.0)
    out = call(AgentContext(log_dir=log_dir, live=True))
    assert out.source == "llm" and out.value == ("left", 2.0)
    response_id = "chatcmpl_real" if api == "chat" else "resp_real"
    assert answers(log_dir) == [answer_line(out, 1, "model-z-2026-01-01", response_id)]
    assert deleted == (["resp_real"] if background else [])
    (line,) = lines(log_dir)
    assert set(line) == set(h.TRY_FIELDS) and line["api"] == api
