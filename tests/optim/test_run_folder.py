"""The run folder runs/<run_name>/ and the bookkeeping of run_c0 and of ``run``.

Pins (review findings in brackets):

* a refused workbook writes nothing, through run_c0 and the ``run`` command
  (exit 2) [28];
* a refused image leaves every file of the folder as it was, even when the
  workbook was edited too, through run_c0 and ``run`` (exit 4) [35];
* the decided fork/ layout, stated with literal path parts [36];
* the Descriptor text: once recorded, a missing or different text is refused
  and nothing is written; RunFolder.record_input records it in the invocation
  that wrote it and refuses a different one later [4, 6, 25];
* settings/<sha256>.json is written once and never rewritten, and a damaged
  one is reported as unreadable rather than crashing C0 [24, 45];
* the fields each invocation leaves in run_manifest.json, including the stops
  for blank required rows and for a failed C1.1 fill [45];
* the manifest guards the folder: a manifest of another run, an unreadable
  manifest and frozen settings without a manifest are refused, while a
  hand-copied fork/ build is accepted [27, 45];
* the workbook is read once: its copy, its recorded sha256 and the settings
  come from the same bytes [10];
* the ``run`` command survives text that its console cannot encode [15].
"""

from __future__ import annotations

import datetime as dt
import hashlib
import io
import json
import shutil
import sys
from pathlib import Path

import pytest

from sketch2sim.optim.run_folder import RunFolder, RunFolderError
from sketch2sim.optim.settings import (
    LOADER_VERSION,
    BlankRequiredRows,
    Fill,
    FillError,
    SettingsError,
    freeze_settings,
    load_settings,
    loader,
    run_c0,
    settings_identity_sha256,
)
from sketch2sim.optim.settings.__main__ import main

from .conftest import FIXED_NOW, WorkbookEditor, fill_run

RUN = "cs4_v12"
FIXED_NOW_TEXT = "2026-11-12T12:00:00Z"
DESCRIPTION = "Toluene and hydrogen are fed to a fired heater, then to a reactor."


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def c0(image, workbook, runs_root, **kwargs):
    kwargs.setdefault("now", FIXED_NOW)
    kwargs.setdefault("echo", None)
    return run_c0(image, workbook, runs_root, **kwargs)


def run_args(image, workbook, runs_root) -> list[str]:
    return ["run", str(image), str(workbook), "--runs-root", str(runs_root)]


def snapshot(root: Path) -> dict[str, bytes | None]:
    """Every entry under ``root``: a file's bytes, or None for a directory."""
    return {
        p.relative_to(root).as_posix(): p.read_bytes() if p.is_file() else None
        for p in sorted(root.rglob("*"))
    }


def manifest_of(runs_root: Path) -> dict:
    path = runs_root / RUN / "run_manifest.json"
    return json.loads(path.read_text(encoding="utf-8"))


def resolved_of(runs_root: Path) -> dict:
    path = runs_root / RUN / "settings_resolved.json"
    return json.loads(path.read_text(encoding="utf-8"))


def sha256_of(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def descriptor_path(runs_root: Path) -> Path:
    """Where the fork, run with --log-dir fork/logs, writes the Descriptor text."""
    return runs_root / RUN / "fork" / "logs" / "step1_descriptor_result.txt"


def write_descriptor(runs_root: Path, text: str = DESCRIPTION) -> Path:
    path = descriptor_path(runs_root)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def remove(path: Path) -> None:
    if path.is_dir():
        shutil.rmtree(path)
    else:
        path.unlink()


def purity_fill(**change) -> Fill:
    base = dict(
        target="run.purity_min",
        value=0.999,
        unit="mol fraction",
        provenance="lit:<standard grade of benzene>",
        source="illustrative fill for the test",
        source_year=2024,
    )
    return Fill(**{**base, **change})


def as_shipped(path: Path) -> Path:
    return path


def with_a_formula_cell(path: Path) -> Path:
    fill_run(path)
    with WorkbookEditor(path) as wb:
        wb.set("optimizer", "seed", "=1")
    return path


def with_a_run_name_leaving_runs(path: Path) -> Path:
    return fill_run(path, run_name="../cs4_v12")


REFUSED_WORKBOOKS = [
    pytest.param(as_shipped, "run_name is blank", id="blank run_name"),
    pytest.param(with_a_formula_cell, "C0 never evaluates formulas", id="formula"),
    pytest.param(
        with_a_run_name_leaving_runs, "cannot name a folder", id="run_name leaving runs"
    ),
]


# ---------------------------------------------------------------------------
# A refusal writes nothing
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(("edit", "message"), REFUSED_WORKBOOKS)
def test_run_c0_refuses_a_bad_workbook_before_writing_anything(
    template_copy, image, runs_root, tmp_path, edit, message
):
    with pytest.raises(SettingsError) as info:
        c0(image, edit(template_copy), runs_root)
    assert message in str(info.value)
    assert not runs_root.exists()
    assert sorted(p.name for p in tmp_path.iterdir()) == [
        "cs4_v12.png",
        "optim_settings.xlsx",
    ]


@pytest.mark.parametrize(("edit", "message"), REFUSED_WORKBOOKS)
def test_the_run_command_exits_2_on_a_bad_workbook_and_writes_nothing(
    template_copy, image, runs_root, capsys, edit, message
):
    assert main(run_args(image, edit(template_copy), runs_root)) == 2
    assert message in capsys.readouterr().err
    assert not runs_root.exists()


def test_a_missing_image_is_refused_before_anything_is_written(
    cs4_workbook, runs_root, tmp_path
):
    missing = tmp_path / "no_sketch.png"
    with pytest.raises(RunFolderError) as info:
        c0(missing, cs4_workbook, runs_root)
    assert str(info.value) == f"the image {missing} does not exist"
    assert not runs_root.exists()


def test_a_changed_image_leaves_every_file_of_the_folder_as_it_was(
    cs4_workbook, image, runs_root
):
    c0(image, cs4_workbook, runs_root)
    before = snapshot(runs_root)
    with WorkbookEditor(cs4_workbook) as wb:
        wb.set("run", "notes", "edited after the first run")
    image.write_bytes(b"\x89PNG\r\n\x1a\nanother sketch")
    with pytest.raises(RunFolderError) as info:
        c0(image, cs4_workbook, runs_root)
    assert "the image differs from the one this folder recorded at first use" in str(
        info.value
    )
    assert snapshot(runs_root) == before


def test_the_run_command_exits_4_on_a_changed_image_and_changes_no_file(
    cs4_workbook, image, runs_root, capsys
):
    c0(image, cs4_workbook, runs_root)
    before = snapshot(runs_root)
    with WorkbookEditor(cs4_workbook) as wb:
        wb.set("run", "notes", "edited after the first run")
    image.write_bytes(b"\x89PNG\r\n\x1a\nanother sketch")
    assert main(run_args(image, cs4_workbook, runs_root)) == 4
    assert "refuses this invocation (A11d)" in capsys.readouterr().err
    assert snapshot(runs_root) == before


# ---------------------------------------------------------------------------
# The decided layout
# ---------------------------------------------------------------------------


def test_the_fork_build_lives_under_fork_logs_and_fork_outputs(tmp_path):
    folder = RunFolder(tmp_path, "cs4_v12")
    root = tmp_path / "cs4_v12"
    assert (
        folder.descriptor_text == root / "fork" / "logs" / "step1_descriptor_result.txt"
    )
    assert folder.fork_log_dir == root / "fork" / "logs"
    assert folder.fork_output_dir == root / "fork" / "outputs"


def test_the_folder_keeps_its_records_under_their_decided_names(tmp_path):
    folder = RunFolder(tmp_path, "cs4_v12")
    root = tmp_path / "cs4_v12"
    digest = "ab" * 32
    assert folder.path == root
    assert folder.manifest_path == root / "run_manifest.json"
    assert folder.workbook_copy == root / "optim_settings.xlsx"
    assert folder.settings_path == root / "settings_resolved.json"
    assert folder.state_path(digest) == root / "settings" / f"{digest}.json"


# ---------------------------------------------------------------------------
# The Descriptor text (A11d)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("lost", ["the text", "the whole fork folder"])
def test_a_recorded_descriptor_text_that_is_missing_is_refused_and_nothing_is_written(
    cs4_workbook, image, runs_root, lost
):
    c0(image, cs4_workbook, runs_root)
    text = write_descriptor(runs_root)
    c0(image, cs4_workbook, runs_root)
    assert "descriptor_text" in manifest_of(runs_root)["inputs"]
    remove(text if lost == "the text" else runs_root / RUN / "fork")
    before = snapshot(runs_root)
    with pytest.raises(RunFolderError) as info:
        c0(image, cs4_workbook, runs_root)
    assert "recorded its Descriptor text at first use, but" in str(info.value)
    assert "is missing: restore it, or use a new run_name" in str(info.value)
    assert snapshot(runs_root) == before


def test_a_different_descriptor_text_is_refused_and_nothing_is_written(
    cs4_workbook, image, runs_root
):
    write_descriptor(runs_root)
    c0(image, cs4_workbook, runs_root)
    write_descriptor(runs_root, "A description of another sketch.")
    before = snapshot(runs_root)
    with pytest.raises(RunFolderError) as info:
        c0(image, cs4_workbook, runs_root)
    assert (
        "the descriptor text differs from the one this folder recorded at first use"
        in str(info.value)
    )
    assert snapshot(runs_root) == before


def test_record_input_records_the_descriptor_text_in_the_invocation_that_wrote_it(
    cs4_workbook, image, runs_root
):
    c0(image, cs4_workbook, runs_root, run_id="build")
    text = write_descriptor(runs_root)
    folder = RunFolder(runs_root, RUN)
    digest = folder.record_input("descriptor_text", text, run_id="build", now=FIXED_NOW)
    assert manifest_of(runs_root)["inputs"]["descriptor_text"] == {
        "sha256": sha256_of(text.read_bytes()),
        "file_name": "step1_descriptor_result.txt",
        "run_id": "build",
        "recorded_at": FIXED_NOW_TEXT,
    }
    assert folder.record_input("descriptor_text", text, run_id="again") == digest
    c0(image, cs4_workbook, runs_root, run_id="later")
    assert manifest_of(runs_root)["inputs"]["descriptor_text"]["run_id"] == "build"


def test_record_input_refuses_a_different_descriptor_text_later(
    cs4_workbook, image, runs_root, tmp_path
):
    c0(image, cs4_workbook, runs_root, run_id="build")
    folder = RunFolder(runs_root, RUN)
    folder.record_input(
        "descriptor_text", write_descriptor(runs_root), run_id="build", now=FIXED_NOW
    )
    before = snapshot(runs_root)
    rebuilt = tmp_path / "rebuilt" / "step1_descriptor_result.txt"
    rebuilt.parent.mkdir()
    rebuilt.write_text("A description from a second Descriptor call.", encoding="utf-8")
    with pytest.raises(RunFolderError) as info:
        folder.record_input("descriptor_text", rebuilt, run_id="rebuild", now=FIXED_NOW)
    assert "recorded a different descriptor text at first use (run_id build)" in str(
        info.value
    )
    assert snapshot(runs_root) == before


def test_record_input_tracks_only_the_image_and_the_descriptor_text(image, runs_root):
    with pytest.raises(ValueError, match="unknown tracked input"):
        RunFolder(runs_root, RUN).record_input("variables_json", image)
    assert not runs_root.exists()


def test_record_input_refuses_a_missing_file_before_creating_the_run_folder(
    tmp_path, runs_root
):
    with pytest.raises(FileNotFoundError):
        RunFolder(runs_root, RUN).record_input(
            "descriptor_text", tmp_path / "missing.txt"
        )
    assert not runs_root.exists()


# ---------------------------------------------------------------------------
# Write-once settings history
# ---------------------------------------------------------------------------


def test_a_rerun_on_a_later_day_never_rewrites_a_frozen_state(
    cs4_workbook, image, runs_root
):
    first = c0(image, cs4_workbook, runs_root)
    state = runs_root / RUN / "settings" / f"{first.sha256}.json"
    frozen_bytes = state.read_bytes()
    again = c0(image, cs4_workbook, runs_root, now=FIXED_NOW + dt.timedelta(days=1))
    assert again.sha256 == first.sha256
    assert state.read_bytes() == frozen_bytes
    assert json.loads(frozen_bytes)["read_at"] == FIXED_NOW_TEXT
    assert resolved_of(runs_root)["read_at"] == "2026-11-13T12:00:00Z"
    assert [p.name for p in state.parent.iterdir()] == [state.name]


CUT_STATES = [
    pytest.param(False, id="cut at an ascii byte"),
    pytest.param(True, id="cut inside a multibyte character"),
]


@pytest.mark.parametrize("inside_a_character", CUT_STATES)
def test_a_damaged_frozen_state_is_reported_as_unreadable_not_a_crash(
    cs4_workbook, image, runs_root, inside_a_character
):
    with WorkbookEditor(cs4_workbook) as wb:
        wb.set("run", "notes", "feed 1.2 m³/h")
    first = c0(image, cs4_workbook, runs_root)
    state = runs_root / RUN / "settings" / f"{first.sha256}.json"
    raw = state.read_bytes()
    cut = raw.index("³".encode()) + 1 if inside_a_character else len(raw) // 2
    state.write_bytes(raw[:cut])
    with WorkbookEditor(cs4_workbook) as wb:
        wb.set("optimizer", "eval_timeout_s", 30)
    second = c0(image, cs4_workbook, runs_root)
    assert "cannot be read from settings/" in second.report.text()
    assert manifest_of(runs_root)["invocations"][-1]["settings_sha256"] == second.sha256


def test_an_unchanged_rerun_over_a_damaged_frozen_state_reports_no_change_and_repairs_it(
    cs4_workbook, image, runs_root
):
    first = c0(image, cs4_workbook, runs_root)
    state = runs_root / RUN / "settings" / f"{first.sha256}.json"
    state.write_bytes(state.read_bytes()[:100])  # damaged after it was frozen
    again = c0(image, cs4_workbook, runs_root, now=FIXED_NOW + dt.timedelta(days=1))
    assert again.sha256 == first.sha256
    assert again.report.changes == () and again.report.new_search is False
    assert "No settings key changed" in again.report.text()
    repaired = json.loads(state.read_text(encoding="utf-8"))
    assert repaired["sha256"] == first.sha256 and repaired["run"] == first.data["run"]


# ---------------------------------------------------------------------------
# What each invocation records in run_manifest.json
# ---------------------------------------------------------------------------


def test_the_first_invocation_records_its_hashes_and_no_comparison(
    cs4_workbook, image, runs_root
):
    frozen = c0(image, cs4_workbook, runs_root, run_id="first")
    manifest = manifest_of(runs_root)
    assert manifest["run_name"] == RUN
    assert manifest["created_at"] == FIXED_NOW_TEXT
    assert manifest["inputs"] == {
        "image": {
            "sha256": sha256_of(image.read_bytes()),
            "file_name": "cs4_v12.png",
            "run_id": "first",
            "recorded_at": FIXED_NOW_TEXT,
        }
    }
    assert manifest["invocations"] == [
        {
            "run_id": "first",
            "started_at": FIXED_NOW_TEXT,
            "loader_version": LOADER_VERSION,
            "workbook_sha256": sha256_of(cs4_workbook.read_bytes()),
            "settings_sha256": frozen.sha256,
            "settings_identity_sha256": settings_identity_sha256(frozen.data),
            "settings_changed": [],
            "new_search_from_settings": None,
        }
    ]


def test_each_invocation_records_the_changed_keys_and_whether_a_new_search_starts(
    cs4_workbook, image, runs_root
):
    first = c0(image, cs4_workbook, runs_root, run_id="first")
    with WorkbookEditor(cs4_workbook) as wb:
        wb.set("optimizer", "eval_timeout_s", 30)
    new = c0(image, cs4_workbook, runs_root, run_id="second")
    with WorkbookEditor(cs4_workbook) as wb:
        wb.set("run", "notes", "feed at 25 C")
    kept = c0(image, cs4_workbook, runs_root, run_id="third")
    _, second, third = manifest_of(runs_root)["invocations"]

    assert second["settings_sha256"] == new.sha256
    assert second["settings_changed"] == ["optimizer.eval_timeout_s"]
    assert second["new_search_from_settings"] is True
    assert second["settings_identity_sha256"] == settings_identity_sha256(new.data)
    assert second["settings_identity_sha256"] != settings_identity_sha256(first.data)

    assert third["settings_sha256"] == kept.sha256
    assert third["settings_changed"] == ["run.notes"]
    assert third["new_search_from_settings"] is False
    assert third["settings_identity_sha256"] == second["settings_identity_sha256"]


def test_an_invocation_that_returns_to_an_earlier_state_records_it(
    cs4_workbook, image, runs_root
):
    first = c0(image, cs4_workbook, runs_root, run_id="first")
    with WorkbookEditor(cs4_workbook) as wb:
        wb.set("optimizer", "eval_timeout_s", 30)
    c0(image, cs4_workbook, runs_root, run_id="second")
    with WorkbookEditor(cs4_workbook) as wb:
        wb.set("optimizer", "eval_timeout_s", 60)
    c0(image, cs4_workbook, runs_root, run_id="third")
    third = manifest_of(runs_root)["invocations"][-1]
    assert third["settings_sha256"] == first.sha256
    assert third["settings_return_to"] == first.sha256
    assert third["new_search_from_settings"] is False


def test_a_run_stopped_by_blank_required_rows_records_how_it_ended(
    cs4_workbook, image, runs_root
):
    first = c0(image, cs4_workbook, runs_root, run_id="first")
    earlier = manifest_of(runs_root)["invocations"]
    with WorkbookEditor(cs4_workbook) as wb:
        wb.set("run", "purity_min", None)
    with pytest.raises(BlankRequiredRows) as info:
        c0(image, cs4_workbook, runs_root, run_id="stopped")
    assert "Required workbook rows are blank" in str(info.value)
    *kept, stopped = manifest_of(runs_root)["invocations"]
    assert kept == earlier
    assert stopped["run_id"] == "stopped"
    assert stopped["ended"].startswith("stop: blank required workbook rows")
    assert stopped["blank_required"] == ["run.purity_min"]
    assert stopped["settings_sha256"] is None
    assert resolved_of(runs_root)["sha256"] == first.sha256


FAILING_FILLS = [
    pytest.param((purity_fill(value=1.5),), "1.5 must be <= 1", id="above 1"),
    pytest.param((purity_fill(), purity_fill()), "filled twice", id="filled twice"),
]


@pytest.mark.parametrize(("fills", "message"), FAILING_FILLS)
def test_a_failed_c11_fill_raises_fill_error_and_is_recorded_as_stop_a(
    cs4_workbook, image, runs_root, fills, message
):
    first = c0(image, cs4_workbook, runs_root, run_id="first")
    earlier = manifest_of(runs_root)["invocations"]
    with WorkbookEditor(cs4_workbook) as wb:
        wb.set("run", "purity_min", None)
    with pytest.raises(FillError) as info:
        c0(image, cs4_workbook, runs_root, fills=fills, run_id="stopped")
    assert message in str(info.value)
    *kept, stopped = manifest_of(runs_root)["invocations"]
    assert kept == earlier
    assert stopped["run_id"] == "stopped"
    assert stopped["ended"].startswith("stop (a)")
    assert stopped["settings_sha256"] is None
    assert resolved_of(runs_root)["sha256"] == first.sha256


def test_settings_are_frozen_only_inside_an_invocation(cs4_workbook, runs_root):
    loaded = load_settings(cs4_workbook, now=FIXED_NOW)
    with pytest.raises(RunFolderError) as info:
        freeze_settings(loaded, RunFolder(runs_root, RUN))
    assert "freeze_settings needs an invocation" in str(info.value)
    assert not runs_root.exists()


# ---------------------------------------------------------------------------
# The manifest guards the folder
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("manifest", "found"),
    [
        pytest.param(
            {"run_name": "cs4_v11", "inputs": {}, "invocations": []},
            "'cs4_v11'",
            id="another run_name",
        ),
        pytest.param(["cs4_v12"], "None", id="not an object"),
    ],
)
def test_a_manifest_of_another_run_is_refused(
    cs4_workbook, image, runs_root, manifest, found
):
    path = runs_root / RUN / "run_manifest.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(manifest), encoding="utf-8")
    before = snapshot(runs_root)
    with pytest.raises(RunFolderError) as info:
        c0(image, cs4_workbook, runs_root)
    assert f"belongs to run_name {found}, not 'cs4_v12'" in str(info.value)
    assert snapshot(runs_root) == before


@pytest.mark.parametrize("kept", [0.0, 0.5], ids=["emptied", "cut in half"])
def test_a_truncated_manifest_is_refused_with_advice_to_restore_it(
    cs4_workbook, image, runs_root, kept
):
    c0(image, cs4_workbook, runs_root)
    path = runs_root / RUN / "run_manifest.json"
    raw = path.read_bytes()
    path.write_bytes(raw[: int(len(raw) * kept)])
    before = snapshot(runs_root)
    with pytest.raises(RunFolderError) as info:
        c0(image, cs4_workbook, runs_root)
    advice = str(info.value).replace(str(path), "<manifest>")
    assert advice.startswith("<manifest> is unreadable")
    assert "Restore it from a copy, or use a new run_name" in advice
    assert "removing it would discard the first-use hashes" in advice
    assert "or remove it" not in advice and "delete" not in advice.lower()
    assert snapshot(runs_root) == before


def test_a_manifest_cut_inside_a_multibyte_character_is_refused_like_any_other(
    cs4_workbook, runs_root, tmp_path
):
    sketch = tmp_path / "草图.png"
    sketch.write_bytes(b"\x89PNG\r\n\x1a\nfake sketch of the HDA process")
    c0(sketch, cs4_workbook, runs_root)
    path = runs_root / RUN / "run_manifest.json"
    raw = path.read_bytes()
    path.write_bytes(raw[: raw.index("草".encode()) + 1])
    with pytest.raises(RunFolderError) as info:
        c0(sketch, cs4_workbook, runs_root)
    assert "Restore it from a copy, or use a new run_name" in str(info.value)


@pytest.mark.parametrize(
    "removed",
    ["settings", "settings_resolved.json"],
    ids=["resolved only", "history only"],
)
def test_frozen_settings_without_a_manifest_are_refused(
    cs4_workbook, image, runs_root, removed
):
    c0(image, cs4_workbook, runs_root)
    remove(runs_root / RUN / "run_manifest.json")
    remove(runs_root / RUN / removed)
    before = snapshot(runs_root)
    with pytest.raises(RunFolderError) as info:
        c0(image, cs4_workbook, runs_root)
    assert "holds frozen settings but no run_manifest.json" in str(info.value)
    assert snapshot(runs_root) == before


def test_a_folder_holding_only_a_hand_copied_fork_build_is_accepted(
    cs4_workbook, image, runs_root
):
    text = write_descriptor(runs_root)
    case = runs_root / RUN / "fork" / "outputs" / "cs4_v12.hsc"
    case.parent.mkdir(parents=True)
    case.write_bytes(b"a HYSYS case built elsewhere")
    build = snapshot(runs_root / RUN / "fork")
    frozen = c0(image, cs4_workbook, runs_root, run_id="first")
    assert frozen.report.first
    recorded = manifest_of(runs_root)["inputs"]["descriptor_text"]
    assert recorded["sha256"] == sha256_of(text.read_bytes())
    assert recorded["run_id"] == "first"
    assert snapshot(runs_root / RUN / "fork") == build


# ---------------------------------------------------------------------------
# The workbook is read once
# ---------------------------------------------------------------------------


def test_the_workbook_copy_has_exactly_the_bytes_whose_sha256_is_recorded(
    cs4_workbook, image, runs_root
):
    frozen = c0(image, cs4_workbook, runs_root)
    copy = (runs_root / RUN / "optim_settings.xlsx").read_bytes()
    assert copy == cs4_workbook.read_bytes()
    recorded = manifest_of(runs_root)["invocations"][-1]["workbook_sha256"]
    assert sha256_of(copy) == recorded
    assert frozen.data["workbook_sha256"] == recorded
    assert not list((runs_root / RUN).rglob("*.tmp"))


def test_a_save_while_c0_reads_cannot_split_the_copy_from_the_settings(
    cs4_workbook, image, runs_root, tmp_path, monkeypatch
):
    as_read = cs4_workbook.read_bytes()
    saved_later = tmp_path / "saved_later.xlsx"
    shutil.copyfile(cs4_workbook, saved_later)
    with WorkbookEditor(saved_later) as wb:
        wb.set("optimizer", "eval_timeout_s", 30)
    parse = loader.read_workbook

    def parse_then_save(path, *args, **kwargs):
        content = parse(path, *args, **kwargs)
        shutil.copyfile(saved_later, path)  # Ctrl+S in Excel while C0 reads
        return content

    monkeypatch.setattr(loader, "read_workbook", parse_then_save)
    frozen = c0(image, cs4_workbook, runs_root)
    assert cs4_workbook.read_bytes() == saved_later.read_bytes()
    assert (runs_root / RUN / "optim_settings.xlsx").read_bytes() == as_read
    assert frozen.data["workbook_sha256"] == sha256_of(as_read)
    assert manifest_of(runs_root)["invocations"][-1]["workbook_sha256"] == sha256_of(
        as_read
    )
    assert frozen.data["optimizer"]["eval_timeout_s"]["value"] == 60


# ---------------------------------------------------------------------------
# The command line and its console
# ---------------------------------------------------------------------------


def test_the_run_command_survives_text_its_console_cannot_encode(
    cs4_workbook, image, runs_root, monkeypatch
):
    console = io.TextIOWrapper(io.BytesIO(), encoding="cp936", errors="strict")
    monkeypatch.setattr(sys, "stdout", console)
    args = run_args(image, cs4_workbook, runs_root)
    with WorkbookEditor(cs4_workbook) as wb:
        wb.set("run", "notes", "feed 1.2 m³ and €")
    assert main(args) == 0
    with WorkbookEditor(cs4_workbook) as wb:
        wb.set("run", "notes", "feed 2.4 m³ and €")
    assert main(args) == 0
    console.flush()
    shown = console.buffer.getvalue().decode("cp936")
    assert "run.notes" in shown and "m? and ?" in shown
    assert resolved_of(runs_root)["run"]["notes"]["value"] == "feed 2.4 m³ and €"
