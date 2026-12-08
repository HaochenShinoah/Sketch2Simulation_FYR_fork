"""Tests of the results page, ``sketch2sim.optim.results_page`` (amendment 235, 235.3 items 4 to 6
and 9 (b), (c); amendment 236, 236.3 items 7 and 9 to 19; amendment 237, 237.2 and 237.6).

Every run folder here is made up by the test under pytest's temporary folder, with made-up names
and numbers alone: a few points with a known plain set and known pair fronts. No file of a real
run is read. The pins compare the package's copies with ``chain_report``, ``paper_log`` and
``a3_tradeoff``, which the pin tests import inside themselves (236.3 item 17 (e)). Two more tests
import inside themselves: the test of a cell of the report (``chain_report``, which writes the
cell) and the test of the audit's tokens (``tests/optim/r_s1_helpers.py``, which loads the audit's
matcher). Every other test needs the standard library, pytest and the package alone.
"""

from __future__ import annotations

import ast
import hashlib
import html
import html.parser
import json
import os
import random
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from sketch2sim.optim.results_page import __main__ as cli
from sketch2sim.optim.results_page import build

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "sketch2sim" / "optim" / "results_page"
NAME = "Case9_B1"
RUN_ID = "20991231T235959"
SEARCH_ID = hashlib.sha256(b"a made-up search").hexdigest()
SEARCH_REL = f"search/{RUN_ID}/search/{SEARCH_ID}"
BASE_ID = "made_up_base-0000000000000000"
DEFAULT: Any = object()
"""A keyword left at DEFAULT writes the made-up file; None leaves the file out."""
MISSING: Any = object()
"""A value that the test leaves out of its record."""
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
        "base_case_id": BASE_ID,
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
        "base_case_id": BASE_ID,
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
    if search is MISSING:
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
    """The page of a made-up run, built by the command: exit 0, and no word None anywhere."""
    run = make_run(tmp_path, **kwargs)
    code, lines, _ = call(capsys, "--run", str(run))
    assert (code, lines) == (0, [{"code": "written", "page": str(page_path(run).resolve())}])
    page = page_path(run).read_text(encoding="utf-8")
    assert "None" not in page
    return run, page


def data_of(page: str) -> dict[str, Any]:
    match = DATA_BLOCK.search(page)
    assert match is not None
    return json.loads(match.group(1))


def part_of(page: str, start: str, end: str) -> str:
    return page.split(start, 1)[1].split(end, 1)[0]


def snapshot(folder: Path) -> list[tuple[str, int | None, str | None]]:
    """Every file and folder under ``folder``, with the size and the SHA-256 of each file."""
    out: list[tuple[str, int | None, str | None]] = []
    for path in sorted(folder.rglob("*")):
        name = path.relative_to(folder).as_posix()
        if path.is_dir():
            out.append((name, None, None))
        else:
            data = path.read_bytes()
            out.append((name, len(data), hashlib.sha256(data).hexdigest()))
    return out


def state(run: Path) -> tuple[list[tuple[str, int | None, str | None]], list[str]]:
    """236.3 item 18 (d): the snapshot of the run folder and the listing of the page's folder."""
    return snapshot(run), sorted(p.name for p in run.parent.iterdir())


def nothing_new(run: Path, before: tuple[Any, Any]) -> None:
    assert state(run) == before


def leftovers(folder: Path) -> list[str]:
    return sorted(p.name for p in folder.iterdir() if p.name.endswith(".tmp"))


class Tags(html.parser.HTMLParser):
    """The elements of a page as a browser's parser finds them: each start tag with its
    attributes, and the text of each script and style element."""

    def __init__(self, text: str) -> None:
        super().__init__(convert_charrefs=True)
        self.tags: list[tuple[str, list[tuple[str, str | None]]]] = []
        self.scripts: list[list[Any]] = []
        self.styles: list[str] = []
        self._open: str | None = None
        self.feed(text)
        self.close()

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.tags.append((tag, attrs))
        if tag == "script":
            self.scripts.append([dict(attrs), ""])
        if tag in ("script", "style"):
            self._open = tag

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.tags.append((tag, attrs))

    def handle_endtag(self, tag: str) -> None:
        if tag == self._open:
            self._open = None

    def handle_data(self, data: str) -> None:
        if self._open == "script":
            self.scripts[-1][1] += data
        elif self._open == "style":
            self.styles.append(data)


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


def test_the_fixed_sentences_of_parts_1_and_2(tmp_path, capsys):
    """The fixed sentences of parts 1 and 2: the template's sentences with the corrected words of
    237.6 (the constants ``PART1_*``, ``PART2_*`` and ``PAIRS_*`` of ``build``): a change of their
    words is a change there and here. The forms for other counts: the five fronts below."""
    _, page = built(tmp_path, capsys)
    eps = "&epsilon;"
    assert (
        '<p class="lead">All 7 designs here are the front that F1 delivered (status <code>verified_front</code>). '
        "Each was solved once more to verify it, cold from the base case, and is delivered only if this verify "
        f"solve converges and breaks no limit by more than its tolerance {eps}<sub>g</sub>. A design is not on "
        "this front when another delivered design is better in all three objectives, each by more than that "
        f"objective's tolerance {eps}. So this is an <strong>{eps}-Pareto front</strong>, not an exact Pareto "
        f"front: 5 of the 7 designs form the plain Pareto front (part 2), and the other 2 stay by the {eps} rule "
        "above.</p>"
    ) in page
    assert '<p class="small">Values of the verify solve (<code>metrics_verified</code> in ' \
           "<code>pareto_front.json</code>). Labels mark " in page  # fmt: skip
    assert "<span>Show the designs that are not plain Pareto (off: the plain Pareto front alone)</span>" in page
    assert (
        '<p class="lead">5 of the 7 delivered designs: no other delivered design is at least as good in all '
        "three objectives and better in one (values of the verify solve; the rule of "
        "<code>front.counts.strict_front_points</code>). In each chart the filled designs, joined by the line, "
        "are those that no other of these 5 designs beats in the chart's two objectives; a hollow design is "
        "beaten in that pair and stays on the front through the third objective.</p>"
    ) in page


STATE = "(status <code>verified_front</code>)"
SOLVE = (
    "was solved once more to verify it, cold from the base case, and is delivered only if this verify solve "
    "converges and breaks no limit by more than its tolerance &epsilon;<sub>g</sub>. A design is not on this front "
    "when another delivered design is better in all three objectives, each by more than that objective's "
    "tolerance &epsilon;. So this is an <strong>&epsilon;-Pareto front</strong>"
)
VERIFY = (
    "no other delivered design is at least as good in all three objectives and better in one (values of the "
    "verify solve; the rule of <code>front.counts.strict_front_points</code>)."
)
CHARTS = (
    "In each chart the filled designs, joined by the line, are those that no other of these {} designs beats in "
    "the chart's two objectives; a hollow design is beaten in that pair and stays on the front through the third "
    "objective."
)
FILLED = "In each chart this design is filled."
NOT_PLAIN = "Not plain Pareto, kept by the &epsilon; rule ({})"
FIVE_FRONTS = {
    # 237.6 item 11 (b): the readings (CapEx, OpEx, CO2e, energy, purity), made up, and the whole words
    "n 7, plain 5, not plain 2": (
        POINTS,
        f"All 7 designs here are the front that F1 delivered {STATE}. Each {SOLVE}, not an exact Pareto front: 5 "
        "of the 7 designs form the plain Pareto front (part 2), and the other 2 stay by the &epsilon; rule above.",
        f"5 of the 7 delivered designs: {VERIFY} {CHARTS.format(5)}",
        ["7 designs", "5 designs"], ["Plain Pareto (5)", NOT_PLAIN.format(2)],
        ["Table of the 7 delivered designs", "Table of the 5 plain Pareto designs"],
    ),
    "n 3, every design plain": (
        {1: (1.0, 3.0, 2.0, 5.0, 0.5), 2: (2.0, 2.0, 1.0, 5.0, 0.5), 3: (3.0, 1.0, 3.0, 5.0, 0.5)},
        f"All 3 designs here are the front that F1 delivered {STATE}. Each {SOLVE}; here all 3 designs also form "
        "the plain Pareto front (part 2).",
        f"3 of the 3 delivered designs: {VERIFY} {CHARTS.format(3)}",
        ["3 designs", "3 designs"], ["Plain Pareto (3)", NOT_PLAIN.format(0)],
        ["Table of the 3 delivered designs", "Table of the 3 plain Pareto designs"],
    ),
    "one design": (
        {21: (2.0, 3.0, 4.0, 5.0, 0.5)},
        f"The 1 design here is the front that F1 delivered {STATE}. It {SOLVE}; here the 1 design is also the plain "
        "Pareto front (part 2).",
        f"The 1 delivered design: {VERIFY} {FILLED}",
        ["1 design", "1 design"], ["Plain Pareto (1)", NOT_PLAIN.format(0)],
        ["Table of the 1 delivered design", "Table of the 1 plain Pareto design"],
    ),
    "n 2, plain 1, not plain 1": (
        {1: (1.0, 1.0, 1.0, 5.0, 0.5), 2: (2.0, 2.0, 2.0, 5.0, 0.5)},
        f"All 2 designs here are the front that F1 delivered {STATE}. Each {SOLVE}, not an exact Pareto front: 1 "
        "of the 2 designs forms the plain Pareto front (part 2), and the other 1 stays by the &epsilon; rule above.",
        f"1 of the 2 delivered designs: {VERIFY} {FILLED}",
        ["2 designs", "1 design"], ["Plain Pareto (1)", NOT_PLAIN.format(1)],
        ["Table of the 2 delivered designs", "Table of the 1 plain Pareto design"],
    ),
    "n 3, plain 2, not plain 1": (
        {1: (1.0, 2.0, 1.0, 5.0, 0.5), 2: (2.0, 1.0, 1.0, 5.0, 0.5), 3: (3.0, 3.0, 3.0, 5.0, 0.5)},
        f"All 3 designs here are the front that F1 delivered {STATE}. Each {SOLVE}, not an exact Pareto front: 2 "
        "of the 3 designs form the plain Pareto front (part 2), and the other 1 stays by the &epsilon; rule above.",
        f"2 of the 3 delivered designs: {VERIFY} {CHARTS.format(2)}",
        ["3 designs", "2 designs"], ["Plain Pareto (2)", NOT_PLAIN.format(1)],
        ["Table of the 3 delivered designs", "Table of the 2 plain Pareto designs"],
    ),
}


def _front_page(tmp_path: Path, capsys: pytest.CaptureFixture[str], readings: dict[int, tuple[Any, ...]]) -> str:
    return built(tmp_path, capsys, front=front_record(readings, extreme_ids=None))[1]


@pytest.mark.parametrize("form", list(FIVE_FRONTS))
def test_the_words_of_parts_1_and_2_for_five_fronts(tmp_path, capsys, form):
    """237.6 item 11 (b): for each made-up front, whole, the lead of part 1 and that of part 2, both
    badges, both entries of the legend, the text of the switch and the summaries of the two tables.
    The fifth front tells the two conditions of the last sentence of part 1 apart."""
    readings, lead1, lead2, badges, legend, summaries = FIVE_FRONTS[form]
    page = _front_page(tmp_path, capsys, readings)
    parts = part_of(page, "</header>", '<section class="part" id="part3">')
    assert re.findall(r'<p class="lead">(.*?)</p>', parts) == [lead1, lead2]
    assert re.findall(r'<span class="badge">(.*?)</span>', parts) == badges
    keys = part_of(parts, '<div class="legend" aria-label="Legend of part 1">', "</div>")
    assert re.findall(r"</svg>([^<]*)</span>", keys) == legend
    assert re.findall(r'id="show-eps" checked> <span>(.*?)</span>', parts) == [
        "Show the designs that are not plain Pareto (off: the plain Pareto front alone)"
    ]
    assert re.findall(r"<summary>(.*?)</summary>", parts) == summaries


@pytest.mark.parametrize(("count", "words"), [(24, "of the differences in 24 usable pairs"),
                                              (1, "of the difference in 1 usable pair")])  # fmt: skip
def test_the_first_chip_whole(tmp_path, capsys, count, words):
    """237.6 item 11 (c): the first chip, whole, for a count of the pairs of at least 2 and of 1."""
    record = disclosure()
    for entry in record["components"]["objectives"].values():
        entry["count"] = count
    _, page = built(tmp_path, capsys, front=front_record(estimator_disclosure=record))
    chips = re.findall(r'<div class="chips"><span>(.*?)</span>', page)
    assert chips == [f"&epsilon;, nearest-rank 95th percentile {words}:"]


def test_no_old_phrase_stays_in_parts_1_and_2_or_in_the_package(tmp_path, capsys):
    """237.6 item 11 (d), without regard to upper and lower case: from the section of part 1 up to
    the section of part 3, the page of each of the five fronts holds none of the old phrases, and
    no file of the package holds four of them."""
    old = ("a second time", "second solve", "leaves this front", "stay because of", "kept only by", "paired solves")
    for n, (readings, *_) in enumerate(FIVE_FRONTS.values()):
        page = _front_page(tmp_path / str(n), capsys, readings)
        parts = part_of(page, '<section class="part" id="part1">', '<section class="part" id="part3">').lower()
        assert [phrase for phrase in old if phrase in parts] == [], n
    for path in sorted(p for p in PACKAGE.iterdir() if p.is_file()):
        text = path.read_text(encoding="utf-8").lower()
        found = [w for w in ("kept only by", "paired solves", "second solve", "second-solve") if w in text]
        assert found == [], path.name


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
        assert sorted(by_id[idx]) == ["at_limit", "id", "plain", "v"]
        assert by_id[idx]["v"] == dict(zip(build.METRICS, values))
    assert by_id[13]["at_limit"] == ["made_up_limit"]
    assert by_id[12]["at_limit"] == []
    assert data["labelled"] == [11, 15, 13]


def test_the_plain_set_and_each_pair_front_are_right(tmp_path, capsys):
    _, page = built(tmp_path, capsys)
    data = data_of(page)
    assert sorted(p["id"] for p in data["points"] if p["plain"]) == PLAIN
    assert {(pair["kx"], pair["ky"]): pair["front"] for pair in data["pairs"]} == PAIR_FRONTS
    points, entries = build.front_points(front_record()["points"])
    assert entries == len(POINTS)
    assert sorted(build.plain_front(points)) == PLAIN
    plain = [p for p in points if p["plain"]]
    for (kx, ky), front in PAIR_FRONTS.items():
        assert build.pair_front(plain, kx, ky) == front
    assert "Plain Pareto (5)</span>" in page
    assert "Not plain Pareto, kept by the &epsilon; rule (2)</span>" in page
    assert "Show the designs that are not plain Pareto" in page
    assert "Table of the 7 delivered designs" in page and "Table of the 5 plain Pareto designs" in page
    assert "<code>paper_summary.json</code> gives <code>front.counts.strict_front_points</code> = 5; " \
           "this page counts 5." in page  # fmt: skip
    assert "<span>&epsilon;, nearest-rank 95th percentile of the differences in 24 usable pairs:</span>" in page
    assert "Not on this page" not in page


def test_two_cited_values_that_read_the_same_at_six_digits_get_more_digits(tmp_path, capsys):
    assert build.cite_texts([0.71234561, 0.71234567]) == ["0.7123456", "0.7123457"]
    assert build.cite_texts([123456.7, 123456.8, 3]) == ["123456.7", "123456.8", "3"]
    assert build.cite_texts([2.5, 2.5, 7.25]) == ["2.5", "2.5", "7.25"]
    odd = [1.5, None, "made-up", True, 10**400, float("nan"), float("-inf")]
    assert build.cite_texts(odd) == ["1.5", *[DASH] * 6]
    _, page = built(tmp_path, capsys)
    assert "(ranges/purity.k0 = 0.7123456; ranges/purity.k1 = 0.7123457)" in page


# -- each case of 235.3, item 6 and 236.3, item 13 -------------------------------------------------


def test_no_a3_file_still_gives_a_page(tmp_path, capsys):
    _, page = built(tmp_path, capsys, a3=None)
    assert '<p class="src"><code>a3_tradeoff.json</code> is not in the search folder.</p>' in page
    assert "a3_tradeoff.json " not in page.split("<footer>")[1]


@pytest.mark.parametrize("source", ["llm", "fallback"])
def test_the_a3_record_shows_each_value_under_its_key(tmp_path, capsys, source):
    """236.3 item 9: no word of the builder stands for a value of the file (the source ``llm`` is
    not "model", ``fallback`` not "rules-only fallback"): each value stands under its key."""
    _, page = built(tmp_path, capsys, a3=a3_record(source=source))
    part = part_of(page, "<h3>3.1 Trade-offs (A3)</h3>", "<h3>3.2")
    reason = "made_up_reason" if source == "fallback" else DASH
    assert '<p class="src">From <code>a3_tradeoff.json</code>.</p>' in part
    assert (
        f"<tr><td><code>source</code></td><td>{source}</td></tr>"
        f"<tr><td><code>fallback_reason</code></td><td>{reason}</td></tr>"
        "<tr><td><code>call_id</code></td><td>call-made-up-1</td></tr>"
        "<tr><td><code>answer.recommended_eval_id</code></td><td>13</td></tr>"
    ) in part
    assert "<h4>Trade-offs</h4>\n<ul><li>Made-up trade-off.<span class=\"cites\">" in part
    assert "<h4>Relations (made-up note)</h4>" in part
    assert "<th><code>a</code></th><th><code>b</code></th><th><code>direction</code></th>" in part
    assert "<td>capex_MUSD</td><td>opex_MUSD_y</td><td>conflict</td>" in part
    assert "<h4>Reason</h4>\n<p>Made-up reason.</p>" in part
    for words in ("model", "rules-only", "Recommended point", "Source:", " and "):
        assert words not in part


def test_a_part_of_the_a3_answer_that_is_missing_shows_one_line(tmp_path, capsys):
    record = a3_record()
    record["answer"]["tradeoffs"] = "made-up"
    record["answer"]["relations"] = None
    record["answer"]["recommended_eval_id"] = None
    del record["answer"]["reason"]
    _, page = built(tmp_path, capsys, a3=record)
    part = part_of(page, "<h3>3.1 Trade-offs (A3)</h3>", "<h3>3.2")
    assert f"<tr><td><code>answer.recommended_eval_id</code></td><td>{DASH}</td></tr>" in part
    assert (
        '<h4>Trade-offs</h4>\n<p class="src"><code>answer.tradeoffs</code> in <code>a3_tradeoff.json</code> is not '
        "a list.</p>"
    ) in part
    assert (
        '<h4>Relations (made-up note)</h4>\n<p class="src"><code>answer.relations</code> in '
        "<code>a3_tradeoff.json</code> is null.</p>"
    ) in part
    assert (
        '<h4>Reason</h4>\n<p class="src"><code>answer.reason</code> is not in <code>a3_tradeoff.json</code>.</p>'
    ) in part
    assert "<h3>3.2 Recommendation by the workbook weights</h3>" in page


def test_an_a3_record_without_its_answer_and_with_entries_that_are_no_objects(tmp_path, capsys):
    record = a3_record()
    del record["answer"]
    _, page = built(tmp_path, capsys, a3=record)
    part = part_of(page, "<h3>3.1 Trade-offs (A3)</h3>", "<h3>3.2")
    assert "<tr><td><code>answer.recommended_eval_id</code></td><td>absent</td></tr>" in part
    assert part.endswith('<p class="src"><code>answer</code> is not in <code>a3_tradeoff.json</code>.</p>\n')
    record = a3_record()
    record["answer"]["tradeoffs"].append("made-up")
    record["answer"]["relations"] = [7, {"a": "made_up_a", "b": None}]
    page = page_path(make_run(tmp_path / "again", a3=record))
    assert call(capsys, "--run", str(page.with_name(NAME)))[0] == 0
    part = part_of(page.read_text(encoding="utf-8"), "<h3>3.1 Trade-offs (A3)</h3>", "<h3>3.2")
    assert part.count("<li>") == 1
    assert (
        '<p class="src">Not shown: 1 of the entries of <code>answer.tradeoffs</code> in <code>a3_tradeoff.json</code>, '
        "which are not objects.</p>"
    ) in part
    assert f"<td>made_up_a</td><td>{DASH}</td><td>{DASH}</td>" in part
    assert "Not shown: 1 of the entries of <code>answer.relations</code>" in part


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


def test_a_section_or_a_line_of_report_md_that_is_missing_shows_one_line(tmp_path, capsys):
    report = REPORT_MD.replace("## Process basis", "## Made-up basis").replace("Changed front membership. none.", "")
    _, page = built(tmp_path, capsys, report=report)
    assert (
        '<h3>3.5 Process basis</h3>\n<p class="src"><code>report.md</code> has no section "Process basis".</p>'
    ) in page
    assert '<p class="src"><code>report.md</code> has no line that begins "Changed front membership.".</p>' in page
    assert "<p>Front counts (the fields of front.counts). Delivered points: 7.</p>" in page


def test_no_paper_summary_still_gives_a_page(tmp_path, capsys):
    _, page = built(tmp_path, capsys, summary=None)
    assert '<p class="small"><code>paper_summary.json</code> is not in the search folder.</p>' in page
    assert '<p class="src"><code>paper_summary.json</code> is not in the search folder.</p>' in page
    assert "Use beside limits" not in page


@pytest.mark.parametrize(
    ("value", "words"),
    [(MISSING, "<code>use_beside_limits</code> is not in <code>paper_summary.json</code>"),
     (None, "<code>use_beside_limits</code> in <code>paper_summary.json</code> is null"),
     ("made-up", "<code>use_beside_limits</code> in <code>paper_summary.json</code> is not a list")],
)  # fmt: skip
def test_use_beside_limits_that_is_missing_or_no_list(tmp_path, capsys, value, words):
    record = summary_record()
    if value is MISSING:
        del record["use_beside_limits"]
    else:
        record["use_beside_limits"] = value
    _, page = built(tmp_path, capsys, summary=record)
    assert f'<h4>Use beside limits</h4>\n<p class="src">{words}.</p>' in page


def test_use_beside_limits_shows_each_value_under_its_key(tmp_path, capsys):
    record = summary_record()
    record["use_beside_limits"].append("made-up")
    _, page = built(tmp_path, capsys, summary=record)
    assert (
        "<th><code>what</code></th><th><code>use</code></th><th><code>limit</code></th><th><code>unit</code></th>"
    ) in page
    assert f'<td>made-up use</td><td class="num">3</td><td class="num">{DASH}</td><td>made-up unit</td>' in page
    assert "Not shown: 1 of the entries of <code>use_beside_limits</code> in <code>paper_summary.json</code>" in page


@pytest.mark.parametrize(
    ("front_counts", "row"),
    [(None, f"<td><code>front.counts</code></td><td>{DASH}</td>"),
     ({"error": "MadeUpError: made-up"}, "<td><code>front.counts.error</code></td><td>MadeUpError: made-up</td>"),
     (counts(True), "<td><code>front.counts.strict_front_points</code></td><td>true</td>"),
     (counts(5.0), "<td><code>front.counts.strict_front_points</code></td><td>5</td>"),
     (counts(10**400), f"<td><code>front.counts.strict_front_points</code></td><td>{10**400}</td>")],
)  # fmt: skip
def test_front_counts_without_an_int_count(tmp_path, capsys, front_counts, row):
    """The note of part 2 compares only an int that is no bool (and that a float holds); part 3
    shows the value of the file as it is (the template's ``show()``)."""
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


@pytest.mark.parametrize("count", [[24], {"made_up": 24}, True, "24", None, 24.0, 10**400, MISSING, 25])
def test_the_words_on_the_count_of_pairs_are_left_out_without_one_int_count(tmp_path, capsys, count):
    """Point 21 of the coordinator: the words on the count of the pairs are left out where the one
    count is no int or is a bool, as the template leaves them out where the counts differ (25)."""
    record = disclosure()
    if count is MISSING:
        del record["components"]["objectives"]["co2e_kg_t"]["count"]
    else:
        record["components"]["objectives"]["co2e_kg_t"]["count"] = count
    _, page = built(tmp_path, capsys, front=front_record(estimator_disclosure=record))
    assert "<span>&epsilon;, nearest-rank 95th percentile:</span><span>CapEx 0.125 MUSD</span>" in page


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


LABELS_LINE = "Labels mark the design of the lowest value of each objective: "
OWN_ALL = "the page's own lowest values, because <code>selection.extreme_ids</code> names no design of this page"


def test_the_labels_where_the_key_gives_a_design_for_every_objective(tmp_path, capsys):
    """Point 22 of the coordinator, the first form: the labels are the usable ids of
    ``selection.extreme_ids`` (ints, no bools, ids of points that count), and the words in
    brackets are the template's."""
    extremes = {"capex_MUSD": [12, 9999, True], "opex_MUSD_y": [15], "co2e_kg_t": [13, 17, 13]}
    _, page = built(tmp_path, capsys, front=front_record(extreme_ids=extremes))
    assert data_of(page)["labelled"] == [12, 15, 13, 17]
    assert f"{LABELS_LINE}12 (CapEx); 15 (OpEx); 13 ({CO2E}); 17 ({CO2E}) (<code>selection.extreme_ids</code>)." in page
    _, page = built(tmp_path / "default", capsys)
    assert f"{LABELS_LINE}11 (CapEx); 15 (OpEx); 13 ({CO2E}) (<code>selection.extreme_ids</code>)." in page


@pytest.mark.parametrize(
    ("extremes", "labelled", "names"),
    [({"capex_MUSD": [12, 12, 9999], "opex_MUSD_y": [], "co2e_kg_t": [9999, True]}, [12, 15, 13], f"OpEx, {CO2E}"),
     ({"capex_MUSD": [11], "opex_MUSD_y": [15], "co2e_kg_t": None}, [11, 15, 13], CO2E)],
)  # fmt: skip
def test_the_labels_where_the_key_gives_no_design_for_an_objective(tmp_path, capsys, extremes, labelled, names):
    """Point 22 of the coordinator, the second form: for an objective without a usable id the
    page marks its own design of the lowest value, as the template does, and the words in
    brackets say so."""
    _, page = built(tmp_path, capsys, front=front_record(extreme_ids=extremes))
    assert data_of(page)["labelled"] == labelled
    marks = f"{labelled[0]} (CapEx); {labelled[1]} (OpEx); {labelled[2]} ({CO2E})"
    words = f"for {names} the page's own lowest value, because the key names no design of this page there"
    assert f"{LABELS_LINE}{marks} (<code>selection.extreme_ids</code>; {words})." in page


@pytest.mark.parametrize("extremes", [MISSING, None, "made-up", {}, {k: [9999] for k in build.OBJECTIVES}])
def test_the_labels_where_the_key_gives_no_design_at_all(tmp_path, capsys, extremes):
    """Point 22 of the coordinator, the third form."""
    record = front_record(extreme_ids=None)  # the key left out
    if extremes is not MISSING:
        record["selection"]["extreme_ids"] = extremes
    _, page = built(tmp_path, capsys, front=record)
    assert data_of(page)["labelled"] == [11, 15, 13]
    assert f"{LABELS_LINE}11 (CapEx); 15 (OpEx); 13 ({CO2E}) ({OWN_ALL})." in page


def test_the_page_own_lowest_value_follows_the_rule_of_pareto_delivery():
    """Point 22 (b): among the points that count, the lowest reading of the objective; among
    equal ones the lowest readings of the other two in the order of OBJECTIVES; every point
    with exactly that lowest triple."""
    triples = {1: (1, 5, 5), 2: (1, 4, 9), 3: (1, 4, 9), 4: (2, 1, 1), 5: (3, 1, 1)}
    points = [{"id": i, "v": dict(zip(build.OBJECTIVES, triple))} for i, triple in triples.items()]
    assert build.lowest(points, "capex_MUSD") == [2, 3]
    assert build.lowest(points, "opex_MUSD_y") == [4]
    assert build.lowest(points, "co2e_kg_t") == [4]


@pytest.mark.parametrize(
    ("selection", "status"),
    [(MISSING, "<code>selection.status</code> is not in <code>pareto_front.json</code>"),
     ("made-up", "<code>selection.status</code> is not in <code>pareto_front.json</code>"),
     ({"status": None}, "<code>selection.status</code> in <code>pareto_front.json</code> is null"),
     ({"status": 7}, "<code>selection.status</code> in <code>pareto_front.json</code> is not a text")],
)  # fmt: skip
def test_a_selection_that_is_missing_or_no_object(tmp_path, capsys, selection, status):
    record = front_record()
    if selection is MISSING:
        del record["selection"]
    else:
        record["selection"] = selection
    _, page = built(tmp_path, capsys, front=record)
    assert f"All 7 designs here are the front that F1 delivered ({status})." in page
    disclosure_line = "<code>selection.estimator_disclosure</code> is not in <code>pareto_front.json</code>"
    assert f'<p class="src">{disclosure_line}.</p>' in page
    assert f"{LABELS_LINE}11 (CapEx); 15 (OpEx); 13 ({CO2E}) ({OWN_ALL})." in page


def test_an_empty_list_of_knee_ids(tmp_path, capsys):
    """235.3 item 6 names this case. The builder reads no knee ids (neither ``selection.knee_ids``
    nor the ``knee`` of a point), so an empty list changes nothing of the page's sets."""
    record = front_record(knee_ids=[])
    for raw in record["points"]:
        raw["knee"] = False
    _, page = built(tmp_path, capsys, front=record)
    data = data_of(page)
    assert sorted(p["id"] for p in data["points"] if p["plain"]) == PLAIN
    assert {(pair["kx"], pair["ky"]): pair["front"] for pair in data["pairs"]} == PAIR_FRONTS


def test_a_front_of_one_point(tmp_path, capsys):
    record = front_record({21: (2.0, 3.0, 4.0, 5.0, 0.5)}, extreme_ids={k: [21] for k in build.OBJECTIVES})
    _, page = built(tmp_path, capsys, front=record, summary=summary_record(counts(1)))
    data = data_of(page)
    assert [p["id"] for p in data["points"] if p["plain"]] == [21]
    assert [pair["front"] for pair in data["pairs"]] == [[21], [21], [21]]
    assert "Plain Pareto (1)</span>" in page and "Not plain Pareto, kept by the &epsilon; rule (0)</span>" in page
    assert "this page counts 1." in page


def test_a_metric_with_the_same_reading_in_every_design(tmp_path, capsys):
    """Every design has the purity 0.5: each table shows it with its 8 decimals, the data block holds
    it, and every design has all five readings (the script draws one mark in the middle of the
    axis; it is read, not run here)."""
    same = {i: (*v[:4], 0.5) for i, v in POINTS.items()}
    _, page = built(tmp_path, capsys, front=front_record(same))
    data = data_of(page)
    assert {p["v"]["purity"] for p in data["points"]} == {0.5}
    assert page.count('<td class="num">0.50000000</td>') == len(POINTS) + len(PLAIN)
    assert "<p>7 of 7 verified subjects have all five finite, physically valid readings" in page


def test_a_reading_of_energy_or_purity_that_is_no_finite_number(tmp_path, capsys):
    """236.3 item 13 (e): null in the data block, a dash in a table, no value in a chart."""
    odd = dict(POINTS)
    odd[16] = (4.0, 7.0, 8.0, float("nan"), 1.5)  # NaN; a purity above 1
    odd[17] = (6.0, 5.0, 3.0, "made-up", None)
    odd[18] = (7.0, 8.0, 9.0, float("inf"), -0.5)
    odd[19] = (8.0, 9.0, 10.0, True, "0.5")
    _, page = built(tmp_path, capsys, front=front_record(odd))
    data = data_of(page)
    by_id = {p["id"]: p for p in data["points"]}
    for idx in (16, 17, 18, 19):
        assert by_id[idx]["v"]["energy_GJ_t"] is None and by_id[idx]["v"]["purity"] is None
    assert sorted(i for i, p in by_id.items() if p["plain"]) == PLAIN
    parts = part_of(page, "</header>", '<section class="part" id="part3">')
    assert parts.count(f'<td class="num">{DASH}</td>') == 8  # part 1's table; part 2's holds none of them
    assert "unavailable" not in parts
    assert "<p>5 of 9 verified subjects have all five finite, physically valid readings" in page
    assert "NaN" not in DATA_BLOCK.search(page).group(1) and "Infinity" not in DATA_BLOCK.search(page).group(1)


def test_a_number_that_is_no_finite_number_never_raises(tmp_path, capsys):
    """The coordinator's points 8 and 21: where a number is expected (a reading, an objective, a
    width of epsilon, a cited value, a count) it is first tested, a finite number that is no
    bool; one that fails shows as a dash or its chip is left out, also an int too large for a
    float. Part 3 shows a value of a file as it is (the template's ``show()``)."""
    big = 10**400
    odd = dict(POINTS)
    odd[16] = (4.0, 7.0, 8.0, big, 0.5)  # an energy: null
    odd[18] = (big, 5.0, 3.0, 37.5, 0.5)  # an objective: the point does not count
    record = disclosure()
    record["components"]["objectives"]["co2e_kg_t"].update(nearest_rank=big, count=big)
    summary = summary_record()
    summary.update(budget=big, final_hv=float("nan"), code_dirty=True)
    _, page = built(tmp_path, capsys, front=front_record(odd, estimator_disclosure=record), summary=summary,
                    a3=a3_record(cites=[big, 0.5, True]))  # fmt: skip
    data = data_of(page)
    by_id = {p["id"]: p for p in data["points"]}
    assert by_id[16]["v"]["energy_GJ_t"] is None and 18 not in by_id
    assert "<span>&epsilon;, nearest-rank 95th percentile:</span><span>CapEx 0.125 MUSD</span>" \
           "<span>OpEx 0.250 MUSD/y</span></div>" in page  # fmt: skip
    assert "<code>selection.estimator_disclosure.components.objectives.co2e_kg_t.nearest_rank</code>" in page
    assert f"(ranges/purity.k0 = {DASH}; ranges/purity.k1 = 0.5; ranges/purity.k2 = {DASH})" in page
    assert f"<td><code>budget</code></td><td>{big}</td>" in page
    assert "<td><code>final_hv</code></td><td>nan</td>" in page
    assert "<td><code>code_dirty</code></td><td>true</td>" in page


def test_an_entry_that_does_not_count_is_left_out_and_counted(tmp_path, capsys):
    """236.3 item 13 (d) and the coordinator's points 3 and 24 (h): an entry counts where it is an
    object with an int ``eval_id`` that is no bool, of an absolute value of at most 2**53 - 1,
    that no earlier entry holds, and a finite reading of each objective; one line gives the
    number of the others, the note of part 2 gives it too, and no id and no value of theirs is
    on the page."""
    record = front_record()
    odd = [
        "made-up",
        {**point(9001, POINTS[11]), "eval_id": True},  # a boolean is no integer
        {**point(9002, POINTS[11]), "eval_id": "9002"},
        {**point(9003, POINTS[11]), "eval_id": 9003.0},
        point(11, (77.25, 1.0, 1.0, 1.0, 0.5)),  # the id of an earlier entry
        {k: v for k, v in point(9004, POINTS[11]).items() if k != "metrics_verified"},
        {**point(9005, POINTS[11]), "metrics_verified": [1.0, 2.0, 3.0]},
        point(9006, (None, 1.0, 1.0, 1.0, 0.5)),
        point(9007, (float("inf"), 1.0, 1.0, 1.0, 0.5)),
        point(9008, (1.0, "made-up", 1.0, 1.0, 0.5)),
        point(9009, (1.0, 1.0, True, 1.0, 0.5)),
        point(9010, (1.0, 1.0, float("nan"), 1.0, 0.5)),
        point(9011, (None, 1.0, 1.0, 1.0, 0.5)),
        point(9011, (1.0, 1.0, 1.0, 1.0, 0.5)),  # also the id of an earlier entry that does not count
        point(2**53, (1.0, 1.0, 1.0, 1.0, 0.5)),  # beyond the ids that the page's script reads exactly
        point(-(2**53), (1.0, 1.0, 1.0, 1.0, 0.5)),
        point(9012, (10**400, 1.0, 1.0, 1.0, 0.5)),  # an int too large for a float
    ]
    record["points"] += odd
    _, page = built(tmp_path, capsys, front=record)
    data = data_of(page)
    assert sorted(p["id"] for p in data["points"]) == sorted(POINTS)
    assert sorted(p["id"] for p in data["points"] if p["plain"]) == PLAIN
    entries = len(POINTS) + len(odd)
    assert (
        f'<p class="small">Not on this page: {len(odd)} of the {entries} entries of <code>points</code> '
        "in <code>pareto_front.json</code>. An entry is shown where it is an object with an integer "
        "<code>eval_id</code> that no earlier entry holds and a finite reading of each objective in "
        "<code>metrics_verified</code>.</p>"
    ) in page
    assert (
        "<code>front.counts.strict_front_points</code> = 5; this page counts 5 and leaves out "
        f"{len(odd)} of the {entries} entries of <code>points</code>.</p>"
    ) in page
    shown = DATA_BLOCK.search(page).group(1) + part_of(page, "</header>", '<section class="part" id="part3">')
    for idx in (*range(9001, 9013), 2**53):
        assert str(idx) not in shown
    assert "77.25" not in shown


def test_an_eval_id_of_the_largest_safe_value_counts(tmp_path, capsys):
    """The coordinator's point 24 (h): an id of an absolute value of at most 2**53 - 1 counts."""
    safe = {2**53 - 1: (1.0, 9.0, 9.0, 1.0, 0.5), -(2**53 - 1): (9.0, 1.0, 9.0, 1.0, 0.5), 3: (9.0, 9.0, 1.0, 1.0, 0.5)}
    _, page = built(tmp_path, capsys, front=front_record(safe, extreme_ids=None))
    assert sorted(p["id"] for p in data_of(page)["points"]) == sorted(safe)
    assert f'<td class="num">{2**53 - 1}</td>' in page and f'<td class="num">{-(2**53 - 1)}</td>' in page


def test_an_at_limit_that_is_no_list_shows_a_dash(tmp_path, capsys):
    record = front_record()
    del record["points"][0]["at_limit"]  # design 11
    record["points"][2]["at_limit"] = "made-up"  # design 13
    _, page = built(tmp_path, capsys, front=record)
    by_id = {p["id"]: p for p in data_of(page)["points"]}
    assert by_id[11]["at_limit"] is None and by_id[13]["at_limit"] is None and by_id[12]["at_limit"] == []
    parts = part_of(page, "</header>", '<section class="part" id="part3">')
    assert parts.count(f"<td>{DASH}</td></tr>") == 4  # designs 11 and 13 in the tables of parts 1 and 2
    assert "made-up</td></tr>" not in parts and "m, a, d, e" not in page


def test_an_entry_of_at_limit_that_is_no_text_shows_as_a_value_of_the_run(tmp_path, capsys):
    """237.2 item 17 (c): an entry of ``at_limit`` that is no text shows as the builder shows a value
    of a run (the template's ``show()``), in the data block and in the tables, never as None."""
    record = front_record()
    record["points"][2]["at_limit"] = [None, 2.5, True, 7, {"made_up": 1}, ["made-up"], "made_up_limit"]  # design 13
    _, page = built(tmp_path, capsys, front=record)
    shown = [DASH, "2.5", "true", "7", "made_up = 1", "made-up", "made_up_limit"]
    assert {p["id"]: p for p in data_of(page)["points"]}[13]["at_limit"] == shown
    assert page.count(f"<td>{', '.join(shown)}</td></tr>") == 2  # the tables of parts 1 and 2


def _script() -> str:
    """The text of the template's script (not its data block)."""
    found = Tags(build.TEMPLATE.read_text(encoding="utf-8"))
    return next(body for attrs, body in found.scripts if not attrs)


def _function(script: str, name: str) -> str:
    """The text of the function ``name`` of the page's script, up to its closing brace."""
    return script.split(f"function {name}(", 1)[1].split("\n}\n", 1)[0]


def _escaped(expression: str) -> bool:
    """Whether ``expression`` is, as a whole, one call of the script's escape function."""
    if not expression.startswith("escHtml(") or not expression.endswith(")"):
        return False
    depth = 0
    for char in expression[len("escHtml") : -1]:
        depth += {"(": 1, ")": -1}.get(char, 0)
        if depth == 0:  # the call closes before the end
            return False
    return depth == 1


OWN_VALUES = {
    # 237.2 item 2: the expressions that may stand without escHtml in a template literal that reaches
    # innerHTML, place by place (the reader page of the second review, its finding 1), each a value of
    # the builder or of the script and never a text of a run
    "showTip": {
        "p.id": "an id, an int that the builder let pass",
        "DOT": "a constant of the script",
        "kind": "the builder's words, plain Pareto or not plain Pareto",
        'rows.join("")': "the rows of the tooltip, whose literal is checked with the others",
        "valueText(k, p.v[k])": "a formatted number, or the word unavailable",
    },
    "keyHtml": {
        "mark": "a mark of the table of keyHtml, a string constant",
        "text": "the words of a legend entry: the literals of the two calls of keyHtml, checked with the others",
    },
    "legend": {"front.length": "a count", "plainIds.length": "a count", "rest.length": "a count"},
}
# the right side of the tooltip's innerHTML and the legend of part 2, word for word (the same finding)
TIP_HTML = """`<b>Design ${p.id} ${DOT} ${kind}</b><table>${rows.join("")}`
    + '<tr><td>At limit</td><td id="tip-limit"></td></tr></table>'"""
LEGEND_HTML = """keyHtml(front.length > 1 ? "front" : "frontdot", `Front of this pair (${front.length} of `
    + `${plainIds.length})`) + keyHtml("hollow", `Dominated in this pair, Pareto in 3-D (${rest.length})`)"""


def test_a_limit_name_is_text_in_the_tables_and_in_the_tooltip(tmp_path, capsys):
    """237.2 item 2: a limit name that holds ``<``, ``&`` and both quotes is written escaped in the
    builder's tables. In the script, the literals that reach ``innerHTML`` are those of the tooltip
    (``showTip``) and of the legends of part 2 (``keyHtml`` and its two calls, which ``scatter``
    gets as ``cfg.legend``); the right side of the tooltip's ``innerHTML`` and the two calls stand
    word for word as :data:`TIP_HTML` and :data:`LEGEND_HTML`, every ``${`` of a place is read, and
    each ``${...}`` is one call of ``escHtml`` or one of the values that :data:`OWN_VALUES` allows in
    its place; the test fails for every other. The tooltip sets the names of
    ``at_limit`` as text, a dash where they are not known; the escape function escapes ``&``,
    ``<``, ``>`` and both quotes. The script is read here, not run in a browser."""
    name = "made_up <b>a</b> & \"b\" 'c'"
    record = front_record()
    record["points"][2]["at_limit"] = [name]  # design 13, plain: in the tables of parts 1 and 2
    _, page = built(tmp_path, capsys, front=record)
    assert page.count(f"<td>{html.escape(name)}</td></tr>") == 2
    assert "<b>a</b>" not in page
    assert {p["id"]: p for p in data_of(page)["points"]}[13]["at_limit"] == [name]
    script = _script()
    for sink in ("outerHTML", "insertAdjacentHTML", "document.write", "DOMParser", "createContextualFragment"):
        assert sink not in script
    sinks = re.findall(r"(\w+)\.innerHTML\s*=\s*(.*?);[ \t]*$", script, re.S | re.M)
    assert [target for target, _ in sinks] == ["tip", "lg"] and script.count("innerHTML") == 2
    assert sinks[0][1] == TIP_HTML and sinks[1][1] == "cfg.legend"
    tooltip, keys = _function(script, "showTip"), _function(script, "keyHtml")
    assert "tip.innerHTML" in tooltip and 'const kind = p.plain ? "plain Pareto" : "not plain Pareto";' in tooltip
    # cfg.legend: "" in part 1; in part 2 the legend made by the two calls of keyHtml, whose marks are constants
    assert re.findall(r"^\s*legend\b.*$", script, re.M) == ['    legend: "",', "    legend,"]
    legend = re.findall(r"^\s*const legend = (.*?);[ \t]*$", script, re.S | re.M)
    assert legend == [LEGEND_HTML] and script.count("keyHtml(") == 3  # the function and its two calls
    assert re.fullmatch(r"(\s*\w+: '[^'`$]*',)+\s*", keys.split("const mark = {", 1)[1].split("}[kind]", 1)[0])
    for name, place in (("showTip", tooltip), ("keyHtml", keys), ("legend", legend[0])):
        literals = re.findall(r"`([^`]*)`", place)
        expressions = [found for literal in literals for found in re.findall(r"\$\{([^}]*)\}", literal)]
        assert place.count("${") == len(expressions), name  # every ${ of the place is read
        unescaped = {expression for expression in expressions if not _escaped(expression)}
        assert unescaped == set(OWN_VALUES[name]), (name, unescaped)
    assert re.search(r'getElementById\("tip-limit"\)\.textContent = !Array\.isArray\(p\.at_limit\) \? DASH', tooltip)
    escape = script.split("function escHtml", 1)[1].split("\n}\n", 1)[0]
    for mark, entity in (("&", "&amp;"), ("<", "&lt;"), (">", "&gt;"), ('"', "&quot;"), ("'", "&#39;")):
        assert f'/{mark}/g, "{entity}"' in escape
    assert "DASH = String.fromCharCode(0x2014)" in script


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
    record["base_case_id"] = record["search_id"] = hostile  # the reader page of the second review, its finding 4
    report = REPORT_MD.replace("Made-up screening", hostile + " Made-up")
    level = level_record(level=hostile)
    level["evidence"]["L3"]["stop_rule"] = hostile
    _, page = built(tmp_path, capsys, front=record, a3=a3_record(text=hostile), report=report, level=level)
    assert len(re.findall(r"</script", page, re.I)) == 2
    assert len(re.findall(r"<script", page, re.I)) == 2
    data = data_of(page)
    assert data["points"][0]["at_limit"] == [hostile, "</SCRIPT>"]
    assert "<!--" not in DATA_BLOCK.search(page).group(1)
    shown = "&lt;/script&gt;&lt;script&gt;made_up()&lt;/script&gt;&lt;!--"
    # report.md (3.6), A3's text, level.json (3.3: the level and the stop rule), the tables of parts 1 and 2,
    # and the header: the level, the base case and the title of the search (its code shows 12 characters)
    assert page.count(shown) == 9


def test_the_page_holds_no_address_of_the_network(tmp_path, capsys):
    address = "https://made-up.invalid/x"
    record = front_record()
    record["points"][1]["at_limit"] = [address, "HTTP://made-up.invalid"]
    report = REPORT_MD.replace("Made-up screening", f"See {address} and [made-up](http://made-up.invalid/y). Made-up")
    level = level_record()
    level["evidence"]["L3"]["stop_rule"] = address
    _, page = built(tmp_path, capsys, front=record, a3=a3_record(text=address), report=report, level=level)
    assert re.search(r"https?:", page, re.I) is None
    assert "://" not in page
    assert re.search(r"https?:", build.TEMPLATE.read_text(encoding="utf-8"), re.I) is None
    assert data_of(page)["points"][1]["at_limit"] == [address, "HTTP://made-up.invalid"]
    assert "See https&#58;//made-up.invalid/x and made-up." in page  # the words stay; the link shows its label
    assert page.count("https&#58;//made-up.invalid/x") == 5  # report.md, A3, level.json, the tables of parts 1, 2
    assert "made-up.invalid/y" not in page
    assert "href=\"http" not in page


def test_the_page_loads_nothing(tmp_path, capsys):
    """236.3 item 18 (a): no attribute ``src``, ``srcset`` or ``poster``; no element ``link``,
    ``img``, ``iframe``, ``object`` or ``embed``; no ``url(`` and no ``@import``; and a script that
    fetches nothing. Texts of the run that hold such markup stay text."""
    hostile = '<img src="made_up.png"><link rel="stylesheet" href="made_up.css"><iframe src="made_up"></iframe>'
    record = front_record()
    record["points"][0]["at_limit"] = [hostile]
    report = REPORT_MD.replace("Made-up screening", hostile + " Made-up")
    level = level_record()
    level["evidence"]["L3"]["stop_rule"] = hostile
    _, page = built(tmp_path, capsys, front=record, a3=a3_record(text=hostile), report=report, level=level)
    _, plain_page = built(tmp_path / "plain", capsys)
    template = build.TEMPLATE.read_text(encoding="utf-8")
    for text in (page, plain_page, template):
        found = Tags(text)
        attributes = {name for _, attrs in found.tags for name, _ in attrs}
        assert not attributes & {"src", "srcset", "poster"}
        assert not {tag for tag, _ in found.tags} & {"link", "img", "iframe", "object", "embed"}
        assert all("url(" not in (value or "") for _, attrs in found.tags for name, value in attrs if name == "style")
        assert all("url(" not in style and "@import" not in style for style in found.styles)
        code = [body for attrs, body in found.scripts if attrs.get("type") != "application/json"]
        assert len(code) == 1
        for word in ("fetch", "XMLHttpRequest", "import(", "sendBeacon", "WebSocket", "EventSource"):
            assert word not in code[0]
    for text in (plain_page, template):
        assert "url(" not in text and "@import" not in text


# the page is black on every computer (the advising session's point 48, by Haochen's yes of about 02:46 UTC,
# Tuesday 8 December): the dark colours in the block :root, the light ones in one block behind it that only an
# attribute data-theme="light" on the tag html would take; nothing sets that attribute
DARK = {"--plane": "#0b0b0b", "--surface": "#191919", "--ink": "#efefef", "--ink2": "#9c9c9c", "--grid": "#303030",
        "--axis": "#474747", "--border": "rgba(255,255,255,.10)", "--accent": "#338ced", "--muted": "#8f8f8f",
        "--soft": "#6f6f6f", "--chip": "#242424"}  # fmt: skip
LIGHT = {"--plane": "#f9f9f9", "--surface": "#ffffff", "--ink": "#191919", "--ink2": "#666666", "--grid": "#e7e7e7",
         "--axis": "#c2c2c2", "--border": "rgba(11,11,11,.10)", "--accent": "#257de0", "--muted": "#858585",
         "--soft": "#9a9a9a", "--chip": "#f1f3f5"}  # fmt: skip
LIGHT_BLOCK = ':root[data-theme="light"]'


def colour_blocks(text: str) -> list[tuple[str, list[tuple[str, str]]]]:
    """The blocks of the style element that set ``color-scheme`` or a name of a colour (a custom
    property), in their order: each selector with every declaration of its block, in its order,
    so that a block is compared whole (238.2 item 6: a name set twice, or one more declaration,
    makes the block differ). Comments are taken out first."""
    style = re.sub(r"/\*.*?\*/", "", "".join(Tags(text).styles), flags=re.S)
    blocks = []
    for selector, body in re.findall(r"([^{}]*)\{([^{}]*)\}", style):
        declarations = [tuple(part.strip() for part in item.split(":", 1)) for item in body.split(";") if item.strip()]
        if any(name.startswith("--") or name == "color-scheme" for name, *_ in declarations):
            blocks.append((" ".join(selector.split()), declarations))
    return blocks


def test_the_page_is_black_on_every_computer(tmp_path, capsys):
    """Point 48 (e), as 238.2 item 6 makes it exact, on the text of the package's template and on a
    built page: the block ``:root`` holds exactly ``color-scheme:dark`` and the eleven dark values,
    each once, and the block ``:root[data-theme="light"]`` behind it exactly ``color-scheme:light``
    and the eleven light values; each block is compared whole. No other place sets ``color-scheme``
    or a name of a colour, and no ``prefers-color-scheme`` stands. A built page holds ``data-theme``
    once, in that selector, and its tag ``html`` has no such attribute."""
    _, page = built(tmp_path, capsys)
    template = build.TEMPLATE.read_text(encoding="utf-8")
    for text in (template, page):
        assert colour_blocks(text) == [(":root", [("color-scheme", "dark"), *DARK.items()]),
                                       (LIGHT_BLOCK, [("color-scheme", "light"), *LIGHT.items()])]  # fmt: skip
        assert all(text.count(f"{name}:") == 2 for name in ("color-scheme", *DARK))
        assert "prefers-color-scheme" not in text
    assert page.count("data-theme") == 1 and page.count(LIGHT_BLOCK + "{") == 1
    assert Tags(page).tags[0] == ("html", [("lang", "en")])


def test_an_entity_of_report_md_is_read_once(tmp_path, capsys):
    _, page = built(tmp_path, capsys)
    assert "Made-up screening text with a cell a &lt; b &amp; c." in page
    assert "&amp;lt;" not in page


def test_inputs_are_read_and_the_page_is_written_as_utf8(tmp_path, capsys):
    """236.3 item 18 (e): every input is read as UTF-8 by name, whatever the machine's code page,
    and the page is written as UTF-8."""
    word = "made-up " + chr(0xE9) + chr(0x2211) + chr(0x4E2D)
    run = make_run(tmp_path, report=REPORT_MD.replace("Made-up screening text", word))
    a3_path = run / SEARCH_REL / "a3_tradeoff.json"
    a3_path.write_bytes(json.dumps(a3_record(text=word), ensure_ascii=False).encode("utf-8"))
    level = level_record()
    level["evidence"]["L3"]["stop_rule"] = word
    (run / "level.json").write_bytes(json.dumps(level, ensure_ascii=False).encode("utf-8"))
    code, _, _ = call(capsys, "--run", str(run))
    assert code == 0
    page = page_path(run).read_bytes().decode("utf-8")
    assert page.count(word) == 3  # report.md (3.6), A3's text, level.json (3.3)


def test_a_lone_surrogate_in_a_json_text_gives_a_page(tmp_path, capsys):
    """The coordinator's M1 (a): JSON may escape a lone surrogate, which UTF-8 cannot write; the
    page holds U+FFFD in its place."""
    lone = "made-up " + chr(0xD800) + " text"
    record = front_record()
    record["points"][0]["at_limit"] = [lone]
    record["selection"]["status"] = lone
    level = level_record()
    level["evidence"]["L3"]["stop_rule"] = lone
    _, page = built(tmp_path, capsys, a3=a3_record(text=lone), front=record, level=level)
    assert page_path(tmp_path / "runs" / NAME).read_bytes().decode("utf-8") == page
    assert page.count("made-up " + chr(0xFFFD) + " text") == 5  # A3, the status, level.json, parts 1 and 2
    assert data_of(page)["points"][0]["at_limit"] == [lone]


def test_the_header_names_the_run_folder_the_level_and_the_two_ids(tmp_path, capsys):
    _, page = built(tmp_path, capsys)
    head = page.split("</header>")[0]
    assert (
        f'<p class="sub">Run folder <code>{NAME}</code> &middot; level <code>L4</code> &middot; base case '
        f'<code>{BASE_ID}</code> &middot; search <code title="{SEARCH_ID}">{SEARCH_ID[:12]}&hellip;</code></p>'
    ) in head
    assert RUN_ID not in head


@pytest.mark.parametrize("value", [MISSING, None, 7, "", "  ", ["made-up"]])
def test_the_header_shows_a_dash_for_a_value_that_is_no_text(tmp_path, capsys, value):
    level, record = level_record(), front_record()
    for holder, key in ((level, "level"), (record, "base_case_id"), (record, "search_id")):
        if value is MISSING:
            del holder[key]
        else:
            holder[key] = value
    _, page = built(tmp_path, capsys, level=level, front=record)
    head = page.split("</header>")[0]
    dashes = f"level {DASH} &middot; base case {DASH} &middot; search {DASH}</p>"
    assert f"Run folder <code>{NAME}</code> &middot; {dashes}" in head


def test_the_footer_gives_twelve_hex_digits_of_each_input(tmp_path, capsys):
    run, page = built(tmp_path, capsys)
    footer = page.split("<footer>")[1].split("</footer>")[0]
    names = ("pareto_front.json", "a3_tradeoff.json", "paper_summary.json", "report.md")
    for path in (run / "level.json", *(run / SEARCH_REL / name for name in names)):
        assert f"{path.name} {hashlib.sha256(path.read_bytes()).hexdigest()[:12]}" in footer


def test_a_json_file_nested_too_deep_is_a_file_that_cannot_be_read(tmp_path, capsys):
    """The coordinator's point 24 (e): a file whose reading as JSON raises RecursionError cannot be
    read as JSON; it is never an error of the builder. A value that the reading took but that is
    nested deeper than the interpreter's stack shows as a dash."""
    run = make_run(tmp_path)
    search = run / SEARCH_REL
    deep = '{"a": ' * 100000 + "1" + "}" * 100000  # an object, were it read
    (search / "a3_tradeoff.json").write_text(deep, encoding="utf-8")
    notes = "[" * 600 + '"made-up"' + "]" * 600
    (search / "paper_summary.json").write_text('{"front": {"notes": [' + notes + "]}}", encoding="utf-8")
    code, _, _ = call(capsys, "--run", str(run))
    assert code == 0
    page = page_path(run).read_text(encoding="utf-8")
    assert "<code>a3_tradeoff.json</code> in the search folder could not be read as a JSON object." in page
    assert f"<tr><td><code>front.notes[0]</code></td><td>{DASH}</td></tr>" in page
    (run / "level.json").write_text(deep, encoding="utf-8")
    code, lines, _ = call(capsys, "--run", str(run))
    assert (code, lines) == (3, [{"code": "no_page", "unreadable": "level.json"}])


def test_a_json_file_with_a_whole_number_of_thousands_of_digits_is_a_file_that_cannot_be_read(tmp_path, capsys):
    """237.2 item 17 (b): a whole number of thousands of digits makes the reading of JSON raise a
    plain ValueError (the interpreter's limit on the digits of an int); the file counts as one that
    cannot be read as JSON, never as an error of the builder. The number has one digit more than the
    limit that the interpreter has (the reader page of the second review, its finding 3); where it
    has none (0, or a Python without the limit), the test is skipped."""
    limit = sys.get_int_max_str_digits() if hasattr(sys, "get_int_max_str_digits") else 0
    if limit == 0:
        pytest.skip("this Python sets no limit on the digits of an int")
    text = '{"made_up": ' + "7" * (limit + 1) + "}"
    with pytest.raises(ValueError) as raised:
        json.loads(text)
    assert not isinstance(raised.value, json.JSONDecodeError)
    run = make_run(tmp_path)
    (run / SEARCH_REL / "a3_tradeoff.json").write_text(text, encoding="utf-8")
    code, _, _ = call(capsys, "--run", str(run))
    assert code == 0
    page = page_path(run).read_text(encoding="utf-8")
    assert "<code>a3_tradeoff.json</code> in the search folder could not be read as a JSON object." in page
    (run / SEARCH_REL / "pareto_front.json").write_text(text, encoding="utf-8")
    code, lines, _ = call(capsys, "--run", str(run))
    assert (code, lines) == (3, [{"code": "no_page", "unreadable": "pareto_front.json"}])


def test_the_footer_lists_an_input_that_stands_and_cannot_be_read(tmp_path, capsys):
    run = make_run(tmp_path)
    summary = run / SEARCH_REL / "paper_summary.json"
    summary.write_text("{made-up", encoding="utf-8")
    code, _, _ = call(capsys, "--run", str(run))
    assert code == 0
    page = page_path(run).read_text(encoding="utf-8")
    assert "<code>paper_summary.json</code> in the search folder could not be read as a JSON object." in page
    footer = page.split("<footer>")[1]
    assert f"paper_summary.json {hashlib.sha256(summary.read_bytes()).hexdigest()[:12]}" in footer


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
    assert sorted(p.name for p in out.parent.iterdir()) == ["made_up_page.html"]


def test_where_no_relative_path_exists_each_name_is_text(tmp_path, capsys, monkeypatch):
    """236.3 item 11: where no relative path leads from the page to the search folder (another
    drive), each name shows as text, and no ``file:`` address and no path of the machine stands in
    the page."""

    def another_drive(*args: Any) -> str:
        raise ValueError("made-up: another drive")

    run = make_run(tmp_path)
    with monkeypatch.context() as patch:
        patch.setattr(build.os.path, "relpath", another_drive)
        code, _, _ = call(capsys, "--run", str(run))
    assert code == 0
    page = page_path(run).read_text(encoding="utf-8")
    assert re.findall(r'href="([^"]*)"', page) == ["#part1", "#part2", "#part3"]
    assert (
        '<p class="src">Files of the search folder: <code>report.md</code>, <code>hv_history.csv</code>, '
        "<code>plots/fronts.html</code>.</p>"
    ) in page
    assert "<p>Hypervolume history " + chr(0xB7) + " Verified-front plots</p>" in page  # the labels alone
    assert '<p class="src">In <code>report.md</code>:</p>' in page
    assert "file:" not in page.lower()
    for path in (tmp_path, run, run / SEARCH_REL):
        assert str(path) not in page and path.as_posix() not in page


@pytest.mark.parametrize(
    ("target", "link"),
    [("made_up.csv", True), ("sub/made_up.csv", True), ("./sub/made-up_2.csv", True), ("hv_history.csv", True),
     ("plots/fronts.html", True),
     ("../made_up.csv", False), ("sub/../made_up.csv", False), ("%2e%2e/made_up.csv", False),
     ("/made_up.csv", False), ("//made-up.invalid/x", False), ("\\made_up.csv", False),
     ("sub\\made_up.csv", False), ("C:/made_up.csv", False), ("c:made_up.csv", False),
     ("<C:/made_up.csv>", False), ("<made_up.csv>", False), ("mailto:made-up", False),
     ("javascript:made_up()", False), ("#made-up", False), ("made_up.csv#made-up", False),
     ("made%20up.csv", False), ("made_up.csv?x=1", False), ("made&amp;up.csv", False), ('made"up.csv', False),
     ("made'up.csv", False), ("made\\_up.csv", False), ("made_up" + chr(0xE9) + ".csv", False)],
)  # fmt: skip
def test_a_link_of_report_md_stays_a_link_only_where_its_target_is_relative(tmp_path, capsys, target, link):
    """237.2 item 15: a target is kept only where it holds letters, digits, ``_``, ``-``, ``.`` and
    ``/`` alone (ASCII), has no part ``..`` and does not begin with ``/``; here one target of each
    kind (a part ``..``, a ``%``, a leading slash, a backslash, a drive, angle brackets, a scheme,
    a ``#``, a query, an ampersand, a quote, an escape of markdown, a letter outside ASCII). A link
    that is not kept shows its label alone, with no href and no text of its target."""
    report = REPORT_MD.replace("Made-up screening text", f"See [made-up label]({target}) here. Made-up")
    _, page = built(tmp_path, capsys, report=report)
    paragraph = part_of(page, "<h3>3.6 Screening and initial-design diagnostics</h3>", "<h3>3.7")
    if link:
        assert f'See <a href="{NAME}/{SEARCH_REL}/{target}">made-up label</a> here.' in paragraph
    else:
        assert "See made-up label here." in paragraph
        assert "<a " not in paragraph
        assert target not in paragraph and html.escape(target, quote=False) not in paragraph


def test_a_link_that_is_not_kept_shows_its_label_alone(tmp_path, capsys):
    """237.2 item 12 (b), with item 15: in a section that the page copies (3.7, on the hypervolume
    and the plots), a link to an http address, one to a path with a drive and one with a
    ``javascript:`` target; for each the page holds the label, no href, and not the target's text.
    The labels and the targets differ from each other and from every other text of the page."""
    links = {"Alpha label": "http://bravo.invalid/charlie", "Delta label": "D:/echo/foxtrot.csv",
             "Golf label": "javascript:hotel()"}  # fmt: skip
    words = [*links, *links.values()]
    assert all(a == b or a not in b for a in words for b in words) and len(set(words)) == 6
    pieces = ("alpha", "bravo", "charlie", "delta", "echo", "foxtrot", "golf", "hotel", "javascript")
    _, other = built(tmp_path / "without", capsys)
    assert [piece for piece in pieces if piece in other.lower()] == []  # no other text of the page holds them
    line = " ".join(f"[{label}]({target})" for label, target in links.items())
    report = REPORT_MD.replace("## Made-up further section", f"{line}\n\n## Made-up further section")
    _, page = built(tmp_path, capsys, report=report)
    section = part_of(page, "<h3>3.7 Hypervolume and plots</h3>", "<h3>3.8")
    assert "<p>Alpha label Delta label Golf label</p>" in section
    assert [page.count(label) for label in links] == [1, 1, 1]
    hrefs = [value or "" for _, attrs in Tags(page).tags for name, value in attrs if name == "href"]
    for target in links.values():
        assert target not in page and html.escape(target) not in page
    for piece in ("bravo", "charlie", "echo", "foxtrot", "hotel", "javascript"):
        assert piece not in page.lower() and all(piece not in href.lower() for href in hrefs)


def test_a_link_whose_target_is_a_code_span_is_no_link(tmp_path, capsys):
    """The coordinator's point 19 (and M2): a link whose target holds a code span (here with a quote
    and the name of an attribute) is never a link; it shows its label alone, so that the page holds
    no such attribute and no href for that link. Every href is escaped with quotes."""
    span = '`x" onmouseover="made_up()`'
    report = REPORT_MD.replace("Made-up screening text", f"See [made-up]({span}) and [made-up two](made_up.csv).")
    _, page = built(tmp_path, capsys, report=report)
    found = Tags(page)
    assert all([name for name, _ in attrs] == ["href"] for tag, attrs in found.tags if tag == "a")
    assert "onmouseover" not in page
    assert f'See made-up and <a href="{NAME}/{SEARCH_REL}/made_up.csv">made-up two</a>.' in page
    for href in re.findall(r'href="([^"]*)"', page):
        assert href == html.escape(html.unescape(href), quote=True)


def test_a_cell_of_the_report_is_escaped_once(tmp_path, capsys):
    """The coordinator's point 23: a cell that ``chain_report._cell`` wrote (escaped already) shows
    each of ``&``, ``<`` and ``>`` escaped once in the page's source, none of them twice."""
    from sketch2sim.optim import chain_report

    cell = chain_report._cell("made_up a & b < c > d")
    table = f"| Made-up |\n| --- |\n| {cell} |"
    report = REPORT_MD.replace("Made-up screening text with a cell a &lt; b &amp; c.", table)
    _, page = built(tmp_path, capsys, report=report)
    section = part_of(page, "<h3>3.6 Screening and initial-design diagnostics</h3>", "<h3>3.7")
    assert "<td>made_up a &amp; b &lt; c &gt; d</td>" in section
    for twice in ("&amp;amp;", "&amp;lt;", "&amp;gt;"):
        assert twice not in page


def test_no_reference_but_the_three_of_the_cell_is_read(tmp_path, capsys):
    """237.2 item 16: outside code spans the inline markdown takes back only ``&lt;``, ``&gt;`` and
    ``&amp;``, once. A text ``Feed&notes`` (a name without a semicolon) stands with its ``&``
    escaped once and every letter kept, and a text that spells a link with numeric references
    alone builds no link."""
    spelled = "&#91;made-up spelled&#93;&#40;made_up_spelled.csv&#41;"
    report = REPORT_MD.replace("Made-up screening text with a cell a &lt; b &amp; c.", f"Feed&notes {spelled} here.")
    _, page = built(tmp_path, capsys, report=report)
    section = part_of(page, "<h3>3.6 Screening and initial-design diagnostics</h3>", "<h3>3.7")
    shown = "&amp;#91;made-up spelled&amp;#93;&amp;#40;made_up_spelled.csv&amp;#41;"
    assert f"<p>Feed&amp;notes {shown} here.</p>" in section
    assert "<a " not in section and "made_up_spelled.csv" not in " ".join(re.findall(r'href="([^"]*)"', page))


def test_the_two_marks_of_the_inline_markdown_in_a_report_text_raise_nothing(tmp_path, capsys):
    """The coordinator's point 12 (c): a report text that holds the characters of the codes 0 and 1,
    which the inline markdown uses as its marks, or their references, gives a page."""
    text = "made\x00up\x01 a\x000\x00b \x010\x01 c\\_d [made-up\x00 link](made_up\x01.csv) &#0;&#1;e"
    report = REPORT_MD.replace("Made-up screening text with a cell a &lt; b &amp; c.", text)
    report = report.replace("| made\\_up\\_metric | 0.25 |", "| made\x01\\_metric\x00 | 0.25 |")
    report += "## Made-up \x00 heading\n\nMade-up text.\n"
    _, page = built(tmp_path, capsys, report=report)
    assert "\x00" not in page and "\x01" not in page
    link = f'<a href="{NAME}/{SEARCH_REL}/made_up.csv">made-up link</a>'
    assert f"<p>madeup a0b 0 c_d {link} &amp;#0;&amp;#1;e</p>" in page  # 237.2 item 16: no numeric reference is read
    assert "<td>made_metric</td>" in page
    assert f"<li>Made-up {chr(0xFFFD)} heading</li>" in page


# -- the command: exit codes, the run folder untouched, a page whole or absent (235.3, item 4) -----


def test_exit_0_prints_one_line_and_leaves_the_run_folder_as_it_was(tmp_path, capsys):
    run = make_run(tmp_path)
    before = state(run)
    code, lines, err = call(capsys, "--run", str(run) + os.sep)
    assert (code, lines, err) == (0, [{"code": "written", "page": str(page_path(run).resolve())}], "")
    assert state(run) == (before[0], sorted([*before[1], f"{NAME}.results.html"]))


def test_an_older_page_is_replaced_whole(tmp_path, capsys):
    run = make_run(tmp_path)
    page_path(run).write_text("made-up older page\n", encoding="utf-8")
    code, _, _ = call(capsys, "--run", str(run))
    assert code == 0
    assert page_path(run).read_text(encoding="utf-8").startswith("<!doctype html>")
    assert leftovers(run.parent) == []


def test_the_temporary_file_has_a_fixed_name_and_a_left_one_is_written_over(tmp_path, capsys, monkeypatch):
    """236.3 item 7: the temporary file is the page's name with ``.tmp``; one that a stopped build
    left is replaced by the next build."""
    run = make_run(tmp_path)
    temporary = run.with_name(f"{NAME}.results.html.tmp")
    temporary.write_text("made-up leftover\n", encoding="utf-8")
    moved = []
    real = cli.os.replace

    def replace(source: Any, target: Any) -> None:
        moved.append((Path(source).name, Path(source).read_bytes()[:15]))
        real(source, target)

    monkeypatch.setattr(cli.os, "replace", replace)
    code, _, _ = call(capsys, "--run", str(run))
    assert code == 0
    assert moved == [(f"{NAME}.results.html.tmp", b"<!doctype html>")]
    assert sorted(p.name for p in run.parent.iterdir()) == [NAME, f"{NAME}.results.html"]


@pytest.mark.parametrize("argv", [[], ["--made-up-flag"], ["--run"], ["-h"], ["--help"]])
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
    before = state(run)
    code, lines, _ = call(capsys, "--run", str(run), "--out", str(run / where))
    assert (code, lines) == (2, [{"code": "usage", "rule": "the page may not lie inside the run folder"}])
    nothing_new(run, before)


def test_exit_2_where_the_page_folder_does_not_exist(tmp_path, capsys):
    run = make_run(tmp_path)
    before = state(run)
    code, lines, _ = call(capsys, "--run", str(run), "--out", str(tmp_path / "made_up_missing" / "page.html"))
    assert (code, lines) == (2, [{"code": "usage", "rule": "the page's folder does not exist"}])
    nothing_new(run, before)
    assert not (tmp_path / "made_up_missing").exists()


def test_exit_2_where_the_run_folder_has_no_name(tmp_path, capsys):
    """The coordinator's point 24 (b): a --run whose absolute path has no name (the root of a
    drive) gives exit 2, before any file is read."""
    code, lines, _ = call(capsys, "--run", tmp_path.anchor)
    assert (code, lines) == (2, [{"code": "usage", "rule": "the run folder has no name"}])


def test_a_run_of_dot_gives_the_page_beside_the_run_folder(tmp_path, capsys, monkeypatch):
    """The coordinator's point 7: the run folder is made absolute before its name and its parent
    are taken, so that ``--run .`` gives the page beside the run folder, never inside it."""
    run = make_run(tmp_path)
    before = snapshot(run)
    monkeypatch.chdir(run)
    code, lines, _ = call(capsys, "--run", ".")
    assert (code, lines) == (0, [{"code": "written", "page": str(page_path(run))}])
    assert snapshot(run) == before
    assert sorted(p.name for p in run.parent.iterdir()) == [NAME, f"{NAME}.results.html"]


@pytest.mark.skipif(sys.platform != "win32", reason="a junction is a folder link of Windows")
def test_a_run_folder_that_is_a_junction_keeps_its_page_beside_it(tmp_path, capsys):
    """The coordinator's points 6 (b) and 24 (b): a run folder that is a junction keeps its page
    beside it under its own name, its header names it, its links go through it, and the search
    folder inside it passes the check, both sides resolved the same way."""
    import _winapi

    real = make_run(tmp_path / "real")
    (tmp_path / "runs").mkdir()
    link = tmp_path / "runs" / "Case9_B7"
    try:
        _winapi.CreateJunction(str(real), str(link))
    except OSError:
        pytest.skip("no junction can be made here")
    code, lines, _ = call(capsys, "--run", str(link))
    assert (code, lines) == (0, [{"code": "written", "page": str(tmp_path / "runs" / "Case9_B7.results.html")}])
    page = (tmp_path / "runs" / "Case9_B7.results.html").read_text(encoding="utf-8")
    assert "Run folder <code>Case9_B7</code>" in page
    assert f'href="Case9_B7/{SEARCH_REL}/report.md"' in page
    assert sorted(p.name for p in real.parent.iterdir()) == [NAME]


def _no_level(run: Path) -> None:
    (run / "level.json").unlink()


def _level(record: Any) -> Any:
    return lambda run: write_json(run / "level.json", record)


def _search_key(value: Any) -> Any:
    record = level_record()
    record["evidence"]["L3"]["search"] = value
    return _level(record)


def _front(record: Any) -> Any:
    return lambda run: write_json(run / SEARCH_REL / "pareto_front.json", record)


KEY = "level.json: evidence.L3.search"


@pytest.mark.parametrize(
    ("change", "line"),
    [
        (_no_level, {"missing": "level.json"}),
        (lambda run: (run / "level.json").write_text("{made-up", encoding="utf-8"), {"unreadable": "level.json"}),
        (lambda run: (run / "level.json").write_bytes(b'{"made-up": "\xff"}'), {"unreadable": "level.json"}),
        (_level([1, 2]), {"unreadable": "level.json"}),
        (_level(level_record(search=MISSING)), {"missing": KEY}),
        (_search_key(None), {"missing": KEY}),
        (_search_key(7), {"unreadable": KEY}),
        (_search_key(""), {"unreadable": KEY}),
        (_search_key("/made_up/search"), {"unreadable": KEY}),
        (_search_key("\\made_up\\search"), {"unreadable": KEY}),
        (_search_key("//made-up/search"), {"unreadable": KEY}),
        (_search_key("C:/made_up/search"), {"unreadable": KEY}),
        (_search_key("c:made_up"), {"unreadable": KEY}),
        (_search_key("search/../search"), {"unreadable": KEY}),
        (_search_key("../.."), {"unreadable": KEY}),
        (_search_key("search\\..\\search"), {"unreadable": KEY}),
        (_search_key("search/made" + chr(0) + "up"), {"unreadable": KEY}),
        (_search_key("   "), {"unreadable": KEY}),
        (_search_key("."), {"unreadable": KEY}),  # the run folder itself
        (_search_key("./"), {"unreadable": KEY}),
        (_search_key("search/made_up_missing"), {"missing": f"the search folder of {KEY}"}),
        (_search_key("level.json"), {"missing": f"the search folder of {KEY}"}),
        (_search_key("search"), {"missing": "pareto_front.json"}),
        (lambda run: (run / SEARCH_REL / "pareto_front.json").unlink(), {"missing": "pareto_front.json"}),
        (lambda run: (run / SEARCH_REL / "pareto_front.json").write_bytes(b"\xff\xfe"),
         {"unreadable": "pareto_front.json"}),
        (_front({**front_record(), "points": []}), {"missing": "pareto_front.json: points"}),
        (_front({"search_id": SEARCH_ID}), {"missing": "pareto_front.json: points"}),
        (_front({**front_record(), "points": None}), {"missing": "pareto_front.json: points"}),
        (_front({**front_record(), "points": {"made_up": 1}}), {"unreadable": "pareto_front.json: points"}),
        (_front({"points": ["made-up"]}), {"missing": "pareto_front.json: points"}),
        (_front({"points": [{**point(3, POINTS[11]), "eval_id": True}]}), {"missing": "pareto_front.json: points"}),
        (_front({"points": [point(3, (None, 1.0, 1.0, 1.0, 0.5))]}), {"missing": "pareto_front.json: points"}),
    ],
)  # fmt: skip
def test_exit_3_no_page_for_this_run(tmp_path, capsys, change, line):
    run = make_run(tmp_path)
    change(run)
    before = state(run)
    code, lines, err = call(capsys, "--run", str(run))
    assert (code, lines, err) == (3, [{"code": "no_page", **line}], "")
    nothing_new(run, before)


def test_exit_3_names_the_missing_run_folder_and_no_value(tmp_path, capsys):
    (tmp_path / "runs").mkdir()
    code, lines, _ = call(capsys, "--run", str(tmp_path / "runs" / NAME))
    assert (code, lines) == (3, [{"code": "no_page", "missing": "the run folder"}])
    run = make_run(tmp_path)
    write_json(run / "level.json", level_record(search=f"search/{RUN_ID}/made_up_{SEARCH_ID}"))
    code, lines, _ = call(capsys, "--run", str(run))
    assert code == 3 and SEARCH_ID not in json.dumps(lines) and RUN_ID not in json.dumps(lines)
    write_json(run / "level.json", level_record(search=f"/{RUN_ID}/made_up"))
    code, lines, _ = call(capsys, "--run", str(run))
    assert (code, lines) == (3, [{"code": "no_page", "unreadable": KEY}])


@pytest.mark.parametrize("error", [OSError, ValueError])
def test_exit_3_where_a_path_call_on_the_key_fails(tmp_path, capsys, monkeypatch, error):
    """The coordinator's point 6 (c): an error of a path call on the value of the key gives exit 3
    with the key's name."""
    run = make_run(tmp_path)
    write_json(run / "level.json", level_record(search="search/made_up_error"))
    before = state(run)
    real = Path.resolve

    def resolve(self: Path, *args: Any, **kwargs: Any) -> Path:
        if self.name == "made_up_error":
            raise error("made-up")
        return real(self, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(build.Path, "resolve", resolve)
        code, lines, err = call(capsys, "--run", str(run))
    assert (code, lines, err) == (3, [{"code": "no_page", "unreadable": KEY}], "")
    nothing_new(run, before)


def test_exit_5_an_error_of_the_builder(tmp_path, capsys, monkeypatch):
    def broken(*args: Any, **kwargs: Any) -> str:
        raise RuntimeError("made-up builder error")

    run = make_run(tmp_path)
    before = state(run)
    monkeypatch.setattr(build, "render", broken)
    code, lines, err = call(capsys, "--run", str(run))
    assert (code, lines) == (5, [{"code": "internal"}])
    assert "Traceback" in err and "made-up builder error" in err
    nothing_new(run, before)


def test_exit_5_where_the_template_file_is_missing(tmp_path, capsys, monkeypatch):
    run = make_run(tmp_path)
    before = state(run)
    monkeypatch.setattr(build, "TEMPLATE", tmp_path / "made_up_missing.html")
    code, lines, err = call(capsys, "--run", str(run))
    assert (code, lines) == (5, [{"code": "internal"}])
    assert "FileNotFoundError" in err
    nothing_new(run, before)


def test_exit_5_where_the_page_cannot_be_written(tmp_path, capsys, monkeypatch):
    def refused(*args: Any) -> None:
        raise PermissionError("made-up")

    run = make_run(tmp_path)
    before = state(run)
    monkeypatch.setattr(cli.os, "replace", refused)
    code, lines, err = call(capsys, "--run", str(run))
    assert (code, lines) == (5, [{"code": "write_failed"}])
    assert "Traceback" in err
    nothing_new(run, before)


def test_exit_5_where_a_folder_stands_at_the_page_place(tmp_path, capsys):
    """236.3 item 18 (b): the replace fails, the folder stays as it was, and no temporary file is
    left; an ``--out`` that names a folder ends the same way."""
    run = make_run(tmp_path)
    page_path(run).mkdir()
    (page_path(run) / "made_up.txt").write_text("made-up\n", encoding="utf-8")
    before = state(run)
    code, lines, err = call(capsys, "--run", str(run))
    assert (code, lines) == (5, [{"code": "write_failed"}])
    assert "Traceback" in err
    nothing_new(run, before)
    assert sorted(p.name for p in page_path(run).iterdir()) == ["made_up.txt"]
    (tmp_path / "elsewhere").mkdir()
    code, lines, _ = call(capsys, "--run", str(run), "--out", str(tmp_path / "elsewhere"))
    assert (code, lines) == (5, [{"code": "write_failed"}])
    assert sorted(p.name for p in tmp_path.iterdir()) == ["elsewhere", "runs"]
    nothing_new(run, before)


def test_exit_5_from_an_error_outside_the_builder(tmp_path, capsys, monkeypatch):
    """The coordinator's M1 (b): an error of the command itself, here a folder that cannot be
    asked, ends with exit 5 and the code word, never with another exit code."""

    def refused(self: Any) -> bool:
        raise PermissionError("made-up")

    run = make_run(tmp_path)
    before = state(run)
    with monkeypatch.context() as patch:
        patch.setattr(cli.Path, "is_dir", refused)
        code, lines, err = call(capsys, "--run", str(run))
    assert (code, lines) == (5, [{"code": "internal"}])
    assert "Traceback" in err and "PermissionError" in err
    nothing_new(run, before)


def test_exit_130_a_ctrl_c_in_the_builder_leaves_nothing_written(tmp_path, capsys, monkeypatch):
    def stopped(*args: Any, **kwargs: Any) -> str:
        raise KeyboardInterrupt

    run = make_run(tmp_path)
    before = state(run)
    monkeypatch.setattr(build, "render", stopped)
    code, lines, _ = call(capsys, "--run", str(run))
    assert (code, lines) == (130, [])
    nothing_new(run, before)


@pytest.mark.parametrize("older", [False, True])
@pytest.mark.parametrize("at", ["fsync", "replace"])
def test_exit_130_a_ctrl_c_after_the_temporary_file_is_written(tmp_path, capsys, monkeypatch, at, older):
    """236.3 item 18 (b): a Ctrl+C after the temporary file is written leaves no temporary file and
    no page, and an older page whole."""
    run = make_run(tmp_path)
    if older:
        page_path(run).write_text("made-up older page\n", encoding="utf-8")
    before = state(run)
    temporary = run.with_name(f"{NAME}.results.html.tmp")
    sizes = []

    def stopped(*args: Any) -> None:
        sizes.append(temporary.stat().st_size)
        raise KeyboardInterrupt

    monkeypatch.setattr(cli.os, at, stopped)
    code, lines, _ = call(capsys, "--run", str(run))
    assert (code, lines) == (130, [])
    assert len(sizes) == 1 and sizes[0] > 0
    nothing_new(run, before)
    if older:
        assert page_path(run).read_text(encoding="utf-8") == "made-up older page\n"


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


@pytest.mark.parametrize(("folder", "code"), [(NAME, 0), ("made_up_missing", 3)])
def test_a_standard_output_that_cannot_be_written_keeps_the_exit_code(tmp_path, folder, code):
    """The coordinator's S4 (b): where the reader of standard output is gone, the command's last
    line goes to the null device, and the interpreter's last flush cannot turn the exit code
    into 120."""
    run = make_run(tmp_path)
    env = {**os.environ, "PYTHONPATH": str(ROOT)}
    argv = [sys.executable, "-m", "sketch2sim.optim.results_page", "--run", os.path.join("runs", folder)]
    with open(tmp_path / "made_up_err.txt", "wb") as err:
        child = subprocess.Popen(argv, cwd=tmp_path, env=env, stdout=subprocess.PIPE, stderr=err)
        child.stdout.close()  # the reader is gone before the command prints its line
        assert child.wait(timeout=300) == code
    assert (tmp_path / "made_up_err.txt").read_bytes() == b""
    assert page_path(run).is_file() is (code == 0)


# -- the package imports the standard library alone (235.3, item 4 (e)), and holds no token ---------


def test_the_package_imports_the_standard_library_and_its_own_modules_alone():
    """236.3 item 19 as the coordinator's item 5 corrects it: an import of the package's own
    modules is allowed (a relative import, or an absolute import of the package or of a module
    of it); every other import is a module of ``sys.stdlib_module_names``."""
    own = {path.stem for path in PACKAGE.glob("*.py")}
    package = "sketch2sim.optim.results_page"

    def allowed(module: str) -> bool:
        ours = module == package or (module.startswith(package + ".") and module[len(package) + 1 :] in own)
        return ours or module.split(".")[0] in sys.stdlib_module_names

    for path in sorted(PACKAGE.glob("*.py")):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Import):
                assert all(allowed(a.name) for a in node.names), path.name
            elif isinstance(node, ast.ImportFrom) and node.level:
                assert node.level == 1, path.name
                names = [a.name for a in node.names] if node.module is None else [node.module]
                assert all(name in own for name in names), path.name
            elif isinstance(node, ast.ImportFrom) and node.module == package:
                assert all(a.name in own for a in node.names), path.name
            elif isinstance(node, ast.ImportFrom):
                assert allowed(node.module or ""), (path.name, node.module)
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


def test_no_file_of_the_package_holds_a_token_of_the_audit(monkeypatch):
    """236.3 item 16 (c): every file of the package, line by line with its comments and docstrings,
    against the committed token list of ``tools/paper/audit_no_cs4.py``, with that audit's own
    matcher loaded as ``tests/optim/r_s1_helpers.py`` loads it. A hit names the file and the line,
    never the token."""
    from tests.optim import r_s1_helpers

    matcher = r_s1_helpers.p_s1_matcher(monkeypatch)
    files = sorted(path for path in PACKAGE.iterdir() if path.is_file())
    assert [path.name for path in files] == ["__init__.py", "__main__.py", "build.py", "markdown_html.py",
                                             "template.html"]  # fmt: skip
    hits = []
    for path in files:
        for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if matcher.find(line):
                hits.append(f"{path.name}:{n}")
    assert hits == []


def test_the_run_script_names_the_page_with_the_ending_of_the_package():
    """The reader ``script`` (its finding 8): the step of the run script names the page with the
    package's ending, in the line of the taken names and in the step's ``$pageRel``. A failure
    names the count alone."""
    needle = "$runRel + '" + build.PAGE_SUFFIX + "'"
    count = (ROOT / "case_studies" / "run_case_study.ps1").read_bytes().decode("ascii").count(needle)
    assert count == 2, count


# -- the pins against the code (235.3, item 9 (c); 236.3, item 17) -------------------------------


def test_each_copied_constant_equals_its_original():
    from sketch2sim.optim import chain_report, paper_log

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
    from sketch2sim.optim import chain_report

    assert build.safe_script_data(value) == chain_report._safe_script_data(value)


def test_the_coverage_line_is_the_line_of_chain_report(tmp_path, capsys):
    """The coordinator's S7 (a): part 1's coverage line is the words of ``chain_report._plots``."""
    from sketch2sim.optim import chain_report

    odd = dict(POINTS)
    odd[16] = (4.0, 7.0, 8.0, float("nan"), 1.5)
    odd[17] = (6.0, 5.0, 3.0, None, 0.5)
    record = front_record(odd)
    plots, _ = chain_report._plots(record["points"])
    line = re.search(r"<p>\d+ of \d+ verified subjects have [^<]*</p>", plots)
    assert line is not None
    _, page = built(tmp_path, capsys, front=record)
    assert line.group(0) == "<p>5 of 7 verified subjects have all five finite, physically valid readings for " \
                            "parallel coordinates.</p>"  # fmt: skip
    assert line.group(0) in page


def test_the_cited_values_are_written_as_a3_tradeoff_writes_them():
    """The coordinator's S7 (a): a trade-off and its cited values in the form of
    ``a3_tradeoff.render_markdown`` (6 significant digits where no two values read the same)."""
    from sketch2sim.optim.agents import a3_tradeoff

    record = a3_record(cites=[0.5, 1234.5678, 3, 2.0e-7, 0.123456789])
    record["answer"]["relations"] = []  # render_markdown then writes no relation, so each "- " line is a trade-off
    expected = [line for line in a3_tradeoff.render_markdown(record).splitlines() if line.startswith("- ")]
    item = build.tradeoff_item(record["answer"]["tradeoffs"][0])
    text = html.unescape(re.sub(r"<[^>]+>", "", item.replace('<span class="cites">', " ")))
    assert ["- " + text] == expected


def _made_up_sets() -> list[list[dict[str, Any]]]:
    """Made-up sets of points for 236.3 item 17 (c) and (d): two equal points; a point equal in two
    objectives and worse in one; readings that are null, not a number, infinite, a boolean and a
    text; a point without ``metrics_verified``; whole numbers; and a point that is not plain but
    ties a plain point in both objectives of a pair."""
    nan, inf = float("nan"), float("inf")
    fixed: list[list[tuple[int, tuple[Any, ...]]]] = [
        list(POINTS.items()),
        [(1, (1, 1, 1)), (2, (1, 1, 1)), (3, (2, 2, 2)), (4, (1, 2, 1))],
        [(1, (1, 2, 3)), (2, (None, 0, 0)), (3, (nan, 0, 0)), (4, (inf, 0, 0)), (5, (True, 0, 0)),
         (6, ("made-up", 0, 0)), (7, (2, 1, 3)), (8, (0, -inf, 0))],
        [(7, (5.5, 6.5, 7.5))],
        [(i, (3, 3, 3)) for i in range(1, 5)],
        [(1, (1, 1, 1)), (2, (1, 1, 2)), (3, (2, 0.5, 3))],
    ]  # fmt: skip
    rng = random.Random(4242)
    for _ in range(6):
        items = [(i, tuple(rng.choice((0, 1, 2, 3, 0.5, None)) for _ in range(3))) for i in range(1, 15)]
        fixed.append([*items, (15, (2, 2, 2))])
    sets = [[{"eval_id": i, "metrics_verified": dict(zip(build.OBJECTIVES, values))} for i, values in items]
            for items in fixed]  # fmt: skip
    sets[2].append({"eval_id": 9})  # no metrics_verified
    return sets


@pytest.mark.parametrize("raw", _made_up_sets())
def test_the_plain_set_is_the_set_of_paper_log_front_counts(raw):
    """236.3 item 17 (c): ``paper_log.front_counts`` gives a count and no set. The builder's plain
    set has that count, and a point is in it exactly where a second copy of the point raises
    ``strict_front_points`` by one."""
    from sketch2sim.optim import paper_log

    def strict(points: list[dict[str, Any]]) -> int:
        return paper_log.front_counts(points, [], {}, {}, "made_up_base")["strict_front_points"]

    points, entries = build.front_points(raw)
    assert entries == len(raw)
    plain = {p["id"] for p in points if p["plain"]}
    assert sorted(plain) == sorted(build.plain_front(points))
    assert len(plain) == strict(raw)
    for p in raw:
        assert (p["eval_id"] in plain) is (strict([*raw, dict(p)]) == strict(raw) + 1), p["eval_id"]


def _pair_rule(plain: list[dict[str, Any]], kx: str, ky: str) -> set[int]:
    """236.3 item 17 (d) as the coordinator's item 1 corrects it: a point of the plain set is on
    the front of a pair where no other point of the plain set is at least as good in both
    objectives and better in one; equal points both stay."""
    out = set()
    for p in plain:
        a, b = p["v"][kx], p["v"][ky]
        beaten = any(q is not p and q["v"][kx] <= a and q["v"][ky] <= b and (q["v"][kx] < a or q["v"][ky] < b)
                     for q in plain)  # fmt: skip
        if not beaten:
            out.add(p["id"])
    return out


@pytest.mark.parametrize("raw", _made_up_sets())
def test_each_pair_front_is_the_rule_among_the_points_of_the_plain_set(raw):
    """236.3 item 17 (d), corrected: the pair fronts are taken among the points of the plain set,
    as the template does and as the lead sentence of part 2 says; each id once, ordered along
    the first objective of the pair."""
    points, _ = build.front_points(raw)
    plain = [p for p in points if p["plain"]]
    for kx, ky in build.PAIRS:
        front = build.pair_front(plain, kx, ky)
        assert len(front) == len(set(front))
        assert set(front) == _pair_rule(plain, kx, ky)
        along = [next(p["v"][kx] for p in plain if p["id"] == i) for i in front]
        assert along == sorted(along)


def test_a_design_that_is_not_plain_is_on_no_pair_front(tmp_path, capsys):
    """Design 2 ties design 1 in CapEx and OpEx and is worse in CO2e: it is not plain, so it is on
    no pair front, and part 2 does not draw it (as the template)."""
    three = {1: (1.0, 1.0, 1.0, 5.0, 0.5), 2: (1.0, 1.0, 2.0, 5.0, 0.5), 3: (2.0, 0.5, 3.0, 5.0, 0.5)}
    _, page = built(tmp_path, capsys, front=front_record(three, extreme_ids=None))
    data = data_of(page)
    assert sorted(p["id"] for p in data["points"] if p["plain"]) == [1, 3]
    assert [pair["front"] for pair in data["pairs"]] == [[1, 3], [1], [3, 1]]
    assert "Plain Pareto (2)</span>" in page and "Not plain Pareto, kept by the &epsilon; rule (1)</span>" in page
