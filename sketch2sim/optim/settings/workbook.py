"""Reader of the settings workbook: the one module that opens the ``.xlsx``.

openpyxl in normal mode (Excel Tables need it; ``data_only`` stays False so a
formula is seen as a formula, never as a cached value), no pandas. The workbook
is read from one byte string, so the settings, the recorded sha256 and the copy
in the run folder come from the same save. Every cell inside a Table is
converted according to the catalogue, and every way a wrong number could be
read silently is refused (MANIFEST_SCHEMAS.md section 10):

* a formula cell, an Excel error value;
* a number shown through a format that scales it: percent (10 % is written
  0.10 in a General cell) or a trailing-comma thousands / millions format;
* a non-numeric cell under a numeric key or column (a unit typed into the
  value cell), a number stored as text, a number in a text cell, a date
  (including the East Asian date formats openpyxl does not recognise) or a
  TRUE / FALSE where a number belongs;
* a merged or hidden row (or a hidden column) inside a Table, a hidden data
  sheet, a Table with a totals row or without a header row;
* a duplicate key after whitespace and case normalization, an unknown key, a
  key row that is missing, a row without a key;
* an unknown or missing sheet, Table or column, and any value outside a Table
  (a value typed below a Table that did not grow would never be read).

A cell holding only spaces, or an empty string, counts as blank everywhere.
Every cell problem of the workbook is listed in one pass; the row, range, unit
and relation checks follow once the cells read (:mod:`.loader`, :mod:`.model`).
"""

from __future__ import annotations

import datetime as dt
import io
import math
import re
from dataclasses import dataclass, field
from pathlib import Path

import openpyxl
from openpyxl.utils import get_column_letter, range_boundaries
from openpyxl.utils.datetime import WINDOWS_EPOCH, from_excel

from sketch2sim.optim.settings.catalogue import (
    CAPEX_TABLES,
    DATA_SHEETS,
    DATE_TEXT_PATTERN,
    KEYS,
    LONG_COLUMNS,
    SHEETS,
    TABLES,
    KeySpec,
    Kind,
    TableSpec,
    norm,
)
from sketch2sim.optim.settings.errors import Problem, SettingsError

_NUMBER_TEXT = re.compile(r"^[+-]?(?:\d+(?:[.,]\d*)*|[.,]\d+)(?:[eE][+-]?\d+)?$")

# Built-in number formats that Excel writes without a format code for the date
# formats of East Asian locales (zh, ja, ko). openpyxl 3.1 does not know them, so
# it returns the date serial as a plain number with number_format 'General'.
EAST_ASIAN_DATE_FORMAT_IDS = frozenset(range(27, 37)) | frozenset(range(50, 59))

# Pieces of a number format that cannot scale it: quoted text, [..] blocks
# (colours, conditions, locale), escaped and padding characters.
_FORMAT_LITERALS = re.compile(r'"[^"]*"|\[[^\]]*\]|\\.|_.|\*.')


class _Invalid:
    """Marker for a cell that was refused (so it is reported once)."""

    def __repr__(self) -> str:
        return "<refused cell>"


INVALID = _Invalid()


@dataclass(frozen=True)
class CellValue:
    value: object
    ref: str


@dataclass
class LongRow:
    spec: KeySpec
    cells: dict[str, CellValue]

    def get(self, column: str) -> object:
        return self.cells[column].value

    def ref(self, column: str) -> str:
        return self.cells[column].ref


@dataclass
class WideRow:
    table: TableSpec
    cells: dict[str, CellValue]
    sheet_row: int

    def get(self, column: str) -> object:
        return self.cells[column].value

    def ref(self, column: str) -> str:
        return self.cells[column].ref


@dataclass
class WorkbookContent:
    path: Path
    long: dict[str, LongRow] = field(default_factory=dict)
    wide: dict[str, list[WideRow]] = field(default_factory=dict)


def read_workbook(path: str | Path, data: bytes | None = None) -> WorkbookContent:
    """Read and convert every Table of the workbook, or refuse it.

    ``data`` is the workbook's bytes when the caller has read them already (C0
    hashes and copies the same bytes it parses); otherwise the file is read here.
    """
    path = Path(path)
    problems: list[Problem] = []
    try:
        if data is None:
            data = path.read_bytes()
        wb = openpyxl.load_workbook(io.BytesIO(data), read_only=False, data_only=False)
    except Exception as exc:  # noqa: BLE001 - any failure means the file is unusable
        raise SettingsError(
            [Problem(path.name, f"cannot be opened as an .xlsx workbook ({exc})")]
        ) from exc

    content = WorkbookContent(path=path)
    read_long_tables: set[str] = set()
    epoch = getattr(wb, "epoch", WINDOWS_EPOCH)
    try:
        _check_sheets(wb, problems)
        located = _locate_tables(wb, problems)
        for spec in TABLES:
            if spec.name not in located:
                continue
            ws, table = located[spec.name]
            geometry = _check_table_frame(ws, table, spec, problems)
            if geometry is None:
                continue
            if spec.form == "long":
                _read_long(ws, spec, geometry, content, problems, epoch)
                read_long_tables.add(spec.sheet)
            else:
                content.wide[spec.name] = _read_wide(
                    ws, spec, geometry, problems, epoch
                )
        _check_outside_cells(wb, located, problems)
        for key in KEYS:
            if key.sheet in read_long_tables and key.row_id not in content.long:
                problems.append(Problem(key.sheet, f"the row '{key.key}' is missing"))
    finally:
        wb.close()

    if problems:
        raise SettingsError(problems)
    return content


def is_blank(value: object) -> bool:
    """None, an empty string or a string of spaces: a cell that looks empty."""
    return value is None or (isinstance(value, str) and not value.strip())


# ---------------------------------------------------------------------------
# Workbook and Table frame
# ---------------------------------------------------------------------------


def _check_sheets(wb, problems: list[Problem]) -> None:
    names = list(wb.sheetnames)
    for sheet in SHEETS:
        if sheet not in names:
            problems.append(Problem(sheet, "the sheet is missing"))
    for name in names:
        if name not in SHEETS:
            problems.append(
                Problem(
                    name,
                    "unknown sheet; the workbook holds only the sheets "
                    + ", ".join(SHEETS),
                )
            )
    for sheet in DATA_SHEETS:
        if sheet in names and wb[sheet].sheet_state != "visible":
            problems.append(
                Problem(
                    sheet,
                    f"the sheet is {wb[sheet].sheet_state}; unhide it (C0 reads every "
                    "cell of it)",
                )
            )


def _locate_tables(wb, problems: list[Problem]) -> dict[str, tuple]:
    expected = {t.name.casefold(): t for t in TABLES}
    located: dict[str, tuple] = {}
    for ws in wb.worksheets:
        # TableList.items() yields (name, ref) strings; values() yields the Tables.
        for table in ws.tables.values():
            name = table.displayName
            spec = expected.get(name.casefold())
            if spec is None:
                problems.append(
                    Problem(f"{ws.title}!{table.ref}", f"unknown Table '{name}'")
                )
                continue
            if ws.title != spec.sheet:
                problems.append(
                    Problem(
                        f"{ws.title}!{table.ref}",
                        f"Table '{name}' belongs on the sheet '{spec.sheet}'",
                    )
                )
                continue
            located[spec.name] = (ws, table)
    scoped = CAPEX_TABLES.keys() & located.keys()
    for spec in TABLES:
        if spec.name in CAPEX_TABLES and not scoped:
            continue
        if spec.name not in located and spec.sheet in wb.sheetnames:
            problems.append(Problem(spec.sheet, f"the Table '{spec.name}' is missing"))
    return located


@dataclass(frozen=True)
class _Geometry:
    min_col: int
    min_row: int
    max_col: int
    max_row: int
    columns: dict[str, int]  # column name -> sheet column index


def _check_table_frame(
    ws, table, spec: TableSpec, problems: list[Problem]
) -> _Geometry | None:
    """Check the frame of a Table; return its geometry unless its header is unusable.

    Merged or hidden rows and a totals row are reported, and the rows are still
    read, so one pass lists every cell problem of the workbook.
    """
    where = f"{ws.title}!{table.ref}"
    min_col, min_row, max_col, max_row = range_boundaries(table.ref)
    ok = True
    if table.headerRowCount == 0:
        problems.append(Problem(where, f"Table '{spec.name}' has no header row"))
        return None
    if table.totalsRowCount:
        problems.append(
            Problem(where, f"Table '{spec.name}' has a totals row; remove it")
        )

    headers: dict[str, int] = {}
    for col in range(min_col, max_col + 1):
        cell = ws.cell(row=min_row, column=col)
        text = cell.value.strip() if isinstance(cell.value, str) else cell.value
        if not isinstance(text, str) or not text:
            problems.append(
                Problem(
                    f"{ws.title}!{cell.coordinate}", "blank or non-text column header"
                )
            )
            ok = False
            continue
        if text in headers:
            problems.append(
                Problem(f"{ws.title}!{cell.coordinate}", f"duplicate column '{text}'")
            )
            ok = False
            continue
        headers[text] = col
    expected = spec.column_names
    for name in headers:
        if name not in expected:
            problems.append(
                Problem(where, f"unknown column '{name}' in Table '{spec.name}'")
            )
            ok = False
    for name in expected:
        if name not in headers:
            problems.append(
                Problem(where, f"column '{name}' is missing from Table '{spec.name}'")
            )
            ok = False

    for merged in ws.merged_cells.ranges:
        if (
            merged.min_row <= max_row
            and merged.max_row >= min_row
            and merged.min_col <= max_col
            and merged.max_col >= min_col
        ):
            problems.append(
                Problem(
                    f"{ws.title}!{merged.coord}",
                    f"merged cells inside Table '{spec.name}'; unmerge them",
                )
            )
    for row in range(min_row, max_row + 1):
        dim = ws.row_dimensions.get(row)
        if dim is not None and dim.hidden:
            problems.append(
                Problem(
                    f"{ws.title}!{row}:{row}",
                    f"hidden row inside Table '{spec.name}'; unhide it",
                )
            )
    for dim in ws.column_dimensions.values():
        if dim.hidden and dim.min is not None and dim.max is not None:
            if dim.min <= max_col and dim.max >= min_col:
                letters = f"{get_column_letter(dim.min)}:{get_column_letter(dim.max)}"
                problems.append(
                    Problem(
                        f"{ws.title}!{letters}",
                        f"hidden column inside Table '{spec.name}'; unhide it",
                    )
                )
    if not ok:
        return None
    return _Geometry(min_col, min_row, max_col, max_row, headers)


def _check_outside_cells(
    wb, located: dict[str, tuple], problems: list[Problem]
) -> None:
    """Refuse any value on a data sheet that no Table holds (captions excepted).

    Only the cells the sheet stores are visited (``ws._cells``): walking the used
    range would create every cell up to a formatted empty cell far away.
    """
    for sheet in DATA_SHEETS:
        if sheet not in wb.sheetnames:
            continue
        ws = wb[sheet]
        boxes = []
        captions = set()
        for spec in TABLES:
            if spec.sheet != sheet or spec.name not in located:
                continue
            min_col, min_row, max_col, max_row = range_boundaries(
                located[spec.name][1].ref
            )
            boxes.append((min_col, min_row, max_col, max_row))
            if min_row > 1:
                captions.add((min_row - 1, min_col))
        for (r, c), cell in sorted(ws._cells.items()):
            if is_blank(cell.value) or (r, c) in captions:
                continue
            if any(b[0] <= c <= b[2] and b[1] <= r <= b[3] for b in boxes):
                continue
            problems.append(
                Problem(
                    f"{sheet}!{cell.coordinate}",
                    "a value outside every Table is never read; move it into the Table "
                    "(or delete it)",
                )
            )


# ---------------------------------------------------------------------------
# Rows
# ---------------------------------------------------------------------------

_KEYS_BY_NORM: dict[tuple[str, str], KeySpec] = {
    (k.sheet, norm(k.key)): k for k in KEYS
}


def _read_long(
    ws,
    spec: TableSpec,
    geo: _Geometry,
    content: WorkbookContent,
    problems: list[Problem],
    epoch: dt.datetime,
) -> None:
    seen: dict[str, str] = {}
    for row in range(geo.min_row + 1, geo.max_row + 1):
        cells = {
            name: ws.cell(row=row, column=geo.columns[name]) for name in LONG_COLUMNS
        }
        if all(is_blank(c.value) for c in cells.values()):
            continue
        key_ref = f"{ws.title}!{cells['key'].coordinate}"
        key = _convert(cells["key"], "text", key_ref, "key", problems, epoch)
        if key is INVALID:
            continue
        if key is None:
            problems.append(Problem(key_ref, "a row with values but no key"))
            continue
        key_spec = _KEYS_BY_NORM.get((spec.sheet, norm(key)))
        if key_spec is None:
            problems.append(
                Problem(key_ref, f"unknown key '{key}' on the sheet '{spec.sheet}'")
            )
            continue
        if key_spec.row_id in seen:
            problems.append(
                Problem(
                    key_ref, f"duplicate key '{key}' (first at {seen[key_spec.row_id]})"
                )
            )
            continue
        seen[key_spec.row_id] = key_ref

        value_kind: Kind = "text" if key_spec.kind == "run_name" else key_spec.kind
        kinds: dict[str, Kind] = {
            "key": "text",
            "value": value_kind,
            "unit": "text",
            "category": "text",
            "required": "flag",
            "min": "number",  # a text key's min / max must stay blank (check_rows)
            "max": "number",
            "source": "text",
            "source_year": "integer",
            "note": "text",
        }
        converted: dict[str, CellValue] = {}
        for name, cell in cells.items():
            ref = f"{ws.title}!{cell.coordinate}"
            what = f"{key_spec.key}.{name}"
            value = (
                key
                if name == "key"
                else _convert(cell, kinds[name], ref, what, problems, epoch)
            )
            converted[name] = CellValue(value, ref)
        content.long[key_spec.row_id] = LongRow(key_spec, converted)


def _read_wide(
    ws,
    spec: TableSpec,
    geo: _Geometry,
    problems: list[Problem],
    epoch: dt.datetime,
) -> list[WideRow]:
    rows: list[WideRow] = []
    seen: dict[tuple, str] = {}
    for row in range(geo.min_row + 1, geo.max_row + 1):
        cells = {
            c.name: ws.cell(row=row, column=geo.columns[c.name]) for c in spec.columns
        }
        if all(is_blank(c.value) for c in cells.values()):
            continue
        converted: dict[str, CellValue] = {}
        for col in spec.columns:
            cell = cells[col.name]
            ref = f"{ws.title}!{cell.coordinate}"
            converted[col.name] = CellValue(
                _convert(cell, col.kind, ref, col.name, problems, epoch), ref
            )
        key_values = [converted[k].value for k in spec.key_columns]
        if any(v is INVALID for v in key_values):
            continue
        if any(v is None for v in key_values):
            first = converted[spec.key_columns[0]].ref
            problems.append(
                Problem(first, f"a row without its key ({', '.join(spec.key_columns)})")
            )
            continue
        identity = tuple(norm(str(v)) for v in key_values)
        first_ref = converted[spec.key_columns[0]].ref
        if identity in seen:
            label = " / ".join(str(v) for v in key_values)
            problems.append(
                Problem(
                    first_ref, f"duplicate row '{label}' (first at {seen[identity]})"
                )
            )
            continue
        seen[identity] = first_ref
        rows.append(WideRow(spec, converted, row))
    return rows


# ---------------------------------------------------------------------------
# Cells
# ---------------------------------------------------------------------------


def _formula_text(value: object) -> str:
    """The formula as typed: an array formula keeps it in .text; a data table has none."""
    text = getattr(value, "text", None)
    if isinstance(text, str):
        return text
    if type(value).__name__ == "DataTableFormula":
        return "a data-table formula"
    return str(value)


def _number_format_id(cell) -> int | None:
    """The raw number-format id of a cell (openpyxl keeps it on the style array)."""
    style = getattr(cell, "_style", None)
    return getattr(style, "numFmtId", None)


def _scales(number_format: str) -> str | None:
    """Why a number format shows a number other than the one stored, if it does.

    Percent multiplies by 100, and a literal percent sign (quoted or escaped)
    makes the stored fraction look like a percentage; commas after the last digit
    placeholder divide by 1000 each (Excel's thousands and millions formats). For
    the commas only the section that shows positive numbers is read.
    """
    if "%" in (number_format or ""):
        return "percent-formatted cell"
    section = _FORMAT_LITERALS.sub("", (number_format or "").split(";")[0])
    placeholders = [i for i, ch in enumerate(section) if ch in "0#?"]
    if placeholders and "," in section[placeholders[-1] + 1 :]:
        return "a number format that divides the shown number by 1000 or more"
    return None


def _convert(
    cell,
    kind: Kind,
    ref: str,
    what: str,
    problems: list[Problem],
    epoch: dt.datetime = WINDOWS_EPOCH,
) -> object:
    """Convert one cell to the kind the catalogue declares, or refuse it."""
    value = cell.value
    if cell.data_type == "f":
        problems.append(
            Problem(
                ref,
                f"{what}: formula {_formula_text(value)!r}; type the value itself (C0 never "
                "evaluates formulas)",
            )
        )
        return INVALID
    if cell.data_type == "e":
        problems.append(Problem(ref, f"{what}: Excel error value {value!r}"))
        return INVALID
    if is_blank(value):
        return None
    east_asian_date = _number_format_id(cell) in EAST_ASIAN_DATE_FORMAT_IDS
    is_number = isinstance(value, (int, float)) and not isinstance(value, bool)
    if is_number and not east_asian_date:
        why = _scales(cell.number_format)
        if why:
            problems.append(
                Problem(
                    ref,
                    f"{what}: {why} (format {cell.number_format!r}); Excel shows a "
                    "different number from the one stored. Write the plain number in "
                    "its unit, for example 0.10 for 10 %, in a General cell",
                )
            )
            return INVALID

    if kind in ("number", "integer"):
        if isinstance(value, bool):
            problems.append(Problem(ref, f"{what}: TRUE/FALSE where a number belongs"))
            return INVALID
        if isinstance(value, (dt.datetime, dt.date, dt.time)) or (
            is_number and east_asian_date
        ):
            problems.append(
                Problem(
                    ref,
                    f"{what}: a date where a number belongs; format the cell as General",
                )
            )
            return INVALID
        if isinstance(value, str):
            text = value.strip()
            if _NUMBER_TEXT.match(text.replace(" ", "")):
                problems.append(
                    Problem(
                        ref,
                        f"{what}: number stored as text ({value!r}); convert it to a "
                        "number",
                    )
                )
            else:
                problems.append(
                    Problem(
                        ref,
                        f"{what}: text {value!r} where a number belongs (a unit typed "
                        "into the value cell?); type the number alone and keep the unit "
                        "in its unit cell or column",
                    )
                )
            return INVALID
        if is_number:
            if not math.isfinite(value):
                problems.append(
                    Problem(ref, f"{what}: {value!r} is not a finite number")
                )
                return INVALID
            if kind == "integer":
                if isinstance(value, float) and not value.is_integer():
                    problems.append(
                        Problem(ref, f"{what}: {value!r} is not a whole number")
                    )
                    return INVALID
                return int(value)
            return float(value)
        problems.append(Problem(ref, f"{what}: unreadable cell value {value!r}"))
        return INVALID

    if kind == "flag":
        if isinstance(value, bool):
            return value
        if isinstance(value, str) and value.strip().upper() in ("TRUE", "FALSE"):
            return value.strip().upper() == "TRUE"
        problems.append(
            Problem(ref, f"{what}: TRUE or FALSE expected, found {value!r}")
        )
        return INVALID

    if kind == "date":
        return _convert_date(value, east_asian_date, ref, what, problems, epoch)

    # text and run_name
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, bool):
        problems.append(Problem(ref, f"{what}: TRUE/FALSE where text belongs"))
        return INVALID
    problems.append(
        Problem(
            ref,
            f"{what}: {value!r} is not text; format the cell as Text (or type it with "
            "a leading apostrophe)",
        )
    )
    return INVALID


def _convert_date(
    value: object,
    east_asian_date: bool,
    ref: str,
    what: str,
    problems: list[Problem],
    epoch: dt.datetime,
) -> object:
    """A date or a period: YYYY, YYYY-MM or YYYY-MM-DD (text) or an Excel date."""
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if east_asian_date:
            value = from_excel(value, epoch)
        elif isinstance(value, int) and 1000 <= value <= 9999:
            return str(value)  # a year typed into a General cell
        else:
            problems.append(
                Problem(
                    ref,
                    f"{what}: {value!r} is not a date; type YYYY, YYYY-MM or "
                    "YYYY-MM-DD in a Text cell",
                )
            )
            return INVALID
    if isinstance(value, dt.datetime):
        return value.date().isoformat()
    if isinstance(value, dt.date):
        return value.isoformat()
    if isinstance(value, str):
        text = value.strip()
        if DATE_TEXT_PATTERN.match(text) and _valid_period(text):
            return text
        problems.append(
            Problem(
                ref,
                f"{what}: {value!r} is not a date (YYYY, YYYY-MM or YYYY-MM-DD)",
            )
        )
        return INVALID
    problems.append(Problem(ref, f"{what}: {value!r} is not a date"))
    return INVALID


def _valid_period(text: str) -> bool:
    parts = text.split("-")
    if len(parts) == 2:
        return 1 <= int(parts[1]) <= 12
    if len(parts) == 3:
        try:
            dt.date.fromisoformat(text)
        except ValueError:
            return False
    return True
