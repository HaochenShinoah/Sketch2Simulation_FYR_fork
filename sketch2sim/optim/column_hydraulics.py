"""Candidate-specific T-101 sieve-tray diameter at 80% of flood.

The capacity correlation is Lygeros and Magoulas (1986), as reproduced in
Souza et al., Eq. 5, doi:10.1021/acs.iecr.4c03115. Surface tension, foaming,
hole-area and downcomer corrections follow Seider et al., 4e, §13.6.
Hardware limits are from Perry's, 7e, §14, Fig. 14-25. The caller supplies the
authenticated tray order, section assignment and reference-feed observations.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass, field

from sketch2sim.optim.capex_costing import CostPoint

SOURCE = "Lygeros–Magoulas (1986), Seider 4e §13.6, Perry 7e Fig. 14-25"
METHOD = "T-101-sieve-Lygeros-Magoulas-Seider-v1"


@dataclass(frozen=True)
class Measurement:
    """Raw reference-feed reading with its native unit and observation source."""

    value: float | None
    unit: str
    source: str


@dataclass(frozen=True)
class PhaseLoad:
    point: CostPoint
    column: str
    stage_name: str
    phase: str
    mass_flow: Measurement | None
    density: Measurement | None
    surface_tension: Measurement | None = None


@dataclass(frozen=True)
class Foaming:
    service: str
    source: str
    factor: float | None = None


@dataclass(frozen=True)
class SieveGeometry:
    tray_type: str
    weir_height_mm: float | None
    hole_diameter_mm: float | None
    open_area_fraction: float | None
    area_basis: str
    source: str


@dataclass(frozen=True)
class TrayHydraulics:
    name: str
    liquid: PhaseLoad | None
    vapour: PhaseLoad | None
    foaming: Foaming | None


@dataclass(frozen=True)
class ColumnHydraulics:
    """The producer binds the ordered stage names and section map to this solve."""

    point: CostPoint
    column: str
    stage_order: tuple[str, ...]
    rectifying: tuple[str, ...]
    stripping: tuple[str, ...]
    selection_source: str
    geometry: SieveGeometry | None
    trays: tuple[TrayHydraulics, ...]


@dataclass
class ColumnHydraulicResult:
    diameter_m: float | None = None
    source: str = SOURCE
    gaps: list[str] = field(default_factory=list)
    evidence: dict = field(default_factory=dict)

    def as_dict(self) -> dict:
        return {
            "method": METHOD,
            "source": self.source,
            "diameter_m": self.diameter_m,
            "gaps": list(self.gaps),
            **self.evidence,
        }


def _number(value: object) -> float | None:
    if type(value) not in (float, int):
        return None
    try:
        value = float(value)
    except OverflowError:
        return None
    return value if math.isfinite(value) else None


def _sourced(source: object) -> bool:
    return isinstance(source, str) and bool(source.strip())


def _positive(value: object) -> bool:
    valid = _number(value)
    return valid is not None and valid > 0


def _reading(
    read: Measurement | None, units: dict[str, float], quantity: str, record: dict
) -> float:
    if not isinstance(read, Measurement):
        raise ValueError(f"missing {quantity}")
    record[quantity] = {
        "raw_value": _number(read.value),
        "unit": read.unit if isinstance(read.unit, str) else None,
        "source": read.source if isinstance(read.source, str) else None,
    }
    if not _sourced(read.source):
        raise ValueError(f"missing {quantity} observation source")
    if not isinstance(read.unit, str) or read.unit not in units:
        raise ValueError(f"unsupported {quantity} unit")
    if not _positive(read.value):
        raise ValueError(f"invalid {quantity}")
    return read.value * units[read.unit]


def _hole_factor(geometry: SieveGeometry | None, pitch_mm: float) -> float:
    if not isinstance(geometry, SieveGeometry) or not _sourced(geometry.source):
        raise ValueError("missing sourced sieve geometry")
    if geometry.tray_type != "sieve" or geometry.area_basis != "active":
        raise ValueError("requires sieve trays and hole area divided by active area")
    weir = _number(geometry.weir_height_mm)
    hole = _number(geometry.hole_diameter_mm)
    fraction = _number(geometry.open_area_fraction)
    if weir is None or not 0 <= weir < 0.15 * pitch_mm:
        raise ValueError("weir height must be nonnegative and below 15% of pitch")
    if hole is None or not 0 < hole <= 13:
        raise ValueError("hole diameter must be positive and at most 13 mm")
    if fraction is None or not 0.06 < fraction < 1:
        raise ValueError("hole fraction of active area must be above 0.06 and below 1")
    return 1.0 if fraction >= 0.10 else 0.5 + 5 * fraction


def _foam_factor(foam: Foaming | None) -> float:
    if not isinstance(foam, Foaming) or not _sourced(foam.source):
        raise ValueError("missing sourced foaming service or factor")
    factor = _number(foam.factor)
    if foam.service == "nonfoaming" and (foam.factor is None or factor == 1):
        return 1.0
    if foam.service == "foaming" and factor is not None and 0.50 <= factor <= 0.75:
        return factor
    raise ValueError(
        "requires documented nonfoaming or a sourced foaming factor of 0.50–0.75"
    )


def _matched_phase(
    phase: PhaseLoad | None, point: CostPoint, name: str, expected: str
) -> PhaseLoad:
    if not isinstance(phase, PhaseLoad) or (
        not isinstance(phase.point, CostPoint)
        or not phase.point.valid()
        or phase.point != point
        or phase.column != "T-101"
        or phase.stage_name != name
        or phase.phase != expected
    ):
        raise ValueError(
            f"missing or mismatched {expected} observation for this attempt and tray"
        )
    return phase


def _tray_diameter(
    tray: TrayHydraulics,
    point: CostPoint,
    scale: float,
    pitch_mm: float,
    hole_factor: float,
    record: dict,
) -> float:
    liquid = _matched_phase(tray.liquid, point, tray.name, "liquid")
    vapour = _matched_phase(tray.vapour, point, tray.name, "vapour")
    liquid_record = {"phase": liquid.phase, "stage_name": liquid.stage_name}
    vapour_record = {"phase": vapour.phase, "stage_name": vapour.stage_name}
    record.update(liquid=liquid_record, vapour=vapour_record)
    flow_units = {"kg/s": 1.0, "kg/h": 1 / 3600}
    densities = {"kg/m3": 1.0}
    l_flow = _reading(liquid.mass_flow, flow_units, "mass_flow", liquid_record) * scale
    v_flow = _reading(vapour.mass_flow, flow_units, "mass_flow", vapour_record) * scale
    rho_l = _reading(liquid.density, densities, "density", liquid_record)
    rho_v = _reading(vapour.density, densities, "density", vapour_record)
    sigma = _reading(
        liquid.surface_tension,
        {"N/m": 1.0, "mN/m": 0.001},
        "surface_tension",
        liquid_record,
    )
    if rho_l <= rho_v:
        raise ValueError("liquid density must exceed vapour density")
    foam_factor = _foam_factor(tray.foaming)
    if not _positive(l_flow) or not _positive(v_flow):
        raise ValueError("scaled mass flow outside numeric range")
    record.update(
        liquid_target_kg_s=l_flow,
        vapour_target_kg_s=v_flow,
        foaming_service=tray.foaming.service,
        foaming_source=tray.foaming.source,
        foaming_factor=foam_factor,
    )
    x = l_flow / v_flow * math.sqrt(rho_v / rho_l)
    if not 0.01 <= x <= 2.0:
        raise ValueError("flow parameter outside Fair chart interval [0.01, 2]")
    capacity = 0.0105 + 0.0008127 * pitch_mm**0.755 * math.exp(-1.463 * x**0.842)
    downcomer = 0.10 if x <= 0.10 else min(0.20, 0.10 + (x - 0.10) / 9)
    flood = (
        capacity
        * (sigma / 0.020) ** 0.2
        * foam_factor
        * hole_factor
        * math.sqrt((rho_l - rho_v) / rho_v)
    )
    q_v = v_flow / rho_v
    if not _positive(flood) or not _positive(q_v):
        raise ValueError("flooding velocity or vapour flow outside numeric range")
    diameter = math.sqrt((4 * q_v) / (math.pi * (1 - downcomer) * 0.80 * flood))
    if not _positive(diameter):
        raise ValueError("diameter outside numeric range")
    record.update(
        flow_parameter=x,
        capacity_m_s=capacity,
        flooding_velocity_m_s=flood,
        vapour_target_m3_s=q_v,
        downcomer_fraction=downcomer,
        diameter_m=diameter,
    )
    return diameter


def _section_order(evidence: ColumnHydraulics, count: int) -> bool:
    order = evidence.stage_order
    if not isinstance(order, tuple) or len(order) != count + 2:
        return False
    names = tuple(f"{i}__Main Tower" for i in range(1, count + 1))
    if order != ("Condenser", *names, "Reboiler"):
        return False
    top, bottom = evidence.rectifying, evidence.stripping
    if (
        not isinstance(top, tuple)
        or not isinstance(bottom, tuple)
        or not top
        or not bottom
    ):
        return False
    # At a shared section boundary the same physical tray may occur in both
    # lists. Every physical tray must be represented in its verified order.
    ordered = top + (bottom[1:] if top[-1] == bottom[0] else bottom)
    return ordered == names and top != bottom


def assess_column(
    hydraulics: ColumnHydraulics | None,
    point: CostPoint,
    *,
    scale_factor: float,
    tray_count: int,
    tray_spacing_m: float,
) -> ColumnHydraulicResult:
    """Recompute a common diameter for the shell and trays from this attempt."""
    sections = {
        name: {"diameter_m": None, "trays": {}} for name in ("rectifying", "stripping")
    }
    result = ColumnHydraulicResult(
        evidence={
            "point": asdict(point)
            if isinstance(point, CostPoint) and point.valid()
            else None,
            "scale_factor": _number(scale_factor),
            "tray_spacing_m": _number(tray_spacing_m),
            "fraction_of_flood": 0.80,
            "tray_count": tray_count if type(tray_count) is int else None,
            "sections": sections,
        }
    )
    if not isinstance(point, CostPoint) or not point.valid():
        result.gaps.append("invalid evaluated-point identity")
    if not isinstance(hydraulics, ColumnHydraulics):
        result.gaps.append("missing T-101 hydraulic observations for both sections")
        return result
    if (
        not isinstance(hydraulics.point, CostPoint)
        or not hydraulics.point.valid()
        or hydraulics.point != point
        or hydraulics.column != "T-101"
    ):
        result.gaps.append("column selection differs from the evaluated T-101 attempt")
    if not _positive(scale_factor):
        result.gaps.append("invalid evaluated-point scale")
    if not _positive(tray_spacing_m) or not 152.4 <= tray_spacing_m * 1000 <= 914.4:
        result.gaps.append("tray spacing outside Fair chart interval [152.4, 914.4] mm")
    if (
        type(tray_count) is not int
        or tray_count <= 0
        or not _sourced(hydraulics.selection_source)
        or not _section_order(hydraulics, tray_count)
    ):
        result.gaps.append(
            "missing or inconsistent T-101 stage order or section assignment"
        )
    if result.gaps:
        return result

    pitch_mm = tray_spacing_m * 1000
    result.evidence.update(
        selection_source=hydraulics.selection_source,
        stage_order=list(hydraulics.stage_order),
    )
    sections["rectifying"]["selected_trays"] = list(hydraulics.rectifying)
    sections["stripping"]["selected_trays"] = list(hydraulics.stripping)
    try:
        hole_factor = _hole_factor(hydraulics.geometry, pitch_mm)
    except ValueError as exc:
        result.gaps.append(str(exc))
        return result
    result.evidence.update(
        sieve_geometry=asdict(hydraulics.geometry), hole_area_factor=hole_factor
    )
    if not isinstance(hydraulics.trays, tuple):
        result.gaps.append("missing T-101 tray observations")
        return result
    by_name = {}
    for tray in hydraulics.trays:
        if (
            not isinstance(tray, TrayHydraulics)
            or tray.name not in hydraulics.stage_order[1:-1]
            or tray.name in by_name
        ):
            result.gaps.append("duplicate or unknown hydraulic tray")
            return result
        by_name[tray.name] = tray
    for section, names in (
        ("rectifying", hydraulics.rectifying),
        ("stripping", hydraulics.stripping),
    ):
        report = sections[section]
        diameters = {}
        for name in names:
            tray = by_name.get(name)
            record = report["trays"][name] = {}
            try:
                if tray is None:
                    raise ValueError("missing tray observations")
                diameters[name] = _tray_diameter(
                    tray, point, scale_factor, pitch_mm, hole_factor, record
                )
            except (ValueError, ArithmeticError) as exc:
                record["gap"] = str(exc)
                result.gaps.append(f"{section} {name}: {exc}")
        if len(diameters) == len(names):
            maximum = max(diameters.values())
            report["diameter_m"] = maximum
            report["governing_trays"] = [
                name for name in names if diameters[name] == maximum
            ]
    if not result.gaps:
        result.diameter_m = max(report["diameter_m"] for report in sections.values())
        result.evidence["governing_sections"] = [
            name
            for name, report in sections.items()
            if report["diameter_m"] == result.diameter_m
        ]
    return result
