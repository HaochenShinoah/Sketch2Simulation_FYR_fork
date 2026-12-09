from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from sketch2sim.optim.spec_loop import __main__ as command

from . import test_spec_loop_command as command_tests
from .standin_fork_build import no_real_hysys  # noqa: F401 - the autouse guard

setup = command_tests.setup

NAMES = ("case_one.hsc", "case_two.hsc")
FOLDER = "tools/made_up_cases/results"


def _checkout(tmp_path: Path, places: dict[str, tuple[str, ...]]) -> Path:
    root = tmp_path / "checkout"
    root.mkdir()
    for place, names in places.items():
        folder = root / place
        folder.mkdir(parents=True, exist_ok=True)
        for name in names:
            (folder / name).write_bytes(f"made-up {name}".encode())
    return root


def _events(folder: Path, name: str) -> list[dict]:
    lines = (folder / "spec_loop_log.jsonl").read_text(encoding="utf-8").splitlines()
    return [e for e in map(json.loads, lines) if e["event"] == name]


def test_the_folder_is_the_results_folder_under_tools_that_holds_each_name(tmp_path):
    root = _checkout(
        tmp_path, {"tools/probes/results": NAMES, "tools/other/results": ()}
    )
    assert (
        command.protected_folder(root, NAMES) == root / "tools" / "probes" / "results"
    )


@pytest.mark.parametrize(
    ("places", "found"),
    [
        ({"tools/a/results": NAMES, "tools/b/results": NAMES[:1]}, "found 2 times"),
        ({"tools/a/results": NAMES[1:]}, "found 0 times"),
        ({"tools/a/out": NAMES}, "found 0 times"),
        ({"tools/a/b/results": NAMES}, "found 0 times"),
        ({"probes/results": NAMES}, "found 0 times"),
    ],
    ids=["twice", "missing", "not_results", "two_levels_down", "not_under_tools"],
)
def test_a_name_found_other_than_once_is_refused(tmp_path, places, found):
    root = _checkout(tmp_path, places)
    with pytest.raises(command.Refused) as refused:
        command.protected_folder(root, NAMES)
    assert found in str(refused.value)


def test_names_in_two_folders_are_refused(tmp_path):
    root = _checkout(
        tmp_path, {"tools/a/results": NAMES[:1], "tools/b/results": NAMES[1:]}
    )
    with pytest.raises(command.Refused) as refused:
        command.protected_folder(root, NAMES)
    assert "2 folders" in str(refused.value)


def _made_up_cases(hooks, root: Path, *names: str) -> Path:
    root_folder = root / FOLDER
    root_folder.mkdir(parents=True)
    for name in names:
        (root_folder / name).write_bytes(f"made-up {name}".encode())
    hooks.protected = {
        n: hashlib.sha256(f"made-up {n}".encode()).hexdigest() for n in NAMES
    }
    hooks.protected_dir = None
    return root_folder


def _records(folder: Path) -> str:
    return "".join(
        (folder / name).read_text(encoding="utf-8")
        for name in ("command.jsonl", "spec_loop_log.jsonl")
    )


def test_without_a_stand_in_folder_the_command_finds_the_cases_in_the_checkout(
    setup, monkeypatch
):
    tmp_path, hooks, world, folder, marker, argv = setup
    root = tmp_path / "checkout"
    _made_up_cases(hooks, root, *NAMES)
    asked = []

    def checkout(code_root):
        asked.append(code_root)
        return root

    monkeypatch.setattr(command, "main_checkout", checkout)

    code = command.main([*argv, "--stage", "fork"], hooks=hooks)

    assert code == command.EXIT["ok"]
    assert asked
    [before] = _events(folder, "protected_before")
    assert before["sha256"] == dict(hooks.protected)
    after = _events(folder, "protected_after")
    assert after and all(e["equal"] for e in after)
    assert FOLDER.split("/")[1] not in _records(folder)


def test_a_case_not_found_once_refuses_before_the_marker_and_any_stage(
    setup, monkeypatch
):
    tmp_path, hooks, world, folder, marker, argv = setup
    root = tmp_path / "checkout"
    _made_up_cases(hooks, root, NAMES[0])
    monkeypatch.setattr(command, "main_checkout", lambda code_root: root)

    code = command.main([*argv, "--stage", "all"], hooks=hooks)

    assert code == command.EXIT["refused"]
    assert not marker.exists()
    assert not _events(folder, "protected_before")
    assert not _events(folder, "marker_written")
    assert sorted(p.name for p in folder.iterdir()) == [
        "command.jsonl",
        "spec_loop_log.jsonl",
    ]
    lines = (folder / "command.jsonl").read_text(encoding="utf-8").splitlines()
    [entry] = map(json.loads, lines)
    assert "case_two.hsc is found 0 times" in entry["refused"]
    [refused] = _events(folder, "refused")
    assert refused["error"] == entry["refused"]
