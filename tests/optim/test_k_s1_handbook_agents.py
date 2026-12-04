"""Stand-in tests of what each wired agent calls (stream K-S1, task 3; briefs/HANDBOOK_RAG_2026-12-04.md,
section 5; amendment 121, section 4, items 2 and 3): basis_cards, reviewer_cards, a1_cards and builder_cards.

The cards are the module's made-up stand-in cards, which name no process, no product and no species;
no service is called and no file is written, except where a test runs the tool over made-up files in
its own temporary folder with the stand-in embedder."""

from __future__ import annotations

import json
import types

import pytest

from sketch2sim.optim.agents import handbook as hb

ALL_QUERIES = {
    "basis": lambda ctx: hb.basis_cards(ctx, package=True, stages=True, feed_stage=True, column_type="distillation"),
    "reviewer": lambda ctx: hb.reviewer_cards(ctx, ["distillation", "heaterop"]),
    "a1": lambda ctx: hb.a1_cards(ctx, [("heater", "heaterop", "outlet_temperature")], ["SI-05"]),
    "builder": lambda ctx: hb.builder_cards(ctx, [("distillation", "start_reflux_ratio"), ("heaterop", "outlet_temperature")]),
}


def context(*names, handbook=None, log_dir=None):
    return types.SimpleNamespace(
        log_dir=log_dir, live=False, cards=frozenset(names), handbook=handbook if handbook is not None else hb.stand_in()
    )


@pytest.mark.parametrize("agent", hb.AGENTS)
def test_an_agent_that_is_off_gets_none_and_nothing_is_called(agent):
    others = [name for name in hb.AGENTS if name != agent]
    for ctx in (context(), context(*others)):
        assert ALL_QUERIES[agent](ctx) is None
        assert ctx.handbook.calls == []
    assert ALL_QUERIES[agent](types.SimpleNamespace(log_dir=None)) is None  # a context with no switch


def test_basis_cards():
    ctx = context("basis")
    got = ALL_QUERIES["basis"](ctx)
    assert got.agent == "basis" and got.error is None
    assert got.ids == ("SI-01", "SI-02", "SI-03")
    assert dict(got.fields) == {"package": ("SI-01",), "column": ("SI-02", "SI-03")}
    assert got.schema("package") == {"type": "array", "items": {"type": "string", "enum": ["SI-01"]}}
    assert got.schema("column") == {"type": "array", "items": {"type": "string", "enum": ["SI-02", "SI-03"]}}
    assert got.block.splitlines()[0] == hb.BLOCK_HEADING and got.block.splitlines()[-1] == hb.BLOCK_END
    assert got.record == {
        "seqs": [1, 2, 3],
        "ids": ["SI-01", "SI-02", "SI-03"],
        "mode": "exact_only",
        "card_file_sha256": ctx.handbook.digest,
        "embedding_model": None,
    }
    assert got.inputs == {"handbook_cards_sha256": ctx.handbook.digest, "handbook_embedding_model": None}
    (call,) = ctx.handbook.calls
    assert call == ("basis", (hb.CardQuery("any", None, "property_package"),
                              hb.CardQuery("column", "distillation", "stage_count"),
                              hb.CardQuery("column", "distillation", "feed_stage")))
    json.dumps(got.record)


def test_basis_cards_of_the_parts_that_are_asked():
    got = hb.basis_cards(context("basis"), package=False, stages=True, feed_stage=False, column_type="distillation")
    assert dict(got.fields) == {"package": (), "column": ("SI-02",)}
    assert got.schema("package") is None and got.schema("column") is not None
    none_asked = hb.basis_cards(context("basis"), package=False, stages=False, feed_stage=False, column_type=None)
    assert none_asked.block == "" and none_asked.ids == () and none_asked.schema() is None


def test_reviewer_cards():
    got = ALL_QUERIES["reviewer"](context("reviewer"))
    assert got.ids == ("SI-01", "SI-02", "SI-03", "SI-04", "SI-06", "SI-07", "SI-05")
    assert got.numbers == (2.0, 0.4, 0.6, 1.1, 1.6, 10.0, 0.7, 300.0)
    assert dict(got.fields) == {}
    assert got.schema() == {"type": "array", "items": {"type": "string", "enum": list(got.ids)}}


def test_a1_cards_keep_the_rows_shown_out_of_the_related_block():
    got = ALL_QUERIES["a1"](context("a1"))
    assert got.ids == ("SI-05", "SI-06")  # the enum: the row shown and the related card
    assert dict(got.fields) == {"related": ("SI-06",)}
    lines = got.block.splitlines()
    assert lines[0] == hb.RELATED_HEADING and lines[-1] == hb.BLOCK_END and len(lines) == 3
    assert json.loads(lines[1])["card_id"] == "SI-06"
    assert got.numbers == (10.0,)  # the numbers of the block's cards only
    every_row = hb.a1_cards(context("a1"), [("heater", "heaterop", "outlet_temperature")], ["SI-05", "SI-06"])
    assert every_row.block == "" and every_row.ids == ("SI-05", "SI-06") and every_row.numbers == ()


def test_a1_cards_form_one_query_per_pair_of_kind_and_slot():
    ctx = context("a1")
    hb.a1_cards(ctx, [("heater", "heaterop", "outlet_temperature"), ("heater", "heaterop", "outlet_temperature")], [])
    assert ctx.handbook.calls == [("a1", (hb.CardQuery("heater", "heaterop", "outlet_temperature"),))]


def test_builder_cards():
    ctx = context("builder")
    got = ALL_QUERIES["builder"](ctx)
    assert got.ids == ("SI-04", "SI-05", "SI-06")
    assert ctx.handbook.calls == [("builder", (hb.CardQuery(None, "distillation", "start_reflux_ratio"),
                                               hb.CardQuery(None, "heaterop", "outlet_temperature")))]
    assert got.record["seqs"] == [1, 2]


def raising(error):
    def handbook(ctx, agent, queries):
        raise error

    return handbook


def no_attributes(ctx, agent, queries):
    return object()


@pytest.mark.parametrize("agent", hb.AGENTS)
@pytest.mark.parametrize(
    ("handbook", "name"),
    [(raising(RuntimeError("a made-up failure")), "RuntimeError"), (raising(KeyError("x")), "KeyError"), (no_attributes, "AttributeError")],
)
def test_a_retrieval_that_fails_gives_no_block_and_names_the_error(agent, handbook, name):
    got = ALL_QUERIES[agent](context(agent, handbook=handbook))
    assert got.error == name and got.record == {"error": name}
    assert got.block == "" and got.ids == () and got.numbers == () and got.retrieval is None
    assert got.schema() is None and got.schema("package") is None
    assert got.inputs == {"handbook_cards_sha256": None, "handbook_embedding_model": None}


def test_failed_cards_takes_a_class_name():
    assert hb.failed_cards("basis", "ModuleNotFoundError").record == {"error": "ModuleNotFoundError"}


def test_without_a_handbook_callable_the_tool_itself_is_called(monkeypatch):
    stand_in = hb.stand_in()
    monkeypatch.setattr(hb, "retrieve", stand_in)
    ctx = types.SimpleNamespace(log_dir=None, live=False, cards=frozenset({"builder"}), handbook=None)
    got = hb.builder_cards(ctx, [("heaterop", "outlet_temperature")])
    assert got.ids == ("SI-05", "SI-06") and stand_in.calls == [("builder", (hb.CardQuery(None, "heaterop", "outlet_temperature"),))]


def test_through_the_tool_over_made_up_files(tmp_path, monkeypatch):
    from sketch2sim import llm

    monkeypatch.setattr(llm, "embed_texts", lambda *a, **k: pytest.fail("the fork's embed_texts was called"))
    files = hb.write_fixture_files(tmp_path / "files")
    tool = hb.HandbookTool(
        cards_csv=files[0], sources_csv=files[1], left_out_csv=files[2],
        embedder=hb.StandInEmbedder(), model="stand-in-embedding", pin_keeper=lambda log_dir, model: None,
    )
    ctx = context("a1", handbook=tool, log_dir=tmp_path / "run" / "agents")
    got = hb.a1_cards(ctx, [("heater", "heaterop", "outlet_temperature")], ["SI-05"])
    assert got.ids == ("SI-05", "SI-06", "SI-08", "SI-09", "SI-01")
    assert dict(got.fields) == {"related": ("SI-06", "SI-08", "SI-09", "SI-01")}
    assert got.record["mode"] == "embedding" and got.record["seqs"] == [1]
    assert got.inputs["handbook_embedding_model"] == "stand-in-embedding"
    assert "stand-in list" not in got.block and "stand-in (no book)" not in got.block


def test_with_cards_field():
    schema = {
        "type": "object",
        "properties": {"value": {"type": "number"}},
        "required": ["value"],
        "additionalProperties": False,
    }
    before = json.dumps(schema)
    got = hb.with_cards_field(schema, ["SI-02", "SI-03"])
    assert got["properties"]["cards"] == {"type": "array", "items": {"type": "string", "enum": ["SI-02", "SI-03"]}}
    assert got["required"] == ["value", "cards"] and got["additionalProperties"] is False
    assert json.dumps(schema) == before  # the given schema is never changed
    plain = hb.with_cards_field(schema, [])
    assert plain == schema and plain is not schema
