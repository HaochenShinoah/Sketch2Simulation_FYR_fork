"""The settings' row order does not matter on rows that are no study's own (review R47,
REVIEW_C at 182f17f; the advising session's word of 2 Dec 2026, about 23:58, item 2).

The frozen ``test_capex_settings.py::test_table_row_order_is_irrelevant`` shows the
property on the cs4 bench workbook, because the general template holds one row or none in
its three scoped CapEx tables. Here the shipped general template gets two made-up rows in
each of ``tbl_capex_items``, ``tbl_capex_pressure`` and ``tbl_capex_sizing``; it is loaded,
each of the three tables has its rows reversed, and it is loaded again: both hashes of the
settings are equal. Every name and number of the made-up rows and of the run inputs is
invented; none is a row, a name or a value of a case.
"""

from __future__ import annotations

import datetime as dt
from contextlib import closing

import openpyxl
from openpyxl.utils import range_boundaries

from sketch2sim.optim import settings
from sketch2sim.optim.settings import TEMPLATE_PATH
from sketch2sim.optim.settings.catalogue import CAPEX_U_UNIT

# The time at which test_capex_settings.py loads the template.
TIME = dt.datetime(2026, 11, 30, 12, 0, tzinfo=dt.timezone.utc)
TABLES = ("tbl_capex_items", "tbl_capex_pressure", "tbl_capex_sizing")
RUN = {
    "run_name": "row_order",
    "production_target": 50_000,
    "product_name": "Product A",
    "purity_min": 0.9,
}
NOTE = "Made-up row of a test."

ITEMS = (
    {
        "scope": "made_up_plant",
        "item": "PUMP-A",
        "equipment_class": "Pumps: Centrifugal",
        "material": "Carbon steel",
        "form": "equation_a4",
        "B1": 1.5,
        "B2": 1.2,
        "F_M": 1.0,
        "F_BM": None,
        "F_BM0": None,
        "pressure_profile": "centrifugal_pump",
        "basis": "made-up choice",
        "source": NOTE,
        "base_source": NOTE,
    },
    {
        "scope": "made_up_plant",
        "item": "DRUM-B",
        "equipment_class": "Pressure vessels: Vertical",
        "material": "Carbon steel",
        "form": "equation_a4",
        "B1": 2.0,
        "B2": 1.5,
        "F_M": 1.0,
        "F_BM": None,
        "F_BM0": None,
        "pressure_profile": "vessel_a2",
        "basis": "made-up choice",
        "source": NOTE,
        "base_source": NOTE,
    },
)
PRESSURE = (
    {
        "pressure_profile": "made_up_profile",
        "side": "governing",
        "branch": "low",
        "lower_barg": None,
        "upper_barg": 20,
        "mode": "unity",
        "C1": 0,
        "C2": 0,
        "C3": 0,
        "source": NOTE,
    },
    {
        "pressure_profile": "made_up_profile",
        "side": "governing",
        "branch": "high",
        "lower_barg": 20,
        "upper_barg": 80,
        "mode": "equation_a3",
        "C1": 0.1,
        "C2": -0.2,
        "C3": 0.05,
        "source": NOTE,
    },
)
SIZING = tuple(
    {
        "scope": "made_up_plant",
        "item_or_service": item,
        "quantity": "overall_heat_transfer_coefficient",
        "value": value,
        "unit": CAPEX_U_UNIT,
        "required_F": None,
        "basis": "worked",
        "source": NOTE,
    }
    for item, value in (("EXCH-C", 250), ("EXCH-D", 400))
)


def _region(book, name):
    for sheet in book.worksheets:
        if name in sheet.tables:
            table = sheet.tables[name]
            return sheet, table, range_boundaries(table.ref)
    raise AssertionError(f"no table {name}")


def _body(sheet, bounds):
    c0, r0, c1, r1 = bounds
    header = [sheet.cell(r0, c).value for c in range(c0, c1 + 1)]
    rows = [
        [sheet.cell(r, c).value for c in range(c0, c1 + 1)]
        for r in range(r0 + 1, r1 + 1)
    ]
    return header, rows


def _write(sheet, table, bounds, rows):
    c0, r0, c1, _ = bounds
    for r, values in enumerate(rows, start=r0 + 1):
        for c, value in zip(range(c0, c1 + 1), values, strict=True):
            sheet.cell(r, c).value = value
    table.ref = (
        f"{sheet.cell(r0, c0).coordinate}:{sheet.cell(r0 + len(rows), c1).coordinate}"
    )
    table.autoFilter.ref = table.ref


def _add_made_up_rows(book):
    for name, made_up in zip(TABLES, (ITEMS, PRESSURE, SIZING), strict=True):
        sheet, table, bounds = _region(book, name)
        header, rows = _body(sheet, bounds)
        rows = [values for values in rows if any(v is not None for v in values)]
        rows += [[row[column] for column in header] for row in made_up]
        _write(sheet, table, bounds, rows)


def _reverse(book):
    for name in TABLES:
        sheet, table, bounds = _region(book, name)
        _, rows = _body(sheet, bounds)
        _write(sheet, table, bounds, rows[::-1])


def _workbook(source, target, change):
    with closing(openpyxl.load_workbook(source)) as book:
        for row in book["run"].iter_rows(min_col=1, max_col=2):
            if row[0].value in RUN:
                row[1].value = RUN[row[0].value]
        change(book)
        book.save(target)
    return target


def _rows_of(path):
    with closing(openpyxl.load_workbook(path)) as book:
        return {name: _body(*_region(book, name)[::2])[1] for name in TABLES}


def test_the_row_order_of_the_scoped_capex_tables_does_not_change_the_settings(
    tmp_path,
):
    made_up = _workbook(TEMPLATE_PATH, tmp_path / "made_up.xlsx", _add_made_up_rows)
    reversed_order = _workbook(made_up, tmp_path / "reversed.xlsx", _reverse)
    before, after = _rows_of(made_up), _rows_of(reversed_order)
    for name in TABLES:
        assert after[name] == before[name][::-1] != before[name], name

    first = settings.load_settings(made_up, now=TIME).data
    second = settings.load_settings(reversed_order, now=TIME).data
    section = first["capex_inputs"]
    assert [len(section[k]) for k in ("items", "pressure_branches", "sizing")] == [
        2,
        12,
        3,
    ]
    assert {row["scope"] for row in section["items"]} == {"made_up_plant"}
    assert settings.settings_sha256(first) == settings.settings_sha256(second)
    assert settings.settings_identity_sha256(
        first
    ) == settings.settings_identity_sha256(second)
