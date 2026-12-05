"""Stand-in tests of the results index (tools/paper/results_index.py).

Run folders from ``standin_run`` (made-up numbers). No HYSYS, no model call.
"""

from __future__ import annotations

import hashlib
import json

from tools.paper import results_index as ri

from . import standin_run as s


def test_an_agent_driven_run_of_record_gets_its_level_outcome_agents_and_hashes(tmp_path):
    folder = s.write_run(tmp_path, "cs_min_1", agents=True, record_check={"passed": True})
    row = ri.index_row(folder)
    assert row.case == s.CASE and row.folder == "cs_min_1"
    assert row.commit == s.COMMIT[:12] and row.arm == "engine" and row.seed == "1"
    assert row.level == "L4*" and row.level_source == "search evidence"
    assert row.outcome == "exit 0: done (solve_budget)"
    assert row.agents.startswith("A1, A2, A3 from the model; A4 model at the crash")
    assert "A4 at other kinds of trigger: 1 fallback(s), 0 error(s), 0 not asked" in row.agents
    assert row.a4_not_from_model_other_crashes == "0"
    assert row.front_counts_source == "computed" and row.front_counts["strict_front_points"] == int(row.front)
    assert row.llm_calls_sha256 == hashlib.sha256((folder / "agents" / "llm_calls.jsonl").read_bytes()).hexdigest()
    assert row.record_check_sha256 == hashlib.sha256((folder / "record_check.json").read_bytes()).hexdigest()
    assert row.record_check == "pass"
    assert int(row.front) > 0


def test_steps_and_comparison_arms_are_listed_with_what_they_lack(tmp_path):
    off = ri.index_row(s.write_run(tmp_path, "cs_off_1"))
    assert off.level == "L3*" and off.agents == "agents off" and off.a4_not_from_model_other_crashes == "-"
    assert any("not L4: no A3 record" in n for n in off.notes)
    random = ri.index_row(s.write_run(tmp_path, "cs_random_1", arm="random"))
    assert random.level == "-" and random.front == "-"
    fell = ri.index_row(s.write_run(tmp_path, "cs_min_2", agents=True, a1="fallback", a4_crash=None))
    assert "A1 fallback (rejected_3)" in fell.agents and "A4 not_asked at the crash" in fell.agents
    # a crash that HYSYS suffered by itself, not asked: counted in its own column, and the run is done
    crash = ri.index_row(s.write_run(tmp_path, "cs_min_crash", agents=True, natural_crash="not_asked"))
    assert crash.a4_not_from_model_other_crashes == "1" and crash.outcome.startswith("exit 0: done")
    assert "A4 model at the crash" in crash.agents and "0 not asked" in crash.agents
    late = ri.index_row(s.write_run(tmp_path, "cs_min_3", agents=True, exit_code=6))
    assert late.outcome == "exit 6: wall deadline reached (resumable)"
    no_f2 = ri.index_row(s.write_run(tmp_path, "cs_min_4", agents=True, f2=False))
    assert no_f2.level == "L3*" and any("F2's tables" in n for n in no_f2.notes)


def test_a_chain_folder_is_read_by_its_level_file_and_stop_record(tmp_path):
    chain = tmp_path / "c_oracle_1"
    chain.mkdir()
    (chain / "level.json").write_text(json.dumps({"level": "L2", "evidence": ["gate_record.json"]}), encoding="utf-8")
    (chain / "stop_record_public.json").write_text(
        json.dumps({"stage": "search", "error_class": "MadeUpStop", "code_file": "x.py", "line": 12}),
        encoding="utf-8",
    )
    row = ri.index_row(chain, case="oracle-standin")
    assert row.level == "L2" and row.level_source == "level.json"
    assert row.outcome == "stopped at search MadeUpStop (x.py:12); no search folder"
    # the launcher's folder one level down, and a level file that claims more than it shows
    chain2 = tmp_path / "c_oracle_2"
    chain2.mkdir()
    s.write_run(chain2, "search_run")  # agents off: the evidence shows L3
    (chain2 / "level.json").write_text(json.dumps({"level": "L4"}), encoding="utf-8")
    row = ri.index_row(chain2)
    assert row.level == "L4" and row.arm == "engine"
    assert any("level.json says L4; the search evidence read here shows L3" in n for n in row.notes)


def test_the_chain_folders_search_run_two_levels_down_is_found(tmp_path):
    chain = tmp_path / "c_oracle_5"
    (chain / "search").mkdir(parents=True)
    s.write_run(chain / "search", "20261204T010000Z-aaaaaa", agents=True, record_check={"passed": True})
    (chain / "level.json").write_text(json.dumps({"level": "L4"}), encoding="utf-8")
    row = ri.index_row(chain)
    assert row.arm == "engine" and row.commit == s.COMMIT[:12] and row.record_check == "pass"
    assert row.level == "L4" and not any("disagree" in n or "says L4" in n for n in row.notes)
    # two tries of the stage: the newest run id is read, and a note says so
    s.write_run(chain / "search", "20261204T020000Z-bbbbbb", seed=2)
    row = ri.index_row(chain)
    assert row.seed == "2" and any("2 launcher folders inside; search/20261204T020000Z-bbbbbb is read" in n for n in row.notes)
    # a try that stopped before its search: only the agents' folder, two levels down
    chain2 = tmp_path / "c_oracle_6"
    (chain2 / "search" / "20261204T030000Z-cccccc" / "agents").mkdir(parents=True)
    row = ri.index_row(chain2)
    assert row.folder == "c_oracle_6" and "no search folder" not in row.outcome
    empty = tmp_path / "c_oracle_7"
    (empty / "search").mkdir(parents=True)
    assert "no search folder" in ri.index_row(empty).outcome  # the contrast: nothing begun


def test_no_folder_is_dropped(tmp_path):
    broken = s.write_run(tmp_path, "cs_min_5")
    [search] = (broken / "search").iterdir()
    lines = (search / "evaluations.jsonl").read_bytes().split(b"\n")
    lines[1] = b"not json"
    (search / "evaluations.jsonl").write_bytes(b"\n".join(lines))
    row = ri.index_row(broken)
    assert row.outcome.startswith("unreadable:")
    assert ri.index_row(tmp_path / "never_made").outcome == "folder missing"


def test_one_table_per_case_and_the_command_line(tmp_path, capsys):
    a = s.write_run(tmp_path, "cs_min_1", agents=True, record_check={"lines": [{"line": 1, "pass": True}, {"line": 2, "pass": False}]})
    b = s.write_run(tmp_path, "cs_random_1", arm="random")
    rows = [ri.index_row(a), ri.index_row(b, case="other")]
    text = ri.markdown(rows)
    assert text.count("## Case `") == 2 and "## Case `other`" in text and f"## Case `{s.CASE}`" in text
    assert "fail (lines 2)" in text
    # amendment 140 (140.1, item 5; 140.2, item 7): the index says that rows may lie on different bases and sheets
    assert "two different accepted bases" in text and "from version 3 of the sheets on" in text
    listing = tmp_path / "runs.txt"
    listing.write_text(f"# the tries\n{a}\n{b}\n", encoding="utf-8")
    out = tmp_path / "index" / "results_index.md"
    assert ri.main(["--from-file", str(listing), "--out", str(out), "--json", str(tmp_path / "index" / "rows.json")]) == 0
    written = out.read_text(encoding="utf-8")
    assert "| cs_min_1 |" in written and "| cs_random_1 |" in written
    assert "| agents that acted from the model | A4 not from the model at other crashes |" in written
    # amendment 157, 157.4, item 4: the delivered epsilon-front and its counts, with their source under the table
    assert (
        "| level | epsilon-front (delivered) | outside eps (objective / any) | plain Pareto | distinct designs | "
        "solved again / not delivered | outcome |"
    ) in written
    assert "cs_min_1: computed here from" in written and "cs_random_1: none" in written
    rows_json = json.loads((tmp_path / "index" / "rows.json").read_text(encoding="utf-8"))
    assert [r["folder"] for r in rows_json["rows"]] == ["cs_min_1", "cs_random_1"]
    assert ri.main([]) == 2
    assert ri.main([str(a), "--out", str(a / "index.md")]) == 2
    assert not (a / "index.md").exists()
    capsys.readouterr()


# -- the review's findings (2 Dec) ----------------------------------------------------------------


def test_the_launchers_exit_codes_10_and_11_are_named(tmp_path):
    a4_stop = ri.index_row(s.write_run(tmp_path, "cs_min_10", agents=True, exit_code=10))
    assert a4_stop.outcome == "exit 10: stopped by A4 (resumable)"
    step = ri.index_row(s.write_run(tmp_path, "cs_min_11", agents=True, a2="fallback", exit_code=11))
    assert step.outcome == "exit 11: a try of record ended on a fallback of A1, A2 or A3 (a step)"


def test_a_try_stopped_by_a1s_fallback_before_the_search_is_listed_with_commit_and_agents(tmp_path):
    row = ri.index_row(s.write_early_stop(tmp_path, "cs_min_12"))
    assert row.commit == s.COMMIT[:12]
    assert row.outcome.startswith("stopped before the search: A1 fallback (rejected_3)")
    assert "A1 fallback (rejected_3)" in row.agents and row.agents_on
    assert row.llm_calls_sha256


def test_level_files_without_a_level_and_disagreements_below_l3_are_noted(tmp_path):
    chain = tmp_path / "c_oracle_3"
    chain.mkdir()
    (chain / "level.json").write_text(json.dumps({"level": None}), encoding="utf-8")
    row = ri.index_row(chain)
    assert row.level == "none" and any("names no level" in n for n in row.notes)
    chain2 = tmp_path / "c_oracle_4"
    chain2.mkdir()
    s.write_run(chain2, "search_run", budget=5)  # too small for all four phases: below L3
    (chain2 / "level.json").write_text(json.dumps({"level": "L3"}), encoding="utf-8")
    row = ri.index_row(chain2)
    assert any("level.json says L3; the search evidence read here shows below L3" in n for n in row.notes)


def test_an_unexpected_error_in_one_folder_never_drops_it(tmp_path, monkeypatch):
    good = s.write_run(tmp_path, "cs_min_13")
    bad = s.write_run(tmp_path, "cs_min_14")
    real = ri.lr.load_run

    def load(path, **kwargs):
        if path.name == "cs_min_14":
            raise RuntimeError("made-up failure")
        return real(path, **kwargs)

    monkeypatch.setattr(ri.lr, "load_run", load)
    rows = [ri.index_row(good), ri.index_row(bad)]
    assert rows[1].outcome == "unreadable: RuntimeError: made-up failure"
    assert "| cs_min_14 |" in ri.markdown(rows)


def test_the_check_commands_record_and_every_commit_are_shown(tmp_path):
    folder = s.write_run(
        tmp_path,
        "cs_min_15",
        agents=True,
        record_check={
            "format": "a-s1-record-check-1",
            "items": [{"item": 1, "status": "tag pending"}, {"item": 2, "status": "fail"}, {"item": 3, "status": "pass"}],
            "passed": False,
        },
    )
    assert ri.index_row(folder).record_check == "fail (items 2)"
    (folder / "record_check.json").write_text(
        json.dumps({"items": [{"item": 1, "status": "tag pending"}, {"item": 2, "status": "pass"}], "passed": True}),
        encoding="utf-8",
    )
    assert ri.index_row(folder).record_check == "pass (tag pending)"
    manifest = json.loads((folder / "run_manifest.json").read_text(encoding="utf-8"))
    first = json.loads(json.dumps(manifest["invocations"][0]))
    first["launcher"]["code_commit"] = "f" * 40
    manifest["invocations"].insert(0, first)
    (folder / "run_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    row = ri.index_row(folder)
    assert row.commit == f"{'f' * 12} / {s.COMMIT[:12]}"
    assert any("2 commits" in n for n in row.notes)


def test_a_front_file_that_the_run_does_not_vouch_for_is_not_shown(tmp_path):
    """Amendment 165, 165.6, item 2: where the summary shows that F1 delivered nothing, the
    index cell shows no point of the ``pareto_front.json`` in the folder, and the line under
    the table says that the file stands there and is not shown, and why."""
    row = ri.index_row(s.without_delivery(s.write_run(tmp_path, "cs_min_9")))
    assert row.front == "0" and row.front_counts_source == "none" and not row.level.startswith("L4")
    text = ri.markdown([row])
    assert (
        "cs_min_9: none (F1 wrote no delivery in the last invocation: front.counts is null); pareto_front.json "
        "stands in the folder and is not shown (it may be older than the run's last invocation)" in text
    )
    # one line: the note of load_run is not repeated under Notes (the legend says only "it stands in the folder")
    assert text.count("pareto_front.json stands in the folder") == 1
    assert "such a file is not shown" in text


def test_the_front_cell_legend_and_the_line_of_the_sources(tmp_path):
    """Amendment 162, 162.3, item 4: (a) the cell "epsilon-front (delivered)" is the number of
    points of ``pareto_front.json``; (b) the legend explains "(N unknown)" and the dash, and
    the line under the table says when the summary's count failed; item 5: the reason against
    L4 says "delivered epsilon-front"."""
    folder = s.write_run(tmp_path, "cs_min_5")
    path = next((folder / "search").glob("*/pareto_front.json"))
    data = json.loads(path.read_text(encoding="utf-8"))
    data["points"][0]["verified"] = False
    path.write_text(json.dumps(data), encoding="utf-8")
    assert ri.index_row(folder).front == str(len(data["points"]))
    failed = ri.index_row(s.write_run(tmp_path, "cs_min_6", front_counts="error"))
    bare = s.write_run(tmp_path, "cs_min_7")
    next((bare / "search").glob("*/pareto_front.json")).unlink()
    none = ri.index_row(bare)
    assert any(note.startswith("not L4: no delivered epsilon-front") for note in none.notes)
    text = ri.markdown([failed, none])
    assert (
        "cs_min_6: computed here from pareto_front.json, search.json and the ledger (the summary's count failed "
        "(ValueError: made-up))"
    ) in text
    assert "cs_min_7: none (" in text
    assert "`(N unknown)` after the second number" in text and "`-`: no count" in text
    assert "a purity outside 0 to 1" in text and "the different designs among the delivered points" in text
    assert "there are none (amendment 162, 162.3)" in text and "that file may be older" in text


def _summary_of(folder):
    return next(p for p in (folder / "search").iterdir() if p.is_dir()) / "paper_summary.json"


def test_a_front_file_that_is_a_list_stops_no_row_of_the_index(tmp_path):
    """Amendment 169, 169.3, item 2 (a): a ``pareto_front.json`` that is a JSON list stops no
    row of the index: hidden, it is not read; shown, its own row says that it is unreadable."""
    hidden = s.without_delivery(s.write_run(tmp_path, "cs_min_10"))
    shown = s.write_run(tmp_path, "cs_min_11")
    _summary_of(shown).unlink()
    for folder in (hidden, shown):
        (_summary_of(folder).parent / "pareto_front.json").write_text(json.dumps([1, 2, 3]), encoding="utf-8")
    rows = [ri.index_row(hidden), ri.index_row(shown), ri.index_row(s.write_run(tmp_path, "cs_min_12"))]
    assert rows[0].front == "0" and rows[0].front_counts_source == "none" and rows[0].front_not_shown
    assert rows[1].outcome == "unreadable: pareto_front.json is not an object"
    assert rows[2].front == "14"


def test_a_summary_in_no_known_form_gives_a_dash_in_the_delivered_cell(tmp_path):
    """Amendment 169, 169.3, item 2 (c): where the summary is in no known form, the number of
    points delivered is not known: the cell is ``-``, not 0, and the legend says so; where the
    summary shows that F1 delivered nothing, the cell is 0."""
    folder = s.write_run(tmp_path, "cs_min_14")
    path = _summary_of(folder)
    data = json.loads(path.read_text(encoding="utf-8"))
    path.write_text(json.dumps({**data, "front": "verified_front"}), encoding="utf-8")
    row = ri.index_row(folder)
    assert row.front == "-" and row.front_counts_source == "none"
    assert row.front_counts_reason == "the summary is in no known form: front is not an object"
    assert "`-` where the summary is in no known form" in ri.markdown([row])
    assert ri.index_row(s.without_delivery(s.write_run(tmp_path, "cs_min_15"))).front == "0"


def test_a_summary_of_an_earlier_invocation_gets_one_note_in_its_row(tmp_path):
    """Amendment 169, 169.3, item 2 (d), RULED: an error exit of the launcher writes no new
    summary, so where ``paper_summary.json`` holds a ``run_id`` that is not the last
    invocation's, one note in the run's row says so."""
    folder = s.write_run(tmp_path, "cs_min_13")
    assert not any("run_id" in note for note in ri.index_row(folder).notes)
    path = folder / "run_manifest.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))
    first = manifest["invocations"][0]
    resumed = {**first, "run_id": "20261202T010000Z-resume", "ended": "error exit: launcher: RuntimeError: made-up"}
    manifest["invocations"].append(resumed)
    path.write_text(json.dumps(manifest), encoding="utf-8")
    named = [note for note in ri.index_row(folder).notes if "run_id" in note]
    assert len(named) == 1 and f"run_id {first['run_id']}" in named[0]
    assert "20261202T010000Z-resume" in named[0] and "error exit" in named[0]


def test_a_comparison_arm_has_a_dash_in_the_delivered_cell_and_the_legend_says_why(tmp_path):
    """Amendment 172, 172.4, item 6 (c): F1 does not run for a comparison arm, so its delivered
    cell is ``-`` although its summary shows that F1 delivered nothing, and the legend says so."""
    row = ri.index_row(s.write_run(tmp_path, "cs_random_3", arm="random", seed=3))
    assert row.front == "-" and row.front_counts_reason.startswith("F1 wrote no delivery")
    assert "`-` for a comparison arm, as F1 does not run for it" in ri.markdown([row])
