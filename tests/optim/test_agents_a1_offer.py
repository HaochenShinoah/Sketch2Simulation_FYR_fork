"""A1's candidate list agrees with its check (amendment 159, 159.2). A slot whose base value lies
on the edge of the range that the check enforces for its kind is not offered to the model, and
A1's result names it with the reason. The message after a rejected try says, for each rejected
variable, that leaving it out of the search is allowed, and one general sentence of A1's
instruction text says the same. The check's two rules and the fallback stay as they were.

On the made-up base folders of ``test_agents_a1`` and ``test_agents_a1_note``: every name and
number here is made up and belongs to no case."""

from __future__ import annotations

import json
import math
import re

import pytest

from sketch2sim import llm
from sketch2sim.optim.agents import a1_slots, live_check
from sketch2sim.optim.agents import a1_variables as a1
from sketch2sim.optim.agents._harness import AgentContext
from sketch2sim.optim.hysys.com_facts import load_registry
from tests.optim import test_agents_a1 as ta
from tests.optim import test_agents_a1_note as tn
from tests.optim import test_agents_cards as tc
from tests.optim.agents_guard import (
    ScriptedModel,
    no_live_llm,  # noqa: F401
)
from tests.optim.test_agents_cards import tool_module  # noqa: F401 - K-S1's tool, or its stand-in

pytestmark = pytest.mark.usefixtures("no_live_llm")


# -- made-up base folders with a slot on an edge -----------------------------------------------


@pytest.fixture
def skeleton_inputs(tmp_path):
    """The skeleton path's made-up inputs of ``test_agents_a1``."""
    path = tmp_path / "skeleton.json"
    path.write_text(json.dumps(ta.skeleton()), encoding="utf-8")
    return a1.load_base_inputs(ta.write_base(tmp_path / "base"), path)


def note_values(split: float | None = None, recovery: float | None = None) -> list[dict]:
    """``test_agents_a1_note``'s values, with the tee's split of outlet 0 or the column's
    recovery goal at the given base value."""
    out = []
    for v in tn.VALUES:
        if split is not None and v["object_kind"] == "tee":
            v = {**v, "value": [split, 1.0 - split]}
        if recovery is not None and v["object_name"].endswith("Recovery") and v["member"] == "GoalValue":
            v = {**v, "value": recovery}
        out.append(v)
    return out


def note_inputs(tmp_path, **edges) -> a1.A1Inputs:
    return a1.load_base_inputs(tn.write_base(tmp_path / "base", values=note_values(**edges)))


def all_slots(inputs) -> list[a1.Slot]:
    slots, _ = a1_slots.slots_for(inputs, None, load_registry())
    return list(slots)


def answer_without(inputs, *left_out: str, cards: bool = False) -> dict:
    """``test_agents_a1_note``'s made-up answer for every slot except ``left_out``. With
    ``cards``, each variable names no card (a call with the cards on requires the field)."""
    answer = tn.answer_for([s for s in all_slots(inputs) if s.id not in left_out])
    if cards:
        for item in answer["variables"]:
            item["cards"] = []
    return answer


def propose(inputs, tmp_path, *script, **context):
    fake = ScriptedModel(*script)
    log_dir = tmp_path / "run" / "agents"
    result = a1.propose(inputs, AgentContext(log_dir=log_dir, call=fake, **context), reader=None)
    return result, fake, log_dir


def enum_of(schema: dict) -> list[str]:
    return schema["properties"]["variables"]["items"]["properties"]["id"]["enum"]


EDGES = [
    pytest.param({"split": 1.0}, "TEE-1_split", id="a split at its upper edge"),
    pytest.param({"split": 0.0}, "TEE-1_split", id="a split at its lower edge"),
    pytest.param({"recovery": 1.0}, "COL-1_Comp-A_Recovery", id="a recovery at its upper edge"),
]


# -- (a) the candidate list ---------------------------------------------------------------------


@pytest.mark.parametrize("edges, vid", EDGES)
def test_a_slot_on_an_edge_is_not_offered_and_an_answer_without_it_passes(tmp_path, edges, vid):
    inputs = note_inputs(tmp_path, **edges)
    slots = {s.id: s for s in all_slots(inputs)}
    result, fake, log_dir = propose(inputs, tmp_path, answer_without(inputs, vid))
    assert result.outcome.source == "llm" and result.outcome.tries == 1, result.outcome.errors
    # not in the candidate list: not among the schema's ids, in the prompt or among a1_input.json's variables
    schema = fake.calls[0]["json_schema"]
    assert sorted(enum_of(schema)) == sorted(i for i, s in slots.items() if not s.structural and i != vid)
    assert vid not in fake.calls[0]["user_prompt"]
    stored = json.loads((log_dir / a1.INPUT_FILE).read_text(encoding="utf-8"))
    assert vid not in [v["id"] for v in stored["variables"]]
    # A1's result names it with the reason, and names nothing else
    assert result.not_offered == (f"{vid}: {a1.not_offered_reason(slots[vid])}",)
    # the file from the model's answer has no entry for it, so the search leaves its base value
    assert vid not in [v["id"] for v in result.variables_json["variables"]]


@pytest.mark.parametrize("split", [0.5, 0.999999, 1e-6])
def test_a_slot_inside_its_range_is_offered_however_near_the_edge(tmp_path, split):
    offered, not_offered = a1.offered_slots(all_slots(note_inputs(tmp_path, split=split)))
    assert "TEE-1_split" in [s.id for s in offered] and not_offered == ()


def made_up_slot(quantity: str, base: float, unit: str = "-", kind: str = "continuous") -> a1.Slot:
    return a1.Slot(
        id="V-1", equipment="E-1", kind=kind, unit=unit, handle={}, write_kind=None, unit_kind="any",
        slot=quantity, quantity=quantity, held=False, base_value=base, base_source="made up",
    )


KINDS = [
    # (quantity, unit, base value, offered)
    ("split_fraction", "-", 1.0, False),
    ("split_fraction", "-", 0.0, False),
    ("split_fraction", "-", 1.25, False),  # beyond the edge
    ("split_fraction", "-", math.nextafter(1.0, 0.0), False),  # no number lies between it and the edge
    ("split_fraction", "-", 0.5, True),
    ("recovery", "-", 1.0, False),
    ("recovery", "-", 0.75, True),
    ("mole_fraction", "-", 0.0, False),
    ("pressure", "kPa", 0.0, False),
    ("pressure", "kPa", -5.0, False),
    ("pressure", "kPa", 250.0, True),
    ("flow", "kgmole/h", 0.0, False),
    ("volume", "m3", 0.0, False),
    ("feed_ratio", "mol/mol", 0.0, False),
    ("reflux_ratio", "-", 0.0, False),
    ("reflux_ratio", "-", 1.5, True),
    ("temperature", "C", a1.ABSOLUTE_ZERO_C, False),
    ("temperature", "C", 25.0, True),
    ("temperature", "K", 300.0, True),
    ("temperature_difference", "K", 0.0, True),  # a kind whose range the check does not bound
    ("pressure", "kPa", math.inf, False),  # no bounds contain a base value that is not finite
    ("temperature_difference", "K", math.nan, False),
]


def bounds_around(base: float):
    """Bounds that hold the base value strictly, from very tight to wide."""
    for width in (1e-12, 1e-9, 1e-6, 1e-3, 0.1, 1.0, 10.0, 1e3, 1e6):
        for lower, upper in ((base - width, base + width), (base - width, base + width / 7),
                             (base - width / 7, base + width)):
            if lower < base < upper:
                yield lower, upper


@pytest.mark.parametrize("quantity, unit, base, offered", KINDS)
def test_a_slot_is_offered_exactly_when_some_bounds_can_pass_the_check(quantity, unit, base, offered):
    slot = made_up_slot(quantity, base, unit)
    assert (a1.not_offered_reason(slot) is None) is offered
    passing = [b for b in bounds_around(base) if not a1._physical_problems(slot, *b)]
    assert bool(passing) is offered, passing[:3]


def test_a_structural_entry_is_never_left_out_of_the_list():
    stages = made_up_slot("stage_count", 12.0, "stages", kind="integer")
    assert a1.not_offered_reason(stages) is None
    offered, not_offered = a1.offered_slots([stages])
    assert offered == [stages] and not_offered == ()


def test_the_reason_names_the_kind_and_the_edge():
    reason = a1.not_offered_reason(made_up_slot("split_fraction", 1.0))
    assert reason == a1.NOT_OFFERED_REASON.format(quantity="split_fraction")
    assert "edge of the range that the check enforces" in reason


def test_a_base_whose_every_candidate_lies_on_an_edge_is_refused_before_any_call(tmp_path, capsys):
    operations = {"TEE-1": tn.OPERATIONS["TEE-1"]}
    values = [v for v in note_values(split=1.0) if v["object_kind"] == "tee"]
    folder = tn.write_base(tmp_path / "base", values=values, d0={**tn.D0, "structure_operations": operations})
    inputs = a1.load_base_inputs(folder)
    fake = ScriptedModel()
    log_dir = tmp_path / "run" / "agents"
    with pytest.raises(a1.A1InputError, match="no candidate slot is offered: TEE-1_split: not offered"):
        a1.propose(inputs, AgentContext(log_dir=log_dir, call=fake), reader=None)
    assert fake.calls == [] and not (log_dir / a1.INPUT_FILE).exists()
    # live_check's plan, with no call, names the same refusal
    code = live_check.main(["a1", "--run-folder", str(tmp_path / "plan"), "--base", str(folder)])
    plan = json.loads(capsys.readouterr().out)
    assert code == 0 and plan["refused"].startswith("A1InputError: no candidate slot is offered: TEE-1_split")


@pytest.mark.usefixtures("tool_module")
def test_with_the_cards_on_the_slot_is_neither_asked_about_nor_offered(tmp_path):
    inputs = note_inputs(tmp_path, split=1.0)
    tool = tc.CardStandIn(tc.A1_CARDS)
    answer = answer_without(inputs, "TEE-1_split", cards=True)
    result, fake, _ = propose(inputs, tmp_path, answer, cards=frozenset({"a1"}), handbook=tool)
    assert result.outcome.source == "llm" and result.outcome.tries == 1, result.outcome.errors
    ((agent, queries),) = tool.calls
    assert agent == "a1" and [tuple(q) for q in queries if tuple(q)[2] == "split_fraction"] == []
    schema = fake.calls[0]["json_schema"]
    assert "TEE-1_split" not in enum_of(schema) and "MU-T1" not in json.dumps(schema)  # nor the split's card
    assert a1.LEAVE_OUT_RULE in fake.calls[0]["system_prompt"]
    assert result.not_offered == (f"TEE-1_split: {a1.NOT_OFFERED_REASON.format(quantity='split_fraction')}",)


# -- (b) the message after a rejected try --------------------------------------------------------

VARIABLE_IDS = ("HX1_T", "FL1_P", "TEE1_split", "COL1_reflux", "COL1_P", "FEED_ratio")


@pytest.mark.parametrize(
    "change, rejected",
    [
        pytest.param(lambda a: ta._var(a, "HX1_T").update(lower=160.0), {"HX1_T"}, id="bounds without the base"),
        pytest.param(lambda a: ta._var(a, "TEE1_split").update(upper=1.0), {"TEE1_split"}, id="a split's upper at 1"),
        pytest.param(lambda a: ta._var(a, "FL1_P").update({"class": "heuristic"}), {"FL1_P"}, id="a class"),
        pytest.param(lambda a: a["variables"].pop(), {"FEED_ratio"}, id="no answer"),
        pytest.param(
            lambda a: [ta._var(a, v).update(upper=1.0) for v in ("FL1_P", "TEE1_split")],
            {"FL1_P", "TEE1_split"},
            id="two variables",
        ),
        pytest.param(lambda a: ta._var(a, "COL1_P").update(keep=True, opposed_by=["capex_MUSD"]), {"COL1_P"},
                     id="a held variable kept"),
        pytest.param(lambda a: ta._var(a, "FL1_P").update(opposed_by=["HX1_T"]), {"FL1_P"},
                     id="another variable named inside a problem"),
        pytest.param(lambda a: a["structural"][0].update(lower=25), set(), id="a structural entry"),
        pytest.param(lambda a: [v.update(keep=False, opposed_by=[]) for v in a["variables"]], set(), id="none kept"),
    ],
)
def test_the_message_after_a_rejected_try_says_for_each_rejected_variable_that_leaving_it_out_is_allowed(
    skeleton_inputs, tmp_path, change, rejected
):
    result, fake, _ = ta.run(skeleton_inputs, tmp_path, ta._with(change), ta.good_answer())
    assert result.outcome.source == "llm" and result.outcome.tries == 2
    message = fake.calls[1]["user_prompt"]
    for vid in VARIABLE_IDS:
        assert message.count(a1.LEAVE_OUT_LINE.format(id=vid)) == (1 if vid in rejected else 0), vid
    assert a1.LEAVE_OUT_LINE.format(id="COL1_N") not in message  # a structural entry is held anyway
    # the lines end the try's problems, one per rejected variable, in the record as in the message
    first = list(result.outcome.errors[0])
    lines = [a1.LEAVE_OUT_LINE.format(id=v) for v in VARIABLE_IDS if v in rejected]
    assert first[len(first) - len(lines):] == lines and not set(lines) & set(first[: len(first) - len(lines)])


def test_the_line_says_that_leaving_the_variable_out_is_allowed_and_how():
    line = a1.LEAVE_OUT_LINE.format(id="V-1")
    assert line.startswith("V-1: leaving V-1 out of the search is allowed")
    assert "keep false" in line and "base value" in line and line.endswith("pass the other checks")


@pytest.mark.parametrize(
    "change, expected",
    [
        (lambda a: ta._var(a, "HX1_T").update(lower=160.0),
         "HX1_T: the bounds [160, 250] must contain the base value 150 strictly (lower < base < upper)"),
        (lambda a: ta._var(a, "TEE1_split").update(upper=1.0), "TEE1_split: a split_fraction stays strictly between 0 and 1"),
        (lambda a: ta._var(a, "FL1_P").update(lower=-5.0), "FL1_P: a pressure stays above 0 (lower -5)"),
    ],
)
def test_the_check_s_two_rules_and_their_messages_stay_as_published(skeleton_inputs, tmp_path, change, expected):
    result, fake, _ = ta.run(skeleton_inputs, tmp_path, ta._with(change), ta.good_answer())
    assert result.outcome.tries == 2 and f"- {expected}\n" in fake.calls[1]["user_prompt"]


# -- (c) one general sentence of the instruction text --------------------------------------------


def test_one_general_sentence_of_the_instruction_text_says_the_same_rule():
    assert a1.SYSTEM_PROMPT.count(a1.LEAVE_OUT_RULE) == 1
    assert a1.LEAVE_OUT_RULE.startswith("Leaving a variable out of the search is allowed")
    assert "keep false" in a1.LEAVE_OUT_RULE and a1.LEAVE_OUT_RULE.endswith(".")
    assert a1.LEAVE_OUT_RULE.count(". ") == 0  # one sentence


def test_the_three_texts_name_no_case_no_unit_tag_and_no_number():
    """Rule 21: the reason, the line and the sentence are general."""
    for text in (a1.NOT_OFFERED_REASON, a1.LEAVE_OUT_LINE, a1.LEAVE_OUT_RULE):
        assert not re.search(r"\d", text), text
        assert not re.search(r"\b[A-Z]{1,3}-[A-Z0-9]", text), text


# -- the fallback stays as it was ----------------------------------------------------------------


def test_the_fallback_is_as_before_and_holds_a_slot_that_is_not_offered(tmp_path):
    """A pin of today's fallback, true before the change and after it: the fallback reads every
    slot, so its file holds the slot on the edge, held at its base value with the held bounds."""
    inputs = note_inputs(tmp_path, split=1.0)
    errors = [llm.LLMError("made up"), llm.LLMError("made up"), llm.LLMError("made up")]
    result, _, _ = propose(inputs, tmp_path, *errors)
    assert result.outcome.source == "fallback" and result.outcome.fallback_reason == "llm_error"
    expected, held = a1.fallback_file(inputs, all_slots(inputs), a1.load_handbook(), load_registry())
    assert result.variables_json == expected and result.held_by_fallback == held
    entry = next(v for v in result.variables_json["variables"] if v["id"] == "TEE-1_split")
    lower, upper = a1.held_bounds(1.0)
    assert (entry["lower"], entry["initial"], entry["upper"]) == (lower, 1.0, upper)
    assert entry["opposed_by"] == [] and entry["provenance"] == a1.FALLBACK_PROVENANCE
    assert "TEE-1_split" in result.held_by_fallback


# -- live_check shows what was not offered ---------------------------------------------------------


def test_live_check_names_what_was_not_offered(tmp_path, capsys):
    base = tn.write_base(tmp_path / "base", values=note_values(split=1.0))
    code = live_check.main(["a1", "--run-folder", str(tmp_path / "plan"), "--base", str(base)])
    plan = json.loads(capsys.readouterr().out)
    assert code == 0 and plan["not_offered"] == [
        f"TEE-1_split: {a1.NOT_OFFERED_REASON.format(quantity='split_fraction')}"
    ]
    assert "refused" not in plan and not re.search(r"\d", plan["not_offered"][0].partition(": ")[2])
    inputs = a1.load_base_inputs(base)
    code = live_check.main(
        ["a1", "--live", "--run-folder", str(tmp_path / "live"), "--base", str(base)],
        call=ScriptedModel(answer_without(inputs, "TEE-1_split")),
    )
    report = json.loads(capsys.readouterr().out)
    assert code == 0 and report["source"] == "llm" and report["not_offered"] == 1
