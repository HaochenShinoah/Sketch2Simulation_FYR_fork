"""Tests of ``tools/paper/run_measures.py`` (sprint stream P-S1; the advising session's order of
Sat 5 Dec, about 21:40 UTC): on stand-in folders (``standin_run.write_chain_run``, every value
made up) and on copies, in run-folder layout, of the committed development runs under
``docs/optimization/sprint/progress`` (skipped where this tree does not hold them). Never a
test's folder; no HYSYS, no model call. The command's error output stays empty in every test
that runs it (amendment 190, 190.8, item 4), but where a test makes the output fail: there it
holds the class alone (193.4, item 4)."""

from __future__ import annotations

import csv
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import warnings
from pathlib import Path

import pytest

from tests.paper import standin_run as s
from tools.paper import pack_run, paper_tables
from tools.paper import run_measures as rm

REPO = Path(__file__).resolve().parents[2]
DEV = REPO / "docs" / "optimization" / "sprint" / "progress"
DEV_CHAIN = DEV / "C-R_c_cs4_2"
DEV_ORACLE = DEV / "C-R_c_oracle3_9"
DEV_ORACLE_SEARCH = DEV / "C-R_c_oracle3_9_search"
HEX64 = re.compile(r"[0-9a-f]{64}")
LINE = re.compile(
    r"^(?:wrote (?P<path>.+) sha256 [0-9a-f]{64}|empty (?P<ef>[a-z0-9_]+): (?P<er>[a-z0-9_]+)"
    r"|empty api_cost_usd of (?P<run>.+): by_hand"
    r"|reason (?P<rf>[a-z0-9_]+): (?P<rr>[a-z0-9_]+)|problems: \d+|refused: .+|error: [A-Za-z_][A-Za-z0-9_]*)$"
)
"""The six kinds of printed line (rule 1), with ``combine``'s own form of an empty cost: nothing
else may be printed. A reason code may hold digits (190.8, item 4)."""
COMBINE_FILES = {"runs_measures.csv", "runs_agent_counts.csv", "runs_measures.json"}
MARK = "PLANTED-MARK-Q7"
CONTENT_KEYS = frozenset({
    "about", "case", "detail", "ended", "failure_label", "fallback_reason", "hysys_name", "label", "machine",
    "material", "model", "notes", "reason", "remark", "requested_model", "system_prompt", "text", "user_prompt", "why",
})
"""The keys whose texts and names ``plant_marks`` marks; every other value stays as written."""
OBJECTIVES = ("capex_MUSD", "opex_MUSD_y", "co2e_kg_t")


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _launcher(run: Path) -> Path:
    return run / "search" / s.CHAIN_RUN_IDS["search"]


def _search_folder(run: Path) -> Path:
    return next(p.parent for p in _launcher(run).glob("search/*/paper_summary.json"))


def _check_printed(lines: list[str], out: Path, name: str | None = None) -> None:
    """Every printed line is of a fixed kind: a file written into ``out`` (the three of run NAME,
    or ``combine``'s three where NAME is None), an empty field or a reason with a known name and
    code, ``combine``'s empty cost, the count of problems."""
    files = COMBINE_FILES if name is None else {f"{name}_measures.json", f"{name}_measures.csv",
                                                f"{name}_consistency_sheet.md"}
    for line in lines:
        m = LINE.match(line)
        assert m is not None, line
        if m["path"]:
            assert Path(m["path"]).parent == out and Path(m["path"]).name in files, line
        if m["ef"]:
            assert m["ef"] in rm.FIELDS and m["er"] in rm.REASONS, line
        if m["rf"]:
            assert m["rf"] in rm.FIELDS and m["rr"] in rm.REASONS, line
        if m["run"]:
            assert name is None, line


def _printed(capsys) -> list[str]:
    """The lines the command printed; its error output is empty (190.8, item 4)."""
    captured = capsys.readouterr()
    assert captured.err == ""
    return captured.out.splitlines()


@pytest.fixture(autouse=True)
def _python_b(monkeypatch):
    """The command refuses where Python's own flag ``dont_write_bytecode`` is 0 (190.8, item 4). In
    this process that flag depends on how pytest was started, so the tests that call ``main`` here
    take it as set; the flag itself is checked in processes of their own
    (``test_it_runs_from_another_working_folder``) and by ``test_python_without_b_is_refused``."""
    monkeypatch.setattr(rm, "_bytecode_flag", lambda: 1)


def _plant(value):
    if isinstance(value, dict):
        out = {k: (f"{v} {MARK}" if k in CONTENT_KEYS and isinstance(v, str) else _plant(v)) for k, v in value.items()}
        out["planted_name"] = MARK
        out["planted_text"] = f"{MARK}: a made-up text with a value, 12.5"
        return out
    if isinstance(value, list):
        return [_plant(v) for v in value]
    return value


def plant_marks(folder: Path) -> int:
    """Marked names and texts in every source file of a stand-in run folder: in each JSON object (a
    file's, or a line's of a JSONL file) two marked keys and the mark after each text of
    ``CONTENT_KEYS``; a marked line at the end of every other file. Returns the count of files."""
    count = 0
    for path in sorted(x for x in folder.rglob("*") if x.is_file()):
        if path.suffix == ".json":
            path.write_text(json.dumps(_plant(_load(path))), encoding="utf-8")
        elif path.suffix == ".jsonl":
            lines = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]
            path.write_text("".join(json.dumps(_plant(x)) + "\n" for x in lines), encoding="utf-8")
        else:
            with path.open("a", encoding="utf-8") as handle:
                handle.write(f"\n{MARK} a made-up line\n")
        count += 1
    return count


# -- one stand-in run of a test's kind: every field ---------------------------------------------------


def test_a_chain_run_of_a_test_kind(tmp_path):
    run = s.write_chain_run(tmp_path / "runs", "standin_chain")
    d = rm.measure(run)
    i = d["identity"]
    assert (i["case"], i["kind"], i["machine"], i["commit"]) == (s.CASE, "test", "standin-machine", s.COMMIT)
    assert i["attempt"] == {"counts": True, "exit": 0, "interrupted": None}
    assert i["level_json_sha256"] == hashlib.sha256((run / "level.json").read_bytes()).hexdigest()
    search = _search_folder(run)
    assert i["paper_summary_sha256"] == hashlib.sha256((search / "paper_summary.json").read_bytes()).hexdigest()
    assert i["pareto_front_sha256"] == hashlib.sha256((search / "pareto_front.json").read_bytes()).hexdigest()
    assert (d["level"]["value"], d["level"]["source"]) == ("L4", "level.json")
    c = d["convergence"]
    assert (c["value"], c["accepted"], c["searchable"]) == ("pass", True, True)
    assert c["lines"] == {"B1": True, "B2": True, "B5": True}
    k = d["consistency"]
    assert k["source"] == "d0_record.json"
    assert k["counts"] == {"units": 8, "units_inserted": 3, "units_substituted": 1, "streams": 10, "connections": 7,
                           "components": 3}
    assert k["property_package"] == "MadeUp-PR"
    marks = {u["hysys_name"]: u["mark"] for u in k["units"]}
    assert marks["Tee One"].startswith("inserted") and marks["RCY-1"] == "inserted (Recycle)"
    assert marks["Bed A"] == "object of the substituted unit U-3"
    streams = {x["hysys_name"]: (x["from"], x["to"]) for x in k["streams"]}
    assert streams["Feed One"] == (None, "Heater One") and streams["Back Out"] == ("RCY-1", "Mixer One")
    assert "Q-1" not in streams  # an energy stream is no material stream
    assert d["autonomy"] == {"signs": [], "autonomy_auto": "pass", "autonomy_by_hand": None, "value": "pass",
                             "source": "signs"}
    front = _load(search / "pareto_front.json")["points"]
    assert d["front"]["verified_points"] == sum(1 for p in front if p["verified"]) == d["front"]["points"]
    assert d["front"]["verification"] == "verified"
    h = d["hypervolume"]
    assert h["verified_points_used"] == len(front) and h["base_box"] == pytest.approx(s.MARGIN ** 3)
    assert h["ratio"] == pytest.approx(h["value"] / s.MARGIN ** 3) and h["value"] > 0
    assert h["final_hv_search_rows"] == _load(search / "paper_summary.json")["final_hv"]
    w = d["wall_time"]
    assert (w["chain_s"], w["span_s"], w["commands"], w["fork_mode"]) == (9000.0, 12600.0, 2, "run")
    assert w["stage_minutes"][0] == {"stage": "checks", "mode": "run", "exit_code": 0, "minutes": 4.5}
    assert d["api_cost"]["fork_tokens"] == 5000 and d["api_cost"]["fork_tokens_stored"] is None
    a = d["agents"]["per_agent"]
    assert (a["basis"]["first_answers_refused"], a["basis"]["refused_then_accepted"]) == (1, 1)
    assert a["basis"]["first_refusals_by_class"] == {"schema": 1}
    b = a["builder"]
    assert (b["calls"], b["first_tries_answered"], b["first_answers_refused"], b["refused_then_fallback"]) == (2, 1, 1, 1)
    assert b["refused_tries_by_class"] == {"agent_check": 1, "invalid_json": 1, "not_object": 1}
    assert b["first_tries_other"] == {"llm_error": 1} and b["fallback_reasons"] == {"rejected_3": 1}
    assert (b["tries"], b["tokens"], b["seconds"]) == (5, 5000, 62.5)
    r = a["reviewer"]
    assert (r["calls"], r["calls_without_try"], r["fallback_reasons"]) == (2, 1, {"agent_error": 1})
    assert (r["retrievals"], r["returned_exact"], r["returned_nearest"]) == (2, 2, 1)
    assert (r["cards_shown"], r["cards_cited"], r["cited_not_shown"]) == (2, 2, 1)
    # the launcher's agents (write_run): A2 refused once by the schema, then accepted; A4's cluster call fell back
    assert (a["A2"]["refused_then_accepted"], a["A4"]["refused_then_fallback"]) == (1, 1)
    seven, eight = d["agents"]["totals"]["seven"], d["agents"]["totals"]["all_eight"]
    assert eight["calls"] == seven["calls"] + a["reader"]["calls"] == sum(a[n]["calls"] for n in rm.AGENTS)
    assert seven["refusal_rate_answered"] == pytest.approx(seven["first_answers_refused"] / seven["first_tries_answered"],
                                                           abs=1e-4)
    assert seven["refusal_rate_calls"] == pytest.approx(seven["first_answers_refused"] / seven["calls"], abs=1e-4)
    assert d["api_cost"]["agent_tokens"] == eight["tokens"]
    row = d["csv_row"]
    assert all(row[name] is None for name in rm.BY_HAND)
    assert {e["field"] for e in d["empty"]} == {*rm.BY_HAND, "api_cost_usd"}
    assert d["reasons"] == [] and d["problems"] == [] and h["verified_points_skipped"] == 0
    assert row["reasons"] == "; ".join(f"{e['field']}:{e['reason']}" for e in d["empty"]) and row["problems_count"] == 0
    assert (row["calls_without_record_seven"], row["calls_without_record_all"]) == (
        seven["calls_without_record"], eight["calls_without_record"])


# -- the hypervolume on a made-up frame ---------------------------------------------------------------------------


def _made_up_frame(launcher: Path, search: Path) -> None:
    frame = {"rule": s.RULE, "objectives": list(OBJECTIVES), "margin": 0.5, "base": {k: 1.0 for k in OBJECTIVES},
             "scale": {k: 1.0 for k in OBJECTIVES}, "reference": {k: 0.5 for k in OBJECTIVES}}
    digest = s.canonical_sha(frame)
    (launcher / "hv_frame.json").write_text(json.dumps({"format": "s2s-hv-frame-1", "frame": frame, "sha256": digest}),
                                            encoding="utf-8")
    summary = _load(search / "paper_summary.json")
    summary["hv_frame_sha256"] = digest
    (search / "paper_summary.json").write_text(json.dumps(summary), encoding="utf-8")


def _set_front(search: Path, points: list[tuple[tuple[float, float, float], bool]]) -> None:
    data = _load(search / "pareto_front.json")
    kept = data["points"][: len(points)]
    assert len(kept) == len(points)
    for point, (values, verified) in zip(kept, points, strict=True):
        point["metrics_verified"] = {**point["metrics_verified"], **dict(zip(OBJECTIVES, values, strict=True))}
        point["verified"] = verified
    data["points"] = kept
    (search / "pareto_front.json").write_text(json.dumps(data), encoding="utf-8")


def test_the_hypervolume_on_a_made_up_frame(tmp_path):
    run = s.write_chain_run(tmp_path / "runs", "standin_chain")
    search = _search_folder(run)
    _made_up_frame(_launcher(run), search)
    # in the frame: z = f - 1; the reference is 0.5 on each axis; two boxes of 0.25 that share 0.125, a point
    # beyond the reference (no volume) and a point not verified (left out)
    _set_front(search, [((0.5, 1.0, 1.0), True), ((1.0, 0.5, 1.0), True), ((2.0, 2.0, 2.0), True),
                        ((0.1, 0.1, 0.1), False)])
    h = rm.measure(run)["hypervolume"]
    assert h["value"] == pytest.approx(0.375)
    assert (h["base_box"], h["margin"]) == (pytest.approx(0.125), 0.5)
    assert h["ratio"] == pytest.approx(3.0)
    assert (h["verified_points_used"], h["points_beyond_reference"], h["reason"]) == (3, 1, None)
    _set_front(search, [((0.5, 1.0, 1.0), True), ((None, 0.5, 1.0), True), ((1.0, 1.0, 0.5), True)])
    d = rm.measure(run)
    h = d["hypervolume"]
    assert (h["verified_points_used"], h["verified_points_skipped"], h["value"]) == (2, 1, pytest.approx(0.375))
    assert d["reasons"] == [{"field": "verified_points_skipped", "reason": "verified_point_without_objective"}]
    assert d["csv_row"]["hv_verified_points_skipped"] == 1
    _set_front(search, [((None, 1.0, 1.0), True)])
    d = rm.measure(run)
    assert (d["hypervolume"]["value"], d["hypervolume"]["reason"]) == (None, "verified_point_without_objective")
    assert {"field": "hv_verified_front", "reason": "verified_point_without_objective"} in d["empty"]
    _set_front(search, [((0.5, 1.0, 1.0), False)])
    d = rm.measure(run)
    assert (d["hypervolume"]["value"], d["hypervolume"]["ratio"], d["hypervolume"]["reason"]) == (0.0, 0.0,
                                                                                                    "no_verified_front")
    assert {"field": "hv_verified_front", "reason": "no_verified_front"} in d["empty"]


def test_a_failing_hypervolume_leaves_the_field_empty(tmp_path, monkeypatch):
    run = s.write_chain_run(tmp_path / "runs", "standin_chain")
    import importlib

    engine = importlib.import_module("sketch2sim.optim.engine.hypervolume")

    def broken(*_args, **_kwargs):
        raise RuntimeError("a made-up failure of the library, 12.5")

    monkeypatch.setattr(engine, "hypervolume", broken)
    d = rm.measure(run)
    assert (d["hypervolume"]["value"], d["hypervolume"]["reason"]) == (None, "hypervolume_unavailable (RuntimeError)")
    assert {"field": "hv_verified_front", "reason": "hypervolume_unavailable"} in d["empty"]


def test_a_frame_outside_the_run_folders_is_never_read(tmp_path, monkeypatch):
    run = s.write_chain_run(tmp_path / "runs", "standin_chain")
    launcher, search = _launcher(run), _search_folder(run)
    outside = tmp_path / "elsewhere" / "hv_frame.json"
    outside.parent.mkdir()
    shutil.move(launcher / "hv_frame.json", outside)
    summary = _load(search / "paper_summary.json")
    summary["hv_frame"] = str(outside)
    (search / "paper_summary.json").write_text(json.dumps(summary), encoding="utf-8")
    read = []
    original = rm.lr.read_frame
    monkeypatch.setattr(rm.lr, "read_frame", lambda path: read.append(Path(path)) or original(path))
    d = rm.measure(run)
    assert read == []
    assert (d["hypervolume"]["value"], d["hypervolume"]["reason"]) == (None, "no_frame_in_run_folder")
    assert {"field": "hv_verified_front", "reason": "no_frame_in_run_folder"} in d["empty"]


# -- convergence, the consistency sheet's sources, autonomy ---------------------------------------------------------


def test_convergence_and_the_sources_of_the_consistency_sheet(tmp_path):
    runs = tmp_path / "runs"
    d = rm.measure(s.write_chain_run(runs, "b5_fails", acceptance="b5_fail", search=False))
    assert (d["convergence"]["value"], d["convergence"]["reason"]) == ("fail", "a_line_failed")
    assert {"field": "convergence", "reason": "a_line_failed"} in d["reasons"]
    assert d["convergence"]["lines"]["B5"] is False and d["convergence"]["accepted"] is False
    assert (d["level"]["value"], d["front"]["verified_points"]) == ("L2", None)
    assert {"field": "hv_verified_front", "reason": "no_search_folder"} in d["empty"]
    d = rm.measure(s.write_chain_run(runs, "not_reached", acceptance="none", source="topology", search=False))
    assert (d["convergence"]["value"], d["convergence"]["reason"]) == ("fail", "not_reached")
    assert {"field": "accepted", "reason": "not_reached"} in d["empty"]
    k = d["consistency"]
    assert (k["source"], k["counts"]["units"], k["counts"]["units_inserted"], k["components"]) == (
        "step9_topology.json", 4, 2, None)
    assert {"field": "model_components", "reason": "not_in_source"} in d["empty"]
    assert {"field": "model_unit_kind", "reason": "not_in_source"} in d["empty"]  # the topology names no type
    assert all(u["kind"] is None and u["kind_reason"] == "not_in_source" for u in k["units"])
    assert "| not in source |" in rm.consistency_sheet("x", k)
    d = rm.measure(s.write_chain_run(runs, "no_source", source="none", search=False))
    assert d["consistency"]["source"] is None and d["consistency"]["counts"]["units"] == 0
    assert {"field": "consistency_source", "reason": "no_d0_record_or_topology"} in d["empty"]
    sheet = rm.consistency_sheet("x", rm.measure(runs / "b5_fails")["consistency"])
    assert "## Scores (by hand)" in sheet and "| 8 | 3 | 1 | 10 | 7 | 3 |" in sheet
    assert "builder added carry no mark" in sheet and "can be larger than the drawing's" in sheet


def test_every_sign_of_autonomy_and_the_word_by_hand(tmp_path):
    run = s.write_chain_run(
        tmp_path / "runs", "signs", fork="copied", fake=True, live=False, agents="off", remark="made up",
        extra_start=True, stopped_search=True, questions_then_basis=True, invocations=2, interrupted=True,
    )
    d = rm.measure(run)
    codes = [x["sign"] for x in d["autonomy"]["signs"]]
    assert list(dict.fromkeys(codes)) == [x for x in rm.AUTONOMY_SIGNS if x != "no_command_record"]
    where = {(x["sign"], x["where"]) for x in d["autonomy"]["signs"]}
    for code in ("fake", "live_llm_not_on", "agents_not_on", "remark"):  # the four checks on both records
        assert {(code, "run_case_command.json"), (code, "run_case_command_search.json")} <= where
    assert {("interrupted", "run_case_log.jsonl"), ("interrupted", "level.json")} <= where
    assert (d["autonomy"]["autonomy_auto"], d["autonomy"]["value"]) == ("fail", "fail")
    assert d["wall_time"]["fork_mode"] == "copied"
    assert (d["api_cost"]["fork_tokens"], d["api_cost"]["fork_tokens_stored"]) == (None, 5000)
    assert {"field": "fork_tokens", "reason": "copied_fork"} in d["empty"]
    assert "fork_tokens:copied_fork" in d["csv_row"]["reasons"] and d["csv_row"]["fork_tokens"] is None
    assert {"field": "fork_minutes_stored", "reason": "copied_fork"} in d["empty"]
    d = rm.measure(run, autonomy_by_hand="pass")
    assert (d["autonomy"]["value"], d["autonomy"]["source"], d["autonomy"]["autonomy_auto"]) == ("pass", "by hand", "fail")
    # a development run's one line and its one search line are no sign; a second line of either is
    d = rm.measure(s.write_chain_run(tmp_path / "runs", "development", kind="development"))
    assert d["autonomy"]["signs"] == []


def test_the_classes_of_a_refusal():
    assert rm.refusal_class(["the answer is not valid JSON (Expecting value)"]) == "invalid_json"
    assert rm.refusal_class(["the answer must be one JSON object, not list"]) == "not_object"
    assert rm.refusal_class(["$.items[0]: missing key 'x'", "$: key 'y' is not in the schema"]) == "schema"
    assert rm.refusal_class(["$: matches none of the allowed forms"]) == "schema"
    assert rm.refusal_class(["$['a key with spaces'].x: missing key 'y'"]) == "schema"
    assert rm.refusal_class(["$ and no colon after it"]) == "agent_check"
    assert rm.refusal_class(["the check in code failed: KeyError: 'x'"]) == "check_error"
    assert rm.refusal_class(["a made-up problem the agent's own check found"]) == "agent_check"
    assert rm.refusal_class([]) == rm.refusal_class(None) == "unknown"


# -- the command: its refusals and what it prints ---------------------------------------------------------------------


def test_a_search_absent_or_unreadable_a_search_run_that_is_no_launcher_and_a_dot(tmp_path, monkeypatch, capsys):
    runs = tmp_path / "runs"
    # the launcher's folder holds no search folder: the search's fields are empty with no_search_folder
    run = s.write_chain_run(runs, "no_search_inside")
    holder = run / "search" / s.CHAIN_RUN_IDS["search"] / "search"
    for folder in list(holder.iterdir()):
        shutil.rmtree(folder)
    d = rm.measure(run)
    assert (d["hypervolume"]["value"], d["hypervolume"]["reason"]) == (None, "no_search_folder")
    assert {"field": "front_verified_points", "reason": "no_search_folder"} in d["empty"]
    assert d["identity"]["launcher_commits"] is None
    # two search folders and a manifest that names neither: load_run refuses, and the reason says so
    run = s.write_chain_run(runs, "two_searches")
    launcher = run / "search" / s.CHAIN_RUN_IDS["search"]
    (only,) = list((launcher / "search").iterdir())
    shutil.copytree(only, launcher / "search" / "a_second_made_up_search")
    manifest = json.loads((launcher / "run_manifest.json").read_text(encoding="utf-8"))
    for entry in manifest["invocations"]:
        entry["search_id"] = "named_by_none"
    (launcher / "run_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    d = rm.measure(run)
    assert (d["hypervolume"]["value"], d["hypervolume"]["reason"]) == (None, "search_unreadable")
    assert {"field": "pareto_front_sha256", "reason": "search_unreadable"} in d["empty"]
    assert any(p.endswith("not read (LoadError)") for p in d["problems"])
    # one search folder read: the launcher's commits are named beside the chain's
    d = rm.measure(s.write_chain_run(runs, "one_search"))
    assert d["identity"]["launcher_commits"] == [s.COMMIT] and d["hypervolume"]["reason"] is None
    # --search-run must name a launcher's run folder
    assert rm.main([str(run), "--out", str(tmp_path / "o1"), "--search-run", str(run / "accept")]) == 2
    assert not (tmp_path / "o1").exists()
    assert _printed(capsys) == [
        "refused: --search-run names no launcher's run folder (run_manifest.json or search/)"]
    # "." as the run folder: the files take the folder's own name
    monkeypatch.chdir(run)
    assert rm.main([".", "--out", str(tmp_path / "o2")]) == 0
    assert sorted(p.name for p in (tmp_path / "o2").iterdir()) == [
        "two_searches_consistency_sheet.md", "two_searches_measures.csv", "two_searches_measures.json"]
    _check_printed(_printed(capsys), tmp_path / "o2", "two_searches")  # after the last call too (193.4, item 4)


def test_an_out_inside_a_run_folder_or_a_git_tree_is_refused(tmp_path, capsys):
    run = s.write_chain_run(tmp_path / "runs", "standin_chain")
    separate = s.write_run(tmp_path / "runs", "separate_launcher", agents=True)
    repo = tmp_path / "repo"
    (repo / ".git").mkdir(parents=True)
    for out, extra in ((run / "measures", []), (repo / "deeper" / "out", []),
                       (separate / "out", ["--search-run", str(separate)])):
        assert rm.main([str(run), "--out", str(out), *extra]) == 2
        assert not out.exists()
    lines = _printed(capsys)
    assert lines == ["refused: --out lies inside a run folder", "refused: --out lies inside a git working tree",
                     "refused: --out lies inside a run folder"]
    assert rm.main([str(tmp_path / "missing"), "--out", str(tmp_path / "o")]) == 2
    assert _printed(capsys) == ["refused: the run folder does not exist"]  # after the last call too (193.4, item 4)


def _strip(line: str, roots: list[Path]) -> str:
    for root in roots:
        for form in {str(root), root.as_posix(), str(root.resolve()), root.resolve().as_posix()}:
            line = line.replace(form, "")
    return HEX64.sub("", line).replace(" sha256 ", " ")  # the word before a digest holds digits of its own


def test_nothing_printed_holds_a_value_and_no_transcript_is_taken(tmp_path, capsys):
    run = s.write_chain_run(tmp_path / "runs", "standin_chain")
    out = tmp_path / "out"
    assert rm.main([str(run), "--out", str(out), "--api-cost-usd", "12.34"]) == 0
    lines = _printed(capsys)
    names = [f"standin_chain_{x}" for x in ("measures.json", "measures.csv", "consistency_sheet.md")]
    assert [line.split()[0] for line in lines[:3]] == ["wrote"] * 3
    _check_printed(lines, out, "standin_chain")
    assert lines[-1] == "problems: 0"
    for line, name in zip(lines[:3], names, strict=True):
        path, digest = line.split()[1], line.split()[3]
        assert Path(path) == out / name and digest == hashlib.sha256((out / name).read_bytes()).hexdigest()
    for line in lines[:-1]:  # past the paths, the digests and the known names no digit: no value of the made-up run
        text = _strip(line, [tmp_path])
        for name in rm.FIELDS:
            text = text.replace(f" {name}:", " :")
        assert not re.search(r"\d", text), line
    assert "empty api_cost_usd: by_hand" not in lines
    for name in names:  # the transcripts and the command's inputs and argv hold the mark; no file written does
        assert s.TRANSCRIPT_MARK not in (out / name).read_text(encoding="utf-8")
    row = next(csv.DictReader((out / names[1]).read_text(encoding="utf-8").splitlines()))
    assert list(row) == list(rm.CSV_COLUMNS) and row["api_cost_usd"] == "12.34"
    assert all(row[name] == "" for name in rm.BY_HAND)
    assert _load(out / names[0])["format"] == rm.FORMAT


def test_combine_sums_the_runs_and_takes_the_costs_file(tmp_path, capsys):
    runs, out = tmp_path / "runs", tmp_path / "measures"
    first = s.write_chain_run(runs, "first")
    second = s.write_chain_run(runs, "second", fork="copied", remark="made up")
    for run in (first, second):
        assert rm.main([str(run), "--out", str(out)]) == 0
    costs = tmp_path / "costs.csv"
    costs.write_text("run,cost\nfirst,1.5\n", encoding="utf-8")
    table = tmp_path / "table"
    _printed(capsys)
    assert rm.main(["combine", str(out), "--out", str(table), "--costs", str(costs)]) == 0
    lines = _printed(capsys)
    _check_printed(lines, table)
    assert [line.split()[1] for line in lines[:3]] == [str(table / n) for n in
                                                       ("runs_measures.csv", "runs_agent_counts.csv", "runs_measures.json")]
    assert lines[3:] == ["empty api_cost_usd of second: by_hand", "problems: 0"]
    rows = list(csv.DictReader((table / "runs_measures.csv").read_text(encoding="utf-8").splitlines()))
    assert [(r["run_name"], r["api_cost_usd"], r["api_cost_source"]) for r in rows] == [
        ("first", "1.5", "costs file"), ("second", "", "")]
    counts = {r["agent"]: r for r in csv.DictReader((table / "runs_agent_counts.csv").read_text(encoding="utf-8").splitlines())}
    one = _load(out / "first_measures.json")["agents"]
    assert list(counts) == [*rm.AGENTS, "seven (all but the reader)", "all eight"]
    for name in rm.AGENTS:
        assert int(counts[name]["calls"]) == 2 * one["per_agent"][name]["calls"]
    assert int(counts["all eight"]["first_answers_refused"]) == 2 * one["totals"]["all_eight"]["first_answers_refused"]
    assert int(counts["seven (all but the reader)"]["tokens"]) == 2 * one["totals"]["seven"]["tokens"]
    assert rm.main(["combine", str(out), "--out", str(tmp_path / "repo" / "t")]) == 0  # no .git there
    (tmp_path / "repo2" / ".git").mkdir(parents=True)
    assert rm.main(["combine", str(out), "--out", str(tmp_path / "repo2" / "t")]) == 2
    _printed(capsys)
    for inside in (out, out / "inside"):  # its input folder, or a folder inside it
        assert rm.main(["combine", str(out), "--out", str(inside)]) == 2
    assert not (out / "inside").exists()
    assert _printed(capsys) == ["refused: --out is the folder of the measures files or lies inside it"] * 2


def test_it_runs_from_another_working_folder(tmp_path):
    run = s.write_chain_run(tmp_path / "runs", "standin_chain")
    out = tmp_path / "out"
    env = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "PYTHONDONTWRITEBYTECODE", "PYTHONWARNINGS")}
    tool = str(REPO / "tools" / "paper" / "run_measures.py")
    done = subprocess.run([sys.executable, "-B", "-W", "always", tool, str(run), "--out", str(out)], cwd=tmp_path,
                          env=env, capture_output=True, text=True, timeout=300, check=False)
    assert done.returncode == 0, done.stdout[-2000:]
    assert done.stderr == ""  # Python's warnings are off in the command (190.8, item 4)
    _check_printed(done.stdout.splitlines(), out, "standin_chain")
    assert sorted(p.name for p in out.iterdir()) == ["standin_chain_consistency_sheet.md", "standin_chain_measures.csv",
                                                     "standin_chain_measures.json"]
    done = subprocess.run([sys.executable, tool, str(run), "--out", str(tmp_path / "o2")], cwd=tmp_path, env=env,
                          capture_output=True, text=True, timeout=300, check=False)
    assert (done.returncode, done.stdout.splitlines(), done.stderr) == (2, ["refused: " + rm.NO_BYTECODE], "")
    assert not (tmp_path / "o2").exists()


def test_the_test_folder_patterns_of_the_other_paper_tools(tmp_path):
    assert "a_test*" in paper_tables.TEST_RUN_PATTERNS and "a_test*" in pack_run.TEST_RUN_PATTERNS
    assert paper_tables._forbidden_place(tmp_path / "runs" / "a_test_1_attempt1") == "a test's run folder"
    assert pack_run._forbidden_name("A_TEST_2") == "a test's run folder"
    assert paper_tables._forbidden_place(tmp_path / "runs" / "a_testbed") == "a test's run folder"  # rule 15: a_test*
    assert paper_tables._forbidden_place(tmp_path / "runs" / "the_a_test") is None


# -- the order of about 22:52 UTC: refusals, the reasons, the printed lines, the files --------------------------------


def test_a_run_not_ended_is_refused_and_an_interrupt_is_a_sign(tmp_path, capsys):
    run = s.write_chain_run(tmp_path / "runs", "still_running")
    with (run / "run_case_log.jsonl").open("a", encoding="utf-8") as handle:  # a further command, still running
        handle.write(json.dumps({"utc": "2026-12-02T04:00:00Z", "event": "start", "pid": 9, "search_only": True}) + "\n")
    out = tmp_path / "out"
    assert rm.main([str(run), "--out", str(out)]) == 2 and not out.exists()
    assert _printed(capsys) == ["refused: " + rm.NOT_ENDED]  # both cases: still running, or ended without records
    assert "may still run" in rm.NOT_ENDED and "ended without its records" in rm.NOT_ENDED
    bare = tmp_path / "runs" / "no_log"
    bare.mkdir()
    (bare / "status.jsonl").write_text("", encoding="utf-8")
    with pytest.raises(rm.Refused) as refused:
        rm.measure(bare)
    assert str(refused.value) == rm.LOG_UNREADABLE  # the log cannot be read: a text of its own
    (bare / "run_case_log.jsonl").write_text(json.dumps({"event": "note"}) + "\n", encoding="utf-8")
    with pytest.raises(rm.Refused, match="holds no start line"):
        rm.measure(bare)
    d = rm.measure(s.write_chain_run(tmp_path / "runs", "interrupted", interrupted=True))
    assert [(x["sign"], x["where"]) for x in d["autonomy"]["signs"]] == [
        ("interrupted", "run_case_log.jsonl"), ("interrupted", "level.json")]
    assert d["autonomy"]["autonomy_auto"] == "fail"


def test_an_earlier_command_without_an_end_and_a_search_run_inside_the_run_folder(tmp_path, capsys):
    run = s.write_chain_run(tmp_path / "runs", "gap", search_flags={"fake": True, "remark": "made up"})
    log = [json.loads(x) for x in (run / "run_case_log.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    log.insert(0, {"utc": "2026-12-01T23:00:00Z", "event": "start", "pid": 7, "search_only": False})
    (run / "run_case_log.jsonl").write_text("".join(json.dumps(x) + "\n" for x in log), encoding="utf-8")
    d = rm.measure(run)
    w = d["wall_time"]
    assert (w["commands_without_end"], w["value_s"], w["span_s"]) == (1, None, None)
    assert {"field": "wall_time_s", "reason": "command_without_end"} in d["empty"]
    assert {"field": "wall_span_s", "reason": "command_without_end"} in d["empty"]
    where = {(x["sign"], x["where"]) for x in d["autonomy"]["signs"]}
    assert {("fake", "run_case_command_search.json"), ("remark", "run_case_command_search.json")} <= where
    assert ("fake", "run_case_command.json") not in where and ("remark", "run_case_command.json") not in where
    inner = run / "search" / s.CHAIN_RUN_IDS["search"]
    out = tmp_path / "out"
    assert rm.main([str(run), "--out", str(out), "--search-run", str(inner)]) == 2 and not out.exists()
    assert _printed(capsys) == ["refused: --search-run lies inside the run folder"]


def test_a_copied_forks_tokens_and_the_new_columns_of_the_csv_file(tmp_path, capsys):
    run = s.write_chain_run(tmp_path / "runs", "copied", fork="copied")
    out = tmp_path / "out"
    assert rm.main([str(run), "--out", str(out)]) == 0
    _check_printed(_printed(capsys), out, "copied")
    data = _load(out / "copied_measures.json")
    assert (data["api_cost"]["fork_tokens"], data["api_cost"]["fork_tokens_stored"]) == (None, 5000)
    row = next(csv.DictReader((out / "copied_measures.csv").read_text(encoding="utf-8").splitlines()))
    assert row["fork_tokens"] == "" and "fork_tokens:copied_fork" in row["reasons"].split("; ")
    assert not re.search(r"\d", row["reasons"])  # codes only, no value
    assert row["problems_count"] == "0" and row["hv_verified_points_skipped"] == "0"
    totals = data["agents"]["totals"]
    assert (row["calls_without_record_seven"], row["calls_without_record_all"]) == (
        str(totals["seven"]["calls_without_record"]), str(totals["all_eight"]["calls_without_record"]))


def test_combine_refuses_a_run_twice_and_a_costs_file_without_its_header(tmp_path, capsys):
    runs, out = tmp_path / "runs", tmp_path / "measures"
    assert rm.main([str(s.write_chain_run(runs, "first")), "--out", str(out)]) == 0
    shutil.copy2(out / "first_measures.json", out / "copy_of_first_measures.json")
    _printed(capsys)
    assert rm.main(["combine", str(out), "--out", str(tmp_path / "t1")]) == 2 and not (tmp_path / "t1").exists()
    (out / "copy_of_first_measures.json").unlink()
    bad = tmp_path / "bad.csv"
    bad.write_text("name,usd\nfirst,1\n", encoding="utf-8")
    assert rm.main(["combine", str(out), "--out", str(tmp_path / "t2"), "--costs", str(bad)]) == 2
    assert not (tmp_path / "t2").exists()
    costs = tmp_path / "costs.csv"
    costs.write_text("run,cost\nfirst,1.5\nfirst,2.5\nshort\n\n", encoding="utf-8")
    assert rm.main(["combine", str(out), "--out", str(tmp_path / "t3"), "--costs", str(costs)]) == 0
    lines = _printed(capsys)
    assert lines[:2] == [
        "refused: one run name stands in two measures files: copy_of_first_measures.json and first_measures.json",
        "refused: the first line of the costs file is not the header run,cost"]
    assert [line.split()[0] for line in lines[2:5]] == ["wrote"] * 3 and lines[-1] == "problems: 2"
    rows = list(csv.DictReader((tmp_path / "t3" / "runs_measures.csv").read_text(encoding="utf-8").splitlines()))
    assert [(r["run_name"], r["api_cost_usd"]) for r in rows] == [("first", "1.5")]  # the first line of a run is kept
    assert len(_load(tmp_path / "t3" / "runs_measures.json")["problems"]) == 2


def test_the_wider_checks_of_out(tmp_path, capsys):
    run = s.write_chain_run(tmp_path / "runs", "standin_chain")
    held = tmp_path / "held"
    held.mkdir()
    (held / "status.jsonl").write_text("", encoding="utf-8")
    for out in (held / "deeper", tmp_path / "a_test_results" / "x"):
        assert rm.main([str(run), "--out", str(out)]) == 2 and not out.exists()
        assert rm.main(["combine", str(tmp_path), "--out", str(out)]) == 2 and not out.exists()
    lines = _printed(capsys)
    assert lines[0] == lines[1] == "refused: --out lies in a run folder: it or a folder above it holds status.jsonl"
    assert lines[2] == lines[3] and lines[2].startswith("refused: the --out folder ") and "a test's run folder" in lines[2]
    if os.name == "nt":  # a long-path prefix is removed before paths are compared
        assert rm._inside(Path("\\\\?\\" + str(run / "x")), run)
        assert rm._resolved(Path("\\\\?\\" + str(run))) == run.resolve()


def _make_link(link: Path, target: Path) -> bool:
    try:
        os.symlink(target, link, target_is_directory=True)
        return True
    except (OSError, NotImplementedError):
        pass
    if os.name == "nt":
        try:
            import _winapi

            _winapi.CreateJunction(str(target), str(link))
            return True
        except OSError:
            return False
    return False


def test_a_link_or_junction_in_the_run_folder_is_refused(tmp_path, capsys):
    run = s.write_chain_run(tmp_path / "runs", "standin_chain")
    target = tmp_path / "elsewhere"
    target.mkdir()
    if not _make_link(run / "fork" / "a_link", target):
        pytest.skip("this machine makes neither a symbolic link nor a junction")
    out = tmp_path / "out"
    assert rm.main([str(run), "--out", str(out)]) == 2 and not out.exists()
    assert _printed(capsys) == ["refused: the run folder holds a link or a junction"]


def test_a_failure_prints_its_class_alone_and_leaves_no_temporary_file(tmp_path, capsys, monkeypatch):
    run = s.write_chain_run(tmp_path / "runs", "standin_chain")

    def broken(*_args, **_kwargs):
        raise RuntimeError("a made-up message with a value, 12.34")

    with monkeypatch.context() as patch:
        patch.setattr(rm, "measure", broken)
        assert rm.main([str(run), "--out", str(tmp_path / "out")]) == 1
    assert _printed(capsys) == ["error: RuntimeError"]

    def no_rename(*_args, **_kwargs):
        raise PermissionError("made up")

    out = tmp_path / "out2"
    with monkeypatch.context() as patch:
        patch.setattr(rm.os, "replace", no_rename)
        assert rm.main([str(run), "--out", str(out)]) == 1
    assert _printed(capsys) == ["error: PermissionError"]
    assert list(out.iterdir()) == []  # nothing renamed, no temporary file left


def _tree(folder: Path) -> dict[str, tuple[int, int, str] | None]:
    return {p.relative_to(folder).as_posix(): (p.stat().st_size, p.stat().st_mtime_ns, hashlib.sha256(p.read_bytes()).hexdigest())
            if p.is_file() else None for p in sorted(folder.rglob("*"))}


def test_the_run_folder_is_unchanged_by_a_run(tmp_path, capsys):
    run = s.write_chain_run(tmp_path / "runs", "standin_chain")
    before = _tree(run)
    assert rm.main([str(run), "--out", str(tmp_path / "out")]) == 0
    assert _tree(run) == before
    _check_printed(_printed(capsys), tmp_path / "out", "standin_chain")  # its error output too (193.4, item 4)


def test_git_without_optional_locks_no_bytecode_and_a_print_that_never_fails(monkeypatch):
    seen = []

    def fake_run(args, **_kwargs):
        seen.append(list(args))
        return subprocess.CompletedProcess(args, 0, stdout="", stderr="")

    with monkeypatch.context() as patch:
        patch.setattr(rm.subprocess, "run", fake_run)
        rm._tool_commit()
        rm._tool_dirty()
    assert len(seen) == 2 and all(args[:2] == ["git", "--no-optional-locks"] for args in seen)
    text = (REPO / "tools" / "paper" / "run_measures.py").read_text(encoding="utf-8")
    assert text.index("sys.dont_write_bytecode = True") < text.index("import argparse") < text.index("from tools.paper")
    buffer = io.BytesIO()
    stream = io.TextIOWrapper(buffer, encoding="ascii", errors="strict", newline="\n")
    with monkeypatch.context() as patch:
        patch.setattr(sys, "stdout", stream)
        rm._say("wrote C:/caf\u00e9 sha256 x")
        stream.flush()
    assert buffer.getvalue() == b"wrote C:/caf? sha256 x\n"


# -- the order of amendment 190, 190.8, item 4 ------------------------------------------------------------------------


def test_a_launcher_folder_whose_last_invocation_has_not_ended_is_refused(tmp_path, capsys):
    runs = tmp_path / "runs"
    run = s.write_chain_run(runs, "chain")
    separate = s.write_run(runs, "separate_launcher", agents=True)
    path = separate / "run_manifest.json"
    manifest = _load(path)
    assert manifest["invocations"][-1].get("ended")  # the stand-in's search has ended
    manifest["invocations"][-1]["ended"] = f"done: {MARK}"  # the key's text is never printed
    path.write_text(json.dumps(manifest), encoding="utf-8")
    assert rm.main([str(separate), "--out", str(tmp_path / "o1")]) == 0
    assert rm.main([str(run), "--out", str(tmp_path / "o2"), "--search-run", str(separate)]) == 0
    assert not any(MARK in line for line in _printed(capsys))
    later = {k: v for k, v in manifest["invocations"][-1].items() if k != "ended"}  # a later one, still running
    for entry in (later, {**later, "ended": None}):
        path.write_text(json.dumps({**manifest, "invocations": [*manifest["invocations"], entry]}), encoding="utf-8")
        assert rm.main([str(separate), "--out", str(tmp_path / "o3")]) == 2
        assert rm.main([str(run), "--out", str(tmp_path / "o4"), "--search-run", str(separate)]) == 2
    assert not (tmp_path / "o3").exists() and not (tmp_path / "o4").exists()
    tail = "has no ended key: the search may still run, or it ended without its records"
    assert _printed(capsys) == [
        f"refused: the last invocation in run_manifest.json of the run folder {tail}",
        f"refused: the last invocation in run_manifest.json of the --search-run folder {tail}"] * 2
    path.write_text(json.dumps({**manifest, "invocations": []}), encoding="utf-8")
    assert rm.main([str(separate), "--out", str(tmp_path / "o5")]) == 2
    path.write_text("{ no json", encoding="utf-8")
    assert rm.main([str(separate), "--out", str(tmp_path / "o6")]) == 2
    assert _printed(capsys) == ["refused: run_manifest.json of the run folder holds no invocation",
                                "refused: run_manifest.json of the run folder cannot be read (it is missing or no JSON)"]


def test_copied_also_where_the_command_record_holds_fork_from(tmp_path):
    run = s.write_chain_run(tmp_path / "runs", "fork_from_only")
    command = _load(run / "run_case_command.json")
    command["fork_from"] = "C:/made/up/fork"
    (run / "run_case_command.json").write_text(json.dumps(command), encoding="utf-8")
    d = rm.measure(run)
    assert (d["wall_time"]["fork_mode"], d["wall_time"]["fork_copied"]) == ("run", True)
    assert (d["api_cost"]["fork_tokens"], d["api_cost"]["fork_tokens_stored"]) == (None, 5000)
    assert {"field": "fork_tokens", "reason": "copied_fork"} in d["empty"]
    assert {"field": "fork_minutes_stored", "reason": "copied_fork"} in d["empty"]
    d = rm.measure(s.write_chain_run(tmp_path / "runs", "not_copied"))
    assert d["wall_time"]["fork_copied"] is False and d["api_cost"]["fork_tokens"] == 5000


def test_a_keyboard_interrupt_and_warnings_print_one_line_or_none(tmp_path, capsys, monkeypatch):
    run = s.write_chain_run(tmp_path / "runs", "standin_chain")

    def interrupted(*_args, **_kwargs):
        raise KeyboardInterrupt

    with monkeypatch.context() as patch:
        patch.setattr(rm, "measure", interrupted)
        assert rm.main([str(run), "--out", str(tmp_path / "o1")]) == 1
        patch.setattr(rm, "combine", interrupted)
        assert rm.main(["combine", str(tmp_path / "runs"), "--out", str(tmp_path / "o2")]) == 1
    assert _printed(capsys) == ["error: KeyboardInterrupt"] * 2

    def warn_then_none():
        warnings.warn("a made-up warning with a value, 12.5")
        return None

    with warnings.catch_warnings(record=True) as seen, monkeypatch.context() as patch:
        warnings.simplefilter("always")
        patch.setattr(rm, "_tool_commit", warn_then_none)
        assert rm.main([str(run), "--out", str(tmp_path / "o3")]) == 0
        assert seen == []  # off while the command runs
        warnings.warn("after the command")
        assert len(seen) == 1  # and as before after it
    _check_printed(_printed(capsys), tmp_path / "o3", "standin_chain")


def test_python_without_b_is_refused(tmp_path, capsys, monkeypatch):
    run = s.write_chain_run(tmp_path / "runs", "standin_chain")
    monkeypatch.setattr(rm, "_bytecode_flag", lambda: 0)
    assert rm.main([str(run), "--out", str(tmp_path / "o1")]) == 2
    assert rm.main(["combine", str(tmp_path / "runs"), "--out", str(tmp_path / "o2")]) == 2
    assert _printed(capsys) == ["refused: " + rm.NO_BYTECODE] * 2
    assert not (tmp_path / "o1").exists() and not (tmp_path / "o2").exists()


def test_out_and_the_run_folder_checked_as_given_and_resolved(tmp_path, capsys):
    run = s.write_chain_run(tmp_path / "runs", "standin_chain")
    walled_target, plain_target = tmp_path / "a_test_target", tmp_path / "plain_target"
    walled_target.mkdir()
    plain_target.mkdir()
    plain_link, walled_link, run_link = tmp_path / "plain_link", tmp_path / "a_test_link", tmp_path / "run_link"
    if not (_make_link(plain_link, walled_target) and _make_link(walled_link, plain_target) and _make_link(run_link, run)):
        pytest.skip("this machine makes neither a symbolic link nor a junction")
    for out in (plain_link / "out", walled_link / "out"):  # a walled name only once resolved, or only as given
        assert rm.main([str(run), "--out", str(out)]) == 2
    assert rm.main([str(run_link), "--out", str(tmp_path / "o")]) == 2
    lines = _printed(capsys)
    assert all(line.startswith("refused: the --out folder ") and "a test's run folder" in line for line in lines[:2])
    assert lines[2] == "refused: the run folder is a link or a junction"
    assert not (walled_target / "out").exists() and not (plain_target / "out").exists()
    assert not (tmp_path / "o").exists()


def test_marks_planted_in_every_source_file_never_reach_the_output(tmp_path, capsys):
    run = s.write_chain_run(tmp_path / "runs", "planted")
    assert plant_marks(run) == sum(1 for x in run.rglob("*") if x.is_file()) >= 30
    out, table = tmp_path / "out", tmp_path / "table"
    assert rm.main([str(run), "--out", str(out), "--api-cost-usd", "1.5"]) == 0
    captured = capsys.readouterr()
    assert MARK not in captured.out and captured.err == ""
    _check_printed(captured.out.splitlines(), out, "planted")
    assert MARK in (out / "planted_measures.json").read_text(encoding="utf-8")  # read and written, never printed
    assert rm.main(["combine", str(out), "--out", str(table)]) == 0
    captured = capsys.readouterr()
    assert MARK not in captured.out and captured.err == ""
    _check_printed(captured.out.splitlines(), table)


# -- the order of amendment 193, 193.4, item 4 ------------------------------------------------------------------------


def test_the_last_line_is_printed_outside_the_except_block_and_the_hook_prints_the_class_alone(tmp_path, capsys,
                                                                                              monkeypatch):
    run = s.write_chain_run(tmp_path / "runs", "standin_chain")
    said = []

    def failing_say(text):
        said.append(text)
        raise OSError("the output is gone")

    def broken(*_args, **_kwargs):
        raise RuntimeError(f"a made-up message with a value of the run, {MARK}")

    def refusing(*_args, **_kwargs):
        raise rm.Refused("a made-up refusal")

    for name, body, argv, line in (
        ("measure", broken, [str(run), "--out", str(tmp_path / "o1")], "error: RuntimeError"),
        ("measure", refusing, [str(run), "--out", str(tmp_path / "o2")], "refused: a made-up refusal"),
        ("combine", broken, ["combine", str(tmp_path / "runs"), "--out", str(tmp_path / "o3")], "error: RuntimeError"),
    ):
        with monkeypatch.context() as patch:
            patch.setattr(rm, name, body)
            patch.setattr(rm, "_say", failing_say)
            with pytest.raises(OSError) as caught:
                rm.main(argv)
        assert said[-1] == line
        # raised outside every except block: no earlier error is chained to it, so none can reach a traceback
        assert caught.value.__context__ is None and caught.value.__cause__ is None
    assert _printed(capsys) == []
    # the interpreter's hook as a command: the class alone, never the message or a chained error
    chained = OSError("the output is gone")
    chained.__context__ = RuntimeError(MARK)
    rm._class_alone(OSError, chained, None)
    assert _printed(capsys) == ["error: OSError"]

    class Gone(io.StringIO):
        def write(self, _text):
            raise OSError("gone")

    with monkeypatch.context() as patch:
        patch.setattr(sys, "stdout", Gone())
        rm._class_alone(KeyboardInterrupt, KeyboardInterrupt(), None)
    captured = capsys.readouterr()
    assert (captured.out, captured.err) == ("", "error: KeyboardInterrupt\n")  # the error output where the output fails


DRIVER = '''import runpy
import sys
from pathlib import Path

sys.path.insert(0, sys.argv[1])
from tools.paper import results_index as ri


def failing(path, notes):  # an error inside the measuring whose message holds the planted run's own text
    raise ValueError((Path(path) / "level.json").read_text(encoding="utf-8"))


ri._chain_level = failing
tool = sys.argv[2]
sys.argv = [tool, *sys.argv[3:]]
runpy.run_path(tool, run_name="__main__")
'''
"""Runs the tool as a command (``__main__``, its hooks set) with a reader of the run that fails."""


def test_as_a_command_an_error_while_its_line_prints_shows_no_message_of_the_run(tmp_path):
    run = s.write_chain_run(tmp_path / "runs", "planted")
    plant_marks(run)
    assert MARK in (run / "level.json").read_text(encoding="utf-8")
    driver = tmp_path / "driver.py"
    driver.write_text(DRIVER, encoding="utf-8")
    command = [sys.executable, "-I", "-B", str(driver), str(REPO), str(REPO / "tools" / "paper" / "run_measures.py"),
               str(run)]
    # the output as usual: the class alone, nothing written, an empty error output
    done = subprocess.run([*command, "--out", str(tmp_path / "o1")], capture_output=True, text=True, encoding="utf-8",
                          errors="replace", cwd=tmp_path, timeout=300, check=False)
    assert (done.returncode, done.stdout.splitlines(), done.stderr) == (1, ["error: ValueError"], "")
    assert not (tmp_path / "o1").exists()
    # an output that cannot be written: the line fails as it prints, outside the except block; the hooks print the
    # class alone on the error output, and no message of the run, no traceback and no chained error reach it
    unwritable = tmp_path / "unwritable.txt"
    unwritable.write_text("", encoding="utf-8")
    with unwritable.open("rb") as handle:  # opened for reading: every write to it fails
        done = subprocess.run([*command, "--out", str(tmp_path / "o2")], stdout=handle, stderr=subprocess.PIPE,
                              text=True, encoding="utf-8", errors="replace", cwd=tmp_path, timeout=300, check=False)
    lines = done.stderr.splitlines()
    assert done.returncode != 0 and lines, done.returncode
    assert all(re.fullmatch(r"error: [A-Za-z_][A-Za-z0-9_]*", line) for line in lines), len(lines)
    assert MARK not in done.stderr and "Traceback" not in done.stderr
    assert not (tmp_path / "o2").exists()


def test_a_planted_run_that_fails_inside_the_measuring_prints_its_class_alone(tmp_path, capsys, monkeypatch):
    run = s.write_chain_run(tmp_path / "runs", "planted")
    plant_marks(run)
    raised = []

    def failing(path, _notes):  # an error whose message holds the run's own text, the planted marks with it
        error = ValueError((Path(path) / "level.json").read_text(encoding="utf-8"))
        raised.append(error)
        raise error

    monkeypatch.setattr(rm.ri, "_chain_level", failing)
    assert rm.main([str(run), "--out", str(tmp_path / "out")]) == 1
    assert len(raised) == 1 and MARK in str(raised[0])
    assert _printed(capsys) == ["error: ValueError"] and not (tmp_path / "out").exists()


def _set_last_invocation(launcher: Path, **fields) -> None:
    """The launcher's ``run_manifest.json`` with its last invocation changed; ``...`` removes a key."""
    path = launcher / "run_manifest.json"
    manifest = _load(path)
    last = {k: v for k, v in manifest["invocations"][-1].items() if fields.get(k, None) is not ...}
    last.update({k: v for k, v in fields.items() if v is not ...})
    manifest["invocations"][-1] = last
    path.write_text(json.dumps(manifest), encoding="utf-8")


SEARCH_FIELDS = ("paper_summary_sha256", "pareto_front_sha256", "front_verified_points", "front_points",
                 "front_verification", "hv_verified_front", "final_hv_search_rows")


def test_the_measured_launchers_end_not_ended_inside_a_chain_and_not_done(tmp_path, capsys):
    runs = tmp_path / "runs"
    run = s.write_chain_run(runs, "cut")
    launcher = _launcher(run)
    d = rm.measure(run)
    assert d["search_end"] == {"launcher": s.CHAIN_RUN_IDS["search"], "end": "done"}
    assert not any(x["field"] == "search_end" for x in d["reasons"])
    # a search child that the chain ended at its deadline: its last invocation has no ended (absent, None), or its
    # manifest cannot be read; the run is read, and the search's fields are empty with a code of their own
    for i, case in enumerate(({"ended": ...}, {"ended": None}, None)):
        if case is None:
            (launcher / "run_manifest.json").write_text("{ no json", encoding="utf-8")
        else:
            _set_last_invocation(launcher, **case)
        out = tmp_path / f"cut_{i}"
        assert rm.main([str(run), "--out", str(out)]) == 0
        lines = _printed(capsys)
        _check_printed(lines, out, "cut")
        assert {f"empty {field}: search_not_ended" for field in SEARCH_FIELDS} <= set(lines)
        d = _load(out / "cut_measures.json")
        assert d["search_end"] == {"launcher": s.CHAIN_RUN_IDS["search"], "end": "not_ended"}
        assert (d["front"]["verified_points"], d["hypervolume"]["value"], d["identity"]["launcher_commits"]) == (
            None, None, None)
        assert d["convergence"]["value"] == "pass" and d["agents"]["totals"]["all_eight"]["calls"] > 0  # the rest read
    # an end that does not begin with "done:" (an exit 9, a stop), inside a chain, as a separate search and as the run
    # folder: read as it stands, with a reason beside it; the text is compared in code and never printed
    run = s.write_chain_run(runs, "stopped")
    _set_last_invocation(_launcher(run), ended=f"stop: wall deadline reached (240 min); resumable {MARK}")
    plain = s.write_chain_run(runs, "plain", search=False)
    separate = s.write_run(runs, "stopped_launcher", agents=True, exit_code=9)
    for name, argv in (("stopped", [str(run)]), ("plain", [str(plain), "--search-run", str(separate)]),
                       ("stopped_launcher", [str(separate)])):
        out = tmp_path / f"o_{name}"
        assert rm.main([*argv, "--out", str(out)]) == 0
        lines = _printed(capsys)
        _check_printed(lines, out, name)
        assert "reason search_end: launcher_not_done" in lines and not any(MARK in line for line in lines)
        d = _load(out / f"{name}_measures.json")
        assert d["search_end"]["end"] == "not_done" and d["front"]["verified_points"] is not None
        assert {"field": "search_end", "reason": "launcher_not_done"} in d["reasons"]


def test_the_sign_of_more_than_one_launcher_invocation_leaves_out_a_dry_run(tmp_path):
    run = s.write_chain_run(tmp_path / "runs", "dry_then_start")
    path = _launcher(run) / "run_manifest.json"
    manifest = _load(path)
    start = manifest["invocations"][-1]
    dry = {**start, "run_id": "a_made_up_dry_run", "ended": "dry run: every check passed; no HYSYS started"}
    unended = {k: v for k, v in start.items() if k != "ended"}
    for invocations, expected in (([dry, start], False), ([dry, dry, start], False), ([start], False),
                                  ([dry, start, {**start, "run_id": "a_made_up_resume"}], True), ([unended, start], True)):
        path.write_text(json.dumps({**manifest, "invocations": invocations}), encoding="utf-8")
        signs = [x["sign"] for x in rm.measure(run)["autonomy"]["signs"]]
        assert ("launcher_invocations_more_than_one" in signs) is expected, invocations


def _hold_unshared(path: Path):
    """Open ``path`` on Windows with no sharing, so that every other open of it fails until the handle is
    closed; returns the function that closes it, or None where this cannot be done here."""
    if os.name != "nt":
        return None
    import ctypes
    from ctypes import wintypes

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CreateFileW.restype = wintypes.HANDLE
    kernel32.CreateFileW.argtypes = (wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID, wintypes.DWORD,
                                     wintypes.DWORD, wintypes.HANDLE)
    kernel32.CloseHandle.argtypes = (wintypes.HANDLE,)
    handle = kernel32.CreateFileW(str(path), 0x80000000, 0, None, 3, 0x80, None)  # read, no sharing, existing
    if handle in (None, wintypes.HANDLE(-1).value):
        return None
    return lambda: kernel32.CloseHandle(handle)


def test_a_log_that_cannot_be_opened_is_refused(tmp_path, capsys):
    run = s.write_chain_run(tmp_path / "runs", "standin_chain")
    log = run / "run_case_log.jsonl"
    release = _hold_unshared(log)
    if release is None:  # elsewhere: no permission to read it, where the user is not one that reads every file
        log.chmod(0)
        if os.access(log, os.R_OK):
            log.chmod(0o644)
            pytest.skip("this machine lets the test read a file that it cannot keep from being opened")

        def release():
            log.chmod(0o644)

    try:
        with pytest.raises(OSError):
            log.read_bytes()  # the log cannot be opened
        assert rm.main([str(run), "--out", str(tmp_path / "out")]) == 2
    finally:
        release()
    assert _printed(capsys) == ["refused: " + rm.LOG_UNREADABLE] and not (tmp_path / "out").exists()
    assert rm.main([str(run), "--out", str(tmp_path / "out")]) == 0  # once it can be opened, the run is read
    _check_printed(_printed(capsys), tmp_path / "out", "standin_chain")


def test_an_out_through_a_link_alone_a_search_run_junction_and_a_linked_folder_above_the_run(tmp_path, capsys):
    runs = tmp_path / "runs"
    run = s.write_chain_run(runs, "standin_chain")
    separate = s.write_run(runs, "separate_launcher", agents=True)
    tree, held, links = tmp_path / "a_tree", tmp_path / "a_run", tmp_path / "links"
    (tree / ".git").mkdir(parents=True)
    (tree / "inner").mkdir()
    (held / "inner").mkdir(parents=True)
    (held / "run_manifest.json").write_text("{}", encoding="utf-8")
    links.mkdir()
    if not (_make_link(links / "to_tree", tree / "inner") and _make_link(links / "to_run", held / "inner")
            and _make_link(links / "to_launcher", separate) and _make_link(links / "to_runs", runs)):
        pytest.skip("this machine makes neither a symbolic link nor a junction")
    measures = tmp_path / "measures"
    assert rm.main([str(run), "--out", str(measures)]) == 0
    _check_printed(_printed(capsys), measures, "standin_chain")
    for out in (links / "to_tree" / "out", links / "to_run" / "out"):  # only the resolved path reaches .git or the file
        assert rm.main([str(run), "--out", str(out)]) == 2
        assert rm.main(["combine", str(measures), "--out", str(out)]) == 2
    assert rm.main([str(run), "--out", str(tmp_path / "o1"), "--search-run", str(links / "to_launcher")]) == 2
    assert _printed(capsys) == ["refused: --out lies inside a git working tree"] * 2 + [
        "refused: --out lies in a run folder: it or a folder above it holds run_manifest.json"] * 2 + [
        "refused: the --search-run folder is a link or a junction"]
    assert not (tree / "inner" / "out").exists() and not (held / "inner" / "out").exists()
    assert not (tmp_path / "o1").exists()
    # the check on the path as given looks at the folder itself and at no part above it: a run reached through a
    # linked folder above it is read, on its resolved path
    assert rm.main([str(links / "to_runs" / "standin_chain"), "--out", str(tmp_path / "o2")]) == 0
    _check_printed(_printed(capsys), tmp_path / "o2", "standin_chain")


# -- copies of the committed development runs, in run-folder layout -------------------------------------------------


PLACES = {"acceptance.json": "accept", "review.json": "accept", "d0_record.json": "d0", "loop_result.json": "loop"}


def dev_layout(flat: Path, dest: Path, search_flat: Path | None = None) -> Path:
    """A committed development run's flat files in the layout of a run folder: the command record,
    ``status.jsonl``, ``run_case_log.jsonl`` and ``level.json`` at the top (those of the search's
    copy when given: its files hold the attempt's lines and the search's after them), each stage's
    file under ``<stage>/<run_id>/``, and the search's files in the launcher's run folder
    ``search/<run_id>/`` with its search folder (and an empty E1 ledger, which is not committed)."""
    dest.mkdir(parents=True)
    last = search_flat or flat
    for source in (flat, last):  # a committed copy may lack its command record
        if (source / "run_case_command.json").is_file():
            shutil.copy2(source / "run_case_command.json", dest / "run_case_command.json")
            break
    for name in ("status.jsonl", "run_case_log.jsonl", "level.json"):
        shutil.copy2(last / name, dest / name)
    lines = [json.loads(x) for x in (dest / "status.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    ids = {x["stage"]: x["run_id"] for x in lines if isinstance(x.get("run_id"), str)}
    for name, stage in PLACES.items():
        if (flat / name).is_file() and stage in ids:
            (dest / stage / ids[stage]).mkdir(parents=True, exist_ok=True)
            shutil.copy2(flat / name, dest / stage / ids[stage] / name)
    if search_flat is not None:
        launcher = dest / "search" / ids["search"]
        launcher.mkdir(parents=True)
        shutil.copy2(search_flat / "run_manifest.json", launcher / "run_manifest.json")
        search_id = _load(search_flat / "paper_summary.json").get("search_id") or next(
            e["search_id"] for e in reversed(_load(search_flat / "run_manifest.json")["invocations"]) if e.get("search_id"))
        folder = launcher / "search" / search_id
        folder.mkdir(parents=True)
        for name in ("paper_summary.json", "pareto_front.json", "search.json", "a4_summary.json"):
            if (search_flat / name).is_file():
                shutil.copy2(search_flat / name, folder / name)
        (folder / "evaluations.jsonl").write_text("", encoding="utf-8")
    return dest


def _expected_convergence(acceptance: Path) -> str:
    lines = {x["id"]: x["passed"] for x in _load(acceptance)["blocking"]}
    return "pass" if all(lines.get(n) is True for n in ("B1", "B2", "B5")) else "fail"


@pytest.mark.skipif(not DEV_CHAIN.is_dir(), reason="this tree holds no committed development run")
def test_a_copy_of_a_committed_development_chain_run(tmp_path, capsys):
    run = dev_layout(DEV_CHAIN, tmp_path / "runs" / "dev_chain")
    d = rm.measure(run)
    command = _load(DEV_CHAIN / "run_case_command.json")
    assert (d["identity"]["kind"], d["identity"]["case"], d["identity"]["commit"]) == (
        command["kind"], command["case"], command["commit"])
    level = _load(DEV_CHAIN / "level.json")["level"]
    assert d["level"]["value"] == (f"L{level}" if isinstance(level, int) else level)
    assert d["convergence"]["value"] == _expected_convergence(DEV_CHAIN / "acceptance.json")
    record = _load(DEV_CHAIN / "d0_record.json")
    k = d["consistency"]
    assert k["source"] == "d0_record.json"
    assert k["counts"]["components"] == len(record["basis_change"]["components_after"])
    assert k["counts"]["units"] >= len(record["structure_operations"]) and k["counts"]["streams"] > 0
    assert k["counts"]["connections"] > 0
    copied = any(x.get("stage") == "fork" and x.get("mode") == "copied" for x in
                 (json.loads(y) for y in (DEV_CHAIN / "status.jsonl").read_text(encoding="utf-8").splitlines() if y.strip()))
    assert ("copied_fork" in [x["sign"] for x in d["autonomy"]["signs"]]) == (copied or bool(command.get("fork_from")))
    assert d["front"]["verified_points"] is None and d["hypervolume"]["reason"] == "no_search_folder"
    assert d["wall_time"]["chain_s"] is not None and d["wall_time"]["commands"] == 1
    sheet = rm.write_measures(d, tmp_path / "out")
    assert [p.name for p, _ in sheet] == ["dev_chain_measures.json", "dev_chain_measures.csv",
                                          "dev_chain_consistency_sheet.md"]
    printed = tmp_path / "printed"  # the command on the same copy: only lines of the fixed kinds (190.8, item 4)
    assert rm.main([str(run), "--out", str(printed)]) == 0
    _check_printed(_printed(capsys), printed, "dev_chain")


@pytest.mark.skipif(not (DEV_ORACLE.is_dir() and DEV_ORACLE_SEARCH.is_dir()),
                    reason="this tree holds no committed development run with its search")
def test_a_copy_of_a_committed_development_run_with_its_search(tmp_path, capsys):
    run = dev_layout(DEV_ORACLE, tmp_path / "runs" / "dev_search", DEV_ORACLE_SEARCH)
    d = rm.measure(run)
    level = _load(DEV_ORACLE_SEARCH / "level.json")["level"]
    assert d["level"]["value"] == (f"L{level}" if isinstance(level, int) else level)
    assert d["convergence"]["value"] == _expected_convergence(DEV_ORACLE / "acceptance.json")
    summary = DEV_ORACLE_SEARCH / "paper_summary.json"
    assert d["identity"]["paper_summary_sha256"] == hashlib.sha256(summary.read_bytes()).hexdigest()
    assert d["wall_time"]["commands"] == 2
    no_record = not (DEV_ORACLE / "run_case_command.json").is_file() and not (DEV_ORACLE_SEARCH / "run_case_command.json").is_file()
    assert ("no_command_record" in [x["sign"] for x in d["autonomy"]["signs"]]) == no_record
    assert not {"live_llm_not_on", "agents_not_on"} & {x["sign"] for x in d["autonomy"]["signs"]} or not no_record
    if d["front"]["not_shown"] is False and (DEV_ORACLE_SEARCH / "pareto_front.json").is_file():
        points = _load(DEV_ORACLE_SEARCH / "pareto_front.json")["points"]
        assert d["front"]["verified_points"] == sum(1 for p in points if p.get("verified") is True)
    assert d["front"]["verification"] == (_load(summary).get("front") or {}).get("verification")
    # the run's frame file is not committed: no hypervolume, and a reason
    assert d["hypervolume"]["value"] is None and d["hypervolume"]["reason"] == "no_frame_in_run_folder"
    assert d["hypervolume"]["final_hv_search_rows"] == _load(summary).get("final_hv")
    printed = tmp_path / "printed"  # the command on the same copy: only lines of the fixed kinds (190.8, item 4)
    assert rm.main([str(run), "--out", str(printed)]) == 0
    _check_printed(_printed(capsys), printed, "dev_search")
