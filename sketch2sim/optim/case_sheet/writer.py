from __future__ import annotations

import io
import math
from collections.abc import Mapping

from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

from . import catalogue as cat
from .tables import Table

__all__ = ["NOTE_HEIGHT", "NOTE_WIDTH", "TEXT_FORMAT", "build_workbook", "note_height", "workbook_bytes"]

TEXT_FORMAT = "@"
LAST_ROW = 1048576
NOTE_AUTHOR = "case_sheet"
LIST_LIMIT = 255
NOTE_WIDTH = 320
NOTE_HEIGHT = 60
_NOTE_SHORT = 150
_NOTE_STEP = 45
_NOTE_STEP_HEIGHT = 15

_HEADER_FONT = Font(bold=True)
_HEADER_FILL = PatternFill("solid", start_color="FFDDEBF7", end_color="FFDDEBF7")
_AUDIT_FILL = PatternFill("solid", start_color="FFE7E6E6", end_color="FFE7E6E6")


def _is_text(column: cat.Column) -> bool:
    return column.kind in (cat.TEXT, cat.WORD)


def dropdown_rule(choices: tuple[str, ...]) -> str:
    rule = '"' + ",".join(choices) + '"'
    if len(rule) - 2 > LIST_LIMIT or any("," in c or '"' in c for c in choices):
        raise ValueError("a closed list does not fit a dropdown's rule")
    return rule


def note_height(note: str, growing: bool) -> int:
    if not growing:
        return NOTE_HEIGHT
    over = max(0, len(note) - _NOTE_SHORT)
    return NOTE_HEIGHT + _NOTE_STEP_HEIGHT * math.ceil(over / _NOTE_STEP)


def _sheet(wb: Workbook, sheet: cat.Sheet, table: Table | None) -> None:
    ws = wb.create_sheet(sheet.name)
    last = 2 if sheet.single else LAST_ROW
    for index, column in enumerate(sheet.columns, 1):
        letter = get_column_letter(index)
        head = ws.cell(row=1, column=index, value=column.name)
        head.font = _HEADER_FONT
        head.fill = _AUDIT_FILL if column.audit else _HEADER_FILL
        note = Comment(column.note, NOTE_AUTHOR)
        note.width = NOTE_WIDTH
        note.height = note_height(column.note, sheet.growing_notes)
        head.comment = note
        dimension = ws.column_dimensions[letter]
        dimension.width = column.width
        if _is_text(column):
            dimension.number_format = TEXT_FORMAT
            head.number_format = TEXT_FORMAT
        if column.kind == cat.WORD:
            rule = DataValidation(
                type="list",
                formula1=dropdown_rule(column.choices),
                allow_blank=True,
                showErrorMessage=True,
                errorStyle="stop",
                errorTitle="Not in the list",
                error="Choose one of the list.",
            )
            rule.add(f"{letter}2:{letter}{last}")
            ws.add_data_validation(rule)
    ws.freeze_panes = sheet.freeze
    if sheet.auto_filter:
        written = max((number for number, _row in table.rows), default=1) if table is not None else 1
        ws.auto_filter.ref = f"A1:{get_column_letter(len(sheet.columns))}{written}"
    if table is None:
        return
    for number, row in table.rows:
        for index, column in enumerate(sheet.columns, 1):
            if column.name not in row:
                continue
            value = row[column.name]
            cell = ws.cell(row=number, column=index, value=value)
            if isinstance(value, str):
                cell.data_type = "s"
                if _is_text(column):
                    cell.number_format = TEXT_FORMAT


def build_workbook(tables: Mapping[str, Table] | None = None,
                   sheets: tuple[cat.Sheet, ...] = cat.SHEETS) -> Workbook:
    wb = Workbook()
    wb.remove(wb.active)
    for sheet in sheets:
        _sheet(wb, sheet, (tables or {}).get(sheet.name))
    wb.active = 0
    return wb


def workbook_bytes(wb: Workbook) -> bytes:
    buffer = io.BytesIO()
    wb.save(buffer)
    return buffer.getvalue()
