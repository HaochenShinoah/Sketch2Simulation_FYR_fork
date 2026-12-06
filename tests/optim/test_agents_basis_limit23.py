"""Limit 23 of STRUCTURE.md, section 11, the other way of amendment 27, 27.3, item 4
(amendment 199, 199.1, item 2, and 199.4): a column's stage count that the USER gives is
taken as given. "The user gives" is the sheet's own entry of the column (origin ``answer``)
or an entry under ``answers_to_questions`` with the question's id (origin ``user_added``).
Such a count is refused only where its tray section, after the conversion, holds fewer than
2 trays: the named stop ``stage_range``, with its question. The basis agent's OWN count keeps
the range.

On the made-up drawing and the stand-in seam of ``test_agents_basis.py``: the stand-in range
is 5 to 60, and the stand-in conversion gives a theoretical count n a tray section of n - 2
trays, or n - 3 behind a partial condenser; a count on the trays basis is not converted. Every
number here comes from that stand-in range and conversion, not from a case."""

from __future__ import annotations

import json

import pytest

from sketch2sim.optim.agents import basis_agent as ba
from sketch2sim.optim.agents._harness import AgentContext
from tests.optim.agents_guard import (
    ScriptedModel,
    no_live_llm,  # noqa: F401
)
from tests.optim.test_agents_basis import (
    GOOD,
    answers,
    entry,
    make_folder,
    refused_then_accepted,
    run,
    standin_seam,
    with_,
    write_sheet,
)

pytestmark = pytest.mark.usefixtures("no_live_llm")

QUESTION = "basis.column.CO1.stages"
COUNTED = {"trays": "the tray section's count", "theoretical": "theoretical stages"}
WITHOUT_COLUMN = {k: v for k, v in GOOD.items() if k != "column"}


def feed(stage, reason="near the top"):
    """The agent's answer for the column when the sheet gives its stage count: the feed stage."""
    return with_(GOOD, column={"unit_id": "CO1", "feed_stage": stage, "reason": reason})


def count_entry(id_, quantity, value, stage_basis=None):
    more = {} if stage_basis is None else {"stage_basis": stage_basis}
    return entry(id_, quantity, value, {"kind": "column", "label": "Still"}, **more)


def column_sheet(stages="not given", feed_stage="not given", *, stage_basis=None, added=None, added_basis=None):
    """A sheet whose column gives ``stages`` and ``feed_stage`` (or "not given"), each on
    ``stage_basis`` when given, with the user's answer ``added`` to the question of the
    column's stage count (on ``added_basis``), or none."""
    column = {
        "label": "Still",
        "stages": stages if stages == "not given" else count_entry("a31", "stage_count", stages, stage_basis),
        "feed_stage": feed_stage if feed_stage == "not given" else count_entry("a32", "feed_stage", feed_stage, stage_basis),
        "condenser_type": "not given",
    }
    changes = {"columns": [column]}
    if added is not None:
        answer = count_entry("a40", "stage_count", added, added_basis)
        changes["answers_to_questions"] = [{"id": QUESTION, "answer": answer}]
    return answers(**changes)


def block_of(result):
    assert result.exit_code == 0 and result.stop is None, result
    return json.loads(result.path.read_text(encoding="utf-8"))


def choices_of(block):
    return {c["what"]: c for c in block["choices"]}


def stop_of(tmp_path, sheet, seam=None):
    """The stage on ``sheet`` with no scripted answer: it must stop before any call."""
    folder = make_folder(tmp_path)
    a, r = write_sheet(tmp_path, sheet)
    fake = ScriptedModel()
    result = ba.run_basis(
        folder, a, r, ctx=AgentContext(log_dir=folder / "agents", call=fake), seam=seam or standin_seam()[0]
    )
    assert fake.calls == []
    assert (result.exit_code, result.stop, result.outcome) == (6, "stage_range", None)
    assert result.path.name == "questions.json"
    assert not (result.path.parent / "basis_block.json").exists()
    record = json.loads(result.path.read_text(encoding="utf-8"))
    assert (record["stop"], record["call_id"], record["fallback_reason"]) == ("stage_range", None, None)
    return record


# -- a count that the user gives outside the range is copied as given -------------------------


OUTSIDE = [  # (count, the entry's stage_basis, the tray section by the stand-in conversion)
    pytest.param(75, None, "trays", 75, id="above, trays (no stage_basis)"),
    pytest.param(75, "theoretical", "theoretical", 73, id="above, theoretical"),
    pytest.param(3, None, "trays", 3, id="below, trays (no stage_basis)"),
    pytest.param(4, "theoretical", "theoretical", 2, id="below, theoretical"),
]


@pytest.mark.parametrize("count, stage_basis, basis, trays", OUTSIDE)
def test_a_sheet_count_outside_the_range_is_copied_as_given(tmp_path, count, stage_basis, basis, trays):
    folder, fake, result = run(tmp_path, feed(2), sheet=column_sheet(count, stage_basis=stage_basis))
    block = block_of(result)
    column = block["columns"]["CO1"]
    assert (column["stages"], column["stages_basis"], column["hysys_stages"]) == (count, basis, trays)
    choice = choices_of(block)["column.CO1.stages"]
    assert (choice["value"], choice["source"], choice["call_id"]) == (count, "answer", None)
    assert choice["reason"] == "given by the sheet (answers.json, entry a31)"
    prompt = fake.calls[0]["user_prompt"]
    assert f"The sheet gives stages = {count} ({COUNTED[basis]})" in prompt
    assert "from 5 to 60" not in prompt  # 199.4 (e): no range that the copied count breaks
    assert f"Number of stages of a column: not asked; the sheet gives {count} ({COUNTED[basis]}), taken as given." in prompt


@pytest.mark.parametrize("count, stage_basis, basis, trays", OUTSIDE)
def test_an_added_answer_outside_the_range_is_copied_as_given(tmp_path, count, stage_basis, basis, trays):
    sheet = column_sheet(added=count, added_basis=stage_basis)
    folder, fake, result = run(tmp_path, feed(2), sheet=sheet)
    block = block_of(result)
    column = block["columns"]["CO1"]
    assert (column["stages"], column["stages_basis"], column["hysys_stages"]) == (count, basis, trays)
    choice = choices_of(block)["column.CO1.stages"]
    assert (choice["value"], choice["source"], choice["call_id"]) == (count, "user_added", None)
    assert choice["reason"] == f"added by the user after a stop (answers_to_questions, {QUESTION})"
    assert "from 5 to 60" not in fake.calls[0]["user_prompt"]


def test_an_added_answer_replaces_a_sheet_count_that_the_rule_refuses(tmp_path):
    folder, fake, result = run(tmp_path, feed(30), sheet=column_sheet(1, added=75))
    block = block_of(result)
    assert (block["columns"]["CO1"]["stages"], block["columns"]["CO1"]["hysys_stages"]) == (75, 75)
    choice = choices_of(block)["column.CO1.stages"]
    assert (choice["value"], choice["source"], choice["call_id"]) == (75, "user_added", None)
    assert "stage_range" in choice["reason"] and "fewer than 2 trays" in choice["reason"]


def test_a_sheet_count_outside_the_range_that_the_rule_takes_wins_over_an_added_answer(tmp_path):
    folder, fake, result = run(tmp_path, feed(2), sheet=column_sheet(3, added=24))
    block = block_of(result)
    assert block["columns"]["CO1"]["stages"] == 3
    assert choices_of(block)["column.CO1.stages"]["source"] == "answer"


# -- the edge of the rule: the least count that is taken, and the one below it -----------------


EDGE = [  # (stage_basis, partial condenser, the least count whose tray section holds 2 trays)
    pytest.param("trays", False, 2, id="trays, total"),
    pytest.param("trays", True, 2, id="trays, partial"),
    pytest.param("theoretical", False, 4, id="theoretical, total"),
    pytest.param("theoretical", True, 5, id="theoretical, partial"),
]


@pytest.mark.parametrize("stage_basis, partial, least", EDGE)
def test_the_least_count_that_the_rule_takes(tmp_path, stage_basis, partial, least):
    sheet = column_sheet(least, 1, stage_basis=stage_basis)
    folder, fake, result = run(tmp_path, WITHOUT_COLUMN, sheet=sheet, seam=standin_seam(partial=partial)[0])
    block = block_of(result)
    column = block["columns"]["CO1"]
    assert (column["stages"], column["feed_stage"], column["stages_basis"]) == (least, 1, stage_basis)
    assert (column["hysys_stages"], column["hysys_feed_stage"]) == (2, 1)
    assert {c["source"] for what, c in choices_of(block).items() if what.startswith("column.")} == {"answer"}


@pytest.mark.parametrize("stage_basis, partial, least", EDGE)
def test_the_count_one_below_is_the_named_stop_with_its_question(tmp_path, stage_basis, partial, least):
    count = least - 1
    record = stop_of(tmp_path, column_sheet(count, 1, stage_basis=stage_basis), standin_seam(partial=partial)[0])
    message = record["message"]
    assert f"the sheet's {count} stages of the column 'CO1' ({COUNTED[stage_basis]}) give a tray section of 1 tray;" in message
    assert "a stage count that the user gives must give at least 2 trays" in message
    assert "5 to 60" not in message
    (question,) = record["questions"]
    assert question["id"] == QUESTION
    assert (question["about"], question["quantity"], question["candidates"]) == ("CO1", "stage_count", [])
    assert question["asked"] == (
        f"the column's stage count ({COUNTED[stage_basis]}), giving a tray section of at least 2 trays:"
        f" the sheet's {count} gives 1"
    )
    assert record["inputs"]["answers_sha256"]


def test_an_added_answer_below_the_edge_is_the_named_stop_too(tmp_path):
    record = stop_of(tmp_path, column_sheet(1, added=1))
    assert "the added answer's 1 stages of the column 'CO1' (the tray section's count) give a tray section of 1 tray;" in record["message"]
    (question,) = record["questions"]
    assert question["id"] == QUESTION and question["asked"].endswith("the added answer's 1 gives 1")
    record = stop_of(tmp_path / "alone", column_sheet(added=1))
    assert "the added answer's 1 stages" in record["message"]


# -- a count outside the range with its feed stage given, or left to the agent ----------------


@pytest.mark.parametrize("count, feed_stage", [(75, 40), (3, 2)], ids=["above", "below"])
def test_a_count_outside_the_range_with_its_feed_stage_given(tmp_path, count, feed_stage):
    folder, fake, result = run(tmp_path, WITHOUT_COLUMN, sheet=column_sheet(count, feed_stage))
    assert "column" not in fake.calls[0]["json_schema"]["properties"]
    block = block_of(result)
    column = block["columns"]["CO1"]
    assert (column["stages"], column["feed_stage"]) == (count, feed_stage)
    assert (column["hysys_stages"], column["hysys_feed_stage"]) == (count, feed_stage)


@pytest.mark.parametrize("count, feed_stage", [(75, 30), (3, 2)], ids=["above", "below"])
def test_a_count_outside_the_range_with_its_feed_stage_left_to_the_agent(tmp_path, count, feed_stage):
    folder, fake, result = run(tmp_path, feed(feed_stage), sheet=column_sheet(count))
    column_schema = fake.calls[0]["json_schema"]["properties"]["column"]
    assert set(column_schema["properties"]) == {"unit_id", "feed_stage", "reason"}
    block = block_of(result)
    column = block["columns"]["CO1"]
    assert (column["hysys_stages"], column["hysys_feed_stage"]) == (count, feed_stage)
    by_what = choices_of(block)
    assert by_what["column.CO1.stages"]["source"] == "answer"
    assert by_what["column.CO1.feed_stage"]["source"] == "llm"
    assert "from 5 to 60" not in fake.calls[0]["user_prompt"]


def test_a_feed_stage_above_a_count_outside_the_range_stays_a_refused_input(tmp_path):
    folder = make_folder(tmp_path)
    a, r = write_sheet(tmp_path, column_sheet(3, 4))
    fake = ScriptedModel()
    with pytest.raises(ba.BasisInputError, match="feed stage 4 of the column 'CO1' lies above its 3 stages"):
        ba.run_basis(folder, a, r, ctx=AgentContext(log_dir=folder / "agents", call=fake), seam=standin_seam()[0])
    assert fake.calls == []


# -- the agent's own count keeps the range ----------------------------------------------------


@pytest.mark.parametrize("stages, feed_stage", [(61, 30), (4, 2)], ids=["above", "below"])
def test_the_agents_own_count_outside_the_range_is_still_a_refused_try(tmp_path, stages, feed_stage):
    bad = with_(GOOD, column={**GOOD["column"], "stages": stages, "feed_stage": feed_stage})
    refused_then_accepted(tmp_path, bad, f"{stages} stages lie outside the range 5 to 60")


# -- a count inside the range gives the record of the tag -------------------------------------


INSIDE = [
    pytest.param(
        None,
        {"stages": 24, "feed_stage": 11, "stages_basis": "trays", "hysys_stages": 24, "hysys_feed_stage": 11},
        id="trays",
    ),
    pytest.param(
        "theoretical",
        {"stages": 24, "feed_stage": 11, "stages_basis": "theoretical", "hysys_stages": 22, "hysys_feed_stage": 10},
        id="theoretical",
    ),
]


@pytest.mark.parametrize("stage_basis, written", INSIDE)
def test_a_count_inside_the_range_gives_the_record_of_the_tag(tmp_path, stage_basis, written):
    folder, fake, result = run(tmp_path, feed(11, "near the middle"), sheet=column_sheet(24, stage_basis=stage_basis))
    block = block_of(result)
    given = "given by the sheet (answers.json, entry a31)"
    assert block["columns"]["CO1"] == {**written, "reason": f"near the middle; {given}"}
    by_what = choices_of(block)
    assert {k: by_what["column.CO1.stages"][k] for k in ("value", "reason", "source", "call_id")} == {
        "value": 24,
        "reason": given,
        "source": "answer",
        "call_id": None,
    }
    assert {k: by_what["column.CO1.feed_stage"][k] for k in ("value", "reason", "source")} == {
        "value": 11,
        "reason": "near the middle",
        "source": "llm",
    }
    assert {k: by_what["column.CO1.stages_basis"][k] for k in ("value", "reason", "source")} == {
        "value": written["stages_basis"],
        "reason": "near the middle",
        "source": "answer",
    }
    prompt = fake.calls[0]["user_prompt"]
    assert "\nNumber of stages of a column: from 5 to 60.\n" in prompt
    assert "taken as given" not in prompt
