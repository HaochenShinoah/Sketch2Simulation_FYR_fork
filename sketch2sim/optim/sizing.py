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
- The historical vessel and column sizes wait for inventory and diameter.
  The optional cs4 assignments accept a supported separator inventory and
  vapour-capacity check, or a per-point diameter from a verified sizing source.
- Pumps take the power drawn as their shaft power; a compressor its fluid
  power = the power drawn x the efficiency the manifest writes (C-101: 75 %),
  flagged; the fired heater its duty.
- R-101 is one vertical vessel holding both beds, costed at the written bed
  volumes x scale_factor (A2): the sum of ``raw.bed_volumes_m3``.
- The compressor and its drive are separate purchases, as are the column shell,
  trays, condenser and reboiler. An installed spare (A/B) is not costed.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass, replace
from typing import Any

from sketch2sim.optim import capex_costing, metrics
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
    "cost_table_gaps",
    "area_coefficient",
    "compressor_fluid_power_kW",
    "cylinder_from_volume",
    "exchanger_area_m2",
    "lmtd",
    "service_u",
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
# K's hand-back lists these class mappings as unconfirmed against Table 1.7.
_UNCONFIRMED = "correlation class unconfirmed against Turton's Table 1.7"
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
            (FLAG_TEMPERATURE_GAP, FLAG_CATALYST_NOT_COSTED, _UNCONFIRMED),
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
    if a == b:
        return a
    lo, hi = min(a, b), max(a, b)
    delta = hi - lo
    relative_difference = delta / lo
    if math.isfinite(relative_difference):
        return delta / math.log1p(relative_difference)
    # The ratio can overflow even when the logarithmic mean is representable.
    return delta / (math.log(hi) - math.log(lo))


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
    scope: str | None = None
    pressure: capex_costing.OperatingPressure | None = None
    diameter: capex_costing.Observation | None = None
    tray_count: int | None = None
    allowance_ratio: float | None = None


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


def service_u(settings: Mapping[str, Any], service: str) -> tuple[float | None, str]:
    """The resolved service coefficient in W/m2 K and its settings path."""
    path = f"sizing.u_by_service_W_m2K.{service}"
    sizing_rows = settings.get("sizing", {})
    table = (
        sizing_rows.get("u_by_service_W_m2K", {})
        if isinstance(sizing_rows, Mapping)
        else {}
    )
    cell = table.get(service) if isinstance(table, Mapping) else None
    if cell is None or (isinstance(cell, Mapping) and cell.get("value") is None):
        return None, path
    value = metrics.setting_number(settings, "sizing", "u_by_service_W_m2K", service)
    return metrics.positive(path, value), path


def area_coefficient(
    settings: Mapping, key: str, utility: str | None, *, scope: str | None = None
) -> tuple[float | None, str]:
    """Return the bound U or the specific missing path for the E2 read planner."""
    if scope == "cs4" and "capex_inputs" in settings:
        # E-104 and E-106 are identified by these column duties and utilities.
        column_utilities = {"T-101/cond": "Cooling Water", "T-101/reb": "MP Steam"}
        if key in column_utilities and utility != column_utilities[key]:
            return None, f"unmatched cs4 column duty {key} on {utility!r}"
        if key in ("E-103", "E-105"):
            steam = utility is not None and metrics.utility_family(utility) == "steam"
            if (key == "E-103" and not steam) or (
                key == "E-105" and utility != "Cooling Water"
            ):
                return None, f"no approved U for the {key} duty on {utility!r}"
            return capex_costing.sizing_value(
                settings,
                scope,
                key,
                "overall_heat_transfer_coefficient",
                correction=F_UTILITY_EXCHANGER,
            )
    service = CS4_SERVICES.get(key)
    if service is None:
        return None, "no shipped U service fits (H5)"
    return service_u(settings, service)


def _area(
    settings: Mapping[str, Any],
    key: str,
    duty_kW: float | None,
    utility: str | None,
    stream_T_C: Mapping[str, float] | None,
    *,
    scope: str | None = None,
    physical_ends: tuple[capex_costing.Observation, capex_costing.Observation]
    | None = None,
) -> tuple[float | None, list[str]]:
    flags: list[str] = []
    ends = CS4_EXCHANGER_STREAMS.get(key)
    if duty_kW is None:
        return None, [f"{FLAG_AREA_NOT_COMPUTED}: the duty read is missing"]
    u, path = area_coefficient(settings, key, utility, scope=scope)
    if u is None:
        detail = (
            f"{path} missing" if path.startswith(("sizing.", "capex_inputs.")) else path
        )
        return None, [f"{FLAG_AREA_NOT_COMPUTED}: {detail}"]
    if physical_ends is not None:
        t_in, t_out = (capex_costing.observed(read) for read in physical_ends)
        if t_in is None or t_out is None:
            return None, [
                f"{FLAG_AREA_NOT_COMPUTED}: missing bound process-end temperature"
            ]
    else:
        if ends is None:
            return None, [f"{FLAG_AREA_NOT_COMPUTED}: no reachable read of the inlet"]
        if stream_T_C is None:
            return None, [
                f"{FLAG_AREA_NOT_COMPUTED}: raw group stream_T_C absent (session I adds it)"
            ]
        if ends[0] not in stream_T_C or ends[1] not in stream_T_C:
            return None, [f"{FLAG_AREA_NOT_COMPUTED}: no temperature read of {ends}"]
        t_in, t_out = stream_T_C[ends[0]], stream_T_C[ends[1]]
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
    dt1, dt2 = terminal_differences(t_in, t_out, supply, back, heating=heating)
    if scope == "cs4" and duty_kW != 0:
        if (key == "E-103" and t_out <= t_in) or (key == "E-105" and t_out >= t_in):
            direction = "increase" if heating else "decrease"
            return None, [
                f"{FLAG_AREA_NOT_COMPUTED}: {key} sensible liquid service requires a "
                f"temperature {direction} from inlet {t_in:g} to outlet {t_out:g} °C"
            ]
    if dt1 <= 0 or dt2 <= 0:
        return None, [
            f"{FLAG_AREA_NOT_COMPUTED}: a terminal difference at or below 0 "
            f"({dt1!r} K, {dt2!r} K)"
        ]
    flags.append(FLAG_F_ASSUMED)
    if ends is not None and ends[0] == ends[1]:
        if physical_ends is None or physical_ends[0] == physical_ends[1]:
            flags.append("process side taken as isothermal at the column bottoms")
    area = exchanger_area_m2(duty_kW, u, F_UTILITY_EXCHANGER, lmtd(dt1, dt2))
    return area, flags


def _bed_volume(
    names: Sequence[str], volumes: Mapping[str, float] | None
) -> tuple[float | None, list[str]]:
    if not names or volumes is None:
        return None, ["volume: the bed volumes are missing from the row"]
    flags = []
    values = []
    for name in names:
        if name not in volumes:
            flags.append(f"volume: the bed volumes are missing from the row ({name})")
            continue
        value = metrics.finite(f"bed volume {name}", volumes[name])
        if value <= 0:
            flags.append(f"volume: {name} is nonpositive ({value!r} m3)")
        values.append(value)
    return (None if flags else math.fsum(values)), flags


def _record_flags(
    by_unit: dict[str, list[str]], unit: str, key: str, messages: Sequence[str]
) -> None:
    unit_flags = by_unit.setdefault(unit, [])
    for text in messages:
        message = text if key == unit else f"{key}: {text}"
        if message not in unit_flags:
            unit_flags.append(message)


def _cs4_item(unit: str, spec: CostSpec) -> bool:
    choices = CS4_COST_TABLE.get(unit)
    return isinstance(choices, tuple) and any(
        entry.key == spec.key and entry.size == spec.size for entry in choices
    )


def _bound_purchase(settings: Mapping, unit: str, spec: CostSpec) -> Mapping | None:
    if not _cs4_item(unit, spec):
        return None
    return capex_costing.purchase(settings, "cs4", spec.key)


def _separator_size(
    settings: Mapping, unit: str, physical: capex_costing.PhysicalInputs
):
    fill, path = capex_costing.sizing_value(
        settings, "cs4", unit, "working_fill_fraction"
    )
    if fill is None:
        return None, [
            f"volume: {path} missing; a supported inventory basis is required"
        ]
    flow = physical.separators.get(unit)
    throughput = capex_costing.observed(flow.liquid_m3_h) if flow else None
    if flow is None or throughput is None or throughput <= 0:
        return None, ["volume: scaled, verified liquid throughput (m3/h) missing"]
    if (
        flow.holdup_setting not in ("holdup_min_feed", "holdup_min_reflux")
        or not flow.holdup_source.strip()
    ):
        return None, ["volume: a supported workbook holdup assignment is missing"]
    if not flow.capacity_source.strip():
        return None, ["volume: supporting separator vapour-capacity check missing"]
    minutes = metrics.positive(
        "holdup (min)", metrics.setting_number(settings, "sizing", flow.holdup_setting)
    )
    return throughput * minutes / (60 * fill), []


def _vapour_capacity_diameter(study, liquid_properties, gas, liquid_diameter, evidence):
    """Check the actual gas loading on the larger of the two candidate diameters."""
    capacity = study.v103_capacity
    if (
        gas is None
        or capacity is None
        or capacity.point != study.point
        or not capacity.point.valid()
        or capacity.orientation != "vertical"
        or not isinstance(capacity.internals, str)
        or not capacity.internals.strip()
        or capacity.disengagement_verified is not True
        or not isinstance(capacity.disengagement_source, str)
        or not capacity.disengagement_source.strip()
    ):
        return (
            None,
            "V-103 needs the candidate's gas port, vertical internals and supported disengagement check",
        )
    gas_properties = gas.phase_properties(study.scale_factor)
    gas_flow = gas_properties.volume_m3_h
    rho_liquid = liquid_properties.mass_density_kg_m3
    rho_gas = gas_properties.mass_density_kg_m3
    k = capex_costing.sourced_value(capacity.k_m_s, ("m/s",))
    fraction = capex_costing.sourced_value(
        capacity.operating_fraction, ("fraction", "-")
    )
    free_area = capex_costing.sourced_value(
        capacity.free_area_fraction, ("fraction", "-")
    )
    minimum = capex_costing.sourced_value(
        capacity.minimum_loading_fraction, ("fraction", "-")
    )
    excludes_minimum = bool(
        isinstance(capacity.turndown_not_applicable_source, str)
        and capacity.turndown_not_applicable_source.strip()
    )
    evidence.update(
        gas_flow_target_m3_h=gas_flow,
        gas_flow_basis=gas_properties.volume_method,
        gas_phase_evidence=asdict(gas_properties),
        liquid_density_kg_m3=rho_liquid,
        liquid_density_basis=liquid_properties.density_method,
        gas_density_kg_m3=rho_gas,
        gas_density_basis=gas_properties.density_method,
        k_m_s=k,
        k_source=capacity.k_m_s.source if capacity.k_m_s else None,
        operating_fraction=fraction,
        operating_fraction_source=capacity.operating_fraction.source
        if capacity.operating_fraction
        else None,
        free_area_fraction=free_area,
        free_area_source=capacity.free_area_fraction.source
        if capacity.free_area_fraction
        else None,
        internals=capacity.internals,
        orientation=capacity.orientation,
        disengagement_source=capacity.disengagement_source,
        minimum_loading_fraction=minimum,
        minimum_loading_source=capacity.minimum_loading_fraction.source
        if capacity.minimum_loading_fraction
        else None,
        turndown_not_applicable_source=capacity.turndown_not_applicable_source,
    )
    if gas_properties.conflicts:
        return None, "V-103 vapour outlet: " + "; ".join(gas_properties.conflicts)
    if (
        gas_flow is None
        or rho_gas is None
        or rho_liquid is None
        or not (0 < rho_gas < rho_liquid)
        or k is None
        or k <= 0
        or fraction is None
        or not 0 < fraction <= 1
        or free_area is None
        or not 0 < free_area <= 1
    ):
        return (
            None,
            "V-103 needs supported vapour flow, both mass densities, K, operating and free-area fractions",
        )
    if (
        capacity.minimum_loading_fraction is not None
        and (excludes_minimum or minimum is None or not 0 <= minimum <= fraction)
    ) or (capacity.minimum_loading_fraction is None and not excludes_minimum):
        return (
            None,
            "V-103 needs its applicable minimum loading or a source establishing no minimum",
        )
    flood = k * math.sqrt((rho_liquid - rho_gas) / rho_gas)
    allowed = fraction * flood
    gas_area = gas_flow / 3600 / allowed if allowed > 0 else math.inf
    gas_diameter = math.sqrt(4 * gas_area / (math.pi * free_area))
    if not math.isfinite(gas_diameter) or not math.isfinite(flood) or flood <= 0:
        return None, "V-103 vapour capacity calculation outside finite range"
    selected = max(liquid_diameter, gas_diameter)
    area = math.pi * (selected / 2) * (selected / 2) * free_area
    if not math.isfinite(area) or area <= 0:
        return None, "V-103 available outlet area is outside the finite positive range"
    velocity = (gas_flow / 3600) / area
    reconstructed_loading = velocity / flood
    # The gas-sized section is constructed at exactly this operating fraction.
    # Recomputing it through the rounded diameter can move an inclusive boundary.
    loading = fraction if gas_diameter >= liquid_diameter else reconstructed_loading
    evidence.update(
        limit_velocity_m_s=flood,
        allowable_velocity_m_s=allowed,
        vapour_min_diameter_m=gas_diameter,
        selected_diameter_m=selected,
        available_vapour_area_m2=area,
        operating_velocity_m_s=velocity,
        loading_fraction=loading,
        reconstructed_loading_fraction=reconstructed_loading,
    )
    if minimum is not None and loading < minimum:
        return (
            None,
            "V-103 selected diameter is below the supported minimum gas loading",
        )
    return selected, None


def _study_drum_size(settings, unit, study, evidence):
    """Size the heater feed buffer or the vertical flash drum at target production."""
    liquid = study.port(unit, "LiquidProduct") if study else None
    if liquid is None:
        return None, None, ["missing current-point, bound liquid outlet for " + unit]
    liquid_properties = liquid.phase_properties(study.scale_factor)
    throughput = liquid_properties.volume_m3_h
    fill, fill_path = capex_costing.sizing_value(
        settings, "cs4", unit, "working_fill_fraction"
    )
    minutes, time_path = capex_costing.sizing_value(
        settings, "cs4", unit, "liquid_holdup_time"
    )
    evidence.update(
        liquid_flow_target_m3_h=throughput,
        liquid_flow_basis=liquid_properties.volume_method,
        liquid_phase_evidence=asdict(liquid_properties),
        fill_fraction=fill,
        fill_setting=fill_path,
        holdup_min=minutes,
        holdup_setting=time_path,
    )
    if liquid_properties.conflicts:
        return (
            None,
            None,
            [f"{unit} liquid outlet: " + "; ".join(liquid_properties.conflicts)],
        )
    if not throughput or fill is None or minutes is None:
        return (
            None,
            None,
            [
                f"{unit}: positive target liquid flow, scoped holdup and working fill are required"
            ],
        )
    ratio = metrics.positive(
        "vessel L/D", metrics.setting_number(settings, "sizing", "vessel_L_over_D")
    )
    minimum_volume = throughput * minutes / (60 * fill)
    if not math.isfinite(minimum_volume) or minimum_volume <= 0:
        return (
            None,
            None,
            [f"{unit}: liquid inventory outside finite positive volume range"],
        )
    diameter, length = cylinder_from_volume(minimum_volume, ratio)
    volume = minimum_volume
    evidence.update(
        liquid_min_volume_m3=minimum_volume,
        liquid_min_diameter_m=diameter,
        vessel_L_over_D=ratio,
    )
    if unit == "V-103":
        gas = study.port(unit, "VapourProduct")
        selected, missing = _vapour_capacity_diameter(
            study, liquid_properties, gas, diameter, evidence
        )
        if missing:
            return None, None, [missing]
        if selected > diameter:
            diameter, length = selected, ratio * selected
            volume = math.pi * (diameter / 2) * (diameter / 2) * length
    if not all(math.isfinite(v) and v > 0 for v in (diameter, length, volume)):
        return None, None, [f"{unit}: cylinder geometry outside finite positive range"]
    evidence.update(
        diameter_m=diameter,
        height_m=length if unit == "V-103" else None,
        length_m=length,
        attained_holdup_min=60 * volume * fill / throughput,
    )
    return (
        volume,
        capex_costing.Observation(
            diameter, f"{unit} candidate geometry at {study.point}"
        ),
        [],
    )


def _study_reactor_diameter(settings, names, study, evidence):
    reference, path = capex_costing.sizing_value(
        settings, "cs4", "R-101", "reference_shell_diameter"
    )
    if study is None or not study.valid():
        return None
    evidence.update(
        reference_shell_diameter_m=reference,
        diameter_setting=path,
        scale_factor=study.scale_factor,
    )
    if reference is None or len(names) != 2 or len(set(names)) != 2:
        return None
    reference_reads = [study.reference_bed_diameters_m.get(name) for name in names]
    if any(
        capex_costing.sourced_value(read, ("m",)) != reference
        for read in reference_reads
    ):
        return None
    diameter = reference * math.sqrt(study.scale_factor)
    evidence.update(
        diameter_m=diameter,
        reference_bed_sources=dict(
            zip(names, (read.source for read in reference_reads), strict=True)
        ),
    )
    return capex_costing.Observation(
        diameter, f"{path} times sqrt(scale_factor) at {study.point}"
    )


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
    scope: str | None = None,
    physical: capex_costing.PhysicalInputs | None = None,
) -> tuple[list[SizedItem], dict[str, dict[str, Any]], dict[str, list[str]]]:
    """Every item of the table sized from one point's scaled reads.

    Returns the items, ``e2_breakdown.sizes`` keyed by unit, and the flags keyed
    by unit. A size that waits is None and flagged; nothing is raised for a
    converged point's values.
    """
    # The caller must bind the study and its equipment/duties explicitly. Names and
    # CostSpec equality alone cannot identify the plant.
    full_study = scope == "cs4_full_study"
    scoped = full_study or (scope == "cs4" and "capex_inputs" in settings)
    reads = physical or capex_costing.PhysicalInputs()
    items: list[SizedItem] = []
    sizes: dict[str, dict[str, Any]] = {}
    flags: dict[str, list[str]] = {}
    for unit, specs in sorted(table.items()):
        if isinstance(specs, str):
            continue
        study = reads.full_study
        hydraulic_diameter = None
        if (
            full_study
            and unit == "T-101"
            and unit in columns
            and study is not None
            and study.valid()
        ):
            from sketch2sim.optim.column_hydraulics import assess_column

            assessment = assess_column(
                study.column_hydraulics,
                study.point,
                scale_factor=study.scale_factor,
                tray_count=columns[unit][0],
                tray_spacing_m=metrics.setting_number(
                    settings, "sizing", "tray_spacing_m"
                ),
            )
            sizes.setdefault(unit, {})["hydraulics"] = assessment.as_dict()
            if assessment.diameter_m is not None:
                hydraulic_diameter = capex_costing.Observation(
                    assessment.diameter_m, assessment.source
                )
        for spec in specs:
            assigned = _bound_purchase(settings, unit, spec) if scoped else None
            if assigned is not None:
                spec = replace(
                    spec,
                    equipment_class=assigned["equipment_class"],
                    reason=assigned["basis"],
                    flags=tuple(flag for flag in spec.flags if flag != _UNCONFIRMED),
                )
            diameter = reads.diameters_m.get(unit) if scoped else None
            pressure = reads.pressures.get(spec.key) if scoped else None
            allowance_ratio = None
            evidence = sizes.setdefault(unit, {})
            if full_study and unit in ("V-101", "V-103", "R-101"):
                pressure = capex_costing.study_vessel_pressure(study, unit)
                diameter = None
                evidence["scale_factor"] = (
                    study.scale_factor if study and study.valid() else None
                )
                evidence["ports"] = (
                    {
                        key: port.evidence()
                        for (item, key), port in study.ports.items()
                        if item == unit and study.port(item, key) is not None
                    }
                    if study
                    else {}
                )
            if full_study and unit == "T-101":
                diameter = hydraulic_diameter
            d = capex_costing.observed(diameter)
            tray_count = None
            size_unit, name = SIZE_KINDS[spec.size]
            item_flags = list(spec.flags)
            if spec.reason == _UNCONFIRMED:
                item_flags.append(spec.reason)
            size: float | None = None
            if scoped and not _cs4_item(unit, spec):
                item_flags.append("no authenticated cs4 equipment and duty mapping")
            elif spec.size == "shaft_power":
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
                    scope="cs4" if scoped else None,
                    physical_ends=reads.exchanger_ends_C.get(spec.key)
                    if scoped
                    else None,
                )
                item_flags.extend(more)
            elif spec.size == "bed_volume":
                names = beds.get(unit, ())
                if full_study and unit == "R-101":
                    size, more = None, []
                    volumes = [(bed_volumes_m3 or {}).get(name) for name in names]
                    if (
                        len(names) == 2
                        and len(set(names)) == 2
                        and all(
                            type(value) in (int, float)
                            and math.isfinite(value)
                            and value > 0
                            for value in volumes
                        )
                        and math.isfinite(sum(volumes))
                    ):
                        size = sum(volumes)
                    else:
                        more.append(
                            "R-101 requires both distinct, finite positive target bed volumes"
                        )
                    diameter = _study_reactor_diameter(settings, names, study, evidence)
                    allowance_ratio, _ = capex_costing.sizing_value(
                        settings, "cs4", unit, "overall_to_bed_length_ratio"
                    )
                    if allowance_ratio is not None and allowance_ratio < 1:
                        raise MetricsError(
                            "R-101 overall-to-bed-length ratio is below one"
                        )
                else:
                    size, more = _bed_volume(names, bed_volumes_m3)
                item_flags.extend(more)
            elif spec.size == "vessel_volume":
                if full_study and unit in ("V-101", "V-103"):
                    size, diameter, more = _study_drum_size(
                        settings, unit, study, evidence
                    )
                    item_flags.extend(more)
                elif scoped:
                    size, more = _separator_size(settings, unit, reads)
                    item_flags.extend(more)
                else:
                    item_flags.append(FLAG_VESSEL_WAITS)
            elif spec.size in ("tower_volume", "tray_area"):
                if d is None or d <= 0:
                    item_flags.append(
                        "diameter: full-study T-101 needs qualified upper and lower tray hydraulics at this point"
                        if full_study and unit == "T-101"
                        else FLAG_DIAMETER_NOT_PINNED
                    )
                if unit in columns and (spec.size == "tower_volume" or scoped):
                    n_stages, has_cr = columns[unit]
                    column = metrics.column_size(
                        settings, n_stages=n_stages, has_condenser_or_reboiler=has_cr
                    )
                    tray_count = column.trays
                    sizes.setdefault(unit, {})["diameter_m"] = (
                        d if d and d > 0 else None
                    )
                    sizes[unit]["height_m"] = column.height_m
                    if d is not None and d > 0:
                        area = math.pi * d**2 / 4
                        size = (
                            area * column.height_m
                            if spec.size == "tower_volume"
                            else area
                        )
            if size is not None and size == 0:
                size = None
                item_flags.append("size: zero, no cost item")
            sizes.setdefault(unit, {})[_field(unit, spec.key, name)] = size
            if size is not None and (not scoped or assigned is not None):
                row = metrics.correlation_row(settings, spec.equipment_class)
                if scoped:
                    # On this path never even extrapolate a purchased cost outside its range.
                    if row["size_unit"] != size_unit:
                        raise MetricsError(
                            f"{spec.key!r}: incompatible purchased-size unit {size_unit!r}"
                        )
                    if size < row["s_min"]:
                        item_flags.append(metrics.FLAG_SIZE_BELOW_S_MIN)
                    elif size > row["s_max"]:
                        item_flags.append(metrics.FLAG_SIZE_ABOVE_S_MAX)
                else:
                    item_flags.extend(
                        metrics.purchased_cost(
                            settings, spec.equipment_class, size, size_unit
                        ).flags
                    )
            if scoped and assigned is None:
                item_flags.append(
                    f"capex_inputs.items.cs4.{spec.key}: missing or inapplicable assignment"
                )
            _record_flags(flags, unit, spec.key, item_flags)
            items.append(
                SizedItem(
                    unit,
                    spec,
                    size,
                    size_unit,
                    flags=tuple(item_flags),
                    scope=scope if scoped else None,
                    pressure=pressure,
                    diameter=diameter,
                    tray_count=tray_count,
                    allowance_ratio=allowance_ratio,
                )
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


def cost_table_gaps(
    settings: Mapping,
    table: Mapping[str, tuple[CostSpec, ...] | str],
    *,
    scope: str | None = None,
) -> tuple[str, ...]:
    """Static C0 gaps. Physical readings are assessed separately at the evaluation."""
    purchases = [
        (unit, spec)
        for unit, specs in table.items()
        if not isinstance(specs, str)
        for spec in specs
    ]
    if scope != "cs4_full_study" and (scope != "cs4" or "capex_inputs" not in settings):
        return class_gaps(settings, [spec.equipment_class for _, spec in purchases])
    gaps = []
    for unit, spec in purchases:
        row = _bound_purchase(settings, unit, spec)
        if row is None:
            gaps.append(f"capex_inputs.items.cs4.{spec.key}")
        else:
            metrics.correlation_row(settings, row["equipment_class"])
            fields = (
                ("B1", "B2", "F_M")
                if row["form"] == "equation_a4"
                else ("F_BM", "F_BM0")
            )
            gaps.extend(
                f"capex_inputs.items.cs4.{spec.key}.{k}"
                for k in fields
                if row.get(k) is None
            )
    return tuple(sorted(set(gaps)))


def _purchase_at_size(settings, item, row, factors, size, reasons, factor_gap):
    """Price the given purchased size only inside its own correlation domain."""
    reasons = list(reasons)
    if size is None:
        reasons.append(f"size of {item.spec.key}")
    elif row is not None:
        basis = metrics.correlation_row(settings, row["equipment_class"])
        if item.size_unit != basis["size_unit"]:
            raise MetricsError(
                f"{item.spec.key}: incompatible purchased-size unit {item.size_unit!r}"
            )
        if not basis["s_min"] <= size <= basis["s_max"]:
            reasons.append(
                f"size of {item.spec.key} outside [{basis['s_min']}, {basis['s_max']}] {item.size_unit}"
            )
    if factor_gap:
        reasons.append(f"{item.spec.key}: {factor_gap}")
    if reasons:
        return None, reasons
    cp = metrics.purchased_cost(
        settings, row["equipment_class"], size, item.size_unit
    ).cp0_USD
    price = {
        name: metrics.positive(f"{item.spec.key}: {name}", cp * mult) / 1e6
        for name, mult in zip(("bare_module", "base_bare_module"), factors, strict=True)
    }
    price["indexed_purchased_MUSD"] = cp / 1e6
    return price, []


def _reactor_price_details(
    settings, item, row, factors, common, factor_gap, nominal, nominal_reasons
):
    ratio = item.allowance_ratio
    size = item.size * ratio if ratio is not None and item.size is not None else None
    if size is not None and not math.isfinite(size):
        size = None
    alternate, reasons = _purchase_at_size(
        settings, item, row, factors, size, common, factor_gap
    )
    if ratio is None:
        reasons.append("capex_inputs.sizing.cs4.R-101.overall_to_bed_length_ratio")
    factor = metrics.positive(
        "contingency_fee_factor",
        metrics.setting_number(settings, "economics", "contingency_fee_factor"),
    )

    def basis(volume, price, missing):
        bare = price["bare_module"] if price else None
        return {
            "volume_m3": volume,
            "indexed_purchased_MUSD": price["indexed_purchased_MUSD"]
            if price
            else None,
            "bare_module_MUSD": bare,
            "base_bare_module_MUSD": price["base_bare_module"] if price else None,
            "total_module_contribution_MUSD": factor * bare
            if bare is not None
            else None,
            "incremental_contingency_and_fees_MUSD": (factor - 1) * bare
            if bare is not None
            else None,
            "missing": list(missing),
        }

    return {
        "nominal": basis(item.size, nominal, nominal_reasons),
        "overall_length_allowance": basis(size, alternate, reasons),
        "overall_to_bed_length_ratio": ratio,
        "contingency_fee_factor": factor,
        "costing_gap": "costing_gap:R-101:shell_allowance",
        "omission": "The nominal shell omits the heads, supports and interbed quench space.",
        "model_limitation": "The imposed 50 kPa drop per bed has no independent packed-bed hydraulic verification.",
    }


def _scoped_capex(
    settings: Mapping, items: Sequence[SizedItem], flags_by_unit, costing_factors
):
    missing: set[str] = set()
    by_unit: dict[str, dict[str, float]] = {}
    seen: set[str] = set()
    for item in items:
        key = item.spec.key
        if key in seen:
            raise MetricsError(f"duplicate scoped cost item {key!r}")
        seen.add(key)
        row = _bound_purchase(settings, item.unit, item.spec)
        reasons = list(item.missing)
        if row is None:
            reasons.append(f"missing scoped assignment for {key}")
        elif row["equipment_class"] != item.spec.equipment_class:
            reasons.append(f"{key}: purchase class changed since sizing")
            row = None
        pressure = capex_costing.pressure_factors(
            settings, row, item.pressure, item.diameter
        )
        if costing_factors is not None:
            costing_factors[key] = pressure
        factors = cause = None
        if row is not None:
            factors, cause = capex_costing.module_factors(
                row, pressure, item.tray_count
            )
        nominal, nominal_missing = _purchase_at_size(
            settings, item, row, factors, item.size, reasons, cause
        )
        if (
            item.scope == "cs4_full_study"
            and key == "R-101"
            and costing_factors is not None
        ):
            pressure["volume_bases"] = _reactor_price_details(
                settings, item, row, factors, reasons, cause, nominal, nominal_missing
            )
        if nominal_missing:
            missing.update(nominal_missing)
            if flags_by_unit is not None:
                _record_flags(flags_by_unit, item.unit, key, nominal_missing)
            continue
        part = by_unit.setdefault(
            item.unit, {"bare_module": 0.0, "base_bare_module": 0.0}
        )
        for name in part:
            part[name] += nominal[name]
    if missing or not items:
        return None, None, tuple(sorted(missing or {"no cost item"}))
    factor = metrics.positive(
        "contingency_fee_factor",
        metrics.setting_number(settings, "economics", "contingency_fee_factor"),
    )
    total = factor * math.fsum(unit["bare_module"] for unit in by_unit.values())
    return (
        metrics.positive("scoped total module cost", total),
        dict(sorted(by_unit.items())),
        (),
    )


def capex_or_missing(
    settings: Mapping[str, Any],
    items: Sequence[SizedItem],
    *,
    flags_by_unit: dict[str, list[str]] | None = None,
    costing_factors: dict[str, dict[str, Any]] | None = None,
) -> tuple[float | None, dict[str, dict[str, float]] | None, tuple[str, ...]]:
    """CapEx (MUSD) and its breakdown by unit, or None with the reasons.

    CapEx needs every item's size and every class's factors; anything short of
    that gives None and the missing rows, never a partial sum (G's point 8).
    When supplied, flags_by_unit receives the costing flags with their item keys.
    """
    if any(item.scope is not None for item in items):
        if items[0].scope not in ("cs4", "cs4_full_study") or any(
            item.scope != items[0].scope for item in items
        ):
            raise MetricsError(
                "inconsistent purchase scopes in one capital-cost calculation"
            )
        return _scoped_capex(settings, items, flags_by_unit, costing_factors)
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
        item_cost = costed.item(item.spec.key)
        if flags_by_unit is not None:
            _record_flags(flags_by_unit, item.unit, item.spec.key, item_cost.flags)
        entry = item_cost.as_json()
        unit = by_unit.setdefault(
            item.unit, {"bare_module": 0.0, "base_bare_module": 0.0}
        )
        unit["bare_module"] += entry["bare_module"]
        unit["base_bare_module"] += entry["base_bare_module"]
    return costed.capex_MUSD, dict(sorted(by_unit.items())), ()
