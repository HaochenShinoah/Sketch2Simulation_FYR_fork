"""Economic uncertainty of a frozen W9 comparison. All inputs are reporting data."""

from __future__ import annotations

import hashlib
import itertools
import json
import math
import re
from collections.abc import Mapping
from fractions import Fraction

from sketch2sim.optim.economics import crf
from sketch2sim.optim.metrics import _tac
from sketch2sim.optim.pareto_delivery import achievement_choices
from sketch2sim.optim.pareto_verification import PROCESS_OBJECTIVES
from sketch2sim.optim.settings.loader import canonical_json

CAPEX, OPEX, EMISSIONS = PROCESS_OBJECTIVES
TAC = "tac_MUSD_y"
UNITS = {CAPEX: "MUSD", OPEX: "MUSD/y", EMISSIONS: "kg CO2e/t", TAC: "MUSD/y"}
PERIODS = ("nominal", "alternative")


def _sha(body):
    return hashlib.sha256(body).hexdigest()


def _digest(data):
    return _sha(canonical_json(data))


def _number(value):
    try:
        return type(value) in (int, float) and math.isfinite(value)
    except OverflowError:
        return False


def _bounds(values, *, point=False):
    if (
        not isinstance(values, (list, tuple))
        or len(values) != 2
        or not all(_number(v) for v in values)
        or values[0] > values[1]
        or point
        and values[0] != values[1]
    ):
        raise ValueError("invalid or missing uncertainty bounds")
    return tuple(values)


def _pin(value):
    return (
        isinstance(value, str)
        and len(value) == 64
        and all(c in "0123456789abcdef" for c in value)
    )


def _required_text(value):
    return isinstance(value, str) and bool(value.strip())


def _unique(values):
    return list(dict.fromkeys(values))


def _without_duplicate_keys(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"duplicate uncertainty field {key}")
        obj[key] = value
    return obj


def materiality_basis(report, variant):
    """Bind a study to one actual report generation, without including derived views."""
    return _digest(
        {
            "search_id": report["search_id"],
            "cohort": report["cohort"],
            "frame": report["frame"],
            "estimate_basis": report.get("estimate_basis"),
            "register_sha256": _digest(report["custody"]["register"]),
            "variant": variant["key"],
            "cells": [
                {
                    **c,
                    "attempts": [
                        {k: v for k, v in a.items() if k != "file"}
                        for a in c["attempts"]
                    ],
                }
                for c in variant["cells"]
            ],
        }
    )


def _testability(register, variant, observed):
    # Physical omissions in the approved register are distinct from a merely
    # absent receipt. A changed statement must be interpreted on its own terms.
    from sketch2sim.optim.scenario_evidence import _absent, scenario_variants

    definition = next(
        (v for v in scenario_variants(register) if v["key"] == variant["key"]), None
    )
    if definition is None or any(variant.get(k) != v for k, v in definition.items()):
        return {
            "status": "unassessed",
            "reason": "variant does not match the supplied register",
        }
    if observed:
        return {
            "status": "testable",
            "reason": "the reconstructed report contains a compatible observed assessment",
        }
    if not definition["recognized"]:
        return {"status": "unassessed", "reason": _absent(definition)}
    if definition["entry_id"] in {
        "design_alternative:T-101:condenser_temperature",
        "design_alternative:R-101:reactor_type",
    }:
        return {"status": "not_testable", "reason": _absent(definition)}
    return {
        "status": "testable",
        "reason": "the registered variant has an identified assessment procedure",
    }


def _estimate_gaps(report):
    estimate = report.get("estimate_basis")
    if not isinstance(estimate, Mapping):
        estimate = {}
    low_high = estimate.get("accuracy_bounds")
    if not isinstance(low_high, Mapping):
        low_high = {}
    band = (
        estimate.get("lower_pct", low_high.get("lower_pct")),
        estimate.get("upper_pct", low_high.get("upper_pct")),
    )
    required = {
        "estimate class": estimate.get("estimate_class", estimate.get("class")),
        "estimate scope": estimate.get("scope"),
        "estimate source": estimate.get("source", estimate.get("citation")),
        "estimate evidence": estimate.get("evidence"),
        "cost basis": estimate.get("cost_basis"),
        "calendar basis": estimate.get("calendar_basis"),
        "estimate maturity": estimate.get("maturity"),
    }
    missing = [name for name, value in required.items() if not _required_text(value)]
    if estimate.get("status") != "verified":
        missing.append("verified estimate for the applicable scope")
    if not all(_number(v) for v in band) or not band[0] <= 0 <= band[1]:
        missing.append("estimate accuracy band (%)")
    if (
        "class" in estimate
        and estimate.get("estimate_class", estimate["class"]) != estimate["class"]
        or any(
            k in estimate and k in low_high and estimate[k] != low_high[k]
            for k in ("lower_pct", "upper_pct")
        )
    ):
        missing.append("consistent class and estimate-band aliases")
    application = estimate.get("applicability") or {}
    attrs = ("scope", "cost_basis", "calendar_basis", "maturity")
    if not isinstance(application, Mapping) or (
        application.get("search_id") != report.get("search_id")
        or application.get("register_sha256") != _digest(report["custody"]["register"])
        or application.get("currency") != "USD"
        or type(application.get("cost_year")) is not int
        or application.get("cost_scope") != "capital"
        or not _required_text(application.get("source"))
        or any(application.get(k) != estimate.get(k) for k in attrs)
        or any(
            estimate[k] != application.get(k)
            for k in (
                "currency",
                "cost_year",
                "search_id",
                "register_sha256",
                "cost_scope",
            )
            if k in estimate
        )
    ):
        missing.append(
            "source-backed estimate applicability to the current search, register, USD capital costs, calendar and maturity"
        )
    else:
        # When the quoted basis names its units or year, it must agree with its typed provenance.
        terms = " ".join(
            estimate[k]
            for k in ("cost_basis", "calendar_basis")
            if _required_text(estimate.get(k))
        )
        currencies = set(
            re.findall(r"\b(?:USD|GBP|EUR|CAD|AUD|CNY|JPY|CHF|INR)\b", terms)
        )
        years = {int(s) for s in re.findall(r"\b(?:19|20)\d{2}\b", terms)}
        if currencies - {"USD"} or years - {application["cost_year"]}:
            missing.append(
                "cost and calendar basis consistent with the sourced currency and year, or a verified conversion"
            )
    return missing


def _load_study(report, variant, raw, expected):
    if raw is None:
        raise ValueError("independently inventoried paired uncertainty study")
    if not isinstance(raw, bytes) or not _pin(expected) or _sha(raw) != expected:
        raise ValueError("study bytes matching an independent SHA-256 inventory")
    study = json.loads(raw, object_pairs_hook=_without_duplicate_keys)
    if study["basis_sha256"] != materiality_basis(report, variant):
        raise ValueError(
            "study for the current variant, evidence, estimate, cohort and frame"
        )
    domain = study["domain"]
    kind = domain.get("kind")
    if kind not in ("finite_exhaustive", "certified_cover"):
        raise ValueError(
            "exhaustive joint settings or a certified cover of the supported range"
        )
    names = domain["settings"]
    if (
        not isinstance(names, list)
        or not names
        or any(not _required_text(n) for n in names)
        or len(set(names)) != len(names)
        or set(names) != set(study["responses"])
        or study["reference"] not in names
        or not all(
            _required_text(domain.get(k)) for k in ("source", "coverage", "pairing")
        )
        or study.get("units") != UNITS
    ):
        raise ValueError(
            "source, coverage, pairing, units or complete joint-setting roster"
        )
    inputs = domain["inputs"]
    if not isinstance(inputs, dict) or not inputs:
        raise ValueError("sourced common and design-specific uncertainty inputs")
    ids = {p["eval_id"] for p in report["cohort"]}
    for name, item in inputs.items():
        scope = item.get("scope")
        if (
            not _required_text(name)
            or not _required_text(item.get("source"))
            or not _required_text(item.get("unit"))
            or scope not in ("common", "design_specific")
        ):
            raise ValueError("named uncertainty input with source, units and scope")
        if scope == "design_specific":
            subjects = item.get("eval_ids")
            if (
                not isinstance(subjects, list)
                or not subjects
                or any(type(i) is not int or i not in ids for i in subjects)
                or len(subjects) != len(set(subjects))
            ):
                raise ValueError("design-specific uncertainty input subjects")
        _bounds(item["bounds"])
    for name in names:
        response = study["responses"][name]
        if not _required_text(response.get("source")) or set(
            response["input_ranges"]
        ) != set(inputs):
            raise ValueError(f"source and coupled inputs for joint setting {name}")
        for key, item in inputs.items():
            low, high = _bounds(
                response["input_ranges"][key], point=kind == "finite_exhaustive"
            )
            if low < item["bounds"][0] or high > item["bounds"][1]:
                raise ValueError(f"{name} is outside the declared range of {key}")
        for side in PERIODS:
            if not isinstance(response[side], dict) or set(response[side]) - {
                str(i) for i in ids
            }:
                raise ValueError(f"{name} names unknown {side} subjects")
    return study


def _subjects(report, variant):
    """Check published source witnesses before qualifying a subject economically."""
    from sketch2sim.optim.scenario_evidence import (
        _historical_native,
        _historical_tray,
        _verified_source,
    )

    nominal = {p["eval_id"]: p for p in report["custody"]["verified_population"]}
    cells = {c["eval_id"]: c for c in variant["cells"]}
    cohort = {c["eval_id"]: c for c in report["cohort"]}
    if (
        len(cohort) != len(report["cohort"])
        or len(cells) != len(variant["cells"])
        or cells.keys() != cohort.keys()
    ):
        raise ValueError("scenario cells must cover the selected unique evaluation IDs")
    errors, factors = {}, {}
    custody = report["custody"]
    for idx, selected in cohort.items():
        try:
            point = nominal[idx]
            cell = cells[idx]
            sources = [
                r
                for r in custody["verify_rows"]
                if r.get("verifies") == idx
                and r.get("base_case_id") == point["base_case_id"]
            ]
            if len(sources) != 1:
                raise ValueError("one authenticated nominal verification row")
            row = sources[0]
            verified = _verified_source(point, row, selected["case_sha256"])
            if (
                selected["point_content_sha256"] != _digest(point)
                or selected["verify_row_sha256"] != _digest(row)
                or not _pin(selected["point_file_sha256"])
                or custody["verified_files"].get(f"pareto/point_{idx}.json")
                != selected["point_file_sha256"]
                or custody["verified_files"].get(f"pareto/point_{idx}.hsc")
                != selected["case_sha256"]
                or selected["nominal"]
                != {
                    **{k: point["metrics_verified"].get(k) for k in PROCESS_OBJECTIVES},
                    TAC: (point.get("derived") or {}).get(TAC),
                }
            ):
                raise ValueError("matching nominal point, case and verified metrics")
            terms = (point.get("derived") or {}).get("annualization") or {}
            rate, life, year = (
                terms.get("interest_rate"),
                terms.get("n_life"),
                terms.get("cost_year"),
            )
            if (
                _number(rate)
                and rate > -1
                and _number(life)
                and life > 0
                and type(year) is int
                and year > 0
            ):
                factor = crf(rate, life)
                if _number(factor) and factor > 0 and factor == terms.get("crf"):
                    factors[idx] = (rate, life, factor, year)
            if cell["outcome"] not in ("feasible", "infeasible") or not cell.get(
                "comparison_eligible"
            ):
                raise ValueError(
                    "compatible observed alternative feasibility and metrics"
                )
            matches = [
                a
                for a in cell["attempts"]
                if a["attempt"] == cell["attempt"] and a["outcome"] == cell["outcome"]
            ]
            if len(matches) != 1:
                raise ValueError("unambiguous alternative assessment")
            ref = matches[0]
            env = custody["attempt_documents"][ref["sha256"]]
            observed = original = env["assessment"]
            if (
                original.get("evidence_version") in (3, 4, 5, 6)
                and variant["route"] == "HYSYS"
            ):
                observed = _historical_native(
                    original, variant, verified, row, report["search_id"]
                )
            elif variant["route"] == "E2":
                observed = _historical_tray(original, row)
            if (
                _sha(canonical_json(env) + b"\n") != ref["sha256"]
                or _digest(original) != env["sha256"]
                or env["sha256"] != ref["assessment_sha256"]
                or observed["identity"]
                != {
                    "search_id": report["search_id"],
                    "variant_key": variant["key"],
                    "verified": verified,
                }
                or observed["source"].get("binding") != verified
                or observed["values"] != cell["values"]
                or observed["outcome"] != cell["outcome"]
                or observed["at_limit"] != cell["at_limit"]
                or cell["comparison_basis_sha256"]
                != _digest(
                    [
                        observed["source"]["model_version"],
                        observed["source"]["pins"]["comparison_basis"],
                    ]
                )
            ):
                raise ValueError(
                    "alternative observations and basis bound to the selected source"
                )

        except (ValueError, KeyError, TypeError, ArithmeticError) as exc:
            errors[idx] = f"evaluation {idx}: {exc}"
    return cohort, cells, errors, factors


def _overlap(first, second):
    return all(a <= d and c <= b for (a, b), (c, d) in zip(first, second, strict=True))


def _covers(target, boxes, axis=0):
    """Closed axis-aligned boxes. Sweep each slab and keep boxes spanning that slab."""
    if not boxes:
        return False
    if axis == len(target):
        return True
    lo, hi = target[axis]
    cuts = sorted({lo, hi} | {v for box in boxes for v in box[axis] if lo < v < hi})
    slabs = zip(cuts, cuts[1:]) if lo != hi else ((lo, hi),)
    return all(
        _covers(
            target,
            [box for box in boxes if box[axis][0] <= a and b <= box[axis][1]],
            axis + 1,
        )
        for a, b in slabs
    )


def _coverage(study):
    domain = study["domain"]
    inputs = domain["inputs"]
    axes = tuple(inputs)
    support = domain.get("support") or {}
    relation = support.get("relation")
    if support.get("kind") != domain["kind"]:
        raise ValueError(
            "separately sourced finite or continuous support consistent with the response kind"
        )
    if relation not in ("independent", "coupled") or not _required_text(
        support.get("source")
    ):
        raise ValueError(
            "a separately sourced joint support identifying dependence or independence"
        )
    boxes = [
        tuple(_bounds(r["input_ranges"][k]) for k in axes)
        for r in study["responses"].values()
    ]
    target = tuple(_bounds(inputs[k]["bounds"]) for k in axes)
    for n, k in enumerate(axes):
        if (min(b[n][0] for b in boxes), max(b[n][1] for b in boxes)) != target[n]:
            raise ValueError(f"joint settings omit the declared extremes of {k}")
    if domain["kind"] == "finite_exhaustive":
        vectors = {tuple(lo for lo, _ in b) for b in boxes}
        if len(vectors) != len(boxes):
            raise ValueError("duplicate finite response settings")
        if relation == "coupled":
            allowed = support.get("joint_values")
            if (
                not isinstance(allowed, list)
                or not allowed
                or any(
                    set(row) != set(axes) or not all(_number(row[k]) for k in axes)
                    for row in allowed
                )
            ):
                raise ValueError("sourced complete coupled joint-value roster")
            distinct = {tuple(row[k] for k in axes) for row in allowed}
            complete = len(allowed) == len(distinct) and distinct == vectors
        else:
            values = support.get("values")
            if (
                not isinstance(values, Mapping)
                or set(values) != set(axes)
                or any(
                    not isinstance(values[k], list)
                    or not values[k]
                    or not all(_number(v) for v in values[k])
                    or len(set(values[k])) != len(values[k])
                    for k in axes
                )
            ):
                raise ValueError(
                    "declared finite values of every independent joint input"
                )
            complete = len(vectors) == math.prod(len(values[k]) for k in axes) and all(
                all(v in values[k] for k, v in zip(axes, row, strict=True))
                for row in vectors
            )
        if not complete:
            raise ValueError(
                "reported settings omit or add an admissible joint input combination"
            )
    else:
        if relation == "independent":
            declared = [target]
        else:
            roster = support.get("joint_boxes")
            if (
                not isinstance(roster, list)
                or not roster
                or any(set(r) != set(axes) for r in roster)
            ):
                raise ValueError("separately sourced continuous joint support boxes")
            declared = [tuple(_bounds(r[k]) for k in axes) for r in roster]
        if not all(_covers(b, boxes) for b in declared) or not all(
            _covers(b, declared) for b in boxes
        ):
            raise ValueError(
                "certified response boxes must cover exactly the supported joint range"
            )


def _consistent_envelopes(study, values, axes, label):
    responses = study["responses"]
    for a, b in itertools.combinations(values, 2):
        inputs_a = [responses[a]["input_ranges"][k] for k in axes]
        inputs_b = [responses[b]["input_ranges"][k] for k in axes]
        if _overlap(inputs_a, inputs_b) and not _overlap([values[a]], [values[b]]):
            raise ValueError(
                f"{label}: conflicting responses on overlapping applicable inputs in {a} and {b}"
            )


def _applicable_inputs(domain, inputs, idx):
    return {
        k
        for k in inputs
        if domain[k]["scope"] == "common" or idx in domain[k]["eval_ids"]
    }


def _metric_bounds(study, subject, side, idx, metric):
    """Require the independently evidenced reference condition to contain the measured value."""
    if not _number(subject.get(metric)):
        return None
    values = {}
    required_inputs = None
    for name, response in study["responses"].items():
        source = response.get("metric_sources", {}).get(metric, {})
        if not _required_text(source.get("source")):
            return None
        inputs = source.get("inputs")
        domain = study["domain"]["inputs"]
        if (
            not isinstance(inputs, list)
            or any(k not in domain for k in inputs)
            or not inputs
            and not _required_text(source.get("invariance_evidence"))
        ):
            return None
        effective = _applicable_inputs(domain, inputs, idx)
        if required_inputs is not None and required_inputs != effective:
            raise ValueError(
                f"scope of {side} {metric} inputs changes between settings for evaluation {idx}"
            )
        required_inputs = effective
        row = response[side].get(str(idx), {})
        if metric not in row:
            return None
        values[name] = _bounds(
            row[metric], point=study["domain"]["kind"] == "finite_exhaustive"
        )
        if metric == CAPEX and values[name][0] <= 0:
            raise ValueError(f"nonpositive capital cost in {name} for evaluation {idx}")
    _consistent_envelopes(
        study, values, sorted(required_inputs), f"{side} evaluation {idx} {metric}"
    )
    lo, hi = values[study["reference"]]
    if not lo <= subject[metric] <= hi:
        raise ValueError(
            f"reference condition disagrees with {side} evaluation {idx}, {metric}"
        )
    return values


def _cost_bounds(table, observed, factors, idx):
    if idx not in factors or not _number(observed.get(TAC)):
        return None
    cap, op = table[CAPEX], table[OPEX]
    if not cap or not op:
        return None
    factor = factors[idx][2]
    if _tac(factor, observed[CAPEX], observed[OPEX]) != observed[TAC]:
        return None
    return {
        name: _bounds(
            [_tac(factor, c, o) for c, o in zip(bounds, op[name], strict=True)]
        )
        for name, bounds in cap.items()
    }


def _modeled_class_inputs(subjects, cohort, parameters, low, high):
    """Identify the class draws even when two named percentages are coupled."""
    names = set()
    for side in PERIODS:
        rows = subjects.get(side)
        if not isinstance(rows, Mapping):
            continue
        for idx in cohort:
            row = rows.get(str(idx))
            if not isinstance(row, Mapping) or row.get("method") != "included":
                continue
            term = row.get("input")
            param = parameters.get(term) if isinstance(term, str) else None
            if (
                param
                and param["unit"] == "%"
                and param["bounds"] == [low, high]
                and (param["scope"] == "common" or idx in param["eval_ids"])
            ):
                names.add(term)
    return names


def _capital_exposure(report, variant, study, cohort, cells, tables):
    """Account for the applicable estimate band, separately from the economic scenarios."""
    offsets = {s: {} for s in PERIODS}
    problems = {}
    estimate = report.get("estimate_basis")
    if not isinstance(estimate, Mapping):
        estimate = {}
    band = estimate.get("accuracy_bounds") or {}
    if not isinstance(band, Mapping):
        band = {}
    low = estimate.get("lower_pct", band.get("lower_pct"))
    high = estimate.get("upper_pct", band.get("upper_pct"))
    evidence = study.get("capital_exposure")
    subjects = evidence.get("subjects") if isinstance(evidence, Mapping) else None
    class_inputs = (
        _modeled_class_inputs(subjects, cohort, study["domain"]["inputs"], low, high)
        if isinstance(subjects, Mapping)
        else set()
    )
    for idx, point in cohort.items():
        for side in PERIODS:
            if side == "alternative" and cells[idx]["outcome"] == "infeasible":
                offsets[side][idx] = (None, 0.0, 0.0)
                continue
            try:
                if not _number(low) or not _number(high) or not low <= 0 <= high:
                    raise ValueError("applicable capital accuracy band")
                if low == high == 0:
                    offsets[side][idx] = (None, 0.0, 0.0)
                    continue
                if (
                    not isinstance(evidence, Mapping)
                    or not _required_text(evidence.get("source"))
                    or evidence.get("estimate_sha256") != _digest(estimate)
                ):
                    raise ValueError(
                        "source tying the estimate band to the candidate's capital exposure"
                    )
                row = evidence["subjects"][side][str(idx)]
                value = (
                    point["nominal"] if side == "nominal" else cells[idx]["values"]
                )[CAPEX]
                if (
                    not _number(value)
                    or value <= 0
                    or not _number(row.get("basis_MUSD"))
                    or row["basis_MUSD"] != value
                    or not _required_text(row.get("source"))
                ):
                    raise ValueError(
                        "source-backed capital exposure matching the observed estimate"
                    )
                method = row["method"]
                cap = tables[side][idx][CAPEX]
                if method == "common_additive":
                    component = row.get("component")
                    if (
                        not _required_text(component)
                        or not _number(row.get("residual_MUSD"))
                        or row["residual_MUSD"] != 0
                        or not cap
                        or any(v != (value, value) for v in cap.values())
                    ):
                        raise ValueError(
                            "identified common capital exposure with no unaccounted design-specific residual"
                        )
                    offsets[side][idx] = (
                        component,
                        value * (low / 100),
                        value * (high / 100),
                    )
                    continue
                if method == "excluded":
                    exemptions = estimate.get("exclusions") or []
                    if not any(
                        x.get("case_sha256") == point["case_sha256"]
                        and x.get("period") == side
                        and (
                            side == "nominal"
                            or x.get("variant_key") == variant["key"]
                            and any(
                                a["attempt"] == cells[idx]["attempt"]
                                and a["assessment_sha256"] == x.get("assessment_sha256")
                                for a in cells[idx]["attempts"]
                            )
                        )
                        and x.get("source") == row["source"]
                        and x.get("basis_MUSD") == value
                        and _required_text(x.get("reason"))
                        for x in exemptions
                    ):
                        raise ValueError(
                            "estimate-source exemption for this candidate, period and capital amount"
                        )
                elif method == "included":
                    domain = study["domain"]
                    term = row["input"]
                    parameter = domain["inputs"][term]
                    if (
                        parameter["unit"] != "%"
                        or parameter["bounds"] != [low, high]
                        or parameter["scope"] == "design_specific"
                        and idx not in parameter["eval_ids"]
                        or not cap
                    ):
                        raise ValueError(
                            "modeled applicable input covering the complete capital band"
                        )
                    if domain["kind"] == "finite_exhaustive":
                        allowed = estimate.get("admissible_class_percentages")
                        actual = sorted(
                            {
                                r["input_ranges"][term][0]
                                for r in study["responses"].values()
                            }
                        )
                        if (
                            not isinstance(allowed, list)
                            or not all(_number(x) for x in allowed)
                            or sorted(allowed) != actual
                        ):
                            raise ValueError(
                                "proof that the class factors themselves have exhaustive finite support"
                            )
                    zeros = row["baseline_by_setting_MUSD"]
                    if set(zeros) != set(cap) or zeros[study["reference"]] != value:
                        raise ValueError(
                            "independent zero-class base for every joint setting"
                        )
                    for name, response in study["responses"].items():
                        base = zeros[name]
                        source = response["metric_sources"][CAPEX]
                        if (
                            term not in source["inputs"]
                            or not _number(base)
                            or base <= 0
                        ):
                            raise ValueError(
                                "capital response actually propagating the declared class input"
                            )
                        a, b = response["input_ranges"][term]
                        if name == study["reference"] and not a <= 0 <= b:
                            raise ValueError(
                                "observed reference condition contains the zero class adjustment"
                            )
                        if cap[name][0] > base * (1 + a / 100) or cap[name][
                            1
                        ] < base * (1 + b / 100):
                            raise ValueError(
                                "capital response understates the applicable class exposure"
                            )
                    reference = study["responses"][study["reference"]]
                    inputs = reference["metric_sources"][CAPEX]["inputs"]
                    baseline_axes = (
                        _applicable_inputs(domain["inputs"], inputs, idx) - class_inputs
                    )
                    _consistent_envelopes(
                        study,
                        {name: (base, base) for name, base in zeros.items()},
                        sorted(baseline_axes),
                        "zero-class base",
                    )
                else:
                    raise ValueError(
                        "supported propagation, shared exposure or estimate-source exemption"
                    )
                offsets[side][idx] = (None, 0.0, 0.0)
            except (
                ValueError,
                KeyError,
                TypeError,
                AttributeError,
                ArithmeticError,
            ) as exc:
                problems[idx] = f"{side} evaluation {idx} capital exposure: {exc}"
    return offsets, problems


def _capital_gap_offsets(first, second):
    key_a, lo_a, hi_a = first
    key_b, lo_b, hi_b = second
    if key_a is not None and key_a == key_b:
        # Same signed percentage on both components, including unequal exposed amounts.
        return min(lo_a - lo_b, hi_a - hi_b), max(lo_a - lo_b, hi_a - hi_b)
    return lo_a - hi_b, hi_a - lo_b


def _with_capital_range(tables, offsets, factors):
    """Absolute ranges matter to minimax even if a shared capital term cancels in TAC gaps."""
    widened = {s: {} for s in PERIODS}
    for side in PERIODS:
        for idx, values in tables[side].items():
            copy = dict(values)
            _, lo, hi = offsets[side].get(idx, (None, 0.0, 0.0))
            if lo or hi:
                for metric, multiplier in (
                    (CAPEX, 1.0),
                    (TAC, factors.get(idx, (0, 0, 0))[2]),
                ):
                    if copy.get(metric):
                        copy[metric] = {
                            k: (a + multiplier * lo, b + multiplier * hi)
                            for k, (a, b) in copy[metric].items()
                        }
            widened[side][idx] = copy
    return widened


def _score_intervals(tables, ids, name, frame):
    """Use F1 for point comparisons and its exact multiplied-score convention for bounds."""
    weights, ideal, nadir = (frame[k] for k in ("weights", "ideal", "nadir"))
    if (
        any(
            not _number(x[k])
            for x in (weights, ideal, nadir)
            for k in PROCESS_OBJECTIVES
        )
        or any(weights[k] < 0 or ideal[k] > nadir[k] for k in PROCESS_OBJECTIVES)
        or not any(weights.values())
    ):
        raise ValueError("valid measured nominal frame and workbook weights")
    scales = {k: nadir[k] - ideal[k] for k in PROCESS_OBJECTIVES if weights[k] > 0}
    if any(not tables[i][k] for i in ids for k in scales):
        return None, None
    for key, width in scales.items():
        if not width:
            values = {v for i in ids for v in tables[i][key][name]}
            if len(values) > 1:
                return None, None
    coords = [
        {
            i: [
                (tables[i][k][name][end] - ideal[k]) / scales[k]
                if scales.get(k)
                else 0.0
                for k in PROCESS_OBJECTIVES
            ]
            for i in ids
        }
        for end in (0, 1)
    ]
    if any(
        not _number(v) for dataset in coords for row in dataset.values() for v in row
    ):
        return None, None
    if coords[0] == coords[1]:
        winners = achievement_choices(coords[0], weights)["recommended_ids"]
        return winners, winners
    scores = [
        {
            i: max(
                Fraction(float(v)) * Fraction(float(weights[k]))
                for k, v in zip(PROCESS_OBJECTIVES, row, strict=True)
                if weights[k] > 0
            )
            for i, row in points.items()
        }
        for points in coords
    ]
    return _possible({i: (scores[0][i], scores[1][i]) for i in ids})


def _possible(scores):
    upper = min(hi for _, hi in scores.values())
    possible = sorted(i for i, (lo, _) in scores.items() if lo <= upper)
    unique_value = {v for i in possible for v in scores[i]}
    exact = possible if len(possible) == 1 or len(unique_value) == 1 else None
    return possible, exact


def _region_gaps(study, pair, metric, side, first, second, observed):
    result = {}
    for name, entry in study["responses"].items():
        al, ah = first[name]
        bl, bh = second[name]
        lo, hi = _bounds((al - bh, ah - bl))
        # A source-backed paired bound can be narrower than differencing two
        # marginal ranges, for instance when a tariff moves both estimates together.
        records = []
        for record in entry.get("paired_bounds", []):
            order = record.get("pair")
            if (
                order not in (list(pair), list(reversed(pair)))
                or record.get("metric") != metric
            ):
                continue
            if record.get("unit") != UNITS[metric] or not _required_text(
                record.get("source")
            ):
                raise ValueError("units and paired uncertainty source")
            left, right = _bounds(record[side])
            records.append((left, right) if order == list(pair) else (-right, -left))
        if len(set(records)) > 1:
            raise ValueError(
                f"conflicting signed {metric} pair bounds for {pair} in {name}"
            )
        if records:
            left, right = records[0]
            lo, hi = max(left, lo), min(right, hi)
            if lo > hi:
                raise ValueError(
                    f"paired {metric} bounds conflict with source values in {name}"
                )
        if name == study["reference"] and not lo <= observed <= hi:
            raise ValueError(
                f"paired reference bound excludes the observed {side} {metric} gap"
            )
        result[name] = lo, hi
    metrics = (CAPEX, OPEX) if metric == TAC else (metric,)
    inputs = study["domain"]["inputs"]
    axes = {
        k
        for entry in study["responses"].values()
        for m in metrics
        for k in entry["metric_sources"][m]["inputs"]
        if inputs[k]["scope"] == "common"
        or any(i in inputs[k]["eval_ids"] for i in pair)
    }
    _consistent_envelopes(study, result, sorted(axes), f"{side} pair {pair} {metric}")
    return result


def _pairs(
    cohort,
    cells,
    tables,
    study,
    missing,
    problems,
    estimate_missing,
    calendar_errors,
    factors,
    offsets,
    capital_errors,
    metric_errors,
):
    values = {
        "nominal": {i: item["nominal"] for i, item in cohort.items()},
        "alternative": {i: item["values"] for i, item in cells.items()},
    }
    result = []
    for a, b in itertools.combinations(sorted(cohort), 2):
        for metric, unit in UNITS.items():
            reasons = list(missing)
            if metric != EMISSIONS:
                reasons.extend(estimate_missing)
                reasons.extend(
                    calendar_errors[i] for i in (a, b) if i in calendar_errors
                )
            if metric == TAC and (a not in factors or factors.get(a) != factors.get(b)):
                reasons.append(
                    "matching verified interest, life, cost year and recovery factor for this pair"
                )
            reasons.extend(problems[i] for i in (a, b) if i in problems)
            if metric in (CAPEX, TAC):
                reasons.extend(capital_errors[i] for i in (a, b) if i in capital_errors)
            used = (CAPEX, OPEX, TAC) if metric == TAC else (metric,)
            reasons.extend(
                metric_errors[i, k]
                for i in (a, b)
                for k in used
                if (i, k) in metric_errors
            )
            observed, interval = {}, dict.fromkeys(PERIODS)
            regional = {s: {} for s in PERIODS}
            conflicting = False
            for side in PERIODS:
                av, bv = (values[side][i].get(metric) for i in (a, b))
                usable = all(_number(v) for v in (av, bv)) and (
                    side == "nominal"
                    or all(
                        cells[i]["outcome"] == "feasible"
                        and cells[i].get("comparison_eligible")
                        for i in (a, b)
                    )
                )
                gap = av - bv if usable else None
                observed[side] = gap if _number(gap) else None
                if observed[side] is None:
                    reasons.append(
                        f"comparable {side} {metric} for evaluations {a}, {b}"
                    )
            if not reasons:
                for side in PERIODS:
                    first, second = (tables[side][i][metric] for i in (a, b))
                    if not first or not second:
                        reasons.append(
                            f"sourced {side} {metric} response over the complete joint range for {a}, {b}"
                        )
                        continue
                    try:
                        local = _region_gaps(
                            study, (a, b), metric, side, first, second, observed[side]
                        )
                        lo = hi = 0.0
                        if metric in (CAPEX, TAC):
                            lo, hi = _capital_gap_offsets(
                                offsets[side][a], offsets[side][b]
                            )
                            scale = factors[a][2] if metric == TAC else 1.0
                            lo, hi = lo * scale, hi * scale
                        regional[side] = {
                            name: list(_bounds((left + lo, right + hi)))
                            for name, (left, right) in local.items()
                        }
                        interval[side] = [
                            min(v[0] for v in regional[side].values()),
                            max(v[1] for v in regional[side].values()),
                        ]
                    except (ValueError, TypeError, KeyError, AttributeError) as exc:
                        reasons.append(str(exc))
                        conflicting = True
            status = "unresolved"
            if not reasons:
                nl, nh = interval["nominal"]
                vl, vh = interval["alternative"]
                if nh < 0 < vl or vh < 0 < nl:
                    status = "robust_reversal"
                elif (
                    nh < 0 and vh < 0 or nl > 0 and vl > 0 or not all(observed.values())
                ):
                    status = "no_robust_reversal"
                else:
                    reasons.append(
                        "joint ranges do not establish both strict orderings"
                    )
            result.append(
                {
                    "pair": [a, b],
                    "metric": metric,
                    "unit": unit,
                    "observed": observed,
                    "interval": interval,
                    "interval_by_setting": regional,
                    "conflicting_evidence": conflicting,
                    "status": status,
                    "missing": _unique(reasons),
                }
            )
    return result


def _bounded_winners(scores, gap_records, side, metric, name):
    """A winning set must weakly beat every other subject in the same joint region."""
    gaps = {}
    for a, b in itertools.combinations(sorted(scores), 2):
        low = scores[a][0] - scores[b][1]
        high = scores[a][1] - scores[b][0]
        if (a, b) in gap_records:
            supported = gap_records[a, b][side][name]
            low, high = max(low, supported[0]), min(high, supported[1])
        if low > high:
            raise ValueError(
                f"paired {metric} evidence contradicts this setting for {a}, {b}"
            )
        gaps[a, b] = low, high
        gaps[b, a] = -high, -low
    possible = [a for a in scores if all(gaps[a, b][0] <= 0 for b in scores if b != a)]
    if not possible:
        raise ValueError(
            f"no consistent minimum for {metric} under the supplied paired bounds"
        )
    tied = all(gaps[a, b] == (0, 0) for a, b in itertools.combinations(possible, 2))
    ahead = all(
        gaps[a, b][1] < 0 for a in possible for b in scores if b not in possible
    )
    return sorted(possible), sorted(possible) if tied and ahead else None


def _nominal_anchors(mode, frame, cohort):
    if mode == "tac":
        costs = {i: row["nominal"].get(TAC) for i, row in cohort.items()}
        if not all(_number(v) for v in costs.values()):
            return None
        return sorted(i for i, v in costs.items() if v == min(costs.values()))
    tables = {
        i: {
            k: {"observed": (v, v)} if _number(v) else None
            for k, v in row["nominal"].items()
        }
        for i, row in cohort.items()
    }
    _, exact = _score_intervals(tables, sorted(cohort), "observed", frame)
    return exact


def _selection(mode, frame, cohort, cells, study, tables, missing, errors, gap_records):
    ids = sorted(cells)
    reasons = list(missing)
    reason_ids = set(ids if reasons else ())
    for idx, reason in errors.items():
        reason_ids.add(idx)
        reasons.append(reason)
    sets = {side: set() for side in PERIODS}
    plausible = {side: set() for side in PERIODS}
    transitions, per_setting = set(), []
    if not reasons:
        anchors = _nominal_anchors(mode, frame, cohort)
        reported = frame["recommended" if mode == "recommended" else "tac_minimal"]
        if anchors is None or sorted(reported) != anchors:
            reasons.append(
                f"nominal {mode} anchors disagree with the observed candidates and fixed frame"
            )
            reason_ids.update(ids)
    if not reasons:
        for name in study["domain"]["settings"]:
            winners = {}
            for side in PERIODS:
                eligible = [
                    i
                    for i in ids
                    if side == "nominal" or cells[i]["outcome"] == "feasible"
                ]
                candidates, exact = None, None
                if not eligible:
                    reasons.append(f"{name}: no feasible {side} candidate")
                else:
                    metric = TAC
                    if mode == "recommended":
                        candidates, exact = _score_intervals(
                            tables[side], eligible, name, frame
                        )
                        active = [
                            k for k in PROCESS_OBJECTIVES if frame["weights"][k] > 0
                        ]
                        metric = (
                            active[0]
                            if len(active) == 1
                            and frame["nadir"][active[0]] > frame["ideal"][active[0]]
                            else None
                        )
                    if (
                        exact is None
                        and metric
                        and all(tables[side][i][metric] for i in eligible)
                    ):
                        try:
                            candidates, exact = _bounded_winners(
                                {i: tables[side][i][metric][name] for i in eligible},
                                gap_records[metric],
                                side,
                                metric,
                                name,
                            )
                        except ValueError as exc:
                            reasons.append(str(exc))
                possible = eligible if candidates is None else candidates
                plausible[side].update(possible)
                if exact is None:
                    reason_ids.update(possible)
                    reasons.append(
                        f"{name}: incomplete {side} {mode} comparison or an unresolved winner or tie"
                    )
                else:
                    sets[side].add(tuple(exact))
                    winners[side] = set(exact)
            if len(winners) == 2:
                entering = winners["alternative"] - winners["nominal"]
                leaving = winners["nominal"] - winners["alternative"]
                transitions.add((tuple(sorted(entering)), tuple(sorted(leaving))))
                per_setting.append(
                    {"setting": name, **{s: sorted(winners[s]) for s in PERIODS}}
                )
    else:
        for side in PERIODS:
            plausible[side].update(
                i
                for i in ids
                if side == "nominal" or cells[i]["outcome"] != "infeasible"
            )
    status, entering, leaving = "unresolved", (), ()
    if not reasons and len(transitions) == 1:
        entering, leaving = next(iter(transitions))
        status = "robust_change" if entering or leaving else "robust_unchanged"
    elif len(transitions) > 1:
        reasons.append(
            "the designs entering or leaving the winning set vary across supported joint settings"
        )
        reason_ids.update(
            i for change in transitions for group in change for i in group
        )
    lost = [i for i in ids if cells[i]["outcome"] == "infeasible"]
    change_basis = "economic"
    if status == "robust_change" and set(leaving).intersection(lost):
        change_basis = "feasibility"
        status = "unresolved"
        reasons.append(
            "loss of physical feasibility explains a change in the winning set; economic materiality is unresolved"
        )
        reason_ids.update(lost)
    return {
        "change_basis": change_basis,
        "status": status,
        "plausible_ids": {s: sorted(v) for s, v in plausible.items()},
        "winner_sets": {
            s: [list(v) for v in sorted(groups)] for s, groups in sets.items()
        },
        "entering_ids": list(entering),
        "leaving_ids": list(leaving),
        "missing": _unique(reasons),
        "affected_ids": sorted(reason_ids),
        "by_setting": per_setting,
        "lost_feasibility_ids": lost,
    }


def variant_materiality(
    report, variant, *, study_bytes=None, expected_study_sha256=None
):
    """Compare nominal and alternative selections on the same sourced uncertainties.

    Supply a freshly reconstructed scenario_report and one of its variants.
    Positive claims require the original economic study bytes and their SHA-256
    from a separate trusted inventory. A digest read from the submitted study
    cannot establish that authority. W9 rechecks the archived witnesses and the
    installed evidence-reader identity without invoking the process model.
    """
    cohort, cells, errors, factors = _subjects(report, variant)
    observed = any(i not in errors for i in cells)
    physical = _testability(report["custody"]["register"], variant, observed)
    missing, study = [], None
    try:
        study = _load_study(report, variant, study_bytes, expected_study_sha256)
        _coverage(study)
    except (ValueError, TypeError, KeyError, AttributeError, ArithmeticError) as exc:
        missing.append(str(exc))
        study = None
    if physical["status"] != "testable":
        missing.append(physical["reason"])
    estimate_missing = _estimate_gaps(report)
    estimate = report.get("estimate_basis")
    application = (
        estimate.get("applicability") if isinstance(estimate, Mapping) else None
    )
    year = application.get("cost_year") if isinstance(application, Mapping) else None
    calendar_errors = {}
    if type(year) is int:
        for row in report["custody"]["verified_population"]:
            idx = row["eval_id"]
            actual = ((row.get("derived") or {}).get("annualization") or {}).get(
                "cost_year"
            )
            if idx in cohort and (type(actual) is not int or actual != year):
                calendar_errors[idx] = (
                    f"evaluation {idx} cost year matching the estimate, or a verified conversion"
                )
    factors_equal = (
        bool(factors) and len(set(factors.values())) == 1 and set(factors) == set(cells)
    )
    factor_issue = (
        None
        if factors_equal
        else "shared verified interest rate, life, cost year and capital recovery factor"
    )
    tables = {s: {} for s in PERIODS}
    if not cohort:
        missing.append("nominal verified candidates")
    metric_errors = {}
    if study and not missing:
        for i, item in cohort.items():
            for side, measured in (
                ("nominal", item["nominal"]),
                ("alternative", cells[i]["values"]),
            ):
                metrics = {}
                for k in PROCESS_OBJECTIVES:
                    try:
                        metrics[k] = _metric_bounds(study, measured, side, i, k)
                    except (
                        ValueError,
                        KeyError,
                        TypeError,
                        AttributeError,
                        ArithmeticError,
                    ) as exc:
                        metric_errors[i, k] = f"{side} evaluation {i}, {k}: {exc}"
                        metrics[k] = None
                try:
                    metrics[TAC] = _cost_bounds(metrics, measured, factors, i)
                except (ValueError, KeyError, TypeError, ArithmeticError) as exc:
                    metric_errors[i, TAC] = f"{side} evaluation {i}, {TAC}: {exc}"
                    metrics[TAC] = None
                tables[side][i] = metrics
    offsets, capital_errors = (
        _capital_exposure(report, variant, study, cohort, cells, tables)
        if study and not missing
        else ({s: {} for s in PERIODS}, {})
    )
    pair_list = _pairs(
        cohort,
        cells,
        tables,
        study,
        missing,
        errors,
        estimate_missing,
        calendar_errors,
        factors,
        offsets,
        capital_errors,
        metric_errors,
    )
    gap_records = {
        k: {
            tuple(row["pair"]): row["interval_by_setting"]
            for row in pair_list
            if row["metric"] == k
            and not row["conflicting_evidence"]
            and all(row["interval"].values())
        }
        for k in UNITS
    }
    tables = _with_capital_range(tables, offsets, factors)
    selections = {}
    for mode in ("recommended", "tac"):
        required = [*missing, *estimate_missing]
        if mode == "tac" and factor_issue:
            required.append(factor_issue)
        relevant = (
            {CAPEX, OPEX, TAC}
            if mode == "tac"
            else {
                k
                for k in PROCESS_OBJECTIVES
                if isinstance(report["frame"].get("weights"), Mapping)
                and report["frame"]["weights"].get(k, 0) > 0
            }
        )
        claim_errors = dict(errors)
        if {CAPEX, OPEX, TAC} & relevant:
            for idx, reason in calendar_errors.items():
                claim_errors[idx] = ", ".join(
                    filter(None, [claim_errors.get(idx), reason])
                )
        for (idx, metric), reason in metric_errors.items():
            if metric in relevant:
                claim_errors[idx] = ", ".join(
                    filter(None, [claim_errors.get(idx), reason])
                )
        if CAPEX in relevant:
            for idx, reason in capital_errors.items():
                claim_errors[idx] = ", ".join(
                    filter(None, [claim_errors.get(idx), reason])
                )
        for pair in pair_list:
            if pair["metric"] in relevant and pair["conflicting_evidence"]:
                required.extend(pair["missing"])
        result = _selection(
            mode,
            report["frame"],
            cohort,
            cells,
            study,
            tables,
            required,
            claim_errors,
            gap_records,
        )
        if physical["status"] == "not_testable":
            result["status"] = "not_testable"
        selections[mode] = result
    return {
        "testability": physical,
        "pairs": pair_list,
        "selections": selections,
        "study_sha256": expected_study_sha256 if study else None,
        "evidence": {
            "basis_sha256": study["basis_sha256"],
            "reference": study["reference"],
            "domain": study["domain"],
            "capital_exposure": study.get("capital_exposure"),
            "settings": {
                name: {
                    "source": r["source"],
                    "input_ranges": r["input_ranges"],
                    "metric_sources": r.get("metric_sources", {}),
                    "paired_bounds": r.get("paired_bounds", []),
                }
                for name, r in study["responses"].items()
            },
        }
        if study
        else None,
    }
