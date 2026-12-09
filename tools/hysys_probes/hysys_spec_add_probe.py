"""HYSYS COM probe 7: the three load-bearing calls the plan reviewers flagged as unverified.

1. Creating a component-recovery and a component-fraction (purity) column specification through
   ColumnFlowsheet.Specifications.Add(name, type) on the probe-2 column, wiring it to a product
   stream and component, activating it in place of Distillate Rate, and re-running.
2. Moving a column feed to another stage: reading tray.FeedStages, DeleteFeedStream +
   AddFeedStream at a new stage, and what happens to the exported main-flowsheet stream.
3. Inserting a Recycle operation into a loop that was wired directly (as the fork builds it):
   detaching a mixer feed (Feeds.Remove), adding the recycle's product stream as the new feed.
4. Adding a component to an existing fluid package after streams exist.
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
LOG_PATH = os.path.join(RESULTS, f"probe7_{STAMP}.jsonl")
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
    print(f"[{entry['t']:8.2f}s] {step}: {json.dumps(kw, default=str, ensure_ascii=False)[:1200]}", flush=True)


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
    return case, pkg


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
    case, pkg = new_case(hysys, f"probe7_{STAMP}")
    fs, solver = case.Flowsheet, case.Solver

    # ---- column (probe-2 recipe)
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
    rec("column.baseline", converged=safe(lambda: bool(cf.CfsConverged)), x_dist=safe(lambda: [round(float(v), 4) for v in dist.ComponentMolarFractionValue]))

    # ---- 1. add a recovery spec and a purity spec
    def add_specs():
        out = {"specs_members": member_table(specs)}
        created = {}
        for label, type_names in (("recovery", ["ColumnComponentRecoverySpec", "clmcomprecoveryspec", "Component Recovery", "comprecoveryspec"]), ("fraction", ["ColumnComponentFractionSpec", "clmcompfracspec", "Component Fraction", "compfracspec"])):
            tries = []
            spec = None
            for t in type_names:
                try:
                    spec = specs.Add(f"Bz {label}", t)
                    tries.append((t, "ok", safe(lambda: str(spec.TypeName))))
                    break
                except Exception as error:
                    tries.append((t, err(error)))
            created[label] = {"tries": tries}
            if spec is not None:
                created[label]["members"] = member_table(spec)
        out["created"] = created
        out["spec_names_after"] = names(specs)
        return out, created

    (out1, created), _ = timed("specs.add", lambda: add_specs()[0]), None
    created = {}
    try:
        created = add_specs()[1] if False else created
    except Exception:
        pass
    # re-fetch the created specs by name
    rec_spec = safe(lambda: specs.Item("Bz recovery"))
    frac_spec = safe(lambda: specs.Item("Bz fraction"))

    def configure_spec(spec, label, goal, unit):
        out = {}
        if isinstance(spec, dict):
            return {"error": "spec not created"}
        table = member_table(spec)
        out["members"] = sorted(table)
        # candidate members for stream / component / phase / basis
        for member, value in (("Stream", dist), ("StreamName", "Dist"), ("Component", "Benzene"), ("ComponentName", "Benzene"), ("Basis", 0), ("Phase", 1), ("FlowBasis", 0)):
            if member in table:
                try:
                    setattr(spec, member, value)
                    out[f"set {member}"] = "ok"
                except Exception as error:
                    out[f"set {member}"] = err(error)
        for member in ("Components", "Streams", "ComponentNames", "StreamNames"):
            if member in table:
                obj = safe(lambda m=member: getattr(spec, m))
                out[f"{member}"] = {"names": names(obj) if not isinstance(obj, dict) else obj, "members": sorted(member_table(obj)) if not isinstance(obj, dict) else None}
                try:
                    getattr(spec, member).Add("Benzene" if "Component" in member else dist)
                    out[f"{member}.Add"] = "ok"
                except Exception as error:
                    out[f"{member}.Add"] = err(error)
        try:
            if unit:
                spec.Goal.SetValue(goal, unit)
            else:
                spec.GoalValue = goal
            out["goal_set"] = goal
        except Exception as error:
            out["goal_set"] = err(error)
        out["goal_readback"] = val(spec, "GoalValue")
        out["is_valid"] = safe(lambda: bool(spec.IsValid))
        return out

    timed("spec.recovery.configure", lambda: configure_spec(rec_spec, "recovery", 0.99, None))
    timed("spec.fraction.configure", lambda: configure_spec(frac_spec, "fraction", 0.995, None))

    def activate_and_run(spec, deactivate="Distillate Rate"):
        if isinstance(spec, dict):
            return {"error": "spec not created"}
        out = {}
        try:
            specs.Item(deactivate).IsActive = False
            spec.IsActive = True
            out["active"] = names(cf.ActiveSpecifications)
            out["dof"] = val(cf, "DegreesOfFreedom")
        except Exception as error:
            out["activate"] = err(error)
        cf.Run()
        wait_idle(case)
        out["converged"] = safe(lambda: bool(cf.CfsConverged))
        out["x_dist"] = safe(lambda: [round(float(v), 4) for v in dist.ComponentMolarFractionValue])
        out["F_dist"] = get(dist, "MolarFlow", "kgmole/h")
        out["spec_current"] = val(spec, "CurrentValue")
        out["spec_error"] = val(spec, "ErrorValue")
        return out

    timed("spec.recovery.run", lambda: activate_and_run(rec_spec))
    timed("spec.fraction.run", lambda: activate_and_run(frac_spec, deactivate="Bz recovery"))

    # ---- 2. feed stage move
    def feed_stage():
        out = {}
        fsg = safe(lambda: tray.FeedStages)
        out["FeedStages_members"] = sorted(member_table(fsg)) if not isinstance(fsg, dict) else fsg
        out["FeedStages_names"] = names(fsg) if not isinstance(fsg, dict) else None
        out["cf_FeedStreams"] = names(cf.FeedStreams)
        out["cf_FeedColumnStages"] = safe(lambda: list(cf.FeedColumnStages) if not hasattr(cf.FeedColumnStages, "Names") else names(cf.FeedColumnStages))
        feed_in_cf = safe(lambda: cf.FeedStreams.Item("ColFeed"))
        for arg in (feed_in_cf, cfeed, "ColFeed"):
            try:
                tray.SpecifyFeedLocation(arg, 7)
                out[f"SpecifyFeedLocation({type(arg).__name__})"] = "ok"
                break
            except Exception as error:
                out[f"SpecifyFeedLocation({type(arg).__name__})"] = err(error)
        out["stages_before_delete"] = safe(lambda: list(cf.FeedColumnStages))
        # re-creation path: delete the tray feed, add it again on another stage
        try:
            tray.DeleteFeedStream(feed_in_cf if not isinstance(feed_in_cf, dict) else cfeed)
            out["DeleteFeedStream"] = "ok"
        except Exception as error:
            out["DeleteFeedStream"] = err(error)
            try:
                tray.DeleteFeedStream("ColFeed")
                out["DeleteFeedStream(name)"] = "ok"
            except Exception as error2:
                out["DeleteFeedStream(name)"] = err(error2)
        out["main_streams_after_delete"] = names(fs.MaterialStreams)
        out["col_feeds_after_delete"] = names(col.AttachedFeeds)
        solver.CanSolve = False
        try:
            tray.AddFeedStream("ColFeed", 7, False)
            out["AddFeedStream(7)"] = "ok"
        except Exception as error:
            out["AddFeedStream(7)"] = err(error)
        out["main_streams_after_add"] = names(fs.MaterialStreams)
        out["col_feeds_after_add"] = names(col.AttachedFeeds)
        new_feed = None
        for candidate in ("ColFeed_2", "ColFeed"):
            try:
                s = fs.MaterialStreams.Item(candidate)
                if candidate in out["col_feeds_after_add"]:
                    new_feed = (candidate, s)
                    break
            except Exception:
                continue
        if new_feed is not None:
            name, s = new_feed
            if get(s, "MolarFlow", "kgmole/h") in (-32767.0,) or isinstance(get(s, "MolarFlow", "kgmole/h"), dict):
                set_stream(s, 100.0, 200.0, 100.0, [0.0, 0.0, 0.5, 0.5])
            out["new_feed"] = name
        solver.CanSolve = True
        wait_idle(case)
        cf.Run()
        wait_idle(case)
        out["converged_after_move"] = safe(lambda: bool(cf.CfsConverged))
        out["feed_stages_after"] = safe(lambda: list(cf.FeedColumnStages))
        out["x_dist_after"] = safe(lambda: [round(float(v), 4) for v in dist.ComponentMolarFractionValue])
        return out

    timed("feed_stage.move", feed_stage)

    # ---- 3. recycle insertion into a directly wired loop
    def recycle_insert():
        solver.CanSolve = False
        fresh = fs.MaterialStreams.Add("Fresh")
        set_stream(fresh, 25.0, 3000.0, 100.0, [0.95, 0.05, 0.0, 0.0])
        mixer = fs.Operations.Add("MIX-1", "mixerop")
        mixed = fs.MaterialStreams.Add("Mixed")
        rgas = fs.MaterialStreams.Add("RecycleGas")  # wired directly tee -> mixer, as the fork builds it
        mixer.Feeds.Add(fresh)
        mixer.Feeds.Add(rgas)
        mixer.Product = mixed
        tee = fs.Operations.Add("TEE-1", "teeop")
        purge = fs.MaterialStreams.Add("Purge")
        tee.FeedStream = mixed
        tee.Products.Add(purge)
        tee.Products.Add(rgas)
        tee.SplitsValue = (0.2, 0.8)
        out = {"mixer_feeds_before": names(mixer.AttachedFeeds), "feeds_members": sorted(member_table(mixer.Feeds))}
        # detach the directly wired recycle stream from the mixer
        detached = None
        for label, fn in (("Feeds.Remove(obj)", lambda: mixer.Feeds.Remove(rgas)), ("Feeds.Remove(name)", lambda: mixer.Feeds.Remove("RecycleGas")), ("Feeds.Remove(index)", lambda: mixer.Feeds.Remove(1))):
            try:
                fn()
                detached = label
                out[label] = "ok"
                break
            except Exception as error:
                out[label] = err(error)
        out["mixer_feeds_after_remove"] = names(mixer.AttachedFeeds)
        est = fs.MaterialStreams.Add("RecycleGas_est")
        set_stream(est, 25.0, 3000.0, 300.0, [0.7, 0.3, 0.0, 0.0])
        mixer.Feeds.Add(est)
        rcy = fs.Operations.Add("RCY-1", "recycle")
        rcy.FeedStream = rgas
        rcy.ProductStream = est
        out["mixer_feeds_final"] = names(mixer.AttachedFeeds)
        out["rcy_feeds_products"] = (names(rcy.AttachedFeeds), names(rcy.AttachedProducts))
        solver.CanSolve = True
        waited = wait_idle(case)
        time.sleep(0.5)
        out["waited"] = waited
        out["recycle_convergence"] = val(rcy, "RecycleConvergence")
        out["iterations"] = val(rcy, "IterationNumberValue")
        out["est_F"] = get(est, "MolarFlow", "kgmole/h")
        out["rgas_F"] = get(rgas, "MolarFlow", "kgmole/h")
        out["purge_F"] = get(purge, "MolarFlow", "kgmole/h")
        out["detached_by"] = detached
        return out

    timed("recycle.insert", recycle_insert)

    # ---- 4. add a component to the existing package
    def add_component():
        bm = case.BasisManager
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
        out["components"] = names(pkg.Components)
        out["len_after"] = safe(lambda: len(list(dist.ComponentMolarFractionValue)))
        out["feed_x_after"] = safe(lambda: [round(float(v), 4) for v in fs.MaterialStreams.Item("Fresh").ComponentMolarFractionValue])
        cf.Run()
        wait_idle(case)
        out["column_converged_after"] = safe(lambda: bool(cf.CfsConverged))
        return out

    timed("component.add", add_component)

    base_path = os.path.join(RESULTS, f"probe7_{STAMP}.hsc")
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
