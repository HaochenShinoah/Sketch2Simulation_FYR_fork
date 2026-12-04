"""The strict reader of the case workbook, on openpyxl and the standard library.

It reads with ``data_only=False`` and refuses, naming the sheet and the cell and never a
value: a formula or an error value; a percent or scaled number format on a number; a date
anywhere; merged cells; a hidden sheet, or a hidden row or column inside a table; an
unknown or missing sheet or column, a column named twice, a cell outside a table. An
unknown sheet is named by its position, an unknown column by its header's cell, never by
the name that the workbook gives it. The rules of a cell's content (number text where a
number belongs, a number where a text belongs, a word outside its list) are those of
:func:`.tables.check_cells`.
"""

from __future__ import annotations

import datetime
import io
import re
import warnings
import zipfile
from pathlib import Path
from typing import Any

from openpyxl import load_workbook
from openpyxl.utils import column_index_from_string, get_column_letter
from openpyxl.worksheet.formula import ArrayFormula, DataTableFormula
from openpyxl.worksheet.worksheet import Worksheet

from . import catalogue as cat
from .tables import Problem, Table, is_number

__all__ = ["WORKBOOK", "read_workbook", "scaled_or_percent"]

WORKBOOK = "workbook"
_DATES = (datetime.datetime, datetime.date, datetime.time, datetime.timedelta)
_FORMAT_NOISE = re.compile(r'"[^"]*"|\\.|_.|\*.|\[[^\]]*\]')


def scaled_or_percent(number_format: str | None) -> bool:
    """Whether a number format shows a number as a percent or scaled by a thousand: what a
    person reads would then differ from what the cell holds."""
    if not number_format or number_format == "General":
        return False
    stripped = _FORMAT_NOISE.sub("", number_format)
    if "%" in stripped:
        return True
    for section in stripped.split(";"):
        for i, char in enumerate(section):
            if char != ",":
                continue
            before = section[i - 1] if i > 0 else ""
            after = section[i + 1] if i + 1 < len(section) else ""
            # a comma between two digit places groups thousands; any other scales
            if not (before in "0#?" and before and after in "0#?" and after):
                return True
    return False


def _raw_problem(cell: Any) -> str | None:
    value = cell.value
    if cell.data_type == "f" or isinstance(value, (ArrayFormula, DataTableFormula)):
        return "formula"
    if cell.data_type == "e":
        return "error_value"
    if isinstance(value, _DATES):
        return "date"
    if is_number(value) and scaled_or_percent(cell.number_format):
        return "number_format"
    return None


def _hidden_columns(ws: Worksheet) -> set[int]:
    hidden: set[int] = set()
    for key, dimension in ws.column_dimensions.items():
        if not dimension.hidden:
            continue
        low = dimension.min or column_index_from_string(key)
        high = dimension.max or low
        hidden.update(range(low, high + 1))
    return hidden


def _read_sheet(ws: Worksheet, sheet: cat.Sheet) -> tuple[Table, list[Problem]]:
    name = sheet.name
    problems: list[Problem] = []
    if ws.sheet_state != "visible":
        problems.append(Problem("hidden", sheet=name))
    for merged in ws.merged_cells.ranges:
        problems.append(Problem("merged", sheet=name, cell=merged.start_cell.coordinate))
    max_row = ws.max_row
    max_column = ws.max_column
    header: dict[int, str] = {}
    letters: dict[str, str] = {}
    for index in range(1, max_column + 1):
        value = ws.cell(row=1, column=index).value
        address = f"{get_column_letter(index)}1"
        if value is None:
            continue
        if not isinstance(value, str) or value not in sheet.names:
            problems.append(Problem("unknown_column", sheet=name, cell=address))
            continue
        if value in letters:
            problems.append(Problem("duplicate_column", sheet=name, cell=address))
            continue
        letters[value] = get_column_letter(index)
        header[index] = value
    for column in sheet.columns:
        if column.name not in letters:
            problems.append(Problem("missing_column", sheet=name, where=column.name))
            # its cells read as empty; the address of its place is past the table
            letters[column.name] = get_column_letter(max_column + 1 + len(letters))
    hidden = _hidden_columns(ws)
    for index in sorted(hidden & set(header)):
        problems.append(Problem("hidden", sheet=name, cell=f"{get_column_letter(index)}1"))
    table = Table(sheet, letters)
    last = 1
    for row in ws.iter_rows(min_row=2, max_row=max_row, max_col=max_column):
        number = row[0].row if row else 0
        cells: dict[str, Any] = {}
        for cell in row:
            if cell.value is None:
                continue
            last = number
            index = cell.column if isinstance(cell.column, int) else column_index_from_string(cell.column)
            if index not in header:
                problems.append(Problem("outside_table", sheet=name, cell=cell.coordinate))
                continue
            code = _raw_problem(cell)
            if code:
                problems.append(Problem(code, sheet=name, cell=cell.coordinate))
                continue
            cells[header[index]] = cell.value
        if cells:
            table.rows.append((number, cells))
    for number in range(1, last + 1):
        dimension = ws.row_dimensions.get(number)
        if dimension is not None and dimension.hidden:
            problems.append(Problem("hidden", sheet=name, cell=f"A{number}"))
    return table, problems


def read_workbook(source: str | Path | bytes) -> tuple[dict[str, Table], list[Problem]]:
    """The tables of a workbook (a path, or the bytes of an .xlsx file) and the problems
    of its form. A workbook that cannot be read gives no table and one problem."""
    try:
        handle: Any = io.BytesIO(source) if isinstance(source, bytes) else Path(source)
        if not isinstance(source, bytes) and not Path(source).is_file():
            return {}, [Problem("unreadable", file=WORKBOOK, where="file")]
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            wb = load_workbook(handle, data_only=False, keep_links=False, rich_text=False)
    except OSError:
        return {}, [Problem("unreadable", file=WORKBOOK, where="file")]
    except (zipfile.BadZipFile, KeyError, ValueError, TypeError):
        return {}, [Problem("not_xlsx", file=WORKBOOK, where="file")]
    problems: list[Problem] = []
    tables: dict[str, Table] = {}
    names = wb.sheetnames
    known = {s.name for s in cat.SHEETS}
    for position, sheet_name in enumerate(names, 1):
        if sheet_name not in known:
            problems.append(Problem("unknown_sheet", sheet=f"#{position}"))
    for sheet in cat.SHEETS:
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
    for sheet in cat.SHEETS:
        if sheet.name not in tables:
            letters = {c.name: get_column_letter(i) for i, c in enumerate(sheet.columns, 1)}
            tables[sheet.name] = Table(sheet, letters)
    return tables, problems
