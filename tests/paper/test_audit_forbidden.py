"""Stand-in tests of the anti-pre-feed audit (tools/paper/audit_forbidden.py).

Every entry below is made up for this test; none is a value of any case. No HYSYS, no
model call; the git repositories are throwaway folders under pytest's tmp_path.
"""

from __future__ import annotations

import subprocess
import zipfile
from pathlib import Path

import pytest

from tools.paper import audit_forbidden as audit

# Made-up entries; their line numbers in the list file are 2, 3 and 5.
E1, E2, E3 = "zq-7731.25", "Fictium Oxide", "kx_404_Q"
LIST_TEXT = f"\n{E1}\n   {E2}  \n\n{E3}\n"
LINE = {E1: 2, E2: 3, E3: 5}


def _no_entry_in(text: str) -> None:
    folded = text.casefold()
    for entry in (E1, E2, E3):
        assert entry.casefold() not in folded, "an entry reached the output"


def _run(capsys, *argv: str) -> tuple[int, str, str]:
    code = audit.main(list(argv))
    out, err = capsys.readouterr()
    _no_entry_in(out + err)
    return code, out, err


@pytest.fixture
def place(tmp_path, monkeypatch):
    outside = tmp_path / "outside"
    outside.mkdir()
    listing = outside / "forbidden.txt"
    listing.write_text(LIST_TEXT, encoding="utf-8")
    repo = tmp_path / "repo"
    (repo / "docs").mkdir(parents=True)
    monkeypatch.chdir(repo)
    return listing, repo


def _git(repo: Path, *args: str) -> str:
    done = subprocess.run(
        [
            "git",
            "-c", "user.name=stand-in",
            "-c", "user.email=stand-in@example.invalid",
            "-c", "commit.gpgsign=false",
            "-c", "core.autocrlf=false",
            "-C", str(repo),
            *args,
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    return done.stdout


def test_hits_are_printed_by_place_and_entry_number_never_the_entry(place, capsys):
    listing, repo = place
    (repo / "docs" / "a.md").write_text(f"one\ntwo\nthe value {E1} here\n", encoding="utf-8")
    (repo / "docs" / "b.txt").write_text("nothing to see\n", encoding="utf-8")
    (repo / "notes").mkdir()
    (repo / "notes" / "c.txt").write_text(f"{E2.upper()} first\n", encoding="utf-8")
    code, out, _ = _run(capsys, "--list", str(listing), "docs", "notes")
    assert code == audit.EXIT_HITS
    assert f"{Path('docs/a.md')}:3: entry {LINE[E1]}" in out
    assert f"{Path('notes/c.txt')}:1: entry {LINE[E2]}" in out  # case ignored by default
    assert "2 hit(s) in 2 file(s); 3 file(s) searched" in out
    assert "3 entries" in out


def test_a_clean_tree_exits_0_and_prints_the_list_hash(place, capsys):
    listing, repo = place
    (repo / "docs" / "a.md").write_text("nothing forbidden\n", encoding="utf-8")
    code, out, _ = _run(capsys, "--list", str(listing), "docs")
    assert code == audit.EXIT_CLEAN
    import hashlib

    assert hashlib.sha256(listing.read_bytes()).hexdigest() in out


def test_case_sensitive_finds_only_the_exact_spelling(place, capsys):
    listing, repo = place
    (repo / "docs" / "a.md").write_text(f"{E2.upper()}\n", encoding="utf-8")
    code, _, _ = _run(capsys, "--list", str(listing), "docs", "--case-sensitive")
    assert code == audit.EXIT_CLEAN
    (repo / "docs" / "b.md").write_text(f"x\n{E2}\n", encoding="utf-8")
    code, out, _ = _run(capsys, "--list", str(listing), "docs", "--case-sensitive")
    assert code == audit.EXIT_HITS
    assert f"{Path('docs/b.md')}:2: entry {LINE[E2]}" in out


def test_binary_files_are_skipped_and_zip_members_are_searched(place, capsys):
    listing, repo = place
    (repo / "docs" / "blob.bin").write_bytes(b"\x00\x01" + E1.encode() + b"\x00")
    with zipfile.ZipFile(repo / "docs" / "book.xlsx", "w") as archive:
        archive.writestr("xl/sharedStrings.xml", f"<sst>\n<si><t>{E3}</t></si>\n</sst>\n")
        archive.writestr("xl/media/image1.png", b"\x89PNG\x00\x00")
    code, out, _ = _run(capsys, "--list", str(listing), "docs", "--verbose")
    assert code == audit.EXIT_HITS
    assert f"{Path('docs/book.xlsx')}[xl/sharedStrings.xml]:2: entry {LINE[E3]}" in out
    assert f"binary, not searched: {Path('docs/blob.bin')}" in out
    assert "2 binary file(s) skipped" in out  # the .bin and the zip's image member
    assert "blob.bin:" not in out  # no hit in the binary file


def test_utf16_and_cp1252_files_are_read(place, capsys):
    listing, repo = place
    (repo / "docs" / "wide.txt").write_bytes(f"a\r\nb\r\n{E1}\r\n".encode("utf-16"))
    (repo / "docs" / "legacy.txt").write_bytes(f"caf\xe9\n{E3}\n".encode("cp1252"))
    code, out, _ = _run(capsys, "--list", str(listing), "docs")
    assert code == audit.EXIT_HITS
    assert f"{Path('docs/wide.txt')}:3: entry {LINE[E1]}" in out
    assert f"{Path('docs/legacy.txt')}:2: entry {LINE[E3]}" in out
    assert "1 not UTF-8 (searched as UTF-8 and cp1252)" in out


def test_names_are_searched_and_masked_in_every_printed_path(place, capsys):
    listing, repo = place
    folder = repo / "docs" / f"run_{E3}"
    folder.mkdir()
    (folder / "note.md").write_text(f"x {E1}\n", encoding="utf-8")
    code, out, _ = _run(capsys, "--list", str(listing), "docs")
    assert code == audit.EXIT_HITS
    masked = Path("docs/run_***/note.md")
    assert f"{masked}: (in the name): entry {LINE[E3]}" in out
    assert f"{masked}:1: entry {LINE[E1]}" in out


def test_refusals_exit_2_and_name_no_entry(place, capsys):
    listing, repo = place
    (repo / "docs" / "a.md").write_text("x\n", encoding="utf-8")
    inner = repo / "docs" / "forbidden.txt"
    inner.write_text(LIST_TEXT, encoding="utf-8")
    code, _, err = _run(capsys, "--list", str(inner), "docs")
    assert code == audit.EXIT_REFUSED and "inside the searched path" in err
    code, _, err = _run(capsys, "--list", str(listing), "docs", "--repo", str(listing.parent))
    assert code == audit.EXIT_REFUSED and "inside the repository" in err
    code, _, err = _run(capsys, "--list", str(listing), "no_such_folder")
    assert code == audit.EXIT_REFUSED and "does not exist" in err
    empty = listing.parent / "empty.txt"
    empty.write_text("\n  \n", encoding="utf-8")
    code, _, err = _run(capsys, "--list", str(empty), "docs")
    assert code == audit.EXIT_REFUSED and "holds no entry" in err
    code, _, err = _run(capsys, "--list", str(listing.parent / "absent.txt"), "docs")
    assert code == audit.EXIT_REFUSED


def test_a_short_entry_is_warned_by_its_line_number(tmp_path, monkeypatch, capsys):
    listing = tmp_path / "list.txt"
    listing.write_text("qz\n", encoding="utf-8")
    (tmp_path / "work").mkdir()
    (tmp_path / "work" / "a.txt").write_text("nothing\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path / "work")
    code = audit.main(["--list", str(listing), "."])
    out, err = capsys.readouterr()
    assert code == audit.EXIT_CLEAN
    assert "warning: entry 1 is shorter than 3 characters" in err
    assert "qz" not in out + err


def test_ref_mode_reads_a_commit_without_a_checkout(place, capsys):
    listing, repo = place
    _git(repo, "init", "-q")
    note = repo / "docs" / "progress.md"
    note.write_text(f"# note\nline\nhere {E2}\n", encoding="utf-8")
    _git(repo, "add", "docs/progress.md")
    _git(repo, "commit", "-q", "-m", "first")
    note.write_text("# note\nline\nclean now\n", encoding="utf-8")  # not committed
    code, out, _ = _run(capsys, "--list", str(listing), "docs", "--ref", "HEAD", "--repo", str(repo))
    assert code == audit.EXIT_HITS
    assert f"HEAD:docs/progress.md:3: entry {LINE[E2]}" in out
    code, _, _ = _run(capsys, "--list", str(listing), "docs")  # the working tree is clean
    assert code == audit.EXIT_CLEAN
    code, _, err = _run(
        capsys, "--list", str(listing), "nothing_here", "--ref", "HEAD", "--repo", str(repo)
    )
    assert code == audit.EXIT_REFUSED and "no file under the given paths" in err


def test_diff_mode_reports_added_lines_at_their_new_line_numbers(place, capsys):
    listing, repo = place
    _git(repo, "init", "-q")
    text = repo / "docs" / "plan.md"
    text.write_text(f"l1\nl2\nold {E3}\nl4\nl5\n", encoding="utf-8")
    _git(repo, "add", "docs/plan.md")
    _git(repo, "commit", "-q", "-m", "v1")
    # v2: line 3 (with E3) removed; two lines added, one of them looks like a header
    text.write_text(f"l1\nl2\nl4\n++ not a header\nnew {E1}\nl5\n", encoding="utf-8")
    (repo / "docs" / f"{E2}.md").write_text("plain\n", encoding="utf-8")
    _git(repo, "add", "docs")
    _git(repo, "commit", "-q", "-m", "v2")
    code, out, _ = _run(
        capsys, "--list", str(listing), "docs", "--diff", "HEAD~1..HEAD", "--repo", str(repo)
    )
    assert code == audit.EXIT_HITS
    assert f"docs/plan.md:5: entry {LINE[E1]} (added in HEAD~1..HEAD)" in out
    assert f"docs/***.md: (in the name): entry {LINE[E2]} (named in HEAD~1..HEAD)" in out
    assert "removed" not in out
    code, out, _ = _run(
        capsys,
        "--list", str(listing), "docs",
        "--diff", "HEAD~1..HEAD", "--include-removed", "--repo", str(repo),
    )
    assert f"docs/plan.md:3: entry {LINE[E3]} (removed in HEAD~1..HEAD; still in the history)" in out


def test_the_matcher_finds_each_entry_once_per_line():
    entries = [audit.Entry(1, "ab-1"), audit.Entry(4, "AB-1 X")]
    matcher = audit.Matcher(entries, case_sensitive=False)
    assert matcher.in_text("x ab-1 ab-1\nno\nAB-1 x y\n") == [(1, 1), (3, 1), (3, 4)]
    assert matcher.mask("dir/ab-1_AB-1/f") == "dir/***_***/f"
    assert audit.Matcher(entries, case_sensitive=True).in_text("AB-1\n") == []


# -- the review's findings (2 Dec) ----------------------------------------------------------------

E4 = "Zéphyr-9"
"""A made-up entry with a letter outside ASCII."""


def test_diff_mode_searches_what_git_shows_no_lines_of(place, capsys):
    listing, repo = place
    listing.write_text(LIST_TEXT, encoding="utf-8")
    _git(repo, "init", "-q")
    (repo / "docs" / "keep.md").write_text("start\n", encoding="utf-8")
    _git(repo, "add", "docs")
    _git(repo, "commit", "-q", "-m", "v1")
    (repo / "docs" / "wide_note.md").write_bytes(f"one\r\ntwo {E1}\r\n".encode("utf-16"))
    with zipfile.ZipFile(repo / "docs" / "book.xlsx", "w") as archive:
        archive.writestr("xl/sharedStrings.xml", f"<sst><si><t>{E3}</t></si></sst>")
    (repo / "docs" / f"{E2}.bin").write_bytes(b"\x00\x01\x02")
    (repo / "docs" / f"empty_{E3}.txt").write_bytes(b"")
    _git(repo, "add", "docs")
    _git(repo, "commit", "-q", "-m", "v2")
    code, out, _ = _run(capsys, "--list", str(listing), "docs", "--diff", "HEAD~1..HEAD", "--repo", str(repo))
    assert code == audit.EXIT_HITS
    assert f"docs/wide_note.md:2: entry {LINE[E1]} (added in HEAD~1..HEAD; git shows no lines" in out
    assert f"docs/book.xlsx[xl/sharedStrings.xml]:1: entry {LINE[E3]}" in out
    assert f"docs/***.bin: (in the name): entry {LINE[E2]} (named in HEAD~1..HEAD)" in out
    assert f"docs/empty_***.txt: (in the name): entry {LINE[E3]} (named in HEAD~1..HEAD)" in out


def test_bytes_that_are_not_utf8_are_searched_in_both_readings(tmp_path, monkeypatch, capsys):
    outside = tmp_path / "outside"
    outside.mkdir()
    listing = outside / "list.txt"
    listing.write_text(f"{E4}\n", encoding="utf-8")
    repo = tmp_path / "repo"
    (repo / "docs").mkdir(parents=True)
    monkeypatch.chdir(repo)
    # UTF-8 text with one stray byte: the entry is still found
    (repo / "docs" / "mixed.md").write_bytes(b"x \xff y\n" + f"the {E4} here\n".encode("utf-8"))
    code = audit.main(["--list", str(listing), "docs"])
    out, err = capsys.readouterr()
    assert code == audit.EXIT_HITS and f"{audit.Path('docs/mixed.md')}:2: entry 1" in out
    assert E4.casefold() not in (out + err).casefold()
    # a cp1252 file added in a diff
    _git(repo, "init", "-q")
    (repo / "docs" / "mixed.md").unlink()
    (repo / "docs" / "a.md").write_text("start\n", encoding="utf-8")
    _git(repo, "add", "docs")
    _git(repo, "commit", "-q", "-m", "v1")
    (repo / "docs" / "legacy.txt").write_bytes(f"line\n{E4}\n".encode("cp1252"))
    _git(repo, "add", "docs")
    _git(repo, "commit", "-q", "-m", "v2")
    code = audit.main(["--list", str(listing), "docs", "--diff", "HEAD~1..HEAD", "--repo", str(repo)])
    out, err = capsys.readouterr()
    assert code == audit.EXIT_HITS and "docs/legacy.txt:2: entry 1 (added in HEAD~1..HEAD)" in out
    assert E4.casefold() not in (out + err).casefold()


def test_every_printed_path_and_refusal_is_masked_whatever_the_case(place, capsys):
    listing, repo = place
    folder = repo / "docs" / f"run_{E3.upper()}"
    folder.mkdir()
    (folder / "note.md").write_text(f"{E1}\n", encoding="utf-8")
    code, out, _ = _run(capsys, "--list", str(listing), "docs", "--case-sensitive")
    assert code == audit.EXIT_HITS and f"{Path('docs/run_***/note.md')}:1: entry {LINE[E1]}" in out
    code, _, err = _run(capsys, "--list", str(listing), f"docs/{E2}_missing")
    assert code == audit.EXIT_REFUSED and "does not exist" in err and "***" in err


def test_an_unreadable_folder_or_an_unexpected_error_cannot_pass(place, capsys, monkeypatch):
    listing, repo = place
    (repo / "docs" / "a.md").write_text("clean\n", encoding="utf-8")
    real_walk = audit.os.walk

    def walk(top, onerror=None, **kwargs):
        if onerror is not None:
            error = PermissionError("denied")
            error.filename = str(repo / "docs" / "locked")
            onerror(error)
        yield from real_walk(top, **kwargs)

    monkeypatch.setattr(audit.os, "walk", walk)
    code, out, err = _run(capsys, "--list", str(listing), "docs")
    assert code == audit.EXIT_REFUSED and "could not be read, not searched" in err
    assert "1 folder(s) not readable" in out
    monkeypatch.setattr(audit.os, "walk", real_walk)

    def broken(*args, **kwargs):
        raise RuntimeError(f"boom near {E1}")

    monkeypatch.setattr(audit, "audit_tree", broken)
    code, _, err = _run(capsys, "--list", str(listing), "docs")
    assert code == audit.EXIT_REFUSED and "unexpected RuntimeError: boom near ***" in err
