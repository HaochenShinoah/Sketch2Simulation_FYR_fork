"""The Excel copy of the case studies, ``case_studies_excel`` (amendment 226, 226.6 item 7;
amendment 227, 227.3 items 1, 7 and 8; amendment 228, 228.3 items 3 and 4; amendment 231,
231.4 item 12; the ruling on Request 6, which amendment 232 records): the seven cases of
``case_studies`` in the workbook form, made by the package's own commands.

These tests compare files with files: the workbooks of a case and their conversion with
the JSON case of ``case_studies``. They copy no value of a case into this file. The
contents of a case's files stay inside the helpers: what leaves a helper, and so what a
test holds and what a failure prints, is a boolean, a count, a hash, a file's name, the
name of a fact, or the code words and places of the package's lines, which name a sheet, a
cell or a place and never a value. The files that git ignores in the folder (Excel's lock
files ``~$...``, ``Thumbs.db`` and ``desktop.ini``) are left out of every listing."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Iterator, Mapping
from pathlib import Path
from typing import Any

import openpyxl
import pytest

from sketch2sim.optim.case_sheet import __main__ as cli
from sketch2sim.optim.case_sheet import commands
from tests.optim import c_r_helpers

ROOT = Path(__file__).resolve().parents[2]
FOLDER = ROOT / "case_studies_excel"
JSON_FOLDER = ROOT / "case_studies"
DEV_CASE = "cs4"
CASES = (DEV_CASE, *(f"Test{n}" for n in range(1, 7)))
"""The seven case folders, as in ``case_studies``."""
TOP_FILES = frozenset({"README.md", "run_case_study.ps1", "show_runs.ps1"})
"""The files at the top of the folder (226.6 item 7)."""
WRITTEN = frozenset({"source.json", "answers.json", "drawing.json", "sheet_conversion.json"})
"""The files that the whole conversion writes, with ``reactions.json`` where the case has it."""
PIN = "source_sheet_sha256"
LISTED_APART = frozenset({"key_order", "number_type", "counts"})
"""The three code words of a line of ``source-compare --drawing`` that the ruling on
Request 6 counts as met for a set: the order of a line's keys, the places of a whole number
that a file writes with a decimal point, and the one closing line of counts. None of them
is a difference of value."""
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
    """The JSON in a file, or None where the file cannot be read or parsed: the guard of
    ``_object`` in ``tests/optim/test_case_studies.py``, so that a file that does not parse
    raises nothing, and pytest prints no text of a case among the arguments of a traceback."""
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


def _reactions(case: str) -> list[Any]:
    """``--reactions`` with the JSON case's reactions file, where the case has one."""
    path = JSON_FOLDER / case / "reactions.json"
    return ["--reactions", path] if path.exists() else []


def _run(capsys: pytest.CaptureFixture[str], *argv: Any) -> tuple[int, list[dict[str, Any]]]:
    """A command of the package: its exit code and its lines, which name places and never a value."""
    code = cli.main([str(a) for a in argv])
    captured = capsys.readouterr()
    clean = "Traceback" not in captured.out + captured.err
    assert clean, "a command of the package printed a traceback"
    return code, [json.loads(line) for line in captured.out.splitlines() if line.strip()]


def _cell(book: Path, sheet: str, column: str) -> Any:
    """The cell under the header ``column`` in row 2 of a sheet that holds one row."""
    wb = openpyxl.load_workbook(book)
    try:
        ws = wb[sheet]
        header = [cell.value for cell in ws[1]]
        return ws.cell(2, header.index(column) + 1).value
    finally:
        wb.close()


def _image_file_cell_holds(case: str) -> bool:
    """The cell ``image_file`` of the source workbook (228.3 item 4): cs4's names the
    image's place in its case folder; a set's is the file name of the set's drawing record."""
    cell = _cell(FOLDER / case / f"source_{case}.xlsx", "source", "image_file")
    if case == DEV_CASE:
        return cell == f"downloads/{case}.png"
    record = _json(JSON_FOLDER / case / "drawing.json")
    images = record.get("images") if isinstance(record, Mapping) else None
    return isinstance(images, Mapping) and cell == images.get("file")


def _without_pin(answers: Mapping[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in answers.items() if key != PIN}


def _conversion_holds(case: str, out: Path, run_case: Any) -> tuple[list[str], int]:
    """The facts of the whole conversion into ``out``, each compared with the JSON case by
    value (226.6 item 7; 227.3 items 1 and 8): the names of the facts that do not hold, and
    the count of the problems of the chain's own answer check on the files as written (-1
    where a file is no JSON object). Only names and a count leave this function."""
    original = JSON_FOLDER / case
    image_sha, source_sha = _sha(FOLDER / case / "downloads" / f"{case}.png"), _sha(out / "source.json")
    answers, want = _json(out / "answers.json"), _json(original / "answers.json")
    drawing, record = _json(out / "drawing.json"), _json(original / "drawing.json")
    conversion = _json(out / "sheet_conversion.json")
    objects = {
        "freeze rule 1: drawing.json is a JSON object": isinstance(drawing, Mapping),
        "answers.json, the record and the JSON case's files are JSON objects": all(
            isinstance(data, Mapping) for data in (answers, want, record, conversion)
        ),
    }
    failed = [name for name, held in objects.items() if not held]
    if failed:
        return failed, -1
    images, sheet = drawing.get("images"), drawing.get("source_sheet")
    recorded = record.get("images") if isinstance(record.get("images"), Mapping) else {}
    reactions = original / "reactions.json"
    facts = {
        "source.json by value": _json(out / "source.json") == _json(original / "source.json"),
        # the pin is the SHA-256 of the converted source (227.3 item 1 (d))
        "the pin is the SHA-256 of the converted source.json": answers.get(PIN) == source_sha,
        "answers.json but the pin by value": _without_pin(answers) == _without_pin(want),
        "reactions.json by value, where the case has it": not reactions.exists()
        or _json(out / "reactions.json") == _json(reactions),
        "the case of drawing.json": drawing.get("case") == record.get("case"),
        "the image's SHA-256 in drawing.json": isinstance(images, Mapping)
        and images.get("sha256") == recorded.get("sha256") == image_sha,
        # the freeze check's other two rules, as the stage checks reads them (227.3 item 8)
        "freeze rule 2: the image's SHA-256 is among the strings under images": image_sha in set(_strings(images)),
        "freeze rule 3: source_sheet.sha256 is the SHA-256 of source.json": isinstance(sheet, Mapping)
        and sheet.get("sha256") == source_sha,
        # the pin's cell filled, the image's cell typed (227.3 item 1 (a) and (b))
        "the record's ways of the two cells": (conversion.get(commands.PIN_CELL), conversion.get(commands.IMAGE_CELL))
        == ("filled", "typed"),
    }
    problems = run_case.answer_problems(answers, _json(out / "source.json"), source_sha, case)
    return [name for name, held in facts.items() if not held], len(problems)


@pytest.fixture(scope="module")
def run_case() -> Any:
    """``tools/sprint/run_case.py``, loaded by its path as other test files load it, so that
    its pure function ``answer_problems`` is the chain's own (227.3 item 8)."""
    return c_r_helpers.load_run_case()


def test_the_top_holds_the_three_files_and_the_seven_case_folders() -> None:
    # a user's new case folder may stand beside the seven ("A new case" in the README)
    files = {p.name for p in FOLDER.iterdir() if p.is_file() and _kept(p)}
    folders = {p.name for p in FOLDER.iterdir() if p.is_dir()}
    assert (files, set(CASES) <= folders) == (set(TOP_FILES), True)


@pytest.mark.parametrize("name", ["run_case_study.ps1", "show_runs.ps1"])
def test_the_two_scripts_are_byte_copies(name: str) -> None:
    same = (FOLDER / name).read_bytes() == (JSON_FOLDER / name).read_bytes()
    assert same, f"{name} differs from its original in case_studies"


@pytest.mark.parametrize("case", CASES)
def test_a_case_folder_holds_exactly_its_four_files(case: str) -> None:
    # no JSON file in a case folder (226.6 item 7)
    want = {f"downloads/{case}.png", f"setting_{case}.xlsx", f"case_{case}.xlsx", f"source_{case}.xlsx"}
    assert _files(FOLDER / case) == want


@pytest.mark.parametrize("name", ["downloads/{case}.png", "setting_{case}.xlsx"], ids=["drawing", "settings"])
@pytest.mark.parametrize("case", CASES)
def test_the_drawing_and_the_settings_workbook_are_byte_copies(case: str, name: str) -> None:
    path = name.format(case=case)
    same = (FOLDER / case / path).read_bytes() == (JSON_FOLDER / case / path).read_bytes()
    assert same, f"{case}: {path} differs from its original in case_studies"


@pytest.mark.parametrize("case", CASES)
def test_the_pin_cell_is_empty_and_the_image_hash_is_typed(case: str) -> None:
    # 227.3 item 1 (a) and (b)
    folder = FOLDER / case
    empty = _cell(folder / f"case_{case}.xlsx", "case", PIN) is None
    assert empty, f"{case}: the cell {PIN} of the case workbook is typed"
    image_sha = _sha(folder / "downloads" / f"{case}.png")
    typed = _cell(folder / f"source_{case}.xlsx", "source", "image_sha256") == image_sha
    assert typed, f"{case}: the cell image_sha256 of the source workbook is not the image's SHA-256"


@pytest.mark.parametrize("case", CASES)
def test_the_image_file_cell_names_the_image(case: str) -> None:
    assert _image_file_cell_holds(case), f"{case}: the cell image_file"


@pytest.mark.parametrize("case", CASES)
def test_the_whole_conversion_equals_the_json_case_by_value(
    case: str, tmp_path: Path, capsys: pytest.CaptureFixture[str], run_case: Any
) -> None:
    # 226.6 item 7, in a temporary folder; 227.3 items 1 and 8
    folder, out = FOLDER / case, tmp_path / "out"
    code, lines = _run(capsys, "case-to-json", "--case-workbook", folder / f"case_{case}.xlsx", "--out", out,
                       "--source-workbook", folder / f"source_{case}.xlsx",
                       "--image", folder / "downloads" / f"{case}.png")
    assert (code, [line["code"] for line in lines]) == (commands.OK, []), f"{case}: case-to-json"
    has_reactions = (JSON_FOLDER / case / "reactions.json").exists()
    assert _listed(out) == WRITTEN | ({"reactions.json"} if has_reactions else set()), f"{case}: the files written"
    failed, count = _conversion_holds(case, out, run_case)
    assert (failed, count) == ([], 0), f"{case}: the facts that do not hold, and the answer check's count"


@pytest.mark.parametrize("case", CASES)
def test_the_case_workbook_compares_equal(case: str, capsys: pytest.CaptureFixture[str]) -> None:
    # the done line of 226.6 item 7: compare ends with exit 0 for all seven. With --empty-pin
    # the pin's key is left out and named once, by the first line (228.3 item 3); the places
    # of a whole number written with a decimal point (number_type) are no difference (226.5
    # item 7)
    code, lines = _run(capsys, "compare", "--workbook", FOLDER / case / f"case_{case}.xlsx", "--answers",
                       JSON_FOLDER / case / "answers.json", *_reactions(case), "--empty-pin")
    kinds = [line["code"] for line in lines]
    first = (lines[0].get("code"), lines[0].get("where")) if lines else None
    holds = (code, first, kinds.count("not_compared"), set(kinds[1:]) <= {"number_type"})
    assert holds == (commands.OK, ("not_compared", PIN), 1, True), f"{case}: compare"


@pytest.mark.parametrize("case", CASES)
def test_the_source_workbook_compares_equal_by_value(case: str, capsys: pytest.CaptureFixture[str]) -> None:
    # 231.4 item 12 with the ruling on Request 6: cs4 ends with exit 0 and prints number_type
    # lines alone; each set ends with exit 6, and every line that it prints has one of the
    # three code words of LISTED_APART
    original = JSON_FOLDER / case
    code, lines = _run(capsys, "source-compare", "--workbook", FOLDER / case / f"source_{case}.xlsx", "--source",
                       original / "source.json", "--drawing", original / "drawing.json")
    kinds = {line["code"] for line in lines}
    if case == DEV_CASE:
        assert (code, kinds <= {"number_type"}) == (commands.OK, True), f"{case}: source-compare"
    else:
        assert (code, kinds <= LISTED_APART) == (commands.KEY_ORDER, True), f"{case}: source-compare"


def test_the_lines_of_gitattributes_and_gitignore() -> None:
    # 227.3 item 7
    attributes = (ROOT / ".gitattributes").read_text(encoding="utf-8").splitlines()
    assert attributes[-2:] == ["case_studies_excel/** -text", "case_studies/** -text"]
    ignore = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    at = ignore.index("case_studies/**/~$*")
    assert ignore[at - 1].startswith("#"), "the comment above the six lines"
    assert ignore[at : at + 6] == [
        "case_studies/**/~$*",
        "case_studies/**/Thumbs.db",
        "case_studies/**/desktop.ini",
        "case_studies_excel/**/~$*",
        "case_studies_excel/**/Thumbs.db",
        "case_studies_excel/**/desktop.ini",
    ]
