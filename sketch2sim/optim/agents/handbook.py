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
- No wired module imports this module at module level. Every wired call site calls the
  harness's ``cards_on`` and ``retrieve_cards`` (B-S2's): ``retrieve_cards`` returns None
  when ``ctx.cards`` does not name the agent, imports this module inside the function
  only when it does and ``ctx.handbook`` is None, and catches every exception of that
  import and of the retrieval (the harness's ``failed_retrieval`` is the one failure
  record; this module adds no failure record of its own). Inside its own try, the call site then
  calls only this module's pure helpers, imported inside the function:
  :func:`basis_queries`, :func:`a1_queries`, :func:`reviewer_queries`,
  :func:`builder_queries`, :func:`block_without`, :func:`ids_for`, :func:`cards_schema`,
  :func:`with_cards_field`, :func:`inputs_of` and :data:`PROMPT_FIELDS` (amendment 126).
  Tests pass a stand-in callable (:func:`stand_in` gives one that returns fixed made-up
  cards without any service and without any file).

THE QUERY is built by code from closed fields only: the unit kind, the HYSYS type and the
name of the decision (the helpers :func:`basis_queries`, :func:`a1_queries`,
:func:`reviewer_queries` and :func:`builder_queries` build them). No label, no component
name and no free text of a drawing or of a sheet goes into a query: a field that is not
an identifier (:data:`FIELD_SHAPE`) is refused, and that query returns no card. Each wired
agent has one table (:data:`TABLES`) that maps its decision names to a topic of
:data:`TOPICS` and, where the decision fixes it, a unit kind of :data:`UNIT_KINDS`; the
unit kind is otherwise the query's own, or the kind of its HYSYS type
(:data:`TYPE_KIND`, then :data:`EXTRA_TYPE_KIND`), or ``any``. The reviewer's one
decision, ``review``, maps to every topic of the unit kind that a wired agent decides:
stage 1 leaves out the cards of :data:`UNDECIDED_TOPICS` (amendment 125, section 6), which
reach the reviewer only through stage 2.

THE LOADER (:func:`load_cards`) reads the card file, the fixed list and the file of rules
left out. It refuses a card whose source and locator are not on the fixed list
(:func:`on_fixed_list`), a card that stands in the file of rules left out, and a card that
breaks a closed list, the longest sentence, the DEFAULT marker or its numbers; each
refusal is one line of ``problems``. A file that cannot be read as a whole (missing,
other columns, a repeated id, too many cards) shows no card at all.

THE TWO STAGES. Stage 1, in code: the cards whose ``unit_kind`` (or ``any``) and
``topic`` match the resolved query exactly; no service; an exact card is never cut (the
page, section 3, item 10). Stage 2: the nearest other cards by cosine similarity of
embeddings, up to :data:`K_NEAREST`, ties by ``card_id``; the two caps bound these cards
only (:data:`MAX_CARDS_PER_DECISION`, :data:`MAX_CARDS_PER_CALL`). The
embeddings come from the fork's ``embed_texts`` with the fork's embedding model, behind the
guard of a live call (:func:`live_problem`: the context's live flag,
``S2S_OPTIM_LIVE_LLM=1``, no pytest); an injected embedder is a stand-in and needs no
guard, as a fake model call needs none. All queries of one agent call and every card
vector not yet cached go into ONE embedder call, run in a daemon thread with one deadline
(:data:`EMBED_DEADLINE_S` per request of :data:`EMBED_BATCH` texts). Before it, the
embedding model is pinned through the harness's ``keep_embedding_pin``. After any failure
(the guard, the pin, the call, its deadline, its vectors) every retrieval of that agent
call is ``exact_only``. A retrieval never fails a run and never refuses an answer.

THE RUN'S FILES, in ``ctx.log_dir`` (the run folder's ``agents/``): the vector cache
:data:`VECTORS_FILE` (the card file's SHA-256, the model, the text form's name, the card
vectors by the SHA-256 of the text embedded for each card, and the query vectors of the
run by their text, which is built from closed fields; no card text) and the log
:data:`LOG_FILE` (one line per query, numbered by ``seq``: :data:`LOG_FIELDS`; a query's
field is written only when it is a value of a closed list, and each card shown with its
book and its locator).

WHAT THE MODEL SEES of a card: ``card_id``, ``unit_kind``, ``topic``, ``text`` and the
numbers (``quantity``, ``unit``, ``low``, ``high``, ``typical``). The book and the locator
stay in the card file and in the log; no book citation enters a prompt. The block's
heading names the cards as DEFAULT handbook rules (``RULES.md`` rule 5).

``python -m sketch2sim.optim.agents.handbook --self-check`` checks all of it without
pytest, without any service and without starting anything (:func:`self_check`).
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import math
import os
import re
import secrets
import sys
import threading
import time
from collections import Counter
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import datetime, timezone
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
JSON object with the card file's SHA-256, the embedding model's name and the vectors (of
the cards by the SHA-256 of the text embedded for each, :func:`text_key`; of the queries
by their text); no card text in it, and no key named ``format``, ``call_id`` or
``source``."""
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
"""The reviewer's one decision: every topic of the unit kind that a wired agent decides,
that is every topic but :data:`UNDECIDED_TOPICS` (section 5, step 3; amendment 125, section 6)."""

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
self-check pin the copy). A type that A1 gives no slot has its kind in
:data:`EXTRA_TYPE_KIND`; another type name has no kind here: its query takes the query's
own unit kind, or ``any``."""

EXTRA_TYPE_KIND: Mapping[str, str] = MappingProxyType({"aircoolerop": "air_cooler"})
"""HYSYS types that A1 gives no slot but whose unit kind is on the closed list: the fork's
air cooler (``aircoolerop``), of the kind ``air_cooler``, which rows HX-09 and UT-07 use.
:func:`unit_kind_of_type` reads :data:`TYPE_KIND` first, then this mapping."""

FEED_TYPE = "feed"
"""The type that the builder's ``SlotInstance`` gives a feed stream's slots (B-S1's
``TEMPLATES``); the builder's table maps those slots to the topic ``feed``."""
FORK_TYPES: frozenset[str] = frozenset(
    {
        "absorber", "adjust", "aircoolerop", "compressor", "conversionreactorop", "coolerop",
        "distillation", "dynamicfiredheaterop", "equilibriumreactorop", "expandop", "flashtank",
        "fractop", "gibbsreactorop", "heaterop", "heatexop", "kineticreactorop", "liqliqextractor",
        "mixerop", "pfreactorop", "pipeseg", "pumpop", "reboiledabsorber", "recycle",
        "refluxedabsorber", "sep3op", "setop", "shdistop", "spreadsheetop", "tankop", "teeop",
        "threephase", "valveop",
    }
)
"""The fork's closed list of HYSYS type names: a copy of the keys of ``PORTS``
(``sketch2sim/optim/completion.py``), which this module does not import (a test pins the
copy). A type here of no unit kind (for example ``heatexop``, or a column type other than
``distillation``) is logged as given; its query looks under the kind that the agent's
table fixes for the decision, else under the query's own unit kind, else under ``any``
(:func:`resolve`), and with neither it matches the ``any`` cards only."""
LOGGED_TYPES: frozenset[str] = frozenset((*TYPE_KIND, *EXTRA_TYPE_KIND, FEED_TYPE, *FORK_TYPES))
"""The HYSYS types that a log line writes as given (:func:`logged_query_fields`): those of
a unit kind, the feed and the fork's closed list (:data:`FORK_TYPES`); any other type is
written as null."""

UNIT_KINDS: tuple[str, ...] = (
    *dict.fromkeys(TYPE_KIND.values()),
    *dict.fromkeys(EXTRA_TYPE_KIND.values()),
    ANY,
)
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
        # rules that serve no decision of a wired agent (UNDECIDED_TOPICS; amendment 125,
        # section 6): stage 1 returns none of their cards, for the reviewer's `review` too; such
        # a card reaches an agent only through stage 2, as one of a query's nearest cards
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

UNDECIDED_TOPICS: tuple[str, ...] = ("sizing", "structure", "general")
"""The topics that no wired agent decides: the last group of :data:`TOPICS`. No decision
of a table looks under one of them, and the reviewer's row leaves them out of ``review``
(``Decision.leave_out``; amendment 125, section 6; the page, section 3, item 4, and section 5,
row 3): the reviewer's number check counts every number of its shown prompt fields as a
known number, a shown card's text included (``reviewer.known_numbers`` over
``ReviewInputs.shown()``), and a block of every rule of the case's unit kinds would run to
several hundred cards. So stage 1 never returns their cards. Stage 2 stays as built: such a
card can be one of a query's nearest other cards, whatever its topic."""

FIELD_SHAPE = re.compile(r"^[A-Za-z][A-Za-z0-9_]{0,63}\Z")
"""A query field: an identifier of at most 64 characters, or None. A label, a component
name with a space or a sign, or any free text fails it (a trailing line break too: the
pattern ends at ``\\Z``), and the query returns no card. The log writes a field only when
it is a value of a closed list (:func:`logged_query_fields`)."""


@dataclass(frozen=True)
class Decision:
    """Where one decision of an agent looks in the cards: its ``topic`` (None: every topic,
    the reviewer's ``review``), the ``unit_kind`` that the decision fixes (None: the
    query's own unit kind, else the kind of its HYSYS type, else ``any``), and the topics
    whose cards stage 1 leaves out (``leave_out``; the reviewer's ``review``:
    :data:`UNDECIDED_TOPICS`)."""

    topic: str | None
    unit_kind: str | None = None
    leave_out: tuple[str, ...] = ()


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
        # step 3: one decision; every topic of the unit kind that a wired agent decides
        # (amendment 125, section 6: the three of UNDECIDED_TOPICS are left out of stage 1)
        "reviewer": _table({REVIEW: Decision(None, leave_out=UNDECIDED_TOPICS)}),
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
MAX_CARDS_PER_DECISION = 3000
"""A safety net (``RULES.md`` rule 24) that bounds the stage-2 cards of one query only: a
query's nearest cards number at most :func:`nearest_budget` of its exact count, that is
``min(K_NEAREST, max(0, MAX_CARDS_PER_DECISION - <its exact count>))``. An exact card is
never cut (the page, section 3, item 10): when the exact cards alone pass the cap, all are
shown and the query's log line writes ``over_cap`` true beside the counts and the caps.
Set at three times a case-free bound: the reviewer's ``review`` returns every card of a
unit kind and of ``any`` whose topic is not one of :data:`UNDECIDED_TOPICS` (amendment
125, section 6; :func:`cap_bounds`); a file of about a thousand cards is expected (K-S2's
estimate). Where the commit's card file is in the tree, the self-check and a test check
that this cap is at least three times its bound."""
MAX_CARDS_PER_CALL = 3000
"""A safety net (``RULES.md`` rule 24) that bounds the stage-2 cards of one agent call
only: past it, stage-2 cards are cut, lowest score first, then by ``card_id``. An exact
card is never cut: when the exact cards alone pass the cap, all are shown and the call's
log lines write ``over_cap`` true. Set at three times a case-free bound: every card of the
file in one reviewer call (a file of about a thousand cards). Where the commit's card file
is in the tree, the self-check and a test check that this cap is at least three times its
number of cards (:func:`cap_bounds`)."""
MAX_SENTENCE_CHARS = 300
"""The longest ``text`` of a card, in characters (about fifty words): one sentence in our
own words with its condition and its numbers; no paragraph of a book fits in it."""
LONGEST_MEASURED_EMBED_S = 16.9
"""The longest embedding call measured so far, in seconds: B-S2's live call of the fork's
``embed_texts`` on machine A, one request of 256 texts, no error (its record
``logs/notes_A/b-s2_embed_1/embed_call.json`` in the main checkout, read to one decimal; its
note, 4 Dec, about 18:10 UTC). C-R's call on machine C, one request of 256 texts, took
about 6.6 s (its record ``logs/notes_C/c-r_embed_1/embed_call.json`` on machine C; its
note), so this figure stands; a longer call raises it and with it
:data:`EMBED_DEADLINE_S`."""
EMBED_DEADLINE_S = 60.0
"""The deadline of an agent call's one embedding call, in seconds per request that the
call sends (``embed_texts`` sends one request per :data:`EMBED_BATCH` texts, one after the
other). The rule: at least three times the longest measured call (``RULES.md`` rule 24; the
page, section 3, item 5, as amended at 121); its source is the measured call of
:data:`LONGEST_MEASURED_EMBED_S` (``logs/notes_A/b-s2_embed_1/embed_call.json``). A call of
an agent call's few queries alone is one request, so 60 s; the first call of a run, which
also embeds every card, gets 60 s per request it sends."""
EMBED_BATCH = 256
"""The texts per request of the fork's ``embed_texts`` (a copy of its batch size)."""
MAX_CARDS_IN_FILE = MAX_CARDS_PER_CALL
"""A safety net: a card file with more cards is refused. Equal to
:data:`MAX_CARDS_PER_CALL`, so that a reviewer call over the whole file never passes the
call's cap."""
MAX_LABEL_CHARS = 192
"""A safety net (``RULES.md`` rule 24): the longest ``quantity`` and ``unit`` of a card
(both reach the prompt); a card with a longer one is refused. Set at three times the
case-free bound that K-S2's checker sets: a quantity name and a unit of at most 64
characters each (``check_handbook_cards.py``, its ``QUANTITY`` and ``MAX_UNIT_CHARS``);
K-S2's longest label at its 125 cards: 51 characters. Where the commit's card file is in
the tree, the self-check and a test check that this limit is at least three times the
file's longest label (:func:`label_margin_problem`)."""
SCORE_DECIMALS = 6
"""A cosine similarity is kept to six decimals: in the log, in the retrieval, and for the
order (ties by ``card_id`` at that precision, so the order is the same on every machine)."""
VECTOR_DECIMALS = 7
"""A vector component is kept to seven decimals, in memory and in the cache, so that a
cached vector and a fresh one give the same scores."""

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
BLOCK_END = "End of the handbook cards."
"""The last line of every card block, under either heading (amendment 121, section 4, item 5):
C-R's prompt audit finds a block by its first and its last line."""


# -- the query, the card and the retrieval ---------------------------------------------------


class CardQuery(NamedTuple):
    """One query (section 3, item 11): ``unit_kind``, ``hysys_type`` and ``decision``, each a
    string or None, built by code from closed fields only."""

    unit_kind: str | None
    hysys_type: str | None
    decision: str | None


class Resolved(NamedTuple):
    """A query resolved by its agent's table: the unit kind and the topic it looks under
    (``topic`` None: every topic), the topics whose cards stage 1 leaves out (its decision's
    ``leave_out``), or the ``problem`` that keeps it from any card."""

    unit_kind: str | None
    topic: str | None
    problem: str | None
    leave_out: tuple[str, ...] = ()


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
    """The unit kind of a HYSYS type name (:data:`TYPE_KIND`, then
    :data:`EXTRA_TYPE_KIND`), or None."""
    if not isinstance(hysys_type, str):
        return None
    return TYPE_KIND.get(hysys_type) or EXTRA_TYPE_KIND.get(hysys_type)


NO_WIRED_AGENT = "the agent is not a wired agent"
NOT_IN_TABLE = "the decision is not in the agent's table"
TOOL_FAILED = "the tool failed"
"""Three of the fixed texts of a log line's ``problem``. No problem text repeats a value
that the caller gave (the agent, a field of the query): only the closed lists reach the
log."""


def query_problem(query: Any) -> str | None:
    """Why ``query`` is not a query of three closed fields, or None (a fixed text that
    names the field, never its value)."""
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
    table = TABLES.get(agent) if isinstance(agent, str) else None
    if table is None:
        return Resolved(None, None, NO_WIRED_AGENT)
    unit_kind, hysys_type, decision = query
    entry = table.get(decision)
    if entry is None:
        return Resolved(None, None, NOT_IN_TABLE)
    kind = entry.unit_kind
    if kind is None and unit_kind in UNIT_KINDS:
        kind = unit_kind
    if kind is None:
        kind = unit_kind_of_type(hysys_type) or ANY
    return Resolved(kind, entry.topic, None, entry.leave_out)


def exact_matches(
    cards: Iterable[Card], unit_kind: str, topic: str | None, leave_out: Iterable[str] = ()
) -> list[Card]:
    """Stage 1: the cards whose ``unit_kind`` is ``unit_kind`` or ``any`` (a query of kind
    ``any`` matches the ``any`` cards only) and whose ``topic`` is ``topic`` (every topic
    when ``topic`` is None) and not one of ``leave_out``, in the order of the card file."""
    kinds = {ANY} if unit_kind == ANY else {unit_kind, ANY}
    left_out = frozenset(leave_out)
    return [
        c for c in cards
        if c.unit_kind in kinds and (topic is None or c.topic == topic) and c.topic not in left_out
    ]


# -- the block, the schema fragment and the inputs -------------------------------------------


def render_block(cards: Sequence[Mapping[str, Any]], heading: str = BLOCK_HEADING) -> str:
    """The card block of a user prompt: the heading, one JSON object per card with only
    what the model may see (:data:`PROMPT_FIELDS`), and the last line :data:`BLOCK_END`;
    empty when ``cards`` is empty."""
    if not cards:
        return ""
    lines = [heading]
    lines += [
        json.dumps({name: card.get(name) for name in PROMPT_FIELDS}, ensure_ascii=False)
        for card in cards
    ]
    lines.append(BLOCK_END)
    return "\n".join(lines)


def block_without(
    retrieval: Any, exclude: Iterable[str], heading: str = RELATED_HEADING
) -> tuple[str, tuple[str, ...]]:
    """A1's block of related cards (section 5, step 2): the cards of ``retrieval`` whose ids
    are not in ``exclude`` (the handbook rows already shown), in the block's order, under
    ``heading``; and their ids. ("", ()) when none is left. Like :func:`ids_for` and
    :func:`inputs_of`, it reads only ``cards``, ``by_query`` or ``record``, so it works on
    the harness's failed retrieval as well (no card)."""
    skip = set(exclude)
    kept = [card for card in retrieval.cards if card["card_id"] not in skip]
    return render_block(kept, heading), tuple(card["card_id"] for card in kept)


def ids_for(retrieval: Any, indexes: Iterable[int]) -> tuple[str, ...]:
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


def inputs_of(retrieval: Any) -> dict[str, Any]:
    """The two keys that go into the ``inputs`` of a wired agent's output when the agent
    is on (section 3, item 8): the card file's SHA-256 and the embedding model (None when
    no embedding was used; both None for a record without them, such as the harness's
    failed retrieval's)."""
    record = getattr(retrieval, "record", None)
    if not isinstance(record, Mapping):
        record = {}
    return {
        "handbook_cards_sha256": record.get("card_file_sha256"),
        "handbook_embedding_model": record.get("embedding_model"),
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
    """Step 3: one query per unit kind of the case (the kind of each HYSYS type of the
    ``structure_operations`` of the D0 record that ``acceptance.json`` hashes; the page,
    section 5, step 3), with the decision ``review``; the first HYSYS type of a kind is
    kept. A type of no known kind is its own query, which matches the ``any`` cards."""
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
    max_cards_per_call: int | None = None,
) -> tuple[Retrieval, list[list[str]]]:
    """One :class:`Retrieval` from the cards returned per query, and per query the ids cut
    by the call's cap (:data:`MAX_CARDS_PER_CALL` unless ``max_cards_per_call`` is given).

    An exact card is never cut (the page, section 3, item 10): a card that any query
    returned as an exact match is shown as ``exact``, with no score, under the first query
    that matched it exactly, at the place where it was first seen. Only the other cards
    (stage 2) are cut, lowest score first, then by ``card_id``, at most as many as pass the
    cap; when the exact cards alone pass it, all of them are shown."""
    cap = MAX_CARDS_PER_CALL if max_cards_per_call is None else max_cards_per_call
    exact_at: dict[str, int] = {}
    for index, item in enumerate(returned):
        for card, stage, _ in item.cards:
            if stage == STAGE_EXACT:
                exact_at.setdefault(card.card_id, index)
    order: list[tuple[int, Card, str, float | None]] = []
    seen: set[str] = set()
    for index, item in enumerate(returned):
        for card, stage, score in item.cards:
            if card.card_id in seen:
                continue
            seen.add(card.card_id)
            if card.card_id in exact_at:
                order.append((exact_at[card.card_id], card, STAGE_EXACT, None))
            else:
                order.append((index, card, stage, score))
    cut: set[str] = set()
    excess = len(order) - cap
    if excess > 0:
        others = sorted(
            (entry for entry in order if entry[1].card_id not in exact_at),
            key=lambda e: (e[3] if e[3] is not None else float("-inf"), e[1].card_id),
        )
        cut = {entry[1].card_id for entry in others[:excess]}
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
    """Stage 1 for every query: every exact match, uncut (an exact card is never cut)."""
    out = []
    for query in queries:
        resolved = resolve(agent, query)
        if resolved.problem is not None:
            out.append(Returned(resolved, ()))
            continue
        found = exact_matches(cards, resolved.unit_kind, resolved.topic, resolved.leave_out)
        out.append(Returned(resolved, tuple((card, STAGE_EXACT, None) for card in found)))
    return out


def nearest_budget(exact_count: int) -> int:
    """How many stage-2 cards a query with ``exact_count`` exact cards may get:
    ``min(K_NEAREST, max(0, MAX_CARDS_PER_DECISION - exact_count))``."""
    return min(K_NEAREST, max(0, MAX_CARDS_PER_DECISION - exact_count))


def over_caps(returned: Sequence[Returned]) -> list[bool]:
    """Per query, whether exact cards alone pass a cap: the query's own exact cards pass
    :data:`MAX_CARDS_PER_DECISION`, or the call's exact cards (each once) pass
    :data:`MAX_CARDS_PER_CALL`. They are all shown; the log line writes ``over_cap``."""
    exact = [[card.card_id for card, stage, _ in item.cards if stage == STAGE_EXACT] for item in returned]
    call_over = len({card_id for ids in exact for card_id in ids}) > MAX_CARDS_PER_CALL
    return [call_over or len(ids) > MAX_CARDS_PER_DECISION for ids in exact]


def cap_bounds(cards: Sequence[Card]) -> tuple[int, int]:
    """The case-free bounds of a card file that the two caps must hold three times
    (``RULES.md`` rule 24): ``bound_per_decision``, the largest number of cards that stage 1
    returns for one query: over every ``k`` of :data:`UNIT_KINDS` but ``any``, the cards
    whose ``unit_kind`` is ``k`` or ``any`` and whose topic is not one of
    :data:`UNDECIDED_TOPICS` (the reviewer's ``review`` of one unit kind returns them all, and
    every other decision some of them; amendment 125, section 6); and ``bound_per_call``, the
    number of cards (a call shows each card once, stage 2 included)."""
    kinds = [kind for kind in UNIT_KINDS if kind != ANY]
    per_decision = max(
        (sum(1 for c in cards if c.unit_kind in (kind, ANY) and c.topic not in UNDECIDED_TOPICS) for kind in kinds),
        default=0,
    )
    return per_decision, len(cards)


def cap_margin_problems(
    cards: Sequence[Card], *, per_decision: int | None = None, per_call: int | None = None
) -> list[str]:
    """Why the caps (:data:`MAX_CARDS_PER_DECISION` and :data:`MAX_CARDS_PER_CALL`, or the
    figures given) are not at least three times the bounds of ``cards``
    (:func:`cap_bounds`); empty when they are."""
    per_decision = MAX_CARDS_PER_DECISION if per_decision is None else per_decision
    per_call = MAX_CARDS_PER_CALL if per_call is None else per_call
    bound_per_decision, bound_per_call = cap_bounds(cards)
    out = []
    if 3 * bound_per_decision > per_decision:
        out.append(f"the cap per decision ({per_decision}) is below three times bound_per_decision ({bound_per_decision})")
    if 3 * bound_per_call > per_call:
        out.append(f"the cap per call ({per_call}) is below three times bound_per_call ({bound_per_call})")
    return out


def label_margin_problem(cards: Sequence[Card], *, limit: int | None = None) -> str | None:
    """Why :data:`MAX_LABEL_CHARS` (or ``limit``) is not at least three times the longest
    ``quantity`` or ``unit`` of ``cards`` (``RULES.md`` rule 24); None when it is."""
    limit = MAX_LABEL_CHARS if limit is None else limit
    longest = max((len(text) for card in cards for text in (card.quantity, card.unit)), default=0)
    if 3 * longest > limit:
        return f"the label limit ({limit}) is below three times the longest label ({longest})"
    return None


class BlockSize(NamedTuple):
    """The longest card block of one call of a wired agent (:func:`longest_blocks`):
    ``queries``, the number of queries of its widest call (:func:`widest_queries`);
    ``exact_chars``, the block of stage 1 alone, in characters, as an ``exact_only`` call
    shows it; ``most_chars``, the block with the most that stage 2 may add; ``most_ids``,
    the number of cards in that block, so the widest enum of card ids in the call's schema
    fragment (:func:`cards_schema`)."""

    queries: int
    exact_chars: int
    most_chars: int
    most_ids: int


def widest_queries(agent: str) -> list[CardQuery]:
    """The queries of the widest call of ``agent`` that this module's tables allow, formed
    by the agent's own query function: a case with one unit of every HYSYS type of
    :data:`TYPE_KIND` and :data:`EXTRA_TYPE_KIND` (and, for the builder, a feed stream),
    and one unit of no listed kind (a stream for A1, a HYSYS type outside the tables for
    the reviewer), whose queries look under ``any``; each unit asks every decision of the
    agent's table. It reads no case and no file."""
    hysys_types = (*TYPE_KIND, *EXTRA_TYPE_KIND)
    if agent == "basis":
        column = next((t for t in hysys_types if unit_kind_of_type(t) == "column"), None)
        return basis_queries(package=True, stages=True, feed_stage=True, column_type=column)
    if agent == "a1":
        return a1_queries([
            *((unit_kind_of_type(t), t, slot) for t in hysys_types for slot in TABLES["a1"]),
            *((None, None, slot) for slot in TABLES["a1"]),  # a stream's slots: no listed kind
        ])
    if agent == "reviewer":
        return reviewer_queries((*hysys_types, "no_listed_type"))  # one type outside the tables
    if agent == "builder":
        return builder_queries((t, slot) for t in (*hysys_types, FEED_TYPE) for slot in TABLES["builder"])
    raise ValueError(f"{agent!r} is not a wired agent")


def longest_blocks(cards: Sequence[Card]) -> dict[str, BlockSize]:
    """Per wired agent, the longest card block that one call can show over ``cards``, in
    characters as :func:`render_block` writes it (``RULES.md`` rule 24: the size of a
    prompt beside the agent's deadline). Of the agent's widest call
    (:func:`widest_queries`): the block of stage 1 alone (every exact match, each card
    once); and that block with the most that stage 2 may add: of the cards that stage 1
    does not show, the longest, as many as :func:`nearest_budget` allows per query and
    never past :data:`MAX_CARDS_PER_CALL` in the call."""
    out: dict[str, BlockSize] = {}
    for agent in AGENTS:
        queries = widest_queries(agent)
        returned = exact_returned(cards, agent, queries)
        exact, _ = assemble(returned, mode=EXACT_ONLY, seqs=(), card_file_sha256=None, embedding_model=None)
        shown = set(exact.ids)
        room = sum(nearest_budget(len(item.cards)) for item in returned if item.resolved.problem is None)
        room = min(room, max(0, MAX_CARDS_PER_CALL - len(shown)))
        others = sorted(
            (card.as_prompt() for card in cards if card.card_id not in shown),
            key=lambda prompt: len(json.dumps(prompt, ensure_ascii=False)),
            reverse=True,
        )
        most = [*exact.cards, *others[:room]]
        out[agent] = BlockSize(len(queries), len(exact.block), len(render_block(most)), len(most))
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


# -- the loader (section 2, items 1, 3 and 11; section 6, item 6a) ----------------------------

CARD_ID_SHAPE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,31}\Z")
"""A card id: letters, digits, ``_``, ``.`` and ``-``, at most 32 characters (the 27 rows'
ids, such as ``HX-04``, have this shape; K-S2's longest id has 5 characters). It is an
enum value of a schema."""


class CardFileError(ValueError):
    """A file of the cards that cannot be read as a whole, or a card that is refused."""


@dataclass(frozen=True)
class Loaded:
    """The card file as the loader read it: the cards that pass (``cards``, in the file's
    order); the SHA-256 of the card file's bytes (None when there is no card file); one line
    per card or line refused, with its reason (``problems``, for the self-check); ``error``
    when a file is refused as a whole, so that no card is shown; and the file name and the
    line number of each card refused and of each line of the fixed list that covers no card
    (``refused_lines``, with no value of the file: what the log and the line on stderr
    write)."""

    cards: tuple[Card, ...]
    sha256: str | None
    problems: tuple[str, ...] = ()
    error: str | None = None
    refused_lines: tuple[str, ...] = ()


def on_fixed_list(source: str, locator: str, fixed: Iterable[tuple[str, str]]) -> bool:
    """Whether (``source``, ``locator``) falls under an entry (``source``,
    ``locator_prefix``) of the fixed list: the same source, and a locator that starts with
    the prefix followed by one space and then the rule's label (K-S2's form
    ``<locator_prefix> <rule label>; PDF p. <page>``, the same rule as K-S2's checker). So
    the prefix "Table 4.1" does not cover "Table 4.12 rule 2", and the prefix alone names no
    rule. The rest of the form (the label, the page) is the checker's to read."""
    for fixed_source, prefix in fixed:
        if not prefix or source != fixed_source or not locator.startswith(f"{prefix} "):
            continue
        label = locator[len(prefix) + 1 :]
        if label and not label[0].isspace():
            return True
    return False


def _read_rows(data: bytes, name: str, columns: tuple[str, ...]) -> list[tuple[int, dict[str, str]]]:
    """The rows of a CSV file's bytes, each with its line number, every field stripped;
    refused as a whole when the columns are not ``columns`` or a line has another count of
    fields."""
    reader = csv.DictReader(io.StringIO(data.decode("utf-8-sig"), newline=""))
    if tuple(reader.fieldnames or ()) != columns:
        raise CardFileError(f"{name}: the columns must be {', '.join(columns)}")
    rows = []
    for raw in reader:
        if None in raw or any(value is None for value in raw.values()):
            raise CardFileError(f"{name} line {reader.line_num}: {len(columns)} fields expected")
        rows.append((reader.line_num, {key: value.strip() for key, value in raw.items()}))
    return rows


def _number(text: str, column: str) -> float | None:
    if not text:
        return None
    try:
        value = float(text)
    except ValueError:
        raise CardFileError(f"{column} {text!r} is not a number") from None
    if not math.isfinite(value):
        raise CardFileError(f"{column} {text!r} is not finite")
    return value


def _one_line(text: str) -> bool:
    """Whether ``text`` holds no line break of any kind that ``str.splitlines`` knows
    (``\\n``, ``\\r``, the next-line character, the line and the paragraph separators,
    and the others), so that a card stays one line of its block."""
    return not text or text.splitlines() == [text]


def card_from_row(
    row: Mapping[str, str],
    fixed: Iterable[tuple[str, str]],
    left_out: frozenset[tuple[str, str]] | set[tuple[str, str]] = frozenset(),
) -> Card:
    """One card from one row of the card file, or :class:`CardFileError` with the reason
    that refuses it."""
    card_id = row["card_id"]
    if not CARD_ID_SHAPE.match(card_id):
        raise CardFileError("the card_id is blank or not of the id shape")
    if row["unit_kind"] not in UNIT_KINDS:
        raise CardFileError(f"the unit_kind {row['unit_kind']!r} is not on the closed list")
    if row["topic"] not in TOPICS:
        raise CardFileError(f"the topic {row['topic']!r} is not on the closed list")
    text = row["text"]
    if not text or not _one_line(text):
        raise CardFileError("the text is blank or more than one line")
    if len(text) > MAX_SENTENCE_CHARS:
        raise CardFileError(f"the text has {len(text)} characters (at most {MAX_SENTENCE_CHARS})")
    for column in ("quantity", "unit"):
        if not _one_line(row[column]) or len(row[column]) > MAX_LABEL_CHARS:
            raise CardFileError(f"the {column} is more than one line or longer than {MAX_LABEL_CHARS}")
    low, high = _number(row["low"], "low"), _number(row["high"], "high")
    if low is not None and high is not None and not low < high:
        raise CardFileError("low must be below high")
    typical = _number(row["typical"], "typical")
    if row["marker"] != MARKER:
        raise CardFileError(f"the marker is not {MARKER}")
    source, locator = row["source"], row["locator"]
    if not source or not locator or not _one_line(source) or not _one_line(locator):
        raise CardFileError("the source or the locator is blank or more than one line")
    if not on_fixed_list(source, locator, fixed):
        raise CardFileError("the source and the locator are not on the fixed list")
    if (source, locator) in left_out:
        raise CardFileError("the rule stands in the file of rules left out")
    return Card(
        card_id=card_id,
        unit_kind=row["unit_kind"],
        topic=row["topic"],
        text=text,
        quantity=row["quantity"],
        unit=row["unit"],
        low=low,
        high=high,
        typical=typical,
        source=source,
        locator=locator,
        marker=MARKER,
    )


def load_cards(
    cards_csv: Path | str | None = None,
    sources_csv: Path | str | None = None,
    left_out_csv: Path | str | None = None,
) -> Loaded:
    """The cards that an agent may see (default: the commit's three files). It never
    raises: what it refuses is in the result."""
    cards_path = Path(cards_csv if cards_csv is not None else CARDS_CSV)
    sources_path = Path(sources_csv if sources_csv is not None else SOURCES_CSV)
    left_out_path = Path(left_out_csv if left_out_csv is not None else LEFT_OUT_CSV)
    try:
        data = cards_path.read_bytes()
    except FileNotFoundError:
        return Loaded((), None, (), f"{cards_path.name}: no card file")
    except OSError as error:
        return Loaded((), None, (), f"{cards_path.name}: not readable ({type(error).__name__})")
    sha256 = hashlib.sha256(data).hexdigest()
    try:
        rows = _read_rows(data, cards_path.name, CARD_COLUMNS)
        source_rows = _read_rows(sources_path.read_bytes(), sources_path.name, SOURCE_COLUMNS)
        left_rows = _read_rows(left_out_path.read_bytes(), left_out_path.name, LEFT_OUT_COLUMNS)
    except FileNotFoundError as error:
        return Loaded((), sha256, (), f"{Path(str(error.filename)).name}: missing, so no card is shown")
    except (OSError, UnicodeDecodeError, csv.Error, CardFileError) as error:
        return Loaded((), sha256, (), f"refused as a whole: {type(error).__name__}: {error}")
    if len(rows) > MAX_CARDS_IN_FILE:
        return Loaded((), sha256, (), f"{cards_path.name}: {len(rows)} cards, more than {MAX_CARDS_IN_FILE}")
    if not rows:
        return Loaded((), sha256, (), f"{cards_path.name}: no card in the file")
    # Only ids of the id shape count: a blank or malformed id refuses its own card below,
    # never the whole file, and no free text reaches the error.
    ids = Counter(row["card_id"] for _, row in rows if CARD_ID_SHAPE.match(row["card_id"]))
    repeated = sorted(card_id for card_id, count in ids.items() if count > 1)
    if repeated:
        return Loaded((), sha256, (), f"{cards_path.name}: repeated card ids {repeated[:10]}")
    problems: list[str] = []
    refused: list[str] = []
    fixed: list[tuple[str, str]] = []
    for number, row in source_rows:
        if row["source"] and row["locator_prefix"]:
            fixed.append((row["source"], row["locator_prefix"]))
        else:
            problems.append(f"{sources_path.name} line {number}: no source or no locator_prefix; it covers no card")
            refused.append(f"{sources_path.name} line {number}")
    left_out = frozenset((row["source"], row["locator"]) for _, row in left_rows)
    cards: list[Card] = []
    for number, row in rows:
        try:
            cards.append(card_from_row(row, fixed, left_out))
        except CardFileError as error:
            card_id = row["card_id"] if CARD_ID_SHAPE.match(row["card_id"]) else "no id of the id shape"
            problems.append(f"{cards_path.name} line {number} ({card_id}): {error}")
            refused.append(f"{cards_path.name} line {number}")
    return Loaded(tuple(cards), sha256, tuple(problems), None, tuple(refused))


# -- what the embedding service reads ----------------------------------------------------------

TEXT_FORM = "k-s1-text-1"
"""The name of the two text forms below. The vector cache is used only under the same
name, so a change of either form starts a new cache; and a card's vector is kept under
:func:`text_key` of its text, so a change of a card's text (a topic's meaning included)
embeds that card again even under the same name."""


def text_key(text: str) -> str:
    """The key of a card's vector in the cache: the SHA-256 of the text embedded for it."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def card_embed_text(card: Card) -> str:
    """What the embedding service reads of a card: its unit kind, its topic with the topic's
    meaning, its sentence and the name of its quantity; no book, no locator, no number."""
    text = (
        f"Design rule for the unit kind {card.unit_kind}, on the topic {card.topic}"
        f" ({TOPICS.get(card.topic, '')}): {card.text}"
    )
    return f"{text} Quantity: {card.quantity}." if card.quantity else text


def query_embed_text(resolved: Resolved, decision: str | None) -> str:
    """What the embedding service reads of a query, built from closed fields only: the
    unit kind and the topic it looks under (with the topic's meaning) and the decision's
    name."""
    if resolved.topic is None:
        about = "on any topic"
    else:
        about = f"on the topic {resolved.topic} ({TOPICS.get(resolved.topic, '')})"
    return f"Design rule for the unit kind {resolved.unit_kind}, {about}; decision {decision}."


_TEXT_PARTS = re.compile(r"unit kind (?P<kind>[A-Za-z_]+), on (?:the topic (?P<topic>[A-Za-z_]+)|any topic)")


class StandInEmbedder:
    """A made-up embedder for tests and the self-check; never a service. A text's vector has
    weight 1 on the axis of its topic and 0.5 on the axis of its unit kind, as the text forms
    above name them (so two texts of the same topic and other kinds score 0.8, and two of the
    same kind and other topics 0.2). ``calls`` keeps the texts of each call; ``delay_s`` and
    ``error`` make a slow or a failing call; ``vectors`` replaces what it returns."""

    def __init__(
        self,
        *,
        delay_s: float = 0.0,
        error: BaseException | None = None,
        vectors: Callable[[list[str]], Any] | None = None,
    ) -> None:
        self.calls: list[list[str]] = []
        self.delay_s = delay_s
        self.error = error
        self.vectors = vectors

    def __call__(self, texts: Sequence[str], model: str | None = None) -> Any:
        texts = list(texts)
        self.calls.append(texts)
        if self.delay_s:
            time.sleep(self.delay_s)
        if self.error is not None:
            raise self.error
        if self.vectors is not None:
            return self.vectors(texts)
        topics, kinds = list(TOPICS), list(UNIT_KINDS)
        out = []
        for text in texts:
            vector = [0.0] * (len(topics) + len(kinds))
            parts = _TEXT_PARTS.search(text)
            if parts is not None:
                if parts["topic"] in TOPICS:
                    vector[topics.index(parts["topic"])] = 1.0
                if parts["kind"] in UNIT_KINDS:
                    vector[len(topics) + kinds.index(parts["kind"])] = 0.5
            out.append(vector)
        return out


STAND_IN_SOURCE = "stand-in (no book)"
STAND_IN_PREFIX = "stand-in list"
FIXTURE_CARDS: tuple[Card, ...] = (
    *(replace(card, locator=f"{STAND_IN_PREFIX} rule {n}") for n, card in enumerate(STAND_IN_CARDS, start=1)),
    Card("SI-08", "cooler", "outlet_temperature", "A made-up rule for tests on a made-up coolant limit.",
         "made_up_limit", "C", None, None, 40.0, STAND_IN_SOURCE, f"{STAND_IN_PREFIX} rule 8"),
    Card("SI-09", "heater", "pressure_drop", "A made-up rule for tests on a made-up drop.",
         "made_up_drop", "kPa", 10.0, 60.0, None, STAND_IN_SOURCE, f"{STAND_IN_PREFIX} rule 9"),
    Card("SI-10", "heater", "duty", "A made-up rule for tests from a list that is not on the fixed list.",
         "made_up_duty", "-", None, None, None, STAND_IN_SOURCE, "another list rule 1"),
    Card("SI-11", "pump", "efficiency", "A made-up rule for tests that stands in the file of rules left out.",
         "made_up_efficiency", "-", None, None, 0.7, STAND_IN_SOURCE, f"{STAND_IN_PREFIX} rule 11"),
)
"""Made-up cards for the fixture files of tests and the self-check: the seven stand-in
cards on a made-up fixed list, two more (a cooler's outlet temperature, a heater's
pressure drop) for stage 2 to find, SI-10, which the loader refuses (its list is not on
the fixed list), and SI-11, which the loader drops (it stands in the file of rules left
out). They name no process, no product and no species, and no book."""


def write_fixture_files(folder: Path | str, cards: Sequence[Card] = FIXTURE_CARDS) -> tuple[Path, Path, Path]:
    """Write made-up card, source and left-out files into ``folder`` (for tests and the
    self-check): the fixed list holds one made-up list; the left-out file holds rule 11 of
    it. Returns the three paths, in the order of :func:`load_cards`."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    paths = (folder / CARDS_CSV.name, folder / SOURCES_CSV.name, folder / LEFT_OUT_CSV.name)

    def write(path: Path, columns: Sequence[str], rows: Iterable[Sequence[Any]]) -> None:
        with open(path, "w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle, lineterminator="\n")
            writer.writerow(columns)
            writer.writerows(["" if value is None else value for value in row] for row in rows)

    write(paths[0], CARD_COLUMNS, ([getattr(card, name) for name in CARD_COLUMNS] for card in cards))
    write(paths[1], SOURCE_COLUMNS, [(STAND_IN_SOURCE, STAND_IN_PREFIX, 11, 9, 1, "made up for tests")])
    write(paths[2], LEFT_OUT_COLUMNS, [(STAND_IN_SOURCE, f"{STAND_IN_PREFIX} rule 11", "not a rule for design")])
    return paths


# -- the guard, the one call and its deadline (section 3, item 5) ------------------------------

LIVE_ENV = "S2S_OPTIM_LIVE_LLM"
"""The environment flag that a live call needs besides the context's live flag (the
harness's own)."""


def live_problem(ctx: Any) -> str | None:
    """Why the fork's embedder may not be called for ``ctx``, or None: a live embedding call
    needs what a live agent call needs (no pytest, ``ctx.live``, ``S2S_OPTIM_LIVE_LLM=1``)."""
    if "PYTEST_CURRENT_TEST" in os.environ:
        return "no live embedding call under pytest"
    if not getattr(ctx, "live", False):
        return "no live embedding call: the context is not live"
    if os.environ.get(LIVE_ENV, "").strip() != "1":
        return f"no live embedding call: {LIVE_ENV} is not 1"
    return None


def deadline_for(texts: int) -> float:
    """The one deadline of an agent call's embedding call that sends ``texts`` texts."""
    return EMBED_DEADLINE_S * max(1, math.ceil(texts / EMBED_BATCH))


def _run_with_deadline(fn: Callable[[], Any], deadline_s: float) -> tuple[str, Any]:
    """Run ``fn`` in a daemon thread, as the harness runs a model call: ("ok", result),
    ("error", exception) or ("deadline", None). A thread past its deadline is left to end
    on its own; its result is never read."""
    box: dict[str, Any] = {}
    done = threading.Event()

    def target() -> None:
        try:
            box["result"] = fn()
        except BaseException as error:  # every exception of the call is a failure of it
            box["error"] = error
        finally:
            done.set()

    threading.Thread(target=target, name="optim-handbook-embed", daemon=True).start()
    if not done.wait(max(0.0, float(deadline_s))):
        return "deadline", None
    if "error" in box:
        return "error", box["error"]
    return "ok", box.get("result")


def _checked_vectors(value: Any, count: int) -> tuple[list[list[float]] | None, str | None]:
    """The embedder's answer as ``count`` vectors of one length of finite numbers, each
    kept to :data:`VECTOR_DECIMALS`; or the problem."""
    try:
        vectors = [[float(x) for x in vector] for vector in value]
    except (TypeError, ValueError, OverflowError):
        return None, "the embedder returned no list of lists of numbers"
    if len(vectors) != count:
        return None, f"the embedder returned {len(vectors)} vectors for {count} texts"
    if not vectors[0] or any(len(vector) != len(vectors[0]) for vector in vectors):
        return None, "the embedder returned vectors of different lengths"
    if not all(math.isfinite(x) for vector in vectors for x in vector):
        return None, "the embedder returned a number that is not finite"
    return [[round(x, VECTOR_DECIMALS) for x in vector] for vector in vectors], None


def nearest_cards(
    cards: Sequence[Card],
    card_vectors: Mapping[str, Sequence[float]],
    query_vector: Sequence[float],
    skip: Iterable[str],
    k: int | None = None,
) -> tuple[tuple[Card, float], ...]:
    """Stage 2 for one query: the ``k`` (:data:`K_NEAREST`) cards not in ``skip`` with the
    highest cosine similarity to ``query_vector``, each with its score
    (:data:`SCORE_DECIMALS`), ties by ``card_id``. ``ValueError`` when the vectors are not of
    one length."""
    import numpy as np  # the fork's dependency; imported only when stage 2 runs

    k = K_NEAREST if k is None else k
    skipped = set(skip)
    pool = [card for card in cards if card.card_id not in skipped]
    if not pool or k <= 0:
        return ()
    matrix = np.asarray([card_vectors[card.card_id] for card in pool], dtype=float)
    query = np.asarray(query_vector, dtype=float)
    if matrix.ndim != 2 or query.shape != (matrix.shape[1],):
        raise ValueError("the card vectors and the query vector are not of one length")
    norms = np.linalg.norm(matrix, axis=1)
    norms[norms == 0] = 1.0
    query_norm = float(np.linalg.norm(query)) or 1.0
    scores = (matrix / norms[:, None]) @ (query / query_norm)
    ranked = sorted(
        ((round(float(score), SCORE_DECIMALS), card) for card, score in zip(pool, scores)),
        key=lambda pair: (-pair[0], pair[1].card_id),
    )
    return tuple((card, score) for score, card in ranked[:k])


# -- the run's files: the vector cache and the log (section 3, items 6 and 7) -----------------

VECTOR_KEYS = ("card_file_sha256", "embedding_model", "text_form", "card_vectors", "query_vectors")
"""The keys of the vector cache, in this order: no card text, and no key named
``format``, ``call_id`` or ``source``. ``card_vectors`` are keyed by :func:`text_key` of
the text embedded for each card (so a change of that text, a topic's meaning included,
embeds the card again); ``query_vectors`` by the query's text, which is built from closed
fields."""

MAX_REFUSED_LINES = 50
"""The most entries of ``cards_refused_lines`` that one log line writes: the file name
and the line number of each refused card or line of the fixed list
(:attr:`Loaded.refused_lines`, with no value of the file), the first this many;
``cards_refused`` counts them all."""

LOG_FIELDS = (
    "seq",
    "time_utc",
    "agent",
    "query_index",
    "queries_in_call",
    "unit_kind",
    "hysys_type",
    "decision",
    "match_unit_kind",
    "match_topic",
    "problem",
    "returned",
    "cut",
    "cards_for_query",
    "cards_for_call",
    "k",
    "max_cards_per_decision",
    "max_cards_per_call",
    "over_cap",
    "mode",
    "embedding_model",
    "deadline_s",
    "latency_s",
    "error",
    "error_class",
    "embedded_texts",
    "card_file_sha256",
    "card_file_error",
    "cards_refused",
    "cards_refused_lines",
)
"""The fields of one line of the log, in this order: ``seq``; the time; the agent; the
query's index in its agent call and the number of queries of the call; the query's three
fields (each written only when it is a value of a closed list, else null:
:func:`logged_query_fields`); the unit kind and the topic it looked under; the problem
that kept it from any card (a fixed text); the cards returned and shown, each
``card_id``, ``stage``, ``score``, ``source`` and ``locator`` (the book and the locator
stay in the card file and in the log, never in a prompt: the page, section 3, items 7
and 9); the ids cut by the call's cap (stage-2 cards only); the number of cards shown for
the query and in the call; beside them the
settings ``k`` and the two caps (amendment 121, section 4, item 5), and ``over_cap``, true
when exact cards alone pass a cap and are all shown (:func:`over_caps`); ``mode``; the
embedding model; the
embedding call's deadline and latency in seconds (null when no call was made) and its
error (or why no call ran); the class of the error when the tool itself failed
(``error_class``, the harness's name for it; null otherwise); the number of texts the call
embedded; the card file's SHA-256; the card file's error; the number of cards and lines
the loader refused (``cards_refused``) and the file name and the line number of each
refused card or line of the fixed list, the first :data:`MAX_REFUSED_LINES` of them, with
no value of the file (``cards_refused_lines``; the loader's reasons stay for the
self-check). A line lists what its own query returned: a card that another query of the
call returned exact stands in the retrieval as exact (under that query), so a count of the
stages counts each card once per call, at its stage in the retrieval's ``cards``."""

_FILE_LOCK = threading.Lock()
"""Held while the tool reads or writes the log or the vector cache of a run folder."""


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _short(text: str) -> str:
    """An error text, cut short and without anything shaped like a key (the harness's
    ``redact``)."""
    try:
        from sketch2sim.optim.agents._harness import redact  # noqa: PLC0415
    except Exception:  # the harness not importable: cut it short at least
        return str(text)[:500]
    return redact(str(text))


def _warn(text: str) -> None:
    print(f"handbook: {text}", file=sys.stderr)


def read_vectors(path: Path, card_file_sha256: str | None, model: str) -> tuple[dict[str, list[float]], dict[str, list[float]]]:
    """The card vectors (by :func:`text_key`) and the query vectors (by text) of a run's
    cache, when it was written for this card file, this model and this text form; else two
    empty maps (also for a file that cannot be read or parsed)."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError):
        return {}, {}
    if (
        not isinstance(data, dict)
        or data.get("card_file_sha256") != card_file_sha256
        or data.get("embedding_model") != model
        or data.get("text_form") != TEXT_FORM
    ):
        return {}, {}

    def kept(value: Any) -> dict[str, list[float]]:
        if not isinstance(value, dict):
            return {}
        return {
            key: vector
            for key, vector in value.items()
            if isinstance(vector, list)
            and vector
            and all(isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) for x in vector)
        }

    return kept(data.get("card_vectors")), kept(data.get("query_vectors"))


def write_vectors(
    path: Path,
    card_file_sha256: str | None,
    model: str,
    card_vectors: Mapping[str, Sequence[float]],
    query_vectors: Mapping[str, Sequence[float]],
) -> None:
    """Write the run's vector cache whole (a temporary file, then a rename; the temporary
    file is removed when either step fails)."""
    path = Path(path)
    payload = dict(
        zip(
            VECTOR_KEYS,
            (card_file_sha256, model, TEXT_FORM, dict(card_vectors), dict(query_vectors)),
        )
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(f".{path.name}.{secrets.token_hex(4)}.tmp")
    try:
        temp.write_text(json.dumps(payload, separators=(",", ":")) + "\n", encoding="utf-8")
        os.replace(temp, path)
    except BaseException:
        try:
            temp.unlink()
        except OSError:
            pass
        raise


def next_seq(path: Path) -> int:
    """One more than the highest ``seq`` of the log at ``path`` (1 for a new log). A line
    that cannot be read (torn by a write cut short, or not JSON) is passed over."""
    last = 0
    try:
        with open(path, encoding="utf-8", errors="replace") as handle:
            for line in handle:
                try:
                    item = json.loads(line)
                except (ValueError, RecursionError):
                    continue
                seq = item.get("seq") if isinstance(item, dict) else None
                if isinstance(seq, int) and not isinstance(seq, bool):
                    last = max(last, seq)
    except FileNotFoundError:
        pass
    return last + 1


def _ends_open(path: Path) -> bool:
    """Whether the file at ``path`` ends without a line break (its last line was torn by a
    write cut short); False for a missing or empty file."""
    try:
        with open(path, "rb") as handle:
            handle.seek(0, os.SEEK_END)
            if handle.tell() == 0:
                return False
            handle.seek(-1, os.SEEK_END)
            return handle.read(1) != b"\n"
    except FileNotFoundError:
        return False


def logged_query_fields(agent: Any, query: Any) -> dict[str, str | None]:
    """The query's three fields for the log, each only when it is a value of a closed list:
    the unit kind on :data:`UNIT_KINDS`, the HYSYS type in :data:`LOGGED_TYPES`, the
    decision in the table of ``agent``; else null. So no free text reaches the log, even
    one shaped as an identifier (a component's or a stream's name)."""
    values = tuple(query) if isinstance(query, (tuple, list)) and len(query) == 3 else (None, None, None)
    unit_kind, hysys_type, decision = (value if isinstance(value, str) else None for value in values)
    table = TABLES.get(agent) if isinstance(agent, str) else None
    return {
        "unit_kind": unit_kind if unit_kind in UNIT_KINDS else None,
        "hysys_type": hysys_type if hysys_type in LOGGED_TYPES else None,
        "decision": decision if table is not None and decision in table else None,
    }


# -- the tool ----------------------------------------------------------------------------------


@dataclass(frozen=True)
class StageTwo:
    """What stage 2 gave for one agent call: ``mode``, the model, the call's deadline, its
    latency and its error (or why no call ran), the number of texts embedded, and the
    nearest cards with their scores per query index."""

    mode: str = EXACT_ONLY
    model: str | None = None
    deadline_s: float | None = None
    latency_s: float | None = None
    error: str | None = None
    embedded: int = 0
    nearest: Mapping[int, tuple[tuple[Card, float], ...]] = field(default_factory=dict)


class HandbookTool:
    """The retrieval tool: a callable with the signature of :func:`retrieve`.

    What a test replaces is a keyword: the three files (default: the commit's); the
    embedder, called as ``embedder(texts, model)`` (default: the fork's ``embed_texts``
    behind :func:`live_problem`; an injected embedder is a stand-in and has no guard); the
    model's name (default: ``config.EMBEDDING_MODEL`` as resolved at the call; an injected
    embedder without a name is ``stand-in``); the pin keeper, called as
    ``pin_keeper(log_dir, model)`` before stage 2 (default: the harness's
    ``keep_embedding_pin``; without it stage 2 does not run); and the clock."""

    def __init__(
        self,
        *,
        cards_csv: Path | str | None = None,
        sources_csv: Path | str | None = None,
        left_out_csv: Path | str | None = None,
        embedder: Callable[[list[str], str], Any] | None = None,
        model: str | None = None,
        pin_keeper: Callable[[Path, str], Any] | None = None,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.cards_csv = cards_csv
        self.sources_csv = sources_csv
        self.left_out_csv = left_out_csv
        self.embedder = embedder
        self.model = model
        self.pin_keeper = pin_keeper
        self.clock = clock

    def __call__(self, ctx: Any, agent: str, queries: Sequence[Any]) -> Retrieval:
        given: tuple[Any, ...] = ()
        box: dict[str, Loaded] = {}  # the card file as this call loaded it, for the failure branch
        try:
            given = tuple(queries)
            return self._retrieve(ctx, agent, given, box)
        except Exception as error:  # a retrieval never fails a run
            return self._failed(ctx, agent, given, error, box.get("loaded"))

    def _failed(
        self, ctx: Any, agent: str, queries: tuple[Any, ...], error: Exception, loaded: Loaded | None = None
    ) -> Retrieval:
        """The retrieval after an unexpected error of the tool: no card, ``exact_only``, a
        record that names the error's class (``error_class``, the harness's name for it)
        and keeps the SHA-256 of the card file that this call had loaded (``loaded``; the
        file is not read again, so a run's record shows which card file was in force; None
        when the call failed before the load or in it), a line on stderr, and one log line
        per query, each with ``error_class``, where the log can be written."""
        name = type(error).__name__
        try:
            detail = _short(f"{name}: {error}")
        except Exception:  # an error that cannot be printed: its class alone
            detail = name
        try:
            _warn(f"the retrieval failed ({detail}); no card is shown")
        except Exception:  # stderr itself failed: the record and the log stand
            pass
        loaded = loaded if loaded is not None else Loaded((), None)
        returned = [Returned(Resolved(None, None, TOOL_FAILED), ()) for _ in queries]
        retrieval, cut = assemble(
            returned, mode=EXACT_ONLY, seqs=(), card_file_sha256=loaded.sha256, embedding_model=None
        )
        seqs: tuple[int, ...] = ()
        try:
            log_dir = getattr(ctx, "log_dir", None)
            log_dir = Path(log_dir) if isinstance(log_dir, (str, os.PathLike)) else None
            two = StageTwo(error=_short(f"the tool failed: {name}"))
            seqs = self._log(log_dir, agent, queries, returned, cut, 0, two, loaded, error_class=name)
        except Exception:  # the log is best effort here: the stderr line stands
            seqs = ()
        return replace(retrieval, seqs=seqs, record={**retrieval.record, "seqs": list(seqs), "error_class": name})

    def load(self) -> Loaded:
        return load_cards(self.cards_csv, self.sources_csv, self.left_out_csv)

    def _retrieve(
        self, ctx: Any, agent: str, queries: tuple[Any, ...], box: dict[str, Loaded] | None = None
    ) -> Retrieval:
        log_dir = getattr(ctx, "log_dir", None)
        log_dir = Path(log_dir) if isinstance(log_dir, (str, os.PathLike)) else None
        resolved = [resolve(agent, query) for query in queries]
        loaded = self.load()
        if box is not None:
            box["loaded"] = loaded
        if loaded.error or loaded.problems:
            where = ", ".join(loaded.refused_lines[:MAX_REFUSED_LINES])
            _warn(
                f"the card file: {loaded.error or 'loaded'}; {len(loaded.problems)} card(s) or line(s) refused"
                + (f" ({where})" if where else "")
                + ("; no card is shown (the log names why)" if loaded.error
                   else "; a refused card is shown to no agent (the log names each)")
            )
        matched: list[list[Card]] = []
        for item in resolved:
            matched.append(
                [] if item.problem is not None
                else exact_matches(loaded.cards, item.unit_kind, item.topic, item.leave_out)
            )
        wanted = [index for index, item in enumerate(resolved) if item.problem is None]
        two = StageTwo()
        if loaded.cards and wanted:
            two = self._stage_two(ctx, log_dir, loaded, queries, resolved, matched, wanted)
        returned = [
            Returned(
                item,
                tuple((card, STAGE_EXACT, None) for card in matched[index])
                + tuple((card, STAGE_NEAREST, score) for card, score in two.nearest.get(index, ())),
            )
            for index, item in enumerate(resolved)
        ]
        retrieval, cut = assemble(
            returned,
            mode=two.mode,
            seqs=(),
            card_file_sha256=loaded.sha256,
            embedding_model=two.model,
        )
        seqs = self._log(log_dir, agent, queries, returned, cut, len(retrieval.ids), two, loaded)
        return replace(retrieval, seqs=seqs, record={**retrieval.record, "seqs": list(seqs)})

    def _model(self) -> str:
        if self.model is not None:
            return str(self.model)
        if self.embedder is not None:
            return "stand-in"
        from sketch2sim import config  # noqa: PLC0415 - the fork's configuration, at the call

        return str(config.EMBEDDING_MODEL)

    def _keep_pin(self, log_dir: Path, model: str) -> None:
        keeper = self.pin_keeper
        if keeper is None:
            try:
                from sketch2sim.optim.agents._harness import keep_embedding_pin  # noqa: PLC0415
            except ImportError as error:
                raise RuntimeError("the harness has no keep_embedding_pin in this build") from error
            keeper = keep_embedding_pin
        keeper(log_dir, model)

    def _stage_two(
        self,
        ctx: Any,
        log_dir: Path | None,
        loaded: Loaded,
        queries: tuple[Any, ...],
        resolved: list[Resolved],
        matched: list[list[Card]],
        wanted: list[int],
    ) -> StageTwo:
        """Stage 2 for the queries ``wanted``. Any exception in it (an import, the cache, the
        vectors, the scores) ends the agent call ``exact_only``, and its log lines name the
        error: the exact cards are still shown."""
        try:
            return self._stage_two_run(ctx, log_dir, loaded, queries, resolved, matched, wanted)
        except Exception as error:
            return StageTwo(error=_short(f"stage 2 failed: {type(error).__name__}: {error}"))

    def _stage_two_run(
        self,
        ctx: Any,
        log_dir: Path | None,
        loaded: Loaded,
        queries: tuple[Any, ...],
        resolved: list[Resolved],
        matched: list[list[Card]],
        wanted: list[int],
    ) -> StageTwo:
        embedder = self.embedder
        if embedder is None:
            problem = live_problem(ctx)
            if problem is not None:
                return StageTwo(error=problem)
            from sketch2sim import llm  # noqa: PLC0415 - the fork's call, only when live

            embedder = llm.embed_texts
        if log_dir is None:
            return StageTwo(error="the context names no log folder: no pin, no cache, no embedding call")
        model = self._model()
        try:
            self._keep_pin(log_dir, model)
        except Exception as error:
            return StageTwo(model=model, error=_short(f"the embedding pin: {type(error).__name__}: {error}"))
        texts_of = {index: query_embed_text(resolved[index], queries[index][2]) for index in wanted}
        card_texts = {card.card_id: card_embed_text(card) for card in loaded.cards}
        key_of = {card_id: text_key(text) for card_id, text in card_texts.items()}
        with _FILE_LOCK:
            card_vectors, query_vectors = read_vectors(log_dir / VECTORS_FILE, loaded.sha256, model)
        need_cards = [card for card in loaded.cards if key_of[card.card_id] not in card_vectors]
        need_queries = [text for text in dict.fromkeys(texts_of.values()) if text not in query_vectors]
        texts = [card_texts[card.card_id] for card in need_cards] + need_queries
        latency = deadline = None
        if texts:
            deadline = deadline_for(len(texts))
            started = self.clock()
            status, value = _run_with_deadline(lambda: embedder(list(texts), model), deadline)
            latency = round(self.clock() - started, 3)
            failed = StageTwo(model=model, deadline_s=deadline, latency_s=latency, embedded=len(texts))
            if status == "deadline":
                return replace(failed, error=f"deadline: no vectors within {deadline:g} s")
            if status == "error":
                return replace(failed, error=_short(f"{type(value).__name__}: {value}"))
            vectors, problem = _checked_vectors(value, len(texts))
            if vectors is None:
                return replace(failed, error=problem)
            card_vectors.update(zip((key_of[card.card_id] for card in need_cards), vectors))
            query_vectors.update(zip(need_queries, vectors[len(need_cards):]))
            try:
                with _FILE_LOCK:
                    # Read again and merge under the lock, so that two agent calls that
                    # embedded at the same time keep each other's vectors.
                    on_disk_cards, on_disk_queries = read_vectors(log_dir / VECTORS_FILE, loaded.sha256, model)
                    merged_cards = {**on_disk_cards, **card_vectors}
                    write_vectors(
                        log_dir / VECTORS_FILE,
                        loaded.sha256,
                        model,
                        {key_of[card.card_id]: merged_cards[key_of[card.card_id]] for card in loaded.cards},
                        {**on_disk_queries, **query_vectors},
                    )
            except OSError as error:
                _warn(f"the vector cache was not written ({type(error).__name__}); the retrieval goes on")
        by_id = {card.card_id: card_vectors[key_of[card.card_id]] for card in loaded.cards}
        try:
            nearest = {
                index: nearest_cards(
                    loaded.cards,
                    by_id,
                    query_vectors[texts_of[index]],
                    (card.card_id for card in matched[index]),
                    k=nearest_budget(len(matched[index])),
                )
                for index in wanted
            }
        except ValueError as error:
            return StageTwo(
                model=model, deadline_s=deadline, latency_s=latency, embedded=len(texts), error=_short(str(error))
            )
        return StageTwo(
            mode=EMBEDDING, model=model, deadline_s=deadline, latency_s=latency, embedded=len(texts), nearest=nearest
        )

    def _log(
        self,
        log_dir: Path | None,
        agent: str,
        queries: tuple[Any, ...],
        returned: list[Returned],
        cut: list[list[str]],
        shown_in_call: int,
        two: StageTwo,
        loaded: Loaded,
        error_class: str | None = None,
    ) -> tuple[int, ...]:
        """One line per query in the run's log; the ``seq`` numbers written (none when the
        context names no log folder or the log cannot be written). Each line is JSON in
        ASCII (``ensure_ascii``), so that a strict UTF-8 reader reads every line, and a line
        cut short never ends inside a character."""
        if log_dir is None or not queries:
            return ()
        now = _utc_now()
        over = over_caps(returned)
        lines = []
        for index, (query, item) in enumerate(zip(queries, returned)):
            gone = set(cut[index])
            shown = [
                {
                    "card_id": card.card_id,
                    "stage": stage,
                    "score": score,
                    "source": card.source,
                    "locator": card.locator,
                }
                for card, stage, score in item.cards
                if card.card_id not in gone
            ]
            lines.append(
                {
                    "time_utc": now,
                    "agent": agent if isinstance(agent, str) and agent in AGENTS else None,
                    "query_index": index,
                    "queries_in_call": len(queries),
                    **logged_query_fields(agent, query),
                    "match_unit_kind": item.resolved.unit_kind,
                    "match_topic": item.resolved.topic,
                    "problem": item.resolved.problem,
                    "returned": shown,
                    "cut": list(cut[index]),
                    "cards_for_query": len(shown),
                    "cards_for_call": shown_in_call,
                    "k": K_NEAREST,
                    "max_cards_per_decision": MAX_CARDS_PER_DECISION,
                    "max_cards_per_call": MAX_CARDS_PER_CALL,
                    "over_cap": over[index],
                    "mode": two.mode,
                    "embedding_model": two.model,
                    "deadline_s": two.deadline_s,
                    "latency_s": two.latency_s,
                    "error": two.error,
                    "error_class": error_class,
                    "embedded_texts": two.embedded,
                    "card_file_sha256": loaded.sha256,
                    "card_file_error": loaded.error,
                    "cards_refused": len(loaded.problems),
                    "cards_refused_lines": list(loaded.refused_lines)[:MAX_REFUSED_LINES],
                }
            )
        path = log_dir / LOG_FILE
        try:
            with _FILE_LOCK:
                first = next_seq(path)
                torn = _ends_open(path)
                path.parent.mkdir(parents=True, exist_ok=True)
                with open(path, "a", encoding="utf-8", newline="\n") as handle:
                    if torn:  # a line cut short stays a line of its own, passed over by next_seq
                        handle.write("\n")
                    for offset, line in enumerate(lines):
                        handle.write(json.dumps({"seq": first + offset, **line}, ensure_ascii=True) + "\n")
        except (OSError, ValueError) as error:
            _warn(f"the log was not written ({type(error).__name__}); the retrieval goes on")
            return ()
        return tuple(range(first, first + len(lines)))


# -- the entry point ---------------------------------------------------------------------------


def retrieve(ctx: Any, agent: str, queries: Sequence[Any]) -> Retrieval:
    """THE ENTRY POINT of a wired agent whose ``ctx.cards`` names it and whose
    ``ctx.handbook`` is None: the cards of the commit's card file that fit ``queries``,
    with stage 2 when the call is live (:class:`HandbookTool` with its defaults).

    It never raises and never refuses an answer: whatever fails, it returns a retrieval
    (``exact_only`` after any failure of the embedding call; no card when the card file is
    missing or refused), and the log in ``ctx.log_dir`` names the error."""
    return HandbookTool()(ctx, agent, queries)


# -- what each wired agent calls (K-S1's row, task 3; the page, section 5) --------------------
#
# Every wired call site calls the harness's cards_on and retrieve_cards (B-S2's hook) and,
# inside its own try, only the pure helpers of this module named in the module's docstring
# (the page, section 3, item 11, as amendment 126 words it); the harness's failed_retrieval
# is the one failure record, and this module adds no failure record of its own. AgentCards
# and the four functions below (basis_cards, a1_cards, reviewer_cards, builder_cards) are
# used by the self-check only; no call site uses them. They build each agent's queries,
# call retrieve_cards, and shape what comes back (a retrieval, or the harness's failed
# retrieval): the block, the ids for the field cards, the record and the inputs. They catch
# nothing: a retrieval of another shape makes them raise, as the page leaves it to a call
# site's own try.


@dataclass(frozen=True)
class AgentCards:
    """What the self-check reads of one agent call with its cards on. Used by the self-check
    only; no call site uses it (the page, section 3, item 11, as amendment 126 words it).

    - ``block``: the card block for the user prompt; "" when no card is shown (the prompt
      is then today's);
    - ``ids``: the ids the model may name, the enum of its field ``cards``; empty: the field
      is left out and the schema is today's (amendment 121, section 4, item 2; :meth:`schema`);
    - ``fields``: the ids per field where the agent has more than one field ``cards`` (the
      basis agent: ``package`` and ``column``) or a block of part of its ids (A1:
      ``related``, the ids of its block of related cards);
    - ``numbers``: the finite numbers of the cards' fields ``low``, ``high`` and
      ``typical`` in the block, each once, in the block's order: the self-check's view of
      the block's numbers. The reviewer counts more: every number of its shown prompt
      fields, a card's text included (``reviewer.known_numbers`` over
      ``ReviewInputs.shown()``);
    - ``record``: the mapping for ``run_agent``'s ``retrievals``: the retrieval's ``record``
      (the ``seq`` values and the ids shown, the mode, the card file's SHA-256, the
      embedding model); after a failure, the record of the harness's failed retrieval;
    - ``inputs``: the two keys for the ``inputs`` of the agent's output (:func:`inputs_of`;
      both None after a failure);
    - ``retrieval``: what ``retrieve_cards`` returned (a :class:`Retrieval`, or the
      harness's failed retrieval); ``error``: the error's class after a failure, else None."""

    agent: str
    block: str
    ids: tuple[str, ...]
    fields: Mapping[str, tuple[str, ...]]
    numbers: tuple[float, ...]
    record: dict[str, Any]
    inputs: dict[str, Any]
    retrieval: Any = None
    error: str | None = None

    def schema(self, name: str | None = None) -> dict[str, Any] | None:
        """The fragment of a field ``cards`` (:func:`cards_schema`) over :attr:`ids`, or over
        the ids of the field ``name`` of :attr:`fields`; None when there is no id (leave the
        field out)."""
        return cards_schema(self.ids if name is None else self.fields.get(name, ()))


def agent_on(ctx: Any, agent: str) -> bool:
    """Whether the context's switch (``ctx.cards``) names ``agent``, one of :data:`AGENTS`."""
    names = getattr(ctx, "cards", None) or frozenset()
    return agent in AGENTS and agent in names


def harness_retrieve_cards() -> Callable[..., Any] | None:
    """The harness's ``retrieve_cards`` (B-S2's hook, in every build that holds this
    module's contract), or None in a tree without it (where no context has a switch)."""
    try:
        from sketch2sim.optim.agents._harness import retrieve_cards  # noqa: PLC0415
    except ImportError:
        return None
    return retrieve_cards


def error_of(retrieval: Any) -> str | None:
    """The error's class that the harness's failed retrieval names (its ``error``, or its
    record's ``error_class`` or ``error``), or None for a retrieval."""
    error = getattr(retrieval, "error", None)
    if isinstance(error, str):
        return error
    record = getattr(retrieval, "record", None)
    if isinstance(record, Mapping):
        for key in ("error_class", "error"):
            if isinstance(record.get(key), str):
                return record[key]
    return None


def card_numbers(cards: Iterable[Mapping[str, Any]]) -> tuple[float, ...]:
    """The finite numbers (``low``, ``high``, ``typical``) of ``cards``, each once, in order."""
    out: dict[float, None] = {}
    for card in cards:
        for name in ("low", "high", "typical"):
            value = card.get(name)
            if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value):
                out.setdefault(float(value), None)
    return tuple(out)


Shape = Callable[[Any], tuple[str, tuple[str, ...], Mapping[str, tuple[str, ...]], tuple[str, ...]]]


def _agent_cards(
    ctx: Any,
    agent: str,
    prepare: Callable[[], tuple[Sequence[CardQuery], Shape]],
) -> AgentCards | None:
    """None when ``agent`` is off (nothing is called, and the arguments are not read), or in
    a tree without the harness's ``retrieve_cards``. Else ``prepare()`` gives the queries and
    ``shape``, and what ``retrieve_cards`` returns (a retrieval, or the harness's failed
    retrieval) is shaped for the call site: the block, the ids, the fields and the ids of the
    block. It catches nothing itself: ``retrieve_cards`` catches every exception of the
    import and of the retrieval, and an exception of the arguments or of the shaping, which
    can only come when the agent is on, is the call site's own try's (the page, section 3,
    item 11)."""
    if not agent_on(ctx, agent):
        return None
    retrieve_cards = harness_retrieve_cards()
    if retrieve_cards is None:
        return None
    queries, shape = prepare()
    got = retrieve_cards(ctx, agent, list(queries))
    if got is None:
        return None
    block, ids, fields, in_block = shape(got)
    kept = set(in_block)
    return AgentCards(
        agent=agent,
        block=str(block),
        ids=tuple(ids),
        fields=MappingProxyType({name: tuple(value) for name, value in fields.items()}),
        numbers=card_numbers(card for card in got.cards if card.get("card_id") in kept),
        record=dict(got.record),
        inputs=inputs_of(got),
        retrieval=got,
        error=error_of(got),
    )


def basis_cards(
    ctx: Any, *, package: bool, stages: bool, feed_stage: bool, column_type: str | None
) -> AgentCards | None:
    """Used by the self-check only; no call site uses it. Step 1 (the basis agent): the
    queries of the parts that are asked
    (:func:`basis_queries`; ``package=asks.package``, ``stages=asks.stages``,
    ``feed_stage=asks.feed_stage``, ``column_type`` the HYSYS type of the asked column).
    ``fields["package"]``: the ids for ``package.cards``; ``fields["column"]``: the ids for
    the one ``column.cards`` over ``stage_count`` and ``feed_stage`` together; each field is
    left out when its ids are empty (``schema("package")``, ``schema("column")``)."""

    def prepare():
        queries = basis_queries(package=package, stages=stages, feed_stage=feed_stage, column_type=column_type)

        def shape(got: Any):
            package_at = [i for i, query in enumerate(queries) if query.decision == "property_package"]
            column_at = [i for i, query in enumerate(queries) if query.decision in ("stage_count", "feed_stage")]
            fields = {"package": ids_for(got, package_at), "column": ids_for(got, column_at)}
            return got.block, got.ids, fields, got.ids

        return queries, shape

    return _agent_cards(ctx, "basis", prepare)


def reviewer_cards(ctx: Any, hysys_types: Iterable[str]) -> AgentCards | None:
    """Used by the self-check only; no call site uses it. Step 3 (the reviewer): one query
    per unit kind of the case, with the decision
    ``review`` (:func:`reviewer_queries`; ``hysys_types``: the HYSYS types of the
    ``structure_operations`` of the D0 record that ``acceptance.json`` hashes; amendment
    121, section 4, item 6). ``ids``: the enum of a remark's ``cards``; ``numbers``: the
    numbers of the cards' fields, the self-check's view (the reviewer counts every number
    of its shown prompt fields, a card's text included: :class:`AgentCards`)."""
    return _agent_cards(ctx, "reviewer", lambda: (reviewer_queries(hysys_types), _all_cards))


def a1_cards(
    ctx: Any, slots: Iterable[tuple[str | None, str | None, str]], shown_rows: Iterable[str]
) -> AgentCards | None:
    """Used by the self-check only; no call site uses it. Step 2 (A1): one query per pair of
    unit kind and slot that A1 forms (:func:`a1_queries`;
    ``slots``: (unit kind, HYSYS type, slot name) per slot); ``shown_rows``: the ids of the
    handbook rows already shown, which stay as they are. ``block``: the tool's other cards,
    listed apart under :data:`RELATED_HEADING` (:func:`block_without`); ``ids``: every id
    the tool returned, all of them in the prompt (as a row or in the block), the enum of a
    variable's ``cards``; ``fields["related"]``: the ids of the block."""

    def prepare():
        queries = a1_queries(slots)
        rows = tuple(shown_rows)

        def shape(got: Any):
            block, related = block_without(got, rows)
            return block, got.ids, {"related": related}, related

        return queries, shape

    return _agent_cards(ctx, "a1", prepare)


def builder_cards(ctx: Any, instances: Iterable[tuple[str, str]]) -> AgentCards | None:
    """Used by the self-check only; no call site uses it. Step 4 (the builder, round 0): one
    query per slot instance that the filler fills
    (:func:`builder_queries`; ``instances``: (HYSYS type, slot name) per instance, the type
    ``feed`` for a feed stream's slots). ``ids``: the enum of each proposal's ``cards``."""
    return _agent_cards(ctx, "builder", lambda: (builder_queries(instances), _all_cards))


def _all_cards(got: Any) -> tuple[str, tuple[str, ...], Mapping[str, tuple[str, ...]], tuple[str, ...]]:
    """The shape of an agent with one block of every card shown and one field ``cards``."""
    return got.block, got.ids, {}, got.ids


def _plain(value: Any) -> Any:
    """A deep copy of a schema as plain dicts and lists (a mapping of any kind, a list or a
    tuple); other values as they are."""
    if isinstance(value, Mapping):
        return {key: _plain(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_plain(item) for item in value]
    return value


def with_cards_field(schema: Mapping[str, Any], ids: Sequence[str]) -> dict[str, Any]:
    """A copy of an object schema with the field ``cards`` (:func:`cards_schema` of ``ids``)
    added to its ``properties`` and its ``required``, for a per-call copy of a strict schema;
    when ``ids`` is empty, a plain copy (amendment 121, section 4, item 2: a call that shows no card keeps
    today's schema). The given schema is never changed; any mapping is taken (a read-only
    ``MappingProxyType`` too), and the copy is plain dicts and lists."""
    out = _plain(schema)
    fragment = cards_schema(ids)
    if fragment is None:
        return out
    out["properties"] = {**out.get("properties", {}), "cards": fragment}
    required = [name for name in out.get("required", []) if name != "cards"]
    out["required"] = [*required, "cards"]
    return out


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
    """Check the tool without pytest, without any service and without starting anything:
    the closed lists against A1's ``KIND_OF_TYPE`` and the 27 rows, and the extra kind of
    the fork's air cooler; the tables against the lists and the agents' names; the topics
    that no wired agent decides, which the reviewer's ``review`` leaves out of stage 1
    (amendment 125, section 6); a stand-in
    retrieval for each agent; an exact card never cut; the margin check of the caps on
    made-up cards; what each wired agent calls, where the build has the harness's
    ``retrieve_cards``; the deadline's margin over the longest measured call; the commit's
    card file, when it is in the tree (each card refused, ``bound_per_decision`` and
    ``bound_per_call`` printed, and a FAIL when a cap is below three times its bound or
    :data:`MAX_LABEL_CHARS` below three times the longest label; the longest sentence); and
    the tool end to end over made-up files in a temporary folder
    with the stand-in embedder (stage 2 in one call, the log, the cache, the guard, a failed
    call, and the harness's pin where the build has it). Prints one line per check; returns
    the number of failures."""
    failures = 0

    def report(ok: bool, text: str) -> None:
        nonlocal failures
        failures += 0 if ok else 1
        out(("OK   " if ok else "FAIL ") + text)

    report(len(set(UNIT_KINDS)) == len(UNIT_KINDS), f"unit kinds are distinct ({len(UNIT_KINDS)})")
    report(all(FIELD_SHAPE.match(t) for t in TOPICS), f"topics are identifiers ({len(TOPICS)})")
    report(
        set(UNIT_KINDS) - {ANY} == set(TYPE_KIND.values()) | set(EXTRA_TYPE_KIND.values())
        and resolve("reviewer", (None, "aircoolerop", "review")) == Resolved("air_cooler", None, None, UNDECIDED_TOPICS)
        and reviewer_queries(["aircoolerop"]) == [CardQuery("air_cooler", "aircoolerop", "review")],
        "the unit kinds are those of TYPE_KIND and EXTRA_TYPE_KIND, and any; the fork's air cooler is of the kind air_cooler",
    )
    try:
        from sketch2sim.optim.agents import a1_variables  # noqa: PLC0415
    except Exception as error:  # the self-check names what it could not read
        report(False, f"A1's module not importable: {type(error).__name__}: {error}")
    else:
        report(dict(a1_variables.KIND_OF_TYPE) == dict(TYPE_KIND), "TYPE_KIND is a copy of A1's KIND_OF_TYPE")
        rows = a1_variables.load_handbook(a1_variables.HANDBOOK_CSV)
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
    (review,) = exact_returned(STAND_IN_CARDS, "reviewer", [("column", "distillation", REVIEW)])
    report(
        tuple(TOPICS)[-len(UNDECIDED_TOPICS):] == UNDECIDED_TOPICS
        and TABLES["reviewer"][REVIEW].leave_out == UNDECIDED_TOPICS
        and not [name for table in TABLES.values() for name, entry in table.items() if entry.topic in UNDECIDED_TOPICS]
        and [card.card_id for card, _, _ in review.cards] == ["SI-01", "SI-02", "SI-03", "SI-04", "SI-06"],
        f"no decision looks under {', '.join(UNDECIDED_TOPICS)}; the reviewer's review leaves them out of stage 1"
        " (amendment 125, section 6: the made-up sizing card SI-07 is not returned)",
    )
    missing = [name for name in A1_SLOT_NAMES if name not in TABLES["a1"]]
    report(not missing, f"A1's slot names are in its table {missing or ''}")
    try:
        from sketch2sim.optim.spec_loop import templates  # noqa: PLC0415 - B-S1's, not on every branch
    except Exception as error:
        out(f"SKIP the builder's template slots: spec_loop not importable here ({type(error).__name__})")
    else:
        names = sorted({slot.name for slots in templates.TEMPLATES.values() for slot in slots})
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
    c = {card.card_id: card for card in STAND_IN_CARDS}
    mixed, mixed_cut = assemble(
        [Returned(Resolved("column", None, None), ((c["SI-02"], STAGE_NEAREST, 0.1),)),
         Returned(Resolved("column", None, None), ((c["SI-02"], STAGE_EXACT, None), (c["SI-04"], STAGE_NEAREST, 0.9)))],
        mode=EMBEDDING, seqs=(1, 2), card_file_sha256="x", embedding_model="m", max_cards_per_call=1,
    )
    both, both_cut = assemble(
        [Returned(Resolved("column", None, None), ((c["SI-02"], STAGE_EXACT, None), (c["SI-03"], STAGE_EXACT, None)))],
        mode=EXACT_ONLY, seqs=(1,), card_file_sha256="x", embedding_model=None, max_cards_per_call=1,
    )
    report(
        mixed.ids == ("SI-02",)
        and (mixed.cards[0]["stage"], mixed.cards[0]["query"], mixed.cards[0]["score"]) == (STAGE_EXACT, 1, None)
        and mixed_cut == [[], ["SI-04"]]
        and both.ids == ("SI-02", "SI-03")
        and both_cut == [[]],
        "an exact card is never cut: shown as exact under its query; only stage-2 cards are cut; exact cards past the cap are all shown",
    )
    report(
        cap_bounds(FIXTURE_CARDS[:4]) == (4, 4)
        and len(cap_margin_problems(FIXTURE_CARDS[:4], per_decision=3, per_call=3)) == 2
        and not cap_margin_problems(FIXTURE_CARDS[:4])
        and label_margin_problem(FIXTURE_CARDS[:4], limit=3) is not None
        and label_margin_problem(FIXTURE_CARDS[:4]) is None,
        "the margin checks: four made-up cards fail them with both caps and the label limit at 3, and pass them at the set values",
    )
    blocks = longest_blocks(STAND_IN_CARDS)
    every = len(render_block([card.as_prompt() for card in STAND_IN_CARDS]))
    decided = len(render_block([card.as_prompt() for card in STAND_IN_CARDS if card.topic not in UNDECIDED_TOPICS]))
    report(
        blocks["reviewer"] == BlockSize(len(set(UNIT_KINDS) - {ANY}) + 1, decided, every, len(STAND_IN_CARDS))
        and all(0 < size.exact_chars <= size.most_chars <= every for size in blocks.values()),
        "the longest card block of one call: over the stand-in, the reviewer's widest call (one query per unit kind"
        " and one of no listed kind) shows by stage 1 every card of a decided topic, and with stage 2 every card",
    )
    _self_check_agents(report, out)
    report(
        EMBED_DEADLINE_S >= 3 * LONGEST_MEASURED_EMBED_S,
        f"the embedding deadline ({EMBED_DEADLINE_S:g} s per request) is at least three times the"
        f" longest measured call ({LONGEST_MEASURED_EMBED_S:g} s)",
    )
    if not CARDS_CSV.is_file():
        out(f"SKIP the commit's card file: {CARDS_CSV.name} is not in this tree (K-S2's files)")
    else:
        loaded = load_cards()
        report(
            loaded.error is None,
            f"the commit's card file loads: {len(loaded.cards)} cards (MAX_CARDS_IN_FILE {MAX_CARDS_IN_FILE}),"
            f" SHA-256 {loaded.sha256} {loaded.error or ''}".rstrip(),
        )
        for problem in loaded.problems:
            report(False, f"refused: {problem}")
        bound_per_decision, bound_per_call = cap_bounds(loaded.cards)
        out(
            f"     bound_per_decision {bound_per_decision}, bound_per_call {bound_per_call};"
            f" MAX_CARDS_PER_DECISION {MAX_CARDS_PER_DECISION}, MAX_CARDS_PER_CALL {MAX_CARDS_PER_CALL}"
        )
        margin = cap_margin_problems(loaded.cards)
        report(not margin, "the caps are at least three times the card file's bounds " + "; ".join(margin))
        label = label_margin_problem(loaded.cards)
        report(label is None, f"MAX_LABEL_CHARS ({MAX_LABEL_CHARS}) is at least three times the file's longest label {label or ''}".rstrip())
        blocks = longest_blocks(loaded.cards)
        out(
            "     the longest card block of one call (its widest call; characters, stage 1 alone"
            " / with stage 2 at most): "
            + "; ".join(
                f"{agent} ({size.queries} queries) {size.exact_chars} / {size.most_chars} ({size.most_ids} ids at most)"
                for agent, size in blocks.items()
            )
        )
        if loaded.cards:
            longest = max(len(card.text) for card in loaded.cards)
            out(
                f"     the longest sentence: {longest} characters (MAX_SENTENCE_CHARS {MAX_SENTENCE_CHARS});"
                f" cards per topic: {dict(Counter(c.topic for c in loaded.cards))}"
            )
    _self_check_tool(report, out)
    return failures


def _self_check_agents(report: Callable[[bool, str], None], out: Callable[[str], None]) -> None:
    """What each wired agent calls, over the stand-in: on, off (None, nothing called), and a
    retrieval that fails (the harness's failed retrieval: no block, no field, the error's
    class). Off runs everywhere; the rest only where the build has the harness's
    ``retrieve_cards``, through which the functions call."""
    import types  # noqa: PLC0415

    def context(*names: str, handbook: Callable[..., Any] | None = None) -> Any:
        return types.SimpleNamespace(log_dir=None, live=False, cards=frozenset(names), handbook=handbook or stand_in())

    off = context()
    report(
        basis_cards(off, package=True, stages=True, feed_stage=True, column_type="distillation") is None
        and reviewer_cards(off, ["distillation"]) is None
        and a1_cards(off, [("heater", "heaterop", "outlet_temperature")], []) is None
        and builder_cards(off, [("heaterop", "duty")]) is None
        and basis_cards(types.SimpleNamespace(log_dir=None), package=True, stages=False, feed_stage=False, column_type=None) is None
        and not off.handbook.calls,
        "an agent that is off gets None and nothing is called (a context without the switch too)",
    )
    if harness_retrieve_cards() is None:
        out("SKIP what each wired agent calls when on: the harness's retrieve_cards is not in this build (B-S2's hook)")
        return
    on = context(*AGENTS)
    basis = basis_cards(on, package=True, stages=True, feed_stage=True, column_type="distillation")
    report(
        basis is not None
        and dict(basis.fields) == {"package": ("SI-01",), "column": ("SI-02", "SI-03")}
        and basis.record["ids"] == ["SI-01", "SI-02", "SI-03"]
        and basis.schema("package") == cards_schema(["SI-01"])
        and basis.block.splitlines()[-1] == BLOCK_END,
        "basis_cards: the block, the ids of package.cards and of column.cards, the record",
    )
    reviewer = reviewer_cards(on, ["distillation", "distillation"])
    report(
        reviewer is not None
        and reviewer.ids == ("SI-01", "SI-02", "SI-03", "SI-04", "SI-06")
        and reviewer.numbers == (2.0, 0.4, 0.6, 1.1, 1.6, 10.0),
        "reviewer_cards: one query per unit kind, the ids and the cards' numbers",
    )
    a1 = a1_cards(on, [("heater", "heaterop", "outlet_temperature")], ["SI-05"])
    report(
        a1 is not None
        and a1.ids == ("SI-05", "SI-06")
        and a1.fields["related"] == ("SI-06",)
        and a1.block.splitlines()[0] == RELATED_HEADING,
        "a1_cards: the rows shown stay out of the block of related cards; the enum holds both",
    )
    builder = builder_cards(on, [("distillation", "start_reflux_ratio")])
    report(builder is not None and builder.ids == ("SI-04",), "builder_cards: one query per slot instance")

    def broken(ctx: Any, agent: str, queries: Sequence[Any]) -> Retrieval:
        raise RuntimeError("a made-up failure")

    failed = builder_cards(context("builder", handbook=broken), [("heaterop", "duty")])
    report(
        failed is not None
        and failed.error == "RuntimeError"
        and failed.block == ""
        and failed.ids == ()
        and failed.schema() is None
        and failed.inputs == {"handbook_cards_sha256": None, "handbook_embedding_model": None}
        and failed.record == dict(failed.retrieval.record),
        "a retrieval that fails: the harness's failed retrieval, no block, no field cards, the error's class",
    )


def _self_check_tool(report: Callable[[bool, str], None], out: Callable[[str], None]) -> None:
    """The tool end to end over made-up files in a temporary folder, with the stand-in
    embedder and a stand-in pin keeper (and the harness's own pin, where the build has it);
    the fork's embedder is never called."""
    import tempfile  # noqa: PLC0415
    import types  # noqa: PLC0415

    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        paths = write_fixture_files(root / "files")
        loaded = load_cards(*paths)
        ids = [card.card_id for card in loaded.cards]
        report(
            ids == [f"SI-0{n}" for n in range(1, 10)] and len(loaded.problems) == 2,
            "the loader takes the made-up SI-01 to SI-09, refuses SI-10 (not on the fixed list) and SI-11 (left out)",
        )
        pins: list[tuple[Path, str]] = []
        embedder = StandInEmbedder()

        def tool(**kwargs: Any) -> HandbookTool:
            return HandbookTool(cards_csv=paths[0], sources_csv=paths[1], left_out_csv=paths[2], **kwargs)

        ctx = types.SimpleNamespace(log_dir=root / "run" / "agents", live=False)
        made_up = tool(embedder=embedder, model="stand-in-embedding", pin_keeper=lambda d, m: pins.append((Path(d), m)))
        got = made_up(ctx, "a1", [("heater", "heaterop", "outlet_temperature"), ("column", "distillation", "reflux_ratio")])
        expected = (("SI-05", "SI-06", "SI-08", "SI-09", "SI-01"), ("SI-04", "SI-02", "SI-03", "SI-07"))
        report(
            got.mode == EMBEDDING
            and got.by_query == expected
            and got.seqs == (1, 2)
            and len(embedder.calls) == 1
            and len(embedder.calls[0]) == len(ids) + 2
            and pins == [(ctx.log_dir, "stand-in-embedding")],
            f"stage 2 over the made-up files: one embedder call of {len(ids)} cards and 2 queries, ids per query {[list(q) for q in got.by_query]}",
        )
        lines = [json.loads(line) for line in (ctx.log_dir / LOG_FILE).read_text(encoding="utf-8").splitlines()]
        report(
            len(lines) == 2 and all(tuple(line) == LOG_FIELDS for line in lines) and [line["seq"] for line in lines] == [1, 2],
            "the log holds one line per query, with the fields of LOG_FIELDS, seq 1 and 2",
        )
        raw = (ctx.log_dir / VECTORS_FILE).read_text(encoding="utf-8")
        cache = json.loads(raw)
        report(
            tuple(cache) == VECTOR_KEYS
            and sorted(cache["card_vectors"]) == sorted(text_key(card_embed_text(card)) for card in loaded.cards)
            and not any(card.text in raw for card in loaded.cards),
            "the vector cache holds the keys of VECTOR_KEYS, a vector per card (by the SHA-256 of its text) and no card text",
        )
        again = made_up(ctx, "a1", [("heater", "heaterop", "outlet_temperature")])
        report(
            again.seqs == (3,) and len(embedder.calls) == 1 and again.by_query == expected[:1],
            "a second call reads the cache: no embedder call, seq 3, the same cards",
        )
        guarded = tool()(ctx, "basis", basis_queries(package=True, stages=True, feed_stage=True, column_type="distillation"))
        report(
            guarded.mode == EXACT_ONLY and guarded.ids == ("SI-01", "SI-02", "SI-03"),
            f"the fork's embedder is not called outside a live call: exact_only ({live_problem(ctx)})",
        )
        broken_ctx = types.SimpleNamespace(log_dir=root / "broken" / "agents", live=False)
        broken = tool(embedder=StandInEmbedder(error=RuntimeError("a made-up failure")), pin_keeper=lambda d, m: None)
        failed = broken(broken_ctx, "a1", [("heater", "heaterop", "outlet_temperature")])
        line = json.loads((broken_ctx.log_dir / LOG_FILE).read_text(encoding="utf-8").splitlines()[0])
        report(
            failed.mode == EXACT_ONLY and failed.ids == ("SI-05", "SI-06") and "a made-up failure" in (line["error"] or ""),
            "a failed embedding call: exact_only, the exact cards, its error in the log",
        )
        try:
            from sketch2sim.optim.agents._harness import PIN_FILE, keep_embedding_pin  # noqa: F401, PLC0415
        except ImportError:
            out("SKIP the harness's pin: keep_embedding_pin is not in this build (B-S2's hook)")
            return
        pin_ctx = types.SimpleNamespace(log_dir=root / "pinned" / "agents", live=False)
        query = [("heater", "heaterop", "outlet_temperature")]
        first = tool(embedder=StandInEmbedder(), model="stand-in-embedding")(pin_ctx, "a1", query)
        pin = json.loads((pin_ctx.log_dir / PIN_FILE).read_text(encoding="utf-8"))
        other = tool(embedder=StandInEmbedder(), model="another-stand-in")(pin_ctx, "a1", query)
        report(
            first.mode == EMBEDDING
            and pin.get(PIN_KEY, {}).get("model") == "stand-in-embedding"
            and "agents" in pin
            and other.mode == EXACT_ONLY,
            "the harness's pin: the model kept as the top-level key embedding; another model ends exact_only",
        )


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
    "AgentCards",
    "BLOCK_END",
    "BLOCK_HEADING",
    "BlockSize",
    "CARDS_CSV",
    "CARD_COLUMNS",
    "CARD_ID_SHAPE",
    "Card",
    "CardFileError",
    "CardQuery",
    "Decision",
    "EMBEDDING",
    "EMBED_BATCH",
    "EMBED_DEADLINE_S",
    "EXACT_ONLY",
    "EXTRA_TYPE_KIND",
    "FEED_TYPE",
    "FIELD_SHAPE",
    "FIXTURE_CARDS",
    "HandbookTool",
    "K_NEAREST",
    "LEFT_OUT_COLUMNS",
    "LEFT_OUT_CSV",
    "LIVE_ENV",
    "FORK_TYPES",
    "LOGGED_TYPES",
    "LOG_FIELDS",
    "LOG_FILE",
    "LONGEST_MEASURED_EMBED_S",
    "Loaded",
    "MARKER",
    "MAX_CARDS_IN_FILE",
    "MAX_CARDS_PER_CALL",
    "MAX_CARDS_PER_DECISION",
    "MAX_LABEL_CHARS",
    "MAX_REFUSED_LINES",
    "MAX_SENTENCE_CHARS",
    "MODES",
    "NOT_IN_TABLE",
    "NO_WIRED_AGENT",
    "PIN_KEY",
    "PROMPT_FIELDS",
    "RELATED_HEADING",
    "REVIEW",
    "Resolved",
    "Retrieval",
    "Returned",
    "SCORE_DECIMALS",
    "SOURCES_CSV",
    "SOURCE_COLUMNS",
    "STAGES",
    "STAGE_EXACT",
    "STAGE_NEAREST",
    "STAND_IN_CARDS",
    "STAND_IN_PREFIX",
    "STAND_IN_SOURCE",
    "StageTwo",
    "StandIn",
    "StandInEmbedder",
    "TABLES",
    "TEXT_FORM",
    "TOOL_FAILED",
    "TOPICS",
    "TYPE_KIND",
    "UNDECIDED_TOPICS",
    "UNIT_KINDS",
    "VECTORS_FILE",
    "VECTOR_DECIMALS",
    "VECTOR_KEYS",
    "a1_cards",
    "a1_queries",
    "agent_on",
    "assemble",
    "basis_cards",
    "basis_queries",
    "block_without",
    "builder_cards",
    "builder_queries",
    "cap_bounds",
    "cap_margin_problems",
    "card_embed_text",
    "card_file_digest",
    "card_from_row",
    "card_numbers",
    "cards_schema",
    "deadline_for",
    "error_of",
    "exact_matches",
    "exact_returned",
    "harness_retrieve_cards",
    "ids_for",
    "inputs_of",
    "label_margin_problem",
    "live_problem",
    "load_cards",
    "logged_query_fields",
    "longest_blocks",
    "main",
    "nearest_budget",
    "nearest_cards",
    "next_seq",
    "on_fixed_list",
    "over_caps",
    "query_embed_text",
    "query_problem",
    "read_vectors",
    "render_block",
    "resolve",
    "retrieve",
    "reviewer_cards",
    "reviewer_queries",
    "self_check",
    "stand_in",
    "text_key",
    "unit_kind_of_type",
    "widest_queries",
    "with_cards_field",
    "write_fixture_files",
    "write_vectors",
]


if __name__ == "__main__":
    raise SystemExit(main())
