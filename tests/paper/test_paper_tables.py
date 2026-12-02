"""Stand-in tests of the paper tables (tools/paper/paper_tables.py; task 6).

Made-up run folders (the chain's from ``test_values_by_origin``, the launcher's from
``standin_run``) and made-up campaign pages in a temporary folder; every name and number is
invented. No HYSYS, no model call.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

from tools.paper import paper_tables as pt
from tools.paper import render_parts

from . import standin_run as s
from .test_values_by_origin import make_run as make_chain_run

REHEARSALS = """# Rehearsals of a made-up stream

| Date (UTC) | Case | Machine | Commit | Kind | Book | Label | Stage reached | Level | Failure | Change and owner | Run folder |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2026-12-02 10:00 | Case Q (`caseq`), clean | C | abc1234 | chain | closed | development run | `fork` exit 0 | L0 | - | - | runs\\c_q_1 |
| 2026-12-02 12:00 | Case Q (`caseq`), clean | C | abc1235 | chain | closed | development run | `dry_run` | L2 (accepted) | - | - | runs\\c_q_2 |
| 2026-12-02 14:00 | Case R | C | abc1236 | chain | closed | development run | `checks` | none | refused | - | runs\\c_r_1 |

## Requests

| Request | Level |
|---|---|
"""
NOTE = """# A made-up progress note

## Done

| Step | What | Level |
|---|---|---|
| T1 | not a run | L4 |

## Rehearsals

| Run | Case | Level |
|---|---|---|
| s1 | Case Q | L4 |
| s2 | Case Q | L3 |
"""
ATTEMPTS = """# Attempts on machine B

| date | case | attempt | commit | answer-sheet version | level | evidence | stage | error class | code file | line |
|---|---|---|---|---|---|---|---|---|---|---|
| 2026-12-05 | test made-up | 1 | abc | 1 | L1 | x | d0 | NamedStop | a.py | 3 |
"""


def _calls(folder: Path, agents) -> None:
    (folder / "agents").mkdir(parents=True, exist_ok=True)
    lines = [
        {"call_id": f"{a}-1", "agent": a, "try": 1, "outcome": "accepted", "live": True, "duration_s": 2.0,
         "usage": {"total_tokens": 100}}
        for a in agents
    ]
    (folder / "agents" / "llm_calls.jsonl").write_text("".join(json.dumps(x) + "\n" for x in lines), encoding="utf-8")


def _audit(folder: Path, hits: int) -> None:
    (folder / "audit").mkdir(parents=True, exist_ok=True)
    data = {
        "format": "s2s-no-cs4-audit-1", "code_commit": "abc", "hits": hits,
        "import_hits": [{}] * min(hits, 1), "string_hits": [{}] * max(hits - 1, 0), "comment_mentions": [{}, {}],
        "listed": [{}], "allowed": [{"place": "hash only"}, {"place": "the audit's own name"}, {"place": "the audit's own name"}],
        "token_list_sha256": "f" * 64, "registry_mentions": [{}] * 3, "fork_text_mentions": [{}] * 4,
    }
    (folder / "audit" / "no_cs4_audit.json").write_text(json.dumps(data), encoding="utf-8")


def _rows(path: Path) -> list[dict]:
    return list(csv.DictReader(open(path, encoding="utf-8")))


def test_every_table_from_made_up_runs_and_pages(tmp_path, capsys):
    chain = make_chain_run(tmp_path / "chains")
    (chain / "run_case_command.json").write_text(json.dumps({"case": "caseq", "argv": []}), encoding="utf-8")
    _audit(chain, 0)
    _calls(chain, ["basis", "builder", "reader", "reviewer"])
    (chain / "search").mkdir()
    s.write_run(chain / "search", "20261204T010000Z-aaaaaa", agents=True, record_check={"passed": True})
    search = s.write_run(tmp_path / "searches", "cs_search_1", agents=True)
    _audit(search, 2)
    pages = tmp_path / "pages"
    pages.mkdir()
    for name, text in (("REHEARSALS.md", REHEARSALS), ("X-S9.md", NOTE), ("ATTEMPTS_B.md", ATTEMPTS)):
        (pages / name).write_text(text, encoding="utf-8")
    out = tmp_path / "tables"
    code = pt.main([
        "--out", str(out), "--chain-run", str(chain), "--search-run", str(search), "--parts-ref", "none",
        *(a for name in ("REHEARSALS.md", "X-S9.md", "ATTEMPTS_B.md") for a in ("--campaign", str(pages / name))),
    ])
    assert code == 0, capsys.readouterr()
    origins = _rows(out / "values_by_origin.csv")
    assert len(origins) == 1 and origins[0]["case"] == "caseq" and origins[0]["checks"] == "pass"
    assert origins[0]["answer"] == "2" and origins[0]["llm"] == "1" and origins[0]["user_added"] == "0"
    assert origins[0]["cold seeds"] == "0" and origins[0]["section feed from the published solution"] == "-"
    audits = {r["run_folder"]: r for r in _rows(out / "audit_counts.csv")}
    assert audits[chain.name]["no_cs4"] == "0 hits" and audits[search.name]["no_cs4"] == "HITS"
    assert audits[search.name]["hits"] == "2" and audits[search.name]["allowed_own_name"] == "2"
    assert audits[search.name]["registry_mentions"] == "3" and audits[search.name]["fork_text_mentions"] == "4"
    agents = _rows(out / "agent_calls.csv")
    chain_side = {r["agent"] for r in agents if r["run_folder"] == chain.name and r["side"] == "chain"}
    assert chain_side == {"basis", "builder", "reader", "reviewer"}
    assert any(r["run_folder"] == chain.name and r["side"] == "search" and r["search_run"] == "20261204T010000Z-aaaaaa" for r in agents)
    assert all(r["side"] == "search" for r in agents if r["run_folder"] == search.name)
    campaign = {(r["source"], r["case"]): r for r in _rows(out / "campaign.csv")}
    assert campaign[("REHEARSALS.md", "Case Q")]["started"] == "2" and campaign[("REHEARSALS.md", "Case Q")]["reached L2"] == "1"
    assert campaign[("REHEARSALS.md", "Case R")]["no level"] == "1"
    assert campaign[("X-S9.md", "Case Q")]["started"] == "2"  # the table under "Done" is no run
    assert campaign[("X-S9.md", "Case Q")]["reached L3"] == "2" and campaign[("X-S9.md", "Case Q")]["reached L4"] == "1"
    assert campaign[("ATTEMPTS_B.md", "test made-up")]["started"] == "1"
    assert campaign[("all", "all")]["started"] == "6"
    manifest = json.loads((out / "paper_tables_manifest.json").read_text(encoding="utf-8"))
    assert manifest["format"] == "s2s-paper-tables-1" and manifest["problems"] == []
    assert {o["file"] for o in manifest["outputs"]} == {
        "values_by_origin.md", "values_by_origin.csv", "audit_counts.md", "audit_counts.csv",
        "agent_calls.md", "agent_calls.csv", "campaign.md", "campaign.csv",
    }


def test_a_failing_check_and_a_folder_without_audit_are_reported(tmp_path, capsys):
    chain = make_chain_run(tmp_path / "chains", digest="0" * 64)  # the write log's hash does not match
    out = tmp_path / "tables"
    assert pt.main(["--out", str(out), "--chain-run", str(chain), "--parts-ref", "none"]) == 1
    assert _rows(out / "values_by_origin.csv")[0]["checks"].startswith("FAIL")
    assert _rows(out / "audit_counts.csv")[0]["no_cs4"] == "no audit file"
    assert "values by origin of c_case_1: a check fails" in capsys.readouterr().out


def test_parts_are_rendered(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(render_parts.Repo, "read_parts", lambda self, path: "| Part | Evidence |\n|---|---|\n| P0 | none |\n")
    monkeypatch.setattr(render_parts, "render", lambda tables, repo: ("rendered: " + tables[0].rows[0][0] + "\n", True))
    out = tmp_path / "tables"
    assert pt.main(["--out", str(out), "--parts-ref", "HEAD"]) == 0
    assert "rendered: P0" in (out / "parts.md").read_text(encoding="utf-8")
    capsys.readouterr()


def test_refusals(tmp_path, capsys):
    attempt = make_chain_run(tmp_path / "runs" / "new_test_1_a1")
    assert pt.main(["--out", str(tmp_path / "t1"), "--chain-run", str(attempt), "--parts-ref", "none"]) == 2
    chain = make_chain_run(tmp_path / "ok")
    assert pt.main(["--out", str(chain / "tables"), "--chain-run", str(chain), "--parts-ref", "none"]) == 2
    assert pt.main(["--out", str(pt.REPO / "logs" / "never_made_tables"), "--parts-ref", "none"]) == 2
    assert not (pt.REPO / "logs" / "never_made_tables").exists() and not (tmp_path / "t1").exists()
    err = capsys.readouterr().err
    assert "test's run folder" in err and "inside the run folder" in err and "inside the repository" in err
