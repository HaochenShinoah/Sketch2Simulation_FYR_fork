"""The cell reader of C0 (``workbook.py``): every cell as Excel stores it.

Pins these findings of the C0 review (numbers of its summary):

* Encodings only Excel writes (20), built by rewriting the saved file's XML: a
  number under a bare East Asian date-format id (no format code in the file)
  is a date, refused where a number belongs and converted on ``fx_date`` in the
  workbook's own date system (12); a shared string that is empty or only spaces
  is a blank cell (16, 46); shared, array and data-table formulas are formulas.
* Number formats (14, 17, 41): a format that shows another number than the one
  stored (percent, trailing scaling commas) is refused on a number, and only
  on a number; a thousands separator alone scales nothing.
* A cell holding only spaces is blank wherever it is (16, 46).
* A hidden or very hidden data sheet is refused; the readme may be hidden (11).
* An Excel error value is refused, in a text cell too (41).
* The Table frame (41): an extra, a renamed and a duplicate column, a Table
  moved to another sheet, an unknown Table.
* ``fx_date`` (18): a year typed as a number reads as that year; a month or a
  day that does not exist is refused; a period typed as text stays a period.
* A formatted empty cell far away neither refuses the workbook nor slows it (19).
* One pass per layer (43): every cell problem first; the row, range, unit and
  relation problems once every cell reads.
"""

from __future__ import annotations

import re
import time
import zipfile
from pathlib import Path
from xml.etree import ElementTree
from xml.sax.saxutils import escape

import openpyxl
import pytest
from openpyxl.styles import Font
from openpyxl.utils import get_column_letter, range_boundaries
from openpyxl.worksheet.table import Table, TableColumn

from sketch2sim.optim.settings import SettingsError, load_settings

from .conftest import WorkbookEditor

# The rules' own message texts (workbook.py).
FORMULA = "type the value itself (C0 never evaluates formulas)"
A_DATE = "a date where a number belongs"
SCALED = "a number format that divides the shown number by 1000 or more"
PERCENT = "percent-formatted cell"
ERROR_VALUE = "Excel error value"
NOT_A_PERIOD = "is not a date (YYYY, YYYY-MM or YYYY-MM-DD)"

CARBON = "tbl_reference_carbon_prices"
# '3-4' typed into a General cell by zh-CN Excel: serial 46085 (2026-03-04 in the
# 1900 date system) under the bare built-in id 58, which openpyxl does not know.
SERIAL = 46085


def refused(path: Path) -> list[str]:
    with pytest.raises(SettingsError) as info:
        load_settings(path)
    return [str(p) for p in info.value.problems]


def has(problems: list[str], where: str, phrase: str) -> bool:
    """Whether a problem about the cell or range ``where`` carries ``phrase``."""
    return any(p.startswith(f"{where}: ") and phrase in p for p in problems)


def stored(path: Path, sheet: str, ref: str):
    """The cell as openpyxl reads it back from the saved file: what C0 sees."""
    wb = openpyxl.load_workbook(path)
    try:
        return wb[sheet][ref]
    finally:
        wb.close()


# ---------------------------------------------------------------------------
# Rewriting the saved .xlsx: the encodings only Excel writes
# ---------------------------------------------------------------------------

_MAIN = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
_DOC_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
_PKG_REL = "http://schemas.openxmlformats.org/package/2006/relationships"


class ExcelXml:
    """Rewrite XML parts of a saved .xlsx in place, as Excel would have saved them.

    openpyxl writes inline strings, plain formulas and custom number formats;
    Excel also writes shared strings, shared / array / data-table formulas and
    bare built-in number-format ids. :meth:`cell` replaces one stored ``<c>``
    element, so the cell must hold a value first (set it with WorkbookEditor).
    """

    def __init__(self, path: Path):
        self.path = Path(path)

    def __enter__(self) -> ExcelXml:
        with zipfile.ZipFile(self.path) as archive:
            self.parts = {name: archive.read(name) for name in archive.namelist()}
        self.strings: list[str] = []
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        if exc_type is not None:
            return
        if self.strings:
            self._add_shared_strings()
        with zipfile.ZipFile(self.path, "w", zipfile.ZIP_DEFLATED) as archive:
            for name, data in self.parts.items():
                archive.writestr(name, data)

    def _text(self, part: str) -> str:
        return self.parts[part].decode("utf-8")

    def _put(self, part: str, text: str) -> None:
        self.parts[part] = text.encode("utf-8")

    def _sheet_part(self, sheet: str) -> str:
        workbook = ElementTree.fromstring(self.parts["xl/workbook.xml"])
        rels = ElementTree.fromstring(self.parts["xl/_rels/workbook.xml.rels"])
        rid = next(
            node.get(f"{{{_DOC_REL}}}id")
            for node in workbook.iter(f"{{{_MAIN}}}sheet")
            if node.get("name") == sheet
        )
        target = next(
            node.get("Target")
            for node in rels.iter(f"{{{_PKG_REL}}}Relationship")
            if node.get("Id") == rid
        )
        return target[1:] if target.startswith("/") else f"xl/{target}"

    def cell(
        self,
        sheet: str,
        ref: str,
        content: str,
        *,
        t: str | None = None,
        num_fmt_id: int | None = None,
    ) -> None:
        """Store ``<c r=ref t=t>content</c>``, keeping its style unless restyled."""
        part = self._sheet_part(sheet)
        xml = self._text(part)
        found = re.findall(rf'<c\s[^>]*?\br="{ref}"[^>]*?(?:/>|>.*?</c>)', xml, re.S)
        assert len(found) == 1, f"{sheet}!{ref} is not stored once in {part}"
        style = re.search(r'\bs="(\d+)"', found[0])
        if num_fmt_id is not None:
            style_id = str(self._add_cell_format(num_fmt_id))
        else:
            style_id = style.group(1) if style else None
        attributes = f'r="{ref}"'
        if style_id is not None:
            attributes += f' s="{style_id}"'
        if t is not None:
            attributes += f' t="{t}"'
        self._put(part, xml.replace(found[0], f"<c {attributes}>{content}</c>"))

    def shared_string(self, text: str) -> int:
        """Add a string to the shared-string table; return its index."""
        self.strings.append(text)
        return len(self.strings) - 1

    def date1904(self) -> None:
        """Switch the workbook to the 1904 date system (old Excel for Mac)."""
        workbook, count = re.subn(
            r"<workbookPr\b", '<workbookPr date1904="1"', self._text("xl/workbook.xml")
        )
        assert count == 1
        self._put("xl/workbook.xml", workbook)

    def _add_cell_format(self, num_fmt_id: int) -> int:
        """Append a cell format with a bare built-in number-format id; return its index."""
        styles = self._text("xl/styles.xml")
        assert f'<numFmt numFmtId="{num_fmt_id}"' not in styles  # bare: no format code
        block = re.search(r"<cellXfs\b[^>]*>(.*?)</cellXfs>", styles, re.S)
        assert block is not None
        index = len(re.findall(r"<xf\b", block.group(1)))
        xf = (
            f'<xf numFmtId="{num_fmt_id}" fontId="0" fillId="0" borderId="0" '
            'xfId="0" applyNumberFormat="1"/>'
        )
        cell_xfs = f'<cellXfs count="{index + 1}">{block.group(1)}{xf}</cellXfs>'
        self._put(
            "xl/styles.xml", styles[: block.start()] + cell_xfs + styles[block.end() :]
        )
        return index

    def _add_shared_strings(self) -> None:
        # openpyxl writes inline strings, so the saved file has no table yet.
        assert "xl/sharedStrings.xml" not in self.parts
        items = "".join(
            f'<si><t xml:space="preserve">{escape(s)}</t></si>' for s in self.strings
        )
        n = len(self.strings)
        self._put(
            "xl/sharedStrings.xml",
            f'<sst xmlns="{_MAIN}" count="{n}" uniqueCount="{n}">{items}</sst>',
        )
        override = (
            '<Override PartName="/xl/sharedStrings.xml" ContentType="application/'
            'vnd.openxmlformats-officedocument.spreadsheetml.sharedStrings+xml"/>'
        )
        types = self._text("[Content_Types].xml")
        self._put(
            "[Content_Types].xml", types.replace("</Types>", override + "</Types>")
        )
        relationship = (
            f'<Relationship Id="rIdSharedStrings" Type="{_DOC_REL}/sharedStrings" '
            'Target="sharedStrings.xml"/>'
        )
        rels = self._text("xl/_rels/workbook.xml.rels")
        self._put(
            "xl/_rels/workbook.xml.rels",
            rels.replace("</Relationships>", relationship + "</Relationships>"),
        )


# ---------------------------------------------------------------------------
# (a) Encodings only Excel writes
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("format_id", [58, 31])
def test_a_number_under_a_bare_east_asian_date_format_is_refused_as_a_date(
    cs4_workbook, format_id
):
    with WorkbookEditor(cs4_workbook) as wb:
        gas = wb.set_wide("tbl_prices", {"material": "natural_gas"}, "value", SERIAL)
    with ExcelXml(cs4_workbook) as xlsx:
        xlsx.cell("prices", gas.coordinate, f"<v>{SERIAL}</v>", num_fmt_id=format_id)
    assert stored(cs4_workbook, "prices", gas.coordinate)._style.numFmtId == format_id
    assert has(refused(cs4_workbook), f"prices!{gas.coordinate}", A_DATE)


def _fx_date_serial(path: Path, format_id: int) -> tuple[str, str]:
    """Store the date serial under a bare format id in the first row's fx_date."""
    with WorkbookEditor(path) as wb:
        label = wb.wide_rows(CARBON)[0]["label"]
        cell = wb.set_wide(CARBON, {"label": label}, "fx_date", SERIAL)
    with ExcelXml(path) as xlsx:
        xlsx.cell(
            "economics", cell.coordinate, f"<v>{SERIAL}</v>", num_fmt_id=format_id
        )
    return label, cell.coordinate


def _fx_date(path: Path, label: str) -> str:
    rows = load_settings(path).data["economics"]["reference_carbon_prices"]
    return next(row["fx_date"] for row in rows if row["label"] == label)


@pytest.mark.parametrize("format_id", [58, 31])
def test_a_bare_east_asian_date_on_fx_date_is_read_as_its_iso_date(
    cs4_workbook, format_id
):
    label, _ = _fx_date_serial(cs4_workbook, format_id)
    assert _fx_date(cs4_workbook, label) == "2026-03-04"


def test_the_fx_date_serial_is_read_in_the_workbooks_1904_date_system(cs4_workbook):
    label, _ = _fx_date_serial(cs4_workbook, 58)
    with ExcelXml(cs4_workbook) as xlsx:
        xlsx.date1904()
    assert _fx_date(cs4_workbook, label) == "2030-03-05"


@pytest.mark.parametrize("text", ["", "   "])
def test_a_shared_string_that_is_empty_or_spaces_is_a_blank_cell(cs4_workbook, text):
    with WorkbookEditor(cs4_workbook) as wb:
        purity = wb.long_cell("run", "purity_min").coordinate  # required number
        tax = wb.set("economics", "tax_rate", 0.25).coordinate  # optional number
    with ExcelXml(cs4_workbook) as xlsx:
        index = xlsx.shared_string(text)
        xlsx.cell("run", purity, f"<v>{index}</v>", t="s")
        xlsx.cell("economics", tax, f"<v>{index}</v>", t="s")
    cell = stored(cs4_workbook, "run", purity)
    assert (cell.value, cell.data_type) == (text, "s")
    loaded = load_settings(cs4_workbook)
    assert loaded.blank_required == ["run.purity_min"]
    assert loaded.data["economics"]["tax_rate"]["value"] is None


def test_a_shared_formula_is_refused_in_every_cell_it_fills(cs4_workbook):
    with WorkbookEditor(cs4_workbook) as wb:
        first = wb.long_cell("optimizer", "eval_timeout_s").coordinate
        second = wb.long_cell("optimizer", "seed").coordinate
    with ExcelXml(cs4_workbook) as xlsx:
        anchor = f'<f t="shared" ref="{first}:{second}" si="0">B3*0+60</f><v>60</v>'
        xlsx.cell("optimizer", first, anchor)
        xlsx.cell("optimizer", second, '<f t="shared" si="0"/><v>60</v>')
    assert stored(cs4_workbook, "optimizer", second).data_type == "f"
    problems = refused(cs4_workbook)
    assert has(problems, f"optimizer!{first}", FORMULA)
    assert has(problems, f"optimizer!{second}", FORMULA)


FORMULA_XML = {
    "array": '<f t="array" ref="{ref}">1+1</f><v>2</v>',
    "data table": '<f t="dataTable" ref="{ref}" dt2D="0" dtr="0" r1="B3"/><v>2</v>',
}


@pytest.mark.parametrize("kind", sorted(FORMULA_XML))
def test_an_array_or_data_table_formula_is_refused(cs4_workbook, kind):
    with WorkbookEditor(cs4_workbook) as wb:
        seed = wb.long_cell("optimizer", "seed").coordinate
    with ExcelXml(cs4_workbook) as xlsx:
        xlsx.cell("optimizer", seed, FORMULA_XML[kind].format(ref=seed))
    assert stored(cs4_workbook, "optimizer", seed).data_type == "f"
    assert has(refused(cs4_workbook), f"optimizer!{seed}", FORMULA)


def test_the_refusal_of_an_array_formula_quotes_its_formula(cs4_workbook):
    with WorkbookEditor(cs4_workbook) as wb:
        seed = wb.long_cell("optimizer", "seed").coordinate
    with ExcelXml(cs4_workbook) as xlsx:
        xlsx.cell("optimizer", seed, FORMULA_XML["array"].format(ref=seed))
    assert has(refused(cs4_workbook), f"optimizer!{seed}", "formula '=1+1'")


# ---------------------------------------------------------------------------
# (b) Number formats
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("key", "value", "number_format", "why"),
    [
        ("salvage_MUSD", 5_000_000, "#,##0.0,,", SCALED),  # shown as 5.0 (MUSD)
        ("salvage_MUSD", 5_000, "0.00,", SCALED),  # shown as 5.00
        ("interest_rate", 0.1, "0.0%_)", PERCENT),
        ("interest_rate", 0.1, '0.0"%"', PERCENT),  # 0.1 shown as 0.1%
    ],
)
def test_a_number_shown_through_a_scaling_format_is_refused(
    cs4_workbook, key, value, number_format, why
):
    with WorkbookEditor(cs4_workbook) as wb:
        cell = wb.set("economics", key, value, number_format=number_format)
    assert has(refused(cs4_workbook), f"economics!{cell.coordinate}", why)


@pytest.mark.parametrize("number_format", ["#,##0", "#,##0.00_);[Red](#,##0.00)"])
def test_a_thousands_separator_alone_is_accepted(cs4_workbook, number_format):
    with WorkbookEditor(cs4_workbook) as wb:
        wb.set("run", "production_target", 100000, number_format=number_format)
    loaded = load_settings(cs4_workbook)
    assert loaded.data["run"]["production_target"]["value"] == 100000.0


@pytest.mark.parametrize(
    "column", ["key", "unit", "category", "required", "source", "note"]
)
def test_a_percent_format_on_a_cell_that_holds_no_number_is_accepted(
    cs4_workbook, column
):
    with WorkbookEditor(cs4_workbook) as wb:
        wb.long_cell("economics", "interest_rate", column).number_format = "0%"
    loaded = load_settings(cs4_workbook)
    assert loaded.data["economics"]["interest_rate"]["value"] == 0.1


# ---------------------------------------------------------------------------
# (c) A cell of only spaces is blank
# ---------------------------------------------------------------------------


def test_a_value_of_spaces_on_a_required_number_row_is_routed_like_a_text_row(
    cs4_workbook,
):
    with WorkbookEditor(cs4_workbook) as wb:
        purity = wb.set("run", "purity_min", "   ").coordinate
        wb.set("run", "product_name", "   ")
    assert stored(cs4_workbook, "run", purity).value == "   "
    loaded = load_settings(cs4_workbook)
    assert sorted(loaded.blank_required) == ["run.product_name", "run.purity_min"]
    assert loaded.data["run"]["purity_min"]["provenance"] == "missing"


def test_a_cell_of_spaces_outside_every_table_is_not_a_value(cs4_workbook):
    with WorkbookEditor(cs4_workbook) as wb:
        wb.wb["run"]["L5"].value = "   "
    assert stored(cs4_workbook, "run", "L5").value == "   "
    assert load_settings(cs4_workbook).run_name == "cs4_v12"


def test_a_grown_table_row_holding_only_spaces_is_skipped(cs4_workbook):
    with WorkbookEditor(cs4_workbook) as wb:
        services = len(wb.wide_rows("tbl_u_by_service"))
        wb.add_row("tbl_u_by_service", {"source": "  "})
    loaded = load_settings(cs4_workbook)
    assert len(loaded.data["sizing"]["u_by_service_W_m2K"]) == services


# ---------------------------------------------------------------------------
# (d) Hidden sheets, (e) Excel error values
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("state", ["hidden", "veryHidden"])
def test_a_hidden_data_sheet_is_refused(cs4_workbook, state):
    with WorkbookEditor(cs4_workbook) as wb:
        wb.wb["optimizer"].sheet_state = state
    assert refused(cs4_workbook) == [
        f"optimizer: the sheet is {state}; unhide it (C0 reads every cell of it)"
    ]


def test_the_readme_sheet_may_be_hidden(cs4_workbook):
    with WorkbookEditor(cs4_workbook) as wb:
        wb.wb["readme"].sheet_state = "hidden"
    assert load_settings(cs4_workbook).run_name == "cs4_v12"


@pytest.mark.parametrize(
    ("column", "error"), [("source", "#N/A"), ("value", "#DIV/0!")]
)
def test_an_excel_error_value_is_refused_in_a_text_or_number_cell(
    cs4_workbook, column, error
):
    with WorkbookEditor(cs4_workbook) as wb:
        cell = wb.set("economics", "cepci_target", error, column=column)
    assert stored(cs4_workbook, "economics", cell.coordinate).data_type == "e"
    assert has(
        refused(cs4_workbook),
        f"economics!{cell.coordinate}",
        f"cepci_target.{column}: {ERROR_VALUE} {error!r}",
    )


# ---------------------------------------------------------------------------
# (f) The Table frame
# ---------------------------------------------------------------------------


def _rename_column(wb: WorkbookEditor, table_name: str, old: str, new: str) -> None:
    """Rename a Table column as Excel does: the header cell and the Table's column."""
    ws, table = wb.table(table_name)
    min_col, min_row, _, _ = range_boundaries(table.ref)
    for offset, column in enumerate(table.tableColumns):
        if column.name == old:
            column.name = new
            ws.cell(min_row, min_col + offset).value = new
            return
    raise KeyError(old)


def test_an_extra_column_grown_into_a_table_is_refused(cs4_workbook):
    with WorkbookEditor(cs4_workbook) as wb:
        ws, table = wb.table("tbl_run")
        min_col, min_row, max_col, max_row = range_boundaries(table.ref)
        ws.cell(min_row, max_col + 1).value = "comment"
        ws.cell(min_row + 5, max_col + 1).value = "use 7000 h/y here"
        last = get_column_letter(max_col + 1)
        table.ref = f"{get_column_letter(min_col)}{min_row}:{last}{max_row}"
        table.autoFilter.ref = table.ref
        table.tableColumns.append(TableColumn(id=max_col + 1, name="comment"))
    assert has(
        refused(cs4_workbook),
        f"run!{table.ref}",
        "unknown column 'comment' in Table 'tbl_run'",
    )


def test_a_renamed_column_header_is_refused_as_a_missing_column(cs4_workbook):
    with WorkbookEditor(cs4_workbook) as wb:
        _rename_column(wb, "tbl_run", "note", "notes")
        ref = wb.table("tbl_run")[1].ref
    assert has(
        refused(cs4_workbook),
        f"run!{ref}",
        "column 'note' is missing from Table 'tbl_run'",
    )


def test_a_duplicate_column_header_is_refused(cs4_workbook):
    with WorkbookEditor(cs4_workbook) as wb:
        _rename_column(wb, "tbl_run", "category", "note ")  # 'note' once stripped
        ws, table = wb.table("tbl_run")
        min_col, min_row, max_col, _ = range_boundaries(table.ref)
        note = next(
            ws.cell(min_row, col).coordinate
            for col in range(min_col, max_col + 1)
            if ws.cell(min_row, col).value == "note"
        )
    assert has(refused(cs4_workbook), f"run!{note}", "duplicate column 'note'")


def test_a_table_moved_to_another_sheet_is_refused(cs4_workbook):
    with WorkbookEditor(cs4_workbook) as wb:
        sizing, table = wb.table("tbl_u_by_service")
        optimizer = wb.wb["optimizer"]  # the optimizer table ends above this table
        min_col, min_row, max_col, max_row = range_boundaries(table.ref)
        for row in range(min_row, max_row + 1):
            for col in range(min_col, max_col + 1):
                optimizer.cell(row, col).value = sizing.cell(row, col).value
                sizing.cell(row, col).value = None
        del sizing.tables[table.name]
        optimizer.add_table(table)
    assert has(
        refused(cs4_workbook),
        f"optimizer!{table.ref}",
        "Table 'tbl_u_by_service' belongs on the sheet 'sizing'",
    )


def test_an_unknown_table_is_refused(cs4_workbook):
    with WorkbookEditor(cs4_workbook) as wb:
        ws = wb.wb["optimizer"]
        for ref, value in {
            "L2": "item",
            "M2": "amount",
            "L3": "spare",
            "M3": 1,
        }.items():
            ws[ref].value = value
        ws.add_table(Table(displayName="Table1", ref="L2:M3"))
    assert has(refused(cs4_workbook), "optimizer!L2:M3", "unknown Table 'Table1'")


def test_a_table_without_its_header_row_is_refused(cs4_workbook):
    with WorkbookEditor(cs4_workbook) as wb:
        ws, table = wb.table("tbl_u_by_service")
        table.headerRowCount = 0
    assert has(
        refused(cs4_workbook),
        f"sizing!{table.ref}",
        "Table 'tbl_u_by_service' has no header row",
    )


def test_a_deleted_table_is_refused_as_missing(cs4_workbook):
    with WorkbookEditor(cs4_workbook) as wb:
        ws, _ = wb.table("tbl_u_by_service")
        del ws.tables["tbl_u_by_service"]
    problems = refused(cs4_workbook)
    assert has(problems, "sizing", "the Table 'tbl_u_by_service' is missing")


# ---------------------------------------------------------------------------
# (g) fx_date
# ---------------------------------------------------------------------------


def _set_fx_date(path: Path, value, number_format: str) -> tuple[str, str]:
    with WorkbookEditor(path) as wb:
        label = wb.wide_rows(CARBON)[0]["label"]
        cell = wb.set_wide(CARBON, {"label": label}, "fx_date", value)
        cell.number_format = number_format
    return label, cell.coordinate


@pytest.mark.parametrize(
    ("typed", "number_format", "read"),
    [
        (2025, "General", "2025"),  # a year retyped in a General cell
        ("2026-10", "@", "2026-10"),  # a month stays a month, not 2026-10-01
        ("2024-02-29", "@", "2024-02-29"),
    ],
)
def test_fx_date_reads_a_year_typed_as_a_number_and_keeps_a_typed_period(
    cs4_workbook, typed, number_format, read
):
    label, _ = _set_fx_date(cs4_workbook, typed, number_format)
    assert _fx_date(cs4_workbook, label) == read


@pytest.mark.parametrize("typed", ["2025-13", "2025-00", "2025-02-30", "2023-02-29"])
def test_fx_date_refuses_a_month_or_a_day_that_does_not_exist(cs4_workbook, typed):
    _, ref = _set_fx_date(cs4_workbook, typed, "@")
    assert has(
        refused(cs4_workbook), f"economics!{ref}", f"fx_date: {typed!r} {NOT_A_PERIOD}"
    )


# ---------------------------------------------------------------------------
# (h) A formatted empty cell far away
# ---------------------------------------------------------------------------


def test_a_formatted_empty_cell_far_away_neither_refuses_nor_slows_the_load(
    cs4_workbook,
):
    with WorkbookEditor(cs4_workbook) as wb:
        wb.wb["prices"]["A1048576"].font = Font(bold=True)
    assert stored(cs4_workbook, "prices", "A1048576").parent.max_row == 1048576
    start = time.perf_counter()
    load_settings(cs4_workbook)
    assert time.perf_counter() - start < 5.0


# ---------------------------------------------------------------------------
# (i) One pass per layer
# ---------------------------------------------------------------------------


def test_cell_problems_come_first_and_relation_problems_once_every_cell_reads(
    cs4_workbook,
):
    relation = "n_dep 12 exceeds n_life 10"
    with WorkbookEditor(cs4_workbook) as wb:
        seed = wb.set("optimizer", "seed", "=1").coordinate
        wb.set("economics", "n_dep", 12)
    first = refused(cs4_workbook)
    assert len(first) == 1 and has(first, f"optimizer!{seed}", FORMULA)

    with WorkbookEditor(cs4_workbook) as wb:
        wb.set("optimizer", "seed", 0)
    second = refused(cs4_workbook)
    assert any(relation in p for p in second)
    assert not any(FORMULA in p for p in second)
