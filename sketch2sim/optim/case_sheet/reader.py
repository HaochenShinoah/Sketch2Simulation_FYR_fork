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
_LAST_COLUMN = 16384


def misleading_format(number_format: str | None) -> bool:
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
            if not (before and before in "0#?" and after and after in "0#?"):
                return True
    return False


def _unknown_builtin(cell: Any) -> bool:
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
    try:
        data = source if isinstance(source, bytes) else Path(source).read_bytes()
    except OSError:
        return {}, [Problem("unreadable", file=WORKBOOK, where="file")]
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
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
