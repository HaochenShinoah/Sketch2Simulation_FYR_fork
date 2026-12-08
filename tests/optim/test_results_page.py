"""Tests of the results page, ``sketch2sim.optim.results_page`` (amendment 235, 235.3 items 4 to 6
and 9 (b), (c)).

Every run folder here is made up by the test under pytest's temporary folder, with made-up names
and numbers alone: a few points with a known plain set and known pair fronts. No file of a real
run is read. The pins compare the package's copies with ``chain_report`` and ``paper_log``,
which this file may import and the package may not.
"""

from __future__ import annotations

import ast
import hashlib
import json
import os
import random
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from sketch2sim.optim import chain_report, paper_log
from sketch2sim.optim.results_page import __main__ as cli
from sketch2sim.optim.results_page import build

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "sketch2sim" / "optim" / "results_page"
NAME = "run_made_up"
RUN_ID = "20991231T235959"
SEARCH_ID = hashlib.sha256(b"a made-up search").hexdigest()
SEARCH_REL = f"search/{RUN_ID}/search/{SEARCH_ID}"
DEFAULT: Any = object()
"""A keyword left at DEFAULT writes the made-up file; None leaves the file out."""
DATA_BLOCK = re.compile(r'<script type="application/json" id="page-data">(.*?)</script>', re.S)
DASH = chr(0x2014)  # the page's mark of a null
CO2E = "CO" + chr(0x2082) + "e"

# eval_id: capex, opex, co2e, energy, purity (made up)
POINTS: dict[int, tuple[Any, ...]] = {
    11: (1.0, 9.0, 5.0, 31.5, 0.71234561),
    12: (2.0, 6.0, 6.0, 32.5, 0.71234562),
    13: (3.0, 4.0, 2.0, 33.5, 0.71234563),
    14: (5.0, 2.0, 7.0, 34.5, 0.71234564),
    15: (6.0, 1.0, 9.0, 35.5, 0.71234565),
    16: (4.0, 7.0, 8.0, 36.5, 0.71234566),  # beaten by 12
    17: (6.0, 5.0, 3.0, 37.5, 0.71234567),  # beaten by 13
}
PLAIN = [11, 12, 13, 14, 15]
PAIR_FRONTS = {
    ("capex_MUSD", "opex_MUSD_y"): [11, 12, 13, 14, 15],
    ("capex_MUSD", "co2e_kg_t"): [11, 13],
    ("opex_MUSD_y", "co2e_kg_t"): [15, 14, 13],
}
EXTREMES = {"capex_MUSD": [11], "opex_MUSD_y": [15], "co2e_kg_t": [13]}

REPORT_MD = "\n".join(
    [
        "# Made-up report",
        "",
        "## Process basis",
        "",
        "| Field | Recorded value |",
        "| --- | --- |",
        "| label | made\\_up\\_label |",
        "",
        "### Values by origin",
        "",
        "Made-up origin line.",
        "",
        "## Verified designs",
        "",
        "Made-up opening of the designs.",
        "",
        "| Subject | Value |",
        "| --- | --- |",
        "| 13 | 1 |",
        "",
        "### Workbook weights and recommendation rule",
        "",
        "Made-up weights text.",
        "",
        "### Choice and normalization",
        "",
        "Made-up choice text.",
        "",
        "## Verification and outcomes",
        "",
        "Made-up opening of the outcomes.",
        "",
        "### Nearest-rank 95th percentile and linear interpolation",
        "",
        "| Metric | Width |",
        "| --- | --- |",
        "| made\\_up\\_metric | 0.25 |",
        "",
        "Front counts (the fields of front.counts). Delivered points: 7.",
        "",
        "Changed front membership. none.",
        "",
        "## Screening and initial-design diagnostics",
        "",
        "Made-up screening text with a cell a &lt; b &amp; c.",
        "",
        "## Hypervolume and plots",
        "",
        "[Hypervolume history](hv_history.csv) " + chr(0xB7) + " [Verified-front plots](plots/fronts.html)",
        "",
        "## Made-up further section",
        "",
        "Made-up text.",
        "",
    ]
)


# -- the made-up run folder ------------------------------------------------------------------------


def point(idx: int, values: tuple[Any, ...]) -> dict[str, Any]:
    return {
        "eval_id": idx,
        "base_case_id": "made_up_base-0000000000000000",
        "x": {"made_up_x": float(idx)},
        "metrics_search": dict(zip(build.METRICS, values)),
        "metrics_verified": dict(zip(build.METRICS, values)),
        "verified": True,
        "at_limit": ["made_up_limit"] if idx == 13 else [],
        "knee": idx == 13,
        "tac_minimal": False,
    }


def disclosure(**changes: Any) -> dict[str, Any]:
    objectives = {k: {"count": 24, "unit": "made-up", "nearest_rank": w, "linear": w}
                  for k, w in zip(build.OBJECTIVES, (0.125, 0.25, 0.5))}  # fmt: skip
    record = {
        "official_estimator": "nearest_rank",
        "alternative_estimator": "linear",
        "percentile": 95,
        "status": "complete",
        "reason": None,
        "components": {"objectives": objectives, "constraints": {}},
        "differences": [],
    }
    record.update(changes)
    return record


def front_record(points: dict[int, tuple[Any, ...]] | None = None, **selection: Any) -> dict[str, Any]:
    chosen = {
        "status": "verified_front",
        "estimator_disclosure": disclosure(),
        "recommended_ids": [13],
        "recommended_case_id": 13,
        "knee_ids": [13],
        "extreme_ids": EXTREMES,
        "tac_minimal_ids": [11],
    }
    chosen.update(selection)
    for key in [k for k, v in chosen.items() if v is None]:
        del chosen[key]
    return {
        "search_id": SEARCH_ID,
        "base_case_id": "made_up_base-0000000000000000",
        "points": [point(i, v) for i, v in (POINTS if points is None else points).items()],
        "selection": chosen,
        "files_sha256": {},
        "verification_sha256": "0" * 64,
        "observed_cases_sha256": {},
    }


def level_record(level: Any = "L4", search: Any = SEARCH_REL) -> dict[str, Any]:
    evidence: dict[str, Any] = {
        "run_ids": {"basis": "20991231T230000", "d0": None, "loop": None, "accept": None, "search": RUN_ID},
        "L0": {"checks": True, "command": True},
        "L3": {
            "search": search,
            "phases_with_rows": ["made_up_phase"],
            "converged_rows_with_three_objectives": 40,
            "stop_rule": "made_up_rule",
            "exit": 0,
        },
        "L4": {"front_verification": "verified_front", "verified_points": 7, "a3_source": "llm"},
    }
    if search is None:
        del evidence["L3"]["search"]
    return {
        "format": "made-up",
        "level": level,
        "evidence": evidence,
        "prompt_audit_result": "made-up",
        "written": "2099-12-31T23:59:59Z",
    }


def a3_record(source: str = "llm", cites: list[Any] | None = None, text: str = "Made-up trade-off.") -> dict[str, Any]:
    values = [0.71234561, 0.71234567] if cites is None else cites
    return {
        "format": "made-up",
        "agent": "A3",
        "source": source,
        "fallback_reason": None if source == "llm" else "made_up_reason",
        "call_id": "call-made-up-1",
        "tries": 1,
        "answer": {
            "tradeoffs": [
                {
                    "text": text,
                    "cites": [{"table": "ranges", "key": f"purity.k{i}", "value": v} for i, v in enumerate(values)],
                }
            ],
            "relations": [{"a": "capex_MUSD", "b": "opex_MUSD_y", "direction": "conflict"}],
            "recommended_eval_id": 13,
            "reason": "Made-up reason.",
        },
        "spearman_note": "made-up note",
    }


def counts(strict: Any = 5) -> dict[str, Any]:
    return {
        "outside_epsilon_points": 0,
        "outside_epsilon_objective_points": 0,
        "within_epsilon_unknown_points": 0,
        "strict_front_points": strict,
        "distinct_designs": 7,
        "resolved_subjects": 7,
        "resolved_not_delivered": 0,
        "not_delivered_by_disposition": {},
    }


def summary_record(front_counts: Any = DEFAULT) -> dict[str, Any]:
    return {
        "arm": "made_up_arm",
        "seed": 1,
        "run_id": "20991231T235958",
        "search_id": SEARCH_ID,
        "budget": 50,
        "rows": 40,
        "checks": 2,
        "stop_rule": "made_up_rule",
        "wall_s": 12.5,
        "restarts": 0,
        "feasible": 30,
        "final_hv": 0.5,
        "front_size": 7,
        "front": {
            "verification": "verified_front",
            "verified_points": 7,
            "finished": True,
            "notes": ["made-up note"],
            "counts": counts() if front_counts is DEFAULT else front_counts,
        },
        "use_beside_limits": [{"what": "made-up use", "use": 3, "limit": None, "unit": "made-up unit"}],
        "engine_version": "made-up",
        "costing": "made-up",
        "launcher_version": "made-up",
        "code_commit": "made-up",
        "code_dirty": False,
        "exit": 0,
    }


def write_json(path: Path, record: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(record, indent=1) + "\n", encoding="utf-8", newline="\n")


def make_run(
    tmp_path: Path,
    *,
    level: Any = DEFAULT,
    front: Any = DEFAULT,
    a3: Any = DEFAULT,
    summary: Any = DEFAULT,
    report: Any = DEFAULT,
    hv: bool = True,
    plots: bool = True,
) -> Path:
    """A made-up run folder ``runs/NAME`` with its search folder; a keyword None leaves its file
    out."""
    run = tmp_path / "runs" / NAME
    search = run / SEARCH_REL
    search.mkdir(parents=True)
    files = {
        run / "level.json": level_record() if level is DEFAULT else level,
        search / "pareto_front.json": front_record() if front is DEFAULT else front,
        search / "a3_tradeoff.json": a3_record() if a3 is DEFAULT else a3,
        search / "paper_summary.json": summary_record() if summary is DEFAULT else summary,
    }
    for path, record in files.items():
        if record is not None:
            write_json(path, record)
    if report is not None:
        (search / "report.md").write_text(REPORT_MD if report is DEFAULT else report, encoding="utf-8", newline="\n")
    if hv:
        (search / "hv_history.csv").write_text("eval_index,hv\n1,0.5\n", encoding="utf-8", newline="\n")
    if plots:
        (search / "plots").mkdir()
        (search / "plots" / "fronts.html").write_text("<!doctype html><title>made-up</title>\n", encoding="utf-8")
    return run


def page_path(run: Path) -> Path:
    return run.with_name(run.name + ".results.html")


def call(capsys: pytest.CaptureFixture[str], *argv: str) -> tuple[int, list[dict[str, Any]], str]:
    code = cli.main(list(argv))
    captured = capsys.readouterr()
    return code, [json.loads(line) for line in captured.out.splitlines() if line.strip()], captured.err


def built(tmp_path: Path, capsys: pytest.CaptureFixture[str], **kwargs: Any) -> tuple[Path, str]:
    run = make_run(tmp_path, **kwargs)
    code, lines, _ = call(capsys, "--run", str(run))
    assert (code, lines) == (0, [{"code": "written", "page": str(page_path(run).resolve())}])
    return run, page_path(run).read_text(encoding="utf-8")


def data_of(page: str) -> dict[str, Any]:
    match = DATA_BLOCK.search(page)
    assert match is not None
    return json.loads(match.group(1))


def snapshot(folder: Path) -> list[tuple[str, int | None, str | None]]:
    """Every name under ``folder``, with the size and the SHA-256 of each file."""
    out: list[tuple[str, int | None, str | None]] = []
    for path in sorted(folder.rglob("*")):
        name = path.relative_to(folder).as_posix()
        if path.is_dir():
            out.append((name, None, None))
        else:
            data = path.read_bytes()
            out.append((name, len(data), hashlib.sha256(data).hexdigest()))
    return out


def leftovers(folder: Path) -> list[str]:
    return sorted(p.name for p in folder.iterdir() if p.name.endswith(".tmp"))


# -- the page: slots, data block, plain set and pair fronts (235.3, item 9 (b)) ---------------------


def test_the_template_lies_beside_the_module_and_every_slot_is_filled(tmp_path, capsys):
    assert build.TEMPLATE == PACKAGE / "template.html"
    template = build.TEMPLATE.read_text(encoding="utf-8")
    assert set(build.SLOT.findall(template)) == {
        "HEADER", "P1_BADGE", "P1_INTRO", "P1_LEGEND", "P1_COVERAGE", "P1_SWITCH", "P1_TABLE",
        "P2_BADGE", "P2_INTRO", "P2_TABLE", "REPORT", "FOOTER", "DATA",
    }  # fmt: skip
    _, page = built(tmp_path, capsys)
    assert build.SLOT.search(page) is None
    assert re.search(r"\{\{[A-Z0-9_]+\}\}", page) is None
    assert page.count('id="part1"') == page.count('id="part2"') == page.count('id="part3"') == 1


def test_the_data_block_parses_as_json_and_holds_every_point(tmp_path, capsys):
    _, page = built(tmp_path, capsys)
    data = data_of(page)
    assert data["objectives"] == list(build.OBJECTIVES)
    assert data["metrics"] == list(build.METRICS)
    assert data["labels_plain"]["capex_MUSD"] == "CapEx, study estimate (MUSD)"
    assert data["decimals"]["purity"] == 8
    by_id = {p["id"]: p for p in data["points"]}
    assert sorted(by_id) == sorted(POINTS)
    for idx, values in POINTS.items():
        assert by_id[idx]["v"] == dict(zip(build.METRICS, values))
        assert by_id[idx]["full"] is True
    assert by_id[13]["at_limit"] == ["made_up_limit"]
    assert data["labelled"] == [11, 15, 13]


def test_the_plain_set_and_each_pair_front_are_right(tmp_path, capsys):
    _, page = built(tmp_path, capsys)
    data = data_of(page)
    assert sorted(p["id"] for p in data["points"] if p["plain"]) == PLAIN
    assert {(pair["kx"], pair["ky"]): pair["front"] for pair in data["pairs"]} == PAIR_FRONTS
    points = build.front_points(front_record()["points"])
    assert sorted(build.plain_front(points)) == PLAIN
    plain = [p for p in points if p["plain"]]
    for (kx, ky), front in PAIR_FRONTS.items():
        assert build.pair_front(plain, kx, ky) == front
    assert "Plain Pareto (5)</span>" in page
    assert "Kept only by &epsilon; (2)</span>" in page
    assert "Show the 2 designs kept only by &epsilon;" in page
    assert "Table of the 7 delivered designs" in page and "Table of the 5 plain Pareto designs" in page
    assert "<code>paper_summary.json</code> gives <code>front.counts.strict_front_points</code> = 5; " \
           "this page counts 5." in page  # fmt: skip


def test_two_cited_values_that_read_the_same_at_six_digits_get_more_digits(tmp_path, capsys):
    assert build.cite_texts([0.71234561, 0.71234567]) == ["0.7123456", "0.7123457"]
    assert build.cite_texts([123456.7, 123456.8, 3]) == ["123456.7", "123456.8", "3"]
    assert build.cite_texts([2.5, 2.5, 7.25]) == ["2.5", "2.5", "7.25"]
    assert build.cite_texts([1.5, None, "made-up"]) == ["1.5", DASH, "made-up"]
    _, page = built(tmp_path, capsys)
    assert "(ranges/purity.k0 = 0.7123456; ranges/purity.k1 = 0.7123457)" in page


# -- each case of 235.3, item 6 --------------------------------------------------------------------


def test_no_a3_file_still_gives_a_page(tmp_path, capsys):
    _, page = built(tmp_path, capsys, a3=None)
    assert '<p class="src"><code>a3_tradeoff.json</code> is not in the search folder.</p>' in page
    assert "a3_tradeoff.json " not in page.split("<footer>")[1]


def test_an_a3_record_of_the_source_fallback(tmp_path, capsys):
    _, page = built(tmp_path, capsys, a3=a3_record(source="fallback"))
    assert "<p>Source: rules-only fallback (made_up_reason; call call-made-up-1).</p>" in page
    assert "<p>Recommended point: eval 13.</p>" in page


def test_no_report_md_still_gives_a_page(tmp_path, capsys):
    _, page = built(tmp_path, capsys, report=None)
    assert '<p class="src"><code>report.md</code> is not in the search folder.</p>' in page  # 3.2
    assert (
        f'<p class="src">Files of the search folder: <a href="{NAME}/{SEARCH_REL}/hv_history.csv">'
        f'<code>hv_history.csv</code></a>, <a href="{NAME}/{SEARCH_REL}/plots/fronts.html">'
        "<code>plots/fronts.html</code></a>. <code>report.md</code> is not in the search folder.</p>"
    ) in page
    assert "3.4 Verification and outcomes" not in page
    assert "report.md " not in page.split("<footer>")[1]


def test_no_paper_summary_still_gives_a_page(tmp_path, capsys):
    _, page = built(tmp_path, capsys, summary=None)
    assert '<p class="small"><code>paper_summary.json</code> is not in the search folder.</p>' in page
    assert '<p class="src"><code>paper_summary.json</code> is not in the search folder.</p>' in page
    assert "Use beside limits" not in page


@pytest.mark.parametrize(
    ("front_counts", "row"),
    [(None, f"<td><code>front.counts</code></td><td>{DASH}</td>"),
     ({"error": "MadeUpError: made-up"}, "<td><code>front.counts.error</code></td><td>MadeUpError: made-up</td>")],
)  # fmt: skip
def test_front_counts_null_or_an_error_record(tmp_path, capsys, front_counts, row):
    _, page = built(tmp_path, capsys, summary=summary_record(front_counts))
    assert (
        '<p class="small"><code>paper_summary.json</code> holds no number at '
        "<code>front.counts.strict_front_points</code>.</p>"
    ) in page
    assert row in page


@pytest.mark.parametrize("level", ["L2", "L3"])
def test_a_level_of_l2_or_l3_still_gives_a_page(tmp_path, capsys, level):
    _, page = built(tmp_path, capsys, level=level_record(level=level))
    assert f"&middot; level <code>{level}</code> &middot;" in page
    assert f"<td><code>level</code></td><td>{level}</td>" in page


def test_an_epsilon_of_null_and_the_disclosure_unavailable(tmp_path, capsys):
    record = disclosure(status="unavailable", reason="made_up_status")
    record["components"]["objectives"]["co2e_kg_t"]["nearest_rank"] = None
    _, page = built(tmp_path, capsys, front=front_record(estimator_disclosure=record))
    assert "<span>CapEx 0.125 MUSD</span><span>OpEx 0.250 MUSD/y</span></div>" in page
    assert (
        '<p class="src">No number in <code>pareto_front.json</code>: '
        "<code>selection.estimator_disclosure.components.objectives.co2e_kg_t.nearest_rank</code>.</p>"
    ) in page
    assert (
        '<p class="src"><code>selection.estimator_disclosure.status</code> in <code>pareto_front.json</code>: '
        "<code>unavailable</code> (<code>reason</code>: <code>made_up_status</code>).</p>"
    ) in page


@pytest.mark.parametrize(
    ("null", "words"),
    [(False, "<code>selection.estimator_disclosure</code> is not in <code>pareto_front.json</code>"),
     (True, "<code>selection.estimator_disclosure</code> in <code>pareto_front.json</code> is null")],
)  # fmt: skip
def test_no_estimator_disclosure_or_a_null_one(tmp_path, capsys, null, words):
    record = front_record(estimator_disclosure=None)  # the key left out
    if null:
        record["selection"]["estimator_disclosure"] = None  # pareto_delivery writes null where F1 gave none
    _, page = built(tmp_path, capsys, front=record)
    assert f'<p class="src">{words}.</p>' in page
    assert "nearest-rank 95th percentile" not in page


@pytest.mark.parametrize(
    ("null", "words"),
    [(False, "<code>selection.extreme_ids</code> is not in <code>pareto_front.json</code>"),
     (True, "<code>selection.extreme_ids</code> in <code>pareto_front.json</code> is null")],
)  # fmt: skip
def test_no_extreme_ids_or_a_null_one(tmp_path, capsys, null, words):
    record = front_record(extreme_ids=None)  # the key left out
    if null:
        record["selection"]["extreme_ids"] = None
    _, page = built(tmp_path, capsys, front=record)
    assert data_of(page)["labelled"] == [11, 15, 13]
    assert (
        f"Labels mark the design of the lowest value of each objective: 11 (CapEx); 15 (OpEx); 13 ({CO2E}) "
        f"(computed here: {words})."
    ) in page


def test_the_labels_from_the_extreme_ids(tmp_path, capsys):
    _, page = built(tmp_path, capsys)
    assert (
        f"Labels mark the design of the lowest value of each objective: 11 (CapEx); 15 (OpEx); 13 ({CO2E}) "
        "(<code>selection.extreme_ids</code>)."
    ) in page


def test_an_empty_list_of_knee_ids(tmp_path, capsys):
    record = front_record(knee_ids=[])
    for raw in record["points"]:
        raw["knee"] = False
    _, page = built(tmp_path, capsys, front=record)
    data = data_of(page)
    assert sorted(p["id"] for p in data["points"] if p["plain"]) == PLAIN


def test_a_front_of_one_point(tmp_path, capsys):
    record = front_record({21: (2.0, 3.0, 4.0, 5.0, 0.5)}, extreme_ids={k: [21] for k in build.OBJECTIVES})
    _, page = built(tmp_path, capsys, front=record, summary=summary_record(counts(1)))
    data = data_of(page)
    assert [p["id"] for p in data["points"] if p["plain"]] == [21]
    assert [pair["front"] for pair in data["pairs"]] == [[21], [21], [21]]
    assert "Plain Pareto (1)</span>" in page and "Kept only by &epsilon; (0)</span>" in page
    assert "this page counts 1." in page


def test_a_metric_with_the_same_reading_in_every_design(tmp_path, capsys):
    same = {i: (*v[:4], 0.5) for i, v in POINTS.items()}
    _, page = built(tmp_path, capsys, front=front_record(same))
    data = data_of(page)
    assert {p["v"]["purity"] for p in data["points"]} == {0.5}
    assert "<p>7 of 7 verified subjects have all five finite, physically valid readings" in page


def test_a_reading_that_is_not_a_finite_number(tmp_path, capsys):
    odd = dict(POINTS)
    odd[16] = (4.0, 7.0, 8.0, float("nan"), 1.5)  # NaN; a purity above 1
    odd[17] = (6.0, 5.0, 3.0, "made-up", None)
    odd[18] = (None, 1.0, 1.0, 1.0, 0.5)  # no CapEx: in no pair chart and not plain
    odd[19] = (float("inf"), 1.0, 1.0, 1.0, 0.5)
    _, page = built(tmp_path, capsys, front=front_record(odd))
    data = data_of(page)
    by_id = {p["id"]: p for p in data["points"]}
    assert by_id[16]["v"]["energy_GJ_t"] is None and by_id[16]["v"]["purity"] is None
    assert by_id[17]["v"]["energy_GJ_t"] is None and by_id[17]["v"]["purity"] is None
    assert by_id[18]["full"] is False and by_id[18]["plain"] is False
    assert by_id[19]["full"] is False and by_id[19]["v"]["capex_MUSD"] is None
    assert sorted(i for i, p in by_id.items() if p["plain"]) == PLAIN
    assert "<td class=\"num\">unavailable</td>" in page
    assert "Not in the pair charts (<code>metrics_verified</code> holds no finite reading of each " \
           "objective): designs 18, 19.</p>" in page  # fmt: skip
    assert "<p>5 of 9 verified subjects have all five finite, physically valid readings" in page


def test_no_hv_history_csv_and_no_plots(tmp_path, capsys):
    _, page = built(tmp_path, capsys, hv=False, plots=False)
    assert "<code>hv_history.csv</code> is not in the search folder." in page
    assert "<code>plots/fronts.html</code> is not in the search folder." in page
    assert "<code>report.md</code></a>." in page


# -- what the page holds and what it never holds ---------------------------------------------------


def test_a_text_with_a_closing_script_tag_cannot_close_the_data_block(tmp_path, capsys):
    hostile = "</script><script>made_up()</script><!--"
    record = front_record()
    record["points"][0]["at_limit"] = [hostile, "</SCRIPT>"]
    report = REPORT_MD.replace("Made-up screening", hostile + " Made-up")
    level = level_record()
    level["evidence"]["L3"]["stop_rule"] = hostile
    _, page = built(tmp_path, capsys, front=record, a3=a3_record(text=hostile), report=report, level=level)
    assert len(re.findall(r"</script", page, re.I)) == 2
    assert len(re.findall(r"<script", page, re.I)) == 2
    data = data_of(page)
    assert data["points"][0]["at_limit"] == [hostile, "</SCRIPT>"]
    assert "<!--" not in DATA_BLOCK.search(page).group(1)
    shown = "&lt;/script&gt;&lt;script&gt;made_up()&lt;/script&gt;&lt;!--"
    assert page.count(shown) == 5  # report.md (3.6), A3's text, level.json (3.3), the tables of parts 1 and 2


def test_the_page_holds_no_address_of_the_network(tmp_path, capsys):
    address = "https://made-up.invalid/x"
    record = front_record()
    record["points"][1]["at_limit"] = [address, "HTTP://made-up.invalid"]
    report = REPORT_MD.replace("Made-up screening", f"See {address} and [made-up](http://made-up.invalid/y). Made-up")
    level = level_record()
    level["evidence"]["L3"]["stop_rule"] = address
    _, page = built(tmp_path, capsys, front=record, a3=a3_record(text=address), report=report, level=level)
    assert re.search(r"https?:", page, re.I) is None
    assert re.search(r"https?:", build.TEMPLATE.read_text(encoding="utf-8"), re.I) is None
    assert data_of(page)["points"][1]["at_limit"] == [address, "HTTP://made-up.invalid"]
    assert "See https&#58;//made-up.invalid/x and made-up (http&#58;//made-up.invalid/y)." in page  # text, no link
    assert page.count("https&#58;//made-up.invalid/x") == 5  # report.md, A3, level.json, the tables of parts 1, 2
    assert "href=\"http" not in page


def test_an_entity_of_report_md_is_read_once(tmp_path, capsys):
    _, page = built(tmp_path, capsys)
    assert "Made-up screening text with a cell a &lt; b &amp; c." in page
    assert "&amp;lt;" not in page


def test_the_header_names_the_run_folder_the_level_and_the_two_ids(tmp_path, capsys):
    run, page = built(tmp_path, capsys)
    head = page.split("</header>")[0]
    assert f"Run folder <code>{NAME}</code> &middot; level <code>L4</code> &middot; " in head
    assert f"search run <code>{RUN_ID}</code>" in head
    assert f'search <code title="{SEARCH_ID}">{SEARCH_ID[:12]}&hellip;</code>' in head


def test_the_header_says_which_id_is_not_there(tmp_path, capsys):
    level = level_record()
    del level["evidence"]["run_ids"]
    record = front_record()
    del record["search_id"]
    _, page = built(tmp_path, capsys, level=level, front=record)
    head = page.split("</header>")[0]
    assert "search run: <code>evidence.run_ids.search</code> is not in <code>level.json</code>" in head
    assert "search: <code>search_id</code> is not in <code>pareto_front.json</code>" in head


def test_the_footer_gives_twelve_hex_digits_of_each_input(tmp_path, capsys):
    run, page = built(tmp_path, capsys)
    footer = page.split("<footer>")[1].split("</footer>")[0]
    names = ("pareto_front.json", "a3_tradeoff.json", "paper_summary.json", "report.md")
    for path in (run / "level.json", *(run / SEARCH_REL / name for name in names)):
        assert f"{path.name} {hashlib.sha256(path.read_bytes()).hexdigest()[:12]}" in footer


def test_the_links_are_relative_from_the_page_beside_the_run_folder(tmp_path, capsys):
    _, page = built(tmp_path, capsys)
    for name in ("report.md", "hv_history.csv", "plots/fronts.html"):
        assert f'href="{NAME}/{SEARCH_REL}/{name}"' in page
    assert page.count(f'href="{NAME}/{SEARCH_REL}/hv_history.csv"') == 2  # the links line and report.md's own
    assert f'<a href="{NAME}/{SEARCH_REL}/report.md"><code>report.md</code></a>:' in page  # 3.8


def test_an_out_elsewhere_links_from_its_own_place(tmp_path, capsys):
    run = make_run(tmp_path)
    (tmp_path / "elsewhere").mkdir()
    out = tmp_path / "elsewhere" / "made_up_page.html"
    code, lines, _ = call(capsys, "--run", str(run), "--out", str(out))
    assert (code, lines) == (0, [{"code": "written", "page": str(out.resolve())}])
    assert f'href="../runs/{NAME}/{SEARCH_REL}/report.md"' in out.read_text(encoding="utf-8")
    assert not page_path(run).exists()


# -- the command: exit codes, the run folder untouched, a page whole or absent (235.3, item 4) -----


def test_exit_0_prints_one_line_and_leaves_the_run_folder_as_it_was(tmp_path, capsys):
    run = make_run(tmp_path)
    before = snapshot(run)
    code, lines, err = call(capsys, "--run", str(run) + os.sep)
    assert (code, lines, err) == (0, [{"code": "written", "page": str(page_path(run).resolve())}], "")
    assert snapshot(run) == before
    assert sorted(p.name for p in run.parent.iterdir()) == [NAME, f"{NAME}.results.html"]


def test_an_older_page_is_replaced_whole(tmp_path, capsys):
    run = make_run(tmp_path)
    page_path(run).write_text("made-up older page\n", encoding="utf-8")
    code, _, _ = call(capsys, "--run", str(run))
    assert code == 0
    assert page_path(run).read_text(encoding="utf-8").startswith("<!doctype html>")
    assert leftovers(run.parent) == []


@pytest.mark.parametrize("argv", [[], ["--made-up-flag"], ["--run"]])
def test_exit_2_a_usage_error(tmp_path, capsys, argv):
    with pytest.raises(SystemExit) as stop:
        cli.main(argv)
    captured = capsys.readouterr()
    assert stop.value.code == 2
    assert [json.loads(line) for line in captured.out.splitlines()] == [{"code": "usage"}]
    assert captured.err.startswith("usage: python -m sketch2sim.optim.results_page")
    assert "made-up" not in captured.out + captured.err


@pytest.mark.parametrize("where", ["page.html", "sub/page.html", "."])
def test_an_out_inside_the_run_folder_is_refused(tmp_path, capsys, where):
    run = make_run(tmp_path)
    before = snapshot(run)
    code, lines, _ = call(capsys, "--run", str(run), "--out", str(run / where))
    assert (code, lines) == (2, [{"code": "usage", "rule": "the page may not lie inside the run folder"}])
    assert snapshot(run) == before
    assert not page_path(run).exists()


def test_exit_2_where_the_page_cannot_be_written_there(tmp_path, capsys):
    run = make_run(tmp_path)
    code, lines, _ = call(capsys, "--run", str(run), "--out", str(tmp_path / "no_folder" / "page.html"))
    assert (code, lines) == (2, [{"code": "usage", "rule": "the page's folder does not exist"}])
    code, lines, _ = call(capsys, "--run", str(run), "--out", str(tmp_path))
    assert (code, lines) == (2, [{"code": "usage", "rule": "the page's path names a folder"}])


def _no_level(run: Path) -> None:
    (run / "level.json").unlink()


def _level(record: Any) -> Any:
    return lambda run: write_json(run / "level.json", record)


def _front(record: Any) -> Any:
    return lambda run: write_json(run / SEARCH_REL / "pareto_front.json", record)


@pytest.mark.parametrize(
    ("change", "line"),
    [
        (_no_level, {"missing": "level.json"}),
        (lambda run: (run / "level.json").write_text("{made-up", encoding="utf-8"), {"unreadable": "level.json"}),
        (_level([1, 2]), {"unreadable": "level.json"}),
        (_level(level_record(search=None)), {"missing": "level.json: evidence.L3.search"}),
        (_level(level_record(search=7)), {"missing": "level.json: evidence.L3.search"}),
        (_level(level_record(search="search/made_up_missing")),
         {"missing": "the search folder of level.json: evidence.L3.search"}),
        (_level(level_record(search="../..")), {"missing": "the search folder of level.json: evidence.L3.search"}),
        (lambda run: (run / SEARCH_REL / "pareto_front.json").unlink(), {"missing": "pareto_front.json"}),
        (lambda run: (run / SEARCH_REL / "pareto_front.json").write_bytes(b"\xff\xfe"),
         {"unreadable": "pareto_front.json"}),
        (_front({**front_record(), "points": []}), {"missing": "pareto_front.json: points"}),
        (_front({"search_id": SEARCH_ID}), {"missing": "pareto_front.json: points"}),
        (_front({"points": ["made-up"]}), {"unreadable": "pareto_front.json: points[0]"}),
        (_front({"points": [point(3, POINTS[11]), point(3, POINTS[12])]}),
         {"unreadable": "pareto_front.json: points[1].eval_id"}),
        (_front({"points": [{**point(3, POINTS[11]), "eval_id": True}]}),
         {"unreadable": "pareto_front.json: points[0].eval_id"}),
    ],
)  # fmt: skip
def test_exit_3_no_page_for_this_run(tmp_path, capsys, change, line):
    run = make_run(tmp_path)
    change(run)
    before = snapshot(run)
    code, lines, err = call(capsys, "--run", str(run))
    assert (code, lines, err) == (3, [{"code": "no_page", **line}], "")
    assert not page_path(run).exists() and leftovers(run.parent) == []
    assert snapshot(run) == before


def test_exit_3_names_the_missing_run_folder_and_no_value(tmp_path, capsys):
    (tmp_path / "runs").mkdir()
    code, lines, _ = call(capsys, "--run", str(tmp_path / "runs" / NAME))
    assert (code, lines) == (3, [{"code": "no_page", "missing": "the run folder"}])
    run = make_run(tmp_path)
    write_json(run / "level.json", level_record(search=f"search/{RUN_ID}/made_up_{SEARCH_ID}"))
    code, lines, _ = call(capsys, "--run", str(run))
    assert code == 3 and SEARCH_ID not in json.dumps(lines) and RUN_ID not in json.dumps(lines)


def test_exit_5_an_error_of_the_builder(tmp_path, capsys, monkeypatch):
    def broken(*args: Any, **kwargs: Any) -> str:
        raise RuntimeError("made-up builder error")

    run = make_run(tmp_path)
    monkeypatch.setattr(build, "render", broken)
    code, lines, err = call(capsys, "--run", str(run))
    assert (code, lines) == (5, [{"code": "internal"}])
    assert "Traceback" in err and "made-up builder error" in err
    assert not page_path(run).exists() and leftovers(run.parent) == []


def test_exit_5_where_the_page_cannot_be_written(tmp_path, capsys, monkeypatch):
    def refused(*args: Any) -> None:
        raise PermissionError("made-up")

    run = make_run(tmp_path)
    monkeypatch.setattr(cli.os, "replace", refused)
    code, lines, err = call(capsys, "--run", str(run))
    assert (code, lines) == (5, [{"code": "write_failed"}])
    assert "Traceback" in err
    assert not page_path(run).exists() and leftovers(run.parent) == []


def test_exit_130_a_ctrl_c_in_the_builder_leaves_nothing_written(tmp_path, capsys, monkeypatch):
    def stopped(*args: Any, **kwargs: Any) -> str:
        raise KeyboardInterrupt

    run = make_run(tmp_path)
    monkeypatch.setattr(build, "render", stopped)
    code, lines, _ = call(capsys, "--run", str(run))
    assert (code, lines) == (130, [])
    assert not page_path(run).exists() and leftovers(run.parent) == []


@pytest.mark.parametrize("at", ["fsync", "replace"])
def test_exit_130_a_ctrl_c_in_the_write_leaves_the_older_page_whole(tmp_path, capsys, monkeypatch, at):
    def stopped(*args: Any) -> None:
        raise KeyboardInterrupt

    run = make_run(tmp_path)
    page_path(run).write_text("made-up older page\n", encoding="utf-8")
    monkeypatch.setattr(cli.os, at, stopped)
    code, lines, _ = call(capsys, "--run", str(run))
    assert (code, lines) == (130, [])
    assert page_path(run).read_text(encoding="utf-8") == "made-up older page\n"
    assert leftovers(run.parent) == []


def test_the_command_runs_as_a_module(tmp_path):
    run = make_run(tmp_path)
    env = {**os.environ, "PYTHONPATH": str(ROOT)}
    argv = [sys.executable, "-m", "sketch2sim.optim.results_page", "--run", os.path.join("runs", NAME)]
    done = subprocess.run(argv, cwd=tmp_path, env=env, capture_output=True, text=True, timeout=300)
    assert (done.returncode, done.stderr) == (0, "")
    assert [json.loads(line) for line in done.stdout.splitlines()] == [
        {"code": "written", "page": str(page_path(run).resolve())}
    ]
    assert data_of(page_path(run).read_text(encoding="utf-8"))["pairs"][1]["front"] == [11, 13]
    argv[-1] = os.path.join("runs", "made_up_missing")
    done = subprocess.run(argv, cwd=tmp_path, env=env, capture_output=True, text=True, timeout=300)
    assert done.returncode == 3 and json.loads(done.stdout) == {"code": "no_page", "missing": "the run folder"}


# -- the package imports the standard library alone (235.3, item 4 (e)) ----------------------------


def test_the_package_imports_the_standard_library_alone():
    own = {path.stem for path in PACKAGE.glob("*.py")}
    for path in sorted(PACKAGE.glob("*.py")):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Import):
                assert all(a.name.split(".")[0] in sys.stdlib_module_names for a in node.names), path.name
            elif isinstance(node, ast.ImportFrom) and node.level:
                assert node.level == 1 and node.module is None, path.name
                assert all(a.name in own for a in node.names), path.name
            elif isinstance(node, ast.ImportFrom):
                assert (node.module or "").split(".")[0] in sys.stdlib_module_names, (path.name, node.module)
    code = (
        "import sys\n"
        "import sketch2sim.optim.results_page.__main__\n"
        "print(sorted(m for m in sys.modules if m.split('.')[0] == 'sketch2sim'))"
    )
    done = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, check=True, cwd=ROOT,
        env={**os.environ, "PYTHONPATH": str(ROOT)}, timeout=300,
    )  # fmt: skip
    assert ast.literal_eval(done.stdout.strip()) == [
        "sketch2sim",
        "sketch2sim.optim",
        "sketch2sim.optim.results_page",
        "sketch2sim.optim.results_page.__main__",
        "sketch2sim.optim.results_page.build",
        "sketch2sim.optim.results_page.markdown_html",
    ]


# -- the pins against the code (235.3, item 9 (c)) -------------------------------------------------


def test_each_copied_constant_equals_its_original():
    assert build.OBJECTIVES == tuple(chain_report.OBJECTIVES) == tuple(paper_log.OBJECTIVES)
    assert build.METRICS == tuple(chain_report.METRICS)
    assert list(build.CHAIN_LABELS.items()) == list(chain_report.LABELS.items())
    assert build.CAPEX_LABEL == paper_log.CAPEX_LABEL
    assert build.LABELS["capex_MUSD"] == paper_log.OBJECTIVE_LABELS["capex_MUSD"]
    assert {k: v for k, v in build.LABELS.items() if k != "capex_MUSD"} == {
        k: v for k, v in chain_report.LABELS.items() if k != "capex_MUSD"
    }
    assert list(build.LABELS) == list(build.METRICS)


@pytest.mark.parametrize(
    "value",
    [
        {"points": [{"id": 1, "values": {"made_up": 0.5}}], "keys": ["a", "b"]},
        ["</script>", "<!--", "&amp;", "a > b < c", "made-up " + chr(0xE9) + chr(0x2082) + chr(0x3B5)],
        {"nested": {"x": [None, True, False, 1, 1.25, -3e-9, 10**20]}},
        "</SCRIPT><script>made_up()</script>",
        [],
    ],
)
def test_the_escape_of_the_data_block_equals_chain_reports(value):
    assert build.safe_script_data(value) == chain_report._safe_script_data(value)


def _strict(raw: list[dict[str, Any]]) -> int:
    return paper_log.front_counts(raw, [], {}, {}, "made_up_base")["strict_front_points"]


def _rule_set(raw: list[dict[str, Any]]) -> set[int]:
    """The plain set by paper_log.front_counts itself: a point counts alone, and no other point
    beats it (the pair counts one, and with the point twice still one)."""
    out = set()
    for p in raw:
        if _strict([p]) != 1:
            continue
        if not any(_strict([q, p]) == 1 and _strict([q, p, p]) == 1 for q in raw if q is not p):
            out.add(p["eval_id"])
    return out


def _made_up_sets() -> list[list[dict[str, Any]]]:
    nan = float("nan")
    fixed = [
        list(POINTS.items()),
        [(1, (1, 1, 1)), (2, (1, 1, 1)), (3, (2, 2, 2)), (4, (1, 2, 1))],
        [(1, (1, 2, 3)), (2, (None, 0, 0)), (3, (nan, 0, 0)), (4, ("made-up", 0, 0)), (5, (True, 0, 0)),
         (6, (2, 1, 3))],
        [(7, (5.5, 6.5, 7.5))],
        [(i, (3, 3, 3)) for i in range(1, 5)],
    ]  # fmt: skip
    rng = random.Random(4242)
    for _ in range(6):
        fixed.append(
            [(i, tuple(rng.choice((0, 1, 2, 3, 0.5, None)) for _ in range(3))) for i in range(1, 15)]
        )
    sets = []
    for items in fixed:
        sets.append(
            [{"eval_id": i, "metrics_verified": dict(zip(build.OBJECTIVES, values[:3]))} for i, values in items]
        )
    return sets


@pytest.mark.parametrize("raw", _made_up_sets())
def test_the_plain_set_is_the_set_of_paper_log_front_counts(raw):
    points = build.front_points(raw)
    plain = build.plain_front(points)
    assert set(plain) == _rule_set(raw)
    assert len(plain) == _strict(raw)
    assert sorted(p["id"] for p in points if p["plain"]) == sorted(plain)
