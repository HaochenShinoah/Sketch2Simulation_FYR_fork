"""Stand-in tests of the run-folder reader (tools/paper/load_run.py).

The run folders are written by ``standin_run`` with made-up numbers in the launcher's
documented layout. No HYSYS, no model call.
"""

from __future__ import annotations

import json
import math

import pytest

from tools.paper import load_run as lr

from . import standin_run as s


def test_an_engine_run_with_the_agents_reads_into_every_table(tmp_path):
    folder = s.write_run(tmp_path, "cs_try_1", agents=True)
    t = lr.load_run(folder)
    f = t.facts
    assert f["arm"] == "engine" and f["seed"] == 1 and f["code_commit"] == s.COMMIT
    assert f["case"] == s.CASE and f["exit"] == 0 and f["budget"] == 23
    assert f["phase_rows"] == {"base": 1, "Morris": 6, "Sobol": 4, "COBYQA backbone": 6, "trust-region BO": 6}
    search = t.search_evaluations()
    assert [e["eval_index"] for e in search] == list(range(1, 24))
    by_id = {e["eval_id"]: e for e in t.evaluations}
    assert by_id[4]["converged"] is False and by_id[4]["failure_class"] == "com_error"
    assert by_id[4]["restarts"] == 1
    assert by_id[6]["failure_class"] == "sizing_failed" and "MADE-UP" in by_id[6]["failure_reasons"]
    assert by_id[8]["converged"] is True and by_id[8]["feasible"] is False
    assert by_id[1]["capex_MUSD"] == pytest.approx(s.objectives(0.5, 0.5)["capex_MUSD"])
    assert f["converged_rows"] == 21 and f["sizing_failed"] == 1
    # the front: every point verified, linked to its check row, the recommended ids
    assert t.front and all(p["verified"] for p in t.front)
    for point in t.front:
        check = by_id[point["verify_eval_id"]]
        assert check["origin"] == "verify" and check["verifies"] == point["eval_id"]
        assert point["opex_MUSD_y"] == pytest.approx(point["opex_MUSD_y_search"] * 1.001)
    assert [p["recommended"] for p in t.front].count(True) == 1
    assert [p["a3_recommended"] for p in t.front].count(True) == 1
    assert f["verified_front_points"] == len(t.front) == f["front_points"]
    # the summary's front_size is the plain front of the search rows, another count (amendment 157, 157.1, item 5)
    assert f["front_size_summary"] == len(t.front) + 2
    # the flags: edge and parallel items on every costed row, the utility fallback, the unsized row
    flags = {(x["eval_id"], x["flag"]) for x in t.flags}
    assert (1, "priced_at_curve_edge_below") in flags and (1, "priced_as_parallel_units") in flags
    assert (3, "utility_fallback") in flags and (6, "sizing_failed") in flags
    assert (4, "priced_at_curve_edge_below") not in flags  # no breakdown on a failed solve
    assert f["flagged_rows"]["sizing_failed"] == 1 and f["flagged_rows"]["utility_fallback"] == 1
    # the items: four per costed row; the total-module factor comes from the row itself
    first = [i for i in t.capex_items if i["eval_id"] == 1]
    assert len(first) == 4
    assert all(i["total_module_factor"] == pytest.approx(s.FACTOR) for i in first)
    assert math.fsum(i["capex_share"] for i in first) == pytest.approx(1.0)
    # the agents
    agents = {a["agent"]: a for a in t.agents}
    assert set(agents) == {"A1", "A2", "A3", "A4"}
    assert agents["A2"]["tries"] == 2 and agents["A2"]["accepted_on_try_2"] == 1
    assert agents["A4"]["calls"] == 2 and agents["A4"]["fallbacks"] == 1
    assert f["acted_from_model"] == {
        "A1": "model",
        "A2": "model",
        "A3": "model",
        "A4": "model at the crash",
    }
    assert f["a4_fallbacks_other"] == 1 and f["a4_errors_other"] == 0
    assert f["a4_not_from_model_other_crashes"] == 0  # no crash but the drill's
    assert f["llm_calls_sha256"] and f["llm_call_tries"] == sum(a["tries"] for a in t.agents)
    assert f["hv_frame_sha256"] and t.frame["margin"] == s.MARGIN


def test_a_random_arm_has_its_design_rows_and_no_front(tmp_path):
    folder = s.write_run(tmp_path, "cs_random_1", arm="random", seed=2)
    t = lr.load_run(folder)
    assert t.facts["arm"] == "random" and t.facts["seed"] == 2
    assert t.facts["phase_rows"] == {
        "base": 1,
        "Morris": 0,
        "Sobol": 0,
        "COBYQA backbone": 0,
        "trust-region BO": 0,
        "random design": 22,
    }
    assert t.front == [] and t.facts["verified_front_points"] == 0
    assert t.facts["agents_on"] is False
    assert t.facts["acted_from_model"] == {"A1": "off", "A2": "off", "A3": "off", "A4": "off"}


def test_fallbacks_and_a_crash_not_asked_are_named(tmp_path):
    folder = s.write_run(tmp_path, "cs_try_2", agents=True, a1="fallback", a4_crash=None)
    acted = lr.load_run(folder).facts["acted_from_model"]
    assert acted["A1"] == "fallback (rejected_3)"
    assert acted["A4"] == "not_asked at the crash"
    folder = s.write_run(tmp_path, "cs_try_3", agents=True, a4_crash="fallback")
    assert lr.load_run(folder).facts["acted_from_model"]["A4"] == "fallback at the crash (rejected_3)"


def test_a_search_folder_given_directly_and_a_frame_outside_the_run_folder(tmp_path):
    folder = s.write_run(tmp_path, "cs_try_4", frame="outside")
    [search] = (folder / "search").iterdir()
    t = lr.load_run(search)
    assert t.folder == folder and t.search_folder == search
    assert t.frame_path == tmp_path / "inputs" / "hv_frame.json"
    frame_file = tmp_path / "inputs" / "hv_frame.json"
    data = json.loads(frame_file.read_text(encoding="utf-8"))
    data["frame"]["margin"] = 0.6  # the hash no longer fits
    frame_file.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(lr.LoadError, match="does not match its sha256"):
        lr.load_run(folder)


def test_a_torn_last_line_is_left_out_and_a_bad_line_is_refused(tmp_path):
    folder = s.write_run(tmp_path, "cs_try_5")
    [search] = (folder / "search").iterdir()
    ledger = search / "evaluations.jsonl"
    with open(ledger, "ab") as handle:
        handle.write(b'{"eval_id": 99, "origin": "dens')
    t = lr.load_run(folder)
    assert 99 not in t.rows and any("torn last line" in n for n in t.notes)
    lines = ledger.read_bytes().split(b"\n")
    lines[2] = b"not json"
    ledger.write_bytes(b"\n".join(lines))
    with pytest.raises(lr.LoadError, match="line 3"):
        lr.load_run(folder)


def test_without_a_paper_ledger_the_e1_rows_still_read(tmp_path):
    folder = s.write_run(tmp_path, "cs_try_6")
    [search] = (folder / "search").iterdir()
    (search / "paper_ledger.jsonl").unlink()
    t = lr.load_run(folder)
    assert len(t.search_evaluations()) == 23
    assert all(e["feasible"] is None for e in t.evaluations)
    assert t.search_evaluations()[3]["failure_class"] == "com_error"
    assert any("no paper_ledger.jsonl" in n for n in t.notes)


def test_tables_are_written_outside_the_run_folder_only(tmp_path, capsys):
    folder = s.write_run(tmp_path, "cs_try_7", agents=True)
    out = tmp_path / "tables"
    assert lr.main([str(folder), "--out", str(out)]) == 0
    text = capsys.readouterr().out
    assert "cs_try_7: case standin, arm engine, seed 1" in text
    for name in ("evaluations.csv", "front.csv", "flags.csv", "capex_items.csv", "agents.csv", "facts.json"):
        assert (out / name).is_file()
    header = (out / "evaluations.csv").read_text(encoding="utf-8").splitlines()[0]
    assert header.split(",") == list(lr.EVALUATION_COLUMNS)
    assert lr.main([str(folder), "--out", str(folder / "tables")]) == 2
    assert not (folder / "tables").exists()


def test_the_non_dominated_helper():
    points = [(1, 2, 3), (2, 1, 3), (2, 2, 3), (1, 2, 3)]
    assert lr.non_dominated(points) == [True, True, False, True]


def test_front_counts_by_the_definitions_of_structure_4_10():
    """Amendment 157, 157.4 (``STRUCTURE.md``, 4.10): five delivered points, one with
    ``within_epsilon`` false in purity only, one outside epsilon in CapEx, one plainly
    dominated, two whose ``x`` differ by one float step; and one row solved again that did
    not converge and is not delivered. F1's dispositions are in no file: none here."""
    eps = {"capex_MUSD": 0.1, "opex_MUSD_y": 0.1, "co2e_kg_t": 0.1, "energy_GJ_t": 0.1, "purity": 0.001}

    def point(eval_id, objectives, x, within=True, search=None):
        second = dict(zip(lr.OBJECTIVES, objectives, strict=True))
        first = dict(zip(lr.OBJECTIVES, search or objectives, strict=True))
        return {"eval_id": eval_id, "within_epsilon": within, "x": x, **second,
                **{f"{k}_search": v for k, v in first.items()}}

    front = [
        point(1, (1.0, 5.0, 5.0), {"a": 0.1, "b": 1.0}, within=False),  # outside in purity only
        point(2, (2.0, 4.0, 4.0), {"a": 0.2, "b": 1.0}, within=False, search=(1.5, 4.0, 4.0)),  # CapEx off by 0.5
        point(3, (3.0, 3.0, 3.0), {"a": 0.3, "b": 1.0}),
        point(4, (3.0, 3.0, 3.5), {"a": 0.4, "b": 1.0}),  # plainly dominated by point 3
        point(5, (4.0, 2.0, 2.0), {"a": math.nextafter(0.3, 1.0), "b": 1.0}),  # point 3's design, one float step off
    ]
    rows = {100 + k: {"eval_id": 100 + k, "origin": "verify", "verifies": k, "converged": True} for k in range(1, 6)}
    rows[106] = {"eval_id": 106, "origin": "verify", "verifies": 9, "converged": False}  # left at the second solve
    rows[9] = {"eval_id": 9, "origin": "Sobol", "converged": True}
    assert lr.front_counts(front, eps, rows) == {
        "outside_epsilon_points": 2,
        "outside_epsilon_objective_points": 1,
        "within_epsilon_unknown_points": 0,
        "strict_front_points": 4,
        "distinct_designs": 4,
        "resolved_subjects": 6,
        "resolved_not_delivered": 1,
        "not_delivered_by_disposition": None,
    }
    # a within_epsilon that is null is counted apart; with no ledger the two counts of the rows solved again are None
    front[2]["within_epsilon"] = None
    counts = lr.front_counts(front, eps)
    assert counts["within_epsilon_unknown_points"] == 1 and counts["outside_epsilon_points"] == 2
    assert counts["resolved_subjects"] is None and counts["resolved_not_delivered"] is None
    assert list(counts) == list(lr.FRONT_COUNT_FIELDS)


def test_front_counts_come_from_the_summary_else_are_computed(tmp_path):
    """Amendment 157, 157.4, items 1 and 3: the fact ``front_counts`` is ``front.counts`` of
    ``paper_summary.json`` when it is an object without ``error`` (source ``summary``); else it
    is computed from ``pareto_front.json``, ``search.json`` and the ledger (source
    ``computed``), with the same five point counts and no dispositions."""
    given = lr.load_run(s.write_run(tmp_path, "cs_try_14", front_counts="summary")).facts
    computed = lr.load_run(s.write_run(tmp_path, "cs_try_15")).facts
    failed = lr.load_run(s.write_run(tmp_path, "cs_try_16", front_counts="error"))
    assert given["front_counts_source"] == "summary" and computed["front_counts_source"] == "computed"
    n = given["verified_front_points"]
    assert n > 1
    assert given["front_counts"] == {
        "outside_epsilon_points": 2,
        "outside_epsilon_objective_points": 1,
        "within_epsilon_unknown_points": 0,
        "strict_front_points": n,
        "distinct_designs": n,
        "resolved_subjects": n,
        "resolved_not_delivered": 0,
        "not_delivered_by_disposition": {},
    }
    five = lr.FRONT_COUNT_FIELDS[:5]
    assert {k: computed["front_counts"][k] for k in five} == {k: given["front_counts"][k] for k in five}
    assert computed["front_counts"]["resolved_subjects"] == n and computed["front_counts"]["resolved_not_delivered"] == 0
    assert computed["front_counts"]["not_delivered_by_disposition"] is None
    assert failed.facts["front_counts_source"] == "computed"
    assert any("front.counts holds an error" in note for note in failed.notes)
    # each delivered point keeps its within_epsilon, its x and the search values of energy and purity
    assert all(p["within_epsilon"] in (True, False) and p["x"] for p in failed.front)
    assert all("energy_GJ_t_search" in p and "purity_search" in p for p in failed.front)
    # a comparison arm has no delivered front, and no counts
    other = lr.load_run(s.write_run(tmp_path, "cs_random_2", arm="random", seed=2)).facts
    assert other["front_counts"] is None and other["front_counts_source"] is None


# -- the review's findings (2 Dec) ----------------------------------------------------------------


def test_a3s_choice_is_read_from_its_answer(tmp_path):
    folder = s.write_run(tmp_path, "cs_try_8", agents=True)
    t = lr.load_run(folder)
    ids = [p["eval_id"] for p in t.front]
    assert len(ids) > 1  # the stand-in's A3 picks the last point, F1 recommends the first
    assert t.facts["a3_recommended_eval_id"] == ids[-1]
    assert [p["eval_id"] for p in t.front if p["a3_recommended"]] == [ids[-1]]
    assert [p["eval_id"] for p in t.front if p["recommended"]] == [ids[0]]


def test_a_relative_frame_path_as_typed_is_found_from_above_the_run_folder(tmp_path):
    runs = tmp_path / "runs"
    runs.mkdir()
    folder = s.write_run(runs, "cs_try_9", frame="outside", frame_named="inputs/hv_frame.json")
    t = lr.load_run(folder)
    assert t.frame_path == runs / "inputs" / "hv_frame.json" and t.frame is not None
    # a recorded frame whose file is nowhere: no frame, but its hash is kept for --frame
    lost = s.write_run(runs, "cs_try_10", frame="outside", frame_named="nowhere/hv_frame.json")
    t = lr.load_run(lost)
    assert t.frame is None and t.frame_path is None
    assert t.frame_sha256 == lr.read_frame(runs / "inputs" / "hv_frame.json")[1]
    assert any("no frame file found" in n for n in t.notes)


def test_a4_at_the_crash_is_the_drills_trigger_not_a_crash_by_itself(tmp_path):
    """A4 is judged at the drill's crash trigger. Its ends that did not come from the model at a
    crash other than the drill's (a crash that HYSYS suffered by itself: the fallback, an
    ``a4_error``, not asked) are counted on their own, apart from the triggers of the other
    kinds, and fail no run (amendment 155, 155.3, item 4; until then they were lumped with
    the cluster and base triggers in ``a4_fallbacks_other`` and its two neighbours)."""
    folder = s.write_run(tmp_path, "cs_try_11", agents=True, natural_crash="fallback")
    f = lr.load_run(folder).facts
    assert f["acted_from_model"]["A4"] == "model at the crash"
    assert f["a4_not_from_model_other_crashes"] == 1  # the crash that happened by itself, on its own
    assert f["a4_fallbacks_other"] == 1  # the cluster alone, no longer lumped with that crash
    for end in ("a4_error", "not_asked"):
        f = lr.load_run(s.write_run(tmp_path, f"cs_try_11_{end}", agents=True, natural_crash=end)).facts
        assert f["acted_from_model"]["A4"] == "model at the crash"
        assert f["a4_not_from_model_other_crashes"] == 1
        assert (f["a4_fallbacks_other"], f["a4_errors_other"], f["a4_not_asked_other"]) == (1, 0, 0)
    folder = s.write_run(tmp_path, "cs_try_12", agents=True, natural_crash="llm", a4_crash="fallback")
    f = lr.load_run(folder).facts
    assert f["acted_from_model"]["A4"] == "fallback at the crash (rejected_3)"
    assert f["a4_not_from_model_other_crashes"] == 0  # decided there from the model; the drill's own is not counted


def test_the_drills_crash_trigger_is_the_one_at_its_row_as_check_a4_takes_it():
    """Amendment 147, 147.3, item 2 (A-S3's finding): the window of a later crash's trigger can
    hold the drill's row too, so the drill's crash trigger is the one whose ``at_eval_id`` is
    the drill line's ``before_eval_id``, as A-S3's ``check_a4`` takes it, and not the first
    trigger whose window holds that row. No trigger or several trigger ids at the row, or no
    row in the drill line (a bool would match eval id 1), give None and why."""
    drill = {"event": "crash_drill", "pid": 4242, "before_eval_id": 12}
    later = {"event": "trigger", "kind": "crash", "trigger_id": "t2", "eval_ids": [12, 13, 14], "at_eval_id": 14}
    own = {"event": "trigger", "kind": "crash", "trigger_id": "t1", "eval_ids": [12], "at_eval_id": 12}
    # a natural crash after the drill whose window holds the drill's row, written first: the drill's own is taken
    assert lr.crash_trigger([drill, later, own]) == ("t1", "")
    # without the drill's own trigger, the later crash's is not taken
    assert lr.crash_trigger([drill, later]) == (None, "no crash trigger at the drill's row 12")
    # two trigger ids at the drill's row: none is taken; one id written twice counts once, as in check_a4
    assert lr.crash_trigger([drill, own, dict(own, trigger_id="t3")]) == (None, "2 crash triggers at the drill's row 12, not one")
    assert lr.crash_trigger([drill, own, dict(own)]) == ("t1", "")
    # a drill line with no row, or with a bool for it, holds no row
    first = {"event": "trigger", "kind": "crash", "trigger_id": "t0", "eval_ids": [1], "at_eval_id": 1}
    no_row = (None, "the crash_drill line holds no row (before_eval_id)")
    assert lr.crash_trigger([dict(drill, before_eval_id=True), first]) == no_row
    assert lr.crash_trigger([{"event": "crash_drill"}, dict(first, at_eval_id=None)]) == no_row

def test_a_record_of_source_llm_without_a_live_pinned_try_is_not_from_the_model(tmp_path):
    folder = s.write_run(tmp_path, "cs_try_13", agents=True, live=False)
    acted = lr.load_run(folder).facts["acted_from_model"]
    assert acted["A1"] == "llm record, no accepted live try with the pinned model"
    assert acted["A4"] == "llm decision at the crash, no accepted live try with the pinned model"


def test_a_try_that_stopped_before_the_search_still_has_its_commit_and_agents(tmp_path):
    folder = s.write_early_stop(tmp_path, "cs_min_9")
    t = lr.load_run(folder)
    assert t.search_folder is None
    assert t.facts["code_commit"] == s.COMMIT
    assert t.facts["acted_from_model"]["A1"] == "fallback (rejected_3)"
