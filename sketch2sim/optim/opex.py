"""E2's OpEx: utilities + raw materials - by-product credits (plan section 7.3, row OpEx).

Session K, 2026-11-28, under ``orch_decisions_k_e2_part2.md`` (auto mode, for
Haochen's confirmation; each default stands in one named constant below). OpEx
is the "variable operating cost per year at the workbook's operating hours:
utilities + raw materials - by-product credits (decided)", in MUSD/y; it may be
negative.

- Steam, cooling water and refrigeration are priced by Ulrich-Vasudevan: price
  = a x CEPCI + b x fuel price, a = a0 + a1 X^ax T^at, b = b0 + b1 Y^by T^bt
  (schemas 10, sheet ``utilities``), with CEPCI = ``economics.cepci_target``, Y
  the row's ``pressure_barg`` and T its ``supply_T_C`` in K. X is the plant's
  capacity of the utility: one steam capacity across the three steam levels,
  each level priced at its own Y; cooling water and refrigeration on their own
  row's plant-wide load (point 8). An X outside [x_min, x_max] is computed and
  flagged, never clamped or raised. The fuel price enters b as stored (HHV),
  flagged (point 8 (3)).
- Steam and cooling water need the duty in kg and m3 (point 7). The kernels
  take the conversion properties from the resolved utility columns
  :data:`STEAM_LATENT_HEAT`, :data:`CW_HEAT_CAPACITY` and :data:`CW_DENSITY`;
  where a column is absent, OpEx is None with the column named in ``missing``.
- Fired heat is the duty / the furnace efficiency, put on the fuel price's
  basis by ``ncv_over_gcv``, at the region's fuel price (point 9). Electricity
  is the shaft power divided by the resolved drive efficiency, times the
  market price.
- Raw materials: each feed stream's whole mass (its component flows times the
  given molecular weights) at ``prices.<material>`` in USD/t (point 10). The
  credit: each credited stream's heating value at the fuel price; until the
  credited streams and the heating values exist (H2), OpEx is None with the
  credit named, never a partial OpEx.
- ``prices_used``: the sorted, de-duplicated settings paths of every dated
  price that entered a non-zero term (point 17).

A negative duty is counted as its magnitude and flagged (point 5).
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from typing import Any

from sketch2sim.optim import metrics
from sketch2sim.optim.metrics import KW_TO_GJ_PER_H, Load, MetricsError

__all__ = [
    "CW_DENSITY",
    "CW_HEAT_CAPACITY",
    "FEED_PRICE_BASIS",
    "FLAG_UV_FUEL_BASIS",
    "FLAG_X_ABOVE",
    "FLAG_X_BELOW",
    "HEATING_VALUE_SECTION",
    "KELVIN_OFFSET",
    "MISSING_CREDITED_STREAMS",
    "STEAM_LATENT_HEAT",
    "UV_FUEL_PRICE_AS_STORED",
    "UV_PRICE_UNITS",
    "Credited",
    "Feed",
    "Opex",
    "OpexRows",
    "UvRow",
    "compute",
    "cooling_water_m3_h",
    "credit_GJ_h",
    "electricity_kWh_h",
    "fired_fuel_GJ_h",
    "read_rows",
    "steam_kg_h",
    "stream_mass_kg_h",
    "uv_coefficient",
    "uv_price",
]

# ---------------------------------------------------------------------------
# Defaults decided in auto mode (orch_decisions_k_e2_part2.md), one place each
# ---------------------------------------------------------------------------

# Point 7 and H1: resolved utility properties that turn a duty into its priced quantity.
STEAM_LATENT_HEAT = "latent_heat_kJ_kg"
CW_HEAT_CAPACITY = "heat_capacity_kJ_kgK"
CW_DENSITY = "density_kg_m3"

# Point 8: T of the refrigeration formula in K from the row's supply_T_C.
KELVIN_OFFSET = 273.15

# Point 8 (3): the fuel price enters the b term as stored in the workbook (HHV
# for the shipped row); the article's own basis is a reading not yet made.
UV_FUEL_PRICE_AS_STORED = True
_UV_FUEL_BASIS_TEXT = (
    "uv_fuel_price: the fuel price enters b as stored ({basis}), the article's "
    "basis not read"
)
FLAG_UV_FUEL_BASIS = _UV_FUEL_BASIS_TEXT.format(basis="HHV")

# Point 8 (2): an X outside the row's validity range is computed and flagged.
FLAG_X_BELOW = "uv_capacity_below_x_min"
FLAG_X_ABOVE = "uv_capacity_above_x_max"

# Point 10: cs4's hydrogen price applies to the whole S3 feed, including methane.
FEED_PRICE_BASIS = "whole_stream_mass"

# Point 10 and H2: the resolved section of heating values per component (kJ/mol
# = MJ/kmol, with its basis), and the name of the credited-stream gap.
HEATING_VALUE_SECTION = "heating_values"
MISSING_CREDITED_STREAMS = "plan: the credited streams (H2)"

# The unit each Ulrich-Vasudevan family's price is in (catalogue.UTILITY_RULES).
UV_PRICE_UNITS: dict[str, str] = {
    "steam": "USD/kg",
    "cooling_water": "USD/m3",
    "refrigeration": "USD/kJ",
}

_UV_CONSTANTS = ("a0", "a1", "ax", "at", "b0", "b1", "by", "bt")
_USD_PER_MUSD = 1e6
_KG_PER_T = 1000.0
_S_PER_H = 3600.0
_KJ_PER_GJ = 1e6
_MJ_PER_GJ = 1e3


# ---------------------------------------------------------------------------
# Kernels over plain floats
# ---------------------------------------------------------------------------


def _power(name: str, base: float | None, exponent: float) -> float:
    """base ** exponent; an exponent of 0 gives 1 without reading the base."""
    if exponent == 0:
        return 1.0
    if base is None:
        raise MetricsError(f"{name} is blank, but its exponent is {exponent!r}")
    value = metrics.positive(name, base)
    try:
        result = value**exponent
    except OverflowError as exc:
        raise MetricsError(f"{name} ** {exponent!r} overflows") from exc
    return metrics.finite(f"{name} ** {exponent!r}", result)


def uv_coefficient(
    c0: float,
    c1: float,
    first: float | None,
    first_exponent: float,
    t_k: float | None,
    t_exponent: float,
    *,
    first_name: str = "X",
) -> float:
    """c0 + c1 first^e1 T^et: Ulrich-Vasudevan's a (first = X) or b (first = Y)."""
    c0 = metrics.finite("c0", c0)
    c1 = metrics.finite("c1", c1)
    first_exponent = metrics.finite(f"exponent of {first_name}", first_exponent)
    t_exponent = metrics.finite("exponent of T (K)", t_exponent)
    if c1 == 0:
        return c0
    first_power = _power(first_name, first, first_exponent)
    t_power = _power("T (K)", t_k, t_exponent)
    return metrics.finite("the coefficient", c0 + c1 * first_power * t_power)


def uv_price(
    constants: Mapping[str, float],
    *,
    x: float | None,
    y: float | None,
    t_k: float | None,
    cepci: float,
    fuel_price: float,
) -> float:
    """price = a CEPCI + b fuel price, in the row's unit (schemas 10, sheet utilities)."""
    a = uv_coefficient(
        constants["a0"], constants["a1"], x, constants["ax"], t_k, constants["at"]
    )
    b = uv_coefficient(
        constants["b0"],
        constants["b1"],
        y,
        constants["by"],
        t_k,
        constants["bt"],
        first_name="Y",
    )
    price = a * metrics.positive("CEPCI", cepci) + b * metrics.finite(
        "fuel price", fuel_price
    )
    return metrics.finite("the Ulrich-Vasudevan price", price)


def steam_kg_h(duty_kW: float, latent_heat_kJ_kg: float) -> float:
    """Steam condensed for a duty: |Q| x 3600 / latent heat (Turton, Example 8.9(a))."""
    return (
        abs(metrics.finite("duty_kW", duty_kW))
        * _S_PER_H
        / metrics.positive("latent heat (kJ/kg)", latent_heat_kJ_kg)
    )


def cooling_water_m3_h(
    duty_kW: float, heat_capacity_kJ_kgK: float, rise_K: float, density_kg_m3: float
) -> float:
    """Cooling water for a duty: |Q| x 3600 / (cp x rise) / density (Example 8.9(b))."""
    kg_h = (
        abs(metrics.finite("duty_kW", duty_kW))
        * _S_PER_H
        / (
            metrics.positive("heat capacity (kJ/kg K)", heat_capacity_kJ_kgK)
            * metrics.positive("temperature rise (K)", rise_K)
        )
    )
    return kg_h / metrics.positive("density (kg/m3)", density_kg_m3)


def fired_fuel_GJ_h(
    duty_kW: float,
    efficiency: float,
    efficiency_basis: str,
    price_basis: str,
    ncv_over_gcv: float | None,
) -> float:
    """Fuel for a fired duty, on the fuel price's basis: |Q| / efficiency, converted."""
    eff = metrics.positive("furnace efficiency", efficiency)
    if eff > 1.0:
        raise MetricsError(f"furnace efficiency must be in (0, 1], got {efficiency!r}")
    energy = abs(metrics.finite("duty_kW", duty_kW)) * KW_TO_GJ_PER_H / eff
    return metrics.convert_heating_value(
        energy, efficiency_basis, price_basis, ncv_over_gcv
    )


def electricity_kWh_h(power_kW: float, drive_efficiency: float) -> float:
    """Electricity drawn per hour: |P| / the drive efficiency (point 9)."""
    return metrics.purchased_electricity_kW(power_kW, drive_efficiency)


def _negative_component_flows(
    flows: Mapping[str, float], stream: str | None = None
) -> list[str]:
    issues = []
    for component, flow in sorted(flows.items()):
        key = f"{stream}/{component}" if stream is not None else component
        label = f"component flow {key}"
        value = metrics.finite(label, flow)
        if value < 0:
            issues.append(f"{label} is negative ({value!r} kgmole/h)")
    return issues


def stream_mass_kg_h(
    component_flows_kgmole_h: Mapping[str, float],
    molecular_weights: Mapping[str, float],
) -> float:
    """A stream's whole mass: sum of component flow x molecular weight (point 10)."""
    issues = _negative_component_flows(component_flows_kgmole_h)
    if issues:
        raise MetricsError(", ".join(issues))
    total = []
    for component, flow in sorted(component_flows_kgmole_h.items()):
        weight = molecular_weights.get(component)
        if weight is None:
            raise MetricsError(f"no molecular weight for {component!r}")
        total.append(
            float(flow) * metrics.positive(f"{component} molecular weight", weight)
        )
    return metrics.finite("the stream mass", math.fsum(total))


def credit_GJ_h(
    component_flows_kgmole_h: Mapping[str, float],
    heating_values_MJ_kmol: Mapping[str, float],
) -> float:
    """A credited stream's energy: sum of component flow x heating value (GJ/h)."""
    issues = _negative_component_flows(component_flows_kgmole_h)
    if issues:
        raise MetricsError(", ".join(issues))
    total = []
    for component, flow in sorted(component_flows_kgmole_h.items()):
        value = heating_values_MJ_kmol.get(component)
        if value is None:
            raise MetricsError(f"no heating value for {component!r}")
        total.append(float(flow) * metrics.finite(f"{component} heating value", value))
    return metrics.finite("the credited energy", math.fsum(total)) / _MJ_PER_GJ


# ---------------------------------------------------------------------------
# Reading the settings once
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class UvRow:
    """One Ulrich-Vasudevan row as OpEx uses it; a None conversion is a missing column."""

    name: str
    family: str
    constants: Mapping[str, float]
    x_min: float | None
    x_max: float | None
    y: float | None
    t_k: float | None
    latent_heat_kJ_kg: float | None = None
    heat_capacity_kJ_kgK: float | None = None
    rise_K: float | None = None
    density_kg_m3: float | None = None

    @property
    def missing_price_axes(self) -> tuple[str, ...]:
        """Blank settings used by a nonzero term of the UV price correlation."""
        c = self.constants
        path = f"utilities.{self.name}"
        missing = []
        if self.y is None and c.get("b1") and c.get("by"):
            missing.append(f"{path}.pressure_barg")
        if self.t_k is None and (
            (c.get("a1") and c.get("at")) or (c.get("b1") and c.get("bt"))
        ):
            missing.append(f"{path}.supply_T_C")
        return tuple(missing)


@dataclass(frozen=True)
class OpexRows:
    """Every settings value OpEx needs, read and checked once at the engine's build."""

    hours: float | None
    cepci: float | None
    fuel: str | None
    fuel_price: float | None
    fuel_price_basis: str | None
    ncv_over_gcv: float | None
    furnace: tuple[float, str] | None
    electricity_price: float | None
    uv: Mapping[str, UvRow]
    material_prices: Mapping[str, float]
    heating_values: Mapping[str, float] | None
    heating_value_basis: str | None
    missing: tuple[str, ...]


def _scalar_or_missing(
    settings: Mapping[str, Any], path: tuple[str, ...], missing: list[str]
) -> float | None:
    node: Any = settings
    for part in path:
        node = node.get(part) if isinstance(node, Mapping) else None
    if not isinstance(node, Mapping) or node.get("value") is None:
        missing.append(".".join(path))
        return None
    return metrics.setting_number(settings, *path)


def _uv_row(settings: Mapping[str, Any], name: str, missing: list[str]) -> UvRow | None:
    path = f"utilities.{name}"
    row = metrics.wide_row(settings, "utilities", name)
    if row is None:
        missing.append(path)
        return None
    family = metrics.utility_family(name)
    if row.get("price_method") != "ulrich_vasudevan":
        raise MetricsError(f"{path}.price_method must be 'ulrich_vasudevan'")
    unit = UV_PRICE_UNITS[family]
    if row.get("unit") != unit:
        raise MetricsError(f"{path}.unit must be {unit!r}, got {row.get('unit')!r}")
    constants = {}
    for column in _UV_CONSTANTS:
        value = metrics.row_value(row, column, path=path)
        if value is None:
            missing.append(f"{path}.{column}")
        else:
            constants[column] = value
    supply = metrics.row_value(row, "supply_T_C", path=path)
    t_k = None if supply is None else supply + KELVIN_OFFSET
    out = UvRow(
        name=name,
        family=family,
        constants=constants,
        x_min=metrics.row_value(row, "x_min", path=path),
        x_max=metrics.row_value(row, "x_max", path=path),
        y=metrics.row_value(row, "pressure_barg", path=path),
        t_k=t_k,
    )
    if family == "steam":
        latent = metrics.row_value(row, STEAM_LATENT_HEAT, path=path)
        if latent is None:
            missing.append(f"{path}.{STEAM_LATENT_HEAT} (H1)")
        out = replace(out, latent_heat_kJ_kg=latent)
    elif family == "cooling_water":
        cp = metrics.row_value(row, CW_HEAT_CAPACITY, path=path)
        rho = metrics.row_value(row, CW_DENSITY, path=path)
        ret = metrics.row_value(row, "return_T_C", path=path)
        rise = None if supply is None or ret is None else ret - supply
        for column, value in ((CW_HEAT_CAPACITY, cp), (CW_DENSITY, rho)):
            if value is None:
                missing.append(f"{path}.{column} (H1)")
        if supply is None:
            missing.append(f"{path}.supply_T_C")
        if ret is None:
            missing.append(f"{path}.return_T_C")
        out = replace(out, heat_capacity_kJ_kgK=cp, rise_K=rise, density_kg_m3=rho)
    missing.extend(out.missing_price_axes)
    return out


def read_rows(
    settings: Mapping[str, Any],
    utilities: Iterable[str],
    materials: Iterable[str],
    *,
    credit_components: Iterable[str] = (),
) -> OpexRows:
    """Read and check every settings value OpEx needs for these rows and materials.

    An absent or blank value is named in ``missing`` (it makes OpEx None); a
    present value that is not a finite number, or a wrong unit or method, is
    refused (a broken settings file, not a gap).
    """
    missing: list[str] = []
    used = sorted(set(utilities))
    hours = _scalar_or_missing(settings, ("run", "operating_hours"), missing)
    cepci = _scalar_or_missing(settings, ("economics", "cepci_target"), missing)
    fuel = None
    prices = settings.get("prices")
    if isinstance(prices, Mapping):
        fuels = sorted(
            n
            for n, r in prices.items()
            if isinstance(r, Mapping) and r.get("role") == "fuel"
        )
        if len(fuels) > 1:
            raise MetricsError(f"the prices hold {len(fuels)} fuel rows: {fuels}")
        fuel = fuels[0] if fuels else None
    fuel_price = fuel_basis = ratio = None
    if fuel is None:
        missing.append("prices.<fuel> (a row of role fuel)")
    else:
        row = metrics.wide_row(settings, "prices", fuel)
        if row.get("unit") != "USD/GJ":
            raise MetricsError(
                f"prices.{fuel}.unit must be 'USD/GJ', got {row.get('unit')!r}"
            )
        fuel_price = metrics.row_value(row, "value", path=f"prices.{fuel}")
        fuel_basis = row.get("heating_value")
        if fuel_price is None:
            missing.append(f"prices.{fuel}.value")
        if fuel_basis not in metrics.HEATING_VALUE_BASES:
            missing.append(f"prices.{fuel}.heating_value")
            fuel_basis = None
        combustion = metrics.wide_row(settings, "emissions", f"{fuel}_combustion")
        if combustion is None:
            missing.append(f"emissions.{fuel}_combustion")
        else:
            ratio = metrics.row_value(
                combustion, "ncv_over_gcv", path=f"emissions.{fuel}_combustion"
            )
            if ratio is None:
                missing.append(f"emissions.{fuel}_combustion.ncv_over_gcv")
    furnace = None
    electricity_price = None
    uv: dict[str, UvRow] = {}
    for name in used:
        family = metrics.utility_family(name)
        path = f"utilities.{name}"
        if family == "fired_heat":
            row = metrics.wide_row(settings, "utilities", name)
            if row is None:
                missing.append(path)
                continue
            eff = metrics.row_value(row, "efficiency", path=path)
            basis = row.get("heating_value")
            if eff is None:
                missing.append(f"{path}.efficiency")
            elif basis not in metrics.HEATING_VALUE_BASES:
                missing.append(f"{path}.heating_value")
            else:
                furnace = (eff, basis)
        elif family == "electricity":
            row = metrics.wide_row(settings, "utilities", name)
            if row is None:
                missing.append(path)
                continue
            if row.get("price_method") != "market" or row.get("unit") != "USD/kWh":
                raise MetricsError(f"{path} must be a market row in USD/kWh")
            electricity_price = metrics.row_value(row, "price", path=path)
            if electricity_price is None:
                missing.append(f"{path}.price")
        elif family == "cooling_water" or family in ("steam", "refrigeration"):
            found = _uv_row(settings, name, missing)
            if found is not None:
                uv[name] = found
    material_prices: dict[str, float] = {}
    for material in sorted(set(materials)):
        path = f"prices.{material}"
        row = metrics.wide_row(settings, "prices", material)
        value = None if row is None else metrics.row_value(row, "value", path=path)
        if row is None or value is None:
            missing.append(f"{path} (C1.1)")
            continue
        if row.get("unit") != "USD/t":
            raise MetricsError(f"{path}.unit must be 'USD/t', got {row.get('unit')!r}")
        if not isinstance(row.get("source_year"), int) or isinstance(
            row.get("source_year"), bool
        ):
            missing.append(f"{path}.source_year")
            continue
        material_prices[material] = value
    heating_values = None
    hv_basis = None
    wanted = sorted(set(credit_components))
    if wanted:
        table = settings.get(HEATING_VALUE_SECTION)
        if not isinstance(table, Mapping):
            missing.append(f"{HEATING_VALUE_SECTION} (H2)")
        else:
            found_values: dict[str, float] = {}
            bases = set()
            for component in wanted:
                cell = table.get(component)
                if not isinstance(cell, Mapping) or cell.get("value") is None:
                    missing.append(f"{HEATING_VALUE_SECTION}.{component} (H2)")
                    continue
                if cell.get("unit") != "kJ/mol":
                    raise MetricsError(
                        f"{HEATING_VALUE_SECTION}.{component}.unit must be 'kJ/mol'"
                    )
                found_values[component] = metrics.finite(
                    f"{HEATING_VALUE_SECTION}.{component}", cell["value"]
                )
                bases.add(cell.get("basis"))
            if len(bases) > 1 or (
                bases and next(iter(bases)) not in metrics.HEATING_VALUE_BASES
            ):
                raise MetricsError(
                    f"{HEATING_VALUE_SECTION} must hold one basis, HHV or NCV, got {sorted(map(str, bases))}"
                )
            if len(found_values) == len(wanted):
                heating_values = found_values
                hv_basis = next(iter(bases))
    return OpexRows(
        hours=hours,
        cepci=cepci,
        fuel=fuel,
        fuel_price=fuel_price,
        fuel_price_basis=fuel_basis,
        ncv_over_gcv=ratio,
        furnace=furnace,
        electricity_price=electricity_price,
        uv=uv,
        material_prices=material_prices,
        heating_values=heating_values,
        heating_value_basis=hv_basis,
        missing=tuple(sorted(set(missing))),
    )


# ---------------------------------------------------------------------------
# One evaluation
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Feed:
    """A priced feed stream: its manifest id, material id and scaled component flows."""

    stream: str
    material: str
    component_flows_kgmole_h: Mapping[str, float] | None


@dataclass(frozen=True)
class Credited:
    """A stream credited at the fuel price, with its scaled component flows."""

    stream: str
    component_flows_kgmole_h: Mapping[str, float] | None


@dataclass(frozen=True)
class Opex:
    """OpEx of one evaluated point; a value is None where a row or read is missing."""

    opex_MUSD_y: float | None
    utility_cost_by_unit_MUSD_y: Mapping[str, float | None]
    raw_material_cost_MUSD_y: Mapping[str, float | None]
    credit_MUSD_y: Mapping[str, float | None]
    prices_used: tuple[str, ...]
    flags: Mapping[str, tuple[str, ...]] = field(default_factory=dict)
    missing: tuple[str, ...] = ()


def _usable_flows(
    stream: Feed | Credited, missing: list[str], flags: dict[str, list[str]]
) -> bool:
    flows = stream.component_flows_kgmole_h
    if flows is None:
        missing.append(f"raw:component flows of {stream.stream}")
        return False
    issues = _negative_component_flows(flows, stream.stream)
    if issues:
        flags.setdefault("opex_MUSD_y", []).extend(issues)
        return False
    return True


def _annual(usd_h: float | None, hours: float | None) -> float | None:
    if usd_h is None or hours is None:
        return None
    return metrics.finite("an annual cost", usd_h * hours / _USD_PER_MUSD)


def _x_flags(row: UvRow, x: float | None) -> list[str]:
    if x is None:
        return []
    out = []
    if row.x_min is not None and x < row.x_min:
        out.append(f"{FLAG_X_BELOW}: {row.name} X = {x!r} < {row.x_min!r}")
    if row.x_max is not None and x > row.x_max:
        out.append(f"{FLAG_X_ABOVE}: {row.name} X = {x!r} > {row.x_max!r}")
    return out


def compute(
    rows: OpexRows,
    loads: Sequence[Load],
    *,
    feeds: Sequence[Feed],
    credited: Sequence[Credited] | None,
    molecular_weights: Mapping[str, float],
) -> Opex:
    """OpEx of one point from its loads (kW, scaled), feeds and credited streams."""
    flags: dict[str, list[str]] = {}
    missing = list(rows.missing)
    prices_used: set[str] = set()
    usd_h: dict[str, float | None] = {}
    # Quantities per load, and the plant capacity X of each UV family.
    quantity: dict[str, float | None] = {}
    steam_x_kg_s: list[float | None] = []
    family_x: dict[str, list[float | None]] = {}
    for load in loads:
        family = metrics.utility_family(load.utility)
        if load.kW is None:
            magnitude = None
            missing.append(f"raw:{load.key}")
        else:
            value = metrics.finite(f"{load.key} kW", load.kW)
            if value < 0:
                flags.setdefault(load.key, []).append(metrics.FLAG_DUTY_SIGN)
            magnitude = abs(value)
        row = rows.uv.get(load.utility)
        if family == "steam":
            q = (
                None
                if magnitude is None or row is None or row.latent_heat_kJ_kg is None
                else steam_kg_h(magnitude, row.latent_heat_kJ_kg)
            )
            quantity[load.key] = q
            steam_x_kg_s.append(None if q is None else q / _S_PER_H)
        elif family == "cooling_water":
            ready = row is not None and None not in (
                row.heat_capacity_kJ_kgK,
                row.rise_K,
                row.density_kg_m3,
            )
            q = (
                None
                if magnitude is None or not ready
                else cooling_water_m3_h(
                    magnitude, row.heat_capacity_kJ_kgK, row.rise_K, row.density_kg_m3
                )
            )
            quantity[load.key] = q
            family_x.setdefault(load.utility, []).append(
                None if q is None else q / _S_PER_H
            )
        elif family == "refrigeration":
            q = None if magnitude is None else magnitude * _S_PER_H  # kJ/h
            quantity[load.key] = q
            family_x.setdefault(load.utility, []).append(magnitude)  # kJ/s
        else:
            quantity[load.key] = magnitude
    steam_x = None if any(v is None for v in steam_x_kg_s) else math.fsum(steam_x_kg_s)
    uv_used = False
    for load in loads:
        family = metrics.utility_family(load.utility)
        q = quantity[load.key]
        cost = None
        if family in UV_PRICE_UNITS:
            row = rows.uv.get(load.utility)
            loads_x = family_x.get(load.utility, [])
            x = (
                steam_x
                if family == "steam"
                else (None if any(v is None for v in loads_x) else math.fsum(loads_x))
            )
            ready = (
                row is not None
                and len(row.constants) == len(_UV_CONSTANTS)
                and not row.missing_price_axes
                and (
                    (x is not None and x > 0)
                    or row.constants["a1"] == 0
                    or row.constants["ax"] == 0
                )
                and rows.cepci is not None
                and rows.fuel_price is not None
            )
            if q is not None and q == 0:
                cost = 0.0
            elif q is not None and ready:
                price = uv_price(
                    row.constants,
                    x=x,
                    y=row.y,
                    t_k=row.t_k,
                    cepci=rows.cepci,
                    fuel_price=rows.fuel_price,
                )
                cost = price * q
                uv_used = True
                prices_used.add(f"prices.{rows.fuel}")
                for text in _x_flags(row, x):
                    flags.setdefault("opex_MUSD_y", []).append(text)
        elif family == "fired_heat":
            if q is not None and q == 0:
                cost = 0.0
            elif (
                q is not None
                and rows.furnace is not None
                and rows.fuel_price is not None
                and rows.fuel_price_basis is not None
                and (
                    rows.furnace[1] == rows.fuel_price_basis
                    or rows.ncv_over_gcv is not None
                )
            ):
                fuel_gj = fired_fuel_GJ_h(
                    q,
                    rows.furnace[0],
                    rows.furnace[1],
                    rows.fuel_price_basis,
                    rows.ncv_over_gcv,
                )
                cost = fuel_gj * rows.fuel_price
                prices_used.add(f"prices.{rows.fuel}")
        elif family == "electricity":
            drawn = load.electrical_draw_kW(missing)
            if drawn == 0:
                cost = 0.0
            elif drawn is not None and rows.electricity_price is not None:
                cost = drawn * rows.electricity_price
                prices_used.add(f"utilities.{load.utility}")
        usd_h[load.key] = cost
    if uv_used:
        flags.setdefault("opex_MUSD_y", []).append(
            _UV_FUEL_BASIS_TEXT.format(basis=rows.fuel_price_basis or "unknown basis")
        )
    utility_costs = {
        key: _annual(value, rows.hours) for key, value in sorted(usd_h.items())
    }
    # Raw materials: each feed's whole mass at its price (USD/t).
    materials: dict[str, float | None] = {}
    for feed in feeds:
        price = rows.material_prices.get(feed.material)
        if not _usable_flows(feed, missing, flags):
            materials[feed.stream] = None
            continue
        mass = stream_mass_kg_h(feed.component_flows_kgmole_h, molecular_weights)
        if price is None:
            materials[feed.stream] = None
            continue
        materials[feed.stream] = _annual(mass / _KG_PER_T * price, rows.hours)
        if mass > 0:
            prices_used.add(f"prices.{feed.material}")
    # Credits: each credited stream's heating value at the fuel price.
    credits: dict[str, float | None] = {}
    if credited is None:
        missing.append(MISSING_CREDITED_STREAMS)
    else:
        for stream in credited:
            ready = (
                rows.heating_values is not None
                and rows.fuel_price is not None
                and rows.fuel_price_basis is not None
                and rows.heating_value_basis == rows.fuel_price_basis
            )
            if not _usable_flows(stream, missing, flags):
                credits[stream.stream] = None
                continue
            if not ready:
                if (
                    rows.heating_values is not None
                    and rows.heating_value_basis != rows.fuel_price_basis
                ):
                    missing.append(
                        f"{HEATING_VALUE_SECTION} on the fuel price's basis "
                        f"({rows.fuel_price_basis})"
                    )
                credits[stream.stream] = None
                continue
            gj_h = credit_GJ_h(stream.component_flows_kgmole_h, rows.heating_values)
            credits[stream.stream] = _annual(gj_h * rows.fuel_price, rows.hours)
            if gj_h != 0:
                prices_used.add(f"prices.{rows.fuel}")
    parts: list[float | None] = [*utility_costs.values(), *materials.values()]
    credit_values = list(credits.values())
    if credited is None or any(v is None for v in [*parts, *credit_values]):
        total = None
    else:
        total = metrics.finite(
            "OpEx",
            math.fsum(v for v in parts if v is not None)
            - math.fsum(v for v in credit_values if v is not None),
        )
    return Opex(
        opex_MUSD_y=total,
        utility_cost_by_unit_MUSD_y=utility_costs,
        raw_material_cost_MUSD_y=dict(sorted(materials.items())),
        credit_MUSD_y=dict(sorted(credits.items())),
        prices_used=tuple(sorted(prices_used)),
        flags={k: tuple(sorted(set(v))) for k, v in sorted(flags.items())},
        missing=tuple(sorted(set(missing))),
    )
