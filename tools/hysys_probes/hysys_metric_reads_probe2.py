"""HYSYS COM probe 5: clean follow-up of probe 4.

Each unit gets its own small, fully specified flowsheet so that a solve failure of one unit
cannot hide the reads of another. Checks: material-stream HeatFlow read; heater with a duty
spec; Adjust re-solve behaviour; heat-exchanger specs and UA / duty / LMTD / area reads;
air-cooler duty by enthalpy difference and OveralUA; the dynamic fired heater in steady state
versus a heater with fuel accounting; compressor efficiency and head members; Recycle
sensitivity defaults; the column-internals utility reads on a converged column.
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
LOG_PATH = os.path.join(RESULTS, f"probe5_{STAMP}.jsonl")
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
    """Read a *Value member (a plain number, tuple or enum) or a RealVariable's Value."""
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
    case = new_case(hysys, f"probe5_{STAMP}")
    fs, solver = case.Flowsheet, case.Solver

    # 1. stream HeatFlow read and heater with a duty spec; 2. Adjust behaviour
    def heater_duty_and_adjust():
        solver.CanSolve = False
        a_in = fs.MaterialStreams.Add("AdjIn")
        set_stream(a_in, 50.0, 500.0, 100.0, [0.0, 0.0, 0.5, 0.5])
        heater = fs.Operations.Add("E-ADJ", "heaterop")
        a_out = fs.MaterialStreams.Add("AdjOut")
        q = fs.EnergyStreams.Add("Q-ADJ")
        heater.FeedStream = a_in
        heater.ProductStream = a_out
        heater.EnergyStream = q
        heater.PressureDrop.SetValue(0.0, "kPa")
        solver.CanSolve = True
        wait_idle(case)
        out = {"H_in_kW_before_duty": get(a_in, "HeatFlow", "kW"), "HeatFlowValue_in": val(a_in, "HeatFlowValue")}
        try:
            q.HeatFlow.SetValue(1000.0, "kW")
            out["energy.HeatFlow.SetValue"] = "ok"
        except Exception as error:
            out["energy.HeatFlow.SetValue"] = err(error)
        wait_idle(case)
        out["out_T_after_energy_spec"] = get(a_out, "Temperature", "C")
        out["heater_DutyValue"] = val(heater, "DutyValue")
        if not isinstance(out["out_T_after_energy_spec"], float) or out["out_T_after_energy_spec"] < -30000:
            try:
                heater.DutyValue = 1000.0 * 3600.0  # kJ/h internal
                out["heater.DutyValue="] = "ok"
            except Exception as error:
                out["heater.DutyValue="] = err(error)
            wait_idle(case)
            out["out_T_after_DutyValue"] = get(a_out, "Temperature", "C")
        out["H_out_kW"] = get(a_out, "HeatFlow", "kW")
        out["H_in_kW"] = get(a_in, "HeatFlow", "kW")
        # Adjust: feed T so that the outlet hits 120 C at fixed duty
        adj = fs.Operations.Add("ADJ-2", "adjust")
        adj.AdjustedVariable = a_in.Temperature
        adj.TargetVariable = a_out.Temperature
        adj.TargetValueValue = 120.0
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
        out["after_solve"] = {"seconds": round(time.time() - started, 3), "in_T": get(a_in, "Temperature", "C"), "out_T": get(a_out, "Temperature", "C"), "iterations": val(adj, "IterationNumberValue")}
        adj.TargetValueValue = 140.0
        wait_idle(case)
        time.sleep(1.0)
        out["after_target_change_no_call"] = {"in_T": get(a_in, "Temperature", "C"), "out_T": get(a_out, "Temperature", "C")}
        q.HeatFlow.SetValue(1500.0, "kW")
        wait_idle(case)
        time.sleep(1.0)
        out["after_duty_change_no_call"] = {"in_T": get(a_in, "Temperature", "C"), "out_T": get(a_out, "Temperature", "C")}
        try:
            adj.SolveAdjust()
            wait_idle(case)
            out["after_explicit_solveadjust"] = {"in_T": get(a_in, "Temperature", "C"), "out_T": get(a_out, "Temperature", "C"), "iterations": val(adj, "IterationNumberValue")}
        except Exception as error:
            out["after_explicit_solveadjust"] = err(error)
        out["solution_type"] = val(adj, "SolutionType")
        return out

    timed("heater_duty_and_adjust", heater_duty_and_adjust)

    # 3. heat exchanger specs and reads
    def heat_exchanger():
        solver.CanSolve = False
        hot_in = fs.MaterialStreams.Add("HotIn")
        set_stream(hot_in, 200.0, 1200.0, 100.0, [0.0, 0.0, 0.5, 0.5])
        cold_in = fs.MaterialStreams.Add("ColdIn")
        set_stream(cold_in, 30.0, 1200.0, 150.0, [0.0, 0.0, 0.5, 0.5])
        hx = fs.Operations.Add("E-100", "heatexop")
        hot_out = fs.MaterialStreams.Add("HotOut")
        cold_out = fs.MaterialStreams.Add("ColdOut")
        hx.TubeSideFeed = hot_in
        hx.TubeSideProduct = hot_out
        hx.ShellSideFeed = cold_in
        hx.ShellSideProduct = cold_out
        hx.TubeSidePressureDrop.SetValue(20.0, "kPa")
        hx.ShellSidePressureDrop.SetValue(20.0, "kPa")
        out = {"spec_names": names(hx.Specifications), "active_before": names(hx.ActiveSpecifications)}
        spec_table = {}
        for n in names(hx.Specifications):
            s = hx.Specifications.Item(n)
            spec_table[n] = {"type": safe(lambda s=s: str(s.TypeName)), "active": safe(lambda s=s: bool(s.IsActive)), "goal": val(s, "GoalValue")}
        out["spec_table"] = spec_table
        hot_out.Temperature.SetValue(120.0, "C")
        solver.CanSolve = True
        out["waited"] = wait_idle(case)
        out["after_T_spec"] = {"cold_out_T": get(cold_out, "Temperature", "C"), "UA_kJ_C_h": get(hx, "UA", "kJ/C-h"), "Duty_kW": get(hx, "Duty", "kW"), "Lmtd_C": get(hx, "Lmtd", "C"), "Area_m2": get(hx, "Area", "m2"), "HeatTransferArea": val(hx, "HeatTransferAreaValue"), "MinApproach_C": get(hx, "MinimumApproach", "C"), "Ft": val(hx, "FtFactorValue"), "active_after": names(hx.ActiveSpecifications)}
        if not isinstance(out["after_T_spec"]["Duty_kW"], float) or out["after_T_spec"]["Duty_kW"] < -30000:
            # try the UA spec route instead of the outlet temperature
            try:
                hot_out.Temperature.Erase()
                ua = hx.Specifications.Item("UA")
                ua.Goal.SetValue(100000.0, "kJ/C-h")
                ua.IsActive = True
                wait_idle(case)
                out["after_UA_spec"] = {"cold_out_T": get(cold_out, "Temperature", "C"), "hot_out_T": get(hot_out, "Temperature", "C"), "Duty_kW": get(hx, "Duty", "kW"), "Lmtd_C": get(hx, "Lmtd", "C"), "active": names(hx.ActiveSpecifications)}
            except Exception as error:
                out["after_UA_spec"] = err(error)
        return out

    timed("heat_exchanger", heat_exchanger)

    # 4. air cooler duty by enthalpy difference
    def air_cooler():
        solver.CanSolve = False
        ac_in = fs.MaterialStreams.Add("ACIn")
        set_stream(ac_in, 150.0, 1000.0, 100.0, [0.0, 0.0, 0.5, 0.5])
        ac = fs.Operations.Add("AC-100", "aircoolerop")
        ac_out = fs.MaterialStreams.Add("ACOut")
        ac.FeedStream = ac_in
        ac.ProductStream = ac_out
        ac.PressureDrop.SetValue(20.0, "kPa")
        ac_out.Temperature.SetValue(60.0, "C")
        ac.AirInletTemperature.SetValue(25.0, "C")
        ac.AirOutletTemperature.SetValue(45.0, "C")
        solver.CanSolve = True
        out = {"waited": wait_idle(case)}
        h_in, h_out = get(ac_in, "HeatFlow", "kW"), get(ac_out, "HeatFlow", "kW")
        out.update({"H_in_kW": h_in, "H_out_kW": h_out, "duty_kW_by_difference": (h_in - h_out) if isinstance(h_in, float) and isinstance(h_out, float) else None, "OveralUAValue": val(ac, "OveralUAValue"), "AirOutletT": val(ac, "AirOutletTemperatureValue"), "FanCurrentAirFlow": val(ac, "FanCurrentAirFlowValue"), "out_T": get(ac_out, "Temperature", "C"), "out_known": safe(lambda: bool(ac_out.Temperature.IsKnown))})
        return out

    timed("air_cooler", air_cooler)

    # 5. compressor members
    def compressor():
        solver.CanSolve = False
        gas = fs.MaterialStreams.Add("Gas")
        set_stream(gas, 40.0, 2500.0, 500.0, [0.6, 0.4, 0.0, 0.0])
        comp = fs.Operations.Add("K-100", "compressor")
        gas_out = fs.MaterialStreams.Add("GasOut")
        w = fs.EnergyStreams.Add("W-K100")
        comp.FeedStream = gas
        comp.ProductStream = gas_out
        comp.EnergyStream = w
        gas_out.Pressure.SetValue(3500.0, "kPa")
        solver.CanSolve = True
        out = {"waited": wait_idle(case), "power_kW": get(w, "HeatFlow", "kW"), "EnergyValue": val(comp, "EnergyValue"), "CompAdiabaticEffValue": val(comp, "CompAdiabaticEffValue"), "CompPolytropicEffValue": val(comp, "CompPolytropicEffValue"), "AdiabaticHeadValue": val(comp, "AdiabaticHeadValue"), "PolytropicHeadValue": val(comp, "PolytropicHeadValue"), "out_T": get(gas_out, "Temperature", "C")}
        try:
            comp.CompAdiabaticEffValue = 80.0
            wait_idle(case)
            out["after_eff_80"] = {"power_kW": get(w, "HeatFlow", "kW"), "eff_readback": val(comp, "CompAdiabaticEffValue")}
        except Exception as error:
            out["after_eff_80"] = err(error)
        return out

    timed("compressor", compressor)

    # 6. fired heater (dynamic op) in steady state vs heater + fuel accounting
    def fired_heater():
        solver.CanSolve = False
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
        solver.CanSolve = True
        out = {"waited": wait_idle(case), "FHIn_H_kW": get(fh_in, "HeatFlow", "kW"), "FHOut_H_kW": get(fh_out, "HeatFlow", "kW"), "FHOut_F": get(fh_out, "MolarFlow", "kgmole/h"), "FHOut_known_F": safe(lambda: bool(fh_out.MolarFlow.IsKnown)), "flue_F": get(flue, "MolarFlow", "kgmole/h"), "ExcessAirPercent": val(fh, "ExcessAirPercentValue"), "CombustionEfficiency": val(fh, "CombustionEfficiencyValue")}
        try:
            fh.ExcessAirPercentValue = 15.0
            wait_idle(case)
            out["after_excess_air"] = {"FHOut_F": get(fh_out, "MolarFlow", "kgmole/h"), "flue_F": get(flue, "MolarFlow", "kgmole/h"), "flue_T": get(flue, "Temperature", "C")}
        except Exception as error:
            out["after_excess_air"] = err(error)
        # the steady-state alternative: a heater whose duty is read from its energy stream
        solver.CanSolve = False
        h_in = fs.MaterialStreams.Add("HtrIn")
        set_stream(h_in, 200.0, 3500.0, 300.0, [0.3, 0.2, 0.0, 0.5])
        htr = fs.Operations.Add("H-101", "heaterop")
        h_out = fs.MaterialStreams.Add("HtrOut")
        q = fs.EnergyStreams.Add("Q-H101")
        htr.FeedStream = h_in
        htr.ProductStream = h_out
        htr.EnergyStream = q
        htr.PressureDrop.SetValue(50.0, "kPa")
        h_out.Temperature.SetValue(600.0, "C")
        solver.CanSolve = True
        wait_idle(case)
        out["heater_alternative"] = {"duty_kW": get(q, "HeatFlow", "kW"), "H_in": get(h_in, "HeatFlow", "kW"), "H_out": get(h_out, "HeatFlow", "kW"), "fuel_kgmole_h_at_85pct_LHV_CH4": None}
        d = out["heater_alternative"]["duty_kW"]
        if isinstance(d, float):
            lhv_ch4_kj_per_kmol = 802300.0
            out["heater_alternative"]["fuel_kgmole_h_at_85pct_LHV_CH4"] = round(d * 3600.0 / 0.85 / lhv_ch4_kj_per_kmol, 3)
        return out

    timed("fired_heater", fired_heater)

    # 7. Recycle sensitivity defaults
    def recycle_defaults():
        solver.CanSolve = False
        rcy_in = fs.MaterialStreams.Add("RcyIn")
        rcy_out = fs.MaterialStreams.Add("RcyOut")
        rcy = fs.Operations.Add("RCY-1", "recycle")
        rcy.FeedStream = rcy_in
        rcy.ProductStream = rcy_out
        out = {m: val(rcy, m) for m in ("FlowSensitivityValue", "TempSensitivityValue", "PresSensitivityValue", "CompSensitivityValue", "EnthSensitivityValue", "VapFracSensitivityValue", "MaximumIterationsValue", "RecycleAccelType", "SimRecycleType", "WegsteinCountValue", "WegsteinMinBoundValue", "WegsteinMaxBoundValue", "UseComponentSensitivities", "IterationsValue")}
        try:
            rcy.FlowSensitivityValue = 20.0
            out["set_FlowSensitivityValue=20_readback"] = val(rcy, "FlowSensitivityValue")
        except Exception as error:
            out["set_FlowSensitivityValue=20"] = err(error)
        solver.CanSolve = True
        return out

    timed("recycle_defaults", recycle_defaults)

    # 8. column internals on a converged column
    def column_internals():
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
        solver.CanSolve = True
        wait_idle(case)
        cf.Run()
        wait_idle(case)
        out = {"converged": safe(lambda: bool(cf.CfsConverged)), "dof": val(cf, "DegreesOfFreedom"), "utility_objects": names(case.UtilityObjects)}
        for n in names(case.UtilityObjects):
            obj = case.UtilityObjects.Item(n)
            entry = {"type": safe(lambda: str(obj.TypeName)), "sections": safe(lambda: list(obj.SectionNames))}
            for m in ("DiameterValue", "DiameterRatedValue", "SectionHeightValue", "TraySpacingValue", "FloodingPercentValue", "MaxFloodingPercentCalcdValue", "MaxFloodingPercentSpecdValue", "CalculationStatusValue", "SectionPressureDropValue", "NumberFlowPathsCalcdValue", "CrossSectionAreaValue"):
                entry[m] = val(obj, m)
            entry["Diameter_m_GetValue"] = safe(lambda: list(obj.Diameter.GetValue("m")) if hasattr(obj.Diameter, "GetValue") else None)
            out[n] = entry
        out["tray_ColumnDiameter_m"] = get(tray, "ColumnDiameter", "m")
        out["cond_duty_kW"] = get(cf.EnergyStreams.Item("Q-Condenser"), "HeatFlow", "kW")
        out["reb_duty_kW"] = get(cf.EnergyStreams.Item("Q-Reboiler"), "HeatFlow", "kW")
        out["top_stage"] = {"T_C": get(tray, "TopStageTemperature", "C"), "P_kPa": get(tray, "TopStagePressure", "kPa")}
        out["net_vapour_flows_top_bottom"] = safe(lambda: [list(cf.NetMolarVapourFlowsValue)[0], list(cf.NetMolarVapourFlowsValue)[-1]])
        out["net_liquid_flows_top_bottom"] = safe(lambda: [list(cf.NetMolarLiquidFlowsValue)[0], list(cf.NetMolarLiquidFlowsValue)[-1]])
        return out

    timed("column_internals", column_internals)

    base_path = os.path.join(RESULTS, f"probe5_{STAMP}.hsc")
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
