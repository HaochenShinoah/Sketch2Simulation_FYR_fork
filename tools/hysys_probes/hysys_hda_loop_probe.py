"""HYSYS COM probe 3: an HDA-like recycle flowsheet as an optimizer black box.

Builds, through COM only, the skeleton of the toluene hydrodealkylation case (cs4):
feeds -> mixer (+ recycle gas) -> heater -> conversion reactor (reaction set built through
COM) -> cooler -> separator -> tee (purge / recycle) -> Recycle op -> mixer; separator liquid
-> valve -> distillation column (total condenser). Then measures what the optimization loop
needs: time per evaluation with the recycle and the column, convergence signals (Recycle
RecycleConvergence enum, ColumnFlowsheet.CfsConverged, -32767 sentinels), a deliberately
unconvergeable case (no purge), an Adjust block for a production target, a conversion change
in the reaction set, and the kinetic reaction type string. Records one JSON line per step.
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
LOG_PATH = os.path.join(RESULTS, f"probe3_{STAMP}.jsonl")
PID_PATH = os.path.join(RESULTS, "hysys_pid.txt")
WATCHDOG_SECONDS = int(os.environ.get("PROBE_WATCHDOG", "1200"))
VISIBLE = os.environ.get("PROBE_VISIBLE", "0") == "1"
T0 = time.time()
APP: dict = {"hysys": None, "pids": set()}
COMPONENTS = ["Hydrogen", "Methane", "Benzene", "Toluene"]  # fluid-package order = composition order
CONVERGENCE = {0: "Unconverged", 1: "Converged", 2: "Ignored", 3: "MaxIterations"}


def rec(step, **kw):
    entry = {"t": round(time.time() - T0, 2), "step": step, **kw}
    with open(LOG_PATH, "a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, default=str, ensure_ascii=False) + "\n")
    print(f"[{entry['t']:8.2f}s] {step}: {json.dumps(kw, default=str, ensure_ascii=False)[:600]}", flush=True)
    return entry


def err(error):
    return str(error).replace("\n", " ")[:200]


def hysys_pids():
    try:
        raw = subprocess.run(["tasklist", "/FI", "IMAGENAME eq AspenHysys.exe", "/FO", "CSV"], capture_output=True, timeout=30).stdout.decode("mbcs", "replace")
    except Exception:
        return set()
    return {int(line.split('","')[1]) for line in raw.splitlines() if line.startswith('"AspenHysys.exe"')}


def member_table(obj):
    try:
        info = obj._oleobj_.GetTypeInfo()
        attr = info.GetTypeAttr()
        out = {}
        skip = {"QueryInterface", "AddRef", "Release", "GetTypeInfoCount", "GetTypeInfo", "GetIDsOfNames", "Invoke", "Application", "Parent", "IsValid", "OpenStorage", "UniqueID", "TaggedName", "Moniker", "TypeName", "VisibleTypeName", "GetUserVariable", "CreateUserVariable"}
        for i in range(attr.cFuncs):
            desc = info.GetFuncDesc(i)
            name = info.GetNames(desc.memid)[0]
            if name in skip:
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


def set_stream(s, T, P, F, x):
    s.Temperature.SetValue(T, "C")
    s.Pressure.SetValue(P, "kPa")
    s.MolarFlow.SetValue(F, "kgmole/h")
    s.ComponentMolarFraction.SetValues(x, "")


def stream_state(s):
    return {
        "T_C": safe(lambda: round(float(s.Temperature.GetValue("C")), 3)),
        "P_kPa": safe(lambda: round(float(s.Pressure.GetValue("kPa")), 2)),
        "F_kgmole_h": safe(lambda: round(float(s.MolarFlow.GetValue("kgmole/h")), 4)),
        "x": safe(lambda: [round(float(v), 5) for v in s.ComponentMolarFractionValue]),
    }


def watchdog():
    time.sleep(WATCHDOG_SECONDS)
    rec("watchdog", message="timeout; forcing exit", pids=sorted(APP["pids"]))
    try:
        APP["hysys"].Quit()
    except Exception:
        pass
    os._exit(3)


threading.Thread(target=watchdog, daemon=True).start()


class Sheet:
    """Handles of the HDA-like flowsheet plus the quiescence-based solve wait."""

    def __init__(self, case):
        self.case = case
        self.solver = case.Solver
        self.fs = case.Flowsheet
        self.cf = None
        self.recycle = None
        self.streams = {}
        self.energy = {}

    def fingerprint(self):
        keys = ("Dist", "Btms", "RecycleGas", "Purge", "RxOut")
        values = []
        for key in keys:
            s = self.streams.get(key)
            if s is None:
                continue
            values.append(safe(lambda s=s: round(float(s.MolarFlow.GetValue("kgmole/h")), 6)))
            values.append(safe(lambda s=s: round(float(s.Temperature.GetValue("C")), 4)))
        if self.recycle is not None:
            values.append(safe(lambda: int(self.recycle.RecycleConvergence)))
        if self.cf is not None:
            values.append(safe(lambda: bool(self.cf.CfsConverged)))
        return json.dumps(values, default=str)

    def busy(self):
        try:
            if bool(self.solver.IsSolving):
                return True
        except Exception:
            pass
        if self.cf is not None:
            try:
                if bool(self.cf.SolvingStatus):
                    return True
            except Exception:
                pass
        return False

    def wait_quiescent(self, timeout=240.0, settle=0.15):
        """Wait until the solver is idle and two consecutive snapshots agree."""
        started = time.time()
        last = None
        same = 0
        polls = 0
        while time.time() - started < timeout:
            polls += 1
            if not self.busy():
                snap = self.fingerprint()
                if snap == last:
                    same += 1
                    if same >= 1:
                        return {"waited_s": round(time.time() - started, 3), "polls": polls, "timed_out": False}
                else:
                    same = 0
                last = snap
            else:
                same = 0
            time.sleep(settle)
        return {"waited_s": round(time.time() - started, 3), "polls": polls, "timed_out": True}

    def status(self):
        out = {}
        if self.recycle is not None:
            out["recycle"] = safe(lambda: CONVERGENCE.get(int(self.recycle.RecycleConvergence), int(self.recycle.RecycleConvergence)))
            out["recycle_iterations"] = safe(lambda: self.recycle.IterationNumberValue)
        if self.cf is not None:
            out["column_converged"] = safe(lambda: bool(self.cf.CfsConverged))
            out["column_iterations"] = safe(lambda: self.cf.CurrentIteration)
        for key in ("Dist", "Btms", "Purge", "RecycleGas", "Benzene"):
            if key in self.streams:
                out[key] = stream_state(self.streams[key])
        for key, q in self.energy.items():
            out[f"Q_{key}_kW"] = safe(lambda q=q: round(float(q.HeatFlow.GetValue("kW")), 2))
        out["unknown_sentinels"] = sum(1 for key in ("Dist", "Btms", "Purge") if key in self.streams and isinstance(out[key]["F_kgmole_h"], float) and out[key]["F_kgmole_h"] < -30000)
        return out


def main():
    rec("start", visible=VISIBLE, watchdog_s=WATCHDOG_SECONDS)
    before = hysys_pids()
    started = time.time()
    hysys = DispatchEx("HYSYS.Application")
    APP["hysys"] = hysys
    APP["pids"] = hysys_pids() - before
    with open(PID_PATH, "w", encoding="utf-8") as handle:
        handle.write(",".join(str(p) for p in sorted(APP["pids"])))
    rec("dispatch", seconds=round(time.time() - started, 2), new_pids=sorted(APP["pids"]))
    hysys.Visible = VISIBLE
    case = None
    for attempt in range(12):
        try:
            case = hysys.SimulationCases.Add(f"probe3_{STAMP}")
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
    # reaction set: toluene + H2 -> benzene + CH4, 75 % conversion of toluene
    rpm = bm.ReactionPackageManager
    rxn = rpm.Reactions.Add("HDA", "conversionrxn")
    for comp in ("Toluene", "Hydrogen", "Benzene", "Methane"):
        rxn.Reactants.Add(comp)
    rxn.ReactantStoichCoefValue = (-1.0, -1.0, 1.0, 1.0)
    base_tries = {}
    for value in (0, "Toluene", 3):
        try:
            rxn.BaseComponent = value
            base_tries[str(value)] = "ok"
            break
        except Exception as error:
            base_tries[str(value)] = err(error)
    rxn.ConversionCoefficientsValue = (75.0, 0.0, 0.0)
    rset = rpm.ReactionSets.Add("Set-1")
    rset.ActiveReactions.Add("HDA")
    rset.AssociateFluidPackage(pkg)
    kinetic = {}
    for type_name in ("kineticrxn", "kinetic", "Kinetic", "simpleraterxn", "equilibriumrxn"):
        try:
            k = rpm.Reactions.Add(f"K_{type_name}", type_name)
            kinetic[type_name] = {"ok": str(k.TypeName), "members": sorted(member_table(k))}
        except Exception as error:
            kinetic[type_name] = err(error)
    bm.EndBasisChange()
    rec("basis", package=str(pkg.PropertyPackageName), components=names(pkg.Components), base_component_tries=base_tries, base_readback=safe(lambda: str(rxn.BaseComponent)), conversion=safe(lambda: rxn.Conversion), reaction_sets=names(rpm.ReactionSets), kinetic_type_strings=kinetic, seconds=round(time.time() - started, 2))

    sheet = Sheet(case)
    fs, solver = sheet.fs, sheet.solver
    S, Q = sheet.streams, sheet.energy
    solver.CanSolve = False

    def build():
        S["TolFeed"] = fs.MaterialStreams.Add("TolFeed")
        set_stream(S["TolFeed"], 25.0, 3500.0, 100.0, [0.0, 0.0, 0.0, 1.0])
        S["H2Feed"] = fs.MaterialStreams.Add("H2Feed")
        set_stream(S["H2Feed"], 25.0, 3500.0, 250.0, [0.95, 0.05, 0.0, 0.0])
        S["RecycleGas"] = fs.MaterialStreams.Add("RecycleGas")  # recycle estimate
        set_stream(S["RecycleGas"], 40.0, 3500.0, 300.0, [0.6, 0.4, 0.0, 0.0])
        mixer = fs.Operations.Add("MIX-100", "mixerop")
        for key in ("TolFeed", "H2Feed", "RecycleGas"):
            mixer.Feeds.Add(S[key])
        S["Mixed"] = fs.MaterialStreams.Add("Mixed")
        mixer.Product = S["Mixed"]
        heater = fs.Operations.Add("E-100", "heaterop")
        S["Hot"] = fs.MaterialStreams.Add("Hot")
        Q["E100"] = fs.EnergyStreams.Add("Q-E100")
        heater.FeedStream = S["Mixed"]
        heater.ProductStream = S["Hot"]
        heater.EnergyStream = Q["E100"]
        heater.PressureDrop.SetValue(0.0, "kPa")
        S["Hot"].Temperature.SetValue(620.0, "C")
        rx = fs.Operations.Add("R-100", "conversionreactorop")
        S["RxOut"] = fs.MaterialStreams.Add("RxOut")
        S["RxLiq"] = fs.MaterialStreams.Add("RxLiq")
        Q["R100"] = fs.EnergyStreams.Add("Q-R100")
        rx.Feeds.Add(S["Hot"])
        rx.VapourProduct = S["RxOut"]
        rx.LiquidProduct = S["RxLiq"]
        rx.EnergyStream = Q["R100"]
        rx.ReactionSet = rset
        rx.PressureDropValue = 0.0
        S["RxOut"].Temperature.SetValue(620.0, "C")  # isothermal reactor
        cooler = fs.Operations.Add("E-101", "coolerop")
        S["Cooled"] = fs.MaterialStreams.Add("Cooled")
        Q["E101"] = fs.EnergyStreams.Add("Q-E101")
        cooler.FeedStream = S["RxOut"]
        cooler.ProductStream = S["Cooled"]
        cooler.EnergyStream = Q["E101"]
        cooler.PressureDrop.SetValue(0.0, "kPa")
        S["Cooled"].Temperature.SetValue(40.0, "C")
        sep = fs.Operations.Add("V-100", "flashtank")
        S["SepVap"] = fs.MaterialStreams.Add("SepVap")
        S["SepLiq"] = fs.MaterialStreams.Add("SepLiq")
        sep.Feeds.Add(S["Cooled"])
        sep.VapourProduct = S["SepVap"]
        sep.LiquidProduct = S["SepLiq"]
        tee = fs.Operations.Add("TEE-100", "teeop")
        S["Purge"] = fs.MaterialStreams.Add("Purge")
        S["ToRecycle"] = fs.MaterialStreams.Add("ToRecycle")
        tee.FeedStream = S["SepVap"]
        tee.Products.Add(S["Purge"])
        tee.Products.Add(S["ToRecycle"])
        splits = {}
        try:
            tee.SplitsValue = (0.1, 0.9)
            splits["SplitsValue=(0.1,0.9)"] = "ok"
        except Exception as error:
            splits["SplitsValue=(0.1,0.9)"] = err(error)
        splits["readback"] = safe(lambda: list(tee.SplitsValue))
        rcy = fs.Operations.Add("RCY-1", "recycle")
        rcy.FeedStream = S["ToRecycle"]
        rcy.ProductStream = S["RecycleGas"]
        sheet.recycle = rcy
        rec("recycle.members", table=member_table(rcy))
        # column on the separator liquid through a valve
        col = fs.Operations.Add("T-100", "distillation")
        col.LoadColumnTemplate()
        cf = col.ColumnFlowsheet
        sheet.cf = cf
        tray = next(cf.Operations.Item(n) for n in names(cf.Operations) if "tray" in str(cf.Operations.Item(n).TypeName).lower())
        cf.Operations.Item("Condenser").CondenserType = 1
        tray.AddFeedStream("ColFeed", 5, False)
        S["ColFeed"] = fs.MaterialStreams.Item("ColFeed")
        valve = fs.Operations.Add("VLV-100", "valveop")
        valve.FeedStream = S["SepLiq"]
        valve.ProductStream = S["ColFeed"]
        S["ColFeed"].Pressure.SetValue(200.0, "kPa")
        S["Dist"] = fs.MaterialStreams.Add("Dist")
        S["Btms"] = fs.MaterialStreams.Add("Btms")
        col.TopLiquidProduct = S["Dist"]
        col.BtmLiquidProduct = S["Btms"]
        tray.TopStagePressure.SetValue(180.0, "kPa")
        tray.BottomStagePressure.SetValue(200.0, "kPa")
        specs = cf.Specifications
        for name in names(specs):
            specs.Item(name).IsActive = False
        specs.Item("Reflux Ratio").GoalValue = 1.5
        specs.Item("Reflux Ratio").IsActive = True
        specs.Item("Distillate Rate").Goal.SetValue(60.0, "kgmole/h")
        specs.Item("Distillate Rate").IsActive = True
        Q["Cond"] = cf.EnergyStreams.Item("Q-Condenser")
        Q["Reb"] = cf.EnergyStreams.Item("Q-Reboiler")
        return {"splits": splits, "operations": names(fs.Operations), "streams": names(fs.MaterialStreams), "column_active_specs": names(cf.ActiveSpecifications), "column_dof": safe(lambda: cf.DegreesOfFreedom)}

    timed("build", build)
    cf = sheet.cf
    rcy = sheet.recycle

    def first_solve():
        started = time.time()
        solver.CanSolve = True
        wait = sheet.wait_quiescent()
        run_started = time.time()
        cf.Run()
        run_s = round(time.time() - run_started, 3)
        wait2 = sheet.wait_quiescent()
        return {"total_s": round(time.time() - started, 3), "wait_main": wait, "column_run_s": run_s, "wait_after_run": wait2, "status": sheet.status(), "recycle_accel": safe(lambda: rcy.RecycleAccelType), "recycle_max_iter": safe(lambda: rcy.MaximumIterationsValue)}

    timed("solve.first", first_solve)

    # ------------------------------------------------------------ evaluation loop
    loop = []
    cases = [(600.0, 0.10, 1.5), (640.0, 0.10, 1.5), (640.0, 0.15, 2.0), (680.0, 0.20, 2.5), (620.0, 0.05, 1.2), (660.0, 0.12, 1.8), (600.0, 0.08, 3.0), (650.0, 0.10, 1.5)]
    tee = fs.Operations.Item("TEE-100")
    specs = cf.Specifications
    for T_rx, purge, rr in cases:
        started = time.time()
        try:
            solver.CanSolve = False
            S["Hot"].Temperature.SetValue(T_rx, "C")
            S["RxOut"].Temperature.SetValue(T_rx, "C")
            tee.SplitsValue = (purge, 1.0 - purge)
            specs.Item("Reflux Ratio").GoalValue = rr
            # distillate rate follows the benzene feed to the column (set from the last solution)
            bz_in = safe(lambda: float(S["ColFeed"].ComponentMolarFlowValue[2]) * 3600.0)
            if isinstance(bz_in, float) and bz_in > 0:
                specs.Item("Distillate Rate").Goal.SetValue(0.98 * bz_in, "kgmole/h")
            solver.CanSolve = True
            wait = sheet.wait_quiescent()
            if not safe(lambda: bool(cf.CfsConverged)) is True:
                cf.Run()
                wait2 = sheet.wait_quiescent()
            else:
                wait2 = None
            status = sheet.status()
            loop.append({"T_rx": T_rx, "purge": purge, "rr": rr, "seconds": round(time.time() - started, 3), "wait": wait, "wait_after_column_run": wait2, "recycle": status.get("recycle"), "recycle_iter": status.get("recycle_iterations"), "column": status.get("column_converged"), "benzene_dist_kgmole_h": safe(lambda: round(float(S["Dist"].ComponentMolarFlowValue[2]) * 3600.0, 3)), "x_bz_dist": status["Dist"]["x"][2] if isinstance(status["Dist"]["x"], list) else status["Dist"]["x"], "Q_E100_kW": status.get("Q_E100_kW"), "Q_Reb_kW": status.get("Q_Reb_kW"), "unknown": status["unknown_sentinels"]})
        except Exception as error:
            loop.append({"T_rx": T_rx, "purge": purge, "rr": rr, "seconds": round(time.time() - started, 3), "error": err(error)})
    rec("loop.hda", evaluations=loop)

    # ------------------------------------------------------------ unconvergeable: no purge
    def no_purge():
        started = time.time()
        solver.CanSolve = False
        tee.SplitsValue = (0.0, 1.0)
        solver.CanSolve = True
        wait = sheet.wait_quiescent(timeout=120.0)
        return {"seconds": round(time.time() - started, 3), "wait": wait, "status": sheet.status()}

    timed("fail.no_purge", no_purge)

    def restore_purge():
        started = time.time()
        solver.CanSolve = False
        tee.SplitsValue = (0.1, 0.9)
        solver.CanSolve = True
        wait = sheet.wait_quiescent()
        return {"seconds": round(time.time() - started, 3), "wait": wait, "status": sheet.status()}

    timed("fail.restore_purge", restore_purge)

    # ------------------------------------------------------------ conversion change through the reaction set
    def change_conversion():
        out = []
        for conv in (60.0, 90.0, 75.0):
            started = time.time()
            try:
                solver.CanSolve = False
                bm.StartBasisChange()
                rxn.ConversionCoefficientsValue = (conv, 0.0, 0.0)
                bm.EndBasisChange()
                solver.CanSolve = True
                wait = sheet.wait_quiescent()
                out.append({"conv": conv, "seconds": round(time.time() - started, 3), "wait": wait, "can_solve": safe(lambda: solver.CanSolve), "benzene_dist": safe(lambda: round(float(S["Dist"].ComponentMolarFlowValue[2]) * 3600.0, 3)), "recycle": sheet.status().get("recycle")})
            except Exception as error:
                out.append({"conv": conv, "seconds": round(time.time() - started, 3), "error": err(error)})
        return out

    timed("reaction.change_conversion", change_conversion)

    # ------------------------------------------------------------ Adjust: feed flow to hit a benzene production target
    def adjust():
        adj = fs.Operations.Add("ADJ-1", "adjust")
        adj.AdjustedVariable = S["TolFeed"].MolarFlow
        adj.TargetVariable = S["Dist"].MolarFlow
        out = {}
        try:
            adj.TargetValueValue = 80.0 / 3600.0  # internal kgmole/s
            out["target_set"] = "TargetValueValue=80/3600"
        except Exception as error:
            out["target_set"] = err(error)
        out["target_readback_internal"] = safe(lambda: adj.TargetValueValue)
        for member, value in (("ToleranceValue", 1e-5 / 3600.0), ("StepSizeValue", 10.0 / 3600.0), ("MaximumIterationsValue", 30), ("AdjustedVarMinValue", 50.0 / 3600.0), ("AdjustedVarMaxValue", 200.0 / 3600.0)):
            try:
                setattr(adj, member, value)
            except Exception as error:
                out[member] = err(error)
        started = time.time()
        try:
            adj.SolveAdjust()
            out["solve_adjust"] = "ok"
        except Exception as error:
            out["solve_adjust"] = err(error)
        wait = sheet.wait_quiescent()
        out["seconds"] = round(time.time() - started, 3)
        out["wait"] = wait
        out["feed_flow_after"] = safe(lambda: S["TolFeed"].MolarFlow.GetValue("kgmole/h"))
        out["dist_flow_after"] = safe(lambda: S["Dist"].MolarFlow.GetValue("kgmole/h"))
        out["iterations"] = safe(lambda: adj.IterationNumberValue)
        out["status"] = sheet.status()
        return out

    timed("adjust.production_target", adjust)

    base_path = os.path.join(RESULTS, f"probe3_hda_{STAMP}.hsc")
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
