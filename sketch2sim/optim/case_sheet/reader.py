"""The strict reader of the two workbooks (the case workbook and the source workbook, each
by its catalogue's sheets), on openpyxl and the standard library.

It reads with ``data_only=False`` and refuses, naming the sheet and the cell and never a
value: a formula or an error value; a number format that shows a number other than it is
(a percent, a number scaled by a thousand, a format that hides it, or a built-in format
that openpyxl does not know, such as the date formats of East Asian locales); a date
anywhere; merged cells; a hidden sheet, or a hidden row or column inside a table; an
unknown or missing sheet or column, a column named twice, a cell outside a table. An
unknown sheet is named by its position, an unknown column by its header's cell, never by
the name that the workbook gives it. The rules of a cell's content (number text where a
number belongs, a number where a text belongs, a word outside its list, a blank text)
are those of :func:`.tables.check_cells`.

Only the cells that the file holds are read: a far cell that holds nothing but a style
costs nothing.
"""

from __future__ import annotations

import datetime
import io
import re
import warnings
from pathlib import Path
from typing import Any

from openpyxl import load_workbook
from openpyxl.styles.numbers import BUILTIN_FORMATS
from openpyxl.utils import column_index_from_string, get_column_letter
from openpyxl.worksheet.formula import ArrayFormula, DataTableFormula
from openpyxl.worksheet.worksheet import Worksheet

from . import catalogue as cat
from .tables import Problem, Table, is_number

__all__ = ["WORKBOOK", "misleading_format", "read_workbook"]

WORKBOOK = "workbook"
_DATES = (datetime.datetime, datetime.date, datetime.time, datetime.timedelta)
_FORMAT_NOISE = re.compile(r'"[^"]*"|\\.|_.|\*.|\[[^\]]*\]')
_FIRST_CUSTOM_FORMAT = 164
"""The first id of a number format that a workbook defines itself (ECMA-376, 18.8.30)."""
_LAST_COLUMN = 16384


def misleading_format(number_format: str | None) -> bool:
    """Whether a number format shows a number other than the cell holds it: as a percent,
    scaled by a thousand, or not at all (an empty section of the format hides its
    numbers)."""
    if not number_format or number_format == "General":
        return False
    stripped = _FORMAT_NOISE.sub("", number_format)
    if "%" in stripped:
        return True
    sections = stripped.split(";")
    if len(sections) > 1 and any(not section.strip() for section in sections[:3]):
        return True
    for section in sections:
        for i, char in enumerate(section):
            if char != ",":
                continue
            before = section[i - 1] if i > 0 else ""
            after = section[i + 1] if i + 1 < len(section) else ""
            # a comma between two digit places groups thousands; any other scales
            if not (before and before in "0#?" and after and after in "0#?"):
                return True
    return False


def _unknown_builtin(cell: Any) -> bool:
    # a built-in format id that openpyxl has no code for reads as 'General'; Excel uses
    # such ids for the date and time formats of East Asian and Thai locales
    style = getattr(cell, "_style", None)
    fmt_id = getattr(style, "numFmtId", 0)
    return fmt_id < _FIRST_CUSTOM_FORMAT and fmt_id not in BUILTIN_FORMATS


def _raw_problem(cell: Any) -> str | None:
    value = cell.value
    if cell.data_type == "f" or isinstance(value, (ArrayFormula, DataTableFormula)):
        return "formula"
    if cell.data_type == "e":
        return "error_value"
    if isinstance(value, _DATES):
        return "date"
    if is_number(value) and (_unknown_builtin(cell) or misleading_format(cell.number_format)):
        return "number_format"
    return None


def _hidden_columns(ws: Worksheet) -> set[int]:
    hidden: set[int] = set()
    for key, dimension in ws.column_dimensions.items():
        if not dimension.hidden:
            continue
        low = dimension.min or column_index_from_string(key)
        high = dimension.max or low
        hidden.update(range(low, min(high, _LAST_COLUMN) + 1))
    return hidden


def _held_cells(ws: Worksheet) -> list[Any]:
    """The cells that the file holds, by row and then by column. openpyxl keeps them in a
    mapping by (row, column); walking the used range instead would make a cell object for
    every empty place of it."""
    held = ws._cells  # noqa: SLF001 - the one way to read only the cells that exist
    return [held[key] for key in sorted(held)]


def _read_sheet(ws: Worksheet, sheet: cat.Sheet) -> tuple[Table, list[Problem]]:
    name = sheet.name
    problems: list[Problem] = []
    if ws.sheet_state != "visible":
        problems.append(Problem("hidden", sheet=name))
    for merged in ws.merged_cells.ranges:
        problems.append(Problem("merged", sheet=name, cell=merged.start_cell.coordinate))
    cells = [cell for cell in _held_cells(ws) if cell.value is not None]
    header: dict[int, str] = {}
    letters: dict[str, str] = {}
    for cell in cells:
        if cell.row != 1:
            continue
        value = cell.value
        if not isinstance(value, str) or value not in sheet.names:
            problems.append(Problem("unknown_column", sheet=name, cell=cell.coordinate))
            continue
        if value in letters:
            problems.append(Problem("duplicate_column", sheet=name, cell=cell.coordinate))
            continue
        letters[value] = get_column_letter(cell.column)
        header[cell.column] = value
    width = max((cell.column for cell in cells), default=0)
    for column in sheet.columns:
        if column.name not in letters:
            problems.append(Problem("missing_column", sheet=name, where=column.name))
            # its cells read as empty; the address of its place lies past the table
            letters[column.name] = get_column_letter(min(_LAST_COLUMN, width + 1 + len(letters)))
    for index in sorted(_hidden_columns(ws) & set(header)):
        problems.append(Problem("hidden", sheet=name, cell=f"{get_column_letter(index)}1"))
    rows: dict[int, dict[str, Any]] = {}
    last = 1
    for cell in cells:
        if cell.row < 2:
            continue
        last = cell.row
        if cell.column not in header:
            problems.append(Problem("outside_table", sheet=name, cell=cell.coordinate))
            continue
        code = _raw_problem(cell)
        if code:
            problems.append(Problem(code, sheet=name, cell=cell.coordinate))
            continue
        rows.setdefault(cell.row, {})[header[cell.column]] = cell.value
    for number, dimension in sorted(ws.row_dimensions.items()):
        if dimension.hidden and isinstance(number, int) and number <= last:
            problems.append(Problem("hidden", sheet=name, cell=f"A{number}"))
    table = Table(sheet, letters)
    table.rows.extend((number, rows[number]) for number in sorted(rows))
    return table, problems


def read_workbook(source: str | Path | bytes,
                  sheets: tuple[cat.Sheet, ...] = cat.SHEETS) -> tuple[dict[str, Table], list[Problem]]:
    """The tables of a workbook (a path, or the bytes of an .xlsx file) of the catalogue
    ``sheets`` (the case workbook's by default) and the problems of its form. A file that
    cannot be read, or that is not a workbook that openpyxl reads, gives no table and one
    problem."""
    try:
        data = source if isinstance(source, bytes) else Path(source).read_bytes()
    except OSError:
        return {}, [Problem("unreadable", file=WORKBOOK, where="file")]
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            # from memory, so that openpyxl does not judge the file by its name
            wb = load_workbook(io.BytesIO(data), data_only=False, keep_links=False, rich_text=False)
    except Exception:  # noqa: BLE001 - every file that openpyxl cannot read is refused alike
        return {}, [Problem("not_xlsx", file=WORKBOOK, where="file")]
    problems: list[Problem] = []
    tables: dict[str, Table] = {}
    names = wb.sheetnames
    known = {s.name for s in sheets}
    for position, sheet_name in enumerate(names, 1):
        if sheet_name not in known:
            problems.append(Problem("unknown_sheet", sheet=f"#{position}"))
    for sheet in sheets:
        if sheet.name not in names:
            problems.append(Problem("missing_sheet", sheet=sheet.name))
            continue
        ws = wb[sheet.name]
        if not isinstance(ws, Worksheet):
            problems.append(Problem("not_a_table", sheet=sheet.name))
            continue
        table, sheet_problems = _read_sheet(ws, sheet)
        tables[sheet.name] = table
        problems += sheet_problems
    for sheet in sheets:
        if sheet.name not in tables:
            letters = {c.name: get_column_letter(i) for i, c in enumerate(sheet.columns, 1)}
            tables[sheet.name] = Table(sheet, letters)
    return tables, problems
