"""The handbook hook of the agents' harness, the off pins of B-S2's three wired agents, and the
steps that wire them (``briefs/HANDBOOK_RAG_2026-12-04.md``, sections 3 to 5; amendment 119,
119.3). A fake model and B-S2's own stand-in retrieval with made-up cards: no test calls the
model or the embedding service. Only the last tests import K-S1's module (``agents.handbook``),
to pin B-S2's query and fragment lines against its helpers; they skip where it is not in the
tree, and one other test puts a made-up module in its place."""

from __future__ import annotations

import argparse
import ast
import dataclasses
import itertools
import json
import sys
import types
from pathlib import Path

import pytest

import sketch2sim.optim.agents as agents_package
from sketch2sim.optim.agents import _harness as h
from sketch2sim.optim.agents import a1_variables as a1
from sketch2sim.optim.agents import basis_agent as ba
from sketch2sim.optim.agents import reviewer as rv
from sketch2sim.optim.agents._harness import (
    AgentContext,
    HarnessError,
    PinMismatch,
    run_agent,
)
from tests.optim import test_agents_a1 as ta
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


@pytest.mark.parametrize(
    "tool, error",
    [
        (_raises(Boom("the service is down")), "Boom"),
        (_raises(TimeoutError()), "TimeoutError"),
        (_raises(PinMismatch("another embedding model")), "PinMismatch"),
        (_returns("retrieved"), "RetrievalShapeError"),
        (_returns(types.SimpleNamespace(cards=(), ids=(), by_query=(), block="", record={})), "RetrievalShapeError"),
        (_returns(types.SimpleNamespace(cards=(), ids=(), by_query=((), ()), block=None, record={})), "RetrievalShapeError"),
    ],
)
def test_every_exception_of_a_retrieval_gives_a_retrieval_with_no_card_that_names_its_class(tmp_path, tool, error):
    """Section 3, item 11: each wired call site catches every exception of the lazy import and of
    retrieve; the call then runs with no card block and no field cards."""
    ctx = AgentContext(tmp_path, cards=frozenset({"basis"}), handbook=tool)
    got = h.retrieve_cards(ctx, "basis", [("any", None, "property_package"), ("column", None, "feed_stage")])
    assert isinstance(got, h.FailedRetrieval)
    assert (got.cards, got.ids, got.by_query, got.block, got.seqs) == ((), (), ((), ()), "", ())
    assert got.record == {"error": error}
    assert h.card_ids(got) == () and h.cards_field(h.card_ids(got)) is None
    assert h.card_inputs(got) == {"handbook_cards_sha256": None, "handbook_embedding_model": None}


def test_a_failed_lazy_import_of_the_tool_gives_a_retrieval_with_no_card(tmp_path, monkeypatch):
    monkeypatch.delattr(agents_package, "handbook", raising=False)
    monkeypatch.setitem(sys.modules, "sketch2sim.optim.agents.handbook", None)  # the import fails
    got = h.retrieve_cards(AgentContext(tmp_path, cards=frozenset({"a1"})), "a1", [("column", "distillation", "reflux_ratio")])
    assert isinstance(got, h.FailedRetrieval) and got.record["error"] in ("ModuleNotFoundError", "ImportError")
    assert got.by_query == ((),) and got.block == ""


def test_an_interrupt_is_no_failure_of_a_retrieval(tmp_path):
    ctx = AgentContext(tmp_path, cards=frozenset({"basis"}), handbook=_raises(KeyboardInterrupt()))
    with pytest.raises(KeyboardInterrupt):
        h.retrieve_cards(ctx, "basis", [("any", None, "property_package")])


WIRED_MODULES = ("_harness.py", "basis_agent.py", "reviewer.py", "a1_variables.py", "a1_slots.py", "live_check.py")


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


def test_no_wired_module_imports_the_tool_at_module_level():
    folder = Path(h.__file__).parent
    for name in WIRED_MODULES:
        tree = ast.parse((folder / name).read_text(encoding="utf-8"))
        for node in _module_level(tree.body):
            if isinstance(node, ast.Import):
                assert not any(a.name.split(".")[-1] == "handbook" for a in node.names), (name, node.lineno)
            elif isinstance(node, ast.ImportFrom):
                assert (node.module or "").split(".")[-1] != "handbook", (name, node.lineno)
                assert not any(a.name == "handbook" for a in node.names), (name, node.lineno)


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
    "A1": "3d335fda880c7297333b41e6d60baa83a2cea995e7b9f9a2cd757d7b09c0a3af",
}
"""The ``inputs_sha256`` of one off call of each wired agent of B-S2 with its own tests' made-up
inputs and every upstream agent off, at today's build: taken on Fri 4 Dec at about 18:15 UTC on
B-S2's head 931fb2d7, whose agents and test builders are those of builds 69fe5de and a3db70d4,
by a script that called the same builders and ran no pytest (the same figures in two folders).
With the switch left out, each agent's prompts and schema must stay byte for byte these."""


def _record_of(agents_dir: Path, agent: str) -> dict:
    found = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(agents_dir.glob("*.json"))]
    (rec,) = [r for r in found if r.get("format") == h.RECORD_FORMAT and r.get("agent") == agent]
    return rec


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


def test_a_failed_retrieval_runs_the_basis_call_with_no_card_and_its_record_names_the_error(tmp_path):
    folder, fake, result, _ = run_basis_on(tmp_path, tb.GOOD, handbook=_raises(Boom("the service is down")))
    assert result.exit_code == 0, result
    _, off, _ = tb.run(tmp_path / "off", tb.GOOD)
    assert fake.calls[0]["user_prompt"] == off.calls[0]["user_prompt"]  # no card block
    assert fake.calls[0]["json_schema"] == off.calls[0]["json_schema"]  # no field cards
    assert fake.calls[0]["system_prompt"] == ba.system_prompt(cards=True)  # the agent is on
    rec = _record_of(folder / "agents", "basis")
    assert rec["cards"] == ["basis"] and rec["retrievals"] == {"error": "Boom"}
    block = json.loads(result.path.read_text(encoding="utf-8"))
    assert {k: block["inputs"][k] for k in h.CARD_INPUT_KEYS} == dict.fromkeys(h.CARD_INPUT_KEYS)
    assert all("cards" not in c for c in block["choices"])


def test_the_basis_command_takes_its_switch_and_runs_with_cards_on(tmp_path, capsys):
    folder = tb.make_folder(tmp_path)
    a, r = tb.write_sheet(tmp_path)
    tool = CardStandIn()
    argv = ["--run-folder", str(folder), "--answers", str(a), "--reactions", str(r), "--cards", "basis"]
    code = ba.main(argv, seam=tb.standin_seam()[0], call=ScriptedModel(on_answer()), handbook=tool)
    assert code == 0, capsys.readouterr()
    assert [agent for agent, _ in tool.calls] == ["basis"]
    assert _record_of(folder / "agents", "basis")["cards"] == ["basis"]


# -- step 3: the reviewer's cards (the page, section 5, step 3, as corrected at amendment 121) ------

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
REVIEW_KINDS = ["column", "heater", "pump", "type:madeupop"]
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


def test_step_3_asks_once_with_one_query_per_unit_kind_of_the_d0_record(tmp_path):
    run, fake, result, tool = run_review_on(tmp_path, on_review())
    assert result.exit_code == 0 and result.outcome.source == "llm"
    assert tool.calls == [("reviewer", REVIEW_QUERIES)]
    assert rv.card_queries([op["type"] for op in REVIEW_OPERATIONS.values()]) == (REVIEW_QUERIES, REVIEW_KINDS)
    inputs = json.loads(result.path.read_text(encoding="utf-8"))["inputs"]
    assert list(inputs) == [
        *TODAY_REVIEW_INPUTS, "d0_run_id", "d0_record_sha256", "handbook_unit_kinds", "handbook_cards_sha256",
        "handbook_embedding_model",
    ]
    assert inputs["d0_run_id"] == D0_ID and inputs["d0_record_sha256"] == tr._sha(run / "d0" / D0_ID / "d0_record.json")
    assert inputs["handbook_unit_kinds"] == REVIEW_KINDS
    assert (inputs["handbook_cards_sha256"], inputs["handbook_embedding_model"]) == (MADE_UP_DIGEST, None)
    rec = _record_of(run / "agents", "reviewer")
    keys = list(rec)
    assert keys[keys.index("book") + 1 : keys.index("book") + 3] == ["cards", "retrievals"]
    assert rec["cards"] == ["reviewer"] and rec["retrievals"] == tool.returned[0].record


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
    assert (inputs["d0_run_id"] is not None) == read and inputs["handbook_unit_kinds"] == []


def test_a_missing_d0_record_gives_a_call_with_no_card(tmp_path):
    run = tr.make_run(tmp_path)  # acceptance.json names a D0 record that is not in the folder
    run, fake, result, tool = run_review_on(tmp_path, tr.GOOD, run=run)
    assert result.exit_code == 0 and tool.calls == [("reviewer", [])]
    inputs = json.loads(result.path.read_text(encoding="utf-8"))["inputs"]
    assert (inputs["d0_run_id"], inputs["d0_record_sha256"], inputs["handbook_unit_kinds"]) == (None, None, [])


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
    assert prompt.replace("\n\n" + retrieval.block, "", 1) == off.calls[0]["user_prompt"]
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


def test_the_reviewers_schema_gets_cards_on_each_remark_only_where_a_card_is_shown(tmp_path):
    before = json.dumps(rv.SCHEMA, sort_keys=True)
    run, fake, result, tool = run_review_on(tmp_path, on_review())
    schema = fake.calls[0]["json_schema"]
    assert h.strict_schema_problems(schema) == []
    item = schema["properties"]["remarks"]["items"]
    assert item["required"] == ["about", "kind", "text", "cards"]
    assert item["properties"]["cards"] == {"type": "array", "items": {"type": "string", "enum": list(REVIEW_IDS)}}
    assert json.dumps(rv.SCHEMA, sort_keys=True) == before  # the constant stays for an off call
    assert rv.answer_schema() is rv.SCHEMA and rv.answer_schema(rv.ReviewCards(tool.returned[0], ())) is rv.SCHEMA


def test_the_remarks_keep_the_cards_they_name_and_no_answer_is_refused_for_cards(tmp_path):
    answer = on_review(["MU-R1"], [], ["MU-H1", "MU-A1", "MU-H1"], [])
    run, fake, result, tool = run_review_on(tmp_path, answer)
    assert result.exit_code == 0 and result.outcome.tries == 1
    review = json.loads(result.path.read_text(encoding="utf-8"))
    assert [r["cards"] for r in review["remarks"]] == [["MU-R1"], [], ["MU-H1", "MU-A1"], []]
    assert review["counts"] == {"notes": 3, "concerns": 1}
    rec = _record_of(run / "agents", "reviewer")
    assert rec["value"] == review["remarks"]


def test_the_numbers_of_the_cards_shown_count_as_numbers_of_the_inputs(tmp_path):
    run = make_review_run(tmp_path)
    inputs = rv.load_review_inputs(run)
    tool = review_stand_in()
    retrieval = tool(None, "reviewer", REVIEW_QUERIES)
    cards = rv.ReviewCards(retrieval, h.card_ids(retrieval))
    text = "M6 fails; a ratio of 1.45 and a limit of 327.5 bear on it, about thrice a count."
    answer = {"remarks": [{"about": "M6", "kind": "concern", "text": text, "cards": ["MU-R1", "MU-H1"]}]}
    remarks, problems = rv.check_answer(answer, inputs, cards)
    assert problems == [] and remarks[0]["cards"] == ["MU-R1", "MU-H1"]
    _, off = rv.check_answer(answer, inputs)
    assert any("1.45" in p for p in off) and any("327.5" in p for p in off) and any("thrice" in p for p in off)
    stray = {"remarks": [{"about": "M6", "kind": "concern", "text": "A ratio of 9.75.", "cards": []}]}
    assert any("9.75" in p for p in rv.check_answer(stray, inputs, cards)[1])
    no_card = rv.ReviewCards(tool(None, "reviewer", []), ())
    assert any("1.45" in p for p in rv.check_answer(answer, inputs, no_card)[1])
    assert "cards" not in rv.check_answer(tr.GOOD, inputs, no_card)[0][0]


def test_the_reviewer_is_off_while_the_switch_names_only_other_agents(tmp_path):
    run, fake, result, tool = run_review_on(tmp_path, tr.GOOD, cards=frozenset({"basis", "a1"}))
    assert result.exit_code == 0 and tool.calls == []
    rec = _record_of(run / "agents", "reviewer")
    assert rec["inputs_sha256"] == OFF_PINS["reviewer"] and "cards" not in rec and "retrievals" not in rec
    assert list(json.loads(result.path.read_text(encoding="utf-8"))["inputs"]) == TODAY_REVIEW_INPUTS
    assert fake.calls[0]["json_schema"] == rv.SCHEMA


def test_a_failed_retrieval_runs_the_review_with_no_card_and_its_record_names_the_error(tmp_path):
    run, fake, result, _ = run_review_on(tmp_path, tr.GOOD, handbook=_raises(Boom("the service is down")))
    assert result.exit_code == 0 and result.outcome.source == "llm"
    _, off, _ = tr.review(tmp_path / "off", tr.GOOD)
    assert fake.calls[0]["user_prompt"] == off.calls[0]["user_prompt"]
    assert fake.calls[0]["json_schema"] == rv.SCHEMA
    rec = _record_of(run / "agents", "reviewer")
    assert rec["cards"] == ["reviewer"] and rec["retrievals"] == {"error": "Boom"}
    inputs = json.loads(result.path.read_text(encoding="utf-8"))["inputs"]
    assert inputs["handbook_unit_kinds"] == REVIEW_KINDS
    assert {k: inputs[k] for k in h.CARD_INPUT_KEYS} == dict.fromkeys(h.CARD_INPUT_KEYS)


def test_the_reviewer_command_takes_its_switch_and_runs_with_cards_on(tmp_path, capsys):
    run = make_review_run(tmp_path)
    tool = review_stand_in()
    code = rv.main(["--run-folder", str(run), "--cards", "reviewer"], call=ScriptedModel(on_review()), handbook=tool)
    assert code == 0, capsys.readouterr()
    assert [agent for agent, _ in tool.calls] == ["reviewer"]
    assert _record_of(run / "agents", "reviewer")["cards"] == ["reviewer"]


# -- B-S2's lines against K-S1's helpers, wherever K-S1's module is in the tree (a build) ------------


def test_b_s2s_query_and_fragment_lines_agree_with_k_s1s_helpers():
    handbook = pytest.importorskip("sketch2sim.optim.agents.handbook")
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


def test_the_basis_agent_runs_with_k_s1s_own_stand_in(tmp_path):
    handbook = pytest.importorskip("sketch2sim.optim.agents.handbook")
    tool = handbook.stand_in()
    probe = tool(None, "basis", ALL_QUERIES)
    package_ids, column_ids = h.card_ids(probe, [0]), h.card_ids(probe, [1, 2])
    answer = on_answer(package=package_ids[:1], column=column_ids[:1])
    folder, fake, result, _ = run_basis_on(tmp_path, answer, handbook=handbook.stand_in())
    assert result.exit_code == 0, result
    assert handbook.BLOCK_HEADING in fake.calls[0]["user_prompt"]
    block = json.loads(result.path.read_text(encoding="utf-8"))
    assert block["inputs"]["handbook_cards_sha256"] == tool.digest


def test_b_s2s_reviewer_queries_agree_with_k_s1s():
    handbook = pytest.importorskip("sketch2sim.optim.agents.handbook")
    every = [op["type"] for op in REVIEW_OPERATIONS.values()]
    for hysys_types in ([], ["distillation"], every, ["mixerop", "teeop", "mixerop", "recycle", "flashtank", "tankop"]):
        mine, kinds = rv.card_queries(hysys_types)
        assert mine == [tuple(q) for q in handbook.reviewer_queries(hysys_types)]
        assert len(kinds) == len(mine)
    assert dict(a1.KIND_OF_TYPE) == dict(handbook.TYPE_KIND)


def test_the_reviewer_runs_with_k_s1s_own_stand_in(tmp_path):
    handbook = pytest.importorskip("sketch2sim.optim.agents.handbook")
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
