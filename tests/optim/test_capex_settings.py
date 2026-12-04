"""Test the approved cs4 workbook, historical identity, and C0 change reports."""

from __future__ import annotations

import copy
import datetime as dt
import json
import re
import runpy
import sys
from contextlib import closing
from pathlib import Path
from zipfile import ZipFile

import openpyxl
import pytest
from openpyxl.utils import range_boundaries

from sketch2sim.optim import settings
from sketch2sim.optim.settings import TEMPLATE_PATH
from sketch2sim.optim.settings.__main__ import main as settings_cli

from .a_s2_helpers import BENCH_WORKBOOK  # part P12b: cs4's rows, bench input

TIME = dt.datetime(2026, 11, 30, 12, 0, tzinfo=dt.timezone.utc)
GROUP = ("tbl_capex_items", "tbl_capex_pressure", "tbl_capex_sizing")

# Approved cs4 purchase assignments. Each tuple gives purchase IDs, class,
# construction, form, profile, B1, B2, F_M, installed F_BM and reference F_BM0.
PURCHASES = (
    (("V-101",), "Pressure vessels: Horizontal", "Carbon steel", "equation_a4", "vessel_a2", 1.49, 1.52, 1, None, None),
    (("V-102", "V-103"), "Pressure vessels: Vertical", "Carbon steel", "equation_a4", "vessel_a2", 2.25, 1.82, 1, None, None),
    (("R-101",), "Pressure vessels: Vertical", "316 stainless steel", "equation_a4", "vessel_a2", 2.25, 1.82, 3.10, None, None),
    (("T-101",), "Towers: Tray and packed", "Carbon steel", "equation_a4", "vessel_a2", 2.25, 1.82, 1, None, None),
    (("P-101A/B",), "Pumps: Centrifugal", "Carbon steel", "equation_a4", "centrifugal_pump", 1.89, 1.35, 1.55, None, None),
    (("E-101", "E-102"), "Heat exchangers: Floating head", "316SS shell and tubes", "equation_a4", "floating_head", 1.63, 1.66, 2.70, None, None),
    (("E-103", "E-105"), "Heat exchangers: Multiple pipe", "Carbon steel", "equation_a4", "multiple_pipe", 1.74, 1.55, 1, None, None),
    (("T-101/cond", "T-101/reb"), "Heat exchangers: Floating head", "CS shell and tubes", "equation_a4", "floating_head", 1.63, 1.66, 1, None, None),
    (("C-101A/B",), "Compressors, fans, & blowers: Compressor, centrifugal / axial / reciprocating",
     "Carbon steel", "direct_module", None, None, None, None, 2.75, 2.75),
    (("C-101A/B drive",), "Motors & generators: Explosion-proof", "Electric, explosion-proof", "direct_module", None, None, None, None, 1.5, 1.5),
    (("H-101",), "Boilers, heaters, & furnaces: Nonreactive fired heater", "316SS process tubes", "fired_heater", "fired_heater", None, None, None, 2.80, 2.15),
    (("T-101 trays",), "Trays: Sieve", "316 stainless steel", "sieve_trays", None, None, None, None, 1.85, 1),
)  # fmt: skip

# Table A.1 class followed by size basis, size unit, limits and K1 to K3.
PURCHASE_CURVES = {
    "Boilers, heaters, & furnaces: Nonreactive fired heater": ("duty", "kW", 1000, 100000, 7.3488, -1.1666, 0.2028),
    "Compressors, fans, & blowers: Compressor, centrifugal / axial / reciprocating": ("fluid power", "kW", 450, 3000, 2.2897, 1.3604, -0.1027),
    "Heat exchangers: Floating head": ("area", "m2", 10, 1000, 4.8306, -0.8509, 0.3187),
    "Heat exchangers: Multiple pipe": ("area", "m2", 10, 100, 2.7652, 0.7282, 0.0783),
    "Motors & generators: Explosion-proof": ("shaft power", "kW", 75, 2600, 2.4604, 1.4191, -0.1798),
    "Pressure vessels: Horizontal": ("volume", "m3", 0.1, 628, 3.5565, 0.3776, 0.0905),
    "Pressure vessels: Vertical": ("volume", "m3", 0.3, 520, 3.4974, 0.4485, 0.1074),
    "Pumps: Centrifugal": ("shaft power", "kW", 1, 300, 3.3892, 0.0536, 0.1538),
    "Towers: Tray and packed": ("volume", "m3", 0.3, 520, 3.4974, 0.4485, 0.1074),
    "Trays: Sieve": ("area", "m2", 0.07, 12.3, 2.9949, 0.4465, 0.3961),
}  # fmt: skip


def package_equal(left, right):
    with ZipFile(left) as a, ZipFile(right) as b:
        assert sorted(a.namelist()) == sorted(b.namelist())
        for name in a.namelist():
            x, y = a.read(name), b.read(name)
            if name == "docProps/core.xml":
                pat = rb"(<dcterms:(?:created|modified)[^>]*>)[^<]*"
                x, y = re.sub(pat, rb"\1", x), re.sub(pat, rb"\1", y)
            assert x == y, name


def fill(source, output, mutate=None):
    with closing(openpyxl.load_workbook(source)) as book:
        run = book["run"]
        values = {
            "run_name": "cs4_x41",
            "production_target": 100_000,
            "product_name": "Benzene",
            "purity_min": 0.995,
        }
        for row in run.iter_rows(min_col=1, max_col=2):
            if row[0].value in values:
                row[1].value = values[row[0].value]
        if mutate is not None:
            mutate(book)
        book.save(output)
    return output


def table(book, display_name):
    return next(
        (sheet, sheet.tables[display_name])
        for sheet in book
        if display_name in sheet.tables
    )


def values(sheet, ref):
    c0, r0, c1, r1 = range_boundaries(ref)
    rows = sheet.iter_rows(
        min_row=r0, max_row=r1, min_col=c0, max_col=c1, values_only=True
    )
    headers = next(rows)
    return [dict(zip(headers, row, strict=True)) for row in rows]


def cell(book, table_name, key, column):
    sheet, data = table(book, table_name)
    c0, r0, c1, r1 = range_boundaries(data.ref)
    cols = {sheet.cell(r0, c).value: c for c in range(c0, c1 + 1)}
    row = next(
        i
        for i in range(r0 + 1, r1 + 1)
        if all(sheet.cell(i, cols[k]).value == v for k, v in key.items())
    )
    return sheet.cell(row, cols[column])


@pytest.fixture(scope="module")
def loaded(tmp_path_factory):
    file = fill(TEMPLATE_PATH, tmp_path_factory.mktemp("resolved") / TEMPLATE_PATH.name)
    return settings.load_settings(file, now=TIME)


@pytest.fixture(scope="module")
def bench_loaded(tmp_path_factory):
    file = fill(
        BENCH_WORKBOOK, tmp_path_factory.mktemp("resolved_bench") / TEMPLATE_PATH.name
    )
    return settings.load_settings(file, now=TIME)


@pytest.fixture(scope="module")
def rebuilt_template(tmp_path_factory):
    script = (
        Path(__file__).resolve().parents[2] / "tools/optim/build_settings_template.py"
    )
    target = tmp_path_factory.mktemp("rebuilt") / TEMPLATE_PATH.name
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(sys, "path", sys.path.copy())
        runpy.run_path(str(script))["build"](target)
    return target


def test_canonical_builder_reproduces_shipped_workbook(rebuilt_template):
    package_equal(TEMPLATE_PATH, rebuilt_template)
    with closing(openpyxl.load_workbook(rebuilt_template)) as book:
        assert book.sheetnames == list(settings.catalogue.SHEETS)
        for name in GROUP:
            ws, tbl = table(book, name)
            assert tbl.tableStyleInfo.showRowStripes and ws.freeze_panes == "B3"
            assert (
                tuple(values(ws, tbl.ref)[0])
                == settings.catalogue.TABLES_BY_NAME[name].column_names
            )


@pytest.fixture(scope="module")
def full_study_book(tmp_path_factory):
    builder = (
        Path(__file__).resolve().parents[2] / "tools/optim/build_settings_template.py"
    )
    path = tmp_path_factory.mktemp("full_study") / "optim_settings_full_study.xlsx"
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(sys, "path", sys.path.copy())
        main = runpy.run_path(str(builder))["main"]
        assert main(["--cs4-full-study", "--out", str(path)]) == 0
    return path


def test_full_study_selection_loads_and_freezes_only_approved_rows(
    full_study_book, tmp_path, image, bench_loaded
):
    full = settings.load_settings(full_study_book, now=TIME)
    old = bench_loaded.data["capex_inputs"]
    new = full.data["capex_inputs"]
    assert full.data["run"]["run_name"]["value"] == "cs4_full_study"
    for field, expected in (
        ("production_target", 100_000),
        ("product_name", "Benzene"),
        ("purity_min", 0.995),
        ("operating_hours", 8000),
    ):
        assert full.data["run"][field]["value"] == expected
    assert new["pressure_branches"] == old["pressure_branches"]
    for after, before in zip(new["items"], old["items"], strict=True):
        if after["item"] == "V-101":
            assert "heater-feed drum" in after["basis"]
            assert {**before, "basis": after["basis"]} == after
        else:
            assert after == before

    def keyed(source):
        return {(r["scope"], r["item_or_service"], r["quantity"]): r for r in source}

    before, after = keyed(old["sizing"]), keyed(new["sizing"])
    extra = {
        ("cs4", "V-101", "liquid_holdup_time"): (30, "min", "rule 6"),
        ("cs4", "V-103", "liquid_holdup_time"): (5, "min", "rule 5"),
        ("cs4", "R-101", "reference_shell_diameter"): (2.3, "m", "Table 1.7"),
        ("cs4", "R-101", "overall_to_bed_length_ratio"): (1.42, "-", "Table 1.7"),
    }
    assert after.keys() - before.keys() == extra.keys()
    feed_fill = ("cs4", "V-101", "working_fill_fraction")
    assert all(before[k] == after[k] for k in before if k != feed_fill)
    assert before[feed_fill]["value"] is None
    for key, (value, unit, citation) in {
        **extra,
        feed_fill: (0.5, "fraction", "rule 6"),
    }.items():
        row = after[key]
        assert (row["value"], row["unit"], row["basis"], row["required_F"]) == (
            value,
            unit,
            "project_assumption",
            None,
        )
        assert citation in row["source"]
        assert row["provenance"] == "workbook:capex_inputs.sizing." + ".".join(key)
    assert full.data["sizing"] == bench_loaded.data["sizing"]
    bound = settings.run_c0(
        image, full_study_book, tmp_path / "runs", now=TIME, echo=None
    )
    assert bound.sha256 == settings.settings_sha256(full.data)
    assert settings.settings_identity_sha256(
        full.data
    ) != settings.settings_identity_sha256(bench_loaded.data)
    with closing(openpyxl.load_workbook(full_study_book)) as book:
        assert "liquid_holdup_time" in " ".join(
            str(c.value) for row in book["readme"] for c in row if c.value
        )
        for sheet, table_name in (
            ("sizing", "tbl_capex_sizing"),
            ("correlations", "tbl_capex_items"),
        ):
            assert book[sheet].tables[table_name].tableStyleInfo.showRowStripes
            assert book[sheet].freeze_panes == "B3"


def test_full_study_accepts_interval_endpoints_and_a_documented_missing_time(
    full_study_book, tmp_path
):
    def change(book):
        for item, quantity in (
            ("V-103", "working_fill_fraction"),
            ("R-101", "overall_to_bed_length_ratio"),
        ):
            cell(
                book,
                "tbl_capex_sizing",
                {"item_or_service": item, "quantity": quantity},
                "value",
            ).value = 1
        time = {"item_or_service": "V-101", "quantity": "liquid_holdup_time"}
        for field, value in (
            ("value", None),
            ("basis", "unresolved"),
            ("source", "Test case: no confirmed residence time."),
        ):
            cell(book, "tbl_capex_sizing", time, field).value = value

    data = settings.load_settings(
        fill(full_study_book, tmp_path / "changed.xlsx", change)
    ).data
    rows = {
        (r["item_or_service"], r["quantity"]): r for r in data["capex_inputs"]["sizing"]
    }
    assert rows["V-101", "liquid_holdup_time"]["value"] is None
    assert rows["V-101", "working_fill_fraction"]["value"] == 0.5
    assert rows["V-103", "working_fill_fraction"]["value"] == 1
    assert rows["R-101", "overall_to_bed_length_ratio"]["value"] == 1


def test_full_study_build_is_separate_and_reproducible(full_study_book, tmp_path):
    builder = (
        Path(__file__).resolve().parents[2] / "tools/optim/build_settings_template.py"
    )
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(sys, "path", sys.path.copy())
        module = runpy.run_path(str(builder))
        repeated = tmp_path / "study.xlsx"
        module["build"](repeated, cs4_full_study=True)
        package_equal(full_study_book, repeated)
        module["rewrite_readme"](repeated)
        # The maintenance command preserves both the extended readme and the science.
        assert settings.settings_sha256(
            settings.load_settings(repeated).data
        ) == settings.settings_sha256(settings.load_settings(full_study_book).data)
        with (
            closing(openpyxl.load_workbook(repeated)) as wb,
            closing(openpyxl.load_workbook(full_study_book)) as expected,
        ):
            assert list(wb["readme"].values) == list(expected["readme"].values)
            intro = wb["readme"]["A2"].value
            assert "--cs4-full-study --out" in intro and "settings new" not in intro
            notices = [
                c.value
                for row in wb["readme"]
                for c in row
                if isinstance(c.value, str) and "THIRD_PARTY_NOTICES.md" in c.value
            ]
            assert len(notices) == 1
            assert "sketch2sim/optim/settings/THIRD_PARTY_NOTICES.md" in notices[0]
        default = tmp_path / "default.xlsx"
        module["build"](default)
        package_equal(default, TEMPLATE_PATH)
        patch.setitem(module["build"].__globals__, "TEMPLATE_PATH", default)
        with pytest.raises(ValueError, match="its own output"):
            module["build"](default, cs4_full_study=True)
        with pytest.raises(SystemExit):
            module["main"](["--cs4-full-study"])


@pytest.mark.parametrize(
    ("item", "quantity", "field", "bad"),
    [
        ("V-101", "liquid_holdup_time", "value", 0),
        ("V-103", "liquid_holdup_time", "value", -5),
        ("V-101", "liquid_holdup_time", "unit", "m"),
        ("V-103", "liquid_holdup_time", "required_F", 1),
        ("V-103", "liquid_holdup_time", "basis", "worked"),
        ("V-101", "working_fill_fraction", "value", 1.01),
        ("R-101", "reference_shell_diameter", "value", 0),
        ("R-101", "reference_shell_diameter", "unit", "min"),
        ("R-101", "overall_to_bed_length_ratio", "value", 0.99),
        ("R-101", "overall_to_bed_length_ratio", "unit", "fraction"),
        ("R-101", "overall_to_bed_length_ratio", "required_F", 0.8),
        ("R-101", "overall_to_bed_length_ratio", "basis", "unresolved"),
        ("V-103", "liquid_holdup_time", "item_or_service", "V-102"),
        ("V-103", "liquid_holdup_time", "item_or_service", "V-101"),
    ],
)
def test_full_study_c0_rejects_invalid_sizing(
    full_study_book, tmp_path, image, item, quantity, field, bad
):
    key = {"scope": "cs4", "item_or_service": item, "quantity": quantity}

    def mutate(book):
        cell(book, "tbl_capex_sizing", key, field).value = bad

    source = fill(full_study_book, tmp_path / "changed.xlsx", mutate)
    # Amendment 19, 19.3, D4: these two cases break only an approved sizing basis of the
    # cs4 study, which the bench check of a bench workbook refuses, not C0.
    approval = (item, quantity, field, bad) in (
        ("V-103", "liquid_holdup_time", "basis", "worked"),
        ("V-103", "liquid_holdup_time", "item_or_service", "V-102"),
    )
    with pytest.raises(settings.SettingsError, match=r"sizing!|capex_inputs.sizing"):
        if approval:
            from tools.bench.cs4_settings_rows import check_built_workbook

            check_built_workbook(source)
        else:
            settings.run_c0(image, source, tmp_path / "runs", now=TIME, echo=None)
    assert not (tmp_path / "runs").exists()


def test_scoped_rows_match_each_approved_purchase(bench_loaded):
    items = {row["item"]: row for row in bench_loaded.data["capex_inputs"]["items"]}
    assert set(items) == {name for names, *_ in PURCHASES for name in names}
    fields = (
        "equipment_class",
        "material",
        "form",
        "pressure_profile",
        "B1",
        "B2",
        "F_M",
        "F_BM",
        "F_BM0",
    )
    for names, *expected in PURCHASES:
        for name in names:
            row = items[name]
            assert [row[field] for field in fields] == expected, name
            assert row["scope"] == "cs4" and "Table" in row["source"]
            assert "16" in row["base_source"]
            assert row["provenance"] == f"workbook:capex_inputs.items.cs4.{name}"
    assert "assumption" in items["C-101A/B drive"]["basis"]
    assert (
        "53" in items["H-101"]["base_source"]
        and "60" in items["T-101 trays"]["base_source"]
    )


def test_purchased_curves_for_scoped_classes_have_the_approved_range_and_basis(loaded):
    fields = ("size_basis", "size_unit", "s_min", "s_max", "K1", "K2", "K3")
    by_class = {row["equipment_class"]: row for row in loaded.data["correlations"]}
    assert set(PURCHASE_CURVES) == {row[1] for row in PURCHASES}
    for name, expected in PURCHASE_CURVES.items():
        row = by_class[name]
        assert tuple(row[k] for k in fields) == expected, name
        assert (row["cost_year"], row["cepci"]) == (2001, 397)
        assert "4th ed." in row["source"] and "OpenPyTEA" in row["source"]


def test_pressure_branches_match_the_approved_intervals_and_coefficients(loaded):
    fields = ("lower_barg", "upper_barg", "C1", "C2", "C3")
    expected = {
        ("floating_head", "both_or_tubes", "low"): (None, 5, 0, 0, 0),
        ("floating_head", "shell_and_tubes", "high"): (
            5,
            140,
            0.03881,
            -0.11272,
            0.08183,
        ),
        ("floating_head", "tubes_only", "high"): (5, 140, -0.00164, -0.00627, 0.0123),
        ("multiple_pipe", "governing", "low"): (None, 40, 0, 0, 0),
        ("multiple_pipe", "governing", "middle"): (40, 100, 0.6072, -0.912, 0.3327),
        ("multiple_pipe", "governing", "high"): (100, 300, 13.1467, -12.6574, 3.0705),
        ("centrifugal_pump", "governing", "low"): (None, 10, 0, 0, 0),
        ("centrifugal_pump", "governing", "high"): (10, 100, -0.3935, 0.3957, -0.00226),
        ("fired_heater", "process_tubes", "low"): (None, 10, 0, 0, 0),
        ("fired_heater", "process_tubes", "high"): (10, 200, 0.1347, -0.2368, 0.1021),
    }
    rows = {
        (r["pressure_profile"], r["side"], r["branch"]): r
        for r in loaded.data["capex_inputs"]["pressure_branches"]
    }
    assert set(rows) == set(expected)
    for key, values in expected.items():
        row = rows[key]
        assert tuple(row[k] for k in fields) == values
        assert row["mode"] == ("unity" if values[0] is None else "equation_a3")
        assert "Table A.2" in row["source"]


def test_sizing_scopes_and_worked_vs_assumed(bench_loaded):
    rows = bench_loaded.data["capex_inputs"]["sizing"]
    sizing = {(r["scope"], r["item_or_service"]): r for r in rows}
    assert {(key, r["value"], r["required_F"]) for key, r in sizing.items()} == {
        (("cs4", "E-103"), 285, 1),
        (("cs4", "E-105"), 850, None),
        (("generic", "gas_gas"), 30, None),
        (("cs4", "compressed_gas_gas"), None, None),
        (("cs4", "V-102"), 0.5, None),
        (("cs4", "V-103"), 0.5, None),
        (("cs4", "V-101"), None, None),
    }
    assert sizing["cs4", "V-103"]["basis"] == "project_assumption"
    assert sizing["cs4", "V-102"]["basis"] == "worked"
    assert "0.9" in sizing["cs4", "E-105"]["source"]
    for row in rows:
        assert row["unit"] == (
            "fraction" if row["quantity"] == "working_fill_fraction" else "W/(m²·K)"
        )
        assert (row["basis"] == "unresolved") == (row["value"] is None)


def test_historical_layout_preserves_its_checked_identities(tmp_path, image):
    def historical_layout(book):
        for name in GROUP:
            sheet, region = table(book, name)
            first_col, first_row, last_col, last_row = range_boundaries(region.ref)
            sheet.cell(first_row - 1, first_col).value = None  # Table caption
            for row in sheet.iter_rows(
                min_row=first_row, max_row=last_row, min_col=first_col, max_col=last_col
            ):
                for entry in row:
                    entry.value = None
            del sheet.tables[name]
        # Restore the ten sourced curves' original pre-0.3 citation. Their
        # numerical terms were retained when their fourth-edition basis was confirmed.
        old_source = (
            "Turton et al. 2018, 5th ed., Table A.1, seeded from OpenPyTEA "
            "cost_correlations.csv (MIT, commit f863c50); not yet re-checked against the book"
        )
        for equipment in PURCHASE_CURVES:
            cell(
                book, "tbl_correlations", {"equipment_class": equipment}, "source"
            ).value = old_source

    file = fill(BENCH_WORKBOOK, tmp_path / "legacy.xlsx", historical_layout)
    result = settings.run_c0(image, file, tmp_path / "runs", now=TIME, echo=None)
    assert result.data["loader_version"] == "0.2"
    assert "capex_inputs" not in result.data
    # Both digests were fixed with these run inputs and the original 0.2 reader.
    assert (
        result.sha256
        == "61947b7e76aa486355093a86a75c1888c57b03c234709214138fa51185204bf5"
    )
    assert (
        settings.settings_identity_sha256(result.data)
        == "92a134e7c51150c5fe3a35c53f51fa05354e77516e9cc4e22ab4f8572e8cebbb"
    )
    manifest = json.loads(
        (result.path.parent / "run_manifest.json").read_text(encoding="utf8")
    )
    assert manifest["invocations"][0]["loader_version"] == "0.2"


@pytest.mark.parametrize("missing", GROUP)
def test_missing_one_of_three_tables_fails(tmp_path, missing):
    def remove(book):
        ws, _ = table(book, missing)
        del ws.tables[missing]

    file = fill(TEMPLATE_PATH, tmp_path / "partial.xlsx", remove)
    with pytest.raises(settings.SettingsError, match=missing):
        settings.load_settings(file)


def test_table_row_order_is_irrelevant(tmp_path, bench_loaded):
    def swap(book):
        for name in GROUP:
            ws, tbl = table(book, name)
            c0, r0, c1, r1 = range_boundaries(tbl.ref)
            for c in range(c0, c1 + 1):
                a, b = ws.cell(r0 + 1, c), ws.cell(r1, c)
                a.value, b.value = b.value, a.value

    obj = settings.load_settings(fill(BENCH_WORKBOOK, tmp_path / "reverse.xlsx", swap))
    assert settings.settings_identity_sha256(
        obj.data
    ) == settings.settings_identity_sha256(bench_loaded.data)
    assert settings.settings_sha256(obj.data) == settings.settings_sha256(
        bench_loaded.data
    )


def test_physical_edit_carries_through_search_identity(tmp_path, bench_loaded):
    def factor(book):
        cell(book, "tbl_capex_items", {"item": "H-101"}, "F_BM0").value = 2.20

    changed = settings.load_settings(
        fill(BENCH_WORKBOOK, tmp_path / "changed.xlsx", factor), now=TIME
    )
    assert settings.settings_identity_sha256(
        changed.data
    ) != settings.settings_identity_sha256(bench_loaded.data)
    assert settings.settings_sha256(changed.data) != settings.settings_sha256(
        bench_loaded.data
    )
    assert settings.apply_fills(changed, ()).data == changed.data


@pytest.mark.parametrize(
    ("name", "key", "column", "v", "reason"),
    [
        ("tbl_capex_items", {"item": "H-101"}, "item", "R-101", "duplicate row"),
        (
            "tbl_capex_items",
            {"item": "H-101"},
            "equipment_class",
            "Unknown class",
            "purchased-cost class",
        ),
        (
            "tbl_capex_items",
            {"item": "C-101A/B"},
            "pressure_profile",
            "fired_heater",
            "has no pressure term",
        ),
        (
            "tbl_capex_items",
            {"item": "C-101A/B"},
            "base_source",
            None,
            "cite the base-condition",
        ),
        ("tbl_capex_items", {"item": "R-101"}, "F_BM", 2, "uses B1"),
        (
            "tbl_capex_items",
            {"item": "E-103"},
            "pressure_profile",
            "unbound",
            "no matching tabulated",
        ),
        (
            "tbl_capex_pressure",
            {"pressure_profile": "multiple_pipe", "branch": "middle"},
            "lower_barg",
            30,
            "overlapping",
        ),
        (
            "tbl_capex_pressure",
            {"pressure_profile": "fired_heater", "branch": "high"},
            "C2",
            None,
            "all three",
        ),
        (
            "tbl_capex_pressure",
            {"pressure_profile": "centrifugal_pump", "branch": "low"},
            "C2",
            4,
            "unity branch",
        ),
        (
            "tbl_capex_sizing",
            {"item_or_service": "compressed_gas_gas"},
            "value",
            200,
            "unresolved",
        ),
        (
            "tbl_capex_sizing",
            {"item_or_service": "E-103"},
            "required_F",
            None,
            "conditional coefficient",
        ),
        (
            "tbl_capex_sizing",
            {"item_or_service": "E-105"},
            "unit",
            "fraction",
            "for this quantity",
        ),
        (
            "tbl_capex_sizing",
            {"item_or_service": "V-103"},
            "value",
            1.5,
            "fill is a fraction",
        ),
    ],
)
def test_scoped_row_errors(tmp_path, name, key, column, v, reason):
    def edit(book):
        cell(book, name, key, column).value = v

    with pytest.raises(settings.SettingsError, match=reason):
        settings.load_settings(fill(BENCH_WORKBOOK, tmp_path / "invalid.xlsx", edit))


def test_normal_resolved_validator_rejects_forged_group(bench_loaded):
    for mutation in ("null_group", "wrong_version", "missing_section", "duplicate"):
        data = copy.deepcopy(bench_loaded.data)
        if mutation == "null_group":
            data["capex_inputs"] = None
        elif mutation == "wrong_version":
            data["loader_version"] = "0.2"
        elif mutation == "missing_section":
            del data["capex_inputs"]["pressure_branches"]
        else:
            data["capex_inputs"]["items"].append(dict(data["capex_inputs"]["items"][0]))
        with pytest.raises(settings.SettingsError):
            settings.model.validate_resolved(data, ranges={}, origins={})


def test_physical_shape_cannot_remove_heater_pressure(bench_loaded):
    # Amendment 19, 19.3, D4: the selected cs4 class is an approval of the cs4 study,
    # which the bench check refuses, not C0.
    from tools.bench.cs4_settings_rows import check_cs4_purchases

    data = copy.deepcopy(bench_loaded.data)
    heater = next(i for i in data["capex_inputs"]["items"] if i["item"] == "H-101")
    heater.update(form="direct_module", pressure_profile=None)
    with pytest.raises(
        settings.SettingsError, match="does not match the selected cs4 class"
    ):
        check_cs4_purchases(data)


def test_scope_without_all_three_tables_cannot_keep_new_version(loaded):
    data = copy.deepcopy(loaded.data)
    del data["capex_inputs"]
    with pytest.raises(settings.SettingsError, match="requires the complete"):
        settings.model.validate_resolved(data, ranges={}, origins={})


def test_all_registered_pressure_sides_checked(loaded):
    data = copy.deepcopy(loaded.data)
    branch = next(
        row
        for row in data["capex_inputs"]["pressure_branches"]
        if row["pressure_profile"] == "floating_head"
        and row["side"] == "shell_and_tubes"
    )
    branch["side"] = "governing"
    with pytest.raises(settings.SettingsError, match="side is inconsistent"):
        settings.model.validate_resolved(data, ranges={}, origins={})


def test_unresolved_sizing_row_keeps_visible_reason_and_c0_can_freeze(bench_loaded):
    row = next(
        row
        for row in bench_loaded.data["capex_inputs"]["sizing"]
        if row["item_or_service"] == "V-101"
    )
    assert row["value"] is None and "storage" in row["source"]
    with closing(openpyxl.load_workbook(BENCH_WORKBOOK)) as book:
        text = " ".join(
            str(cell.value)
            for row in book["readme"].iter_rows()
            for cell in row
            if cell.value
        )
        assert "V-101" in text and "compressed_gas_gas" in text
        for name in GROUP:
            ws, tbl = table(book, name)
            c0, r0, c1, r1 = range_boundaries(tbl.ref)
            for row_num in range(r0 + 1, r1 + 1):
                assert ws.row_dimensions[row_num].height >= 19
                for col_num in range(c0, c1 + 1):
                    one = ws.cell(row_num, col_num)
                    if isinstance(one.value, str):
                        assert one.alignment.wrap_text


def test_cli_copies_and_freezes_the_scoped_input_snapshot(tmp_path, image):
    blank = tmp_path / "new.xlsx"
    assert settings_cli(["new", str(blank)]) == 0
    assert blank.read_bytes() == TEMPLATE_PATH.read_bytes()
    file = fill(BENCH_WORKBOOK, tmp_path / "cs4.xlsx")
    assert settings_cli(["check", str(file)]) == 0
    root = tmp_path / "runs"
    assert settings_cli(["run", str(image), str(file), "--runs-root", str(root)]) == 0
    folder = root / "cs4_x41"
    assert (folder / "optim_settings.xlsx").read_bytes() == file.read_bytes()
    frozen = json.loads((folder / "settings_resolved.json").read_text(encoding="utf8"))
    manifest = json.loads((folder / "run_manifest.json").read_text(encoding="utf8"))
    assert (
        frozen["loader_version"]
        == manifest["invocations"][0]["loader_version"]
        == "0.3"
    )
    assert [
        len(frozen["capex_inputs"][name])
        for name in ("items", "pressure_branches", "sizing")
    ] == [16, 10, 7]
    assert (
        frozen["sha256"]
        == "7a233693929e85babc3a62d8517c9299f9367f6f7c1709d1f5abd9468a8c879e"
    )
    assert (
        settings.settings_identity_sha256(frozen)
        == "eb5eb4511cde955563d6197acb2b084533efafc37178a6112eeb942b5655681c"
    )
    assert (folder / "settings" / f"{frozen['sha256']}.json").is_file()


def append_table_row(book, name, exemplar_key, overrides):
    sheet, data = table(book, name)
    c0, r0, c1, r1 = range_boundaries(data.ref)
    headers = [sheet.cell(r0, col).value for col in range(c0, c1 + 1)]
    new = {h: cell(book, name, exemplar_key, h).value for h in headers}
    new.update(overrides)
    for col, h in enumerate(headers, c0):
        target = sheet.cell(r1 + 1, col)
        assert target.value is None
        target.value = new[h]
    data.ref = f"{sheet.cell(r0, c0).coordinate}:{sheet.cell(r1 + 1, c1).coordinate}"
    data.autoFilter.ref = data.ref


def test_successive_c0_reports_three_compound_tables(tmp_path):
    image = tmp_path / "diagram.png"
    image.write_bytes(b"synthetic C0 input")
    root = tmp_path / "runs"

    def freeze(source, name, change=None):
        book = fill(source, tmp_path / name, change)
        return book, settings.run_c0(image, book, root, now=TIME, echo=None)

    def higher_material(book):
        cell(book, "tbl_capex_items", {"item": "E-101"}, "F_M").value = 2.75

    def revised_curve(book):
        key = {
            "pressure_profile": "floating_head",
            "side": "tubes_only",
            "branch": "high",
        }
        coefficient = cell(book, "tbl_capex_pressure", key, "C2")
        coefficient.value += 0.02

    def earlier_sizing(book):
        append_table_row(
            book,
            "tbl_capex_sizing",
            {"item_or_service": "E-103"},
            {
                "scope": "analytical",
                "item_or_service": 'A, "B"',
                "value": 265,
                "required_F": 0.9,
                "source": "Synthetic independent conditional sizing basis.",
            },
        )

    old_book, initial = freeze(BENCH_WORKBOOK, "baseline.xlsx")
    item_book, item = freeze(old_book, "item.xlsx", higher_material)
    pressure_book, pressure = freeze(item_book, "pressure.xlsx", revised_curve)
    _, added = freeze(pressure_book, "added.xlsx", earlier_sizing)
    _, removed = freeze(pressure_book, "removed.xlsx")

    item_path = 'capex_inputs.items["cs4","E-101"].F_M'
    pressure_path = (
        'capex_inputs.pressure_branches["floating_head","tubes_only","high"].C2'
    )
    sizing_key = 'capex_inputs.sizing["analytical","A, \\"B\\"","overall_heat_transfer_coefficient"]'
    assert [(c.path, c.old, c.new) for c in item.report.changes] == [
        (item_path, 2.7, 2.75)
    ]
    assert [c.path for c in pressure.report.changes] == [pressure_path]
    assert pressure.report.changes[0].new == pytest.approx(
        pressure.report.changes[0].old + 0.02
    )
    columns = settings.catalogue.TABLES_BY_NAME["tbl_capex_sizing"].column_names
    # The established report sorts raw leaf paths, then displays .value as its row.
    added_paths = [
        sizing_key if field == "value" else f"{sizing_key}.{field}"
        for field in sorted((*columns, "provenance"))
    ]
    assert [c.path for c in added.report.changes] == added_paths
    assert [c.path for c in removed.report.changes] == added_paths
    assert all(
        c.in_search_identity
        for state in (item, pressure, added, removed)
        for c in state.report.changes
    )
    assert all(
        state.report.identity_changed for state in (item, pressure, added, removed)
    )
    assert len({state.sha256 for state in (initial, item, pressure, added)}) == 4
    assert removed.sha256 == pressure.sha256
    manifest = json.loads(
        (root / "cs4_x41" / "run_manifest.json").read_text(encoding="utf-8")
    )
    assert [row["settings_changed"] for row in manifest["invocations"]] == [
        [],
        [item_path],
        [pressure_path],
        added_paths,
        added_paths,
    ]


@pytest.mark.parametrize(
    ("name", "key", "updates", "reason"),
    [
        (
            "tbl_capex_items",
            {"item": "E-101"},
            {
                "equipment_class": "Heat exchangers: Fixed tube",
                "form": "direct_module",
                "pressure_profile": None,
                "B1": None,
                "B2": None,
                "F_M": None,
                "F_BM": 1.5,
                "F_BM0": 1.5,
            },
            "selected cs4 purchase",
        ),
        (
            "tbl_capex_items",
            {"item": "E-101"},
            {
                "equipment_class": "Heat exchangers: Multiple pipe",
                "pressure_profile": "multiple_pipe",
            },
            "selected cs4 purchase",
        ),
        (
            "tbl_capex_sizing",
            {"item_or_service": "compressed_gas_gas"},
            {"value": 30, "basis": "generic_preliminary"},
            "generic preliminary|approved sizing basis",
        ),
        (
            "tbl_capex_sizing",
            {"item_or_service": "compressed_gas_gas"},
            {"value": 30, "basis": "worked"},
            "approved sizing basis",
        ),
        (
            "tbl_capex_sizing",
            {"item_or_service": "V-103"},
            {"basis": "conditional"},
            "conditional vessel fill|approved sizing basis",
        ),
        (
            "tbl_capex_sizing",
            {"item_or_service": "V-103"},
            {"basis": "worked"},
            "approved sizing basis",
        ),
        (
            "tbl_capex_sizing",
            {"item_or_service": "V-101"},
            {"value": 0.5, "basis": "project_assumption"},
            "approved sizing basis",
        ),
        (
            "tbl_capex_sizing",
            {"item_or_service": "E-103"},
            {"required_F": 0.9},
            "approved sizing basis",
        ),
        (
            "tbl_capex_sizing",
            {"item_or_service": "E-103"},
            {"required_F": None, "basis": "worked"},
            "approved sizing basis",
        ),
    ],
)
def test_public_scope_rejects_inapplicable_rows_before_freeze(
    tmp_path, name, key, updates, reason
):
    def change(book):
        for col, value in updates.items():
            cell(book, name, key, col).value = value

    image = tmp_path / "diagram.png"
    image.write_bytes(b"synthetic C0 input")
    root = tmp_path / "runs"
    workbook = fill(BENCH_WORKBOOK, tmp_path / "changed.xlsx", change)
    with pytest.raises(settings.SettingsError, match=reason):
        # Amendment 19, 19.3, D4: a case whose reason is the text of an approval of the
        # cs4 study breaks only that approval, which the bench check of a bench workbook
        # refuses, not C0.
        if reason in ("selected cs4 purchase", "approved sizing basis"):
            from tools.bench.cs4_settings_rows import check_built_workbook

            check_built_workbook(workbook)
        else:
            settings.run_c0(image, workbook, root, now=TIME, echo=None)
    assert not (root / "cs4_x41" / "run_manifest.json").exists()


def test_accepted_c0_freeze_feeds_real_scoped_costing(tmp_path):
    from sketch2sim.optim import capex_costing, sizing

    image = tmp_path / "diagram.png"
    image.write_bytes(b"synthetic C0 input")
    workbook = fill(BENCH_WORKBOOK, tmp_path / "valid.xlsx")
    frozen = settings.run_c0(image, workbook, tmp_path / "runs", now=TIME, echo=None)
    data = json.loads(frozen.path.read_text(encoding="utf-8"))
    quantity = "overall_heat_transfer_coefficient"
    assert sizing.area_coefficient(data, "E-103", "LP Steam", scope="cs4")[0] == 285
    assert (
        sizing.area_coefficient(data, "E-105", "Cooling Water", scope="cs4")[0] == 850
    )
    assert (
        capex_costing.sizing_value(data, "cs4", "E-103", quantity, correction=0.9)[0]
        is None
    )
    assert capex_costing.sizing_value(data, "generic", "gas_gas", quantity)[0] == 30
    assert (
        capex_costing.sizing_value(data, "cs4", "compressed_gas_gas", quantity)[0]
        is None
    )
    assignment = capex_costing.purchase(data, "cs4", "E-101")
    no_pressure = capex_costing.pressure_factors(data, assignment, None, None)
    assert no_pressure["usable_factor"] is None
    items, sizes, flags = sizing.size_items(
        data,
        {"C-101A/B": sizing.CS4_COST_TABLE["C-101A/B"]},
        scope="cs4",
        duties_kW={},
        powers_kW={"C-101A/B": 600},
        utilities={},
        stream_T_C={},
        bed_volumes_m3={},
        beds={},
        compressor_efficiency={"C-101A/B": 0.75},
        columns={},
    )
    factors = {}
    total, breakdown, missing = sizing.capex_or_missing(
        data, items, flags_by_unit=flags, costing_factors=factors
    )
    assert sizes["C-101A/B"] == {"fluid_power_kW": 450, "drive_shaft_power_kW": 600}
    assert missing == () and total > 0 and breakdown["C-101A/B"]["bare_module"] > 0
    assert set(factors) == {"C-101A/B", "C-101A/B drive"}
    assert all(entry["disposition"] == "not_applicable" for entry in factors.values())


def test_new_scoped_purchase_and_pressure_report_only_the_added_keys(tmp_path):
    def independent(book):
        append_table_row(
            book,
            "tbl_capex_pressure",
            {
                "pressure_profile": "centrifugal_pump",
                "side": "governing",
                "branch": "low",
            },
            {
                "pressure_profile": "analytical_fixed_tube",
                "source": "Synthetic independently supported pressure interval.",
            },
        )
        append_table_row(
            book,
            "tbl_capex_items",
            {"item": "E-101"},
            {
                "scope": "analytical",
                "equipment_class": "Heat exchangers: Fixed tube",
                "pressure_profile": "analytical_fixed_tube",
                "source": "Synthetic independent fixed-tube design with pressure term.",
            },
        )

    image = tmp_path / "diagram.png"
    image.write_bytes(b"synthetic C0 input")
    run_folder = tmp_path / "runs"
    base = fill(BENCH_WORKBOOK, tmp_path / "baseline.xlsx")
    settings.run_c0(image, base, run_folder, now=TIME, echo=None)
    extra = fill(base, tmp_path / "independent.xlsx", independent)
    result = settings.run_c0(image, extra, run_folder, now=TIME, echo=None)
    keys = (
        ('capex_inputs.items["analytical","E-101"]', "tbl_capex_items"),
        (
            'capex_inputs.pressure_branches["analytical_fixed_tube","governing","low"]',
            "tbl_capex_pressure",
        ),
    )
    expected = sorted(
        f"{key}.{column}"
        for key, name in keys
        for column in (
            *settings.catalogue.TABLES_BY_NAME[name].column_names,
            "provenance",
        )
    )
    assert [change.path for change in result.report.changes] == expected
    assert result.report.identity_changed
    assert all(change.in_search_identity for change in result.report.changes)
    by_scope = {
        row["scope"]: row["equipment_class"]
        for row in result.data["capex_inputs"]["items"]
        if row["item"] == "E-101"
    }
    assert by_scope == {
        "cs4": "Heat exchangers: Floating head",
        "analytical": "Heat exchangers: Fixed tube",
    }


@pytest.mark.parametrize(
    ("column", "invalid", "valid", "address"),
    [
        ("value", -0.2, 0.5, "sizing!D38"),
        ("basis", "conditional", "project_assumption", "sizing!G38"),
    ],
)
@pytest.mark.parametrize("spelling", ["working_fill_fraction", "WORKING_FILL_FRACTION"])
def test_distinct_compound_keys_report_only_the_invalid_workbook_cell(
    tmp_path, image, rebuilt_template, column, invalid, valid, address, spelling
):
    first = {"scope": "plant.a", "item_or_service": "feed"}
    later = {"scope": "plant", "item_or_service": "a.feed"}

    def entries(book):
        for key in (first, later):
            append_table_row(
                book,
                "tbl_capex_sizing",
                {"item_or_service": "V-103"},
                {**key, "quantity": spelling},
            )
        cell(book, "tbl_capex_sizing", first, column).value = invalid

    rejected = fill(BENCH_WORKBOOK, tmp_path / "rejected.xlsx", entries)
    with pytest.raises(settings.SettingsError) as error:
        settings.run_c0(image, rejected, tmp_path / "runs", now=TIME, echo=None)
    assert [problem.where.split(" [")[0] for problem in error.value.problems] == [
        address
    ]

    def repair(book):
        cell(book, "tbl_capex_sizing", first, column).value = valid

    path = fill(rejected, tmp_path / "repaired.xlsx", repair)
    loaded = settings.load_settings(path, now=TIME)
    rows = {
        row["scope"]: row
        for row in loaded.data["capex_inputs"]["sizing"]
        if row["scope"].startswith("plant")
    }
    assert rows["plant.a"]["provenance"] != rows["plant"]["provenance"]
    for scope, expected in (("plant.a", "sizing!D38"), ("plant", "sizing!D39")):
        row_path = rows[scope]["provenance"].removeprefix("workbook:")
        assert loaded.origins[f"{row_path}.value"] == expected
    settings.run_c0(image, path, tmp_path / "runs", now=TIME, echo=None)


@pytest.mark.parametrize(
    ("name", "section", "exemplar", "keys", "column"),
    [
        (
            "tbl_capex_items",
            "items",
            {"item": "E-101"},
            (
                {"scope": "plant.a", "item": "feed"},
                {"scope": "plant", "item": "a.feed"},
            ),
            "F_M",
        ),
        (
            "tbl_capex_pressure",
            "pressure_branches",
            {"pressure_profile": "centrifugal_pump", "branch": "low"},
            (
                {
                    "pressure_profile": "plant.governing",
                    "side": "governing",
                    "branch": "low",
                },
                {
                    "pressure_profile": "plant",
                    "side": "governing",
                    "branch": "governing.low",
                },
            ),
            "upper_barg",
        ),
        (
            "tbl_capex_sizing",
            "sizing",
            {"item_or_service": "V-103"},
            (
                {
                    "scope": "plant\\.a",
                    "item_or_service": "feed",
                    "quantity": "WORKING_FILL_FRACTION",
                },
                {
                    "scope": "plant\\",
                    "item_or_service": "a.feed",
                    "quantity": "WORKING_FILL_FRACTION",
                },
            ),
            "value",
        ),
    ],
)
def test_custom_keys_preserve_their_origin_and_change_history(
    tmp_path, image, name, section, exemplar, keys, column
):
    def extra(book):
        for key in keys:
            append_table_row(book, name, exemplar, key)

    path = fill(BENCH_WORKBOOK, tmp_path / "entries.xlsx", extra)
    loaded = settings.load_settings(path, now=TIME)
    frozen = settings.run_c0(image, path, tmp_path / "runs", now=TIME, echo=None)
    records = frozen.data["capex_inputs"][section]
    origins = []
    with closing(openpyxl.load_workbook(path)) as book:
        for key in keys:
            row = next(
                r
                for r in records
                if all(
                    str(r[field]).casefold() == value.casefold()
                    for field, value in key.items()
                )
            )
            source = row["provenance"].removeprefix("workbook:")
            entry = cell(book, name, key, column)
            assert (
                loaded.origins[f"{source}.{column}"]
                == f"{entry.parent.title}!{entry.coordinate}"
            )
            origins.append(source)
    assert origins[0] != origins[1]

    def edit(book):
        target = cell(book, name, keys[0], column)
        target.value = 0.6 if column == "value" else target.value + 0.1

    changed = settings.run_c0(
        image,
        fill(path, tmp_path / "changed.xlsx", edit),
        tmp_path / "runs",
        now=TIME,
        echo=None,
    )
    selected = next(r for r in records if r["provenance"] == "workbook:" + origins[0])
    parts = [selected[k] for k in settings.catalogue.TABLES_BY_NAME[name].key_columns]
    keyed = f"capex_inputs.{section}" + json.dumps(parts, separators=(",", ":"))
    expected = keyed if column == "value" else f"{keyed}.{column}"
    assert [c.path for c in changed.report.changes] == [expected]
