"""Stand-in tests of the case workbook at its edges: paths, files that are not workbooks,
texts that a cell cannot hold, keys given twice, rows that nothing names, and the places
that a problem names (the findings of the three readers of W-S1's review); the refusals
that the advising session's rulings keep, each with its place and rule; and the two kinds
that a comparison lists apart with exit codes of their own (keys in another order: 6; a
reactions file's missing limits: 7).

Made-up values only, from the package's examples; no file of a development case is read
or copied here. Each test writes only into its own tmp_path.
"""

from __future__ import annotations

import hashlib
import json
import re
import time
import zipfile
from collections.abc import Callable
from pathlib import Path
from typing import Any

import openpyxl
import pytest
from openpyxl.styles.numbers import BUILTIN_FORMATS
from openpyxl.utils import get_column_letter

from sketch2sim.optim import design_basis, reaction_step
from sketch2sim.optim.case_sheet import __main__ as cli
from sketch2sim.optim.case_sheet import catalogue as cat
from sketch2sim.optim.case_sheet import commands, examples, reader, tables
from sketch2sim.optim.spec_loop import answers as spec_answers

MARK = "Zq-mark-6613"


def _write(path: Path, obj: Any) -> Path:
    path.write_bytes(commands.dump(obj))
    return path


def _run(capsys: pytest.CaptureFixture[str], *argv: str) -> tuple[int, list[dict[str, str]]]:
    code = cli.main(list(argv))
    captured = capsys.readouterr()
    assert "Traceback" not in captured.out + captured.err
    return code, [json.loads(line) for line in captured.out.splitlines() if line.strip()]


def _book(tmp_path: Path, capsys: pytest.CaptureFixture[str], answers: Any, reactions: Any = None) -> Path:
    argv = ["--answers", str(_write(tmp_path / "answers.json", answers))]
    if reactions is not None:
        argv += ["--reactions", str(_write(tmp_path / "reactions.json", reactions))]
    book = tmp_path / "case.xlsx"
    assert _run(capsys, "from-json", *argv, str(book)) == (0, [])
    return book


def _full(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> Path:
    return _book(tmp_path, capsys, examples.answers_full(), examples.reactions_full())


def _letter(sheet: str, column: str) -> str:
    return get_column_letter(cat.sheet(sheet).names.index(column) + 1)


def _row_of(book: Path, sheet: str, column: str, value: Any) -> int:
    ws = openpyxl.load_workbook(book)[sheet]
    index = cat.sheet(sheet).names.index(column) + 1
    rows = [r for r in range(2, ws.max_row + 1) if ws.cell(r, index).value == value]
    assert len(rows) == 1
    return rows[0]


def _rewrite(book: Path, member: str, change: Callable[[str], str]) -> None:
    """Change one part of the workbook's zip file, as a hand or another tool might."""
    with zipfile.ZipFile(book) as source:
        parts = [(info, source.read(info.filename)) for info in source.infolist()]
    with zipfile.ZipFile(book, "w", zipfile.ZIP_DEFLATED) as target:
        for info, data in parts:
            if info.filename == member:
                data = change(data.decode("utf-8")).encode("utf-8")
            target.writestr(info, data)


# -- paths and partial writes (reader C) ---------------------------------------------------


def test_to_json_refuses_an_out_that_is_a_file(tmp_path, capsys):
    book = _book(tmp_path, capsys, examples.answers_example())
    out = tmp_path / "out"
    out.write_bytes(b"")
    assert _run(capsys, "to-json", str(book), "--out", str(out)) == (3, [{"code": "not_a_folder", "where": "out"}])


def test_to_json_refuses_a_folder_that_holds_a_file_of_its_names(tmp_path, capsys):
    # the workbook holds no reaction, and the folder holds a reactions file of its own
    book = _book(tmp_path, capsys, examples.answers_example())
    out = tmp_path / "out"
    out.mkdir()
    (out / "reactions.json").write_bytes(b"{}")
    assert _run(capsys, "to-json", str(book), "--out", str(out)) == (
        3, [{"code": "exists", "where": "reactions.json"}])
    assert sorted(p.name for p in out.iterdir()) == ["reactions.json"]


def _failing_open(monkeypatch: pytest.MonkeyPatch, name: str, error: Exception) -> None:
    real = open

    def opened(path: Any, *args: Any, **kwargs: Any) -> Any:
        if Path(path).name == name:
            raise error
        return real(path, *args, **kwargs)

    monkeypatch.setattr(commands, "open", opened, raising=False)


def test_to_json_removes_what_it_wrote_when_a_write_fails(tmp_path, capsys, monkeypatch):
    book = _book(tmp_path, capsys, examples.answers_example())
    _failing_open(monkeypatch, commands.RECORD_NAME, PermissionError(MARK))
    out = tmp_path / "made" / "out"
    assert _run(capsys, "to-json", str(book), "--out", str(out)) == (
        3, [{"code": "unwritable", "where": "sheet_conversion.json"}])
    assert not (tmp_path / "made").exists()


def test_to_json_removes_what_it_wrote_when_it_stops_on_an_error(tmp_path, capsys, monkeypatch):
    book = _book(tmp_path, capsys, examples.answers_example())
    _failing_open(monkeypatch, commands.RECORD_NAME, RuntimeError(MARK))
    out = tmp_path / "made" / "out"
    assert _run(capsys, "to-json", str(book), "--out", str(out)) == (5, [{"code": "internal"}])
    assert not (tmp_path / "made").exists()


def test_from_json_names_a_destination_it_cannot_write(tmp_path, capsys):
    a = _write(tmp_path / "answers.json", examples.answers_example())
    assert _run(capsys, "from-json", "--answers", str(a), str(tmp_path / "missing" / "case.xlsx")) == (
        3, [{"code": "unwritable", "where": "dest"}])


def test_from_json_refuses_a_record_at_the_destination(tmp_path, capsys):
    a = _write(tmp_path / "answers.json", examples.answers_example())
    book = tmp_path / "case.xlsx"
    assert _run(capsys, "from-json", "--answers", str(a), "--record", str(book), str(book)) == (
        3, [{"code": "same_path", "where": "record"}])
    assert not book.exists()


def test_from_json_removes_the_workbook_when_its_record_fails(tmp_path, capsys, monkeypatch):
    a = _write(tmp_path / "answers.json", examples.answers_example())
    _failing_open(monkeypatch, "record.json", PermissionError(MARK))
    book = tmp_path / "case.xlsx"
    code, lines = _run(capsys, "from-json", "--answers", str(a), "--record", str(tmp_path / "record.json"), str(book))
    assert (code, lines) == (3, [{"code": "unwritable", "where": "record"}])
    assert not book.exists()


def test_from_json_writes_its_record_with_the_hashes_of_what_it_read_and_wrote(tmp_path, capsys):
    a = _write(tmp_path / "answers.json", examples.answers_full())
    r = _write(tmp_path / "reactions.json", examples.reactions_full())
    book = tmp_path / "case.xlsx"
    record = tmp_path / "sheet_conversion.json"
    argv = ["from-json", "--answers", str(a), "--reactions", str(r), "--record", str(record), str(book)]
    assert _run(capsys, *argv) == (0, [])
    content = json.loads(record.read_text(encoding="ascii"))
    assert content["content_held"] is True
    assert content["listed"] == {"key_order": 0, "absent_key": 0}
    assert content["workbook"]["sha256"] == hashlib.sha256(book.read_bytes()).hexdigest()
    assert [i["sha256"] for i in content["inputs"]] == [
        hashlib.sha256(p.read_bytes()).hexdigest() for p in (a, r)]


def test_a_closed_standard_output_leaves_the_exit_code_alone(tmp_path, capsys, monkeypatch):
    silenced = []

    def closed(line: Any) -> None:
        raise BrokenPipeError

    monkeypatch.setattr(cli, "_print", closed)
    monkeypatch.setattr(cli, "_silence_stdout", lambda: silenced.append(True))
    dest = tmp_path / "empty.xlsx"
    dest.write_bytes(b"")
    assert cli.main(["new", str(dest)]) == 3
    assert silenced == [True]


def test_fill_stops_on_a_source_sheet_whose_values_are_not_a_list(tmp_path, capsys):
    source = tmp_path / "source.json"
    source.write_bytes(commands.dump(examples.source_sheet() | {"values": {"p01": MARK}}))
    answers = examples.answers_example()
    answers["source_sheet_sha256"] = hashlib.sha256(source.read_bytes()).hexdigest()
    book = _book(tmp_path, capsys, answers)
    wb = openpyxl.load_workbook(book)
    wb["values"][f"{_letter('values', 'source_ref')}2"].value = None
    wb.save(book)
    out = tmp_path / "out"
    code, lines = _run(capsys, "to-json", str(book), "--out", str(out), "--source-sheet", str(source))
    assert (code, lines) == (3, [{"code": "no_match", "sheet": "values", "cell": "N2"}])
    assert not out.exists()


@pytest.mark.parametrize(
    "data",
    [
        b'{"a": 1, "b": [2.5, "x", true, null, {"c": -0.0}]}',
        b'{"a": 1, "a": 2}',
        b'{"a": NaN}',
        b'{"a": -Infinity}',
        b'{"a": 1e400}',
        b'{"a": ' + b"9" * 400 + b"}",
        b'\xff{"a": 1}',
        b'\xef\xbb\xbf{"a": 1}',
        b'{"a": "\\ud800"}',
        b"[" * 100000 + b"]" * 100000,
    ],
    ids=["plain", "key_twice", "nan", "infinity", "float_too_large", "int_too_large", "not_utf8", "bom",
         "lone_surrogate", "deep"],
)
def test_the_converter_reads_json_as_strictly_as_the_loaders_do(tmp_path, data):
    path = tmp_path / "file.json"
    path.write_bytes(data)
    try:
        theirs: tuple[Any, ...] = ("read", design_basis.load_json(path))
    except Exception:  # noqa: BLE001 - any refusal of the loaders' reader
        theirs = ("refused",)
    try:
        ours: tuple[Any, ...] = ("read", commands.parse_json(data))
    except ValueError:
        ours = ("refused",)
    assert ours == theirs


# -- files that are not workbooks; the formats of a cell (readers A and B) -----------------


def test_a_workbook_is_read_whatever_its_file_is_named(tmp_path, capsys):
    book = _book(tmp_path, capsys, examples.answers_example())
    for name in ("case.xls", "case"):
        (tmp_path / name).write_bytes(book.read_bytes())
        assert _run(capsys, "check", str(tmp_path / name)) == (0, [])


def test_a_file_that_is_no_workbook_is_refused_as_such(tmp_path, capsys):
    a = _write(tmp_path / "answers.json", examples.answers_example())
    assert _run(capsys, "check", str(a)) == (3, [{"code": "not_xlsx", "file": "workbook", "where": "file"}])
    book = _book(tmp_path, capsys, examples.answers_example())
    _rewrite(book, "xl/worksheets/sheet1.xml", lambda text: text[: len(text) // 2])
    assert _run(capsys, "check", str(book)) == (3, [{"code": "not_xlsx", "file": "workbook", "where": "file"}])
    assert _run(capsys, "check", str(tmp_path / "missing.xlsx")) == (
        3, [{"code": "unreadable", "file": "workbook", "where": "file"}])


def test_check_reads_only_the_cells_that_the_file_holds(tmp_path, capsys):
    # a style on the sheet's last cell makes the used range the whole sheet
    book = _book(tmp_path, capsys, examples.answers_example())
    wb = openpyxl.load_workbook(book)
    wb["values"]["XFD1048576"].number_format = "0.00"
    wb.save(book)
    start = time.monotonic()
    assert _run(capsys, "check", str(book)) == (0, [])
    assert time.monotonic() - start < 60


def test_check_refuses_a_number_in_a_built_in_format_that_openpyxl_does_not_know(tmp_path, capsys):
    # id 30 is a date format of an East Asian locale; openpyxl reads it as General
    assert 30 not in BUILTIN_FORMATS
    book = _book(tmp_path, capsys, examples.answers_example())
    wb = openpyxl.load_workbook(book)
    wb["values"]["G2"].number_format = "0.000"
    wb.save(book)
    _rewrite(book, "xl/styles.xml", lambda text: re.sub(r'(<xf\b[^>]*\bnumFmtId=")164(")', r"\g<1>30\g<2>", text))
    assert openpyxl.load_workbook(book)["values"]["G2"].number_format == "General"
    assert _run(capsys, "check", str(book)) == (3, [{"code": "number_format", "sheet": "values", "cell": "G2"}])


@pytest.mark.parametrize(
    ("number_format", "misleading"),
    [
        ("General", False), ("", False), ("0", False), ("0.00", False), ("#,##0", False), ("#,##0.00", False),
        ('0.00 "kg"', False), ("0.00_);(0.00)", False), ("0.000E+00", False), ('"%"0', False), ("0\\%", False),
        ("0;-0", False), ("0;-0;0", False), ("@", False),
        ("0%", True), ("0.0%", True), ("[Red]0.0%", True), ("0,", True), ("#,##0,", True), ("0.0,,", True),
        (";;;", True), ("0;-0;;@", True), ("0;;", True), (";", True),
    ],
)
def test_a_format_that_shows_a_number_other_than_it_is_is_found(number_format, misleading):
    assert reader.misleading_format(number_format) is misleading


def test_check_refuses_a_format_that_hides_a_number(tmp_path, capsys):
    book = _book(tmp_path, capsys, examples.answers_example())
    wb = openpyxl.load_workbook(book)
    wb["values"]["G2"].number_format = ";;;"
    wb.save(book)
    assert _run(capsys, "check", str(book)) == (3, [{"code": "number_format", "sheet": "values", "cell": "G2"}])


# -- texts that a cell cannot hold (readers A and B) ----------------------------------------


@pytest.mark.parametrize(
    ("text", "code"),
    [("   ", "blank_text"), ("\t", "blank_text"), ("F\uffff", "text"), ("F\ud800", "text"), ("F\r1", "text"),
     ("F_x000D_1", "text"), ("", "empty_text")],
    ids=["spaces", "tab", "uffff", "surrogate", "carriage_return", "escape", "empty"],
)
def test_from_json_refuses_a_text_that_a_cell_cannot_hold(tmp_path, capsys, text, code):
    answers = examples.answers_example()
    answers["values"][0]["location"]["label"] = text
    a = _write(tmp_path / "answers.json", answers)
    book = tmp_path / "case.xlsx"
    assert _run(capsys, "from-json", "--answers", str(a), str(book)) == (
        3, [{"code": code, "file": "answers", "where": "values[0].location.label", "rule": tables.RULES[code]}])
    assert not book.exists()


def test_from_json_refuses_a_text_that_xml_cannot_hold_in_an_id(tmp_path, capsys):
    answers = examples.answers_full()
    answers["columns"][0]["stages"]["id"] = "a\uffff"
    a = _write(tmp_path / "answers.json", answers)
    assert _run(capsys, "from-json", "--answers", str(a), str(tmp_path / "case.xlsx")) == (
        3, [{"code": "text", "file": "answers", "where": "columns[0].stages.id", "rule": tables.RULES["text"]}])


def test_from_json_names_both_the_cell_and_the_key_of_a_space_at_the_end_of_an_id(tmp_path, capsys):
    answers = examples.answers_example()
    answers["values"][0]["id"] += " "
    a = _write(tmp_path / "answers.json", answers)
    code, lines = _run(capsys, "from-json", "--answers", str(a), str(tmp_path / "case.xlsx"))
    assert code == 3
    assert lines == [{"code": "spaces", "sheet": "values", "cell": "L2", "file": "answers", "where": "values[0].id",
                      "rule": tables.RULES["spaces"]}]


def test_check_refuses_spaces_at_the_end_of_a_reference_and_an_escape_in_a_text(tmp_path, capsys):
    book = _full(tmp_path, capsys)
    wb = openpyxl.load_workbook(book)
    wb["columns"]["D2"].value = wb["columns"]["D2"].value + " "
    wb["values"]["C3"].value = "F_x000D_1"
    wb["reactions"]["D2"].value = " " + wb["reactions"]["D2"].value + " "
    wb.save(book)
    code, lines = _run(capsys, "check", str(book))
    assert code == 3
    assert {"code": "spaces", "sheet": "columns", "cell": "D2", "rule": tables.RULES["spaces"]} in lines
    assert {"code": "text", "sheet": "values", "cell": "C3", "rule": tables.RULES["text"]} in lines
    # a prose cell (the rate law's form) may hold spaces at its ends
    assert not [line for line in lines if line.get("sheet") == "reactions"]


def test_the_cell_rules_of_a_text(tmp_path):
    label = cat.sheet("values").column("label")
    note = cat.sheet("reactions").column("kinetics_note")
    assert label.trimmed and not note.trimmed
    assert tables.cell_problem(cat.TEXT, label, "F-1") is None
    assert tables.cell_problem(cat.TEXT, label, " F-1") == "spaces"
    assert tables.cell_problem(cat.TEXT, note, " a note ") is None
    assert tables.cell_problem(cat.TEXT, note, " \u3000 ") == "blank_text"
    assert tables.cell_problem(cat.TEXT, note, "a" * (tables.TEXT_LIMIT + 1)) == "text"
    assert tables.cell_problem(cat.TEXT, note, "a\tb\nc") is None


# -- keys given twice, rows that nothing names, empty cells (readers A, B and C) ------------


def test_check_names_a_limit_a_question_and_a_column_given_twice(tmp_path, capsys):
    book = _full(tmp_path, capsys)
    wb = openpyxl.load_workbook(book)
    wb["limits"]["A3"].value = wb["limits"]["A2"].value
    wb["answers_to_questions"]["A3"].value = wb["answers_to_questions"]["A2"].value
    ws = wb["columns"]
    ws["A3"].value = ws["A2"].value
    for cell in ("B3", "C3", "D3"):
        ws[cell].value = "not given"
    wb.save(book)
    code, lines = _run(capsys, "check", str(book))
    assert code == 3
    for sheet in ("limits", "answers_to_questions", "columns"):
        assert {"code": "duplicate", "sheet": sheet, "cell": "A3", "rule": tables.RULES["duplicate"]} in lines


def test_check_names_a_stage_count_that_no_column_names(tmp_path, capsys):
    answers = examples.answers_full()
    book = _book(tmp_path, capsys, answers, examples.reactions_full())
    row = _row_of(book, "values", "id", answers["columns"][0]["stages"]["id"])
    wb = openpyxl.load_workbook(book)
    wb["columns"]["B2"].value = "not given"
    wb.save(book)
    assert _run(capsys, "check", str(book)) == (
        3, [{"code": "orphan", "sheet": "values", "cell": f"A{row}", "rule": tables.RULE_COLUMN_ROW}])


def test_check_names_a_question_without_its_id_or_its_answer(tmp_path, capsys):
    book = _full(tmp_path, capsys)
    wb = openpyxl.load_workbook(book)
    ws = wb["answers_to_questions"]
    ws["A2"].value = None
    for column in range(3, len(cat.sheet("answers_to_questions").columns) + 1):
        ws.cell(3, column).value = None
    wb.save(book)
    code, lines = _run(capsys, "check", str(book))
    assert code == 3
    rule = tables.RULE_QUESTION
    assert {"code": "empty", "sheet": "answers_to_questions", "cell": "A2", "rule": rule} in lines
    assert {"code": "empty", "sheet": "answers_to_questions", "cell": "B3", "rule": rule} in lines


def test_a_reactions_file_needs_its_version(tmp_path, capsys):
    book = _full(tmp_path, capsys)
    wb = openpyxl.load_workbook(book)
    wb["case"][f"{_letter('case', 'reactions_version')}2"].value = None
    wb.save(book)
    assert _run(capsys, "check", str(book)) == (
        3, [{"code": "empty", "sheet": "case", "cell": "C2", "rule": tables.RULE_VERSION}])
    reactions = examples.reactions_full()
    del reactions["version"]
    a = _write(tmp_path / "answers.json", examples.answers_full())
    r = _write(tmp_path / "reactions.json", reactions)
    assert _run(capsys, "roundtrip", "--answers", str(a), "--reactions", str(r)) == (
        3, [{"code": "shape", "file": "reactions", "where": "version", "rule": tables.RULE_VERSION}])


def test_a_loader_problem_at_an_empty_cell_names_that_cell(tmp_path, capsys):
    book = _book(tmp_path, capsys, examples.answers_example())
    wb = openpyxl.load_workbook(book)
    for column in ("purity", "purity_id", "purity_source", "purity_source_ref", "purity_rule"):
        wb["product"][f"{_letter('product', column)}2"].value = None
    wb["columns"]["B2"].value = None
    wb.save(book)
    out = tmp_path / "out"
    code, lines = _run(capsys, "to-json", str(book), "--out", str(out))
    assert code == 3
    assert {"code": "answers_loader", "sheet": "product", "cell": "C2", "file": "answers",
            "where": "product.purity", "loader_code": "format"} in lines
    assert {"code": "answers_loader", "sheet": "columns", "cell": "B2", "file": "answers",
            "where": "columns[0].stages", "loader_code": "format"} in lines
    assert not out.exists()


# -- numbers (reader A) --------------------------------------------------------------------


def test_a_negative_zero_comes_back_as_zero_and_is_named_by_its_place(tmp_path, capsys):
    answers = examples.answers_example()
    answers["values"][2]["value"] = -0.0
    a = _write(tmp_path / "answers.json", answers)
    assert _run(capsys, "roundtrip", "--answers", str(a)) == (
        0, [{"code": "number_type", "file": "answers", "where": "values[2].value"}])


# -- key order (exit 6), the limits absence (exit 7), and the refusals that stay ------------
# (the advising session's rulings of 20:36, 21:04 and 21:11, amendment 128, A.9 and A.20)


def _reversed(mapping: dict[str, Any]) -> dict[str, Any]:
    return dict(reversed(list(mapping.items())))


def _shuffled() -> tuple[dict[str, Any], dict[str, Any]]:
    answers = examples.answers_example()
    answers["values"][0] = _reversed(answers["values"][0])
    reactions = examples.reactions_full()
    reactions["reactions"][0]["kinetics"] = _reversed(reactions["reactions"][0]["kinetics"])
    return answers, reactions


def _argv(tmp_path: Path, answers: Any, reactions: Any) -> list[str]:
    return ["--answers", str(_write(tmp_path / "answers.json", answers)),
            "--reactions", str(_write(tmp_path / "reactions.json", reactions))]


def _folder(tmp_path: Path, name: str) -> Path:
    folder = tmp_path / name
    folder.mkdir()
    return folder


def _original_book(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> Path:
    return _book(_folder(tmp_path, "book"), capsys, examples.answers_example(), examples.reactions_full())


def _no_limits() -> dict[str, Any]:
    reactions = examples.reactions_full()
    del reactions["limits"]
    return reactions


def _empty_limits() -> dict[str, Any]:
    reactions = examples.reactions_full()
    reactions["limits"] = []
    return reactions


_KEY_ORDER = tables.RULES["key_order"]
_FOUND = [{"code": "key_order", "file": "answers", "where": "values[0]", "rule": _KEY_ORDER},
          {"code": "key_order", "file": "reactions", "where": "reactions[0].kinetics", "rule": _KEY_ORDER}]
_COUNTS = {"code": "counts", "key_order": 2, "absent_key": 0}
_ABSENT = {"code": "absent_key", "file": "reactions", "where": "limits", "rule": tables.RULES["absent_key"]}
_ONE_ABSENCE = {"code": "counts", "key_order": 0, "absent_key": 1}


def test_identical_files_end_with_exit_0(tmp_path, capsys):
    argv = _argv(tmp_path, examples.answers_example(), examples.reactions_full())
    assert _run(capsys, "roundtrip", *argv) == (0, [])
    book = tmp_path / "case.xlsx"
    assert _run(capsys, "from-json", *argv, str(book)) == (0, [])
    assert _run(capsys, "compare", "--workbook", str(book), *argv) == (0, [])


def test_keys_in_another_order_alone_end_with_exit_6_and_are_counted(tmp_path, capsys):
    argv = _argv(tmp_path, *_shuffled())
    assert commands.KEY_ORDER == 6
    assert _run(capsys, "roundtrip", *argv) == (6, [*_FOUND, _COUNTS])
    book = _original_book(tmp_path, capsys)
    assert _run(capsys, "compare", "--workbook", str(book), *argv) == (6, [*_FOUND, _COUNTS])


def test_from_json_writes_the_twin_at_6_and_its_record_counts_the_two_kinds(tmp_path, capsys):
    argv = _argv(tmp_path, *_shuffled())
    book, record = tmp_path / "case.xlsx", tmp_path / "sheet_conversion.json"
    assert _run(capsys, "from-json", *argv, "--record", str(record), str(book)) == (6, [*_FOUND, _COUNTS])
    assert json.loads(record.read_text(encoding="ascii"))["listed"] == {"key_order": 2, "absent_key": 0}
    # the twin holds the keys in the formats' order: 6 against its files, 0 against that order
    assert _run(capsys, "compare", "--workbook", str(book), *argv) == (6, [*_FOUND, _COUNTS])
    plain = _argv(_folder(tmp_path, "plain"), examples.answers_example(), examples.reactions_full())
    assert _run(capsys, "compare", "--workbook", str(book), *plain) == (0, [])


def test_a_reactions_file_without_limits_ends_with_exit_7_and_gets_its_twin(tmp_path, capsys):
    assert commands.ABSENT_KEY == 7
    argv = _argv(tmp_path, examples.answers_example(), _no_limits())
    assert _run(capsys, "roundtrip", *argv) == (7, [_ABSENT, _ONE_ABSENCE])
    book, record = tmp_path / "case.xlsx", tmp_path / "sheet_conversion.json"
    assert _run(capsys, "from-json", *argv, "--record", str(record), str(book)) == (7, [_ABSENT, _ONE_ABSENCE])
    assert json.loads(record.read_text(encoding="ascii"))["listed"] == {"key_order": 0, "absent_key": 1}
    # the twin holds an empty list of limits: 7 against its file, 0 against a file that gives one
    assert _run(capsys, "compare", "--workbook", str(book), *argv) == (7, [_ABSENT, _ONE_ABSENCE])
    given = _argv(_folder(tmp_path, "empty"), examples.answers_example(), _empty_limits())
    assert _run(capsys, "compare", "--workbook", str(book), *given) == (0, [])


def test_keys_in_another_order_with_the_limits_absence_end_with_exit_7(tmp_path, capsys):
    answers, reactions = _shuffled()
    del reactions["limits"]
    argv = _argv(tmp_path, answers, reactions)
    lines = [_FOUND[0], _ABSENT, _FOUND[1], {"code": "counts", "key_order": 2, "absent_key": 1}]
    assert _run(capsys, "roundtrip", *argv) == (7, lines)
    book = tmp_path / "case.xlsx"
    assert _run(capsys, "from-json", *argv, str(book)) == (7, lines)
    assert _run(capsys, "compare", "--workbook", str(book), *argv) == (7, lines)


def test_a_null_list_of_limits_stays_refused(tmp_path, capsys):
    # only the absence of the key is given exit 7 (the ruling of 21:11, item 2)
    reactions = examples.reactions_full()
    reactions["limits"] = None
    argv = _argv(tmp_path, examples.answers_example(), reactions)
    refused = (3, [{"code": "shape", "file": "reactions", "where": "limits"}])
    assert _run(capsys, "roundtrip", *argv) == refused
    assert _run(capsys, "from-json", *argv, str(tmp_path / "case.xlsx")) == refused
    assert not (tmp_path / "case.xlsx").exists()


def test_another_difference_wins_over_key_order(tmp_path, capsys):
    answers, reactions = _shuffled()
    answers["values"][2]["value"] = 41
    argv = _argv(tmp_path, answers, reactions)
    book = _original_book(tmp_path, capsys)
    assert _run(capsys, "compare", "--workbook", str(book), *argv) == (
        4, [*_FOUND, {"code": "differs", "file": "answers", "where": "values[2].value"}, _COUNTS])
    # a refusal of the file wins too: nothing is compared
    answers, reactions = _shuffled()
    answers["values"][0][MARK] = 1
    position = len(answers["values"][0]) - 1
    assert _run(capsys, "roundtrip", *_argv(tmp_path, answers, reactions)) == (
        3, [{"code": "unknown_key", "file": "answers", "where": f"values[0][{position}]"}])


def test_another_difference_wins_over_the_limits_absence(tmp_path, capsys):
    book = _book(_folder(tmp_path, "book"), capsys, examples.answers_example(), _empty_limits())
    answers = examples.answers_example()
    answers["values"][2]["value"] = 41
    argv = _argv(tmp_path, answers, _no_limits())
    assert _run(capsys, "compare", "--workbook", str(book), *argv) == (
        4, [_ABSENT, {"code": "differs", "file": "answers", "where": "values[2].value"}, _ONE_ABSENCE])
    # a refusal of the file wins too: nothing is compared, and from-json writes no twin
    answers = examples.answers_example()
    answers["values"][0][MARK] = 1
    position = len(answers["values"][0]) - 1
    argv = _argv(tmp_path, answers, _no_limits())
    refused = (3, [{"code": "unknown_key", "file": "answers", "where": f"values[0][{position}]"}])
    assert _run(capsys, "roundtrip", *argv) == refused
    assert _run(capsys, "from-json", *argv, str(tmp_path / "case.xlsx")) == refused
    assert not (tmp_path / "case.xlsx").exists()


def test_the_two_loaders_on_shuffled_keys_and_on_the_two_absences(tmp_path):
    # amendment 128's condition (A.9), on made-up files: read_reactions reads shuffled keys
    # and a file without limits as the formats' forms; load_answers hands each object's keys
    # on in the file's order and keeps an absent value apart from null; the basis stage
    # writes the files as it reads them into its prompt (W-S1's note, Requests, items 2, 3)
    read = reaction_step.read_reactions
    shuffled = _reversed(examples.reactions_full())
    shuffled["reactions"][0] = _reversed(shuffled["reactions"][0])
    shuffled["reactions"][0]["kinetics"] = _reversed(shuffled["reactions"][0]["kinetics"])
    shuffled["limits"][1] = _reversed(shuffled["limits"][1])
    assert read(_write(tmp_path / "r0.json", examples.reactions_full())) == read(_write(tmp_path / "r1.json", shuffled))
    no_limits = examples.reactions_full()
    del no_limits["limits"]
    empty = examples.reactions_full()
    empty["limits"] = []
    assert read(_write(tmp_path / "r2.json", no_limits)) == read(_write(tmp_path / "r3.json", empty))
    load = spec_answers.load_answers
    moved = examples.answers_example()
    moved["values"][0] = _reversed(moved["values"][0])
    first = load(_write(tmp_path / "a0.json", examples.answers_example())).data
    second = load(_write(tmp_path / "a1.json", moved)).data
    assert first == second
    assert list(second["values"][0]) == list(moved["values"][0]) != list(first["values"][0])
    no_value = examples.answers_example()
    del no_value["values"][4]["value"]
    third = load(_write(tmp_path / "a2.json", no_value)).data
    assert third != first
    assert "value" not in third["values"][4] and first["values"][4]["value"] is None


def test_the_order_of_a_mapping_of_names_is_kept(tmp_path, capsys):
    # a composition's and a reaction's components are rows, and rows keep their order
    answers = examples.answers_example()
    answers["values"][1]["value"] = _reversed(answers["values"][1]["value"])
    reactions = examples.reactions_full()
    reactions["reactions"][0]["stoichiometry"] = _reversed(reactions["reactions"][0]["stoichiometry"])
    argv = ["--answers", str(_write(tmp_path / "answers.json", answers)),
            "--reactions", str(_write(tmp_path / "reactions.json", reactions))]
    assert _run(capsys, "roundtrip", *argv) == (0, [])


def test_a_default_entry_without_its_value_key_is_refused_with_its_rule_and_gets_no_twin(tmp_path, capsys):
    # code reads the missing key otherwise than null (the ruling of 21:11, item 3)
    answers = examples.answers_example()
    assert answers["values"][4]["source"] == "DEFAULT"
    del answers["values"][4]["value"]
    refused = (3, [{"code": "shape", "file": "answers", "where": "values[4].value",
                    "rule": tables.RULE_DEFAULT_VALUE}])
    a = _write(tmp_path / "answers.json", answers)
    book = tmp_path / "case.xlsx"
    assert _run(capsys, "from-json", "--answers", str(a), str(book)) == refused
    assert not book.exists()
    assert _run(capsys, "roundtrip", "--answers", str(a)) == refused
    # with keys in another order and the limits absence, the refusal still wins
    shuffled, reactions = _shuffled()
    del shuffled["values"][4]["value"]
    del reactions["limits"]
    argv = _argv(_folder(tmp_path, "both"), shuffled, reactions)
    assert _run(capsys, "from-json", *argv, str(book)) == refused
    assert not book.exists()
    assert _run(capsys, "roundtrip", *argv) == refused
    # compare converts no file: a workbook of the null form differs from it (exit 4)
    twin = _book(_folder(tmp_path, "twin"), capsys, examples.answers_example())
    assert _run(capsys, "compare", "--workbook", str(twin), "--answers", str(a)) == (
        4, [{"code": "extra", "file": "answers", "where": "values[4].value"}])


def test_a_limits_unit_outside_the_formats_units_is_named_with_its_rule(tmp_path, capsys):
    reactions = examples.reactions_full()
    reactions["limits"][0]["unit"] = MARK
    argv = ["--answers", str(_write(tmp_path / "answers.json", examples.answers_full())),
            "--reactions", str(_write(tmp_path / "reactions.json", reactions))]
    assert _run(capsys, "from-json", *argv, str(tmp_path / "case.xlsx")) == (
        3, [{"code": "not_in_list", "sheet": "limits", "cell": f"{_letter('limits', 'unit')}2",
             "file": "reactions", "where": "limits[0].unit", "rule": tables.RULES["not_in_list"]}])


def test_two_reactions_of_one_name_and_two_limits_of_one_id_are_named_with_their_rule(tmp_path, capsys):
    reactions = examples.reactions_full()
    reactions["reactions"][1]["name"] = reactions["reactions"][0]["name"]
    reactions["limits"][1]["id"] = reactions["limits"][0]["id"]
    argv = ["--answers", str(_write(tmp_path / "answers.json", examples.answers_full())),
            "--reactions", str(_write(tmp_path / "reactions.json", reactions))]
    code, lines = _run(capsys, "from-json", *argv, str(tmp_path / "case.xlsx"))
    assert code == 3
    rule = tables.RULES["duplicate"]
    assert {"code": "duplicate", "sheet": "reactions", "cell": "A3", "file": "reactions",
            "where": "reactions[1].name", "rule": rule} in lines
    assert {"code": "duplicate", "sheet": "limits", "cell": "A3", "file": "reactions",
            "where": "limits[1].id", "rule": rule} in lines


def test_from_json_names_a_stage_count_that_no_column_holds_with_its_rule(tmp_path, capsys):
    answers = examples.answers_example()
    answers["values"].append({"id": "a20", "quantity": "stage_count", "location": {"kind": "column", "label": "COL-1"},
                              "value": 20, "unit": "", "stage_basis": "theoretical", "source": "answer"})
    a = _write(tmp_path / "answers.json", answers)
    assert _run(capsys, "from-json", "--answers", str(a), str(tmp_path / "case.xlsx")) == (
        3, [{"code": "orphan", "sheet": "values", "cell": "A7", "file": "answers", "where": "values[5].quantity",
             "rule": tables.RULE_COLUMN_ROW}])


def test_from_json_names_a_question_without_its_id_or_its_answer_with_its_rule(tmp_path, capsys):
    answers = examples.answers_full()
    del answers["answers_to_questions"][0]["id"]
    del answers["answers_to_questions"][1]["answer"]
    a = _write(tmp_path / "answers.json", answers)
    rule = tables.RULE_QUESTION
    assert _run(capsys, "from-json", "--answers", str(a), str(tmp_path / "case.xlsx")) == (
        3, [{"code": "shape", "file": "answers", "where": "answers_to_questions[0].id", "rule": rule},
            {"code": "shape", "file": "answers", "where": "answers_to_questions[1].answer", "rule": rule}])


def test_every_rule_is_plain_text_without_a_value():
    rules = [*tables.RULES.values(), tables.RULE_VERSION, tables.RULE_DEFAULT_VALUE,
             tables.RULE_QUESTION, tables.RULE_COLUMN_ROW, tables.RULE_RANGE_NOTE]
    for rule in rules:
        assert rule.isascii() and rule == rule.strip() and "\n" not in rule
    line = tables.Problem("duplicate", sheet="limits", cell="A3", rule=tables.RULE_QUESTION).line()
    assert line == {"code": "duplicate", "sheet": "limits", "cell": "A3", "rule": tables.RULE_QUESTION}
    assert tables.Problem("reference", sheet="limits", cell="A3").line() == {
        "code": "reference", "sheet": "limits", "cell": "A3"}
