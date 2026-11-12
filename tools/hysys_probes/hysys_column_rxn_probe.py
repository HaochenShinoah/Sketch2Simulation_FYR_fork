"""HYSYS COM probe 2: converging column, reaction sets, status read-back, Adjust, utilities, snapshots.

Follows hysys_loop_probe.py (probe 1), which showed that stream/unit specification and
solving work in ~30 ms per evaluation on a tiny flowsheet but left open: (a) a column that
actually converges through COM (probe 1 never set a total condenser and read the wrong
members), (b) the reaction-set path (it lives under BasisManager.ReactionPackageManager),
(c) a status read path (SimulationCase.GetFlowsheetStatus), (d) Adjust for a production
target, (e) utility cost / carbon tags on energy streams, (f) SaveSnapshotFile and solving
after SimulationCases.Open. Every step is recorded as one JSON line; a watchdog force-exits.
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
LOG_PATH = os.path.join(RESULTS, f"probe2_{STAMP}.jsonl")
PID_PATH = os.path.join(RESULTS, "hysys_pid.txt")
WATCHDOG_SECONDS = int(os.environ.get("PROBE_WATCHDOG", "1200"))
VISIBLE = os.environ.get("PROBE_VISIBLE", "0") == "1"
T0 = time.time()
APP: dict = {"hysys": None, "pids": set()}
COMPONENTS = ["Benzene", "Toluene", "Hydrogen", "Methane"]


def rec(step, **kw):
    entry = {"t": round(time.time() - T0, 2), "step": step, **kw}
    with open(LOG_PATH, "a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, default=str, ensure_ascii=False) + "\n")
    print(f"[{entry['t']:8.2f}s] {step}: {json.dumps(kw, default=str, ensure_ascii=False)[:500]}", flush=True)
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
        for i in range(attr.cFuncs):
            desc = info.GetFuncDesc(i)
            name = info.GetNames(desc.memid)[0]
            if name in ("QueryInterface", "AddRef", "Release", "GetTypeInfoCount", "GetTypeInfo", "GetIDsOfNames", "Invoke"):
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


def wait_idle(case, cf=None, timeout=180.0):
    started = time.time()
    while time.time() - started < timeout:
        busy = False
        try:
            busy = bool(case.Solver.IsSolving)
        except Exception:
            pass
        if cf is not None and not busy:
            try:
                busy = bool(cf.SolvingStatus)
            except Exception:
                pass
        if not busy:
            return round(time.time() - started, 3)
        time.sleep(0.05)
    return None


def is_known(var):
    try:
        return bool(var.IsKnown)
    except Exception as error:
        return f"<{err(error)}>"


def stream_state(s):
    return {
        "T_C": safe(lambda: s.Temperature.GetValue("C")),
        "P_kPa": safe(lambda: s.Pressure.GetValue("kPa")),
        "F_kgmole_h": safe(lambda: s.MolarFlow.GetValue("kgmole/h")),
        "x": safe(lambda: [round(float(v), 5) for v in s.ComponentMolarFractionValue]),
        "known": {"T": is_known(s.Temperature), "F": is_known(s.MolarFlow)},
    }


def set_stream(s, T, P, F, x):
    s.Temperature.SetValue(T, "C")
    s.Pressure.SetValue(P, "kPa")
    s.MolarFlow.SetValue(F, "kgmole/h")
    s.ComponentMolarFraction.SetValues(x, "")


def status_read(case, label):
    out = {}
    for flags in (0, 1, 2, 3, 4, 7, 15, 31, 255):
        try:
            value = case.GetFlowsheetStatus(flags)
            out[flags] = {"type": type(value).__name__, "value": str(value)[:600]}
        except Exception as error:
            out[flags] = {"error": err(error)}
    try:
        value = case.GetFlowsheetObjectTypeAndName(0)
        out["objtype_0"] = {"type": type(value).__name__, "value": str(value)[:600]}
    except Exception as error:
        out["objtype_0"] = {"error": err(error)}
    rec(f"status.{label}", result=out)
    return out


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
    rec("start", visible=VISIBLE, watchdog_s=WATCHDOG_SECONDS)
    before = hysys_pids()
    started = time.time()
    hysys = DispatchEx("HYSYS.Application")
    APP["hysys"] = hysys
    APP["pids"] = hysys_pids() - before
    with open(PID_PATH, "w", encoding="utf-8") as handle:
        handle.write(",".join(str(p) for p in sorted(APP["pids"])))
    rec("dispatch", seconds=round(time.time() - started, 2), new_pids=sorted(APP["pids"]), build=safe(lambda: str(hysys.ProgramBuild)))
    hysys.Visible = VISIBLE
    case = None
    for attempt in range(12):
        try:
            case = hysys.SimulationCases.Add(f"probe2_{STAMP}")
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
    flowsheet = case.Flowsheet
    solver = case.Solver
    rec("basis", package=str(pkg.PropertyPackageName), components=names(pkg.Components), seconds=round(time.time() - started, 2))
    status_read(case, "empty_case")

    # ------------------------------------------------------------------ column
    solver.CanSolve = False
    col = flowsheet.Operations.Add("T-100", "distillation")
    col.LoadColumnTemplate()
    cf = col.ColumnFlowsheet
    tray = next(cf.Operations.Item(n) for n in names(cf.Operations) if "tray" in str(cf.Operations.Item(n).TypeName).lower())
    cond = cf.Operations.Item("Condenser")
    reb = cf.Operations.Item("Reboiler")
    rec("column.created", subops={n: str(cf.Operations.Item(n).TypeName) for n in names(cf.Operations)}, condenser_type=safe(lambda: cond.CondenserType), dof=safe(lambda: cf.DegreesOfFreedom))

    def total_condenser():
        cond.CondenserType = 1  # TotalCondenser per the type library enum
        return {"type_after": safe(lambda: cond.CondenserType), "subops": {n: str(cf.Operations.Item(n).TypeName) for n in names(cf.Operations)}, "specs": names(cf.Specifications)}

    timed("column.total_condenser", total_condenser)

    def column_feed():
        tray.AddFeedStream("ColFeed", 5, False)
        cfeed = flowsheet.MaterialStreams.Item("ColFeed")
        set_stream(cfeed, 100.0, 200.0, 100.0, [0.5, 0.5, 0.0, 0.0])
        return {"col_feeds": names(col.AttachedFeeds), "state": stream_state(cfeed)}

    timed("column.feed", column_feed)
    cfeed = flowsheet.MaterialStreams.Item("ColFeed")
    dist = flowsheet.MaterialStreams.Add("Dist")
    btms = flowsheet.MaterialStreams.Add("Btms")
    col.TopLiquidProduct = dist
    col.BtmLiquidProduct = btms
    rec("column.products", products=names(col.AttachedProducts), dof=safe(lambda: cf.DegreesOfFreedom))

    def pressures():
        out = {}
        for label, fn in (
            ("tray.TopStagePressure.SetValue", lambda: tray.TopStagePressure.SetValue(180.0, "kPa")),
            ("tray.BottomStagePressure.SetValue", lambda: tray.BottomStagePressure.SetValue(200.0, "kPa")),
            ("cond.VesselPressureDropValue=0", lambda: setattr(cond, "VesselPressureDropValue", 0.0)),
            ("reb.VesselPressureDropValue=0", lambda: setattr(reb, "VesselPressureDropValue", 0.0)),
        ):
            try:
                fn()
                out[label] = "ok"
            except Exception as error:
                out[label] = err(error)
            out[label + " -> dof"] = safe(lambda: cf.DegreesOfFreedom)
        out["tray_pressures"] = {"top": safe(lambda: tray.TopStagePressure.GetValue("kPa")), "bottom": safe(lambda: tray.BottomStagePressure.GetValue("kPa"))}
        out["cond_vessel_pressure"] = safe(lambda: cond.VesselPressure.GetValue("kPa"))
        out["reb_vessel_pressure"] = safe(lambda: reb.VesselPressure.GetValue("kPa"))
        out["cf.PressuresValue"] = safe(lambda: list(cf.PressuresValue))
        return out

    timed("column.pressures", pressures)
    specs = cf.Specifications
    rec("column.spec_members", table=member_table(specs))

    def set_specs():
        out = {}
        for name in names(specs):
            try:
                specs.Item(name).IsActive = False
            except Exception as error:
                out[f"deactivate {name}"] = err(error)
        rr = specs.Item("Reflux Ratio")
        rr.GoalValue = 2.0
        rr.IsActive = True
        dr = specs.Item("Distillate Rate")
        dr.Goal.SetValue(50.0, "kgmole/h")
        dr.IsActive = True
        out["active"] = names(cf.ActiveSpecifications)
        out["dof"] = safe(lambda: cf.DegreesOfFreedom)
        out["is_valid"] = safe(lambda: cf.IsValid)
        out["spec_types"] = {n: safe(lambda n=n: str(specs.Item(n).TypeName)) for n in names(specs)}
        return out

    timed("column.set_specs", set_specs)
    status_read(case, "column_specified_solver_held")

    def column_flags():
        return {
            "CfsConverged": safe(lambda: bool(cf.CfsConverged)),
            "SolvingStatus": safe(lambda: cf.SolvingStatus),
            "CurrentIteration": safe(lambda: cf.CurrentIteration),
            "EquilibriumError": safe(lambda: cf.EquilibriumError),
            "HeatSpecError": safe(lambda: cf.HeatSpecError),
            "IsValid": safe(lambda: cf.IsValid),
            "DOF": safe(lambda: cf.DegreesOfFreedom),
            "Dist": stream_state(dist),
            "Btms": stream_state(btms),
            "Q_cond_kW": safe(lambda: cf.EnergyStreams.Item("Q-Condenser").HeatFlow.GetValue("kW")),
            "Q_reb_kW": safe(lambda: cf.EnergyStreams.Item("Q-Reboiler").HeatFlow.GetValue("kW")),
            "RefluxRatio": safe(lambda: cf.RefluxRatio),
        }

    def run_column(label):
        started = time.time()
        solver.CanSolve = True
        waited_main = wait_idle(case)
        t_run = time.time()
        cf.Run()
        run_s = round(time.time() - t_run, 3)
        waited = wait_idle(case, cf)
        out = {"waited_main_s": waited_main, "run_s": run_s, "waited_after_s": waited, "total_s": round(time.time() - started, 3), "flags": column_flags()}
        rec(f"column.run.{label}", result=out)
        return out

    first = run_column("first")
    if not (isinstance(first["flags"]["CfsConverged"], bool) and first["flags"]["CfsConverged"]):
        # fallback: partial condenser with a zero overhead vapour product
        def partial_fallback():
            cond.CondenserType = 0
            ov = flowsheet.MaterialStreams.Add("OvhdVap")
            col.TopVapourProduct = ov
            spec = specs.Item("Ovhd Vap Rate")
            spec.Goal.SetValue(0.0, "kgmole/h")
            spec.IsActive = True
            return {"products": names(col.AttachedProducts), "active": names(cf.ActiveSpecifications), "dof": safe(lambda: cf.DegreesOfFreedom)}

        timed("column.partial_fallback", partial_fallback)
        run_column("partial_fallback")
    status_read(case, "after_first_run")

    loop = []
    for rr_value in (1.5, 3.0, 4.0, 1.2, 2.5, 2.0):
        started = time.time()
        try:
            specs.Item("Reflux Ratio").GoalValue = rr_value
            cf.Run()
            waited = wait_idle(case, cf)
            flags = column_flags()
            loop.append({"rr": rr_value, "seconds": round(time.time() - started, 3), "waited_s": waited, "converged": flags["CfsConverged"], "iter": flags["CurrentIteration"], "x_benzene_dist": flags["Dist"]["x"][0] if isinstance(flags["Dist"]["x"], list) else flags["Dist"]["x"], "Q_reb_kW": flags["Q_reb_kW"]})
        except Exception as error:
            loop.append({"rr": rr_value, "seconds": round(time.time() - started, 3), "error": err(error)})
    rec("column.loop", evaluations=loop)

    def infeasible():
        dr = specs.Item("Distillate Rate")
        dr.Goal.SetValue(100.0, "kgmole/h")  # everything overhead: infeasible with a bottoms product
        started = time.time()
        cf.Run()
        waited = wait_idle(case, cf)
        return {"seconds": round(time.time() - started, 3), "waited_s": waited, "flags": column_flags()}

    timed("column.infeasible", infeasible)
    status_read(case, "after_infeasible")

    def restore():
        specs.Item("Distillate Rate").Goal.SetValue(50.0, "kgmole/h")
        started = time.time()
        cf.Run()
        waited = wait_idle(case, cf)
        return {"seconds": round(time.time() - started, 3), "waited_s": waited, "flags": column_flags()}

    timed("column.restore", restore)

    def reset_rerun():
        cf.Reset()
        after_reset = column_flags()
        started = time.time()
        cf.Run()
        waited = wait_idle(case, cf)
        return {"after_reset_converged": after_reset["CfsConverged"], "seconds": round(time.time() - started, 3), "waited_s": waited, "flags": column_flags()}

    timed("column.reset_rerun", reset_rerun)

    def change_stages():
        out = {"stages_before": safe(lambda: tray.NumberOfStages)}
        try:
            tray.NumberOfTrays = 15
            out["NumberOfTrays=15"] = "ok"
        except Exception as error:
            out["NumberOfTrays=15"] = err(error)
        out["stages_after"] = safe(lambda: tray.NumberOfStages)
        out["feed_stages"] = safe(lambda: str(tray.FeedStages))
        started = time.time()
        cf.Run()
        waited = wait_idle(case, cf)
        out["seconds"] = round(time.time() - started, 3)
        out["waited_s"] = waited
        out["flags"] = column_flags()
        return out

    timed("column.change_stages", change_stages)
    rec("column.algorithm", algorithm=safe(lambda: cf.ColumnAlgorithm), max_iter=safe(lambda: cf.MaximumIterations), diameter=safe(lambda: tray.ColumnDiameter.GetValue("m")), top_T=safe(lambda: tray.TopStageTemperature.GetValue("C")), bottom_T=safe(lambda: tray.BottomStageTemperature.GetValue("C")))

    # ------------------------------------------------------------------ status with a missing spec
    def missing_spec():
        cfeed.Temperature.Erase()
        wait_idle(case, cf)
        out = {"feed": stream_state(cfeed), "flags": column_flags()}
        return out

    timed("status.erase_feed_T", missing_spec)
    status_read(case, "missing_feed_T")
    timed("status.restore_feed_T", lambda: cfeed.Temperature.SetValue(100.0, "C"))
    wait_idle(case, cf)

    # ------------------------------------------------------------------ reactions
    def reactions():
        out = {}
        rpm = bm.ReactionPackageManager
        out["rpm_members"] = member_table(rpm)
        bm.StartBasisChange()
        try:
            rxn = None
            tries = []
            for args in (("HDA", "Conversion"), ("HDA", "conversion"), ("HDA", "Conversion Reaction"), ("HDA", "conversionrxn")):
                try:
                    rxn = rpm.Reactions.Add(*args)
                    tries.append((args, "ok", safe(lambda: str(rxn.TypeName))))
                    break
                except Exception as error:
                    tries.append((args, err(error)))
            out["add_tries"] = tries
            if rxn is not None:
                out["rxn_members"] = member_table(rxn)
                reactants = safe(lambda: rxn.Reactants)
                out["reactants_members"] = member_table(reactants) if not isinstance(reactants, dict) else reactants
                comp_tries = []
                for comp in ("Toluene", "Hydrogen", "Benzene", "Methane"):
                    try:
                        rxn.Reactants.Add(comp)
                        comp_tries.append((comp, "ok"))
                    except Exception as error:
                        comp_tries.append((comp, err(error)))
                out["reactants_add"] = comp_tries
                out["reactants_names"] = safe(lambda: names(rxn.Reactants))
                try:
                    rxn.ReactantStoichCoefValue = (-1.0, -1.0, 1.0, 1.0)
                    out["stoich"] = "ok"
                except Exception as error:
                    out["stoich"] = err(error)
                out["stoich_readback"] = safe(lambda: list(rxn.ReactantStoichCoefValue))
                out["balance_error"] = safe(lambda: rxn.BalanceErrorValue)
                try:
                    rxn.BaseComponent = "Toluene"
                    out["base"] = "ok"
                except Exception as error:
                    out["base"] = err(error)
                try:
                    rxn.ConversionCoefficientsValue = (75.0, 0.0, 0.0)
                    out["conversion_coeffs"] = "ok"
                except Exception as error:
                    out["conversion_coeffs"] = err(error)
                out["conversion_readback"] = safe(lambda: rxn.Conversion)
                out["heat_of_reaction"] = safe(lambda: rxn.HeatOfReactionValue)
                out["rxn_is_valid"] = safe(lambda: rxn.IsValid)
            rset = None
            try:
                rset = rpm.ReactionSets.Add("Set-1")
                out["set_add"] = "ok"
            except Exception as error:
                out["set_add"] = err(error)
            if rset is not None:
                out["set_members"] = member_table(rset)
                active = safe(lambda: rset.ActiveReactions)
                out["active_members"] = member_table(active) if not isinstance(active, dict) else active
                add_tries = []
                for arg in ("HDA", rxn):
                    try:
                        rset.ActiveReactions.Add(arg)
                        add_tries.append((str(arg)[:20], "ok"))
                        break
                    except Exception as error:
                        add_tries.append((str(arg)[:20], err(error)))
                out["set_add_reaction"] = add_tries
                out["set_active_names"] = safe(lambda: names(rset.ActiveReactions))
                try:
                    rset.AssociateFluidPackage(pkg)
                    out["associate"] = "ok"
                except Exception as error:
                    out["associate"] = err(error)
        finally:
            bm.EndBasisChange()
        out["pkg_reaction_sets"] = safe(lambda: names(pkg.ReactionPackage.ReactionSets))
        return out, rset

    rxn_out, rxn_error = timed("reactions.build", lambda: reactions()[0])
    rset = None
    try:
        rset = bm.ReactionPackageManager.ReactionSets.Item("Set-1")
    except Exception as error:
        rec("reactions.set_lookup", error=err(error))

    def reactor():
        solver.CanSolve = False
        rx = flowsheet.Operations.Add("R-100", "conversionreactorop")
        rfeed = flowsheet.MaterialStreams.Add("RFeed")
        set_stream(rfeed, 600.0, 3500.0, 100.0, [0.0, 0.5, 0.45, 0.05])
        rv = flowsheet.MaterialStreams.Add("RVap")
        rl = flowsheet.MaterialStreams.Add("RLiq")
        qr = flowsheet.EnergyStreams.Add("Q-R100")
        rx.Feeds.Add(rfeed)
        rx.VapourProduct = rv
        rx.LiquidProduct = rl
        rx.EnergyStream = qr
        out = {"members": {k: v for k, v in member_table(rx).items() if "react" in k.lower() or "conv" in k.lower() or "volume" in k.lower()}}
        try:
            rx.ReactionSet = rset
            out["attach_set"] = "ok"
        except Exception as error:
            out["attach_set"] = err(error)
        out["set_readback"] = safe(lambda: str(rx.ReactionSet.name))
        try:
            rx.PressureDropValue = 0.0
        except Exception as error:
            out["dp"] = err(error)
        rv.Temperature.SetValue(600.0, "C")  # isothermal reactor: outlet T specified, duty computed
        solver.CanSolve = True
        waited = wait_idle(case, cf)
        out["waited_s"] = waited
        out["RVap"] = stream_state(rv)
        out["RLiq"] = stream_state(rl)
        out["duty_kW"] = safe(lambda: qr.HeatFlow.GetValue("kW"))
        out["pct_conversion"] = safe(lambda: list(rx.RxnPercentConversionValue))
        out["total_reacted"] = safe(lambda: list(rx.ComponentTotalReactedValue))
        return out

    timed("reactor.solve", reactor)

    def vary_conversion():
        out = []
        rxn = bm.ReactionPackageManager.Reactions.Item("HDA")
        rv = flowsheet.MaterialStreams.Item("RVap")
        for conv in (50.0, 90.0, 75.0):
            started = time.time()
            try:
                bm.StartBasisChange()
                rxn.ConversionCoefficientsValue = (conv, 0.0, 0.0)
                bm.EndBasisChange()
                waited = wait_idle(case, cf)
                out.append({"conv": conv, "seconds": round(time.time() - started, 3), "waited_s": waited, "x_benzene_RVap": safe(lambda: round(float(rv.ComponentMolarFractionValue[0]), 5))})
            except Exception as error:
                out.append({"conv": conv, "seconds": round(time.time() - started, 3), "error": err(error)})
        return out

    timed("reactor.vary_conversion", vary_conversion)
    status_read(case, "with_reactor")

    # ------------------------------------------------------------------ Adjust for a production target
    def adjust():
        rfeed = flowsheet.MaterialStreams.Item("RFeed")
        rv = flowsheet.MaterialStreams.Item("RVap")
        adj = flowsheet.Operations.Add("ADJ-1", "adjust")
        out = {"members": {k: v for k, v in member_table(adj).items() if k[0].isupper()}}
        adj.AdjustedVariable = rfeed.MolarFlow
        adj.TargetVariable = rv.MolarFlow
        adj.TargetValueValue = 120.0 / 3600.0  # internal unit assumed kgmole/s
        try:
            adj.ToleranceValue = 1e-4
        except Exception as error:
            out["tolerance"] = err(error)
        started = time.time()
        try:
            adj.SolveAdjust()
            out["solve_adjust"] = "ok"
        except Exception as error:
            out["solve_adjust"] = err(error)
        waited = wait_idle(case, cf)
        out["seconds"] = round(time.time() - started, 3)
        out["waited_s"] = waited
        out["feed_flow_after"] = safe(lambda: rfeed.MolarFlow.GetValue("kgmole/h"))
        out["target_flow_after"] = safe(lambda: rv.MolarFlow.GetValue("kgmole/h"))
        out["iterations"] = safe(lambda: adj.IterationNumberValue)
        out["solution_type"] = safe(lambda: adj.SolutionType)
        return out

    timed("adjust.production_target", adjust)

    # ------------------------------------------------------------------ utilities / carbon tracking
    def utilities():
        pum = case.ProcessUtilityManager
        out = {"pum_members": {k: v for k, v in member_table(pum).items() if k[0].isupper()}}
        out["utility_name"] = safe(lambda: str(pum.UtilityName))
        out["unit_cost"] = safe(lambda: pum.UnitCost.GetValue(""))
        out["carbon_tracking"] = safe(lambda: pum.EnableCarbonTracking)
        q = cf.EnergyStreams.Item("Q-Reboiler")
        for name in ("LP Steam", "MP Steam", "HP Steam", "Cooling Water", "Electricity", "Fired Heat (1000)", "Refrigerant 1"):
            try:
                q.SetUtilityTagName(name)
                out[f"tag {name}"] = {"name": safe(lambda: str(q.GetUtilityTagName())), "type": safe(lambda: str(q.GetUtilityTagType())), "unit_cost": safe(lambda: q.GetUtilityTagUnitCost())}
                break
            except Exception as error:
                out[f"tag {name}"] = err(error)
        out["stream_cost_factor"] = safe(lambda: q.CostFactorValue)
        return out

    timed("utilities.tags", utilities)

    # ------------------------------------------------------------------ tray sizing utility
    def tray_sizing():
        out = {}
        uo = case.UtilityObjects
        for type_name in ("Tray Sizing", "traysizing", "TraySizing", "Tray Sizing Utility", "traysizingop"):
            try:
                util = uo.Add("TS-1", type_name)
                out["added_with"] = type_name
                out["members"] = {k: v for k, v in member_table(util).items() if k[0].isupper()}
                break
            except Exception as error:
                out[type_name] = err(error)
        out["utility_names"] = names(uo)
        return out

    timed("utility.tray_sizing", tray_sizing)

    # ------------------------------------------------------------------ snapshot / save / reopen / solve
    base_path = os.path.join(RESULTS, f"probe2_base_{STAMP}.hsc")
    snap_path = os.path.join(RESULTS, f"probe2_snapshot_{STAMP}.hsc")
    timed("save.base", lambda: (solver.__setattr__("CanSolve", True), wait_idle(case, cf), case.SaveAs(base_path), os.path.getsize(base_path))[-1])
    timed("save.snapshot_file", lambda: (case.SaveSnapshotFile(snap_path), os.path.exists(snap_path), os.path.getsize(snap_path) if os.path.exists(snap_path) else None)[1:])
    timed("save.copy_as", lambda: (case.SaveCopyAs(base_path.replace(".hsc", "_copy.hsc"), True), os.path.exists(base_path.replace(".hsc", "_copy.hsc")))[-1])
    timed("perturb", lambda: cfeed.Temperature.SetValue(90.0, "C"))

    def reopen():
        started = time.time()
        case.Close(False)
        close_s = round(time.time() - started, 3)
        started = time.time()
        reopened = hysys.SimulationCases.Open(base_path)
        open_s = round(time.time() - started, 3)
        try:
            reopened.Activate()
        except Exception as error:
            rec("reopen.activate", error=err(error))
        fs = reopened.Flowsheet
        feed2 = fs.MaterialStreams.Item("ColFeed")
        col2 = fs.Operations.Item("T-100")
        cf2 = col2.ColumnFlowsheet
        out = {"close_s": close_s, "open_s": open_s, "name": safe(lambda: str(reopened.name)), "feed_T_after_reopen": safe(lambda: feed2.Temperature.GetValue("C")), "converged_after_reopen": safe(lambda: bool(cf2.CfsConverged))}
        started = time.time()
        feed2.Temperature.SetValue(110.0, "C")
        waited = wait_idle(reopened, cf2)
        out["set_after_reopen_s"] = round(time.time() - started, 3)
        out["waited_s"] = waited
        out["converged_after_set"] = safe(lambda: bool(cf2.CfsConverged))
        out["Dist_T"] = safe(lambda: fs.MaterialStreams.Item("Dist").Temperature.GetValue("C"))
        out["cases_open"] = names(hysys.SimulationCases)
        return out

    timed("reopen.solve", reopen)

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
