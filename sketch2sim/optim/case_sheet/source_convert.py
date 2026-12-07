"""The conversion between ``source.json`` (with the image's part of ``drawing.json``) and the
tables of the source workbook ``source_CASE.xlsx``.

:func:`to_tables` puts every key of the source file into its one cell: the case and the
citation into sheet ``source``, each line of ``values`` into a row of sheet ``lines``, the
parts of a value that is an object or a list into rows of sheet ``parts``, and each row of
``not_given`` into a row of its sheet. With the drawing record, the image's file name and
SHA-256 go into sheet ``source`` too; the record's ``source_sheet`` is not held, because the
converter writes it from the source file that it writes. It refuses a key or a shape that
the sheets cannot hold, so that nothing is dropped: an unknown key (the source's own
``drawing`` block among them), a null, an empty text, a line id given twice, a value without
its line's id, an empty object or list, a part that is itself an object, or a list inside a
list, a line without its id, its value or its unit, a source without ``not_given``, a drawing
record whose ``images`` or ``source_sheet`` lacks its file or its SHA-256. Each refusal names
the file and the key path, never a value; a key of a value's object is named by its position.
The tables are then checked as the reader checks a workbook's (the cells, and the structure
by :func:`from_tables`), so that ``source-from-json`` refuses what the reader would refuse.

:func:`from_tables` is the strict reader's way back (amendment 226, 226.6 item 6; amendment
231, 231.9: the one message on the layout, B). An empty cell means that the key is absent,
except in the column ``unit``, where it is the empty text; the cells' kinds are checked
before, as for the case workbook (a number in a text column, any text in a column value, a
text that reads as a number in a column value_text are refused; the flag value_added_in_copy
takes a real TRUE or FALSE, or the words true and false in any case of letters, and the file
holds the boolean). It builds the source file with its keys in the order of the format, and
the image's two cells apart, and it refuses what has no place in the file: a row of sheet
``source`` other than row 2, an empty case or citation, a line without its id or with an id
given twice, a line with two values or with none, a second line classed production target,
a reference (``converted_from``, ``line_id``) that names no line, parts of a line whose
value cell is filled, a part with both value cells or with neither, and parts out of their
place: the parts of one value are all named or all elements of one list (the smaller group
of rows is named: rows without a key as empty, rows with a key as out of place); a name
without a position appears once, and a name is one value or the elements of one list, never
both; the positions of one list are 1 to n, each once. The positions alone give the order of
a list's elements, and the order of the rows never does; the keys of an object come in the
order of their first rows. Sheet ``not_given`` always gives the key ``not_given``: an empty
sheet gives an empty list. Each refusal names the sheet and the cell, never a value, and a
cell that its kind refuses already (a reference with a space at an end, a position that is
no whole number) is not named a second time. The source format's own check (``check_source``
of the loader) runs on the file that the converter writes.
"""

from __future__ import annotations

import dataclasses
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from . import catalogue as cat
from .convert import ABSENT, _ordered, _precision, _ToRows
from .tables import (
    Problem,
    Table,
    check_cells,
    is_finite,
    is_number,
    is_whole,
    make_table,
)

__all__ = ["DRAWING", "SOURCE", "SourceBuilt", "from_tables", "to_tables"]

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
RULE_SOURCE_CELLS = "the source workbook names its case and its citation in sheet source, row 2"
RULE_LINE_ID = "every line has its id, once: sheet parts and converted_from name a line by it"
RULE_ONE_VALUE = "a line or a part has one value: a number in value or a text in value_text, not both"
RULE_PARTS_OF_A_VALUE = "a line whose value cell is filled has no parts: parts stand for a value left empty"
RULE_PARTS_KIND = "the parts of one value are all named (a key on every row) or all the elements of one list"
RULE_POSITION = "the positions of one list are 1, 2, 3 ... n, each once; they alone give the order of its elements"
RULE_PART_NAME = "a name appears once among the parts of one value, or on each row of its list with a position"
RULE_REFERENCE = "converted_from and line_id name the id of a line of sheet lines"
RULE_TARGET = "one line at most is classed production target: the printed flow of the target product"


def _names_a_line(text: Any) -> bool:
    """A reference that can name a line: a text with no space at either end. Any other one
    is named by its cell's kind already (not_text, spaces)."""
    return isinstance(text, str) and text == text.strip()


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
        if line_id is ABSENT:
            self.bad("shape", file, _at(where, "id"), RULE_LINE_ID)
        if isinstance(line_id, str):
            if line_id in self.ids:
                self.bad("duplicate", file, _at(where, "id"))
            self.ids.add(line_id)
        self.put(cells, "quantity", line.get("quantity", ABSENT), file, _at(where, "quantity"))
        self.place(cells, line.get("place", ABSENT), file, _at(where, "place"))
        self.put(cells, "class", line.get("class", ABSENT), file, _at(where, "class"))
        # an id that is absent, or that put refused, is not refused a second time for the value's parts
        refused = "id" not in cells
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

    When the files can be held, the tables are checked as the reader checks a workbook: their
    contents by their columns' kinds, their structure (:func:`from_tables`), and each number's
    precision in a cell. Such a problem names the cell of the workbook that would be written
    and, where the cell holds a key of a file, that file and the key's path.
    """
    rows = _SourceRows()
    rows.source(source)
    if drawing is not ABSENT:
        rows.drawing(drawing)
    rows.rows["source"] = [rows.source_row] if rows.source_row else []
    tables = {s.name: make_table(s, rows.rows[s.name]) for s in cat.SOURCE_SHEETS}
    problems = list(rows.problems)
    if not problems:
        found = check_cells(tables) + from_tables(tables).problems + _precision(tables)
        places = rows.places(tables)
        for problem in found:
            origin = places.get((problem.sheet, problem.cell)) if problem.file is None else None
            if origin is not None:
                problem = dataclasses.replace(problem, file=origin[0], where=origin[1])
            problems.append(problem)
    return tables, problems


# -- from the tables to the source file ----------------------------------------------------


@dataclass
class SourceBuilt:
    """The source file built from the tables of the source workbook; the image's part of the
    drawing record (its ``file`` and ``sha256``, where the cells give them); the problems of
    the tables' structure; and the cell of each key path that a check names (``case``,
    ``citation``, ``values``, ``values[2]``, ``not_given[0]``, ``images.file``,
    ``images.sha256``), and of each column of a line (``values[2].class``)."""

    source: dict[str, Any]
    image: dict[str, Any]
    problems: list[Problem] = field(default_factory=list)
    places: dict[str, tuple[str, str]] = field(default_factory=dict)


class _SourceFromRows:
    def __init__(self, tables: Mapping[str, Table]) -> None:
        self.t = tables
        self.problems: list[Problem] = []
        self.places: dict[str, tuple[str, str]] = {}

    def bad(self, table: Table, code: str, number: int, column: str | None = None, rule: str | None = None) -> None:
        self.problems.append(table.problem(code, number, column, rule))

    def build(self) -> tuple[dict[str, Any], dict[str, Any]]:
        table = self.t["source"]
        cells: Mapping[str, Any] = {}
        for number, row in table.rows:
            if number == 2:
                cells = row
            else:
                self.bad(table, "outside_table", number)
        out: dict[str, Any] = {"format": cat.SOURCE_FORMAT}
        for key in ("case", "citation"):
            self.places[key] = ("source", table.cell(2, key))
            if key in cells:
                out[key] = cells[key]
            else:
                self.bad(table, "empty", 2, key, RULE_SOURCE_CELLS)
        image: dict[str, Any] = {}
        for key, column in (("file", "image_file"), ("sha256", "image_sha256")):
            self.places[f"images.{key}"] = ("source", table.cell(2, column))
            if column in cells:
                image[key] = cells[column]
        lines = self.lines()
        named = self.parts(lines)
        out["values"] = []
        for number, row, line in lines:
            # a line with two values, or whose parts rows are refused, is named there, not a
            # second time here
            given = "value" in row or "value_text" in row or line.get("id") in named
            if "value" not in line and not given:
                self.bad(self.t["lines"], "empty", number, "value", RULE_LINE_VALUE)
            out["values"].append(_ordered(line, cat.LINE_KEYS))
        out["not_given"] = self.not_given()
        for key, name in (("values", "lines"), ("not_given", "not_given")):
            sheet = self.t[name]
            self.places[key] = (name, sheet.cell(1, sheet.sheet.columns[0].name))
        return out, image

    def value_of(self, table: Table, number: int, row: Mapping[str, Any]) -> Any:
        """The one value of a row: its number or its text; ABSENT when it has none or both."""
        if "value" in row and "value_text" in row:
            self.bad(table, "two_values", number, "value_text", RULE_ONE_VALUE)
            return ABSENT
        if "value" in row:
            return row["value"]
        return row.get("value_text", ABSENT)

    def lines(self) -> list[tuple[int, Mapping[str, Any], dict[str, Any]]]:
        """Each row of sheet lines with its line: the cells in the format's keys."""
        table = self.t["lines"]
        out: list[tuple[int, Mapping[str, Any], dict[str, Any]]] = []
        ids: set[Any] = set()
        for number, row in table.rows:
            self.places[f"values[{len(out)}]"] = ("lines", table.cell(number, "id"))
            for column in table.sheet.columns:
                # the cell of each column of the line, for a check that names the column at fault
                self.places[f"values[{len(out)}].{column.name}"] = ("lines", table.cell(number, column.name))
            line: dict[str, Any] = {}
            if "id" not in row:
                self.bad(table, "empty", number, "id", RULE_LINE_ID)
            else:
                line["id"] = row["id"]
                if row["id"] in ids:
                    self.bad(table, "duplicate", number, "id", RULE_LINE_ID)
                ids.add(row["id"])
            for key in ("quantity", "class"):
                if key in row:
                    line[key] = row[key]
            place = {key: row[key] for key in cat.PLACE_KEYS if key in row}
            if place:
                line["place"] = place
            value = self.value_of(table, number, row)
            if value is not ABSENT:
                line["value"] = value
            # an empty unit cell is the empty text
            line["unit"] = row.get("unit", "")
            for key in ("basis", "pressure_basis", "converted_from", "arithmetic", "reading", "note"):
                if key in row:
                    line[key] = row[key]
            if "value_added_in_copy" in row:
                # the cell's rule holds it to a real TRUE or FALSE, or the words true and false
                # in any case of letters; the file holds the boolean
                flag = row["value_added_in_copy"]
                line["value_added_in_copy"] = (
                    flag if isinstance(flag, bool) else isinstance(flag, str) and flag.lower() == cat.TRUE_WORD
                )
            out.append((number, row, line))
        for number, _, line in out:
            named = line.get("converted_from", ABSENT)
            if _names_a_line(named) and named not in ids:
                self.bad(table, "reference", number, "converted_from", RULE_REFERENCE)
        # the loader's check_source refuses a second production target with no place of the
        # file; the reader names each one after the first at its class cell
        targets = [number for number, _, line in out if line.get("class") == cat.TARGET_CLASS]
        for number in targets[1:]:
            self.bad(table, "duplicate", number, "class", RULE_TARGET)
        return out

    def parts(self, lines: list[tuple[int, Mapping[str, Any], dict[str, Any]]]) -> set[Any]:
        """Put each value made of parts into its line (the first line of its id); the ids
        that rows of sheet parts name."""
        table = self.t["parts"]
        groups: dict[Any, list[tuple[int, Mapping[str, Any]]]] = {}
        for number, row in table.rows:
            if "line_id" not in row:
                self.bad(table, "empty", number, "line_id", RULE_REFERENCE)
                continue
            groups.setdefault(row["line_id"], []).append((number, row))
        first: dict[Any, tuple[int, Mapping[str, Any], dict[str, Any]]] = {}
        for item in lines:
            if "id" in item[2]:
                first.setdefault(item[2]["id"], item)
        for line_id, rows in groups.items():
            found = first.get(line_id)
            if found is None:
                if _names_a_line(line_id):
                    for number, _ in rows:
                        self.bad(table, "reference", number, "line_id", RULE_REFERENCE)
                continue
            _, line_row, line = found
            if "value" in line_row or "value_text" in line_row:
                for number, _ in rows:
                    self.bad(table, "two_values", number, "line_id", RULE_PARTS_OF_A_VALUE)
                continue
            value = self.parts_value(table, rows)
            if value is not ABSENT:
                line["value"] = value
        # a line_id with a space at an end is named by its cell; its line is not named again
        # for a value that it lacks
        return {line_id.strip() if isinstance(line_id, str) else line_id for line_id in groups}

    def parts_value(self, table: Table, rows: list[tuple[int, Mapping[str, Any]]]) -> Any:
        """The value that the parts rows of one line hold: a list, or an object whose parts
        are values or lists; ABSENT when a row is out of its place. The positions alone give
        the order of a list's elements; the keys of an object come in the order of their
        first rows."""
        ok = True
        parts: list[tuple[int, Mapping[str, Any], Any]] = []
        for number, row in rows:
            part = self.value_of(table, number, row)
            if part is ABSENT:
                # value_of names a row with both value cells; this names a row with neither
                if "value" not in row:
                    self.bad(table, "empty", number, "value", RULE_ONE_VALUE)
                ok = False
            parts.append((number, row, part))
        named = ["key" in row for _, row, _ in parts]
        if any(named) and not all(named):
            keyed = [number for (number, _, _), has in zip(parts, named) if has]
            plain = [number for (number, _, _), has in zip(parts, named) if not has]
            # the smaller group is out of place: a stray key on a list, or a name left out;
            # on a tie, the rows without a key
            if len(keyed) < len(plain):
                for number in keyed:
                    self.bad(table, "orphan", number, "key", RULE_PARTS_KIND)
            else:
                for number in plain:
                    self.bad(table, "empty", number, "key", RULE_PARTS_KIND)
            return ABSENT
        if not any(named):
            # the elements of one list
            elements = self.elements(table, parts)
            return elements if ok else ABSENT
        groups: dict[Any, list[tuple[int, Mapping[str, Any], Any]]] = {}
        for item in parts:
            groups.setdefault(item[1]["key"], []).append(item)
        obj: dict[Any, Any] = {}
        for key, group in groups.items():
            listed = ["position" in row for _, row, _ in group]
            if all(listed):
                obj[key] = self.elements(table, group)
                ok = ok and obj[key] is not ABSENT
            elif any(listed):
                # one name is one value or the elements of one list, never both
                for number, row, _ in group:
                    if "position" not in row:
                        self.bad(table, "empty", number, "position", RULE_PART_NAME)
                ok = False
            else:
                for number, _, _ in group[1:]:
                    self.bad(table, "duplicate", number, "key", RULE_PART_NAME)
                    ok = False
                obj[key] = group[0][2]
        return obj if ok else ABSENT

    def elements(self, table: Table, parts: list[tuple[int, Mapping[str, Any], Any]]) -> Any:
        """The elements of one list in the order of their positions, which are 1 to n, each
        once, for its n rows; ABSENT when a position or a value is out of its place."""
        ok = True
        at: dict[int, Any] = {}
        for number, row, part in parts:
            position = row.get("position", ABSENT)
            if position is ABSENT:
                self.bad(table, "empty", number, "position", RULE_POSITION)
                ok = False
            elif not is_whole(position) or not is_finite(position):
                # the cell's kind names it already
                ok = False
            elif not 1 <= position <= len(parts):
                self.bad(table, "position", number, "position", RULE_POSITION)
                ok = False
            elif int(position) in at:
                self.bad(table, "duplicate", number, "position", RULE_POSITION)
                ok = False
            else:
                at[int(position)] = part
            ok = ok and part is not ABSENT
        # n positions, each once and each in 1 to n, are the positions 1 to n
        return [at[position] for position in range(1, len(parts) + 1)] if ok else ABSENT

    def not_given(self) -> list[dict[str, Any]]:
        table = self.t["not_given"]
        out: list[dict[str, Any]] = []
        for number, row in table.rows:
            self.places[f"not_given[{len(out)}]"] = ("not_given", table.cell(number, "quantity"))
            item: dict[str, Any] = {}
            if "quantity" in row:
                item["quantity"] = row["quantity"]
            place = {key: row[key] for key in cat.PLACE_KEYS if key in row}
            if place:
                item["place"] = place
            if "answer" in row:
                item["answer"] = row["answer"]
            out.append(item)
        return out


def from_tables(tables: Mapping[str, Table]) -> SourceBuilt:
    """The source file and the image's part of the drawing record that the tables of the
    source workbook hold, with the problems of their structure, each at its cell."""
    rows = _SourceFromRows(tables)
    source, image = rows.build()
    return SourceBuilt(source, image, rows.problems, rows.places)
