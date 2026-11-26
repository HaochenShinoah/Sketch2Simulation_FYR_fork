"""HYSYS COM probe 11 (P11): cs4 (HDA) completed, specified and converged once -- the GUI oracle of M1.

Plan v0.6 (docs/optimization/AGENT_STRUCTURE_PLAN.md, section 8, M1) asks for an afternoon in the GUI that
converges cs4 by hand once, which fixes the reference solve time, a spec set that converges, the recycle-closure
order and a regression .hsc that is the acceptance target of D1. Haochen asked (2026-11-13) for it to be done
through COM first, with his manual check of the saved case in the GUI afterwards. This script is that recipe,
step by step, from the fork's own build:

  input   runs/m1_cs4_oracle/fork/outputs/Toluene Hydrodealkylation.hsc (copy of the cs4_v12 build, 2026-10-24)
  data    Turton et al., Analysis, Synthesis and Design of Chemical Processes, 4th ed. (2012), ch. 1, Table 1.5
          (streams), Table 1.7 (equipment), Figure 1.5; rate law: Luyben's 2002 HYSYS HDA kinetics (probe 10)

Phases (each step logged):
  A  complete (what D0 will automate): add Benzene; remove Ethane, Propane, n-Butane, Nitrogen, Air; the HDA
     kinetic set (all six Arrhenius parameters); H-101 dynamic fired heater -> heater; R-101 conversion reactor
     -> adiabatic PFR (Heated Feed and Quench Gas both at the inlet: a PFR has no side nozzle); energy streams;
     Recycle operations at Separator Gas (RCY-1) and Column Bottoms (RCY-2), ignored at first so that their
     estimates act as fixed feeds; T-101 resized to 42 trays with its feed moved to stage 20 (DeleteFeedStream /
     AddFeedStream and E-103 re-attached). Logged negative: a NumberOfTrays write while the solver is held.
  B  specify with Turton's values; T-101 on its start-up specs (reflux ratio, distillate and vent rates); solve
     the open flowsheet once as the fork built V-101 (liquid outlet only, logged), then with a vapour outlet
     added to V-101 (V-101 Vent, zero flow)
  C  T-101 on its final specs: benzene purity 0.995 (clmcompfracspec), benzene recovery 0.99
     (clmcomprecoveryspec), condenser temperature 80 C (clmtempspec, the third spec of A3); the alternative
     third spec, a methane recovery to the vent, tried at 0.95, 0.50 and 0.70 (column test, A3); the PFR volume
     tuned to 75 % per-pass conversion (bracketed Illinois search: conversion is S-shaped in the volume)
  D  recycle sensitivities tightened to 1 (default 10); close RCY-1, then RCY-2; re-tune the volume; a guard
     (conversion within 1e-3 of 0.75, column and both recycles converged, no unknown stream); save the oracle
     and its JSON (every stream, the column duties, and the comparison with Turton's Tables 1.5 and 1.7)
  E  on reopened copies (the oracle file is never re-saved): repeatability at the oracle's inputs at the
     tightened and the default recycle setting (the acceptance tolerance), warm re-solve times; failures as E1
     meets them (release, then cf.Run() on an unconverged column): an infeasible purity at the column's
     iteration cap and at a cap of 1000, a zero-length reactor, and their recovery; the recycle-closure orders
     from Turton-valued estimates and from the schema example's placeholders

Outputs in results/: probe11_<stamp>.jsonl, probe11_cs4_oracle.hsc (kept in git, the acceptance target),
probe11_cs4_oracle.json (rewritten at the end with the phase E measurements), probe11_cs4_open_<stamp>.hsc
(open-loop checkpoint, git-ignored).
Safety: refuses to start while any AspenHysys.exe runs; quits and kills only the process it started.
"""

from __future__ import annotations

import json
import math
import os
import subprocess
import sys
import threading
import time
import traceback
from datetime import datetime

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
RESULTS = os.path.join(HERE, "results")
STAMP = datetime.now().strftime("%Y%m%d_%H%M%S")
LOG_PATH = os.path.join(RESULTS, f"probe11_{STAMP}.jsonl")
FORK_CASE = os.path.join(REPO, "runs", "m1_cs4_oracle", "fork", "outputs", "Toluene Hydrodealkylation.hsc")
ORACLE = os.path.join(RESULTS, "probe11_cs4_oracle.hsc")
ORACLE_JSON = os.path.join(RESULTS, "probe11_cs4_oracle.json")
OPEN_CK = os.path.join(RESULTS, f"probe11_cs4_open_{STAMP}.hsc")
WATCHDOG_SECONDS = int(os.environ.get("PROBE_WATCHDOG", "3600"))
VISIBLE = os.environ.get("PROBE_VISIBLE", "0") == "1"
T0 = time.time()
APP: dict = {"hysys": None, "pids": set(), "shut": False}
SENTINEL = -32767.0

# ------------------------------------------------------------------ data
LBMOL, FT, PSI = 0.45359237, 0.3048, 6.894757293168361
A1 = 3.686e6 * (LBMOL / (FT**3 * 60.0)) / PSI**1.5  # Luyben 2002, kgmole/(m3 s kPa^1.5) (probe 10)
E1 = 90800.0 * 2.326  # kJ/kgmole
EXTRAS = ["Ethane", "Propane", "n-Butane", "Nitrogen", "Air"]
D_PFR = 3.7  # m, fixed diameter (derived: L/D about 5 at the base volume); the volume is written through the length
V_BRACKET = (150.0, 240.0)  # m3, brackets 75 % conversion in the open loop (development runs, 2026-11-13)
X_TARGET = 0.75  # Turton: 108.0 of 144.0 kmol/h toluene converted per pass
SPLIT_PURGE = 299.4 / 1100.8  # purge share of the V-102 gas (Turton, derived)
SPLIT_QUENCH = 42.6 / 801.4  # quench share of the C-101 discharge (Turton, derived)
EST_S8 = {"Hydrogen": 651.9, "Methane": 438.3, "Benzene": 9.55, "Toluene": 1.05}  # Turton S8 composition
EST_S11 = {"Benzene": 1.1, "Toluene": 34.6}  # Turton S11
PURITY, RECOVERY = 0.995, 0.99
# Condenser temperature, the third spec (A3). Turton's 112 C cannot be used: it is benzene's bubble point at 2.5 bar
# (vapour pressure about 246-250 kPa), so an equilibrium partial condenser there vents nearly all the overhead
# benzene and cannot meet recovery 0.99. 80 C is a chosen value, above the cooling-water limit (30 + 10 C).
T_COND = 80.0
SENSITIVITY = 1.0  # recycle sensitivities for the final solve (HYSYS default 10; "tightened for the final solve", schemas 2)
SENS_MEMBERS = ("FlowSensitivityValue", "TempSensitivityValue", "PresSensitivityValue", "CompSensitivityValue", "EnthSensitivityValue", "VapFracSensitivityValue")
TURTON_R101 = {"D_m": 2.3, "H_m": 14.2, "vessel_m3": 59.0, "catalyst_bed_m3": 41.5}  # Table 1.7
# Turton Table 1.5: (HYSYS stream, T C, P bar, component flows kmol/h)
TURTON = {
    "S1": ("Toluene", 25, 1.90, {"Hydrogen": 0, "Methane": 0, "Benzene": 0, "Toluene": 108.7}),
    "S2": ("Toluene Feed", 59, 25.8, {"Hydrogen": 0, "Methane": 0, "Benzene": 1.0, "Toluene": 143.2}),
    "S3": ("Hydrogen", 25, 25.5, {"Hydrogen": 286.0, "Methane": 15.0, "Benzene": 0, "Toluene": 0}),
    "S4": ("Preheated Feed", 225, 25.2, {"Hydrogen": 735.4, "Methane": 317.3, "Benzene": 7.6, "Toluene": 144.0}),
    "S5": ("Recycle Gas", 41, 25.5, {"Hydrogen": 449.4, "Methane": 302.2, "Benzene": 6.6, "Toluene": 0.7}),
    "S6": ("Heated Feed", 600, 25.0, {"Hydrogen": 735.4, "Methane": 317.3, "Benzene": 7.6, "Toluene": 144.0}),
    "S7": ("Quench Gas", 41, 25.5, {"Hydrogen": 25.2, "Methane": 16.95, "Benzene": 0.37, "Toluene": 0.04}),
    "S8": ("V-102 outlet to tee (overhead)", 38, 23.9, {"Hydrogen": 651.9, "Methane": 438.3, "Benzene": 9.55, "Toluene": 1.05}),
    "S9": ("Reactor Effluent", 654, 24.0, {"Hydrogen": 652.6, "Methane": 442.3, "Benzene": 116.0, "Toluene": 36.0}),
    "S10": ("Column Feed", 90, 2.6, {"Hydrogen": 0.02, "Methane": 0.88, "Benzene": 106.3, "Toluene": 35.0}),
    "S11": ("Column Bottoms", 147, 2.8, {"Hydrogen": 0, "Methane": 0, "Benzene": 1.1, "Toluene": 34.6}),
    "S15": ("Benzene", 38, 2.3, {"Hydrogen": 0, "Methane": 0, "Benzene": 105.2, "Toluene": 0.4}),
    "S17": ("Flash Gas", 38, 2.8, {"Hydrogen": 0.67, "Methane": 3.10, "Benzene": 0.26, "Toluene": 0.03}),
    "S18": ("Liquid Feed", 38, 2.9, {"Hydrogen": 0.02, "Methane": 0.88, "Benzene": 106.3, "Toluene": 35.0}),
    "S19": ("Drum Gas", 112, 2.5, {"Hydrogen": 0.02, "Methane": 0.88, "Benzene": 0.0, "Toluene": 0.0}),
}
# the tear estimates of the schema example (MANIFEST_SCHEMAS.md section 2), for the closure-order test from a poor start
PLACEHOLDER_ESTIMATES = {
    "Separator Gas RCY": {"T": 40.0, "P": 2500.0, "F": 2000.0, "x": {"Hydrogen": 0.6, "Methane": 0.4}},
    "Column Bottoms RCY": {"T": 140.0, "P": 200.0, "F": 35.0, "x": {"Toluene": 0.95, "Benzene": 0.05}},
}
NOTES = {
    "condenser_T": "80 C is a chosen value, above the cooling-water limit (30 + 10 C). Turton's 112 C is benzene's bubble point at 2.5 bar "
                   "(vapour pressure about 246-250 kPa): an equilibrium partial condenser there vents nearly all the overhead benzene and cannot "
                   "meet recovery 0.99. At 80 C some benzene leaves with the vent and some methane dissolves in the product.",
    "reactor": "adiabatic PFR, Heated Feed and Quench Gas both at the inlet (a PFR has no side nozzle); Luyben's 2002 homogeneous rate law per "
               "unit of reactor volume (probe 10), so the volume is not comparable with Turton's catalyst bed (turton_comparison.reactor)",
    "tear_estimates": {"Separator Gas RCY": "801.4 kmol/h, 38 C, 2390 kPa, Turton S8 composition",
                       "Column Bottoms RCY": "35.7 kmol/h, 147 C, 280 kPa, Turton S11 composition"},
    "recycles": f"sensitivities {SENSITIVITY} on all six members (HYSYS default 10) and MaximumIterationsValue 100, written before closing",
    "reflux": "HYSYS's Reflux Ratio is reflux / (distillate + vent); Turton's 1.75 is L/D on 42 real trays (turton_comparison.reflux)",
}
# Turton Table 1.7 duties (kW, derived from MJ/h) for the units the model has
TURTON_DUTY_KW = {"Q-P-101AB": 14.2, "Q-E-101": 4219.0, "Q-H-101": 7511.0, "Q-C-101AB": 49.1, "Q-E-102": 12961.0, "Q-E-103": 293.0, "Q-E-105": 301.0,
                  "Q-Condenser": 2315.3, "Q-Reboiler": 2512.5}  # E-104 8335 MJ/h, E-106 9045 MJ/h


# ------------------------------------------------------------------ harness (probe 10's, trimmed)
def rec(step, **kw):
    entry = {"t": round(time.time() - T0, 2), "step": step, **kw}
    with open(LOG_PATH, "a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, default=str, ensure_ascii=False) + "\n")
    print(f"[{entry['t']:8.2f}s] {step}: {json.dumps(kw, default=str, ensure_ascii=False)[:700]}", flush=True)
    return entry


def err(error):
    return str(error).replace("\n", " ")[:300]


def safe(fn):
    try:
        return fn()
    except Exception as error:
        return {"error": err(error)}


def num(value):
    try:
        v = float(value)
    except Exception:
        return None
    if math.isnan(v) or v <= SENTINEL + 1.0:
        return None
    return v


def plain(value):
    if isinstance(value, (bool, int, float, str)) or value is None:
        return value
    if isinstance(value, (tuple, list)):
        return [plain(v) for v in value]
    return str(value)


def names(collection):
    try:
        return [str(n) for n in collection.Names]
    except Exception:
        return []


def try_assign(obj, member, value):
    try:
        setattr(obj, member, value)
        res = "ok"
    except Exception as error:
        res = err(error)
    back = safe(lambda: getattr(obj, member))
    return {"write": res, "readback": back if isinstance(back, dict) else plain(back)}


def hysys_pids():
    try:
        done = subprocess.run(["tasklist", "/FI", "IMAGENAME eq AspenHysys.exe", "/FO", "CSV"], capture_output=True, timeout=30)
    except Exception:
        return None
    if done.returncode != 0:
        return None
    raw = done.stdout.decode("mbcs", "replace")
    return {int(line.split('","')[1]) for line in raw.splitlines() if line.startswith('"AspenHysys.exe"')}


def recorded_alive():
    now = hysys_pids()
    return set(APP["pids"]) if now is None else APP["pids"] & now


def kill_recorded(pids):
    for pid in sorted(pids):
        subprocess.run(["taskkill", "/F", "/FI", f"PID eq {pid}", "/FI", "IMAGENAME eq AspenHysys.exe"], capture_output=True, timeout=60)


def watchdog():
    time.sleep(WATCHDOG_SECONDS)
    alive = recorded_alive()
    rec("watchdog", recorded=sorted(APP["pids"]), alive=sorted(alive))
    kill_recorded(alive)
    os._exit(3)


def shutdown():
    if APP["shut"]:
        return
    APP["shut"] = True
    hysys = APP["hysys"]
    if hysys is None:
        rec("exit", note="HYSYS was never dispatched")
        return
    started = time.time()
    try:
        hysys.Quit()
        rec("quit", ok=True)
    except Exception as error:
        rec("quit", ok=False, error=err(error))
    deadline = time.time() + 90
    alive = recorded_alive()
    while alive and time.time() < deadline:
        time.sleep(2)
        alive = recorded_alive()
    kill_recorded(alive)
    rec("exit", recorded=sorted(APP["pids"]), killed=sorted(alive), seconds_since_quit=round(time.time() - started, 1))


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
    started = time.perf_counter()
    while time.perf_counter() - started < timeout:
        try:
            if not bool(solver.IsSolving):
                return round(time.perf_counter() - started, 3)
        except Exception:
            return None
        time.sleep(0.1)
    return -1.0


def resolve(case, label):
    """Release the solver and wait until it is idle; time the call and the wait."""
    t = time.perf_counter()
    case.Solver.CanSolve = True
    call = time.perf_counter() - t
    idle = wait_idle(case.Solver)
    return {"label": label, "call_s": round(call, 3), "idle_s": idle, "total_s": round(time.perf_counter() - t, 3)}


def save(case, path, label):
    """SaveAs with the solver free. A precaution: one development save made with the solver held after structural
    changes wrote no file (2026-11-13, not logged), while held saves of the unmodified case did write."""
    case.Solver.CanSolve = True
    out = {"path": path}
    for how in ("SaveAs", "SaveCopyAs"):
        if os.path.exists(path):
            os.remove(path)
        try:
            case.SaveAs(path) if how == "SaveAs" else case.SaveCopyAs(path, True)
            out[how] = "returned"
        except Exception as error:
            out[how] = err(error)
        t = time.time()
        while time.time() - t < 10 and not os.path.exists(path):
            time.sleep(0.25)
        if os.path.exists(path):
            out.update(size=os.path.getsize(path), by=how)
            break
    rec(f"{label}.save", **out)
    if "size" not in out:
        raise RuntimeError(f"could not save {path}")


def open_case(hysys, path, label):
    started = time.perf_counter()
    case = hysys.SimulationCases.Open(path)
    safe(lambda: case.Activate())
    rec("open", label=label, path=path, seconds=round(time.perf_counter() - started, 2))
    return case


# ------------------------------------------------------------------ model helpers
def frac(comps, flows):
    tot = sum(flows.values())
    return [flows.get(c, 0.0) / tot for c in comps]


def set_stream(s, T=None, P=None, F=None, x=None):
    out = {}
    if T is not None:
        out["T"] = safe(lambda: (s.Temperature.SetValue(T, "C"), "ok")[1])
    if P is not None:
        out["P"] = safe(lambda: (s.Pressure.SetValue(P, "kPa"), "ok")[1])
    if F is not None:
        out["F"] = safe(lambda: (s.MolarFlow.SetValue(F, "kgmole/h"), "ok")[1])
    if x is not None:
        out["x"] = safe(lambda: (s.ComponentMolarFraction.SetValues(x, ""), "ok")[1])
    return out


def pfr_volume(op, volume):
    n = float(op.NumberOfTubes) or 1.0
    op.TubeLengthValue = volume / (math.pi / 4.0 * D_PFR**2 * n)


def conversion(case, comps):
    S = case.Flowsheet.MaterialStreams
    i = comps.index("Toluene")

    def tol(n):
        v = [num(x) for x in S.Item(n).ComponentMolarFlowValue]
        return None if v[i] is None else v[i] * 3600.0

    a, b, c = tol("Heated Feed"), tol("Quench Gas"), tol("Reactor Effluent")
    return None if None in (a, b, c) else (a + b - c) / (a + b)


def tune_volume(case, comps, r101, lo, hi, target=X_TARGET, tol=1e-4, tries=14):
    """Illinois (bracketed regula falsi) on X(V) - target; every step logs the recycles' iterations."""
    hist = []
    fs = case.Flowsheet

    def x_at(v):
        case.Solver.CanSolve = False
        pfr_volume(r101, v)
        timing = resolve(case, "volume")
        x = conversion(case, comps)
        rc = {n: safe(lambda n=n: plain(fs.Operations.Item(n).IterationNumberValue)) for n in ("RCY-1", "RCY-2")} if "RCY-1" in names(fs.Operations) else {}
        hist.append({"V": round(float(r101.TotalVolumeValue), 4), "X": x, **timing, "recycle_iterations": rc})
        return x

    f_lo, f_hi = x_at(lo) - target, x_at(hi) - target
    side = 0
    for _ in range(tries):
        if f_lo * f_hi > 0:
            hist.append({"error": "target not bracketed"})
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
    return hist


def column_run(cf, solver, label):
    t = time.perf_counter()
    res = {"label": label, "run": safe(lambda: (cf.Run(), "ok")[1])}
    res["idle"] = wait_idle(solver)
    res["s"] = round(time.perf_counter() - t, 3)
    res["converged"] = safe(lambda: bool(cf.CfsConverged))
    res["iterations"] = safe(lambda: plain(cf.CurrentIteration))
    res["active"] = names(cf.ActiveSpecifications)
    res["specs"] = {n: {"current": safe(lambda n=n: plain(cf.Specifications.Item(n).CurrentValue)), "goal": safe(lambda n=n: plain(cf.Specifications.Item(n).GoalValue))} for n in names(cf.ActiveSpecifications)}
    return res


def recycle_state(fs, name):
    r = fs.Operations.Item(name)
    return {"ignored": safe(lambda: plain(r.IsIgnored)), "convergence": safe(lambda: plain(r.RecycleConvergence)), "iterations": safe(lambda: plain(r.IterationNumberValue)),
            "max": safe(lambda: plain(r.MaximumIterationsValue)), "sensitivities": {m.replace("SensitivityValue", ""): safe(lambda m=m: plain(getattr(r, m))) for m in SENS_MEMBERS}}


def set_sensitivities(fs, value, max_iterations):
    out = {}
    for name in ("RCY-1", "RCY-2"):
        r = fs.Operations.Item(name)
        out[name] = {m: try_assign(r, m, value)["write"] for m in SENS_MEMBERS}
        out[name]["MaximumIterationsValue"] = try_assign(r, "MaximumIterationsValue", max_iterations)["write"]
    return out


def tear_states(case, comps):
    S = case.Flowsheet.MaterialStreams
    return {n: {"F": safe(lambda n=n: num(S.Item(n).MolarFlow.GetValue("kgmole/h"))), "T": safe(lambda n=n: num(S.Item(n).Temperature.GetValue("C")))}
            for n in ("Separator Gas", "Separator Gas RCY", "Column Bottoms", "Column Bottoms RCY")}


def unknown_streams(fs):
    return sorted(n for n in names(fs.MaterialStreams) if num(safe(lambda n=n: fs.MaterialStreams.Item(n).MolarFlow.GetValue("kgmole/h"))) is None)


def close_recycles(case, order, label, comps):
    fs = case.Flowsheet
    steps = []
    for name in order:
        case.Solver.CanSolve = False
        fs.Operations.Item(name).IsIgnored = False
        t = resolve(case, f"close {name}")
        cf = fs.Operations.Item("T-101 Benzene Column").ColumnFlowsheet
        steps.append({"recycle": name, **t, "state": recycle_state(fs, name), "column": safe(lambda: bool(cf.CfsConverged)), "unknown": unknown_streams(fs),
                      "conversion": conversion(case, comps), "tears": tear_states(case, comps)})
        rec(f"{label}.close", **steps[-1])
    return steps


def snapshot(case, comps):
    """Every stream, every energy stream, the reactor, the column and the recycles."""
    fs = case.Flowsheet
    O = fs.Operations
    r101 = O.Item("R-101 Reactor")
    cf = O.Item("T-101 Benzene Column").ColumnFlowsheet
    tray = cf.Operations.Item("Main Tower")
    duties = {n: safe(lambda n=n: num(fs.EnergyStreams.Item(n).HeatFlow.GetValue("kW"))) for n in names(fs.EnergyStreams)}
    for n in ("Q-Condenser", "Q-Reboiler"):  # column-internal; listed in cf.FeedStreams (cs4 inspection), tried in cf.EnergyStreams first
        q = safe(lambda n=n: num(cf.EnergyStreams.Item(n).HeatFlow.GetValue("kW")))
        duties[n] = q if not isinstance(q, dict) else safe(lambda n=n: num(cf.FeedStreams.Item(n).HeatFlow.GetValue("kW")))
    return {
        "components": comps,
        "streams": {n: stream_state(fs.MaterialStreams.Item(n), comps) for n in names(fs.MaterialStreams)},
        "duties_kW": duties,
        "reactor": {"conversion": conversion(case, comps), "V_m3": safe(lambda: num(r101.TotalVolume.GetValue("m3"))), "L_m": safe(lambda: num(r101.TubeLengthValue)),
                    "D_m": safe(lambda: num(r101.TubeDiameterValue)), "dP_kPa": safe(lambda: num(r101.PressureDropValue))},
        "column": {"converged": safe(lambda: bool(cf.CfsConverged)), "trays": safe(lambda: plain(tray.NumberOfTrays)), "feed_stages": names(tray.FeedStages),
                   "top_kPa": safe(lambda: num(tray.TopStagePressure.GetValue("kPa"))), "bottom_kPa": safe(lambda: num(tray.BottomStagePressure.GetValue("kPa"))),
                   "active": names(cf.ActiveSpecifications),
                   "specs": {n: {"type": safe(lambda n=n: str(cf.Specifications.Item(n).TypeName)), "active": safe(lambda n=n: plain(cf.Specifications.Item(n).IsActive)),
                                 "current": safe(lambda n=n: plain(cf.Specifications.Item(n).CurrentValue))} for n in names(cf.Specifications)},
                   "condenser_T_C": safe(lambda: num(cf.Operations.Item("Condenser").VesselTemperature.GetValue("C")))},
        "recycles": {n: recycle_state(fs, n) for n in ("RCY-1", "RCY-2")},
        "unknown_streams": unknown_streams(fs),
    }


def compare_turton(snap):
    rows = {}
    for sid, (name, T, P, flows) in TURTON.items():
        s = snap["streams"].get(name, {})
        mine = s.get("flows_kgmole_h") if isinstance(s.get("flows_kgmole_h"), dict) else {}
        rows[sid] = {"stream": name, "T_C": [T, s.get("T_C")], "P_bar": [P, None if not isinstance(s.get("P_kPa"), float) else s["P_kPa"] / 100.0],
                     "F_kgmole_h": [round(sum(flows.values()), 2), s.get("F_kgmole_h")], "flows": {c: [flows.get(c, 0.0), mine.get(c)] for c in snap["components"]}}
    duties = {k: [v, snap["duties_kW"].get(k)] for k, v in TURTON_DUTY_KW.items()}
    v = snap["reactor"].get("V_m3")
    reactor = {"turton_R101": TURTON_R101, "oracle_V_m3": v,
               "ratio_to_vessel": (v / TURTON_R101["vessel_m3"]) if isinstance(v, float) else None,
               "ratio_to_catalyst_bed": (v / TURTON_R101["catalyst_bed_m3"]) if isinstance(v, float) else None,
               "why": "Luyben's homogeneous (thermal) rate law, written per unit of reactor volume, against Turton's catalytic bed; and the quench mixed at the PFR inlet"}
    sp = snap["column"]["specs"]

    def kmol_h(name):
        v = sp.get(name, {}).get("current")
        return v * 3600.0 if isinstance(v, float) else None  # draw and flow specs read back in kgmole/s

    L, D, vent = kmol_h("Reflux Rate"), kmol_h("Distillate Rate"), kmol_h("Ovhd Vap Rate")
    reflux = {"reflux_kmol_h": L, "distillate_kmol_h": D, "vent_kmol_h": vent, "hysys_reflux_ratio": sp.get("Reflux Ratio", {}).get("current"),
              "L_over_D_plus_vent": (L / (D + vent)) if None not in (L, D, vent) else None, "L_over_D": (L / D) if None not in (L, D) else None,
              "turton_L_over_D": 1.75, "note": "the reflux returns subcooled from the 80 C condenser"}
    return {"streams": rows, "duties_kW": duties, "reactor": reactor, "reflux": reflux}


# ------------------------------------------------------------------ phases
def phase_a(hysys):
    case = open_case(hysys, FORK_CASE, "fork build")
    solver = case.Solver
    solver.CanSolve = False
    bm = case.BasisManager
    pkg = bm.FluidPackages.Item(0)
    out = {"components_before": names(pkg.Components)}
    bm.StartBasisChange()
    try:
        out["add_benzene"] = safe(lambda: (pkg.Components.Add("Benzene"), "ok")[1])
        out["remove"] = {c: safe(lambda c=c: (pkg.Components.Remove(c), "ok")[1]) for c in EXTRAS}
        rpm = bm.ReactionPackageManager
        rset = rpm.ReactionSets.Add("HDA Set")
        rxn = rpm.Reactions.Add("HDA", "kineticrxn")
        for comp in ("Toluene", "Hydrogen", "Benzene", "Methane"):
            rxn.Reactants.Add(comp)
        r = {"stoich": try_assign(rxn, "ReactantStoichCoefValue", (-1.0, -1.0, 1.0, 1.0)), "fwd": try_assign(rxn, "ComponentForwardOrderValue", (1.0, 0.5, 0.0, 0.0)),
             "rev": try_assign(rxn, "ComponentReverseOrderValue", (0.0, 0.0, 0.0, 0.0))}
        rset.ActiveReactions.Add("HDA")
        r["basis"] = try_assign(rxn, "Basis", 2)  # rbPartialPressBasis
        r["units"] = {"BasisUnits": safe(lambda: str(rxn.BasisUnits)), "RateUnits": safe(lambda: str(rxn.RateUnits))}
        for member, value in (("ForwardFrequencyFactor", A1), ("ForwardActivationEnergy", E1), ("ForwardTemperatureExponent", 0.0),
                              ("ReverseFrequencyFactor", 0.0), ("ReverseActivationEnergy", E1), ("ReverseTemperatureExponent", 0.0)):
            r[member] = try_assign(rxn, member, value)
        r["phase"] = try_assign(rxn, "ReactionPhase", 0)  # ptVapourPhase, written last
        out["reaction"] = r
        rset.AssociateFluidPackage(pkg)
    finally:
        bm.EndBasisChange()
    out["components_after"] = names(pkg.Components)
    rec("A.basis", **out)

    fs = case.Flowsheet
    S, O = fs.MaterialStreams, fs.Operations
    rm = {op: safe(lambda op=op: (O.Remove(op), "ok")[1]) for op in ("H-101 Feed Heater", "Burner mixer to H-101", "R-101 Reactor")}
    rm.update({"stream " + s: safe(lambda s=s: (S.Remove(s), "ok")[1]) for s in ("Fuel gas", "Air", "Burner feed to H-101", "Combustion Products")})
    rm["energy E-R-101 Reactor"] = safe(lambda: (fs.EnergyStreams.Remove("E-R-101 Reactor"), "ok")[1])
    rec("A.removed", **rm)

    att = {}
    h101 = O.Add("H-101 Feed Heater", "heaterop")
    att["H-101 feed"] = try_assign(h101, "FeedStream", S.Item("Preheated Feed"))
    att["H-101 product"] = try_assign(h101, "ProductStream", S.Item("Heated Feed"))
    r101 = O.Add("R-101 Reactor", "pfreactorop")
    att["R-101 feeds"] = [safe(lambda n=n: (r101.Feeds.Add(S.Item(n)), "ok")[1]) for n in ("Heated Feed", "Quench Gas")]
    att["R-101 product"] = try_assign(r101, "Product", S.Item("Reactor Effluent"))
    att["R-101 set"] = try_assign(r101, "ReactionSet", bm.ReactionPackageManager.ReactionSets.Item("HDA Set"))
    att["R-101 set name"] = safe(lambda: str(r101.ReactionSet.name))
    for unit in ("P-101AB Toluene Feed Pumps", "E-101 Feed Preheater", "H-101 Feed Heater", "C-101AB Recycle Gas Compressor", "E-102 Reactor Effluent Cooler", "E-103 Tower Feed Heater", "E-105 Product Cooler"):
        att["energy " + unit] = try_assign(O.Item(unit), "EnergyStream", fs.EnergyStreams.Add("Q-" + unit.split()[0]))
    v101 = O.Item("V-101 Toluene Storage Drum")
    rec("A.substituted", **att)  # V-101's vapour outlet is added in phase B, after a logged solve without it

    tears = {}
    comp = O.Item("C-101AB Recycle Gas Compressor")
    est1 = S.Add("Separator Gas RCY")
    tears["C-101 feed"] = try_assign(comp, "FeedStream", est1)
    rcy1 = O.Add("RCY-1", "recycle")
    tears["RCY-1 feed"] = try_assign(rcy1, "FeedStream", S.Item("Separator Gas"))
    tears["RCY-1 product"] = try_assign(rcy1, "ProductStream", est1)
    tears["V-101 remove bottoms"] = safe(lambda: (v101.Feeds.Remove(S.Item("Column Bottoms")), "ok")[1])
    est2 = S.Add("Column Bottoms RCY")
    tears["V-101 add estimate"] = safe(lambda: (v101.Feeds.Add(est2), "ok")[1])
    rcy2 = O.Add("RCY-2", "recycle")
    tears["RCY-2 feed"] = try_assign(rcy2, "FeedStream", S.Item("Column Bottoms"))
    tears["RCY-2 product"] = try_assign(rcy2, "ProductStream", est2)
    tears["ignore"] = {n: try_assign(O.Item(n), "IsIgnored", True) for n in ("RCY-1", "RCY-2")}
    rec("A.tears", **tears)

    col = O.Item("T-101 Benzene Column")
    cf = col.ColumnFlowsheet
    tray = cf.Operations.Item("Main Tower")
    c = {"trays_before": safe(lambda: plain(tray.NumberOfTrays)), "feed_before": names(tray.FeedStages)}
    solver.CanSolve = False
    c["trays_written_while_held"] = try_assign(tray, "NumberOfTrays", 42)  # logged negative: read back unchanged
    solver.CanSolve = True  # nothing is specified yet, so releasing the solver solves nothing
    c["trays_after_release"] = safe(lambda: plain(tray.NumberOfTrays))
    c["trays"] = try_assign(tray, "NumberOfTrays", 42)
    c["feed_after_resize"] = names(tray.FeedStages)
    c["delete_feed"] = safe(lambda: (tray.DeleteFeedStream(cf.FeedStreams.Item("Column Feed")), "ok")[1])
    c["add_feed"] = safe(lambda: (tray.AddFeedStream("Column Feed", 20, False), "ok")[1])
    c["E-103 product"] = try_assign(O.Item("E-103 Tower Feed Heater"), "ProductStream", S.Item("Column Feed"))
    c["feed_stages"] = names(tray.FeedStages)
    c["column_feeds"] = names(col.AttachedFeeds)
    rec("A.column", **c)
    return case


def phase_b(case):
    solver = case.Solver
    solver.CanSolve = False
    fs = case.Flowsheet
    S, O = fs.MaterialStreams, fs.Operations
    comps = names(case.BasisManager.FluidPackages.Item(0).Components)
    out = {
        "S1": set_stream(S.Item("Toluene"), 25.0, 190.0, 108.7, frac(comps, {"Toluene": 1.0})),
        "S3": set_stream(S.Item("Hydrogen"), 25.0, 2550.0, 301.0, frac(comps, {"Hydrogen": 286.0, "Methane": 15.0})),
        "RCY-1 estimate": set_stream(S.Item("Separator Gas RCY"), 38.0, 2390.0, 801.4, frac(comps, EST_S8)),
        "RCY-2 estimate": set_stream(S.Item("Column Bottoms RCY"), 147.0, 280.0, 35.7, frac(comps, EST_S11)),
        "P-101 outlet": set_stream(S.Item("Toluene Feed"), P=2580.0),
        "P-101 efficiency": try_assign(O.Item("P-101AB Toluene Feed Pumps"), "AdiabaticEfficiencyValue", 75.0),
    }
    for unit, dp, stream, T in (("E-101 Feed Preheater", 30.0, "Preheated Feed", 225.0), ("H-101 Feed Heater", 20.0, "Heated Feed", 600.0),
                                ("E-102 Reactor Effluent Cooler", 10.0, "Cooled Reactor Effluent", 38.0), ("E-103 Tower Feed Heater", 30.0, "Column Feed", 90.0),
                                ("E-105 Product Cooler", 20.0, "Benzene", 38.0)):
        out[unit] = {"dP": safe(lambda unit=unit, dp=dp: (O.Item(unit).PressureDrop.SetValue(dp, "kPa"), "ok")[1]), "T": set_stream(S.Item(stream), T=T)}
    r101 = O.Item("R-101 Reactor")
    out["R-101 dP"] = try_assign(r101, "PressureDropValue", 100.0)
    out["R-101 D"] = try_assign(r101, "TubeDiameterValue", D_PFR)
    out["R-101 L"] = safe(lambda: (pfr_volume(r101, V_BRACKET[1]), r101.TubeLengthValue)[1])
    tee1, tee2 = O.Item("Tee from V-102 (overhead)"), O.Item("Tee from C-101AB")
    out["tee V-102"] = {"products": names(tee1.AttachedProducts), **try_assign(tee1, "SplitsValue", tuple((SPLIT_PURGE if n == "S16" else 1.0 - SPLIT_PURGE) for n in names(tee1.AttachedProducts)))}
    out["C-101 outlet"] = set_stream(S.Item("C-101A/B outlet to tee"), P=2550.0)
    out["C-101 efficiency"] = try_assign(O.Item("C-101AB Recycle Gas Compressor"), "CompAdiabaticEffValue", 75.0)
    out["tee C-101"] = {"products": names(tee2.AttachedProducts), **try_assign(tee2, "SplitsValue", tuple((SPLIT_QUENCH if n == "Quench Gas" else 1.0 - SPLIT_QUENCH) for n in names(tee2.AttachedProducts)))}
    v103 = O.Item("V-103 Low-Pressure Phase Separator")
    out["V-103 letdown"] = safe(lambda: (v103.VesselPressureDrop.SetValue(2090.0, "kPa"), "ok")[1])  # 2390 -> 300 kPa
    out["V-101 dP"] = safe(lambda: (O.Item("V-101 Toluene Storage Drum").VesselPressureDrop.SetValue(0.0, "kPa"), "ok")[1])
    out["V-102 dP"] = safe(lambda: (O.Item("V-102 High-Pressure Phase Separator").VesselPressureDrop.SetValue(0.0, "kPa"), "ok")[1])
    rec("B.units", **out)
    cf = O.Item("T-101 Benzene Column").ColumnFlowsheet
    tray = cf.Operations.Item("Main Tower")
    specs = cf.Specifications
    c = {"top": safe(lambda: (tray.TopStagePressure.SetValue(250.0, "kPa"), "ok")[1]), "bottom": safe(lambda: (tray.BottomStagePressure.SetValue(280.0, "kPa"), "ok")[1])}
    for n in names(specs):
        specs.Item(n).IsActive = False
    c["RR"] = safe(lambda: (setattr(specs.Item("Reflux Ratio"), "GoalValue", 2.0), "ok")[1])
    c["D"] = safe(lambda: (specs.Item("Distillate Rate").Goal.SetValue(105.6, "kgmole/h"), "ok")[1])
    c["V"] = safe(lambda: (specs.Item("Ovhd Vap Rate").Goal.SetValue(1.0, "kgmole/h"), "ok")[1])
    for n in ("Reflux Ratio", "Distillate Rate", "Ovhd Vap Rate"):
        specs.Item(n).IsActive = True
    c["active"] = names(cf.ActiveSpecifications)
    rec("B.column_startup_specs", **c)
    # logged negative: the fork's build attaches only V-101's liquid outlet; solve once so, then add the vapour outlet
    v101 = O.Item("V-101 Toluene Storage Drum")
    first = resolve(case, "open flowsheet, V-101 without a vapour outlet")
    rec("B.solve_without_V101_vent", solve=first, V101_products=names(v101.AttachedProducts), drum_liquid_F=safe(lambda: num(S.Item("Drum Liquid").MolarFlow.GetValue("kgmole/h"))),
        unknown=unknown_streams(fs))
    solver.CanSolve = False
    vent = try_assign(v101, "VapourProduct", S.Add("V-101 Vent"))
    solve = resolve(case, "open flowsheet")
    run = column_run(cf, solver, "start-up specs")
    rec("B.solve", V101_vent=vent, solve=solve, column=run, unknown=unknown_streams(fs), conversion=conversion(case, comps))
    return comps


def phase_c(case, comps):
    solver = case.Solver
    fs = case.Flowsheet
    S, O = fs.MaterialStreams, fs.Operations
    cf = O.Item("T-101 Benzene Column").ColumnFlowsheet
    specs = cf.Specifications
    new = {}

    def add(name, kind, component=None, draw=None, goal=None):
        try:
            sp = specs.Add(name, kind)
        except Exception as error:
            new[name] = {"add": err(error)}
            return None
        new[name] = {"add": "ok", "type": safe(lambda: str(sp.TypeName))}
        if component:
            new[name]["component"] = safe(lambda: (sp.IncludedComponents.Add(component), "ok")[1])
        if draw:
            new[name]["draw"] = safe(lambda: (setattr(sp, "SpecifiedDraw", cf.MaterialStreams.Item(draw)), "ok")[1])
        if goal is not None:
            new[name]["goal"] = safe(lambda: (setattr(sp, "GoalValue", goal), "ok")[1])
        return sp

    add("Benzene Purity", "clmcompfracspec", "Benzene", "Benzene Product", PURITY)
    add("Benzene Recovery", "clmcomprecoveryspec", "Benzene", "Benzene Product", RECOVERY)
    tsp = add("Condenser Temperature", "clmtempspec")
    if tsp is not None:
        new["Condenser Temperature"]["stage"] = safe(lambda: (setattr(tsp, "SpecifiedStage", cf.Operations.Item("Condenser").SeparationStage), "ok")[1])
        new["Condenser Temperature"]["stage_readback"] = safe(lambda: str(tsp.SpecifiedStage.name))
        new["Condenser Temperature"]["goal"] = safe(lambda: (tsp.Goal.SetValue(T_COND, "C"), "ok")[1])
    add("Methane to Vent", "clmcomprecoveryspec", "Methane", "Drum Gas", 0.95)
    for n in names(specs):
        specs.Item(n).IsActive = False
    rec("C.specs_added", **new)

    def with_third(third, goal=None, label=None):
        if goal is not None:
            specs.Item(third).GoalValue = goal
        for n in names(specs):
            specs.Item(n).IsActive = n in ("Benzene Purity", "Benzene Recovery", third)
        res = column_run(cf, solver, label or f"final specs with {third}")
        res.update(third=third, goal=safe(lambda: plain(specs.Item(third).GoalValue)), dof=safe(lambda: plain(cf.DegreesOfFreedom)),
                   reflux_ratio=safe(lambda: plain(specs.Item("Reflux Ratio").CurrentValue)),
                   T_condenser=safe(lambda: num(cf.Operations.Item("Condenser").VesselTemperature.GetValue("C"))),
                   vent=stream_state(S.Item("Drum Gas"), comps), product=stream_state(S.Item("Benzene Product"), comps))
        rec("C.third_spec", **res)
        return res

    trials = [with_third("Condenser Temperature", label="final specs, condenser 80 C (open loop, before the volume is tuned)")]
    r101 = O.Item("R-101 Reactor")
    hist = tune_volume(case, comps, r101, *V_BRACKET)
    rec("C.volume", history=hist, L=safe(lambda: r101.TubeLengthValue), column=safe(lambda: bool(cf.CfsConverged)))
    trials.append(with_third("Condenser Temperature", label="condenser 80 C at 75 % conversion"))
    # the methane recovery the condenser-temperature solution already gives: a feasible goal for the alternative spec
    vent_read = safe(lambda: plain(specs.Item("Methane to Vent").CurrentValue)) if "Methane to Vent" in names(specs) else None
    vent = {}
    if "Methane to Vent" in names(specs):
        # 0.95 is expected to be infeasible with purity 0.995 and recovery 0.99 at 250 kPa: about 10 kmol/h of benzene
        # would have to leave with the vent, against the 1.06 kmol/h the recovery allows (review of 2026-11-13). 0.70 is
        # tried from the converged 0.50 state, near the estimated ceiling of about 0.73; 0.50 again before the return.
        vent["0.95"] = with_third("Methane to Vent", 0.95, "methane recovery to the vent 0.95 (expected infeasible)")
        vent["0.50"] = with_third("Methane to Vent", 0.50, "methane recovery to the vent 0.50 (below the value read at 80 C)")
        vent["0.70"] = with_third("Methane to Vent", 0.70, "methane recovery to the vent 0.70 (from the converged 0.50 state)")
        vent["0.50 again"] = with_third("Methane to Vent", 0.50, "methane recovery to the vent 0.50 again")
    trials.append(with_third("Condenser Temperature", label="back to the condenser temperature"))
    a3 = {"condenser_temperature": trials[1].get("converged"), "methane_recovery_read_at_80C": vent_read,
          "methane_to_vent": {k: {"converged": v.get("converged"), "s": v.get("s"), "iterations": v.get("iterations"), "T_condenser": v.get("T_condenser")} for k, v in vent.items()},
          "methane_to_vent_0.95_note": "an infeasible goal with purity 0.995 and recovery 0.99, not a weakness of the spec type",
          "final": trials[-1].get("converged")}
    rec("C.A3", **a3)
    return a3


def guard(snap):
    """The oracle is saved only in the state D1 will be held to (review of 2026-11-13: a missed bracket or an
    unclosed loop would otherwise be saved as the acceptance target with exit code 0)."""
    problems = []
    x = snap["reactor"]["conversion"]
    if not isinstance(x, float) or abs(x - X_TARGET) > 1e-3:
        problems.append(f"conversion {x} is not within 1e-3 of {X_TARGET}")
    if snap["column"]["converged"] is not True:
        problems.append("T-101 is not converged")
    for n, r in snap["recycles"].items():
        if r.get("convergence") != 1:
            problems.append(f"{n} convergence is {r.get('convergence')}")
    if snap["unknown_streams"]:
        problems.append(f"unknown streams {snap['unknown_streams']}")
    return problems


def write_oracle_json(payload):
    with open(ORACLE_JSON, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=1, default=str, ensure_ascii=False)


def phase_d(case, comps):
    fs = case.Flowsheet
    save(case, OPEN_CK, "D.open_checkpoint")  # recycles still ignored, at HYSYS's default sensitivities
    case.Solver.CanSolve = False
    writes = set_sensitivities(fs, SENSITIVITY, 100)
    rec("D.sensitivities", value=SENSITIVITY, max_iterations=100, writes=writes, readback={n: recycle_state(fs, n) for n in ("RCY-1", "RCY-2")})
    steps = close_recycles(case, ["RCY-1", "RCY-2"], "D", comps)
    r101 = fs.Operations.Item("R-101 Reactor")
    rec("D.closed", V_m3=safe(lambda: num(r101.TotalVolume.GetValue("m3"))), conversion=conversion(case, comps), recycles={n: recycle_state(fs, n) for n in ("RCY-1", "RCY-2")},
        tears=tear_states(case, comps))
    hist = tune_volume(case, comps, r101, 180.0, 220.0)
    rec("D.volume", history=hist, recycles={n: recycle_state(fs, n) for n in ("RCY-1", "RCY-2")})
    snap = snapshot(case, comps)
    problems = guard(snap)
    rec("D.guard", ok=not problems, problems=problems)
    if problems:
        raise RuntimeError("the oracle state fails the guard, so it is not saved: " + "; ".join(problems))
    save(case, ORACLE, "D.oracle")
    comparison = compare_turton(snap)
    payload = {"probe": "P11", "stamp": STAMP, "case": os.path.basename(ORACLE), "source_build": FORK_CASE, "recipe": "tools/hysys_probes/hysys_cs4_oracle.py",
               "data": "Turton et al. 4th ed. (2012) ch. 1, Tables 1.5 and 1.7; Luyben 2002 HDA kinetics (probe 10)", "notes": NOTES,
               "close_steps": steps, "volume_tuning": hist, "snapshot": snap, "turton_comparison": comparison}
    write_oracle_json(payload)
    rec("D.oracle", json=ORACLE_JSON, conversion=snap["reactor"]["conversion"], volume=snap["reactor"]["V_m3"], column=snap["column"]["converged"],
        recycles=snap["recycles"], unknown=snap["unknown_streams"], duties_kW=comparison["duties_kW"], reflux=comparison["reflux"])
    return snap, payload


def warm_returns(case, comps, setting):
    """Moves away from the oracle's inputs and back: H-101 outlet 605, 600, 595, 600 C, then the volume x1.02, x1,
    x0.98, x1. Each return to the oracle's inputs reads the conversion again, so the spread of those readings is
    the repeatability a 'matches the oracle' test can ask for at this recycle setting."""
    fs = case.Flowsheet
    O = fs.Operations
    cf = O.Item("T-101 Benzene Column").ColumnFlowsheet
    r101 = O.Item("R-101 Reactor")
    heated = fs.MaterialStreams.Item("Heated Feed")
    v_base = float(r101.TotalVolumeValue)
    rows = []
    for kind, value in (("T", 605.0), ("T", 600.0), ("T", 595.0), ("T", 600.0), ("V", 1.02), ("V", 1.0), ("V", 0.98), ("V", 1.0)):
        case.Solver.CanSolve = False
        if kind == "T":
            heated.Temperature.SetValue(value, "C")
        else:
            pfr_volume(r101, v_base * value)
        t = resolve(case, f"H-101 outlet {value} C" if kind == "T" else f"volume x{value}")
        t.update(setting=setting, kind=kind, value=value, at_oracle_inputs=value in (600.0, 1.0), conversion=conversion(case, comps),
                 column=safe(lambda: bool(cf.CfsConverged)), rcy={n: recycle_state(fs, n) for n in ("RCY-1", "RCY-2")})
        rows.append(t)
        rec("E.warm", **t)
    return rows, v_base


def readings_at_inputs(first, rows):
    xs = ([first] if isinstance(first, float) else []) + [r["conversion"] for r in rows if r["at_oracle_inputs"] and isinstance(r["conversion"], float)]
    out = {"X": xs}
    if xs:
        out.update(min=min(xs), max=max(xs), spread=max(xs) - min(xs))
    return out


def column_point(case, comps, change, label):
    """One evaluation as E1 runs it (plan section 7): hold, write, release and wait, then cf.Run() only on a column
    that is not converged. point_s is the whole cost of the point: both attempts when the release fails."""
    fs = case.Flowsheet
    cf = fs.Operations.Item("T-101 Benzene Column").ColumnFlowsheet
    case.Solver.CanSolve = False
    change()
    t = resolve(case, label)
    t["after_release"] = {"converged": safe(lambda: bool(cf.CfsConverged)), "iterations": safe(lambda: plain(cf.CurrentIteration))}
    col = column_run(cf, case.Solver, f"cf.Run() after the release ({label})") if t["after_release"]["converged"] is not True else None
    t.update(column=col, attempts=1 if col is None else 2, point_s=round(t["total_s"] + (col["s"] if col else 0.0), 3), converged=safe(lambda: bool(cf.CfsConverged)),
             column_cap=safe(lambda: plain(cf.MaximumIterations)), conversion=conversion(case, comps), rcy={n: recycle_state(fs, n) for n in ("RCY-1", "RCY-2")},
             unknown=len(unknown_streams(fs)))
    rec("E.fail", **t)
    return t


def order_test(hysys, comps, label, order, sensitivity, max_iterations, estimates=None, column_cap=None):
    """Close the recycles of the open checkpoint in one order (None: both at once)."""
    c2 = open_case(hysys, OPEN_CK, f"open checkpoint ({label})")
    fs = c2.Flowsheet
    cf = fs.Operations.Item("T-101 Benzene Column").ColumnFlowsheet
    c2.Solver.CanSolve = False
    setup = {"sensitivity": sensitivity, "max_iterations": max_iterations, "writes": set_sensitivities(fs, sensitivity, max_iterations)}
    if column_cap is not None:
        setup["column_cap"] = try_assign(cf, "MaximumIterations", column_cap)
    if estimates:
        setup["estimates"] = {n: set_stream(fs.MaterialStreams.Item(n), e["T"], e["P"], e["F"], frac(comps, e["x"])) for n, e in estimates.items()}
    if order is None:
        for n in ("RCY-1", "RCY-2"):
            fs.Operations.Item(n).IsIgnored = False
        t = resolve(c2, label)
        steps = [{**t, "rcy": {n: recycle_state(fs, n) for n in ("RCY-1", "RCY-2")}, "column": safe(lambda: bool(cf.CfsConverged)), "conversion": conversion(c2, comps),
                  "tears": tear_states(c2, comps)}]
        rec("E.order.close", **steps[-1])
    else:
        steps = close_recycles(c2, order, "E.order", comps)
    res = {"setup": setup, "steps": steps, "solve_s": round(sum(s["total_s"] for s in steps), 3), "conversion": conversion(c2, comps),
           "V_m3": safe(lambda: num(fs.Operations.Item("R-101 Reactor").TotalVolume.GetValue("m3"))), "column": safe(lambda: bool(cf.CfsConverged)),
           "recycles": {n: recycle_state(fs, n) for n in ("RCY-1", "RCY-2")}, "tears": tear_states(c2, comps)}
    rec("E.order", label=label, **res)
    c2.Close(False)
    return res


def phase_e(hysys, comps, payload):
    """Measurements on reopened copies; the oracle file is never re-saved. The oracle's JSON gets the measurements
    in two steps (after the failures, after the closure orders), so a watchdog stop keeps the first part."""
    out = {}
    case = open_case(hysys, ORACLE, "oracle (measurements)")
    fs = case.Flowsheet
    O = fs.Operations
    cf = O.Item("T-101 Benzene Column").ColumnFlowsheet
    r101 = O.Item("R-101 Reactor")
    first = conversion(case, comps)
    out["reopened"] = {"conversion": first, "column": safe(lambda: bool(cf.CfsConverged)), "recycles": {n: recycle_state(fs, n) for n in ("RCY-1", "RCY-2")}}
    rec("E.reopened", **out["reopened"])

    # repeatability at the oracle's inputs, first at the saved (tightened) recycle setting, then at HYSYS's default
    tight, v_base = warm_returns(case, comps, f"sensitivity {SENSITIVITY}")
    case.Solver.CanSolve = False
    rec("E.sensitivities", value=10.0, writes=set_sensitivities(fs, 10.0, 100))
    default, _ = warm_returns(case, comps, "sensitivity 10 (HYSYS default)")
    slope = {}
    for name, rows in (("tightened", tight), ("default", default)):
        x = {r["value"]: r["conversion"] for r in rows if r["kind"] == "V"}
        if isinstance(x.get(1.02), float) and isinstance(x.get(0.98), float):
            slope[name] = (x[1.02] - x[0.98]) / (0.04 * v_base)
    out["warm"] = tight + default
    out["acceptance_tolerance"] = {
        "tightened": readings_at_inputs(first, tight), "default": readings_at_inputs(None, default), "dX_dV_per_m3": slope, "V_base_m3": v_base,
        "how": "every return to the oracle's inputs (H-101 outlet 600 C, the oracle's volume) after a move away; 'tightened' includes the reading on reopening",
    }
    rec("E.acceptance_tolerance", **out["acceptance_tolerance"])

    # failures, as E1 would meet them, at the default recycle setting the search uses (schemas 2)
    fails = []
    pur = cf.Specifications.Item("Benzene Purity")
    fails.append(column_point(case, comps, lambda: setattr(pur, "GoalValue", 0.99999), "purity 0.99999 (infeasible)"))
    fails.append(column_point(case, comps, lambda: setattr(pur, "GoalValue", PURITY), f"purity {PURITY} restored"))
    cap = {"read": safe(lambda: plain(cf.MaximumIterations))}
    cap["write_1000"] = try_assign(cf, "MaximumIterations", 1000)
    cap["writable"] = num(cap["write_1000"].get("readback")) == 1000.0
    if cap["writable"]:
        fails.append(column_point(case, comps, lambda: setattr(pur, "GoalValue", 0.99999), "purity 0.99999 (infeasible), column cap 1000"))
        fails.append(column_point(case, comps, lambda: setattr(pur, "GoalValue", PURITY), f"purity {PURITY} restored, column cap 1000"))
        cap["restore"] = try_assign(cf, "MaximumIterations", cap["read"])
    rec("E.column_cap", **cap)
    fails.append(column_point(case, comps, lambda: setattr(r101, "TubeLengthValue", 0.0), "tube length 0"))
    fails.append(column_point(case, comps, lambda: pfr_volume(r101, v_base), "tube length restored"))
    case.Close(False)
    out.update(fails=fails, column_cap=cap)
    payload["acceptance_tolerance"] = out["acceptance_tolerance"]
    payload["measurements"] = {"reopened": out["reopened"], "warm_solve_s": [w["total_s"] for w in out["warm"]], "fails": fail_summary(fails), "column_cap": cap,
                               "log": os.path.basename(LOG_PATH)}
    write_oracle_json(payload)

    # closure orders from the open checkpoint: Turton-valued estimates (phase D's order was RCY-1 then RCY-2), then the
    # schema example's placeholders (MANIFEST_SCHEMAS.md section 2: 2000 kmol/h at 40 C for RCY-1), at max_iterations 20
    orders = {"turton estimates": {}, "schema placeholders": {}}
    for label, order in (("RCY-2 then RCY-1", ["RCY-2", "RCY-1"]), ("both at once", None)):
        orders["turton estimates"][label] = order_test(hysys, comps, f"Turton estimates, {label}", order, SENSITIVITY, 100)
    cap_low = 1000 if cap["writable"] else None
    for label, order in (("RCY-1 then RCY-2", ["RCY-1", "RCY-2"]), ("RCY-2 then RCY-1", ["RCY-2", "RCY-1"]), ("both at once", None)):
        orders["schema placeholders"][label] = order_test(hysys, comps, f"schema placeholders, {label}", order, 10.0, 20, PLACEHOLDER_ESTIMATES, cap_low)
    out["orders"] = orders
    payload["measurements"]["orders"] = order_summary(orders)
    write_oracle_json(payload)
    return out


def fail_summary(fails):
    return [{"label": f["label"], "release_s": f["total_s"], "column_run_s": (f["column"] or {}).get("s"), "attempts": f["attempts"], "point_s": f["point_s"],
             "converged": f["converged"], "column_cap": f["column_cap"]} for f in fails]


def order_summary(orders):
    return {group: {k: {"conversion": v["conversion"], "column": v["column"], "solve_s": v["solve_s"],
                        "recycles": {n: {"convergence": r["convergence"], "iterations": r["iterations"]} for n, r in v["recycles"].items()}}
                    for k, v in rows.items()} for group, rows in orders.items()}


def main():
    os.makedirs(RESULTS, exist_ok=True)
    rec("start", visible=VISIBLE, watchdog_s=WATCHDOG_SECONDS, fork_case=FORK_CASE)
    before = hysys_pids()
    if before is None or before:
        rec("refused", reason="an AspenHysys.exe process is already running (or tasklist failed)", pids=sorted(before or []))
        return 4
    if not os.path.exists(FORK_CASE):
        rec("refused", reason="the fork's cs4 build is missing; copy C:/work/Archive/outputs/cs4_v12 into runs/m1_cs4_oracle/fork/outputs")
        return 5
    threading.Thread(target=watchdog, daemon=True).start()
    from win32com.client import DispatchEx

    summary = {}
    try:
        started = time.time()
        hysys = DispatchEx("HYSYS.Application")
        APP["hysys"] = hysys
        new = set()
        for _ in range(5):
            new = (hysys_pids() or set()) - before
            if new:
                break
            time.sleep(2)
        APP["pids"] = new if len(new) == 1 else set()
        hysys.Visible = VISIBLE
        rec("dispatch", seconds=round(time.time() - started, 1), pids=sorted(new), build=safe(lambda: str(hysys.ProgramBuild)))
        case = phase_a(hysys)
        comps = phase_b(case)
        summary["A3"] = phase_c(case, comps)
        snap, payload = phase_d(case, comps)
        summary["oracle"] = {"conversion": snap["reactor"]["conversion"], "V_m3": snap["reactor"]["V_m3"], "column": snap["column"]["converged"],
                             "recycles": snap["recycles"], "unknown": snap["unknown_streams"]}
        case.Close(False)
        e = phase_e(hysys, comps, payload)  # also adds the measurements to the oracle's JSON (the .hsc is not touched)
        summary["reopened"] = e["reopened"]
        summary["acceptance_tolerance"] = e["acceptance_tolerance"]
        summary["warm_solve_s"] = [w["total_s"] for w in e["warm"]]
        summary["fails"] = fail_summary(e["fails"])
        summary["column_cap"] = e["column_cap"]
        summary["orders"] = order_summary(e["orders"])
    finally:
        rec("summary", **summary)
        shutdown()
    return 0


if __name__ == "__main__":
    try:
        code = main()
    except BaseException:
        rec("fatal", traceback=traceback.format_exc()[-2500:])
        shutdown()
        code = 1
    rec("done", exit_code=code, log=LOG_PATH)
    sys.exit(code)
