"""``live_check smoke`` (L0) on a fake model; the live path is refused before any call."""

from __future__ import annotations

import json

import pytest

from sketch2sim import config
from sketch2sim.optim.agents import _harness as h
from sketch2sim.optim.agents import live_check
from tests.optim.agents_guard import (
    ScriptedModel,
    no_live_llm,  # noqa: F401
    result,
)

pytestmark = pytest.mark.usefixtures("no_live_llm")

GOOD = {"status": "ok", "sum": 5, "half": None, "items": [{"name": "a", "value": 1}, {"name": "b", "value": 2}]}


def run(capsys, argv, call=None):
    code = live_check.main(argv, call=call)
    out = capsys.readouterr().out
    return code, json.loads(out)


def test_the_smoke_schema_is_strict():
    assert h.strict_schema_problems(live_check.SMOKE_SCHEMA) == []


def test_smoke_accepted_prints_the_outcome_and_the_pin_only(tmp_path, capsys):
    fake = ScriptedModel(GOOD)
    code, report = run(capsys, ["smoke", "--live", "--log-dir", str(tmp_path / "l0")], call=fake)
    assert code == 0 and report["source"] == "llm"
    assert report["verdict"].startswith("accepted on try 1")
    assert report["pin"]["effort"] == "high" and report["pin"]["max_output_tokens"] == 32000
    assert report["tries"][0]["tokens"]["total"] == 120
    assert "input_tokens" in report["tries"][0]["usage_fields"]
    text = json.dumps(report)
    assert live_check.SMOKE_USER not in text and live_check.SMOKE_SYSTEM not in text
    assert fake.calls[0]["json_schema"] == live_check.SMOKE_SCHEMA and fake.calls[0]["images_b64"] == ()


def test_smoke_with_a_stripped_schema_is_not_accepted(tmp_path, capsys):
    downgraded = result(GOOD, stripped=["text:json_schema->json_object"])
    fake = ScriptedModel(downgraded, downgraded, downgraded)
    code, report = run(capsys, ["smoke", "--live", "--log-dir", str(tmp_path / "l0")], call=fake)
    assert code == 1 and report["fallback_reason"] == "pin_not_kept"
    assert report["tries"][0]["stripped_params"] == ["text:json_schema->json_object"]


def test_smoke_with_a_wrong_answer_is_corrected_or_ends_in_the_fallback(tmp_path, capsys):
    wrong = {**GOOD, "sum": 6}
    code, report = run(capsys, ["smoke", "--live", "--log-dir", str(tmp_path / "a")],
                       call=ScriptedModel(wrong, GOOD))
    assert code == 0 and report["verdict"].startswith("accepted on try 2")
    code, report = run(capsys, ["smoke", "--live", "--log-dir", str(tmp_path / "b")],
                       call=ScriptedModel(wrong, wrong, wrong))
    assert code == 1 and report["fallback_reason"] == "rejected_3"


def test_without_live_the_plan_is_printed_and_nothing_is_called(tmp_path, capsys):
    code, plan = run(capsys, ["smoke", "--log-dir", str(tmp_path / "l0")])
    assert code == 0 and plan["live"] is False and plan["pin"]["deadline_s"] == 600.0
    assert any(h.LIVE_ENV in p for p in plan["would_refuse"])
    assert not (tmp_path / "l0").exists()


def test_a_live_smoke_is_refused_without_the_flag_the_key_or_a_short_client_limit(tmp_path, capsys, monkeypatch):
    log_dir = str(tmp_path / "l0")
    code, out = run(capsys, ["smoke", "--live", "--log-dir", log_dir])
    assert code == 2 and h.LIVE_ENV in out["refused"]
    monkeypatch.setenv(h.LIVE_ENV, "1")
    monkeypatch.setattr(config, "LLM_TIMEOUT", 3600.0)
    code, out = run(capsys, ["smoke", "--live", "--log-dir", log_dir])
    assert code == 2 and "S2S_LLM_TIMEOUT" in out["refused"]
    monkeypatch.setattr(config, "LLM_TIMEOUT", 600.0)
    monkeypatch.delenv("OPENAI_API_KEY")
    code, out = run(capsys, ["smoke", "--live", "--log-dir", log_dir])
    assert code == 2 and "no key" in out["refused"]
    assert not (tmp_path / "l0").exists()


def test_a_second_live_smoke_in_the_same_folder_needs_again(tmp_path, capsys, monkeypatch):
    log_dir = tmp_path / "l0"
    log_dir.mkdir()
    (log_dir / "L0_20261201T000000Z-abcdef.json").write_text(
        json.dumps({"format": h.RECORD_FORMAT, "agent": "L0", "call_id": "20261201T000000Z-abcdef",
                    "live": True, "started_utc": "2026-12-01T00:00:00Z"}),
        encoding="utf-8",
    )
    code, out = run(capsys, ["smoke", "--live", "--log-dir", str(log_dir)], call=ScriptedModel(GOOD))
    assert code == 2 and "--again" in out["refused"]
    code, out = run(capsys, ["smoke", "--live", "--again", "--log-dir", str(log_dir)], call=ScriptedModel(GOOD))
    assert code == 0
