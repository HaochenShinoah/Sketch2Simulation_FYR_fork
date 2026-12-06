"""From D0's record, the fork's build and the answer sheet to what the loop works on.

Brief B-S1, steps 8 and 9. :func:`case_from_d0` reads D0's ``d0_record.json``
(``structure_operations``, ``handle_table``, ``columns``, ``tags``,
``component_order``), the fork's build (:class:`d0_driver.ForkBuild`, read by code) and
the fork's ``step7_unit_view.json`` into :class:`CaseObjects`: the
:class:`status.CasePlan` by HYSYS name, the units with their drawing labels for the
slots, the feeds, the column, its specification names by role, whether its condenser is
partial, and the reflux drum the fork folded into the column (the unit the column's
overhead vapour leaves by: ``integrated_via`` of its overhead outlet).

:func:`answers_by_slot` maps the sheet's answers to the slots they fill (slot ids are
``<label>:<slot>``), by these rules, each an arithmetic or a lookup, never a value:

- a feed stream's temperature, pressure, flow and composition to the feed's slots: the
  feed whose label is the answer's label, else the feed that ``match_stream`` gives for
  it, as for other streams (amendment 70, 70.7, item 1 (c)); an answer under the feed's
  own label fills its slot before one that ``match_stream`` meets to it;
- a temperature or pressure at a unit's outlet, or at the stream a unit produces, to
  that unit's outlet slot; a pressure drop at a unit to its pressure-drop slot;
- the product's purity to the column's final purity specification;
- a value on the column at a ``part`` (R25): a pressure drop at part ``condenser`` or
  ``reboiler`` to that part's drop; a pressure at part ``top``, ``bottom`` or
  ``condenser`` to the column's pressures below; a pressure drop on the column at no
  part (or at ``top`` or ``bottom``) is the column's drop;
- the column's top pressure from its overhead stream when that is answered, else the
  one answered at part ``top``, else from the reflux drum's pressure, else from the
  condenser's pressure answered at part ``condenser``, each plus the condenser's drop:
  the one answered at part ``condenser``, else its DEFAULT row (``CONDENSER-DP``), kept
  as a derived entry with both ids;
- where the top pressure is answered (as above) and the reflux drum's pressure or the
  condenser's (part ``condenser``) is answered too, the condenser's drop: the top minus
  the other, a derived entry that names both ids (amendment 26, 26.4, item 5). Zero is
  a value; below zero is the named stop ``negative_condenser_drop``. An answered drop,
  or both the drum's and the condenser's pressure, must agree by the same relation
  within the row ``CONDENSER-P-TOL``, else the named stop ``answers_disagree``; the
  answer held against another and found to agree is listed in ``unmapped`` with why.
  So ``CONDENSER-DP`` acts beside an answered top only where no pressure after the
  condenser is answered;
- the column's bottom pressure: the one answered at part ``bottom``, else its top
  pressure plus an answered column pressure drop (a derived entry);
- a partial condenser's temperature from the reflux drum's temperature, or from one
  answered on the column at part ``condenser`` (26.4, item 6); both answered must be
  equal (the format gives both in C), else ``answers_disagree``. A pressure at part
  ``reboiler`` stays unmapped (``STRUCTURE.md`` section 11, limit 21);
- an exchanger's drop from the answered pressures before and after it, a flash drum's
  from its answered pressure and the known pressure of its feed (:func:`derive_drops`).

What D0 takes (stage count, feed stage, condenser type, package, components) fills no
slot. An answer that fills no slot of the case and enters no derivation is listed in
:attr:`SlotAnswers.unmapped`, never dropped silently. A stop of the mapping is a
:class:`SlotStop`, raised before HYSYS.

A DEFAULT row of the sheet carries no value (``answers.carries_value``): the user gives
none, and the rule it names applies (amendment 205, 205.3, item 2). It fills no slot and
enters no derivation above. One of a pressure drop that names the drop's slot as above,
where no answer and no derivation fills that slot, is kept in
:attr:`SlotAnswers.defaults` with the row of ``defaults.csv`` its rule names, for the
stage to give the slot that row as its DEFAULT (``stage.named_defaults``); every other
such row is listed in ``unmapped`` with why.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from .answers import AnswerSheet, carries_value
from .d0_driver import (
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
"""The distillation template's specifications that the start pair uses (registry
``column_flowsheet.Specifications.get``)."""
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
"""What D0 takes from the sheet; it fills no slot of the loop."""
PRESSURE_TO_KPA = {"kPa": 1.0, "bar": 100.0, "MPa": 1000.0}
DEFAULTS_ROW = re.compile(r"defaults\.csv row (\S+)")
"""A DEFAULT row's rule that names a row of ``defaults.csv`` (``run_case.rule_exists``)."""
ZERO_KPA = 1e-9
"""A difference of two pressures this small is zero: the noise of a unit's conversion."""


class SlotStop(D0DriverStop):
    """A named stop of the sheet's mapping to slots (amendment 26, 26.4): a condenser's
    drop below zero (``negative_condenser_drop``), or answers that disagree by a relation
    (``answers_disagree``). Raised before HYSYS; its questions name the answers' ids, and
    the stage writes them to ``questions.json`` as it does every stop of ``d0_driver``'s
    kind."""

    def __init__(
        self, code: str, message: str, questions: Sequence[Mapping[str, Any]] = ()
    ):
        super().__init__(message, questions)
        self.code = code


def ids_of(ident: str) -> set[str]:
    """The answers' ids that an entry's id names: the id itself and, for a derived entry,
    each id it joins by ``+`` or ``-`` (``a19+CONDENSER-DP``, ``a91-a19``)."""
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
    """Slot id to its answer entry, the derived entries by id, and the answers that fill
    no slot (with the reason)."""

    by_slot: dict[str, dict] = field(default_factory=dict)
    derived: dict[str, dict] = field(default_factory=dict)
    unmapped: list[dict[str, str]] = field(default_factory=list)
    converted: dict[str, dict] = field(default_factory=dict)
    """Answers made absolute or molar by ``case_basis``, by their own ids."""
    defaults: dict[str, dict] = field(default_factory=dict)
    """Slot id to the DEFAULT row of a pressure drop that names it, where no answer and
    no derivation fills the slot: the row's entry with ``row``, the id of the row of
    ``defaults.csv`` that its rule names (``stage.named_defaults`` gives the slot that
    row)."""

    def converted_entries(self) -> dict[str, dict]:
        """Every converted answer by its id: the gauge pressures made absolute, and an
        entry of ``by_slot`` converted later (a mass feed made molar), so that a value
        citing the answer is checked against what is written (review 4, item 5)."""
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
            "defaults": {
                k: {"id": v.get("id"), "row": v.get("row")}
                for k, v in sorted(self.defaults.items())
            },
            "unmapped": list(self.unmapped),
        }


def _label(key: str) -> str:
    """A stream's drawing label from its IR key: ``S10`` -> ``10``."""
    m = re.fullmatch(r"S(\d+)", key)
    return m.group(1) if m else key


def overhead_of(
    unit_view: Mapping[str, Any] | None, column: str
) -> tuple[set[str], str | None]:
    """The units the fork folded into the column's overhead system (``hysys_overrides.
    integrated_overhead_system.unit_ids``) and the reflux drum among them: the unit the
    column's overhead outlet leaves by (its ``integrated_via``)."""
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
    """HYSYS operation name -> the unit's id, from D0's ``handle_table.units``. A unit
    built as itself has its ``hysys_name``. A unit substituted by one operation (a fired
    heater built as a heater) has ``objects`` with one entry, and that operation takes
    the unit's id too, so D0's tag and the export's ``energy_stream`` meet under that
    id (the review of R-S1's request 13, item 2). A unit substituted by several
    operations leaves each its own name."""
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
"""``case_basis.to_kpa_abs(value, unit, pressure_basis)``."""


def _kpa(entry: Mapping[str, Any]) -> float | None:
    """An answered pressure (absolute) or pressure drop in kPa; None otherwise (a gauge
    pressure is converted before, by :func:`absolute_pressures`; a DEFAULT row carries
    no value)."""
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
    """Each gauge pressure of the sheet as an absolute one in kPa, by
    ``case_basis.to_kpa_abs`` (review 3, should-fix 9): ``{id: the converted entry}``, and
    the gauge pressures left unconverted (no converter, or one that refused) with why. A
    DEFAULT row carries no value to convert: it is neither."""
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
    """The sheet with its gauge pressures replaced by their absolute entries."""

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
    """The sheet's answers by slot (see the module's text). ``slot_ids``, when given,
    keeps only the slots the case has; ``condenser_drop`` is the DEFAULT row's id and
    value in kPa, used when the sheet answers no condenser drop. A gauge pressure is first made absolute by ``to_kpa_abs``
    (``case_basis.to_kpa_abs``); one left gauge is listed in ``unmapped`` with why, and
    neither fills a slot nor enters a derivation. ``condenser_tolerance`` is the row
    ``CONDENSER-P-TOL``'s id and value in kPa (:func:`relate_condenser`). A condenser's
    drop below zero, or answers that disagree, raise :class:`SlotStop`. A DEFAULT row
    (no value) fills no slot and enters no derivation: one of a pressure drop is kept in
    :attr:`SlotAnswers.defaults` where its slot is left open (the module's text), any
    other is listed in ``unmapped`` with why."""
    out = SlotAnswers()
    converted, left = absolute_pressures(sheet, to_kpa_abs)
    out.converted = {k: dict(v) for k, v in converted.items()}
    sheet = _AbsoluteSheet(sheet, converted)  # type: ignore[assignment]
    gauge_left = {x["id"]: x["why"] for x in left}
    by_slot, derived = out.by_slot, out.derived
    produced_by: dict[str, str] = {}  # the build's stream key -> the unit's label
    for unit in case.units:
        for stream in unit.products:
            key = next((k for k, v in build.streams.items() if v == stream), None)
            if key:
                produced_by[key] = unit.label
    feed_labels = set(case.feeds.values())
    # amendment 70, 70.7, item 1 (c): a feed answer whose label is no feed's own label
    # is met to a feed as other streams' answers are, by match_stream, among the feeds
    feed_by_key = {
        key: case.feeds[name]
        for key, name in build.streams.items()
        if name in case.feeds
    }
    column = case.column_label
    overhead_key = (build.column_products.get(column or "", {}) or {}).get(
        "overhead_vapour"
    )
    top: dict | None = None
    column_drop: dict | None = None
    drum_pressure: dict | None = None
    # R25: the column's values by part (top, bottom, condenser; the condenser's drop)
    by_part: dict[str, dict] = {}
    condenser_dp: dict | None = None
    # 26.4, item 6: a partial condenser's temperature, the drum's and the one at part
    # condenser; and the answers held against another that agree, with why
    drum_t: dict | None = None
    condenser_t: dict | None = None
    agreed: dict[str, str] = {}
    used: set[str] = set()
    # amendment 205, 205.3, item 2: the DEFAULT rows of a pressure drop by the slot each
    # names, and why each other DEFAULT row fills nothing
    named: dict[str, list[dict]] = {}
    no_value: dict[str, str] = {}
    for _, entry in sheet.entries():
        quantity, loc = entry.get("quantity"), entry.get("location") or {}
        label = str(loc.get("label", ""))
        if str(entry.get("id")) in gauge_left:
            continue  # listed below with why
        if quantity in D0_QUANTITIES:
            used.add(entry.get("id", ""))
            continue
        if not carries_value(entry):
            slot = _drop_slot(case, build, loc) if quantity == "pressure_drop" else None
            if slot is not None:
                named.setdefault(slot, []).append(dict(entry))
            continue  # it fills no slot as an answer and enters no derivation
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
                drum_t = dict(entry)  # its slot below, beside one at part condenser
            continue
        unit = (
            match_unit(build, label) if loc.get("kind") in ("unit", "column") else None
        )
        if unit is None:
            continue
        part = (
            loc.get("part") if loc.get("kind") == "column" and unit == column else None
        )
        if quantity == "temperature" and part == "condenser" and case.partial:
            condenser_t = dict(entry)  # 26.4, item 6: its slot below
            continue
        if quantity == "pressure" and part in ("top", "bottom", "condenser"):
            by_part[part] = dict(entry)  # R25: used below, after the overhead stream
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
        # 26.4, item 5: the pressures after the condenser beside an answered top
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
    if column and temperatures:  # 26.4, item 6: the drum's first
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
        # the reflux drum's pressure, else the condenser's given on the column, plus the
        # condenser's drop: the one answered at part condenser, else its DEFAULT row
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
    for slot, rows in sorted(named.items()):
        for entry in rows:
            ident, row = str(entry.get("id")), named_row(entry)
            held = by_slot.get(slot)
            if held is not None:
                no_value[ident] = (
                    f"the slot {slot} holds {held.get('id')}, so the rule does not act"
                )
            elif slot_ids is not None and slot not in slot_ids:
                no_value[ident] = f"the case has no slot {slot}"
            elif row is None:
                no_value[ident] = "the rule names no row of defaults.csv"
            elif slot in out.defaults:
                no_value[ident] = (
                    f"the slot {slot} takes the row named by {out.defaults[slot]['id']}"
                )
            else:
                out.defaults[slot] = {**entry, "row": row}
                used.add(ident)
    for entry in by_slot.values():
        used.update(ids_of(str(entry.get("id", ""))))
    for ident in derived:
        used.update(ids_of(ident))
    for _, entry in sheet.entries():
        ident = entry.get("id")
        if ident and ident not in used:
            if not carries_value(entry):
                reason = (
                    f"a DEFAULT row (rule {entry.get('rule')!r}) carries no value, so"
                    " it fills no slot: "
                    + no_value.get(
                        str(ident),
                        "only a pressure drop's slot takes a row of defaults.csv, and"
                        " a slot that an answer here would fill stays open",
                    )
                )
            else:
                reason = gauge_left.get(
                    str(ident),
                    agreed.get(
                        str(ident),
                        "fills no slot of the case and enters no derivation",
                    ),
                )
            out.unmapped.append(
                {
                    "id": ident,
                    "quantity": str(entry.get("quantity")),
                    "location": str(entry.get("location")),
                    "reason": reason,
                }
            )
    return out


def named_row(entry: Mapping[str, Any]) -> str | None:
    """The id of the row of ``defaults.csv`` that a DEFAULT row's rule names; None for
    any other rule (``step_defaults.csv``, a function)."""
    m = DEFAULTS_ROW.fullmatch(str(entry.get("rule") or "").strip())
    return m.group(1) if m else None


def _drop_slot(case: CaseObjects, build: ForkBuild, loc: Mapping[str, Any]) -> str | None:
    """The slot that an answered pressure drop at ``loc`` fills in
    :func:`answers_by_slot`; None where it fills none of its own (a stream, the reflux
    drum, the column's drop as a whole)."""
    kind, label = loc.get("kind"), str(loc.get("label", ""))
    if kind not in ("unit", "column"):
        return None
    if case.drum and label == case.drum and kind == "unit":
        return None
    unit = match_unit(build, label)
    if unit is None:
        return None
    column = case.column_label
    part = loc.get("part") if kind == "column" and unit == column else None
    if part in ("condenser", "reboiler"):
        return f"{column}:{part}_pressure_drop"
    if unit == column:
        return None
    return f"{unit}:pressure_drop"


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
    """Amendment 26, 26.4, item 5: a column's answered top pressure beside the answered
    pressures after its condenser (``vessels``: the reflux drum's, then the condenser's
    at part ``condenser``, each with its words). Each gives the condenser's drop, the top
    minus it: zero is a value, and below zero is the named stop
    ``negative_condenser_drop``, whose question names both ids. The drop answered at part
    ``condenser`` (``answered_dp``) keeps its slot; else the first difference fills it, a
    derived entry ``<top id>-<other id>``. Every other difference must agree with the one
    in the slot within ``tolerance`` (the row ``CONDENSER-P-TOL``: its id and its kPa),
    else the named stop ``answers_disagree`` names the ids; an answer that agrees is noted
    in ``agreed`` with why, for :attr:`SlotAnswers.unmapped`. A vessel's DEFAULT row (no
    value) gives no drop."""
    vessels = [(v, what) for v, what in vessels if _kpa(v) is not None]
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
    """Two drops by arithmetic on answers (each kept as a derived entry with its ids):
    a heater's or cooler's drop from the answered pressure of its feed and of its outlet;
    a flash drum's drop from its answered pressure and the known pressure of its feed,
    passing through an unanswered flash drum upstream at its DEFAULT drop of 0 kPa
    (``vessel_default``'s id in the derived entry's id)."""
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
