"""The feed's material id for any stream label (amendment 46, 46.3; Haochen's word of
3 December, about 17:22, 46.1, item 2).

``physical.json``'s ``feed_materials`` maps each purchased feed's label to its material
id, and a row of the sheet ``prices`` prices that feed only when its ``material`` cell
is the id (46.2: the loader puts the cell into lower case and refuses a cell outside the
catalogue's pattern). Before this change the export wrote ``feed_`` and the label as it
stands, so a label that is not digits (``W1``, ``F-1``) gave an id that no row can name,
and that feed was left out of OpEx at every point. The rule of 46.3, item 1: the id is
``feed_`` and the label in lower case, with every character other than ``a`` to ``z``,
``0`` to ``9`` and ``_`` replaced by ``_``; two feeds of one case with one id stop the
export with a named problem that names both labels. The keys stay the labels.

The tests of 46.3, item 3, written before the code: (a) every id fits the catalogue's
own pattern, imported from ``settings/catalogue.py``, not copied; (b) the amendment's
three examples; (c) the stop; (d) a label of digits gives today's id, so that no base
folder already written changes. One more, (e): stage loop on the neutral case of
``test_spec_loop_general_case`` (its one purchased feed: label ``W1``, HYSYS name
``N1``) writes the new id into ``export/physical.json``, through the real export. A
name that the code does not have yet is read with ``getattr`` and falls back to today's
rule, and a stop that is not raised gives None, so that each test fails at its own
assertion before the change. Neutral labels, but for the amendment's own examples in
(b). No HYSYS, no model call.
"""

from __future__ import annotations

import json

import pytest

from sketch2sim.optim.settings.catalogue import MATERIAL_PATTERN
from sketch2sim.optim.spec_loop import __main__ as command
from sketch2sim.optim.spec_loop import stage

from .standin_fork_build import no_real_hysys  # noqa: F401 - the autouse guard
from .test_spec_loop_general_case import neutral_chain

# -- the helpers ----------------------------------------------------------------------


def _ids(labels) -> dict[str, str]:
    """The ids that the export writes for these labels, in their order:
    ``stage.feed_material_ids``; before the change, the comprehension at its call
    (``feed_`` and the label as it stands)."""
    rule = getattr(stage, "feed_material_ids", None)
    if rule is None:
        return {label: f"feed_{label}" for label in labels}
    return rule(list(labels))


def _stop_of(call):
    """The named stop of the loop stage that ``call()`` raises, else None."""
    try:
        call()
    except stage.LoopStop as stop:
        return stop
    return None


# -- (a) every id fits the catalogue's pattern ----------------------------------------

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
    "ä1",  # a letter outside a to z, then a digit
    "Ω",  # a capital outside A to Z
)
"""Labels of the shapes that a drawing can give: digits, a letter and digits, a dash, a
space, a slash, a dot, capitals, a tab, a leading ``_`` or digit, and letters outside
a to z."""


@pytest.mark.parametrize("label", LABELS)
def test_every_id_fits_the_catalogues_pattern_for_a_material_cell(label):
    """Rule (46.3, item 3 (a)): whatever the label, the id fits ``MATERIAL_PATTERN`` of
    the sheet catalogue (lower-case letters, digits and ``_``, a letter first), so that
    a row of ``prices`` can name it; the key stays the label."""
    ids = _ids([label])
    assert list(ids) == [label]
    assert MATERIAL_PATTERN.match(ids[label]), ids[label]


# -- (b) the amendment's three examples -----------------------------------------------


@pytest.mark.parametrize(
    ("label", "ident"),
    [("1", "feed_1"), ("F-1", "feed_f_1"), ("Fresh toluene", "feed_fresh_toluene")],
)
def test_the_three_examples_of_the_amendment(label, ident):
    """Rule (46.3, item 1, and item 3 (b)): ``feed_`` and the label in lower case, every
    character other than a to z, 0 to 9 and ``_`` replaced by ``_``."""
    assert _ids([label]) == {label: ident}


def test_the_keys_stay_the_labels_in_their_order():
    """Rule (46.3, item 1): the keys of ``feed_materials`` stay the labels, as the
    comprehension before the change kept them; only the ids change."""
    assert _ids(["3", "F-1", "1"]) == {"3": "feed_3", "F-1": "feed_f_1", "1": "feed_1"}
    assert list(_ids(["3", "F-1", "1"])) == ["3", "F-1", "1"]


# -- (c) two feeds with one id stop the export ----------------------------------------


@pytest.mark.parametrize(
    ("first", "second", "ident"),
    [("F-1", "F 1", "feed_f_1"), ("W1", "w1", "feed_w1"), ("N.2", "n_2", "feed_n_2")],
)
def test_two_feeds_with_one_id_stop_the_export_naming_both_labels(first, second, ident):
    """Rule (46.3, item 1, and item 3 (c)): two feeds of one case whose labels give one
    id stop the export with the named stop ``feed_id_shared`` of the loop stage; its
    message names both labels and the id. Before the change the two ids differed, and
    no row of ``prices`` could name a label that is not in lower case."""
    stop = _stop_of(lambda: _ids(["3", first, second]))
    assert stop is not None, "no stop"
    assert stop.code == "feed_id_shared"
    message = str(stop)
    assert repr(first) in message and repr(second) in message, message
    assert repr(ident) in message, message


def test_feeds_with_ids_of_their_own_pass():
    """The stop is for one id only: labels whose ids differ pass, each to its own id."""
    assert _ids(["W1", "W-1", "w_2"]) == {
        "W1": "feed_w1",
        "W-1": "feed_w_1",
        "w_2": "feed_w_2",
    }


# -- (d) a label of digits keeps today's id -------------------------------------------


@pytest.mark.parametrize("label", ["1", "3", "10", "42", "007"])
def test_a_label_of_digits_gives_todays_id(label):
    """Rule (46.3, item 3 (d)): a label of digits gives ``feed_`` and the label, the id
    that the export wrote before the change, so that no base folder already written
    changes (46.4, item 1: the price rows ``feed_1`` and ``feed_3``)."""
    assert _ids([label]) == {label: f"feed_{label}"}


# -- (e) the export writes the new id -------------------------------------------------


def test_the_export_of_the_neutral_case_writes_the_new_id(tmp_path):
    """Rule (46.3, item 1, through the command): stage loop on the neutral case ends
    with exit 0 and an ``export/physical.json`` whose ``feed_materials`` maps the one
    purchased feed's label ``W1`` (its key is no ``S`` and digits, so the label is the
    key) to ``feed_w1``, an id that fits the catalogue's pattern. Before the change it
    was ``feed_W1``, which no row of ``prices`` can name."""
    chain = neutral_chain(tmp_path)
    code = command.main([*chain.argv, "--stage", "loop"], hooks=chain.hooks)
    assert code == command.EXIT["ok"]
    (out,) = (chain.folder / "loop").iterdir()
    physical = json.loads(
        (out / "export" / "physical.json").read_text(encoding="utf-8")
    )
    assert physical["feed_materials"] == {"W1": "feed_w1"}
    assert all(MATERIAL_PATTERN.match(v) for v in physical["feed_materials"].values())
