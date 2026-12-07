"""Stand-in tests of the source workbook ``source_CASE.xlsx`` of ``sketch2sim.optim.case_sheet``.

Made-up values only: the package's examples (the source sheet of ANSWERS_FORMAT.md, a fuller
made-up source sheet that uses every key and shape, a made-up drawing record) and made-up
changes to them. No file of a case is read or copied here. Each test writes only into its
own tmp_path.
"""

from __future__ import annotations

import io
import json
import math
import re
import xml.etree.ElementTree as ET
import zipfile
from typing import Any

import openpyxl
import pytest
from openpyxl.utils import get_column_letter

from sketch2sim.optim.case_sheet import __main__ as cli
from sketch2sim.optim.case_sheet import catalogue as cat
from sketch2sim.optim.case_sheet import commands, examples, selfcheck, source_convert
from sketch2sim.optim.case_sheet.convert import ABSENT
from sketch2sim.optim.case_sheet.reader import read_workbook
from sketch2sim.optim.case_sheet.writer import (
    TEXT_FORMAT,
    build_workbook,
    note_height,
    workbook_bytes,
)
from sketch2sim.optim.spec_loop import answers as loader

MARK = "Zq-mark-6642"


def _run(capsys: pytest.CaptureFixture[str], *argv: str) -> tuple[int, list[dict[str, str]]]:
    code = cli.main(list(argv))
    captured = capsys.readouterr()
    assert "Traceback" not in captured.out + captured.err
    return code, [json.loads(line) for line in captured.out.splitlines() if line.strip()]


def _rows(tables: dict[str, Any], name: str) -> list[dict[str, Any]]:
    return [row for _, row in tables[name].rows]


def _places(problems: list[Any]) -> list[tuple[Any, ...]]:
    return [(p.code, p.file, p.where) for p in problems]


# -- the catalogue -------------------------------------------------------------------------


def test_the_source_workbook_has_four_sheets_with_the_audit_columns_at_the_right():
    assert [s.name for s in cat.SOURCE_SHEETS] == ["source", "lines", "parts", "not_given"]
    assert cat.source_sheet("source").single
    assert not any(cat.source_sheet(name).single for name in ("lines", "parts", "not_given"))
    for sheet in cat.SOURCE_SHEETS:
        flags = [column.audit for column in sheet.columns]
        assert flags == sorted(flags), sheet.name
    audit = [column.name for column in cat.source_sheet("lines").columns if column.audit]
    assert audit == ["converted_from", "arithmetic", "reading", "value_added_in_copy", "note"]
    assert cat.source_sheet("source").names == ("case", "citation", "image_file", "image_sha256")
    assert cat.source_sheet("parts").names == ("line_id", "key", "position", "value", "value_text")


def test_the_source_workbooks_lists_are_the_loaders_lists():
    lines = cat.source_sheet("lines")
    assert lines.column("quantity").choices == tuple(loader.QUANTITIES)
    assert lines.column("class").choices == tuple(loader.SOURCE_CLASSES)
    assert lines.column("kind").choices == tuple(loader.PLACE_KINDS)
    assert lines.column("role").choices == tuple(loader.ROLES)
    assert lines.column("port").choices == tuple(loader.PORTS)
    assert lines.column("part").choices == tuple(loader.PARTS)
    assert lines.column("basis").choices == tuple(loader.BASES)
    assert lines.column("pressure_basis").choices == tuple(loader.PRESSURE_BASES)
    assert cat.source_sheet("not_given").column("quantity").choices == tuple(loader.QUANTITIES)
    # a source keeps the unit that it prints: a text, not a word of a list
    assert lines.column("unit").kind == cat.TEXT
    assert lines.column("reading").choices == cat.READINGS


@pytest.mark.parametrize("word", cat.READINGS)
def test_each_reading_word_is_the_loaders_word_for_the_users_reading(word):
    # the loader names the word inline in check_against_source, with no list to import: a drawing
    # entry that names a line marked with the word fails its check 2, the unmarked line passes it
    answers = examples.answers_example()
    drawn = [entry for _, entry in loader.iter_entries(answers) if entry.get("source") == "drawing"]
    ref = drawn[0]["source_ref"]
    source = examples.source_sheet()
    sha = answers["source_sheet_sha256"]

    def check_2() -> list[str]:
        return [text for text in loader.check_against_source(answers, source, sha) if text.startswith("check 2: ")]

    assert check_2() == []
    for line in source["values"]:
        if line["id"] == ref:
            line["reading"] = word
    assert [text for text in check_2() if "the user's reading" in text] != []


def test_the_self_check_runs_the_source_checks():
    names = [name for name, _ in selfcheck.CHECKS]
    for name in ("source_catalogue", "source_lists", "source_readings", "source_coverage", "source_template",
                 "source_tables", "source_messages", "source_handling", "source_takes"):
        assert name in names
    assert selfcheck._source_handling() is True
    assert selfcheck.run() == (0, [])


# -- the empty source workbook ---------------------------------------------------------------


def test_source_new_writes_the_empty_source_workbook(tmp_path, capsys):
    dest = tmp_path / "source_empty.xlsx"
    assert _run(capsys, "source-new", str(dest)) == (0, [])
    wb = openpyxl.load_workbook(dest)
    assert wb.sheetnames == [s.name for s in cat.SOURCE_SHEETS]
    for sheet in cat.SOURCE_SHEETS:
        ws = wb[sheet.name]
        assert [c.value for c in ws[1]] == list(sheet.names)
        assert ws.max_row == 1
        # 231.10, items 1 and 2: sheet lines frozen right of its first four columns; a filter on
        # the header row alone of an empty sheet of many rows
        assert ws.freeze_panes == ("E2" if sheet.name == "lines" else "A2")
        last = get_column_letter(len(sheet.columns))
        assert ws.auto_filter.ref == (None if sheet.name == "source" else f"A1:{last}1")
        rules = {str(v.sqref): v.formula1 for v in ws.data_validations.dataValidation}
        for index, column in enumerate(sheet.columns, 1):
            letter = get_column_letter(index)
            cells = f"{letter}2" if sheet.single else f"{letter}2:{letter}1048576"
            if column.choices:
                assert rules.pop(cells) == '"' + ",".join(column.choices) + '"'
            if column.kind in (cat.TEXT, cat.WORD):
                assert ws.column_dimensions[letter].number_format == TEXT_FORMAT
                assert ws.cell(1, index).number_format == TEXT_FORMAT
            assert ws.cell(1, index).comment is not None
        assert rules == {}
    # never over an existing file
    assert _run(capsys, "source-new", str(dest)) == (3, [{"code": "exists", "where": "dest"}])


def test_source_new_without_a_path_is_a_usage_error(capsys):
    with pytest.raises(SystemExit) as stop:
        cli.main(["source-new"])
    assert stop.value.code == 2
    assert capsys.readouterr().out.splitlines()[-1] == json.dumps({"code": "usage"})


def test_the_case_workbook_is_unchanged_by_the_new_catalogue():
    wb = build_workbook()
    assert wb.sheetnames == [s.name for s in cat.SHEETS]
    tables, problems = read_workbook(workbook_bytes(wb))
    assert set(tables) == {s.name for s in cat.SHEETS}
    assert problems == []


# -- the handling of the source workbook (amendment 231, 231.10: the one message on the layout, C) --

_VML = "urn:schemas-microsoft-com:vml"
_EXCEL = "urn:schemas-microsoft-com:office:excel"


def _boxes(data: bytes) -> list[dict[tuple[int, int], tuple[str, str]]]:
    """The note boxes of each sheet of a workbook, in the order of its drawings: the cell's
    row and column (both from 0) to the box's width and height as the file gives them."""
    found = []
    with zipfile.ZipFile(io.BytesIO(data)) as book:
        names = sorted((n for n in book.namelist() if n.endswith(".vml")), key=lambda n: int(re.sub(r"\D", "", n)))
        for name in names:
            boxes = {}
            for shape in ET.fromstring(book.read(name)).iter(f"{{{_VML}}}shape"):
                style = dict(part.strip().split(":", 1) for part in shape.get("style").split(";") if part.strip())
                client = shape.find(f"{{{_EXCEL}}}ClientData")
                cell = (int(client.find(f"{{{_EXCEL}}}Row").text), int(client.find(f"{{{_EXCEL}}}Column").text))
                boxes[cell] = (style["width"], style["height"])
            found.append(boxes)
    return found


def test_the_source_workbook_filters_its_tables_to_the_last_row_written(tmp_path, capsys):
    source = examples.source_full()
    src = tmp_path / "source.json"
    src.write_bytes(commands.dump(source))
    drw = tmp_path / "drawing.json"
    drw.write_bytes(commands.dump(examples.drawing_example(source)))
    book = tmp_path / "source_book.xlsx"
    assert _run(capsys, "source-from-json", "--source", str(src), "--drawing", str(drw), str(book)) == (0, [])
    wb = openpyxl.load_workbook(book)

    def part_rows(value: Any) -> int:
        if isinstance(value, list):
            return len(value)
        if isinstance(value, dict):
            return sum(len(part) if isinstance(part, list) else 1 for part in value.values())
        return 0

    parts = sum(part_rows(line["value"]) for line in source["values"])
    rows = {"lines": len(source["values"]), "parts": parts, "not_given": len(source["not_given"])}
    assert rows == {"lines": 20, "parts": 10, "not_given": 3}
    for name, count in rows.items():
        letter = get_column_letter(len(cat.source_sheet(name).columns))
        assert wb[name].auto_filter.ref == f"A1:{letter}{count + 1}"
        assert wb[name].max_row == count + 1
    assert wb["source"].auto_filter.ref is None
    assert [wb[s.name].freeze_panes for s in cat.SOURCE_SHEETS] == ["A2", "E2", "A2", "A2"]
    # the four frozen columns of sheet lines are the line's id, quantity, kind and label
    assert cat.source_sheet("lines").names[:4] == ("id", "quantity", "kind", "label")


def test_the_case_workbook_keeps_its_first_row_frozen_no_filter_and_its_note_boxes():
    data = workbook_bytes(build_workbook())
    wb = openpyxl.load_workbook(io.BytesIO(data))
    for ws in wb.worksheets:
        assert ws.freeze_panes == "A2"
        assert ws.auto_filter.ref is None
    boxes = _boxes(data)
    assert len(boxes) == len(cat.SHEETS)
    assert {box for sheet in boxes for box in sheet.values()} == {("320px", "60px")}
    assert all(not sheet.growing_notes and not sheet.auto_filter and sheet.freeze == "A2" for sheet in cat.SHEETS)


def test_a_long_notes_box_grows_with_its_note_and_keeps_its_width():
    sheet = cat.source_sheet("lines")
    boxes = _boxes(workbook_bytes(build_workbook(sheets=(sheet,))))[0]
    assert len(boxes) == len(sheet.columns)
    for index, column in enumerate(sheet.columns):
        over = max(0, len(column.note) - 150)
        assert boxes[(0, index)] == ("320px", f"{60 + 15 * math.ceil(over / 45)}px"), column.name
    # the unit's note lists the units of each quantity: a long note, a higher box
    unit = sheet.names.index("unit")
    assert len(sheet.column("unit").note) > 195
    assert int(boxes[(0, unit)][1][:-2]) > 75


@pytest.mark.parametrize(
    ("length", "height"), [(0, 60), (150, 60), (151, 75), (195, 75), (196, 90), (240, 90), (241, 105)]
)
def test_the_height_of_a_note_box(length, height):
    assert note_height("x" * length, True) == height
    assert note_height("x" * length, False) == 60


# -- from a source file to the tables ----------------------------------------------------------


def test_to_tables_holds_every_key_and_shape_of_the_made_up_source():
    source = examples.source_full()
    drawing = examples.drawing_example(source)
    tables, problems = source_convert.to_tables(source, drawing)
    assert problems == []
    assert _rows(tables, "source") == [{
        "case": "example",
        "citation": source["citation"],
        "image_file": drawing["images"]["file"],
        "image_sha256": drawing["images"]["sha256"],
    }]
    lines = _rows(tables, "lines")
    assert [row["id"] for row in lines] == [line["id"] for line in source["values"]]
    by_id = {row["id"]: row for row in lines}
    # a number, a text, and a value made of parts (both value cells empty)
    assert by_id["p01"]["value"] == 1000 and "value_text" not in by_id["p01"]
    assert by_id["p06"]["value_text"] == "total" and "value" not in by_id["p06"]
    for line_id in ("p02", "p16", "p17"):
        assert "value" not in by_id[line_id] and "value_text" not in by_id[line_id]
    # the empty unit is an empty cell; a printed unit is its text
    assert "unit" not in by_id["p06"] and by_id["p01"]["unit"] == "kg/h"
    # the place, the class and the audit cells
    assert by_id["p15"]["port"] == "outlet" and by_id["p17"]["part"] == "bottom"
    assert by_id["p19"]["role"] == "internal" and by_id["p19"]["class"] == "comparison only"
    assert by_id["p14"]["converted_from"] == "p04" and by_id["p14"]["arithmetic"] == "5 + 1.013 = 6.013 bar"
    assert by_id["p15"]["value_added_in_copy"] == "true" and by_id["p17"]["value_added_in_copy"] == "false"
    assert by_id["p18"]["reading"] == "user" and by_id["p15"]["note"] == "an invented line note"
    parts = _rows(tables, "parts")
    assert [r for r in parts if r["line_id"] == "p02"] == [
        {"line_id": "p02", "key": "Comp-A", "value": 0.5},
        {"line_id": "p02", "key": "Comp-B", "value": 0.3},
        {"line_id": "p02", "key": "Comp-C", "value": 0.2},
    ]
    assert [r for r in parts if r["line_id"] == "p16"] == [
        {"line_id": "p16", "key": "Comp-A", "position": 1, "value": 0.125},
        {"line_id": "p16", "key": "Comp-A", "position": 2, "value": 0.25},
        {"line_id": "p16", "key": "Comp-B", "value": 3},
        {"line_id": "p16", "key": "Part-X", "value_text": "an invented text part"},
    ]
    assert [r for r in parts if r["line_id"] == "p17"] == [
        {"line_id": "p17", "position": 1, "value": 1.5},
        {"line_id": "p17", "position": 2, "value": 2.5},
        {"line_id": "p17", "position": 3, "value_text": "n/a"},
    ]
    not_given = _rows(tables, "not_given")
    assert not_given[0] == {"quantity": "stage_count", "kind": "column", "label": "COL-1", "answer": "not given"}
    assert not_given[-1]["answer"] == "defaults.csv row <row_id>"


def test_to_tables_without_a_drawing_record_leaves_the_image_cells_empty():
    tables, problems = source_convert.to_tables(examples.source_full())
    assert problems == []
    assert set(_rows(tables, "source")[0]) == {"case", "citation"}


def test_the_writer_writes_the_rows_that_the_reader_reads_back():
    source = examples.source_full()
    tables, problems = source_convert.to_tables(source, examples.drawing_example(source))
    assert problems == []
    data = workbook_bytes(build_workbook(tables, cat.SOURCE_SHEETS))
    back, problems = read_workbook(data, cat.SOURCE_SHEETS)
    assert problems == []
    for name in ("source", "lines", "parts", "not_given"):
        assert _rows(back, name) == _rows(tables, name), name
    wb = openpyxl.load_workbook(io.BytesIO(data))
    ws = wb["lines"]
    header = [c.value for c in ws[1]]
    # a written text keeps the text format, so that Excel never turns it into a number
    assert ws.cell(2, header.index("id") + 1).number_format == TEXT_FORMAT
    assert ws.cell(2, header.index("value") + 1).data_type == "n"


def _changed(change: Any) -> list[tuple[Any, ...]]:
    source = examples.source_full()
    drawing = examples.drawing_example(source)
    change(source, drawing)
    return _places(source_convert.to_tables(source, drawing)[1])


@pytest.mark.parametrize(
    ("change", "expected"),
    [
        # a drawing block, and any other unknown key, named by position
        (lambda s, d: s.__setitem__("drawing", {"images": []}), ("unknown_key", "source", "[5]")),
        (lambda s, d: s["values"][0].__setitem__("page", 3), ("unknown_key", "source", "values[0][6]")),
        (lambda s, d: s["values"][0]["place"].__setitem__("side", "a"), ("unknown_key", "source", "values[0].place[3]")),
        (lambda s, d: s["not_given"][0].__setitem__("why", "a"), ("unknown_key", "source", "not_given[0][3]")),
        (lambda s, d: s.__setitem__("format", "s2s-source-0"), ("format", "source", "format")),
        (lambda s, d: s.pop("not_given"), ("shape", "source", "not_given")),
        (lambda s, d: s.__setitem__("values", {}), ("shape", "source", "values")),
        (lambda s, d: s["values"][0].pop("value"), ("shape", "source", "values[0].value")),
        (lambda s, d: s["values"][0].__setitem__("value", None), ("null", "source", "values[0].value")),
        (lambda s, d: s["values"][0].__setitem__("value", True), ("shape", "source", "values[0].value")),
        (lambda s, d: s["values"][1].__setitem__("value", {}), ("shape", "source", "values[1].value")),
        (lambda s, d: s["values"][1].__setitem__("value", []), ("shape", "source", "values[1].value")),
        (lambda s, d: s["values"][1].__setitem__("value", [[0.5]]), ("shape", "source", "values[1].value[0]")),
        (lambda s, d: s["values"][1].__setitem__("value", [{"a": 1}]), ("shape", "source", "values[1].value[0]")),
        (lambda s, d: s["values"][1].__setitem__("value", {"Comp-A": {"x": 1}}), ("shape", "source", "values[1].value[0]")),
        (lambda s, d: s["values"][1].__setitem__("value", {"Comp-A": []}), ("shape", "source", "values[1].value[0]")),
        (lambda s, d: s["values"][1].__setitem__("value", {"Comp-A": [[1]]}),
         ("shape", "source", "values[1].value[0][0]")),
        (lambda s, d: s["values"][1].__setitem__("value", {"Comp-A": None}), ("null", "source", "values[1].value[0]")),
        (lambda s, d: s["values"][1].__setitem__("value", [False]), ("shape", "source", "values[1].value[0]")),
        (lambda s, d: s["values"][0].pop("unit"), ("shape", "source", "values[0].unit")),
        (lambda s, d: s["values"][0].__setitem__("value", ""), ("empty_text", "source", "values[0].value")),
        (lambda s, d: s["values"][0].__setitem__("note", "   "), ("blank_text", "source", "values[0].note")),
        (lambda s, d: s["values"][0].__setitem__("place", {}), ("shape", "source", "values[0].place")),
        (lambda s, d: s["values"][0].__setitem__("value_added_in_copy", "true"),
         ("shape", "source", "values[0].value_added_in_copy")),
        (lambda s, d: s["values"].__setitem__(0, "a line"), ("shape", "source", "values[0]")),
        (lambda s, d: s["not_given"].__setitem__(0, {}), ("shape", "source", "not_given[0]")),
        # an id given twice: sheet parts names a line by its id
        (lambda s, d: s["values"][2].__setitem__("id", s["values"][0]["id"]), ("duplicate", "source", "values[2].id")),
        (lambda s, d: d.__setitem__("case", "another"), ("case", "drawing", "case")),
        (lambda s, d: d.__setitem__("images", ["a.png"]), ("shape", "drawing", "images")),
        (lambda s, d: d["images"].__setitem__("page", 1), ("unknown_key", "drawing", "images[2]")),
        (lambda s, d: d.__setitem__("source_sheet", "source.json"), ("shape", "drawing", "source_sheet")),
        # an images or source_sheet object without its file or its SHA-256 cannot come back as it was
        (lambda s, d: d.__setitem__("images", {}), ("shape", "drawing", "images")),
        (lambda s, d: d["images"].pop("sha256"), ("shape", "drawing", "images")),
        (lambda s, d: d["source_sheet"].pop("file"), ("shape", "drawing", "source_sheet")),
        (lambda s, d: d.__setitem__("pages", 1), ("unknown_key", "drawing", "[3]")),
    ],
)
def test_to_tables_refuses_what_the_sheets_cannot_hold_and_names_the_place(change, expected):
    assert expected in _changed(change)


@pytest.mark.parametrize(
    ("change", "expected"),
    [
        # the cells' own rules, named by the cell and by the key path
        (lambda s, d: s["values"][0].__setitem__("quantity", 5), ("not_text", "lines", "B2", "values[0].quantity")),
        (lambda s, d: s["values"][0].__setitem__("class", "spec"), ("not_in_list", "lines", "H2", "values[0].class")),
        (lambda s, d: s["values"][0].__setitem__("value", 0.12345678901234567),
         ("precision", "lines", "I2", "values[0].value")),
        (lambda s, d: s["values"][1]["value"].__setitem__(" Comp-D", 0.1), ("spaces", "parts", "B5", "values[1].value[3]")),
        (lambda s, d: s["values"][0].__setitem__("id", "p01 "), ("spaces", "lines", "A2", "values[0].id")),
    ],
)
def test_to_tables_names_the_cell_of_a_cell_rule(change, expected):
    source = examples.source_full()
    drawing = examples.drawing_example(source)
    change(source, drawing)
    found = [(p.code, p.sheet, p.cell, p.where) for p in source_convert.to_tables(source, drawing)[1]]
    assert expected in found


@pytest.mark.parametrize(
    ("change", "expected"),
    [
        # one change, one problem: an id that its cell refuses is not refused again for the parts
        (lambda s, d: s["values"][1].__setitem__("id", None), ("null", "source", "values[1].id")),
        (lambda s, d: s["values"][1].__setitem__("id", ""), ("empty_text", "source", "values[1].id")),
        (lambda s, d: s["values"][1].__setitem__("id", s["values"][0]["id"]), ("duplicate", "source", "values[1].id")),
        (lambda s, d: d["images"].pop("file"), ("shape", "drawing", "images")),
        # a line without its id: a number's line, and a line whose parts would name it
        (lambda s, d: s["values"][2].pop("id"), ("shape", "source", "values[2].id")),
        (lambda s, d: s["values"][1].pop("id"), ("shape", "source", "values[1].id")),
    ],
    ids=["null_id", "empty_id", "id_twice", "image_without_its_file", "number_line_without_id",
         "parts_line_without_id"],
)
def test_one_change_gives_exactly_one_problem(change, expected):
    assert _changed(change) == [expected]


def test_one_cell_rule_gives_exactly_one_problem():
    source = examples.source_full()
    source["values"][0]["quantity"] = 5
    found = [(p.code, p.sheet, p.cell, p.file, p.where) for p in source_convert.to_tables(source, ABSENT)[1]]
    assert found == [("not_text", "lines", "B2", "source", "values[0].quantity")]


def test_a_value_made_of_parts_needs_its_lines_id():
    source = examples.source_full()
    del source["values"][1]["id"]
    problems = source_convert.to_tables(source, ABSENT)[1]
    assert _places(problems) == [("shape", "source", "values[1].id")]
    assert problems[0].rule == source_convert.RULE_LINE_ID


def test_a_refusal_never_names_a_value():
    source = examples.source_full()
    source[MARK] = MARK
    source["values"][0]["value"] = {MARK: {MARK: 6642.5}}
    source["values"][1]["value"] = [MARK, [6642]]
    source["values"][2][MARK] = 6642.25
    source["values"][3]["value"] = f"_x6642_{MARK}"
    drawing = examples.drawing_example()
    drawing["case"] = MARK
    drawing["images"][MARK] = MARK
    lines = [p.line() for p in source_convert.to_tables(source, drawing)[1]]
    text = json.dumps(lines)
    assert len(lines) >= 6
    assert MARK not in text and "6642" not in text
