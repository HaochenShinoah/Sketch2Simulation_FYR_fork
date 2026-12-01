"""A-S2's one cs4 E1 on HYSYS with the screening CapEx (brief A-S2, step 8; route (a)).

Approved by Haochen on 1 December 2026 at about 22:45 (relayed by the advising
session): one base evaluation of cs4's run-6 plain base folder through E1 with
``MetricsEngine(costing_scope="screening")``, on Wednesday morning, under the light
gate of RULES.md section 5. Frozen once it has run.

It follows the sequence of A-S1's launcher (``run_search``, read-only) for ONE point:
read the plain base folder, freeze the settings into the run folder, build the plan,
the screening engine and E1 (whose readiness checks and search folder come before any
HYSYS call), start ``HysysSession`` (its start check) on a copy of ``base.hsc``,
evaluate the base request once, end the session, write the result. It writes only into
``runs/cs4_screening_e1_<UTC>`` and the marker ``logs/notes_A/HYSYS_IN_USE_A-S2.md``;
it never opens the protected oracle cases.

    .venv\\Scripts\\python.exe tools\\hysys_probes\\screening_e1_cs4.py --deadline-min 20

The wall deadline: when it passes, the session refuses any new start or restart, and
the session's own HYSYS (its PID and start time, as the session's own alarms end it)
is ended every 10 s until E1 returns; no other process is ever touched.

Exit codes: 0 done; 2 refused before HYSYS (markers, inputs, E1's readiness, the start
check); 3 E1 error; 4 a protected hash changed (stop all work, tell Haochen); 5 wall
deadline reached.
"""

from __future__ import annotations

import argparse
import copy
import datetime as dt
import hashlib
import json
import shutil
import sys
import threading
import time
from pathlib import Path
from types import SimpleNamespace
from typing import Any

CODE = Path(__file__).resolve().parents[2]
if str(CODE) not in sys.path:
    sys.path.insert(0, str(CODE))


def main_checkout(code: Path) -> Path:
    """The machine's main checkout (FORK): run folders, notes and the protected cases
    live there even when this file runs from a worktree."""
    import subprocess

    out = subprocess.run(
        ["git", "-C", str(code), "rev-parse", "--git-common-dir"],
        capture_output=True, text=True, check=True,
    ).stdout.strip()  # fmt: skip
    common = Path(out) if Path(out).is_absolute() else code / out
    return common.resolve().parent


FORK = main_checkout(CODE)

from sketch2sim.optim import gate, metrics_engine, recovery  # noqa: E402
from sketch2sim.optim import evaluator as e1  # noqa: E402
from sketch2sim.optim import screening_sizing as ss  # noqa: E402
from sketch2sim.optim.constraints import Read  # noqa: E402
from sketch2sim.optim.settings import load_settings, settings_sha256  # noqa: E402
from sketch2sim.optim.variables import parse_variables  # noqa: E402

STREAM = "A-S2"
ACCOUNT = "machine A's Claude account of the build sessions (session A-S2)"
COMMAND = "tools/hysys_probes/screening_e1_cs4.py"
BASE_FOLDER = FORK / "runs" / "cs4_base_run6"
WORKBOOK = FORK / "runs" / "cs4_inputs" / "cs4_search.xlsx"
VARIABLES = FORK / "runs" / "cs4_inputs" / "cs4_search_variables.json"
NOTES = FORK / "logs" / "notes_A"
MARKER = NOTES / f"HYSYS_IN_USE_{STREAM}.md"
# RULES.md section 5: the protected oracle cases, hashed before and after, never opened.
PROTECTED = {
    FORK / "tools" / "hysys_probes" / "results" / "probe11_cs4_oracle.hsc":
        "e53fc107678c3ff87753acf06b2b65ff5dd0d1a6f9244fba43337fb9245b2b60",
    FORK / "tools" / "hysys_probes" / "results" / "probe16_cs4_oracle.hsc":
        "9d5ee289261abe28edbc5327f8cddb3e477fe4bc6bd982b27445c8744636d048",
}  # fmt: skip
EXIT_DONE, EXIT_REFUSED, EXIT_E1, EXIT_HASH, EXIT_DEADLINE = 0, 2, 3, 4, 5
KILL_POLL_S = 10.0


class Refused(Exception):
    """Refused before HYSYS starts."""


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def utc_stamp() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")


# -- the light gate ------------------------------------------------------------------


def foreign_markers(notes: Path, marker: Path) -> list[str]:
    """Every HYSYS_IN_USE_*.md of another run in the notes folder."""
    if not notes.exists():
        return []
    return sorted(p.name for p in notes.glob("HYSYS_IN_USE_*.md") if p != marker)


def protected_hashes(protected: dict[Path, str]) -> dict[str, str]:
    return {str(path): sha256_file(path) for path in protected}


def check_protected(found: dict[str, str], protected: dict[Path, str]) -> list[str]:
    return [
        f"{path}: {found.get(str(path))} differs from {expected}"
        for path, expected in protected.items()
        if found.get(str(path)) != expected
    ]


def copy_session(
    copy_path: Path, sha256: str, log_path: Path | None, timed_out: threading.Event,
    **options: Any,
) -> Any:  # fmt: skip
    """The real ``HysysSession`` that opens only the working copy, after checking its
    SHA-256 before every open (A-S1's ``copy_session``), and that starts or restarts no
    HYSYS once the wall deadline has passed. ``options`` go to ``HysysSession`` (the
    stand-in tests give the fake's table, dispatch, clock and timer)."""
    from sketch2sim.optim.hysys import HysysSession, SessionError

    copy_path = Path(copy_path).resolve()
    lock = threading.Lock()

    def log(event: str, fields: dict) -> None:  # the session's timer thread calls it too
        if log_path is None:
            return
        line = json.dumps({"at": time.time(), "event": event, **fields}, default=str)
        with lock, open(log_path, "a", encoding="utf-8") as handle:
            handle.write(line + "\n")

    class CopySession(HysysSession):
        def start(self) -> None:
            if timed_out.is_set():
                raise SessionError("the wall deadline has passed: no HYSYS start")
            super().start()

        def restart(self) -> Any:
            if timed_out.is_set():
                raise SessionError("the wall deadline has passed: no HYSYS restart")
            return super().restart()

        def open(self, path: Any) -> Any:
            if Path(path).resolve() != copy_path:
                raise SessionError(f"asked to open {path}, not the working copy {copy_path}")
            if sha256_file(copy_path) != sha256:
                raise SessionError(f"the working copy {copy_path} changed before its open")
            return super().open(path)

    return CopySession(**{"visible": False, "log": log, **options})


def wall_watchdog(
    session: Any, deadline_s: float, finished: threading.Event, timed_out: threading.Event,
    *, poll_s: float = KILL_POLL_S,
) -> None:  # fmt: skip
    """The wall deadline, on its own thread. Returns when ``finished`` is set first.
    Otherwise it sets ``timed_out`` (the session then refuses any start and restart)
    and ends the session's own HYSYS through the session's process table, by its PID
    and start time only (the table's ``kill`` touches no other process and never
    raises), every ``poll_s`` until ``finished``. It never changes the session's state."""
    if finished.wait(deadline_s):
        return
    timed_out.set()
    while not finished.is_set():
        pid, born = session.own_pid, session.own_started
        if pid is not None and born is not None:
            session.processes.kill(pid, born)
        finished.wait(poll_s)


# -- the plain base folder, read directly (A-S1's format, BASE_FOLDER.md) -------------


def read_base(folder: Path) -> SimpleNamespace:
    """The plain base folder's files as E1 and the engine take them."""
    index = json.loads((folder / "plain_base.json").read_text(encoding="utf-8"))
    files = {k: folder / v for k, v in index["files"].items()}
    for path in files.values():
        expected = index["sha256"].get(path.name)
        if expected is None or sha256_file(path) != expected:
            raise Refused(f"plain base: {path.name} does not match plain_base.json")
    base_path = folder / index["base"]["file"]
    if sha256_file(base_path) != index["base"]["sha256"]:
        raise Refused("plain base: base.hsc does not match plain_base.json")
    if index.get("gate_status") != "ok":
        raise Refused("plain base: the gate status is not ok")
    load = lambda key: json.loads(files[key].read_text(encoding="utf-8"))  # noqa: E731
    lookup = load("lookup")
    physical = load("physical")
    return SimpleNamespace(
        folder=folder,
        case_name=index["case_name"],
        base_path=base_path,
        base_sha256=index["base"]["sha256"],
        manifest_sha256=index["manifest_sha256"],
        base_case_id=f"{index['case_name']}-{index['base']['sha256'][:16]}",
        gate_inputs=gate.GateInputs.model_validate(load("gate_inputs")),
        lookup_plan=SimpleNamespace(
            lookup_names={w: frozenset(n) for w, n in lookup["names"].items()},
            column=lookup["column"],
        ),
        physical=physical,
        manifest=load("manifest"),
        d0_record=load("d0_record"),
        beds=[SimpleNamespace(**bed) for bed in physical.get("beds", [])],
    )


def search_settings(physical: dict, key: str) -> dict[tuple[str, str, str], Any]:
    return {(k, n, m): v for k, n, m, v in physical[key]}


def bed_maps(base: SimpleNamespace, variables: Any) -> tuple[dict, dict]:
    """Bed areas and void fractions by the variable ids whose handle names the bed."""
    by_name = {bed.hysys_name: bed for bed in base.beds}
    areas, voids = {}, {}
    for variable in variables.variables:
        if e1.write_kind(variable) != "bed_length":
            continue
        bed = by_name.get(variable.hysys_handle.name)
        if bed is None:
            raise Refused(f"no bed of the plain base for {variable.id}")
        areas[variable.id], voids[variable.id] = bed.area_m2, bed.void_fraction
    return areas, voids


def reference_flows(base: SimpleNamespace, variables: Any) -> dict[str, float]:
    given = base.physical.get("reference_flows_kgmole_h", {})
    needed = [v.id for v in variables.variables if e1.write_kind(v) == "ratio_flow"]
    missing = [vid for vid in needed if vid not in given]
    if missing:
        raise Refused(f"no reference flow for {missing}")
    return {vid: float(given[vid]) for vid in needed}


# -- settings, engine, reads, E1 ------------------------------------------------------


def freeze_settings(workbook: Path, run_folder: Path) -> dict:
    """C0 reads the workbook; the run name is the run folder's; frozen with its hash."""
    loaded = load_settings(workbook)
    if loaded.blank_required:
        raise Refused(f"blank required workbook rows: {loaded.blank_required}")
    data = copy.deepcopy(loaded.data)
    data["run"]["run_name"]["value"] = run_folder.name
    data["sha256"] = settings_sha256(data)
    (run_folder / "settings_resolved.json").write_text(
        json.dumps(data, indent=2, sort_keys=True, default=str), encoding="utf-8"
    )
    return data


def build_engine(settings: dict, base: SimpleNamespace) -> tuple[Any, Any]:
    inputs = base.gate_inputs
    plan = metrics_engine.plan_from_manifest(
        base.manifest,
        product=inputs.product.component,
        components=inputs.component_order,
        molecular_weights=inputs.molecular_weights,
        feeds=base.physical["feed_materials"],
        credited_streams=base.physical.get("credited_stream_ids"),
    )
    table = ss.build_cost_table(ss.units_from_d0(base.d0_record))
    engine = metrics_engine.MetricsEngine(
        settings=settings, plan=plan, cost_table=table, costing_scope="screening"
    )
    if engine.missing_by_objective:
        raise Refused(f"objective gaps before any point: {dict(engine.missing_by_objective)}")
    return plan, engine


def science_reads(engine: Any, base: SimpleNamespace) -> dict[str, dict[str, Read]]:
    """E1's raw read plan: the engine's reads plus one bed-outlet temperature per bed."""
    plan: dict[str, dict[str, Read]] = {}
    for entry in engine.read_plan():
        group, key = entry["group"], entry["key"]
        if key in plan.setdefault(group, {}):
            raise Refused(f"the engine reads {group}.{key} twice")
        plan[group][key] = Read.model_validate(
            {f: entry[f] for f in ("object", "name", "member", "unit", "components")}
        )
    if base.beds:
        plan["bed_T_out_C"] = {
            bed.hysys_name: Read(object="stream", name=bed.outlet, member="Temperature", unit="C")
            for bed in base.beds
        }
    return plan


def build_evaluator(
    *, session: Any, lookup: Any, base: SimpleNamespace, settings: dict, variables: Any,
    plan: Any, engine: Any, copy_path: Path, run_folder: Path, run_id: str,
    extra: dict | None = None,
) -> Any:  # fmt: skip
    """E1 for the base point with A-S1's launcher's arguments (the ladder included). Its
    readiness checks, the search folder it needs and its lock come before any HYSYS
    call; ``extra`` (the stand-in tests' clock and sleep) goes to E1 as well."""
    areas, voids = bed_maps(base, variables)
    search = run_folder / "search"
    search.mkdir(parents=True, exist_ok=True)
    extra = dict(extra or {})
    return e1.Evaluator(
        session=session,
        lookup=lookup,
        base_case_path=copy_path,
        search_folder=search,
        variables=variables,
        inputs=base.gate_inputs,
        settings=settings,
        run_id=run_id,
        base_case_id=base.base_case_id,
        manifest_sha256=base.manifest_sha256,
        search_settings=search_settings(base.physical, "search_settings"),
        reporting_settings=search_settings(base.physical, "reporting_settings"),
        bed_areas_m2=areas,
        bed_void_fractions=voids or None,
        reference_flows_kgmole_h=reference_flows(base, variables),
        raw_reads=science_reads(engine, base),
        utilities={s.key: s.utility for s in plan.energy_streams},
        metrics_engine=engine,
        ladder=recovery.Ladder(
            hysys_gone=lambda: session.app is None, clock=extra.get("clock", time.monotonic)
        ),
        **extra,
    )


def evaluate_base(evaluator: Any) -> dict:
    """The base request, once; the row as E1 stored it. Releases E1's lock."""
    with evaluator:
        return evaluator.evaluate(evaluator.base_request()).row


def summarize(row: dict, engine: Any) -> dict:
    breakdown = row.get("e2_breakdown") or {}
    gate_record = row.get("gate") or {}
    return {
        "eval_id": row.get("eval_id"),
        "gate_status": gate_record.get("status"),
        "failure_label": gate_record.get("failure_label"),
        "sizing_failure": gate_record.get("sizing_failure"),
        "metrics": row.get("metrics"),
        "e2_flags": row.get("e2_flags"),
        "capex_basis": breakdown.get("capex_basis"),
        "capex_by_unit_MUSD": breakdown.get("capex_screening_by_unit_MUSD"),
        "edge_items": breakdown.get("capex_screening_edge_items"),
        "edge_share": breakdown.get("capex_screening_edge_share"),
        "parallel_items": breakdown.get("capex_screening_parallel_items"),
        "screening_flags": breakdown.get("screening_flags"),
        "material_classes": breakdown.get("screening_material_classes"),
        "capex_strict_MUSD": breakdown.get("capex_strict_MUSD"),
        "engine_version": engine.version,
        "screening_defaults_sha256": breakdown.get("screening_defaults_sha256"),
    }


# -- the one run ----------------------------------------------------------------------


def main(argv: list[str] | None = None) -> int:  # noqa: C901 - one straight sequence
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--deadline-min", type=float, default=20.0)
    args = parser.parse_args(argv)
    if not 0 < args.deadline_min <= 60:
        print(json.dumps({"exit": EXIT_REFUSED, "why": "--deadline-min is above 0 and at most 60"}))
        return EXIT_REFUSED
    run_folder = FORK / "runs" / f"cs4_screening_e1_{utc_stamp()}"
    held = foreign_markers(NOTES, MARKER)
    if held or MARKER.exists():
        print(json.dumps({"exit": EXIT_REFUSED, "why": f"markers present: {held or MARKER.name}"}))
        return EXIT_REFUSED
    before = protected_hashes(PROTECTED)
    problems = check_protected(before, PROTECTED)
    if problems:
        print(json.dumps({"exit": EXIT_HASH, "why": problems}))
        return EXIT_HASH
    started = dt.datetime.now(dt.timezone.utc)
    deadline_s = args.deadline_min * 60.0
    deadline_at = started + dt.timedelta(seconds=deadline_s)
    NOTES.mkdir(parents=True, exist_ok=True)
    MARKER.write_text(
        f"stream: {STREAM}\naccount: {ACCOUNT}\n"
        f"command: .venv\\Scripts\\python.exe {COMMAND} --deadline-min {args.deadline_min:g}\n"
        f"start: {started.isoformat(timespec='seconds')}\n"
        f"deadline: {deadline_at.isoformat(timespec='seconds')} ({args.deadline_min:g} min; "
        "then the own HYSYS is ended and no restart is allowed)\n"
        f"run folder: {run_folder}\n",
        encoding="utf-8",
    )
    record: dict[str, Any] = {"run_folder": str(run_folder), "protected_before": before,
                              "started": started.isoformat(), "deadline_min": args.deadline_min}  # fmt: skip
    code = EXIT_DONE
    session = None
    finished, timed_out = threading.Event(), threading.Event()
    try:
        run_folder.mkdir(parents=True)
        base = read_base(BASE_FOLDER)
        copy_path = run_folder / "base.hsc"
        shutil.copyfile(base.base_path, copy_path)
        if sha256_file(copy_path) != base.base_sha256:
            raise Refused("the copy of base.hsc differs from the plain base")
        settings = freeze_settings(WORKBOOK, run_folder)
        variables = parse_variables(json.loads(VARIABLES.read_text(encoding="utf-8")))
        plan, engine = build_engine(settings, base)
        record.update(engine_version=engine.version,
                      configuration_sha256=engine.configuration_sha256)  # fmt: skip
        from sketch2sim.optim.hysys import StartRefused
        from sketch2sim.optim.specification_exec import case_lookup

        session = copy_session(copy_path, base.base_sha256,
                               run_folder / "session_log.jsonl", timed_out)  # fmt: skip
        try:
            evaluator = build_evaluator(
                session=session, lookup=case_lookup(session, base.lookup_plan), base=base,
                settings=settings, variables=variables, plan=plan, engine=engine,
                copy_path=copy_path, run_folder=run_folder, run_id=run_folder.name,
            )  # fmt: skip
        except Refused:
            raise
        except Exception as error:  # noqa: BLE001 - no HYSYS yet: a refusal
            raise Refused(f"E1 refused before HYSYS: {type(error).__name__}: {error}") from error
        guard = threading.Thread(
            target=wall_watchdog, args=(session, deadline_s, finished, timed_out),
            name="wall-deadline", daemon=True,
        )  # fmt: skip
        guard.start()
        try:
            try:
                session.start()
            except StartRefused as refusal:
                raise Refused(f"HysysSession's start check refused: {refusal}") from refusal
            record["hysys_pid"] = session.own_pid
            row = evaluate_base(evaluator)
        finally:
            finished.set()
            evaluator.close()
        record["result"] = summarize(row, engine)
        if engine.material_classes is not None:
            record["screening_basis_sha256"] = ss.write_screening_basis(
                run_folder / "screening_basis.json", engine
            )
        if timed_out.is_set():
            code, record["error"] = EXIT_DEADLINE, "the wall deadline passed during the run"
    except Refused as refusal:
        code, record["error"] = EXIT_REFUSED, str(refusal)
    except Exception as error:  # noqa: BLE001 - recorded, then the light gate closes
        code = EXIT_DEADLINE if timed_out.is_set() else EXIT_E1
        record["error"] = f"{type(error).__name__}: {error}"
    finally:
        finished.set()
        if session is not None:
            try:
                session.quit()
            except Exception as error:  # noqa: BLE001
                record["quit_error"] = f"{type(error).__name__}: {error}"
            record["own_process_ended"] = session.own_pid is None
        after = protected_hashes(PROTECTED)
        record["protected_after"] = after
        if after != before or check_protected(after, PROTECTED):
            code = EXIT_HASH
            record["error"] = "a protected hash changed: stop all work and tell Haochen"
        record["ended"] = dt.datetime.now(dt.timezone.utc).isoformat()
        record["exit"] = code
        if run_folder.exists():
            (run_folder / "screening_e1_result.json").write_text(
                json.dumps(record, indent=2, sort_keys=True, default=str), encoding="utf-8"
            )
        MARKER.unlink(missing_ok=True)
    print(json.dumps({"exit": code, "run_folder": str(run_folder),
                      "error": record.get("error")}, default=str))  # fmt: skip
    return code


if __name__ == "__main__":
    sys.exit(main())
