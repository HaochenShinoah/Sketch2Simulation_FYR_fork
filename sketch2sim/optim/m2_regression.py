"""The cs4 first-base vector, case-specific economics and measured E1/Run 3 comparison."""

from __future__ import annotations

import math

from . import gate, metrics, metrics_engine, opex, specification
from .m2_invocation import require

FEEDS = {"S1": "toluene", "S3": "hydrogen"}
CREDITS = {"S16", "S17", "S19"}


def finite(value):
    return (
        type(value) in (int, float) and math.isfinite(value) and value != gate.SENTINEL
    )


def _write(objects, name, member):
    matches = [w for w in objects[name]["writes"] if w["member"] == member]
    require(
        len(matches) == 1 and matches[0]["ok"] is True,
        f"missing measured read-back for {name}.{member}",
    )
    return matches[0]


def check_vector(base, phys, plan, marks):
    streams = base.match["snapshot"]["streams"]
    objects = base.record["objects"]
    for mark in marks:
        v = phys.variables.variable(mark["variable_id"])
        h = v.hysys_handle
        member = h.member.split()[0]
        if member == "Temperature":
            value, unit = streams[h.name]["T_C"], "C"
        elif member == "MolarFlow":
            ref = streams[plan.d0.streams["S1"]]["F_kgmole_h"]
            require(
                finite(ref)
                and ref > 0
                and specification.same_value(
                    ref, phys.reference_flows_kgmole_h.get(v.id)
                ),
                "unbound reference feed in kgmole/h",
            )
            value, unit = streams[h.name]["F_kgmole_h"] / ref, "mol/mol"
        elif member == "TubeLengthValue":
            entry = _write(objects, h.name, member)
            diameter = _write(objects, h.name, "TubeDiameterValue")["read_back"]
            length = base.match["snapshot"]["beds"][h.name]["L_m"]
            tubes = entry["tubes"]
            require(
                finite(diameter)
                and diameter > 0
                and finite(tubes)
                and tubes >= 1
                and tubes == int(tubes)
                and finite(length)
                and length > 0
                and specification.same_value(length, entry["read_back"]),
                f"invalid measured bed geometry for {h.name}",
            )
            area = math.pi / 4 * diameter**2 * tubes
            require(
                specification.same_value(phys.bed_areas_m2.get(v.id), area),
                f"wrong cross-section for {h.name}",
            )
            value, unit = length * area, "m3"
            require(
                specification.same_value(value, entry["volume"])
                and specification.same_value(
                    value, base.match["snapshot"]["beds"][h.name]["V_m3"]
                ),
                f"wrong measured volume for {h.name}",
            )
        elif member == "SplitsValue":
            write = _write(objects, h.name, member)
            products, back = write["products"], write["read_back"]
            target = plan.spec.units[mark["path"][1]].splits[mark["path"][3]].to
            require(
                h.index < len(products)
                and len(products) == len(back)
                and len(set(products)) == len(products)
                and products[h.index] == plan.d0.streams[target],
                "tee COM index does not select the marked branch",
            )
            value, unit = back[h.index], "-"
        elif member == "NumberOfTrays":
            value, unit = objects[plan.column]["reads"][member], "stages"
        elif member == "TopStagePressure":
            write = _write(objects, plan.column, member)
            value, unit = write["read_back"], "kPa"
            require(write["unit"] == unit, "wrong tray pressure read-back unit")
        elif member == "GoalValue":
            value, unit = (
                _write(objects, plan.column, h.spec + ".goal (read back)")["read_back"],
                "-",
            )
        else:
            raise ValueError(f"no measured cs4 base binding for {v.id}")
        require(
            finite(value)
            and v.unit == unit
            and specification.same_value(v.initial, value),
            f"initial value or unit of {v.id} differs from the accepted measurement ({value} {unit})",
        )
    constraints = phys.variables.as_json()["constraints"]
    for bed in plan.beds:
        hits = [
            c
            for c in constraints
            if c.get("type") == "upper_limit"
            and (c.get("read") or {}).get("name") == bed.outlet
            and c.get("kind") == "outcome"
            and c.get("class") == "measurable"
            and c["read"].get("member") == "Temperature"
            and c["read"].get("object") == "stream"
            and c["read"].get("unit") == "C"
            and c.get("limit", {}).get("unit") == "C"
            and c["limit"].get("value") == 655
        ]
        require(
            len(hits) == 1,
            f"missing decided hard 655 C outlet limit for {bed.hysys_name}",
        )


def check_economics(phys, settings, plan):
    require(
        dict(phys.feed_materials) == FEEDS
        and phys.credited_stream_ids is not None
        and len(phys.credited_stream_ids) == len(CREDITS)
        and set(phys.credited_stream_ids) == CREDITS,
        "cs4 requires priced S1 toluene, S3 whole hydrogen feed and fuel credit on S16/S17/S19",
    )
    run = settings["run"]
    require(
        plan.product == ("S15", "Benzene")
        and plan.gate_inputs.product.stream == plan.d0.streams["S15"]
        and plan.gate_inputs.product.component == "Benzene"
        and run["product_name"]["value"] == "Benzene"
        and plan.gate_inputs.pin is not None
        and plan.gate_inputs.pin.component == "Benzene"
        and run["purity_min"]["unit"] == "mol fraction"
        and run["purity_min"]["value"] == plan.gate_inputs.pin.value,
        "C0 target product or purity differs from the D1 S15/Benzene target and pin",
    )


def comparison(
    row,
    base,
    plan,
    energy_plan,
    reads,
    settings,
    search_settings,
    *,
    first_e1_point=None,
):
    """Observe both E1 and M1 in original units. Compare in ledger units to avoid roundoff from undoing scaling."""
    out = {
        "rows": {},
        "missing": [],
        "failed": [],
        "d1_differences": [],
        "complete": False,
        "basis": "unscaled reference-feed quantities; D1 comparison and historical P16-centred tightened band",
    }
    if any(entry["group"] == "costing_top_stage_T_C" for entry in reads):
        out["basis"] += (
            ". The column top-stage temperature is recorded in costing_top_stage_T_C and has no shared P16 reading."
        )
    out["solver_settings"] = {
        "e1_search": [[list(k), v] for k, v in sorted(search_settings.items())],
        "d1_recycles": {
            n: {
                member: _write(base.record["objects"], n, member)["read_back"]
                for member in (
                    *specification.SENSITIVITY_MEMBERS,
                    "MaximumIterationsValue",
                )
            }
            for n in plan.recycles
        },
    }
    if first_e1_point is not None:
        key = ("column_flowsheet", plan.column, "MaximumIterations")
        recovered = []
        for rung in (row.get("recovery") or {}).get("rungs", []):
            for index, step in enumerate(rung.get("steps", []), start=1):
                caps = step.get("column_caps") or {}
                if plan.column in caps:
                    recovered.append(
                        dict(rung=rung.get("rung"), step=index, value=caps[plan.column])
                    )
        out["solver_settings"]["column_cap"] = {
            "column": plan.column,
            "d1_observed": first_e1_point.d1_column_cap,
            "e1_search_requested": search_settings[key],
            "e1_reporting_requested": first_e1_point.reporting_settings[key],
            "e1_initial_observed": None,
            "e1_initial_status": "unmeasured",
            "e1_after_reset_observations": recovered,
        }
    out["reference_toluene_kgmole_h"] = base.match["snapshot"]["streams"][
        plan.d0.streams["S1"]
    ]["F_kgmole_h"]
    if (
        row["gate"]["status"] != "ok"
        or not finite(row["scale_factor"])
        or row["scale_factor"] <= 0
    ):
        out["missing"].append("first E1 gate or exact product scaling")
        return out
    scale, raw = row["scale_factor"], row["raw"]
    shared = {r["reading"]: r for r in base.match["readings"]}
    if not isinstance(raw, dict):
        out["missing"].append("scaled E1 raw record")
        return out
    full_study = metrics_engine.full_study_selected(settings)
    if full_study:
        binding = energy_plan.costing_binding
        engine = metrics_engine.MetricsEngine(settings=settings, plan=energy_plan)
        expected = {(e["group"], e["key"]): e for e in engine.read_plan()}
        expected.update(
            {
                ("bed_T_out_C", b.hysys_name): dict(
                    group="bed_T_out_C",
                    key=b.hysys_name,
                    object="stream",
                    name=b.outlet,
                    member="Temperature",
                    unit="C",
                    components=None,
                    **{"class": "intensive"},
                )
                for b in plan.beds
            }
        )
        require(
            len(reads) == len(expected)
            and all(expected.get((e["group"], e["key"])) == e for e in reads)
            and len({(e["group"], e["key"]) for e in reads}) == len(reads),
            "regression reads differ from the complete authenticated full-study plan",
        )
        out["additional_observations"] = []

    def record(key, measured, factor, unit):
        prior = shared.get(key)
        if not finite(measured) or prior is None:
            out["missing"].append(key)
            return
        limit = prior["tolerance"]
        distance = abs(measured - prior["oracle"] * factor)
        fits = distance <= limit * factor
        out["rows"][key] = dict(
            unit=unit,
            e1=measured / factor,
            d1=prior["d1"],
            oracle=prior["oracle"],
            tolerance=limit,
            e1_minus_d1=(measured - prior["d1"] * factor) / factor,
            e1_minus_oracle=(measured - prior["oracle"] * factor) / factor,
            within=fits,
        )
        if measured != prior["d1"] * factor:
            out["d1_differences"].append(key)
        if not fits:
            out["failed"].append(key)

    def additional(entry, phase, quantity, source):
        group, key = entry["group"], entry["key"]
        measured = raw.get(group, {}).get(key)
        native = raw.get("costing_reference", {}).get(group, {}).get(key)
        missing = (
            None
            if finite(measured)
            else raw.get("costing_read_issues", {})
            .get(group, {})
            .get(key, "no usable target observation")
        )
        out["additional_observations"].append(
            dict(
                group=group,
                stream=entry["name"],
                phase=phase,
                quantity=quantity,
                value=measured,
                reference_value=native,
                unit=entry["unit"],
                basis="target production; reference value scaled once"
                if entry["class"] == "extensive"
                else "intensive; unchanged from reference feed",
                source=source,
                missing_reason=missing,
            )
        )

    definitions = {
        **metrics_engine.READ_MEMBERS,
        **metrics_engine.costing_read_members(),
        "bed_T_out_C": ("stream", "Temperature", "C", "intensive"),
    }
    for entry in reads:
        group, name, key = entry["group"], entry["name"], entry["key"]
        require(group in definitions, f"unclassified regression read {group}.{key}")
        word, member, unit, scaling = definitions[group]
        # Historical public projections retained unit and scaling but could omit
        # object/member. The full study has already matched every field above.
        require(
            (
                entry.get("object", word),
                entry.get("member", member),
                entry["unit"],
                entry["class"],
            )
            == definitions[group],
            f"mismatched regression read {group}.{key}: expected {word}.{member}, {unit}, {scaling}",
        )
        factor = scale if entry["class"] == "extensive" else 1.0
        if group in ("duties_kW", "power_kW"):
            observation = "duty_kW:" + name
        elif group == "component_flows_kgmole_h":
            observation = f"stream:{name}:flow:{entry['components'][0]}"
        elif group == "bed_T_out_C":
            observation = "bed_exit_T_C:" + key
        elif group == "costing_stream_P_kPa":
            observation = f"stream:{name}:P_kPa"
        elif group == "costing_top_stage_T_C":
            if full_study:
                additional(
                    entry,
                    "column top stage",
                    "temperature",
                    "D0 column and D1 tray section; P2/P6 TopStageTemperature",
                )
            continue
        elif group in ("stream_T_C", "costing_stream_T_C"):
            observation = f"stream:{name}:T_C"
        elif group in metrics_engine.PHASE_READS:
            require(
                full_study, f"phase observation {group} requires its full-study binding"
            )
            definition = metrics_engine.PHASE_READS[group]
            port = next(
                p
                for roles in binding.study_ports.values()
                for p in roles.values()
                if p["stream"] == name and p["phase"] == definition.phase
            )
            if definition.reference is None:
                additional(
                    entry,
                    definition.phase,
                    definition.quantity,
                    f"{port['source']}; {definition.source}",
                )
                continue
            observation = f"stream:{name}:{definition.reference}"
        else:
            raise ValueError(f"no D1 quantity classification for {group}.{key}")
        record(observation, raw.get(group, {}).get(key), factor, entry["unit"])
    record(
        f"stream:{plan.gate_inputs.product.stream}:flow:Benzene",
        row["gate"]["hidden"].get("product_flow_kgmole_h"),
        1.0,
        "kgmole/h",
    )
    utilities = {s.key: s.utility for s in energy_plan.energy_streams}
    b = row.get("e2_breakdown") or {}
    if raw.get("utilities") != utilities:
        out["failed"].append("manifest load/utility mapping")
    parts = []
    for field, keys in (
        ("raw_material_cost_MUSD_y", set(FEEDS)),
        ("credit_MUSD_y", CREDITS),
        ("utility_cost_by_unit_MUSD_y", set(utilities)),
    ):
        amounts = b.get(field)
        if (
            not isinstance(amounts, dict)
            or set(amounts) != keys
            or not all(map(finite, amounts.values()))
        ):
            out["missing"].append(field)
        else:
            parts.append(amounts)
    observed = (row.get("metrics") or {}).get("opex_MUSD_y")
    expected_flow_keys = {
        f"{s.stream}/{c}"
        for s in (*energy_plan.feeds, *energy_plan.credited_streams)
        for c in s.components
    }
    flows = raw.get("component_flows_kgmole_h", {})
    if (
        len(parts) == 3
        and finite(observed)
        and all(finite(flows.get(k)) for k in expected_flow_keys)
    ):
        materials, credits, loads = parts
        priced_loads = []
        for stream in energy_plan.energy_streams:
            utility = metrics_engine.resolve_utility(
                stream.utility, settings["utilities"]
            )
            electric = metrics.utility_family(utility) == "electricity"
            group = "power_kW" if electric else "duties_kW"
            value = raw.get(group, {}).get(stream.key)
            if not finite(value):
                out["missing"].append(f"priced utility load {stream.key}")
            drive, gap = (
                metrics_engine._drive_efficiency(settings, stream)
                if electric
                else (None, None)
            )
            if gap is not None:
                out["missing"].append(gap)
            priced_loads.append(metrics.Load(stream.key, utility, value, drive))
        # Shared steam capacity and cooling capacity must see the entire manifest
        # load set. Rebind the nine measured powers/duties to their actual C0 rows.
        utility_rows = opex.read_rows(settings, [s.utility for s in priced_loads], ())
        rebuilt = opex.compute(
            utility_rows,
            priced_loads,
            feeds=(),
            credited=(),
            molecular_weights=plan.gate_inputs.molecular_weights,
        )
        out["utility_costs"] = {}
        for item in priced_loads:
            recomputed = rebuilt.utility_cost_by_unit_MUSD_y[item.key]
            out["utility_costs"][item.key] = {
                "utility": item.utility,
                "scaled_kW": item.kW,
                "drive_efficiency": item.drive_efficiency,
                "reported_MUSD_y": loads[item.key],
                "recomputed_MUSD_y": recomputed,
            }
            if not finite(recomputed) or loads[item.key] != recomputed:
                out["failed"].append(f"utility price attribution {item.key}")
        price_rows = opex.read_rows(
            settings,
            (),
            FEEDS.values(),
            credit_components=plan.gate_inputs.component_order,
        )
        for feed in energy_plan.feeds:
            component_flows = {c: flows[f"{feed.stream}/{c}"] for c in feed.components}
            mass = opex.stream_mass_kg_h(
                component_flows, plan.gate_inputs.molecular_weights
            )
            expected = (
                mass
                / 1000
                * price_rows.material_prices[feed.material]
                * price_rows.hours
                / 1e6
            )
            if materials[feed.stream] != expected:
                out["failed"].append(f"whole-feed price attribution {feed.stream}")
        for stream in energy_plan.credited_streams:
            component_flows = {
                c: flows[f"{stream.stream}/{c}"] for c in stream.components
            }
            expected = (
                opex.credit_GJ_h(component_flows, price_rows.heating_values)
                * price_rows.fuel_price
                * price_rows.hours
                / 1e6
            )
            if credits[stream.stream] != expected:
                out["failed"].append(f"fuel credit attribution {stream.stream}")
        calculated = math.fsum([*loads.values(), *materials.values()]) - math.fsum(
            credits.values()
        )
        if calculated != observed or not {"prices.hydrogen", "prices.toluene"} <= set(
            b.get("prices_used", ())
        ):
            out["failed"].append("attributed OpEx")
    else:
        out["missing"].append("finite OpEx")
    out["complete"] = bool(out["rows"]) and not out["missing"] and not out["failed"]
    return out
