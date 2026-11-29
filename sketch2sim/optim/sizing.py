"""E2's sizing from a solved case and the cs4 unit-to-correlation table (plan 7.3, row CapEx).

Session K, 2026-11-28, under ``orch_decisions_k_e2_part2.md``, points 14 and 15
(auto mode, for Haochen's confirmation; each default stands in one named
constant below). Every size comes from a scaled HYSYS read or from E1's costed
bed volumes; every constant from ``settings_resolved.json``.

- Heaters, coolers and column duties (cs4 has no ``heatexop``): A = |Q| / (U F
  dT_lm), dT_lm counter-current from the process ends (raw group
  ``stream_T_C``) and the utility row's supply and return temperatures, a blank
  return being a condensing utility at its supply temperature; F = 1
  (:data:`F_UTILITY_EXCHANGER`, flagged); U from the hand-written service of
  :data:`CS4_SERVICES`. A terminal difference at or below 0 gives no area.
- Vessels wait for a fill-fraction row (H6) and a verified liquid-density read;
  the column diameter waits for its pinned flooding source. Both are None,
  flagged, never Turton's or the template's 1.5 m.
- Pumps take the power drawn as their shaft power; a compressor its fluid
  power = the power drawn x the efficiency the manifest writes (C-101: 75 %),
  flagged; the fired heater its duty.
- R-101 is one vertical vessel holding both beds, costed at the written bed
  volumes x scale_factor (A2): the sum of ``raw.bed_volumes_m3``.
- One cost item per HYSYS unit: an installed spare (A/B) is not costed.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from sketch2sim.optim import metrics
from sketch2sim.optim.metrics import CostItem, MetricsError

__all__ = [
    "CS4_COST_TABLE",
    "CS4_EXCHANGER_STREAMS",
    "CS4_SERVICES",
    "F_UTILITY_EXCHANGER",
    "FLAG_AREA_NOT_COMPUTED",
    "FLAG_CATALYST_NOT_COSTED",
    "FLAG_COMPRESSOR_EFFICIENCY",
    "FLAG_DIAMETER_NOT_PINNED",
    "FLAG_F_ASSUMED",
    "FLAG_SPARE_NOT_COSTED",
    "FLAG_TEMPERATURE_GAP",
    "FLAG_VESSEL_WAITS",
    "NO_COST_ITEM",
    "SIZE_KINDS",
    "CostSpec",
    "SizedItem",
    "capex_or_missing",
    "class_gaps",
    "compressor_fluid_power_kW",
    "cylinder_from_volume",
    "exchanger_area_m2",
    "lmtd",
    "size_items",
    "terminal_differences",
]

# ---------------------------------------------------------------------------
# Defaults decided in auto mode (orch_decisions_k_e2_part2.md), one place each
# ---------------------------------------------------------------------------

# Point 14 (1): F of a heater or cooler on a utility (no document gives it).
F_UTILITY_EXCHANGER = 1.0
FLAG_F_ASSUMED = "F = 1 assumed for a utility exchanger"
FLAG_AREA_NOT_COMPUTED = "area: not computed"
FLAG_VESSEL_WAITS = (
    "volume: not computed, waits for a fill-fraction row (H6) and a verified "
    "liquid-density read"
)
FLAG_DIAMETER_NOT_PINNED = (
    "diameter: not computed, the flooding equations' source is not pinned yet"
)
FLAG_COMPRESSOR_EFFICIENCY = (
    "fluid power = power drawn x the manifest's written efficiency; the member "
    "read is unverified"
)
FLAG_SPARE_NOT_COSTED = "installed spare not costed"
FLAG_CATALYST_NOT_COSTED = "catalyst not costed (first charge and replacement)"
FLAG_TEMPERATURE_GAP = (
    "pressure factor: Eq. A.2 has no temperature term (a wall at 650 to 700 C "
    "is under-costed)"
)
NO_COST_ITEM = "no cost item"

# Point 14 (1): the U-by-service row of each cs4 duty, a rendering in one place.
# None: no shipped row fits (H5).
CS4_SERVICES: dict[str, str | None] = {
    "E-101": "steam-light organics",  # its two-phase feed is vaporized
    "E-102": "gas-cooling water",
    "E-103": None,  # a liquid heated by condensing steam without boiling (H5)
    "E-105": None,  # a liquid cooled by cooling water (H5)
    "T-101/cond": "condensing organic-cooling water",
    "T-101/reb": "steam-light organics",
}

# The process streams at each end of a cs4 duty (inlet, outlet), as read into
# stream_T_C. The reboiler's process side is taken as isothermal at the column
# bottoms; the condenser's inlet is the top stage, which no lookup word reaches.
CS4_EXCHANGER_STREAMS: dict[str, tuple[str, str] | None] = {
    "E-101": ("Mixer outlet to E-101", "Preheated Feed"),
    "E-102": ("Reactor Effluent", "Cooled Reactor Effluent"),
    "E-103": ("Liquid Feed", "Column Feed"),
    "E-105": ("Benzene Product", "Benzene"),
    "T-101/reb": ("Column Bottoms", "Column Bottoms"),
    "T-101/cond": None,
}


@dataclass(frozen=True)
class CostSpec:
    """One cost item of a unit: its key, correlation class, size kind and reason."""

    key: str
    equipment_class: str
    size: str
    reason: str
    flags: tuple[str, ...] = ()


# Point 15: the cs4 table, unit id -> its items (or NO_COST_ITEM with a reason).
# Classes are shipped rows, each "unconfirmed" until Turton's Table 1.7 is read.
_UNCONFIRMED = "class unconfirmed until Turton's Table 1.7 is read"
CS4_COST_TABLE: dict[str, tuple[CostSpec, ...] | str] = {
    "V-101": (
        CostSpec(
            "V-101", "Pressure vessels: Horizontal", "vessel_volume", _UNCONFIRMED
        ),
    ),
    "P-101A/B": (
        CostSpec(
            "P-101A/B",
            "Pumps: Centrifugal",
            "shaft_power",
            _UNCONFIRMED,
            (FLAG_SPARE_NOT_COSTED,),
        ),
    ),
    "MIXER_TO_E-101": f"{NO_COST_ITEM}: a pipe junction",
    "E-101": (CostSpec("E-101", "Heat exchangers: Fixed tube", "area", _UNCONFIRMED),),
    "H-101": (
        CostSpec(
            "H-101",
            "Boilers, heaters, & furnaces: Nonreactive fired heater",
            "fired_duty",
            _UNCONFIRMED,
        ),
    ),
    "R-101": (
        CostSpec(
            "R-101",
            "Pressure vessels: Vertical",
            "bed_volume",
            "one vessel holding both beds (point 15)",
            (FLAG_TEMPERATURE_GAP, FLAG_CATALYST_NOT_COSTED),
        ),
    ),
    "C-101A/B": (
        CostSpec(
            "C-101A/B",
            "Compressors, fans, & blowers: Compressor, centrifugal / axial / reciprocating",
            "fluid_power",
            _UNCONFIRMED,
            (FLAG_SPARE_NOT_COSTED,),
        ),
        CostSpec(
            "C-101A/B drive",
            "Motors & generators: Explosion-proof",
            "shaft_power",
            _UNCONFIRMED,
        ),
    ),
    "TEE_FROM_C-101A/B": f"{NO_COST_ITEM}: a pipe junction",
    "E-102": (CostSpec("E-102", "Heat exchangers: Fixed tube", "area", _UNCONFIRMED),),
    "V-102": (
        CostSpec("V-102", "Pressure vessels: Vertical", "vessel_volume", _UNCONFIRMED),
    ),
    "TEE_FROM_V-102_OVERHEAD": f"{NO_COST_ITEM}: a pipe junction",
    "V-103": (
        CostSpec("V-103", "Pressure vessels: Vertical", "vessel_volume", _UNCONFIRMED),
    ),
    "E-103": (CostSpec("E-103", "Heat exchangers: Fixed tube", "area", _UNCONFIRMED),),
    "T-101": (
        CostSpec("T-101", "Towers: Tray and packed", "tower_volume", _UNCONFIRMED),
        CostSpec("T-101 trays", "Trays: Sieve", "tray_area", _UNCONFIRMED),
        CostSpec("T-101/cond", "Heat exchangers: Fixed tube", "area", _UNCONFIRMED),
        CostSpec("T-101/reb", "Heat exchangers: Kettle reboiler", "area", _UNCONFIRMED),
    ),
    "E-105": (CostSpec("E-105", "Heat exchangers: Fixed tube", "area", _UNCONFIRMED),),
    "RCY-1": f"{NO_COST_ITEM}: a logical operation",
    "RCY-2": f"{NO_COST_ITEM}: a logical operation",
}


# ---------------------------------------------------------------------------
# Kernels over plain floats
# ---------------------------------------------------------------------------


def lmtd(dt1: float, dt2: float) -> float:
    """Log-mean temperature difference of two terminal differences, both above 0."""
    a = metrics.positive("terminal difference 1 (K)", dt1)
    b = metrics.positive("terminal difference 2 (K)", dt2)
    if math.isclose(a, b, rel_tol=1e-12, abs_tol=0.0):
        return a
    return (a - b) / math.log(a / b)


def terminal_differences(
    process_in_C: float,
    process_out_C: float,
    supply_C: float,
    return_C: float | None,
    *,
    heating: bool,
) -> tuple[float, float]:
    """The two terminal differences of a counter-current utility exchanger (K).

    A blank return is a condensing utility at its supply temperature. Heating:
    (supply - process out, return - process in); cooling: (process in - return,
    process out - supply).
    """
    t_in = metrics.finite("process inlet (C)", process_in_C)
    t_out = metrics.finite("process outlet (C)", process_out_C)
    supply = metrics.finite("utility supply (C)", supply_C)
    back = (
        supply if return_C is None else metrics.finite("utility return (C)", return_C)
    )
    if heating:
        return supply - t_out, back - t_in
    return t_in - back, t_out - supply


def exchanger_area_m2(duty_kW: float, u_W_m2K: float, f: float, lmtd_K: float) -> float:
    """A = |Q| / (U F dT_lm), with Q in kW and U in W/m2 K (plan 7.3, row CapEx)."""
    return (
        abs(metrics.finite("duty_kW", duty_kW))
        * 1000.0
        / (
            metrics.positive("U (W/m2 K)", u_W_m2K)
            * metrics.positive("F", f)
            * metrics.positive("dT_lm (K)", lmtd_K)
        )
    )


def cylinder_from_volume(volume_m3: float, l_over_d: float) -> tuple[float, float]:
    """A plain cylinder's diameter and length (m) from its volume and L/D."""
    v = metrics.positive("volume (m3)", volume_m3)
    ratio = metrics.positive("L/D", l_over_d)
    diameter = (4.0 * v / (math.pi * ratio)) ** (1.0 / 3.0)
    return diameter, ratio * diameter


def compressor_fluid_power_kW(power_drawn_kW: float, efficiency: float) -> float:
    """Fluid power = power drawn x the compressor's efficiency (point 14 (4))."""
    eff = metrics.positive("compressor efficiency", efficiency)
    if eff > 1.0:
        raise MetricsError(
            f"compressor efficiency must be in (0, 1], got {efficiency!r}"
        )
    return abs(metrics.finite("power_kW", power_drawn_kW)) * eff


# ---------------------------------------------------------------------------
# Items and CapEx
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class SizedItem:
    """A cost item with its size (None where it waits), the unit it belongs to and flags."""

    unit: str
    spec: CostSpec
    size: float | None
    size_unit: str | None
    flags: tuple[str, ...] = ()
    missing: tuple[str, ...] = ()


# Point 14: the size kinds of the table, with the unit of each and the field
# under which e2_breakdown.sizes reports it (a code-side key beyond schemas 7's
# diameter_m and height_m).
SIZE_KINDS: dict[str, tuple[str, str]] = {
    "shaft_power": ("kW", "shaft_power_kW"),
    "fluid_power": ("kW", "fluid_power_kW"),
    "fired_duty": ("kW", "duty_kW"),
    "area": ("m2", "area_m2"),
    "bed_volume": ("m3", "volume_m3"),
    "vessel_volume": ("m3", "volume_m3"),
    "tower_volume": ("m3", "volume_m3"),
    "tray_area": ("m2", "area_m2"),
}


def _field(unit: str, key: str, name: str) -> str:
    if key == unit:
        return name
    return f"{key[len(unit) :].strip(' /')}_{name}" if key.startswith(unit) else name


def _area(
    settings: Mapping[str, Any],
    key: str,
    duty_kW: float | None,
    utility: str | None,
    stream_T_C: Mapping[str, float] | None,
) -> tuple[float | None, list[str]]:
    flags: list[str] = []
    service = CS4_SERVICES.get(key)
    ends = CS4_EXCHANGER_STREAMS.get(key)
    if duty_kW is None:
        return None, [f"{FLAG_AREA_NOT_COMPUTED}: the duty read is missing"]
    if service is None:
        return None, [f"{FLAG_AREA_NOT_COMPUTED}: no shipped U service fits (H5)"]
    if ends is None:
        return None, [f"{FLAG_AREA_NOT_COMPUTED}: no reachable read of the inlet"]
    if stream_T_C is None:
        return None, [
            f"{FLAG_AREA_NOT_COMPUTED}: raw group stream_T_C absent (session I adds it)"
        ]
    if ends[0] not in stream_T_C or ends[1] not in stream_T_C:
        return None, [f"{FLAG_AREA_NOT_COMPUTED}: no temperature read of {ends}"]
    table = settings.get("sizing", {}).get("u_by_service_W_m2K", {})
    cell = table.get(service) if isinstance(table, Mapping) else None
    if not isinstance(cell, Mapping) or cell.get("value") is None:
        return None, [
            f"{FLAG_AREA_NOT_COMPUTED}: sizing.u_by_service.{service} missing"
        ]
    u = metrics.positive(f"sizing.u_by_service.{service}", cell["value"])
    row = metrics.wide_row(settings, "utilities", utility) if utility else None
    supply = (
        None
        if row is None
        else metrics.row_value(row, "supply_T_C", path=f"utilities.{utility}")
    )
    if supply is None:
        return None, [
            f"{FLAG_AREA_NOT_COMPUTED}: utilities.{utility}.supply_T_C missing"
        ]
    back = metrics.row_value(row, "return_T_C", path=f"utilities.{utility}")
    heating = metrics.utility_family(utility) in metrics.HEATING_FAMILIES
    dt1, dt2 = terminal_differences(
        stream_T_C[ends[0]], stream_T_C[ends[1]], supply, back, heating=heating
    )
    if dt1 <= 0 or dt2 <= 0:
        return None, [
            f"{FLAG_AREA_NOT_COMPUTED}: a terminal difference at or below 0 "
            f"({dt1!r} K, {dt2!r} K)"
        ]
    flags.append(FLAG_F_ASSUMED)
    if ends[0] == ends[1]:
        flags.append("process side taken as isothermal at the column bottoms")
    area = exchanger_area_m2(duty_kW, u, F_UTILITY_EXCHANGER, lmtd(dt1, dt2))
    return area, flags


def size_items(
    settings: Mapping[str, Any],
    table: Mapping[str, tuple[CostSpec, ...] | str],
    *,
    duties_kW: Mapping[str, float | None],
    powers_kW: Mapping[str, float | None],
    utilities: Mapping[str, str],
    stream_T_C: Mapping[str, float] | None,
    bed_volumes_m3: Mapping[str, float] | None,
    beds: Mapping[str, Sequence[str]],
    compressor_efficiency: Mapping[str, float],
    columns: Mapping[str, tuple[int, bool]],
) -> tuple[list[SizedItem], dict[str, dict[str, Any]], dict[str, list[str]]]:
    """Every item of the table sized from one point's scaled reads.

    Returns the items, ``e2_breakdown.sizes`` keyed by unit, and the flags keyed
    by unit. A size that waits is None and flagged; nothing is raised for a
    converged point's values.
    """
    items: list[SizedItem] = []
    sizes: dict[str, dict[str, Any]] = {}
    flags: dict[str, list[str]] = {}
    for unit, specs in sorted(table.items()):
        if isinstance(specs, str):
            continue
        for spec in specs:
            size_unit, name = SIZE_KINDS[spec.size]
            item_flags = list(spec.flags)
            size: float | None = None
            if spec.size == "shaft_power":
                value = powers_kW.get(unit)
                size = None if value is None else abs(value)
            elif spec.size == "fluid_power":
                value = powers_kW.get(unit)
                eff = compressor_efficiency.get(unit)
                if value is not None and eff is not None:
                    size = compressor_fluid_power_kW(value, eff)
                    item_flags.append(FLAG_COMPRESSOR_EFFICIENCY)
            elif spec.size == "fired_duty":
                value = duties_kW.get(spec.key)
                size = None if value is None else abs(value)
            elif spec.size == "area":
                size, more = _area(
                    settings,
                    spec.key,
                    duties_kW.get(spec.key),
                    utilities.get(spec.key),
                    stream_T_C,
                )
                item_flags.extend(more)
            elif spec.size == "bed_volume":
                names = beds.get(unit, ())
                if (
                    bed_volumes_m3 is not None
                    and names
                    and all(n in bed_volumes_m3 for n in names)
                ):
                    size = math.fsum(
                        metrics.positive(f"bed volume {n}", bed_volumes_m3[n])
                        for n in names
                    )
                else:
                    item_flags.append(
                        "volume: the bed volumes are missing from the row"
                    )
            elif spec.size == "vessel_volume":
                item_flags.append(FLAG_VESSEL_WAITS)
            elif spec.size in ("tower_volume", "tray_area"):
                item_flags.append(FLAG_DIAMETER_NOT_PINNED)
                if spec.size == "tower_volume" and unit in columns:
                    n_stages, has_cr = columns[unit]
                    column = metrics.column_size(
                        settings, n_stages=n_stages, has_condenser_or_reboiler=has_cr
                    )
                    sizes.setdefault(unit, {})["diameter_m"] = None
                    sizes[unit]["height_m"] = column.height_m
            if size is not None and size == 0:
                size = None
                item_flags.append("size: zero, no cost item")
            sizes.setdefault(unit, {})[_field(unit, spec.key, name)] = size
            if size is not None:
                row = metrics.correlation_row(settings, spec.equipment_class)
                purchased = (
                    metrics.purchased_cost(
                        settings, spec.equipment_class, size, row["size_unit"]
                    )
                    if row.get("size_unit") == size_unit
                    else None
                )
                if purchased is None:
                    raise MetricsError(
                        f"{spec.equipment_class!r} takes its size in "
                        f"{row.get('size_unit')!r}, the table gives {size_unit!r}"
                    )
                item_flags.extend(purchased.flags)
            flags.setdefault(unit, []).extend(
                f"{spec.key}: {text}" if spec.key != unit else text
                for text in item_flags
            )
            items.append(
                SizedItem(unit=unit, spec=spec, size=size, size_unit=size_unit)
            )
    return items, sizes, {k: sorted(set(v)) for k, v in flags.items()}


def class_gaps(settings: Mapping[str, Any], classes: Sequence[str]) -> tuple[str, ...]:
    """The settings paths that keep these classes from a bare-module cost (H4).

    An unknown class is refused (a setup error at the engine's build). A class
    outside Turton's Eq. A.4 form needs an F_BM column; an Eq. A.4 class needs
    B1, B2 and F_M.
    """
    gaps = []
    for name in sorted(set(classes)):
        row = metrics.correlation_row(settings, name)
        if not name.startswith(metrics.EQ_A4_CLASS_PREFIXES):
            gaps.append(f"correlations.{name}: an F_BM column, Table A.5's form (H4)")
            continue
        blank = [c for c in ("B1", "B2", "F_M") if row.get(c) is None]
        if blank:
            gaps.append(f"correlations.{name}.{', '.join(blank)} (H4)")
    return tuple(gaps)


def capex_or_missing(
    settings: Mapping[str, Any], items: Sequence[SizedItem]
) -> tuple[float | None, dict[str, dict[str, float]] | None, tuple[str, ...]]:
    """CapEx (MUSD) and its breakdown by unit, or None with the reasons.

    CapEx needs every item's size and every class's factors; anything short of
    that gives None and the missing rows, never a partial sum (G's point 8).
    """
    missing: list[str] = []
    for item in items:
        if item.size is None:
            missing.append(f"size of {item.spec.key}")
            missing.extend(item.missing)
    missing.extend(class_gaps(settings, [i.spec.equipment_class for i in items]))
    if missing or not items:
        if not items:
            missing.append("no cost item")
        return None, None, tuple(sorted(set(missing)))
    costed = metrics.capex(
        settings,
        [
            CostItem(
                key=i.spec.key,
                equipment_class=i.spec.equipment_class,
                size=i.size,
                size_unit=i.size_unit,
            )
            for i in items
        ],
    )
    by_unit: dict[str, dict[str, float]] = {}
    for item in items:
        entry = costed.item(item.spec.key).as_json()
        unit = by_unit.setdefault(
            item.unit, {"bare_module": 0.0, "base_bare_module": 0.0}
        )
        unit["bare_module"] += entry["bare_module"]
        unit["base_bare_module"] += entry["base_bare_module"]
    return costed.capex_MUSD, dict(sorted(by_unit.items())), ()
