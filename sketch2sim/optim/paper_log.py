"""What a search logs for the paper (sprint brief A-S1, section 6).

Three files in the search folder, beside E1's ledger:

* ``paper_ledger.jsonl``: one line per E1 row, joined on ``eval_id`` (:data:`FIELDS`):
  the seed and arm, the evaluation index among the search rows, the wall time around
  the ``evaluate`` call, convergence, feasibility, the failure class, the restarts, the
  variable vector, the objectives, and the run's code and input hashes;
* ``hv_curve.csv``: ``eval_index, hv_feasible_normalised, n_feasible``;
* ``paper_summary.json``: the run's arm, seed, budget, rows, checks, stop rule, wall
  time, restarts, feasible share, final hypervolume, front size and exit code; with the
  handbook's switch ``--cards``, also the handbook's retrievals per agent and by mode
  (:func:`handbook_counts`); and under ``front``, the counts of F1's delivered front
  (:func:`front_counts`; ``STRUCTURE.md`` 4.10).

The hypervolume frame has one definition only, A-S2's ``hv_frame`` module
(``fixed_frame``, ``normalise``, ``hypervolume_curve``, ``write_frame``); this module
calls it and never defines a normalisation or a reference of its own.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
from collections.abc import Callable, Mapping, Sequence
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from sketch2sim.optim.engine import reference, rows as engine_rows
from sketch2sim.optim.evaluator import SEARCH_ORIGINS

__all__ = [
    "FIELDS",
    "FRONT_COUNTS",
    "HANDBOOK_KEY",
    "HANDBOOK_LOG",
    "HV_CURVE",
    "OBJECTIVES",
    "PAPER_LEDGER",
    "PAPER_SUMMARY",
    "USE_KEY",
    "PaperLedger",
    "RunFacts",
    "CAPEX_LABEL",
    "OBJECTIVE_LABELS",
    "front_counts",
    "front_size",
    "handbook_counts",
    "hv_curve",
    "load_frame_module",
    "paper_row",
    "write_summary",
]

PAPER_LEDGER = "paper_ledger.jsonl"
HV_CURVE = "hv_curve.csv"
PAPER_SUMMARY = "paper_summary.json"
USE_KEY = "use_beside_limits"
HANDBOOK_LOG = "handbook_log.jsonl"
"""The handbook tool's log in a run folder's ``agents/`` (K-S1;
``briefs/HANDBOOK_RAG_2026-12-04.md``, section 3, item 7): one JSON line per retrieval, with
its ``agent`` and its ``mode``, ``embedding`` or ``exact_only``."""
HANDBOOK_KEY = "handbook"
"""The key of ``paper_summary.json`` with the switch ``cards`` and :func:`handbook_counts` of
the search run's log, written only when ``--cards`` was given, so that a run without the
switch writes today's file (section 11: the retrieval counts by mode and the log's folder)."""
"""The key of ``paper_summary.json`` that gives each use of the run beside its limit
(amendment 23, 23.8, A-S1, item 5; R41; Haochen's point 6): a list of objects
``{"what", "use", "limit", "unit"}``, ``limit`` null where none applies, written by
``run_search.use_beside_limits`` and printed on one line by ``record_check`` (item 7)."""
OBJECTIVES: tuple[str, ...] = ("capex_MUSD", "opex_MUSD_y", "co2e_kg_t")
REPORTED: tuple[str, ...] = ("energy_GJ_t", "purity", "recovery", "co2e_annual_t_y")

CAPEX_LABEL = "CapEx, study estimate"
"""The words for the CapEx axis in any report or figure text (Haochen's cost rules of
1 Dec 20:12): a screening estimate by equipment class, never "plant cost"."""

OBJECTIVE_LABELS: dict[str, str] = {
    "capex_MUSD": f"{CAPEX_LABEL} (MUSD)",
    "opex_MUSD_y": "OpEx (MUSD/y)",
    "co2e_kg_t": "CO2e (kg/t)",
}

FIELDS: tuple[str, ...] = (
    "seed",
    "arm",
    "eval_index",
    "eval_id",
    "origin",
    "wall_s",
    "t_since_start_s",
    "converged",
    "feasible",
    "failure_class",
    "failure_reasons",
    "restarts",
    "x",
    *OBJECTIVES,
    *REPORTED,
    "capex_basis",
    "capex_flags",
    "code_commit",
    "code_dirty",
    "settings_sha256",
    "settings_identity_sha256",
    "variables_sha256",
    "base_sha256",
    "plain_base_sha256",
    "launcher_version",
)
"""The keys of a paper-ledger line, in order."""

FRONT_COUNTS: tuple[str, ...] = (
    "outside_epsilon_points",
    "outside_epsilon_objective_points",
    "within_epsilon_unknown_points",
    "strict_front_points",
    "distinct_designs",
    "resolved_subjects",
    "resolved_not_delivered",
    "not_delivered_by_disposition",
)
"""The fields of ``front.counts`` in ``paper_summary.json`` and in the launcher's JSON line, in
the order of ``STRUCTURE.md`` 4.10 (amendment 157, 157.3): printed, never checked."""
DESIGN_DIGITS = 12
"""Two delivered points are one design when their ``x`` holds the same variables and each
value is equal after rounding to this many significant digits (``STRUCTURE.md`` 4.10)."""


@dataclass(frozen=True)
class RunFacts:
    """What every line of one launcher invocation shares."""

    seed: int
    arm: str
    code_commit: str
    code_dirty: bool
    settings_sha256: str
    settings_identity_sha256: str
    variables_sha256: str
    base_sha256: str
    plain_base_sha256: str
    launcher_version: str


def _restarts(row: Mapping[str, Any]) -> int:
    events = row.get("g1_events") or ()
    return sum(1 for e in events if isinstance(e, Mapping) and e.get("event") == "restart")


def _capex_basis(row: Mapping[str, Any]) -> tuple[Any, Any]:
    """A-S2's ``capex_basis`` and its flags, wherever the row holds them (or None)."""
    for block in (row.get("metrics"), row.get("e2_breakdown"), row.get("derived")):
        if isinstance(block, Mapping) and "capex_basis" in block:
            flags = block.get("capex_flags", block.get("capex_basis_flags"))
            return block["capex_basis"], flags
    return None, None


def paper_row(
    row: Mapping[str, Any],
    facts: RunFacts,
    *,
    eval_index: int | None,
    wall_s: float | None,
    t_since_start_s: float | None,
    required_slacks: Sequence[str],
) -> dict[str, Any]:
    """The paper-ledger line of one E1 row."""
    converged = engine_rows.converged(row)
    try:
        feasible = bool(reference.measured_feasible(row, required_slacks))
    except (KeyError, TypeError):
        feasible = False
    basis, flags = _capex_basis(row)
    # the reasons of an unsized point: E1's own (gate.sizing_failure, A-S2's step 6b),
    # or the launcher's view (costing_failure) for an engine that leaves the gate ok
    gate_record = row.get("gate") if isinstance(row.get("gate"), Mapping) else {}
    reasons = None
    for source in (gate_record.get("sizing_failure"), row.get("costing_failure")):
        if isinstance(source, Mapping) and isinstance(source.get("reasons"), (list, tuple)):
            reasons = [str(r) for r in source["reasons"]]
            break
    values = {k: reference.objective_value(row, k) for k in (*OBJECTIVES, *REPORTED)}
    line = {
        "seed": facts.seed,
        "arm": facts.arm,
        "eval_index": eval_index,
        "eval_id": row["eval_id"],
        "origin": row.get("origin"),
        "wall_s": wall_s,
        "t_since_start_s": t_since_start_s,
        "converged": converged,
        "feasible": feasible,
        "failure_class": None if converged else engine_rows.failure_label(row),
        "failure_reasons": reasons,
        "restarts": _restarts(row),
        "x": dict(row.get("x") or {}),
        **values,
        "capex_basis": basis,
        "capex_flags": flags,
        **{k: v for k, v in asdict(facts).items() if k not in ("seed", "arm")},
    }
    return {k: line[k] for k in FIELDS}


def _finite_or_none(value: float | None) -> float | None:
    return value if value is not None and math.isfinite(value) else None


class PaperLedger:
    """``paper_ledger.jsonl`` in a search folder: at most one line per ``eval_id``
    (a resumed run serves its earlier rows from E1's ledger and writes no second line)."""

    def __init__(
        self,
        folder: str | os.PathLike[str],
        facts: RunFacts,
        required_slacks: Sequence[str],
        *,
        wall: Callable[[], float],
    ) -> None:
        self.folder = Path(folder)
        self.path = self.folder / PAPER_LEDGER
        self.facts = facts
        self.required = tuple(required_slacks)
        self.wall = wall
        self.start = wall()
        self.lines: list[dict[str, Any]] = []
        if self.path.exists():
            data = self.path.read_bytes()
            end = data.rfind(b"\n") + 1
            if end < len(data):  # a line cut by a crash: drop it, write it again later
                with open(self.path, "r+b") as handle:
                    handle.truncate(end)
            self.lines = [json.loads(x) for x in data[:end].decode("utf-8").splitlines() if x]
        self.ids = {line["eval_id"] for line in self.lines}

    def _append(self, line: dict[str, Any]) -> None:
        text = json.dumps(line, ensure_ascii=True, allow_nan=False, separators=(",", ":"))
        with open(self.path, "ab") as handle:
            handle.write((text + "\n").encode("ascii"))
            handle.flush()
            os.fsync(handle.fileno())
        self.lines.append(line)
        self.ids.add(line["eval_id"])

    @staticmethod
    def eval_index(rows: Sequence[Mapping[str, Any]], eval_id: int) -> int | None:
        """1-based index of a search row among the ledger's search rows; None for a
        check row."""
        index = 0
        for row in rows:
            if row.get("origin") in SEARCH_ORIGINS:
                index += 1
            if row.get("eval_id") == eval_id:
                return index if row.get("origin") in SEARCH_ORIGINS else None
        return None

    def record(
        self,
        row: Mapping[str, Any],
        rows: Sequence[Mapping[str, Any]],
        *,
        wall_s: float | None,
    ) -> dict[str, Any] | None:
        """Append the line of a row E1 has just stored (None if it has one already)."""
        if row["eval_id"] in self.ids:
            return None
        line = paper_row(
            row,
            self.facts,
            eval_index=self.eval_index(rows, row["eval_id"]),
            wall_s=_finite_or_none(wall_s),
            t_since_start_s=_finite_or_none(self.wall() - self.start),
            required_slacks=self.required,
        )
        self._append(line)
        return line

    def reconcile(self, rows: Sequence[Mapping[str, Any]]) -> int:
        """A line, with no timing, for every E1 row that has none (an interrupted run);
        returns how many were added."""
        added = 0
        for row in rows:
            if row.get("eval_id") not in self.ids:
                line = paper_row(
                    row,
                    self.facts,
                    eval_index=self.eval_index(rows, row["eval_id"]),
                    wall_s=None,
                    t_since_start_s=None,
                    required_slacks=self.required,
                )
                self._append(line)
                added += 1
        return added

    def ordered(self, rows: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
        """This search's lines in E1's ledger order."""
        by_id = {line["eval_id"]: line for line in self.lines}
        return [by_id[r["eval_id"]] for r in rows if r.get("eval_id") in by_id]


# -- the hypervolume curve and the summary ----------------------------------------------


def load_frame_module() -> Any | None:
    """A-S2's ``hv_frame`` module, or None while it is not on this branch."""
    try:
        from sketch2sim.optim import hv_frame  # type: ignore[attr-defined]
    except ImportError:
        return None
    return hv_frame


def _curve_rows(lines: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """The search lines, in E1's order, in the shape ``hv_frame.hypervolume_curve``
    reads (``metrics`` with the three objectives), with the paper's own flags."""
    out = []
    for line in lines:
        if line.get("eval_index") is None:
            continue
        objectives = {k: line.get(k) for k in OBJECTIVES}
        out.append(
            {
                "eval_index": line["eval_index"],
                "eval_id": line["eval_id"],
                "converged": line["converged"],
                "feasible": line["feasible"],
                **objectives,
                "metrics": objectives,
            }
        )
    return out


def _counted(row: Mapping[str, Any]) -> bool:
    """A row on the paper's curve: converged and feasible as the paper ledger has them
    (``reference.measured_feasible``; an unsized point is failed, so never counted)."""
    return bool(row["feasible"] and row["converged"])


def hv_curve(
    folder: str | os.PathLike[str],
    lines: Sequence[Mapping[str, Any]],
    frame_path: str | os.PathLike[str] | None,
    frame_module: Any | None,
) -> tuple[list[tuple[int, float, int]], str] | None:
    """Write ``hv_curve.csv`` through A-S2's ``hv_frame`` (``read_frame``, which checks
    the file's hash, then ``hypervolume_curve`` with the paper's feasibility); returns
    the curve and the frame's SHA-256, or None (and no file) when there is no frame
    file or no frame module yet."""
    if frame_path is None or frame_module is None or not Path(frame_path).is_file():
        return None
    frame, digest = frame_module.read_frame(frame_path)
    rows = _curve_rows(lines)
    curve = frame_module.hypervolume_curve(rows, frame, feasible=_counted)
    count = 0
    feasible_so_far = []
    for row in rows:
        count += 1 if _counted(row) else 0
        feasible_so_far.append(count)
    # hypervolume_curve indexes the rows it was given from 1: the search rows, in order
    out = [
        (rows[int(i) - 1]["eval_index"], float(hv), feasible_so_far[int(i) - 1])
        for i, hv in curve
    ]
    lines_out = ["eval_index,hv_feasible_normalised,n_feasible"]
    lines_out += [f"{i},{hv!r},{n}" for i, hv, n in out]
    with open(Path(folder) / HV_CURVE, "w", encoding="ascii", newline="") as handle:
        handle.write("".join(line + chr(10) for line in lines_out))
    return out, digest


def front_size(lines: Sequence[Mapping[str, Any]]) -> int:
    """How many feasible converged search rows no other such row dominates (all three
    objectives minimized; a count, not a frame)."""
    points = [
        tuple(line[k] for k in OBJECTIVES)
        for line in lines
        if line.get("eval_index") is not None
        and line["feasible"]
        and line["converged"]
        and all(isinstance(line.get(k), (int, float)) for k in OBJECTIVES)
    ]

    def dominated(p: tuple[float, ...]) -> bool:
        return any(
            all(q[i] <= p[i] for i in range(3)) and any(q[i] < p[i] for i in range(3))
            for q in points
        )

    return sum(1 for p in set(points) if not dominated(p))


def _finite(value: Any) -> bool:
    """A finite number that is no bool (A3's rule for the values that it counts)."""
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _design(x: Mapping[str, Any]) -> tuple[tuple[str, Any], ...]:
    """A point's design: its variables, each number rounded to :data:`DESIGN_DIGITS`
    significant digits, any other value as its JSON text."""
    return tuple(
        sorted(
            (
                str(name),
                float(f"{value:.{DESIGN_DIGITS}g}")
                if _finite(value)
                else json.dumps(value, sort_keys=True),
            )
            for name, value in x.items()
        )
    )


def front_counts(
    points: Sequence[Mapping[str, Any]],
    rows: Sequence[Mapping[str, Any]],
    dispositions: Mapping[int, str],
    epsilon: Mapping[str, float],
    base_case_id: str,
) -> dict[str, Any]:
    """The counts of one delivered front, ``front.counts`` (``STRUCTURE.md`` 4.10; amendment
    157, 157.3), keyed and ordered as :data:`FRONT_COUNTS`. ``points`` are the delivered points
    (those of ``pareto_front.json``), ``rows`` the ledger rows that F1 read, ``dispositions``
    F1's disposition of each search subject, ``epsilon`` F1's measured epsilon of each
    reported metric (``search.json``'s) and ``base_case_id`` the search's base. A pure count:
    it reads no file and imports no pareto module. A strict point follows A3's rule
    (``counts.strict_front_points`` of ``a3_tradeoff.json``): it holds the three objectives,
    and no other such point is at least as good in all three and better in one; two equal
    points both count. A subject solved again is a search row of this base with a row of
    origin ``verify``, counted once."""

    def verified(point: Mapping[str, Any], name: str) -> Any:
        return (point.get("metrics_verified") or {}).get(name)

    def within(point: Mapping[str, Any]) -> Any:
        return (point.get("verification") or {}).get("within_epsilon")

    def outside_objective(point: Mapping[str, Any]) -> bool:
        search = point.get("metrics_search") or {}
        return any(
            all(_finite(v) for v in (search.get(k), verified(point, k), epsilon.get(k)))
            and abs(verified(point, k) - search[k]) > epsilon[k]
            for k in OBJECTIVES
        )

    def dominates(q: Mapping[str, Any], p: Mapping[str, Any]) -> bool:
        return all(verified(q, k) <= verified(p, k) for k in OBJECTIVES) and any(
            verified(q, k) < verified(p, k) for k in OBJECTIVES
        )

    full = [p for p in points if all(_finite(verified(p, k)) for k in OBJECTIVES)]
    resolved = {
        row["verifies"]
        for row in rows
        if row.get("origin") == "verify"
        and row.get("base_case_id") == base_case_id
        and type(row.get("verifies")) is int
    }
    left = sorted(resolved - {p.get("eval_id") for p in points})
    by_disposition: dict[str, int] = {}
    for subject in left:
        name = str(dispositions.get(subject, "no disposition"))
        by_disposition[name] = by_disposition.get(name, 0) + 1
    return {
        "outside_epsilon_points": sum(1 for p in points if within(p) is False),
        "outside_epsilon_objective_points": sum(1 for p in points if outside_objective(p)),
        "within_epsilon_unknown_points": sum(1 for p in points if within(p) is None),
        "strict_front_points": sum(1 for p in full if not any(dominates(q, p) for q in full)),
        "distinct_designs": len({_design(p.get("x") or {}) for p in points}),
        "resolved_subjects": len(resolved),
        "resolved_not_delivered": len(left),
        "not_delivered_by_disposition": dict(sorted(by_disposition.items())),
    }


def sha256_of(path: str | os.PathLike[str] | None) -> str | None:
    if path is None or not Path(path).is_file():
        return None
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def handbook_counts(path: str | os.PathLike[str]) -> dict[str, Any]:
    """The retrievals of one handbook log (:data:`HANDBOOK_LOG`), per agent and by mode:
    ``log`` (the path), ``present``, ``retrievals`` (the lines counted), ``by_agent``
    (``{agent: {mode: count}}``, sorted) and ``unreadable`` (the lines that are not a JSON
    object with a text ``agent`` and ``mode``); ``error`` where the file cannot be read. A log
    that does not exist counts 0. It judges nothing: an ``exact_only`` retrieval is counted
    beside the others and never fails anything (section 3, item 8)."""
    log = Path(path)
    out: dict[str, Any] = {
        "log": str(log),
        "present": log.is_file(),
        "retrievals": 0,
        "by_agent": {},
        "unreadable": 0,
    }
    if not out["present"]:
        return out
    try:
        text = log.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        return {**out, "error": f"{type(error).__name__}: {error}"}
    by_agent: dict[str, dict[str, int]] = {}
    for raw in text.splitlines():
        if not raw.strip():
            continue
        try:
            line = json.loads(raw)
        except ValueError:
            line = None
        agent = line.get("agent") if isinstance(line, dict) else None
        mode = line.get("mode") if isinstance(line, dict) else None
        if not (isinstance(agent, str) and agent and isinstance(mode, str) and mode):
            out["unreadable"] += 1
            continue
        modes = by_agent.setdefault(agent, {})
        modes[mode] = modes.get(mode, 0) + 1
        out["retrievals"] += 1
    out["by_agent"] = {agent: dict(sorted(m.items())) for agent, m in sorted(by_agent.items())}
    return out


def write_summary(folder: str | os.PathLike[str], summary: Mapping[str, Any]) -> Path:
    path = Path(folder) / PAPER_SUMMARY
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(
        json.dumps(dict(summary), indent=1, ensure_ascii=True, allow_nan=False) + "\n",
        encoding="ascii",
    )
    os.replace(temporary, path)
    return path
