"""Stand-in tests of the handbook tool (stream K-S1; briefs/HANDBOOK_RAG_2026-12-04.md, section 3,
items 2 to 9): the loader and its refusals, stage 1 and stage 2 over made-up files, the guard, the
one batched call and its deadline, the pin, the caches and the log.

No service is called: the embedder is the module's stand-in (made-up vectors), and the fork's
``embed_texts`` is replaced in every test by a function that fails the test if it is called. The
cards are the module's made-up fixture cards, which name no process, no product and no species."""

from __future__ import annotations

import csv
import hashlib
import json
import time
import types
from pathlib import Path

import pytest

from sketch2sim.optim.agents import _harness
from sketch2sim.optim.agents import handbook as hb

HEATER_OUT = ("heater", "heaterop", "outlet_temperature")
COLUMN_REFLUX = ("column", "distillation", "reflux_ratio")
MODEL = "stand-in-embedding"
NINE = tuple(f"SI-0{n}" for n in range(1, 10))


@pytest.fixture(autouse=True)
def no_service(monkeypatch):
    """The fork's ``embed_texts`` is replaced by a function that keeps each call and raises.
    The tool runs its embedder in a thread of its own and turns any exception into
    ``exact_only``, so the raise alone could not fail a test: the kept calls are checked
    when the test ends."""
    from sketch2sim import llm

    calls: list[tuple] = []

    def refuse(*args, **kwargs):
        calls.append(args)
        raise AssertionError("the fork's embed_texts was called in a test")

    monkeypatch.setattr(llm, "embed_texts", refuse)
    yield calls
    assert calls == [], "the fork's embed_texts was called in a test"


@pytest.fixture()
def files(tmp_path):
    return hb.write_fixture_files(tmp_path / "files")


@pytest.fixture()
def ctx(tmp_path):
    return types.SimpleNamespace(log_dir=tmp_path / "run" / "agents", live=False)


class Pins:
    """A stand-in pin keeper: keeps each call; raises ``error`` when given one."""

    def __init__(self, error: BaseException | None = None) -> None:
        self.calls: list[tuple[Path, str]] = []
        self.error = error

    def __call__(self, log_dir, model):
        self.calls.append((Path(log_dir), model))
        if self.error is not None:
            raise self.error


def make_tool(files, **kwargs):
    return hb.HandbookTool(cards_csv=files[0], sources_csv=files[1], left_out_csv=files[2], **kwargs)


def embedding_tool(files, embedder=None, pins=None):
    return make_tool(files, embedder=embedder or hb.StandInEmbedder(), model=MODEL, pin_keeper=pins or Pins())


def log_lines(ctx):
    path = ctx.log_dir / hb.LOG_FILE
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def rewrite_cards(path: Path, change) -> None:
    """Rewrite the card file with ``change(rows)`` applied to its rows (dicts)."""
    with open(path, encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    rows = change(rows)
    with open(path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=hb.CARD_COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


# -- the loader ------------------------------------------------------------------------------------


def test_the_loader_takes_the_cards_on_the_fixed_list(files):
    loaded = hb.load_cards(*files)
    assert loaded.error is None
    assert tuple(card.card_id for card in loaded.cards) == NINE
    assert loaded.sha256 == hashlib.sha256(files[0].read_bytes()).hexdigest()
    assert len(loaded.problems) == 2
    assert "SI-10" in loaded.problems[0] and "not on the fixed list" in loaded.problems[0]
    assert "SI-11" in loaded.problems[1] and "left out" in loaded.problems[1]
    drop = {card.card_id: card for card in loaded.cards}["SI-09"]
    assert (drop.low, drop.high, drop.typical, drop.marker) == (10.0, 60.0, None, "DEFAULT")


@pytest.mark.parametrize(
    ("source", "locator", "covered"),
    [
        ("book A", "List 4.1 rule 2; PDF p. 9", True),
        ("book A", "List 4.1 rule 4a (a made-up remark); PDF p. 9", True),
        ("book A", "List 4.1 note a", True),
        ("book A", "List 4.1", False),  # the prefix alone names no rule
        ("book A", "List 4.1, rule 3", False),  # not the prefix and one space
        ("book A", "List 4.1  rule 3", False),  # two spaces
        ("book A", "List 4.12 rule 2", False),
        ("book A", "List 4.1.2 rule 1", False),
        ("book A", "List 4.1a rule 1", False),
        ("book B", "List 4.1 rule 2", False),
        ("book A", "Other list 4.1 rule 2", False),
    ],
)
def test_the_fixed_list_covers_a_locator_of_its_prefix_and_one_space(source, locator, covered):
    assert hb.on_fixed_list(source, locator, [("book A", "List 4.1")]) is covered
    assert hb.on_fixed_list(source, locator, [("book A", "")]) is False


def missing(index):
    def change(files, monkeypatch):
        files[index].unlink()

    return change


def other_header(files, monkeypatch):
    text = files[0].read_text(encoding="utf-8").replace("card_id,", "row_id,", 1)
    files[0].write_text(text, encoding="utf-8")


def repeated_id(files, monkeypatch):
    rewrite_cards(files[0], lambda rows: rows + [rows[0]])


def too_many(files, monkeypatch):
    monkeypatch.setattr(hb, "MAX_CARDS_IN_FILE", 3)


def short_line(files, monkeypatch):
    with open(files[0], "a", encoding="utf-8", newline="") as handle:
        handle.write("SI-99,any,general\n")


def header_only(files, monkeypatch):
    with open(files[0], "w", encoding="utf-8", newline="") as handle:
        handle.write(",".join(hb.CARD_COLUMNS) + "\n")


@pytest.mark.parametrize(
    ("change", "words"),
    [
        (missing(0), "no card file"),
        (missing(1), "handbook_sources.csv: missing"),
        (missing(2), "handbook_left_out.csv: missing"),
        (other_header, "the columns must be"),
        (repeated_id, "repeated card ids"),
        (too_many, "more than 3"),
        (short_line, "fields expected"),
        (header_only, "no card in the file"),
    ],
)
def test_a_file_refused_as_a_whole_shows_no_card(files, ctx, monkeypatch, capsys, change, words):
    change(files, monkeypatch)
    loaded = hb.load_cards(*files)
    assert loaded.cards == () and words in loaded.error
    got = embedding_tool(files)(ctx, "a1", [HEATER_OUT])
    assert got.ids == () and got.block == "" and got.mode == "exact_only"
    (line,) = log_lines(ctx)
    assert words in line["card_file_error"]
    assert line["returned"] == [] and line["embedded_texts"] == 0
    (warning,) = [text for text in capsys.readouterr().err.splitlines() if text.startswith("handbook: the card file: ")]
    assert words in warning and warning.endswith("; no card is shown (the log names why)")


@pytest.mark.parametrize(
    ("column", "value", "words"),
    [
        ("card_id", "bad id!", "id shape"),
        ("unit_kind", "boiler", "unit_kind 'boiler' is not on the closed list"),
        ("topic", "colour", "topic 'colour' is not on the closed list"),
        ("text", "x" * 301, "301 characters"),
        ("text", "", "blank"),
        ("text", "one line\nand another", "more than one line"),
        ("text", "one line and another", "more than one line"),
        ("text", "one line\x85and another", "more than one line"),
        ("quantity", "q" * (hb.MAX_LABEL_CHARS + 1), f"longer than {hb.MAX_LABEL_CHARS}"),
        ("unit", "k Pa", "more than one line"),
        ("low", "abc", "not a number"),
        ("typical", "inf", "not finite"),
        ("low", "70", "low must be below high"),
        ("marker", "CUSTOM", "marker is not DEFAULT"),
        ("source", "another book", "not on the fixed list"),
        ("locator", "", "blank"),
    ],
)
def test_the_loader_refuses_a_card(files, column, value, words):
    def change(rows):
        rows[8][column] = value  # SI-09: low 10, high 60
        return rows

    rewrite_cards(files[0], change)
    loaded = hb.load_cards(*files)
    assert loaded.error is None
    assert "SI-09" not in [card.card_id for card in loaded.cards]
    assert any(words in problem for problem in loaded.problems), loaded.problems
    assert len(loaded.cards) == 8


def test_a_card_at_the_longest_sentence_is_taken(files):
    def change(rows):
        rows[8]["text"] = "y" * hb.MAX_SENTENCE_CHARS
        rows[8]["quantity"] = "q" * hb.MAX_LABEL_CHARS
        return rows

    rewrite_cards(files[0], change)
    assert "SI-09" in [card.card_id for card in hb.load_cards(*files).cards]


def test_two_cards_without_an_id_refuse_only_themselves(files):
    def change(rows):
        rows[0]["card_id"] = rows[1]["card_id"] = ""
        return rows

    rewrite_cards(files[0], change)
    loaded = hb.load_cards(*files)
    assert loaded.error is None and len(loaded.cards) == 7
    assert sum("(no id of the id shape)" in problem for problem in loaded.problems) == 2


def test_a_line_of_the_fixed_list_without_a_prefix_covers_nothing(files):
    """The readers on build 29cd860 (f_code-6, the second test): a line of the source list
    with a source and no locator_prefix gives one problem line, and its file and line stand
    in ``refused_lines`` as e_ktool1 rules (amendment 128, section 3, item 3: the log names
    each line of the fixed list that covers no card), with no value of the line; the cards
    stay."""
    with open(files[1], "a", encoding="utf-8", newline="") as handle:
        handle.write(f"{hb.STAND_IN_SOURCE},,1,0,0,a made-up line\n")
    loaded = hb.load_cards(*files)
    assert loaded.error is None and len(loaded.cards) == 9
    assert sum("no source or no locator_prefix" in problem for problem in loaded.problems) == 1
    line = f"{hb.SOURCES_CSV.name} line 3"
    assert f"{line}: no source or no locator_prefix; it covers no card" in loaded.problems
    assert loaded.refused_lines == (line, f"{hb.CARDS_CSV.name} line 11", f"{hb.CARDS_CSV.name} line 12")
    assert not any(hb.STAND_IN_SOURCE in entry for entry in (*loaded.problems, *loaded.refused_lines))
    assert not any("a made-up line" in entry for entry in (*loaded.problems, *loaded.refused_lines))


# -- stage 1 and stage 2 ---------------------------------------------------------------------------


def test_stage_two_finds_the_nearest_other_cards(files, ctx):
    pins, embedder = Pins(), hb.StandInEmbedder()
    got = embedding_tool(files, embedder, pins)(ctx, "a1", [HEATER_OUT, COLUMN_REFLUX])
    assert got.mode == "embedding"
    assert got.by_query == (
        ("SI-05", "SI-06", "SI-08", "SI-09", "SI-01"),  # exact; then 0.8, 0.2 and a tie at 0 by id
        ("SI-04", "SI-02", "SI-03", "SI-07"),  # exact; then three ties at 0.2 by id
    )
    assert got.ids == ("SI-05", "SI-06", "SI-08", "SI-09", "SI-01", "SI-04", "SI-02", "SI-03", "SI-07")
    shown = {card["card_id"]: card for card in got.cards}
    assert (shown["SI-05"]["stage"], shown["SI-05"]["score"]) == ("exact", None)
    assert (shown["SI-08"]["stage"], shown["SI-08"]["score"]) == ("nearest", 0.8)
    assert (shown["SI-09"]["stage"], shown["SI-09"]["score"]) == ("nearest", 0.2)
    assert (shown["SI-01"]["stage"], shown["SI-01"]["score"]) == ("nearest", 0.0)
    assert shown["SI-02"]["query"] == 1
    assert got.record == {
        "seqs": [1, 2],
        "ids": list(got.ids),
        "mode": "embedding",
        "card_file_sha256": hashlib.sha256(files[0].read_bytes()).hexdigest(),
        "embedding_model": MODEL,
    }
    json.dumps(got.record)
    assert pins.calls == [(ctx.log_dir, MODEL)]
    assert got.block.splitlines()[0] == hb.BLOCK_HEADING
    assert "stand-in (no book)" not in got.block and "stand-in list" not in got.block


def test_one_batched_call_per_agent_call(files, ctx):
    embedder = hb.StandInEmbedder()
    queries = [HEATER_OUT, COLUMN_REFLUX, HEATER_OUT, ("cooler", "coolerop", "outlet_temperature")]
    embedding_tool(files, embedder)(ctx, "a1", queries)
    (texts,) = embedder.calls
    assert len(texts) == 9 + 3  # every card and each distinct query text, in one call
    assert all("Design rule for the unit kind" in text for text in texts)
    assert texts[9:] == [
        hb.query_embed_text(hb.resolve("a1", query), query[2])
        for query in (HEATER_OUT, COLUMN_REFLUX, ("cooler", "coolerop", "outlet_temperature"))
    ]


def test_the_cache_is_read_by_a_later_call(files, ctx):
    embedder = hb.StandInEmbedder()
    tool = embedding_tool(files, embedder)
    first = tool(ctx, "a1", [HEATER_OUT])
    second = tool(ctx, "a1", [HEATER_OUT, COLUMN_REFLUX])
    assert len(embedder.calls) == 2
    assert embedder.calls[1] == [hb.query_embed_text(hb.resolve("a1", COLUMN_REFLUX), "reflux_ratio")]
    assert first.seqs == (1,) and second.seqs == (2, 3)
    assert second.by_query[0] == first.by_query[0]
    other = hb.StandInEmbedder()
    third = embedding_tool(files, other)(ctx, "a1", [COLUMN_REFLUX, HEATER_OUT])
    assert other.calls == [] and third.mode == "embedding" and third.seqs == (4, 5)
    assert [line["embedded_texts"] for line in log_lines(ctx)] == [10, 1, 1, 0, 0]
    assert [line["latency_s"] is None for line in log_lines(ctx)] == [False, False, False, True, True]
    assert [line["deadline_s"] for line in log_lines(ctx)] == [60.0, 60.0, 60.0, None, None]


def test_the_vector_cache_holds_no_card_text_and_no_forbidden_key(files, ctx):
    embedding_tool(files)(ctx, "reviewer", hb.reviewer_queries(["distillation", "heaterop"]))
    raw = (ctx.log_dir / hb.VECTORS_FILE).read_text(encoding="utf-8")
    cache = json.loads(raw)
    assert tuple(cache) == hb.VECTOR_KEYS
    assert cache["card_file_sha256"] == hashlib.sha256(files[0].read_bytes()).hexdigest()
    assert cache["embedding_model"] == MODEL and cache["text_form"] == hb.TEXT_FORM
    loaded = hb.load_cards(*files)
    assert sorted(cache["card_vectors"]) == sorted(hb.text_key(hb.card_embed_text(card)) for card in loaded.cards)
    assert len(cache["card_vectors"]) == 9 and len(cache["query_vectors"]) == 2
    for card in hb.FIXTURE_CARDS:
        assert card.text not in raw and card.locator not in raw
    keys: set[str] = set()

    def walk(value):
        if isinstance(value, dict):
            for key, item in value.items():
                keys.add(key)
                walk(item)

    walk(cache)
    assert not keys & {"format", "call_id", "source"}


@pytest.mark.parametrize("field", ["card_file_sha256", "embedding_model", "text_form"])
def test_a_cache_of_another_file_model_or_form_is_not_used(files, ctx, field):
    embedding_tool(files)(ctx, "a1", [HEATER_OUT])
    path = ctx.log_dir / hb.VECTORS_FILE
    cache = json.loads(path.read_text(encoding="utf-8"))
    cache[field] = "something else"
    path.write_text(json.dumps(cache), encoding="utf-8")
    embedder = hb.StandInEmbedder()
    got = embedding_tool(files, embedder)(ctx, "a1", [HEATER_OUT])
    assert len(embedder.calls[0]) == 9 + 1 and got.mode == "embedding"


def test_a_partial_cache_embeds_only_the_cards_it_lacks(files, ctx):
    embedding_tool(files)(ctx, "a1", [HEATER_OUT])
    path = ctx.log_dir / hb.VECTORS_FILE
    cache = json.loads(path.read_text(encoding="utf-8"))
    card = hb.FIXTURE_CARDS[0]
    del cache["card_vectors"][hb.text_key(hb.card_embed_text(card))]
    path.write_text(json.dumps(cache), encoding="utf-8")
    embedder = hb.StandInEmbedder()
    got = embedding_tool(files, embedder)(ctx, "a1", [HEATER_OUT])
    assert embedder.calls == [[hb.card_embed_text(card)]] and got.mode == "embedding"


def test_a_changed_meaning_embeds_its_cards_again(files, ctx, monkeypatch):
    embedding_tool(files)(ctx, "a1", [HEATER_OUT])
    changed = {**hb.TOPICS, "pressure_drop": "a changed made-up meaning"}
    monkeypatch.setattr(hb, "TOPICS", types.MappingProxyType(changed))
    embedder = hb.StandInEmbedder()
    embedding_tool(files, embedder)(ctx, "a1", [HEATER_OUT])
    again = [card for card in hb.load_cards(*files).cards if card.topic == "pressure_drop"]
    assert again and embedder.calls == [[hb.card_embed_text(card) for card in again]]


@pytest.mark.parametrize("raw", ["not json", "[" * 100000, '{"card_vectors": 1}'])
def test_a_cache_that_cannot_be_read_is_written_again(files, ctx, raw):
    path = ctx.log_dir / hb.VECTORS_FILE
    path.parent.mkdir(parents=True)
    path.write_text(raw, encoding="utf-8")
    embedder = hb.StandInEmbedder()
    got = embedding_tool(files, embedder)(ctx, "a1", [HEATER_OUT])
    assert got.mode == "embedding" and len(embedder.calls[0]) == 9 + 1
    assert tuple(json.loads(path.read_text(encoding="utf-8"))) == hb.VECTOR_KEYS


def test_the_cache_keeps_what_another_call_wrote_meanwhile(files, ctx):
    embedding_tool(files)(ctx, "a1", [HEATER_OUT])
    path = ctx.log_dir / hb.VECTORS_FILE
    inner = hb.StandInEmbedder()

    def embedder(texts, model):  # another agent call writes the cache while this one embeds
        cache = json.loads(path.read_text(encoding="utf-8"))
        cache["query_vectors"]["a made-up query of another call"] = [1.0, 0.0]
        path.write_text(json.dumps(cache), encoding="utf-8")
        return inner(texts, model)

    embedding_tool(files, embedder)(ctx, "a1", [COLUMN_REFLUX])
    queries = json.loads(path.read_text(encoding="utf-8"))["query_vectors"]
    assert "a made-up query of another call" in queries and len(queries) == 3


def test_cached_vectors_of_another_length_end_exact_only(files, ctx):
    embedding_tool(files)(ctx, "a1", [HEATER_OUT])
    path = ctx.log_dir / hb.VECTORS_FILE
    cache = json.loads(path.read_text(encoding="utf-8"))
    cache["card_vectors"] = {key: [1.0, 0.0] for key in cache["card_vectors"]}
    path.write_text(json.dumps(cache), encoding="utf-8")
    got = embedding_tool(files)(ctx, "a1", [COLUMN_REFLUX])  # a new query, embedded at the stand-in's length
    assert got.mode == "exact_only" and got.ids == ("SI-04",)
    assert "not of one length" in log_lines(ctx)[-1]["error"]


def test_the_log_line(files, ctx, capsys):
    embedding_tool(files)(ctx, "a1", [HEATER_OUT, COLUMN_REFLUX])
    first, second = log_lines(ctx)
    assert tuple(first) == hb.LOG_FIELDS and tuple(second) == hb.LOG_FIELDS
    assert (first["seq"], second["seq"]) == (1, 2)
    assert first["time_utc"].endswith("Z")
    assert first["agent"] == "a1" and (first["query_index"], first["queries_in_call"]) == (0, 2)
    assert (first["unit_kind"], first["hysys_type"], first["decision"]) == HEATER_OUT
    assert (first["match_unit_kind"], first["match_topic"], first["problem"]) == ("heater", "outlet_temperature", None)
    book = {card.card_id: card for card in hb.FIXTURE_CARDS}

    def entry(card_id, stage, score):  # the book and the locator stay in the log (section 3, items 7 and 9)
        return {"card_id": card_id, "stage": stage, "score": score, "source": book[card_id].source, "locator": book[card_id].locator}

    assert first["returned"] == [
        entry("SI-05", "exact", None),
        entry("SI-06", "exact", None),
        entry("SI-08", "nearest", 0.8),
        entry("SI-09", "nearest", 0.2),
        entry("SI-01", "nearest", 0.0),
    ]
    assert first["returned"][0]["locator"] == f"{hb.STAND_IN_PREFIX} rule 5"
    assert first["cut"] == [] and first["mode"] == "embedding" and first["embedding_model"] == MODEL
    assert (first["cards_for_query"], second["cards_for_query"]) == (5, 4)
    assert first["cards_for_call"] == second["cards_for_call"] == 9
    assert (first["k"], first["max_cards_per_decision"], first["max_cards_per_call"]) == (
        hb.K_NEAREST, hb.MAX_CARDS_PER_DECISION, hb.MAX_CARDS_PER_CALL
    )
    assert first["over_cap"] is False and second["over_cap"] is False
    assert first["deadline_s"] == 60.0
    assert isinstance(first["latency_s"], float) and first["latency_s"] >= 0 and first["error"] is None
    assert first["error_class"] is None and second["error_class"] is None
    assert first["embedded_texts"] == 11
    assert first["card_file_sha256"] == hashlib.sha256(files[0].read_bytes()).hexdigest()
    assert (first["card_file_error"], first["cards_refused"]) == (None, 2)
    # the refused cards: the file name and the line number of each, no value of the file (e_ktool1)
    refused = [f"{hb.CARDS_CSV.name} line 11", f"{hb.CARDS_CSV.name} line 12"]
    assert first["cards_refused_lines"] == second["cards_refused_lines"] == refused
    assert hb.load_cards(*files).refused_lines == tuple(refused)
    assert capsys.readouterr().err.count(
        f"handbook: the card file: loaded; 2 card(s) or line(s) refused ({', '.join(refused)});"
        " a refused card is shown to no agent (the log names each)\n"
    ) == 1


def test_refused_lines_are_bounded_and_hold_no_value(files, ctx):
    """The readers' e_ktool1: the log names a refused card or line by its file and its line
    only; ``cards_refused`` counts every refusal, ``cards_refused_lines`` keeps the first
    MAX_REFUSED_LINES."""
    def change(rows):
        made_up = [{**rows[0], "card_id": f"SI-{60 + index}", "unit_kind": "made_up_free_text"} for index in range(48)]
        return [*rows, *made_up, {**rows[0], "card_id": "made up id!"}]

    rewrite_cards(files[0], change)
    loaded = hb.load_cards(*files)
    assert len(loaded.problems) == len(loaded.refused_lines) == 51  # the fixture's two and 49 made-up rows
    assert sum("(no id of the id shape)" in problem for problem in loaded.problems) == 1
    assert not any("made up id" in problem for problem in loaded.problems)
    make_tool(files)(ctx, "a1", [HEATER_OUT])
    (line,) = log_lines(ctx)
    assert line["cards_refused"] == 51 and len(line["cards_refused_lines"]) == hb.MAX_REFUSED_LINES == 50
    assert line["cards_refused_lines"] == [f"{hb.CARDS_CSV.name} line {number}" for number in range(11, 61)]
    raw = (ctx.log_dir / hb.LOG_FILE).read_text(encoding="utf-8")
    assert "made_up_free_text" not in raw and "made up id" not in raw


def test_a_line_of_the_fixed_list_that_covers_no_card_is_named_by_its_file_and_line(files):
    with open(files[1], "a", encoding="utf-8", newline="") as handle:
        handle.write(",,11,9,1,made up for tests\n")
    assert hb.load_cards(*files).refused_lines == (
        f"{hb.SOURCES_CSV.name} line 3", f"{hb.CARDS_CSV.name} line 11", f"{hb.CARDS_CSV.name} line 12"
    )


def test_the_log_is_written_in_ascii(files, ctx):
    gone = files[0].with_name("cards_\u00e9.csv")  # a made-up name outside ASCII, of no file
    hb.HandbookTool(cards_csv=gone, sources_csv=files[1], left_out_csv=files[2])(ctx, "a1", [HEATER_OUT])
    assert (ctx.log_dir / hb.LOG_FILE).read_bytes().isascii()
    (line,) = log_lines(ctx)
    assert line["card_file_error"] == "cards_\u00e9.csv: no card file" and line["error_class"] is None


@pytest.mark.parametrize(
    ("agent", "query", "problem"),
    [
        ("builder", (None, "heaterop", "Widget E-1 outlet"), "the field decision is not an identifier (a closed field)"),
        ("builder", ("Widget", "T100", "widget_fraction"), hb.NOT_IN_TABLE),  # shaped as identifiers, on no list
        ("a1", ("heater\n", "heaterop", "outlet_temperature"), "the field unit_kind is not an identifier (a closed field)"),
        ("Widget E-1 outlet", HEATER_OUT, hb.NO_WIRED_AGENT),
    ],
)
def test_no_free_text_reaches_the_log(files, ctx, agent, query, problem):
    got = embedding_tool(files)(ctx, agent, [query, (None, "heaterop", "duty")])
    assert got.by_query[0] == ()
    (line, _) = log_lines(ctx)
    assert line["problem"] == problem and line["returned"] == [] and line["match_topic"] is None
    assert line["agent"] == (agent if agent in hb.AGENTS else None)
    assert line["unit_kind"] in (None, "heater") and line["hysys_type"] in (None, "heaterop")
    raw = (ctx.log_dir / hb.LOG_FILE).read_text(encoding="utf-8")
    for text in ("Widget", "E-1", "T100", "widget_fraction", "heater\\n"):
        assert text not in raw


def test_a_call_with_no_resolvable_query_makes_no_embedding_call(files, ctx):
    embedder, pins = hb.StandInEmbedder(), Pins()
    got = embedding_tool(files, embedder, pins)(ctx, "basis", [("column", "distillation", "reflux_ratio")])
    assert got.ids == () and got.mode == "exact_only"
    assert embedder.calls == [] and pins.calls == []
    assert not (ctx.log_dir / hb.VECTORS_FILE).exists()
    (line,) = log_lines(ctx)
    assert line["problem"] == hb.NOT_IN_TABLE and line["error"] is None
    assert (line["unit_kind"], line["hysys_type"], line["decision"]) == ("column", "distillation", None)


def test_the_cap_per_decision_never_cuts_an_exact_card(files, ctx, monkeypatch):
    monkeypatch.setattr(hb, "MAX_CARDS_PER_DECISION", 1)
    got = make_tool(files)(ctx, "reviewer", [("column", "distillation", "review")])  # the guard: exact only
    assert got.by_query == (("SI-01", "SI-02", "SI-03", "SI-04", "SI-06"),)
    (line,) = log_lines(ctx)
    assert line["cut"] == [] and line["over_cap"] is True
    assert (line["cards_for_query"], line["cards_for_call"], line["max_cards_per_decision"]) == (5, 5, 1)


def test_the_review_leaves_each_undecided_topic_to_stage_two(tmp_path, ctx):
    """Amendment 125, section 6: a card of each topic that no wired agent decides is not returned
    for ``review`` by stage 1, and can still be returned by stage 2."""
    assert hb.UNDECIDED_TOPICS == ("sizing", "structure", "general")
    extra = tuple(
        hb.Card(f"SI-{n}", "column", topic, f"A made-up rule for tests on a made-up {topic} choice.",
                f"made_up_{topic}", "-", None, None, None, hb.STAND_IN_SOURCE, f"{hb.STAND_IN_PREFIX} rule {n}")
        for n, topic in ((12, "structure"), (13, "general"))
    )
    files = hb.write_fixture_files(tmp_path / "files", (*hb.FIXTURE_CARDS, *extra))
    undecided = {"SI-07": "sizing", "SI-12": "structure", "SI-13": "general"}
    loaded = hb.load_cards(*files)
    assert {card.card_id: card.topic for card in loaded.cards if card.topic in hb.UNDECIDED_TOPICS} == undecided
    review = ("column", "distillation", "review")

    exact = make_tool(files)(ctx, "reviewer", [review])  # the guard: stage 1 only
    assert exact.mode == "exact_only" and exact.ids == ("SI-01", "SI-02", "SI-03", "SI-04", "SI-06")

    got = embedding_tool(files)(ctx, "reviewer", [review])
    stages = {card["card_id"]: card["stage"] for card in got.cards}
    assert got.mode == "embedding"
    assert [card_id for card_id, stage in stages.items() if stage == "exact"] == list(exact.ids)
    assert {card_id: stages.get(card_id) for card_id in undecided} == dict.fromkeys(undecided, "nearest")
    assert hb.cap_bounds(loaded.cards) == (5, 11)  # the bound per decision counts no undecided card


@pytest.mark.parametrize(
    ("cap", "ids", "over"),
    [
        (1, ("SI-05", "SI-06"), True),
        (2, ("SI-05", "SI-06"), False),
        (3, ("SI-05", "SI-06", "SI-08"), False),
        (5, ("SI-05", "SI-06", "SI-08", "SI-09", "SI-01"), False),
    ],
)
def test_the_cap_per_decision_bounds_the_stage_two_cards(files, ctx, monkeypatch, cap, ids, over):
    monkeypatch.setattr(hb, "MAX_CARDS_PER_DECISION", cap)
    got = embedding_tool(files)(ctx, "a1", [HEATER_OUT])
    assert got.mode == "embedding" and got.by_query == (ids,)
    (line,) = log_lines(ctx)
    assert line["cut"] == [] and line["over_cap"] is over


def test_the_cap_per_call_cuts_stage_two_cards_only(files, ctx, monkeypatch):
    monkeypatch.setattr(hb, "MAX_CARDS_PER_CALL", 2)
    got = embedding_tool(files)(ctx, "a1", [HEATER_OUT, COLUMN_REFLUX])
    assert got.ids == ("SI-05", "SI-06", "SI-04")  # three exact cards: past the cap, all shown
    assert all(card["stage"] == "exact" for card in got.cards)
    first, second = log_lines(ctx)
    assert first["cut"] == ["SI-08", "SI-09", "SI-01"] and second["cut"] == ["SI-02", "SI-03", "SI-07"]
    assert first["over_cap"] is True and second["over_cap"] is True
    assert (first["cards_for_query"], second["cards_for_query"], first["cards_for_call"]) == (2, 1, 3)


def test_the_caps_margin_check_fails_on_four_made_up_cards(tmp_path, monkeypatch):
    loaded = hb.load_cards(*hb.write_fixture_files(tmp_path / "four", hb.FIXTURE_CARDS[:4]))
    assert [card.card_id for card in loaded.cards] == ["SI-01", "SI-02", "SI-03", "SI-04"]
    assert hb.cap_bounds(loaded.cards) == (4, 4)  # column: three cards and the one of any
    assert hb.cap_bounds(hb.STAND_IN_CARDS) == (5, 7)  # SI-07, of the topic sizing, is not counted
    assert hb.cap_margin_problems(loaded.cards) == [] and hb.label_margin_problem(loaded.cards) is None
    monkeypatch.setattr(hb, "MAX_CARDS_PER_DECISION", 3)
    monkeypatch.setattr(hb, "MAX_CARDS_PER_CALL", 3)
    monkeypatch.setattr(hb, "MAX_LABEL_CHARS", 3)
    problems = hb.cap_margin_problems(loaded.cards)
    assert len(problems) == 2
    assert "bound_per_decision (4)" in problems[0] and "bound_per_call (4)" in problems[1]
    longest = max(len(text) for card in loaded.cards for text in (card.quantity, card.unit))
    assert hb.label_margin_problem(loaded.cards) == f"the label limit (3) is below three times the longest label ({longest})"


# -- failures: every retrieval of the agent call is exact_only ----------------------------------------


@pytest.mark.parametrize(
    ("embedder", "words"),
    [
        (hb.StandInEmbedder(error=RuntimeError("a made-up failure")), "RuntimeError: a made-up failure"),
        (hb.StandInEmbedder(vectors=lambda texts: [[1.0]]), "1 vectors for 11 texts"),
        (hb.StandInEmbedder(vectors=lambda texts: [[1.0] * (1 + i % 2) for i in range(len(texts))]), "different lengths"),
        (hb.StandInEmbedder(vectors=lambda texts: [[float("nan")]] * len(texts)), "not finite"),
        (hb.StandInEmbedder(vectors=lambda texts: ["abc"] * len(texts)), "no list of lists of numbers"),
        (hb.StandInEmbedder(vectors=lambda texts: None), "no list of lists of numbers"),
        (hb.StandInEmbedder(vectors=lambda texts: [[10**400]] * len(texts)), "no list of lists of numbers"),
    ],
)
def test_a_failed_embedding_call_ends_exact_only(files, ctx, embedder, words):
    got = embedding_tool(files, embedder)(ctx, "a1", [HEATER_OUT, COLUMN_REFLUX])
    assert got.mode == "exact_only"
    assert got.by_query == (("SI-05", "SI-06"), ("SI-04",))
    assert got.record["embedding_model"] is None and got.record["mode"] == "exact_only"
    for line in log_lines(ctx):
        assert line["mode"] == "exact_only" and words in line["error"]
        assert line["embedding_model"] == MODEL and all(item["stage"] == "exact" for item in line["returned"])
    assert not (ctx.log_dir / hb.VECTORS_FILE).exists()


def test_any_error_in_stage_two_ends_exact_only_with_the_exact_cards(files, ctx, monkeypatch):
    def broken(*args):
        raise KeyError("a made-up key")

    monkeypatch.setattr(hb, "query_embed_text", broken)
    got = embedding_tool(files)(ctx, "a1", [HEATER_OUT, COLUMN_REFLUX])
    assert got.mode == "exact_only" and got.by_query == (("SI-05", "SI-06"), ("SI-04",))
    for line in log_lines(ctx):
        assert line["error"].startswith("stage 2 failed: KeyError") and line["mode"] == "exact_only"


def test_the_deadline_ends_the_call_exact_only(files, ctx, monkeypatch):
    monkeypatch.setattr(hb, "EMBED_DEADLINE_S", 0.05)
    started = time.monotonic()
    got = embedding_tool(files, hb.StandInEmbedder(delay_s=2.0))(ctx, "a1", [HEATER_OUT])
    assert time.monotonic() - started < 1.5
    assert got.mode == "exact_only" and got.ids == ("SI-05", "SI-06")
    (line,) = log_lines(ctx)
    assert line["error"].startswith("deadline: no vectors within 0.05 s")
    assert line["deadline_s"] == 0.05
    assert line["latency_s"] < 1.5 and line["embedded_texts"] == 10


def test_the_deadline_grows_with_the_requests_of_the_call():
    assert hb.deadline_for(0) == hb.deadline_for(1) == hb.deadline_for(256) == 60.0
    assert hb.deadline_for(257) == hb.deadline_for(512) == 120.0
    assert hb.deadline_for(513) == 180.0


def test_a_pin_that_is_not_kept_ends_exact_only_before_any_call(files, ctx):
    embedder, pins = hb.StandInEmbedder(), Pins(error=RuntimeError("pinned another model"))
    got = embedding_tool(files, embedder, pins)(ctx, "a1", [HEATER_OUT])
    assert got.mode == "exact_only" and got.ids == ("SI-05", "SI-06")
    assert embedder.calls == []
    (line,) = log_lines(ctx)
    assert line["error"] == "the embedding pin: RuntimeError: pinned another model"


def test_without_the_harness_pin_stage_two_does_not_run(files, ctx, monkeypatch):
    monkeypatch.delattr(_harness, "keep_embedding_pin", raising=False)
    embedder = hb.StandInEmbedder()
    got = make_tool(files, embedder=embedder, model=MODEL)(ctx, "a1", [HEATER_OUT])
    assert got.mode == "exact_only" and embedder.calls == []
    (line,) = log_lines(ctx)
    assert "no keep_embedding_pin" in line["error"]


def test_the_harness_pin(files, ctx):
    if not hasattr(_harness, "keep_embedding_pin"):
        pytest.skip("B-S2's keep_embedding_pin is not in this build")
    first = make_tool(files, embedder=hb.StandInEmbedder(), model=MODEL)(ctx, "a1", [HEATER_OUT])
    pin_path = ctx.log_dir / _harness.PIN_FILE
    pin = json.loads(pin_path.read_text(encoding="utf-8"))
    assert first.mode == "embedding"
    assert pin[hb.PIN_KEY]["model"] == MODEL and "fixed_at_utc" in pin[hb.PIN_KEY]
    assert hb.PIN_KEY not in pin["agents"]
    other = make_tool(files, embedder=hb.StandInEmbedder(), model="another-stand-in")(ctx, "a1", [HEATER_OUT])
    assert other.mode == "exact_only"
    assert "the embedding pin" in log_lines(ctx)[-1]["error"]
    assert json.loads(pin_path.read_text(encoding="utf-8"))[hb.PIN_KEY]["model"] == MODEL


# -- the guard of the fork's embedder -----------------------------------------------------------------


def test_the_forks_embedder_is_never_called_under_pytest(files, ctx):
    ctx.live = True
    pins = Pins()
    got = make_tool(files, pin_keeper=pins)(ctx, "a1", [HEATER_OUT])
    assert got.mode == "exact_only" and got.ids == ("SI-05", "SI-06") and pins.calls == []
    (line,) = log_lines(ctx)
    assert line["error"] == "no live embedding call under pytest" and line["embedding_model"] is None


@pytest.mark.parametrize(
    ("live", "flag", "words"),
    [
        (False, "1", "the context is not live"),
        (True, None, "S2S_OPTIM_LIVE_LLM is not 1"),
        (True, "0", "S2S_OPTIM_LIVE_LLM is not 1"),
    ],
)
def test_the_guard_needs_the_live_flag_and_the_environment(files, ctx, monkeypatch, live, flag, words):
    monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)
    if flag is None:
        monkeypatch.delenv(hb.LIVE_ENV, raising=False)
    else:
        monkeypatch.setenv(hb.LIVE_ENV, flag)
    ctx.live = live
    got = make_tool(files, pin_keeper=Pins())(ctx, "a1", [HEATER_OUT])
    assert got.mode == "exact_only"
    assert words in log_lines(ctx)[0]["error"]


def test_a_live_call_uses_the_forks_embedder_and_model(files, ctx, monkeypatch):
    from sketch2sim import config, llm

    monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)
    monkeypatch.setenv(hb.LIVE_ENV, "1")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)  # were the patch below bypassed, the fork's call fails closed
    stand_in = hb.StandInEmbedder()
    monkeypatch.setattr(llm, "embed_texts", stand_in)
    ctx.live = True
    pins = Pins()
    got = make_tool(files, pin_keeper=pins)(ctx, "a1", [HEATER_OUT])
    assert got.mode == "embedding" and len(stand_in.calls) == 1
    assert pins.calls == [(ctx.log_dir, config.EMBEDDING_MODEL)]
    assert got.record["embedding_model"] == config.EMBEDDING_MODEL


# -- the entry point ----------------------------------------------------------------------------------


def test_no_log_folder_no_file_and_no_embedding(files, tmp_path):
    embedder = hb.StandInEmbedder()
    got = embedding_tool(files, embedder)(None, "a1", [HEATER_OUT])
    assert got.mode == "exact_only" and got.ids == ("SI-05", "SI-06") and got.seqs == ()
    assert embedder.calls == []
    assert [path.name for path in tmp_path.iterdir()] == ["files"]  # nothing written beside the three files
    assert sorted(path.name for path in (tmp_path / "files").iterdir()) == sorted(path.name for path in files)


def test_a_retrieval_never_raises(files, ctx, monkeypatch, capsys):
    def broken(*args, **kwargs):
        raise RuntimeError("a made-up crash")

    sha256 = make_tool(files).load().sha256
    reads, load_cards = [], hb.load_cards
    monkeypatch.setattr(hb, "load_cards", lambda *args: reads.append(args) or load_cards(*args))
    monkeypatch.setattr(hb, "exact_matches", broken)  # a failure after the card file loaded
    got = embedding_tool(files)(ctx, "a1", [HEATER_OUT, COLUMN_REFLUX])
    assert len(reads) == 1  # the failure branch keeps the file that the call read; no second read
    assert got.by_query == ((), ()) and got.ids == () and got.mode == "exact_only" and got.block == ""
    assert got.record["error_class"] == "RuntimeError" and got.seqs == (1, 2) and got.record["seqs"] == [1, 2]
    assert got.record["card_file_sha256"] == sha256 and got.record["embedding_model"] is None
    lines = log_lines(ctx)
    assert [(line["seq"], line["query_index"], line["mode"]) for line in lines] == [(1, 0, "exact_only"), (2, 1, "exact_only")]
    assert [line["problem"] for line in lines] == [hb.TOOL_FAILED, hb.TOOL_FAILED]
    assert all(line["error"] == "the tool failed: RuntimeError" for line in lines)
    assert all(line["error_class"] == "RuntimeError" for line in lines)
    assert all(line["card_file_sha256"] == sha256 and line["returned"] == [] for line in lines)
    # the card file as the failing call loaded it: its refusals too
    assert all((line["card_file_error"], line["cards_refused"], len(line["cards_refused_lines"])) == (None, 2, 2) for line in lines)
    assert "the retrieval failed" in capsys.readouterr().err
    monkeypatch.setattr(hb, "load_cards", broken)  # the loader itself fails: no SHA-256 to keep
    again = embedding_tool(files)(ctx, "a1", [HEATER_OUT])
    assert again.record["error_class"] == "RuntimeError" and again.record["card_file_sha256"] is None
    assert again.seqs == (3,) and log_lines(ctx)[-1]["card_file_sha256"] is None
    assert log_lines(ctx)[-1]["error_class"] == "RuntimeError"
    assert hb.HandbookTool()(ctx, "a1", None).by_query == ()


def test_the_failure_branch_survives_an_error_that_cannot_be_printed(files, ctx, monkeypatch, capsys):
    class Unprintable(Exception):
        def __str__(self):
            raise RuntimeError("a made-up error of str")

    def broken(*args, **kwargs):
        raise Unprintable()

    monkeypatch.setattr(hb, "exact_matches", broken)
    got = make_tool(files)(ctx, "a1", [HEATER_OUT])
    assert got.ids == () and got.mode == "exact_only" and got.record["error_class"] == "Unprintable"
    assert got.seqs == (1,) and log_lines(ctx)[0]["error_class"] == "Unprintable"
    assert "handbook: the retrieval failed (Unprintable); no card is shown" in capsys.readouterr().err


def test_queries_that_raise_when_read_give_no_card(files, ctx):
    def queries():
        yield HEATER_OUT
        raise ValueError("a made-up error of the caller's queries")

    got = embedding_tool(files)(ctx, "a1", queries())
    assert got.by_query == () and got.ids == () and got.record["error_class"] == "ValueError"
    assert got.record["card_file_sha256"] is None  # the call failed before it loaded the card file


def test_a_log_that_cannot_be_written_leaves_the_cards(files, ctx, capsys):
    (ctx.log_dir / hb.LOG_FILE).mkdir(parents=True)  # a folder where the log file would be
    got = make_tool(files)(ctx, "a1", [HEATER_OUT])
    assert got.ids == ("SI-05", "SI-06") and got.seqs == () and got.record["seqs"] == []
    assert "the log was not written" in capsys.readouterr().err


def test_a_torn_last_line_of_the_log_is_passed_over(files, ctx):
    tool = make_tool(files)
    tool(ctx, "a1", [HEATER_OUT])
    path = ctx.log_dir / hb.LOG_FILE
    torn = b'{"seq": 2, "agent": "a1", "cut short \xe2\x82'  # a write cut short, inside a character
    with open(path, "ab") as handle:
        handle.write(torn)
    second, third = tool(ctx, "a1", [HEATER_OUT]), tool(ctx, "a1", [HEATER_OUT])
    assert (second.seqs, third.seqs) == ((2,), (3,))
    lines = path.read_bytes().split(b"\n")
    assert lines[1] == torn and lines[-1] == b""
    assert [json.loads(line)["seq"] for line in lines if line and line != torn] == [1, 2, 3]


def test_retrieve_is_the_tool_with_its_defaults(files, ctx, monkeypatch):
    monkeypatch.setattr(hb, "CARDS_CSV", files[0])
    monkeypatch.setattr(hb, "SOURCES_CSV", files[1])
    monkeypatch.setattr(hb, "LEFT_OUT_CSV", files[2])
    queries = hb.basis_queries(package=True, stages=True, feed_stage=True, column_type="distillation")
    got = hb.retrieve(ctx, "basis", queries)
    assert got.mode == "exact_only" and got.ids == ("SI-01", "SI-02", "SI-03") and got.seqs == (1, 2, 3)
    assert [line["seq"] for line in log_lines(ctx)] == [1, 2, 3]


def test_through_the_harness_hook(files, tmp_path):
    if not hasattr(_harness, "retrieve_cards"):
        pytest.skip("B-S2's handbook hook is not in this build")
    tool = embedding_tool(files)
    context = _harness.AgentContext(log_dir=tmp_path / "agents", cards=frozenset({"a1"}), handbook=tool)
    got = _harness.retrieve_cards(context, "a1", [hb.CardQuery(*HEATER_OUT)])
    assert isinstance(got, hb.Retrieval) and got.mode == "embedding"
    assert got.by_query == (("SI-05", "SI-06", "SI-08", "SI-09", "SI-01"),)
    assert _harness.retrieve_cards(context, "basis", [hb.CardQuery("any", None, "property_package")]) is None


def test_what_the_embedding_service_reads():
    card = {card.card_id: card for card in hb.FIXTURE_CARDS}["SI-09"]
    text = hb.card_embed_text(card)
    assert card.text in text and "pressure_drop" in text and "heater" in text
    assert card.source not in text and card.locator not in text and "60" not in text and "10.0" not in text
    query = hb.query_embed_text(hb.resolve("reviewer", ("column", "distillation", "review")), "review")
    assert query == "Design rule for the unit kind column, on any topic; decision review."
