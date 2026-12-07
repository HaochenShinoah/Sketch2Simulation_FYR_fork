"""The conversion between ``source.json`` (with the image's part of ``drawing.json``) and the
tables of the source workbook ``source_CASE.xlsx``.

:func:`to_tables` puts every key of the source file into its one cell: the case and the citation into sheet ``source``, each line of ``values`` into
a row of sheet ``lines``, the parts of a value that is an object or a list into rows of
sheet ``parts``, and each row of ``not_given`` into a row of its sheet. With the drawing
record, the image's file name and SHA-256 go into sheet ``source`` too; the record's
``source_sheet`` is not held, because the converter writes it from the source file that it
writes. It refuses a key or a shape that the sheets cannot hold, so that nothing is
dropped: an unknown key (the source's own ``drawing`` block among them), a null, an empty
text, a line id given twice, a value without its line's id, an empty object or list, a part
that is itself an object, or a list inside a list, a line without its value or its unit, a
source without ``not_given``, a drawing record whose ``images`` or ``source_sheet`` lacks its
file or its SHA-256. Each refusal names the file and the key path, never a value; a key of a
value's object is named by its position.
"""

from __future__ import annotations

import dataclasses
from collections.abc import Mapping
from typing import Any

from . import catalogue as cat
from .convert import ABSENT, _precision, _ToRows
from .tables import Problem, Table, check_cells, is_number, make_table

__all__ = ["DRAWING", "SOURCE", "to_tables"]

SOURCE = "source"
DRAWING = "drawing"

RULE_LINE_VALUE = "a line of the source has its value: a number, a text, or parts in sheet parts"
RULE_UNIT = "a line of the source has its unit: an empty unit cell is the empty text"
RULE_NOT_GIVEN = "the source workbook holds not_given as rows: an empty sheet reads back as an empty list"
RULE_PARTS = (
    "a value's parts are numbers or texts, under a name or at a position of a list; a part under a name may be"
    " a list of them"
)
RULE_DRAWING_CASE = "the drawing record names the same case as the source file"
RULE_FLAG = "value_added_in_copy is true or false"
RULE_FILE_RECORD = "the drawing record's images and source_sheet each hold a file and its sha256"


def _at(where: str, key: str) -> str:
    return f"{where}.{key}" if where else key


def _name(where: str, key: Any, position: int) -> str:
    # a key of the source format by its name; any other key by its position only
    if isinstance(key, str) and key in cat.SOURCE_FORMAT_KEYS:
        return _at(where, key)
    return f"{where}[{position}]"


class _SourceRows(_ToRows):
    """The rows of the source workbook's sheets; the helpers of the case workbook's way."""

    def __init__(self) -> None:
        super().__init__()
        self.rows = {s.name: [] for s in cat.SOURCE_SHEETS}
        self.source_row: dict[str, Any] = {}
        # the line ids seen so far: sheet parts names a line by its id, which is unique
        self.ids: set[str] = set()

    def keys(self, obj: Mapping[Any, Any], allowed: tuple[str, ...], file: str, where: str) -> None:
        for position, key in enumerate(obj):
            if key not in allowed:
                self.bad("unknown_key", file, _name(where, key, position))

    def place(self, cells: dict[str, Any], place: Any, file: str, where: str) -> None:
        """A line's place or a not_given row's place: one cell per key."""
        if place is ABSENT:
            return
        if not isinstance(place, dict) or not place:
            # an empty object reads back as no key
            self.bad("shape", file, where)
            return
        self.keys(place, cat.PLACE_KEYS, file, where)
        for key in cat.PLACE_KEYS:
            self.put(cells, key, place.get(key, ABSENT), file, _at(where, key))

    # the source file

    def source(self, data: Any) -> None:
        f = SOURCE
        if not isinstance(data, dict):
            self.bad("shape", f, "")
            return
        self.keys(data, cat.SOURCE_KEYS, f, "")
        if data.get("format") != cat.SOURCE_FORMAT:
            self.bad("format", f, "format")
        self.case = data.get("case", ABSENT)
        self.put(self.source_row, "case", self.case, f, "case")
        self.put(self.source_row, "citation", data.get("citation", ABSENT), f, "citation")
        values = data.get("values", ABSENT)
        if not isinstance(values, list):
            self.bad("shape", f, "values")
        else:
            for i, line in enumerate(values):
                self.line(line, f, f"values[{i}]")
        not_given = data.get("not_given", ABSENT)
        if not isinstance(not_given, list):
            self.bad("shape", f, "not_given", RULE_NOT_GIVEN)
        else:
            for i, item in enumerate(not_given):
                self.not_given(item, f, f"not_given[{i}]")

    def line(self, line: Any, file: str, where: str) -> None:
        if not isinstance(line, dict):
            self.bad("shape", file, where)
            return
        self.keys(line, cat.LINE_KEYS, file, where)
        cells: dict[str, Any] = {}
        line_id = line.get("id", ABSENT)
        self.put(cells, "id", line_id, file, _at(where, "id"))
        if isinstance(line_id, str):
            if line_id in self.ids:
                self.bad("duplicate", file, _at(where, "id"))
            self.ids.add(line_id)
        self.put(cells, "quantity", line.get("quantity", ABSENT), file, _at(where, "quantity"))
        self.place(cells, line.get("place", ABSENT), file, _at(where, "place"))
        self.put(cells, "class", line.get("class", ABSENT), file, _at(where, "class"))
        # an id that put refused already is not refused a second time for the value's parts
        refused = line_id is not ABSENT and "id" not in cells
        self.value(cells, line_id, line.get("value", ABSENT), file, where, refused)
        unit = line.get("unit", ABSENT)
        if unit is ABSENT:
            self.bad("shape", file, _at(where, "unit"), RULE_UNIT)
        elif unit != "":
            # the empty unit is an empty cell
            self.put(cells, "unit", unit, file, _at(where, "unit"))
        for key in ("basis", "pressure_basis", "converted_from", "arithmetic", "reading", "note"):
            self.put(cells, key, line.get(key, ABSENT), file, _at(where, key))
        flag = line.get("value_added_in_copy", ABSENT)
        if flag is not ABSENT:
            if isinstance(flag, bool):
                cells["value_added_in_copy"] = cat.TRUE_WORD if flag else cat.FALSE_WORD
                self.mark(cells, "value_added_in_copy", file, _at(where, "value_added_in_copy"))
            else:
                self.bad("shape", file, _at(where, "value_added_in_copy"), RULE_FLAG)
        self.rows["lines"].append(cells)

    def value(self, cells: dict[str, Any], line_id: Any, value: Any, file: str, where: str,
              id_refused: bool = False) -> None:
        """A line's value: a number into cell value, a text into cell value_text, an object
        or a list into rows of sheet parts, which name the line by its id."""
        at = _at(where, "value")
        if value is ABSENT:
            self.bad("shape", file, at, RULE_LINE_VALUE)
        elif value is None:
            self.bad("null", file, at)
        elif isinstance(value, bool):
            self.bad("shape", file, at)
        elif is_number(value):
            self.put(cells, "value", value, file, at)
        elif isinstance(value, str):
            self.put(cells, "value_text", value, file, at)
        elif isinstance(value, (dict, list)):
            if not id_refused and self.key_text(line_id, file, _at(where, "id")):
                self.parts(line_id, value, file, at, _at(where, "id"))
        else:  # pragma: no cover - JSON holds no other kind
            self.bad("shape", file, at)

    def parts(self, line_id: str, value: dict[str, Any] | list[Any], file: str, where: str, id_where: str) -> None:
        if not value:
            # an empty object or list has no row
            self.bad("shape", file, where, RULE_PARTS)
            return
        if isinstance(value, list):
            for index, element in enumerate(value):
                self.part(line_id, ABSENT, index + 1, element, file, f"{where}[{index}]", id_where)
            return
        for position, (key, part) in enumerate(value.items()):
            place = f"{where}[{position}]"
            if isinstance(part, list):
                if not part:
                    self.bad("shape", file, place, RULE_PARTS)
                    continue
                for index, element in enumerate(part):
                    self.part(line_id, key, index + 1, element, file, f"{place}[{index}]", id_where, place)
            else:
                self.part(line_id, key, ABSENT, part, file, place, id_where, place)

    def part(self, line_id: str, key: Any, position: Any, element: Any, file: str, where: str, id_where: str,
             key_where: str | None = None) -> None:
        """One row of sheet parts: the line's id, the key or the position, and the value."""
        row: dict[str, Any] = {"line_id": line_id}
        self.mark(row, "line_id", file, id_where)
        if key is not ABSENT:
            self.put(row, "key", key, file, key_where or where)
        if position is not ABSENT:
            row["position"] = position
            self.mark(row, "position", file, where)
        if element is None:
            self.bad("null", file, where)
        elif isinstance(element, (bool, dict, list)):
            self.bad("shape", file, where, RULE_PARTS)
        elif is_number(element):
            self.put(row, "value", element, file, where)
        elif isinstance(element, str):
            self.put(row, "value_text", element, file, where)
        else:  # pragma: no cover - JSON holds no other kind
            self.bad("shape", file, where)
        self.rows["parts"].append(row)

    def not_given(self, item: Any, file: str, where: str) -> None:
        if not isinstance(item, dict):
            self.bad("shape", file, where)
            return
        self.keys(item, cat.NOT_GIVEN_KEYS, file, where)
        row: dict[str, Any] = {}
        self.put(row, "quantity", item.get("quantity", ABSENT), file, _at(where, "quantity"))
        self.place(row, item.get("place", ABSENT), file, _at(where, "place"))
        self.put(row, "answer", item.get("answer", ABSENT), file, _at(where, "answer"))
        if not row:
            # an empty object reads back as no row
            self.bad("shape", file, where)
            return
        self.rows["not_given"].append(row)

    # the drawing record

    def drawing(self, data: Any) -> None:
        f = DRAWING
        if not isinstance(data, dict):
            self.bad("shape", f, "")
            return
        self.keys(data, cat.DRAWING_KEYS, f, "")
        if data.get("case", ABSENT) != self.case:
            self.bad("case", f, "case", RULE_DRAWING_CASE)
        sheet = data.get("source_sheet", ABSENT)
        if not isinstance(sheet, dict) or any(key not in sheet for key in cat.FILE_KEYS):
            self.bad("shape", f, "source_sheet", RULE_FILE_RECORD)
        else:
            # not held: the converter writes it from the source file that it writes
            self.keys(sheet, cat.FILE_KEYS, f, "source_sheet")
        images = data.get("images", ABSENT)
        if not isinstance(images, dict) or any(key not in images for key in cat.FILE_KEYS):
            # an empty cell of the image's SHA-256 is filled from the image: the record would
            # not come back as it was given
            self.bad("shape", f, "images", RULE_FILE_RECORD)
            return
        self.keys(images, cat.FILE_KEYS, f, "images")
        self.put(self.source_row, "image_file", images.get("file", ABSENT), f, "images.file")
        self.put(self.source_row, "image_sha256", images.get("sha256", ABSENT), f, "images.sha256")

    def places(self, tables: Mapping[str, Table]) -> dict[tuple[str, str], tuple[str, str]]:
        """Each filled cell of the tables with the file and the key path that it holds."""
        out: dict[tuple[str, str], tuple[str, str]] = {}
        for sheet in cat.SOURCE_SHEETS:
            table = tables[sheet.name]
            for number, row in enumerate(self.rows[sheet.name], 2):
                for column, origin in self.origin.get(id(row), {}).items():
                    out[(sheet.name, table.cell(number, column))] = origin
        return out


def to_tables(source: Any, drawing: Any = ABSENT) -> tuple[dict[str, Table], list[Problem]]:
    """The tables of the source workbook that hold ``source`` and, unless it is ABSENT, the
    image's part of ``drawing``; the problems of what they cannot hold.

    When the files can be held, the tables are checked as a workbook's cells are checked:
    their contents by their columns' kinds, and each number's precision in a cell. Such a
    problem names the cell of the workbook that would be written and, where the cell holds a
    key of a file, that file and the key's path.
    """
    rows = _SourceRows()
    rows.source(source)
    if drawing is not ABSENT:
        rows.drawing(drawing)
    rows.rows["source"] = [rows.source_row] if rows.source_row else []
    tables = {s.name: make_table(s, rows.rows[s.name]) for s in cat.SOURCE_SHEETS}
    problems = list(rows.problems)
    if not problems:
        found = check_cells(tables) + _precision(tables)
        places = rows.places(tables)
        for problem in found:
            origin = places.get((problem.sheet, problem.cell)) if problem.file is None else None
            if origin is not None:
                problem = dataclasses.replace(problem, file=origin[0], where=origin[1])
            problems.append(problem)
    return tables, problems
