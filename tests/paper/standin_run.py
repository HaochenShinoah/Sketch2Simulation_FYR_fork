"""A stand-in run folder of the search launcher, for the paper tools' tests.

It follows the layout and the fields that the streams write (read at their branch heads
on 2 Dec 2026): A-S1's run folder (``run_manifest.json``, ``search/<id>/`` with E1's
``evaluations.jsonl``, ``paper_ledger.jsonl``, ``paper_summary.json``,
``launcher_search.json``, ``hv_curve.csv``), A-S2's frame file and screening breakdown,
F1's ``pareto_front.json``, F2's ``report.md`` and ``hv_history.csv``, B-S2's agents
folder and A3's record, A-S3's A4 events. Every number is MADE UP: a two-variable
problem with four invented cost items; no value of any case is used. No HYSYS, no
model call.
"""

from __future__ import annotations

import hashlib
import json
import math
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np

from sketch2sim.optim.engine.hypervolume import hypervolume

OBJECTIVES = ("capex_MUSD", "opex_MUSD_y", "co2e_kg_t")
RULE = "z = (f - f_base) / |f_base|; reference z = +margin"
MARGIN = 0.5
FACTOR = 1.25
"""A made-up total-module factor of the stand-in (CapEx = FACTOR x the bare-module sum)."""
COMMIT = "0123456789abcdef0123456789abcdef01234567"
CASE = "standin"
BASE_CASE_ID = f"{CASE}-0123456789abcdef"

CLASSES = {
    "HX-A": ("HX-A", "Heat exchangers: Fixed tube"),
    "PU-A": ("PU-A", "Pumps: Centrifugal"),
    "VS-A": ("VS-A", "Pressure vessels: Vertical"),
    "CO-A/reb": ("CO-A", "Heat exchangers: Kettle reboiler"),
}
"""Invented items: (unit, equipment class)."""
EDGE_ITEM = "PU-A"
PARALLEL_ITEM = "CO-A/reb"


def bare_module(u: float, v: float) -> dict[str, float]:
    return {
        "HX-A": 0.40 + 0.40 * u,
        "PU-A": 0.05,
        "VS-A": 0.30 + 0.30 * v,
        "CO-A/reb": 0.20 + 0.10 * u * v,
    }


def objectives(u: float, v: float) -> dict[str, float]:
    bare = bare_module(u, v)
    return {
        "capex_MUSD": FACTOR * math.fsum(bare.values()),
        "opex_MUSD_y": 2.0 - 0.8 * u - 0.5 * v + 0.3 * u * v,
        "co2e_kg_t": 40.0 + 20.0 * v - 5.0 * u,
        "energy_GJ_t": 5.0 - u + v,
        "co2e_annual_t_y": 1000.0 + 100.0 * v,
        "purity": 0.99 + 0.005 * u,
        "recovery": None,
    }


def items(u: float, v: float) -> dict[str, dict[str, Any]]:
    out = {}
    for key, bare in bare_module(u, v).items():
        unit, cls = CLASSES[key]
        out[key] = {
            "unit": unit,
            "equipment_class": cls,
            "material": "carbon_steel",
            "size": 10.0 + 5.0 * u,
            "size_unit": "m2",
            "priced_size": 10.0 + 5.0 * u,
            "parallel_units": 2 if key == PARALLEL_ITEM else 1,
            "s_min": 1.0,
            "s_max": 100.0,
            "edge": "priced_at_curve_edge_below" if key == EDGE_ITEM else None,
            "bare_module_MUSD": bare,
        }
    return out


def canonical_sha(frame: dict[str, Any]) -> str:
    text = json.dumps(frame, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def write_frame(path: Path, base_metrics: dict[str, float]) -> str:
    frame = {
        "objectives": list(OBJECTIVES),
        "base": {k: base_metrics[k] for k in OBJECTIVES},
        "scale": {k: abs(base_metrics[k]) for k in OBJECTIVES},
        "reference": {k: MARGIN for k in OBJECTIVES},
        "margin": MARGIN,
        "rule": RULE,
    }
    digest = canonical_sha(frame)
    path.write_text(
        json.dumps({"format": "s2s-hv-frame-1", "frame": frame, "sha256": digest}, indent=2, sort_keys=True)
        + "\n",
        encoding="utf-8",
    )
    return digest


def _jsonl(path: Path, lines: list[dict[str, Any]]) -> None:
    path.write_text("".join(json.dumps(x, sort_keys=True) + "\n" for x in lines), encoding="utf-8")


def _json(path: Path, data: Any) -> None:
    path.write_text(json.dumps(data, indent=1, sort_keys=True) + "\n", encoding="utf-8")


def _front_ids(lines: list[dict[str, Any]]) -> list[int]:
    pool = [
        line
        for line in lines
        if line["eval_index"] is not None and line["converged"] and line["feasible"]
    ]
    ids = []
    for p in pool:
        a = [p[k] for k in OBJECTIVES]
        if not any(
            all(q[k] <= a[i] for i, k in enumerate(OBJECTIVES))
            and any(q[k] < a[i] for i, k in enumerate(OBJECTIVES))
            for q in pool
        ):
            ids.append(p["eval_id"])
    return sorted(ids)


def without_delivery(folder: Path) -> Path:
    """The run's summary as F1 leaves it when it delivered nothing in its last invocation
    (``front.counts`` null, ``STRUCTURE.md`` 4.10); the folder's ``pareto_front.json`` stays,
    as an earlier invocation may have left it (amendment 165, 165.6, item 2)."""
    search = next(p for p in (folder / "search").iterdir() if p.is_dir())
    path = search / "paper_summary.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["front"]["counts"] = None
    path.write_text(json.dumps(data), encoding="utf-8")
    return folder


def write_run(
    root: Path,
    name: str,
    *,
    arm: str = "engine",
    seed: int = 1,
    budget: int = 23,
    agents: bool = False,
    frame: str = "run",
    a1: str = "llm",
    a2: str = "llm",
    a3: str = "llm",
    a4_crash: str | None = "llm",
    exit_code: int = 0,
    commit: str = COMMIT,
    record_check: dict[str, Any] | None = None,
    f2: bool = True,
    live: bool = True,
    natural_crash: str | None = None,
    frame_named: str | None = None,
    front_counts: str | None = None,
) -> Path:
    """Write one stand-in run folder ``root/name`` and return it.

    ``frame``: ``run`` (``hv_frame.json`` in the run folder), ``outside`` (a frame file
    beside the run folders, named in the summary, as ``--hv-frame`` gives it) or
    ``none``; ``frame_named`` replaces the path the summary records (a relative path
    as typed on a command line). With ``agents`` the agents' folder, A3's record and
    A4's events are written; ``a1``/``a2``/``a3`` are ``llm`` or ``fallback``;
    ``a4_crash`` is ``llm``, ``fallback`` or None (the crash trigger not asked);
    ``live`` False writes the tries of a fake caller (``live`` false);
    ``natural_crash`` adds a crash trigger before the drill's (a crash that HYSYS
    suffered by itself), decided with that source (``llm`` or ``fallback``) or ended by
    an ``a4_error`` or a ``not_asked`` (amendment 155, 155.3, item 4). ``front_counts``
    ``summary`` writes ``front.counts`` into the summary (the counts that the stand-in's
    front holds by construction), ``error`` a count that failed; by default the summary
    has no ``counts``, as before the build of amendment 157, 157.3. The summary's
    ``front_size`` differs from the number of delivered points (157.1, item 5)."""
    folder = root / name
    search_id = hashlib.sha256(f"{name}|{arm}|{seed}".encode()).hexdigest()[:16]
    search = folder / "search" / search_id
    search.mkdir(parents=True)
    rng = np.random.default_rng([seed, 0 if arm == "engine" else 1])  # each arm its own points
    origins = ["base"]
    if arm == "engine":
        plan = [("screening", 6), ("init", 4), ("backbone", 6), ("densify", 6)]
        for origin, n in plan:
            origins += [origin] * n
        origins = origins[:budget]
    else:
        origins += ["init"] * (budget - 1)
    xs = [{"u": 0.5, "v": 0.5}] + [
        {"u": round(float(a), 6), "v": round(float(b), 6)}
        for a, b in rng.uniform(0.0, 1.0, size=(len(origins) - 1, 2))
    ]
    rows: list[dict[str, Any]] = []
    lines: list[dict[str, Any]] = []
    run_id = f"20261202T000000Z-{search_id[:6]}"
    for i, (origin, x) in enumerate(zip(origins, xs, strict=True), start=1):
        u, v = x["u"], x["v"]
        metrics = objectives(u, v)
        status, label, feasible, reasons, events = "ok", None, True, None, []
        breakdown = {
            "capex_basis": "screening_estimate",
            "capex_by_unit_MUSD": {},
            "capex_screening_items": items(u, v),
            "capex_screening_edge_items": [EDGE_ITEM],
            "capex_screening_parallel_items": [PARALLEL_ITEM],
            "capex_screening_edge_share": None,
            "screening_flags": {
                "PU-A": ["priced_at_curve_edge_below: size 0.5 kW priced at s_min 1 (curve 1-100)"],
                "CO-A": ["CO-A/reb: priced_as_parallel_units: size 150 m2 priced as 2 equal units of 75"],
            },
        }
        for key, item in breakdown["capex_screening_items"].items():
            unit = item["unit"]
            part = breakdown["capex_by_unit_MUSD"].setdefault(unit, {"bare_module": 0.0, "base_bare_module": 0.0})
            part["bare_module"] += item["bare_module_MUSD"]
            part["base_bare_module"] += item["bare_module_MUSD"]
        flags = {"capex_MUSD": ["study estimate (screening, by equipment class)"]}
        if i == 4:  # a point HYSYS did not converge, with one restart
            status, label, feasible = "failed", "com_error", False
            metrics = {k: None for k in metrics}
            breakdown = None
            events = [{"event": "crash"}, {"event": "restart", "outcome": "reopened"}]
        elif i == 6:  # a point the estimate could not size (amendment 1, rule 4)
            status, label, feasible = "failed", "sizing_failed", False
            reasons = ["missing: HX-A: area: a MADE-UP sizing gap"]
            metrics = {**metrics, "capex_MUSD": None}
        elif i == 8:  # converged, not feasible
            feasible = False
        if i == 3:
            flags["Q-HX-A"] = ["utility_fallback: Q-HX-A on refrigeration (cooling water cannot serve this duty; amendment 3)"]
        row = {
            "eval_id": i,
            "run_id": run_id,
            "base_case_id": BASE_CASE_ID,
            "manifest_sha256": "0" * 64,
            "origin": origin,
            "x": dict(x),
            "gate": {
                "status": status,
                "failure_label": label,
                **({"sizing_failure": {"objective": "capex_MUSD", "reasons": reasons}} if reasons else {}),
            },
            "metrics": metrics,
            "e2_breakdown": breakdown,
            "e2_flags": flags,
        }
        if events:
            row["g1_events"] = events
        rows.append(row)
        lines.append(
            {
                "seed": seed,
                "arm": arm,
                "eval_index": i,
                "eval_id": i,
                "origin": origin,
                "wall_s": 30.0 + i,
                "t_since_start_s": 31.0 * i,
                "converged": status == "ok",
                "feasible": feasible and status == "ok",
                "failure_class": None if status == "ok" else label,
                "failure_reasons": reasons,
                "restarts": sum(1 for e in events if e["event"] == "restart"),
                "x": dict(x),
                **{k: metrics.get(k) for k in (*OBJECTIVES, "energy_GJ_t", "purity", "recovery", "co2e_annual_t_y")},
                "capex_basis": "screening_estimate",
                "capex_flags": None,
                "code_commit": commit,
                "code_dirty": False,
                "settings_sha256": "1" * 64,
                "settings_identity_sha256": "2" * 64,
                "variables_sha256": "3" * 64,
                "base_sha256": "4" * 64,
                "plain_base_sha256": "5" * 64,
                "launcher_version": "a-s1-1",
            }
        )
    front_ids = _front_ids(lines) if arm == "engine" else []
    # F1's verification rows (check rows): the same point, OpEx a little off
    for subject in front_ids:
        row = next(r for r in rows if r["eval_id"] == subject)
        check = json.loads(json.dumps(row))
        check["eval_id"] = len(rows) + 1
        check["origin"] = "verify"
        check["verifies"] = subject
        check["metrics"]["opex_MUSD_y"] = row["metrics"]["opex_MUSD_y"] * 1.001
        rows.append(check)
        lines.append(
            {
                **next(x for x in lines if x["eval_id"] == subject),
                "eval_id": check["eval_id"],
                "eval_index": None,
                "origin": "verify",
                "opex_MUSD_y": check["metrics"]["opex_MUSD_y"],
            }
        )
    _jsonl(search / "evaluations.jsonl", rows)
    _jsonl(search / "paper_ledger.jsonl", lines)
    _json(search / "launcher_search.json", {"arm": arm, "seed": seed, "base_sha256": "4" * 64, "plain_base_sha256": "5" * 64, "lhs_budget": None})

    # the frame and the curve
    base = rows[0]["metrics"]
    frame_path = None
    digest = None
    if frame == "run":
        frame_path = folder / "hv_frame.json"
    elif frame == "outside":
        frame_path = root / "inputs" / "hv_frame.json"
        frame_path.parent.mkdir(exist_ok=True)
    if frame_path is not None:
        if frame_path.exists():
            data = json.loads(frame_path.read_text(encoding="utf-8"))
            digest = data["sha256"]
        else:
            digest = write_frame(frame_path, base)
    frame_data = {
        "base": {k: base[k] for k in OBJECTIVES},
        "scale": {k: abs(base[k]) for k in OBJECTIVES},
    }
    points, curve = [], []
    for line in lines:
        if line["eval_index"] is None:
            continue
        if line["converged"] and line["feasible"]:
            points.append(
                [(line[k] - frame_data["base"][k]) / frame_data["scale"][k] for k in OBJECTIVES]
            )
        hv = hypervolume(points, [MARGIN] * 3) if points else 0.0
        curve.append((line["eval_index"], hv, len(points)))
    if frame_path is not None:
        (search / "hv_curve.csv").write_text(
            "eval_index,hv_feasible_normalised,n_feasible\n"
            + "".join(f"{i},{hv!r},{n}\n" for i, hv, n in curve),
            encoding="ascii",
        )

    # F1's front and F2's tables
    known_counts = None
    if front_ids:
        # amendment 157 (157.4): each point's within_epsilon and search.json's epsilon. By construction the
        # point of the largest OpEx lies outside epsilon in an objective (its second OpEx is 1.001 times the
        # first, and epsilon lies between that difference and the next), and the point of the smallest OpEx is
        # marked outside in purity only (made up); the summary's counts, when asked, say the same
        opex = {s: next(r for r in rows if r["eval_id"] == s)["metrics"]["opex_MUSD_y"] for s in front_ids}
        ranked = sorted(front_ids, key=lambda s: opex[s])
        two = len(ranked) > 1
        eps_opex = 0.0005 * (opex[ranked[-1]] + opex[ranked[-2]]) if two else 1.0
        outside = {ranked[-1], ranked[0]} if two else set()
        _json(
            search / "search.json",
            {
                "search_id": search_id,
                "epsilon": {"capex_MUSD": 0.01, "opex_MUSD_y": eps_opex, "co2e_kg_t": 0.5, "energy_GJ_t": 0.05, "purity": 1e-4},
            },
        )
        known_counts = {
            "outside_epsilon_points": len(outside),
            "outside_epsilon_objective_points": 1 if two else 0,
            "within_epsilon_unknown_points": 0,
            "strict_front_points": len(front_ids),
            "distinct_designs": len(front_ids),
            "resolved_subjects": len(front_ids),
            "resolved_not_delivered": 0,
            "not_delivered_by_disposition": {},
        }
        points_out = []
        for subject in front_ids:
            row = next(r for r in rows if r["eval_id"] == subject)
            check = next(r for r in rows if r.get("verifies") == subject)
            points_out.append(
                {
                    "eval_id": subject,
                    "base_case_id": BASE_CASE_ID,
                    "x": row["x"],
                    "metrics_search": row["metrics"],
                    "metrics_verified": check["metrics"],
                    "verified": True,
                    "verification": {
                        "re_solved_from": "base.hsc",
                        "tolerances": "reporting",
                        "within_epsilon": subject not in outside,
                        "max_diff_over_range": {},
                    },
                    "slacks_verified": {},
                    "at_limit": [],
                    "scale_factor": 1.0,
                    "derived": {},
                    "hsc": f"pareto/point_{subject}.hsc",
                    "knee": subject == front_ids[0],
                    "tac_minimal": subject == front_ids[-1],
                    "notes": "",
                }
            )
        _json(
            search / "pareto_front.json",
            {
                "search_id": search_id,
                "base_case_id": BASE_CASE_ID,
                "points": points_out,
                "selection": {
                    "status": "verified",
                    "recommended_ids": [front_ids[0]],
                    "tac_minimal_ids": [front_ids[-1]],
                    "knee_ids": [front_ids[0]],
                },
                "files_sha256": {},
                "verification_sha256": "6" * 64,
                "observed_cases_sha256": {},
            },
        )
        if f2:
            (search / "report.md").write_text("# report (stand-in)\n", encoding="utf-8")
            (search / "hv_history.csv").write_text("eval_index,hv\n", encoding="utf-8")

    # the agents (B-S2's harness, A3, A4)
    if agents:
        _write_agents(
            folder,
            search,
            a1=a1,
            a2=a2,
            a3=a3,
            a4_crash=a4_crash,
            front_ids=front_ids,
            commit=commit,
            live=live,
            natural_crash=natural_crash,
        )

    summary = {
        "arm": arm,
        "seed": seed,
        "run_id": run_id,
        "search_id": search_id,
        "budget": budget,
        "rows": len(origins),
        "checks": len(front_ids),
        "stop_rule": "solve_budget",
        "wall_s": 31.0 * len(origins),
        "restarts": 1,
        "feasible": sum(1 for x in lines if x["eval_index"] and x["feasible"]),
        "feasible_share": None,
        "sizing_failed": 1,
        "sizing_failed_share": 1 / len(origins),
        "final_hv": curve[-1][1] if curve else None,
        # the plain front of the search rows on their search values, another count than the delivered points
        # (amendment 157, 157.1, item 5); made up here so that the two differ
        "front_size": len(front_ids) + 2 if front_ids else 0,
        "front": {
            "verification": "verified",
            "verified_points": len(front_ids),
            "finished": True,
            "notes": [],
            **({"counts": known_counts} if front_counts == "summary" else {}),
            **({"counts": {"error": "ValueError: made-up"}} if front_counts == "error" else {}),
        }
        if front_ids
        else None,
        "objective_labels": {
            "capex_MUSD": "CapEx, study estimate (MUSD)",
            "opex_MUSD_y": "OpEx (MUSD/y)",
            "co2e_kg_t": "CO2e (kg/t)",
        },
        "overrides": {},
        "costing": "screening",
        "engine_version": "e2-6-screening",
        "hv_frame": frame_named if frame_named is not None else (str(frame_path) if frame_path is not None else None),
        "hv_frame_written_by_this_run_folder": frame == "run",
        "hv_frame_sha256": digest,
        "hv_frame_file_sha256": hashlib.sha256(frame_path.read_bytes()).hexdigest() if frame_path else None,
        "screening_basis_sha256": None,
        "hv_note": None,
        "exit": exit_code,
        "launcher_version": "a-s1-1",
        "code_commit": commit,
        "code_dirty": False,
    }
    _json(search / "paper_summary.json", summary)
    _json(
        folder / "run_manifest.json",
        {
            "run_name": name,
            "inputs": {},
            "created_at": "2026-12-02T00:00:00Z",
            "invocations": [
                {
                    "run_id": run_id,
                    "started_at": "2026-12-02T00:00:00Z",
                    "loader_version": "c0-1",
                    "workbook_sha256": "7" * 64,
                    "settings_sha256": "1" * 64,
                    "launcher": {
                        "arm": arm,
                        "seed": seed,
                        "overrides": {},
                        "code_commit": commit,
                        "code_dirty": False,
                        "launcher_version": "a-s1-1",
                        "costing": "screening",
                    },
                    "base_case_id": BASE_CASE_ID,
                    "search_id": search_id,
                    "ended": "done: engine search, stop solve_budget" if exit_code == 0 else "stop: wall deadline reached (240 min); resumable",
                }
            ],
        },
    )
    if record_check is not None:
        _json(folder / "record_check.json", record_check)
    return folder


PINNED = "pinned-model"
"""A made-up model name for the stand-in's pin and tries."""


class _Calls:
    """The harness's files of the stand-in: tries, records, pin, summary."""

    def __init__(self, agents: Path, commit: str, live: bool) -> None:
        self.agents, self.commit, self.live = agents, commit, live
        self.tries: list[dict[str, Any]] = []
        self.records: list[dict[str, Any]] = []
        agents.mkdir(parents=True, exist_ok=True)

    def call(self, agent: str, n: int, source: str, retry: bool = False) -> str:
        call_id = f"{agent.lower()}c{n:04d}"
        outcomes = (
            ["rejected", "rejected", "rejected"]
            if source == "fallback"
            else (["rejected", "accepted"] if retry else ["accepted"])
        )
        for t, outcome in enumerate(outcomes, start=1):
            self.tries.append(
                {
                    "call_id": call_id,
                    "agent": agent,
                    "try": t,
                    "timestamp_utc": f"2026-12-02T00:{n:02d}:{t:02d}Z",
                    "requested_model": PINNED,
                    "reasoning_effort": "high",
                    "max_output_tokens": 32000,
                    "usage": {"input_tokens": 1000, "output_tokens": 200, "total_tokens": 1200},
                    "duration_s": 10.0 * t + n,
                    "outcome": outcome,
                    "stripped_params": [],
                    "live": self.live,
                    "code_commit": self.commit,
                }
            )
        record = {
            "format": "b-s2-agent-record-1",
            "agent": agent,
            "call_id": call_id,
            "code_commit": self.commit,
            "started_utc": f"2026-12-02T00:{n:02d}:00Z",
            "live": self.live,
            "source": source,
            "fallback_reason": None if source == "llm" else "rejected_3",
            "tries": len(outcomes),
            "accepted_try": next((i for i, o in enumerate(outcomes, start=1) if o == "accepted"), None),
        }
        self.records.append(record)
        _json(self.agents / f"{agent}_{call_id}.json", record)
        return call_id

    def close(self) -> None:
        _jsonl(self.agents / "llm_calls.jsonl", self.tries)
        _json(
            self.agents / "model_pin.json",
            {
                "format": "b-s2-pin-1",
                "agents": {a: {"model": PINNED, "live": True} for a in ("A1", "A2", "A3", "A4")},
            },
        )


def write_early_stop(root: Path, name: str, *, commit: str = COMMIT) -> Path:
    """A try of record that A1's fallback ended before the search (the launcher's exit
    11): only the agents' folder and A1's variables file, no manifest, no search."""
    folder = root / name
    calls = _Calls(folder / "agents", commit, True)
    calls.call("A1", 1, "fallback")
    calls.close()
    _json(folder / "variables.json", {"variables": []})
    return folder


def _write_agents(
    folder: Path,
    search: Path,
    *,
    a1: str,
    a2: str,
    a3: str,
    a4_crash: str | None,
    front_ids: list[int],
    commit: str,
    live: bool = True,
    natural_crash: str | None = None,
) -> None:
    agents = folder / "agents"
    calls = _Calls(agents, commit, live)
    tries, records = calls.tries, calls.records
    calls.call("A1", 1, a1)
    calls.call("A2", 2, a2, retry=True)
    a3_call = calls.call("A3", 3, a3)
    events: list[dict[str, Any]] = []
    if natural_crash is not None:  # a crash that happened by itself, before the drill
        events.append({"event": "trigger", "kind": "crash", "trigger_id": "t0", "eval_ids": [9], "at_eval_id": 9})
        if natural_crash == "not_asked":  # A4 not asked under its caps
            events.append({"event": "not_asked", "kind": "crash", "trigger_id": "t0", "reason": "call cap"})
        elif natural_crash == "a4_error":  # A4 failed with an error
            events.append({"event": "a4_error", "kind": "crash", "trigger_id": "t0", "error_class": "MadeUpError"})
        else:
            natural_call = calls.call("A4", 6, natural_crash)
            events.append(
                {"event": "decision", "kind": "crash", "trigger_id": "t0", "source": natural_crash, "action": "restart", "call_id": natural_call, "fallback_reason": None if natural_crash == "llm" else "rejected_3"}
            )
    events += [
        {"event": "crash_drill", "pid": 4242, "started": 1700000000, "before_eval_id": 12, "utc": "2026-12-02T01:00:00Z"},
        {"event": "trigger", "kind": "crash", "trigger_id": "t1", "eval_ids": [12], "at_eval_id": 12, "utc": "2026-12-02T01:00:01Z"},
    ]
    if a4_crash is None:
        events.append({"event": "not_asked", "kind": "crash", "trigger_id": "t1", "reason": "call cap"})
    else:
        crash_call = calls.call("A4", 4, a4_crash)
        events += [
            {"event": "decision", "kind": "crash", "trigger_id": "t1", "source": a4_crash, "action": "restart", "call_id": crash_call, "fallback_reason": None if a4_crash == "llm" else "rejected_3"},
            {"event": "applied", "kind": "crash", "trigger_id": "t1", "action": "restart"},
            {"event": "outcome", "kind": "crash", "trigger_id": "t1", "outcome": "reopened"},
        ]
    cluster_call = calls.call("A4", 5, "fallback")
    events += [
        {"event": "trigger", "kind": "cluster", "trigger_id": "t2", "eval_ids": [14, 15, 16]},
        {"event": "decision", "kind": "cluster", "trigger_id": "t2", "source": "fallback", "action": "continue", "call_id": cluster_call, "fallback_reason": "rejected_3"},
    ]
    calls.close()
    per_agent = {}
    for agent in sorted({t["agent"] for t in tries}):
        mine = [t for t in tries if t["agent"] == agent]
        recs = [r for r in records if r["agent"] == agent]
        accepted = Counter(str(t["try"]) for t in mine if t["outcome"] == "accepted")
        durations = sorted(t["duration_s"] for t in mine)
        per_agent[agent] = {
            "calls": len({t["call_id"] for t in mine}),
            "records": len(recs),
            "tries": len(mine),
            "live_tries": sum(1 for t in mine if t["live"]),
            "accepted_on_try": {str(n): accepted.get(str(n), 0) for n in (1, 2, 3)},
            "outcomes": {o: sum(1 for t in mine if t["outcome"] == o) for o in ("accepted", "rejected", "llm_error", "deadline", "pin_not_kept")},
            "source_llm": sum(1 for r in recs if r["source"] == "llm"),
            "fallbacks": {"rejected_3": sum(1 for r in recs if r["source"] == "fallback")},
            "tokens": {"input": 1000 * len(mine), "output": 200 * len(mine), "reasoning": 0, "total": 1200 * len(mine)},
            "latency_s": {"median": float(np.median(durations)), "max": max(durations)},
        }
    _json(agents / "summary.json", {"format": "b-s2-summary-1", "agents": per_agent})
    _jsonl(search / "a4_events.jsonl", events)
    _json(search / "a4_summary.json", {"triggers": {"crash": 1, "cluster": 1}})
    recommended = front_ids[-1] if front_ids else None
    _json(  # B-S2's write_tradeoff: the choice sits in the answer
        search / "a3_tradeoff.json",
        {
            "format": "b-s2-a3-1",
            "agent": "A3",
            "source": a3,
            "fallback_reason": None if a3 == "llm" else "rejected_3",
            "call_id": a3_call,
            "tries": 1,
            "answer": {"tradeoffs": [], "relations": [], "recommended_eval_id": recommended, "reason": "made up"},
        },
    )
