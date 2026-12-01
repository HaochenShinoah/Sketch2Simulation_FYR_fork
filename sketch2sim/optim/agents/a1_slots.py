"""A1's slot path: the candidate slots of a new case that has no skeleton file (stream
B-S2; brief section 4, step 3; amendment 3, A-S1 item 2).

A rule table gives each unit kind its candidate slots. It follows the degrees of freedom
that stream B-S1's spec-loop templates specify (BRIEF_B-S1_spec_loop.md, step 5), so that
a slot writes a value the base case already specifies and never over-specifies a unit:

- heater, cooler: the outlet temperature on the product stream (their other degree of
  freedom is the pressure drop, so the outlet pressure is no slot);
- pump, compressor: the outlet pressure on the product stream;
- tee with two outlets: the split of outlet 0;
- column: the top-stage pressure on ``<column>/<tray section>``; each active spec of
  recovery or reflux type (the purity spec is pinned by the workbook); the stage count
  as a structural entry (held during the search).

Only handle shapes that ``evaluator.write_kind`` accepts are made. Unit kinds come from
the D0 record's ``structure_operations`` through ``specification.KIND_OF_TYPE``; an
operation whose TypeName has no rule (a mixer, a flash drum, a valve, a TypeName outside
the table) gets no slot and is listed in ``no_slot`` with its reason. Base values come
from ``base_reads.json`` (keys ``<object>|<name>|<member>|<unit>``; for a column spec the
name is ``<column>/<spec name>``, for a tee the member is ``SplitsValue[<index>]``) or
the reader; a slot without one is listed in ``no_slot`` too.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

from sketch2sim.optim.agents import a1_variables as a1
from sketch2sim.optim.evaluator import EvaluatorError, write_kind
from sketch2sim.optim.hysys.com_facts import Registry
from sketch2sim.optim.variables import VariablesError, parse_variables

OUTLET_T_KINDS = ("heater", "cooler")
OUTLET_P_KINDS = ("pump", "compressor")
SPEC_WORDS = ("recovery", "reflux")
"""Spec types or names that make a slot; a component-fraction (purity) spec does not."""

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


def _d0_record(inputs: a1.A1Inputs) -> dict[str, Any]:
    index = json.loads((inputs.base_folder / "plain_base.json").read_text(encoding="utf-8"))
    name = (index.get("files") or {}).get("d0_record", "d0_record.json")
    return json.loads((Path(inputs.base_folder) / name).read_text(encoding="utf-8"))


def _manifest(inputs: a1.A1Inputs) -> dict[str, Any]:
    index = json.loads((inputs.base_folder / "plain_base.json").read_text(encoding="utf-8"))
    name = (index.get("files") or {}).get("manifest")
    path = Path(inputs.base_folder) / name if name else None
    if path is None or not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def _column_specs(column_id: str, hysys_name: str, d0: Mapping, manifest: Mapping) -> list[tuple[str, str]]:
    """The (name, type) of the column's active specs of recovery or reflux type: from
    the manifest when it lists the column's specs, else from the D0 record."""
    unit = (manifest.get("units") or {}).get(column_id) or {}
    listed = unit.get("specs")
    if isinstance(listed, list) and listed:
        specs = [(str(s.get("name")), str(s.get("type", ""))) for s in listed
                 if isinstance(s, Mapping) and s.get("active", True) and s.get("role") != "fixed"]
    else:
        table = ((d0.get("handle_table") or {}).get("units") or {}).get(column_id) or {}
        specs = [(str(s.get("name")), str(s.get("type", ""))) for s in table.get("specs") or []
                 if isinstance(s, Mapping)]
    return [(n, t) for n, t in specs if any(w in f"{n} {t}".casefold() for w in SPEC_WORDS)]


def _base(inputs: a1.A1Inputs, reader, obj: str, name: str, member: str, unit: str,
          *, spec: str | None = None, index: int | None = None):
    keys = []
    if spec is not None:
        keys.append(f"{obj}|{name}/{spec}|{member}|{unit}")
    if index is not None:
        keys.append(f"{obj}|{name}|{member}[{index}]|{unit}")
    keys.append(f"{obj}|{name}|{member}|{unit}")
    for key in keys:
        if key in inputs.base_reads:
            return inputs.base_reads[key], "base_reads.json"
    if reader is not None and spec is None and index is None:
        from sketch2sim.optim.constraints import Read

        try:
            raw = reader(Read(object=obj, name=name, member=member, unit=unit))
        except Exception:
            raw = None
        if a1._finite(raw) and raw != -32767:
            return float(raw), "reader"
    return None, None


def slots_for(
    inputs: a1.A1Inputs, reader: Callable[[Any], Any] | None, registry: Registry
) -> tuple[list[a1.Slot], tuple[str, ...]]:
    """The slots of a new case and the operations or slots that got none, with why."""
    d0 = _d0_record(inputs)
    manifest = _manifest(inputs)
    columns = d0.get("columns") or {}
    by_hysys = {str(c.get("hysys_name")): (cid, c) for cid, c in columns.items() if isinstance(c, Mapping)}
    slots: list[a1.Slot] = []
    no_slot: list[str] = []
    seen_handles: set[tuple] = set()

    def add(entry: dict[str, Any], quantity: str, slot_name: str, unit_kind: str,
            base: float | None, source: str | None) -> None:
        label = entry["id"]
        if base is None:
            no_slot.append(f"{label}: no base value in base_reads.json or from the reader")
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
        slots.append(a1.Slot(
            id=variable.id, equipment=variable.equipment, kind=variable.kind, unit=variable.unit,
            handle=dict(entry["hysys_handle"]), write_kind=kind, unit_kind=unit_kind, slot=slot_name,
            quantity=quantity, held=False, base_value=float(base), base_source=source or "",
            entry={k: v for k, v in entry.items() if k not in ("lower", "upper", "initial")},
        ))

    for name, op in inputs.operations.items():
        unit_kind = a1._kind(op.type)
        if unit_kind in OUTLET_T_KINDS + OUTLET_P_KINDS:
            if len(op.products) != 1:
                no_slot.append(f"{name}: {len(op.products)} product streams; the rule needs one")
                continue
            stream = op.products[0]
            if unit_kind in OUTLET_T_KINDS:
                member, unit, quantity, slot_name, tag = "Temperature", "C", "temperature", "outlet_temperature", "T_out"
            else:
                member, unit, quantity, slot_name, tag = "Pressure", "kPa", "pressure", "outlet_pressure", "P_out"
            base, source = _base(inputs, reader, "stream", stream, member, unit)
            add({"id": slot_id(name, tag), "equipment": name, "kind": "continuous", "unit": unit,
                 "hysys_handle": {"object": "stream", "name": stream, "member": member, "setter": "SetValue"}},
                quantity, slot_name, unit_kind, base, source)
        elif unit_kind == "tee":
            if len(op.products) != 2:
                no_slot.append(f"{name}: a tee with {len(op.products)} outlets; E1 writes two")
                continue
            base, source = _base(inputs, reader, "operation", name, "SplitsValue", "-", index=0)
            add({"id": slot_id(name, "split"), "equipment": name, "kind": "continuous", "unit": "-",
                 "hysys_handle": {"object": "operation", "name": name, "member": "SplitsValue", "index": 0}},
                "split_fraction", "split_fraction", "tee", base, source)
        elif unit_kind == "column":
            column_id, column = by_hysys.get(name, (None, None))
            if column is None:
                no_slot.append(f"{name}: the D0 record's columns do not name it")
                continue
            section = f"{name}/{column.get('tray_section') or 'Main Tower'}"
            base, source = _base(inputs, reader, "tray_section", section, "TopStagePressure", "kPa")
            add({"id": slot_id(name, "P_top"), "equipment": name, "kind": "continuous", "unit": "kPa",
                 "hysys_handle": {"object": "tray_section", "name": section, "member": "TopStagePressure",
                                  "setter": "SetValue"}},
                "pressure", "top_pressure", "column", base, source)
            for spec, spec_type in _column_specs(column_id, name, d0, manifest):
                base, source = _base(inputs, reader, "column_spec", name, "GoalValue", "-", spec=spec)
                quantity = "recovery" if "recovery" in f"{spec} {spec_type}".casefold() else "reflux_ratio"
                add({"id": slot_id(name, spec), "equipment": name, "kind": "continuous", "unit": "-",
                     "hysys_handle": {"object": "column_spec", "name": name, "spec": spec, "member": "GoalValue"}},
                    quantity, quantity, "column", base, source)
            trays = column.get("trays")
            base, source = (float(trays), "d0_record.json columns") if a1._finite(trays) else (None, None)
            if base is None:
                base, source = _base(inputs, reader, "tray_section", section, "NumberOfTrays", "stages")
            add({"id": slot_id(name, "N"), "equipment": name, "kind": "integer", "unit": "stages",
                 "hysys_handle": {"object": "tray_section", "name": section, "member": "NumberOfTrays"}},
                "stage_count", "stage_count", "column", base, source)
        else:
            no_slot.append(f"{name}: no slot rule for the TypeName {op.type}")
    if not any(not s.structural for s in slots):
        raise a1.A1InputError("no candidate slot: " + "; ".join(no_slot))
    return slots, tuple(no_slot)


__all__ = ["OUTLET_P_KINDS", "OUTLET_T_KINDS", "SPEC_WORDS", "slot_id", "slots_for"]
