"""HYSYS COM probe 8: bind the created column specs and move the feed stage (clean re-run of probe 7 items 1-2).

1. clmcomprecoveryspec / clmcompfracspec: SpecifiedDraw (the product stream), IncludedComponents.Add,
   Phase / FlowBasis / FractionBasis read-back, activate instead of Distillate Rate, Run, read the
   product composition and the spec's Current / Error.
2. Feed stage: read tray.FeedStages, SpecifyFeedLocation variants, DeleteFeedStream + AddFeedStream
   at another stage, what the exported stream is called, re-specify, Run.
3. Add a component to the package and confirm the column re-converges with the template specs.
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
LOG_PATH = os.path.join(RESULTS, f"probe8_{STAMP}.jsonl")
PID_PATH = os.path.join(RESULTS, "hysys_pid.txt")
WATCHDOG_SECONDS = int(os.environ.get("PROBE_WATCHDOG", "900"))
T0 = time.time()
APP: dict = {"hysys": None, "pids": set()}
COMPONENTS = ["Hydrogen", "Methane", "Benzene", "Toluene"]
SKIP = {"QueryInterface", "AddRef", "Release", "GetTypeInfoCount", "GetTypeInfo", "GetIDsOfNames", "Invoke", "Application", "Parent", "IsValid", "OpenStorage", "UniqueID", "TaggedName", "Moniker", "TypeName", "VisibleTypeName", "GetUserVariable", "CreateUserVariable"}


def rec(step, **kw):
    entry = {"t": round(time.time() - T0, 2), "step": step, **kw}
    with open(LOG_PATH, "a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, default=str, ensure_ascii=False) + "\n")
    print(f"[{entry['t']:8.2f}s] {step}: {json.dumps(kw, default=str, ensure_ascii=False)[:1500]}", flush=True)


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
            if name in SKIP:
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
        rec(step, ok=False, seconds=round(time.time() - started, 3), error=err(error), trace=traceback.format_exc()[-600:], **kw)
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
    case = None
    for attempt in range(12):
        try:
            case = hysys.SimulationCases.Add(f"probe8_{STAMP}")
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
    fs, solver = case.Flowsheet, case.Solver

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
    rec("column.baseline", converged=safe(lambda: bool(cf.CfsConverged)), x_dist=safe(lambda: [round(float(v), 4) for v in dist.ComponentMolarFractionValue]), F_dist=get(dist, "MolarFlow", "kgmole/h"))

    def bind_and_run(type_name, name, goal, basis_member):
        out = {}
        spec = specs.Add(name, type_name)
        out["type"] = safe(lambda: str(spec.TypeName))
        out["Phase_before"] = val(spec, "Phase")
        out[f"{basis_member}_before"] = val(spec, basis_member)
        out["SpecifiedStage_before"] = safe(lambda: str(spec.SpecifiedStage))
        inc = safe(lambda: spec.IncludedComponents)
        out["IncludedComponents_members"] = sorted(member_table(inc)) if not isinstance(inc, dict) else inc
        out["IncludedComponents_before"] = names(inc) if not isinstance(inc, dict) else None
        draw_tries = []
        for label, value in (("Dist stream object", dist), ("'Dist' name", "Dist"), ("cf product block", safe(lambda: cf.Operations.Item("ProductBlock_Distillate")))):
            if isinstance(value, dict):
                draw_tries.append((label, "n/a"))
                continue
            try:
                spec.SpecifiedDraw = value
                draw_tries.append((label, "ok", safe(lambda: str(spec.SpecifiedDraw.name))))
                break
            except Exception as error:
                draw_tries.append((label, err(error)))
        out["SpecifiedDraw_tries"] = draw_tries
        try:
            spec.IncludedComponents.Add("Benzene")
            out["IncludedComponents.Add"] = "ok"
        except Exception as error:
            out["IncludedComponents.Add"] = err(error)
            try:
                spec.IncludedComponents.Add(2)
                out["IncludedComponents.Add(index)"] = "ok"
            except Exception as error2:
                out["IncludedComponents.Add(index)"] = err(error2)
        out["IncludedComponents_after"] = safe(lambda: names(spec.IncludedComponents))
        basis_tries = []
        for value in (0, 1, 2, 3):
            try:
                setattr(spec, basis_member, value)
                basis_tries.append((value, "ok", val(spec, basis_member)))
            except Exception as error:
                basis_tries.append((value, err(error)))
        out[f"{basis_member}_tries"] = basis_tries
        try:
            spec.GoalValue = goal
            out["goal"] = val(spec, "GoalValue")
        except Exception as error:
            out["goal"] = err(error)
        out["is_valid"] = safe(lambda: bool(spec.IsValid))
        specs.Item("Distillate Rate").IsActive = False
        spec.IsActive = True
        out["active"] = names(cf.ActiveSpecifications)
        out["dof"] = val(cf, "DegreesOfFreedom")
        started = time.time()
        cf.Run()
        wait_idle(case)
        out["run_s"] = round(time.time() - started, 3)
        out["converged"] = safe(lambda: bool(cf.CfsConverged))
        out["iter"] = val(cf, "CurrentIteration")
        out["x_dist"] = safe(lambda: [round(float(v), 4) for v in dist.ComponentMolarFractionValue])
        out["F_dist"] = get(dist, "MolarFlow", "kgmole/h")
        out["current"] = val(spec, "CurrentValue")
        out["error"] = val(spec, "ErrorValue")
        # restore the template pair for the next test
        spec.IsActive = False
        specs.Item("Distillate Rate").IsActive = True
        cf.Run()
        wait_idle(case)
        out["restored_converged"] = safe(lambda: bool(cf.CfsConverged))
        return out

    timed("spec.recovery.bind_run", lambda: bind_and_run("clmcomprecoveryspec", "Bz recovery", 0.99, "FlowBasis"))
    timed("spec.fraction.bind_run", lambda: bind_and_run("clmcompfracspec", "Bz fraction", 0.995, "FractionBasis"))

    def feed_stage():
        out = {}
        fsg = safe(lambda: tray.FeedStages)
        out["FeedStages_members"] = sorted(member_table(fsg)) if not isinstance(fsg, dict) else fsg
        out["FeedStages_names"] = names(fsg) if not isinstance(fsg, dict) else None
        out["cf_FeedStreams"] = names(cf.FeedStreams)
        fcs = safe(lambda: cf.FeedColumnStages)
        out["FeedColumnStages"] = names(fcs) if not isinstance(fcs, dict) else fcs
        feed_in_cf = safe(lambda: cf.FeedStreams.Item("ColFeed"))
        for label, arg in (("cf.FeedStreams.Item", feed_in_cf), ("main stream", cfeed), ("name", "ColFeed")):
            if isinstance(arg, dict):
                continue
            try:
                tray.SpecifyFeedLocation(arg, 7)
                out[f"SpecifyFeedLocation({label})"] = "ok"
                break
            except Exception as error:
                out[f"SpecifyFeedLocation({label})"] = err(error)
        out["FeedColumnStages_after_specify"] = safe(lambda: names(cf.FeedColumnStages))
        solver.CanSolve = False
        deleted = None
        for label, arg in (("cf.FeedStreams.Item", feed_in_cf), ("main stream", cfeed), ("name", "ColFeed")):
            if isinstance(arg, dict):
                continue
            try:
                tray.DeleteFeedStream(arg)
                deleted = label
                out[f"DeleteFeedStream({label})"] = "ok"
                break
            except Exception as error:
                out[f"DeleteFeedStream({label})"] = err(error)
        out["main_streams_after_delete"] = names(fs.MaterialStreams)
        out["col_feeds_after_delete"] = names(col.AttachedFeeds)
        try:
            tray.AddFeedStream("ColFeed", 7, False)
            out["AddFeedStream(7)"] = "ok"
        except Exception as error:
            out["AddFeedStream(7)"] = err(error)
        out["main_streams_after_add"] = names(fs.MaterialStreams)
        out["col_feeds_after_add"] = names(col.AttachedFeeds)
        new_name = next((n for n in out["col_feeds_after_add"] if n.startswith("ColFeed")), None)
        out["new_feed_name"] = new_name
        if new_name:
            s = fs.MaterialStreams.Item(new_name)
            out["new_feed_state_before"] = {"T": get(s, "Temperature", "C"), "F": get(s, "MolarFlow", "kgmole/h")}
            try:
                set_stream(s, 100.0, 200.0, 100.0, [0.0, 0.0, 0.5, 0.5])
                out["respecified"] = "ok"
            except Exception as error:
                out["respecified"] = err(error)
        solver.CanSolve = True
        wait_idle(case)
        cf.Run()
        wait_idle(case)
        out["converged_after_move"] = safe(lambda: bool(cf.CfsConverged))
        out["FeedColumnStages_after_move"] = safe(lambda: names(cf.FeedColumnStages))
        out["x_dist_after"] = safe(lambda: [round(float(v), 4) for v in dist.ComponentMolarFractionValue])
        out["deleted_by"] = deleted
        return out

    timed("feed_stage.move", feed_stage)

    def add_component():
        out = {"len_before": safe(lambda: len(list(dist.ComponentMolarFractionValue)))}
        solver.CanSolve = False
        bm.StartBasisChange()
        try:
            pkg.Components.Add("Biphenyl")
            out["add"] = "ok"
        except Exception as error:
            out["add"] = err(error)
        bm.EndBasisChange()
        solver.CanSolve = True
        wait_idle(case)
        cf.Run()
        wait_idle(case)
        out["components"] = names(pkg.Components)
        out["len_after"] = safe(lambda: len(list(dist.ComponentMolarFractionValue)))
        out["column_converged_after"] = safe(lambda: bool(cf.CfsConverged))
        out["x_dist"] = safe(lambda: [round(float(v), 4) for v in dist.ComponentMolarFractionValue])
        return out

    timed("component.add", add_component)

    base_path = os.path.join(RESULTS, f"probe8_{STAMP}.hsc")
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
