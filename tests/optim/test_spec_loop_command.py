"""Stand-in tests of the spec loop's command (stream B-S1, step 9; amendment 4, items 3 and 9).

``python -m sketch2sim.optim.spec_loop`` with ``--fake``: the fork stage writes the
crop-shaped stand-in build, and D0 runs on ``standin_fork_build.StandinHysys`` holding it.
``--stage d0 --fake`` runs end to end before the loop exists. No HYSYS, no model call.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from sketch2sim.optim.settings import loader
from sketch2sim.optim.spec_loop import __main__ as command

from . import b_s1_helpers as helpers
from .standin_fork_build import no_real_hysys  # noqa: F401 - the autouse guard

ROOT = Path(__file__).resolve().parents[2]
ORACLE2 = ROOT / "docs" / "optimization" / "sprint" / "oracle2"


def _files(root: Path) -> set[str]:
    return {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()}


@pytest.fixture
def setup(tmp_path):
    protected_dir = tmp_path / "protected"
    protected_dir.mkdir()
    protected = {}
    for name in command.PROTECTED:
        data = f"made-up {name}".encode()
        (protected_dir / name).write_bytes(data)
        protected[name] = hashlib.sha256(data).hexdigest()
    world, factory = helpers.crop_world()
    hooks = command.Hooks(
        fork_build=helpers.write_crop_build,
        session_factory=factory,
        process_table=world.table,
        protected_dir=protected_dir,
        protected=protected,
        timeouts={k: 60.0 for k in command.D0_TIMEOUTS},
    )
    folder = tmp_path / "runs" / "new_oracle2" / "r1"
    marker = tmp_path / "logs" / "notes_B" / "HYSYS_IN_USE_B-S1.md"
    argv = [
        "--case",
        "oracle2",
        "--image",
        str(ORACLE2 / "cs4_separation.png"),
        "--answers",
        str(ORACLE2 / "answers.json"),
        "--settings",
        str(loader.TEMPLATE_PATH),
        "--run-folder",
        str(folder),
        "--marker",
        str(marker),
        "--deadline-min",
        "30",
        "--fake",
    ]
    return tmp_path, hooks, world, folder, marker, argv


def _log(folder: Path) -> list[dict]:
    return [
        json.loads(x)
        for x in (folder / "spec_loop_log.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
    ]


def test_stage_d0_runs_end_to_end_on_the_stand_in(setup):
    tmp_path, hooks, world, folder, marker, argv = setup
    assert command.main([*argv, "--stage", "fork"], hooks=hooks) == command.EXIT["ok"]
    assert command.main([*argv, "--stage", "d0"], hooks=hooks) == command.EXIT["ok"]
    records = list((folder / "d0").glob("*/d0_record.json"))
    assert len(records) == 1
    record = json.loads(records[0].read_text(encoding="utf-8"))
    assert record["preflight"]["passed"] is True
    driver = list(folder.glob("d0_driver_*.json"))
    assert len(driver) == 1
    arguments = json.loads(driver[0].read_text(encoding="utf-8"))
    assert (
        arguments["package"] == "SRK" and arguments["columns"]["T-101"]["stages"] == 25
    )
    events = [e["event"] for e in _log(folder)]
    assert events.count("marker_written") == 2 and events.count("marker_removed") == 2
    assert not marker.exists()
    lines = (folder / "command.jsonl").read_text(encoding="utf-8").splitlines()
    assert [json.loads(x)["stage"] for x in lines] == ["fork", "d0"]
    assert all(json.loads(x)["answers_sha256"] for x in lines)


def test_a_fake_run_writes_only_into_its_folder_and_the_marker_is_removed(setup):
    tmp_path, hooks, world, folder, marker, argv = setup
    before = _files(tmp_path)
    code = command.main([*argv, "--stage", "all"], hooks=hooks)
    assert (
        code == command.EXIT["not_built"]
    )  # fork and d0 done; the loop is not built yet
    new = _files(tmp_path) - before
    assert new and all(f.startswith("runs/new_oracle2/r1/") for f in new)
    assert not marker.exists()
    assert "marker_removed" in [e["event"] for e in _log(folder)]


def test_fake_without_a_stand_in_is_refused(setup):
    tmp_path, hooks, world, folder, marker, argv = setup
    assert command.main([*argv, "--stage", "d0"]) == command.EXIT["refused"]
    assert not folder.exists()


def test_another_marker_refuses_before_any_stage(setup):
    tmp_path, hooks, world, folder, marker, argv = setup
    marker.parent.mkdir(parents=True)
    (marker.parent / "HYSYS_IN_USE_C-R.md").write_text("busy", encoding="utf-8")
    assert (
        command.main([*argv, "--stage", "fork"], hooks=hooks) == command.EXIT["refused"]
    )
    assert not (folder / "fork").exists() and not marker.exists()


def test_a_protected_hash_that_differs_refuses(setup):
    tmp_path, hooks, world, folder, marker, argv = setup
    hooks.protected = {**hooks.protected, "probe16_cs4_oracle.hsc": "0" * 64}
    assert (
        command.main([*argv, "--stage", "fork"], hooks=hooks) == command.EXIT["refused"]
    )
    assert not (folder / "fork").exists()


def test_a_bad_answer_sheet_is_refused_and_recorded(setup):
    tmp_path, hooks, world, folder, marker, argv = setup
    data = json.loads((ORACLE2 / "answers.json").read_text(encoding="utf-8"))
    data["values"][2]["unit"] = "K"
    bad = tmp_path / "answers.json"
    bad.write_text(json.dumps(data), encoding="utf-8")
    i = argv.index("--answers")
    changed = [*argv[: i + 1], str(bad), *argv[i + 2 :]]
    assert (
        command.main([*changed, "--stage", "fork"], hooks=hooks)
        == command.EXIT["refused"]
    )
    entry = json.loads(
        (folder / "command.jsonl").read_text(encoding="utf-8").splitlines()[-1]
    )
    assert entry["refused"].startswith("UnitNotAllowed")


def test_two_column_feeds_stop_with_questions(setup):
    tmp_path, hooks, world, folder, marker, argv = setup
    hooks.fork_build = lambda f, image, log: helpers.write_crop_build(
        f, image, log, extra_feeds=(("T-101", "S17"),)
    )
    assert command.main([*argv, "--stage", "fork"], hooks=hooks) == command.EXIT["ok"]
    assert (
        command.main([*argv, "--stage", "d0"], hooks=hooks)
        == command.EXIT["named_stop"]
    )
    questions = json.loads((folder / "questions.json").read_text(encoding="utf-8"))
    assert questions["stop"] == "two_column_feeds"
    assert not (folder / "d0").exists()


def test_the_fork_stage_writes_once(setup):
    tmp_path, hooks, world, folder, marker, argv = setup
    assert command.main([*argv, "--stage", "fork"], hooks=hooks) == command.EXIT["ok"]
    assert (
        command.main([*argv, "--stage", "fork"], hooks=hooks) == command.EXIT["refused"]
    )
