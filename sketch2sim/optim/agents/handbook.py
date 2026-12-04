"""The handbook retrieval tool (stream K-S1; ``briefs/HANDBOOK_RAG_2026-12-04.md``, section 3).

One shared, logged tool inside the agent harness. A wired agent (``basis``, ``a1``,
``reviewer``, ``builder``) asks it for the handbook cards that fit its decisions and gets
one :class:`Retrieval`: the cards shown, their ids, the ids per query, the finished card
block for its user prompt, the mode, the ``seq`` numbers of the log lines and the record
that goes to ``run_agent`` as ``retrievals``. A2, A3, A4 and the reader get no cards.

THE CONTRACT (the page, section 3, item 11; these names are never renamed, names may be
added):

- ``AgentContext`` (B-S2's ``_harness.py``) carries ``cards``, a frozenset of the names of
  the agents that are on (empty by default), and ``handbook``, a callable or None.
- The callable is ``retrieve(ctx, agent, queries)``: ``agent`` is one of :data:`AGENTS`;
  ``queries`` is a list of tuples of three strings or None, in the order (``unit_kind``,
  ``hysys_type``, ``decision``) (:class:`CardQuery` is a named tuple of that shape). It
  returns one :class:`Retrieval`.
- No wired module imports this module at module level. Where ``ctx.cards`` names the agent
  and ``ctx.handbook`` is None, the agent imports it inside its function and calls
  :func:`retrieve`. Tests pass a stand-in callable (:func:`stand_in` gives one that
  returns fixed made-up cards without any service and without any file).

THE QUERY is built by code from closed fields only: the unit kind, the HYSYS type and the
name of the decision (the helpers :func:`basis_queries`, :func:`a1_queries`,
:func:`reviewer_queries` and :func:`builder_queries` build them). No label, no component
name and no free text of a drawing or of a sheet goes into a query: a field that is not
an identifier (:data:`FIELD_SHAPE`) is refused, and that query returns no card. Each wired
agent has one table (:data:`TABLES`) that maps its decision names to a topic of
:data:`TOPICS` and, where the decision fixes it, a unit kind of :data:`UNIT_KINDS`; the
unit kind is otherwise the query's own, or the kind of its HYSYS type
(:data:`TYPE_KIND`), or ``any``. The reviewer's one decision, ``review``, maps to every
topic of the unit kind.

THE TWO STAGES. Stage 1, in code: the cards whose ``unit_kind`` (or ``any``) and
``topic`` match the resolved query exactly; no service. Stage 2: the nearest other cards
by cosine similarity of embeddings, up to :data:`K_NEAREST`, ties by ``card_id``
(step 2 of K-S1's row builds it, with its guard, its one batched call and its deadline,
its caches and its log).

WHAT THE MODEL SEES of a card: ``card_id``, ``unit_kind``, ``topic``, ``text`` and the
numbers (``quantity``, ``unit``, ``low``, ``high``, ``typical``). The book and the locator
stay in the card file and in the log; no book citation enters a prompt. The block's
heading names the cards as DEFAULT handbook rules (``RULES.md`` rule 5).

STATE OF THIS FILE: the first push (the contract). :func:`retrieve` shows no card yet and
writes no file; its body lands with the loader, the two stages, the guard, the caches and
the log (K-S1's row, task 2). The stand-in, the closed lists, the tables and the settings
are as they will stay.
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import Any, NamedTuple

# -- names fixed by the page ---------------------------------------------------------------

AGENTS = ("basis", "a1", "reviewer", "builder")
"""The wired agents, in the profile's order (the page, section 8, item 4). A2, A3, A4 and
the reader have no query and no switch value."""

CARDS_CSV = Path(__file__).with_name("handbook_cards.csv")
"""The card file (K-S2's; the page, section 2, item 1)."""
SOURCES_CSV = Path(__file__).with_name("handbook_sources.csv")
"""The fixed list of tables and lists a card may come from (K-S2's; section 2, item 3)."""
LEFT_OUT_CSV = Path(__file__).with_name("handbook_left_out.csv")
"""The rules of a listed table that are not carded, with their reasons (K-S2's)."""

CARD_COLUMNS = (
    "card_id",
    "unit_kind",
    "topic",
    "text",
    "quantity",
    "unit",
    "low",
    "high",
    "typical",
    "source",
    "locator",
    "marker",
)
"""The columns of the card file, in this order (section 2, item 1)."""
SOURCE_COLUMNS = ("source", "locator_prefix", "rules_in_the_book", "cards", "left_out", "note")
"""The columns of the fixed list (section 2, item 3)."""
LEFT_OUT_COLUMNS = ("source", "locator", "reason")
"""The columns of the file of rules left out (section 2, item 3)."""
MARKER = "DEFAULT"
"""Every card is marked DEFAULT (``RULES.md`` rule 5)."""

PROMPT_FIELDS = ("card_id", "unit_kind", "topic", "text", "quantity", "unit", "low", "high", "typical")
"""What the model sees of a card (section 3, item 9): never ``source``, ``locator`` or
``marker``."""

LOG_FILE = "handbook_log.jsonl"
"""In the run folder's ``agents/``: one line per retrieval, numbered by ``seq``
(section 3, item 7)."""
VECTORS_FILE = "handbook_vectors.json"
"""In the run folder's ``agents/``: the card vectors of the run (section 3, item 6): one
JSON object with the card file's SHA-256, the embedding model's name and the vectors by
``card_id``; no card text in it, and no key named ``format``, ``call_id`` or ``source``."""
PIN_KEY = "embedding"
"""The one top-level key of ``model_pin.json`` that holds the embedding model
(``model``, ``fixed_at_utc``); never written under ``agents`` (section 3, item 8)."""

EMBEDDING = "embedding"
EXACT_ONLY = "exact_only"
MODES = (EMBEDDING, EXACT_ONLY)
"""``mode`` of a retrieval: ``embedding`` when stage 2 ran, ``exact_only`` when it did not
(no service, the guard refused, a failure, a pin mismatch). After any failure every
retrieval of that agent call is ``exact_only``."""

STAGE_EXACT = "exact"
STAGE_NEAREST = "nearest"
STAGES = (STAGE_EXACT, STAGE_NEAREST)
"""``stage`` of a card returned: ``exact`` (stage 1, the field match) or ``nearest``
(stage 2, the embedding)."""

ANY = "any"
REVIEW = "review"
"""The reviewer's one decision: every topic of the unit kind (section 5, step 3)."""

# -- the closed lists (section 3, item 4) --------------------------------------------------

TYPE_KIND: Mapping[str, str] = MappingProxyType(
    {
        "heaterop": "heater",
        "coolerop": "cooler",
        "pumpop": "pump",
        "compressor": "compressor",
        "valveop": "valve",
        "flashtank": "vessel",
        "tankop": "vessel",
        "mixerop": "mixer",
        "teeop": "tee",
        "pfreactorop": "pfr",
        "distillation": "column",
        "recycle": "recycle",
    }
)
"""The unit kind of each HYSYS type name: a copy of A1's ``KIND_OF_TYPE``
(``agents/a1_variables.py``), which this module does not import (a test and the
self-check pin the copy). Another type name has no kind here: its query takes the
query's own unit kind, or ``any``."""

UNIT_KINDS: tuple[str, ...] = (*dict.fromkeys(TYPE_KIND.values()), "air_cooler", ANY)
"""The closed list of ``unit_kind`` (section 3, item 4): the values of A1's
``KIND_OF_TYPE`` (heater, cooler, pump, compressor, valve, vessel, mixer, tee, pfr,
column, recycle), plus ``air_cooler`` (rows HX-09 and UT-07 use it), plus ``any`` (a card
of every kind). K-S2's checker refuses any other value."""

TOPICS: Mapping[str, str] = MappingProxyType(
    {
        # the five that the 27 rows of handbook_heuristics.csv use (their column `slot`)
        "outlet_temperature": "the outlet temperature of a unit (a heater, a cooler, an"
        " exchanger), and the utility or the approach that bounds it",
        "outlet_pressure": "the outlet pressure of a unit (a pump, a compressor, a valve),"
        " and the drop or the ratio that sets it",
        "top_pressure": "a column's operating pressure (its top and its bottom pressure),"
        " and the condensing temperature that sets it",
        "reflux_ratio": "a column's reflux ratio: its start value or its specification",
        "stage_count": "a column's number of stages or trays, and what turns a count of"
        " theoretical stages into trays (efficiency, margin)",
        # the basis decisions besides stage_count
        "property_package": "the thermodynamic model (the property package) of the case",
        "feed_stage": "the stage on which a column's feed enters",
        # what the builder's template slots and A1's other slots need
        "pressure_drop": "the pressure drop of a unit (an exchanger, a valve, a vessel, a"
        " column's condenser or reboiler)",
        "efficiency": "the efficiency of a pump or a compressor",
        "duty": "the heat duty of an exchanger",
        "split_fraction": "the split of a tee",
        "condenser_type": "a column's condenser: total or partial",
        "distillate_rate": "a column's distillate rate",
        "purity": "a product's purity specification (the fraction of a component)",
        "recovery": "a column's recovery specification",
        "bed_volume": "the volume of a reactor bed",
        "feed": "a feed stream's temperature, pressure, flow or composition (the user's"
        " sheet gives them; a rule only fills a gap)",
        # rules that serve no decision of a wired agent (the reviewer still sees them)
        "sizing": "a rule that sizes or shapes equipment (dimensions, holdup, velocity,"
        " spacing, margins); no wired agent decides it",
        "structure": "a rule on the flowsheet's structure (which units, their order,"
        " recycle and purge, the sequence of separations); no wired agent decides it:"
        " the drawing fixes the structure",
        "general": "a general rule of design that serves no decision above and is no"
        " rule of sizing or of structure (for example the choice of an equipment type)",
    }
)
"""The closed list of ``topic`` (section 3, item 4), each with its meaning: the decision
that a card serves. K-S2's checker refuses any other value; a new topic is a request to
K-S1 in K-S2's note."""

FIELD_SHAPE = re.compile(r"^[A-Za-z][A-Za-z0-9_]{0,63}$")
"""A query field: an identifier of at most 64 characters, or None. A label, a component
name with a space or a sign, or any free text fails it, and the query returns no card."""


@dataclass(frozen=True)
class Decision:
    """Where one decision of an agent looks in the cards: its ``topic`` (None: every topic,
    the reviewer's ``review``) and the ``unit_kind`` that the decision fixes (None: the
    query's own unit kind, else the kind of its HYSYS type, else ``any``)."""

    topic: str | None
    unit_kind: str | None = None


def _table(entries: Mapping[str, Decision]) -> Mapping[str, Decision]:
    return MappingProxyType(dict(entries))


TABLES: Mapping[str, Mapping[str, Decision]] = MappingProxyType(
    {
        # step 1: the parts that are asked (asks.package, asks.stages, asks.feed_stage)
        "basis": _table(
            {
                "property_package": Decision("property_package", ANY),
                "stage_count": Decision("stage_count", "column"),
                "feed_stage": Decision("feed_stage", "column"),
            }
        ),
        # step 2: A1's slot names (a1_slots.py on the presented path; the last five only
        # on the skeleton path, a bench path; an unknown spec, `spec_goal`, has no row)
        "a1": _table(
            {
                "outlet_temperature": Decision("outlet_temperature"),
                "outlet_pressure": Decision("outlet_pressure"),
                "split_fraction": Decision("split_fraction", "tee"),
                "top_pressure": Decision("top_pressure", "column"),
                "recovery": Decision("recovery", "column"),
                "reflux_ratio": Decision("reflux_ratio", "column"),
                "stage_count": Decision("stage_count", "column"),
                "bed_volume": Decision("bed_volume", "pfr"),
                "temperature": Decision("outlet_temperature"),
                "pressure": Decision("outlet_pressure"),
                "flow": Decision("feed"),
                "feed_ratio": Decision("feed"),
                "product_fraction": Decision("purity", "column"),
            }
        ),
        # step 3: one decision; every topic of the unit kind
        "reviewer": _table({REVIEW: Decision(None)}),
        # step 4: the builder's template slot names (spec_loop/templates.py, TEMPLATES)
        "builder": _table(
            {
                # a feed stream (TEMPLATES["feed"])
                "temperature": Decision("feed", ANY),
                "pressure": Decision("feed", ANY),
                "molar_flow": Decision("feed", ANY),
                "composition": Decision("feed", ANY),
                # heaterop, coolerop, pumpop, compressor, valveop, flashtank
                "pressure_drop": Decision("pressure_drop"),
                "outlet_temperature": Decision("outlet_temperature"),
                "duty": Decision("duty"),
                "efficiency": Decision("efficiency"),
                "outlet_pressure": Decision("outlet_pressure"),
                # teeop
                "splits": Decision("split_fraction", "tee"),
                # distillation
                "top_pressure": Decision("top_pressure", "column"),
                "bottom_pressure": Decision("top_pressure", "column"),
                "condenser_type": Decision("condenser_type", "column"),
                "condenser_pressure_drop": Decision("pressure_drop", "column"),
                "reboiler_pressure_drop": Decision("pressure_drop", "column"),
                "start_reflux_ratio": Decision("reflux_ratio", "column"),
                "start_distillate_rate": Decision("distillate_rate", "column"),
                "final_purity": Decision("purity", "column"),
                "final_recovery": Decision("recovery", "column"),
                "final_reflux_ratio": Decision("reflux_ratio", "column"),
                "condenser_temperature": Decision("top_pressure", "column"),
            }
        ),
    }
)
"""One table per wired agent (section 3, item 4): its decision names to (``unit_kind``,
``topic``). A decision that is not in its agent's table returns no card, and its log line
names it. ``bottom_pressure`` and ``condenser_temperature`` look under ``top_pressure``:
the column's pressures and its condensing temperature follow one rule (the coolant)."""

# -- the settings (section 3, item 10; their reasons are in progress/K-S1.md) --------------

K_NEAREST = 3
"""Stage 2: at most this many nearest other cards per query (the page's ``k``)."""
MAX_CARDS_PER_DECISION = 300
"""A safety net (``RULES.md`` rule 24): the most cards returned for one query. Set at
three times a case-free bound: the reviewer's ``review`` returns every card of a unit
kind and of ``any``. The self-check prints the bound for the card file of the commit."""
MAX_CARDS_PER_CALL = 900
"""A safety net (``RULES.md`` rule 24): the most cards of one agent call's block. Set at
three times a case-free bound: every card of the file in one reviewer call (a few hundred
rules in the two books' tables and lists). Stage-2 cards are cut first."""
MAX_SENTENCE_CHARS = 300
"""The longest ``text`` of a card, in characters (about fifty words): one sentence in our
own words with its condition and its numbers; no paragraph of a book fits in it."""
EMBED_DEADLINE_S = 30.0
"""The one deadline of an agent call's embedding call, in seconds, until B-S2's and
C-R's live calls have measured one; then at least three times the longest measured call
(``RULES.md`` rule 24), stated in progress/K-S1.md."""
MAX_CARDS_IN_FILE = 2000
"""A safety net: a card file with more cards is refused (the two books' tables and lists
hold a few hundred rules)."""

BLOCK_HEADING = (
    "Handbook cards (DEFAULT handbook rules: general rules of design in plain words,"
    " each named by its card_id; a card is no value of this case):"
)
"""The first line of every card block (section 3, item 9; ``RULES.md`` rule 5)."""
RELATED_HEADING = (
    "Related handbook cards, for context only (DEFAULT handbook rules: general rules of"
    " design in plain words, each named by its card_id; a card is no value of this case):"
)
"""The first line of A1's block of related cards: the tool's cards that are not among the
handbook rows already shown (section 5, step 2)."""


# -- the query, the card and the retrieval ---------------------------------------------------


class CardQuery(NamedTuple):
    """One query (section 3, item 11): ``unit_kind``, ``hysys_type`` and ``decision``, each a
    string or None, built by code from closed fields only."""

    unit_kind: str | None
    hysys_type: str | None
    decision: str | None


class Resolved(NamedTuple):
    """A query resolved by its agent's table: the unit kind and the topic it looks under
    (``topic`` None: every topic), or the ``problem`` that keeps it from any card."""

    unit_kind: str | None
    topic: str | None
    problem: str | None


@dataclass(frozen=True)
class Card:
    """One card of the card file (or a stand-in card of a test)."""

    card_id: str
    unit_kind: str
    topic: str
    text: str
    quantity: str
    unit: str
    low: float | None
    high: float | None
    typical: float | None
    source: str
    locator: str
    marker: str = MARKER

    def as_prompt(self) -> dict[str, Any]:
        """The card as the model sees it (:data:`PROMPT_FIELDS`): no book, no locator."""
        return {name: getattr(self, name) for name in PROMPT_FIELDS}


@dataclass(frozen=True)
class Retrieval:
    """What one call of ``retrieve`` returns: everything a wired agent uses.

    - ``cards``: one mapping per card shown, in the block's order: what the model may see
      (:data:`PROMPT_FIELDS`), plus ``query`` (the index of the first query that returned
      it), ``stage`` (:data:`STAGES`) and ``score`` (the cosine similarity, or None);
    - ``ids``: the ids shown, in the block's order, each once;
    - ``by_query``: for each query, in the order given, the ids returned for it and shown;
    - ``block``: the finished card block for a user prompt; empty when no card is shown;
    - ``mode``: ``embedding`` or ``exact_only`` (:data:`MODES`);
    - ``seqs``: the ``seq`` numbers of this call's lines of ``handbook_log.jsonl``, one per
      query;
    - ``record``: the mapping that goes to ``run_agent`` as ``retrievals`` (a plain,
      JSON-safe dict): ``seqs``, ``ids``, ``mode``, ``card_file_sha256`` and
      ``embedding_model`` (None when no embedding was used)."""

    cards: tuple[Mapping[str, Any], ...]
    ids: tuple[str, ...]
    by_query: tuple[tuple[str, ...], ...]
    block: str
    mode: str
    seqs: tuple[int, ...]
    record: dict[str, Any]


# -- resolving a query and stage 1 -----------------------------------------------------------


def unit_kind_of_type(hysys_type: str | None) -> str | None:
    """The unit kind of a HYSYS type name (:data:`TYPE_KIND`), or None."""
    return TYPE_KIND.get(hysys_type) if isinstance(hysys_type, str) else None


def query_problem(query: Any) -> str | None:
    """Why ``query`` is not a query of three closed fields, or None."""
    if not isinstance(query, (tuple, list)) or len(query) != 3:
        return "a query is a tuple of three fields (unit_kind, hysys_type, decision)"
    for name, value in zip(CardQuery._fields, query):
        if value is None:
            continue
        if not isinstance(value, str) or not FIELD_SHAPE.match(value):
            return f"the field {name} is not an identifier (a closed field)"
    if query[2] is None:
        return "the query names no decision"
    return None


def resolve(agent: str, query: Sequence[str | None]) -> Resolved:
    """The unit kind and the topic that ``query`` looks under, by ``agent``'s table."""
    problem = query_problem(query)
    if problem is not None:
        return Resolved(None, None, problem)
    table = TABLES.get(agent)
    if table is None:
        return Resolved(None, None, f"{agent!r} is no wired agent (one of {list(AGENTS)})")
    unit_kind, hysys_type, decision = query
    entry = table.get(decision)
    if entry is None:
        return Resolved(None, None, f"the decision {decision!r} is not in the table of {agent}")
    kind = entry.unit_kind
    if kind is None and unit_kind in UNIT_KINDS:
        kind = unit_kind
    if kind is None:
        kind = unit_kind_of_type(hysys_type) or ANY
    return Resolved(kind, entry.topic, None)


def exact_matches(cards: Iterable[Card], unit_kind: str, topic: str | None) -> list[Card]:
    """Stage 1: the cards whose ``unit_kind`` is ``unit_kind`` or ``any`` (a query of kind
    ``any`` matches the ``any`` cards only) and whose ``topic`` is ``topic`` (every topic
    when ``topic`` is None), in the order of the card file."""
    kinds = {ANY} if unit_kind == ANY else {unit_kind, ANY}
    return [c for c in cards if c.unit_kind in kinds and (topic is None or c.topic == topic)]


# -- the block, the schema fragment and the inputs -------------------------------------------


def render_block(cards: Sequence[Mapping[str, Any]], heading: str = BLOCK_HEADING) -> str:
    """The card block of a user prompt: the heading and one JSON object per card with only
    what the model may see (:data:`PROMPT_FIELDS`); empty when ``cards`` is empty."""
    if not cards:
        return ""
    lines = [heading]
    lines += [
        json.dumps({name: card.get(name) for name in PROMPT_FIELDS}, ensure_ascii=False)
        for card in cards
    ]
    return "\n".join(lines)


def block_without(
    retrieval: Retrieval, exclude: Iterable[str], heading: str = RELATED_HEADING
) -> tuple[str, tuple[str, ...]]:
    """A1's block of related cards (section 5, step 2): the cards of ``retrieval`` whose ids
    are not in ``exclude`` (the handbook rows already shown), in the block's order, under
    ``heading``; and their ids. ("", ()) when none is left."""
    skip = set(exclude)
    kept = [card for card in retrieval.cards if card["card_id"] not in skip]
    return render_block(kept, heading), tuple(card["card_id"] for card in kept)


def ids_for(retrieval: Retrieval, indexes: Iterable[int]) -> tuple[str, ...]:
    """The ids shown for the queries ``indexes``, in query order, each once (the basis
    agent's one ``column.cards`` covers ``stage_count`` and ``feed_stage`` together)."""
    out: dict[str, None] = {}
    for index in indexes:
        for card_id in retrieval.by_query[index]:
            out.setdefault(card_id, None)
    return tuple(out)


def cards_schema(ids: Sequence[str]) -> dict[str, Any] | None:
    """The strict schema fragment of a field ``cards``: an array whose items are an enum of
    ``ids``. None when ``ids`` is empty: the field is then left out (an enum is never
    empty), and the off schema is today's."""
    if not ids:
        return None
    return {"type": "array", "items": {"type": "string", "enum": list(dict.fromkeys(ids))}}


def inputs_of(retrieval: Retrieval) -> dict[str, Any]:
    """The two keys that go into the ``inputs`` of a wired agent's output when the agent
    is on (section 3, item 8): the card file's SHA-256 and the embedding model (None when
    no embedding was used)."""
    return {
        "handbook_cards_sha256": retrieval.record.get("card_file_sha256"),
        "handbook_embedding_model": retrieval.record.get("embedding_model"),
    }


# -- what each wired agent asks (section 5) --------------------------------------------------


def basis_queries(
    *, package: bool, stages: bool, feed_stage: bool, column_type: str | None
) -> list[CardQuery]:
    """Step 1: only the parts that are asked: (any, None, ``property_package``); (column,
    its HYSYS type, ``stage_count``); (column, its HYSYS type, ``feed_stage``)."""
    out = []
    if package:
        out.append(CardQuery(ANY, None, "property_package"))
    if stages:
        out.append(CardQuery("column", column_type, "stage_count"))
    if feed_stage:
        out.append(CardQuery("column", column_type, "feed_stage"))
    return out


def a1_queries(slots: Iterable[tuple[str | None, str | None, str]]) -> list[CardQuery]:
    """Step 2: one query per pair of unit kind and slot that A1 already forms, with the
    HYSYS type. ``slots``: (unit kind, HYSYS type, slot name) per slot; the first HYSYS
    type of a pair is kept."""
    out: dict[tuple[str | None, str], CardQuery] = {}
    for unit_kind, hysys_type, slot in slots:
        out.setdefault((unit_kind, slot), CardQuery(unit_kind, hysys_type, slot))
    return list(out.values())


def reviewer_queries(hysys_types: Iterable[str]) -> list[CardQuery]:
    """Step 3: one query per unit kind of the case (the kind of each HYSYS type of the unit
    view), with the decision ``review``; the first HYSYS type of a kind is kept. A type of
    no known kind is its own query, which matches the ``any`` cards."""
    out: dict[str, CardQuery] = {}
    for hysys_type in hysys_types:
        kind = unit_kind_of_type(hysys_type)
        key = kind if kind is not None else f"type:{hysys_type}"
        out.setdefault(key, CardQuery(kind, hysys_type, REVIEW))
    return list(out.values())


def builder_queries(slots: Iterable[tuple[str, str]]) -> list[CardQuery]:
    """Step 4: one query per slot instance that the filler fills: (HYSYS type, slot name),
    the type ``feed`` for a feed stream's slots, as ``SlotInstance`` holds them."""
    return [CardQuery(None, hysys_type, slot) for hysys_type, slot in slots]


# -- assembling a retrieval ------------------------------------------------------------------


@dataclass(frozen=True)
class Returned:
    """The cards returned for one query, before the call's cap: each with its stage and
    its score."""

    resolved: Resolved
    cards: tuple[tuple[Card, str, float | None], ...]


def assemble(
    returned: Sequence[Returned],
    *,
    mode: str,
    seqs: Sequence[int],
    card_file_sha256: str | None,
    embedding_model: str | None,
) -> tuple[Retrieval, list[list[str]]]:
    """One :class:`Retrieval` from the cards returned per query, and per query the ids cut
    by :data:`MAX_CARDS_PER_CALL` (a safety net: stage-2 cards first, lowest score first;
    then exact cards from the end of the block)."""
    order: list[tuple[int, Card, str, float | None]] = []
    seen: set[str] = set()
    for index, item in enumerate(returned):
        for card, stage, score in item.cards:
            if card.card_id not in seen:
                seen.add(card.card_id)
                order.append((index, card, stage, score))
    cut: set[str] = set()
    excess = len(order) - MAX_CARDS_PER_CALL
    if excess > 0:
        nearest = sorted(
            (entry for entry in order if entry[2] == STAGE_NEAREST),
            key=lambda e: (e[3] if e[3] is not None else float("-inf"), e[1].card_id),
        )
        for entry in nearest[:excess]:
            cut.add(entry[1].card_id)
        rest = excess - len(cut)
        if rest > 0:
            exact = [entry for entry in order if entry[2] == STAGE_EXACT]
            for entry in exact[-rest:]:
                cut.add(entry[1].card_id)
    shown = [entry for entry in order if entry[1].card_id not in cut]
    cards = tuple(
        {**card.as_prompt(), "query": index, "stage": stage, "score": score}
        for index, card, stage, score in shown
    )
    ids = tuple(card.card_id for _, card, _, _ in shown)
    by_query = tuple(
        tuple(card.card_id for card, _, _ in item.cards if card.card_id not in cut)
        for item in returned
    )
    cut_per_query = [
        [card.card_id for card, _, _ in item.cards if card.card_id in cut] for item in returned
    ]
    record = {
        "seqs": [int(s) for s in seqs],
        "ids": list(ids),
        "mode": mode,
        "card_file_sha256": card_file_sha256,
        "embedding_model": embedding_model if mode == EMBEDDING else None,
    }
    retrieval = Retrieval(
        cards=cards,
        ids=ids,
        by_query=by_query,
        block=render_block(cards),
        mode=mode,
        seqs=tuple(int(s) for s in seqs),
        record=record,
    )
    return retrieval, cut_per_query


def exact_returned(cards: Sequence[Card], agent: str, queries: Sequence[Any]) -> list[Returned]:
    """Stage 1 for every query, each capped at :data:`MAX_CARDS_PER_DECISION` (a safety
    net: the cards past it, at the end of the file's order, are not returned)."""
    out = []
    for query in queries:
        resolved = resolve(agent, query)
        if resolved.problem is not None:
            out.append(Returned(resolved, ()))
            continue
        found = exact_matches(cards, resolved.unit_kind, resolved.topic)[:MAX_CARDS_PER_DECISION]
        out.append(Returned(resolved, tuple((card, STAGE_EXACT, None) for card in found)))
    return out


def card_file_digest(cards: Sequence[Card]) -> str:
    """The SHA-256 of a list of cards held in memory (a stand-in's): of their canonical
    JSON. The tool itself pins the card file's bytes."""
    payload = json.dumps(
        [{name: getattr(c, name) for name in CARD_COLUMNS} for c in cards],
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


# -- the stand-in ------------------------------------------------------------------------------

STAND_IN_CARDS: tuple[Card, ...] = tuple(
    Card(
        card_id=card_id,
        unit_kind=unit_kind,
        topic=topic,
        text=text,
        quantity=quantity,
        unit=unit,
        low=low,
        high=high,
        typical=typical,
        source="stand-in (no book)",
        locator="stand-in, no table",
    )
    for card_id, unit_kind, topic, text, quantity, unit, low, high, typical in (
        ("SI-01", ANY, "property_package", "A made-up rule for tests on the choice of a model.", "made_up_choice", "-", None, None, None),
        ("SI-02", "column", "stage_count", "A made-up rule for tests: about twice a made-up count.", "made_up_ratio", "-", None, None, 2.0),
        ("SI-03", "column", "feed_stage", "A made-up rule for tests on where a feed enters.", "made_up_position", "-", 0.4, 0.6, None),
        ("SI-04", "column", "reflux_ratio", "A made-up rule for tests: a made-up ratio between two bounds.", "made_up_ratio", "-", 1.1, 1.6, None),
        ("SI-05", "heater", "outlet_temperature", "A made-up rule for tests on a made-up utility limit.", "made_up_limit", "C", None, 300.0, None),
        ("SI-06", ANY, "outlet_temperature", "A made-up rule for tests on a made-up approach.", "made_up_approach", "K", None, None, 10.0),
        ("SI-07", "column", "sizing", "A made-up rule for tests on a made-up spacing.", "made_up_spacing", "m", 0.4, 0.7, None),
    )
)
"""Made-up cards for tests: they name no process, no product and no species, and no book."""


class StandIn:
    """A stand-in ``retrieve`` (section 3, item 11): stage 1 over fixed cards, without any
    service and without any file. ``mode`` is ``exact_only``; ``seqs`` count from 1 per
    stand-in; ``card_file_sha256`` is the digest of the fixed cards. ``calls`` keeps each
    call's (agent, queries) for a test to read."""

    def __init__(self, cards: Sequence[Card] = STAND_IN_CARDS) -> None:
        self.cards = tuple(cards)
        self.digest = card_file_digest(self.cards)
        self.calls: list[tuple[str, tuple[Any, ...]]] = []
        self._seq = 0

    def __call__(self, ctx: Any, agent: str, queries: Sequence[Any]) -> Retrieval:
        queries = tuple(queries)
        self.calls.append((agent, queries))
        returned = exact_returned(self.cards, agent, queries)
        seqs = list(range(self._seq + 1, self._seq + 1 + len(queries)))
        self._seq += len(queries)
        retrieval, _ = assemble(
            returned,
            mode=EXACT_ONLY,
            seqs=seqs,
            card_file_sha256=self.digest,
            embedding_model=None,
        )
        return retrieval


def stand_in(cards: Sequence[Card] = STAND_IN_CARDS) -> StandIn:
    """A callable with the signature of :func:`retrieve` that returns fixed made-up cards
    without any service and without any file: for a test's ``ctx.handbook``."""
    return StandIn(cards)


# -- the entry point ---------------------------------------------------------------------------


def retrieve(ctx: Any, agent: str, queries: Sequence[Any]) -> Retrieval:
    """THE ENTRY POINT of a wired agent whose ``ctx.cards`` names it and whose
    ``ctx.handbook`` is None: the cards of the commit's card file that fit ``queries``.

    It never raises and never refuses an answer: whatever fails, it returns a retrieval
    (``exact_only`` after any failure of the embedding call; no card when the card file is
    missing or refused), and the log names the error.

    In this first push it shows no card and writes no file: the loader, the two stages,
    the guard, the one batched embedding call with its deadline, the caches and the log
    replace this body (K-S1's row, task 2). The names and the shape of the result stay."""
    queries = tuple(queries)
    returned = [Returned(resolve(agent, query), ()) for query in queries]
    retrieval, _ = assemble(
        returned, mode=EXACT_ONLY, seqs=(), card_file_sha256=None, embedding_model=None
    )
    return retrieval


# -- the self-check (no pytest, no service, nothing started) -----------------------------------

A1_SLOT_NAMES = (
    "outlet_temperature",
    "outlet_pressure",
    "split_fraction",
    "top_pressure",
    "recovery",
    "reflux_ratio",
    "stage_count",
    "bed_volume",
)
"""A1's slot names on the presented path (``a1_slots.slots_for``)."""


def self_check(out: Callable[[str], None] = print) -> int:
    """Check the contract without pytest, without any service and without starting
    anything: the closed lists against A1's ``KIND_OF_TYPE`` and the 27 rows, the tables
    against the lists and against the agents' names, and a stand-in retrieval for each
    agent. Prints one line per check; returns the number of failures."""
    failures = 0

    def report(ok: bool, text: str) -> None:
        nonlocal failures
        failures += 0 if ok else 1
        out(("OK   " if ok else "FAIL ") + text)

    report(len(set(UNIT_KINDS)) == len(UNIT_KINDS), f"unit kinds are distinct ({len(UNIT_KINDS)})")
    report(all(FIELD_SHAPE.match(t) for t in TOPICS), f"topics are identifiers ({len(TOPICS)})")
    try:
        from sketch2sim.optim.agents.a1_variables import HANDBOOK_CSV, KIND_OF_TYPE, load_handbook
    except Exception as error:  # the self-check names what it could not read
        report(False, f"A1's module not importable: {type(error).__name__}: {error}")
    else:
        report(dict(KIND_OF_TYPE) == dict(TYPE_KIND), "TYPE_KIND is a copy of A1's KIND_OF_TYPE")
        rows = load_handbook(HANDBOOK_CSV)
        bad = [r.row_id for r in rows if r.unit_kind not in UNIT_KINDS or r.slot not in TOPICS]
        report(not bad and len(rows) == 27, f"the {len(rows)} rows of handbook_heuristics.csv fit the lists {bad or ''}")
    for agent in AGENTS:
        table = TABLES[agent]
        bad = [
            name
            for name, entry in table.items()
            if not FIELD_SHAPE.match(name)
            or (entry.topic is not None and entry.topic not in TOPICS)
            or (entry.unit_kind is not None and entry.unit_kind not in UNIT_KINDS)
        ]
        report(not bad, f"the table of {agent} ({len(table)} decisions) names only listed values {bad or ''}")
    missing = [name for name in A1_SLOT_NAMES if name not in TABLES["a1"]]
    report(not missing, f"A1's slot names are in its table {missing or ''}")
    try:
        from sketch2sim.optim.spec_loop.templates import TEMPLATES  # B-S1's, not on every branch
    except Exception as error:
        out(f"SKIP the builder's template slots: spec_loop not importable here ({type(error).__name__})")
    else:
        names = sorted({slot.name for slots in TEMPLATES.values() for slot in slots})
        missing = [name for name in names if name not in TABLES["builder"]]
        report(not missing, f"the builder's {len(names)} template slot names are in its table {missing or ''}")
    tool = stand_in()
    samples = {
        "basis": basis_queries(package=True, stages=True, feed_stage=True, column_type="distillation"),
        "a1": a1_queries([("heater", "heaterop", "outlet_temperature"), ("column", "distillation", "reflux_ratio")]),
        "reviewer": reviewer_queries(["distillation", "heaterop", "mixerop"]),
        "builder": builder_queries([("distillation", "start_reflux_ratio"), ("heaterop", "outlet_temperature")]),
    }
    for agent, queries in samples.items():
        got = tool(None, agent, queries)
        consistent = (
            len(got.by_query) == len(queries)
            and len(got.seqs) == len(queries)
            and set(got.ids) == {i for ids in got.by_query for i in ids}
            and list(got.record["ids"]) == list(got.ids)
            and bool(got.block) == bool(got.ids)
            and all("source" not in c and "locator" not in c for c in got.cards)
        )
        json.dumps(dict(got.record))
        report(consistent and bool(got.ids), f"stand-in retrieval of {agent}: {len(got.ids)} cards, ids {list(got.ids)}")
    return failures


def main(argv: Sequence[str] | None = None) -> int:
    """``python -m sketch2sim.optim.agents.handbook --self-check``: exit 0 when every check
    holds, 1 otherwise."""
    args = list(sys.argv[1:] if argv is None else argv)
    if args != ["--self-check"]:
        print("usage: python -m sketch2sim.optim.agents.handbook --self-check", file=sys.stderr)
        return 2
    failures = self_check()
    print(f"self-check: {'PASS' if failures == 0 else f'FAIL ({failures})'}")
    return 0 if failures == 0 else 1


__all__ = [
    "AGENTS",
    "ANY",
    "BLOCK_HEADING",
    "CARDS_CSV",
    "CARD_COLUMNS",
    "Card",
    "CardQuery",
    "Decision",
    "EMBEDDING",
    "EMBED_DEADLINE_S",
    "EXACT_ONLY",
    "FIELD_SHAPE",
    "K_NEAREST",
    "LEFT_OUT_COLUMNS",
    "LEFT_OUT_CSV",
    "LOG_FILE",
    "MARKER",
    "MAX_CARDS_IN_FILE",
    "MAX_CARDS_PER_CALL",
    "MAX_CARDS_PER_DECISION",
    "MAX_SENTENCE_CHARS",
    "MODES",
    "PIN_KEY",
    "PROMPT_FIELDS",
    "RELATED_HEADING",
    "REVIEW",
    "Resolved",
    "Retrieval",
    "Returned",
    "SOURCES_CSV",
    "SOURCE_COLUMNS",
    "STAGES",
    "STAGE_EXACT",
    "STAGE_NEAREST",
    "STAND_IN_CARDS",
    "StandIn",
    "TABLES",
    "TOPICS",
    "TYPE_KIND",
    "UNIT_KINDS",
    "VECTORS_FILE",
    "a1_queries",
    "assemble",
    "basis_queries",
    "block_without",
    "builder_queries",
    "card_file_digest",
    "cards_schema",
    "exact_matches",
    "exact_returned",
    "ids_for",
    "inputs_of",
    "main",
    "query_problem",
    "render_block",
    "resolve",
    "retrieve",
    "reviewer_queries",
    "self_check",
    "stand_in",
    "unit_kind_of_type",
]


if __name__ == "__main__":
    raise SystemExit(main())
