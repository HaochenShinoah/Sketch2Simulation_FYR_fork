"""Stand-in tests of the run-folder reader (tools/paper/load_run.py).

The run folders are written by ``standin_run`` with made-up numbers in the launcher's
documented layout. No HYSYS, no model call.
"""

from __future__ import annotations

import json
import math
import shutil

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
    assert "delivered epsilon-front" in text and "verified point" not in text  # amendment 162, 162.3, item 5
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
    assert other["front_counts"] is None and other["front_counts_source"] == "none"  # amendment 162, 162.3


# -- the review's findings (2 Dec) ----------------------------------------------------------------


def _search_of(folder):
    return next(p for p in (folder / "search").iterdir() if p.is_dir())


def _with_front(folder, change):
    """Rewrite the stand-in summary's ``front`` as F1 leaves it in each case (or remove the
    summary); the folder's ``pareto_front.json`` stays."""
    path = _search_of(folder) / "paper_summary.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    if change == "no summary":
        path.unlink()
        return folder
    front = data["front"]
    data["front"] = {
        "summary": {**front, "counts": {"strict_front_points": 99}},
        "counts error": {**front, "counts": {"error": "ValueError: made-up"}},
        "before 157.3": front,
        "front null": None,
        "counts null": {**front, "counts": None},
        "verification null": {"verification": None, "error": "RuntimeError: made-up"},
        "search_incomplete": {**front, "verification": "search_incomplete"},
    }[change]
    path.write_text(json.dumps(data), encoding="utf-8")
    return folder


@pytest.mark.parametrize(
    ("change", "source", "why"),
    [
        ("summary", "summary", None),
        ("no summary", "computed", "no paper_summary.json"),
        ("counts error", "computed", "the summary's count failed (ValueError: made-up)"),
        ("before 157.3", "computed", "no front.counts"),
        ("front null", "none", "front is null"),
        ("counts null", "none", "front.counts is null"),
        ("verification null", "none", "front.verification is null"),
        ("search_incomplete", "none", "search_incomplete"),
    ],
)
def test_the_source_of_the_counts_by_amendment_162(tmp_path, change, source, why):
    """Amendment 162, 162.3, item 2 (157.4, item 3 changed): ``front.counts`` when it is an
    object without ``error``; computed from ``pareto_front.json`` only when there is no summary,
    when ``front.counts`` holds an error, or when ``front`` holds a status other than
    ``search_incomplete`` and no key ``counts`` (a build before 157.3); where the summary says
    that F1 delivered nothing, a ``pareto_front.json`` in the folder may be older: no counts,
    the source ``none``, no point of that file shown, and one line that says so (amendment
    165, 165.6). One case per parameter."""
    t = lr.load_run(_with_front(s.write_run(tmp_path, "cs_try_17"), change))
    f = t.facts
    assert f["front_counts_source"] == source and (f["front_points"] > 0) == (source != "none")
    older = [note for note in t.notes if "may be older" in note]
    if source == "summary":
        assert f["front_counts"] == {"strict_front_points": 99} and f["front_counts_reason"] is None
        assert f["front_not_shown"] is None and t.front
    elif source == "computed":
        assert f["front_counts"]["strict_front_points"] == f["front_points"] and not older
        assert why in f["front_counts_reason"]
        assert f["front_not_shown"] is None and t.front
    else:
        assert f["front_counts"] is None
        assert f["front_counts_reason"].startswith("F1 wrote no delivery in the last invocation")
        assert why in f["front_counts_reason"]
        assert len(older) == 1 and "F1 wrote no delivery in the last invocation" in older[0]
        # amendment 165, 165.6, item 2: no point of a file that the run does not vouch for; one line says why
        assert t.front == [] and f["verified_front_points"] == 0
        assert older[0].startswith("pareto_front.json stands in the folder and is not read, shown or counted: ")
        assert f["front_not_shown"] == older[0]


def test_the_small_rules_of_amendment_162_are_those_of_the_writer():
    """Amendment 162, 162.3, item 3 (the rows of ``STRUCTURE.md``, 4.10, as 162.4 words them):
    (a) the design key compares the rounded numbers as numbers (minus zero is zero, 1 is 1.0,
    true is not 1, null and a missing variable make other designs); (b) unknown is a null or
    a missing ``within_epsilon`` only; (c) a row of origin ``verify`` counts when its
    ``verifies`` is a whole number and its base is the run's, each subject once; (e) an
    objective without a finite ``epsilon`` is not outside, and the count is a number; (f) the
    strict count looks only at points whose three objectives are finite numbers."""
    def point(eval_id, objectives, x, search=None, **extra):
        second = dict(zip(lr.OBJECTIVES, objectives, strict=True))
        first = dict(zip(lr.OBJECTIVES, search or objectives, strict=True))
        return {"eval_id": eval_id, "x": x, **second, **{f"{k}_search": v for k, v in first.items()}, **extra}

    front = [
        point(1, (1.0, 5.0, 5.0), {"a": 0.0, "b": 1}, within_epsilon=None),
        point(2, (2.0, 4.0, 4.0), {"a": -0.0, "b": 1.0}),  # no within_epsilon; point 1's design
        point(3, (3.0, 3.0, 3.0), {"a": 0.0, "b": True}, search=(2.5, 3.0, 3.0), within_epsilon="false"),
        point(4, (2.9, 2.9, -math.inf), {"a": 0.0}, within_epsilon=False),  # would dominate point 3
        point(5, (4.0, 1.0, 1.0), {"a": None, "b": 1}, search=(4.0, 9.0, 1.0), within_epsilon=True),
    ]
    eps = {"capex_MUSD": 0.1, "opex_MUSD_y": math.nan, "co2e_kg_t": 0.1, "energy_GJ_t": 0.1, "purity": 0.001}
    rows = [
        {"eval_id": 101, "origin": "verify", "verifies": 1, "base_case_id": "base-1"},
        {"eval_id": 102, "origin": "verify", "verifies": 1, "base_case_id": "base-1"},  # the same subject again
        {"eval_id": 103, "origin": "verify", "verifies": 2.0, "base_case_id": "base-1"},  # not a whole number
        {"eval_id": 104, "origin": "verify", "verifies": True, "base_case_id": "base-1"},  # a bool
        {"eval_id": 105, "origin": "verify", "verifies": 7, "base_case_id": "base-2"},  # another base
        {"eval_id": 106, "origin": "verify", "verifies": 8, "base_case_id": "base-1"},  # not delivered
        {"eval_id": 8, "origin": "Sobol", "base_case_id": "base-1"},
    ]
    assert lr.front_counts(front, eps, rows, base_case_id="base-1") == {
        "outside_epsilon_points": 1,
        "outside_epsilon_objective_points": 1,
        "within_epsilon_unknown_points": 2,
        "strict_front_points": 4,
        "distinct_designs": 4,
        "resolved_subjects": 2,
        "resolved_not_delivered": 1,
        "not_delivered_by_disposition": None,
    }
    # with no epsilon at all no point is outside in an objective, and the count is still a number
    assert lr.front_counts(front, None, rows, base_case_id="base-1")["outside_epsilon_objective_points"] == 0


def test_without_an_epsilon_or_a_ledger_the_counts_say_so(tmp_path):
    """Amendment 162, 162.3, item 3 (e) and (d): an objective without a finite ``epsilon`` is
    not outside, the count stays a number, and a note names the missing ``epsilon``; without
    the ledger the two counts of the rows solved again are null, not 0 (an empty ledger gives
    0). ``load_run`` finds a search folder by its ledger, so without it no count is made."""
    folder = s.write_run(tmp_path, "cs_try_18")
    search = _search_of(folder)
    spec = json.loads((search / "search.json").read_text(encoding="utf-8"))
    del spec["epsilon"]["opex_MUSD_y"]
    (search / "search.json").write_text(json.dumps(spec), encoding="utf-8")
    t = lr.load_run(folder)
    counts = t.facts["front_counts"]
    assert t.facts["front_counts_source"] == "computed"
    assert counts["outside_epsilon_objective_points"] == 0 and counts["outside_epsilon_points"] == 2
    assert counts["resolved_subjects"] == len(t.front) and counts["resolved_not_delivered"] == 0
    assert any("opex_MUSD_y" in note and "epsilon" in note for note in t.notes)
    alone = lr.front_counts(t.front, spec["epsilon"])
    assert alone["resolved_subjects"] is None and alone["resolved_not_delivered"] is None
    assert lr.front_counts(t.front, spec["epsilon"], [])["resolved_subjects"] == 0
    (search / "evaluations.jsonl").unlink()
    gone = lr.load_run(folder).facts
    assert gone["front_counts"] is None and gone["front_counts_source"] == "none"
    assert gone["front_counts_reason"] == "no search folder with an E1 ledger"


@pytest.mark.parametrize(
    ("form", "what"),
    [
        ("a list", "paper_summary.json is not an object"),
        ("no key front", "it has no key front"),
        ("front a text", "front is not an object"),
        ("counts a list", "front.counts is not an object"),
        ("front empty", "front has no key verification"),
        ("empty status", "front.verification is '', no status"),
        ("status a number", "front.verification is 5, no status"),
    ],
)
def test_a_summary_in_no_known_form_gives_no_counts_and_says_so(tmp_path, form, what):
    """Amendment 162, 162.3, item 2: outside the cases that it names, no count is made; a
    summary in no known form is named as such (not as a run where F1 delivered nothing), and
    the ``pareto_front.json`` in the folder is not shown or counted, which one line says
    (amendment 165, 165.6)."""
    folder = s.write_run(tmp_path, "cs_try_20")
    path = _search_of(folder) / "paper_summary.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    front = data["front"]
    new = {
        "a list": [data],
        "no key front": {k: v for k, v in data.items() if k != "front"},
        "front a text": {**data, "front": "verified_front"},
        "counts a list": {**data, "front": {**front, "counts": [1, 2]}},
        "front empty": {**data, "front": {}},
        "empty status": {**data, "front": {**front, "verification": ""}},
        "status a number": {**data, "front": {**front, "verification": 5}},
    }[form]
    path.write_text(json.dumps(new), encoding="utf-8")
    t = lr.load_run(folder)
    f = t.facts
    assert f["front_counts"] is None and f["front_counts_source"] == "none"
    assert f["front_counts_reason"] == f"the summary is in no known form: {what}"
    named = [note for note in t.notes if "is not read, shown or counted" in note]
    assert len(named) == 1 and what in named[0] and "may be older" not in named[0]
    assert t.front == [] and f["front_points"] == 0 and f["front_not_shown"] == named[0]
    assert not any("F1 wrote no delivery" in note for note in t.notes)


def test_a_failed_count_without_a_front_file_says_that_nothing_is_counted(tmp_path):
    """Amendment 162, 162.3, items 2 and 4: where ``front.counts`` holds an error and there
    is no ``pareto_front.json``, nothing is counted, and the notes say so."""
    folder = _with_front(s.write_run(tmp_path, "cs_try_21"), "counts error")
    (_search_of(folder) / "pareto_front.json").unlink()
    t = lr.load_run(folder)
    f = t.facts
    assert f["front_counts"] is None and f["front_counts_source"] == "none"
    assert f["front_counts_reason"] == "the summary's count failed (ValueError: made-up); no pareto_front.json"
    assert f["front_not_shown"] is None
    assert not any("computed here" in note for note in t.notes)
    assert any("holds an error (ValueError: made-up); there is no pareto_front.json" in note for note in t.notes)


def test_within_epsilon_is_read_as_it_stands_through_the_front_table(tmp_path):
    """Amendment 162, 162.3, item 3 (b), through ``_front``: only a null or a missing
    ``within_epsilon`` is unknown and only false is outside, as A-S1's writer counts them; a
    text such as "false", a 0 or a true is neither, and the table keeps the value read."""
    folder = _with_front(s.write_run(tmp_path, "cs_try_22"), "no summary")
    path = _search_of(folder) / "pareto_front.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    kinds = ["false", None, "missing", False, True, 0]
    for k, point in enumerate(data["points"]):
        kind = kinds[k % len(kinds)]
        if kind == "missing":
            point["verification"].pop("within_epsilon")
        else:
            point["verification"]["within_epsilon"] = kind
    path.write_text(json.dumps(data), encoding="utf-8")
    t = lr.load_run(folder)
    n = len(data["points"])
    taken = [kinds[k % len(kinds)] for k in range(n)]
    counts = t.facts["front_counts"]
    assert t.facts["front_counts_source"] == "computed"
    assert counts["outside_epsilon_points"] == sum(1 for v in taken if v is False)
    assert counts["within_epsilon_unknown_points"] == sum(1 for v in taken if v is None or v == "missing")
    read = [(type(p["within_epsilon"]), p["within_epsilon"]) for p in t.front]
    assert read == [(type(x), x) for x in (None if v == "missing" else v for v in taken)]


def test_a_summary_older_than_the_front_file_is_noted(tmp_path):
    """Amendment 162, 162.3, item 4 (c): a note where the summary's ``front.verified_points``
    differs from the number of points of ``pareto_front.json``; none where they agree, and none
    where the file is hidden, as it is then not read (amendment 169, 169.3, item 2 (a) and (b))."""
    folder = s.write_run(tmp_path, "cs_try_19")
    assert not any("front.verified_points" in note for note in lr.load_run(folder).notes)
    path = _search_of(folder) / "paper_summary.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["front"]["verified_points"] += 1
    path.write_text(json.dumps(data), encoding="utf-8")
    t = lr.load_run(folder)
    n = t.facts["front_points"]
    differ = [note for note in t.notes if f"front.verified_points is {n + 1}" in note and f"holds {n} point(s)" in note]
    assert len(differ) == 1 and "the summary may be older than the file" in differ[0]
    # where F1 wrote no delivery, the file is hidden and not read: no note sets verified_points against it,
    # and only the one line of 165.6 names the file (amendment 169, 169.3, item 2 (a) and (b))
    data["front"]["counts"] = None
    path.write_text(json.dumps(data), encoding="utf-8")
    t = lr.load_run(folder)
    assert not any("front.verified_points" in note for note in t.notes)
    assert [note for note in t.notes if "pareto_front.json" in note] == [t.facts["front_not_shown"]]
    assert t.facts["front_counts_source"] == "none" and t.front == []


def test_the_print_names_a_front_file_that_is_not_shown(tmp_path, capsys):
    """Amendment 165, 165.6, item 2: the print of ``load_run`` shows no point of a
    ``pareto_front.json`` that the run does not vouch for, and one line says why."""
    folder = s.without_delivery(s.write_run(tmp_path, "cs_try_23"))
    assert lr.main([str(folder), "--out", str(tmp_path / "tables")]) == 0
    text = capsys.readouterr().out
    assert "delivered epsilon-front 0 point(s) (counts: none)" in text
    shown = [line for line in text.splitlines() if "stands in the folder" in line]
    assert len(shown) == 1 and shown[0].startswith("note: pareto_front.json stands in the folder and is not read")
    assert "F1 wrote no delivery in the last invocation: front.counts is null" in shown[0]


def test_a_front_file_that_will_be_hidden_is_not_read(tmp_path):
    """Amendment 169, 169.3, item 2 (a): the source of the counts is decided before
    ``pareto_front.json`` is parsed, and a file that will be hidden is never parsed, so an old
    file that is a JSON list stops nothing; a shown file that is no object is refused with a
    ``LoadError`` (which ``results_index`` puts into that run's row only)."""
    folder = s.without_delivery(s.write_run(tmp_path, "cs_try_24"))
    (_search_of(folder) / "pareto_front.json").write_text(json.dumps([1, 2, 3]), encoding="utf-8")
    t = lr.load_run(folder)
    assert t.front == [] and t.facts["front_counts_source"] == "none" and t.facts["front_points"] == 0
    assert t.facts["front_not_shown"].startswith(
        "pareto_front.json stands in the folder and is not read, shown or counted: F1 wrote no delivery"
    )
    shown = _with_front(s.write_run(tmp_path, "cs_try_25"), "no summary")
    (_search_of(shown) / "pareto_front.json").write_text(json.dumps([1, 2, 3]), encoding="utf-8")
    with pytest.raises(lr.LoadError, match="pareto_front.json is not an object"):
        lr.load_run(shown)


def test_a_hidden_front_file_leaves_no_note_of_its_points(tmp_path):
    """Amendment 169, 169.3, item 2 (b): where the file is hidden, no note of ``_front``
    (``points not verified: ...``) names it; only the one line of 165.6 does."""
    folder = s.write_run(tmp_path, "cs_try_26")
    path = _search_of(folder) / "pareto_front.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["points"][0]["verified"] = False
    path.write_text(json.dumps(data), encoding="utf-8")
    assert any("points not verified" in note for note in lr.load_run(folder).notes)
    t = lr.load_run(s.without_delivery(folder))
    assert [note for note in t.notes if "pareto_front.json" in note] == [t.facts["front_not_shown"]]


def test_a3s_choice_is_a_dash_when_the_front_is_hidden(tmp_path):
    """Amendment 169, 169.3, item 2 (e), RULED: A3's ``recommended_eval_id`` names a point of
    the front, so it is shown as ``-`` when the front is hidden."""
    folder = s.write_run(tmp_path, "cs_try_27", agents=True)
    assert isinstance(lr.load_run(folder).facts["a3_recommended_eval_id"], int)
    assert lr.load_run(s.without_delivery(folder)).facts["a3_recommended_eval_id"] == "-"


def _invocation(folder, **change):
    """Append one invocation to the stand-in's ``run_manifest.json``: a copy of the first
    one's record with ``change``; returns the first one."""
    path = folder / "run_manifest.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))
    first = manifest["invocations"][0]
    manifest["invocations"].append({**first, **change})
    path.write_text(json.dumps(manifest), encoding="utf-8")
    return first


def _run_id_notes(tables):
    return [note for note in tables.notes if "run_id" in note]


def test_the_summarys_run_id_is_compared_with_the_last_invocation_on_the_search_folder_read(tmp_path):
    """Amendment 172, 172.4, item 6 (a), RULED: the summary's ``run_id`` is compared with that of
    the last invocation that has a launcher record and whose ``search_id`` is the name of the
    search folder read, not with the run folder's last invocation: a run folder with two search
    folders gives no note when the older one is read, by ``--search-id`` or by its own path."""
    folder = s.write_run(tmp_path, "cs_try_28")
    older = _search_of(folder)
    newer = older.parent / "0000000000000002"
    shutil.copytree(older, newer)
    path = newer / "paper_summary.json"
    summary = json.loads(path.read_text(encoding="utf-8"))
    changed = {**summary, "run_id": "20261202T010000Z-second", "search_id": newer.name}
    path.write_text(json.dumps(changed), encoding="utf-8")
    first = _invocation(folder, run_id="20261202T010000Z-second", search_id=newer.name)
    assert first["search_id"] == older.name
    for t in (lr.load_run(folder, search_id=older.name), lr.load_run(older)):
        assert t.search_folder == older and _run_id_notes(t) == []
    assert _run_id_notes(lr.load_run(folder, search_id=newer.name)) == []
    # an invocation on the older folder that wrote no summary: the note is in that folder's tables only
    _invocation(folder, run_id="20261202T020000Z-third", ended="error exit: launcher: RuntimeError: made-up")
    [note] = _run_id_notes(lr.load_run(older))
    assert f"run_id {first['run_id']}" in note and "(20261202T020000Z-third)" in note
    assert _run_id_notes(lr.load_run(folder, search_id=newer.name)) == []


def test_the_run_id_note_quotes_how_that_invocation_ended(tmp_path):
    """Amendment 172, 172.4, item 6 (b), RULED: the note quotes the ``ended`` text of that
    invocation, not fixed words: a dry run after a finished search writes no new summary and is
    no error exit (the launcher writes its record before the light gate and before the dry
    run's exit)."""
    folder = s.write_run(tmp_path, "cs_try_29")
    first = _invocation(folder, run_id="20261202T010000Z-dry", ended="dry run: every check passed; no HYSYS started")
    assert first["ended"].startswith("done: ")
    [note] = _run_id_notes(lr.load_run(folder))
    assert f"run_id {first['run_id']}" in note and "(20261202T010000Z-dry)" in note
    assert 'which ended "dry run: every check passed; no HYSYS started"' in note
    assert "error exit" not in note
    # an invocation without an ended text: the note says that its end is not recorded
    _invocation(folder, run_id="20261202T020000Z-open", ended=None)
    [note] = _run_id_notes(lr.load_run(folder))
    assert "(20261202T020000Z-open), whose end is not recorded" in note and "error exit" not in note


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
