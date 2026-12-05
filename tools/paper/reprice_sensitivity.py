"""An offline check of the screening CapEx on stored rows (sprint stream P-S1, script 4).

Run from the repository with
``python -m tools.paper.reprice_sensitivity RUN --out DIR [--draws 1000] [--seed 1]``.

The screening CapEx is a study estimate: the textbook gives about -25 % to +40 % on a
plant total for an estimate of this kind (amendment 1). This script asks whether the
delivered epsilon-front would change if the cost curves of whole equipment classes were off by
that much. It reprices the rows that are stored, with no simulator and no model:

- every item of a row keeps its stored bare-module cost (A-S2's
  ``e2_breakdown.capex_screening_items``); an item's class is its ``equipment_class``;
- a row's repriced CapEx is its own total-module factor (its stored CapEx over its
  bare-module sum) times the sum of its items' costs, each scaled by its class's
  factor; OpEx and CO2e stay as stored;
- one class at a time is scaled by ``LOW`` and by ``HIGH``; then ``--draws`` random
  draws scale every class independently, uniformly between ``LOW`` and ``HIGH``, from
  a fixed seed;
- the rows compared are the feasible converged search rows with the three objectives
  and every item priced (the set F1 builds its front from), with their search values;
  a front point "stays" in a draw when none of those rows dominates it after the
  repricing (all objectives minimized). The share is also given against the front
  points alone;
- for each front point, the share of its CapEx that comes from items priced at the
  edge of a cost curve, from items priced as parallel equal units, and from either.

Outputs (``--out``, outside the run folder): ``reprice_points.csv`` (per front point:
the shares that stay, the nominal check, the edge and parallel shares),
``reprice_one_at_a_time.csv``, ``reprice_classes.csv``, ``reprice_report.md`` and
``reprice_manifest.json`` (inputs, settings, outputs with SHA-256).
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np

if __package__ in (None, ""):  # run as a file: make ``tools.paper`` importable
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from tools.paper import load_run as lr  # noqa: E402

__all__ = [
    "DRAWS",
    "HIGH",
    "LOW",
    "Candidate",
    "RepriceError",
    "Result",
    "candidates_of",
    "main",
    "reprice",
    "stays",
]

LOW = 0.75
"""DEFAULT: the study estimate's lower accuracy bound, -25 % (Turton et al., Analysis,
Synthesis and Design of Chemical Processes, 4th ed., section 7.1, as amendment 1 and
A-S2's progress note quote it); the factor named in this stream's brief."""
HIGH = 1.4
"""DEFAULT: the upper bound, +40 % (same source)."""
DRAWS = 1000
"""The number of random draws named in this stream's brief ("about 1000")."""
SEED = 1
"""The fixed seed of the draws (a setting of this check, recorded in its outputs)."""


class RepriceError(ValueError):
    """A run that this check cannot reprice (exit 2)."""


@dataclass(frozen=True)
class Candidate:
    """One stored row as the check sees it."""

    eval_id: int
    capex: float
    opex: float
    co2e: float
    factor: float
    """The row's total-module factor: its CapEx over its bare-module sum."""
    by_class: dict[str, float]
    """Bare-module cost by equipment class."""
    edge: float
    parallel: float
    flagged: float
    """Bare-module cost of the items priced at a curve edge, as parallel units, either."""
    bare: float


@dataclass
class Result:
    classes: list[str]
    candidates: list[Candidate]
    points: list[dict[str, Any]]
    one_at_a_time: list[dict[str, Any]]
    class_rows: list[dict[str, Any]]
    settings: dict[str, Any]
    notes: list[str] = field(default_factory=list)


def candidates_of(tables: lr.RunTables) -> tuple[list[Candidate], list[str]]:
    """The feasible converged search rows whose every item is priced."""
    notes: list[str] = []
    out = []
    for e in tables.search_evaluations():
        if not (e["converged"] and e["feasible"]) or any(e[k] is None for k in lr.OBJECTIVES):
            continue
        row = tables.rows.get(e["eval_id"])
        items = lr.item_lines(row) if row is not None else []
        if not items or any(i["bare_module_MUSD"] is None for i in items):
            notes.append(f"row {e['eval_id']}: no complete screening items; left out of the comparison")
            continue
        bare = math.fsum(i["bare_module_MUSD"] for i in items)
        if bare <= 0:
            notes.append(f"row {e['eval_id']}: a bare-module sum of 0; left out")
            continue
        by_class: dict[str, float] = {}
        for i in items:
            name = str(i["equipment_class"])
            by_class[name] = by_class.get(name, 0.0) + i["bare_module_MUSD"]
        edge = math.fsum(i["bare_module_MUSD"] for i in items if i["edge"])
        parallel = math.fsum(
            i["bare_module_MUSD"]
            for i in items
            if isinstance(i["parallel_units"], int) and i["parallel_units"] > 1
        )
        flagged = math.fsum(
            i["bare_module_MUSD"]
            for i in items
            if i["edge"] or (isinstance(i["parallel_units"], int) and i["parallel_units"] > 1)
        )
        out.append(
            Candidate(
                eval_id=int(e["eval_id"]),
                capex=float(e["capex_MUSD"]),
                opex=float(e["opex_MUSD_y"]),
                co2e=float(e["co2e_kg_t"]),
                factor=float(e["capex_MUSD"]) / bare,
                by_class=by_class,
                edge=edge,
                parallel=parallel,
                flagged=flagged,
                bare=bare,
            )
        )
    return out, notes


def repriced(matrix: np.ndarray, factors: np.ndarray, scales: np.ndarray) -> np.ndarray:
    """CapEx of every row (columns) under every scale vector (rows of ``scales``)."""
    return (scales @ matrix.T) * factors[np.newaxis, :]


def stays(
    capex: np.ndarray,
    opex: np.ndarray,
    co2e: np.ndarray,
    index: int,
    among: np.ndarray,
) -> np.ndarray:
    """For each draw (row of ``capex``): no row of ``among`` (a boolean mask over the
    columns) dominates column ``index``; OpEx and CO2e are the same in every draw."""
    others = among.copy()
    others[index] = False
    weak = others & (opex <= opex[index]) & (co2e <= co2e[index])
    better_elsewhere = (opex < opex[index]) | (co2e < co2e[index])
    own = capex[:, index : index + 1]
    dominated = weak[np.newaxis, :] & (
        ((capex <= own) & better_elsewhere[np.newaxis, :]) | (capex < own)
    )
    return ~dominated.any(axis=1)


def reprice(
    tables: lr.RunTables,
    *,
    draws: int = DRAWS,
    seed: int = SEED,
    low: float = LOW,
    high: float = HIGH,
) -> Result:
    if not (0 < low < 1 < high and math.isfinite(high)):
        raise RepriceError(f"the factors must satisfy 0 < low < 1 < high, not {low} and {high}")
    if draws < 1:
        raise RepriceError("--draws is at least 1")
    front = [p for p in tables.front if p["verified"]]
    if not front:
        hidden = tables.facts.get("front_not_shown")  # amendment 165, 165.6, item 2
        raise RepriceError(
            f"{tables.facts['run_name']}: no point of a delivered epsilon-front to check" + (f" ({hidden})" if hidden else "")
        )
    cands, notes = candidates_of(tables)
    index = {c.eval_id: i for i, c in enumerate(cands)}
    reachable = [p for p in front if p["eval_id"] in index]
    for p in front:
        if p["eval_id"] not in index:
            notes.append(f"front point {p['eval_id']}: its search row cannot be repriced")
    if not reachable:
        raise RepriceError("no front point can be repriced (no complete screening items)")
    classes = sorted({name for c in cands for name in c.by_class})
    matrix = np.array([[c.by_class.get(name, 0.0) for name in classes] for c in cands])
    factors = np.array([c.factor for c in cands])
    opex = np.array([c.opex for c in cands])
    co2e = np.array([c.co2e for c in cands])
    everyone = np.ones(len(cands), dtype=bool)
    on_front = np.zeros(len(cands), dtype=bool)
    for p in reachable:
        on_front[index[p["eval_id"]]] = True

    nominal = repriced(matrix, factors, np.ones((1, len(classes))))
    if not np.allclose(nominal[0], [c.capex for c in cands], rtol=1e-9, atol=0.0):
        raise RepriceError("the stored CapEx is not the factor times the items' sum")
    on_front_at_stored = {
        p["eval_id"]: bool(stays(nominal, opex, co2e, index[p["eval_id"]], everyone)[0]) for p in reachable
    }
    single = []
    for k, name in enumerate(classes):
        for factor in (low, high):
            scales = np.ones((1, len(classes)))
            scales[0, k] = factor
            capex = repriced(matrix, factors, scales)
            for p in reachable:
                i = index[p["eval_id"]]
                single.append(
                    {
                        "equipment_class": name,
                        "factor": factor,
                        "eval_id": p["eval_id"],
                        "capex_nominal": cands[i].capex,
                        "capex_repriced": float(capex[0, i]),
                        "change_pct": 100.0 * (float(capex[0, i]) / cands[i].capex - 1.0),
                        "nominal_nondominated": on_front_at_stored[p["eval_id"]],
                        "stays_among_feasible_rows": bool(stays(capex, opex, co2e, i, everyone)[0]),
                        "stays_among_front": bool(stays(capex, opex, co2e, i, on_front)[0]),
                    }
                )
    rng = np.random.default_rng(seed)
    scales = rng.uniform(low, high, size=(draws, len(classes)))
    capex = repriced(matrix, factors, scales)
    points = []
    for p in reachable:
        i = index[p["eval_id"]]
        c = cands[i]
        points.append(
            {
                "eval_id": p["eval_id"],
                "capex_MUSD_verified": p["capex_MUSD"],
                "capex_MUSD_search": c.capex,
                "opex_MUSD_y_search": c.opex,
                "co2e_kg_t_search": c.co2e,
                "nominal_nondominated": on_front_at_stored[p["eval_id"]],
                "share_stays_among_feasible_rows": float(stays(capex, opex, co2e, i, everyone).mean()),
                "share_stays_among_front": float(stays(capex, opex, co2e, i, on_front).mean()),
                "capex_p05_MUSD": float(np.quantile(capex[:, i], 0.05)),
                "capex_p95_MUSD": float(np.quantile(capex[:, i], 0.95)),
                "edge_share": c.edge / c.bare,
                "parallel_share": c.parallel / c.bare,
                "edge_or_parallel_share": c.flagged / c.bare,
            }
        )
        if not points[-1]["nominal_nondominated"]:
            notes.append(
                f"front point {p['eval_id']} is dominated at the stored prices by a feasible "
                "search row (F1 decides its front with its own rules and verified values)"
            )
    front_bare = {name: math.fsum(cands[index[p["eval_id"]]].by_class.get(name, 0.0) for p in reachable) for name in classes}
    total_front_bare = math.fsum(front_bare.values())
    class_rows = [
        {
            "equipment_class": name,
            "rows_with_items": int(sum(1 for c in cands if name in c.by_class)),
            "share_of_front_bare_module": front_bare[name] / total_front_bare if total_front_bare > 0 else None,
            # a point leaves when it was undominated at the stored prices and is not any more
            "front_points_leaving_at_low": sum(
                1
                for r in single
                if r["equipment_class"] == name and r["factor"] == low
                and r["nominal_nondominated"] and not r["stays_among_feasible_rows"]
            ),
            "front_points_leaving_at_high": sum(
                1
                for r in single
                if r["equipment_class"] == name and r["factor"] == high
                and r["nominal_nondominated"] and not r["stays_among_feasible_rows"]
            ),
        }
        for name in classes
    ]
    settings = {
        "draws": draws,
        "seed": seed,
        "low": low,
        "high": high,
        "distribution": "uniform between low and high, each class independently",
        "classes": classes,
        "compared_rows": len(cands),
        "front_points": len(front),
        "front_points_repriced": len(reachable),
        "front_points_undominated_at_stored_prices": sum(on_front_at_stored.values()),
    }
    return Result(classes, cands, points, single, class_rows, settings, notes)


# -- writing --------------------------------------------------------------------------------------


def _csv(path: Path, rows: Sequence[Mapping[str, Any]], columns: Sequence[str]) -> Path:
    with open(path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(columns)
        for row in rows:
            writer.writerow([("" if row.get(c) is None else row.get(c)) for c in columns])
    return path


POINT_COLUMNS = (
    "eval_id",
    "capex_MUSD_verified",
    "capex_MUSD_search",
    "opex_MUSD_y_search",
    "co2e_kg_t_search",
    "nominal_nondominated",
    "share_stays_among_feasible_rows",
    "share_stays_among_front",
    "capex_p05_MUSD",
    "capex_p95_MUSD",
    "edge_share",
    "parallel_share",
    "edge_or_parallel_share",
)
SINGLE_COLUMNS = (
    "equipment_class",
    "factor",
    "eval_id",
    "capex_nominal",
    "capex_repriced",
    "change_pct",
    "nominal_nondominated",
    "stays_among_feasible_rows",
    "stays_among_front",
)
CLASS_COLUMNS = (
    "equipment_class",
    "rows_with_items",
    "share_of_front_bare_module",
    "front_points_leaving_at_low",
    "front_points_leaving_at_high",
)


def _pct(value: float | None) -> str:
    return "" if value is None else f"{100.0 * value:.1f} %"


def report_text(result: Result, tables: lr.RunTables) -> str:
    s = result.settings
    f = tables.facts
    lines = [
        f"# The delivered epsilon-front under a repriced {lr.CAPEX_LABEL}",
        "",
        f"Run `{f['run_name']}` (search `{f['search_id']}`, commit `{f['code_commit']}`, arm {f['arm']}, seed {f['seed']}).",
        "",
        f'The screening CapEx ("{lr.CAPEX_LABEL}") of every stored row was repriced with no simulator: each '
        f"equipment class's items scaled by a factor between {s['low']} and {s['high']} "
        "(the textbook's accuracy of a study estimate, about -25 % to +40 %), OpEx and "
        "CO2e as stored. One class at a time at both ends, then "
        f"{s['draws']} draws with every class scaled independently and uniformly (seed {s['seed']}). "
        f"A front point stays when none of the {s['compared_rows']} feasible converged search "
        "rows dominates it after the repricing.",
        "",
        f"| point | {lr.CAPEX_LABEL}, verified (MUSD) | stays among the feasible rows | stays among the front | "
        f"{lr.CAPEX_LABEL}, 5 % to 95 % of the draws (MUSD) | from edge-priced items | from parallel units | from either |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for p in result.points:
        verified = "" if p["capex_MUSD_verified"] is None else f"{p['capex_MUSD_verified']:.4g}"
        lines.append(
            f"| {p['eval_id']} | {verified} | {_pct(p['share_stays_among_feasible_rows'])} | "
            f"{_pct(p['share_stays_among_front'])} | {p['capex_p05_MUSD']:.4g} to {p['capex_p95_MUSD']:.4g} | "
            f"{_pct(p['edge_share'])} | {_pct(p['parallel_share'])} | {_pct(p['edge_or_parallel_share'])} |"
        )
    lines += [
        "",
        "One class at a time (front points that leave the front, of the "
        f"{s['front_points_undominated_at_stored_prices']} undominated at the stored prices):",
        "",
        f"| equipment class | share of the front's bare-module cost | leave at x{s['low']} | leave at x{s['high']} |",
        "|---|---|---|---|",
    ]
    for c in result.class_rows:
        lines.append(
            f"| {c['equipment_class']} | {_pct(c['share_of_front_bare_module'])} | "
            f"{c['front_points_leaving_at_low']} | {c['front_points_leaving_at_high']} |"
        )
    lines += [
        "",
        "The edge and parallel shares are the parts of a point's CapEx from items priced at "
        "the lower edge of their cost curve, or as several equal units above its upper edge "
        "(amendment 1, rule 2); their true sizes are in the run's rows.",
    ]
    if result.notes:
        lines += ["", "Notes:", ""] + [f"- {n}" for n in result.notes]
    return "\n".join(lines) + "\n"


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m tools.paper.reprice_sensitivity",
        description="Reprice the stored screening CapEx by equipment class; does the delivered epsilon-front hold?",
    )
    parser.add_argument("run_folder", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--search-id")
    parser.add_argument("--draws", type=int, default=DRAWS)
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--low", type=float, default=LOW)
    parser.add_argument("--high", type=float, default=HIGH)
    args = parser.parse_args(argv)
    try:
        tables = lr.load_run(args.run_folder, search_id=args.search_id)
        lr.check_out_folder(args.out, [tables.folder])
        result = reprice(tables, draws=args.draws, seed=args.seed, low=args.low, high=args.high)
    except (RepriceError, lr.LoadError) as error:
        print(f"reprice refused: {error}", file=sys.stderr)
        return 2
    args.out.mkdir(parents=True, exist_ok=True)
    written = [
        _csv(args.out / "reprice_points.csv", result.points, POINT_COLUMNS),
        _csv(args.out / "reprice_one_at_a_time.csv", result.one_at_a_time, SINGLE_COLUMNS),
        _csv(args.out / "reprice_classes.csv", result.class_rows, CLASS_COLUMNS),
    ]
    report = args.out / "reprice_report.md"
    report.write_text(report_text(result, tables), encoding="utf-8")
    written.append(report)
    manifest = {
        "run_folder": str(tables.folder),
        "search_id": tables.facts["search_id"],
        "code_commit": tables.facts["code_commit"],
        "settings": result.settings,
        "notes": result.notes + tables.notes,
        "outputs": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in written},
    }
    (args.out / "reprice_manifest.json").write_text(json.dumps(manifest, indent=1) + "\n", encoding="utf-8")
    for path in written:
        print(f"written: {path}")
    for p in result.points:
        print(
            f"point {p['eval_id']}: stays in {_pct(p['share_stays_among_feasible_rows'])} of the draws; "
            f"{_pct(p['edge_or_parallel_share'])} of its CapEx from edge-priced or parallel items"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
