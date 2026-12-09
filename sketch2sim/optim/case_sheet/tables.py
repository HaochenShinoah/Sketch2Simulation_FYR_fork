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

RULE_VERSION = "the reactions file counts its own version (USER_SHEET.md 2.2)"
RULE_DEFAULT_VALUE = "a DEFAULT entry has its key value: an empty value cell reads back as null"
RULE_QUESTION = "an answered question has its id and its answer (ANSWERS_FORMAT.md)"
RULE_COLUMN_ROW = "a stage count, a feed stage or a condenser type under values belongs to the column that names it"
RULE_RANGE_NOTE = "a fitted range's note stands only on a set whose fitted range is ranges"


@dataclass(frozen=True)
class Problem:
    code: str
    sheet: str | None = None
    cell: str | None = None
    file: str | None = None
    where: str | None = None
    extra: tuple[tuple[str, str], ...] = ()
    rule: str | None = None

    def line(self) -> dict[str, str]:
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
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def is_whole(value: Any) -> bool:
    if not is_number(value):
        return False
    return isinstance(value, int) or (math.isfinite(value) and float(value).is_integer())


def is_finite(value: Any) -> bool:
    if not is_number(value):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:
        return False


def number_survives(value: Any) -> bool:
    if not is_finite(value):
        return False
    text = format(value, ".16g")
    back: int | float = float(text) if any(c in text for c in ".eE") else int(text)
    return back == value


def text_problem(text: str) -> str | None:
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
    if _number_text(text):
        return True
    try:
        float(text.strip())
    except ValueError:
        return False
    return True


@dataclass
class Table:
    sheet: cat.Sheet
    letters: dict[str, str]
    rows: list[tuple[int, dict[str, Any]]] = field(default_factory=list)

    def cell(self, row: int, column: str) -> str:
        return f"{self.letters[column]}{row}"

    def problem(self, code: str, row: int, column: str | None = None, rule: str | None = None) -> Problem:
        name = column if column is not None else self.sheet.columns[0].name
        return Problem(code, sheet=self.sheet.name, cell=self.cell(row, name), rule=rule)


def make_table(sheet: cat.Sheet, rows: Iterable[Mapping[str, Any]]) -> Table:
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
    if isinstance(value, str):
        return "number_text" if _number_text(value) else "not_number"
    if not is_finite(value):
        return "not_number"
    if kind == cat.COUNT and not is_whole(value):
        return "not_whole"
    return None


def check_cells(tables: Mapping[str, Table]) -> list[Problem]:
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
