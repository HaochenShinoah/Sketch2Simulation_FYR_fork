from __future__ import annotations

import json

import pytest

from sketch2sim.optim.settings.catalogue import MATERIAL_PATTERN
from sketch2sim.optim.spec_loop import __main__ as command
from sketch2sim.optim.spec_loop import stage

from .standin_fork_build import no_real_hysys  # noqa: F401 - the autouse guard
from .test_spec_loop_general_case import neutral_chain


def _ids(labels) -> dict[str, str]:
    rule = getattr(stage, "feed_material_ids", None)
    if rule is None:
        return {label: f"feed_{label}" for label in labels}
    return rule(list(labels))


def _stop_of(call):
    try:
        call()
    except stage.LoopStop as stop:
        return stop
    return None


LABELS = (
    "1",
    "10",
    "W1",
    "F-1",
    "N 7",
    "Q2/a",
    "x.y",
    "TOP-OUT",
    "a\tb",
    "_lead",
    "9z",
    "ä1",
    "Ω",
)


@pytest.mark.parametrize("label", LABELS)
def test_every_id_fits_the_catalogues_pattern_for_a_material_cell(label):
    ids = _ids([label])
    assert list(ids) == [label]
    assert MATERIAL_PATTERN.match(ids[label]), ids[label]


@pytest.mark.parametrize(
    ("label", "ident"),
    [("1", "feed_1"), ("F-1", "feed_f_1"), ("Fresh toluene", "feed_fresh_toluene")],
)
def test_the_three_examples_of_the_amendment(label, ident):
    assert _ids([label]) == {label: ident}


def test_the_keys_stay_the_labels_in_their_order():
    assert _ids(["3", "F-1", "1"]) == {"3": "feed_3", "F-1": "feed_f_1", "1": "feed_1"}
    assert list(_ids(["3", "F-1", "1"])) == ["3", "F-1", "1"]


@pytest.mark.parametrize(
    ("first", "second", "ident"),
    [("F-1", "F 1", "feed_f_1"), ("W1", "w1", "feed_w1"), ("N.2", "n_2", "feed_n_2")],
)
def test_two_feeds_with_one_id_stop_the_export_naming_both_labels(first, second, ident):
    stop = _stop_of(lambda: _ids(["3", first, second]))
    assert stop is not None, "no stop"
    assert stop.code == "feed_id_shared"
    message = str(stop)
    assert repr(first) in message and repr(second) in message, message
    assert repr(ident) in message, message


def test_feeds_with_ids_of_their_own_pass():
    assert _ids(["W1", "W-1", "w_2"]) == {
        "W1": "feed_w1",
        "W-1": "feed_w_1",
        "w_2": "feed_w_2",
    }


@pytest.mark.parametrize("label", ["1", "3", "10", "42", "007"])
def test_a_label_of_digits_gives_todays_id(label):
    assert _ids([label]) == {label: f"feed_{label}"}


def test_the_export_of_the_neutral_case_writes_the_new_id(tmp_path):
    chain = neutral_chain(tmp_path)
    code = command.main([*chain.argv, "--stage", "loop"], hooks=chain.hooks)
    assert code == command.EXIT["ok"]
    (out,) = (chain.folder / "loop").iterdir()
    physical = json.loads(
        (out / "export" / "physical.json").read_text(encoding="utf-8")
    )
    assert physical["feed_materials"] == {"W1": "feed_w1"}
    assert all(MATERIAL_PATTERN.match(v) for v in physical["feed_materials"].values())
