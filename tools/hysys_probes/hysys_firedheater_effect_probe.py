"""HYSYS COM probe 6: does an unsolved dynamic fired heater stop the rest of the case from solving?

Case A: the benzene/toluene column alone (the probe-2 recipe) -> expect CfsConverged True; read
the column-internals tuples. Case B: the same column plus a dynamic fired heater built the way
the fork builds it -> does the column still converge? Case C: a heaterop replacement for the
fired heater in the same case -> everything solves? Also: compressor efficiency change with a
CanSolve toggle, and energy-stream duty read timing after a solve.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
import time
import traceback
from datetime import datetime

import pythoncom  # noqa: F401
from win32com.client import DispatchEx

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS = os.path.join(HERE, "results")
STAMP = datetime.now().strftime("%Y%m%d_%H%M%S")
LOG_PATH = os.path.join(RESULTS, f"probe6_{STAMP}.jsonl")
PID_PATH = os.path.join(RESULTS, "hysys_pid.txt")
WATCHDOG_SECONDS = int(os.environ.get("PROBE_WATCHDOG", "900"))
T0 = time.time()
APP: dict = {"hysys": None, "pids": set()}
COMPONENTS = ["Hydrogen", "Methane", "Benzene", "Toluene"]


def rec(step, **kw):
    entry = {"t": round(time.time() - T0, 2), "step": step, **kw}
    with open(LOG_PATH, "a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, default=str, ensure_ascii=False) + "\n")
    print(f"[{entry['t']:8.2f}s] {step}: {json.dumps(kw, default=str, ensure_ascii=False)[:900]}", flush=True)


def err(error):
    return str(error).replace("\n", " ")[:200]


def hysys_pids():
    try:
        raw = subprocess.run(["tasklist", "/FI", "IMAGENAME eq AspenHysys.exe", "/FO", "CSV"], capture_output=True, timeout=30).stdout.decode("mbcs", "replace")
    except Exception:
        return set()
    return {int(line.split('","')[1]) for line in raw.splitlines() if line.startswith('"AspenHysys.exe"')}


def names(collection):
    try:
        return [str(n) for n in collection.Names]
    except Exception:
        return []


def safe(fn):
    try:
        return fn()
    except Exception as error:
        return {"error": err(error)}


def val(obj, member):
    try:
        v = getattr(obj, member)
    except Exception as error:
        return {"error": err(error)}
    if isinstance(v, (int, float, bool, str)):
        return v
    if isinstance(v, tuple):
        return list(v)
    try:
        return v.Value
    except Exception as error:
        return {"error": err(error)}


def get(obj, member, unit):
    try:
        return getattr(obj, member).GetValue(unit)
    except Exception as error:
        return {"error": err(error)}


def timed(step, fn, **kw):
    started = time.time()
    try:
        out = fn()
        rec(step, ok=True, seconds=round(time.time() - started, 3), result=out, **kw)
        return out, None
    except Exception as error:
        rec(step, ok=False, seconds=round(time.time() - started, 3), error=err(error), **kw)
        return None, error


def wait_idle(case, timeout=120.0):
    started = time.time()
    while time.time() - started < timeout:
        try:
            if not bool(case.Solver.IsSolving):
                return round(time.time() - started, 3)
        except Exception:
            pass
        time.sleep(0.05)
    return None


def set_stream(s, T, P, F, x):
    s.Temperature.SetValue(T, "C")
    s.Pressure.SetValue(P, "kPa")
    s.MolarFlow.SetValue(F, "kgmole/h")
    s.ComponentMolarFraction.SetValues(x, "")


def watchdog():
    time.sleep(WATCHDOG_SECONDS)
    rec("watchdog", message="timeout; forcing exit", pids=sorted(APP["pids"]))
    try:
        APP["hysys"].Quit()
    except Exception:
        pass
    os._exit(3)


threading.Thread(target=watchdog, daemon=True).start()


def new_case(hysys, name):
    case = None
    for attempt in range(12):
        try:
            case = hysys.SimulationCases.Add(name)
            break
        except Exception as error:
            rec("SimulationCases.Add", attempt=attempt, error=err(error))
            time.sleep(5)
    bm = case.BasisManager
    bm.StartBasisChange()
    pkg = bm.FluidPackages.Add()
    pkg.PropertyPackageName = "PengRob"
    for comp in COMPONENTS:
        pkg.Components.Add(comp)
    bm.EndBasisChange()
    return case


def build_column(fs, solver):
    solver.CanSolve = False
    col = fs.Operations.Add("T-100", "distillation")
    col.LoadColumnTemplate()
    cf = col.ColumnFlowsheet
    tray = next(cf.Operations.Item(n) for n in names(cf.Operations) if "tray" in str(cf.Operations.Item(n).TypeName).lower())
    cf.Operations.Item("Condenser").CondenserType = 1
    tray.AddFeedStream("ColFeed", 5, False)
    cfeed = fs.MaterialStreams.Item("ColFeed")
    set_stream(cfeed, 100.0, 200.0, 100.0, [0.0, 0.0, 0.5, 0.5])
    dist = fs.MaterialStreams.Add("Dist")
    btms = fs.MaterialStreams.Add("Btms")
    col.TopLiquidProduct = dist
    col.BtmLiquidProduct = btms
    tray.TopStagePressure.SetValue(180.0, "kPa")
    tray.BottomStagePressure.SetValue(200.0, "kPa")
    specs = cf.Specifications
    for n in names(specs):
        specs.Item(n).IsActive = False
    specs.Item("Reflux Ratio").GoalValue = 2.0
    specs.Item("Reflux Ratio").IsActive = True
    specs.Item("Distillate Rate").Goal.SetValue(50.0, "kgmole/h")
    specs.Item("Distillate Rate").IsActive = True
    return col, cf, tray, dist, btms


def run_column(case, cf):
    case.Solver.CanSolve = True
    wait_idle(case)
    cf.Run()
    wait_idle(case)
    return {"converged": safe(lambda: bool(cf.CfsConverged)), "iter": val(cf, "CurrentIteration"), "dof": val(cf, "DegreesOfFreedom"), "cond_kW": get(cf.EnergyStreams.Item("Q-Condenser"), "HeatFlow", "kW"), "reb_kW": get(cf.EnergyStreams.Item("Q-Reboiler"), "HeatFlow", "kW")}


def internals(case, tray):
    out = {}
    for n in names(case.UtilityObjects):
        obj = case.UtilityObjects.Item(n)
        entry = {"type": safe(lambda: str(obj.TypeName))}
        for m in ("DiameterValue", "SectionHeightValue", "TraySpacingValue", "FloodingPercentValue", "MaxFloodingPercentCalcdValue", "CalculationStatusValue", "SectionPressureDropValue", "CrossSectionAreaValue"):
            entry[m] = val(obj, m)
        out[n] = entry
    out["tray_ColumnDiameter_m"] = get(tray, "ColumnDiameter", "m")
    out["top_stage_T"] = get(tray, "TopStageTemperature", "C")
    return out


def build_fired_heater(fs):
    fh_in = fs.MaterialStreams.Add("FHIn")
    set_stream(fh_in, 200.0, 3500.0, 300.0, [0.3, 0.2, 0.0, 0.5])
    fuel = fs.MaterialStreams.Add("Fuel")
    set_stream(fuel, 25.0, 300.0, 20.0, [0.0, 1.0, 0.0, 0.0])
    fh = fs.Operations.Add("H-100", "dynamicfiredheaterop")
    fh_out = fs.MaterialStreams.Add("FHOut")
    flue = fs.MaterialStreams.Add("Flue")
    fh.RadInlet.Add(fh_in)
    fh.RadOutlet.Add(fh_out)
    fh.BurnerFeed = fuel
    fh.CombustionProduct = flue
    fh_out.Temperature.SetValue(600.0, "C")
    return fh, fh_in, fh_out, flue


def main():
    rec("start")
    before = hysys_pids()
    started = time.time()
    hysys = DispatchEx("HYSYS.Application")
    APP["hysys"] = hysys
    APP["pids"] = hysys_pids() - before
    with open(PID_PATH, "w", encoding="utf-8") as handle:
        handle.write(",".join(str(p) for p in sorted(APP["pids"])))
    rec("dispatch", seconds=round(time.time() - started, 2), new_pids=sorted(APP["pids"]))
    hysys.Visible = False

    # ---- Case A: column alone
    caseA = new_case(hysys, f"probe6A_{STAMP}")
    fsA, solA = caseA.Flowsheet, caseA.Solver
    colA, cfA, trayA, distA, btmsA = build_column(fsA, solA)
    outA = run_column(caseA, cfA)
    outA["internals"] = internals(caseA, trayA)
    rec("caseA.column_alone", result=outA)

    # add the dynamic fired heater afterwards: does the converged column stay converged, does the heater solve?
    solA.CanSolve = False
    fhA, fhA_in, fhA_out, flueA = build_fired_heater(fsA)
    solA.CanSolve = True
    wait_idle(caseA)
    time.sleep(1.0)
    rec("caseA.after_adding_fired_heater", column_converged=safe(lambda: bool(cfA.CfsConverged)), dist_T=get(distA, "Temperature", "C"), fh_out_F=get(fhA_out, "MolarFlow", "kgmole/h"), flue_F=get(flueA, "MolarFlow", "kgmole/h"), is_solving=safe(lambda: bool(solA.IsSolving)))
    rr = run_column(caseA, cfA)
    rec("caseA.column_rerun_with_fired_heater_present", result=rr)
    # change a column spec: does it re-solve with the fired heater present?
    cfA.Specifications.Item("Reflux Ratio").GoalValue = 2.5
    cfA.Run()
    wait_idle(caseA)
    rec("caseA.spec_change_with_fired_heater", converged=safe(lambda: bool(cfA.CfsConverged)), reb_kW=get(cfA.EnergyStreams.Item("Q-Reboiler"), "HeatFlow", "kW"))
    # remove the fired heater and re-run
    removed = safe(lambda: fsA.Operations.Remove("H-100"))
    wait_idle(caseA)
    rr2 = run_column(caseA, cfA)
    rec("caseA.after_removing_fired_heater", remove=removed, ops=names(fsA.Operations), result=rr2)
    caseA.Close(False)

    # ---- Case B: fired heater first, then the column (the probe-4/5 order)
    caseB = new_case(hysys, f"probe6B_{STAMP}")
    fsB, solB = caseB.Flowsheet, caseB.Solver
    solB.CanSolve = False
    fhB, fhB_in, fhB_out, flueB = build_fired_heater(fsB)
    solB.CanSolve = True
    wait_idle(caseB)
    colB, cfB, trayB, distB, btmsB = build_column(fsB, solB)
    outB = run_column(caseB, cfB)
    rec("caseB.fired_heater_then_column", result=outB, fh_out_F=get(fhB_out, "MolarFlow", "kgmole/h"))
    # replace the fired heater by a heater with an energy stream
    solB.CanSolve = False
    fsB.Operations.Remove("H-100")
    htr = fsB.Operations.Add("H-100R", "heaterop")
    q = fsB.EnergyStreams.Add("Q-H100R")
    htr.FeedStream = fhB_in
    htr.ProductStream = fhB_out
    htr.EnergyStream = q
    htr.PressureDrop.SetValue(50.0, "kPa")
    fhB_out.Temperature.SetValue(600.0, "C")
    solB.CanSolve = True
    wait_idle(caseB)
    outB2 = run_column(caseB, cfB)
    time.sleep(0.5)
    rec("caseB.heater_replacement", result=outB2, duty_kW=get(q, "HeatFlow", "kW"), duty_kW_after_wait=get(q, "HeatFlow", "kW"), H_in=get(fhB_in, "HeatFlow", "kW"), H_out=get(fhB_out, "HeatFlow", "kW"), out_T=get(fhB_out, "Temperature", "C"), ops=names(fsB.Operations))

    # ---- compressor efficiency change with a CanSolve toggle
    def compressor():
        solB.CanSolve = False
        gas = fsB.MaterialStreams.Add("Gas")
        set_stream(gas, 40.0, 2500.0, 500.0, [0.6, 0.4, 0.0, 0.0])
        comp = fsB.Operations.Add("K-100", "compressor")
        gas_out = fsB.MaterialStreams.Add("GasOut")
        w = fsB.EnergyStreams.Add("W-K100")
        comp.FeedStream = gas
        comp.ProductStream = gas_out
        comp.EnergyStream = w
        gas_out.Pressure.SetValue(3500.0, "kPa")
        solB.CanSolve = True
        wait_idle(caseB)
        out = {"power_75": get(w, "HeatFlow", "kW"), "eff": val(comp, "CompAdiabaticEffValue")}
        comp.CompAdiabaticEffValue = 80.0
        wait_idle(caseB)
        time.sleep(0.5)
        out["power_after_set_no_toggle"] = get(w, "HeatFlow", "kW")
        solB.CanSolve = False
        comp.CompAdiabaticEffValue = 85.0
        solB.CanSolve = True
        wait_idle(caseB)
        out["power_after_85_with_toggle"] = get(w, "HeatFlow", "kW")
        out["eff_readback"] = val(comp, "CompAdiabaticEffValue")
        try:
            comp.CompAdiabaticEff.SetValue(70.0, "%")
            wait_idle(caseB)
            out["power_after_70_SetValue"] = get(w, "HeatFlow", "kW")
        except Exception as error:
            out["SetValue_pct"] = err(error)
        return out

    timed("compressor_efficiency", compressor)

    started = time.time()
    try:
        hysys.Quit()
        rec("quit", ok=True)
    except Exception as error:
        rec("quit", ok=False, error=err(error))
    deadline = time.time() + 90
    alive = APP["pids"] & hysys_pids()
    while alive and time.time() < deadline:
        time.sleep(2)
        alive = APP["pids"] & hysys_pids()
    rec("exit", still_alive=sorted(alive), seconds_since_quit=round(time.time() - started, 1))
    for pid in alive:
        subprocess.run(["taskkill", "/PID", str(pid), "/F"], capture_output=True)
    return 0


if __name__ == "__main__":
    try:
        code = main()
    except Exception:
        rec("fatal", traceback=traceback.format_exc()[-1500:])
        try:
            APP["hysys"].Quit()
        except Exception:
            pass
        code = 1
    rec("done", exit_code=code, log=LOG_PATH)
    sys.exit(code)
