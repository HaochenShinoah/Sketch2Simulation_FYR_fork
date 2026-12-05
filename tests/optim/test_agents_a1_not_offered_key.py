"""A1's record names each slot that its candidate list leaves out (amendment 164, 164.4, item 2).

``a1_input.json`` gets the key ``not_offered`` only when the candidate list of amendment 159
leaves a slot out: one entry per slot left out, in the slots' order, with its ``id``,
``equipment``, ``quantity``, ``unit``, ``base_value`` and ``reason``. The prompt is not built from
it, so the model is shown what it was shown before, and a base with nothing left out writes the
bytes that it wrote before (the pins ``A1_INPUT_OFF_SHA256`` of ``test_agents_cards``).

On the made-up base folders of ``test_agents_a1_note``, through the helpers of
``test_agents_a1_offer``: every name and number here is made up and belongs to no case."""

from __future__ import annotations

import dataclasses
import json

import pytest

from sketch2sim.optim.agents import a1_variables as a1
from sketch2sim.optim.agents._harness import CARD_INPUT_KEYS
from tests.optim import test_agents_a1_offer as to
from tests.optim import test_agents_cards as tc
from tests.optim.agents_guard import no_live_llm  # noqa: F401
from tests.optim.test_agents_cards import tool_module  # noqa: F401 - K-S1's tool, or its stand-in

pytestmark = pytest.mark.usefixtures("no_live_llm")

FIELDS = ["id", "equipment", "quantity", "unit", "base_value", "reason"]
"""The fields of an entry, in their order (164.4, item 2)."""


def stored(log_dir) -> dict:
    return json.loads((log_dir / a1.INPUT_FILE).read_text(encoding="utf-8"))


def entry_of(slot: a1.Slot) -> dict:
    """The entry that the record should hold for ``slot``, built here from the slot itself."""
    return {
        "id": slot.id,
        "equipment": slot.equipment,
        "quantity": slot.quantity,
        "unit": slot.unit,
        "base_value": slot.base_value,
        "reason": a1.NOT_OFFERED_REASON.format(quantity=slot.quantity),
    }


def keys_of(value) -> set[str]:
    """Every key of a JSON value, at any depth."""
    if isinstance(value, dict):
        return set(value) | {k for v in value.values() for k in keys_of(v)}
    if isinstance(value, list):
        return {k for v in value for k in keys_of(v)}
    return set()


@pytest.mark.parametrize("edges, vid", to.EDGES)
def test_a1_input_names_the_slot_left_out_with_its_six_fields(tmp_path, edges, vid):
    inputs = to.note_inputs(tmp_path, **edges)
    slots = {s.id: s for s in to.all_slots(inputs)}
    result, _, log_dir = to.propose(inputs, tmp_path, to.answer_without(inputs, vid))
    assert result.outcome.source == "llm" and result.outcome.tries == 1, result.outcome.errors
    data = stored(log_dir)
    assert data[a1.NOT_OFFERED_KEY] == [entry_of(slots[vid])]
    assert [list(entry) for entry in data[a1.NOT_OFFERED_KEY]] == [FIELDS]
    # the same slots and reasons as A1's result names
    assert [f"{e['id']}: {e['reason']}" for e in data[a1.NOT_OFFERED_KEY]] == list(result.not_offered)
    # the candidate list is as amendment 159 has it: the slot is not among the variables
    assert vid not in [v["id"] for v in data["variables"]]


def test_two_slots_left_out_are_named_in_the_slots_order(tmp_path):
    inputs = to.note_inputs(tmp_path, split=1.0, recovery=1.0)
    left_out = ("TEE-1_split", "COL-1_Comp-A_Recovery")
    order = [s.id for s in to.all_slots(inputs) if s.id in left_out]
    result, _, log_dir = to.propose(inputs, tmp_path, to.answer_without(inputs, *left_out))
    assert result.outcome.source == "llm" and result.outcome.tries == 1, result.outcome.errors
    assert len(order) == 2 and [e["id"] for e in stored(log_dir)[a1.NOT_OFFERED_KEY]] == order


@pytest.mark.parametrize("edges", [{}, {"split": 0.5}], ids=["as written", "a split inside"])
def test_the_key_is_absent_when_nothing_is_left_out(tmp_path, edges):
    inputs = to.note_inputs(tmp_path, **edges)
    result, _, log_dir = to.propose(inputs, tmp_path, to.answer_without(inputs))
    assert result.outcome.source == "llm" and result.not_offered == (), result.outcome.errors
    assert a1.NOT_OFFERED_KEY not in stored(log_dir)


@pytest.mark.parametrize("edges, vid", to.EDGES)
def test_the_prompt_is_not_built_from_the_key(tmp_path, edges, vid):
    inputs = to.note_inputs(tmp_path, **edges)
    _, fake, log_dir = to.propose(inputs, tmp_path, to.answer_without(inputs, vid))
    data = stored(log_dir)
    assert a1.NOT_OFFERED_KEY in data
    call = fake.calls[0]
    assert call["user_prompt"] == a1.build_user_prompt({k: v for k, v in data.items() if k != a1.NOT_OFFERED_KEY})
    for text in (call["system_prompt"], call["user_prompt"], json.dumps(call["json_schema"])):
        assert a1.NOT_OFFERED_KEY not in text and vid not in text


@pytest.mark.usefixtures("tool_module")
def test_with_the_cards_on_the_key_stands_beside_the_card_keys(tmp_path):
    inputs = to.note_inputs(tmp_path, split=1.0)
    tool = tc.CardStandIn(tc.A1_CARDS)
    answer = to.answer_without(inputs, "TEE-1_split", cards=True)
    result, fake, log_dir = to.propose(inputs, tmp_path, answer, cards=frozenset({"a1"}), handbook=tool)
    assert result.outcome.source == "llm" and result.outcome.tries == 1, result.outcome.errors
    data = stored(log_dir)
    split = next(s for s in to.all_slots(inputs) if s.id == "TEE-1_split")
    assert data[a1.NOT_OFFERED_KEY] == [entry_of(split)]
    assert set(CARD_INPUT_KEYS) <= set(data)
    prompt = fake.calls[0]["user_prompt"]
    assert a1.NOT_OFFERED_KEY not in prompt and "TEE-1_split" not in prompt


def test_no_field_of_an_entry_is_a_key_that_a1_refuses(tmp_path):
    inputs = to.note_inputs(tmp_path, split=1.0)
    _, _, log_dir = to.propose(inputs, tmp_path, to.answer_without(inputs, "TEE-1_split"))
    fields = keys_of(stored(log_dir)[a1.NOT_OFFERED_KEY])
    assert fields == set(FIELDS) and not fields & set(a1.DROPPED_FROM_SKELETON)


def test_the_record_check_finds_no_forbidden_key_in_the_record(tmp_path):
    """``record_check`` (A-S1's, in a build) fails an ``a1_input.json`` with any key that it
    forbids, at any depth; the record with ``not_offered`` holds none of them."""
    record_check = pytest.importorskip("sketch2sim.optim.record_check")
    inputs = to.note_inputs(tmp_path, split=1.0)
    _, _, log_dir = to.propose(inputs, tmp_path, to.answer_without(inputs, "TEE-1_split"))
    data = stored(log_dir)
    assert a1.NOT_OFFERED_KEY in data and not keys_of(data) & set(record_check.A1_FORBIDDEN_KEYS)


def test_the_entries_are_the_slots_that_the_candidate_list_leaves_out():
    """:func:`a1_variables.not_offered_entries` on made-up slots: one entry per slot left out, in
    the slots' order; none for a slot offered, and none for a structural entry, which is never
    left out (its base value here could pass no check)."""
    low = dataclasses.replace(to.made_up_slot("split_fraction", 0.0), id="V-0")
    inside = dataclasses.replace(to.made_up_slot("split_fraction", 0.5), id="V-2")
    edge = to.made_up_slot("split_fraction", 1.0)
    stages = dataclasses.replace(to.made_up_slot("stage_count", 0.0, "stages", kind="integer"), id="N-1")
    entries = a1.not_offered_entries([edge, inside, stages, low])
    assert entries == [entry_of(edge), entry_of(low)] and [list(e) for e in entries] == [FIELDS, FIELDS]
    assert [f"{e['id']}: {e['reason']}" for e in entries] == list(a1.offered_slots([edge, inside, stages, low])[1])
