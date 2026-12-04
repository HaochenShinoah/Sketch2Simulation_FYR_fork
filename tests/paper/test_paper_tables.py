"""Stand-in tests of the paper tables (tools/paper/paper_tables.py; task 6).

Made-up run folders (the chain's from ``test_values_by_origin``, the launcher's from
``standin_run``) and made-up campaign pages in a temporary folder; every name and number is
invented. No HYSYS, no model call.
"""

from __future__ import annotations

import csv
import hashlib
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
        "agent_calls.md", "agent_calls.csv", "campaign.md", "campaign.csv", "use_beside_limits.md", "use_beside_limits.csv",
        "handbook.md", "handbook.csv",
    }
    assert _rows(out / "handbook.csv") == []  # every agent's cards off: no row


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


# -- use beside limits (Haochen's word of 3 Dec, about 00:01, point 6; R41) -------------------------


def test_use_beside_limits_on_stand_in_records(tmp_path, capsys):
    chain = make_chain_run(tmp_path / "chains")
    (chain / pt.CHAIN_USE_FILE).write_text(json.dumps({
        "loop": {"use": 30, "cap": 90, "unit": "min"},  # the mapping form, "cap" read as the limit
        "accept": {"used": 12, "limit": 30, "unit": "min"},
    }), encoding="utf-8")
    (chain / "search").mkdir()
    launcher = s.write_run(chain / "search", "20261204T010000Z-aaaaaa")
    summaries = sorted((launcher / "search").glob("*/paper_summary.json"))
    summary = summaries[0] if summaries else launcher / "search" / "made_up" / "paper_summary.json"
    summary.parent.mkdir(parents=True, exist_ok=True)
    data = json.loads(summary.read_text(encoding="utf-8")) if summary.is_file() else {}
    data[pt.USE_KEY] = [  # the list form, "deadline" read as the limit
        {"what": "rows of phase Sobol", "use": 40, "limit": 40, "unit": "rows"},
        {"what": "minutes", "used": 150, "deadline": 600, "unit": "min"},
        {"use": 1},  # no "what": skipped, reported
    ]
    summary.write_text(json.dumps(data), encoding="utf-8")
    limits = tmp_path / "test_limits.json"
    limits.write_text(json.dumps({"format": "s2s-test-limits-1", "limits": {"minutes": {"limit": 300, "unit": "min"}, "loop": 90}}), encoding="utf-8")
    out = tmp_path / "tables"
    assert pt.main(["--out", str(out), "--chain-run", str(chain), "--parts-ref", "none", "--test-limits", str(limits)]) == 1
    rows = {(r["side"], r["what"]): r for r in _rows(out / "use_beside_limits.csv")}
    assert rows[("chain", "loop")]["share_of_limit"] == "33 %" and rows[("chain", "loop")]["test_limit"] == "90"
    assert rows[("chain", "accept")]["use"] == "12" and rows[("chain", "accept")]["test_limit"] == ""
    sobol = rows[("search", "rows of phase Sobol")]
    assert sobol["share_of_limit"] == "100 %" and sobol["search_run"].startswith("20261204T010000Z-aaaaaa/")
    assert rows[("search", "minutes")]["limit"] == "600" and rows[("search", "minutes")]["share_of_test_limit"] == "50 %"
    manifest = json.loads((out / "paper_tables_manifest.json").read_text(encoding="utf-8"))
    assert manifest["problems"] == ["use beside limits of c_case_1: 1 entry(ies) of paper_summary.json without 'what' skipped"]
    assert any(i.get("test_limits") for i in manifest["inputs"])
    # no record at all: a row says so, and it is no problem
    bare = make_chain_run(tmp_path / "bare")
    assert pt.main(["--out", str(tmp_path / "t2"), "--chain-run", str(bare), "--parts-ref", "none"]) == 0
    assert _rows(tmp_path / "t2" / "use_beside_limits.csv")[0]["what"] == f"no use record ({pt.CHAIN_USE_FILE})"
    # a test limits file of another form is refused
    limits.write_text(json.dumps({"limits": {}}), encoding="utf-8")
    assert pt.main(["--out", str(tmp_path / "t3"), "--parts-ref", "none", "--test-limits", str(limits)]) == 2
    capsys.readouterr()


def test_use_beside_limits_shows_c_rs_given_beside_the_limit(tmp_path, capsys):
    """The key and the file as A-S1 (a8d9fb5, f967e96) and C-R (09f6fb0) built them: C-R's list
    carries one more key, ``given`` (the minutes a stage was given to run; 0 for a stage not
    started for want of time), shown beside the limit; a ``limit`` may be null (A-S1's entries,
    C-R's copied fork). No word PLACEHOLDER is left in the module's source or the table."""
    chain = make_chain_run(tmp_path / "chains")
    (chain / pt.CHAIN_USE_FILE).write_text(json.dumps([  # C-R's list form, minutes as C-R writes them
        {"what": "fork", "use": 0.5, "limit": None, "unit": "min", "given": None},  # a copied fork
        {"what": "loop", "use": 30.0, "limit": 90.0, "unit": "min", "given": 60.0},
        {"what": "accept", "use": 0.0, "limit": 30.0, "unit": "min", "given": 0.0},  # not started for want of time
    ]), encoding="utf-8")
    (chain / "search").mkdir()
    launcher = s.write_run(chain / "search", "20261204T010000Z-bbbbbb")
    summaries = sorted((launcher / "search").glob("*/paper_summary.json"))
    summary = summaries[0] if summaries else launcher / "search" / "made_up" / "paper_summary.json"
    summary.parent.mkdir(parents=True, exist_ok=True)
    data = json.loads(summary.read_text(encoding="utf-8")) if summary.is_file() else {}
    data[pt.USE_KEY] = [  # A-S1's list form, a limit may be null
        {"what": "rows of phase Sobol", "use": 40, "limit": 40, "unit": "rows"},
        {"what": "A4 restarts", "use": 2, "limit": None, "unit": "restarts"},
    ]
    summary.write_text(json.dumps(data), encoding="utf-8")
    limits = tmp_path / "test_limits.json"
    limits.write_text(json.dumps({"format": "s2s-test-limits-1", "limits": {"A4 restarts": {"limit": 4, "unit": "restarts"}}}), encoding="utf-8")
    out = tmp_path / "tables"
    assert pt.main(["--out", str(out), "--chain-run", str(chain), "--parts-ref", "none", "--test-limits", str(limits)]) == 0
    header = (out / "use_beside_limits.csv").read_text(encoding="utf-8").splitlines()[0].split(",")
    assert header[header.index("limit") + 1] == "given"
    rows = {(r["side"], r["what"]): r for r in _rows(out / "use_beside_limits.csv")}
    assert rows[("chain", "loop")]["given"] == "60.0" and rows[("chain", "loop")]["share_of_limit"] == "33 %"
    assert rows[("chain", "accept")]["given"] == "0.0" and rows[("chain", "accept")]["share_of_limit"] == "0 %"
    fork = rows[("chain", "fork")]
    assert (fork["use"], fork["limit"], fork["given"], fork["share_of_limit"]) == ("0.5", "", "", "")
    assert rows[("search", "rows of phase Sobol")]["given"] == ""
    restarts = rows[("search", "A4 restarts")]
    assert restarts["limit"] == "" and restarts["share_of_limit"] == "" and restarts["use"] == "2"
    assert restarts["test_limit"] == "4" and restarts["share_of_test_limit"] == "50 %"  # a null limit still meets the tests' limit
    md = (out / "use_beside_limits.md").read_text(encoding="utf-8")
    assert "| limit | given | unit |" in md
    assert "| accept | 0.0 | 30.0 | 0.0 | min | 0 % |" in md  # a given of 0 stays 0 in the Markdown too
    assert "PLACEHOLDER" not in md and "to be confirmed" not in md
    assert "(A-S1)" in md and "(C-R)" in md and "given:" in md
    # the module's whole source, so the constants' docstrings (dropped at import) count too
    assert "PLACEHOLDER" not in Path(pt.__file__).read_text(encoding="utf-8")
    assert (pt.USE_KEY, pt.CHAIN_USE_FILE) == ("use_beside_limits", "use_beside_limits.json")
    capsys.readouterr()


# -- the handbook table (amendment 119; the page's section 7, P-S1's row) ----------------------

CARD_HEADER = "card_id,unit_kind,topic,text,quantity,unit,low,high,typical,source,locator,marker\n"


def _cards(n: int) -> bytes:
    return (CARD_HEADER + "".join(
        f"XX-{i:02d},any,general,A made-up rule {i}.,ratio,-,,,,Book A,Table 1 rule {i}; p. 1,DEFAULT\n" for i in range(1, n + 1)
    )).encode("utf-8")


def _record(folder: Path, agent: str, call_id: str, *, source: str = "llm", tries: int = 1, answer=None, retrievals=None) -> None:
    payload = {"format": pt.load_run.RECORD_FORMAT, "agent": agent, "call_id": call_id, "source": source, "tries": tries,
               "book": None, "answer": answer}
    if retrievals is not None:  # the harness's two keys of a call whose agent's cards are on
        payload.update({"cards": ["basis", "a1", "reviewer"], "retrievals": retrievals})
    (folder / "agents").mkdir(parents=True, exist_ok=True)
    (folder / "agents" / f"{agent}_{call_id}.json").write_text(json.dumps(payload), encoding="utf-8")


def _retrieved(seqs, ids, sha, mode="exact_only") -> dict:
    return {"seqs": list(seqs), "ids": list(ids), "mode": mode, "card_file_sha256": sha, "embedding_model": None}


def _line(seq: int, agent: str, mode: str, returned=(), sha=None, refused=0) -> dict:
    return {"seq": seq, "agent": agent, "mode": mode, "card_file_sha256": sha, "cards_refused": refused,
            "returned": [{"card_id": card, "stage": stage, "score": None} for card, stage in returned]}


def _handbook_log(folder: Path, lines, tail: str = "") -> None:
    (folder / "agents").mkdir(parents=True, exist_ok=True)
    text = "".join((x if isinstance(x, str) else json.dumps(x)) + "\n" for x in lines) + tail
    (folder / "agents" / "handbook_log.jsonl").write_text(text, encoding="utf-8")


class _Git:
    """A stand-in for git: the card file's versions in its history, one commit each."""

    def __init__(self, versions: dict):
        self.versions, self.calls = versions, []

    def __call__(self, *args: str):
        self.calls.append(args)
        if args[0] == "log":
            return "".join(f"commit {letter * 40}\n\n:000000 100644 {'0' * 40} {blob} A\t{pt.CARD_FILE}\n"
                           for letter, blob in zip("cdef", self.versions)).encode("utf-8")
        if args[0] == "cat-file":
            return self.versions.get(args[2])
        return None


def test_the_handbook_table_from_made_up_logs_and_records(tmp_path, monkeypatch, capsys):
    given = tmp_path / "cardfiles" / "handbook_cards.csv"
    given.parent.mkdir()
    given.write_bytes(_cards(6))
    sha6, sha4 = hashlib.sha256(_cards(6)).hexdigest(), hashlib.sha256(_cards(4)).hexdigest()
    git = _Git({"b" * 40: _cards(4)})  # the second card file only in git
    monkeypatch.setattr(pt, "_git_bytes", git)
    chain = make_chain_run(tmp_path / "chains")
    _record(chain, "basis", "c1",
            answer={"package": {"name": "P", "cards": ["XX-01"]}, "column": {"stages": 9, "cards": ["XX-02", "XX-02", "XX-09"]}},
            retrievals=_retrieved([1, 2], ["XX-01", "XX-02", "XX-03"], sha6, "embedding"))
    _record(chain, "reviewer", "c2", source="fallback", tries=3, retrievals=_retrieved([3], ["XX-04"], sha6))
    _record(chain, "builder", "c3", answer={"cards": ["XX-05"]})  # its cards off: no retrievals, no row
    _handbook_log(chain, [_line(1, "basis", "embedding", [("XX-01", "exact"), ("XX-02", "exact")], sha6, 1),
                          _line(2, "basis", "embedding", [("XX-03", "nearest")], sha6, 1),
                          _line(3, "reviewer", "exact_only", [("XX-04", "exact")], sha6, 1)])
    (chain / "search").mkdir()
    inner = s.write_run(chain / "search", "20261204T010000Z-aaaaaa", agents=True)
    _record(inner, "A1", "c4",
            answer={"variables": [{"name": "v1", "cards": ["XX-01"]}, {"name": "v2", "cards": ["XX-01", "XX-02"]}]},
            retrievals=_retrieved([1], ["XX-01", "XX-02"], sha4))
    _handbook_log(inner, [_line(1, "a1", "exact_only", [("XX-01", "exact"), ("XX-02", "exact")], sha4)])
    off = s.write_run(tmp_path / "searches", "cs_search_off", agents=True)  # every agent's cards off: no row
    out = tmp_path / "tables"
    argv = ["--out", str(out), "--chain-run", str(chain), "--search-run", str(inner), "--search-run", str(off),
            "--parts-ref", "none", "--card-file", str(given)]
    assert pt.main(argv) == 0, capsys.readouterr()
    rows = _rows(out / "handbook.csv")
    by = {(r["side"], r["agent"]): r for r in rows}
    assert len(rows) == 3 and set(by) == {("chain", "basis"), ("chain", "reviewer"), ("search", "a1")}  # the inner search once
    basis = by[("chain", "basis")]
    assert (basis["card_file_sha256"], basis["cards_in_file"], basis["cards_refused"]) == (sha6, "6", "1")
    assert (basis["calls_with_cards"], basis["calls_retrieval_failed"]) == ("1", "0")
    assert (basis["retrievals"], basis["retrievals_embedding"], basis["retrievals_exact_only"]) == ("2", "2", "0")
    assert (basis["returned_exact"], basis["returned_nearest"]) == ("2", "1")
    assert (basis["cards_shown"], basis["cards_shown_distinct"]) == ("3", "3")
    assert (basis["cards_named"], basis["cards_named_distinct"], basis["named_not_shown"]) == ("3", "3", "1")  # XX-09
    assert basis["note"] == ""
    reviewer = by[("chain", "reviewer")]
    assert (reviewer["retrievals"], reviewer["retrievals_exact_only"], reviewer["returned_exact"]) == ("1", "1", "1")
    assert (reviewer["cards_shown"], reviewer["cards_named"], reviewer["note"]) == ("1", "0", "")  # a fallback names no card
    a1 = by[("search", "a1")]  # the harness's A1 is the switch's a1
    assert (a1["run_folder"], a1["search_run"]) == (chain.name, "20261204T010000Z-aaaaaa")
    assert (a1["card_file_sha256"], a1["cards_in_file"]) == (sha4, "4")  # found in git
    assert (a1["cards_shown"], a1["cards_named"], a1["cards_named_distinct"], a1["named_not_shown"]) == ("2", "2", "2", "0")
    manifest = json.loads((out / "paper_tables_manifest.json").read_text(encoding="utf-8"))
    assert {"card_file": str(given.resolve()), "sha256": sha6, "cards": 6} in manifest["inputs"]
    assert {"card_file": f"{'c' * 12}:{pt.CARD_FILE}", "sha256": sha4, "cards": 4} in manifest["inputs"]
    log_call = next(a for a in git.calls if a[0] == "log")
    assert {"--all", "--full-history", "--no-merges"} <= set(log_call) and log_call[-1] == pt.CARD_FILE
    assert pt.named_cards({"a": [{"cards": ["X", 3]}], "cards": "not a list"}) == ["X"]
    capsys.readouterr()


def test_the_handbook_table_notes_and_problems(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(pt, "_git_bytes", _Git({}))  # no version in git
    bad = tmp_path / "cardfiles" / "bad_cards.csv"
    bad.parent.mkdir()
    bad.write_bytes((CARD_HEADER + 'XX-01,any,general,"' + "x" * 140000 + "\n").encode("utf-8"))  # an unclosed quote
    sha_bad = hashlib.sha256(bad.read_bytes()).hexdigest()
    chain = make_chain_run(tmp_path / "chains")
    _record(chain, "basis", "c1", retrievals=_retrieved([1], ["XX-01", "XX-02"], "e" * 64))
    _record(chain, "basis", "c2", source="fallback", tries=0, retrievals=_retrieved([3], ["XX-07"], sha_bad))  # no try
    _record(chain, "reviewer", "c3", source="fallback", tries=0, retrievals={"error": "ImportError"})  # the retrieval failed
    _handbook_log(chain, [_line(1, "basis", "embedding", [("XX-01", "exact"), ("XX-02", "other")]), "not json",
                          _line(3, "basis", "stand_in"), _line(4, "basis", "exact_only")],
                  tail='{"seq": 5, "agent": "ba')  # a torn last line
    lone = s.write_run(tmp_path / "searches", "cs_search_lone", agents=True)
    _record(lone, "A1", "c5", retrievals=_retrieved([1], ["XX-03"], sha_bad))  # no log in its folder
    (lone / "agents" / "A1_c6.json").write_text("{not json", encoding="utf-8")
    out = tmp_path / "tables"
    argv = ["--out", str(out), "--chain-run", str(chain), "--search-run", str(lone), "--parts-ref", "none", "--card-file", str(bad)]
    assert pt.main(argv) == 1
    by = {(r["run_folder"], r["agent"]): r for r in _rows(out / "handbook.csv")}
    basis = by[(chain.name, "basis")]
    both = sorted(["e" * 64, sha_bad])
    assert basis["card_file_sha256"] == "; ".join(both)
    assert basis["cards_in_file"] == "; ".join({"e" * 64: "not found", sha_bad: "unreadable"}[x] for x in both)
    assert (basis["calls_with_cards"], basis["retrievals"], basis["retrievals_embedding"], basis["retrievals_exact_only"]) == ("2", "3", "1", "1")
    assert (basis["returned_exact"], basis["cards_shown"]) == ("1", "2")  # the call with no try showed nothing
    for part in ("a torn last line of handbook_log.jsonl left out", "1 unreadable line(s) in handbook_log.jsonl",
                 "mode stand_in: 1", "stage other: 1", "2 card files", "1 call(s) with cards sent no prompt (no try)",
                 "1 line(s) of the log in no call record"):
        assert part in basis["note"], part
    reviewer = by[(chain.name, "reviewer")]
    assert (reviewer["calls_with_cards"], reviewer["calls_retrieval_failed"], reviewer["cards_shown"]) == ("1", "1", "0")
    alone = by[(lone.name, "a1")]
    assert (alone["retrievals"], alone["cards_in_file"]) == ("", "unreadable") and "no handbook_log.jsonl" in alone["note"]
    problems = json.loads((out / "paper_tables_manifest.json").read_text(encoding="utf-8"))["problems"]
    assert f"handbook of {chain.name}: 1 line(s) of handbook_log.jsonl are no JSON object (not counted)" in problems
    assert f"handbook of {lone.name}: A1_c6.json unreadable (JSONDecodeError)" in problems  # a launcher's folder named once
    assert any(p.startswith(f"handbook: the card file {bad.resolve()} cannot be read as CSV") for p in problems)
    missing = ["--out", str(tmp_path / "t3"), "--chain-run", str(chain), "--parts-ref", "none", "--card-file", str(tmp_path / "no.csv")]
    assert pt.main(missing) == 2  # a card file that is no file is refused
    capsys.readouterr()


def test_a_failed_retrieval_is_read_by_its_error_class(tmp_path, monkeypatch, capsys):
    """Amendment 123, 123.3 (a): the record of ``_harness.failed_retrieval`` has a retrieval's keys
    (a list of ids among them) and the key ``error_class``; its call ran with no card, so every
    card its answer names was not shown. Where a failed record holds seqs or a card file's digest,
    they are read. A failed record with no seqs (c4: its call site failed after the tool logged its
    lines, as a build before B-S2's 263ae15a records it) leaves those lines in no call record, which
    the note counts, and the cards they returned are counted by stage although the call showed none
    of them."""
    monkeypatch.setattr(pt, "_git_bytes", _Git({}))  # no version in git
    chain = make_chain_run(tmp_path / "chains")
    _record(chain, "reviewer", "c1", answer={"remarks": [{"cards": ["XX-09"]}]},
            retrievals={**_retrieved([2], [], "f" * 64), "error_class": "ImportError"})  # a try: it ran with no card
    _record(chain, "reviewer", "c2", retrievals={**_retrieved([], ["XX-01"], None), "error_class": "TimeoutError"})
    _record(chain, "reviewer", "c3", retrievals={**_retrieved([1], [], None), "error_class": None})  # no card returned
    _record(chain, "reviewer", "c4", retrievals={**_retrieved([], [], None), "error_class": "KeyError"})  # the site failed
    _record(chain, "reviewer", "c5", source="fallback", tries=0,  # an agent error that keeps its retrieval (123.3 (d))
            retrievals={**_retrieved([], [], None), "error_class": "ValueError"})
    _record(chain, "reviewer", "c6", retrievals={**_retrieved([4], ["XX-02"], None), "error_class": ""})  # no class
    _handbook_log(chain, [_line(1, "reviewer", "exact_only"), _line(2, "reviewer", "exact_only"),
                          _line(3, "reviewer", "exact_only", [("XX-03", "exact")]),  # c4's tool, before its site failed
                          _line(4, "reviewer", "exact_only", [("XX-02", "exact")])])
    out = tmp_path / "tables"
    assert pt.main(["--out", str(out), "--chain-run", str(chain), "--parts-ref", "none"]) == 0, capsys.readouterr()
    (row,) = _rows(out / "handbook.csv")
    assert (row["calls_with_cards"], row["calls_retrieval_failed"]) == ("6", "4")  # c1, c2, c4 and c5
    assert (row["cards_shown"], row["cards_shown_distinct"]) == ("1", "1")  # c6's XX-02 only
    assert (row["cards_named"], row["cards_named_distinct"], row["named_not_shown"]) == ("1", "1", "1")  # c1's XX-09
    assert (row["card_file_sha256"], row["cards_in_file"]) == ("f" * 64, "not found")  # from the failed record c1
    assert (row["retrievals"], row["retrievals_exact_only"], row["returned_exact"]) == ("4", "4", "2")
    assert row["note"] == "1 line(s) of the log in no call record"  # seq 3; c1's seq 2 is read; c5 counts as failed, not unsent
    capsys.readouterr()


def test_both_kinds_of_failed_retrieval_the_kept_seqs_and_a1s_shown_rows(tmp_path, monkeypatch, capsys):
    """The advising session's ruling of Fri 4 Dec, 20:49, and amendment 128, 128.5, items 2 and 3.
    An unexpected error of K-S1's tool outside its stage 2, which the tool absorbs, gives a record
    with mode ``exact_only``, an ``error_class``, its seqs and the card file's SHA-256 where the
    file had loaded (k1), and the table counts it as a failed retrieval beside the harness's (h1).
    From B-S2's 263ae15a on, a failed record keeps the seqs of a retrieval that had returned before
    the exception at the call site (h1), so every line of the log stands in a call record and the
    note counts none. A retrieval with an empty list of ids and no ``error_class`` is a call that
    showed no card, not a failed one (e1). A1's ids include the returned cards that stand as
    handbook rows shown (XX-03 here), and they count as shown. The notes say all three."""
    given = tmp_path / "cardfiles" / "handbook_cards.csv"
    given.parent.mkdir()
    given.write_bytes(_cards(3))
    sha = hashlib.sha256(_cards(3)).hexdigest()
    monkeypatch.setattr(pt, "_git_bytes", _Git({}))
    chain = make_chain_run(tmp_path / "chains")
    _record(chain, "reviewer", "k1", retrievals={**_retrieved([1], [], sha), "error_class": "ValueError"})
    _record(chain, "reviewer", "h1", answer={"remarks": [{"cards": ["XX-01"]}]},
            retrievals={**_retrieved([2], [], None), "error_class": "KeyError"})
    _record(chain, "reviewer", "e1", retrievals=_retrieved([3], [], sha))
    _record(chain, "A1", "a1", answer={"variables": [{"name": "v1", "cards": ["XX-02"]}]},
            retrievals=_retrieved([4], ["XX-02", "XX-03"], sha, "embedding"))
    _handbook_log(chain, [_line(1, "reviewer", "exact_only", sha=sha),
                          _line(2, "reviewer", "exact_only", [("XX-01", "exact")], sha),
                          _line(3, "reviewer", "exact_only", sha=sha),
                          _line(4, "a1", "embedding", [("XX-02", "nearest"), ("XX-03", "nearest")], sha)])
    out = tmp_path / "tables"
    argv = ["--out", str(out), "--chain-run", str(chain), "--parts-ref", "none", "--card-file", str(given)]
    assert pt.main(argv) == 0, capsys.readouterr()
    by = {r["agent"]: r for r in _rows(out / "handbook.csv")}
    assert set(by) == {"reviewer", "a1"}
    reviewer, a1 = by["reviewer"], by["a1"]
    assert (reviewer["calls_with_cards"], reviewer["calls_retrieval_failed"]) == ("3", "2")  # k1 and h1, not e1
    assert (reviewer["cards_shown"], reviewer["cards_named"], reviewer["named_not_shown"]) == ("0", "1", "1")  # h1's XX-01
    assert (reviewer["card_file_sha256"], reviewer["cards_in_file"]) == (sha, "3")
    assert (reviewer["retrievals"], reviewer["returned_exact"], reviewer["note"]) == ("3", "1", "")  # seqs 1 to 3 kept
    assert (a1["cards_shown"], a1["cards_shown_distinct"], a1["returned_nearest"]) == ("2", "2", "2")
    assert (a1["cards_named"], a1["named_not_shown"], a1["note"]) == ("1", "0", "")
    notes = " ".join(pt.HANDBOOK_NOTES)
    assert "an unexpected error of the tool outside its stage 2, which the tool absorbs (mode exact_only, an error_class" in notes
    assert "A failure of the tool's stage 2 gives exact_only with the exact cards and no error_class" in notes
    assert "From B-S2's 263ae15a on, a failed record keeps the seqs of a retrieval that had returned" in notes
    assert "A1's ids include the returned cards that stand as handbook rows shown" in notes
    assert "outside its stage 2" in pt.__doc__ and "From B-S2's 263ae15a on" in pt.__doc__
    capsys.readouterr()
