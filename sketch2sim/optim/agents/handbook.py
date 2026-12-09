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

AGENTS = ("basis", "a1", "reviewer", "builder")

CARDS_CSV = Path(__file__).with_name("handbook_cards.csv")
SOURCES_CSV = Path(__file__).with_name("handbook_sources.csv")
LEFT_OUT_CSV = Path(__file__).with_name("handbook_left_out.csv")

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
SOURCE_COLUMNS = ("source", "locator_prefix", "rules_in_the_book", "cards", "left_out", "note")
LEFT_OUT_COLUMNS = ("source", "locator", "reason")
MARKER = "DEFAULT"

PROMPT_FIELDS = ("card_id", "unit_kind", "topic", "text", "quantity", "unit", "low", "high", "typical")

LOG_FILE = "handbook_log.jsonl"
VECTORS_FILE = "handbook_vectors.json"
PIN_KEY = "embedding"

EMBEDDING = "embedding"
EXACT_ONLY = "exact_only"
MODES = (EMBEDDING, EXACT_ONLY)

STAGE_EXACT = "exact"
STAGE_NEAREST = "nearest"
STAGES = (STAGE_EXACT, STAGE_NEAREST)

ANY = "any"
REVIEW = "review"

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

EXTRA_TYPE_KIND: Mapping[str, str] = MappingProxyType({"aircoolerop": "air_cooler"})

FEED_TYPE = "feed"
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
LOGGED_TYPES: frozenset[str] = frozenset((*TYPE_KIND, *EXTRA_TYPE_KIND, FEED_TYPE, *FORK_TYPES))

UNIT_KINDS: tuple[str, ...] = (
    *dict.fromkeys(TYPE_KIND.values()),
    *dict.fromkeys(EXTRA_TYPE_KIND.values()),
    ANY,
)

TOPICS: Mapping[str, str] = MappingProxyType(
    {
        "outlet_temperature": "the outlet temperature of a unit (a heater, a cooler, an"
        " exchanger), and the utility or the approach that bounds it",
        "outlet_pressure": "the outlet pressure of a unit (a pump, a compressor, a valve),"
        " and the drop or the ratio that sets it",
        "top_pressure": "a column's operating pressure (its top and its bottom pressure),"
        " and the condensing temperature that sets it",
        "reflux_ratio": "a column's reflux ratio: its start value or its specification",
        "stage_count": "a column's number of stages or trays, and what turns a count of"
        " theoretical stages into trays (efficiency, margin)",
        "property_package": "the thermodynamic model (the property package) of the case",
        "feed_stage": "the stage on which a column's feed enters",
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
        "sizing": "a rule that sizes or shapes equipment (dimensions, holdup, velocity,"
        " spacing, margins); no wired agent decides it",
        "structure": "a rule on the flowsheet's structure (which units, their order,"
        " recycle and purge, the sequence of separations); no wired agent decides it:"
        " the drawing fixes the structure",
        "general": "a general rule of design that serves no decision above and is no"
        " rule of sizing or of structure (for example the choice of an equipment type)",
    }
)

UNDECIDED_TOPICS: tuple[str, ...] = ("sizing", "structure", "general")

FIELD_SHAPE = re.compile(r"^[A-Za-z][A-Za-z0-9_]{0,63}\Z")


@dataclass(frozen=True)
class Decision:
    topic: str | None
    unit_kind: str | None = None
    leave_out: tuple[str, ...] = ()


def _table(entries: Mapping[str, Decision]) -> Mapping[str, Decision]:
    return MappingProxyType(dict(entries))


TABLES: Mapping[str, Mapping[str, Decision]] = MappingProxyType(
    {
        "basis": _table(
            {
                "property_package": Decision("property_package", ANY),
                "stage_count": Decision("stage_count", "column"),
                "feed_stage": Decision("feed_stage", "column"),
            }
        ),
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
        "reviewer": _table({REVIEW: Decision(None, leave_out=UNDECIDED_TOPICS)}),
        "builder": _table(
            {
                "temperature": Decision("feed", ANY),
                "pressure": Decision("feed", ANY),
                "molar_flow": Decision("feed", ANY),
                "composition": Decision("feed", ANY),
                "pressure_drop": Decision("pressure_drop"),
                "outlet_temperature": Decision("outlet_temperature"),
                "duty": Decision("duty"),
                "efficiency": Decision("efficiency"),
                "outlet_pressure": Decision("outlet_pressure"),
                "splits": Decision("split_fraction", "tee"),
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

K_NEAREST = 3
MAX_CARDS_PER_DECISION = 3000
MAX_CARDS_PER_CALL = 3000
MAX_SENTENCE_CHARS = 300
LONGEST_MEASURED_EMBED_S = 16.9
EMBED_DEADLINE_S = 60.0
EMBED_BATCH = 256
MAX_CARDS_IN_FILE = MAX_CARDS_PER_CALL
MAX_LABEL_CHARS = 192
SCORE_DECIMALS = 6
VECTOR_DECIMALS = 7

BLOCK_HEADING = (
    "Handbook cards (DEFAULT handbook rules: general rules of design in plain words,"
    " each named by its card_id; a card is no value of this case):"
)
RELATED_HEADING = (
    "Related handbook cards, for context only (DEFAULT handbook rules: general rules of"
    " design in plain words, each named by its card_id; a card is no value of this case):"
)
BLOCK_END = "End of the handbook cards."


class CardQuery(NamedTuple):
    unit_kind: str | None
    hysys_type: str | None
    decision: str | None


class Resolved(NamedTuple):
    unit_kind: str | None
    topic: str | None
    problem: str | None
    leave_out: tuple[str, ...] = ()


@dataclass(frozen=True)
class Card:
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
        return {name: getattr(self, name) for name in PROMPT_FIELDS}


@dataclass(frozen=True)
class Retrieval:
    cards: tuple[Mapping[str, Any], ...]
    ids: tuple[str, ...]
    by_query: tuple[tuple[str, ...], ...]
    block: str
    mode: str
    seqs: tuple[int, ...]
    record: dict[str, Any]


def unit_kind_of_type(hysys_type: str | None) -> str | None:
    if not isinstance(hysys_type, str):
        return None
    return TYPE_KIND.get(hysys_type) or EXTRA_TYPE_KIND.get(hysys_type)


NO_WIRED_AGENT = "the agent is not a wired agent"
NOT_IN_TABLE = "the decision is not in the agent's table"
TOOL_FAILED = "the tool failed"


def query_problem(query: Any) -> str | None:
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
    kinds = {ANY} if unit_kind == ANY else {unit_kind, ANY}
    left_out = frozenset(leave_out)
    return [
        c for c in cards
        if c.unit_kind in kinds and (topic is None or c.topic == topic) and c.topic not in left_out
    ]


def render_block(cards: Sequence[Mapping[str, Any]], heading: str = BLOCK_HEADING) -> str:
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
    skip = set(exclude)
    kept = [card for card in retrieval.cards if card["card_id"] not in skip]
    return render_block(kept, heading), tuple(card["card_id"] for card in kept)


def ids_for(retrieval: Any, indexes: Iterable[int]) -> tuple[str, ...]:
    out: dict[str, None] = {}
    for index in indexes:
        for card_id in retrieval.by_query[index]:
            out.setdefault(card_id, None)
    return tuple(out)


def cards_schema(ids: Sequence[str]) -> dict[str, Any] | None:
    if not ids:
        return None
    return {"type": "array", "items": {"type": "string", "enum": list(dict.fromkeys(ids))}}


def inputs_of(retrieval: Any) -> dict[str, Any]:
    record = getattr(retrieval, "record", None)
    if not isinstance(record, Mapping):
        record = {}
    return {
        "handbook_cards_sha256": record.get("card_file_sha256"),
        "handbook_embedding_model": record.get("embedding_model"),
    }


def basis_queries(
    *, package: bool, stages: bool, feed_stage: bool, column_type: str | None
) -> list[CardQuery]:
    out = []
    if package:
        out.append(CardQuery(ANY, None, "property_package"))
    if stages:
        out.append(CardQuery("column", column_type, "stage_count"))
    if feed_stage:
        out.append(CardQuery("column", column_type, "feed_stage"))
    return out


def a1_queries(slots: Iterable[tuple[str | None, str | None, str]]) -> list[CardQuery]:
    out: dict[tuple[str | None, str], CardQuery] = {}
    for unit_kind, hysys_type, slot in slots:
        out.setdefault((unit_kind, slot), CardQuery(unit_kind, hysys_type, slot))
    return list(out.values())


def reviewer_queries(hysys_types: Iterable[str]) -> list[CardQuery]:
    out: dict[str, CardQuery] = {}
    for hysys_type in hysys_types:
        kind = unit_kind_of_type(hysys_type)
        key = kind if kind is not None else f"type:{hysys_type}"
        out.setdefault(key, CardQuery(kind, hysys_type, REVIEW))
    return list(out.values())


def builder_queries(slots: Iterable[tuple[str, str]]) -> list[CardQuery]:
    return [CardQuery(None, hysys_type, slot) for hysys_type, slot in slots]


@dataclass(frozen=True)
class Returned:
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
    return min(K_NEAREST, max(0, MAX_CARDS_PER_DECISION - exact_count))


def over_caps(returned: Sequence[Returned]) -> list[bool]:
    exact = [[card.card_id for card, stage, _ in item.cards if stage == STAGE_EXACT] for item in returned]
    call_over = len({card_id for ids in exact for card_id in ids}) > MAX_CARDS_PER_CALL
    return [call_over or len(ids) > MAX_CARDS_PER_DECISION for ids in exact]


def cap_bounds(cards: Sequence[Card]) -> tuple[int, int]:
    kinds = [kind for kind in UNIT_KINDS if kind != ANY]
    per_decision = max(
        (sum(1 for c in cards if c.unit_kind in (kind, ANY) and c.topic not in UNDECIDED_TOPICS) for kind in kinds),
        default=0,
    )
    return per_decision, len(cards)


def cap_margin_problems(
    cards: Sequence[Card], *, per_decision: int | None = None, per_call: int | None = None
) -> list[str]:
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
    limit = MAX_LABEL_CHARS if limit is None else limit
    longest = max((len(text) for card in cards for text in (card.quantity, card.unit)), default=0)
    if 3 * longest > limit:
        return f"the label limit ({limit}) is below three times the longest label ({longest})"
    return None


class BlockSize(NamedTuple):
    queries: int
    exact_chars: int
    most_chars: int
    most_ids: int


def widest_queries(agent: str) -> list[CardQuery]:
    hysys_types = (*TYPE_KIND, *EXTRA_TYPE_KIND)
    if agent == "basis":
        column = next((t for t in hysys_types if unit_kind_of_type(t) == "column"), None)
        return basis_queries(package=True, stages=True, feed_stage=True, column_type=column)
    if agent == "a1":
        return a1_queries([
            *((unit_kind_of_type(t), t, slot) for t in hysys_types for slot in TABLES["a1"]),
            *((None, None, slot) for slot in TABLES["a1"]),
        ])
    if agent == "reviewer":
        return reviewer_queries((*hysys_types, "no_listed_type"))
    if agent == "builder":
        return builder_queries((t, slot) for t in (*hysys_types, FEED_TYPE) for slot in TABLES["builder"])
    raise ValueError(f"{agent!r} is not a wired agent")


def longest_blocks(cards: Sequence[Card]) -> dict[str, BlockSize]:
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
    payload = json.dumps(
        [{name: getattr(c, name) for name in CARD_COLUMNS} for c in cards],
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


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


class StandIn:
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
    return StandIn(cards)


CARD_ID_SHAPE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,31}\Z")


class CardFileError(ValueError):
    pass


@dataclass(frozen=True)
class Loaded:
    cards: tuple[Card, ...]
    sha256: str | None
    problems: tuple[str, ...] = ()
    error: str | None = None
    refused_lines: tuple[str, ...] = ()


def on_fixed_list(source: str, locator: str, fixed: Iterable[tuple[str, str]]) -> bool:
    for fixed_source, prefix in fixed:
        if not prefix or source != fixed_source or not locator.startswith(f"{prefix} "):
            continue
        label = locator[len(prefix) + 1 :]
        if label and not label[0].isspace():
            return True
    return False


def _read_rows(data: bytes, name: str, columns: tuple[str, ...]) -> list[tuple[int, dict[str, str]]]:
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
    return not text or text.splitlines() == [text]


def card_from_row(
    row: Mapping[str, str],
    fixed: Iterable[tuple[str, str]],
    left_out: frozenset[tuple[str, str]] | set[tuple[str, str]] = frozenset(),
) -> Card:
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


TEXT_FORM = "k-s1-text-1"


def text_key(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def card_embed_text(card: Card) -> str:
    text = (
        f"Design rule for the unit kind {card.unit_kind}, on the topic {card.topic}"
        f" ({TOPICS.get(card.topic, '')}): {card.text}"
    )
    return f"{text} Quantity: {card.quantity}." if card.quantity else text


def query_embed_text(resolved: Resolved, decision: str | None) -> str:
    if resolved.topic is None:
        about = "on any topic"
    else:
        about = f"on the topic {resolved.topic} ({TOPICS.get(resolved.topic, '')})"
    return f"Design rule for the unit kind {resolved.unit_kind}, {about}; decision {decision}."


_TEXT_PARTS = re.compile(r"unit kind (?P<kind>[A-Za-z_]+), on (?:the topic (?P<topic>[A-Za-z_]+)|any topic)")


class StandInEmbedder:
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


def write_fixture_files(folder: Path | str, cards: Sequence[Card] = FIXTURE_CARDS) -> tuple[Path, Path, Path]:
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


LIVE_ENV = "S2S_OPTIM_LIVE_LLM"


def live_problem(ctx: Any) -> str | None:
    if "PYTEST_CURRENT_TEST" in os.environ:
        return "no live embedding call under pytest"
    if not getattr(ctx, "live", False):
        return "no live embedding call: the context is not live"
    if os.environ.get(LIVE_ENV, "").strip() != "1":
        return f"no live embedding call: {LIVE_ENV} is not 1"
    return None


def deadline_for(texts: int) -> float:
    return EMBED_DEADLINE_S * max(1, math.ceil(texts / EMBED_BATCH))


def _run_with_deadline(fn: Callable[[], Any], deadline_s: float) -> tuple[str, Any]:
    box: dict[str, Any] = {}
    done = threading.Event()

    def target() -> None:
        try:
            box["result"] = fn()
        except BaseException as error:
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
    import numpy as np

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


VECTOR_KEYS = ("card_file_sha256", "embedding_model", "text_form", "card_vectors", "query_vectors")

MAX_REFUSED_LINES = 50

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

_FILE_LOCK = threading.Lock()


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _short(text: str) -> str:
    try:
        from sketch2sim.optim.agents._harness import redact  # noqa: PLC0415
    except Exception:
        return str(text)[:500]
    return redact(str(text))


def _warn(text: str) -> None:
    print(f"handbook: {text}", file=sys.stderr)


def read_vectors(path: Path, card_file_sha256: str | None, model: str) -> tuple[dict[str, list[float]], dict[str, list[float]]]:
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
    values = tuple(query) if isinstance(query, (tuple, list)) and len(query) == 3 else (None, None, None)
    unit_kind, hysys_type, decision = (value if isinstance(value, str) else None for value in values)
    table = TABLES.get(agent) if isinstance(agent, str) else None
    return {
        "unit_kind": unit_kind if unit_kind in UNIT_KINDS else None,
        "hysys_type": hysys_type if hysys_type in LOGGED_TYPES else None,
        "decision": decision if table is not None and decision in table else None,
    }


@dataclass(frozen=True)
class StageTwo:
    mode: str = EXACT_ONLY
    model: str | None = None
    deadline_s: float | None = None
    latency_s: float | None = None
    error: str | None = None
    embedded: int = 0
    nearest: Mapping[int, tuple[tuple[Card, float], ...]] = field(default_factory=dict)


class HandbookTool:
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
        box: dict[str, Loaded] = {}
        try:
            given = tuple(queries)
            return self._retrieve(ctx, agent, given, box)
        except Exception as error:
            return self._failed(ctx, agent, given, error, box.get("loaded"))

    def _failed(
        self, ctx: Any, agent: str, queries: tuple[Any, ...], error: Exception, loaded: Loaded | None = None
    ) -> Retrieval:
        name = type(error).__name__
        try:
            detail = _short(f"{name}: {error}")
        except Exception:
            detail = name
        try:
            _warn(f"the retrieval failed ({detail}); no card is shown")
        except Exception:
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
        except Exception:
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
                    if torn:
                        handle.write("\n")
                    for offset, line in enumerate(lines):
                        handle.write(json.dumps({"seq": first + offset, **line}, ensure_ascii=True) + "\n")
        except (OSError, ValueError) as error:
            _warn(f"the log was not written ({type(error).__name__}); the retrieval goes on")
            return ()
        return tuple(range(first, first + len(lines)))


def retrieve(ctx: Any, agent: str, queries: Sequence[Any]) -> Retrieval:
    return HandbookTool()(ctx, agent, queries)


@dataclass(frozen=True)
class AgentCards:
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
        return cards_schema(self.ids if name is None else self.fields.get(name, ()))


def agent_on(ctx: Any, agent: str) -> bool:
    names = getattr(ctx, "cards", None) or frozenset()
    return agent in AGENTS and agent in names


def harness_retrieve_cards() -> Callable[..., Any] | None:
    try:
        from sketch2sim.optim.agents._harness import retrieve_cards  # noqa: PLC0415
    except ImportError:
        return None
    return retrieve_cards


def error_of(retrieval: Any) -> str | None:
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
    return _agent_cards(ctx, "reviewer", lambda: (reviewer_queries(hysys_types), _all_cards))


def a1_cards(
    ctx: Any, slots: Iterable[tuple[str | None, str | None, str]], shown_rows: Iterable[str]
) -> AgentCards | None:
    def prepare():
        queries = a1_queries(slots)
        rows = tuple(shown_rows)

        def shape(got: Any):
            block, related = block_without(got, rows)
            return block, got.ids, {"related": related}, related

        return queries, shape

    return _agent_cards(ctx, "a1", prepare)


def builder_cards(ctx: Any, instances: Iterable[tuple[str, str]]) -> AgentCards | None:
    return _agent_cards(ctx, "builder", lambda: (builder_queries(instances), _all_cards))


def _all_cards(got: Any) -> tuple[str, tuple[str, ...], Mapping[str, tuple[str, ...]], tuple[str, ...]]:
    return got.block, got.ids, {}, got.ids


def _plain(value: Any) -> Any:
    if isinstance(value, Mapping):
        return {key: _plain(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_plain(item) for item in value]
    return value


def with_cards_field(schema: Mapping[str, Any], ids: Sequence[str]) -> dict[str, Any]:
    out = _plain(schema)
    fragment = cards_schema(ids)
    if fragment is None:
        return out
    out["properties"] = {**out.get("properties", {}), "cards": fragment}
    required = [name for name in out.get("required", []) if name != "cards"]
    out["required"] = [*required, "cards"]
    return out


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


def self_check(out: Callable[[str], None] = print) -> int:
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
    except Exception as error:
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
