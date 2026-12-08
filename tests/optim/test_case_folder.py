"""The folder ``case`` (amendment 251, 251.3 step 6): the seven case studies of the
optimization layer, the development case cs4 and Test1 to Test6, each as its two workbooks
with its settings workbook and its drawing, and the two scripts at the top. This file takes
the tests of the two folders that ``case`` replaced, ``case_studies`` (the JSON form) and
``case_studies_excel`` (the workbook form), where their claims hold on the new tree.

These tests compare files with files: the workbooks of a case and their conversion with the
chain's own checks, and cs4's with its JSON originals in
``docs/optimization/sprint/dev_cases/cs4``. They copy no value of a case into this file. The
contents of a case's files stay inside the helpers: what leaves a helper, and so what a test
holds and what a failure prints, is a boolean, a count, a hash, a file's name, the name of a
fact, or the code words and places of the package's lines, which name a sheet, a cell or a
place and never a value. The files that git ignores in the folder (Excel's lock files
``~$...``, ``Thumbs.db`` and ``desktop.ini``) are left out of every listing."""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
from collections.abc import Iterator, Mapping
from pathlib import Path
from typing import Any

import openpyxl
import pytest

from sketch2sim.optim.case_sheet import __main__ as cli
from sketch2sim.optim.case_sheet import commands
from tests.optim import c_r_helpers

ROOT = Path(__file__).resolve().parents[2]
FOLDER = ROOT / "case"
DEV_CASE = "cs4"
ORIGINALS = ROOT / "docs" / "optimization" / "sprint" / "dev_cases" / DEV_CASE
"""cs4's JSON originals and its settings workbook, of which the folder ``case_studies``
held byte copies."""
CASES = (DEV_CASE, *(f"Test{n}" for n in range(1, 7)))
"""The seven case folders."""
WITH_REACTIONS = frozenset({DEV_CASE})
"""The cases whose case workbook holds reactions: cs4 alone."""
TOP_FILES = frozenset({"run_case_study.ps1", "show_runs.ps1"})
"""The files at the top of the folder."""
WRITTEN = frozenset({"source.json", "answers.json", "drawing.json", "sheet_conversion.json"})
"""The files that the whole conversion writes, with ``reactions.json`` where the case has it."""
PIN = "source_sheet_sha256"
RUN_FOLDERS = frozenset(
    {"fork", "d0", "loop", "base", "search", "runs", "logs", "outputs"}
)
"""Names of a run's folders, none of which the folder holds (217.2, item 7 (d)), with
``logs`` and ``outputs``, which the top ``.gitignore`` hides at any depth."""
ATTRIBUTE = "case/** -text"
"""The line of ``.gitattributes`` that keeps the folder byte for byte."""
ASKED = ("case/run_case_study.ps1", "case/show_runs.ps1", "case/cs4/case_cs4.xlsx")
"""The files of the folder whose attribute ``text`` git is asked for."""
LOCK = "~$"
"""The start of the name of Excel's lock file."""
EXPLORER = frozenset({"thumbs.db", "desktop.ini"})
"""Names that Windows Explorer writes, in lower case."""


def _kept(path: Path) -> bool:
    """A file that git keeps here, by the lines of ``.gitignore`` for the folder."""
    return not path.name.startswith(LOCK) and path.name.lower() not in EXPLORER


def _listed(folder: Path) -> set[str]:
    return {p.name for p in folder.iterdir() if _kept(p)}


def _files(folder: Path) -> set[str]:
    return {p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file() and _kept(p)}


def _json(path: Path) -> Any:
    """The JSON in a file, or None where the file cannot be read or parsed, so that a file
    that does not parse raises nothing, and pytest prints no text of a case among the
    arguments of a traceback."""
    try:
        return json.loads(path.read_bytes())
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return None


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _strings(data: Any) -> Iterator[str]:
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


def _run(capsys: pytest.CaptureFixture[str], *argv: Any) -> tuple[int, list[dict[str, Any]]]:
    """A command of the package: its exit code and its lines, which name places and never a value."""
    code = cli.main([str(a) for a in argv])
    captured = capsys.readouterr()
    clean = "Traceback" not in captured.out + captured.err
    assert clean, "a command of the package printed a traceback"
    return code, [json.loads(line) for line in captured.out.splitlines() if line.strip()]


def _convert(capsys: pytest.CaptureFixture[str], case: str, out: Path) -> tuple[int, list[dict[str, Any]]]:
    """The whole conversion of a case's two workbooks into ``out``, as the run script starts it."""
    folder = FOLDER / case
    return _run(capsys, "case-to-json", "--case-workbook", folder / f"case_{case}.xlsx", "--out", out,
                "--source-workbook", folder / f"source_{case}.xlsx", "--image", folder / f"{case}.png")


def _cell(book: Path, sheet: str, column: str) -> Any:
    """The cell under the header ``column`` in row 2 of a sheet that holds one row."""
    wb = openpyxl.load_workbook(book)
    try:
        ws = wb[sheet]
        header = [cell.value for cell in ws[1]]
        return ws.cell(2, header.index(column) + 1).value
    finally:
        wb.close()


def _without_pin(answers: Mapping[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in answers.items() if key != PIN}


def _conversion_holds(case: str, out: Path, run_case: Any) -> tuple[list[str], int]:
    """The facts of the whole conversion into ``out`` that the chain's checks read (226.6
    item 7; 227.3 items 1 and 8): the names of the facts that do not hold, and the count of
    the problems of the chain's own answer check on the files as written (-1 where a file is
    no JSON object). Only names and a count leave this function."""
    image_sha, source_sha = _sha(FOLDER / case / f"{case}.png"), _sha(out / "source.json")
    answers, source = _json(out / "answers.json"), _json(out / "source.json")
    drawing, conversion = _json(out / "drawing.json"), _json(out / "sheet_conversion.json")
    objects = {
        "freeze rule 1: drawing.json is a JSON object": isinstance(drawing, Mapping),
        "answers.json, source.json and the record are JSON objects": all(
            isinstance(data, Mapping) for data in (answers, source, conversion)
        ),
    }
    failed = [name for name, held in objects.items() if not held]
    if failed:
        return failed, -1
    images, sheet = drawing.get("images"), drawing.get("source_sheet")
    facts = {
        # the pin is the SHA-256 of the converted source (227.3 item 1 (d))
        "the pin is the SHA-256 of the converted source.json": answers.get(PIN) == source_sha,
        "the case of drawing.json is the folder's": drawing.get("case") == case,
        "the image's SHA-256 in drawing.json": isinstance(images, Mapping) and images.get("sha256") == image_sha,
        # the freeze check's other two rules, as the stage checks reads them (227.3 item 8)
        "freeze rule 2: the image's SHA-256 is among the strings under images": image_sha in set(_strings(images)),
        "freeze rule 3: source_sheet.sha256 is the SHA-256 of source.json": isinstance(sheet, Mapping)
        and sheet.get("sha256") == source_sha,
        # the pin's cell filled, the image's cell typed (227.3 item 1 (a) and (b))
        "the record's ways of the two cells": (conversion.get(commands.PIN_CELL), conversion.get(commands.IMAGE_CELL))
        == ("filled", "typed"),
    }
    problems = run_case.answer_problems(answers, source, source_sha, case)
    return [name for name, held in facts.items() if not held], len(problems)


def _originals_hold(out: Path) -> list[str]:
    """The facts of cs4's whole conversion into ``out``, each compared with its JSON
    originals by value (226.6 item 7): the names of the facts that do not hold. The name of
    the image differs by design: the converted record names ``cs4.png``, the original record
    the drawing's old place ``images/cs4.png``; the stage ``checks`` reads the SHA-256 alone."""
    answers, want = _json(out / "answers.json"), _json(ORIGINALS / "answers.json")
    drawing, record = _json(out / "drawing.json"), _json(ORIGINALS / "drawing.json")
    if not all(isinstance(data, Mapping) for data in (answers, want, drawing, record)):
        return ["answers.json and drawing.json, written and original, are JSON objects"]
    images = drawing.get("images") if isinstance(drawing.get("images"), Mapping) else {}
    recorded = record.get("images") if isinstance(record.get("images"), Mapping) else {}
    facts = {
        "source.json by value": _json(out / "source.json") == _json(ORIGINALS / "source.json"),
        "answers.json but the pin by value": _without_pin(answers) == _without_pin(want),
        "reactions.json by value": _json(out / "reactions.json") == _json(ORIGINALS / "reactions.json"),
        "the case of drawing.json": drawing.get("case") == record.get("case"),
        "the image's SHA-256 in drawing.json": images.get("sha256")
        == recorded.get("sha256")
        == _sha(FOLDER / DEV_CASE / "cs4.png"),
    }
    return [name for name, held in facts.items() if not held]


@pytest.fixture(scope="module")
def run_case() -> Any:
    """``tools/sprint/run_case.py``, loaded by its path as other test files load it, so that
    its pure function ``answer_problems`` is the chain's own (227.3 item 8)."""
    return c_r_helpers.load_run_case()


def test_the_top_holds_the_two_scripts_and_the_seven_case_folders() -> None:
    # a user's new case folder may stand beside the seven ("A new case" in the README)
    files = {p.name for p in FOLDER.iterdir() if p.is_file() and _kept(p)}
    folders = {p.name for p in FOLDER.iterdir() if p.is_dir()}
    assert (files, set(CASES) <= folders) == (set(TOP_FILES), True)


@pytest.mark.parametrize("case", CASES)
def test_a_case_folder_holds_exactly_its_four_files(case: str) -> None:
    # no JSON file in a case folder (226.6 item 7)
    want = {f"{case}.png", f"setting_{case}.xlsx", f"case_{case}.xlsx", f"source_{case}.xlsx"}
    assert _files(FOLDER / case) == want


@pytest.mark.parametrize("name", ["drawing", "settings"])
def test_cs4s_drawing_and_settings_workbook_are_its_originals(name: str) -> None:
    # cs4's settings workbook is a byte copy of the one in dev_cases/cs4; its drawing, which
    # stood in images/cs4.png until 251.3 step 5, has the SHA-256 of cs4's original record
    folder = FOLDER / DEV_CASE
    if name == "settings":
        same = (folder / "setting_cs4.xlsx").read_bytes() == (ORIGINALS / "setting_cs4.xlsx").read_bytes()
        assert same, "cs4: setting_cs4.xlsx differs from its original in dev_cases/cs4"
    else:
        record = _json(ORIGINALS / "drawing.json")
        images = record.get("images") if isinstance(record, Mapping) else None
        held = isinstance(images, Mapping) and images.get("sha256") == _sha(folder / "cs4.png")
        assert held, "cs4: the SHA-256 of cs4.png is not the one of its original drawing record"


@pytest.mark.parametrize("case", CASES)
def test_the_pin_cell_is_empty_and_the_image_hash_is_typed(case: str) -> None:
    # 227.3 item 1 (a) and (b)
    folder = FOLDER / case
    empty = _cell(folder / f"case_{case}.xlsx", "case", PIN) is None
    assert empty, f"{case}: the cell {PIN} of the case workbook is typed"
    image_sha = _sha(folder / f"{case}.png")
    typed = _cell(folder / f"source_{case}.xlsx", "source", "image_sha256") == image_sha
    assert typed, f"{case}: the cell image_sha256 of the source workbook is not the image's SHA-256"


@pytest.mark.parametrize("case", CASES)
def test_the_image_file_cell_names_the_image(case: str) -> None:
    # 251.3 step 3: each source workbook was written again with --image-file CASE.png, the
    # drawing's name in its case folder
    cell = _cell(FOLDER / case / f"source_{case}.xlsx", "source", "image_file")
    assert cell == f"{case}.png", f"{case}: the cell image_file"


@pytest.mark.parametrize("case", CASES)
def test_the_whole_conversion_passes_the_chains_checks(
    case: str, tmp_path: Path, capsys: pytest.CaptureFixture[str], run_case: Any
) -> None:
    # 226.6 item 7, in a temporary folder; 227.3 items 1 and 8
    out = tmp_path / "out"
    code, lines = _convert(capsys, case, out)
    assert (code, [line["code"] for line in lines]) == (commands.OK, []), f"{case}: case-to-json"
    expected = WRITTEN | ({"reactions.json"} if case in WITH_REACTIONS else set())
    assert _listed(out) == expected, f"{case}: the files written"
    failed, count = _conversion_holds(case, out, run_case)
    assert (failed, count) == ([], 0), f"{case}: the facts that do not hold, and the answer check's count"


def test_cs4s_whole_conversion_equals_its_originals_by_value(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # 226.6 item 7, for cs4 against dev_cases/cs4
    out = tmp_path / "out"
    code, lines = _convert(capsys, DEV_CASE, out)
    assert (code, [line["code"] for line in lines]) == (commands.OK, []), "cs4: case-to-json"
    assert _originals_hold(out) == [], "cs4: the facts that do not hold"


def test_cs4s_case_workbook_compares_equal(capsys: pytest.CaptureFixture[str]) -> None:
    # the done line of 226.6 item 7: compare ends with exit 0. With --empty-pin the pin's key
    # is left out and named once, by the first line (228.3 item 3); the places of a whole
    # number written with a decimal point (number_type) are no difference (226.5 item 7)
    code, lines = _run(capsys, "compare", "--workbook", FOLDER / DEV_CASE / "case_cs4.xlsx", "--answers",
                       ORIGINALS / "answers.json", "--reactions", ORIGINALS / "reactions.json", "--empty-pin")
    kinds = [line["code"] for line in lines]
    first = (lines[0].get("code"), lines[0].get("where")) if lines else None
    holds = (code, first, kinds.count("not_compared"), set(kinds[1:]) <= {"number_type"})
    assert holds == (commands.OK, ("not_compared", PIN), 1, True), "cs4: compare"


def test_cs4s_source_workbook_compares_equal_by_value(capsys: pytest.CaptureFixture[str]) -> None:
    # 231.4 item 12: cs4 ends with exit 0 and prints number_type lines alone; the command
    # compares the image by its SHA-256, not by the name that each record gives it
    code, lines = _run(capsys, "source-compare", "--workbook", FOLDER / DEV_CASE / "source_cs4.xlsx", "--source",
                       ORIGINALS / "source.json", "--drawing", ORIGINALS / "drawing.json")
    kinds = {line["code"] for line in lines}
    assert (code, kinds <= {"number_type"}) == (commands.OK, True), "cs4: source-compare"


def test_no_stored_hysys_file_and_no_run_folder_under_the_folder() -> None:
    """(d) No file under ``case`` ends with ``.hsc``, and no folder there is named as a
    run's folder, both in any case of letters."""
    assert FOLDER.is_dir()
    for path in FOLDER.rglob("*"):
        where = path.relative_to(FOLDER).as_posix()
        if path.is_dir():
            assert path.name.lower() not in RUN_FOLDERS, where
        else:
            assert not path.name.lower().endswith(".hsc"), where


def test_gitattributes_keeps_the_folder_byte_for_byte() -> None:
    """(e) The line ``case/** -text`` is the last line of ``.gitattributes``, since for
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


def test_the_lines_of_gitignore_for_the_folder() -> None:
    # 227.3 item 7, for the one folder: the comment and the three lines
    ignore = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    at = ignore.index("case/**/~$*")
    assert ignore[at - 1].startswith("#"), "the comment above the three lines"
    assert ignore[at : at + 3] == [
        "case/**/~$*",
        "case/**/Thumbs.db",
        "case/**/desktop.ini",
    ]
