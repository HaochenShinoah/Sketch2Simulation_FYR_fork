"""Tables in memory, problem lines, and the rules of a cell's content.

A :class:`Table` is one sheet as rows of cells: the reader makes it from a workbook, and
``from-json`` makes it from the two JSON files before it writes the workbook. The rules of
a cell's content (:func:`check_cells`) are the same for both, so ``from-json`` refuses
what ``check`` would refuse, naming the same cell.

A :class:`Problem` is one line of a command's output. It names a code and a place: a sheet
and a cell, or a file and a key path, or both. It never holds a value, an id or a label of
the sheet: a key path names a key of the two formats by its name and any other key (a
component, a constant) by its position.
"""

from __future__ import annotations

import datetime
import math
import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any

from openpyxl.utils import get_column_letter

from . import catalogue as cat

__all__ = [
    "RULES",
    "RULE_COLUMN_ROW",
    "RULE_DEFAULT_VALUE",
    "RULE_QUESTION",
    "RULE_RANGE_NOTE",
    "RULE_VERSION",
    "TEXT_LIMIT",
    "Problem",
    "Table",
    "check_cells",
    "is_finite",
    "is_number",
    "is_whole",
    "make_table",
    "number_survives",
    "text_problem",
]

TEXT_LIMIT = 32767
"""The most characters a cell of Excel holds."""
_ESCAPE = re.compile(r"_x[0-9A-Fa-f]{4}_|x005F_")
_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\r\ud800-\udfff\ufffe\uffff]")

RULES: dict[str, str] = {
    "not_in_list": "a cell with a list holds one of the words of its list, which are the formats' words",
    "duplicate": (
        "an id, a reaction's name, a question's id, a limit's id and a column's label appear once; a"
        " component, a set, a constant and a range's quantity appear once in their record"
    ),
    "empty_text": "a text is not empty: an empty cell means an absent key",
    "blank_text": "a text is not spaces alone",
    "spaces": "a name or a reference has no space at either end",
    "text": (
        "a text holds no control character, no carriage return, no character that XML cannot hold,"
        " no escape _xHHHH_, and at most 32767 characters"
    ),
    "number_like": "a value given as a text is no text that reads as a number: a number goes into the column value",
    "key_order": "the workbook writes the keys of an object in the order of the formats",
    "absent_key": "the workbook writes the limits of a reactions file as a list, an empty one when there are none",
    "not_held": "a workbook is written only when it holds every value of the files",
}
"""The rule of the formats or of the workbook that a problem's code names. A problem's line
carries it under the key ``rule``, unless the problem names a rule of its own."""

RULE_VERSION = "the reactions file counts its own version (USER_SHEET.md 2.2)"
RULE_DEFAULT_VALUE = "a DEFAULT entry has its key value: an empty value cell reads back as null"
RULE_QUESTION = "an answered question has its id and its answer (ANSWERS_FORMAT.md)"
RULE_COLUMN_ROW = "a stage count, a feed stage or a condenser type under values belongs to the column that names it"
RULE_RANGE_NOTE = "a fitted range's note stands only on a set whose fitted range is ranges"


@dataclass(frozen=True)
class Problem:
    """One problem: a code and a place (sheet and cell, or file and key path, or both), and
    the rule that it breaks, where it names one (``rule``, else the rule of its code)."""

    code: str
    sheet: str | None = None
    cell: str | None = None
    file: str | None = None
    where: str | None = None
    extra: tuple[tuple[str, str], ...] = ()
    rule: str | None = None

    def line(self) -> dict[str, str]:
        """The output line: ``code`` first, then the place, in a fixed order, then the rule."""
        out = {"code": self.code}
        for key in ("sheet", "cell", "file", "where"):
            value = getattr(self, key)
            if value is not None:
                out[key] = value
        out.update(self.extra)
        rule = self.rule if self.rule is not None else RULES.get(self.code)
        if rule is not None:
            out["rule"] = rule
        return out


def is_number(value: Any) -> bool:
    """A number of JSON: an int or a float, never a bool."""
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def is_whole(value: Any) -> bool:
    """A whole number: an int, or a finite float with no fraction."""
    if not is_number(value):
        return False
    return isinstance(value, int) or (math.isfinite(value) and float(value).is_integer())


def is_finite(value: Any) -> bool:
    """A number that a cell holds: a finite float, or an int that a float can hold. A file
    made by hand can hold an int too large for a float."""
    if not is_number(value):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:
        return False


def number_survives(value: Any) -> bool:
    """Whether a number comes back from a cell as the same number.

    openpyxl writes a number with '%.16g' and reads it back as an int when the text has
    no '.', 'e' or 'E', else as a float; Excel keeps at most 17 significant digits too.
    A float that needs 17 significant digits changes in value, and so does an int of more
    than 16 digits.
    """
    if not is_finite(value):
        return False
    text = format(value, ".16g")
    back: int | float = float(text) if any(c in text for c in ".eE") else int(text)
    return back == value


def text_problem(text: str) -> str | None:
    """Why a text cannot be held by a cell as it is; None when it can.

    An empty text reads back as an empty cell, that is an absent key (``empty_text``). A
    text of spaces alone is lost by Excel (``blank_text``). A control character, a
    carriage return (XML reads it back as a line feed), a character that XML cannot hold
    (a lone surrogate, U+FFFE, U+FFFF), the escapes ``_xHHHH_`` of Excel's string tables
    and a text longer than a cell holds do not come back unchanged (``text``).
    """
    if text == "":
        return "empty_text"
    if not text.strip():
        return "blank_text"
    if len(text) > TEXT_LIMIT or _CONTROL.search(text) or _ESCAPE.search(text):
        return "text"
    return None


_NUMBER_TEXT = re.compile(r"[+-]?(?:\d[\d,]*(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?%?", re.ASCII)
_DATES = (datetime.datetime, datetime.date, datetime.time, datetime.timedelta)


def _number_text(text: str) -> bool:
    return _NUMBER_TEXT.fullmatch(text.strip()) is not None


def reads_as_number(text: str) -> bool:
    """Whether a text reads as a number: the number text above (a sign, digits with commas, a
    point, an exponent, a % sign at the end), or what Python's ``float`` reads after a strip
    (also nan, inf, infinity and 1_000). A text that holds digits among other signs, such as
    a name with a number or digits with a unit, does not."""
    if _number_text(text):
        return True
    try:
        float(text.strip())
    except ValueError:
        return False
    return True


@dataclass
class Table:
    """One sheet as rows: ``rows`` holds (row number, {column: value}) for each row that
    is not blank; an absent column is an empty cell."""

    sheet: cat.Sheet
    letters: dict[str, str]
    rows: list[tuple[int, dict[str, Any]]] = field(default_factory=list)

    def cell(self, row: int, column: str) -> str:
        """The address of a cell, such as ``G7``."""
        return f"{self.letters[column]}{row}"

    def problem(self, code: str, row: int, column: str | None = None, rule: str | None = None) -> Problem:
        """A problem at a cell, or at the row's first cell when no column is named."""
        name = column if column is not None else self.sheet.columns[0].name
        return Problem(code, sheet=self.sheet.name, cell=self.cell(row, name), rule=rule)


def make_table(sheet: cat.Sheet, rows: Iterable[Mapping[str, Any]]) -> Table:
    """A table in the catalogue's column order, its rows numbered from 2."""
    letters = {c.name: get_column_letter(i) for i, c in enumerate(sheet.columns, 1)}
    table = Table(sheet, letters)
    for number, row in enumerate(rows, 2):
        table.rows.append((number, dict(row)))
    return table


def _kind_of(sheet: cat.Sheet, column: cat.Column, row: Mapping[str, Any]) -> str:
    if column.kind != cat.VALUE:
        return column.kind
    kind = cat.value_kind(row.get("quantity"))
    return {cat.COMPOSITION: cat.COMPOSITION, cat.TEXT: cat.TEXT, cat.COUNT: cat.COUNT}.get(
        kind, cat.NUMBER
    )


def cell_problem(kind: str, column: cat.Column, value: Any) -> str | None:
    """The code of what is wrong with a cell's value for its kind; None when it fits.

    ``value`` is a value of Python as the cell holds it (str, int, float or bool); an
    empty cell is never passed. A text cell follows :func:`text_problem`, and a cell of a
    name or a reference (``Column.trimmed``) holds no space at either end (``spaces``):
    such a space cannot be seen, and a reference with it names no row. A value given as a
    text (``Column.no_number_text``) is no text that reads as a number (``number_like``).
    The one flag cell of the source workbook (``Column.flag``) takes a real TRUE or FALSE,
    tested before any number, or a word of its list in any case of letters; every other
    text and every number, 1 and 0 included, is ``not_in_list``.
    """
    if isinstance(value, _DATES):
        return "date"
    if column.flag:
        if isinstance(value, bool) or (isinstance(value, str) and value.lower() in column.choices):
            return None
        return "not_in_list"
    if kind == cat.COMPOSITION:
        return "composition_value"
    if kind in (cat.TEXT, cat.WORD):
        if not isinstance(value, str):
            return "not_text"
        if kind == cat.WORD:
            return None if value in column.choices else "not_in_list"
        code = text_problem(value)
        if code:
            return code
        if column.no_number_text and reads_as_number(value):
            return "number_like"
        if column.trimmed and value != value.strip():
            return "spaces"
        return None
    # NUMBER or COUNT
    if isinstance(value, str):
        return "number_text" if _number_text(value) else "not_number"
    if not is_finite(value):
        return "not_number"
    if kind == cat.COUNT and not is_whole(value):
        return "not_whole"
    return None


def check_cells(tables: Mapping[str, Table]) -> list[Problem]:
    """The problems of the cells' contents: a text where a number belongs, number text, a
    word outside its list, a count that is not whole, a value on a composition's row, a
    text that a cell cannot hold, a space at an end of a name or a reference, a value given
    as a text that reads as a number, a flag that is not one of its words."""
    problems: list[Problem] = []
    for table in tables.values():
        for number, row in table.rows:
            for column in table.sheet.columns:
                if column.name not in row:
                    continue
                code = cell_problem(_kind_of(table.sheet, column, row), column, row[column.name])
                if code:
                    problems.append(table.problem(code, number, column.name))
    return problems
