"""C0 for one invocation: run folder, first-use hashes, freeze, change report, fills."""

from __future__ import annotations

import datetime as dt
import json

import openpyxl
import pytest

from sketch2sim.optim.run_folder import DESCRIPTOR_TEXT, RunFolderError
from sketch2sim.optim.settings import (
    BlankRequiredRows,
    Fill,
    FillError,
    apply_fills,
    load_settings,
    run_c0,
    settings_sha256,
)
from sketch2sim.optim.settings.catalogue import KEYS
from sketch2sim.optim.settings.loader import canonical_json, in_search_identity
from sketch2sim.optim.settings.model import get_path

from .conftest import FIXED_NOW, WorkbookEditor


def c0(image, workbook, runs_root, **kwargs):
    kwargs.setdefault("now", FIXED_NOW)
    kwargs.setdefault("echo", None)
    return run_c0(image, workbook, runs_root, **kwargs)


def test_c0_writes_the_run_folder(cs4_workbook, image, runs_root):
    frozen = c0(image, cs4_workbook, runs_root)
    folder = runs_root / "cs4_v12"
    assert frozen.path == folder / "settings_resolved.json"
    assert (folder / "optim_settings.xlsx").read_bytes() == cs4_workbook.read_bytes()
    stored = json.loads(frozen.path.read_text(encoding="utf-8"))
    assert stored == frozen.data
    assert stored["sha256"] == settings_sha256(stored)
    assert (folder / "settings" / f"{stored['sha256']}.json").exists()

    manifest = json.loads((folder / "run_manifest.json").read_text(encoding="utf-8"))
    assert manifest["run_name"] == "cs4_v12"
    assert manifest["inputs"]["image"]["file_name"] == "cs4_v12.png"
    assert "descriptor_text" not in manifest["inputs"]
    (invocation,) = manifest["invocations"]
    assert invocation["run_id"] == frozen.run_id
    assert invocation["settings_sha256"] == stored["sha256"]
    assert invocation["workbook_sha256"] == stored["workbook_sha256"]
    assert frozen.report.first and frozen.report.new_search is None


def test_settings_resolved_has_the_contract_shape(cs4_workbook, image, runs_root):
    data = c0(image, cs4_workbook, runs_root).data
    assert list(data) == [
        "workbook",
        "workbook_sha256",
        "loader_version",
        "read_at",
        "run",
        "economics",
        "utilities",
        "prices",
        "emissions",
        "heating_values",
        "sizing",
        "correlations",
        "capex_inputs",
        "optimizer",
        "blank_required",
        "blank_rows_filled_by_C11",
        "basis_flags",
        "sha256",
    ]
    for spec in KEYS:
        setting = get_path(data, spec.path)
        assert set(setting) == {
            "value",
            "unit",
            "provenance",
            "source",
            "source_year",
        }, spec.row_id
        assert setting["provenance"] == f"workbook:{spec.row_id}"
    assert data["run"]["run_name"]["value"] == "cs4_v12"
    assert data["run"]["weights"]["capex_MUSD"]["value"] == 1.0
    assert data["optimizer"]["stopping"]["hv_window"]["value"] == 30
    assert data["optimizer"]["eval_timeout_s"]["value"] == 60.0
    assert data["economics"]["crf"]["value"] == pytest.approx(0.16275, abs=5e-6)
    assert data["economics"]["payback_charge"]["value"] == pytest.approx(1 / 3)
    assert [r["crf"] for r in data["economics"]["sensitivity"]] == pytest.approx(
        [0.19925, 0.06722], abs=5e-6
    )
    assert data["blank_required"] == [] and data["blank_rows_filled_by_C11"] == []
    json.loads(canonical_json(data))  # no NaN, serializable


def test_the_hash_ignores_read_time_and_excel_resaves(
    cs4_workbook, image, runs_root, tmp_path
):
    first = load_settings(cs4_workbook, now=FIXED_NOW)
    later = load_settings(cs4_workbook, now=FIXED_NOW + dt.timedelta(days=3))
    assert settings_sha256(first.data) == settings_sha256(later.data)

    resaved = tmp_path / "resaved.xlsx"
    wb = openpyxl.load_workbook(cs4_workbook)
    wb.save(resaved)
    again = load_settings(resaved, now=FIXED_NOW)
    assert settings_sha256(again.data) == settings_sha256(first.data)


def test_numbers_keep_one_type_whatever_excel_stores(cs4_workbook):
    with WorkbookEditor(cs4_workbook) as wb:
        wb.set("run", "operating_hours", 8000.0)
        wb.set("optimizer", "solve_budget", 400.0)
    data = load_settings(cs4_workbook).data
    assert isinstance(data["run"]["operating_hours"]["value"], float)
    assert isinstance(data["optimizer"]["solve_budget"]["value"], int)


def test_a_changed_image_is_refused_and_nothing_is_written(
    cs4_workbook, image, runs_root
):
    c0(image, cs4_workbook, runs_root)
    manifest = runs_root / "cs4_v12" / "run_manifest.json"
    before = manifest.read_bytes()
    image.write_bytes(b"another sketch")
    with pytest.raises(RunFolderError, match="refuses this invocation"):
        c0(image, cs4_workbook, runs_root)
    assert manifest.read_bytes() == before


def test_the_descriptor_text_is_recorded_at_first_use_and_guarded(
    cs4_workbook, image, runs_root
):
    c0(image, cs4_workbook, runs_root)
    text = runs_root / "cs4_v12" / DESCRIPTOR_TEXT
    text.parent.mkdir(parents=True)
    text.write_text(
        "Toluene and hydrogen are fed to a fired heater ...", encoding="utf-8"
    )
    c0(image, cs4_workbook, runs_root)
    manifest = json.loads(
        (runs_root / "cs4_v12" / "run_manifest.json").read_text(encoding="utf-8")
    )
    assert (
        manifest["inputs"]["descriptor_text"]["file_name"]
        == "step1_descriptor_result.txt"
    )
    assert len(manifest["invocations"]) == 2

    text.write_text("A different description", encoding="utf-8")
    with pytest.raises(RunFolderError, match="descriptor text differs"):
        c0(image, cs4_workbook, runs_root)


def test_the_change_report_says_whether_a_new_search_starts(
    cs4_workbook, image, runs_root
):
    first = c0(image, cs4_workbook, runs_root)

    unchanged = c0(image, cs4_workbook, runs_root)
    assert unchanged.sha256 == first.sha256
    assert unchanged.report.changes == () and unchanged.report.new_search is False

    with WorkbookEditor(cs4_workbook) as wb:
        wb.set("run", "notes", "feed at 25 C")
        wb.set("run", "weight_co2e", 2)
        wb.set("optimizer", "solve_budget", 600)
    kept = c0(image, cs4_workbook, runs_root)
    assert {c.path for c in kept.report.changes} == {
        "run.notes",
        "run.weights.co2e_kg_t",
        "optimizer.solve_budget",
    }
    assert kept.report.new_search is False
    assert "do not start a new search" in kept.report.text()

    with WorkbookEditor(cs4_workbook) as wb:
        wb.set("optimizer", "eval_timeout_s", 30)
    new = c0(image, cs4_workbook, runs_root)
    assert [c.path for c in new.report.changes] == ["optimizer.eval_timeout_s"]
    assert new.report.new_search is True

    history = sorted(p.name for p in (runs_root / "cs4_v12" / "settings").iterdir())
    assert len(history) == 3  # first, kept, new; the unchanged re-run added none


def test_search_identity_exclusions_follow_the_schemas():
    assert not in_search_identity("run.weights.capex_MUSD.value")
    assert not in_search_identity("economics.sensitivity[project set value].crf")
    assert not in_search_identity("optimizer.stopping.hv_window.value")
    assert in_search_identity("optimizer.seed.value")
    assert in_search_identity("economics.interest_rate.value")
    assert in_search_identity("utilities.Electricity.price")


def test_blank_required_rows_stop_until_c11_exists(cs4_workbook, image, runs_root):
    with WorkbookEditor(cs4_workbook) as wb:
        wb.set("run", "purity_min", None)
    with pytest.raises(BlankRequiredRows) as info:
        c0(image, cs4_workbook, runs_root)
    assert info.value.rows == ["run.purity_min"]
    assert not (runs_root / "cs4_v12" / "settings_resolved.json").exists()
    manifest = json.loads(
        (runs_root / "cs4_v12" / "run_manifest.json").read_text(encoding="utf-8")
    )
    assert manifest["invocations"][-1]["blank_required"] == ["run.purity_min"]


PURITY_FILL = Fill(
    target="run.purity_min",
    value=0.999,
    unit="mol fraction",
    provenance="lit:<standard grade of benzene, filled by C1.1>",
    source="illustrative fill for the test",
    source_year=2024,
    confidence=0.7,
)


def test_c11_fills_are_revalidated_and_frozen(cs4_workbook, image, runs_root):
    with WorkbookEditor(cs4_workbook) as wb:
        wb.set("run", "purity_min", None)
    frozen = c0(image, cs4_workbook, runs_root, fills=(PURITY_FILL,))
    purity = frozen.data["run"]["purity_min"]
    assert purity["value"] == 0.999 and purity["provenance"].startswith("lit:")
    assert purity["confidence"] == 0.7
    assert frozen.data["blank_required"] == []
    assert frozen.data["blank_rows_filled_by_C11"] == ["run.purity_min"]


@pytest.mark.parametrize(
    ("fill", "message"),
    [
        (
            PURITY_FILL.__class__(**{**PURITY_FILL.__dict__, "value": 1.5}),
            "must be <= 1",
        ),
        (
            PURITY_FILL.__class__(**{**PURITY_FILL.__dict__, "unit": "mass fraction"}),
            "is not allowed",
        ),
        (
            PURITY_FILL.__class__(
                **{**PURITY_FILL.__dict__, "provenance": "workbook:run.purity_min"}
            ),
            "lit: or kb:",
        ),
        (
            PURITY_FILL.__class__(
                **{**PURITY_FILL.__dict__, "target": "run.operating_hours"}
            ),
            "not a blank required row",
        ),
        (
            PURITY_FILL.__class__(
                **{**PURITY_FILL.__dict__, "target": "run.run_name", "value": "x"}
            ),
            "not a blank required row",
        ),
    ],
)
def test_a_failing_fill_stops_at_c11(cs4_workbook, fill, message):
    with WorkbookEditor(cs4_workbook) as wb:
        wb.set("run", "purity_min", None)
    loaded = load_settings(cs4_workbook)
    with pytest.raises(FillError) as info:
        apply_fills(loaded, [fill])
    assert any(message in str(p) for p in info.value.problems), info.value.problems


def test_a_price_fill_adds_a_row_and_joins_the_basis_flags(cs4_workbook):
    with WorkbookEditor(cs4_workbook) as wb:
        wb.clear_row("tbl_prices", {"material": "toluene"})
    loaded = load_settings(cs4_workbook)
    toluene = Fill(
        target="prices.toluene",
        value=950,
        unit="USD/t",
        provenance="lit:<filled by C1.1 with source and date>",
        source="illustrative fill for the test",
        source_year=2026,
        confidence=0.5,
        role="raw_material",
        basis="spot",
    )
    filled = apply_fills(loaded, [toluene])
    row = filled.data["prices"]["toluene"]
    assert row["value"] == 950.0 and row["region"] == "US" and row["confidence"] == 0.5
    assert "prices.toluene" in filled.data["basis_flags"]
    assert filled.data["blank_rows_filled_by_C11"] == ["prices.toluene"]

    with pytest.raises(FillError, match="already prices this material"):
        apply_fills(
            loaded, [Fill(**{**toluene.__dict__, "target": "prices.natural_gas"})]
        )
