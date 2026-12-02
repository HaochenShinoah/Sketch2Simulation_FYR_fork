"""The reviewer agent (brief B-S2, task 3; ACCEPTANCE.md section 4, point 4, line M7) on a
made-up check of a made-up chain run folder and a scripted model. Every name and number
here is made up and belongs to no case."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from sketch2sim.optim.agents import reviewer as rv
from sketch2sim.optim.agents._harness import (
    AgentContext,
    read_records,
    strict_schema_problems,
)
from tests.optim.agents_guard import (
    ScriptedModel,
    no_live_llm,  # noqa: F401
)

pytestmark = pytest.mark.usefixtures("no_live_llm")

ACCEPT_ID = "20261203T010000Z-aaaaaa"
BUILD_ID = "20261203T000000Z-bbbbbb"
BASIS_ID = "20261202T230000Z-cccccc"
CASE_PATH = "C:/made/up/run/accept/accepted.hsc"


def line(seq, kind, name, member, value, unit, source, ok=True, read_back_ok=True, by="builder"):
    return {
        "seq": seq,
        "time_utc": "2026-12-03T00:00:00Z",
        "part": "values",
        "round": 0,
        "hold": 1,
        "object_kind": kind,
        "object_name": name,
        "member": member,
        "access": "call",
        "value": value,
        "unit": unit,
        "source": source,
        "ref": "r",
        "slot": "",
        "by": by,
        "call_id": None,
        "ok": ok,
        "error": None,
        "read_back": value,
        "read_back_ok": read_back_ok,
    }


WRITE_LOG = [
    line(1, "material_stream", "S2", "Temperature.SetValue", 400.0, "C", "llm"),
    line(2, "material_stream", "F1", "MolarFlow.SetValue", 100.0, "kgmole/h", "answer"),
    line(3, "tee", "TEE-1", "SplitsValue", [0.9, 0.1], "", "llm", ok=False, read_back_ok=None),
    line(4, "tray_section", "CO1/Main Tower", "TopStagePressure.SetValue", 200.0, "kPa", "DEFAULT", by="fallback"),
    line(5, "material_stream", "S2", "Temperature.SetValue", 410.0, "C", "repair", by="step:column"),
    line(6, "material_stream", "S6", "Temperature.SetValue", 40.0, "C", "llm", read_back_ok=False),
]
REPORT_1 = {"solved": False, "unknown_streams": ["S7"], "unsolved_units": ["CO1"], "unconverged_columns": ["CO1"]}
REPORT_2 = {
    "solved": True,
    "unknown_streams": [],
    "unsolved_units": [],
    "unconverged_columns": [],
    "streams": {"S7": {"temperature_C": 35.5}},
    "columns": {"CO1": {"converged": True}},
    "read_errors": [],
    "recycles": {"RCY-1": {"state": "Converged", "ignored": False, "iterations": 7}},
}
BASIS_BLOCK = {
    "format": "s2s-basis-block-1",
    "package": "Package-X",
    "choices": [
        {"what": "package", "value": "Package-X", "reason": "light gases", "source": "llm", "call_id": "c1"},
        {"what": "column.CO1.stages", "value": 20, "reason": "twice the minimum", "source": "llm", "call_id": "c1"},
    ],
}


def acceptance(write_log_sha=None, basis_sha=None, build=BUILD_ID, check="ok"):
    return {
        "format": "s2s-acceptance-1",
        "run_id": ACCEPT_ID,
        "time_utc": "2026-12-03T01:00:00+00:00",
        "code_commit": "0123abc",
        "checker_version": "made-up-1",
        "case": {"built_sha256": "0" * 64, "path": CASE_PATH, "sha256": "1" * 64},
        "inputs": {
            "build_run_id": build,
            "d0_record_sha256": "2" * 64,
            "answers_sha256": "3" * 64,
            "unit_view_sha256": "4" * 64,
            "topology_sha256": "5" * 64,
            "write_log_sha256": write_log_sha,
            "basis_block_sha256": basis_sha,
            "gate_inputs_claim_sha256": "6" * 64,
            "inputs_check": check,
            "molecular_weights_source": "verified reads",
        },
        "blocking": [
            {"id": "B1", "passed": True, "read": {"columns": {"CO1": {"converged": True, "dof": 0}}}, "detail": ""},
            {"id": "B2", "passed": True, "read": {"recycles": {"RCY-1": {"state": "Converged", "iterations": 7}}}, "detail": ""},
            {"id": "B3", "passed": True, "read": {}, "detail": ""},
            {"id": "B4", "passed": True, "read": {"flow": 55.0}, "detail": ""},
            {"id": "B5", "passed": True, "read": {}, "detail": ""},
        ],
        "accepted": True,
        "converged_only": True,
        "benchmark": [
            {"id": "M1", "status": "pass", "value": 0.0031, "detail": "relative error"},
            {"id": "M2", "status": "not measured", "value": None, "detail": "no verified read"},
            {"id": "M3", "status": "pass", "value": None, "detail": ""},
            {"id": "M4", "status": "pass", "value": {"temperature": "pass"}, "detail": ""},
            {"id": "M5", "status": "pass", "value": None, "detail": ""},
            {"id": "M6", "status": "fail", "value": 0.97, "detail": "purity 0.97 beside 0.99"},
        ],
        "gate": {
            "with_pin": {"status": "failed", "failure_label": "spec_not_met"},
            "no_pin": {"status": "ok", "failure_label": None, "balance_rel_error": 0.0031},
        },
        "searchable": False,
    }


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def make_run(tmp_path, *, bench=False, accept_id=ACCEPT_ID, rounds=True) -> Path:
    run = tmp_path / "run"
    loop = run / "loop" / BUILD_ID
    loop.mkdir(parents=True)
    log = loop / "write_log.jsonl"
    log.write_text("".join(json.dumps(x) + "\n" for x in WRITE_LOG), encoding="utf-8")
    if rounds:
        (loop / "rounds.jsonl").write_text(
            "".join(json.dumps({"round": i, "report": r}) + "\n" for i, r in enumerate((REPORT_1, REPORT_2))),
            encoding="utf-8",
        )
    basis = run / "basis" / BASIS_ID
    basis.mkdir(parents=True)
    (basis / "basis_block.json").write_text(json.dumps(BASIS_BLOCK), encoding="utf-8")
    accept = run / "accept" / accept_id
    accept.mkdir(parents=True)
    record = acceptance(
        None if bench else _sha(log),
        None if bench else _sha(basis / "basis_block.json"),
        check="bench" if bench else "ok",
    )
    (accept / "acceptance.json").write_text(json.dumps(record), encoding="utf-8")
    return run


GOOD = {
    "remarks": [
        {"about": "M6", "kind": "concern", "text": "The purity reads 0.97 beside 0.99, so M6 fails and the case is converged only."},
        {"about": "M2", "kind": "note", "text": "M2 is not measured on this case."},
        {"about": "RCY-1", "kind": "note", "text": "The Recycle converged in 7 iterations."},
        {"about": "column.CO1.stages", "kind": "note", "text": "The basis stage chose 20 stages."},
    ]
}


def review(tmp_path, *script, **kw):
    run = make_run(tmp_path, **kw)
    fake = ScriptedModel(*script)
    result = rv.run_review(run, ctx=AgentContext(log_dir=run / "agents", call=fake))
    return run, fake, result


# -- the remarks ------------------------------------------------------------------------------------


def test_accepted_remarks_are_written_with_their_counts(tmp_path):
    run, fake, result = review(tmp_path, GOOD)
    assert result.exit_code == 0
    assert result.path == run / "accept" / ACCEPT_ID / "review.json"
    data = json.loads(result.path.read_text(encoding="utf-8"))
    assert set(data) == {"format", "run_id", "call_id", "source", "fallback_reason", "remarks", "counts", "inputs"}
    assert data["format"] == "s2s-review-1" == rv.REVIEW_FORMAT and data["run_id"] == ACCEPT_ID
    assert data["source"] == "llm" and data["fallback_reason"] is None
    assert data["call_id"] == result.outcome.call_id
    assert data["remarks"] == GOOD["remarks"]
    assert data["counts"] == {"notes": 3, "concerns": 1}
    accept = run / "accept" / ACCEPT_ID
    assert data["inputs"] == {
        "accept_run_id": ACCEPT_ID,
        "acceptance_sha256": _sha(accept / "acceptance.json"),
        "build_run_id": BUILD_ID,
        "write_log_sha256": _sha(run / "loop" / BUILD_ID / "write_log.jsonl"),
        "rounds_sha256": _sha(run / "loop" / BUILD_ID / "rounds.jsonl"),
        "basis_run_id": BASIS_ID,
        "basis_block_sha256": _sha(run / "basis" / BASIS_ID / "basis_block.json"),
    }


def test_the_reviewer_writes_only_review_json_and_never_touches_acceptance(tmp_path):
    run = make_run(tmp_path)
    before = {p: _sha(p) for p in run.rglob("*") if p.is_file()}
    rv.run_review(run, ctx=AgentContext(log_dir=run / "agents", call=ScriptedModel(GOOD)))
    after = {p: _sha(p) for p in run.rglob("*") if p.is_file()}
    assert {p: h for p, h in after.items() if p in before} == before
    new = sorted(str(p.relative_to(run)).replace("\\", "/") for p in set(after) - set(before))
    assert f"accept/{ACCEPT_ID}/review.json" in new
    assert all(n.startswith("agents/") or n == f"accept/{ACCEPT_ID}/review.json" for n in new), new


def test_the_prompt_shows_the_check_the_counts_the_choices_and_the_last_report(tmp_path):
    run, fake, result = review(tmp_path, GOOD)
    call = fake.calls[0]
    prompt = call["user_prompt"]
    assert call["system_prompt"] == rv.INSTRUCTIONS.read_text(encoding="utf-8")
    assert call.get("images_b64") in ((), None)
    assert '"DEFAULT": 1' in prompt and '"answer": 1' in prompt and '"repair": 1' in prompt
    assert "twice the minimum" in prompt and "Package-X" in prompt
    assert "temperature_C" in prompt and "unconverged_columns" in prompt
    assert "sha256" not in prompt and CASE_PATH not in prompt and "0123abc" not in prompt
    assert "B1, B2, B3, B4, B5, M1, M2, M3, M4, M5, M6, accepted" in prompt


def test_origin_counts_take_the_last_accepted_write_of_each_value():
    assert rv.origin_counts(WRITE_LOG) == {"DEFAULT": 1, "answer": 1, "repair": 1}
    assert rv.proposer_counts(WRITE_LOG) == {"builder": 1, "fallback": 1, "step:column": 1}


def test_the_prompt_shows_who_proposed_the_values(tmp_path):
    run, fake, result = review(tmp_path, GOOD)
    assert '{"builder": 1, "fallback": 1, "step:column": 1}' in fake.calls[0]["user_prompt"]


@pytest.mark.parametrize("about", ["not measured", "pass", "detail", "relative error", "check", "Converged"])
def test_about_names_no_status_text_or_field(tmp_path, about):
    names = rv.known_names(rv.load_review_inputs(make_run(tmp_path)))
    assert about not in names
    assert {"B2", "M6", "accepted", "column.CO1.stages", "Package-X", "RCY-1", "CO1", "S7"} <= names


def test_a_refused_pin_gives_the_labelled_fallback_and_exit_0(tmp_path):
    run = make_run(tmp_path)
    (run / "agents").mkdir()
    rv.run_review(run, ctx=AgentContext(log_dir=run / "agents", call=ScriptedModel({"remarks": []})))
    # a second check in the same folder, with a reviewer pin that differs from the first
    second = run / "accept" / "20261203T020000Z-eeeeee"
    second.mkdir()
    (second / "acceptance.json").write_text((run / "accept" / ACCEPT_ID / "acceptance.json").read_text(encoding="utf-8"), encoding="utf-8")
    fake = ScriptedModel(GOOD)
    result = rv.run_review(run, ctx=AgentContext(log_dir=run / "agents", call=fake, effort="low"))
    assert fake.calls == [] and result.exit_code == 0
    data = json.loads(result.path.read_text(encoding="utf-8"))
    assert data["run_id"] == second.name
    assert (data["source"], data["fallback_reason"], data["remarks"]) == ("fallback", "agent_error", [])
    record = next(r for r in read_records(run / "agents") if r["call_id"] == data["call_id"])
    assert record["fallback_reason"] == "agent_error" and record["error_class"] == "PinMismatch"


def test_a_number_rounded_from_the_inputs_passes_a3s_check(tmp_path):
    answer = {"remarks": [{"about": "M1", "kind": "note", "text": "The balance error is 0.003."}]}
    run, fake, result = review(tmp_path, answer)
    assert result.outcome.source == "llm" and result.review["counts"] == {"notes": 1, "concerns": 0}


def test_no_remark_is_a_valid_answer(tmp_path):
    run, fake, result = review(tmp_path, {"remarks": []})
    assert result.outcome.source == "llm" and result.review["remarks"] == []
    assert result.review["counts"] == {"notes": 0, "concerns": 0}


# -- refused, then accepted ---------------------------------------------------------------------


@pytest.mark.parametrize(
    "remark, expected",
    [
        ({"about": "X-999", "kind": "note", "text": "A unit."}, "'about' 'X-999' is no check id"),
        ({"about": "M6", "kind": "concern", "text": "The purity is 0.42."}, "the number 0.42 is not a number of the inputs"),
        ({"about": "B1", "kind": "note", "text": "  "}, "the text is empty"),
    ],
    ids=["about", "number", "empty"],
)
def test_a_remark_that_fails_a_check_is_refused_then_accepted(tmp_path, remark, expected):
    run, fake, result = review(tmp_path, {"remarks": [remark]}, GOOD)
    assert result.outcome.tries == 2 and result.outcome.source == "llm"
    assert any(expected in p for p in result.outcome.errors[0]), result.outcome.errors[0]
    assert expected in fake.calls[1]["user_prompt"]


def test_too_many_or_repeated_remarks_are_refused(tmp_path):
    many = {"remarks": [{"about": "M2", "kind": "note", "text": f"Note {w}."} for w in "abcdefghijklm"]}
    twice = {"remarks": [GOOD["remarks"][1], GOOD["remarks"][1]]}
    run, fake, result = review(tmp_path, many, twice, GOOD)
    assert result.outcome.tries == 3 and result.outcome.source == "llm"
    assert any("at most 12 remarks" in p for p in result.outcome.errors[0])
    assert any("the same remark twice" in p for p in result.outcome.errors[1])


# -- the labelled fallback: no remarks; exit 0 ---------------------------------------------------------


def test_three_refusals_give_the_labelled_fallback_with_no_remarks(tmp_path):
    bad = {"remarks": [{"about": "nowhere", "kind": "note", "text": "x"}]}
    run, fake, result = review(tmp_path, bad, bad, bad)
    assert result.exit_code == 0
    data = json.loads(result.path.read_text(encoding="utf-8"))
    assert data["source"] == "fallback" and data["fallback_reason"] == "rejected_3"
    assert data["remarks"] == [] and data["counts"] == {"notes": 0, "concerns": 0}
    (record,) = [r for r in read_records(run / "agents") if r["agent"] == "reviewer"]
    assert record["source"] == "fallback" and record["value"] == []
    lines = [json.loads(x) for x in (run / "agents" / "llm_calls.jsonl").read_text(encoding="utf-8").splitlines()]
    assert [(x["agent"], x["outcome"]) for x in lines] == [("reviewer", "rejected")] * 3


def test_a_failed_model_call_still_writes_review_json_and_exits_0(tmp_path, capsys):
    run = make_run(tmp_path)
    code = rv.main(["--run-folder", str(run)], call=ScriptedModel(RuntimeError, RuntimeError, RuntimeError))
    assert code == 0
    data = json.loads((run / "accept" / ACCEPT_ID / "review.json").read_text(encoding="utf-8"))
    assert data["source"] == "fallback" and data["fallback_reason"] == "llm_error"
    assert "0 notes, 0 concerns (M7 info)" in capsys.readouterr().out


# -- the inputs ----------------------------------------------------------------------------------------


def test_a_bench_check_has_no_write_log_and_no_basis_block(tmp_path):
    run, fake, result = review(tmp_path, {"remarks": [{"about": "M2", "kind": "note", "text": "Not measured."}]}, bench=True)
    prompt = fake.calls[0]["user_prompt"]
    assert "none: this check had no write log (a bench check)" in prompt
    assert "none: this check had no basis block (a bench check)" in prompt
    assert result.review["inputs"]["write_log_sha256"] is None
    assert result.review["inputs"]["basis_block_sha256"] is None


def test_the_latest_check_is_reviewed_unless_one_is_named(tmp_path):
    run = make_run(tmp_path)
    older = run / "accept" / "20261202T000000Z-dddddd"
    older.mkdir()
    (older / "acceptance.json").write_text((run / "accept" / ACCEPT_ID / "acceptance.json").read_text(encoding="utf-8"), encoding="utf-8")
    assert rv.load_review_inputs(run).run_id == ACCEPT_ID
    assert rv.load_review_inputs(run, older.name).run_id == older.name


@pytest.mark.parametrize("case", ["no acceptance", "review exists", "write log changed", "basis block changed"])
def test_refused_inputs_exit_2(tmp_path, case, capsys):
    run = make_run(tmp_path)
    accept = run / "accept" / ACCEPT_ID
    if case == "no acceptance":
        (accept / "acceptance.json").unlink()
    elif case == "review exists":
        (accept / "review.json").write_text("{}", encoding="utf-8")
    elif case == "write log changed":
        with open(run / "loop" / BUILD_ID / "write_log.jsonl", "a", encoding="utf-8") as handle:
            handle.write(json.dumps(line(7, "tee", "TEE-1", "SplitsValue", [0.8, 0.2], "", "llm")) + "\n")
    else:
        (run / "basis" / BASIS_ID / "basis_block.json").write_text(json.dumps({**BASIS_BLOCK, "package": "Package-Y"}), encoding="utf-8")
    code = rv.main(["--run-folder", str(run)], call=ScriptedModel(GOOD))
    assert code == 2
    assert "refused input" in capsys.readouterr().err


def test_an_error_of_its_own_code_exits_8(tmp_path, monkeypatch):
    run = make_run(tmp_path)
    monkeypatch.setattr(rv, "user_prompt", lambda inputs: 1 / 0)
    assert rv.main(["--run-folder", str(run)], call=ScriptedModel(GOOD)) == 8
    assert not (run / "accept" / ACCEPT_ID / "review.json").exists()


def test_the_schema_is_strict_and_the_pin_entry_exists():
    from sketch2sim.optim.agents._harness import AGENT_PIN

    assert strict_schema_problems(rv.SCHEMA) == []
    assert "reviewer" in AGENT_PIN


# -- the review of 2 Dec, about 15:30 (brief task 8, before NG2) ------------------------------


def test_a_number_in_words_is_refused_and_counts_in_digits_pass(tmp_path):
    words = {"remarks": [{"about": "B3", "kind": "note",
                          "text": "Three of the five blocking lines have no reading, and twelve values came from defaults."}]}
    digits = {"remarks": [{"about": "B3", "kind": "note", "text": "Of the 5 blocking lines, B3 and B5 read nothing."}]}
    run, fake, result = review(tmp_path, words, digits)
    assert result.outcome.source == "llm" and result.outcome.tries == 2
    problems = " ".join(result.outcome.errors[0])
    for word in ("'three'", "'five'", "'twelve'"):
        assert word in problems
    assert "digits" in fake.calls[1]["user_prompt"]  # the problems reach the next try
    assert json.loads(result.path.read_text(encoding="utf-8"))["remarks"] == digits["remarks"]


def test_a_number_word_of_the_inputs_and_the_word_one_may_stand(tmp_path):
    remark = {"about": "column.CO1.stages", "kind": "note",
              "text": "One reason given is twice the minimum, a rule of thumb."}
    run, fake, result = review(tmp_path, {"remarks": [remark]})
    assert result.outcome.source == "llm" and result.outcome.tries == 1


def test_the_instructions_ask_for_digits_never_for_words():
    text = rv.INSTRUCTIONS.read_text(encoding="utf-8")
    assert "in words when" not in text and "in digits" in text and "Write no number in words" in text


def test_the_count_of_a_list_or_a_group_is_a_number_of_the_inputs(tmp_path):
    numbers = rv.known_numbers(rv.load_review_inputs(make_run(tmp_path)))
    assert 5.0 in numbers and 6.0 in numbers  # five blocking lines, six benchmark lines


@pytest.mark.parametrize("run_id", ["..", "../x", r"..\..\x", r"C:\elsewhere", "a/b", ".hidden"])
def test_a_run_id_that_is_a_path_is_refused(tmp_path, run_id, capsys):
    run = make_run(tmp_path)
    assert rv.main(["--run-folder", str(run), "--run-id", run_id], call=ScriptedModel(GOOD)) == 2
    assert "one folder name" in capsys.readouterr().err
    assert [p.name for p in tmp_path.rglob("review.json")] == []


def test_a_line_without_an_id_adds_no_name(tmp_path):
    run = make_run(tmp_path)
    path = run / "accept" / ACCEPT_ID / "acceptance.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["benchmark"].append({"status": "pass", "value": None, "detail": ""})
    path.write_text(json.dumps(data), encoding="utf-8")
    assert "None" not in rv.known_names(rv.load_review_inputs(run))


def test_the_reviewer_call_carries_its_wall_budget(tmp_path):
    run, fake, result = review(tmp_path, GOOD)
    rec = next(r for r in read_records(run / "agents") if r["call_id"] == result.outcome.call_id)
    assert rec["budget"] == {"budget_s": rv.REVIEW_BUDGET_S, "stopped": False}
    # a try starts only when it can end inside the budget, so the call ends by the budget,
    # before a 15-minute cap, with time left to write review.json
    assert rv.REVIEW_BUDGET_S < 15 * 60 and rv.REVIEW_BUDGET_S >= 300.0


# -- a failed blocking line is a concern (the advising session's message of 2 Dec, 22:08, item 1) --


def make_failed_run(tmp_path, failed="B4"):
    """A run whose check failed on the blocking line ``failed`` and is not accepted."""
    run = make_run(tmp_path)
    path = run / "accept" / ACCEPT_ID / "acceptance.json"
    record = json.loads(path.read_text(encoding="utf-8"))
    for item in record["blocking"]:
        if item["id"] == failed:
            item["passed"] = False
            item["detail"] = "the product's flow is not known"
    record["accepted"] = False
    record["converged_only"] = None
    path.write_text(json.dumps(record), encoding="utf-8")
    return run


def test_a_note_about_a_failed_blocking_line_is_refused_then_a_concern_is_accepted(tmp_path):
    run = make_failed_run(tmp_path)
    note = {"remarks": [{"about": "B4", "kind": "note", "text": "The product's flow is not known."}]}
    concern = {"remarks": [{"about": "B4", "kind": "concern", "text": "The product's flow is not known."}]}
    fake = ScriptedModel(note, concern)
    result = rv.run_review(run, ctx=AgentContext(log_dir=run / "agents", call=fake))
    assert result.outcome.tries == 2 and result.outcome.source == "llm"
    expected = "B4 is a blocking line that failed; a remark about it is a concern, not a note"
    assert any(expected in p for p in result.outcome.errors[0]), result.outcome.errors[0]
    assert expected in fake.calls[1]["user_prompt"]
    assert [(r["about"], r["kind"]) for r in result.review["remarks"]] == [("B4", "concern")]


def test_a_note_about_a_blocking_line_that_passed_stands(tmp_path):
    run = make_failed_run(tmp_path)
    fake = ScriptedModel({"remarks": [{"about": "B1", "kind": "note", "text": "The column converged."}]})
    result = rv.run_review(run, ctx=AgentContext(log_dir=run / "agents", call=fake))
    assert result.outcome.tries == 1 and result.outcome.source == "llm"
    assert [(r["about"], r["kind"]) for r in result.review["remarks"]] == [("B1", "note")]


def test_the_instructions_make_a_failed_blocking_line_a_concern():
    text = rv.INSTRUCTIONS.read_text(encoding="utf-8")
    assert "a blocking line that failed (a remark about it is always a concern)" in text
    assert "makes the case wrong or weak, or may make it so although it converged" in text
