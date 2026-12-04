"""Fixture workbooks for the settings loader C0.

Every fixture starts from a copy of the shipped template, so the tests follow
the template; a test edits its copy through :class:`WorkbookEditor` (openpyxl,
the way a user's Excel edit would land in the file) and hands it to C0.
"""

from __future__ import annotations

import datetime as dt
import shutil
from pathlib import Path

import openpyxl
import pytest
from openpyxl.utils import get_column_letter, range_boundaries

from sketch2sim.optim.settings import TEMPLATE_PATH

# The run inputs a project fills in its copy of the template (cs4, toluene HDA;
# illustrative values of MANIFEST_SCHEMAS.md section 10).
CS4_RUN = {
    "run_name": "cs4_v12",
    "production_target": 100000,
    "product_name": "Benzene",
    "purity_min": 0.995,
}
FIXED_NOW = dt.datetime(2026, 11, 12, 12, 0, 0, tzinfo=dt.timezone.utc)


class WorkbookEditor:
    """Open a workbook, edit cells of its Tables by key, save on exit."""

    def __init__(self, path: Path):
        self.path = Path(path)

    def __enter__(self) -> WorkbookEditor:
        self.wb = openpyxl.load_workbook(self.path)
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        if exc_type is None:
            self.wb.save(self.path)
        self.wb.close()

    # -- locating ------------------------------------------------------------

    def table(self, name: str):
        for ws in self.wb.worksheets:
            if name in ws.tables:
                return ws, ws.tables[name]
        raise KeyError(name)

    def _frame(self, name: str):
        ws, table = self.table(name)
        min_col, min_row, max_col, max_row = range_boundaries(table.ref)
        headers = {ws.cell(min_row, c).value: c for c in range(min_col, max_col + 1)}
        return ws, table, (min_col, min_row, max_col, max_row), headers

    def long_cell(self, sheet: str, key: str, column: str = "value"):
        ws, _, (_, min_row, _, max_row), headers = self._frame(f"tbl_{sheet}")
        for row in range(min_row + 1, max_row + 1):
            if ws.cell(row, headers["key"]).value == key:
                return ws.cell(row, headers[column])
        raise KeyError(f"{sheet}.{key}")

    def wide_cell(self, table: str, match: dict, column: str):
        ws, _, (_, min_row, _, max_row), headers = self._frame(table)
        for row in range(min_row + 1, max_row + 1):
            if all(ws.cell(row, headers[k]).value == v for k, v in match.items()):
                return ws.cell(row, headers[column])
        raise KeyError(f"{table} {match}")

    def wide_rows(self, table: str) -> list[dict]:
        ws, _, (_, min_row, _, max_row), headers = self._frame(table)
        return [
            {name: ws.cell(row, col).value for name, col in headers.items()}
            for row in range(min_row + 1, max_row + 1)
        ]

    # -- editing ---------------------------------------------------------------

    def set(
        self,
        sheet: str,
        key: str,
        value,
        column: str = "value",
        number_format: str | None = None,
    ):
        cell = self.long_cell(sheet, key, column)
        cell.value = value
        if number_format is not None:
            cell.number_format = number_format
        return cell

    def set_wide(self, table: str, match: dict, column: str, value):
        cell = self.wide_cell(table, match, column)
        cell.value = value
        return cell

    def clear_row(self, table_name: str, match: dict) -> int:
        """Blank every cell of one Table row (a row deleted by hand)."""
        ws, _, (_, min_row, _, max_row), headers = self._frame(table_name)
        for row in range(min_row + 1, max_row + 1):
            if all(ws.cell(row, headers[k]).value == v for k, v in match.items()):
                for col in headers.values():
                    ws.cell(row, col).value = None
                return row
        raise KeyError(f"{table_name} {match}")

    def add_row(self, table_name: str, values: dict) -> int:
        """Append a row directly below a Table and grow the Table over it."""
        ws, table, (min_col, min_row, max_col, max_row), headers = self._frame(
            table_name
        )
        new_row = max_row + 1
        for name, value in values.items():
            ws.cell(new_row, headers[name]).value = value
        table.ref = f"{get_column_letter(min_col)}{min_row}:{get_column_letter(max_col)}{new_row}"
        if table.autoFilter is not None:
            table.autoFilter.ref = table.ref
        return new_row


@pytest.fixture
def template_copy(tmp_path: Path) -> Path:
    path = tmp_path / "optim_settings.xlsx"
    shutil.copyfile(TEMPLATE_PATH, path)
    return path


def fill_run(path: Path, **overrides) -> Path:
    values = {**CS4_RUN, **overrides}
    with WorkbookEditor(path) as wb:
        for key, value in values.items():
            wb.set("run", key, value)
    return path


@pytest.fixture
def cs4_workbook(tmp_path: Path) -> Path:
    """The cs4 bench workbook (part P12b: the template before the split, with the rows written
    for cs4) with its run sheet filled for cs4: C0 accepts it as is."""
    path = tmp_path / "optim_settings.xlsx"
    shutil.copyfile(
        Path(__file__).resolve().parents[2]
        / "tools"
        / "bench"
        / "cs4_settings"
        / "optim_settings.xlsx",
        path,
    )
    return fill_run(path)


@pytest.fixture
def image(tmp_path: Path) -> Path:
    path = tmp_path / "cs4_v12.png"
    path.write_bytes(b"\x89PNG\r\n\x1a\nfake sketch of the HDA process")
    return path


@pytest.fixture
def runs_root(tmp_path: Path) -> Path:
    return tmp_path / "runs"
