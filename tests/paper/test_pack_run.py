"""Stand-in tests of the packing tool (tools/paper/pack_run.py; the outside reviewer's R31).

A made-up run folder in a temporary folder; every name and byte is invented. No HYSYS, no model
call. The archives go to the temporary folder, outside the repository.
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

from tools.paper import pack_run as pr

SCRIPT = Path(pr.__file__)


def make_run(root: Path, name: str = "cs_made_up_1") -> Path:
    run = root / "runs" / name
    (run / "loop" / "r1").mkdir(parents=True)
    (run / "agents").mkdir()
    (run / "run_case_command.json").write_text('{"argv": ["--kind", "development"]}\n', encoding="utf-8")
    (run / "loop" / "r1" / "write_log.jsonl").write_text('{"seq": 1}\n{"seq": 2}\n', encoding="utf-8")
    (run / "loop" / "r1" / "built.hsc").write_bytes(bytes(range(256)) * 64)
    (run / "agents" / "llm_calls.jsonl").write_text("", encoding="utf-8")  # an empty file is listed too
    return run


def _snapshot(folder: Path) -> dict[str, str]:
    return {p.relative_to(folder).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in folder.rglob("*") if p.is_file()}


def test_a_folder_is_listed_and_packed_and_the_archive_checks_equal(tmp_path, capsys):
    run = make_run(tmp_path)
    before = _snapshot(run)
    listing = tmp_path / "notes" / "X_cs_made_up_1_sha256.json"
    assert pr.main([str(run), "--list", str(listing), "--archive-dir", str(tmp_path / "store")]) == pr.EXIT_DONE
    assert _snapshot(run) == before  # the run folder is read, never written
    record = json.loads(listing.read_text(encoding="utf-8"))
    assert record["format"] == "s2s-run-folder-sha256-1" and record["hsc"] == "whole" and record["left_out"] == []
    assert record["files"] == before and set(record["bytes"]) == set(before)
    assert record["bytes"]["loop/r1/built.hsc"] == 256 * 64 and record["bytes"]["agents/llm_calls.jsonl"] == 0
    archive = tmp_path / "store" / "cs_made_up_1.zip"
    assert record["archive"] == {
        "name": "cs_made_up_1.zip",
        "sha256": hashlib.sha256(archive.read_bytes()).hexdigest(),
        "bytes": archive.stat().st_size,
        "members": 4,
    }
    with zipfile.ZipFile(archive) as book:
        assert [i.filename for i in book.infolist()] == sorted(before)
        assert {i.date_time for i in book.infolist()} == {pr.FIXED_TIME}
    capsys.readouterr()
    assert pr.main(["--check", str(listing), "--archive", str(archive)]) == pr.EXIT_DONE
    assert "EQUAL: 4 file(s) in the list, 0 difference(s)" in capsys.readouterr().out
    assert pr.main(["--check", str(listing), "--run-folder", str(run)]) == pr.EXIT_DONE
    # the same folder gives the same archive bytes
    assert pr.main([str(run), "--list", str(tmp_path / "second.json"), "--archive-dir", str(tmp_path / "store2")]) == pr.EXIT_DONE
    second = json.loads((tmp_path / "second.json").read_text(encoding="utf-8"))
    assert second["archive"]["sha256"] == record["archive"]["sha256"]


def test_hash_only_cases_and_the_list_alone(tmp_path, capsys):
    run = make_run(tmp_path)
    listing = tmp_path / "list.json"
    assert pr.main([str(run), "--list", str(listing), "--archive-dir", str(tmp_path / "store"), "--hsc", "hash-only"]) == 0
    record = json.loads(listing.read_text(encoding="utf-8"))
    assert record["left_out"] == [{"path": "loop/r1/built.hsc", "reason": "a HYSYS case or its backup, kept by hash and size only (--hsc hash-only)"}]
    assert "loop/r1/built.hsc" in record["files"] and record["archive"]["members"] == 3
    with zipfile.ZipFile(tmp_path / "store" / "cs_made_up_1.zip") as book:
        assert "loop/r1/built.hsc" not in book.namelist()
    assert pr.main(["--check", str(listing), "--archive", str(tmp_path / "store" / "cs_made_up_1.zip")]) == 0
    alone = tmp_path / "alone.json"
    assert pr.main([str(run), "--list", str(alone)]) == 0
    assert json.loads(alone.read_text(encoding="utf-8"))["archive"] is None
    assert "no archive" in capsys.readouterr().out


def test_check_finds_every_kind_of_difference(tmp_path, capsys):
    run = make_run(tmp_path)
    listing = tmp_path / "list.json"
    pr.main([str(run), "--list", str(listing), "--archive-dir", str(tmp_path / "store")])
    archive = tmp_path / "store" / "cs_made_up_1.zip"
    # an archive with one member changed and one added, and one missing
    forged = tmp_path / "forged.zip"
    with zipfile.ZipFile(archive) as book, zipfile.ZipFile(forged, "w") as out:
        for name in book.namelist():
            if name == "agents/llm_calls.jsonl":
                continue
            data = b'{"seq": 9}\n' if name == "loop/r1/write_log.jsonl" else book.read(name)
            out.writestr(name, data)
        out.writestr("extra.txt", "x")
    capsys.readouterr()
    assert pr.main(["--check", str(listing), "--archive", str(forged)]) == pr.EXIT_DIFFERENT
    text = capsys.readouterr().out
    assert "the archive hashes to" in text
    assert "loop/r1/write_log.jsonl: SHA-256" in text
    assert "extra.txt: in the archive, not in the list" in text
    assert "agents/llm_calls.jsonl: in the list, not in the archive" in text
    # the folder changed after it was listed
    (run / "loop" / "r1" / "write_log.jsonl").write_text('{"seq": 1}\n', encoding="utf-8")
    (run / "late.json").write_text("{}", encoding="utf-8")
    assert pr.main(["--check", str(listing), "--run-folder", str(run)]) == pr.EXIT_DIFFERENT
    text = capsys.readouterr().out
    assert "late.json: in the folder, not in the list" in text and "loop/r1/write_log.jsonl: SHA-256" in text


def test_a_list_in_r_s1s_format_is_read(tmp_path, capsys):
    run = make_run(tmp_path)
    files = {p.relative_to(run).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in run.rglob("*") if p.is_file()}
    listing = tmp_path / "r_s1.json"
    listing.write_text(json.dumps({"format": "r-s1-run-folder-sha256-1", "run_folder": str(run), "files": files}), encoding="utf-8")
    assert pr.main(["--check", str(listing), "--run-folder", str(run)]) == pr.EXIT_DONE
    listing.write_text(json.dumps({"format": "other", "files": files}), encoding="utf-8")
    assert pr.main(["--check", str(listing), "--run-folder", str(run)]) == pr.EXIT_REFUSED
    capsys.readouterr()


def test_folders_that_are_never_packed_are_refused(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(pr, "_protected_names", lambda: {"oracle_zork.hsc"})
    store = tmp_path / "store"
    cases = {
        "a test attempt on machine B": make_run(tmp_path / "b", "new_test_1_attempt1"),
        "a test attempt on machine C": make_run(tmp_path / "c", "c_test2_a1"),
        "test inputs": make_run(tmp_path / "test sets" / "t1", "case"),
    }
    key = make_run(tmp_path / "k")
    (key / ".env").write_text("made-up", encoding="utf-8")
    cases["a key file"] = key
    oracle = make_run(tmp_path / "o")
    (oracle / "loop" / "ORACLE_ZORK.hsc").write_bytes(b"made-up")
    cases["a protected case"] = oracle
    for what, run in cases.items():
        listing = tmp_path / f"{len(what)}_{what.replace(' ', '_')}.json"
        assert pr.main([str(run), "--list", str(listing), "--archive-dir", str(store)]) == pr.EXIT_REFUSED, what
        assert not listing.exists() and not store.exists(), what
    err = capsys.readouterr().err
    assert "a test's run folder" in err and "test inputs" in err and ".env" in err and "protected oracle case" in err


def test_places_that_are_refused_and_nothing_overwritten(tmp_path, capsys):
    run = make_run(tmp_path)
    listing = tmp_path / "list.json"
    assert pr.main([str(run), "--list", str(listing), "--archive-dir", str(pr.REPO / "logs" / "never_made")]) == pr.EXIT_REFUSED
    assert not (pr.REPO / "logs" / "never_made").exists()
    assert pr.main([str(run), "--list", str(listing), "--archive-dir", str(run / "pack")]) == pr.EXIT_REFUSED
    assert pr.main([str(run), "--list", str(run / "list.json")]) == pr.EXIT_REFUSED
    assert not listing.exists() and not (run / "list.json").exists()
    assert pr.main([str(run), "--list", str(listing), "--archive-dir", str(tmp_path / "store")]) == pr.EXIT_DONE
    assert pr.main([str(run), "--list", str(listing)]) == pr.EXIT_REFUSED  # the list exists
    assert pr.main([str(run), "--list", str(tmp_path / "other.json"), "--archive-dir", str(tmp_path / "store")]) == pr.EXIT_REFUSED
    assert pr.main(["--check", str(listing)]) == pr.EXIT_REFUSED  # neither --archive nor --run-folder
    assert pr.main([str(tmp_path / "absent"), "--list", str(tmp_path / "x.json")]) == pr.EXIT_REFUSED
    err = capsys.readouterr().err
    assert "inside the repository" in err and "inside the run folder" in err and "exists already" in err


def test_a_link_inside_the_folder_is_refused(tmp_path, capsys):
    run = make_run(tmp_path)
    try:
        os.symlink(tmp_path / "elsewhere.txt", run / "link.txt")
    except (OSError, NotImplementedError):
        pytest.skip("this machine does not let the test make a symbolic link")
    assert pr.main([str(run), "--list", str(tmp_path / "list.json")]) == pr.EXIT_REFUSED
    assert "is a link" in capsys.readouterr().err


def test_the_script_runs_by_its_path(tmp_path):
    run = make_run(tmp_path)
    done = subprocess.run(
        [sys.executable, str(SCRIPT), str(run), "--list", str(tmp_path / "l.json"), "--archive-dir", str(tmp_path / "s")],
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == pr.EXIT_DONE, done.stderr
    assert "listed 4 file(s)" in done.stdout and "archive cs_made_up_1.zip: 4 member(s)" in done.stdout


# -- review 4 (2 Dec, about 22:30): the fixes, each with the input that failed -------------------


def test_a_forbidden_folder_at_any_depth_is_refused(tmp_path, capsys):
    for i, depth_name in enumerate(("new_test_9_a1", "C_TEST3", "Test Sets", ".env", ".env.local")):
        parent = make_run(tmp_path / f"case{i}", "parent")
        (parent / "runs_inside" / depth_name).mkdir(parents=True)
        (parent / "runs_inside" / depth_name / "x.json").write_text("{}", encoding="utf-8")
        listing = tmp_path / f"list{i}.json"
        assert pr.main([str(parent), "--list", str(listing), "--archive-dir", str(tmp_path / "store")]) == pr.EXIT_REFUSED, depth_name
        assert not listing.exists() and not (tmp_path / "store").exists(), depth_name
    for i, key in enumerate((".env.local", ".envrc", "keys.env")):
        run = make_run(tmp_path / f"key{i}")
        (run / key).write_text("made-up", encoding="utf-8")
        assert pr.main([str(run), "--list", str(tmp_path / f"key{i}.json")]) == pr.EXIT_REFUSED, key
    capsys.readouterr()


def test_the_list_and_the_archive_folder_never_go_to_a_forbidden_place(tmp_path, capsys):
    run = make_run(tmp_path)
    for listing in (tmp_path / "runs" / "new_test_1" / "x.json", tmp_path / "test sets" / "x.json", tmp_path / "c_test2" / "x.json"):
        assert pr.main([str(run), "--list", str(listing)]) == pr.EXIT_REFUSED, listing
        assert not listing.exists() and not listing.parent.exists()
    store = tmp_path / "test sets" / "out"
    assert pr.main([str(run), "--list", str(tmp_path / "l.json"), "--archive-dir", str(store)]) == pr.EXIT_REFUSED
    # any git repository, not only the one that holds this tool (a worktree's main checkout)
    other_repo = tmp_path / "some_checkout"
    (other_repo / ".git").mkdir(parents=True)
    assert pr.main([str(run), "--list", str(tmp_path / "l.json"), "--archive-dir", str(other_repo / "packs")]) == pr.EXIT_REFUSED
    assert not (other_repo / "packs").exists() and not (tmp_path / "l.json").exists()
    assert "inside the repository" in capsys.readouterr().err


def test_check_mode_refuses_a_test_folder_and_extra_options(tmp_path, capsys):
    run = make_run(tmp_path)
    listing = tmp_path / "list.json"
    assert pr.main([str(run), "--list", str(listing)]) == pr.EXIT_DONE
    attempt = make_run(tmp_path / "b", "new_test_1_a1")
    assert pr.main(["--check", str(listing), "--run-folder", str(attempt)]) == pr.EXIT_REFUSED
    assert pr.main(["--check", str(listing), "--run-folder", str(run), "--hsc", "whole"]) == pr.EXIT_REFUSED
    assert pr.main(["--check", str(listing), "--run-folder", str(run), "--archive-dir", str(tmp_path / "s")]) == pr.EXIT_REFUSED
    out = capsys.readouterr()
    assert "a test's run folder" in out.err and "cs_made_up_1" not in out.out


def test_a_repeated_or_broken_member_is_a_difference(tmp_path, capsys):
    run = make_run(tmp_path)
    listing = tmp_path / "list.json"
    assert pr.main([str(run), "--list", str(listing)]) == pr.EXIT_DONE  # the list alone: no archive hash to compare
    files = sorted(json.loads(listing.read_text(encoding="utf-8"))["files"])
    twice = tmp_path / "twice.zip"
    with zipfile.ZipFile(twice, "w") as out:
        for name in files:
            data = (run / name).read_bytes()
            if name == "run_case_command.json":
                out.writestr(name, b"forged")  # a bad copy first, the good one last
            out.writestr(name, data)
    capsys.readouterr()
    assert pr.main(["--check", str(listing), "--archive", str(twice)]) == pr.EXIT_DIFFERENT
    assert "run_case_command.json: in the archive more than once" in capsys.readouterr().out
    broken = tmp_path / "broken.zip"
    with zipfile.ZipFile(broken, "w", compression=zipfile.ZIP_STORED) as out:
        for name in files:
            out.writestr(name, (run / name).read_bytes())
    data = bytearray(broken.read_bytes())
    at = bytes(data).index(b'{"seq": 2}')
    data[at + 2] ^= 0xFF  # one stored byte changed: the CRC no longer holds
    broken.write_bytes(bytes(data))
    assert pr.main(["--check", str(listing), "--archive", str(broken)]) == pr.EXIT_DIFFERENT
    assert "loop/r1/write_log.jsonl: cannot be read from the archive (BadZipFile)" in capsys.readouterr().out


def test_a_file_that_changes_while_packed_refuses_and_leaves_nothing(tmp_path, capsys, monkeypatch):
    run = make_run(tmp_path)
    real = pr._write_archive

    def changing(run_folder, members, hashes, archive):
        (run_folder / "loop" / "r1" / "write_log.jsonl").write_text('{"seq": 3}\n', encoding="utf-8")
        return real(run_folder, members, hashes, archive)

    monkeypatch.setattr(pr, "_write_archive", changing)
    store = tmp_path / "store"
    assert pr.main([str(run), "--list", str(tmp_path / "l.json"), "--archive-dir", str(store)]) == pr.EXIT_REFUSED
    assert "changed while it was packed" in capsys.readouterr().err
    assert not store.exists() and not (tmp_path / "l.json").exists()  # no archive, no temporary file, no list
    store.mkdir()
    (store / "cs_made_up_1.zip.tmp").write_bytes(b"left by a stopped run")
    monkeypatch.setattr(pr, "_write_archive", real)
    assert pr.main([str(run), "--list", str(tmp_path / "l.json"), "--archive-dir", str(store)]) == pr.EXIT_REFUSED
    assert "exists already" in capsys.readouterr().err


def test_hash_only_also_keeps_hysys_backups_out_and_the_folder_is_recorded_absolute(tmp_path, monkeypatch, capsys):
    run = make_run(tmp_path)
    (run / "loop" / "r1" / "built.bk0").write_bytes(b"backup")
    monkeypatch.chdir(tmp_path)
    listing = tmp_path / "list.json"
    assert pr.main([str(Path("runs") / "cs_made_up_1"), "--list", str(listing), "--archive-dir", str(tmp_path / "store"), "--hsc", "hash-only"]) == 0
    record = json.loads(listing.read_text(encoding="utf-8"))
    assert [e["path"] for e in record["left_out"]] == ["loop/r1/built.bk0", "loop/r1/built.hsc"]
    assert record["run_folder"] == str(run.resolve())
    capsys.readouterr()


def test_a_junction_inside_the_folder_is_refused(tmp_path, capsys):
    winapi = pytest.importorskip("_winapi")
    run = make_run(tmp_path)
    target = tmp_path / "elsewhere"
    target.mkdir()
    (target / "secret.txt").write_text("x", encoding="utf-8")
    winapi.CreateJunction(str(target), str(run / "junction"))
    assert pr.main([str(run), "--list", str(tmp_path / "list.json")]) == pr.EXIT_REFUSED
    assert "junction is a link" in capsys.readouterr().err
