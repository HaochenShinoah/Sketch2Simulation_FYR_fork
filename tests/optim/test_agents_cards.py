"""The handbook hook of the agents' harness, and the off pins of B-S2's three wired agents
(``briefs/HANDBOOK_RAG_2026-12-04.md``, sections 3 and 4; amendment 119, 119.3). A fake model
and a stand-in retrieval only: no test calls the model or the embedding service, and no test
imports the tool of ``agents.handbook`` (one puts a made-up module in its place)."""

from __future__ import annotations

import argparse
import ast
import dataclasses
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
    seen = []
    made_up = types.ModuleType(name)
    made_up.retrieve = lambda ctx, agent, queries: seen.append((agent, queries)) or "retrieved"
    monkeypatch.setitem(sys.modules, name, made_up)
    monkeypatch.setattr(agents_package, "handbook", made_up, raising=False)
    assert h.retrieve_cards(AgentContext(tmp_path), "reviewer", [("column", None, "review")]) is None
    assert seen == []
    on = AgentContext(tmp_path, cards=frozenset({"reviewer"}))
    assert h.retrieve_cards(on, "reviewer", [("column", None, "review")]) == "retrieved"
    assert seen == [("reviewer", [("column", None, "review")])]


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


@pytest.mark.parametrize("main, own, other", COMMANDS)
def test_until_its_step_is_wired_a_command_refuses_its_own_switch_before_reading_anything(
    main, own, other, tmp_path, capsys
):
    assert main([*_argv(main, tmp_path), "--cards", own]) == 2
    assert "not wired" in capsys.readouterr().err
    assert list(tmp_path.iterdir()) == []  # nothing read, nothing written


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
