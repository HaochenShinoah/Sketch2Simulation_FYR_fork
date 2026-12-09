from __future__ import annotations

import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from .answers import AnswerSheet, carries_value
from .d0_driver import (
    COLUMN_TYPES,
    D0DriverStop,
    ForkBuild,
    condenser_type,
    match_stream,
    match_unit,
)
from .status import CasePlan, UnitPlan
from .values_agent import UnitObjects

TEMPLATE_SPEC_NAMES = {
    "reflux_ratio": "Reflux Ratio",
    "distillate_rate": "Distillate Rate",
}
CONDENSER_TEMPERATURE = "Condenser Temperature"
D0_ROLES = {"clmcompfracspec": "purity", "clmcomprecoveryspec": "recovery"}
D0_QUANTITIES = frozenset(
    {
        "stage_count",
        "feed_stage",
        "condenser_type",
        "property_package",
        "component_name",
    }
)
PRESSURE_TO_KPA = {"kPa": 1.0, "bar": 100.0, "MPa": 1000.0}
ZERO_KPA = 1e-9


class SlotStop(D0DriverStop):
    def __init__(
        self, code: str, message: str, questions: Sequence[Mapping[str, Any]] = ()
    ):
        super().__init__(message, questions)
        self.code = code


def ids_of(ident: str) -> set[str]:
    return {ident, *re.split(r"[+-](?=[A-Za-z])", ident)}


@dataclass
class CaseObjects:
    plan: CasePlan
    units: list[UnitObjects]
    feeds: dict[str, str]
    column: str | None = None
    column_label: str | None = None
    spec_names: dict[str, str] = field(default_factory=dict)
    partial: bool = False
    component_order: list[str] = field(default_factory=list)
    labels: dict[str, str] = field(default_factory=dict)
    folded_overhead: set[str] = field(default_factory=set)
    drum: str | None = None

    def unit_label(self, hysys_name: str) -> str:
        return self.labels.get(hysys_name, hysys_name)


@dataclass
class SlotAnswers:
    by_slot: dict[str, dict] = field(default_factory=dict)
    derived: dict[str, dict] = field(default_factory=dict)
    unmapped: list[dict[str, str]] = field(default_factory=list)
    converted: dict[str, dict] = field(default_factory=dict)

    def converted_entries(self) -> dict[str, dict]:
        out = {k: dict(v) for k, v in self.converted.items()}
        for entry in self.by_slot.values():
            if entry.get("converted") and entry.get("id"):
                out[str(entry["id"])] = dict(entry)
        return out

    def record(self) -> dict[str, Any]:
        return {
            "by_slot": {k: v.get("id") for k, v in sorted(self.by_slot.items())},
            "derived": {
                k: {"value": v["value"], "unit": v["unit"], "derived": v["derived"]}
                for k, v in sorted(self.derived.items())
            },
            "converted": {
                k: {"value": v["value"], "unit": v["unit"], "converted": v["converted"]}
                for k, v in sorted(self.converted_entries().items())
            },
            "unmapped": list(self.unmapped),
        }


def _label(key: str) -> str:
    m = re.fullmatch(r"S(\d+)", key)
    return m.group(1) if m else key


def overhead_of(
    unit_view: Mapping[str, Any] | None, column: str
) -> tuple[set[str], str | None]:
    for unit in (unit_view or {}).get("units_unit_view") or []:
        if unit.get("unit_id") != column:
            continue
        overhead = (unit.get("hysys_overrides") or {}).get(
            "integrated_overhead_system"
        ) or {}
        folded = set(overhead.get("unit_ids") or [])
        drum = next(
            (
                s.get("integrated_via")
                for s in unit.get("streams_out") or []
                if s.get("connect_point") == "overhead" and s.get("integrated_via")
            ),
            None,
        )
        return folded, (drum if drum in folded else None)
    return set(), None


def unit_labels(handles: Mapping[str, Any]) -> dict[str, str]:
    labels: dict[str, str] = {}
    for unit_id, handle in handles.items():
        if not isinstance(handle, Mapping):
            continue
        if handle.get("hysys_name"):
            labels[handle["hysys_name"]] = unit_id
            continue
        objects = handle.get("objects")
        if (
            isinstance(objects, Sequence)
            and not isinstance(objects, str)
            and len(objects) == 1
            and isinstance(objects[0], Mapping)
            and objects[0].get("hysys_name")
        ):
            labels[objects[0]["hysys_name"]] = unit_id
    return labels


def case_from_d0(
    record: Mapping[str, Any],
    build: ForkBuild,
    sheet: AnswerSheet,
    *,
    unit_view: Mapping[str, Any] | None = None,
) -> CaseObjects:
    operations = record.get("structure_operations") or {}
    handles = (record.get("handle_table") or {}).get("units") or {}
    labels = unit_labels(handles)
    tags = record.get("tags") or {}
    energy_by_unit = {
        unit_id: t.get("hysys_name")
        for unit_id, t in tags.items()
        if isinstance(t, Mapping)
    }
    columns = record.get("columns") or {}
    units: list[UnitPlan] = []
    objects: list[UnitObjects] = []
    produced = {s for op in operations.values() for s in op.get("products") or []}
    fed = {s for op in operations.values() for s in op.get("feeds") or []}
    for name, op in operations.items():
        label = labels.get(name, name)
        energy = energy_by_unit.get(label)
        if energy is None and op.get("energy"):
            energy = op["energy"][0]
        products = [s for s in op.get("products") or [] if s != energy]
        feeds = [s for s in op.get("feeds") or [] if s != energy]
        units.append(
            UnitPlan(name, op.get("type", ""), tuple(feeds), tuple(products), energy)
        )
        objects.append(
            UnitObjects(
                name, op.get("type", ""), label, tuple(feeds), tuple(products), energy
            )
        )
    key_by_name = {v: k for k, v in build.streams.items()}
    feeds = {s: _label(key_by_name.get(s, s)) for s in sorted(fed - produced)}
    products = sorted(produced - fed)
    case = CaseObjects(
        CasePlan(tuple(units), tuple(feeds), tuple(products)),
        objects,
        feeds,
        component_order=list(record.get("component_order") or []),
        labels=labels,
    )
    for column_id, column in columns.items():
        case.column, case.column_label = column.get("hysys_name"), column_id
        case.partial = condenser_type(build, column_id, sheet) == "partial"
        case.folded_overhead, case.drum = overhead_of(unit_view, column_id)
        names = dict(TEMPLATE_SPEC_NAMES)
        for spec in column.get("specs") or []:
            role = D0_ROLES.get(spec.get("type"))
            if role:
                names[role] = spec["name"]
        if case.partial:
            names["condenser_temperature"] = CONDENSER_TEMPERATURE
        case.spec_names = names
        break
    return case


ToKpaAbs = Callable[[float, str, str], float]


def _kpa(entry: Mapping[str, Any]) -> float | None:
    if entry.get("unit") not in PRESSURE_TO_KPA or not carries_value(entry):
        return None
    if (
        entry.get("quantity") == "pressure"
        and entry.get("pressure_basis", "absolute") != "absolute"
    ):
        return None
    return float(entry["value"]) * PRESSURE_TO_KPA[entry["unit"]]


def absolute_pressures(
    sheet: AnswerSheet, to_kpa_abs: ToKpaAbs | None
) -> tuple[dict[str, dict[str, Any]], list[dict[str, str]]]:
    converted: dict[str, dict[str, Any]] = {}
    left: list[dict[str, str]] = []
    for _, entry in sheet.entries():
        if (
            entry.get("quantity") != "pressure"
            or entry.get("pressure_basis", "absolute") == "absolute"
            or not carries_value(entry)
        ):
            continue
        ident = str(entry.get("id"))
        if to_kpa_abs is None:
            left.append({"id": ident, "why": "a gauge pressure and no to_kpa_abs"})
            continue
        try:
            value = float(
                to_kpa_abs(
                    float(entry["value"]), str(entry["unit"]), entry["pressure_basis"]
                )
            )
        except Exception as error:  # noqa: BLE001 - case_basis's named errors
            left.append({"id": ident, "why": f"{type(error).__name__}: {error}"})
            continue
        converted[ident] = {
            **entry,
            "value": value,
            "unit": "kPa",
            "pressure_basis": "absolute",
            "converted": f"case_basis.to_kpa_abs({entry['value']}, {entry['unit']!r},"
            f" {entry['pressure_basis']!r})",
        }
    return converted, left


class _AbsoluteSheet:
    def __init__(self, sheet: AnswerSheet, converted: Mapping[str, Mapping[str, Any]]):
        self._sheet, self._converted = sheet, converted

    def __getattr__(self, name: str) -> Any:
        return getattr(self._sheet, name)

    def entries(self) -> list[tuple[str, Mapping[str, Any]]]:
        return [
            (where, dict(self._converted.get(str(entry.get("id")), entry)))
            for where, entry in self._sheet.entries()
        ]


def _derived(
    ident: str, quantity: str, label: str, value: float, how: str
) -> dict[str, Any]:
    entry: dict[str, Any] = {
        "id": ident,
        "quantity": quantity,
        "location": {"kind": "unit", "label": label},
        "value": value,
        "unit": "kPa",
        "derived": how,
    }
    if quantity == "pressure":
        entry["pressure_basis"] = "absolute"
    return entry


def answers_by_slot(
    case: CaseObjects,
    sheet: AnswerSheet,
    build: ForkBuild,
    *,
    slot_ids: set[str] | None = None,
    condenser_drop: tuple[str, float] = ("CONDENSER-DP", 0.0),
    condenser_tolerance: tuple[str, float] = ("CONDENSER-P-TOL", 1.0),
    vessel_default: str = "VESSEL-DP",
    to_kpa_abs: ToKpaAbs | None = None,
) -> SlotAnswers:
    out = SlotAnswers()
    converted, left = absolute_pressures(sheet, to_kpa_abs)
    out.converted = {k: dict(v) for k, v in converted.items()}
    sheet = _AbsoluteSheet(sheet, converted)  # type: ignore[assignment]
    gauge_left = {x["id"]: x["why"] for x in left}
    by_slot, derived = out.by_slot, out.derived
    produced_by: dict[str, str] = {}
    for unit in case.units:
        for stream in unit.products:
            key = next((k for k, v in build.streams.items() if v == stream), None)
            if key:
                produced_by[key] = unit.label
    feed_labels = set(case.feeds.values())
    feed_by_key = {
        key: case.feeds[name]
        for key, name in build.streams.items()
        if name in case.feeds
    }
    column = case.column_label
    overhead_key = (build.column_products.get(column or "", {}) or {}).get(
        "overhead_vapour"
    )
    one_column_label: str | None = None
    columns_given = [c for c in sheet.data.get("columns") or () if isinstance(c, Mapping)]
    column_keys = {k for k, u in build.units.items() if u.type in COLUMN_TYPES}
    if (
        column
        and len(columns_given) == 1
        and column_keys | set(build.column_products) == {column}
    ):
        one_column_label = str(columns_given[0].get("label") or "") or None
    top: dict | None = None
    column_drop: dict | None = None
    drum_pressure: dict | None = None
    by_part: dict[str, dict] = {}
    condenser_dp: dict | None = None
    drum_t: dict | None = None
    condenser_t: dict | None = None
    agreed: dict[str, str] = {}
    used: set[str] = set()
    for _, entry in sheet.entries():
        quantity, loc = entry.get("quantity"), entry.get("location") or {}
        label = str(loc.get("label", ""))
        if str(entry.get("id")) in gauge_left:
            continue
        if not carries_value(entry):
            used.add(entry.get("id", ""))
            continue
        if quantity in D0_QUANTITIES:
            used.add(entry.get("id", ""))
            continue
        if loc.get("kind") == "stream":
            key = match_stream(build, label)
            feed = label if label in feed_labels else feed_by_key.get(key or "")
            if loc.get("role") == "feed" and feed is not None:
                slot = {
                    "temperature": "temperature",
                    "pressure": "pressure",
                    "flow": "molar_flow",
                    "composition": "composition",
                }.get(quantity)
                if slot and (feed == label or f"{feed}:{slot}" not in by_slot):
                    by_slot[f"{feed}:{slot}"] = dict(entry)
                continue
            if key and key == overhead_key and quantity == "pressure":
                top = dict(entry)
                by_slot[f"{column}:top_pressure"] = top
                continue
            unit = produced_by.get(key or "")
            if unit and quantity in ("temperature", "pressure"):
                by_slot.setdefault(f"{unit}:outlet_{quantity}", dict(entry))
            continue
        if case.drum and label == case.drum and loc.get("kind") == "unit":
            if quantity == "pressure":
                drum_pressure = dict(entry)
            elif quantity == "temperature" and case.partial and column:
                drum_t = dict(entry)
            continue
        unit = (
            match_unit(build, label) if loc.get("kind") in ("unit", "column") else None
        )
        if unit is None and loc.get("kind") == "column" and label == one_column_label:
            unit = column
        if unit is None:
            continue
        part = (
            loc.get("part") if loc.get("kind") == "column" and unit == column else None
        )
        if quantity == "temperature" and part == "condenser" and case.partial:
            condenser_t = dict(entry)
            continue
        if quantity == "pressure" and part in ("top", "bottom", "condenser"):
            by_part[part] = dict(entry)
            continue
        if quantity == "pressure_drop":
            if part in ("condenser", "reboiler"):
                by_slot[f"{column}:{part}_pressure_drop"] = dict(entry)
                if part == "condenser":
                    condenser_dp = dict(entry)
            elif unit == column:
                column_drop = dict(entry)
            else:
                by_slot[f"{unit}:pressure_drop"] = dict(entry)
        elif (
            quantity in ("temperature", "pressure")
            and loc.get("port") in (None, "outlet")
            and loc.get("kind") == "unit"
        ):
            by_slot.setdefault(f"{unit}:outlet_{quantity}", dict(entry))
    purity = (sheet.product or {}).get("purity")
    if column and carries_value(purity) and purity.get("id"):
        by_slot[f"{column}:final_purity"] = dict(purity)
    if top is None and column and "top" in by_part:
        top = by_slot[f"{column}:top_pressure"] = by_part["top"]
    if top is not None and column:
        relate_condenser(
            column,
            top,
            [
                (vessel, what)
                for vessel, what in (
                    (drum_pressure, f"the reflux drum {case.drum}"),
                    (by_part.get("condenser"), f"the condenser of {column}"),
                )
                if vessel is not None and _kpa(vessel) is not None
            ],
            condenser_dp,
            condenser_tolerance,
            by_slot,
            derived,
            agreed,
        )
    temperatures = [t for t in (drum_t, condenser_t) if t is not None]
    if column and temperatures:
        held = by_slot[f"{column}:condenser_temperature"] = temperatures[0]
        for other in temperatures[1:]:
            pair = [str(held["id"]), str(other["id"])]
            if (other.get("unit"), float(other["value"])) != (
                held.get("unit"),
                float(held["value"]),
            ):
                raise SlotStop(
                    "answers_disagree",
                    f"the answers {pair[0]} and {pair[1]} give the partial condenser of"
                    f" {column} two temperatures ({held['value']} {held.get('unit')} and"
                    f" {other['value']} {other.get('unit')})",
                    [
                        {
                            "id": f"q_condenser_temperature_{column}",
                            "about": column,
                            "asked": f"the answers {pair[0]} and {pair[1]} give the"
                            f" partial condenser of {column} two temperatures: which"
                            " holds?",
                            "answers": pair,
                        }
                    ],
                )
            agreed[pair[1]] = (
                f"the partial condenser's temperature, held against {pair[0]}, which"
                " fills the slot: they agree"
            )
    if top is None and column:
        drop_id, drop_kpa = condenser_drop[0], float(condenser_drop[1])
        answered_dp = _kpa(condenser_dp) if condenser_dp is not None else None
        if condenser_dp is not None and answered_dp is not None:
            drop_id, drop_kpa = str(condenser_dp["id"]), answered_dp
        for vessel, what in (
            (drum_pressure, f"the reflux drum {case.drum}"),
            (by_part.get("condenser"), f"the condenser of {column}"),
        ):
            value = _kpa(vessel) if vessel is not None else None
            if value is None:
                continue
            ident = f"{vessel['id']}+{drop_id}"
            derived[ident] = _derived(
                ident,
                "pressure",
                column,
                value + drop_kpa,
                f"{vessel['id']} ({what}) + {drop_id}",
            )
            top = by_slot[f"{column}:top_pressure"] = derived[ident]
            break
    derive_drops(case, sheet, build, by_slot, derived, vessel_default=vessel_default)
    if column and "bottom" in by_part:
        by_slot[f"{column}:bottom_pressure"] = by_part["bottom"]
    elif top is not None and column_drop is not None:
        top_kpa, drop_kpa = _kpa(top), _kpa(column_drop)
        if top_kpa is not None and drop_kpa is not None:
            ident = f"{top['id']}+{column_drop['id']}"
            derived[ident] = _derived(
                ident,
                "pressure",
                column or "",
                top_kpa + drop_kpa,
                f"{top['id']} + {column_drop['id']}",
            )
            by_slot[f"{column}:bottom_pressure"] = derived[ident]
    if slot_ids is not None:
        for slot in sorted(set(by_slot) - set(slot_ids)):
            entry = by_slot.pop(slot)
            if entry.get("derived"):
                derived.pop(entry["id"], None)
    for entry in by_slot.values():
        used.update(ids_of(str(entry.get("id", ""))))
    for ident in derived:
        used.update(ids_of(ident))
    for _, entry in sheet.entries():
        ident = entry.get("id")
        if ident and ident not in used:
            out.unmapped.append(
                {
                    "id": ident,
                    "quantity": str(entry.get("quantity")),
                    "location": str(entry.get("location")),
                    "reason": gauge_left.get(
                        str(ident),
                        agreed.get(
                            str(ident),
                            "fills no slot of the case and enters no derivation",
                        ),
                    ),
                }
            )
    return out


def relate_condenser(
    column: str,
    top: Mapping[str, Any],
    vessels: Sequence[tuple[Mapping[str, Any], str]],
    answered_dp: Mapping[str, Any] | None,
    tolerance: tuple[str, float],
    by_slot: dict[str, dict],
    derived: dict[str, dict],
    agreed: dict[str, str],
) -> None:
    top_kpa = _kpa(top)
    if top_kpa is None or not vessels:
        return
    tol_id, tol_kpa = tolerance
    top_id = str(top["id"])
    drops: list[tuple[str, str, float]] = []
    for vessel, what in vessels:
        ident, vessel_kpa = str(vessel["id"]), float(_kpa(vessel) or 0.0)
        drop = top_kpa - vessel_kpa
        if abs(drop) <= ZERO_KPA:
            drop = 0.0
        if drop < 0.0:
            raise SlotStop(
                "negative_condenser_drop",
                f"the top pressure of {column} ({top_id}, {top_kpa:g} kPa) is below the"
                f" pressure of {what} ({ident}, {vessel_kpa:g} kPa): the condenser's"
                " drop, the top minus the other, would be below zero",
                [
                    {
                        "id": f"q_condenser_drop_{column}",
                        "about": column,
                        "asked": f"the answers {top_id} (the top of {column}) and"
                        f" {ident} ({what}) give the condenser a drop below zero: which"
                        " of the two holds?",
                        "answers": [top_id, ident],
                    }
                ],
            )
        drops.append((ident, what, drop))
    held_kpa = _kpa(answered_dp) if answered_dp is not None else None
    if answered_dp is not None and held_kpa is not None:
        held_id = str(answered_dp["id"])
        held_ids, rest = [held_id], drops
    else:
        ident, what, held_kpa = drops[0]
        held_id = f"{top_id}-{ident}"
        derived[held_id] = _derived(
            held_id,
            "pressure_drop",
            column,
            held_kpa,
            f"{top_id} (the top of {column}) minus {ident} ({what})",
        )
        by_slot[f"{column}:condenser_pressure_drop"] = derived[held_id]
        held_ids, rest = [ident], drops[1:]
    for ident, what, drop in rest:
        if abs(drop - held_kpa) > tol_kpa:
            named = list(dict.fromkeys([top_id, *held_ids, ident]))
            raise SlotStop(
                "answers_disagree",
                f"the answers {', '.join(named)} of {column} do not agree by top"
                " pressure = the pressure after the condenser + the condenser's drop"
                f" within {tol_id} ({tol_kpa:g} kPa): {held_id} gives the drop"
                f" {held_kpa:g} kPa, {top_id} and {ident} give {drop:g} kPa",
                [
                    {
                        "id": f"q_condenser_pressures_{column}",
                        "about": column,
                        "asked": f"the answers {', '.join(named)} give the condenser of"
                        f" {column} two pressure drops: which of them hold?",
                        "answers": named,
                    }
                ],
            )
        agreed[ident] = (
            f"the pressure of {what}, held against {held_id} by top pressure = the"
            " pressure after the condenser + the condenser's drop: they agree within"
            f" {tol_id} ({tol_kpa:g} kPa), and {held_id} fills the condenser's drop"
        )


def derive_drops(
    case: CaseObjects,
    sheet: AnswerSheet,
    build: ForkBuild,
    by_slot: dict[str, dict],
    derived: dict[str, dict],
    *,
    vessel_default: str = "VESSEL-DP",
) -> None:
    stream_p: dict[str, tuple[float, list[str]]] = {}
    for _, entry in sheet.entries():
        loc = entry.get("location") or {}
        if entry.get("quantity") == "pressure" and loc.get("kind") == "stream":
            key = match_stream(build, str(loc.get("label")))
            value = _kpa(entry)
            if key and value is not None:
                stream_p[build.streams.get(key, key)] = (value, [entry["id"]])
    unit_p: dict[str, tuple[float, list[str]]] = {}
    for _, entry in sheet.entries():
        loc = entry.get("location") or {}
        if entry.get("quantity") == "pressure" and loc.get("kind") == "unit":
            unit = match_unit(build, str(loc.get("label")))
            value = _kpa(entry)
            if unit and value is not None:
                unit_p[unit] = (value, [entry["id"]])
    for unit in case.units:
        if unit.label in unit_p and unit.hysys_type != "flashtank":
            for product in unit.products:
                stream_p.setdefault(product, unit_p[unit.label])
    for _ in range(len(case.units)):
        for unit in case.units:
            if len(unit.feeds) != 1 or unit.feeds[0] not in stream_p:
                continue
            p_in, ids_in = stream_p[unit.feeds[0]]
            slot = f"{unit.label}:pressure_drop"
            answered = by_slot.get(slot)
            if unit.hysys_type in ("heaterop", "coolerop"):
                if answered is not None:
                    continue
                out = next(
                    (
                        stream_p[s]
                        for s in unit.products
                        if s in stream_p and stream_p[s][1] != ids_in
                    ),
                    None,
                )
                if out is not None:
                    ident = "-".join([*ids_in, *out[1]])
                    derived[ident] = _derived(
                        ident,
                        "pressure_drop",
                        unit.label,
                        p_in - out[0],
                        f"{' + '.join(ids_in)} minus {' + '.join(out[1])}",
                    )
                    by_slot[f"{unit.label}:pressure_drop"] = derived[ident]
            elif unit.hysys_type == "flashtank":
                drop = (
                    _kpa(answered) if answered and not answered.get("derived") else None
                )
                if drop is not None:
                    for product in unit.products:
                        stream_p.setdefault(
                            product, (p_in - drop, [*ids_in, answered["id"]])
                        )
                elif unit.label in unit_p:
                    p_out, ids_out = unit_p[unit.label]
                    ident = "-".join([*ids_in, *ids_out])
                    derived[ident] = _derived(
                        ident,
                        "pressure_drop",
                        unit.label,
                        p_in - p_out,
                        f"{' + '.join(ids_in)} minus {' + '.join(ids_out)}",
                    )
                    by_slot[f"{unit.label}:pressure_drop"] = derived[ident]
                    for product in unit.products:
                        stream_p.setdefault(product, (p_out, ids_out))
                else:
                    for product in unit.products:
                        stream_p.setdefault(product, (p_in, [*ids_in, vessel_default]))


def answer_ids(
    sheet: AnswerSheet, derived: Mapping[str, Mapping[str, Any]]
) -> dict[str, Mapping[str, Any]]:
    out = {entry["id"]: entry for _, entry in sheet.entries() if entry.get("id")}
    out.update(derived)
    return out


def missing_slots(instances: Sequence[Any], by_slot: Mapping[str, Any]) -> list[str]:
    return [i.id for i in instances if i.id not in by_slot]
