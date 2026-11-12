"""C0 refuses every cell that could be read wrongly (MANIFEST_SCHEMAS.md section 10).

The plan's fixture workbook (section 7.3) holds a formula cell, a
percent-formatted cell, a unit typed into the value cell of a numeric key, a
number stored as text, a merged and a hidden row inside a Table, a duplicate
key differing only in case or whitespace and a blank required row; each must
be refused or routed.
"""

from __future__ import annotations

import datetime as dt

import pytest

from sketch2sim.optim.settings import SettingsError, load_settings

from .conftest import WorkbookEditor


def refused(path) -> list[str]:
    with pytest.raises(SettingsError) as info:
        load_settings(path)
    return [str(p) for p in info.value.problems]


def test_the_plans_fixture_workbook_is_refused_or_routed(cs4_workbook):
    with WorkbookEditor(cs4_workbook) as wb:
        formula = wb.set("economics", "interest_rate", "=0.05*2")
        percent = wb.set("economics", "grassroots_factor", 0.5, number_format="0%")
        unit_typed = wb.set("economics", "salvage_MUSD", "0 MUSD")
        as_text = wb.set("optimizer", "solve_budget", "400")
        ws, _ = wb.table("tbl_sizing")
        note_a = wb.long_cell("sizing", "tray_spacing_m", "note")
        note_b = wb.long_cell("sizing", "column_top_allowance_m", "note")
        ws.merge_cells(f"{note_a.coordinate}:{note_b.coordinate}")
        hidden = wb.long_cell("optimizer", "seed", "key")
        wb.table("tbl_optimizer")[0].row_dimensions[hidden.row].hidden = True
        duplicate_row = wb.add_row(
            "tbl_run",
            {
                "key": "  Operating_Hours ",
                "value": 8000,
                "unit": "h/y",
                "required": True,
            },
        )
        wb.set("run", "purity_min", None)  # blank required row: routed, not refused

    problems = refused(cs4_workbook)
    text = "\n".join(problems)
    assert f"economics!{formula.coordinate}" in text and "formula" in text
    assert f"economics!{percent.coordinate}" in text and "percent-formatted" in text
    assert f"economics!{unit_typed.coordinate}" in text and "a unit typed" in text
    assert f"optimizer!{as_text.coordinate}" in text and "number stored as text" in text
    assert "merged cells inside Table 'tbl_sizing'" in text
    assert f"optimizer!{hidden.row}:{hidden.row}" in text and "hidden row" in text
    assert f"run!A{duplicate_row}" in text and "duplicate key" in text
    assert "purity_min" not in text
    assert len(problems) == 7


def test_a_blank_required_row_alone_is_routed_to_c11(cs4_workbook):
    with WorkbookEditor(cs4_workbook) as wb:
        wb.set("run", "purity_min", None)
    loaded = load_settings(cs4_workbook)
    assert loaded.blank_required == ["run.purity_min"]
    assert loaded.data["run"]["purity_min"]["provenance"] == "missing"


def _single(edit):
    """Apply one edit to the accepted cs4 workbook."""

    def run(path):
        with WorkbookEditor(path) as wb:
            return edit(wb)

    return run


SINGLE_DEFECTS = {
    "formula": (
        lambda wb: wb.set("optimizer", "seed", "=1+1"),
        "formula '=1+1'",
    ),
    "percent format on a right value": (
        lambda wb: wb.set("economics", "interest_rate", 0.10, number_format="0.0%"),
        "percent-formatted",
    ),
    "unit in value cell": (
        lambda wb: wb.set("run", "operating_hours", "8000 h/y"),
        "a unit typed into the value cell",
    ),
    "number stored as text": (
        lambda wb: wb.set("sizing", "flooding_fraction", " 0.80"),
        "number stored as text",
    ),
    "decimal comma as text": (
        lambda wb: wb.set("sizing", "flooding_fraction", "0,80"),
        "number stored as text",
    ),
    "date in a numeric cell": (
        lambda wb: wb.set("economics", "cost_year", dt.datetime(2024, 1, 1)),
        "a date where a number belongs",
    ),
    "TRUE in a numeric cell": (
        lambda wb: wb.set("optimizer", "seed", True),
        "TRUE/FALSE where a number belongs",
    ),
    "fraction in an integer key": (
        lambda wb: wb.set("optimizer", "solve_budget", 400.5),
        "not a whole number",
    ),
    "number in a text cell": (
        lambda wb: wb.set("run", "run_name", 2024),
        "is not text",
    ),
    "unknown key": (
        lambda wb: wb.add_row(
            "tbl_optimizer", {"key": "tr_collapses", "value": 2, "required": True}
        ),
        "unknown key 'tr_collapses'",
    ),
    "missing key row": (
        lambda wb: wb.clear_row("tbl_optimizer", {"key": "eval_timeout_s"}),
        "the row 'eval_timeout_s' is missing",
    ),
    "row without key": (
        lambda wb: setattr(wb.long_cell("optimizer", "seed", "key"), "value", None),
        "a row with values but no key",
    ),
    "value outside a Table": (
        lambda wb: setattr(wb.table("tbl_optimizer")[0]["M40"], "value", 123),
        "a value outside every Table is never read",
    ),
    "hidden column": (
        lambda wb: setattr(
            wb.table("tbl_run")[0].column_dimensions["J"], "hidden", True
        ),
        "hidden column inside Table 'tbl_run'",
    ),
    "required flag edited": (
        lambda wb: wb.set("run", "purity_min", False, column="required"),
        "the required flag is fixed",
    ),
    "min above max": (
        lambda wb: (
            wb.set("optimizer", "solve_budget", 500, column="min"),
            wb.set("optimizer", "solve_budget", 100, column="max"),
        ),
        "min 500.0 exceeds max 100.0",
    ),
    "min on a text key": (
        lambda wb: wb.set("run", "region", 1, column="min"),
        "a text key takes no min / max",
    ),
    "missing source": (
        lambda wb: wb.set("economics", "cepci_target", None, column="source"),
        "every row carries a source",
    ),
    "duplicate utility row": (
        lambda wb: wb.add_row(
            "tbl_utilities",
            {
                **{k: v for k, v in wb.wide_rows("tbl_utilities")[0].items()},
                "utility": "lp steam",
            },
        ),
        "duplicate row",
    ),
}


@pytest.mark.parametrize("name", sorted(SINGLE_DEFECTS))
def test_single_defects_are_refused(cs4_workbook, name):
    edit, expected = SINGLE_DEFECTS[name]
    _single(edit)(cs4_workbook)
    problems = refused(cs4_workbook)
    assert any(expected in p for p in problems), problems


def test_totals_row_is_refused(cs4_workbook):
    with WorkbookEditor(cs4_workbook) as wb:
        _, table = wb.table("tbl_prices")
        table.totalsRowCount = 1
    assert any("totals row" in p for p in refused(cs4_workbook))


def test_unknown_and_missing_sheets_are_refused(cs4_workbook):
    with WorkbookEditor(cs4_workbook) as wb:
        wb.wb.create_sheet("scratch")
        wb.wb.remove(wb.wb["readme"])
    problems = refused(cs4_workbook)
    assert any("scratch: unknown sheet" in p for p in problems)
    assert any("readme: the sheet is missing" in p for p in problems)


def test_a_file_that_is_not_a_workbook_is_refused(tmp_path):
    path = tmp_path / "optim_settings.xlsx"
    path.write_text("not a workbook")
    assert any("cannot be opened" in p for p in refused(path))


def test_every_problem_is_listed_in_one_pass(cs4_workbook):
    with WorkbookEditor(cs4_workbook) as wb:
        wb.set("optimizer", "seed", "=1")
        wb.set("optimizer", "hv_window", "30")
        wb.set("sizing", "dT_min_C", "10 K")
    assert len(refused(cs4_workbook)) == 3
