"""Stand-in tests of ``d0_driver.check_column_feeds``, D0's own test of the columns'
feeds as one public function (amendment 29, 29.4, item 2, on B-S2's request: 28.3, item
4, condition 1).

The rule: ``check_column_feeds(build)`` holds the lines of ``d0_arguments`` that test
the columns' feeds. When a column of the fork's build has other than one feed, it raises
the named stop ``two_column_feeds`` (:class:`d0_driver.TwoColumnFeeds`) with the text
and the question that ``d0_arguments`` gave; else it returns None. ``d0_arguments``
calls it where those lines stood: after its checks of the build's units, before each
column's stage inputs. So stage ``basis``, which finds the function by its name before
its paid call (B-S2's ``basis_agent.COLUMN_FEEDS_FUNCTION``), and stage ``d0`` run one
test.

On the neutral case of ``test_spec_loop_general_case.py`` (a heater Q2 and a column Q1;
streams W1 to W5, their HYSYS names N1 to N5), read by ``d0_driver.read_fork_build``.
No HYSYS, no model call.
"""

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
"""The name by which stage ``basis`` finds the function (B-S2's
``basis_agent.COLUMN_FEEDS_FUNCTION`` on ``sprint/b-s2-agents``, 7a4f69d)."""

SECOND_FEED = "connect_column_feed('Q1', 'W1')"
ONLY_FEED = "connect_column_feed('Q1', 'W2')\n"


def _build(tmp_path: Path, *extra: str, script: str | None = None):
    """The neutral fork build as ``read_fork_build`` reads it, with ``extra`` lines."""
    path = tmp_path / d0_driver.SCRIPT_NAME
    text = neutral_script() if script is None else script
    path.write_text(text + "".join(f"{line}\n" for line in extra), encoding="utf-8")
    return d0_driver.read_fork_build(path)


def _arguments(tmp_path: Path, build, edit=None):
    """``d0_arguments`` on ``build`` with the neutral sheet, the neutral basis block
    (``edit`` changes its data first) and the settings template's utilities."""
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
    """Rule (29.4, item 2): a public function of ``d0_driver`` by the name that B-S2's
    seam looks up with ``getattr``; without it stage basis makes no test of the feeds
    before its call."""
    assert callable(getattr(d0_driver, COLUMN_FEEDS_FUNCTION, None))


def test_a_build_with_one_feed_per_column_passes(tmp_path):
    """Rule: one feed for each column returns None (the seam's "the build passes")."""
    build = _build(tmp_path)
    assert build.column_feeds == {"Q1": ["W2"]}
    assert d0_driver.check_column_feeds(build) is None


def test_a_second_feed_is_two_column_feeds_with_one_question(tmp_path):
    """Rule: a column with two feeds is the named stop ``two_column_feeds``, a
    ``D0DriverStop`` (what the seam catches), with one question for the column that
    names its feeds by their HYSYS names, in the build's order (W2, then W1)."""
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
    """Rule: the test is "exactly one feed", as in ``d0_arguments``: a column with no
    feed stops too, and its question names no feed."""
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
    """Rule: one test in two stages: on the same build ``d0_arguments`` raises what the
    function raises, the same text and the same question."""
    build = _build(tmp_path, SECOND_FEED)
    with pytest.raises(d0_driver.TwoColumnFeeds) as by_function:
        d0_driver.check_column_feeds(build)
    with pytest.raises(d0_driver.TwoColumnFeeds) as by_d0:
        _arguments(tmp_path, build)
    assert str(by_d0.value) == str(by_function.value)
    assert by_d0.value.questions == by_function.value.questions


def test_d0_arguments_calls_the_function_once_on_the_build(tmp_path, monkeypatch):
    """Rule: ``d0_arguments`` calls the module's function, not a copy of its lines:
    once, on the build it checks; a stop that the function raises is the stop of
    ``d0_arguments``."""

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
    """Rule (the place of the lines): the checks of the build's units come first, as
    before. A block without the heater's energy stream is ``EnergyUnitsDiffer`` even
    when the column has two feeds."""

    def without_energy(data):
        data["block"]["energy_streams"] = []

    with pytest.raises(d0_driver.EnergyUnitsDiffer):
        _arguments(tmp_path, _build(tmp_path, SECOND_FEED), without_energy)


def test_the_feeds_come_before_the_columns_stage_inputs(tmp_path):
    """Rule (the same place): the test of the feeds comes before each column's stage
    inputs, as before. With no entry for the column in the block, two feeds stop
    ``two_column_feeds``, and one feed ``StageInputsMissing`` (the control)."""

    def without_column(data):
        data["columns"] = {}

    with pytest.raises(d0_driver.TwoColumnFeeds):
        _arguments(tmp_path, _build(tmp_path, SECOND_FEED), without_column)
    with pytest.raises(d0_driver.StageInputsMissing):
        _arguments(tmp_path, _build(tmp_path), without_column)
