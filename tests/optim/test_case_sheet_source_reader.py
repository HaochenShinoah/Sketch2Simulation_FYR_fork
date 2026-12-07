"""Stand-in tests of the strict reader of the source workbook ``source_CASE.xlsx`` and of its two
commands (amendment 226, 226.6 item 6; amendment 228, 228.3 item 4; amendment 231, 231.9 and
231.10: the one message on the layout, B and C): ``source-from-json`` writes the workbook from
``source.json`` and the image's part of ``drawing.json``, and ``source-compare`` holds a
workbook against the files; the reader names each fault of the structure once, at its sheet
and cell, and never a value.

Made-up values only: the package's examples and made-up changes to them. No file of a case is
read or copied here. Each test writes only into its own tmp_path.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import openpyxl
import pytest

from sketch2sim.optim.case_sheet import __main__ as cli
from sketch2sim.optim.case_sheet import catalogue as cat
from sketch2sim.optim.case_sheet import commands, examples, selfcheck, source_convert
from sketch2sim.optim.case_sheet.tables import RULES, Table, check_cells

MARK = "Zq-mark-5518"
KEY_ORDER_RULE = "the workbook writes the keys of an object in the order of the formats"
IMAGE_SHA = hashlib.sha256(examples.MADE_UP_IMAGE).hexdigest()


def _run(capsys: pytest.CaptureFixture[str], *argv: Any) -> tuple[int, list[dict[str, Any]]]:
    code = cli.main([str(a) for a in argv])
    captured = capsys.readouterr()
    assert "Traceback" not in captured.out + captured.err
    return code, [json.loads(line) for line in captured.out.splitlines() if line.strip()]


def _write(path: Path, obj: Any) -> Path:
    path.write_bytes(commands.dump(obj))
    return path


def _files(folder: Path, source: Any = None, drawing: Any = None) -> tuple[Path, Path]:
    """The made-up source file (by default the fuller one) and its drawing record."""
    source = examples.source_full() if source is None else source
    drawing = examples.drawing_example(source) if drawing is None else drawing
    return _write(folder / "source.json", source), _write(folder / "drawing.json", drawing)


def _book(folder: Path, capsys: pytest.CaptureFixture[str], *flags: str) -> tuple[Path, Path, Path]:
    """The source workbook of the fuller made-up source, written by ``source-from-json``."""
    source, drawing = _files(folder)
    book = folder / "source_book.xlsx"
    assert _run(capsys, "source-from-json", "--source", source, "--drawing", drawing, *flags, book) == (0, [])
    return book, source, drawing


def _set(book: Path, sheet: str, column: str, row: int, value: Any) -> None:
    wb = openpyxl.load_workbook(book)
    ws = wb[sheet]
    header = [cell.value for cell in ws[1]]
    ws.cell(row, header.index(column) + 1).value = value
    wb.save(book)


def _cell(book: Path, sheet: str, column: str, row: int = 2) -> Any:
    ws = openpyxl.load_workbook(book)[sheet]
    header = [cell.value for cell in ws[1]]
    return ws.cell(row, header.index(column) + 1).value


def _tables() -> dict[str, Table]:
    """The tables of the fuller made-up source and its drawing record."""
    source = examples.source_full()
    tables, problems = source_convert.to_tables(source, examples.drawing_example(source))
    assert problems == []
    return tables


def _row(table: Table, text: Any, column: str = "id") -> tuple[int, dict[str, Any]]:
    """The first row of ``table`` whose cell ``column`` holds ``text``."""
    return next((number, row) for number, row in table.rows if row.get(column) == text)


def _found(tables: dict[str, Table]) -> list[tuple[Any, ...]]:
    """The problems of the cells and of the structure, as the reader finds them."""
    return [(p.code, p.sheet, p.cell) for p in check_cells(tables) + source_convert.from_tables(tables).problems]


# -- the strict reader -----------------------------------------------------------------------


def test_the_reader_builds_the_made_up_source_and_the_image_cells_back_exactly():
    source = examples.source_full()
    built = source_convert.from_tables(_tables())
    assert built.problems == []
    # every key in the format's order, every shape of a value, both flags
    assert commands.dump(built.source) == commands.dump(source)
    assert built.image == examples.drawing_example(source)["images"]


def test_an_empty_cell_is_an_absent_key_but_an_empty_unit_is_the_empty_text():
    tables = _tables()
    del _row(tables["lines"], "p05")[1]["basis"]
    built = source_convert.from_tables(tables)
    assert built.problems == []
    lines = {line["id"]: line for line in built.source["values"]}
    assert "basis" not in lines["p05"]
    # p06 is written with no unit cell: its unit is the empty text
    assert lines["p06"]["unit"] == ""
    assert lines["p15"]["value_added_in_copy"] is True and lines["p17"]["value_added_in_copy"] is False


def test_the_parts_come_back_as_an_object_a_list_and_an_object_with_a_list():
    lines = {line["id"]: line for line in source_convert.from_tables(_tables()).source["values"]}
    assert lines["p02"]["value"] == {"Comp-A": 0.5, "Comp-B": 0.3, "Comp-C": 0.2}
    assert lines["p16"]["value"] == {"Comp-A": [0.125, 0.25], "Comp-B": 3, "Part-X": "an invented text part"}
    assert list(lines["p16"]["value"]) == ["Comp-A", "Comp-B", "Part-X"]
    assert lines["p17"]["value"] == [1.5, 2.5, "n/a"]


@pytest.mark.parametrize(
    ("sheet", "by", "text", "change", "code", "column"),
    [
        ("lines", "id", "p01", lambda r: r.__setitem__("value_text", MARK), "two_values", "value_text"),
        ("lines", "id", "p01", lambda r: r.pop("value"), "empty", "value"),
        ("lines", "id", "p03", lambda r: r.pop("id"), "empty", "id"),
        ("lines", "id", "p03", lambda r: r.__setitem__("id", "p01"), "duplicate", "id"),
        ("lines", "id", "p14", lambda r: r.__setitem__("converted_from", MARK), "reference", "converted_from"),
        ("parts", "line_id", "p02", lambda r: r.__setitem__("line_id", "p01"), "two_values", "line_id"),
        ("parts", "line_id", "p02", lambda r: r.__setitem__("line_id", MARK), "reference", "line_id"),
        ("parts", "line_id", "p02", lambda r: r.pop("line_id"), "empty", "line_id"),
        ("parts", "line_id", "p02", lambda r: r.pop("key"), "empty", "key"),
        ("parts", "line_id", "p17", lambda r: r.pop("value"), "empty", "value"),
        ("parts", "line_id", "p17", lambda r: r.__setitem__("value_text", MARK), "two_values", "value_text"),
        ("source", "case", "example", lambda r: r.pop("case"), "empty", "case"),
        ("source", "case", "example", lambda r: r.pop("citation"), "empty", "citation"),
    ],
    ids=[
        "two_values_in_a_line", "no_value", "no_id", "id_twice", "converted_from_names_no_line",
        "parts_of_a_line_with_a_value", "parts_of_no_line", "part_without_its_line", "half_named_parts",
        "list_element_without_value", "part_with_two_values", "no_case", "no_citation",
    ],
)
def test_the_reader_names_each_fault_once_at_its_cell(sheet, by, text, change, code, column):
    tables = _tables()
    number, row = _row(tables[sheet], text, by)
    change(row)
    assert _found(tables) == [(code, sheet, tables[sheet].cell(number, column))]


def _parts_of(tables: dict[str, Table], line_id: str) -> list[tuple[int, dict[str, Any]]]:
    """The rows of sheet parts of one line, in their order."""
    return [(n, r) for n, r in tables["parts"].rows if r["line_id"] == line_id]


@pytest.mark.parametrize("line_id", ["p17", "p16"], ids=["a_list", "a_list_under_a_name"])
@pytest.mark.parametrize(
    ("position", "code"), [(4, "position"), (0, "position"), (-1, "position"), (1, "duplicate")],
    ids=["past_the_end", "zero", "below_one", "twice"],
)
def test_the_positions_of_a_list_are_one_to_n_each_once(line_id, position, code):
    # 231.9, item 7: p17 is a list of three elements, p16 has a list of two under a name
    tables = _tables()
    number, row = _parts_of(tables, line_id)[1]
    row["position"] = position
    assert _found(tables) == [(code, "parts", tables["parts"].cell(number, "position"))]


def test_the_positions_alone_give_the_order_of_a_list():
    # the rows of each list in reverse order and the rows of a named list set apart: the same file
    tables = _tables()
    p16 = [row for _, row in _parts_of(tables, "p16")]
    p17 = [row for _, row in _parts_of(tables, "p17")]
    others = [row for _, row in tables["parts"].rows if row["line_id"] not in ("p16", "p17")]
    tables["parts"].rows = list(enumerate([p16[1], *p17[::-1], p16[2], p16[3], *others, p16[0]], 2))
    built = source_convert.from_tables(tables)
    assert check_cells(tables) == [] and built.problems == []
    assert commands.dump(built.source) == commands.dump(examples.source_full())


def test_the_keys_of_an_object_come_in_the_order_of_their_first_rows():
    tables = _tables()
    p16 = [row for _, row in _parts_of(tables, "p16")]
    others = [row for _, row in tables["parts"].rows if row["line_id"] != "p16"]
    tables["parts"].rows = list(enumerate([p16[3], p16[2], p16[1], p16[0], *others], 2))
    built = source_convert.from_tables(tables)
    assert built.problems == []
    lines = {line["id"]: line for line in built.source["values"]}
    assert list(lines["p16"]["value"]) == ["Part-X", "Comp-B", "Comp-A"]
    assert lines["p16"]["value"]["Comp-A"] == [0.125, 0.25]


def test_a_sort_of_the_parts_changes_the_order_of_an_objects_keys_and_compare_lists_it(tmp_path, capsys):
    # 231.10, items 3 and 8: the README says why a sort of sheet parts gives exit 6
    book, source, _ = _book(tmp_path, capsys)
    wb = openpyxl.load_workbook(book)
    ws = wb["parts"]
    rows = [[cell.value for cell in row] for row in ws.iter_rows(min_row=2)]
    p16 = [row for row in rows if row[0] == "p16"]
    others = [row for row in rows if row[0] != "p16"]
    for number, values in enumerate([p16[3], p16[2], p16[1], p16[0], *others], 2):
        for index, value in enumerate(values, 1):
            ws.cell(number, index).value = value
    wb.save(book)
    assert _run(capsys, "source-compare", "--workbook", book, "--source", source) == (6, [
        {"code": "key_order", "file": "source", "where": "values[15].value", "rule": KEY_ORDER_RULE},
        {"code": "counts", "key_order": 1, "absent_key": 0},
    ])


def test_a_name_without_a_position_appears_once_among_the_parts_of_one_value():
    tables = _tables()
    number, row = _parts_of(tables, "p02")[1]
    row["key"] = "Comp-A"
    assert _found(tables) == [("duplicate", "parts", tables["parts"].cell(number, "key"))]


@pytest.mark.parametrize("index", [1, 2], ids=["an_element_loses_its_position", "a_named_value_joins_a_list"])
def test_a_name_is_one_value_or_the_elements_of_one_list_never_both(index):
    # p16: Comp-A at positions 1 and 2, then Comp-B without a position
    tables = _tables()
    number, row = _parts_of(tables, "p16")[index]
    if index == 1:
        del row["position"]
    else:
        row["key"] = "Comp-A"
    assert _found(tables) == [("empty", "parts", tables["parts"].cell(number, "position"))]


def test_a_row_of_sheet_source_other_than_row_2_is_outside_the_table():
    tables = _tables()
    tables["source"].rows.append((3, {"case": MARK}))
    assert _found(tables) == [("outside_table", "source", tables["source"].cell(3, "case"))]


def test_a_second_production_target_is_named_at_its_class_cell():
    # the loader's check_source names no place for it; the reader names each one after the first
    # (p09, the first, stands in row 10; p12 in row 13)
    tables = _tables()
    number, row = _row(tables["lines"], "p12")
    row["class"] = cat.TARGET_CLASS
    found = check_cells(tables) + source_convert.from_tables(tables).problems
    assert [(p.code, p.sheet, p.cell, p.rule) for p in found] == [
        ("duplicate", "lines", tables["lines"].cell(number, "class"), source_convert.RULE_TARGET),
    ]


@pytest.mark.parametrize(
    ("sheet", "column", "change"),
    [("parts", "line_id", lambda text: text + " "), ("lines", "converted_from", lambda text: " " + text)],
    ids=["line_id_with_a_space_after", "converted_from_with_a_space_before"],
)
def test_a_reference_with_a_space_at_an_end_is_named_once_by_its_cell(sheet, column, change):
    # its cell's rule names it (spaces); the reader names it again neither as a reference to no
    # line nor, for line_id, its line as a line without a value
    tables = _tables()
    number, row = _parts_of(tables, "p02")[1] if sheet == "parts" else _row(tables["lines"], "p14")
    row[column] = change(row[column])
    assert _found(tables) == [("spaces", sheet, tables[sheet].cell(number, column))]


def test_a_stray_key_on_an_element_of_a_list_is_named_out_of_place():
    # p17 is a list of three elements: the one row with a key is the smaller group, named at its key
    tables = _tables()
    number, row = _parts_of(tables, "p17")[1]
    row["key"] = "Comp-A"
    assert _found(tables) == [("orphan", "parts", tables["parts"].cell(number, "key"))]


@pytest.mark.parametrize(("sheet", "column"), [("parts", "position"), ("lines", "value")], ids=["position", "value"])
def test_an_int_too_large_for_a_float_is_no_number_of_a_cell(sheet, column):
    # a file made by hand can hold one; its cell is named, and the check does not stop
    tables = _tables()
    number, row = _parts_of(tables, "p17")[1] if sheet == "parts" else _row(tables["lines"], "p01")
    row[column] = 10**400
    assert _found(tables) == [("not_number", sheet, tables[sheet].cell(number, column))]


@pytest.mark.parametrize(
    ("sheet", "by", "text", "column", "value", "code"),
    [
        ("lines", "id", "p01", "unit", 5, "not_text"),
        ("lines", "id", "p06", "value_text", 5, "not_text"),
        ("lines", "id", "p01", "value", "1000", "number_text"),
        ("lines", "id", "p01", "value", "a made-up text", "not_number"),
        ("parts", "line_id", "p02", "value", "0.5", "number_text"),
        ("parts", "line_id", "p02", "value", "a made-up text", "not_number"),
        ("lines", "id", "p15", "value_added_in_copy", "yes", "not_in_list"),
        ("source", "case", "example", "citation", 7, "not_text"),
    ],
    ids=["number_in_unit", "number_in_value_text", "number_text", "text_in_a_number_cell", "number_text_of_a_part",
         "text_in_a_parts_number_cell", "flag_outside_its_list", "number_in_citation"],
)
def test_the_cells_kinds_are_checked_as_the_case_workbooks(sheet, by, text, column, value, code):
    # a number in a text column and any text in a column value are refused (231.8, item 7; 231.9, item 1)
    tables = _tables()
    number, row = _row(tables[sheet], text, by)
    row[column] = value
    assert _found(tables) == [(code, sheet, tables[sheet].cell(number, column))]


def _text_row(tables: dict[str, Table], sheet: str) -> tuple[int, dict[str, Any]]:
    """A row whose value is a text: line p10 (a name), or the third element of the list p17."""
    return _row(tables["lines"], "p10") if sheet == "lines" else _parts_of(tables, "p17")[2]


@pytest.mark.parametrize("sheet", ["lines", "parts"])
@pytest.mark.parametrize(
    "text",
    ["12", "-1.5e3", "+.5", "1,000", "12%", " 7 ", "1_000", "nan", "Infinity"],
    ids=["whole", "sign_and_exponent", "sign_and_point", "thousands_comma", "percent", "spaces_around_7",
         "underscore", "nan", "infinity"],
)
def test_a_text_value_that_reads_as_a_number_is_refused(sheet, text):
    # 231.9, item 2: a number goes into the column value
    tables = _tables()
    number, row = _text_row(tables, sheet)
    row["value_text"] = text
    assert _found(tables) == [("number_like", sheet, tables[sheet].cell(number, "value_text"))]


@pytest.mark.parametrize("sheet", ["lines", "parts"])
@pytest.mark.parametrize(
    "text",
    ["Comp-1", "12 made-up units", "Xq-7", "3/4", "1.2.3", "e5", "0x1A"],
    ids=["name_with_a_digit", "digits_with_a_unit", "tag_with_a_digit", "fraction", "two_points", "exponent_alone",
         "hexadecimal"],
)
def test_a_text_value_with_digits_among_other_signs_is_kept(sheet, text):
    tables = _tables()
    _text_row(tables, sheet)[1]["value_text"] = text
    assert _found(tables) == []


def test_source_from_json_refuses_a_text_value_that_reads_as_a_number(tmp_path, capsys):
    # the same rule of the cell, so that from-json refuses what the reader would refuse
    source = examples.source_full()
    source["values"][9]["value"] = "12"
    src, drw = _files(tmp_path, source)
    book = tmp_path / "book.xlsx"
    assert _run(capsys, "source-from-json", "--source", src, "--drawing", drw, book) == (3, [
        {"code": "number_like", "sheet": "lines", "cell": "J11", "file": "source", "where": "values[9].value",
         "rule": RULES["number_like"]},
    ])
    assert not book.exists()


@pytest.mark.parametrize(
    ("sheet", "column"),
    [("source", "image_sha256"), ("lines", "unit"), ("lines", "value_text"), ("parts", "value_text")],
)
@pytest.mark.parametrize("end", ["before", "after"])
def test_a_space_at_an_end_of_the_new_trimmed_columns_is_refused(sheet, column, end):
    # 231.9, item 3: every text column but citation, arithmetic and note is trimmed
    tables = _tables()
    if sheet == "source":
        number, row = tables["source"].rows[0]
    elif column == "unit":
        number, row = _row(tables["lines"], "p01")
    else:
        number, row = _text_row(tables, sheet)
    row[column] = " " + row[column] if end == "before" else row[column] + " "
    assert _found(tables) == [("spaces", sheet, tables[sheet].cell(number, column))]


def test_every_text_column_but_citation_arithmetic_and_note_is_trimmed():
    loose = {(s.name, c.name) for s in cat.SOURCE_SHEETS for c in s.columns if c.kind == cat.TEXT and not c.trimmed}
    assert loose == {("source", "citation"), ("lines", "arithmetic"), ("lines", "note")}


def test_the_one_flag_cell_and_the_two_value_text_columns_stand_in_the_source_workbook_alone():
    # 231.9, items 2 and 4: these rules hold for these columns alone; the case workbook keeps its own
    sheets = cat.SHEETS + cat.SOURCE_SHEETS
    assert {(s.name, c.name) for s in sheets for c in s.columns if c.flag} == {("lines", "value_added_in_copy")}
    assert {(s.name, c.name) for s in sheets for c in s.columns if c.no_number_text} == {
        ("lines", "value_text"), ("parts", "value_text"),
    }


@pytest.mark.parametrize(
    ("value", "expected"),
    [(True, True), ("TRUE", True), ("True", True), ("true", True), (False, False), ("FALSE", False),
     ("fAlSe", False)],
    ids=["real_true", "text_TRUE", "text_True", "text_true", "real_false", "text_FALSE", "text_fAlSe"],
)
def test_the_flag_takes_a_real_boolean_or_its_word_in_any_case_and_gives_the_boolean(value, expected):
    # 231.9, item 4
    tables = _tables()
    _row(tables["lines"], "p15")[1]["value_added_in_copy"] = value
    built = source_convert.from_tables(tables)
    assert check_cells(tables) == [] and built.problems == []
    line = next(line for line in built.source["values"] if line["id"] == "p15")
    assert line["value_added_in_copy"] is expected


@pytest.mark.parametrize(
    "value", ["yes", "t", " true", 1, 0, 1.0], ids=["yes", "t", "leading_space_true", "one", "zero", "one_point_zero"]
)
def test_the_flag_refuses_every_other_text_and_every_number(value):
    tables = _tables()
    number, row = _row(tables["lines"], "p15")
    row["value_added_in_copy"] = value
    assert _found(tables) == [("not_in_list", "lines", tables["lines"].cell(number, "value_added_in_copy"))]


@pytest.mark.parametrize(
    ("value", "expected"),
    [(True, (True, [])), ("TRUE", (True, [])), (False, (False, [])),
     ("yes", (None, [("not_in_list", "Q16")])), (1, (None, [("not_in_list", "Q16")]))],
    ids=["real_true", "text_true", "real_false", "yes", "one"],
)
def test_a_flag_cell_typed_in_the_workbook(tmp_path, capsys, value, expected):
    # p15 stands in row 16; openpyxl writes a Python bool as a real TRUE or FALSE of Excel
    book, _, _ = _book(tmp_path, capsys)
    _set(book, "lines", "value_added_in_copy", 16, value)
    assert openpyxl.load_workbook(book)["lines"]["Q16"].data_type == ("b" if isinstance(value, bool) else
                                                                      "n" if value == 1 else "s")
    built, problems = commands.read_source_back(book)
    line = next(line for line in built.source["values"] if line["id"] == "p15")
    flag = line["value_added_in_copy"] if not problems else None
    assert (flag, [(p.code, p.cell) for p in problems]) == expected


def test_an_empty_sheet_not_given_gives_an_empty_list(tmp_path, capsys):
    # 231.9, item 6: the key not_given is always written
    tables = _tables()
    tables["not_given"].rows = []
    built = source_convert.from_tables(tables)
    assert built.problems == []
    assert built.source["not_given"] == []
    assert list(built.source) == ["format", "case", "citation", "values", "not_given"]
    source = examples.source_full()
    source["not_given"] = []
    src, drw = _files(tmp_path, source)
    book = tmp_path / "book.xlsx"
    assert _run(capsys, "source-from-json", "--source", src, "--drawing", drw, book) == (0, [])
    assert openpyxl.load_workbook(book)["not_given"].auto_filter.ref == "A1:G1"
    assert _run(capsys, "source-compare", "--workbook", book, "--source", src, "--drawing", drw) == (0, [])


def test_a_refusal_of_the_reader_never_names_a_value():
    tables = _tables()
    _row(tables["lines"], "p01")[1]["value_text"] = MARK
    _row(tables["lines"], "p14")[1]["converted_from"] = MARK
    _row(tables["parts"], "p02", "line_id")[1]["line_id"] = MARK
    _row(tables["lines"], "p03")[1]["note"] = 5518.5
    tables["source"].rows.append((3, {"case": MARK}))
    found = check_cells(tables) + source_convert.from_tables(tables).problems
    text = json.dumps([p.line() for p in found])
    assert len(found) == 5
    assert MARK not in text and "5518" not in text


def test_the_self_check_runs_the_source_round_trip_and_the_readers_faults():
    names = [name for name, _ in selfcheck.CHECKS]
    assert {"source_round_trip", "source_reader", "source_takes"} <= set(names)
    assert selfcheck._source_round_trip() is True
    assert selfcheck._source_reader() is True
    assert selfcheck._source_takes() is True
    assert selfcheck.run() == (0, [])


# -- source-from-json --------------------------------------------------------------------------


def test_source_from_json_writes_the_workbook_that_reads_back_as_the_files(tmp_path, capsys):
    book, source, drawing = _book(tmp_path, capsys)
    built, problems = commands.read_source_back(book)
    assert problems == []
    assert commands.dump(built.source) == source.read_bytes()
    assert built.image == json.loads(drawing.read_bytes())["images"]
    # the image's two cells hold the drawing record's file name and SHA-256 (228.3 item 4)
    assert _cell(book, "source", "image_file") == "downloads/example.png"
    assert _cell(book, "source", "image_sha256") == IMAGE_SHA


def test_source_from_json_with_image_file_writes_that_text_into_its_cell(tmp_path, capsys):
    book, _, _ = _book(tmp_path, capsys, "--image-file", "downloads/made_up.png")
    assert _cell(book, "source", "image_file") == "downloads/made_up.png"
    assert _cell(book, "source", "image_sha256") == IMAGE_SHA


def test_source_from_json_names_an_image_file_text_that_its_cell_refuses_as_the_flag(tmp_path, capsys):
    # the flag's text meets its cell's rule first, before any file is read
    src, drw = _files(tmp_path)
    book = tmp_path / "book.xlsx"
    flags = ["--image-file", " downloads/made_up.png"]
    assert _run(capsys, "source-from-json", "--source", src, "--drawing", drw, *flags, book) == (3, [
        {"code": "spaces", "where": "image_file", "rule": RULES["spaces"]},
    ])
    assert not book.exists()


def test_source_from_json_writes_at_another_key_order_and_lists_it(tmp_path, capsys):
    source = examples.source_sheet()
    moved = {key: source[key] for key in ("case", "format", "citation", "values", "not_given")}
    src, drw = _files(tmp_path, moved)
    book = tmp_path / "book.xlsx"
    assert _run(capsys, "source-from-json", "--source", src, "--drawing", drw, book) == (6, [
        {"code": "key_order", "file": "source", "where": "file", "rule": KEY_ORDER_RULE},
        {"code": "counts", "key_order": 1, "absent_key": 0},
    ])
    assert book.exists()


@pytest.mark.parametrize(
    ("change", "expected"),
    [
        (lambda s, d: d.__setitem__("case", "another"),
         {"code": "case", "file": "drawing", "where": "case", "rule": source_convert.RULE_DRAWING_CASE}),
        # the oracle case's drawing block, and any other unknown key, named by its position
        (lambda s, d: s.__setitem__("drawing", {"images": []}),
         {"code": "unknown_key", "file": "source", "where": "[5]"}),
        (lambda s, d: s["values"][0].__setitem__("value", None),
         {"code": "null", "file": "source", "where": "values[0].value"}),
    ],
    ids=["drawing_of_another_case", "drawing_block_of_the_source", "null_value"],
)
def test_source_from_json_refuses_what_the_sheets_cannot_hold_and_writes_nothing(tmp_path, capsys, change, expected):
    source = examples.source_full()
    drawing = examples.drawing_example(source)
    change(source, drawing)
    # the record pins the changed source, so that the one change is the one fault
    drawing["source_sheet"]["sha256"] = hashlib.sha256(commands.dump(source)).hexdigest()
    src, drw = _files(tmp_path, source, drawing)
    book = tmp_path / "book.xlsx"
    assert _run(capsys, "source-from-json", "--source", src, "--drawing", drw, book) == (3, [expected])
    assert not book.exists()


@pytest.mark.parametrize(
    ("change", "expected"),
    [
        # a line without its id, of a number and of parts: one line each; the parts are not named again
        (lambda s: s["values"][2].pop("id"),
         {"code": "shape", "file": "source", "where": "values[2].id", "rule": source_convert.RULE_LINE_ID}),
        (lambda s: s["values"][1].pop("id"),
         {"code": "shape", "file": "source", "where": "values[1].id", "rule": source_convert.RULE_LINE_ID}),
        # the reader's refusals: named at the cell that would be written and at the file's key path
        (lambda s: s["values"][13].__setitem__("converted_from", MARK),
         {"code": "reference", "sheet": "lines", "cell": "N15", "file": "source",
          "where": "values[13].converted_from", "rule": source_convert.RULE_REFERENCE}),
        (lambda s: s["values"][11].__setitem__("class", cat.TARGET_CLASS),
         {"code": "duplicate", "sheet": "lines", "cell": "H13", "file": "source", "where": "values[11].class",
          "rule": source_convert.RULE_TARGET}),
    ],
    ids=["number_line_without_id", "parts_line_without_id", "converted_from_names_no_line",
         "second_production_target"],
)
def test_source_from_json_refuses_what_the_reader_would_refuse_and_writes_nothing(tmp_path, capsys, change, expected):
    source = examples.source_full()
    change(source)
    src, drw = _files(tmp_path, source)
    book = tmp_path / "book.xlsx"
    assert _run(capsys, "source-from-json", "--source", src, "--drawing", drw, book) == (3, [expected])
    assert not book.exists()


def test_source_from_json_refuses_a_drawing_record_that_pins_another_source_file(tmp_path, capsys):
    drawing = examples.drawing_example()
    drawing["source_sheet"]["sha256"] = hashlib.sha256(b"made-up other bytes").hexdigest()
    src, drw = _files(tmp_path, examples.source_full(), drawing)
    book = tmp_path / "book.xlsx"
    assert _run(capsys, "source-from-json", "--source", src, "--drawing", drw, book) == (3, [
        {"code": "source_sheet", "file": "drawing", "where": "source_sheet.sha256",
         "rule": commands.RULE_DRAWING_PIN},
    ])
    assert not book.exists()
    # the same file under another name is no other source file: its name is not compared
    drawing = examples.drawing_example()
    drawing["source_sheet"]["file"] = "made_up_other_name.json"
    src, drw = _files(tmp_path, examples.source_full(), drawing)
    assert _run(capsys, "source-from-json", "--source", src, "--drawing", drw, book) == (0, [])


def test_source_from_json_never_writes_over_a_file_and_names_an_input_that_it_cannot_read(tmp_path, capsys):
    book, source, drawing = _book(tmp_path, capsys)
    before = book.read_bytes()
    assert _run(capsys, "source-from-json", "--source", source, "--drawing", drawing, book) == (
        3, [{"code": "exists", "where": "dest"}])
    assert book.read_bytes() == before
    other = tmp_path / "other.xlsx"
    assert _run(capsys, "source-from-json", "--source", tmp_path / "missing.json", "--drawing", drawing, other) == (
        3, [{"code": "unreadable", "file": "source", "where": "file"}])
    not_json = tmp_path / "not_json.json"
    not_json.write_bytes(b"made-up, no JSON\n")
    assert _run(capsys, "source-from-json", "--source", source, "--drawing", not_json, other) == (
        3, [{"code": "json", "file": "drawing", "where": "file"}])
    assert not other.exists()


# -- source-compare ----------------------------------------------------------------------------


def test_source_compare_holds_the_workbook_against_the_files(tmp_path, capsys):
    book, source, drawing = _book(tmp_path, capsys)
    assert _run(capsys, "source-compare", "--workbook", book, "--source", source) == (0, [])
    assert _run(capsys, "source-compare", "--workbook", book, "--source", source, "--drawing", drawing) == (0, [])


def test_source_compare_names_a_difference_by_its_key_path(tmp_path, capsys):
    book, _, _ = _book(tmp_path, capsys)
    source = examples.source_full()
    source["citation"] = "another made-up citation"
    source["values"][0]["value"] = 999
    # a key of a value's object is named by its position
    source["values"][1]["value"]["Comp-B"] = 0.35
    changed = _write(tmp_path / "changed.json", source)
    assert _run(capsys, "source-compare", "--workbook", book, "--source", changed) == (4, [
        {"code": "differs", "file": "source", "where": "citation"},
        {"code": "differs", "file": "source", "where": "values[0].value"},
        {"code": "differs", "file": "source", "where": "values[1].value[1]"},
    ])


def test_source_compare_lists_a_whole_number_written_as_a_float_and_is_equal(tmp_path, capsys):
    book, _, _ = _book(tmp_path, capsys)
    source = examples.source_full()
    source["values"][2]["value"] = 40.0
    floats = _write(tmp_path / "floats.json", source)
    assert _run(capsys, "source-compare", "--workbook", book, "--source", floats) == (0, [
        {"code": "number_type", "file": "source", "where": "values[2].value"},
    ])


def test_source_compare_lists_a_key_order(tmp_path, capsys):
    book, _, _ = _book(tmp_path, capsys)
    source = examples.source_full()
    line = source["values"][0]
    source["values"][0] = {"unit": line["unit"], **{k: v for k, v in line.items() if k != "unit"}}
    moved = _write(tmp_path / "moved.json", source)
    assert _run(capsys, "source-compare", "--workbook", book, "--source", moved) == (6, [
        {"code": "key_order", "file": "source", "where": "values[0]", "rule": KEY_ORDER_RULE},
        {"code": "counts", "key_order": 1, "absent_key": 0},
    ])


@pytest.mark.parametrize(
    ("change", "expected"),
    [
        (lambda d: d["images"].__setitem__("sha256", "0" * 64),
         [{"code": "differs", "file": "drawing", "where": "images.sha256"}]),
        (lambda d: d.__setitem__("case", "another"), [{"code": "differs", "file": "drawing", "where": "case"}]),
        # the chain reads no file name, and none is compared (228.3 item 4); the record's
        # source_sheet has no cell
        (lambda d: d["images"].__setitem__("file", "images/another.png"), []),
        (lambda d: d["source_sheet"].__setitem__("sha256", "0" * 64), []),
    ],
    ids=["image_sha256", "case", "image_file", "source_sheet"],
)
def test_source_compare_with_drawing_holds_the_case_and_the_images_sha256(tmp_path, capsys, change, expected):
    book, source, _ = _book(tmp_path, capsys)
    drawing = examples.drawing_example()
    change(drawing)
    other = _write(tmp_path / "other_drawing.json", drawing)
    assert _run(capsys, "source-compare", "--workbook", book, "--source", source, "--drawing", other) == (
        4 if expected else 0, expected)


def test_source_compare_refuses_a_drawing_record_whose_images_is_no_object(tmp_path, capsys):
    book, source, _ = _book(tmp_path, capsys)
    drawing = examples.drawing_example()
    drawing["images"] = ["a made-up image"]
    other = _write(tmp_path / "other_drawing.json", drawing)
    assert _run(capsys, "source-compare", "--workbook", book, "--source", source, "--drawing", other) == (3, [
        {"code": "shape", "file": "drawing", "where": "images", "rule": source_convert.RULE_FILE_RECORD},
    ])


def test_source_compare_refuses_a_workbook_that_the_reader_refuses(tmp_path, capsys):
    book, source, _ = _book(tmp_path, capsys)
    _set(book, "lines", "value_text", 2, "a made-up text")
    assert _run(capsys, "source-compare", "--workbook", book, "--source", source) == (3, [
        {"code": "two_values", "sheet": "lines", "cell": "J2", "rule": source_convert.RULE_ONE_VALUE},
    ])


def test_source_compare_refuses_a_workbook_with_a_second_production_target(tmp_path, capsys):
    # p12 stands in row 13; p09, the first production target, in row 10
    book, source, _ = _book(tmp_path, capsys)
    _set(book, "lines", "class", 13, cat.TARGET_CLASS)
    assert _run(capsys, "source-compare", "--workbook", book, "--source", source) == (3, [
        {"code": "duplicate", "sheet": "lines", "cell": "H13", "rule": source_convert.RULE_TARGET},
    ])


def test_a_swap_of_two_rows_of_sheet_lines_changes_the_order_of_the_lines_and_compare_names_it(tmp_path, capsys):
    # 231.10, item 3: the rows of sheet lines give the order of the lines; p11 and p12 stand in rows 12 and 13
    book, source, _ = _book(tmp_path, capsys)
    wb = openpyxl.load_workbook(book)
    ws = wb["lines"]
    first, second = ([cell.value for cell in ws[number]] for number in (12, 13))
    for index, (one, other) in enumerate(zip(first, second), 1):
        ws.cell(12, index).value = other
        ws.cell(13, index).value = one
    wb.save(book)
    assert _run(capsys, "source-compare", "--workbook", book, "--source", source) == (4, [
        {"code": "differs", "file": "source", "where": "values[10].id"},
        {"code": "differs", "file": "source", "where": "values[10].value"},
        {"code": "differs", "file": "source", "where": "values[11].id"},
        {"code": "differs", "file": "source", "where": "values[11].value"},
    ])


@pytest.mark.parametrize(
    "argv",
    [
        ["source-from-json", "--source", "source.json", "book.xlsx"],
        ["source-from-json", "--drawing", "drawing.json", "book.xlsx"],
        ["source-from-json", "--source", "source.json", "--drawing", "drawing.json"],
        ["source-compare", "--workbook", "book.xlsx"],
        ["source-compare", "--source", "source.json"],
    ],
    ids=["no_drawing", "no_source", "no_dest", "compare_no_source", "compare_no_workbook"],
)
def test_the_source_commands_without_a_file_that_they_need_are_a_usage_error(capsys, argv):
    with pytest.raises(SystemExit) as stop:
        cli.main(argv)
    assert stop.value.code == 2
    assert capsys.readouterr().out.splitlines()[-1] == json.dumps({"code": "usage"})
