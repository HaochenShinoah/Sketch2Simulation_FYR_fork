"""A1's slot path: the candidate slots of a base folder, without a skeleton file (stream
B-S2; ``STRUCTURE.md`` 4.8; brief B-S2, task 2).

A rule table gives each unit kind its candidate slots. It follows the degrees of freedom
that the builder's templates specify, so that a slot writes a value the base case already
specifies and never over-specifies a unit:

- heater, cooler: the outlet temperature on the product stream (their other degree of
  freedom is the pressure drop, so the outlet pressure is no slot);
- pump, compressor: the outlet pressure on the product stream;
- tee with two outlets: the split of outlet 0;
- column: the top-stage pressure on ``<column>/<tray section>``; each active
  specification of recovery or reflux type (the purity specification is pinned by the
  workbook); the stage count as a structural entry (held during the search);
- plug-flow bed (a bed of ``physical.json``): the bed volume in m3, which E1 writes as
  the tube length through the bed's flow area (write kind ``bed_length``, registry entry
  ``pfr`` ``TubeLengthValue``).

With the hand-over note (``handover.json``), a slot is offered only on a value that the
base specifies: the note's ``values`` hold the slot's (object kind, object name, member)
(:data:`NOTE_MEMBERS`), and a column's tray section and specifications are the note's. A
bed is specified also when ``physical.json`` holds its ``volume_m3``, the volume that the
reaction step wrote and read back itself (the door logs a step's calls without a
read-back, so the note may not hold the length). The stage count, held in the search, is
D0's: ``base_reads.json`` or the D0 record's ``columns``.
No slot is put on a Recycle's tear or estimate stream (the feeds and products of each
Recycle that ``lookup.json`` names, by the D0 record's ``structure_operations``).
Without the note (a bench base), the slots come from ``base_reads.json`` and the D0
record alone (its ``columns`` and ``handle_table``), and ``a1_input.json`` says so.

Only handle shapes that ``evaluator.write_kind`` accepts are made. An operation whose
type has no rule (a mixer, a flash drum, a valve, a Recycle, a type outside the table)
gets no slot and is listed in ``no_slot`` with its reason; so is a slot without a base
value. Base values: ``base_reads.json`` (keys ``<object>|<name>|<member>|<unit>``; for a
column specification the name is ``<column>/<spec name>``, for a tee the member is
``SplitsValue[<index>]``), then the note's value (a bed: ``volume_m3`` of
``physical.json`` first, else the note's tube length times the flow area), then, on a
bench base only, the reader.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Mapping
from typing import Any

from sketch2sim.optim.agents import a1_variables as a1
from sketch2sim.optim.evaluator import EvaluatorError, write_kind
from sketch2sim.optim.hysys.com_facts import Registry
from sketch2sim.optim.variables import VariablesError, parse_variables

OUTLET_T_KINDS = ("heater", "cooler")
OUTLET_P_KINDS = ("pump", "compressor")
SPEC_WORDS = ("recovery", "reflux")
"""Spec types or names that make a slot; a component-fraction (purity) spec does not."""

NOTE_MEMBERS: Mapping[str, tuple[str, str]] = {
    "outlet_temperature": ("material_stream", "Temperature.SetValue"),
    "outlet_pressure": ("material_stream", "Pressure.SetValue"),
    "split": ("tee", "SplitsValue"),
    "top_pressure": ("tray_section", "TopStagePressure.SetValue"),
    "spec_goal": ("column_specification", "GoalValue"),
    "spec_active": ("column_specification", "IsActive"),
    "bed_length": ("pfr", "TubeLengthValue"),
}
"""The (object kind, member) under which the builder's door logs the write of each slot
(the registry's names, as ``spec_loop``'s templates give them; a tray section is named
``<column>/<section>``, a specification ``<column>/<spec name>``)."""

NOTE_UNITS = {
    "outlet_temperature": ("C",),
    "outlet_pressure": ("kPa",),
    "split": ("", "-"),
    "top_pressure": ("kPa",),
    "spec_goal": ("", "-"),
    "bed_length": ("m", ""),
}
"""The units a note's value may carry for each slot (the slot's own unit)."""

BED_WRITTEN_AS = (
    "the bed volume in m3 divided by the bed's flow area (area_m2 of physical.json)"
    " gives TubeLengthValue in m"
)
TRAY_SECTION_DEFAULT = "Main Tower"
"""The tray section's name on a bench base whose D0 record names none."""

_ID_CHARS = re.compile(r"[^A-Za-z0-9_-]+")


def slot_id(*parts: str) -> str:
    """A variable id from HYSYS names: letters, digits, ``_`` and ``-`` only."""
    return "_".join(_ID_CHARS.sub("_", p).strip("_") for p in parts if p)


def _variable(entry: Mapping[str, Any]):
    key = "structural_tier" if entry.get("kind") == "integer" else "variables"
    data = {"variables": [], "structural_tier": [], "constraints": []}
    data[key] = [dict(entry)]
    file = parse_variables(data)
    return (file.structural_tier or file.variables)[0]


def recycle_streams(inputs: a1.A1Inputs) -> dict[str, str]:
    """Each stream that is a Recycle's tear (its feed) or estimate (its product), with
    the Recycle's name: the Recycles of ``lookup.json`` and every operation of type
    ``recycle``."""
    out: dict[str, str] = {}
    for name, op in inputs.operations.items():
        if name in inputs.recycles or a1._kind(op.type) == "recycle":
            for stream in (*op.feeds, *op.products):
                out.setdefault(stream, name)
    return out


def _note_specs(note: a1.HandOverNote, column: str) -> tuple[list[tuple[str, str]], list[str]]:
    """The (spec name, type word) of the column's specifications whose goal the note
    holds, of recovery or reflux type, and not switched off (a spec whose last
    ``IsActive`` write is false); and the reasons of those switched off."""
    kind, member = NOTE_MEMBERS["spec_goal"]
    active_kind, active_member = NOTE_MEMBERS["spec_active"]
    out, off = [], []
    for object_kind, name, written in note.values:
        if (object_kind, written) != (kind, member) or not name.startswith(f"{column}/"):
            continue
        spec = name[len(column) + 1:]
        if not any(w in spec.casefold() for w in SPEC_WORDS):
            continue
        active = note.value(active_kind, name, active_member)
        if active is not None and active.get("value") is False:
            off.append(f"{slot_id(column, spec)}: the specification is switched off in the base")
            continue
        out.append((spec, ""))
    return out, off


def _bench_specs(column_id: str, handle_table: Mapping[str, Any]) -> list[tuple[str, str]]:
    """The (name, type) of a bench base's column specs of recovery or reflux type, from
    the D0 record's handle table."""
    table = ((handle_table.get("units") or {}).get(column_id)) or {}
    specs = [
        (str(s.get("name")), str(s.get("type", "")))
        for s in table.get("specs") or []
        if isinstance(s, Mapping)
    ]
    return [(n, t) for n, t in specs if any(w in f"{n} {t}".casefold() for w in SPEC_WORDS)]


def _number(value: Any, pick: int | None) -> float | None:
    if pick is not None:
        if not isinstance(value, (list, tuple)) or len(value) <= pick:
            return None
        value = value[pick]
    return float(value) if a1._finite(value) else None


def slots_for(
    inputs: a1.A1Inputs, reader: Callable[[Any], Any] | None, registry: Registry
) -> tuple[list[a1.Slot], tuple[str, ...]]:
    """The slots of a base folder and the operations or slots that got none, with why."""
    note = inputs.handover
    beds = {bed.hysys_name: bed for bed in inputs.beds}
    excluded = recycle_streams(inputs)
    by_hysys = {
        str(c.get("hysys_name")): (cid, c)
        for cid, c in inputs.d0_columns.items()
        if isinstance(c, Mapping)
    }
    slots: list[a1.Slot] = []
    no_slot: list[str] = []
    seen_handles: set[tuple] = set()

    def base_of(
        obj: str,
        name: str,
        member: str,
        unit: str,
        *,
        rule: str | None,
        note_name: str | None = None,
        spec: str | None = None,
        index: int | None = None,
    ) -> tuple[float | None, str, str | None]:
        """(value, source or why not, the note's origin) of a slot's base value."""
        entry = None
        if note is not None:
            if rule is None:
                return None, "the hand-over note logs no write of this kind", None
            kind, written = NOTE_MEMBERS[rule]
            entry = note.value(kind, note_name or name, written)
            if entry is None:
                return None, "the hand-over note shows no specified value here", None
            if str(entry.get("unit") or "") not in NOTE_UNITS[rule]:
                return None, f"the note's value is in {entry.get('unit')!r}, not {NOTE_UNITS[rule][0]!r}", None
        origin = str(entry.get("source")) if entry is not None else None
        for key in a1.base_read_keys(_Handle(obj, name, member, spec, index), unit):
            if key in inputs.base_reads:
                return inputs.base_reads[key], "base_reads.json", origin
        if entry is not None:
            value = _number(entry.get("value"), index)
            if value is None:
                return None, "the note's value is not a number", None
            return value, "handover.json", str(entry.get("source"))
        if reader is not None and spec is None and index is None:
            from sketch2sim.optim.constraints import Read

            try:
                raw = reader(Read(object=obj, name=name, member=member, unit=unit))
            except Exception:  # a reader that cannot serve this handle: no base value
                raw = None
            if a1._finite(raw) and raw != -32767:
                return float(raw), "reader", None
        return None, "no base value in base_reads.json or from the reader", None

    def add(
        entry: dict[str, Any],
        quantity: str,
        slot_name: str,
        unit_kind: str,
        found: tuple[float | None, str, str | None],
        context: Mapping[str, Any] | None = None,
    ) -> None:
        label = entry["id"]
        base, source, origin = found
        if base is None:
            no_slot.append(f"{label}: {source}")
            return
        try:
            variable = _variable(entry)
        except VariablesError as error:
            no_slot.append(f"{label}: {error}")
            return
        kind = None
        if variable.kind == "continuous":
            try:
                kind = write_kind(variable)
            except EvaluatorError as error:
                no_slot.append(f"{label}: {error}")
                return
            problems = a1.registry_problems(variable, kind, registry, inputs.operations)
            if problems:
                no_slot.append(f"{label}: {'; '.join(problems)}")
                return
        handle_key = variable.hysys_handle.key()
        if handle_key in seen_handles:
            no_slot.append(f"{label}: the handle is another slot's")
            return
        seen_handles.add(handle_key)
        slots.append(
            a1.Slot(
                id=variable.id,
                equipment=variable.equipment,
                kind=variable.kind,
                unit=variable.unit,
                handle=dict(entry["hysys_handle"]),
                write_kind=kind,
                unit_kind=unit_kind,
                slot=slot_name,
                quantity=quantity,
                held=False,
                base_value=float(base),
                base_source=source,
                entry={k: v for k, v in entry.items() if k not in ("lower", "upper", "initial")},
                origin=origin,
                context=context,
            )
        )

    for name, op in inputs.operations.items():
        unit_kind = a1._kind(op.type)
        if unit_kind in OUTLET_T_KINDS + OUTLET_P_KINDS:
            if len(op.products) != 1:
                no_slot.append(f"{name}: {len(op.products)} product streams; the rule needs one")
                continue
            stream = op.products[0]
            if stream in excluded:
                no_slot.append(f"{name}: its product {stream} is a tear or estimate stream of {excluded[stream]}")
                continue
            if unit_kind in OUTLET_T_KINDS:
                member, unit, quantity, slot_name, tag = "Temperature", "C", "temperature", "outlet_temperature", "T_out"
            else:
                member, unit, quantity, slot_name, tag = "Pressure", "kPa", "pressure", "outlet_pressure", "P_out"
            found = base_of("stream", stream, member, unit, rule=slot_name)
            add(
                {
                    "id": slot_id(name, tag),
                    "equipment": name,
                    "kind": "continuous",
                    "unit": unit,
                    "hysys_handle": {"object": "stream", "name": stream, "member": member, "setter": "SetValue"},
                },
                quantity,
                slot_name,
                unit_kind,
                found,
            )
        elif unit_kind == "tee":
            if len(op.products) != 2:
                no_slot.append(f"{name}: a tee with {len(op.products)} outlets; E1 writes two")
                continue
            found = base_of("operation", name, "SplitsValue", "-", rule="split", index=0)
            add(
                {
                    "id": slot_id(name, "split"),
                    "equipment": name,
                    "kind": "continuous",
                    "unit": "-",
                    "hysys_handle": {"object": "operation", "name": name, "member": "SplitsValue", "index": 0},
                },
                "split_fraction",
                "split_fraction",
                "tee",
                found,
            )
        elif unit_kind == "column":
            _column_slots(name, note, by_hysys, inputs, base_of, add, no_slot)
        elif unit_kind == "pfr":
            bed = beds.get(name)
            if bed is None:
                no_slot.append(f"{name}: physical.json lists no bed of this name, so no flow area")
                continue
            found = _bed_base(name, bed, note, inputs.base_reads)
            context = {"flow_area_m2": bed.area_m2}
            if bed.void_fraction is not None:
                context["void_fraction"] = bed.void_fraction
            add(
                {
                    "id": slot_id(name, "V"),
                    "equipment": name,
                    "kind": "continuous",
                    "unit": "m3",
                    "hysys_handle": {
                        "object": "operation",
                        "name": name,
                        "member": "TubeLengthValue",
                        "written_as": BED_WRITTEN_AS,
                    },
                },
                "volume",
                "bed_volume",
                "pfr",
                found,
                context,
            )
        else:
            no_slot.append(f"{name}: no slot rule for the TypeName {op.type}")
    if not any(not s.structural for s in slots):
        raise a1.A1InputError("no candidate slot: " + "; ".join(no_slot))
    return slots, tuple(no_slot)


def _bed_base(
    name: str, bed: a1.Bed, note: a1.HandOverNote | None, base_reads: Mapping[str, float]
) -> tuple[float | None, str, str | None]:
    """A bed's base volume in m3. The base specifies it when ``physical.json`` holds its
    ``volume_m3`` (the volume that the reaction step wrote and read back, ``STRUCTURE.md``
    4.6) or, with the note, when the note holds the bed's tube length (in m). The value:
    ``volume_m3``, then ``base_reads.json``'s volume key, then the note's length times the
    flow area."""
    key = f"operation|{name}|TubeLengthValue|m3"
    origin = None
    length = None
    if note is not None:
        kind, member = NOTE_MEMBERS["bed_length"]
        entry = note.value(kind, name, member)
        if entry is None and bed.volume_m3 is None:
            return None, "neither physical.json's volume_m3 nor the hand-over note specifies it", None
        if entry is not None:
            if str(entry.get("unit") or "") not in NOTE_UNITS["bed_length"]:
                return None, f"the note's tube length is in {entry.get('unit')!r}, not 'm'", None
            origin = str(entry.get("source"))
            length = _number(entry.get("value"), None)
    if bed.volume_m3 is not None:
        return bed.volume_m3, "physical.json", origin
    if key in base_reads:
        return base_reads[key], "base_reads.json", origin
    if length is not None:
        return length * bed.area_m2, "handover.json", origin
    return None, "no bed volume in physical.json, base_reads.json or the note", None


class _Handle:
    """The fields of a handle that ``a1_variables.base_read_keys`` reads."""

    def __init__(self, obj: str, name: str, member: str, spec: str | None, index: int | None):
        self.object, self.name, self.member, self.spec, self.index = obj, name, member, spec, index


def _column_slots(name, note, by_hysys, inputs, base_of, add, no_slot) -> None:
    """The column's slots: its top-stage pressure, its active specs of recovery or reflux
    type, and its stage count (structural)."""
    if note is not None:
        kind, member = NOTE_MEMBERS["top_pressure"]
        sections = sorted(
            n for k, n, m in note.values if (k, m) == (kind, member) and n.startswith(f"{name}/")
        )
        if len(sections) != 1:
            no_slot.append(f"{name}: the hand-over note specifies the top pressure of {len(sections)} tray sections")
            section = None
        else:
            section = sections[0]
        specs, off = _note_specs(note, name)
        no_slot.extend(off)
        trays = (by_hysys.get(name, (None, {}))[1] or {}).get("trays")  # D0's count
    else:
        column_id, column = by_hysys.get(name, (None, None))
        if column is None:
            no_slot.append(f"{name}: the D0 record's columns do not name it")
            return
        section = f"{name}/{column.get('tray_section') or TRAY_SECTION_DEFAULT}"
        specs = _bench_specs(column_id, inputs.bench_handle_table)
        trays = column.get("trays")
    if section is not None:
        add(
            {
                "id": slot_id(name, "P_top"),
                "equipment": name,
                "kind": "continuous",
                "unit": "kPa",
                "hysys_handle": {"object": "tray_section", "name": section, "member": "TopStagePressure", "setter": "SetValue"},
            },
            "pressure",
            "top_pressure",
            "column",
            base_of("tray_section", section, "TopStagePressure", "kPa", rule="top_pressure"),
        )
    for spec, spec_type in specs:
        quantity = "recovery" if "recovery" in f"{spec} {spec_type}".casefold() else "reflux_ratio"
        add(
            {
                "id": slot_id(name, spec),
                "equipment": name,
                "kind": "continuous",
                "unit": "-",
                "hysys_handle": {"object": "column_spec", "name": name, "spec": spec, "member": "GoalValue"},
            },
            quantity,
            quantity,
            "column",
            base_of("column_spec", name, "GoalValue", "-", rule="spec_goal", note_name=f"{name}/{spec}", spec=spec),
        )
    if section is None:
        return
    key = f"tray_section|{section}|NumberOfTrays|stages"
    if key in inputs.base_reads:  # read from the gated base
        found = (inputs.base_reads[key], "base_reads.json", None)
    elif a1._finite(trays):  # the stage count is D0's, never a write of the door
        found = (float(trays), "d0_record.json columns", None)
    else:
        found = (None, "no stage count in base_reads.json or the D0 record's columns", None)
    add(
        {
            "id": slot_id(name, "N"),
            "equipment": name,
            "kind": "integer",
            "unit": "stages",
            "hysys_handle": {"object": "tray_section", "name": section, "member": "NumberOfTrays"},
        },
        "stage_count",
        "stage_count",
        "column",
        found,
    )


__all__ = [
    "BED_WRITTEN_AS",
    "NOTE_MEMBERS",
    "OUTLET_P_KINDS",
    "OUTLET_T_KINDS",
    "SPEC_WORDS",
    "recycle_streams",
    "slot_id",
    "slots_for",
]
