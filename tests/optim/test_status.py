"""The status page ``tools/sprint/status.py`` (stream C-R, step 7).

On a throwaway repository with a local bare ``origin`` and made-up progress notes: the
last commit of each stream branch, the "Next step" line of the note that the branch owns,
every request addressed to a named stream, ``--run`` and its ``status.jsonl``, and nothing
written in the working tree.
"""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "tools" / "sprint" / "status.py"


@pytest.fixture(scope="module")
def status():
    spec = importlib.util.spec_from_file_location("c_r_status", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules["c_r_status"] = module
    spec.loader.exec_module(module)
    return module


def _git(repo: Path, *args: str) -> str:
    done = subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false", *args],
        cwd=repo,
        capture_output=True,
        check=True,
        timeout=60,
    )
    return done.stdout.decode("utf-8", "replace")


def _note(stream: str, next_step: str, requests: list[str]) -> str:
    lines = [f"# Progress note: {stream}", "", "## Next step", "", next_step, "", "## Requests to other streams", ""]
    lines += requests or ["None."]
    lines += ["", "## Resume prompt", "", "text"]
    return "\n".join(lines) + "\n"


def _commit_note(repo: Path, branch: str, stream: str, text: str, base: str = "main") -> None:
    _git(repo, "switch", "-q", "-c", branch, base)
    path = repo / "docs" / "optimization" / "sprint" / "progress" / f"{stream}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")
    _git(repo, "add", str(path.relative_to(repo)))
    _git(repo, "commit", "-q", "-m", f"{stream} note")
    _git(repo, "push", "-q", "origin", branch)


@pytest.fixture()
def repo(tmp_path):
    bare = tmp_path / "origin.git"
    _git(tmp_path, "init", "-q", "--bare", str(bare))
    work = tmp_path / "work"
    _git(tmp_path, "init", "-q", "-b", "main", str(work))
    (work / "README.md").write_text("made-up repository\n", encoding="utf-8")
    _git(work, "add", "README.md")
    _git(work, "commit", "-q", "-m", "start")
    _git(work, "remote", "add", "origin", str(bare))
    _git(work, "push", "-q", "origin", "main")
    _commit_note(work, "sprint/x-s1-maker", "X-S1", _note("X-S1", "Build the made-up part.", []))
    _commit_note(
        work,
        "sprint/b-s1-loop",
        "B-S1",
        _note("B-S1", "Step 4: the made-up loop.", ["- C-R: please keep the made-up file name.", "- A-S1, information only."]),
    )
    _commit_note(work, "sprint/c-r-rehearsal", "C-R", _note("C-R", "Old next step.", []))
    _commit_note(work, "sprint/c-r-rehearsal-r2", "C-R", _note("C-R", "New next step.", ["- B-S1: the made-up request."]))
    rehearsals = work / "docs" / "optimization" / "sprint" / "REHEARSALS.md"
    rehearsals.write_text("# Rehearsals\n\n## Requests\n\n- A-S2: a made-up flag is missing.\n", encoding="utf-8", newline="\n")
    _git(work, "add", str(rehearsals.relative_to(work)))
    _git(work, "commit", "-q", "-m", "rehearsals")
    _git(work, "push", "-q", "origin", "sprint/c-r-rehearsal-r2")
    _git(work, "switch", "-q", "main")
    return work


def _tree(repo: Path) -> dict[str, bytes]:
    return {
        str(p.relative_to(repo)): p.read_bytes()
        for p in repo.rglob("*")
        if p.is_file() and ".git" not in p.relative_to(repo).parts
    }


def test_each_branch_its_next_step_and_its_requests(status, repo, capsys):
    assert status.main(["--remote", "origin"], repo=repo) == 0
    out = capsys.readouterr().out
    assert "after git fetch" in out
    for branch in ("sprint/b-s1-loop", "sprint/c-r-rehearsal", "sprint/c-r-rehearsal-r2", "sprint/x-s1-maker"):
        assert f"origin/{branch}  " in out
    assert "B-S1 next step: Step 4: the made-up loop." in out
    assert "B-S1 -> C-R: - C-R: please keep the made-up file name." in out
    assert "B-S1 -> A-S1: - A-S1, information only." in out
    assert "REHEARSALS.md -> A-S2: - A-S2: a made-up flag is missing." in out
    tail = out.split("requests by the stream they are addressed to:")[1]
    assert "  C-R:\n    from B-S1: - C-R: please keep the made-up file name." in tail
    assert "  B-S1:\n    from C-R: - B-S1: the made-up request." in tail


def test_a_note_is_read_at_the_head_of_its_newest_branch(status, repo, capsys):
    assert status.main(["--no-fetch"], repo=repo) == 0
    out = capsys.readouterr().out
    assert "C-R next step: New next step." in out
    assert "Old next step." not in out
    section = out.split("origin/sprint/c-r-rehearsal-r2")[1]
    assert "C-R next step: New next step." in section


def test_requests_to_streams_of_any_letter_are_listed(status, repo, capsys):
    _commit_note(
        repo,
        "sprint/p-s1-made-up",
        "P-S1",
        _note("P-S1", "Made-up tools.", ["- C-R: a made-up key name.", "- R-S1: a made-up step name."]),
    )
    _git(repo, "switch", "-q", "main")
    assert status.main(["--no-fetch"], repo=repo) == 0
    out = capsys.readouterr().out
    assert "P-S1 next step: Made-up tools." in out
    assert "P-S1 -> C-R: - C-R: a made-up key name." in out
    assert "P-S1 -> R-S1: - R-S1: a made-up step name." in out
    tail = out.split("requests by the stream they are addressed to:")[1]
    assert "  R-S1:\n    from P-S1: - R-S1: a made-up step name." in tail


def test_the_owner_is_the_newest_branch_that_holds_the_note(status, repo, capsys):
    # a newer branch with the stream's name, but without its note
    _git(repo, "switch", "-q", "-c", "sprint/c-r-rehearsal-r3", "main")
    (repo / "made_up.txt").write_text("no note here\n", encoding="utf-8")
    _git(repo, "add", "made_up.txt")
    later = {**os.environ, "GIT_AUTHOR_DATE": "2099-01-01T00:00:00Z", "GIT_COMMITTER_DATE": "2099-01-01T00:00:00Z"}
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false", "commit", "-q", "-m", "no note"],
        cwd=repo, env=later, capture_output=True, check=True, timeout=60,
    )
    _git(repo, "push", "-q", "origin", "sprint/c-r-rehearsal-r3")
    _git(repo, "switch", "-q", "main")
    assert status.main(["--no-fetch"], repo=repo) == 0
    out = capsys.readouterr().out
    assert "origin/sprint/c-r-rehearsal-r3  " in out
    assert "C-R next step: New next step." in out.split("origin/sprint/c-r-rehearsal-r2")[1].split("origin/sprint/c-r-rehearsal-r3")[0]


def test_requests_to_the_custodian_are_listed(status, repo, capsys):
    _commit_note(repo, "sprint/q-s1-made-up", "Q-S1", _note("Q-S1", "Made-up step.", ["- To the custodian: a made-up question."]))
    _git(repo, "switch", "-q", "main")
    assert status.main(["--no-fetch"], repo=repo) == 0
    out = capsys.readouterr().out
    assert "Q-S1 -> custodian: - To the custodian: a made-up question." in out
    tail = out.split("requests by the stream they are addressed to:")[1]
    assert "  custodian:\n    from Q-S1: - To the custodian: a made-up question." in tail


def test_run_prints_the_stage_lines(status, repo, tmp_path, capsys):
    run = tmp_path / "runs" / "c_made_up"
    run.mkdir(parents=True)
    lines = [
        {"stage": "checks", "start": "t0", "end": "t1", "exit_code": 0, "deadline_s": 300.0, "timed_out": False},
        {"stage": "fork", "start": "t1", "end": "t2", "exit_code": None, "deadline_s": 2700.0, "timed_out": True},
    ]
    (run / "status.jsonl").write_text("".join(json.dumps(x) + "\n" for x in lines), encoding="utf-8")
    assert status.main(["--no-fetch", "--run", str(run)], repo=repo) == 0
    out = capsys.readouterr().out
    assert "checks   t0 -> t1  exit 0  deadline 300.0 s" in out
    assert "fork     t1 -> t2  exit None  deadline 2700.0 s  TIMED OUT" in out


def test_run_shows_a_stage_that_one_ctrl_c_ended(status, repo, tmp_path, capsys):
    """Amendment 81, 81.2, item 1: the chain marks such a line "interrupted", or accept's
    line "reviewer_interrupted" when the reviewer was ended."""
    run = tmp_path / "runs" / "c_made_up"
    run.mkdir(parents=True)
    lines = [
        {"stage": "loop", "start": "t0", "end": "t1", "exit_code": 1, "deadline_s": 5400.0, "timed_out": False, "interrupted": True},
        {"stage": "accept", "start": "t1", "end": "t2", "exit_code": 0, "deadline_s": 1800.0, "timed_out": False, "reviewer_exit": 1, "reviewer_interrupted": True},
    ]
    (run / "status.jsonl").write_text("".join(json.dumps(x) + "\n" for x in lines), encoding="utf-8")
    assert status.main(["--no-fetch", "--run", str(run)], repo=repo) == 0
    out = capsys.readouterr().out
    assert "loop     t0 -> t1  exit 1  deadline 5400.0 s  INTERRUPTED (Ctrl+C)" in out
    assert "accept   t1 -> t2  exit 0  deadline 1800.0 s  REVIEWER INTERRUPTED (Ctrl+C)" in out


def test_run_shows_the_stop_record_and_an_exit_0_that_one_ctrl_c_met(status, repo, tmp_path, capsys, monkeypatch):
    """Amendment 94, 94.3, item 3: a stage that one Ctrl+C met may show exit 0 (on Windows the
    chain hears the interrupt only once its child has ended); the run view says that it
    stopped, and shows the stage and class of stop_record_public.json. It never reads
    stop_record.json, which a test's watcher may not read before Haochen's classification
    (START_PROMPTS.md); it only names it."""
    run = tmp_path / "runs" / "c_made_up"
    run.mkdir(parents=True)
    line = {"stage": "loop", "start": "t0", "end": "t1", "exit_code": 0, "deadline_s": 5400.0, "timed_out": False, "interrupted": True}
    (run / "status.jsonl").write_text(json.dumps(line) + "\n", encoding="utf-8")
    public = {"stage": "loop", "error_class": "interrupted", "code_file": "tools/sprint/run_case.py", "line": None}
    (run / "stop_record_public.json").write_text(json.dumps(public), encoding="utf-8")
    assert status.main(["--no-fetch", "--run", str(run)], repo=repo) == 0
    out = capsys.readouterr().out
    assert "exit 0  deadline 5400.0 s  INTERRUPTED (Ctrl+C)  (exit 0 was the child's own as the interrupt came: the stage stopped, it did not pass)" in out
    assert "  stop record: stage loop, class interrupted" in out.splitlines()
    full = {"stage": "private_stage", "error_class": "private_class", "note": "private_note"}
    (run / "stop_record.json").write_text(json.dumps(full), encoding="utf-8")
    read: list[str] = []
    real_read = Path.read_text

    def read_text(self, *args, **kwargs):
        read.append(self.name)
        return real_read(self, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", read_text)
    assert status.main(["--no-fetch", "--run", str(run)], repo=repo) == 0
    out = capsys.readouterr().out
    assert "  stop record: stage loop, class interrupted" in out.splitlines()
    assert "private_" not in out
    (run / "stop_record_public.json").write_text("", encoding="utf-8")  # cut, or written right now
    assert status.main(["--no-fetch", "--run", str(run)], repo=repo) == 0
    out = capsys.readouterr().out
    assert "stop record: stop_record_public.json stands but cannot be read (written right now, or cut)" in out
    assert "private_" not in out
    (run / "stop_record_public.json").unlink()
    assert status.main(["--no-fetch", "--run", str(run)], repo=repo) == 0
    out = capsys.readouterr().out
    assert "stop record: stop_record.json only, not read here (no stop_record_public.json)" in out
    assert "private_" not in out
    (run / "stop_record.json").unlink()
    assert status.main(["--no-fetch", "--run", str(run)], repo=repo) == 0
    assert "stop record: none" in capsys.readouterr().out
    assert "stop_record_public.json" in read and "stop_record.json" not in read


def test_it_writes_nothing(status, repo, tmp_path, capsys):
    before = _tree(repo)
    run = tmp_path / "runs" / "c_made_up"
    run.mkdir(parents=True)
    (run / "status.jsonl").write_text("", encoding="utf-8")
    run_before = _tree(run)
    assert status.main(["--run", str(run)], repo=repo) == 0
    assert _tree(repo) == before
    assert _tree(run) == run_before
    assert _git(repo, "status", "--porcelain") == ""


def test_refusals(status, repo, tmp_path, capsys):
    assert status.main(["--no-fetch", "--run", str(tmp_path / "nowhere")], repo=repo) == 2
    plain = tmp_path / "not_a_repo"
    plain.mkdir()
    assert status.main(["--no-fetch"], repo=plain) == 2


def test_help_names_its_flags_and_exit_codes():
    done = subprocess.run([sys.executable, str(SCRIPT), "--help"], capture_output=True, check=True, timeout=60, cwd=ROOT)
    text = done.stdout.decode("utf-8", "replace")
    for item in ("--no-fetch", "--remote", "--run", "status.jsonl", "Next step", "Exit codes: 0 done; 2"):
        assert item in text, item


def test_run_says_whether_the_folder_is_an_attempt(status, repo, tmp_path, capsys):
    """Amendment 96, 96.6, item 1: the key attempt of level.json; and a start line with no
    end line after it (an exit 1 before any stage, or a command still running), which needs
    no status.jsonl."""
    run = tmp_path / "runs" / "c_made_up"
    run.mkdir(parents=True)
    log = [{"utc": "t0", "event": "start", "pid": 1, "kind": "development", "case": "madeup", "search_only": False}]

    def write_log():
        (run / "run_case_log.jsonl").write_text("".join(json.dumps(x) + "\n" for x in log), encoding="utf-8")

    write_log()
    assert status.main(["--no-fetch", "--run", str(run)], repo=repo) == 0
    out = capsys.readouterr().out
    assert "the last start line of run_case_log.jsonl has no end line after it" in out
    assert "which counts as an attempt" in out
    log.append({"utc": "t1", "event": "end", "exit": 2})
    write_log()  # an end line written before the key attempt existed: level.json's verdict
    attempt = {"counts": False, "why": "a refusal (exit 2) before any HYSYS stage had started HYSYS (F12)"}
    (run / "level.json").write_text(json.dumps({"format": "c-r-level-1", "level": None, "attempt": attempt}), encoding="utf-8")
    assert status.main(["--no-fetch", "--run", str(run)], repo=repo) == 0
    assert "attempt: does not count (a refusal (exit 2) before any HYSYS stage had started HYSYS (F12); from level.json)" in capsys.readouterr().out
    log[-1] = {"utc": "t1", "event": "end", "exit": None, "interrupted": "records", "attempt": {"counts": True, "why": "an interrupt (Ctrl+C) at records (96.6, item 1)"}}
    write_log()  # the end line's verdict comes first: a Ctrl+C after level.json was written
    assert status.main(["--no-fetch", "--run", str(run)], repo=repo) == 0
    assert "attempt: counts (an interrupt (Ctrl+C) at records (96.6, item 1); from the end line)" in capsys.readouterr().out
    log.append({"utc": "t2", "event": "start", "pid": 2, "kind": "test", "case": "madeup", "search_only": True})
    write_log()  # a second command, still running or ended without its records
    assert status.main(["--no-fetch", "--run", str(run)], repo=repo) == 0
    assert "has no end line after it" in capsys.readouterr().out
    (run / "run_case_log.jsonl").unlink()
    (run / "level.json").write_text(json.dumps({"format": "c-r-level-1", "level": "L2"}), encoding="utf-8")
    (run / "status.jsonl").write_text("", encoding="utf-8")
    assert status.main(["--no-fetch", "--run", str(run)], repo=repo) == 0
    assert "attempt: no verdict" in capsys.readouterr().out  # a folder written before 96.6, item 1


def test_run_says_that_a_search_only_line_leaves_the_folder_one_attempt(status, repo, tmp_path, capsys):
    """Amendment 117, 117.6, item 3 (i): a --search-only line whose start line has no end line
    after it (it still runs, or it ended without its records): the folder counts as one
    attempt, the attempt's (a search command adds none: 111.5, item 1)."""
    run = tmp_path / "runs" / "c_made_up"
    run.mkdir(parents=True)
    lines = [
        {"utc": "t0", "event": "start", "pid": 1, "kind": "test", "case": "madeup", "search_only": False},
        {"utc": "t1", "event": "end", "exit": 0, "attempt": {"counts": True, "why": "exit 0: the run ended"}},
        {"utc": "t2", "event": "start", "pid": 2, "kind": "test", "case": "madeup", "search_only": True},
    ]
    (run / "run_case_log.jsonl").write_text("".join(json.dumps(x) + "\n" for x in lines), encoding="utf-8")
    assert status.main(["--no-fetch", "--run", str(run)], repo=repo) == 0
    out = capsys.readouterr().out
    assert "a --search-only line, has no end line after it" in out and "the folder counts as one attempt" in out
    assert "which counts as an attempt" not in out and "FLAG" not in out


def test_run_flags_a_folder_where_a_later_command_is_no_search_only_line(status, repo, tmp_path, capsys):
    """Amendment 117, 117.6, item 2 (d): one command per folder. A start line after the first
    that is not a --search-only line is flagged, with its place among the start lines and its
    process id; the later lines of a base-case attempt's folder, its --search-only command
    and its retries, are not."""
    run = tmp_path / "runs" / "c_made_up"
    run.mkdir(parents=True)
    start = {"utc": "t0", "event": "start", "pid": 11, "kind": "test", "case": "madeup", "search_only": False}
    end = {"utc": "t1", "event": "end", "exit": 0}

    def shown(*lines) -> str:
        (run / "run_case_log.jsonl").write_text("".join(json.dumps(x) + "\n" for x in lines), encoding="utf-8")
        assert status.main(["--no-fetch", "--run", str(run)], repo=repo) == 0
        return capsys.readouterr().out

    assert "FLAG" not in shown(start, end)
    assert "FLAG" not in shown(start, end, {**start, "pid": 12, "search_only": True}, end, {**start, "pid": 13, "search_only": True}, end)
    out = shown(start, end, {**start, "pid": 12}, end)
    assert (
        "  FLAG: run_case_log.jsonl holds 2 start lines, and a later one is not a --search-only line (start line 2, "
        "process id 12): more than one command wrote into this folder (one command per folder: amendment 117, 117.6, "
        "item 2 (d))"
    ) in out.splitlines()
    assert "(start line 2, process id 12)" in shown(start, {**start, "pid": 12})  # two at once, neither ended
    out = shown(start, end, {**start, "pid": 12, "search_only": True}, end, {**start, "pid": 13, "search_only": None})
    assert "(start line 3, process id 13)" in out
