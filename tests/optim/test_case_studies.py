"""The folder ``case_studies`` (amendment 217, 217.2, items 1 to 4 and 7): seven case
studies of the optimization layer, the development case cs4 and Test1 to Test6, each in
the sets' form.

These tests read the files' bytes and two keys of each ``drawing.json``. They open no
workbook and put no content of a case's file into a message: a failure names the case
and the file, never a value. Excel's lock files (``~$`` and a workbook's name), which git
ignores there (217.2, item 4), are left out of the listing."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[2]
FOLDER = ROOT / "case_studies"
DEV_CASE = "cs4"
CASES = (DEV_CASE, *(f"Test{n}" for n in range(1, 7)))
"""The seven case folders (217.2, item 1)."""
ORIGINALS = {
    "answers.json": "docs/optimization/sprint/dev_cases/cs4/answers.json",
    "source.json": "docs/optimization/sprint/dev_cases/cs4/source.json",
    "drawing.json": "docs/optimization/sprint/dev_cases/cs4/drawing.json",
    "reactions.json": "docs/optimization/sprint/dev_cases/cs4/reactions.json",
    "setting_cs4.xlsx": "docs/optimization/sprint/dev_cases/cs4/setting_cs4.xlsx",
    "downloads/cs4.png": "images/cs4.png",
}
"""Where each of cs4's files stands in the repository (217.2, item 2)."""
RUN_FOLDERS = frozenset({"fork", "d0", "loop", "base", "search", "runs"})
"""Names of a run's folders, none of which the folder holds (217.2, item 7 (d))."""
ATTRIBUTE = "case_studies/** -text"
"""The line of ``.gitattributes`` that keeps the folder byte for byte (217.2, item 4)."""
LOCK = "~$"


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
        if path.is_file() and not path.name.startswith(LOCK)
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
    each holds exactly the files of 217.2, item 1."""
    folders = sorted(path.name for path in FOLDER.iterdir() if path.is_dir())
    assert folders == sorted(CASES)
    for case in CASES:
        assert _listed(FOLDER / case) == files_of(case), case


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
    try:
        record = json.loads((folder / "drawing.json").read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        record = None
    if not isinstance(record, Mapping):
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


def test_cs4s_files_equal_their_originals_byte_for_byte():
    """(c) Each file of ``case_studies/cs4`` equals its original in the repository."""
    assert set(ORIGINALS) == files_of(DEV_CASE)
    for name, original in ORIGINALS.items():
        same = (FOLDER / DEV_CASE / name).read_bytes() == (ROOT / original).read_bytes()
        assert same, f"case_studies/{DEV_CASE}/{name} differs from {original}"


def test_no_stored_hysys_file_and_no_run_folder_under_the_folder():
    """(d) No file under ``case_studies`` ends with ``.hsc``, and no folder there is
    named as a run's folder."""
    assert FOLDER.is_dir()
    for path in FOLDER.rglob("*"):
        where = path.relative_to(FOLDER).as_posix()
        if path.is_dir():
            assert path.name.lower() not in RUN_FOLDERS, where
        else:
            assert not path.name.lower().endswith(".hsc"), where


def test_gitattributes_keeps_the_folder_byte_for_byte():
    """(e) ``.gitattributes`` holds the line of 217.2, item 4."""
    lines = (ROOT / ".gitattributes").read_text(encoding="utf-8").splitlines()
    assert ATTRIBUTE in lines
