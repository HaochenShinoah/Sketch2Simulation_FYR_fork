"""F2's offline report from the cold-verified nominal front and frozen search evidence."""

from __future__ import annotations

import csv
import hashlib
import html
import io
import itertools
import json
import math
import os
import re
import shutil
import stat
import tempfile
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from sketch2sim.optim.design_basis import (
    _finite_float,
    _finite_int,
    _no_constant,
    _pairs,
    parse_design_basis,
)
from sketch2sim.optim.engine.hypervolume import hypervolume
from sketch2sim.optim.engine.record import SearchRecord, read_json
from sketch2sim.optim.engine.reference import measured_feasible, objective_value
from sketch2sim.optim.evaluator import LEDGER_NAME, SEARCH_ORIGINS, Ledger, converged
from sketch2sim.optim.pareto_delivery import FrontDelivery
from sketch2sim.optim.pareto_verification import (
    PRESENTATION_METRICS as METRICS,
)
from sketch2sim.optim.pareto_verification import (
    PROCESS_OBJECTIVES as OBJECTIVES,
)
from sketch2sim.optim.pareto_verification import (
    VerificationResult,
)
from sketch2sim.optim.register import parse_register
from sketch2sim.optim.run_folder import RunFolder, RunFolderError
from sketch2sim.optim.search_evidence import ordinary_path, verified_invocation_settings

LABELS = dict(
    zip(
        METRICS,
        (
            "CapEx (MUSD)",
            "OpEx (MUSD/y)",
            "CO₂e (kg/t product)",
            "Energy (GJ/t product)",
            "Product purity (mole fraction)",
        ),
        strict=True,
    )
)
PLOT = "plots/fronts.html"


class ReportError(ValueError):
    """The supplied evidence cannot be joined or published as one report."""


@dataclass(frozen=True)
class ReportFiles:
    report: Path
    basis_sheet: Path
    hv_history: Path
    plot: Path
    renderer: str


class ReportSourcesUnavailable(ReportError):
    """The named physical inputs cannot be established for this search."""

    def __init__(self, issues, *, binding=None, anchors=None, producer_sha256=None):
        self.issues = tuple(issues)
        # Only an authenticated context with missing file evidence supplies these
        # fields. A scenario consumer can compare an independently proved register
        # against the actual producer digest before using its own scoped inventory.
        self.binding = binding
        self.anchors = anchors
        self.producer_sha256 = dict(producer_sha256 or {})
        super().__init__(" ".join(self.issues))


@dataclass(frozen=True)
class ReportSources:
    """A bound set of physical inputs, carried between investigation and publication."""

    binding: dict
    documents: dict
    anchors: dict
    observed_paths: dict
    unpinned_root: bool
    w9_register: tuple[Path, str | None] | None = None

    @property
    def design_basis(self):
        return json.loads(self.documents["design_basis.json"]["text"])

    @property
    def register(self):
        return json.loads(self.documents["modelling_register.json"]["text"])

    @property
    def register_origin(self):
        """The producing register's raw file identity, including an unavailable legacy path."""
        doc = self.documents["modelling_register.json"]
        return {"path": doc.get("origin_path"), "sha256": doc["sha256"]}


@dataclass(frozen=True)
class ReportStatus:
    status: str
    front_sha256: str | None
    report_front_sha256: str | None
    detail: str


def _mapping(value):
    if isinstance(value, Mapping):
        return value
    if hasattr(value, "as_json"):
        return value.as_json()
    if hasattr(value, "model_dump"):
        return value.model_dump(mode="json", by_alias=True, exclude_none=True)
    raise ReportError("expected a stored JSON object or its parsed model")


def _plain(v):
    return json.loads(json.dumps(v, allow_nan=False))


def _num(v):
    return v.get("value") if isinstance(v, Mapping) else v


def _number(v):
    return isinstance(v, (float, int)) and not isinstance(v, bool) and math.isfinite(v)


def _show(v):
    if v is None:
        return "unavailable"
    if isinstance(v, bool):
        return "yes" if v else "no"
    if isinstance(v, float):
        return format(v, ".12g")
    if isinstance(v, Mapping):
        return ", ".join(f"{k} = {_show(x)}" for k, x in v.items()) or "none"
    if isinstance(v, (tuple, list)):
        return ", ".join(_show(x) for x in v) or "none"
    return str(v)


def _full_study_selected(settings: Any) -> bool:
    """Whether the settings select a study's workbook, by the rule that a costing module
    outside the chain registers (``metrics.registered_costing``, amendment 19, 19.3, D2 and
    D3): this module imports no strict cost module, and a chain process registers no rule,
    so its workbook selects no study."""
    from sketch2sim.optim import metrics

    registered = (getattr(metrics, "registered_costing", None) or (lambda: None))()
    rule = registered.get("full_study_selected") if isinstance(registered, Mapping) else None
    return bool(rule(settings)) if callable(rule) else False


def _cell(v):
    text = html.escape(" ".join(_show(v).split()), quote=False)
    for char in ("\\", "|", "[", "]", "*", "\x60", "_"):
        text = text.replace(char, "\\" + char)
    return text


def _table(columns, rows, empty="No observation is available."):
    def row(items):
        return "| " + " | ".join(_cell(v) for v in items) + " |"

    values = [row(items) for items in rows]
    return (
        "\n".join([row(columns), row(["---"] * len(columns)), *values])
        if values
        else empty
    )


def _section(title, *blocks):
    return "\n\n".join([f"## {title}", *(b for b in blocks if b)])


def _kv(mapping):
    if isinstance(mapping, Mapping):
        return _table(["Field", "Recorded value"], mapping.items(), "None recorded.")
    if isinstance(mapping, (tuple, list)):
        return _table(["Record", "Value"], enumerate(mapping, 1), "None recorded.")
    return _cell(mapping)


def _relation(a, b):
    if a == b:
        return "equal"
    if all(x <= y for x, y in zip(a, b, strict=True)):
        return "left"
    if all(x >= y for x, y in zip(a, b, strict=True)):
        return "right"
    return "incomparable"


def design_diagnostics(rows: Sequence[Mapping], base_case_id: str) -> dict:
    """Correlations and the five-to-three dominance relation on the same measured cohort."""
    import numpy as np
    from scipy.stats import rankdata

    cohort, ids, counts = [], [], Counter()
    for row in rows:
        if row.get("base_case_id") != base_case_id or row.get("origin") not in (
            "screening",
            "init",
        ):
            continue
        counts["eligible_origins"] += 1
        if not converged(row):
            counts["stage1_failed"] += 1
            continue
        values = tuple(objective_value(row, k) for k in METRICS)
        invalid_purity = values[-1] is not None and not 0 <= values[-1] <= 1
        missing = None in values
        counts["invalid_purity"] += int(invalid_purity)
        counts["missing_metric"] += int(missing)
        if invalid_purity and missing:
            counts["overlap"] += 1
        if invalid_purity or missing:
            continue
        cohort.append(values)
        ids.append(row["eval_id"])
    ranks = [rankdata(column, method="average") for column in zip(*cohort)]
    correlations = {}
    for i, j in itertools.combinations(range(len(METRICS)), 2):
        defined = len(cohort) > 1 and np.ptp(ranks[i]) and np.ptp(ranks[j])
        correlations[METRICS[i], METRICS[j]] = (
            float(np.corrcoef(ranks[i], ranks[j])[0, 1]) if defined else None
        )
    ties = Counter()
    for a, b in itertools.combinations(cohort, 2):
        full = _relation((*a[:-1], -a[-1]), (*b[:-1], -b[-1]))
        small = _relation(a[:3], b[:3])
        if {full, small} == {"left", "right"}:
            raise ReportError(
                "opposite directions under a subset of the same objectives"
            )
        ties[full, small] += 1
    return {"ids": ids, "counts": counts, "spearman": correlations, "relations": ties}


def _hv_history(rows, base, reference, required):
    values = (reference or {}).get("values")
    vector = None
    if values is not None:
        if set(values) != set(OBJECTIVES) or not all(
            _number(v) for v in values.values()
        ):
            raise ReportError(
                "frozen process reference requires three finite objectives"
            )
        vector = [values[k] for k in OBJECTIVES]
    handle = io.StringIO(newline="")
    csv_out = csv.writer(handle, lineterminator="\n")
    csv_out.writerow(("paid_search_rows", "eval_id", "origin", "hypervolume"))
    archive = []
    volume, step = 0.0, 0
    for row in rows:
        if row["base_case_id"] != base or row["origin"] not in SEARCH_ORIGINS:
            continue
        step += 1
        point = tuple(objective_value(row, k) for k in OBJECTIVES)
        if (
            vector is not None
            and measured_feasible(row, required)
            and None not in point
        ):
            inside = all(x < r for x, r in zip(point, vector, strict=True))
            if inside and not any(
                _relation(p, point) in ("equal", "left") for p in archive
            ):
                archive = [p for p in archive if _relation(point, p) != "left"]
                archive.append(point)
                volume = hypervolume(archive, vector)
        csv_out.writerow(
            (step, row["eval_id"], row["origin"], volume if vector is not None else "")
        )
    return handle.getvalue()


def _text_sources(data, path):
    if isinstance(data, Mapping):
        for k, v in data.items():
            yield from _text_sources(v, f"{path}.{k}")
    elif isinstance(data, (list, tuple)):
        for i, v in enumerate(data):
            yield from _text_sources(v, f"{path}[{i}]")
    elif isinstance(data, str) and "restated" in data.casefold():
        yield path, data


def _bounds(point, variables, screening):
    for var in variables.get("variables", ()):
        k = var["id"]
        value = point.get("x", {}).get(k)
        if not _number(value):
            continue
        for edge in ("lower", "upper"):
            if value == var.get(edge):
                effect = (
                    screening.get("variables", {}).get(k, {}).get("one_signed") is True
                )
                yield [
                    point["eval_id"],
                    k,
                    value,
                    var.get("unit"),
                    edge,
                    var.get("provenance"),
                    "no modelled penalty opposes it" if effect else "",
                ]
    for k in point.get("at_limit", ()):
        target = next((c for c in variables.get("constraints", ()) if c["id"] == k), {})
        yield [
            point["eval_id"],
            k,
            point.get("slacks_verified", {}).get(k),
            (target.get("slack_scale") or {}).get("unit") or target.get("unit"),
            "outcome limit (signed slack)",
            (target.get("limit") or {}).get("note")
            or target.get("provenance")
            or target.get("source")
            or target.get("note")
            or target.get("limit"),
            "",
        ]


def _estimate_section(estimate):
    """Display supplementary estimate evidence without assigning an official class."""
    basis = _mapping(estimate) if estimate else {}
    bounds = basis.get("accuracy_bounds") or {}
    if not isinstance(bounds, Mapping):
        bounds = {}
    low = basis.get("lower_pct", bounds.get("lower_pct"))
    high = basis.get("upper_pct", bounds.get("upper_pct"))
    method = basis.get("method")
    category = basis.get("estimate_class", basis.get("class"))
    scope = basis.get("scope")
    source = basis.get("source", basis.get("citation"))
    evidence = basis.get("evidence")
    status = basis.get("status")
    complete = bool(
        category
        and scope
        and source
        and evidence
        and _number(low)
        and _number(high)
        and low <= 0 <= high
    )
    verified_class_band = (
        complete and isinstance(status, str) and status.strip().casefold() == "verified"
    )
    context = (
        "The supplied record marks this estimate class and interval verified for the stated scope."
        if verified_class_band
        else "The applicable estimate class and its accuracy band have not been established."
    )
    rows = [
        ("Cost-estimation method", method),
        ("Estimate class", category),
        ("Lower accuracy bound (%)", low),
        ("Upper accuracy bound (%)", high),
        ("Applicable cost and design scope", scope),
        ("Cost basis", basis.get("cost_basis")),
        ("Calendar basis", basis.get("calendar_basis")),
        ("Estimate maturity", basis.get("maturity")),
        ("Source", source),
        ("Evidence", evidence),
        ("Recorded status", status),
    ]
    extra = {
        key: value
        for key, value in basis.items()
        if key
        not in {
            "method",
            "estimate_class",
            "class",
            "scope",
            "source",
            "citation",
            "evidence",
            "accuracy_bounds",
            "cost_basis",
            "calendar_basis",
            "maturity",
            "status",
            "lower_pct",
            "upper_pct",
        }
    }
    if extra:
        rows.append(("Supplementary supplied values", extra))
    return (
        context
        + "\n\n"
        + _table(["Estimate item", "Reported evidence"], rows)
        + (
            "\n\nAn estimate-class interval describes absolute cost. Resolving a difference between designs "
            "also requires evidence for shared and design-specific uncertainty. "
            + (
                "The scenario conclusions identify which pairs and plausible choices the joint evidence supports."
                if verified_class_band
                else "Economic materiality remains unresolved until the applicable project estimate class and band are supported."
            )
        )
    )


def format_basis(
    *,
    design_basis,
    register,
    variables,
    settings,
    screening,
    recommended=(),
    estimate=None,
):
    """Pure W11 opening, also callable by the owner of an upstream stop."""
    accepts, gaps, checks, packages, parameters = [], [], [], [], []
    costing_gaps = []
    reactor_representation = []
    entries = register.get("entries", ())
    if _full_study_selected(settings):
        _, show_bed_representation = _shell_register_evidence(register)
    else:
        # Earlier searches report their own recorded representation and source.
        show_bed_representation = any(
            e.get("id") == _SHELL_GAP
            and e.get("class") == "costing_gap"
            and e.get("object") == "R-101"
            for e in entries
        )
    for entry in entries:
        key = entry["id"]
        if entry.get("class") == "costing_gap":
            costing_gaps.append((entry["object"], entry["statement"], entry["source"]))
            continue
        if (
            show_bed_representation
            and key == _TWO_BEDS
            and entry.get("class") == "representation"
            and entry.get("object") == "R-101"
        ):
            reactor_representation.append((key, entry["statement"], entry["source"]))
        d = entry.get("decision") or {}
        if d.get("kind") == "accept":
            accepts.append(
                [
                    key,
                    d.get("trigger"),
                    d.get("parameter_set"),
                    d.get("fields"),
                    d.get("reason"),
                    d.get("provenance"),
                ]
            )
        g = entry.get("reference_gap") or {}
        if g:
            gaps.append(
                [
                    key,
                    g.get("quantity"),
                    g.get("model"),
                    g.get("reference"),
                    g.get("label") or "explained",
                    g.get("explanation"),
                    g.get("evidence"),
                ]
            )
        for check in entry.get("check") or ():
            checks.append(
                [key, check.get("trigger"), check.get("status"), check.get("found")]
            )
        if (
            "property_package" in key
            or "property package" in entry.get("object", "").casefold()
        ):
            packages.append([key, entry.get("statement"), entry.get("source")])
    for r in design_basis.get("reactions", ()):
        for p in (r.get("kinetics") or {}).get("parameter_sets", ()):
            if p.get("role") in ("converted", "simulator_calibrated", "unknown"):
                parameters.append(
                    [
                        r.get("name"),
                        p.get("id"),
                        p.get("role"),
                        p.get("fitted_range"),
                        p.get("provenance"),
                    ]
                )
    notes = []
    for name, obj in (
        ("design_basis", design_basis),
        ("register", register),
        ("variables", variables),
        ("settings", settings),
    ):
        notes.extend(_text_sources(obj, name))
    prices = [
        (k, p.get("source"))
        for k, p in settings.get("prices", {}).items()
        if "not yet verified" in str(p.get("source", "")).casefold()
    ]
    fixed = {
        v["id"]: "not searched: no modelled trade-off"
        for v in variables.get("variables", ())
        if v.get("opposed_by") == []
    }
    fixed.update(
        {
            k: "not searched: no modelled trade-off"
            for k in screening.get("not_searched", ())
        }
    )
    for k, v in screening.get("variables", {}).items():
        if v.get("kept") is False:
            fixed.setdefault(k, "held after screening")
    for v in variables.get("structural_tier", ()):
        fixed.setdefault(
            v["id"], v.get("status") or "structural tier held during this search"
        )
    pkg = design_basis.get("property_package") or {}

    def part(title, columns, records, missing):
        return "### " + title + "\n\n" + _table(columns, records, missing)

    return _section(
        "Basis and limitations",
        part(
            "User acceptances and ranges",
            [
                "Entry",
                "Trigger",
                "Parameter set",
                "Affected fields",
                "Reason",
                "Authority",
            ],
            accepts,
            "No acceptance is recorded.",
        ),
        part(
            "Kinetic parameter basis",
            ["Reaction", "Set", "Role", "Fitted range", "Source"],
            parameters,
            "No converted, simulator-calibrated or unknown set is recorded.",
        ),
        part(
            "Restated sources",
            ["Input location", "Source text"],
            notes,
            "No source marked restated is recorded.",
        ),
        part(
            "Reference comparisons",
            [
                "Entry",
                "Quantity",
                "Model",
                "Reference",
                "Disposition",
                "Explanation",
                "Evidence",
            ],
            gaps,
            "No reference comparison is recorded.",
        ),
        part(
            "Costing limitations", ["Object", "Limitation", "Source"], costing_gaps, ""
        )
        if costing_gaps
        else "",
        part(
            "Reactor representation",
            ["Register entry", "Basis and hydraulic limitation", "Source"],
            reactor_representation,
            "",
        )
        if reactor_representation
        else "",
        part(
            "Basis checks",
            ["Entry", "Trigger", "Status", "Observation"],
            checks,
            "No basis check is recorded.",
        ),
        part(
            "Variables held",
            ["Variable", "Reason"],
            fixed.items(),
            "No held variable is recorded.",
        ),
        part(
            "Recommended values on bounds and limits",
            [
                "Subject",
                "Variable or constraint",
                "Value or slack",
                "Unit",
                "Bound or limit",
                "Source",
                "Flag",
            ],
            (row for p in recommended for row in _bounds(p, variables, screening)),
            "No recommended value on a bound or limit is recorded.",
        ),
        "### Property package and limitations\n\n"
        + _cell(pkg.get("name"))
        + ". "
        + _cell(pkg.get("provenance"))
        + ". "
        + _cell(pkg.get("note"))
        + "\n\n"
        + _table(
            ["Entry", "Scope or limit", "Source"],
            packages,
            "No property-package limitation is recorded in the register.",
        ),
        "### Cost estimate and prices\n\n"
        + _estimate_section(estimate)
        + "\n\n"
        + _table(
            ["Price row", "Source and assumption"],
            prices,
            "No price row is marked for verification.",
        )
        + "\n\nSettings basis flags. "
        + _cell(settings.get("basis_flags", []))
        + ".",
    )


def _design_section(stats):
    c = stats["counts"]
    rel = stats["relations"]
    return _section(
        "Screening and initial-design diagnostics",
        f"The common cohort contains {len(stats['ids'])} of {c['eligible_origins']} current-base screening and initial-design rows. "
        f"Stage 1 failed on {c['stage1_failed']}, {c['missing_metric']} lack finite readings and {c['invalid_purity']} have purity outside [0, 1]. "
        f"{c['overlap']} of these rows have both missing data and invalid purity. "
        "Measured constraint violations are included. Purity is maximized in the five-metric diagnostic. Every other metric is minimized.",
        _table(
            ["Metric", "Metric", "Spearman ρ"],
            [(LABELS[k], LABELS[j], v) for (k, j), v in stats["spearman"].items()],
        ),
        "Constant series and cohorts with fewer than two readings have no defined rank correlation.",
        f"Removing the two report-only metrics changed {sum(v for (i, j), v in rel.items() if i != j)} of {sum(rel.values())} labelled pair relations. Left and right identify the earlier and later ledger subjects.",
        _table(
            ["Five metrics", "Three objectives", "Pair count"],
            [(a, b, v) for (a, b), v in sorted(rel.items())],
            "The cohort contains no pair to compare.",
        ),
    )


def _front_state(status):
    reasons = {
        "diagnostic_no_feasible": "The assessed search has no verified feasible design.",
        "diagnostic_before_phase1": "The search ended before phase 1 supplied a calibration and a verified front.",
        "incomplete_evidence": "A potentially feasible design has incomplete measured evidence. Feasible-set membership is unresolved.",
        "insufficient_calibration": "Insufficient measured calibration prevents a verified membership claim.",
        "estimator_sensitive": "This earlier F1 result left estimator-sensitive membership or a near-limit mark unresolved. The approved nominal estimator is nearest rank.",
        "verification_required": "At least one candidate still requires a reporting-tolerance verification.",
        "search_incomplete": "The recorded invocation has not reached a verified terminal search state.",
    }
    return reasons.get(status, "No verified front is available for this report.")


def _front_section(delivery, settings, sensitivities, variables):
    sel = delivery.selection
    econ = settings.get("economics", {})
    metrics, costs = [], []
    for point in delivery.points:
        m = point["metrics_verified"]
        d = point.get("derived") or {}
        annual = d.get("annualization") or {}
        metrics.append(
            [
                point["eval_id"],
                *(m.get(k) for k in METRICS),
                m.get("co2e_annual_t_y"),
                m.get("recovery"),
                point.get("scale_factor"),
                point.get("at_limit"),
            ]
        )
        costs.append(
            [
                point["eval_id"],
                *(
                    d.get(k)
                    for k in (
                        "capex_grassroots_MUSD",
                        "capex_annualized_MUSD_y",
                        "capex_straight_line_MUSD_y",
                        "tac_MUSD_y",
                        "tac_USD_t",
                        "implied_carbon_price_USD_tCO2e",
                    )
                ),
                annual.get("mixed_basis"),
                annual.get("price_years"),
            ]
        )
    rep = sel.get("recommended_case_id")
    choice = (
        f"The representative case is subject {rep}."
        if rep is not None
        else "A representative case is unavailable."
    )
    prices = []
    for p in econ.get("reference_carbon_prices", ()):
        usd = p.get("value_USD_t")
        if usd is None and _number(p.get("value")) and _number(p.get("fx_to_USD")):
            usd = p["value"] * p["fx_to_USD"]
        prices.append(
            [
                p.get("label"),
                p.get("value"),
                p.get("unit"),
                p.get("fx_to_USD"),
                p.get("fx_date"),
                usd,
                p.get("year"),
                p.get("basis"),
                p.get("source"),
            ]
        )
    variable_rows = [
        [
            var["id"],
            var.get("unit"),
            p["eval_id"],
            p.get("x", {}).get(var["id"]),
            var.get("lower"),
            var.get("upper"),
            var.get("provenance"),
        ]
        for var in variables.get("variables", ())
        for p in delivery.points
    ]
    return _section(
        "Verified designs",
        "Recommended subjects. "
        + _cell(delivery.recommended_ids)
        + ". "
        + choice
        + " All exact ties are retained.",
        "TAC-minimal subjects. "
        + _cell(delivery.tac_minimal_ids)
        + ". Annualization uses interest rate "
        + _cell(_num(econ.get("interest_rate")))
        + " and life "
        + _cell(_num(econ.get("n_life")))
        + " years.",
        _table(
            [
                "Subject",
                *(LABELS[k] for k in METRICS),
                "Annual CO₂e (t/y)",
                "Recovery",
                "Production scale",
                "At limit",
            ],
            metrics,
            _front_state(sel.get("status")),
        ),
        "Delivered cases hold the reference feed and reporting tolerances. Production scaling is recorded per subject.",
        "### Operating variables across verified designs\n\n"
        + _table(
            [
                "Variable",
                "Unit",
                "Subject",
                "Reference-feed value",
                "Lower",
                "Upper",
                "Source",
            ],
            variable_rows,
            "No verified operating point was delivered.",
        ),
        _table(
            [
                "Subject",
                "Grass-roots CapEx (MUSD)",
                "Annualized CapEx (MUSD/y)",
                "Straight-line charge (MUSD/y)",
                "TAC (MUSD/y)",
                "TAC (USD/t product)",
                "Implied carbon price (USD/t CO₂e avoided)",
                "Mixed basis",
                "Price years",
            ],
            costs,
            "No verified economics are available.",
        ),
        "### Workbook weights and recommendation rule\n\n"
        + _table(
            ["Objective", "Workbook weight"],
            [(LABELS.get(k, k), value) for k, value in sel["weights"].items()],
        )
        + "\n\n"
        + _cell(
            sel.get("weight_convention")
            or "This earlier delivery did not record the applied weight convention."
        ),
        "### Choice and normalization\n\n"
        + _kv(
            {
                k: v
                for k, v in sel.items()
                if k
                not in (
                    "sensitivity",
                    "carbon_by_baseline",
                    "plausibility_flags",
                    "weights",
                    "weight_convention",
                    "estimator_disclosure",
                )
            }
        ),
        "### Financing sensitivities and payback\n\n" + _kv(sensitivities),
        "### Carbon-price baselines\n\nEach price needs a reduction in CO₂e against its TAC-minimal baseline. Baselines with zero or negative avoided CO₂e have undefined prices.\n\n"
        + _table(
            ["Subject", "TAC-minimal baseline", "USD/t CO₂e avoided"],
            [
                (sub, base, amount)
                for sub, per in sel.get("carbon_by_baseline", {}).items()
                for base, amount in per.items()
            ],
        ),
        "### Workbook reference carbon prices\n\n"
        + _table(
            [
                "Reference",
                "Value",
                "Unit",
                "USD per currency unit",
                "FX date",
                "USD/t CO₂e",
                "Price year",
                "Basis",
                "Source",
            ],
            prices,
            "No reference carbon prices were supplied.",
        )
        + "\n\nUK appraisal values use the Green Book’s 3% social rate. Comparison with a private capital charge is limited. Carbon prices are comparison values.",
    )


def _constraint_diagnostic(diag):
    constraints = diag.get("constraints", {})
    rows = [
        [
            key,
            v.get("unit"),
            v.get("violation_count"),
            v.get("unknown_count"),
            v.get("stage1_failed_count"),
            v.get("best_slack"),
        ]
        for key, v in constraints.items()
    ]
    bounds = [
        (
            idx,
            entry.get("id"),
            entry.get("bound"),
            entry.get("value"),
            entry.get("unit"),
            entry.get("source"),
        )
        for idx, entries in diag.get("bound_variables", {}).items()
        for entry in entries
    ]
    return "\n\n".join(
        [
            "### Constraint diagnostics and least-violating designs",
            "Disposition. " + _cell(diag.get("reason")) + ".",
            _table(
                [
                    "Constraint",
                    "Unit",
                    "Violations",
                    "Unknown",
                    "Stage 1 failed",
                    "Best signed slack",
                ],
                rows,
                "No outcome constraint has a recorded observation.",
            ),
            "Least-violating subjects. "
            + _cell(diag.get("least_violating_eval_ids", []))
            + ". Sum of negative scaled-slack magnitudes. "
            + _cell(diag.get("least_total_violation"))
            + ".",
            _table(
                ["Subject", "Variable", "Bound", "Value", "Unit", "Source"],
                bounds,
                "No bound variable is recorded for a least-violating subject.",
            ),
        ]
    )


def _estimator_section(disclosure):
    """Disclose both classifications on exactly the cold observations delivered by F1."""
    heading = "### Nearest-rank 95th percentile and linear interpolation"
    if not disclosure:
        return (
            heading
            + "\n\nThe classification comparison is unavailable. This F1 delivery has no archived comparison of front membership and near-limit marks."
        )
    explanation = (
        "F1 uses nearest rank. For n sorted absolute paired discrepancies, the 95th percentile is the value "
        "at rank ceil(0.95 × n), counting from one. Each component requires 20 usable pairs. "
        "The linear-interpolation comparison uses the same cold observations."
    )
    components = [
        (
            kind,
            name,
            item.get("count"),
            item.get("nearest_rank"),
            item.get("linear"),
            item.get("unit"),
            item.get("physical_scale"),
            item.get("physical_unit"),
            (item.get("physical_widths") or {}).get("nearest_rank"),
            (item.get("physical_widths") or {}).get("linear"),
        )
        for kind, items in disclosure.get("components", {}).items()
        for name, item in items.items()
    ]
    changes = []
    for difference in disclosure.get("differences", ()):
        nearest, linear = difference["nearest_rank"], difference["linear"]
        changes.append(
            (
                difference["eval_id"],
                nearest.get("on_front"),
                nearest.get("disposition"),
                nearest.get("at_limit"),
                linear.get("on_front"),
                linear.get("disposition"),
                linear.get("at_limit"),
                difference.get("affected_objectives"),
                difference.get("affected_constraints"),
            )
        )
    comparison = (
        _table(
            [
                "Subject",
                "Nearest-rank front",
                "Nearest-rank disposition",
                "Nearest-rank at limit",
                "Linear front",
                "Linear disposition",
                "Linear at limit",
                "Affected objectives",
                "Affected constraints",
            ],
            changes,
            "Linear interpolation changed no front membership or near-limit mark.",
        )
        if disclosure.get("status") == "complete"
        else "The classification comparison is unavailable. F1 recorded "
        + _cell(disclosure.get("reason"))
        + "."
    )
    return "\n\n".join(
        (
            heading,
            explanation,
            _table(
                [
                    "Channel",
                    "Quantity",
                    "Usable pairs",
                    "Nearest-rank width",
                    "Linear width",
                    "Width unit",
                    "Physical scale",
                    "Physical unit",
                    "Nearest-rank physical width",
                    "Linear physical width",
                ],
                components,
                "No component widths were available.",
            ),
            comparison,
        )
    )


def _calibration_section(v, record):
    evidence = v.pair_evidence
    if not evidence:
        return "### Calibration evidence\n\nNo paired calibration is available for this verification."
    stored = record.get("epsilon_pairs")
    on_disk = stored is not None and _plain(stored) == _plain(evidence)
    custody = (
        "The complete pair evidence is stored in search.json."
        if on_disk
        else "This calculation is returned by F1. Its pair evidence has not been published to search.json."
    )
    links = evidence.get("links", ())
    failed = [r.get("subject") for r in links if r.get("status") == "failed_receipt"]
    absent = [r.get("subject") for r in links if r.get("status") == "missing_receipt"]
    channels = []
    for family, label in (("metrics", "Metric"), ("constraints", "Scaled slack")):
        for key, details in evidence.get(family, {}).items():
            channels.append(
                (
                    label,
                    LABELS.get(key, key) if family == "metrics" else key,
                    details.get("n"),
                    len(links),
                    details.get("usable_subjects", ()),
                    details.get("missing_read_subjects", ()),
                    failed,
                    absent,
                )
            )
    methods = []
    for method, comp in v.estimator_comparison.items():
        methods.append(
            (
                method,
                comp.get("initial_candidates"),
                comp.get("candidates"),
                comp.get("membership_changed"),
                comp.get("at_limit"),
                comp.get("pending"),
            )
        )
    from sketch2sim.optim.engine.feasibility import measured_scaled_slack

    source = {r["eval_id"]: r for r in v.rows}
    by_subject = {r.get("subject"): r for r in links}
    excluded = []

    def read_issue(row, key, family):
        if family == "metrics":
            raw = (row.get("metrics") or {}).get(key)
            if not _number(raw):
                return f"missing or non-finite metric ({_show(raw)})"
            if key == "purity" and not 0 <= raw <= 1:
                return f"purity outside [0, 1] ({_show(raw)})"
        else:
            gate = row.get("gate") or {}
            raw = (gate.get("slacks") or {}).get(key)
            scaled = (gate.get("scaled_slacks") or {}).get(key)
            if measured_scaled_slack(row, key) is None:
                return f"missing or inconsistent signed/scaled slack ({_show(raw)}, {_show(scaled)})"
        return "measured"

    for family in ("metrics", "constraints"):
        for key, info in evidence.get(family, {}).items():
            for idx in info.get("missing_read_subjects", ()):
                subject = source.get(idx, {})
                received = source.get(by_subject.get(idx, {}).get("check"), {})
                reasons = [read_issue(r, key, family) for r in (subject, received)]
                if reasons == ["measured", "measured"]:
                    reasons[1] = "paired difference unavailable"
                excluded.append([family, key, idx, *reasons])
    unmeasured = []
    for r in links:
        if r.get("status") != "observed":
            check = source.get(r.get("check"), {})
            unmeasured.append(
                (
                    r.get("subject"),
                    r.get("check"),
                    r.get("status"),
                    (check.get("gate") or {}).get("failure_label"),
                )
            )
    return "\n\n".join(
        [
            "### Calibration evidence",
            custody,
            f"Estimator. {_cell(evidence.get('estimator'))}. Percentile. {_cell(evidence.get('percentile'))}. "
            f"Minimum usable pairs per channel. {_cell(evidence.get('minimum_usable'))}. Slack difference. {_cell(evidence.get('slack_difference'))}.",
            _table(
                [
                    "Channel",
                    "Quantity",
                    "Usable pairs",
                    "Eligible subjects",
                    "Usable subject IDs",
                    "Missing or invalid reading IDs",
                    "Failed receipt IDs",
                    "Missing receipt IDs",
                ],
                channels,
            ),
            _table(
                [
                    "Subject",
                    "Comparison row",
                    "Receipt disposition",
                    "Recorded stage-1 failure",
                ],
                unmeasured,
                "Every listed subject has a successful comparison receipt.",
            ),
            _table(
                [
                    "Excluded channel",
                    "Quantity",
                    "Subject",
                    "Search reading",
                    "Reporting reading",
                ],
                excluded,
                "No observed pair has an excluded channel reading.",
            ),
            "Nearest rank governs current nominal membership. Linear interpolation supplies the required comparison. "
            "The higher convention, when recorded, is an additional sensitivity.",
            _table(
                [
                    "Estimator convention",
                    "Initial candidates",
                    "Candidates after verification",
                    "Changed membership",
                    "Near-limit outcomes by subject",
                    "Pending verifies",
                ],
                methods,
                "The evidence does not support a comparison of estimator conventions.",
            ),
            "A missing objective, constraint reading or calibration prevents a feasibility or front claim where it can affect the result. "
            "A measured empty feasible set is reported only when F1 establishes that outcome.",
        ]
    )


_SHELL_GAP = "costing_gap:R-101:shell_allowance"
_TWO_BEDS = "representation:R-101:two_beds"


def _shell_register_evidence(register):
    """Authenticate X86's approved statement and citation in the producing register."""
    entries = {entry["id"]: entry for entry in register.get("entries", ())}
    gap = entries.get(_SHELL_GAP, {})
    representation = entries.get(_TWO_BEDS, {})

    # The gap is a complete entry. The hydraulic statement and its citation were
    # appended to an existing representation that also documents the two PFRs.
    def evidence(entry, kind, statement_start, source_start, expected):
        if entry.get("class") != kind or entry.get("object") != "R-101":
            return None
        statement, source = entry.get("statement", ""), entry.get("source", "")
        if statement_start:
            _, start, tail = statement.partition(statement_start)
            statement = start + tail
            _, start, tail = source.partition(source_start)
            source = start + tail
        recorded = hashlib.sha256(
            (statement + "\n" + source).encode("utf-8")
        ).hexdigest()
        return (statement, source) if recorded == expected else None

    return (
        evidence(
            gap,
            "costing_gap",
            None,
            None,
            "ab01e0a322fea5b584331235a076cf82fceeb7799bff27d8a1c7cf6e7681ad45",
        ),
        evidence(
            representation,
            "representation",
            "The model imposes 50 kPa pressure drop on each bed.",
            "Accepted Run 6 specification,",
            "4294f6f18e3aa9adb84ac8a164f5294c847a3673bc5d4709eb31d8d4ab34ce44",
        ),
    )


def _reactor_shell_comparison(verification, settings, sources):
    """Show recorded R-101 estimates even when a different purchase has no price."""
    from sketch2sim.optim.scenario_evidence import _paid_costing_operands

    if not _full_study_selected(settings):
        return ""
    register_origin = sources.register_origin
    shell_rule, bed_rule = _shell_register_evidence(sources.register)
    rows, notes = [], []
    quantities = (
        ("Source volume (m³)", "volume_m3"),
        ("Indexed purchased cost (MUSD)", "indexed_purchased_MUSD"),
        ("Installed bare-module cost (MUSD)", "bare_module_MUSD"),
        ("Reference bare-module cost (MUSD)", "base_bare_module_MUSD"),
        (
            "Incremental contingency and fees (MUSD)",
            "incremental_contingency_and_fees_MUSD",
        ),
        ("Total module contribution (MUSD)", "total_module_contribution_MUSD"),
    )
    for row in verification.rows:
        if (
            row.get("base_case_id") != verification.base_case_id
            or (row.get("gate") or {}).get("status") != "ok"
        ):
            continue
        breakdown = row.get("e2_breakdown") or {}
        reactor = (breakdown.get("costing_factors") or {}).get("R-101") or {}
        pair = reactor.get("volume_bases")
        if not isinstance(pair, Mapping):
            continue
        idx, origin = row["eval_id"], row["origin"]
        if not register_origin.get("path") or (
            breakdown.get("modelling_register_sha256") != register_origin["sha256"]
        ):
            raise ReportError(
                f"the R-101 costs for evaluation {idx} have a different modelling register"
            )
        try:
            _paid_costing_operands(row, verification.search_id, row["scale_factor"])
        except (ValueError, KeyError, TypeError) as exc:
            raise ReportError(
                f"cannot attribute the R-101 costs for evaluation {idx}: {exc}"
            ) from exc
        nominal = pair["nominal"]
        linked = (
            shell_rule is not None
            and pair.get("costing_gap") == _SHELL_GAP
            and pair.get("overall_to_bed_length_ratio") == 14.2 / 10
        )
        allowance = pair["overall_length_allowance"] if linked else {}
        for label, key in quantities:
            rows.append([idx, origin, label, nominal.get(key), allowance.get(key)])
        rows.append(
            [
                idx,
                origin,
                "Missing inputs or range failures",
                nominal["missing"],
                allowance.get("missing"),
            ]
        )
        rows.append(
            [
                idx,
                origin,
                "Overall-to-bed length ratio",
                1,
                pair.get("overall_to_bed_length_ratio") if linked else None,
            ]
        )
        notes.append(
            [
                idx,
                origin,
                (row.get("metrics") or {}).get("capex_MUSD"),
                _SHELL_GAP if linked else None,
                shell_rule[0]
                if linked
                else "Reference-length comparison withheld. Its recorded rule, ratio and citation must match the producing register.",
                shell_rule[1] if linked else None,
                bed_rule[0]
                if bed_rule
                else "Hydraulic limitation has no matching statement and citation in the producing register.",
                bed_rule[1] if bed_rule else None,
            ]
        )
    if not rows:
        return ""
    return _section(
        "R-101 shell costing",
        "The packed-bed volume supplies the nominal shell estimate. The reference-length estimate uses the same solved point when its rule and citation match the producing register. Each estimate retains its own size and correlation limits.",
        _table(
            [
                "Evaluation",
                "Origin",
                "Quantity",
                "Nominal packed-bed shell",
                "Overall-length allowance",
            ],
            rows,
        ),
        _table(
            [
                "Evaluation",
                "Origin",
                "Plant CapEx (MUSD)",
                "Register entry",
                "Nominal omission",
                "Costing source",
                "Hydraulic limitation",
                "Hydraulic source",
            ],
            notes,
        ),
    )


def _engineering_section(verification):
    carbon, methods, costs, net_values = [], [], [], []
    categories = (
        ("utility_cost_by_unit_MUSD_y", "Utility cost"),
        ("raw_material_cost_MUSD_y", "Feed cost"),
        ("credit_MUSD_y", "Fuel or by-product credit"),
    )
    for point in verification.front:
        idx = point.subject["eval_id"]
        row = point.verify
        breakdown = row.get("e2_breakdown") or {}
        flux = breakdown.get("co2e_kg_h") or {}
        flags = row.get("e2_flags") or {}
        m = row.get("metrics") or {}
        carbon.append(
            (
                idx,
                flux.get("scope1_fired"),
                flux.get("scope1_steam"),
                flux.get("scope2"),
                flux.get("process"),
                flux.get("purge_combustion"),
                m.get("co2e_kg_t"),
                m.get("co2e_annual_t_y"),
            )
        )
        methods.append(
            (
                idx,
                flags.get("co2e_kg_t"),
                flags.get("purge_combustion"),
                flags.get("opex_MUSD_y"),
                breakdown.get("prices_used"),
            )
        )
        totals = []
        for code, label in categories:
            readings = breakdown.get(code)
            total = None
            if isinstance(readings, Mapping) and all(
                _number(v) for v in readings.values()
            ):
                try:
                    total = math.fsum(readings.values())
                except OverflowError:
                    pass
            totals.append(total)
            if not isinstance(readings, Mapping):
                costs.append((idx, label, "unavailable", None))
            elif readings:
                costs.extend(
                    (idx, label, stream, cost) for stream, cost in readings.items()
                )
            else:
                costs.append((idx, label, "no entry recorded", None))
        net = None
        if all(value is not None for value in totals):
            try:
                net = math.fsum([totals[0], totals[1], -totals[2]])
            except OverflowError:
                pass
        net_values.append([idx, *totals, net, m.get("opex_MUSD_y")])
    return _section(
        "Verified carbon and operating-cost breakdowns",
        "Flow rates are those of the verified, production-scaled E2 calculation. Process CO₂ is the flowsheet contribution. "
        "The purge figure is conditional complete-oxidation potential and is excluded from the nominal scope 1 + 2 objective.",
        _table(
            [
                "Subject",
                "Scope 1 fired (kg CO₂e/h)",
                "Scope 1 steam (kg CO₂e/h)",
                "Scope 2 electricity (kg CO₂e/h)",
                "Process CO₂ (kg/h)",
                "Conditional purge-combustion potential (kg CO₂/h)",
                "Nominal CO₂e (kg/t product)",
                "Annual CO₂e (t/y)",
            ],
            carbon,
            "No verified emissions breakdown was delivered.",
        ),
        "E2 subtracts fuel and by-product credits from utility and feed costs. OpEx can therefore be negative when the credited value exceeds those costs. "
        "A missing breakdown leaves that explanation unconfirmed for the affected subject.",
        _table(
            [
                "Subject",
                "Utility total (MUSD/y)",
                "Feed total (MUSD/y)",
                "Credits (MUSD/y)",
                "Utility + feed − credits (MUSD/y)",
                "Verified OpEx (MUSD/y)",
            ],
            net_values,
            "No complete verified operating-cost balance was delivered.",
        ),
        _table(
            [
                "Subject",
                "Verified E2 cost term",
                "Unit or stream",
                "Recorded amount (MUSD/y)",
            ],
            costs,
            "No verified operating-cost breakdown was delivered.",
        ),
        _table(
            [
                "Subject",
                "Carbon method and qualifications",
                "Purge method and qualifications",
                "OpEx flags",
                "Price rows used",
            ],
            methods,
            "No verified method flags were delivered.",
        ),
    )


def _verification_section(v, delivery, record):
    by_id = {p.subject["eval_id"]: p for p in v.front}
    diag = v.diagnostic
    slack_rows = []
    constraint_components = (
        (delivery.selection.get("estimator_disclosure") or {})
        .get("components", {})
        .get("constraints", {})
    )
    for check in v.rows:
        if (
            check.get("origin") != "verify"
            or check.get("base_case_id") != v.base_case_id
        ):
            continue
        gate = check.get("gate") or {}
        for name, signed in (gate.get("slacks") or {}).items():
            component = constraint_components.get(name, {})
            physical = v.epsilon_g_units.get(name) or {}
            slack_rows.append(
                (
                    check.get("verifies"),
                    check.get("eval_id"),
                    name,
                    signed,
                    physical.get("unit") or component.get("physical_unit"),
                    (gate.get("scaled_slacks") or {}).get(name),
                    v.epsilon_g.get(name),
                    physical.get("value"),
                )
            )
    summary = []
    for p in delivery.points:
        idx = p["eval_id"]
        detail = p.get("verification") or {}
        summary.append(
            [
                idx,
                by_id[idx].verify["eval_id"],
                p.get("at_limit"),
                detail.get("within_epsilon"),
                detail.get("max_diff_over_range"),
                p.get("notes"),
                p.get("hsc"),
            ]
        )
    base = next(
        (
            r
            for r in v.rows
            if r["origin"] == "base" and r["base_case_id"] == v.base_case_id
        ),
        {},
    )
    # The front counts of the launcher's summary (STRUCTURE.md 4.10; amendment 177, 177.1,
    # item 3): printed, never checked, so a failed count is named and stops nothing.
    try:
        from sketch2sim.optim.paper_log import front_counts

        counts = front_counts(
            delivery.points, v.rows, v.dispositions, v.epsilon, v.base_case_id
        )
        counted = (
            "Front counts (the fields of front.counts). Delivered points: "
            + _cell(len(delivery.points))
            + ". Outside ε, second solve against search: "
            + _cell(counts["outside_epsilon_points"])
            + " in any reported metric, "
            + _cell(counts["outside_epsilon_objective_points"])
            + " in an objective, "
            + _cell(counts["within_epsilon_unknown_points"])
            + " unknown. Not plainly dominated by another delivered point: "
            + _cell(counts["strict_front_points"])
            + ". Distinct designs: "
            + _cell(counts["distinct_designs"])
            + ". Subjects that F1 solved again: "
            + _cell(counts["resolved_subjects"])
            + ", of which not delivered: "
            + _cell(counts["resolved_not_delivered"])
            + " ("
            + _cell(counts["not_delivered_by_disposition"])
            + ")."
        )
    except Exception as error:  # noqa: BLE001 - a count never stops the report
        counted = (
            "Front counts (the fields of front.counts): not computed ("
            + _cell(f"{type(error).__name__}: {error}")
            + ")."
        )
    return _section(
        "Verification and outcomes",
        "Search identity. "
        + _cell(v.search_id)
        + ". Base case. "
        + _cell(v.base_case_id)
        + ".",
        "F1 outcome. "
        + _cell(v.status)
        + ". Phase 1 complete. "
        + _cell(v.phase1_complete)
        + ".",
        _constraint_diagnostic(diag),
        "### Base-row gate and signed slacks\n\n" + _kv(base.get("gate", {})),
        _table(
            ["Metric", "ε in metric unit"],
            [(LABELS.get(k, k), val) for k, val in v.epsilon.items()],
            "Metric tolerances are unavailable.",
        ),
        _table(
            ["Constraint", "ε_g scaled", "ε_g in engineering units", "Unit"],
            [
                (k, v.epsilon_g.get(k), a.get("value"), a.get("unit"))
                for k, a in v.epsilon_g_units.items()
            ],
            "Constraint tolerances are unavailable.",
        ),
        _estimator_section(delivery.selection.get("estimator_disclosure")),
        _table(
            [
                "Cold subject",
                "Verify row",
                "Constraint",
                "Signed slack",
                "Physical unit",
                "Scaled signed slack",
                "Nearest-rank scaled width",
                "Nearest-rank physical width",
            ],
            slack_rows,
            "No cold verification supplied a signed constraint reading.",
        ),
        _calibration_section(v, record),
        _table(
            [
                "Subject",
                "Verify row",
                "At limit",
                "Within ε",
                "Max difference / archive range",
                "Qualification",
                "Delivered case",
            ],
            summary,
            "No verified case was delivered.",
        ),
        counted,
        "Changed front membership. " + _cell(v.membership_changed) + ".",
        _table(
            ["Search subject", "F1 disposition"],
            sorted(v.dispositions.items()),
            "No subject dispositions were recorded.",
        ),
    )


def _flags_section(findings):
    return _section(
        "Plausibility checks",
        _table(
            ["Subject", "Criterion", "Input", "Evidence", "Source", "Disposition"],
            [
                [
                    row.get(k)
                    for k in (
                        "subject_eval_id",
                        "criterion",
                        "input",
                        "evidence",
                        "source",
                        "disposition",
                    )
                ]
                for row in findings
            ],
            "No verified subject was available for a plausibility check.",
        ),
    )


def _scenario_estimates(out):
    """Present W9's already assessed alternative under every relevant calibration convention."""
    coverage, winners, limits, bands = [], [], [], []
    for variant in out["variants"]:
        methods = variant.get("estimator_comparison") or {}
        if not methods:
            continue
        label = variant["entry_id"] + " · " + variant["choice"]
        sensitive = variant["coverage"].get("estimator_sensitive", 0)
        choices = variant["choices"]
        different = any(
            len(
                {
                    (
                        c["choices"][mode]["status"],
                        tuple(c["choices"][mode]["alternative_ids"]),
                    )
                    for c in methods.values()
                }
            )
            > 1
            for mode in choices
        )
        official = (
            "Official (nearest rank)"
            if variant.get("official_estimator") == "nearest_rank"
            else "Archived overall"
        )
        for mode, result in choices.items():
            winners.append(
                (
                    label,
                    official,
                    mode,
                    result["status"],
                    result["alternative_ids"],
                    result.get("retained_ids"),
                )
            )
        if not sensitive and not different:
            coverage.append(
                (
                    label,
                    "All reported conventions",
                    *(
                        variant["coverage"].get(key, 0)
                        for key in (
                            "feasible",
                            "selected",
                            "infeasible",
                            "unassessed",
                            "failed",
                        )
                    ),
                )
            )
            continue
        affected = {
            c["eval_id"] for c in variant["cells"] if c.get("estimator_sensitive")
        }
        for name, result in methods.items():
            c = result["coverage"]
            coverage.append(
                (
                    label,
                    name,
                    *(
                        c.get(key, 0)
                        for key in (
                            "feasible",
                            "selected",
                            "infeasible",
                            "unassessed",
                            "failed",
                        )
                    ),
                )
            )
            for mode, choice in result["choices"].items():
                winners.append(
                    (
                        label,
                        name,
                        mode,
                        choice["status"],
                        choice["alternative_ids"],
                        choice.get("retained_ids"),
                    )
                )
            for point in result["cells"]:
                if point["eval_id"] in affected:
                    limits.append(
                        (
                            label,
                            name,
                            point["eval_id"],
                            point["outcome"],
                            point.get("at_limit"),
                            point.get("epsilon_g"),
                        )
                    )
            for metric, band in result["bands"].items():
                bands.append(
                    (
                        label,
                        name,
                        metric,
                        band.get("min"),
                        band.get("max"),
                        band.get("unit"),
                    )
                )
    tables = [
        (
            "Feasibility by convention",
            [
                "Alternative",
                "Convention",
                "Feasible",
                "Selected",
                "Infeasible",
                "Unassessed",
                "Failed",
            ],
            coverage,
        ),
        (
            "Recommended and TAC-minimal designs",
            [
                "Alternative",
                "Convention",
                "Choice",
                "Status",
                "Alternative subjects",
                "Retained subjects",
            ],
            winners,
        ),
        (
            "Affected near-limit subjects",
            [
                "Alternative",
                "Convention",
                "Subject",
                "Outcome",
                "At limit",
                "Scaled tolerance",
            ],
            limits,
        ),
        (
            "Conditional objective ranges",
            ["Alternative", "Convention", "Metric", "Minimum", "Maximum", "Unit"],
            bands,
        ),
    ]
    if not coverage:
        return "", ""
    title = "Scenario results by calibration convention"
    note = (
        "Nearest rank determines official measured scenario feasibility and the resulting choices. "
        "Linear interpolation shows the sensitivity to the percentile convention. An archived overall "
        "result retains its original status when its record does not identify an official estimator."
    )
    markdown = ["### " + title, note]
    html_parts = [
        '<section class="scenario-conventions"><h2>'
        + title
        + "</h2><p>"
        + html.escape(note)
        + "</p>"
    ]
    for caption, columns, rows in tables:
        if not rows:
            continue
        markdown.extend(("#### " + caption, _table(columns, rows)))
        html_parts.append(
            "<h3>"
            + caption
            + "</h3><table><thead><tr>"
            + "".join('<th scope="col">' + html.escape(x) + "</th>" for x in columns)
            + "</tr></thead><tbody>"
        )
        for row in rows:
            html_parts.append(
                "<tr>"
                + "".join("<td>" + html.escape(_show(x)) + "</td>" for x in row)
                + "</tr>"
            )
        html_parts.append("</tbody></table>")
    return "\n\n".join(markdown), "".join(html_parts) + "</section>"


def _qualify_scenarios(report):
    from sketch2sim.optim.scenario_materiality import (
        materiality_basis,
        variant_materiality,
    )

    for variant in report["variants"]:
        if "materiality" not in variant:
            # A new report from an earlier W9 reader contains arithmetic choices.
            # The pure calculation can identify missing evidence without a study.
            variant["materiality"] = variant_materiality(report, variant)
            continue
        qualified = variant["materiality"]
        study = qualified.get("study_sha256")
        resolved = any(
            item.get("status")
            in {
                "robust_reversal",
                "no_robust_reversal",
                "robust_change",
                "robust_unchanged",
            }
            for item in (
                *qualified.get("pairs", ()),
                *(qualified.get("selections") or {}).values(),
            )
        )
        if study is None and not resolved:
            continue
        evidence = qualified.get("evidence")
        custody = qualified.get("custody")
        if not isinstance(custody, Mapping):
            raise ReportError("W9 materiality lacks a qualified study inventory")
        current_basis = materiality_basis(report, variant)
        generation = materiality_basis({**report, "estimate_basis": None}, variant)
        source = (
            report["custody"].get("materiality_sources", {}).get(variant["key"], {})
        )
        inventory = {}
        for record in source.get("inventories", ()):
            body = record.get("w9_study_inventory.json")
            if isinstance(body, str) and _sha(body.encode("utf-8")) == custody.get(
                "inventory_sha256"
            ):
                try:
                    inventory = _physical_json(body.encode("utf-8"))
                except (TypeError, ValueError, RecursionError) as exc:
                    raise ReportError("W9 study inventory is unreadable") from exc
                break
        if (
            not _valid_pin(study)
            or custody.get("generation_sha256") != generation
            or source.get("generation_sha256") != generation
            or not isinstance(inventory, Mapping)
            or inventory.get("kind") != "w9_paired_uncertainty_inventory"
            or inventory.get("search_id") != report["search_id"]
            or inventory.get("variant_key") != variant["key"]
            or any(
                inventory.get(key) != custody.get(key)
                for key in (
                    "study_sha256",
                    "estimate_sha256",
                    "basis_sha256",
                    "producer",
                )
            )
            or not _valid_pin(custody.get("estimate_sha256"))
            or custody.get("study_sha256") != study
            or custody.get("basis_sha256") != current_basis
            or not custody.get("producer")
            or not isinstance(evidence, Mapping)
            or evidence.get("basis_sha256") != current_basis
            or not evidence.get("domain")
            or not evidence.get("settings")
        ):
            raise ReportError(
                "W9 materiality lacks a qualified study bound to this report generation"
            )


def _winner_sets(groups):
    if not groups:
        return None
    return " or ".join("{" + ", ".join(map(str, ids)) + "}" for ids in groups)


def _scenario_section(out, receipt, estimates="", *, products=()):
    from sketch2sim.optim.scenario_evidence import UNITS

    cells, bands, choices = [], [], []
    gap_rows, coverage, material_pairs, material_choices, joint_choices = (
        [],
        [],
        [],
        [],
        [],
    )
    uncertainty_inputs, study_sources = [], []
    nominal = {
        p["eval_id"]: {
            **p["metrics_verified"],
            "tac_MUSD_y": (p.get("derived") or {}).get("tac_MUSD_y"),
        }
        for p in out.get("custody", {}).get("verified_population", ())
    }
    for v in out["variants"]:
        label = v["entry_id"] + " · " + v["choice"]
        qualified = v.get("materiality") or {}
        testability = qualified.get("testability") or {}
        extent = testability.get("status", "unassessed").replace("_", " ")
        reason = testability.get("reason")
        empirical = qualified.get("evidence") or {}
        domain = empirical.get("domain") or {}
        source = qualified.get("custody") or {}
        if source:
            study_sources.append(
                [
                    label,
                    source.get("producer"),
                    source.get("inventory_sha256"),
                    source.get("study_sha256"),
                    source.get("estimate_sha256"),
                    source.get("basis_sha256"),
                ]
            )
        for name, declared in (domain.get("inputs") or {}).items():
            uncertainty_inputs.append(
                [
                    label,
                    name,
                    declared.get("scope"),
                    declared.get("eval_ids"),
                    declared.get("unit"),
                    declared.get("bounds"),
                    declared.get("source"),
                ]
            )
        coverage.append(
            [
                label,
                v["route"],
                extent,
                reason,
                *(
                    v["coverage"].get(k, 0)
                    for k in (
                        "selected",
                        "feasible",
                        "infeasible",
                        "failed",
                        "unassessed",
                        "missing_metric",
                        "estimator_sensitive",
                        "conditional_feasibility",
                    )
                ),
            ]
        )
        for g in v.get("gaps", ()):
            left, right = g["pair"]
            for k, diff in g["differences"].items():
                gap_rows.append(
                    [
                        label,
                        left,
                        right,
                        k,
                        UNITS.get(k),
                        diff.get("nominal"),
                        diff.get("alternative"),
                        diff.get("change"),
                        diff.get("change_over_nominal_spread"),
                    ]
                )
        for k, unit in UNITS.items():
            b = v.get("bands", {}).get(k) or {}
            low, high = b.get("min"), b.get("max")
            bands.append(
                [
                    label,
                    v["route"],
                    k,
                    low,
                    high,
                    high - low if _number(low) and _number(high) else None,
                    out["nominal_spread"].get(k),
                    b.get("unit", unit),
                    b.get("assessed_feasible_with_metric", 0),
                    b.get("selected", v["coverage"].get("selected", 0)),
                ]
            )
        for c in v["cells"]:
            idx = c["eval_id"]
            for k, unit in UNITS.items():
                cells.append(
                    [
                        label,
                        idx,
                        "not testable" if extent == "not testable" else c["outcome"],
                        k,
                        unit,
                        nominal.get(idx, {}).get(k),
                        (c.get("values") or {}).get(k),
                        (c.get("differences_from_nominal") or {}).get(k),
                        c.get("reason") or reason,
                    ]
                )
        for pair in qualified.get("pairs", ()):
            observed, interval = pair.get("observed") or {}, pair.get("interval") or {}
            material_pairs.append(
                [
                    label,
                    pair.get("pair"),
                    pair.get("metric"),
                    pair.get("unit"),
                    observed.get("nominal"),
                    observed.get("alternative"),
                    interval.get("nominal"),
                    interval.get("alternative"),
                    str(pair.get("status", "unresolved")).replace("_", " "),
                    pair.get("missing"),
                ]
            )
        for mode in ("recommended", "tac"):
            val = v["choices"].get(mode, {})
            check = (qualified.get("selections") or {}).get(mode, {})
            ids = check.get("plausible_ids") or {}
            winners = check.get("winner_sets") or {}
            for setting in check.get("by_setting", ()):
                joint_choices.append(
                    [
                        label,
                        mode,
                        setting.get("setting"),
                        _winner_sets((setting["nominal"],))
                        if "nominal" in setting
                        else None,
                        _winner_sets((setting["alternative"],))
                        if "alternative" in setting
                        else None,
                        (
                            (empirical.get("settings") or {}).get(
                                setting.get("setting")
                            )
                            or {}
                        ).get("source"),
                    ]
                )
            material_choices.append(
                [
                    label,
                    mode,
                    str(check.get("status", "unresolved")).replace("_", " "),
                    ids.get("nominal"),
                    ids.get("alternative"),
                    _winner_sets(winners.get("nominal")),
                    _winner_sets(winners.get("alternative")),
                    check.get("entering_ids"),
                    check.get("leaving_ids"),
                    check.get("change_basis"),
                    check.get("lost_feasibility_ids"),
                    check.get("affected_ids"),
                    qualified.get("study_sha256"),
                    check.get("missing")
                    or (
                        None
                        if check
                        else "No authenticated cohort reranking was available."
                    ),
                ]
            )
            choices.append(
                [
                    label,
                    mode,
                    "not testable"
                    if extent == "not testable"
                    else val.get("status", "no verified candidate"),
                    val.get("nominal_ids"),
                    val.get("alternative_ids"),
                    val.get("retained_ids"),
                    reason
                    if extent == "not testable"
                    else val.get("reason") or v.get("reason"),
                ]
            )
    return _section(
        "Modelling alternatives",
        "The emissions intensity is reported in kg CO₂e per tonne of "
        + (_cell(products[0]) if len(products) == 1 else "product")
        + ".",
        "Presentation weights select from existing evidence. Empty cells leave the affected comparison unresolved. "
        "A zero or missing nominal spread leaves the normalized gap change unavailable. A small positive spread can magnify that ratio.",
        f"[Full scenario matrix and evidence hashes]({receipt})",
        estimates,
        "Selected verified cohort.\n\n"
        + _table(
            ["Subject", "Roles"],
            [(x["eval_id"], x.get("roles")) for x in out["cohort"]],
        ),
        "Nominal cohort spread.\n\n" + _kv(out["nominal_spread"]),
        _table(
            [
                "Alternative",
                "Route",
                "Testability",
                "Source or missing input",
                "Selected",
                "Feasible",
                "Infeasible",
                "Failed",
                "Unassessed",
                "Missing metric",
                "Estimator-sensitive subjects",
                "Conditional feasibility",
            ],
            coverage,
            "No alternative is registered.",
        ),
        _table(
            [
                "Alternative",
                "First subject",
                "Second subject",
                "Metric",
                "Unit",
                "Nominal signed gap",
                "Alternative signed gap",
                "Change in gap",
                "Change / positive nominal spread",
            ],
            gap_rows,
            "The cohort has no pair comparison.",
        ),
        _table(
            [
                "Alternative",
                "Route",
                "Metric",
                "Minimum",
                "Maximum",
                "Alternative cohort spread",
                "Nominal cohort spread",
                "Unit",
                "Feasible observations",
                "Selected",
            ],
            bands,
            "No alternative is registered.",
        ),
        _table(
            [
                "Alternative",
                "Subject",
                "Outcome",
                "Metric",
                "Unit",
                "Nominal value",
                "Alternative value",
                "Difference from nominal",
                "Reason",
            ],
            cells,
            "No scenario assessment is available.",
        ),
        _table(
            [
                "Alternative",
                "Candidate choice",
                "Arithmetic outcome",
                "Nominal subjects",
                "Alternative subjects",
                "Retained subjects",
                "Reason",
            ],
            choices,
            "No scenario choice can be compared.",
        ),
        "### Materiality of paired differences and cohort choices\n\nA resolved pairwise reversal applies to the two named designs. "
        "A change in the preferred design requires all plausible winners and ties to be compared over the same supported joint range. "
        "Braces enclose a winning set. Subjects in the same braces are tied. "
        "Nominal checks and observed objective spreads supply comparison context. Economic and emissions intervals each require applicable source evidence.",
        _table(
            [
                "Alternative",
                "Pair",
                "Metric",
                "Unit",
                "Observed nominal gap",
                "Observed alternative gap",
                "Supported nominal interval",
                "Supported alternative interval",
                "Paired conclusion",
                "Missing evidence",
            ],
            material_pairs,
            "No supported pair comparison is available.",
        ),
        _table(
            [
                "Alternative",
                "Choice",
                "Cohort conclusion",
                "Plausible nominal subjects",
                "Plausible alternative subjects",
                "Supported nominal winner sets",
                "Supported alternative winner sets",
                "Entering",
                "Leaving",
                "Basis of change",
                "Lost feasibility",
                "Affected subjects",
                "Uncertainty study SHA256",
                "Missing evidence",
            ],
            material_choices,
            "No cohort comparison is available.",
        ),
        _table(
            [
                "Alternative",
                "Choice",
                "Admissible joint setting",
                "Nominal winning subjects",
                "Alternative winning subjects",
                "Uncertainty source",
            ],
            joint_choices,
            "No complete ranking by joint uncertainty setting is available.",
        ),
        _table(
            [
                "Alternative",
                "Uncertainty input",
                "Scope",
                "Subject IDs",
                "Unit",
                "Supported bounds",
                "Source",
            ],
            uncertainty_inputs,
        )
        if uncertainty_inputs
        else "",
        _table(
            [
                "Alternative",
                "Uncertainty study producer",
                "Inventory SHA256",
                "Study SHA256",
                "Estimate SHA256",
                "Report basis SHA256",
            ],
            study_sources,
        )
        if study_sources
        else "",
        "Limits of inference. " + _cell(out.get("uncertainty")) + ".",
    )


def _safe_script_data(v):
    return (
        json.dumps(v, ensure_ascii=True, allow_nan=False, separators=(",", ":"))
        .replace("<", r"\u003c")
        .replace(">", r"\u003e")
        .replace("&", r"\u0026")
    )


_CHART_STYLE = """
*{box-sizing:border-box}body{font:16px system-ui,sans-serif;color:#213642;background:#fafbf9;margin:1.5rem auto;max-width:1200px;padding:0 1rem}
h1,h2{margin:.8em 0 .35em}svg{width:100%;height:auto;display:block}text{font:12px system-ui;fill:#243942}
.scenario-conventions{overflow-x:auto;margin-top:2rem}.scenario-conventions table{border-collapse:collapse;margin:1rem 0}.scenario-conventions td,.scenario-conventions th{padding:.35rem .6rem;border:1px solid #c9d4da;text-align:left}
#pairs:not(.plotly-graph-div){display:grid;grid-template-columns:1.55fr 1fr 1fr;gap:.7rem;align-items:center}figure{margin:0;background:white;border:1px solid #c9d4da}
figcaption{padding:.3em .6em;font-weight:600}#filters{display:flex;gap:.6rem;flex-wrap:wrap}fieldset{border:1px solid #bdceca;flex:1 1 10rem;min-width:9rem}input{width:100%}
@media(max-width:760px){#pairs:not(.plotly-graph-div){grid-template-columns:1fr}}
"""

_FALLBACK_SCRIPT = """
const {points,keys,labels}=JSON.parse(document.getElementById('chart-data').textContent);
const ns='http://www.w3.org/2000/svg';
function svg(parent,tag,attrs,text) {
  const el=document.createElementNS(ns,tag);
  for(const [k,v] of Object.entries(attrs)) el.setAttribute(k,String(v));
  if(text!==undefined) el.textContent=text;
  parent.appendChild(el); return el;
}
const ranges=keys.map(k=>{const vs=points.map(p=>p.values[k]).filter(Number.isFinite);return vs.length?[Math.min(...vs),Math.max(...vs)]:null;});
const bounds=ranges.map(r=>r&&[...r]), resetters=[];
function frac(v,[a,b]) {if(a===b)return .5;return Number.isFinite(b-a)?(v-a)/(b-a):(v/2-a/2)/(b/2-a/2);}
function color(v) {const t=frac(v,ranges[2]);return 'rgb('+[25+190*t,88+54*t,137-95*t].map(Math.round).join(',')+')';}
function selected(p){return keys.every((k,i)=>!ranges[i]||(bounds[i][0]===ranges[i][0]&&bounds[i][1]===ranges[i][1])||
  (Number.isFinite(p.values[k])&&p.values[k]>=bounds[i][0]&&p.values[k]<=bounds[i][1]));}
const short=v=>Number(v.toPrecision(5));
function draw(){
  const kept=points.filter(selected);
  document.getElementById('count').textContent=kept.length+' of '+points.length+' verified designs selected';
  document.getElementById('ids').textContent='Selected subjects: '+(kept.map(p=>p.id).join(', ')||'none');
  const pairs=document.getElementById('pairs');pairs.replaceChildren();
  for(const [i,j] of [[0,1],[0,2],[1,2]]){
    const fig=document.createElement('figure');pairs.appendChild(fig);
    const cap=document.createElement('figcaption');cap.textContent=labels[i]+' × '+labels[j];fig.appendChild(cap);
    const s=svg(fig,'svg',{viewBox:'0 0 360 215',role:'img','aria-label':cap.textContent});
    svg(s,'path',{d:'M53 12V177H348',stroke:'#728687',fill:'none'});
    [0,1].forEach(t=>{svg(s,'text',{x:t?345:55,y:197,'text-anchor':t?'end':'start'},short(ranges[i][t]));
                        svg(s,'text',{x:51,y:t?24:174,'text-anchor':'end'},short(ranges[j][t]));});
    for(const p of points){const x=p.values[keys[i]],y=p.values[keys[j]],c=p.values[keys[2]];
      const dot=svg(s,'circle',{cx:56+285*frac(x,ranges[i]),cy:174-155*frac(y,ranges[j]),r:5,fill:color(c),opacity:selected(p)?1:.12});
      svg(dot,'title',{},'Subject '+p.id+' · '+labels[i]+' '+x+' · '+labels[j]+' '+y+' · CO₂e '+c);
    }
  }
  const s=document.getElementById('parallel');s.replaceChildren();
  keys.forEach((k,i)=>{const x=90+i*195;
    svg(s,'line',{x1:x,x2:x,y1:30,y2:202,stroke:'#849694'});svg(s,'text',{x,y:228,'text-anchor':'middle'},labels[i]);
    if(ranges[i]){svg(s,'text',{x,y:21,'text-anchor':'middle'},short(ranges[i][1]));svg(s,'text',{x,y:196,'text-anchor':'end'},short(ranges[i][0]));}});
  for(const p of points){if(!keys.every(k=>Number.isFinite(p.values[k])))continue;
    const path=keys.map((k,i)=>(90+195*i)+','+(201-170*frac(p.values[k],ranges[i]))).join(' ');
    const line=svg(s,'polyline',{points:path,fill:'none',stroke:color(p.values[keys[2]]),'stroke-width':2,opacity:selected(p)?.85:.07});
    svg(line,'title',{},'Subject '+p.id);}
}
keys.forEach((k,i)=>{
  const f=document.createElement('fieldset'),title=document.createElement('legend');
  title.textContent=labels[i];f.appendChild(title);document.getElementById('filters').appendChild(f);
  if(!ranges[i]){f.append('Unavailable');return;}
  const sliders=[];
  for(const edge of [0,1]){
    const lab=document.createElement('label'),slider=document.createElement('input'),out=document.createElement('output');
    lab.append(edge?'Maximum ':'Minimum ',out);slider.type='range';slider.min=0;slider.max=1000;slider.value=edge?1000:0;
    slider.disabled=ranges[i][0]===ranges[i][1];lab.appendChild(slider);f.appendChild(lab);sliders.push(slider);
    function refresh(){if(edge&&+slider.value<+sliders[0].value)slider.value=sliders[0].value;
      if(!edge&&sliders[1]&&+slider.value>+sliders[1].value)slider.value=sliders[1].value;
      const t=+slider.value/1000;bounds[i][edge]=ranges[i][0]*(1-t)+ranges[i][1]*t;out.textContent=short(bounds[i][edge]);}
    refresh();slider.addEventListener('input',()=>{refresh();draw();});resetters.push(()=>{slider.value=edge?1000:0;refresh();});
  }
});
document.getElementById('reset').addEventListener('click',()=>{resetters.forEach(f=>f());draw();});draw();
"""


def _plots(points: Sequence[Mapping], *, status=None) -> tuple[str, str]:
    """Create a standalone local HTML document. No external script or style request."""
    data = []
    ids = set()
    for point in points:
        idx = point["eval_id"]
        if type(idx) is not int or idx < 1 or idx in ids:
            raise ReportError("plots need unique positive search subject IDs")
        ids.add(idx)
        values = {
            k: objective_value({"metrics": point["metrics_verified"]}, k)
            for k in METRICS
        }
        if values["purity"] is not None and not 0 <= values["purity"] <= 1:
            values["purity"] = None
        data.append({"id": point["eval_id"], "values": values})
    prefix = """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Verified designs</title>"""
    header = "<style>" + _CHART_STYLE + "</style><main><h1>Verified designs</h1>"
    if not data:
        return (
            prefix
            + header
            + "<p>"
            + html.escape(_front_state(status))
            + "</p></main></html>",
            "no verified front",
        )
    colours = [p["values"][METRICS[2]] for p in data]
    if any(v is None for v in colours) or any(
        not _number(p["values"][k]) for p in data for k in OBJECTIVES
    ):
        raise ReportError("a verified point lacks a finite process objective")
    legend = f"<p>Colour represents CO₂e. The scale runs from {min(colours):.6g} to {max(colours):.6g} kg/t product.</p>"
    complete = [p for p in data if all(p["values"][k] is not None for k in METRICS)]
    coverage = f"<p>{len(complete)} of {len(data)} verified subjects have all five finite, physically valid readings for parallel coordinates.</p>"
    try:
        import plotly.graph_objects as go
        from plotly.offline import get_plotlyjs
        from plotly.subplots import make_subplots
    except ModuleNotFoundError as exc:
        if exc.name != "plotly":
            raise
        payload = _safe_script_data(
            {
                "points": data,
                "keys": list(METRICS),
                "labels": [LABELS[k] for k in METRICS],
            }
        )
        body = (
            legend
            + '<p>Offline local renderer.</p><div id="pairs"></div><h2>Parallel coordinates</h2>'
            + coverage
            + '<svg id="parallel" viewBox="0 0 960 250" role="img" aria-label="Five verified metrics"></svg>'
            "<p>Brush a metric with its two range handles to highlight the same subjects in every panel.</p>"
            '<div id="filters"></div><p><button id="reset">Reset ranges</button></p>'
            '<p id="count" aria-live="polite"></p><p id="ids"></p>'
            + f'<script type="application/json" id="chart-data">{payload}</script><script>{_FALLBACK_SCRIPT}</script>'
        )
        return (
            prefix + header + body + "</main></html>",
            "self-contained local renderer",
        )

    figure = make_subplots(
        rows=1, cols=3, column_widths=[0.46, 0.27, 0.27], horizontal_spacing=0.10
    )
    for col, (i, j) in enumerate(itertools.combinations(OBJECTIVES, 2), 1):
        figure.add_trace(
            go.Scatter(
                x=[p["values"][i] for p in data],
                y=[p["values"][j] for p in data],
                mode="markers",
                ids=[str(p["id"]) for p in data],
                customdata=[p["id"] for p in data],
                marker={"color": colours, "coloraxis": "coloraxis", "size": 9},
                hovertemplate="Subject %{customdata}<br>%{x}<br>%{y}<extra></extra>",
            ),
            row=1,
            col=col,
        )
        figure.update_xaxes(title_text=LABELS[i], row=1, col=col)
        figure.update_yaxes(title_text=LABELS[j], row=1, col=col)
    figure.update_layout(
        showlegend=False,
        coloraxis={"colorscale": "Viridis", "colorbar": {"title": "CO₂e (kg/t)"}},
        template="plotly_white",
        margin={"l": 60, "r": 70, "t": 30, "b": 70},
        height=420,
    )
    plots = figure.to_html(
        full_html=False,
        include_plotlyjs=False,
        config={"displaylogo": False},
        div_id="pairs",
    )
    if complete:
        dims = [
            dict(label=LABELS[k], values=[p["values"][k] for p in complete])
            for k in METRICS
        ]
        # Plotly's constraint brushes work on the individual axes. Equal-valued
        # dimensions stay in the trace and retain the actual measurement.
        parallels = go.Figure(
            go.Parcoords(
                ids=[str(p["id"]) for p in complete],
                dimensions=dims,
                line={
                    "color": [p["values"][METRICS[2]] for p in complete],
                    "colorscale": "Viridis",
                    "cmin": min(colours),
                    "cmax": max(colours),
                },
            )
        )
        parallels.update_layout(margin={"l": 90, "r": 90, "b": 40, "t": 65}, height=350)
        plots += parallels.to_html(
            full_html=False,
            include_plotlyjs=False,
            config={"displaylogo": False},
            div_id="parallel",
        )
    return (
        prefix
        + header
        + legend
        + "<p>Plotly offline renderer.</p>"
        + coverage
        + "<script>"
        + get_plotlyjs()
        + "</script>"
        + plots
        + "</main></html>"
    ), "Plotly (embedded offline bundle)"


def _ordinary(path: Path, *, directory: bool = False, missing: bool = False) -> bool:
    try:
        info = path.lstat()
    except FileNotFoundError:
        if missing:
            return False
        raise ReportError(f"required report path is missing: {path}") from None
    valid = (
        stat.S_ISDIR(info.st_mode)
        if directory
        else stat.S_ISREG(info.st_mode) and info.st_nlink == 1
    )
    if not valid or getattr(info, "st_file_attributes", 0) & getattr(
        stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0
    ):
        raise ReportError(
            f"expected an ordinary {'directory' if directory else 'file'}: {path}"
        )
    return True


_VIEWS = (PLOT, "hv_history.csv", "basis_sheet.md", "report.md")
_GENERATION = "report_evidence/nominal_report.json"
_PHYSICAL = (
    ("design_basis.json", "design_basis", parse_design_basis),
    ("modelling_register.json", "modelling_register", parse_register),
)
_PHYSICAL_NAMES = tuple(name for name, _, _ in _PHYSICAL)
_OUTPUTS = {*_VIEWS, _GENERATION}
_PENDING = ".nominal-report-pending"


def _digest_file(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def _hash_or_none(path):
    return _digest_file(path) if _ordinary(path, missing=True) else None


def _json_content(value):
    return (
        json.dumps(
            value,
            ensure_ascii=False,
            sort_keys=True,
            allow_nan=False,
            separators=(",", ":"),
        )
        + "\n"
    ).encode("utf-8")


def _sha(body):
    return hashlib.sha256(body).hexdigest()


def _valid_pin(value):
    return (
        isinstance(value, str)
        and len(value) == 64
        and all(c in "0123456789abcdef" for c in value)
    )


def _source_file(folder, pin):
    if not _valid_pin(pin):
        raise ReportError("invalid report source digest")
    return folder / "report_evidence" / "f2" / "sources" / f"{pin}.json"


def _physical_json(raw):
    # Share the design-basis file reader's duplicate-key and finite-number rules.
    return json.loads(
        raw.decode("utf-8"),
        object_pairs_hook=_pairs,
        parse_constant=_no_constant,
        parse_int=_finite_int,
        parse_float=_finite_float,
    )


def _existing_input(path):
    path = ordinary_path(path, allow_missing=True)
    return path.read_bytes() if path.is_file() else None


def _generation_label(front_pin, settings_pin, run_id=None):
    label = f"F1 front SHA256 {front_pin}. Presentation settings SHA256 {settings_pin}."
    return label if run_id is None else label + f" C0 invocation {_cell(run_id)}."


def _saved_generation(folder):
    body = _existing_input(folder / _GENERATION)
    if body is None:
        return None
    envelope = json.loads(body)
    record = envelope["generation"]
    if envelope["sha256"] != _sha(_json_content(record)) or record.get("version") != 1:
        raise ReportError("the report generation receipt failed its content check")
    pins = record["outputs_sha256"]
    if set(pins) != set(_VIEWS) or not _valid_pin(record["front_sha256"]):
        raise ReportError("the report generation has incomplete output pins")
    for name, pin in pins.items():
        if (
            not _valid_pin(pin)
            or _hash_or_none(ordinary_path(folder / name, allow_missing=True)) != pin
        ):
            raise ReportError(f"the report generation does not match {name}")
    source = _existing_input(_source_file(folder, record["source_sha256"]))
    if source is None or _sha(source) != record["source_sha256"]:
        raise ReportError("the original report inputs are absent or have changed")
    stored = json.loads(source)
    if stored["binding"] != record["binding"]:
        raise ReportError("the archived inputs identify a different physical search")
    label = _generation_label(
        record["front_sha256"], record["settings_sha256"], record["presentation_run_id"]
    )
    for view in ("report.md", "basis_sheet.md"):
        text = (folder / view).read_text(encoding="utf-8")
        if (
            label not in text
            or _source_file(folder, record["source_sha256"])
            .relative_to(folder)
            .as_posix()
            not in text
        ):
            raise ReportError(
                f"{view} identifies a different report or physical input generation"
            )
    if _existing_input(folder / _GENERATION) != body:
        raise ReportError("the report generation receipt changed during inspection")
    return record, stored


def report_status(search_folder, *, settings_sha256=None, presentation_run_id=None):
    """Compare the published front with the last fully attributed F2 files without a solve."""
    path = Path(search_folder)
    front_pin = report_pin = None
    try:
        folder = ordinary_path(path, directory=True)
        front = ordinary_path(folder / "pareto_front.json", allow_missing=True)
        front_pin = _hash_or_none(front)
        if any(
            (folder / name).exists() for name in (_PENDING, ".pareto-delivery-pending")
        ):
            raise ReportError(
                "a report publication is unfinished and requires recovery"
            )
        saved = _saved_generation(folder)
        if saved is None:
            if (folder / "report.md").exists():
                return ReportStatus(
                    "unverified",
                    front_pin,
                    None,
                    "The earlier report has no generation receipt.",
                )
            return ReportStatus(
                "missing", front_pin, None, "No report generation has been published."
            )
        record, _ = saved
        report_pin = record["front_sha256"]
        if _hash_or_none(front) != front_pin or any(
            (folder / name).exists() for name in (_PENDING, ".pareto-delivery-pending")
        ):
            raise ReportError(
                "the front or report changed during the consistency check"
            )
        if (
            front_pin != report_pin
            or (
                settings_sha256 is not None
                and settings_sha256 != record["settings_sha256"]
            )
            or (
                presentation_run_id is not None
                and presentation_run_id != record["presentation_run_id"]
            )
        ):
            return ReportStatus(
                "stale",
                front_pin,
                report_pin,
                "The archived report belongs to a different front or presentation.",
            )
        native = record["verified_source_files"]
        if set(native) != {
            "search.json",
            "screening.json",
            "optimizer_config.json",
            LEDGER_NAME,
            "variables.json",
        }:
            raise ReportError("the report does not identify all E3 source files")
        for name, pin in native.items():
            if _hash_or_none(ordinary_path(folder / name, allow_missing=True)) != pin:
                return ReportStatus(
                    "stale",
                    front_pin,
                    report_pin,
                    f"The originating E3 evidence changed at {name}.",
                )
        index = json.loads(front.read_bytes())
        if index.get("verification_sha256") != record["verification_sha256"] or any(
            index.get(key) != record["binding"][key]
            for key in ("search_id", "base_case_id")
        ):
            raise ReportError(
                "the F1 index and report identify different verified sources"
            )
        observed = index.get("observed_cases_sha256")
        # Earlier F2 receipts already pin the entire F1 index, including its
        # original observations. New receipts also record these case hashes directly.
        if (
            not isinstance(observed, dict)
            or record.get("verified_source_cases", observed) != observed
        ):
            raise ReportError(
                "the F1 index and report lack matching original verified-case hashes"
            )
        for subject, pin in observed.items():
            if not re.fullmatch(r"[1-9][0-9]*", subject) or not _valid_pin(pin):
                raise ReportError(
                    "the F1 index has an invalid original verified-case hash"
                )
            name = f"verified/{subject}.hsc"
            if _hash_or_none(ordinary_path(folder / name, allow_missing=True)) != pin:
                return ReportStatus(
                    "stale",
                    front_pin,
                    report_pin,
                    f"The originating verified case changed or is missing at {name}.",
                )
        for name, pin in index["files_sha256"].items():
            if not re.fullmatch(
                r"pareto/point_[1-9][0-9]*\.(?:json|hsc)|recommended\.hsc", name
            ):
                raise ReportError("the F1 index has an unrecognized delivered artifact")
            if _hash_or_none(ordinary_path(folder / name, allow_missing=True)) != pin:
                raise ReportError(f"the published front no longer matches {name}")
        expected = _json_content(
            {"generation": record, "sha256": _sha(_json_content(record))}
        )
        if (
            _hash_or_none(front) != front_pin
            or _existing_input(folder / _GENERATION) != expected
            or any(
                (folder / name).exists()
                for name in (_PENDING, ".pareto-delivery-pending")
            )
        ):
            raise ReportError(
                "the inspected output generation changed during validation"
            )
        return ReportStatus(
            "current",
            front_pin,
            report_pin,
            "The report and its four outputs match this front and presentation.",
        )
    except (ValueError, OSError, TypeError, KeyError) as error:
        return ReportStatus("unverified", front_pin, report_pin, str(error))


def _newer_sibling(folder, entries, base_position):
    positions = {entry["run_id"]: i for i, entry in enumerate(entries)}
    for other in folder.parent.iterdir():
        if other == folder or not _valid_pin(other.name):
            continue
        try:
            path = ordinary_path(other / LEDGER_NAME, allow_missing=True)
            if not path.exists():
                continue
            with path.open("rb") as stream:
                header = stream.readline()
            if not header:
                continue
            if not header.endswith(b"\n"):
                return True
            row = json.loads(header)
            if not isinstance(row, dict):
                return True
        except (OSError, ValueError):
            # Unreadable sibling provenance cannot authenticate mutable root
            # inputs. Independently pinned or archived sources still qualify.
            return True
        if (
            row.get("origin") == "base"
            and positions.get(row.get("run_id"), -1) > base_position
        ):
            # A newer E1 base attributes the sibling search even on early C0
            # records that did not yet record search_id or base_case_id.
            return True
    return False


def _source_context(folder, verification, requested=_PHYSICAL_NAMES):
    run_root = folder.parent.parent
    run = RunFolder(run_root.parent, run_root.name)
    ordinary_path(run.manifest_path)
    try:
        manifest = run.read_manifest()
    except RunFolderError as exc:
        raise ReportError(str(exc)) from exc
    if not isinstance(manifest, dict) or not isinstance(
        manifest.get("invocations"), list
    ):
        raise ReportError(
            "the physical report has no originating C0 invocation manifest"
        )
    entries = manifest["invocations"]
    producers = {r["run_id"] for r in verification.rows}
    base_row = next(row for row in verification.rows if row["origin"] == "base")
    binding = {
        "search_id": verification.search_id,
        "base_case_id": verification.base_case_id,
        "manifest_sha256": verification.identity.manifest_sha256,
        "producer_run_id": base_row["run_id"],
    }
    source_keys = tuple(
        key + suffix
        for name, key, _ in _PHYSICAL
        if name in requested
        for suffix in ("_sha256", "_path")
    )
    names = (
        "base_key",
        "base_case_id",
        "manifest_sha256",
        "search_id",
        "settings_sha256",
        "d1_run_id",
        "base_sha256",
        *source_keys,
    )
    claims = {}
    later = False
    base_position = next(
        i for i, entry in enumerate(entries) if entry["run_id"] == base_row["run_id"]
    )
    for i, entry in enumerate(entries):
        rid = entry["run_id"]
        nested = entry.get("m2") or {}
        if not isinstance(nested, dict):
            if rid in producers:
                raise ReportError(f"malformed C0 M2 attribution for {rid}")
            later |= i > base_position
            continue
        present = {
            k: v for group in (entry, nested) for k, v in group.items() if k in names
        }
        if rid in producers:
            if any(
                key in group and group[key] != binding[key]
                for group in (entry, nested)
                for key in ("search_id", "base_case_id", "manifest_sha256")
            ):
                raise ReportError(
                    f"the producing C0 record {rid} identifies a different physical search"
                )
            if any(k in nested and k in entry and nested[k] != entry[k] for k in names):
                raise ReportError(
                    f"the producing C0 record {rid} has contradictory source attribution"
                )
            if any(key in nested for key in source_keys):
                if (
                    nested.get("purpose") not in ("first-e1", "search")
                    or not isinstance(nested.get("d1_run_id"), str)
                    or not nested["d1_run_id"].strip()
                    or not _valid_pin(nested.get("base_sha256"))
                    or nested.get("settings_sha256") != entry.get("settings_sha256")
                    or any(
                        nested.get(key) != binding[key]
                        for key in ("search_id", "base_case_id", "manifest_sha256")
                    )
                ):
                    raise ReportSourcesUnavailable(
                        [
                            f"The M2 input pins of {rid} lack their producing D1, base, manifest, settings or search attribution."
                        ]
                    )
            for key in source_keys:
                if key not in nested:
                    present.pop(key, None)
            claims[rid] = present
        elif i > base_position:
            # Even an invocation that ends before E1 can have replaced either
            # mutable run-root document. A settings digest (including a weight
            # change) does not attest the physical bytes. C0 source pins or a
            # committed F2 input receipt still establish each document separately.
            later = True
    if set(claims) != producers:
        raise ReportError("a contributing C0 invocation is missing from the run")
    checked_bases = {
        c["base_sha256"] for c in claims.values() if _valid_pin(c.get("base_sha256"))
    }
    if len(checked_bases) > 1:
        raise ReportError(
            "the producing C0 records attribute different D1 base bytes to this search"
        )
    current_manifest = _existing_input(run.path / "spec_manifest.json")
    if current_manifest is not None:
        from sketch2sim.optim.spec_manifest import manifest_sha256

        try:
            later |= (
                manifest_sha256(_physical_json(current_manifest))
                != binding["manifest_sha256"]
            )
        except (TypeError, ValueError, RecursionError):
            # An unavailable current manifest cannot stand in for an older base.
            later = True
    return run, binding, claims, later or _newer_sibling(folder, entries, base_position)


def _candidate_bytes(path, filename, run):
    path = Path(path)
    if not path.is_absolute():
        path = run.path / path
    # Old pointers name data, never commands. Restrict them to the actual
    # project or nominated runs root and the exact declared artifact name.
    if (
        path.name != filename
        or ".." in path.parts
        or not any(
            path.is_relative_to(parent)
            for parent in (Path(__file__).resolve().parents[2], run.path.parent)
        )
    ):
        return None
    return _existing_input(path)


def _register_receipt(prior, w9_source):
    """Combine positive F2 and W9 evidence without assigning a path to a legacy receipt."""
    if w9_source is None:
        return prior
    archive, origin = w9_source
    if prior is not None:
        if prior["sha256"] != archive.parent.name or (
            origin is not None
            and prior.get("origin_path") is not None
            and prior["origin_path"] != origin
        ):
            raise ReportError(
                "the original F2 register conflicts with its authenticated W9 source"
            )
        document = dict(prior)
    else:
        document = {
            "text": ordinary_path(archive).read_bytes().decode("utf-8"),
            "sha256": archive.parent.name,
            "source": "Earlier authenticated W9 assessment",
        }
    if origin is not None:
        document["origin_path"] = origin
    return document


def bind_report_sources(
    search_folder,
    verification,
    *,
    design_basis=None,
    register=None,
    source_paths=None,
    required_documents: Sequence[str] = _PHYSICAL_NAMES,
):
    """Resolve physical inputs against C0 pins, F2 sources and authenticated W9 assessments.

    An initial legacy report uses the run-root files while the recorded context
    still identifies this base/search. Explicit candidate paths require independent
    producer or archived-byte corroboration. A scenario reader may name only
    modelling_register.json. Its resulting proof covers that document alone.
    """
    from sketch2sim.optim.pareto_verification import assert_verification_current
    from sketch2sim.optim.scenario_run import authenticated_register_source

    if (
        not isinstance(required_documents, Sequence)
        or isinstance(required_documents, (str, bytes))
        or not required_documents
        or any(name not in _PHYSICAL_NAMES for name in required_documents)
        or len(set(required_documents)) != len(required_documents)
    ):
        raise ReportError(
            "the requested physical documents must be distinct known filenames"
        )
    requested = tuple(required_documents)
    folder = ordinary_path(Path(search_folder), directory=True)
    assert_verification_current(folder, verification)
    run, binding, claims, later = _source_context(folder, verification, requested)
    saved = _saved_generation(folder)
    archived = saved[1]["documents"] if saved and saved[1]["binding"] == binding else {}
    supplied = {"design_basis": design_basis, "modelling_register": register}
    paths = dict(source_paths or {})
    inputs = [item for item in _PHYSICAL if item[0] in requested]
    aliases = {alias for filename, key, _ in inputs for alias in (filename, key)}
    if "modelling_register.json" in requested:
        aliases.add("register")
    if set(paths) - aliases or any(
        supplied[key] is not None and filename not in requested
        for filename, key, _ in _PHYSICAL
    ):
        raise ReportError(
            "a physical input outside the requested documents was supplied"
        )
    documents, issues, observed_paths, producer_sha256 = {}, [], {}, {}
    w9_source = (
        authenticated_register_source(folder, verification)
        if "modelling_register.json" in requested
        else None
    )
    unpinned_root = False
    for filename, key, validate in inputs:
        digests = [c[key + "_sha256"] for c in claims.values() if key + "_sha256" in c]
        if not all(_valid_pin(p) for p in digests) or len(set(digests)) > 1:
            raise ReportError(f"producing C0 receipts disagree on {filename}")
        pin = next(iter(digests), None)
        if pin:
            producer_sha256[filename] = pin
        prior = archived.get(filename)
        if filename == "modelling_register.json":
            prior = _register_receipt(prior, w9_source)
        if prior and (
            not _valid_pin(prior.get("sha256"))
            or _sha(prior["text"].encode("utf-8")) != prior["sha256"]
        ):
            raise ReportError(f"the earlier {filename} has an invalid input digest")
        if pin and prior and prior["sha256"] != pin:
            raise ReportError(
                f"the earlier {filename} disagrees with its producing C0 receipt"
            )
        expected = pin or (prior["sha256"] if prior else None)
        aliases = (
            (filename, key, "register")
            if key == "modelling_register"
            else (filename, key)
        )
        candidates = {
            Path(paths[alias]) for alias in aliases if paths.get(alias) is not None
        }
        if len(candidates) > 1:
            raise ReportError(f"conflicting explicit paths for {filename}")
        candidate_path = next(iter(candidates), None)
        if candidate_path is not None:
            raw = _candidate_bytes(candidate_path, filename, run)
            if raw is None or expected is None or _sha(raw) != expected:
                raise ReportError(
                    f"supplied historical {filename} lacks matching physical source evidence"
                )
            source = prior["source"] if prior else "Originating C0 input digest"
            observed_paths[filename] = candidate_path
        elif prior:
            raw, source = prior["text"].encode("utf-8"), prior["source"]
            if (
                filename == "modelling_register.json"
                and w9_source
                and filename not in archived
            ):
                observed_paths[filename] = w9_source[0]
        else:
            raw = None
            hints = [
                c[key + "_path"]
                for c in claims.values()
                if pin and c.get(key + "_path")
            ]
            for path in [*hints, run.path / filename]:
                body = _candidate_bytes(path, filename, run)
                if body is not None and ((_sha(body) == pin) if pin else not later):
                    raw = body
                    observed_paths[filename] = path
                    unpinned_root |= pin is None
                    break
            source = (
                "Originating C0 input digest"
                if pin
                else "Run-root input for the recorded physical search"
            )
        if raw is None:
            issues.append(
                f"F2 requires {filename} for base {binding['base_case_id']}. "
                + (
                    f"Original SHA256 {pin} is unavailable."
                    if pin
                    else "No independently bound historical bytes remain."
                    if later
                    else f"The run-root source is missing at {run.path / filename}."
                )
            )
            continue
        try:
            obj = _physical_json(raw)
        except (ValueError, RecursionError) as exc:
            issues.append(f"F2 requires valid {filename}. {exc}")
            continue
        if supplied[key] is not None and obj != _plain(_mapping(supplied[key])):
            raise ReportError(
                f"supplied basis or register differs from the run's bound {filename}"
            )
        try:
            validate(obj)
        except ValueError as exc:
            raise ReportSourcesUnavailable(
                [f"Received invalid {filename} for the physical search: {exc}"]
            ) from exc
        document = {"text": raw.decode("utf-8"), "sha256": _sha(raw), "source": source}
        if filename == "modelling_register.json":
            base_claim = claims[binding["producer_run_id"]]
            origin = base_claim.get("modelling_register_path")
            prior_origin = prior.get("origin_path") if prior else None
            if origin and prior_origin and origin != prior_origin:
                raise ReportError(
                    "the archived register path disagrees with the originating search"
                )
            if (
                origin
                and base_claim.get("modelling_register_sha256") == document["sha256"]
            ):
                if (
                    not isinstance(origin, str)
                    or Path(origin).name != filename
                    or ".." in Path(origin).parts
                ):
                    raise ReportError("invalid originating modelling register path")
                document["origin_path"] = origin
            elif prior_origin:
                document["origin_path"] = prior_origin
            if (
                any(e.get("class") == "costing_gap" for e in obj["entries"])
                and "origin_path" not in document
            ):
                issues.append(
                    "A report-only costing gap requires the register path and SHA256 frozen by the originating search."
                )
                continue
        documents[filename] = document
    if issues:
        raise ReportSourcesUnavailable(
            issues, binding=binding, anchors=claims, producer_sha256=producer_sha256
        )
    return ReportSources(
        binding, documents, claims, observed_paths, unpinned_root, w9_source
    )


def _store_sources(folder, sources):
    body = _json_content({"binding": sources.binding, "documents": sources.documents})
    pin = _sha(body)
    target = _source_file(folder, pin)
    for parent in (
        folder / "report_evidence",
        folder / "report_evidence" / "f2",
        target.parent,
    ):
        if not _ordinary(parent, directory=True, missing=True):
            parent.mkdir()
    previous = _existing_input(target)
    if previous is not None:
        if previous != body:
            raise ReportError("the immutable report source receipt changed")
        return pin
    # F2 has the search's presentation lock. Neither interleaved generation
    # nor a crashed write can overwrite an existing immutable object.
    with tempfile.TemporaryDirectory(dir=target.parent, prefix=".f2-inputs-") as temp:
        staged = Path(temp) / "source.json"
        with staged.open("xb") as file:
            file.write(body)
            file.flush()
            os.fsync(file.fileno())
        try:
            # Windows rename refuses an existing destination atomically; on POSIX use a no-replace link.
            if os.name == "nt":
                os.rename(staged, target)
            else:
                os.link(staged, target)
        except FileExistsError:
            if _existing_input(target) != body:
                raise ReportError("concurrent immutable report inputs differ") from None
    return pin


def _retire(pending):
    # Once the directory has a fresh temporary name, a killed cleanup cannot
    # leave a half-deleted journal that the next invocation mistakes for live.
    with tempfile.TemporaryDirectory(
        dir=pending.parent, prefix=".nominal-retired-"
    ) as stage:
        os.replace(pending, Path(stage) / "retired")


def _rollback(folder):
    pending = folder / _PENDING
    if not _ordinary(pending, directory=True, missing=True):
        return
    _ordinary(pending / "bundle.json")
    changes = read_json(pending / "bundle.json")
    if not isinstance(changes, dict) or not changes or not set(changes) <= _OUTPUTS:
        raise ReportError("unrecognized unfinished F2 publication")
    restore = []
    for name, hashes in changes.items():
        target = folder / name
        if target.parent != folder:
            _ordinary(target.parent, directory=True)
        if not isinstance(hashes, list) or len(hashes) != 2:
            raise ReportError("invalid F2 publication journal")
        old, new = hashes
        current = _hash_or_none(target)
        if current == old:
            continue
        if current != new:
            raise ReportError(
                f"unfinished report target was changed externally: {name}"
            )
        backup = pending / (target.name + ".old")
        if old is not None and (_hash_or_none(backup) != old or old == new):
            raise ReportError(f"the previous report bytes cannot be proved for {name}")
        restore.append((target, backup, old))
    for target, backup, old in reversed(restore):
        if old is None:
            target.unlink()
        else:
            os.replace(backup, target)
    _retire(pending)


def _publish(folder: Path, contents: Mapping[str, str], *, validate=None) -> None:
    """Under F1's publication lock, replace report.md last and recover interrupted writes."""
    if not set(contents) <= _OUTPUTS or not contents:
        raise ReportError("unexpected nominal report output")
    _rollback(folder)
    plots = folder / "plots"
    if not _ordinary(plots, directory=True, missing=True):
        plots.mkdir()
    pending = folder / _PENDING
    with tempfile.TemporaryDirectory(dir=folder, prefix=".nominal-report-") as staging:
        directory = Path(staging) / "bundle"
        directory.mkdir()
        changes = {}
        for name, content in contents.items():
            target = ordinary_path(folder / name, allow_missing=True)
            new = directory / (target.name + ".new")
            with new.open("x", encoding="utf-8", newline="\n") as handle:
                handle.write(content.rstrip() + "\n")
                handle.flush()
                os.fsync(handle.fileno())
            old_digest = _hash_or_none(target)
            if old_digest is not None:
                shutil.copyfile(target, directory / (target.name + ".old"))
            changes[name] = [old_digest, _digest_file(new)]
        with (directory / "bundle.json").open("x", encoding="ascii") as log:
            json.dump(changes, log)
            log.flush()
            os.fsync(log.fileno())
        os.replace(directory, pending)
        try:
            if validate is not None:
                validate()
            for name, (old, new_hash) in changes.items():
                target = ordinary_path(folder / name, allow_missing=True)
                if _hash_or_none(target) != old:
                    raise ReportError(
                        f"report target changed during publication: {name}"
                    )
                if new_hash != old:
                    os.replace(pending / (target.name + ".new"), target)
            if validate is not None:
                validate()
        except BaseException:
            _rollback(folder)
            raise
        _retire(pending)


def _source_records(
    verification, delivery, folder, settings, variables, search_record, screening
):
    from sketch2sim.optim.evaluator import search_identity
    from sketch2sim.optim.settings import settings_sha256

    stored = SearchRecord(folder).data
    if search_record is not None:
        snapshot = (
            search_record.data
            if isinstance(search_record, SearchRecord)
            else search_record
        )
        if _plain(snapshot) != stored:
            raise ReportError("the supplied search record is stale")
    if (
        delivery.search_id != verification.search_id
        or stored.get("search_id") != verification.search_id
    ):
        raise ReportError("report evidence belongs to different searches")
    if delivery.base_case_id != verification.base_case_id:
        raise ReportError("front and verification have different base identities")
    if any(
        key in stored and stored[key] != observed
        for key, observed in (
            ("epsilon", verification.epsilon),
            ("epsilon_g", verification.epsilon_g),
        )
    ):
        raise ReportError("stored calibration disagrees with the current verification")
    if settings.get("sha256") != settings_sha256(settings):
        raise ReportError("resolved settings have a stale hash")
    producing = verification.identity
    if producing is None:
        raise ReportError("verification has no authenticated A11b source identity")
    identity = search_identity(producing.manifest_sha256, variables, settings)
    if identity != producing or identity.search_id != verification.search_id:
        raise ReportError(
            "answered variables and settings do not match the authenticated producing search"
        )
    for key, value in producing.as_dict().items():
        if key in stored and stored[key] != value:
            raise ReportError(
                f"stored {key} differs from the authenticated source identity"
            )
    if _plain(Ledger(folder).rows) != _plain(verification.rows):
        raise ReportError(
            "the current nominal ledger differs from the verification snapshot"
        )
    if any(
        row.get("base_case_id") != verification.base_case_id
        for row in verification.rows
    ):
        raise ReportError("foreign base in the verification snapshot")
    verified = {p.subject["eval_id"]: p for p in verification.front}
    source = {r["eval_id"]: r for r in verification.rows}
    if len(verified) != len(verification.front) or set(verified) != {
        p["eval_id"] for p in delivery.points
    }:
        raise ReportError("delivered point set differs from F1’s verified subjects")
    for point in delivery.points:
        idx = point["eval_id"]
        p = verified[idx]
        if (
            source.get(idx) != p.subject
            or source.get(p.verify["eval_id"]) != p.verify
            or p.verify.get("origin") != "verify"
            or p.verify.get("verifies") != idx
            or point["metrics_verified"] != p.verify.get("metrics")
            or point["metrics_search"] != p.subject.get("metrics")
            or set(point["at_limit"]) != set(p.at_limit)
        ):
            raise ReportError(
                f"subject {idx} does not match the current cold-verification evidence"
            )
    if delivery.selection.get("weights") != {
        k: _num(v) for k, v in settings.get("run", {}).get("weights", {}).items()
    }:
        raise ReportError("current weights require a new F1 delivery")
    stored_screening = read_json(folder / "screening.json")
    if screening is None:
        screening = stored_screening or {}
    elif _plain(screening) != (stored_screening or {}):
        raise ReportError("screening evidence differs from the stored phase-0 result")
    return stored, screening


def write_report(
    search_folder: str | os.PathLike,
    verification: VerificationResult,
    delivery: FrontDelivery,
    *,
    settings: Mapping,
    design_basis: Mapping | None = None,
    register: Mapping | None = None,
    variables,
    screening: Mapping | None = None,
    search_record: Mapping | SearchRecord | None = None,
    spec_edits: Sequence[Mapping] = (),
    unused_answers: Sequence[Any] = (),
    estimate: Mapping | None = None,
    evidence_dir: str | os.PathLike | None = None,
    publication_owner=None,
    report_sources: ReportSources | None = None,
    source_paths: Mapping | None = None,
    presentation_run_id: str | None = None,
    validate_run_records=None,
) -> ReportFiles:
    """Regenerate F2 artifacts from a completed nominal delivery and established evidence.

    The caller owns the frozen D1.2 edits, unused answers, design basis and
    modelling register for this invocation. A changed presentation first
    regenerates F1's delivery. Passing an earlier delivery is refused.
    """
    from sketch2sim.optim.pareto_delivery import (
        finance_sensitivities,
        plausibility_findings,
        presentation_lock,
    )
    from sketch2sim.optim.pareto_verification import assert_verification_current
    from sketch2sim.optim.scenario_evidence import (
        publish_scenario_report,
        scenario_report,
    )
    from sketch2sim.optim.scenario_run import authenticated_register_source

    folder = Path(search_folder)
    _ordinary(folder, directory=True)
    settings, variables = map(_mapping, (settings, variables))
    with presentation_lock(
        folder,
        expected=delivery,
        verification=verification,
        evaluator=publication_owner,
    ):
        _rollback(folder)
        for file in ("search.json", LEDGER_NAME, "screening.json"):
            _ordinary(folder / file, missing=(file != "search.json"))
        record, screening = _source_records(
            verification,
            delivery,
            folder,
            settings,
            variables,
            search_record,
            screening,
        )
        if report_sources is not None and source_paths is None:
            source_paths = {
                name: path
                for name, path in report_sources.observed_paths.items()
                if Path(path) != folder.parent.parent / name
            }
        sources = bind_report_sources(
            folder,
            verification,
            design_basis=design_basis,
            register=register,
            source_paths=source_paths,
        )
        if report_sources is not None and (
            report_sources.binding != sources.binding
            or report_sources.documents != sources.documents
            or report_sources.anchors != sources.anchors
        ):
            raise ReportError(
                "the previously bound report inputs no longer match the producing records"
            )
        basis, register = sources.design_basis, sources.register
        front_file = ordinary_path(folder / "pareto_front.json")
        front_pin = _digest_file(front_file)

        def validate_sources():
            if validate_run_records is not None:
                validate_run_records()
            assert_verification_current(folder, verification)
            run, binding, claims, later = _source_context(folder, verification)
            if (
                binding != sources.binding
                or claims != sources.anchors
                or authenticated_register_source(folder, verification)
                != sources.w9_register
                or (sources.unpinned_root and later)
                or _digest_file(ordinary_path(front_file)) != front_pin
            ):
                raise ReportError(
                    "the F1 front or its producing C0 input attribution changed"
                )
            for name, path in sources.observed_paths.items():
                raw = _candidate_bytes(path, name, run)
                if raw is None or _sha(raw) != sources.documents[name]["sha256"]:
                    raise ReportError(
                        f"the physical report input changed during publication: {name}"
                    )
            if presentation_run_id is not None:
                snapshots = verified_invocation_settings(
                    run,
                    (),
                    verification.identity,
                    current_run_id=presentation_run_id,
                    base_case_id=verification.base_case_id,
                )
                if snapshots[presentation_run_id]["sha256"] != settings["sha256"]:
                    raise ReportError("the selected C0 presentation snapshot changed")

        validate_sources()
        sel = delivery.selection
        recommended = [
            p for p in delivery.points if p["eval_id"] in delivery.recommended_ids
        ]
        required = [
            v["id"]
            for v in variables.get("constraints", ())
            if v.get("kind") == "outcome"
        ]
        hv_csv = _hv_history(
            verification.rows,
            verification.base_case_id,
            record.get("reference_point"),
            required,
        )
        diagnosis = design_diagnostics(verification.rows, verification.base_case_id)
        scenarios = scenario_report(
            points=delivery.points,
            recommended_ids=delivery.recommended_ids,
            tac_minimal_ids=delivery.tac_minimal_ids,
            ideal=sel["ideal"],
            nadir=sel["nadir"],
            weights=sel["weights"],
            register=register,
            evidence_dir=evidence_dir
            if evidence_dir is not None
            else folder / "report_evidence",
            verify_rows=verification.rows,
            epsilon=verification.epsilon,
            search_id=verification.search_id,
            case_hashes=delivery.files_sha256,
            asf_alternatives=sel.get("asf_alternatives"),
            estimate_basis=estimate,
        )
        scenarios["custody"]["source_register"] = sources.register_origin
        _qualify_scenarios(scenarios)
        opening = format_basis(
            design_basis=basis,
            register=register,
            variables=variables,
            settings=settings,
            screening=screening,
            recommended=recommended,
            estimate=scenarios.get("estimate_basis"),
        )
        reactor_shells = _reactor_shell_comparison(verification, settings, sources)
        if reactor_shells:
            opening += "\n\n" + reactor_shells
        findings = plausibility_findings(verification, variables, screening)
        flags = _flags_section(findings)
        title = "# Nominal process optimization"
        basis_sheet = "# Process design basis\n\n" + opening + "\n\n" + flags
        chart, renderer = _plots(delivery.points, status=verification.status)
        estimates, charts_table = _scenario_estimates(scenarios)
        if charts_table:
            chart = chart.replace("</main>", charts_table + "</main>", 1)
        # The optional evidence source is read-only. The immutable receipt is
        # always published alongside this search's own report.
        receipt_root = folder / "report_evidence"
        for part in (
            receipt_root,
            receipt_root / "w9",
            receipt_root / "w9" / "reports",
        ):
            _ordinary(part, directory=True, missing=True)
        receipt = (
            publish_scenario_report(receipt_root, scenarios)
            .relative_to(folder)
            .as_posix()
        )
        # Formula/ranking still belongs to F1. F2 uses verified values and
        # does not run a solver, an economic reassessment or a narrative model.
        diagnostic = _verification_section(verification, delivery, record)
        results = _front_section(
            delivery, settings, finance_sensitivities(delivery, settings), variables
        )
        pieces = [title, opening]
        pieces.extend(
            [results, diagnostic] if delivery.points else [diagnostic, results]
        )
        pieces.extend(
            (
                flags,
                _engineering_section(verification),
                _design_section(diagnosis),
                _section(
                    "Hypervolume and plots",
                    "The CSV has one row per paid search evaluation. Each value uses the feasible archive and the frozen reference in native objective units. "
                    "A missing reference leaves the value blank. Frozen reference and rule.\n\n"
                    + _kv(record.get("reference_point")),
                    "[Hypervolume history](hv_history.csv) · [Verified-front plots](plots/fronts.html)\n\nRenderer. "
                    + renderer
                    + ".",
                ),
                _scenario_section(
                    scenarios,
                    receipt,
                    estimates,
                    products=basis.get("components", {}).get("products", ()),
                ),
                _section(
                    "Run records",
                    "### D1.2 specification edits\n\n" + _kv(spec_edits),
                    "### Unused answers\n\n" + _kv(unused_answers),
                ),
            )
        )
        _source_records(
            verification, delivery, folder, settings, variables, record, screening
        )
        source_pin = _store_sources(folder, sources)
        generation_label = _generation_label(
            front_pin, settings["sha256"], presentation_run_id
        )
        provenance = _section(
            "Report provenance",
            generation_label,
            _table(
                ["Source search", "Frozen register path", "Register file SHA-256"],
                [
                    (
                        sources.binding["search_id"],
                        sources.register_origin["path"] or "Original path unavailable",
                        sources.register_origin["sha256"],
                    )
                ],
            ),
            "[Generation and output hashes]("
            + _GENERATION
            + ") · [Original basis and register]("
            + _source_file(folder, source_pin).relative_to(folder).as_posix()
            + ").",
        )
        chart = chart.replace(
            "</main>",
            "<footer><p>"
            + html.escape(generation_label)
            + '</p><a href="../'
            + _GENERATION
            + '">Generation and output hashes</a></footer></main>',
            1,
        )
        contents = {
            PLOT: chart,
            "hv_history.csv": hv_csv,
            "basis_sheet.md": basis_sheet + "\n\n" + provenance,
            "report.md": "\n\n".join([*pieces, provenance]),
        }
        generation = {
            "version": 1,
            "binding": sources.binding,
            "front_sha256": front_pin,
            "verification_sha256": delivery.verification_sha256,
            "verified_source_files": dict(verification.generation.files),
            "verified_source_cases": {
                str(subject): digest
                for subject, digest in verification.generation.cases
            },
            "source_sha256": source_pin,
            "presentation_run_id": presentation_run_id,
            "settings_sha256": settings["sha256"],
            "outputs_sha256": {
                name: _sha((content.rstrip() + "\n").encode("utf-8"))
                for name, content in contents.items()
            },
        }
        contents[_GENERATION] = _json_content(
            {"generation": generation, "sha256": _sha(_json_content(generation))}
        ).decode()
        _publish(folder, contents, validate=validate_sources)
    return ReportFiles(
        folder / "report.md",
        folder / "basis_sheet.md",
        folder / "hv_history.csv",
        folder / PLOT,
        renderer,
    )


# -- F2 for a base made by the chain (brief A-S1, intake, task 5; additive) -------------------

CHAIN_LEFT_OUT: tuple[tuple[str, str], ...] = (
    (
        "Reactor shell costing comparison",
        "Left out: it reads the modelling register's shell entries, and a base made by the "
        "chain carries no modelling register.",
    ),
    (
        "Register entries of the basis",
        "Left out: a base made by the chain carries no modelling register; the agents' "
        "choices are in the base folder's hand-over note (handover.json).",
    ),
    (
        "Scenario sections",
        "Left out: they read a case's hand-written register and its scenario study, which "
        "a base made by the chain does not have.",
    ),
)
"""The sections of :func:`write_report` that only a case's hand-written files can give,
each with the one line that says why it is left out of :func:`write_chain_report`."""


def chain_basis_section(basis: Mapping, variables: Mapping) -> str:
    """The basis of a chain run, from its base folder (the hand-over note and the gate
    inputs): the label, the package and the components, the values by origin, the agents'
    choices, and the searched variables with their bounds."""
    choices = [c for c in basis.get("choices") or () if isinstance(c, Mapping)]
    rows = [
        (v.get("id"), v.get("lower"), v.get("initial"), v.get("upper"), "held" if v.get("opposed_by") == [] else "searched")
        for v in variables.get("variables") or ()
        if isinstance(v, Mapping)
    ]
    return _section(
        "Process basis",
        _kv(
            {
                "label": basis.get("label"),
                "remark": basis.get("remark"),
                "book": basis.get("book"),
                "property package": basis.get("package"),
                "components": ", ".join(map(str, basis.get("components") or ())),
            }
        ),
        "### Values by origin\n\n"
        + _table(
            ["Origin", "Values"],
            sorted((k, v) for k, v in (basis.get("origin_counts") or {}).items()),
        ),
        "### Choices of the agents\n\n"
        + _table(
            ["Choice", "Value", "Reason", "Call"],
            [(c.get("what"), c.get("value"), c.get("reason"), c.get("call_id")) for c in choices],
        ),
        "### Variables\n\n"
        + _table(["Variable", "Lower", "Base", "Upper", "Searched"], rows),
        _removals_section(basis),
    )


def _removals_section(basis: Mapping) -> str:
    """One line per unit whose drawn energy stream D0 removed with a substitution of its
    closed list (the hand-over note's ``d0_removed_energy_streams``, amendment 23, R40); a
    unit built adiabatic (a reactor built as adiabatic beds) says so."""
    title = "### Energy streams removed by D0\n\n"
    removed = basis.get("d0_removed_energy_streams")
    if not isinstance(removed, list):
        return title + (
            "Not recorded: this base's hand-over note was exported before the note named "
            "them (amendment 23)."
        )
    lines = []
    for entry in removed:
        if not isinstance(entry, Mapping):
            continue
        streams = [str(s) for s in entry.get("energy_streams") or ()]
        noun = "energy stream" if len(streams) == 1 else "energy streams"
        built = ", ".join(map(str, entry.get("to") or ())) or "its substitute"
        what = f"its drawn {noun} {', '.join(streams)} removed by D0"
        adiabatic = "built adiabatic; " if entry.get("adiabatic") is True else ""
        lines.append(f"- {entry.get('unit_id')} ({built}): {adiabatic}{what}")
    return title + ("\n".join(lines) if lines else "None: D0 removed no drawn energy stream.")


def write_chain_report(
    search_folder: str | os.PathLike,
    verification: VerificationResult,
    delivery: FrontDelivery,
    *,
    settings: Mapping,
    variables: Mapping,
    basis: Mapping,
    screening: Mapping | None = None,
    search_record: Mapping | SearchRecord | None = None,
) -> ReportFiles:
    """F2's four views for a run on a base made by the chain, without
    ``design_basis.json`` and ``modelling_register.json``: ``report.md``,
    ``basis_sheet.md``, ``hv_history.csv`` and the plots. The basis section takes the
    package, the components and the agents' choices from the base folder (``basis``, made
    by the caller from ``handover.json`` and the gate inputs); the sections of
    :data:`CHAIN_LEFT_OUT` are left out, each with one line that says why. The front, the
    verification, the flags, the engineering and design sections and the hypervolume
    history are :func:`write_report`'s own. Nothing is solved."""
    from sketch2sim.optim.pareto_delivery import (
        finance_sensitivities,
        plausibility_findings,
        presentation_lock,
    )
    from sketch2sim.optim.pareto_verification import assert_verification_current

    folder = Path(search_folder)
    _ordinary(folder, directory=True)
    settings, variables = map(_mapping, (settings, variables))
    with presentation_lock(folder, expected=delivery, verification=verification, evaluator=None):
        _rollback(folder)
        for file in ("search.json", LEDGER_NAME, "screening.json"):
            _ordinary(folder / file, missing=(file != "search.json"))
        record, screening = _source_records(
            verification, delivery, folder, settings, variables, search_record, screening
        )
        front_file = ordinary_path(folder / "pareto_front.json")
        front_pin = _digest_file(front_file)

        def validate_sources():
            assert_verification_current(folder, verification)
            if _digest_file(ordinary_path(front_file)) != front_pin:
                raise ReportError("the F1 front changed during publication")

        validate_sources()
        required = [v["id"] for v in variables.get("constraints", ()) if v.get("kind") == "outcome"]
        hv_csv = _hv_history(
            verification.rows, verification.base_case_id, record.get("reference_point"), required
        )
        diagnosis = design_diagnostics(verification.rows, verification.base_case_id)
        opening = chain_basis_section(basis, variables)
        findings = plausibility_findings(verification, variables, screening)
        flags = _flags_section(findings)
        chart, renderer = _plots(delivery.points, status=verification.status)
        diagnostic = _verification_section(verification, delivery, record)
        results = _front_section(
            delivery, settings, finance_sensitivities(delivery, settings), variables
        )
        left_out = _section(
            "Sections left out for a base made by the chain",
            "\n".join(f"- {title}. {why}" for title, why in CHAIN_LEFT_OUT),
        )
        pieces = ["# Nominal process optimization", opening]
        pieces.extend([results, diagnostic] if delivery.points else [diagnostic, results])
        pieces.extend(
            (
                flags,
                _engineering_section(verification),
                _design_section(diagnosis),
                _section(
                    "Hypervolume and plots",
                    "The CSV has one row per paid search evaluation. Each value uses the "
                    "feasible archive and the frozen reference in native objective units. "
                    "A missing reference leaves the value blank. Frozen reference and rule.\n\n"
                    + _kv(record.get("reference_point")),
                    "[Hypervolume history](hv_history.csv) · [Verified-front plots](plots/fronts.html)\n\nRenderer. "
                    + renderer
                    + ".",
                ),
                left_out,
            )
        )
        contents = {
            PLOT: chart,
            "hv_history.csv": hv_csv,
            "basis_sheet.md": "# Process design basis\n\n" + opening + "\n\n" + flags,
            "report.md": "\n\n".join(pieces),
        }
        _publish(folder, contents, validate=validate_sources)
    return ReportFiles(
        folder / "report.md",
        folder / "basis_sheet.md",
        folder / "hv_history.csv",
        folder / PLOT,
        renderer,
    )
