"""The folder ``case_studies`` (amendment 217, 217.2, items 1 to 4 and 7): seven case
studies of the optimization layer, the development case cs4 and Test1 to Test6, each in
the sets' form.

These tests read the files' bytes, two keys of each ``drawing.json``, the keys ``case``,
``source_sheet_sha256`` and ``format`` of each ``answers.json`` and the key ``case`` of
each ``source.json``. They open no workbook and put no content of a case's file into a
message: a failure names the case and the file, never a value. The files that git ignores there (217.2, item 4), Excel's
lock files (``~$`` and a workbook's name) and the ``Thumbs.db`` and ``desktop.ini`` that
Windows Explorer writes, are left out of every listing."""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[2]
FOLDER = ROOT / "case_studies"
DEV_CASE = "cs4"
CASES = (DEV_CASE, *(f"Test{n}" for n in range(1, 7)))
"""The seven case folders (217.2, item 1)."""
TOP_FILES = frozenset({"README.md", "run_case_study.ps1", "show_runs.ps1"})
"""The files that the top level of the folder may hold, ``README.md`` always (217.2,
items 5, 6 and 8)."""
ORIGINALS = {
    "answers.json": "docs/optimization/sprint/dev_cases/cs4/answers.json",
    "source.json": "docs/optimization/sprint/dev_cases/cs4/source.json",
    "drawing.json": "docs/optimization/sprint/dev_cases/cs4/drawing.json",
    "reactions.json": "docs/optimization/sprint/dev_cases/cs4/reactions.json",
    "setting_cs4.xlsx": "docs/optimization/sprint/dev_cases/cs4/setting_cs4.xlsx",
    "downloads/cs4.png": "images/cs4.png",
}
"""Where each of cs4's files stands in the repository (217.2, item 2)."""
RUN_FOLDERS = frozenset(
    {"fork", "d0", "loop", "base", "search", "runs", "logs", "outputs"}
)
"""Names of a run's folders, none of which the folder holds (217.2, item 7 (d)), with
``logs`` and ``outputs``, which the top ``.gitignore`` hides at any depth."""
ANSWERS_FORMAT = "s2s-answers-1"
"""The format of an answer sheet, as the stage ``checks`` requires it."""
ATTRIBUTE = "case_studies/** -text"
"""The line of ``.gitattributes`` that keeps the folder byte for byte (217.2, item 4)."""
ASKED = ("case_studies/cs4/answers.json", "case_studies/README.md")
"""The files of the folder whose attribute ``text`` git is asked for (217.2, item 7 (e))."""
LOCK = "~$"
"""The start of the name of Excel's lock file."""
EXPLORER = frozenset({"thumbs.db", "desktop.ini"})
"""Names that Windows Explorer writes, in lower case, as ``_ignored`` compares them."""


def _ignored(name: str) -> bool:
    """A file that git ignores under the folder (217.2, item 4): Excel's lock file, or a
    file that Windows Explorer writes. The names are compared in any case of letters, as
    git compares them where ``core.ignorecase`` is set (Windows); elsewhere git ignores
    only the exact names."""
    return name.startswith(LOCK) or name.lower() in EXPLORER


def files_of(case: str) -> set[str]:
    """The files of one case folder, by their paths in it (217.2, item 1)."""
    names = {
        "answers.json",
        "source.json",
        "drawing.json",
        f"setting_{case}.xlsx",
        f"downloads/{case}.png",
    }
    if case == DEV_CASE:
        names.add("reactions.json")
    return names


def _listed(folder: Path) -> set[str]:
    return {
        path.relative_to(folder).as_posix()
        for path in folder.rglob("*")
        if path.is_file() and not _ignored(path.name)
    }


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _strings(data: Any) -> Iterable[str]:
    """Every string at any depth, as the stage ``checks`` walks ``images`` of
    ``drawing.json`` (``_strings`` in ``tools/sprint/run_case.py``)."""
    if isinstance(data, str):
        yield data
    elif isinstance(data, Mapping):
        for value in data.values():
            yield from _strings(value)
    elif isinstance(data, (list, tuple)):
        for value in data:
            yield from _strings(value)


def test_the_folders_are_the_seven_cases_and_each_holds_its_files():
    """(a) The folders under ``case_studies`` are exactly cs4 and Test1 to Test6, and
    each holds exactly the files of 217.2, item 1. The files at the top level are
    ``README.md`` and at most the two scripts beside it."""
    top = {
        path.name
        for path in FOLDER.iterdir()
        if path.is_file() and not _ignored(path.name)
    }
    assert "README.md" in top
    assert top <= TOP_FILES, sorted(top - TOP_FILES)
    folders = sorted(path.name for path in FOLDER.iterdir() if path.is_dir())
    assert folders == sorted(CASES)
    for case in CASES:
        assert _listed(FOLDER / case) == files_of(case), case


def _object(path: Path) -> Mapping[str, Any] | None:
    """The JSON object in a file, or None where the file cannot be read or parsed or
    holds no object, as the stage ``checks`` reads it."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return None
    return data if isinstance(data, Mapping) else None


def _drawing_holds(case: str) -> tuple[bool, bool, bool]:
    """What the stage ``checks`` of a development case finds in the case's
    ``drawing.json`` (``tools/sprint/run_case.py``, its development branch): whether
    the file reads as a JSON object; whether its ``"source_sheet"."sha256"`` is the
    SHA-256 of ``source.json``; whether the SHA-256 of the drawing is one of the
    strings under its ``"images"`` at any depth. A file that cannot be read or parsed
    reads as no object, as there. The two hashes are taken before the file is parsed,
    and only booleans leave this function, so that no failure shows the file."""
    folder = FOLDER / case
    sheet_sha = _sha(folder / "source.json")
    drawing_sha = _sha(folder / "downloads" / f"{case}.png")
    record = _object(folder / "drawing.json")
    if record is None:
        return False, False, False
    sheet = record.get("source_sheet")
    recorded = sheet.get("sha256") if isinstance(sheet, Mapping) else None
    return (
        True,
        sheet_sha == recorded,
        drawing_sha in set(_strings(record.get("images"))),
    )


@pytest.mark.parametrize("case", CASES)
def test_the_drawing_record_holds_the_hashes_of_the_source_sheet_and_the_drawing(case):
    """(b) The SHA-256 of ``source.json`` equals ``"source_sheet"."sha256"`` of the
    case's ``drawing.json``, and the SHA-256 of the drawing is one of the strings under
    its ``"images"`` at any depth: the stage ``checks`` of a development case."""
    is_object, same, found = _drawing_holds(case)
    assert is_object, f"{case}: drawing.json is missing, unreadable or no JSON object"
    assert same, (
        f"{case}: the SHA-256 of source.json is not drawing.json's source_sheet"
    )
    assert found, (
        f"{case}: the SHA-256 of the drawing is not under drawing.json's images"
    )


def _sheets_hold(case: str) -> tuple[bool, bool, bool, bool]:
    """What the stage ``checks`` finds in a case's answer sheet and source sheet
    (``answer_problems`` in ``tools/sprint/run_case.py``): whether both read as JSON
    objects; whether the key ``case`` of each is the folder's name; whether
    ``source_sheet_sha256`` of the answer sheet is the SHA-256 of ``source.json``;
    whether the answer sheet's ``format`` is ``s2s-answers-1``. The hash is taken before
    the files are parsed, and only booleans leave this function."""
    folder = FOLDER / case
    source_sha = _sha(folder / "source.json")
    answers = _object(folder / "answers.json")
    source = _object(folder / "source.json")
    if answers is None or source is None:
        return False, False, False, False
    return (
        True,
        answers.get("case") == case and source.get("case") == case,
        answers.get("source_sheet_sha256") == source_sha,
        answers.get("format") == ANSWERS_FORMAT,
    )


@pytest.mark.parametrize("case", CASES)
def test_the_answer_sheet_names_its_case_its_source_sheet_and_its_format(case):
    """(f) The key ``case`` of ``answers.json`` and of ``source.json`` is the folder's
    name, ``source_sheet_sha256`` of ``answers.json`` is the SHA-256 of
    ``source.json``, and the format of ``answers.json`` is ``s2s-answers-1``: the stage
    ``checks`` of a development case."""
    are_objects, named, linked, formatted = _sheets_hold(case)
    assert are_objects, (
        f"{case}: answers.json or source.json is missing, unreadable or no JSON object"
    )
    assert named, f"{case}: answers.json or source.json names another case"
    assert linked, (
        f"{case}: source_sheet_sha256 of answers.json is not the SHA-256 of source.json"
    )
    assert formatted, f"{case}: answers.json is not in the answer sheet's format"


def test_cs4s_files_equal_their_originals_byte_for_byte():
    """(c) Each file of ``case_studies/cs4`` equals its original in the repository."""
    assert set(ORIGINALS) == files_of(DEV_CASE)
    for name, original in ORIGINALS.items():
        same = (FOLDER / DEV_CASE / name).read_bytes() == (ROOT / original).read_bytes()
        assert same, f"case_studies/{DEV_CASE}/{name} differs from {original}"


def test_no_stored_hysys_file_and_no_run_folder_under_the_folder():
    """(d) No file under ``case_studies`` ends with ``.hsc``, and no folder there is
    named as a run's folder, both in any case of letters."""
    assert FOLDER.is_dir()
    for path in FOLDER.rglob("*"):
        where = path.relative_to(FOLDER).as_posix()
        if path.is_dir():
            assert path.name.lower() not in RUN_FOLDERS, where
        else:
            assert not path.name.lower().endswith(".hsc"), where


def test_gitattributes_keeps_the_folder_byte_for_byte():
    """(e) The line of 217.2, item 4 is the last line of ``.gitattributes``, since for
    each attribute the last line that matches a path decides. Where the tree is a git
    checkout and git is there, git itself finds the attribute ``text`` unset for files of
    the folder."""
    text = (ROOT / ".gitattributes").read_text(encoding="utf-8")
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    assert lines and lines[-1] == ATTRIBUTE
    if (ROOT / ".git").exists() and shutil.which("git") is not None:
        done = subprocess.run(
            ["git", "-C", str(ROOT), "check-attr", "text", "--", *ASKED],
            capture_output=True,
            text=True,
            timeout=60,
        )
        assert done.returncode == 0, done.stderr.strip()
        assert done.stdout.count("text: unset") == len(ASKED), done.stdout
