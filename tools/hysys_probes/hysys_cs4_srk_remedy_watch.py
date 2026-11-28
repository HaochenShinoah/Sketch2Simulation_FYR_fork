"""HYSYS COM probe 17 (P17): the remedy for run 1a's message box, probed: HDA Set off the package, SRK, HDA Set back.

Run 1b of docs/optimization/M1_RUN_PLAN.md (section 2.3). On 2026-11-27 probe 15 (hysys_cs4_srk_switch_watch.py, run
1a) wrote PropertyPackageName = "SRK" on the live package of the converged closed-loop cs4 case, and the write did not
return while a message box of HYSYS stood: "The attached reaction set (HDA Set) is not supported for the selected
property package; it will be detached." (facts file section 19). The orchestrator decided on 2026-11-28, under
Haochen's delegation of 2026-11-27 and for his confirmation, to probe a remedy before the oracle probe (P16) is
written: inside the basis change, remove HDA Set from the package's current reaction sets, switch to SRK, associate the
set again. This probe does that, then goes through the release and probe 14's sequence after it, and saves nothing.
Its purpose (the rule of two runs in a row that stop short): every step it reaches ends with a classified outcome, in
the summary's "outcomes" and the log's "outcome" records.

The steps, on a copy of the probe-11 oracle (results/probe17_work_main_<stamp>.hsc; the oracle itself is never opened):
  1  the copy opened and checked as probe 14's part 1 checked it (on a subset of its reads): a stop (exit 7) if it does
     not read as the oracle
  2  probe 15's caps under the hold (T-101 1000, the recycles 20), read back; one release (the baseline) and, when T-101
     then reads unconverged or its products unknown, one cf.Run() (E1's follow-up): a stop if a cap does not read back
     or the case is not converged after them. The caps hold to the end (nothing is saved)
  3  the remedy, inside one basis change with the solver held, each call in its own deadline block, logged before the
     next, with no retry of the same call:
       3.remove     HDA Set removed from pkg.ReactionPackage.ReactionSets: Remove("HDA Set"), and only if that raises a
                    COM error (not a wait), Remove(its position in Names); read back: the package's sets (HDA Set gone),
                    the case's sets (HDA Set still there), R-101's set
       3.switch     PropertyPackageName = "SRK", read back
       3.associate  HDA Set's AssociateFluidPackage(pkg), read back: the package's sets (HDA Set there), R-101's set
       3.r101_set   when R-101's set does not read HDA Set: written back once (probe 11's write), read back
       3.end_basis_change, then the reads after it (probe 14's), logged before the release
     A box, a COM error or a failed read-back in any of these is a stop (exit 7) or, when the call waits, a deadline
     (exit 8); then the release under the deadline of 330 s
  4  if the release returns: probe 14's part 2 after its release (the column run, up to two settle passes, the one
     stated retry of T-101 from its start-up specifications), under the same deadline of 330 s
The case is closed without saving.

How this run differs from probe 15's (run 1a): the remedy of step 3; every COM call of the steps under a deadline, the
open, the reads, the cap writes and the close included (probe 15's known limit L7), while the library's own calls keep
their own bounds (HysysSession's start timer around DispatchEx, the Visible write after it bounded only by the watchdog,
and Quit by its own watchdog); the monitor from just after HYSYS's start to the close (probe 15 started it after step 1);
a first window baseline after the open; the outcomes of every step in the summary, written as soon as known. Unchanged: the caps, the release under
330 s and the calls under 120 s (run 1a's run-plan values, section 2.2, not defaults of HysysSession), the monitor's
rule, the watchdog of 1200 s (twice this run's estimate of about 10 minutes at most), the records written as soon as
they are known (probe 15's amendment).

What is measured outside COM, by the monitor thread every 5 s from just after the start to the close (it never calls HYSYS): the CPU
seconds of the session's own AspenHysys.exe and whether it has exited, its working set, its top-level windows
(handle, class, title, visible) and, for a dialog of class #32770 or a window new since the baseline, its child
windows' texts; the CPU seconds of each sqlservr.exe. The step a deadline ended is classified from its own samples by
probe 15's rule: "solving" at 0.5 CPU s per s or more over the last 60 s; below 0.05, "waiting: a dialog (#32770)",
"waiting: a new window of another class" or "waiting: no new window"; else "unclear". If a box appears, the record
keeps whether it reads visible and its text. The classification is derived from the samples, not a HYSYS reading.

Exit codes: 0 the release after the remedy returned and step 4 ran (whatever the state); 7 a stop: a step's outcome is
not the one the next step needs (the summary's outcomes name it); 8 a deadline ended a step (deadline_step names it);
1 an exception, or the session's own HYSYS could not be ended; 2 bad arguments; 3 the run's watchdog; 4 the start
check refused; 5 an input is missing or unreadable; 6 the probe-11 oracle changed. The run meets its purpose when it
ends with 0, 7 or 8 and every step it reached has an outcome (the summary's "purpose_met").

COM members. The calls are probe 15's, with these additions: ReactionSets.Remove on a package's collection (the type
library's Remove(index); no probe has called it on this collection); AssociateFluidPackage of an existing set on a live
package (the registry's entry rests on new sets, P2 and P10); PFR ReactionSet written back on a live case (probe 11's
write, on its build). The helpers are probe 15's (amended), named where they are defined. Nothing is imported from
another probe.
  FIRST EXECUTION  ReactionSets.Remove on pkg.ReactionPackage.ReactionSets, by name and, if needed, by position
  FIRST EXECUTION  the switch to SRK with no reaction set attached to the live package of the converged closed loop
  FIRST EXECUTION  AssociateFluidPackage of HDA Set on the live SRK package, after the switch
  FIRST EXECUTION  R-101's ReactionSet read, and written back if needed, inside a basis change (probes 10 to 12 wrote a
                   reactor's set after EndBasisChange); the case's rpm.ReactionSets.Names
  FIRST EXECUTION  the release after the switch (probe 14's release did not return; probe 15's was never reached)
"""

from __future__ import annotations

import argparse
import ctypes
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
if REPO not in sys.path:  # the fork's package: HysysSession
    sys.path.insert(0, REPO)

RESULTS = os.path.join(HERE, "results")
STAMP = datetime.now().strftime("%Y%m%d_%H%M%S")
# a backstop, probe 14's 1200 s: the steps' own bounds can add up to more (start up to 300 s, open about 7 s, the
# baseline and the calls before the release 120 s each, the release and step 4 330 s each, each kill's wait 30 s, Quit up
# to 90 s), but they end that long only when two stalls come together
WATCHDOG_SECONDS = int(os.environ.get("PROBE_WATCHDOG", "1200"))
VISIBLE = os.environ.get("PROBE_VISIBLE", "0") == "1"
DEADLINE_S = float(os.environ.get("PROBE_DEADLINE", "330"))  # step 3's release and step 4 (the approved deadline)
CALL_DEADLINE_S = 120.0  # step 2's baseline and follow-up, and step 3's calls before the release (probe 11's warm re-solves
# of the closed loop at sensitivity 1 took 0.78 to 1.47 s, facts file section 13)
MONITOR_S = float(os.environ.get("PROBE_MONITOR_S", "5"))
TRAIL_S = 60.0  # the classification's window: the last 60 s of a step
START_WINDOW_S = 60.0  # the watchdog's fallback takes only a process that started this soon after the start began
FILETIME_EPOCH_S = 11644473600  # seconds from 1601-01-01 to 1970-01-01: a Windows FILETIME from time.time()
T0 = time.time()
SENTINEL = -32767.0
WORK_PREFIX = "probe17_work_"
APP: dict = {}
PATHS: dict = {}


def set_paths(results, stamp):
    """Every file this probe reads or writes, from the results folder and the stamp (the tests point it elsewhere)."""
    global RESULTS, STAMP
    RESULTS, STAMP = results, stamp
    PATHS.update(
        log=os.path.join(results, f"probe17_{stamp}.jsonl"),
        summary=os.path.join(results, f"probe17_{stamp}_summary.json"),
        oracle11=os.path.join(results, "probe11_cs4_oracle.hsc"),  # never opened, never saved: copied and hashed only
        oracle11_json=os.path.join(results, "probe11_cs4_oracle.json"),
    )


def reset_state():
    APP.clear()
    APP.update(sha11_before=None, sha11_after=None, oracle11_changed=False, after_checked=False, copies=[], errors=0, session=None, table=None,
               listed_before=frozenset(), summary=None, start_pending=False, start_filetime=None, write_lock=threading.Lock(), rec_lock=threading.Lock(),
               quit_failed=None, watchdog_fired=None, end_steps=False, summary_final=False, monitor=None, sampler=None, baseline_windows=None,
               step_deadlines={}, gone_at=None, labels=[])


set_paths(RESULTS, STAMP)
reset_state()

# ------------------------------------------------------------------ data (probe 14's names; the fork's build and probe 11)
REACTOR = "R-101 Reactor"
HEATED, QUENCH, EFFLUENT = "Heated Feed", "Quench Gas", "Reactor Effluent"
OLD_RXN, OLD_SET = "HDA", "HDA Set"
COLUMN = "T-101 Benzene Column"
COLUMN_PRODUCTS = ("Benzene Product", "Drum Gas", "Column Bottoms")
RCYS = ("RCY-1", "RCY-2")
SENS_MEMBERS = ("FlowSensitivityValue", "TempSensitivityValue", "PresSensitivityValue", "CompSensitivityValue", "EnthSensitivityValue", "VapFracSensitivityValue")
THREE_SPECS = ("Benzene Purity", "Benzene Recovery", "Condenser Temperature")
STARTUP_SPECS = ("Reflux Ratio", "Distillate Rate", "Ovhd Vap Rate")  # probe 11's start-up specifications (their goals are in the case)
PACKAGE = "SRK"  # decision 15 (5), as probe 14 wrote it
COLUMN_CAP = 1000  # step 2 (probe 11 measured a failed point at this cap in 3.6 s at 42 stages)
RECYCLE_CAP = 20  # step 2: the recycles' MaximumIterationsValue (100 in the oracle)
CPU_SOLVING = 0.5  # CPU s per s at or above which a stall is classified "solving"
CPU_WAITING = 0.05  # CPU s per s below which a stall is classified as waiting
DIALOG_CLASS = "#32770"  # the window class of a Windows dialog box


class Stop(Exception):
    """The case is not in the state the next step needs."""


# ------------------------------------------------------------------ harness (probe 14's; rec() with a lock)
def rec(step, **kw):
    """One JSON line per step in the log, and the same line (cut at 700 characters) on stdout (probe 14's), under a lock:
    the monitor writes from its own thread."""
    with APP["rec_lock"]:
        entry = {"t": round(time.time() - T0, 2), "step": step, **kw}
        with open(PATHS["log"], "a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry, default=str, ensure_ascii=False) + "\n")
        print(f"[{entry['t']:8.2f}s] {step}: {json.dumps(kw, default=str, ensure_ascii=False)[:700]}", flush=True)
        return entry


def err(error):
    return str(error).replace("\n", " ")[:300]


RPC_GONE = ("-2147023170", "-2147023174")  # RPC_S_CALL_FAILED (a call pending when the server died), RPC_S_SERVER_UNAVAILABLE


def note_gone(error):
    """Changed from probe 14: the first COM error that says the HYSYS process is gone records the monitor's label at that
    moment (APP["gone_at"]), which is the call that was pending when a deadline or the watchdog killed the process; the
    calls after it fail too, and would otherwise move the label on before the deadline raises."""
    if APP.get("gone_at") is None and any(code in str(error) for code in RPC_GONE):
        monitor = APP.get("monitor")
        APP["gone_at"] = monitor.label if monitor is not None else "before the monitor"


def safe(fn):
    """fn(), or {"error": text} (probe 14's): a failed COM call becomes a logged value, it is not hidden."""
    try:
        return fn()
    except Exception as error:
        note_gone(error)
        return {"error": err(error)}


def num(value):
    """A float, or None for the -32767 'unknown' sentinel, NaN and anything that is not a number (probe 14's)."""
    try:
        v = float(value)
    except (TypeError, ValueError):
        return None
    if math.isnan(v) or v <= SENTINEL + 1.0:
        return None
    return v


def fl(value):
    """A real number that was already read, as a float; None for an error dict, None, text or the sentinel (probe 14's)."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return num(value)


def plain(value):
    """A value that json can write as it is (probe 14's)."""
    if isinstance(value, (bool, int, float, str)) or value is None:
        return value
    if isinstance(value, (tuple, list)):
        return [plain(v) for v in value]
    return str(value)


def names(collection):
    """The Names of a HYSYS collection; a failed read raises (probe 14's: the caller wraps it in safe())."""
    raw = collection.Names
    return [] if raw is None else [str(n) for n in raw]


def try_assign(obj, member, value):
    """Write a member, then read it back (probe 14's)."""
    try:
        setattr(obj, member, value)
        res = "ok"
    except Exception as error:
        note_gone(error)
        res = err(error)
    back = safe(lambda: getattr(obj, member))
    return {"write": res, "readback": back if isinstance(back, dict) else plain(back)}


def ok(result):
    """A try_assign result, or a safe((call, "ok")) result, that says the write or the call returned (probe 14's)."""
    return result == "ok" or (isinstance(result, dict) and result.get("write") == "ok")


def is_srk(write, name):
    """Probe 14's: a PropertyPackageName write that returned, and a read-back that names SRK (or Soave-Redlich-Kwong)."""
    return ok(write) and isinstance(name, str) and ("SRK" in name.upper() or "SOAVE" in name.upper())


def write_json(path, payload):
    """Probe 14's: through a temporary file and os.replace, under one lock, with its logged in-place fallback."""
    tmp = f"{path}.{os.getpid()}.{threading.get_ident()}.tmp"
    text = json.dumps(payload, indent=1, default=str, ensure_ascii=False)
    with APP["write_lock"]:
        try:
            with open(tmp, "w", encoding="utf-8") as handle:
                handle.write(text)
                handle.flush()
                os.fsync(handle.fileno())
            for _attempt in range(10):
                try:
                    os.replace(tmp, path)
                    return
                except PermissionError:
                    time.sleep(0.2)
            with open(path, "w", encoding="utf-8") as handle:  # the fallback: in place
                handle.write(text)
            rec("write_json.in_place", path=path, why="os.replace was refused for 2 s (the file is held open by another process)")
        finally:
            if os.path.exists(tmp):
                try:
                    os.remove(tmp)
                except OSError:
                    pass


def sha256_of(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def banner(text):
    line = "!" * 100 + f"\nPROBE 17: {text}\n" + "!" * 100
    print(line, flush=True)
    print(line, file=sys.stderr, flush=True)


def oracle_after(where):
    """Probe 14's oracles_after, for the one oracle this probe reads: its sha256 against the one taken at the start; a
    difference is logged, printed loudly and makes the exit code 6."""
    out = {"where": where}
    if APP["sha11_before"] is not None:
        APP["after_checked"] = True
        try:
            now = sha256_of(PATHS["oracle11"])
        except OSError as error:
            now = f"unreadable: {err(error)}"
        APP["sha11_after"] = now
        changed = now != APP["sha11_before"]
        APP["oracle11_changed"] = APP["oracle11_changed"] or changed
        out["probe11"] = {"sha256_before": APP["sha11_before"], "sha256_after": now, "unchanged": not changed}
        if changed:
            banner(f"THE PROBE-11 ORACLE CHANGED: {PATHS['oracle11']}\n  sha256 before {APP['sha11_before']}\n  sha256 after  {now}")
    rec("oracle.after", **out)
    return APP["oracle11_changed"]


def work_copy(source, sha, tag):
    """Probe 14's: a fresh copy of the oracle, results/probe17_work_<tag>_<stamp>.hsc, the only kind of file HYSYS is given."""
    path = os.path.join(RESULTS, f"{WORK_PREFIX}{tag}_{STAMP}.hsc")
    if os.path.exists(path):
        raise RuntimeError(f"the work copy {path} exists already")
    shutil.copyfile(source, path)
    same = sha256_of(path) == sha
    APP["copies"].append({"tag": tag, "path": path, "source": os.path.basename(source), "sha256": sha, "identical_after_copy": same})
    rec("copy", tag=tag, source=source, path=path, size=os.path.getsize(path), identical_to_source=same)
    if not same:
        raise RuntimeError(f"the work copy {path} is not identical to {source}")
    return path


def copies_after():
    """Probe 14's: the work copies against their source's hash at the end (no copy is ever saved)."""
    for c in APP["copies"]:
        try:
            c["identical_at_end"] = sha256_of(c["path"]) == c["sha256"]
        except OSError as error:
            c["identical_at_end"] = f"unreadable: {err(error)}"
    rec("copies.after", copies=[{"file": os.path.basename(c["path"]), "identical_at_end": c.get("identical_at_end")} for c in APP["copies"]])
    return [{"file": os.path.basename(c["path"]), "identical_after_copy": c["identical_after_copy"], "identical_at_end": c.get("identical_at_end")} for c in APP["copies"]]


def load_record():
    """What this probe takes from probe11_cs4_oracle.json (a part of probe 14's load_record). A missing key raises, and
    the caller refuses to start."""
    with open(PATHS["oracle11_json"], encoding="utf-8") as handle:
        d = json.load(handle)
    snap, tol = d["snapshot"], d["acceptance_tolerance"]
    return {"stamp": d["stamp"], "components": list(snap["components"]), "X": float(snap["reactor"]["conversion"]),
            "tolerance": {k: float(tol[k]["spread"]) for k in ("tightened", "default")}, "trays": snap["column"]["trays"],
            "feed_stages": list(snap["column"]["feed_stages"]), "column_cap": d["measurements"]["column_cap"]["read"]}


# ------------------------------------------------------------------ the solver (probe 14's)
def wait_idle(solver, timeout=None):
    """Probe 14's quiescence wait: poll Solver.IsSolving until it reads False. The seconds waited; -1.0 on a timeout;
    None when IsSolving cannot be read (logged here). Changed: the default timeout outlasts the deadline (DEADLINE_S plus
    60 s), so that a solver that stays busy after its call returned is ended by the deadline, not recorded as a return."""
    timeout = DEADLINE_S + 60.0 if timeout is None else timeout
    started = time.perf_counter()
    while time.perf_counter() - started < timeout:
        try:
            if not bool(solver.IsSolving):
                return round(time.perf_counter() - started, 3)
        except Exception as error:
            note_gone(error)
            rec("wait_idle.error", error=err(error))
            return None
        time.sleep(0.1)
    return -1.0


def hold(case):
    """CanSolve = False, read back (probe 14's). The read-back, for the log."""
    case.Solver.CanSolve = False
    return safe(lambda: bool(case.Solver.CanSolve))


def resolve(case, label):
    """Release the solver and wait until it is idle; time the call and the wait (probe 14's). Amended: the result is
    logged here as soon as it is known, so that a deadline which ends the block around the call cannot lose it."""
    t = time.perf_counter()
    case.Solver.CanSolve = True
    call = time.perf_counter() - t
    idle = wait_idle(case.Solver)
    out = {"label": label, "call_s": round(call, 3), "idle_s": idle, "total_s": round(time.perf_counter() - t, 3)}
    out["can_solve"] = safe(lambda: bool(case.Solver.CanSolve))
    rec("release", **out)
    return out


def open_work(session, path, label):
    """Probe 14's: HysysSession.open; only a work copy is ever opened, never the oracle."""
    oracle = os.path.normcase(os.path.abspath(PATHS["oracle11"]))
    if not os.path.basename(path).startswith(WORK_PREFIX) or os.path.normcase(os.path.abspath(path)) == oracle:
        raise RuntimeError(f"refusing to open {path}: it is not a {WORK_PREFIX} copy")
    started = time.perf_counter()
    case = session.open(path)
    rec("open", label=label, path=path, seconds=round(time.perf_counter() - started, 2))
    return case


def close_case(session, case, label):
    """Close(False): nothing is saved (probe 14's)."""
    result = safe(lambda: (case.Close(False), "closed without saving")[1])
    if session is not None and session.case is case:
        session.case, session.held = None, False
    rec("close", label=label, result=result)


# ------------------------------------------------------------------ reads and the column (probe 14's)
def toluene(case, comps, name):
    i = comps.index("Toluene")
    v = num(case.Flowsheet.MaterialStreams.Item(name).ComponentMolarFlowValue[i])
    return None if v is None else v * 3600.0


def conversion(case, comps):
    """Probe 11's definition (probe 14's copy): toluene converted over all toluene fed to the reactor (both feeds)."""
    a, b, c = toluene(case, comps, HEATED), toluene(case, comps, QUENCH), toluene(case, comps, EFFLUENT)
    return None if None in (a, b, c) or a + b <= 0 else (a + b - c) / (a + b)


def recycle_state(fs, name):
    r = fs.Operations.Item(name)
    return {"ignored": safe(lambda: plain(r.IsIgnored)), "convergence": safe(lambda: plain(r.RecycleConvergence)), "iterations": safe(lambda: plain(r.IterationNumberValue)),
            "max": safe(lambda: plain(r.MaximumIterationsValue)), "sensitivities": {m.replace("SensitivityValue", ""): safe(lambda m=m: plain(getattr(r, m))) for m in SENS_MEMBERS}}


def recycle_flags(fs):
    return {n: safe(lambda n=n: plain(fs.Operations.Item(n).RecycleConvergence)) for n in RCYS}


def unknown_streams(fs):
    return sorted(n for n in names(fs.MaterialStreams) if num(safe(lambda n=n: fs.MaterialStreams.Item(n).MolarFlow.GetValue("kgmole/h"))) is None)


def products_known(fs):
    """The three products of T-101 read a flow (probe 14's: CfsConverged alone is not trusted)."""
    S = fs.MaterialStreams
    return all(num(safe(lambda n=n: S.Item(n).MolarFlow.GetValue("kgmole/h"))) is not None for n in COLUMN_PRODUCTS)


def column_run(cf, solver, label):
    """cf.Run() with its timing, the flag and the active specs (probe 14's). Amended: logged here, as resolve() is."""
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
    rec("column_run", **res)
    return res


def column_follow_up(case, label):
    """Probe 14's (E1's follow-up): cf.Run() only on a column that is not converged or whose products read unknown."""
    fs = case.Flowsheet
    cf = fs.Operations.Item(COLUMN).ColumnFlowsheet
    before = {"converged": safe(lambda: bool(cf.CfsConverged)), "products_known": safe(lambda: products_known(fs))}
    if before["converged"] is True and before["products_known"] is True:
        return None
    rec("follow_up", label=label, **before)  # amended: the reads that call for the run, logged before it
    run = column_run(cf, case.Solver, f"cf.Run() after the release ({label})")
    run["after_release"] = before
    return run


def settle(case, label, passes=2):
    """Probe 14's: when T-101 stands converged with known products but a recycle that is not ignored does not read
    Converged, one more hold and release, up to two."""
    fs = case.Flowsheet
    cf = fs.Operations.Item(COLUMN).ColumnFlowsheet
    rows = []
    for k in range(passes):
        flags = recycle_flags(fs)
        if not (safe(lambda: bool(cf.CfsConverged)) is True and safe(lambda: products_known(fs)) is True and any(v not in (1, 2) for v in flags.values())):
            break
        rec("settle", label=f"{label}: release {k + 2}", recycles_before=flags)  # amended: logged before the release, which may not return
        held = hold(case)
        rec("settle.hold", label=f"{label}: release {k + 2}", can_solve_held=held)  # amended
        row = resolve(case, f"{label}: release {k + 2}")
        row.update(can_solve_held=held, recycles_before=flags, recycles_after=recycle_flags(fs))
        rows.append(row)
    return rows


def column_restart(case, label):
    """Probe 14's part-2 retry: T-101 from its start-up specifications, then on its three final specifications again."""
    cf = case.Flowsheet.Operations.Item(COLUMN).ColumnFlowsheet
    specs = cf.Specifications
    every = names(specs)
    out = {"goals": {n: safe(lambda n=n: plain(specs.Item(n).GoalValue)) for n in STARTUP_SPECS}}
    out["startup_active"] = {n: safe(lambda n=n: (setattr(specs.Item(n), "IsActive", n in STARTUP_SPECS), "ok")[1]) for n in every}
    rec("column_restart", label=f"{label}: start-up specifications", goals=out["goals"], active=out["startup_active"])  # amended: before the run
    out["startup"] = column_run(cf, case.Solver, f"{label}: start-up specifications")
    out["final_active"] = {n: safe(lambda n=n: (setattr(specs.Item(n), "IsActive", n in THREE_SPECS), "ok")[1]) for n in every}
    rec("column_restart", label=f"{label}: final specifications", active=out["final_active"])  # amended: before the run
    out["final"] = column_run(cf, case.Solver, f"{label}: final specifications")
    out["converged"] = out["final"]["converged"] is True and safe(lambda: products_known(case.Flowsheet)) is True
    return out


def after_release(case, comps, label, run_column=False, follow_up=True):
    """Probe 14's: T-101 (cf.Run() when asked, else only when needed; nothing when follow_up is False), the settle
    passes, the state read."""
    fs = case.Flowsheet
    cf = fs.Operations.Item(COLUMN).ColumnFlowsheet
    if run_column:
        run = column_run(cf, case.Solver, f"cf.Run() ({label})")
    else:
        run = column_follow_up(case, label) if follow_up else None
    passes = settle(case, label)
    return {"column_run": run, "extra_passes": passes, "state": state(case, comps)}


def read_param(obj, member):
    """A parameter read back: a plain double on V11 (probe 14's)."""
    try:
        raw = getattr(obj, member)
    except Exception as error:
        return {"error": err(error)}
    return {"plain": raw} if isinstance(raw, (bool, int, float, str)) else {"kind": type(raw).__name__, "Value": safe(lambda: float(raw.Value))}


def read_kinetic(rxn):
    """Probe 14's (probe 10's) read of a kinetic reaction."""
    r = {}
    for m in ("Basis", "BasisUnits", "RateUnits", "ReactionPhase", "BaseComponent"):
        v = safe(lambda m=m: getattr(rxn, m))
        r[m] = v if isinstance(v, dict) else plain(v)
    for m in ("ReactantStoichCoefValue", "ComponentForwardOrderValue", "ComponentReverseOrderValue"):
        r[m] = safe(lambda m=m: [float(x) for x in getattr(rxn, m)])
    for m in ("ForwardFrequencyFactor", "ForwardActivationEnergy", "ForwardTemperatureExponent", "ReverseFrequencyFactor", "ReverseActivationEnergy",
              "ReverseTemperatureExponent", "HeatOfReactionValue"):
        r[m] = read_param(rxn, m)
    return r


def package_reads(pkg, r101):
    """Probe 14's part-2 reads, through the handles taken before the hold, each in safe()."""
    return {"package": safe(lambda: str(pkg.PropertyPackageName)), "components": safe(lambda: names(pkg.Components)),
            "package_sets": safe(lambda: names(pkg.ReactionPackage.ReactionSets)), "R-101_set": safe(lambda: str(r101.ReactionSet.name))}


def state(case, comps):
    """The case in one compact structure: T-101, the recycles, the unknown streams, the conversion, the package (a part of
    probe 14's snapshot), each read in safe()."""
    fs = case.Flowsheet
    cf = safe(lambda: fs.Operations.Item(COLUMN).ColumnFlowsheet)
    if isinstance(cf, dict):
        return {"error": cf["error"], "converged": False}
    tray = safe(lambda: cf.Operations.Item("Main Tower"))
    out = {"package": safe(lambda: str(case.BasisManager.FluidPackages.Item(0).PropertyPackageName)),
           "column": {"converged": safe(lambda: bool(cf.CfsConverged)), "iterations": safe(lambda: plain(cf.CurrentIteration)), "cap": safe(lambda: plain(cf.MaximumIterations)),
                      "trays": safe(lambda: plain(tray.NumberOfTrays)), "feed_stages": safe(lambda: names(tray.FeedStages)), "products_known": safe(lambda: products_known(fs)),
                      "active": safe(lambda: names(cf.ActiveSpecifications))},
           "recycles": {n: safe(lambda n=n: recycle_state(fs, n)) for n in RCYS},
           "unknown_streams": safe(lambda: unknown_streams(fs)),
           "conversion": safe(lambda: conversion(case, comps))}
    col, rcy, unknown = out["column"], out["recycles"], out["unknown_streams"]
    out["converged"] = (col["converged"] is True and col["products_known"] is True and unknown == []
                        and all(isinstance(r, dict) and r.get("convergence") == 1 for r in rcy.values()))
    return out


def sensitivity_setting(recycles):
    """'tightened' when all six sensitivities of both recycles read 1, 'default' when they all read 10 (probe 14's)."""
    values = set()
    for r in recycles.values():
        sens = r.get("sensitivities") if isinstance(r, dict) else None
        if not isinstance(sens, dict):
            return None
        values.update(fl(v) for v in sens.values())
    return {frozenset({1.0}): "tightened", frozenset({10.0}): "default"}.get(frozenset(values))


# ------------------------------------------------------------------ the monitor (no COM)
class WinSampler:
    """What the monitor reads about a process, through Win32 calls (ctypes); it never calls HYSYS. A failed read raises,
    and the monitor logs it as an error value."""

    PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
    PROCESS_VM_READ = 0x0010
    WM_GETTEXT = 0x000D
    SMTO_BLOCK, SMTO_ABORTIFHUNG = 0x0001, 0x0002

    def __init__(self):
        from ctypes import wintypes

        self.wt = wintypes
        self.k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        self.u32 = ctypes.WinDLL("user32", use_last_error=True)
        self.psapi = ctypes.WinDLL("psapi", use_last_error=True)
        self.k32.OpenProcess.restype = wintypes.HANDLE
        self.k32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        self.k32.CloseHandle.argtypes = [wintypes.HANDLE]
        self.k32.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)] * 4
        self.psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD]
        self.WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        self.u32.EnumWindows.argtypes = [self.WNDENUMPROC, wintypes.LPARAM]
        self.u32.EnumChildWindows.argtypes = [wintypes.HWND, self.WNDENUMPROC, wintypes.LPARAM]
        self.u32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
        self.u32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
        self.u32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
        self.u32.IsWindowVisible.argtypes = [wintypes.HWND]
        self.u32.SendMessageTimeoutW.restype = ctypes.c_ssize_t
        self.u32.SendMessageTimeoutW.argtypes = [wintypes.HWND, wintypes.UINT, ctypes.c_size_t, ctypes.c_void_p, wintypes.UINT, wintypes.UINT,
                                                 ctypes.POINTER(ctypes.c_size_t)]

    def _open(self, pid, access=None):
        handle = self.k32.OpenProcess(self.PROCESS_QUERY_LIMITED_INFORMATION if access is None else access, False, pid)
        if not handle:
            raise OSError(f"OpenProcess({pid}) failed: error {ctypes.get_last_error()}")
        return handle

    def times(self, pid):
        """(kernel plus user CPU seconds, whether the process has exited: its exit time is set)."""
        handle = self._open(pid)
        try:
            t = [self.wt.FILETIME() for _ in range(4)]
            if not self.k32.GetProcessTimes(handle, *[ctypes.byref(x) for x in t]):
                raise OSError(f"GetProcessTimes({pid}) failed: error {ctypes.get_last_error()}")
            exit_time, kernel, user = ((x.dwHighDateTime << 32) | x.dwLowDateTime for x in t[1:])
            return round((kernel + user) / 1e7, 3), exit_time != 0
        finally:
            self.k32.CloseHandle(handle)

    def cpu_s(self, pid):
        return self.times(pid)[0]

    def working_set_mb(self, pid):
        class Counters(ctypes.Structure):
            _fields_ = [("cb", self.wt.DWORD), ("PageFaultCount", self.wt.DWORD), ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t), ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                        ("QuotaNonPagedPoolUsage", ctypes.c_size_t), ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t)]

        for access in (self.PROCESS_QUERY_LIMITED_INFORMATION, self.PROCESS_QUERY_LIMITED_INFORMATION | self.PROCESS_VM_READ):
            handle = self._open(pid, access)
            try:
                c = Counters()
                c.cb = ctypes.sizeof(Counters)
                if self.psapi.GetProcessMemoryInfo(handle, ctypes.byref(c), c.cb):
                    return round(c.WorkingSetSize / 2**20, 1)
            finally:
                self.k32.CloseHandle(handle)
        raise OSError(f"GetProcessMemoryInfo({pid}) failed: error {ctypes.get_last_error()}")

    def _class(self, hwnd):
        buf = ctypes.create_unicode_buffer(256)
        self.u32.GetClassNameW(hwnd, buf, 256)
        return buf.value

    def _text(self, hwnd, fallback=False):
        """(text, how it was read). GetWindowTextW reads, without a message, the text Windows stores for another
        process's window; when that is empty and ``fallback`` is set, WM_GETTEXT is sent with SendMessageTimeoutW
        (SMTO_ABORTIFHUNG | SMTO_BLOCK, 500 ms), which a thread in a modal loop answers and a hung one does not block.
        Both reads on another process's dialog are first executions."""
        buf = ctypes.create_unicode_buffer(512)
        self.u32.GetWindowTextW(hwnd, buf, 512)
        if buf.value or not fallback:
            return buf.value, "GetWindowTextW" if buf.value else None
        result = ctypes.c_size_t(0)
        buf = ctypes.create_unicode_buffer(512)
        sent = self.u32.SendMessageTimeoutW(hwnd, self.WM_GETTEXT, 512, ctypes.cast(buf, ctypes.c_void_p), self.SMTO_BLOCK | self.SMTO_ABORTIFHUNG, 500,
                                            ctypes.byref(result))
        if not sent:
            return "", f"WM_GETTEXT failed or timed out (error {ctypes.get_last_error()})"
        return buf.value, "WM_GETTEXT" if buf.value else None

    SENDS_PER_SAMPLE = 10  # WM_GETTEXT sends in one sample, at most (each waits up to 500 ms on a busy thread)

    def windows(self, pid, known=None):
        """The process's top-level windows: handle, class, title, visible. For a dialog (#32770), and, once ``known``
        holds the baseline's handles, for a window whose handle is not in it, the child windows too (class, text, how the
        text was read). WM_GETTEXT is sent only for those windows and their children, at most SENDS_PER_SAMPLE times."""
        found = []

        def each(hwnd, _lparam):
            owner = self.wt.DWORD()
            self.u32.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
            if owner.value == pid:
                found.append(hwnd)
            return True

        self.u32.EnumWindows(self.WNDENUMPROC(each), 0)
        budget = [self.SENDS_PER_SAMPLE]

        def text(h, wanted):
            fallback = wanted and budget[0] > 0
            t, how = self._text(h, fallback=fallback)
            if fallback and how != "GetWindowTextW":
                budget[0] -= 1
            return t, how

        out = []
        for hwnd in found:
            cls = self._class(hwnd)
            watched = cls == DIALOG_CLASS or (known is not None and int(hwnd) not in known)
            title, how = text(hwnd, watched)
            w = {"hwnd": int(hwnd), "class": cls, "title": title, "title_read": how, "visible": bool(self.u32.IsWindowVisible(hwnd))}
            if watched:
                children = []

                def child(h, _lparam):
                    t, read = text(h, True)
                    children.append({"class": self._class(h), "text": t, "read": read})
                    return len(children) < 40

                self.u32.EnumChildWindows(hwnd, self.WNDENUMPROC(child), 0)
                w["children"] = children
            out.append(w)
        return out

    def pids_named(self, image):
        """The PIDs tasklist lists for an image name (sqlservr.exe), or an error dict."""
        try:
            run = subprocess.run(["tasklist", "/FI", f"IMAGENAME eq {image}", "/FO", "CSV", "/NH"], capture_output=True, timeout=30)
        except (OSError, subprocess.SubprocessError) as error:
            return {"error": err(error)}
        pids = []
        # tasklist writes in the console's code page (its "no tasks" line is localized): decoded as
        # sketch2sim/optim/hysys/processes.py decodes it
        for line in run.stdout.decode("mbcs", "replace").splitlines():
            cells = [c.strip('"') for c in line.split('","')]
            if len(cells) >= 2 and cells[0].strip('"').lower() == image.lower():
                try:
                    pids.append(int(cells[1]))
                except ValueError:
                    pass
        return pids


class Monitor:
    """A thread that samples the session's own process every MONITOR_S seconds and writes a "monitor" record; it never
    calls HYSYS. ``label`` names what the main thread is doing, ``since`` when that began; the baseline's window handles
    are passed to the sampler as known, so that a new window's children are read."""

    def __init__(self, sampler, pid, interval):
        self.sampler, self.pid, self.interval = sampler, pid, interval
        self.samples = []
        self.label, self.since = "start", time.time()
        self.known = None  # the baseline's window handles, once step 3 has sampled them
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, name="probe17-monitor", daemon=True)
        self.sql_pids, self.sql_error = [], None
        self.refresh_sql()

    def refresh_sql(self):
        sql = safe(lambda: self.sampler.pids_named("sqlservr.exe"))
        if isinstance(sql, list):
            self.sql_pids = sorted(set(self.sql_pids) | set(sql))
        else:
            self.sql_error = sql
        return sql

    def set(self, label):
        self.label, self.since = label, time.time()

    def sample(self):
        t = safe(lambda: self.sampler.times(self.pid))
        s = {"t": round(time.time() - T0, 2), "label": self.label, "age_s": round(time.time() - self.since, 2), "pid": self.pid,
             "cpu_s": t[0] if isinstance(t, (tuple, list)) else t, "exited": t[1] if isinstance(t, (tuple, list)) else None,
             "working_set_mb": safe(lambda: self.sampler.working_set_mb(self.pid)),
             "windows": safe(lambda: self.sampler.windows(self.pid, None if self.known is None else frozenset(self.known))),
             "sqlservr_cpu_s": {str(p): safe(lambda p=p: self.sampler.cpu_s(p)) for p in self.sql_pids}}
        self.samples.append(s)
        rec("monitor", **{k: v for k, v in s.items() if k != "t"})
        return s

    def _run(self):
        while not self._stop.wait(self.interval):
            try:
                self.sample()
            except Exception as error:  # a sampling error is kept, and the monitor goes on
                try:
                    rec("monitor.error", error=f"{type(error).__name__}: {err(error)}")
                except Exception:
                    pass

    def start(self):
        rec("monitor.start", pid=self.pid, interval_s=self.interval, sqlservr_pids=self.sql_pids, sqlservr_error=self.sql_error)
        self._thread.start()

    def stop(self):
        self._stop.set()
        self._thread.join(timeout=self.interval + 5.0)


def classify(samples, baseline_windows, label, deadline_s=None):
    """This probe's rule for a stall (module docstring), from the samples taken while ``label`` ran."""
    usable = [s for s in samples if s["label"] == label and fl(s.get("cpu_s")) is not None and s.get("exited") is not True
              and (deadline_s is None or fl(s.get("age_s")) is None or s["age_s"] <= deadline_s + 1.0)]
    out = {"label": label, "samples": len(usable), "rule": f"over the last {TRAIL_S:.0f} s: solving at >= {CPU_SOLVING} CPU s per s; waiting below {CPU_WAITING}",
           "note": "derived from the monitor's samples (a rule of this probe), not a HYSYS reading"}
    base = {w.get("hwnd"): w for w in baseline_windows} if isinstance(baseline_windows, list) else {}
    new = []
    for s in samples:
        if s["label"] == label and isinstance(s.get("windows"), list):
            for w in s["windows"]:
                was = base.get(w.get("hwnd"))
                if (was is None or (was.get("visible") is False and w.get("visible") is True)) and all(n.get("hwnd") != w.get("hwnd") for n in new):
                    new.append(w)
    out["new_windows"] = new
    if len(usable) < 2:
        out.update(cpu_rate=None, cpu_rate_whole=None, verdict="unclear: fewer than two samples during the step")
        return out
    whole = usable[-1]["t"] - usable[0]["t"]
    out["cpu_rate_whole"] = round((usable[-1]["cpu_s"] - usable[0]["cpu_s"]) / whole, 3) if whole > 0 else None
    trail = [s for s in usable if s["t"] >= usable[-1]["t"] - TRAIL_S]
    if len(trail) < 2:
        trail = usable[-2:]
    span = trail[-1]["t"] - trail[0]["t"]
    rate = (trail[-1]["cpu_s"] - trail[0]["cpu_s"]) / span if span > 0 else None
    out["cpu_rate"] = None if rate is None else round(rate, 3)
    out["series"] = [{"t": b["t"], "cpu_rate": round((b["cpu_s"] - a["cpu_s"]) / (b["t"] - a["t"]), 3)} for a, b in zip(usable, usable[1:]) if b["t"] > a["t"]]
    dialogs = [w for w in new if w.get("class") == DIALOG_CLASS]
    others = sorted({w.get("class") for w in new if w.get("class") != DIALOG_CLASS})
    if rate is None:
        out["verdict"] = "unclear: no time between the samples"
    elif rate >= CPU_SOLVING:
        out["verdict"] = "solving"
    elif rate < CPU_WAITING:
        if dialogs:
            out["verdict"] = "waiting: a dialog (#32770)"
        elif others:
            out["verdict"] = f"waiting: a new window of another class ({', '.join(str(c) for c in others)})"
        else:
            out["verdict"] = "waiting: no new window"
    else:
        out["verdict"] = "unclear"
    return out


# ------------------------------------------------------------------ the steps
def label(name):
    APP["labels"].append(name)
    if APP["monitor"] is not None:
        APP["monitor"].set(name)


# the labelled steps that need an outcome (the run's purpose, run plan section 2.3)
CLASSIFIED = ("1.open", "2.caps", "2.release", "2.follow_up", "2.after", "3.before", "3.hold", "3.start_basis_change", "3.remove", "3.switch",
              "3.associate", "3.r101_set", "3.end_basis_change", "3.after_reads", "3.release", "4.after_release", "4.retry", "4.after_retry")


def outcome(summary, step, status, **detail):
    """The outcome of one step, in the summary and the log as soon as it is known."""
    summary["outcomes"][step] = {"status": status, **detail}
    rec("outcome", of=step, status=status, **detail)


def stop(summary, out, step, status, **detail):
    """A step whose outcome is not the one the next step needs: the outcome first, then the stop (exit 7). When a COM
    error has said that the process is gone (and no deadline acted), the outcome says so."""
    out["status"] = "failed"
    if not alive():
        status = f"the process went away ({status})"
    outcome(summary, step, status, **detail)
    raise Stop(f"{step}: {status}")


def alive():
    """No COM error has yet said that the session's process is gone (note_gone): the next label may be set."""
    return APP.get("gone_at") is None


def call_block(session, name, seconds=None):
    """The deadline block of one labelled step (CALL_DEADLINE_S unless given), its deadline noted for the classification."""
    APP["step_deadlines"][name] = CALL_DEADLINE_S if seconds is None else seconds
    label(name)
    return session.deadline(APP["step_deadlines"][name])


def step1(session, record, summary):
    """Probe 14's part-1 checks, on a subset of its reads: the work copy opened and read as saved, under a deadline."""
    out = summary["step_1"]
    out["status"] = "started"
    path = work_copy(PATHS["oracle11"], APP["sha11_before"], "main")
    with call_block(session, "1.open"):
        rec("build", build=safe(lambda: str(session.app.ProgramBuild)))
        case = open_work(session, path, "work copy: the probe-11 oracle as saved")
        comps = names(case.BasisManager.FluidPackages.Item(0).Components)
        st = state(case, comps)
        rec("1.state", components=comps, state=st)  # inside the block: a deadline in the reads keeps what returned
    monitor = APP["monitor"]
    label("1.baseline_windows")
    base = monitor.sample()["windows"]  # a first window baseline, for a stall before step 3 (step 3 takes its own)
    if isinstance(base, list):
        APP["baseline_windows"] = base
        monitor.known = {w.get("hwnd") for w in base}
    x = fl(st.get("conversion"))
    col = st.get("column") or {}
    checks = {"components_as_recorded": comps == record["components"], "conversion": x, "conversion_record": record["X"],
              "conversion_within_tolerance": x is not None and abs(x - record["X"]) <= record["tolerance"]["tightened"],
              "trays": col.get("trays"), "feed_stages": col.get("feed_stages"), "cap": col.get("cap"), "converged": st["converged"],
              "sensitivity_setting": sensitivity_setting(st.get("recycles") or {}),
              "recycle_max": {n: (st.get("recycles") or {}).get(n, {}).get("max") if isinstance((st.get("recycles") or {}).get(n), dict) else None for n in RCYS},
              "package": st.get("package")}
    rec("1.as_saved", **checks, state=st)
    out.update(checks=checks, state=st, copy=os.path.basename(path), status="completed")
    if not (checks["components_as_recorded"] and x is not None and st["converged"] and col.get("trays") == record["trays"]
            and checks["conversion_within_tolerance"] and col.get("feed_stages") == record["feed_stages"]):
        stop(summary, out, "1.open", "the copy does not read as the probe-11 oracle was saved")
    outcome(summary, "1.open", "ok")
    return case, comps


def step2(session, case, comps, summary):
    """Probe 15's caps under the hold, read back; one baseline release and E1's follow-up; each block under CALL_DEADLINE_S."""
    out = summary["step_2"]
    out["status"] = "started"
    with call_block(session, "2.caps"):
        fs = case.Flowsheet
        cf = fs.Operations.Item(COLUMN).ColumnFlowsheet
        held = hold(case)
        writes = {"T-101 MaximumIterations": try_assign(cf, "MaximumIterations", COLUMN_CAP)}
        for n in RCYS:
            writes[f"{n} MaximumIterationsValue"] = try_assign(fs.Operations.Item(n), "MaximumIterationsValue", RECYCLE_CAP)
        rec("2.caps", can_solve_held=held, writes=writes)
    # the block returned, so no kill acted in it: the writes' own read-backs, judged again from the state below
    outcome(summary, "2.caps", "written" if all(ok(w) for w in writes.values()) else "a write did not return", writes=writes)
    APP["step_deadlines"]["2.follow_up"] = CALL_DEADLINE_S
    follow = None
    with call_block(session, "2.release"):
        release = resolve(case, "the baseline: the caps written, nothing else")
        if alive():  # written as soon as known; after a kill the deadline's outcome stands alone
            outcome(summary, "2.release", "returned", total_s=release["total_s"], idle_s=release["idle_s"])
            label("2.follow_up")
            follow = column_follow_up(case, "the baseline")
            if alive():
                outcome(summary, "2.follow_up", "not needed" if follow is None else "ran", converged=None if follow is None else follow.get("converged"))
    with call_block(session, "2.after"):
        st = state(case, comps)
        rec("2.after", state=st)  # inside the block: a deadline in the reads keeps what returned
    outcome(summary, "2.after", "converged" if st["converged"] else "not converged")  # before the caps are judged; a stop below replaces it
    recycles = st.get("recycles") or {}
    caps_read = (fl((st.get("column") or {}).get("cap")) == COLUMN_CAP
                 and all(isinstance(recycles.get(n), dict) and fl(recycles[n].get("max")) == RECYCLE_CAP for n in RCYS)
                 and all(ok(w) for w in writes.values()))
    rec("2.baseline", release=release, follow_up=follow, caps_read_back=caps_read, state=st)
    out.update(can_solve_held=held, writes=writes, release=release, follow_up=follow, caps_read_back=caps_read, state=st, status="completed")
    if not caps_read:
        stop(summary, out, "2.caps", "a cap does not read back")
    outcome(summary, "2.caps", "ok")
    if not st["converged"]:
        stop(summary, out, "2.after", "the case is not converged after the baseline release and its follow-up")
    outcome(summary, "2.after", "converged")


def remove_set(pkg, name):
    """Run plan 2.3, condition 6: Remove(name) on the package's current reaction sets; only when that raises a COM error
    while the process is still there, Remove(its position in Names). The tries, for the caller's record."""
    tries = []

    def logged(entry):  # each try logged as soon as it is known
        tries.append(entry)
        rec("3.remove.try", **entry)

    try:
        pkg.ReactionPackage.ReactionSets.Remove(name)
        logged({"form": "name", "argument": name, "result": "ok"})
        return tries
    except Exception as error:
        note_gone(error)
        logged({"form": "name", "argument": name, "result": err(error)})
        if not alive():
            return tries  # the process went away (a deadline's kill): no second try
    listed = safe(lambda: names(pkg.ReactionPackage.ReactionSets))
    if isinstance(listed, list) and name in listed:
        position = listed.index(name)
        try:
            pkg.ReactionPackage.ReactionSets.Remove(position)
            logged({"form": "position", "argument": position, "result": "ok"})
        except Exception as error:
            note_gone(error)
            logged({"form": "position", "argument": position, "result": err(error)})
    else:
        logged({"form": "position", "argument": None, "result": f"not tried: Names read {listed!r}"})
    return tries


def set_reads(pkg, rpm, r101):
    """The remedy's three reads, each in safe(): the package's sets, the case's sets, R-101's set."""
    return {"package_sets": safe(lambda: names(pkg.ReactionPackage.ReactionSets)), "case_sets": safe(lambda: names(rpm.ReactionSets)),
            "R-101_set": safe(lambda: str(r101.ReactionSet.name))}


def step3(session, case, comps, summary):
    """The remedy of run plan section 2.3, inside one basis change with the solver held: each call in its own deadline
    block, logged before the next, no call retried (but Remove's form, condition 6); then the release under DEADLINE_S."""
    out = summary["step_3"]
    out["status"] = "started"
    monitor = APP["monitor"]
    calls = out["calls"] = {}
    with call_block(session, "3.before"):
        bm = case.BasisManager  # the handles, taken before the hold (probe 14's)
        pkg = bm.FluidPackages.Item(0)
        rpm = bm.ReactionPackageManager
        r101 = case.Flowsheet.Operations.Item(REACTOR)
        before = package_reads(pkg, r101)
        before["case_sets"] = safe(lambda: names(rpm.ReactionSets))
        rec("3.before", **before)
        out["before"] = before
    outcome(summary, "3.before", "read", **before)
    label("3.baseline_windows")
    base = monitor.sample()["windows"]  # the windows before the remedy, for the classification
    if isinstance(base, list):  # a failed sample keeps step 1's baseline
        APP["baseline_windows"] = base
        monitor.known = {w.get("hwnd") for w in base}
    with call_block(session, "3.hold"):
        t = time.perf_counter()
        held = hold(case)
        calls["hold"] = {"can_solve_held": held, "s": round(time.perf_counter() - t, 3)}
        rec("3.hold", **calls["hold"])
    outcome(summary, "3.hold", "held" if held is False else "not confirmed by its read-back", can_solve_held=held)
    with call_block(session, "3.start_basis_change"):
        t = time.perf_counter()
        start = safe(lambda: (bm.StartBasisChange(), "ok")[1])
        calls["start_basis_change"] = {"result": start, "s": round(time.perf_counter() - t, 3)}
        rec("3.start_basis_change", **calls["start_basis_change"])
    if not ok(start):
        stop(summary, out, "3.start_basis_change", "refused", result=start)
    outcome(summary, "3.start_basis_change", "ok")

    with call_block(session, "3.remove"):
        t = time.perf_counter()
        tries = remove_set(pkg, OLD_SET)
        reads = set_reads(pkg, rpm, r101)
        calls["remove"] = {"tries": tries, **reads, "s": round(time.perf_counter() - t, 3)}
        rec("3.remove", **calls["remove"])
    done = [tr["form"] for tr in tries if tr["result"] == "ok"]
    off = isinstance(reads["package_sets"], list) and OLD_SET not in reads["package_sets"]
    kept = isinstance(reads["case_sets"], list) and OLD_SET in reads["case_sets"]
    raised = [k for k in ("package_sets", "case_sets") if isinstance(reads[k], dict)]
    if not done:
        tried = [tr["form"] for tr in tries if not str(tr["result"]).startswith("not tried")]
        status = "refused in both forms" if tried == ["name", "position"] else "refused by name; the position not tried"
        if off and kept:
            status = f"{status}, but the read-backs show the set off the package and still in the case"
        stop(summary, out, "3.remove", status, tries=tries, **reads)
    if raised:
        stop(summary, out, "3.remove", f"read-back raised: {', '.join(raised)}", form=done[0], **reads)
    if not off:
        stop(summary, out, "3.remove", "read-back shows HDA Set still on the package", form=done[0], **reads)
    if not kept:
        stop(summary, out, "3.remove", "read-back shows HDA Set gone from the case", form=done[0], **reads)
    outcome(summary, "3.remove", "ok", form=done[0], **reads)

    with call_block(session, "3.switch"):
        t = time.perf_counter()
        write = try_assign(pkg, "PropertyPackageName", PACKAGE)
        sets_now = safe(lambda: names(pkg.ReactionPackage.ReactionSets))
        calls["switch"] = {"write": write, "package_sets": sets_now, "s": round(time.perf_counter() - t, 3)}
        rec("3.switch", **calls["switch"])
    name = write.get("readback") if isinstance(write.get("readback"), str) else None
    if not ok(write):
        stop(summary, out, "3.switch", "refused", write=write)
    if not is_srk(write, name):
        stop(summary, out, "3.switch", "read-back failed: the package does not read SRK", write=write)
    outcome(summary, "3.switch", "ok", package=name, package_sets=sets_now)

    with call_block(session, "3.associate"):
        t = time.perf_counter()
        rset = safe(lambda: rpm.ReactionSets.Item(OLD_SET))
        if isinstance(rset, dict):
            result = {"error": f"not attempted: the set could not be read ({rset.get('error')})"}
        else:
            result = safe(lambda: (rset.AssociateFluidPackage(pkg), "ok")[1])
        rec("3.associate.call", result=result)  # logged before the read-backs
        reads = set_reads(pkg, rpm, r101)
        calls["associate"] = {"result": result, **reads, "s": round(time.perf_counter() - t, 3)}
        rec("3.associate", **calls["associate"])
    if not ok(result):
        stop(summary, out, "3.associate", "not attempted: the set could not be read" if isinstance(rset, dict) else "refused", result=result)
    if not (isinstance(reads["package_sets"], list) and OLD_SET in reads["package_sets"]):
        stop(summary, out, "3.associate", "read-back failed: HDA Set not on the package", **reads)
    outcome(summary, "3.associate", "ok", **reads)

    first = reads["R-101_set"]
    with call_block(session, "3.r101_set"):
        if first == OLD_SET:
            calls["r101_set"] = {"read": first, "write": "not needed"}
        else:  # run plan 2.3, condition 5: written back once (probe 11's write, here inside the basis change), read back
            target = safe(lambda: rpm.ReactionSets.Item(OLD_SET))
            if isinstance(target, dict):
                w = {"error": f"not attempted: the set could not be read ({target.get('error')})"}
            else:
                w = safe(lambda: (setattr(r101, "ReactionSet", target), "ok")[1])
            calls["r101_set"] = {"read": first, "write": w, "readback": safe(lambda: str(r101.ReactionSet.name))}
        rec("3.r101_set", **calls["r101_set"])
    if first != OLD_SET:
        if not ok(calls["r101_set"]["write"]):
            stop(summary, out, "3.r101_set", "not attempted: the set could not be read" if str(calls["r101_set"]["write"].get("error", "")).startswith("not attempted")
                 else "refused", **calls["r101_set"])
        if calls["r101_set"]["readback"] != OLD_SET:
            stop(summary, out, "3.r101_set", "read-back failed: R-101's set does not read HDA Set", **calls["r101_set"])
    outcome(summary, "3.r101_set", "ok" if first == OLD_SET else "written back", **calls["r101_set"])

    with call_block(session, "3.end_basis_change"):
        t = time.perf_counter()
        end = safe(lambda: (bm.EndBasisChange(), "ok")[1])
        calls["end_basis_change"] = {"result": end, "s": round(time.perf_counter() - t, 3)}
        rec("3.end_basis_change", **calls["end_basis_change"])
    if not ok(end):
        stop(summary, out, "3.end_basis_change", "refused", result=end)
    outcome(summary, "3.end_basis_change", "ok")

    with call_block(session, "3.after_reads"):
        t = time.perf_counter()
        after = package_reads(pkg, r101)
        after["case_sets"] = safe(lambda: names(rpm.ReactionSets))
        after["thermal_reaction"] = safe(lambda: read_kinetic(rpm.Reactions.Item(OLD_RXN)))
        name = after["package"] if isinstance(after["package"], str) else None
        switched = is_srk(write, name) and name != before["package"]
        associated = isinstance(after["package_sets"], list) and OLD_SET in after["package_sets"] and after["R-101_set"] == OLD_SET
        rec("3.before_release", **after, switched=switched, associated=associated, s=round(time.perf_counter() - t, 3))
        out.update(after=after, switched=switched, associated=associated)
    if not (switched and associated):
        stop(summary, out, "3.after_reads", "read-back failed after EndBasisChange", package=after["package"], package_sets=after["package_sets"],
             r101_set=after["R-101_set"])
    outcome(summary, "3.after_reads", "ok", package=name, package_sets=after["package_sets"], r101_set=after["R-101_set"])

    sql = monitor.refresh_sql()
    rec("3.release.start", deadline_s=DEADLINE_S, sqlservr=sql)
    with call_block(session, "3.release", DEADLINE_S):
        release = resolve(case, "the package switched to SRK after the remedy")
        rec("3.release", **release)
    label("4.start")
    out.update(release=release, status="completed")
    outcome(summary, "3.release", "returned", call_s=release["call_s"], idle_s=release["idle_s"], total_s=release["total_s"])
    return release


def step4(session, case, comps, summary):
    """Probe 14's part 2 after its release: T-101 run, the settle passes, the one retry from the start-up
    specifications when T-101 is not converged or its products unknown; all under DEADLINE_S."""
    out = summary["step_4"]
    out["status"] = "started"
    for name in ("4.retry", "4.after_retry"):
        APP["step_deadlines"][name] = DEADLINE_S
    with call_block(session, "4.after_release", DEADLINE_S):
        end = after_release(case, comps, "SRK", run_column=True)
        rec("4.after_release", **end)
        first = end["state"]
        retry = None
        if alive():  # each outcome as soon as it is known, and no new label once the process is gone
            outcome(summary, "4.after_release", "converged" if first.get("converged") else "not converged", column=(first.get("column") or {}).get("converged"),
                    recycles={n: (r.get("convergence") if isinstance(r, dict) else r) for n, r in (first.get("recycles") or {}).items()})
        if alive() and ((first.get("column") or {}).get("converged") is not True or (first.get("column") or {}).get("products_known") is not True):
            label("4.retry")
            retry = column_restart(case, "SRK")
            rec("4.retry", **retry)
            if alive():
                outcome(summary, "4.retry", "converged" if retry.get("converged") else "not converged")
                label("4.after_retry")
                end = after_release(case, comps, "SRK, after the start-up retry", follow_up=False)
                rec("4.after_retry", **end)
                if alive():
                    outcome(summary, "4.after_retry", "converged" if end["state"].get("converged") else "not converged")
    label("4.done")
    out.update(end=end, retry=retry, final=end["state"], status="completed")


def new_summary(record):
    steps = {"1": "the probe-11 oracle as saved", "2": "the caps, the baseline release and its follow-up",
             "3": "the remedy (HDA Set off the package, SRK, HDA Set back) and the release, watched", "4": "probe 14's part 2 after its release"}
    summary = {"probe": "P17", "stamp": STAMP, "run_plan": "docs/optimization/M1_RUN_PLAN.md, run 1b", "script": "tools/hysys_probes/hysys_cs4_srk_remedy_watch.py",
               "script_sha256": APP.get("script_sha256"), "log": os.path.basename(PATHS["log"]), "status": "started", "deadline_s": DEADLINE_S,
               "call_deadline_s": CALL_DEADLINE_S, "caps": {"column": COLUMN_CAP, "recycles": RECYCLE_CAP}, "monitor_s": MONITOR_S, "deadline_step": None,
               "outcomes": {}, "purpose_met": None,
               "oracle11": {"case": os.path.basename(PATHS["oracle11"]), "record_stamp": record["stamp"], "sha256_before": APP["sha11_before"]}}
    for k, what in steps.items():
        summary[f"step_{k}"] = {"what": what, "status": "not run"}
    return summary


def monitor_summary(summary):
    """The monitor's part of the summary: the classification of step 3's release and of the step that was running at
    the end (the step a deadline or the watchdog ended), from their own samples."""
    monitor = APP["monitor"]
    if monitor is None:
        return None
    samples, base = list(monitor.samples), APP.get("baseline_windows")
    stalled = APP.get("gone_at") or monitor.label  # the call pending when the process was killed, else the label at the end
    out = {"samples": len(samples), "sqlservr_pids": monitor.sql_pids, "label_at_end": monitor.label, "gone_at": APP.get("gone_at"),
           "release": classify(samples, base, "3.release", APP["step_deadlines"].get("3.release"))}
    returned = summary["step_3"].get("release")
    if returned is not None:  # the release returned: there is no stall there to classify
        out["release"]["release_returned_s"] = returned.get("total_s")
        out["release"]["verdict"] = f"not needed: the release returned in {returned.get('total_s')} s"
    if stalled not in ("3.release", "4.done", "close"):
        out["at_end"] = classify(samples, base, stalled, APP["step_deadlines"].get(stalled))
    return out


def purpose(summary, code):
    """The run's purpose (run plan section 2.3): it ends with 0, 7 or 8 and every step it reached has an outcome."""
    reached = [s for s in dict.fromkeys(APP["labels"]) if s in CLASSIFIED]
    missing = [s for s in reached if s not in summary["outcomes"]]
    return {"met": code in (0, 7, 8) and not missing, "reached": reached, "without_outcome": missing}


def run(session, record, summary):
    try:
        monitor = Monitor(APP["sampler"], session.own_pid, MONITOR_S)
        APP["monitor"] = monitor
        monitor.start()  # from HYSYS's start to its end (probe 15 started it after step 1)
        case, comps = step1(session, record, summary)
        step2(session, case, comps, summary)
        step3(session, case, comps, summary)
        step4(session, case, comps, summary)
    finally:
        if session.case is not None:  # not gone: a deadline that fired leaves no case to close
            try:
                with call_block(session, "close"):
                    close_case(session, session.case, "the work copy")
            except Exception as error:  # a deadline here is recorded; it must not replace how the run ended
                rec("close.error", error=f"{type(error).__name__}: {err(error)}")
                monitor = APP["monitor"]
                summary["close"] = {"error": f"{type(error).__name__}: {err(error)}",
                                    "classification": classify(list(monitor.samples), APP.get("baseline_windows"), "close", CALL_DEADLINE_S).get("verdict")
                                    if monitor is not None else None}
        if APP["monitor"] is not None:
            APP["monitor"].stop()
            summary["monitor"] = monitor_summary(summary)
        write_json(PATHS["summary"], summary)


# ------------------------------------------------------------------ the session, the watchdog, main (probe 14's)
def session_log(event, record):
    rec(f"session.{event}", **record)


def watchdog(seconds):
    """Probe 14's: after PROBE_WATCHDOG seconds kill the session's own HYSYS (its PID and start time) and leave, with the
    summary's status, the monitor's classification, the oracle's hash, the work copies and the processes written first,
    and a line on stderr. Only while the start is still pending, probe 13's rule is used instead."""
    from sketch2sim.optim.hysys import census

    time.sleep(seconds)
    pid = started = None
    killed = False
    try:
        session, table = APP["session"], APP["table"]
        pid, started = (session.own_pid, session.own_started) if session is not None else (None, None)
        found = {"recorded_pid": pid, "start_pending": APP["start_pending"]}
        if pid is None and table is not None and APP["start_pending"] and APP["start_filetime"] is not None:
            now = census(table)
            window = (APP["start_filetime"] - 10**7, APP["start_filetime"] + int(START_WINDOW_S * 10**7))
            new = {p for p in now.running - APP["listed_before"] if p in now.started and window[0] <= now.started[p] <= window[1]}
            found.update(new_in_window=sorted(new), new_running=sorted(now.running - APP["listed_before"]))
            if len(new) == 1:
                pid = min(new)
                started = now.started.get(pid)
        APP["watchdog_fired"] = {"seconds": seconds, "pid": pid, "killed": None}
        killed = bool(table.kill(pid, started)) if table is not None and pid is not None and started is not None else False
        APP["watchdog_fired"]["killed"] = killed
        try:
            rec("watchdog", seconds=seconds, pid=pid, started=started, killed=killed, label=(APP["monitor"].label if APP.get("monitor") else None),
                gone_at=APP.get("gone_at"), **found)
        except Exception:
            pass
        print(f"PROBE 17: watchdog after {seconds} s: PID {pid} killed {killed}; see {PATHS['log']}", file=sys.stderr, flush=True)
        if killed:
            deadline = time.monotonic() + 10.0
            while time.monotonic() < deadline and pid in census(table).running:
                time.sleep(0.5)
        for what, fn in (("the oracle", lambda: oracle_after("watchdog")), ("the work copies", copies_after), ("the processes", still_running)):
            try:
                APP[f"watchdog_{what}"] = fn()
            except Exception as error:
                print(f"PROBE 17: the watchdog's look at {what}: {error}", file=sys.stderr, flush=True)
        try:
            summary = APP["summary"]
            if summary is not None:
                summary["status"] = f"watchdog after {seconds} s (PID {pid} killed {killed})"
                summary["exit_code"] = 6 if APP.get("oracle11_changed") else 3
                summary["purpose_met"] = {"met": False, "why": "the watchdog ended the run"}
                summary["monitor"] = monitor_summary(summary)
                summary["work_copies"] = APP.get("watchdog_the work copies")
                summary["still_running"] = APP.get("watchdog_the processes")
                summary["oracle11"].update(sha256_after=APP["sha11_after"], unchanged=not APP["oracle11_changed"])
                write_json(PATHS["summary"], summary)
        except Exception as error:
            print(f"PROBE 17: the watchdog's summary: {error}", file=sys.stderr, flush=True)
    finally:  # whatever failed above, the run ends here
        os._exit(6 if APP.get("oracle11_changed") else 3)


def still_running():
    """Probe 14's: the running AspenHysys.exe processes after the session has quit, the entries listed before the start
    left out; anything but an empty list is printed on stderr."""
    from sketch2sim.optim.hysys import census

    table = APP["table"]
    if table is None:
        return []
    now = census(table)
    left = sorted(now.running - APP["listed_before"]) if now.error is None else f"unknown: {now.error}"
    if left:
        print(f"PROBE 17: AspenHysys.exe is still running at the exit: {left}. The probe kills only the process it started. "
              "Unless you started HYSYS yourself during the run, end it in the Task Manager.", file=sys.stderr, flush=True)
    return left


def digest(summary):
    out = {"status": summary["status"], "deadline_step": summary.get("deadline_step")}
    for k in range(1, 5):
        out[str(k)] = summary[f"step_{k}"].get("status")
    out["release"] = summary["step_3"].get("release")
    m = summary.get("monitor") or {}
    out["classification"] = {"release": (m.get("release") or {}).get("verdict"), "at_end": (m.get("at_end") or {}).get("verdict")}
    out["outcomes"] = {k: v.get("status") for k, v in summary.get("outcomes", {}).items()}
    return out


def main(table=None, dispatch=None, sampler=None):
    from sketch2sim.optim.hysys import HysysSession, SessionTimeout, StartRefused, WindowsProcessTable, census

    os.makedirs(RESULTS, exist_ok=True)
    APP["script_sha256"] = safe(lambda: sha256_of(os.path.abspath(__file__)))
    rec("start", probe="P17", visible=VISIBLE, watchdog_s=WATCHDOG_SECONDS, deadline_s=DEADLINE_S, call_deadline_s=CALL_DEADLINE_S, monitor_s=MONITOR_S,
        caps={"column": COLUMN_CAP, "recycles": RECYCLE_CAP}, results=RESULTS, python=sys.version.split()[0], stdout_note=STDOUT_NOTE, script_sha256=APP["script_sha256"])
    missing = [p for p in (PATHS["oracle11"], PATHS["oracle11_json"]) if not os.path.isfile(p)]
    if missing:
        rec("refused", reason="the probe-11 oracle or its record is missing", missing=missing)
        return 5
    try:
        record = load_record()
        APP["sha11_before"] = sha256_of(PATHS["oracle11"])
    except (OSError, ValueError, KeyError, TypeError, IndexError) as error:
        rec("refused", reason="the probe-11 record or the oracle cannot be read", error=f"{type(error).__name__}: {err(error)}")
        return 5
    try:
        APP["sampler"] = sampler if sampler is not None else WinSampler()
    except (OSError, AttributeError) as error:
        rec("refused", reason="the monitor's Win32 calls cannot be loaded", error=f"{type(error).__name__}: {err(error)}")
        return 5
    rec("oracle11", path=PATHS["oracle11"], sha256=APP["sha11_before"], record_stamp=record["stamp"], X_record=record["X"])
    summary = new_summary(record)
    APP["summary"] = summary
    write_json(PATHS["summary"], summary)
    table = table if table is not None else WindowsProcessTable()
    session = HysysSession(table, dispatch, visible=VISIBLE, log=session_log)
    APP["table"], APP["session"] = table, session
    before = census(table)
    APP["listed_before"] = before.listed if before.error is None else frozenset()
    threading.Thread(target=watchdog, args=(WATCHDOG_SECONDS,), daemon=True).start()
    code = 0
    changed = False
    try:
        APP["start_filetime"] = int((time.time() + FILETIME_EPOCH_S) * 10**7)
        APP["start_pending"] = True
        try:
            session.start()
        except StartRefused as error:
            summary["status"] = f"refused: {err(error)}"
            return 4
        except Exception:
            summary.update(status="error at the start", error=traceback.format_exc()[-1500:])
            raise
        finally:
            APP["start_pending"] = False
        rec("dispatch", pid=session.own_pid, started=session.own_started)  # the build is read in step 1, under its deadline
        try:
            run(session, record, summary)
            summary["status"] = "completed: the release returned"
            code = 0
        except SessionTimeout as timeout:
            where = APP.get("gone_at") or (APP["monitor"].label if APP["monitor"] is not None else None)
            summary["deadline_step"] = where
            summary["status"] = f"deadline in {where}: {err(timeout)}"
            for k in range(1, 5):
                if summary[f"step_{k}"].get("status") == "started":
                    summary[f"step_{k}"]["status"] = f"ended by the deadline in {where}: {err(timeout)}"
            rec("deadline", in_step=where, reason=err(timeout), cause=err(timeout.__cause__) if timeout.__cause__ else None)
            m = summary.get("monitor") or {}
            judged = (m.get("release") if where == "3.release" else m.get("at_end")) or {}
            boxes = [{"class": w.get("class"), "title": w.get("title"), "visible": w.get("visible"), "texts": [c.get("text") for c in w.get("children", [])]}
                     for w in judged.get("new_windows", [])]
            outcome(summary, where, "deadline", reason=err(timeout), classification=judged.get("verdict"), new_windows=boxes)
            write_json(PATHS["summary"], summary)
            code = 8
        except Stop as halted:
            summary["status"] = f"stopped: {halted}"
            rec("stopped", reason=str(halted))
            code = 7
        except Exception:
            APP["errors"] += 1
            tb = traceback.format_exc()
            rec("error", traceback=tb[-2500:])
            summary["status"] = "error"
            summary["error"] = tb[-1500:]
            code = 1
    except BaseException as error:  # Ctrl+C: the summary says so; the finally still quits HYSYS and checks the oracle
        if not isinstance(error, Exception):
            summary["status"] = f"interrupted: {type(error).__name__}"
        raise
    finally:
        APP["end_steps"] = True
        try:
            rec("summary", **digest(summary))
        finally:
            try:
                session.quit()
            except Exception as error:
                APP["quit_failed"] = f"{type(error).__name__}: {err(error)}"
                rec("quit.error", error=APP["quit_failed"])
                print(f"PROBE 17: {error}", file=sys.stderr, flush=True)
                summary["status"] = f"{summary['status']}; the session's own HYSYS could not be ended"
            left = still_running()
            changed = oracle_after("after HYSYS has gone")
            summary["work_copies"] = copies_after()
            summary["still_running"] = left
            summary["oracle11"].update(sha256_after=APP["sha11_after"], unchanged=not APP["oracle11_changed"])
            fired = APP["watchdog_fired"]
            if fired:
                summary["status"] = f"watchdog after {fired['seconds']} s (PID {fired['pid']} killed {fired['killed']}); then {summary['status']}"
            write_json(PATHS["summary"], summary)
            APP["summary_final"] = True
    if changed:
        return 6
    if APP["watchdog_fired"]:
        return 3
    return 1 if APP["quit_failed"] and code in (0, 7, 8) else code


HELP = """\
HYSYS COM probe 17 (run 1b of docs/optimization/M1_RUN_PLAN.md, section 2.3): the remedy for run 1a's message box,
on a copy of the cs4 oracle, each call bounded and watched; nothing is saved.
  1  the copy as saved     2  T-101 capped at 1000 iterations and the recycles at 20, a baseline release, E1's follow-up
  3  inside one basis change: HDA Set removed from the package's reaction sets, the package to SRK, HDA Set associated
     again (R-101's set written back once if it needs it), each call under its own deadline (120 s); then the release
     under a deadline of 330 s
  4  probe 14's part 2 after its release (the column run, the settle passes, the one retry), under the same deadline
Every COM call of the steps runs under a deadline; a monitor thread samples the HYSYS process's CPU time and windows
every 5 s, outside COM, from just after HYSYS's start to the close. Every step reached ends with an outcome.

How to run it. Close every Aspen HYSYS window first (the start check of HysysSession refuses otherwise). From the root
of the fork, with the fork's virtual environment, with stdout and stderr redirected (--stamp gives those files and the
log the same stamp):

  Git Bash
    stamp=$(date +%Y%m%d_%H%M%S)
    .venv/Scripts/python.exe -X utf8 tools/hysys_probes/hysys_cs4_srk_remedy_watch.py --stamp $stamp > tools/hysys_probes/results/probe17_${stamp}_stdout.txt 2> tools/hysys_probes/results/probe17_${stamp}_stderr.txt

The probe takes about 2 to 10 minutes in most outcomes, and at most about 21 minutes (the watchdog), predictions: HYSYS
starts (16 to 77 s), one copy is opened, and the remedy and the release end by themselves or at their deadlines.
"""

EPILOG = """\
Environment:
  PROBE_VISIBLE=1      show the HYSYS window (default: invisible, as probe 14 ran)
  PROBE_DEADLINE=<s>   step 3's release and step 4, each (default 330)
  PROBE_MONITOR_S=<s>  the monitor's interval (default 5)
  PROBE_WATCHDOG=<s>   after this many seconds (default 1200) kill the HYSYS process the session started; exit code 3

Files, all in tools\\hysys_probes\\results:
  read     probe11_cs4_oracle.hsc   copied and hashed only: never opened, never saved (sha256 before and after)
           probe11_cs4_oracle.json  the oracle's readings
  written  probe17_<stamp>.jsonl, probe17_<stamp>_summary.json   one record per step and per sample; the run in one structure
           probe17_work_main_<stamp>.hsc                       the copy HYSYS opens; git-ignored, never saved

Exit codes: 0 the release after the remedy returned and step 4 ran; 8 a deadline ended a step (deadline_step in the
summary names it); 1 an exception, or the session's own HYSYS could not be ended; 2 bad arguments; 3 the watchdog; 4 the
start check refused; 5 an input is missing or unreadable; 6 the probe-11 oracle changed; 7 a stop: a step's outcome is not
the one the next step needs. The exit code and whether the run met its purpose (every reached step has an outcome) are
written into the log's done record and the summary.
"""


def stamp_type(text):
    try:
        datetime.strptime(text, "%Y%m%d_%H%M%S")
    except ValueError:
        raise argparse.ArgumentTypeError(f"{text!r} is not a stamp of the form YYYYMMDD_HHMMSS") from None
    return text


def parse_args(argv=None):
    """--help ends here, before any file is written. --stamp replaces the stamp taken at start-up."""
    parser = argparse.ArgumentParser(prog="hysys_cs4_srk_remedy_watch.py", description=HELP, epilog=EPILOG, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--stamp", type=stamp_type, metavar="YYYYMMDD_HHMMSS", help="the stamp in the names of the log, the summary and the work copy (default: the time of start-up)")
    args = parser.parse_args(argv)
    if args.stamp:
        set_paths(RESULTS, args.stamp)
    if os.path.exists(PATHS["log"]):
        parser.error(f"a log with this stamp exists already: {PATHS['log']}")
    return args


def entry(argv=None):
    """The command line: parse, run main(), and settle the exit code whatever path main() left by (probe 14's); the code
    is written into the done record and the summary."""
    parse_args(argv)
    try:
        code = main()
    except BaseException as error:  # KeyboardInterrupt too: HYSYS must not be left running
        rec("fatal", traceback=traceback.format_exc()[-2500:])
        session = APP.get("session")
        if session is not None:
            try:
                session.quit()
            except Exception as quit_error:
                print(f"PROBE 17: {quit_error}", file=sys.stderr, flush=True)
        summary = APP.get("summary")
        text = None
        if summary is not None and APP.get("end_steps") and not APP.get("summary_final"):
            text = f"{summary.get('status')}; then {type(error).__name__} in the end steps"
        elif summary is not None and not APP.get("end_steps"):
            text = f"error before the run: {type(error).__name__}"
        if text is not None:
            try:
                summary["status"] = text
                write_json(PATHS["summary"], summary)
            except Exception as write_error:
                print(f"PROBE 17: the summary could not be written: {write_error}", file=sys.stderr, flush=True)
        code = 1
    if not APP["after_checked"]:
        oracle_after("end")
    if APP.get("watchdog_fired"):
        code = 3
    if APP["oracle11_changed"]:
        code = 6
    why = {0: "the release after the remedy returned and step 4 ran", 1: "an exception was logged, or the session's own HYSYS could not be ended",
           4: "not started: the start check refused", 5: "not started: an input is missing or unreadable", 6: "THE PROBE-11 ORACLE CHANGED",
           7: "stopped: a step's outcome is not the one the next step needs (the summary's outcomes)",
           8: "a deadline ended a step: see deadline_step, its outcome and the monitor's samples"}.get(code, "")
    summary = APP.get("summary")
    met = purpose(summary, code) if summary is not None else {"met": False, "why": "no summary"}
    rec("done", exit_code=code, why=why, purpose_met=met, log=PATHS["log"], summary=PATHS["summary"])
    if summary is not None:
        try:
            summary["exit_code"] = code
            summary["purpose_met"] = met
            write_json(PATHS["summary"], summary)
        except Exception as write_error:
            print(f"PROBE 17: the summary's exit code could not be written: {write_error}", file=sys.stderr, flush=True)
    if code != 0:
        print(f"PROBE 17 ended with exit code {code} ({why}): see {PATHS['log']}", file=sys.stderr, flush=True)
    return code


if __name__ == "__main__":
    sys.exit(entry())
