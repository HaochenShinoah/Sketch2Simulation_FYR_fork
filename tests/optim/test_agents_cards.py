"""The handbook hook of the agents' harness, the off pins of B-S2's three wired agents, and the
steps that wire them (``briefs/HANDBOOK_RAG_2026-12-04.md``, sections 3 to 5; amendment 119,
119.3, 123.3). A fake model and B-S2's own stand-in retrieval with made-up cards: no test calls
the model or the embedding service. The steps that take K-S1's helpers (``agents.handbook``)
get K-S1's module where it is in the tree (a build) and a made-up module in its place where it
is not (B-S2's branch: the fixture ``tool_module``); the last tests pin B-S2's lines and that
made-up module against K-S1's module, and skip where it is not in the tree."""

from __future__ import annotations

import argparse
import ast
import dataclasses
import hashlib
import importlib
import itertools
import json
import sys
import types
from pathlib import Path
from typing import NamedTuple

import pytest

import sketch2sim.optim.agents as agents_package
from sketch2sim.optim.agents import _harness as h
from sketch2sim.optim.agents import a1_slots
from sketch2sim.optim.agents import a1_variables as a1
from sketch2sim.optim.agents import basis_agent as ba
from sketch2sim.optim.agents import live_check as lc
from sketch2sim.optim.agents import reviewer as rv
from sketch2sim.optim.agents._harness import (
    AgentContext,
    HarnessError,
    PinMismatch,
    run_agent,
)
from sketch2sim.optim.hysys.com_facts import load_registry
from tests.optim import test_agents_a1 as ta
from tests.optim import test_agents_a1_note as tn
from tests.optim import test_agents_basis as tb
from tests.optim import test_agents_reviewer as tr
from tests.optim.agents_guard import (
    ScriptedModel,
    no_live_llm,  # noqa: F401
)

pytestmark = pytest.mark.usefixtures("no_live_llm")

SCHEMA = {
    "type": "object",
    "properties": {
        "choice": {"type": "string", "enum": ["left", "right"]},
        "size": {"type": "number"},
        "note": {"type": ["string", "null"]},
    },
    "required": ["choice", "size", "note"],
    "additionalProperties": False,
}
GOOD = {"choice": "left", "size": 2.0, "note": None}
RETRIEVALS = {"seqs": [1, 2], "ids": ["MADE-01", "MADE-02"], "mode": "exact_only"}

TODAY_RECORD_KEYS = (
    "format", "agent", "call_id", "harness_version", "code_commit", "started_utc", "finished_utc",
    "mode", "live", "pin", "schema_name", "schema_sha256", "schema", "inputs_sha256",
    "system_prompt_sha256", "user_prompt_sha256", "n_images", "book", "source", "fallback_reason",
    "tries", "try_outcomes", "errors", "accepted_try", "answer", "value", "transcript",
)
"""The keys of a call record before the hook, in their order (a call without a wall budget)."""


def call(ctx, agent="basis", **kwargs):
    return run_agent(
        agent=agent,
        ctx=ctx,
        system_prompt="You pick a side and a size.",
        user_prompt="Pick a side and a size between 0 and 10.",
        schema=SCHEMA,
        schema_name="pick",
        validate=lambda answer: ((answer["choice"], answer["size"]), []),
        fallback=lambda reason: ("fallback", reason),
        **kwargs,
    )


def record(log_dir: Path, outcome) -> dict:
    return json.loads((log_dir / f"{outcome.agent}_{outcome.call_id}.json").read_text(encoding="utf-8"))


def lines(log_dir: Path) -> list[dict]:
    return [json.loads(x) for x in (log_dir / h.LOG_FILE).read_text(encoding="utf-8").splitlines()]


@pytest.fixture
def log_dir(tmp_path: Path) -> Path:
    return tmp_path / "run" / "agents"


# -- the two context fields ---------------------------------------------------------------------


def test_the_context_gets_two_fields_whose_defaults_name_no_agent(tmp_path):
    ctx = AgentContext(tmp_path)
    assert ctx.cards == frozenset() and ctx.handbook is None
    assert [f.name for f in dataclasses.fields(AgentContext)][-3:] == ["book", "cards", "handbook"]
    assert AgentContext(tmp_path, True).live is True  # the two-argument use does not change
    on = dataclasses.replace(ctx, cards=frozenset({"a1"}))  # as the search sets the switch
    assert on.cards == frozenset({"a1"}) and on.log_dir == ctx.log_dir and ctx.cards == frozenset()
    assert h.CARD_AGENTS == ("basis", "a1", "reviewer", "builder")


@pytest.mark.parametrize(
    "cards",
    [frozenset({"A1"}), frozenset({"A2"}), frozenset({"a3"}), frozenset({"reader"}), {"basis"}, ["basis"], "basis",
     frozenset({1})],
)
def test_the_switch_is_a_frozenset_of_the_wired_agents_names(tmp_path, cards):
    with pytest.raises(HarnessError):
        AgentContext(tmp_path, cards=cards)


def test_the_handbook_field_is_a_callable_or_none(tmp_path):
    with pytest.raises(HarnessError, match="callable"):
        AgentContext(tmp_path, handbook="sketch2sim.optim.agents.handbook")
    assert AgentContext(tmp_path, handbook=lambda ctx, agent, queries: None).handbook is not None


# -- run_agent's retrievals and the call record ------------------------------------------------


@pytest.mark.parametrize("cards", [frozenset(), frozenset({"reviewer", "a1"})])
def test_an_off_call_writes_todays_record_log_line_and_pin(log_dir, cards):
    out = call(AgentContext(log_dir=log_dir, call=ScriptedModel(GOOD), cards=cards))
    assert out.source == "llm"
    assert tuple(record(log_dir, out)) == TODAY_RECORD_KEYS
    (line,) = lines(log_dir)
    assert tuple(line) == h.TRY_FIELDS
    assert list(json.loads((log_dir / h.PIN_FILE).read_text(encoding="utf-8"))) == ["format", "agents"]


def test_an_on_call_records_the_switch_and_its_retrievals_beside_book(log_dir):
    ctx = AgentContext(log_dir=log_dir, call=ScriptedModel(GOOD), cards=frozenset({"reviewer", "basis"}))
    out = call(ctx, retrievals=RETRIEVALS)
    rec = record(log_dir, out)
    keys = list(rec)
    at = keys.index("book")
    assert keys[at + 1:at + 3] == ["cards", "retrievals"]
    assert tuple(k for k in keys if k not in ("cards", "retrievals")) == TODAY_RECORD_KEYS
    assert rec["cards"] == ["basis", "reviewer"]  # the switch, in the profile's order
    assert rec["retrievals"] == RETRIEVALS
    assert rec["format"] == h.RECORD_FORMAT  # the record format's name never changes
    assert [r["call_id"] for r in h.read_records(log_dir)] == [out.call_id]
    (line,) = lines(log_dir)
    assert tuple(line) == h.TRY_FIELDS  # the log line has no card field
    pin = json.loads((log_dir / h.PIN_FILE).read_text(encoding="utf-8"))
    assert list(pin) == ["format", "agents"]  # the hook writes no embedding key by itself


def test_a1_is_named_a1_in_the_switch_and_A1_in_the_harness(log_dir):
    ctx = AgentContext(log_dir=log_dir, call=ScriptedModel(GOOD), cards=frozenset({"a1"}))
    out = call(ctx, agent="A1", retrievals=RETRIEVALS)
    assert record(log_dir, out)["cards"] == ["a1"]


@pytest.mark.parametrize(
    "agent, cards",
    [
        ("basis", frozenset()),
        ("basis", frozenset({"a1"})),
        ("A1", frozenset({"basis"})),
        ("a1", frozenset({"a1"})),  # the harness's name of A1 is "A1"
        ("A2", frozenset({"basis", "a1", "reviewer", "builder"})),
        ("reader", frozenset({"builder"})),
    ],
)
def test_retrievals_of_an_agent_that_is_off_are_refused_before_any_try(log_dir, agent, cards):
    fake = ScriptedModel(GOOD)
    with pytest.raises(HarnessError, match="only when the switch names the agent"):
        call(AgentContext(log_dir=log_dir, call=fake, cards=cards), agent=agent, retrievals=RETRIEVALS)
    assert fake.calls == [] and not log_dir.exists()


def test_retrievals_are_a_mapping(log_dir):
    fake = ScriptedModel(GOOD)
    with pytest.raises(HarnessError, match="mapping"):
        call(AgentContext(log_dir=log_dir, call=fake, cards=frozenset({"basis"})), retrievals=[1, 2])
    assert fake.calls == []


# -- the embedding pin ---------------------------------------------------------------------------


def test_the_embedding_model_is_one_top_level_key_of_the_pin_kept_once(log_dir):
    entry = h.keep_embedding_pin(log_dir, "made-up-embedding-1")
    pin = json.loads((log_dir / h.PIN_FILE).read_text(encoding="utf-8"))
    assert list(pin) == ["format", "agents", h.EMBEDDING_KEY] and pin["agents"] == {}
    assert pin[h.EMBEDDING_KEY] == entry and list(entry) == ["model", "fixed_at_utc"]
    assert entry["model"] == "made-up-embedding-1"
    assert h.keep_embedding_pin(log_dir, "made-up-embedding-1") == entry  # the same model: kept as it is
    before = (log_dir / h.PIN_FILE).read_bytes()
    with pytest.raises(PinMismatch, match="embedding"):
        h.keep_embedding_pin(log_dir, "made-up-embedding-2")
    assert (log_dir / h.PIN_FILE).read_bytes() == before
    # an agent's first call afterwards adds its entry under agents and keeps the key
    call(AgentContext(log_dir=log_dir, call=ScriptedModel(GOOD), cards=frozenset({"basis"})), retrievals=RETRIEVALS)
    pin = h.read_pin(log_dir)
    assert pin[h.EMBEDDING_KEY] == entry and list(pin["agents"]) == ["basis"]
    assert h.EMBEDDING_KEY not in pin["agents"]["basis"]


def test_the_embedding_key_joins_a_pin_that_holds_agents_and_changes_none_of_them(log_dir):
    call(AgentContext(log_dir=log_dir, call=ScriptedModel(GOOD)), agent="A2")
    agents_before = h.read_pin(log_dir)["agents"]
    h.keep_embedding_pin(log_dir, "made-up-embedding-1")
    pin = h.read_pin(log_dir)
    assert pin["agents"] == agents_before and pin[h.EMBEDDING_KEY]["model"] == "made-up-embedding-1"


@pytest.mark.parametrize("model", ["", "  ", None, 7])
def test_the_embedding_model_is_a_name(log_dir, model):
    with pytest.raises(HarnessError):
        h.keep_embedding_pin(log_dir, model)
    assert not (log_dir / h.PIN_FILE).exists()


# -- retrieve_cards --------------------------------------------------------------------------------


class StandIn:
    """A stand-in retrieval: returns an object with the contract's attributes, never a card."""

    def __init__(self):
        self.calls = []

    def __call__(self, ctx, agent, queries):
        self.calls.append((ctx, agent, queries))
        return types.SimpleNamespace(
            cards=(), ids=(), by_query=tuple(() for _ in queries), block="", mode="exact_only", seqs=(),
            record={"seqs": [], "ids": []},
        )


def test_no_retrieval_while_the_switch_does_not_name_the_agent(tmp_path):
    stand_in = StandIn()
    ctx = AgentContext(tmp_path, cards=frozenset({"a1"}), handbook=stand_in)
    assert h.retrieve_cards(ctx, "basis", [("any", None, "property_package")]) is None
    assert stand_in.calls == []
    assert h.cards_on(ctx, "a1") and not h.cards_on(ctx, "basis")
    with pytest.raises(HarnessError):
        h.cards_on(ctx, "A1")
    with pytest.raises(HarnessError):
        h.retrieve_cards(ctx, "A2", [])


def test_the_retrieval_gets_the_context_the_agent_and_the_queries_as_a_list(tmp_path):
    stand_in = StandIn()
    ctx = AgentContext(tmp_path, cards=frozenset({"basis"}), handbook=stand_in)
    queries = [("any", None, "property_package"), ("column", "distillation", "stage_count")]
    got = h.retrieve_cards(ctx, "basis", tuple(queries))
    ((seen_ctx, agent, seen),) = stand_in.calls
    assert seen_ctx is ctx and agent == "basis" and seen == queries and isinstance(seen, list)
    assert got.mode == "exact_only" and got.block == ""


def test_without_a_callable_the_tool_is_imported_inside_the_call_and_only_when_on(tmp_path, monkeypatch):
    name = "sketch2sim.optim.agents.handbook"
    stand_in = StandIn()
    made_up = types.ModuleType(name)
    made_up.retrieve = stand_in
    monkeypatch.setitem(sys.modules, name, made_up)
    monkeypatch.setattr(agents_package, "handbook", made_up, raising=False)
    assert h.retrieve_cards(AgentContext(tmp_path), "reviewer", [("column", None, "review")]) is None
    assert stand_in.calls == []
    on = AgentContext(tmp_path, cards=frozenset({"reviewer"}))
    got = h.retrieve_cards(on, "reviewer", [("column", None, "review")])
    assert got.mode == "exact_only" and got.by_query == ((),)
    assert [(agent, queries) for _, agent, queries in stand_in.calls] == [("reviewer", [("column", None, "review")])]


class Boom(RuntimeError):
    """A made-up failure of a retrieval."""


def _raises(error):
    def retrieve(ctx, agent, queries):
        raise error

    return retrieve


def _returns(value):
    return lambda ctx, agent, queries: value


def failed_record(error_class):
    """The record of a failed retrieval (amendment 123, 123.3, item (a))."""
    return {
        "seqs": [], "ids": [], "mode": "exact_only", "card_file_sha256": None, "embedding_model": None,
        "error_class": error_class,
    }


@pytest.mark.parametrize(
    "tool, error",
    [
        (_raises(Boom("the service is down")), "Boom"),
        (_raises(TimeoutError()), "TimeoutError"),
        (_raises(PinMismatch("another embedding model")), "PinMismatch"),
        (_raises(ValueError("the service is down")), "ValueError"),
    ],
)
def test_every_exception_of_a_retrieval_gives_a_failed_retrieval_that_names_its_class(tmp_path, tool, error):
    """Section 3, item 11, as amended at 123: once the agent is on, retrieve_cards never raises;
    a failure gives the harness's failed retrieval: no card, the mode exact_only, the error's
    class and never its text."""
    ctx = AgentContext(tmp_path, cards=frozenset({"basis"}), handbook=tool)
    got = h.retrieve_cards(ctx, "basis", [("any", None, "property_package"), ("column", None, "feed_stage")])
    assert isinstance(got, h.FailedRetrieval) and got == h.failed_retrieval(error, 2)
    assert (got.cards, got.ids, got.by_query, got.block, got.mode, got.seqs) == ((), (), ((), ()), "", "exact_only", ())
    assert got.record == failed_record(error) and "service" not in json.dumps(got.record)
    assert h.card_ids(got) == () and h.cards_field(h.card_ids(got)) is None
    assert h.card_inputs(got) == {"handbook_cards_sha256": None, "handbook_embedding_model": None}


def test_a_made_up_tool_without_retrieve_gives_an_attribute_error(tmp_path, monkeypatch):
    """Amendment 123, 123.3, item (a): a tool module that has no retrieve is a failed retrieval."""
    made_up = types.ModuleType("sketch2sim.optim.agents.handbook")
    monkeypatch.setitem(sys.modules, made_up.__name__, made_up)
    monkeypatch.setattr(agents_package, "handbook", made_up, raising=False)
    got = h.retrieve_cards(AgentContext(tmp_path, cards=frozenset({"a1"})), "a1", [("column", None, "x")])
    assert isinstance(got, h.FailedRetrieval) and got == h.failed_retrieval("AttributeError", 1)
    assert got.record == failed_record("AttributeError")


def test_a_failed_retrieval_is_recorded_beside_book(log_dir):
    """Amendment 123, 123.3, item (a): run_agent(..., retrievals=got.record) on an on context
    writes a failed retrieval's record right after book, as it writes any retrieval's."""
    tool = _raises(ValueError("the service is down"))
    ctx = AgentContext(log_dir=log_dir, call=ScriptedModel(GOOD), cards=frozenset({"basis"}), handbook=tool)
    got = h.retrieve_cards(ctx, "basis", [("any", None, "property_package"), ("column", None, "feed_stage")])
    out = call(ctx, retrievals=got.record)
    rec = record(log_dir, out)
    keys = list(rec)
    at = keys.index("book")
    assert keys[at + 1 : at + 3] == ["cards", "retrievals"]
    assert rec["cards"] == ["basis"] and rec["retrievals"] == failed_record("ValueError")
    assert "service" not in json.dumps(rec["retrievals"]) and out.source == "llm"


NOT_READ = [("missing", "FileNotFoundError"), ("not_utf8", "UnicodeDecodeError")]
"""A card instruction file that does not read: held out by a build (missing), or saved in another
encoding (the review of 528d8485, finding 2), with the class of the error that its read raises."""


def card_lines_that_do_not_read(tmp_path, how):
    path = tmp_path / f"{how}.md"
    if how == "not_utf8":
        path.write_bytes("## Handbook cards\n\nA rule of d\u00e9sign.\n".encode("latin-1"))
    return path


@pytest.mark.parametrize("how", [how for how, _ in NOT_READ])
def test_card_lines_that_do_not_read_give_the_instruction_text_alone(tmp_path, how):
    path = card_lines_that_do_not_read(tmp_path, how)
    assert h.with_card_lines_where_read("The instructions.\n", path) == "The instructions.\n"
    good = tmp_path / "good.md"
    good.write_text("## Handbook cards\n", encoding="utf-8")
    assert h.with_card_lines_where_read("The instructions.\n", good) == "The instructions.\n\n## Handbook cards\n"


def test_the_wired_card_agents_are_those_whose_call_site_is_in_this_head():
    """Amendment 126 (the readers' flags-1 and flags-2): one tuple of the agents whose call site is in
    the build, in the order of CARD_AGENTS; the builder comes with step 4 (B-S1)."""
    assert h.WIRED_CARD_AGENTS == ("basis", "a1", "reviewer")
    assert [a for a in h.CARD_AGENTS if a in h.WIRED_CARD_AGENTS] == list(h.WIRED_CARD_AGENTS)
    assert "WIRED_CARD_AGENTS" in h.__all__ and ba.WIRED_CARD_AGENTS is h.WIRED_CARD_AGENTS


def test_the_failed_retrieval_takes_an_exception_or_its_class_name():
    assert h.failed_retrieval(Boom("x"), 3) == h.failed_retrieval("Boom", 3)
    assert h.failed_retrieval(KeyError("card_id"), 0).by_query == () and h.failed_retrieval("X", 1).by_query == ((),)
    assert h.failed_retrieval("X", 1).record is not h.failed_retrieval("X", 1).record  # a fresh dict each time
    assert {"FailedRetrieval", "failed_retrieval"} <= set(h.__all__)  # both exported (amendment 123, 123.3 (a))


class _SeqsThatRaise:
    @property
    def seqs(self):
        raise Boom("the seqs do not read")


def test_a_failed_retrieval_keeps_the_seqs_of_a_retrieval_that_had_returned():
    """The readers' e_a1cards-3 (amendment 128): where the exception comes at the call site after the
    retrieval had returned, the failed record keeps that retrieval's seqs, so that the tool's log lines
    and the call's record can be tied; with no retrieval, or seqs that are not a list or tuple of ints,
    it keeps none, and it never raises (it runs in the call site's except branch)."""
    kept = h.failed_retrieval(Boom("x"), 2, types.SimpleNamespace(seqs=(4, 5)))
    assert kept.seqs == (4, 5) and kept.record == {**failed_record("Boom"), "seqs": [4, 5]}
    assert h.failed_retrieval("Boom", 1, types.SimpleNamespace(seqs=[6])).record["seqs"] == [6]
    assert kept.by_query == ((), ()) and kept.ids == () and kept.block == ""
    for returned in (
        None, types.SimpleNamespace(), types.SimpleNamespace(seqs=5), types.SimpleNamespace(seqs=("4",)),
        types.SimpleNamespace(seqs=(True,)), types.SimpleNamespace(seqs=(4.0,)), "retrieved", _SeqsThatRaise(),
    ):
        got = h.failed_retrieval("Boom", 1, returned)
        assert got.seqs == () and got.record == failed_record("Boom"), returned


@pytest.mark.parametrize(
    "record",
    [
        {"card_file_sha256": b"\x00" * 32, "embedding_model": None},
        {"card_file_sha256": "c" * 64, "embedding_model": 5},
        {"card_file_sha256": float("nan"), "embedding_model": "made-up-embedding"},
    ],
)
def test_card_inputs_are_texts_or_none_and_anything_else_raises_a_type_error(record):
    """The readers' e_a1cards-2: card_inputs raises inside each call site's try, so that nothing that
    JSON cannot write (or that is no text) reaches an agent's output."""
    with pytest.raises(TypeError):
        h.card_inputs(types.SimpleNamespace(record=record))
    good = types.SimpleNamespace(record={"card_file_sha256": MADE_UP_DIGEST, "embedding_model": "made-up-embedding"})
    assert h.card_inputs(good) == {"handbook_cards_sha256": MADE_UP_DIGEST, "handbook_embedding_model": "made-up-embedding"}
    assert h.card_inputs(types.SimpleNamespace(record={})) == dict.fromkeys(h.CARD_INPUT_KEYS)


@pytest.mark.parametrize("ids", [(7,), ("MU-1", None), ("MU-1", b"MU-2")])
def test_a_card_id_that_is_no_text_never_reaches_a_schema(ids):
    """The readers' e_a1cards-2: cards_field raises TypeError for an id that is not a text, inside the
    call site's try, so that the provider never sees an enum that it would refuse on every try."""
    with pytest.raises(TypeError):
        h.cards_field(ids)
    assert h.cards_field(("MU-1", "MU-1", "MU-2"))["items"] == {"type": "string", "enum": ["MU-1", "MU-2"]}


def test_the_retrieval_is_returned_as_it_is_with_no_check_of_its_shape(tmp_path):
    """Amendment 123, 123.3, item (a): retrieve_cards checks no shape of what the callable returns;
    each wired call site wraps what follows in its own try."""
    for value in ("retrieved", types.SimpleNamespace(cards=(), by_query=()), None):
        ctx = AgentContext(tmp_path, cards=frozenset({"reviewer"}), handbook=_returns(value))
        assert h.retrieve_cards(ctx, "reviewer", [("column", None, "review")]) is value


def test_a_failed_lazy_import_of_the_tool_gives_a_failed_retrieval(tmp_path, monkeypatch):
    monkeypatch.delattr(agents_package, "handbook", raising=False)
    monkeypatch.setitem(sys.modules, "sketch2sim.optim.agents.handbook", None)  # the import fails
    got = h.retrieve_cards(AgentContext(tmp_path, cards=frozenset({"a1"})), "a1", [("column", "distillation", "reflux_ratio")])
    assert isinstance(got, h.FailedRetrieval) and got.record["error_class"] in ("ModuleNotFoundError", "ImportError")
    assert got.by_query == ((),) and got.block == "" and got.mode == "exact_only"


def test_an_interrupt_is_no_failure_of_a_retrieval(tmp_path):
    ctx = AgentContext(tmp_path, cards=frozenset({"basis"}), handbook=_raises(KeyboardInterrupt()))
    with pytest.raises(KeyboardInterrupt):
        h.retrieve_cards(ctx, "basis", [("any", None, "property_package")])


def test_a_context_without_the_two_fields_reads_as_off(tmp_path, monkeypatch):
    """Amendment 123, 123.3, item (b): cards_on reads off for a context without the field (None, or
    a stand-in namespace), and retrieve_cards reads handbook the same way."""
    for ctx in (None, types.SimpleNamespace(), types.SimpleNamespace(log_dir=tmp_path, cards=None)):
        assert not h.cards_on(ctx, "basis") and h.retrieve_cards(ctx, "a1", [("column", None, "x")]) is None
    assert not h.cards_on(None, "builder") and not h.cards_on(types.SimpleNamespace(log_dir=tmp_path), "a1")
    assert h.retrieve_cards(None, "builder", []) is None
    with pytest.raises(HarnessError):
        h.cards_on(None, "A2")  # a name that is no wired agent is still refused
    stand_in = StandIn()
    made_up = types.ModuleType("sketch2sim.optim.agents.handbook")
    made_up.retrieve = stand_in
    monkeypatch.setitem(sys.modules, made_up.__name__, made_up)
    monkeypatch.setattr(agents_package, "handbook", made_up, raising=False)
    namespace = types.SimpleNamespace(cards=frozenset({"reviewer"}))  # no field handbook: the tool
    assert h.retrieve_cards(namespace, "reviewer", [("column", None, "review")]).by_query == ((),)
    assert [agent for _, agent, _ in stand_in.calls] == ["reviewer"]


def test_an_on_call_that_ends_in_an_exception_keeps_its_retrieval(log_dir):
    """Amendment 123, 123.3, item (d): record_agent_error takes retrievals and writes the same two
    keys after book; without them its record is as before."""
    on = AgentContext(log_dir, cards=frozenset({"reviewer"}))
    call_id = h.record_agent_error(on, "reviewer", Boom("the service is down"), [], retrievals=RETRIEVALS)
    rec = json.loads((log_dir / f"reviewer_{call_id}.json").read_text(encoding="utf-8"))
    keys = list(rec)
    assert keys[keys.index("book") + 1 : keys.index("book") + 3] == ["cards", "retrievals"]
    assert rec["cards"] == ["reviewer"] and rec["retrievals"] == RETRIEVALS and rec["error_class"] == "Boom"
    off_id = h.record_agent_error(AgentContext(log_dir), "reviewer", Boom("x"), [])
    off = json.loads((log_dir / f"reviewer_{off_id}.json").read_text(encoding="utf-8"))
    assert list(off) == [k for k in keys if k not in ("cards", "retrievals")]
    with pytest.raises(HarnessError):  # retrievals of an agent that is off
        h.record_agent_error(AgentContext(log_dir, cards=frozenset({"basis"})), "reviewer", Boom("x"), [], retrievals=RETRIEVALS)


TOOL_FILE = "agents/handbook.py"
"""K-S1's tool, relative to ``sketch2sim/optim``: the one module that the scan below leaves out."""


def _module_level(body):
    """The statements of a module that run at import: not inside a function or a class."""
    for node in body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        yield node
        for field in ("body", "orelse", "finalbody", "handlers"):
            inner = getattr(node, field, None)
            if isinstance(inner, list):
                yield from _module_level(inner)


def test_no_module_under_optim_imports_the_tool_at_module_level():
    """Section 3, item 11; amendment 123, 123.3, item (c): every module under sketch2sim/optim
    except the tool, in place of a fixed list of files."""
    root = Path(h.__file__).parents[1]
    scanned = []
    for path in sorted(root.rglob("*.py")):
        name = path.relative_to(root).as_posix()
        if name == TOOL_FILE:
            continue
        scanned.append(name)
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in _module_level(tree.body):
            if isinstance(node, ast.Import):
                assert not any(a.name.split(".")[-1] == "handbook" for a in node.names), (name, node.lineno)
            elif isinstance(node, ast.ImportFrom):
                assert (node.module or "").split(".")[-1] != "handbook", (name, node.lineno)
                assert not any(a.name == "handbook" for a in node.names), (name, node.lineno)
    wired = {"agents/_harness.py", "agents/basis_agent.py", "agents/reviewer.py", "agents/a1_variables.py"}
    assert wired | {"agents/a1_slots.py", "agents/live_check.py"} <= set(scanned)


# -- the flag --cards on the two commands of B-S2 (the page, section 4, item 1) -------------------


@pytest.mark.parametrize(
    "text, accepted, expected",
    [
        ("basis", ("basis",), frozenset({"basis"})),
        ("reviewer", ("reviewer",), frozenset({"reviewer"})),
        ("basis,a1", h.CARD_AGENTS, frozenset({"basis", "a1"})),
        (" a1 , basis ", ("basis", "a1"), frozenset({"basis", "a1"})),
    ],
)
def test_the_switch_is_a_comma_separated_list_of_the_commands_own_agents(text, accepted, expected):
    assert h.card_switch(text, accepted) == expected


@pytest.mark.parametrize("text", ["", ",", "basis,", "a1", "Basis", "basis,basis", "reviewer", "basis;a1"])
def test_a_switch_outside_the_commands_own_agents_is_refused(text):
    with pytest.raises(argparse.ArgumentTypeError):
        h.card_switch(text, ("basis",))


def test_a_command_accepts_only_wired_agents():
    with pytest.raises(HarnessError):
        h.card_switch("a2", ("a2",))


def _argv(main, folder: Path) -> list[str]:
    if main is ba.main:
        return ["--run-folder", str(folder), "--answers", str(folder / "answers.json")]
    return ["--run-folder", str(folder)]


COMMANDS = [(ba.main, "basis", "reviewer"), (rv.main, "reviewer", "basis")]


@pytest.mark.parametrize("main, own, other", COMMANDS)
def test_each_command_lists_the_flag_and_its_parser_refuses_another_agent(main, own, other, tmp_path, capsys):
    with pytest.raises(SystemExit) as shown:
        main(["--help"])
    assert shown.value.code == 0
    assert "--cards" in capsys.readouterr().out
    with pytest.raises(SystemExit) as refused:
        main([*_argv(main, tmp_path), "--cards", other])
    assert refused.value.code == 2
    assert "--cards" in capsys.readouterr().err


# -- the off pins (the page, section 4, item 3) -----------------------------------------------------

OFF_PINS = {
    "basis": "b526de24d4df7bee285eef85382f956bbf3466f380ace83d76a3d213674eb08b",
    "reviewer": "f77017b0450b86a2b3e6b96c685aa44d0429ddb086f66666f929bf72c4876c73",
    "A1": "f2193a28bcd15ec4947e58600ed8e1dda6f14ef48d9249d98b76c73b98655948",
}
"""The ``inputs_sha256`` of one off call of each wired agent of B-S2 with its own tests' made-up
inputs and every upstream agent off, at today's build: taken on Fri 4 Dec at about 18:15 UTC on
B-S2's head 931fb2d7, whose agents and test builders are those of builds 69fe5de and a3db70d4,
by a script that called the same builders and ran no pytest (the same figures in two folders).
With the switch left out, each agent's prompts and schema must stay byte for byte these.

A1's figure moved on Sat 5 Dec with the one sentence that amendment 159 (159.2, item 1 (c)) adds
to A1's instruction text (``a1_variables.LEAVE_OUT_RULE``), from ``3d335fda…c0a3af``: a script
that called the same builders and ran no pytest gave this figure on B-S2's worktree, and gave the
old figure again with that sentence taken out of the system prompt."""


def _record_of(agents_dir: Path, agent: str) -> dict:
    found = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(agents_dir.glob("*.json"))]
    (rec,) = [r for r in found if r.get("format") == h.RECORD_FORMAT and r.get("agent") == agent]
    return rec


TOOL_LOG = "handbook_log.jsonl"
"""K-S1's ``LOG_FILE``: only the tool writes it, in ``ctx.log_dir``."""


def _assert_no_trace_of_the_tool(agents_dir: Path) -> None:
    """The readers' b2_step3-7: an off call leaves the pin as it was before the hook (``format``
    and ``agents``, no key ``embedding``) and no log of the tool."""
    pin = json.loads((agents_dir / h.PIN_FILE).read_text(encoding="utf-8"))
    assert list(pin) == ["format", "agents"]
    assert not (agents_dir / TOOL_LOG).exists()


def test_off_pin_of_the_basis_agent(tmp_path):
    folder, _, result = tb.run(tmp_path, tb.GOOD)
    assert result.exit_code == 0
    rec = _record_of(folder / "agents", "basis")
    assert rec["inputs_sha256"] == OFF_PINS["basis"]
    assert "cards" not in rec and "retrievals" not in rec
    block = json.loads(result.path.read_text(encoding="utf-8"))
    assert list(block["inputs"]) == [
        "answers_sha256", "reactions_sha256", "unit_view_sha256", "topology_sha256", "fork_input_sha256",
        "build_script_sha256",
    ]


def test_off_pin_of_the_reviewer(tmp_path):
    run, _, _ = tr.review(tmp_path, tr.GOOD)
    rec = _record_of(run / "agents", "reviewer")
    assert rec["inputs_sha256"] == OFF_PINS["reviewer"]
    assert "cards" not in rec and "retrievals" not in rec


def test_off_pin_of_a1(tmp_path):
    base = ta.write_base(tmp_path / "base")
    skeleton = tmp_path / "skeleton.json"
    skeleton.write_text(json.dumps(ta.skeleton()), encoding="utf-8")
    inputs = a1.load_base_inputs(base, skeleton)
    ta.run(inputs, tmp_path, ta.good_answer())
    rec = _record_of(tmp_path / "run" / "agents", "A1")
    assert rec["inputs_sha256"] == OFF_PINS["A1"]
    assert "cards" not in rec and "retrievals" not in rec


OFF_PIN_A1_PRESENTED = "4086efed6230f9c7f8219145af364394b600d9fc0a13a78f763d4ead8852c998"
"""The ``inputs_sha256`` of one off call of A1 on the presented path (a base with its hand-over
note, the slots of ``a1_slots.slots_for``), with the builders of ``test_agents_a1_note``: taken on
Fri 4 Dec at about 20:42 UTC in scratch copies of builds 69fe5de and 7f2b498 and on B-S2's
worktree, by a script that called the same builders and ran no pytest (the same figure in the
three; the readers' e_a1cards-5 (a)). The skeleton path's figure there was ``OFF_PINS["A1"]``.
Moved on Sat 5 Dec with amendment 159's sentence, from ``8fdb0c07…229dc3``, as ``OFF_PINS["A1"]``
says; the bytes of ``a1_input.json`` (below) did not move."""
A1_INPUT_OFF_SHA256 = {
    "skeleton": "ccf4cf7adc3538ddc7872ccb22c5af532b19eabfd53c1e9a17df6e0951c218c6",
    "presented": "73b97ebe9f4064577edc57bace2a13668d94a07cf9fc25a00f8a5ce1481d0821",
}
"""The SHA-256 of the bytes of ``a1_input.json`` of an off call on each path, taken the same way
in the same three places (the readers' e_a1cards-5 (b): byte for byte as at 7f2b498, before
step 2)."""


def run_a1_presented(tmp_path):
    """A1 off on the presented path, with the builders of ``test_agents_a1_note``."""
    inputs = a1.load_base_inputs(tn.write_base(tmp_path / "base"))
    slots, _ = a1_slots.slots_for(inputs, None, load_registry())
    ctx = AgentContext(log_dir=tmp_path / "run" / "agents", call=ScriptedModel(tn.answer_for(slots)))
    return a1.propose(inputs, ctx, reader=None)


def test_off_pin_of_a1_on_the_presented_path(tmp_path):
    """The readers' e_a1cards-5 (a): with the switch left out, A1's call on the presented path, the
    search's path, is that of builds 69fe5de and 7f2b498."""
    result = run_a1_presented(tmp_path)
    assert result.outcome.source == "llm", result.outcome.errors
    rec = _record_of(tmp_path / "run" / "agents", "A1")
    assert rec["inputs_sha256"] == OFF_PIN_A1_PRESENTED and "cards" not in rec and "retrievals" not in rec


@pytest.mark.parametrize("path", ["skeleton", "presented"])
def test_a1_input_json_off_is_that_of_7f2b498_byte_for_byte(tmp_path, path):
    """The readers' e_a1cards-5 (b): with the switch left out, ``a1_input.json`` is byte for byte
    that of build 7f2b498 (before step 2), on each path."""
    if path == "skeleton":
        run_a1_off(tmp_path, ta.good_answer())
    else:
        run_a1_presented(tmp_path)
    data = (tmp_path / "run" / "agents" / a1.INPUT_FILE).read_bytes()
    assert hashlib.sha256(data).hexdigest() == A1_INPUT_OFF_SHA256[path]


def test_with_the_switch_off_the_commits_tool_leaves_no_trace(tmp_path):
    """The readers' e_a1cards-5 (f): with K-S1's tool in the tree, ``ctx.handbook`` None and the
    switch off, A1 on both paths, the basis agent and the reviewer write no ``handbook_log.jsonl``
    and no key ``embedding`` in ``model_pin.json``. Skipped where the tool is not in the tree."""
    pytest.importorskip(TOOL_NAME)
    run_a1_off(tmp_path / "skeleton", ta.good_answer())
    _assert_no_trace_of_the_tool(tmp_path / "skeleton" / "run" / "agents")
    run_a1_presented(tmp_path / "presented")
    _assert_no_trace_of_the_tool(tmp_path / "presented" / "run" / "agents")
    folder, _, _ = tb.run(tmp_path / "basis", tb.GOOD)
    _assert_no_trace_of_the_tool(folder / "agents")
    run, _, _ = tr.review(tmp_path / "review", tr.GOOD)
    _assert_no_trace_of_the_tool(run / "agents")


def test_with_the_real_tool_a_switch_that_names_only_other_agents_leaves_no_trace(tmp_path):
    """The readers' f_code-6 on 29cd860, first test (taken by the advising session's message of about
    21:50, item 4): with K-S1's tool in the tree and ``ctx.handbook`` None, so that an agent that took
    itself for on would retrieve through the real tool and leave its log, a call whose switch names
    only other agents writes no ``handbook_log.jsonl`` and no key ``embedding`` in ``model_pin.json``:
    the basis agent with cards {'a1'}, the reviewer with {'basis'}, A1 with {'reviewer'}. Skipped
    where the tool is not in the tree."""
    pytest.importorskip(TOOL_NAME)

    folder = tb.make_folder(tmp_path / "basis", tb.UNITS, tb.STREAMS)
    answers, reactions = tb.write_sheet(tmp_path / "basis", None)
    ctx = AgentContext(log_dir=folder / "agents", call=ScriptedModel(tb.GOOD), cards=frozenset({"a1"}), handbook=None)
    result = ba.run_basis(folder, answers, reactions, ctx=ctx, seam=tb.standin_seam(tb.UNITS)[0])
    assert result.exit_code == 0, result
    rec = _record_of(folder / "agents", "basis")
    assert rec["inputs_sha256"] == OFF_PINS["basis"] and "cards" not in rec and "retrievals" not in rec
    _assert_no_trace_of_the_tool(folder / "agents")

    run = make_review_run(tmp_path / "review")
    ctx = AgentContext(log_dir=run / "agents", call=ScriptedModel(tr.GOOD), cards=frozenset({"basis"}), handbook=None)
    result = rv.run_review(run, ctx=ctx)
    assert result.exit_code == 0, result
    rec = _record_of(run / "agents", "reviewer")
    assert rec["inputs_sha256"] == OFF_PINS["reviewer"] and "cards" not in rec and "retrievals" not in rec
    _assert_no_trace_of_the_tool(run / "agents")

    agents = tmp_path / "a1" / "run" / "agents"
    ctx = AgentContext(log_dir=agents, call=ScriptedModel(ta.good_answer()), cards=frozenset({"reviewer"}), handbook=None)
    result = a1.propose(a1_inputs(tmp_path / "a1"), ctx, reader=None, handbook=ta.ROWS)
    assert result.outcome.source == "llm"
    rec = _record_of(agents, "A1")
    assert rec["inputs_sha256"] == OFF_PINS["A1"] and "cards" not in rec and "retrievals" not in rec
    _assert_no_trace_of_the_tool(agents)


# -- step 1: the basis agent's cards (the page, section 5, step 1) -----------------------------------

MADE_UP_CARDS = {
    "property_package": (("MU-P1", "any", "property_package", "A made-up rule on the choice of a model."),),
    "stage_count": (
        ("MU-S1", "column", "stage_count", "A made-up rule on a count of stages."),
        ("MU-C1", "column", "sizing", "A made-up rule that two decisions share."),
    ),
    "feed_stage": (
        ("MU-C1", "column", "sizing", "A made-up rule that two decisions share."),
        ("MU-F1", "column", "feed_stage", "A made-up rule on where a feed enters."),
    ),
}
"""Made-up cards by decision: they name no process, no product, no species and no book."""
MADE_UP_HEADING = "Made-up handbook cards (DEFAULT handbook rules, for tests only):"
MADE_UP_DIGEST = "c" * 64
PROMPT_FIELDS = ("card_id", "unit_kind", "topic", "text", "quantity", "unit", "low", "high", "typical")


@dataclasses.dataclass(frozen=True)
class MadeUpRetrieval:
    """An object with the seven attributes of the contract's ``Retrieval`` (section 3, item 11)."""

    cards: tuple
    ids: tuple
    by_query: tuple
    block: str
    mode: str
    seqs: tuple
    record: dict


def _made_up_card(card, index):
    """A card as the contract's ``Retrieval.cards`` holds it, from (id, unit kind, topic, text) and
    up to three numbers (low, high, typical)."""
    card_id, kind, topic, text, *numbers = card
    low, high, typical = (*numbers, None, None, None)[:3]
    return {
        "card_id": card_id, "unit_kind": kind, "topic": topic, "text": text, "quantity": "made_up", "unit": "-",
        "low": low, "high": high, "typical": typical, "query": index, "stage": "exact", "score": None,
    }


class CardStandIn:
    """B-S2's own stand-in retrieval (section 3, item 11): made-up cards by decision (or by what
    ``key`` takes from a query), without any service and any file. A card returned for two queries
    is shown once, at its first query."""

    def __init__(self, cards_by_decision=None, model=None, key=None):
        self.cards_by_decision = MADE_UP_CARDS if cards_by_decision is None else cards_by_decision
        self.model = model
        self.key = (lambda query: query[2]) if key is None else key
        self.calls = []
        self.returned = []
        self.seq = 0

    def __call__(self, ctx, agent, queries):
        queries = list(queries)
        self.calls.append((agent, queries))
        found = [self.cards_by_decision.get(self.key(query), ()) for query in queries]
        first = {}
        for index, cards in enumerate(found):
            for card in cards:
                first.setdefault(card[0], (index, card))
        shown = tuple(_made_up_card(card, index) for index, card in first.values())
        block = "\n".join([MADE_UP_HEADING, *(json.dumps({k: c[k] for k in PROMPT_FIELDS}) for c in shown)]) if shown else ""
        seqs = tuple(range(self.seq + 1, self.seq + 1 + len(queries)))
        self.seq += len(queries)
        mode = "embedding" if self.model else "exact_only"
        record = {
            "seqs": list(seqs), "ids": list(first), "mode": mode, "card_file_sha256": MADE_UP_DIGEST,
            "embedding_model": self.model,
        }
        retrieval = MadeUpRetrieval(
            shown, tuple(first), tuple(tuple(c[0] for c in cards) for cards in found), block, mode, seqs, record
        )
        self.returned.append(retrieval)
        return retrieval


def run_basis_on(tmp_path, *script, handbook=None, sheet=None, cards=frozenset({"basis"}), units=tb.UNITS):
    folder = tb.make_folder(tmp_path, units, tb.STREAMS)
    a, r = tb.write_sheet(tmp_path, sheet)
    fake = ScriptedModel(*script)
    tool = CardStandIn() if handbook is None else handbook
    ctx = AgentContext(log_dir=folder / "agents", call=fake, cards=cards, handbook=tool)
    result = ba.run_basis(folder, a, r, ctx=ctx, seam=tb.standin_seam(units)[0])
    return folder, fake, result, tool


def on_answer(package=("MU-P1",), column=("MU-F1", "MU-S1")):
    """``test_agents_basis.GOOD`` with the fields ``cards`` (None: left out)."""
    answer = tb.with_(tb.GOOD)
    if package is not None:
        answer["package"]["cards"] = list(package)
    if column is not None:
        answer["column"]["cards"] = list(column)
    return answer


ALL_QUERIES = [
    ("any", None, "property_package"),
    ("column", "distillation", "stage_count"),
    ("column", "distillation", "feed_stage"),
]
COLUMN_GIVEN = {
    "label": "Still",
    "stages": tb.entry("a31", "stage_count", 22, {"kind": "column", "label": "Still"}),
    "feed_stage": tb.entry("a32", "feed_stage", 9, {"kind": "column", "label": "Still"}),
    "condenser_type": "not given",
}


def parts_case(case):
    """(sheet, answer, queries) of one way that the sheet leaves parts to the agent."""
    if case == "all":
        return None, on_answer(), ALL_QUERIES
    if case == "package_given":
        sheet = tb.answers(property_package=tb.entry("a20", "property_package", "package-y"))
        return sheet, {k: v for k, v in on_answer().items() if k != "package"}, ALL_QUERIES[1:]
    if case == "column_given":
        answer = {k: v for k, v in on_answer(column=None).items() if k != "column"}
        return tb.answers(columns=[COLUMN_GIVEN]), answer, ALL_QUERIES[:1]
    answer = on_answer(column=None)  # the sheet gives the stage count: the feed stage alone is asked
    answer["column"] = {"unit_id": "CO1", "feed_stage": 11, "reason": "near the middle", "cards": ["MU-F1"]}
    return tb.basis_sheet(), answer, [ALL_QUERIES[0], ALL_QUERIES[2]]


@pytest.mark.parametrize("case", ["all", "package_given", "column_given", "stages_given"])
def test_step_1_asks_once_and_only_for_the_parts_that_are_asked(tmp_path, case):
    sheet, answer, queries = parts_case(case)
    folder, fake, result, tool = run_basis_on(tmp_path, answer, sheet=sheet)
    assert result.exit_code == 0, result
    assert tool.calls == [("basis", queries)]


def test_the_card_block_comes_after_the_units_and_streams_and_the_card_lines_after_the_instructions(tmp_path):
    folder, fake, result, tool = run_basis_on(tmp_path, on_answer())
    assert result.exit_code == 0, result
    (retrieval,) = tool.returned
    call = fake.calls[0]
    prompt = call["user_prompt"]
    assert retrieval.block.startswith(MADE_UP_HEADING) and prompt.count(retrieval.block) == 1
    before, after = prompt.split("\n\n" + retrieval.block + "\n\n")
    assert before.split("\n\n")[-1].startswith("Material streams") and after.startswith("Cycles of the graph")
    _, off, _ = tb.run(tmp_path / "off", tb.GOOD)
    assert prompt.replace("\n\n" + retrieval.block, "", 1) == off.calls[0]["user_prompt"]
    instructions = ba.INSTRUCTIONS.read_text(encoding="utf-8")
    cards = ba.CARD_INSTRUCTIONS.read_text(encoding="utf-8")
    assert call["system_prompt"] == instructions.rstrip("\n") + "\n\n" + cards
    assert off.calls[0]["system_prompt"] == instructions


def test_the_card_lines_say_what_a_card_is_and_never_cite_a_book():
    text = ba.CARD_INSTRUCTIONS.read_text(encoding="utf-8")
    assert "DEFAULT handbook rule" in text and "named only by its card_id" in text
    assert "`package.cards`" in text and "`column.cards`" in text
    assert "never cite a book or a page" in text
    assert not any(ch.isdigit() for ch in text)  # no number in the card lines


def test_the_schema_gets_cards_only_where_a_card_is_shown(tmp_path):
    folder, fake, result, tool = run_basis_on(tmp_path, on_answer())
    assert result.exit_code == 0, result
    schema = fake.calls[0]["json_schema"]
    assert h.strict_schema_problems(schema) == []
    package, column = schema["properties"]["package"], schema["properties"]["column"]
    assert package["required"] == ["name", "reason", "cards"]
    assert package["properties"]["cards"] == {"type": "array", "items": {"type": "string", "enum": ["MU-P1"]}}
    assert column["required"][-2:] == ["reason", "cards"]
    assert column["properties"]["cards"]["items"]["enum"] == ["MU-S1", "MU-C1", "MU-F1"]  # each once
    column_only = {k: v for k, v in MADE_UP_CARDS.items() if k != "property_package"}
    _, fake, result, _ = run_basis_on(tmp_path / "b", on_answer(package=None), handbook=CardStandIn(column_only))
    assert result.exit_code == 0, result
    assert "cards" not in fake.calls[0]["json_schema"]["properties"]["package"]["properties"]
    _, fake, result, _ = run_basis_on(tmp_path / "c", tb.GOOD, handbook=CardStandIn({}))
    _, off, _ = tb.run(tmp_path / "off", tb.GOOD)
    assert result.exit_code == 0, result
    assert fake.calls[0]["json_schema"] == off.calls[0]["json_schema"]  # no card shown: the off schema
    assert fake.calls[0]["user_prompt"] == off.calls[0]["user_prompt"]


def test_the_choices_that_the_agent_makes_keep_the_cards_it_names_and_stay_llm(tmp_path):
    folder, fake, result, tool = run_basis_on(tmp_path, on_answer(package=("MU-P1",), column=("MU-F1", "MU-S1")))
    assert result.exit_code == 0, result
    block = json.loads(result.path.read_text(encoding="utf-8"))
    by_what = {c["what"]: c for c in block["choices"]}
    assert (by_what["package"]["source"], by_what["package"]["cards"]) == ("llm", ["MU-P1"])
    for key in ("stages", "feed_stage", "stages_basis"):
        choice = by_what[f"column.CO1.{key}"]
        assert (choice["source"], choice["cards"], choice["call_id"]) == ("llm", ["MU-F1", "MU-S1"], block["call_id"])
    assert all("cards" not in c for what, c in by_what.items() if not what.startswith(("package", "column.")))
    # plain_base._choices_of copies only what, value, reason and call_id: the cards stay in this block


def test_a_choice_that_the_sheet_makes_gets_no_cards(tmp_path):
    sheet, answer, _ = parts_case("stages_given")
    folder, fake, result, tool = run_basis_on(tmp_path, answer, sheet=sheet)
    assert result.exit_code == 0, result
    by_what = {c["what"]: c for c in json.loads(result.path.read_text(encoding="utf-8"))["choices"]}
    assert by_what["column.CO1.feed_stage"]["cards"] == ["MU-F1"]
    assert "cards" not in by_what["column.CO1.stages"] and "cards" not in by_what["column.CO1.stages_basis"]


@pytest.mark.parametrize("package, column", [((), ()), (("MU-P1",), ("MU-S1", "MU-C1", "MU-F1"))])
def test_no_answer_is_refused_because_of_the_cards_it_names_or_leaves_out(tmp_path, package, column):
    folder, fake, result, tool = run_basis_on(tmp_path, on_answer(package=package, column=column))
    assert result.exit_code == 0, result
    assert result.outcome.tries == 1


def test_named_cards_keeps_the_ids_shown_each_once_and_refuses_nothing():
    assert h.named_cards(["MU-2", "MU-1", "MU-2", "MU-9", 3, None], ("MU-1", "MU-2")) == ["MU-2", "MU-1"]
    assert h.named_cards(None, ("MU-1",)) == [] and h.named_cards("MU-1", ("MU-1",)) == []


def test_with_cards_on_the_block_names_the_card_file_and_the_record_holds_the_switch(tmp_path):
    folder, fake, result, tool = run_basis_on(tmp_path, on_answer(), handbook=CardStandIn(model="made-up-embedding"))
    assert result.exit_code == 0, result
    block = json.loads(result.path.read_text(encoding="utf-8"))
    assert list(block["inputs"]) == [
        "answers_sha256", "reactions_sha256", "unit_view_sha256", "topology_sha256", "fork_input_sha256",
        "build_script_sha256", "handbook_cards_sha256", "handbook_embedding_model",
    ]
    assert block["inputs"]["handbook_cards_sha256"] == MADE_UP_DIGEST
    assert block["inputs"]["handbook_embedding_model"] == "made-up-embedding"
    rec = _record_of(folder / "agents", "basis")
    keys = list(rec)
    assert keys[keys.index("book") + 1 : keys.index("book") + 3] == ["cards", "retrievals"]
    assert rec["cards"] == ["basis"] and rec["retrievals"] == tool.returned[0].record
    assert rec["inputs_sha256"] != OFF_PINS["basis"]
    pin = json.loads((folder / "agents" / h.PIN_FILE).read_text(encoding="utf-8"))
    assert h.EMBEDDING_KEY not in pin  # only the tool writes it, at a retrieval that embeds


def test_a_named_stop_after_the_call_names_the_card_file_too_and_one_call_retrieves_once(tmp_path):
    bad = on_answer()
    bad["package"]["name"] = "Package-Z"
    folder, fake, result, tool = run_basis_on(tmp_path, bad, bad, bad)
    assert result.stop == ba.STOP_AGENT and result.exit_code == 6
    questions = json.loads(result.path.read_text(encoding="utf-8"))
    assert questions["inputs"]["handbook_cards_sha256"] == MADE_UP_DIGEST
    assert len(fake.calls) == 3 and len(tool.calls) == 1  # one retrieval per agent call, whatever its tries


def test_a_named_stop_before_the_call_retrieves_nothing(tmp_path):
    units = [*tb.UNITS, ("CO2", "Second Still", "distillation")]
    folder, fake, result, tool = run_basis_on(tmp_path, units=units)
    assert result.stop == "column_count" and fake.calls == [] and tool.calls == []
    assert "handbook_cards_sha256" not in json.loads(result.path.read_text(encoding="utf-8"))["inputs"]


def test_the_basis_agent_is_off_while_the_switch_names_only_other_agents(tmp_path):
    folder, fake, result, tool = run_basis_on(tmp_path, tb.GOOD, cards=frozenset({"reviewer", "a1"}))
    assert result.exit_code == 0, result
    assert tool.calls == []
    rec = _record_of(folder / "agents", "basis")
    assert rec["inputs_sha256"] == OFF_PINS["basis"] and "cards" not in rec and "retrievals" not in rec
    _assert_no_trace_of_the_tool(folder / "agents")


def test_a_failed_retrieval_runs_the_basis_call_with_no_card_and_its_record_names_the_error(tmp_path):
    folder, fake, result, _ = run_basis_on(tmp_path, tb.GOOD, handbook=_raises(Boom("the service is down")))
    assert result.exit_code == 0, result
    _, off, _ = tb.run(tmp_path / "off", tb.GOOD)
    assert fake.calls[0]["user_prompt"] == off.calls[0]["user_prompt"]  # no card block
    assert fake.calls[0]["json_schema"] == off.calls[0]["json_schema"]  # no field cards
    assert fake.calls[0]["system_prompt"] == ba.system_prompt(cards=True)  # the agent is on
    rec = _record_of(folder / "agents", "basis")
    assert rec["cards"] == ["basis"] and rec["retrievals"] == failed_record("Boom")
    block = json.loads(result.path.read_text(encoding="utf-8"))
    assert {k: block["inputs"][k] for k in h.CARD_INPUT_KEYS} == dict.fromkeys(h.CARD_INPUT_KEYS)
    assert all("cards" not in c for c in block["choices"])


@pytest.mark.parametrize(
    "retrieval, error",
    [
        (types.SimpleNamespace(cards=(), ids=(), by_query=((),), block="", record={}), "IndexError"),  # too few
        ("retrieved", "AttributeError"),
        (MadeUpRetrieval((), (), ((), (), ()), 7, "exact_only", (), {}), "TypeError"),  # a block that is no text
    ],
)
def test_an_exception_after_the_retrieval_runs_the_basis_call_with_no_card(tmp_path, retrieval, error):
    """The call site's own try (section 3, item 11, as amended at 123): an exception of what follows
    the retrieval (the ids, the block, the schema) gives the call of a failed retrieval."""
    folder, fake, result, _ = run_basis_on(tmp_path, tb.GOOD, handbook=_returns(retrieval))
    assert result.exit_code == 0, result
    _, off, _ = tb.run(tmp_path / "off", tb.GOOD)
    assert fake.calls[0]["user_prompt"] == off.calls[0]["user_prompt"]
    assert fake.calls[0]["json_schema"] == off.calls[0]["json_schema"]
    assert _record_of(folder / "agents", "basis")["retrievals"] == failed_record(error)


def test_card_ids_that_raise_run_the_basis_call_off_shaped(tmp_path, monkeypatch):
    """Amendment 126 (the readers' b_step1-1): PlanCards with its ids, card_inputs, the plan, the user
    prompt and the schema stand in one try; card_ids itself raising runs the call with the off user
    prompt and schema, and the record names the error's class, mode exact_only. The except branch
    calls no card_ids (PlanCards(failed, (), ())). The failed record keeps the seqs of the retrieval
    that had returned (the readers' e_a1cards-3, amendment 128)."""

    def boom(retrieval, indexes=None):
        raise Boom("the ids do not read")

    monkeypatch.setattr(ba, "card_ids", boom)
    folder, fake, result, tool = run_basis_on(tmp_path, tb.GOOD)
    assert result.exit_code == 0, result
    _, off, _ = tb.run(tmp_path / "off", tb.GOOD)
    assert fake.calls[0]["user_prompt"] == off.calls[0]["user_prompt"]
    assert fake.calls[0]["json_schema"] == off.calls[0]["json_schema"]
    assert fake.calls[0]["system_prompt"] == ba.system_prompt(cards=True) and len(tool.calls) == 1
    retrievals = _record_of(folder / "agents", "basis")["retrievals"]
    assert tool.returned[0].seqs == (1, 2, 3)
    assert retrievals == {**failed_record("Boom"), "seqs": [1, 2, 3]} and retrievals["mode"] == "exact_only"


def _through(tool, change):
    """A retrieval of ``tool`` with ``change`` applied: a stand-in that breaks what K-S1's tool holds."""
    return lambda ctx, agent, queries: change(tool(ctx, agent, queries))


def test_an_id_that_is_in_no_block_shown_is_in_no_enum_of_the_basis_call(tmp_path):
    """The readers' b_step1-6: the enums hold the parts' ids that the retrieval also names in ids, and
    none while it shows no block, so that no enum names a card that the model was not shown."""
    no_block = _through(CardStandIn(), lambda r: dataclasses.replace(r, block=""))
    _, fake, result, _ = run_basis_on(tmp_path / "none", tb.GOOD, handbook=no_block)
    assert result.exit_code == 0, result
    _, off, _ = tb.run(tmp_path / "off", tb.GOOD)
    assert [fake.calls[0][k] for k in ("user_prompt", "json_schema")] == [off.calls[0][k] for k in ("user_prompt", "json_schema")]
    fewer = _through(CardStandIn(), lambda r: dataclasses.replace(r, ids=tuple(i for i in r.ids if i != "MU-C1")))
    _, fake, result, _ = run_basis_on(tmp_path / "fewer", on_answer(), handbook=fewer)
    assert result.exit_code == 0, result
    column = fake.calls[0]["json_schema"]["properties"]["column"]
    assert column["properties"]["cards"]["items"]["enum"] == ["MU-S1", "MU-F1"]  # MU-C1 is in by_query alone


def test_nothing_asked_retrieves_with_no_query(tmp_path):
    """The readers' b_step1-7 (a): a sheet that gives every part (the package and the whole column)
    asks the retrieval with no query. The card lines and the two inputs keys stand, the record has
    seqs [], and the user prompt and the schema are the off call's."""
    sheet = tb.answers(property_package=tb.entry("a20", "property_package", "package-y"), columns=[COLUMN_GIVEN])
    answer = {k: v for k, v in tb.with_(tb.GOOD).items() if k not in ("package", "column")}
    folder, fake, result, tool = run_basis_on(tmp_path, answer, sheet=sheet)
    assert result.exit_code == 0, result
    assert tool.calls == [("basis", [])]
    assert fake.calls[0]["system_prompt"] == ba.system_prompt(cards=True)
    inputs = json.loads(result.path.read_text(encoding="utf-8"))["inputs"]
    assert list(inputs)[-2:] == list(h.CARD_INPUT_KEYS)
    assert (inputs["handbook_cards_sha256"], inputs["handbook_embedding_model"]) == (MADE_UP_DIGEST, None)
    rec = _record_of(folder / "agents", "basis")
    assert rec["cards"] == ["basis"] and rec["retrievals"] == tool.returned[0].record
    assert (rec["retrievals"]["seqs"], rec["retrievals"]["ids"]) == ([], [])
    _, off, _ = tb.run(tmp_path / "off", answer, sheet=sheet)
    assert [fake.calls[0][k] for k in ("user_prompt", "json_schema")] == [off.calls[0][k] for k in ("user_prompt", "json_schema")]


def test_a_disabled_on_call_records_its_retrieval(tmp_path, monkeypatch):
    """The readers' b_step1-7 (b): an on call in the disabled mode (no fake call, not live) retrieves
    once, writes ``cards`` and ``retrievals`` into its record of the disabled call and ends in the
    named stop, whose inputs name the card file."""
    monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)  # as outside pytest: the disabled mode
    folder = tb.make_folder(tmp_path)
    a, r = tb.write_sheet(tmp_path)
    tool = CardStandIn()
    ctx = AgentContext(log_dir=folder / "agents", cards=frozenset({"basis"}), handbook=tool)
    result = ba.run_basis(folder, a, r, ctx=ctx, seam=tb.standin_seam()[0])
    assert (result.exit_code, result.stop) == (ba.EXIT["named_stop"], ba.STOP_AGENT) == (6, "agent_fallback")
    assert [agent for agent, _ in tool.calls] == ["basis"]
    rec = _record_of(folder / "agents", "basis")
    assert (rec["mode"], rec["source"], rec["fallback_reason"], rec["tries"]) == ("disabled", "fallback", h.LLM_DISABLED, 0)
    assert rec["cards"] == ["basis"] and rec["retrievals"] == tool.returned[0].record
    keys = list(rec)
    assert keys[keys.index("book") + 1 : keys.index("book") + 3] == ["cards", "retrievals"]
    questions = json.loads(result.path.read_text(encoding="utf-8"))
    assert questions["inputs"]["handbook_cards_sha256"] == MADE_UP_DIGEST


def test_check_answer_drops_ids_not_shown_for_that_field(tmp_path, monkeypatch):
    """The readers' b_step1-7 (d): check_answer itself keeps, in each field, only the ids shown for
    that field: a column card named under ``package``, the package's card named under ``column`` and
    an id shown for no field are left out, and nothing is refused. The plan is a run's; the answer
    goes to check_answer directly, since a schema check refuses an id that its enum does not list."""
    plans = []
    real = ba.check_answer
    monkeypatch.setattr(ba, "check_answer", lambda answer, plan: (plans.append(plan), real(answer, plan))[1])
    folder, fake, result, tool = run_basis_on(tmp_path, on_answer())
    assert result.exit_code == 0, result
    (plan,) = plans
    assert (plan.cards.package, plan.cards.column) == (("MU-P1",), ("MU-S1", "MU-C1", "MU-F1"))
    answer = on_answer(package=("MU-S1", "MU-P1", "MU-X9"), column=("MU-X9", "MU-F1", "MU-P1", "MU-F1"))
    draft, problems = real(answer, plan)
    assert problems == [] and isinstance(draft, dict)
    by_what = {c["what"]: c for c in draft["choices"]}
    assert by_what["package"]["cards"] == ["MU-P1"]
    assert [by_what[f"column.CO1.{key}"]["cards"] for key in ("stages", "feed_stage", "stages_basis")] == [["MU-F1"]] * 3


def _fits_the_schema(fake):
    """``test_agents_basis.GOOD`` with an empty field ``cards`` wherever the schema of this try has one:
    the ids of the commit's card file are not known to these tests."""
    properties = fake.calls[-1]["json_schema"]["properties"]
    answer = tb.with_(tb.GOOD)
    for part in ("package", "column"):
        if "cards" in properties.get(part, {}).get("properties", {}):
            answer[part]["cards"] = []
    return answer


def test_the_commits_tool_runs_exact_only_without_a_stand_in(tmp_path):
    """The readers' b_step1-7 (e): the fresh clone's path. With ``ctx.handbook`` None the harness
    imports the commit's tool inside the call, and the tool reads the commit's card file; a call that
    is not live is exact_only. Skipped where the tool or its card file is not in the tree (B-S2's
    branch alone, or K-S1's tool without the card file)."""
    tool = pytest.importorskip(TOOL_NAME)
    cards_csv = Path(tool.CARDS_CSV)
    if not cards_csv.is_file():
        pytest.skip(f"no {cards_csv.name} beside the tool in this tree")
    folder = tb.make_folder(tmp_path)
    a, r = tb.write_sheet(tmp_path)
    fake = ScriptedModel(_fits_the_schema)
    ctx = AgentContext(log_dir=folder / "agents", call=fake, cards=frozenset({"basis"}))
    result = ba.run_basis(folder, a, r, ctx=ctx, seam=tb.standin_seam()[0])
    assert result.exit_code == 0, result
    digest = hashlib.sha256(cards_csv.read_bytes()).hexdigest()
    rec = _record_of(folder / "agents", "basis")
    assert rec["cards"] == ["basis"]
    retrievals = rec["retrievals"]
    assert (retrievals["mode"], retrievals["card_file_sha256"], retrievals["embedding_model"]) == ("exact_only", digest, None)
    inputs = json.loads(result.path.read_text(encoding="utf-8"))["inputs"]
    assert (inputs["handbook_cards_sha256"], inputs["handbook_embedding_model"]) == (digest, None)


def _no_file_in(folder: Path) -> bool:
    return not folder.exists() or not any(folder.iterdir())


def test_the_basis_command_refuses_its_switch_while_its_call_site_is_not_wired(tmp_path, monkeypatch, capsys):
    """Amendment 126 (flags-1, flags-2): a command refuses --cards for an agent that
    _harness.WIRED_CARD_AGENTS does not hold, with exit 2 and nothing written."""
    monkeypatch.setattr(ba, "WIRED_CARD_AGENTS", ())
    folder = tb.make_folder(tmp_path)
    a, r = tb.write_sheet(tmp_path)
    tool, fake = CardStandIn(), ScriptedModel(on_answer())
    argv = ["--run-folder", str(folder), "--answers", str(a), "--reactions", str(r), "--cards", "basis"]
    assert ba.main(argv, seam=tb.standin_seam()[0], call=fake, handbook=tool) == ba.EXIT["refused"] == 2
    assert "not wired in this build" in capsys.readouterr().err
    assert fake.calls == [] and tool.calls == [] and _no_file_in(folder / "agents")


def test_the_basis_command_takes_its_switch_and_runs_with_cards_on(tmp_path, capsys):
    folder = tb.make_folder(tmp_path)
    a, r = tb.write_sheet(tmp_path)
    tool = CardStandIn()
    argv = ["--run-folder", str(folder), "--answers", str(a), "--reactions", str(r), "--cards", "basis"]
    code = ba.main(argv, seam=tb.standin_seam()[0], call=ScriptedModel(on_answer()), handbook=tool)
    assert code == 0, capsys.readouterr()
    assert [agent for agent, _ in tool.calls] == ["basis"]
    assert _record_of(folder / "agents", "basis")["cards"] == ["basis"]


# -- K-S1's module, or a made-up one in its place ---------------------------------------------------

TOOL_NAME = "sketch2sim.optim.agents.handbook"
STAND_IN_RELATED = "Made-up related cards, for context only (DEFAULT handbook rules, for tests only):"
STAND_IN_END = "End of the made-up cards."


class StandInQuery(NamedTuple):
    unit_kind: str | None
    hysys_type: str | None
    decision: str | None


def stand_in_tool() -> types.ModuleType:
    """A made-up module in the place of K-S1's tool where that is not in the tree (B-S2's branch):
    the names that steps 2 and 3 take from it (the words under the table of the page's section 5,
    amendment 123), with the meaning of K-S1's and made-up headings. The last tests pin it against
    K-S1's module wherever that is in the tree."""
    tool = types.ModuleType(TOOL_NAME)
    tool.PROMPT_FIELDS = PROMPT_FIELDS
    tool.RELATED_HEADING = STAND_IN_RELATED
    tool.BLOCK_END = STAND_IN_END
    tool.TYPE_KIND = dict(a1.KIND_OF_TYPE)
    tool.EXTRA_TYPE_KIND = {"aircoolerop": "air_cooler"}

    def kind_of(hysys_type):
        if not isinstance(hysys_type, str):
            return None
        return tool.TYPE_KIND.get(hysys_type, tool.EXTRA_TYPE_KIND.get(hysys_type))

    def reviewer_queries(hysys_types):
        out = {}
        for hysys_type in hysys_types:
            kind = kind_of(hysys_type)
            out.setdefault(kind if kind is not None else f"type:{hysys_type}", StandInQuery(kind, hysys_type, "review"))
        return list(out.values())

    def a1_queries(slots):
        out = {}
        for unit_kind, hysys_type, slot in slots:
            out.setdefault((unit_kind, slot), StandInQuery(unit_kind, hysys_type, slot))
        return list(out.values())

    def render_block(cards, heading):
        if not cards:
            return ""
        lines = [json.dumps({k: card.get(k) for k in PROMPT_FIELDS}, ensure_ascii=False) for card in cards]
        return "\n".join([heading, *lines, STAND_IN_END])

    def block_without(retrieval, exclude, heading=STAND_IN_RELATED):
        skip = set(exclude)
        kept = [card for card in retrieval.cards if card["card_id"] not in skip]
        return render_block(kept, heading), tuple(card["card_id"] for card in kept)

    tool.reviewer_queries = reviewer_queries
    tool.a1_queries = a1_queries
    tool.render_block = render_block
    tool.block_without = block_without
    return tool


@pytest.fixture
def tool_module(monkeypatch):
    """K-S1's module where it is in the tree (a build), else the made-up one in its place."""
    try:
        return importlib.import_module(TOOL_NAME)
    except ImportError:
        made_up = stand_in_tool()
        monkeypatch.setitem(sys.modules, TOOL_NAME, made_up)
        monkeypatch.setattr(agents_package, "handbook", made_up, raising=False)
        return made_up


# -- step 3: the reviewer's cards (the page, section 5, step 3, with the words of amendment 123) ----

D0_ID = "20261203T000500Z-dddddd"
REVIEW_OPERATIONS = {
    "CO1": {"type": "distillation", "feeds": ["S3"], "products": ["S4", "S5"]},
    "E1": {"type": "heaterop", "feeds": ["S1"], "products": ["S2"]},
    "E2": {"type": "heaterop", "feeds": ["S5"], "products": ["S6"]},
    "P1": {"type": "pumpop", "feeds": ["S6"], "products": ["S7"]},
    "X1": {"type": "madeupop", "feeds": ["S7"], "products": ["S8"]},
}
"""A made-up D0 record's operations: two of one kind, one of a kind with no card, one of no kind."""
REVIEW_QUERIES = [
    ("column", "distillation", "review"),
    ("heater", "heaterop", "review"),
    ("pump", "pumpop", "review"),
    (None, "madeupop", "review"),
]
SHARED = ("MU-A1", "any", "general", "A made-up rule for every kind: about thrice a made-up count.")
REVIEW_CARDS = {
    ("column", "review"): (("MU-R1", "column", "reflux_ratio", "A made-up rule: a ratio between two bounds.", 1.15, 1.45), SHARED),
    ("heater", "review"): (("MU-H1", "heater", "outlet_temperature", "A made-up rule on a made-up limit of 327.5."), SHARED),
    (None, "review"): (SHARED,),
}
"""Made-up cards by (unit kind, decision): they name no process, no product, no species and no book."""
REVIEW_IDS = ("MU-R1", "MU-A1", "MU-H1")


def review_stand_in(cards=None):
    return CardStandIn(REVIEW_CARDS if cards is None else cards, key=lambda query: (query[0], query[2]))


def make_review_run(tmp_path, operations=None, *, name="hashes"):
    """``test_agents_reviewer.make_run`` with a D0 record under ``d0/``, and ``acceptance.json``
    naming it (``hashes``), naming another file (``other``) or naming none (``unnamed``)."""
    run = tr.make_run(tmp_path)
    d0 = run / "d0" / D0_ID
    d0.mkdir(parents=True)
    path = d0 / "d0_record.json"
    record = {"structure_operations": REVIEW_OPERATIONS} if operations is None else operations
    path.write_text(json.dumps(record), encoding="utf-8")
    accept = run / "accept" / tr.ACCEPT_ID / "acceptance.json"
    acceptance = json.loads(accept.read_text(encoding="utf-8"))
    acceptance["inputs"]["d0_record_sha256"] = {"hashes": tr._sha(path), "other": "7" * 64, "unnamed": None}[name]
    accept.write_text(json.dumps(acceptance), encoding="utf-8")
    return run


def run_review_on(tmp_path, *script, run=None, handbook=None, cards=frozenset({"reviewer"})):
    run = make_review_run(tmp_path) if run is None else run
    fake = ScriptedModel(*script)
    tool = review_stand_in() if handbook is None else handbook
    result = rv.run_review(run, ctx=AgentContext(log_dir=run / "agents", call=fake, cards=cards, handbook=tool))
    return run, fake, result, tool


def on_review(*cards):
    """``test_agents_reviewer.GOOD`` with the field ``cards`` on each remark."""
    remarks = [dict(remark) for remark in tr.GOOD["remarks"]]
    for remark, ids in zip(remarks, cards or ([],) * len(remarks)):
        remark["cards"] = list(ids)
    return {"remarks": remarks}


TODAY_REVIEW_INPUTS = [
    "accept_run_id", "acceptance_sha256", "build_run_id", "write_log_sha256", "rounds_sha256", "basis_run_id",
    "basis_block_sha256",
]
ON_REVIEW_INPUTS = [*TODAY_REVIEW_INPUTS, "d0_run_id", "d0_record_sha256", "handbook_cards_sha256", "handbook_embedding_model"]


def test_step_3_asks_once_with_one_query_per_unit_kind_of_the_d0_record(tmp_path, tool_module):
    run, fake, result, tool = run_review_on(tmp_path, on_review())
    assert result.exit_code == 0 and result.outcome.source == "llm"
    assert tool.calls == [("reviewer", REVIEW_QUERIES)]
    assert tool_module.reviewer_queries([op["type"] for op in REVIEW_OPERATIONS.values()]) == REVIEW_QUERIES
    inputs = json.loads(result.path.read_text(encoding="utf-8"))["inputs"]
    assert list(inputs) == ON_REVIEW_INPUTS
    assert inputs["d0_run_id"] == D0_ID and inputs["d0_record_sha256"] == tr._sha(run / "d0" / D0_ID / "d0_record.json")
    assert (inputs["handbook_cards_sha256"], inputs["handbook_embedding_model"]) == (MADE_UP_DIGEST, None)
    rec = _record_of(run / "agents", "reviewer")
    keys = list(rec)
    assert keys[keys.index("book") + 1 : keys.index("book") + 3] == ["cards", "retrievals"]
    assert rec["cards"] == ["reviewer"] and rec["retrievals"] == tool.returned[0].record


@pytest.mark.usefixtures("tool_module")
@pytest.mark.parametrize("name, operations, read", [
    ("other", None, False),
    ("unnamed", None, False),
    ("hashes", {"no_operations": True}, True),
    ("hashes", {"structure_operations": {"CO1": {"type": 7}}}, True),
])
def test_a_d0_record_that_is_unnamed_does_not_hash_or_does_not_read_gives_a_call_with_no_card(
    tmp_path, name, operations, read
):
    run = make_review_run(tmp_path, operations, name=name)
    run, fake, result, tool = run_review_on(tmp_path, tr.GOOD, run=run)
    assert result.exit_code == 0 and result.outcome.source == "llm"
    assert tool.calls == [("reviewer", [])]
    _, off, _ = tr.review(tmp_path / "off", tr.GOOD)
    assert fake.calls[0]["user_prompt"] == off.calls[0]["user_prompt"]
    assert fake.calls[0]["json_schema"] == off.calls[0]["json_schema"] == rv.SCHEMA
    assert fake.calls[0]["system_prompt"] == rv.system_prompt(cards=True)
    inputs = json.loads(result.path.read_text(encoding="utf-8"))["inputs"]
    assert list(inputs) == ON_REVIEW_INPUTS and (inputs["d0_run_id"] is not None) == read


@pytest.mark.usefixtures("tool_module")
def test_a_missing_d0_record_gives_a_call_with_no_card(tmp_path):
    run = tr.make_run(tmp_path)  # acceptance.json names a D0 record that is not in the folder
    run, fake, result, tool = run_review_on(tmp_path, tr.GOOD, run=run)
    assert result.exit_code == 0 and tool.calls == [("reviewer", [])]
    inputs = json.loads(result.path.read_text(encoding="utf-8"))["inputs"]
    assert (inputs["d0_run_id"], inputs["d0_record_sha256"]) == (None, None)


@pytest.mark.usefixtures("tool_module")
def test_the_card_block_comes_after_the_last_status_report_and_the_card_lines_after_the_instructions(tmp_path):
    run, fake, result, tool = run_review_on(tmp_path, on_review())
    (retrieval,) = tool.returned
    call = fake.calls[0]
    prompt = call["user_prompt"]
    assert retrieval.block.startswith(MADE_UP_HEADING) and prompt.count(retrieval.block) == 1
    before, after = prompt.split("\n\n" + retrieval.block + "\n\n")
    assert '"recycles"' in before.split("The last status report of the build stage:")[1]
    assert after.startswith("Check ids you may write in about:")
    _, off, _ = tr.review(tmp_path / "off", tr.GOOD)
    assert prompt.replace("\n\n" + retrieval.block, "", 1) == off.calls[0]["user_prompt"]  # shown()["cards"] is never printed
    instructions = rv.INSTRUCTIONS.read_text(encoding="utf-8")
    cards = rv.CARD_INSTRUCTIONS.read_text(encoding="utf-8")
    assert call["system_prompt"] == instructions.rstrip("\n") + "\n\n" + cards
    assert off.calls[0]["system_prompt"] == instructions


def test_the_reviewers_card_lines_say_what_a_card_is_and_never_cite_a_book():
    text = rv.CARD_INSTRUCTIONS.read_text(encoding="utf-8")
    assert "DEFAULT handbook rule" in text and "named only by its card_id" in text
    assert "each remark's `cards`" in text and "`about` is never a card_id" in text
    assert "count as numbers of the inputs" in text and "never cite a book or a page" in text
    assert not any(ch.isdigit() for ch in text)


@pytest.mark.usefixtures("tool_module")
def test_the_reviewers_schema_gets_cards_on_each_remark_only_where_a_card_is_shown(tmp_path):
    before = json.dumps(rv.SCHEMA, sort_keys=True)
    run, fake, result, tool = run_review_on(tmp_path, on_review())
    schema = fake.calls[0]["json_schema"]
    assert h.strict_schema_problems(schema) == []
    item = schema["properties"]["remarks"]["items"]
    assert item["required"] == ["about", "kind", "text", "cards"]
    assert item["properties"]["cards"] == {"type": "array", "items": {"type": "string", "enum": list(REVIEW_IDS)}}
    assert json.dumps(rv.SCHEMA, sort_keys=True) == before  # the constant stays for an off call
    assert rv.answer_schema() is rv.SCHEMA and rv.answer_schema(()) is rv.SCHEMA


@pytest.mark.usefixtures("tool_module")
def test_the_remarks_keep_the_cards_they_name_and_no_answer_is_refused_for_cards(tmp_path):
    answer = on_review(["MU-R1"], [], ["MU-H1", "MU-A1", "MU-H1"], [])
    run, fake, result, tool = run_review_on(tmp_path, answer)
    assert result.exit_code == 0 and result.outcome.tries == 1
    review = json.loads(result.path.read_text(encoding="utf-8"))
    assert [r["cards"] for r in review["remarks"]] == [["MU-R1"], [], ["MU-H1", "MU-A1"], []]
    assert review["counts"] == {"notes": 3, "concerns": 1}
    rec = _record_of(run / "agents", "reviewer")
    assert rec["value"] == review["remarks"]


def test_the_cards_shown_count_through_shown_and_never_their_query_stage_or_score(tmp_path, tool_module):
    """The words under the page's table, step 3: ReviewInputs.cards holds the cards shown with K-S1's
    PROMPT_FIELDS only; known_numbers and known_number_words count them through shown(); the user
    prompt prints them only in the card block; an off call's shown() has no key cards."""
    run = make_review_run(tmp_path)
    inputs = rv.load_review_inputs(run)
    assert inputs.cards is None and "cards" not in inputs.shown()
    assert [f.name for f in dataclasses.fields(rv.ReviewInputs)][-1] == "cards"
    ratio = {**_made_up_card(REVIEW_CARDS[("column", "review")][0], 613), "stage": "nearest", "score": 0.8125}
    shown = (ratio, _made_up_card(SHARED, 0))
    record = {"seqs": [5, 6], "ids": ["MU-R1", "MU-A1"], "mode": "embedding", "card_file_sha256": MADE_UP_DIGEST, "embedding_model": "made-up-model"}
    retrieval = MadeUpRetrieval(shown, ("MU-R1", "MU-A1"), (("MU-R1", "MU-A1"), ("MU-A1",), (), ("MU-A1",)), "Made-up block", "embedding", (5, 6), record)
    ctx = AgentContext(run / "agents", cards=frozenset({"reviewer"}), handbook=_returns(retrieval))
    call = rv.card_call(ctx, run, inputs)
    assert call.inputs.cards == [{k: card[k] for k in tool_module.PROMPT_FIELDS} for card in shown]
    assert call.inputs.shown()["cards"] == call.inputs.cards and call.ids == ("MU-R1", "MU-A1")
    assert '"card_id"' not in call.user_prompt and "Made-up block" in call.user_prompt
    assert call.retrievals == record and call.inputs.record["handbook_embedding_model"] == "made-up-model"
    text = "M6 fails; a ratio of 1.45, about thrice a count, bears on it."
    answer = {"remarks": [{"about": "M6", "kind": "concern", "text": text, "cards": ["MU-R1", "MU-A1"]}]}
    remarks, problems = rv.check_answer(answer, call.inputs, call.ids)
    assert problems == [] and remarks[0]["cards"] == ["MU-R1", "MU-A1"]
    off = rv.check_answer(answer, inputs)[1]
    assert any("1.45" in p for p in off) and any("thrice" in p for p in off)
    for stray in ("a score of 0.8125", "the query 613", "a ratio of 9.75"):
        bad = {"remarks": [{"about": "M6", "kind": "concern", "text": f"M6 fails; {stray}.", "cards": []}]}
        assert rv.check_answer(bad, call.inputs, call.ids)[1], stray
    assert "cards" not in rv.check_answer(tr.GOOD, inputs)[0][0]


def test_the_reviewer_is_off_while_the_switch_names_only_other_agents(tmp_path):
    run, fake, result, tool = run_review_on(tmp_path, tr.GOOD, cards=frozenset({"basis", "a1"}))
    assert result.exit_code == 0 and tool.calls == []
    rec = _record_of(run / "agents", "reviewer")
    assert rec["inputs_sha256"] == OFF_PINS["reviewer"] and "cards" not in rec and "retrievals" not in rec
    assert list(json.loads(result.path.read_text(encoding="utf-8"))["inputs"]) == TODAY_REVIEW_INPUTS
    assert fake.calls[0]["json_schema"] == rv.SCHEMA
    _assert_no_trace_of_the_tool(run / "agents")


@pytest.mark.usefixtures("tool_module")
def test_a_failed_retrieval_runs_the_review_with_no_card_and_its_record_names_the_error(tmp_path):
    run, fake, result, _ = run_review_on(tmp_path, tr.GOOD, handbook=_raises(Boom("the service is down")))
    assert result.exit_code == 0 and result.outcome.source == "llm"
    _, off, _ = tr.review(tmp_path / "off", tr.GOOD)
    assert fake.calls[0]["user_prompt"] == off.calls[0]["user_prompt"]
    assert fake.calls[0]["json_schema"] == rv.SCHEMA
    rec = _record_of(run / "agents", "reviewer")
    assert rec["cards"] == ["reviewer"] and rec["retrievals"] == failed_record("Boom")
    inputs = json.loads(result.path.read_text(encoding="utf-8"))["inputs"]
    assert list(inputs) == ON_REVIEW_INPUTS and inputs["d0_run_id"] == D0_ID
    assert {k: inputs[k] for k in h.CARD_INPUT_KEYS} == dict.fromkeys(h.CARD_INPUT_KEYS)


def test_a_failed_import_of_the_tool_runs_the_review_with_no_card(tmp_path, monkeypatch):
    monkeypatch.delattr(agents_package, "handbook", raising=False)
    monkeypatch.setitem(sys.modules, TOOL_NAME, None)  # the import fails
    run, fake, result, tool = run_review_on(tmp_path, tr.GOOD)
    assert result.exit_code == 0 and result.outcome.source == "llm" and tool.calls == []  # no query was formed
    _, off, _ = tr.review(tmp_path / "off", tr.GOOD)
    assert fake.calls[0]["user_prompt"] == off.calls[0]["user_prompt"] and fake.calls[0]["json_schema"] == rv.SCHEMA
    retrievals = _record_of(run / "agents", "reviewer")["retrievals"]
    assert retrievals["error_class"] in ("ModuleNotFoundError", "ImportError") and retrievals["seqs"] == []


@pytest.mark.usefixtures("tool_module")
def test_an_exception_after_the_retrieval_runs_the_review_with_no_card(tmp_path):
    """The call site's own try: a card without one of K-S1's prompt fields (a KeyError of what follows
    the retrieval) gives the call of a failed retrieval: no card block, no field cards."""
    card = {k: v for k, v in _made_up_card(SHARED, 0).items() if k != "typical"}
    retrieval = MadeUpRetrieval((card,), ("MU-A1",), ((),) * 4, "Made-up block", "exact_only", (), {"seqs": []})
    run, fake, result, _ = run_review_on(tmp_path, tr.GOOD, handbook=_returns(retrieval))
    assert result.exit_code == 0 and result.outcome.source == "llm"
    _, off, _ = tr.review(tmp_path / "off", tr.GOOD)
    assert fake.calls[0]["user_prompt"] == off.calls[0]["user_prompt"] and fake.calls[0]["json_schema"] == rv.SCHEMA
    assert _record_of(run / "agents", "reviewer")["retrievals"] == failed_record("KeyError")


@pytest.mark.usefixtures("tool_module")
def test_an_exception_after_a_returned_retrieval_keeps_its_seqs_in_the_reviewers_record(tmp_path):
    """The readers' e_a1cards-3 at the reviewer's site, with e_a1cards-2's check of card_inputs: an
    embedding model that is not a text raises inside the call site's try; the review runs with no card,
    and its failed record keeps the seqs of the retrieval that had returned."""
    inner = review_stand_in()
    bad = _through(inner, lambda r: dataclasses.replace(r, record={**r.record, "embedding_model": 5}))
    run, fake, result, _ = run_review_on(tmp_path, tr.GOOD, handbook=bad)
    assert result.exit_code == 0 and result.outcome.source == "llm"
    _, off, _ = tr.review(tmp_path / "off", tr.GOOD)
    assert fake.calls[0]["user_prompt"] == off.calls[0]["user_prompt"] and fake.calls[0]["json_schema"] == rv.SCHEMA
    assert inner.returned[0].seqs == (1, 2, 3, 4)
    rec = _record_of(run / "agents", "reviewer")
    assert rec["retrievals"] == {**failed_record("TypeError"), "seqs": [1, 2, 3, 4]}
    inputs = json.loads(result.path.read_text(encoding="utf-8"))["inputs"]
    assert {k: inputs[k] for k in h.CARD_INPUT_KEYS} == dict.fromkeys(h.CARD_INPUT_KEYS)


@pytest.mark.usefixtures("tool_module")
def test_an_on_review_that_ends_in_an_exception_keeps_its_retrieval(tmp_path):
    """Amendment 123, 123.3, item (d): a pin that differs ends the call before any try; the record
    of record_agent_error keeps the switch and the retrieval after book."""
    run = make_review_run(tmp_path)
    (run / "agents").mkdir(exist_ok=True)
    rv.run_review(run, ctx=AgentContext(log_dir=run / "agents", call=ScriptedModel({"remarks": []})))
    second = run / "accept" / "20261203T020000Z-eeeeee"
    second.mkdir()
    (second / "acceptance.json").write_text(
        (run / "accept" / tr.ACCEPT_ID / "acceptance.json").read_text(encoding="utf-8"), encoding="utf-8"
    )
    tool, fake = review_stand_in(), ScriptedModel(on_review())
    ctx = AgentContext(log_dir=run / "agents", call=fake, effort="low", cards=frozenset({"reviewer"}), handbook=tool)
    result = rv.run_review(run, ctx=ctx)
    assert fake.calls == [] and result.exit_code == 0
    data = json.loads(result.path.read_text(encoding="utf-8"))
    assert (data["source"], data["fallback_reason"], data["remarks"]) == ("fallback", "agent_error", [])
    rec = next(r for r in h.read_records(run / "agents") if r["call_id"] == data["call_id"])
    keys = list(rec)
    assert rec["error_class"] == "PinMismatch" and keys[keys.index("book") + 1 : keys.index("book") + 3] == ["cards", "retrievals"]
    assert rec["cards"] == ["reviewer"] and rec["retrievals"] == tool.returned[0].record


@pytest.mark.usefixtures("tool_module")
def test_the_reviewer_command_refuses_its_switch_while_its_call_site_is_not_wired(tmp_path, monkeypatch, capsys):
    """Amendment 126 (flags-1, flags-2): reviewer.main refuses --cards only for an agent that
    _harness.WIRED_CARD_AGENTS does not hold."""
    monkeypatch.setattr(rv, "WIRED_CARD_AGENTS", ("basis", "a1"))
    run = make_review_run(tmp_path)
    tool, fake = review_stand_in(), ScriptedModel(on_review())
    assert rv.main(["--run-folder", str(run), "--cards", "reviewer"], call=fake, handbook=tool) == rv.EXIT["refused"] == 2
    assert "not wired in this build" in capsys.readouterr().err
    assert fake.calls == [] and tool.calls == [] and h.read_records(run / "agents") == []
    assert not list(run.rglob("review.json"))


@pytest.mark.usefixtures("tool_module")
def test_the_reviewer_command_takes_its_switch_and_runs_with_cards_on(tmp_path, capsys):
    run = make_review_run(tmp_path)
    tool = review_stand_in()
    code = rv.main(["--run-folder", str(run), "--cards", "reviewer"], call=ScriptedModel(on_review()), handbook=tool)
    assert code == 0, capsys.readouterr()
    assert [agent for agent, _ in tool.calls] == ["reviewer"]
    assert _record_of(run / "agents", "reviewer")["cards"] == ["reviewer"]


def _seen_through(monkeypatch, module, name, seen):
    """``module.name`` as it was, keeping each context that it is called with."""
    real = getattr(module, name)

    def keep(*args, ctx, **kwargs):
        seen.append(ctx)
        return real(*args, ctx=ctx, **kwargs)

    monkeypatch.setattr(module, name, keep)


@pytest.mark.parametrize("agent", ["basis", "reviewer"])
def test_a_command_without_the_switch_builds_the_context_of_before_the_hook(tmp_path, monkeypatch, capsys, agent):
    """The readers' flags-7, B-S2's part: ``main`` with ``--cards`` left out builds the context of
    before the hook (``cards`` frozenset(), ``handbook`` None), and its call is the off call (the off
    pin, no key ``cards`` or ``retrievals``)."""
    seen = []
    if agent == "basis":
        _seen_through(monkeypatch, ba, "run_basis", seen)
        folder = tb.make_folder(tmp_path)
        a, r = tb.write_sheet(tmp_path)
        fake = ScriptedModel(tb.GOOD)
        argv = ["--run-folder", str(folder), "--answers", str(a), "--reactions", str(r)]
        code = ba.main(argv, seam=tb.standin_seam()[0], call=fake)
    else:
        _seen_through(monkeypatch, rv, "run_review", seen)
        folder = tr.make_run(tmp_path)
        fake = ScriptedModel(tr.GOOD)
        code = rv.main(["--run-folder", str(folder)], call=fake)
    assert code == 0, capsys.readouterr()
    (ctx,) = seen
    assert ctx == AgentContext(log_dir=folder / "agents", live=False, call=fake)
    assert ctx.cards == frozenset() and ctx.handbook is None
    rec = _record_of(folder / "agents", agent)
    assert rec["inputs_sha256"] == OFF_PINS[agent] and "cards" not in rec and "retrievals" not in rec


@pytest.mark.usefixtures("tool_module")
@pytest.mark.parametrize(("how", "error"), NOT_READ)
def test_a_card_lines_file_that_does_not_read_runs_the_review_as_a_failed_retrieval(tmp_path, monkeypatch, how, error):
    """A build may hold a card instruction file out (the page, section 6, item 6): the call runs with
    the instructions alone, no card block and no field cards, and asks no retrieval."""
    monkeypatch.setattr(rv, "CARD_INSTRUCTIONS", card_lines_that_do_not_read(tmp_path, how))
    run, fake, result, tool = run_review_on(tmp_path, tr.GOOD)
    assert result.exit_code == 0 and result.outcome.source == "llm" and tool.calls == []
    _, off, _ = tr.review(tmp_path / "off", tr.GOOD)
    assert [fake.calls[0][k] for k in ("system_prompt", "user_prompt")] == [off.calls[0][k] for k in ("system_prompt", "user_prompt")]
    assert fake.calls[0]["json_schema"] == rv.SCHEMA
    assert _record_of(run / "agents", "reviewer")["retrievals"] == failed_record(error)


def test_a1s_module_that_does_not_import_gives_no_type(tmp_path, monkeypatch):
    run = make_review_run(tmp_path)
    acceptance = json.loads((run / "accept" / tr.ACCEPT_ID / "acceptance.json").read_text(encoding="utf-8"))
    monkeypatch.delattr(agents_package, "a1_variables", raising=False)
    monkeypatch.setitem(sys.modules, "sketch2sim.optim.agents.a1_variables", None)  # the import fails
    assert rv.case_unit_types(run, acceptance) == ((), {"d0_run_id": None, "d0_record_sha256": None})


@pytest.mark.usefixtures("tool_module")
def test_the_retrievals_time_comes_out_of_the_reviewers_budget(tmp_path, monkeypatch):
    now = [1000.0]
    monkeypatch.setattr(h, "_clock", lambda: now[0])
    tool = review_stand_in()

    def slow(ctx, agent, queries):
        now[0] += 200.0
        return tool(ctx, agent, queries)

    run, fake, result, _ = run_review_on(tmp_path, on_review(), handbook=slow)
    assert result.exit_code == 0 and result.outcome.source == "llm"
    assert _record_of(run / "agents", "reviewer")["budget"] == {"budget_s": rv.REVIEW_BUDGET_S - 200.0, "stopped": False}
    off, _, _ = tr.review(tmp_path / "off", tr.GOOD)
    assert _record_of(off / "agents", "reviewer")["budget"]["budget_s"] == rv.REVIEW_BUDGET_S


def test_the_retrievals_time_comes_out_of_the_basis_budget(tmp_path, monkeypatch):
    now = [1000.0]
    monkeypatch.setattr(h, "_clock", lambda: now[0])
    tool = CardStandIn()

    def slow(ctx, agent, queries):
        now[0] += 300.0
        return tool(ctx, agent, queries)

    folder, fake, result, _ = run_basis_on(tmp_path, on_answer(), handbook=slow)
    assert result.exit_code == 0, result
    assert _record_of(folder / "agents", "basis")["budget"] == {"budget_s": ba.BASIS_BUDGET_S - 300.0, "stopped": False}


@pytest.mark.parametrize(("how", "error"), NOT_READ)
def test_a_card_lines_file_that_does_not_read_runs_the_basis_call_as_a_failed_retrieval(tmp_path, monkeypatch, how, error):
    monkeypatch.setattr(ba, "CARD_INSTRUCTIONS", card_lines_that_do_not_read(tmp_path, how))
    folder, fake, result, tool = run_basis_on(tmp_path, tb.GOOD)
    assert result.exit_code == 0, result
    assert tool.calls == []  # the card lines are read first: no retrieval
    _, off, _ = tb.run(tmp_path / "off", tb.GOOD)
    for key in ("system_prompt", "user_prompt", "json_schema"):
        assert fake.calls[0][key] == off.calls[0][key], key
    assert _record_of(folder / "agents", "basis")["retrievals"] == failed_record(error)


# -- step 2: A1's cards (the page, section 5, step 2, with the words of amendment 123) --------------

A1_CARDS = {
    "outlet_temperature": (
        ("T-HX", "heater", "outlet_temperature", "A made-up rule that is also a row of the table.", 50.0, 400.0),
        ("MU-H2", "heater", "outlet_temperature", "A made-up rule beside an outlet temperature."),
    ),
    "split_fraction": (("MU-T1", "tee", "split_fraction", "A made-up rule on a split.", 0.2, 0.5),),
    "stage_count": (("MU-S1", "column", "stage_count", "A made-up rule on a count of stages."),),
}
"""Made-up cards by A1's slot name. T-HX shares its id with a made-up row of A1's tests (``ta.ROWS``),
which fits the slot HX1_T and so is shown as a row."""
A1_IDS = ("T-HX", "MU-H2", "MU-T1", "MU-S1")
A1_RELATED = ("MU-H2", "MU-T1", "MU-S1")
A1_ROWS_SHOWN = {"T-HX", "SPLIT", "RR"}
A1_QUERIES = [
    ("heater", "heaterop", "outlet_temperature"),
    ("heater", "flashtank", "outlet_pressure"),
    ("tee", "teeop", "split_fraction"),
    ("column", "distillation", "reflux_ratio"),
    ("column", "distillation", "top_pressure"),
    ("stream", None, "feed_ratio"),
    ("column", "distillation", "stage_count"),
]
"""The queries of the skeleton case of A1's tests by the page's words: (the slot's unit kind, the HYSYS
type of the slot's equipment, the slot), one per pair of unit kind and slot. FL1_P's handle is a stream
that the heater makes, so its unit kind is the heater's while its equipment is the flash tank."""


def a1_stand_in(cards=None, model=None):
    return CardStandIn(A1_CARDS if cards is None else cards, model=model)


def a1_inputs(tmp_path):
    base = ta.write_base(tmp_path / "base")
    skeleton = tmp_path / "skeleton.json"
    skeleton.write_text(json.dumps(ta.skeleton()), encoding="utf-8")
    return a1.load_base_inputs(base, skeleton)


def run_a1_on(tmp_path, *script, handbook=None, cards=frozenset({"a1"})):
    inputs = a1_inputs(tmp_path)
    fake = ScriptedModel(*script)
    tool = a1_stand_in() if handbook is None else handbook
    ctx = AgentContext(log_dir=tmp_path / "run" / "agents", call=fake, cards=cards, handbook=tool)
    return a1.propose(inputs, ctx, reader=None, handbook=ta.ROWS), fake, tool


def run_a1_off(tmp_path, *script):
    result, fake, _ = ta.run(a1_inputs(tmp_path), tmp_path, *script)
    return result, fake


def a1_on_answer(named=None):
    """A1's good answer of its tests, each variable with the cards that ``named`` gives it (none else)."""
    answer = ta.good_answer()
    for item in answer["variables"]:
        item["cards"] = list((named or {}).get(item["id"], ()))
    return answer


def a1_input_of(tmp_path) -> dict:
    return json.loads((tmp_path / "run" / "agents" / a1.INPUT_FILE).read_text(encoding="utf-8"))


def a1_card_system_prompt() -> str:
    return a1.SYSTEM_PROMPT.rstrip("\n") + "\n\n" + a1.CARD_INSTRUCTIONS.read_text(encoding="utf-8")


@pytest.mark.usefixtures("tool_module")
def test_step_2_asks_once_with_one_query_per_pair_of_unit_kind_and_slot(tmp_path):
    result, fake, tool = run_a1_on(tmp_path, a1_on_answer())
    assert result.outcome.source == "llm" and len(fake.calls) == 1
    assert [(agent, [tuple(q) for q in queries]) for agent, queries in tool.calls] == [("a1", A1_QUERIES)]


def test_the_related_block_comes_after_the_handbook_rows_and_holds_no_row_shown(tmp_path, tool_module):
    _, fake, tool = run_a1_on(tmp_path, a1_on_answer())
    _, off = run_a1_off(tmp_path / "off", ta.good_answer())
    block, related = tool_module.block_without(tool.returned[0], A1_ROWS_SHOWN)
    assert related == A1_RELATED and block.startswith(tool_module.RELATED_HEADING)
    on_prompt, off_prompt = fake.calls[0]["user_prompt"], off.calls[0]["user_prompt"]
    end = off_prompt.rindex("\nGive keep and bounds")  # today's prompt: the rows, then this last line
    assert on_prompt == off_prompt[:end] + "\n" + block + off_prompt[end:]
    assert '"card_id": "T-HX"' not in on_prompt and '"row_id": "T-HX"' in on_prompt  # the row stays a row


@pytest.mark.usefixtures("tool_module")
def test_a1s_card_lines_follow_its_instructions_and_never_cite_a_book(tmp_path):
    _, fake, _ = run_a1_on(tmp_path, a1_on_answer())
    assert fake.calls[0]["system_prompt"] == a1_card_system_prompt()
    text = a1.CARD_INSTRUCTIONS.read_text(encoding="utf-8")
    assert "DEFAULT handbook rule" in text and "named only by its card_id" in text
    assert "each variable's `cards`" in text and "handbook_row" in text
    assert "never cite a book or a page" in text
    assert "from the ids that the schema lists" in text and "never in the justification" in text  # the review of 528d8485
    assert not any(ch.isdigit() for ch in text)


def test_a1s_schema_gets_cards_on_each_variable_only_where_a_card_is_shown(tmp_path, tool_module):
    _, fake, _ = run_a1_on(tmp_path, a1_on_answer())
    schema = fake.calls[0]["json_schema"]
    item = schema["properties"]["variables"]["items"]
    assert item["properties"]["cards"] == {"type": "array", "items": {"type": "string", "enum": list(A1_IDS)}}
    assert item["required"][-1] == "cards" and h.strict_schema_problems(schema) == []
    assert "cards" not in schema["properties"]["structural"]["items"]["properties"]
    _, off = run_a1_off(tmp_path / "off", ta.good_answer())
    _, none, _ = run_a1_on(tmp_path / "none", ta.good_answer(), handbook=a1_stand_in(cards={}))
    assert none.calls[0]["json_schema"] == off.calls[0]["json_schema"]
    assert none.calls[0]["user_prompt"] == off.calls[0]["user_prompt"]
    assert none.calls[0]["system_prompt"] == a1_card_system_prompt()


@pytest.mark.usefixtures("tool_module")
def test_a1s_answer_keeps_the_cards_it_names_and_variables_json_holds_none(tmp_path):
    named = {"HX1_T": ["T-HX", "MU-H2"], "TEE1_split": ["MU-T1"]}
    result, _, _ = run_a1_on(tmp_path, a1_on_answer(named))
    assert result.outcome.source == "llm" and result.outcome.tries == 1
    rec = _record_of(tmp_path / "run" / "agents", "A1")
    assert {v["id"]: v["cards"] for v in rec["answer"]["variables"]} == {
        v["id"]: named.get(v["id"], []) for v in ta.good_answer()["variables"]
    }
    off, _ = run_a1_off(tmp_path / "off", ta.good_answer())
    assert result.variables_json == off.variables_json and not a1._has_key(result.variables_json, "cards")


@pytest.mark.usefixtures("tool_module")
@pytest.mark.parametrize("named", [{}, {"HX1_T": ["MU-S1"], "FL1_P": ["T-HX", "MU-T1"]}])
def test_no_a1_answer_is_refused_for_the_cards_it_names_or_leaves_out(tmp_path, named):
    result, fake, _ = run_a1_on(tmp_path, a1_on_answer(named))
    assert result.outcome.source == "llm" and len(fake.calls) == 1


@pytest.mark.usefixtures("tool_module")
def test_an_id_that_the_schema_does_not_list_is_the_schemas_refusal_never_a1s(tmp_path):
    """a1_cards.md: no answer is refused for which of the listed card_ids it names or leaves out. An
    id that the schema does not list, or a variable without the field, is refused by the schema
    check (the strict mode makes both impossible), never by check_answer (the review of 528d8485)."""
    _, fake, _ = run_a1_on(tmp_path, a1_on_answer())
    schema = fake.calls[0]["json_schema"]
    assert h.schema_problems(a1_on_answer({"HX1_T": list(A1_IDS)}), schema) == []
    assert h.schema_problems(a1_on_answer({"HX1_T": ["NOT-LISTED"]}), schema)
    assert h.schema_problems(ta.good_answer(), schema)  # no field cards


@pytest.mark.usefixtures("tool_module")  # the tool imports: the retrieval would be asked
def test_a_refused_a1_input_asks_no_retrieval(tmp_path):
    """The refusal of a key that A1 never sends comes before any retrieval, with the switch on as
    off (the review of 528d8485, finding 1): nothing is asked and a1_input.json is not written."""
    tool = a1_stand_in()
    log_dir = tmp_path / "run" / "agents"
    ctx = AgentContext(log_dir=log_dir, call=ScriptedModel(a1_on_answer()), cards=frozenset({"a1"}), handbook=tool)
    with pytest.raises(a1.A1InputError, match="the prompt input holds the key 'upper'"):
        a1.propose(a1_inputs(tmp_path), ctx, reader=None, handbook=ta.ROWS, answers={"upper": "made up"})
    assert tool.calls == [] and not (log_dir / a1.INPUT_FILE).exists()


def test_a_card_whose_id_is_a_row_not_shown_stays_in_the_block_and_the_enum(tmp_path, tool_module):
    """Only the rows shown leave the block: a card whose id is a row of the table that fits no slot
    of the case (T-SPAN of A1's tests) is a card of the block like any other."""
    span = ("T-SPAN", "heater", "outlet_temperature", "A made-up rule that is a row of the table not shown.")
    cards = {**A1_CARDS, "outlet_temperature": (*A1_CARDS["outlet_temperature"], span)}
    _, fake, tool = run_a1_on(tmp_path, a1_on_answer(), handbook=a1_stand_in(cards))
    block, related = tool_module.block_without(tool.returned[0], A1_ROWS_SHOWN)
    assert "T-SPAN" in related and "T-SPAN" in tool.returned[0].ids
    prompt = fake.calls[0]["user_prompt"]
    assert block in prompt and '"row_id": "T-SPAN"' not in prompt  # a card of the block, no row shown
    item = fake.calls[0]["json_schema"]["properties"]["variables"]["items"]
    assert "T-SPAN" in item["properties"]["cards"]["items"]["enum"]


@pytest.mark.usefixtures("tool_module")
def test_a1_input_gets_the_two_card_keys_only_when_on_and_the_record_its_retrieval(tmp_path):
    _, _, tool = run_a1_on(tmp_path / "on", a1_on_answer(), handbook=a1_stand_in(model="made-up-embedding"))
    run_a1_off(tmp_path / "off", ta.good_answer())
    on, off = a1_input_of(tmp_path / "on"), a1_input_of(tmp_path / "off")
    assert list(on) == [*off, *h.CARD_INPUT_KEYS] and {k: on[k] for k in off} == off
    assert [on[k] for k in h.CARD_INPUT_KEYS] == [MADE_UP_DIGEST, "made-up-embedding"]
    rec = _record_of(tmp_path / "on" / "run" / "agents", "A1")
    keys = list(rec)
    assert keys[keys.index("book") + 1 : keys.index("book") + 3] == ["cards", "retrievals"]
    assert rec["cards"] == ["a1"] and rec["retrievals"] == tool.returned[0].record


def test_a1_is_off_while_the_switch_names_only_other_agents(tmp_path):
    result, fake, tool = run_a1_on(tmp_path, ta.good_answer(), cards=frozenset({"basis", "reviewer"}))
    assert result.outcome.source == "llm" and tool.calls == []
    rec = _record_of(tmp_path / "run" / "agents", "A1")
    assert rec["inputs_sha256"] == OFF_PINS["A1"] and "cards" not in rec and "retrievals" not in rec
    assert fake.calls[0]["system_prompt"] == a1.SYSTEM_PROMPT
    assert not set(h.CARD_INPUT_KEYS) & set(a1_input_of(tmp_path))
    _assert_no_trace_of_the_tool(tmp_path / "run" / "agents")


@pytest.mark.usefixtures("tool_module")
def test_a_failed_retrieval_runs_the_a1_call_with_no_card_and_its_record_names_the_error(tmp_path):
    result, fake, _ = run_a1_on(tmp_path, ta.good_answer(), handbook=_raises(Boom("the service is down")))
    assert result.outcome.source == "llm"
    _, off = run_a1_off(tmp_path / "off", ta.good_answer())
    for key in ("user_prompt", "json_schema"):
        assert fake.calls[0][key] == off.calls[0][key], key
    assert fake.calls[0]["system_prompt"] == a1_card_system_prompt()  # the agent is on: its card lines stand
    rec = _record_of(tmp_path / "run" / "agents", "A1")
    assert rec["cards"] == ["a1"] and rec["retrievals"] == failed_record("Boom")
    assert {k: a1_input_of(tmp_path)[k] for k in h.CARD_INPUT_KEYS} == dict.fromkeys(h.CARD_INPUT_KEYS)


def test_a_failed_import_of_the_tool_runs_the_a1_call_with_no_card(tmp_path, monkeypatch):
    monkeypatch.delattr(agents_package, "handbook", raising=False)
    monkeypatch.setitem(sys.modules, TOOL_NAME, None)  # the import fails
    result, fake, tool = run_a1_on(tmp_path, ta.good_answer())
    assert result.outcome.source == "llm" and tool.calls == []  # no query was formed
    _, off = run_a1_off(tmp_path / "off", ta.good_answer())
    for key in ("user_prompt", "json_schema"):
        assert fake.calls[0][key] == off.calls[0][key], key
    retrievals = _record_of(tmp_path / "run" / "agents", "A1")["retrievals"]
    assert retrievals["error_class"] in ("ModuleNotFoundError", "ImportError") and retrievals["seqs"] == []


_CARD_WITHOUT_ID = {k: v for k, v in _made_up_card(A1_CARDS["split_fraction"][0], 2).items() if k != "card_id"}


@pytest.mark.usefixtures("tool_module")
@pytest.mark.parametrize(
    ("retrieval", "error"),
    [
        (MadeUpRetrieval((_CARD_WITHOUT_ID,), ("MU-T1",), ((),) * 7, "", "exact_only", (), {"seqs": []}), "KeyError"),
        (MadeUpRetrieval((), 7, ((),) * 7, "", "exact_only", (), {"seqs": []}), "TypeError"),
        (MadeUpRetrieval((), (), ((),) * 7, "", "exact_only", (), "retrieved"), "AttributeError"),
    ],
)
def test_an_exception_after_the_retrieval_runs_the_a1_call_with_no_card(tmp_path, retrieval, error):
    """The call site's own try (amendment 123, 123.3, item (b)): what follows the retrieval (the related
    block, the ids, the record) fails, and the call runs as for a failed retrieval."""
    result, fake, _ = run_a1_on(tmp_path, ta.good_answer(), handbook=_returns(retrieval))
    assert result.outcome.source == "llm"
    _, off = run_a1_off(tmp_path / "off", ta.good_answer())
    for key in ("user_prompt", "json_schema"):
        assert fake.calls[0][key] == off.calls[0][key], key
    assert _record_of(tmp_path / "run" / "agents", "A1")["retrievals"] == failed_record(error)


@pytest.mark.usefixtures("tool_module")
@pytest.mark.parametrize(("how", "error"), NOT_READ)
def test_a_card_lines_file_that_does_not_read_runs_the_a1_call_as_a_failed_retrieval(tmp_path, monkeypatch, how, error):
    monkeypatch.setattr(a1, "CARD_INSTRUCTIONS", card_lines_that_do_not_read(tmp_path, how))
    result, fake, tool = run_a1_on(tmp_path, ta.good_answer())
    assert result.outcome.source == "llm" and tool.calls == []  # the card lines are read first: no retrieval
    _, off = run_a1_off(tmp_path / "off", ta.good_answer())
    for key in ("system_prompt", "user_prompt", "json_schema"):
        assert fake.calls[0][key] == off.calls[0][key], key
    assert _record_of(tmp_path / "run" / "agents", "A1")["retrievals"] == failed_record(error)


def _a1_enum(fake):
    item = fake.calls[0]["json_schema"]["properties"]["variables"]["items"]
    return item["properties"]["cards"]["items"]["enum"] if "cards" in item["properties"] else None


@pytest.mark.usefixtures("tool_module")
def test_a1s_enum_names_no_id_that_the_model_is_not_shown(tmp_path):
    """The readers' e_a1cards-1, as the basis agent's site since c9d74ab5: A1's enum holds only the
    retrieval's ids that stand in the related block or as a handbook row shown. An id that the
    retrieval names with no card (MU-Z9), or a row of the table that is not shown (T-SPAN), is in no
    enum; with no card at all, only the row shown (T-HX) stays, and the user prompt is the off one."""
    more = _through(a1_stand_in(), lambda r: dataclasses.replace(r, ids=(*r.ids, "MU-Z9", "T-SPAN")))
    result, fake, _ = run_a1_on(tmp_path / "more", a1_on_answer(), handbook=more)
    assert result.outcome.source == "llm", result.outcome.errors
    assert _a1_enum(fake) == list(A1_IDS)
    assert "MU-Z9" not in fake.calls[0]["user_prompt"] and '"row_id": "T-SPAN"' not in fake.calls[0]["user_prompt"]
    no_card = _through(a1_stand_in(), lambda r: dataclasses.replace(r, cards=()))
    result, fake, _ = run_a1_on(tmp_path / "rows", a1_on_answer(), handbook=no_card)
    assert result.outcome.source == "llm", result.outcome.errors
    assert _a1_enum(fake) == ["T-HX"]
    _, off = run_a1_off(tmp_path / "off", ta.good_answer())
    assert fake.calls[0]["user_prompt"] == off.calls[0]["user_prompt"]  # no related block


@pytest.mark.usefixtures("tool_module")
def test_a_record_value_that_json_cannot_write_runs_the_a1_call_with_no_card(tmp_path):
    """The readers' e_a1cards-2 (a record value that is not JSON-safe): card_inputs raises inside A1's
    try, so the call runs as for a failed retrieval and ``a1_input.json`` is written, with the two keys
    null; the failed record keeps the seqs of the retrieval that had returned (e_a1cards-3)."""
    inner = a1_stand_in()
    bad = _through(inner, lambda r: dataclasses.replace(r, record={**r.record, "card_file_sha256": b"\x00" * 32}))
    result, fake, _ = run_a1_on(tmp_path, ta.good_answer(), handbook=bad)
    assert result.outcome.source == "llm", result.outcome.errors
    _, off = run_a1_off(tmp_path / "off", ta.good_answer())
    for key in ("user_prompt", "json_schema"):
        assert fake.calls[0][key] == off.calls[0][key], key
    assert fake.calls[0]["system_prompt"] == a1_card_system_prompt()
    assert inner.returned[0].seqs == tuple(range(1, len(A1_QUERIES) + 1))
    rec = _record_of(tmp_path / "run" / "agents", "A1")
    assert rec["cards"] == ["a1"] and rec["retrievals"] == {**failed_record("TypeError"), "seqs": list(inner.returned[0].seqs)}
    assert {k: a1_input_of(tmp_path)[k] for k in h.CARD_INPUT_KEYS} == dict.fromkeys(h.CARD_INPUT_KEYS)


@pytest.mark.usefixtures("tool_module")
def test_a_card_id_that_is_no_text_runs_the_a1_call_with_no_card(tmp_path):
    """The readers' e_a1cards-2 (an id that is not a string): a card shown whose id is 7 reaches
    cards_field, which raises inside A1's try; the call runs with the off user prompt and schema, and
    the failed record keeps the seqs of the retrieval that had returned (e_a1cards-3)."""
    inner = a1_stand_in()
    card = {**_made_up_card(A1_CARDS["stage_count"][0], 6), "card_id": 7}
    bad = _through(inner, lambda r: dataclasses.replace(r, cards=(*r.cards, card), ids=(*r.ids, 7)))
    result, fake, _ = run_a1_on(tmp_path, ta.good_answer(), handbook=bad)
    assert result.outcome.source == "llm", result.outcome.errors
    _, off = run_a1_off(tmp_path / "off", ta.good_answer())
    for key in ("user_prompt", "json_schema"):
        assert fake.calls[0][key] == off.calls[0][key], key
    rec = _record_of(tmp_path / "run" / "agents", "A1")
    assert rec["retrievals"] == {**failed_record("TypeError"), "seqs": list(inner.returned[0].seqs)}
    assert rec["retrievals"]["seqs"]


def test_a1_queries_that_raise_run_the_a1_call_with_no_card(tmp_path, tool_module, monkeypatch):
    """The readers' e_a1cards-5 (d): the tool's a1_queries raising (inside A1's try, before the
    retrieval) asks no retrieval; the call runs as for a failed retrieval: the off user prompt and
    schema, the card lines, and a record with no seqs that names the error's class."""

    def boom(*args, **kwargs):
        raise Boom("the queries do not form")

    monkeypatch.setattr(tool_module, "a1_queries", boom)
    result, fake, tool = run_a1_on(tmp_path, ta.good_answer())
    assert result.outcome.source == "llm" and tool.calls == []
    _, off = run_a1_off(tmp_path / "off", ta.good_answer())
    for key in ("user_prompt", "json_schema"):
        assert fake.calls[0][key] == off.calls[0][key], key
    assert fake.calls[0]["system_prompt"] == a1_card_system_prompt()
    rec = _record_of(tmp_path / "run" / "agents", "A1")
    assert rec["cards"] == ["a1"] and rec["retrievals"] == failed_record("Boom")
    assert {k: a1_input_of(tmp_path)[k] for k in h.CARD_INPUT_KEYS} == dict.fromkeys(h.CARD_INPUT_KEYS)


def _a1_check_argv(tmp_path) -> list[str]:
    base = ta.write_base(tmp_path / "base")
    skeleton = tmp_path / "skeleton.json"
    skeleton.write_text(json.dumps(ta.skeleton()), encoding="utf-8")
    return ["a1", "--base", str(base), "--skeleton", str(skeleton), "--run-folder", str(tmp_path / "check")]


def test_live_check_takes_the_switch_on_its_a1_subcommand_only(capsys):
    parser = lc.build_parser()
    assert parser.parse_args(["a1", "--base", "b", "--run-folder", "r", "--cards", "a1"]).cards == frozenset({"a1"})
    assert parser.parse_args(["a1", "--base", "b", "--run-folder", "r"]).cards == frozenset()
    for argv in (
        ["a1", "--base", "b", "--run-folder", "r", "--cards", "basis"],
        ["a1", "--base", "b", "--run-folder", "r", "--cards", "a1,a1"],
        ["a2", "--search-folder", "s", "--run-folder", "r", "--cards", "a1"],
        ["a3", "--search-folder", "s", "--run-folder", "r", "--cards", "a1"],
    ):
        with pytest.raises(SystemExit) as stop:
            parser.parse_args(argv)
        assert stop.value.code == 2, argv
    capsys.readouterr()


def test_live_check_a1s_plan_names_the_switch_only_when_it_is_given(tmp_path, capsys):
    argv = _a1_check_argv(tmp_path)
    assert lc.main(argv) == 0
    assert "cards" not in json.loads(capsys.readouterr().out)
    assert lc.main([*argv, "--cards", "a1"]) == 0
    assert json.loads(capsys.readouterr().out)["cards"] == ["a1"]
    assert not (tmp_path / "check").exists()  # a plan writes nothing


def test_live_check_a1_refuses_its_switch_while_a1s_call_site_is_not_wired(tmp_path, monkeypatch, capsys):
    """Amendment 126 (flags-1, flags-2): with a1 not in _harness.WIRED_CARD_AGENTS, --cards a1 is
    refused with exit 2, a plan included, and nothing is written; left out, the plan stands."""
    monkeypatch.setattr(h, "WIRED_CARD_AGENTS", ("basis", "reviewer"))
    argv = _a1_check_argv(tmp_path)
    assert lc.main([*argv, "--cards", "a1"]) == 2
    assert "not wired in this build" in json.loads(capsys.readouterr().out)["refused"]
    assert lc.main(argv) == 0 and "refused" not in json.loads(capsys.readouterr().out)
    assert not (tmp_path / "check").exists()


def _without_rows(answer):
    """The answer with no handbook row named: live_check's A1 reads the shipped table, not ``ta.ROWS``."""
    for item in answer["variables"]:
        item.update({"handbook_row": None, "class": "guess"})
    return answer


@pytest.mark.usefixtures("tool_module")
def test_live_check_a1_runs_with_cards_on_and_reports_their_counts(tmp_path, capsys):
    """The counts of the cards (no id, no text), with the readers' e_a1cards-4: ``in_justification``,
    how many of the ids shown stand in a variable's justification of ``variables.json`` (here MU-H2,
    twice, in two variables: one id). A-S1 prints it as a note line, never a failure."""
    tool = a1_stand_in()
    answer = _without_rows(a1_on_answer({"HX1_T": ["MU-H2"], "TEE1_split": ["MU-T1", "MU-H2"]}))
    by_id = {v["id"]: v for v in answer["variables"]}
    by_id["HX1_T"]["justification"] = "Inside the heater's usual outlet range, as MU-H2 says."
    by_id["FL1_P"]["justification"] = "Around the base pressure (MU-H2; not MU-H20)."
    code = lc.main([*_a1_check_argv(tmp_path), "--live", "--cards", "a1"], call=ScriptedModel(answer), handbook=tool)
    out = capsys.readouterr().out
    assert code == 0, out
    assert [agent for agent, _ in tool.calls] == ["a1"]
    rec = _record_of(tmp_path / "check" / "agents", "A1")
    assert rec["cards"] == ["a1"] and rec["retrievals"] == tool.returned[0].record
    assert json.loads(out)["cards"] == {"mode": "exact_only", "shown": len(A1_IDS), "named": 2, "in_justification": 1}


@pytest.mark.usefixtures("tool_module")
def test_live_check_a1_leaves_the_tables_rows_out_of_in_justification(tmp_path, capsys):
    """Amendment 133, 133.4, item 2 (a) (the readers' j_agents-1 on 413532e): the table's rows are cards
    too, with the same ids, and A1's base prompt shows them by id, so ``in_justification`` leaves their
    ids out. Here a row of the shipped table that the check's case shows with a slot is also one of the
    retrieval's cards, in the enum, and a justification names it beside MU-H2: the count is 1, not 2.
    ``shown`` keeps the row's id."""
    argv = _a1_check_argv(tmp_path)
    _, slots, _, _ = lc._a1_slots(lc.build_parser().parse_args(argv))
    pairs = [(row, s) for s in slots for row in a1.load_handbook() if row.relevant(s)]
    assert pairs, "the check's case shows no row of the shipped table"
    row, slot = pairs[0]
    assert row.row_id not in A1_IDS
    made_up = (row.row_id, slot.unit_kind, slot.slot, "A made-up rule with a table row's id.")
    tool = a1_stand_in({**A1_CARDS, slot.slot: (*A1_CARDS.get(slot.slot, ()), made_up)})
    answer = _without_rows(a1_on_answer({"HX1_T": ["MU-H2"], "TEE1_split": ["MU-T1", "MU-H2"]}))
    {v["id"]: v for v in answer["variables"]}["HX1_T"]["justification"] = f"As {row.row_id} and MU-H2 say."
    fake = ScriptedModel(answer)
    code = lc.main([*argv, "--live", "--cards", "a1"], call=fake, handbook=tool)
    out = capsys.readouterr().out
    assert code == 0, out
    rec = _record_of(tmp_path / "check" / "agents", "A1")
    assert row.row_id in rec["retrievals"]["ids"] and row.row_id in _a1_enum(fake)
    want = {"mode": "exact_only", "shown": len(A1_IDS) + 1, "named": 2, "in_justification": 1}
    assert json.loads(out)["cards"] == want


def test_in_justification_counts_each_id_shown_once_as_a_whole_id():
    """The readers' e_a1cards-4: an id counts once, wherever and however often it stands, and only as a
    whole id (MU-S1 is not in MU-S10 nor in MU-S1-b nor in XMU-S1); anything that is not a list of ids
    or not ``variables.json``'s mapping gives 0."""
    written = {"variables": [
        {"id": "A", "justification": "As MU-S1 and MU-S1 say; see also XMU-H2 and MU-T10."},
        {"id": "B", "justification": "T-HX."},
        {"id": "C", "justification": None},
        "no mapping",
    ]}
    assert lc.in_justification(["MU-S1", "MU-H2", "T-HX", "MU-S1", "MU-T1", 7, ""], written) == 2
    assert lc.in_justification(["MU-T10"], written) == 1
    for text in ("see MU-S10", "see MU-S1-b", "see XMU-S1", "see MU-S1_b"):
        assert lc.in_justification(["MU-S1"], {"variables": [{"justification": text}]}) == 0, text
    for ids, data in ((None, written), ("MU-S1", written), (["MU-S1"], None), (["MU-S1"], {"variables": None}), (["MU-S1"], [])):
        assert lc.in_justification(ids, data) == 0


def test_live_check_a1_without_the_switch_reports_no_cards(tmp_path, capsys):
    tool = a1_stand_in()
    code = lc.main([*_a1_check_argv(tmp_path), "--live"], call=ScriptedModel(_without_rows(ta.good_answer())), handbook=tool)
    out = capsys.readouterr().out
    assert code == 0, out
    assert tool.calls == [] and "cards" not in json.loads(out)
    rec = _record_of(tmp_path / "check" / "agents", "A1")
    assert "cards" not in rec and "retrievals" not in rec


# -- B-S2's lines against K-S1's module, wherever it is in the tree (a build) ----------------------


def test_b_s2s_query_and_fragment_lines_agree_with_k_s1s_helpers():
    handbook = pytest.importorskip(TOOL_NAME)
    for package, stages, feed in itertools.product((False, True), repeat=3):
        asks = ba.Asks(package=package, substitutions=(), tears=False, column="CO1", stages=stages, feed_stage=feed)
        mine, parts = ba.card_queries(asks, "distillation")
        theirs = handbook.basis_queries(package=package, stages=stages, feed_stage=feed, column_type="distillation")
        assert mine == [tuple(q) for q in theirs]
        assert len(parts["package"]) + len(parts["column"]) == len(mine)
    tool = handbook.stand_in()
    got = tool(None, "basis", ALL_QUERIES)
    assert h.card_ids(got, [1, 2]) == handbook.ids_for(got, [1, 2])
    assert h.card_ids(got) == tuple(got.ids)
    for ids in ((), ("MU-1",), ("MU-1", "MU-2", "MU-1")):
        assert h.cards_field(ids) == handbook.cards_schema(ids)
    assert h.card_inputs(got) == handbook.inputs_of(got)
    assert set(h.CARD_AGENTS) == set(handbook.AGENTS) and h.EMBEDDING_KEY == handbook.PIN_KEY
    assert h.EXACT_ONLY == handbook.EXACT_ONLY and set(h.failed_retrieval("X", 1).record) - {"error_class"} == set(got.record)


def test_the_basis_agent_runs_with_k_s1s_own_stand_in(tmp_path):
    handbook = pytest.importorskip(TOOL_NAME)
    tool = handbook.stand_in()
    probe = tool(None, "basis", ALL_QUERIES)
    package_ids, column_ids = h.card_ids(probe, [0]), h.card_ids(probe, [1, 2])
    answer = on_answer(package=package_ids[:1], column=column_ids[:1])
    folder, fake, result, _ = run_basis_on(tmp_path, answer, handbook=handbook.stand_in())
    assert result.exit_code == 0, result
    assert handbook.BLOCK_HEADING in fake.calls[0]["user_prompt"]
    block = json.loads(result.path.read_text(encoding="utf-8"))
    assert block["inputs"]["handbook_cards_sha256"] == tool.digest


def test_the_made_up_tool_of_these_tests_agrees_with_k_s1s_module():
    """The made-up module that stands in for K-S1's on B-S2's branch means what K-S1's means."""
    handbook = pytest.importorskip(TOOL_NAME)
    made_up = stand_in_tool()
    assert made_up.PROMPT_FIELDS == handbook.PROMPT_FIELDS and dict(a1.KIND_OF_TYPE) == dict(handbook.TYPE_KIND)
    lists = [
        [], ["distillation"], [op["type"] for op in REVIEW_OPERATIONS.values()],
        ["mixerop", "teeop", "mixerop", "recycle", "flashtank", "tankop"],
    ]
    if hasattr(handbook, "EXTRA_TYPE_KIND"):  # amendment 123, 123.3, item (c), once K-S1 has built it
        assert dict(made_up.EXTRA_TYPE_KIND) == dict(handbook.EXTRA_TYPE_KIND)
        lists.append(["aircoolerop", "distillation", "aircoolerop", "madeupop"])
    for hysys_types in lists:
        assert made_up.reviewer_queries(hysys_types) == [tuple(q) for q in handbook.reviewer_queries(hysys_types)]
    slots = [
        ("column", "distillation", "reflux_ratio"), ("column", "other", "reflux_ratio"),
        ("heater", "heaterop", "outlet_temperature"), (None, None, "made_up_slot"), ("column", "distillation", "feed_stage"),
    ]
    assert made_up.a1_queries(slots) == [tuple(q) for q in handbook.a1_queries(slots)]
    retrieval = review_stand_in()(None, "reviewer", REVIEW_QUERIES)
    for exclude in ((), ("MU-A1",), REVIEW_IDS):
        mine, theirs = made_up.block_without(retrieval, exclude, "H"), handbook.block_without(retrieval, exclude, "H")
        assert mine[1] == theirs[1] and mine[0].splitlines()[:-1] == theirs[0].splitlines()[:-1]
        assert (mine[0] == "") == (theirs[0] == "") and (not theirs[0] or theirs[0].endswith(handbook.BLOCK_END))


def test_the_reviewer_runs_with_k_s1s_own_stand_in(tmp_path):
    handbook = pytest.importorskip(TOOL_NAME)
    operations = {"structure_operations": {"CO1": {"type": "distillation"}, "E1": {"type": "heaterop"}}}
    run = make_review_run(tmp_path, operations)
    probe = handbook.stand_in()(None, "reviewer", REVIEW_QUERIES[:2])
    answer = on_review(probe.ids[:1], [], [], [])
    run, fake, result, _ = run_review_on(tmp_path, answer, run=run, handbook=handbook.stand_in())
    assert result.exit_code == 0 and result.outcome.source == "llm", result
    assert handbook.BLOCK_HEADING in fake.calls[0]["user_prompt"]
    review = json.loads(result.path.read_text(encoding="utf-8"))
    assert review["remarks"][0]["cards"] == list(probe.ids[:1])
    assert review["inputs"]["handbook_cards_sha256"] == handbook.stand_in().digest


def test_a1_runs_with_k_s1s_own_stand_in(tmp_path):
    handbook = pytest.importorskip(TOOL_NAME)
    tool = handbook.stand_in()
    probe = tool(None, "a1", A1_QUERIES)
    named = {"HX1_T": list(probe.ids[:1])}
    result, fake, _ = run_a1_on(tmp_path, a1_on_answer(named), handbook=handbook.stand_in())
    assert result.outcome.source == "llm", result.outcome
    assert a1_input_of(tmp_path)["handbook_cards_sha256"] == tool.digest
    item = fake.calls[0]["json_schema"]["properties"]["variables"]["items"]
    assert item["properties"].get("cards", {}).get("items", {}).get("enum", []) == list(probe.ids)
    block, _ = handbook.block_without(probe, A1_ROWS_SHOWN)
    assert (block in fake.calls[0]["user_prompt"]) if block else handbook.RELATED_HEADING not in fake.calls[0]["user_prompt"]


def test_a1s_record_ids_are_the_list_that_it_sent_with_the_real_tool(tmp_path):
    """Amendment 133, 133.4, item 2 (b) (the readers' j_agents-4 on 413532e): with K-S1's real tool and
    its card file (``ctx.handbook`` None, so the harness imports the tool; exact_only under pytest, so no
    live service), the ids of A1's call record are the enum of the schema that the call sent, in their
    order. Skipped where the tool is not in the tree, as the tests of e_a1cards-5 (f) and f_code-6 are."""
    pytest.importorskip(TOOL_NAME)
    fake = ScriptedModel(a1_on_answer())
    ctx = AgentContext(log_dir=tmp_path / "run" / "agents", call=fake, cards=frozenset({"a1"}), handbook=None)
    result = a1.propose(a1_inputs(tmp_path), ctx, reader=None, handbook=ta.ROWS)
    assert result.outcome.source == "llm", result.outcome
    retrievals = _record_of(tmp_path / "run" / "agents", "A1")["retrievals"]
    assert retrievals["mode"] == "exact_only" and not retrievals.get("error_class"), retrievals
    assert retrievals["ids"] and _a1_enum(fake) == retrievals["ids"]
