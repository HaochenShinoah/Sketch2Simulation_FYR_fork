"""The writer of the two workbooks, the case workbook and the source workbook: the empty
templates (``new``, ``source-new``) and the case workbook that holds the JSON files
(``from-json``), all from the catalogue in code; for the source workbook the writer takes
the tables that :func:`source_convert.to_tables` builds.

Each sheet gets its header row with a one-line note on every header cell, the text
format '@' on every text column (so that a label stays a text and never turns into a
number or a date), a dropdown on every column of a closed list, and its panes frozen at
the sheet's cell (``Sheet.freeze``: below the header row, and in sheet lines of the source
workbook also right of the columns id, quantity, kind and label). Audit columns stand at the
right of each table, always visible, their headers shaded grey. No file of the template
is shipped: the code writes it.

The source workbook alone (amendment 231, 231.10: the one message on the layout, C) puts an
auto filter on the sheets of many rows (``Sheet.auto_filter``), from column A to the last
column and from row 1 to the last row written (row 1 when the sheet is empty), and lets a
note box grow with its note (``Sheet.growing_notes``): 320 px wide, 60 px high, and 15 px
more for each 45 characters, or part of 45, over 150. The case workbook keeps its first
row frozen, no filter and note boxes of 60 px.
"""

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
"""The last row of a sheet: the dropdowns of a table reach it."""
NOTE_AUTHOR = "case_sheet"
LIST_LIMIT = 255
"""Excel's limit on the characters of a list typed in a dropdown's rule."""
NOTE_WIDTH = 320
"""The width of a note box, in px."""
NOTE_HEIGHT = 60
"""The height of a note box, in px; in the source workbook its least height."""
_NOTE_SHORT = 150
_NOTE_STEP = 45
_NOTE_STEP_HEIGHT = 15

_HEADER_FONT = Font(bold=True)
_HEADER_FILL = PatternFill("solid", start_color="FFDDEBF7", end_color="FFDDEBF7")
_AUDIT_FILL = PatternFill("solid", start_color="FFE7E6E6", end_color="FFE7E6E6")


def _is_text(column: cat.Column) -> bool:
    return column.kind in (cat.TEXT, cat.WORD)


def dropdown_rule(choices: tuple[str, ...]) -> str:
    """The rule of a dropdown: the list typed in the rule, in double quotes."""
    rule = '"' + ",".join(choices) + '"'
    if len(rule) - 2 > LIST_LIMIT or any("," in c or '"' in c for c in choices):
        raise ValueError("a closed list does not fit a dropdown's rule")
    return rule


def note_height(note: str, growing: bool) -> int:
    """The height of a note's box: 60 px, and where it grows with its note (the source
    workbook), 15 px more for each 45 characters, or part of 45, over 150."""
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
                cell.data_type = "s"  # a text, also one that starts with '='
                if _is_text(column):
                    cell.number_format = TEXT_FORMAT


def build_workbook(tables: Mapping[str, Table] | None = None,
                   sheets: tuple[cat.Sheet, ...] = cat.SHEETS) -> Workbook:
    """A workbook of the catalogue ``sheets`` (the case workbook's by default; the source
    workbook's with :data:`.catalogue.SOURCE_SHEETS`): empty, or holding the rows of
    ``tables``."""
    wb = Workbook()
    wb.remove(wb.active)
    for sheet in sheets:
        _sheet(wb, sheet, (tables or {}).get(sheet.name))
    wb.active = 0
    return wb


def workbook_bytes(wb: Workbook) -> bytes:
    """The workbook as the bytes of an .xlsx file, made in memory."""
    buffer = io.BytesIO()
    wb.save(buffer)
    return buffer.getvalue()
