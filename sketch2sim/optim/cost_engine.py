"""The chain's cost engine: E2 of a chain base in the screening scope, with the general
kernels it prices by.

Amendment 19, 19.3, decision D1 (ruled by the advising session on 2 December 2026;
sprint stream A-S2): a copy of the screening scope of ``metrics_engine.py`` at commit
2252847, with the general kernels that it and ``screening_sizing`` take from
``sizing.py`` and ``capex_costing.py`` at commit cfd9cc3, and :func:`plan_from_manifest`
without the bench's costing binding, full study and purge identification. From the commit
that adds this file, the four strict modules (``metrics_engine.py``, ``sizing.py``,
``capex_costing.py``, ``column_hydraulics.py``) are bench modules and stay unchanged; nothing
here imports them. A test runs both engines on the development-shaped plant and on a stored
bench point and asserts equal outputs (``tests/optim/test_screening_engine.py``).

Where this engine differs from its source, each by a decision:

- D6: the combustion potential of a purge is not computed. ``co2e_kg_h.purge_combustion``
  is null, flagged :data:`FLAG_PURGE_NOT_COMPUTED`; the CO2e objective never held it.
- The strict class path beside the screening value is a bench path: ``capex_strict_MUSD``
  is null here, with :data:`FLAG_STRICT_NO_TABLE`.
- The plan holds no costing binding and no purge stream, and the engine knows only the
  screening scope (any other ``costing_scope`` is refused); so its configuration hash is
  not the bench engine's, while its version stays :data:`SCREENING_VERSION`.
  :func:`scaled_costing` is kept for the evaluator's study path, which reads it here.

Call shape, as the source's::

    engine = MetricsEngine(settings=<frozen settings>, plan=plan_from_manifest(...),
                           cost_table=screening_sizing.build_cost_table(...),
                           costing_scope="screening")
    out = engine(results=<raw, scaled>, utilities=<the manifest's utility per key>,
                 settings=<frozen settings>, scale_factor=<the point's scale factor>)
    # out has exactly the keys metrics, e2_breakdown, prices_used and flags.
"""

from __future__ import annotations

import hashlib
import json
import math
from collections.abc import Mapping, Sequence
from copy import deepcopy
from dataclasses import asdict, dataclass, field, replace
from types import MappingProxyType
from typing import Any

from sketch2sim.optim import energy_co2e, metrics, opex
from sketch2sim.optim.metrics import Load, MetricsError

__all__ = [
    "CO2_COMPONENTS",
    "COSTING_READ_MEMBERS",
    "ENGINE_KEYS",
    "FLAG_DERIVED",
    "FLAG_FEED_EXCLUDED",
    "FLAG_PROCESS_CO2",
    "FLAG_PURGE_NOT_COMPUTED",
    "FLAG_RECOVERY",
    "FLAG_STRICT_NO_TABLE",
    "FLAG_UTILITIES_FROM_BUILD",
    "FLAG_UTILITY_FALLBACK",
    "F_UTILITY_EXCHANGER",
    "METRIC_KEYS",
    "NO_COST_ITEM",
    "PHASE_READS",
    "READ_MEMBERS",
    "REFRIGERATION_CO2E_APPROVED",
    "SCREENING_FLOW_PREFIX",
    "SCREENING_SCOPE",
    "SCREENING_VERSION",
    "SIZE_KINDS",
    "CostSpec",
    "EnergyStreamPlan",
    "EnginePlan",
    "MetricsEngine",
    "PhaseRead",
    "StreamPlan",
    "compressor_fluid_power_kW",
    "costing_read_members",
    "cylinder_from_volume",
    "exchanger_area_m2",
    "lmtd",
    "module_factors",
    "plan_from_manifest",
    "resolve_utility",
    "scaled_costing",
    "service_u",
    "terminal_differences",
]

SCREENING_VERSION = "e2-6-screening"
"""The engine built with ``costing_scope="screening"`` (sprint A-S2): CapEx is
the screening estimate by equipment class of ``screening_sizing``."""

SCREENING_SCOPE = "screening"

_SCREENING_PRICING = "sketch2sim.optim.screening_sizing"
"""The only module whose rule prices the screening scope (review S2, sprint A-S2)."""

SCREENING_FLOW_PREFIX = "screening:"
"""Prefix of the screening scope's component-flow read keys (``screening:<stream>/<component>``)."""

REFRIGERATION_CO2E_APPROVED = True
"""Amendment 3: the CO2e rule for a refrigeration load (A-S2's question 3), approved by
Haochen on 1 Dec 2026 at about 22:45. Were it False, a point with a refrigeration load
would be a failed evaluation (amendment 1, rule 4): OpEx and CapEx computed, energy and
CO2e leaving the load out, and the row saying why."""

FLAG_UTILITY_FALLBACK = "utility_fallback"

FLAG_FEED_EXCLUDED = "feed_cost_excluded_no_price"

FLAG_STRICT_NO_TABLE = (
    "no strict cost table: the class-based strict path covers the development "
    "case's unit set only"
)

ENGINE_KEYS: tuple[str, ...] = ("metrics", "e2_breakdown", "prices_used", "flags")
"""What the engine returns, exactly (``orch_decisions_i_e1_2.md``, point 1)."""

METRIC_KEYS: tuple[str, ...] = (
    "capex_MUSD",
    "opex_MUSD_y",
    "energy_GJ_t",
    "co2e_kg_t",
    "co2e_annual_t_y",
    "purity",
    "recovery",
)
"""The keys of ``metrics``, schemas 7's seven."""

READ_MEMBERS: dict[str, tuple[str, str, str, str]] = {
    "duties_kW": ("energy_stream", "HeatFlow", "kW", "extensive"),
    "power_kW": ("energy_stream", "HeatFlow", "kW", "extensive"),
    "stream_T_C": ("stream", "Temperature", "C", "intensive"),
    "component_flows_kgmole_h": (
        "stream",
        "ComponentMolarFlowValue",
        "kgmole/h",
        "extensive",
    ),
}
"""Point 4, reading (b): each raw group E2 needs, as (object word, member, unit,
class under E1's scaling). Registry: ``energy_stream.HeatFlow.GetValue.call``,
``material_stream.Temperature.get`` with ``real_variable.GetValue.call``, and
``material_stream.ComponentMolarFlowValue.get`` through ``gate.VALUE_MEMBERS``
(kgmole/s x 3600), all verified. E1 accepts these groups in its raw read plan
and scales extensive component flows together with the duties and powers."""

# Additional intensive observations for purchase-specific costing. They do not
# participate in stage 1 and never replace a D1 comparison with another reading.
COSTING_READ_MEMBERS = {
    "costing_stream_P_kPa": ("stream", "Pressure", "kPa", "intensive"),
    "costing_stream_T_C": ("stream", "Temperature", "C", "intensive"),
    "costing_top_stage_T_C": ("tray_section", "TopStageTemperature", "C", "intensive"),
}


# P16 and D1 measured total molar flow on each separated outlet. P14 measured
# molar density on a solved SRK vapour stream. No native liquid density or
# operating volumetric read has been qualified for these ports.
@dataclass(frozen=True)
class PhaseRead:
    phase: str
    quantity: str
    member: str
    unit: str
    scaling: str
    source: str
    reference: str | None


PHASE_READS = {
    "costing_liquid_molar_flow_kgmole_h": PhaseRead(
        "liquid",
        "molar_kmol_h",
        "MolarFlow",
        "kgmole/h",
        "extensive",
        "P16 and D1 snapshot of this separated liquid outlet",
        "F_kgmole_h",
    ),
    "costing_vapour_molar_flow_kgmole_h": PhaseRead(
        "vapour",
        "molar_kmol_h",
        "MolarFlow",
        "kgmole/h",
        "extensive",
        "P16 and D1 snapshot of this separated vapour outlet",
        "F_kgmole_h",
    ),
    "costing_vapour_molar_density_kgmole_m3": PhaseRead(
        "vapour",
        "molar_density_kmol_m3",
        "MolarDensity",
        "kgmole/m3",
        "intensive",
        "P14 solved SRK vapour stream, COM facts section 18",
        None,
    ),
}


def costing_read_members() -> dict[str, tuple[str, str, str, str]]:
    return {
        **COSTING_READ_MEMBERS,
        **{g: ("stream", r.member, r.unit, r.scaling) for g, r in PHASE_READS.items()},
    }


def scaled_costing(reference, expected, scale, members=None):
    """Convert a complete snapshot of qualified reads to the target basis once.
    ``members``: the read members to scale by (the evaluator passes those it knows,
    a registered costing's among them); by default this engine's own."""
    if type(scale) not in (int, float) or not math.isfinite(scale) or scale <= 0:
        raise MetricsError("full-study costing requires a finite positive scale")
    if not isinstance(reference, Mapping) or set(reference) != set(expected):
        raise MetricsError("full-study costing groups differ from the bound read plan")
    members = costing_read_members() if members is None else members
    converted = {}
    for group, names in expected.items():
        values = reference[group]
        if not isinstance(values, Mapping) or set(values) != set(names):
            raise MetricsError(f"full-study costing ports differ for {group}")
        extensive = members[group][3] == "extensive"
        target = {}
        for name, native in values.items():
            if native is None:
                target[name] = None
                continue
            if (
                type(native) not in (int, float)
                or not math.isfinite(native)
                or native == -32767
            ):
                raise MetricsError(
                    f"invalid reference-basis costing observation {group}.{name}"
                )
            value = native * scale if extensive else native
            target[name] = value if math.isfinite(value) else None
        converted[group] = target
    return converted


CO2_COMPONENTS: tuple[str, ...] = ("CO2", "Carbon dioxide", "CarbonDioxide")
"""Point 12: a case whose components include CO2 is refused at build, until a rule
and a ``process_vent`` row exist."""

FLAG_UTILITIES_FROM_BUILD = "utilities: none passed, the build-time table used"

FLAG_RECOVERY = "not defined: plan 7.3 defines no recovery"

FLAG_DERIVED = "not computed: {metric} null"

FLAG_PROCESS_CO2 = "process CO2: 0, no CO2 among the components"

FLAG_PURGE_NOT_COMPUTED = (
    "not computed: the combustion potential of a purge needs a named purge stream and "
    "the carbon atoms of each component, which the chain takes from no source "
    "(amendment 19, 19.3, D6); scope 1+2 excludes this potential"
)
"""D6: ``co2e_kg_h.purge_combustion`` is null at every point of a chain base."""

_REFUSAL_PREFIX = "the engine cannot be built"

# N12: HYSYS unit type -> the dimensionless motor efficiency in sizing.
_DRIVE_EFFICIENCY_ROWS = {
    "compressor": "electric_drive_efficiency_compressor",
    "pumpop": "electric_drive_efficiency_pump",
}


@dataclass(frozen=True)
class EnergyStreamPlan:
    """One energy stream: its raw key and group, its unit, HYSYS name and utility."""

    key: str
    unit: str
    hysys_name: str
    utility: str
    # A manifest utility tag acquires its group when joined to the workbook.
    group: str | None
    unit_type: str | None = None


@dataclass(frozen=True)
class StreamPlan:
    """A feed or credited stream: manifest id, HYSYS name, material id, components."""

    stream: str
    hysys_name: str
    components: tuple[str, ...]
    material: str | None = None


@dataclass(frozen=True)
class EnginePlan:
    """The manifest's facts the engine needs, as plain values (point 3, Q5)."""

    product: str
    components: tuple[str, ...]
    molecular_weights: Mapping[str, float]
    energy_streams: tuple[EnergyStreamPlan, ...]
    feeds: tuple[StreamPlan, ...]
    credited_streams: tuple[StreamPlan, ...] | None
    units: tuple[str, ...]
    beds: Mapping[str, tuple[str, ...]] = field(default_factory=dict)
    columns: Mapping[str, tuple[int, bool]] = field(default_factory=dict)
    compressor_efficiency: Mapping[str, float] = field(default_factory=dict)


def _utility_identifiers(utilities: Mapping[str, Any]) -> dict[str, str]:
    """Index names and tags together so no row can overwrite another owner."""
    owners = {name: name for name in utilities}
    for name, row in utilities.items():
        tag = row.get("hysys_utility_tag") if isinstance(row, Mapping) else None
        if not tag:
            continue
        previous = owners.get(tag)
        if previous is not None and previous != name:
            raise MetricsError(
                f"{_REFUSAL_PREFIX}: {tag!r} names {previous!r} and is also the "
                f"hysys_utility_tag of {name!r}, so a utility value could name two rows"
            )
        owners[tag] = name
    return owners


def _utility_row(value: str, owners: Mapping[str, str]) -> str:
    if not isinstance(value, str) or not value:
        raise MetricsError(f"a utility must be a non-empty string, got {value!r}")
    if value in owners:
        return owners[value]
    raise MetricsError(
        f"{value!r} is neither a utility row nor one row's hysys_utility_tag; the "
        f"rows are {', '.join(sorted(set(owners.values())))}"
    )


def resolve_utility(value: str, utilities: Mapping[str, Any]) -> str:
    """Return the unique workbook row identified by its name or tag (point 6)."""
    return _utility_row(value, _utility_identifiers(utilities))


def _drive_efficiency(
    settings: Mapping[str, Any], stream: EnergyStreamPlan
) -> tuple[float | None, str | None]:
    """Resolve the motor row for a shaft-power read before E1 evaluates a point."""
    key = _DRIVE_EFFICIENCY_ROWS.get(stream.unit_type)
    if key is None:
        return (
            None,
            f"units.{stream.unit}.type: {stream.unit_type!r} has no electric drive efficiency mapping",
        )
    path = f"sizing.{key}"
    rows = settings.get("sizing", {})
    if not isinstance(rows, Mapping):
        raise MetricsError(f"{_REFUSAL_PREFIX}: sizing must be a mapping")
    if key not in rows:
        return None, path
    row = rows[key]
    if not isinstance(row, Mapping) or "value" not in row or "unit" not in row:
        raise MetricsError(f"{_REFUSAL_PREFIX}: {path} needs a value and unit")
    if row["unit"] != "-":
        raise MetricsError(
            f"{_REFUSAL_PREFIX}: {path} must be in '-', got {row['unit']!r}"
        )
    if row["value"] is None:
        return None, path
    value = metrics.setting_number(settings, "sizing", key)
    if not 0 < value <= 1:
        raise MetricsError(
            f"{_REFUSAL_PREFIX}: {path} must be in (0, 1], got {value!r}"
        )
    return value, None


def _frozen_digest(settings: Any) -> str:
    if not isinstance(settings, Mapping):
        raise MetricsError(
            "settings must be the dict of the frozen settings_resolved.json"
        )
    digest = settings.get("sha256")
    if not isinstance(digest, str) or not digest:
        raise MetricsError("settings are not frozen (sha256 is None)")
    return digest


def _json(value: Any) -> Any:
    """Plain JSON: mappings with text keys, lists, text, finite numbers, None."""
    if value is None or isinstance(value, (bool, str)):
        return value
    if isinstance(value, (int, float)):
        number = float(value) if isinstance(value, float) else value
        if isinstance(number, float) and not math.isfinite(number):
            raise MetricsError(
                f"a value of the engine's output is not finite: {value!r}"
            )
        return number
    if isinstance(value, Mapping):
        return {str(k): _json(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json(v) for v in value]
    raise MetricsError(f"the engine's output holds a non-JSON value: {value!r}")


def _calculation_settings(settings: Mapping[str, Any]) -> dict[str, Any]:
    """Snapshot E2's price inputs without reading transaction-basis labels."""
    snapshot = dict(settings)
    prices = settings.get("prices")
    if isinstance(prices, Mapping):
        # heating_value is the fuel's physical energy basis (HHV/NCV).
        columns = ("role", "value", "unit", "source_year", "heating_value")
        snapshot["prices"] = {
            name: {key: row[key] for key in columns if key in row}
            if isinstance(row, Mapping)
            else row
            for name, row in prices.items()
        }
    return _json(snapshot)


def _objective_map(**gaps: set[str]) -> Mapping[str, tuple[str, ...]]:
    return MappingProxyType(
        {key: tuple(sorted(paths)) for key, paths in gaps.items() if paths}
    )


def _row_gaps(gaps: tuple[str, ...], path: str) -> set[str]:
    """Return diagnostics emitted for this resolved row, including named C1.1 needs."""
    found = set()
    for gap in gaps:
        key = gap.partition(" (")[0]
        if key == path or key.rpartition(".")[0] == path:
            found.add(gap)
    return found


def _co2_input_gaps(
    rows: energy_co2e.EnergyRows,
    families: Mapping[str, str],
    heating_bases: Mapping[str, str | None],
    drive_gaps: set[str],
) -> tuple[set[str], set[str]]:
    """Scope 1+2 per tonne only uses the active heating and electricity branches."""
    known = set(drive_gaps)
    conditional: set[str] = set()
    if "electricity" in families.values():
        grid = "emissions.grid_electricity"
        known.update({grid, f"{grid}.value"}.intersection(rows.missing))
    for name in heating_bases:
        known.update(_row_gaps(rows.missing, f"utilities.{name}"))
    if heating_bases:
        if rows.fuel is None:
            known.update(_row_gaps(rows.missing, "prices.<fuel>"))
        else:
            path = f"emissions.{rows.fuel}_combustion"
            ratio = f"{path}.ncv_over_gcv"
            known.update(
                {path, f"{path}.value", f"{path}.basis"}.intersection(rows.missing)
            )
            if ratio in rows.missing:
                bases = set(heating_bases.values())
                if rows.factor_basis is not None and bases - {None, rows.factor_basis}:
                    known.add(ratio)
                elif rows.factor_basis is None or None in bases:
                    conditional.add(ratio)
    return known, conditional


def _opex_input_gaps(
    rows: opex.OpexRows,
    plan: EnginePlan,
    families: Mapping[str, str],
    heating_bases: Mapping[str, str | None],
    drive_gaps: set[str],
) -> tuple[set[str], set[str]]:
    """Partition the active rows by the zero-quantity branches in opex.compute."""
    known = set(drive_gaps)
    conditional: set[str] = set()
    if (families or plan.feeds or plan.credited_streams) and rows.hours is None:
        known.add("run.operating_hours")
    for feed in plan.feeds:
        path = f"prices.{feed.material}"
        known.update(
            {f"{path} (C1.1)", f"{path}.source_year"}.intersection(rows.missing)
        )

    for name, family in families.items():
        path = f"utilities.{name}"
        gaps = _row_gaps(rows.missing, path)
        if family == "steam":
            quantity_fields = {path, f"{path}.{opex.STEAM_LATENT_HEAT} (H1)"}
        elif family == "cooling_water":
            quantity_fields = {
                path,
                f"{path}.{opex.CW_HEAT_CAPACITY} (H1)",
                f"{path}.{opex.CW_DENSITY} (H1)",
                f"{path}.supply_T_C",
                f"{path}.return_T_C",
            }
        else:
            quantity_fields = set()
        # A missing conversion prevents even a zero-duty quantity. Missing UV
        # coefficients, active axes and purchased prices matter at nonzero load.
        known.update(gaps & quantity_fields)
        conditional.update(gaps - quantity_fields)

    has_uv = any(family in opex.UV_PRICE_UNITS for family in families.values())
    has_fired = "fired_heat" in families.values()
    credits = plan.credited_streams
    if credits is None:
        known.add(opex.MISSING_CREDITED_STREAMS)
    if credits:
        components = {name for stream in credits for name in stream.components}
        if not components:
            known.add(
                "plan: the credited streams have no heating-value components (H2)"
            )
        hv = opex.HEATING_VALUE_SECTION
        paths = {f"{hv} (H2)", *(f"{hv}.{name} (H2)" for name in components)}
        known.update(paths.intersection(rows.missing))
        if (
            rows.heating_values is not None
            and rows.fuel_price_basis is not None
            and (rows.heating_value_basis != rows.fuel_price_basis)
        ):
            known.add(
                f"{opex.HEATING_VALUE_SECTION} on the fuel price's basis ({rows.fuel_price_basis})"
            )
    if has_uv and rows.cepci is None:
        conditional.add("economics.cepci_target")
    if credits or has_fired or has_uv:
        path = f"prices.{rows.fuel}" if rows.fuel is not None else "prices.<fuel>"
        if rows.fuel is None:
            fuel_gaps = _row_gaps(rows.missing, path)
        else:
            fields = {f"{path}.value"}
            if credits or has_fired:
                fields.add(f"{path}.heating_value")  # UV uses the numeric price.
            fuel_gaps = fields.intersection(rows.missing)
        if credits:
            known.update(fuel_gaps)
        else:
            conditional.update(fuel_gaps)
    if rows.fuel is not None and any(
        families[name] == "fired_heat"
        and (basis is None or basis != rows.fuel_price_basis)
        for name, basis in heating_bases.items()
    ):
        path = f"emissions.{rows.fuel}_combustion"
        conditional.update({path, f"{path}.ncv_over_gcv"}.intersection(rows.missing))
    return known, conditional - known


# -- the general kernels, copied from sizing.py and capex_costing.py at cfd9cc3 -----------

# Point 14 (1): F of a heater or cooler on a utility (no document gives it).
F_UTILITY_EXCHANGER = 1.0


NO_COST_ITEM = "no cost item"


@dataclass(frozen=True)
class CostSpec:
    """One cost item of a unit: its key, correlation class, size kind and reason."""

    key: str
    equipment_class: str
    size: str
    reason: str
    flags: tuple[str, ...] = ()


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


def _rows(settings: Mapping, name: str) -> Sequence[Mapping]:
    group = settings.get("capex_inputs")
    if not isinstance(group, Mapping) or any(
        not isinstance(group.get(key), list)
        for key in ("items", "pressure_branches", "sizing")
    ):
        raise metrics.MetricsError(
            "scoped costing needs the complete capex_inputs group"
        )
    return group[name]


def module_factors(
    assignment: Mapping, evidence: Mapping, trays: int | None
) -> tuple[tuple[float, float] | None, str | None]:
    """Return (actual, base) multipliers of the same indexed purchased cost."""

    form = assignment["form"]
    pressure = evidence["usable_factor"]
    if pressure is None and evidence["disposition"] != "not_applicable":
        return None, evidence["reason"] or "unresolved operating pressure"
    if form == "equation_a4":
        fields = ("B1", "B2", "F_M")
        if any(assignment.get(key) is None for key in fields):
            return None, "missing Eq. A.4 material or module coefficient"
        b1, b2, fm = (assignment[k] for k in fields)
        return (b1 + b2 * fm * pressure, b1 + b2), None
    if assignment.get("F_BM") is None or assignment.get("F_BM0") is None:
        return None, "missing installed or reference bare-module factor"
    actual, base = assignment["F_BM"], assignment["F_BM0"]
    if form == "fired_heater":
        # Table A.5, non-boiler heater: F_T = 1, F_P0 = 1.
        actual *= pressure
    elif form == "sieve_trays":
        if not isinstance(trays, int) or isinstance(trays, bool) or trays < 1:
            return None, "missing physical tray count"
        # Table A.5, fourth edition. Same count/quantity correction at reference conditions.
        log_n = math.log10(trays)
        fq = (
            1.0 if trays >= 20 else 10 ** (0.4771 + 0.08516 * log_n - 0.3473 * log_n**2)
        )
        actual, base = actual * trays * fq, base * trays * fq
    elif form != "direct_module":
        raise metrics.MetricsError(f"unknown scoped cost form {form!r}")
    return (actual, base), None


class MetricsEngine:
    """E2 of a chain base in the screening scope: built once from the frozen settings,
    the plan and the screening cost table."""

    version: str = SCREENING_VERSION

    def __init__(
        self,
        *,
        settings: Mapping[str, Any],
        plan: EnginePlan,
        cost_table: Mapping[str, tuple[CostSpec, ...] | str],
        costing_scope: str = SCREENING_SCOPE,
        material_classes: Mapping[str, str] | None = None,
        base_bed_volumes_m3: Mapping[str, float] | None = None,
    ) -> None:
        self._digest = _frozen_digest(settings)
        # A caller can retain its input dictionaries. Size and cost each row
        # from the same frozen settings used to build the kernels.
        self._settings = _calculation_settings(settings)
        settings = self._settings
        if not isinstance(plan, EnginePlan):
            raise MetricsError(f"plan must be an EnginePlan, got {plan!r}")
        self._screening_reads: dict[str, tuple[str, ...]] | None = None
        # The chain's engine prices the screening scope only (amendment 19, 19.3, D1).
        if costing_scope != SCREENING_SCOPE:
            raise MetricsError(
                f"costing_scope must be {SCREENING_SCOPE!r}, got {costing_scope!r}"
            )
        self._costing_scope = costing_scope
        # Rule 1 (Haochen, 1 Dec 2026): one material class per unit for the whole
        # run; given by the launcher (from the run folder), or decided at the first
        # priced point (the base row). Not in the configuration hash, so a resumed
        # run that passes the stored classes keeps its identity.
        self._materials: dict[str, str] | None = (
            None if material_classes is None else dict(material_classes)
        )
        self._materials_evidence: dict[str, Any] | None = None
        self._materials_basis = "given" if material_classes is not None else None
        # Brief A-S2 (cost, general), task 2: the base folder's bed volumes
        # (screening_sizing.base_bed_volumes). A bed that no search variable moves is
        # sized from its base volume times the point's scale factor. None or an empty
        # mapping: no bed is held, and the configuration hash is unchanged.
        self._base_beds: dict[str, float] = {}
        # Copy the supported mapping inputs before validation and row setup.
        # The canonical identity and every subsequent read share this snapshot.
        plan = deepcopy(
            replace(
                plan,
                molecular_weights=dict(plan.molecular_weights),
                beds=dict(plan.beds),
                columns=dict(plan.columns),
                compressor_efficiency=dict(plan.compressor_efficiency),
            )
        )
        utilities = settings.get("utilities")
        if not isinstance(utilities, Mapping):
            raise MetricsError(f"{_REFUSAL_PREFIX}: the settings have no utilities")
        identifiers = _utility_identifiers(utilities)
        co2_names = {name.casefold() for name in CO2_COMPONENTS}
        holding_co2 = sorted(c for c in plan.components if c.casefold() in co2_names)
        if holding_co2:
            raise MetricsError(
                f"{_REFUSAL_PREFIX}: the components hold {holding_co2}; process CO2 "
                "needs a rule and a process_vent row first"
            )
        keys = [s.key for s in plan.energy_streams]
        if len(set(keys)) != len(keys):
            raise MetricsError(f"{_REFUSAL_PREFIX}: two energy streams share a key")
        self._resolved: dict[str, str] = {}
        self._drive_efficiencies: dict[str, float | None] = {}
        self._drive_gaps: dict[str, str] = {}
        energy_streams = []
        for stream in plan.energy_streams:
            try:
                row = _utility_row(stream.utility, identifiers)
            except MetricsError as exc:
                raise MetricsError(f"{_REFUSAL_PREFIX}: {stream.key}: {exc}") from exc
            family = metrics.utility_family(row)
            group = "power_kW" if family == "electricity" else "duties_kW"
            if stream.group is not None and stream.group != group:
                raise MetricsError(
                    f"{_REFUSAL_PREFIX}: {stream.key}: {row} must be read into "
                    f"{group}, got {stream.group!r}"
                )
            if group == "power_kW":
                drive, gap = _drive_efficiency(settings, stream)
                self._drive_efficiencies[stream.key] = drive
                if gap is not None:
                    self._drive_gaps[stream.key] = gap
            energy_streams.append(
                replace(
                    stream,
                    group=group,
                    unit_type=stream.unit_type if group == "power_kW" else None,
                )
            )
            self._resolved[stream.key] = row
        for feed in plan.feeds:
            if not isinstance(feed.material, str) or not feed.material.strip():
                raise MetricsError(
                    f"{_REFUSAL_PREFIX}: feed {feed.stream} has no material id"
                )
            missing_weights = sorted(
                set(feed.components) - plan.molecular_weights.keys()
            )
            if missing_weights:
                raise MetricsError(
                    f"{_REFUSAL_PREFIX}: feed {feed.stream} lacks a molecular weight for "
                    f"{', '.join(missing_weights)}"
                )
        absent = sorted(set(plan.units) - set(cost_table))
        if absent:
            raise MetricsError(f"{_REFUSAL_PREFIX}: the cost table lacks {absent}")
        self._cost_table = deepcopy({unit: cost_table[unit] for unit in plan.units})
        # The screening table carries its own sizing and pricing rule (the module
        # screening_sizing, attribute ``pricing`` of the table build_cost_table
        # returns), so E2 still imports only K's modules, metrics and economics.
        self._pricing = getattr(cost_table, "pricing", None)
        if getattr(self._pricing, "__name__", None) != _SCREENING_PRICING:
            self._pricing = None
        if self._pricing is None:
            raise MetricsError(
                f"{_REFUSAL_PREFIX}: the screening scope needs the table of "
                "screening_sizing.build_cost_table, which carries its pricing rule"
            )
        for unit, specs in self._cost_table.items():
            if not isinstance(specs, str) and not all(
                isinstance(s, self._pricing.ScreeningSpec) for s in specs
            ):
                raise MetricsError(
                    f"{_REFUSAL_PREFIX}: the screening scope needs the table of "
                    f"screening_sizing.build_cost_table; {unit} is not from it"
                )
        self.version = SCREENING_VERSION
        if self._materials is not None:
            # Delta review, item 5: given classes fit this table exactly, or a unit
            # would be priced as carbon steel without a word.
            priced = {
                u for u, s in self._cost_table.items() if not isinstance(s, str) and s
            }
            known = {self._pricing.CARBON_STEEL, self._pricing.STAINLESS_STEEL}
            problems = []
            if priced - set(self._materials):
                problems.append(f"no class for {sorted(priced - set(self._materials))}")
            if set(self._materials) - priced:
                problems.append(
                    f"classes for units not in the table {sorted(set(self._materials) - priced)}"
                )
            unknown = sorted({str(m) for m in self._materials.values()} - known)
            if unknown:
                problems.append(f"unknown classes {unknown}")
            if problems:
                raise MetricsError(
                    f"{_REFUSAL_PREFIX}: the given material classes do not fit the "
                    f"cost table: {'; '.join(problems)}"
                )
        if base_bed_volumes_m3:
            bed_names = {
                name
                for specs in self._cost_table.values()
                if not isinstance(specs, str)
                for spec in specs
                if spec.kind == "pfr"
                for name in spec.operations
            }
            foreign = sorted(set(base_bed_volumes_m3) - bed_names)
            if foreign:
                raise MetricsError(
                    f"{_REFUSAL_PREFIX}: base bed volumes for {foreign}, which no "
                    "plug-flow item of the cost table holds"
                )
            self._base_beds = {
                str(name): metrics.positive(f"the base bed volume of {name}", volume)
                for name, volume in sorted(base_bed_volumes_m3.items())
            }
        # The screening scope lists its own gaps below (_screening_build).
        gaps: tuple[str, ...] = ()
        for name, weight in plan.molecular_weights.items():
            metrics.positive(f"molecular weight of {name}", weight)
        self._plan = replace(plan, energy_streams=tuple(energy_streams))
        plan_values = asdict(self._plan)
        configuration = {
            "plan": plan_values,
            "cost_table": {
                unit: specs if isinstance(specs, str) else [asdict(s) for s in specs]
                for unit, specs in self._cost_table.items()
            },
        }
        configuration["costing_scope"] = SCREENING_SCOPE
        configuration["screening_pricing"] = self._pricing.__name__
        configuration["screening_defaults_sha256"] = (
            self._pricing.screening_defaults_sha256()
        )
        if any(
            metrics.utility_family(row) == "refrigeration"
            for row in self._resolved.values()
        ):
            # Delta review, item 3: the CO2e rule of a refrigeration load is part
            # of what a row means; a plant without one keeps its hash.
            configuration["refrigeration_co2e_approved"] = REFRIGERATION_CO2E_APPROVED
        if self._base_beds:
            # Task 2: held bed volumes price every point; a base without them
            # keeps its hash.
            configuration["screening_base_bed_volumes_m3"] = dict(self._base_beds)
        self._configuration_sha256 = hashlib.sha256(
            json.dumps(
                configuration,
                sort_keys=True,
                separators=(",", ":"),
                ensure_ascii=False,
                allow_nan=False,
            ).encode("utf-8")
        ).hexdigest()
        self._utilities = {s.key: s.utility for s in plan.energy_streams}
        # Amendment 3 (a), Haochen 1 Dec 2026: in the screening scope a purchased
        # feed with no price row is left out of OpEx, flagged at every point.
        prices = (
            settings.get("prices")
            if isinstance(settings.get("prices"), Mapping)
            else {}
        )
        self._unpriced_feeds: tuple[StreamPlan, ...] = tuple(
            f
            for f in plan.feeds
            if not isinstance(prices.get(f.material), Mapping)
            or prices[f.material].get("value") is None
        )
        rows_used = sorted(set(self._resolved.values()))
        credit_components = sorted(
            {c for s in (plan.credited_streams or ()) for c in s.components}
        )
        self._refrigeration_keys = tuple(
            sorted(
                key
                for key, row in self._resolved.items()
                if metrics.utility_family(row) == "refrigeration"
            )
        )
        energy_rows_used = rows_used
        if self._refrigeration_keys:  # only in the screening scope (refused above)
            energy_rows_used = sorted(
                {
                    ("Electricity" if REFRIGERATION_CO2E_APPROVED else None)
                    if metrics.utility_family(r) == "refrigeration"
                    else r
                    for r in rows_used
                }
                - {None}
            )
        self._energy_rows = energy_co2e.read_rows(settings, energy_rows_used)
        self._opex_rows = opex.read_rows(
            settings,
            rows_used,
            [f.material for f in plan.feeds if f not in self._unpriced_feeds],
            credit_components=credit_components,
        )
        missing = {
            *self._energy_rows.missing,
            *self._opex_rows.missing,
            *gaps,
            *self._drive_gaps.values(),
        }
        if plan.credited_streams is None:
            missing.add(opex.MISSING_CREDITED_STREAMS)

        capital_gaps = set(gaps)
        temperature_names = set()
        screening_gaps, temperature_names = self._screening_build(settings)
        capital_gaps |= screening_gaps
        missing |= screening_gaps
        self._temperature_names = tuple(sorted(temperature_names))
        self._missing = tuple(sorted(missing))
        families = {name: metrics.utility_family(name) for name in rows_used}
        # The resolved physical basis is still known when its efficiency cell is blank.
        heating_bases = {}
        for name, family in families.items():
            if family in metrics.HEATING_FAMILIES:
                row = utilities[name]
                basis = row.get("heating_value") if isinstance(row, Mapping) else None
                heating_bases[name] = (
                    basis if basis in metrics.HEATING_VALUE_BASES else None
                )
        drives = set(self._drive_gaps.values())
        operating, operating_conditional = _opex_input_gaps(
            self._opex_rows,
            replace(
                self._plan,
                feeds=tuple(
                    f for f in self._plan.feeds if f not in self._unpriced_feeds
                ),
            )
            if self._unpriced_feeds
            else self._plan,
            families,
            heating_bases,
            drives,
        )
        emissions, emissions_conditional = _co2_input_gaps(
            self._energy_rows,
            {
                name: ("electricity" if family == "refrigeration" else family)
                for name, family in families.items()
                if family != "refrigeration" or REFRIGERATION_CO2E_APPROVED
            },
            heating_bases,
            drives,
        )
        if self._refrigeration_keys and REFRIGERATION_CO2E_APPROVED:
            emissions = set(emissions) | self._refrigeration_gaps(settings)
        self._missing_by_objective = _objective_map(
            capex_MUSD=capital_gaps, opex_MUSD_y=operating, co2e_kg_t=emissions
        )
        self._conditional_by_objective = _objective_map(
            opex_MUSD_y=operating_conditional, co2e_kg_t=emissions_conditional
        )

    def _screening_build(
        self, settings: Mapping[str, Any]
    ) -> tuple[set[str], set[str]]:
        """The screening scope's static gaps and stream temperatures (sprint A-S2).

        Setup errors raise (a class the workbook lacks, an item whose planned
        utility contradicts its class); a gap every point would share is listed,
        as the strict scopes list theirs, so the loop refuses at its start.
        """
        plan = self._plan
        groups = {s.key: s.group for s in plan.energy_streams}
        power_units = {s.unit for s in plan.energy_streams if s.group == "power_kW"}
        families = {
            "heater": ("steam",),
            "cooler": ("cooling_water", "refrigeration"),
            "fired_heater": ("fired_heat",),
            "condenser": ("cooling_water", "refrigeration"),
            "reboiler": ("steam",),
        }
        utilities = settings.get("utilities", {})
        gaps: set[str] = set()
        for unit, specs in self._cost_table.items():
            if isinstance(specs, str):
                continue
            for spec in specs:
                try:
                    metrics.correlation_row(settings, spec.equipment_class)
                except MetricsError as exc:
                    raise MetricsError(f"{_REFUSAL_PREFIX}: {exc}") from exc
                for rows in (self._pricing.CLASS_ROWS, self._pricing.CLASS_ROWS_SS):
                    row = rows.get(spec.equipment_class)
                    if row and row.get("pressure_profile"):
                        try:
                            self._pricing.a3_branches(
                                settings, row["pressure_profile"], row["pressure_sides"]
                            )
                        except MetricsError:
                            gaps.add(
                                "capex_inputs.pressure_branches."
                                f"{row['pressure_profile']}"
                            )
                kind, role = spec.kind, spec.role
                duty_role = role if role in ("condenser", "reboiler") else kind
                if duty_role in families:
                    row = self._resolved.get(spec.key)
                    if row is None or groups.get(spec.key) != "duties_kW":
                        gaps.add(f"{spec.key}: no planned duty read for this item")
                        continue
                    family = metrics.utility_family(row)
                    if family not in families[duty_role]:
                        raise MetricsError(
                            f"{_REFUSAL_PREFIX}: {spec.key} is priced as "
                            f"{spec.equipment_class!r} but its utility {row!r} is "
                            f"{family} (give build_cost_table the units' utilities)"
                        )
                    utility_row = utilities.get(row)
                    if duty_role != "fired_heater" and (
                        not isinstance(utility_row, Mapping)
                        or utility_row.get("supply_T_C") is None
                    ):
                        gaps.add(f"utilities.{row}.supply_T_C")
                    service = {
                        "condenser": self._pricing.SERVICE_CONDENSER,
                        "reboiler": self._pricing.SERVICE_REBOILER,
                    }.get(duty_role)
                    if service is not None and service_u(settings, service)[0] is None:
                        gaps.add(f"sizing.u_by_service_W_m2K.{service}")
                elif kind in ("pump", "compressor") and unit not in power_units:
                    gaps.add(f"{spec.key}: no planned power read for this item")
                elif kind == "column" and unit not in plan.columns:
                    gaps.add(f"{unit}: the stage count is not in the plan")
                elif kind == "reactor_vessel":
                    gaps.add(
                        f"{spec.key}: no qualified volume read or residence-time rule"
                    )
        requests = self._pricing.read_requests(self._cost_table)
        absent = sorted(set(plan.components) - set(plan.molecular_weights))
        if requests["flows"] and absent:
            gaps.add(f"plan.molecular_weights lacks {', '.join(absent)}")
        for path in (
            ("sizing", "dT_min_C"),
            ("sizing", "holdup_min_reflux"),
            ("sizing", "holdup_min_feed"),
            ("sizing", "vessel_L_over_D"),
            ("sizing", "flooding_fraction"),
            ("economics", "contingency_fee_factor"),
            ("economics", "cepci_target"),
        ):
            try:
                metrics.setting_number(settings, *path)
            except MetricsError:
                gaps.add(".".join(path))
        self._screening_reads = requests
        return gaps, set()

    def _screening_capex(
        self, results, duties, powers, temperatures, flows, beds, scale_factor=None
    ):
        """Size and price every item of the screening table at one point."""
        settings = self._settings
        if scale_factor is not None:
            scale_factor = metrics.positive("the scale factor", scale_factor)
        pressures = {
            key: None
            if value is None
            else self._number("costing_stream_P_kPa", key, value)
            for key, value in (
                self._group(results, "costing_stream_P_kPa") or {}
            ).items()
        }
        # The screening temperatures are costing reads, taken after stage 1.
        temperatures = {
            **(temperatures or {}),
            **{
                key: None
                if value is None
                else self._number("costing_stream_T_C", key, value)
                for key, value in (
                    self._group(results, "costing_stream_T_C") or {}
                ).items()
            },
        }
        components = set(self._plan.components)
        stream_flows: dict[str, dict[str, float]] = {}
        for key, value in flows.items():
            if key.startswith(SCREENING_FLOW_PREFIX):
                stream, _, component = key[len(SCREENING_FLOW_PREFIX) :].rpartition("/")
                stream_flows.setdefault(stream, {})[component] = value
        # A stream with any component unread is left out: its sizes wait, flagged.
        stream_flows = {s: c for s, c in stream_flows.items() if set(c) == components}
        items, sizes, size_flags = self._pricing.size_screening(
            settings,
            self._cost_table,
            duties_kW=duties,
            powers_kW=powers,
            utilities=self._resolved,
            stream_T_C=temperatures,
            stream_P_kPa=pressures,
            stream_flows_kmol_h=stream_flows,
            molecular_weights=self._plan.molecular_weights,
            bed_volumes_m3=beds,
            columns=self._plan.columns,
            compressor_efficiency=self._plan.compressor_efficiency,
            base_bed_volumes_m3=self._base_beds or None,
            scale_factor=scale_factor,
        )
        basis = self._materials_basis
        if self._materials is None:
            self._materials_evidence = self._pricing.material_classes(
                self._cost_table, temperatures
            )
            self._materials = {
                unit: entry["material"]
                for unit, entry in self._materials_evidence.items()
            }
            basis, self._materials_basis = (
                "decided at this point",
                "decided at an earlier point",
            )
        unknown = sorted(
            {m for m in self._materials.values()}
            - {self._pricing.CARBON_STEEL, self._pricing.STAINLESS_STEEL}
        )
        if unknown:
            raise MetricsError(f"unknown material classes {unknown}")
        priced = self._pricing.price_screening(
            settings, items, materials=self._materials
        )
        screening_flags = {
            unit: sorted(
                set(size_flags.get(unit, ())) | set(priced.flags_by_unit.get(unit, ()))
            )
            for unit in sorted(set(size_flags) | set(priced.flags_by_unit))
        }
        # The class-based strict path beside the screening value is a bench path.
        strict, strict_missing = None, (FLAG_STRICT_NO_TABLE,)
        return {
            "capex_MUSD": priced.capex_MUSD,
            "capex_by_unit": priced.by_unit_MUSD,
            "missing": priced.missing,
            "sizes": sizes,
            "flags": screening_flags,
            "breakdown": {
                "capex_basis": self._pricing.CAPEX_BASIS,
                "capex_screening_by_unit_MUSD": priced.by_unit_MUSD,
                "capex_screening_items": priced.items,
                "capex_screening_edge_items": list(priced.edge_items),
                "capex_screening_parallel_items": list(priced.parallel_items),
                "capex_screening_edge_share": priced.edge_share,
                "screening_flags": screening_flags,
                "screening_defaults_sha256": self._pricing.screening_defaults_sha256(),
                "screening_material_classes": dict(self._materials),
                "screening_material_basis": basis,
                "screening_material_evidence": self._materials_evidence,
                "capex_strict_MUSD": strict,
                "capex_strict_missing": []
                if strict is not None
                else list(strict_missing),
            },
        }

    def _refrigeration_gaps(self, settings: Mapping[str, Any]) -> set[str]:
        """Amendment 3 (b)'s inputs, checked at build (delta review, item 4): a gap
        that every point with a refrigeration load would share is listed, so the loop
        refuses at its start instead of stopping at the first such row."""
        gaps: set[str] = set()
        numbers: dict[str, float] = {}
        for name in (
            "refrigeration_cop_fraction",
            "dT_min_C",
            "electric_drive_efficiency_compressor",
        ):
            try:
                numbers[name] = metrics.setting_number(settings, "sizing", name)
            except (MetricsError, KeyError):
                gaps.add(f"sizing.{name} (the COP of a refrigeration load)")
        if numbers.get("refrigeration_cop_fraction", 1.0) <= 0:
            gaps.add(
                "sizing.refrigeration_cop_fraction (the COP of a refrigeration load: above 0)"
            )
        utilities = settings.get("utilities")
        utilities = utilities if isinstance(utilities, Mapping) else {}
        water = [
            n for n in utilities if metrics.UTILITY_FAMILIES.get(n) == "cooling_water"
        ]
        back = None
        if not water:
            gaps.add(
                "utilities.Cooling Water (the hot side of a refrigeration load's COP)"
            )
        else:
            try:
                back = metrics.row_value(
                    utilities[water[0]], "return_T_C", path=f"utilities.{water[0]}"
                )
            except (MetricsError, KeyError, AttributeError):
                back = None
            if back is None:
                gaps.add(
                    f"utilities.{water[0]}.return_T_C (the hot side of a refrigeration load's COP)"
                )
        for key in self._refrigeration_keys:
            name = self._resolved[key]
            try:
                row = metrics.wide_row(settings, "utilities", name)
                cold = (
                    None
                    if row is None
                    else metrics.row_value(row, "supply_T_C", path=f"utilities.{name}")
                )
            except (MetricsError, KeyError):
                cold = None
            if cold is None:
                gaps.add(f"utilities.{name}.supply_T_C (the cold side of {key}'s COP)")
            elif (
                back is not None
                and "dT_min_C" in numbers
                and back + numbers["dT_min_C"] <= cold
            ):
                gaps.add(
                    f"utilities.{name}.supply_T_C ({key}: no temperature lift to the "
                    "cooling-water return + dT_min)"
                )
        return gaps

    def _refrigeration_as_electricity(self, loads, flags):
        """Amendment 3 (b): a refrigeration duty enters energy and CO2e as the
        electricity of its machine, |Q| / COP, COP = sizing.refrigeration_cop_fraction
        x T_cold / (T_hot - T_cold), T_cold the refrigeration row's supply_T_C, T_hot
        the cooling-water row's return_T_C + sizing.dT_min_C (heat rejected to
        cooling water), drawn through the compressor drive's efficiency. OpEx keeps
        the refrigeration row's own price."""
        settings = self._settings
        out = []
        for load in loads:
            if metrics.utility_family(load.utility) != "refrigeration":
                out.append(load)
                continue
            text = (
                f"{load.key}: refrigeration counted in energy and CO2e as its machine's "
                "electricity, |Q| / COP with COP = refrigeration_cop_fraction x Carnot, "
                "hot side at the cooling-water return + dT_min (amendment 3 (b))"
            )
            kW = None
            try:
                cold = metrics.row_value(
                    metrics.wide_row(settings, "utilities", load.utility),
                    "supply_T_C",
                    path=f"utilities.{load.utility}",
                )
                water = [
                    n
                    for n, r in settings["utilities"].items()
                    if metrics.UTILITY_FAMILIES.get(n) == "cooling_water"
                ]
                back = (
                    metrics.row_value(
                        settings["utilities"][water[0]],
                        "return_T_C",
                        path=f"utilities.{water[0]}",
                    )
                    if water
                    else None
                )
                fraction = metrics.setting_number(
                    settings, "sizing", "refrigeration_cop_fraction"
                )
                approach = metrics.setting_number(settings, "sizing", "dT_min_C")
                drive = metrics.setting_number(
                    settings, "sizing", "electric_drive_efficiency_compressor"
                )
                lift = None
                if cold is not None and back is not None and load.kW is not None:
                    t_cold, t_hot = cold + 273.15, back + approach + 273.15
                    lift = t_hot - t_cold
                    if lift > 0 and fraction > 0:  # delta review, item 4
                        cop = fraction * t_cold / lift
                        kW = abs(load.kW) / cop
                        text += f"; COP {cop:.3g}"
            except (MetricsError, KeyError, IndexError):
                drive = None
            if kW is None:
                text += (
                    "; not computed (no temperature lift or COP fraction above 0)"
                    if lift is not None
                    else "; not computed (a row or the duty is missing)"
                )
            flags.setdefault(load.key, []).append(text)
            out.append(Load(load.key, "Electricity", kW, drive_efficiency=drive))
        return out

    @property
    def material_classes(self) -> dict[str, str] | None:
        """The run's material class per unit (rule 1), None until decided."""
        return None if self._materials is None else dict(self._materials)

    @property
    def base_bed_volumes_m3(self) -> dict[str, float]:
        """The base folder's bed volumes that the screening scope holds, by bed (brief
        A-S2, cost general, task 2); empty when none is given."""
        return dict(self._base_beds)

    @property
    def costing_scope(self) -> str | None:
        """``"screening"`` for the screening engine (sprint A-S2), else None."""
        return self._costing_scope

    @property
    def costing_manifest_sha256(self) -> str | None:
        """None: the chain's engine holds no purchase assignment of a study."""
        return None

    @property
    def configuration_sha256(self) -> str:
        """Canonical digest of the E2 inputs outside E1's frozen settings identity."""
        return self._configuration_sha256

    @property
    def missing(self) -> tuple[str, ...]:
        """Every settings or plan gap found at build, by its path; none raises."""
        return self._missing

    @property
    def missing_by_objective(self) -> Mapping[str, tuple[str, ...]]:
        """Definite blockers for active physical objectives before any E1 call.

        A key is present only when every point lacks that objective from these
        inputs. A clear preflight still requires valid duties, flow and sizing
        evidence at the point. Malformed inputs retain their normal errors.
        """
        return self._missing_by_objective

    @property
    def conditional_missing_by_objective(self) -> Mapping[str, tuple[str, ...]]:
        """Known missing settings whose use depends on load or heating-value basis."""
        return self._conditional_by_objective

    def read_plan(self) -> tuple[dict[str, Any], ...]:
        """Plain data for the caller's ``raw_reads``, one entry per read (point 4)."""
        entries: list[dict[str, Any]] = []
        table = {**READ_MEMBERS, **costing_read_members()}

        def add(group: str, key: str, name: str, components: list[str] | None) -> None:
            word, member, unit, cls = table[group]
            entries.append(
                {
                    "group": group,
                    "key": key,
                    "object": word,
                    "name": name,
                    "member": member,
                    "unit": unit,
                    "components": components,
                    "class": cls,
                }
            )

        for stream in self._plan.energy_streams:
            add(stream.group, stream.key, stream.hysys_name, None)
        for name in self._temperature_names:
            add("stream_T_C", name, name, None)
        for stream in (*self._plan.feeds, *(self._plan.credited_streams or ())):
            for component in stream.components:
                add(
                    "component_flows_kgmole_h",
                    f"{stream.stream}/{component}",
                    stream.hysys_name,
                    [component],
                )
        if self._costing_scope == SCREENING_SCOPE:
            # Port pressures (intensive, read after stage 1) and the component flows
            # of drum outlets and column tops (extensive, scaled with the snapshot).
            reads = self._screening_reads or {}
            for name in reads.get("temperature", ()):
                add("costing_stream_T_C", name, name, None)
            for name in reads.get("pressure", ()):
                add("costing_stream_P_kPa", name, name, None)
            for stream in reads.get("flows", ()):
                for component in self._plan.components:
                    add(
                        "component_flows_kgmole_h",
                        f"{SCREENING_FLOW_PREFIX}{stream}/{component}",
                        stream,
                        [component],
                    )
        return tuple(entries)

    # -- one call ----------------------------------------------------------------

    def _number(self, group: str, key: str, value: Any) -> float:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise MetricsError(f"raw.{group}.{key} is not a number: {value!r}")
        number = float(value)
        if not math.isfinite(number):
            raise MetricsError(f"raw.{group}.{key} is not finite: {value!r}")
        return number

    def _group(
        self, results: Mapping[str, Any], group: str
    ) -> Mapping[str, Any] | None:
        found = results.get(group)
        if found is None:
            return None
        if not isinstance(found, Mapping):
            raise MetricsError(f"raw.{group} must be a mapping, got {found!r}")
        return found

    def _flows(
        self,
        flows: Mapping[str, float],
        stream: str,
        components: Sequence[str],
        diagnostics: list[str],
    ) -> dict[str, float] | None:
        values = {}
        for component in components:
            key = f"{stream}/{component}"
            if key not in flows:
                diagnostics.append(f"read missing: raw.component_flows_kgmole_h.{key}")
                continue
            value = flows[key]
            values[component] = value
            if value < 0:
                diagnostics.append(
                    f"invalid: raw.component_flows_kgmole_h.{key} is negative "
                    f"({value!r} kgmole/h)"
                )
        return values if len(values) == len(components) else None

    def __call__(
        self,
        *,
        results: Mapping[str, Any],
        utilities: Mapping[str, str] | None,
        settings: Mapping[str, Any],
        scale_factor: float | None = None,
    ) -> dict[str, Any]:
        if _frozen_digest(settings) != self._digest:
            raise MetricsError(
                "the settings are not the frozen settings the engine was built with"
            )
        settings = self._settings
        if not isinstance(results, Mapping):
            raise MetricsError(f"results must be a mapping, got {results!r}")
        flags = {key: [f"missing: {gap}"] for key, gap in self._drive_gaps.items()}
        if utilities is None:
            flags.setdefault("plan", []).append(FLAG_UTILITIES_FROM_BUILD)
        elif dict(utilities) != self._utilities:
            raise MetricsError(
                "the utilities differ from the plan's the engine was built with: "
                f"{dict(utilities)!r} against {self._utilities!r}"
            )
        groups = {g: self._group(results, g) for g in READ_MEMBERS}
        loads, duties, powers = [], {}, {}
        for stream in self._plan.energy_streams:
            table = groups[stream.group]
            value = None
            if table is None or stream.key not in table:
                flags.setdefault(stream.key, []).append(
                    f"read missing: raw.{stream.group}.{stream.key}"
                )
            else:
                value = self._number(stream.group, stream.key, table[stream.key])
            loads.append(
                Load(
                    stream.key,
                    self._resolved[stream.key],
                    value,
                    drive_efficiency=self._drive_efficiencies.get(stream.key),
                )
            )
            if stream.group == "power_kW":
                powers[stream.unit] = value
            else:
                duties[stream.key] = value
        stream_t = groups["stream_T_C"]
        temperatures = (
            None
            if stream_t is None
            else {k: self._number("stream_T_C", k, v) for k, v in stream_t.items()}
        )
        flows = {
            key: self._number("component_flows_kgmole_h", key, value)
            for key, value in (groups["component_flows_kgmole_h"] or {}).items()
        }
        product = results.get("product")
        name = self._plan.product.lower()
        product_kg_h = purity = None
        if isinstance(product, Mapping):
            if f"{name}_mass_flow_kg_h" in product:
                product_kg_h = self._number(
                    "product",
                    f"{name}_mass_flow_kg_h",
                    product[f"{name}_mass_flow_kg_h"],
                )
            if f"x_{name}" in product:
                purity = self._number("product", f"x_{name}", product[f"x_{name}"])
        if purity is None:
            flags.setdefault("purity", []).append(f"read missing: raw.product.x_{name}")
        elif not 0 <= purity <= 1:
            flags.setdefault("purity", []).append(
                f"raw.product.x_{name} = {purity} lies outside [0, 1] mol fraction"
            )
        beds_raw = self._group(results, "bed_volumes_m3")
        beds = (
            None
            if beds_raw is None
            else {k: self._number("bed_volumes_m3", k, v) for k, v in beds_raw.items()}
        )
        energy_loads = loads
        refrigeration_pending = []
        for key in self._refrigeration_keys:
            flags.setdefault(key, []).append(
                f"{FLAG_UTILITY_FALLBACK}: {key} on {self._resolved[key]} (cooling water "
                "cannot serve this duty; amendment 3)"
            )
        if self._refrigeration_keys and REFRIGERATION_CO2E_APPROVED:
            energy_loads = self._refrigeration_as_electricity(loads, flags)
        elif self._refrigeration_keys:
            energy_loads = [
                load for load in loads if load.key not in self._refrigeration_keys
            ]
            refrigeration_pending = [
                f"{key}: the CO2e rule of a refrigeration load awaits Haochen's "
                "approval (amendment 3); energy and CO2e leave this load out"
                for key in self._refrigeration_keys
            ]
        energy = energy_co2e.compute(
            self._energy_rows, energy_loads, product_kg_h=product_kg_h
        )
        feeds = [
            opex.Feed(
                f.stream,
                f.material,
                self._flows(
                    flows, f.stream, f.components, flags.setdefault(f.stream, [])
                ),
            )
            for f in self._plan.feeds
            if f not in self._unpriced_feeds
        ]
        for f in self._unpriced_feeds:
            flags.setdefault("opex_MUSD_y", []).append(
                f"{FLAG_FEED_EXCLUDED}: {f.stream} ({f.material} has no price row; its "
                "cost is left out of OpEx at every point, amendment 3)"
            )
        credited = (
            None
            if self._plan.credited_streams is None
            else [
                opex.Credited(
                    c.stream,
                    self._flows(
                        flows, c.stream, c.components, flags.setdefault(c.stream, [])
                    ),
                )
                for c in self._plan.credited_streams
            ]
        )
        cost = opex.compute(
            self._opex_rows,
            loads,
            feeds=feeds,
            credited=credited,
            molecular_weights=self._plan.molecular_weights,
        )
        screening = self._screening_capex(
            results, duties, powers, temperatures, flows, beds, scale_factor
        )
        sizes, size_flags = screening["sizes"], screening["flags"]
        capex_MUSD = screening["capex_MUSD"]
        capex_by_unit = screening["capex_by_unit"]
        capex_missing = screening["missing"]
        flags.setdefault("capex_MUSD", []).append(self._pricing.CAPEX_LABEL)
        for source in (energy.flags, cost.flags, size_flags):
            for subject, texts in source.items():
                flags.setdefault(subject, []).extend(texts)
        if capex_MUSD is None:
            flags.setdefault("capex_MUSD", []).extend(
                f"missing: {m}" for m in capex_missing
            )
        if cost.opex_MUSD_y is None:
            flags.setdefault("opex_MUSD_y", []).extend(
                f"missing: {m}" for m in cost.missing
            )
        for metric, value in (
            ("energy_GJ_t", energy.energy_GJ_t),
            ("co2e_kg_t", energy.co2e_kg_t),
        ):
            if value is None:
                flags.setdefault(metric, []).extend(
                    f"missing: {m}" for m in energy.missing
                )
        for metric, value in (
            ("capex_MUSD", capex_MUSD),
            ("opex_MUSD_y", cost.opex_MUSD_y),
        ):
            if value is None:
                flags.setdefault("derived", []).append(
                    FLAG_DERIVED.format(metric=metric)
                )
        flags.setdefault("recovery", []).append(FLAG_RECOVERY)
        flags.setdefault("co2e_kg_t", []).append(FLAG_PROCESS_CO2)
        # D6: the combustion potential of a purge is not computed (FLAG_PURGE_NOT_COMPUTED).
        flags.setdefault("purge_combustion", []).append(FLAG_PURGE_NOT_COMPUTED)
        purge = None
        out_metrics = {
            "capex_MUSD": capex_MUSD,
            "opex_MUSD_y": cost.opex_MUSD_y,
            "energy_GJ_t": energy.energy_GJ_t,
            "co2e_kg_t": energy.co2e_kg_t,
            "co2e_annual_t_y": energy.co2e_annual_t_y,
            "purity": purity,
            "recovery": None,
        }
        breakdown = {
            "sizes": sizes,
            "capex_by_unit_MUSD": capex_by_unit,
            "utility_cost_by_unit_MUSD_y": dict(cost.utility_cost_by_unit_MUSD_y),
            "raw_material_cost_MUSD_y": dict(cost.raw_material_cost_MUSD_y),
            "credit_MUSD_y": dict(cost.credit_MUSD_y),
            "energy_MW": energy.energy_breakdown(),
            "duty_by_utility_kW": dict(energy.duty_by_utility_kW),
            "co2e_kg_h": {
                **energy.co2e_breakdown(),
                "process": 0.0,
                "purge_combustion": purge,
            },
            "prices_used": list(cost.prices_used),
        }
        breakdown.update(screening["breakdown"])
        # Rule 4 (amendment 1) also takes a point whose objective an approved
        # rule cannot yet give (amendment 3: a refrigeration load's CO2e).
        if refrigeration_pending:
            breakdown["screening_failed"] = refrigeration_pending
            out_metrics["co2e_kg_t"] = None
            out_metrics["co2e_annual_t_y"] = None
            flags.setdefault("co2e_kg_t", []).extend(refrigeration_pending)
        out = {
            "metrics": out_metrics,
            "e2_breakdown": breakdown,
            "prices_used": list(cost.prices_used),
            "flags": {k: sorted(set(v)) for k, v in sorted(flags.items()) if v},
        }
        return _json(out)


# -------------------------------------------------------------------------------
# A plan from the hand-written manifest (plain JSON; no import of spec_manifest)
# -------------------------------------------------------------------------------


def plan_from_manifest(
    manifest: Mapping[str, Any],
    *,
    product: str,
    components: Sequence[str],
    molecular_weights: Mapping[str, float],
    feeds: Mapping[str, str],
    credited_streams: Sequence[str] | None,
) -> EnginePlan:
    """An :class:`EnginePlan` from ``spec_manifest.json`` read as plain JSON.

    ``feeds`` maps a feed stream's manifest id to its material id;
    ``credited_streams`` lists the streams credited at the fuel price, or None while
    they are not named. The components of a feed are those of its manifest
    composition; a credited stream's are all of ``components``. No purge stream is
    identified (amendment 19, 19.3, D6) and no costing binding of a study is made.
    """
    units = manifest.get("units")
    streams = manifest.get("streams")
    if not isinstance(units, Mapping) or not isinstance(streams, Mapping):
        raise MetricsError("the manifest must hold units and streams")
    energy: list[EnergyStreamPlan] = []
    beds: dict[str, tuple[str, ...]] = {}
    columns: dict[str, tuple[int, bool]] = {}
    efficiency: dict[str, float] = {}
    # A JSON object's member order carries no case information. Sort these
    # mappings before producing ordered read lists and the configuration hash.
    unit_ids = tuple(sorted(units))
    for unit_id in unit_ids:
        unit = units[unit_id]
        single = unit.get("energy_stream")
        if isinstance(single, Mapping):
            # A tag's owner depends on this case's workbook. Defer it to the
            # engine build, retaining the original manifest value for E1.
            utility = single["utility"]
            family = metrics.UTILITY_FAMILIES.get(utility)
            group = None
            if family is not None:
                group = "power_kW" if family == "electricity" else "duties_kW"
            energy.append(
                EnergyStreamPlan(
                    unit_id,
                    unit_id,
                    single["hysys_name"],
                    utility,
                    group,
                    unit_type=unit.get("type"),
                )
            )
        several = unit.get("energy_streams")
        if isinstance(several, Mapping):
            for slot, suffix in (("condenser", "cond"), ("reboiler", "reb")):
                entry = several.get(slot)
                if isinstance(entry, Mapping):
                    energy.append(
                        EnergyStreamPlan(
                            f"{unit_id}/{suffix}",
                            unit_id,
                            entry["hysys_name"],
                            entry["utility"],
                            "duties_kW",
                        )
                    )
            stages = unit.get("stages", {}).get("value")
            if isinstance(stages, int):
                has = any(
                    isinstance(several.get(s), Mapping)
                    for s in ("condenser", "reboiler")
                )
                columns[unit_id] = (stages, has)
        if isinstance(unit.get("beds"), list):
            beds[unit_id] = tuple(b["hysys_name"] for b in unit["beds"])
        if unit.get("type") == "compressor":
            spec = unit.get("specs", {}).get("efficiency", {})
            if spec.get("unit") == "%" and isinstance(spec.get("value"), (int, float)):
                efficiency[unit_id] = float(spec["value"]) / 100.0
    # In a validated spec only external feeds have a stream-level molar_flow.
    # Recycle estimates live in completion.tears, and a composition alone may
    # describe a draw. The price map cannot be the source of the feed list.
    external_feeds = {
        stream_id
        for stream_id, entry in streams.items()
        if isinstance(entry, Mapping) and entry.get("molar_flow") is not None
    }
    missing = sorted(external_feeds - feeds.keys())
    extra = sorted(feeds.keys() - external_feeds)
    if missing or extra:
        issues = [f"feed {stream_id} has no material id" for stream_id in missing]
        issues.extend(f"{stream_id} is not an external feed" for stream_id in extra)
        raise MetricsError(f"{_REFUSAL_PREFIX}: {', '.join(issues)}")
    feed_plans = []
    for stream_id, material in sorted(feeds.items()):
        entry = streams[stream_id]
        composition = entry.get("composition")
        if not isinstance(composition, Mapping) or not composition:
            raise MetricsError(f"feed {stream_id!r} has no composition in the manifest")
        names = tuple(sorted(composition))
        feed_plans.append(StreamPlan(stream_id, entry["hysys_name"], names, material))
    credited = None
    if credited_streams is not None:
        credited = tuple(
            StreamPlan(s, streams[s]["hysys_name"], tuple(components))
            for s in credited_streams
        )
    return EnginePlan(
        product=product,
        components=tuple(components),
        molecular_weights=dict(molecular_weights),
        energy_streams=tuple(energy),
        feeds=tuple(feed_plans),
        credited_streams=credited,
        units=unit_ids,
        beds=beds,
        columns=columns,
        compressor_efficiency=efficiency,
    )
