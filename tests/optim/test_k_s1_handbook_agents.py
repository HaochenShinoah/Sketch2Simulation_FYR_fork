"""Stand-in tests of what each wired agent calls (stream K-S1, task 3; briefs/HANDBOOK_RAG_2026-12-04.md,
section 5; amendment 121, section 4, items 2 and 3): basis_cards, reviewer_cards, a1_cards and builder_cards.

The functions call the harness's retrieve_cards (B-S2's hook), which catches every exception of a
retrieval and gives the harness's failed retrieval; the tests of an agent that is on run where the
build has that hook and skip elsewhere. The cards are the module's made-up stand-in cards, which name
no process, no product and no species; no service is called and no file is written, except where a
test runs the tool over made-up files in its own temporary folder with the stand-in embedder."""

from __future__ import annotations

import json
import types

import pytest

from sketch2sim.optim.agents import handbook as hb

HOOK = hb.harness_retrieve_cards()
needs_hook = pytest.mark.skipif(HOOK is None, reason="the harness's retrieve_cards (B-S2's hook) is not in this tree")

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


BAD_ARGUMENTS = {
    "reviewer": (lambda ctx: hb.reviewer_cards(ctx, None), TypeError),
    "a1": (lambda ctx: hb.a1_cards(ctx, None, None), TypeError),
    "builder": (lambda ctx: hb.builder_cards(ctx, [("heaterop",)]), ValueError),
}


@pytest.mark.parametrize("agent", sorted(BAD_ARGUMENTS))
def test_an_agent_that_is_off_reads_no_argument(agent):
    call, _ = BAD_ARGUMENTS[agent]
    for ctx in (context(), context(*(name for name in hb.AGENTS if name != agent))):
        assert call(ctx) is None
        assert ctx.handbook.calls == []
    assert call(types.SimpleNamespace(log_dir=None)) is None


@needs_hook
@pytest.mark.parametrize("agent", sorted(BAD_ARGUMENTS))
def test_a_bad_argument_raises_only_when_the_agent_is_on(agent):
    # The call site's own try takes it (the page, section 3, item 11); the tool is not called.
    call, error = BAD_ARGUMENTS[agent]
    ctx = context(agent)
    with pytest.raises(error):
        call(ctx)
    assert ctx.handbook.calls == []


@needs_hook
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


@needs_hook
def test_basis_cards_of_the_parts_that_are_asked():
    got = hb.basis_cards(context("basis"), package=False, stages=True, feed_stage=False, column_type="distillation")
    assert dict(got.fields) == {"package": (), "column": ("SI-02",)}
    assert got.schema("package") is None and got.schema("column") is not None
    none_asked = hb.basis_cards(context("basis"), package=False, stages=False, feed_stage=False, column_type=None)
    assert none_asked.block == "" and none_asked.ids == () and none_asked.schema() is None


@needs_hook
def test_reviewer_cards():
    got = ALL_QUERIES["reviewer"](context("reviewer"))
    assert got.ids == ("SI-01", "SI-02", "SI-03", "SI-04", "SI-06", "SI-05")  # not SI-07, of the topic sizing
    assert got.numbers == (2.0, 0.4, 0.6, 1.1, 1.6, 10.0, 300.0)
    assert dict(got.fields) == {}
    assert got.schema() == {"type": "array", "items": {"type": "string", "enum": list(got.ids)}}


@needs_hook
def test_reviewer_cards_take_the_air_cooler_as_its_kind():
    ctx = context("reviewer")
    hb.reviewer_cards(ctx, ["aircoolerop"])
    assert ctx.handbook.calls == [("reviewer", (hb.CardQuery("air_cooler", "aircoolerop", "review"),))]


@needs_hook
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


@needs_hook
def test_a1_cards_form_one_query_per_pair_of_kind_and_slot():
    ctx = context("a1")
    hb.a1_cards(ctx, [("heater", "heaterop", "outlet_temperature"), ("heater", "heaterop", "outlet_temperature")], [])
    assert ctx.handbook.calls == [("a1", (hb.CardQuery("heater", "heaterop", "outlet_temperature"),))]


@needs_hook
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


@needs_hook
@pytest.mark.parametrize("agent", hb.AGENTS)
@pytest.mark.parametrize(
    ("handbook", "name"),
    [(raising(RuntimeError("a made-up failure")), "RuntimeError"), (raising(KeyError("x")), "KeyError")],
)
def test_a_retrieval_that_fails_gives_the_harness_failure_and_no_block(agent, handbook, name):
    # Since B-S2's change of amendment 123, section 3, item 3a (in build 7f2b498), the harness
    # checks no shape of what the callable returns, so only a raising callable is its failure
    # here; a return of another shape is the next test's.
    got = ALL_QUERIES[agent](context(agent, handbook=handbook))
    assert got.error == name
    assert got.retrieval is not None and got.record == dict(got.retrieval.record)
    assert got.block == "" and got.ids == () and got.numbers == ()
    assert got.schema() is None and got.schema("package") is None
    assert got.inputs == {"handbook_cards_sha256": None, "handbook_embedding_model": None}


@needs_hook
@pytest.mark.parametrize("agent", hb.AGENTS)
def test_a_return_of_another_shape_shows_no_card_or_raises_into_the_call_sites_try(agent):
    """A callable that returns an object without a retrieval's attributes: a harness that
    checks the shape gives its failed retrieval (no block); one that checks none (after B-S2's
    change of amendment 123, section 3, item 3a) lets the function raise, and the call site's
    own try catches it (the page, section 3, item 11). Either way no card is shown."""
    try:
        got = ALL_QUERIES[agent](context(agent, handbook=lambda ctx, agent, queries: object()))
    except AttributeError:
        return
    assert got.block == "" and got.ids == () and got.error is not None


def test_the_helpers_work_on_any_object_with_the_attributes():
    failed = types.SimpleNamespace(by_query=((), ()), cards=(), record={"error": "RuntimeError"})
    assert hb.ids_for(failed, [0, 1]) == ()
    assert hb.block_without(failed, ["SI-05"]) == ("", ())
    assert hb.inputs_of(failed) == {"handbook_cards_sha256": None, "handbook_embedding_model": None}
    assert hb.inputs_of(types.SimpleNamespace(record=None)) == {"handbook_cards_sha256": None, "handbook_embedding_model": None}
    assert hb.error_of(failed) == "RuntimeError"
    assert hb.error_of(types.SimpleNamespace(record={"mode": "exact_only", "error_class": "KeyError"})) == "KeyError"
    assert hb.error_of(hb.stand_in()(None, "basis", [("any", None, "property_package")])) is None


@needs_hook
def test_without_a_handbook_callable_the_tool_itself_is_called(monkeypatch):
    stand_in = hb.stand_in()
    monkeypatch.setattr(hb, "retrieve", stand_in)
    ctx = types.SimpleNamespace(log_dir=None, live=False, cards=frozenset({"builder"}), handbook=None)
    got = hb.builder_cards(ctx, [("heaterop", "outlet_temperature")])
    assert got.ids == ("SI-05", "SI-06") and stand_in.calls == [("builder", (hb.CardQuery(None, "heaterop", "outlet_temperature"),))]


@needs_hook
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
    read_only = types.MappingProxyType(
        {**schema, "properties": types.MappingProxyType(dict(schema["properties"])), "required": ("value",)}
    )
    copied = hb.with_cards_field(read_only, ["SI-02"])
    assert copied == {**schema, "properties": {**schema["properties"], "cards": hb.cards_schema(["SI-02"])},
                      "required": ["value", "cards"]}
    assert type(copied) is dict and type(copied["properties"]) is dict
    assert json.loads(json.dumps(copied)) == copied
    assert dict(read_only["properties"]) == schema["properties"] and read_only["required"] == ("value",)
