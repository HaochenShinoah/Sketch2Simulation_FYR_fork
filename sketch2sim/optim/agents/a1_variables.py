"""A1, the variables agent (stream B-S2; brief section 4, step 3; amendment 6).

A1 turns the candidate handles of a case into the ``variables.json`` of a search: which
variables are searched and every bound. Code builds the slots, reads the base values,
checks every answer and writes the file; the model makes only the choices, from a
closed menu (amendment 6, decision 11).

- **Slots.** The presented path (``STRUCTURE.md`` 4.8): no skeleton; the slots come from
  ``a1_slots.py``, on the values that the base folder's hand-over note
  (``handover.json``) shows the base specifies. A base without the note (a bench base)
  takes its slots from ``base_reads.json`` and the D0 record alone. With a skeleton file
  (the launcher's ``--variables``; a bench test only), the slots are the skeleton's
  candidate variables and its structural tier, with their handles; a variable the
  skeleton holds (``opposed_by: []``) stays held. Before any call each slot's handle
  must be one that E1 writes (``evaluator.write_kind``) and whose write the registry of
  verified COM members holds (``REGISTRY_USE``); otherwise ``A1InputError``.
- **The candidate list** (amendment 159, 159.2, item 1 (a)): the slots that the model is
  shown and whose answers the check reads. A slot whose base value lies on the edge of the
  range that the check enforces for its kind, or beyond it, is left out: no bounds can
  contain its base value strictly and pass the check, so no try could repair a choice of it.
  Such a slot is not among ``a1_input.json``'s ``variables``, nor in the prompt, the schema's
  ids, the retrieval's queries or the file built from the answer, so the search leaves its base
  value as the base
  case has it; ``A1Result.not_offered`` names it with the reason (:func:`not_offered_reason`,
  the check's own rule). A base whose every candidate is left out is ``A1InputError``.
  ``a1_input.json`` names each slot left out under the key ``not_offered`` (amendment 164,
  164.4, item 2), only when one is: its id, equipment, quantity, unit, base value and reason.
  The prompt is not built from that key.
- **What A1 reads** of the base folder (``STRUCTURE.md`` 4.8): ``plain_base.json``,
  ``gate_record.json``, the ``structure_operations`` of ``d0_record.json`` and its
  ``columns`` (D0's stage count of the column, a held structural entry; on a bench base
  also the tray section and the ``handle_table``), ``base_reads.json``, the beds of
  ``physical.json``, the Recycle names of ``lookup.json`` and the ``values`` of
  ``handover.json``. Never ``base.hsc``, the drawing or the user sheet.
- **Base values.** In this order: ``base_reads.json`` of the plain base folder, the
  hand-over note's value (a bed's ``volume_m3`` of ``physical.json`` first), the
  ``reader`` (a ``constraints.Reader``), the skeleton's own ``initial``. A slot without
  one is ``A1InputError`` on the skeleton path and no slot on the slot path.
- **What the model sees** is written first to ``<log_dir>/a1_input.json``: ids,
  equipment, kinds, units, the handles' structural fields (object, name, the member's
  leading identifier, setter, index, spec, and whether a ``written_as`` rule exists),
  E1's write kind, held flags, base values, the constraints (their reads and limits, no
  free text), the objectives, the handbook rows that fit each slot, and any user
  answers. Never a key ``lower``, ``upper``, ``class``, ``confidence`` or
  ``justification``, and no prose of the skeleton (a handle's ``written_as``, notes,
  statuses, sources), which may hold numbers. No drawing, no image. The key ``not_offered``
  and, when on, the two card keys are records only: no prompt reads them.
- **The answer**, per variable: ``keep``, ``lower``, ``upper``, ``class`` (``heuristic``
  or ``guess``, never ``hard``), ``handbook_row``, ``justification``, ``confidence``,
  ``opposed_by``; per structural entry whole-number ``lower`` and ``upper``.
- **The checks in code**: every offered slot answered once; ``lower < base < upper``; physical
  sides (a pressure, flow, volume or ratio above 0; a split fraction inside (0, 1); a
  temperature above absolute zero); a held variable not kept; a kept one opposed by
  objective or outcome-constraint ids; a named handbook row that exists, fits the slot
  (unit kind, slot, unit) and contains the bounds; at least one variable kept; then the
  built file through ``parse_variables``, ``check_ready_for_search``, ``check_bounds``,
  ``write_kind`` and the registry, with the skeleton's constraints unchanged. The problems of
  a rejected try end with one line per variable that they name, saying that leaving it out of
  the search (keep false) is allowed (``LEAVE_OUT_LINE``; 159.2, item 1 (b)); the system
  prompt says the same in one sentence (``LEAVE_OUT_RULE``; item 1 (c)).
- **The fallback** (labelled, ``provenance: default:a1_fallback``), on every slot, offered or
  not, as before amendment 159 (159.2, item 3): per slot the range of a
  handbook row of the slot's own quantity that holds the base value strictly inside it
  and passes the physical checks; else the slot is held at its base value (amendment 18,
  K8: no span is invented around a base value); a structural entry is held with the
  neighbouring whole numbers as its bounds; ``class`` ``guess``, ``confidence``
  ``FALLBACK_CONFIDENCE``.
- **Handbook cards** (``briefs/HANDBOOK_RAG_2026-12-04.md``, section 5, step 2, with the
  words of amendment 123 under its table), only when the switch names ``a1`` (``ctx.cards``;
  the harness's own name of A1 stays ``A1``). Right before the call, code asks the harness's
  retrieval once, with one query per pair of unit kind and slot that A1 forms and the HYSYS
  type of the slot's equipment (K-S1's ``a1_queries``). Today's handbook rows stay as they
  are. The tool's other cards (``block_without``: those that are not among the rows shown)
  come after them in the user prompt, under their own heading, for context only, and
  ``instructions/a1_cards.md`` follows the instructions in the system prompt. Where a card
  is shown, each variable of a per-call schema carries the required field ``cards``, an enum
  of the retrieval's ids (``retrieval.ids``) that the model is shown, in the related block or
  as a handbook row shown. A1's cards stay in its answer (the call record), never in
  ``variables.json``: ``handbook_row``, the checks and the fallback do not change.
  ``a1_input.json`` gets ``handbook_cards_sha256`` and ``handbook_embedding_model``, only
  when on. A failed retrieval, or an exception of what follows it, gives the call with no card
  block and no field ``cards``, and its record names the error's class (with the ``seqs`` of
  a retrieval that had returned). With the switch left out, the prompts, the schema and
  ``a1_input.json`` are as before.

Code writes ``id``, ``equipment``, ``kind``, ``unit``, ``hysys_handle`` (unchanged from
the skeleton), ``initial`` (the base value) and ``provenance`` (``default:<row_id>``
when a handbook row is named, else ``derived:a1 <slot id>``). The caller writes
``A1Result.variables_json`` to ``<run folder>/variables.json``; A1 never writes into the
base folder.
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from types import MappingProxyType
from typing import Any

from sketch2sim.optim.agents._harness import (
    AgentContext,
    AgentOutcome,
    card_inputs,
    cards_field,
    cards_on,
    failed_retrieval,
    retrieve_cards,
    run_agent,
    with_card_lines,
    with_card_lines_where_read,
)
from sketch2sim.optim.constraints import Read
from sketch2sim.optim.design_basis import load_json
from sketch2sim.optim.evaluator import EvaluatorError, write_kind
from sketch2sim.optim.hysys.com_facts import Registry, load_registry
from sketch2sim.optim.variables import (
    Variable,
    VariablesError,
    check_bounds,
    check_ready_for_search,
    parse_variables,
)

AGENT = "A1"
SCHEMA_NAME = "a1_variables"
INPUT_FILE = "a1_input.json"
INPUT_FORMAT = "b-s2-a1-input-1"
CARD_SWITCH = "a1"
"""A1's name in the handbook switch (``ctx.cards``); the harness's own name stays ``AGENT``."""
CARD_INSTRUCTIONS = Path(__file__).with_name("instructions") / "a1_cards.md"
"""A1's card lines, after ``SYSTEM_PROMPT`` only when its cards are on (the page, section 4, item 3)."""
PLAIN_BASE_FORMAT = "s2s-plain-base-1"
HANDOVER_FORMAT = "s2s-handover-1"
HANDOVER_VALUE_KEYS = ("object_kind", "object_name", "member", "value", "unit", "source", "ref")
BENCH_NOTE = "no hand-over note (bench base)"
"""What ``a1_input.json`` says of a base folder without ``handover.json``: a run on it is
a bench run only (brief B-S2, task 2)."""

KIND_OF_TYPE: Mapping[str, str] = MappingProxyType(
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
"""The registry's object kind of each HYSYS type name A1 meets (the kinds of
``hysys_com_facts.json``); another type name is its own kind and gets no slot."""
HANDBOOK_CSV = Path(__file__).with_name("handbook_heuristics.csv")
HANDBOOK_COLUMNS = (
    "row_id",
    "unit_kind",
    "slot",
    "quantity",
    "unit",
    "low",
    "high",
    "typical",
    "source",
    "locator",
    "marker",
)

DROPPED_FROM_SKELETON = ("lower", "upper", "class", "confidence", "justification")
"""What A1 drops from a skeleton before it builds a prompt (amendment 6, B-S2 item 5)."""

_PROSE_KEYS = frozenset({"note", "from", "source", "slack_scale", "handled_by", "enforced_by", "status"})
"""Free-text keys left out of everything the model sees (they may hold numbers)."""

FALLBACK_CONFIDENCE = 0.3
"""DEFAULT (brief B-S2 section 4, step 3): the label ``confidence`` of a fallback entry. It
only labels the entry; no code reads it to decide anything."""

FALLBACK_PROVENANCE = "default:a1_fallback"

HELD_SPAN_REL = 1e-6
HELD_SPAN_MIN = 1e-9
"""A held variable's bounds: its base value +- ``HELD_SPAN_REL`` of itself (at least
``HELD_SPAN_MIN``), only so that the file's rule ``lower < initial < upper`` holds. A held
variable is never searched, so these bounds are a numerical tolerance, not a range of the
process. In a fallback, A1 holds each variable that has no handbook range at its base
value; no span is invented around a base value (amendment 18, K8)."""
ABSOLUTE_ZERO_C = -273.15  # physics, not a handbook value
CLASSES = ("heuristic", "guess")

RATIO_SCALE = ("pressure", "flow", "volume", "feed_ratio")
"""Quantities that are positive on a ratio scale: bounds above 0."""

NOT_OFFERED_REASON = (
    "not offered: its base value lies on the edge of the range that the check enforces for a "
    "{quantity}, or beyond it, so no bounds can contain it strictly and pass the check; it keeps "
    "its base value"
)
"""Why the candidate list leaves a slot out (amendment 159, 159.2, item 1 (a); :func:`not_offered_reason`)."""
NOT_OFFERED_KEY = "not_offered"
"""The key of ``a1_input.json`` that names each slot left out of the candidate list, written only
when one is (amendment 164, 164.4, item 2; :func:`not_offered_entries`). The prompt is not built
from it."""
LEAVE_OUT_LINE = (
    "{id}: leaving {id} out of the search is allowed: answer it with keep false, and it stays at "
    "its base value; its bounds must still contain the base value strictly and pass the other checks"
)
"""The line that the message after a rejected try holds once for each rejected variable
(amendment 159, 159.2, item 1 (b); :func:`leave_out_lines`)."""
LEAVE_OUT_RULE = (
    "Leaving a variable out of the search is allowed: answer it with keep false, and it stays at "
    "its base value."
)
"""The one general sentence of A1's instruction text that says the same (159.2, item 1 (c)). The
reason, the line and the sentence name no case, no unit's tag and no number (rule 21)."""

REGISTRY_USE: Mapping[str, Callable[[Any, str], tuple[str, str, str]]] = {
    # E1's write (evaluator.Evaluator._write) -> the registry entry it needs:
    # (object kind, member, access). Checked against hysys_com_facts.json on 1 Dec.
    "set_value": lambda h, m: (
        "material_stream" if h.object == "stream" else "tray_section",
        f"{m}.SetValue",
        "call",
    ),
    "ratio_flow": lambda h, m: ("material_stream", "MolarFlow.SetValue", "call"),
    "tee_split": lambda h, m: ("tee", "SplitsValue", "put"),
    "spec_goal": lambda h, m: ("column_specification", "GoalValue", "put"),
    "bed_length": lambda h, m: ("pfr", "TubeLengthValue", "put"),
}
"""The registry entry that E1's write of each kind uses (amendment 6, B-S2 item 5)."""

_OPERATION_KIND = {"tee_split": "tee", "bed_length": "pfr"}

DEFAULT_OBJECTIVES: tuple[Mapping[str, str], ...] = (
    {"id": "capex_MUSD", "direction": "min", "unit": "MUSD (CapEx, study estimate)"},
    {"id": "opex_MUSD_y", "direction": "min", "unit": "MUSD/y"},
    {"id": "co2e_kg_t", "direction": "min", "unit": "kg CO2e per tonne of product"},
)
"""The objectives of a file without a skeleton: the engine's three process objectives,
in its order (``engine.config.require_process_objectives``)."""


class A1InputError(ValueError):
    """Inputs A1 refuses before any model call (named, so the launcher can report it)."""


# -- the handbook table --------------------------------------------------------------


@dataclass(frozen=True)
class HandbookRow:
    row_id: str
    unit_kind: str
    slot: str
    quantity: str
    unit: str
    low: float | None
    high: float | None
    typical: float | None
    source: str
    locator: str
    marker: str

    def relevant(self, slot: Slot) -> bool:
        """Shown with the slot: the same unit kind (or ``any``) and the same slot."""
        return self.unit_kind in (slot.unit_kind, "any") and self.slot == slot.slot

    def fits(self, slot: Slot) -> bool:
        """May be cited for the slot: relevant and in the slot's unit."""
        return self.relevant(slot) and self.unit == slot.unit

    def bounds_slot(self, slot: Slot) -> bool:
        """Its ``low``-``high`` is a range of the slot's own quantity, so the bounds
        must lie inside it (most rows are a utility or a limit beside the slot)."""
        return self.fits(slot) and self.quantity == slot.quantity

    def as_prompt(self) -> dict[str, Any]:
        """The row as the model sees it: without its book and page, which stay in the
        table (no book citation enters a prompt; ``STRUCTURE.md`` 4.1, item 4)."""
        return {
            "row_id": self.row_id,
            "unit_kind": self.unit_kind,
            "slot": self.slot,
            "quantity": self.quantity,
            "unit": self.unit,
            "low": self.low,
            "high": self.high,
            "typical": self.typical,
        }


def _optional_number(text: str, where: str) -> float | None:
    text = (text or "").strip()
    if not text:
        return None
    try:
        value = float(text)
    except ValueError as error:
        raise A1InputError(f"{where}: {text!r} is not a number") from error
    if not math.isfinite(value):
        raise A1InputError(f"{where}: {text!r} is not finite")
    return value


def load_handbook(path: Path | str = HANDBOOK_CSV) -> tuple[HandbookRow, ...]:
    """The handbook rows (every one marked DEFAULT, with its source and locator). A
    missing file is an empty table."""
    path = Path(path)
    if not path.is_file():
        return ()
    rows: list[HandbookRow] = []
    with open(path, encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        if tuple(reader.fieldnames or ()) != HANDBOOK_COLUMNS:
            raise A1InputError(f"{path}: the columns must be {', '.join(HANDBOOK_COLUMNS)}")
        seen: set[str] = set()
        for number, raw in enumerate(reader, start=2):
            where = f"{path.name} line {number}"
            row_id = (raw["row_id"] or "").strip()
            if not row_id or row_id in seen:
                raise A1InputError(f"{where}: row_id blank or repeated")
            seen.add(row_id)
            if (raw["marker"] or "").strip() != "DEFAULT":
                raise A1InputError(f"{where}: every row is marked DEFAULT")
            if not (raw["source"] or "").strip() or not (raw["locator"] or "").strip():
                raise A1InputError(f"{where}: every row names its source and locator")
            low = _optional_number(raw["low"], f"{where} low")
            high = _optional_number(raw["high"], f"{where} high")
            if low is not None and high is not None and not low < high:
                raise A1InputError(f"{where}: low must be below high")
            rows.append(
                HandbookRow(
                    row_id=row_id,
                    unit_kind=raw["unit_kind"].strip(),
                    slot=raw["slot"].strip(),
                    quantity=raw["quantity"].strip(),
                    unit=raw["unit"].strip(),
                    low=low,
                    high=high,
                    typical=_optional_number(raw["typical"], f"{where} typical"),
                    source=raw["source"].strip(),
                    locator=raw["locator"].strip(),
                    marker="DEFAULT",
                )
            )
    return tuple(rows)


# -- inputs --------------------------------------------------------------------------


@dataclass(frozen=True)
class OperationInfo:
    type: str
    feeds: tuple[str, ...]
    products: tuple[str, ...]


@dataclass(frozen=True)
class Bed:
    """A plug-flow bed of ``physical.json`` (``STRUCTURE.md`` 4.6): its HYSYS name, its
    outlet stream, its flow area, its void fraction and its volume (each as read)."""

    hysys_name: str
    outlet: str
    area_m2: float
    void_fraction: float | None = None
    volume_m3: float | None = None


@dataclass(frozen=True)
class HandOverNote:
    """The ``values`` of the base folder's ``handover.json`` (``STRUCTURE.md`` 4.8): per
    (object kind, object name, member) the last write that was read back equal, with its
    value, unit, origin (``source``) and reference."""

    values: Mapping[tuple[str, str, str], Mapping[str, Any]]
    book: str | None
    sha256: str

    def value(self, object_kind: str, object_name: str, member: str) -> Mapping[str, Any] | None:
        return self.values.get((object_kind, object_name, member))


@dataclass(frozen=True)
class A1Inputs:
    """What ``load_base_inputs`` read from a plain base folder (and the skeleton).

    ``handover`` is None for a base folder without ``handover.json`` (a bench base); only
    then does ``bench_handle_table`` hold the D0 record's ``handle_table``. ``d0_columns``
    is the D0 record's ``columns`` (each column's stage count, D0's, for the held
    structural entry; on a bench base also its tray section)."""

    base_folder: Path
    case_name: str
    operations: Mapping[str, OperationInfo]
    base_reads: Mapping[str, float]
    product: Mapping[str, Any]
    index_sha256: str
    skeleton: Mapping[str, Any] | None = None
    skeleton_path: Path | None = None
    beds: tuple[Bed, ...] = ()
    recycles: tuple[str, ...] = ()
    handover: HandOverNote | None = None
    d0_columns: Mapping[str, Any] = field(default_factory=dict)
    bench_handle_table: Mapping[str, Any] = field(default_factory=dict)


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _read_json(path: Path, what: str) -> Any:
    try:
        return load_json(path)
    except (OSError, ValueError) as error:
        raise A1InputError(f"{what}: {error}") from error


def operations_of(d0_record: Mapping[str, Any]) -> dict[str, OperationInfo]:
    """The operations of a D0 record: its ``structure_operations`` (HYSYS name ->
    TypeName, feeds, products). On a base with a hand-over note A1 needs nothing else of
    the record."""
    given = d0_record.get("structure_operations") if isinstance(d0_record, Mapping) else None
    if not isinstance(given, Mapping):
        raise A1InputError("d0_record.json has no structure_operations")
    out: dict[str, OperationInfo] = {}
    for name, op in given.items():
        if not isinstance(op, Mapping) or not isinstance(op.get("type"), str):
            raise A1InputError(f"structure_operations.{name}: needs a type")
        feeds, products = op.get("feeds") or [], op.get("products") or []
        if not all(isinstance(x, str) for x in [*feeds, *products]):
            raise A1InputError(f"structure_operations.{name}: feeds and products are names")
        out[str(name)] = OperationInfo(op["type"], tuple(feeds), tuple(products))
    return out


def _beds_of(physical: Any) -> tuple[Bed, ...]:
    """The beds of ``physical.json``: each with a name, an outlet and a flow area above 0;
    ``void_fraction`` and ``volume_m3`` when given."""
    given = physical.get("beds") if isinstance(physical, Mapping) else None
    if given is None:
        return ()
    if not isinstance(given, list):
        raise A1InputError("physical.json: beds is a list")
    beds = []
    for i, bed in enumerate(given):
        where = f"physical.json beds[{i}]"
        if not isinstance(bed, Mapping) or not isinstance(bed.get("hysys_name"), str):
            raise A1InputError(f"{where}: needs its hysys_name")
        area = bed.get("area_m2")
        if not _finite(area) or not area > 0:
            raise A1InputError(f"{where}: area_m2 is a number above 0")
        optional = {}
        for key in ("void_fraction", "volume_m3"):
            value = bed.get(key)
            if value is not None and not _finite(value):
                raise A1InputError(f"{where}: {key} is a finite number")
            optional[key] = None if value is None else float(value)
        beds.append(Bed(bed["hysys_name"], str(bed.get("outlet") or ""), float(area), **optional))
    return tuple(beds)


def _recycles_of(lookup: Any) -> tuple[str, ...]:
    names = lookup.get("names") if isinstance(lookup, Mapping) else None
    recycles = names.get("recycle") if isinstance(names, Mapping) else None
    if recycles is None:
        return ()
    if not isinstance(recycles, list) or not all(isinstance(n, str) for n in recycles):
        raise A1InputError("lookup.json: names.recycle is a list of names")
    return tuple(recycles)


def _hand_over_note(path: Path) -> HandOverNote:
    """``handover.json``'s ``values``, keyed by (object kind, object name, member)."""
    note = _read_json(path, "handover.json")
    if not isinstance(note, Mapping) or note.get("format") != HANDOVER_FORMAT:
        raise A1InputError(f"{path}: not a hand-over note of format {HANDOVER_FORMAT}")
    given = note.get("values")
    if not isinstance(given, list):
        raise A1InputError(f"{path}: values is a list")
    values: dict[tuple[str, str, str], Mapping[str, Any]] = {}
    for i, entry in enumerate(given):
        if not isinstance(entry, Mapping) or any(k not in entry for k in HANDOVER_VALUE_KEYS):
            raise A1InputError(f"{path}: values[{i}] needs {', '.join(HANDOVER_VALUE_KEYS)}")
        key = (str(entry["object_kind"]), str(entry["object_name"]), str(entry["member"]))
        if key in values:
            raise A1InputError(f"{path}: values names {'/'.join(key)} twice")
        values[key] = dict(entry)
    book = note.get("book")
    return HandOverNote(values, str(book) if book is not None else None, _sha256_file(path))


def load_base_inputs(base_folder: Path | str, skeleton: Path | str | None = None) -> A1Inputs:
    """Read the plain base folder (``docs/optimization/sprint/BASE_FOLDER.md``;
    ``STRUCTURE.md`` 4.8): the index and its hashes, the gate record (status ok), the D0
    record's operations, the optional ``base_reads.json``, the beds of
    ``physical.json``, the Recycle names of ``lookup.json`` and the hand-over note
    ``handover.json`` (optional: a bench base has none); and the skeleton variables file
    when one is given (a bench test). ``base.hsc`` is never opened."""
    folder = Path(base_folder)
    index_path = folder / "plain_base.json"
    index = _read_json(index_path, "plain_base.json")
    if not isinstance(index, Mapping) or index.get("format") != PLAIN_BASE_FORMAT:
        raise A1InputError(f"{index_path}: not a plain base index of format {PLAIN_BASE_FORMAT}")
    if index.get("gate_status") != "ok":
        raise A1InputError(f"{index_path}: gate_status is not ok")
    files = index.get("files")
    hashes = index.get("sha256")
    optional = index.get("optional") or {}
    if not isinstance(files, Mapping) or not isinstance(hashes, Mapping) or not isinstance(optional, Mapping):
        raise A1InputError(f"{index_path}: files, sha256 and optional are objects")
    for key in ("gate_record", "d0_record"):
        if key not in files:
            raise A1InputError(f"{index_path}: files names no {key}")
    for name in [*files.values(), *optional.values()]:
        path = folder / str(name)
        if not path.is_file():
            raise A1InputError(f"{folder}: {name} is missing")
        if hashes.get(name) != _sha256_file(path):
            raise A1InputError(f"{folder}: the SHA-256 of {name} differs from plain_base.json")
    gate = _read_json(folder / files["gate_record"], "gate_record.json")
    if not isinstance(gate, Mapping) or gate.get("status") != "ok":
        raise A1InputError(f"{folder}: the gate record's status is not ok")
    d0_record = _read_json(folder / files["d0_record"], "d0_record.json")
    operations = operations_of(d0_record)
    handover = None
    if "handover" in optional:
        handover = _hand_over_note(folder / optional["handover"])
    beds: tuple[Bed, ...] = ()
    if "physical" in files:
        beds = _beds_of(_read_json(folder / files["physical"], "physical.json"))
    recycles: tuple[str, ...] = ()
    if "lookup" in files:
        recycles = _recycles_of(_read_json(folder / files["lookup"], "lookup.json"))
    d0_columns = dict(d0_record.get("columns") or {})  # D0's stage counts
    bench_handle_table: Mapping[str, Any] = {}
    if handover is None:  # a bench base: the D0 record alone gives the columns' specs
        bench_handle_table = dict(d0_record.get("handle_table") or {})
    base_reads: dict[str, float] = {}
    if "base_reads" in optional:
        raw = _read_json(folder / optional["base_reads"], "base_reads.json")
        if not isinstance(raw, Mapping):
            raise A1InputError("base_reads.json is one object")
        for key, value in raw.items():
            if not _finite(value):
                raise A1InputError(f"base_reads.json: {key} is not a finite number")
            base_reads[str(key)] = float(value)
    data = None
    skeleton_path = None
    if skeleton is not None:
        skeleton_path = Path(skeleton)
        data = _read_json(skeleton_path, "the skeleton variables file")
        try:
            parse_variables(data)
        except VariablesError as error:
            raise A1InputError(f"the skeleton variables file: {error}") from error
    return A1Inputs(
        base_folder=folder,
        case_name=str(index.get("case_name") or folder.name),
        operations=operations,
        base_reads=base_reads,
        product=dict(index.get("product") or {}),
        index_sha256=_sha256_file(index_path),
        skeleton=data,
        skeleton_path=skeleton_path,
        beds=beds,
        recycles=recycles,
        handover=handover,
        d0_columns=d0_columns,
        bench_handle_table=bench_handle_table,
    )


# -- slots ---------------------------------------------------------------------------


def _finite(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _member(member: str) -> str:
    head = ""
    for char in member.strip():
        if char.isalnum() or char == "_":
            head += char
        else:
            break
    return head or member.strip()


@dataclass(frozen=True)
class Slot:
    """One choice A1 asks for: a candidate variable (continuous) or a structural entry
    (integer, held during the search)."""

    id: str
    equipment: str
    kind: str  # "continuous" | "integer"
    unit: str
    handle: Mapping[str, Any]  # the hysys_handle as written into variables.json
    write_kind: str | None  # E1's write kind; None for a structural entry
    unit_kind: str  # the registry kind of the unit the slot belongs to, or "stream"
    slot: str  # the slot's name, e.g. outlet_temperature (matches the handbook's)
    quantity: str
    held: bool
    base_value: float
    base_source: str
    entry: Mapping[str, Any] = field(default_factory=dict)  # the skeleton's entry, if any
    origin: str | None = None  # the hand-over note's origin of the base value, if any
    context: Mapping[str, Any] | None = None  # e.g. a bed's flow area, shown to the model

    @property
    def structural(self) -> bool:
        return self.kind == "integer"

    def prompt_handle(self) -> dict[str, Any]:
        h = self.handle
        out = {"object": h.get("object"), "name": h.get("name"), "member": _member(str(h.get("member", "")))}
        for key in ("setter", "index", "spec"):
            if h.get(key) is not None:
                out[key] = h[key]
        if h.get("written_as") is not None:
            out["written_as_rule"] = True
        return out


def _quantity_and_slot(variable: Variable, kind: str, unit_kind: str) -> tuple[str, str]:
    member = _member(variable.hysys_handle.member)
    if kind == "tee_split":
        return "split_fraction", "split_fraction"
    if kind == "ratio_flow":
        return "feed_ratio", "feed_ratio"
    if kind == "bed_length":
        return "volume", "bed_volume"
    if kind == "spec_goal":
        spec = (variable.hysys_handle.spec or "").casefold()
        if "recovery" in spec:
            return "recovery", "recovery"
        if "reflux" in spec:
            return "reflux_ratio", "reflux_ratio"
        if "frac" in spec or "purity" in spec:
            return "mole_fraction", "product_fraction"
        return "spec_goal", "spec_goal"
    if member == "Temperature":
        return "temperature", "outlet_temperature" if unit_kind != "stream" else "temperature"
    if member == "Pressure":
        return "pressure", "outlet_pressure" if unit_kind != "stream" else "pressure"
    if member == "TopStagePressure":
        return "pressure", "top_pressure"
    if member == "MolarFlow":
        return "flow", "flow"
    return "other", member


def unit_kind_of(handle: Any, operations: Mapping[str, OperationInfo]) -> str:
    """The registry kind of the unit a handle belongs to: the operation itself, the
    column of a spec or tray section, or the unit that makes a stream; else "stream"."""
    name = str(handle.name)
    if handle.object == "operation":
        op = operations.get(name)
        return _kind(op.type) if op else "operation"
    if handle.object in ("column_spec", "tray_section"):
        column = name.split("/", 1)[0]
        op = operations.get(column)
        return _kind(op.type) if op else "column"
    if handle.object == "stream":
        makers = [op for op in operations.values() if name in op.products]
        if len(makers) == 1:
            return _kind(makers[0].type)
    return "stream"


def _kind(type_name: str) -> str:
    return KIND_OF_TYPE.get(type_name, type_name)


def registry_problems(variable: Variable, kind: str, registry: Registry, operations: Mapping[str, OperationInfo]) -> list[str]:
    """What keeps E1's write of this handle from a verified registry entry."""
    handle = variable.hysys_handle
    use = REGISTRY_USE[kind](handle, _member(handle.member))
    problems = registry.check([use])
    wanted = _OPERATION_KIND.get(kind)
    if wanted and handle.object == "operation" and handle.name in operations:
        found = unit_kind_of(handle, operations)
        if found != wanted:
            problems.append(f"{variable.id}: {handle.name} is a {found}, not a {wanted}")
    return problems


def base_read_keys(handle: Any, unit: str) -> list[str]:
    """The ``base_reads.json`` keys of a handle, most specific first: a column spec's
    name is ``<column>/<spec>``, a vector member's ``<member>[<index>]``."""
    member = _member(handle.member)
    keys = []
    if getattr(handle, "spec", None) is not None:
        keys.append(f"{handle.object}|{handle.name}/{handle.spec}|{member}|{unit}")
    if getattr(handle, "index", None) is not None:
        keys.append(f"{handle.object}|{handle.name}|{member}[{handle.index}]|{unit}")
    keys.append(f"{handle.object}|{handle.name}|{member}|{unit}")
    return keys


def _base_value(variable: Variable, inputs: A1Inputs, reader: Callable[[Any], Any] | None) -> tuple[float, str]:
    handle = variable.hysys_handle
    member = _member(handle.member)
    keys = base_read_keys(handle, variable.unit)
    key = keys[-1]
    for candidate in keys:
        if candidate in inputs.base_reads:
            return inputs.base_reads[candidate], "base_reads.json"
    if reader is not None:
        try:
            raw = reader(Read(object=handle.object, name=handle.name, member=member, unit=variable.unit))
        except Exception:  # a reader that cannot serve this handle: try the next source
            raw = None
        if _finite(raw) and raw != -32767:
            return float(raw), "reader"
    if variable.initial is not None and _finite(variable.initial):
        return float(variable.initial), "skeleton initial"
    raise A1InputError(
        f"{variable.id}: no base value (base_reads.json key {key!r}, the reader, the skeleton's initial)"
    )


def skeleton_slots(
    inputs: A1Inputs,
    reader: Callable[[Any], Any] | None,
    registry: Registry,
) -> list[Slot]:
    """The slots of the skeleton path: each candidate variable and structural entry."""
    if inputs.skeleton is None:
        raise A1InputError("the skeleton path needs a skeleton variables file")
    file = parse_variables(inputs.skeleton)
    raw_entries = {e["id"]: e for key in ("variables", "structural_tier") for e in inputs.skeleton.get(key, [])}
    slots: list[Slot] = []
    problems: list[str] = []
    for variable in file.all_variables():
        entry = dict(raw_entries[variable.id])
        handle = variable.hysys_handle
        unit_kind = unit_kind_of(handle, inputs.operations)
        if variable.kind == "continuous":
            try:
                kind = write_kind(variable)
            except EvaluatorError as error:
                problems.append(str(error))
                continue
            problems.extend(registry_problems(variable, kind, registry, inputs.operations))
            quantity, slot_name = _quantity_and_slot(variable, kind, unit_kind)
        else:
            kind, quantity, slot_name = None, "stage_count", "stage_count"
        try:
            base, source = _base_value(variable, inputs, reader)
        except A1InputError as error:
            problems.append(str(error))
            continue
        slots.append(
            Slot(
                id=variable.id,
                equipment=variable.equipment,
                kind=variable.kind,
                unit=variable.unit,
                handle=dict(entry["hysys_handle"]),
                write_kind=kind,
                unit_kind=unit_kind,
                slot=slot_name,
                quantity=quantity,
                held=variable.opposed_by is not None and len(variable.opposed_by) == 0,
                base_value=base,
                base_source=source,
                entry=entry,
            )
        )
    if problems:
        raise A1InputError(problems if len(problems) > 1 else problems[0])
    if not any(not s.structural for s in slots):
        raise A1InputError("the skeleton has no candidate variable")
    return slots


# -- the prompt ----------------------------------------------------------------------


def _without_prose(value: Any) -> Any:
    if isinstance(value, Mapping):
        return {k: _without_prose(v) for k, v in value.items() if k not in _PROSE_KEYS}
    if isinstance(value, list):
        return [_without_prose(v) for v in value]
    return value


def _rows_for(slot: Slot, rows: Sequence[HandbookRow]) -> list[HandbookRow]:
    """The rows shown with a slot."""
    return [row for row in rows if row.relevant(slot)]


def objectives_of(inputs: A1Inputs) -> list[Mapping[str, Any]]:
    """The skeleton's objectives, or the three process objectives without one."""
    if inputs.skeleton is not None and inputs.skeleton.get("objectives"):
        return list(inputs.skeleton["objectives"])
    return [dict(o) for o in DEFAULT_OBJECTIVES]


def constraints_of(inputs: A1Inputs) -> list[Mapping[str, Any]]:
    """The skeleton's constraints, or none without one."""
    return list((inputs.skeleton or {}).get("constraints") or [])


def build_input(
    inputs: A1Inputs,
    slots: Sequence[Slot],
    rows: Sequence[HandbookRow],
    answers: Mapping[str, Any] | None,
) -> dict[str, Any]:
    """Everything the prompt is built from (written to ``a1_input.json``)."""
    objectives = [
        {"id": o.get("id"), "direction": o.get("direction"), "unit": o.get("unit")}
        for o in objectives_of(inputs)
    ]
    constraints = [
        {k: v for k, v in _without_prose(c).items() if k != "class"}  # class follows kind
        for c in constraints_of(inputs)
    ]
    fitting = {row.row_id for slot in slots for row in _rows_for(slot, rows)}

    def variable(s: Slot) -> dict[str, Any]:
        out = {
            "id": s.id,
            "equipment": s.equipment,
            "unit": s.unit,
            "unit_kind": s.unit_kind,
            "slot": s.slot,
            "quantity": s.quantity,
            "handle": s.prompt_handle(),
            "write_kind": s.write_kind,
            "held": s.held,
            "base_value": s.base_value,
            "base_source": s.base_source,
            "handbook_rows": [row.row_id for row in _rows_for(s, rows)],
        }
        if s.origin is not None:
            out["base_origin"] = s.origin
        if s.context:
            out["context"] = dict(s.context)
        return out

    return {  # no case label: it never enters a prompt
        "format": INPUT_FORMAT,
        "path": "skeleton (bench test only)" if inputs.skeleton is not None else "slots",
        "hand_over_note": "handover.json" if inputs.handover is not None else BENCH_NOTE,
        "variables": [variable(s) for s in slots if not s.structural],
        "structural": [
            {
                "id": s.id,
                "equipment": s.equipment,
                "unit": s.unit,
                "handle": s.prompt_handle(),
                "base_value": s.base_value,
                "base_source": s.base_source,
            }
            for s in slots
            if s.structural
        ],
        "constraints": constraints,
        "objectives": objectives,
        "handbook_rows": [row.as_prompt() for row in rows if row.row_id in fitting],
        "answers": dict(answers) if answers else None,
    }


SYSTEM_PROMPT = f"""You are agent A1 of a simulator-in-the-loop optimizer of a chemical process flowsheet in Aspen HYSYS.
You decide which candidate variables the search varies and the bounds of every variable. Code reads every base value, checks your answer and writes the file; you choose only.

For each variable in "variables" give:
- keep: true to search it, false to hold it at its base value. A variable marked held: true stays held (keep false).
- lower and upper: the search bounds, in the variable's unit, with lower < base_value < upper strictly. Pressures, flows, volumes and ratios stay above 0; a split fraction stays strictly between 0 and 1; a temperature stays above {ABSOLUTE_ZERO_C} C.
- class: "heuristic" when a handbook row of the input supports the bounds (name it in handbook_row; the row must be listed for that variable and be in the variable's unit; when the row's quantity is the variable's own quantity, the bounds must lie inside its low-high range), else "guess" with handbook_row null. Never "hard". Most rows describe a utility or a limit beside the variable (a cooling-water temperature beside a cooler outlet temperature): use them to reason about the bounds.
- justification: one or two plain sentences on the range.
- confidence: from 0 to 1, how sure you are that the flowsheet converges and stays meaningful over the whole range.
- opposed_by: for a kept variable, the ids of the objectives or outcome constraints that pull it in opposite directions (moving it one way improves one of them and worsens another); this trade-off is why it is searched. For a held variable, an empty list.
For each entry in "structural" (an integer held during this search) give whole-number lower and upper with lower < base_value < upper.
A variable may carry base_origin (who set the base value when the base case was built: the user's sheet, a default row, a rule or an agent) and context. A reactor bed's variable is its volume in m3, written as the tube length (volume divided by the bed's flow area in context); its context also gives the void fraction.

Choose ranges wide enough to show the trade-offs and narrow enough that the base case still converges at the edges: stay inside the phase the base case is in, respect the constraints, and prefer the handbook rows where they fit. Hold a variable when no trade-off opposes it. {LEAVE_OUT_RULE}
Use each id exactly once. Answer with one JSON object that follows the schema."""


def build_user_prompt(data: Mapping[str, Any], related: str = "") -> str:
    """The user prompt; ``related``, the block of the tool's other cards (only when A1's cards
    are on), comes right after the handbook rows. Without it the prompt is as before."""
    lines = [
        "Objectives (all minimized unless stated):",
        json.dumps(data["objectives"], ensure_ascii=False),
        "Constraints (outcome entries are measured at every point):",
        json.dumps(data["constraints"], ensure_ascii=False),
        "Variables (the candidate slots; base_value is the base case's value):",
        json.dumps(data["variables"], ensure_ascii=False, indent=1),
        "Structural entries (integers, held during this search):",
        json.dumps(data["structural"], ensure_ascii=False),
        "Handbook rows (DEFAULT values with their sources; each slot lists the rows that fit it):",
        json.dumps(data["handbook_rows"], ensure_ascii=False, indent=1),
    ]
    if related:
        lines.append(related)
    if data.get("answers"):
        lines += ["User answers:", json.dumps(data["answers"], ensure_ascii=False)]
    lines.append("Give keep and bounds for every variable and bounds for every structural entry.")
    return "\n".join(lines)


def build_schema(slots: Sequence[Slot], card_ids: Sequence[str] = ()) -> dict[str, Any]:
    """The strict schema of one call: the ids are closed lists; a case without a
    structural entry has no ``structural`` list. With ``card_ids`` (the ids shown in a call
    whose cards are on), each variable gets the required field ``cards``, an enum of them;
    with none, the schema is as before."""
    variable_ids = [s.id for s in slots if not s.structural]
    structural_ids = [s.id for s in slots if s.structural]
    schema: dict[str, Any] = {
        "type": "object",
        "properties": {
            "variables": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "id": {"type": "string", "enum": variable_ids},
                        "keep": {"type": "boolean"},
                        "lower": {"type": "number"},
                        "upper": {"type": "number"},
                        "class": {"type": "string", "enum": list(CLASSES)},
                        "handbook_row": {"type": ["string", "null"]},
                        "justification": {"type": "string"},
                        "confidence": {"type": "number"},
                        "opposed_by": {"type": "array", "items": {"type": "string"}},
                    },
                    "required": [
                        "id", "keep", "lower", "upper", "class", "handbook_row",
                        "justification", "confidence", "opposed_by",
                    ],
                    "additionalProperties": False,
                },
            },
            "structural": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "id": {"type": "string", "enum": structural_ids},
                        "lower": {"type": "integer"},
                        "upper": {"type": "integer"},
                    },
                    "required": ["id", "lower", "upper"],
                    "additionalProperties": False,
                },
            },
        },
        "required": ["variables", "structural"],
        "additionalProperties": False,
    }
    if not structural_ids:
        del schema["properties"]["structural"]
        schema["required"] = ["variables"]
    field = cards_field(card_ids)
    if field is not None:
        item = schema["properties"]["variables"]["items"]
        item["properties"]["cards"] = field
        item["required"].append("cards")
    return schema


# -- checks and the file -------------------------------------------------------------


def _physical_problems(slot: Slot, lower: float, upper: float) -> list[str]:
    problems = []
    if slot.quantity in RATIO_SCALE and not lower > 0:
        problems.append(f"{slot.id}: a {slot.quantity} stays above 0 (lower {lower:g})")
    if slot.quantity in ("split_fraction", "recovery", "mole_fraction") and not (0 < lower and upper < 1):
        problems.append(f"{slot.id}: a {slot.quantity} stays strictly between 0 and 1")
    if slot.quantity == "temperature" and slot.unit == "C" and not lower > ABSOLUTE_ZERO_C:
        problems.append(f"{slot.id}: a temperature stays above {ABSOLUTE_ZERO_C} C")
    if slot.quantity == "reflux_ratio" and not lower > 0:
        problems.append(f"{slot.id}: a reflux ratio stays above 0")
    return problems


def not_offered_reason(slot: Slot) -> str | None:
    """Why the candidate list does not offer ``slot``, or None when it does (amendment 159,
    159.2, item 1 (a)). A slot is left out when its base value lies on the edge of the range
    that the check enforces for its kind, or beyond it: no bounds can then contain the base
    value strictly and pass the check, so no try could repair a choice of it. The test is the
    check's own :func:`_physical_problems` on the tightest bounds, the two numbers next to the
    base value: each of its rules bounds the lower from below or the upper from above, so when
    the tightest bounds fail every wider pair fails too. A base value that is not a finite
    number is left out as well, since no bounds contain it strictly. A structural entry, held
    during the search, is never left out here."""
    if slot.structural:
        return None
    base = float(slot.base_value)
    if math.isfinite(base) and not _physical_problems(
        slot, math.nextafter(base, -math.inf), math.nextafter(base, math.inf)
    ):
        return None
    return NOT_OFFERED_REASON.format(quantity=slot.quantity)


def offered_slots(slots: Sequence[Slot]) -> tuple[list[Slot], tuple[str, ...]]:
    """The candidate list that A1 shows the model, and the texts ``"<id>: <reason>"`` of the
    slots that it leaves out (:func:`not_offered_reason`), each in the slots' order."""
    offered: list[Slot] = []
    left_out: list[str] = []
    for slot in slots:
        reason = not_offered_reason(slot)
        if reason is None:
            offered.append(slot)
        else:
            left_out.append(f"{slot.id}: {reason}")
    return offered, tuple(left_out)


def candidate_list(slots: Sequence[Slot]) -> tuple[list[Slot], tuple[str, ...]]:
    """:func:`offered_slots`, refused with ``A1InputError`` when no variable slot is offered."""
    offered, left_out = offered_slots(slots)
    if not any(not s.structural for s in offered):
        raise A1InputError("no candidate slot is offered: " + "; ".join(left_out))
    return offered, left_out


def not_offered_entries(slots: Sequence[Slot]) -> list[dict[str, Any]]:
    """The entries of :data:`NOT_OFFERED_KEY`: for each slot that the candidate list leaves out
    (:func:`not_offered_reason`), in the slots' order, its ``id``, ``equipment``, ``quantity``,
    ``unit``, ``base_value`` and ``reason`` (amendment 164, 164.4, item 2)."""
    entries: list[dict[str, Any]] = []
    for slot in slots:
        reason = not_offered_reason(slot)
        if reason is not None:
            entries.append(
                {
                    "id": slot.id,
                    "equipment": slot.equipment,
                    "quantity": slot.quantity,
                    "unit": slot.unit,
                    "base_value": slot.base_value,
                    "reason": reason,
                }
            )
    return entries


NO_ANSWER = "no answer for "
"""The start of the check's problem that lists the variables with no answer."""


def _rejects(problem: str, variable_id: str) -> bool:
    """Whether ``problem`` is about the variable: it starts with the id (``"<id>: ..."``,
    ``"<id> is ..."``), or it lists the id after :data:`NO_ANSWER`. An id named later in a
    problem of another variable (an ``opposed_by`` entry, say) is not that variable's."""
    if problem.startswith((f"{variable_id}: ", f"{variable_id} ")):
        return True
    if problem.startswith(NO_ANSWER):
        return variable_id in [part.strip() for part in problem[len(NO_ANSWER):].split(",")]
    return False


def leave_out_lines(problems: Sequence[str], slots: Sequence[Slot]) -> list[str]:
    """For each variable of ``slots`` that a problem is about (:func:`_rejects`), in the slots'
    order, the line that leaving it out of the search is allowed (amendment 159, 159.2, item 1
    (b)). A structural entry gets none; the problems themselves are not changed."""
    return [
        LEAVE_OUT_LINE.format(id=slot.id)
        for slot in slots
        if not slot.structural and any(_rejects(problem, slot.id) for problem in problems)
    ]


def _entry_for(slot: Slot, lower: float, upper: float, *, keep: bool, klass: str, confidence: float,
               justification: str, opposed_by: Sequence[str], provenance: str) -> dict[str, Any]:
    base = {k: v for k, v in slot.entry.items()
            if k not in (*DROPPED_FROM_SKELETON, "initial", "provenance", "opposed_by")}
    base.update({
        "id": slot.id,
        "equipment": slot.equipment,
        "kind": slot.kind,
        "unit": slot.unit,
        "hysys_handle": dict(slot.handle),
        "lower": float(lower),
        "upper": float(upper),
        "initial": float(slot.base_value),
        "provenance": provenance,
        "confidence": float(confidence),
        "class": klass,
        "justification": justification,
        "opposed_by": list(opposed_by) if keep else [],
    })
    return base


def _structural_entry(slot: Slot, lower: int, upper: int) -> dict[str, Any]:
    base = {k: v for k, v in slot.entry.items() if k not in (*DROPPED_FROM_SKELETON, "initial")}
    base.update({"lower": float(lower), "upper": float(upper), "initial": float(slot.base_value)})
    return base


def _skeleton_rest(inputs: A1Inputs) -> dict[str, Any]:
    """The file's keys besides the variables: the skeleton's unchanged, or without one
    no constraint and the three process objectives."""
    if inputs.skeleton is None:
        return {"constraints": [], "objectives": [dict(o) for o in DEFAULT_OBJECTIVES]}
    return {k: v for k, v in inputs.skeleton.items() if k not in ("variables", "structural_tier")}


def check_file(data: Mapping[str, Any], inputs: A1Inputs, registry: Registry) -> list[str]:
    """The built file through the layer's own checks (brief section 4, step 3)."""
    try:
        file = parse_variables(data)
        check_ready_for_search(file)
    except VariablesError as error:
        return list(error.problems)
    problems = list(check_bounds(file))
    for variable in file.variables:
        try:
            kind = write_kind(variable)
        except EvaluatorError as error:
            problems.append(str(error))
            continue
        problems.extend(registry_problems(variable, kind, registry, inputs.operations))
    skeleton = inputs.skeleton or {}
    if "constraints" in skeleton and data.get("constraints") != skeleton.get("constraints"):
        problems.append("the skeleton's constraints changed")
    if not any(v.opposed_by for v in file.variables):
        problems.append("no variable is kept: keep at least one")
    return problems


def check_answer(
    answer: Mapping[str, Any],
    inputs: A1Inputs,
    slots: Sequence[Slot],
    rows: Sequence[HandbookRow],
    registry: Registry,
) -> tuple[dict[str, Any] | None, list[str]]:
    problems: list[str] = []
    by_id = {s.id: s for s in slots}
    table = {row.row_id: row for row in rows}
    names = {o.get("id") for o in objectives_of(inputs)}
    names |= {c.get("id") for c in constraints_of(inputs) if c.get("kind") == "outcome"}
    given = list(answer.get("variables") or [])
    structural = list(answer.get("structural") or [])  # absent when the case has none
    ids = [item.get("id") for item in given]
    wanted = [s.id for s in slots if not s.structural]
    for v in sorted({i for i in ids if ids.count(i) > 1}):
        problems.append(f"{v} is answered more than once")
    missing = [v for v in wanted if v not in ids]
    if missing:
        problems.append(f"{NO_ANSWER}{', '.join(missing)}")
    entries: dict[str, dict[str, Any]] = {}
    for item in given:
        slot = by_id.get(item.get("id"))
        if slot is None or slot.structural:
            problems.append(f"{item.get('id')!r} is not a variable slot")
            continue
        lower, upper = float(item["lower"]), float(item["upper"])
        keep = bool(item["keep"])
        if not lower < slot.base_value < upper:
            problems.append(
                f"{slot.id}: the bounds [{lower:g}, {upper:g}] must contain the base value "
                f"{slot.base_value:g} strictly (lower < base < upper)"
            )
        problems.extend(_physical_problems(slot, lower, upper))
        if slot.held and keep:
            problems.append(f"{slot.id} is held in the skeleton: keep must be false")
        klass = item.get("class")
        if klass not in CLASSES:
            problems.append(f"{slot.id}: class must be heuristic or guess, never {klass!r}")
        confidence = float(item.get("confidence", -1))
        if not 0 <= confidence <= 1:
            problems.append(f"{slot.id}: confidence must lie in [0, 1]")
        justification = str(item.get("justification") or "").strip()
        if not justification:
            problems.append(f"{slot.id}: the justification is empty")
        opposed = [str(n) for n in item.get("opposed_by") or []]
        if keep:
            if not opposed:
                problems.append(f"{slot.id}: a kept variable needs opposed_by (objective or outcome-constraint ids)")
            unknown = [n for n in opposed if n not in names]
            if unknown:
                problems.append(f"{slot.id}: opposed_by names no objective or outcome constraint: {', '.join(unknown)}")
        row_id = item.get("handbook_row")
        if row_id is not None:
            row = table.get(row_id)
            if row is None:
                problems.append(f"{slot.id}: handbook row {row_id!r} does not exist")
            elif not row.fits(slot):
                problems.append(
                    f"{slot.id}: handbook row {row_id} is for {row.unit_kind} {row.slot} in {row.unit}, "
                    f"not {slot.unit_kind} {slot.slot} in {slot.unit}"
                )
            elif row.bounds_slot(slot):
                if row.low is not None and lower < row.low:
                    problems.append(f"{slot.id}: lower {lower:g} is below row {row_id}'s low {row.low:g}")
                if row.high is not None and upper > row.high:
                    problems.append(f"{slot.id}: upper {upper:g} is above row {row_id}'s high {row.high:g}")
        elif klass == "heuristic":
            problems.append(f"{slot.id}: class heuristic needs a handbook_row; use guess without one")
        provenance = f"default:{row_id}" if row_id is not None else f"derived:a1 {slot.id}"
        entries[slot.id] = _entry_for(
            slot, lower, upper, keep=keep and not slot.held, klass=klass if klass in CLASSES else "guess",
            confidence=min(max(confidence, 0.0), 1.0), justification=justification or "-",
            opposed_by=opposed, provenance=provenance,
        )
    structural_entries: dict[str, dict[str, Any]] = {}
    wanted_structural = [s.id for s in slots if s.structural]
    given_structural = [item.get("id") for item in structural]
    if sorted(given_structural) != sorted(wanted_structural):
        problems.append(
            f"structural must answer exactly {', '.join(wanted_structural) or 'nothing (an empty list)'}"
        )
    for item in structural:
        slot = by_id.get(item.get("id"))
        if slot is None or not slot.structural:
            continue
        lower, upper = item["lower"], item["upper"]
        if not (float(lower).is_integer() and float(upper).is_integer()):
            problems.append(f"{slot.id}: whole-number bounds")
            continue
        if not lower < slot.base_value < upper or lower < 1:
            problems.append(f"{slot.id}: whole-number bounds with 1 <= lower < {slot.base_value:g} < upper")
        structural_entries[slot.id] = _structural_entry(slot, int(lower), int(upper))
    if problems:
        return None, [*problems, *leave_out_lines(problems, slots)]
    data = {
        "variables": [entries[s.id] for s in slots if not s.structural],
        "structural_tier": [structural_entries[s.id] for s in slots if s.structural],
        **_skeleton_rest(inputs),
    }
    problems = check_file(data, inputs, registry)
    if problems:
        return None, [*problems, *leave_out_lines(problems, slots)]
    return data, []


def fallback_file(
    inputs: A1Inputs, slots: Sequence[Slot], rows: Sequence[HandbookRow], registry: Registry
) -> tuple[dict[str, Any], tuple[str, ...]]:
    """The labelled fallback (module docstring); returns the file and the slots it held
    because no rule bounds them."""
    objectives = [o.get("id") for o in objectives_of(inputs)]
    variables, held = [], []
    for slot in slots:
        if slot.structural:
            continue
        lower, upper = _fallback_bounds(slot, rows)
        keep = not slot.held and lower is not None
        if lower is None:
            held.append(slot.id)  # no handbook range: held at its base value (K8)
            lower, upper = held_bounds(slot.base_value)
        skeleton_opposed = list(slot.entry.get("opposed_by") or [])
        variables.append(
            _entry_for(
                slot, lower, upper, keep=keep, klass="guess", confidence=FALLBACK_CONFIDENCE,
                justification="A1 fallback: the model's answer was not accepted; bounds by rule.",
                opposed_by=skeleton_opposed or objectives, provenance=FALLBACK_PROVENANCE,
            )
        )
    structural = []
    for slot in slots:
        if slot.structural:
            # held during every search: the neighbouring whole numbers, so that the file's
            # rule lower < initial < upper holds (no span invented around the base value)
            base = int(slot.base_value)
            structural.append(_structural_entry(slot, max(1, base - 1), base + 1))
    data = {"variables": variables, "structural_tier": structural, **_skeleton_rest(inputs)}
    return data, tuple(held)


def held_bounds(base: float) -> tuple[float, float]:
    """The formal bounds of a held variable (``HELD_SPAN_REL``): never searched."""
    span = max(abs(base) * HELD_SPAN_REL, HELD_SPAN_MIN)
    return base - span, base + span


def _fallback_bounds(slot: Slot, rows: Sequence[HandbookRow]) -> tuple[float | None, float | None]:
    """The range of a handbook row of the slot's own quantity that holds the base value
    strictly inside it and passes the physical checks; else ``(None, None)``: the slot is
    held at its base value (amendment 18, K8). A range that does not hold the base value
    bounds nothing here; no span is invented around a base value."""
    base = slot.base_value
    for row in _rows_for(slot, rows):
        if not row.bounds_slot(slot) or row.low is None or row.high is None:
            continue
        if not row.low < base < row.high:
            continue
        if not _physical_problems(slot, row.low, row.high):
            return row.low, row.high
    return None, None


# -- the call ------------------------------------------------------------------------


@dataclass(frozen=True)
class A1Call:
    """What one A1 call sends: ``a1_input.json``'s data, the prompts and the schema, with the
    retrieval's record (the call record's ``retrievals``) only when A1's cards are on."""

    data: dict[str, Any]
    system_prompt: str
    user_prompt: str
    schema: dict[str, Any]
    retrievals: dict[str, Any] | None = None


def _on_call(
    data: Mapping[str, Any], slots: Sequence[Slot], retrieval: Any, related: str, ids: Sequence[str], system: str
) -> A1Call:
    on = {**data, **card_inputs(retrieval)}
    return A1Call(on, system, build_user_prompt(on, related), build_schema(slots, ids), dict(retrieval.record))


def card_call(
    ctx: AgentContext, inputs: A1Inputs, slots: Sequence[Slot], rows: Sequence[HandbookRow], data: Mapping[str, Any]
) -> A1Call:
    """The call of A1 with its cards on (the page, section 5, step 2, with the words of amendment
    123): one query per pair of unit kind and slot, with the HYSYS type of the slot's equipment;
    the tool's other cards as the related block; the enum of a variable's cards is the
    retrieval's ids (``retrieval.ids``) that the model is shown: those of the related block and
    those that stand as a handbook row shown, so that no enum names a card that the model was not
    shown (the readers' e_a1cards-1, as the basis agent's site since c9d74ab5).

    K-S1's tool is imported here, only when on. Everything after the card lines is in this
    function's own try (amendment 123, 123.3, item (b)): on any exception the call runs with no
    card block and no field ``cards``, and its record is the failed retrieval's, with the
    ``seqs`` of a retrieval that had returned (the readers' e_a1cards-3). The card lines are read
    first, because a build may hold the file out (the page, section 6, item 6; 127.8, item 1)."""
    queries: list[Any] = []
    retrieval = None
    try:
        system = with_card_lines(SYSTEM_PROMPT, CARD_INSTRUCTIONS)
        from sketch2sim.optim.agents import handbook  # noqa: PLC0415 - only when on (the page, section 3, item 11)

        queries = list(
            handbook.a1_queries(
                (s.unit_kind, getattr(inputs.operations.get(s.equipment), "type", None), s.slot) for s in slots
            )
        )
        retrieval = retrieve_cards(ctx, CARD_SWITCH, queries)
        rows_shown = {row.row_id for s in slots for row in _rows_for(s, rows)}
        related, related_ids = handbook.block_without(retrieval, rows_shown)
        shown = rows_shown | (set(related_ids) if related else set())
        ids = tuple(card_id for card_id in retrieval.ids if card_id in shown)
        return _on_call(data, slots, retrieval, related, ids, system)
    except Exception as error:  # noqa: BLE001 - a retrieval never fails a run (the page, section 3, item 5)
        system = with_card_lines_where_read(SYSTEM_PROMPT, CARD_INSTRUCTIONS)
        return _on_call(data, slots, failed_retrieval(error, len(queries), retrieval), "", (), system)


@dataclass(frozen=True)
class A1Result:
    variables_json: dict
    outcome: AgentOutcome
    no_slot: tuple[str, ...] = ()
    held_by_fallback: tuple[str, ...] = ()
    fallback_problems: tuple[str, ...] = ()
    not_offered: tuple[str, ...] = ()  # "<id>: <reason>" of each slot left out of the candidate list


def propose(
    inputs: A1Inputs,
    ctx: AgentContext,
    *,
    reader: Callable[[Any], Any] | None,
    answers: Mapping[str, Any] | None = None,
    handbook: Sequence[HandbookRow] | None = None,
    registry: Registry | None = None,
) -> A1Result:
    """One A1 call: the slots, ``a1_input.json``, the model's answer checked in code, or
    the labelled fallback. Refuses a second call into a folder that holds
    ``a1_input.json`` (A1 runs once per run folder; a resume reuses the stored file). With
    A1's cards on (``ctx.cards`` names ``a1``), the call is :func:`card_call`'s.

    The model is shown the candidate list of :func:`offered_slots`, and its answer is checked
    against it; the fallback reads every slot, as before (amendment 159, 159.2, items 1 and
    3). A base whose every candidate is left out is refused before any call."""
    rows = tuple(load_handbook() if handbook is None else handbook)
    registry = registry or load_registry()
    if inputs.skeleton is None:
        from sketch2sim.optim.agents import a1_slots

        slots, no_slot = a1_slots.slots_for(inputs, reader, registry)
    else:
        slots, no_slot = skeleton_slots(inputs, reader, registry), ()
    offered, not_offered = candidate_list(slots)
    log_dir = Path(ctx.log_dir)
    input_path = log_dir / INPUT_FILE
    if input_path.exists():
        raise A1InputError(f"{input_path} exists: A1 ran in this folder already; reuse its variables.json")
    data = build_input(inputs, offered, rows, answers)
    left_out = not_offered_entries(slots)
    if left_out:  # a record of the slots left out; no prompt reads it (164.4, item 2)
        data[NOT_OFFERED_KEY] = left_out
    for forbidden in DROPPED_FROM_SKELETON:  # before any retrieval: a refused input asks none
        if _has_key(data, forbidden):
            raise A1InputError(f"the prompt input holds the key {forbidden!r}")
    if cards_on(ctx, CARD_SWITCH):
        call = card_call(ctx, inputs, offered, rows, data)
    else:
        call = A1Call(data, SYSTEM_PROMPT, build_user_prompt(data), build_schema(offered))
    data = call.data  # the two card keys, only when on (none of them is refused)
    log_dir.mkdir(parents=True, exist_ok=True)
    input_path.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    held_by_fallback: list[str] = []
    fallback_problems: list[str] = []

    def fallback(reason: str) -> dict[str, Any]:
        file, held = fallback_file(inputs, slots, rows, registry)  # every slot, as before (159.2, item 3)
        held_by_fallback.extend(held)
        fallback_problems.extend(check_file(file, inputs, registry))
        return file

    outcome = run_agent(
        agent=AGENT,
        ctx=ctx,
        system_prompt=call.system_prompt,
        user_prompt=call.user_prompt,
        schema=call.schema,
        schema_name=SCHEMA_NAME,
        validate=lambda answer: check_answer(answer, inputs, offered, rows, registry),
        fallback=fallback,
        retrievals=call.retrievals,
    )
    return A1Result(
        variables_json=outcome.value,
        outcome=outcome,
        no_slot=tuple(no_slot),
        held_by_fallback=tuple(held_by_fallback),
        fallback_problems=tuple(fallback_problems),
        not_offered=not_offered,
    )


def _has_key(value: Any, key: str) -> bool:
    if isinstance(value, Mapping):
        return key in value or any(_has_key(v, key) for v in value.values())
    if isinstance(value, list):
        return any(_has_key(v, key) for v in value)
    return False


__all__ = [
    "A1Call",
    "A1InputError",
    "A1Inputs",
    "A1Result",
    "AGENT",
    "BENCH_NOTE",
    "Bed",
    "CARD_INSTRUCTIONS",
    "CARD_SWITCH",
    "DROPPED_FROM_SKELETON",
    "HANDOVER_FORMAT",
    "HandOverNote",
    "KIND_OF_TYPE",
    "FALLBACK_CONFIDENCE",
    "FALLBACK_PROVENANCE",
    "HANDBOOK_COLUMNS",
    "HELD_SPAN_MIN",
    "HELD_SPAN_REL",
    "HANDBOOK_CSV",
    "HandbookRow",
    "INPUT_FILE",
    "LEAVE_OUT_LINE",
    "LEAVE_OUT_RULE",
    "NOT_OFFERED_KEY",
    "NOT_OFFERED_REASON",
    "REGISTRY_USE",
    "SYSTEM_PROMPT",
    "Slot",
    "build_input",
    "build_schema",
    "build_user_prompt",
    "candidate_list",
    "card_call",
    "check_answer",
    "check_file",
    "fallback_file",
    "held_bounds",
    "leave_out_lines",
    "load_base_inputs",
    "load_handbook",
    "not_offered_entries",
    "not_offered_reason",
    "offered_slots",
    "operations_of",
    "propose",
    "skeleton_slots",
    "unit_kind_of",
]
