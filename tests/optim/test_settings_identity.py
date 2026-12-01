"""Hashing, canonical order, the search identity and the change report of C0.

What this file pins (numbers of the C0 review findings in brackets):

* the search identity leaves out exactly the keys MANIFEST_SCHEMAS.md section 12
  lists, the identity payload M2 hashes agrees with that classification, and an
  entry of ``blank_rows_filled_by_C11`` counts as the row it names (22, 29);
* the settings hash leaves out exactly ``workbook``, ``workbook_sha256``,
  ``read_at`` and ``sha256``, so an Excel re-save that changes the workbook's
  bytes keeps it (26, 37);
* neither the row order of a Table nor the order of C1.1's fills reaches the
  hash, the identity or the change report, and a correlation's free-text note
  stays out of the hash (2, 8, 13, 21);
* the change report through ``run_c0``: first, unchanged, excluded keys only, a
  new search, and settings that return to an earlier state re-enter its search,
  as ``run_manifest.json`` records it (1, 45);
* the report's baseline is the last state the manifest froze, checked against
  its hash, never ``settings_resolved.json`` (24).
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import openpyxl
import pytest
from openpyxl.utils import range_boundaries

from sketch2sim.optim.settings import (
    SEARCH_IDENTITY_EXCLUDED,
    Fill,
    apply_fills,
    compare_settings,
    in_search_identity,
    load_settings,
    run_c0,
    settings_identity_payload,
    settings_identity_sha256,
    settings_sha256,
)

from .conftest import FIXED_NOW, WorkbookEditor

# MANIFEST_SCHEMAS.md section 12 (A11b), copied literally: the keys the search
# identity leaves out, then the four keys the settings hash already leaves out.
SECTION_12_LEFT_OUT = (
    "run.run_name",
    "run.notes",
    "run.answers_file",
    "run.weights",
    "economics.n_payback",
    "economics.payback_charge",
    "economics.sensitivity",
    "economics.reference_carbon_prices",
    "optimizer.solve_budget",
    "optimizer.stopping.hv_plateau_pct",
    "optimizer.stopping.hv_window",
    "workbook",
    "workbook_sha256",
    "read_at",
    "sha256",
)
HASH_LEFT_OUT = {"workbook", "workbook_sha256", "read_at", "sha256"}
FILLED = "blank_rows_filled_by_C11"
IMPELLER = {"equipment_class": "Agitators, blenders, & mixers: Impeller mixer"}

# Two prices dated outside the cost year 2024: two entries in basis_flags.
DATED_PRICES = (
    {
        "material": "toluene",
        "role": "raw_material",
        "value": 950,
        "unit": "USD/t",
        "basis": "spot",
        "source_year": 2026,
        "region": "US",
        "source": "illustrative price for the test",
    },
    {
        "material": "hydrogen",
        "role": "raw_material",
        "value": 2000,
        "unit": "USD/t",
        "basis": "contract",
        "source_year": 2025,
        "region": "US",
        "source": "illustrative price for the test",
    },
)
SORTABLE_TABLES = (
    "tbl_correlations",
    "tbl_annualization_sensitivity",
    "tbl_reference_carbon_prices",
    "tbl_prices",
    "tbl_utilities",
    "tbl_emissions",
    "tbl_heating_values",
    "tbl_u_by_service",
)

N_PAYBACK_FILL = Fill(
    target="economics.n_payback",
    value=3,
    unit="y",
    provenance="kb:payback_rule",
    source="a textbook rule of thumb",
    source_year=2018,
)
WEIGHT_FILL = Fill(
    target="run.weight_co2e",
    value=1,
    unit="-",
    provenance="kb:equal_weights",
    source="equal weights unless the user sets them",
    source_year=2018,
)
PURITY_FILL = Fill(
    target="run.purity_min",
    value=0.999,
    unit="mol fraction",
    provenance="lit:<standard grade of benzene>",
    source="illustrative fill for the test",
    source_year=2024,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def leaves(obj, prefix: str = "") -> dict:
    """Every leaf by path; list items tagged by their key column or their text."""
    out: dict = {}
    if isinstance(obj, dict):
        for key, value in obj.items():
            out.update(leaves(value, f"{prefix}.{key}" if prefix else str(key)))
    elif isinstance(obj, list):
        for index, item in enumerate(obj):
            if isinstance(item, dict):
                tag = item.get("label", item.get("equipment_class", index))
            else:
                tag = item if isinstance(item, str) else index
            out.update(leaves(item, f"{prefix}[{tag}]"))
    else:
        out[prefix] = obj
    return out


def under(path: str, key: str) -> bool:
    return path == key or path.startswith((f"{key}.", f"{key}["))


def c0(image, workbook, runs_root, run_id: str, **kwargs):
    return run_c0(
        image, workbook, runs_root, now=FIXED_NOW, echo=None, run_id=run_id, **kwargs
    )


def last_invocation(runs_root: Path) -> dict:
    manifest = runs_root / "cs4_v12" / "run_manifest.json"
    return json.loads(manifest.read_text(encoding="utf-8"))["invocations"][-1]


def load_with_fills(path: Path, fills: tuple[Fill, ...]):
    """Blank each fill's row, load the workbook and apply C1.1's fills."""
    with WorkbookEditor(path) as wb:
        for fill in fills:
            wb.set(*fill.target.split(".", 1), None)
    return apply_fills(load_settings(path, now=FIXED_NOW), fills)


def data_rows(path: Path, table_name: str) -> list[tuple]:
    """The values of a Table's data rows, top to bottom (the file is not saved)."""
    wb = openpyxl.load_workbook(path)
    try:
        ws = next(ws for ws in wb.worksheets if table_name in ws.tables)
        min_col, min_row, max_col, max_row = range_boundaries(ws.tables[table_name].ref)
        return [
            tuple(ws.cell(r, c).value for c in range(min_col, max_col + 1))
            for r in range(min_row + 1, max_row + 1)
        ]
    finally:
        wb.close()


def reverse_rows(path: Path, table_name: str) -> None:
    """Rewrite a Table's data rows bottom to top, formats included (Excel's sort)."""
    with WorkbookEditor(path) as wb:
        ws, table = wb.table(table_name)
        min_col, min_row, max_col, max_row = range_boundaries(table.ref)
        columns = range(min_col, max_col + 1)
        rows = range(min_row + 1, max_row + 1)
        cells = [
            [(ws.cell(r, c).value, ws.cell(r, c).number_format) for c in columns]
            for r in rows
        ]
        for r, row in zip(rows, reversed(cells)):
            for c, (value, number_format) in zip(columns, row):
                ws.cell(r, c).value = value
                ws.cell(r, c).number_format = number_format


def price_fill(row: dict) -> Fill:
    return Fill(
        target=f"prices.{row['material']}",
        value=row["value"],
        unit=row["unit"],
        provenance="lit:<illustrative fill for the test>",
        source=row["source"],
        source_year=row["source_year"],
        role=row["role"],
        basis=row["basis"],
    )


@pytest.fixture
def dated_workbook(cs4_workbook: Path) -> Path:
    """cs4 with two price rows dated outside the cost year."""
    with WorkbookEditor(cs4_workbook) as wb:
        for row in DATED_PRICES:
            for column, value in row.items():
                wb.set_wide("tbl_prices", {"material": row["material"]}, column, value)
    return cs4_workbook


# ---------------------------------------------------------------------------
# The search identity and the settings hash
# ---------------------------------------------------------------------------


def test_the_search_identity_leaves_out_exactly_the_keys_of_section_12(cs4_workbook):
    assert sorted(SEARCH_IDENTITY_EXCLUDED) == sorted(SECTION_12_LEFT_OUT)
    paths = set(leaves(load_settings(cs4_workbook, now=FIXED_NOW).data))
    for key in SECTION_12_LEFT_OUT:  # every listed key has leaves to classify
        assert any(under(p, key) for p in paths), key
    left_out = {p for p in paths if any(under(p, k) for k in SECTION_12_LEFT_OUT)}
    assert {p for p in paths if in_search_identity(p) is False} == left_out
    assert {p for p in paths if in_search_identity(p) is True} == paths - left_out


@pytest.mark.parametrize(
    "fills", [(), (N_PAYBACK_FILL, PURITY_FILL)], ids=["cs4", "cs4-with-fills"]
)
def test_the_identity_payload_holds_exactly_the_leaves_in_the_identity(
    cs4_workbook, fills
):
    data = load_with_fills(cs4_workbook, fills).data
    assert data[FILLED] == sorted(f.target for f in fills)
    in_identity = {p for p in leaves(data) if in_search_identity(p)}
    assert set(leaves(settings_identity_payload(data))) == in_identity


@pytest.mark.parametrize(
    ("row", "in_identity"),
    [
        ("economics.n_payback", False),
        ("run.weight_co2e", False),
        ("optimizer.solve_budget", False),
        ("optimizer.hv_plateau_pct", False),
        ("optimizer.hv_window", False),
        ("run.purity_min", True),
        ("optimizer.eval_timeout_s", True),
        ("prices.toluene", True),
    ],
)
def test_a_filled_rows_entry_counts_as_the_row_it_names(row, in_identity):
    assert in_search_identity(f"{FILLED}[{row}]") is in_identity


def test_the_settings_hash_leaves_out_exactly_four_keys(cs4_workbook):
    data = load_settings(cs4_workbook, now=FIXED_NOW).data
    for key in data:
        same = settings_sha256({**data, key: "edited"}) == settings_sha256(data)
        assert same is (key in HASH_LEFT_OUT), key
    assert settings_sha256(dict(reversed(data.items()))) == settings_sha256(data)


def test_a_resave_that_changes_the_bytes_keeps_the_settings_hash(cs4_workbook):
    first = load_settings(cs4_workbook, now=FIXED_NOW)
    with WorkbookEditor(cs4_workbook) as editor:  # layout and properties only
        column = editor.wb["readme"].column_dimensions["A"]
        column.width = (column.width or 10) + 7
        editor.wb.properties.title = "cs4 settings, re-saved"
    again = load_settings(cs4_workbook, now=FIXED_NOW)
    assert again.workbook_sha256 != first.workbook_sha256  # the bytes did change
    assert settings_sha256(again.data) == settings_sha256(first.data)
    assert settings_identity_sha256(again.data) == settings_identity_sha256(first.data)


# ---------------------------------------------------------------------------
# Canonical order
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("table", SORTABLE_TABLES)
def test_reversing_a_tables_rows_changes_neither_the_hash_nor_the_report(
    dated_workbook, tmp_path, table
):
    before = load_settings(dated_workbook, now=FIXED_NOW).data
    assert before["basis_flags"] == ["prices.hydrogen", "prices.toluene"]
    copy = tmp_path / "sorted" / dated_workbook.name
    copy.parent.mkdir()
    shutil.copyfile(dated_workbook, copy)
    reverse_rows(copy, table)
    rows = data_rows(dated_workbook, table)
    assert data_rows(copy, table) == rows[::-1] != rows

    after = load_settings(copy, now=FIXED_NOW).data
    assert settings_sha256(after) == settings_sha256(before)
    assert settings_identity_sha256(after) == settings_identity_sha256(before)
    assert compare_settings(before, after) == []


def test_a_sorted_workbook_reruns_as_unchanged(dated_workbook, image, runs_root):
    first = c0(image, dated_workbook, runs_root, "r1")
    for table in SORTABLE_TABLES:
        reverse_rows(dated_workbook, table)
    again = c0(image, dated_workbook, runs_root, "r2")
    assert again.data["workbook_sha256"] != first.data["workbook_sha256"]
    assert again.sha256 == first.sha256
    assert again.report.changes == () and again.report.new_search is False
    assert "No settings key changed since the last frozen state" in again.report.text()
    assert len(list((runs_root / "cs4_v12" / "settings").iterdir())) == 1


def test_the_order_of_c11_fills_never_reaches_the_hash(cs4_workbook):
    with WorkbookEditor(cs4_workbook) as wb:
        for row in DATED_PRICES:
            wb.clear_row("tbl_prices", {"material": row["material"]})
    loaded = load_settings(cs4_workbook, now=FIXED_NOW)
    fills = [price_fill(row) for row in DATED_PRICES]
    one = apply_fills(loaded, fills).data
    other = apply_fills(loaded, fills[::-1]).data
    assert one[FILLED] == one["basis_flags"] == ["prices.hydrogen", "prices.toluene"]
    assert settings_sha256(other) == settings_sha256(one)
    assert compare_settings(one, other) == []


def test_a_correlation_note_never_changes_the_hash(cs4_workbook):
    before = load_settings(cs4_workbook, now=FIXED_NOW).data
    with WorkbookEditor(cs4_workbook) as wb:
        wb.set_wide("tbl_correlations", IMPELLER, "note", "re-checked against the book")
    after = load_settings(cs4_workbook, now=FIXED_NOW).data
    assert settings_sha256(after) == settings_sha256(before)
    assert compare_settings(before, after) == []
    assert all("note" not in row for row in after["correlations"])


def test_a_correlation_constant_changes_the_hash_and_the_identity(cs4_workbook):
    before = load_settings(cs4_workbook, now=FIXED_NOW).data
    with WorkbookEditor(cs4_workbook) as wb:
        wb.set_wide("tbl_correlations", IMPELLER, "K1", 3.9)
    after = load_settings(cs4_workbook, now=FIXED_NOW).data
    assert settings_sha256(after) != settings_sha256(before)
    assert settings_identity_sha256(after) != settings_identity_sha256(before)
    (change,) = compare_settings(before, after)
    assert change.path == f"correlations[{IMPELLER['equipment_class']}].K1"
    assert (change.old, change.new, change.in_search_identity) == (3.8511, 3.9, True)


# ---------------------------------------------------------------------------
# The change report through run_c0
# ---------------------------------------------------------------------------


def test_the_change_report_follows_each_rerun(cs4_workbook, image, runs_root):
    first = c0(image, cs4_workbook, runs_root, "r1")
    assert first.report.first and first.report.new_search is None
    assert "First frozen settings of this run folder" in first.report.text()

    unchanged = c0(image, cs4_workbook, runs_root, "r2")
    assert unchanged.sha256 == first.sha256 and unchanged.report.changes == ()
    assert unchanged.report.new_search is False

    with WorkbookEditor(cs4_workbook) as wb:
        wb.set("run", "notes", "feed at 25 C")
        wb.set("run", "weight_co2e", 2)
        wb.set("optimizer", "solve_budget", 600)
    kept = c0(image, cs4_workbook, runs_root, "r3")
    assert {c.path: c.in_search_identity for c in kept.report.changes} == {
        "optimizer.solve_budget": False,
        "run.notes": False,
        "run.weights.co2e_kg_t": False,
    }
    assert kept.report.new_search is False
    assert "the settings alone do not start a new search" in kept.report.text()
    record = last_invocation(runs_root)
    assert sorted(record["settings_changed"]) == [
        "optimizer.solve_budget",
        "run.notes",
        "run.weights.co2e_kg_t",
    ]
    assert record["new_search_from_settings"] is False

    with WorkbookEditor(cs4_workbook) as wb:
        wb.set("optimizer", "eval_timeout_s", 30)
    new = c0(image, cs4_workbook, runs_root, "r4")
    assert [(c.path, c.in_search_identity) for c in new.report.changes] == [
        ("optimizer.eval_timeout_s", True)
    ]
    assert new.report.new_search is True and new.report.returns_to is None
    assert "a new search starts" in new.report.text()
    assert last_invocation(runs_root)["new_search_from_settings"] is True

    with WorkbookEditor(cs4_workbook) as wb:
        wb.set("optimizer", "eval_timeout_s", 60)
    back = c0(image, cs4_workbook, runs_root, "r5")
    # back to the state r3 froze: the latest earlier state with this identity part
    assert back.sha256 == kept.sha256
    assert back.report.returns_to == (kept.sha256, "r3")
    assert back.report.new_search is False
    assert "its search is re-entered" in back.report.text()
    record = last_invocation(runs_root)
    assert record["settings_return_to"] == kept.sha256
    assert record["new_search_from_settings"] is False


@pytest.mark.parametrize(
    "notes", [None, "feed at 25 C"], ids=["same-sha256", "same-identity-part-only"]
)
def test_settings_that_return_to_the_first_state_reenter_its_search(
    cs4_workbook, image, runs_root, notes
):
    first = c0(image, cs4_workbook, runs_root, "r1")
    with WorkbookEditor(cs4_workbook) as wb:
        wb.set("optimizer", "eval_timeout_s", 30)
    assert c0(image, cs4_workbook, runs_root, "r2").report.new_search is True
    with WorkbookEditor(cs4_workbook) as wb:
        wb.set("optimizer", "eval_timeout_s", 60)
        wb.set("run", "notes", notes)
    back = c0(image, cs4_workbook, runs_root, "r3")
    assert (back.sha256 == first.sha256) is (notes is None)
    assert back.report.returns_to == (first.sha256, "r1")
    assert back.report.new_search is False
    text = back.report.text()
    assert "its search is re-entered" in text and "a new search starts" not in text
    record = last_invocation(runs_root)
    assert record["settings_return_to"] == first.sha256
    assert record["new_search_from_settings"] is False


def test_a_hand_edited_settings_resolved_is_not_the_baseline(
    cs4_workbook, image, runs_root
):
    first = c0(image, cs4_workbook, runs_root, "r1")
    edited = json.loads(first.path.read_text(encoding="utf-8"))
    edited["optimizer"]["seed"]["value"] = 99
    first.path.write_text(json.dumps(edited), encoding="utf-8")
    again = c0(image, cs4_workbook, runs_root, "r2")
    assert again.report.previous_sha256 == first.sha256
    assert again.report.changes == () and again.report.new_search is False
    assert (
        "No settings key changed since the last frozen state (run_id r1)"
        in again.report.text()
    )


def test_a_deleted_settings_resolved_does_not_make_the_next_run_first(
    cs4_workbook, image, runs_root
):
    first = c0(image, cs4_workbook, runs_root, "r1")
    first.path.unlink()
    again = c0(image, cs4_workbook, runs_root, "r2")
    assert not again.report.first
    assert (again.report.previous_sha256, again.report.previous_run_id) == (
        first.sha256,
        "r1",
    )
    assert again.report.changes == () and again.report.new_search is False
    assert "First frozen settings" not in again.report.text()


def test_a_history_state_that_does_not_match_its_name_is_not_the_baseline(
    cs4_workbook, image, runs_root
):
    first = c0(image, cs4_workbook, runs_root, "r1")
    history = runs_root / "cs4_v12" / "settings" / f"{first.sha256}.json"
    state = json.loads(history.read_text(encoding="utf-8"))
    state["optimizer"]["seed"]["value"] = 5
    history.write_text(json.dumps(state), encoding="utf-8")
    # The workbook now matches the edited state: trusting it would hide the change.
    with WorkbookEditor(cs4_workbook) as wb:
        wb.set("optimizer", "seed", 5)
    again = c0(image, cs4_workbook, runs_root, "r2")
    assert again.report.unreadable_baseline and not again.report.first
    assert again.report.changes == ()
    assert (
        "cannot be read from settings/, so the changed keys cannot be listed"
        in again.report.text()
    )


@pytest.mark.parametrize(
    "fill", [N_PAYBACK_FILL, WEIGHT_FILL], ids=["n_payback", "weight_co2e"]
)
def test_an_excluded_row_typed_after_its_c11_fill_keeps_the_search(
    cs4_workbook, image, runs_root, fill
):
    sheet, key = fill.target.split(".", 1)
    with WorkbookEditor(cs4_workbook) as wb:
        wb.set(sheet, key, None)
    filled = c0(image, cs4_workbook, runs_root, "r1", fills=(fill,))
    assert filled.data[FILLED] == [fill.target]

    with WorkbookEditor(cs4_workbook) as wb:  # the user types the value C1.1 gave
        wb.set(sheet, key, fill.value)
    typed = c0(image, cs4_workbook, runs_root, "r2")
    entry = f"{FILLED}[{fill.target}]"
    (change,) = (c for c in typed.report.changes if c.path == entry)
    assert change.old == fill.target and change.in_search_identity is False
    assert not any(c.in_search_identity for c in typed.report.changes)
    assert typed.report.new_search is False
    assert settings_identity_sha256(typed.data) == settings_identity_sha256(filled.data)
    (line,) = (line for line in typed.report.text().splitlines() if entry in line)
    assert line.endswith("[not in the search identity]")
