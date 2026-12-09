"""HYSYS COM optimization-loop feasibility probe (planning aid for the s2s optimization layer).

Starts its own Aspen HYSYS instance, builds a tiny flowsheet and measures what an
optimizer-in-the-loop needs from the simulator:

  1. setting stream conditions / compositions and unit specifications through COM
  2. solving (automatic on set, or hold-and-release with Solver.CanSolve) and timing
  3. detecting convergence / failure (IsKnown flags, column convergence members)
  4. reading results (duties, flows, compositions)
  5. column specifications (Specifications.Item(...).GoalValue, Run) and an infeasible spec
  6. reaction-set COM members (introspection only; non-fatal)
  7. reset cost: SaveAs a base case, Close, Open again
  8. member tables of the objects an optimizer would touch (status-like members)

Nothing in the Sketch2Simulation fork is touched. Every step is recorded as one JSON line
in results/probe_<stamp>.jsonl, so a hang still leaves the partial record. A watchdog
thread force-exits the process after PROBE_WATCHDOG seconds (default 900).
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

import pythoncom  # noqa: F401  (keeps COM threading model consistent with the template)
from win32com.client import DispatchEx

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS = os.path.join(HERE, "results")
os.makedirs(RESULTS, exist_ok=True)
STAMP = datetime.now().strftime("%Y%m%d_%H%M%S")
LOG_PATH = os.path.join(RESULTS, f"probe_{STAMP}.jsonl")
PID_PATH = os.path.join(RESULTS, "hysys_pid.txt")
WATCHDOG_SECONDS = int(os.environ.get("PROBE_WATCHDOG", "900"))
VISIBLE = os.environ.get("PROBE_VISIBLE", "0") == "1"

T0 = time.time()
APP: dict = {"hysys": None, "pids": set()}

COMPONENTS = ["Benzene", "Toluene", "Hydrogen", "Methane"]


# ----------------------------------------------------------------------------- utilities
def rec(step: str, **kw):
    entry = {"t": round(time.time() - T0, 2), "step": step, **kw}
    with open(LOG_PATH, "a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, default=str, ensure_ascii=False) + "\n")
    short = json.dumps({k: v for k, v in kw.items()}, default=str, ensure_ascii=False)
    print(f"[{entry['t']:8.2f}s] {step}: {short[:400]}", flush=True)
    return entry


def err(error: BaseException) -> str:
    return str(error).replace("\n", " ")[:220]


def hysys_pids() -> set[int]:
    try:
        raw = subprocess.run(
            ["tasklist", "/FI", "IMAGENAME eq AspenHysys.exe", "/FO", "CSV"],
            capture_output=True,
            timeout=30,
        ).stdout.decode("mbcs", "replace")
    except Exception:
        return set()
    return {
        int(line.split('","')[1])
        for line in raw.splitlines()
        if line.startswith('"AspenHysys.exe"')
    }


def member_table(obj) -> dict:
    """Members from the COM type information: name -> kinds (method/get/put/putref)."""
    try:
        info = obj._oleobj_.GetTypeInfo()
        attr = info.GetTypeAttr()
        out: dict[str, list[str]] = {}
        for i in range(attr.cFuncs):
            desc = info.GetFuncDesc(i)
            name = info.GetNames(desc.memid)[0]
            kind = {1: "method", 2: "get", 4: "put", 8: "putref"}.get(desc.invkind, "?")
            out.setdefault(name, []).append(kind)
        for i in range(attr.cVars):
            desc = info.GetVarDesc(i)
            name = info.GetNames(desc.memid)[0]
            out.setdefault(name, []).append("var")
        return out
    except Exception as error:
        return {"<error>": [err(error)]}


def status_like(table: dict) -> dict:
    keys = ("status", "converg", "known", "solv", "error", "warn", "run", "reset", "active")
    return {k: v for k, v in table.items() if any(key in k.lower() for key in keys)}


def names(collection) -> list[str]:
    try:
        return [str(n) for n in collection.Names]
    except Exception:
        return []


def safe(fn, default=None):
    try:
        return fn()
    except Exception as error:
        return {"error": err(error)} if default is None else default


def timed(step: str, fn, **kw):
    started = time.time()
    try:
        out = fn()
        rec(step, ok=True, seconds=round(time.time() - started, 3), result=out, **kw)
        return out, None
    except Exception as error:
        rec(step, ok=False, seconds=round(time.time() - started, 3), error=err(error), **kw)
        return None, error


def wait_solved(case, timeout: float = 180.0):
    """Poll Solver.IsSolving; returns seconds waited, or None on timeout."""
    started = time.time()
    while time.time() - started < timeout:
        try:
            if not case.Solver.IsSolving:
                return round(time.time() - started, 3)
        except Exception:
            pass
        time.sleep(0.05)
    return None


def is_known(var):
    try:
        return bool(var.IsKnown)
    except Exception as error:
        return f"<{err(error)}>"


def stream_state(stream) -> dict:
    return {
        "T_C": safe(lambda: stream.Temperature.GetValue("C")),
        "P_kPa": safe(lambda: stream.Pressure.GetValue("kPa")),
        "F_kgmole_h": safe(lambda: stream.MolarFlow.GetValue("kgmole/h")),
        "vf": safe(lambda: stream.VapourFraction.Value),
        "x": safe(lambda: [round(float(v), 5) for v in stream.ComponentMolarFractionValue]),
        "known": {
            "T": is_known(stream.Temperature),
            "P": is_known(stream.Pressure),
            "F": is_known(stream.MolarFlow),
            "x": safe(lambda: bool(stream.ComponentMolarFraction.IsKnown)),
        },
    }


def set_composition(stream, fracs: list[float]) -> str:
    tries = []
    try:
        stream.ComponentMolarFraction.SetValues(fracs, "")
        return "ComponentMolarFraction.SetValues(list, '')"
    except Exception as error:
        tries.append(("SetValues", err(error)))
    try:
        stream.ComponentMolarFractionValue = fracs
        return "ComponentMolarFractionValue = list"
    except Exception as error:
        tries.append(("ComponentMolarFractionValue", err(error)))
    try:
        stream.ComponentMolarFraction.Values = fracs
        return "ComponentMolarFraction.Values = list"
    except Exception as error:
        tries.append(("Values", err(error)))
    raise RuntimeError(f"no composition setter worked: {tries}")


def set_first(obj, members: list[str], value, unit: str) -> str:
    """Try member.SetValue(value, unit) on the first member that exists; return its name."""
    tries = []
    for member in members:
        try:
            getattr(obj, member).SetValue(value, unit)
            return member
        except Exception as error:
            tries.append((member, err(error)))
    raise RuntimeError(f"none of {members} accepted SetValue: {tries}")


def watchdog():
    time.sleep(WATCHDOG_SECONDS)
    rec("watchdog", message=f"{WATCHDOG_SECONDS}s elapsed; forcing exit", pids=sorted(APP["pids"]))
    try:
        APP["hysys"].Quit()
    except Exception:
        pass
    os._exit(3)


threading.Thread(target=watchdog, daemon=True).start()


# ----------------------------------------------------------------------------- probe
def main() -> int:
    rec("start", python=sys.version.split()[0], visible=VISIBLE, watchdog_s=WATCHDOG_SECONDS)

    # 0. start HYSYS
    before = hysys_pids()
    started = time.time()
    hysys = DispatchEx("HYSYS.Application")
    APP["hysys"] = hysys
    created = hysys_pids() - before
    APP["pids"] = created
    with open(PID_PATH, "w", encoding="utf-8") as handle:
        handle.write(",".join(str(p) for p in sorted(created)))
    rec("dispatch", seconds=round(time.time() - started, 2), new_pids=sorted(created))
    timed("visible", lambda: setattr(hysys, "Visible", VISIBLE))

    case = None
    for attempt in range(12):
        try:
            case = hysys.SimulationCases.Add(f"probe_{STAMP}")
            break
        except Exception as error:
            rec("SimulationCases.Add", attempt=attempt, error=err(error))
            time.sleep(5)
    if case is None:
        rec("fatal", message="no simulation case")
        return 2
    rec("case", ok=True, seconds=round(time.time() - started, 2))

    # 1. basis
    def basis():
        bm = case.BasisManager
        bm.StartBasisChange()
        pkg = bm.FluidPackages.Add()
        pkg.PropertyPackageName = "PengRob"
        for comp in COMPONENTS:
            pkg.Components.Add(comp)
        bm.EndBasisChange()
        return {"package": str(pkg.PropertyPackageName), "components": names(pkg.Components)}

    timed("basis", basis)
    flowsheet = case.Flowsheet
    solver = case.Solver

    rec("members.solver", table=member_table(solver))
    rec("members.case.status_like", table=status_like(member_table(case)))

    # 2. flowsheet A: Feed -> Heater -> Cooler -> Separator, built with the solver held
    timed("solver.hold", lambda: setattr(solver, "CanSolve", False))

    feed = flowsheet.MaterialStreams.Add("Feed")
    rec("members.stream.status_like", table=status_like(member_table(feed)))

    def spec_feed():
        feed.Temperature.SetValue(25.0, "C")
        feed.Pressure.SetValue(3500.0, "kPa")
        feed.MolarFlow.SetValue(100.0, "kgmole/h")
        how = set_composition(feed, [0.0, 0.5, 0.45, 0.05])
        return {"composition_setter": how, "state": stream_state(feed)}

    timed("spec.feed", spec_feed)

    heater = flowsheet.Operations.Add("E-100", "heaterop")
    hot = flowsheet.MaterialStreams.Add("Hot")
    q_heater = flowsheet.EnergyStreams.Add("Q-E100")
    cooler = flowsheet.Operations.Add("E-101", "coolerop")
    cold = flowsheet.MaterialStreams.Add("Cold")
    q_cooler = flowsheet.EnergyStreams.Add("Q-E101")
    sep = flowsheet.Operations.Add("V-100", "flashtank")
    vap = flowsheet.MaterialStreams.Add("Vap")
    liq = flowsheet.MaterialStreams.Add("Liq")

    def connect_a():
        heater.FeedStream = feed
        heater.ProductStream = hot
        heater.EnergyStream = q_heater
        cooler.FeedStream = hot
        cooler.ProductStream = cold
        cooler.EnergyStream = q_cooler
        sep.Feeds.Add(cold)
        sep.VapourProduct = vap
        sep.LiquidProduct = liq
        return {
            "heater": (names(heater.AttachedFeeds), names(heater.AttachedProducts)),
            "cooler": (names(cooler.AttachedFeeds), names(cooler.AttachedProducts)),
            "sep": (names(sep.AttachedFeeds), names(sep.AttachedProducts)),
        }

    timed("connect.A", connect_a)
    rec("members.heater.status_like", table=status_like(member_table(heater)))
    rec("members.heater.pressure_like", table={k: v for k, v in member_table(heater).items() if "press" in k.lower() or "delta" in k.lower() or "duty" in k.lower()})

    def spec_a():
        dp_heater = set_first(heater, ["DeltaP", "PressureDrop"], 0.0, "kPa")
        dp_cooler = set_first(cooler, ["DeltaP", "PressureDrop"], 0.0, "kPa")
        hot.Temperature.SetValue(600.0, "C")
        cold.Temperature.SetValue(40.0, "C")
        return {"dp_member_heater": dp_heater, "dp_member_cooler": dp_cooler}

    timed("spec.A", spec_a)

    # release the solver once: one solve pass for everything specified above
    def release():
        solver.CanSolve = True
        waited = wait_solved(case)
        return {"waited_s": waited, "is_solving": safe(lambda: bool(solver.IsSolving))}

    timed("solver.release.A", release)

    def read_a():
        return {
            "Hot": stream_state(hot),
            "Cold": stream_state(cold),
            "Vap": stream_state(vap),
            "Liq": stream_state(liq),
            "Q_heater_kW": safe(lambda: q_heater.HeatFlow.GetValue("kW")),
            "Q_cooler_kW": safe(lambda: q_cooler.HeatFlow.GetValue("kW")),
            "Q_heater_known": is_known(q_heater.HeatFlow),
        }

    timed("read.A", read_a)

    # 3. evaluation loop timing, solver active (every SetValue triggers a solve)
    loop_active = []
    for i in range(1, 9):
        started = time.time()
        try:
            hot.Temperature.SetValue(500.0 + 15.0 * i, "C")
            cold.Temperature.SetValue(30.0 + 2.0 * i, "C")
            waited = wait_solved(case)
            out = {
                "i": i,
                "seconds": round(time.time() - started, 3),
                "waited_s": waited,
                "Q_heater_kW": safe(lambda: round(float(q_heater.HeatFlow.GetValue("kW")), 2)),
                "Vap_F": safe(lambda: round(float(vap.MolarFlow.GetValue("kgmole/h")), 3)),
                "Liq_known": is_known(liq.MolarFlow),
            }
        except Exception as error:
            out = {"i": i, "seconds": round(time.time() - started, 3), "error": err(error)}
        loop_active.append(out)
    rec("loop.active", evaluations=loop_active)

    # 4. evaluation loop timing, hold -> set -> release
    loop_held = []
    for i in range(1, 9):
        started = time.time()
        try:
            solver.CanSolve = False
            hot.Temperature.SetValue(500.0 + 15.0 * i, "C")
            cold.Temperature.SetValue(30.0 + 2.0 * i, "C")
            feed.Pressure.SetValue(3000.0 + 50.0 * i, "kPa")
            solver.CanSolve = True
            waited = wait_solved(case)
            out = {
                "i": i,
                "seconds": round(time.time() - started, 3),
                "waited_s": waited,
                "Q_heater_kW": safe(lambda: round(float(q_heater.HeatFlow.GetValue("kW")), 2)),
                "Vap_F": safe(lambda: round(float(vap.MolarFlow.GetValue("kgmole/h")), 3)),
            }
        except Exception as error:
            out = {"i": i, "seconds": round(time.time() - started, 3), "error": err(error)}
        loop_held.append(out)
    rec("loop.held", evaluations=loop_held)

    # 5. failure signals on flowsheet A
    def bad_temperature():
        cold.Temperature.SetValue(-300.0, "C")  # below absolute zero: expect a COM error
        return stream_state(cold)

    timed("fail.below_absolute_zero", bad_temperature)
    timed("fail.restore_cold", lambda: cold.Temperature.SetValue(40.0, "C"))

    def negative_duty():
        hot.Temperature.SetValue(10.0, "C")  # heater outlet colder than inlet: negative duty
        wait_solved(case)
        return {"Q_heater_kW": safe(lambda: q_heater.HeatFlow.GetValue("kW")), "Hot": stream_state(hot)}

    timed("fail.heater_negative_duty", negative_duty)
    timed("fail.restore_hot", lambda: hot.Temperature.SetValue(600.0, "C"))

    def overspecify():
        # Hot already has T from the spec and P from the heater; forcing a flow on it over-specifies
        hot.MolarFlow.SetValue(120.0, "kgmole/h")
        wait_solved(case)
        return {"Hot": stream_state(hot), "Feed": stream_state(feed)}

    timed("fail.overspecify", overspecify)
    timed("fail.restore_overspec", lambda: hot.MolarFlow.Erase())
    rec("members.realvariable", table=member_table(hot.MolarFlow))

    # 6. column: feed -> distillation, specifications and convergence
    col = flowsheet.Operations.Add("T-100", "distillation")
    timed("column.template", lambda: col.LoadColumnTemplate())
    cf = col.ColumnFlowsheet
    rec("members.columnflowsheet", table=member_table(cf))
    rec("column.subops", ops={name: safe(lambda n=name: str(cf.Operations.Item(n).TypeName)) for name in names(cf.Operations)})

    tray = None
    for name in names(cf.Operations):
        op = cf.Operations.Item(name)
        if "tray" in str(safe(lambda: op.TypeName, "")).lower():
            tray = op
            break
    cond = safe(lambda: cf.Operations.Item("Condenser"))
    reb = safe(lambda: cf.Operations.Item("Reboiler"))
    rec("members.tray.pressure_like", table={k: v for k, v in member_table(tray).items() if "press" in k.lower() or "stage" in k.lower()})
    rec("members.condenser.pressure_like", table={k: v for k, v in member_table(cond).items() if "press" in k.lower() or "type" in k.lower() or "duty" in k.lower()})
    rec("members.reboiler.pressure_like", table={k: v for k, v in member_table(reb).items() if "press" in k.lower() or "type" in k.lower() or "duty" in k.lower()})
    rec("condenser.type", value=safe(lambda: cond.CondenserType))

    timed("solver.hold.column", lambda: setattr(solver, "CanSolve", False))

    def column_feed():
        tray.AddFeedStream("ColFeed", 5, False)
        cfeed = flowsheet.MaterialStreams.Item("ColFeed")
        cfeed.Temperature.SetValue(100.0, "C")
        cfeed.Pressure.SetValue(200.0, "kPa")
        cfeed.MolarFlow.SetValue(100.0, "kgmole/h")
        how = set_composition(cfeed, [0.5, 0.5, 0.0, 0.0])
        return {"setter": how, "col_feeds": names(col.AttachedFeeds), "state": stream_state(cfeed)}

    timed("column.feed", column_feed)
    dist = flowsheet.MaterialStreams.Add("Dist")
    btms = flowsheet.MaterialStreams.Add("Btms")
    q_cond = flowsheet.EnergyStreams.Add("Q-Cond")
    q_reb = flowsheet.EnergyStreams.Add("Q-Reb")

    def column_products():
        col.TopLiquidProduct = dist
        col.BtmLiquidProduct = btms
        out = {"products": names(col.AttachedProducts)}
        tries = []
        for member in ("CondenserDuty", "CondenserEnergyStream"):
            try:
                setattr(col, member, q_cond)
                tries.append((member, "ok"))
                break
            except Exception as error:
                tries.append((member, err(error)))
        for member in ("ReboilerDuty", "ReboilerEnergyStream"):
            try:
                setattr(col, member, q_reb)
                tries.append((member, "ok"))
                break
            except Exception as error:
                tries.append((member, err(error)))
        out["energy_tries"] = tries
        out["cf_energy_streams"] = names(cf.EnergyStreams)
        out["col_energy_members"] = {k: v for k, v in member_table(col).items() if "energy" in k.lower() or "duty" in k.lower()}
        return out

    timed("column.products", column_products)

    def column_pressures():
        tried = []
        # candidates on the condenser / reboiler objects
        for label, obj in (("Condenser", cond), ("Reboiler", reb)):
            value = 180.0 if label == "Condenser" else 200.0
            for member in ("Pressure", "VesselPressure", "OperatingPressure"):
                try:
                    getattr(obj, member).SetValue(value, "kPa")
                    tried.append((label, member, "ok"))
                    break
                except Exception as error:
                    tried.append((label, member, err(error)))
        # candidates on the tray section
        for member in ("TopStagePressure", "BottomStagePressure", "TopPressure", "BottomPressure"):
            try:
                getattr(tray, member).SetValue(185.0 if "Top" in member else 195.0, "kPa")
                tried.append(("Tray", member, "ok"))
            except Exception as error:
                tried.append(("Tray", member, err(error)))
        # candidates through the product streams
        for label, stream, value in (("Dist", dist, 180.0), ("Btms", btms, 200.0)):
            try:
                stream.Pressure.SetValue(value, "kPa")
                tried.append((label, "stream.Pressure", "ok"))
            except Exception as error:
                tried.append((label, "stream.Pressure", err(error)))
        return tried

    timed("column.pressures", column_pressures)

    specs = cf.Specifications
    spec_names = names(specs)
    rec("column.spec_names", names=spec_names)
    first_spec = safe(lambda: specs.Item(spec_names[0]))
    rec("members.spec", table=member_table(first_spec))

    def spec_table():
        table = {}
        for name in spec_names:
            spec = specs.Item(name)
            table[name] = {
                "active": safe(lambda: bool(spec.IsActive)),
                "estimate": safe(lambda: bool(spec.IsEstimate)),
                "goal": safe(lambda: spec.GoalValue),
                "current": safe(lambda: spec.CurrentValue),
            }
        return table

    timed("column.spec_table.before", spec_table)

    def set_specs():
        rr = specs.Item("Reflux Ratio")
        dr = specs.Item("Distillate Rate")
        out = {}
        rr.GoalValue = 2.0
        rr.IsActive = True
        out["reflux_ratio"] = "GoalValue=2.0"
        try:
            dr.Goal.SetValue(50.0, "kgmole/h")
            out["distillate_rate"] = "Goal.SetValue(50 kgmole/h)"
        except Exception as error:
            dr.GoalValue = 50.0 / 3600.0  # internal unit assumed kgmole/s
            out["distillate_rate"] = f"GoalValue=50/3600 (Goal.SetValue failed: {err(error)})"
        dr.IsActive = True
        for name in spec_names:
            if name not in ("Reflux Ratio", "Distillate Rate"):
                try:
                    specs.Item(name).IsActive = False
                except Exception:
                    pass
        return out

    timed("column.set_specs", set_specs)
    timed("column.spec_table.after", spec_table)

    def converged_flags():
        out = {}
        for member in ("Converged", "CfsConverged", "IsConverged", "ConvergenceStatus", "Status"):
            out[member] = safe(lambda m=member: getattr(cf, m))
        out["col.Status"] = safe(lambda: col.Status)
        out["Dist.known"] = stream_state(dist)["known"]
        out["Btms.known"] = stream_state(btms)["known"]
        return out

    rec("column.flags.before_run", flags=converged_flags())

    def run_column():
        solver.CanSolve = True
        waited_main = wait_solved(case)
        started = time.time()
        cf.Run()
        run_s = round(time.time() - started, 3)
        waited = wait_solved(case)
        return {"waited_main_s": waited_main, "run_s": run_s, "waited_after_run_s": waited, "flags": converged_flags(), "Dist": stream_state(dist), "Btms": stream_state(btms), "Q_cond_kW": safe(lambda: q_cond.HeatFlow.GetValue("kW")), "Q_reb_kW": safe(lambda: q_reb.HeatFlow.GetValue("kW")), "cf_energy": {n: safe(lambda n=n: cf.EnergyStreams.Item(n).HeatFlow.GetValue("kW")) for n in names(cf.EnergyStreams)}}

    timed("column.run.1", run_column)

    # loop over reflux ratios
    loop_col = []
    for rr_value in (1.5, 3.0, 4.0, 1.2, 2.5):
        started = time.time()
        try:
            specs.Item("Reflux Ratio").GoalValue = rr_value
            cf.Run()
            waited = wait_solved(case)
            flags = converged_flags()
            loop_col.append({"rr": rr_value, "seconds": round(time.time() - started, 3), "waited_s": waited, "flags": {k: flags[k] for k in ("Converged", "CfsConverged", "Dist.known")}, "x_benzene_dist": safe(lambda: round(float(dist.ComponentMolarFractionValue[0]), 5)), "Q_reb_kW": safe(lambda: round(float(q_reb.HeatFlow.GetValue("kW")), 2))})
        except Exception as error:
            loop_col.append({"rr": rr_value, "seconds": round(time.time() - started, 3), "error": err(error)})
    rec("column.loop", evaluations=loop_col)

    def infeasible_spec():
        dr = specs.Item("Distillate Rate")
        try:
            dr.Goal.SetValue(100.0, "kgmole/h")  # all of the feed overhead with reflux 2.5: infeasible
        except Exception:
            dr.GoalValue = 100.0 / 3600.0
        started = time.time()
        cf.Run()
        waited = wait_solved(case)
        return {"run_s": round(time.time() - started, 3), "waited_s": waited, "flags": converged_flags(), "Dist": stream_state(dist)}

    timed("column.infeasible", infeasible_spec)

    def restore_spec():
        dr = specs.Item("Distillate Rate")
        try:
            dr.Goal.SetValue(50.0, "kgmole/h")
        except Exception:
            dr.GoalValue = 50.0 / 3600.0
        started = time.time()
        cf.Run()
        waited = wait_solved(case)
        return {"run_s": round(time.time() - started, 3), "waited_s": waited, "flags": converged_flags()}

    timed("column.restore_after_infeasible", restore_spec)

    def reset_and_rerun():
        cf.Reset()
        flags_after_reset = converged_flags()
        started = time.time()
        cf.Run()
        waited = wait_solved(case)
        return {"after_reset": flags_after_reset, "run_s": round(time.time() - started, 3), "waited_s": waited, "flags": converged_flags()}

    timed("column.reset_rerun", reset_and_rerun)

    # 7. reaction-set members (introspection; non-fatal)
    def reactions():
        bm = case.BasisManager
        out = {"Reactions": member_table(bm.Reactions), "ReactionSets": member_table(bm.ReactionSets)}
        bm.StartBasisChange()
        try:
            rxn = None
            tries = []
            for args in (("HDA", "Conversion"), ("HDA", "conversion"), ("HDA", 0)):
                try:
                    rxn = bm.Reactions.Add(*args)
                    tries.append((args, "ok"))
                    break
                except Exception as error:
                    tries.append((args, err(error)))
            out["add_tries"] = tries
            if rxn is not None:
                out["reaction_members"] = member_table(rxn)
                out["reaction_type"] = safe(lambda: str(rxn.TypeName))
                comp_tries = []
                for member, args in (("AddReactant", ("Toluene",)), ("AddComponent", ("Toluene",)), ("AddProduct", ("Benzene",))):
                    try:
                        getattr(rxn, member)(*args)
                        comp_tries.append((member, "ok"))
                    except Exception as error:
                        comp_tries.append((member, err(error)))
                out["component_tries"] = comp_tries
                out["components_after"] = safe(lambda: names(rxn.Components))
                for member in ("ReactionComponents", "Components", "StoichiometricCoefficients", "Conversion", "BaseComponent"):
                    out[f"rxn.{member}"] = safe(lambda m=member: str(type(getattr(rxn, m))))
            rset = None
            set_tries = []
            for args in (("Set-1",),):
                try:
                    rset = bm.ReactionSets.Add(*args)
                    set_tries.append((args, "ok"))
                except Exception as error:
                    set_tries.append((args, err(error)))
            out["set_tries"] = set_tries
            if rset is not None:
                out["set_members"] = member_table(rset)
            pkg = bm.FluidPackages.Item(0)
            out["fluidpkg_reaction_members"] = {k: v for k, v in member_table(pkg).items() if "react" in k.lower()}
        finally:
            bm.EndBasisChange()
        reactor = flowsheet.Operations.Add("R-100", "conversionreactorop")
        out["reactor_reaction_members"] = {k: v for k, v in member_table(reactor).items() if "react" in k.lower() or "conv" in k.lower()}
        return out

    timed("reactions.introspect", reactions)

    # 8. reset cost: save base, change, close, reopen
    base_path = os.path.join(RESULTS, f"probe_base_{STAMP}.hsc")

    def save_base():
        solver.CanSolve = True
        wait_solved(case)
        case.SaveAs(base_path)
        return {"path": base_path, "exists": os.path.exists(base_path), "size": os.path.getsize(base_path) if os.path.exists(base_path) else None}

    timed("reset.save_base", save_base)
    timed("reset.perturb", lambda: hot.Temperature.SetValue(450.0, "C"))

    def reopen():
        started = time.time()
        case.Close(False)
        closed_s = round(time.time() - started, 3)
        started = time.time()
        reopened = hysys.SimulationCases.Open(base_path)
        open_s = round(time.time() - started, 3)
        hot2 = reopened.Flowsheet.MaterialStreams.Item("Hot")
        return {"close_s": closed_s, "open_s": open_s, "Hot_T_after_reopen_C": safe(lambda: hot2.Temperature.GetValue("C")), "cases_open": names(hysys.SimulationCases)}

    reopened, _ = timed("reset.close_open", reopen)

    def reopen_solve_check():
        case2 = hysys.SimulationCases.Item(0)
        hot2 = case2.Flowsheet.MaterialStreams.Item("Hot")
        q2 = case2.Flowsheet.EnergyStreams.Item("Q-E100")
        started = time.time()
        hot2.Temperature.SetValue(650.0, "C")
        waited = wait_solved(case2)
        return {"seconds": round(time.time() - started, 3), "waited_s": waited, "Q_heater_kW": safe(lambda: q2.HeatFlow.GetValue("kW"))}

    timed("reset.solve_after_reopen", reopen_solve_check)

    # 9. quit
    started = time.time()
    try:
        hysys.Quit()
        rec("quit", ok=True, seconds=round(time.time() - started, 3))
    except Exception as error:
        rec("quit", ok=False, error=err(error))
    deadline = time.time() + 90
    alive = APP["pids"] & hysys_pids()
    while alive and time.time() < deadline:
        time.sleep(2)
        alive = APP["pids"] & hysys_pids()
    rec("exit", still_alive=sorted(alive), seconds_since_quit=round(time.time() - started, 1))
    if alive:
        for pid in alive:
            subprocess.run(["taskkill", "/PID", str(pid), "/F"], capture_output=True)
        rec("killed", pids=sorted(alive))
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
