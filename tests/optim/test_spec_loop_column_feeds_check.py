from __future__ import annotations

import json
from pathlib import Path

import pytest

from sketch2sim.optim.settings import loader
from sketch2sim.optim.spec_loop import answers as fmt
from sketch2sim.optim.spec_loop import d0_driver

from .test_spec_loop_general_case import (
    BASIS_RUN_ID,
    TWO,
    neutral_basis,
    neutral_script,
    neutral_sheet,
)

COLUMN_FEEDS_FUNCTION = "check_column_feeds"

SECOND_FEED = "connect_column_feed('Q1', 'W1')"
ONLY_FEED = "connect_column_feed('Q1', 'W2')\n"


def _build(tmp_path: Path, *extra: str, script: str | None = None):
    path = tmp_path / d0_driver.SCRIPT_NAME
    text = neutral_script() if script is None else script
    path.write_text(text + "".join(f"{line}\n" for line in extra), encoding="utf-8")
    return d0_driver.read_fork_build(path)


def _arguments(tmp_path: Path, build, edit=None):
    sheet_path = tmp_path / "answers_neutral.json"
    sheet_path.write_text(json.dumps(neutral_sheet()), encoding="utf-8")
    data = neutral_basis(TWO)
    if edit is not None:
        edit(data)
    block = tmp_path / "basis" / BASIS_RUN_ID / d0_driver.BASIS_FILE
    block.parent.mkdir(parents=True, exist_ok=True)
    block.write_text(json.dumps(data), encoding="utf-8")
    utilities, dT_min = d0_driver.utilities_from_workbook(
        loader.read_workbook(loader.TEMPLATE_PATH)
    )
    return d0_driver.d0_arguments(
        build,
        fmt.load_answers(sheet_path),
        basis=d0_driver.load_basis_block(tmp_path),
        utilities=utilities,
        dT_min=dT_min,
    )


def test_the_function_is_public_under_the_name_stage_basis_finds():
    assert callable(getattr(d0_driver, COLUMN_FEEDS_FUNCTION, None))


def test_a_build_with_one_feed_per_column_passes(tmp_path):
    build = _build(tmp_path)
    assert build.column_feeds == {"Q1": ["W2"]}
    assert d0_driver.check_column_feeds(build) is None


def test_a_second_feed_is_two_column_feeds_with_one_question(tmp_path):
    build = _build(tmp_path, SECOND_FEED)
    assert build.column_feeds == {"Q1": ["W2", "W1"]}
    with pytest.raises(d0_driver.TwoColumnFeeds) as stop:
        d0_driver.check_column_feeds(build)
    assert isinstance(stop.value, d0_driver.D0DriverStop)
    assert stop.value.code == "two_column_feeds"
    assert str(stop.value) == (
        "the column 'Q1' has 2 feeds in the fork's build; D0 takes one"
    )
    [question] = stop.value.questions
    assert (question["id"], question["about"], question["feeds"]) == (
        "q_column_feeds_Q1",
        "Q1",
        ["N2", "N1"],
    )
    assert question["asked"].startswith("which single stream feeds the column.")


def test_a_column_with_no_feed_is_the_same_stop(tmp_path):
    script = neutral_script()
    assert script.count(ONLY_FEED) == 1
    build = _build(tmp_path, script=script.replace(ONLY_FEED, ""))
    assert build.column_feeds.get("Q1", []) == []
    with pytest.raises(d0_driver.TwoColumnFeeds) as stop:
        d0_driver.check_column_feeds(build)
    assert str(stop.value) == (
        "the column 'Q1' has 0 feeds in the fork's build; D0 takes one"
    )
    assert stop.value.questions[0]["feeds"] == []


def test_d0_arguments_gives_the_same_stop_as_the_function(tmp_path):
    build = _build(tmp_path, SECOND_FEED)
    with pytest.raises(d0_driver.TwoColumnFeeds) as by_function:
        d0_driver.check_column_feeds(build)
    with pytest.raises(d0_driver.TwoColumnFeeds) as by_d0:
        _arguments(tmp_path, build)
    assert str(by_d0.value) == str(by_function.value)
    assert by_d0.value.questions == by_function.value.questions


def test_d0_arguments_calls_the_function_once_on_the_build(tmp_path, monkeypatch):
    class Sentinel(d0_driver.D0DriverStop):
        code = "sentinel"

    seen = []

    def check(build):
        seen.append(build)
        raise Sentinel("the stand-in's own stop", [{"id": "q_sentinel"}])

    monkeypatch.setattr(d0_driver, COLUMN_FEEDS_FUNCTION, check, raising=False)
    build = _build(tmp_path)
    with pytest.raises(Sentinel):
        _arguments(tmp_path, build)
    assert len(seen) == 1 and seen[0] is build


def test_the_checks_of_the_builds_units_come_before_the_feeds(tmp_path):
    def without_energy(data):
        data["block"]["energy_streams"] = []

    with pytest.raises(d0_driver.EnergyUnitsDiffer):
        _arguments(tmp_path, _build(tmp_path, SECOND_FEED), without_energy)


def test_the_feeds_come_before_the_columns_stage_inputs(tmp_path):
    def without_column(data):
        data["columns"] = {}

    with pytest.raises(d0_driver.TwoColumnFeeds):
        _arguments(tmp_path, _build(tmp_path, SECOND_FEED), without_column)
    with pytest.raises(d0_driver.StageInputsMissing):
        _arguments(tmp_path, _build(tmp_path), without_column)
