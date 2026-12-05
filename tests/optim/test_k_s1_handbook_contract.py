"""Stand-in tests of the handbook tool's contract (stream K-S1; briefs/HANDBOOK_RAG_2026-12-04.md,
section 3, items 4, 10 and 11). No service is called and no file of a run is written: the
cards are the module's made-up stand-in cards, which name no process and no species."""

from __future__ import annotations

import json

import pytest

from sketch2sim.optim.agents import handbook as hb
from sketch2sim.optim.agents.a1_variables import (
    HANDBOOK_CSV,
    KIND_OF_TYPE,
    load_handbook,
)


def test_the_names_the_page_fixes_exist():
    assert hb.AGENTS == ("basis", "a1", "reviewer", "builder")
    assert hb.CardQuery._fields == ("unit_kind", "hysys_type", "decision")
    fields = set(hb.Retrieval.__dataclass_fields__)
    assert {"cards", "ids", "by_query", "block", "mode", "seqs", "record"} <= fields
    assert hb.MODES == ("embedding", "exact_only")
    assert hb.LOG_FILE == "handbook_log.jsonl"
    assert hb.VECTORS_FILE == "handbook_vectors.json"
    assert hb.PIN_KEY == "embedding"
    assert hb.CARD_COLUMNS == (
        "card_id", "unit_kind", "topic", "text", "quantity", "unit",
        "low", "high", "typical", "source", "locator", "marker",
    )
    assert hb.SOURCE_COLUMNS == ("source", "locator_prefix", "rules_in_the_book", "cards", "left_out", "note")
    assert hb.LEFT_OUT_COLUMNS == ("source", "locator", "reason")
    assert callable(hb.retrieve)


def test_unit_kinds_are_a1s_kinds_plus_air_cooler_and_any():
    assert dict(hb.TYPE_KIND) == dict(KIND_OF_TYPE)
    assert hb.UNIT_KINDS == (*dict.fromkeys(KIND_OF_TYPE.values()), "air_cooler", "any")


def test_the_forks_types_are_a_copy_of_its_closed_list_and_are_logged_as_given():
    from sketch2sim.optim.completion import PORTS

    assert hb.FORK_TYPES == frozenset(PORTS)
    assert set(hb.TYPE_KIND) | set(hb.EXTRA_TYPE_KIND) <= hb.FORK_TYPES <= hb.LOGGED_TYPES
    assert hb.FEED_TYPE in hb.LOGGED_TYPES and "a made-up type" not in hb.LOGGED_TYPES
    (query,) = hb.reviewer_queries(["heatexop"])  # a type of the fork's list of no unit kind
    assert hb.logged_query_fields("reviewer", query) == {"unit_kind": None, "hysys_type": "heatexop", "decision": hb.REVIEW}
    assert hb.resolve("reviewer", query).unit_kind == hb.ANY  # so it matches the ``any`` cards only


def test_the_forks_air_cooler_has_its_kind():
    assert dict(hb.EXTRA_TYPE_KIND) == {"aircoolerop": "air_cooler"}
    assert not set(hb.EXTRA_TYPE_KIND) & set(hb.TYPE_KIND)
    assert set(hb.UNIT_KINDS) - {hb.ANY} == set(hb.TYPE_KIND.values()) | set(hb.EXTRA_TYPE_KIND.values())
    assert hb.unit_kind_of_type("aircoolerop") == "air_cooler" and hb.unit_kind_of_type("heaterop") == "heater"
    assert hb.unit_kind_of_type("somethingop") is None and hb.unit_kind_of_type(None) is None
    assert hb.resolve("reviewer", (None, "aircoolerop", "review")) == hb.Resolved("air_cooler", None, None, hb.UNDECIDED_TOPICS)
    assert hb.reviewer_queries(["aircoolerop"]) == [hb.CardQuery("air_cooler", "aircoolerop", "review")]


def test_topics_hold_the_five_of_the_rows_and_the_basis_decisions():
    rows = load_handbook(HANDBOOK_CSV)
    assert len(rows) == 27
    assert {row.slot for row in rows} == {
        "outlet_pressure", "outlet_temperature", "top_pressure", "reflux_ratio", "stage_count",
    }
    for row in rows:  # the first 27 cards keep their kind and slot (as topic)
        assert row.unit_kind in hb.UNIT_KINDS
        assert row.slot in hb.TOPICS
    assert {"property_package", "feed_stage", "stage_count"} <= set(hb.TOPICS)
    assert all(hb.FIELD_SHAPE.match(topic) for topic in hb.TOPICS)
    # the last group: the topics that no wired agent decides (amendment 125, section 6)
    assert tuple(hb.TOPICS)[-3:] == hb.UNDECIDED_TOPICS == ("sizing", "structure", "general")


def test_each_table_names_only_listed_values():
    assert set(hb.TABLES) == set(hb.AGENTS)
    for agent, table in hb.TABLES.items():
        for decision, entry in table.items():
            assert hb.FIELD_SHAPE.match(decision), (agent, decision)
            assert entry.topic is None or entry.topic in hb.TOPICS, (agent, decision)
            assert entry.unit_kind is None or entry.unit_kind in hb.UNIT_KINDS, (agent, decision)
            assert entry.topic not in hb.UNDECIDED_TOPICS, (agent, decision)
            assert set(entry.leave_out) <= set(hb.TOPICS), (agent, decision)
    assert set(hb.TABLES["basis"]) == {"property_package", "stage_count", "feed_stage"}
    assert dict(hb.TABLES["reviewer"]) == {"review": hb.Decision(None, leave_out=hb.UNDECIDED_TOPICS)}
    assert set(hb.A1_SLOT_NAMES) <= set(hb.TABLES["a1"])


def test_the_builder_table_covers_the_template_slot_names():
    templates = pytest.importorskip("sketch2sim.optim.spec_loop.templates")
    names = {slot.name for slots in templates.TEMPLATES.values() for slot in slots}
    assert names <= set(hb.TABLES["builder"])


def test_settings_are_fixed_numbers():
    assert hb.K_NEAREST >= 1
    assert hb.MAX_CARDS_PER_DECISION >= 3 * hb.K_NEAREST
    assert hb.MAX_CARDS_PER_CALL >= hb.MAX_CARDS_PER_DECISION
    assert hb.MAX_CARDS_IN_FILE == hb.MAX_CARDS_PER_CALL  # a call over the whole file never passes the cap
    assert hb.MAX_SENTENCE_CHARS == 300
    assert hb.MAX_LABEL_CHARS == 3 * 64  # K-S2's checker: a quantity name and a unit of at most 64 characters
    assert hb.EMBED_DEADLINE_S == 60.0
    assert hb.EMBED_DEADLINE_S >= 3 * hb.LONGEST_MEASURED_EMBED_S
    assert hb.EMBED_BATCH == 256


@pytest.mark.parametrize(
    ("agent", "query", "expected"),
    [
        ("basis", ("any", None, "property_package"), ("any", "property_package")),
        ("basis", ("column", "distillation", "feed_stage"), ("column", "feed_stage")),
        ("a1", ("heater", "heaterop", "outlet_temperature"), ("heater", "outlet_temperature")),
        ("a1", ("stream", None, "temperature"), ("any", "outlet_temperature")),
        ("builder", (None, "coolerop", "pressure_drop"), ("cooler", "pressure_drop")),
        ("builder", (None, "distillation", "condenser_pressure_drop"), ("column", "pressure_drop")),
        ("builder", (None, "feed", "composition"), ("any", "feed")),
        ("builder", (None, "valveop", "outlet_pressure"), ("valve", "outlet_pressure")),
        ("reviewer", ("column", "distillation", "review"), ("column", None)),
        ("reviewer", (None, "somethingop", "review"), ("any", None)),
    ],
)
def test_a_query_resolves_by_its_agents_table(agent, query, expected):
    resolved = hb.resolve(agent, query)
    assert resolved.problem is None
    assert (resolved.unit_kind, resolved.topic) == expected


@pytest.mark.parametrize(
    ("agent", "query", "words"),
    [
        ("basis", ("column", "distillation", "reflux_ratio"), "not in the agent's table"),
        ("a1", ("heater", "heaterop", "spec_goal"), "not in the agent's table"),
        ("builder", (None, "heaterop", "Heater E-1 outlet"), "not an identifier"),
        ("builder", ("heater", "heater op", "duty"), "not an identifier"),
        ("builder", (None, "heaterop", None), "no decision"),
        ("A1", ("heater", "heaterop", "outlet_temperature"), "not a wired agent"),
        (None, ("heater", "heaterop", "outlet_temperature"), "not a wired agent"),
        ("a1", ("heater", "heaterop"), "three fields"),
    ],
)
def test_a_query_off_the_closed_fields_returns_no_card(agent, query, words):
    resolved = hb.resolve(agent, query)
    assert resolved.problem is not None and words in resolved.problem
    got = hb.stand_in()(None, agent, [query])
    assert got.by_query == ((),)
    assert got.ids == () and got.block == ""


def test_stage_one_matches_the_kind_or_any_and_the_topic():
    cards = hb.STAND_IN_CARDS
    ids = [c.card_id for c in hb.exact_matches(cards, "heater", "outlet_temperature")]
    assert ids == ["SI-05", "SI-06"]  # file order
    assert [c.card_id for c in hb.exact_matches(cards, "any", "outlet_temperature")] == ["SI-06"]
    every_topic = [c.card_id for c in hb.exact_matches(cards, "column", None)]
    assert every_topic == ["SI-01", "SI-02", "SI-03", "SI-04", "SI-06", "SI-07"]
    decided = [c.card_id for c in hb.exact_matches(cards, "column", None, hb.UNDECIDED_TOPICS)]
    assert decided == ["SI-01", "SI-02", "SI-03", "SI-04", "SI-06"]  # SI-07 is of the topic sizing
    (review,) = hb.exact_returned(cards, "reviewer", [("column", "distillation", "review")])
    assert [card.card_id for card, _, _ in review.cards] == decided


def test_the_stand_in_returns_the_shape_of_a_retrieval():
    tool = hb.stand_in()
    queries = hb.basis_queries(package=True, stages=True, feed_stage=True, column_type="distillation")
    got = tool(None, "basis", queries)
    assert got.mode == "exact_only"
    assert got.ids == ("SI-01", "SI-02", "SI-03")
    assert got.by_query == (("SI-01",), ("SI-02",), ("SI-03",))
    assert got.seqs == (1, 2, 3)
    assert [c["query"] for c in got.cards] == [0, 1, 2]
    assert {c["stage"] for c in got.cards} == {"exact"}
    assert got.record == {
        "seqs": [1, 2, 3],
        "ids": ["SI-01", "SI-02", "SI-03"],
        "mode": "exact_only",
        "card_file_sha256": tool.digest,
        "embedding_model": None,
    }
    json.dumps(got.record)
    again = tool(None, "basis", queries[:1])
    assert again.seqs == (4,)
    assert tool.calls[0] == ("basis", tuple(queries))


def test_the_block_shows_only_what_the_model_may_see():
    got = hb.stand_in()(None, "reviewer", hb.reviewer_queries(["distillation"]))
    lines = got.block.splitlines()
    assert lines[0] == hb.BLOCK_HEADING and "DEFAULT" in lines[0]
    assert lines[-1] == hb.BLOCK_END
    shown = [json.loads(line) for line in lines[1:-1]]
    assert [s["card_id"] for s in shown] == list(got.ids)
    for item in shown:
        assert tuple(item) == hb.PROMPT_FIELDS
    assert "stand-in (no book)" not in got.block and "no table" not in got.block


def test_a_card_shown_for_two_queries_is_shown_once():
    queries = [("heater", "heaterop", "outlet_temperature"), ("cooler", "coolerop", "outlet_temperature")]
    got = hb.stand_in()(None, "a1", queries)
    assert got.by_query == (("SI-05", "SI-06"), ("SI-06",))
    assert got.ids == ("SI-05", "SI-06")
    assert hb.ids_for(got, [1]) == ("SI-06",)
    assert hb.ids_for(got, [1, 0]) == ("SI-06", "SI-05")


def test_the_schema_fragment_and_the_inputs():
    assert hb.cards_schema(()) is None
    assert hb.cards_schema(["SI-02", "SI-03", "SI-02"]) == {
        "type": "array",
        "items": {"type": "string", "enum": ["SI-02", "SI-03"]},
    }
    got = hb.stand_in()(None, "basis", [("any", None, "property_package")])
    assert hb.inputs_of(got) == {
        "handbook_cards_sha256": got.record["card_file_sha256"],
        "handbook_embedding_model": None,
    }


def test_a1s_related_block_leaves_out_the_rows_shown():
    got = hb.stand_in()(None, "a1", [("heater", "heaterop", "outlet_temperature")])
    block, ids = hb.block_without(got, ["SI-05"])
    assert ids == ("SI-06",)
    assert block.splitlines()[0] == hb.RELATED_HEADING and block.splitlines()[-1] == hb.BLOCK_END
    assert len(block.splitlines()) == 3
    assert hb.block_without(got, ["SI-05", "SI-06"]) == ("", ())


def test_the_query_helpers():
    assert hb.basis_queries(package=False, stages=True, feed_stage=False, column_type="distillation") == [
        hb.CardQuery("column", "distillation", "stage_count")
    ]
    pairs = [("heater", "heaterop", "outlet_temperature"), ("heater", "heaterop", "outlet_temperature")]
    assert hb.a1_queries(pairs) == [hb.CardQuery("heater", "heaterop", "outlet_temperature")]
    assert hb.reviewer_queries(["heaterop", "heaterop", "coolerop"]) == [
        hb.CardQuery("heater", "heaterop", "review"),
        hb.CardQuery("cooler", "coolerop", "review"),
    ]
    assert hb.builder_queries([("heaterop", "duty"), ("heaterop", "duty")]) == [
        hb.CardQuery(None, "heaterop", "duty"),
        hb.CardQuery(None, "heaterop", "duty"),
    ]


def test_the_cap_per_call_cuts_nearest_cards_first(monkeypatch):
    monkeypatch.setattr(hb, "MAX_CARDS_PER_CALL", 2)
    cards = hb.STAND_IN_CARDS
    returned = [
        hb.Returned(hb.Resolved("column", "stage_count", None), ((cards[1], "exact", None), (cards[3], "nearest", 0.2))),
        hb.Returned(hb.Resolved("heater", "outlet_temperature", None), ((cards[4], "exact", None), (cards[5], "nearest", 0.9))),
    ]
    got, cut = hb.assemble(returned, mode="embedding", seqs=(7, 8), card_file_sha256="x", embedding_model="m")
    assert got.ids == ("SI-02", "SI-05")
    assert cut == [["SI-04"], ["SI-06"]]
    assert got.record["embedding_model"] == "m"


def test_an_exact_card_is_never_cut(monkeypatch):
    monkeypatch.setattr(hb, "MAX_CARDS_PER_CALL", 1)
    cards = {card.card_id: card for card in hb.STAND_IN_CARDS}
    column = hb.Resolved("column", None, None)
    returned = [
        hb.Returned(column, ((cards["SI-02"], "nearest", 0.1),)),
        hb.Returned(column, ((cards["SI-02"], "exact", None), (cards["SI-04"], "nearest", 0.9))),
    ]
    got, cut = hb.assemble(returned, mode="embedding", seqs=(1, 2), card_file_sha256="x", embedding_model="m")
    shown = {card["card_id"]: card for card in got.cards}
    assert "SI-02" in got.ids and "SI-04" not in got.ids
    assert (shown["SI-02"]["stage"], shown["SI-02"]["query"], shown["SI-02"]["score"]) == ("exact", 1, None)
    assert cut == [[], ["SI-04"]]
    assert got.by_query == (("SI-02",), ("SI-02",))
    two_exact = [hb.Returned(column, ((cards["SI-02"], "exact", None), (cards["SI-03"], "exact", None)))]
    both, cut = hb.assemble(two_exact, mode="exact_only", seqs=(1,), card_file_sha256="x", embedding_model=None)
    assert both.ids == ("SI-02", "SI-03") and cut == [[]]
    assert hb.over_caps(two_exact) == [True] and hb.over_caps(returned) == [False, False]


def test_a_partial_cut_takes_the_lowest_scores_first_then_the_card_id():
    cards = {card.card_id: card for card in hb.STAND_IN_CARDS}
    column = hb.Resolved("column", None, None)
    returned = [
        hb.Returned(column, ((cards["SI-02"], "exact", None), (cards["SI-04"], "nearest", 0.3), (cards["SI-03"], "nearest", 0.8))),
        hb.Returned(column, ((cards["SI-07"], "nearest", 0.3), (cards["SI-06"], "nearest", 0.5))),
    ]
    got, cut = hb.assemble(
        returned, mode="embedding", seqs=(1, 2), card_file_sha256="x", embedding_model="m", max_cards_per_call=3
    )
    assert got.ids == ("SI-02", "SI-03", "SI-06")  # the order of first sight is kept
    assert cut == [["SI-04"], ["SI-07"]]  # 0.3 and 0.3, SI-04 before SI-07
    assert got.by_query == (("SI-02", "SI-03"), ("SI-06",))


def test_the_cap_per_decision_bounds_the_nearest_cards_only(monkeypatch):
    assert hb.nearest_budget(0) == hb.K_NEAREST
    monkeypatch.setattr(hb, "MAX_CARDS_PER_DECISION", 2)
    assert [hb.nearest_budget(n) for n in (0, 1, 2, 3)] == [2, 1, 0, 0]
    over_one_query = [hb.Returned(hb.Resolved("column", None, None), tuple((c, "exact", None) for c in hb.STAND_IN_CARDS[1:4]))]
    assert hb.over_caps(over_one_query) == [True]


def test_the_caps_and_the_label_limit_hold_three_times_the_bounds_of_the_commits_card_file():
    """RULES.md rule 24 on the real card file: it runs in every build that holds K-S2's cards."""
    if not hb.CARDS_CSV.is_file():
        pytest.skip("K-S2's card file is not in this tree")
    loaded = hb.load_cards()
    assert loaded.error is None, loaded.error
    assert hb.cap_margin_problems(loaded.cards) == [], hb.cap_bounds(loaded.cards)
    assert hb.label_margin_problem(loaded.cards) is None


def block_chars(ids):
    """The length of the block of the stand-in cards ``ids`` (a block's length does not
    depend on the cards' order)."""
    return len(hb.render_block([c.as_prompt() for c in hb.STAND_IN_CARDS if c.card_id in ids]))


def test_the_widest_call_of_each_agent_asks_every_decision_of_every_hysys_type():
    kinds = len(set(hb.UNIT_KINDS) - {hb.ANY})
    types = len(hb.TYPE_KIND) + len(hb.EXTRA_TYPE_KIND)
    assert {agent: len(hb.widest_queries(agent)) for agent in hb.AGENTS} == {
        "basis": 3,
        "a1": (kinds + 1) * len(hb.TABLES["a1"]),  # and a stream, of no listed kind (e_ktool2)
        "reviewer": kinds + 1,  # and one type outside the tables
        "builder": (types + 1) * len(hb.TABLES["builder"]),
    }
    assert {q.decision for q in hb.widest_queries("reviewer")} == {hb.REVIEW}
    assert {q.hysys_type for q in hb.widest_queries("builder")} == {*hb.TYPE_KIND, *hb.EXTRA_TYPE_KIND, hb.FEED_TYPE}
    with pytest.raises(ValueError):
        hb.widest_queries("reader")


def test_the_widest_call_holds_the_query_texts_of_units_of_no_listed_kind():
    """The readers' e_ktool2: A1 gives a stream's slot the kind ``stream`` and no type, and the
    reviewer makes a type outside the tables its own query; both look under ``any``, and the
    widest call of the agent forms their texts."""
    def texts(agent, queries):
        return {hb.query_embed_text(hb.resolve(agent, query), query.decision) for query in queries}

    streams = [hb.CardQuery("stream", None, slot) for slot in hb.TABLES["a1"]]
    outside = [hb.CardQuery(None, t, hb.REVIEW) for t in sorted(hb.FORK_TYPES - set(hb.TYPE_KIND) - set(hb.EXTRA_TYPE_KIND))]
    for agent, queries in (("a1", streams), ("reviewer", outside)):
        assert texts(agent, queries) <= texts(agent, hb.widest_queries(agent))
    # the two that look under ``any`` (a slot whose table fixes a kind, such as a tee's, looks under it)
    assert hb.resolve("a1", hb.CardQuery("stream", None, "temperature")).unit_kind == hb.ANY
    assert hb.resolve("reviewer", hb.CardQuery(None, "heatexop", hb.REVIEW)).unit_kind == hb.ANY
    assert {hb.resolve("reviewer", query).unit_kind for query in outside} == {hb.ANY}


def test_the_longest_block_of_one_call_over_the_stand_in(monkeypatch):
    every = block_chars({c.card_id for c in hb.STAND_IN_CARDS})
    exact = {
        "basis": {"SI-01", "SI-02", "SI-03"},
        "a1": {"SI-02", "SI-04", "SI-05", "SI-06"},
        "reviewer": {"SI-01", "SI-02", "SI-03", "SI-04", "SI-05", "SI-06"},  # SI-07 (sizing) is left out
        "builder": {"SI-04", "SI-05", "SI-06"},
    }
    sizes = hb.longest_blocks(hb.STAND_IN_CARDS)
    assert {agent: (s.exact_chars, s.most_chars) for agent, s in sizes.items()} == {
        agent: (block_chars(ids), every) for agent, ids in exact.items()
    }
    assert sizes["reviewer"].exact_chars == len(hb.StandIn()(None, "reviewer", hb.widest_queries("reviewer")).block)
    assert all(s.most_ids == len(hb.STAND_IN_CARDS) for s in sizes.values())  # every card, each once
    # stage 2 adds the longest other cards, at most nearest_budget per query, never past the call's cap
    others = sorted(
        (c for c in hb.STAND_IN_CARDS if c.card_id not in exact["basis"]),
        key=lambda c: len(json.dumps(c.as_prompt(), ensure_ascii=False)),
        reverse=True,
    )
    monkeypatch.setattr(hb, "K_NEAREST", 1)
    longest_three = exact["basis"] | {c.card_id for c in others[:3]}
    assert hb.longest_blocks(hb.STAND_IN_CARDS)["basis"] == hb.BlockSize(
        3, block_chars(exact["basis"]), block_chars(longest_three), len(longest_three)
    )
    monkeypatch.setattr(hb, "MAX_CARDS_PER_CALL", 4)
    longest_one = exact["basis"] | {others[0].card_id}
    assert hb.longest_blocks(hb.STAND_IN_CARDS)["basis"].most_chars == block_chars(longest_one)
    monkeypatch.setattr(hb, "K_NEAREST", 0)
    assert all(s.exact_chars == s.most_chars for s in hb.longest_blocks(hb.STAND_IN_CARDS).values())
    assert hb.longest_blocks([]) == {agent: hb.BlockSize(len(hb.widest_queries(agent)), 0, 0, 0) for agent in hb.AGENTS}


def test_the_longest_block_of_one_call_on_the_commits_card_file():
    """The readers' item k_tool1: on the commit's card file, the longest card block that one
    call of each wired agent can show (the note states it beside the reviewer's deadline)."""
    if not hb.CARDS_CSV.is_file():
        pytest.skip("K-S2's card file is not in this tree")
    loaded = hb.load_cards()
    assert loaded.error is None, loaded.error
    every = len(hb.render_block([c.as_prompt() for c in loaded.cards]))
    sizes = hb.longest_blocks(loaded.cards)
    print({agent: tuple(size) for agent, size in sizes.items()}, "of", every, "characters for", len(loaded.cards), "cards")
    assert all(0 <= s.exact_chars <= s.most_chars <= every for s in sizes.values())
    decided = [c.as_prompt() for c in loaded.cards if c.topic not in hb.UNDECIDED_TOPICS]
    assert sizes["reviewer"].exact_chars == len(hb.render_block(decided))  # every unit kind is asked
    # B-S2's reader (e_a1cards-8): the widest enum of card ids per agent, printed above and
    # stated in the note each time the card file grows; no bound is asserted (the note says why)
    assert all(0 <= s.most_ids <= len(loaded.cards) for s in sizes.values())


def test_the_self_check_passes(capsys, monkeypatch, tmp_path):
    import tempfile

    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))  # its made-up files stay in the test's folder
    assert hb.self_check() == 0
    assert "FAIL" not in capsys.readouterr().out
