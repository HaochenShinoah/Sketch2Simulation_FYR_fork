"""The shared harness of the agents (stream B-S2, brief section 4 step 1; amendment 6,
B-S2 item 3). A fake model only: no test calls the model (``no_live_llm``)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from sketch2sim import config, llm
from sketch2sim.optim.agents import _harness as h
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
    for name in ("DESCRIPTOR_MODEL", "DESCRIPTION_VALIDATOR_MODEL", "EXTRACTOR_MODEL", "BASIS_MODEL",
                 "INSTANTIATION_MODEL", "CONFIGURATION_MODEL", "FIXER_MODEL"):
        monkeypatch.setattr(config, name, "configured-model")
    out = call(AgentContext(log_dir=log_dir, live=True))
    assert out.fallback_reason == "llm_error"
    got = lines(log_dir)
    assert all(x["live"] is True and x["requested_model"] == "configured-model" for x in got)
    assert all("live LLM call in a test" in x["validation_errors"][0] for x in got)
    assert h.read_pin(log_dir)["agents"]["A2"]["live"] is True


def test_a_live_call_naming_another_model_is_refused(log_dir, monkeypatch):
    monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)
    monkeypatch.setenv(h.LIVE_ENV, "1")
    for name in ("DESCRIPTOR_MODEL", "DESCRIPTION_VALIDATOR_MODEL", "EXTRACTOR_MODEL", "BASIS_MODEL",
                 "INSTANTIATION_MODEL", "CONFIGURATION_MODEL", "FIXER_MODEL"):
        monkeypatch.setattr(config, name, "configured-model")
    with pytest.raises(PinMismatch, match="no stream names another model"):
        call(AgentContext(log_dir=log_dir, live=True, model="another-model"))


def test_the_configured_model_must_be_one(monkeypatch):
    for name in ("DESCRIPTOR_MODEL", "DESCRIPTION_VALIDATOR_MODEL", "EXTRACTOR_MODEL", "BASIS_MODEL",
                 "INSTANTIATION_MODEL", "CONFIGURATION_MODEL", "FIXER_MODEL"):
        monkeypatch.setattr(config, name, "m1")
    assert h.configured_model() == "m1"
    monkeypatch.setattr(config, "FIXER_MODEL", "m2")
    with pytest.raises(PinMismatch, match="one model"):
        h.configured_model()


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
