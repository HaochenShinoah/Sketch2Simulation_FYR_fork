"""R-S1 probe 24 (BRIEF_R-S1_steps.md, task 7; part P9): the first bench try of the general recycle step on HYSYS,
mode seed, then mode close for one Recycle, on a copy of the case a passed P7 try saved (p7_case.hsc). Bench driver
(bench inputs and cs4 names stand here). Frozen once it has run on HYSYS. The light gate, the minimal block and the
plumbing are probe 23c's (frozen at 38d3452), copied.

In order, each step recorded in <try folder>/probe24_record.json, every COM call in d0_events-style lines of
<try folder>/events.jsonl as it comes:
  0. start: sketch2sim.__file__, this folder's commit and git status (RULES.md section 6).
  1. inputs, read only: the P7 try folder (--p7-from: its probe23c_record.json must read exit 0 with the step ok, its
     p7_case.hsc must be the case that record saved, and the D0 record it names must hash as it read it); the Recycle
     (--recycle, default RCY-3: the one loop whose units all hold bench values in p7_case.hsc).
  2. the light gate: the marker first and exclusively, no other marker, the census, both protected oracle cases hashed;
     the P7 case COPIED into the try folder, and only the copy opened.
  3. HYSYS: the session's start check; open the copy; the Recycle's bench estimate read from the case (the advising
     session's allowed value of 2 Dec, about 08:25 UTC: zero molar flow at the pump outlet's temperature and pressure
     and the drum liquid's composition); recycle_step.seed with that estimate (steps/1_recycle.json); the caller's
     open-loop release; recycle_step.close for the Recycle, every setting left at HYSYS's own (steps/2_recycle.json);
     p9_case.hsc saved when the Recycle reads converged. No model call. The session quit; a wall deadline (default
     30 min) ends only the session's own HYSYS.
  4. after: the census until no new AspenHysys.exe runs (at most 3 min), the protected hashes, the marker removed only when
     clean, files_sha256.json.
Exit codes: 0 the Recycle reads converged; 1 a step did not run or the Recycle did not converge; 2 refused before
HYSYS; 5 a protected hash changed; 9 a HYSYS left or an error after the start (marker kept); 11 the wall deadline.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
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
PUMP = "P-101A/B"
DEFAULT_RECYCLE = "RCY-3"
ALLOWED = "bench input chosen by R-S1, allowed by the advising session (2 Dec, about 08:25 UTC); no bench file holds it"
SETTLE_S, SETTLE_POLL_S, IDLE_POLL_S = 180.0, 10.0, 0.25
HOOKS: dict = {}  # stand-in tests only: "session", "census", "seed", "close", "exit", "registry"


def utc() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_json(path: Path, data: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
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


def registry_status() -> dict:
    if "registry" in HOOKS:
        return HOOKS["registry"]
    data = json.loads((REPO / "sketch2sim" / "optim" / "hysys" / "hysys_com_facts.json").read_text(encoding="utf-8"))
    return {m["id"]: m["status"] for m in data["members"]}


# -- the minimal block -----------------------------------------------------------------------------------------------


class MinimalBlock:
    """The door's block as the general steps call it: call (logged before and after; a registry id with status verified or
    recorded), hold, release (then IsSolving read until false, under a deadline), wait_idle."""

    def __init__(self, session, log, registry, deadline_s: float):
        self.session, self.log, self.registry, self.deadline_s = session, log, registry, deadline_s
        self.case = session.case
        self.hold_no = 0
        self.seq = 0

    def call(self, label, fn, record):
        if self.registry.get(label) not in ("verified", "recorded"):
            raise RuntimeError(f"{label!r} is not a verified registry id")
        self.seq += 1
        seq = self.seq
        self.log("call_begin", {"seq": seq, "label": label, "hold": self.hold_no if self.session.held else 0,
                                "object_name": dict(record).get("name"), **dict(record)})
        try:
            result = fn()
        except Exception as error:
            self.log("call_end", {"seq": seq, "label": label, "ok": False, "error": f"{type(error).__name__}: {error}"})
            raise
        self.log("call_end", {"seq": seq, "label": label, "ok": True, "result": repr(result)[:300]})
        return result

    def hold(self):
        self.session.hold()
        self.hold_no += 1
        self.log("hold", {"hold": self.hold_no})
        return self.hold_no

    def _settle(self):
        begun, reads = time.monotonic(), 0
        while True:
            solver = self.call("simulation_case.Solver.get", lambda: self.session.case.Solver, {})
            busy = bool(self.call("solver.IsSolving.get", lambda: solver.IsSolving, {}))
            reads += 1
            if not busy:
                return {"seconds": round(time.monotonic() - begun, 3), "settle_reads": reads}
            time.sleep(IDLE_POLL_S)

    def release(self):
        with self.session.deadline(self.deadline_s):
            self.session.release()
            out = self._settle()
        self.log("release", out)
        return out

    def wait_idle(self):
        with self.session.deadline(self.deadline_s):
            out = self._settle()
        self.log("wait_idle", out)
        return out


def bench_estimate(block, d0_record: dict) -> dict:
    """The Recycle's bench estimate, read from the case: zero molar flow at the pump outlet's temperature and pressure
    and the drum liquid's (the pump suction's) composition, normalised to a sum of 1."""
    ht, ops = d0_record["handle_table"], d0_record["structure_operations"]
    pump = ht["units"][PUMP]["hysys_name"]
    outlet, suction = ops[pump]["products"][0], ops[pump]["feeds"][0]
    fs = block.call("simulation_case.Flowsheet.get", lambda: block.case.Flowsheet, {})
    s_out = block.call("collection.Item.get", lambda: fs.MaterialStreams.Item(outlet), {"name": outlet})
    s_in = block.call("collection.Item.get", lambda: fs.MaterialStreams.Item(suction), {"name": suction})
    T = block.call("material_stream.Temperature.GetValue.call", lambda: s_out.Temperature.GetValue("C"), {"name": outlet})
    P = block.call("material_stream.Pressure.GetValue.call", lambda: s_out.Pressure.GetValue("kPa"), {"name": outlet})
    x = list(block.call("material_stream.ComponentMolarFractionValue.get", lambda: s_in.ComponentMolarFractionValue,
                        {"name": suction}))
    order = list(d0_record["component_order"])
    if len(x) != len(order) or not all(isinstance(v, (int, float)) and v != -32767 and math.isfinite(v) for v in (T, P, *x)):
        raise RuntimeError(f"the pump outlet or the drum liquid reads unknown ({T}, {P}, {x})")
    total = sum(float(v) for v in x)
    return {"values": {"T_C": float(T), "P_kPa": float(P), "molar_flow_kgmole_h": 0.0,
                       "composition": {c: float(v) / total for c, v in zip(order, x)}},
            "origin": {"by": "allowed", "text": ALLOWED, "ref": f"read from the case: {outlet} (T, P), {suction} (composition)",
                       "reason": "a zero-flow estimate leaves the drum's balance as it is; the Recycle's closure then finds the flow"}}


# -- main ------------------------------------------------------------------------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--p7-from", type=Path, required=True, help="a passed P7 try folder (p7_case.hsc, probe23c_record.json)")
    ap.add_argument("--recycle", default=DEFAULT_RECYCLE, help="the Recycle the try seeds and closes")
    ap.add_argument("--runs-root", type=Path, required=True)
    ap.add_argument("--run-name", required=True)
    ap.add_argument("--marker", type=Path, required=True)
    ap.add_argument("--deadline-min", type=float, default=30.0)
    ap.add_argument("--release-s", type=float, default=120.0)
    ap.add_argument("--account", default="machine A, first account")
    ap.add_argument("--protected", nargs="*", default=[], help="PATH=SHA256 pairs: both oracle cases of RULES.md section 5")
    args = ap.parse_args(argv)

    import sketch2sim
    from sketch2sim.optim import recycle_step

    run = (args.runs_root / args.run_name).resolve()
    record: dict = {"format": "r-s1-probe24-record-1", "start_utc": utc(), "sketch2sim_file": sketch2sim.__file__,
                    "folder": str(REPO), "commit": git("rev-parse", "HEAD"), "git_status": git("status", "--porcelain").splitlines(),
                    "driver_sha256": sha256(Path(__file__)), "args": {k: str(v) for k, v in vars(args).items()}}
    problems: list[str] = []
    if not str(Path(sketch2sim.__file__).resolve()).startswith(str(REPO)):
        problems.append(f"sketch2sim resolves to {sketch2sim.__file__}, not under {REPO} (set PYTHONPATH)")
    if run.exists():
        problems.append(f"the try folder exists: {run}")
    case_src, p7_path = args.p7_from / "p7_case.hsc", args.p7_from / "probe23c_record.json"
    d0_record = None
    try:
        p7 = json.loads(p7_path.read_text(encoding="utf-8"))
        if p7.get("exit") != 0 or not (p7.get("step") or {}).get("ok"):
            problems.append(f"the P7 try in {args.p7_from} did not pass (exit {p7.get('exit')!r})")
        if (p7.get("saved_case") or {}).get("sha256") != (sha256(case_src) if case_src.is_file() else None):
            problems.append("p7_case.hsc is not the case the P7 record saved (SHA-256)")
        d0_path = Path(p7["d0_record"]["path"])
        if sha256(d0_path) != p7["d0_record"]["sha256"]:
            problems.append(f"the D0 record {d0_path} is not the one the P7 try read (SHA-256)")
        d0_record = json.loads(d0_path.read_text(encoding="utf-8"))
        if args.recycle not in recycle_step.recycles(d0_record):
            problems.append(f"{args.recycle!r} is not a Recycle of the D0 record")
        record.update(p7={"path": str(p7_path), "sha256": sha256(p7_path), "commit": p7.get("commit")},
                      d0_record={"path": str(d0_path), "sha256": sha256(d0_path)},
                      case_source={"path": str(case_src), "sha256": sha256(case_src)})
    except Exception as error:  # noqa: BLE001
        problems.append(f"inputs: {type(error).__name__}: {error}")
    if problems:
        print(json.dumps({"refused": problems}, indent=2))
        return 2
    # the light gate
    marker = args.marker.resolve()
    marker.parent.mkdir(parents=True, exist_ok=True)
    try:
        with open(marker, "x", encoding="utf-8") as handle:
            handle.write(f"stream: R-S1\naccount: {args.account}\ncommand: {' '.join(sys.argv)}\nrun folder: {run}\n"
                         f"written: {utc()}\ndeadline: {args.deadline_min} min\n"
                         "start no HYSYS on this machine, by hand included, while this file stands\n")
    except FileExistsError:
        print(json.dumps({"refused": [f"the marker exists: {marker}"]}))
        return 2
    gate = []
    if len(args.protected) < 2:
        gate.append("the light gate needs both protected oracle cases with their hashes (--protected)")
    others = sorted(p.name for p in marker.parent.glob("HYSYS_IN_USE_*.md") if p.resolve() != marker)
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
    if gate:
        marker.unlink()
        print(json.dumps({"refused": gate}, indent=2))
        return 2
    run.mkdir(parents=True)
    case_copy = run / "case_copy.hsc"
    shutil.copy2(case_src, case_copy)
    shutil.copy2(Path(__file__), run / "probe24_driver.py")
    record.update(census_before=before, protected=protected, marker=str(marker),
                  case_copy={"path": str(case_copy), "sha256": sha256(case_copy)})
    write_json(run / "probe24_record.json", record)
    events_path, lock = run / "events.jsonl", threading.Lock()

    def log(event, data) -> None:
        line = json.dumps({"t": utc(), "event": event, **dict(data)}, ensure_ascii=False, default=str)
        with lock, open(events_path, "a", encoding="utf-8") as handle:
            handle.write(line + "\n")

    from sketch2sim.optim.hysys import HysysSession

    session = HOOKS["session"](log) if "session" in HOOKS else HysysSession(log=log)
    seed_run = HOOKS.get("seed", recycle_step.seed)
    close_run = HOOKS.get("close", recycle_step.close)
    leave = HOOKS.get("exit", os._exit)
    fired = threading.Event()

    def deadline() -> None:
        fired.set()
        try:
            pid, started = session.own_pid, session.own_started
            killed = bool(session.processes.kill(pid, started)) if pid else None
            for _ in range(30):
                if not pid or pid not in census_now()["running"]:
                    break
                time.sleep(0.5)
            for path, entry in protected.items():
                entry["after"] = sha256(Path(path)) if Path(path).is_file() else None
            record.update(wall_deadline={"minutes": args.deadline_min, "pid": pid, "killed": killed},
                          protected_equal=all(e.get("after") == e["expected"] for e in protected.values()))
            write_json(run / "probe24_record.json", record)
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
        session.open(case_copy)
        block = MinimalBlock(session, log, registry_status(), args.release_s)
        estimate = bench_estimate(block, d0_record)
        record["estimate"] = estimate
        seeded = seed_run(block, d0_record, {"estimates": {args.recycle: estimate["values"]}})
        write_json(run / "steps" / "1_recycle.json", {**seeded, "n": 1, "round": 0, "by": "driver", "call_id": None,
                                                       "block": "probe 23's minimal block"})
        record["seed"] = {"ok": seeded.get("ok"), "error": seeded.get("error"), "held": (seeded.get("result") or {}).get("held")}
        if not seeded.get("ok"):
            raise RuntimeError(f"mode seed did not run: {seeded.get('error')}")
        record["open_loop_release"] = block.release() if session.held else None
        closed = close_run(block, d0_record, {"recycle": args.recycle})
        write_json(run / "steps" / "2_recycle.json", {**closed, "n": 2, "round": 0, "by": "driver", "call_id": None,
                                                       "block": "probe 23's minimal block"})
        result = closed.get("result") or {}
        record["close"] = {"ok": closed.get("ok"), "error": closed.get("error"), "state": result.get("state"),
                           "iterations": result.get("iterations"), "max_iterations": result.get("max_iterations"),
                           "columns_converged": result.get("columns_converged"), "others": result.get("others")}
        code = 0 if closed.get("ok") and result.get("state") == "converged" else 1
        if code == 0 and not session.held:
            saved = run / "p9_case.hsc"
            session.save_as(saved)
            for _ in range(40):
                if saved.exists():
                    break
                time.sleep(0.25)
            record["saved_case"] = {"path": str(saved), "sha256": sha256(saved) if saved.exists() else None}
    except Exception as error:  # noqa: BLE001
        record["error"] = {"error": f"{type(error).__name__}: {error}", "traceback": traceback.format_exc()[-3000:]}
        code = 1
    finally:
        try:
            session.quit()
        except Exception as error:  # noqa: BLE001
            record["quit_error"] = f"{type(error).__name__}: {error}"
        timer.cancel()
    if fired.is_set():
        if "exit" in HOOKS:
            return 11
        time.sleep(3600)
    record["end_utc"] = utc()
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
    clean = equal and not left and not censuses[-1]["error"] and session.own_pid is None and "quit_error" not in record
    record.update(census_after=censuses, hysys_running_after=left, protected_equal=equal, exit=code, marker_removed=clean)
    write_json(run / "probe24_record.json", record)
    write_json(run / "files_sha256.json", {str(p.relative_to(run)).replace("\\", "/"): sha256(p)
                                           for p in sorted(run.rglob("*")) if p.is_file() and p.name != "files_sha256.json"})
    if clean:
        marker.unlink()
    print(json.dumps({k: record.get(k) for k in ("seed", "close", "error", "exit", "hysys_running_after", "protected_equal", "marker_removed",
                                                 "commit")}, indent=2, default=str)[:3000])
    if not equal:
        return 5
    if not clean:
        return 9
    return code


if __name__ == "__main__":
    sys.exit(main())
