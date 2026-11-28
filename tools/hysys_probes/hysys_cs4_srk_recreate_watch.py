"""HYSYS COM probe 18 (P18): HDA Set re-created on SRK: removed with the package's collection, SRK, built again, attached.

Run 1c of docs/optimization/M1_RUN_PLAN.md (section 2.4). On 2026-11-28 probe 17 (hysys_cs4_srk_remedy_watch.py, run
1b) called Remove("HDA Set") on the live package's reaction sets (pkg.ReactionPackage.ReactionSets) of the converged
closed-loop cs4 case, inside a basis change with the solver held. The call returned, by name, and the reads after it in
the same block showed the set off the package and gone from the case's sets as well, and R-101's set read raising
E_FAIL (facts file section 20). Probe 17's rule wanted the set kept in the case, to associate it again after the switch,
so it stopped there. Haochen chose on 2026-11-28 ("(a) Probe 18 (Recommended)") to build on that reading: remove HDA
Set, switch to SRK, re-create HDA Set (probe 11's definition) and associate it, end the basis change, attach it to R-101
afterwards, release, probe 14's sequence; nothing saved. If it passes, P16 uses this as its part 2, with the snapshot
taken on the re-created set. Its purpose (the rule of two runs in a row that stop short): every step it reaches ends
with a classified outcome, in the summary's "outcomes" and the log's "outcome" records.

The steps, on a copy of the probe-11 oracle (results/probe18_work_main_<stamp>.hsc; the oracle itself is never opened):
  1  the copy opened and checked as probe 14's part 1 checked it (on a subset of its reads): a stop (exit 7) if it does
     not read as the oracle
  2  probe 15's caps under the hold (T-101 1000, the recycles 20), read back; one release (the baseline) and, when T-101
     then reads unconverged or its products unknown, one cf.Run() (E1's follow-up): a stop if a cap does not read back
     or the case is not converged after them. The caps hold to the end (nothing is saved)
  3  the re-creation, inside one basis change with the solver held and then outside it with the solver still held, each
     step in its own deadline block of 120 s, each call recorded as soon as it returns, with no retry of the same call:
       3.before          outside a basis change, before the hold: probe 17's reads (the package, its components and
                         sets, R-101's set, the case's sets), the case's reactions (rpm.Reactions.Names) and HDA's law
                         as saved (read_kinetic; its heat of reaction may raise: kept as its error); recorded only: the
                         Count of both reaction-set lists (no handle to HDA Set is held: run 1b held none). Judged: the
                         case as run 1b found it before its removal (the package Peng-Robinson, HDA Set in the
                         package's and in the case's sets, R-101's set HDA Set); a law that could not be read is
                         recorded, not a stop
       3.hold            probe 17's hold, judged: its write raising, or a read-back other than held, is a stop
       3.start_basis_change   probe 17's (its return value recorded)
       3.remove          probe 17's removal: Remove("HDA Set") on the package's collection and, only after a COM error
                         that is not a wait, Remove(its position in Names) (each return value recorded); then the judged
                         reads, recorded at once (3.remove.judged): the package's and the case's sets (HDA Set listed in
                         neither: in run 1b the package's and the case's sets then read empty; that the removal deleted
                         the set is inferred, facts file section 20), the case's reactions, their Count and HDA by name
                         (which must agree: whether HDA stayed, reaction_kept); then the reads kept for the record
                         (3.remove.recorded): HDA Set by name in the case and R-101's set through the old and through a
                         fresh handle (expected to raise: HDA Set read by name or through the fresh handle is a stop),
                         both Counts (an empty list against a Names that returned nothing)
       3.switch          PropertyPackageName = "SRK", read back with the package's sets and its components (the same
                         components as in 3.before, in the same order: step 4's conversion indexes them by step 1's)
       3.recreate        probe 11's build of HDA Set and HDA, in its order: ReactionSets.Add("HDA Set") (the new set's
                         name read and judged), then the package's sets read (recorded only: HDA Set there before
                         AssociateFluidPackage would mean one list for both, or an Add that associates); when HDA went
                         with the set, Reactions.Add("HDA", "kineticrxn") (the new reaction's name read and judged), its
                         four reactants, the stoichiometry and both orders; when it stayed, the case's HDA, its
                         reactants, stoichiometry and orders not written; HDA made active in the set; then, on both
                         paths, Basis 2, the six Arrhenius parameters and ReactionPhase 0 last (a kept HDA too: probe 10
                         found that activation sets Basis 3 and ReactionPhase 1 on a new reaction). Each write read back;
                         the build recorded as soon as it returns (3.recreate.built); then judged (3.recreate.judged): HDA
                         active in the new set, HDA Set in the case's sets; then HDA's law read (3.recreate.law) and
                         compared with 3.before's (the numbers within relative 1e-9, the units and the base component
                         exactly): a difference is recorded in the outcome, not a stop
       3.associate       the new set's AssociateFluidPackage(pkg), on the handle ReactionSets.Add returned (its return
                         value recorded); read back: the package's sets (HDA Set there), the case's sets
       3.end_basis_change   probe 17's (its return value recorded)
       3.after_reads     outside the basis change, the solver still held. Judged, recorded at once
                         (3.after_reads.judged): CanSolve first (it must still read held, else the stop "the solver no
                         longer reads held after EndBasisChange"), the package (SRK), its sets (HDA Set), the case's sets
                         (exactly ["HDA Set"]), HDA in the case's reactions, HDA active in HDA Set. Recorded only, never a
                         stop: the caps (read only, never written: whether the switch keeps them is untested), R-101's
                         set through the handle taken before the hold, and HDA's law (3.after_reads.law), compared with
                         3.before's (a difference recorded)
       3.r101_set        R-101's ReactionSet written, always, with the case's HDA Set (probe 11's order: after
                         EndBasisChange), through a handle taken in this block (Operations.Item, as probe 11 wrote through
                         a handle it had just taken; run 1b's read through the handle taken before the hold raised), and
                         read back through it (judged, recorded at once); recorded only: the read-back through the
                         handle taken before the hold
       3.pre_release_windows   one monitor sample (Win32 only): a dialog (#32770) that reads visible and is new since the
                         step-3 baseline is a stop, with its title and child texts, so that the release is not made while
                         a box stands; any other new window is recorded (other_new_windows), never a stop; a window read
                         that failed is recorded as failed, never as no new windows
     A refusal, a COM error or a failed read-back in a call or a read that a step judges is a stop (exit 7) or, when the
     call waits, a deadline (exit 8). HDA Set by name in the case and R-101's set through a fresh handle (3.remove) stop
     the run when they still find HDA Set; the other reads recorded for the record (both Counts, the old handle's reads,
     the package's sets after ReactionSets.Add, the laws' comparisons, the caps after EndBasisChange) never stop it. Then
     the release under the deadline of 330 s: its write raising, or a wait for IsSolving that does not end normally, is a
     stop
  4  if the release returns: probe 14's part 2 after its release (the column run, up to two settle passes, the one
     stated retry of T-101 from its start-up specifications), under the same deadline of 330 s
The case is closed without saving.

How this run differs from probe 17's (run 1b): step 3. The removal is now expected to leave HDA Set listed in neither
the package's nor the case's sets (in run 1b they then read empty; that the removal deleted the set is inferred: facts
file section 20), so a set still found in the case is the stop, and the reads after it add the set by name and the
case's reactions (and both Counts, recorded only; HDA Set by name and R-101's set through a fresh handle stop the run
when they still find HDA Set); the switch reads the package's components as well; the set is re-created by probe 11's
build (and HDA with it when HDA went with the set; a kept HDA gets probe 11's writes after activation again: Basis, the
six Arrhenius parameters, ReactionPhase) instead of associated again; R-101's set is written once, always, after
EndBasisChange and through a handle taken just before (probe 11's order and way), where probe 17 wrote it only when
needed, inside the basis change and through the handle taken before the hold; the reads after EndBasisChange require
the solver still held and the case's sets to read exactly HDA Set, and R-101's set there is recorded, not judged. Steps
1, 2 and 4, the monitor, the deadlines (120 s per step's block, 330 s for the release and step 4), the watchdog (1200 s)
and the rule that nothing is saved are probe 17's.

The harness as amended in fix rounds 1 and 2 (2026-11-28): a stop writes its outcome first, then takes one monitor
sample and keeps the windows new since the baseline, with their texts (or the failed window read), in a record
"stop.windows" merged into that outcome, and the monitor's summary classifies the step that stopped (also when the close
was ended by its deadline after the stop); an exception at a call (one not made through safe()) gives the step that was
running its outcome: a COM error (pywintypes.com_error, an error whose text carries an RPC_GONE code, or any error once
a COM error has said that the process is gone) "raised: ..." (or "the process went away (...)"), and the run ends as a
stop (exit 7), every reached step classified; an error that is not a COM error (a bug of the probe, or the session's
error when its own HYSYS could not be ended after a deadline) "raised (not a COM error): ...", and the run ends in the
error exit as before (exit 1); once a COM error has said that the process is gone with no deadline acting (a crash),
no step is entered, and after step 4's block the run does not go on: every reached step without an outcome gets "the
process went away (gone at <step>)" and the run ends as a stop (exit 7); RPC_S_CALL_FAILED_DNE counts as the process
gone (RPC_E_DISCONNECTED does not: a live server can give it for one disconnected object); before HYSYS starts, the
probe-11 oracle's sha256 must be the recorded one (exit 6), and a stamp whose log, summary or work copy exists is
refused (exit 2); the summary keeps the session's exit record (quit, killed), and classifies 3.release only when it was
reached; the sample before the release gives the windows only, no CPU verdict; values that are not plain are recorded
as their repr(), never through str() (a COM call).

What is measured outside COM, by the monitor thread every 5 s from just after the start to the close (it never calls HYSYS): the CPU
seconds of the session's own AspenHysys.exe and whether it has exited, its working set, its top-level windows
(handle, class, title, visible) and, for a dialog of class #32770 or a window new since the baseline, its child
windows' texts; the CPU seconds of each sqlservr.exe. The step a deadline ended is classified from its own samples by
probe 15's rule: "solving" at 0.5 CPU s per s or more over the last 60 s; below 0.05, "waiting: a dialog (#32770)",
"waiting: a new window of another class" or "waiting: no new window"; else "unclear". If a box appears, the record
keeps whether it reads visible and its text. The classification is derived from the samples, not a HYSYS reading.

Exit codes: 0 the release after the re-creation returned and step 4 ran (whatever the state); 7 a stop: a step's
outcome is not the one the next step needs (the summary's outcomes name it), a COM error at a call or the process gone
with no deadline included; 8 a deadline ended a step (deadline_step names it); 1 an error that is not a COM error (a bug
of the probe, the step's outcome "raised (not a COM error): ...", the traceback in the record; or the session's error
when its own HYSYS could not be ended); 2 bad arguments, or a stamp already used; 3 the run's watchdog; 4 the start
check refused; 5 an input is missing or unreadable; 6 the probe-11 oracle changed, or is not the recorded one. The run
meets its purpose when it ends with 0, 7 or 8 and every step it reached has an outcome (the summary's "purpose_met").

COM members. The calls are probe 17's, with these additions: the case's reactions (rpm.Reactions: Names, Count, Item and
the name of what Item returns) and HDA's law read on the saved case (probe 14's read_kinetic); rpm.ReactionSets.Item of
a removed set; probe 11's build of a reaction set and a kinetic reaction (ReactionSets.Add, Reactions.Add and the names
of what they return, Reactants.Add, the reaction's writes, ActiveReactions.Add, AssociateFluidPackage), here on the live
package of the converged closed loop after the switch; after EndBasisChange, CanSolve, HDA Set's ActiveReactions and the
caps read; and reads that are recorded only, never a stop: the Count of both reaction-set lists, R-101's set through
the old handle, the package's sets right after ReactionSets.Add, the caps after EndBasisChange (HDA Set by name and
R-101's set through a fresh handle after the removal stop the run when they still find HDA Set). The return values of
StartBasisChange, Remove, AssociateFluidPackage and EndBasisChange are recorded.
The helpers are probe 17's (probe 15's and probe 14's, amended), named where they are defined; probe 11's constants A1
and E1 are copied with their derivation. Nothing is imported from another probe.
  FIRST EXECUTION  rpm.Reactions.Names and rpm.Reactions.Count (the case's reactions)
  FIRST EXECUTION  rpm.ReactionSets.Item of a removed set (expected to raise)
  FIRST EXECUTION  the Count of pkg.ReactionPackage.ReactionSets and of rpm.ReactionSets (the type library lists Count;
                   no probe has read it; reads only)
  FIRST EXECUTION  Remove by position on the package's collection (only if Remove by name raises a COM error that is not
                   a wait; the type library's Remove(index))
  FIRST EXECUTION  R-101's set read through a fresh handle after the removal
  FIRST EXECUTION  the switch to SRK with no reaction set listed on the converged closed loop (run 1b never reached it)
  FIRST EXECUTION  rpm.ReactionSets.Add of the name a removed set had
  FIRST EXECUTION  the activation of a kept HDA (a reaction that existed) in a new set (probe 10 measured activation on a
                   new reaction)
  FIRST EXECUTION  ActiveReactions.Names of the re-created set on the live SRK package (probe 10 read it on a new set in a
                   build)
  FIRST EXECUTION  the reaction built (when needed) and the new set associated on the live SRK package of the converged
                   closed loop after the switch (probe 14's part 0 built a kinetic set on SRK in a new case; probes 2, 10
                   and 11 built sets in a build)
  FIRST EXECUTION  EndBasisChange after the removal, the switch and the re-creation, on the live case
  FIRST EXECUTION  the release after the switch (probe 14's did not return; probes 15 and 17 never reached it)
R-101's ReactionSet written after EndBasisChange is probe 11's write, here after the removal of the set R-101 held, on
SRK and with the solver held (through a handle just taken, as probe 11's was).
"""

from __future__ import annotations

import argparse
import ctypes
import hashlib
import json
import math
import os
import shutil
import subprocess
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
if REPO not in sys.path:  # the fork's package: HysysSession
    sys.path.insert(0, REPO)

RESULTS = os.path.join(HERE, "results")
STAMP = datetime.now().strftime("%Y%m%d_%H%M%S")
# a backstop, probe 14's 1200 s: the steps' own bounds can add up to more (start up to 300 s, open about 7 s, the
# baseline and the calls before the release 120 s each, the release and step 4 330 s each, each kill's wait 30 s, Quit up
# to 90 s), but they end that long only when two stalls come together
WATCHDOG_SECONDS = int(os.environ.get("PROBE_WATCHDOG", "1200"))
VISIBLE = os.environ.get("PROBE_VISIBLE", "0") == "1"
DEADLINE_S = float(os.environ.get("PROBE_DEADLINE", "330"))  # step 3's release and step 4 (the approved deadline)
CALL_DEADLINE_S = 120.0  # step 2's baseline and follow-up, and step 3's calls before the release (probe 11's warm re-solves
# of the closed loop at sensitivity 1 took 0.78 to 1.47 s, facts file section 13)
MONITOR_S = float(os.environ.get("PROBE_MONITOR_S", "5"))
TRAIL_S = 60.0  # the classification's window: the last 60 s of a step
START_WINDOW_S = 60.0  # the watchdog's fallback takes only a process that started this soon after the start began
FILETIME_EPOCH_S = 11644473600  # seconds from 1601-01-01 to 1970-01-01: a Windows FILETIME from time.time()
T0 = time.time()
SENTINEL = -32767.0
WORK_PREFIX = "probe18_work_"
APP: dict = {}
PATHS: dict = {}


def set_paths(results, stamp):
    """Every file this probe reads or writes, from the results folder and the stamp (the tests point it elsewhere)."""
    global RESULTS, STAMP
    RESULTS, STAMP = results, stamp
    PATHS.update(
        log=os.path.join(results, f"probe18_{stamp}.jsonl"),
        summary=os.path.join(results, f"probe18_{stamp}_summary.json"),
        oracle11=os.path.join(results, "probe11_cs4_oracle.hsc"),  # never opened, never saved: copied and hashed only
        oracle11_json=os.path.join(results, "probe11_cs4_oracle.json"),
    )


def reset_state():
    APP.clear()
    APP.update(sha11_before=None, sha11_after=None, oracle11_changed=False, after_checked=False, copies=[], errors=0, session=None, table=None,
               listed_before=frozenset(), summary=None, start_pending=False, start_filetime=None, write_lock=threading.Lock(), rec_lock=threading.Lock(),
               quit_failed=None, watchdog_fired=None, end_steps=False, summary_final=False, monitor=None, sampler=None, baseline_windows=None,
               step_deadlines={}, gone_at=None, labels=[], raised_at=None, stopped_at=None, wait_idle_error=None, session_records={})


set_paths(RESULTS, STAMP)
reset_state()

# ------------------------------------------------------------------ data (probe 14's names; the fork's build and probe 11)
REACTOR = "R-101 Reactor"
HEATED, QUENCH, EFFLUENT = "Heated Feed", "Quench Gas", "Reactor Effluent"
OLD_RXN, OLD_SET = "HDA", "HDA Set"
COLUMN = "T-101 Benzene Column"
COLUMN_PRODUCTS = ("Benzene Product", "Drum Gas", "Column Bottoms")
RCYS = ("RCY-1", "RCY-2")
SENS_MEMBERS = ("FlowSensitivityValue", "TempSensitivityValue", "PresSensitivityValue", "CompSensitivityValue", "EnthSensitivityValue", "VapFracSensitivityValue")
THREE_SPECS = ("Benzene Purity", "Benzene Recovery", "Condenser Temperature")
STARTUP_SPECS = ("Reflux Ratio", "Distillate Rate", "Ovhd Vap Rate")  # probe 11's start-up specifications (their goals are in the case)
PACKAGE = "SRK"  # decision 15 (5), as probe 14 wrote it
COLUMN_CAP = 1000  # step 2 (probe 11 measured a failed point at this cap in 3.6 s at 42 stages)
RECYCLE_CAP = 20  # step 2: the recycles' MaximumIterationsValue (100 in the oracle)
CPU_SOLVING = 0.5  # CPU s per s at or above which a stall is classified "solving"
CPU_WAITING = 0.05  # CPU s per s below which a stall is classified as waiting
DIALOG_CLASS = "#32770"  # the window class of a Windows dialog box

# HDA's definition, copied from probe 11 (tools/hysys_probes/hysys_cs4_oracle.py, its data and phase_a), which took the
# rate law and its conversion from probe 10 (hysys_kinetic_pfr_probe.py): Luyben's 2002 HYSYS model, A = 3.686e6
# lbmol/(ft3 min psia^1.5) and E = 90,800 Btu/lbmol, in the units HYSYS reports after Basis = 2 (BasisUnits kPa, RateUnits
# kgmole/m3-s: facts file section 12). Copied, not imported (nothing is imported from another probe)
LBMOL, FT, PSI = 0.45359237, 0.3048, 6.894757293168361
A1 = 3.686e6 * (LBMOL / (FT**3 * 60.0)) / PSI**1.5  # Luyben 2002, kgmole/(m3 s kPa^1.5) (probe 10)
E1 = 90800.0 * 2.326  # kJ/kgmole
REACTANTS = ("Toluene", "Hydrogen", "Benzene", "Methane")  # probe 11's order of rxn.Reactants.Add
DEFINITION = (("ReactantStoichCoefValue", (-1.0, -1.0, 1.0, 1.0)), ("ComponentForwardOrderValue", (1.0, 0.5, 0.0, 0.0)),
              ("ComponentReverseOrderValue", (0.0, 0.0, 0.0, 0.0)))  # probe 11: written before ActiveReactions.Add
LAW = (("Basis", 2),  # rbPartialPressBasis
       ("ForwardFrequencyFactor", A1), ("ForwardActivationEnergy", E1), ("ForwardTemperatureExponent", 0.0),
       ("ReverseFrequencyFactor", 0.0), ("ReverseActivationEnergy", E1), ("ReverseTemperatureExponent", 0.0),
       ("ReactionPhase", 0))  # probe 11: written after ActiveReactions.Add (here for a kept HDA too); ptVapourPhase last
COMPARED = ("Basis", "ReactionPhase", "ReactantStoichCoefValue", "ComponentForwardOrderValue", "ComponentReverseOrderValue",
            "ForwardFrequencyFactor", "ForwardActivationEnergy", "ForwardTemperatureExponent", "ReverseFrequencyFactor",
            "ReverseActivationEnergy", "ReverseTemperatureExponent",
            "BasisUnits", "RateUnits", "BaseComponent")  # HDA's law, as 3.recreate and 3.after_reads compare it with 3.before's
COMPARED_EXACT = ("BasisUnits", "RateUnits", "BaseComponent")  # compared as exact values; the others as numbers
REL_TOL = 1e-9  # a read-back, and the law's comparison, agree within this relative difference
# the probe-11 oracle as recorded (facts file sections 19 and 20): a copy is made only of this file
ORACLE11_SHA256 = "e53fc107678c3ff87753acf06b2b65ff5dd0d1a6f9244fba43337fb9245b2b60"


class Stop(Exception):
    """The case is not in the state the next step needs."""


# ------------------------------------------------------------------ harness (probe 14's; rec() with a lock)
def rec(step, **kw):
    """One JSON line per step in the log, and the same line (cut at 700 characters) on stdout (probe 14's), under a lock:
    the monitor writes from its own thread."""
    with APP["rec_lock"]:
        entry = {"t": round(time.time() - T0, 2), "step": step, **kw}
        with open(PATHS["log"], "a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry, default=str, ensure_ascii=False) + "\n")
        print(f"[{entry['t']:8.2f}s] {step}: {json.dumps(kw, default=str, ensure_ascii=False)[:700]}", flush=True)
        return entry


def err(error):
    return str(error).replace("\n", " ")[:300]


RPC_GONE = ("-2147023170", "-2147023174",  # RPC_S_CALL_FAILED (a call pending when the server died), RPC_S_SERVER_UNAVAILABLE
            "-2147023169")  # RPC_S_CALL_FAILED_DNE (fix round 1; RPC_E_DISCONNECTED left out in fix round 2: a live server can give it
# for one object it disconnected, a deleted set for example)


def note_gone(error):
    """Changed from probe 14: the first COM error that says the HYSYS process is gone records the monitor's label at that
    moment (APP["gone_at"]), which is the call that was pending when a deadline or the watchdog killed the process; the
    calls after it fail too, and would otherwise move the label on before the deadline raises."""
    if APP.get("gone_at") is None and any(code in str(error) for code in RPC_GONE):
        monitor = APP.get("monitor")
        APP["gone_at"] = monitor.label if monitor is not None else "before the monitor"


def is_com_error(error):
    """Fix round 1: a COM error, for the catch-all of run(): pywin32's pywintypes.com_error, or an error whose text carries
    one of the RPC_GONE codes. Anything else is an error that is not a COM error (the catch-all also counts any error once
    the process is gone, and never the session's SessionError)."""
    try:
        import pywintypes

        if isinstance(error, pywintypes.com_error):
            return True
    except ImportError:
        pass
    return any(code in str(error) for code in RPC_GONE)


def safe(fn):
    """fn(), or {"error": text} (probe 14's): a failed COM call becomes a logged value, it is not hidden."""
    try:
        return fn()
    except Exception as error:
        note_gone(error)
        return {"error": err(error)}


def num(value):
    """A float, or None for the -32767 'unknown' sentinel, NaN and anything that is not a number (probe 14's)."""
    try:
        v = float(value)
    except (TypeError, ValueError):
        return None
    if math.isnan(v) or v <= SENTINEL + 1.0:
        return None
    return v


def fl(value):
    """A real number that was already read, as a float; None for an error dict, None, text or the sentinel (probe 14's)."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return num(value)


def plain(value):
    """A value that json can write as it is (probe 14's). Fix round 2: anything else as its repr(), which on a COM object
    makes no COM call (str() would call its default member)."""
    if isinstance(value, (bool, int, float, str)) or value is None:
        return value
    if isinstance(value, (tuple, list)):
        return [plain(v) for v in value]
    return repr(value)


def names(collection):
    """The Names of a HYSYS collection; a failed read raises (probe 14's: the caller wraps it in safe())."""
    raw = collection.Names
    return [] if raw is None else [str(n) for n in raw]


def try_assign(obj, member, value):
    """Write a member, then read it back (probe 14's)."""
    try:
        setattr(obj, member, value)
        res = "ok"
    except Exception as error:
        note_gone(error)
        res = err(error)
    back = safe(lambda: getattr(obj, member))
    return {"write": res, "readback": back if isinstance(back, dict) else plain(back)}


def ok(result):
    """A try_assign result, or a safe((call, "ok")) result, that says the write or the call returned (probe 14's)."""
    return result == "ok" or (isinstance(result, dict) and result.get("write") == "ok")


def is_srk(write, name):
    """Probe 14's: a PropertyPackageName write that returned, and a read-back that names SRK (or Soave-Redlich-Kwong)."""
    return ok(write) and isinstance(name, str) and ("SRK" in name.upper() or "SOAVE" in name.upper())


def write_json(path, payload):
    """Probe 14's: through a temporary file and os.replace, under one lock, with its logged in-place fallback."""
    tmp = f"{path}.{os.getpid()}.{threading.get_ident()}.tmp"
    text = json.dumps(payload, indent=1, default=str, ensure_ascii=False)
    with APP["write_lock"]:
        try:
            with open(tmp, "w", encoding="utf-8") as handle:
                handle.write(text)
                handle.flush()
                os.fsync(handle.fileno())
            for _attempt in range(10):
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


def banner(text):
    line = "!" * 100 + f"\nPROBE 18: {text}\n" + "!" * 100
    print(line, flush=True)
    print(line, file=sys.stderr, flush=True)


def oracle_after(where):
    """Probe 14's oracles_after, for the one oracle this probe reads: its sha256 against the one taken at the start; a
    difference is logged, printed loudly and makes the exit code 6."""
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
    rec("oracle.after", **out)
    return APP["oracle11_changed"]


def work_copy(source, sha, tag):
    """Probe 14's: a fresh copy of the oracle, results/probe18_work_<tag>_<stamp>.hsc, the only kind of file HYSYS is given."""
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
    """Probe 14's: the work copies against their source's hash at the end (no copy is ever saved)."""
    for c in APP["copies"]:
        try:
            c["identical_at_end"] = sha256_of(c["path"]) == c["sha256"]
        except OSError as error:
            c["identical_at_end"] = f"unreadable: {err(error)}"
    rec("copies.after", copies=[{"file": os.path.basename(c["path"]), "identical_at_end": c.get("identical_at_end")} for c in APP["copies"]])
    return [{"file": os.path.basename(c["path"]), "identical_after_copy": c["identical_after_copy"], "identical_at_end": c.get("identical_at_end")} for c in APP["copies"]]


def load_record():
    """What this probe takes from probe11_cs4_oracle.json (a part of probe 14's load_record). A missing key raises, and
    the caller refuses to start."""
    with open(PATHS["oracle11_json"], encoding="utf-8") as handle:
        d = json.load(handle)
    snap, tol = d["snapshot"], d["acceptance_tolerance"]
    return {"stamp": d["stamp"], "components": list(snap["components"]), "X": float(snap["reactor"]["conversion"]),
            "tolerance": {k: float(tol[k]["spread"]) for k in ("tightened", "default")}, "trays": snap["column"]["trays"],
            "feed_stages": list(snap["column"]["feed_stages"]), "column_cap": d["measurements"]["column_cap"]["read"]}


# ------------------------------------------------------------------ the solver (probe 14's)
def wait_idle(solver, timeout=None):
    """Probe 14's quiescence wait: poll Solver.IsSolving until it reads False. The seconds waited; -1.0 on a timeout;
    None when IsSolving cannot be read (logged here). Changed: the default timeout outlasts the deadline (DEADLINE_S plus
    60 s), so that a solver that stays busy after its call returned is ended by the deadline, not recorded as a return."""
    timeout = DEADLINE_S + 60.0 if timeout is None else timeout
    started = time.perf_counter()
    while time.perf_counter() - started < timeout:
        try:
            if not bool(solver.IsSolving):
                return round(time.perf_counter() - started, 3)
        except Exception as error:
            note_gone(error)
            APP["wait_idle_error"] = err(error)  # fix round 1: for 3.release's stop (the steps 2 and 4 do as before)
            rec("wait_idle.error", error=err(error))
            return None
        time.sleep(0.1)
    return -1.0


def hold(case):
    """CanSolve = False, read back (probe 14's). The read-back, for the log."""
    case.Solver.CanSolve = False
    return safe(lambda: bool(case.Solver.CanSolve))


def resolve(case, label):
    """Release the solver and wait until it is idle; time the call and the wait (probe 14's). Amended: the result is
    logged here as soon as it is known, so that a deadline which ends the block around the call cannot lose it."""
    t = time.perf_counter()
    case.Solver.CanSolve = True
    call = time.perf_counter() - t
    idle = wait_idle(case.Solver)
    out = {"label": label, "call_s": round(call, 3), "idle_s": idle, "total_s": round(time.perf_counter() - t, 3)}
    out["can_solve"] = safe(lambda: bool(case.Solver.CanSolve))
    rec("release", **out)
    return out


def open_work(session, path, label):
    """Probe 14's: HysysSession.open; only a work copy is ever opened, never the oracle."""
    oracle = os.path.normcase(os.path.abspath(PATHS["oracle11"]))
    if not os.path.basename(path).startswith(WORK_PREFIX) or os.path.normcase(os.path.abspath(path)) == oracle:
        raise RuntimeError(f"refusing to open {path}: it is not a {WORK_PREFIX} copy")
    started = time.perf_counter()
    case = session.open(path)
    rec("open", label=label, path=path, seconds=round(time.perf_counter() - started, 2))
    return case


def close_case(session, case, label):
    """Close(False): nothing is saved (probe 14's)."""
    result = safe(lambda: (case.Close(False), "closed without saving")[1])
    if session is not None and session.case is case:
        session.case, session.held = None, False
    rec("close", label=label, result=result)


# ------------------------------------------------------------------ reads and the column (probe 14's)
def toluene(case, comps, name):
    i = comps.index("Toluene")
    v = num(case.Flowsheet.MaterialStreams.Item(name).ComponentMolarFlowValue[i])
    return None if v is None else v * 3600.0


def conversion(case, comps):
    """Probe 11's definition (probe 14's copy): toluene converted over all toluene fed to the reactor (both feeds)."""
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
    """The three products of T-101 read a flow (probe 14's: CfsConverged alone is not trusted)."""
    S = fs.MaterialStreams
    return all(num(safe(lambda n=n: S.Item(n).MolarFlow.GetValue("kgmole/h"))) is not None for n in COLUMN_PRODUCTS)


def column_run(cf, solver, label):
    """cf.Run() with its timing, the flag and the active specs (probe 14's). Amended: logged here, as resolve() is."""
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
    rec("column_run", **res)
    return res


def column_follow_up(case, label):
    """Probe 14's (E1's follow-up): cf.Run() only on a column that is not converged or whose products read unknown."""
    fs = case.Flowsheet
    cf = fs.Operations.Item(COLUMN).ColumnFlowsheet
    before = {"converged": safe(lambda: bool(cf.CfsConverged)), "products_known": safe(lambda: products_known(fs))}
    if before["converged"] is True and before["products_known"] is True:
        return None
    rec("follow_up", label=label, **before)  # amended: the reads that call for the run, logged before it
    run = column_run(cf, case.Solver, f"cf.Run() after the release ({label})")
    run["after_release"] = before
    return run


def settle(case, label, passes=2):
    """Probe 14's: when T-101 stands converged with known products but a recycle that is not ignored does not read
    Converged, one more hold and release, up to two."""
    fs = case.Flowsheet
    cf = fs.Operations.Item(COLUMN).ColumnFlowsheet
    rows = []
    for k in range(passes):
        flags = recycle_flags(fs)
        if not (safe(lambda: bool(cf.CfsConverged)) is True and safe(lambda: products_known(fs)) is True and any(v not in (1, 2) for v in flags.values())):
            break
        rec("settle", label=f"{label}: release {k + 2}", recycles_before=flags)  # amended: logged before the release, which may not return
        held = hold(case)
        rec("settle.hold", label=f"{label}: release {k + 2}", can_solve_held=held)  # amended
        row = resolve(case, f"{label}: release {k + 2}")
        row.update(can_solve_held=held, recycles_before=flags, recycles_after=recycle_flags(fs))
        rows.append(row)
    return rows


def column_restart(case, label):
    """Probe 14's part-2 retry: T-101 from its start-up specifications, then on its three final specifications again."""
    cf = case.Flowsheet.Operations.Item(COLUMN).ColumnFlowsheet
    specs = cf.Specifications
    every = names(specs)
    out = {"goals": {n: safe(lambda n=n: plain(specs.Item(n).GoalValue)) for n in STARTUP_SPECS}}
    out["startup_active"] = {n: safe(lambda n=n: (setattr(specs.Item(n), "IsActive", n in STARTUP_SPECS), "ok")[1]) for n in every}
    rec("column_restart", label=f"{label}: start-up specifications", goals=out["goals"], active=out["startup_active"])  # amended: before the run
    out["startup"] = column_run(cf, case.Solver, f"{label}: start-up specifications")
    out["final_active"] = {n: safe(lambda n=n: (setattr(specs.Item(n), "IsActive", n in THREE_SPECS), "ok")[1]) for n in every}
    rec("column_restart", label=f"{label}: final specifications", active=out["final_active"])  # amended: before the run
    out["final"] = column_run(cf, case.Solver, f"{label}: final specifications")
    out["converged"] = out["final"]["converged"] is True and safe(lambda: products_known(case.Flowsheet)) is True
    return out


def after_release(case, comps, label, run_column=False, follow_up=True):
    """Probe 14's: T-101 (cf.Run() when asked, else only when needed; nothing when follow_up is False), the settle
    passes, the state read."""
    fs = case.Flowsheet
    cf = fs.Operations.Item(COLUMN).ColumnFlowsheet
    if run_column:
        run = column_run(cf, case.Solver, f"cf.Run() ({label})")
    else:
        run = column_follow_up(case, label) if follow_up else None
    passes = settle(case, label)
    return {"column_run": run, "extra_passes": passes, "state": state(case, comps)}


def read_param(obj, member):
    """A parameter read back: a plain double on V11 (probe 14's)."""
    try:
        raw = getattr(obj, member)
    except Exception as error:
        return {"error": err(error)}
    return {"plain": raw} if isinstance(raw, (bool, int, float, str)) else {"kind": type(raw).__name__, "Value": safe(lambda: float(raw.Value))}


def read_kinetic(rxn):
    """Probe 14's (probe 10's) read of a kinetic reaction."""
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


def package_reads(pkg, r101):
    """Probe 14's part-2 reads, through the handles taken before the hold, each in safe()."""
    return {"package": safe(lambda: str(pkg.PropertyPackageName)), "components": safe(lambda: names(pkg.Components)),
            "package_sets": safe(lambda: names(pkg.ReactionPackage.ReactionSets)), "R-101_set": safe(lambda: str(r101.ReactionSet.name))}


def state(case, comps):
    """The case in one compact structure: T-101, the recycles, the unknown streams, the conversion, the package (a part of
    probe 14's snapshot), each read in safe()."""
    fs = case.Flowsheet
    cf = safe(lambda: fs.Operations.Item(COLUMN).ColumnFlowsheet)
    if isinstance(cf, dict):
        return {"error": cf["error"], "converged": False}
    tray = safe(lambda: cf.Operations.Item("Main Tower"))
    out = {"package": safe(lambda: str(case.BasisManager.FluidPackages.Item(0).PropertyPackageName)),
           "column": {"converged": safe(lambda: bool(cf.CfsConverged)), "iterations": safe(lambda: plain(cf.CurrentIteration)), "cap": safe(lambda: plain(cf.MaximumIterations)),
                      "trays": safe(lambda: plain(tray.NumberOfTrays)), "feed_stages": safe(lambda: names(tray.FeedStages)), "products_known": safe(lambda: products_known(fs)),
                      "active": safe(lambda: names(cf.ActiveSpecifications))},
           "recycles": {n: safe(lambda n=n: recycle_state(fs, n)) for n in RCYS},
           "unknown_streams": safe(lambda: unknown_streams(fs)),
           "conversion": safe(lambda: conversion(case, comps))}
    col, rcy, unknown = out["column"], out["recycles"], out["unknown_streams"]
    out["converged"] = (col["converged"] is True and col["products_known"] is True and unknown == []
                        and all(isinstance(r, dict) and r.get("convergence") == 1 for r in rcy.values()))
    return out


def sensitivity_setting(recycles):
    """'tightened' when all six sensitivities of both recycles read 1, 'default' when they all read 10 (probe 14's)."""
    values = set()
    for r in recycles.values():
        sens = r.get("sensitivities") if isinstance(r, dict) else None
        if not isinstance(sens, dict):
            return None
        values.update(fl(v) for v in sens.values())
    return {frozenset({1.0}): "tightened", frozenset({10.0}): "default"}.get(frozenset(values))


# ------------------------------------------------------------------ the monitor (no COM)
class WinSampler:
    """What the monitor reads about a process, through Win32 calls (ctypes); it never calls HYSYS. A failed read raises,
    and the monitor logs it as an error value."""

    PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
    PROCESS_VM_READ = 0x0010
    WM_GETTEXT = 0x000D
    SMTO_BLOCK, SMTO_ABORTIFHUNG = 0x0001, 0x0002

    def __init__(self):
        from ctypes import wintypes

        self.wt = wintypes
        self.k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        self.u32 = ctypes.WinDLL("user32", use_last_error=True)
        self.psapi = ctypes.WinDLL("psapi", use_last_error=True)
        self.k32.OpenProcess.restype = wintypes.HANDLE
        self.k32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        self.k32.CloseHandle.argtypes = [wintypes.HANDLE]
        self.k32.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)] * 4
        self.psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD]
        self.WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        self.u32.EnumWindows.argtypes = [self.WNDENUMPROC, wintypes.LPARAM]
        self.u32.EnumChildWindows.argtypes = [wintypes.HWND, self.WNDENUMPROC, wintypes.LPARAM]
        self.u32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
        self.u32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
        self.u32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
        self.u32.IsWindowVisible.argtypes = [wintypes.HWND]
        self.u32.SendMessageTimeoutW.restype = ctypes.c_ssize_t
        self.u32.SendMessageTimeoutW.argtypes = [wintypes.HWND, wintypes.UINT, ctypes.c_size_t, ctypes.c_void_p, wintypes.UINT, wintypes.UINT,
                                                 ctypes.POINTER(ctypes.c_size_t)]

    def _open(self, pid, access=None):
        handle = self.k32.OpenProcess(self.PROCESS_QUERY_LIMITED_INFORMATION if access is None else access, False, pid)
        if not handle:
            raise OSError(f"OpenProcess({pid}) failed: error {ctypes.get_last_error()}")
        return handle

    def times(self, pid):
        """(kernel plus user CPU seconds, whether the process has exited: its exit time is set)."""
        handle = self._open(pid)
        try:
            t = [self.wt.FILETIME() for _ in range(4)]
            if not self.k32.GetProcessTimes(handle, *[ctypes.byref(x) for x in t]):
                raise OSError(f"GetProcessTimes({pid}) failed: error {ctypes.get_last_error()}")
            exit_time, kernel, user = ((x.dwHighDateTime << 32) | x.dwLowDateTime for x in t[1:])
            return round((kernel + user) / 1e7, 3), exit_time != 0
        finally:
            self.k32.CloseHandle(handle)

    def cpu_s(self, pid):
        return self.times(pid)[0]

    def working_set_mb(self, pid):
        class Counters(ctypes.Structure):
            _fields_ = [("cb", self.wt.DWORD), ("PageFaultCount", self.wt.DWORD), ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t), ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                        ("QuotaNonPagedPoolUsage", ctypes.c_size_t), ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t)]

        for access in (self.PROCESS_QUERY_LIMITED_INFORMATION, self.PROCESS_QUERY_LIMITED_INFORMATION | self.PROCESS_VM_READ):
            handle = self._open(pid, access)
            try:
                c = Counters()
                c.cb = ctypes.sizeof(Counters)
                if self.psapi.GetProcessMemoryInfo(handle, ctypes.byref(c), c.cb):
                    return round(c.WorkingSetSize / 2**20, 1)
            finally:
                self.k32.CloseHandle(handle)
        raise OSError(f"GetProcessMemoryInfo({pid}) failed: error {ctypes.get_last_error()}")

    def _class(self, hwnd):
        buf = ctypes.create_unicode_buffer(256)
        self.u32.GetClassNameW(hwnd, buf, 256)
        return buf.value

    def _text(self, hwnd, fallback=False):
        """(text, how it was read). GetWindowTextW reads, without a message, the text Windows stores for another
        process's window; when that is empty and ``fallback`` is set, WM_GETTEXT is sent with SendMessageTimeoutW
        (SMTO_ABORTIFHUNG | SMTO_BLOCK, 500 ms), which a thread in a modal loop answers and a hung one does not block.
        Both reads on another process's dialog are first executions."""
        buf = ctypes.create_unicode_buffer(512)
        self.u32.GetWindowTextW(hwnd, buf, 512)
        if buf.value or not fallback:
            return buf.value, "GetWindowTextW" if buf.value else None
        result = ctypes.c_size_t(0)
        buf = ctypes.create_unicode_buffer(512)
        sent = self.u32.SendMessageTimeoutW(hwnd, self.WM_GETTEXT, 512, ctypes.cast(buf, ctypes.c_void_p), self.SMTO_BLOCK | self.SMTO_ABORTIFHUNG, 500,
                                            ctypes.byref(result))
        if not sent:
            return "", f"WM_GETTEXT failed or timed out (error {ctypes.get_last_error()})"
        return buf.value, "WM_GETTEXT" if buf.value else None

    SENDS_PER_SAMPLE = 10  # WM_GETTEXT sends in one sample, at most (each waits up to 500 ms on a busy thread)

    def windows(self, pid, known=None):
        """The process's top-level windows: handle, class, title, visible. For a dialog (#32770), and, once ``known``
        holds the baseline's handles, for a window whose handle is not in it, the child windows too (class, text, how the
        text was read). WM_GETTEXT is sent only for those windows and their children, at most SENDS_PER_SAMPLE times."""
        found = []

        def each(hwnd, _lparam):
            owner = self.wt.DWORD()
            self.u32.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
            if owner.value == pid:
                found.append(hwnd)
            return True

        self.u32.EnumWindows(self.WNDENUMPROC(each), 0)
        budget = [self.SENDS_PER_SAMPLE]

        def text(h, wanted):
            fallback = wanted and budget[0] > 0
            t, how = self._text(h, fallback=fallback)
            if fallback and how != "GetWindowTextW":
                budget[0] -= 1
            return t, how

        out = []
        for hwnd in found:
            cls = self._class(hwnd)
            watched = cls == DIALOG_CLASS or (known is not None and int(hwnd) not in known)
            title, how = text(hwnd, watched)
            w = {"hwnd": int(hwnd), "class": cls, "title": title, "title_read": how, "visible": bool(self.u32.IsWindowVisible(hwnd))}
            if watched:
                children = []

                def child(h, _lparam):
                    t, read = text(h, True)
                    children.append({"class": self._class(h), "text": t, "read": read})
                    return len(children) < 40

                self.u32.EnumChildWindows(hwnd, self.WNDENUMPROC(child), 0)
                w["children"] = children
            out.append(w)
        return out

    def pids_named(self, image):
        """The PIDs tasklist lists for an image name (sqlservr.exe), or an error dict."""
        try:
            run = subprocess.run(["tasklist", "/FI", f"IMAGENAME eq {image}", "/FO", "CSV", "/NH"], capture_output=True, timeout=30)
        except (OSError, subprocess.SubprocessError) as error:
            return {"error": err(error)}
        pids = []
        # tasklist writes in the console's code page (its "no tasks" line is localized): decoded as
        # sketch2sim/optim/hysys/processes.py decodes it
        for line in run.stdout.decode("mbcs", "replace").splitlines():
            cells = [c.strip('"') for c in line.split('","')]
            if len(cells) >= 2 and cells[0].strip('"').lower() == image.lower():
                try:
                    pids.append(int(cells[1]))
                except ValueError:
                    pass
        return pids


class Monitor:
    """A thread that samples the session's own process every MONITOR_S seconds and writes a "monitor" record; it never
    calls HYSYS. ``label`` names what the main thread is doing, ``since`` when that began; the baseline's window handles
    are passed to the sampler as known, so that a new window's children are read."""

    def __init__(self, sampler, pid, interval):
        self.sampler, self.pid, self.interval = sampler, pid, interval
        self.samples = []
        self.label, self.since = "start", time.time()
        self.known = None  # the baseline's window handles, once step 3 has sampled them
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, name="probe18-monitor", daemon=True)
        self.sql_pids, self.sql_error = [], None
        self.refresh_sql()

    def refresh_sql(self):
        sql = safe(lambda: self.sampler.pids_named("sqlservr.exe"))
        if isinstance(sql, list):
            self.sql_pids = sorted(set(self.sql_pids) | set(sql))
        else:
            self.sql_error = sql
        return sql

    def set(self, label):
        self.label, self.since = label, time.time()

    def sample(self):
        t = safe(lambda: self.sampler.times(self.pid))
        s = {"t": round(time.time() - T0, 2), "label": self.label, "age_s": round(time.time() - self.since, 2), "pid": self.pid,
             "cpu_s": t[0] if isinstance(t, (tuple, list)) else t, "exited": t[1] if isinstance(t, (tuple, list)) else None,
             "working_set_mb": safe(lambda: self.sampler.working_set_mb(self.pid)),
             "windows": safe(lambda: self.sampler.windows(self.pid, None if self.known is None else frozenset(self.known))),
             "sqlservr_cpu_s": {str(p): safe(lambda p=p: self.sampler.cpu_s(p)) for p in self.sql_pids}}
        self.samples.append(s)
        rec("monitor", **{k: v for k, v in s.items() if k != "t"})
        return s

    def _run(self):
        while not self._stop.wait(self.interval):
            try:
                self.sample()
            except Exception as error:  # a sampling error is kept, and the monitor goes on
                try:
                    rec("monitor.error", error=f"{type(error).__name__}: {err(error)}")
                except Exception:
                    pass

    def start(self):
        rec("monitor.start", pid=self.pid, interval_s=self.interval, sqlservr_pids=self.sql_pids, sqlservr_error=self.sql_error)
        self._thread.start()

    def stop(self):
        self._stop.set()
        self._thread.join(timeout=self.interval + 5.0)


def classify(samples, baseline_windows, label, deadline_s=None):
    """This probe's rule for a stall (module docstring), from the samples taken while ``label`` ran."""
    usable = [s for s in samples if s["label"] == label and fl(s.get("cpu_s")) is not None and s.get("exited") is not True
              and (deadline_s is None or fl(s.get("age_s")) is None or s["age_s"] <= deadline_s + 1.0)]
    out = {"label": label, "samples": len(usable), "rule": f"over the last {TRAIL_S:.0f} s: solving at >= {CPU_SOLVING} CPU s per s; waiting below {CPU_WAITING}",
           "note": "derived from the monitor's samples (a rule of this probe), not a HYSYS reading"}
    base = {w.get("hwnd"): w for w in baseline_windows} if isinstance(baseline_windows, list) else {}
    new = []
    for s in samples:
        if s["label"] == label and isinstance(s.get("windows"), list):
            for w in s["windows"]:
                was = base.get(w.get("hwnd"))
                if (was is None or (was.get("visible") is False and w.get("visible") is True)) and all(n.get("hwnd") != w.get("hwnd") for n in new):
                    new.append(w)
    out["new_windows"] = new
    if len(usable) < 2:
        out.update(cpu_rate=None, cpu_rate_whole=None, verdict="unclear: fewer than two samples during the step")
        return out
    whole = usable[-1]["t"] - usable[0]["t"]
    out["cpu_rate_whole"] = round((usable[-1]["cpu_s"] - usable[0]["cpu_s"]) / whole, 3) if whole > 0 else None
    trail = [s for s in usable if s["t"] >= usable[-1]["t"] - TRAIL_S]
    if len(trail) < 2:
        trail = usable[-2:]
    span = trail[-1]["t"] - trail[0]["t"]
    rate = (trail[-1]["cpu_s"] - trail[0]["cpu_s"]) / span if span > 0 else None
    out["cpu_rate"] = None if rate is None else round(rate, 3)
    out["series"] = [{"t": b["t"], "cpu_rate": round((b["cpu_s"] - a["cpu_s"]) / (b["t"] - a["t"]), 3)} for a, b in zip(usable, usable[1:]) if b["t"] > a["t"]]
    dialogs = [w for w in new if w.get("class") == DIALOG_CLASS]
    others = sorted({w.get("class") for w in new if w.get("class") != DIALOG_CLASS})
    if rate is None:
        out["verdict"] = "unclear: no time between the samples"
    elif rate >= CPU_SOLVING:
        out["verdict"] = "solving"
    elif rate < CPU_WAITING:
        if dialogs:
            out["verdict"] = "waiting: a dialog (#32770)"
        elif others:
            out["verdict"] = f"waiting: a new window of another class ({', '.join(str(c) for c in others)})"
        else:
            out["verdict"] = "waiting: no new window"
    else:
        out["verdict"] = "unclear"
    return out


# ------------------------------------------------------------------ the steps
def label(name):
    APP["labels"].append(name)
    if APP["monitor"] is not None:
        APP["monitor"].set(name)


# the labelled steps that need an outcome (the run's purpose, run plan section 2.4)
CLASSIFIED = ("1.open", "2.caps", "2.release", "2.follow_up", "2.after", "3.before", "3.hold", "3.start_basis_change", "3.remove", "3.switch",
              "3.recreate", "3.associate", "3.end_basis_change", "3.after_reads", "3.r101_set", "3.release", "4.after_release", "4.retry",
              "4.after_retry")


def outcome(summary, step, status, **detail):
    """The outcome of one step, in the summary and the log as soon as it is known."""
    summary["outcomes"][step] = {"status": status, **detail}
    rec("outcome", of=step, status=status, **detail)


def new_windows(windows):
    """The windows of a sample that are new since the baseline (or that were hidden in it and now read visible), each
    with its class, title, visibility and child texts (the form of main's deadline outcome)."""
    baseline = APP.get("baseline_windows")
    base = {w.get("hwnd"): w for w in baseline} if isinstance(baseline, list) else {}
    out = []
    for w in windows if isinstance(windows, list) else []:
        was = base.get(w.get("hwnd"))
        if was is None or (was.get("visible") is False and w.get("visible") is True):
            out.append({"class": w.get("class"), "title": w.get("title"), "visible": w.get("visible"),
                        "texts": [c.get("text") for c in w.get("children", [])]})
    return out


def windows_now():
    """Fix round 1: one monitor sample (Win32 only, no COM) when the monitor runs and the process is alive, and the windows
    in it that are new since the baseline; None when no sample is taken. Fix round 2: a window read that failed is
    returned as failed (an error dict), never as no new windows."""
    monitor = APP.get("monitor")
    if monitor is None or monitor._stop.is_set() or not alive():
        return None
    try:
        windows = monitor.sample()["windows"]
    except Exception as error:
        return {"error": f"the window read failed: {type(error).__name__}: {err(error)}"}
    if not isinstance(windows, list):
        return {"error": f"the window read failed: {windows.get('error') if isinstance(windows, dict) else windows!r}"}
    return new_windows(windows)


def stop_windows(summary, step):
    """Fix round 2: after a stop's outcome is written, one monitor sample, recorded ("stop.windows") and merged into that
    outcome in the summary: the windows new since the baseline, with their texts (or the failed read)."""
    shown = windows_now()
    if shown is not None:
        rec("stop.windows", of=step, new_windows=shown)
        if step in summary["outcomes"]:
            summary["outcomes"][step]["new_windows"] = shown
    return shown


def stop(summary, out, step, status, **detail):
    """A step whose outcome is not the one the next step needs: the outcome first, then the stop (exit 7). When a COM
    error has said that the process is gone (and no deadline acted), the outcome says so. Fix round 1: the monitor's
    summary classifies the step that stopped; fix round 2: the outcome is written first, then one monitor sample is
    taken and the windows new since the baseline go into the record "stop.windows" and into that outcome."""
    out["status"] = "failed"
    if not alive():
        status = f"the process went away ({status})"
    APP["stopped_at"] = step
    outcome(summary, step, status, **detail)
    stop_windows(summary, step)
    raise Stop(f"{step}: {status}")


def alive():
    """No COM error has yet said that the session's process is gone (note_gone): the next label may be set."""
    return APP.get("gone_at") is None


def end_if_gone(summary, refused=None):
    """Fix round 2: once a COM error has said that the process is gone with no deadline acting (a crash), every reached
    step that needs an outcome and has none gets "the process went away (gone at <gone_at>)", the started step is marked
    failed, and the run ends as a stop (exit 7), every reached step classified. ``refused`` names a step that was not
    entered for it (its outcome says so). Nothing is done while the process is there."""
    if alive():
        return
    gone = APP.get("gone_at")
    status = f"the process went away (gone at {gone})"
    for s in dict.fromkeys(APP["labels"]):
        if s in CLASSIFIED and s not in summary["outcomes"]:
            outcome(summary, s, status, gone_at=gone)
    for k in range(1, 5):
        if summary[f"step_{k}"].get("status") == "started":
            summary[f"step_{k}"]["status"] = "failed"
    if refused is not None:
        outcome(summary, refused, status, gone_at=gone, entered=False)
    APP["stopped_at"] = gone
    raise Stop(f"{gone}: {status}" + (f"; {refused} not entered" if refused is not None else ""))


def call_block(session, name, seconds=None):
    """The deadline block of one labelled step (CALL_DEADLINE_S unless given), its deadline noted for the classification.
    Fix rounds 1 and 2: no step is entered once a COM error has said that the process is gone (end_if_gone: the reached
    steps without an outcome, and the one not entered, get "the process went away (gone at ...)"; the close is still
    attempted)."""
    if name != "close":
        end_if_gone(APP["summary"], refused=name)
    APP["step_deadlines"][name] = CALL_DEADLINE_S if seconds is None else seconds
    label(name)
    return session.deadline(APP["step_deadlines"][name])


def step1(session, record, summary):
    """Probe 14's part-1 checks, on a subset of its reads: the work copy opened and read as saved, under a deadline."""
    out = summary["step_1"]
    out["status"] = "started"
    path = work_copy(PATHS["oracle11"], APP["sha11_before"], "main")
    with call_block(session, "1.open"):
        rec("build", build=safe(lambda: str(session.app.ProgramBuild)))
        case = open_work(session, path, "work copy: the probe-11 oracle as saved")
        comps = names(case.BasisManager.FluidPackages.Item(0).Components)
        st = state(case, comps)
        rec("1.state", components=comps, state=st)  # inside the block: a deadline in the reads keeps what returned
    monitor = APP["monitor"]
    label("1.baseline_windows")
    base = monitor.sample()["windows"]  # a first window baseline, for a stall before step 3 (step 3 takes its own)
    if isinstance(base, list):
        APP["baseline_windows"] = base
        monitor.known = {w.get("hwnd") for w in base}
    x = fl(st.get("conversion"))
    col = st.get("column") or {}
    checks = {"components_as_recorded": comps == record["components"], "conversion": x, "conversion_record": record["X"],
              "conversion_within_tolerance": x is not None and abs(x - record["X"]) <= record["tolerance"]["tightened"],
              "trays": col.get("trays"), "feed_stages": col.get("feed_stages"), "cap": col.get("cap"), "converged": st["converged"],
              "sensitivity_setting": sensitivity_setting(st.get("recycles") or {}),
              "recycle_max": {n: (st.get("recycles") or {}).get(n, {}).get("max") if isinstance((st.get("recycles") or {}).get(n), dict) else None for n in RCYS},
              "package": st.get("package")}
    rec("1.as_saved", **checks, state=st)
    out.update(checks=checks, state=st, copy=os.path.basename(path), status="completed")
    if not (checks["components_as_recorded"] and x is not None and st["converged"] and col.get("trays") == record["trays"]
            and checks["conversion_within_tolerance"] and col.get("feed_stages") == record["feed_stages"]):
        stop(summary, out, "1.open", "the copy does not read as the probe-11 oracle was saved")
    outcome(summary, "1.open", "ok")
    return case, comps


def step2(session, case, comps, summary):
    """Probe 15's caps under the hold, read back; one baseline release and E1's follow-up; each block under CALL_DEADLINE_S."""
    out = summary["step_2"]
    out["status"] = "started"
    with call_block(session, "2.caps"):
        fs = case.Flowsheet
        cf = fs.Operations.Item(COLUMN).ColumnFlowsheet
        held = hold(case)
        writes = {"T-101 MaximumIterations": try_assign(cf, "MaximumIterations", COLUMN_CAP)}
        for n in RCYS:
            writes[f"{n} MaximumIterationsValue"] = try_assign(fs.Operations.Item(n), "MaximumIterationsValue", RECYCLE_CAP)
        rec("2.caps", can_solve_held=held, writes=writes)
    # the block returned, so no kill acted in it: the writes' own read-backs, judged again from the state below
    outcome(summary, "2.caps", "written" if all(ok(w) for w in writes.values()) else "a write did not return", writes=writes)
    APP["step_deadlines"]["2.follow_up"] = CALL_DEADLINE_S
    follow = None
    with call_block(session, "2.release"):
        release = resolve(case, "the baseline: the caps written, nothing else")
        if alive():  # written as soon as known; after a kill the deadline's outcome stands alone
            outcome(summary, "2.release", "returned", total_s=release["total_s"], idle_s=release["idle_s"])
            label("2.follow_up")
            follow = column_follow_up(case, "the baseline")
            if alive():
                outcome(summary, "2.follow_up", "not needed" if follow is None else "ran", converged=None if follow is None else follow.get("converged"))
    with call_block(session, "2.after"):
        st = state(case, comps)
        rec("2.after", state=st)  # inside the block: a deadline in the reads keeps what returned
    outcome(summary, "2.after", "converged" if st["converged"] else "not converged")  # before the caps are judged; a stop below replaces it
    recycles = st.get("recycles") or {}
    caps_read = (fl((st.get("column") or {}).get("cap")) == COLUMN_CAP
                 and all(isinstance(recycles.get(n), dict) and fl(recycles[n].get("max")) == RECYCLE_CAP for n in RCYS)
                 and all(ok(w) for w in writes.values()))
    rec("2.baseline", release=release, follow_up=follow, caps_read_back=caps_read, state=st)
    out.update(can_solve_held=held, writes=writes, release=release, follow_up=follow, caps_read_back=caps_read, state=st, status="completed")
    if not caps_read:
        stop(summary, out, "2.caps", "a cap does not read back")
    outcome(summary, "2.caps", "ok")
    if not st["converged"]:
        stop(summary, out, "2.after", "the case is not converged after the baseline release and its follow-up")
    outcome(summary, "2.after", "converged")


def returning(fn):
    """A call in safe() whose return value is kept (fix round 1: the facts do not record what these members return): ("ok",
    the value as json can write it), or (the error dict, None)."""
    try:
        value = fn()
    except Exception as error:
        note_gone(error)
        return {"error": err(error)}, None
    return "ok", plain(value)


def remove_set(pkg, name):
    """Probe 17's (run plan 2.3, condition 6): Remove(name) on the package's current reaction sets; only when that raises
    a COM error while the process is still there, Remove(its position in Names). The tries, for the caller's record. Fix
    round 1: a try that returned keeps Remove's return value ("returned")."""
    tries = []

    def logged(entry):  # each try logged as soon as it is known
        tries.append(entry)
        rec("3.remove.try", **entry)

    try:
        value = pkg.ReactionPackage.ReactionSets.Remove(name)
        logged({"form": "name", "argument": name, "result": "ok", "returned": plain(value)})
        return tries
    except Exception as error:
        note_gone(error)
        logged({"form": "name", "argument": name, "result": err(error)})
        if not alive():
            return tries  # the process went away (a deadline's kill): no second try
    listed = safe(lambda: names(pkg.ReactionPackage.ReactionSets))
    if isinstance(listed, list) and name in listed:
        position = listed.index(name)
        try:
            value = pkg.ReactionPackage.ReactionSets.Remove(position)
            logged({"form": "position", "argument": position, "result": "ok", "returned": plain(value)})
        except Exception as error:
            note_gone(error)
            logged({"form": "position", "argument": position, "result": err(error)})
    else:
        logged({"form": "position", "argument": None, "result": f"not tried: Names read {listed!r}"})
    return tries


def count_reads(pkg, rpm):
    """The Count of the package's and of the case's reaction sets (reads only, in safe()): they tell an empty list from a
    Names that returned nothing."""
    return {"package_sets_count": safe(lambda: plain(pkg.ReactionPackage.ReactionSets.Count)), "case_sets_count": safe(lambda: plain(rpm.ReactionSets.Count))}


def numbers(value):
    """A value read back (plain), or one member of read_kinetic's result, as a float or a list of floats; None for a read
    that raised, the -32767 sentinel or anything that is not a number."""
    if isinstance(value, dict):  # read_param's {"plain": x} or {"kind": ..., "Value": x}; an error dict gives None
        value = value["plain"] if "plain" in value else value.get("Value")
    if isinstance(value, (list, tuple)):
        out = [fl(v) for v in value]
        return None if any(v is None for v in out) else out
    return fl(value)


def same(a, b):
    """Two floats, or two lists of floats of one length, equal within REL_TOL (relative); None is never equal."""
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    if a is None or b is None or isinstance(a, list) or isinstance(b, list):
        return False
    return math.isclose(a, b, rel_tol=REL_TOL, abs_tol=0.0)


def raised(value):
    """A read that raised: an error dict (safe()'s or read_param's), or None (not read)."""
    return value is None or (isinstance(value, dict) and "error" in value)


def law_comparison(now, original):
    """HDA's law as read now against the law read in 3.before, on COMPARED (numbers within REL_TOL; COMPARED_EXACT as
    exact values), recorded and never a stop. Returns (matches_original, the status's tail): matches_original is True,
    or the list of the members that differ, each with both reads (a member whose original read raised is marked
    "original_unreadable"), or, when the original law could not be read at all, {"unreadable": "the original law", ...}."""
    if not isinstance(original, dict) or "error" in original:
        return {"unreadable": "the original law", "original": original}, "the original law could not be read"
    whole_now = not isinstance(now, dict) or "error" in now
    diffs, unreadable = [], []
    for m in COMPARED:
        a = now if whole_now else now.get(m)
        b = original.get(m)
        if raised(b):
            unreadable.append(m)
            diffs.append({"member": m, "original": b, "now": a, "original_unreadable": True})
            continue
        equal = (isinstance(a, str) and a == b) if m in COMPARED_EXACT else same(numbers(a), numbers(b))
        if not equal:
            diffs.append({"member": m, "original": b, "now": a})
    if not diffs:
        return True, None
    parts = []
    if len(unreadable) == len(COMPARED):
        return diffs, "the original law could not be read"
    if unreadable:
        parts.append(f"the original law could not be read in {', '.join(unreadable)}")
    differing = [d["member"] for d in diffs if not d.get("original_unreadable")]
    if differing:
        parts.append(f"differs from the original in {', '.join(differing)}")
    return diffs, "; ".join(parts)


def recreate(rpm, pkg, kept):
    """Probe 11's build of HDA Set and HDA (hysys_cs4_oracle.py, phase_a), in its order: the set added; when HDA went with
    the set (kept False), HDA added with its four reactants, its stoichiometry and both orders, else the case's HDA taken
    as it stands (its reactants, stoichiometry and orders not written); HDA made active in the set; then, on both paths,
    Basis, the six Arrhenius parameters and ReactionPhase last (a kept HDA too: probe 10 found that activation sets Basis
    3 and ReactionPhase 1 on a new reaction). Each write through try_assign (written, read back); each call logged as soon
    as it returns (one "3.recreate.call" record per call), none retried; the first call that fails ends the build. Right
    after the set's Add its name is read and judged ("HDA Set") and the package's sets are read (recorded only): HDA Set
    listed there before AssociateFluidPackage would mean that the two lists are one or that Add associates; right after
    Reactions.Add the new reaction's name is read and judged ("HDA"); these reads go to "3.recreate.read" records. The
    handles, the calls, those reads, and the failure (None when the build is complete), for the caller's record."""
    out = {"rset": None, "rxn": None, "calls": [], "failed": None, "set_name": None, "reaction_name": None, "package_sets_before_associate": None}

    def logged(entry):
        out["calls"].append(entry)
        rec("3.recreate.call", **entry)

    def call(what, argument, fn):
        try:
            value = fn()
        except Exception as error:
            note_gone(error)
            logged({"call": what, "argument": argument, "result": err(error)})
            out["failed"] = {"status": f"{what} raised", "call": what, "argument": argument, "result": err(error)}
            return False, None
        logged({"call": what, "argument": argument, "result": "ok"})
        return True, value

    def write(member, value):
        res = try_assign(out["rxn"], member, value)
        back = same(numbers(res["readback"]), numbers(plain(value)))
        logged({"call": "write", "member": member, "value": plain(value), **res, "reads_back": back})
        if not ok(res):
            out["failed"] = {"status": f"write refused: {member}", "member": member, "value": plain(value), **res}
        elif not back:
            out["failed"] = {"status": f"read-back differs from the value written: {member}", "member": member, "value": plain(value), **res}
        return out["failed"] is None

    def named(what, handle, wanted):  # the name of what an Add returned, read and judged
        name = safe(lambda: str(handle.name))
        if name == wanted:
            return True, name
        shown = f"an object whose name read raised ({name.get('error')})" if isinstance(name, dict) else repr(name)
        out["failed"] = {"status": f"{what} returned {shown}", "call": what, "name": name}
        return False, name

    done, out["rset"] = call("ReactionSets.Add", OLD_SET, lambda: rpm.ReactionSets.Add(OLD_SET))
    if not done:
        return out
    good, out["set_name"] = named("ReactionSets.Add", out["rset"], OLD_SET)
    out["package_sets_before_associate"] = safe(lambda: names(pkg.ReactionPackage.ReactionSets))  # a read, never a stop
    rec("3.recreate.read", set_name=out["set_name"], package_sets_before_associate=out["package_sets_before_associate"])
    if not good:
        return out
    if kept:
        done, out["rxn"] = call("Reactions.Item", OLD_RXN, lambda: rpm.Reactions.Item(OLD_RXN))
        if not done:
            return out
    else:
        done, out["rxn"] = call("Reactions.Add", [OLD_RXN, "kineticrxn"], lambda: rpm.Reactions.Add(OLD_RXN, "kineticrxn"))
        if not done:
            return out
        good, out["reaction_name"] = named("Reactions.Add", out["rxn"], OLD_RXN)
        rec("3.recreate.read", reaction_name=out["reaction_name"])
        if not good:
            return out
        for comp in REACTANTS:
            done, _ = call("Reactants.Add", comp, lambda comp=comp: out["rxn"].Reactants.Add(comp))
            if not done:
                return out
        for member, value in DEFINITION:
            if not write(member, value):
                return out
    done, _ = call("ActiveReactions.Add", OLD_RXN, lambda: out["rset"].ActiveReactions.Add(OLD_RXN))
    if not done:
        return out
    for member, value in LAW:  # on both paths, a kept HDA too (probe 10: activation sets Basis 3 and ReactionPhase 1 on a new reaction)
        if not write(member, value):
            return out
    return out


def step3(session, case, comps, summary):
    """HDA Set re-created on SRK (run plan section 2.4): inside one basis change with the solver held, then outside it with
    the solver still held. Each step in its own deadline block of 120 s (the release's 330 s), each call recorded as soon
    as it returns, each judged read recorded before the reads kept only for the record; its outcome after the block; no
    call retried (but Remove's form); then the release under DEADLINE_S."""
    out = summary["step_3"]
    out["status"] = "started"
    monitor = APP["monitor"]
    calls = out["calls"] = {}
    with call_block(session, "3.before"):
        bm = case.BasisManager  # the handles, taken before the hold (probe 14's)
        pkg = bm.FluidPackages.Item(0)
        rpm = bm.ReactionPackageManager
        r101 = case.Flowsheet.Operations.Item(REACTOR)
        before = package_reads(pkg, r101)
        before["case_sets"] = safe(lambda: names(rpm.ReactionSets))
        before["case_reactions"] = safe(lambda: names(rpm.Reactions))
        before["reaction"] = safe(lambda: read_kinetic(rpm.Reactions.Item(OLD_RXN)))  # the law as saved; a raised read is kept
        before.update(count_reads(pkg, rpm))  # recorded only (no handle to the set is held: run 1b held none)
        rec("3.before", **before)
        out["before"] = before
    # fix round 1: judged reads, the case as run 1b found it before its removal (facts file section 20)
    unlike = []
    if before["package"] != "Peng-Robinson":
        unlike.append(f"the package reads {before['package']!r}")
    for key, what in (("package_sets", "the package's sets"), ("case_sets", "the case's sets")):
        if not (isinstance(before[key], list) and OLD_SET in before[key]):
            unlike.append(f"{what} read {before[key]!r}")
    if before["R-101_set"] != OLD_SET:
        unlike.append(f"R-101's set reads {before['R-101_set']!r}")
    if unlike:
        stop(summary, out, "3.before", f"the case is not as run 1b found it: {'; '.join(unlike)}", **before)
    outcome(summary, "3.before", "read", **before)
    label("3.baseline_windows")
    base = monitor.sample()["windows"]  # the windows before the re-creation, for the classification
    if isinstance(base, list):  # a failed sample keeps step 1's baseline
        APP["baseline_windows"] = base
        monitor.known = {w.get("hwnd") for w in base}
    with call_block(session, "3.hold"):
        t = time.perf_counter()
        try:  # fix round 1: the write in a try; a COM error is recorded and becomes the stop
            held = hold(case)
            wrote = "ok"
        except Exception as error:
            note_gone(error)
            held, wrote = None, err(error)
        calls["hold"] = {"write": wrote, "can_solve_held": held, "s": round(time.perf_counter() - t, 3)}
        rec("3.hold", **calls["hold"])
    if wrote != "ok":
        stop(summary, out, "3.hold", f"the hold's write raised: {wrote}", **calls["hold"])
    if held is not False:
        stop(summary, out, "3.hold", "not confirmed by its read-back", **calls["hold"])
    outcome(summary, "3.hold", "held", can_solve_held=held)
    with call_block(session, "3.start_basis_change"):
        t = time.perf_counter()
        start, returned = returning(lambda: bm.StartBasisChange())
        calls["start_basis_change"] = {"result": start, "returned": returned, "s": round(time.perf_counter() - t, 3)}
        rec("3.start_basis_change", **calls["start_basis_change"])
    if not ok(start):
        stop(summary, out, "3.start_basis_change", "refused", result=start)
    outcome(summary, "3.start_basis_change", "ok", returned=returned)

    with call_block(session, "3.remove"):
        t = time.perf_counter()
        tries = remove_set(pkg, OLD_SET)
        # fix round 1: the judged reads first, recorded at once; then the reads kept for the record
        judged = {"package_sets": safe(lambda: names(pkg.ReactionPackage.ReactionSets)), "case_sets": safe(lambda: names(rpm.ReactionSets)),
                  "case_reactions": safe(lambda: names(rpm.Reactions)), "reactions_count": safe(lambda: plain(rpm.Reactions.Count)),
                  "reaction_item": safe(lambda: str(rpm.Reactions.Item(OLD_RXN).name))}
        rec("3.remove.judged", **judged)
        recorded = {"case_set_item": safe(lambda: str(rpm.ReactionSets.Item(OLD_SET).name)), **count_reads(pkg, rpm),
                    "R-101_set": safe(lambda: str(r101.ReactionSet.name)),
                    "R-101_set_fresh": safe(lambda: str(case.Flowsheet.Operations.Item(REACTOR).ReactionSet.name))}
        rec("3.remove.recorded", **recorded)
        reads = {**judged, **recorded}
        calls["remove"] = {"tries": tries, **reads, "s": round(time.perf_counter() - t, 3)}
        rec("3.remove", **calls["remove"])
    done = [tr["form"] for tr in tries if tr["result"] == "ok"]
    off = isinstance(reads["package_sets"], list) and OLD_SET not in reads["package_sets"]
    kept = isinstance(reads["case_sets"], list) and OLD_SET in reads["case_sets"]
    failed_reads = [k for k in ("package_sets", "case_sets", "case_reactions") if isinstance(reads[k], dict)]
    if not done:
        tried = [tr["form"] for tr in tries if not str(tr["result"]).startswith("not tried")]
        status = "refused in both forms" if tried == ["name", "position"] else "refused by name; the position not tried"
        if off and kept:
            status = f"{status}, but the read-backs show the set off the package and still in the case"
        elif off and isinstance(reads["case_sets"], list):
            status = f"{status}, but the read-backs show the set off the package and gone from the case (the state run 1c wants, as in run 1b)"
        stop(summary, out, "3.remove", status, tries=tries, **reads)
    if failed_reads:
        stop(summary, out, "3.remove", f"read-back raised: {', '.join(failed_reads)}", form=done[0], **reads)
    if not off:
        stop(summary, out, "3.remove", "read-back shows HDA Set still on the package", form=done[0], **reads)
    if kept:
        stop(summary, out, "3.remove", "read-back shows HDA Set still in the case: differs from run 1b", form=done[0], **reads)
    found = [how for key, how in (("case_set_item", "by name"), ("R-101_set_fresh", "through R-101")) if reads[key] == OLD_SET]
    if found:
        stop(summary, out, "3.remove", f"read-back shows HDA Set still in the case ({' and '.join(found)}): differs from run 1b", form=done[0], **reads)
    reaction_kept = OLD_RXN in reads["case_reactions"]
    by_name = reads["reaction_item"] == OLD_RXN
    count = fl(reads["reactions_count"])
    if by_name != reaction_kept or (count is not None and count != len(reads["case_reactions"])):
        stop(summary, out, "3.remove", "the reads of HDA disagree", form=done[0], **reads)
    out["reaction_kept"] = calls["remove"]["reaction_kept"] = reaction_kept
    outcome(summary, "3.remove", "ok", form=done[0], reaction_kept=reaction_kept, **reads)

    with call_block(session, "3.switch"):
        t = time.perf_counter()
        write = try_assign(pkg, "PropertyPackageName", PACKAGE)
        rec("3.switch.call", write=write)  # logged before the read-backs
        sets_now = safe(lambda: names(pkg.ReactionPackage.ReactionSets))
        components = safe(lambda: names(pkg.Components))
        calls["switch"] = {"write": write, "package_sets": sets_now, "components": components, "s": round(time.perf_counter() - t, 3)}
        rec("3.switch", **calls["switch"])
    name = write.get("readback") if isinstance(write.get("readback"), str) else None
    if not ok(write):
        stop(summary, out, "3.switch", "refused", write=write)
    if not is_srk(write, name):
        stop(summary, out, "3.switch", "read-back failed: the package does not read SRK", write=write)
    comps_before = before["components"]
    if not (isinstance(components, list) and isinstance(comps_before, list)):
        stop(summary, out, "3.switch", "read-back failed: the components could not be compared (a read raised)", components=components,
             components_before=comps_before)
    if components != comps_before:  # fix round 1: as lists, the order kept (step 4's conversion indexes them by step 1's order)
        stop(summary, out, "3.switch", "the switch changed the components or their order", components=components, components_before=comps_before)
    outcome(summary, "3.switch", "ok", package=name, package_sets=sets_now, components=components)

    with call_block(session, "3.recreate"):
        t = time.perf_counter()
        built = recreate(rpm, pkg, reaction_kept)
        rset, rxn = built["rset"], built["rxn"]
        made = {k: built[k] for k in ("calls", "failed", "set_name", "reaction_name", "package_sets_before_associate")}
        rec("3.recreate.built", reaction_kept=reaction_kept, **made)  # the build, recorded as soon as it returns
        checked = {"active_reactions": safe(lambda: names(rset.ActiveReactions)) if rset is not None else None,
                   "case_sets": safe(lambda: names(rpm.ReactionSets))}
        rec("3.recreate.judged", **checked)
        law = {"reaction": safe(lambda: read_kinetic(rxn)) if rxn is not None else None}
        matches, tail = law_comparison(law["reaction"], before["reaction"]) if built["failed"] is None else (None, None)
        law["matches_original"] = matches
        rec("3.recreate.law", **law)
        calls["recreate"] = {"reaction_kept": reaction_kept, **made, **checked, **law, "s": round(time.perf_counter() - t, 3)}
        rec("3.recreate", **calls["recreate"])
    if built["failed"] is not None:
        failed = built["failed"]
        stop(summary, out, "3.recreate", failed["status"], **{k: v for k, v in failed.items() if k != "status"}, **checked,
             package_sets_before_associate=built["package_sets_before_associate"])
    if not (isinstance(checked["active_reactions"], list) and OLD_RXN in checked["active_reactions"]):
        stop(summary, out, "3.recreate", "read-back failed: HDA not active in the new set", **checked)
    if not (isinstance(checked["case_sets"], list) and OLD_SET in checked["case_sets"]):
        stop(summary, out, "3.recreate", "read-back failed: the case's sets do not list HDA Set", **checked)
    kind = "kept" if reaction_kept else "re-created"
    out["matches_original"] = matches
    outcome(summary, "3.recreate", kind if tail is None else f"{kind}; {tail}", matches_original=matches, **checked,
            package_sets_before_associate=built["package_sets_before_associate"])

    with call_block(session, "3.associate"):
        t = time.perf_counter()
        result, returned = returning(lambda: rset.AssociateFluidPackage(pkg))  # the handle ReactionSets.Add returned
        rec("3.associate.call", result=result, returned=returned)  # logged before the read-backs
        assoc = {"package_sets": safe(lambda: names(pkg.ReactionPackage.ReactionSets)), "case_sets": safe(lambda: names(rpm.ReactionSets))}
        calls["associate"] = {"result": result, "returned": returned, **assoc, "s": round(time.perf_counter() - t, 3)}
        rec("3.associate", **calls["associate"])
    if not ok(result):
        listed = built["package_sets_before_associate"]
        already = isinstance(listed, list) and OLD_SET in listed
        stop(summary, out, "3.associate", "refused, while the package's sets already listed HDA Set before the association" if already else "refused",
             result=result, package_sets_before_associate=listed)
    if not (isinstance(assoc["package_sets"], list) and OLD_SET in assoc["package_sets"]):
        stop(summary, out, "3.associate", "read-back failed: HDA Set not on the package", **assoc)
    outcome(summary, "3.associate", "ok", returned=returned, **assoc)

    with call_block(session, "3.end_basis_change"):
        t = time.perf_counter()
        end, returned = returning(lambda: bm.EndBasisChange())
        calls["end_basis_change"] = {"result": end, "returned": returned, "s": round(time.perf_counter() - t, 3)}
        rec("3.end_basis_change", **calls["end_basis_change"])
    if not ok(end):
        stop(summary, out, "3.end_basis_change", "refused", result=end)
    outcome(summary, "3.end_basis_change", "ok", returned=returned)

    with call_block(session, "3.after_reads"):  # outside the basis change, the solver still held
        t = time.perf_counter()
        # fix rounds 1 and 2: the judged reads first, recorded at once; CanSolve first of all (the solver must still read held)
        after = {"can_solve": safe(lambda: bool(case.Solver.CanSolve)), "package": safe(lambda: str(pkg.PropertyPackageName)),
                 "package_sets": safe(lambda: names(pkg.ReactionPackage.ReactionSets)), "case_sets": safe(lambda: names(rpm.ReactionSets)),
                 "case_reactions": safe(lambda: names(rpm.Reactions)), "set_active": safe(lambda: names(rpm.ReactionSets.Item(OLD_SET).ActiveReactions))}
        rec("3.after_reads.judged", **after)
        # then the reads kept for the record, never a stop: the caps (fix round 2: read and recorded only, never written;
        # whether the switch keeps them is untested), R-101's set through the handle taken before the hold, the law
        fs = safe(lambda: case.Flowsheet)
        after["caps"] = {"T-101 MaximumIterations": safe(lambda: plain(fs.Operations.Item(COLUMN).ColumnFlowsheet.MaximumIterations)),
                         **{f"{n} MaximumIterationsValue": safe(lambda n=n: plain(fs.Operations.Item(n).MaximumIterationsValue)) for n in RCYS}}
        after["R-101_set"] = safe(lambda: str(r101.ReactionSet.name))
        after["reaction"] = safe(lambda: read_kinetic(rpm.Reactions.Item(OLD_RXN)))
        after["matches_original"], after_tail = law_comparison(after["reaction"], before["reaction"])  # recorded, never a stop
        rec("3.after_reads.law", reaction=after["reaction"], matches_original=after["matches_original"])
        name = after["package"] if isinstance(after["package"], str) else None
        switched = is_srk(write, name) and name != before["package"]
        on_package = isinstance(after["package_sets"], list) and OLD_SET in after["package_sets"]
        one_set = after["case_sets"] == [OLD_SET]
        rec("3.after_reads", **after, switched=switched, on_package=on_package, one_set=one_set, s=round(time.perf_counter() - t, 3))
        out.update(after=after, switched=switched, on_package=on_package, one_set=one_set)
    if after["can_solve"] is not False:
        stop(summary, out, "3.after_reads", "the solver no longer reads held after EndBasisChange", can_solve=after["can_solve"])
    if not switched:
        stop(summary, out, "3.after_reads", "read-back failed after EndBasisChange: the package does not read SRK", package=after["package"])
    if not on_package:
        stop(summary, out, "3.after_reads", "read-back failed after EndBasisChange: HDA Set not on the package", package_sets=after["package_sets"])
    if not one_set:
        stop(summary, out, "3.after_reads", f"the case's sets read {after['case_sets']}", case_sets=after["case_sets"])
    if not (isinstance(after["case_reactions"], list) and OLD_RXN in after["case_reactions"]):
        stop(summary, out, "3.after_reads", "read-back failed after EndBasisChange: HDA not in the case's reactions", case_reactions=after["case_reactions"])
    if not (isinstance(after["set_active"], list) and OLD_RXN in after["set_active"]):
        stop(summary, out, "3.after_reads", "read-back failed after EndBasisChange: HDA not active in HDA Set", set_active=after["set_active"])
    outcome(summary, "3.after_reads", "ok", package=name, package_sets=after["package_sets"], case_sets=after["case_sets"], set_active=after["set_active"],
            can_solve=after["can_solve"], caps=after["caps"], r101_set=after["R-101_set"], matches_original=after["matches_original"], law=after_tail)

    first = after["R-101_set"]  # the read before the write (3.after_reads, through the handle taken before the hold), kept
    with call_block(session, "3.r101_set"):  # probe 11's verified order: after EndBasisChange; written always, once
        t = time.perf_counter()
        # through a handle taken here, as probe 11 wrote through one it had just taken: in run 1b R-101's read through the
        # handle taken before the hold raised, and a stale handle is not excluded
        r101_now = safe(lambda: case.Flowsheet.Operations.Item(REACTOR))
        handle = r101_now if isinstance(r101_now, dict) else "ok"
        if handle != "ok":
            w = {"error": f"not attempted: R-101 could not be read ({r101_now.get('error')})"}
        else:
            target = safe(lambda: rpm.ReactionSets.Item(OLD_SET))
            if isinstance(target, dict):
                w = {"error": f"not attempted: the set could not be read ({target.get('error')})"}
            else:
                w = safe(lambda: (setattr(r101_now, "ReactionSet", target), "ok")[1])
        rec("3.r101_set.call", read=first, handle=handle, write=w)  # logged before the read-backs
        readback = safe(lambda: str(r101_now.ReactionSet.name)) if handle == "ok" else None  # the one the stop rule judges
        rec("3.r101_set.readback", readback=readback)  # recorded at once
        readback_old = safe(lambda: str(r101.ReactionSet.name))  # through the handle taken before the hold: recorded only
        calls["r101_set"] = {"read": first, "handle": handle, "write": w, "readback": readback, "readback_old": readback_old,
                             "s": round(time.perf_counter() - t, 3)}
        rec("3.r101_set", **calls["r101_set"])
    if handle != "ok":
        stop(summary, out, "3.r101_set", "not attempted: R-101 could not be read", **calls["r101_set"])
    if not ok(w):
        stop(summary, out, "3.r101_set", "not attempted: the set could not be read" if str(w.get("error", "")).startswith("not attempted") else "refused",
             **calls["r101_set"])
    if readback != OLD_SET:
        stop(summary, out, "3.r101_set", "read-back failed: R-101's set does not read HDA Set", **calls["r101_set"])
    outcome(summary, "3.r101_set", "written", **calls["r101_set"])

    # fix rounds 1 and 2: the windows before the release (Win32 only): a dialog (#32770) that reads visible and is new since
    # the step-3 baseline (or newly visible) is a stop, with its title and child texts, so that the release is not made
    # while a box stands; any other new window is recorded here, never a stop; a window read that failed is recorded as
    # failed (fix round 2), never as no new windows
    label("3.pre_release_windows")
    windows = monitor.sample()["windows"]
    if isinstance(windows, list):
        appeared = new_windows(windows)
        standing = [w for w in appeared if w.get("class") == DIALOG_CLASS and w.get("visible") is True]
        rec("3.pre_release_windows", windows_read="ok", standing=standing, other_new_windows=[w for w in appeared if w not in standing])
    else:
        standing = []
        rec("3.pre_release_windows", windows_read=f"failed: {windows.get('error') if isinstance(windows, dict) else windows!r}", standing=None,
            other_new_windows=None)
    if standing:
        stop(summary, out, "3.pre_release_windows", "a window stood before the release", windows=standing)

    sql = monitor.refresh_sql()
    rec("3.release.start", deadline_s=DEADLINE_S, sqlservr=sql)
    with call_block(session, "3.release", DEADLINE_S):
        release = release_guarded(case, "the package switched to SRK, HDA Set re-created and attached to R-101")
        rec("3.release", **release)
    if release["put"] != "ok":
        stop(summary, out, "3.release", f"the release's write raised: {release['put']}", **release)
    idle = release["idle_s"]
    if not isinstance(idle, (int, float)) or idle < 0:
        why = release.get("wait_error") or ("its polls timed out" if idle == -1.0 else f"idle_s read {idle!r}")
        stop(summary, out, "3.release", f"the put returned; the wait for IsSolving did not end: {why}", **release)
    label("4.start")
    out.update(release=release, status="completed")
    outcome(summary, "3.release", "returned", call_s=release["call_s"], idle_s=release["idle_s"], total_s=release["total_s"])
    return release


def release_guarded(case, label_text):
    """Probe 17's resolve() for 3.release, amended in fix round 1: the put in a try, its error kept in the record of the
    release ("put"); the wait for IsSolving only after a put that returned, its error ("wait_error") when it ended in
    one. Logged here as soon as it is known; the caller judges the put and the wait. Steps 2 and 4 keep resolve()."""
    t = time.perf_counter()
    APP["wait_idle_error"] = None
    try:
        solver = case.Solver
        solver.CanSolve = True
        put = "ok"
    except Exception as error:  # a kill still ends the block in SessionTimeout (its alarm acted)
        note_gone(error)
        put = err(error)
    call = time.perf_counter() - t
    idle = wait_idle(solver) if put == "ok" else None
    out = {"label": label_text, "put": put, "call_s": round(call, 3), "idle_s": idle, "total_s": round(time.perf_counter() - t, 3)}
    if put == "ok" and idle is None:
        out["wait_error"] = APP.get("wait_idle_error")
    out["can_solve"] = safe(lambda: bool(case.Solver.CanSolve))
    rec("release", **out)
    return out


def step4(session, case, comps, summary):
    """Probe 14's part 2 after its release: T-101 run, the settle passes, the one retry from the start-up
    specifications when T-101 is not converged or its products unknown; all under DEADLINE_S."""
    out = summary["step_4"]
    out["status"] = "started"
    for name in ("4.retry", "4.after_retry"):
        APP["step_deadlines"][name] = DEADLINE_S
    with call_block(session, "4.after_release", DEADLINE_S):
        end = after_release(case, comps, "SRK", run_column=True)
        rec("4.after_release", **end)
        first = end["state"]
        retry = None
        if alive():  # each outcome as soon as it is known, and no new label once the process is gone
            outcome(summary, "4.after_release", "converged" if first.get("converged") else "not converged", column=(first.get("column") or {}).get("converged"),
                    recycles={n: (r.get("convergence") if isinstance(r, dict) else r) for n, r in (first.get("recycles") or {}).items()})
        if alive() and ((first.get("column") or {}).get("converged") is not True or (first.get("column") or {}).get("products_known") is not True):
            label("4.retry")
            retry = column_restart(case, "SRK")
            rec("4.retry", **retry)
            if alive():
                outcome(summary, "4.retry", "converged" if retry.get("converged") else "not converged")
                label("4.after_retry")
                end = after_release(case, comps, "SRK, after the start-up retry", follow_up=False)
                rec("4.after_retry", **end)
                if alive():
                    outcome(summary, "4.after_retry", "converged" if end["state"].get("converged") else "not converged")
    end_if_gone(summary)  # fix round 2: a crash in step 4's safe() reads ends as a stop, every reached step classified
    label("4.done")
    out.update(end=end, retry=retry, final=end["state"], status="completed")


def new_summary(record):
    steps = {"1": "the probe-11 oracle as saved", "2": "the caps, the baseline release and its follow-up",
             "3": ("HDA Set re-created on SRK and the release, watched: 3.before, 3.hold, 3.start_basis_change, 3.remove (HDA Set removed), "
                   "3.switch (SRK), 3.recreate (probe 11's build), 3.associate, 3.end_basis_change, 3.after_reads, 3.r101_set (R-101 attached "
                   "after EndBasisChange), 3.pre_release_windows, 3.release"),
             "4": "probe 14's part 2 after its release"}
    summary = {"probe": "P18", "stamp": STAMP, "run_plan": "docs/optimization/M1_RUN_PLAN.md, run 1c", "script": "tools/hysys_probes/hysys_cs4_srk_recreate_watch.py",
               "script_sha256": APP.get("script_sha256"), "log": os.path.basename(PATHS["log"]), "status": "started", "deadline_s": DEADLINE_S,
               "call_deadline_s": CALL_DEADLINE_S, "caps": {"column": COLUMN_CAP, "recycles": RECYCLE_CAP}, "monitor_s": MONITOR_S, "deadline_step": None,
               "outcomes": {}, "purpose_met": None,
               "oracle11": {"case": os.path.basename(PATHS["oracle11"]), "record_stamp": record["stamp"], "sha256_before": APP["sha11_before"]}}
    for k, what in steps.items():
        summary[f"step_{k}"] = {"what": what, "status": "not run"}
    return summary


def monitor_summary(summary):
    """The monitor's part of the summary: the classification of step 3's release and of the step that was running at
    the end (the step a deadline or the watchdog ended), from their own samples."""
    monitor = APP["monitor"]
    if monitor is None:
        return None
    samples, base = list(monitor.samples), APP.get("baseline_windows")
    # the call pending when the process was killed, else (fix round 1) the step that stopped, else the label at the end;
    # fix round 2: the step that stopped outranks a process gone in the close (a close ended by its deadline after a stop)
    stalled = APP.get("gone_at")
    if stalled in (None, "close"):
        stalled = APP.get("stopped_at") or stalled or monitor.label
    out = {"samples": len(samples), "sqlservr_pids": monitor.sql_pids, "label_at_end": monitor.label, "gone_at": APP.get("gone_at"),
           "stopped_at": APP.get("stopped_at"), "release": None}
    if "3.release" in APP["labels"]:  # fix round 1: classified only when it was reached
        out["release"] = classify(samples, base, "3.release", APP["step_deadlines"].get("3.release"))
        returned = summary["step_3"].get("release")
        if returned is not None:  # the release returned: there is no stall there to classify
            out["release"]["release_returned_s"] = returned.get("total_s")
            out["release"]["verdict"] = f"not needed: the release returned in {returned.get('total_s')} s"
    if stalled not in ("3.release", "4.done", "close"):
        out["at_end"] = classify(samples, base, stalled, APP["step_deadlines"].get(stalled))
        if stalled == "3.pre_release_windows":  # fix round 2: samples milliseconds apart: the windows only, no CPU verdict
            out["at_end"].update(cpu_rate=None, cpu_rate_whole=None, series=[],
                                 verdict="windows only: the sample before the release gives no CPU verdict")
    return out


def purpose(summary, code):
    """The run's purpose (run plan section 2.4): it ends with 0, 7 or 8 and every step it reached has an outcome."""
    reached = [s for s in dict.fromkeys(APP["labels"]) if s in CLASSIFIED]
    missing = [s for s in reached if s not in summary["outcomes"]]
    return {"met": code in (0, 7, 8) and not missing, "reached": reached, "without_outcome": missing}


def run(session, record, summary):
    from sketch2sim.optim.hysys import SessionError, SessionTimeout

    try:
        monitor = Monitor(APP["sampler"], session.own_pid, MONITOR_S)
        APP["monitor"] = monitor
        monitor.start()  # from HYSYS's start to its end (probe 15 started it after step 1)
        case, comps = step1(session, record, summary)
        step2(session, case, comps, summary)
        step3(session, case, comps, summary)
        step4(session, case, comps, summary)
    except Exception as error:
        # fix rounds 1 and 2, the catch-all: an exception but a stop and the session's deadline (the watchdog ends the
        # process without one) gives the step that was running its outcome. A COM error (is_com_error, or any error once a
        # COM error has said that the process is gone: pywin32 raises AttributeError("<unknown>.X") after a death) is
        # "raised: ..." (or "the process went away (...)"), and the run ends as a stop (exit 7); an error that is not a
        # COM error (a bug of the probe, or the session's SessionError when its own HYSYS could not be ended after a
        # deadline) is "raised (not a COM error): ...", and the run ends in the error exit as before (exit 1)
        if isinstance(error, (Stop, SessionTimeout)):
            raise
        note_gone(error)
        com = not isinstance(error, SessionError) and (is_com_error(error) or not alive())
        where = APP["monitor"].label if APP["monitor"] is not None else None
        APP["raised_at"] = summary["raised_at"] = where
        status = f"raised{'' if com else ' (not a COM error)'}: {type(error).__name__}: {err(error)}"
        if com and not alive():
            status = f"the process went away ({status})"
        rec("raised", raised_at=where, com_error=com, error=f"{type(error).__name__}: {err(error)}", traceback=traceback.format_exc()[-2500:])
        for k in range(1, 5):
            if summary[f"step_{k}"].get("status") == "started":
                summary[f"step_{k}"]["status"] = "failed"
        if where is not None:
            APP["stopped_at"] = where
            outcome(summary, where, status, raised_at=where, com_error=com)  # fix round 2: the outcome first, then the windows
            stop_windows(summary, where)
        if com:
            raise Stop(f"{where}: {status}") from error
        raise
    finally:
        if session.case is not None:  # not gone: a deadline that fired leaves no case to close
            try:
                with call_block(session, "close"):
                    close_case(session, session.case, "the work copy")
            except Exception as error:  # a deadline here is recorded; it must not replace how the run ended
                rec("close.error", error=f"{type(error).__name__}: {err(error)}")
                monitor = APP["monitor"]
                summary["close"] = {"error": f"{type(error).__name__}: {err(error)}",
                                    "classification": classify(list(monitor.samples), APP.get("baseline_windows"), "close", CALL_DEADLINE_S).get("verdict")
                                    if monitor is not None else None}
        if APP["monitor"] is not None:
            APP["monitor"].stop()
            summary["monitor"] = monitor_summary(summary)
        write_json(PATHS["summary"], summary)


# ------------------------------------------------------------------ the session, the watchdog, main (probe 14's)
def session_log(event, record):
    APP["session_records"][event] = dict(record)  # fix round 1: the last record of each event, for the summary
    rec(f"session.{event}", **record)


def watchdog(seconds):
    """Probe 14's: after PROBE_WATCHDOG seconds kill the session's own HYSYS (its PID and start time) and leave, with the
    summary's status, the monitor's classification, the oracle's hash, the work copies and the processes written first,
    and a line on stderr. Only while the start is still pending, probe 13's rule is used instead."""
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
            window = (APP["start_filetime"] - 10**7, APP["start_filetime"] + int(START_WINDOW_S * 10**7))
            new = {p for p in now.running - APP["listed_before"] if p in now.started and window[0] <= now.started[p] <= window[1]}
            found.update(new_in_window=sorted(new), new_running=sorted(now.running - APP["listed_before"]))
            if len(new) == 1:
                pid = min(new)
                started = now.started.get(pid)
        APP["watchdog_fired"] = {"seconds": seconds, "pid": pid, "killed": None}
        killed = bool(table.kill(pid, started)) if table is not None and pid is not None and started is not None else False
        APP["watchdog_fired"]["killed"] = killed
        try:
            rec("watchdog", seconds=seconds, pid=pid, started=started, killed=killed, label=(APP["monitor"].label if APP.get("monitor") else None),
                gone_at=APP.get("gone_at"), **found)
        except Exception:
            pass
        print(f"PROBE 18: watchdog after {seconds} s: PID {pid} killed {killed}; see {PATHS['log']}", file=sys.stderr, flush=True)
        if killed:
            deadline = time.monotonic() + 10.0
            while time.monotonic() < deadline and pid in census(table).running:
                time.sleep(0.5)
        for what, fn in (("the oracle", lambda: oracle_after("watchdog")), ("the work copies", copies_after), ("the processes", still_running)):
            try:
                APP[f"watchdog_{what}"] = fn()
            except Exception as error:
                print(f"PROBE 18: the watchdog's look at {what}: {error}", file=sys.stderr, flush=True)
        try:
            summary = APP["summary"]
            if summary is not None:
                summary["status"] = f"watchdog after {seconds} s (PID {pid} killed {killed})"
                summary["exit_code"] = 6 if APP.get("oracle11_changed") else 3
                summary["purpose_met"] = {"met": False, "why": "the watchdog ended the run"}
                summary["monitor"] = monitor_summary(summary)
                summary["work_copies"] = APP.get("watchdog_the work copies")
                summary["still_running"] = APP.get("watchdog_the processes")
                summary["oracle11"].update(sha256_after=APP["sha11_after"], unchanged=not APP["oracle11_changed"])
                write_json(PATHS["summary"], summary)
        except Exception as error:
            print(f"PROBE 18: the watchdog's summary: {error}", file=sys.stderr, flush=True)
    finally:  # whatever failed above, the run ends here
        os._exit(6 if APP.get("oracle11_changed") else 3)


def still_running():
    """Probe 14's: the running AspenHysys.exe processes after the session has quit, the entries listed before the start
    left out; anything but an empty list is printed on stderr."""
    from sketch2sim.optim.hysys import census

    table = APP["table"]
    if table is None:
        return []
    now = census(table)
    left = sorted(now.running - APP["listed_before"]) if now.error is None else f"unknown: {now.error}"
    if left:
        print(f"PROBE 18: AspenHysys.exe is still running at the exit: {left}. The probe kills only the process it started. "
              "Unless you started HYSYS yourself during the run, end it in the Task Manager.", file=sys.stderr, flush=True)
    return left


def digest(summary):
    out = {"status": summary["status"], "deadline_step": summary.get("deadline_step")}
    for k in range(1, 5):
        out[str(k)] = summary[f"step_{k}"].get("status")
    out["release"] = summary["step_3"].get("release")
    m = summary.get("monitor") or {}
    out["classification"] = {"release": (m.get("release") or {}).get("verdict"), "at_end": (m.get("at_end") or {}).get("verdict")}
    out["outcomes"] = {k: v.get("status") for k, v in summary.get("outcomes", {}).items()}
    return out


def main(table=None, dispatch=None, sampler=None):
    from sketch2sim.optim.hysys import HysysSession, SessionTimeout, StartRefused, WindowsProcessTable, census

    os.makedirs(RESULTS, exist_ok=True)
    APP["script_sha256"] = safe(lambda: sha256_of(os.path.abspath(__file__)))
    rec("start", probe="P18", visible=VISIBLE, watchdog_s=WATCHDOG_SECONDS, deadline_s=DEADLINE_S, call_deadline_s=CALL_DEADLINE_S, monitor_s=MONITOR_S,
        caps={"column": COLUMN_CAP, "recycles": RECYCLE_CAP}, results=RESULTS, python=sys.version.split()[0], stdout_note=STDOUT_NOTE, script_sha256=APP["script_sha256"])
    missing = [p for p in (PATHS["oracle11"], PATHS["oracle11_json"]) if not os.path.isfile(p)]
    if missing:
        rec("refused", reason="the probe-11 oracle or its record is missing", missing=missing)
        return 5
    try:
        record = load_record()
        APP["sha11_before"] = sha256_of(PATHS["oracle11"])
    except (OSError, ValueError, KeyError, TypeError, IndexError) as error:
        rec("refused", reason="the probe-11 record or the oracle cannot be read", error=f"{type(error).__name__}: {err(error)}")
        return 5
    if APP["sha11_before"] != ORACLE11_SHA256:  # fix round 1: the oracle as recorded, checked before HYSYS starts
        rec("refused", reason="the probe-11 oracle is not the recorded one", sha256=APP["sha11_before"], recorded=ORACLE11_SHA256)
        banner(f"THE PROBE-11 ORACLE IS NOT THE RECORDED ONE: {PATHS['oracle11']}\n  sha256 {APP['sha11_before']}\n  recorded {ORACLE11_SHA256}")
        return 6
    try:
        APP["sampler"] = sampler if sampler is not None else WinSampler()
    except (OSError, AttributeError) as error:
        rec("refused", reason="the monitor's Win32 calls cannot be loaded", error=f"{type(error).__name__}: {err(error)}")
        return 5
    rec("oracle11", path=PATHS["oracle11"], sha256=APP["sha11_before"], record_stamp=record["stamp"], X_record=record["X"])
    summary = new_summary(record)
    APP["summary"] = summary
    write_json(PATHS["summary"], summary)
    table = table if table is not None else WindowsProcessTable()
    session = HysysSession(table, dispatch, visible=VISIBLE, log=session_log)
    APP["table"], APP["session"] = table, session
    before = census(table)
    APP["listed_before"] = before.listed if before.error is None else frozenset()
    threading.Thread(target=watchdog, args=(WATCHDOG_SECONDS,), daemon=True).start()
    code = 0
    changed = False
    try:
        APP["start_filetime"] = int((time.time() + FILETIME_EPOCH_S) * 10**7)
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
        rec("dispatch", pid=session.own_pid, started=session.own_started)  # the build is read in step 1, under its deadline
        try:
            run(session, record, summary)
            summary["status"] = "completed: the release returned"
            code = 0
        except SessionTimeout as timeout:
            where = APP.get("gone_at") or (APP["monitor"].label if APP["monitor"] is not None else None)
            summary["deadline_step"] = where
            summary["status"] = f"deadline in {where}: {err(timeout)}"
            for k in range(1, 5):
                if summary[f"step_{k}"].get("status") == "started":
                    summary[f"step_{k}"]["status"] = f"ended by the deadline in {where}: {err(timeout)}"
            rec("deadline", in_step=where, reason=err(timeout), cause=err(timeout.__cause__) if timeout.__cause__ else None)
            m = summary.get("monitor") or {}
            judged = (m.get("release") if where == "3.release" else m.get("at_end")) or {}
            boxes = [{"class": w.get("class"), "title": w.get("title"), "visible": w.get("visible"), "texts": [c.get("text") for c in w.get("children", [])]}
                     for w in judged.get("new_windows", [])]
            outcome(summary, where, "deadline", reason=err(timeout), classification=judged.get("verdict"), new_windows=boxes)
            write_json(PATHS["summary"], summary)
            code = 8
        except Stop as halted:
            summary["status"] = f"stopped: {halted}"
            rec("stopped", reason=str(halted))
            code = 7
        except Exception:
            APP["errors"] += 1
            tb = traceback.format_exc()
            rec("error", traceback=tb[-2500:])
            summary["status"] = "error"
            summary["error"] = tb[-1500:]
            code = 1
    except BaseException as error:  # Ctrl+C: the summary says so; the finally still quits HYSYS and checks the oracle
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
            except Exception as error:
                APP["quit_failed"] = f"{type(error).__name__}: {err(error)}"
                rec("quit.error", error=APP["quit_failed"])
                print(f"PROBE 18: {error}", file=sys.stderr, flush=True)
                summary["status"] = f"{summary['status']}; the session's own HYSYS could not be ended"
            left = still_running()
            changed = oracle_after("after HYSYS has gone")
            summary["session_exit"] = APP["session_records"].get("exit")  # fix round 1: the session's exit record (quit, killed)
            summary["work_copies"] = copies_after()
            summary["still_running"] = left
            summary["oracle11"].update(sha256_after=APP["sha11_after"], unchanged=not APP["oracle11_changed"])
            fired = APP["watchdog_fired"]
            if fired:
                summary["status"] = f"watchdog after {fired['seconds']} s (PID {fired['pid']} killed {fired['killed']}); then {summary['status']}"
            write_json(PATHS["summary"], summary)
            APP["summary_final"] = True
    if changed:
        return 6
    if APP["watchdog_fired"]:
        return 3
    return 1 if APP["quit_failed"] and code in (0, 7, 8) else code


HELP = """\
HYSYS COM probe 18 (run 1c of docs/optimization/M1_RUN_PLAN.md, section 2.4): HDA Set re-created on SRK, on a copy of
the cs4 oracle, each call bounded and watched; nothing is saved. In run 1b (probe 17), after Remove("HDA Set") on the
package's reaction sets, the package's and the case's sets then read empty (that the removal deleted the set is
inferred: facts file section 20); this run builds on that.
  1  the copy as saved     2  T-101 capped at 1000 iterations and the recycles at 20, a baseline release, E1's follow-up
  3  inside one basis change: HDA Set removed from the package's reaction sets (in run 1b the package's and the case's
     sets then read empty; that the removal deleted the set is inferred: facts file section 20), the package to SRK,
     HDA Set re-created as probe 11 built it (HDA too, when it went with the set; a kept HDA gets Basis, the six
     Arrhenius parameters and ReactionPhase written again after its activation) and associated with the package;
     after EndBasisChange, the reads, then R-101's set written through a fresh handle (probe 11's order); each step in
     its own deadline block of 120 s, each call recorded as soon as it returns; a new dialog (#32770) reading visible
     before the release is a stop; then the release under a deadline of 330 s
  4  probe 14's part 2 after its release (the column run, the settle passes, the one retry), under the same deadline
Every COM call of the steps runs under a deadline; a monitor thread samples the HYSYS process's CPU time and windows
every 5 s, outside COM, from just after HYSYS's start to the close. Every step reached ends with an outcome.

How to run it. Close every Aspen HYSYS window first (the start check of HysysSession refuses otherwise). From the root
of the fork, with the fork's virtual environment, with stdout and stderr redirected (--stamp gives those files and the
log the same stamp):

  Git Bash
    stamp=$(date +%Y%m%d_%H%M%S)
    .venv/Scripts/python.exe -X utf8 tools/hysys_probes/hysys_cs4_srk_recreate_watch.py --stamp $stamp > tools/hysys_probes/results/probe18_${stamp}_stdout.txt 2> tools/hysys_probes/results/probe18_${stamp}_stderr.txt

Use a new stamp for each run: a reused stamp's stdout and stderr are emptied by the shell's redirection before the probe
refuses the stamp (its log, summary or work copy exists already: exit 2).

The probe takes about 2 to 10 minutes in most outcomes, and at most about 21 minutes (the watchdog), predictions: HYSYS
starts (16 to 77 s), one copy is opened, and the re-creation and the release end by themselves or at their deadlines.
"""

EPILOG = """\
Environment:
  PROBE_VISIBLE=1      show the HYSYS window (default: invisible, as probe 14 ran)
  PROBE_DEADLINE=<s>   step 3's release and step 4, each (default 330)
  PROBE_MONITOR_S=<s>  the monitor's interval (default 5)
  PROBE_WATCHDOG=<s>   after this many seconds (default 1200) kill the HYSYS process the session started; exit code 3

Files, all in tools\\hysys_probes\\results:
  read     probe11_cs4_oracle.hsc   copied and hashed only: never opened, never saved (sha256 before and after)
           probe11_cs4_oracle.json  the oracle's readings
  written  probe18_<stamp>.jsonl, probe18_<stamp>_summary.json   one record per step and per sample; the run in one structure
           probe18_work_main_<stamp>.hsc                       the copy HYSYS opens; git-ignored, never saved

Exit codes: 0 the release after the re-creation returned and step 4 ran; 8 a deadline ended a step (deadline_step in the
summary names it); 1 an error that is not a COM error (a bug of the probe, or the session's error when its own HYSYS
could not be ended after a deadline; at a step, its outcome says so), or the session's own HYSYS could not be ended; 2
bad arguments, or
a stamp whose log, summary or work copy exists; 3 the watchdog; 4 the start check refused; 5 an input is missing or
unreadable; 6 the probe-11 oracle changed, or is not the recorded one (checked before HYSYS starts); 7 a stop: a step's
outcome is not the one the next step needs (a COM error at a call included: its outcome "raised: ..."). The exit code
and whether the run met its purpose (every reached step has an outcome) are written into the log's done record and the
summary.
"""


def stamp_type(text):
    try:
        datetime.strptime(text, "%Y%m%d_%H%M%S")
    except ValueError:
        raise argparse.ArgumentTypeError(f"{text!r} is not a stamp of the form YYYYMMDD_HHMMSS") from None
    return text


def parse_args(argv=None):
    """--help ends here, before any file is written. --stamp replaces the stamp taken at start-up. A stamp whose log,
    summary or work copy exists already is refused (exit 2; fix round 1 added the summary and the work copy)."""
    parser = argparse.ArgumentParser(prog="hysys_cs4_srk_recreate_watch.py", description=HELP, epilog=EPILOG, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--stamp", type=stamp_type, metavar="YYYYMMDD_HHMMSS", help="the stamp in the names of the log, the summary and the work copy (default: the time of start-up)")
    args = parser.parse_args(argv)
    if args.stamp:
        set_paths(RESULTS, args.stamp)
    for what, path in (("a log", PATHS["log"]), ("a summary", PATHS["summary"]), ("a work copy", os.path.join(RESULTS, f"{WORK_PREFIX}main_{STAMP}.hsc"))):
        if os.path.exists(path):
            parser.error(f"{what} with this stamp exists already: {path}")
    return args


def entry(argv=None):
    """The command line: parse, run main(), and settle the exit code whatever path main() left by (probe 14's); the code
    is written into the done record and the summary."""
    parse_args(argv)
    try:
        code = main()
    except BaseException as error:  # KeyboardInterrupt too: HYSYS must not be left running
        rec("fatal", traceback=traceback.format_exc()[-2500:])
        session = APP.get("session")
        if session is not None:
            try:
                session.quit()
            except Exception as quit_error:
                print(f"PROBE 18: {quit_error}", file=sys.stderr, flush=True)
        summary = APP.get("summary")
        text = None
        if summary is not None and APP.get("end_steps") and not APP.get("summary_final"):
            text = f"{summary.get('status')}; then {type(error).__name__} in the end steps"
        elif summary is not None and not APP.get("end_steps"):
            text = f"error before the run: {type(error).__name__}"
        if text is not None:
            try:
                summary["status"] = text
                write_json(PATHS["summary"], summary)
            except Exception as write_error:
                print(f"PROBE 18: the summary could not be written: {write_error}", file=sys.stderr, flush=True)
        code = 1
    if not APP["after_checked"]:
        oracle_after("end")
    if APP.get("watchdog_fired"):
        code = 3
    if APP["oracle11_changed"]:
        code = 6
    why = {0: "the release after the re-creation returned and step 4 ran", 1: "an exception was logged, or the session's own HYSYS could not be ended",
           4: "not started: the start check refused", 5: "not started: an input is missing or unreadable",
           6: "THE PROBE-11 ORACLE CHANGED, or it is not the recorded one",
           7: "stopped: a step's outcome is not the one the next step needs (the summary's outcomes)",
           8: "a deadline ended a step: see deadline_step, its outcome and the monitor's samples"}.get(code, "")
    summary = APP.get("summary")
    met = purpose(summary, code) if summary is not None else {"met": False, "why": "no summary"}
    rec("done", exit_code=code, why=why, purpose_met=met, log=PATHS["log"], summary=PATHS["summary"])
    if summary is not None:
        try:
            summary["exit_code"] = code
            summary["purpose_met"] = met
            write_json(PATHS["summary"], summary)
        except Exception as write_error:
            print(f"PROBE 18: the summary's exit code could not be written: {write_error}", file=sys.stderr, flush=True)
    if code != 0:
        print(f"PROBE 18 ended with exit code {code} ({why}): see {PATHS['log']}", file=sys.stderr, flush=True)
    return code


if __name__ == "__main__":
    sys.exit(entry())
