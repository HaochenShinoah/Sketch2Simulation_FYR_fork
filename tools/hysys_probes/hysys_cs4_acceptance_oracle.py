"""HYSYS COM probe 14 (P14): the acceptance oracle of D1 at the basis of decision 15, built on a copy of the cs4 oracle.

Run 1 of docs/optimization/M1_RUN_PLAN.md, approved by Haochen on 2026-11-27 ("Approve run 1") once this script has
passed its review against a stand-in object model; the three amendments that review led to (AMENDMENT below and in the
code) were approved by him on 2026-11-27 ("I approve these amendments"; the run plan's section 2.1), with three first
executions in parts 4 and 6 that the run plan's COM-path column had called verified (the feed re-created under the
hold straight after the resize; IsIgnored = True on a converged recycle, with the tears written again when they read
unknown; TubeLengthValue on the beds). It follows decisions 15 and 16 of 2026-11-26 (plan section 9.7): R-101 is Turton's
catalytic reactor of his Problem 13.11, two adiabatic beds with Quench Gas as the cold shot of the second and 655 C at
the exit of each (decision 15 (1)); T-101 at 25 stages with the feed at stage 12 (3); SRK (5); V-103 at 2.8 bar (6);
D1's acceptance target is the oracle this probe saves (4). HYSYS is started through HysysSession, whose start check is
decision 16's rule (sketch2sim/optim/hysys).

The parts run in order (the run plan's table, section 2):
  0  the catalytic law in a standalone PFR first, in a new case: SRK (the package read back before anything is
     judged); Hydrogen, Methane, Benzene, Toluene; the kinetic reaction of Problem 13.11; one PFR fed the probe-11
     oracle's Heated Feed, 2.3 m, 20 segments, 50 kPa, at the volume the reactor module gives for 655 C at its exit.
     AMENDMENT: both bases are solved and recorded, the molar-concentration basis first and then, in the same
     reaction, the partial-pressure basis (A / R^1.5, beta -1.5), each checked against the module at the same feed and
     volume, within 1 K and 0.5 points of conversion (the plan tried the second basis only when the first failed).
     AMENDMENT: on SRK the concentration basis takes the package's vapour density, so its rate is the ideal-gas rate
     times Z^-1.5 (Z about 1.008 here: 0.67 points by itself); it passes on either of two checks, at Z = 1 or with
     A x Zbar^-1.5, Zbar from HYSYS's MolarDensity at the PFR's feed and outlet (a read no probe has made, taken only
     between 1.0027 and 1.0127) or else a desk SRK value, said so; both checks are recorded. The oracle takes the
     concentration basis if it passes, else the partial-pressure basis if that passes; if neither passes the run stops
     before the flowsheet is touched
  1  a work copy of the probe-11 oracle opened and read as saved
  2  the property package to SRK, inside one basis change on the live package; the reaction set's association read
     back; T-101 run; the recycles let close
  3  V-103 at 2.8 bar: its VesselPressureDrop = the pressure of V-102's liquid - 280 kPa
  4  T-101 at 25 stages (cap 1000, NumberOfTrays with the solver running, both stage pressures written again, the feed
     re-created at stage 12 under the hold straight after the resize, cf.Run() when needed, cap restored)
  5  under one hold, in the converged closed-loop case: the catalytic reaction (the basis part 0 chose) in a new
     reaction set associated with the package; the PFR R-101 removed; R-101 Bed 1, R-101 Quench Mixer and R-101 Bed 2
     added (names of MANIFEST_SCHEMAS.md v0.9), each bed 2.3 m, 50 kPa, no energy stream, at the length of its
     predicted volume; released and let close; the connections, the mixer's mass balance, the association and
     VoidFraction read back (1 expected: rate_basis bed_volume)
  6  the two recycles held as fixed feeds (IsIgnored); each bed's exit tuned to 655 C in this open loop (a bracketed
     Illinois search on the tube length at the fixed diameter, probe 11's search); RCY-1 then RCY-2 closed (W16.10);
     both beds tuned again in the closed loop until both exits are within 0.05 K of 655 C. AMENDMENT: both lengths
     together, by Broyden's method, since the two exits are coupled through the toluene recycle (on the stand-in one
     bed after the other oscillated); when it ends beyond 0.05 K, the plan's way (bed 1, then bed 2, bracketed, in
     sweeps) is tried. The searches stop at 0.02 K, the low end of the closed loop's derived exit noise (0.02 to
     0.09 K, from probe 11's conversion spread), so they may end on their budgets; the 0.05 K check decides
  7  the final state checked by a guard; saved with the solver free as results/probe14_cs4_oracle.hsc, the case closed,
     hashed, and its record results/probe14_cs4_oracle.json written
  8  repeatability on a reopened copy of the new oracle (probe 11's moves: the heater outlet 605, 600, 595, 600 C,
     then both bed volumes x1.02, x1, x0.98, x1; AMENDMENT: the moves made twice), at recycle sensitivity 1 and at 10:
     the observed range of every reading at the oracle's inputs, from which D1's match tolerance is fixed (W16.7)
  9  optional (--skip-part-9 leaves it out): a failed column point timed as E1 meets it, at the column caps 10,000
     and 1000, at 25 stages
After each of parts 1 to 7 a snapshot of the flowsheet is kept, and as parts 2 to 4 and 7 end the effect of each
change on the case before it is written: effect numbers for the register's alternatives (W5, W9).

Numbers that are predictions come from the reactor module (sketch2sim/optim/reactor.py, W10) at the feeds this probe
reads; a prediction is what HYSYS is checked against, never a result. Stops (run plan section 1): a step that does not
converge after its stated retries ends the run with exit code 7; the log records the state, nothing is saved as an
oracle, and the parts after it do not run. No value of class uncertain_physics is changed to make something converge.

Files. The probe-11 oracle (results/probe11_cs4_oracle.hsc) is used as a file only: it is copied to
results/probe14_work_<tag>_<stamp>.hsc and only copies are opened; its sha256 is taken before the first copy and again
after HYSYS has gone, and a difference ends the run with exit code 6. The new oracle is written once, by SaveAs of the
work copy's case, and only when SaveAs returned; its case is closed before the file is hashed; it is never opened again
(part 8 opens a copy of it) and its sha256 is checked at the end. The probe refuses to start when a probe-14 oracle or
its record exists already. The records are written through a temporary file and os.replace, so an interruption never
leaves a truncated one, except on the logged in-place fallback (os.replace refused for 2 s by another process holding
the file), which truncates the file before writing it.

COM members. Every call is one that probes 3 to 13 or docs/optimization/HYSYS_COM_OPTIMIZATION_FACTS.md show working
(the registry sketch2sim/optim/hysys/hysys_com_facts.json; docs/HYSYS_COM_FACTS.md for the mixer and for AttachedFeeds
and AttachedProducts, which probes 7 and 10 read); the helpers are copies of probe 13's and probe 11's (their origin is
named where they are defined; nothing is imported from another probe). Uses that no probe has made are marked FIRST
EXECUTION where they stand; reads no probe has made are marked UNVERIFIED MEMBER and only logged, with one exception:
MolarDensity, whose Z enters part 0's check at Zbar (AMENDMENT), with a desk value when it fails:
  FIRST EXECUTION  PropertyPackageName = "SRK": on a new package (part 0; P10 wrote "PengRob" so) and on the live
                   package of the converged closed-loop case (part 2; P12 wrote "NRTL" on an unsolved case)
  FIRST EXECUTION  Basis 3 (molar concentration) on a vapour-phase kinetic reaction that is solved (P10 solved Basis 2)
  FIRST EXECUTION  Basis 3 -> 2 and ForwardTemperatureExponent -1.5 on a solved reaction, in a second basis change
  FIRST EXECUTION  a kinetic reaction and its set built in the converged closed-loop case (part 5)
  FIRST EXECUTION  Operations.Add(..., "mixerop") in the converged closed-loop case (part 5; P3 and P7 built mixers in
                   new cases)
  FIRST EXECUTION  TubeLengthValue on the beds of R-101 (P10 and P11 wrote it on one PFR)
  FIRST EXECUTION  IsIgnored = True on a recycle that has converged (part 6; P11 ignored recycles before their first
                   solve), and, when a product reads unknown after it, its values written again as probe 11 wrote the
                   estimates
  FIRST EXECUTION  T-101's feed re-created under the hold straight after the resize (probe 13 ran the column first)
  UNVERIFIED MEMBER (read)  MolarDensity of a stream (part 0's Z); VesselPressureDrop read back on V-103; Product of
                            the quench mixer (logged only: the mixer's links are judged by AttachedFeeds and
                            AttachedProducts)
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import shutil
import sys
import threading
import time
import traceback
from datetime import datetime

STDOUT_NOTE = None
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except (AttributeError, ValueError, OSError) as _error:  # a replaced stdout: noted in the start record
    STDOUT_NOTE = f"{type(_error).__name__}: {_error}"

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
if REPO not in sys.path:  # the fork's package: HysysSession and the reactor module
    sys.path.insert(0, REPO)

RESULTS = os.path.join(HERE, "results")
STAMP = datetime.now().strftime("%Y%m%d_%H%M%S")
# run plan section 1: twice the estimated time, 5 to 10 minutes for run 1 (probes 11 and 13 took 249 s and 142 s)
WATCHDOG_SECONDS = int(os.environ.get("PROBE_WATCHDOG", "1200"))
VISIBLE = os.environ.get("PROBE_VISIBLE", "0") == "1"
START_WINDOW_S = 60.0  # the watchdog's fallback takes only a process that started this soon after the start began
FILETIME_EPOCH_S = 11644473600  # seconds from 1601-01-01 to 1970-01-01: a Windows FILETIME from time.time()
T0 = time.time()
SENTINEL = -32767.0
WORK_PREFIX = "probe14_work_"
APP: dict = {}
PATHS: dict = {}


def set_paths(results, stamp):
    """Every file this probe reads or writes, from the results folder and the stamp (the tests point it elsewhere)."""
    global RESULTS, STAMP
    RESULTS, STAMP = results, stamp
    PATHS.update(
        log=os.path.join(results, f"probe14_{stamp}.jsonl"),
        summary=os.path.join(results, f"probe14_{stamp}_summary.json"),
        oracle11=os.path.join(results, "probe11_cs4_oracle.hsc"),  # never opened, never saved: copied and hashed only
        oracle11_json=os.path.join(results, "probe11_cs4_oracle.json"),
        oracle14=os.path.join(results, "probe14_cs4_oracle.hsc"),  # written once (SaveAs), never opened by this probe
        oracle14_json=os.path.join(results, "probe14_cs4_oracle.json"),
        part0=os.path.join(results, f"probe14_part0_{stamp}.hsc"),  # the standalone PFR of part 0 (git-ignored)
        probe13_json=os.path.join(results, "probe13_cs4_segments_stages.json"),  # optional: probe 13's 25-stage row, for part 4
    )


def reset_state():
    APP.clear()
    APP.update(sha11_before=None, sha11_after=None, oracle11_changed=False, sha14=None, oracle14_changed=False, after_checked=False,
               copies=[], errors=0, stopped=None, session=None, table=None, listed_before=frozenset(), saved=False, summary=None,
               start_pending=False, start_filetime=None, write_lock=threading.Lock(), quit_failed=None, watchdog_fired=None,
               end_steps=False, summary_final=False)


set_paths(RESULTS, STAMP)
reset_state()

# ------------------------------------------------------------------ data
# names in the case: the fork's build and probe 11; the units of part 5 are those of MANIFEST_SCHEMAS.md v0.9
REACTOR = "R-101 Reactor"  # probe 11's PFR, removed in part 5
BED1, MIXER, BED2 = "R-101 Bed 1", "R-101 Quench Mixer", "R-101 Bed 2"
BED1_OUT, BED2_IN = "R-101 Bed 1 Outlet", "R-101 Bed 2 Inlet"  # renderings fixed here (schemas: "fixed when probe 14 builds the beds")
HEATED, QUENCH, EFFLUENT = "Heated Feed", "Quench Gas", "Reactor Effluent"
CAT_RXN, CAT_SET = "HDA Catalytic", "HDA Catalytic Set"  # renderings: "HDA" and "HDA Set" are probe 11's thermal reaction and set, kept in the case
OLD_RXN, OLD_SET = "HDA", "HDA Set"
COLUMN = "T-101 Benzene Column"
FEED_HEATER = "E-103 Tower Feed Heater"
H101 = "H-101 Feed Heater"
COLUMN_FEED = "Column Feed"
COLUMN_PRODUCTS = ("Benzene Product", "Drum Gas", "Column Bottoms")
V102_LIQUID = "Separator Liquid"  # V-103's feed (the fork's build log: V-103 feeds ['Separator Liquid'])
V103 = "V-103 Low-Pressure Phase Separator"
V103_OUTLETS = ("Liquid Feed", "Flash Gas")
V101_VENT = "V-101 Vent"
RCYS = ("RCY-1", "RCY-2")
TEARS = {"RCY-1": "Separator Gas RCY", "RCY-2": "Column Bottoms RCY"}  # the recycles' product streams (probe 11, phase A)
SENS_MEMBERS = ("FlowSensitivityValue", "TempSensitivityValue", "PresSensitivityValue", "CompSensitivityValue", "EnthSensitivityValue", "VapFracSensitivityValue")
PFR_SETTINGS = ("NumberOfTubes", "NumberOfSegments", "VoidFraction", "PressureDropType", "HeatTransfer", "PhaseType", "SegmentInitialization", "MinimumStepFraction")

# decision 15 (5): the HYSYS COM name of the package (the fork's basis agent lists "PengRob" for Peng-Robinson,
# otherwise "SRK", "NRTL": sketch2sim/agents/basis_agent.py)
PACKAGE = "SRK"
PART0_COMPONENTS = ("Toluene", "Hydrogen", "Methane", "Benzene")  # the order of the probe-11 oracle's package

# Turton, 4th ed., Problem 13.11 (checked in the full text): -r_tol = k c_tol c_H2^0.5, kmol per m3 of reactor per s,
# k = 2.833e7 exp(-17,814/T) m^1.5 kmol^-0.5 s^-1, c in kmol/m3
R_GAS = 8.314462618  # kJ/(kgmole K) = kPa m3/(kgmole K)
A_C = 2.833e7
E_OVER_R = 17814.0  # K
E_KJ = E_OVER_R * R_GAS  # 148,113.8 kJ/kgmole (Turton: 148.1 kJ/mol)
LAWS = {
    "concentration": {"basis": 3, "basis_member": "rbMolarConcBasis", "A": A_C, "beta": 0.0,
                      "note": "the law as printed: concentrations in kmol/m3"},
    "partial_pressure": {"basis": 2, "basis_member": "rbPartialPressBasis", "A": A_C / R_GAS**1.5, "beta": -1.5,
                         "note": "the same law on partial pressures: c = p / (R T), so A_p = A_c / R^1.5 and a factor T^-1.5"},
}
REACTANTS = ("Toluene", "Hydrogen", "Benzene", "Methane")  # probe 11's order; the vectors below follow it
STOICH = (-1.0, -1.0, 1.0, 1.0)
FWD = (1.0, 0.5, 0.0, 0.0)
REV = (0.0, 0.0, 0.0, 0.0)
VAPOUR = 0  # ReactionPhase ptVapourPhase (facts file section 12; TLB, P10)
# unit strings a kinetic reaction may report (lower case, no spaces) -> SI factor (probe 10)
LBMOL_KG, FT_M, PSI_KPA = 0.45359237, 0.3048, 6.894757293168361
PRESSURE_KPA = {"kpa": 1.0, "pa": 1e-3, "mpa": 1e3, "bar": 100.0, "atm": 101.325, "psia": PSI_KPA, "psi": PSI_KPA}
CONC_KGMOLE_M3 = {"kgmole/m3": 1.0, "kmol/m3": 1.0, "gmole/l": 1.0, "mol/l": 1.0, "gmole/m3": 1e-3, "mol/m3": 1e-3, "lbmole/ft3": LBMOL_KG / FT_M**3}
RATE_KGMOLE_M3_S = {"kgmole/m3-s": 1.0, "kgmole/m3-min": 1.0 / 60.0, "kgmole/m3-h": 1.0 / 3600.0, "kmol/m3-s": 1.0, "gmole/l-s": 1.0, "mol/l-s": 1.0,
                    "gmole/m3-s": 1e-3, "mol/m3-s": 1e-3}

D_BED = 2.3  # m: Turton Table 1.7, the vessel diameter (decision 15 (1))
DP_BED = 50.0  # kPa per bed (run plan, parts 0 and 5)
SEGMENTS = 20
T_MAX_C = 655.0  # Problem 13.11: the maximum at the exit of each bed, the design rule
PART0_TOL_K, PART0_TOL_X = 1.0, 0.005  # run plan, part 0
# AMENDMENT (part 0): SRK's Z at Heated Feed and at bed 1's outlet by a desk calculation of the review of 2026-11-27
# (Soave alpha, kij 0: 1.00789 and 1.00754), used only when HYSYS's MolarDensity cannot be read, and said so
DESK_Z_SRK = 1.0077
TUNE_TOL_K = 0.01  # the stop of the open-loop search on one exit temperature (fixed feeds: no recycle noise)
# the stop of the closed-loop searches on the exits: at the low end of the closed loop's exit noise, which is derived, not
# measured (probe 11 measured only the conversion; by the module its 1.9e-4 spread at sensitivity 1 moves the bed exits
# by about 0.02 to 0.09 K), so a search may end on its budget instead; the 0.05 K check of part 6 and the guard decides
CLOSED_TOL_K = 0.02
# part 0: a HYSYS Z outside this is not used. By the desk, SRK gives 1.0073 to 1.0085 at the feed and outlet over kij from
# -0.3 to 0.5, and PR 1.0048; the window holds them and bounds what a misread could excuse to about 0.74 % of the rate
# (0.44 points, inside the 0.5-point band)
Z_WINDOW = (1.0027, 1.0127)
GUARD_TOL_K = 0.05  # run plan, parts 6 and 7
TUNE_TRIES, EXPANSIONS, CLOSED_SOLVES = 14, 4, 16
SWEEPS = 6  # the fallback of the closed-loop search: at most this many sweeps of bed 1 then bed 2
V_SANITY = (0.5, 2.0)  # the guard: each bed's volume within these factors of its predicted volume
STAGES, FEED_STAGE = 25, 12  # decision 15 (3)
FEED_TARGET = [f"{FEED_STAGE}__Main Tower"]  # the name FeedStages gave in probes 11 and 13
P_TOP, P_BOTTOM = 250.0, 280.0  # kPa, T-101 (probe 11)
COLUMN_CAP = 1000  # cf.MaximumIterations for the resize (probe 13)
V103_P = 280.0  # kPa, decision 15 (6)
THREE_SPECS = ("Benzene Purity", "Benzene Recovery", "Condenser Temperature")
STARTUP_SPECS = ("Reflux Ratio", "Distillate Rate", "Ovhd Vap Rate")  # probe 11's start-up specifications (their goals are in the case)
REFLUX_SPECS = ("Reflux Ratio", "Reflux Rate", "Distillate Rate", "Ovhd Vap Rate")
PURITY = 0.995
FAIL_PURITY = 0.99999  # part 9: an infeasible purity (probe 11, phase E)
MOVES = (("T", 605.0), ("T", 600.0), ("T", 595.0), ("T", 600.0), ("V", 1.02), ("V", 1.0), ("V", 0.98), ("V", 1.0))  # probe 11's warm_returns
MOVE_PASSES = 2  # AMENDMENT (part 8): probe 11's moves made twice per sensitivity, 9 and 8 readings at the inputs
T_HEATED_C = 600.0  # H-101's outlet, the oracle's input that part 8 moves
# the column specs whose current value HYSYS reads in kgmole/s (probe 11, compare_turton): flat() keys them in kgmole/h
FLOW_SPEC_TYPES = ("clmdrawspec", "clmliquidflowspec", "clmvapourflowspec")


class Stop(Exception):
    """A step did not converge after its stated retries, or the case is not in the state the next step needs."""


# ------------------------------------------------------------------ harness (probe 13's, itself probe 11's)
def rec(step, **kw):
    """One JSON line per step in the log, and the same line (cut at 700 characters) on stdout (probe 11)."""
    entry = {"t": round(time.time() - T0, 2), "step": step, **kw}
    with open(PATHS["log"], "a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, default=str, ensure_ascii=False) + "\n")
    print(f"[{entry['t']:8.2f}s] {step}: {json.dumps(kw, default=str, ensure_ascii=False)[:700]}", flush=True)
    return entry


def err(error):
    return str(error).replace("\n", " ")[:300]


def safe(fn):
    """fn(), or {"error": text} (probe 11): a failed COM call becomes a logged value, it is not hidden."""
    try:
        return fn()
    except Exception as error:
        return {"error": err(error)}


def num(value):
    """A float, or None for the -32767 'unknown' sentinel, NaN and anything that is not a number (probe 13)."""
    try:
        v = float(value)
    except (TypeError, ValueError):
        return None
    if math.isnan(v) or v <= SENTINEL + 1.0:
        return None
    return v


def fl(value):
    """A real number that was already read, as a float; None for an error dict, None, text or the sentinel (probe 13)."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return num(value)


def plain(value):
    """A value that json can write as it is (probe 11)."""
    if isinstance(value, (bool, int, float, str)) or value is None:
        return value
    if isinstance(value, (tuple, list)):
        return [plain(v) for v in value]
    return str(value)


def names(collection):
    """The Names of a HYSYS collection; a failed read raises (probe 13: the caller wraps it in safe())."""
    raw = collection.Names
    return [] if raw is None else [str(n) for n in raw]


def try_assign(obj, member, value):
    """Write a member, then read it back (probe 11)."""
    try:
        setattr(obj, member, value)
        res = "ok"
    except Exception as error:
        res = err(error)
    back = safe(lambda: getattr(obj, member))
    return {"write": res, "readback": back if isinstance(back, dict) else plain(back)}


def ok(result):
    """A try_assign or safe((call, "ok")) result that says the write or the call returned without an error."""
    return result == "ok" or (isinstance(result, dict) and result.get("write") == "ok")


def is_srk(write, name):
    """A PropertyPackageName write that returned, and a read-back that names SRK (or Soave-Redlich-Kwong)."""
    return ok(write) and isinstance(name, str) and ("SRK" in name.upper() or "SOAVE" in name.upper())


def write_json(path, payload):
    """Write through a temporary file named for this writer and os.replace it into place (atomic on one volume), under
    one lock, so that an interruption never leaves a truncated record and the watchdog's write cannot interleave. On
    Windows os.replace fails while another process holds the target open without delete sharing (an editor, or a
    reader in another process): it is tried for two seconds, and then the target is written in place, as before, and
    that is logged; that fallback is not atomic (it truncates the file before writing it). The temporary file never
    stays behind."""
    tmp = f"{path}.{os.getpid()}.{threading.get_ident()}.tmp"
    text = json.dumps(payload, indent=1, default=str, ensure_ascii=False)
    with APP["write_lock"]:
        try:
            with open(tmp, "w", encoding="utf-8") as handle:
                handle.write(text)
                handle.flush()
                os.fsync(handle.fileno())
            for attempt in range(10):
                try:
                    os.replace(tmp, path)
                    return
                except PermissionError:
                    time.sleep(0.2)
            with open(path, "w", encoding="utf-8") as handle:  # the fallback: in place
                handle.write(text)
            rec("write_json.in_place", path=path, why="os.replace was refused for 2 s (the file is held open by another process)")
        finally:
            if os.path.exists(tmp):
                try:
                    os.remove(tmp)
                except OSError:
                    pass


def sha256_of(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


# ------------------------------------------------------------------ the oracles as files (probe 13's, for two files)
def banner(text):
    line = "!" * 100 + f"\nPROBE 14: {text}\n" + "!" * 100
    print(line, flush=True)
    print(line, file=sys.stderr, flush=True)


def oracles_after(where):
    """The probe-11 oracle's sha256 against the one taken at the start, and the new oracle's against the one taken
    after its save. A difference is logged, printed loudly on stdout and stderr, and makes the exit code 6."""
    out = {"where": where}
    if APP["sha11_before"] is not None:
        APP["after_checked"] = True
        try:
            now = sha256_of(PATHS["oracle11"])
        except OSError as error:
            now = f"unreadable: {err(error)}"
        APP["sha11_after"] = now
        changed = now != APP["sha11_before"]
        APP["oracle11_changed"] = APP["oracle11_changed"] or changed
        out["probe11"] = {"sha256_before": APP["sha11_before"], "sha256_after": now, "unchanged": not changed}
        if changed:
            banner(f"THE PROBE-11 ORACLE CHANGED: {PATHS['oracle11']}\n  sha256 before {APP['sha11_before']}\n  sha256 after  {now}")
    if APP["sha14"] is not None:
        try:
            now14 = sha256_of(PATHS["oracle14"])
        except OSError as error:
            now14 = f"unreadable: {err(error)}"
        changed14 = now14 != APP["sha14"]
        APP["oracle14_changed"] = APP["oracle14_changed"] or changed14
        out["probe14"] = {"sha256_at_save": APP["sha14"], "sha256_now": now14, "unchanged": not changed14}
        if changed14:
            banner(f"THE NEW ORACLE CHANGED AFTER ITS SAVE: {PATHS['oracle14']}\n  sha256 at save {APP['sha14']}\n  sha256 now     {now14}")
    rec("oracles.after", **out)
    return APP["oracle11_changed"] or APP["oracle14_changed"]


def work_copy(source, sha, tag):
    """A fresh copy of an oracle, results/probe14_work_<tag>_<stamp>.hsc: the only kind of file HYSYS is given."""
    path = os.path.join(RESULTS, f"{WORK_PREFIX}{tag}_{STAMP}.hsc")
    if os.path.exists(path):
        raise RuntimeError(f"the work copy {path} exists already")
    shutil.copyfile(source, path)
    same = sha256_of(path) == sha
    APP["copies"].append({"tag": tag, "path": path, "source": os.path.basename(source), "sha256": sha, "identical_after_copy": same})
    rec("copy", tag=tag, source=source, path=path, size=os.path.getsize(path), identical_to_source=same)
    if not same:
        raise RuntimeError(f"the work copy {path} is not identical to {source}")
    return path


def copies_after():
    """The work copies against their sources' hashes at the end: no copy is saved (the new oracle is a SaveAs to a new
    file), so they should be identical."""
    for c in APP["copies"]:
        try:
            c["identical_at_end"] = sha256_of(c["path"]) == c["sha256"]
        except OSError as error:
            c["identical_at_end"] = f"unreadable: {err(error)}"
    rec("copies.after", copies=[{"file": os.path.basename(c["path"]), "identical_at_end": c.get("identical_at_end")} for c in APP["copies"]])


def load_record():
    """What this probe takes from probe11_cs4_oracle.json. A missing key raises, and the caller refuses to start."""
    with open(PATHS["oracle11_json"], encoding="utf-8") as handle:
        d = json.load(handle)
    snap, tol, turton = d["snapshot"], d["acceptance_tolerance"], d["turton_comparison"]

    def feed(name):
        s = snap["streams"][name]
        return {"T_C": float(s["T_C"]), "P_kPa": float(s["P_kPa"]), "flows": {c: float(v) for c, v in s["flows_kgmole_h"].items()}}

    return {
        "stamp": d["stamp"], "components": list(snap["components"]), "snapshot": snap,
        "X": float(snap["reactor"]["conversion"]), "V_m3": float(snap["reactor"]["V_m3"]),
        "heated": feed(HEATED), "quench": feed(QUENCH),
        "tolerance": {k: float(tol[k]["spread"]) for k in ("tightened", "default")},
        "trays": snap["column"]["trays"], "feed_stages": list(snap["column"]["feed_stages"]), "active": list(snap["column"]["active"]),
        "column_cap": d["measurements"]["column_cap"]["read"],
        # Turton's values as probe 11 recorded them (facts file section 17.2: every number taken from Table 1.5 and 1.7
        # matches the book, the transcription in hysys_cs4_oracle.py included)
        "turton": {"streams": {sid: {"stream": r["stream"], "T_C": r["T_C"][0], "P_bar": r["P_bar"][0], "F_kgmole_h": r["F_kgmole_h"][0],
                                     "flows": {c: v[0] for c, v in r["flows"].items()}} for sid, r in turton["streams"].items()},
                   "duties_kW": {k: v[0] for k, v in turton["duties_kW"].items()}, "R101": turton["reactor"]["turton_R101"],
                   "L_over_D": float(turton["reflux"]["turton_L_over_D"])},
    }


PROBE13_KEYS = ("L_over_D", "L_over_D_plus_vent", "Q-Condenser_kW", "Q-Reboiler_kW", "purity", "recovery", "conversion", "feed_stages")


def load_probe13_row():
    """Probe 13's reading of T-101 at 25 stages (Peng-Robinson, V-103 at 3.0 bar), the row part 4 is set beside (run
    plan, part 4). An optional input: when the file or the row is missing, that is logged and the run goes on."""
    try:
        with open(PATHS["probe13_json"], encoding="utf-8") as handle:
            rows = json.load(handle)["part_B"]["rows"]
        row = next(r for r in rows if r.get("N") == STAGES and r.get("converged") is True)
        return {k: row.get(k) for k in PROBE13_KEYS}
    except (OSError, ValueError, KeyError, TypeError, StopIteration) as error:
        return {"error": f"{type(error).__name__}: {err(error)}"}


# ------------------------------------------------------------------ the reactor module's predictions (W10)
def module(factor=1.0):
    """The reactor module and the law of Problem 13.11 on ideal-gas concentrations; ``factor`` scales A (part 0's check
    of the concentration basis on SRK uses Zbar^-1.5: the real-gas concentrations are the ideal-gas ones over Z)."""
    from sketch2sim.optim import reactor as rx

    law = rx.PowerLaw(A=A_C * factor, E_over_R=E_OVER_R, orders={"Toluene": 1.0, "Hydrogen": 0.5}, basis="concentration",
                      source="Turton et al., 4th ed., Problem 13.11" + ("" if factor == 1.0 else f", A x {factor:.6f}"))
    reaction = rx.Reaction({"Toluene": -1.0, "Hydrogen": -1.0, "Benzene": 1.0, "Methane": 1.0}, "Toluene", law)
    return rx, reaction


def to_stream(rx, state):
    """A module Stream from a feed of the record ({T_C, P_kPa, flows}) or a stream read from HYSYS (stream_state)."""
    flows = state.get("flows") if "flows" in state else state.get("flows_kgmole_h")
    return rx.Stream({c: max(float(f), 0.0) for c, f in flows.items()}, float(state["T_C"]) + 273.15, float(state["P_kPa"]))


def bed_prediction(rx, reaction, inlet, volume, drop=DP_BED):
    """The module's outlet of one bed (20 segments, adiabatic), refusing several steady states in a segment."""
    res = rx.solve_bed(inlet, reaction, rx.NIST_WEBBOOK, rx.Bed(volume, drop, SEGMENTS), check_unique=True)
    return {"V_m3": volume, "L_m": volume / (math.pi / 4.0 * D_BED**2), "T_out_C": res.outlet.T - 273.15, "P_out_kPa": res.outlet.P,
            "X_own": res.conversion, "outlet_flows": dict(res.outlet.flows)}


def volume_for_655(rx, reaction, inlet, drop=DP_BED):
    return rx.volume_for_outlet_temperature(inlet, reaction, rx.NIST_WEBBOOK, T_MAX_C + 273.15, pressure_drop=drop, segments=SEGMENTS)


def predict(record):
    """Part 0's bed at the probe-11 oracle's Heated Feed, and Problem 13.11's two beds at the oracle's two feeds."""
    rx, reaction = module()
    heated, quench = to_stream(rx, record["heated"]), to_stream(rx, record["quench"])
    v1 = volume_for_655(rx, reaction, heated)
    part0 = bed_prediction(rx, reaction, heated, v1)
    part0["X_over_both_feeds"] = (heated.flows["Toluene"] - part0["outlet_flows"]["Toluene"]) / (heated.flows["Toluene"] + quench.flows["Toluene"])
    train = rx.size_beds_to_temperature(heated, [quench], reaction, rx.NIST_WEBBOOK, T_MAX_C + 273.15, pressure_drops=[DP_BED, DP_BED], segments=SEGMENTS)
    beds = [{"V_m3": b.bed.volume, "L_m": b.bed.volume / (math.pi / 4.0 * D_BED**2), "T_in_C": b.inlet.T - 273.15, "T_out_C": b.outlet.T - 273.15,
             "P_in_kPa": b.inlet.P, "X_own": b.conversion} for b in train.beds]
    return {"part0": part0, "beds": beds, "V_total_m3": beds[0]["V_m3"] + beds[1]["V_m3"], "X_overall": train.conversion("Toluene"),
            "source": "sketch2sim/optim/reactor.py (W10): ideal gas, NIST WebBook heat data, 20 well-mixed segments per bed; a prediction, never a result",
            "law": "Turton Problem 13.11 on concentrations", "feeds": "the probe-11 oracle's Heated Feed and Quench Gas (probe11_cs4_oracle.json)"}


# ------------------------------------------------------------------ model helpers (probe 13's and probe 11's unless stated)
def stream_state(s, comps):
    out = {
        "T_C": safe(lambda: num(s.Temperature.GetValue("C"))),
        "P_kPa": safe(lambda: num(s.Pressure.GetValue("kPa"))),
        "F_kgmole_h": safe(lambda: num(s.MolarFlow.GetValue("kgmole/h"))),
        "VF": safe(lambda: num(s.VapourFraction.GetValue(""))),
    }
    flows = safe(lambda: [num(v) for v in s.ComponentMolarFlowValue])
    out["flows_kgmole_h"] = {c: (None if f is None else f * 3600.0) for c, f in zip(comps, flows)} if isinstance(flows, list) else flows
    return out


def known_state(state):
    """A stream state with its T, P, flow and every component flow known."""
    flows = state.get("flows_kgmole_h") if isinstance(state, dict) else None
    return (isinstance(state, dict) and all(fl(state.get(k)) is not None for k in ("T_C", "P_kPa", "F_kgmole_h"))
            and isinstance(flows, dict) and all(fl(v) is not None for v in flows.values()))


def wait_idle(solver, timeout=300.0):
    """Probe 11's quiescence wait: poll Solver.IsSolving until it reads False. The seconds waited; -1.0 on a timeout;
    None when IsSolving cannot be read (logged here)."""
    started = time.perf_counter()
    while time.perf_counter() - started < timeout:
        try:
            if not bool(solver.IsSolving):
                return round(time.perf_counter() - started, 3)
        except Exception as error:
            rec("wait_idle.error", error=err(error))
            return None
        time.sleep(0.1)
    return -1.0


def hold(case):
    """CanSolve = False, read back (probe 13). The read-back, for the log."""
    case.Solver.CanSolve = False
    return safe(lambda: bool(case.Solver.CanSolve))


def resolve(case, label):
    """Release the solver and wait until it is idle; time the call and the wait (probe 11)."""
    t = time.perf_counter()
    case.Solver.CanSolve = True
    call = time.perf_counter() - t
    idle = wait_idle(case.Solver)
    out = {"label": label, "call_s": round(call, 3), "idle_s": idle, "total_s": round(time.perf_counter() - t, 3)}
    out["can_solve"] = safe(lambda: bool(case.Solver.CanSolve))
    return out


def open_work(session, path, label):
    """HysysSession.open (the absolute path, then Activate). Only a work copy is ever opened, never an oracle."""
    oracles = {os.path.normcase(os.path.abspath(PATHS[k])) for k in ("oracle11", "oracle14")}
    if not os.path.basename(path).startswith(WORK_PREFIX) or os.path.normcase(os.path.abspath(path)) in oracles:
        raise RuntimeError(f"refusing to open {path}: it is not a {WORK_PREFIX} copy")
    started = time.perf_counter()
    case = session.open(path)
    rec("open", label=label, path=path, seconds=round(time.perf_counter() - started, 2))
    return case


def close_case(session, case, label):
    """Close(False): nothing is saved (probe 11)."""
    result = safe(lambda: (case.Close(False), "closed without saving")[1])
    if session is not None and session.case is case:
        session.case, session.held = None, False
    rec("close", label=label, result=result)


def toluene(case, comps, name):
    i = comps.index("Toluene")
    v = num(case.Flowsheet.MaterialStreams.Item(name).ComponentMolarFlowValue[i])
    return None if v is None else v * 3600.0


def conversion(case, comps):
    """Probe 11's definition, unchanged: toluene converted over all toluene fed to the reactor (both feeds). With the
    two beds, Heated Feed enters bed 1, Quench Gas the mixer and Reactor Effluent leaves bed 2: the same streams."""
    a, b, c = toluene(case, comps, HEATED), toluene(case, comps, QUENCH), toluene(case, comps, EFFLUENT)
    return None if None in (a, b, c) or a + b <= 0 else (a + b - c) / (a + b)


def recycle_state(fs, name):
    r = fs.Operations.Item(name)
    return {"ignored": safe(lambda: plain(r.IsIgnored)), "convergence": safe(lambda: plain(r.RecycleConvergence)), "iterations": safe(lambda: plain(r.IterationNumberValue)),
            "max": safe(lambda: plain(r.MaximumIterationsValue)), "sensitivities": {m.replace("SensitivityValue", ""): safe(lambda m=m: plain(getattr(r, m))) for m in SENS_MEMBERS}}


def recycle_flags(fs):
    return {n: safe(lambda n=n: plain(fs.Operations.Item(n).RecycleConvergence)) for n in RCYS}


def unknown_streams(fs):
    return sorted(n for n in names(fs.MaterialStreams) if num(safe(lambda n=n: fs.MaterialStreams.Item(n).MolarFlow.GetValue("kgmole/h"))) is None)


def products_known(fs):
    """The three products of T-101 read a flow: after a stage-count change CfsConverged can read True while the
    products are unknown (probe 12), so the flag alone is not trusted (probe 13)."""
    S = fs.MaterialStreams
    return all(num(safe(lambda n=n: S.Item(n).MolarFlow.GetValue("kgmole/h"))) is not None for n in COLUMN_PRODUCTS)


def column_run(cf, solver, label):
    """cf.Run() with its timing, the flag and the active specs (probe 11)."""
    t = time.perf_counter()
    res = {"label": label, "run": safe(lambda: (cf.Run(), "ok")[1])}
    res["idle"] = wait_idle(solver)
    res["s"] = round(time.perf_counter() - t, 3)
    res["converged"] = safe(lambda: bool(cf.CfsConverged))
    res["iterations"] = safe(lambda: plain(cf.CurrentIteration))
    active = safe(lambda: names(cf.ActiveSpecifications))
    res["active"] = active
    res["specs"] = {n: {"current": safe(lambda n=n: plain(cf.Specifications.Item(n).CurrentValue)), "goal": safe(lambda n=n: plain(cf.Specifications.Item(n).GoalValue))}
                    for n in (active if isinstance(active, list) else [])}
    return res


def column_follow_up(case, label):
    """What E1 does after a release (probe 11, column_point): cf.Run() only on a column that is not converged or whose
    products read unknown (probe 13). None when nothing ran."""
    fs = case.Flowsheet
    cf = fs.Operations.Item(COLUMN).ColumnFlowsheet
    before = {"converged": safe(lambda: bool(cf.CfsConverged)), "products_known": safe(lambda: products_known(fs))}
    if before["converged"] is True and before["products_known"] is True:
        return None
    run = column_run(cf, case.Solver, f"cf.Run() after the release ({label})")
    run["after_release"] = before
    return run


def settle(case, label, passes=2):
    """Not part of E1's sequence, and logged as such (probe 13's second release, up to two): when T-101 stands converged
    with known products but a recycle that is not ignored does not read Converged (RecycleConvergence 1; 2 is Ignored),
    one more hold and release gives the flowsheet another pass."""
    fs = case.Flowsheet
    cf = fs.Operations.Item(COLUMN).ColumnFlowsheet
    rows = []
    for k in range(passes):
        flags = recycle_flags(fs)
        if not (safe(lambda: bool(cf.CfsConverged)) is True and safe(lambda: products_known(fs)) is True and any(v not in (1, 2) for v in flags.values())):
            break
        held = hold(case)
        row = resolve(case, f"{label}: release {k + 2}")
        row.update(can_solve_held=held, recycles_before=flags, recycles_after=recycle_flags(fs))
        rows.append(row)
    return rows


def column_restart(case, label):
    """Part 2's stated retry (run plan): T-101 from its start-up specifications (reflux ratio, distillate rate, overhead
    vapour rate, whose goals probe 11 wrote in phase B), then on its three final specifications again (probe 11's
    sequence, phases B and C: IsActive per spec, then cf.Run())."""
    cf = case.Flowsheet.Operations.Item(COLUMN).ColumnFlowsheet
    specs = cf.Specifications
    every = names(specs)
    out = {"goals": {n: safe(lambda n=n: plain(specs.Item(n).GoalValue)) for n in STARTUP_SPECS}}
    out["startup_active"] = {n: safe(lambda n=n: (setattr(specs.Item(n), "IsActive", n in STARTUP_SPECS), "ok")[1]) for n in every}
    out["startup"] = column_run(cf, case.Solver, f"{label}: start-up specifications")
    out["final_active"] = {n: safe(lambda n=n: (setattr(specs.Item(n), "IsActive", n in THREE_SPECS), "ok")[1]) for n in every}
    out["final"] = column_run(cf, case.Solver, f"{label}: final specifications")
    out["converged"] = out["final"]["converged"] is True and safe(lambda: products_known(case.Flowsheet)) is True
    return out


def column_duty(cf, name):
    """Probe 11's read: the duty in cf.EnergyStreams first, then in cf.FeedStreams."""
    q = safe(lambda: num(cf.EnergyStreams.Item(name).HeatFlow.GetValue("kW")))
    return q if not isinstance(q, dict) else safe(lambda: num(cf.FeedStreams.Item(name).HeatFlow.GetValue("kW")))


def set_sensitivities(fs, value, max_iterations):
    """Probe 11's: all six sensitivities and the iteration cap of both recycles, each with its read-back."""
    out = {}
    for name in RCYS:
        r = fs.Operations.Item(name)
        out[name] = {m: try_assign(r, m, value) for m in SENS_MEMBERS}
        out[name]["MaximumIterationsValue"] = try_assign(r, "MaximumIterationsValue", max_iterations)
    return out


def sensitivity_setting(recycles):
    """'tightened' when all six sensitivities of both recycles read 1, 'default' when they all read 10 (probe 13)."""
    values = set()
    for r in recycles.values():
        sens = r.get("sensitivities") if isinstance(r, dict) else None
        if not isinstance(sens, dict):
            return None
        values.update(fl(v) for v in sens.values())
    return {frozenset({1.0}): "tightened", frozenset({10.0}): "default"}.get(frozenset(values))


def all_converged(column, recycles, unknown):
    """T-101 converged, both recycles Converged (RecycleConvergence 1) and no stream unknown (probe 13)."""
    return column is True and all(isinstance(r, dict) and r.get("convergence") == 1 for r in recycles.values()) and unknown == []


# ------------------------------------------------------------------ the kinetic reaction (probe 10's add_kinetic)
def unit_key(units):
    return str(units).strip().lower().replace(" ", "")


def convert_a(a_si, order_sum, basis_units, rate_units, law):
    """A in kgmole/(m3 s) per (kPa or kgmole/m3)^order_sum -> A in the units the reaction reports (probe 10):
    A_RU = A_SI f_b^order_sum / f_r."""
    table = PRESSURE_KPA if law == "partial_pressure" else CONC_KGMOLE_M3
    f_b, f_r = table.get(unit_key(basis_units)), RATE_KGMOLE_M3_S.get(unit_key(rate_units))
    if f_b is None or f_r is None:
        return None, {"converted": False, "why": f"units not understood: {basis_units!r} / {rate_units!r}"}
    return a_si * f_b**order_sum / f_r, {"converted": True, "f_basis": f_b, "f_rate": f_r, "order_sum": order_sum}


def read_param(obj, member):
    """A parameter read back: a plain double on V11 (probe 10)."""
    try:
        raw = getattr(obj, member)
    except Exception as error:
        return {"error": err(error)}
    return {"plain": raw} if isinstance(raw, (bool, int, float, str)) else {"kind": type(raw).__name__, "Value": safe(lambda: float(raw.Value))}


def set_param(obj, member, value):
    """Direct assignment (a plain double on V11, probe 10), with its read-back."""
    out = {"value": value}
    try:
        setattr(obj, member, value)
        out["assign"] = "ok"
    except Exception as error:
        out["assign"] = err(error)
    out["readback"] = read_param(obj, member)
    return out


def param_ok(result, value, rel=1e-9):
    back = result.get("readback", {}).get("plain") if isinstance(result.get("readback"), dict) else None
    return result.get("assign") == "ok" and fl(back) is not None and abs(fl(back) - value) <= rel * max(1.0, abs(value))


def read_kinetic(rxn):
    """Probe 10's read of a kinetic reaction."""
    r = {}
    for m in ("Basis", "BasisUnits", "RateUnits", "ReactionPhase", "BaseComponent"):
        v = safe(lambda m=m: getattr(rxn, m))
        r[m] = v if isinstance(v, dict) else plain(v)
    for m in ("ReactantStoichCoefValue", "ComponentForwardOrderValue", "ComponentReverseOrderValue"):
        r[m] = safe(lambda m=m: [float(x) for x in getattr(rxn, m)])
    for m in ("ForwardFrequencyFactor", "ForwardActivationEnergy", "ForwardTemperatureExponent", "ReverseFrequencyFactor", "ReverseActivationEnergy",
              "ReverseTemperatureExponent", "HeatOfReactionValue"):
        r[m] = read_param(rxn, m)
    return r


def vector_ok(result, value):
    back = result.get("readback")
    return ok(result) and isinstance(back, list) and len(back) == len(value) and all(fl(a) is not None and abs(fl(a) - b) < 1e-12 for a, b in zip(back, value))


def write_law(rxn, law):
    """The law's basis, A (in the units the reaction then reports), E, beta and the reverse terms (A' = 0, E' = E,
    beta' = 0: probe 10, run 2, found that the reactor solves once E' is written), the phase last (probe 10: writing
    the reverse terms is reported to reset it). Returns the record and whether every write read back."""
    spec = LAWS[law]
    out = {"law": law, "note": spec["note"]}
    # FIRST EXECUTION (law "concentration"): Basis 3 on a vapour-phase reaction that is solved. Basis 3 is the default
    # after activation (facts file section 12) and Basis 2 is the verified write (P10)
    out["basis"] = {"value": spec["basis"], "member": spec["basis_member"], **try_assign(rxn, "Basis", spec["basis"])}
    units = {"BasisUnits": safe(lambda: str(rxn.BasisUnits)), "RateUnits": safe(lambda: str(rxn.RateUnits))}
    out["units_reported"] = units
    a_ru, out["A_conversion"] = convert_a(spec["A"], sum(FWD), units["BasisUnits"], units["RateUnits"], law)
    good = ok(out["basis"]) and fl(out["basis"]["readback"]) == float(spec["basis"]) and a_ru is not None
    if a_ru is None:  # A cannot be written in units the probe does not understand: nothing more is written
        return out, False
    writes = (("ForwardFrequencyFactor", a_ru), ("ForwardActivationEnergy", E_KJ), ("ForwardTemperatureExponent", spec["beta"]),
              ("ReverseFrequencyFactor", 0.0), ("ReverseActivationEnergy", E_KJ), ("ReverseTemperatureExponent", 0.0))
    for member, value in writes:
        # FIRST EXECUTION (law "partial_pressure" only): ForwardTemperatureExponent -1.5
        out[member] = set_param(rxn, member, value)
        good = good and param_ok(out[member], value)
    out["phase"] = {"value": VAPOUR, **try_assign(rxn, "ReactionPhase", VAPOUR)}
    good = good and ok(out["phase"]) and fl(out["phase"]["readback"]) == float(VAPOUR)
    return out, good


def add_kinetic(rpm, rset, law):
    """Probe 10's order: reactants, stoichiometry and orders; activation in the set; the orders read again (and written
    again if the activation changed them); then the law (write_law)."""
    out = {"name": CAT_RXN, "set": safe(lambda: str(rset.name))}
    rxn = rpm.Reactions.Add(CAT_RXN, "kineticrxn")
    for comp in REACTANTS:
        rxn.Reactants.Add(comp)
    out["stoich"] = try_assign(rxn, "ReactantStoichCoefValue", STOICH)
    out["fwd"] = try_assign(rxn, "ComponentForwardOrderValue", FWD)
    out["rev"] = try_assign(rxn, "ComponentReverseOrderValue", REV)
    out["activated"] = safe(lambda: (rset.ActiveReactions.Add(CAT_RXN), "ok")[1])
    after = read_kinetic(rxn)
    out["defaults_after_activation"] = after
    for key, member, value in (("fwd_again", "ComponentForwardOrderValue", FWD), ("rev_again", "ComponentReverseOrderValue", REV)):
        back = after.get(member)
        if not (isinstance(back, list) and len(back) == len(value) and all(abs(a - b) < 1e-12 for a, b in zip(back, value))):
            out[key] = try_assign(rxn, member, value)
    out["law"], out["law_ok"] = write_law(rxn, law)
    orders, vectors_ok = {}, True
    for key, member, value in (("stoich", "ReactantStoichCoefValue", STOICH), ("fwd", "ComponentForwardOrderValue", FWD), ("rev", "ComponentReverseOrderValue", REV)):
        orders[key] = safe(lambda member=member: [float(x) for x in getattr(rxn, member)])
        vectors_ok = vectors_ok and isinstance(orders[key], list) and len(orders[key]) == len(value) and all(abs(a - b) < 1e-12 for a, b in zip(orders[key], value))
    out["vectors_read_back"] = orders
    # the reaction's build (stoichiometry, orders, activation) apart from its law (basis, A, E, beta, the reverse terms,
    # the phase): part 0 tries the other basis only when the law alone failed
    out["build_ok"] = vectors_ok and ok(out["activated"])
    out["all_writes_read_back"] = out["build_ok"] and out["law_ok"]
    return rxn, out


# ------------------------------------------------------------------ geometry of a bed
def bed_volume(length):
    return math.pi / 4.0 * D_BED**2 * length


def bed_length(volume):
    return volume / (math.pi / 4.0 * D_BED**2)


def bed_geometry(op, volume):
    """Probe 10's PFR sizing: the tube length at the fixed diameter (decision A2), the diameter, one tube, a pressure
    drop the user specifies (type 0) of 50 kPa. FIRST EXECUTION on the beds of R-101: TubeLengthValue."""
    out = {"defaults": {m: safe(lambda m=m: plain(getattr(op, m))) for m in PFR_SETTINGS}}
    length = bed_length(volume)
    out["TubeLengthValue"] = try_assign(op, "TubeLengthValue", length)
    out["TubeDiameterValue"] = try_assign(op, "TubeDiameterValue", D_BED)
    if num(out["defaults"].get("NumberOfTubes")) != 1.0:
        out["NumberOfTubes"] = try_assign(op, "NumberOfTubes", 1.0)
    if out["defaults"].get("PressureDropType") != 0:
        out["PressureDropType"] = try_assign(op, "PressureDropType", 0)
    out["PressureDropValue"] = try_assign(op, "PressureDropValue", DP_BED)
    out["L_written"], out["V_asked_m3"] = length, volume
    good = all(ok(out[k]) for k in ("TubeLengthValue", "TubeDiameterValue", "PressureDropValue")) and all(ok(out[k]) for k in ("NumberOfTubes", "PressureDropType") if k in out)
    return out, good


def bed_reading(fs, comps, name):
    """One bed as it reads: geometry, settings, set, connections (AttachedFeeds and AttachedProducts, which probe 10 read
    on its PFR and the fork's builds read on every unit, docs/HYSYS_COM_FACTS.md section 2; the product through Product,
    verified, P10), inlet and outlet."""
    S, O = fs.MaterialStreams, fs.Operations
    op = O.Item(name)
    feeds = safe(lambda: names(op.AttachedFeeds))
    product = safe(lambda: str(op.Product.name))
    out = {
        "V_m3": safe(lambda: num(op.TotalVolume.GetValue("m3"))), "L_m": safe(lambda: num(op.TubeLengthValue)), "D_m": safe(lambda: num(op.TubeDiameterValue)),
        "dP_kPa": safe(lambda: num(op.PressureDropValue)), "segments": safe(lambda: num(op.NumberOfSegments)), "void_fraction": safe(lambda: num(op.VoidFraction)),
        "tubes": safe(lambda: num(op.NumberOfTubes)), "reaction_set": safe(lambda: str(op.ReactionSet.name)), "heat_flow_kW": safe(lambda: num(op.HeatFlow.GetValue("kW"))),
        "attached_feeds": feeds, "attached_products": safe(lambda: names(op.AttachedProducts)), "product": product,
    }
    inlet = {BED1: HEATED, BED2: BED2_IN}[name]
    outlet = {BED1: BED1_OUT, BED2: EFFLUENT}[name]
    out["inlet"] = safe(lambda: stream_state(S.Item(inlet), comps))
    out["outlet"] = safe(lambda: stream_state(S.Item(outlet), comps))
    t_in, t_out = (fl(out[k].get("T_C")) if isinstance(out[k], dict) else None for k in ("inlet", "outlet"))
    out["T_in_C"], out["T_out_C"] = t_in, t_out
    a = fl(out["inlet"]["flows_kgmole_h"].get("Toluene")) if known_state(out["inlet"]) else None
    b = fl(out["outlet"]["flows_kgmole_h"].get("Toluene")) if known_state(out["outlet"]) else None
    out["X_own"] = None if a is None or b is None or a <= 0 else (a - b) / a
    return out


def mixer_reading(fs, comps):
    op = fs.Operations.Item(MIXER)
    return {"attached_feeds": safe(lambda: names(op.AttachedFeeds)), "attached_products": safe(lambda: names(op.AttachedProducts)),
            "product": safe(lambda: str(op.Product.name)), "outlet": safe(lambda: stream_state(fs.MaterialStreams.Item(BED2_IN), comps))}


def exit_temperature(case, name):
    return num(case.Flowsheet.MaterialStreams.Item({BED1: BED1_OUT, BED2: EFFLUENT}[name]).Temperature.GetValue("C"))


# ------------------------------------------------------------------ snapshot, effects, comparisons
def reflux(cf):
    """Probe 11's definitions (compare_turton): L, D and the vent are the current values of the inactive specs Reflux
    Rate, Distillate Rate and Ovhd Vap Rate, read in kgmole/s; HYSYS's own Reflux Ratio is L/(D + vent)."""
    def kmol_h(name):
        v = fl(safe(lambda: plain(cf.Specifications.Item(name).CurrentValue)))
        return None if v is None else v * 3600.0

    L, D, vent = kmol_h("Reflux Rate"), kmol_h("Distillate Rate"), kmol_h("Ovhd Vap Rate")
    return {"reflux_kmol_h": L, "distillate_kmol_h": D, "vent_kmol_h": vent, "hysys_reflux_ratio": safe(lambda: plain(cf.Specifications.Item("Reflux Ratio").CurrentValue)),
            "L_over_D": L / D if None not in (L, D) and D > 0 else None, "L_over_D_plus_vent": L / (D + vent) if None not in (L, D, vent) and D + vent > 0 else None}


def snapshot(case, comps, label):
    """Every stream, every energy stream, the reactor (the PFR or the two beds and the mixer), the column, the recycles,
    the package (probe 11's snapshot, extended)."""
    fs = case.Flowsheet
    O = fs.Operations
    ops = safe(lambda: names(O))
    cf = O.Item(COLUMN).ColumnFlowsheet
    tray = cf.Operations.Item("Main Tower")
    duties = {n: safe(lambda n=n: num(fs.EnergyStreams.Item(n).HeatFlow.GetValue("kW"))) for n in names(fs.EnergyStreams)}
    for n in ("Q-Condenser", "Q-Reboiler"):  # column-internal (probe 11)
        duties[n] = column_duty(cf, n)
    reactor = {"conversion": safe(lambda: conversion(case, comps))}
    if isinstance(ops, list) and REACTOR in ops:
        r101 = O.Item(REACTOR)
        reactor.update(kind="one PFR (probe 11)", V_m3=safe(lambda: num(r101.TotalVolume.GetValue("m3"))), L_m=safe(lambda: num(r101.TubeLengthValue)),
                       D_m=safe(lambda: num(r101.TubeDiameterValue)), dP_kPa=safe(lambda: num(r101.PressureDropValue)), reaction_set=safe(lambda: str(r101.ReactionSet.name)))
    if isinstance(ops, list) and BED1 in ops and BED2 in ops:
        beds = {n: bed_reading(fs, comps, n) for n in (BED1, BED2)}
        v = [fl(beds[n]["V_m3"]) for n in (BED1, BED2)]
        reactor.update(kind="two catalytic beds and a mixer (decision 15 (1))", beds=beds, mixer=safe(lambda: mixer_reading(fs, comps)),
                       V_total_m3=None if None in v else v[0] + v[1])
    pkg = case.BasisManager.FluidPackages.Item(0)
    out = {
        "label": label, "components": comps, "operations": ops,
        "package": safe(lambda: str(pkg.PropertyPackageName)),
        "streams": {n: stream_state(fs.MaterialStreams.Item(n), comps) for n in names(fs.MaterialStreams)},
        "duties_kW": duties, "reactor": reactor,
        "column": {"converged": safe(lambda: bool(cf.CfsConverged)), "trays": safe(lambda: plain(tray.NumberOfTrays)), "feed_stages": safe(lambda: names(tray.FeedStages)),
                   "top_kPa": safe(lambda: num(tray.TopStagePressure.GetValue("kPa"))), "bottom_kPa": safe(lambda: num(tray.BottomStagePressure.GetValue("kPa"))),
                   "iterations": safe(lambda: plain(cf.CurrentIteration)), "cap": safe(lambda: plain(cf.MaximumIterations)),
                   "active": safe(lambda: names(cf.ActiveSpecifications)),
                   "specs": {n: {"type": safe(lambda n=n: str(cf.Specifications.Item(n).TypeName)), "active": safe(lambda n=n: plain(cf.Specifications.Item(n).IsActive)),
                                 "current": safe(lambda n=n: plain(cf.Specifications.Item(n).CurrentValue)), "goal": safe(lambda n=n: plain(cf.Specifications.Item(n).GoalValue))}
                             for n in names(cf.Specifications)},
                   "condenser_T_C": safe(lambda: num(cf.Operations.Item("Condenser").VesselTemperature.GetValue("C"))), "reflux": reflux(cf),
                   "products_known": safe(lambda: products_known(fs))},
        "recycles": {n: recycle_state(fs, n) for n in RCYS},
        "unknown_streams": safe(lambda: unknown_streams(fs)),
    }
    out["converged"] = all_converged(out["column"]["converged"], out["recycles"], out["unknown_streams"]) and out["column"]["products_known"] is True
    return out


def flat(snap):
    """The numbers of a snapshot under one key each: streams (T, P, flow, component flows), duties, the conversion, the
    bed exits and volumes, the column's reflux and its specs' current values."""
    out = {}
    for n, s in snap.get("streams", {}).items():
        if not isinstance(s, dict):
            continue
        for k in ("T_C", "P_kPa", "F_kgmole_h"):
            out[f"stream/{n}/{k}"] = fl(s.get(k))
        flows = s.get("flows_kgmole_h")
        if isinstance(flows, dict):
            for c, v in flows.items():
                out[f"stream/{n}/flow/{c}"] = fl(v)
    for n, q in snap.get("duties_kW", {}).items():
        out[f"duty/{n}"] = fl(q)
    reactor = snap.get("reactor", {})
    out["conversion"] = fl(reactor.get("conversion"))
    for n, b in (reactor.get("beds") or {}).items():
        for k in ("T_out_C", "V_m3", "L_m", "X_own"):
            out[f"bed/{n}/{k}"] = fl(b.get(k))
    col = snap.get("column", {})
    for k, v in (col.get("reflux") or {}).items():
        out[f"column/reflux/{k}"] = fl(v)
    for n, sp in (col.get("specs") or {}).items():
        if isinstance(sp, dict):
            v = fl(sp.get("current"))
            if sp.get("type") in FLOW_SPEC_TYPES:  # read in kgmole/s (probe 11): keyed in kgmole/h with the unit, as the streams are
                out[f"column/spec/{n} [kgmole/h]"] = None if v is None else v * 3600.0
            else:
                out[f"column/spec/{n}"] = v
    out["column/condenser_T_C"] = fl(col.get("condenser_T_C"))
    return out


def effect(before, after):
    """Every number that both snapshots read: [before, after, after - before]."""
    a, b = flat(before), flat(after)
    return {k: [a[k], b[k], b[k] - a[k]] for k in sorted(set(a) & set(b)) if a[k] is not None and b[k] is not None}


def compare_turton(snap, record):
    """Probe 11's comparison with Turton's Tables 1.5 and 1.7, with Turton's values as probe 11 recorded them."""
    turton = record["turton"]
    rows = {}
    for sid, t in turton["streams"].items():
        s = snap["streams"].get(t["stream"], {})
        mine = s.get("flows_kgmole_h") if isinstance(s.get("flows_kgmole_h"), dict) else {}
        p = fl(s.get("P_kPa"))
        rows[sid] = {"stream": t["stream"], "T_C": [t["T_C"], s.get("T_C")], "P_bar": [t["P_bar"], None if p is None else p / 100.0],
                     "F_kgmole_h": [t["F_kgmole_h"], s.get("F_kgmole_h")], "flows": {c: [t["flows"].get(c, 0.0), mine.get(c)] for c in snap["components"]}}
    duties = {k: [v, snap["duties_kW"].get(k)] for k, v in turton["duties_kW"].items()}
    v = fl(snap["reactor"].get("V_total_m3"))
    R101 = turton["R101"]
    reactor = {"turton_R101": R101, "V_beds_m3": v, "ratio_to_catalyst_bed": None if v is None else v / R101["catalyst_bed_m3"],
               "ratio_to_vessel": None if v is None else v / R101["vessel_m3"],
               "note": "Problem 13.11's two beds, each sized to 655 C at its exit, against Table 1.7's 10 m catalyst bed (41.5 m3 at the vessel diameter): a reference gap (W3)"}
    rf = snap["column"]["reflux"]
    return {"streams": rows, "duties_kW": duties, "reactor": reactor,
            "reflux": {**rf, "turton_L_over_D": turton["L_over_D"], "note": "Turton's 1.75 is L/D on 42 real trays; T-101 here has 25 stages (42 trays at 0.6)"},
            "conversion": {"turton_per_pass": 0.75, "this_oracle": snap["reactor"].get("conversion"),
                           "note": "Problem 13.11's design rule gives the conversion as a result; Turton's 75 % is a reference gap (W3)"}}


def compare_probe11(snap, record):
    """The new oracle against the probe-11 oracle: every number both read."""
    old = record["snapshot"]
    return {"note": "the probe-11 oracle (W12's basis: one thermal PFR at 198.85 m3, Peng-Robinson, V-103 at 3.0 bar, 42 stages) against this oracle",
            "readings": effect(old, snap), "V_m3": [old["reactor"].get("V_m3"), snap["reactor"].get("V_total_m3")]}


# ------------------------------------------------------------------ part 0: the catalytic law in a standalone PFR
def add_case(app, name):
    """SimulationCases.Add, retried (probe 10: right after DispatchEx it can refuse for a while)."""
    for attempt in range(12):
        try:
            return app.SimulationCases.Add(name)
        except Exception as error:
            rec("SimulationCases.Add", attempt=attempt, error=err(error))
            time.sleep(5)
    raise RuntimeError("SimulationCases.Add failed 12 times")


def molar_density_Z(s):
    """UNVERIFIED MEMBER (read): MolarDensity of a stream; Z = P / (rho R T), the factor by which HYSYS's concentration
    basis on SRK differs from the module's ideal gas (part 0's check of that basis uses it). A read that fails, or a Z
    outside Z_WINDOW, is not used (Z None) and says which ("read": False, or "Z_read" outside the window)."""
    rho = safe(lambda: num(s.MolarDensity.GetValue("kgmole/m3")))
    T, P = safe(lambda: num(s.Temperature.GetValue("C"))), safe(lambda: num(s.Pressure.GetValue("kPa")))
    out = {"rho_kgmole_m3": rho, "read": bool(fl(rho)), "Z_read": None, "Z": None}
    if fl(rho) and fl(T) is not None and fl(P) is not None:
        out["Z_read"] = fl(P) / (fl(rho) * R_GAS * (fl(T) + 273.15))
        if Z_WINDOW[0] <= out["Z_read"] <= Z_WINDOW[1]:
            out["Z"] = out["Z_read"]
    return out


def part0_prediction(record, volume, factor):
    """The module's bed at part 0's feed and volume, with A x factor."""
    rx, reaction = module(factor)
    return bed_prediction(rx, reaction, to_stream(rx, record["heated"]), volume)


def part0_reading(case, comps, op):
    fs = case.Flowsheet
    feed, out = fs.MaterialStreams.Item(HEATED), fs.MaterialStreams.Item(BED1_OUT)
    a, b = stream_state(feed, comps), stream_state(out, comps)
    ta, tb = fl(a["flows_kgmole_h"].get("Toluene")) if known_state(a) else None, fl(b["flows_kgmole_h"].get("Toluene")) if known_state(b) else None
    return {"feed": a, "outlet": b, "T_out_C": fl(b.get("T_C")), "P_out_kPa": fl(b.get("P_kPa")), "X_own": None if ta is None or tb is None or ta <= 0 else (ta - tb) / ta,
            "V_m3": safe(lambda: num(op.TotalVolume.GetValue("m3"))), "L_m": safe(lambda: num(op.TubeLengthValue)), "segments": safe(lambda: num(op.NumberOfSegments)),
            "void_fraction": safe(lambda: num(op.VoidFraction)), "reaction_set": safe(lambda: str(op.ReactionSet.name)), "heat_flow_kW": safe(lambda: num(op.HeatFlow.GetValue("kW"))),
            "Z_feed": molar_density_Z(feed), "Z_outlet": molar_density_Z(out)}


def part0_verdict(reading, pred):
    t, x = reading["T_out_C"], reading["X_own"]
    out = {"T_out_C": t, "T_module_C": pred["T_out_C"], "X_own": x, "X_module": pred["X_own"],
           "dT_K": None if t is None else t - pred["T_out_C"], "dX": None if x is None else x - pred["X_own"], "tolerance": {"K": PART0_TOL_K, "X": PART0_TOL_X}}
    out["pass"] = t is not None and x is not None and abs(out["dT_K"]) <= PART0_TOL_K and abs(out["dX"]) <= PART0_TOL_X
    return out


def part0_try(case, comps, op, law, pred, record, law_record):
    """One solve of part 0's PFR on one basis, judged against the module. AMENDMENT (review of 2026-11-27): on SRK the
    concentration basis takes the package's vapour density, so it is judged against the module with A x Zbar^-1.5 as
    well as at Z = 1, and passes on either (a units error is a factor of R^1.5 = 24 or more, and fails both); the
    partial-pressure basis does not depend on Z and is judged against the module as it is."""
    solve = resolve(case, f"part 0, {law} basis")
    reading = part0_reading(case, comps, op)
    ideal = part0_verdict(reading, pred)
    out = {"law": law, "solve_s": solve["total_s"], "units": law_record.get("units_reported"), "A_written": (law_record.get("ForwardFrequencyFactor") or {}).get("value"),
           "A_conversion": law_record.get("A_conversion"), "void_fraction": reading["void_fraction"], "segments": reading["segments"], "V_m3": reading["V_m3"],
           "Z_feed": reading["Z_feed"].get("Z"), "Z_outlet": reading["Z_outlet"].get("Z"), "at_Z_1": ideal}
    if law == "concentration":
        reads = {"feed": reading["Z_feed"], "outlet": reading["Z_outlet"]}
        used = {k: r["Z"] for k, r in reads.items() if fl(r.get("Z")) is not None}
        if used:
            zbar, z_from = sum(used.values()) / len(used), f"HYSYS MolarDensity ({' and '.join(used)})"
        else:
            why = "; ".join(f"{k}: {'not read' if not r.get('read') else 'read, Z ' + format(r.get('Z_read') or 0.0, '.5f') + ' outside ' + str(Z_WINDOW)}"
                            for k, r in reads.items())
            zbar, z_from = DESK_Z_SRK, f"the desk SRK value (MolarDensity {why})"
        out["Z_reads"] = reads
        corrected = part0_verdict(reading, part0_prediction(record, pred["V_m3"], zbar**-1.5))
        out.update(Zbar=zbar, Z_from=z_from, at_Zbar=corrected, passed_on="Zbar" if corrected["pass"] else ("Z = 1" if ideal["pass"] else None))
    else:
        out["passed_on"] = "Z does not enter (partial pressures)" if ideal["pass"] else None
    out["pass"] = out["passed_on"] is not None
    rec("0.solve", **out, solve=solve, reading=reading)
    return out


def part0(session, record, prediction, summary):
    """The catalytic law in a standalone PFR first (run plan, part 0). Both bases are solved and recorded; returns the
    law the oracle takes (the concentration basis if it passed, else the partial-pressure basis if that passed); Stop
    if neither did."""
    out = summary["part_0"]
    out["status"] = "started"
    pred = prediction["part0"]
    feed = record["heated"]
    case = add_case(session.app, f"probe14_part0_{STAMP}")
    try:
        bm = case.BasisManager
        bm.StartBasisChange()
        try:
            pkg = bm.FluidPackages.Add()
            # FIRST EXECUTION: PropertyPackageName = "SRK" on a new package (P10 wrote "PengRob" on a new package)
            package = try_assign(pkg, "PropertyPackageName", PACKAGE)
            added = {c: safe(lambda c=c: (pkg.Components.Add(c), "ok")[1]) for c in PART0_COMPONENTS}
            comps = names(pkg.Components)
            rpm = bm.ReactionPackageManager
            rset = rpm.ReactionSets.Add(CAT_SET)
            rxn, kinetic = add_kinetic(rpm, rset, "concentration")
            assoc = safe(lambda: (rset.AssociateFluidPackage(pkg), "ok")[1])
        finally:
            bm.EndBasisChange()
        package_name = safe(lambda: str(pkg.PropertyPackageName))
        package_sets = safe(lambda: names(pkg.ReactionPackage.ReactionSets))  # the association, read back (P2)
        build = {"package": package, "package_name": package_name, "components_added": added, "components": comps, "kinetic": kinetic, "associate": assoc,
                 "package_sets": package_sets, "reaction_read_after_basis_change": read_kinetic(rxn)}
        rec("0.basis", **build)
        out.update(package_write=package, package_readback=package_name)
        if not is_srk(package, package_name):
            out["status"] = "failed: the new package does not read SRK"
            raise Stop(f"part 0: the new package reads {package_name!r} after the write of {PACKAGE!r} ({package.get('write')}); nothing is judged on it")
        if sorted(comps) != sorted(PART0_COMPONENTS):
            out["status"] = "failed: the components"
            raise Stop(f"part 0: the package's components read {comps}")
        if not (ok(assoc) and isinstance(package_sets, list) and CAT_SET in package_sets):
            out["status"] = "failed: the catalytic set's association"
            raise Stop(f"part 0: the catalytic set does not read as associated with the package (AssociateFluidPackage {assoc}, the package's sets {package_sets})")
        if not kinetic["build_ok"]:
            out["status"] = "failed: the reaction's build"
            raise Stop("part 0: the kinetic reaction's stoichiometry, orders or activation did not read back (the log has each); no basis is judged on it")

        case.Solver.CanSolve = False
        fs = case.Flowsheet
        S, O = fs.MaterialStreams, fs.Operations
        s_feed = S.Add(HEATED)
        total = sum(feed["flows"].values())
        x = [feed["flows"].get(c, 0.0) / total for c in comps]
        writes = {"T": safe(lambda: (s_feed.Temperature.SetValue(feed["T_C"], "C"), "ok")[1]), "P": safe(lambda: (s_feed.Pressure.SetValue(feed["P_kPa"], "kPa"), "ok")[1]),
                  "F": safe(lambda: (s_feed.MolarFlow.SetValue(total, "kgmole/h"), "ok")[1]), "x": safe(lambda: (s_feed.ComponentMolarFraction.SetValues(x, ""), "ok")[1])}
        s_out = S.Add(BED1_OUT)
        op = O.Add(BED1, "pfreactorop")
        attach = {"feed": safe(lambda: (op.Feeds.Add(s_feed), "ok")[1]), "product": try_assign(op, "Product", s_out), "set": try_assign(op, "ReactionSet", rset)}
        attach["set_name"] = safe(lambda: str(op.ReactionSet.name))
        geometry, geometry_ok = bed_geometry(op, pred["V_m3"])
        rec("0.flowsheet", feed_writes=writes, feed={"T_C": feed["T_C"], "P_kPa": feed["P_kPa"], "F_kgmole_h": total, "x": dict(zip(comps, x))}, attach=attach,
            geometry=geometry, geometry_ok=geometry_ok)
        if not (all(ok(v) for v in writes.values()) and ok(attach["feed"]) and ok(attach["product"]) and ok(attach["set"]) and geometry_ok):
            out["status"] = "failed: the standalone PFR's build"
            raise Stop("part 0: a write of the standalone PFR's build did not return or read back (the log has each)")

        # 1. the concentration basis, as built (a law whose writes did not read back is recorded as failed and not solved)
        tries = out["tries"] = []
        if kinetic["law_ok"]:
            tries.append(part0_try(case, comps, op, "concentration", pred, record, kinetic["law"]))
        else:
            tries.append({"law": "concentration", "pass": False, "why": "a write of the law did not read back (the log has each)", "units": kinetic["law"].get("units_reported")})
        write_json(PATHS["summary"], summary)
        # 2. the partial-pressure basis, always (AMENDMENT: both are recorded), in the same reaction, through a fresh
        #    handle; an error here is recorded as this try's failure and does not undo a concentration basis that passed
        good = False
        try:
            held = hold(case)
            bm.StartBasisChange()
            try:
                # FIRST EXECUTION: Basis 3 -> 2 and ForwardTemperatureExponent -1.5 on a solved reaction, in a second basis change
                rewritten, good = write_law(bm.ReactionPackageManager.Reactions.Item(CAT_RXN), "partial_pressure")
            finally:
                bm.EndBasisChange()
            rec("0.rewrite", can_solve_held=held, law="partial_pressure", record=rewritten, all_writes_read_back=good,
                reaction=read_kinetic(bm.ReactionPackageManager.Reactions.Item(CAT_RXN)))
            if good:
                tries.append(part0_try(case, comps, op, "partial_pressure", pred, record, rewritten))
            else:
                tries.append({"law": "partial_pressure", "pass": False, "why": "a write of the law did not read back (the log has each)", "units": rewritten.get("units_reported")})
        except Exception:
            tb = traceback.format_exc()
            rec("0.rewrite_error", traceback=tb[-2000:])
            tries.append({"law": "partial_pressure", "pass": False, "why": f"an error: {tb[-600:]}"})
        passed = next((t["law"] for t in tries if t.get("pass")), None)
        out.update(law=passed, prediction=pred,
                   case_holds="partial_pressure" if good else "the concentration law, or a partly written partial-pressure law (the rewrite did not complete; the log has it)")
        try:  # for the record only (git-ignored *.hsc): a failed save is logged and does not end the run
            out["saved"] = save_case(case, PATHS["part0"], "0.save")
        except Exception as error:
            out["saved"] = {"error": f"{type(error).__name__}: {err(error)}"}
            rec("0.save_failed", **out["saved"])
        if passed is None:
            raised = [t["law"] for t in tries if str(t.get("why", "")).startswith("an error")]
            how = f"; the {' and the '.join(raised)} try raised (0.rewrite_error has the traceback)" if raised else ""
            out["status"] = f"failed: the law matched the module on neither basis{how}; the flowsheet was not touched"
            raise Stop(f"part 0: the catalytic law matched the module on neither basis{how} (the run plan: stop before the flowsheet is touched)")
        out["status"] = "completed"
        return passed
    finally:
        close_case(None, case, "part 0's case")
        write_json(PATHS["summary"], summary)


def save_case(case, path, label):
    """SaveAs with the solver free, the file awaited (probe 11's save, without its fallback to SaveCopyAs and without
    removing an existing file: a file at the path is refused)."""
    if os.path.exists(path):
        raise RuntimeError(f"refusing to save over {path}")
    case.Solver.CanSolve = True
    idle = wait_idle(case.Solver)
    out = {"path": path, "idle_s": idle}
    try:
        case.SaveAs(path)
        out["SaveAs"] = "returned"
    except Exception as error:
        out["SaveAs"] = err(error)
    t = time.time()
    while time.time() - t < 10 and not os.path.exists(path):
        time.sleep(0.25)
    out["size"] = os.path.getsize(path) if os.path.exists(path) else None
    rec(label, **out)
    if out["size"] is None:
        raise RuntimeError(f"SaveAs wrote no file at {path}")
    return out


# ------------------------------------------------------------------ parts 1 to 4: the old reactor at the new basis
def part1(session, record, summary):
    out = summary["part_1"]
    out["status"] = "started"
    path = work_copy(PATHS["oracle11"], APP["sha11_before"], "main")
    case = open_work(session, path, "work copy: the probe-11 oracle as saved")
    comps = names(case.BasisManager.FluidPackages.Item(0).Components)  # probe 11, phase_b
    snap = snapshot(case, comps, "1: the probe-11 oracle as saved")
    x = fl(snap["reactor"].get("conversion"))
    checks = {"components_as_recorded": comps == record["components"], "conversion": x, "conversion_record": record["X"],
              "conversion_within_tolerance": x is not None and abs(x - record["X"]) <= record["tolerance"]["tightened"],
              "trays": snap["column"]["trays"], "feed_stages": snap["column"]["feed_stages"], "converged": snap["converged"],
              "sensitivity_setting": sensitivity_setting(snap["recycles"]), "package": snap["package"]}
    rec("1.as_saved", **checks, snapshot=snap)
    out.update(checks=checks, snapshot=snap, copy=os.path.basename(path), status="completed")
    if not (checks["components_as_recorded"] and x is not None and snap["converged"] and snap["column"]["trays"] == record["trays"]
            and checks["conversion_within_tolerance"] and snap["column"]["feed_stages"] == record["feed_stages"]):
        out["status"] = "failed"
        raise Stop("part 1: the work copy does not read as the probe-11 oracle was saved (the log has the snapshot)")
    return case, comps


def after_release(case, comps, label, run_column=False, follow_up=True):
    """The common end of a step: T-101 (cf.Run() when asked, else only when needed, as E1 runs it; nothing when
    ``follow_up`` is False), the recycles given up to two more passes (settle), the state read."""
    fs = case.Flowsheet
    cf = fs.Operations.Item(COLUMN).ColumnFlowsheet
    if run_column:
        run = column_run(cf, case.Solver, f"cf.Run() ({label})")
    else:
        run = column_follow_up(case, label) if follow_up else None
    passes = settle(case, label)
    state = {"column": safe(lambda: bool(cf.CfsConverged)), "products_known": safe(lambda: products_known(fs)), "recycles": recycle_flags(fs),
             "unknown": safe(lambda: unknown_streams(fs)), "conversion": safe(lambda: conversion(case, comps))}
    state["converged"] = state["column"] is True and state["products_known"] is True and all(v == 1 for v in state["recycles"].values()) and state["unknown"] == []
    return {"column_run": run, "extra_passes": passes, "state": state}


def part2(case, comps, summary):
    """The property package to SRK (decision 15 (5)), inside one basis change on the live package (probe 12's way)."""
    out = summary["part_2"]
    out["status"] = "started"
    bm = case.BasisManager
    pkg = bm.FluidPackages.Item(0)
    fs = case.Flowsheet
    r101 = fs.Operations.Item(REACTOR)
    before = {"package": safe(lambda: str(pkg.PropertyPackageName)), "components": safe(lambda: names(pkg.Components)),
              "package_sets": safe(lambda: names(pkg.ReactionPackage.ReactionSets)), "R-101_set": safe(lambda: str(r101.ReactionSet.name))}
    held = hold(case)
    try:
        bm.StartBasisChange()
        try:
            # FIRST EXECUTION: PropertyPackageName on the converged closed-loop case (P12 wrote "NRTL" on an unsolved case)
            write = try_assign(pkg, "PropertyPackageName", PACKAGE)
        finally:
            bm.EndBasisChange()
        after = {"package": safe(lambda: str(pkg.PropertyPackageName)), "components": safe(lambda: names(pkg.Components)),
                 "package_sets": safe(lambda: names(pkg.ReactionPackage.ReactionSets)), "R-101_set": safe(lambda: str(r101.ReactionSet.name)),
                 "thermal_reaction": safe(lambda: read_kinetic(bm.ReactionPackageManager.Reactions.Item(OLD_RXN)))}
    finally:
        release = resolve(case, "the package switched to SRK")
    # the plan's order: the name read back and the association checked before T-101 is run
    name = after["package"] if isinstance(after["package"], str) else None
    switched = is_srk(write, name) and name != before["package"]
    associated = isinstance(after["package_sets"], list) and OLD_SET in after["package_sets"] and after["package_sets"] == before["package_sets"]
    out.update(before=before, write=write, after=after, switched=switched, associated=associated, release=release)
    problem = None
    if not switched:
        problem = f"part 2: the package reads {after['package']!r} after the write of {PACKAGE!r}"
    elif not associated:
        problem = f"part 2: the package's reaction sets read {after['package_sets']} after the switch, against {before['package_sets']} before it"
    elif after["R-101_set"] != before["R-101_set"] or after["components"] != before["components"]:
        problem = "part 2: the switch changed the components or R-101's reaction set (the log has both reads)"
    if problem:
        rec("2.srk", can_solve_held=held, before=before, write=write, after=after, switched=switched, associated=associated, release=release, stopped=problem)
        out["status"] = "failed"
        raise Stop(problem)
    end = after_release(case, comps, "SRK", run_column=True)
    retry = None
    if end["state"]["column"] is not True or end["state"]["products_known"] is not True:
        retry = column_restart(case, "SRK")  # the stated retry of part 2: one, from the start-up specifications
        end = after_release(case, comps, "SRK, after the start-up retry", follow_up=False)  # no second column run: one retry
    rec("2.srk", can_solve_held=held, before=before, write=write, after=after, switched=switched, associated=associated, release=release, retry=retry, **end)
    snap = snapshot(case, comps, "2: SRK at the old reactor")
    out.update(retry=retry, end=end, snapshot=snap, effect=effect(summary["part_1"]["snapshot"], snap), status="completed")
    if not snap["converged"]:
        how = "after the stated retry" if retry is not None else "(T-101 converged, so the column's retry was not run)"
        out["status"] = f"failed: not converged on SRK {how}"
        raise Stop(f"part 2: the flowsheet did not converge on SRK {how}")
    return name


def part3(case, comps, summary):
    """V-103 at 2.8 bar (decision 15 (6)): VesselPressureDrop = the pressure of V-102's liquid - 280 kPa (probe 11 wrote
    2090 kPa for 300 kPa)."""
    out = summary["part_3"]
    out["status"] = "started"
    fs = case.Flowsheet
    S, O = fs.MaterialStreams, fs.Operations
    v103 = O.Item(V103)
    p_in = num(S.Item(V102_LIQUID).Pressure.GetValue("kPa"))
    if p_in is None or p_in <= V103_P:
        out["status"] = "failed"
        raise Stop(f"part 3: V-102's liquid reads {p_in} kPa")
    drop = p_in - V103_P
    before = {n: safe(lambda n=n: num(S.Item(n).Pressure.GetValue("kPa"))) for n in V103_OUTLETS}
    held = hold(case)
    try:
        write = safe(lambda: (v103.VesselPressureDrop.SetValue(drop, "kPa"), "ok")[1])
    finally:
        release = resolve(case, f"V-103 drop {drop:.4f} kPa")
    end = after_release(case, comps, "V-103 at 2.8 bar")
    outlets = {n: safe(lambda n=n: num(S.Item(n).Pressure.GetValue("kPa"))) for n in V103_OUTLETS}
    feed_P = safe(lambda: num(S.Item(COLUMN_FEED).Pressure.GetValue("kPa")))
    readback = safe(lambda: num(v103.VesselPressureDrop.GetValue("kPa")))  # UNVERIFIED MEMBER (read), logged only
    at_280 = all(fl(p) is not None and abs(fl(p) - V103_P) <= 1e-6 for p in outlets.values())
    rec("3.v103", V102_liquid_kPa=p_in, drop_kPa=drop, can_solve_held=held, write=write, drop_readback=readback, outlets_before=before, outlets=outlets, at_280=at_280,
        column_feed_kPa=feed_P, release=release, **end)
    snap = snapshot(case, comps, "3: V-103 at 2.8 bar")
    out.update(V102_liquid_kPa=p_in, drop_kPa=drop, write=write, drop_readback=readback, outlets=outlets, at_280=at_280, column_feed_kPa=feed_P, end=end, snapshot=snap,
               effect=effect(summary["part_2"]["snapshot"], snap),
               note="Column Feed leaves E-103 30 kPa below V-103, as the oracle's E-103 has it; logged, not changed", status="completed")
    if not (ok(write) and at_280):
        out["status"] = "failed"
        raise Stop("part 3: V-103's outlets do not read 280 kPa")
    if not snap["converged"]:
        out["status"] = "failed: not converged"
        raise Stop("part 3: the flowsheet did not converge with V-103 at 2.8 bar")


def recreate_feed(fs, col, cf, tray, e103, stage, t_feed, mode):
    """Probe 13's feed re-creation: DeleteFeedStream, AddFeedStream at the stage, E-103's ProductStream put back, and
    the 90 C written on the new stream (the specification goes with the deleted stream: probe 8, facts section 10)."""
    S = fs.MaterialStreams
    out = {"mode": mode, "stage": stage}
    out["delete_feed"] = safe(lambda: (tray.DeleteFeedStream(cf.FeedStreams.Item(COLUMN_FEED)), "ok")[1])
    out["stream_left_after_delete"] = safe(lambda: COLUMN_FEED in names(S))
    out["column_feed_left_after_delete"] = safe(lambda: COLUMN_FEED in names(col.AttachedFeeds))
    out["cf_feed_left_after_delete"] = safe(lambda: cf.FeedStreams.Item(COLUMN_FEED) is not None)  # an error here says: gone
    if out["stream_left_after_delete"] is True and out["column_feed_left_after_delete"] is True and out["cf_feed_left_after_delete"] is True:
        out["add_feed"] = "not attempted: Column Feed is still there by all three reads, so the delete did not happen"
        out["error"] = "the feed was not re-created"
        out["feed_stages_read_at_once"] = safe(lambda: names(tray.FeedStages))
        return out
    out["add_feed"] = safe(lambda: (tray.AddFeedStream(COLUMN_FEED, stage, False), "ok")[1])
    feeds = safe(lambda: names(col.AttachedFeeds))
    main = safe(lambda: names(S))
    out["column_feeds"] = feeds
    new = None
    if isinstance(main, list) and COLUMN_FEED in main:
        new = COLUMN_FEED
    elif isinstance(feeds, list):
        new = next((f for f in feeds if f.startswith(COLUMN_FEED)), None)
    out["new_feed"] = new
    stream = safe(lambda: S.Item(new)) if new else {"error": "no re-created feed stream found"}
    if isinstance(stream, dict):
        out["error"] = stream["error"]
    else:
        out["E-103 product"] = try_assign(e103, "ProductStream", stream)
        out["T"] = safe(lambda: (stream.Temperature.SetValue(t_feed, "C"), "ok")[1])
        out["T_readback"] = safe(lambda: num(stream.Temperature.GetValue("C")))
    out["feed_stages_read_at_once"] = safe(lambda: names(tray.FeedStages))
    return out


def keep_specs(cf, goals_opened):
    """Probe 13's: the three active specifications after a resize; re-activated only if the set changed, a goal written
    again only if it reads as another number."""
    specs = cf.Specifications
    out = {"active": safe(lambda: names(cf.ActiveSpecifications)), "goals": {n: safe(lambda n=n: plain(specs.Item(n).GoalValue)) for n in THREE_SPECS}}
    if not (isinstance(out["active"], list) and set(out["active"]) == set(THREE_SPECS)):
        every = safe(lambda: names(specs))
        out["reactivated"] = {n: safe(lambda n=n: (setattr(specs.Item(n), "IsActive", n in THREE_SPECS), "ok")[1]) for n in every} if isinstance(every, list) else every
        out["active_after"] = safe(lambda: names(cf.ActiveSpecifications))
    rewritten = {}
    for n in THREE_SPECS:
        g, g0 = fl(out["goals"][n]), fl(goals_opened.get(n))
        if g is None or g0 is None or abs(g - g0) <= 1e-9:
            continue
        if n == "Condenser Temperature":  # with units: Goal.SetValue (probe 11, phase C)
            rewritten[n] = safe(lambda n=n, g0=g0: (specs.Item(n).Goal.SetValue(g0, "C"), "ok")[1])
        else:
            rewritten[n] = safe(lambda n=n, g0=g0: (setattr(specs.Item(n), "GoalValue", g0), "ok")[1])
    if rewritten:
        out["goals_rewritten"] = rewritten
        out["goals_after"] = {n: safe(lambda n=n: plain(specs.Item(n).GoalValue)) for n in THREE_SPECS}
    return out


def write_pressures(tray, p_top, p_bottom):
    """Both stage pressures of T-101 written again (a resize can erase one: probe 12), each with its read-back."""
    out = {}
    for key, member, value in (("top", "TopStagePressure", p_top), ("bottom", "BottomStagePressure", p_bottom)):
        out[key] = safe(lambda member=member, value=value: (getattr(tray, member).SetValue(value, "kPa"), "ok")[1])
        out[key + "_readback"] = safe(lambda member=member: num(getattr(tray, member).GetValue("kPa")))
    return out


def part4(case, comps, summary):
    """T-101 at 25 stages with the feed at stage 12 (decision 15 (3)), as probe 13 resized it on the converged case."""
    out = summary["part_4"]
    out["status"] = "started"
    fs = case.Flowsheet
    S, O = fs.MaterialStreams, fs.Operations
    col = O.Item(COLUMN)
    cf = col.ColumnFlowsheet
    tray = cf.Operations.Item("Main Tower")
    e103 = O.Item(FEED_HEATER)
    solver = case.Solver
    specs = cf.Specifications
    goals_opened = {n: safe(lambda n=n: plain(specs.Item(n).GoalValue)) for n in THREE_SPECS}
    t_feed = fl(safe(lambda: num(S.Item(COLUMN_FEED).Temperature.GetValue("C"))))
    cap = {"read": safe(lambda: plain(cf.MaximumIterations))}
    cap["write"] = try_assign(cf, "MaximumIterations", COLUMN_CAP)
    try:
        # 1. the resize with the solver running (under the hold HYSYS ignores it: probe 11)
        solver.CanSolve = True
        resize = {"can_solve": safe(lambda: bool(solver.CanSolve)), "trays_before": safe(lambda: plain(tray.NumberOfTrays)), "feed_before": safe(lambda: names(tray.FeedStages))}
        t = time.perf_counter()
        resize.update(try_assign(tray, "NumberOfTrays", STAGES))
        resize["call_s"] = round(time.perf_counter() - t, 3)
        resize["idle_s"] = wait_idle(solver)
        resize["feed_after_resize"] = safe(lambda: names(tray.FeedStages))
        resize["cap_after"] = safe(lambda: plain(cf.MaximumIterations))
        if fl(resize["cap_after"]) != float(COLUMN_CAP):
            resize["cap_written_again"] = try_assign(cf, "MaximumIterations", COLUMN_CAP)
        resized = fl(resize["readback"]) == float(STAGES)
        rec("4.resize", **resize, accepted=resized, cap=cap, goals_opened=goals_opened, column_feed_T_C=t_feed)
        if not resized or t_feed is None:
            raise Stop(f"part 4: NumberOfTrays = {STAGES} reads {resize['readback']} (or Column Feed's temperature is unknown)")
        # 2. under the hold (probe 8 moved a feed so): the feed re-created at stage 12, both stage pressures, the specs.
        #    FIRST EXECUTION: straight after the resize, before the column has run (probe 13 ran it first, as an extra)
        held = hold(case)
        try:
            feed = [recreate_feed(fs, col, cf, tray, e103, FEED_STAGE, t_feed, "solver held, straight after the resize (probe 13 ran the column first)")]
            pressures = write_pressures(tray, P_TOP, P_BOTTOM)
            kept = keep_specs(cf, goals_opened)
        finally:
            release = resolve(case, f"T-101 at {STAGES} stages")
        stages_now, again = safe(lambda: names(tray.FeedStages)), None
        if stages_now != FEED_TARGET:  # probe 13's second path: the same calls with the solver running, as probe 11 made them
            feed.append(recreate_feed(fs, col, cf, tray, e103, FEED_STAGE, t_feed, "solver running (as probe 11 made the calls)"))
            again = resolve(case, "the feed re-created with the solver running")
            stages_now = safe(lambda: names(tray.FeedStages))
        end = after_release(case, comps, f"T-101 at {STAGES} stages")
    finally:
        if fl(cap.get("read")) is not None:  # the cap back to its value as opened (10,000)
            cap["restore"] = try_assign(cf, "MaximumIterations", cap["read"])
    specs_after = {"active": safe(lambda: names(cf.ActiveSpecifications)), "goals": {n: safe(lambda n=n: plain(specs.Item(n).GoalValue)) for n in THREE_SPECS}}
    rec("4.stages", can_solve_held=held, feed=feed, feed_stages=stages_now, at_target=stages_now == FEED_TARGET, pressures=pressures, specs=kept, specs_after=specs_after,
        release=release, release_again=again, cap=cap, **end)
    snap = snapshot(case, comps, f"4: T-101 at {STAGES} stages")
    probe13 = load_probe13_row()
    rf, duties = snap["column"]["reflux"], snap["duties_kW"]
    mine = {"L_over_D": rf.get("L_over_D"), "L_over_D_plus_vent": rf.get("L_over_D_plus_vent"), "Q-Condenser_kW": duties.get("Q-Condenser"),
            "Q-Reboiler_kW": duties.get("Q-Reboiler"), "purity": (snap["column"]["specs"].get("Benzene Purity") or {}).get("current"),
            "recovery": (snap["column"]["specs"].get("Benzene Recovery") or {}).get("current"), "conversion": snap["reactor"].get("conversion"),
            "feed_stages": snap["column"]["feed_stages"]}
    against = {"note": "probe 13's 25-stage row (Peng-Robinson, V-103 at 3.0 bar) beside this one (SRK, V-103 at 2.8 bar): [probe 13, this run]"}
    against.update({k: [probe13.get(k), mine[k]] for k in PROBE13_KEYS} if "error" not in probe13 else {"probe13": probe13})
    out.update(resize=resize, feed=feed, feed_stages=stages_now, pressures=pressures, specs=kept, cap=cap, end=end, snapshot=snap,
               effect=effect(summary["part_3"]["snapshot"], snap), probe13_25_stages=against, status="completed")
    specs_kept = isinstance(specs_after["active"], list) and set(specs_after["active"]) == set(THREE_SPECS)
    if stages_now != FEED_TARGET or not specs_kept or not ok(cap.get("restore")):
        out["status"] = "failed"
        raise Stop(f"part 4: the feed reads {stages_now}, the active specs {specs_after['active']}, the cap restore {cap.get('restore')}")
    if not snap["converged"]:
        out["status"] = "failed: not converged"
        raise Stop(f"part 4: the flowsheet did not converge at {STAGES} stages")


# ------------------------------------------------------------------ part 5: the two catalytic beds; part 6's open loop
def open_loop(case, comps):
    """Both recycles held as fixed feeds (run plan, part 6): IsIgnored = True, which made a recycle's product act as a
    fixed feed in probe 11 (with the estimate specified before the first solve). FIRST EXECUTION: on a recycle that has
    converged (here with the two beds in place). When the release leaves a product unknown, its values read before are
    written on it as probe 11 wrote the estimates (T, P, flow, composition), and released again."""
    fs = case.Flowsheet
    S, O = fs.MaterialStreams, fs.Operations
    before = {n: stream_state(S.Item(t), comps) for n, t in TEARS.items()}
    recycles_before = recycle_flags(fs)  # the state the ignore is made in (the first-execution record names it)
    reactor_feeds = {n: stream_state(S.Item(n), comps) for n in (HEATED, QUENCH)}
    held = hold(case)
    try:
        ignore = {n: try_assign(O.Item(n), "IsIgnored", True) for n in RCYS}
    finally:
        release = resolve(case, "both recycles ignored")
    after = {n: stream_state(S.Item(t), comps) for n, t in TEARS.items()}
    out = {"tears_before": before, "recycles_before": recycles_before, "can_solve_held": held, "ignore": ignore, "release": release, "tears_after": after,
           "respecified": None}
    lost = [n for n in RCYS if not known_state(after[n])]
    if lost and not all(known_state(before[n]) and fl(before[n]["F_kgmole_h"]) > 0 for n in lost):
        out["respecified"] = {"lost": lost, "writes": None, "why": "a lost tear did not read known values before the ignore, so there is nothing to write"}
    elif lost:
        held2 = hold(case)
        try:
            written = {}
            for n in lost:
                s, b = S.Item(TEARS[n]), before[n]
                x = [b["flows_kgmole_h"][c] / b["F_kgmole_h"] for c in comps]
                written[n] = {"T": safe(lambda s=s, b=b: (s.Temperature.SetValue(b["T_C"], "C"), "ok")[1]), "P": safe(lambda s=s, b=b: (s.Pressure.SetValue(b["P_kPa"], "kPa"), "ok")[1]),
                              "F": safe(lambda s=s, b=b: (s.MolarFlow.SetValue(b["F_kgmole_h"], "kgmole/h"), "ok")[1]),
                              "x": safe(lambda s=s, x=x: (s.ComponentMolarFraction.SetValues(x, ""), "ok")[1])}
        finally:
            release2 = resolve(case, "the tear values written again")
        out["respecified"] = {"lost": lost, "can_solve_held": held2, "writes": written, "release": release2, "tears_after": {n: stream_state(S.Item(t), comps) for n, t in TEARS.items()}}
    out["recycles"] = {n: recycle_state(fs, n) for n in RCYS}
    out["unknown"] = safe(lambda: unknown_streams(fs))
    feeds_now = {n: stream_state(S.Item(n), comps) for n in (HEATED, QUENCH)}
    drift = {}
    for n in (HEATED, QUENCH):
        a, b = reactor_feeds[n], feeds_now[n]
        drift[n] = {c: (fl(b["flows_kgmole_h"].get(c)) or 0.0) - (fl(a["flows_kgmole_h"].get(c)) or 0.0) for c in comps} if known_state(a) and known_state(b) else None
    out["reactor_feed_drift_kgmole_h"] = drift
    out["held"] = all(isinstance(r, dict) and r.get("convergence") == 2 for r in out["recycles"].values()) and out["unknown"] == [] and all(d is not None for d in drift.values())
    return out


def build_beds(case, comps, law, prediction, out):
    """Under one hold, in the converged closed-loop case (run plan, part 5): the catalytic set; R-101 removed; the two
    beds and the mixer added; released. Every read goes into ``out`` as it is made (part 5's record in the summary),
    so that an error part-way keeps what was done; the error is also logged with that record."""
    bm = case.BasisManager
    pkg = bm.FluidPackages.Item(0)
    fs = case.Flowsheet
    S, O = fs.MaterialStreams, fs.Operations
    v1, v2 = prediction["beds"][0]["V_m3"], prediction["beds"][1]["V_m3"]
    out["recycles_at_the_build"] = {n: safe(lambda n=n: plain(O.Item(n).IsIgnored)) for n in RCYS}
    try:
        build_beds_body(case, bm, pkg, S, O, law, v1, v2, out)
    except BaseException:
        rec("5.build_failed", **out, traceback=traceback.format_exc()[-2000:])
        raise
    out["associated"] = isinstance(out["package_sets"], list) and CAT_SET in out["package_sets"]
    out["writes_ok"] = (out["kinetic"]["all_writes_read_back"] and ok(out["associate"]) and out["associated"] and ok(out["remove R-101"]) and out["g1"] and out["g2"]
                        and all(ok(out[u][k]) for u in (BED1, BED2) for k in ("feed", "product", "set"))
                        and all(ok(out[MIXER][k]) for k in ("feed bed 1", "feed quench", "product"))
                        and all(out[u]["set_name"] == CAT_SET for u in (BED1, BED2)))
    return out


def build_beds_body(case, bm, pkg, S, O, law, v1, v2, out):
    held = hold(case)
    out["can_solve_held"] = held
    try:
        bm.StartBasisChange()
        try:
            # FIRST EXECUTION: a kinetic reaction and its set built in the converged closed-loop case
            rpm = bm.ReactionPackageManager
            rset = rpm.ReactionSets.Add(CAT_SET)
            rxn, out["kinetic"] = add_kinetic(rpm, rset, law)
            out["associate"] = safe(lambda: (rset.AssociateFluidPackage(pkg), "ok")[1])
        finally:
            bm.EndBasisChange()
        out["reaction_read_after_basis_change"] = read_kinetic(rxn)
        out["sets"] = safe(lambda: names(rpm.ReactionSets))
        out["package_sets"] = safe(lambda: names(pkg.ReactionPackage.ReactionSets))  # the association, read back (P2)
        out["remove R-101"] = safe(lambda: (O.Remove(REACTOR), "ok")[1])
        out["operations_after_remove"] = safe(lambda: names(O))
        b1_out, b2_in = S.Add(BED1_OUT), S.Add(BED2_IN)
        out["streams_added"] = [BED1_OUT, BED2_IN]
        bed1 = O.Add(BED1, "pfreactorop")
        out[BED1] = {"added": True}
        out[BED1].update(feed=safe(lambda: (bed1.Feeds.Add(S.Item(HEATED)), "ok")[1]), product=try_assign(bed1, "Product", b1_out),
                         set=try_assign(bed1, "ReactionSet", rset), set_name=safe(lambda: str(bed1.ReactionSet.name)))
        # FIRST EXECUTION (on the beds of R-101): TubeLengthValue
        out[BED1]["geometry"], out["g1"] = bed_geometry(bed1, v1)
        # FIRST EXECUTION: a mixer added to the converged closed-loop case (P3's calls: Operations.Add mixerop, Feeds.Add, Product)
        mixer = O.Add(MIXER, "mixerop")
        out[MIXER] = {"added": True}
        out[MIXER].update({"feed bed 1": safe(lambda: (mixer.Feeds.Add(b1_out), "ok")[1]), "feed quench": safe(lambda: (mixer.Feeds.Add(S.Item(QUENCH)), "ok")[1]),
                           "product": try_assign(mixer, "Product", b2_in)})
        bed2 = O.Add(BED2, "pfreactorop")
        effluent = S.Item(EFFLUENT)
        out[BED2] = {"added": True}
        out[BED2].update(feed=safe(lambda: (bed2.Feeds.Add(b2_in), "ok")[1]), product=try_assign(bed2, "Product", effluent),
                         set=try_assign(bed2, "ReactionSet", rset), set_name=safe(lambda: str(bed2.ReactionSet.name)))
        out[BED2]["geometry"], out["g2"] = bed_geometry(bed2, v2)
    finally:
        out["release"] = resolve(case, "two catalytic beds and the quench mixer")


def connections(beds, mixer):
    """The two-bed substitution as it reads (AttachedFeeds and AttachedProducts, read by probes 7 and 10 and the fork's
    builds, docs/HYSYS_COM_FACTS.md section 2; the beds' Product, verified, P10): bed 1 fed Heated Feed into R-101 Bed 1
    Outlet; the mixer fed that and Quench Gas and nothing else, into R-101 Bed 2 Inlet; bed 2 fed that into Reactor
    Effluent (run 3's invariant of the substitution: all of Quench Gas into the mixer, and nothing else besides the
    product of bed 1)."""
    b1, b2 = beds.get(BED1, {}), beds.get(BED2, {})
    m = mixer if isinstance(mixer, dict) else {}
    feeds = m.get("attached_feeds")
    return {
        "bed 1 fed Heated Feed": b1.get("attached_feeds") == [HEATED], "bed 1 into its outlet": b1.get("product") == BED1_OUT,
        "the mixer fed bed 1 and Quench Gas": isinstance(feeds, list) and sorted(feeds) == sorted([BED1_OUT, QUENCH]),
        "the mixer into bed 2's inlet": m.get("attached_products") == [BED2_IN],  # its Product read is logged only (UNVERIFIED MEMBER)
        "bed 2 fed the mixer": b2.get("attached_feeds") == [BED2_IN], "bed 2 into Reactor Effluent": b2.get("product") == EFFLUENT,
    }


def mixer_balance(fs):
    """F(R-101 Bed 2 Inlet) - F(R-101 Bed 1 Outlet) - F(Quench Gas), relative to the mixer's outlet (verified stream reads)."""
    S = fs.MaterialStreams
    f = {n: num(S.Item(n).MolarFlow.GetValue("kgmole/h")) for n in (BED2_IN, BED1_OUT, QUENCH)}
    if None in f.values() or not f[BED2_IN]:
        return None
    return (f[BED2_IN] - f[BED1_OUT] - f[QUENCH]) / f[BED2_IN]


def part5(case, comps, law, prediction, summary):
    """The two catalytic beds and the quench mixer, built in the converged closed-loop case (run plan, part 5), released,
    and the loop let close; checked: the writes, the association, the units and their connections, the mixer's mass
    balance, the void fraction and the segments, no stream unknown."""
    out = summary["part_5"]
    out["status"] = "started"
    build = build_beds(case, comps, law, prediction, out.setdefault("build", {}))
    fs = case.Flowsheet
    end = after_release(case, comps, "the two beds")
    beds = {n: bed_reading(fs, comps, n) for n in (BED1, BED2)}
    mixer = safe(lambda: mixer_reading(fs, comps))
    ops = safe(lambda: names(fs.Operations))
    unknown = safe(lambda: unknown_streams(fs))
    links = connections(beds, mixer)
    balance = safe(lambda: mixer_balance(fs))
    checks = {
        "writes_ok": build["writes_ok"], "associated": build["associated"], "R-101 removed": isinstance(ops, list) and REACTOR not in ops,
        "units": isinstance(ops, list) and all(u in ops for u in (BED1, MIXER, BED2)), "connected": all(links.values()),
        "mixer_balance": fl(balance) is not None and abs(balance) <= 1e-6,
        "void_fraction_1": all(fl(beds[n]["void_fraction"]) == 1.0 for n in beds), "segments_20": all(fl(beds[n]["segments"]) == float(SEGMENTS) for n in beds),
        "outlets_known": all(known_state(beds[n]["outlet"]) for n in beds) and isinstance(mixer, dict) and known_state(mixer.get("outlet")),
        "no_stream_unknown": unknown == [],
    }
    snap = snapshot(case, comps, "5: two catalytic beds at their predicted volumes, the loop closed")
    rec("5.beds", **build, end=end, beds=beds, mixer=mixer, links=links, mixer_balance=balance, checks=checks, unknown=unknown,
        converged=snap["converged"], conversion=snap["reactor"].get("conversion"))
    out.update(build=build, end=end, beds=beds, mixer=mixer, links=links, mixer_balance=balance, checks=checks, unknown=unknown, snapshot=snap,
               note="the closed loop's convergence after the build is recorded (snapshot.converged); part 6 holds the recycles as fixed feeds next",
               status="completed")
    if not all(checks.values()):
        out["status"] = "failed"
        raise Stop(f"part 5: the beds do not read as built: {[k for k, v in checks.items() if not v]} (links {links}, unknown {unknown})")


# ------------------------------------------------------------------ part 6: each bed to 655 C at its exit
def length_at(case, comps, name, length, hist, label):
    """One point of the search: the tube length written under the hold and released (probe 11's x_at), T-101 followed
    up as E1 does, and the exit read."""
    fs = case.Flowsheet
    op = fs.Operations.Item(name)
    held = hold(case)
    try:
        op.TubeLengthValue = length
    finally:
        timing = resolve(case, f"{label}: L {length:.5f} m")
    run = column_follow_up(case, label)
    t = exit_temperature(case, name)
    hist.append({"L_written": length, "L_readback": safe(lambda: num(op.TubeLengthValue)), "V_m3": safe(lambda: num(op.TotalVolume.GetValue("m3"))), "T_exit_C": t,
                 "can_solve_held": held, **timing, "column_run": None if run is None else {k: run.get(k) for k in ("s", "converged", "iterations")},
                 "recycles": recycle_flags(fs), "recycle_iterations": {n: safe(lambda n=n: plain(fs.Operations.Item(n).IterationNumberValue)) for n in RCYS},
                 "conversion": safe(lambda: conversion(case, comps))})
    if t is None:
        raise Stop(f"part 6: the exit of {name} reads unknown at L {length:.5f} m")
    return t - T_MAX_C


def tune_bed(case, comps, name, lo, hi, label, tol=TUNE_TOL_K):
    """Probe 11's tune_volume on the exit temperature: Illinois (bracketed regula falsi) on T_exit(L) - 655 C, with the
    bracket widened up to four times (x0.8 below, x1.25 above) when it does not hold the target; the best point is
    written again at the end if the last one is not it."""
    hist = []
    f_lo = length_at(case, comps, name, lo, hist, label)
    f_hi = length_at(case, comps, name, hi, hist, label)
    widened = 0
    while f_lo * f_hi > 0 and widened < EXPANSIONS:
        widened += 1
        if f_lo > 0:  # both too hot: shorter
            hi, f_hi = lo, f_lo
            lo = lo * 0.8
            f_lo = length_at(case, comps, name, lo, hist, label)
        else:  # both too cold: longer
            lo, f_lo = hi, f_hi
            hi = hi * 1.25
            f_hi = length_at(case, comps, name, hi, hist, label)
    met = False
    if f_lo * f_hi <= 0:
        if abs(f_lo) < tol or abs(f_hi) < tol:
            met = True
        side = 0
        for _ in range(TUNE_TRIES):
            if met or f_hi == f_lo:
                break
            L = (lo * f_hi - hi * f_lo) / (f_hi - f_lo)
            f = length_at(case, comps, name, L, hist, label)
            if abs(f) < tol:
                met = True
                break
            if f * f_hi > 0:
                hi, f_hi = L, f
                if side == 1:
                    f_lo /= 2
                side = 1
            else:
                lo, f_lo = L, f
                if side == -1:
                    f_hi /= 2
                side = -1
    best = min(hist, key=lambda h: abs(h["T_exit_C"] - T_MAX_C))
    if best is not hist[-1]:
        length_at(case, comps, name, best["L_written"], hist, f"{label} (the best point written again)")
    final = hist[-1]
    return {"bed": name, "label": label, "met": abs(final["T_exit_C"] - T_MAX_C) < tol, "tolerance_K": tol, "bracketed": f_lo * f_hi <= 0, "widened": widened,
            "L_m": final["L_written"], "V_from_L_m3": bed_volume(final["L_written"]), "V_read_m3": final.get("V_m3"), "T_exit_C": final["T_exit_C"],
            "solves": len(hist), "history": hist}


def lengths_at(case, comps, lengths, hist, label):
    """One point of the closed-loop search: both tube lengths written under one hold and released, T-101 followed up as
    E1 does, both exits read. Returns [T1 - 655, T2 - 655]."""
    fs = case.Flowsheet
    O = fs.Operations
    held = hold(case)
    try:
        for n, L in lengths.items():
            O.Item(n).TubeLengthValue = L
    finally:
        timing = resolve(case, f"{label}: L {', '.join(f'{v:.5f}' for v in lengths.values())} m")
    run = column_follow_up(case, label)
    exits = {n: exit_temperature(case, n) for n in (BED1, BED2)}
    hist.append({"L_written": dict(lengths), "L_readback": {n: safe(lambda n=n: num(O.Item(n).TubeLengthValue)) for n in (BED1, BED2)}, "T_exit_C": exits,
                 "can_solve_held": held, **timing, "column_run": None if run is None else {k: run.get(k) for k in ("s", "converged", "iterations")},
                 "recycles": recycle_flags(fs), "recycle_iterations": {n: safe(lambda n=n: plain(O.Item(n).IterationNumberValue)) for n in RCYS},
                 "conversion": safe(lambda: conversion(case, comps))})
    if None in exits.values():
        raise Stop(f"part 6: a bed exit reads unknown at {lengths}")
    return [exits[BED1] - T_MAX_C, exits[BED2] - T_MAX_C]


def tune_both(case, comps, label):
    """Both exits to 655 C in the closed loop, where they are coupled through the toluene recycle (a longer bed 2 raises
    the conversion, less toluene comes back, and bed 1 runs cooler), so one bed at a time does not settle: Broyden's
    method on (L1, L2) -> (T1 - 655, T2 - 655), its first Jacobian by forward differences (2 % of L1, 4 % of L2), each
    step held within 10 % of the lengths, the Jacobian estimated again when a step does not reduce the larger error.
    Stops when both exits are within CLOSED_TOL_K or after CLOSED_SOLVES solves; the best point is written again at the
    end if the last one is not it."""
    O = case.Flowsheet.Operations
    hist = []
    x = [num(O.Item(BED1).TubeLengthValue), num(O.Item(BED2).TubeLengthValue)]
    if None in x:
        raise Stop("part 6: a bed's tube length reads unknown")

    def at(v):
        return lengths_at(case, comps, {BED1: v[0], BED2: v[1]}, hist, label)

    def jacobian(v, f):
        cols = []
        for i, frac in ((0, 0.02), (1, 0.04)):
            h = frac * v[i]
            w = list(v)
            w[i] += h
            fw = at(w)
            cols.append([(fw[0] - f[0]) / h, (fw[1] - f[1]) / h])
        return [[cols[0][0], cols[1][0]], [cols[0][1], cols[1][1]]]  # J[row = exit][column = length]

    f = at(x)
    jac, refreshed = None, 0
    while max(abs(f[0]), abs(f[1])) >= CLOSED_TOL_K and len(hist) < CLOSED_SOLVES:
        if jac is None:
            jac = jacobian(x, f)
            refreshed += 1
        (a, b), (c, d) = jac
        det = a * d - b * c
        if not math.isfinite(det) or abs(det) < 1e-12:
            hist.append({"error": f"a singular Jacobian {jac}"})
            break
        dx = [(-f[0] * d + f[1] * b) / det, (-a * f[1] + c * f[0]) / det]
        dx = [max(-0.1 * x[i], min(0.1 * x[i], dx[i])) for i in (0, 1)]
        x_new = [x[0] + dx[0], x[1] + dx[1]]
        f_new = at(x_new)
        if max(abs(f_new[0]), abs(f_new[1])) >= max(abs(f[0]), abs(f[1])):
            jac = None  # no progress: x stays the better point, and a fresh Jacobian is estimated there
            if refreshed >= 3:
                hist.append({"error": "three Jacobians and no progress"})
                break
            continue
        df = [f_new[0] - f[0], f_new[1] - f[1]]
        r = [df[0] - (a * dx[0] + b * dx[1]), df[1] - (c * dx[0] + d * dx[1])]
        n2 = dx[0] ** 2 + dx[1] ** 2
        jac = [[a + r[0] * dx[0] / n2, b + r[0] * dx[1] / n2], [c + r[1] * dx[0] / n2, d + r[1] * dx[1] / n2]]
        x, f = x_new, f_new
    points = [h for h in hist if "T_exit_C" in h]
    best = min(points, key=lambda h: max(abs(t - T_MAX_C) for t in h["T_exit_C"].values()))
    if best is not points[-1]:
        lengths_at(case, comps, best["L_written"], hist, f"{label} (the best point written again)")
    final = [h for h in hist if "T_exit_C" in h][-1]
    err_K = max(abs(t - T_MAX_C) for t in final["T_exit_C"].values())
    return {"label": label, "met": err_K < CLOSED_TOL_K, "max_error_K": err_K, "L_m": final["L_written"],
            "V_from_L_m3": {n: bed_volume(v) for n, v in final["L_written"].items()}, "T_exit_C": final["T_exit_C"],
            "solves": len([h for h in hist if "T_exit_C" in h]), "jacobians": refreshed, "history": hist}


def bracket_for(case, comps, name, around=None, half=0.05):
    """The search's first bracket: the reactor module's length for 655 C at the bed's inlet as HYSYS reads it (W10: the
    starting volume of C2's sizing rule), with the current length, widened by `half` on each side."""
    rx, reaction = module()
    S = case.Flowsheet.MaterialStreams
    inlet = stream_state(S.Item({BED1: HEATED, BED2: BED2_IN}[name]), comps)
    guess = None
    if known_state(inlet):
        try:
            guess = bed_length(volume_for_655(rx, reaction, to_stream(rx, inlet)))
        except (ValueError, ArithmeticError) as error:
            rec("6.module_refused", bed=name, error=err(error))
    current = num(case.Flowsheet.Operations.Item(name).TubeLengthValue) if around is None else around
    points = [p for p in (guess, current) if p is not None and p > 0]
    if not points:
        raise Stop(f"part 6: no starting length for {name}")
    return min(points) * (1.0 - half), max(points) * (1.0 + half), {"module_L_m": guess, "current_L_m": current, "inlet": inlet}


def close_recycles(case, comps):
    """Probe 11's close_recycles: RCY-1, then RCY-2 (W16.10), each by IsIgnored = False under the hold and a release,
    with T-101 followed up and the recycles given their extra passes."""
    fs = case.Flowsheet
    steps = []
    for name in RCYS:
        held = hold(case)
        try:
            write = try_assign(fs.Operations.Item(name), "IsIgnored", False)
        finally:
            t = resolve(case, f"close {name}")
        end = after_release(case, comps, f"close {name}")
        steps.append({"recycle": name, "can_solve_held": held, "write": write, **t, "recycle_state": recycle_state(fs, name), **end,
                      "exits": {n: safe(lambda n=n: exit_temperature(case, n)) for n in (BED1, BED2)}})
        rec("6.close", **steps[-1])
    return steps


def sweeps(case, comps, tunes):
    """The plan's way of the closed-loop re-tune, the fallback when Broyden's method fails: bed 1, then bed 2, each by
    the bracketed search on its own exit (to CLOSED_TOL_K, the low end of the loop's derived exit noise, so a bed's
    search may end on its budget), at most SWEEPS times, until both exits are within GUARD_TOL_K, which decides."""
    rows = []
    for k in range(SWEEPS):
        for name in (BED1, BED2):
            lo, hi, start = bracket_for(case, comps, name, half=0.02)
            res = tune_bed(case, comps, name, lo, hi, f"closed loop, sweep {k + 1}, {name}", tol=CLOSED_TOL_K)
            res["start"] = start
            rec("6.tune", **res)
            tunes.append(res)
        exits = {n: exit_temperature(case, n) for n in (BED1, BED2)}
        rows.append({"sweep": k + 1, "exits": exits})
        if all(e is not None and abs(e - T_MAX_C) <= GUARD_TOL_K for e in exits.values()):
            break
    return rows


def part6(case, comps, summary):
    """Each bed to 655 C at its exit (run plan, part 6): the recycles held as fixed feeds, each bed tuned in this open
    loop, RCY-1 then RCY-2 closed, both beds tuned again in the closed loop (AMENDMENT: Broyden's method on both lengths,
    the plan's bed-by-bed sweeps as its fallback)."""
    out = summary["part_6"]
    out["status"] = "started"
    loop = open_loop(case, comps)
    rec("6.open_loop", **loop)
    out["open_loop"] = loop
    if not loop["held"]:
        out["status"] = "failed: the recycles could not be held as fixed feeds"
        raise Stop("part 6: the recycles could not be held as fixed feeds (the log has the reads); a closed-loop tune alone is not the approved protocol")
    tunes = []
    for name in (BED1, BED2):  # open loop: bed 1 first, then bed 2 (whose inlet bed 1 sets)
        lo, hi, start = bracket_for(case, comps, name)
        res = tune_bed(case, comps, name, lo, hi, f"open loop, {name}")
        res["start"] = start
        rec("6.tune", **res)
        tunes.append(res)
        if not res["met"]:
            out.update(tunes=tunes, status="failed")
            raise Stop(f"part 6: {name}'s exit did not reach 655 C within {TUNE_TOL_K} K in the open loop ({res['T_exit_C']} C)")
    out["open_loop_lengths_m"] = {t["bed"]: t["L_m"] for t in tunes}
    closing = close_recycles(case, comps)
    out["closing"] = closing
    if not all(s["state"]["converged"] for s in closing[-1:]):
        out.update(tunes=tunes, status="failed")
        raise Stop("part 6: the flowsheet did not converge once RCY-1 and RCY-2 were closed")
    both = tune_both(case, comps, "closed loop, both beds")
    rec("6.tune_both", **both)
    tunes.append(both)
    fallback = None
    if not both["met"] and both["max_error_K"] > GUARD_TOL_K:
        fallback = sweeps(case, comps, tunes)
    end = after_release(case, comps, "closed loop tuned")
    exits = {n: exit_temperature(case, n) for n in (BED1, BED2)}
    snap = snapshot(case, comps, "6: both beds at 655 C in the closed loop")
    out.update(tunes=[{k: v for k, v in t.items() if k != "history"} for t in tunes], histories=[t["history"] for t in tunes], fallback_sweeps=fallback,
               exits=exits, end=end, snapshot=snap, status="completed")
    rec("6.closed", exits=exits, met=both["met"], solves=both["solves"], fallback_sweeps=fallback, **end)
    within = all(e is not None and abs(e - T_MAX_C) <= GUARD_TOL_K for e in exits.values())
    if not (within and end["state"]["converged"]):
        out["status"] = "failed"
        raise Stop(f"part 6: the closed loop ends with the exits at {exits} and converged {end['state']['converged']}")


# ------------------------------------------------------------------ part 7: guard and save
def guard(snap, package_name, prediction=None):
    """The oracle is saved only in the state D1 will be held to (probe 11's guard, for the basis of decision 15): both
    exits at 655 C, the substitution's connections and the mixer's mass balance (run 3's invariant), each bed's volume
    within V_SANITY of its prediction, the void fraction and set, T-101 at 25 stages on its three specs, both recycles
    converged at sensitivity 1, no stream unknown, SRK, V-103 at 280 kPa, V-101 Vent at no flow."""
    problems = []
    reactor = snap["reactor"]
    beds = reactor.get("beds") or {}
    for k, n in enumerate((BED1, BED2)):
        b = beds.get(n, {})
        t = fl(b.get("T_out_C"))
        if t is None or abs(t - T_MAX_C) > GUARD_TOL_K:
            problems.append(f"{n} exit {t} C is not within {GUARD_TOL_K} K of {T_MAX_C} C")
        if fl(b.get("void_fraction")) != 1.0:
            problems.append(f"{n} void fraction {b.get('void_fraction')}")
        if b.get("reaction_set") != CAT_SET:
            problems.append(f"{n} reaction set {b.get('reaction_set')}")
        if prediction is not None:
            v, v_pred = fl(b.get("V_m3")), prediction["beds"][k]["V_m3"]
            if v is None or not V_SANITY[0] * v_pred <= v <= V_SANITY[1] * v_pred:
                problems.append(f"{n} volume {v} m3 is not within {V_SANITY} x its prediction {v_pred:.3f} m3")
    links = connections(beds, reactor.get("mixer"))
    if not all(links.values()):
        problems.append(f"the two-bed connections read {links}")
    flows = {n: fl((snap["streams"].get(n) or {}).get("F_kgmole_h")) for n in (BED2_IN, BED1_OUT, QUENCH)}
    if None in flows.values() or not flows[BED2_IN] or abs((flows[BED2_IN] - flows[BED1_OUT] - flows[QUENCH]) / flows[BED2_IN]) > 1e-6:
        problems.append(f"the quench mixer's balance: {flows}")
    if sensitivity_setting(snap["recycles"]) != "tightened":
        problems.append("the recycle sensitivities do not all read 1")
    if REACTOR in (snap.get("operations") or []):
        problems.append("the PFR R-101 is still in the case")
    if snap["column"]["converged"] is not True or snap["column"]["products_known"] is not True:
        problems.append("T-101 is not converged with known products")
    if snap["column"]["trays"] != STAGES or snap["column"]["feed_stages"] != FEED_TARGET:
        problems.append(f"T-101 has {snap['column']['trays']} stages, feed {snap['column']['feed_stages']}")
    if not (isinstance(snap["column"]["active"], list) and set(snap["column"]["active"]) == set(THREE_SPECS)):
        problems.append(f"T-101's active specs {snap['column']['active']}")
    for n, r in snap["recycles"].items():
        if r.get("convergence") != 1:
            problems.append(f"{n} convergence is {r.get('convergence')}")
    if snap["unknown_streams"] != []:
        problems.append(f"unknown streams {snap['unknown_streams']}")
    if snap["package"] != package_name:
        problems.append(f"the package reads {snap['package']!r}")
    for n in V103_OUTLETS:
        p = fl(snap["streams"].get(n, {}).get("P_kPa"))
        if p is None or abs(p - V103_P) > 1e-6:
            problems.append(f"{n} at {p} kPa")
    vent = fl(snap["streams"].get(V101_VENT, {}).get("F_kgmole_h"))
    if vent is None or abs(vent) > 1e-9:
        problems.append(f"{V101_VENT} flow {vent} (the invariant no_flow)")
    return problems


def part7(session, case, comps, package_name, record, prediction, summary):
    """The final state, its guard, the save (only a SaveAs that returned is taken), the case closed, the file hashed, the
    record written. A failure after the file exists is said loudly: the file is there without its record."""
    out = summary["part_7"]
    out["status"] = "started"
    fs = case.Flowsheet
    recycles = {n: recycle_state(fs, n) for n in RCYS}
    setting = sensitivity_setting(recycles)
    write = None
    if setting != "tightened":  # probe 11 saved its oracle at sensitivity 1; written again only if they read otherwise
        held = hold(case)
        write = {"can_solve_held": held}
        try:
            write["writes"] = set_sensitivities(fs, 1.0, 100)
        finally:
            write["release"] = resolve(case, "the sensitivities tightened")
        write["end"] = after_release(case, comps, "the sensitivities tightened")
    snap = snapshot(case, comps, "7: the acceptance oracle")
    problems = guard(snap, package_name, prediction)
    rec("7.guard", ok=not problems, problems=problems, sensitivity_setting=setting, sensitivity_write=write)
    out.update(sensitivity_setting=setting, sensitivity_write=write, guard=problems, snapshot=snap, effect=effect(summary["part_4"]["snapshot"], snap))
    if problems:
        out["status"] = "failed: the guard"
        raise Stop("part 7: the state fails the guard, so it is not saved: " + "; ".join(problems))
    try:  # from the save on: any failure once the file exists is said loudly (a save that wrote no file is not)
        saved = save_case(case, PATHS["oracle14"], "7.save")
        summary["oracle14"].update(file_written=True, save=saved)
        try:
            write_json(PATHS["summary"], summary)
        except Exception as error:  # a failed summary write does not skip the close, the hash and the record
            rec("7.summary_write_failed", error=f"{type(error).__name__}: {err(error)}")
        if saved.get("SaveAs") != "returned":
            raise RuntimeError(f"SaveAs raised ({saved.get('SaveAs')}): {PATHS['oracle14']} is not taken as the oracle; move it away before a rerun")
        close_case(session, case, "the oracle's case, after its save")  # the file is hashed only once HYSYS has let go of it
        APP["sha14"] = sha256_of(PATHS["oracle14"])
        APP["saved"] = True
        payload = oracle_payload(snap, record, prediction, summary, saved)
        write_json(PATHS["oracle14_json"], payload)
    except BaseException:
        if os.path.exists(PATHS["oracle14"]):
            summary["oracle14"]["file_written"] = True
            banner(f"THE ORACLE FILE EXISTS WITHOUT ITS RECORD: {PATHS['oracle14']} (see the log); it is not D1's acceptance target until it has one")
            rec("7.after_save_failed", oracle=PATHS["oracle14"], traceback=traceback.format_exc()[-2000:])
        raise
    summary["oracle14"].update(saved=True, sha256=APP["sha14"], json=os.path.basename(PATHS["oracle14_json"]))
    rec("7.oracle", json=PATHS["oracle14_json"], sha256=APP["sha14"], conversion=snap["reactor"]["conversion"], V_total_m3=snap["reactor"].get("V_total_m3"),
        exits={n: b.get("T_out_C") for n, b in snap["reactor"]["beds"].items()}, duties_kW=snap["duties_kW"])
    out.update(saved=saved, sha256=APP["sha14"], status="completed")
    return payload


A_UNITS = {"concentration": "kmol/(m3 s) per (kmol/m3)^1.5, i.e. m^1.5 kmol^-0.5 s^-1", "partial_pressure": "kmol/(m3 s) per kPa^1.5, with T^-1.5 (K)"}


def oracle_payload(snap, record, prediction, summary, saved):
    beds = snap["reactor"]["beds"]
    effects = {"SRK (part 2 on part 1)": summary["part_2"].get("effect"), "V-103 at 2.8 bar (part 3 on part 2)": summary["part_3"].get("effect"),
               f"T-101 at {STAGES} stages (part 4 on part 3)": summary["part_4"].get("effect"), "two catalytic beds (part 7 on part 4)": summary["part_7"].get("effect")}
    build = summary["part_5"].get("build") or {}
    kinetic = build.get("kinetic") or {}
    return {
        "probe": "P14", "stamp": STAMP, "case": os.path.basename(PATHS["oracle14"]), "sha256": APP["sha14"], "size": saved.get("size"), "SaveAs": saved.get("SaveAs"),
        "source": {"case": os.path.basename(PATHS["oracle11"]), "sha256": APP["sha11_before"], "record_stamp": record["stamp"], "work_copy": summary["part_1"].get("copy")},
        "recipe": "tools/hysys_probes/hysys_cs4_acceptance_oracle.py", "script_sha256": APP.get("script_sha256"), "log": os.path.basename(PATHS["log"]),
        "run_plan": "docs/optimization/M1_RUN_PLAN.md, run 1", "decisions": "plan section 9.7, decisions 15 and 16",
        "basis": {
            "package": {"written": PACKAGE, "reads": snap["package"], "decision": "15 (5)"},
            "R-101": {"decision": "15 (1)", "units": [BED1, MIXER, BED2], "streams": [HEATED, BED1_OUT, QUENCH, BED2_IN, EFFLUENT],
                      "law": "Turton Problem 13.11: -r_tol = k c_tol c_H2^0.5, k = 2.833e7 exp(-17,814/T), per m3 of reactor", "basis_used": summary["part_0"].get("law"),
                      "constants_intended_SI": {law: {"A": LAWS[law]["A"], "A_units": A_UNITS[law], "beta": LAWS[law]["beta"], "E_kJ_per_kgmole": E_KJ,
                                                      "Basis": LAWS[law]["basis"]} for law in LAWS},
                      "catalytic_reaction_as_read": {"law_written": kinetic.get("law"), "read_after_basis_change": build.get("reaction_read_after_basis_change"),
                                                     "package_sets": build.get("package_sets"),
                                                     "note": "what HYSYS read back in part 5: A as written in the units the reaction reported, E, beta, the reverse "
                                                             "terms, the orders, the basis and the phase; run 3 compares D1's set with this"},
                      "reaction": CAT_RXN, "reaction_set": CAT_SET, "thermal_set_kept": OLD_SET, "D_m": D_BED, "dP_kPa_per_bed": DP_BED, "segments": SEGMENTS,
                      "design_rule": f"each bed's exit at {T_MAX_C} C (within {GUARD_TOL_K} K)"},
            "T-101": {"decision": "15 (3)", "stages": STAGES, "feed_stage": FEED_STAGE, "top_kPa": P_TOP, "bottom_kPa": P_BOTTOM},
            "V-103": {"decision": "15 (6)", "P_kPa": V103_P, "drop_kPa": summary["part_3"].get("drop_kPa")},
        },
        "beds": {n: {k: b.get(k) for k in ("V_m3", "L_m", "D_m", "dP_kPa", "segments", "void_fraction", "tubes", "reaction_set", "T_in_C", "T_out_C", "X_own", "heat_flow_kW",
                                          "attached_feeds", "attached_products", "product")} for n, b in beds.items()},
        "mixer": snap["reactor"].get("mixer"), "V_total_m3": snap["reactor"].get("V_total_m3"), "conversion": snap["reactor"]["conversion"],
        "prediction": prediction, "part0": {k: summary["part_0"].get(k) for k in ("law", "tries", "package_write", "package_readback", "case_holds")},
        "tuning": {k: summary["part_6"].get(k) for k in ("open_loop_lengths_m", "tunes", "fallback_sweeps", "exits")},
        "snapshot": snap, "effects": effects, "probe13_25_stages": summary["part_4"].get("probe13_25_stages"),
        "turton_comparison": compare_turton(snap, record), "probe11_comparison": compare_probe11(snap, record),
        "first_executions": first_executions(summary), "acceptance_tolerance": None, "measurements": None,
        "notes": {"reactor": "Problem 13.11's two adiabatic beds, Quench Gas as the cold shot of the second, each bed sized so that its exit reaches 655 C: the conversion is a "
                             "result, compared with Turton's 75 % as a reference gap (W3); the rate is per m3 of bed (rate_basis bed_volume, void fraction 1)",
                  "column_feed": "Column Feed leaves E-103 30 kPa below V-103, as the probe-11 oracle's E-103 has it",
                  "tuning": "V_from_L_m3 is pi/4 x 2.3^2 x the length written; the volumes HYSYS reads are in beds.*.V_m3",
                  "units": "streams and column specs in kgmole/h (the flow specs' current values, read in kgmole/s, are converted and keyed with their unit)",
                  "tolerance": "acceptance_tolerance is added by part 8 (W16.7); None means part 8 did not complete"},
    }


def first_executions(summary):
    """What this run did that no probe had done, and how it went (from the parts' records): the facts file's new section
    is written from this."""
    p0, p2, p4, p5, p6 = (summary[f"part_{k}"] for k in ("0", "2", "4", "5", "6"))
    tries = {t["law"]: t for t in p0.get("tries") or []}

    def solved(law):
        t = tries.get(law) or {}
        keep = ("pass", "passed_on", "why", "units", "Zbar", "Z_from")
        out = {k: t.get(k) for k in keep if k in t}
        for key in ("at_Z_1", "at_Zbar"):
            if isinstance(t.get(key), dict):
                out[key] = {k: t[key].get(k) for k in ("dT_K", "dX", "pass")}
        return out

    loop = p6.get("open_loop") or {}
    flags = loop.get("recycles_before") or {}
    state = "converged recycle" if flags and all(v == 1 for v in flags.values()) else f"recycle reading {flags}"  # the state the ignore was made in
    checks = p5.get("checks") or {}
    feed = p4.get("feed") or []
    build = p5.get("build") or {}
    return [
        {"what": "PropertyPackageName = 'SRK' on a new package", "part": 0, "result": {"write": p0.get("package_write"), "reads": p0.get("package_readback")}},
        {"what": "PropertyPackageName = 'SRK' on the live package of the converged closed-loop case", "part": 2,
         "result": {"reads": (p2.get("after") or {}).get("package"), "switched": p2.get("switched"), "reaction set still associated": p2.get("associated")}},
        {"what": "Basis 3 (molar concentration) on a solved vapour-phase kinetic reaction", "part": 0, "result": solved("concentration")},
        {"what": "Basis 3 -> 2 and ForwardTemperatureExponent -1.5 on a solved reaction, in a second basis change", "part": 0, "result": solved("partial_pressure")},
        {"what": "a kinetic reaction and its set built in the converged closed-loop case", "part": 5,
         "result": {"writes_ok": (p5.get("build") or {}).get("writes_ok"), "associated": checks.get("associated")}},
        {"what": "a mixer added to the converged closed-loop case", "part": 5, "result": {"connected": checks.get("connected"), "mixer_balance": p5.get("mixer_balance")}},
        {"what": "TubeLengthValue on the beds of R-101", "part": "5 (written as built) and 6 (the searches)",
         "result": {"part 5": {n: ((build.get(n) or {}).get("geometry") or {}).get("TubeLengthValue") for n in (BED1, BED2)}, "part 6": p6.get("status")}},
        {"what": f"IsIgnored = True on a {state} (its product as a fixed feed)", "part": 6,
         "result": {"recycles_before": flags, "held": loop.get("held"), "values_written_again": None if not loop else (loop.get("respecified") or {}).get("lost", [])}},
        {"what": "T-101's feed re-created under the hold straight after the resize", "part": 4,
         "result": {"at_target_first_try": bool(feed) and feed[0].get("feed_stages_read_at_once") == FEED_TARGET, "attempts": len(feed)}},
    ]


# ------------------------------------------------------------------ part 8: repeatability; part 9: failed points
def oracle_inputs(case):
    fs = case.Flowsheet
    return {"T_heated_C": num(fs.MaterialStreams.Item(HEATED).Temperature.GetValue("C")),
            "L_m": {n: num(fs.Operations.Item(n).TubeLengthValue) for n in (BED1, BED2)}}


def warm_returns(case, comps, setting, base, passes=MOVE_PASSES):
    """Probe 11's moves away from the oracle's inputs and back (AMENDMENT: made ``passes`` times); every return reads the
    flat snapshot again."""
    fs = case.Flowsheet
    heated = fs.MaterialStreams.Item(HEATED)
    rows = []
    for p in range(passes):
        for kind, value in MOVES:
            held = hold(case)
            try:
                if kind == "T":
                    heated.Temperature.SetValue(value, "C")
                else:
                    for n in (BED1, BED2):
                        fs.Operations.Item(n).TubeLengthValue = base["L_m"][n] * value
            finally:
                t = resolve(case, f"H-101 outlet {value} C" if kind == "T" else f"both beds x{value}")
            run = column_follow_up(case, f"move {kind} {value}")
            at_inputs = value == (T_HEATED_C if kind == "T" else 1.0)
            t.update(setting=setting, round=p + 1, kind=kind, value=value, at_oracle_inputs=at_inputs, can_solve_held=held, column_run=run is not None,
                     recycles=recycle_flags(fs), conversion=safe(lambda: conversion(case, comps)), exits={n: safe(lambda n=n: exit_temperature(case, n)) for n in (BED1, BED2)})
            if at_inputs:
                t["reading"] = flat(snapshot(case, comps, f"8: return ({kind} {value}, {setting}, round {p + 1})"))
            rows.append(t)
            rec("8.warm", **{k: v for k, v in t.items() if k != "reading"})
    return rows


def spreads(readings, anchor=None):
    """Per reading key: n, the values at the oracle's inputs, their min, max and range ("spread"); with an anchor (the
    oracle's own reading, on reopening), also its value and the largest distance of a reading from it."""
    keys = sorted(set().union(*[set(r) for r in readings])) if readings else []
    out = {}
    for k in keys:
        xs = [r[k] for r in readings if r.get(k) is not None]
        if xs:
            out[k] = {"n": len(xs), "values": xs, "min": min(xs), "max": max(xs), "spread": max(xs) - min(xs)}
            if anchor is not None and anchor.get(k) is not None:
                out[k].update(oracle=anchor[k], max_abs_from_oracle=max(abs(x - anchor[k]) for x in xs))
    return out


def part8(session, comps, record, summary, payload):
    """Repeatability on a reopened copy of the new oracle (run plan, part 8; probe 11's method, its moves made twice)."""
    out = summary["part_8"]
    out["status"] = "started"
    path = work_copy(PATHS["oracle14"], APP["sha14"], "R")
    case = open_work(session, path, "a copy of the new oracle (repeatability)")
    try:
        fs = case.Flowsheet
        reopened = snapshot(case, comps, "8: reopened")
        first = flat(reopened)
        base = oracle_inputs(case)
        setting_1 = sensitivity_setting(reopened["recycles"])
        rec("8.reopened", base=base, sensitivity_setting=setting_1, conversion=first.get("conversion"), exits={n: first.get(f"bed/{n}/T_out_C") for n in (BED1, BED2)})
        if base["T_heated_C"] is None or abs(base["T_heated_C"] - T_HEATED_C) > 1e-9 or None in base["L_m"].values():
            raise RuntimeError(f"the reopened copy does not read the oracle's inputs (Heated Feed at {T_HEATED_C} C, both lengths known): {base}")
        if setting_1 != "tightened":
            raise RuntimeError(f"the reopened copy's recycle sensitivities read {setting_1}, not 1 as saved")
        tight = warm_returns(case, comps, "sensitivity 1", base)
        held = hold(case)
        writes = set_sensitivities(fs, 10.0, 100)
        setting_10 = sensitivity_setting({n: recycle_state(fs, n) for n in RCYS})
        rec("8.sensitivities", value=10.0, can_solve_held=held, writes=writes, sensitivity_setting=setting_10)
        if setting_10 != "default":
            raise RuntimeError(f"the recycle sensitivities read {setting_10} after the write of 10")
        default = warm_returns(case, comps, "sensitivity 10 (HYSYS default)", base)
        returns_1 = [r["reading"] for r in tight if r["at_oracle_inputs"]]
        returns_10 = [r["reading"] for r in default if r["at_oracle_inputs"]]
        tol = {"tightened": spreads([first] + returns_1, first), "default": spreads(returns_10, first)}
        keys = ("conversion", f"bed/{BED1}/T_out_C", f"bed/{BED2}/T_out_C")
        headline = {s: {k: (tol[s].get(k) or {}).get("spread") for k in keys} for s in tol}
        # like for like with probe 11 (its 5 and 4 readings): the ranges over the first round of moves only
        first_round = {"tightened": spreads([first] + [r["reading"] for r in tight if r["at_oracle_inputs"] and r["round"] == 1], first),
                       "default": spreads([r["reading"] for r in default if r["at_oracle_inputs"] and r["round"] == 1], first)}
        acceptance = {"how": f"the observed range of each reading over n returns to the oracle's inputs (H-101 outlet 600 C and both bed lengths as saved), "
                             f"probe 11's moves made {MOVE_PASSES} times per sensitivity; 'tightened' includes the reading on reopening, the oracle's own value, "
                             "which both sets are also measured from (max_abs_from_oracle); D1's match tolerance is fixed from these when D1 is built (W16.7)",
                      "n": {s: (tol[s].get("conversion") or {}).get("n") for s in tol}, "inputs": base, "sensitivity_settings_read": {"first": setting_1, "second": setting_10},
                      "headline": headline,
                      "first_round_only": {s: {"n": (first_round[s].get("conversion") or {}).get("n"), **{k: (first_round[s].get(k) or {}).get("spread") for k in keys}}
                                           for s in first_round},
                      "probe11_conversion_spread": {"tightened": {"n": 5, "spread": record["tolerance"]["tightened"]}, "default": {"n": 4, "spread": record["tolerance"]["default"]},
                                                    "note": "probe 11's ranges over 5 and 4 readings: compare them with first_round_only, which has the same n"},
                      "per_reading": tol, "warm_solve_s": [r["total_s"] for r in tight + default]}
        rec("8.acceptance_tolerance", headline=headline, n=acceptance["n"], inputs=base, first_round_only=acceptance["first_round_only"], per_reading=tol)
        payload["acceptance_tolerance"] = acceptance
        write_json(PATHS["oracle14_json"], payload)
        out.update(headline=headline, n=acceptance["n"], warm=[{k: v for k, v in r.items() if k != "reading"} for r in tight + default], status="completed")
        return case
    except BaseException:
        close_case(session, case, "the copy of the new oracle")
        raise


def column_point(case, comps, change, label):
    """Probe 11's: one evaluation as E1 runs it: hold, write, release and wait, then cf.Run() only on a column that is
    not converged. point_s is the whole cost of the point."""
    fs = case.Flowsheet
    cf = fs.Operations.Item(COLUMN).ColumnFlowsheet
    hold(case)
    try:
        change()
    finally:
        t = resolve(case, label)
    t["after_release"] = {"converged": safe(lambda: bool(cf.CfsConverged)), "iterations": safe(lambda: plain(cf.CurrentIteration))}
    col = column_run(cf, case.Solver, f"cf.Run() after the release ({label})") if t["after_release"]["converged"] is not True else None
    t.update(column=col, attempts=1 if col is None else 2, point_s=round(t["total_s"] + (col["s"] if col else 0.0), 3), converged=safe(lambda: bool(cf.CfsConverged)),
             column_cap=safe(lambda: plain(cf.MaximumIterations)), conversion=safe(lambda: conversion(case, comps)), recycles=recycle_flags(fs),
             unknown=len(safe(lambda: unknown_streams(fs)) or []))
    rec("9.fail", **t)
    return t


def part9(case, comps, summary, payload):
    """A failed column point at 25 stages, timed at the caps 10,000 (as saved) and 1000 (probe 11, phase E)."""
    out = summary["part_9"]
    out["status"] = "started"
    cf = case.Flowsheet.Operations.Item(COLUMN).ColumnFlowsheet
    pur = cf.Specifications.Item("Benzene Purity")
    fails = [column_point(case, comps, lambda: setattr(pur, "GoalValue", FAIL_PURITY), f"purity {FAIL_PURITY} (infeasible)"),
             column_point(case, comps, lambda: setattr(pur, "GoalValue", PURITY), f"purity {PURITY} restored")]
    cap = {"read": safe(lambda: plain(cf.MaximumIterations))}
    cap["write_1000"] = try_assign(cf, "MaximumIterations", 1000)
    if fl(cap["write_1000"].get("readback")) == 1000.0:
        fails.append(column_point(case, comps, lambda: setattr(pur, "GoalValue", FAIL_PURITY), f"purity {FAIL_PURITY} (infeasible), column cap 1000"))
        fails.append(column_point(case, comps, lambda: setattr(pur, "GoalValue", PURITY), f"purity {PURITY} restored, column cap 1000"))
        cap["restore"] = try_assign(cf, "MaximumIterations", cap["read"])
    brief = [{"label": f["label"], "release_s": f["total_s"], "column_run_s": (f["column"] or {}).get("s"), "attempts": f["attempts"], "point_s": f["point_s"],
              "converged": f["converged"], "column_cap": f["column_cap"]} for f in fails]
    payload["measurements"] = {"fails": brief, "column_cap": cap, "stages": STAGES, "note": "on a copy of the oracle, at recycle sensitivity 10; nothing saved"}
    write_json(PATHS["oracle14_json"], payload)
    out.update(fails=brief, cap=cap, status="completed")


# ------------------------------------------------------------------ the process: start, watchdog, exit
def session_log(event, record):
    rec(f"session.{event}", **record)


def watchdog(seconds):
    """After PROBE_WATCHDOG seconds: kill the session's own HYSYS (its PID and start time) and leave, after one more look
    at the oracle files, with the summary's status written and a line on stderr. Only while the start is still pending
    (DispatchEx has not returned), the rule of probe 13 is used instead: exactly one new running AspenHysys.exe, and
    only one whose start time lies within START_WINDOW_S after the start began, so that a HYSYS started by hand later,
    or after the session has quit, is never taken for the session's own."""
    from sketch2sim.optim.hysys import census

    time.sleep(seconds)
    pid = started = None
    killed = False
    try:
        session, table = APP["session"], APP["table"]
        pid, started = (session.own_pid, session.own_started) if session is not None else (None, None)
        found = {"recorded_pid": pid, "start_pending": APP["start_pending"]}
        if pid is None and table is not None and APP["start_pending"] and APP["start_filetime"] is not None:
            now = census(table)
            window = (APP["start_filetime"] - 10**7, APP["start_filetime"] + int(START_WINDOW_S * 10**7))  # FILETIME: 100 ns units
            new = {p for p in now.running - APP["listed_before"] if p in now.started and window[0] <= now.started[p] <= window[1]}
            found.update(new_in_window=sorted(new), new_running=sorted(now.running - APP["listed_before"]))
            if len(new) == 1:
                pid = min(new)
                started = now.started.get(pid)
        # said before the kill, so that main's own end, if it gets there first (the kill makes its pending COM call
        # fail), keeps the watchdog's status and exit code 3
        APP["watchdog_fired"] = {"seconds": seconds, "pid": pid, "killed": None}
        killed = bool(table.kill(pid, started)) if table is not None and pid is not None and started is not None else False
        APP["watchdog_fired"]["killed"] = killed
        try:
            rec("watchdog", seconds=seconds, pid=pid, started=started, killed=killed, **found)
        except Exception:
            pass
        print(f"PROBE 14: watchdog after {seconds} s: PID {pid} killed {killed}; see {PATHS['log']}", file=sys.stderr, flush=True)
        if killed:  # taskkill returns before the process is torn down: wait for it, as the session does after a kill
            deadline = time.monotonic() + 10.0
            while time.monotonic() < deadline and pid in census(table).running:
                time.sleep(0.5)
        try:
            oracles_after("watchdog")
        except Exception as error:
            print(f"PROBE 14: the watchdog's look at the oracle files: {error}", file=sys.stderr, flush=True)
        try:
            summary = APP["summary"]
            if summary is not None:
                summary["status"] = f"watchdog after {seconds} s (PID {pid} killed {killed})"
                write_json(PATHS["summary"], summary)
        except Exception as error:
            print(f"PROBE 14: the watchdog's summary: {error}", file=sys.stderr, flush=True)
        try:
            still_running()
        except Exception as error:
            print(f"PROBE 14: the watchdog's look at the processes: {error}", file=sys.stderr, flush=True)
    finally:  # whatever failed above, the run ends here
        os._exit(6 if (APP.get("oracle11_changed") or APP.get("oracle14_changed")) else 3)


def still_running():
    """The running AspenHysys.exe processes after the session has quit (decision 16's census; the entries listed with
    no thread before the start are left out). Anything but an empty list is printed on stderr."""
    from sketch2sim.optim.hysys import census

    table = APP["table"]
    if table is None:
        return []
    now = census(table)
    left = sorted(now.running - APP["listed_before"]) if now.error is None else f"unknown: {now.error}"
    if left:
        print(f"PROBE 14: AspenHysys.exe is still running at the exit: {left}. The probe kills only the process it started. "
              "Unless you started HYSYS yourself during the run, end it in the Task Manager.", file=sys.stderr, flush=True)
    return left


def new_summary(record, prediction):
    parts = {"0": "the catalytic law in a standalone PFR", "1": "the probe-11 oracle as saved", "2": "SRK", "3": "V-103 at 2.8 bar", "4": f"T-101 at {STAGES} stages",
             "5": "two catalytic beds", "6": "each bed to 655 C", "7": "guard and save", "8": "repeatability", "9": "failed column points"}
    summary = {"probe": "P14", "stamp": STAMP, "run_plan": "docs/optimization/M1_RUN_PLAN.md, run 1", "script": "tools/hysys_probes/hysys_cs4_acceptance_oracle.py",
               "script_sha256": APP.get("script_sha256"), "log": os.path.basename(PATHS["log"]), "status": "started", "prediction": prediction,
               "oracle11": {"case": os.path.basename(PATHS["oracle11"]), "record_stamp": record["stamp"], "sha256_before": APP["sha11_before"]},
               "oracle14": {"case": os.path.basename(PATHS["oracle14"]), "saved": False}}
    for k, what in parts.items():
        summary[f"part_{k}"] = {"what": what, "status": "not run"}
    return summary


def digest(summary):
    out = {"status": summary["status"]}
    for k in range(10):
        p = summary[f"part_{k}"]
        out[str(k)] = p.get("status")
    out["law"] = summary["part_0"].get("law")
    out["exits"] = summary["part_6"].get("exits")
    out["oracle14"] = summary["oracle14"]
    out["tolerance"] = summary["part_8"].get("headline")
    return out


def run(session, record, prediction, summary, skip9):
    law = part0(session, record, prediction, summary)
    case, comps = part1(session, record, summary)
    try:
        package_name = part2(case, comps, summary)
        part3(case, comps, summary)
        part4(case, comps, summary)
        part5(case, comps, law, prediction, summary)
        part6(case, comps, summary)
        payload = part7(session, case, comps, package_name, record, prediction, summary)  # closes the case after its save
    finally:
        if session.case is case:  # not closed yet: a stop or an error before part 7's close
            close_case(session, case, "the work copy")
        write_json(PATHS["summary"], summary)
    case = None
    try:
        case = part8(session, comps, record, summary, payload)
        if not skip9:
            part9(case, comps, summary, payload)
        else:
            summary["part_9"]["status"] = "skipped (--skip-part-9)"
    except Exception:  # the oracle is saved: a failure here is logged, and the run still ends normally
        APP["errors"] += 1
        tb = traceback.format_exc()
        rec("8-9.error", traceback=tb[-2500:])
        for k in ("8", "9"):
            if summary[f"part_{k}"]["status"] == "started":
                summary[f"part_{k}"].update(status="error", error=tb[-1500:])
    finally:
        if case is not None:
            close_case(session, case, "the copy of the new oracle")


def main(table=None, dispatch=None, skip9=False):
    from sketch2sim.optim.hysys import HysysSession, StartRefused, WindowsProcessTable, census

    os.makedirs(RESULTS, exist_ok=True)
    APP["script_sha256"] = safe(lambda: sha256_of(os.path.abspath(__file__)))
    rec("start", probe="P14", visible=VISIBLE, watchdog_s=WATCHDOG_SECONDS, results=RESULTS, python=sys.version.split()[0], stdout_note=STDOUT_NOTE,
        script_sha256=APP["script_sha256"], skip_part_9=skip9)
    missing = [p for p in (PATHS["oracle11"], PATHS["oracle11_json"]) if not os.path.isfile(p)]
    if missing:
        rec("refused", reason="the probe-11 oracle or its record is missing", missing=missing)
        return 5
    existing = [p for p in (PATHS["oracle14"], PATHS["oracle14_json"]) if os.path.exists(p)]
    if existing:
        rec("refused", reason="a probe-14 oracle or its record exists already: the acceptance target is never overwritten; move them away to run again", existing=existing)
        return 5
    try:
        record = load_record()
        prediction = predict(record)
        APP["sha11_before"] = sha256_of(PATHS["oracle11"])
    except (OSError, ValueError, KeyError, TypeError, IndexError, ArithmeticError, ImportError) as error:
        rec("refused", reason="the probe-11 record, the oracle or the reactor module cannot be read", error=f"{type(error).__name__}: {err(error)}")
        return 5
    rec("oracle11", path=PATHS["oracle11"], sha256=APP["sha11_before"], record_stamp=record["stamp"], X_record=record["X"], tolerance=record["tolerance"], prediction=prediction)
    summary = new_summary(record, prediction)
    APP["summary"] = summary
    write_json(PATHS["summary"], summary)
    table = table if table is not None else WindowsProcessTable()
    session = HysysSession(table, dispatch, visible=VISIBLE, log=session_log)
    APP["table"], APP["session"] = table, session
    before = census(table)
    APP["listed_before"] = before.listed if before.error is None else frozenset()
    threading.Thread(target=watchdog, args=(WATCHDOG_SECONDS,), daemon=True).start()
    code = 0
    try:
        APP["start_filetime"] = int((time.time() + FILETIME_EPOCH_S) * 10**7)  # the census's clock: a Windows FILETIME in UTC
        APP["start_pending"] = True
        try:
            session.start()
        except StartRefused as error:
            summary["status"] = f"refused: {err(error)}"
            return 4
        except Exception:
            summary.update(status="error at the start", error=traceback.format_exc()[-1500:])
            raise
        finally:
            APP["start_pending"] = False
        rec("dispatch", pid=session.own_pid, started=session.own_started, build=safe(lambda: str(session.app.ProgramBuild)))
        try:
            run(session, record, prediction, summary, skip9)
            summary["status"] = "completed" if not APP["errors"] else f"completed with {APP['errors']} error(s) in parts 8 and 9"
            code = 1 if APP["errors"] else 0
        except Stop as stop:
            APP["stopped"] = str(stop)
            summary["status"] = f"stopped: {stop}"
            for k in range(10):  # the part the stop came from, when it left its own status at "started"
                if summary[f"part_{k}"].get("status") == "started":
                    summary[f"part_{k}"]["status"] = f"failed: {stop}"
            rec("stopped", reason=str(stop), oracle_saved=APP["saved"])
            code = 7
        except Exception:
            APP["errors"] += 1
            tb = traceback.format_exc()
            rec("error", traceback=tb[-2500:])
            summary["status"] = "error"
            summary["error"] = tb[-1500:]
            code = 1
    except BaseException as error:  # Ctrl+C: the summary says so; main's finally still quits HYSYS and checks the files
        if not isinstance(error, Exception):
            summary["status"] = f"interrupted: {type(error).__name__}"
        raise
    finally:
        APP["end_steps"] = True
        try:
            rec("summary", **digest(summary))
        finally:
            try:
                session.quit()
            except Exception as error:  # the session could not end its own process: said loudly, and the run ends in an error
                APP["quit_failed"] = f"{type(error).__name__}: {err(error)}"
                rec("quit.error", error=APP["quit_failed"])
                print(f"PROBE 14: {error}", file=sys.stderr, flush=True)
                summary["status"] = f"{summary['status']}; the session's own HYSYS could not be ended"
            left = still_running()
            changed = oracles_after("after HYSYS has gone")
            copies_after()
            summary["still_running"] = left
            summary["oracle11"].update(sha256_after=APP["sha11_after"], unchanged=not APP["oracle11_changed"])
            if APP["sha14"] is not None:
                summary["oracle14"]["unchanged_since_save"] = not APP["oracle14_changed"]
            summary["work_copies"] = [{"file": os.path.basename(c["path"]), "tag": c["tag"], "source": c["source"], "identical_after_copy": c["identical_after_copy"],
                                       "identical_at_end": c.get("identical_at_end")} for c in APP["copies"]]
            fired = APP["watchdog_fired"]
            if fired:  # the watchdog's kill ended the run, whichever thread reaches the exit first
                summary["status"] = f"watchdog after {fired['seconds']} s (PID {fired['pid']} killed {fired['killed']}); then {summary['status']}"
            write_json(PATHS["summary"], summary)
            APP["summary_final"] = True
    if changed:
        return 6
    if APP["watchdog_fired"]:
        return 3
    return 1 if APP["quit_failed"] and code in (0, 7) else code


HELP = """\
HYSYS COM probe 14 (run 1 of docs/optimization/M1_RUN_PLAN.md): the acceptance oracle of D1 at the basis of decision
15, built on a copy of the cs4 oracle of probe 11:
  0  the catalytic law of Turton's Problem 13.11 in a standalone PFR, against the reactor module
  1  the probe-11 oracle as saved     2  SRK     3  V-103 at 2.8 bar     4  T-101 at 25 stages, feed at stage 12
  5  R-101 as two catalytic beds and a quench mixer     6  each bed's exit to 655 C, open loop, then closed loop
  7  guard and save: results/probe14_cs4_oracle.hsc and .json     8  repeatability (D1's tolerance)
  9  a failed column point timed at the caps 10,000 and 1000 (optional)

How to run it. Close every Aspen HYSYS window first: the start check of HysysSession (decision 16) refuses while an
AspenHysys.exe with a thread is listed, when tasklist fails, or when a listed entry's thread count cannot be read; an
entry with no thread is logged as ended_listed and never touched. From the root of the fork, with the fork's virtual
environment, start it with stdout redirected to results\\probe14_<stamp>_stdout.txt (--stamp gives that file and the
log the same stamp):

  cmd.exe
    set STAMP=20261127_180000
    .venv\\Scripts\\python.exe tools\\hysys_probes\\hysys_cs4_acceptance_oracle.py --stamp %STAMP% > tools\\hysys_probes\\results\\probe14_%STAMP%_stdout.txt

  Git Bash
    stamp=$(date +%Y%m%d_%H%M%S)
    .venv/Scripts/python.exe tools/hysys_probes/hysys_cs4_acceptance_oracle.py --stamp $stamp > tools/hysys_probes/results/probe14_${stamp}_stdout.txt

The probe takes about 5 to 10 minutes (the run plan's estimate): HYSYS starts (16 to 77 s), one new case and two
copies are opened, about 60 to 100 solves run, and part 9's failed points take one to two minutes.
"""

EPILOG = """\
Environment:
  PROBE_VISIBLE=1     show the HYSYS window (default: invisible)
  PROBE_WATCHDOG=<s>  after this many seconds (default 1200, twice the run plan's upper estimate) kill the HYSYS
                      process the session started; exit code 3

Files, all in tools\\hysys_probes\\results:
  read     probe11_cs4_oracle.hsc   copied and hashed only: never opened, never saved (sha256 before and after)
           probe11_cs4_oracle.json  the oracle's readings, its repeatability, Turton's values
           probe13_cs4_segments_stages.json  optional: probe 13's 25-stage row, set beside part 4
  written  probe14_<stamp>.jsonl, probe14_<stamp>_summary.json   one record per step; the run in one structure
           probe14_cs4_oracle.hsc, probe14_cs4_oracle.json    the new oracle and its record (kept in git), written
                                                               only when the guard of part 7 passes
           probe14_part0_<stamp>.hsc                          the standalone PFR of part 0 (git-ignored)
           probe14_work_<tag>_<stamp>.hsc                     the copies HYSYS opens (main, R); git-ignored, never saved

Exit codes: 0 the run reached its end; 1 an exception (the traceback is in the log; after part 7 the oracle stays
saved), or the session's own HYSYS could not be ended; 2 bad arguments; 3 watchdog; 4 the start check refused; 5 an
input is missing or unreadable, or a probe-14 oracle exists already; 6 an oracle file changed; 7 a stop: a step did
not converge after its stated retries or the case is not in the state the next step needs (nothing is saved as an
oracle after a stop before part 7).
"""


def stamp_type(text):
    try:
        datetime.strptime(text, "%Y%m%d_%H%M%S")
    except ValueError:
        raise argparse.ArgumentTypeError(f"{text!r} is not a stamp of the form YYYYMMDD_HHMMSS") from None
    return text


def parse_args(argv=None):
    """--help ends here, before any file is written. --stamp replaces the stamp taken at start-up."""
    parser = argparse.ArgumentParser(prog="hysys_cs4_acceptance_oracle.py", description=HELP, epilog=EPILOG, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--stamp", type=stamp_type, metavar="YYYYMMDD_HHMMSS",
                        help="the stamp in the names of the log, the summary and the work copies (default: the time of start-up)")
    parser.add_argument("--skip-part-9", action="store_true", help="leave out part 9 (the failed column points, about 2 minutes)")
    args = parser.parse_args(argv)
    if args.stamp:
        set_paths(RESULTS, args.stamp)
    if os.path.exists(PATHS["log"]):
        parser.error(f"a log with this stamp exists already: {PATHS['log']}")
    return args


def entry(argv=None):
    """The command line: parse, run main(), and settle the exit code whatever path main() left by."""
    args = parse_args(argv)
    try:
        code = main(skip9=args.skip_part_9)
    except BaseException as error:  # KeyboardInterrupt too: HYSYS must not be left running
        rec("fatal", traceback=traceback.format_exc()[-2500:])
        session = APP.get("session")
        if session is not None:
            try:
                session.quit()
            except Exception as quit_error:
                print(f"PROBE 14: {quit_error}", file=sys.stderr, flush=True)
        summary = APP.get("summary")
        text = None
        if summary is not None and APP.get("end_steps") and not APP.get("summary_final"):
            text = f"{summary.get('status')}; then {type(error).__name__} in the end steps"  # main's finally did not finish its write
        elif summary is not None and not APP.get("end_steps"):
            text = f"error before the run: {type(error).__name__}"  # main left before its try (its finally never ran)
        if text is not None:
            try:
                summary["status"] = text
                write_json(PATHS["summary"], summary)
            except Exception as write_error:
                print(f"PROBE 14: the summary could not be written: {write_error}", file=sys.stderr, flush=True)
        code = 1
    if not APP["after_checked"]:
        oracles_after("end")
    if APP.get("watchdog_fired"):  # the watchdog's kill ended the run, whichever thread got here
        code = 3
    if APP["oracle11_changed"] or APP["oracle14_changed"]:  # whatever path main left by (probe 13's form)
        code = 6
    rec("done", exit_code=code, log=PATHS["log"], summary=PATHS["summary"])
    if code != 0:
        why = {1: "an exception was logged, or the session's own HYSYS could not be ended", 4: "not started: the start check refused",
               5: "not started: an input is missing or unreadable, or a probe-14 oracle exists", 6: "AN ORACLE FILE CHANGED",
               7: "stopped: a step did not converge or the case is not as expected"}.get(code, "")
        print(f"PROBE 14 ended with exit code {code} ({why}): see {PATHS['log']}", file=sys.stderr, flush=True)
    return code


if __name__ == "__main__":
    sys.exit(entry())
