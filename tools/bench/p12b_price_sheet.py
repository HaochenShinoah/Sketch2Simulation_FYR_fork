"""The bench price sheet of part P12b (sprint stream A-S2): the general template plus the
case's rows of a bench workbook, with no value changed.

A bench file (STRUCTURE.md, section 10): the chain never runs it. Brief A-S2 (cost
general), task 4, point 3: the case's rows exactly as they stand in A-S1's bench workbook
``runs\\cs4_inputs\\cs4_search.xlsx`` (read only), on the general template, written into
``runs\\cs4_screening_p12b_inputs\\`` (git-ignored).

    python tools/bench/p12b_price_sheet.py --general GENERAL.xlsx --case CASE.xlsx --out OUT.xlsx

The case's rows: (1) every row of a long sheet (run, economics, sizing, optimizer)
whose value, unit, min or max differs from the general template, copied with all of
these and its source, source year and note (a row whose category or required flag
differs is refused: those belong to the catalogue); (2) every row of a wide table that
the general template lacks, copied whole, except the scoped CapEx rows of a study
(``tbl_capex_items`` and the rows of ``tbl_capex_sizing`` whose scope is not
``generic``), which the screening estimate never reads, so that the evaluation shows
they are not needed. A wide row that both workbooks hold must have equal values in
every column but the texts of ``TEXT_COLUMNS`` (the general template words its texts
without the case); else the tool stops, except where a ruling changed a value of the
general template while the bench keeps its own (``RULED_DIFFERENCES``): then the case's
row is copied whole and the log names the ruling. It prints what it copied and what it
left out.
Exit 0 written; 2 refused.
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

import openpyxl
from openpyxl.utils import get_column_letter, range_boundaries

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from sketch2sim.optim.settings.catalogue import TABLES  # noqa: E402

TEXT_COLUMNS = ("source", "note", "base_source")
"""Columns that cite or explain a value: their text may differ between the two
workbooks (the general template words its texts without the case). Every other column
holds a value that a reader of the workbook takes (``basis`` among them: NCV or HHV,
the price basis, a sizing basis), so it may not differ."""
LONG_VALUE_COLUMNS = ("value", "unit", "min", "max")
"""The columns of a long row that make it the case's own row when they differ."""
LONG_CATALOGUE_COLUMNS = ("category", "required")
"""The columns of a long row that the catalogue fixes: a difference is refused."""
LONG_COPIED_COLUMNS = (*LONG_VALUE_COLUMNS, "source", "source_year", "note")
SCOPED = ("tbl_capex_items", "tbl_capex_sizing")
RULED_DIFFERENCES = {
    ("tbl_utilities", ("HP Steam",), "latent_heat_kJ_kg"): (
        "the general template takes the steam table's value by Haochen's word of "
        "3 Dec 2026, about 00:01 (point 9); the case keeps its own"
    ),
}
"""A value of a shared wide row that a ruling changed in the general template while the
bench workbook keeps its own: when a shared row differs only in such values, the case's
row is copied whole over the general row, and the log names the ruling. Any other
difference of a shared wide row is still refused."""


class Refused(Exception):
    pass


def _frame(wb, name):
    for ws in wb.worksheets:
        if name in ws.tables:
            table = ws.tables[name]
            c0, r0, c1, r1 = range_boundaries(table.ref)
            headers = {ws.cell(r0, c).value: c for c in range(c0, c1 + 1)}
            return ws, table, (c0, r0, c1, r1), headers
    raise Refused(f"no Table {name}")


def _rows(wb, spec):
    ws, _, (_, r0, _, r1), headers = _frame(wb, spec.name)
    out = {}
    for r in range(r0 + 1, r1 + 1):
        values = {h: ws.cell(r, c).value for h, c in headers.items()}
        if all(
            v is None or (isinstance(v, str) and not v.strip()) for v in values.values()
        ):
            continue
        out[tuple(str(values[k]) for k in spec.key_columns)] = (r, values)
    return out


def _append(wb, spec, values):
    """Write a row into the Table's first blank row, else directly below it (the Table grows)."""
    ws, table, (c0, r0, c1, r1), headers = _frame(wb, spec.name)
    target = None
    for r in range(r0 + 1, r1 + 1):
        if all(ws.cell(r, c).value in (None, "") for c in headers.values()):
            target = r
            break
    if target is None:
        target = r1 + 1
        if any(ws.cell(target, c).value not in (None, "") for c in range(c0, c1 + 1)):
            raise Refused(f"{spec.name}: the row below the Table is not blank")
        table.ref = f"{get_column_letter(c0)}{r0}:{get_column_letter(c1)}{target}"
        if table.autoFilter is not None:
            table.autoFilter.ref = table.ref
    for name, col in headers.items():
        ws.cell(target, col).value = values.get(name)


def make(general: Path, case: Path, out: Path) -> list[str]:
    if out.exists():
        raise Refused(f"{out} exists; choose another name")
    out.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(general, out)
    log: list[str] = []
    wb = openpyxl.load_workbook(out)
    src = openpyxl.load_workbook(case)
    try:
        for spec in TABLES:
            mine, theirs = _rows(wb, spec), _rows(src, spec)
            if spec.form == "long":
                ws, _, _, headers = _frame(wb, spec.name)
                for key, (_, values) in theirs.items():
                    if key not in mine:
                        raise Refused(
                            f"{spec.name} {key}: a long row the template lacks"
                        )
                    row, have = mine[key]
                    fixed = sorted(
                        c
                        for c in LONG_CATALOGUE_COLUMNS
                        if values.get(c) != have.get(c)
                    )
                    if fixed:
                        raise Refused(
                            f"{spec.name} {key}: the catalogue columns {fixed} differ"
                        )
                    if any(values.get(c) != have.get(c) for c in LONG_VALUE_COLUMNS):
                        for name in LONG_COPIED_COLUMNS:
                            if name in headers:
                                ws.cell(row, headers[name]).value = values.get(name)
                        log.append(
                            f"copied {spec.name} {key[0]} = {values.get('value')!r}"
                        )
                continue
            for key, (_, values) in theirs.items():
                if key in mine:
                    row, have = mine[key]
                    differ = sorted(
                        c
                        for c in values
                        if c not in TEXT_COLUMNS and values.get(c) != have.get(c)
                    )
                    ruled = [c for c in differ if (spec.name, key, c) in RULED_DIFFERENCES]
                    if differ and ruled == differ:
                        ws, _, _, headers = _frame(wb, spec.name)
                        for name, col in headers.items():
                            ws.cell(row, col).value = values.get(name)
                        why = "; ".join(RULED_DIFFERENCES[(spec.name, key, c)] for c in ruled)
                        log.append(f"copied {spec.name} {key} over the general row ({why})")
                        continue
                    if differ:
                        raise Refused(f"{spec.name} {key}: the values {differ} differ")
                    continue
                if (
                    spec.name in SCOPED
                    and str(values.get("scope", "")).lower() != "generic"
                ):
                    log.append(
                        f"left out {spec.name} {key} (a scoped CapEx row of a study)"
                    )
                    continue
                _append(wb, spec, values)
                log.append(f"copied {spec.name} {key}")
        wb.save(out)
    finally:
        wb.close()
        src.close()
    return log


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--general", type=Path, required=True)
    parser.add_argument("--case", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        for line in make(args.general, args.case, args.out):
            print(line)
    except Refused as error:
        print(f"refused: {error}", file=sys.stderr)
        return 2
    print(f"Wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
