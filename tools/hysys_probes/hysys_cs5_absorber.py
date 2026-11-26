"""HYSYS COM probe 12 (P12): cs5 (formaldehyde) completed and solved; can the absorber's product meet purity_min,
and which handle moves it? -- the second GUI afternoon of M1 (decision A1).

Plan v0.6 (docs/optimization/AGENT_STRUCTURE_PLAN.md, section 8, M1; change list item A1) asks for a time-boxed
afternoon in the GUI on the fork's cs5 case, which shows whether the absorber's product can meet purity_min and
which handle moves it: cs5's product leaves the absorber A-101, which has no condenser or reboiler and so no
specification to bind. Haochen asked (2026-11-13) for it to be done through COM first, with his manual check of
the saved cases in the GUI afterwards.

  input   runs/m1_cs5_a1/fork/outputs/Methanol_to_Formaldehyde_Absorption.hsc (copy of the cs5_updated build)
  data    the drawing's own stream table (images/cs5.png, a 2020 Tribhuvan University design; its balances close);
          purity_min: the 37 wt% formalin grade (methanol-free; Turton's formalin design project, Ullmann's
          Table 9), which is 0.2606 apparent mole fraction formaldehyde in S13. The plan and C0 store purity_min
          as a mole fraction, so P12 judges on the mole fraction and records the mass fraction beside it
  thermo  HYSYS NRTL (library formaldehyde-water and formaldehyde-methanol pairs), ideal vapour; no hydration
          chemistry exists in HYSYS V11, so the model is indicative: checked against two of Ullmann's VLE points

Steps: complete (Peng-Robinson -> NRTL; add Formaldehyde, Hydrogen, Oxygen, Nitrogen; remove the Air pseudo
component; two conversion reactions in one set, oxidation 77.8 % and dehydrogenation 22.2 % of the methanol fed,
which reproduce the drawing's reactor outlet (no usable kinetics exist: decision 3's answered-conversion path);
energy streams); specify from the drawing; solve once as the fork built the reactor (vapour outlet only, logged), then
with a liquid outlet added (zero flow); sweep the absorber water rate
S12; at the drawn rate and at the rate that meets purity_min, sweep the stage count (logging the stage pressures,
the feed stages and the convergence flags after each resize), the system pressure, the gas inlet and water
temperatures; at the rate that meets purity_min, sweep the feed water S1; read the phase split of the absorber's
gas feed S11 (a standalone copy flashed at its T and P); check NRTL against two of Ullmann's VLE points; save the
drawn point and a point that meets purity_min.

Outputs in results/: probe12_<stamp>.jsonl, probe12_cs5_a1.json, probe12_cs5_drawn.hsc and
probe12_cs5_at_purity.hsc (git-ignored; for the manual check in the GUI).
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
LOG_PATH = os.path.join(RESULTS, f"probe12_{STAMP}.jsonl")
FORK_CASE = os.path.join(REPO, "runs", "m1_cs5_a1", "fork", "outputs", "Methanol_to_Formaldehyde_Absorption.hsc")
DRAWN = os.path.join(RESULTS, "probe12_cs5_drawn.hsc")
AT_PURITY = os.path.join(RESULTS, "probe12_cs5_at_purity.hsc")
SUMMARY_JSON = os.path.join(RESULTS, "probe12_cs5_a1.json")
WATCHDOG_SECONDS = int(os.environ.get("PROBE_WATCHDOG", "1800"))
VISIBLE = os.environ.get("PROBE_VISIBLE", "0") == "1"
T0 = time.time()
APP: dict = {"hysys": None, "pids": set(), "shut": False}
SENTINEL = -32767.0

MW = {"H2O": 18.015, "Methanol": 32.042, "Formaldehyde": 30.026, "Hydrogen": 2.016, "Oxygen": 31.999, "Nitrogen": 28.013}
PURITY_MIN_W = 0.37  # mass fraction: the 37 wt% formalin grade, methanol-free
X_MIN = (PURITY_MIN_W / MW["Formaldehyde"]) / (PURITY_MIN_W / MW["Formaldehyde"] + (1.0 - PURITY_MIN_W) / MW["H2O"])  # 0.2606, the plan's unit
WATER = [500, 300, 200, 150, 120, 100, 90, 80, 70, 60, 50, 40, 30]  # kgmole/h of process water S12
AT_PURITY_WATER = 60.0  # kgmole/h: a point that meets purity_min with margin, saved for the manual check
S1_WATER = [20.0, 33.0, 45.0, 33.0]  # kgmole/h of feed water S1 (drawn 33), at the S12 that meets purity_min
# C-101: the ideal-gas (k = 1.4) estimate 72.9 % was run as 73 % on 2026-11-13 and gave S7 444.4 K in HYSYS; 71.6 %
# is that run's temperature rise scaled to the drawn 447.29 K
C101_EFFICIENCY = 71.6
# Ullmann's Encyclopedia, Formaldehyde: formaldehyde partial pressure about 0.30 kPa over 40 wt% at 30 C; over a
# boiling 47.5 wt% solution at 101.3 kPa the vapour is 33.1 wt% formaldehyde, a partial pressure of 23.4 kPa
ULLMANN = {"40 wt% at 30 C": {"p_HCHO_kPa": 0.30}, "47.5 wt% at 101.325 kPa": {"vapour_w_HCHO": 0.331, "p_HCHO_kPa": 23.4}}
DRAWN_T_K = {"Mixed water and methanol from mixer": 305.55, "Compressed air from compressor": 447.29, "Process feed to reactor": 421.85,
             "Absorbed product from absorber": 314.63}  # the drawing's stream table (images/cs5.png)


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
    t = time.perf_counter()
    case.Solver.CanSolve = True
    call = time.perf_counter() - t
    idle = wait_idle(case.Solver)
    return {"label": label, "call_s": round(call, 3), "idle_s": idle, "total_s": round(time.perf_counter() - t, 3)}


def save(case, path, label):
    case.Solver.CanSolve = True
    if os.path.exists(path):
        os.remove(path)
    out = {"path": path, "SaveAs": safe(lambda: (case.SaveAs(path), "returned")[1])}
    t = time.time()
    while time.time() - t < 10 and not os.path.exists(path):
        time.sleep(0.25)
    out["size"] = os.path.getsize(path) if os.path.exists(path) else None
    rec(f"{label}.save", **out)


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


def stream_state(s, comps):
    flows = safe(lambda: [num(v) for v in s.ComponentMolarFlowValue])
    return {"T_C": safe(lambda: num(s.Temperature.GetValue("C"))), "P_kPa": safe(lambda: num(s.Pressure.GetValue("kPa"))), "F_kgmole_h": safe(lambda: num(s.MolarFlow.GetValue("kgmole/h"))),
            "VF": safe(lambda: num(s.VapourFraction.GetValue(""))),
            "flows_kgmole_h": {c: (None if f is None else f * 3600.0) for c, f in zip(comps, flows)} if isinstance(flows, list) else flows}


def product(case, comps):
    S = case.Flowsheet.MaterialStreams

    def flows(n):
        v = safe(lambda: [num(x) for x in S.Item(n).ComponentMolarFlowValue])
        return None if not isinstance(v, list) or None in v else {c: f * 3600.0 for c, f in zip(comps, v)}

    f13, f11, f14 = flows("Absorbed product from absorber"), flows("Cooled product to absorber"), flows("Vapour from absorber")
    out = {"known": f13 is not None}
    if f13:
        mass = {c: f13[c] * MW[c] for c in comps}
        tot = sum(mass.values())
        out.update(w_HCHO=mass["Formaldehyde"] / tot, w_MeOH=mass["Methanol"] / tot, x_HCHO=f13["Formaldehyde"] / sum(f13.values()), S13_kgmole_h=sum(f13.values()), S13_kg_h=tot)
    if f11 and f13 and f11["Formaldehyde"]:
        out["HCHO_recovery"] = f13["Formaldehyde"] / f11["Formaldehyde"]
    if f14:
        out.update(offgas_HCHO_kgmole_h=f14["Formaldehyde"], offgas_O2=f14["Oxygen"] / sum(f14.values()), offgas_H2=f14["Hydrogen"] / sum(f14.values()))
    out["T_S13_C"] = safe(lambda: num(S.Item("Absorbed product from absorber").Temperature.GetValue("C")))
    out["T_S14_C"] = safe(lambda: num(S.Item("Vapour from absorber").Temperature.GetValue("C")))
    return out


def point(case, comps, label, writes):
    """Hold, write, release; run the absorber when it is unconverged or its products read unknown (after a
    stage-count change CfsConverged can read True while the products are unknown)."""
    case.Solver.CanSolve = False
    for w in writes:
        w()
    t = resolve(case, label)
    cf = case.Flowsheet.Operations.Item("Absorber").ColumnFlowsheet
    before = {"converged": safe(lambda: bool(cf.CfsConverged)), "product_known": product(case, comps).get("known")}
    ran = False
    if before["converged"] is not True or not before["product_known"]:
        safe(lambda: cf.Run())
        wait_idle(case.Solver)
        ran = True
    res = {"label": label, **t, "before_run": before, "column_run": ran, "absorber": safe(lambda: bool(cf.CfsConverged)), **product(case, comps)}
    res["meets_purity_min"] = isinstance(res.get("x_HCHO"), float) and res["x_HCHO"] >= X_MIN  # mole fraction, the plan's unit
    res["meets_37_wt_pct"] = isinstance(res.get("w_HCHO"), float) and res["w_HCHO"] >= PURITY_MIN_W
    rec("point", **res)
    return res


def complete_and_specify(hysys):
    started = time.perf_counter()
    case = hysys.SimulationCases.Open(FORK_CASE)
    safe(lambda: case.Activate())
    rec("open", path=FORK_CASE, seconds=round(time.perf_counter() - started, 2))
    case.Solver.CanSolve = False
    bm = case.BasisManager
    pkg = bm.FluidPackages.Item(0)
    out = {"before": {"package": safe(lambda: str(pkg.PropertyPackageName)), "components": names(pkg.Components)}}
    bm.StartBasisChange()
    try:
        out["package"] = try_assign(pkg, "PropertyPackageName", "NRTL")
        out["add"] = {c: safe(lambda c=c: (pkg.Components.Add(c), "ok")[1]) for c in ("Formaldehyde", "Hydrogen", "Oxygen", "Nitrogen")}
        out["remove Air"] = safe(lambda: (pkg.Components.Remove("Air"), "ok")[1])
        rpm = bm.ReactionPackageManager
        rset = rpm.ReactionSets.Add("Formaldehyde Set")
        rx = {}
        for name, reactants, stoich, conv in (("Oxidation", ("Methanol", "Oxygen", "Formaldehyde", "H2O"), (-1.0, -0.5, 1.0, 1.0), 77.8),
                                              ("Dehydrogenation", ("Methanol", "Formaldehyde", "Hydrogen"), (-1.0, 1.0, 1.0), 22.2)):
            r = rpm.Reactions.Add(name, "conversionrxn")
            for c in reactants:
                r.Reactants.Add(c)
            rx[name] = {"stoich": try_assign(r, "ReactantStoichCoefValue", stoich), "conversion_pct": try_assign(r, "ConversionCoefficientsValue", (conv, 0.0, 0.0)),
                        "base": safe(lambda r=r: str(r.BaseComponent)), "balance_error": safe(lambda r=r: plain(r.BalanceErrorValue))}
            rset.ActiveReactions.Add(name)
        rset.AssociateFluidPackage(pkg)
        out["reactions"] = rx
    finally:
        bm.EndBasisChange()
    comps = names(pkg.Components)
    out["after"] = {"package": safe(lambda: str(pkg.PropertyPackageName)), "components": comps}
    rec("basis", **out)

    fs = case.Flowsheet
    S, O = fs.MaterialStreams, fs.Operations

    def x(**kw):
        return [kw.get(c, 0.0) for c in comps]

    u = {
        "S1 water": set_stream(S.Item("Water feed"), 25.0, 100.0, 33.00, x(H2O=1.0)),
        "S2 methanol": set_stream(S.Item("Methanol feed"), 25.0, 101.0, 49.11, x(Methanol=1.0)),
        "S3 air": set_stream(S.Item("Air feed"), 25.0, 101.0, 117.00, x(Oxygen=0.21, Nitrogen=0.79)),
        "S12 water": set_stream(S.Item("Process water to absorber"), 25.0, 700.0, 500.0, x(H2O=1.0)),
    }
    for unit in ("Pump", "Heat Exchanger", "Compressor", "Product Cooler", "Product Cooler Condenser"):
        u["energy " + unit] = try_assign(O.Item(unit), "EnergyStream", fs.EnergyStreams.Add("Q-" + unit))
    u["P101 outlet 3.00 bar"] = set_stream(S.Item("Pressurized mixture from pump"), P=300.0)
    u["E101"] = {"dP": safe(lambda: (O.Item("Heat Exchanger").PressureDrop.SetValue(0.0, "kPa"), "ok")[1]), "T 398.15 K": set_stream(S.Item("Process mixture from heat exchanger"), T=125.0)}
    u["C101 outlet 3.00 bar"] = set_stream(S.Item("Compressed air from compressor"), P=300.0)
    u[f"C101 efficiency {C101_EFFICIENCY} % (for the drawn S7 447.29 K)"] = try_assign(O.Item("Compressor"), "CompAdiabaticEffValue", C101_EFFICIENCY)
    r101 = O.Item("Feed-bed Reactor")  # its liquid outlet is added in main(), after a logged solve without it
    u["R101 dP 3.00 -> 2.65 bar"] = try_assign(r101, "PressureDropValue", 35.0)
    u["R101 outlet 965.66 K"] = set_stream(S.Item("Product from reactor"), T=965.66 - 273.15)
    u["R101 reaction set"] = try_assign(r101, "ReactionSet", bm.ReactionPackageManager.ReactionSets.Item("Formaldehyde Set"))
    u["E102 613.15 K"] = {"dP": safe(lambda: (O.Item("Product Cooler").PressureDrop.SetValue(0.0, "kPa"), "ok")[1]), "T": set_stream(S.Item("Cooled product from reactor"), T=613.15 - 273.15)}
    u["E103 299.15 K"] = {"dP": safe(lambda: (O.Item("Product Cooler Condenser").PressureDrop.SetValue(0.0, "kPa"), "ok")[1]), "T": set_stream(S.Item("Cooled product to absorber"), T=299.15 - 273.15)}
    col = O.Item("Absorber")
    cf = col.ColumnFlowsheet
    tray = cf.Operations.Item("Main Tower")
    u["A101 2.65 bar"] = {"top": safe(lambda: (tray.TopStagePressure.SetValue(265.0, "kPa"), "ok")[1]), "bottom": safe(lambda: (tray.BottomStagePressure.SetValue(265.0, "kPa"), "ok")[1])}
    u["A101 feeds"] = {"top": safe(lambda: str(col.TopLiquidFeed.name)), "bottom": safe(lambda: str(col.BtmVapourFeed.name))}
    u["A101 template"] = {"trays": safe(lambda: plain(tray.NumberOfTrays)), "specs": names(cf.Specifications), "dof": safe(lambda: plain(cf.DegreesOfFreedom))}
    rec("specify", **u)
    return case, comps


def vle_checks(case, comps):
    fs = case.Flowsheet
    S, O = fs.MaterialStreams, fs.Operations
    out = {}
    for label, w, T, P in (("40 wt% at 30 C", 0.40, 30.0, None), ("47.5 wt% at 101.325 kPa", 0.475, None, 101.325)):
        n_f, n_w = w / MW["Formaldehyde"], (1 - w) / MW["H2O"]
        xf = n_f / (n_f + n_w)
        case.Solver.CanSolve = False
        s = S.Add(f"VLE {label}")
        s.ComponentMolarFraction.SetValues([xf if c == "Formaldehyde" else (1 - xf if c == "H2O" else 0.0) for c in comps], "")
        s.MolarFlow.SetValue(1.0, "kgmole/h")
        safe(lambda: s.VapourFraction.SetValue(0.001, ""))
        if T is not None:
            s.Temperature.SetValue(T, "C")
        else:
            s.Pressure.SetValue(P, "kPa")
        sep = O.Add(f"VLE sep {label}", "flashtank")
        sep.Feeds.Add(s)
        sep.VapourProduct = S.Add(f"VLE vap {label}")
        sep.LiquidProduct = S.Add(f"VLE liq {label}")
        resolve(case, "vle")
        y = safe(lambda: [num(v) for v in S.Item(f"VLE vap {label}").ComponentMolarFractionValue])
        Pb, Tb = safe(lambda: num(s.Pressure.GetValue("kPa"))), safe(lambda: num(s.Temperature.GetValue("C")))
        yf = y[comps.index("Formaldehyde")] if isinstance(y, list) else None
        res = {"x_HCHO": xf, "P_kPa": Pb, "T_C": Tb, "y_HCHO_mol": yf, "ullmann": ULLMANN[label]}
        if isinstance(yf, float) and isinstance(Pb, float):
            res["p_HCHO_kPa"] = yf * Pb
            res["vapour_w_HCHO"] = yf * MW["Formaldehyde"] / (yf * MW["Formaldehyde"] + (1 - yf) * MW["H2O"])
            res["p_HCHO_ratio_to_ullmann"] = res["p_HCHO_kPa"] / ULLMANN[label]["p_HCHO_kPa"]
        out[label] = res
        rec("vle", label=label, **res)
    return out


def s11_phase_split(case, comps):
    """The phase split of the absorber's gas feed S11: a standalone copy of S11 flashed at its own T and P (the
    flowsheet is not touched). How much of the formaldehyde reaches A-101 as vapour, and so is left to absorb?"""
    fs = case.Flowsheet
    S, O = fs.MaterialStreams, fs.Operations
    s11 = S.Item("Cooled product to absorber")
    T, P, F = num(s11.Temperature.GetValue("C")), num(s11.Pressure.GetValue("kPa")), num(s11.MolarFlow.GetValue("kgmole/h"))
    x = [num(v) for v in s11.ComponentMolarFractionValue]
    case.Solver.CanSolve = False
    c = S.Add("S11 copy")
    c.ComponentMolarFraction.SetValues(x, "")
    c.MolarFlow.SetValue(F, "kgmole/h")
    c.Temperature.SetValue(T, "C")
    c.Pressure.SetValue(P, "kPa")
    sep = O.Add("S11 copy flash", "flashtank")
    sep.Feeds.Add(c)
    sep.VapourProduct = S.Add("S11 copy vapour")
    sep.LiquidProduct = S.Add("S11 copy liquid")
    resolve(case, "S11 copy flash")
    vap = safe(lambda: {k: num(v) * 3600.0 for k, v in zip(comps, S.Item("S11 copy vapour").ComponentMolarFlowValue)})
    liq = safe(lambda: {k: num(v) * 3600.0 for k, v in zip(comps, S.Item("S11 copy liquid").ComponentMolarFlowValue)})
    res = {"T_C": T, "P_kPa": P, "F_kgmole_h": F, "VF": safe(lambda: num(s11.VapourFraction.GetValue(""))), "vapour_kgmole_h": vap, "liquid_kgmole_h": liq}
    if isinstance(vap, dict) and isinstance(liq, dict):
        hcho = vap["Formaldehyde"] + liq["Formaldehyde"]
        res["HCHO_share_in_vapour"] = vap["Formaldehyde"] / hcho if hcho else None
        res["light_gases_in_vapour_kgmole_h"] = sum(vap[k] for k in ("Hydrogen", "Oxygen", "Nitrogen"))
        res["condensables_in_vapour_kgmole_h"] = sum(vap[k] for k in ("H2O", "Methanol", "Formaldehyde"))
        lm = {k: liq[k] * MW[k] for k in comps}
        res["liquid_w_HCHO"] = lm["Formaldehyde"] / sum(lm.values()) if sum(lm.values()) else None
    rec("s11_phase_split", **res)
    return res


def main():
    os.makedirs(RESULTS, exist_ok=True)
    rec("start", visible=VISIBLE, fork_case=FORK_CASE, purity_min={"x_HCHO": X_MIN, "w_HCHO": PURITY_MIN_W, "unit": "mol fraction (the plan's), mass fraction beside it"})
    before = hysys_pids()
    if before is None or before:
        rec("refused", reason="an AspenHysys.exe process is already running (or tasklist failed)", pids=sorted(before or []))
        return 4
    if not os.path.exists(FORK_CASE):
        rec("refused", reason="the fork's cs5 build is missing; copy C:/work/Archive/outputs/cs5_updated into runs/m1_cs5_a1/fork/outputs")
        return 5
    threading.Thread(target=watchdog, daemon=True).start()
    from win32com.client import DispatchEx

    summary = {"purity_min": {"x_HCHO": X_MIN, "w_HCHO": PURITY_MIN_W, "source": "37 wt% formalin, methanol-free (Turton's formalin project; Ullmann Table 9)"}}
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
        case, comps = complete_and_specify(hysys)
        fs = case.Flowsheet
        S, O = fs.MaterialStreams, fs.Operations
        cf = O.Item("Absorber").ColumnFlowsheet
        tray = cf.Operations.Item("Main Tower")
        s12 = S.Item("Process water to absorber")
        # logged negative: the fork's build attaches only the reactor's drawn (vapour) outlet; solve once so, then add
        # a liquid outlet (zero flow)
        r101 = O.Item("Feed-bed Reactor")
        first = resolve(case, "first solve, the reactor without a liquid outlet")
        rec("solve_without_reactor_liquid", solve=first, reactor_products=names(r101.AttachedProducts),
            reactor_outlet_F=safe(lambda: num(S.Item("Product from reactor").MolarFlow.GetValue("kgmole/h"))),
            S13_F=safe(lambda: num(S.Item("Absorbed product from absorber").MolarFlow.GetValue("kgmole/h"))),
            unknown=sorted(n for n in names(S) if num(safe(lambda n=n: S.Item(n).MolarFlow.GetValue("kgmole/h"))) is None))
        case.Solver.CanSolve = False
        rec("reactor_liquid_outlet", **try_assign(r101, "LiquidProduct", S.Add("Liquid from reactor")))
        drawn = point(case, comps, "drawn point (S12 500 kgmole/h)", [])
        streams = {n: stream_state(S.Item(n), comps) for n in names(S)}
        duties = {n: safe(lambda n=n: num(fs.EnergyStreams.Item(n).HeatFlow.GetValue("kW"))) for n in names(fs.EnergyStreams)}
        drawn_T = {n: {"drawing_K": k, "hysys_K": (streams[n]["T_C"] + 273.15) if isinstance(streams.get(n, {}).get("T_C"), float) else None} for n, k in DRAWN_T_K.items()}
        rec("drawn", product=drawn, duties_kW=duties, temperatures=drawn_T)
        save(case, DRAWN, "drawn")
        water = [point(case, comps, f"S12 {F} kgmole/h", [lambda F=F: s12.MolarFlow.SetValue(F, "kgmole/h")]) for F in WATER]

        def crossing(key, limit):
            for a, b in zip(water, water[1:]):
                va, vb = a.get(key), b.get(key)
                if isinstance(va, float) and isinstance(vb, float) and (va - limit) * (vb - limit) <= 0:
                    Fa, Fb = float(a["label"].split()[1]), float(b["label"].split()[1])
                    return Fa + (limit - va) * (Fb - Fa) / (vb - va)
            return None

        f_limit, f_limit_w = crossing("x_HCHO", X_MIN), crossing("w_HCHO", PURITY_MIN_W)
        rec("water_for_purity_min", F_kgmole_h=f_limit, F_kgmole_h_mass_basis=f_limit_w, per_methanol_feed=(f_limit / 49.11) if f_limit else None,
            note="per methanol feed only at the drawn S1 (33 kgmole/h) and the answered 77.8/22.2 split")
        handles = {}
        for base in [500.0] + ([round(f_limit, 1)] if f_limit else []):
            tag = f"S12={base}"
            h = {"base": point(case, comps, f"{tag} base", [lambda base=base: s12.MolarFlow.SetValue(base, "kgmole/h")])}
            st = []
            for n in (5, 10, 15, 20, 10):
                case.Solver.CanSolve = True  # NumberOfTrays is ignored while the solver is held (P11 logs it)
                p_top = num(tray.TopStagePressure.GetValue("kPa")) or 265.0
                tray.NumberOfTrays = n
                # logged: the stage pressures, the feed stages and the flags right after the resize; a stage-count
                # increase was seen to erase the bottom-stage pressure, so both are written again
                rec("stages.resize", tag=tag, trays=safe(lambda: plain(tray.NumberOfTrays)), top_kPa=safe(lambda: num(tray.TopStagePressure.GetValue("kPa"))),
                    bottom_kPa=safe(lambda: num(tray.BottomStagePressure.GetValue("kPa"))), feed_stages=names(tray.FeedStages),
                    converged=safe(lambda: bool(cf.CfsConverged)), product_known=product(case, comps).get("known"))
                st.append(point(case, comps, f"{tag} stages {n}", [lambda p=p_top: tray.TopStagePressure.SetValue(p, "kPa"), lambda p=p_top: tray.BottomStagePressure.SetValue(p, "kPa")]))
            h["stages"] = st
            h["system_pressure"] = [point(case, comps, f"{tag} system pressure {p} kPa", [
                lambda p=p: S.Item("Pressurized mixture from pump").Pressure.SetValue(p, "kPa"),
                lambda p=p: S.Item("Compressed air from compressor").Pressure.SetValue(p, "kPa"),
                lambda p=p: tray.TopStagePressure.SetValue(p - 35.0, "kPa"),
                lambda p=p: tray.BottomStagePressure.SetValue(p - 35.0, "kPa")]) for p in (300.0, 450.0, 600.0, 300.0)]
            h["gas_inlet_T"] = [point(case, comps, f"{tag} gas inlet {T} C", [lambda T=T: S.Item("Cooled product to absorber").Temperature.SetValue(T, "C")]) for T in (26.0, 35.0, 45.0, 26.0)]
            h["water_T"] = [point(case, comps, f"{tag} water {T} C", [lambda T=T: s12.Temperature.SetValue(T, "C")]) for T in (25.0, 15.0, 5.0, 25.0)]
            keys = ["stages", "system_pressure", "gas_inlet_T", "water_T"]
            if base != 500.0:  # the feed water S1 moves the water reaching S13 just as S12 does
                h["feed_water_S1"] = [point(case, comps, f"{tag} feed water S1 {F} kgmole/h", [lambda F=F: S.Item("Water feed").MolarFlow.SetValue(F, "kgmole/h")]) for F in S1_WATER]
                keys.append("feed_water_S1")
            spans = {}
            for k in keys:
                ws = [p.get("w_HCHO") for p in h[k] if isinstance(p.get("w_HCHO"), float)]
                xs = [p.get("x_HCHO") for p in h[k] if isinstance(p.get("x_HCHO"), float)]
                spans[k] = {"w": (max(ws) - min(ws)) if ws else None, "x": (max(xs) - min(xs)) if xs else None}
            h["purity_span"] = spans
            handles[tag] = h
            rec("handles", tag=tag, purity_span=spans)
        at = point(case, comps, f"S12 {AT_PURITY_WATER} kgmole/h (saved)", [lambda: s12.MolarFlow.SetValue(AT_PURITY_WATER, "kgmole/h")])
        save(case, AT_PURITY, "at_purity")
        split = s11_phase_split(case, comps)  # standalone objects, added after both saves
        vle = vle_checks(case, comps)
        case.Close(False)
        water_span = [p.get("w_HCHO") for p in water if isinstance(p.get("w_HCHO"), float)]
        summary.update(drawn={k: drawn.get(k) for k in ("w_HCHO", "x_HCHO", "HCHO_recovery", "S13_kgmole_h", "T_S13_C", "meets_purity_min", "meets_37_wt_pct")},
                       drawn_temperatures=drawn_T, drawn_duties_kW=duties,
                       water_for_purity_min_kgmole_h=f_limit, water_for_purity_min_kgmole_h_mass_basis=f_limit_w,
                       water_per_methanol_feed=(f_limit / 49.11) if f_limit else None,
                       water_sweep={p["label"]: {"w": p.get("w_HCHO"), "x": p.get("x_HCHO")} for p in water},
                       water_purity_span=(max(water_span) - min(water_span)) if water_span else None,
                       other_handles={k: v["purity_span"] for k, v in handles.items()},
                       feed_water_S1={p["label"]: {"w": p.get("w_HCHO"), "x": p.get("x_HCHO")} for v in handles.values() for p in v.get("feed_water_S1", [])},
                       at_purity={k: at.get(k) for k in ("w_HCHO", "x_HCHO", "HCHO_recovery", "meets_purity_min", "meets_37_wt_pct")},
                       s11_phase_split={k: split.get(k) for k in ("T_C", "P_kPa", "F_kgmole_h", "VF", "HCHO_share_in_vapour", "light_gases_in_vapour_kgmole_h",
                                                                 "condensables_in_vapour_kgmole_h", "liquid_w_HCHO")},
                       vle=vle, recovery_min=min((p.get("HCHO_recovery") for p in water if isinstance(p.get("HCHO_recovery"), float)), default=None))
        with open(SUMMARY_JSON, "w", encoding="utf-8") as handle:
            json.dump({"probe": "P12", "stamp": STAMP, "recipe": "tools/hysys_probes/hysys_cs5_absorber.py", "source_build": FORK_CASE, "summary": summary,
                       "drawn_streams": streams, "drawn_duties_kW": duties, "water_sweep": water, "handles": handles, "s11_phase_split": split},
                      handle, indent=1, default=str, ensure_ascii=False)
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
