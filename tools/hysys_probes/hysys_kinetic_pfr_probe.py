"""HYSYS COM probe 10 (P10): a kinetic PFR with the HDA rate law, and its volume as a variable.

Plan v0.6 (docs/optimization/AGENT_STRUCTURE_PLAN.md, section 8, M1) asks for a kinetic reactor
solved through COM (PFR with the HDA rate law), including a volume write with the solver held and
then a re-solve (decision A2). If that fails, the volume is declared fixed and the report says
reactor size was not searched.

Built through COM only:
  - Peng-Robinson package: Hydrogen, Methane, Benzene, Toluene (cs4's set once D0 has run);
  - one kinetic reaction, toluene + H2 -> benzene + CH4, r = A exp(-E/RT) pT pH2^0.5 on partial
    pressures, vapour phase, with the values of Luyben's 2002 HYSYS model:
    A = 3.686e6 lbmol/(ft3 min psia^1.5) = 5.4356e4 kgmole/(m3 s kPa^1.5),
    E = 90,800 Btu/lbmol = 2.1120e5 kJ/kgmole;
  - the published reactor feed, 5000 lbmol/h at 1150 F and 521 psia (H2 0.4169, CH4 0.4922,
    benzene 0.0080, toluene 0.0829), and an adiabatic PFR, D 9.53 ft, L 57 ft, dP 17 psi.

Check case: Kristanto & Hermawan, Reaktor 20(3) (2020) 129-137, Luyben (2002) reproduced in
UniSim: toluene conversion 69.60 %, side-reaction conversion 24.22 %, outlet 1222 F. The rate law
itself is Luyben, Tyreus & Luyben (1999), as printed by Chen & Yu (2003) and Emets (2003).

V11 type library (read before this probe): BasisUnits and RateUnits of a kinetic reaction are
read-only strings, so A is converted to the units the reaction reports; the frequency factors,
activation energies and temperature exponents are plain doubles; Basis 2 = partial pressure,
ReactionPhase 0 = vapour; on the PFR, TotalVolume is a RealVariable and TotalVolumeValue,
TubeLengthValue, TubeDiameterValue, PressureDropValue are doubles (PressureDropType 0 = user
specified). The probe reads every enum from the type library again and every write back.

Tests
  T0  type-library enums
  T1  build, solve, compare with the check case (conversion 66-73 %, outlet 661.1 +/- 5 C), plus
      a Python integration of the rate law along the reactor as an independent cross-check
  T2  which member writes the volume: TotalVolume.SetValue, TotalVolumeValue, TubeLengthValue at
      fixed diameter; each on its own reopened copy of the base case, with the solver held
  T3  the A2 test on a reopened base: hold, write, release, re-solve for x1.5, x0.5 and back to
      x1.0; an ascending and a descending 7-point sweep (0.5-2.0 x V); one write without the
      hold; then a cold reopen of the base with one write of x1.5, against the warm result
  T4  bad volumes (0 and -10 m3): raised or silent, and whether the case comes back to base
  T5  timings of every solve, open and write
  T6  not gating: biphenyl and the reversible side reaction 2 benzene <-> biphenyl + H2 in a
      second case (A per kgmole of benzene, the base component; then half of it), against the
      published side-reaction conversion
  CSTR diagnostic, only if the PFR never solves: the same reaction set in a kineticreactorop

Records one JSON line per step in results/probe10_<stamp>.jsonl. `--selftest` checks the
constants and the Python integration without starting HYSYS.

Safety: refuses to start while any AspenHysys.exe is running (an open HYSYS is never attached
to or closed); quits and, if needed, kills only the process it started.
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
RESULTS = os.path.join(HERE, "results")
STAMP = datetime.now().strftime("%Y%m%d_%H%M%S")
LOG_PATH = os.path.join(RESULTS, f"probe10_{STAMP}.jsonl")
PID_PATH = os.path.join(RESULTS, "probe10_hysys_pid.txt")
BASE_PATH = os.path.join(RESULTS, f"probe10_base_{STAMP}.hsc")
SIDE_PATH = os.path.join(RESULTS, f"probe10_side_{STAMP}.hsc")
WATCHDOG_SECONDS = int(os.environ.get("PROBE_WATCHDOG", "1500"))
VISIBLE = os.environ.get("PROBE_VISIBLE", "0") == "1"
T0 = time.time()
APP: dict = {"hysys": None, "pids": set(), "started_by_us": False}
TIMINGS: list = []

# ------------------------------------------------------------------ data (sources in the docstring)
LBMOL_KG = 0.45359237  # kgmole per lbmol
FT_M = 0.3048  # m per ft
PSI_KPA = 6.894757293168361  # kPa per psi
RATE_SI_PER_LB = LBMOL_KG / (FT_M**3 * 60.0)  # 1 lbmol/(ft3 min) = 0.2669744 kgmole/(m3 s)
KJ_PER_KGMOLE_PER_BTU_PER_LBMOL = 2.326  # IT Btu
R_GAS = 8.314462618  # kJ/(kgmole K) = kPa m3/(kgmole K)


def f_to_c(f):
    return (f - 32.0) / 1.8


COMPONENTS = ["Hydrogen", "Methane", "Benzene", "Toluene"]  # fluid-package order = composition order
FEED_T_C = f_to_c(1150.0)  # 621.11 C
FEED_P_KPA = 521.0 * PSI_KPA  # 3592.2 kPa
FEED_F = 5000.0 * LBMOL_KG  # 2267.96 kgmole/h
FEED_X = [0.4169, 0.4922, 0.0080, 0.0829]
DIAM_M = 9.53 * FT_M  # 2.9047 m
LEN_M = 57.0 * FT_M  # 17.3736 m
VOL_M3 = math.pi / 4.0 * DIAM_M**2 * LEN_M  # 115.13 m3
DP_KPA = 17.0 * PSI_KPA  # 117.21 kPa
A1 = 3.686e6 * RATE_SI_PER_LB / PSI_KPA**1.5  # 5.4356e4 kgmole/(m3 s kPa^1.5)
E1 = 90800.0 * KJ_PER_KGMOLE_PER_BTU_PER_LBMOL  # 2.1120e5 kJ/kgmole
# side reaction 2 B <-> D + H2; Luyben's rates are per mole of diphenyl, HYSYS's per mole of the base
# component (benzene), hence the factor 2
A2F = 2.0 * 5.987e4 * RATE_SI_PER_LB / PSI_KPA**2  # 672.5 kgmole/(m3 s kPa^2)
A2R = 2.0 * 2.553e5 * RATE_SI_PER_LB / PSI_KPA**2  # 2867.6 kgmole/(m3 s kPa^2)
PUBLISHED = {"X1_pct": 69.60, "X2_pct": 24.22, "T_out_C": f_to_c(1222.0)}
T1_WINDOW = {"X1_pct": (66.0, 73.0), "T_out_C": (PUBLISHED["T_out_C"] - 5.0, PUBLISHED["T_out_C"] + 5.0)}
TOL_REL = 1e-4  # repeatability of the conversion (relative)
TOL_T_C = 0.01  # repeatability of the outlet temperature (C)
TOL_V_REL = 1e-6  # volume read-back (relative)
SWEEP = [0.5, 0.75, 1.0, 1.25, 1.5, 1.75, 2.0]
SENTINEL = -32767.0

# unit strings a kinetic reaction may report (lower case, no spaces) -> SI factor
PRESSURE_KPA = {"kpa": 1.0, "pa": 1e-3, "mpa": 1e3, "bar": 100.0, "atm": 101.325, "psia": PSI_KPA, "psi": PSI_KPA, "kg/cm2": 98.0665, "mmhg": 0.133322368, "torr": 0.133322368}
CONC_KGMOLE_M3 = {"kgmole/m3": 1.0, "kmol/m3": 1.0, "gmole/l": 1.0, "mol/l": 1.0, "gmole/m3": 1e-3, "mol/m3": 1e-3, "lbmole/ft3": LBMOL_KG / FT_M**3}
RATE_KGMOLE_M3_S = {
    "kgmole/m3-s": 1.0,
    "kgmole/m3-min": 1.0 / 60.0,
    "kgmole/m3-h": 1.0 / 3600.0,
    "kmol/m3-s": 1.0,
    "gmole/l-s": 1.0,
    "gmole/l-min": 1.0 / 60.0,
    "gmole/l-h": 1.0 / 3600.0,
    "mol/l-s": 1.0,
    "gmole/m3-s": 1e-3,
    "mol/m3-s": 1e-3,
    "lbmole/ft3-s": RATE_SI_PER_LB * 60.0,
    "lbmole/ft3-min": RATE_SI_PER_LB,
    "lbmole/ft3-h": RATE_SI_PER_LB / 60.0,
    "lbmole/ft3-hr": RATE_SI_PER_LB / 60.0,
}


# ------------------------------------------------------------------ helpers (probe 3's harness)
def rec(step, **kw):
    entry = {"t": round(time.time() - T0, 2), "step": step, **kw}
    with open(LOG_PATH, "a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, default=str, ensure_ascii=False) + "\n")
    print(f"[{entry['t']:8.2f}s] {step}: {json.dumps(kw, default=str, ensure_ascii=False)[:600]}", flush=True)
    return entry


def err(error):
    return str(error).replace("\n", " ")[:300]


def hysys_pids():
    """PIDs of the running AspenHysys.exe processes, or None when tasklist fails (never read a
    failure as 'none running')."""
    try:
        done = subprocess.run(["tasklist", "/FI", "IMAGENAME eq AspenHysys.exe", "/FO", "CSV"], capture_output=True, timeout=30)
    except Exception:
        return None
    if done.returncode != 0:
        return None
    raw = done.stdout.decode("mbcs", "replace")
    return {int(line.split('","')[1]) for line in raw.splitlines() if line.startswith('"AspenHysys.exe"')}


def recorded_alive():
    """The recorded PIDs still running; all of them when tasklist fails (keep waiting)."""
    now = hysys_pids()
    return set(APP["pids"]) if now is None else APP["pids"] & now


def kill_recorded(pids):
    """taskkill only a PID that is still an AspenHysys.exe, so a reused PID is never hit."""
    for pid in sorted(pids):
        subprocess.run(["taskkill", "/F", "/FI", f"PID eq {pid}", "/FI", "IMAGENAME eq AspenHysys.exe"], capture_output=True, timeout=60)


def member_table(obj):
    try:
        info = obj._oleobj_.GetTypeInfo()
        attr = info.GetTypeAttr()
        out = {}
        skip = {"QueryInterface", "AddRef", "Release", "GetTypeInfoCount", "GetTypeInfo", "GetIDsOfNames", "Invoke"}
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


def num(value):
    """A float, or None for the -32767 'unknown' sentinel, NaN and anything not a number."""
    try:
        v = float(value)
    except Exception:
        return None
    if math.isnan(v) or v <= SENTINEL + 1.0:
        return None
    return v


def is_num(value):
    return isinstance(value, float)


def rel(a, b):
    return abs(a - b) / max(abs(b), 1e-12)


def real(obj, member, unit):
    """Read a RealVariable member in `unit`, falling back to its ...Value twin (internal units)."""
    try:
        return num(getattr(obj, member).GetValue(unit))
    except Exception:
        pass
    try:
        return num(getattr(obj, member + "Value"))
    except Exception as error:
        return {"error": err(error)}


def plain(value):
    if isinstance(value, (bool, int, float, str)) or value is None:
        return value
    if isinstance(value, (tuple, list)):
        return [plain(v) for v in value]
    return str(value)


def try_assign(obj, member, value):
    try:
        setattr(obj, member, value)
        result = "ok"
    except Exception as error:
        result = err(error)
    back = safe(lambda: getattr(obj, member))
    return {"write": result, "readback": back if isinstance(back, dict) else plain(back)}


def read_param(obj, member, unit=""):
    try:
        raw = getattr(obj, member)
    except Exception as error:
        return {"error": err(error)}
    if isinstance(raw, (bool, int, float, str)):
        return {"plain": raw}
    out = {"kind": type(raw).__name__}
    out["GetValue"] = safe(lambda: float(raw.GetValue(unit)))
    out["Value"] = safe(lambda: float(raw.Value))
    out["IsKnown"] = safe(lambda: bool(raw.IsKnown))
    return out


def set_param(obj, member, value, unit=""):
    """Write a parameter: direct assignment (a double on V11), then RealVariable.SetValue."""
    tries = {}
    try:
        setattr(obj, member, value)
        tries["assign"] = "ok"
    except Exception as error:
        tries["assign"] = err(error)
        try:
            getattr(obj, member).SetValue(value, unit)
            tries["SetValue"] = "ok"
        except Exception as error2:
            tries["SetValue"] = err(error2)
    tries["readback"] = read_param(obj, member, unit)
    return tries


ENUM_KEYS = ("PFR", "React", "Rxn", "PhaseType", "Kinetic", "Basis", "State", "HeatCool")


def typelib_enums(obj):
    """Every enum of the HYSYS type library whose name holds one of ENUM_KEYS, with its values."""
    import pythoncom

    out = {}
    try:
        tlib, _ = obj._oleobj_.GetTypeInfo().GetContainingTypeLib()
    except Exception as error:
        return {"<error>": err(error)}
    out["<library>"] = safe(lambda: [str(tlib.GetDocumentation(-1)[0]), [str(v) for v in tlib.GetLibAttr()]])
    for i in range(tlib.GetTypeInfoCount()):
        try:
            if tlib.GetTypeInfoType(i) != pythoncom.TKIND_ENUM:
                continue
            name = str(tlib.GetDocumentation(i)[0])
            if not any(key in name for key in ENUM_KEYS):
                continue
            info = tlib.GetTypeInfo(i)
            values = {}
            for j in range(info.GetTypeAttr().cVars):
                desc = info.GetVarDesc(j)
                values[str(info.GetNames(desc.memid)[0])] = desc.value
            out[name] = values
        except Exception as error:
            out[f"<error {i}>"] = err(error)
    return out


def enum_value(enums, enum_name, member, default):
    value = enums.get(enum_name, {}).get(member) if isinstance(enums.get(enum_name), dict) else None
    return (int(value), "type library") if value is not None else (default, "default (enum not read)")


def unit_key(units):
    return str(units).strip().lower().replace(" ", "")


def convert_a(a_si, order_sum, basis_units, rate_units, basis_kind):
    """A in kgmole/(m3 s) per (kPa or kgmole/m3)^order_sum -> A in the units the reaction reports.

    rate_RU = A_RU exp(-E/RT) prod(b_BU^n); with b_SI = b_BU f_b and rate_SI = rate_RU f_r:
    A_RU = A_SI f_b^order_sum / f_r.
    """
    table = PRESSURE_KPA if basis_kind == "partial_pressure" else CONC_KGMOLE_M3
    f_b = table.get(unit_key(basis_units))
    f_r = RATE_KGMOLE_M3_S.get(unit_key(rate_units))
    if f_b is None or f_r is None:
        return a_si, {"converted": False, "why": f"unknown units {basis_units!r} / {rate_units!r}; A written in SI"}
    return a_si * f_b**order_sum / f_r, {"converted": True, "f_basis": f_b, "f_rate": f_r, "order_sum": order_sum}


def python_pfr(volume_m3, x_out_pct, t_out_c, steps=4000):
    """Toluene conversion (%) from integrating r1 along the reactor (RK4), with T linear in the
    conversion (slope from HYSYS's outlet temperature and conversion) and P linear in the volume."""
    f_tot = FEED_F / 3600.0
    ft0 = FEED_X[3] * f_tot
    fh0 = FEED_X[0] * f_tot
    t_in = FEED_T_C + 273.15
    if not is_num(x_out_pct) or x_out_pct <= 0.0 or not is_num(t_out_c):
        return None
    slope = (t_out_c - FEED_T_C) / (x_out_pct / 100.0)

    def rate(v, ft):
        x = 1.0 - ft / ft0
        t = t_in + slope * x
        p = FEED_P_KPA - DP_KPA * v / volume_m3
        pt = ft / f_tot * p
        ph = max(fh0 - (ft0 - ft), 0.0) / f_tot * p
        return -A1 * math.exp(-E1 / (R_GAS * t)) * max(pt, 0.0) * math.sqrt(ph)

    h = volume_m3 / steps
    ft = ft0
    v = 0.0
    for _ in range(steps):
        k1 = rate(v, ft)
        k2 = rate(v + h / 2, ft + h / 2 * k1)
        k3 = rate(v + h / 2, ft + h / 2 * k2)
        k4 = rate(v + h, ft + h * k3)
        ft += h / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
        v += h
    return 100.0 * (1.0 - ft / ft0)


def same_result(a, b):
    """Conversion within TOL_REL (relative) and outlet temperature within TOL_T_C."""
    xa, xb, ta, tb = a.get("X1_pct"), b.get("X1_pct"), a.get("T_out_C"), b.get("T_out_C")
    if not all(is_num(v) for v in (xa, xb, ta, tb)):
        return {"same": False, "why": "unknown value"}
    dx = rel(xa, xb)
    dt = abs(ta - tb)
    return {"same": dx <= TOL_REL and dt <= TOL_T_C, "dX1_rel": dx, "dT_C": dt}


def watchdog():
    time.sleep(WATCHDOG_SECONDS)
    alive = recorded_alive()
    rec("watchdog", message="timeout; killing the HYSYS process this probe started", recorded=sorted(APP["pids"]), alive=sorted(alive))
    kill_recorded(alive)
    os._exit(3)


# ------------------------------------------------------------------ one open case
class Case:
    """Handles of one open case (reactor, feed, product), the solve wait and the measurements."""

    def __init__(self, case, components, label, reactor="PFR-100"):
        self.case = case
        self.label = label
        self.components = list(components)
        self.solver = case.Solver
        self.fs = case.Flowsheet
        self.bm = case.BasisManager
        self.op = self.fs.Operations.Item(reactor)
        self.feed = self.fs.MaterialStreams.Item("Feed")
        self.out = self.fs.MaterialStreams.Item("Out")
        self.q = self.fs.EnergyStreams.Item("Q-R") if "Q-R" in names(self.fs.EnergyStreams) else None
        self.i_tol = self.components.index("Toluene")
        self.i_bz = self.components.index("Benzene")
        self.i_bp = next((i for i, n in enumerate(self.components) if n.lower() == "biphenyl"), None)
        self.open_s = None

    def busy(self):
        try:
            return bool(self.solver.IsSolving)
        except Exception:
            return False

    def geometry(self):
        op = self.op
        return {
            "V_m3": real(op, "TotalVolume", "m3"),
            "L_m": real(op, "TubeLength", "m"),
            "D_m": real(op, "TubeDiameter", "m"),
            "N_tubes": safe(lambda: num(op.NumberOfTubes)),
        }

    def state(self):
        st = self.geometry()
        out = self.out
        st["T_out_C"] = safe(lambda: num(out.Temperature.GetValue("C")))
        st["P_out_kPa"] = safe(lambda: num(out.Pressure.GetValue("kPa")))
        st["F_out_kgmole_h"] = safe(lambda: num(out.MolarFlow.GetValue("kgmole/h")))
        fin = safe(lambda: [num(v) for v in self.feed.ComponentMolarFlowValue])
        fout = safe(lambda: [num(v) for v in out.ComponentMolarFlowValue])
        st["flows_out_kgmole_h"] = [None if v is None else v * 3600.0 for v in fout] if isinstance(fout, list) else fout
        known = isinstance(fin, list) and isinstance(fout, list) and None not in fin and None not in fout and is_num(st["T_out_C"])
        st["known"] = bool(known)
        st["X1_pct"] = None
        st["X2_pct"] = None
        if known and fin[self.i_tol] > 0:
            st["X1_pct"] = 100.0 * (fin[self.i_tol] - fout[self.i_tol]) / fin[self.i_tol]
            if self.i_bp is not None and fin[self.i_bz] > 0:
                # benzene consumed by the side reaction over benzene fed (the per-reaction conversion)
                st["X2_pct"] = 100.0 * 2.0 * (fout[self.i_bp] - fin[self.i_bp]) / fin[self.i_bz]
        st["duty_kW"] = safe(lambda: num(self.op.HeatFlow.GetValue("kW")))
        if self.q is not None:
            st["Q_stream_kW"] = safe(lambda: num(self.q.HeatFlow.GetValue("kW")))
        return st

    def fingerprint(self):
        st = self.state()
        return json.dumps([st.get("T_out_C"), st.get("F_out_kgmole_h"), st.get("X1_pct"), st.get("V_m3")], default=str)

    def wait(self, timeout=120.0, settle=0.1):
        """Wait until the solver is idle and two consecutive snapshots agree."""
        started = time.perf_counter()
        last = None
        polls = 0
        while time.perf_counter() - started < timeout:
            polls += 1
            if not self.busy():
                snap = self.fingerprint()
                if snap == last:
                    return {"waited_s": round(time.perf_counter() - started, 3), "polls": polls, "timed_out": False}
                last = snap
            time.sleep(settle)
        return {"waited_s": round(time.perf_counter() - started, 3), "polls": polls, "timed_out": True}

    def release(self, label):
        """CanSolve = True on a case built or written under the hold, then wait and measure."""
        started = time.perf_counter()
        self.solver.CanSolve = True
        release_s = time.perf_counter() - started
        wait = self.wait()
        solve_s = time.perf_counter() - started
        TIMINGS.append({"label": label, "release_s": round(release_s, 4), "solve_s": round(solve_s, 4)})
        return {"release_s": round(release_s, 4), "solve_s": round(solve_s, 4), "wait": wait, "after": self.state()}

    def cycle(self, label, write, value):
        """Hold the solver, write, read while held, release, wait for quiescence, measure."""
        entry = {"label": label, "written": value}
        started = time.perf_counter()
        self.solver.CanSolve = False
        entry["can_solve_held"] = safe(lambda: bool(self.solver.CanSolve))
        t_write = time.perf_counter()
        try:
            write(self, value)
            entry["write"] = "ok"
        except Exception as error:
            entry["write"] = err(error)
        entry["write_s"] = round(time.perf_counter() - t_write, 4)
        held = self.state()
        entry["held"] = {k: held.get(k) for k in ("V_m3", "L_m", "D_m", "T_out_C", "X1_pct", "known")}
        t_release = time.perf_counter()
        self.solver.CanSolve = True
        entry["release_s"] = round(time.perf_counter() - t_release, 4)
        entry["wait"] = self.wait()
        entry["solve_s"] = round(time.perf_counter() - t_release, 4)
        entry["after"] = self.state()
        entry["total_s"] = round(time.perf_counter() - started, 4)
        TIMINGS.append({"label": label, "write_s": entry["write_s"], "release_s": entry["release_s"], "solve_s": entry["solve_s"]})
        rec("cycle", **{k: entry[k] for k in ("label", "written", "write", "can_solve_held", "release_s", "solve_s")}, timed_out=entry["wait"]["timed_out"], held=entry["held"], V_after=entry["after"].get("V_m3"), L_after=entry["after"].get("L_m"), D_after=entry["after"].get("D_m"), X1_after=entry["after"].get("X1_pct"), T_after=entry["after"].get("T_out_C"), known=entry["after"].get("known"))
        return entry

    def free_write(self, label, write, value):
        """Write with the solver running (no hold), then wait and measure."""
        entry = {"label": label, "written": value, "can_solve": safe(lambda: bool(self.solver.CanSolve))}
        started = time.perf_counter()
        try:
            write(self, value)
            entry["write"] = "ok"
        except Exception as error:
            entry["write"] = err(error)
        entry["write_s"] = round(time.perf_counter() - started, 4)
        entry["wait"] = self.wait()
        entry["solve_s"] = round(time.perf_counter() - started, 4)
        entry["after"] = self.state()
        TIMINGS.append({"label": label, "write_s": entry["write_s"], "solve_s": entry["solve_s"]})
        rec("free_write", label=label, written=value, write=entry["write"], solve_s=entry["solve_s"], V_after=entry["after"].get("V_m3"), X1_after=entry["after"].get("X1_pct"), known=entry["after"].get("known"))
        return entry

    def close(self):
        try:
            self.case.Close(False)
            return "closed"
        except Exception as error:
            return err(error)


# ------------------------------------------------------------------ volume handles (T2)
def w_total_volume(c, v):
    c.op.TotalVolume.SetValue(v, "m3")


def w_total_volume_value(c, v):
    c.op.TotalVolumeValue = v


def w_tube_length(c, v):
    d = float(c.op.TubeDiameterValue)
    n = float(c.op.NumberOfTubes) or 1.0
    c.op.TubeLengthValue = v / (math.pi / 4.0 * d * d * n)


HANDLES = [("TotalVolume.SetValue", w_total_volume), ("TotalVolumeValue", w_total_volume_value), ("TubeLengthValue (D fixed)", w_tube_length)]


def erase_length_then(write):
    def fn(c, v):
        try:
            c.op.TubeLength.Erase()
        except Exception:
            pass
        write(c, v)

    return fn


def judge(entry, target, base):
    after = entry["after"]
    v = after.get("V_m3")
    out = {
        "write_ok": entry["write"] == "ok",
        "V_after": v,
        "V_ok": is_num(v) and rel(v, target) <= TOL_V_REL,
        "L_after": after.get("L_m"),
        "D_after": after.get("D_m"),
        "known": after.get("known"),
        "X1_after": after.get("X1_pct"),
    }
    out["X1_up"] = is_num(out["X1_after"]) and is_num(base.get("X1_pct")) and out["X1_after"] > base["X1_pct"]
    d_after = after.get("D_m")
    out["D_unchanged"] = is_num(d_after) and is_num(base.get("D_m")) and rel(d_after, base["D_m"]) <= TOL_V_REL
    out["pass"] = bool(out["write_ok"] and out["V_ok"] and out["known"] and out["X1_up"])
    return out


# ------------------------------------------------------------------ building a case
def add_case(hysys, name):
    for attempt in range(12):
        try:
            return hysys.SimulationCases.Add(name)
        except Exception as error:
            rec("SimulationCases.Add", attempt=attempt, error=err(error))
            time.sleep(5)
    raise RuntimeError("SimulationCases.Add failed 12 times")


def read_kinetic(rxn):
    r = {}
    for m in ("Basis", "BasisUnits", "RateUnits", "ReactionPhase", "BaseComponent"):
        v = safe(lambda m=m: getattr(rxn, m))
        r[m] = v if isinstance(v, dict) else {"value": plain(v), "type": type(v).__name__}
    for m in ("ReactantStoichCoefValue", "ComponentForwardOrderValue", "ComponentReverseOrderValue"):
        r[m] = safe(lambda m=m: [float(x) for x in getattr(rxn, m)])
    for m in ("ForwardFrequencyFactor", "ForwardActivationEnergy", "ForwardTemperatureExponent", "ReverseFrequencyFactor", "ReverseActivationEnergy", "ReverseTemperatureExponent", "MinTemperatureValue", "MaxTemperatureValue", "HeatOfReactionValue", "BalanceErrorValue"):
        r[m] = read_param(rxn, m)
    r["ReactantName"] = safe(lambda: plain(rxn.ReactantName))
    return r


def add_kinetic(rpm, rset, enums, name, reactants, stoich, fwd, rev, a_f, a_r, energy, basis_kind, beta, complete=True):
    """A kinetic reaction in the order the V15 code used: reactants, stoichiometry and orders; then
    activation in the set; then basis, A, E and the reverse terms; the phase last (writing the
    reverse terms is reported to reset it). complete=True also writes the temperature exponents
    and, for an irreversible reaction, E' (run 1 of P10, 2026-11-12: with only A, E and A' = 0
    written, beta, E' and beta' stay unset (their reads raise) and neither a PFR nor a CSTR solved)."""
    out = {"name": name}
    rxn = rpm.Reactions.Add(name, "kineticrxn")
    for comp in reactants:
        rxn.Reactants.Add(comp)
    out["members"] = member_table(rxn)
    out["stoich"] = try_assign(rxn, "ReactantStoichCoefValue", tuple(stoich))
    out["fwd_order_before_activation"] = try_assign(rxn, "ComponentForwardOrderValue", tuple(fwd))
    out["rev_order_before_activation"] = try_assign(rxn, "ComponentReverseOrderValue", tuple(rev))
    try:
        rset.ActiveReactions.Add(name)
        out["activated"] = "ok"
    except Exception as error:
        out["activated"] = err(error)
    out["defaults_after_activation"] = read_kinetic(rxn)
    for key, member, value in (("fwd_order_after_activation", "ComponentForwardOrderValue", fwd), ("rev_order_after_activation", "ComponentReverseOrderValue", rev)):
        back = out["defaults_after_activation"].get(member)
        if not (isinstance(back, list) and all(abs(a - b) < 1e-12 for a, b in zip(back, value))):
            out[key] = try_assign(rxn, member, tuple(value))
    basis_member = "rbPartialPressBasis" if basis_kind == "partial_pressure" else "rbMolarConcBasis"
    basis_value, basis_src = enum_value(enums, "ReactionBasis_enum", basis_member, 2 if basis_kind == "partial_pressure" else 3)
    out["basis"] = {"value": basis_value, "source": basis_src, **try_assign(rxn, "Basis", basis_value)}
    bu = safe(lambda: str(rxn.BasisUnits))
    ru = safe(lambda: str(rxn.RateUnits))
    out["units_reported"] = {"BasisUnits": bu, "RateUnits": ru}
    order_f = sum(abs(o) for o in fwd)
    order_r = sum(abs(o) for o in rev)
    # T1's retry may show that HYSYS reads A in SI whatever units the reaction reports
    in_si = bool(APP.get("A_in_SI"))
    readable = isinstance(bu, str) and isinstance(ru, str) and not in_si
    why = "T1 retry showed HYSYS reads A in SI" if in_si else "units unreadable"
    a_f_ru, out["A_forward_conversion"] = convert_a(a_f, order_f, bu, ru, basis_kind) if readable else (a_f, {"converted": False, "why": why})
    out["ForwardFrequencyFactor"] = set_param(rxn, "ForwardFrequencyFactor", a_f_ru)
    out["ForwardActivationEnergy"] = set_param(rxn, "ForwardActivationEnergy", energy, "kJ/kgmole")
    if complete or beta:
        out["ForwardTemperatureExponent"] = set_param(rxn, "ForwardTemperatureExponent", beta)
    if a_r:
        a_r_ru, out["A_reverse_conversion"] = convert_a(a_r, order_r, bu, ru, basis_kind) if readable else (a_r, {"converted": False, "why": why})
        out["ReverseFrequencyFactor"] = set_param(rxn, "ReverseFrequencyFactor", a_r_ru)
        out["ReverseActivationEnergy"] = set_param(rxn, "ReverseActivationEnergy", energy, "kJ/kgmole")
        if complete or beta:
            out["ReverseTemperatureExponent"] = set_param(rxn, "ReverseTemperatureExponent", beta)
    else:
        back = read_param(rxn, "ReverseFrequencyFactor")
        if back.get("plain") not in (0, 0.0):
            out["ReverseFrequencyFactor_zeroed"] = set_param(rxn, "ReverseFrequencyFactor", 0.0)
        if complete:  # irreversible: A' = 0, so E' and beta' only make the parameter set complete
            out["ReverseActivationEnergy"] = set_param(rxn, "ReverseActivationEnergy", energy, "kJ/kgmole")
            out["ReverseTemperatureExponent"] = set_param(rxn, "ReverseTemperatureExponent", 0.0)
    phase_value, phase_src = enum_value(enums, "PhaseType_enum", "ptVapourPhase", 0)
    out["phase"] = {"value": phase_value, "source": phase_src, **try_assign(rxn, "ReactionPhase", phase_value)}
    out["readback"] = read_kinetic(rxn)
    return rxn, out


def build_case(hysys, name, enums, side=False, reactor_type="pfreactorop", energy_mode="none", basis_kind="partial_pressure", complete=True):
    """Package, reaction set, feed and reactor, all under the hold; returns (case, record)."""
    record = {"name": name, "side": side, "reactor_type": reactor_type, "energy_mode": energy_mode, "basis_kind": basis_kind, "complete_parameters": complete}
    started = time.perf_counter()
    case = add_case(hysys, name)
    bm = case.BasisManager
    bm.StartBasisChange()
    try:
        pkg = bm.FluidPackages.Add()
        pkg.PropertyPackageName = "PengRob"
        for comp in COMPONENTS + (["Biphenyl"] if side else []):
            pkg.Components.Add(comp)
        comps = names(pkg.Components)
        record["components"] = comps
        rpm = bm.ReactionPackageManager
        rset = rpm.ReactionSets.Add("HDA-Kinetic")
        if basis_kind == "partial_pressure":
            a1, a2f, a2r, beta1, beta2 = A1, A2F, A2R, 0.0, 0.0
        else:  # molar concentration: p = c R T, so A_c = A_p R^n and a T^n factor
            a1, a2f, a2r, beta1, beta2 = A1 * R_GAS**1.5, A2F * R_GAS**2, A2R * R_GAS**2, 1.5, 2.0
        _, record["R1"] = add_kinetic(rpm, rset, enums, "R1", ["Toluene", "Hydrogen", "Benzene", "Methane"], (-1.0, -1.0, 1.0, 1.0), (1.0, 0.5, 0.0, 0.0), (0.0, 0.0, 0.0, 0.0), a1, 0.0, E1, basis_kind, beta1, complete)
        if side:
            bp = next(n for n in comps if n.lower() == "biphenyl")
            _, record["R2"] = add_kinetic(rpm, rset, enums, "R2", ["Benzene", bp, "Hydrogen"], (-2.0, 1.0, 1.0), (2.0, 0.0, 0.0), (0.0, 1.0, 1.0), a2f, a2r, E1, basis_kind, beta2, complete)
        rset.AssociateFluidPackage(pkg)
        record["reaction_set"] = {"active": names(rset.ActiveReactions), "members": sorted(member_table(rset))}
    finally:
        bm.EndBasisChange()
    record["basis_s"] = round(time.perf_counter() - started, 3)

    solver = case.Solver
    solver.CanSolve = False
    fs = case.Flowsheet
    feed = fs.MaterialStreams.Add("Feed")
    x = FEED_X + ([0.0] if side else [])
    feed.Temperature.SetValue(FEED_T_C, "C")
    feed.Pressure.SetValue(FEED_P_KPA, "kPa")
    feed.MolarFlow.SetValue(FEED_F, "kgmole/h")
    feed.ComponentMolarFraction.SetValues(x, "")
    out = fs.MaterialStreams.Add("Out")
    pfr = reactor_type == "pfreactorop"
    op = fs.Operations.Add("PFR-100" if pfr else "CSTR-100", reactor_type)
    op.Feeds.Add(feed)
    if pfr:
        op.Product = out
    else:
        op.VapourProduct = out
        op.LiquidProduct = fs.MaterialStreams.Add("OutLiq")
    record["reaction_set_attach"] = try_assign(op, "ReactionSet", rset)
    record["reaction_set_attach"]["readback"] = safe(lambda: str(op.ReactionSet.name))
    record["op_members"] = member_table(op)
    if pfr:
        record["defaults"] = {m: safe(lambda m=m: plain(getattr(op, m))) for m in ("NumberOfTubes", "NumberOfSegments", "VoidFraction", "PressureDropType", "HeatTransfer", "PhaseType", "SegmentInitialization", "MinimumStepFraction")}
        record["sizing"] = {
            "TubeLengthValue": try_assign(op, "TubeLengthValue", LEN_M),
            "TubeDiameterValue": try_assign(op, "TubeDiameterValue", DIAM_M),
        }
        if num(record["defaults"].get("NumberOfTubes")) != 1.0:
            record["sizing"]["NumberOfTubes"] = try_assign(op, "NumberOfTubes", 1.0)
        user_dp, src = enum_value(enums, "PFRPressureDropType_enum", "pfr_UserSpecified", 0)
        if record["defaults"].get("PressureDropType") != user_dp:
            record["PressureDropType"] = {"source": src, **try_assign(op, "PressureDropType", user_dp)}
    else:
        tries = {}
        for member, unit in (("Volume", "m3"), ("VesselVolume", "m3"), ("TotalVolume", "m3")):
            try:
                getattr(op, member).SetValue(VOL_M3, unit)
                tries[member + ".SetValue"] = "ok"
                break
            except Exception as error:
                tries[member + ".SetValue"] = err(error)
            tries[member + "Value"] = try_assign(op, member + "Value", VOL_M3)
            if tries[member + "Value"]["write"] == "ok":
                break
        record["cstr_volume"] = tries
    record["pressure_drop"] = try_assign(op, "PressureDropValue", DP_KPA)
    if record["pressure_drop"]["write"] != "ok":
        record["pressure_drop_SetValue"] = safe(lambda: (op.PressureDrop.SetValue(DP_KPA, "kPa"), "ok")[1])
    if energy_mode == "duty0" or not pfr:
        q = fs.EnergyStreams.Add("Q-R")
        record["energy_attach"] = try_assign(op, "EnergyStream", q)
        record["energy_duty"] = safe(lambda: (q.HeatFlow.SetValue(0.0, "kJ/h"), "ok")[1])
    record["seconds"] = round(time.perf_counter() - started, 3)
    return case, record


def open_case(hysys, path, components, label):
    started = time.perf_counter()
    case = hysys.SimulationCases.Open(path)
    open_s = round(time.perf_counter() - started, 3)
    activate = safe(lambda: (case.Activate(), "ok")[1])
    c = Case(case, components, label)
    c.open_s = open_s
    TIMINGS.append({"label": f"open {label}", "open_s": open_s})
    rec("open", label=label, open_s=open_s, activate=activate)
    return c


# ------------------------------------------------------------------ tests
def t1_verdict(base, energy_mode, basis_kind, tries):
    x1, t_out = base["X1_pct"], base["T_out_C"]
    verdict = {
        "energy_mode": energy_mode,
        "basis_kind": basis_kind,
        "X1_pct": x1,
        "T_out_C": t_out,
        "published": PUBLISHED,
        "window": T1_WINDOW,
        "X1_in_window": T1_WINDOW["X1_pct"][0] <= x1 <= T1_WINDOW["X1_pct"][1],
        "T_in_window": T1_WINDOW["T_out_C"][0] <= t_out <= T1_WINDOW["T_out_C"][1],
        "python_X1_pct_at_hysys_T_profile": python_pfr(VOL_M3, x1, t_out),
        "tries": tries,
    }
    verdict["pass"] = verdict["X1_in_window"] and verdict["T_in_window"]
    return verdict


def diagnostics(c):
    """What the reactor, its reaction set and R1 report after a solve that left the product unknown."""
    op = c.op
    out = {m: safe(lambda m=m: plain(getattr(op, m))) for m in ("IsIgnored", "CalcLevel", "PhaseType", "HeatTransfer", "PressureDropType", "SinglePhaseCalculation")}
    out["attached_feeds"] = safe(lambda: names(op.AttachedFeeds))
    out["attached_products"] = safe(lambda: names(op.AttachedProducts))
    rset = safe(lambda: op.ReactionSet)
    if not isinstance(rset, dict):
        out["reaction_set"] = {m: safe(lambda m=m: plain(getattr(rset, m))) for m in ("name", "SolverMethod", "UseIsoAndAdiaTemp", "UsePreviousSolution", "NumberOfSteps", "InitialVolumeFraction", "SolveUsingVolumeContinuation", "TraceLevel")}
        out["reaction_set"]["active"] = safe(lambda: names(rset.ActiveReactions))
        out["reaction_set"]["inactive"] = safe(lambda: names(rset.InactiveReactions))
    r1 = safe(lambda: c.bm.ReactionPackageManager.Reactions.Item("R1"))
    if not isinstance(r1, dict):
        out["R1"] = read_kinetic(r1)
    out["product"] = {m: safe(lambda m=m, u=u: num(getattr(c.out, m).GetValue(u))) for m, u in (("Temperature", "C"), ("Pressure", "kPa"), ("MolarFlow", "kgmole/h"), ("VapourFraction", ""))}
    out["flowsheet_status"] = {flags: safe(lambda flags=flags: plain(c.case.GetFlowsheetStatus(flags))) for flags in (0, 255)}
    return out


def complete_ladder(c, enums):
    """Write the unset parameters of R1 one at a time (beta, then E', then beta'), re-solving after
    each, and stop at the first that lets the reactor solve: which parameter HYSYS needs."""
    steps = []
    phase_value, _ = enum_value(enums, "PhaseType_enum", "ptVapourPhase", 0)
    for member, value, unit in (("ForwardTemperatureExponent", 0.0, ""), ("ReverseActivationEnergy", E1, "kJ/kgmole"), ("ReverseTemperatureExponent", 0.0, "")):
        step = {"member": member, "value": value}
        try:
            c.solver.CanSolve = False
            c.bm.StartBasisChange()
            r1 = c.bm.ReactionPackageManager.Reactions.Item("R1")
            step["write"] = set_param(r1, member, value, unit)
            step["phase"] = try_assign(r1, "ReactionPhase", phase_value)
            c.bm.EndBasisChange()
        except Exception as error:
            step["error"] = err(error)
            safe(lambda: c.bm.EndBasisChange())
        res = c.release(f"T1 ladder {member}")
        step.update({"known": res["after"]["known"], "X1_pct": res["after"]["X1_pct"], "T_out_C": res["after"]["T_out_C"], "heat_of_reaction": safe(lambda: read_param(c.bm.ReactionPackageManager.Reactions.Item("R1"), "HeatOfReactionValue"))})
        steps.append(step)
        rec("T1.ladder", **step)
        if res["after"]["known"]:
            break
    return steps


def t1(hysys, enums):
    """Build case A, solve, compare with the check case; save it as the base of T2-T4."""
    tries = []
    # run 1 of P10 wrote only A, E and A' = 0, and nothing solved: reproduce that once, then write
    # the unset parameters one at a time (diagnostic only; the base comes from a complete build)
    case, build = build_case(hysys, f"probe10_A_{STAMP}_minimal", enums, complete=False)
    rec("T1.build_minimal", **build)
    c = Case(case, COMPONENTS, "A minimal")
    first = c.release("T1 minimal first solve")
    rec("T1.minimal_first_solve", solve_s=first["solve_s"], after=first["after"])
    ladder = None
    if not first["after"]["known"]:
        rec("T1.diagnostics", variant="minimal", **diagnostics(c))
        ladder = complete_ladder(c, enums)
    tries.append({"variant": "minimal parameters (A, E, A' = 0)", "known": first["after"]["known"], "X1_pct": first["after"]["X1_pct"], "ladder": [{k: s.get(k) for k in ("member", "known", "X1_pct", "T_out_C")} for s in ladder or []]})
    rec("T1.close", result=c.close())
    for energy_mode, basis_kind in (("none", "partial_pressure"), ("duty0", "partial_pressure"), ("duty0", "molar_concentration")):
        case, build = build_case(hysys, f"probe10_A_{STAMP}_{len(tries)}", enums, energy_mode=energy_mode, basis_kind=basis_kind)
        rec("T1.build", **build)
        c = Case(case, COMPONENTS, "A")
        first = c.release("T1 first solve")
        rec("T1.first_solve", energy_mode=energy_mode, basis_kind=basis_kind, release_s=first["release_s"], solve_s=first["solve_s"], wait=first["wait"], after=first["after"])
        after = first["after"]
        if not after["known"]:
            rec("T1.diagnostics", variant=f"{energy_mode}/{basis_kind}", **diagnostics(c))
        rise = after["T_out_C"] - FEED_T_C if is_num(after.get("T_out_C")) else None
        tries.append({"energy_mode": energy_mode, "basis_kind": basis_kind, "known": after["known"], "X1_pct": after["X1_pct"], "T_rise_C": rise})
        # solved, reacting, and (without an energy stream) visibly adiabatic: the outlet is hotter
        if after["known"] and is_num(after["X1_pct"]) and after["X1_pct"] > 1.0 and (energy_mode != "none" or (rise is not None and rise > 1.0)):
            base = after
            verdict = t1_verdict(base, energy_mode, basis_kind, tries)
            conv = build["R1"].get("A_forward_conversion", {})
            factor = conv["f_basis"] ** 1.5 / conv["f_rate"] if conv.get("converted") else 1.0
            # the file T2-T4 reopen must hold exactly the state `base` describes: save it now, and
            # again only after a retry that passes (Close(False) discards a failed retry)
            saved = safe(lambda: (c.case.SaveAs(BASE_PATH), os.path.getsize(BASE_PATH))[1])
            if not verdict["pass"] and abs(factor - 1.0) > 1e-9:
                # the reported units may not be the units HYSYS reads A in: try A in SI once
                retry = {"factor_applied": factor}
                try:
                    c.solver.CanSolve = False
                    c.bm.StartBasisChange()
                    r1 = c.bm.ReactionPackageManager.Reactions.Item("R1")
                    retry["A_SI"] = set_param(r1, "ForwardFrequencyFactor", A1 if basis_kind == "partial_pressure" else A1 * R_GAS**1.5)
                    phase_value, _ = enum_value(enums, "PhaseType_enum", "ptVapourPhase", 0)
                    retry["phase"] = try_assign(r1, "ReactionPhase", phase_value)
                    c.bm.EndBasisChange()
                except Exception as error:
                    retry["error"] = err(error)
                    safe(lambda: c.bm.EndBasisChange())
                second = c.release("T1 A in SI units")
                retry["after"] = second["after"]
                alt = t1_verdict(second["after"], energy_mode, basis_kind, tries) if second["after"]["known"] and is_num(second["after"]["X1_pct"]) else {"pass": False}
                retry["pass"] = alt["pass"]
                rec("T1.retry_A_in_SI", **retry)
                retry_summary = {"pass": alt["pass"], "X1_pct": second["after"].get("X1_pct"), "T_out_C": second["after"].get("T_out_C")}
                if alt["pass"]:
                    resaved = safe(lambda: (c.case.SaveAs(BASE_PATH), os.path.getsize(BASE_PATH))[1])
                    if not isinstance(resaved, dict):
                        saved = resaved
                        base, verdict = second["after"], alt
                        verdict["note"] = "A was read by HYSYS in SI units, not in the units the reaction reports"
                        verdict["A_in_SI"] = True
                        APP["A_in_SI"] = True
                    else:
                        retry_summary["resave_error"] = resaved
                verdict["retry_A_in_SI"] = retry_summary
            verdict["saved"] = {"path": BASE_PATH, "size": saved}
            rec("T1.verdict", **verdict)
            rec("T1.close", result=c.close())
            return verdict, base
        rec("T1.close", result=c.close())
    rec("T1.verdict", solved=False, tries=tries)
    return {"pass": False, "solved": False, "tries": tries}, None


def t2(hysys, base):
    """Each volume handle on its own reopened base, with the solver held."""
    trials = []
    target = 1.5 * VOL_M3
    for index, (hname, write) in enumerate(HANDLES):
        c = open_case(hysys, BASE_PATH, COMPONENTS, f"T2 {hname}")
        trial = {"handle": hname}
        reopened = c.state()
        trial["reopened"] = {k: reopened.get(k) for k in ("V_m3", "L_m", "D_m", "X1_pct", "T_out_C", "known")}
        trial["reopen_matches_T1"] = same_result(reopened, base)
        trial["states"] = {m: safe(lambda m=m: plain(getattr(c.op, m).State)) for m in ("TotalVolume", "TubeLength", "TubeDiameter")}
        if index == 0:
            trial["realvariable_members"] = member_table(c.op.TotalVolume)
            trial["pfr_heatflow"] = read_param(c.op, "HeatFlow", "kW")
        plain_entry = c.cycle(f"T2 {hname} plain", write, target)
        trial["plain"] = plain_entry
        trial["plain_judge"] = judge(plain_entry, target, base)
        trial["recipe"] = {"handle": hname, "erase_length_first": False} if trial["plain_judge"]["pass"] else None
        if not trial["plain_judge"]["pass"] and hname != "TubeLengthValue (D fixed)":
            erase_entry = c.cycle(f"T2 {hname} erase L first", erase_length_then(write), target)
            trial["erase_length_first"] = erase_entry
            trial["erase_judge"] = judge(erase_entry, target, base)
            if trial["erase_judge"]["pass"]:
                trial["recipe"] = {"handle": hname, "erase_length_first": True}
        if trial["recipe"] is None:
            free = c.free_write(f"T2 {hname} free write", write, target)
            trial["free_write"] = free
            trial["free_judge"] = judge(free, target, base)
        trial["states_after"] = {m: safe(lambda m=m: plain(getattr(c.op, m).State)) for m in ("TotalVolume", "TubeLength", "TubeDiameter")}
        trial["close"] = c.close()
        rec("T2.trial", handle=hname, plain_judge=trial["plain_judge"], erase_judge=trial.get("erase_judge"), free_judge=trial.get("free_judge"), recipe=trial["recipe"], reopen_matches_T1=trial["reopen_matches_T1"], states=trial["states"], states_after=trial["states_after"])
        trials.append(trial)
    recipe = next((t["recipe"] for t in trials if t["recipe"]), None)
    rec("T2.recipe", recipe=recipe)
    return trials, recipe


def recipe_write(recipe):
    write = dict(HANDLES)[recipe["handle"]]
    return erase_length_then(write) if recipe["erase_length_first"] else write


def a2_verdict(base, steps, up, down, cold):
    """The A2 condition: every write made with the solver held is accepted, reads back and
    re-solves on release; the conversion moves the right way; the result depends on the volume
    only, not on the path that reached it, nor on warm versus cold (a cold reopen of the base with
    one write against the x1.5 points the session reached from x1.25 and from x1.75)."""
    crit = {}
    every = steps + up + down + ([cold] if cold else [])
    crit["writes_accepted_held"] = all(e["write"] == "ok" for e in every)
    crit["solver_was_held"] = all(e.get("can_solve_held") is False for e in every)
    crit["volume_reads_back"] = all(is_num(e["after"].get("V_m3")) and rel(e["after"]["V_m3"], e["written"]) <= TOL_V_REL for e in every)
    crit["all_solved"] = all(e["after"].get("known") for e in every)
    crit["no_wait_timeouts"] = not any(e["wait"].get("timed_out") for e in every)
    x_base = base["X1_pct"]
    x15, x05, x10 = (steps[i]["after"].get("X1_pct") for i in range(3))
    crit["conversion_up_at_1.5x"] = is_num(x15) and x15 > x_base
    crit["conversion_down_at_0.5x"] = is_num(x05) and x05 < x_base
    back = same_result(steps[2]["after"], base)
    crit["back_to_base"] = back["same"]
    xs = [e["after"].get("X1_pct") for e in up]
    crit["sweep_monotone"] = all(is_num(v) for v in xs) and all(b > a for a, b in zip(xs, xs[1:]))
    pairs = [same_result(u["after"], d["after"]) for u, d in zip(up, reversed(down))]
    crit["sweep_path_independent"] = all(p["same"] for p in pairs)
    i15 = SWEEP.index(1.5)
    if cold:
        cold_vs_warm = {
            "from_x1.25": same_result(cold["after"], up[i15]["after"]),
            "from_x1.75": same_result(cold["after"], down[len(SWEEP) - 1 - i15]["after"]),
        }
        crit["cold_equals_warm"] = all(r["same"] for r in cold_vs_warm.values())
        cold_repeats = same_result(cold["after"], steps[0]["after"])  # the same procedure twice: reopen, write x1.5
    else:
        cold_vs_warm = {"error": "the cold reopen did not run"}
        crit["cold_equals_warm"] = False
        cold_repeats = None
    detail = {
        "back_to_base": back,
        "sweep_X1_pct": dict(zip(SWEEP, xs)),
        "sweep_T_out_C": dict(zip(SWEEP, [e["after"].get("T_out_C") for e in up])),
        "sweep_L_m": dict(zip(SWEEP, [e["after"].get("L_m") for e in up])),
        "sweep_D_m": dict(zip(SWEEP, [e["after"].get("D_m") for e in up])),
        "sweep_pairs": dict(zip(SWEEP, pairs)),
        "cold_vs_warm": cold_vs_warm,
        "cold_repeats_first_write_after_reopen": cold_repeats,
        "X1_pct": {"0.5x": x05, "1.0x": x10, "1.5x": x15, "base": x_base},
        "python_X1_pct_at_hysys_T_profile": {f: python_pfr(f * VOL_M3, e["after"].get("X1_pct"), e["after"].get("T_out_C")) for f, e in zip(SWEEP, up)},
    }
    if all(is_num(v) for v in xs):
        diffs = [b - a for a, b in zip(xs, xs[1:])]
        detail["sweep_increments"] = diffs
        detail["sweep_concave"] = all(b <= a for a, b in zip(diffs, diffs[1:]))
    return {"pass": all(crit.values()), "criteria": crit, "detail": detail}


def with_feed(write, factor):
    """A write that also sets the feed to factor x the reference feed, under the same hold."""

    def fn(c, v):
        c.feed.MolarFlow.SetValue(factor * FEED_F, "kgmole/h")
        write(c, v)

    return fn


def t3_t4(hysys, recipe, base):
    """The A2 test; then, each guarded so it cannot cost the A2 result: a write without the hold,
    exact scaling (feed and volume x2), bad values (T4), and the cold reopen with one write."""
    write = recipe_write(recipe)
    c = open_case(hysys, BASE_PATH, COMPONENTS, "T3 warm")
    reopened = c.state()
    out = {"recipe": recipe, "reopen_matches_T1": same_result(reopened, base)}
    steps = [c.cycle("T3 x1.5", write, 1.5 * VOL_M3), c.cycle("T3 x0.5", write, 0.5 * VOL_M3), c.cycle("T3 x1.0", write, VOL_M3)]
    up = [c.cycle(f"T3 up x{f}", write, f * VOL_M3) for f in SWEEP]
    down = [c.cycle(f"T3 down x{f}", write, f * VOL_M3) for f in reversed(SWEEP)]
    out["A2_before_cold"] = a2_verdict(base, steps, up, down, None)
    rec("T3.verdict_before_cold", A2=out["A2_before_cold"])
    try:
        free = c.free_write("T3 free write x1.25", write, 1.25 * VOL_M3)
        free_restore = c.cycle("T3 restore x1.0 after free write", write, VOL_M3)
        out["free_write"] = {"write": free["write"], "V_after": free["after"].get("V_m3"), "V_ok": is_num(free["after"].get("V_m3")) and rel(free["after"]["V_m3"], 1.25 * VOL_M3) <= TOL_V_REL, "matches_held_x1.25": same_result(free["after"], up[SWEEP.index(1.25)]["after"]), "restore_matches_base": same_result(free_restore["after"], base), "solve_s": free["solve_s"]}
    except Exception:
        out["free_write"] = {"error": traceback.format_exc()[-800:]}
    rec("T3.free_write", **out["free_write"])
    try:
        doubled = c.cycle("T3 scaling feed x2 volume x2", with_feed(write, 2.0), 2.0 * VOL_M3)
        back = c.cycle("T3 scaling back to feed x1 volume x1", with_feed(write, 1.0), VOL_M3)
        fb, fs = base.get("flows_out_kgmole_h"), doubled["after"].get("flows_out_kgmole_h")
        flows = [rel(s, 2.0 * b) for s, b in zip(fs, fb) if b and b > 1e-9 and is_num(s)] if isinstance(fb, list) and isinstance(fs, list) else []
        out["exact_scaling"] = {
            "intensive_same": same_result(doubled["after"], base),
            "flows_doubled_max_rel": max(flows) if flows else None,
            "flows_doubled": bool(flows) and max(flows) <= TOL_REL,
            "back_to_base": same_result(back["after"], base),
        }
        out["exact_scaling"]["pass"] = out["exact_scaling"]["intensive_same"]["same"] and out["exact_scaling"]["flows_doubled"] and out["exact_scaling"]["back_to_base"]["same"]
    except Exception:
        out["exact_scaling"] = {"pass": False, "error": traceback.format_exc()[-800:]}
    rec("T3.exact_scaling", **out["exact_scaling"])
    bad = []
    try:
        for value in (0.0, -10.0):
            entry = c.cycle(f"T4 bad {value}", write, value)
            restore = c.cycle(f"T4 restore after {value}", write, VOL_M3)
            bad.append({"value": value, "write": entry["write"], "held": entry["held"], "after_known": entry["after"].get("known"), "after_V": entry["after"].get("V_m3"), "after_L": entry["after"].get("L_m"), "after_X1": entry["after"].get("X1_pct"), "after_T": entry["after"].get("T_out_C"), "restore_write": restore["write"], "restored": same_result(restore["after"], base)})
            rec("T4.bad", **bad[-1])
    except Exception:
        bad.append({"error": traceback.format_exc()[-800:]})
        rec("T4.error", error=bad[-1]["error"])
    out["T4"] = bad
    out["close_warm"] = c.close()
    cold = None
    try:
        cold_case = open_case(hysys, BASE_PATH, COMPONENTS, "T3 cold")
        out["cold_reopen_matches_T1"] = same_result(cold_case.state(), base)
        cold = cold_case.cycle("T3 cold x1.5", write, 1.5 * VOL_M3)
        out["close_cold"] = cold_case.close()
    except Exception:
        out["cold_error"] = traceback.format_exc()[-800:]
    out["A2"] = a2_verdict(base, steps, up, down, cold)
    rec("T3.verdict", A2=out["A2"], reopen_matches_T1=out["reopen_matches_T1"], cold_reopen_matches_T1=out.get("cold_reopen_matches_T1"), cold_error=out.get("cold_error"))
    return out


def t5():
    def stats(key, rows):
        values = sorted(r[key] for r in rows if isinstance(r.get(key), (int, float)))
        if not values:
            return None
        return {"n": len(values), "min": values[0], "median": values[len(values) // 2], "max": values[-1]}

    cycles = [r for r in TIMINGS if "solve_s" in r and r["label"].startswith(("T3", "T4"))]
    out = {
        "cycle_release_s": stats("release_s", cycles),
        "cycle_solve_s_incl_quiescence_polls": stats("solve_s", cycles),
        "cycle_write_s": stats("write_s", cycles),
        "open_s": stats("open_s", [r for r in TIMINGS if "open_s" in r]),
        "first_solve": [r for r in TIMINGS if r["label"].startswith("T1")],
    }
    rec("T5.timings", **out)
    return out


def t6(hysys, enums, energy_mode, basis_kind):
    """Not gating: the reversible side reaction in a second case."""
    case, build = build_case(hysys, f"probe10_B_{STAMP}", enums, side=True, energy_mode=energy_mode, basis_kind=basis_kind)
    rec("T6.build", **build)
    components = build["components"]
    c = Case(case, components, "B")
    first = c.release("T6 first solve")
    out = {"per_benzene": first["after"], "release_s": first["release_s"], "solve_s": first["solve_s"]}
    rec("T6.per_benzene", X1_pct=first["after"].get("X1_pct"), X2_pct=first["after"].get("X2_pct"), T_out_C=first["after"].get("T_out_C"), published=PUBLISHED)
    # half the side-reaction factors (rates per mole of diphenyl), a kinetic change at run time
    started = time.perf_counter()
    change = {}
    try:
        c.solver.CanSolve = False
        c.bm.StartBasisChange()
        r2 = c.bm.ReactionPackageManager.Reactions.Item("R2")
        change["phase_before"] = safe(lambda: plain(r2.ReactionPhase))
        for member in ("ForwardFrequencyFactor", "ReverseFrequencyFactor"):
            current = read_param(r2, member).get("plain")
            change[member] = set_param(r2, member, float(current) / 2.0) if isinstance(current, (int, float)) else {"error": "not a plain number", "read": current}
        change["phase_after_factors"] = safe(lambda: plain(r2.ReactionPhase))
        phase_value, _ = enum_value(enums, "PhaseType_enum", "ptVapourPhase", 0)
        change["phase_reasserted"] = try_assign(r2, "ReactionPhase", phase_value)
        c.bm.EndBasisChange()
        change["end_basis_change"] = "ok"
    except Exception as error:
        change["error"] = err(error)
        safe(lambda: c.bm.EndBasisChange())
    second = c.release("T6 half factors")
    out["per_diphenyl"] = second["after"]
    out["change"] = change
    out["change_s"] = round(time.perf_counter() - started, 3)
    rec("T6.per_diphenyl", change=change, X1_pct=second["after"].get("X1_pct"), X2_pct=second["after"].get("X2_pct"), T_out_C=second["after"].get("T_out_C"), resolved_s=second["solve_s"])
    out["saved"] = safe(lambda: (c.case.SaveAs(SIDE_PATH), os.path.getsize(SIDE_PATH))[1])
    out["close"] = c.close()
    return out


def cstr_diagnostic(hysys, enums):
    case, build = build_case(hysys, f"probe10_C_{STAMP}", enums, reactor_type="kineticreactorop")
    rec("CSTR.build", **build)
    c = Case(case, COMPONENTS, "C", reactor="CSTR-100")
    first = c.release("CSTR first solve")
    rec("CSTR.first_solve", after=first["after"], solve_s=first["solve_s"])
    rec("CSTR.close", result=c.close())
    return first["after"]


# ------------------------------------------------------------------ main
def selftest():
    print(json.dumps({
        "FEED_T_C": FEED_T_C, "FEED_P_KPA": FEED_P_KPA, "FEED_F": FEED_F, "sum_x": sum(FEED_X),
        "DIAM_M": DIAM_M, "LEN_M": LEN_M, "VOL_M3": VOL_M3, "DP_KPA": DP_KPA,
        "A1": A1, "E1": E1, "E1_over_R_K": E1 / R_GAS, "A2F": A2F, "A2R": A2R,
        "k1_at_inlet": A1 * math.exp(-E1 / (R_GAS * (FEED_T_C + 273.15))),
        "python_X1_at_published_T": python_pfr(VOL_M3, PUBLISHED["X1_pct"], PUBLISHED["T_out_C"]),
        "A1_in_kPa_kgmole_m3_h": convert_a(A1, 1.5, "kPa", "kgmole/m3-h", "partial_pressure"),
        "A1_in_psia_lbmole_ft3_min": convert_a(A1, 1.5, "psia", "lbmole/ft3-min", "partial_pressure"),
        "PUBLISHED": PUBLISHED,
    }, indent=1))
    return 0


def main():
    os.makedirs(RESULTS, exist_ok=True)
    rec("start", visible=VISIBLE, watchdog_s=WATCHDOG_SECONDS, python=sys.version.split()[0])
    before = hysys_pids()
    if before is None or before:
        rec("refused", reason="an AspenHysys.exe process is already running (or tasklist failed); close HYSYS and run again", pids=sorted(before or []), tasklist_failed=before is None)
        return 4
    threading.Thread(target=watchdog, daemon=True).start()
    from win32com.client import DispatchEx

    summary = {}
    try:
        started = time.time()
        hysys = DispatchEx("HYSYS.Application")
        # DispatchEx starts a new instance and never attaches (fork's HYSYS_COM_FACTS section 7), and
        # none was running, so this object is the probe's own: it is always quit at the end
        APP["hysys"] = hysys
        APP["started_by_us"] = True
        new = set()
        for _ in range(5):
            new = (hysys_pids() or set()) - before
            if new:
                break
            time.sleep(2)
        APP["pids"] = new if len(new) == 1 else set()  # kill by PID only when exactly one new process appeared
        with open(PID_PATH, "w", encoding="utf-8") as handle:
            handle.write(",".join(str(p) for p in sorted(APP["pids"])))
        rec("dispatch", seconds=round(time.time() - started, 2), new_pids=sorted(new), recorded_pids=sorted(APP["pids"]), version=safe(lambda: str(hysys.Version)), long_version=safe(lambda: str(hysys.LongVersion)), build=safe(lambda: str(hysys.ProgramBuild)))
        hysys.Visible = VISIBLE
        enums = typelib_enums(hysys)
        rec("T0.enums", enums=enums)
        summary["T1"], base = t1(hysys, enums)
        if base is None:
            summary["CSTR_diagnostic"] = safe(lambda: cstr_diagnostic(hysys, enums))
        elif not os.path.exists(BASE_PATH):
            summary["A2"] = {"pass": False, "why": "the base case was not saved, so T2-T4 had nothing to reopen", "saved": summary["T1"].get("saved")}
        else:
            try:
                trials, recipe = t2(hysys, base)
                summary["T2"] = [{"handle": t["handle"], "plain": t["plain_judge"], "erase_length_first": t.get("erase_judge"), "free_write": t.get("free_judge"), "recipe": t["recipe"], "reopen_matches_T1": t["reopen_matches_T1"], "states": t["states"], "states_after": t["states_after"]} for t in trials]
                summary["recipe"] = recipe
                if recipe is not None:
                    t3 = t3_t4(hysys, recipe, base)
                    summary["A2"] = t3["A2"]
                    summary["A2_before_cold"] = {"pass": t3["A2_before_cold"]["pass"], "criteria": t3["A2_before_cold"]["criteria"]}
                    summary["exact_scaling"] = t3["exact_scaling"]
                    summary["free_write"] = t3["free_write"]
                    summary["T4"] = t3["T4"]
                else:
                    summary["A2"] = {"pass": False, "why": "no volume handle passed under the hold (T2)"}
            except Exception:
                rec("T2-T4.error", traceback=traceback.format_exc()[-1500:])
                summary["A2"] = {"pass": False, "why": "exception in T2-T4", "traceback": traceback.format_exc()[-600:]}
            summary["T5"] = t5()
            try:
                t6_out = t6(hysys, enums, summary["T1"]["energy_mode"], summary["T1"]["basis_kind"])
                summary["T6"] = {"published": PUBLISHED, "A_in_SI": bool(APP.get("A_in_SI")), "per_benzene": {k: t6_out["per_benzene"].get(k) for k in ("X1_pct", "X2_pct", "T_out_C", "known")}, "per_diphenyl": {k: t6_out["per_diphenyl"].get(k) for k in ("X1_pct", "X2_pct", "T_out_C", "known")}, "change": t6_out["change"], "change_s": t6_out["change_s"]}
            except Exception:
                rec("T6.error", traceback=traceback.format_exc()[-1500:])
                summary["T6"] = {"error": traceback.format_exc()[-600:]}
    finally:
        rec("summary", **summary)
        shutdown()
    return 0


def shutdown():
    """Quit the instance DispatchEx returned (always the probe's own), wait, then kill only a
    recorded PID that is still an AspenHysys.exe. Runs once."""
    if APP.get("shut"):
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
    try:
        os.remove(PID_PATH)
    except OSError:
        pass


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    try:
        code = main()
    except BaseException:  # KeyboardInterrupt too: HYSYS must not be left running
        rec("fatal", traceback=traceback.format_exc()[-1500:])
        shutdown()
        code = 1
    rec("done", exit_code=code, log=LOG_PATH)
    sys.exit(code)
