"""R-S1 probe 22b: probe 22's driver (frozen since its first HYSYS run) with one more flag, --manifest, for a bench copy of
the hand-written manifest whose only change is a name (the advising session's word). Otherwise unchanged.

R-S1 probe 22 (BRIEF_R-S1_steps.md, task 4; part P3, bench half): D0 on whole cs4, on P1's fork build, with the
hand-written completion block. Bench driver (it reads bench inputs; cs4 names stand here). Frozen once it has run.

What it does, in order, each step recorded in <run folder>/probe22_record.json:
  0. start: sketch2sim.__file__ and this folder's commit and git status (RULES.md section 6); refuses unless sketch2sim
     resolves under this script's own repository folder.
  1. inputs, read only, no HYSYS: the completion block (default tests/optim/fixtures/cs4/cs4_completion.json, or a copy
     given with --block whose only changes are ids and names), tests/optim/fixtures/cs4_inputs/design_basis.json
     (components.required, property_package.name), tests/optim/fixtures/cs4_inputs/spec_manifest.json through
     spec_manifest.d0_arguments, the settings workbook's utilities (as run 2's driver builds them); --package replaces
     only the package (the design basis's and the block's property_package.to), for task 5. Every input hashed.
  2. the fork folder: P1's fork/ copied into <run folder>/fork/, every file checked against P1's files_sha256.json;
     the descriptor text recorded (RunFolder.record_input, as run 2 did); the IR loaded (completion_run.load_ir).
  3. D0's own offline checks of its step 0 (read_block, ir_graph, check_arguments), so that a block that does not fit
     the build stops here, before HYSYS. --check-only ends here (exit 0 or 2).
  4. the light gate: the marker created first and exclusively; no other marker; the census (decision 16) lists no
     running AspenHysys.exe; the protected oracle cases hashed (never opened).
  5. HysysSession started (its start check), completion_run.run_d0 with run 2's D0 timeouts, the session quit; a wall
     deadline (default 20 min) after which only the session's own HYSYS is ended (its PID and start time) and the
     driver leaves with exit 11.
  6. after: the census until no new AspenHysys.exe runs (at most 3 min), the protected hashes again, the marker removed
     only when clean, files_sha256.json of the run folder.
Exit codes: 0 D0 completed; 1 D0 stopped (stop (b)) or raised; 2 refused before HYSYS; 5 a protected hash changed;
9 a HYSYS left or an error after the start (marker kept); 11 the wall deadline.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import shutil
import subprocess
import sys
import threading
import time
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
FIXTURES = REPO / "tests" / "optim" / "fixtures"
DEFAULTS = {
    "block": FIXTURES / "cs4" / "cs4_completion.json",
    "design_basis": FIXTURES / "cs4_inputs" / "design_basis.json",
    "manifest": FIXTURES / "cs4_inputs" / "spec_manifest.json",
    "workbook": REPO / "sketch2sim" / "optim" / "settings" / "optim_settings.xlsx",
}
TIMEOUTS = {  # D0Timeouts, seconds: run 2's (tools/hysys_probes/hysys_cs4_run2_d0.py, TIMEOUTS)
    "open_s": 120.0, "read_s": 120.0, "change_s": 120.0, "basis_release_s": 330.0, "structure_s": 120.0,
    "structure_release_s": 330.0, "tags_s": 120.0, "column_s": 330.0, "specs_s": 330.0, "save_s": 120.0,
    "save_wait_s": 30.0, "close_s": 120.0,
}
SETTLE_S, SETTLE_POLL_S = 180.0, 10.0
HOOKS: dict = {}  # stand-in tests only: "session" (a factory), "run_d0", "census"


def utc() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_json(path: Path, data: object) -> None:
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=str) + "\n", encoding="utf-8")


def git(*args: str) -> str:
    out = subprocess.run(["git", "--no-optional-locks", "-C", str(REPO), *args], capture_output=True, text=True, errors="replace")
    return out.stdout.strip()


def census_now() -> dict:
    if "census" in HOOKS:
        return HOOKS["census"]()
    from sketch2sim.optim.hysys.processes import WindowsProcessTable, census

    c = census(WindowsProcessTable())
    return {"time_utc": utc(), "listed": sorted(c.listed), "running": sorted(c.running),
            "unreadable": sorted(c.unreadable), "error": c.error}


def workbook_utilities(path: Path) -> dict:
    from sketch2sim.optim.settings import loader
    from sketch2sim.optim.settings.catalogue import UTILITY_RULES

    content = loader.read_workbook(path)
    return {row.get("utility"): {"hysys_utility_tag": row.get("hysys_utility_tag"),
                                 "needs_tag": UTILITY_RULES[row.get("utility")].needs_tag}
            for row in content.wide["tbl_utilities"]}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fork-from", type=Path, required=True, help="P1's run folder (holds fork/ and files_sha256.json)")
    ap.add_argument("--runs-root", type=Path, required=True)
    ap.add_argument("--run-name", required=True)
    ap.add_argument("--marker", type=Path, required=True)
    ap.add_argument("--deadline-min", type=float, default=20.0)
    ap.add_argument("--block", type=Path, default=DEFAULTS["block"])
    ap.add_argument("--package", default=None, help="replaces only the package (task 5)")
    ap.add_argument("--protected", nargs="*", default=[], help="PATH=SHA256 pairs: both oracle cases of RULES.md section 5")
    ap.add_argument("--check-only", action="store_true", help="steps 0 to 3 only: no marker, no HYSYS")
    ap.add_argument("--account", default="machine A, first account")
    ap.add_argument("--manifest", type=Path, default=DEFAULTS["manifest"], help="a bench copy of the manifest")
    args = ap.parse_args(argv)

    import sketch2sim
    from sketch2sim.optim import completion_run, spec_manifest
    from sketch2sim.optim.completion import ir_graph
    from sketch2sim.optim.design_basis import load_design_basis
    from sketch2sim.optim.run_folder import RunFolder, new_run_id

    run = (args.runs_root / args.run_name).resolve()
    record: dict = {"format": "r-s1-probe22b-record-1", "start_utc": utc(), "sketch2sim_file": sketch2sim.__file__,
                    "folder": str(REPO), "commit": git("rev-parse", "HEAD"), "git_status": git("status", "--porcelain").splitlines(),
                    "driver_sha256": sha256(Path(__file__)), "args": {k: str(v) for k, v in vars(args).items()}}
    problems: list[str] = []
    if not str(Path(sketch2sim.__file__).resolve()).startswith(str(REPO)):
        problems.append(f"sketch2sim resolves to {sketch2sim.__file__}, not under {REPO} (set PYTHONPATH)")
    if run.exists():
        problems.append(f"the run folder exists: {run}")
    # 1. inputs
    inputs = {"block": args.block, "design_basis": DEFAULTS["design_basis"], "manifest": args.manifest,
              "workbook": DEFAULTS["workbook"]}
    record["inputs"] = {k: {"path": str(p), "sha256": sha256(p) if p.is_file() else None} for k, p in inputs.items()}
    try:
        raw_block = json.loads(args.block.read_text(encoding="utf-8"))
        basis = load_design_basis(DEFAULTS["design_basis"])
        required = list(basis.components.required)
        package = basis.property_package.name
        if args.package is not None:
            record["package_replaced"] = {"from": package, "to": args.package}
            package = args.package
            raw_block = json.loads(json.dumps(raw_block))
            raw_block["property_package"]["to"] = args.package
        block = completion_run.read_block(raw_block)
        spec = spec_manifest.read_specification(args.manifest)
        handed = spec_manifest.d0_arguments(spec, energy_units=block.energy_units, utilities=workbook_utilities(DEFAULTS["workbook"]))
        columns, energy_streams = handed["columns"], handed["energy_streams"]
    except Exception as error:  # noqa: BLE001 - every input refusal is exit 2
        problems.append(f"inputs: {type(error).__name__}: {error}")
    if problems:
        print(json.dumps({"refused": problems}, indent=2))
        return 2
    record["package"], record["required"] = package, required
    # 2. the fork folder
    listing = json.loads((args.fork_from / "files_sha256.json").read_text(encoding="utf-8"))
    folder = RunFolder(args.runs_root.resolve(), args.run_name)
    for sub in ("outputs", "logs"):
        shutil.copytree(args.fork_from / "fork" / sub, run / "fork" / sub)
    shutil.copy2(args.fork_from / "fork" / "fork_input.json", run / "fork" / "fork_input.json")
    shutil.copy2(Path(__file__), run / "probe22_driver.py")
    bad = [name for name, digest in listing.items() if name.startswith("fork/") and sha256(run / name) != digest]
    if bad:
        print(json.dumps({"refused": [f"the copy differs from P1's files_sha256.json: {bad}"]}))
        return 2
    run_id = new_run_id()
    record["run_id"] = run_id
    record["descriptor_text_sha256"] = folder.record_input("descriptor_text", folder.descriptor_text, run_id=run_id)
    ir = completion_run.load_ir(folder)
    cases = [p for p in folder.fork_output_dir.glob("*.hsc") if "_attempt" not in p.stem]
    if len(cases) != 1:
        print(json.dumps({"refused": [f"the build's case is not one file: {[p.name for p in cases]}"]}))
        return 2
    case_path = cases[0]
    record["case"] = {"path": str(case_path), "sha256": sha256(case_path)}
    # 3. D0's own offline checks of its step 0
    try:
        completion_run.check_arguments(completion_run.read_block(raw_block), ir_graph(ir.unit_view), required=required,
                                       package=package, columns=columns, energy_streams=energy_streams)
        record["offline_checks"] = "passed"
    except Exception as error:  # noqa: BLE001
        record["offline_checks"] = f"{type(error).__name__}: {error}"
        write_json(run / "probe22_record.json", record)
        print(json.dumps({"refused": [record["offline_checks"]]}, indent=2))
        return 2
    write_json(run / "probe22_record.json", record)
    if args.check_only:
        print(json.dumps({"check_only": "passed", "run_folder": str(run)}))
        return 0
    # 4. the light gate
    marker = args.marker.resolve()
    marker.parent.mkdir(parents=True, exist_ok=True)
    try:
        with open(marker, "x", encoding="utf-8") as handle:
            handle.write(f"stream: R-S1\naccount: {args.account}\ncommand: {' '.join(sys.argv)}\n"
                         f"run folder: {run}\nwritten: {utc()}\ndeadline: {args.deadline_min} min\n"
                         "start no HYSYS on this machine, by hand included, while this file stands\n")
    except FileExistsError:
        print(json.dumps({"refused": [f"the marker exists: {marker}"]}))
        return 2
    gate = []
    if len(args.protected) < 2:
        gate.append("the light gate needs both protected oracle cases with their hashes (--protected, RULES.md section 5)")
    others =sorted(p.name for p in marker.parent.glob("HYSYS_IN_USE_*.md") if p.resolve() != marker)
    if others:
        gate.append(f"marker files stand: {others}")
    before = census_now()
    if before["error"] or before["running"] or before["unreadable"]:
        gate.append(f"census before: {before}")
    protected = {}
    for pair in args.protected:
        path, _, expected = pair.partition("=")
        protected[path] = {"expected": expected, "before": sha256(Path(path)) if Path(path).is_file() else None}
        if protected[path]["before"] != expected:
            gate.append(f"protected hash before differs: {path}")
    record.update(census_before=before, protected=protected, marker=str(marker))
    if gate:
        marker.unlink()
        record["refused"] = gate
        write_json(run / "probe22_record.json", record)
        print(json.dumps({"refused": gate}, indent=2))
        return 2
    # 5. HYSYS, D0, the wall deadline
    events_path = run / "d0_events.jsonl"
    lock = threading.Lock()

    def log(event, data) -> None:  # every event of the session and of D0, written in full as it comes
        line = json.dumps({"t": utc(), "event": event, **{k: v for k, v in dict(data).items()}}, ensure_ascii=False, default=str)
        with lock, open(events_path, "a", encoding="utf-8") as handle:
            handle.write(line + "\n")

    from sketch2sim.optim.hysys import HysysSession

    session = HOOKS["session"](log) if "session" in HOOKS else HysysSession(log=log)
    run_d0 = HOOKS.get("run_d0", completion_run.run_d0)
    leave = HOOKS.get("exit", os._exit)
    fired = threading.Event()

    def deadline() -> None:
        fired.set()
        try:
            pid, started = session.own_pid, session.own_started
            killed = bool(session.processes.kill(pid, started)) if pid else None
            gone = None
            for _ in range(30):  # wait for the own process to leave, as run 2's watchdog did
                if not pid or pid not in census_now()["running"]:
                    gone = True
                    break
                time.sleep(0.5)
            for path, entry in protected.items():
                entry["after"] = sha256(Path(path)) if Path(path).is_file() else None
            record.update(wall_deadline={"minutes": args.deadline_min, "pid": pid, "killed": killed, "gone": gone},
                          protected_equal=all(e.get("after") == e["expected"] for e in protected.values()))
            write_json(run / "probe22_record.json", record)
            print(json.dumps({"wall_deadline": record["wall_deadline"], "marker_kept": str(marker)}), flush=True)
        finally:
            leave(11)

    timer = threading.Timer(args.deadline_min * 60.0, deadline)
    timer.daemon = True
    code = 9
    try:
        timer.start()
        session.start()
        record["hysys_pid"] = session.own_pid
        result = run_d0(session, folder=folder, run_id=run_id, case_path=case_path, ir=ir, block=raw_block,
                        required=required, package=package, columns=columns, energy_streams=energy_streams,
                        timeouts=completion_run.D0Timeouts(**TIMEOUTS), log=log)
        record["d0"] = {"outcome": result.outcome, "close": result.close, "record": str(result.record),
                        "case": str(result.case), "questions": str(result.questions)}
        code = 0 if result.outcome == "completed" else 1
    except Exception as error:  # noqa: BLE001 - D0's error exit or a session error: recorded, HYSYS ended below
        record["d0_error"] = {"error": f"{type(error).__name__}: {error}", "traceback": traceback.format_exc()[-3000:]}
        code = 1
    finally:
        try:
            session.quit()
        except Exception as error:  # noqa: BLE001
            record["quit_error"] = f"{type(error).__name__}: {error}"
        timer.cancel()
    if fired.is_set():
        if "exit" in HOOKS:  # stand-in tests: the deadline thread did not end the process
            return 11
        time.sleep(3600)  # the deadline thread ends the process
    record["end_utc"] = utc()
    # 6. after
    censuses = [census_now()]
    settle_until = time.monotonic() + (0 if "census" in HOOKS else SETTLE_S)
    new = lambda c: sorted((set(c["running"]) | set(c["unreadable"])) - set(before["listed"]))  # noqa: E731
    while (new(censuses[-1]) or censuses[-1]["error"]) and time.monotonic() < settle_until:
        time.sleep(SETTLE_POLL_S)
        censuses.append(census_now())
    for path, entry in protected.items():
        entry["after"] = sha256(Path(path)) if Path(path).is_file() else None
    equal = all(e["after"] == e["expected"] for e in protected.values())
    left = new(censuses[-1])
    record.update(census_after=censuses, hysys_running_after=left, protected_equal=equal, exit=code,
                  own_pid_after_quit=session.own_pid)
    clean = equal and not left and not censuses[-1]["error"] and session.own_pid is None and "quit_error" not in record
    record["marker_removed"] = clean
    write_json(run / "probe22_record.json", record)
    write_json(run / "files_sha256.json", {str(p.relative_to(run)).replace("\\", "/"): sha256(p)
                                           for p in sorted(run.rglob("*")) if p.is_file() and p.name != "files_sha256.json"})
    if clean:
        marker.unlink()
    print(json.dumps({k: record.get(k) for k in ("d0", "d0_error", "exit", "hysys_running_after", "protected_equal",
                                                 "marker_removed", "commit", "sketch2sim_file")}, indent=2, default=str)[:3000])
    if not equal:
        return 5
    if not clean:
        return 9
    return code


if __name__ == "__main__":
    sys.exit(main())
