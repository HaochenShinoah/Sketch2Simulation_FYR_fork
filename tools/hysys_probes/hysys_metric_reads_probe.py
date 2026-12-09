"""HYSYS COM probe 4: the read paths the metrics engine needs, plus Recycle and Adjust semantics.

Covers what probes 1-3 and the literature left open: fired-heater duty (the fork's facts say
dynamicfiredheaterop has no EnergyStream member), air-cooler duty, compressor and pump power,
heat-exchanger UA / duty / LMTD reads, material-stream enthalpy flow (HeatFlow) for energy
balances, the column-internals utility object (diameter), the Recycle sensitivity members'
default values (multipliers or absolute?), and whether an Adjust block re-solves on its own
when its target changes. One JSON line per step in results/probe4_<stamp>.jsonl.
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
os.makedirs(RESULTS, exist_ok=True)
STAMP = datetime.now().strftime("%Y%m%d_%H%M%S")
LOG_PATH = os.path.join(RESULTS, f"probe4_{STAMP}.jsonl")
PID_PATH = os.path.join(RESULTS, "hysys_pid.txt")
WATCHDOG_SECONDS = int(os.environ.get("PROBE_WATCHDOG", "900"))
T0 = time.time()
APP: dict = {"hysys": None, "pids": set()}
COMPONENTS = ["Hydrogen", "Methane", "Benzene", "Toluene", "H2O"]
SKIP = {"QueryInterface", "AddRef", "Release", "GetTypeInfoCount", "GetTypeInfo", "GetIDsOfNames", "Invoke", "Application", "Parent", "IsValid", "OpenStorage", "UniqueID", "TaggedName", "Moniker", "TypeName", "VisibleTypeName", "GetUserVariable", "CreateUserVariable", "name", "SimulationCase", "Flowsheet", "Classification", "ClassificationName", "CalcLevel", "IsIgnored", "FluidPackage", "CreateFluid", "AttachedFeeds", "AttachedProducts", "AttachedLogicalOps"}


def rec(step, **kw):
    entry = {"t": round(time.time() - T0, 2), "step": step, **kw}
    with open(LOG_PATH, "a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, default=str, ensure_ascii=False) + "\n")
    print(f"[{entry['t']:8.2f}s] {step}: {json.dumps(kw, default=str, ensure_ascii=False)[:700]}", flush=True)


def err(error):
    return str(error).replace("\n", " ")[:200]


def hysys_pids():
    try:
        raw = subprocess.run(["tasklist", "/FI", "IMAGENAME eq AspenHysys.exe", "/FO", "CSV"], capture_output=True, timeout=30).stdout.decode("mbcs", "replace")
    except Exception:
        return set()
    return {int(line.split('","')[1]) for line in raw.splitlines() if line.startswith('"AspenHysys.exe"')}


def member_table(obj, keys=None):
    try:
        info = obj._oleobj_.GetTypeInfo()
        attr = info.GetTypeAttr()
        out = {}
        for i in range(attr.cFuncs):
            desc = info.GetFuncDesc(i)
            name = info.GetNames(desc.memid)[0]
            if name in SKIP or name.startswith("Curve"):
                continue
            if keys and not any(k.lower() in name.lower() for k in keys):
                continue
            out.setdefault(name, []).append({1: "method", 2: "get", 4: "put", 8: "putref"}.get(desc.invkind, "?"))
        return out
    except Exception as error:
        return {"<error>": [err(error)]}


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


def read_var(obj, member, unit=None):
    try:
        var = getattr(obj, member)
        if unit is not None:
            return var.GetValue(unit)
        return var.Value
    except Exception as error:
        return {"error": err(error)}


def watchdog():
    time.sleep(WATCHDOG_SECONDS)
    rec("watchdog", message="timeout; forcing exit", pids=sorted(APP["pids"]))
    try:
        APP["hysys"].Quit()
    except Exception:
        pass
    os._exit(3)


threading.Thread(target=watchdog, daemon=True).start()


def main():
    rec("start", watchdog_s=WATCHDOG_SECONDS)
    before = hysys_pids()
    started = time.time()
    hysys = DispatchEx("HYSYS.Application")
    APP["hysys"] = hysys
    APP["pids"] = hysys_pids() - before
    with open(PID_PATH, "w", encoding="utf-8") as handle:
        handle.write(",".join(str(p) for p in sorted(APP["pids"])))
    rec("dispatch", seconds=round(time.time() - started, 2), new_pids=sorted(APP["pids"]))
    hysys.Visible = False
    case = None
    for attempt in range(12):
        try:
            case = hysys.SimulationCases.Add(f"probe4_{STAMP}")
            break
        except Exception as error:
            rec("SimulationCases.Add", attempt=attempt, error=err(error))
            time.sleep(5)
    if case is None:
        return 2
    bm = case.BasisManager
    bm.StartBasisChange()
    pkg = bm.FluidPackages.Add()
    pkg.PropertyPackageName = "PengRob"
    for comp in COMPONENTS:
        pkg.Components.Add(comp)
    bm.EndBasisChange()
    fs = case.Flowsheet
    solver = case.Solver
    rec("basis", components=names(pkg.Components))
    solver.CanSolve = False

    # ---------------------------------------------------------------- compressor + pump + heat exchanger + air cooler
    gas = fs.MaterialStreams.Add("Gas")
    set_stream(gas, 40.0, 2500.0, 500.0, [0.6, 0.4, 0.0, 0.0, 0.0])
    comp = fs.Operations.Add("K-100", "compressor")
    gas_out = fs.MaterialStreams.Add("GasOut")
    w_comp = fs.EnergyStreams.Add("W-K100")
    comp.FeedStream = gas
    comp.ProductStream = gas_out
    comp.EnergyStream = w_comp
    gas_out.Pressure.SetValue(3500.0, "kPa")
    rec("members.compressor", table=member_table(comp, ["effic", "power", "duty", "energy", "ratio", "head", "polytropic", "adiabatic", "press", "speed"]))

    liq = fs.MaterialStreams.Add("Liq")
    set_stream(liq, 30.0, 200.0, 100.0, [0.0, 0.0, 0.5, 0.5, 0.0])
    pump = fs.Operations.Add("P-100", "pumpop")
    liq_out = fs.MaterialStreams.Add("LiqOut")
    w_pump = fs.EnergyStreams.Add("W-P100")
    pump.FeedStream = liq
    pump.ProductStream = liq_out
    pump.EnergyStream = w_pump
    liq_out.Pressure.SetValue(1200.0, "kPa")
    rec("members.pump", table=member_table(pump, ["effic", "power", "duty", "energy", "head", "press", "work"]))

    hot_in = fs.MaterialStreams.Add("HotIn")
    set_stream(hot_in, 200.0, 1200.0, 100.0, [0.0, 0.0, 0.5, 0.5, 0.0])
    cold_in = fs.MaterialStreams.Add("ColdIn")
    set_stream(cold_in, 30.0, 1200.0, 150.0, [0.0, 0.0, 0.5, 0.5, 0.0])
    hex_ = fs.Operations.Add("E-100", "heatexop")
    hot_out = fs.MaterialStreams.Add("HotOut")
    cold_out = fs.MaterialStreams.Add("ColdOut")
    hex_.TubeSideFeed = hot_in
    hex_.TubeSideProduct = hot_out
    hex_.ShellSideFeed = cold_in
    hex_.ShellSideProduct = cold_out
    rec("members.heatex", table=member_table(hex_, ["ua", "duty", "lmtd", "area", "delta", "press", "minimum", "approach", "spec", "ft", "shell", "tube"]))
    hex_spec = {}
    for label, fn in (
        ("TubeSidePressureDrop.SetValue", lambda: hex_.TubeSidePressureDrop.SetValue(20.0, "kPa")),
        ("ShellSidePressureDrop.SetValue", lambda: hex_.ShellSidePressureDrop.SetValue(20.0, "kPa")),
        ("TubeSideDeltaP.SetValue", lambda: hex_.TubeSideDeltaP.SetValue(20.0, "kPa")),
        ("ShellSideDeltaP.SetValue", lambda: hex_.ShellSideDeltaP.SetValue(20.0, "kPa")),
        ("HotOut.Temperature=120", lambda: hot_out.Temperature.SetValue(120.0, "C")),
    ):
        try:
            fn()
            hex_spec[label] = "ok"
        except Exception as error:
            hex_spec[label] = err(error)
    rec("heatex.spec_tries", result=hex_spec)

    ac_in = fs.MaterialStreams.Add("ACIn")
    set_stream(ac_in, 150.0, 1000.0, 100.0, [0.0, 0.0, 0.5, 0.5, 0.0])
    ac = fs.Operations.Add("AC-100", "aircoolerop")
    ac_out = fs.MaterialStreams.Add("ACOut")
    ac.FeedStream = ac_in
    ac.ProductStream = ac_out
    rec("members.aircooler", table=member_table(ac, ["duty", "ua", "air", "fan", "delta", "press", "energy", "heat", "temperature", "outlet", "inlet"]))
    ac_spec = {}
    for label, fn in (
        ("ACOut.Temperature=60", lambda: ac_out.Temperature.SetValue(60.0, "C")),
        ("PressureDrop.SetValue", lambda: ac.PressureDrop.SetValue(20.0, "kPa")),
        ("AirInletTemperature.SetValue", lambda: ac.AirInletTemperature.SetValue(25.0, "C")),
        ("AirOutletTemperature.SetValue", lambda: ac.AirOutletTemperature.SetValue(45.0, "C")),
        ("OverallUA.SetValue", lambda: ac.OverallUA.SetValue(50000.0, "kJ/C-h")),
    ):
        try:
            fn()
            ac_spec[label] = "ok"
        except Exception as error:
            ac_spec[label] = err(error)
    rec("aircooler.spec_tries", result=ac_spec)

    # ---------------------------------------------------------------- fired heater
    fh_in = fs.MaterialStreams.Add("FHIn")
    set_stream(fh_in, 200.0, 3500.0, 300.0, [0.3, 0.2, 0.0, 0.5, 0.0])
    fuel = fs.MaterialStreams.Add("Fuel")
    set_stream(fuel, 25.0, 300.0, 20.0, [0.0, 1.0, 0.0, 0.0, 0.0])
    fh = fs.Operations.Add("H-100", "dynamicfiredheaterop")
    fh_out = fs.MaterialStreams.Add("FHOut")
    flue = fs.MaterialStreams.Add("Flue")
    fh_conn = {}
    for label, fn in (
        ("RadInlet.Add", lambda: fh.RadInlet.Add(fh_in)),
        ("RadOutlet.Add", lambda: fh.RadOutlet.Add(fh_out)),
        ("BurnerFeed=", lambda: setattr(fh, "BurnerFeed", fuel)),
        ("CombustionProduct=", lambda: setattr(fh, "CombustionProduct", flue)),
    ):
        try:
            fn()
            fh_conn[label] = "ok"
        except Exception as error:
            fh_conn[label] = err(error)
    rec("firedheater.connect", result=fh_conn, feeds=names(fh.AttachedFeeds), products=names(fh.AttachedProducts))
    rec("members.firedheater", table=member_table(fh, ["duty", "heat", "fuel", "effic", "excess", "air", "energy", "temperature", "press", "flue", "stack", "fire", "absorb", "release"]))
    fh_spec = {}
    for label, fn in (
        ("FHOut.Temperature=600", lambda: fh_out.Temperature.SetValue(600.0, "C")),
        ("Flue.Temperature=400", lambda: flue.Temperature.SetValue(400.0, "C")),
        ("Flue.Pressure=101", lambda: flue.Pressure.SetValue(101.3, "kPa")),
    ):
        try:
            fn()
            fh_spec[label] = "ok"
        except Exception as error:
            fh_spec[label] = err(error)
    rec("firedheater.spec_tries", result=fh_spec)

    # ---------------------------------------------------------------- solve everything
    def release():
        solver.CanSolve = True
        return {"waited_s": wait_idle(case)}

    timed("solve.release", release)

    def reads():
        out = {}
        out["compressor_power_kW"] = safe(lambda: w_comp.HeatFlow.GetValue("kW"))
        out["compressor_members"] = {m: read_var(comp, m) for m in ("AdiabaticEfficiencyValue", "PolytropicEfficiencyValue", "EnergyValue", "AdiabaticHeadValue", "PolytropicHeadValue", "PressureRatioValue", "DutyValue")}
        out["gas_out_T_C"] = safe(lambda: gas_out.Temperature.GetValue("C"))
        out["pump_power_kW"] = safe(lambda: w_pump.HeatFlow.GetValue("kW"))
        out["pump_members"] = {m: read_var(pump, m) for m in ("AdiabaticEfficiencyValue", "EnergyValue", "WorkValue", "DeltaPValue", "DutyValue")}
        out["hex"] = {"UA_kJ_C_h": read_var(hex_, "UA", "kJ/C-h"), "UAValue": read_var(hex_, "UAValue"), "Duty_kW": read_var(hex_, "Duty", "kW"), "DutyValue": read_var(hex_, "DutyValue"), "LMTD_C": read_var(hex_, "LMTD", "C"), "LMTDValue": read_var(hex_, "LMTDValue"), "MinApproach": read_var(hex_, "MinimumApproachValue"), "hot_out_T": safe(lambda: hot_out.Temperature.GetValue("C")), "cold_out_T": safe(lambda: cold_out.Temperature.GetValue("C")), "Ft": read_var(hex_, "FtFactorValue")}
        out["aircooler"] = {"Duty_kW": read_var(ac, "Duty", "kW"), "DutyValue": read_var(ac, "DutyValue"), "OverallUA": read_var(ac, "OverallUAValue"), "AirOutletT": read_var(ac, "AirOutletTemperatureValue"), "AirFlow": read_var(ac, "AirMassFlowValue"), "out_T": safe(lambda: ac_out.Temperature.GetValue("C"))}
        h_in = safe(lambda: fh_in.HeatFlow.GetValue("kW"))
        h_out = safe(lambda: fh_out.HeatFlow.GetValue("kW"))
        out["firedheater"] = {"FHOut_T": safe(lambda: fh_out.Temperature.GetValue("C")), "FHOut_known": safe(lambda: bool(fh_out.Temperature.IsKnown)), "stream_H_in_kW": h_in, "stream_H_out_kW": h_out,
                              "process_duty_kW": (h_out - h_in) if isinstance(h_in, float) and isinstance(h_out, float) else None,
                              "members": {m: read_var(fh, m) for m in ("HeatDutyValue", "DutyValue", "AbsorbedDutyValue", "HeatReleaseValue", "FuelHeatValue", "TotalDutyValue", "EfficiencyValue", "FiredDutyValue", "RadiantDutyValue")},
                              "flue_T": safe(lambda: flue.Temperature.GetValue("C")), "flue_flow": safe(lambda: flue.MolarFlow.GetValue("kgmole/h")), "flue_x": safe(lambda: [round(float(v), 4) for v in flue.ComponentMolarFractionValue])}
        out["stream_enthalpy_members"] = member_table(gas, ["heatflow", "enthalpy", "massheat", "molarenthalpy"])
        return out

    timed("reads", reads)

    # ---------------------------------------------------------------- column internals object + recycle + adjust
    solver.CanSolve = False
    col = fs.Operations.Add("T-100", "distillation")
    col.LoadColumnTemplate()
    cf = col.ColumnFlowsheet
    tray = next(cf.Operations.Item(n) for n in names(cf.Operations) if "tray" in str(cf.Operations.Item(n).TypeName).lower())
    cf.Operations.Item("Condenser").CondenserType = 1
    tray.AddFeedStream("ColFeed", 5, False)
    cfeed = fs.MaterialStreams.Item("ColFeed")
    set_stream(cfeed, 100.0, 200.0, 100.0, [0.0, 0.0, 0.5, 0.5, 0.0])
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
    solver.CanSolve = True
    wait_idle(case)
    cf.Run()
    wait_idle(case)
    rec("column", converged=safe(lambda: bool(cf.CfsConverged)), utility_objects=names(case.UtilityObjects))

    def internals():
        out = {}
        for n in names(case.UtilityObjects):
            obj = case.UtilityObjects.Item(n)
            out[n] = {"type": safe(lambda: str(obj.TypeName)), "members": member_table(obj, ["diam", "flood", "height", "spacing", "section", "calc", "status", "run", "mode", "dp", "pressure"])}
            out[n]["reads"] = {m: read_var(obj, m) for m in ("DiameterValue", "FloodingValue", "MaxFloodingValue", "SectionHeightValue", "TraySpacingValue", "CalculationStatusValue", "StatusValue")}
            try:
                obj.Calculate()
                out[n]["Calculate()"] = "ok"
            except Exception as error:
                out[n]["Calculate()"] = err(error)
            try:
                out[n]["section_names"] = names(obj.SectionNames) if hasattr(obj, "SectionNames") else None
            except Exception as error:
                out[n]["section_names"] = err(error)
        out["tray_diameter_m"] = safe(lambda: tray.ColumnDiameter.GetValue("m"))
        return out

    timed("column.internals", internals)

    def recycle_defaults():
        solver.CanSolve = False
        rcy_in = fs.MaterialStreams.Add("RcyIn")
        rcy_out = fs.MaterialStreams.Add("RcyOut")
        rcy = fs.Operations.Add("RCY-1", "recycle")
        rcy.FeedStream = rcy_in
        rcy.ProductStream = rcy_out
        out = {m: read_var(rcy, m) for m in ("FlowSensitivityValue", "TempSensitivityValue", "PresSensitivityValue", "CompSensitivityValue", "EnthSensitivityValue", "VapFracSensitivityValue", "MaximumIterationsValue", "RecycleAccelType", "SimRecycleType", "WegsteinCountValue", "WegsteinMinBoundValue", "WegsteinMaxBoundValue", "UseComponentSensitivities")}
        out["members_with_sens"] = member_table(rcy, ["sens", "toler", "accel", "wegstein", "iter", "restart", "type"])
        try:
            rcy.FlowSensitivityValue = 20.0
            out["set_FlowSensitivityValue=20"] = "ok"
            out["readback"] = read_var(rcy, "FlowSensitivityValue")
        except Exception as error:
            out["set_FlowSensitivityValue=20"] = err(error)
        solver.CanSolve = True
        return out

    timed("recycle.sensitivity_defaults", recycle_defaults)

    def adjust_behaviour():
        # feed -> heater -> product; adjust the feed temperature so that the product temperature hits a target
        solver.CanSolve = False
        a_in = fs.MaterialStreams.Add("AdjIn")
        set_stream(a_in, 50.0, 500.0, 100.0, [0.0, 0.0, 0.5, 0.5, 0.0])
        heater = fs.Operations.Add("E-ADJ", "heaterop")
        a_out = fs.MaterialStreams.Add("AdjOut")
        q = fs.EnergyStreams.Add("Q-ADJ")
        heater.FeedStream = a_in
        heater.ProductStream = a_out
        heater.EnergyStream = q
        heater.PressureDrop.SetValue(0.0, "kPa")
        q.HeatFlow.SetValue(1000.0, "kW")  # fixed duty; outlet T follows the inlet T
        solver.CanSolve = True
        wait_idle(case)
        out = {"before": {"in_T": safe(lambda: a_in.Temperature.GetValue("C")), "out_T": safe(lambda: a_out.Temperature.GetValue("C"))}}
        adj = fs.Operations.Add("ADJ-2", "adjust")
        adj.AdjustedVariable = a_in.Temperature
        adj.TargetVariable = a_out.Temperature
        adj.TargetValueValue = 120.0  # internal unit C
        adj.ToleranceValue = 0.01
        adj.StepSizeValue = 5.0
        adj.MaximumIterationsValue = 50
        started = time.time()
        try:
            adj.SolveAdjust()
            out["solve_adjust"] = "ok"
        except Exception as error:
            out["solve_adjust"] = err(error)
        wait_idle(case)
        out["after_solve"] = {"seconds": round(time.time() - started, 3), "in_T": safe(lambda: a_in.Temperature.GetValue("C")), "out_T": safe(lambda: a_out.Temperature.GetValue("C")), "iterations": safe(lambda: len(list(adj.IterationNumberValue)))}
        # change the target: does the adjust re-solve by itself?
        started = time.time()
        adj.TargetValueValue = 140.0
        waited = wait_idle(case)
        out["after_target_change_no_solveadjust"] = {"waited_s": waited, "in_T": safe(lambda: a_in.Temperature.GetValue("C")), "out_T": safe(lambda: a_out.Temperature.GetValue("C"))}
        time.sleep(1.0)
        out["after_1s"] = {"in_T": safe(lambda: a_in.Temperature.GetValue("C")), "out_T": safe(lambda: a_out.Temperature.GetValue("C"))}
        # change the duty (a flowsheet change): does the adjust react?
        q.HeatFlow.SetValue(1500.0, "kW")
        wait_idle(case)
        time.sleep(1.0)
        out["after_duty_change"] = {"in_T": safe(lambda: a_in.Temperature.GetValue("C")), "out_T": safe(lambda: a_out.Temperature.GetValue("C"))}
        try:
            adj.SolveAdjust()
            wait_idle(case)
            out["after_explicit_solveadjust"] = {"in_T": safe(lambda: a_in.Temperature.GetValue("C")), "out_T": safe(lambda: a_out.Temperature.GetValue("C"))}
        except Exception as error:
            out["after_explicit_solveadjust"] = err(error)
        out["adjust_members"] = member_table(adj, ["solution", "simult", "ignore", "reset", "solve"])
        return out

    timed("adjust.behaviour", adjust_behaviour)

    base_path = os.path.join(RESULTS, f"probe4_{STAMP}.hsc")
    timed("save", lambda: (case.SaveAs(base_path), os.path.getsize(base_path))[-1])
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
