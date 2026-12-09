from __future__ import annotations

import json
import math
from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

from ..completion import component_key
from ..hysys.com_facts import Registry
from .answers import AnswerSheet
from .proposals import FRACTION_TOLERANCE, SOURCES, Proposal, check_proposal
from .templates import (
    CONDENSER,
    ENERGY,
    FEED,
    PRODUCT,
    REBOILER,
    RUN_ROWS,
    SEPARATOR_TYPES,
    SPEC,
    TEMPLATES,
    TRAY,
    UNIT,
    DefaultRow,
    Slot,
    by_service,
)

READER, FILLER = "reader", "builder"
SPEC_CLASSES = frozenset(
    {
        "temperature",
        "pressure",
        "pressure_drop",
        "purity",
        "stage_count",
        "feed_stage",
        "condenser_type",
        "property_package",
        "component_name",
    }
)
FEED_ONLY = frozenset({"flow", "composition"})
CLASSES = (
    "temperature",
    "pressure",
    "pressure_drop",
    "flow",
    "composition",
    "purity",
    "stage_count",
    "feed_stage",
    "condenser_type",
    "property_package",
    "component_name",
    "duty",
    "power",
    "reflux",
    "boil_up",
    "other",
)
REPAIR_MENU = (
    "change_one_value",
    "switch_spec_pair",
    "reset_and_run",
    "raise_cap_once",
    "stop",
)
DROPPED_FILE = "dropped_drawing_values.json"
CALL_REF = "the call's id"
PRESSURE_TO_KPA = {"kPa": 1.0, "bar": 100.0, "MPa": 1000.0}


def _nullable(kind: str) -> dict:
    return {"type": [kind, "null"]}


READER_SCHEMA = {
    "type": "object",
    "properties": {
        "values": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "place_kind": {
                        "type": "string",
                        "enum": ["stream", "unit", "column", "case"],
                    },
                    "label": {"type": "string"},
                    "role": {
                        "type": ["string", "null"],
                        "enum": ["feed", "product", "internal", None],
                    },
                    "port": {
                        "type": ["string", "null"],
                        "enum": ["inlet", "outlet", None],
                    },
                    "quantity": {"type": "string", "enum": list(CLASSES)},
                    "value": _nullable("number"),
                    "text": _nullable("string"),
                    "unit": {"type": "string"},
                },
                "required": [
                    "place_kind",
                    "label",
                    "role",
                    "port",
                    "quantity",
                    "value",
                    "text",
                    "unit",
                ],
                "additionalProperties": False,
            },
        }
    },
    "required": ["values"],
    "additionalProperties": False,
}

READER_SYSTEM = (
    "You read a process flow diagram. List every value printed on it: for each, where it is "
    "(a stream by its label with its role, a unit by its tag with the port, a column, or the "
    "whole case), its quantity class from the given list, its number or text, and its unit as "
    "printed. Do not compute, convert or guess a value; list only what is printed."
)


def kept_class(item: Mapping[str, Any]) -> bool:
    quantity = item.get("quantity")
    if quantity in SPEC_CLASSES:
        return True
    if quantity in FEED_ONLY:
        return item.get("place_kind") == "stream" and item.get("role") == "feed"
    return False


def filter_values(
    values: Sequence[Mapping[str, Any]], call_id: str
) -> tuple[list[dict], list[dict]]:
    kept, dropped = [], []
    for i, item in enumerate(values):
        if kept_class(item):
            kept.append({"id": f"d{i + 1:02d}", **dict(item)})
        else:
            dropped.append(
                {
                    "origin": "reader",
                    "call_id": call_id,
                    "place": {
                        k: item.get(k) for k in ("place_kind", "label", "role", "port")
                    },
                    "class": item.get("quantity"),
                    "unit": item.get("unit"),
                }
            )
    return kept, dropped


def write_dropped(run_folder: Path, entries: Sequence[Mapping[str, Any]]) -> Path:
    path = Path(run_folder) / DROPPED_FILE
    record = {"format": "b-s1-dropped-1", "entries": []}
    if path.is_file():
        record = json.loads(path.read_text(encoding="utf-8"))
    record["entries"].extend(dict(e) for e in entries)
    path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8", newline="\n")
    return path


def validate_reader(parsed: Any) -> tuple[list[dict] | None, list[str]]:
    values = parsed.get("values") if isinstance(parsed, Mapping) else None
    if not isinstance(values, list):
        return None, ["values must be a list"]
    problems = []
    for i, item in enumerate(values):
        if item.get("quantity") not in CLASSES:
            problems.append(
                f"values[{i}]: quantity {item.get('quantity')!r} is not a class"
            )
        if item.get("value") is None and item.get("text") is None:
            problems.append(f"values[{i}]: neither a number nor a text")
    return (None, problems) if problems else ([dict(v) for v in values], [])


@dataclass(frozen=True)
class SlotInstance:
    id: str
    slot: Slot
    unit: str
    hysys_type: str
    object_kind: str
    object_name: str
    products: tuple[str, ...] = ()

    def proposal(self, value: Any, source: str, ref: str) -> Proposal:
        return Proposal(
            self.object_kind,
            self.object_name,
            self.slot.member,
            self.slot.access,
            value,
            self.slot.unit,
            source,
            ref,
            self.id,
        )


@dataclass(frozen=True)
class UnitObjects:
    name: str
    hysys_type: str
    label: str
    feeds: tuple[str, ...] = ()
    products: tuple[str, ...] = ()
    energy: str | None = None


def instances_for(
    units: Sequence[UnitObjects],
    feeds: Mapping[str, str],
    *,
    partial_condenser: bool,
    spec_names: Mapping[str, str],
) -> list[SlotInstance]:
    out: list[SlotInstance] = []
    separator_feeds = {
        stream
        for unit in units
        if unit.hysys_type in SEPARATOR_TYPES
        for stream in unit.feeds
    }
    for stream, label in feeds.items():
        for slot in TEMPLATES["feed"]:
            out.append(
                SlotInstance(
                    f"{label}:{slot.name}",
                    slot,
                    stream,
                    "feed",
                    slot.object_kind,
                    stream,
                )
            )
    for unit in units:
        phase_change = not separator_feeds.isdisjoint(unit.products)
        template = TEMPLATES.get(unit.hysys_type, ())
        for slot in (by_service(s, phase_change=phase_change) for s in template):
            if slot.partial_only and not partial_condenser:
                continue
            if len(unit.products) < slot.min_products:
                continue
            if slot.target == PRODUCT:
                if len(unit.products) != 1:
                    continue
                name = unit.products[0]
            elif slot.target == ENERGY:
                if unit.energy is None:
                    continue
                name = unit.energy
            elif slot.target == UNIT:
                name = unit.name
            elif slot.target == TRAY:
                name = f"{unit.name}/Main Tower"
            elif slot.target == CONDENSER:
                name = f"{unit.name}/Condenser"
            elif slot.target == REBOILER:
                name = f"{unit.name}/Reboiler"
            elif slot.target == SPEC:
                spec = spec_names.get(slot.spec_role or "")
                if spec is None:
                    continue
                name = f"{unit.name}/{spec}"
            elif slot.target == FEED:
                continue
            else:
                raise ValueError(f"unknown slot target {slot.target!r}")
            out.append(
                SlotInstance(
                    f"{unit.label}:{slot.name}",
                    slot,
                    unit.name,
                    unit.hysys_type,
                    slot.object_kind,
                    name,
                    tuple(unit.products) if slot.name == "splits" else (),
                )
            )
    return out


def to_slot_unit(entry: Mapping[str, Any], slot: Slot) -> float | list[float] | None:
    value, unit = entry.get("value"), entry.get("unit")
    if value is None:
        return None
    if entry.get("quantity") == "composition" and entry.get("basis", "mole") != "mole":
        return None
    if slot.unit == "kPa" and unit in PRESSURE_TO_KPA:
        if (
            entry.get("quantity") == "pressure"
            and entry.get("pressure_basis") != "absolute"
        ):
            return None
        return float(value) * PRESSURE_TO_KPA[unit]
    if slot.unit == "kgmole/h" and unit == "kmol/h":
        return float(value)
    if slot.unit == "" and unit == "fraction":
        return value
    if slot.unit == unit:
        return value
    return None


@dataclass
class FillResult:
    proposals: list[Proposal] = field(default_factory=list)
    questions: list[dict[str, Any]] = field(default_factory=list)
    source: str = "fallback"
    call_id: str | None = None
    kept_ids: list[str] = field(default_factory=list)
    reader_call_id: str | None = None
    kept: dict[str, dict[str, Any]] = field(default_factory=dict)

    @property
    def call_ids(self) -> list[str]:
        return [c for c in (self.reader_call_id, self.call_id) if c]

    def record(self) -> dict[str, Any]:
        return {
            "source": self.source,
            "call_id": self.call_id,
            "proposals": [p.record() for p in self.proposals],
            "questions": self.questions,
            "kept_ids": list(self.kept_ids),
        }


def fallback_fill(
    instances: Sequence[SlotInstance],
    answers_by_slot: Mapping[str, Mapping[str, Any]],
    defaults: Mapping[str, DefaultRow],
    *,
    composition_order: Sequence[str] = (),
) -> FillResult:
    result = FillResult()
    filled_groups: set[tuple[str, str]] = set()
    for inst in instances:
        group = (inst.unit, inst.slot.group) if inst.slot.group else None
        if group and group in filled_groups:
            continue
        entry = answers_by_slot.get(inst.id)
        if entry is not None:
            value = to_slot_unit(entry, inst.slot)
            unmet = ""
            if inst.slot.name == "composition" and isinstance(value, Mapping):
                met, unmet = composition_names(value, composition_order)
                value = None if met is None else _in_order(met, composition_order)
            if value is not None:
                result.proposals.append(inst.proposal(value, "answer", entry["id"]))
                if group:
                    filled_groups.add(group)
                continue
            result.questions.append(
                {
                    "slot": inst.id,
                    "object": inst.object_name,
                    "quantity": inst.slot.quantity,
                    "unit": inst.slot.unit,
                    "answer": entry.get("id"),
                    "why": (
                        "the answer's composition gives no vector in the case's"
                        f" component order: {unmet}"
                        if unmet
                        else "the answer's unit or basis"
                        f" ({entry.get('unit')!r}, {entry.get('basis') or entry.get('pressure_basis')!r})"
                        f" is not written as {inst.slot.unit!r} by arithmetic alone"
                    ),
                }
            )
            continue
        row = defaults.get(inst.slot.default) if inst.slot.default else None
        if row is not None and row.value is not None:
            result.proposals.append(inst.proposal(row.value, "DEFAULT", row.id))
            continue
        if row is not None and row.rule == "keep_hysys_default":
            continue
        if group and any(
            i.unit == inst.unit
            and i.slot.group == inst.slot.group
            and answers_by_slot.get(i.id)
            for i in instances
        ):
            continue
        result.questions.append(
            {
                "slot": inst.id,
                "object": inst.object_name,
                "quantity": inst.slot.quantity,
                "unit": inst.slot.unit,
            }
        )
    return result


FILLER_SYSTEM = (
    "You fill the degrees of freedom of a process simulation. For each slot, give one value in "
    "the slot's unit with its source: 'answer' (cite the answer id), 'drawing' (cite the kept "
    "drawing value id), 'DEFAULT' (cite the defaults row id), or 'llm' (your own engineering "
    "choice, with a reason). Of the slots of one group fill exactly one. A composition slot "
    "takes `values`: one fraction for each component, in the order of the slot's "
    "`components`. A tee's splits slot takes `values`: one fraction for each product, in the "
    "order of the slot's `products`. Use only the numbers given to you or your own "
    "engineering judgement; never invent a printed value."
)

FILLER_SCHEMA = {
    "type": "object",
    "properties": {
        "proposals": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "slot_id": {"type": "string"},
                    "value": _nullable("number"),
                    "values": {"type": ["array", "null"], "items": {"type": "number"}},
                    "unit": {"type": "string"},
                    "source": {"type": "string", "enum": list(SOURCES)},
                    "ref": {"type": "string"},
                    "reason": {"type": "string"},
                },
                "required": [
                    "slot_id",
                    "value",
                    "values",
                    "unit",
                    "source",
                    "ref",
                    "reason",
                ],
                "additionalProperties": False,
            },
        },
        "repair": {"type": ["string", "null"], "enum": [*REPAIR_MENU, None]},
    },
    "required": ["proposals", "repair"],
    "additionalProperties": False,
}


LIMIT_KEYS = ("id", "quantity", "unit_label", "bound", "value", "unit")
LIMITS_NOTE = (
    "A unit with a stated limit must be able to work inside it. When you choose a value"
    " for a stream that enters such a unit, leave room for the change that the unit"
    " itself makes: a reaction that releases heat raises the temperature of its stream,"
    " and a reaction that takes up heat lowers it."
    " Where the limit is a temperature limit on a reactor built of beds, and the"
    " reaction moves a bed's outlet toward that limit, the loop changes the size of"
    " each bed to bring the bed's outlet close to the limit, and where a larger bed no"
    " longer changes the outlet, that bed ends short of the limit. So the change to"
    " leave room for is the change in the one bed that the stream enters, not in the"
    " whole reactor: with too much room that bed may grow very large and still end"
    " short of the limit, and with very little room it may stay small and convert"
    " little. Work out that change for the whole stream that enters the bed, with"
    " everything that a recycle returns to it: it can be much smaller than for the"
    " fresh feed alone."
)


def limit_rows(limits: Sequence[Any]) -> list[dict[str, Any]]:
    return [{key: getattr(x, key) for key in LIMIT_KEYS} for x in limits]


def entered(pairs: Sequence[tuple[str, str]]) -> str | list[str] | None:
    labels = sorted({label for label, _ in pairs})
    if not labels:
        return None
    return labels[0] if len(labels) == 1 else labels


def entered_part(
    pairs: Sequence[tuple[str, str]], operations: Mapping[str, Collection[str]]
) -> str | list[str] | None:
    labels = {label for label, _ in pairs}
    if len(labels) != 1 or len(operations.get(next(iter(labels)), ())) < 2:
        return None
    names = sorted({name for _, name in pairs})
    return names[0] if len(names) == 1 else names


def filler_prompt(
    instances: Sequence[SlotInstance],
    answers: Sequence[Mapping[str, Any]],
    kept: Sequence[Mapping[str, Any]],
    defaults: Mapping[str, DefaultRow],
    *,
    report: Mapping[str, Any] | None = None,
    composition_order: Sequence[str] = (),
    limits: Sequence[Any] = (),
    enters: Mapping[str, Sequence[tuple[str, str]]] | None = None,
    operations: Mapping[str, Collection[str]] | None = None,
) -> str:
    to_unit = (enters or {}) if limits else {}
    parts = (operations or {}) if limits else {}
    slots: list[dict[str, Any]] = []
    for i in instances:
        shown: dict[str, Any] = {
            "slot_id": i.id,
            "object": i.object_name,
            "quantity": i.slot.quantity,
            "unit": i.slot.unit,
            "range": [i.slot.lo, i.slot.hi],
            "group": i.slot.group,
            "default_row": i.slot.default,
        }
        if i.slot.name == "composition" and composition_order:
            shown["components"] = list(composition_order)
        if i.slot.name == "splits" and i.products:
            shown["products"] = list(i.products)
        pairs = to_unit.get(i.id, ())
        label = entered(pairs)
        if label is not None:
            shown["enters"] = label
            part = entered_part(pairs, parts)
            if part is not None:
                shown["enters_part"] = part
        slots.append(shown)
    payload: dict[str, Any] = {
        "slots": slots,
        "answers": [
            {
                k: a.get(k)
                for k in (
                    "id",
                    "quantity",
                    "location",
                    "value",
                    "unit",
                    "basis",
                    "pressure_basis",
                    "derived",
                )
                if k in a
            }
            for a in answers
        ],
        "drawing_values": [dict(k) for k in kept],
        "defaults": [
            {"id": r.id, "value": r.value, "unit": r.unit, "rule": r.rule}
            for r in defaults.values()
            if r.id not in RUN_ROWS
        ],
    }
    if limits:
        payload["limits"] = limit_rows(limits)
        payload["limits_note"] = LIMITS_NOTE
    if report is not None:
        payload["unsolved"] = dict(report)
        payload["repair_menu"] = list(REPAIR_MENU)
    return json.dumps(payload, indent=1, default=str)


def validate_filler(
    parsed: Any,
    instances: Sequence[SlotInstance],
    registry: Registry,
    defaults: Mapping[str, DefaultRow],
    answers: Mapping[str, Mapping[str, Any]],
    kept: Mapping[str, Mapping[str, Any]],
    *,
    composition_order: Sequence[str] = (),
    answers_by_slot: Mapping[str, Mapping[str, Any]] | None = None,
) -> tuple[list[Proposal] | None, list[str]]:
    items = parsed.get("proposals") if isinstance(parsed, Mapping) else None
    if not isinstance(items, list):
        return None, ["proposals must be a list"]
    by_id = {i.id: i for i in instances}
    problems: list[str] = []
    proposals: list[Proposal] = []
    seen: dict[str, int] = {}
    for n, item in enumerate(items):
        inst = by_id.get(item.get("slot_id"))
        if inst is None:
            problems.append(f"proposals[{n}]: no slot {item.get('slot_id')!r}")
            continue
        seen[inst.id] = seen.get(inst.id, 0) + 1
        value = (
            item.get("values") if item.get("values") is not None else item.get("value")
        )
        proposal = Proposal(
            inst.object_kind,
            inst.object_name,
            inst.slot.member,
            inst.slot.access,
            value,
            item.get("unit", ""),
            item.get("source", ""),
            CALL_REF if item.get("source") == "llm" else item.get("ref", ""),
            inst.id,
        )
        problems += [
            f"{inst.id}: {p}"
            for p in check_proposal(proposal, registry, inst.slot, defaults)
        ]
        problems += citation_problems(
            proposal,
            inst.slot,
            {"answer": answers, "drawing": kept},
            composition_order=composition_order,
            label=inst.id,
        )
        problems += answer_conflict(
            proposal,
            inst.slot,
            (answers_by_slot or {}).get(inst.id),
            composition_order=composition_order,
            label=inst.id,
        )
        if (
            proposal.source in ("llm", "repair")
            and not str(item.get("reason", "")).strip()
        ):
            problems.append(f"{inst.id}: an llm value needs its reason")
        proposals.append(proposal)
    groups: dict[tuple[str, str], list[str]] = {}
    for inst in instances:
        if inst.slot.group:
            groups.setdefault((inst.unit, inst.slot.group), []).append(inst.id)
    for inst in instances:
        count = seen.get(inst.id, 0)
        if count > 1:
            problems.append(f"{inst.id}: filled {count} times")
        row = defaults.get(inst.slot.default) if inst.slot.default else None
        optional = row is not None and row.rule == "keep_hysys_default"
        if inst.slot.group:
            filled = sum(seen.get(i, 0) for i in groups[(inst.unit, inst.slot.group)])
            if filled != 1 and inst.id == groups[(inst.unit, inst.slot.group)][0]:
                problems.append(
                    f"{inst.unit}: fill exactly one slot of the group {inst.slot.group!r}, not {filled}"
                )
        elif count == 0 and not optional:
            problems.append(f"{inst.id}: not filled")
    return (None, problems) if problems else (proposals, [])


CITING = ("answer", "drawing", "web", "user_added")


def citation_problems(
    proposal: Proposal,
    slot: Slot,
    cited: Mapping[str, Mapping[str, Mapping[str, Any]]],
    *,
    composition_order: Sequence[str] = (),
    label: str = "",
) -> list[str]:
    if proposal.source not in CITING:
        return []
    at = f"{label or proposal.slot}: "
    entry = (cited.get(proposal.source) or {}).get(proposal.ref)
    if proposal.source in ("answer", "user_added"):
        want = None if entry is None else to_slot_unit(entry, slot)
        if slot.name == "composition" and isinstance(want, Mapping):
            want = composition_vector(want, composition_order)
        same = (
            _same_fractions(want, proposal.value)
            if slot.name == "composition"
            else _same(want, proposal.value)
        )
        if want is None or not same:
            word = "answer" if proposal.source == "answer" else "the added answer"
            return [
                f"{at}the value does not equal {word} {proposal.ref!r} in {slot.unit!r}"
                + _order_note(slot, composition_order)
            ]
        return []
    if entry is None or not _same(entry.get("value"), proposal.value):
        what = "kept drawing value" if proposal.source == "drawing" else "web value"
        return [f"{at}the value does not equal the {what} {proposal.ref!r}"]
    return []


def _order_note(slot: Slot, composition_order: Sequence[str]) -> str:
    if slot.name != "composition" or not composition_order:
        return ""
    return f"; a composition's values follow the case's component order {list(composition_order)}"


def composition_names(
    value: Mapping[str, Any], composition_order: Sequence[str]
) -> tuple[dict[str, float] | None, str]:
    if not composition_order:
        return None, "the case has no component order"
    by_name = {c: c for c in composition_order}
    by_key: dict[str, str] = {}
    for c in composition_order:
        by_key.setdefault(component_key(c), c)
    met: dict[str, float] = {}
    for name, fraction in value.items():
        if not _fractions([fraction]):
            return None, f"the fraction of {name!r} is not a number"
        component = by_name.get(name) or by_key.get(component_key(str(name)))
        if component is None:
            if abs(fraction) <= FRACTION_TOLERANCE:
                continue
            return None, (
                f"{name!r} meets no component of the case's order"
                f" {list(composition_order)}"
            )
        if fraction == 0:
            continue
        if component in met:
            return None, f"two of the answer's names meet the component {component!r}"
        met[component] = float(fraction)
    return met, ""


def composition_vector(value: Any, composition_order: Sequence[str]) -> Any:
    if not isinstance(value, Mapping):
        return value
    met, _ = composition_names(value, composition_order)
    return None if met is None else _in_order(met, composition_order)


def _in_order(
    met: Mapping[str, float], composition_order: Sequence[str]
) -> list[float]:
    return [float(met.get(c, 0.0)) for c in composition_order]


def answer_conflict(
    proposal: Proposal,
    slot: Slot,
    answer: Mapping[str, Any] | None,
    *,
    composition_order: Sequence[str] = (),
    label: str = "",
) -> list[str]:
    if slot.name != "composition" or answer is None:
        return []
    if proposal.source == "user_added" or (
        proposal.source == "answer" and proposal.ref == answer.get("id")
    ):
        return []
    want = composition_vector(to_slot_unit(answer, slot), composition_order)
    got = proposal.value
    if not _fractions(want) or not _fractions(got) or _same_fractions(want, got):
        return []
    at = f"{label or proposal.slot}: "
    return [
        f"{at}answer {answer.get('id')!r} gives this slot's composition: cite it (source"
        " 'answer') or give the same values" + _order_note(slot, composition_order)
    ]


def _fractions(value: Any) -> bool:
    return isinstance(value, (list, tuple)) and all(
        isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)
        for v in value
    )


def _same_fractions(a: Any, b: Any) -> bool:
    return (
        _fractions(a)
        and _fractions(b)
        and len(a) == len(b)
        and all(abs(x - y) <= FRACTION_TOLERANCE for x, y in zip(a, b))
    )


def _same(a: Any, b: Any) -> bool:
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        return len(a) == len(b) and all(_same(x, y) for x, y in zip(a, b))
    if (
        isinstance(a, (int, float))
        and isinstance(b, (int, float))
        and not isinstance(a, bool)
    ):
        return math.isclose(float(a), float(b), rel_tol=1e-9, abs_tol=1e-12)
    return a == b


def answer_entries(sheet: AnswerSheet) -> dict[str, Mapping[str, Any]]:
    return {entry["id"]: entry for _, entry in sheet.entries() if entry.get("id")}


def fill(
    *,
    run_agent: Callable[..., Any],
    ctx: Any,
    run_folder: Path,
    image_b64: str | None,
    instances: Sequence[SlotInstance],
    sheet: AnswerSheet,
    answers_by_slot: Mapping[str, Mapping[str, Any]],
    registry: Registry,
    defaults: Mapping[str, DefaultRow],
    composition_order: Sequence[str] = (),
    report: Mapping[str, Any] | None = None,
    log: Callable[[str, dict], None] = lambda e, r: None,
    extra_answers: Mapping[str, Mapping[str, Any]] | None = None,
    drawing_to_builder: bool = False,
    limits: Sequence[Any] = (),
    enters: Mapping[str, Sequence[tuple[str, str]]] | None = None,
    operations: Mapping[str, Collection[str]] | None = None,
) -> FillResult:
    kept: list[dict] = []
    reader_call_id: str | None = None
    if image_b64 is not None:
        reader = run_agent(
            agent=READER,
            ctx=ctx,
            system_prompt=READER_SYSTEM,
            user_prompt="List every printed value with the classes: "
            + ", ".join(CLASSES),
            schema=READER_SCHEMA,
            schema_name="drawing_values",
            validate=validate_reader,
            fallback=lambda reason: [],
            images_b64=(image_b64,),
        )
        reader_call_id = reader.call_id
        kept, dropped = filter_values(reader.value or [], reader.call_id)
        write_dropped(run_folder, dropped)
        log(
            "reader",
            {
                "call_id": reader.call_id,
                "source": reader.source,
                "kept": len(kept),
                "dropped": len(dropped),
            },
        )
    entries = answer_entries(sheet)
    entries.update({k: dict(v) for k, v in (extra_answers or {}).items()})
    kept_by_id = {k["id"]: k for k in kept}
    prompt = filler_prompt(
        instances,
        list(entries.values()),
        kept,
        defaults,
        report=report,
        composition_order=composition_order,
        limits=limits,
        enters=enters,
        operations=operations,
    )
    fallback = fallback_fill(
        instances, answers_by_slot, defaults, composition_order=composition_order
    )
    outcome = run_agent(
        agent=FILLER,
        ctx=ctx,
        system_prompt=FILLER_SYSTEM,
        user_prompt=prompt,
        schema=FILLER_SCHEMA,
        schema_name="slot_values",
        validate=lambda parsed: validate_filler(
            parsed,
            instances,
            registry,
            defaults,
            entries,
            kept_by_id,
            composition_order=composition_order,
            answers_by_slot=answers_by_slot,
        ),
        fallback=lambda reason: fallback.proposals,
        images_b64=(image_b64,) if drawing_to_builder and image_b64 else (),
    )
    proposals = [
        replace(p, ref=outcome.call_id)
        if outcome.source == "llm" and p.source == "llm" and outcome.call_id
        else p
        for p in outcome.value or []
    ]
    result = FillResult(
        proposals,
        [] if outcome.source == "llm" else fallback.questions,
        outcome.source,
        outcome.call_id,
        sorted(kept_by_id),
        reader_call_id,
        kept=dict(kept_by_id),
    )
    log(
        "filler",
        {
            "call_id": outcome.call_id,
            "source": outcome.source,
            "proposals": len(result.proposals),
            "questions": len(result.questions),
        },
    )
    return result
