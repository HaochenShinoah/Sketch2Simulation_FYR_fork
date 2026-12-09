"""HYSYS COM probe 13 (P13): the segment count of R-101 and T-101 at fewer stages, on copies of the cs4 oracle.

Item W17 of docs/optimization/PROPOSED_CHANGES_v0.8.md (approved 2026-11-26): one probe on copies of the oracle of
probe 11 (results/probe11_cs4_oracle.hsc, D1's acceptance target; its readings are in probe11_cs4_oracle.json).

  A  R-101, the PFR. HYSYS solves it as NumberOfSegments sub-volumes (default 20: read in probe 10, never written).
     The oracle has both recycles closed at sensitivity 1. Read the segment count, the conversion per pass (probe
     11's definition), the effluent temperature and the volume; then write 40, then 80, then 20 again. The write is
     untested: it is tried with the solver running and, if the value does not read back, under the hold followed
     by a release; every attempt is logged with its read-back, and a refused write is a logged negative. After each
     accepted write: probe 11's wait, then the conversion, the effluent temperature, the convergence of both
     recycles and of the column, and the wall time, beside the desk values (never asserted). Back at 20 the
     conversion must return within the acceptance tolerance of the oracle record: reported as pass or fail. Then
     the volume that gives 75 % at 40 and at 80 segments (probe 11's tune_volume: a bracketed Illinois search,
     the volume written through the tube length at the fixed diameter). At the end the oracle volume and 20
     segments are restored and the return reading is logged.
  B  T-101 at fewer stages: 42 (as saved, the reference reading), then 29, 27 and 25, each from the saved state on
     a fresh copy. The resize as probe 11 made it (NumberOfTrays with the solver running), the feed re-created at
     stage round(20 * N / 42), the oracle's three active specifications kept (purity 0.995, recovery 0.99,
     condenser 80 C), cf.MaximumIterations 1000 for these runs and restored. Logged: converged or not, the wall
     time, the reflux ratio as L/D and as L/(D + vent), the condenser and reboiler duties, purity and recovery
     read back, the conversion, and beside them Turton's values from the oracle record. A stage count that does
     not converge is a logged result; the probe goes on with the next. Between the resize and the feed re-creation
     the column is read once as the resize left it (B.as_resized, the feed at the stage HYSYS chose): W17 does not
     ask for it; it is the reading that does not depend on the re-creation, which no probe has made on a
     completed, converged case.

The oracle is used as a file only. It is copied to results/probe13_work_<tag>_<stamp>.hsc (git-ignored by the rule
*.hsc) and only those copies are opened. Its sha256 is taken before the first copy and again after HYSYS has gone:
a difference is printed loudly and ends the run with exit code 6. This script contains no call that saves a case,
so the work copies stay byte-identical too (checked at the end).

Outputs in results/: probe13_<stamp>.jsonl (one record per step, as probe 11 writes them),
probe13_cs4_segments_stages.json (the readings in one structure, with the expected values and the return check),
and the work copies. Stdout carries one line per record; the caller redirects it to
results/probe13_<stamp>_stdout.txt (see --help).
Safety: refuses to start while any AspenHysys.exe runs (an entry that tasklist still lists for a process that has
ended, with no thread, is not counted and is logged as ended_listed); quits and kills only the process it started (also when
DispatchEx fails after it has started one); the exit record says whether an AspenHysys.exe is still listed.

COM members. Every call is one that probe 10 (hysys_kinetic_pfr_probe.py), probe 11 (hysys_cs4_oracle.py) or
docs/optimization/HYSYS_COM_OPTIMIZATION_FACTS.md shows working; the helpers are copies of probe 11's (their origin
is named where they are defined; nothing is imported from another probe). Two uses are new and are marked
"UNVERIFIED MEMBER" where they stand; a failure of either is a logged negative:
  - the WRITE of the PFR's NumberOfSegments (the subject of Part A; probe 10 read it and listed a put);
  - the READ of RealVariable.State on a stream variable (probe 10 read State on the PFR's variables).
"""

from __future__ import annotations

import argparse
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
from datetime import datetime

STDOUT_NOTE = None
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except (AttributeError, ValueError, OSError) as _error:  # a replaced stdout: noted in the start record
    STDOUT_NOTE = f"{type(_error).__name__}: {_error}"

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
RESULTS = os.path.join(HERE, "results")
STAMP = datetime.now().strftime("%Y%m%d_%H%M%S")
LOG_PATH = os.path.join(RESULTS, f"probe13_{STAMP}.jsonl")
SUMMARY_PATH = os.path.join(RESULTS, "probe13_cs4_segments_stages.json")
ORACLE = os.path.join(RESULTS, "probe11_cs4_oracle.hsc")  # never opened, never saved: copied and hashed only
ORACLE_JSON = os.path.join(RESULTS, "probe11_cs4_oracle.json")
WORK_PREFIX = "probe13_work_"
WATCHDOG_SECONDS = int(os.environ.get("PROBE_WATCHDOG", "3600"))
VISIBLE = os.environ.get("PROBE_VISIBLE", "0") == "1"
T0 = time.time()
APP: dict = {"hysys": None, "pids": set(), "shut": False, "sha_before": None, "after_checked": False, "oracle_changed": False, "copies": [], "errors": 0}
SENTINEL = -32767.0

# ------------------------------------------------------------------ data
REACTOR = "R-101 Reactor"
COLUMN = "T-101 Benzene Column"
FEED_HEATER = "E-103 Tower Feed Heater"
COLUMN_FEED = "Column Feed"
COLUMN_PRODUCTS = ("Benzene Product", "Drum Gas", "Column Bottoms")
RCYS = ("RCY-1", "RCY-2")
SENS_MEMBERS = ("FlowSensitivityValue", "TempSensitivityValue", "PresSensitivityValue", "CompSensitivityValue", "EnthSensitivityValue", "VapFracSensitivityValue")
X_TARGET = 0.75  # Turton: 108.0 of 144.0 kmol/h toluene converted per pass (probe 11)
TUNE_TOL = 1e-4  # the stop of probe 11's tune_volume, in conversion
V_BRACKET = (180.0, 220.0)  # m3, the bracket of probe 11's closed-loop tune (phase D)
SEGMENTS = (40, 80, 20)  # written in this order at the oracle volume; the oracle is saved at 20
TUNE_SEGMENTS = (40, 80)  # the volume for 75 % is searched at these
STAGES = (29, 27, 25)  # after the reference reading at 42 (W13: Turton's 42 trays are about 25 to 29 stages)
ORACLE_STAGES, ORACLE_FEED_STAGE = 42, 20
COLUMN_CAP = 1000  # cf.MaximumIterations in Part B (probe 11: 10,000 -> 1000 can be written; a failed run then costs seconds)
THREE_SPECS = ("Benzene Purity", "Benzene Recovery", "Condenser Temperature")
SPEC_GOALS = {"Benzene Purity": 0.995, "Benzene Recovery": 0.99, "Condenser Temperature": 80.0}  # probe 11: PURITY, RECOVERY, T_COND
REFLUX_SPECS = ("Reflux Ratio", "Reflux Rate", "Distillate Rate", "Ovhd Vap Rate")  # template specs, inactive in the oracle
# what a row of Part B keeps of the reading taken before the feed is re-created (stage_count_run, step 2)
AS_RESIZED_KEYS = ("converged", "column", "recycles", "trays", "feed_stages", "L_over_D", "L_over_D_plus_vent", "hysys_reflux_ratio", "Q-Condenser_kW", "Q-Reboiler_kW",
                   "purity", "recovery", "condenser_T_C", "conversion", "column_iterations", "active")
PFR_SETTINGS = ("NumberOfTubes", "NumberOfSegments", "VoidFraction", "PressureDropType", "HeatTransfer", "PhaseType", "SegmentInitialization", "MinimumStepFraction")

# Expected values: logged beside the readings, NEVER asserted.
EXPECTED_SOURCE = ("desk calculation of 2026-11-26 (PROPOSED_CHANGES_v0.8.md, W17 and W10; docs/optimization/desk_checks_2026-11-26); "
                   "logged beside the readings, not asserted")
EXPECTED_X = {
    "recycles closed": {20: 0.7500, 40: 0.746, 80: 0.744},
    "fixed reactor feed": {20: 0.7500, 40: 0.744, 80: 0.741},
}
V75_AT_20 = 198.85  # m3, the oracle (probe 11)
V75_PLUG_FLOW = 201.6  # m3, the plug-flow limit of the desk calculation


def expected_v75(n):
    """Where 75 % would fall at n segments if the error fell as 1/n (first order). Derived here from the two
    values above; it is not a desk result itself, and it is not asserted."""
    return round(V75_PLUG_FLOW - (V75_PLUG_FLOW - V75_AT_20) * 20.0 / n, 1)


# ------------------------------------------------------------------ harness (probe 11's, itself probe 10's trimmed)
def rec(step, **kw):
    """One JSON line per step in the log, and the same line (cut at 700 characters) on stdout (probe 11)."""
    entry = {"t": round(time.time() - T0, 2), "step": step, **kw}
    with open(LOG_PATH, "a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, default=str, ensure_ascii=False) + "\n")
    print(f"[{entry['t']:8.2f}s] {step}: {json.dumps(kw, default=str, ensure_ascii=False)[:700]}", flush=True)
    return entry


def err(error):
    return str(error).replace("\n", " ")[:300]


def safe(fn):
    """fn(), or {"error": text} (probe 11): a failed COM call becomes a logged value, it is not hidden."""
    try:
        return fn()
    except Exception as error:
        return {"error": err(error)}


def num(value):
    """A float, or None for the -32767 'unknown' sentinel, NaN and anything that is not a number (probe 11; the
    except is narrowed to the two errors float() raises, so that a COM error reaches safe() and is logged)."""
    try:
        v = float(value)
    except (TypeError, ValueError):
        return None
    if math.isnan(v) or v <= SENTINEL + 1.0:
        return None
    return v


def fl(value):
    """A real number that was already read, as a float; None for an error dict, None, text or the sentinel."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return num(value)


def plain(value):
    """A value that json can write as it is (probe 11)."""
    if isinstance(value, (bool, int, float, str)) or value is None:
        return value
    if isinstance(value, (tuple, list)):
        return [plain(v) for v in value]
    return str(value)


def names(collection):
    """The Names of a HYSYS collection. Unlike probe 11's helper it does not turn a failed read into an empty
    list: the caller wraps it in safe() where a failure is a logged value, and lets it raise elsewhere."""
    raw = collection.Names
    return [] if raw is None else [str(n) for n in raw]


def try_assign(obj, member, value):
    """Write a member, then read it back (probe 11)."""
    try:
        setattr(obj, member, value)
        res = "ok"
    except Exception as error:
        res = err(error)
    back = safe(lambda: getattr(obj, member))
    return {"write": res, "readback": back if isinstance(back, dict) else plain(back)}


def hysys_pids():
    """PIDs of the running AspenHysys.exe processes, or None when tasklist fails (probe 11: a failure is never read
    as 'none running'); the reason is kept for the log."""
    try:
        done = subprocess.run(["tasklist", "/FI", "IMAGENAME eq AspenHysys.exe", "/FO", "CSV"], capture_output=True, timeout=30, check=False)
    except (OSError, subprocess.SubprocessError) as error:
        APP["tasklist_error"] = err(error)
        return None
    if done.returncode != 0:
        APP["tasklist_error"] = f"tasklist exit code {done.returncode}"
        return None
    raw = done.stdout.decode("mbcs", "replace")
    rows = [line for line in raw.splitlines() if line.startswith('"AspenHysys.exe"')]
    APP["tasklist_rows"] = rows  # for the refusal record: the memory column tells an ended process that is still listed
    try:
        return {int(line.split('","')[1]) for line in rows}
    except (IndexError, ValueError) as error:
        APP["tasklist_error"] = f"tasklist output not understood: {err(error)}"
        return None


def ended_listed(pids):
    """Of the listed AspenHysys.exe PIDs, those that have ended. Not in probes 10 to 12: on 2026-11-26 tasklist listed
    two AspenHysys.exe entries of 2026-11-13 and 2026-11-17 with no thread, no handle and 32 K of memory. Windows keeps
    the entry of a process that has exited for as long as another process holds a handle to it; such an entry cannot
    be closed or killed, and it is not a running HYSYS. An entry counts as ended only when Windows reports zero threads
    for it. When the thread counts cannot be read, nothing is taken as ended, and the probe refuses as before."""
    if not pids:
        return set()
    command = "Get-Process -Name AspenHysys -ErrorAction SilentlyContinue | ForEach-Object { '{0},{1}' -f $_.Id, $_.Threads.Count }"
    try:
        done = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", command], capture_output=True, timeout=60, check=False)
    except (OSError, subprocess.SubprocessError) as error:
        APP["threads_error"] = err(error)
        return set()
    if done.returncode != 0:
        APP["threads_error"] = f"powershell exit code {done.returncode}"
        return set()
    counts = {}
    for line in done.stdout.decode("mbcs", "replace").splitlines():
        parts = line.strip().split(",")
        if len(parts) == 2 and parts[0].isdigit() and parts[1].isdigit():
            counts[int(parts[0])] = int(parts[1])
    APP["thread_counts"] = counts
    return {pid for pid in pids if counts.get(pid) == 0}


def recorded_alive():
    """The recorded PIDs still running; all of them when tasklist fails (probe 11)."""
    now = hysys_pids()
    return set(APP["pids"]) if now is None else APP["pids"] & now


def kill_recorded(pids):
    """taskkill only a recorded PID that is still an AspenHysys.exe, so a reused PID is never hit (probe 11)."""
    for pid in sorted(pids):
        try:
            subprocess.run(["taskkill", "/F", "/FI", f"PID eq {pid}", "/FI", "IMAGENAME eq AspenHysys.exe"], capture_output=True, timeout=60, check=False)
        except (OSError, subprocess.SubprocessError) as error:
            rec("kill.error", pid=pid, error=err(error))


def watchdog():
    """After PROBE_WATCHDOG seconds: kill the process this probe started and leave (probe 11), after one more look
    at the oracle file."""
    time.sleep(WATCHDOG_SECONDS)
    if not APP["pids"] and APP["hysys"] is None and APP.get("before") is not None:
        # fired while DispatchEx had not returned (a PROBE_WATCHDOG shorter than the start of HYSYS): the process is
        # recorded under the rule of main(), exactly one new AspenHysys.exe since the start
        new = (hysys_pids() or set()) - APP["before"]
        APP["pids"] = new if len(new) == 1 else set()
    alive = recorded_alive()
    rec("watchdog", recorded=sorted(APP["pids"]), alive=sorted(alive))
    kill_recorded(alive)
    changed = oracle_after("watchdog")
    os._exit(6 if changed else 3)


def still_listed(tries=5):
    """The AspenHysys.exe processes tasklist still lists, after a short wait (a process that was killed, or one that
    was told to quit, takes a moment to leave the list). A sorted list, or a text when tasklist fails; anything
    but an empty list is also printed on stderr. The probe refused to start while one was listed, so a process
    listed here was started during the run."""
    gone = APP.get("ended_before", set())
    listed = hysys_pids()
    for _ in range(tries):
        if not listed or not (listed - gone):
            break
        time.sleep(2)
        listed = hysys_pids()
    if listed is not None:
        listed = listed - APP.get("ended_before", set())  # ended before the start and still listed: reported in ended_listed, not here
    left = sorted(listed) if listed is not None else f"unknown: {APP.get('tasklist_error')}"
    if left:  # a list of PIDs, or the text that says tasklist failed: said loudly, the log has it too
        what = f"is still listed at the exit: {left}" if isinstance(left, list) else f"may still be running ({left})"
        print(f"PROBE 13: AspenHysys.exe {what}. The probe kills only the process it recorded as its own ({sorted(APP['pids'])}). "
              "Unless you started HYSYS yourself during the run, end it in the Task Manager.", file=sys.stderr, flush=True)
    return left


def shutdown():
    """Quit the instance DispatchEx returned, wait, then kill only a recorded PID that is still an AspenHysys.exe.
    Runs once (probe 11). Two things probe 11 does not do: when DispatchEx raised after it had started a process
    there is no object to Quit, and the PID main() recorded for that case is ended at once; and the exit record says
    whether an AspenHysys.exe is still listed, because a process that was not recorded is never killed."""
    if APP["shut"]:
        return
    APP["shut"] = True
    hysys = APP["hysys"]
    if hysys is None and not APP["pids"]:
        rec("exit", note="HYSYS was never dispatched", still_listed=still_listed(tries=0))
        return
    started = time.time()
    if hysys is None:
        rec("quit", ok=False, error="DispatchEx returned no application object: nothing to Quit, the process it started is ended by its recorded PID")
    else:
        try:
            hysys.Quit()
            rec("quit", ok=True)
        except Exception as error:
            rec("quit", ok=False, error=err(error))
    deadline = time.time() + (90 if hysys is not None else 0)
    alive = recorded_alive()
    while alive and time.time() < deadline:
        time.sleep(2)
        alive = recorded_alive()
    kill_recorded(alive)
    left = still_listed()
    rec("exit", recorded=sorted(APP["pids"]), killed=sorted(alive), seconds_since_quit=round(time.time() - started, 1), still_listed=left,
        still_listed_rows=APP.get("tasklist_rows") if left else None)  # tasklist's own lines: about 32 K of memory is an ended process


# ------------------------------------------------------------------ the oracle as a file: hash, copies, record
def sha256_of(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def oracle_after(where):
    """The oracle's sha256 against the one taken at the start. A difference is logged, printed loudly on stdout and
    stderr, and makes the exit code 6. Returns True when the file changed."""
    before = APP["sha_before"]
    if before is None:  # refused before the oracle was hashed: nothing was started
        return False
    APP["after_checked"] = True
    try:
        now = sha256_of(ORACLE)
    except OSError as error:
        now = f"unreadable: {err(error)}"
    changed = now != before
    APP["oracle_changed"] = APP["oracle_changed"] or changed
    APP["sha_after"] = now
    rec("oracle.after", where=where, sha256_before=before, sha256_after=now, unchanged=not changed)
    if changed:
        banner = "!" * 100 + f"\nPROBE 13: THE ORACLE FILE CHANGED: {ORACLE}\n  sha256 before {before}\n  sha256 after  {now}\n" + "!" * 100
        print(banner, flush=True)
        print(banner, file=sys.stderr, flush=True)
    return changed


def work_copy(tag):
    """A fresh copy of the oracle, results/probe13_work_<tag>_<stamp>.hsc: the only kind of file HYSYS is given."""
    path = os.path.join(RESULTS, f"{WORK_PREFIX}{tag}_{STAMP}.hsc")
    shutil.copyfile(ORACLE, path)
    same = sha256_of(path) == APP["sha_before"]
    APP["copies"].append({"tag": tag, "path": path, "identical_after_copy": same})
    rec("copy", tag=tag, path=path, size=os.path.getsize(path), identical_to_oracle=same)
    if not same:
        raise RuntimeError(f"the work copy {path} is not identical to the oracle")
    return path


def copies_after():
    """The work copies against the oracle's hash at the end: nothing was saved, so they should be identical."""
    for c in APP["copies"]:
        try:
            c["identical_at_end"] = sha256_of(c["path"]) == APP["sha_before"]
        except OSError as error:
            c["identical_at_end"] = f"unreadable: {err(error)}"
    rec("copies.after", copies=[{"file": os.path.basename(c["path"]), "identical_at_end": c.get("identical_at_end")} for c in APP["copies"]])


def load_record():
    """What this probe takes from probe11_cs4_oracle.json: the oracle's readings, the acceptance tolerance and
    Turton's column values. A missing key raises, and the caller then refuses to start."""
    with open(ORACLE_JSON, encoding="utf-8") as handle:
        d = json.load(handle)
    snap, tol, turton = d["snapshot"], d["acceptance_tolerance"], d["turton_comparison"]
    reflux, duties, specs = turton["reflux"], turton["duties_kW"], snap["column"]["specs"]
    return {
        "stamp": d["stamp"],
        "components": list(snap["components"]),
        "X": float(snap["reactor"]["conversion"]),
        "V_m3": float(snap["reactor"]["V_m3"]),
        "L_m": float(snap["reactor"]["L_m"]),
        "D_m": float(snap["reactor"]["D_m"]),
        "T_effluent_C": float(snap["streams"]["Reactor Effluent"]["T_C"]),
        "tolerance": {k: float(tol[k]["spread"]) for k in ("tightened", "default")},
        "band": {k: [float(tol[k]["min"]), float(tol[k]["max"])] for k in ("tightened", "default")},
        "dX_dV_per_m3": float(tol["dX_dV_per_m3"]["tightened"]),
        "trays": snap["column"]["trays"],
        "feed_stages": list(snap["column"]["feed_stages"]),
        "active": list(snap["column"]["active"]),
        "top_kPa": float(snap["column"]["top_kPa"]),
        "bottom_kPa": float(snap["column"]["bottom_kPa"]),
        "column_feed_T_C": float(snap["streams"][COLUMN_FEED]["T_C"]),
        "column_cap": d["measurements"]["column_cap"]["read"],
        "turton": {"L_over_D": float(reflux["turton_L_over_D"]), "Q-Condenser_kW": float(duties["Q-Condenser"][0]), "Q-Reboiler_kW": float(duties["Q-Reboiler"][0]),
                   "note": "Turton Table 1.7 (E-104, E-106) and his reflux as L/D on 42 real trays, as probe 11 recorded them"},
        "oracle_42": {"L_over_D": float(reflux["L_over_D"]), "L_over_D_plus_vent": float(reflux["L_over_D_plus_vent"]), "hysys_reflux_ratio": float(reflux["hysys_reflux_ratio"]),
                      "Q-Condenser_kW": float(duties["Q-Condenser"][1]), "Q-Reboiler_kW": float(duties["Q-Reboiler"][1]),
                      "purity": float(specs["Benzene Purity"]["current"]), "recovery": float(specs["Benzene Recovery"]["current"]),
                      "condenser_T_C": float(snap["column"]["condenser_T_C"]), "conversion": float(snap["reactor"]["conversion"])},
    }


def write_summary(summary):
    with open(SUMMARY_PATH, "w", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=1, default=str, ensure_ascii=False)


# ------------------------------------------------------------------ model helpers (probe 11's unless stated)
def stream_state(s, comps):
    out = {
        "T_C": safe(lambda: num(s.Temperature.GetValue("C"))),
        "P_kPa": safe(lambda: num(s.Pressure.GetValue("kPa"))),
        "F_kgmole_h": safe(lambda: num(s.MolarFlow.GetValue("kgmole/h"))),
        "VF": safe(lambda: num(s.VapourFraction.GetValue(""))),
    }
    flows = safe(lambda: [num(v) for v in s.ComponentMolarFlowValue])
    out["flows_kgmole_h"] = {c: (None if f is None else f * 3600.0) for c, f in zip(comps, flows)} if isinstance(flows, list) else flows
    return out


def wait_idle(solver, timeout=300.0):
    """Probe 11's quiescence wait: poll Solver.IsSolving until it reads False. The seconds waited; -1.0 on a
    timeout; None when IsSolving cannot be read (logged here)."""
    started = time.perf_counter()
    while time.perf_counter() - started < timeout:
        try:
            if not bool(solver.IsSolving):
                return round(time.perf_counter() - started, 3)
        except Exception as error:
            rec("wait_idle.error", error=err(error))
            return None
        time.sleep(0.1)
    return -1.0


def hold(case):
    """CanSolve = False, read back (probe 10 read the hold back so). The read-back, for the log."""
    case.Solver.CanSolve = False
    return safe(lambda: bool(case.Solver.CanSolve))


def resolve(case, label):
    """Release the solver and wait until it is idle; time the call and the wait (probe 11). CanSolve is read back
    after the timing is taken."""
    t = time.perf_counter()
    case.Solver.CanSolve = True
    call = time.perf_counter() - t
    idle = wait_idle(case.Solver)
    out = {"label": label, "call_s": round(call, 3), "idle_s": idle, "total_s": round(time.perf_counter() - t, 3)}
    out["can_solve"] = safe(lambda: bool(case.Solver.CanSolve))
    return out


def open_case(hysys, path, label):
    """SimulationCases.Open and Activate (probe 11). Only a work copy is ever opened, never the oracle."""
    if not os.path.basename(path).startswith(WORK_PREFIX) or os.path.normcase(os.path.abspath(path)) == os.path.normcase(os.path.abspath(ORACLE)):
        raise RuntimeError(f"refusing to open {path}: it is not a {WORK_PREFIX} copy")
    started = time.perf_counter()
    case = hysys.SimulationCases.Open(path)
    activate = safe(lambda: (case.Activate(), "ok")[1])
    rec("open", label=label, path=path, seconds=round(time.perf_counter() - started, 2), activate=activate)
    return case


def close_case(case, label):
    """Close(False): nothing is saved (probe 11)."""
    rec("close", label=label, result=safe(lambda: (case.Close(False), "closed without saving")[1]))


def conversion(case, comps):
    """Probe 11's definition, unchanged: toluene converted over all toluene fed to the reactor (both feeds)."""
    S = case.Flowsheet.MaterialStreams
    i = comps.index("Toluene")

    def tol(n):
        v = [num(x) for x in S.Item(n).ComponentMolarFlowValue]
        return None if v[i] is None else v[i] * 3600.0

    a, b, c = tol("Heated Feed"), tol("Quench Gas"), tol("Reactor Effluent")
    return None if None in (a, b, c) else (a + b - c) / (a + b)


def toluene_fed(case, comps):
    """Toluene to the reactor, kmol/h (Heated Feed + Quench Gas): unchanged at a fixed reactor feed, higher once
    the toluene recycle has followed a lower conversion. It tells which expected value a reading belongs to."""
    S = case.Flowsheet.MaterialStreams
    i = comps.index("Toluene")
    v = [num(S.Item(n).ComponentMolarFlowValue[i]) for n in ("Heated Feed", "Quench Gas")]
    return None if None in v else (v[0] + v[1]) * 3600.0


def pfr_volume(op, volume):
    """The volume through the tube length at the fixed diameter (decision A2). Probe 10's w_tube_length: the
    diameter and the tube count are read from the case; probe 11's pfr_volume used its constant 3.7 m. Returns the
    length it wrote, for the log."""
    d = num(op.TubeDiameterValue)
    if d is None or d <= 0.0:  # not in probe 10: an unknown diameter (-32767) would give a length without a meaning
        raise RuntimeError("the tube diameter of R-101 reads unknown, so a volume cannot be written through the tube length")
    n = float(op.NumberOfTubes) or 1.0
    length = volume / (math.pi / 4.0 * d * d * n)
    op.TubeLengthValue = length
    return length


def recycle_state(fs, name):
    r = fs.Operations.Item(name)
    return {"ignored": safe(lambda: plain(r.IsIgnored)), "convergence": safe(lambda: plain(r.RecycleConvergence)), "iterations": safe(lambda: plain(r.IterationNumberValue)),
            "max": safe(lambda: plain(r.MaximumIterationsValue)), "sensitivities": {m.replace("SensitivityValue", ""): safe(lambda m=m: plain(getattr(r, m))) for m in SENS_MEMBERS}}


def recycle_iterations(fs):
    return {n: safe(lambda n=n: plain(fs.Operations.Item(n).IterationNumberValue)) for n in RCYS}


def unknown_streams(fs):
    return sorted(n for n in names(fs.MaterialStreams) if num(safe(lambda n=n: fs.MaterialStreams.Item(n).MolarFlow.GetValue("kgmole/h"))) is None)


def all_converged(column, recycles, unknown):
    """T-101 converged, both recycles Converged (RecycleConvergence 1) and no stream unknown."""
    return column is True and all(isinstance(r, dict) and r.get("convergence") == 1 for r in recycles.values()) and unknown == []


def column_run(cf, solver, label):
    """cf.Run() with its timing, the flag and the active specs (probe 11)."""
    t = time.perf_counter()
    res = {"label": label, "run": safe(lambda: (cf.Run(), "ok")[1])}
    res["idle"] = wait_idle(solver)
    res["s"] = round(time.perf_counter() - t, 3)
    res["converged"] = safe(lambda: bool(cf.CfsConverged))
    res["iterations"] = safe(lambda: plain(cf.CurrentIteration))
    active = safe(lambda: names(cf.ActiveSpecifications))
    res["active"] = active
    res["specs"] = {n: {"current": safe(lambda n=n: plain(cf.Specifications.Item(n).CurrentValue)), "goal": safe(lambda n=n: plain(cf.Specifications.Item(n).GoalValue))}
                    for n in (active if isinstance(active, list) else [])}
    return res


def products_known(fs):
    """The three products of T-101 read a flow. After a stage-count change CfsConverged can read True while the
    products are unknown (probe 12, facts section 5), so the flag alone is not trusted."""
    S = fs.MaterialStreams
    return all(num(safe(lambda n=n: S.Item(n).MolarFlow.GetValue("kgmole/h"))) is not None for n in COLUMN_PRODUCTS)


def column_follow_up(case, label, check_products=False):
    """What E1 does after a release (probe 11, column_point): cf.Run() only on a column that is not converged.
    With check_products (Part B) also when its products read unknown (probe 12, point). None when nothing ran."""
    fs = case.Flowsheet
    cf = fs.Operations.Item(COLUMN).ColumnFlowsheet
    before = {"converged": safe(lambda: bool(cf.CfsConverged)), "iterations": safe(lambda: plain(cf.CurrentIteration))}
    if check_products:
        before["products_known"] = safe(lambda: products_known(fs))
    if before["converged"] is True and before.get("products_known", True) is True:
        return None
    run = column_run(cf, case.Solver, f"cf.Run() after the release ({label})")
    run["after_release"] = before
    return run


class ConversionUnknown(Exception):
    """The conversion reads unknown at a point of the volume search."""


def tune_volume(case, comps, r101, lo, hi, target=X_TARGET, tol=TUNE_TOL, tries=14):
    """Probe 11's tune_volume: Illinois (bracketed regula falsi) on X(V) - target, the volume written under the
    hold and released; every step logs the recycles' iterations. Four changes, none to the search itself: the hold is
    released in a finally; an unknown conversion ends the search with an error entry (probe 11 would have raised a
    TypeError); so does a flat pair of points; and every step logs what was written (the volume asked for and the
    tube length) beside the length and the volume read back after the release."""
    hist = []
    fs = case.Flowsheet

    def x_at(v):
        held = hold(case)
        try:
            length = pfr_volume(r101, v)
        finally:
            timing = resolve(case, "volume")
        x = conversion(case, comps)
        v_read = safe(lambda: num(r101.TotalVolumeValue))  # probe 11 read it bare; a failed read is a logged value here
        hist.append({"V": round(v_read, 4) if isinstance(v_read, float) else v_read, "X": x, "V_written": v, "L_written": length,
                     "L_readback": safe(lambda: num(r101.TubeLengthValue)), "can_solve_held": held, **timing, "recycle_iterations": recycle_iterations(fs)})
        if x is None:
            raise ConversionUnknown(f"the conversion is unknown at {v:.4f} m3")
        return x

    try:
        f_lo, f_hi = x_at(lo) - target, x_at(hi) - target
        side = 0
        for _ in range(tries):
            if f_lo * f_hi > 0:
                hist.append({"error": "target not bracketed"})
                break
            if f_hi == f_lo:  # not in probe 11: both ends on the target would divide by zero
                hist.append({"error": "both ends of the bracket give the same conversion"})
                break
            v = (lo * f_hi - hi * f_lo) / (f_hi - f_lo)
            f = x_at(v) - target
            if abs(f) < tol:
                break
            if f * f_hi > 0:
                hi, f_hi = v, f
                if side == 1:
                    f_lo /= 2
                side = 1
            else:
                lo, f_lo = v, f
                if side == -1:
                    f_hi /= 2
                side = -1
    except ConversionUnknown as error:
        hist.append({"error": str(error)})
    return hist


# ------------------------------------------------------------------ Part A: the segment count of R-101
def reactor_reading(case, comps):
    """What Part A logs after every step: the segment count, the conversion per pass, the effluent temperature,
    the geometry, the toluene fed, and the convergence of the column and of both recycles."""
    fs = case.Flowsheet
    S, O = fs.MaterialStreams, fs.Operations
    r101 = O.Item(REACTOR)
    cf = O.Item(COLUMN).ColumnFlowsheet
    out = {
        "segments": safe(lambda: num(r101.NumberOfSegments)),  # the read is probe 10's (20.0)
        "conversion": safe(lambda: conversion(case, comps)),
        "T_effluent_C": safe(lambda: num(S.Item("Reactor Effluent").Temperature.GetValue("C"))),
        "V_m3": safe(lambda: num(r101.TotalVolume.GetValue("m3"))),
        "L_m": safe(lambda: num(r101.TubeLengthValue)),
        "D_m": safe(lambda: num(r101.TubeDiameterValue)),
        "toluene_to_reactor_kmol_h": safe(lambda: toluene_fed(case, comps)),
        "column": safe(lambda: bool(cf.CfsConverged)),
        "recycles": {n: safe(lambda n=n: recycle_state(fs, n)) for n in RCYS},
        "unknown": safe(lambda: unknown_streams(fs)),
    }
    out["converged"] = all_converged(out["column"], out["recycles"], out["unknown"])
    return out


def brief(reading):
    out = {k: reading.get(k) for k in ("segments", "V_m3", "conversion", "T_effluent_C", "toluene_to_reactor_kmol_h", "column", "converged")}
    out["recycles"] = {n: (r.get("convergence") if isinstance(r, dict) else r) for n, r in reading.get("recycles", {}).items()}
    out["recycle_iterations"] = {n: (r.get("iterations") if isinstance(r, dict) else None) for n, r in reading.get("recycles", {}).items()}
    out["unknown"] = reading.get("unknown")
    return out


def sensitivity_setting(recycles):
    """'tightened' when all six sensitivities of both recycles read 1 (as the oracle was saved), 'default' when
    they all read 10, None otherwise: the name of the acceptance tolerance of the oracle record that applies."""
    values = set()
    for r in recycles.values():
        sens = r.get("sensitivities") if isinstance(r, dict) else None
        if not isinstance(sens, dict):
            return None
        values.update(fl(v) for v in sens.values())
    return {frozenset({1.0}): "tightened", frozenset({10.0}): "default"}.get(frozenset(values))


def segment_writes(r101, n):
    """NumberOfSegments = n, as the float probe 10 read it as (20.0) and, if that does not read back, as an int.

    UNVERIFIED MEMBER (write): probe 10 read NumberOfSegments (20.0) and its live type information lists a put
    (results/probe10_20261112_182030.jsonl, op_members), but no probe has written it. try_assign catches a
    refusal, so it is a logged negative."""
    writes = []
    for form in (float(n), int(n)):
        res = try_assign(r101, "NumberOfSegments", form)
        writes.append({"written": form, "as": type(form).__name__, **res})
        if res["write"] == "ok" and fl(res["readback"]) == float(n):
            break
    return writes


def segments_accepted(writes, readback, n):
    """Accepted: one form of the write returned without an error and the count then reads n. A count that reads n
    after a write that raised was n before it, and shows nothing."""
    return any(w["write"] == "ok" for w in writes) and fl(readback) == float(n)


def write_segments_running(case, r101, n):
    """Attempt 1: the write with the solver running (probe 10 wrote the tube length so: it re-solved in the call)."""
    solver = case.Solver
    solver.CanSolve = True
    out = {"mode": "solver running", "can_solve": safe(lambda: bool(solver.CanSolve)), "idle_before": wait_idle(solver)}
    t = time.perf_counter()
    out["writes"] = segment_writes(r101, n)
    out["call_s"] = round(time.perf_counter() - t, 3)
    out["idle_s"] = wait_idle(solver)
    out["readback"] = safe(lambda: plain(r101.NumberOfSegments))
    out["accepted"] = segments_accepted(out["writes"], out["readback"], n)
    return out


def write_segments_held(case, r101, n):
    """Attempt 2, only when attempt 1 did not read back: the write under the hold, then a release (the way probe 10
    wrote the tube length). The read-back is taken under the hold and again after the release (NumberOfTrays, by
    contrast, is ignored under the hold: probe 11)."""
    out = {"mode": "solver held, then released", "can_solve_held": hold(case)}
    try:
        t = time.perf_counter()
        out["writes"] = segment_writes(r101, n)
        out["call_s"] = round(time.perf_counter() - t, 3)
        out["readback_held"] = safe(lambda: plain(r101.NumberOfSegments))
    finally:
        out["release"] = resolve(case, f"release after NumberOfSegments {n} under the hold")
    out["readback"] = safe(lambda: plain(r101.NumberOfSegments))
    out["accepted"] = segments_accepted(out["writes"], out["readback"], n)
    return out


def kick(case, comps, r101):
    """A diagnostic beyond the protocol of W17. It runs only when an accepted NumberOfSegments write left the
    conversion where it was, which has two readings: HYSYS stored the value without solving the reactor again, or
    the result does not depend on it. The reactor is made to solve at the new count by probe 11's move away and
    back (warm_returns): the volume x1.02, then x1, each written under the hold and released."""
    fs = case.Flowsheet
    length = float(r101.TubeLengthValue)
    rows = []
    for factor in (1.02, 1.0):
        held = hold(case)
        try:
            r101.TubeLengthValue = length * factor
        finally:
            row = resolve(case, f"kick: volume x{factor}")
        row.update(factor=factor, can_solve_held=held, L_m=safe(lambda: num(r101.TubeLengthValue)), conversion=safe(lambda: conversion(case, comps)), recycle_iterations=recycle_iterations(fs))
        rows.append(row)
    return rows


def expected_at(n, reading, v_oracle):
    """The desk values for n segments, when the reading was taken at the oracle volume (they hold only there)."""
    v = fl(reading.get("V_m3"))
    if n not in EXPECTED_X["recycles closed"]:
        return None
    if v is None or abs(v - v_oracle) > 1e-6 * v_oracle:
        return {"note": "not at the oracle volume: the desk values do not apply"}
    return {"X_recycles_closed": EXPECTED_X["recycles closed"][n], "X_fixed_reactor_feed": EXPECTED_X["fixed reactor feed"][n],
            "which": "the toluene fed and the recycles' iterations tell which of the two a reading is", "source": EXPECTED_SOURCE}


def segments_step(case, comps, n, tolerance, v_oracle, phase):
    """Write NumberOfSegments = n (two attempts at most), wait as probe 11 does, read. Logs one record."""
    r101 = case.Flowsheet.Operations.Item(REACTOR)
    before = reactor_reading(case, comps)
    started = time.perf_counter()
    attempts = [write_segments_running(case, r101, n)]
    if not attempts[-1]["accepted"]:
        attempts.append(write_segments_held(case, r101, n))
    accepted = attempts[-1]["accepted"]
    wait = resolve(case, f"NumberOfSegments {n}")  # probe 11's wait: CanSolve True, then idle
    column = column_follow_up(case, f"NumberOfSegments {n}")
    wall = round(time.perf_counter() - started, 3)
    reading = reactor_reading(case, comps)
    x0, x1 = fl(before["conversion"]), fl(reading["conversion"])
    already = fl(before["segments"]) == float(n)  # the count read n before the write: an 'accepted' then shows nothing
    kicked, first = None, None
    if accepted and not already and x0 is not None and x1 is not None and abs(x1 - x0) <= tolerance:
        first = brief(reading)
        kicked = kick(case, comps, r101)
        reading = reactor_reading(case, comps)
        x1 = fl(reading["conversion"])
    step = {
        "phase": phase, "requested": n, "accepted": accepted, "already_at_request": already, "route": attempts[-1]["mode"] if accepted else None,
        "segments": reading["segments"], "conversion": reading["conversion"], "T_effluent_C": reading["T_effluent_C"], "V_m3": reading["V_m3"],
        "column": reading["column"], "recycles": brief(reading)["recycles"], "converged": reading["converged"], "wall_s": wall,
        "delta_X": (x1 - x0) if x0 is not None and x1 is not None else None,
        "expected": expected_at(n, reading, v_oracle) if accepted else None,
        "kicked": kicked is not None, "attempts": attempts, "wait": wait, "column_run": column,
        "before": brief(before), "reading_before_kick": first, "kick": kicked, "reading": reading,
    }
    if not accepted:
        step["negative"] = f"NumberOfSegments = {n} was not accepted by either route (the attempts say how); the case reads {plain(reading['segments'])}"
    rec("A.segments", **step)
    return step


def reading_row(step):
    """One line of the summary's table of Part A."""
    row = {k: step.get(k) for k in ("phase", "requested", "accepted", "already_at_request", "route", "segments", "V_m3", "conversion", "T_effluent_C", "column", "recycles",
                                    "converged", "wall_s", "delta_X", "kicked", "expected")}
    row["toluene_to_reactor_kmol_h"] = step["reading"].get("toluene_to_reactor_kmol_h")
    row["recycle_iterations"] = brief(step["reading"])["recycle_iterations"]
    row["unknown"] = step["reading"].get("unknown")
    return row


def return_check(reading, record, tolerance, setting, v_opened, moved_away):
    """Back at 20 segments and the oracle volume the conversion must lie within the acceptance tolerance of the
    oracle record. pass is None when the count never read anything but 20 (there was no return to test)."""
    x, seg, v = fl(reading.get("conversion")), fl(reading.get("segments")), fl(reading.get("V_m3"))
    band = record["band"][setting or "tightened"]
    out = {
        "pass": None, "X": x, "X_record": record["X"], "abs_diff": None if x is None else abs(x - record["X"]), "tolerance": tolerance,
        "tolerance_from": f"probe11_cs4_oracle.json, acceptance_tolerance.{setting or 'tightened'}.spread (the repeatability at the oracle's inputs)",
        "inside_recorded_band": None if x is None else band[0] <= x <= band[1], "recorded_band": band, "sensitivity_setting_read": setting,
        "segments": seg, "V_m3": v, "V_as_opened_m3": v_opened, "T_effluent_C": reading.get("T_effluent_C"), "T_effluent_record_C": record["T_effluent_C"],
        "converged": reading.get("converged"), "moved_away": moved_away,
        "criteria": "20 segments read back, the volume as opened, T-101 and both recycles converged, and |X - X_record| <= tolerance",
    }
    ok = (x is not None and out["abs_diff"] <= tolerance and seg == 20.0 and v is not None and abs(v - v_opened) <= 1e-6 * v_opened
          and reading.get("converged") is True)
    if moved_away:
        out["pass"] = ok
    else:
        out["note"] = "the segment count never read anything but 20, so there was no return to test"
    return out


def part_a(hysys, record, summary):
    out = summary["part_A"]
    out["status"] = "started"
    path = work_copy("A")
    case = open_case(hysys, path, "work copy A: the segment count of R-101")
    try:
        comps = names(case.BasisManager.FluidPackages.Item(0).Components)  # probe 11, phase_b
        fs = case.Flowsheet
        r101 = fs.Operations.Item(REACTOR)
        ref = reactor_reading(case, comps)
        setting = sensitivity_setting(ref["recycles"])
        tolerance = record["tolerance"][setting or "tightened"]
        x_ref = fl(ref["conversion"])
        raw = safe(lambda: r101.NumberOfSegments)
        reference = {
            "components": comps, "components_as_recorded": comps == record["components"],
            "can_solve": safe(lambda: bool(case.Solver.CanSolve)),
            "segments_read_as": type(raw).__name__ if not isinstance(raw, dict) else raw,
            "tubes": safe(lambda: num(r101.NumberOfTubes)), "dP_kPa": safe(lambda: num(r101.PressureDropValue)),
            # the PFR settings probe 10 read on a fresh reactor (its "defaults": 1, 20, 1, 0, 0, 5, 0, 1e-06), here as R-101 has them
            "reactor_settings": {m: safe(lambda m=m: plain(getattr(r101, m))) for m in PFR_SETTINGS},
            "sensitivity_setting": setting, "tolerance": tolerance,
            "X_record": record["X"], "V_record_m3": record["V_m3"], "T_effluent_record_C": record["T_effluent_C"],
            "X_minus_record": None if x_ref is None else x_ref - record["X"],
            "segments_expected": 20, "expected": {"X": EXPECTED_X["recycles closed"][20], "source": EXPECTED_SOURCE},
        }
        rec("A.reference", segments=ref["segments"], conversion=ref["conversion"], T_effluent_C=ref["T_effluent_C"], V_m3=ref["V_m3"], converged=ref["converged"],
            **reference, reading=ref)
        out["reference"] = {**reference, "reading": brief(ref)}
        out["readings"].append({"phase": "as saved (no write, no solve)", "requested": None, "accepted": None, "already_at_request": None, "route": None, "segments": ref["segments"], "V_m3": ref["V_m3"],
                                "conversion": ref["conversion"], "T_effluent_C": ref["T_effluent_C"], "column": ref["column"], "recycles": brief(ref)["recycles"],
                                "converged": ref["converged"], "wall_s": None, "delta_X": None, "kicked": False,
                                "expected": {"X_recycles_closed": EXPECTED_X["recycles closed"][20], "X_fixed_reactor_feed": EXPECTED_X["fixed reactor feed"][20], "source": EXPECTED_SOURCE},
                                "toluene_to_reactor_kmol_h": ref["toluene_to_reactor_kmol_h"], "recycle_iterations": brief(ref)["recycle_iterations"], "unknown": ref["unknown"]})
        l0, v0 = fl(ref["L_m"]), fl(ref["V_m3"])
        if x_ref is None or l0 is None or v0 is None or fl(ref["segments"]) is None:
            raise RuntimeError("work copy A does not read as a solved case (conversion, tube length, volume or segment count unknown)")

        # 1. 40, then 80, then 20 again, at the oracle volume
        steps = []
        for n in SEGMENTS:
            step = segments_step(case, comps, n, tolerance, v0, "sequence at the oracle volume")
            steps.append(step)
            out["readings"].append(reading_row(step))
            write_summary(summary)
        # moved: after some step the count read something other than 20 (an accepted 40 or 80, or a value HYSYS chose)
        moved = any((s["accepted"] and s["requested"] != 20) or fl(s["segments"]) not in (None, 20.0) for s in steps)
        out["write"] = {"member": "NumberOfSegments",
                        "accepted": {str(s["requested"]): (None if s["already_at_request"] else s["accepted"]) for s in steps},
                        "accepted_note": "None: the count already read the requested value before the write, so that write shows nothing",
                        "route": next((s["route"] for s in steps if s["accepted"] and s["requested"] != 20), None),
                        "attempts": {str(s["requested"]): [{k: a.get(k) for k in ("mode", "writes", "readback_held", "readback", "accepted")} for a in s["attempts"]] for s in steps}}
        out["return_check"] = return_check(steps[-1]["reading"], record, tolerance, setting, v0, moved)
        rec("A.return_check", **out["return_check"])
        write_summary(summary)

        # 2. the volume for 75 % at 40 and at 80 segments (probe 11's tune_volume and its closed-loop bracket)
        volumes = out["volume_for_75"]
        searched = False
        for n in TUNE_SEGMENTS:
            step = segments_step(case, comps, n, tolerance, v0, "before the volume search")
            out["readings"].append(reading_row(step))
            if not step["accepted"]:
                volumes[str(n)] = {"V75_m3": None, "skipped": f"NumberOfSegments = {n} was not accepted; the case reads {plain(step['segments'])}"}
                rec("A.volume", requested=n, **volumes[str(n)])
                continue
            searched = True
            started = time.perf_counter()
            hist = tune_volume(case, comps, r101, *V_BRACKET)
            final = reactor_reading(case, comps)
            x, errors = fl(final["conversion"]), [h["error"] for h in hist if "error" in h]
            met = x is not None and abs(x - X_TARGET) < TUNE_TOL and not errors
            # V75 is given only for a converged flowsheet (T-101, both recycles, no unknown stream): V_last_m3 keeps the volume either way
            volumes[str(n)] = {
                "V75_m3": final["V_m3"] if met and final["converged"] is True else None, "X": final["conversion"], "met_tune_tolerance": met, "tune_tolerance": TUNE_TOL,
                "V_last_m3": final["V_m3"], "L_m": final["L_m"], "segments": final["segments"], "T_effluent_C": final["T_effluent_C"], "converged": final["converged"],
                "solves": len([h for h in hist if "X" in h]), "wall_s": round(time.perf_counter() - started, 3), "errors": errors,
                "expected": {"V75_m3_if_the_error_falls_as_1_over_n": expected_v75(n), "plug_flow_limit_m3": V75_PLUG_FLOW, "at_20_segments_m3": V75_AT_20,
                             "source": EXPECTED_SOURCE + "; the 1/n value is derived in this script from those two"},
                "resolution_m3": tolerance / record["dX_dV_per_m3"],
            }
            rec("A.volume", requested=n, **volumes[str(n)], bracket=list(V_BRACKET), history=hist, reading=final)
            write_summary(summary)

        # 3. restore the oracle volume (the exact length read at the start), then 20 segments; the return reading.
        #    Also when no search ran and the count does not read 20 (a write that was not accepted can still have moved it)
        count_now = fl(safe(lambda: num(r101.NumberOfSegments)))
        if searched or count_now != 20.0:
            held = hold(case)
            try:
                back = try_assign(r101, "TubeLengthValue", l0)
            finally:
                wait = resolve(case, "the oracle volume restored")
            run = column_follow_up(case, "the oracle volume restored")
            restored = reactor_reading(case, comps)
            rec("A.volume_restored", L_written=l0, can_solve_held=held, **back, wait=wait, column_run=run, **brief(restored), reading=restored)
            step = segments_step(case, comps, 20, tolerance, v0, "restore")
            out["readings"].append(reading_row(step))
            out["final_return"] = return_check(step["reading"], record, tolerance, setting, v0, True)
        else:
            out["final_return"] = {"pass": None, "segments": count_now, "note": "no volume search ran and the count reads 20, so the state is the one of the return check above"}
        rec("A.final_return", **out["final_return"])
        out["status"] = "completed"
    finally:
        close_case(case, "work copy A")
        write_summary(summary)


# ------------------------------------------------------------------ Part B: T-101 at fewer stages
def column_duty(cf, name):
    """Probe 11's read (snapshot): the duty in cf.EnergyStreams first, then in cf.FeedStreams."""
    q = safe(lambda: num(cf.EnergyStreams.Item(name).HeatFlow.GetValue("kW")))
    return q if not isinstance(q, dict) else safe(lambda: num(cf.FeedStreams.Item(name).HeatFlow.GetValue("kW")))


def column_reading(case, comps):
    """What Part B logs at a stage count: the flags, the reflux ratio in probe 11's two definitions, the duties,
    purity and recovery (the specs' current values, and again from the streams), and the conversion."""
    fs = case.Flowsheet
    S, O = fs.MaterialStreams, fs.Operations
    cf = O.Item(COLUMN).ColumnFlowsheet
    tray = cf.Operations.Item("Main Tower")
    specs = cf.Specifications

    def current(name):
        return safe(lambda: plain(specs.Item(name).CurrentValue))

    def kmol_h(value):  # draw and flow specs read back in kgmole/s (probe 11, compare_turton)
        v = fl(value)
        return None if v is None else v * 3600.0

    def ratio(a, b):
        return a / b if a is not None and b is not None and b > 0 else None

    raw = {n: current(n) for n in REFLUX_SPECS}
    L, D, vent = kmol_h(raw["Reflux Rate"]), kmol_h(raw["Distillate Rate"]), kmol_h(raw["Ovhd Vap Rate"])
    streams = {n: safe(lambda n=n: stream_state(S.Item(n), comps)) for n in COLUMN_PRODUCTS + (COLUMN_FEED,)}

    def flow(name, comp=None):
        s = streams.get(name)
        if not isinstance(s, dict) or "error" in s:
            return None
        if comp is None:
            return fl(s.get("F_kgmole_h"))
        f = s.get("flows_kgmole_h")
        return fl(f.get(comp)) if isinstance(f, dict) else None

    D_s, vent_s = flow("Benzene Product"), flow("Drum Gas")
    out = {
        "trays": safe(lambda: plain(tray.NumberOfTrays)),
        "feed_stages": safe(lambda: names(tray.FeedStages)),
        "top_kPa": safe(lambda: num(tray.TopStagePressure.GetValue("kPa"))),
        "bottom_kPa": safe(lambda: num(tray.BottomStagePressure.GetValue("kPa"))),
        "column": safe(lambda: bool(cf.CfsConverged)),
        "iterations": safe(lambda: plain(cf.CurrentIteration)),
        "column_cap": safe(lambda: plain(cf.MaximumIterations)),
        "dof": safe(lambda: plain(cf.DegreesOfFreedom)),
        "active": safe(lambda: names(cf.ActiveSpecifications)),
        "specs": {n: {"current": current(n), "goal": safe(lambda n=n: plain(specs.Item(n).GoalValue))} for n in THREE_SPECS},
        "reflux": {
            "L_over_D": ratio(L, D), "L_over_D_plus_vent": ratio(L, None if D is None or vent is None else D + vent),
            "hysys_reflux_ratio": raw["Reflux Ratio"], "reflux_kmol_h": L, "distillate_kmol_h": D, "vent_kmol_h": vent,
            "distillate_stream_kmol_h": D_s, "vent_stream_kmol_h": vent_s, "L_over_D_stream_flows": ratio(L, D_s),
            "note": "probe 11's definitions (compare_turton): L, D and the vent are the current values of the inactive specs Reflux Rate, Distillate Rate "
                    "and Ovhd Vap Rate; HYSYS's own Reflux Ratio is L/(D + vent)",
        },
        "duties_kW": {n: column_duty(cf, n) for n in ("Q-Condenser", "Q-Reboiler")},
        "condenser_T_C": safe(lambda: num(cf.Operations.Item("Condenser").VesselTemperature.GetValue("C"))),
        "purity_from_streams": ratio(flow("Benzene Product", "Benzene"), D_s),
        "recovery_from_streams": ratio(flow("Benzene Product", "Benzene"), flow(COLUMN_FEED, "Benzene")),
        "column_feed": streams.get(COLUMN_FEED),
        "conversion": safe(lambda: conversion(case, comps)),
        "recycles": {n: safe(lambda n=n: recycle_state(fs, n)) for n in RCYS},
        "unknown": safe(lambda: unknown_streams(fs)),
        "products_known": safe(lambda: products_known(fs)),
    }
    out["purity"], out["recovery"] = out["specs"]["Benzene Purity"]["current"], out["specs"]["Benzene Recovery"]["current"]
    out["converged"] = all_converged(out["column"], out["recycles"], out["unknown"]) and out["products_known"] is True
    return out


def column_row(n, reading, record, extra=None):
    """One line of the summary's table of Part B, with Turton's values and the oracle's beside it."""
    row = {
        "N": n, "converged": reading["converged"], "column": reading["column"],
        "recycles": {k: (r.get("convergence") if isinstance(r, dict) else r) for k, r in reading["recycles"].items()},
        "L_over_D": reading["reflux"]["L_over_D"], "L_over_D_plus_vent": reading["reflux"]["L_over_D_plus_vent"], "hysys_reflux_ratio": reading["reflux"]["hysys_reflux_ratio"],
        "Q-Condenser_kW": reading["duties_kW"]["Q-Condenser"], "Q-Reboiler_kW": reading["duties_kW"]["Q-Reboiler"],
        "purity": reading["purity"], "recovery": reading["recovery"], "purity_from_streams": reading["purity_from_streams"], "recovery_from_streams": reading["recovery_from_streams"],
        "condenser_T_C": reading["condenser_T_C"], "conversion": reading["conversion"],
        "trays": reading["trays"], "feed_stages": reading["feed_stages"], "column_iterations": reading["iterations"], "active": reading["active"],
        "turton": record["turton"], "oracle_record_42": record["oracle_42"],
    }
    row.update(extra or {})
    return row


def recreate_feed(fs, col, cf, tray, e103, stage, t_feed, mode):
    """Probe 11's feed re-creation (phase A): DeleteFeedStream, AddFeedStream at the stage, E-103's ProductStream
    put back. On the completed case one more step is needed, the one probe 8 names (facts section 10, feed stage
    move): the 90 C that probe 11 specified on Column Feed (phase B) goes with the deleted stream, so it is
    written on the new one."""
    S = fs.MaterialStreams
    out = {"mode": mode, "stage": stage}
    out["delete_feed"] = safe(lambda: (tray.DeleteFeedStream(cf.FeedStreams.Item(COLUMN_FEED)), "ok")[1])
    # three reads of one fact. After a delete under the hold probe 8 read the first two as gone (the main-flowsheet
    # stream and the column's attached feed); the third is the lookup the delete itself uses
    out["stream_left_after_delete"] = safe(lambda: COLUMN_FEED in names(S))
    out["column_feed_left_after_delete"] = safe(lambda: COLUMN_FEED in names(col.AttachedFeeds))
    out["cf_feed_left_after_delete"] = safe(lambda: cf.FeedStreams.Item(COLUMN_FEED) is not None)  # an error here says: gone
    if out["stream_left_after_delete"] is True and out["column_feed_left_after_delete"] is True and out["cf_feed_left_after_delete"] is True:
        # Not in probe 11, which made both calls whatever the first did. When all three reads say the feed is still
        # there, the delete did not happen (it raised, or it was ignored), and an AddFeedStream would put a second
        # feed of the same name beside the first: a state no probe has seen. The feed is left as it stands.
        out["add_feed"] = "not attempted: Column Feed is still there by all three reads, so the delete did not happen"
        out["error"] = "the feed was not re-created"
        out["feed_stages_read_at_once"] = safe(lambda: names(tray.FeedStages))
        return out
    out["add_feed"] = safe(lambda: (tray.AddFeedStream(COLUMN_FEED, stage, False), "ok")[1])
    feeds = safe(lambda: names(col.AttachedFeeds))
    main = safe(lambda: names(S))
    out["column_feeds"] = feeds
    # probe 8's guard: the re-created stream is looked up by name (probe 11 found it under the same name)
    new = None
    if isinstance(main, list) and COLUMN_FEED in main:
        new = COLUMN_FEED
    elif isinstance(feeds, list):
        new = next((f for f in feeds if f.startswith(COLUMN_FEED)), None)
    out["new_feed"] = new
    stream = safe(lambda: S.Item(new)) if new else {"error": "no re-created feed stream found"}
    if isinstance(stream, dict):
        out["error"] = stream["error"]
    else:
        out["E-103 product"] = try_assign(e103, "ProductStream", stream)
        out["T"] = safe(lambda: (stream.Temperature.SetValue(t_feed, "C"), "ok")[1])
        out["T_readback"] = safe(lambda: num(stream.Temperature.GetValue("C")))
    out["feed_stages_read_at_once"] = safe(lambda: names(tray.FeedStages))
    return out


def keep_specs(cf, goals_opened):
    """The oracle's three active specifications after a resize: read the active set and the goals; re-activate the
    three (probe 11, with_third) only if the set changed; write a goal again only if it reads as another number."""
    specs = cf.Specifications
    out = {"active": safe(lambda: names(cf.ActiveSpecifications)), "goals": {n: safe(lambda n=n: plain(specs.Item(n).GoalValue)) for n in THREE_SPECS}}
    if not (isinstance(out["active"], list) and set(out["active"]) == set(THREE_SPECS)):
        every = safe(lambda: names(specs))
        out["reactivated"] = {n: safe(lambda n=n: (setattr(specs.Item(n), "IsActive", n in THREE_SPECS), "ok")[1]) for n in every} if isinstance(every, list) else every
        out["active_after"] = safe(lambda: names(cf.ActiveSpecifications))
    rewritten = {}
    for n in THREE_SPECS:
        g, g0 = fl(out["goals"][n]), fl(goals_opened.get(n))
        if g is None or g0 is None or abs(g - g0) <= 1e-9:
            continue
        if n == "Condenser Temperature":  # with units: Goal.SetValue (probe 11, phase C)
            rewritten[n] = safe(lambda n=n, g0=g0: (specs.Item(n).Goal.SetValue(g0, "C"), "ok")[1])
        else:  # dimensionless: GoalValue (probe 11)
            rewritten[n] = safe(lambda n=n, g0=g0: (setattr(specs.Item(n), "GoalValue", g0), "ok")[1])
    if rewritten:
        out["goals_rewritten"] = rewritten
        out["goals_after"] = {n: safe(lambda n=n: plain(specs.Item(n).GoalValue)) for n in THREE_SPECS}
    return out


def write_pressures(tray, p_top, p_bottom):
    """Both stage pressures of T-101 written again as they read on opening, each with its read-back (a resize can
    erase one: probe 12)."""
    out = {}
    for key, member, value in (("top", "TopStagePressure", p_top), ("bottom", "BottomStagePressure", p_bottom)):
        out[key] = safe(lambda member=member, value=value: (getattr(tray, member).SetValue(value, "kPa"), "ok")[1]) if value is not None else "not written: unknown as opened"
        out[key + "_readback"] = safe(lambda member=member: num(getattr(tray, member).GetValue("kPa")))
    return out


def as_resized_reading(case, comps, n, tray, cf, p_top, p_bottom, goals_opened, record):
    """T-101 as the resize left it, the feed not yet touched: probe 12's point after a resize (both stage pressures
    written again under the hold, the release, then cf.Run() if the column is unconverged or its products read
    unknown), with the three specs checked. W17 does not ask for this reading. It is taken because it does not
    depend on the feed re-creation, which probes 8 and 11 made on smaller cases and no probe on a completed,
    converged one: if the re-creation fails, the stage count still has a reading, at the stage the resize chose.
    Logs B.as_resized and returns what the row of this stage count keeps of it."""
    t = time.perf_counter()
    held = hold(case)
    try:
        pressures = write_pressures(tray, p_top, p_bottom)
        kept = keep_specs(cf, goals_opened)
    finally:
        release = resolve(case, f"T-101 at {n} stages, as resized")
    run = column_follow_up(case, f"T-101 at {n} stages, as resized", check_products=True)
    seconds = round(time.perf_counter() - t, 3)
    reading = column_reading(case, comps)
    out = {k: v for k, v in column_row(n, reading, record).items() if k in AS_RESIZED_KEYS}
    out.update(seconds=seconds, column_run=run is not None)
    rec("B.as_resized", N=n, can_solve_held=held, pressures=pressures, specs=kept, release=release, column_run_detail=run, **out, reading=reading)
    return out


def stage_count_run(hysys, n, record, summary, first):
    """T-101 at n stages, from the saved state on a fresh copy. The reading at 42 is taken first on every copy: the
    first one is the reference reading (first is None), the others must repeat it."""
    out = summary["part_B"]
    stage = round(ORACLE_FEED_STAGE * n / ORACLE_STAGES)
    target = [f"{stage}__Main Tower"]  # the name FeedStages gave in probe 11 ("20__Main Tower")
    path = work_copy(f"B{n}")
    case = open_case(hysys, path, f"work copy B{n}: T-101 at {n} stages")
    cf, cap = None, {}
    try:
        solver = case.Solver
        comps = names(case.BasisManager.FluidPackages.Item(0).Components)  # probe 11, phase_b
        fs = case.Flowsheet
        S, O = fs.MaterialStreams, fs.Operations
        col = O.Item(COLUMN)
        cf = col.ColumnFlowsheet
        tray = cf.Operations.Item("Main Tower")
        e103 = O.Item(FEED_HEATER)

        # the reading at 42 stages, as saved (no write, no solve)
        ref = column_reading(case, comps)
        ref_row = column_row(ORACLE_STAGES, ref, record, {"copy": os.path.basename(path), "as_saved": True, "wall_s": None})
        same = None if first is None else {k: ref_row.get(k) == first.get(k) for k in ("L_over_D", "L_over_D_plus_vent", "Q-Condenser_kW", "Q-Reboiler_kW", "purity", "recovery", "conversion")}
        rec("B.reference", **ref_row, repeats_first_reference=same, structure_as_recorded=(ref["trays"] == record["trays"] and ref["feed_stages"] == record["feed_stages"]), reading=ref)
        if first is None:
            out["rows"].append(ref_row)
        else:
            out["reference_repeats"].append({"copy": os.path.basename(path), "same": same})
        write_summary(summary)
        goals_opened = {k: v["goal"] for k, v in ref["specs"].items()}
        p_top, p_bottom = fl(ref["top_kPa"]), fl(ref["bottom_kPa"])
        feed_opened = ref["column_feed"] if isinstance(ref["column_feed"], dict) else {}
        t_feed = fl(feed_opened.get("T_C"))
        if t_feed is None:
            t_feed = record["column_feed_T_C"]
        # UNVERIFIED MEMBER (read): RealVariable.State on a stream variable. Probe 10 (T2) read State on the PFR's
        # variables (1 specified, 0 calculated). Logged only: it shows whether the temperature is the stream's own
        # specification; nothing below depends on it, and safe() makes a failure a logged value.
        feed_states = {m: safe(lambda m=m: plain(getattr(S.Item(COLUMN_FEED), m).State)) for m in ("Temperature", "Pressure", "MolarFlow")}

        # the column's iteration cap for these runs (probe 11, phase E: read 10,000, written 1000, restored)
        cap = {"read": safe(lambda: plain(cf.MaximumIterations))}
        cap["write"] = try_assign(cf, "MaximumIterations", COLUMN_CAP)
        rec("B.cap", N=n, **cap, goals_opened=goals_opened,
            goals_as_probe11_set=all(fl(goals_opened.get(k)) is not None and abs(fl(goals_opened[k]) - v) <= 1e-9 for k, v in SPEC_GOALS.items()),
            top_kPa=p_top, bottom_kPa=p_bottom, column_feed_T_C=t_feed, column_feed_states=feed_states)

        # 1. the resize, with the solver running (under the hold HYSYS ignores it: probe 11)
        started = time.perf_counter()
        solver.CanSolve = True
        resize = {"N": n, "can_solve": safe(lambda: bool(solver.CanSolve)), "trays_before": ref["trays"], "feed_before": ref["feed_stages"]}
        t = time.perf_counter()
        resize.update(try_assign(tray, "NumberOfTrays", n))
        resize["call_s"] = round(time.perf_counter() - t, 3)
        resize["idle_s"] = wait_idle(solver)
        resize.update(feed_after_resize=safe(lambda: names(tray.FeedStages)), top_kPa_after=safe(lambda: num(tray.TopStagePressure.GetValue("kPa"))),
                      bottom_kPa_after=safe(lambda: num(tray.BottomStagePressure.GetValue("kPa"))), column_flag_after=safe(lambda: bool(cf.CfsConverged)),
                      products_known_after=safe(lambda: products_known(fs)), column_cap_after=safe(lambda: plain(cf.MaximumIterations)))
        if fl(resize["column_cap_after"]) != float(COLUMN_CAP):
            resize["cap_written_again"] = try_assign(cf, "MaximumIterations", COLUMN_CAP)
        resized = fl(resize["readback"]) == float(n)
        rec("B.resize", **resize, accepted=resized)
        if not resized:
            row = {"N": n, "converged": False, "negative": f"NumberOfTrays = {n} did not read back (the case reads {resize['readback']}); this stage count was not run",
                   "copy": os.path.basename(path)}
            out["rows"].append(row)
            rec("B.stages", **row)
            return

        # 2. first as the resize left the column, the feed not yet touched (as_resized_reading). This reading is an
        #    extra: if it fails, the failure is logged and the stage count goes on with step 3
        try:
            as_resized = as_resized_reading(case, comps, n, tray, cf, p_top, p_bottom, goals_opened, record)
        except Exception:
            APP["errors"] += 1  # the exit code says an exception happened; the stage count itself still runs
            as_resized = {"error": traceback.format_exc()[-1500:]}
            rec("B.as_resized", N=n, error=as_resized["error"])

        # 3. under the hold (probe 8 moved a feed so): the feed re-created at the stage in proportion, the stage
        #    pressures written again (a resize can erase one: probe 12), the three specs checked; then the release
        held = hold(case)
        try:
            t = time.perf_counter()
            feed = [recreate_feed(fs, col, cf, tray, e103, stage, t_feed, "solver held (as probe 8 moved a feed)")]
            pressures = write_pressures(tray, p_top, p_bottom)
            kept = keep_specs(cf, goals_opened)
            dof = safe(lambda: plain(cf.DegreesOfFreedom))
            feed_s = round(time.perf_counter() - t, 3)
        finally:
            release = resolve(case, f"T-101 at {n} stages")
        stages_now, again = safe(lambda: names(tray.FeedStages)), None
        # the same calls with the solver running, as probe 11 made them; only when FeedStages was read and is not the target
        if isinstance(stages_now, list) and stages_now != target:
            t = time.perf_counter()
            feed.append(recreate_feed(fs, col, cf, tray, e103, stage, t_feed, "solver running (as probe 11 made the calls)"))
            again = resolve(case, f"T-101 at {n} stages, the feed re-created with the solver running")
            feed_s = round(feed_s + time.perf_counter() - t, 3)
            stages_now = safe(lambda: names(tray.FeedStages))
        rec("B.feed", N=n, stage=stage, can_solve_held=held, feed_stages=stages_now, at_target=stages_now == target, attempts=feed, pressures=pressures, specs=kept, dof=dof,
            seconds=feed_s, release=release, release_again=again)

        # 4. as E1 runs a point: after the release, cf.Run() only if the column is not converged or its products are unknown
        run = column_follow_up(case, f"T-101 at {n} stages", check_products=True)
        # not part of E1's sequence, and logged as such: when the column now stands converged with known products but a
        # recycle does not read Converged, one more hold and release gives the flowsheet another pass
        second = None
        flags = {k: safe(lambda k=k: plain(fs.Operations.Item(k).RecycleConvergence)) for k in RCYS}
        if safe(lambda: bool(cf.CfsConverged)) is True and safe(lambda: products_known(fs)) is True and any(v != 1 for v in flags.values()):
            held_again = hold(case)
            second = resolve(case, f"T-101 at {n} stages, second release")
            second.update(can_solve_held=held_again, recycles_before=flags, recycles_after={k: safe(lambda k=k: plain(fs.Operations.Item(k).RecycleConvergence)) for k in RCYS})
        wall = round(time.perf_counter() - started, 3)
        reading = column_reading(case, comps)
        specs_kept = (isinstance(reading["active"], list) and set(reading["active"]) == set(THREE_SPECS)
                      and all(fl(reading["specs"][k]["goal"]) is not None and fl(goals_opened.get(k)) is not None
                              and abs(fl(reading["specs"][k]["goal"]) - fl(goals_opened[k])) <= 1e-9 for k in THREE_SPECS))
        row = column_row(n, reading, record, {
            "copy": os.path.basename(path), "feed_stage_target": stage, "feed_at_target": reading["feed_stages"] == target, "specs_kept": specs_kept,
            "wall_s": wall, "resize_call_s": resize["call_s"], "as_resized_s": as_resized.get("seconds"), "feed_s": feed_s,
            "release_s": round(release["total_s"] + (again["total_s"] if again else 0.0), 3),
            "column_run_s": None if run is None else run["s"], "column_run": run is not None, "second_release": second is not None, "column_cap": reading["column_cap"],
            "wall_note": "wall_s runs from the NumberOfTrays write to the last release and holds the as-resized reading of step 2 (as_resized_s)",
            "as_resized": as_resized})
        rec("B.stages", **row, release=release, column_run_detail=run, second_release_detail=second, reading=reading)
        out["rows"].append(row)
    finally:
        if cf is not None and fl(cap.get("read")) is not None:  # the cap restored, although the copy is closed without saving
            rec("B.cap_restored", N=n, **try_assign(cf, "MaximumIterations", cap["read"]))
        close_case(case, f"work copy B{n}")
        write_summary(summary)


def part_b(hysys, record, summary):
    out = summary["part_B"]
    out["status"] = "started"
    errors = 0
    for n in STAGES:
        # the reference row, once one copy has given it (read from the table, so that a stage count that fails after
        # its reference reading does not make the next copy add a second row at 42)
        first = next((r for r in out["rows"] if r.get("as_saved")), None)
        try:
            stage_count_run(hysys, n, record, summary, first)
        except Exception:  # logged with its traceback; the probe goes on with the next stage count
            errors += 1
            APP["errors"] += 1
            tb = traceback.format_exc()
            rec("B.error", N=n, traceback=tb[-2500:])
            out["rows"].append({"N": n, "converged": False, "error": tb[-1500:]})
        write_summary(summary)
    out["status"] = "completed" if errors == 0 else f"completed with {errors} error(s)"


# ------------------------------------------------------------------ main
def new_summary(record):
    return {
        "probe": "P13", "stamp": STAMP, "item": "W17 of docs/optimization/PROPOSED_CHANGES_v0.8.md", "script": "tools/hysys_probes/hysys_cs4_segments_stages.py",
        "script_sha256": APP.get("script_sha256"), "log": os.path.basename(LOG_PATH),
        "oracle": {"case": os.path.basename(ORACLE), "record": os.path.basename(ORACLE_JSON), "record_stamp": record["stamp"], "sha256_before": APP["sha_before"],
                   "sha256_after": None, "unchanged": None, "opened_by_this_probe": False, "saved_by_this_probe": False},
        "work_copies": [],
        "expected_values": {"note": "never asserted", "source": EXPECTED_SOURCE, "conversion_at_the_oracle_volume": {k: {str(n): x for n, x in v.items()} for k, v in EXPECTED_X.items()},
                            "volume_for_75_m3": {"20": V75_AT_20, "plug_flow_limit": V75_PLUG_FLOW, "40_if_the_error_falls_as_1_over_n": expected_v75(40),
                                                 "80_if_the_error_falls_as_1_over_n": expected_v75(80)}},
        "part_A": {"status": "not run", "what": "R-101: NumberOfSegments 20 (as saved), 40, 80, 20 again at the oracle volume; the volume for 75 % at 40 and 80; restore",
                   "reference": None, "write": None, "readings": [], "return_check": None,
                   "volume_for_75": {"20": {"V75_m3": record["V_m3"], "source": "the oracle record (probe 11)"}}, "final_return": None},
        "part_B": {"status": "not run", "what": "T-101 at 42 (as saved), 29, 27 and 25 stages with the oracle's three specifications; each stage count from the saved state on a fresh copy",
                   "feed_stage_rule": "round(20 * N / 42)", "column_cap": COLUMN_CAP, "turton": record["turton"], "oracle_record_42": record["oracle_42"], "rows": [],
                   "rows_note": "a row is the reading after the feed was re-created at the target stage; its as_resized is the reading taken before that, "
                                "with the feed where the resize left it (not asked for by W17: kept in case the re-creation fails)",
                   "reference_repeats": []},
    }


def digest(summary):
    """The short form of the summary, for the log's summary record."""
    a, b = summary["part_A"], summary["part_B"]
    return {
        "A": {"status": a["status"], "write": None if a["write"] is None else {"accepted": a["write"]["accepted"], "route": a["write"]["route"]},
              "readings": [{k: r.get(k) for k in ("phase", "requested", "accepted", "segments", "V_m3", "conversion", "T_effluent_C", "converged", "wall_s")} for r in a["readings"]],
              "return_check": None if a["return_check"] is None else {k: a["return_check"].get(k) for k in ("pass", "X", "X_record", "abs_diff", "tolerance")},
              "volume_for_75_m3": {k: v.get("V75_m3") for k, v in a["volume_for_75"].items()},
              "final_return": None if a["final_return"] is None else {k: a["final_return"].get(k) for k in ("pass", "X", "abs_diff", "tolerance")}},
        "B": {"status": b["status"], "turton": b["turton"],
              "rows": [{**{k: r.get(k) for k in ("N", "converged", "wall_s", "L_over_D", "L_over_D_plus_vent", "Q-Condenser_kW", "Q-Reboiler_kW", "purity", "recovery", "conversion",
                                                  "feed_stages", "negative")},
                        "as_resized": None if not isinstance(r.get("as_resized"), dict) else {k: r["as_resized"].get(k) for k in ("converged", "feed_stages", "L_over_D", "L_over_D_plus_vent",
                                                                                                                                  "Q-Condenser_kW", "Q-Reboiler_kW")}}
                       for r in b["rows"]]},
    }


def main():
    os.makedirs(RESULTS, exist_ok=True)
    APP["script_sha256"] = safe(lambda: sha256_of(os.path.abspath(__file__)))  # which version of this file wrote the log
    rec("start", probe="P13", visible=VISIBLE, watchdog_s=WATCHDOG_SECONDS, oracle=ORACLE, record=ORACLE_JSON, python=sys.version.split()[0], stdout_note=STDOUT_NOTE,
        script_sha256=APP["script_sha256"])
    before = hysys_pids()
    ended = ended_listed(before) if before else set()
    if before is None or before - ended:
        rec("refused", reason="an AspenHysys.exe is running (or tasklist failed); close HYSYS and run again. An entry that tasklist still lists for a process that has ended "
                              "(no thread) is not counted; an entry whose thread count cannot be read is counted as running",
            pids=sorted(before or []), ended=sorted(ended), thread_counts=APP.get("thread_counts"), listed=APP.get("tasklist_rows"),
            tasklist_error=APP.get("tasklist_error"), threads_error=APP.get("threads_error"))
        return 4
    APP["ended_before"] = set(ended)
    if ended:
        rec("ended_listed", pids=sorted(ended), thread_counts=APP.get("thread_counts"), listed=APP.get("tasklist_rows"),
            note="tasklist lists these AspenHysys.exe entries, but they have no thread: processes that ended earlier and whose entries Windows still keeps. "
                 "They are not running, are not touched, and stay in the set that the new process is told apart from")
    missing = [p for p in (ORACLE, ORACLE_JSON) if not os.path.isfile(p)]
    if missing:
        rec("refused", reason="the oracle of probe 11 or its record is missing", missing=missing)
        return 5
    try:
        record = load_record()
    except (OSError, ValueError, KeyError, TypeError, IndexError) as error:
        rec("refused", reason="the oracle record cannot be read as probe 11 wrote it", error=f"{type(error).__name__}: {err(error)}")
        return 5
    try:
        APP["sha_before"] = sha256_of(ORACLE)
    except OSError as error:
        rec("refused", reason="the oracle of probe 11 cannot be read", error=f"{type(error).__name__}: {err(error)}")
        return 5
    rec("oracle", path=ORACLE, sha256=APP["sha_before"], size=os.path.getsize(ORACLE), record_stamp=record["stamp"], X_record=record["X"], V_record_m3=record["V_m3"],
        tolerance=record["tolerance"], turton=record["turton"])
    summary = new_summary(record)
    APP["before"] = set(before)  # for the watchdog: what was listed before this probe started anything (nothing)
    threading.Thread(target=watchdog, daemon=True).start()
    from win32com.client import DispatchEx

    try:
        started = time.time()
        try:
            hysys = DispatchEx("HYSYS.Application")
        except BaseException as error:
            # Not in probe 11: DispatchEx can raise after it has started AspenHysys.exe (the server did not register
            # in time, or Ctrl+C during the start). There is then no object to Quit, so the process is recorded by
            # PID under the same rule as below (exactly one new process), and shutdown() ends it.
            new = (hysys_pids() or set()) - before
            APP["pids"] = new if len(new) == 1 else set()
            rec("dispatch.failed", error=f"{type(error).__name__}: {err(error)}", pids=sorted(new), recorded=sorted(APP["pids"]), tasklist_error=APP.get("tasklist_error"))
            raise
        APP["hysys"] = hysys
        new = set()
        for _ in range(5):
            new = (hysys_pids() or set()) - before
            if new:
                break
            time.sleep(2)
        APP["pids"] = new if len(new) == 1 else set()  # kill by PID only when exactly one new process appeared (probe 10)
        hysys.Visible = VISIBLE  # as probe 11 writes it; its get is not a verified member, so it is not read back
        rec("dispatch", seconds=round(time.time() - started, 1), pids=sorted(new), build=safe(lambda: str(hysys.ProgramBuild)))
        for name, part in (("A", part_a), ("B", part_b)):
            try:
                part(hysys, record, summary)
            except Exception:  # logged with its traceback; the other part still runs, on its own fresh copy
                APP["errors"] += 1
                tb = traceback.format_exc()
                rec(f"{name}.error", traceback=tb[-2500:])
                summary[f"part_{name}"].update(status="error", error=tb[-1500:])
            write_summary(summary)
    finally:
        try:
            rec("summary", **digest(summary))
        finally:
            shutdown()
            changed = oracle_after("after HYSYS has gone")
            copies_after()
            summary["oracle"].update(sha256_after=APP.get("sha_after"), unchanged=not changed)
            summary["work_copies"] = [{"file": os.path.basename(c["path"]), "tag": c["tag"], "identical_after_copy": c["identical_after_copy"],
                                       "identical_at_end": c.get("identical_at_end")} for c in APP["copies"]]
            write_summary(summary)
    return 6 if APP["oracle_changed"] else (1 if APP["errors"] else 0)


HELP = """\
HYSYS COM probe 13 (item W17 of docs/optimization/PROPOSED_CHANGES_v0.8.md), on copies of the cs4 oracle of probe 11:
  A  R-101: NumberOfSegments 20 (as saved), 40, 80, 20 again; the volume for 75 % conversion at 40 and at 80
  B  T-101: 42 stages (as saved), then 29, 27 and 25, with the oracle's three specifications; each stage count is
     read twice, as the resize left the feed and after the feed was re-created at stage round(20 N / 42)

How to run it. Close every Aspen HYSYS window first (the probe refuses to start while an AspenHysys.exe runs).
Check with  tasklist /FI "IMAGENAME eq AspenHysys.exe" : an entry of a process that has ended (no thread, about
32 K of memory) is not counted; the log names it in the record ended_listed. Such an entry cannot be closed or
killed and goes when you sign out of Windows or restart it.
Then, from the root of the fork and with the fork's virtual environment, start it with stdout redirected to
results\\probe13_<stamp>_stdout.txt. --stamp gives that file and the log the same stamp:

  cmd.exe
    set STAMP=20261127_093000
    .venv\\Scripts\\python.exe tools\\hysys_probes\\hysys_cs4_segments_stages.py --stamp %STAMP% > tools\\hysys_probes\\results\\probe13_%STAMP%_stdout.txt

  Git Bash
    stamp=$(date +%Y%m%d_%H%M%S)
    .venv/Scripts/python.exe tools/hysys_probes/hysys_cs4_segments_stages.py --stamp $stamp > tools/hysys_probes/results/probe13_${stamp}_stdout.txt

  Windows PowerShell (its own > re-encodes the output, so the redirection is left to cmd.exe)
    $stamp = Get-Date -Format yyyyMMdd_HHmmss
    cmd /c ".venv\\Scripts\\python.exe tools\\hysys_probes\\hysys_cs4_segments_stages.py --stamp $stamp > tools\\hysys_probes\\results\\probe13_${stamp}_stdout.txt"

The probe takes a few minutes: HYSYS starts (16 to 77 s), four copies are opened, thirty to forty solves run.
Stderr is not redirected: the two loud messages go there (the oracle file changed; an AspenHysys.exe is still
listed at the exit).
"""

EPILOG = """\
Environment (as in probe 11):
  PROBE_VISIBLE=1     show the HYSYS window (default: invisible)
  PROBE_WATCHDOG=<s>  after this many seconds (default 3600) kill the HYSYS process the probe started; exit code 3

Files, all in tools\\hysys_probes\\results:
  read     probe11_cs4_oracle.hsc   copied and hashed only: never opened, never saved (sha256 before and after)
           probe11_cs4_oracle.json  the oracle's readings, the acceptance tolerance, Turton's column values
  written  probe13_<stamp>.jsonl             one record per step
           probe13_cs4_segments_stages.json  the readings in one structure, the expected values, the return check
           probe13_work_<tag>_<stamp>.hsc    the copies HYSYS opens (A, B29, B27, B25); git-ignored (*.hsc);
                                             they are never saved and can be deleted after the run

Exit codes: 0 the probe ran to its end (a refused write, an unconverged stage count and a failed return check
are logged results: read them in the summary record); 1 an exception stopped the probe, one of its parts, one
stage count or the as-resized reading of one (the traceback is in the log; the rest still ran); 2 bad arguments;
3 watchdog; 4 an AspenHysys.exe was already running (an ended entry with no thread is not counted), or tasklist failed; 5 the oracle or its record is missing or
unreadable; 6 the oracle file changed (its sha256 differs after the run).
The exit record of the log says whether an AspenHysys.exe is still listed (still_listed): only the process the
probe recorded as its own is killed.
"""


def stamp_type(text):
    try:
        datetime.strptime(text, "%Y%m%d_%H%M%S")
    except ValueError:
        raise argparse.ArgumentTypeError(f"{text!r} is not a stamp of the form YYYYMMDD_HHMMSS") from None
    return text


def parse_args(argv=None):
    """--help ends here, before any file is written. --stamp replaces the stamp taken at start-up."""
    global STAMP, LOG_PATH
    parser = argparse.ArgumentParser(prog="hysys_cs4_segments_stages.py", description=HELP, epilog=EPILOG, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--stamp", type=stamp_type, metavar="YYYYMMDD_HHMMSS",
                        help="the stamp in the names of the log and of the work copies (default: the time of start-up); "
                             "name the stdout file with the same stamp")
    args = parser.parse_args(argv)
    if args.stamp:
        STAMP = args.stamp
        LOG_PATH = os.path.join(RESULTS, f"probe13_{STAMP}.jsonl")
    if os.path.exists(LOG_PATH):
        parser.error(f"a log with this stamp exists already: {LOG_PATH}")
    return args


if __name__ == "__main__":
    parse_args()
    try:
        code = main()
    except BaseException:  # KeyboardInterrupt too: HYSYS must not be left running (probe 11)
        rec("fatal", traceback=traceback.format_exc()[-2500:])
        shutdown()
        code = 1
    if not APP["after_checked"]:
        oracle_after("end")
    if APP["oracle_changed"]:
        code = 6
    rec("done", exit_code=code, log=LOG_PATH, summary=SUMMARY_PATH)
    if code != 0:  # stdout goes to a file: one line for the console
        why = {1: "an exception was logged", 4: "not started: an AspenHysys.exe is listed (an ended one counts), or tasklist failed",
               5: "not started: the oracle or its record is missing or unreadable", 6: "THE ORACLE FILE CHANGED"}.get(code, "")
        print(f"PROBE 13 ended with exit code {code} ({why}): see {LOG_PATH}", file=sys.stderr, flush=True)
    sys.exit(code)
