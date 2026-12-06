"""The degrees of freedom of each unit type: the slots the spec loop fills.

Brief B-S1, step 5, with amendment 4, items 4 and 5. A template is the list of slots of
one HYSYS type; a slot names the object it writes on (the unit itself, its feed or
product stream, its energy stream, or a part of a column), the registry member and
access, the unit of the value, its physical range, the ``defaults.csv`` row that may
fill it, and its group: of the slots of one group exactly one is filled (a heater's
outlet temperature or its duty). A slot whose member waits for a probe names it in
``pending``; none does since probe 20 verified the valve's own pressure drop
(``valve.PressureDrop.SetValue``, registry section 31).

The column's start pair comes from code (:func:`start_pair`): the distillate rate from
the feed and the purity target, the reflux ratio from ``case_basis.default_reflux``; the
condenser is total when the fork's record shows no overhead vapour product
(:func:`condenser_proposal`). The release deadline and the column's iteration cap come
from ``defaults.csv`` by stage count (:func:`release_deadline_s`, :func:`column_cap`).

An exchanger's pressure drop goes by service (amendment 22, 22.9, item 5): its slot
takes the row ``HX-DP``, the middle of the handbook's range, and on a unit whose side
boils or condenses the row ``HX-DP-PHASE``, the handbook's lower value. Code reads the
service from the connections only: an exchanger whose product goes straight into a
vapour-liquid separator changes the phase of its stream there (:func:`by_service`).
Either row may be cited on any exchanger (:attr:`Slot.default_rows`), so a value
that knows the service better than this rule stays possible.
"""

from __future__ import annotations

import csv
import math
from collections.abc import Mapping
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

DEFAULTS_PATH = Path(__file__).with_name("defaults.csv")

FEED, PRODUCT, ENERGY, UNIT, TRAY, CONDENSER, REBOILER, SPEC = (
    "feed",
    "product",
    "energy",
    "unit",
    "tray_section",
    "condenser",
    "reboiler",
    "spec",
)


@dataclass(frozen=True)
class Slot:
    name: str
    target: str
    object_kind: str
    member: str
    access: str
    unit: str
    quantity: str
    lo: float | None = None
    hi: float | None = None
    default: str | None = None
    group: str | None = None
    pending: str | None = None
    spec_role: str | None = None
    partial_only: bool = False
    min_products: int = 0
    """A unit with fewer products gets no instance of this slot: a tee with one outlet
    has no split to write, so it gets no open slot and no search variable (amendment 20,
    20.2.2, point 4; probe 33: such a tee reads the split (1.0,) unwritten and solves)."""
    service_defaults: tuple[str, ...] = ()
    """The other rows of ``defaults.csv`` that this slot takes by the unit's service
    (amendment 22, 22.9, item 5): a unit's instance may take one of them as its
    ``default`` (:func:`by_service`)."""

    @property
    def id(self) -> str:
        return self.name

    @property
    def default_rows(self) -> tuple[str, ...]:
        """Every row that a DEFAULT value of this slot may cite, its ``default`` first."""
        rows = (self.default, *self.service_defaults) if self.default else ()
        return tuple(dict.fromkeys(rows))


T_RANGE = (-200.0, 1200.0)
P_RANGE = (1.0, 100000.0)
DP_RANGE = (0.0, 50000.0)

FEED_SLOTS = (
    Slot(
        "temperature",
        FEED,
        "material_stream",
        "Temperature.SetValue",
        "call",
        "C",
        "temperature",
        *T_RANGE,
    ),
    Slot(
        "pressure",
        FEED,
        "material_stream",
        "Pressure.SetValue",
        "call",
        "kPa",
        "pressure",
        *P_RANGE,
    ),
    Slot(
        "molar_flow",
        FEED,
        "material_stream",
        "MolarFlow.SetValue",
        "call",
        "kgmole/h",
        "flow",
        1e-6,
        1e7,
    ),
    Slot(
        "composition",
        FEED,
        "material_stream",
        "ComponentMolarFraction.SetValues",
        "call",
        "",
        "composition",
        0.0,
        1.0,
    ),
)


PHASE_CHANGE_DP = "HX-DP-PHASE"
"""The row of an exchanger's pressure drop where its side boils or condenses."""

SEPARATOR_TYPES = frozenset({"flashtank"})
"""The types of a vapour-liquid separator: an exchanger whose product goes straight
into one changes the phase of its stream there (a heater boils part of it, a cooler
condenses part of it)."""


def by_service(slot: Slot, *, phase_change: bool) -> Slot:
    """The slot of one unit, with the row of its service as its ``default``: the row
    for a change of phase where the unit's side boils or condenses and the slot has
    such a row, else the slot as it is. Every row stays citable
    (:attr:`Slot.default_rows`)."""
    if not phase_change or PHASE_CHANGE_DP not in slot.service_defaults:
        return slot
    others = tuple(r for r in slot.default_rows if r != PHASE_CHANGE_DP)
    return replace(slot, default=PHASE_CHANGE_DP, service_defaults=others)


def _exchanger(kind: str) -> tuple[Slot, ...]:
    return (
        Slot(
            "pressure_drop",
            UNIT,
            kind,
            "PressureDrop.SetValue",
            "call",
            "kPa",
            "pressure_drop",
            *DP_RANGE,
            default="HX-DP",
            service_defaults=(PHASE_CHANGE_DP,),
        ),
        Slot(
            "outlet_temperature",
            PRODUCT,
            "material_stream",
            "Temperature.SetValue",
            "call",
            "C",
            "temperature",
            *T_RANGE,
            group="outlet",
        ),
        Slot(
            "duty",
            ENERGY,
            "energy_stream",
            "HeatFlow.SetValue",
            "call",
            "kW",
            "duty",
            -1e6,
            1e6,
            group="outlet",
        ),
    )


TEMPLATES: Mapping[str, tuple[Slot, ...]] = {
    "feed": FEED_SLOTS,
    "heaterop": _exchanger("heater"),
    "coolerop": _exchanger("cooler"),
    "pumpop": (
        Slot(
            "efficiency",
            UNIT,
            "pump",
            "AdiabaticEfficiencyValue",
            "put",
            "%",
            "other",
            1.0,
            100.0,
            default="PUMP-EFF",
        ),
        Slot(
            "outlet_pressure",
            PRODUCT,
            "material_stream",
            "Pressure.SetValue",
            "call",
            "kPa",
            "pressure",
            *P_RANGE,
        ),
    ),
    "compressor": (
        Slot(
            "efficiency",
            UNIT,
            "compressor",
            "CompAdiabaticEffValue",
            "put",
            "%",
            "other",
            1.0,
            100.0,
            default="COMP-EFF",
        ),
        Slot(
            "outlet_pressure",
            PRODUCT,
            "material_stream",
            "Pressure.SetValue",
            "call",
            "kPa",
            "pressure",
            *P_RANGE,
        ),
    ),
    "valveop": (
        Slot(
            "outlet_pressure",
            PRODUCT,
            "material_stream",
            "Pressure.SetValue",
            "call",
            "kPa",
            "pressure",
            *P_RANGE,
            group="outlet",
        ),
        Slot(
            "pressure_drop",
            UNIT,
            "valve",
            "PressureDrop.SetValue",
            "call",
            "kPa",
            "pressure_drop",
            *DP_RANGE,
            group="outlet",
        ),
    ),
    "flashtank": (
        Slot(
            "pressure_drop",
            UNIT,
            "vessel",
            "VesselPressureDrop.SetValue",
            "call",
            "kPa",
            "pressure_drop",
            *DP_RANGE,
            default="VESSEL-DP",
        ),
    ),
    "mixerop": (),
    # A tank takes no value either (B-S2's request of 2 Dec, 14:58): in steady state its
    # outlets follow from its feeds, as a mixer's do, and D0 builds it as the fork has it.
    "tankop": (),
    "teeop": (
        Slot(
            "splits",
            UNIT,
            "tee",
            "SplitsValue",
            "put",
            "",
            "other",
            0.0,
            1.0,
            min_products=2,
        ),
    ),
    "distillation": (
        Slot(
            "top_pressure",
            TRAY,
            "tray_section",
            "TopStagePressure.SetValue",
            "call",
            "kPa",
            "pressure",
            *P_RANGE,
        ),
        Slot(
            "bottom_pressure",
            TRAY,
            "tray_section",
            "BottomStagePressure.SetValue",
            "call",
            "kPa",
            "pressure",
            *P_RANGE,
        ),
        Slot(
            "condenser_type",
            CONDENSER,
            "condenser",
            "CondenserType",
            "put",
            "",
            "condenser_type",
        ),
        Slot(
            "condenser_pressure_drop",
            CONDENSER,
            "condenser",
            "VesselPressureDropValue",
            "put",
            "kPa",
            "pressure_drop",
            *DP_RANGE,
            default="CONDENSER-DP",
        ),
        Slot(
            "reboiler_pressure_drop",
            REBOILER,
            "reboiler",
            "VesselPressureDropValue",
            "put",
            "kPa",
            "pressure_drop",
            *DP_RANGE,
            default="REBOILER-DP",
        ),
        Slot(
            "start_reflux_ratio",
            SPEC,
            "column_specification",
            "GoalValue",
            "put",
            "",
            "reflux",
            0.01,
            1000.0,
            spec_role="reflux_ratio",
        ),
        Slot(
            "start_distillate_rate",
            SPEC,
            "column_specification",
            "Goal.SetValue",
            "call",
            "kgmole/h",
            "flow",
            1e-6,
            1e7,
            spec_role="distillate_rate",
        ),
        Slot(
            "final_purity",
            SPEC,
            "column_specification",
            "GoalValue",
            "put",
            "",
            "purity",
            0.0,
            1.0,
            spec_role="purity",
        ),
        Slot(
            "final_recovery",
            SPEC,
            "column_specification",
            "GoalValue",
            "put",
            "",
            "other",
            0.0,
            1.0,
            group="final_second",
            spec_role="recovery",
        ),
        Slot(
            "final_reflux_ratio",
            SPEC,
            "column_specification",
            "GoalValue",
            "put",
            "",
            "reflux",
            0.01,
            1000.0,
            group="final_second",
            spec_role="reflux_ratio",
        ),
        Slot(
            "condenser_temperature",
            SPEC,
            "column_specification",
            "Goal.SetValue",
            "call",
            "C",
            "temperature",
            *T_RANGE,
            spec_role="condenser_temperature",
            partial_only=True,
        ),
    ),
}
"""The slots per HYSYS type (the fork's ``TYPES``: ``heaterop``, ``coolerop``, ``pumpop``,
``compressor``, ``valveop``, ``flashtank``, ``mixerop``, ``teeop``, ``distillation``; and
``tankop``, a tank) and of a feed stream. Its keys but ``feed`` are the unit types that the
chain builds (``STRUCTURE.md`` section 1); a mixer and a tank have no slot. A column's stage
count and feed stage are D0's (``d0_driver``)."""

SPEC_PAIRS = (
    ("reflux_ratio", "distillate_rate"),
    ("purity", "reflux_ratio"),
    ("purity", "recovery"),
    ("purity", "distillate_rate"),
)
"""The column's specification pairs in the order the repair menu switches them (brief
step 7): the start pair, then purity with the reflux ratio, then purity with recovery,
then purity with the distillate rate held (the reflux ratio floats: a purity goal that a
held reflux ratio cannot reach may be reached at a held product rate; the members are
those of the purity and the draw-rate specifications, both verified).
A partial condenser has one degree of freedom more: its condenser-temperature
specification stays active beside every pair."""

CONDENSER_TYPE_CODES = {"total": 1}
"""``condenser.CondenserType.put``: 1 turned the template's partial condenser into a total
one (registry). The template's condenser is partial, so "partial" writes nothing."""


@dataclass(frozen=True)
class DefaultRow:
    id: str
    label: str
    quantity: str
    value: float | None
    unit: str
    rule: str
    source: str
    note: str


def load_defaults(path: Path = DEFAULTS_PATH) -> dict[str, DefaultRow]:
    """``defaults.csv``: every row labelled DEFAULT, with its source."""
    rows: dict[str, DefaultRow] = {}
    with open(path, encoding="utf-8", newline="") as handle:
        for raw in csv.DictReader(handle):
            value = raw["value"].strip()
            row = DefaultRow(
                raw["id"].strip(),
                raw["label"].strip(),
                raw["quantity"].strip(),
                float(value) if value else None,
                raw["unit"].strip(),
                raw["rule"].strip(),
                raw["source"].strip(),
                raw["note"].strip(),
            )
            if row.id in rows:
                raise ValueError(f"defaults.csv names {row.id!r} twice")
            if row.label != "DEFAULT" or not row.source:
                raise ValueError(
                    f"defaults.csv row {row.id!r} is not labelled DEFAULT with a source"
                )
            rows[row.id] = row
    return rows


def template_for(hysys_type: str) -> tuple[Slot, ...]:
    try:
        return TEMPLATES[hysys_type]
    except KeyError:
        raise KeyError(f"no template for the HYSYS type {hysys_type!r}") from None


def slot(hysys_type: str, name: str) -> Slot:
    for item in template_for(hysys_type):
        if item.name == name:
            return item
    raise KeyError(f"{hysys_type} has no slot {name!r}")


def slot_for(
    object_kind: str, member: str, access: str, slot_id: str = ""
) -> Slot | None:
    """The template slot of a proposal: the one with its object kind, member and access,
    the one named by the slot id's last part (``<label>:<slot name>``) first; None for a
    member that no template has (a switch, a cap: a code action)."""
    name = slot_id.rsplit(":", 1)[-1] if ":" in slot_id else ""
    matches = [
        s
        for template in TEMPLATES.values()
        for s in template
        if (s.object_kind, s.member, s.access) == (object_kind, member, access)
    ]
    named = [s for s in matches if s.name == name]
    return (named or matches or [None])[0]


def start_pair(
    feed_kgmole_h: float,
    z_light: float,
    x_distillate: float,
    *,
    alpha: float,
    case_basis: Any,
) -> dict[str, Any]:
    """The column's start pair (amendment 4, item 4): the distillate rate takes the light
    key's whole flow in the feed at the purity target, D = F z / x_D (capped at the
    feed), and the reflux ratio is ``case_basis.default_reflux`` (DEFAULT)."""
    if not (feed_kgmole_h > 0 and 0 < z_light < 1 and 0 < x_distillate <= 1):
        raise ValueError(
            "the start pair needs a positive feed and fractions inside (0, 1)"
        )
    distillate = min(feed_kgmole_h * z_light / x_distillate, feed_kgmole_h)
    reflux = case_basis.default_reflux(alpha, z_light, x_distillate)
    return {
        "distillate_kgmole_h": distillate,
        "reflux_ratio": float(reflux.reflux_ratio),
        "rules": {"distillate_rate": "D = F z / x_D", "reflux_ratio": reflux.rule},
    }


def release_deadline_s(stages: int, defaults: Mapping[str, DefaultRow]) -> float:
    """The release deadline by stage count (amendment 4, item 5): base + per stage."""
    return defaults["RELEASE-S"].value + defaults["RELEASE-PER-STAGE-S"].value * max(
        int(stages), 0
    )


def column_cap(defaults: Mapping[str, DefaultRow], *, final: bool = False) -> int:
    return int(defaults["COLUMN-CAP-FINAL" if final else "COLUMN-CAP-START"].value)


CALLS_PER_PART = "CALLS_PER_PART"
"""The row of ``defaults.csv`` that gives the calls each part of the run's order adds to
the call limit (amendment 29, 29.3, item 2; ``free_rounds.call_limit``)."""

PURITY_STEPS = "COLUMN-PURITY-STEPS"
"""The row of ``defaults.csv`` that gives the steps of the column step's ramp of the
purity goal (amendment 80, 80.3, item 3; ``column_step.ramp_goals``)."""

PURITY_HALVINGS = "COLUMN-PURITY-HALVINGS"
"""The row of ``defaults.csv`` that gives how many times the column step's ramp of the
purity goal may halve its step where a step does not converge (amendment 89, 89.3, item
3; ``column_step``'s ``_ramp_steps``)."""

REFLUX_RAISE = "COLUMN-REFLUX-RAISE"
"""The row of ``defaults.csv`` that gives the factor by which a rule's call of the column
step raises the reflux ratio's start goal, once the ramp of the purity goal has stopped
on each purity pair of the order (FIX-D0E's reflux raise; ``column_step.run``,
``reflux_raise``): raise k writes the start goal times this factor to the power k."""

REFLUX_RAISES = "COLUMN-REFLUX-RAISES"
"""The row of ``defaults.csv`` that gives how many such raises a call may make; 0: none,
the call stops as it did before the raise."""

RUN_ROWS = frozenset(
    {CALLS_PER_PART, PURITY_STEPS, PURITY_HALVINGS, REFLUX_RAISE, REFLUX_RAISES}
)
"""The rows of ``defaults.csv`` that set the run and are no value of a flowsheet: no
model's prompt shows them (amendment 34, 34.2, item 4; the ramp's steps are how the
column step runs, not a value of the column, and so are the raises of the reflux
ratio)."""


def purity_steps(defaults: Mapping[str, DefaultRow]) -> int:
    """The row ``COLUMN-PURITY-STEPS``: a whole number of at least 1. Any other value, or
    no row, is :class:`ValueError`; the stage reads it with ``defaults.csv``, before its
    session, as it reads ``CALLS_PER_PART``."""
    row = defaults.get(PURITY_STEPS)
    if row is None:
        raise ValueError(
            f"defaults.csv has no row {PURITY_STEPS}: it must be a whole number of at"
            " least 1"
        )
    value = row.value
    if value is None or not float(value).is_integer() or value < 1:
        raise ValueError(
            f"defaults.csv row {PURITY_STEPS} must be a whole number of at least 1,"
            f" not {value!r}"
        )
    return int(value)


def purity_halvings(defaults: Mapping[str, DefaultRow]) -> int:
    """The row ``COLUMN-PURITY-HALVINGS``: a whole number of at least 0. Any other
    value, or no row, is :class:`ValueError`; the stage reads it with ``defaults.csv``,
    before its session, as it reads ``COLUMN-PURITY-STEPS``."""
    row = defaults.get(PURITY_HALVINGS)
    if row is None:
        raise ValueError(
            f"defaults.csv has no row {PURITY_HALVINGS}: it must be a whole number of"
            " at least 0"
        )
    value = row.value
    if value is None or not float(value).is_integer() or value < 0:
        raise ValueError(
            f"defaults.csv row {PURITY_HALVINGS} must be a whole number of at least 0,"
            f" not {value!r}"
        )
    return int(value)


def reflux_raise_factor(defaults: Mapping[str, DefaultRow]) -> float:
    """The row ``COLUMN-REFLUX-RAISE``: a number above 1. Any other value, or no row, is
    :class:`ValueError`; the stage reads it with ``defaults.csv``, before its session,
    as it reads ``COLUMN-PURITY-STEPS``."""
    row = defaults.get(REFLUX_RAISE)
    if row is None:
        raise ValueError(
            f"defaults.csv has no row {REFLUX_RAISE}: it must be a number above 1"
        )
    value = row.value
    if value is None or not math.isfinite(value) or value <= 1:
        raise ValueError(
            f"defaults.csv row {REFLUX_RAISE} must be a number above 1, not {value!r}"
        )
    return float(value)


def reflux_raise_count(defaults: Mapping[str, DefaultRow]) -> int:
    """The row ``COLUMN-REFLUX-RAISES``: a whole number of at least 0. Any other value,
    or no row, is :class:`ValueError`; the stage reads it with ``defaults.csv``, before
    its session, as it reads ``COLUMN-PURITY-HALVINGS``."""
    row = defaults.get(REFLUX_RAISES)
    if row is None:
        raise ValueError(
            f"defaults.csv has no row {REFLUX_RAISES}: it must be a whole number of at"
            " least 0"
        )
    value = row.value
    if value is None or not float(value).is_integer() or value < 0:
        raise ValueError(
            f"defaults.csv row {REFLUX_RAISES} must be a whole number of at least 0,"
            f" not {value!r}"
        )
    return int(value)


def calls_per_part(defaults: Mapping[str, DefaultRow]) -> int:
    """The row ``CALLS_PER_PART``: a whole number of at least 1. Any other value, or no
    row, is :class:`ValueError`; the stage reads it with ``defaults.csv``, before its
    session (amendment 29, 29.3)."""
    row = defaults.get(CALLS_PER_PART)
    if row is None:
        raise ValueError(
            f"defaults.csv has no row {CALLS_PER_PART}: it must be a whole number of at"
            " least 1"
        )
    value = row.value
    if value is None or not float(value).is_integer() or value < 1:
        raise ValueError(
            f"defaults.csv row {CALLS_PER_PART} must be a whole number of at least 1,"
            f" not {value!r}"
        )
    return int(value)
