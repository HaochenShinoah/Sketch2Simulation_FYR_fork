"""E2's engine: the callable E1 calls after the gate on every point whose stage 1 passed.

Session K, 2026-11-28, under ``orch_decisions_k_e2_part2.md`` (auto mode, for
Haochen's confirmation) and the call shape of ``orch_decisions_i_e1_2.md``,
point 1 (shape (A), as session I built it)::

    engine = MetricsEngine(settings=<frozen settings_resolved.json>, plan=<EnginePlan>)
    out = engine(results=<raw, scaled>, utilities=<the manifest's utility per key>,
                 settings=<frozen settings_resolved.json>)
    # out has exactly the keys metrics, e2_breakdown, prices_used and flags;
    # E1 fills derived with metrics.ledger_derived(...), which is None when CapEx
    # or OpEx is None.

- **Build** (before HYSYS): the plan's utilities are resolved to workbook rows
  (a row's name or its ``hysys_utility_tag``, point 6), and every setup error
  raises :class:`metrics.MetricsError`: a utility that is no row, a workbook
  where one row's name is another's tag, a refrigeration load (point 9), a feed
  with no material id (point 10), a unit the cost table lacks or a class the
  workbook lacks (point 15), a component list holding CO2 (point 12). The
  settings gaps are listed once, in :attr:`MetricsEngine.missing`; they never
  raise.
- **Call**: raises only for a broken contract: settings that are not the
  build's frozen settings, a ``utilities`` mapping other than the build's, a
  present read that is not a finite number. A read the row lacks makes the
  metrics that need it None and flagged; ``utilities=None`` takes the
  build-time table, flagged (point 3).
- **Reads** (point 4): E2 makes no COM call. :meth:`MetricsEngine.read_plan`
  hands the caller plain data, one entry per read, in the closed table
  :data:`READ_MEMBERS`: a RealVariable read through ``GetValue(<unit>)``, a
  *Value member only through the gate's ``VALUE_MEMBERS`` with its verified
  unit. The caller turns each entry into ``constraints.Read``.
- ``metrics`` holds exactly schemas 7's seven keys; ``flags`` maps a subject (a
  unit id, a raw key, a metric key, ``derived`` or ``plan``) to a sorted list of
  strings, ``{}`` when nothing is flagged.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from sketch2sim.optim import energy_co2e, metrics, opex, sizing
from sketch2sim.optim.metrics import Load, MetricsError

__all__ = [
    "CO2_COMPONENTS",
    "ENGINE_KEYS",
    "FLAG_DERIVED",
    "FLAG_PROCESS_CO2",
    "FLAG_PURGE_CO2",
    "FLAG_RECOVERY",
    "FLAG_UTILITIES_FROM_BUILD",
    "METRIC_KEYS",
    "READ_MEMBERS",
    "VERSION",
    "EnergyStreamPlan",
    "EnginePlan",
    "MetricsEngine",
    "StreamPlan",
    "plan_from_manifest",
    "resolve_utility",
]

VERSION = "e2-1"
"""The engine's identity, hashed by E1 into ``evaluator_inputs_sha256``; bumped by
hand when a code change can change a row (schemas 12)."""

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
(kgmole/s x 3600), all verified. The last two groups are a request to session I:
until E1 holds them, the areas and the raw-material masses are None, flagged."""

CO2_COMPONENTS: tuple[str, ...] = ("CO2", "Carbon dioxide", "CarbonDioxide")
"""Point 12: a case whose components include CO2 is refused at build, until a rule
and a ``process_vent`` row exist."""

FLAG_UTILITIES_FROM_BUILD = "utilities: none passed, the build-time table used"
FLAG_RECOVERY = "not defined: plan 7.3 defines no recovery"
FLAG_DERIVED = "not computed: {metric} null"
FLAG_PROCESS_CO2 = "process CO2: 0, no CO2 among the components"
FLAG_PURGE_CO2 = (
    "purge combustion CO2: not computed, kept out of co2e_kg_t (for Haochen's "
    "confirmation)"
)

_REFUSAL_PREFIX = "the engine cannot be built"


@dataclass(frozen=True)
class EnergyStreamPlan:
    """One energy stream: its raw key and group, its unit, HYSYS name and utility."""

    key: str
    unit: str
    hysys_name: str
    utility: str
    group: str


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


def resolve_utility(value: str, utilities: Mapping[str, Any]) -> str:
    """The workbook row a manifest utility names: the row of that name, or the one
    row whose ``hysys_utility_tag`` equals it (point 6). Anything else is refused."""
    if not isinstance(value, str) or not value:
        raise MetricsError(f"a utility must be a non-empty string, got {value!r}")
    if value in utilities:
        return value
    tagged = [
        name
        for name, row in utilities.items()
        if isinstance(row, Mapping) and row.get("hysys_utility_tag") == value
    ]
    if len(tagged) == 1:
        return tagged[0]
    raise MetricsError(
        f"{value!r} is neither a utility row nor one row's hysys_utility_tag; the "
        f"rows are {', '.join(sorted(utilities))}"
    )


def _check_names_and_tags(utilities: Mapping[str, Any]) -> None:
    tags = {
        row.get("hysys_utility_tag"): name
        for name, row in utilities.items()
        if isinstance(row, Mapping) and row.get("hysys_utility_tag")
    }
    for tag, owner in tags.items():
        if tag in utilities and tag != owner:
            raise MetricsError(
                f"{_REFUSAL_PREFIX}: the row {tag!r} is also the hysys_utility_tag of "
                f"{owner!r}, so a utility value could name two rows"
            )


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


class MetricsEngine:
    """E2 for one base case: built once from the frozen settings and the plan."""

    version: str = VERSION

    def __init__(
        self,
        *,
        settings: Mapping[str, Any],
        plan: EnginePlan,
        cost_table: Mapping[
            str, tuple[sizing.CostSpec, ...] | str
        ] = sizing.CS4_COST_TABLE,
    ) -> None:
        self._digest = _frozen_digest(settings)
        if not isinstance(plan, EnginePlan):
            raise MetricsError(f"plan must be an EnginePlan, got {plan!r}")
        utilities = settings.get("utilities")
        if not isinstance(utilities, Mapping):
            raise MetricsError(f"{_REFUSAL_PREFIX}: the settings have no utilities")
        _check_names_and_tags(utilities)
        holding_co2 = sorted(set(plan.components) & set(CO2_COMPONENTS))
        if holding_co2:
            raise MetricsError(
                f"{_REFUSAL_PREFIX}: the components hold {holding_co2}; process CO2 "
                "needs a rule and a process_vent row first"
            )
        keys = [s.key for s in plan.energy_streams]
        if len(set(keys)) != len(keys):
            raise MetricsError(f"{_REFUSAL_PREFIX}: two energy streams share a key")
        self._resolved: dict[str, str] = {}
        for stream in plan.energy_streams:
            if stream.group not in ("duties_kW", "power_kW"):
                raise MetricsError(f"{stream.key}: group must be duties_kW or power_kW")
            try:
                row = resolve_utility(stream.utility, utilities)
            except MetricsError as exc:
                raise MetricsError(f"{_REFUSAL_PREFIX}: {stream.key}: {exc}") from exc
            family = metrics.utility_family(row)
            if family == "refrigeration":
                raise MetricsError(
                    f"{_REFUSAL_PREFIX}: {stream.key} uses Refrigeration, whose COP "
                    "needs a hot-side temperature that no row gives (the cold side is "
                    "the row's supply_T_C)"
                )
            if (family == "electricity") != (stream.group == "power_kW"):
                raise MetricsError(
                    f"{_REFUSAL_PREFIX}: {stream.key}: an Electricity load must be read "
                    "into power_kW, and only it"
                )
            self._resolved[stream.key] = row
        for feed in plan.feeds:
            if not feed.material:
                raise MetricsError(
                    f"{_REFUSAL_PREFIX}: feed {feed.stream} has no material id"
                )
        absent = sorted(set(plan.units) - set(cost_table))
        if absent:
            raise MetricsError(f"{_REFUSAL_PREFIX}: the cost table lacks {absent}")
        classes = [
            spec.equipment_class
            for unit in plan.units
            for spec in (
                cost_table[unit] if not isinstance(cost_table[unit], str) else ()
            )
        ]
        try:
            gaps = sizing.class_gaps(settings, classes)
        except MetricsError as exc:
            raise MetricsError(f"{_REFUSAL_PREFIX}: {exc}") from exc
        for name, weight in plan.molecular_weights.items():
            metrics.positive(f"molecular weight of {name}", weight)
        self._plan = plan
        self._cost_table = {u: cost_table[u] for u in plan.units}
        self._utilities = {s.key: s.utility for s in plan.energy_streams}
        rows_used = sorted(set(self._resolved.values()))
        credit_components = sorted(
            {c for s in (plan.credited_streams or ()) for c in s.components}
        )
        self._energy_rows = energy_co2e.read_rows(settings, rows_used)
        self._opex_rows = opex.read_rows(
            settings,
            rows_used,
            [f.material for f in plan.feeds],
            credit_components=credit_components,
        )
        missing = {*self._energy_rows.missing, *self._opex_rows.missing, *gaps}
        if plan.credited_streams is None:
            missing.add(opex.MISSING_CREDITED_STREAMS)
        self._missing = tuple(sorted(missing))

    @property
    def missing(self) -> tuple[str, ...]:
        """Every settings or plan gap found at build, by its path; none raises."""
        return self._missing

    def read_plan(self) -> tuple[dict[str, Any], ...]:
        """Plain data for the caller's ``raw_reads``, one entry per read (point 4)."""
        entries: list[dict[str, Any]] = []

        def add(group: str, key: str, name: str, components: list[str] | None) -> None:
            word, member, unit, cls = READ_MEMBERS[group]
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
        names = sorted(
            {n for ends in sizing.CS4_EXCHANGER_STREAMS.values() if ends for n in ends}
        )
        for name in names:
            add("stream_T_C", name, name, None)
        for stream in (*self._plan.feeds, *(self._plan.credited_streams or ())):
            for component in stream.components:
                add(
                    "component_flows_kgmole_h",
                    f"{stream.stream}/{component}",
                    stream.hysys_name,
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
        self, flows: Mapping[str, Any] | None, stream: StreamPlan
    ) -> dict[str, float] | None:
        if flows is None:
            return None
        out = {}
        for component in stream.components:
            key = f"{stream.stream}/{component}"
            if key not in flows:
                return None
            out[component] = self._number("component_flows_kgmole_h", key, flows[key])
        return out

    def __call__(
        self,
        *,
        results: Mapping[str, Any],
        utilities: Mapping[str, str] | None,
        settings: Mapping[str, Any],
    ) -> dict[str, Any]:
        if _frozen_digest(settings) != self._digest:
            raise MetricsError(
                "the settings are not the frozen settings the engine was built with"
            )
        if not isinstance(results, Mapping):
            raise MetricsError(f"results must be a mapping, got {results!r}")
        flags: dict[str, list[str]] = {}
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
            loads.append(Load(stream.key, self._resolved[stream.key], value))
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
        flows = groups["component_flows_kgmole_h"]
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
        beds_raw = self._group(results, "bed_volumes_m3")
        beds = (
            None
            if beds_raw is None
            else {k: self._number("bed_volumes_m3", k, v) for k, v in beds_raw.items()}
        )
        energy = energy_co2e.compute(
            self._energy_rows, loads, product_kg_h=product_kg_h
        )
        feeds = [
            opex.Feed(f.stream, f.material, self._flows(flows, f))
            for f in self._plan.feeds
        ]
        credited = (
            None
            if self._plan.credited_streams is None
            else [
                opex.Credited(c.stream, self._flows(flows, c))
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
        items, sizes, size_flags = sizing.size_items(
            settings,
            self._cost_table,
            duties_kW=duties,
            powers_kW=powers,
            utilities=self._resolved,
            stream_T_C=temperatures,
            bed_volumes_m3=beds,
            beds=self._plan.beds,
            compressor_efficiency=self._plan.compressor_efficiency,
            columns=self._plan.columns,
        )
        capex_MUSD, capex_by_unit, capex_missing = sizing.capex_or_missing(
            settings, items
        )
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
        flags.setdefault("co2e_kg_t", []).extend((FLAG_PROCESS_CO2, FLAG_PURGE_CO2))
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
                "purge_combustion": None,
            },
            "prices_used": list(cost.prices_used),
        }
        out = {
            "metrics": out_metrics,
            "e2_breakdown": breakdown,
            "prices_used": list(cost.prices_used),
            "flags": {k: sorted(set(v)) for k, v in sorted(flags.items()) if v},
        }
        return _json(out)


# ---------------------------------------------------------------------------
# A plan from the hand-written manifest (plain JSON; no import of spec_manifest)
# ---------------------------------------------------------------------------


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

    ``feeds`` maps a feed stream's manifest id to its material id (cs4: S1 to
    ``toluene``, S3 to ``hydrogen``); ``credited_streams`` lists the streams
    credited at the fuel price, or None while Haochen has not named them (H2).
    The components of a feed are those of its manifest composition; a credited
    stream's are all of ``components``.
    """
    units = manifest.get("units")
    streams = manifest.get("streams")
    if not isinstance(units, Mapping) or not isinstance(streams, Mapping):
        raise MetricsError("the manifest must hold units and streams")
    energy: list[EnergyStreamPlan] = []
    beds: dict[str, tuple[str, ...]] = {}
    columns: dict[str, tuple[int, bool]] = {}
    efficiency: dict[str, float] = {}
    for unit_id, unit in units.items():
        single = unit.get("energy_stream")
        if isinstance(single, Mapping):
            group = (
                "power_kW" if single.get("utility") == "Electricity" else "duties_kW"
            )
            energy.append(
                EnergyStreamPlan(
                    unit_id, unit_id, single["hysys_name"], single["utility"], group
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
    feed_plans = []
    for stream_id, material in sorted(feeds.items()):
        entry = streams.get(stream_id)
        if not isinstance(entry, Mapping):
            raise MetricsError(f"the manifest has no stream {stream_id!r}")
        composition = entry.get("composition")
        if not isinstance(composition, Mapping) or not composition:
            raise MetricsError(f"feed {stream_id!r} has no composition in the manifest")
        names = tuple(composition)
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
        units=tuple(units),
        beds=beds,
        columns=columns,
        compressor_efficiency=efficiency,
    )
