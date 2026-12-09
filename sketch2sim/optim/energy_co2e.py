"""E2's energy and CO2e per tonne (plan section 7.3, rows "energy" and "CO2e per tonne").

Session K, 2026-11-28, under ``orch_decisions_k_e2_part2.md`` (auto mode, for
Haochen's confirmation; each default stands in one named constant below). Every
physical number comes from E1's scaled raw results (duties and powers in kW, the
product's mass flow); every other number from ``settings_resolved.json``.

- Each load is classified by its utility row's family
  (:data:`metrics.UTILITY_FAMILIES`), never by its sign (point 5). A negative
  read is counted as its magnitude and flagged (:data:`metrics.FLAG_DUTY_SIGN`).
- The fuel energy of a fired or a steam duty is the duty / its efficiency, on
  the efficiency's declared basis, put on the factor's basis by the fuel's
  ``ncv_over_gcv`` (plan 7.3, row CO2e: "every per-GJ fuel quantity declares
  its basis"; plan 10.2). Steam is raised on site (plan 7.3).
- ``energy_GJ_t`` is the primary energy per tonne of product, on the NCV basis
  (point 11): fired fuel energy + steam fuel energy, each on NCV, +
  electricity x ``sizing.primary_energy_factor_electricity``. Final thermal
  (fired + steam duties) and final electrical (power drawn) are reported beside
  it. Purchased electricity is shaft power divided by the drive efficiency.
  A cooling-water duty enters no energy number and carries no CO2.
- CO2e (point 12): scope 1 fired and steam at the fuel's combustion factor,
  scope 2 at the region's grid factor; ``co2e_kg_t`` divides the sum by the
  product mass flow read back, in t/h; ``co2e_annual_t_y`` = ``co2e_kg_t`` x
  the target in t/y / 1000. Process CO2 stays outside ``co2e_kg_t``.
- A refrigeration load is refused: its COP needs a hot-side temperature that
  no row gives (point 9). cs4 has none.

A row the settings lack leaves the metrics that need it ``None`` and names the
row in ``missing``; nothing is guessed.
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from sketch2sim.optim import metrics
from sketch2sim.optim.metrics import Load, MetricsError

__all__ = [
    "ENERGY_BASIS",
    "ENERGY_METRIC",
    "FLAG_PRODUCT_FLOW_DIFFERS",
    "PRODUCT_FLOW_REL_TOL",
    "EnergyCO2e",
    "EnergyRows",
    "Load",
    "compute",
    "fuel_energy_MW",
    "fuel_material",
    "read_rows",
]

# ---------------------------------------------------------------------------
# Defaults decided in auto mode (orch_decisions_k_e2_part2.md), one place each
# ---------------------------------------------------------------------------

# Point 11: which of plan 7.3's three energy numbers is metrics.energy_GJ_t,
# and the heating-value basis its fuel terms are summed on.
ENERGY_METRIC = "primary"
ENERGY_BASIS = "NCV"

# Point 12: the product mass flow read back is the denominator; a flag when it
# differs from the production target by more than this relative amount (exact
# scaling makes the two equal up to floating point).
PRODUCT_FLOW_REL_TOL = 1e-6
FLAG_PRODUCT_FLOW_DIFFERS = "product_flow_differs_from_target"

_KG_PER_T = 1000.0
_MW_PER_KW = 1e-3
_GJ_H_PER_MW = 3.6


@dataclass(frozen=True)
class EnergyRows:
    """The settings rows energy and CO2e need, read and checked once."""

    efficiencies: Mapping[str, tuple[float, str]]
    fuel: str | None
    factor_kg_GJ: float | None
    factor_basis: str | None
    ncv_over_gcv: float | None
    grid_kg_kWh: float | None
    primary_energy_factor: float | None
    target_t_y: float | None
    operating_hours: float | None
    missing: tuple[str, ...]


def fuel_material(settings: Mapping[str, Any]) -> str | None:
    """The region's fuel: the one ``prices`` row of role ``fuel`` (schemas 10, sheet
    ``prices``: "a region has at most one fuel row"); None when there is none."""
    prices = settings.get("prices")
    if not isinstance(prices, Mapping):
        raise MetricsError("settings have no section 'prices'")
    fuels = sorted(
        name
        for name, row in prices.items()
        if isinstance(row, Mapping) and row.get("role") == "fuel"
    )
    if len(fuels) > 1:
        raise MetricsError(f"the prices hold {len(fuels)} fuel rows: {fuels}")
    return fuels[0] if fuels else None


def _efficiency(
    settings: Mapping[str, Any], utility: str, missing: list[str]
) -> tuple[float, str] | None:
    row = metrics.wide_row(settings, "utilities", utility)
    path = f"utilities.{utility}"
    if row is None:
        missing.append(path)
        return None
    value = metrics.row_value(row, "efficiency", path=path)
    basis = row.get("heating_value")
    if value is None:
        missing.append(f"{path}.efficiency")
        return None
    if not 0.0 < value <= 1.0:
        raise MetricsError(f"{path}.efficiency must be in (0, 1], got {value!r}")
    if basis not in metrics.HEATING_VALUE_BASES:
        missing.append(f"{path}.heating_value")
        return None
    return value, basis


def read_rows(settings: Mapping[str, Any], utilities: Iterable[str]) -> EnergyRows:
    """Read and check every row energy and CO2e need for these utility rows.

    A row that is absent or blank is named in ``missing``; a present value that
    is not a finite number, or a unit other than the catalogue's, is refused
    (a broken settings file, not a gap).
    """
    missing: list[str] = []
    used = sorted(set(utilities))
    for name in used:
        if metrics.utility_family(name) == "refrigeration":
            raise MetricsError(
                "a Refrigeration load cannot be counted: its COP (the Carnot "
                "fraction x Carnot) needs a hot-side temperature that no workbook "
                "row gives; the cold side is the row's supply_T_C"
            )
    efficiencies: dict[str, tuple[float, str]] = {}
    for name in used:
        if metrics.utility_family(name) in metrics.HEATING_FAMILIES:
            found = _efficiency(settings, name, missing)
            if found is not None:
                efficiencies[name] = found
    fuel = fuel_material(settings)
    factor = basis = ratio = None
    if fuel is None:
        missing.append("prices.<fuel> (a row of role fuel)")
    else:
        path = f"emissions.{fuel}_combustion"
        row = metrics.wide_row(settings, "emissions", f"{fuel}_combustion")
        if row is None:
            missing.append(path)
        else:
            if row.get("unit") != "kg CO2e/GJ":
                raise MetricsError(
                    f"{path}.unit must be 'kg CO2e/GJ', got {row.get('unit')!r}"
                )
            factor = metrics.row_value(row, "value", path=path)
            ratio = metrics.row_value(row, "ncv_over_gcv", path=path)
            basis = row.get("basis")
            if factor is None:
                missing.append(f"{path}.value")
            if ratio is None:
                missing.append(f"{path}.ncv_over_gcv")
            if basis not in metrics.HEATING_VALUE_BASES:
                missing.append(f"{path}.basis")
                basis = None
    grid = None
    grid_row = metrics.wide_row(settings, "emissions", "grid_electricity")
    if grid_row is None:
        missing.append("emissions.grid_electricity")
    else:
        if grid_row.get("unit") != "kg CO2e/kWh":
            raise MetricsError(
                "emissions.grid_electricity.unit must be 'kg CO2e/kWh', got "
                f"{grid_row.get('unit')!r}"
            )
        grid = metrics.row_value(grid_row, "value", path="emissions.grid_electricity")
        if grid is None:
            missing.append("emissions.grid_electricity.value")
    pef = _optional_scalar(
        settings, ("sizing", "primary_energy_factor_electricity"), missing
    )
    target = None
    try:
        target = metrics.production_t_y(settings)
    except MetricsError:
        missing.append("run.production_target")
    hours = _optional_scalar(settings, ("run", "operating_hours"), missing)
    return EnergyRows(
        efficiencies=efficiencies,
        fuel=fuel,
        factor_kg_GJ=factor,
        factor_basis=basis,
        ncv_over_gcv=ratio,
        grid_kg_kWh=grid,
        primary_energy_factor=pef,
        target_t_y=target,
        operating_hours=hours,
        missing=tuple(sorted(set(missing))),
    )


def _optional_scalar(
    settings: Mapping[str, Any], path: tuple[str, ...], missing: list[str]
) -> float | None:
    node: Any = settings
    for part in path:
        node = node.get(part) if isinstance(node, Mapping) else None
    if not isinstance(node, Mapping) or node.get("value") is None:
        missing.append(".".join(path))
        return None
    return metrics.setting_number(settings, *path)


# ---------------------------------------------------------------------------
# Kernels over plain floats
# ---------------------------------------------------------------------------


def fuel_energy_MW(
    duty_kW: float,
    efficiency: float,
    efficiency_basis: str,
    to_basis: str,
    ncv_over_gcv: float | None,
) -> float:
    """Fuel energy of a duty: |Q| / efficiency on its basis, moved to ``to_basis`` (MW)."""
    eff = metrics.positive("efficiency", efficiency)
    if eff > 1.0:
        raise MetricsError(f"efficiency must be in (0, 1], got {efficiency!r}")
    energy = abs(metrics.finite("duty_kW", duty_kW)) / eff * _MW_PER_KW
    return metrics.convert_heating_value(
        energy, efficiency_basis, to_basis, ncv_over_gcv
    )


# ---------------------------------------------------------------------------
# One evaluation
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class EnergyCO2e:
    """Energy and CO2e of one evaluated point; a value is None where a row or read is missing."""

    energy_GJ_t: float | None
    final_thermal_MW: float | None
    final_electrical_MW: float | None
    primary_MW: float | None
    co2e_kg_t: float | None
    co2e_annual_t_y: float | None
    scope1_fired_kg_h: float | None
    scope1_steam_kg_h: float | None
    scope2_kg_h: float | None
    duty_by_utility_kW: Mapping[str, float | None]
    flags: Mapping[str, tuple[str, ...]] = field(default_factory=dict)
    missing: tuple[str, ...] = ()

    def energy_breakdown(self) -> dict[str, Any]:
        """The code-side ``e2_breakdown.energy_MW`` entry (point 11)."""
        return {
            "final_thermal": self.final_thermal_MW,
            "final_electrical": self.final_electrical_MW,
            "primary": self.primary_MW,
            "basis": ENERGY_BASIS,
            "energy_GJ_t_is": ENERGY_METRIC,
        }

    def co2e_breakdown(self) -> dict[str, Any]:
        """The code-side ``e2_breakdown.co2e_kg_h`` entry, scope by scope (point 12)."""
        return {
            "scope1_fired": self.scope1_fired_kg_h,
            "scope1_steam": self.scope1_steam_kg_h,
            "scope2": self.scope2_kg_h,
        }


def _sum(values: Sequence[float | None]) -> float | None:
    if any(v is None for v in values):
        return None
    return math.fsum(v for v in values if v is not None)


def _fuel_on_basis(
    duty_kW: float | None,
    efficiency: tuple[float, str] | None,
    basis: str | None,
    ratio: float | None,
) -> float | None:
    if duty_kW is None or efficiency is None or basis is None:
        return None
    value, from_basis = efficiency
    if from_basis != basis and ratio is None:
        return None
    return fuel_energy_MW(duty_kW, value, from_basis, basis, ratio)


def compute(
    rows: EnergyRows, loads: Sequence[Load], *, product_kg_h: float | None
) -> EnergyCO2e:
    """Energy and CO2e of one point from its loads (kW, scaled) and product flow (kg/h)."""
    flags: dict[str, list[str]] = {}
    missing = list(rows.missing)
    by_utility: dict[str, list[float | None]] = {}
    thermal: list[float | None] = []
    electrical: list[float | None] = []
    primary: list[float | None] = []
    fired: list[float | None] = []
    steam: list[float | None] = []
    scope2: list[float | None] = []
    for load in loads:
        family = metrics.utility_family(load.utility)
        if family == "refrigeration":
            raise MetricsError(
                f"{load.key}: a Refrigeration load cannot be counted (no hot-side "
                "temperature for its COP)"
            )
        if load.kW is None:
            magnitude = None
            missing.append(f"raw:{load.key}")
        else:
            value = metrics.finite(f"{load.key} kW", load.kW)
            if value < 0:
                flags.setdefault(load.key, []).append(metrics.FLAG_DUTY_SIGN)
            magnitude = abs(value)
        by_utility.setdefault(load.utility, []).append(magnitude)
        if family in metrics.HEATING_FAMILIES:
            thermal.append(None if magnitude is None else magnitude * _MW_PER_KW)
            eff = rows.efficiencies.get(load.utility)
            energy_ncv = _fuel_on_basis(magnitude, eff, ENERGY_BASIS, rows.ncv_over_gcv)
            energy_factor = _fuel_on_basis(
                magnitude, eff, rows.factor_basis, rows.ncv_over_gcv
            )
            primary.append(energy_ncv)
            co2 = (
                None
                if energy_factor is None or rows.factor_kg_GJ is None
                else energy_factor * _GJ_H_PER_MW * rows.factor_kg_GJ
            )
            (fired if family == "fired_heat" else steam).append(co2)
        elif family in metrics.POWER_FAMILIES:
            drawn = load.electrical_draw_kW(missing)
            electrical.append(None if drawn is None else drawn * _MW_PER_KW)
            pef = rows.primary_energy_factor
            primary.append(
                None if drawn is None or pef is None else drawn * _MW_PER_KW * pef
            )
            scope2.append(
                None
                if drawn is None or rows.grid_kg_kWh is None
                else drawn * rows.grid_kg_kWh
            )
        # cooling water: no energy number, no CO2 (plan 7.3, row CO2e's inputs)
    final_thermal = _sum(thermal)
    final_electrical = _sum(electrical)
    primary_MW = _sum(primary)
    s1_fired, s1_steam, s2 = _sum(fired), _sum(steam), _sum(scope2)
    total_kg_h = _sum([s1_fired, s1_steam, s2])
    product_t_h = None
    if product_kg_h is None:
        missing.append("raw:product mass flow")
    else:
        product_t_h = metrics.positive("product_kg_h", product_kg_h) / _KG_PER_T
        if rows.target_t_y is not None and rows.operating_hours is not None:
            target_t_h = rows.target_t_y / rows.operating_hours
            if not math.isclose(
                product_t_h, target_t_h, rel_tol=PRODUCT_FLOW_REL_TOL, abs_tol=0.0
            ):
                flags.setdefault("co2e_kg_t", []).append(
                    f"{FLAG_PRODUCT_FLOW_DIFFERS}: {product_t_h!r} t/h read, "
                    f"{target_t_h!r} t/h targeted"
                )
    energy_GJ_t = (
        None
        if primary_MW is None or product_t_h is None
        else primary_MW * _GJ_H_PER_MW / product_t_h
    )
    co2e_kg_t = (
        None if total_kg_h is None or product_t_h is None else total_kg_h / product_t_h
    )
    annual = (
        None
        if co2e_kg_t is None or rows.target_t_y is None
        else co2e_kg_t * rows.target_t_y / _KG_PER_T
    )
    return EnergyCO2e(
        energy_GJ_t=energy_GJ_t,
        final_thermal_MW=final_thermal,
        final_electrical_MW=final_electrical,
        primary_MW=primary_MW,
        co2e_kg_t=co2e_kg_t,
        co2e_annual_t_y=annual,
        scope1_fired_kg_h=s1_fired,
        scope1_steam_kg_h=s1_steam,
        scope2_kg_h=s2,
        duty_by_utility_kW={k: _sum(v) for k, v in sorted(by_utility.items())},
        flags={k: tuple(sorted(set(v))) for k, v in sorted(flags.items())},
        missing=tuple(sorted(set(missing))),
    )
