"""The paper's figures from one or several launcher run folders (sprint stream P-S1,
script 3).

Run from the repository with
``python -m tools.paper.figures RUN [RUN ...] --out DIR [--frame FILE] [--point [RUN:]EVAL_ID]``.

Each figure is written as PNG and SVG (text kept as text) with its data as CSV beside
it, so every plotted number can be read back; ``figures_manifest.json`` lists the inputs
(folder, search id, commit, frame) and every output with its SHA-256. Run folders are
only read; ``--out`` must lie outside them.

1. ``hv_curves``: the hypervolume of the feasible converged search rows against the
   evaluation count, per arm (engine, random, LHS), each seed a thin line and the
   median of the seeds a thick one. All runs go through ONE fixed frame (A-S2's
   ``hv_frame.json``: z = (f - f_base) / |f_base|, reference z = +margin; amendment 1,
   rule 3): ``--frame FILE``, or the runs' own frame files, which must then all be the
   same frame (same SHA-256), else the figure is refused. The curve is recomputed here
   from the paper ledger (``feasible`` and ``converged``, as ``paper_log`` counts) with
   the engine's exact ``hypervolume``, and compared with the run's own
   ``hv_curve.csv``; a difference is noted. A run that stopped before the longest run
   of its arm keeps its last value in the median.
2. ``front_<run>``: the three pairwise views of the delivered epsilon-front (F1's
   ``pareto_front.json``, the verified values; amendment 157, ``STRUCTURE.md`` 4.10),
   the other feasible converged search
   rows in gray behind, A3's recommended point (else the front's recommended id)
   ringed and named.
3. ``capex_by_unit_<run>_<eval_id>``: the screening CapEx of one point by unit (each
   unit's bare-module cost times the row's own total-module factor, so the bars add up
   to the point's CapEx), units with an item priced at a cost curve's edge or as
   parallel units marked. The point: ``--point``, else A3's recommended point, else the
   front's recommended id, else its first knee, else its first point (a run without a
   delivered epsilon-front gets bars only with ``--point``). For a front point the costs are
   read from its verify row (the values the front reports), else from the search row.
4. ``agent_calls``: a table (CSV and Markdown) of the agents' calls, tries, accepted
   tries and fallbacks per run, with which agents acted from the model; beside A4 at
   the drill's crash trigger, A4's ends not from the model at the other crashes (a
   column of its own, amendment 155, 155.3, item 4: such a crash fails no run) and its
   fallbacks, errors and triggers not asked at the other kinds of trigger.

Runs set side by side (the curves of item 1, the fronts and bars of several runs) may be
searches on different bases, since two chain runs from the same inputs give two different
accepted bases (amendment 140, 140.1, item 5), and on different versions of the sheets,
whose OpEx of the whole case differs by one feed (140.2, item 7; 46.5, item 4). The figures
show neither; a caption of the paper that sets such runs side by side says so.

Every label that shows capital cost says "CapEx, study estimate" (amendment 1). The
colors are the first three categorical slots of the reference palette of the
``dataviz`` guidance (light mode), with ink and gridlines from the same palette.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import statistics
import subprocess
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

if __package__ in (None, ""):  # run as a file: make ``tools.paper`` importable
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from tools.paper import load_run as lr  # noqa: E402

__all__ = [
    "ARM_COLORS",
    "FigureError",
    "capex_by_unit",
    "hv_curve",
    "main",
    "median_curve",
]

ARM_ORDER: tuple[str, ...] = ("engine", "random", "lhs")
ARM_NAMES: dict[str, str] = {
    "engine": "engine (four phases)",
    "random": "random",
    "lhs": "Latin hypercube",
}
ARM_COLORS: dict[str, str] = {"engine": "#2a78d6", "random": "#eb6834", "lhs": "#1baf7a"}
"""Reference palette, categorical slots 1 to 3 (blue, orange, aqua), light mode."""
FLAGGED_COLOR = "#eb6834"
PLAIN_COLOR = "#2a78d6"
CONTEXT_COLOR = "#898781"
INK = "#0b0b0b"
INK_2 = "#52514e"
GRID = "#e1e0d9"
AXIS = "#c3c2b7"
SURFACE = "#ffffff"

PAIRS: tuple[tuple[str, str], ...] = (
    ("capex_MUSD", "opex_MUSD_y"),
    ("capex_MUSD", "co2e_kg_t"),
    ("opex_MUSD_y", "co2e_kg_t"),
)
HV_TOLERANCE = 1e-9


class FigureError(ValueError):
    """A figure that cannot be drawn as asked (exit 2)."""


@dataclass
class Output:
    files: list[Path] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


# -- the numbers --------------------------------------------------------------------------------


def _complete(e: Mapping[str, Any]) -> bool:
    return all(e.get(k) is not None for k in lr.OBJECTIVES)


def hv_curve(tables: lr.RunTables, frame: Mapping[str, Any]) -> list[tuple[int, float, int]]:
    """``(eval_index, hypervolume, feasible rows so far)`` over the search rows in E1
    order: a row counts when it converged, is feasible and has the three objectives;
    its point is (f - f_base) / scale against the reference z = +margin."""
    from sketch2sim.optim.engine.hypervolume import hypervolume

    base, scale = frame["base"], frame["scale"]
    reference = [float(frame["reference"][k]) for k in lr.OBJECTIVES]
    points: list[list[float]] = []
    out = []
    for e in tables.search_evaluations():
        if e["converged"] and e["feasible"] and _complete(e):
            points.append([(e[k] - base[k]) / scale[k] for k in lr.OBJECTIVES])
        out.append((int(e["eval_index"]), hypervolume(points, reference) if points else 0.0, len(points)))
    return out


def _own_curve(tables: lr.RunTables) -> dict[int, float] | None:
    path = tables.search_folder / lr.HV_CURVE if tables.search_folder else None
    if path is None or not path.is_file():
        return None
    with open(path, encoding="utf-8", newline="") as handle:
        return {int(r["eval_index"]): float(r["hv_feasible_normalised"]) for r in csv.DictReader(handle)}


def median_curve(curves: Sequence[Sequence[float]]) -> list[float]:
    """The median at each evaluation count; a shorter curve keeps its last value."""
    if not curves:
        return []
    longest = max(len(c) for c in curves)
    out = []
    for i in range(longest):
        values = [c[i] if i < len(c) else c[-1] for c in curves if c]
        out.append(statistics.median(values))
    return out


def _point_row(tables: lr.RunTables, eval_id: int) -> tuple[Mapping[str, Any], str]:
    """The stored row whose costs a point's bar chart shows: the verify row of a front
    point (F1's linked row), else the row itself."""
    point = next((p for p in tables.front if p["eval_id"] == eval_id), None)
    if point is not None and point["verify_eval_id"] in tables.rows:
        return tables.rows[point["verify_eval_id"]], f"verify row {point['verify_eval_id']} of point {eval_id}"
    if eval_id not in tables.rows:
        raise FigureError(f"{tables.facts['run_name']}: no row {eval_id}")
    return tables.rows[eval_id], f"search row {eval_id}"


def capex_by_unit(row: Mapping[str, Any]) -> tuple[list[dict[str, Any]], float, float]:
    """``(units, capex, factor)``: each unit's share of the point's screening CapEx
    (its bare-module cost times the row's total-module factor, CapEx / bare sum)."""
    lines = lr.item_lines(row)
    priced = [i for i in lines if i["bare_module_MUSD"] is not None]
    capex = lr._number((row.get("metrics") or {}).get("capex_MUSD"))
    factor = priced[0]["total_module_factor"] if priced else None
    if not priced or capex is None or factor is None or len(priced) != len(lines):
        raise FigureError(f"row {row.get('eval_id')} has no complete screening item costs and CapEx")
    units: dict[str, dict[str, Any]] = {}
    for item in priced:
        unit = str(item["unit"])
        entry = units.setdefault(
            unit, {"unit": unit, "capex_MUSD": 0.0, "items": [], "edge_items": [], "parallel_items": []}
        )
        entry["capex_MUSD"] += factor * item["bare_module_MUSD"]
        entry["items"].append(item["item"])
        if item["edge"]:
            entry["edge_items"].append(item["item"])
        if isinstance(item["parallel_units"], int) and item["parallel_units"] > 1:
            entry["parallel_items"].append(item["item"])
    out = sorted(units.values(), key=lambda u: (-u["capex_MUSD"], u["unit"]))
    return out, capex, factor


# -- drawing --------------------------------------------------------------------------------------


def _plt():
    import matplotlib

    matplotlib.use("Agg", force=True)
    import matplotlib.pyplot as plt

    plt.rcParams.update(
        {
            "font.size": 9,
            "font.family": "sans-serif",
            "axes.edgecolor": AXIS,
            "axes.labelcolor": INK,
            "axes.titlecolor": INK,
            "axes.titlesize": 10,
            "axes.linewidth": 0.8,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.axisbelow": True,
            "axes.grid": True,
            "grid.color": GRID,
            "grid.linewidth": 0.6,
            "grid.linestyle": "-",
            "xtick.color": INK_2,
            "ytick.color": INK_2,
            "xtick.labelcolor": INK_2,
            "ytick.labelcolor": INK_2,
            "legend.frameon": False,
            "figure.facecolor": SURFACE,
            "axes.facecolor": SURFACE,
            "svg.fonttype": "none",
            "svg.hashsalt": "p-s1-paper-tools",
        }
    )
    return plt


def _save(fig: Any, stem: Path, formats: Sequence[str], dpi: int) -> list[Path]:
    paths = []
    for fmt in formats:
        path = stem.with_suffix(f".{fmt}")
        metadata = {"Date": None} if fmt in ("svg", "pdf") else {"Software": None}
        fig.savefig(path, format=fmt, dpi=dpi, bbox_inches="tight", metadata=metadata)
        paths.append(path)
    return paths


def _write_csv(path: Path, columns: Sequence[str], rows: Sequence[Sequence[Any]]) -> Path:
    with open(path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(columns)
        writer.writerows(rows)
    return path


def _safe(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", name).strip("_") or "run"


def _common_frame(
    runs: Sequence[lr.RunTables], frame_file: Path | None, output: Output
) -> tuple[dict[str, Any], str]:
    """One frame for every run: ``--frame``, or the runs' own, which must agree."""
    if frame_file is not None:
        frame, digest = lr.read_frame(frame_file)
        for t in runs:
            if t.frame_sha256 not in (None, digest):
                raise FigureError(
                    f"{t.facts['run_name']} was drawn in frame {t.frame_sha256[:12]}, not in "
                    f"--frame {digest[:12]}: its curve cannot share this figure"
                )
            if t.frame_sha256 is None:
                output.notes.append(f"{t.facts['run_name']}: no frame recorded; --frame used")
        return frame, digest
    digests = {t.frame_sha256 for t in runs}
    if None in digests:
        missing = [t.facts["run_name"] for t in runs if t.frame_sha256 is None]
        raise FigureError(f"no frame recorded for {missing}: give --frame")
    if len(digests) > 1:
        named = {t.facts["run_name"]: (t.frame_sha256 or "")[:12] for t in runs}
        raise FigureError(f"the runs use different frames {named}: their curves are not comparable")
    found = next((t for t in runs if t.frame is not None), None)
    if found is None:
        raise FigureError(
            f"the frame {next(iter(digests))[:12]} of these runs is recorded but its file was not "
            "found: give it with --frame"
        )
    return dict(found.frame), str(found.frame_sha256)


def draw_hv(
    runs: Sequence[lr.RunTables],
    frame_file: Path | None,
    out: Path,
    formats: Sequence[str],
    dpi: int,
    output: Output,
) -> str:
    frame, digest = _common_frame(runs, frame_file, output)
    by_arm: dict[str, list[tuple[lr.RunTables, list[tuple[int, float, int]]]]] = {}
    data_rows = []
    for t in runs:
        curve = hv_curve(t, frame)
        if not curve:
            output.notes.append(f"{t.facts['run_name']}: no search row; left out of the curves")
            continue
        own = _own_curve(t)
        if own is not None and t.frame_sha256 == digest:
            gaps = [abs(hv - own[i]) for i, hv, _ in curve if i in own]
            worst = max(gaps, default=0.0)
            if worst > HV_TOLERANCE or len(own) != len(curve):
                output.notes.append(
                    f"{t.facts['run_name']}: the curve differs from its own {lr.HV_CURVE} "
                    f"(largest difference {worst:.3g}; {len(own)} against {len(curve)} rows)"
                )
        if not any(e["feasible"] is not None for e in t.search_evaluations()):
            output.notes.append(f"{t.facts['run_name']}: feasibility unknown (no paper ledger): curve 0")
        arm = str(t.facts["arm"])
        by_arm.setdefault(arm, []).append((t, curve))
        for i, hv, n in curve:
            data_rows.append([t.facts["run_name"], arm, t.facts["seed"], i, repr(hv), n])
    if not by_arm:
        raise FigureError("no run has a search row")
    _write_csv(out / "hv_curves.csv", ["run", "arm", "seed", "eval_index", "hv", "n_feasible"], data_rows)
    median_rows = []
    plt = _plt()
    fig, ax = plt.subplots(figsize=(6.4, 3.8))
    arms = [a for a in ARM_ORDER if a in by_arm] + sorted(set(by_arm) - set(ARM_ORDER))
    ends: list[tuple[str, float, float]] = []
    for slot, arm in enumerate(arms):
        color = ARM_COLORS.get(arm, ("#2a78d6", "#eb6834", "#1baf7a")[slot % 3])
        members = by_arm[arm]
        curves = [[hv for _, hv, _ in curve] for _, curve in members]
        median = median_curve(curves)
        for i, value in enumerate(median, start=1):
            median_rows.append([arm, i, repr(value), len(members)])
        if len(members) > 1:
            for _, curve in members:
                ax.plot([i for i, _, _ in curve], [hv for _, hv, _ in curve], color=color, lw=0.8, alpha=0.45,
                        solid_capstyle="round")
        seeds = sorted(str(t.facts["seed"]) for t, _ in members)
        label = f"{ARM_NAMES.get(arm, arm)}: {'median of ' if len(members) > 1 else ''}seed{'s' if len(seeds) > 1 else ''} {', '.join(seeds)}"
        xs = list(range(1, len(median) + 1))
        ax.plot(xs, median, color=color, lw=2.0, label=label, solid_capstyle="round", solid_joinstyle="round")
        ends.append((ARM_NAMES.get(arm, arm), xs[-1], median[-1]))
    _write_csv(out / "hv_median.csv", ["arm", "eval_index", "median_hv", "runs"], median_rows)
    ax.set_xlabel("Evaluations (search rows, the base row first)")
    ax.set_ylabel("Hypervolume in the fixed frame")
    ax.set_title(f"Hypervolume against evaluations (frame {digest[:12]}, margin {frame.get('margin')})")
    ax.set_ylim(bottom=0)
    ax.set_xlim(left=1)
    # direct labels at the line ends only when they cannot collide; the legend always names
    span = max(ax.get_ylim()[1] - ax.get_ylim()[0], 1e-12)
    finals = sorted(y for _, _, y in ends)
    if all(b - a > 0.07 * span for a, b in zip(finals, finals[1:])):
        for text, x, y in ends:
            ax.annotate(text, (x, y), xytext=(4, 0), textcoords="offset points", va="center",
                        fontsize=8, color=INK_2)
    ax.legend(loc="lower right", fontsize=8)
    output.files += _save(fig, out / "hv_curves", formats, dpi)
    output.files += [out / "hv_curves.csv", out / "hv_median.csv"]
    plt.close(fig)
    return digest


def _choice(tables: lr.RunTables) -> tuple[int | None, str]:
    """The point a figure marks: A3's choice, else F1's recommended id, else the first
    knee, else the first verified point."""
    verified = [p for p in tables.front if p["verified"]]
    for key, why in (("a3_recommended", "A3's choice"), ("recommended", "recommended"), ("knee", "knee")):
        for point in verified:
            if point[key]:
                return point["eval_id"], why
    if verified:
        return verified[0]["eval_id"], "first front point"
    return None, ""


def draw_front(tables: lr.RunTables, out: Path, formats: Sequence[str], dpi: int, output: Output) -> None:
    name = tables.facts["run_name"]
    verified = [p for p in tables.front if p["verified"] and _complete(p)]
    if not verified:
        output.notes.append(f"{name}: no point of a delivered epsilon-front; no front views")
        if tables.facts.get("front_not_shown"):  # amendment 165, 165.6, item 2
            output.notes.append(f"{name}: {tables.facts['front_not_shown']}")
        return
    ids = {p["eval_id"] for p in verified}
    context = [
        e for e in tables.search_evaluations()
        if e["converged"] and e["feasible"] and _complete(e) and e["eval_id"] not in ids
    ]
    chosen, why = _choice(tables)
    stem = f"front_{_safe(name)}"
    rows = [["front", p["eval_id"], *[p[k] for k in lr.OBJECTIVES], int(p["eval_id"] == chosen)] for p in verified]
    rows += [["feasible row", e["eval_id"], *[e[k] for k in lr.OBJECTIVES], 0] for e in context]
    _write_csv(out / f"{stem}.csv", ["set", "eval_id", *lr.OBJECTIVES, "marked"], rows)
    plt = _plt()
    fig, axes = plt.subplots(1, 3, figsize=(10.5, 3.4))
    for ax, (a, b) in zip(axes, PAIRS, strict=True):
        if context:
            ax.scatter([e[a] for e in context], [e[b] for e in context], s=10, color=CONTEXT_COLOR,
                       alpha=0.55, linewidths=0, label="other feasible search rows", zorder=2)
        ax.scatter([p[a] for p in verified], [p[b] for p in verified], s=30, color=PLAIN_COLOR,
                   edgecolors=SURFACE, linewidths=1.0, label="epsilon-front (F1)", zorder=3)
        if chosen is not None:
            p = next(p for p in verified if p["eval_id"] == chosen)
            ax.scatter([p[a]], [p[b]], s=110, facecolors="none", edgecolors=INK, linewidths=1.0, zorder=4)
            ax.annotate(f"{why} ({chosen})", (p[a], p[b]), xytext=(6, 6), textcoords="offset points",
                        fontsize=7.5, color=INK_2)
        ax.set_xlabel(lr.OBJECTIVE_LABELS[a])
        ax.set_ylabel(lr.OBJECTIVE_LABELS[b])
    if context:  # two sets: a legend; the front alone is named by the title
        axes[0].legend(loc="best", fontsize=7.5)
    fig.suptitle(f"Epsilon-front of {name}: {len(verified)} points (all objectives minimized)", color=INK, fontsize=10)
    fig.tight_layout()
    output.files += _save(fig, out / stem, formats, dpi)
    output.files.append(out / f"{stem}.csv")
    plt.close(fig)


def _points_wanted(specs: Sequence[str], runs: Sequence[lr.RunTables]) -> dict[str, int]:
    """``--point`` values: ``EVAL_ID`` (every run) or ``RUN:EVAL_ID``."""
    wanted: dict[str, int] = {}
    names = {t.facts["run_name"] for t in runs}
    for spec in specs:
        run, _, value = spec.rpartition(":")
        try:
            eval_id = int(value)
        except ValueError:
            raise FigureError(f"--point {spec!r}: give EVAL_ID or RUN:EVAL_ID") from None
        if run and run not in names:
            raise FigureError(f"--point {spec!r}: no run named {run!r}")
        for name in [run] if run else sorted(names):
            wanted[name] = eval_id
    return wanted


def draw_capex(
    tables: lr.RunTables,
    eval_id: int | None,
    out: Path,
    formats: Sequence[str],
    dpi: int,
    output: Output,
) -> None:
    name = tables.facts["run_name"]
    if eval_id is None:
        eval_id, _ = _choice(tables)
    if eval_id is None:
        output.notes.append(f"{name}: no delivered epsilon-front and no --point; no CapEx bars")
        return
    row, source = _point_row(tables, eval_id)
    try:
        units, capex, factor = capex_by_unit(row)
    except FigureError as error:
        output.notes.append(f"{name}: {error}; no CapEx bars")
        return
    stem = f"capex_by_unit_{_safe(name)}_{eval_id}"
    _write_csv(
        out / f"{stem}.csv",
        ["unit", "capex_MUSD", "items", "edge_items", "parallel_items", "source_row", "total_module_factor"],
        [
            [u["unit"], repr(u["capex_MUSD"]), " ".join(u["items"]), " ".join(u["edge_items"]),
             " ".join(u["parallel_items"]), row.get("eval_id"), repr(factor)]
            for u in units
        ],
    )
    plt = _plt()
    fig, ax = plt.subplots(figsize=(6.4, 0.34 * len(units) + 1.5))
    flagged = [bool(u["edge_items"] or u["parallel_items"]) for u in units]
    labels = [u["unit"] for u in units][::-1]
    values = [u["capex_MUSD"] for u in units][::-1]
    colors = [FLAGGED_COLOR if f else PLAIN_COLOR for f in flagged][::-1]
    ax.barh(labels, values, height=0.45, color=colors)
    for y, value in enumerate(values):
        ax.annotate(f"{value:.3g}", (value, y), xytext=(3, 0), textcoords="offset points", va="center",
                    fontsize=8, color=INK_2)
    ax.set_xlabel(f"{lr.CAPEX_LABEL} (MUSD)")
    ax.grid(axis="y", visible=False)
    ax.set_xlim(0, max(values) * 1.15)
    ax.set_title(f"{lr.CAPEX_LABEL}, by unit: {name}, point {eval_id} (total {capex:.3g} MUSD)")
    if any(flagged) and not all(flagged):
        from matplotlib.patches import Patch

        ax.legend(
            handles=[
                Patch(color=PLAIN_COLOR, label="priced on its cost curve"),
                Patch(color=FLAGGED_COLOR, label="has an item priced at a curve edge or as parallel units"),
            ],
            loc="lower right",
            fontsize=7.5,
        )
    elif all(flagged):
        output.notes.append(f"{name}, point {eval_id}: every unit has an edge-priced or parallel item")
    ax.annotate(
        f"Costs of the {source}; each bar is the unit's bare-module cost x the total-module factor {factor:.4g}.",
        xy=(0, 0),
        xycoords="axes fraction",
        xytext=(0, -40),
        textcoords="offset points",
        va="top",
        fontsize=7,
        color=INK_2,
    )
    output.files += _save(fig, out / stem, formats, dpi)
    output.files.append(out / f"{stem}.csv")
    plt.close(fig)


def agent_table(runs: Sequence[lr.RunTables], out: Path, output: Output) -> None:
    with_agents = [t for t in runs if t.agents or t.facts.get("agents_on")]
    if not with_agents:
        output.notes.append("no run has an agents folder; no agent table")
        return
    columns = [
        "run", "agent", "calls", "tries", "accepted_on_try_1", "accepted_on_try_2", "accepted_on_try_3",
        "rejected_tries", "llm_error_tries", "deadline_tries", "pin_not_kept_tries", "fallbacks",
        "fallback_reasons", "tokens_total", "latency_median_s", "latency_max_s", "acted_from_model",
    ]
    rows = []
    md = [
        "# Agent calls, tries and fallbacks",
        "",
        "| run | agent | calls | tries | accepted on try 1 / 2 / 3 | rejected tries | fallbacks (reasons) | tokens | latency median / max (s) | acted from the model |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for t in with_agents:
        acted = t.facts.get("acted_from_model") or {}
        for a in t.agents:
            rows.append([t.facts["run_name"], *[a.get(c) for c in columns[1:-1]], acted.get(a["agent"], "")])
            reasons = f" ({a['fallback_reasons']})" if a["fallback_reasons"] else ""
            md.append(
                f"| {t.facts['run_name']} | {a['agent']} | {a['calls']} | {a['tries']} | "
                f"{a['accepted_on_try_1']} / {a['accepted_on_try_2']} / {a['accepted_on_try_3']} | "
                f"{a['rejected_tries']} | {a['fallbacks']}{reasons} | {a['tokens_total']} | "
                f"{a['latency_median_s']} / {a['latency_max_s']} | {acted.get(a['agent'], '')} |"
            )
    md += [
        "",
        "| run | A4 at the crash trigger | A4 not from the model at other crashes | A4 fallbacks at other kinds of "
        "trigger | A4 errors at other kinds of trigger | not asked at other kinds of trigger |",
        "|---|---|---|---|---|---|",
    ]
    for t in with_agents:
        f = t.facts
        md.append(
            f"| {f['run_name']} | {(f.get('acted_from_model') or {}).get('A4', '')} | "
            f"{f.get('a4_not_from_model_other_crashes', 0)} | "
            f"{f.get('a4_fallbacks_other', 0)} | {f.get('a4_errors_other', 0)} | {f.get('a4_not_asked_other', 0)} |"
        )
    md += [
        "",
        "A rejected try is the harness correcting the model; a fallback is the agent's labelled default. "
        "A crash other than the drill's (one that HYSYS suffered by itself) fails no run, whatever A4's end "
        "there (amendment 155, 155.3, item 4); the other kinds of trigger are every kind but a crash.",
    ]
    _write_csv(out / "agent_calls.csv", columns, [[("" if v is None else v) for v in r] for r in rows])
    (out / "agent_calls.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    output.files += [out / "agent_calls.csv", out / "agent_calls.md"]


# -- the command line ----------------------------------------------------------------------------------


def _tools_commit() -> str | None:
    try:
        done = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=False,
                              cwd=Path(__file__).resolve().parent)
    except OSError:
        return None
    return done.stdout.strip() or None


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m tools.paper.figures",
        description="The paper's figures from launcher run folders (PNG, SVG and CSV).",
    )
    parser.add_argument("runs", nargs="+", type=Path, help="run folders (or search folders)")
    parser.add_argument("--out", type=Path, required=True, help="output folder, outside the run folders")
    parser.add_argument("--frame", type=Path, help="the one hv_frame.json every curve goes through")
    parser.add_argument("--point", action="append", default=[], help="EVAL_ID or RUN:EVAL_ID for the CapEx bars")
    parser.add_argument("--formats", default="png,svg", help="comma-separated: png, svg, pdf")
    parser.add_argument("--dpi", type=int, default=200)
    args = parser.parse_args(argv)
    formats = [f.strip() for f in args.formats.split(",") if f.strip()]
    output = Output()
    try:
        if not formats or any(f not in ("png", "svg", "pdf") for f in formats):
            raise FigureError("--formats takes png, svg and pdf")
        runs = [lr.load_run(path) for path in args.runs]
        names = [t.facts["run_name"] for t in runs]
        if len(set(names)) != len(names):
            raise FigureError(f"two run folders share a name: {names}")
        lr.check_out_folder(args.out, [t.folder for t in runs])
        args.out.mkdir(parents=True, exist_ok=True)
        wanted = _points_wanted(args.point, runs)
        digest = draw_hv(runs, args.frame, args.out, formats, args.dpi, output)
        for t in runs:
            draw_front(t, args.out, formats, args.dpi, output)
            draw_capex(t, wanted.get(t.facts["run_name"]), args.out, formats, args.dpi, output)
        agent_table(runs, args.out, output)
    except (FigureError, lr.LoadError) as error:
        print(f"figures refused: {error}", file=sys.stderr)
        return 2
    manifest = {
        "tools_commit": _tools_commit(),
        "frame_sha256": digest,
        "inputs": [
            {
                "run_folder": str(t.folder),
                "search_id": t.facts["search_id"],
                "arm": t.facts["arm"],
                "seed": t.facts["seed"],
                "code_commit": t.facts["code_commit"],
                "hv_frame_sha256": t.frame_sha256,
                "notes": t.notes,
            }
            for t in runs
        ],
        "outputs": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in output.files},
        "notes": output.notes,
    }
    (args.out / "figures_manifest.json").write_text(json.dumps(manifest, indent=1) + "\n", encoding="utf-8")
    for path in output.files:
        print(f"written: {path}")
    for note in output.notes:
        print(f"note: {note}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
