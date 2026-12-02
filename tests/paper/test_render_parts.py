"""Stand-in tests of the renderer of PARTS.md (tools/paper/render_parts.py).

A made-up PARTS table in a throwaway git repository under tmp_path. No HYSYS, no model call.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from tools.paper import render_parts as rp


def _git(repo: Path, *args: str) -> str:
    done = subprocess.run(
        ["git", "-c", "user.name=stand-in", "-c", "user.email=stand-in@example.invalid",
         "-c", "commit.gpgsign=false", "-c", "core.autocrlf=false", "-C", str(repo), *args],
        capture_output=True, text=True, check=True,
    )
    return done.stdout.strip()


TABLE = """\
# PARTS (made up)

## 3 The table

| Part | Owner | Status today | Evidence |
|---|---|---|---|
| X1 Made-up part | S-1 | built on stand-ins | S-1 at {good}; `docs/made_up/notes.md` |
| X2 Another — a dash | S-2 | not built | none |
| X3 Third | S-3 | passed alone | `runs/x_here`; `runs/x_absent`; deadbee0 |
| X4 Fourth | S-4 | built | `docs/made_up/absent.md`; `sprint/s-4-branch` |

## 5 Builds

| Built at | Commit | Heads merged |
|---|---|---|
| | | |
"""


@pytest.fixture
def repo(tmp_path):
    root = tmp_path / "repo"
    (root / "docs" / "made_up").mkdir(parents=True)
    _git(root, "init", "-q")
    (root / "docs" / "made_up" / "notes.md").write_text("made up\n", encoding="utf-8")
    _git(root, "add", "docs")
    _git(root, "commit", "-q", "-m", "first")
    good = _git(root, "rev-parse", "--short=7", "HEAD")
    (root / "docs" / "PARTS.md").write_bytes(TABLE.format(good=good).encode("utf-8"))
    _git(root, "add", "docs/PARTS.md")
    _git(root, "commit", "-q", "-m", "parts")
    runs = tmp_path / "machine"
    (runs / "runs" / "x_here").mkdir(parents=True)
    return root, runs, good


def test_every_evidence_entry_is_checked(repo, capsys):
    root, runs, good = repo
    code = rp.main(["--repo", str(root), "--parts", "docs/PARTS.md", "--runs-root", str(runs)])
    out = capsys.readouterr().out
    assert code == 1  # a missing commit and a missing repository path
    assert f"{good}: commit found" in out
    assert "`docs/made_up/notes.md`: found in the working tree" in out
    assert "`runs/x_here`: run folder found" in out
    assert "`runs/x_absent`: not on this machine" in out
    assert "deadbee0: COMMIT MISSING" in out
    assert "`docs/made_up/absent.md`: MISSING in the working tree" in out
    assert "`sprint/s-4-branch`: branch not found" in out
    assert "| X2 Another — a dash | S-2 | not built | none | nothing to check |" in out
    assert "## 5 Builds" in out


def test_a_ref_is_read_without_a_checkout(repo, capsys):
    root, runs, good = repo
    (root / "docs" / "PARTS.md").unlink()  # the working tree no longer holds it
    code = rp.main(["--repo", str(root), "--parts", "docs/PARTS.md", "--runs-root", str(runs), "--ref", "HEAD"])
    out = capsys.readouterr().out
    assert code == 1 and "`docs/made_up/notes.md`: found at HEAD" in out
    assert "X2 Another — a dash" in out  # git's output read as UTF-8, whatever the code page
    assert rp.main(["--repo", str(root), "--parts", "docs/PARTS.md", "--runs-root", str(runs)]) == 2


def test_nothing_is_written_into_the_repository(repo, tmp_path, capsys):
    root, runs, _ = repo
    assert rp.main(["--repo", str(root), "--parts", "docs/PARTS.md", "--out", str(root / "r.md")]) == 2
    assert not (root / "r.md").exists()
    assert rp.main(["--repo", str(root), "--parts", "docs/PARTS.md", "--runs-root", str(runs), "--out", str(tmp_path / "r.md")]) == 1
    assert (tmp_path / "r.md").read_text(encoding="utf-8").startswith("# PARTS.md rendered")
    capsys.readouterr()


def test_table_parsing():
    tables = rp.parse_tables("## A\n\n| a | b |\n|---|---|\n| 1 \\| x | 2 |\n\ntext\n")
    assert [t.heading for t in tables] == ["A"]
    assert tables[0].rows == [["1 | x", "2"]]


def test_a_commit_id_of_digits_only_is_checked_where_written_at(repo, capsys):
    root, runs, _ = repo
    found, ok = rp.check_entry("S-5 at 1234567; a date 20261130 alone", rp.Repo(root, None, runs))
    assert found == ["1234567: COMMIT MISSING"] and not ok
    capsys.readouterr()


def test_an_unreadable_parts_file_is_refused(repo, capsys):
    root, runs, _ = repo
    (root / "docs" / "PARTS.md").write_bytes(b"| a |\n|---|\n| \xff\xfe |\n")
    assert rp.main(["--repo", str(root), "--parts", "docs/PARTS.md", "--runs-root", str(runs)]) == 2
    assert "UnicodeDecodeError" in capsys.readouterr().err
