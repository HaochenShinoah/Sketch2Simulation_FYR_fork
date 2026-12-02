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
    basis = next(r for r in agents if r["agent"] == "basis")
    assert basis["calls"] == "1" and basis["tries"] == "1" and basis["accepted_on_try_1"] == "1" and basis["tokens_total"] == "100"
    assert all(r["note"] == "" for r in agents)  # every agent on its own side
    campaign = {(r["source"], r["case"]): r for r in _rows(out / "campaign.csv")}
    assert campaign[("REHEARSALS.md", "Case Q")]["started"] == "2" and campaign[("REHEARSALS.md", "Case Q")]["converged and accepted (L2)"] == "1"
    assert campaign[("REHEARSALS.md", "Case R")]["no level"] == "1"
    assert campaign[("X-S9.md", "Case Q")]["started"] == "2"  # the table under "Done" is no run
    assert campaign[("X-S9.md", "Case Q")]["search ran (L3)"] == "2" and campaign[("X-S9.md", "Case Q")]["front and report (L4)"] == "1"
    assert campaign[("ATTEMPTS_B.md", "test made-up")]["started"] == "1"
    assert campaign[("all (each run once)", "all")]["started"] == "6"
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
    # an evidence entry not found is a problem (exit 1), and the tables stand
    monkeypatch.setattr(render_parts, "render", lambda tables, repo: ("rendered\n", False))
    assert pt.main(["--out", str(tmp_path / "t2"), "--parts-ref", "HEAD"]) == 1
    assert "PARTS.md: an evidence entry was not found" in capsys.readouterr().out

    def unreadable(self, path):
        raise render_parts.Refused("cannot be read")

    monkeypatch.setattr(render_parts.Repo, "read_parts", unreadable)
    assert pt.main(["--out", str(tmp_path / "t3"), "--parts-ref", "HEAD"]) == 1
    assert (tmp_path / "t3" / "paper_tables_manifest.json").is_file() and (tmp_path / "t3" / "campaign.csv").is_file()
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


# -- review 6 (2 Dec, about 23:50): the fixes, each with its input ---------------------------------

SPLIT = """# Rehearsals

| Date (UTC) | Case | Level (`level.json`) | Run folder |
|---|---|---|---|
| d1 | Case S | L2 | runs\\c_s_1 |

| d2 | Case S | not L2; L1 | runs\\c_s_2 |
| d3 | Case S | L1 | runs\\c_s_1 |
"""
NOTE_H1 = """# Progress note: stream Z, the rehearsal runner

## Done

| Step | Case | Level |
|---|---|---|
| T1 | Case S | L4 |

## Rehearsals of stream Z

| Run | Case | Level | Run folder |
|---|---|---|---|
| a | Case S | L3 | runs\\c_s_3 |
| b | Case S | L3 | runs\\c_s_1 |

```
# a fenced line that looks like a heading
| x | Level |
|---|---|
| y | L4 |
```

### Rehearsal checks

| Check | Result |
|---|---|
| one | pass |
"""


def test_campaign_rows_are_neither_lost_nor_counted_twice(tmp_path, capsys):
    pages = tmp_path / "pages"
    pages.mkdir()
    (pages / "REHEARSALS.md").write_text(SPLIT, encoding="utf-8")
    (pages / "Z-S1.md").write_text("\ufeff" + NOTE_H1, encoding="utf-8")  # a byte-order mark, as PowerShell writes
    (pages / "copy").mkdir()
    (pages / "copy" / "REHEARSALS.md").write_text(SPLIT, encoding="utf-8")  # the same text again
    out = tmp_path / "tables"
    args = ["--out", str(out), "--parts-ref", "none"]
    for name in ("REHEARSALS.md", "Z-S1.md", "copy/REHEARSALS.md"):
        args += ["--campaign", str(pages / name)]
    assert pt.main(args) == 1
    campaign = {(r["source"], r["case"]): r for r in _rows(out / "campaign.csv")}
    # the row after the blank line counts; "Level (`level.json`)" is the level column; the
    # row naming runs\c_s_1 again (d3, and run b of the note) counts once
    assert campaign[("REHEARSALS.md", "Case S")]["started"] == "2"
    assert campaign[("REHEARSALS.md", "Case S")]["converged and accepted (L2)"] == "2"  # "not L2; L1" takes its first level, reported
    # the note: the H1 that names a rehearsal runner does not open a section; the table under
    # "Done" and the fenced table do not count; run a counts
    assert campaign[("Z-S1.md", "Case S")]["started"] == "1" and campaign[("Z-S1.md", "Case S")]["search ran (L3)"] == "1"
    assert campaign[("all (each run once)", "all")]["started"] == "3"
    problems = json.loads((out / "paper_tables_manifest.json").read_text(encoding="utf-8"))["problems"]
    assert any("names 2 levels" in p for p in problems)
    assert sum("already counted" in p for p in problems) == 2
    assert any("the same text as REHEARSALS.md; read once" in p for p in problems)
    assert any("has no column Level" in p and "Rehearsal checks" in p for p in problems)
    capsys.readouterr()


def test_runs_without_a_base_and_agents_read_once(tmp_path, capsys):
    chain = make_chain_run(tmp_path / "chains")
    (chain / "base" / "handover.json").unlink()  # a run that stopped before its base
    _calls(chain, ["basis"])
    (chain / "search").mkdir()
    inner = s.write_run(chain / "search", "20261204T010000Z-aaaaaa", agents=True)
    out = tmp_path / "tables"
    assert pt.main(["--out", str(out), "--chain-run", str(chain), "--search-run", str(inner), "--parts-ref", "none"]) == 0
    assert _rows(out / "values_by_origin.csv")[0]["checks"].startswith("no base")
    agents = _rows(out / "agent_calls.csv")
    keys = [(r["side"], r["search_run"], r["agent"]) for r in agents]
    assert len(keys) == len(set(keys))  # the search inside the chain is read once
    # a launcher folder found on the chain side is noted
    odd = make_chain_run(tmp_path / "odd")
    _calls(odd, ["A1"])
    assert pt.main(["--out", str(tmp_path / "t2"), "--chain-run", str(odd), "--parts-ref", "none"]) == 0
    assert _rows(tmp_path / "t2" / "agent_calls.csv")[0]["note"] == "agent A1 found on the chain side"
    capsys.readouterr()


def test_tests_and_the_main_checkout_are_refused(tmp_path, capsys):
    chain = make_chain_run(tmp_path / "plain_name")
    (chain / "run_case_command.json").write_text(json.dumps({"kind": "test", "argv": ["--kind", "test"]}), encoding="utf-8")
    assert pt.main(["--out", str(tmp_path / "t1"), "--chain-run", str(chain), "--parts-ref", "none"]) == 2
    sets = tmp_path / "test sets"
    sets.mkdir()
    (sets / "ATTEMPTS_B.md").write_text(ATTEMPTS, encoding="utf-8")
    assert pt.main(["--out", str(tmp_path / "t2"), "--campaign", str(sets / "ATTEMPTS_B.md"), "--parts-ref", "none"]) == 2
    main = render_parts.main_checkout(pt.REPO)
    assert pt.main(["--out", str(main / "logs" / "never_made_tables_2"), "--parts-ref", "none"]) == 2
    assert not (main / "logs" / "never_made_tables_2").exists()
    assert not (tmp_path / "t1").exists() and not (tmp_path / "t2").exists()
    err = capsys.readouterr().err
    assert "--kind test" in err and "a folder named 'test sets'" in err and "inside the repository" in err
