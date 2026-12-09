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
    service_defaults: tuple[str, ...] = ()

    @property
    def id(self) -> str:
        return self.name

    @property
    def default_rows(self) -> tuple[str, ...]:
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

SEPARATOR_TYPES = frozenset({"flashtank"})


def by_service(slot: Slot, *, phase_change: bool) -> Slot:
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

SPEC_PAIRS = (
    ("reflux_ratio", "distillate_rate"),
    ("purity", "reflux_ratio"),
    ("purity", "recovery"),
    ("purity", "distillate_rate"),
)

CONDENSER_TYPE_CODES = {"total": 1}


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
    return defaults["RELEASE-S"].value + defaults["RELEASE-PER-STAGE-S"].value * max(
        int(stages), 0
    )


def column_cap(defaults: Mapping[str, DefaultRow], *, final: bool = False) -> int:
    return int(defaults["COLUMN-CAP-FINAL" if final else "COLUMN-CAP-START"].value)


CALLS_PER_PART = "CALLS_PER_PART"

PURITY_STEPS = "COLUMN-PURITY-STEPS"

PURITY_HALVINGS = "COLUMN-PURITY-HALVINGS"

REFLUX_RAISE = "COLUMN-REFLUX-RAISE"

REFLUX_RAISES = "COLUMN-REFLUX-RAISES"

RUN_ROWS = frozenset(
    {CALLS_PER_PART, PURITY_STEPS, PURITY_HALVINGS, REFLUX_RAISE, REFLUX_RAISES}
)


def purity_steps(defaults: Mapping[str, DefaultRow]) -> int:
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
