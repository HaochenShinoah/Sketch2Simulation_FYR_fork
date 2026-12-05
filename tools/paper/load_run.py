"""Read one run folder of the search launcher into plain tables (sprint stream P-S1,
script 2).

Run from the repository with ``python -m tools.paper.load_run RUN_FOLDER [--out DIR]``.
With ``--out`` the tables are written there as CSV files (and ``facts.json``); without
it a short account is printed. A run folder is never written to (existing run folders
are read-only), so ``--out`` must lie outside it.

What is read (the file names are the ones the streams write, read at their branch heads
on 2 Dec 2026; nothing is imported from an unmerged branch):

- the run folder (A-S1's launcher, ``run_search.py``): ``run_manifest.json`` (one entry
  per invocation with the launcher's arm, seed, commit and how it ended),
  ``hv_frame.json`` when the launcher wrote the frame there, and the search folder
  ``search/<search_id>/``;
- in the search folder: E1's ledger ``evaluations.jsonl`` (A-S2's screening breakdown
  and flags in each row), the paper ledger ``paper_ledger.jsonl`` and
  ``paper_summary.json`` (``paper_log.py``), ``launcher_search.json``,
  ``pareto_front.json`` (F1's delivered front, an epsilon-front), ``search.json`` (its
  ``epsilon``), A3's ``a3_tradeoff.json`` and A4's ``a4_events.jsonl`` and
  ``a4_summary.json`` when present;
- the agents' folder ``agents/`` when present (B-S2's harness): ``llm_calls.jsonl`` (one
  line per try), the agent records ``<agent>_<call_id>.json``, ``summary.json`` and
  ``model_pin.json``; and ``record_check.json`` (the check command of amendment 6).

The tables (lists of dicts with fixed columns): ``evaluations`` (every E1 row: phase,
arm, seed, converged flag, feasibility, failure class, objectives, timing), ``front``
(the points of ``pareto_front.json``, each with its ``within_epsilon``, its search values
and its ``x``), ``flags`` (one line per flag of a row: edge-priced
and parallel-unit items, ``utility_fallback``, ``feed_cost_excluded_no_price``,
``sizing_failed``), ``capex_items`` (the per-item screening costs of each costed row),
``agents`` (per agent: calls, tries, accepted try, fallbacks by reason, tokens,
latency), ``agent_records`` and ``a4_events``; and ``facts``, the run's own values
(commit, arm, seed, case, budget, exit, frame, the front's counts, which agents acted
from the model).

The front's counts (amendment 157, 157.4, with its item 3 as amendment 162, 162.3, item 2
changes it; ``STRUCTURE.md``, 4.10): the fact ``front_counts`` holds the eight fields of
``front.counts`` (``FRONT_COUNT_FIELDS``), ``front_counts_source`` says where they come
from and ``front_counts_reason`` why. ``summary``: the ``front.counts`` of
``paper_summary.json`` is an object without ``error`` (A-S1's writer, 157.3).
``computed``: counted here by ``front_counts`` from the points of ``pareto_front.json``,
the ``epsilon`` of ``search.json`` and the ledger's rows of origin ``verify`` of the run's
base (``not_delivered_by_disposition`` is null: F1's dispositions are in no file), only
when ``pareto_front.json`` exists and there is no ``paper_summary.json``, or
``front.counts`` holds ``error``, or ``front`` holds a status other than
``search_incomplete`` in ``verification`` and no key ``counts`` (a build before 157.3).
``none``, with the fact null, in every other case: where the summary says that F1 wrote
no delivery in the last invocation (``front`` null, ``front.counts`` null,
``front.verification`` null, the status ``search_incomplete``) a ``pareto_front.json``
in the folder may be older; where the summary is in no known form (not an object, no
key ``front``, a ``front`` or ``front.counts`` of another type, no status) the run does
not vouch for that file either. In both cases that file is not read (the source is
decided before it is parsed, amendment 169, 169.3, item 2 (a)), no point of it is shown
or counted (the table ``front`` is empty, so the index cell, the front figure and the
reprice report show none, and no note of its points is written), A3's choice, the fact
``a3_recommended_eval_id``, is ``-`` (169.3, item 2 (e)), and one line, the fact
``front_not_shown`` (also a note), says that the file stands in the folder and why
(amendment 165, 165.6); ``front_counts_reason`` gives the reason in each case. A
``pareto_front.json`` that is read and is not an object is refused (``LoadError``). The
summary's ``front_size`` (the fact ``front_size_summary``) is another count, the plain
front of the search rows on their search values (157.1, item 5): the size of the
delivered front is ``front_points``, and a note says when the summary's
``front.verified_points`` differs from it (162.3, item 4; only where the file is read). A
note says when ``paper_summary.json`` holds a ``run_id`` other than that of the last
invocation with a launcher record on the search folder read (its ``search_id``; 172.4,
item 6 (a)), and quotes how that invocation ended (its ``ended``; item 6 (b)): an
invocation that writes no new summary (an error exit, a dry run, a refusal) leaves the
older one (169.3, item 2 (d)).

Which agents acted from the model (amendment 6, lines 2 to 6, as A-S1's check command
links them): A1, A2 and A3 each count only when every record of source ``llm`` has an
accepted live try with the agent's pinned model in ``llm_calls.jsonl``; A4 is judged at
the drill's crash trigger, the ``crash`` trigger whose ``at_eval_id`` is the
``crash_drill`` line's ``before_eval_id`` (as A-S3's ``check_a4`` takes it, amendment
147, 147.3, item 2). At every other crash trigger (a crash that HYSYS suffered by
itself) A4's ends that did not come from the model (the fallback, an ``a4_error``,
not asked) are counted on their own, as ``a4_not_from_model_other_crashes``
(amendment 155, 155.3, item 4: such a crash fails no run); the triggers of the other
kinds (cluster, base) are counted under ``a4_fallbacks_other``, ``a4_errors_other``
and ``a4_not_asked_other``. A3's choice is read from
``a3_tradeoff.json``'s ``answer`` (B-S2's ``write_tradeoff``). A folder that stopped
before its search (a try of record ended by A1's fallback) is read from its agents'
files; its commit is the agents'.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import re
import statistics
import sys
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

__all__ = [
    "AGENTS",
    "CAPEX_LABEL",
    "FRONT_COUNT_FIELDS",
    "LoadError",
    "OBJECTIVES",
    "OBJECTIVE_LABELS",
    "RunTables",
    "crash_trigger",
    "front_counts",
    "item_lines",
    "live_linked",
    "load_run",
    "main",
    "non_dominated",
    "read_frame",
    "write_tables",
]

# -- the names the other streams write ---------------------------------------------------------

RUN_MANIFEST = "run_manifest.json"
SEARCH_DIR = "search"
E1_LEDGER = "evaluations.jsonl"
PAPER_LEDGER = "paper_ledger.jsonl"
PAPER_SUMMARY = "paper_summary.json"
LAUNCHER_PIN = "launcher_search.json"
HV_CURVE = "hv_curve.csv"
FRAME_FILE = "hv_frame.json"
FRONT_FILE = "pareto_front.json"
SEARCH_FILE = "search.json"
A3_FILE = "a3_tradeoff.json"
A4_EVENTS = "a4_events.jsonl"
A4_SUMMARY = "a4_summary.json"
AGENTS_DIR = "agents"
CALL_LOG = "llm_calls.jsonl"
AGENT_SUMMARY = "summary.json"
MODEL_PIN = "model_pin.json"
RECORD_CHECK = "record_check.json"
F2_FILES: tuple[str, ...] = ("report.md", "hv_history.csv")
"""F2's tables, which A3 cites (``nominal_report.py``; ``a3_tradeoff.py``)."""

RECORD_FORMAT = "b-s2-agent-record-1"
SUMMARY_FORMAT = "b-s2-summary-1"
FRAME_FORMAT = "s2s-hv-frame-1"
FRAME_RULE = "z = (f - f_base) / |f_base|; reference z = +margin"
"""A-S2's frame rule (``hv_frame.RULE``); a frame file with another rule is refused."""

OBJECTIVES: tuple[str, ...] = ("capex_MUSD", "opex_MUSD_y", "co2e_kg_t")
REPORTED: tuple[str, ...] = ("energy_GJ_t", "purity", "recovery", "co2e_annual_t_y")
CAPEX_LABEL = "CapEx, study estimate"
OBJECTIVE_LABELS: dict[str, str] = {
    "capex_MUSD": f"{CAPEX_LABEL} (MUSD)",
    "opex_MUSD_y": "OpEx (MUSD/y)",
    "co2e_kg_t": "CO2e (kg/t)",
}
"""Every label that shows capital cost says "CapEx, study estimate" (amendment 1)."""

SEARCH_ORIGINS: tuple[str, ...] = ("base", "screening", "init", "backbone", "densify")
CHECK_ORIGINS: tuple[str, ...] = ("verify", "eps_pair", "drift_check")
ENGINE_PHASES: dict[str, str] = {
    "base": "base",
    "screening": "Morris",
    "init": "Sobol",
    "backbone": "COBYQA backbone",
    "densify": "trust-region BO",
}
"""The four optimizer phases by E1 origin (``evaluator.py``: REFERENCE_ORIGINS and
OPTIMIZATION_ORIGINS). A baseline arm stores its points as ``init`` rows."""
PHASE_ORDER: tuple[str, ...] = ("base", "Morris", "Sobol", "COBYQA backbone", "trust-region BO")

AGENTS: tuple[str, ...] = ("A1", "A2", "A3", "A4")
SIZING_FAILED = "sizing_failed"
FLAG_EDGE = "priced_at_curve_edge_below"
FLAG_PARALLEL = "priced_as_parallel_units"
FLAG_UTILITY = "utility_fallback"
FLAG_FEED = "feed_cost_excluded_no_price"
TEXT_FLAGS: tuple[str, ...] = (FLAG_UTILITY, FLAG_FEED, FLAG_EDGE, FLAG_PARALLEL)
_FLAG_TEXT = re.compile(r"(?:^|[\s:])(" + "|".join(TEXT_FLAGS) + r")\b:?(.*)$", re.DOTALL)

EVALUATION_COLUMNS: tuple[str, ...] = (
    "eval_id",
    "eval_index",
    "origin",
    "phase",
    "search_row",
    "verifies",
    "arm",
    "seed",
    "converged",
    "feasible",
    "failure_class",
    "failure_reasons",
    "restarts",
    *OBJECTIVES,
    *REPORTED,
    "capex_basis",
    "edge_items",
    "parallel_items",
    "wall_s",
    "t_since_start_s",
    "x",
)
FRONT_COLUMNS: tuple[str, ...] = (
    "eval_id",
    "verified",
    "within_epsilon",
    *OBJECTIVES,
    "energy_GJ_t",
    "purity",
    "capex_MUSD_search",
    "opex_MUSD_y_search",
    "co2e_kg_t_search",
    "energy_GJ_t_search",
    "purity_search",
    "verify_eval_id",
    "knee",
    "tac_minimal",
    "recommended",
    "a3_recommended",
    "x",
)
FRONT_COUNT_FIELDS: tuple[str, ...] = (
    "outside_epsilon_points",
    "outside_epsilon_objective_points",
    "within_epsilon_unknown_points",
    "strict_front_points",
    "distinct_designs",
    "resolved_subjects",
    "resolved_not_delivered",
    "not_delivered_by_disposition",
)
"""The eight fields of ``front.counts`` in ``paper_summary.json``, in order (``STRUCTURE.md``,
4.10; amendment 157)."""
DESIGN_DIGITS = 12
"""Two points are one design when their ``x`` values agree at this many significant digits
(``STRUCTURE.md``, 4.10)."""
FLAG_COLUMNS: tuple[str, ...] = ("eval_id", "origin", "flag", "subject", "detail")
ITEM_COLUMNS: tuple[str, ...] = (
    "eval_id",
    "item",
    "unit",
    "equipment_class",
    "material",
    "size",
    "size_unit",
    "priced_size",
    "parallel_units",
    "s_min",
    "s_max",
    "edge",
    "bare_module_MUSD",
    "capex_share",
    "capex_MUSD",
    "total_module_factor",
)
AGENT_COLUMNS: tuple[str, ...] = (
    "agent",
    "calls",
    "records",
    "tries",
    "live_tries",
    "accepted_on_try_1",
    "accepted_on_try_2",
    "accepted_on_try_3",
    "rejected_tries",
    "llm_error_tries",
    "deadline_tries",
    "pin_not_kept_tries",
    "source_llm",
    "fallbacks",
    "fallback_reasons",
    "tokens_total",
    "latency_median_s",
    "latency_max_s",
)
RECORD_COLUMNS: tuple[str, ...] = (
    "agent",
    "call_id",
    "source",
    "fallback_reason",
    "tries",
    "accepted_try",
    "live",
    "started_utc",
    "code_commit",
)
A4_COLUMNS: tuple[str, ...] = (
    "event",
    "kind",
    "trigger_id",
    "source",
    "action",
    "fallback_reason",
    "reason",
    "outcome",
    "utc",
)


class LoadError(ValueError):
    """A run folder that cannot be read as the launcher writes it."""


@dataclass
class RunTables:
    folder: Path
    search_folder: Path | None
    facts: dict[str, Any] = field(default_factory=dict)
    evaluations: list[dict[str, Any]] = field(default_factory=list)
    front: list[dict[str, Any]] = field(default_factory=list)
    flags: list[dict[str, Any]] = field(default_factory=list)
    capex_items: list[dict[str, Any]] = field(default_factory=list)
    agents: list[dict[str, Any]] = field(default_factory=list)
    agent_records: list[dict[str, Any]] = field(default_factory=list)
    a4_events: list[dict[str, Any]] = field(default_factory=list)
    rows: dict[int, dict[str, Any]] = field(default_factory=dict, repr=False)
    """E1's rows by eval_id, as stored (the scripts that reprice read them)."""
    frame: dict[str, Any] | None = None
    frame_sha256: str | None = None
    frame_path: Path | None = None
    notes: list[str] = field(default_factory=list)

    def search_evaluations(self) -> list[dict[str, Any]]:
        """The search rows (the budget's rows) in E1 order."""
        return [e for e in self.evaluations if e["search_row"]]


# -- small readers -------------------------------------------------------------------------------


def sha256_file(path: Path) -> str | None:
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None


def _read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise LoadError(f"{path}: not readable JSON ({error})") from None


def _optional_json(path: Path) -> Any | None:
    return _read_json(path) if path.is_file() else None


def _read_jsonl(path: Path, notes: list[str]) -> list[dict[str, Any]]:
    """One object per complete line; a torn last line (a stop during a write) is left
    out with a note; any other bad line is refused by its number."""
    if not path.is_file():
        return []
    data = path.read_bytes()
    end = data.rfind(b"\n") + 1
    if end < len(data):
        notes.append(f"{path.name}: a torn last line was left out")
    out = []
    for number, raw in enumerate(data[:end].split(b"\n")[:-1], start=1):
        if not raw.strip():
            continue
        try:
            item = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, ValueError) as error:
            raise LoadError(f"{path}, line {number}: not one JSON object ({error})") from None
        if not isinstance(item, dict):
            raise LoadError(f"{path}, line {number}: not one JSON object")
        out.append(item)
    return out


def _number(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    return number if math.isfinite(number) else None


def _mapping(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def phase_of(origin: str | None, arm: str | None) -> str:
    """The phase of an E1 origin: the four optimizer phases on the engine arm, the
    baseline's design on a random or LHS arm, ``check`` for a check row."""
    if origin in CHECK_ORIGINS:
        return f"check ({origin})"
    if origin == "base":
        return "base"
    if arm in (None, "engine"):
        return ENGINE_PHASES.get(origin or "", origin or "unknown")
    return f"{arm} design" if origin == "init" else (origin or "unknown")


def read_frame(path: Path) -> tuple[dict[str, Any], str]:
    """A-S2's ``hv_frame.json``: the frame and its SHA-256 (canonical JSON, sorted keys,
    no spaces), refused when the format, the hash or the rule differ."""
    data = _read_json(path)
    if not isinstance(data, Mapping) or data.get("format") != FRAME_FORMAT:
        raise LoadError(f"{path} is not a {FRAME_FORMAT} file")
    frame = data.get("frame")
    if not isinstance(frame, Mapping):
        raise LoadError(f"{path} holds no frame")
    text = json.dumps(frame, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
    if digest != data.get("sha256"):
        raise LoadError(f"{path}: the frame does not match its sha256")
    if frame.get("rule") != FRAME_RULE or list(frame.get("objectives", ())) != list(OBJECTIVES):
        raise LoadError(f"{path}: not the frame rule {FRAME_RULE!r} over {list(OBJECTIVES)}")
    for part in ("base", "scale", "reference"):
        values = _mapping(frame.get(part))
        if set(values) != set(OBJECTIVES) or any(_number(values[k]) is None for k in OBJECTIVES):
            raise LoadError(f"{path}: frame.{part} must hold a number for each objective")
        if part == "scale" and any(values[k] <= 0 for k in OBJECTIVES):
            raise LoadError(f"{path}: frame.scale must be above 0")
    return dict(frame), digest


def non_dominated(points: Sequence[Sequence[float]]) -> list[bool]:
    """For each point (all objectives minimized): no other point is at least as good in
    every objective and better in one."""
    flags = []
    for i, p in enumerate(points):
        dominated = False
        for j, q in enumerate(points):
            if j != i and all(a <= b for a, b in zip(q, p, strict=True)) and any(
                a < b for a, b in zip(q, p, strict=True)
            ):
                dominated = True
                break
        flags.append(not dominated)
    return flags


# -- the folders ------------------------------------------------------------------------------------


def _folders(path: Path, search_id: str | None, notes: list[str]) -> tuple[Path, Path | None]:
    """``(run folder, search folder)``; a search folder given directly is accepted too."""
    if not path.is_dir():
        raise LoadError(f"{path} is not a folder")
    if (path / E1_LEDGER).is_file() and path.parent.name == SEARCH_DIR:
        return path.parent.parent, path
    root = path / SEARCH_DIR
    if search_id is not None:
        chosen = root / search_id
        if not (chosen / E1_LEDGER).is_file():
            raise LoadError(f"{chosen} holds no {E1_LEDGER}")
        return path, chosen
    found = sorted(d for d in root.iterdir() if (d / E1_LEDGER).is_file()) if root.is_dir() else []
    if not found:
        notes.append("no search folder with an E1 ledger")
        return path, None
    if len(found) == 1:
        return path, found[0]
    manifest = _optional_json(path / RUN_MANIFEST) or {}
    for entry in reversed(manifest.get("invocations") or []):
        named = entry.get("search_id") if isinstance(entry, Mapping) else None
        for folder in found:
            if folder.name == named:
                notes.append(f"{len(found)} search folders; the last invocation's is read")
                return path, folder
    raise LoadError(f"{path} holds {len(found)} search folders: give --search-id")


# -- the evaluations, the flags and the items --------------------------------------------------------


def _items_of(row: Mapping[str, Any]) -> dict[str, Mapping[str, Any]]:
    items = _mapping(_mapping(row.get("e2_breakdown")).get("capex_screening_items"))
    return {str(k): v for k, v in items.items() if isinstance(v, Mapping)}


def _flags_of(row: Mapping[str, Any]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    eval_id, origin = row.get("eval_id"), row.get("origin")

    def add(flag: str, subject: Any, detail: Any) -> None:
        line = {"eval_id": eval_id, "origin": origin, "flag": flag, "subject": subject, "detail": detail}
        if line not in out:
            out.append(line)

    breakdown = _mapping(row.get("e2_breakdown"))
    items = _items_of(row)
    listed = False
    for key in breakdown.get("capex_screening_edge_items") or ():
        listed = True
        add(FLAG_EDGE, key, _mapping(items.get(key)).get("edge") or "edge")
    for key in breakdown.get("capex_screening_parallel_items") or ():
        listed = True
        n = _mapping(items.get(key)).get("parallel_units")
        add(FLAG_PARALLEL, key, f"{n} units" if n is not None else "parallel units")
    texts: list[tuple[str, str]] = []
    for source in (row.get("e2_flags"), breakdown.get("screening_flags")):
        if isinstance(source, Mapping):
            for subject, values in source.items():
                for text in values if isinstance(values, (list, tuple)) else ():
                    if isinstance(text, str):
                        texts.append((str(subject), text))
    for subject, text in texts:
        # "<flag>: ..." under its subject, or "<item>: <flag>: ..." under the item's unit
        match = _FLAG_TEXT.search(text)
        if match is None:
            continue
        name = match.group(1)
        who = text[: match.start(1)].strip().rstrip(":").strip() or subject
        if name in (FLAG_UTILITY, FLAG_FEED) or (not listed and name in (FLAG_EDGE, FLAG_PARALLEL)):
            add(name, who, match.group(2).strip())
    gate = _mapping(row.get("gate"))
    if gate.get("status") != "ok" and gate.get("failure_label") == SIZING_FAILED:
        failure = _mapping(gate.get("sizing_failure"))
        reasons = failure.get("reasons") or ()
        add(SIZING_FAILED, failure.get("objective") or "capex_MUSD", "; ".join(map(str, reasons)))
    return out


def item_lines(row: Mapping[str, Any]) -> list[dict[str, Any]]:
    """One line per screening item of a stored row (``ITEM_COLUMNS``); the total-module
    factor is the row's own CapEx over its bare-module sum."""
    items = _items_of(row)
    bare = {k: _number(v.get("bare_module_MUSD")) for k, v in items.items()}
    priced = {k: b for k, b in bare.items() if b is not None}
    total = math.fsum(priced.values())
    capex = _number(_mapping(row.get("metrics")).get("capex_MUSD"))
    factor = capex / total if capex is not None and total > 0 else None
    out = []
    for key in sorted(items):
        item = items[key]
        out.append(
            {
                "eval_id": row.get("eval_id"),
                "item": key,
                "unit": item.get("unit"),
                "equipment_class": item.get("equipment_class"),
                "material": item.get("material"),
                "size": _number(item.get("size")),
                "size_unit": item.get("size_unit"),
                "priced_size": _number(item.get("priced_size")),
                "parallel_units": item.get("parallel_units"),
                "s_min": _number(item.get("s_min")),
                "s_max": _number(item.get("s_max")),
                "edge": item.get("edge"),
                "bare_module_MUSD": bare[key],
                "capex_share": (bare[key] / total) if bare[key] is not None and total > 0 else None,
                "capex_MUSD": capex,
                "total_module_factor": factor,
            }
        )
    return out


def _evaluation(
    row: Mapping[str, Any] | None,
    paper: Mapping[str, Any] | None,
    arm: str | None,
    seed: int | None,
    index: int | None,
) -> dict[str, Any]:
    row = row or {}
    origin = (paper or {}).get("origin", row.get("origin"))
    metrics = _mapping(row.get("metrics"))
    breakdown = _mapping(row.get("e2_breakdown"))
    gate = _mapping(row.get("gate"))
    if paper is not None:
        line = dict(paper)
        converged = bool(line.get("converged"))
        feasible = line.get("feasible")
        failure = line.get("failure_class")
        reasons = line.get("failure_reasons")
        values = {k: _number(line.get(k)) for k in (*OBJECTIVES, *REPORTED)}
        arm_value, seed_value = line.get("arm", arm), line.get("seed", seed)
        eval_index = line.get("eval_index")
        restarts = line.get("restarts")
        wall, since = line.get("wall_s"), line.get("t_since_start_s")
        x = line.get("x") or row.get("x") or {}
        basis = line.get("capex_basis") or breakdown.get("capex_basis")
    else:
        converged = gate.get("status") == "ok"
        feasible = None
        failure = None if converged else gate.get("failure_label")
        reasons = _mapping(gate.get("sizing_failure")).get("reasons")
        values = {k: _number(metrics.get(k)) for k in (*OBJECTIVES, *REPORTED)}
        arm_value, seed_value, eval_index = arm, seed, index
        restarts = sum(
            1 for e in row.get("g1_events") or () if isinstance(e, Mapping) and e.get("event") == "restart"
        )
        wall = since = None
        x = row.get("x") or {}
        basis = breakdown.get("capex_basis")
    return {
        "eval_id": (paper or {}).get("eval_id", row.get("eval_id")),
        "eval_index": eval_index,
        "origin": origin,
        "phase": phase_of(origin, arm_value),
        "search_row": origin in SEARCH_ORIGINS,
        "verifies": row.get("verifies"),
        "arm": arm_value,
        "seed": seed_value,
        "converged": converged,
        "feasible": feasible,
        "failure_class": failure,
        "failure_reasons": "; ".join(map(str, reasons)) if isinstance(reasons, (list, tuple)) else reasons,
        "restarts": restarts,
        **values,
        "capex_basis": basis,
        "edge_items": len(breakdown.get("capex_screening_edge_items") or ()),
        "parallel_items": len(breakdown.get("capex_screening_parallel_items") or ()),
        "wall_s": _number(wall),
        "t_since_start_s": _number(since),
        "x": dict(x) if isinstance(x, Mapping) else x,
    }


# -- the front -------------------------------------------------------------------------------------------


def _verify_row(
    point: Mapping[str, Any], rows: Mapping[int, Mapping[str, Any]]
) -> Mapping[str, Any] | None:
    """The check row whose metrics are the point's verified metrics (F1's linked row);
    else the last verify row of the subject."""
    subject = point.get("eval_id")
    verified = _mapping(point.get("metrics_verified"))
    candidates = [
        r for r in rows.values() if r.get("origin") == "verify" and r.get("verifies") == subject
    ]
    for row in reversed(candidates):
        metrics = _mapping(row.get("metrics"))
        if all(_number(metrics.get(k)) == _number(verified.get(k)) for k in OBJECTIVES):
            return row
    return candidates[-1] if candidates else None


def _front(
    data: Mapping[str, Any] | None,
    rows: Mapping[int, Mapping[str, Any]],
    a3_choice: Any,
    notes: list[str],
) -> list[dict[str, Any]]:
    if data is None:
        return []
    points = data.get("points")
    if not isinstance(points, list):
        raise LoadError(f"{FRONT_FILE} holds no list of points")
    selection = _mapping(data.get("selection"))
    recommended = set(selection.get("recommended_ids") or ())
    out = []
    for point in points:
        if not isinstance(point, Mapping):
            raise LoadError(f"{FRONT_FILE}: a point is not an object")
        verified = _mapping(point.get("metrics_verified"))
        search = _mapping(point.get("metrics_search"))
        within = _mapping(point.get("verification")).get("within_epsilon")
        check = _verify_row(point, rows)
        out.append(
            {
                "eval_id": point.get("eval_id"),
                "verified": point.get("verified") is True,
                "within_epsilon": within,
                **{k: _number(verified.get(k)) for k in OBJECTIVES},
                "energy_GJ_t": _number(verified.get("energy_GJ_t")),
                "purity": _number(verified.get("purity")),
                **{f"{k}_search": _number(search.get(k)) for k in OBJECTIVES},
                "energy_GJ_t_search": _number(search.get("energy_GJ_t")),
                "purity_search": _number(search.get("purity")),
                "verify_eval_id": None if check is None else check.get("eval_id"),
                "knee": point.get("knee") is True,
                "tac_minimal": point.get("tac_minimal") is True,
                "recommended": point.get("eval_id") in recommended,
                "a3_recommended": a3_choice is not None and point.get("eval_id") == a3_choice,
                "x": dict(_mapping(point.get("x"))),
            }
        )
    unverified = [p["eval_id"] for p in out if not p["verified"]]
    if unverified:
        notes.append(f"{FRONT_FILE}: points not verified: {unverified}")
    return out


def _design(x: Any) -> tuple[tuple[str, Any], ...]:
    """A design's key (``STRUCTURE.md``, 4.10, as amendment 162, 162.4 words it): the pairs
    of each variable name in ``x`` with its value, where a finite number that is no bool
    becomes ``float(format(v, ".12g"))`` and is compared as a number (so ``-0.0`` and
    ``0.0`` are one value, and so are ``1`` and ``1.0``), and any other value becomes its
    JSON text (so ``true`` is not ``1``)."""
    return tuple(
        sorted(
            (
                str(name),
                float(f"{value:.{DESIGN_DIGITS}g}")
                if _number(value) is not None
                else json.dumps(value, sort_keys=True, default=str),
            )
            for name, value in _mapping(x).items()
        )
    )


def front_counts(
    front: Sequence[Mapping[str, Any]],
    epsilon: Mapping[str, Any] | None,
    rows: Mapping[int, Mapping[str, Any]] | Iterable[Mapping[str, Any]] | None = None,
    base_case_id: Any = None,
) -> dict[str, Any]:
    """The counts of the delivered front by the rows of ``STRUCTURE.md``, 4.10, as amendment
    162, 162.4 words them, keyed and ordered as ``FRONT_COUNT_FIELDS``, from the entries of
    the table ``front`` (one per point of ``pareto_front.json``), the ``epsilon`` of
    ``search.json`` and the ledger's rows (a list, or a mapping by ``eval_id``): the same
    numbers as A-S1's ``paper_log.front_counts`` on every input (162.3, item 3).

    A point is outside epsilon when its ``within_epsilon`` is false, and unknown when it is
    null or missing (any other value is neither). It is outside in an objective when, for at
    least one of the three objectives, its verified value, its search value and that
    objective's ``epsilon`` are finite numbers and the two values differ by more than the
    ``epsilon``; an objective without them does not count. A point is on the strict front
    when its three verified objectives are finite numbers and no other such point is at
    least as good in all three and better in one (two equal points both count). Two points
    are one design when their keys (``_design``) are equal. The subjects solved again are
    the different whole numbers (an ``int``, no bool) in ``verifies`` of the rows of origin
    ``verify`` whose ``base_case_id`` equals ``base_case_id``; both counts of them are null
    without the ledger (``rows`` None). ``not_delivered_by_disposition`` is null, as F1's
    dispositions are in no file."""
    eps = {k: _number(_mapping(epsilon).get(k)) for k in OBJECTIVES}

    def off(point: Mapping[str, Any], key: str) -> bool:
        second, first, limit = _number(point.get(key)), _number(point.get(f"{key}_search")), eps[key]
        return second is not None and first is not None and limit is not None and abs(second - first) > limit

    values = [[_number(p.get(k)) for k in OBJECTIVES] for p in front]
    complete = [v for v in values if all(x is not None for x in v)]
    resolved = not_delivered = None
    if rows is not None:
        ledger = rows.values() if isinstance(rows, Mapping) else rows
        subjects = {
            r["verifies"]
            for r in ledger
            if r.get("origin") == "verify"
            and type(r.get("verifies")) is int
            and r.get("base_case_id") == base_case_id
        }
        resolved = len(subjects)
        not_delivered = len(subjects - {p.get("eval_id") for p in front})
    return {
        "outside_epsilon_points": sum(1 for p in front if p.get("within_epsilon") is False),
        "outside_epsilon_objective_points": sum(1 for p in front if any(off(p, k) for k in OBJECTIVES)),
        "within_epsilon_unknown_points": sum(1 for p in front if p.get("within_epsilon") is None),
        "strict_front_points": sum(non_dominated(complete)),
        "distinct_designs": len({_design(p.get("x")) for p in front}),
        "resolved_subjects": resolved,
        "resolved_not_delivered": not_delivered,
        "not_delivered_by_disposition": None,
    }


NO_DELIVERY = "F1 wrote no delivery in the last invocation"
"""The start of the reason when the summary shows no delivery (amendment 162, 162.3, item 2)."""


UNKNOWN_FORM = "the summary is in no known form"
"""The start of the reason when the summary neither gives counts nor shows a delivery or none."""


def _no_delivery(summary_file: Any, block: Any) -> tuple[bool, str]:
    """``(shown, what)``: whether the summary shows that F1 delivered nothing in its last
    invocation (``front`` null, ``front.counts`` null, ``front.verification`` null, or the
    status ``search_incomplete``; amendment 162, 162.3, item 2, and ``STRUCTURE.md`` 4.10),
    and what in it shows that, or else why its form is not known."""
    if not isinstance(summary_file, Mapping):
        return False, f"{PAPER_SUMMARY} is not an object"
    if "front" not in summary_file:
        return False, "it has no key front"
    if block is None:
        return True, "front is null (F1 was not called)"
    if not isinstance(block, Mapping):
        return False, "front is not an object"
    if "counts" in block:
        if block["counts"] is None:
            return True, "front.counts is null"
        return False, "front.counts is not an object"
    if "verification" not in block:
        return False, "front has no key verification"
    status = block["verification"]
    if status is None:
        return True, "front.verification is null (F1 failed)"
    if status == "search_incomplete":
        return True, "the status search_incomplete"
    return False, f"front.verification is {status!r}, no status"


def _source_of(
    summary_file: Any, has_summary: bool, delivered: bool, search: Path | None
) -> tuple[str, dict[str, Any] | None, str | None, str | None]:
    """``(source, counts, why, note)`` of the front's counts by amendment 162, 162.3, item 2
    (157.4, item 3 changed), decided from the summary and from whether ``pareto_front.json``
    exists, before that file is parsed (amendment 169, 169.3, item 2 (a)). ``summary``: the
    ``front.counts`` of ``paper_summary.json`` is an object without ``error`` (``counts`` is
    that object). ``computed``: ``pareto_front.json`` exists and there is no summary, or
    ``front.counts`` holds ``error``, or ``front`` holds a status other than
    ``search_incomplete`` in ``verification`` and no key ``counts`` (a run from a build before
    157.3). ``none`` in every other case: the summary says that F1 wrote no delivery in the
    last invocation (``front`` null, ``front.counts`` null, ``front.verification`` null, or
    the status ``search_incomplete``), and a ``pareto_front.json`` in the folder may be
    older; or the summary is in no known form (``_no_delivery``); or there is no file to
    count. ``load_run`` never reads a ``pareto_front.json`` of the source ``none``: it shows
    no point of it, and one line says that it stands in the folder and why (amendment 165,
    165.6, item 2). ``note`` is the note of a failed count of the summary, or None.
    ``summary_file`` is the parsed ``paper_summary.json`` (None when there is none, as
    ``has_summary`` says)."""
    if search is None:  # _folders finds a search folder by its ledger
        return "none", None, "no search folder with an E1 ledger", None
    summary = summary_file if isinstance(summary_file, Mapping) else {}
    block = summary.get("front")
    given = block.get("counts") if isinstance(block, Mapping) else None
    if isinstance(given, Mapping) and "error" not in given:
        return "summary", dict(given), None, None
    failed = None
    if not has_summary:
        why = f"no {PAPER_SUMMARY}"
    elif isinstance(given, Mapping):
        why = f"the summary's count failed ({given.get('error')})"
        failed = f"{PAPER_SUMMARY}: front.counts holds an error ({given.get('error')})"
    elif (
        isinstance(block, Mapping)
        and "counts" not in block
        and isinstance(block.get("verification"), str)
        and block.get("verification") not in ("", "search_incomplete")
    ):
        why = f"the summary has no front.counts (a build before amendment 157, 157.3; status {block['verification']})"
    else:  # the caller reads no such file and says why in one line (amendment 165, 165.6; 169.3, item 2)
        shown, what = _no_delivery(summary_file, block)
        return "none", None, f"{NO_DELIVERY if shown else UNKNOWN_FORM}: {what}", None
    if not delivered:
        note = None if failed is None else f"{failed}; there is no {FRONT_FILE}, so no counts are made"
        return "none", None, f"{why}; no {FRONT_FILE}", note
    return "computed", None, why, None if failed is None else f"{failed}; the counts are computed here"


def _count(
    decided: tuple[str, dict[str, Any] | None, str | None, str | None],
    front: Sequence[Mapping[str, Any]],
    search: Path | None,
    rows: Sequence[Mapping[str, Any]] | None,
    base_case_id: Any,
    notes: list[str],
) -> tuple[dict[str, Any] | None, str, str | None]:
    """``(front_counts, its source, why)`` from what ``_source_of`` decided: the summary's
    counts, or (the source ``computed``) the counts of ``front_counts`` over the entries of
    the table ``front`` with the ``epsilon`` of ``search.json`` and the ledger's rows (None
    when the ledger file is absent), a note naming an objective without a finite
    ``epsilon``; or none."""
    source, given, why, note = decided
    if note:
        notes.append(note)
    if source != "computed" or search is None:
        return given, source, why
    epsilon = _mapping(_optional_json(search / SEARCH_FILE)).get("epsilon")
    epsilon = epsilon if isinstance(epsilon, Mapping) else None
    missing = [k for k in OBJECTIVES if _number(_mapping(epsilon).get(k)) is None]
    if missing:
        notes.append(
            f"{SEARCH_FILE}: no finite epsilon for {', '.join(missing)}; no point counts as outside epsilon in "
            f"{'that objective' if len(missing) == 1 else 'those objectives'}"
        )
    return front_counts(front, epsilon, rows, base_case_id), "computed", why


# -- the agents --------------------------------------------------------------------------------------------


def _agent_rows(
    folder: Path, notes: list[str]
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    """``(agents, records, tries)`` from the harness's files (or nothing)."""
    agents_dir = folder / AGENTS_DIR
    if not agents_dir.is_dir():
        return [], [], []
    tries = _read_jsonl(agents_dir / CALL_LOG, notes)
    records = []
    for path in sorted(agents_dir.glob("*.json")):
        payload = _optional_json(path)
        if isinstance(payload, Mapping) and payload.get("format") == RECORD_FORMAT:
            records.append(
                {
                    "agent": payload.get("agent"),
                    "call_id": payload.get("call_id"),
                    "source": payload.get("source"),
                    "fallback_reason": payload.get("fallback_reason"),
                    "tries": payload.get("tries"),
                    "accepted_try": payload.get("accepted_try"),
                    "live": payload.get("live"),
                    "started_utc": payload.get("started_utc"),
                    "code_commit": payload.get("code_commit"),
                }
            )
    records.sort(key=lambda r: (str(r.get("started_utc") or ""), str(r.get("call_id") or "")))
    summary = _optional_json(agents_dir / AGENT_SUMMARY)
    per_agent: Mapping[str, Any]
    if isinstance(summary, Mapping) and summary.get("format") == SUMMARY_FORMAT:
        per_agent = _mapping(summary.get("agents"))
    else:
        if summary is not None:
            notes.append(f"{AGENTS_DIR}/{AGENT_SUMMARY}: not the harness's summary format; counted here")
        per_agent = _count_agents(tries, records)
    rows = []
    for agent in sorted(per_agent):
        a = _mapping(per_agent[agent])
        accepted = _mapping(a.get("accepted_on_try"))
        outcomes = _mapping(a.get("outcomes"))
        fallbacks = {k: v for k, v in _mapping(a.get("fallbacks")).items() if v}
        latency = _mapping(a.get("latency_s"))
        rows.append(
            {
                "agent": agent,
                "calls": a.get("calls"),
                "records": a.get("records"),
                "tries": a.get("tries"),
                "live_tries": a.get("live_tries"),
                "accepted_on_try_1": accepted.get("1", 0),
                "accepted_on_try_2": accepted.get("2", 0),
                "accepted_on_try_3": accepted.get("3", 0),
                "rejected_tries": outcomes.get("rejected", 0),
                "llm_error_tries": outcomes.get("llm_error", 0),
                "deadline_tries": outcomes.get("deadline", 0),
                "pin_not_kept_tries": outcomes.get("pin_not_kept", 0),
                "source_llm": a.get("source_llm"),
                "fallbacks": sum(int(v) for v in fallbacks.values()),
                "fallback_reasons": "; ".join(f"{k}: {v}" for k, v in sorted(fallbacks.items())),
                "tokens_total": _mapping(a.get("tokens")).get("total"),
                "latency_median_s": latency.get("median"),
                "latency_max_s": latency.get("max"),
            }
        )
    return rows, records, tries


CHAIN_AGENTS = ("basis", "reader", "builder", "reviewer")
"""The chain's agents (STRUCTURE.md section 5); A1 to A4 are the search's."""


def chain_and_search_agents(folder: str | Path) -> list[dict[str, Any]]:
    """The agent table of a chain run folder beside its search (task 6): the rows of the chain
    folder's own ``agents/`` with ``side`` "chain", then those of each search run folder under
    ``search/<run_id>/`` (or of ``folder`` itself when it is a search run folder) with ``side``
    "search" and its ``search_run``. A folder with neither gives no row."""
    root = Path(folder)
    notes: list[str] = []

    def tagged(side: str, search_run: str | None, found: list[dict[str, Any]]) -> list[dict[str, Any]]:
        out = []
        for row in found:
            chain_agent = str(row.get("agent")).lower() in CHAIN_AGENTS
            note = None if chain_agent == (side == "chain") else f"agent {row.get('agent')} found on the {side} side"
            out.append({"side": side, "search_run": search_run, **row, "note": note})
        return out

    if (root / RUN_MANIFEST).is_file():  # a launcher's run folder: its agents are the search's
        return tagged("search", root.name, _agent_rows(root, notes)[0])
    rows = tagged("chain", None, _agent_rows(root, notes)[0])
    holder = root / SEARCH_DIR
    for search in sorted(d for d in holder.iterdir() if d.is_dir()) if holder.is_dir() else []:
        rows += tagged("search", search.name, _agent_rows(search, notes)[0])
    return rows


def _usage_total(usage: Any) -> int:
    usage = _mapping(usage)
    total = usage.get("total_tokens")
    if _number(total) is not None:
        return int(total)
    parts = [usage.get(k) for k in ("input_tokens", "prompt_tokens", "output_tokens", "completion_tokens")]
    return int(sum(v for v in parts if _number(v) is not None))


def _count_agents(
    tries: Sequence[Mapping[str, Any]], records: Sequence[Mapping[str, Any]]
) -> dict[str, Any]:
    """The harness summary's counts, made here when ``summary.json`` is absent."""
    names = sorted({str(t.get("agent")) for t in tries} | {str(r.get("agent")) for r in records})
    out: dict[str, Any] = {}
    for agent in names:
        mine = [t for t in tries if str(t.get("agent")) == agent]
        recs = [r for r in records if str(r.get("agent")) == agent]
        durations = [float(t["duration_s"]) for t in mine if _number(t.get("duration_s")) is not None]
        accepted = Counter(str(t.get("try")) for t in mine if t.get("outcome") == "accepted")
        out[agent] = {
            "calls": len({t.get("call_id") for t in mine}),
            "records": len(recs),
            "tries": len(mine),
            "live_tries": sum(1 for t in mine if t.get("live") is True),
            "accepted_on_try": {str(n): accepted.get(str(n), 0) for n in (1, 2, 3)},
            "outcomes": dict(Counter(str(t.get("outcome")) for t in mine)),
            "source_llm": sum(1 for r in recs if r.get("source") == "llm"),
            "fallbacks": dict(
                Counter(str(r.get("fallback_reason")) for r in recs if r.get("source") == "fallback")
            ),
            "tokens": {"total": sum(_usage_total(t.get("usage")) for t in mine)},
            "latency_s": {
                "median": round(statistics.median(durations), 3) if durations else None,
                "max": round(max(durations), 3) if durations else None,
            },
        }
    return out


def _a4_rows(events: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    return [{k: e.get(k) for k in A4_COLUMNS} for e in events]


def live_linked(
    agent: str,
    call_id: Any,
    tries: Sequence[Mapping[str, Any]],
    pin: Mapping[str, Any] | None,
) -> bool:
    """Amendment 6, line 2: a record of source ``llm`` counts only when its call id has
    an accepted live try with the agent's pinned model in ``llm_calls.jsonl`` (as A-S1's
    check command links them)."""
    entries = _mapping(_mapping(pin).get("agents"))
    pinned = _mapping(entries.get(agent)).get("model")
    if pinned is None or not isinstance(call_id, str):
        return False
    return any(
        t.get("call_id") == call_id
        and t.get("agent") == agent
        and t.get("outcome") == "accepted"
        and t.get("live") is True
        and t.get("requested_model") == pinned
        for t in tries
    )


def crash_trigger(events: Sequence[Mapping[str, Any]]) -> tuple[str | None, str]:
    """The trigger id of the drill's crash: the trigger of kind ``crash`` whose
    ``at_eval_id`` is the ``crash_drill`` line's ``before_eval_id``, as A-S3's ``check_a4``
    takes it and A-S1's ``crash_decision`` is to take it (amendment 147, 147.3, item 2: the
    window of a later crash's trigger can hold the drill's row too, so no trigger is taken by
    its window). One trigger id at that row; else None and why: no drill, no row in its line
    (a bool would match eval id 1), no trigger or several at the row."""
    drills = [e for e in events if e.get("event") == "crash_drill"]
    if not drills:
        return None, "no crash drill"
    if len(drills) > 1:
        return None, f"{len(drills)} crash_drill lines, not one"
    row = drills[0].get("before_eval_id")
    if isinstance(row, bool) or not isinstance(row, int):
        return None, "the crash_drill line holds no row (before_eval_id)"
    ids = {
        str(e.get("trigger_id"))
        for e in events
        if e.get("event") == "trigger" and e.get("kind") == "crash" and e.get("at_eval_id") == row
    }
    if not ids:
        return None, f"no crash trigger at the drill's row {row}"
    if len(ids) > 1:
        return None, f"{len(ids)} crash triggers at the drill's row {row}, not one"
    return ids.pop(), ""


def _acted_from_model(
    records: Sequence[Mapping[str, Any]],
    a3: Mapping[str, Any] | None,
    events: Sequence[Mapping[str, Any]],
    agents_on: bool,
    tries: Sequence[Mapping[str, Any]],
    pin: Mapping[str, Any] | None,
) -> tuple[dict[str, str], dict[str, int]]:
    """Per agent: ``model``, ``fallback (<reason>)``, ``llm record, no live try``, ``not
    called`` or ``off`` (A4: at the drill's crash trigger); and A4's counts at the other
    triggers (amendment 6, lines 2 to 6): at every crash trigger other than the drill's,
    its ends that did not come from the model (a decision of another source than ``llm``,
    an ``a4_error``, a ``not_asked``) in ``a4_not_from_model_other_crashes`` (amendment
    155, 155.3, item 4: such a crash fails no run); at the triggers of the other kinds,
    its fallbacks, errors and triggers not asked. A trigger's kind is the ``kind`` that
    each of its events carries, as A-S3's ``event_counts`` counts them by kind."""
    acted: dict[str, str] = {}
    for agent in ("A1", "A2", "A3"):
        mine = [r for r in records if r.get("agent") == agent]
        falls = [r for r in mine if r.get("source") == "fallback"]
        llm = [r for r in mine if r.get("source") == "llm"]
        if falls:
            reasons = sorted({str(r.get("fallback_reason")) for r in falls})
            acted[agent] = f"fallback ({', '.join(reasons)})"
        elif llm and all(live_linked(agent, r.get("call_id"), tries, pin) for r in llm):
            acted[agent] = "model"
        elif llm:
            acted[agent] = "llm record, no accepted live try with the pinned model"
        else:
            acted[agent] = "not called" if agents_on else "off"
    if a3 is not None and acted.get("A3") in ("not called", "off"):
        acted["A3"] = (
            "llm record, no accepted live try with the pinned model"
            if a3.get("source") == "llm"
            else f"fallback ({a3.get('fallback_reason')})"
        )
    tid, why = crash_trigger(events)
    own = [e for e in events if tid is not None and str(e.get("trigger_id")) == tid]
    decisions = [e for e in own if e.get("event") == "decision"]
    if tid is None:
        acted["A4"] = why if (agents_on or events) else "off"
    elif len(decisions) == 1:
        decision = decisions[0]
        if decision.get("source") != "llm":
            acted["A4"] = f"fallback at the crash ({decision.get('fallback_reason')})"
        elif live_linked("A4", decision.get("call_id"), tries, pin):
            acted["A4"] = "model at the crash"
        else:
            acted["A4"] = "llm decision at the crash, no accepted live try with the pinned model"
    elif decisions:
        acted["A4"] = f"{len(decisions)} decisions at the crash"
    else:
        other = next(
            (e.get("event") for e in own if e.get("event") in ("a4_error", "not_asked", "not_decided")),
            "no decision",
        )
        acted["A4"] = f"{other} at the crash"
    others = [e for e in events if tid is None or str(e.get("trigger_id")) != tid]
    crashes = [e for e in others if e.get("kind") == "crash"]
    rest = [e for e in others if e.get("kind") != "crash"]

    def fallback(e: Mapping[str, Any]) -> bool:
        return e.get("event") == "decision" and e.get("source") != "llm"

    counts = {
        "a4_not_from_model_other_crashes": sum(
            1 for e in crashes if fallback(e) or e.get("event") in ("a4_error", "not_asked")
        ),
        "a4_fallbacks_other": sum(1 for e in rest if fallback(e)),
        "a4_errors_other": sum(1 for e in rest if e.get("event") == "a4_error"),
        "a4_not_asked_other": sum(1 for e in rest if e.get("event") == "not_asked"),
    }
    return acted, counts


# -- the whole folder --------------------------------------------------------------------------------------


def _case_of(base_case_id: Any) -> str | None:
    """The case name of a ``<case_name>-<16 hex>`` base case id."""
    if not isinstance(base_case_id, str):
        return None
    match = re.fullmatch(r"(.+)-[0-9a-f]{16}", base_case_id)
    return match.group(1) if match else base_case_id


def _frame_of(
    folder: Path, summary: Mapping[str, Any], notes: list[str]
) -> tuple[dict[str, Any] | None, str | None, Path | None]:
    """The run's fixed frame and its SHA-256: ``hv_frame.json`` of the run folder (its
    hash must be the summary's), else the file the summary names. The launcher records
    ``--hv-frame`` as it was typed, so a relative path is tried from the working folder
    and from each folder above the run folder, and only a file whose frame hash is the
    summary's is taken. When none is found, the summary's hash is still returned, so
    that a frame given by hand can be checked against it."""
    expected = summary.get("hv_frame_sha256")
    own = folder / FRAME_FILE
    if own.is_file():
        frame, digest = read_frame(own)
        if expected not in (None, digest):
            raise LoadError(f"{own}: frame sha256 {digest} is not the summary's {expected}")
        return frame, digest, own
    named = summary.get("hv_frame")
    candidates: list[Path] = []
    if isinstance(named, str) and named:
        path = Path(named)
        if path.is_absolute():
            candidates.append(path)
        else:
            candidates += [Path.cwd() / path, *(parent / path for parent in folder.resolve().parents), folder / path]
    for path in candidates:
        if not path.is_file():
            continue
        frame, digest = read_frame(path)
        if expected in (None, digest):
            return frame, digest, path
        notes.append(f"{path} holds frame {digest[:12]}, not the run's {str(expected)[:12]}; not taken")
    if summary:
        notes.append(
            "no frame file found for this run"
            + (f"; its recorded frame is {str(expected)[:12]}" if expected else "")
        )
    return None, expected if isinstance(expected, str) else None, None


def load_run(path: str | Path, *, search_id: str | None = None) -> RunTables:
    """Every table of one run folder (or of one search folder given directly)."""
    notes: list[str] = []
    folder, search = _folders(Path(path), search_id, notes)
    tables = RunTables(folder=folder, search_folder=search, notes=notes)
    manifest = _optional_json(folder / RUN_MANIFEST)
    invocations = [e for e in _mapping(manifest).get("invocations") or () if isinstance(e, Mapping)]
    launched = [e for e in invocations if isinstance(e.get("launcher"), Mapping)]
    last = launched[-1] if launched else (invocations[-1] if invocations else {})
    launcher = _mapping(last.get("launcher"))
    summary_file = _optional_json(search / PAPER_SUMMARY) if search else None
    summary = _mapping(summary_file)
    pin = _mapping(_optional_json(search / LAUNCHER_PIN)) if search else {}
    arm = summary.get("arm", pin.get("arm", launcher.get("arm")))
    seed = summary.get("seed", pin.get("seed", launcher.get("seed")))

    rows_list = _read_jsonl(search / E1_LEDGER, notes) if search else []
    rows = {int(r["eval_id"]): r for r in rows_list if isinstance(r.get("eval_id"), int)}
    tables.rows = rows
    paper = _read_jsonl(search / PAPER_LEDGER, notes) if search else []
    if search and not paper:
        notes.append(f"no {PAPER_LEDGER}: feasibility is unknown and timing is empty")
    by_paper = {p.get("eval_id"): p for p in paper}
    index = 0
    for row in rows_list:
        origin = row.get("origin")
        index += 1 if origin in SEARCH_ORIGINS else 0
        tables.evaluations.append(
            _evaluation(
                row,
                by_paper.get(row.get("eval_id")),
                arm,
                seed,
                index if origin in SEARCH_ORIGINS else None,
            )
        )
        tables.flags.extend(_flags_of(row))
        tables.capex_items.extend(item_lines(row))
    missing = [p.get("eval_id") for p in paper if p.get("eval_id") not in rows]
    if missing:
        notes.append(f"paper lines without an E1 row: {missing}")
        for line in paper:
            if line.get("eval_id") in missing:
                tables.evaluations.append(_evaluation(None, line, arm, seed, None))

    a3 = _optional_json(search / A3_FILE) if search else None
    a3 = a3 if isinstance(a3, Mapping) else None
    a3_choice = None
    if a3 is not None:  # B-S2's write_tradeoff: the answer holds the choice
        a3_choice = _mapping(a3.get("answer")).get("recommended_eval_id")
    # amendment 169, 169.3, item 2 (a): the source of the counts is decided before pareto_front.json is parsed,
    # and a file that will be hidden (the source "none") is never parsed
    front_path = search / FRONT_FILE if search else None
    delivered = front_path is not None and front_path.is_file()
    decided = _source_of(summary_file, search is not None and (search / PAPER_SUMMARY).is_file(), delivered, search)
    hidden = delivered and decided[0] == "none"
    front_data = None
    if delivered and not hidden:
        front_data = _read_json(front_path)
        if not isinstance(front_data, Mapping):
            raise LoadError(f"{FRONT_FILE} is not an object")
    tables.front = _front(front_data, rows, a3_choice, notes)

    agents, records, tries = _agent_rows(folder, notes)
    tables.agents, tables.agent_records = agents, records
    events = _read_jsonl(search / A4_EVENTS, notes) if search else []
    tables.a4_events = _a4_rows(events)
    agents_on = (folder / AGENTS_DIR).is_dir()
    model_pin = _optional_json(folder / AGENTS_DIR / MODEL_PIN)
    acted, a4_counts = _acted_from_model(
        records, a3, events, agents_on, tries, model_pin if isinstance(model_pin, Mapping) else None
    )

    frame, frame_sha, frame_path = _frame_of(folder, summary, notes) if search else (None, None, None)
    tables.frame, tables.frame_sha256, tables.frame_path = frame, frame_sha, frame_path

    search_rows = tables.search_evaluations()
    commits = [str(e["code_commit"]) for e in (_mapping(x.get("launcher")) for x in launched) if e.get("code_commit")]
    commit = summary.get("code_commit") or launcher.get("code_commit")
    if commit is None and paper:
        commit = paper[0].get("code_commit")
    if commit is None:  # a try that stopped before the search (A1's fallback): the agents' commit
        commit = next((r.get("code_commit") for r in records if r.get("code_commit")), None) or next(
            (t.get("code_commit") for t in tries if t.get("code_commit")), None
        )
    if commit is not None and commit not in commits:
        commits.append(str(commit))
    dirty = summary.get("code_dirty", launcher.get("code_dirty"))
    flag_counts = Counter(f["flag"] for f in tables.flags if f["origin"] in SEARCH_ORIGINS)
    flagged_rows = {
        name: len({f["eval_id"] for f in tables.flags if f["flag"] == name and f["origin"] in SEARCH_ORIGINS})
        for name in flag_counts
    }
    base_case_id = last.get("base_case_id") or next(
        (r.get("base_case_id") for r in rows_list if r.get("base_case_id")), None
    )
    counts, counts_source, counts_reason = _count(
        decided,
        tables.front,
        search,
        rows_list if search is not None and (search / E1_LEDGER).is_file() else None,
        base_case_id,
        notes,
    )
    told = _mapping(summary.get("front")).get("verified_points")
    if front_data is not None and isinstance(told, int) and not isinstance(told, bool) and told != len(tables.front):
        # amendment 162, 162.3, item 4 (c): only where the file is read (the sources summary and computed), so
        # never where it is hidden (169.3, item 2 (a) and (b))
        notes.append(
            f"{PAPER_SUMMARY}: front.verified_points is {told}, while {FRONT_FILE} holds {len(tables.front)} "
            f"point(s) (the summary may be older than the file; amendment 162, 162.3, item 4)"
        )
    front_not_shown = None
    if hidden:
        # amendment 165, 165.6, item 2: no point of a pareto_front.json that the run does not vouch for; its points
        # are shown only where the counts come from the summary or may be computed from that file; the file is not
        # read (169.3, item 2 (a)), so no note of its points names it (item 2 (b))
        older = "; the file may be older than that invocation" if str(counts_reason).startswith(NO_DELIVERY) else ""
        front_not_shown = (
            f"{FRONT_FILE} stands in the folder and is not read, shown or counted: {counts_reason}{older} "
            "(amendment 165, 165.6; 169.3)"
        )
        notes.append(front_not_shown)
    # amendment 169, 169.3, item 2 (d), RULED: an invocation that writes no new summary leaves the older one. The
    # summary's run_id is compared with the last invocation that has a launcher record on the search folder read
    # (its search_id; 172.4, item 6 (a)), and the note quotes how that invocation ended (its "ended"; item 6 (b))
    own = [e for e in launched if search is not None and e.get("search_id") == search.name]
    said = summary.get("run_id")
    own_id = own[-1].get("run_id") if own else None
    if said is not None and own_id is not None and said != own_id:
        ended = own[-1].get("ended")
        end = f'which ended "{ended}"' if ended else "whose end is not recorded"
        notes.append(
            f"{PAPER_SUMMARY} holds run_id {said}, not that of the last invocation with a launcher record on this "
            f"search folder ({own_id}), {end}: that invocation wrote no new summary, so this summary may be older "
            "than it (amendment 169, 169.3, item 2 (d); 172.4, item 6)"
        )
    phases = Counter(e["phase"] for e in search_rows)
    record_check = folder / RECORD_CHECK
    llm_calls = folder / AGENTS_DIR / CALL_LOG
    tables.facts = {
        "run_folder": str(folder),
        "run_name": _mapping(manifest).get("run_name", folder.name),
        "case": _case_of(base_case_id),
        "base_case_id": base_case_id,
        "search_id": search.name if search else None,
        "run_ids": [e.get("run_id") for e in invocations],
        "invocations": len(invocations),
        "started_at": invocations[0].get("started_at") if invocations else None,
        "ended": last.get("ended"),
        "arm": arm,
        "seed": seed,
        "code_commit": commit,
        "code_commits": list(dict.fromkeys(commits)),
        "code_dirty": dirty,
        "launcher_version": summary.get("launcher_version", launcher.get("launcher_version")),
        "costing": summary.get("costing", launcher.get("costing")),
        "engine_version": summary.get("engine_version"),
        "overrides": summary.get("overrides", launcher.get("overrides")),
        "budget": summary.get("budget"),
        "rows": len(search_rows),
        "checks": sum(1 for e in tables.evaluations if not e["search_row"]),
        "converged_rows": sum(1 for e in search_rows if e["converged"]),
        "converged_rows_with_objectives": sum(
            1 for e in search_rows if e["converged"] and all(e[k] is not None for k in OBJECTIVES)
        ),
        "feasible_rows": sum(1 for e in search_rows if e["feasible"] and e["converged"]),
        "phase_rows": {p: phases.get(p, 0) for p in (*PHASE_ORDER, *sorted(set(phases) - set(PHASE_ORDER)))},
        "stop_rule": summary.get("stop_rule"),
        "exit": summary.get("exit"),
        "final_hv": summary.get("final_hv"),
        "front_size_summary": summary.get("front_size"),
        "front_verification": _mapping(summary.get("front")).get("verification"),
        "front_points": len(tables.front),
        "verified_front_points": sum(1 for p in tables.front if p["verified"]),
        "front_counts": counts,
        "front_counts_source": counts_source,
        "front_counts_reason": counts_reason,
        "front_not_shown": front_not_shown,
        "flag_counts": dict(flag_counts),
        "flagged_rows": flagged_rows,
        "sizing_failed": sum(1 for e in search_rows if e["failure_class"] == SIZING_FAILED),
        "hv_frame": str(frame_path) if frame_path else None,
        "hv_frame_sha256": frame_sha,
        "f2_tables": all((search / name).is_file() for name in F2_FILES) if search else False,
        "agents_on": agents_on,
        "acted_from_model": acted,
        **a4_counts,
        "a3_source": None if a3 is None else a3.get("source"),
        "a3_recommended_eval_id": "-" if hidden else a3_choice,  # amendment 169, 169.3, item 2 (e)
        "a4_summary": _optional_json(search / A4_SUMMARY) if search else None,
        "model_pin": model_pin,
        "llm_calls_sha256": sha256_file(llm_calls),
        "llm_call_tries": len(tries),
        "record_check_sha256": sha256_file(record_check),
        "record_check": _optional_json(record_check),
    }
    return tables


# -- writing the tables ----------------------------------------------------------------------------------------


def _cell(value: Any) -> Any:
    if isinstance(value, (dict, list, tuple)):
        return json.dumps(value, sort_keys=True, ensure_ascii=True)
    if value is None:
        return ""
    return value


def write_csv(path: Path, rows: Iterable[Mapping[str, Any]], columns: Sequence[str]) -> Path:
    with open(path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(columns)
        for row in rows:
            writer.writerow([_cell(row.get(c)) for c in columns])
    return path


def check_out_folder(out: Path, inputs: Iterable[Path]) -> None:
    """Refuse an output folder inside a run folder (run folders are read-only)."""
    target = out.resolve()
    for folder in inputs:
        source = Path(folder).resolve()
        if target == source or source in target.parents:
            raise LoadError(f"the output folder {out} lies inside the run folder {folder}")


def write_tables(tables: RunTables, out: Path) -> list[Path]:
    check_out_folder(out, [tables.folder])
    out.mkdir(parents=True, exist_ok=True)
    written = [
        write_csv(out / "evaluations.csv", tables.evaluations, EVALUATION_COLUMNS),
        write_csv(out / "front.csv", tables.front, FRONT_COLUMNS),
        write_csv(out / "flags.csv", tables.flags, FLAG_COLUMNS),
        write_csv(out / "capex_items.csv", tables.capex_items, ITEM_COLUMNS),
        write_csv(out / "agents.csv", tables.agents, AGENT_COLUMNS),
        write_csv(out / "agent_records.csv", tables.agent_records, RECORD_COLUMNS),
        write_csv(out / "a4_events.csv", tables.a4_events, A4_COLUMNS),
    ]
    facts = out / "facts.json"
    facts.write_text(
        json.dumps({**tables.facts, "notes": tables.notes}, indent=1, sort_keys=True, default=str) + "\n",
        encoding="utf-8",
    )
    return [*written, facts]


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m tools.paper.load_run",
        description="Read one launcher run folder into plain tables (CSV with --out).",
    )
    parser.add_argument("run_folder", type=Path)
    parser.add_argument("--search-id", help="the search folder to read, when there are several")
    parser.add_argument("--out", type=Path, help="write the tables here as CSV (outside the run folder)")
    args = parser.parse_args(argv)
    try:
        tables = load_run(args.run_folder, search_id=args.search_id)
        if args.out is not None:
            for path in write_tables(tables, args.out):
                print(f"written: {path}")
    except LoadError as error:
        print(f"load_run refused: {error}", file=sys.stderr)
        return 2
    f = tables.facts
    print(
        f"{f['run_name']}: case {f['case']}, arm {f['arm']}, seed {f['seed']}, commit {f['code_commit']}, "
        f"rows {f['rows']} ({f['converged_rows']} converged, {f['feasible_rows']} feasible), "
        f"phases {f['phase_rows']}, exit {f['exit']}, delivered epsilon-front {f['front_points']} point(s) "
        f"(counts: {f['front_counts_source']})"
    )
    if f["agents_on"]:
        print(f"agents: {f['acted_from_model']}")
    for note in tables.notes:
        print(f"note: {note}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
