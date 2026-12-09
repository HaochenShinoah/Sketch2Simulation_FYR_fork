"""HYSYS COM probe 9: bind a created component spec to its draw (the one open item of probe 8).

Tries SpecifiedDraw with the column-internal stream objects (cf.MaterialStreams), the product
block operations, and the FeedColumnStages / ColumnStages items, for both clmcomprecoveryspec
and clmcompfracspec; reads SpecifiedDrawVar; runs the column after each successful bind.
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
LOG_PATH = os.path.join(RESULTS, f"probe9_{STAMP}.jsonl")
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
    print(f"[{entry['t']:8.2f}s] {step}: {json.dumps(kw, default=str, ensure_ascii=False)[:1800]}", flush=True)


def err(error):
    return str(error).replace("\n", " ")[:160]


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
            case = hysys.SimulationCases.Add(f"probe9_{STAMP}")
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
    rec("column.baseline", converged=safe(lambda: bool(cf.CfsConverged)), cf_material_streams=names(cf.MaterialStreams), cf_ops=names(cf.Operations), column_stages=safe(lambda: names(cf.ColumnStages)), feed_column_stages=safe(lambda: names(cf.FeedColumnStages)))
    # how does the template's own Distillate Rate spec reference its draw?
    dr = specs.Item("Distillate Rate")
    rec("template_spec.distillate_rate", members=sorted(member_table(dr)), draw=safe(lambda: str(dr.SpecifiedDraw.name)), draw_var=safe(lambda: str(dr.SpecifiedDrawVar)), stage=safe(lambda: str(dr.SpecifiedStage.name)), stage_var=safe(lambda: str(dr.SpecifiedStageVar)))

    def bind(type_name, name, goal):
        out = {}
        spec = specs.Add(name, type_name)
        spec.IncludedComponents.Add("Benzene")
        candidates = []
        for sname in names(cf.MaterialStreams):
            candidates.append((f"cf.MaterialStreams.Item({sname!r})", lambda s=sname: cf.MaterialStreams.Item(s)))
        for oname in names(cf.Operations):
            if "ProductBlock" in oname or "Condenser" in oname:
                candidates.append((f"cf.Operations.Item({oname!r})", lambda o=oname: cf.Operations.Item(o)))
        for cname in (safe(lambda: names(cf.ColumnStages)) or []):
            if isinstance(cname, str):
                candidates.append((f"cf.ColumnStages.Item({cname!r})", lambda c=cname: cf.ColumnStages.Item(c)))
        tries = []
        bound = None
        for label, fn in candidates:
            obj = safe(fn)
            if isinstance(obj, dict):
                tries.append((label, "lookup failed"))
                continue
            try:
                spec.SpecifiedDraw = obj
                tries.append((label, "ok", safe(lambda: str(spec.SpecifiedDraw.name))))
                bound = label
                break
            except Exception as error:
                tries.append((label, err(error)))
        out["draw_tries"] = tries
        out["bound_by"] = bound
        if bound is None:
            # try SpecifiedStage with the stage objects instead
            stage_tries = []
            for cname in (safe(lambda: names(cf.ColumnStages)) or []):
                obj = safe(lambda c=cname: cf.ColumnStages.Item(c))
                if isinstance(obj, dict):
                    continue
                try:
                    spec.SpecifiedStage = obj
                    stage_tries.append((cname, "ok"))
                    bound = f"SpecifiedStage={cname}"
                    break
                except Exception as error:
                    stage_tries.append((cname, err(error)))
            out["stage_tries"] = stage_tries
        spec.GoalValue = goal
        specs.Item("Distillate Rate").IsActive = False
        spec.IsActive = True
        out["active"] = names(cf.ActiveSpecifications)
        out["dof"] = val(cf, "DegreesOfFreedom")
        started = time.time()
        cf.Run()
        wait_idle(case)
        out["run_s"] = round(time.time() - started, 3)
        out["converged"] = safe(lambda: bool(cf.CfsConverged))
        out["x_dist"] = safe(lambda: [round(float(v), 4) for v in dist.ComponentMolarFractionValue])
        out["F_dist"] = get(dist, "MolarFlow", "kgmole/h")
        out["current"] = val(spec, "CurrentValue")
        out["error"] = val(spec, "ErrorValue")
        spec.IsActive = False
        specs.Item("Distillate Rate").IsActive = True
        cf.Run()
        wait_idle(case)
        out["restored"] = safe(lambda: bool(cf.CfsConverged))
        return out

    for type_name, name, goal in (("clmcomprecoveryspec", "Bz recovery", 0.99), ("clmcompfracspec", "Bz fraction", 0.995)):
        try:
            rec(f"bind.{type_name}", result=bind(type_name, name, goal))
        except Exception as error:
            rec(f"bind.{type_name}", error=err(error), trace=traceback.format_exc()[-500:])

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
