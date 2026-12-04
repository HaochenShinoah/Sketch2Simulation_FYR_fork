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


def stable_text(report):
    """The report without its time stamps and paths (the call id holds the clock time, the
    folders a temporary path), so that a search for a made-up value finds only a leak."""
    kept = {k: v for k, v in report.items() if k not in ("call_id", "run_folder", "variables_json", "log_dir")}
    kept["tries"] = [{k: v for k, v in t.items() if k != "duration_s"} for t in report.get("tries", [])]
    return json.dumps(kept)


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


# -- the agents' checks (a1, a2, a3) on made-up stored folders --------------------------------

from tests.optim import test_agents_a1 as t_a1  # noqa: E402
from tests.optim import test_agents_a3 as t_a3  # noqa: E402


def a1_answer_without_rows():
    answer = t_a1.good_answer()
    for v in answer["variables"]:
        v.update({"handbook_row": None, "class": "guess"})
    return answer


def made_up_a1(tmp_path, capsys):
    base = t_a1.write_base(tmp_path / "base")
    skeleton = tmp_path / "skeleton.json"
    skeleton.write_text(json.dumps(t_a1.skeleton()), encoding="utf-8")
    run_folder = tmp_path / "check_a1"
    code, report = run(capsys, ["a1", "--live", "--run-folder", str(run_folder), "--base", str(base),
                                "--skeleton", str(skeleton)], call=ScriptedModel(a1_answer_without_rows()))
    return code, report, run_folder


def test_live_check_a1_writes_variables_and_prints_no_value_of_the_case(tmp_path, capsys):
    code, report, run_folder = made_up_a1(tmp_path, capsys)
    assert code == 0 and report["source"] == "llm" and report["kept"] == 4 and report["structural"] == 1
    assert "variables[].lower" in report["answer_fields"] and report["tries"][0]["n_problems"] == 0
    assert (run_folder / "variables.json").is_file() and (run_folder / "agents" / "a1_input.json").is_file()
    text = stable_text(report)
    for leak in ("HX1_T", "150", "S2", "COL-1"):
        assert leak not in text


def test_live_check_a2_reads_a_stored_search_folder(tmp_path, capsys):
    _, _, a1_folder = made_up_a1(tmp_path, capsys)
    search = tmp_path / "stored_search"
    search.mkdir()
    (search / "variables.json").write_bytes((a1_folder / "variables.json").read_bytes())
    searched = ["HX1_T", "FL1_P", "TEE1_split", "FEED_ratio"]
    screening = {
        "r": 4, "metrics_used": ["capex_MUSD", "opex_MUSD_y"], "metrics_skipped": {"purity": "pinned"},
        "ranges": {"capex_MUSD": 2.0, "opex_MUSD_y": 1.0},
        "variables": {v: {"effects_survived": 4, "mu_star": {"capex_MUSD": 0.1 * (i + 1)},
                          "normalized_mu_star": {"capex_MUSD": 0.05 * (i + 1), "opex_MUSD_y": 0.02},
                          "score": 0.05 * (i + 1), "kept": True} for i, v in enumerate(searched)},
        "trajectories": [[1, 2, 3, 4, 5]] * 4,
    }
    (search / "screening.json").write_text(json.dumps(screening), encoding="utf-8")
    before = sorted(p.name for p in search.iterdir())
    answer = {"active_variables": searched, "log_variables": [], "reason": "All four stay at d of four."}
    code, report = run(capsys, ["a2", "--live", "--run-folder", str(tmp_path / "check_a2"),
                                "--search-folder", str(search)], call=ScriptedModel(answer))
    assert code == 0 and report["source"] == "llm" and report["kept"] == 4 and report["searched"] == 4
    assert report["answer_fields"] == ["active_variables", "log_variables", "reason"]
    assert sorted(p.name for p in search.iterdir()) == before  # the stored folder is untouched
    code, out = run(capsys, ["a2", "--live", "--run-folder", str(tmp_path / "check_a2"),
                             "--search-folder", str(search)], call=ScriptedModel(answer))
    assert code == 2 and "--again" in out["refused"]


def test_live_check_a3_works_on_a_copy_of_the_front(tmp_path, capsys):
    search = tmp_path / "stored_search"
    search.mkdir()
    (search / "pareto_front.json").write_text(json.dumps(t_a3.FRONT), encoding="utf-8")
    (search / "evaluations.jsonl").write_text(
        "".join(json.dumps(r) + "\n" for r in t_a3.rows()) + '{"cut', encoding="utf-8")
    run_folder = tmp_path / "check_a3"
    code, report = run(capsys, ["a3", "--live", "--run-folder", str(run_folder), "--search-folder", str(search)],
                       call=ScriptedModel(t_a3.good()))
    assert code == 0 and report["source"] == "llm" and report["recheck_problems"] == 0
    assert report["tradeoffs"] == 2 and report["relations"] == 2
    assert (run_folder / "search" / "a3_tradeoff.json").is_file()
    assert not (search / "a3_tradeoff.json").exists()
    assert "recommended_eval_id" in report["answer_fields"] and "12.3456" not in json.dumps(report)


def test_an_agent_check_without_live_prints_the_plan(tmp_path, capsys):
    code, plan = run(capsys, ["a2", "--run-folder", str(tmp_path / "c"), "--search-folder", str(tmp_path)])
    assert code == 0 and plan["live"] is False and plan["pin"]["deadline_s"] == 300.0
    assert not (tmp_path / "c").exists()


# -- A1 without a skeleton: the base folder's slots (the presented path) ----------------------

from sketch2sim.optim.agents import a1_slots  # noqa: E402
from sketch2sim.optim.agents import a1_variables as a1  # noqa: E402
from sketch2sim.optim.hysys.com_facts import load_registry  # noqa: E402
from tests.optim import test_agents_a1_note as t_note  # noqa: E402


def slot_answer(base):
    """The made-up answer of ``test_agents_a1_note`` for the slots of this base folder."""
    slots, _ = a1_slots.slots_for(a1.load_base_inputs(base), None, load_registry())
    return t_note.answer_for(slots)


def no_value_of(text, numbers):
    return not any(f"{n:g}" in text or f"{n}" in text for n in numbers)


def test_live_check_a1_without_a_skeleton_takes_the_base_folder_s_slots(tmp_path, capsys):
    base = t_note.write_base(tmp_path / "base")
    run_folder = tmp_path / "check_a1"
    code, report = run(capsys, ["a1", "--live", "--run-folder", str(run_folder), "--base", str(base)],
                       call=ScriptedModel(slot_answer(base)))
    assert code == 0 and report["source"] == "llm" and report["tries"][0]["n_problems"] == 0
    assert report["path"] == "slots" and report["hand_over_note"] == "handover.json"
    assert report["reactor_variables"] == 2 and report["reactor_kept"] == 2  # one per bed, both kept
    assert report["variables"] >= 4 and report["structural"] == 1 and report["file_problems"] == 0
    assert report["no_slot"] > 0 and report["held_by_fallback"] == 0
    written = json.loads((run_folder / "variables.json").read_text(encoding="utf-8"))
    assert len(written["variables"]) == report["variables"]
    text = stable_text(report)
    for name in ("B-1_V", "HX-1_T_out", "madeup-note", "COL-1"):
        assert name not in text  # counts and field names only, no slot and no case name
    assert no_value_of(text, (400.0, 900.0, 1200.0, 8.0 * 0.8))


def test_live_check_a1_on_a_bench_base_says_so(tmp_path, capsys):
    base = t_note.write_base(tmp_path / "base", handover=False, reads=t_note.BENCH_READS)
    code, report = run(capsys, ["a1", "--live", "--run-folder", str(tmp_path / "check_a1"), "--base", str(base)],
                       call=ScriptedModel(slot_answer(base)))
    assert code == 0 and report["source"] == "llm"
    assert report["hand_over_note"] == a1.BENCH_NOTE and report["reactor_variables"] == 2
    assert report["file_problems"] == 0


def test_live_check_a1_without_live_lists_the_slots_and_writes_nothing(tmp_path, capsys):
    base = t_note.write_base(tmp_path / "base", handover=False, reads=t_note.BENCH_READS)
    before = sorted(p.name for p in base.iterdir())
    run_folder = tmp_path / "check_a1"
    code, plan = run(capsys, ["a1", "--run-folder", str(run_folder), "--base", str(base)])
    assert code == 0 and plan["live"] is False and "refused" not in plan
    assert plan["path"] == "slots" and plan["hand_over_note"] == a1.BENCH_NOTE
    assert (plan["slots"], plan["structural_slots"], plan["reactor_slots"]) == (9, 1, 2)
    assert "CX-2: its product S12 is a tear or estimate stream of RCY-1" in plan["no_slot"]
    assert not run_folder.exists() and sorted(p.name for p in base.iterdir()) == before
    assert no_value_of(json.dumps(plan["no_slot"]), (900.0, 400.0, 1200.0, 0.9, 4.0))


def test_live_check_a1_without_live_names_a_refused_base_folder(tmp_path, capsys):
    (tmp_path / "base").mkdir()  # no plain_base.json
    code, plan = run(capsys, ["a1", "--run-folder", str(tmp_path / "c"), "--base", str(tmp_path / "base")])
    assert code == 0 and plan["refused"].startswith("A1InputError")
    code, out = run(capsys, ["a1", "--live", "--run-folder", str(tmp_path / "c"), "--base", str(tmp_path / "base")],
                    call=ScriptedModel({}))
    assert code == 2 and out["refused"].startswith("A1InputError")
    assert not (tmp_path / "c" / "agents" / a1.INPUT_FILE).exists()


def test_field_names_nest_and_list():
    assert live_check.field_names({"a": [{"b": 1, "c": {"d": 2}}], "e": 3}) == [
        "a", "a[].b", "a[].c", "a[].c.d", "e"]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("TEE-9: a tee with 3 outlets; E1 writes two", "TEE-9: a tee with # outlets; E1 writes two"),
        ("CX-2: its product S12 is a tear or estimate stream of RCY-1", "CX-2: its product S12 is a tear or estimate stream of RCY-1"),
        ("HX-1_T_out: initial -32767 is not finite; value 0.25 at 1e5", "HX-1_T_out: initial # is not finite; value # at #"),
        ("TK-9 Drum: no slot rule for the TypeName tankop", "TK-9 Drum: no slot rule for the TypeName tankop"),
    ],
)
def test_a_no_slot_reason_shows_names_but_no_standalone_number(text, expected):
    assert live_check.masked_reason(text) == expected


# -- the model id that the API answered with (amendment 16, 16.3) -----------------------------


def test_answered_model_reads_the_response_and_restores_the_layer(monkeypatch):
    from types import SimpleNamespace

    from sketch2sim import llm

    def fake_invoke(call, kwargs, model):
        return SimpleNamespace(model="model-z-2026-01-01", id="r1"), []

    def fake_wait(client, response, model, log_label, started):
        return SimpleNamespace(model="model-z-2026-01-01", status="completed")

    monkeypatch.setattr(llm, "_invoke_with_param_fallback", fake_invoke)
    monkeypatch.setattr(llm, "_wait_for_background_response", fake_wait)
    with live_check.AnsweredModel() as answered:
        raw, stripped = llm._invoke_with_param_fallback(None, {}, "model-z")
        llm._wait_for_background_response(None, raw, "model-z", None, 0.0)
    assert answered.ids == ["model-z-2026-01-01"] and stripped == []
    assert llm._invoke_with_param_fallback is fake_invoke and llm._wait_for_background_response is fake_wait


def test_the_smoke_writes_the_answered_model_record(tmp_path, capsys):
    log_dir = tmp_path / "l0"
    code, report = run(capsys, ["smoke", "--live", "--log-dir", str(log_dir)], call=ScriptedModel(GOOD))
    assert code == 0 and report["answered_models"] == []  # a fake model passes no response object
    data = json.loads((log_dir / live_check.ANSWERED_FILE).read_text(encoding="utf-8"))
    assert data["format"] == live_check.ANSWERED_FORMAT and data["call_id"] == report["call_id"]
    assert data["requested_model"] == report["pin"]["model"] and data["answered_models"] == []
