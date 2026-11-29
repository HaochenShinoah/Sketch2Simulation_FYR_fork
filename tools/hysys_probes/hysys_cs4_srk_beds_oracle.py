"""HYSYS COM probe 16 (P16): the acceptance oracle of D1 on SRK with the two catalytic beds, built on a copy of the cs4 oracle.

Run 1e of docs/optimization/M1_RUN_PLAN.md (its section 2.6, to come), the oracle probe that follows run 1a, written on
the orchestrator's answers in auto mode (orch_decisions_a4_p16.md, under Haochen's delegation of 2026-11-27, for his
confirmation); it runs only on the orchestrator's later go-ahead. Haochen's decision of 2026-11-28 ("1. I accept.", on
the orchestrator's recommendation): the oracle probe skips the old reactor on SRK. It removes HDA Set, switches the
package to SRK and goes straight to building the two catalytic beds with their own set, which decision 15 has it do
anyway; the snapshot "SRK at the old reactor" of the approved order is dropped. So P16 does not re-create HDA Set,
attaches nothing to the old R-101 and does not converge the loop at the old reactor on SRK. The same day he decided that
V-103's and T-101's changes come after the beds, on SRK ("Yes, after the beds"). The ground (facts file sections 20 to
22): in runs 1b to 1d the removal of HDA Set by name took the set out of the case, and in runs 1c and 1d HDA with it
(inferred; run 1b did not read the reactions), and in run 1d the release after the switch, with the old R-101 in place
and no reaction, returned with R-101 converting no toluene (1.9e-16), T-101 failing at its cap on both sets of
specifications and RCY-2 unconverged.

The script is probe 14's (hysys_cs4_acceptance_oracle.py, run 1, which stopped in its part 2: facts file section 18)
copied, every probe14_ prefix renamed to probe16_, with probe 19's harness (hysys_cs4_srk_release_watch.py, run 1d:
facts file section 22). It follows decisions 15 and 16 of 2026-11-26 (plan section 9.7): R-101 is Turton's catalytic
reactor of his Problem 13.11, two adiabatic beds with Quench Gas as the cold shot of the second and 655 C at the exit of
each (decision 15 (1)); T-101 at 25 stages with the feed at stage 12 (3); SRK (5); V-103 at 2.8 bar (6); D1's acceptance
target is the oracle this probe saves (4). HYSYS is started through HysysSession, whose start check is decision 16's
rule (sketch2sim/optim/hysys).

The parts run in the order of PART_ORDER, one constant: 0, 1, 2 (part 5 merged into it), 3, 4, 6, 7, 8, 9 (Haochen,
"Yes, after the beds"). The alternative order of session A4's brief, 0, 1, 3, 4, 2, 6, 7, 8, 9, is the same constant
with parts 3 and 4 before part 2; any order keeps part 0 first, part 1 second and parts 6 to 9 last (order_problem).
  0  the catalytic law in a standalone PFR first, in a new case (probe 14's part 0 as approved, run plan section 2.1,
     item 1; executed in P14, facts file section 18): SRK (the package read back before anything is judged); Hydrogen,
     Methane, Benzene, Toluene; the kinetic reaction of Problem 13.11; one PFR fed the probe-11 oracle's Heated Feed,
     2.3 m, 20 segments, 50 kPa, at the volume the reactor module gives for 655 C at its exit. AMENDMENT: both bases are
     solved and recorded, the molar-concentration basis first and then, in the same reaction, the partial-pressure
     basis (A / R^1.5, beta -1.5), each checked against the module at the same feed and volume, within 1 K and 0.5
     points of conversion. AMENDMENT: on SRK the concentration basis takes the package's vapour density, so its rate is
     the ideal-gas rate times Z^-1.5 (Z about 1.0077 by the review's desk calculation, 0.67 points by itself; P14
     measured Zbar 1.00654 and a gap of 0.572 points: facts file section 18); it passes on either of two checks, at Z = 1
     or with A x Zbar^-1.5, Zbar from HYSYS's MolarDensity at the PFR's feed and outlet (taken only between 1.0027 and
     1.0127) or else a desk SRK value, said so; both checks are recorded. The oracle takes the concentration basis if it
     passes, else the partial-pressure basis if that passes; if neither passes the run stops before the flowsheet is
     touched
  1  a work copy of the probe-11 oracle opened and read as saved
  2  SRK and the two catalytic beds at their predicted volumes, part 5 merged into it (orch_decisions_a4_p16.md points
     1, 3 and 4): probe 19's caps under the hold (T-101 1000, both recycles 20), read back, a baseline release and E1's
     follow-up; the reads before the hold, judged (the case as runs 1b to 1d found it); one hold; inside one basis
     change (ONE_BASIS_CHANGE; False: two, option (b), the removal and the switch in the first), each call in its own
     block and recorded as it returns: HDA Set removed from the package's sets (by name; by position only if that
     raises, with the process there and HDA Set still listed), the package to SRK, the catalytic reaction (the basis
     part 0 chose) in its own set built by probe 14's add_kinetic in probe 10's order, AssociateFluidPackage,
     EndBasisChange; with the solver still held, the reads after it (judged; the law recorded only), R-101 removed,
     R-101 Bed 1, R-101 Quench Mixer and R-101 Bed 2 added (names of MANIFEST_SCHEMAS.md v0.9), each bed on the new set
     through the handle ReactionSets.Add returned, 2.3 m, 20 segments, 50 kPa, no energy stream, at the tube length of
     its predicted volume (a write that raised: a stop before the release); a window sample; the first release on SRK;
     the beds' sets read through fresh handles and the recycles' iterations against their caps; probe 14's part-2
     sequence in probe 19's three blocks (cf.Run() and the settle passes; the one stated retry from the start-up
     specifications; the settle passes after it); the reads after it (the beds' sets, the law against the law written,
     the beds, the mixer, the links: the state at the caps); probe 11's caps (10,000; 100) written back under the hold,
     read back and released; the snapshot; then the verdict, every check evaluated and every failure listed: each bed
     converting more than 1 % of its feed's toluene, the beds' sets as read before the release, after it and after the
     sequence, part 2's rule on the state after the caps' restore, and part 5's checks as approved
  3  V-103 at 2.8 bar (on SRK with the beds): its VesselPressureDrop = the pressure of V-102's liquid - 280 kPa
  4  T-101 at 25 stages (on SRK with the beds): cap 1000, NumberOfTrays with the solver running, both stage pressures
     written again, the feed re-created at stage 12 under the hold straight after the resize, cf.Run() when needed, cap
     restored
  6  the two recycles held as fixed feeds (IsIgnored); each bed's exit tuned to 655 C in this open loop (a bracketed
     Illinois search on the tube length at the fixed diameter, probe 11's search); RCY-1 then RCY-2 closed (W16.10);
     both beds tuned again in the closed loop until both exits are within 0.05 K of 655 C. AMENDMENT: both lengths
     together, by Broyden's method, since the two exits are coupled through the toluene recycle; when it ends beyond
     0.05 K, the plan's way (bed 1, then bed 2, bracketed, in sweeps) is tried. The searches stop at 0.02 K, the low end
     of the closed loop's derived exit noise, so they may end on their budgets (TUNE_TRIES, EXPANSIONS, CLOSED_SOLVES,
     SWEEPS = 14, 4, 16, 6); the 0.05 K check decides. Stricter (orch_decisions_a4_p16.md point 4): a closed-loop point
     whose recycles do not both read Converged (1) is not usable: it enters no arithmetic (no Jacobian column, no
     Broyden update, no bracket move) and is never the best point; it ends Broyden's search, which hands over to the
     sweeps, and in a sweep it ends the sweeps. Open-loop points are unaffected
  7  the final state checked by a guard (part 7's own, with T-101's cap at 10,000 and both recycles' at 100 read back);
     each bed's set and the law read once more, a law member whose read returns other than the number written (the
     -32767 sentinel included) a stop, one whose read raises recorded only; the case's inventory read by D0's own
     reader (sketch2sim/optim/completion_exec: read_case, structure_operations; P9 of a4_p16_impl_spec.md, the
     orchestrator's addition, for run 2's check; its port gets are first executions, below), recorded, a read that
     raises recorded as its error and no stop; saved with the solver free as
     results/probe16_cs4_oracle.hsc, the case closed, hashed, and its record results/probe16_cs4_oracle.json written
  8  repeatability on a reopened copy of the new oracle (probe 11's moves: the heater outlet 605, 600, 595, 600 C,
     then both bed volumes x1.02, x1, x0.98, x1; AMENDMENT: the moves made twice), at recycle sensitivity 1 and at 10:
     the observed range of every reading at the oracle's inputs, from which D1's match tolerance is fixed (W16.7)
  9  optional (--skip-part-9 leaves it out): a failed column point timed as E1 meets it, at the column caps 10,000
     and 1000, at 25 stages
After each of parts 1 to 4, 6 and 7 a snapshot of the flowsheet is kept, and parts 2, 3, 4 and 7 take the effect of
their change on the snapshot of the part run before them among parts 1, 2, 3, 4 and 7 (previous_snapshot: part 6's
search is not a change of its own), effect numbers for the register's alternatives (W5, W9): in the order run, SRK and
the two beds at their predicted volumes (part 2 on part 1), V-103 at 2.8 bar (part 3 on part 2), T-101 at 25 stages
(part 4 on part 3), the beds sized to 655 C (part 7 on part 4). The effect of SRK alone and of the beds alone is not
measured.

Numbers that are predictions come from the reactor module (sketch2sim/optim/reactor.py, W10) at the feeds this probe
reads; a prediction is what HYSYS is checked against, never a result. Stops (run plan section 1): a step that does not
converge after its stated retries, or a case not in the state the next step needs, ends the run with exit code 7; the
log records the state, nothing is saved as an oracle before part 7's save, and the parts after it do not run. No value
of class uncertain_physics is changed to make something converge.

The harness is probe 19's (probes 15, 17 and 18 and their fix rounds), adapted in names:
  - every COM block runs in a deadline block of its own, call_block(session, label, seconds): 120 s (CALL_DEADLINE_S)
    for single calls and reads, 330 s (DEADLINE_S) for each block that releases the solver, runs the column, saves or
    reopens a case (run 1a's run-plan values, section 2.2, not defaults of HysysSession). A deadline kills the
    session's own HYSYS (by its PID and start time) and ends the run with exit 8: deadline_step names the block, and
    its outcome carries the monitor's classification and the windows new since the baseline; a deadline in the final
    close is the run's deadline too (exit 8, deadline_step "close", its classification in the close's outcome), the
    run's own end kept in its status; when that deadline's kill does not end the session's own HYSYS (the session's
    SessionError, not a SessionTimeout), deadline_step is "close" and the close's outcome "deadline" all the same, and
    the run ends in the error exit, 1, as at any other block, its status "<the run's end>; then a deadline in close,
    the session's own HYSYS not ended: ..." (records-1 of the review's pass 2b). Each result is logged inside its
    block as soon as it is known: every write made under the hold (or inside part 0's basis changes) is logged as it
    returns, before the release (probe 15's amendment), and that release (or EndBasisChange) is made only while the
    process is there, so that after a deadline's kill a release on the dead server cannot take the place of the write
    that was pending. An outcome is
    written for each fixed label after its block, only while the process is there (CLASSIFIED lists the labels that
    need one when reached; the numbered labels of part 6's search points, part 8's moves and part 9's points get one
    only from a deadline or a stop). Labels with no COM call and no deadline: 2.verdict, 7.record and the window samples
    (*.baseline_windows, 2.pre_release_windows)
  - the time budget (orch_decisions_a4_p16.md point 8; its margin widened by session A4, for Haochen's confirmation): a
    block is entered only when the time since the watchdog's start, the block's deadline and the end margin stay under
    the watchdog (WATCHDOG_SECONDS, 1800 s); otherwise the block gets the outcome "time budget" and the run stops (exit
    7). The end margin is what the run's end can take after any block: the final close's deadline (CALL_DEADLINE_S,
    120 s) and the session's worst-case quit (HysysSession.quit: Quit under its watchdog of quit_wait_s, then up to
    quit_wait_s more for the process to leave, then a kill and up to kill_wait_s: 2 x 90 + 30 = 210 s), 330 s in all;
    the polls that end those waits and the monitor's join, seconds, are not counted. A block of 330 s is so entered only
    before about 1140 s, one of 120 s before about 1350 s, and part 7's save is begun only when the save, the close and
    the hash fit together (before about 1010 s). The final close is never refused by the time budget: it is always
    attempted, under its own deadline
  - the monitor thread (Win32 only, never COM) samples the session's own process every 5 s, from just after HYSYS's
    start (before part 0) to the last close (before Quit): its CPU seconds, working set and top-level windows (with the
    child texts of a dialog, class #32770, or of a window new since the baseline), and the CPU of each sqlservr.exe. A
    window baseline is taken before part 0, after part 1's open and before part 2's hold; the sample before part 2's
    release becomes the baseline for the rest of part 2. The block a deadline ended is classified from its own samples:
    "solving" at 0.5 CPU s per s or more over the last 60 s; below 0.05, "waiting: a dialog (#32770)", "waiting: a new
    window of another class" or "waiting: no new window"; else "unclear" (derived from the samples, not a HYSYS
    reading). If a box appears, the record keeps whether it reads visible and its text
  - a stop writes its outcome first, then takes one window sample (record "stop.windows"), then ends the run (exit 7);
    before part 7's save, a COM error at a call not made through safe() gives the block that was running its outcome
    ("raised: ...", or "the process went away (...)") and ends the run as a stop (exit 7); an error that is not a COM
    error gives "raised (not a COM error): ..." and the error exit (exit 1); once a COM error has said that the process
    is gone with no deadline acting, no block is entered (end_if_gone) and every reached block without an outcome gets
    "the process went away (gone at ...)"; RPC_S_CALL_FAILED_DNE counts as the process gone
  - values that are not plain are recorded as their repr(), never through str() (a COM call)
After the save, parts 8 and 9 keep probe 14's rule as the approved exit codes give it (orch_decisions_a4_p16.md point 7:
an error in part 8 or 9 after the save is exit 1): an error there that is not the session's own, a COM error and the
process gone included, is logged ("8-9.error"), the block that was running gets its outcome classified as above
("raised: ...", "raised (not a COM error): ..." or "the process went away (...)"), part 9 is left out after an error in
part 8, and the run goes on to its end with exit 1, the oracle staying saved with its record. The session's
SessionError passes through to run() and main: a deadline there (SessionTimeout) ends the run with exit 8
(a4_p16_impl_spec.md section 4), and the session's own HYSYS not ended after a deadline's kill goes through run()'s
catch-all ("raised (not a COM error): SessionError ...") to the error exit, 1. The time budget's stop there ends the run
with exit 7 (point 7). Probe 14 took every error there to exit 1; the deadline and the time budget are the two approved
exceptions. The oracle stays saved with its record either way.

Files. The probe-11 oracle (results/probe11_cs4_oracle.hsc) is used as a file only: its sha256 must read the recorded
one (ORACLE11_SHA256) before HYSYS starts (else exit 6); it is copied to results/probe16_work_main_<stamp>.hsc and only
copies are opened; its sha256 is taken again after HYSYS has gone. The new oracle is written once, by SaveAs of the work
copy's case, and only when SaveAs returned; its case is closed before the file is hashed; it is never opened again (part
8 opens a copy of it, results/probe16_work_R_<stamp>.hsc) and its sha256 is checked at the end; its record is written
at part 7's save and completed in place by parts 8 and 9. An oracle that cannot be read at the end is read again up to
5 times, 1 s apart, before it counts as changed or unreadable (exit 6). A deadline or an error inside part 7's save,
close or hash leaves a file that is not an oracle: the summary says what the file is, and the next P16 refuses to start
while it exists. The probe refuses to start when the new oracle or its record exists (exit 5), and refuses a stamp
whose log, summary, part 0's case or work copy (main or R) exists (exit 2). Part 0's case is saved as
results/probe16_part0_<stamp>.hsc. The log and the summary are results/probe16_<stamp>.jsonl and
probe16_<stamp>_summary.json; stdout and stderr go, by the shell's redirection, to probe16_<stamp>_stdout.txt and
probe16_<stamp>_stderr.txt. The records are written through a temporary file and os.replace, so an interruption never
leaves a truncated one, except on the logged in-place fallback (os.replace refused for 2 s by another process holding
the file), which truncates the file before writing it.

Exit codes (orch_decisions_a4_p16.md point 7): 0 the run reached its end with the oracle saved (part 9 run or skipped);
7 a stop (nothing saved as an oracle when before part 7's save), before the save a COM error at a call and the process
gone with no deadline acting, and the time budget at any time; 8 a deadline ended a block, the final close's included
(deadline_step names it; after the save the oracle stays); 1 an error that is not a COM error (a fault of the probe, or
a HYSYS failure the probe judged and raised: SimulationCases.Add refused 12 times, part 7's SaveAs or hash, part 8's
reopened copy), HysysSession's start failing (its own timeout included), the session's own HYSYS not ended (after a
deadline's kill, the final close's included: deadline_step "close"), or an error in part 8 or 9 after the save, a COM
error and the process gone included (probe 14's rule); 2 bad arguments, or a
stamp whose log, summary, part 0's case or work copy exists; 3 the watchdog; 4 the start check refused; 5 an input
missing or unreadable, the monitor's Win32 calls not loading, or a probe-16 oracle or record existing; 6 the probe-11
oracle not the recorded one before the start, or an oracle file changed (probe 11's at any time, the new one after its
save).

Its purpose (for the auto-mode rule of two runs in a row that stop short), computed apart from the exit code: the new
oracle saved (SaveAs returned, the case closed, the file hashed) with its record, and part 8's acceptance tolerance in
that record; part 9 does not count, so an error in part 9 after a complete part 8 gives exit 1 with the purpose met.
The summary's purpose_met ({"met": ..., "why": ...}) says whether it was met; the watchdog computes it as entry() does
(purpose()), so a watchdog's kill after a complete part 8 still meets the purpose.

COM members. Every call of the probe's own, but the uses marked below, is one that probes 3 to 19 or
docs/optimization/HYSYS_COM_OPTIMIZATION_FACTS.md show working (the registry sketch2sim/optim/hysys/hysys_com_facts.json;
docs/HYSYS_COM_FACTS.md for the mixer and for AttachedFeeds and AttachedProducts, which probes 7 and 10 read); the
reads of D0's reader in 7.inventory are D0's (sketch2sim/optim/completion_exec, whose MEMBERS table gives each one's
status, with the registry's entries of run 2). The helpers are copies of probe 14's and probe 19's (their origin is
named where they are defined; nothing is imported from another probe). The uses no probe has made in the state P16
makes them (orch_decisions_a4_p16.md point 6, with D0's first executions of P9 and the removal by position of probe 19)
are marked FIRST EXECUTION where they stand:
  FIRST EXECUTION  ReactionSets.Remove by position on the package's collection (part 2; only if Remove by name raises,
                   with the process there and HDA Set still listed; runs 1b to 1d removed by name: probe 19's line,
                   run plan sections 2.4 and 2.5)
  FIRST EXECUTION  the catalytic reaction and set (Problem 13.11's law on part 0's basis, the new names) built after
                   the removal of HDA Set and the switch, on the live SRK package (part 2; runs 1c and 1d built HDA's
                   set and law there, every write read back)
  FIRST EXECUTION  Operations.Remove("R-101 Reactor") on the PFR whose set was deleted, after the switch, under the
                   hold (part 2; P6 and P11 removed units of unsolved builds)
  FIRST EXECUTION  two new PFRs and a mixer added after the switch, each bed's set written with the handle
                   ReactionSets.Add returned (part 2; P14's part 0 wrote a new PFR so in a new SRK case, and it read
                   back and reacted)
  FIRST EXECUTION  the release with the new package and the new reactor (part 2; run 1d's release returned in 28.96 s
                   with R-101 not reacting)
  FIRST EXECUTION  the beds' sets read through fresh handles after a release (part 2; the law after a release: P19,
                   HDA's)
  FIRST EXECUTION  the release after probe 11's caps are written back, on SRK with the beds (part 2; its writes are
                   verified)
  FIRST EXECUTION  T-101's feed re-created under the hold straight after the resize (part 4)
  FIRST EXECUTION  TubeLengthValue on the beds of R-101 (parts 2 and 6; P10 and P11 wrote it on one PFR)
  FIRST EXECUTION  IsIgnored = True on a recycle that has converged (part 6), and, when a product reads unknown after
                   it, its values written again as probe 11 wrote the estimates
  FIRST EXECUTION  option (b) only (ONE_BASIS_CHANGE False): an EndBasisChange on SRK with no reaction set in the case
  FIRST EXECUTION  the reads of D0's read_case in 7.inventory, on the oracle's case before its save (P9): the port
                   gets, each with its .name, that D0's MEMBERS table marks first_execution: T-101's TopVapourProduct,
                   TopLiquidProduct, TopWaterProduct (empty on cs4) and BtmLiquidProduct, and LiquidProduct on V-101
                   (tankop), V-102 and V-103 (flashtank), with VapourProduct (MEMBERS: recorded on a filled port,
                   probe 11, and a first execution on an empty one; the three vessels' vapour ports are filled
                   here). Run 2 made them, by D0, on the fork's
                   unsolved cs4 build and its completed case (facts file section 23; the registry's column.*Product.get
                   and vessel.*Product.get entries): an occupied port's get returned its stream, and the get of an
                   empty port (T-101's TopWaterProduct; V-101's VapourProduct on the unsolved build) raised com_error
                   E_FAIL, which D0 records in the operation's gets as raised and places by elimination, as empty, so
                   its read goes on. On the solved oracle case P16 makes them first; the get of T-101's empty
                   TopWaterProduct may raise there too. Each operation's gets, a raised one included when the
                   operation's read completes, are in the log's 7.inventory.read records and in the record's
                   first_executions. A get that raises on an occupied port, or stalls, makes D0 raise CompletionError
                   for that operation, and that error, which names the unread ports but not their errors, is then the
                   read's recorded error; a read that raises is recorded and is no stop; a stall is a deadline (exit
                   8, nothing saved)
  FIRST EXECUTION  only when a new PFR's default differs (it never did in P10 or P14): NumberOfTubes = 1 and
                   PressureDropType = 0 written by bed_geometry (parts 0 and 2)
Part 0's uses that probe 14 marked FIRST EXECUTION (SRK on a new package, Basis 3 solved, Basis 3 -> 2 and beta -1.5 on
a solved reaction, MolarDensity) were executed in P14 (facts file section 18). Reads no probe has made are marked
UNVERIFIED MEMBER and only logged: VesselPressureDrop read back on V-103; Product of the quench mixer (the mixer's links
are judged by AttachedFeeds and AttachedProducts).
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
if REPO not in sys.path:  # the fork's package: HysysSession and the reactor module
    sys.path.insert(0, REPO)

RESULTS = os.path.join(HERE, "results")
STAMP = datetime.now().strftime("%Y%m%d_%H%M%S")
# orch_decisions_a_p16.md point 4 and orch_decisions_a4_p16.md point 8: 1800 s, in this one constant; the time budget
# (budget()) keeps every block, part 7's save included, inside it, so that the watchdog's kill (exit 3, unclassified)
# is the backstop only
WATCHDOG_SECONDS = int(os.environ.get("PROBE_WATCHDOG", "1800"))
VISIBLE = os.environ.get("PROBE_VISIBLE", "0") == "1"
DEADLINE_S = float(os.environ.get("PROBE_DEADLINE", "330"))  # each block that releases the solver, runs the column, saves or reopens a case
CALL_DEADLINE_S = 120.0  # each block of single calls and reads (probe 11's warm re-solves of the closed loop at sensitivity 1
# took 0.78 to 1.47 s, facts file section 13)
MONITOR_S = float(os.environ.get("PROBE_MONITOR_S", "5"))
TRAIL_S = 60.0  # the classification's window: the last 60 s of a block
QUIT_MARGIN_S = 90.0  # the session's quit_wait_s when it gives none of its own (HysysSession's default), for the time budget's end margin
KILL_WAIT_S = 30.0  # the session's kill_wait_s when it gives none of its own (HysysSession's default), for the same
HASH_S = 10.0  # part 7's hash of the new oracle in the time budget: the read and its re-reads (ORACLE_REREADS x ORACLE_REREAD_S)
START_WINDOW_S = 60.0  # the watchdog's fallback takes only a process that started this soon after the start began
FILETIME_EPOCH_S = 11644473600  # seconds from 1601-01-01 to 1970-01-01: a Windows FILETIME from time.time()
T0 = time.time()
SENTINEL = -32767.0
WORK_PREFIX = "probe16_work_"
APP: dict = {}
PATHS: dict = {}

# orch_decisions_a4_p16.md point 2 and Haochen's decision of 2026-11-28 ("Yes, after the beds"): the order of the parts,
# in this one constant. The alternative of the brief, parts 3 and 4 before the switch: ("0", "1", "3", "4", "2", "6", "7",
# "8", "9"). Part 5 is merged into part 2
PART_ORDER = ("0", "1", "2", "3", "4", "6", "7", "8", "9")
# orch_decisions_a4_p16.md point 1 (interim, marked for Haochen): True, option (a), the removal, the switch, the
# catalytic set's build, its association and EndBasisChange in one basis change; False, option (b), the removal and
# the switch in a first basis change and the build and the association in a second, under the same hold
ONE_BASIS_CHANGE = True


def set_paths(results, stamp):
    """Every file this probe reads or writes, from the results folder and the stamp (the tests point it elsewhere)."""
    global RESULTS, STAMP
    RESULTS, STAMP = results, stamp
    PATHS.update(
        log=os.path.join(results, f"probe16_{stamp}.jsonl"),
        summary=os.path.join(results, f"probe16_{stamp}_summary.json"),
        oracle11=os.path.join(results, "probe11_cs4_oracle.hsc"),  # never opened, never saved: copied and hashed only
        oracle11_json=os.path.join(results, "probe11_cs4_oracle.json"),
        oracle16=os.path.join(results, "probe16_cs4_oracle.hsc"),  # written once (SaveAs), never opened by this probe
        oracle16_json=os.path.join(results, "probe16_cs4_oracle.json"),
        part0=os.path.join(results, f"probe16_part0_{stamp}.hsc"),  # the standalone PFR of part 0 (git-ignored)
        probe13_json=os.path.join(results, "probe13_cs4_segments_stages.json"),  # optional: probe 13's 25-stage row, for part 4
    )


def reset_state():
    APP.clear()
    APP.update(sha11_before=None, sha11_after=None, oracle11_changed=False, sha16=None, oracle16_changed=False, after_checked=False, copies=[], errors=0,
               stopped=None, session=None, table=None, listed_before=frozenset(), saved=False, record_written=False, tolerance_written=False, summary=None,
               start_pending=False, start_filetime=None, write_lock=threading.Lock(), rec_lock=threading.Lock(), quit_failed=None, watchdog_fired=None,
               watchdog_started=None, end_steps=False, summary_final=False, monitor=None, sampler=None, baseline_windows=None, step_deadlines={},
               gone_at=None, labels=[], raised_at=None, stopped_at=None, wait_idle_error=None, session_records={}, handles=None, part0_case=None,
               close_deadline=None, close_deadline_unended=None)


set_paths(RESULTS, STAMP)
reset_state()

# ------------------------------------------------------------------ data (probe 14's)
# names in the case: the fork's build and probe 11; the units of part 2 (probe 14's part 5) are those of MANIFEST_SCHEMAS.md v0.9
REACTOR = "R-101 Reactor"  # probe 11's PFR, removed in part 2
BED1, MIXER, BED2 = "R-101 Bed 1", "R-101 Quench Mixer", "R-101 Bed 2"
BED1_OUT, BED2_IN = "R-101 Bed 1 Outlet", "R-101 Bed 2 Inlet"  # renderings fixed by probe 14 (schemas: "fixed when probe 14 builds the beds")
BED_TAGS = {BED1: "bed1", BED2: "bed2"}  # the beds in the labels of part 6's search points
HEATED, QUENCH, EFFLUENT = "Heated Feed", "Quench Gas", "Reactor Effluent"
CAT_RXN, CAT_SET = "HDA Catalytic", "HDA Catalytic Set"  # probe 14's catalytic reaction and set (the cs4 manifest takes these names)
OLD_RXN, OLD_SET = "HDA", "HDA Set"  # probe 11's thermal reaction and set: HDA Set is removed in part 2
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
# the six Arrhenius parameters, in write_law's order (probe 19's ARRHENIUS)
ARRHENIUS = ("ForwardFrequencyFactor", "ForwardActivationEnergy", "ForwardTemperatureExponent", "ReverseFrequencyFactor", "ReverseActivationEnergy",
             "ReverseTemperatureExponent")
# the catalytic law as part 2 records it and part 7 judges it against the law written (orch_decisions_a4_p16.md point 3):
# Basis, ReactionPhase, the stoichiometry, both orders and the six Arrhenius parameters
LAW_MEMBERS = ("Basis", "ReactionPhase", "ReactantStoichCoefValue", "ComponentForwardOrderValue", "ComponentReverseOrderValue") + ARRHENIUS
LAW_REL_TOL = 1e-9  # probe 14's param_ok: |read - written| <= 1e-9 x max(1, |written|)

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
COLUMN_CAP = 1000  # cf.MaximumIterations for part 2 (probe 19's step 2) and for the resize of part 4 (probe 13)
RECYCLE_CAP = 20  # part 2 (probe 19's step 2): both recycles' MaximumIterationsValue while the beds are built and first solved
ORACLE_COLUMN_CAP, ORACLE_RECYCLE_CAP = 10000, 100  # probe 11's caps (facts file section 18, part 1): written back at part 2's end, required by part 7's guard
# orch_decisions_a4_p16.md point 3: each bed's own toluene conversion must be above this after part 2 (run 1d read 1.9e-16
# over R-101; the module predicts about 0.62 for bed 1 at part 0's feed), a chosen threshold
BED_REACTS_MIN = 0.01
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
CPU_SOLVING = 0.5  # CPU s per s at or above which a stall is classified "solving" (probe 19's)
CPU_WAITING = 0.05  # CPU s per s below which a stall is classified as waiting
DIALOG_CLASS = "#32770"  # the window class of a Windows dialog box
# probe 19's law_comparison (part 2 compares HDA's law as read after the removal with the law as saved, for the record)
COMPARED = ("Basis", "ReactionPhase", "ReactantStoichCoefValue", "ComponentForwardOrderValue", "ComponentReverseOrderValue",
            "ForwardFrequencyFactor", "ForwardActivationEnergy", "ForwardTemperatureExponent", "ReverseFrequencyFactor",
            "ReverseActivationEnergy", "ReverseTemperatureExponent", "BasisUnits", "RateUnits", "BaseComponent")
COMPARED_EXACT = ("BasisUnits", "RateUnits", "BaseComponent")  # compared as exact values; the others as numbers
REL_TOL = 1e-9  # a read-back, and probe 19's law comparison, agree within this relative difference
# the probe-11 oracle as recorded (facts file sections 19 and 20): a copy is made only of this file
ORACLE11_SHA256 = "e53fc107678c3ff87753acf06b2b65ff5dd0d1a6f9244fba43337fb9245b2b60"


class Stop(Exception):
    """A step did not converge after its stated retries, or the case is not in the state the next step needs."""


class Unusable(Exception):
    """A closed-loop point of part 6 whose recycles do not both read Converged (1): it ends its search
    (orch_decisions_a4_p16.md point 4). Its argument is the point's label."""


# ------------------------------------------------------------------ harness (probe 19's, itself probe 14's; rec() with a lock)
def rec(step, **kw):
    """One JSON line per step in the log, and the same line (cut at 700 characters) on stdout (probe 19's), under a lock:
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
            "-2147023169")  # RPC_S_CALL_FAILED_DNE (probe 18's fix round 1; RPC_E_DISCONNECTED left out in its fix round 2: a live
# server can give it for one object it disconnected, a deleted set for example)


def note_gone(error):
    """Probe 19's: the first COM error that says the HYSYS process is gone records the monitor's label at that moment
    (APP["gone_at"]), which is the call that was pending when a deadline or the watchdog killed the process; the calls
    after it fail too, and would otherwise move the label on before the deadline raises."""
    if APP.get("gone_at") is None and any(code in str(error) for code in RPC_GONE):
        monitor = APP.get("monitor")
        APP["gone_at"] = monitor.label if monitor is not None else "before the monitor"


def is_com_error(error):
    """Probe 19's, for the catch-all of run(): pywin32's pywintypes.com_error, an error whose text carries one of the
    RPC_GONE codes, or an AttributeError whose text starts with "<unknown>." (pywin32's form for a member lookup that
    failed on a server that has gone: facts file section 19). Anything else is an error that is not a COM error (the
    catch-all also counts any error once the process is gone, and never the session's SessionError)."""
    try:
        import pywintypes

        if isinstance(error, pywintypes.com_error):
            return True
    except ImportError:
        pass
    if isinstance(error, AttributeError) and str(error).startswith("<unknown>."):
        return True
    return any(code in str(error) for code in RPC_GONE)


def safe(fn):
    """fn(), or {"error": text} (probe 19's, probe 14's): a failed COM call becomes a logged value, it is not hidden."""
    try:
        return fn()
    except Exception as error:
        note_gone(error)
        return {"error": err(error)}


def num(value):
    """A float, or None for the -32767 'unknown' sentinel, NaN and anything that is not a number (probe 19's, probe 14's).
    Its threshold takes any value at or below -32766 for the sentinel."""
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
    """A value that json can write as it is (probe 19's): anything else as its repr(), which on a COM object makes no
    COM call (str() would call its default member)."""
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
    """Write a member, then read it back (probe 19's, probe 14's)."""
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
    """Probe 14's: write through a temporary file named for this writer and os.replace it into place (atomic on one
    volume), under one lock, so that an interruption never leaves a truncated record and the watchdog's write cannot
    interleave. On Windows os.replace fails while another process holds the target open without delete sharing: it is
    tried for two seconds, and then the target is written in place, and that is logged; that fallback is not atomic (it
    truncates the file before writing it). The temporary file never stays behind."""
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


# ------------------------------------------------------------------ the oracles as files (probe 14's, for two files, with probe 19's re-reads)
def banner(text):
    line = "!" * 100 + f"\nPROBE 16: {text}\n" + "!" * 100
    print(line, flush=True)
    print(line, file=sys.stderr, flush=True)


ORACLE_REREADS = 5  # probe 19's (its fix round 1, M-e): an oracle that cannot be read is read again up to 5 times,
ORACLE_REREAD_S = 1.0  # 1 s apart, before it counts (a lock of a moment, by an antivirus or another reader, is not a change)


def hash_with_rereads(path):
    """Probe 19's re-read rule (oracle_after): the file's sha256, read again up to ORACLE_REREADS times ORACLE_REREAD_S
    apart while it cannot be read. (the sha256 or "unreadable: <error>", the number of reads)."""
    reads = 0
    while True:
        reads += 1
        try:
            return sha256_of(path), reads
        except OSError as error:
            now = f"unreadable: {err(error)}"
            if reads > ORACLE_REREADS:
                return now, reads
            time.sleep(ORACLE_REREAD_S)


def oracles_after(where):
    """Probe 14's two-file check with probe 19's re-reads: the probe-11 oracle's sha256 against the one taken at the
    start, and the new oracle's against the one taken after its save. A file that cannot be read is read again up to 5
    times, 1 s apart, and then counts as changed; a difference is logged, printed loudly on stdout and stderr, and makes
    the exit code 6. The record keeps the number of reads."""
    out = {"where": where}
    if APP["sha11_before"] is not None:
        APP["after_checked"] = True
        now, reads = hash_with_rereads(PATHS["oracle11"])
        APP["sha11_after"] = now
        changed = now != APP["sha11_before"]
        APP["oracle11_changed"] = APP["oracle11_changed"] or changed
        out["probe11"] = {"sha256_before": APP["sha11_before"], "sha256_after": now, "unchanged": not changed, "reads": reads}
        if changed:
            banner(f"THE PROBE-11 ORACLE CHANGED OR UNREADABLE: {PATHS['oracle11']}\n  sha256 before {APP['sha11_before']}\n  sha256 after  {now}")
    if APP["sha16"] is not None:
        now16, reads16 = hash_with_rereads(PATHS["oracle16"])
        changed16 = now16 != APP["sha16"]
        APP["oracle16_changed"] = APP["oracle16_changed"] or changed16
        out["probe16"] = {"sha256_at_save": APP["sha16"], "sha256_now": now16, "unchanged": not changed16, "reads": reads16}
        if changed16:
            banner(f"THE NEW ORACLE CHANGED OR UNREADABLE AFTER ITS SAVE: {PATHS['oracle16']}\n  sha256 at save {APP['sha16']}\n  sha256 now     {now16}")
    rec("oracles.after", **out)
    return APP["oracle11_changed"] or APP["oracle16_changed"]


def work_copy(source, sha, tag):
    """Probe 14's: a fresh copy of an oracle, results/probe16_work_<tag>_<stamp>.hsc, the only kind of file HYSYS is given."""
    path = os.path.join(RESULTS, f"{WORK_PREFIX}{tag}_{STAMP}.hsc")
    if os.path.exists(path):
        raise RuntimeError(f"the work copy {path} exists already")
    shutil.copyfile(source, path)
    same_copy = sha256_of(path) == sha
    APP["copies"].append({"tag": tag, "path": path, "source": os.path.basename(source), "sha256": sha, "identical_after_copy": same_copy})
    rec("copy", tag=tag, source=source, path=path, size=os.path.getsize(path), identical_to_source=same_copy)
    if not same_copy:
        raise RuntimeError(f"the work copy {path} is not identical to {source}")
    return path


def copies_after():
    """Probe 19's (probe 14's): the work copies against their sources' hashes at the end (no copy is ever saved: the new
    oracle is a SaveAs to a new file), so they should be identical; the list for the summary."""
    for c in APP["copies"]:
        try:
            c["identical_at_end"] = sha256_of(c["path"]) == c["sha256"]
        except OSError as error:
            c["identical_at_end"] = f"unreadable: {err(error)}"
    rec("copies.after", copies=[{"file": os.path.basename(c["path"]), "identical_at_end": c.get("identical_at_end")} for c in APP["copies"]])
    return [{"file": os.path.basename(c["path"]), "tag": c["tag"], "source": c["source"], "identical_after_copy": c["identical_after_copy"],
             "identical_at_end": c.get("identical_at_end")} for c in APP["copies"]]


def load_record():
    """Probe 14's: what this probe takes from probe11_cs4_oracle.json. A missing key raises, and the caller refuses to start."""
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
    """Probe 14's: probe 13's reading of T-101 at 25 stages (Peng-Robinson, V-103 at 3.0 bar), the row part 4 is set
    beside (run plan, part 4). An optional input: when the file or the row is missing, that is logged and the run goes on."""
    try:
        with open(PATHS["probe13_json"], encoding="utf-8") as handle:
            rows = json.load(handle)["part_B"]["rows"]
        row = next(r for r in rows if r.get("N") == STAGES and r.get("converged") is True)
        return {k: row.get(k) for k in PROBE13_KEYS}
    except (OSError, ValueError, KeyError, TypeError, StopIteration) as error:
        return {"error": f"{type(error).__name__}: {err(error)}"}


# ------------------------------------------------------------------ the reactor module's predictions (W10; probe 14's)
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


# ------------------------------------------------------------------ model helpers (probe 14's and probe 19's, as named)
def stream_state(s, comps):
    """Probe 14's: a stream's T, P, flow, vapour fraction and component flows (kgmole/h), each read in safe()."""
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
    """A stream state with its T, P, flow and every component flow known (probe 14's)."""
    flows = state.get("flows_kgmole_h") if isinstance(state, dict) else None
    return (isinstance(state, dict) and all(fl(state.get(k)) is not None for k in ("T_C", "P_kPa", "F_kgmole_h"))
            and isinstance(flows, dict) and all(fl(v) is not None for v in flows.values()))


def wait_idle(solver, timeout=None):
    """Probe 19's quiescence wait (probe 14's, amended): poll Solver.IsSolving until it reads False. The seconds waited;
    -1.0 on a timeout; None when IsSolving cannot be read (logged here, and kept for the release's stop). The default
    timeout outlasts the deadline (DEADLINE_S plus 60 s), so that a solver that stays busy after its call returned is
    ended by the deadline, not recorded as a return."""
    timeout = DEADLINE_S + 60.0 if timeout is None else timeout
    started = time.perf_counter()
    while time.perf_counter() - started < timeout:
        try:
            if not bool(solver.IsSolving):
                return round(time.perf_counter() - started, 3)
        except Exception as error:
            note_gone(error)
            APP["wait_idle_error"] = err(error)
            rec("wait_idle.error", error=err(error))
            return None
        time.sleep(0.1)
    return -1.0


def hold(case):
    """CanSolve = False, read back (probe 14's). The read-back, for the log."""
    case.Solver.CanSolve = False
    return safe(lambda: bool(case.Solver.CanSolve))


def resolve(case, label):
    """Probe 19's: release the solver and wait until it is idle; time the call and the wait (probe 14's). The result is
    logged here as soon as it is known, so that a deadline which ends the block around the call cannot lose it."""
    t = time.perf_counter()
    case.Solver.CanSolve = True
    call = time.perf_counter() - t
    idle = wait_idle(case.Solver)
    out = {"label": label, "call_s": round(call, 3), "idle_s": idle, "total_s": round(time.perf_counter() - t, 3)}
    out["can_solve"] = safe(lambda: bool(case.Solver.CanSolve))
    rec("release", **out)
    return out


def gone_text():
    return f"not made: the process went away (gone at {APP.get('gone_at')})"


def release_held(case, label):
    """The release that ends a block of writes made under the hold (harness-4 of the review of 2026-11-28, on probe 15's
    amendment): resolve(), made only while the process is there. Once a COM error has said that it is gone (a deadline's
    kill during a write), nothing is released and the release's record says so, with resolve()'s keys at None: a
    release on the dead server would raise at once and take the place of the error of the write that was pending. A
    release that raises is logged ("release.error") before its error goes on."""
    if not alive():
        out = {"label": label, "call_s": None, "idle_s": None, "total_s": None, "can_solve": None, "released": gone_text()}
        rec("release", **out)
        return out
    try:
        return resolve(case, label)
    except Exception as error:
        note_gone(error)
        rec("release.error", label=label, error=err(error))
        raise


def end_basis_change_held(bm, tag):
    """EndBasisChange at the end of part 0's writes inside a basis change (probe 14's form), made only while the process
    is there, as release_held makes its release; logged as it returns ("<tag>.end_basis_change")."""
    if not alive():
        rec(f"{tag}.end_basis_change", result=gone_text())
        return
    try:
        bm.EndBasisChange()
    except Exception as error:
        note_gone(error)
        rec(f"{tag}.end_basis_change", result=err(error))
        raise
    rec(f"{tag}.end_basis_change", result="ok")


def logged_write(tag, fn, **what):
    """One write made under the hold through a raw call (not safe() or try_assign: probe 14's form, whose error goes to
    the caller), logged as it returns (harness-4): "<tag>" with ``what`` and "ok", or with the error, which is noted
    (note_gone) and logged before it goes on, so that the release in the caller's finally (release_held) knows whether
    the process is there and the log keeps which call was pending."""
    try:
        fn()
    except Exception as error:
        note_gone(error)
        rec(tag, **what, result=err(error))
        raise
    rec(tag, **what, result="ok")


def open_work(session, path, label):
    """Probe 14's: HysysSession.open (the absolute path, then Activate). Only a work copy is ever opened, never an oracle."""
    oracles = {os.path.normcase(os.path.abspath(PATHS[k])) for k in ("oracle11", "oracle16")}
    if not os.path.basename(path).startswith(WORK_PREFIX) or os.path.normcase(os.path.abspath(path)) in oracles:
        raise RuntimeError(f"refusing to open {path}: it is not a {WORK_PREFIX} copy")
    started = time.perf_counter()
    case = session.open(path)
    rec("open", label=label, path=path, seconds=round(time.perf_counter() - started, 2))
    return case


def close_case(session, case, label):
    """Close(False): nothing is saved (probe 14's). Returns the result ("closed without saving", or the error); part 0's
    case is then no longer open (APP["part0_case"]), whatever the result, so that its close is never tried twice."""
    result = safe(lambda: (case.Close(False), "closed without saving")[1])
    if session is not None and session.case is case:
        session.case, session.held = None, False
    if APP.get("part0_case") is case:
        APP["part0_case"] = None
    rec("close", label=label, result=result)
    return result


def toluene(case, comps, name):
    i = comps.index("Toluene")
    v = num(case.Flowsheet.MaterialStreams.Item(name).ComponentMolarFlowValue[i])
    return None if v is None else v * 3600.0


def conversion(case, comps):
    """Probe 11's definition, unchanged (probe 14's): toluene converted over all toluene fed to the reactor (both feeds).
    With the two beds, Heated Feed enters bed 1, Quench Gas the mixer and Reactor Effluent leaves bed 2: the same streams."""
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
    products are unknown (probe 12), so the flag alone is not trusted (probe 13; probe 14's copy)."""
    S = fs.MaterialStreams
    return all(num(safe(lambda n=n: S.Item(n).MolarFlow.GetValue("kgmole/h"))) is not None for n in COLUMN_PRODUCTS)


def column_run(cf, solver, label):
    """cf.Run() with its timing, the flag and the active specs (probe 14's); probe 19's: logged here, as resolve() is."""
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
    """What E1 does after a release (probe 14's, from probe 11's column_point): cf.Run() only on a column that is not
    converged or whose products read unknown. None when nothing ran. Probe 19's: the reads that call for the run are
    logged before it."""
    fs = case.Flowsheet
    cf = fs.Operations.Item(COLUMN).ColumnFlowsheet
    before = {"converged": safe(lambda: bool(cf.CfsConverged)), "products_known": safe(lambda: products_known(fs))}
    if before["converged"] is True and before["products_known"] is True:
        return None
    rec("follow_up", label=label, **before)
    run = column_run(cf, case.Solver, f"cf.Run() after the release ({label})")
    run["after_release"] = before
    return run


def settle(case, label, passes=2, caps=None):
    """Probe 14's (probe 13's second release, up to two), not part of E1's sequence and logged as such: when T-101 stands
    converged with known products but a recycle that is not ignored does not read Converged (RecycleConvergence 1; 2 is
    Ignored), one more hold and release gives the flowsheet another pass. Probe 19's: each pass logged before its
    release, which may not return ("settle", "settle.hold"). Added (orch_decisions_a4_p16.md point 4; design-1 of the
    review of 2026-11-28): under part 2's caps (``caps``, {recycle: cap}) each pass is a release under the caps, so each
    pass records both recycles' IterationNumberValue against its cap ("at its cap"; iterations_at_caps), logged as soon
    as it is read ("settle.iterations"), so that a deadline in the next pass keeps it."""
    fs = case.Flowsheet
    cf = fs.Operations.Item(COLUMN).ColumnFlowsheet
    rows = []
    for k in range(passes):
        flags = recycle_flags(fs)
        if not (safe(lambda: bool(cf.CfsConverged)) is True and safe(lambda: products_known(fs)) is True and any(v not in (1, 2) for v in flags.values())):
            break
        rec("settle", label=f"{label}: release {k + 2}", recycles_before=flags)
        held = hold(case)
        rec("settle.hold", label=f"{label}: release {k + 2}", can_solve_held=held)
        row = resolve(case, f"{label}: release {k + 2}")
        row.update(can_solve_held=held, recycles_before=flags, recycles_after=recycle_flags(fs))
        if caps is not None:
            row["iterations_at_caps"] = iterations_at_caps(case, caps)
            rec("settle.iterations", label=f"{label}: release {k + 2}", iterations_at_caps=row["iterations_at_caps"])
        rows.append(row)
    return rows


def column_restart(case, label):
    """Part 2's stated retry (run plan; probe 14's): T-101 from its start-up specifications (reflux ratio, distillate
    rate, overhead vapour rate, whose goals probe 11 wrote in phase B), then on its three final specifications again
    (probe 11's sequence, phases B and C: IsActive per spec, then cf.Run()). Probe 19's: logged before each run."""
    cf = case.Flowsheet.Operations.Item(COLUMN).ColumnFlowsheet
    specs = cf.Specifications
    every = names(specs)
    out = {"goals": {n: safe(lambda n=n: plain(specs.Item(n).GoalValue)) for n in STARTUP_SPECS}}
    out["startup_active"] = {n: safe(lambda n=n: (setattr(specs.Item(n), "IsActive", n in STARTUP_SPECS), "ok")[1]) for n in every}
    rec("column_restart", label=f"{label}: start-up specifications", goals=out["goals"], active=out["startup_active"])
    out["startup"] = column_run(cf, case.Solver, f"{label}: start-up specifications")
    out["final_active"] = {n: safe(lambda n=n: (setattr(specs.Item(n), "IsActive", n in THREE_SPECS), "ok")[1]) for n in every}
    rec("column_restart", label=f"{label}: final specifications", active=out["final_active"])
    out["final"] = column_run(cf, case.Solver, f"{label}: final specifications")
    out["converged"] = out["final"]["converged"] is True and safe(lambda: products_known(case.Flowsheet)) is True
    return out


def loop_state(case, comps):
    """The state probe 14's after_release reads (taken out of it, unchanged): T-101's flag, its products known, both
    recycles' flags, the unknown streams, the conversion; converged when all of them are as the oracle needs."""
    fs = case.Flowsheet
    cf = fs.Operations.Item(COLUMN).ColumnFlowsheet
    state = {"column": safe(lambda: bool(cf.CfsConverged)), "products_known": safe(lambda: products_known(fs)), "recycles": recycle_flags(fs),
             "unknown": safe(lambda: unknown_streams(fs)), "conversion": safe(lambda: conversion(case, comps))}
    state["converged"] = state["column"] is True and state["products_known"] is True and all(v == 1 for v in state["recycles"].values()) and state["unknown"] == []
    return state


def after_release(case, comps, label, run_column=False, follow_up=True, caps=None):
    """Probe 14's: the common end of a step: T-101 (cf.Run() when asked, else only when needed, as E1 runs it; nothing
    when ``follow_up`` is False), the recycles given up to two more passes (settle; under part 2's caps, ``caps``, each
    pass records the recycles' iterations against them), the state read (loop_state)."""
    fs = case.Flowsheet
    cf = fs.Operations.Item(COLUMN).ColumnFlowsheet
    if run_column:
        run = column_run(cf, case.Solver, f"cf.Run() ({label})")
    else:
        run = column_follow_up(case, label) if follow_up else None
    passes = settle(case, label, caps=caps)
    return {"column_run": run, "extra_passes": passes, "state": loop_state(case, comps)}


def case_state(case, comps):
    """Probe 19's state(): the case in one compact structure: the package, T-101 (its flag, iterations, cap, trays, feed
    stages, products and active specs), the recycles (probe 14's recycle_state, their caps included), the unknown
    streams, the conversion, each read in safe()."""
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


def caps_read(case):
    """T-101's MaximumIterations and both recycles' MaximumIterationsValue as they read now, each in safe(): part 2's
    caps (the values before its writes, and its restore), part 7's record."""
    fs = case.Flowsheet
    out = {"T-101 MaximumIterations": safe(lambda: plain(fs.Operations.Item(COLUMN).ColumnFlowsheet.MaximumIterations))}
    for n in RCYS:
        out[f"{n} MaximumIterationsValue"] = safe(lambda n=n: plain(fs.Operations.Item(n).MaximumIterationsValue))
    return out


def iterations_at_caps(case, caps):
    """orch_decisions_a4_p16.md point 4: each recycle's IterationNumberValue against its cap (``caps``: {recycle: cap}),
    read in safe(); a recycle that reads its cap or more is "at its cap" (recorded, never judged)."""
    fs = case.Flowsheet
    out = {}
    for n in RCYS:
        it = safe(lambda n=n: plain(fs.Operations.Item(n).IterationNumberValue))
        cap = caps.get(n)
        out[n] = {"iterations": it, "cap": cap, "at_its_cap": fl(it) is not None and fl(cap) is not None and fl(it) >= fl(cap)}
    return out


def column_duty(cf, name):
    """Probe 11's read (probe 14's copy): the duty in cf.EnergyStreams first, then in cf.FeedStreams."""
    q = safe(lambda: num(cf.EnergyStreams.Item(name).HeatFlow.GetValue("kW")))
    return q if not isinstance(q, dict) else safe(lambda: num(cf.FeedStreams.Item(name).HeatFlow.GetValue("kW")))


def set_sensitivities(fs, value, max_iterations, log=None):
    """Probe 11's (probe 14's copy): all six sensitivities and the iteration cap of both recycles, each with its read-back.
    Added (harness-4): ``log`` receives one record per write as it returns (they are made under the hold)."""
    out = {}
    for name in RCYS:
        r = fs.Operations.Item(name)
        out[name] = {}
        for m, v in [(m, value) for m in SENS_MEMBERS] + [("MaximumIterationsValue", max_iterations)]:
            out[name][m] = try_assign(r, m, v)
            if log is not None:
                log({"recycle": name, "member": m, "value": v, **out[name][m]})
    return out


def sensitivity_setting(recycles):
    """'tightened' when all six sensitivities of both recycles read 1, 'default' when they all read 10 (probe 13; probe 14's copy)."""
    values = set()
    for r in recycles.values():
        sens = r.get("sensitivities") if isinstance(r, dict) else None
        if not isinstance(sens, dict):
            return None
        values.update(fl(v) for v in sens.values())
    return {frozenset({1.0}): "tightened", frozenset({10.0}): "default"}.get(frozenset(values))


def all_converged(column, recycles, unknown):
    """T-101 converged, both recycles Converged (RecycleConvergence 1) and no stream unknown (probe 13; probe 14's copy)."""
    return column is True and all(isinstance(r, dict) and r.get("convergence") == 1 for r in recycles.values()) and unknown == []


# ------------------------------------------------------------------ the kinetic reaction (probe 14's, from probe 10's add_kinetic)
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
    """A parameter read back: a plain double on V11 (probe 10; probe 14's). Probe 19's: a read that raised is noted as
    safe() notes it (note_gone)."""
    try:
        raw = getattr(obj, member)
    except Exception as error:
        note_gone(error)
        return {"error": err(error)}
    return {"plain": raw} if isinstance(raw, (bool, int, float, str)) else {"kind": type(raw).__name__, "Value": safe(lambda: float(raw.Value))}


def set_param(obj, member, value):
    """Direct assignment (a plain double on V11, probe 10; probe 14's), with its read-back. Probe 19's: a failed call is
    noted (note_gone)."""
    out = {"value": value}
    try:
        setattr(obj, member, value)
        out["assign"] = "ok"
    except Exception as error:
        note_gone(error)
        out["assign"] = err(error)
    out["readback"] = read_param(obj, member)
    return out


def param_ok(result, value, rel=LAW_REL_TOL):
    back = result.get("readback", {}).get("plain") if isinstance(result.get("readback"), dict) else None
    return result.get("assign") == "ok" and fl(back) is not None and abs(fl(back) - value) <= rel * max(1.0, abs(value))


def read_kinetic(rxn):
    """Probe 10's read of a kinetic reaction (probe 14's copy)."""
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


def silent(_entry):
    """The log of write_law and add_kinetic when no caller asked for one record per call."""


def write_law(rxn, law, log=silent):
    """Probe 14's: the law's basis, A (in the units the reaction then reports), E, beta and the reverse terms (A' = 0,
    E' = E, beta' = 0: probe 10, run 2, found that the reactor solves once E' is written), the phase last (probe 10:
    writing the reverse terms is reported to reset it). Returns the record and whether every write read back. Added:
    ``log`` receives one record per call as it returns (part 2 writes them as probe 19's recreate wrote its calls)."""
    spec = LAWS[law]
    out = {"law": law, "note": spec["note"]}
    # law "concentration": Basis 3 on a vapour-phase reaction that is solved, executed in P14 (facts file section 18;
    # Basis 3 is the default after activation, facts file section 12, and Basis 2 the verified write, P10)
    out["basis"] = {"value": spec["basis"], "member": spec["basis_member"], **try_assign(rxn, "Basis", spec["basis"])}
    log({"call": "write Basis", **out["basis"]})
    units = {"BasisUnits": safe(lambda: str(rxn.BasisUnits)), "RateUnits": safe(lambda: str(rxn.RateUnits))}
    out["units_reported"] = units
    log({"call": "read BasisUnits and RateUnits", "result": units})
    a_ru, out["A_conversion"] = convert_a(spec["A"], sum(FWD), units["BasisUnits"], units["RateUnits"], law)
    good = ok(out["basis"]) and fl(out["basis"]["readback"]) == float(spec["basis"]) and a_ru is not None
    if a_ru is None:  # A cannot be written in units the probe does not understand: nothing more is written
        return out, False
    writes = (("ForwardFrequencyFactor", a_ru), ("ForwardActivationEnergy", E_KJ), ("ForwardTemperatureExponent", spec["beta"]),
              ("ReverseFrequencyFactor", 0.0), ("ReverseActivationEnergy", E_KJ), ("ReverseTemperatureExponent", 0.0))
    for member, value in writes:
        # law "partial_pressure": ForwardTemperatureExponent -1.5, executed in P14 (facts file section 18)
        out[member] = set_param(rxn, member, value)
        log({"call": f"write {member}", **out[member]})
        good = good and param_ok(out[member], value)
    out["phase"] = {"value": VAPOUR, **try_assign(rxn, "ReactionPhase", VAPOUR)}
    log({"call": "write ReactionPhase", **out["phase"]})
    good = good and ok(out["phase"]) and fl(out["phase"]["readback"]) == float(VAPOUR)
    return out, good


def add_kinetic(rpm, rset, law, log=silent):
    """Probe 14's (probe 10's order): reactants, stoichiometry and orders; activation in the set; the orders read again
    (and written again if the activation changed them); then the law (write_law). Added: ``log`` receives one record per
    call as it returns. Reactions.Add and Reactants.Add raise as they did in probe 14 (their error goes to the caller)."""
    out = {"name": CAT_RXN, "set": safe(lambda: str(rset.name))}
    rxn = rpm.Reactions.Add(CAT_RXN, "kineticrxn")
    log({"call": "Reactions.Add", "argument": [CAT_RXN, "kineticrxn"], "result": "ok"})
    for comp in REACTANTS:
        rxn.Reactants.Add(comp)
        log({"call": "Reactants.Add", "argument": comp, "result": "ok"})
    out["stoich"] = try_assign(rxn, "ReactantStoichCoefValue", STOICH)
    log({"call": "write ReactantStoichCoefValue", **out["stoich"]})
    out["fwd"] = try_assign(rxn, "ComponentForwardOrderValue", FWD)
    log({"call": "write ComponentForwardOrderValue", **out["fwd"]})
    out["rev"] = try_assign(rxn, "ComponentReverseOrderValue", REV)
    log({"call": "write ComponentReverseOrderValue", **out["rev"]})
    out["activated"] = safe(lambda: (rset.ActiveReactions.Add(CAT_RXN), "ok")[1])
    log({"call": "ActiveReactions.Add", "argument": CAT_RXN, "result": out["activated"]})
    after = read_kinetic(rxn)
    out["defaults_after_activation"] = after
    log({"call": "read the reaction after its activation", "result": after})
    for key, member, value in (("fwd_again", "ComponentForwardOrderValue", FWD), ("rev_again", "ComponentReverseOrderValue", REV)):
        back = after.get(member)
        if not (isinstance(back, list) and len(back) == len(value) and all(abs(a - b) < 1e-12 for a, b in zip(back, value))):
            out[key] = try_assign(rxn, member, value)
            log({"call": f"write {member} again", **out[key]})
    out["law"], out["law_ok"] = write_law(rxn, law, log=log)
    orders, vectors_ok = {}, True
    for key, member, value in (("stoich", "ReactantStoichCoefValue", STOICH), ("fwd", "ComponentForwardOrderValue", FWD), ("rev", "ComponentReverseOrderValue", REV)):
        orders[key] = safe(lambda member=member: [float(x) for x in getattr(rxn, member)])
        vectors_ok = vectors_ok and isinstance(orders[key], list) and len(orders[key]) == len(value) and all(abs(a - b) < 1e-12 for a, b in zip(orders[key], value))
    out["vectors_read_back"] = orders
    log({"call": "read the vectors", "result": orders})
    # the reaction's build (stoichiometry, orders, activation) apart from its law (basis, A, E, beta, the reverse terms,
    # the phase): part 0 tries the other basis only when the law alone failed
    out["build_ok"] = vectors_ok and ok(out["activated"])
    out["all_writes_read_back"] = out["build_ok"] and out["law_ok"]
    return rxn, out


def law_written(kinetic):
    """The catalytic law as add_kinetic and write_law wrote it (their record): Basis, ReactionPhase, the stoichiometry,
    both orders and the six Arrhenius parameters (A in the units the reaction reported). A value that was not written is
    None."""
    law = (kinetic or {}).get("law") or {}
    out = {"Basis": (law.get("basis") or {}).get("value"), "ReactionPhase": (law.get("phase") or {}).get("value"),
           "ReactantStoichCoefValue": list(STOICH), "ComponentForwardOrderValue": list(FWD), "ComponentReverseOrderValue": list(REV)}
    for m in ARRHENIUS:
        out[m] = (law.get(m) or {}).get("value")
    return out


def close_to(back, value, rel=LAW_REL_TOL):
    """Probe 14's param_ok rule on one number: |back - value| <= rel x max(1, |value|)."""
    return abs(back - value) <= rel * max(1.0, abs(value))


def law_against_written(read, written):
    """The catalytic law as read (read_kinetic's result, or the error of a read that raised as a whole) against the law
    written (law_written), member by member over LAW_MEMBERS, by probe 14's param_ok rule (orch_decisions_a4_p16.md point
    3; vectors element by element). A member whose read RETURNED goes to "differs" when it is not the number written:
    another number, the -32767 sentinel or no number at all (session A4's decision on choice 4 of the writer's report,
    for Haochen's confirmation: probe 14's param_ok and vector_ok fail on the sentinel, so it is a read that returns and
    differs, as runs 1c and 1d read HDA's stoichiometry after EndBasisChange). Only a member whose read RAISED (E_FAIL,
    as the Arrhenius parameters did there) goes to "unread", recorded and never taken for a law other than the one
    written. "same" is True when every member reads as written."""
    whole = not isinstance(read, dict) or "error" in read
    differs, unread, agrees = [], [], []
    for m in LAW_MEMBERS:
        raw = read if whole else read.get(m)
        got, want = numbers(raw), written.get(m)
        if want is None:
            unread.append({"member": m, "read": raw, "why": "no value was written"})
        elif raised(raw):
            unread.append({"member": m, "read": raw, "why": "the read raised"})
        elif got is None:
            differs.append({"member": m, "read": raw, "written": list(want) if isinstance(want, (list, tuple)) else want,
                            "why": "the read returned no number (the -32767 sentinel, or not a number)"})
        elif isinstance(want, (list, tuple)):
            if isinstance(got, list) and len(got) == len(want) and all(close_to(a, float(b)) for a, b in zip(got, want)):
                agrees.append(m)
            else:
                differs.append({"member": m, "read": got, "written": list(want)})
        elif not isinstance(got, list) and close_to(got, float(want)):
            agrees.append(m)
        else:
            differs.append({"member": m, "read": got, "written": want})
    return {"same": not differs and not unread, "differs": differs, "unread": unread, "agrees": agrees}


# ------------------------------------------------------------------ geometry and reads of a bed (probe 14's)
def bed_volume(length):
    return math.pi / 4.0 * D_BED**2 * length


def bed_length(volume):
    return volume / (math.pi / 4.0 * D_BED**2)


def bed_geometry(op, volume, log=silent):
    """Probe 10's PFR sizing (probe 14's): the tube length at the fixed diameter (decision A2), the diameter, one tube, a
    pressure drop the user specifies (type 0) of 50 kPa. FIRST EXECUTION on the beds of R-101: TubeLengthValue. The second
    value says whether every write returned. Added (harness-4): ``log`` receives the defaults read and then one record
    per write as it returns (the writes are made under the hold)."""
    out = {"defaults": {m: safe(lambda m=m: plain(getattr(op, m))) for m in PFR_SETTINGS}}
    log({"read": "defaults", "result": out["defaults"]})
    length = bed_length(volume)

    def write(member, value):
        out[member] = try_assign(op, member, value)
        log({"member": member, "value": value, **out[member]})  # try_assign's "write" (its result) and "readback" beside them

    write("TubeLengthValue", length)
    write("TubeDiameterValue", D_BED)
    # FIRST EXECUTION (only when a new PFR's default differs: it never did in P10 or P14): NumberOfTubes = 1 and
    # PressureDropType = 0 (the registry holds only their gets, P10's defaults)
    if num(out["defaults"].get("NumberOfTubes")) != 1.0:
        write("NumberOfTubes", 1.0)
    if out["defaults"].get("PressureDropType") != 0:
        write("PressureDropType", 0)
    write("PressureDropValue", DP_BED)
    out["L_written"], out["V_asked_m3"] = length, volume
    good = all(ok(out[k]) for k in ("TubeLengthValue", "TubeDiameterValue", "PressureDropValue")) and all(ok(out[k]) for k in ("NumberOfTubes", "PressureDropType") if k in out)
    return out, good


def bed_reading(fs, comps, name):
    """Probe 14's: one bed as it reads: geometry, settings, set, connections (AttachedFeeds and AttachedProducts, which
    probe 10 read on its PFR and the fork's builds read on every unit, docs/HYSYS_COM_FACTS.md section 2; the product
    through Product, verified, P10), inlet and outlet. The bed is looked up afresh (Operations.Item) at each read."""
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
    """Probe 14's: the quench mixer's links (AttachedFeeds, AttachedProducts: docs/HYSYS_COM_FACTS.md section 2), its
    Product and its outlet."""
    op = fs.Operations.Item(MIXER)
    return {"attached_feeds": safe(lambda: names(op.AttachedFeeds)), "attached_products": safe(lambda: names(op.AttachedProducts)),
            "product": safe(lambda: str(op.Product.name)),  # UNVERIFIED MEMBER (read): the mixer's Product, logged only (its links are judged by AttachedFeeds and AttachedProducts)
            "outlet": safe(lambda: stream_state(fs.MaterialStreams.Item(BED2_IN), comps))}


def exit_temperature(case, name):
    return num(case.Flowsheet.MaterialStreams.Item({BED1: BED1_OUT, BED2: EFFLUENT}[name]).Temperature.GetValue("C"))


def bed_set_fresh(case, name):
    """Probe 19's r101_fresh, for a bed (orch_decisions_a4_p16.md point 3): its set through a fresh handle, its three calls
    apart, each in safe(): the lookup case.Flowsheet.Operations.Item(name), its ReactionSet, that object's name. Each is
    "ok" (for the name, what it read) or the error of the call that raised; a call not made because one before it raised
    is None. FIRST EXECUTION after a release, on the new beds."""
    out = {"lookup": None, "set": None, "name": None}
    op = safe(lambda: case.Flowsheet.Operations.Item(name))
    out["lookup"] = op if isinstance(op, dict) else "ok"
    if out["lookup"] != "ok":
        return out
    rset = safe(lambda: op.ReactionSet)
    out["set"] = rset if isinstance(rset, dict) else "ok"
    if out["set"] == "ok":
        out["name"] = safe(lambda: str(rset.name))
    return out


def set_read(fresh):
    """Probe 19's r101_read: what a fresh read gave, the name, or the error of the first of its calls that raised."""
    for call in ("lookup", "set"):
        if fresh.get(call) != "ok":
            return fresh.get(call)
    return fresh.get("name")


# ------------------------------------------------------------------ snapshot, effects, comparisons (probe 14's)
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
    the package (probe 11's snapshot, extended by probe 14)."""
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


# the parts whose snapshots the effects are taken between: part 1, the case as saved; parts 2, 3 and 4, the changes of
# the basis; part 7, the oracle. Part 6's snapshot is the search's end, not a change of its own: part 7's effect, the beds
# sized to 655 C, is taken on the part before part 6 (probe 14: part 7 on part 4)
EFFECT_CHAIN = ("1", "2", "3", "4", "7")
EFFECT_NAMES = {"2": "SRK and the two beds at their predicted volumes", "3": "V-103 at 2.8 bar", "4": f"T-101 at {STAGES} stages", "7": "the beds sized to 655 C"}


def previous_snapshot(summary, part):
    """The snapshot the effect of ``part`` is taken on: that of the last part run before it (summary["parts_run"], the
    order actually run) among the parts of EFFECT_CHAIN that kept one. (that part, its snapshot), or (None, None)."""
    run = summary.get("parts_run") or []
    before = run[:run.index(part)] if part in run else list(run)
    for k in reversed(before):
        snap = (summary.get(f"part_{k}") or {}).get("snapshot")
        if k in EFFECT_CHAIN and isinstance(snap, dict):
            return k, snap
    return None, None


def effect_on_previous(summary, part, snap):
    """The effect of ``part``'s change: its snapshot against previous_snapshot's, with the part it is taken on and the
    effect's name (orch_decisions_a4_p16.md point 5: "<what> (part <part> on part <the one before>)")."""
    on, prev = previous_snapshot(summary, part)
    return {"effect": None if prev is None else effect(prev, snap), "effect_on_part": on,
            "effect_name": f"{EFFECT_NAMES.get(part, f'part {part}')} (part {part} on part {on})"}


def compare_turton(snap, record):
    """Probe 11's comparison with Turton's Tables 1.5 and 1.7, with Turton's values as probe 11 recorded them (probe 14's)."""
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
    """The new oracle against the probe-11 oracle: every number both read (probe 14's)."""
    old = record["snapshot"]
    return {"note": "the probe-11 oracle (W12's basis: one thermal PFR at 198.85 m3, Peng-Robinson, V-103 at 3.0 bar, 42 stages) against this oracle",
            "readings": effect(old, snap), "V_m3": [old["reactor"].get("V_m3"), snap["reactor"].get("V_total_m3")]}


# ------------------------------------------------------------------ the monitor (probe 19's; no COM)
class WinSampler:
    """Probe 19's: what the monitor reads about a process, through Win32 calls (ctypes); it never calls HYSYS. A failed
    read raises, and the monitor logs it as an error value."""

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
        (SMTO_ABORTIFHUNG | SMTO_BLOCK, 500 ms), which a thread in a modal loop answers and a hung one does not block."""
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
        budget_left = [self.SENDS_PER_SAMPLE]

        def text(h, wanted):
            fallback = wanted and budget_left[0] > 0
            t, how = self._text(h, fallback=fallback)
            if fallback and how != "GetWindowTextW":
                budget_left[0] -= 1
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
    """Probe 19's: a thread that samples the session's own process every MONITOR_S seconds and writes a "monitor"
    record; it never calls HYSYS. ``label`` names what the main thread is doing, ``since`` when that began; the
    baseline's window handles are passed to the sampler as known, so that a new window's children are read."""

    def __init__(self, sampler, pid, interval):
        self.sampler, self.pid, self.interval = sampler, pid, interval
        self.samples = []
        self.label, self.since = "start", time.time()
        self.known = None  # the baseline's window handles, once a baseline has been sampled
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, name="probe16-monitor", daemon=True)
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
    """Probe 19's rule for a stall (module docstring), from the samples taken while ``label`` ran."""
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


# ------------------------------------------------------------------ the blocks, their outcomes and the stops (probe 19's)
PART_KEYS = tuple(str(k) for k in range(10))  # the parts of the summary (part 5: "merged into part 2")
# the labels that need an outcome when reached (all fixed labels; the numbered labels of part 6's search points, part 8's
# moves and part 9's points get one only from a deadline or a stop). Option (b) of part 2 (ONE_BASIS_CHANGE False) adds
# 2.end_basis_change_1 and 2.start_basis_change_2 and ends with 2.end_basis_change_2 in place of 2.end_basis_change
CLASSIFIED = ("0.case", "0.basis", "0.flowsheet", "0.solve.concentration", "0.rewrite", "0.solve.partial_pressure", "0.save", "0.close", "1.open",
              "2.caps", "2.baseline_release", "2.follow_up", "2.after", "2.before", "2.hold", "2.start_basis_change", "2.remove", "2.switch",
              "2.end_basis_change_1", "2.start_basis_change_2", "2.catalytic_set", "2.associate", "2.end_basis_change", "2.end_basis_change_2",
              "2.after_reads", "2.remove_r101", "2.beds", "2.release", "2.reads_after_release", "2.after_release", "2.retry", "2.after_retry",
              "2.reads_after_sequence", "2.caps_restored", "2.snapshot", "2.verdict",
              "3.v103", "3.after", "3.snapshot", "4.cap", "4.resize", "4.feed", "4.feed_again", "4.after", "4.cap_restore", "4.snapshot",
              "6.ignore", "6.respecify", "6.after", "6.snapshot", "7.sensitivities", "7.snapshot", "7.law", "7.inventory", "7.save", "7.close", "7.record",
              "8.copy_open", "8.reopened", "8.sensitivities", "9.cap", "9.cap_restore", "close")
SRK_RELEASE = "2.release"  # part 2's first release on SRK, which the monitor's summary classifies apart (probe 19's 3.release)
PRE_RELEASE_WINDOWS = "2.pre_release_windows"  # the window sample before it (probe 19's 3.pre_release_windows): no CPU verdict


def label(name):
    """Probe 19's: the name of what the main thread does now, for the monitor and the record of labels reached."""
    APP["labels"].append(name)
    if APP["monitor"] is not None:
        APP["monitor"].set(name)


def outcome(summary, step, status, **detail):
    """Probe 19's: the outcome of one block, in the summary and the log as soon as it is known."""
    summary["outcomes"][step] = {"status": status, **detail}
    rec("outcome", of=step, status=status, **detail)


def new_windows(windows):
    """Probe 19's: the windows of a sample that are new since the baseline (or that were hidden in it and now read
    visible), each with its class, title, visibility and child texts (the form of main's deadline outcome)."""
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
    """Probe 19's: one monitor sample (Win32 only, no COM) when the monitor runs and the process is alive, and the
    windows in it that are new since the baseline; None when no sample is taken; a window read that failed is returned
    as failed (an error dict), never as no new windows."""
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
    """Probe 19's: after a stop's outcome is written, one monitor sample, recorded ("stop.windows") and merged into that
    outcome in the summary: the windows new since the baseline, with their texts (or the failed read)."""
    shown = windows_now()
    if shown is not None:
        rec("stop.windows", of=step, new_windows=shown)
        if step in summary["outcomes"]:
            summary["outcomes"][step]["new_windows"] = shown
    return shown


def stop(summary, out, step, status, **detail):
    """Probe 19's: a block whose outcome is not the one the next block needs: the outcome first, then one monitor sample
    (the windows new since the baseline go into the record "stop.windows" and into that outcome), then the stop (exit 7).
    When a COM error has said that the process is gone (and no deadline acted), the outcome says so; the monitor's
    summary classifies the block that stopped."""
    out["status"] = "failed"
    if not alive():
        status = f"the process went away ({status})"
    APP["stopped_at"] = step
    outcome(summary, step, status, **detail)
    stop_windows(summary, step)
    raise Stop(f"{step}: {status}")


def alive():
    """Probe 19's: no COM error has yet said that the session's process is gone (note_gone): the next label may be set."""
    return APP.get("gone_at") is None


def end_if_gone(summary, refused=None):
    """Probe 19's: once a COM error has said that the process is gone with no deadline acting (a crash), every reached
    block that needs an outcome and has none gets "the process went away (gone at <gone_at>)" (adapted: the block that
    was pending when it went, a numbered one too), the started part is marked failed, and the run ends as a stop (exit
    7; exit 1 after the save (after_save_error), probe 14's rule as the approved exit codes give it), every reached
    block classified. ``refused`` names a block that was not entered for it (its outcome says so). Nothing is done while
    the process is there."""
    if alive():
        return
    gone = APP.get("gone_at")
    status = f"the process went away (gone at {gone})"
    for s in dict.fromkeys(APP["labels"]):
        if (s in CLASSIFIED or s == gone) and s not in summary["outcomes"]:
            outcome(summary, s, status, gone_at=gone)
    for k in PART_KEYS:
        if summary[f"part_{k}"].get("status") == "started":
            summary[f"part_{k}"]["status"] = "failed"
    if refused is not None:
        outcome(summary, refused, status, gone_at=gone, entered=False)
    APP["stopped_at"] = gone
    raise Stop(f"{gone}: {status}" + (f"; {refused} not entered" if refused is not None else ""))


def session_value(session, name, default, positive=True):
    """One of the session's own time limits (``name``), else ``default``: a number, positive (or, for a wait that may be
    0, not negative)."""
    value = getattr(session, name, None)
    if isinstance(value, (int, float)) and not isinstance(value, bool) and (value > 0 if positive else value >= 0):
        return float(value)
    return default


def quit_bound(session):
    """HysysSession.quit's worst case (sketch2sim/optim/hysys/session.py, _end_own_process): Quit under its watchdog of
    quit_wait_s, then up to quit_wait_s more for the process to leave after a Quit that returned, then a kill and up to
    kill_wait_s for the process to stop: 2 x quit_wait_s + kill_wait_s (210 s with the session's defaults, 90 and 30 s);
    the session's own values, else QUIT_MARGIN_S and KILL_WAIT_S. The poll that ends each wait (poll_s) is not counted."""
    return 2.0 * session_value(session, "quit_wait_s", QUIT_MARGIN_S) + session_value(session, "kill_wait_s", KILL_WAIT_S, positive=False)


def end_margin(session):
    """The time budget's end margin (harness-1 of the review of 2026-11-28; session A4's decision, for Haochen's
    confirmation, in the intent of orch_decisions_a4_p16.md point 8, whose margin was the session's quit_wait_s alone):
    what the run's end can take after any block, the final close's deadline (CALL_DEADLINE_S; one case is open at a
    time) and the session's worst-case quit (quit_bound). (the margin, its parts)."""
    close_s, quit_s = CALL_DEADLINE_S, quit_bound(session)
    return close_s + quit_s, {"close_s": close_s, "quit_s": quit_s}


def budget(session, name, needed):
    """orch_decisions_a4_p16.md point 8, the time budget, with session A4's end margin: a block (``name``, with ``needed``
    seconds: its deadline, or for part 7's save the save, the close and the hash together) is entered only when the time
    since the watchdog's start, ``needed`` and the end margin (end_margin: the final close's deadline and the session's
    worst-case quit) stay under WATCHDOG_SECONDS; otherwise the block gets the outcome "time budget" (entered False,
    with the seconds), one window sample, and the run stops (exit 7). The watchdog's kill (exit 3) is then never what
    ends a block that would not fit, nor the close and the quit after it. The final close is never budgeted (call_block)."""
    since = APP.get("watchdog_started") or T0
    elapsed = time.time() - since
    margin, parts = end_margin(session)
    if elapsed + needed + margin < WATCHDOG_SECONDS:
        return
    summary = APP["summary"]
    detail = {"elapsed_s": round(elapsed, 1), "needed_s": needed, "end_margin_s": margin, **parts, "watchdog_s": WATCHDOG_SECONDS, "entered": False}
    rec("time_budget", block=name, **detail)
    for k in PART_KEYS:
        if summary[f"part_{k}"].get("status") == "started":
            summary[f"part_{k}"]["status"] = "failed"
    APP["stopped_at"] = name
    outcome(summary, name, "time budget", **detail)
    stop_windows(summary, name)
    raise Stop(f"{name}: time budget: {elapsed:.0f} s used, {needed:.0f} s for the block and {margin:.0f} s for the close and Quit reach the "
               f"watchdog's {WATCHDOG_SECONDS} s")


def call_block(session, name, seconds=None):
    """Probe 19's: the deadline block of one labelled step (CALL_DEADLINE_S unless given), its deadline noted for the
    classification. No block is entered once a COM error has said that the process is gone (end_if_gone: the reached
    blocks without an outcome, and the one not entered, get "the process went away (gone at ...)"; the close is still
    attempted). Added (orch_decisions_a4_p16.md point 8): the time budget, checked before every block but the final
    close, which is always attempted under its own deadline (harness-1: the end margin of every earlier block keeps the
    time for it)."""
    seconds = CALL_DEADLINE_S if seconds is None else seconds
    if name != "close":
        end_if_gone(APP["summary"], refused=name)
        budget(session, name, seconds)
    APP["step_deadlines"][name] = seconds
    label(name)
    return session.deadline(seconds)


def begin(summary, k):
    """A part begins: its status "started", and its key added to the order actually run (summary["parts_run"])."""
    out = summary[f"part_{k}"]
    out["status"] = "started"
    summary["parts_run"].append(k)
    rec("part", part=k, what=out.get("what"))
    return out


# ------------------------------------------------------------------ probe 19's helpers for part 2
def returning(fn):
    """Probe 19's: a call in safe() whose return value is kept (the facts do not record what these members return):
    ("ok", the value as json can write it), or (the error dict, None)."""
    try:
        value = fn()
    except Exception as error:
        note_gone(error)
        return {"error": err(error)}, None
    return "ok", plain(value)


def remove_set(pkg, name):
    """Probe 19's (probe 17's; run plan 2.3, condition 6): Remove(name) on the package's current reaction sets; only when
    that raises, with the process there and the set still listed by Names, Remove(its position in Names). The tries,
    for the caller's record; a try that returned keeps Remove's return value ("returned"). Each try logged as soon as it
    is known. FIRST EXECUTION: the form by position (no probe has made it; runs 1b to 1d removed by name: the registry's
    fluid_package.ReactionPackage.ReactionSets.Remove.call (P17, P18) and facts file section 22 (P19))."""
    tries = []

    def logged(entry):
        tries.append(entry)
        rec("2.remove.try", **entry)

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
            value = pkg.ReactionPackage.ReactionSets.Remove(position)  # FIRST EXECUTION: Remove by position
            logged({"form": "position", "argument": position, "result": "ok", "returned": plain(value)})
        except Exception as error:
            note_gone(error)
            logged({"form": "position", "argument": position, "result": err(error)})
    else:
        logged({"form": "position", "argument": None, "result": f"not tried: Names read {listed!r}"})
    return tries


def count_reads(pkg, rpm):
    """Probe 19's: the Count of the package's and of the case's reaction sets (reads only, in safe()): they tell an empty
    list from a Names that returned nothing."""
    return {"package_sets_count": safe(lambda: plain(pkg.ReactionPackage.ReactionSets.Count)), "case_sets_count": safe(lambda: plain(rpm.ReactionSets.Count))}


def numbers(value):
    """Probe 19's: a value read back (plain), or one member of read_kinetic's result, as a float or a list of floats;
    None for a read that raised, the -32767 sentinel or anything that is not a number."""
    if isinstance(value, dict):  # read_param's {"plain": x} or {"kind": ..., "Value": x}; an error dict gives None
        value = value["plain"] if "plain" in value else value.get("Value")
    if isinstance(value, (list, tuple)):
        out = [fl(v) for v in value]
        return None if any(v is None for v in out) else out
    return fl(value)


def same(a, b):
    """Probe 19's: two floats, or two lists of floats of one length, equal within REL_TOL (relative); None is never equal."""
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    if a is None or b is None or isinstance(a, list) or isinstance(b, list):
        return False
    return math.isclose(a, b, rel_tol=REL_TOL, abs_tol=0.0)


def raised(value):
    """Probe 19's: a read that raised: an error dict (safe()'s or read_param's), or None (not read)."""
    return value is None or (isinstance(value, dict) and "error" in value)


def law_comparison(now, original):
    """Probe 19's: a law as read now against a law read before (part 2: HDA's, as read in 2.before), on COMPARED (numbers
    within REL_TOL; COMPARED_EXACT as exact values), recorded and never a stop. Returns (matches_original, the status's
    tail): matches_original is True, or the list of the members that differ, each with both reads (a member whose
    original read raised is marked "original_unreadable"), or, when the original law could not be read at all,
    {"unreadable": "the original law", ...}."""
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


def package_reads(pkg, r101):
    """Probe 19's (probe 14's part-2 reads), through the handles taken before the hold, each in safe()."""
    return {"package": safe(lambda: str(pkg.PropertyPackageName)), "components": safe(lambda: names(pkg.Components)),
            "package_sets": safe(lambda: names(pkg.ReactionPackage.ReactionSets)), "R-101_set": safe(lambda: str(r101.ReactionSet.name))}


def release_guarded(case, label_text):
    """Probe 19's (probe 17's resolve(), amended): the put in a try, its error kept in the record of the release ("put");
    the wait for IsSolving only after a put that returned, its error ("wait_error") when it ended in one. Logged here as
    soon as it is known; the caller judges the put and the wait."""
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


def take_baseline(name):
    """Probe 19's window baseline (step 1 and 3.baseline_windows): one monitor sample under ``name``; when its window read
    worked, the baseline for the classification, the stops' windows and the deadline's outcome (a failed read keeps the
    baseline before it)."""
    monitor = APP["monitor"]
    if monitor is None:
        return None
    label(name)
    base = monitor.sample()["windows"]
    if isinstance(base, list):
        APP["baseline_windows"] = base
        monitor.known = {w.get("hwnd") for w in base}
    return base


def passes_through(error):
    """A stop, or the session's SessionError (SessionTimeout, a deadline, among them): never recorded as a part's own
    failure where an error is (part 0's rewrite and save, read_inventory's read), always on to run() and main(). Parts 8
    and 9 sort their errors in after_save_error, which takes end_if_gone's stop too."""
    from sketch2sim.optim.hysys import SessionError

    return isinstance(error, (Stop, SessionError))


# ------------------------------------------------------------------ part 0: the catalytic law in a standalone PFR (probe 14's)
def add_case(app, name):
    """SimulationCases.Add, retried (probe 10: right after DispatchEx it can refuse for a while; probe 14's). Not retried
    once a COM error has said that the process is gone."""
    for attempt in range(12):
        try:
            return app.SimulationCases.Add(name)
        except Exception as error:
            note_gone(error)
            rec("SimulationCases.Add", attempt=attempt, error=err(error))
            if not alive():
                raise
            time.sleep(5)
    raise RuntimeError("SimulationCases.Add failed 12 times")


def molar_density_Z(s):
    """Probe 14's: MolarDensity of a stream (read in P14, facts file section 18); Z = P / (rho R T), the factor by which
    HYSYS's concentration basis on SRK differs from the module's ideal gas (part 0's check of that basis uses it). A read
    that fails, or a Z outside Z_WINDOW, is not used (Z None) and says which ("read": False, or "Z_read" outside the window)."""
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
    """Probe 14's: one solve of part 0's PFR on one basis, judged against the module. AMENDMENT (review of 2026-11-27): on
    SRK the concentration basis takes the package's vapour density, so it is judged against the module with A x
    Zbar^-1.5 as well as at Z = 1, and passes on either (a units error is a factor of R^1.5 = 24 or more, and fails
    both); the partial-pressure basis does not depend on Z and is judged against the module as it is."""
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


def save_case(case, path, label):
    """Probe 14's: SaveAs with the solver free, the file awaited (probe 11's save, without its fallback to SaveCopyAs and
    without removing an existing file: a file at the path is refused). Probe 19's: a failed SaveAs is noted (note_gone)."""
    if os.path.exists(path):
        raise RuntimeError(f"refusing to save over {path}")
    case.Solver.CanSolve = True
    idle = wait_idle(case.Solver)
    out = {"path": path, "idle_s": idle}
    try:
        case.SaveAs(path)
        out["SaveAs"] = "returned"
    except Exception as error:
        note_gone(error)
        out["SaveAs"] = err(error)
    t = time.time()
    while time.time() - t < 10 and not os.path.exists(path):
        time.sleep(0.25)
    out["size"] = os.path.getsize(path) if os.path.exists(path) else None
    rec(label, **out)
    if out["size"] is None:
        raise RuntimeError(f"SaveAs wrote no file at {path}")
    return out


def part0(session, record, prediction, summary):
    """The catalytic law in a standalone PFR first (run plan, part 0; probe 14's part 0, its blocks under deadlines).
    Both bases are solved and recorded; returns the law the oracle takes (the concentration basis if it passed, else the
    partial-pressure basis if that passed); a stop if neither did. Blocks: 0.case, 0.basis, 0.flowsheet,
    0.solve.concentration, 0.rewrite, 0.solve.partial_pressure, 0.save, 0.close. Probe 14's rule stands: an error in the
    rewrite or its solve is recorded as that try's failure (a stop, a deadline and the session's error go on), and a
    failed save of part 0's case is logged and does not end the run. After a stop the case is left to run()'s close."""
    out = begin(summary, "0")
    pred = prediction["part0"]
    feed = record["heated"]
    take_baseline("0.baseline_windows")  # the windows HYSYS has at its start, before part 0's case
    name = f"probe16_part0_{STAMP}"
    with call_block(session, "0.case"):
        build_text = safe(lambda: str(session.app.ProgramBuild))  # probe 14 read it in its dispatch record, outside a block
        case = add_case(session.app, name)
        APP["part0_case"] = case
        rec("0.case", name=name, build=build_text)
    if alive():
        outcome(summary, "0.case", "added", name=name, build=build_text)

    def logged(entry):
        rec("0.basis.call", **entry)

    with call_block(session, "0.basis"):
        bm = case.BasisManager
        bm.StartBasisChange()
        logged({"call": "StartBasisChange", "result": "ok"})
        try:  # each call logged as it returns, inside the basis change (harness-4); EndBasisChange only while the process is there
            pkg = bm.FluidPackages.Add()
            logged({"call": "FluidPackages.Add", "result": "ok"})
            # executed in P14 (facts file section 18): PropertyPackageName = "SRK" on a new package
            package = try_assign(pkg, "PropertyPackageName", PACKAGE)
            logged({"call": "write PropertyPackageName", "value": PACKAGE, **package})
            added = {}
            for c in PART0_COMPONENTS:
                added[c] = safe(lambda c=c: (pkg.Components.Add(c), "ok")[1])
                logged({"call": "Components.Add", "argument": c, "result": added[c]})
            comps = names(pkg.Components)
            logged({"call": "read Components.Names", "result": comps})
            rpm = bm.ReactionPackageManager
            rset = rpm.ReactionSets.Add(CAT_SET)
            logged({"call": "ReactionSets.Add", "argument": CAT_SET, "result": "ok"})
            rxn, kinetic = add_kinetic(rpm, rset, "concentration", log=logged)
            assoc = safe(lambda: (rset.AssociateFluidPackage(pkg), "ok")[1])
            logged({"call": "AssociateFluidPackage", "result": assoc})
        except Exception as error:
            note_gone(error)  # a raw call's error says whether the process is still there (end_basis_change_held asks)
            raise
        finally:
            end_basis_change_held(bm, "0.basis")
        package_name = safe(lambda: str(pkg.PropertyPackageName))
        package_sets = safe(lambda: names(pkg.ReactionPackage.ReactionSets))  # the association, read back (P2)
        build = {"package": package, "package_name": package_name, "components_added": added, "components": comps, "kinetic": kinetic, "associate": assoc,
                 "package_sets": package_sets, "reaction_read_after_basis_change": read_kinetic(rxn)}
        rec("0.basis", **build)
    out.update(package_write=package, package_readback=package_name)
    if not is_srk(package, package_name):
        stop(summary, out, "0.basis", f"the new package reads {package_name!r} after the write of {PACKAGE!r} ({package.get('write')}); nothing is judged on it")
    if sorted(comps) != sorted(PART0_COMPONENTS):
        stop(summary, out, "0.basis", f"the package's components read {comps}")
    if not (ok(assoc) and isinstance(package_sets, list) and CAT_SET in package_sets):
        stop(summary, out, "0.basis", f"the catalytic set does not read as associated with the package (AssociateFluidPackage {assoc}, the package's sets {package_sets})")
    if not kinetic["build_ok"]:
        stop(summary, out, "0.basis", "the kinetic reaction's stoichiometry, orders or activation did not read back (the log has each); no basis is judged on it")
    if alive():
        outcome(summary, "0.basis", "ok", package=package_name, components=comps, package_sets=package_sets, law_ok=kinetic["law_ok"])

    with call_block(session, "0.flowsheet"):
        case.Solver.CanSolve = False

        def wrote(what, result):  # one call of the standalone PFR's build under the hold, logged as it returns (harness-4)
            rec("0.flowsheet.write", what=what, result=result)
            return result

        fs = case.Flowsheet
        S, O = fs.MaterialStreams, fs.Operations
        s_feed = S.Add(HEATED)
        wrote(f"MaterialStreams.Add {HEATED}", "ok")
        total = sum(feed["flows"].values())
        x = [feed["flows"].get(c, 0.0) / total for c in comps]
        writes = {"T": wrote("feed T", safe(lambda: (s_feed.Temperature.SetValue(feed["T_C"], "C"), "ok")[1])),
                  "P": wrote("feed P", safe(lambda: (s_feed.Pressure.SetValue(feed["P_kPa"], "kPa"), "ok")[1])),
                  "F": wrote("feed F", safe(lambda: (s_feed.MolarFlow.SetValue(total, "kgmole/h"), "ok")[1])),
                  "x": wrote("feed x", safe(lambda: (s_feed.ComponentMolarFraction.SetValues(x, ""), "ok")[1]))}
        s_out = S.Add(BED1_OUT)
        wrote(f"MaterialStreams.Add {BED1_OUT}", "ok")
        op = O.Add(BED1, "pfreactorop")
        wrote(f"Operations.Add {BED1}", "ok")
        attach = {"feed": wrote("Feeds.Add", safe(lambda: (op.Feeds.Add(s_feed), "ok")[1])), "product": wrote("Product", try_assign(op, "Product", s_out)),
                  "set": wrote("ReactionSet", try_assign(op, "ReactionSet", rset))}
        attach["set_name"] = safe(lambda: str(op.ReactionSet.name))
        geometry, geometry_ok = bed_geometry(op, pred["V_m3"], log=lambda entry: rec("0.flowsheet.geometry", **entry))
        rec("0.flowsheet", feed_writes=writes, feed={"T_C": feed["T_C"], "P_kPa": feed["P_kPa"], "F_kgmole_h": total, "x": dict(zip(comps, x))}, attach=attach,
            geometry=geometry, geometry_ok=geometry_ok)
    out["geometry"] = geometry  # for the record's first_executions (records-5: the conditional writes of bed_geometry)
    if not (all(ok(v) for v in writes.values()) and ok(attach["feed"]) and ok(attach["product"]) and ok(attach["set"]) and geometry_ok):
        stop(summary, out, "0.flowsheet", "a write of the standalone PFR's build did not return or read back (the log has each)")
    if alive():
        outcome(summary, "0.flowsheet", "built", set_name=attach["set_name"], geometry_ok=geometry_ok)

    # 1. the concentration basis, as built (a law whose writes did not read back is recorded as failed and not solved)
    tries = out["tries"] = []
    if kinetic["law_ok"]:
        with call_block(session, "0.solve.concentration", DEADLINE_S):
            tries.append(part0_try(case, comps, op, "concentration", pred, record, kinetic["law"]))
        if alive():
            outcome(summary, "0.solve.concentration", "passed" if tries[-1]["pass"] else "did not pass", passed_on=tries[-1].get("passed_on"))
    else:
        tries.append({"law": "concentration", "pass": False, "why": "a write of the law did not read back (the log has each)", "units": kinetic["law"].get("units_reported")})
    write_json(PATHS["summary"], summary)
    # 2. the partial-pressure basis, always (AMENDMENT: both are recorded), in the same reaction, through a fresh handle;
    #    an error here is recorded as this try's failure and does not undo a concentration basis that passed (probe 14's
    #    rule); a stop, a deadline and the session's error go on
    good = False

    def logged_rewrite(entry):
        rec("0.rewrite.call", **entry)

    try:
        with call_block(session, "0.rewrite"):
            held = hold(case)
            logged_rewrite({"call": "hold", "can_solve_held": held})
            bm.StartBasisChange()
            logged_rewrite({"call": "StartBasisChange", "result": "ok"})
            try:  # write_law logs each call as it returns (harness-4); EndBasisChange only while the process is there
                # executed in P14 (facts file section 18): Basis 3 -> 2 and ForwardTemperatureExponent -1.5 on a solved
                # reaction, in a second basis change
                rewritten, good = write_law(bm.ReactionPackageManager.Reactions.Item(CAT_RXN), "partial_pressure", log=logged_rewrite)
            except Exception as error:
                note_gone(error)
                raise
            finally:
                end_basis_change_held(bm, "0.rewrite")
            rec("0.rewrite", can_solve_held=held, law="partial_pressure", record=rewritten, all_writes_read_back=good,
                reaction=read_kinetic(bm.ReactionPackageManager.Reactions.Item(CAT_RXN)))
        if alive():
            outcome(summary, "0.rewrite", "written" if good else "a write of the law did not read back", all_writes_read_back=good)
        if good:
            with call_block(session, "0.solve.partial_pressure", DEADLINE_S):
                tries.append(part0_try(case, comps, op, "partial_pressure", pred, record, rewritten))
            if alive():
                outcome(summary, "0.solve.partial_pressure", "passed" if tries[-1]["pass"] else "did not pass", passed_on=tries[-1].get("passed_on"))
        else:
            tries.append({"law": "partial_pressure", "pass": False, "why": "a write of the law did not read back (the log has each)", "units": rewritten.get("units_reported")})
    except Exception as error:
        if passes_through(error):
            raise
        note_gone(error)
        tb = traceback.format_exc()
        rec("0.rewrite_error", traceback=tb[-2000:])
        tries.append({"law": "partial_pressure", "pass": False, "why": f"an error: {tb[-600:]}"})
        where = APP["monitor"].label if APP["monitor"] is not None else None
        if alive() and where is not None:
            outcome(summary, where, f"raised: {type(error).__name__}: {err(error)}", recorded_as="the partial-pressure try's failure (probe 14's rule)")
    passed = next((t["law"] for t in tries if t.get("pass")), None)
    out.update(law=passed, prediction=pred,
               case_holds="partial_pressure" if good else "the concentration law, or a partly written partial-pressure law (the rewrite did not complete; the log has it)")
    try:  # for the record only (git-ignored *.hsc): a failed save is logged and does not end the run (probe 14's rule)
        with call_block(session, "0.save", DEADLINE_S):
            out["saved"] = save_case(case, PATHS["part0"], "0.save")
        if alive():
            outcome(summary, "0.save", "saved", SaveAs=out["saved"].get("SaveAs"), size=out["saved"].get("size"))
    except Exception as error:
        if passes_through(error):
            raise
        note_gone(error)
        out["saved"] = {"error": f"{type(error).__name__}: {err(error)}"}
        rec("0.save_failed", **out["saved"])
        if alive():
            outcome(summary, "0.save", f"failed, recorded (the file is for the record only): {out['saved']['error']}")
    if passed is None:
        raised_tries = [t["law"] for t in tries if str(t.get("why", "")).startswith("an error")]
        how = f"; the {' and the '.join(raised_tries)} try raised (0.rewrite_error has the traceback)" if raised_tries else ""
        where = "0.solve.partial_pressure" if "0.solve.partial_pressure" in APP["labels"] else "0.rewrite"
        stop(summary, out, where, f"the catalytic law matched the module on neither basis{how}; the flowsheet was not touched (the run plan: stop before the flowsheet is touched)",
             tries=[{k: t.get(k) for k in ("law", "pass", "passed_on", "why")} for t in tries])
    with call_block(session, "0.close"):
        closed = close_case(None, case, "part 0's case")
    if alive():
        outcome(summary, "0.close", closed if isinstance(closed, str) else f"the close raised: {closed.get('error')}")
    out["status"] = "completed"
    write_json(PATHS["summary"], summary)
    return passed


# ------------------------------------------------------------------ part 1: the work copy as saved (probe 14's)
def part1(session, record, summary):
    """Probe 14's part 1, in one block (1.open, as probe 19's step 1): the work copy opened and read as saved; then a
    window baseline (probe 19's)."""
    out = begin(summary, "1")
    path = work_copy(PATHS["oracle11"], APP["sha11_before"], "main")
    with call_block(session, "1.open"):
        case = open_work(session, path, "work copy: the probe-11 oracle as saved")
        comps = names(case.BasisManager.FluidPackages.Item(0).Components)  # probe 11, phase_b
        snap = snapshot(case, comps, "1: the probe-11 oracle as saved")
        x = fl(snap["reactor"].get("conversion"))
        checks = {"components_as_recorded": comps == record["components"], "conversion": x, "conversion_record": record["X"],
                  "conversion_within_tolerance": x is not None and abs(x - record["X"]) <= record["tolerance"]["tightened"],
                  "trays": snap["column"]["trays"], "feed_stages": snap["column"]["feed_stages"], "converged": snap["converged"],
                  "sensitivity_setting": sensitivity_setting(snap["recycles"]), "package": snap["package"]}
        rec("1.as_saved", **checks, snapshot=snap)  # inside the block: a deadline in the reads keeps what returned
    take_baseline("1.baseline_windows")
    out.update(checks=checks, snapshot=snap, copy=os.path.basename(path), status="completed")
    if not (checks["components_as_recorded"] and x is not None and snap["converged"] and snap["column"]["trays"] == record["trays"]
            and checks["conversion_within_tolerance"] and snap["column"]["feed_stages"] == record["feed_stages"]):
        stop(summary, out, "1.open", "the copy does not read as the probe-11 oracle was saved (the log has the snapshot)", **checks)
    if alive():
        outcome(summary, "1.open", "ok", copy=os.path.basename(path), conversion=x, package=snap["package"])
    return case, comps


# ------------------------------------------------------------------ part 2: SRK and the two catalytic beds (part 5 merged into it)
CAPS_DURING_PART_2 = {n: RECYCLE_CAP for n in RCYS}  # the recycles' caps while the beds are built and first solved


def remove_reactor(O, out, tag="2.remove_r101"):
    """Probe 14's build_beds_body: Operations.Remove("R-101 Reactor"), its return value kept (probe 19's returning()),
    the operations read after it; recorded as it returns, under probe 14's keys ("remove R-101", "operations_after_remove").
    FIRST EXECUTION: Remove of the PFR whose set was deleted, after the switch, under the hold (P6 and P11 removed units
    of unsolved builds)."""
    result, returned = returning(lambda: O.Remove(REACTOR))
    out["remove R-101"], out["remove R-101 returned"] = result, returned
    out["operations_after_remove"] = safe(lambda: names(O))
    rec(tag, result=result, returned=returned, operations=out["operations_after_remove"])
    return result


def build_beds_after_basis_change(case, rset, v1, v2, out, remove=True, tag="2.beds"):
    """Probe 14's build_beds_body after its basis change (its part 5, merged into part 2: session A4's spec, section 3,
    steps 10 and 11), with the solver still held: R-101 removed (remove_reactor; ``remove`` False leaves that to the
    caller's block 2.remove_r101), the streams R-101 Bed 1 Outlet and R-101 Bed 2 Inlet added, R-101 Bed 1 (fed Heated
    Feed, into its outlet, on ``rset``, the handle ReactionSets.Add returned, as probe 14 wrote it), the quench mixer (fed
    bed 1's outlet and Quench Gas, into bed 2's inlet), R-101 Bed 2 (fed that, into Reactor Effluent, on ``rset``), each
    bed at the tube length of its predicted volume (bed_geometry). Every write goes into ``out`` under probe 14's keys
    (writes_ok and part 5's checks read them) and is recorded ("<tag>.write") as soon as it returns; the set's read-back
    right after its write is kept as probe 14 kept it (set_name). The calls that are not made through safe() or
    try_assign (the Adds and the stream lookups) raise as they did in probe 14, after the record made so far is logged
    with the traceback ("<tag>.failed"). out["refused"] lists the writes that raised: a try_assign whose write is not
    "ok", or a safe() call that returned an error (orch_decisions_a4_p16.md point 3: a stop before the release). Nothing
    is judged here and the solver is not released. FIRST EXECUTION: two PFRs and a mixer added after the switch, each
    bed's set written with the handle Add returned (P14's part 0 wrote a new PFR so in a new SRK case, and it read back
    and reacted: facts file section 18)."""
    fs = case.Flowsheet
    S, O = fs.MaterialStreams, fs.Operations
    out.setdefault("refused", [])

    def wrote(unit, key, result):  # one write, kept under probe 14's key and recorded as it returns
        out[unit][key] = result
        rec(f"{tag}.write", unit=unit, what=key, result=result)
        if not ok(result):
            out["refused"].append(f"{unit}: {key}")
        return result

    def sized(unit, op, volume, key):  # bed_geometry's writes, each recorded as it returns ("<tag>.geometry.write"), then as one record
        out[unit]["geometry"], out[key] = bed_geometry(op, volume, log=lambda entry: rec(f"{tag}.geometry.write", unit=unit, **entry))
        rec(f"{tag}.geometry", unit=unit, geometry=out[unit]["geometry"], all_returned=out[key])
        if not out[key]:
            out["refused"].append(f"{unit}: geometry")

    try:
        if remove and not ok(remove_reactor(O, out)):
            out["refused"].append("remove R-101")
        b1_out, b2_in = S.Add(BED1_OUT), S.Add(BED2_IN)
        out["streams_added"] = [BED1_OUT, BED2_IN]
        rec(f"{tag}.streams", added=out["streams_added"])
        bed1 = O.Add(BED1, "pfreactorop")
        out[BED1] = {"added": True}
        rec(f"{tag}.add", unit=BED1, kind="pfreactorop")
        wrote(BED1, "feed", safe(lambda: (bed1.Feeds.Add(S.Item(HEATED)), "ok")[1]))
        wrote(BED1, "product", try_assign(bed1, "Product", b1_out))
        wrote(BED1, "set", try_assign(bed1, "ReactionSet", rset))
        out[BED1]["set_name"] = safe(lambda: str(bed1.ReactionSet.name))  # the read-back right after the write (probe 14's writes_ok judges it)
        rec(f"{tag}.read", unit=BED1, set_name=out[BED1]["set_name"])
        # FIRST EXECUTION (on the beds of R-101): TubeLengthValue
        sized(BED1, bed1, v1, "g1")
        # FIRST EXECUTION: a mixer added after the switch (P3's calls: Operations.Add mixerop, Feeds.Add, Product; P3 and P7
        # built mixers in new cases)
        mixer = O.Add(MIXER, "mixerop")
        out[MIXER] = {"added": True}
        rec(f"{tag}.add", unit=MIXER, kind="mixerop")
        wrote(MIXER, "feed bed 1", safe(lambda: (mixer.Feeds.Add(b1_out), "ok")[1]))
        wrote(MIXER, "feed quench", safe(lambda: (mixer.Feeds.Add(S.Item(QUENCH)), "ok")[1]))
        wrote(MIXER, "product", try_assign(mixer, "Product", b2_in))
        bed2 = O.Add(BED2, "pfreactorop")
        effluent = S.Item(EFFLUENT)
        out[BED2] = {"added": True}
        rec(f"{tag}.add", unit=BED2, kind="pfreactorop")
        wrote(BED2, "feed", safe(lambda: (bed2.Feeds.Add(b2_in), "ok")[1]))
        wrote(BED2, "product", try_assign(bed2, "Product", effluent))
        wrote(BED2, "set", try_assign(bed2, "ReactionSet", rset))
        out[BED2]["set_name"] = safe(lambda: str(bed2.ReactionSet.name))
        rec(f"{tag}.read", unit=BED2, set_name=out[BED2]["set_name"])
        sized(BED2, bed2, v2, "g2")
    except BaseException:
        rec(f"{tag}.failed", record={k: v for k, v in out.items() if k != "kinetic"}, traceback=traceback.format_exc()[-2000:])
        raise
    return out


def connections(beds, mixer):
    """Probe 14's: the two-bed substitution as it reads (AttachedFeeds and AttachedProducts, read by probes 7 and 10 and
    the fork's builds, docs/HYSYS_COM_FACTS.md section 2; the beds' Product, verified, P10): bed 1 fed Heated Feed into
    R-101 Bed 1 Outlet; the mixer fed that and Quench Gas and nothing else, into R-101 Bed 2 Inlet; bed 2 fed that into
    Reactor Effluent (run 3's invariant of the substitution: all of Quench Gas into the mixer, and nothing else besides
    the product of bed 1)."""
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
    """Probe 14's: F(R-101 Bed 2 Inlet) - F(R-101 Bed 1 Outlet) - F(Quench Gas), relative to the mixer's outlet (verified
    stream reads)."""
    S = fs.MaterialStreams
    f = {n: num(S.Item(n).MolarFlow.GetValue("kgmole/h")) for n in (BED2_IN, BED1_OUT, QUENCH)}
    if None in f.values() or not f[BED2_IN]:
        return None
    return (f[BED2_IN] - f[BED1_OUT] - f[QUENCH]) / f[BED2_IN]


def balance_in(snap):
    """mixer_balance's number from a snapshot's stream reads (the reads guard() takes it from)."""
    flows = {n: fl(((snap.get("streams") or {}).get(n) or {}).get("F_kgmole_h")) for n in (BED2_IN, BED1_OUT, QUENCH)}
    if None in flows.values() or not flows[BED2_IN]:
        return None
    return (flows[BED2_IN] - flows[BED1_OUT] - flows[QUENCH]) / flows[BED2_IN]


def writes_ok(build):
    """Probe 14's writes_ok (build_beds), as written: the catalytic reaction's writes read back, the association
    returned and read back after EndBasisChange, R-101's removal returned, both beds' geometry writes returned, the beds'
    and the mixer's links returned, and each bed's set as read right after its write, before the release (set_name ==
    CAT_SET: orch_decisions_a4_p16.md point 3 keeps it)."""
    return bool(build["kinetic"]["all_writes_read_back"] and ok(build["associate"]) and build["associated"] and ok(build["remove R-101"]) and build["g1"] and build["g2"]
                and all(ok(build[u][k]) for u in (BED1, BED2) for k in ("feed", "product", "set"))
                and all(ok(build[MIXER][k]) for k in ("feed bed 1", "feed quench", "product"))
                and all(build[u]["set_name"] == CAT_SET for u in (BED1, BED2)))


def part5_checks(build, beds, mixer, ops, unknown, balance):
    """Probe 14's part-5 checks, as written (part5), on the reads given (each bed by name: a bed that was not read fails
    its checks): the writes (writes_ok), the association, R-101 removed, the three units, the connections, the mixer's
    balance within 1e-6, void fraction 1 and 20 segments on both beds, the outlets known, no stream unknown. (the checks,
    the connections)."""
    links = connections(beds, mixer)
    bed = {n: beds.get(n) if isinstance(beds.get(n), dict) else {} for n in (BED1, BED2)}
    checks = {
        "writes_ok": build.get("writes_ok") is True, "associated": build.get("associated") is True, "R-101 removed": isinstance(ops, list) and REACTOR not in ops,
        "units": isinstance(ops, list) and all(u in ops for u in (BED1, MIXER, BED2)), "connected": all(links.values()),
        "mixer_balance": fl(balance) is not None and abs(balance) <= 1e-6,
        "void_fraction_1": all(fl(bed[n].get("void_fraction")) == 1.0 for n in bed), "segments_20": all(fl(bed[n].get("segments")) == float(SEGMENTS) for n in bed),
        "outlets_known": all(known_state(bed[n].get("outlet")) for n in bed) and isinstance(mixer, dict) and known_state(mixer.get("outlet")),
        "no_stream_unknown": unknown == [],
    }
    return checks, links


def part2(session, case, comps, law, prediction, summary):
    """SRK and the two catalytic beds at their predicted volumes, part 5 merged into it (Haochen's decision of 2026-11-28;
    orch_decisions_a4_p16.md points 1, 3 and 4; session A4's spec, sections 3 and 6). In order: the caps and the baseline
    (part2_caps); the reads before the hold, the hold and the basis change(s) with their judged reads (part2_basis_change);
    R-101 removed and the beds built under the same hold, the windows sampled (part2_beds); the first release on SRK
    (part2_release); the reads after it, probe 14's part-2 sequence, the reads after it, probe 11's caps written back and
    released, the snapshot (part2_sequence); then the verdict (part2_verdict). Returns the package's name as it reads
    after EndBasisChange (part 7's guard compares the oracle's package with it)."""
    out = begin(summary, "2")
    out["calls"], out["build"] = {}, {}
    out["one_basis_change"] = ONE_BASIS_CHANGE
    originals = part2_caps(session, case, comps, summary, out)
    h = part2_basis_change(session, case, comps, law, summary, out)
    APP["handles"] = h
    part2_beds(session, case, prediction, summary, out, h)
    part2_release(session, case, summary, out)
    part2_sequence(session, case, comps, summary, out, h, originals)
    return part2_verdict(summary, out, h)


def part2_caps(session, case, comps, summary, out):
    """Part 2's first step, probe 19's step 2 (orch_decisions_a4_p16.md point 4: the caps hold from here through the beds'
    build and first solve, the settle passes and the retry): under the hold, the caps read (the values written back at
    part 2's end, expected 10,000 and 100) and written (T-101 1000, both recycles 20), each read back; one baseline
    release and, when T-101 then reads unconverged or its products unknown, one cf.Run() (E1's follow-up), with the
    recycles' iterations against their caps; a stop if a cap does not read back or the case is not converged after them.
    Blocks 2.caps, 2.baseline_release (with 2.follow_up inside it, as probe 19's 2.release) and 2.after. Returns the caps
    as read before the writes."""
    with call_block(session, "2.caps"):
        fs = case.Flowsheet
        cf = fs.Operations.Item(COLUMN).ColumnFlowsheet
        held = hold(case)
        originals = caps_read(case)
        rec("2.caps.read", can_solve_held=held, originals=originals)
        writes = {}
        for key, owner, member, value in [("T-101 MaximumIterations", None, "MaximumIterations", COLUMN_CAP)] + [
                (f"{n} MaximumIterationsValue", n, "MaximumIterationsValue", RECYCLE_CAP) for n in RCYS]:
            writes[key] = try_assign(cf if owner is None else fs.Operations.Item(owner), member, value)
            rec("2.caps.write", cap=key, value=value, **writes[key])  # each write under the hold logged as it returns (harness-4)
        rec("2.caps", can_solve_held=held, originals=originals, writes=writes)
    out["caps"] = {"can_solve_held": held, "originals": originals, "writes": writes}
    if alive():
        outcome(summary, "2.caps", "written" if all(ok(w) for w in writes.values()) else "a write did not return", originals=originals, writes=writes)
    APP["step_deadlines"]["2.follow_up"] = DEADLINE_S
    follow, iters = None, None
    with call_block(session, "2.baseline_release", DEADLINE_S):
        release = resolve(case, "the baseline: the caps written, nothing else")
        if alive():  # written as soon as known; after a kill the deadline's outcome stands alone
            outcome(summary, "2.baseline_release", "returned", total_s=release["total_s"], idle_s=release["idle_s"])
            label("2.follow_up")
            follow = column_follow_up(case, "the baseline")
            iters = iterations_at_caps(case, CAPS_DURING_PART_2)
            rec("2.follow_up", ran=follow is not None, iterations_at_caps=iters)
            if alive():
                outcome(summary, "2.follow_up", "not needed" if follow is None else "ran", converged=None if follow is None else follow.get("converged"),
                        iterations_at_caps=iters)
    with call_block(session, "2.after"):
        st = case_state(case, comps)
        rec("2.after", state=st)  # inside the block: a deadline in the reads keeps what returned
    if alive():
        outcome(summary, "2.after", "converged" if st["converged"] else "not converged")  # before the caps are judged; a stop below replaces it
    recycles = st.get("recycles") or {}
    caps_read_back = (fl((st.get("column") or {}).get("cap")) == COLUMN_CAP
                      and all(isinstance(recycles.get(n), dict) and fl(recycles[n].get("max")) == RECYCLE_CAP for n in RCYS)
                      and all(ok(w) for w in writes.values()))
    rec("2.baseline", release=release, follow_up=follow, caps_read_back=caps_read_back, state=st)
    out.update(baseline_release=release, follow_up=follow, baseline_iterations_at_caps=iters, caps_read_back=caps_read_back, baseline_state=st)
    if not caps_read_back:
        stop(summary, out, "2.caps", "a cap does not read back", writes=writes, column_cap=(st.get("column") or {}).get("cap"),
             recycle_caps={n: (recycles.get(n) or {}).get("max") if isinstance(recycles.get(n), dict) else recycles.get(n) for n in RCYS})
    if alive():
        outcome(summary, "2.caps", "ok", originals=originals, writes=writes)
    if not st["converged"]:
        stop(summary, out, "2.after", "the case is not converged after the baseline release and its follow-up")
    if alive():
        outcome(summary, "2.after", "converged")
    return originals


def part2_basis_change(session, case, comps, law, summary, out):
    """Probe 19's step 3 up to its judged reads after EndBasisChange, with the catalytic set built in place of HDA Set's
    re-creation (orch_decisions_a4_p16.md point 1): the reads before the hold, judged (the case as runs 1b to 1d found
    it), a window baseline, the hold; inside one basis change (ONE_BASIS_CHANGE; option (b): the removal and the switch in
    a first one, the build and the association in a second), each call in its own block of 120 s, recorded as it
    returns, with no retry of the same call: HDA Set removed from the package's sets (by name; by position only if that
    raises, with the process there and HDA Set still listed), the package to SRK, the catalytic reaction and set built by probe 14's add_kinetic on
    part 0's basis, AssociateFluidPackage, EndBasisChange; then, outside the basis change with the solver still held, the
    judged reads, and the caps, R-101's set through the handle taken before the hold and the catalytic law (through a
    lookup and through the build's handle, each against the law written) recorded only. The handles and the law written,
    for the steps after it."""
    calls, build = out["calls"], out["build"]
    with call_block(session, "2.before"):
        bm = case.BasisManager  # the handles, taken before the hold (probe 14's)
        pkg = bm.FluidPackages.Item(0)
        rpm = bm.ReactionPackageManager
        r101 = case.Flowsheet.Operations.Item(REACTOR)
        before = package_reads(pkg, r101)
        before["case_sets"] = safe(lambda: names(rpm.ReactionSets))
        before["case_reactions"] = safe(lambda: names(rpm.Reactions))
        before["reaction"] = safe(lambda: read_kinetic(rpm.Reactions.Item(OLD_RXN)))  # HDA's law as saved; a raised read is kept
        before.update(count_reads(pkg, rpm))  # recorded only
        rec("2.before", **before)
        out["before"] = before
    # probe 19's judged reads: the case as runs 1b to 1d found it before the removal (facts file sections 20 to 22)
    unlike = []
    if before["package"] != "Peng-Robinson":
        unlike.append(f"the package reads {before['package']!r}")
    for key, what in (("package_sets", "the package's sets"), ("case_sets", "the case's sets")):
        if not (isinstance(before[key], list) and OLD_SET in before[key]):
            unlike.append(f"{what} read {before[key]!r}")
    if before["R-101_set"] != OLD_SET:
        unlike.append(f"R-101's set reads {before['R-101_set']!r}")
    if unlike:
        stop(summary, out, "2.before", f"the case is not as runs 1b to 1d found it: {'; '.join(unlike)}", **before)
    if alive():
        outcome(summary, "2.before", "read", **before)
    take_baseline("2.baseline_windows")  # the windows before the basis change, for the classification

    with call_block(session, "2.hold"):
        t = time.perf_counter()
        try:  # probe 19's: the write in a try; a COM error is recorded and becomes the stop
            held = hold(case)
            wrote = "ok"
        except Exception as error:
            note_gone(error)
            held, wrote = None, err(error)
        calls["hold"] = {"write": wrote, "can_solve_held": held, "s": round(time.perf_counter() - t, 3)}
        rec("2.hold", **calls["hold"])
    if wrote != "ok":
        stop(summary, out, "2.hold", f"the hold's write raised: {wrote}", **calls["hold"])
    if held is not False:
        stop(summary, out, "2.hold", "not confirmed by its read-back", **calls["hold"])
    if alive():
        outcome(summary, "2.hold", "held", can_solve_held=held)

    start_and_judge(session, summary, out, bm, "2.start_basis_change", "start_basis_change")

    with call_block(session, "2.remove"):
        t = time.perf_counter()
        tries = remove_set(pkg, OLD_SET)
        # probe 19's: the judged reads first, recorded at once; then the reads kept for the record
        judged = {"package_sets": safe(lambda: names(pkg.ReactionPackage.ReactionSets)), "case_sets": safe(lambda: names(rpm.ReactionSets)),
                  "case_reactions": safe(lambda: names(rpm.Reactions)), "reactions_count": safe(lambda: plain(rpm.Reactions.Count)),
                  "reaction_item": safe(lambda: str(rpm.Reactions.Item(OLD_RXN).name))}
        rec("2.remove.judged", **judged)
        recorded = {"case_set_item": safe(lambda: str(rpm.ReactionSets.Item(OLD_SET).name)), **count_reads(pkg, rpm),
                    "R-101_set": safe(lambda: str(r101.ReactionSet.name)),
                    "R-101_set_fresh": safe(lambda: str(case.Flowsheet.Operations.Item(REACTOR).ReactionSet.name))}
        rec("2.remove.recorded", **recorded)
        reads = {**judged, **recorded}
        calls["remove"] = {"tries": tries, **reads, "s": round(time.perf_counter() - t, 3)}
        rec("2.remove", **calls["remove"])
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
            status = f"{status}, but the read-backs show the set off the package and gone from the case (the state runs 1b to 1d left)"
        stop(summary, out, "2.remove", status, tries=tries, **reads)
    if failed_reads:
        stop(summary, out, "2.remove", f"read-back raised: {', '.join(failed_reads)}", form=done[0], **reads)
    if not off:
        stop(summary, out, "2.remove", "read-back shows HDA Set still on the package", form=done[0], **reads)
    if kept:
        stop(summary, out, "2.remove", "read-back shows HDA Set still in the case: differs from runs 1b to 1d", form=done[0], **reads)
    found = [how for key, how in (("case_set_item", "by name"), ("R-101_set_fresh", "through R-101")) if reads[key] == OLD_SET]
    if found:
        stop(summary, out, "2.remove", f"read-back shows HDA Set still in the case ({' and '.join(found)}): differs from runs 1b to 1d", form=done[0], **reads)
    reaction_kept = OLD_RXN in reads["case_reactions"]
    by_name = reads["reaction_item"] == OLD_RXN
    count = fl(reads["reactions_count"])
    if by_name != reaction_kept or (count is not None and count != len(reads["case_reactions"])):
        stop(summary, out, "2.remove", "the reads of HDA disagree", form=done[0], **reads)
    out["reaction_kept"] = calls["remove"]["reaction_kept"] = reaction_kept  # recorded only: P16 does not use HDA
    out["removal_left"] = {"after_the_removal": {k: reads[k] for k in ("package_sets", "case_sets", "case_reactions")}}
    if alive():
        outcome(summary, "2.remove", "ok", form=done[0], reaction_kept=reaction_kept, **reads)

    with call_block(session, "2.switch"):
        t = time.perf_counter()
        write = try_assign(pkg, "PropertyPackageName", PACKAGE)
        rec("2.switch.call", write=write)  # logged before the read-backs
        sets_now = safe(lambda: names(pkg.ReactionPackage.ReactionSets))
        components = safe(lambda: names(pkg.Components))
        calls["switch"] = {"write": write, "package_sets": sets_now, "components": components, "s": round(time.perf_counter() - t, 3)}
        rec("2.switch", **calls["switch"])
    name = write.get("readback") if isinstance(write.get("readback"), str) else None
    if not ok(write):
        stop(summary, out, "2.switch", "refused", write=write)
    if not is_srk(write, name):
        stop(summary, out, "2.switch", "read-back failed: the package does not read SRK", write=write)
    comps_before = before["components"]
    if not (isinstance(components, list) and isinstance(comps_before, list)):
        stop(summary, out, "2.switch", "read-back failed: the components could not be compared (a read raised)", components=components, components_before=comps_before)
    if components != comps_before:  # as lists, the order kept (the conversion indexes them by part 1's order)
        stop(summary, out, "2.switch", "the switch changed the components or their order", components=components, components_before=comps_before)
    if alive():
        outcome(summary, "2.switch", "ok", package=name, package_sets=sets_now, components=components)

    if not ONE_BASIS_CHANGE:  # option (b): the removal and the switch in a basis change of their own
        # FIRST EXECUTION (option (b) only): an EndBasisChange on SRK with no reaction set in the case; the reads after it,
        # in its block, recorded, and the solver judged still held (probe 19's rule after EndBasisChange)
        between = end_and_judge(session, summary, out, bm, "2.end_basis_change_1", "end_basis_change_1",
                                after=lambda: {"can_solve": safe(lambda: bool(case.Solver.CanSolve)), "package": safe(lambda: str(pkg.PropertyPackageName)),
                                               "package_sets": safe(lambda: names(pkg.ReactionPackage.ReactionSets)), "case_sets": safe(lambda: names(rpm.ReactionSets)),
                                               "case_reactions": safe(lambda: names(rpm.Reactions))})
        out["removal_left"]["after_end_basis_change_1"] = {k: between[k] for k in ("case_sets", "case_reactions")}
        if between["can_solve"] is not False:
            stop(summary, out, "2.end_basis_change_1", "the solver no longer reads held after the first EndBasisChange", **between)
        start_and_judge(session, summary, out, bm, "2.start_basis_change_2", "start_basis_change_2")

    with call_block(session, "2.catalytic_set"):
        t = time.perf_counter()
        made = calls["catalytic_set"] = {"calls": []}

        def logged(entry):  # probe 19's recreate style: one record per call, as it returns
            made["calls"].append(entry)
            rec("2.catalytic_set.call", **entry)

        # FIRST EXECUTION: the catalytic reaction and set built after the removal of HDA Set and the switch, on the live
        # SRK package (runs 1c and 1d built HDA's set and law there; probe 14's part 0 built this law on a new SRK case)
        rset = rpm.ReactionSets.Add(CAT_SET)
        logged({"call": "ReactionSets.Add", "argument": CAT_SET, "result": "ok"})
        made["set_name"] = safe(lambda: str(rset.name))
        made["package_sets_before_associate"] = safe(lambda: names(pkg.ReactionPackage.ReactionSets))  # a read, never a stop
        rec("2.catalytic_set.read", set_name=made["set_name"], package_sets_before_associate=made["package_sets_before_associate"])
        rxn, kinetic = None, None
        if made["set_name"] == CAT_SET:  # as probe 19's recreate: no further call on a set whose name does not read as asked
            rxn, kinetic = add_kinetic(rpm, rset, law, log=logged)
            made["reaction_name"] = safe(lambda: str(rxn.name))  # recorded only
            made["active_reactions"] = safe(lambda: names(rset.ActiveReactions))
            made["case_sets"] = safe(lambda: names(rpm.ReactionSets))
            rec("2.catalytic_set.judged", reaction_name=made["reaction_name"], active_reactions=made["active_reactions"], case_sets=made["case_sets"],
                all_writes_read_back=kinetic["all_writes_read_back"], build_ok=kinetic["build_ok"], law_ok=kinetic["law_ok"])
        made["s"] = round(time.perf_counter() - t, 3)
        rec("2.catalytic_set", law=law, kinetic=kinetic, **{k: v for k, v in made.items() if k != "calls"})
    build["kinetic"] = kinetic
    if made["set_name"] != CAT_SET:
        shown = f"an object whose name read raised ({made['set_name'].get('error')})" if isinstance(made["set_name"], dict) else repr(made["set_name"])
        stop(summary, out, "2.catalytic_set", f"ReactionSets.Add returned {shown}", set_name=made["set_name"])
    if not kinetic["all_writes_read_back"]:
        stop(summary, out, "2.catalytic_set", "a write of the catalytic reaction did not read back (the log has each)", build_ok=kinetic["build_ok"], law_ok=kinetic["law_ok"])
    if not (isinstance(made["active_reactions"], list) and CAT_RXN in made["active_reactions"]):
        stop(summary, out, "2.catalytic_set", f"read-back failed: {CAT_RXN} not active in the new set", active_reactions=made["active_reactions"])
    if not (isinstance(made["case_sets"], list) and CAT_SET in made["case_sets"]):
        stop(summary, out, "2.catalytic_set", f"read-back failed: the case's sets do not list {CAT_SET}", case_sets=made["case_sets"])
    written = law_written(kinetic)
    out["law_written"] = written
    if alive():
        outcome(summary, "2.catalytic_set", "built", law=law, set_name=made["set_name"], reaction_name=made["reaction_name"], active_reactions=made["active_reactions"],
                case_sets=made["case_sets"], package_sets_before_associate=made["package_sets_before_associate"])

    with call_block(session, "2.associate"):
        t = time.perf_counter()
        result, returned = returning(lambda: rset.AssociateFluidPackage(pkg))  # the handle ReactionSets.Add returned
        rec("2.associate.call", result=result, returned=returned)  # logged before the read-backs
        assoc = {"package_sets": safe(lambda: names(pkg.ReactionPackage.ReactionSets)), "case_sets": safe(lambda: names(rpm.ReactionSets))}
        calls["associate"] = {"result": result, "returned": returned, **assoc, "s": round(time.perf_counter() - t, 3)}
        rec("2.associate", **calls["associate"])
    build["associate"] = result
    if not ok(result):
        listed = made["package_sets_before_associate"]
        already = isinstance(listed, list) and CAT_SET in listed
        stop(summary, out, "2.associate", f"refused, while the package's sets already listed {CAT_SET} before the association" if already else "refused",
             result=result, package_sets_before_associate=listed)
    if not (isinstance(assoc["package_sets"], list) and CAT_SET in assoc["package_sets"]):
        stop(summary, out, "2.associate", f"read-back failed: {CAT_SET} not on the package", **assoc)
    if alive():
        outcome(summary, "2.associate", "ok", returned=returned, **assoc)

    end_and_judge(session, summary, out, bm, "2.end_basis_change" if ONE_BASIS_CHANGE else "2.end_basis_change_2",
                  "end_basis_change" if ONE_BASIS_CHANGE else "end_basis_change_2")

    with call_block(session, "2.after_reads"):  # outside the basis change, the solver still held
        t = time.perf_counter()
        # probe 19's: the judged reads first, recorded at once; CanSolve first of all (the solver must still read held)
        after = {"can_solve": safe(lambda: bool(case.Solver.CanSolve)), "package": safe(lambda: str(pkg.PropertyPackageName)),
                 "package_sets": safe(lambda: names(pkg.ReactionPackage.ReactionSets)), "case_sets": safe(lambda: names(rpm.ReactionSets)),
                 "case_reactions": safe(lambda: names(rpm.Reactions)), "set_active": safe(lambda: names(rpm.ReactionSets.Item(CAT_SET).ActiveReactions))}
        rec("2.after_reads.judged", **after)
        # then the reads kept for the record, never a stop: the caps, R-101's set through the handle taken before the hold,
        # the catalytic law through a lookup (the lookup apart from the member reads) and through the build's handle, each
        # against the law written (run 1d read HDA's law here as the sentinel and E_FAIL: facts file section 22)
        after["caps"] = safe(lambda: caps_read(case))
        after["R-101_set"] = safe(lambda: str(r101.ReactionSet.name))
        found = safe(lambda: rpm.Reactions.Item(CAT_RXN))
        after["reaction_lookup"] = found if isinstance(found, dict) else "ok"
        after["reaction"] = found if after["reaction_lookup"] != "ok" else safe(lambda: read_kinetic(found))
        after["against_written"] = law_against_written(after["reaction"], written)
        rec("2.after_reads.law", lookup=after["reaction_lookup"], reaction=after["reaction"], against_written=after["against_written"])
        after["reaction_build_handle"] = safe(lambda: read_kinetic(rxn))
        after["against_written_build_handle"] = law_against_written(after["reaction_build_handle"], written)
        rec("2.after_reads.law_build_handle", reaction=after["reaction_build_handle"], against_written=after["against_written_build_handle"])
        name = after["package"] if isinstance(after["package"], str) else None
        switched = is_srk(write, name) and name != before["package"]
        on_package = isinstance(after["package_sets"], list) and CAT_SET in after["package_sets"]
        one_set = after["case_sets"] == [CAT_SET]
        rec("2.after_reads", **after, switched=switched, on_package=on_package, one_set=one_set, s=round(time.perf_counter() - t, 3))
        out.update(after=after, switched=switched, on_package=on_package, one_set=one_set)
    out["removal_left"]["after_end_basis_change"] = {"case_sets": after["case_sets"], "case_reactions": after["case_reactions"]}
    build["package_sets"] = after["package_sets"]  # probe 14's: the association read back after EndBasisChange (P2)
    build["associated"] = on_package
    if after["can_solve"] is not False:
        stop(summary, out, "2.after_reads", "the solver no longer reads held after EndBasisChange", can_solve=after["can_solve"])
    if not switched:
        stop(summary, out, "2.after_reads", "read-back failed after EndBasisChange: the package does not read SRK", package=after["package"])
    if not on_package:
        stop(summary, out, "2.after_reads", f"read-back failed after EndBasisChange: {CAT_SET} not on the package", package_sets=after["package_sets"])
    if not one_set:
        stop(summary, out, "2.after_reads", f"the case's sets read {after['case_sets']}", case_sets=after["case_sets"])
    if not (isinstance(after["case_reactions"], list) and CAT_RXN in after["case_reactions"]):
        stop(summary, out, "2.after_reads", f"read-back failed after EndBasisChange: {CAT_RXN} not in the case's reactions", case_reactions=after["case_reactions"])
    if not (isinstance(after["set_active"], list) and CAT_RXN in after["set_active"]):
        stop(summary, out, "2.after_reads", f"read-back failed after EndBasisChange: {CAT_RXN} not active in {CAT_SET}", set_active=after["set_active"])
    # probe 19's (its fix round 1, M-c): a process gone in the reads recorded only gives this block "the process went away
    # (gone at ...)" and ends the run as a stop, never "ok"
    end_if_gone(summary)
    outcome(summary, "2.after_reads", "ok", package=name, package_sets=after["package_sets"], case_sets=after["case_sets"], case_reactions=after["case_reactions"],
            set_active=after["set_active"], can_solve=after["can_solve"], caps=after["caps"], r101_set=after["R-101_set"],
            law_same=after["against_written"]["same"], law_same_build_handle=after["against_written_build_handle"]["same"])
    return {"bm": bm, "pkg": pkg, "rpm": rpm, "r101": r101, "rset": rset, "rxn": rxn, "written": written, "package_name": name}


def start_and_judge(session, summary, out, bm, step, key):
    """Probe 19's 3.start_basis_change, for one block: StartBasisChange in its own block, its return value kept; a stop if
    it raised."""
    with call_block(session, step):
        t = time.perf_counter()
        start, returned = returning(lambda: bm.StartBasisChange())
        out["calls"][key] = {"result": start, "returned": returned, "s": round(time.perf_counter() - t, 3)}
        rec(step, **out["calls"][key])
    if not ok(start):
        stop(summary, out, step, "refused", result=start)
    if alive():
        outcome(summary, step, "ok", returned=returned)


def end_and_judge(session, summary, out, bm, step, key, after=None):
    """Probe 19's 3.end_basis_change, for one block: EndBasisChange in its own block, its return value kept; a stop if it
    raised. ``after``, when given, makes reads in the same block once EndBasisChange returned (option (b)'s first one),
    recorded and returned (None when not made)."""
    reads = None
    with call_block(session, step):
        t = time.perf_counter()
        end, returned = returning(lambda: bm.EndBasisChange())
        out["calls"][key] = {"result": end, "returned": returned, "s": round(time.perf_counter() - t, 3)}
        rec(step, **out["calls"][key])
        if after is not None and ok(end):
            reads = out["calls"][key]["reads"] = after()
            rec(f"{step}.reads", **reads)
    if not ok(end):
        stop(summary, out, step, "refused", result=end)
    if alive():
        outcome(summary, step, "ok", returned=returned, **({"reads": reads} if reads is not None else {}))
    return reads


def part2_beds(session, case, prediction, summary, out, h):
    """With the solver still held: R-101 removed (2.remove_r101: a stop if the removal raised or R-101 is still listed);
    the beds and the mixer built (2.beds: build_beds_after_basis_change at the predicted volumes, each bed on the set
    through the handle ReactionSets.Add returned; a write that raised is a stop before the release, the read-backs are
    judged in the verdict); then probe 19's window sample before the release (a visible dialog new since the baseline is
    a stop; the sample becomes the window baseline for the release and the rest of part 2)."""
    build = out["build"]
    v1, v2 = prediction["beds"][0]["V_m3"], prediction["beds"][1]["V_m3"]
    with call_block(session, "2.remove_r101"):
        result = remove_reactor(case.Flowsheet.Operations, build)
    ops_after = build["operations_after_remove"]
    if not ok(result):
        stop(summary, out, "2.remove_r101", "refused", result=result)
    if not (isinstance(ops_after, list) and REACTOR not in ops_after):
        stop(summary, out, "2.remove_r101", "R-101 is still listed among the operations" if isinstance(ops_after, list) else "the operations could not be read after the removal",
             operations=ops_after)
    if alive():
        outcome(summary, "2.remove_r101", "removed", returned=build.get("remove R-101 returned"), operations=ops_after)
    with call_block(session, "2.beds"):
        build_beds_after_basis_change(case, h["rset"], v1, v2, build, remove=False)
    if build["refused"]:
        stop(summary, out, "2.beds", f"a write of the beds' build raised: {', '.join(build['refused'])}", refused=build["refused"])
    build["writes_ok"] = writes_ok(build)  # probe 14's, as written: judged in the verdict (part 5's checks)
    if alive():
        outcome(summary, "2.beds", "built", set_names={n: build[n].get("set_name") for n in (BED1, BED2)}, geometry_ok={BED1: build["g1"], BED2: build["g2"]},
                writes_ok=build["writes_ok"])

    # probe 19's: the windows before the release (Win32 only): a dialog (#32770) that reads visible and is new since the
    # baseline taken before the hold (or newly visible) is a stop, with its title and child texts, so that the release is
    # not made while a box stands; any other new window is recorded, never a stop; a failed window read is recorded as
    # failed. When it passes, the sample becomes the window baseline for 2.release and the rest of part 2
    monitor = APP["monitor"]
    label(PRE_RELEASE_WINDOWS)
    windows = monitor.sample()["windows"]
    if isinstance(windows, list):
        appeared = new_windows(windows)
        standing = [w for w in appeared if w.get("class") == DIALOG_CLASS and w.get("visible") is True]
        rec(PRE_RELEASE_WINDOWS, windows_read="ok", standing=standing, other_new_windows=[w for w in appeared if w not in standing])
    else:
        standing = []
        rec(PRE_RELEASE_WINDOWS, windows_read=f"failed: {windows.get('error') if isinstance(windows, dict) else windows!r}", standing=None, other_new_windows=None)
    if standing:
        stop(summary, out, PRE_RELEASE_WINDOWS, "a window stood before the release", windows=standing)
    if isinstance(windows, list):
        APP["baseline_windows"] = windows
        monitor.known = {w.get("hwnd") for w in windows}
        rec(f"{PRE_RELEASE_WINDOWS}.baseline", baseline="this sample: the window baseline for 2.release and the rest of part 2", windows=len(windows))
    else:
        rec(f"{PRE_RELEASE_WINDOWS}.baseline", baseline="the baseline before the hold kept: the window read failed", windows=None)


def part2_release(session, case, summary, out):
    """Probe 19's 3.release: the first release on SRK, with the beds in place, under DEADLINE_S; its write raising, or a
    wait for IsSolving that does not end normally, is a stop; its outcome carries CanSolve's read-back."""
    sql = APP["monitor"].refresh_sql()
    rec("2.release.start", deadline_s=DEADLINE_S, sqlservr=sql)
    with call_block(session, SRK_RELEASE, DEADLINE_S):
        # FIRST EXECUTION: the release with the new package and the new reactor (run 1d's release returned in 28.96 s with
        # the old R-101 not reacting: facts file section 22)
        release = release_guarded(case, "SRK and the two catalytic beds: the first release on SRK")
        rec("2.release", **release)
    if release["put"] != "ok":
        stop(summary, out, SRK_RELEASE, f"the release's write raised: {release['put']}", **release)
    idle = release["idle_s"]
    if not isinstance(idle, (int, float)) or idle < 0:
        why = release.get("wait_error") or ("its polls timed out" if idle == -1.0 else f"idle_s read {idle!r}")
        stop(summary, out, SRK_RELEASE, f"the put returned; the wait for IsSolving did not end: {why}", **release)
    out["release"] = release
    if alive():
        outcome(summary, SRK_RELEASE, "returned", call_s=release["call_s"], idle_s=release["idle_s"], total_s=release["total_s"], can_solve=release["can_solve"])


def part2_sequence(session, case, comps, summary, out, h, originals):
    """After the release (session A4's spec, section 6, P3, steps 1 to 5), each part in its own block:
      2.reads_after_release   (120 s) each bed's set through a fresh handle (bed_set_fresh), the recycles' iterations
                              against their caps, the state, a window sample
      2.after_release         (330 s) probe 14's part 2 after its release: cf.Run(), up to two settle passes, the state
      2.retry                 (330 s) only when T-101 then reads unconverged or its products unknown: the one stated retry,
                              T-101 from its start-up specifications, then on its three final specifications again
      2.after_retry           (330 s) after the retry: up to two settle passes, the state
      2.reads_after_sequence  (120 s) the beds' sets through fresh handles again; the catalytic law through a lookup and
                              through the build's handle, each against the law written (recorded); the beds, the mixer,
                              the operations, the unknown streams, the links, the mixer's balance and the state: the state
                              at the caps, with part 5's checks on it (recorded, never judged)
      2.caps_restored         (330 s) under the hold, probe 11's caps written back (10,000 and 100: orch_decisions_a4_p16.md
                              point 4; the values read before 2.caps' writes recorded beside them), each write logged as
                              it returns and read back (a stop if not), released (FIRST EXECUTION in this state; the
                              release's write raising, or its wait for IsSolving not ending normally, a stop: point 6),
                              T-101 followed up and the settle passes, the state and the caps read
      2.snapshot              (120 s) the snapshot and its effect, taken before the verdict so that a stop keeps them
    The recycles' iterations against their caps are read after every release under the caps (point 4): at the end of each
    block that released under them, and after each settle pass in it (settle's rows, each logged as it is read). Nothing
    here is judged but the caps' write-back and its release; the verdict follows."""
    with call_block(session, "2.reads_after_release"):
        sets = {n: bed_set_fresh(case, n) for n in (BED1, BED2)}
        read = {n: set_read(sets[n]) for n in sets}
        rec("2.reads_after_release.sets", calls=sets, read=read)
        iters = iterations_at_caps(case, CAPS_DURING_PART_2)
        rec("2.reads_after_release.iterations", iterations_at_caps=iters)
        st = safe(lambda: case_state(case, comps))
        rec("2.reads_after_release.state", state=st)
        shown = windows_now()
        reads = {"sets": sets, "set_read": read, "iterations_at_caps": iters, "state": st, "new_windows": shown}
        rec("2.reads_after_release", new_windows=shown)
    out["reads_after_release"] = reads
    if alive():
        outcome(summary, "2.reads_after_release", "read", set_read=read, iterations_at_caps=iters, converged=st.get("converged") if isinstance(st, dict) else None,
                new_windows=shown)

    with call_block(session, "2.after_release", DEADLINE_S):
        end = after_release(case, comps, "SRK and the beds", run_column=True, caps=CAPS_DURING_PART_2)
        end["iterations_at_caps"] = iterations_at_caps(case, CAPS_DURING_PART_2)
        rec("2.after_release", **end)
    first, retry, again = end, None, None
    if alive():
        outcome(summary, "2.after_release", "converged" if end["state"]["converged"] else "not converged", column=end["state"]["column"],
                products_known=end["state"]["products_known"], recycles=end["state"]["recycles"], iterations_at_caps=end["iterations_at_caps"])
        if end["state"]["column"] is not True or end["state"]["products_known"] is not True:
            with call_block(session, "2.retry", DEADLINE_S):
                retry = column_restart(case, "SRK and the beds")  # the stated retry of part 2: one, from the start-up specifications
                retry["iterations_at_caps"] = iterations_at_caps(case, CAPS_DURING_PART_2)
                rec("2.retry", **retry)
            if alive():
                outcome(summary, "2.retry", "converged" if retry.get("converged") else "not converged", iterations_at_caps=retry["iterations_at_caps"])
                with call_block(session, "2.after_retry", DEADLINE_S):
                    again = after_release(case, comps, "SRK and the beds, after the start-up retry", follow_up=False,  # no second column run: one retry
                                          caps=CAPS_DURING_PART_2)
                    again["iterations_at_caps"] = iterations_at_caps(case, CAPS_DURING_PART_2)
                    rec("2.after_retry", **again)
                if alive():
                    outcome(summary, "2.after_retry", "converged" if again["state"]["converged"] else "not converged", column=again["state"]["column"],
                            recycles=again["state"]["recycles"], iterations_at_caps=again["iterations_at_caps"])
    out["sequence"] = {"after_release": first, "retry": retry, "after_retry": again}
    out["retry_ran"] = {"ran": retry is not None, "part": "2" if retry is not None else None}

    with call_block(session, "2.reads_after_sequence"):
        sets2 = {n: bed_set_fresh(case, n) for n in (BED1, BED2)}
        read2 = {n: set_read(sets2[n]) for n in sets2}
        rec("2.reads_after_sequence.sets", calls=sets2, read=read2)
        rpm, rxn, written = h["rpm"], h["rxn"], h["written"]
        found = safe(lambda: rpm.Reactions.Item(CAT_RXN))
        lookup = found if isinstance(found, dict) else "ok"
        law_read = found if lookup != "ok" else safe(lambda: read_kinetic(found))
        law_build = safe(lambda: read_kinetic(rxn))
        law = {"lookup": lookup, "reaction": law_read, "against_written": law_against_written(law_read, written),
               "reaction_build_handle": law_build, "against_written_build_handle": law_against_written(law_build, written)}
        rec("2.reads_after_sequence.law", **law)
        fs = case.Flowsheet
        beds = {n: safe(lambda n=n: bed_reading(fs, comps, n)) for n in (BED1, BED2)}
        mixer = safe(lambda: mixer_reading(fs, comps))
        ops = safe(lambda: names(fs.Operations))
        unknown = safe(lambda: unknown_streams(fs))
        balance = safe(lambda: mixer_balance(fs))
        rec("2.reads_after_sequence.units", beds=beds, mixer=mixer, operations=ops, unknown=unknown, mixer_balance=balance)  # logged at once (design-11)
        st2 = safe(lambda: case_state(case, comps))
        rec("2.reads_after_sequence.state", state_at_the_caps=st2)
        checks_at_caps, links = part5_checks(out["build"], beds, mixer, ops, unknown, balance)
        reads2 = {"sets": sets2, "set_read": read2, "law": law, "beds": beds, "mixer": mixer, "operations": ops, "unknown": unknown, "links": links,
                  "mixer_balance": balance, "state_at_the_caps": st2, "part5_checks_at_the_caps": checks_at_caps}
        rec("2.reads_after_sequence", links=links, part5_checks_at_the_caps=checks_at_caps)
    out["reads_after_sequence"] = reads2
    if alive():
        outcome(summary, "2.reads_after_sequence", "read", set_read=read2, law_same=law["against_written"]["same"], law_same_build_handle=law["against_written_build_handle"]["same"],
                X_own={n: (b.get("X_own") if isinstance(b, dict) else None) for n, b in beds.items()}, part5_checks_at_the_caps=checks_at_caps)

    # orch_decisions_a4_p16.md point 4 (design-5 of the review of 2026-11-28): probe 11's values (10,000; 100) are written
    # back and their read-back judged against them; the caps read before 2.caps' writes are recorded beside them, and
    # whether they were probe 11's (on the hash-pinned probe-11 oracle they are: facts file sections 18 and 20)
    values = {"T-101 MaximumIterations": ORACLE_COLUMN_CAP, **{f"{n} MaximumIterationsValue": ORACLE_RECYCLE_CAP for n in RCYS}}
    probe11_values = isinstance(originals, dict) and all(fl(originals.get(k)) == float(v) for k, v in values.items())
    with call_block(session, "2.caps_restored", DEADLINE_S):
        fs = case.Flowsheet
        cf = fs.Operations.Item(COLUMN).ColumnFlowsheet
        held = hold(case)
        rec("2.caps_restored.hold", can_solve_held=held)
        writes = {}
        for key, owner, member in [("T-101 MaximumIterations", None, "MaximumIterations")] + [(f"{n} MaximumIterationsValue", n, "MaximumIterationsValue") for n in RCYS]:
            writes[key] = try_assign(cf if owner is None else fs.Operations.Item(owner), member, values[key])
            rec("2.caps_restored.write", cap=key, value=values[key], **writes[key])  # each write under the hold logged as it returns (harness-4)
        back = {k: ok(w) and fl(w.get("readback")) is not None and fl(w["readback"]) == float(values[k]) for k, w in writes.items()}
        rec("2.caps_restored.writes", can_solve_held=held, values=values, originals=originals, writes=writes, read_back=back, probe11_values=probe11_values)
        if not all(back.values()):  # under the hold, before the release
            stop(summary, out, "2.caps_restored", "a cap does not read back after its restore", values=values, writes=writes, read_back=back)
        # FIRST EXECUTION: the release after probe 11's caps are written back, on SRK with the beds (its writes verified);
        # judged as part 2's first release is (point 6, design-6: its failure a stop with nothing saved)
        release = release_guarded(case, "probe 11's caps written back")
        released = release["put"] == "ok" and isinstance(release["idle_s"], (int, float)) and release["idle_s"] >= 0
        end = after_release(case, comps, "probe 11's caps written back") if released else None
        if end is not None:
            end["caps"] = caps_read(case)
        rec("2.caps_restored", release=release, **(end or {}))
    out["caps_restored"] = {"values": values, "probe11_values": probe11_values, "can_solve_held": held, "writes": writes, "read_back": back, "release": release,
                            **(end or {})}
    if release["put"] != "ok":
        stop(summary, out, "2.caps_restored", f"the release's write raised: {release['put']}", **release)
    if not released:
        idle = release["idle_s"]
        why = release.get("wait_error") or ("its polls timed out" if idle == -1.0 else f"idle_s read {idle!r}")
        stop(summary, out, "2.caps_restored", f"the put returned; the wait for IsSolving did not end: {why}", **release)
    if alive():
        outcome(summary, "2.caps_restored", "converged" if end["state"]["converged"] else "not converged", values=values, caps=end["caps"], release_s=release["total_s"])

    with call_block(session, "2.snapshot"):
        snap = snapshot(case, comps, "2: SRK and the two catalytic beds at their predicted volumes")
        rec("2.snapshot", converged=snap["converged"], conversion=snap["reactor"].get("conversion"), operations=snap["operations"])
    out.update(snapshot=snap, **effect_on_previous(summary, "2", snap))
    if alive():
        outcome(summary, "2.snapshot", "read", converged=snap["converged"], effect_on_part=out["effect_on_part"])


def part2_verdict(summary, out, h):
    """The verdict of part 2 (orch_decisions_a4_p16.md point 3; session A4's spec, section 6, P3, step 6), on the state
    after probe 11's caps were written back (a verdict under the caps could stop on a cap artefact), no COM call: every
    check evaluated and every failure listed, in this order: (a) each bed's own toluene conversion above BED_REACTS_MIN
    (the snapshot's bed reads); (b) the beds' set reads: right after the write, before the release (set_name), after the
    release and after the sequence (fresh handles), each CAT_SET; (c) part 2's rule on the state after the caps' restore:
    T-101 converged with known products, both recycles Converged (1), no stream unknown; (d) part 5's approved checks
    (part5_checks: probe 14's writes_ok as written, the association, R-101 removed, the three units, the connections, the
    mixer's balance within 1e-6, void fraction 1 and 20 segments on both beds, the outlets known, no stream unknown) on the
    snapshot. Any failure: a stop at 2.verdict naming them all. The same checks on the state at the caps are recorded
    beside them (2.reads_after_sequence), never judged."""
    label("2.verdict")  # no COM call and no deadline
    build, snap = out["build"], out["snapshot"]
    reactor = snap.get("reactor") or {}
    beds = reactor.get("beds") or {}
    failures = []
    conversions = {n: fl((beds.get(n) or {}).get("X_own")) for n in (BED1, BED2)}
    for n, x in conversions.items():
        if x is None or not x > BED_REACTS_MIN:
            failures.append(f"{n} converts {'an unknown fraction' if x is None else format(x, '.3g')} of its feed's toluene, not more than {BED_REACTS_MIN}")
    set_reads = {"before the release": {n: (build.get(n) or {}).get("set_name") for n in (BED1, BED2)},
                 "after the release": (out.get("reads_after_release") or {}).get("set_read") or {},
                 "after the sequence": (out.get("reads_after_sequence") or {}).get("set_read") or {}}
    for when, by_bed in set_reads.items():
        for n in (BED1, BED2):
            if by_bed.get(n) != CAT_SET:
                failures.append(f"{n}'s set reads {by_bed.get(n)!r} {when}, not {CAT_SET!r}")
    st = (out.get("caps_restored") or {}).get("state") or {}
    if not (st.get("column") is True and st.get("products_known") is True):
        failures.append(f"T-101 is not converged with known products after the caps' restore (CfsConverged {st.get('column')!r}, products known {st.get('products_known')!r})")
    for n in RCYS:
        v = (st.get("recycles") or {}).get(n)
        if v != 1:
            failures.append(f"{n} reads {v!r} after the caps' restore, not Converged (1)")
    if st.get("unknown") != []:
        failures.append(f"streams unknown after the caps' restore: {st.get('unknown')!r}")
    balance = balance_in(snap)
    checks, links = part5_checks(build, beds, reactor.get("mixer"), snap.get("operations"), snap.get("unknown_streams"), balance)
    failures += [f"part 5's check {k!r} fails" for k, v in checks.items() if not v]
    verdict = {"failures": failures, "conversions": conversions, "bed_reacts_min": BED_REACTS_MIN, "set_reads": set_reads, "state_after_the_caps_restore": st,
               "part5_checks": checks, "links": links, "mixer_balance": balance, "t101_active": (snap.get("column") or {}).get("active"),
               "part5_checks_at_the_caps": (out.get("reads_after_sequence") or {}).get("part5_checks_at_the_caps")}
    out["verdict"] = verdict
    rec("2.verdict", **verdict)
    if failures:
        stop(summary, out, "2.verdict", "; ".join(failures), failures=failures)
    out["status"] = "completed"
    outcome(summary, "2.verdict", "passed", conversions=conversions, t101_active=verdict["t101_active"])
    return h["package_name"]


# ------------------------------------------------------------------ parts 3 and 4: V-103 and T-101 (probe 14's, under deadlines)
def part3(session, case, comps, summary):
    """V-103 at 2.8 bar (decision 15 (6); probe 14's part 3): VesselPressureDrop = the pressure of V-102's liquid - 280 kPa
    (probe 11 wrote 2090 kPa for 300 kPa). Blocks: 3.v103 (V-102's liquid read, the write under the hold, the release),
    3.after (T-101 followed up, the settle passes, V-103's outlets read) and 3.snapshot."""
    out = begin(summary, "3")
    with call_block(session, "3.v103", DEADLINE_S):
        fs = case.Flowsheet
        S, O = fs.MaterialStreams, fs.Operations
        v103 = O.Item(V103)
        p_in = num(S.Item(V102_LIQUID).Pressure.GetValue("kPa"))
        rec("3.v102_liquid", kPa=p_in)
        if p_in is None or p_in <= V103_P:
            stop(summary, out, "3.v103", f"V-102's liquid reads {p_in} kPa", V102_liquid_kPa=p_in)
        drop = p_in - V103_P
        before = {n: safe(lambda n=n: num(S.Item(n).Pressure.GetValue("kPa"))) for n in V103_OUTLETS}
        held = hold(case)
        rec("3.v103.hold", can_solve_held=held, outlets_before=before)
        try:  # the write logged as it returns, before the release (harness-4); the release only while the process is there
            write = safe(lambda: (v103.VesselPressureDrop.SetValue(drop, "kPa"), "ok")[1])
            rec("3.v103.write", drop_kPa=drop, write=write)
        except Exception as error:
            note_gone(error)
            raise
        finally:
            release = release_held(case, f"V-103 drop {drop:.4f} kPa")
        rec("3.v103", V102_liquid_kPa=p_in, drop_kPa=drop, can_solve_held=held, write=write, outlets_before=before, release=release)
    if alive():
        outcome(summary, "3.v103", "written and released" if ok(write) else "the write did not return", drop_kPa=drop, write=write, release_s=release["total_s"])
    with call_block(session, "3.after", DEADLINE_S):
        end = after_release(case, comps, "V-103 at 2.8 bar")
        outlets = {n: safe(lambda n=n: num(S.Item(n).Pressure.GetValue("kPa"))) for n in V103_OUTLETS}
        feed_P = safe(lambda: num(S.Item(COLUMN_FEED).Pressure.GetValue("kPa")))
        readback = safe(lambda: num(v103.VesselPressureDrop.GetValue("kPa")))  # UNVERIFIED MEMBER (read), logged only
        at_280 = all(fl(p) is not None and abs(fl(p) - V103_P) <= 1e-6 for p in outlets.values())
        rec("3.after", outlets=outlets, at_280=at_280, column_feed_kPa=feed_P, drop_readback=readback, **end)
    if alive():
        outcome(summary, "3.after", "converged" if end["state"]["converged"] else "not converged", outlets=outlets, at_280=at_280)
    with call_block(session, "3.snapshot"):
        snap = snapshot(case, comps, "3: V-103 at 2.8 bar")
        rec("3.snapshot", converged=snap["converged"], conversion=snap["reactor"].get("conversion"))
    out.update(V102_liquid_kPa=p_in, drop_kPa=drop, write=write, drop_readback=readback, outlets=outlets, at_280=at_280, column_feed_kPa=feed_P, end=end, snapshot=snap,
               **effect_on_previous(summary, "3", snap),
               note="Column Feed leaves E-103 30 kPa below V-103, as the oracle's E-103 has it; logged, not changed", status="completed")
    if not (ok(write) and at_280):
        stop(summary, out, "3.v103" if not ok(write) else "3.after", "V-103's outlets do not read 280 kPa", write=write, outlets=outlets)
    if not snap["converged"]:
        stop(summary, out, "3.snapshot", "the flowsheet did not converge with V-103 at 2.8 bar")
    if alive():
        outcome(summary, "3.snapshot", "converged", effect_on_part=out["effect_on_part"])


def recreate_feed(fs, col, cf, tray, e103, stage, t_feed, mode, log=silent):
    """Probe 13's feed re-creation (probe 14's copy): DeleteFeedStream, AddFeedStream at the stage, E-103's ProductStream
    put back, and the 90 C written on the new stream (the specification goes with the deleted stream: probe 8, facts
    section 10). Added (harness-4): ``log`` receives each call's result as it returns (part 4 makes them under the hold
    first)."""
    S = fs.MaterialStreams
    out = {"mode": mode, "stage": stage}

    def got(key, value):
        out[key] = value
        log({"call": key, "result": value})
        return value

    got("delete_feed", safe(lambda: (tray.DeleteFeedStream(cf.FeedStreams.Item(COLUMN_FEED)), "ok")[1]))
    got("stream_left_after_delete", safe(lambda: COLUMN_FEED in names(S)))
    got("column_feed_left_after_delete", safe(lambda: COLUMN_FEED in names(col.AttachedFeeds)))
    got("cf_feed_left_after_delete", safe(lambda: cf.FeedStreams.Item(COLUMN_FEED) is not None))  # an error here says: gone
    if out["stream_left_after_delete"] is True and out["column_feed_left_after_delete"] is True and out["cf_feed_left_after_delete"] is True:
        out["add_feed"] = "not attempted: Column Feed is still there by all three reads, so the delete did not happen"
        out["error"] = "the feed was not re-created"
        got("feed_stages_read_at_once", safe(lambda: names(tray.FeedStages)))
        return out
    got("add_feed", safe(lambda: (tray.AddFeedStream(COLUMN_FEED, stage, False), "ok")[1]))
    feeds = safe(lambda: names(col.AttachedFeeds))
    main = safe(lambda: names(S))
    got("column_feeds", feeds)
    new = None
    if isinstance(main, list) and COLUMN_FEED in main:
        new = COLUMN_FEED
    elif isinstance(feeds, list):
        new = next((f for f in feeds if f.startswith(COLUMN_FEED)), None)
    out["new_feed"] = new
    stream = safe(lambda: S.Item(new)) if new else {"error": "no re-created feed stream found"}
    if isinstance(stream, dict):
        got("error", stream["error"])
    else:
        got("E-103 product", try_assign(e103, "ProductStream", stream))
        got("T", safe(lambda: (stream.Temperature.SetValue(t_feed, "C"), "ok")[1]))
        got("T_readback", safe(lambda: num(stream.Temperature.GetValue("C"))))
    got("feed_stages_read_at_once", safe(lambda: names(tray.FeedStages)))
    return out


def keep_specs(cf, goals_opened):
    """Probe 13's (probe 14's copy): the three active specifications after a resize; re-activated only if the set
    changed, a goal written again only if it reads as another number."""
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
    """Probe 14's: both stage pressures of T-101 written again (a resize can erase one: probe 12), each with its read-back."""
    out = {}
    for key, member, value in (("top", "TopStagePressure", p_top), ("bottom", "BottomStagePressure", p_bottom)):
        out[key] = safe(lambda member=member, value=value: (getattr(tray, member).SetValue(value, "kPa"), "ok")[1])
        out[key + "_readback"] = safe(lambda member=member: num(getattr(tray, member).GetValue("kPa")))
    return out


def part4(session, case, comps, summary):
    """T-101 at 25 stages with the feed at stage 12 (decision 15 (3); probe 14's part 4, as probe 13 resized it on the
    converged case). Blocks: 4.cap (the goals, the feed's temperature and the cap read, the cap written), 4.resize (with
    the solver running), 4.feed (under the hold: the feed re-created, both stage pressures, the specs; the release),
    4.feed_again (only when the feed is not at its stage: the same calls with the solver running), 4.after, 4.cap_restore
    (the cap back to its value as read, the specs read) and 4.snapshot. Probe 14 restored the cap in a finally; here it is
    restored on the way through only: after a stop or an error the case is closed without saving, so its cap no longer
    matters, and a block in a finally would take the label of the block that raised."""
    out = begin(summary, "4")
    with call_block(session, "4.cap"):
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
        rec("4.cap", cap=cap, goals_opened=goals_opened, column_feed_T_C=t_feed)
    if alive():
        outcome(summary, "4.cap", "written" if ok(cap["write"]) else "the write did not return", cap=cap)
    # 1. the resize with the solver running (under the hold HYSYS ignores it: probe 11)
    with call_block(session, "4.resize", DEADLINE_S):
        solver.CanSolve = True
        resize = {"can_solve": safe(lambda: bool(solver.CanSolve)), "trays_before": safe(lambda: plain(tray.NumberOfTrays)), "feed_before": safe(lambda: names(tray.FeedStages))}
        t = time.perf_counter()
        resize.update(try_assign(tray, "NumberOfTrays", STAGES))
        resize["call_s"] = round(time.perf_counter() - t, 3)
        rec("4.resize.write", **resize)  # logged as it returns, before the wait for the solve that follows it
        resize["idle_s"] = wait_idle(solver)
        resize["feed_after_resize"] = safe(lambda: names(tray.FeedStages))
        resize["cap_after"] = safe(lambda: plain(cf.MaximumIterations))
        if fl(resize["cap_after"]) != float(COLUMN_CAP):
            resize["cap_written_again"] = try_assign(cf, "MaximumIterations", COLUMN_CAP)
        resized = fl(resize["readback"]) == float(STAGES)
        rec("4.resize", **resize, accepted=resized, cap=cap, goals_opened=goals_opened, column_feed_T_C=t_feed)
    if not resized or t_feed is None:
        stop(summary, out, "4.resize", f"NumberOfTrays = {STAGES} reads {resize['readback']} (or Column Feed's temperature is unknown)", readback=resize["readback"],
             column_feed_T_C=t_feed)
    if alive():
        outcome(summary, "4.resize", "accepted", trays=resize["readback"], idle_s=resize["idle_s"], feed_after_resize=resize["feed_after_resize"])
    # 2. under the hold (probe 8 moved a feed so): the feed re-created at stage 12, both stage pressures, the specs.
    #    FIRST EXECUTION: straight after the resize, before the column has run (probe 13 ran it first, as an extra)
    with call_block(session, "4.feed", DEADLINE_S):
        held = hold(case)
        rec("4.feed.hold", can_solve_held=held)
        try:  # each call logged as it returns, before the release (harness-4); the release only while the process is there
            feed = [recreate_feed(fs, col, cf, tray, e103, FEED_STAGE, t_feed, "solver held, straight after the resize (probe 13 ran the column first)",
                                  log=lambda entry: rec("4.feed.call", **entry))]
            pressures = write_pressures(tray, P_TOP, P_BOTTOM)
            rec("4.feed.pressures", pressures=pressures)
            kept = keep_specs(cf, goals_opened)
            rec("4.feed.specs", specs=kept)
        except Exception as error:
            note_gone(error)
            raise
        finally:
            release = release_held(case, f"T-101 at {STAGES} stages")
        stages_now = safe(lambda: names(tray.FeedStages))
        rec("4.feed", can_solve_held=held, feed=feed, pressures=pressures, specs=kept, release=release, feed_stages=stages_now)
    if alive():
        outcome(summary, "4.feed", "at its stage" if stages_now == FEED_TARGET else f"the feed reads {stages_now}", feed_stages=stages_now, release_s=release["total_s"])
    again = None
    if stages_now != FEED_TARGET:  # probe 13's second path: the same calls with the solver running, as probe 11 made them
        with call_block(session, "4.feed_again", DEADLINE_S):
            feed.append(recreate_feed(fs, col, cf, tray, e103, FEED_STAGE, t_feed, "solver running (as probe 11 made the calls)",
                                      log=lambda entry: rec("4.feed_again.call", **entry)))
            again = release_held(case, "the feed re-created with the solver running")
            stages_now = safe(lambda: names(tray.FeedStages))
            rec("4.feed_again", feed=feed[-1], release=again, feed_stages=stages_now)
        if alive():
            outcome(summary, "4.feed_again", "at its stage" if stages_now == FEED_TARGET else f"the feed reads {stages_now}", feed_stages=stages_now)
    with call_block(session, "4.after", DEADLINE_S):
        end = after_release(case, comps, f"T-101 at {STAGES} stages")
        rec("4.after", **end)
    if alive():
        outcome(summary, "4.after", "converged" if end["state"]["converged"] else "not converged", column=end["state"]["column"], recycles=end["state"]["recycles"])
    with call_block(session, "4.cap_restore"):
        if fl(cap.get("read")) is not None:  # the cap back to its value as read at the part's start (10,000 after part 2's restore)
            cap["restore"] = try_assign(cf, "MaximumIterations", cap["read"])
            rec("4.cap_restore.write", restore=cap["restore"])  # logged as it returns
        specs_after = {"active": safe(lambda: names(cf.ActiveSpecifications)), "goals": {n: safe(lambda n=n: plain(specs.Item(n).GoalValue)) for n in THREE_SPECS}}
        rec("4.stages", can_solve_held=held, feed=feed, feed_stages=stages_now, at_target=stages_now == FEED_TARGET, pressures=pressures, specs=kept, specs_after=specs_after,
            release=release, release_again=again, cap=cap, **end)
    if alive():
        outcome(summary, "4.cap_restore", "restored" if ok(cap.get("restore")) else f"not restored ({cap.get('restore')})", cap=cap, specs_active=specs_after["active"])
    with call_block(session, "4.snapshot"):
        snap = snapshot(case, comps, f"4: T-101 at {STAGES} stages")
        rec("4.snapshot", converged=snap["converged"], conversion=snap["reactor"].get("conversion"), trays=snap["column"]["trays"], feed_stages=snap["column"]["feed_stages"])
    probe13 = load_probe13_row()
    rf, duties = snap["column"]["reflux"], snap["duties_kW"]
    mine = {"L_over_D": rf.get("L_over_D"), "L_over_D_plus_vent": rf.get("L_over_D_plus_vent"), "Q-Condenser_kW": duties.get("Q-Condenser"),
            "Q-Reboiler_kW": duties.get("Q-Reboiler"), "purity": (snap["column"]["specs"].get("Benzene Purity") or {}).get("current"),
            "recovery": (snap["column"]["specs"].get("Benzene Recovery") or {}).get("current"), "conversion": snap["reactor"].get("conversion"),
            "feed_stages": snap["column"]["feed_stages"]}
    against = {"note": "probe 13's 25-stage row (Peng-Robinson, V-103 at 3.0 bar) beside this one (SRK, V-103 at 2.8 bar): [probe 13, this run]"}
    against.update({k: [probe13.get(k), mine[k]] for k in PROBE13_KEYS} if "error" not in probe13 else {"probe13": probe13})
    out.update(resize=resize, feed=feed, feed_stages=stages_now, pressures=pressures, specs=kept, cap=cap, end=end, snapshot=snap,
               **effect_on_previous(summary, "4", snap), probe13_25_stages=against, status="completed")
    specs_kept = isinstance(specs_after["active"], list) and set(specs_after["active"]) == set(THREE_SPECS)
    if stages_now != FEED_TARGET or not specs_kept or not ok(cap.get("restore")):
        where = ("4.feed_again" if again is not None else "4.feed") if stages_now != FEED_TARGET else "4.cap_restore"
        stop(summary, out, where, f"the feed reads {stages_now}, the active specs {specs_after['active']}, the cap restore {cap.get('restore')}",
             feed_stages=stages_now, specs_active=specs_after["active"], cap=cap)
    if not snap["converged"]:
        stop(summary, out, "4.snapshot", f"the flowsheet did not converge at {STAGES} stages")
    if alive():
        outcome(summary, "4.snapshot", "converged", effect_on_part=out["effect_on_part"])


# ------------------------------------------------------------------ part 6: each bed to 655 C at its exit (probe 14's, under deadlines)
def open_loop(session, summary, case, comps):
    """Both recycles held as fixed feeds (run plan, part 6; probe 14's): IsIgnored = True, which made a recycle's product
    act as a fixed feed in probe 11 (with the estimate specified before the first solve). FIRST EXECUTION: on a recycle
    that has converged (here with the two beds in place). When the release leaves a product unknown, its values read
    before are written on it as probe 11 wrote the estimates (T, P, flow, composition), and released again. Blocks:
    6.ignore, and 6.respecify only when a product was lost and can be written again; the reads that judge the hold are
    made in the last of the two. Returns (the record, the label of the block whose reads judge the hold)."""
    def held_reads(fs, S, out, reactor_feeds):  # probe 14's reads that judge the hold
        out["recycles"] = {n: recycle_state(fs, n) for n in RCYS}
        out["unknown"] = safe(lambda: unknown_streams(fs))
        feeds_now = {n: stream_state(S.Item(n), comps) for n in (HEATED, QUENCH)}
        drift = {}
        for n in (HEATED, QUENCH):
            a, b = reactor_feeds[n], feeds_now[n]
            drift[n] = {c: (fl(b["flows_kgmole_h"].get(c)) or 0.0) - (fl(a["flows_kgmole_h"].get(c)) or 0.0) for c in comps} if known_state(a) and known_state(b) else None
        out["reactor_feed_drift_kgmole_h"] = drift
        out["held"] = (all(isinstance(r, dict) and r.get("convergence") == 2 for r in out["recycles"].values()) and out["unknown"] == []
                       and all(d is not None for d in drift.values()))

    with call_block(session, "6.ignore", DEADLINE_S):
        fs = case.Flowsheet
        S, O = fs.MaterialStreams, fs.Operations
        before = {n: stream_state(S.Item(t), comps) for n, t in TEARS.items()}
        recycles_before = recycle_flags(fs)  # the state the ignore is made in (the first-execution record names it)
        reactor_feeds = {n: stream_state(S.Item(n), comps) for n in (HEATED, QUENCH)}
        rec("6.ignore.before", tears_before=before, recycles_before=recycles_before, reactor_feeds=reactor_feeds)
        held = hold(case)
        rec("6.ignore.hold", can_solve_held=held)
        try:  # each write logged as it returns, before the release (harness-4); the release only while the process is there
            # FIRST EXECUTION: IsIgnored = True on a recycle that has converged
            ignore = {}
            for n in RCYS:
                ignore[n] = try_assign(O.Item(n), "IsIgnored", True)
                rec("6.ignore.write", recycle=n, **ignore[n])
        except Exception as error:
            note_gone(error)
            raise
        finally:
            release = release_held(case, "both recycles ignored")
        after = {n: stream_state(S.Item(t), comps) for n, t in TEARS.items()}
        out = {"tears_before": before, "recycles_before": recycles_before, "can_solve_held": held, "ignore": ignore, "release": release, "tears_after": after,
               "respecified": None}
        lost = [n for n in RCYS if not known_state(after[n])]
        writable = bool(lost) and all(known_state(before[n]) and fl(before[n]["F_kgmole_h"]) > 0 for n in lost)
        if lost and not writable:
            out["respecified"] = {"lost": lost, "writes": None, "why": "a lost tear did not read known values before the ignore, so there is nothing to write"}
        if not writable:
            held_reads(fs, S, out, reactor_feeds)
        rec("6.ignore", **out, lost=lost)
    if alive():
        outcome(summary, "6.ignore", "ignored and released" if all(ok(w) for w in ignore.values()) else "a write did not return", lost=lost, recycles_before=recycles_before)
    if writable:
        with call_block(session, "6.respecify", DEADLINE_S):
            held2 = hold(case)
            rec("6.respecify.hold", can_solve_held=held2)
            try:  # each tear's writes logged as they return, before the release (harness-4)
                written = {}
                for n in lost:
                    s, b = S.Item(TEARS[n]), before[n]
                    x = [b["flows_kgmole_h"][c] / b["F_kgmole_h"] for c in comps]
                    written[n] = {"T": safe(lambda s=s, b=b: (s.Temperature.SetValue(b["T_C"], "C"), "ok")[1]), "P": safe(lambda s=s, b=b: (s.Pressure.SetValue(b["P_kPa"], "kPa"), "ok")[1]),
                                  "F": safe(lambda s=s, b=b: (s.MolarFlow.SetValue(b["F_kgmole_h"], "kgmole/h"), "ok")[1]),
                                  "x": safe(lambda s=s, x=x: (s.ComponentMolarFraction.SetValues(x, ""), "ok")[1])}
                    rec("6.respecify.write", recycle=n, tear=TEARS[n], writes=written[n])
            except Exception as error:
                note_gone(error)
                raise
            finally:
                release2 = release_held(case, "the tear values written again")
            out["respecified"] = {"lost": lost, "can_solve_held": held2, "writes": written, "release": release2,
                                  "tears_after": {n: stream_state(S.Item(t), comps) for n, t in TEARS.items()}}
            held_reads(fs, S, out, reactor_feeds)
            rec("6.respecify", **out["respecified"], held=out["held"])
        if alive():
            outcome(summary, "6.respecify", "written again and released", lost=lost)
    return out, ("6.respecify" if writable else "6.ignore")


def length_at(session, summary, case, comps, name, length, hist, text, prefix, closed=False):
    """One point of a bracketed search (probe 14's, from probe 11's x_at), in its own block (<prefix>.<n>, DEADLINE_S):
    the tube length written under the hold and released, T-101 followed up as E1 does, the exit read; logged at once. An
    exit that reads unknown is a stop (probe 14's). A point of the closed loop (``closed``: the sweeps) is usable only when
    both recycles read Converged (1) after it (orch_decisions_a4_p16.md point 4): an unusable point is recorded ("usable":
    False) and raises Unusable, so that it enters no arithmetic. Returns T_exit - 655 C."""
    where = f"{prefix}.{len(hist) + 1}"
    with call_block(session, where, DEADLINE_S):
        fs = case.Flowsheet
        op = fs.Operations.Item(name)
        held = hold(case)
        try:  # the write logged as it returns, before the release (harness-4); the release only while the process is there
            # FIRST EXECUTION (on the beds of R-101): TubeLengthValue
            logged_write("6.point.write", lambda: setattr(op, "TubeLengthValue", length), block=where, bed=name, L_m=length, can_solve_held=held)
        finally:
            timing = release_held(case, f"{text}: L {length:.5f} m")
        run = column_follow_up(case, text)
        t = exit_temperature(case, name)
        row = {"block": where, "L_written": length, "L_readback": safe(lambda: num(op.TubeLengthValue)), "V_m3": safe(lambda: num(op.TotalVolume.GetValue("m3"))),
               "T_exit_C": t, "can_solve_held": held, **timing, "column_run": None if run is None else {k: run.get(k) for k in ("s", "converged", "iterations")},
               "recycles": recycle_flags(fs), "recycle_iterations": {n: safe(lambda n=n: plain(fs.Operations.Item(n).IterationNumberValue)) for n in RCYS},
               "conversion": safe(lambda: conversion(case, comps))}
        if closed:
            row["usable"] = all(v == 1 for v in row["recycles"].values())
        hist.append(row)
        rec("6.point", **row)
    if t is None:
        stop(summary, summary["part_6"], where, f"the exit of {name} reads unknown at L {length:.5f} m")
    if closed and not row["usable"]:
        raise Unusable(where)
    return t - T_MAX_C


def tune_bed(session, summary, case, comps, name, lo, hi, text, prefix, tol=TUNE_TOL_K, closed=False):
    """Probe 11's tune_volume on the exit temperature (probe 14's): Illinois (bracketed regula falsi) on T_exit(L) - 655
    C, with the bracket widened up to four times (x0.8 below, x1.25 above) when it does not hold the target; the best
    point is written again at the end if the last one is not it. Each point in its own block (<prefix>.<n>). In the
    closed loop (``closed``: the sweeps), stricter (orch_decisions_a4_p16.md point 4): an unusable point ends the search
    at once, so that it moves no bracket, and it is never the best point; the best usable point is then written again,
    and the result names the point ("unusable"), on which the sweeps end."""
    hist = []
    f_lo = f_hi = None
    widened, met, unusable = 0, False, None
    try:
        f_lo = length_at(session, summary, case, comps, name, lo, hist, text, prefix, closed)
        f_hi = length_at(session, summary, case, comps, name, hi, hist, text, prefix, closed)
        while f_lo * f_hi > 0 and widened < EXPANSIONS:
            widened += 1
            if f_lo > 0:  # both too hot: shorter
                hi, f_hi = lo, f_lo
                lo = lo * 0.8
                f_lo = length_at(session, summary, case, comps, name, lo, hist, text, prefix, closed)
            else:  # both too cold: longer
                lo, f_lo = hi, f_hi
                hi = hi * 1.25
                f_hi = length_at(session, summary, case, comps, name, hi, hist, text, prefix, closed)
        if f_lo * f_hi <= 0:
            if abs(f_lo) < tol or abs(f_hi) < tol:
                met = True
            side = 0
            for _ in range(TUNE_TRIES):
                if met or f_hi == f_lo:
                    break
                L = (lo * f_hi - hi * f_lo) / (f_hi - f_lo)
                f = length_at(session, summary, case, comps, name, L, hist, text, prefix, closed)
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
    except Unusable as point:
        unusable = str(point)
    # orch_decisions_a4_p16.md point 4: the best point among the usable ones only (an open-loop point is always usable)
    usable_points = [h for h in hist if h.get("usable", True)]
    if usable_points:
        best = min(usable_points, key=lambda h: abs(h["T_exit_C"] - T_MAX_C))
        if best is not hist[-1]:
            try:
                length_at(session, summary, case, comps, name, best["L_written"], hist, f"{text} (the best point written again)", prefix, closed)
            except Unusable as point:
                unusable = unusable or str(point)
    final = hist[-1]
    return {"bed": name, "label": text, "met": unusable is None and final.get("usable", True) and abs(final["T_exit_C"] - T_MAX_C) < tol, "tolerance_K": tol,
            "bracketed": f_lo is not None and f_hi is not None and f_lo * f_hi <= 0, "widened": widened, "L_m": final["L_written"], "V_from_L_m3": bed_volume(final["L_written"]),
            "V_read_m3": final.get("V_m3"), "T_exit_C": final["T_exit_C"], "solves": len(hist), "usable_points": len(usable_points), "unusable": unusable,
            "why": None if unusable is None else f"unusable point {unusable}: the search ended there", "last_label": final["block"], "history": hist}


def lengths_at(session, summary, case, comps, lengths, hist, text, prefix):
    """One point of the closed-loop search (probe 14's), in its own block (<prefix>.<n>, DEADLINE_S): both tube lengths
    written under one hold and released, T-101 followed up as E1 does, both exits read; logged at once. An exit that reads
    unknown is a stop. A point whose recycles do not both read Converged (1) is not usable (orch_decisions_a4_p16.md point
    4): recorded ("usable": False) and Unusable raised, so that it enters no arithmetic. Returns [T1 - 655, T2 - 655]."""
    where = f"{prefix}.{sum(1 for h in hist if 'T_exit_C' in h) + 1}"
    with call_block(session, where, DEADLINE_S):
        fs = case.Flowsheet
        O = fs.Operations
        held = hold(case)
        try:  # each write logged as it returns, before the release (harness-4); the release only while the process is there
            for bed, L in lengths.items():
                logged_write("6.point.write", lambda bed=bed, L=L: setattr(O.Item(bed), "TubeLengthValue", L), block=where, bed=bed, L_m=L, can_solve_held=held)
        finally:
            timing = release_held(case, f"{text}: L {', '.join(f'{v:.5f}' for v in lengths.values())} m")
        run = column_follow_up(case, text)
        exits = {bed: exit_temperature(case, bed) for bed in (BED1, BED2)}
        row = {"block": where, "L_written": dict(lengths), "L_readback": {bed: safe(lambda bed=bed: num(O.Item(bed).TubeLengthValue)) for bed in (BED1, BED2)}, "T_exit_C": exits,
               "can_solve_held": held, **timing, "column_run": None if run is None else {k: run.get(k) for k in ("s", "converged", "iterations")},
               "recycles": recycle_flags(fs), "recycle_iterations": {n: safe(lambda n=n: plain(O.Item(n).IterationNumberValue)) for n in RCYS},
               "conversion": safe(lambda: conversion(case, comps))}
        row["usable"] = all(v == 1 for v in row["recycles"].values())
        hist.append(row)
        rec("6.point", **row)
    if None in exits.values():
        stop(summary, summary["part_6"], where, f"a bed exit reads unknown at {lengths}")
    if not row["usable"]:
        raise Unusable(where)
    return [exits[BED1] - T_MAX_C, exits[BED2] - T_MAX_C]


def tune_both(session, summary, case, comps, text, prefix="6.both"):
    """Probe 14's AMENDMENT: both exits to 655 C in the closed loop, where they are coupled through the toluene recycle (a
    longer bed 2 raises the conversion, less toluene comes back, and bed 1 runs cooler), so one bed at a time does not
    settle: Broyden's method on (L1, L2) -> (T1 - 655, T2 - 655), its first Jacobian by forward differences (2 % of L1,
    4 % of L2), each step held within 10 % of the lengths, the Jacobian estimated again when a step does not reduce the
    larger error. Stops when both exits are within CLOSED_TOL_K or after CLOSED_SOLVES solves; the best point is written
    again at the end if the last one is not it. The lengths are read in their own block (<prefix>.0), each point in its
    own (<prefix>.<n>). Stricter (orch_decisions_a4_p16.md point 4): an unusable point ends the search at once (no
    Jacobian column, no Broyden update) and is never the best point; "met" is then False with the point named
    ("unusable", "why"), and part 6 hands over to the sweeps."""
    hist = []
    with call_block(session, f"{prefix}.0"):
        O = case.Flowsheet.Operations
        x = [num(O.Item(BED1).TubeLengthValue), num(O.Item(BED2).TubeLengthValue)]
        rec("6.both.start", block=f"{prefix}.0", lengths=x)
    if None in x:
        stop(summary, summary["part_6"], f"{prefix}.0", "a bed's tube length reads unknown", lengths=x)

    def at(v):
        return lengths_at(session, summary, case, comps, {BED1: v[0], BED2: v[1]}, hist, text, prefix)

    def jacobian(v, f):
        cols = []
        for i, frac in ((0, 0.02), (1, 0.04)):
            h = frac * v[i]
            w = list(v)
            w[i] += h
            fw = at(w)
            cols.append([(fw[0] - f[0]) / h, (fw[1] - f[1]) / h])
        return [[cols[0][0], cols[1][0]], [cols[0][1], cols[1][1]]]  # J[row = exit][column = length]

    jac, refreshed, unusable = None, 0, None
    try:
        f = at(x)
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
    except Unusable as point:
        unusable = str(point)
        hist.append({"error": f"an unusable point ({point}): the search ends, and the sweeps follow"})
    points = [h for h in hist if "T_exit_C" in h]
    # orch_decisions_a4_p16.md point 4: the best point among the usable ones only
    usable_points = [h for h in points if h.get("usable", True)]
    if usable_points:
        best = min(usable_points, key=lambda h: max(abs(t - T_MAX_C) for t in h["T_exit_C"].values()))
        if best is not points[-1]:
            try:
                lengths_at(session, summary, case, comps, best["L_written"], hist, f"{text} (the best point written again)", prefix)
            except Unusable as point:
                unusable = unusable or str(point)
    final = [h for h in hist if "T_exit_C" in h][-1]
    err_K = max(abs(t - T_MAX_C) for t in final["T_exit_C"].values())
    return {"label": text, "met": unusable is None and final.get("usable", True) and err_K < CLOSED_TOL_K, "max_error_K": err_K, "L_m": final["L_written"],
            "V_from_L_m3": {n: bed_volume(v) for n, v in final["L_written"].items()}, "T_exit_C": final["T_exit_C"],
            "solves": len([h for h in hist if "T_exit_C" in h]), "jacobians": refreshed, "usable_points": len(usable_points), "unusable": unusable,
            "why": None if unusable is None else f"unusable point {unusable}: the search ended there and hands over to the sweeps", "last_label": final["block"],
            "history": hist}


def bracket_for(session, summary, case, comps, name, prefix, around=None, half=0.05):
    """Probe 14's: the search's first bracket: the reactor module's length for 655 C at the bed's inlet as HYSYS reads
    it (W10: the starting volume of C2's sizing rule), with the current length, widened by ``half`` on each side. Its
    reads in their own block (<prefix>.0); no starting length is a stop there."""
    rx, reaction = module()
    with call_block(session, f"{prefix}.0"):
        S = case.Flowsheet.MaterialStreams
        inlet = stream_state(S.Item({BED1: HEATED, BED2: BED2_IN}[name]), comps)
        current = num(case.Flowsheet.Operations.Item(name).TubeLengthValue) if around is None else around
        rec("6.bracket", block=f"{prefix}.0", bed=name, inlet=inlet, current_L_m=current)
    guess = None
    if known_state(inlet):
        try:
            guess = bed_length(volume_for_655(rx, reaction, to_stream(rx, inlet)))
        except (ValueError, ArithmeticError) as error:
            rec("6.module_refused", bed=name, error=err(error))
    points = [p for p in (guess, current) if p is not None and p > 0]
    if not points:
        stop(summary, summary["part_6"], f"{prefix}.0", f"no starting length for {name}", inlet=inlet, current_L_m=current)
    return min(points) * (1.0 - half), max(points) * (1.0 + half), {"module_L_m": guess, "current_L_m": current, "inlet": inlet}


def close_recycles(session, case, comps):
    """Probe 11's close_recycles (probe 14's): RCY-1, then RCY-2 (W16.10), each by IsIgnored = False under the hold and a
    release, with T-101 followed up and the recycles given their extra passes; each in its own block (6.close.<recycle>,
    DEADLINE_S)."""
    steps = []
    for name in RCYS:
        with call_block(session, f"6.close.{name}", DEADLINE_S):
            fs = case.Flowsheet
            held = hold(case)
            try:  # the write logged as it returns, before the release (harness-4); the release only while the process is there
                write = try_assign(fs.Operations.Item(name), "IsIgnored", False)
                rec("6.close.write", recycle=name, can_solve_held=held, **write)
            except Exception as error:
                note_gone(error)
                raise
            finally:
                t = release_held(case, f"close {name}")
            end = after_release(case, comps, f"close {name}")
            steps.append({"recycle": name, "can_solve_held": held, "write": write, **t, "recycle_state": recycle_state(fs, name), **end,
                          "exits": {n: safe(lambda n=n: exit_temperature(case, n)) for n in (BED1, BED2)}})
            rec("6.close", **steps[-1])
    return steps


def sweeps(session, summary, case, comps, tunes):
    """Probe 14's: the plan's way of the closed-loop re-tune, the fallback when Broyden's method fails: bed 1, then bed 2,
    each by the bracketed search on its own exit (to CLOSED_TOL_K, the low end of the loop's derived exit noise, so a
    bed's search may end on its budget), at most SWEEPS times, until both exits are within GUARD_TOL_K, which decides.
    The exits after each sweep are read in their own block (6.sweep.<k>.exits). Stricter (orch_decisions_a4_p16.md point
    4): a bracketed search that ends on an unusable point ends the sweeps; part 6's 0.05 K check then decides."""
    rows = []
    for k in range(SWEEPS):
        ended = None
        for name in (BED1, BED2):
            prefix = f"6.sweep.{k + 1}.{BED_TAGS[name]}"
            lo, hi, start = bracket_for(session, summary, case, comps, name, prefix, half=0.02)
            res = tune_bed(session, summary, case, comps, name, lo, hi, f"closed loop, sweep {k + 1}, {name}", prefix, tol=CLOSED_TOL_K, closed=True)
            res["start"] = start
            rec("6.tune", **res)
            tunes.append(res)
            if res["unusable"]:
                ended = res["unusable"]
                break
        with call_block(session, f"6.sweep.{k + 1}.exits"):
            exits = {n: exit_temperature(case, n) for n in (BED1, BED2)}
            rec("6.sweep", sweep=k + 1, exits=exits, ended_by_unusable_point=ended)
        rows.append({"sweep": k + 1, "exits": exits, "ended_by_unusable_point": ended})
        if ended or all(e is not None and abs(e - T_MAX_C) <= GUARD_TOL_K for e in exits.values()):
            break
    return rows


def part6(session, case, comps, summary):
    """Each bed to 655 C at its exit (run plan, part 6; probe 14's): the recycles held as fixed feeds, each bed tuned in
    this open loop, RCY-1 then RCY-2 closed, both beds tuned again in the closed loop (AMENDMENT: Broyden's method on both
    lengths, the plan's bed-by-bed sweeps as its fallback; stricter, orch_decisions_a4_p16.md point 4: a closed-loop
    point whose recycles are not both Converged is not used, ends Broyden's search, which hands over to the sweeps, and
    ends the sweeps). The end: 6.after (T-101 followed up, the settle passes, both exits read) and 6.snapshot; both exits
    within 0.05 K of 655 C and the loop converged, else a stop."""
    out = begin(summary, "6")
    loop, where = open_loop(session, summary, case, comps)
    rec("6.open_loop", **loop)
    out["open_loop"] = loop
    if not loop["held"]:
        stop(summary, out, where, "the recycles could not be held as fixed feeds (the log has the reads); a closed-loop tune alone is not the approved protocol")
    tunes = []
    for name in (BED1, BED2):  # open loop: bed 1 first, then bed 2 (whose inlet bed 1 sets)
        prefix = f"6.open.{BED_TAGS[name]}"
        lo, hi, start = bracket_for(session, summary, case, comps, name, prefix)
        res = tune_bed(session, summary, case, comps, name, lo, hi, f"open loop, {name}", prefix)
        res["start"] = start
        rec("6.tune", **res)
        tunes.append(res)
        if not res["met"]:
            out.update(tunes=tunes)
            stop(summary, out, res["last_label"], f"{name}'s exit did not reach 655 C within {TUNE_TOL_K} K in the open loop ({res['T_exit_C']} C)")
    out["open_loop_lengths_m"] = {t["bed"]: t["L_m"] for t in tunes}
    closing = close_recycles(session, case, comps)
    out["closing"] = closing
    if not all(s["state"]["converged"] for s in closing[-1:]):
        out.update(tunes=tunes)
        stop(summary, out, f"6.close.{RCYS[-1]}", "the flowsheet did not converge once RCY-1 and RCY-2 were closed", state=closing[-1]["state"])
    both = tune_both(session, summary, case, comps, "closed loop, both beds")
    rec("6.tune_both", **both)
    tunes.append(both)
    fallback = None
    if both["unusable"] or (not both["met"] and both["max_error_K"] > GUARD_TOL_K):
        fallback = sweeps(session, summary, case, comps, tunes)
    with call_block(session, "6.after", DEADLINE_S):
        end = after_release(case, comps, "closed loop tuned")
        exits = {n: exit_temperature(case, n) for n in (BED1, BED2)}
        rec("6.closed", exits=exits, met=both["met"], solves=both["solves"], unusable=both["unusable"], fallback_sweeps=fallback, **end)
    if alive():
        outcome(summary, "6.after", "converged" if end["state"]["converged"] else "not converged", exits=exits)
    with call_block(session, "6.snapshot"):
        snap = snapshot(case, comps, "6: both beds at 655 C in the closed loop")
        rec("6.snapshot", converged=snap["converged"], conversion=snap["reactor"].get("conversion"))
    out.update(tunes=[{k: v for k, v in t.items() if k != "history"} for t in tunes], histories=[t["history"] for t in tunes], fallback_sweeps=fallback,
               exits=exits, end=end, snapshot=snap, status="completed")
    within = all(e is not None and abs(e - T_MAX_C) <= GUARD_TOL_K for e in exits.values())
    if not (within and end["state"]["converged"]):
        stop(summary, out, "6.after", f"the closed loop ends with the exits at {exits} and converged {end['state']['converged']}", exits=exits)
    if alive():
        outcome(summary, "6.snapshot", "read", converged=snap["converged"], exits=exits)


# ------------------------------------------------------------------ part 7: guard, the law once more, save (probe 14's, under deadlines)
def caps_in(snap):
    """The caps as a snapshot read them: T-101's MaximumIterations and both recycles' MaximumIterationsValue."""
    return {"T-101 MaximumIterations": (snap.get("column") or {}).get("cap"),
            **{f"{n} MaximumIterationsValue": ((snap.get("recycles") or {}).get(n) or {}).get("max") for n in RCYS}}


def guard(snap, package_name, prediction=None):
    """The oracle is saved only in the state D1 will be held to (probe 14's guard, probe 11's for the basis of decision
    15): both exits at 655 C, the substitution's connections and the mixer's mass balance (run 3's invariant), each
    bed's volume within V_SANITY of its prediction, the void fraction and set, T-101 at 25 stages on its three specs,
    both recycles converged at sensitivity 1, no stream unknown, SRK, V-103 at 280 kPa, V-101 Vent at no flow. Added
    (orch_decisions_a4_p16.md point 4): T-101's MaximumIterations at 10,000 and both recycles' MaximumIterationsValue at
    100, as read back."""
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
    caps = caps_in(snap)
    if fl(caps["T-101 MaximumIterations"]) != float(ORACLE_COLUMN_CAP):
        problems.append(f"T-101's MaximumIterations reads {caps['T-101 MaximumIterations']!r}, not {ORACLE_COLUMN_CAP}")
    for n in RCYS:
        v = caps[f"{n} MaximumIterationsValue"]
        if fl(v) != float(ORACLE_RECYCLE_CAP):
            problems.append(f"{n}'s MaximumIterationsValue reads {v!r}, not {ORACLE_RECYCLE_CAP}")
    return problems


def read_inventory(session):
    """P9 (orchestrator, 2026-11-28, decided in auto mode for Haochen's confirmation, asked for by run 2's session): the
    open case read by D0's own read-only reader, sketch2sim.optim.completion_exec.read_case (its log receives each read as
    it returns: records "7.inventory.read"), and its structure_operations, the shape of d0_record.json's
    structure_operations (each operation by its HYSYS name with type, feeds, products, energy and ports); beside it the
    material and energy stream names, the components and the package as read_case returns them. A read that raises (a
    COM error, or D0's CompletionError, e.g. a TypeName D0 knows no ports for) is recorded as {"error": ...} in both keys
    and is not a stop; a stop and the session's error (a deadline) pass through. The reads are D0's: their COM members
    are those of completion_exec's MEMBERS table, read here on the oracle's case before its save. FIRST EXECUTION (com-1
    of the review of 2026-11-28) on this case: the port gets that MEMBERS marks first_execution, T-101's
    TopVapourProduct, TopLiquidProduct, TopWaterProduct and BtmLiquidProduct and LiquidProduct on V-101, V-102 and V-103
    (VapourProduct on an empty port too); each operation's gets as D0 kept them (``gets``: "stream <name>", "None" or
    "raised ...") go into the record's first_executions when the operation's read completes; a stall in them is a
    deadline (exit 8, nothing saved). A get on an empty port may raise a COM error, as run 2's did on the fork's build
    (facts file section 23: T-101's TopWaterProduct, empty here too): D0's _place_side records it in the gets as raised
    and places the port by elimination, as empty, so the read goes on and the inventory completes. A get that raises on
    an occupied port, or stalls, makes D0 raise CompletionError for that operation, and that error, which names the
    unread ports but not their errors, is then the read's recorded error (com_docs-2 of the review's pass 2b)."""
    from sketch2sim.optim.completion_exec import read_case, structure_operations

    def logged(event, record):  # completion_exec's Log: log(event, record), one record per read as it returns
        rec("7.inventory.read", event=event, **record)

    try:
        reading = read_case(session, log=logged)
    except Exception as error:
        if passes_through(error):
            raise
        note_gone(error)
        failed = {"error": f"{type(error).__name__}: {err(error)}"}
        return {"structure_operations": failed, "inventory_streams": dict(failed), "read_error": failed["error"], "gets": None}
    return {"structure_operations": structure_operations(reading),
            "inventory_streams": {"material": list(reading.material_streams), "energy": list(reading.energy_streams), "components": list(reading.components),
                                  "property_package": reading.property_package},
            "read_error": None,
            "gets": {name: dict(op.gets) for name, op in reading.operations.items() if op.gets}}


def part7(session, case, comps, package_name, record, prediction, summary):
    """The final state, its guard, the beds' sets and the catalytic law read once more, the save (only a SaveAs that
    returned is taken), the case closed, the file hashed, the record written (probe 14's part 7). Blocks: 7.sensitivities,
    7.snapshot (the guard: a stop), 7.law (each bed's set through a fresh handle, recorded; the law through a lookup
    against the law written: a member whose read returns other than the number written, the -32767 sentinel included,
    is a stop before the save, a read that raises is recorded only: orch_decisions_a4_p16.md point 3 and session A4's
    decision on the sentinel), 7.inventory (D0's reader on the case, P9: recorded, never a stop; its port gets are first
    executions, read_inventory), 7.save (begun only when the save, the close and the hash fit the time budget together),
    7.close and 7.record (no COM call). A failure once
    the file exists is said loudly: the file is there without its record, a file that is not an oracle
    (orch_decisions_a4_p16.md point 7)."""
    out = begin(summary, "7")
    with call_block(session, "7.sensitivities", DEADLINE_S):
        fs = case.Flowsheet
        recycles = {n: recycle_state(fs, n) for n in RCYS}
        setting = sensitivity_setting(recycles)
        write = None
        if setting != "tightened":  # probe 11 saved its oracle at sensitivity 1; written again only if they read otherwise
            held = hold(case)
            write = {"can_solve_held": held}
            rec("7.sensitivities.hold", can_solve_held=held, sensitivity_setting=setting)
            try:  # each write logged as it returns, before the release (harness-4); the release only while the process is there
                write["writes"] = set_sensitivities(fs, 1.0, ORACLE_RECYCLE_CAP, log=lambda entry: rec("7.sensitivities.write", **entry))
            except Exception as error:
                note_gone(error)
                raise
            finally:
                write["release"] = release_held(case, "the sensitivities tightened")
            write["end"] = after_release(case, comps, "the sensitivities tightened")
        rec("7.sensitivities", sensitivity_setting=setting, sensitivity_write=write)
    if alive():
        outcome(summary, "7.sensitivities", "read 1 (tightened)" if setting == "tightened" else "written again", sensitivity_setting=setting)
    with call_block(session, "7.snapshot"):
        snap = snapshot(case, comps, "7: the acceptance oracle")
        problems = guard(snap, package_name, prediction)
        rec("7.guard", ok=not problems, problems=problems, sensitivity_setting=setting, sensitivity_write=write, caps=caps_in(snap))
    out.update(sensitivity_setting=setting, sensitivity_write=write, guard=problems, snapshot=snap, caps_at_save=caps_in(snap), **effect_on_previous(summary, "7", snap))
    if problems:
        stop(summary, out, "7.snapshot", "the state fails the guard, so it is not saved: " + "; ".join(problems), problems=problems)
    if alive():
        outcome(summary, "7.snapshot", "the guard passed", caps=out["caps_at_save"], effect_on_part=out["effect_on_part"])
    written = summary["part_2"].get("law_written") or {}
    with call_block(session, "7.law"):
        sets = {n: bed_set_fresh(case, n) for n in (BED1, BED2)}
        read = {n: set_read(sets[n]) for n in sets}
        rec("7.law.sets", calls=sets, read=read)
        rpm = case.BasisManager.ReactionPackageManager
        found = safe(lambda: rpm.Reactions.Item(CAT_RXN))
        lookup = found if isinstance(found, dict) else "ok"
        law_read = found if lookup != "ok" else safe(lambda: read_kinetic(found))
        against = law_against_written(law_read, written)
        rec("7.law", lookup=lookup, reaction=law_read, against_written=against)
    out["law"] = {"sets": sets, "set_read": read, "lookup": lookup, "reaction": law_read, "against_written": against}
    if against["differs"]:
        stop(summary, out, "7.law", f"the catalytic law reads back other than it was written in {', '.join(d['member'] for d in against['differs'])}, so the case is not saved",
             differs=against["differs"])
    if alive():
        outcome(summary, "7.law", "as written" if against["same"] else f"as written where read; not read: {', '.join(u['member'] for u in against['unread'])} (recorded)",
                set_read=read)
    # P9 (orchestrator, 2026-11-28, in auto mode for Haochen's confirmation, asked for by run 2's session): the case's
    # inventory by D0's own read-only reader, in the shape of d0_record.json's structure_operations, recorded only.
    # FIRST EXECUTION: D0's port gets on T-101 and the vessels (read_inventory; completion_exec.MEMBERS)
    with call_block(session, "7.inventory"):
        inventory = read_inventory(session)
        rec("7.inventory", **inventory)
    out["inventory"] = inventory
    if alive():
        failed = inventory["read_error"]
        outcome(summary, "7.inventory", "read" if failed is None else f"the read raised (recorded, not a stop): {failed}",
                operations=None if failed is not None else len(inventory["structure_operations"]))
    end_if_gone(summary, refused="7.save")  # com_docs-4: the process gone in 7.inventory classifies it before the pre-check, as call_block does
    budget(session, "7.save", DEADLINE_S + CALL_DEADLINE_S + HASH_S)  # the save, the close and the hash together (orch_decisions_a4_p16.md point 8)
    try:  # from the save on: any failure once the file exists is said loudly (a save that wrote no file is not)
        with call_block(session, "7.save", DEADLINE_S):
            saved = save_case(case, PATHS["oracle16"], "7.save")
        summary["oracle16"].update(file_written=True, save=saved)
        if alive():
            outcome(summary, "7.save", "returned" if saved.get("SaveAs") == "returned" else f"SaveAs raised: {saved.get('SaveAs')}", size=saved.get("size"))
        try:
            write_json(PATHS["summary"], summary)
        except Exception as error:  # a failed summary write does not skip the close, the hash and the record
            rec("7.summary_write_failed", error=f"{type(error).__name__}: {err(error)}")
        if saved.get("SaveAs") != "returned":
            raise RuntimeError(f"SaveAs raised ({saved.get('SaveAs')}): {PATHS['oracle16']} is not taken as the oracle")
        with call_block(session, "7.close"):
            closed = close_case(session, case, "the oracle's case, after its save")  # the file is hashed only once HYSYS has let go of it
        if closed != "closed without saving":
            stop(summary, out, "7.close", f"the oracle's case did not close after its save: {closed}", result=closed)
        if alive():
            outcome(summary, "7.close", closed)
        label("7.record")  # no COM call and no deadline: the file's hash and its record
        sha, reads = hash_with_rereads(PATHS["oracle16"])
        if sha.startswith("unreadable"):
            raise RuntimeError(f"the new oracle could not be hashed ({reads} reads): {sha}")
        APP["sha16"] = sha
        APP["saved"] = True
        payload = oracle_payload(snap, record, prediction, summary, saved)
        write_json(PATHS["oracle16_json"], payload)
        APP["record_written"] = True
    except BaseException as error:
        if os.path.exists(PATHS["oracle16"]) and not APP["record_written"]:
            summary["oracle16"].update(file_written=True, is_oracle=False, why=f"{type(error).__name__}: {err(error)}", state=oracle_state())
            banner(f"THE FILE {PATHS['oracle16']} EXISTS WITHOUT ITS RECORD: it is not an oracle, and the next P16 refuses to start while it exists (see the log)")
            rec("7.after_save_failed", oracle=PATHS["oracle16"], state=summary["oracle16"]["state"], traceback=traceback.format_exc()[-2000:])
        raise
    summary["oracle16"].update(saved=True, is_oracle=True, sha256=APP["sha16"], json=os.path.basename(PATHS["oracle16_json"]), state=oracle_state())
    outcome(summary, "7.record", "written", sha256=APP["sha16"], json=os.path.basename(PATHS["oracle16_json"]), hash_reads=reads)
    rec("7.oracle", json=PATHS["oracle16_json"], sha256=APP["sha16"], conversion=snap["reactor"]["conversion"], V_total_m3=snap["reactor"].get("V_total_m3"),
        exits={n: b.get("T_out_C") for n, b in snap["reactor"]["beds"].items()}, duties_kW=snap["duties_kW"])
    out.update(saved=saved, sha256=APP["sha16"], status="completed")
    return payload


A_UNITS = {"concentration": "kmol/(m3 s) per (kmol/m3)^1.5, i.e. m^1.5 kmol^-0.5 s^-1", "partial_pressure": "kmol/(m3 s) per kPa^1.5, with T^-1.5 (K)"}


def oracle_payload(snap, record, prediction, summary, saved):
    """The record of the oracle: probe 14's (its keys reviewed and approved with its script), with orch_decisions_a4_p16.md
    point 5's changes and additions: hysys_rate_basis (part 0's law key, with Zbar and its source), every key that probe
    14 read from its part 5 read from the merged part 2, retry_ran and t101_converged_on, bed_set_handle with the beds'
    set reads before the release, after it, after the sequence and at the save, the catalytic law as read after
    EndBasisChange, after part 2's sequence and before the save, each against the law written, caps_at_save with the
    sensitivities, bed_volumes_m3 and bed_lengths_m (read at the save; they repeat beds.*.V_m3 and L_m), parts_order,
    the four effects under their names, removal_left (what the removal of HDA Set left), part2 (the verdict and the
    caps), and P9's inventory. Probe 14's keys keep probe 14's meaning, remapped to the merged part 2 (design-2 of the
    review of 2026-11-28): catalytic_reaction_as_read.law_written is write_law's record (kinetic["law"]),
    read_after_basis_change the read through the build's handle right after EndBasisChange (the same read as
    after_end_basis_change.build_handle), package_sets the association read back after it, and R-101's
    thermal_set_kept the thermal set left in the case (None: part 2 removes HDA Set); the law written as the member
    values part 7 judges against is the new key law_written_values (with the order its vectors follow). No key is read
    from summary["part_5"] (merged into part 2)."""
    p0, p2, p4, p6, p7 = (summary[f"part_{k}"] for k in ("0", "2", "4", "6", "7"))
    beds = snap["reactor"]["beds"]
    build = p2.get("build") or {}
    kinetic = build.get("kinetic") or {}
    tries = {t["law"]: t for t in p0.get("tries") or []}
    concentration = tries.get("concentration") or {}
    effects = {(summary[f"part_{k}"].get("effect_name") or f"{EFFECT_NAMES[k]} (part {k})"): summary[f"part_{k}"].get("effect") for k in ("2", "3", "4", "7")}
    after = p2.get("after") or {}
    sequence = (p2.get("reads_after_sequence") or {}).get("law") or {}
    before_save = p7.get("law") or {}
    left = ((p2.get("removal_left") or {}).get("after_end_basis_change") or {}).get("case_sets")
    return {
        "probe": "P16", "stamp": STAMP, "case": os.path.basename(PATHS["oracle16"]), "sha256": APP["sha16"], "size": saved.get("size"), "SaveAs": saved.get("SaveAs"),
        "source": {"case": os.path.basename(PATHS["oracle11"]), "sha256": APP["sha11_before"], "record_stamp": record["stamp"], "work_copy": summary["part_1"].get("copy")},
        "recipe": "tools/hysys_probes/hysys_cs4_srk_beds_oracle.py", "script_sha256": APP.get("script_sha256"), "log": os.path.basename(PATHS["log"]),
        "run_plan": "docs/optimization/M1_RUN_PLAN.md, run 1e (section 2.6)",
        "decisions": ("plan section 9.7, decisions 15 and 16; Haochen's decisions of 2026-11-28 (the oracle probe skips the old reactor on SRK; V-103 and T-101 after the "
                      "beds); orch_decisions_a4_p16.md (in auto mode, for his confirmation) and orch_decisions_a_p16.md points 2, 4 and 5; a4_p16_impl_spec.md "
                      "section 6 (P1 to P9; P9, the inventory, the orchestrator's addition); session A4's decisions, for his confirmation (a law member read as "
                      "the -32767 sentinel before the save a read that differs; the time budget's end margin, the final close's deadline and the session's "
                      "worst-case quit)"),
        "parts_order": {"as_run": list(summary.get("parts_run") or []), "PART_ORDER": list(PART_ORDER), "part_5": "merged into part 2",
                        "one_basis_change": p2.get("one_basis_change")},
        "hysys_rate_basis": {"value": p0.get("law"), "values": list(LAWS), "Zbar": concentration.get("Zbar"), "Z_from": concentration.get("Z_from"),
                             "note": ("part 0's law key: the basis of HYSYS's catalytic reaction, 'concentration' (Basis 3) or 'partial_pressure' (Basis 2); Zbar and its "
                                      "source are those part 0's check of the concentration basis used; not the schemas' kinetics rate_basis (reactor_volume, "
                                      "void_volume, bed_volume)")},
        "retry_ran": p2.get("retry_ran"),
        "t101_converged_on": {"at_the_verdict": (p2.get("verdict") or {}).get("t101_active"), "at_the_save": snap["column"].get("active")},
        "bed_set_handle": {"value": "add_handle",
                           "note": "each bed's ReactionSet was written with the handle ReactionSets.Add returned (D1's BED_SET_HANDLES); its reads, each bed by name",
                           "reads": {"before_release": {n: (build.get(n) or {}).get("set_name") for n in (BED1, BED2)},
                                     "after_release": (p2.get("reads_after_release") or {}).get("set_read"),
                                     "after_sequence": (p2.get("reads_after_sequence") or {}).get("set_read"), "at_save": before_save.get("set_read")}},
        "caps_at_save": caps_in(snap), "sensitivities_at_save": {n: (snap["recycles"].get(n) or {}).get("sensitivities") for n in RCYS},
        "bed_volumes_m3": {n: (beds.get(n) or {}).get("V_m3") for n in (BED1, BED2)}, "bed_lengths_m": {n: (beds.get(n) or {}).get("L_m") for n in (BED1, BED2)},
        # P9 (for run 2's check): D0's reading of the oracle's case before its save; {"error": ...} when the read raised
        "structure_operations": (p7.get("inventory") or {}).get("structure_operations"), "inventory_streams": (p7.get("inventory") or {}).get("inventory_streams"),
        "basis": {
            "package": {"written": PACKAGE, "reads": snap["package"], "decision": "15 (5)"},
            "R-101": {"decision": "15 (1)", "units": [BED1, MIXER, BED2], "streams": [HEATED, BED1_OUT, QUENCH, BED2_IN, EFFLUENT],
                      "law": "Turton Problem 13.11: -r_tol = k c_tol c_H2^0.5, k = 2.833e7 exp(-17,814/T), per m3 of reactor", "basis_used": p0.get("law"),
                      "constants_intended_SI": {law: {"A": LAWS[law]["A"], "A_units": A_UNITS[law], "beta": LAWS[law]["beta"], "E_kJ_per_kgmole": E_KJ,
                                                      "Basis": LAWS[law]["basis"]} for law in LAWS},
                      "catalytic_reaction_as_read": {
                          # probe 14's two keys, as probe 14 filled them, remapped to the merged part 2 (design-2)
                          "law_written": kinetic.get("law"), "read_after_basis_change": after.get("reaction_build_handle"),
                          # new: the law written as the member values part 7 judges the reads against, and the order its vectors follow
                          "law_written_values": {"reactants": list(REACTANTS), **(p2.get("law_written") or {})},
                          "after_end_basis_change": {"lookup": after.get("reaction_lookup"), "reaction": after.get("reaction"), "against_written": after.get("against_written"),
                                                     "build_handle": after.get("reaction_build_handle"), "build_handle_against_written": after.get("against_written_build_handle")},
                          "after_part2_sequence": {"lookup": sequence.get("lookup"), "reaction": sequence.get("reaction"), "against_written": sequence.get("against_written"),
                                                   "build_handle": sequence.get("reaction_build_handle"),
                                                   "build_handle_against_written": sequence.get("against_written_build_handle")},
                          "before_save": {"lookup": before_save.get("lookup"), "reaction": before_save.get("reaction"), "against_written": before_save.get("against_written")},
                          "package_sets": build.get("package_sets"),
                          "note": ("what HYSYS read back in part 2 (probe 14's part 5): law_written is write_law's record, A as written in the units the "
                                   "reaction reported (units_reported), E, beta, the reverse terms and the phase, each with its read-back; read_after_basis_change "
                                   "the reaction read through the build's handle right after EndBasisChange; law_written_values the law written member by member "
                                   "(the vectors in the order of 'reactants'); 'after_end_basis_change', 'after_part2_sequence' and 'before_save' each read against "
                                   "it; 'before_save' is part 7's read, which stops the save on a member whose read returns other than the number written (the "
                                   "-32767 sentinel included; a read that raises is recorded only); run 3 compares D1's set with this")},
                      "reaction": CAT_RXN, "reaction_set": CAT_SET,
                      # probe 14's key, remapped (design-2): the thermal set left in the case after part 2 (probe 14 kept HDA Set); None here
                      "thermal_set_kept": OLD_SET if isinstance(left, list) and OLD_SET in left else None,
                      "removal_left": p2.get("removal_left"), "D_m": D_BED, "dP_kPa_per_bed": DP_BED, "segments": SEGMENTS,
                      "design_rule": f"each bed's exit at {T_MAX_C} C (within {GUARD_TOL_K} K)"},
            "T-101": {"decision": "15 (3)", "stages": STAGES, "feed_stage": FEED_STAGE, "top_kPa": P_TOP, "bottom_kPa": P_BOTTOM},
            "V-103": {"decision": "15 (6)", "P_kPa": V103_P, "drop_kPa": summary["part_3"].get("drop_kPa")},
        },
        "beds": {n: {k: b.get(k) for k in ("V_m3", "L_m", "D_m", "dP_kPa", "segments", "void_fraction", "tubes", "reaction_set", "T_in_C", "T_out_C", "X_own", "heat_flow_kW",
                                          "attached_feeds", "attached_products", "product")} for n, b in beds.items()},
        "mixer": snap["reactor"].get("mixer"), "V_total_m3": snap["reactor"].get("V_total_m3"), "conversion": snap["reactor"]["conversion"],
        "prediction": prediction, "part0": {k: p0.get(k) for k in ("law", "tries", "package_write", "package_readback", "case_holds")},
        "part2": {"verdict": p2.get("verdict"), "caps_during_part_2": {"T-101 MaximumIterations": COLUMN_CAP, "recycles' MaximumIterationsValue": RECYCLE_CAP},
                  "caps_before": (p2.get("caps") or {}).get("originals"), "caps_restored": {k: (p2.get("caps_restored") or {}).get(k) for k in ("values", "read_back", "probe11_values")}},
        "tuning": {k: p6.get(k) for k in ("open_loop_lengths_m", "tunes", "fallback_sweeps", "exits")},
        "snapshot": snap, "effects": effects,
        "effects_note": ("each effect is taken on the snapshot of the part run before it among parts 1, 2, 3, 4 and 7; the effect of SRK alone and of the beds alone is not "
                         "measured (decision 15 (5) expects SRK's: orch_decisions_a4_p16.md, hold list)"),
        "probe13_25_stages": p4.get("probe13_25_stages"),
        "turton_comparison": compare_turton(snap, record), "probe11_comparison": compare_probe11(snap, record),
        "first_executions": first_executions(summary), "acceptance_tolerance": None, "measurements": None,
        "notes": {"reactor": "Problem 13.11's two adiabatic beds, Quench Gas as the cold shot of the second, each bed sized so that its exit reaches 655 C: the conversion is a "
                             "result, compared with Turton's 75 % as a reference gap (W3); the rate is per m3 of bed (rate_basis bed_volume, void fraction 1)",
                  "column_feed": "Column Feed leaves E-103 30 kPa below V-103, as the probe-11 oracle's E-103 has it",
                  "tuning": "V_from_L_m3 is pi/4 x 2.3^2 x the length written; the volumes HYSYS reads are in beds.*.V_m3 (and bed_volumes_m3)",
                  "units": "streams and column specs in kgmole/h (the flow specs' current values, read in kgmole/s, are converted and keyed with their unit)",
                  "flat_keys": ("the flat keys keep probe 14's form: stream/<name>/T_C (C), /P_kPa, /F_kgmole_h and /flow/<component> (kgmole/h), "
                                "bed/<name>/T_out_C, /V_m3, /L_m and /X_own, duty/<name> (kW), column/reflux/<key>, column/spec/<name> (the spec's current value "
                                "as HYSYS reads it, a flow spec in kgmole/h with the unit in its key), column/condenser_T_C, conversion; a stream's name may hold "
                                "'/' (C-101A/B outlet to tee), so a key is split by its known prefix and suffix, not on '/'; D1's adapter maps them"),
                  "tolerance": ("acceptance_tolerance is added by part 8 (W16.7); None means part 8 did not complete, and the file is then not a complete oracle. "
                                "'tightened' is all six sensitivities of both recycles at 1, 'default' all at 10 (HYSYS's default); "
                                "per_reading.<setting>.<key>.oracle is the reading on reopening, the oracle's own value that each set is measured from "
                                "(max_abs_from_oracle), while 'snapshot' is the reading at the save"),
                  "caps": ("part2.caps_restored.values: probe 11's caps (10,000; 100) written back at part 2's end and read back; probe11_values: whether the "
                           "caps read before part 2's writes (part2.caps_before) were probe 11's; caps_at_save: as part 7's guard read and judged them"),
                  "guarded": ("part 7's guard judges the beds' exits, void fractions, sets and volumes, the links and the mixer's balance, the sensitivities, "
                              "T-101, the recycles, the streams, the package, V-103's outlets, V-101 Vent and the caps; the other keys (bed_lengths_m, the beds' "
                              "D_m, segments and dP_kPa at the save, t101_converged_on, bed_set_handle.reads.at_save, the inventory) are recorded only and can "
                              "hold an error value ({'error': ...}) on a run whose purpose is met"),
                  "probe14_keys": ("law_written, read_after_basis_change, package_sets and thermal_set_kept keep probe 14's meaning (see the note of "
                                   "catalytic_reaction_as_read); thermal_set_kept is None because part 2 removes HDA Set, and removal_left holds what the removal "
                                   "left")},
    }


def first_executions(summary):
    """What this run did that no probe had done in this state (orch_decisions_a4_p16.md point 6: session A4's table and
    the release after probe 11's caps are written back; added by the review of 2026-11-28: the removal by position, com-2,
    D0's port gets in 7.inventory, com-1, and, when either was made, bed_geometry's NumberOfTubes and PressureDropType
    writes in parts 0 and 2, com-8 and records-5), and how it went, from the parts' records (part 2 holds what probe 14
    kept in its part 5): the facts file's new section is written from this."""
    p2, p4, p6, p7 = (summary[f"part_{k}"] for k in ("2", "4", "6", "7"))
    build = p2.get("build") or {}
    kinetic = build.get("kinetic") or {}
    verdict = p2.get("verdict") or {}
    loop = p6.get("open_loop") or {}
    flags = loop.get("recycles_before") or {}
    state = "converged recycle" if flags and all(v == 1 for v in flags.values()) else f"recycle reading {flags}"  # the state the ignore was made in
    feed = p4.get("feed") or []
    release = p2.get("release") or {}
    restored = p2.get("caps_restored") or {}
    law = (p2.get("reads_after_sequence") or {}).get("law") or {}
    tries = ((p2.get("calls") or {}).get("remove") or {}).get("tries") or []
    inventory = p7.get("inventory") or {}
    ops = inventory.get("structure_operations")
    rows = [
        {"what": "the catalytic reaction and set built after the removal of HDA Set and the switch, on the live SRK package", "part": 2,
         "result": {"all_writes_read_back": kinetic.get("all_writes_read_back"), "associated": build.get("associated"),
                    "case_sets_after_end_basis_change": (p2.get("after") or {}).get("case_sets")}},
        {"what": "Operations.Remove('R-101 Reactor') on the PFR whose set was deleted, after the switch, under the hold", "part": 2,
         "result": {"remove": build.get("remove R-101"), "returned": build.get("remove R-101 returned"), "operations_after": build.get("operations_after_remove")}},
        {"what": "two new PFRs and a mixer added after the switch, each bed's set written with the handle ReactionSets.Add returned", "part": 2,
         "result": {"refused": build.get("refused"), "set_name_before_release": {n: (build.get(n) or {}).get("set_name") for n in (BED1, BED2)},
                    "connected": (verdict.get("part5_checks") or {}).get("connected"), "mixer_balance": verdict.get("mixer_balance")}},
        {"what": "the release with the new package and the new reactor", "part": 2, "result": {k: release.get(k) for k in ("put", "call_s", "idle_s", "total_s", "can_solve")}},
        {"what": "the beds' sets read through fresh handles after a release, and the catalytic law after part 2's sequence", "part": 2,
         "result": {"sets_after_release": (p2.get("reads_after_release") or {}).get("set_read"), "sets_after_sequence": (p2.get("reads_after_sequence") or {}).get("set_read"),
                    "law_as_written": (law.get("against_written") or {}).get("same"), "law_as_written_build_handle": (law.get("against_written_build_handle") or {}).get("same"),
                    "bed_conversions": verdict.get("conversions")}},
        {"what": "the release after probe 11's caps are written back, on SRK with the beds", "part": 2,
         "result": {"read_back": restored.get("read_back"), "release_s": (restored.get("release") or {}).get("total_s"), "converged": (restored.get("state") or {}).get("converged")}},
        {"what": "TubeLengthValue on the beds of R-101", "part": "2 (written as built) and 6 (the searches)",
         "result": {"part 2": {n: ((build.get(n) or {}).get("geometry") or {}).get("TubeLengthValue") for n in (BED1, BED2)}, "part 6": p6.get("status")}},
        {"what": f"IsIgnored = True on a {state} (its product as a fixed feed)", "part": 6,
         "result": {"recycles_before": flags, "held": loop.get("held"), "values_written_again": None if not loop else (loop.get("respecified") or {}).get("lost", [])}},
        {"what": "T-101's feed re-created under the hold straight after the resize", "part": 4,
         "result": {"at_target_first_try": bool(feed) and feed[0].get("feed_stages_read_at_once") == FEED_TARGET, "attempts": len(feed)}},
        {"what": "ReactionSets.Remove by position on the package's collection (only after Remove by name raised, with the process there and HDA Set still listed)",
         "part": 2,
         "result": {"tried": any(t.get("form") == "position" and not str(t.get("result", "")).startswith("not tried") for t in tries), "tries": tries}},
        {"what": ("D0's reader in 7.inventory, on the oracle's case before its save: the port gets completion_exec.MEMBERS marks first_execution (T-101's "
                  "TopVapourProduct, TopLiquidProduct, TopWaterProduct and BtmLiquidProduct; LiquidProduct on V-101, V-102 and V-103; VapourProduct on an empty "
                  "port), each operation's gets as D0 kept them"), "part": 7,
         "result": {"read_error": inventory.get("read_error"),
                    "operations": len(ops) if isinstance(ops, dict) and "error" not in ops else None, "gets": inventory.get("gets")}},
    ]
    if p2.get("one_basis_change") is False:
        rows.append({"what": "an EndBasisChange on SRK with no reaction set in the case (option (b) of part 2)", "part": 2,
                     "result": (p2.get("calls") or {}).get("end_basis_change_1")})
    # records-5 (com-8): bed_geometry's two conditional writes, a row when either was made; each bed's geometry holds the
    # key only when it was written, with the default read before it
    sized = {"part 0, the standalone PFR": summary["part_0"].get("geometry"), **{f"part 2, {n}": (build.get(n) or {}).get("geometry") for n in (BED1, BED2)}}
    made = {where: {m: {"default": (g.get("defaults") or {}).get(m), **g[m]} for m in ("NumberOfTubes", "PressureDropType") if m in g}
            for where, g in sized.items() if isinstance(g, dict)}
    made = {where: writes for where, writes in made.items() if writes}
    if made:
        rows.append({"what": ("NumberOfTubes = 1 and PressureDropType = 0 written by bed_geometry (parts 0 and 2), only when a new PFR's default differs "
                              "(it never did in P10 or P14; the registry holds only their gets)"), "part": "0 and 2", "result": made})
    return rows


# ------------------------------------------------------------------ part 8: repeatability; part 9: failed points (probe 14's, under deadlines)
def oracle_inputs(case):
    fs = case.Flowsheet
    return {"T_heated_C": num(fs.MaterialStreams.Item(HEATED).Temperature.GetValue("C")),
            "L_m": {n: num(fs.Operations.Item(n).TubeLengthValue) for n in (BED1, BED2)}}


def warm_returns(session, case, comps, setting, tag, base, passes=MOVE_PASSES):
    """Probe 11's moves away from the oracle's inputs and back (probe 14's; AMENDMENT: made ``passes`` times); every
    return reads the flat snapshot again. Each move in its own block (8.move.<tag>.<round>.<n>, DEADLINE_S), logged at once."""
    rows = []
    for p in range(passes):
        for i, (kind, value) in enumerate(MOVES, start=1):
            where = f"8.move.{tag}.{p + 1}.{i}"
            with call_block(session, where, DEADLINE_S):
                fs = case.Flowsheet
                heated = fs.MaterialStreams.Item(HEATED)
                held = hold(case)
                try:  # each write logged as it returns, before the release (harness-4); the release only while the process is there
                    if kind == "T":
                        logged_write("8.move.write", lambda: heated.Temperature.SetValue(value, "C"), block=where, what="H-101 outlet T_C", value=value, can_solve_held=held)
                    else:
                        for n in (BED1, BED2):
                            logged_write("8.move.write", lambda n=n: setattr(fs.Operations.Item(n), "TubeLengthValue", base["L_m"][n] * value), block=where, what=f"{n} L_m",
                                         value=base["L_m"][n] * value, can_solve_held=held)
                finally:
                    t = release_held(case, f"H-101 outlet {value} C" if kind == "T" else f"both beds x{value}")
                run = column_follow_up(case, f"move {kind} {value}")
                at_inputs = value == (T_HEATED_C if kind == "T" else 1.0)
                t.update(block=where, setting=setting, round=p + 1, kind=kind, value=value, at_oracle_inputs=at_inputs, can_solve_held=held, column_run=run is not None,
                         recycles=recycle_flags(fs), conversion=safe(lambda: conversion(case, comps)), exits={n: safe(lambda n=n: exit_temperature(case, n)) for n in (BED1, BED2)})
                if at_inputs:
                    t["reading"] = flat(snapshot(case, comps, f"8: return ({kind} {value}, {setting}, round {p + 1})"))
                rows.append(t)
                rec("8.warm", **{k: v for k, v in t.items() if k != "reading"})
    return rows


def spreads(readings, anchor=None):
    """Probe 14's: per reading key: n, the values at the oracle's inputs, their min, max and range ("spread"); with an
    anchor (the oracle's own reading, on reopening), also its value and the largest distance of a reading from it."""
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
    """Repeatability on a reopened copy of the new oracle (run plan, part 8; probe 14's, probe 11's method, its moves made
    twice). Blocks: 8.copy_open (330 s: the reopen), 8.reopened (the reads), the moves (8.move.<setting>.<round>.<n>) at
    sensitivity 1, 8.sensitivities (10 written under the hold; solved with the next move), the moves at 10. The copy is
    closed by run()'s close (probe 14's part 8 closed it on an error itself). Returns the copy's case, for part 9."""
    out = begin(summary, "8")
    path = work_copy(PATHS["oracle16"], APP["sha16"], "R")
    with call_block(session, "8.copy_open", DEADLINE_S):
        case = open_work(session, path, "a copy of the new oracle (repeatability)")
    if alive():
        outcome(summary, "8.copy_open", "opened", copy=os.path.basename(path))
    with call_block(session, "8.reopened"):
        fs = case.Flowsheet
        reopened = snapshot(case, comps, "8: reopened")
        first = flat(reopened)
        base = oracle_inputs(case)
        setting_1 = sensitivity_setting(reopened["recycles"])
        rec("8.reopened", base=base, sensitivity_setting=setting_1, conversion=first.get("conversion"), exits={n: first.get(f"bed/{n}/T_out_C") for n in (BED1, BED2)})
    if alive():
        outcome(summary, "8.reopened", "read", inputs=base, sensitivity_setting=setting_1)
    if base["T_heated_C"] is None or abs(base["T_heated_C"] - T_HEATED_C) > 1e-9 or None in base["L_m"].values():
        raise RuntimeError(f"the reopened copy does not read the oracle's inputs (Heated Feed at {T_HEATED_C} C, both lengths known): {base}")
    if setting_1 != "tightened":
        raise RuntimeError(f"the reopened copy's recycle sensitivities read {setting_1}, not 1 as saved")
    tight = warm_returns(session, case, comps, "sensitivity 1", "tightened", base)
    with call_block(session, "8.sensitivities"):
        held = hold(case)
        rec("8.sensitivities.hold", can_solve_held=held)
        writes = set_sensitivities(fs, 10.0, ORACLE_RECYCLE_CAP, log=lambda entry: rec("8.sensitivities.write", **entry))  # each logged as it returns (harness-4)
        setting_10 = sensitivity_setting({n: recycle_state(fs, n) for n in RCYS})
        rec("8.sensitivities", value=10.0, can_solve_held=held, writes=writes, sensitivity_setting=setting_10)
    if alive():
        outcome(summary, "8.sensitivities", "10 (HYSYS default)" if setting_10 == "default" else f"read {setting_10}", sensitivity_setting=setting_10)
    if setting_10 != "default":
        raise RuntimeError(f"the recycle sensitivities read {setting_10} after the write of 10")
    default = warm_returns(session, case, comps, "sensitivity 10 (HYSYS default)", "default", base)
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
    payload["parts_order"]["as_run"] = list(summary["parts_run"])  # the order as run, part 8 now in it (the record was written at part 7's save)
    write_json(PATHS["oracle16_json"], payload)
    APP["tolerance_written"] = True
    summary["oracle16"]["state"] = oracle_state()
    out.update(headline=headline, n=acceptance["n"], warm=[{k: v for k, v in r.items() if k != "reading"} for r in tight + default], status="completed")
    return case


def column_point(case, comps, change, label):
    """Probe 11's (probe 14's): one evaluation as E1 runs it: hold, write, release and wait, then cf.Run() only on a column
    that is not converged. point_s is the whole cost of the point; None when the release was not made (release_held's
    timings None: a "gone" that a read gave while the write had returned, end_of_run-3)."""
    fs = case.Flowsheet
    cf = fs.Operations.Item(COLUMN).ColumnFlowsheet
    held = hold(case)
    try:  # the write logged as it returns, before the release (harness-4); the release only while the process is there
        logged_write("9.point.write", change, point=label, can_solve_held=held)
    finally:
        t = release_held(case, label)
    t["after_release"] = {"converged": safe(lambda: bool(cf.CfsConverged)), "iterations": safe(lambda: plain(cf.CurrentIteration))}
    col = column_run(cf, case.Solver, f"cf.Run() after the release ({label})") if t["after_release"]["converged"] is not True else None
    point_s = None if t["total_s"] is None else round(t["total_s"] + (col["s"] if col else 0.0), 3)  # end_of_run-3: no arithmetic on a release not made
    t.update(column=col, attempts=1 if col is None else 2, point_s=point_s, converged=safe(lambda: bool(cf.CfsConverged)),
             column_cap=safe(lambda: plain(cf.MaximumIterations)), conversion=safe(lambda: conversion(case, comps)), recycles=recycle_flags(fs),
             unknown=len(safe(lambda: unknown_streams(fs)) or []))
    rec("9.fail", **t)
    return t


def part9(session, case, comps, summary, payload):
    """A failed column point at 25 stages, timed at the caps 10,000 (as saved) and 1000 (probe 11, phase E; probe 14's),
    on the copy of part 8. Blocks: 9.point.1 and 9.point.2 (each point in its own, DEADLINE_S), 9.cap (the cap of 1000),
    9.point.3 and 9.point.4, 9.cap_restore."""
    out = begin(summary, "9")
    fails = []
    with call_block(session, "9.point.1", DEADLINE_S):
        cf = case.Flowsheet.Operations.Item(COLUMN).ColumnFlowsheet
        pur = cf.Specifications.Item("Benzene Purity")
        fails.append(column_point(case, comps, lambda: setattr(pur, "GoalValue", FAIL_PURITY), f"purity {FAIL_PURITY} (infeasible)"))
    with call_block(session, "9.point.2", DEADLINE_S):
        fails.append(column_point(case, comps, lambda: setattr(pur, "GoalValue", PURITY), f"purity {PURITY} restored"))
    with call_block(session, "9.cap"):
        cap = {"read": safe(lambda: plain(cf.MaximumIterations))}
        cap["write_1000"] = try_assign(cf, "MaximumIterations", 1000)
        rec("9.cap", **cap)
    if alive():
        outcome(summary, "9.cap", "1000" if fl(cap["write_1000"].get("readback")) == 1000.0 else f"reads {cap['write_1000'].get('readback')!r}", cap=cap)
    if fl(cap["write_1000"].get("readback")) == 1000.0:
        with call_block(session, "9.point.3", DEADLINE_S):
            fails.append(column_point(case, comps, lambda: setattr(pur, "GoalValue", FAIL_PURITY), f"purity {FAIL_PURITY} (infeasible), column cap 1000"))
        with call_block(session, "9.point.4", DEADLINE_S):
            fails.append(column_point(case, comps, lambda: setattr(pur, "GoalValue", PURITY), f"purity {PURITY} restored, column cap 1000"))
        with call_block(session, "9.cap_restore"):
            cap["restore"] = try_assign(cf, "MaximumIterations", cap["read"])
            rec("9.cap_restore", restore=cap["restore"])
        if alive():
            outcome(summary, "9.cap_restore", "restored" if ok(cap["restore"]) else f"not restored ({cap['restore']})")
    brief = [{"label": f["label"], "release_s": f["total_s"], "column_run_s": (f["column"] or {}).get("s"), "attempts": f["attempts"], "point_s": f["point_s"],
              "converged": f["converged"], "column_cap": f["column_cap"]} for f in fails]
    payload["measurements"] = {"fails": brief, "column_cap": cap, "stages": STAGES, "note": "on a copy of the oracle, at recycle sensitivity 10; nothing saved"}
    payload["parts_order"]["as_run"] = list(summary["parts_run"])  # part 9 now in it
    write_json(PATHS["oracle16_json"], payload)
    out.update(fails=brief, cap=cap, status="completed")


def after_save_error(error, summary):
    """Probe 14's rule for parts 8 and 9, after the oracle's save, as the approved exit codes give it (orch_decisions_a4_p16.md
    point 7: an error in part 8 or 9 after the save is exit 1; design-3 of the review of 2026-11-28): any error there
    that is not a deadline, a COM error and the process gone with no deadline acting included, is logged ("8-9.error"),
    the block that was running gets its outcome classified as run()'s catch-all classifies it ("raised: ..." for a COM
    error, "raised (not a COM error): ..." for another, "the process went away (...)" once a COM error has said that the
    process is gone; end_if_gone's stop has written its own), a window sample is taken, the part's status says so, and
    the run goes on to its end (exit 1, the oracle staying saved with its record; part 9 is left out after an error in
    part 8). True when it took the error; False leaves to main the session's error (a deadline, SessionTimeout: exit 8;
    the session's own HYSYS not ended: exit 1) and the time budget's stop (a stop with the process there: exit 7)."""
    from sketch2sim.optim.hysys import SessionError

    note_gone(error)
    if isinstance(error, SessionError) or (isinstance(error, Stop) and alive()):
        return False
    APP["errors"] += 1
    tb = traceback.format_exc()
    gone = not alive()
    com = gone or is_com_error(error)
    where = APP["monitor"].label if APP["monitor"] is not None else None
    rec("8-9.error", raised_at=where, com_error=com, process_gone=gone, error=f"{type(error).__name__}: {err(error)}", traceback=tb[-2500:])
    rule = "probe 14's, as the approved exit codes give it: logged; the oracle stays and the run ends normally (exit 1)"
    if isinstance(error, Stop):  # end_if_gone's: every reached block without an outcome, and the one not entered, have theirs
        status = str(error)
    else:
        status = f"raised{'' if com else ' (not a COM error)'}: {type(error).__name__}: {err(error)}"
        if gone:
            status = f"the process went away ({status})"
        if where is not None:
            APP["raised_at"] = summary["raised_at"] = where
            outcome(summary, where, status, raised_at=where, com_error=com, rule=rule)
            stop_windows(summary, where)
    for k in ("8", "9"):
        if summary[f"part_{k}"]["status"] in ("started", "failed"):
            summary[f"part_{k}"].update(status="error", error=status if isinstance(error, Stop) else tb[-1500:])
    return True


# ------------------------------------------------------------------ the process: the order, start, watchdog, exit (probe 19's and probe 14's)
def session_log(event, record):
    APP["session_records"][event] = dict(record)  # probe 19's: the last record of each event, for the summary
    rec(f"session.{event}", **record)


def watchdog(seconds):
    """Probe 19's (probe 14's): after PROBE_WATCHDOG seconds kill the session's own HYSYS (its PID and start time) and
    leave, with the summary's status, its exit code, purpose_met as purpose() computes it from the oracle's state (not
    probe 19's fixed False: P16's purpose is the oracle's), the monitor's classification, the oracles' hashes
    (probe 11's, and the new one's after its save, each read again up to 5 times), the work copies and the processes
    written first, and a line on stderr. Only while the start is still pending (DispatchEx has not returned), probe 13's
    rule is used instead: exactly one new running AspenHysys.exe, and only one whose start time lies within
    START_WINDOW_S after the start began. The time budget keeps every block inside it: it is the backstop."""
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
        # said before the kill, so that main's own end, if it gets there first (the kill makes its pending COM call fail),
        # keeps the watchdog's status and exit code 3
        APP["watchdog_fired"] = {"seconds": seconds, "pid": pid, "killed": None}
        killed = bool(table.kill(pid, started)) if table is not None and pid is not None and started is not None else False
        APP["watchdog_fired"]["killed"] = killed
        try:
            rec("watchdog", seconds=seconds, pid=pid, started=started, killed=killed, label=(APP["monitor"].label if APP.get("monitor") else None),
                gone_at=APP.get("gone_at"), **found)
        except Exception:
            pass
        print(f"PROBE 16: watchdog after {seconds} s: PID {pid} killed {killed}; see {PATHS['log']}", file=sys.stderr, flush=True)
        if killed:  # taskkill returns before the process is torn down: wait for it, as the session does after a kill
            deadline = time.monotonic() + 10.0
            while time.monotonic() < deadline and pid in census(table).running:
                time.sleep(0.5)
        for what, fn in (("the oracles", lambda: oracles_after("watchdog")), ("the work copies", copies_after), ("the processes", still_running)):
            try:
                APP[f"watchdog_{what}"] = fn()
            except Exception as error:
                print(f"PROBE 16: the watchdog's look at {what}: {error}", file=sys.stderr, flush=True)
        try:
            summary = APP["summary"]
            if summary is not None:
                summary["status"] = f"watchdog after {seconds} s (PID {pid} killed {killed})"
                summary["exit_code"] = 6 if (APP.get("oracle11_changed") or APP.get("oracle16_changed")) else 3
                # harness-2 of the review of 2026-11-28: computed as entry() computes it, from the oracle's state (purpose()
                # reads APP's flags and the record's file; no COM call), so that a kill after a complete part 8 meets it
                try:
                    met = purpose(summary, summary["exit_code"])
                except Exception as error:  # the summary is still written
                    met = {"met": False, "why": f"purpose() raised in the watchdog: {type(error).__name__}: {err(error)}", "exit_code": summary["exit_code"]}
                summary["purpose_met"] = {**met, "ended_by": "the watchdog", "oracle": oracle_state()}
                summary["monitor"] = monitor_summary(summary)
                summary["work_copies"] = APP.get("watchdog_the work copies")
                summary["still_running"] = APP.get("watchdog_the processes")
                summary["oracle11"].update(sha256_after=APP["sha11_after"], unchanged=not APP["oracle11_changed"])
                summary["oracle16"]["state"] = oracle_state()
                if APP["sha16"] is not None:
                    summary["oracle16"]["unchanged_since_save"] = not APP["oracle16_changed"]
                write_json(PATHS["summary"], summary)
        except Exception as error:
            print(f"PROBE 16: the watchdog's summary: {error}", file=sys.stderr, flush=True)
    finally:  # whatever failed above, the run ends here
        os._exit(6 if (APP.get("oracle11_changed") or APP.get("oracle16_changed")) else 3)


def still_running():
    """Probe 14's: the running AspenHysys.exe processes after the session has quit (decision 16's census; the entries
    listed with no thread before the start are left out). Anything but an empty list is printed on stderr."""
    from sketch2sim.optim.hysys import census

    table = APP["table"]
    if table is None:
        return []
    now = census(table)
    left = sorted(now.running - APP["listed_before"]) if now.error is None else f"unknown: {now.error}"
    if left:
        print(f"PROBE 16: AspenHysys.exe is still running at the exit: {left}. The probe kills only the process it started. "
              "Unless you started HYSYS yourself during the run, end it in the Task Manager.", file=sys.stderr, flush=True)
    return left


def order_problem(order):
    """None when ``order`` (PART_ORDER) is an order this probe can run: each of parts 0, 1, 2, 3, 4, 6, 7, 8 and 9 once
    (part 5 is merged into part 2), part 0 first and part 1 second (the work copy is opened there), parts 2, 3 and 4 next
    in any order, then parts 6, 7, 8 and 9 in that order; else what is wrong with it."""
    want = ("0", "1", "2", "3", "4", "6", "7", "8", "9")
    order = tuple(order)
    if sorted(order) != sorted(want):
        return f"{order} does not hold each of the parts {want} once"
    if order[:2] != ("0", "1"):
        return "part 0 must run first and part 1 second"
    if set(order[2:5]) != {"2", "3", "4"}:
        return "parts 2, 3 and 4 must follow part 1"
    if order[5:] != ("6", "7", "8", "9"):
        return "parts 6, 7, 8 and 9 must end the order, in that order"
    return None


def new_summary(record, prediction):
    parts = {"0": "the catalytic law in a standalone PFR", "1": "the probe-11 oracle as saved",
             "2": "SRK and the two catalytic beds at their predicted volumes (part 5 merged into it)", "3": "V-103 at 2.8 bar", "4": f"T-101 at {STAGES} stages",
             "5": "two catalytic beds", "6": "each bed to 655 C", "7": "guard and save", "8": "repeatability", "9": "failed column points"}
    summary = {"probe": "P16", "stamp": STAMP, "run_plan": "docs/optimization/M1_RUN_PLAN.md, run 1e (section 2.6)", "script": "tools/hysys_probes/hysys_cs4_srk_beds_oracle.py",
               "script_sha256": APP.get("script_sha256"), "log": os.path.basename(PATHS["log"]), "status": "started", "deadline_s": DEADLINE_S,
               "call_deadline_s": CALL_DEADLINE_S, "monitor_s": MONITOR_S, "watchdog_s": WATCHDOG_SECONDS,
               "time_budget": {"rule": ("a block is entered only when the time since the watchdog's start, its deadline and the end margin (the final close's "
                                        "deadline and the session's worst-case quit) stay under the watchdog; the final close is never budgeted"),
                               "end_margin_s": None, "save_needs_s": DEADLINE_S + CALL_DEADLINE_S + HASH_S},
               "caps_during_part_2": {"column": COLUMN_CAP, "recycles": RECYCLE_CAP}, "one_basis_change": ONE_BASIS_CHANGE,
               "parts_order": list(PART_ORDER), "parts_run": [], "deadline_step": None, "outcomes": {}, "purpose_met": None, "prediction": prediction,
               "oracle11": {"case": os.path.basename(PATHS["oracle11"]), "record_stamp": record["stamp"], "sha256_before": APP["sha11_before"]},
               "oracle16": {"case": os.path.basename(PATHS["oracle16"]), "saved": False}}
    for k, what in parts.items():
        summary[f"part_{k}"] = {"what": what, "status": "not run"}
    summary["part_5"]["status"] = "merged into part 2"
    return summary


def digest(summary):
    out = {"status": summary["status"], "deadline_step": summary.get("deadline_step"), "parts_run": summary.get("parts_run")}
    for k in PART_KEYS:
        out[k] = summary[f"part_{k}"].get("status")
    out["law"] = summary["part_0"].get("law")
    out["exits"] = summary["part_6"].get("exits")
    out["oracle16"] = {k: summary["oracle16"].get(k) for k in ("saved", "file_written", "is_oracle", "state", "sha256")}
    out["tolerance"] = summary["part_8"].get("headline")
    m = summary.get("monitor") or {}
    out["classification"] = {"release": (m.get("release") or {}).get("verdict"), "at_end": (m.get("at_end") or {}).get("verdict")}
    out["outcomes"] = {k: v.get("status") for k, v in summary.get("outcomes", {}).items()}
    return out


def monitor_summary(summary):
    """Probe 19's: the monitor's part of the summary: the classification of part 2's release on SRK and of the block that
    was running at the end (the block a deadline, a stop or the watchdog ended), from their own samples."""
    monitor = APP["monitor"]
    if monitor is None:
        return None
    samples, base = list(monitor.samples), APP.get("baseline_windows")
    # the call pending when the process was killed, else the block that stopped, else the label at the end; the block
    # that stopped outranks a process gone in the close (a close ended by its deadline after a stop)
    stalled = APP.get("gone_at")
    if stalled in (None, "close"):
        stalled = APP.get("stopped_at") or stalled or monitor.label
    out = {"samples": len(samples), "sqlservr_pids": monitor.sql_pids, "label_at_end": monitor.label, "gone_at": APP.get("gone_at"),
           "stopped_at": APP.get("stopped_at"), "release": None}
    if SRK_RELEASE in APP["labels"]:  # classified only when it was reached
        out["release"] = classify(samples, base, SRK_RELEASE, APP["step_deadlines"].get(SRK_RELEASE))
        returned = summary["part_2"].get("release")
        if returned is not None:  # the release returned: there is no stall there to classify
            out["release"]["release_returned_s"] = returned.get("total_s")
            out["release"]["verdict"] = f"not needed: the release returned in {returned.get('total_s')} s"
    if stalled not in (SRK_RELEASE, "done", "close"):
        out["at_end"] = classify(samples, base, stalled, APP["step_deadlines"].get(stalled))
        if stalled == PRE_RELEASE_WINDOWS:  # samples milliseconds apart: the windows only, no CPU verdict
            out["at_end"].update(cpu_rate=None, cpu_rate_whole=None, series=[], verdict="windows only: the sample before the release gives no CPU verdict")
    return out


def oracle_state():
    """What the new oracle's file is now (orch_decisions_a4_p16.md point 7), for the summary and purpose_met."""
    name = os.path.basename(PATHS["oracle16"])
    if not os.path.exists(PATHS["oracle16"]):
        return "no file: nothing was saved as an oracle"
    if not (APP.get("saved") and APP.get("record_written")):
        return (f"{name} exists without its record: a file that is not an oracle (cut in part 7's save, close or hash); the next P16 refuses to start while it "
                "exists, until Haochen decides")
    if APP.get("oracle16_changed"):
        return f"{name} changed after its save: not the file its record names"
    if not APP.get("tolerance_written"):
        return (f"{name} saved with its record, without part 8's acceptance tolerance: not a complete oracle; the next P16 refuses to start while it exists, "
                "until Haochen decides")
    return f"{name} saved with its record and part 8's acceptance tolerance in it: the oracle"


def purpose(summary, code):
    """The run's purpose (orch_decisions_a4_p16.md point 7), computed apart from the exit code (which is only recorded
    beside it): the new oracle saved (SaveAs returned, the case closed, the file hashed) with its record, and part 8's
    acceptance tolerance in that record as the record reads now; part 9 does not count."""
    state = oracle_state()
    met = bool(APP.get("saved") and APP.get("record_written") and APP.get("tolerance_written") and not APP.get("oracle16_changed"))
    if met:
        try:
            with open(PATHS["oracle16_json"], encoding="utf-8") as handle:
                tolerance = json.load(handle).get("acceptance_tolerance")
        except (OSError, ValueError) as error:
            tolerance, state = None, f"the oracle's record cannot be read: {type(error).__name__}: {err(error)}"
        if not isinstance(tolerance, dict):
            met = False
            if not state.startswith("the oracle's record"):
                state = "the oracle's record holds no acceptance tolerance"
    reached = [s for s in dict.fromkeys(APP["labels"]) if s in CLASSIFIED]
    outcomes = (summary or {}).get("outcomes") or {}
    return {"met": met, "why": state if met else f"stopped short: {state}", "exit_code": code, "part_9": ((summary or {}).get("part_9") or {}).get("status"),
            "without_outcome": [s for s in reached if s not in outcomes]}


def oracle_note():
    """For the run's status after a deadline or a stop: what became of the new oracle (after the save the oracle stays)."""
    return "" if not os.path.exists(PATHS["oracle16"]) else f"; {oracle_state()}"


def copy_name(session):
    """The open copy's name for the close's record: the work copy, or part 8's copy of the new oracle."""
    path = getattr(session, "case_path", None)
    return "the copy of the new oracle" if path is not None and os.path.basename(str(path)).startswith(f"{WORK_PREFIX}R_") else "the work copy"


def run_part(k, ctx):
    """One part of PART_ORDER, with what it takes from the parts before it and what it gives (ctx)."""
    session, summary = ctx["session"], ctx["summary"]
    if k == "0":
        ctx["law"] = part0(session, ctx["record"], ctx["prediction"], summary)
    elif k == "1":
        ctx["case"], ctx["comps"] = part1(session, ctx["record"], summary)
    elif k == "2":
        ctx["package_name"] = part2(session, ctx["case"], ctx["comps"], ctx["law"], ctx["prediction"], summary)
    elif k == "3":
        part3(session, ctx["case"], ctx["comps"], summary)
    elif k == "4":
        part4(session, ctx["case"], ctx["comps"], summary)
    elif k == "6":
        part6(session, ctx["case"], ctx["comps"], summary)
    elif k == "7":
        ctx["payload"] = part7(session, ctx["case"], ctx["comps"], ctx["package_name"], ctx["record"], ctx["prediction"], summary)  # closes the case after its save
    elif k == "8":
        ctx["copy"] = part8(session, ctx["comps"], ctx["record"], summary, ctx["payload"])
    elif k == "9":
        part9(session, ctx["copy"], ctx["comps"], summary, ctx["payload"])
    else:
        raise ValueError(f"no part {k!r}")


def run(session, record, prediction, summary, skip9):
    """The parts in the order of PART_ORDER (orch_decisions_a4_p16.md point 2), under probe 19's harness: the monitor from
    just after HYSYS's start to the last close; parts 8 and 9 under probe 14's rule after the save (after_save_error); the
    catch-all; the close of what is open, each case in its own block."""
    from sketch2sim.optim.hysys import SessionError, SessionTimeout

    ctx = {"session": session, "record": record, "prediction": prediction, "summary": summary}
    try:
        monitor = Monitor(APP["sampler"], session.own_pid, MONITOR_S)
        APP["monitor"] = monitor
        monitor.start()  # from just after HYSYS's start, before part 0, to the last close
        after_save_failed = False
        for k in PART_ORDER:
            if k in ("8", "9"):
                if after_save_failed:  # probe 14's: an error in part 8 leaves part 9 out
                    continue
                if k == "9" and skip9:
                    summary["part_9"]["status"] = "skipped (--skip-part-9)"
                    continue
                try:
                    run_part(k, ctx)
                except Exception as error:
                    if not after_save_error(error, summary):
                        raise
                    after_save_failed = True
                continue
            run_part(k, ctx)
        label("done")
    except Exception as error:
        # probe 19's catch-all: an exception but a stop and the session's deadline (the watchdog ends the process without
        # one) gives the block that was running its outcome. A COM error (is_com_error, or any error once a COM error has
        # said that the process is gone) is "raised: ..." (or "the process went away (...)"), and the run ends as a stop
        # (exit 7); an error that is not a COM error (a fault of the probe, or the session's SessionError when its own
        # HYSYS could not be ended after a deadline) is "raised (not a COM error): ...", and the run ends in the error exit
        # (exit 1)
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
        for k in PART_KEYS:
            if summary[f"part_{k}"].get("status") == "started":
                summary[f"part_{k}"]["status"] = "failed"
        if where is not None:
            APP["stopped_at"] = where
            outcome(summary, where, status, raised_at=where, com_error=com)  # the outcome first, then the windows
            stop_windows(summary, where)
        if com:
            raise Stop(f"{where}: {status}") from error
        raise
    finally:
        # what is still open is closed without saving, each in a block labelled "close" (probe 19's): part 0's case after
        # a stop in part 0, and the work copy or part 8's copy; a deadline that fired leaves nothing to close. The close is
        # always attempted, under its own deadline (the time budget never refuses it: harness-1)
        closes = {}
        for what, open_case, owner in (("part 0's case", APP.get("part0_case"), None), (copy_name(session), session.case, session)):
            if open_case is None or session.app is None:
                continue
            try:
                with call_block(session, "close"):
                    closes[what] = close_case(owner, open_case, what)
            except Exception as error:  # recorded here, the run's own end kept; a deadline is the run's deadline (main: exit 8, or 1 when its kill did not end HYSYS)
                closes[what] = {"error": f"{type(error).__name__}: {err(error)}"}
                rec("close.error", case=what, error=closes[what]["error"], traceback=traceback.format_exc()[-2000:])
                monitor = APP["monitor"]
                judged = classify(list(monitor.samples), APP.get("baseline_windows"), "close", CALL_DEADLINE_S) if monitor is not None else {}
                summary["close"] = {"case": what, "error": closes[what]["error"], "classification": judged.get("verdict")}
                if isinstance(error, SessionError):  # harness-3, records-1: a deadline in the final close is a deadline (SessionTimeout, or the session's
                    # SessionError when the deadline's kill did not end its own HYSYS), classified in its outcome
                    unended = not isinstance(error, SessionTimeout)
                    APP["close_deadline_unended" if unended else "close_deadline"] = f"{err(error)} (closing {what})"
                    boxes = [{"class": w.get("class"), "title": w.get("title"), "visible": w.get("visible"), "texts": [c.get("text") for c in w.get("children", [])]}
                             for w in judged.get("new_windows", [])]
                    outcome(summary, "close", "deadline", reason=err(error), classification=judged.get("verdict"), new_windows=boxes, cases=closes,
                            hysys_not_ended=unended)
        if closes and "close" not in summary["outcomes"]:
            if alive():
                outcome(summary, "close", "closed without saving" if all(v == "closed without saving" for v in closes.values()) else "a close did not return", cases=closes)
            else:  # the process went away before the close (no deadline acting): the close is reached and classified as end_if_gone classifies
                outcome(summary, "close", f"the process went away (gone at {APP.get('gone_at')})", cases=closes, gone_at=APP.get("gone_at"))
        if APP["monitor"] is not None:
            APP["monitor"].stop()
            summary["monitor"] = monitor_summary(summary)
        write_json(PATHS["summary"], summary)


def main(table=None, dispatch=None, sampler=None, skip9=False):
    from sketch2sim.optim.hysys import HysysSession, SessionTimeout, StartRefused, WindowsProcessTable, census

    os.makedirs(RESULTS, exist_ok=True)
    APP["script_sha256"] = safe(lambda: sha256_of(os.path.abspath(__file__)))
    rec("start", probe="P16", visible=VISIBLE, watchdog_s=WATCHDOG_SECONDS, deadline_s=DEADLINE_S, call_deadline_s=CALL_DEADLINE_S, monitor_s=MONITOR_S,
        part_order=list(PART_ORDER), one_basis_change=ONE_BASIS_CHANGE, caps_during_part_2={"column": COLUMN_CAP, "recycles": RECYCLE_CAP}, results=RESULTS,
        python=sys.version.split()[0], stdout_note=STDOUT_NOTE, script_sha256=APP["script_sha256"], skip_part_9=skip9)
    problem = order_problem(PART_ORDER)
    if problem:  # a fault of the probe: no HYSYS is started
        rec("refused", reason=f"PART_ORDER is not an order this probe can run: {problem}", part_order=list(PART_ORDER))
        return 1
    missing = [p for p in (PATHS["oracle11"], PATHS["oracle11_json"]) if not os.path.isfile(p)]
    if missing:
        rec("refused", reason="the probe-11 oracle or its record is missing", missing=missing)
        return 5
    existing = [p for p in (PATHS["oracle16"], PATHS["oracle16_json"]) if os.path.exists(p)]
    if existing:
        rec("refused", reason="a probe-16 oracle or its record exists already: the acceptance target is never overwritten, and a file that is not a complete oracle "
                              "waits for Haochen's decision; move them away to run again", existing=existing)
        return 5
    try:
        record = load_record()
        prediction = predict(record)
        APP["sha11_before"] = sha256_of(PATHS["oracle11"])
    except (OSError, ValueError, KeyError, TypeError, IndexError, ArithmeticError, ImportError) as error:
        rec("refused", reason="the probe-11 record, the oracle or the reactor module cannot be read", error=f"{type(error).__name__}: {err(error)}")
        return 5
    if APP["sha11_before"] != ORACLE11_SHA256:  # probe 19's: the oracle as recorded, checked before HYSYS starts
        rec("refused", reason="the probe-11 oracle is not the recorded one", sha256=APP["sha11_before"], recorded=ORACLE11_SHA256)
        banner(f"THE PROBE-11 ORACLE IS NOT THE RECORDED ONE: {PATHS['oracle11']}\n  sha256 {APP['sha11_before']}\n  recorded {ORACLE11_SHA256}")
        return 6
    try:
        APP["sampler"] = sampler if sampler is not None else WinSampler()
    except (OSError, AttributeError) as error:
        rec("refused", reason="the monitor's Win32 calls cannot be loaded", error=f"{type(error).__name__}: {err(error)}")
        return 5
    rec("oracle11", path=PATHS["oracle11"], sha256=APP["sha11_before"], record_stamp=record["stamp"], X_record=record["X"], tolerance=record["tolerance"], prediction=prediction)
    summary = new_summary(record, prediction)
    APP["summary"] = summary
    write_json(PATHS["summary"], summary)
    table = table if table is not None else WindowsProcessTable()
    session = HysysSession(table, dispatch, visible=VISIBLE, log=session_log)
    APP["table"], APP["session"] = table, session
    margin, parts = end_margin(session)
    summary["time_budget"].update(end_margin_s=margin, **parts)
    before = census(table)
    APP["listed_before"] = before.listed if before.error is None else frozenset()
    APP["watchdog_started"] = time.time()  # the time budget counts from here
    threading.Thread(target=watchdog, args=(WATCHDOG_SECONDS,), daemon=True).start()
    code = 0
    changed = False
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
        rec("dispatch", pid=session.own_pid, started=session.own_started)  # the build is read in part 0's first block, under its deadline
        try:
            run(session, record, prediction, summary, skip9)
            summary["status"] = "completed" if not APP["errors"] else f"completed with {APP['errors']} error(s) in parts 8 and 9"
            code = 1 if APP["errors"] else 0
        except SessionTimeout as timeout:
            where = APP.get("gone_at") or (APP["monitor"].label if APP["monitor"] is not None else None)
            summary["deadline_step"] = where
            summary["status"] = f"deadline in {where}: {err(timeout)}{oracle_note()}"
            for k in PART_KEYS:
                if summary[f"part_{k}"].get("status") == "started":
                    summary[f"part_{k}"]["status"] = f"ended by the deadline in {where}: {err(timeout)}"
            rec("deadline", in_step=where, reason=err(timeout), cause=err(timeout.__cause__) if timeout.__cause__ else None, oracle_saved=APP["saved"],
                traceback=traceback.format_exc()[-2500:])  # the chained causes kept (harness-4)
            m = summary.get("monitor") or {}
            judged = (m.get("release") if where == SRK_RELEASE else m.get("at_end")) or {}
            boxes = [{"class": w.get("class"), "title": w.get("title"), "visible": w.get("visible"), "texts": [c.get("text") for c in w.get("children", [])]}
                     for w in judged.get("new_windows", [])]
            outcome(summary, where, "deadline", reason=err(timeout), classification=judged.get("verdict"), new_windows=boxes)
            write_json(PATHS["summary"], summary)
            code = 8
        except Stop as halted:
            APP["stopped"] = str(halted)
            summary["status"] = f"stopped: {halted}{oracle_note()}"
            for k in PART_KEYS:  # the part the stop came from, when it left its own status at "started" (probe 14's)
                if summary[f"part_{k}"].get("status") == "started":
                    summary[f"part_{k}"]["status"] = f"failed: {halted}"
            rec("stopped", reason=str(halted), oracle_saved=APP["saved"])
            code = 7
        except Exception:
            APP["errors"] += 1
            tb = traceback.format_exc()
            rec("error", traceback=tb[-2500:])
            summary["status"] = f"error{oracle_note()}"
            summary["error"] = tb[-1500:]
            code = 1
        if APP.get("close_deadline") is not None:  # harness-3: a deadline in the final close is the run's deadline; the run's own end stays in its status
            summary["deadline_step"] = "close"
            rec("deadline", in_step="close", reason=APP["close_deadline"], run_ended=summary["status"], code_before=code, oracle_saved=APP["saved"])
            summary["status"] = f"{summary['status']}; then a deadline in close: {APP['close_deadline']}"
            code = 8
        elif APP.get("close_deadline_unended") is not None:  # records-1: its kill did not end the session's own HYSYS: the error exit, as at any block
            summary["deadline_step"] = "close"
            rec("deadline", in_step="close", reason=APP["close_deadline_unended"], hysys_not_ended=True, run_ended=summary["status"], code_before=code,
                oracle_saved=APP["saved"])
            summary["status"] = f"{summary['status']}; then a deadline in close, the session's own HYSYS not ended: {APP['close_deadline_unended']}"
            code = 1
    except BaseException as error:  # Ctrl+C: the summary says so; the finally still quits HYSYS and checks the oracles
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
                print(f"PROBE 16: {error}", file=sys.stderr, flush=True)
                summary["status"] = f"{summary['status']}; the session's own HYSYS could not be ended"
            left = still_running()
            changed = oracles_after("after HYSYS has gone")
            summary["session_exit"] = APP["session_records"].get("exit")  # probe 19's: the session's exit record (quit, killed)
            summary["work_copies"] = copies_after()
            summary["still_running"] = left
            summary["oracle11"].update(sha256_after=APP["sha11_after"], unchanged=not APP["oracle11_changed"])
            if APP["sha16"] is not None:
                summary["oracle16"]["unchanged_since_save"] = not APP["oracle16_changed"]
            summary["oracle16"]["state"] = oracle_state()
            fired = APP["watchdog_fired"]
            if fired:  # the watchdog's kill ended the run, whichever thread reaches the exit first
                summary["status"] = f"watchdog after {fired['seconds']} s (PID {fired['pid']} killed {fired['killed']}); then {summary['status']}"
            write_json(PATHS["summary"], summary)
            APP["summary_final"] = True
    if changed:
        return 6
    if APP["watchdog_fired"]:
        return 3
    return 1 if APP["quit_failed"] and code in (0, 7, 8) else code


HELP = """\
HYSYS COM probe 16 (run 1e of docs/optimization/M1_RUN_PLAN.md, its section 2.6 to come): the acceptance oracle of D1
on SRK with the two catalytic beds, built on a copy of the cs4 oracle of probe 11. Haochen's decision of 2026-11-28: it
skips the old reactor on SRK, removing HDA Set, switching the package and going straight to the beds with their own set.
The parts, in the order of PART_ORDER (0, 1, 2, 3, 4, 6, 7, 8, 9):
  0  the catalytic law of Turton's Problem 13.11 in a standalone PFR on SRK, against the reactor module
  1  the probe-11 oracle as saved
  2  SRK and the two catalytic beds at their predicted volumes (part 5 merged into it): T-101 capped at 1000 and the
     recycles at 20; one hold; inside one basis change HDA Set removed, the package to SRK, the catalytic set built and
     associated; R-101 replaced by R-101 Bed 1, R-101 Quench Mixer and R-101 Bed 2; the first release on SRK and probe
     14's sequence; probe 11's caps (10,000; 100) written back and released; the verdict (each bed converts toluene,
     the beds' sets, the loop converged, part 5's checks)
  3  V-103 at 2.8 bar     4  T-101 at 25 stages, feed at stage 12 (both on SRK with the beds)
  6  each bed's exit to 655 C, open loop, then closed loop (a closed-loop point whose recycles are not converged is
     not used)
  7  guard (the caps at 10,000 and 100 included), the law read against the law written, D0's inventory of the case
     (recorded, for run 2's check), and the save: results/probe16_cs4_oracle.hsc and .json
  8  repeatability (D1's tolerance)     9  a failed column point timed at the caps 10,000 and 1000 (optional)
Every COM block runs under a deadline: 120 s for single calls and reads, 330 s for each block that releases the solver,
runs the column, saves or reopens a case. A block is entered only when it fits the watchdog's 1800 s with the end's
margin left, the final close's 120 s and Quit's worst case of 210 s (else a stop, "time budget"); the final close is
always attempted, under its own deadline. A monitor thread samples the HYSYS process's CPU time and windows every 5 s,
outside COM, from just after HYSYS's start to the last close; a deadline's outcome carries its classification.

How to run it. Close every Aspen HYSYS window first (the start check of HysysSession refuses otherwise). From the root
of the fork, with the fork's virtual environment, with stdout and stderr redirected (--stamp gives those files and the
log the same stamp):

  Git Bash
    stamp=$(date +%Y%m%d_%H%M%S)
    .venv/Scripts/python.exe -X utf8 tools/hysys_probes/hysys_cs4_srk_beds_oracle.py --stamp $stamp > tools/hysys_probes/results/probe16_${stamp}_stdout.txt 2> tools/hysys_probes/results/probe16_${stamp}_stderr.txt

  cmd.exe
    set STAMP=20261128_180000
    .venv\\Scripts\\python.exe -X utf8 tools\\hysys_probes\\hysys_cs4_srk_beds_oracle.py --stamp %STAMP% > tools\\hysys_probes\\results\\probe16_%STAMP%_stdout.txt 2> tools\\hysys_probes\\results\\probe16_%STAMP%_stderr.txt

Use a new stamp for each run: a reused stamp's stdout and stderr are emptied by the shell's redirection before the probe
refuses the stamp (its log, summary or work copy exists already: exit 2).

The probe takes about 8 to 15 minutes on a typical path, a prediction: HYSYS starts (16 to 77 s), one new case and two
copies are opened, about 90 to 120 solves run (part 6's 40 to 60 on a typical path, its budgets allowing a few hundred;
part 8's 32), and part 9's failed points take one to two minutes; at most 30 minutes (the watchdog), the time budget
ending the run before it as a classified stop.
"""

EPILOG = """\
Environment:
  PROBE_VISIBLE=1      show the HYSYS window (default: invisible)
  PROBE_DEADLINE=<s>   each block that releases the solver, runs the column, saves or reopens a case (default 330)
  PROBE_MONITOR_S=<s>  the monitor's interval (default 5)
  PROBE_WATCHDOG=<s>   after this many seconds (default 1800) kill the HYSYS process the session started; exit code 3;
                       the time budget keeps every block inside it

Files, all in tools\\hysys_probes\\results:
  read     probe11_cs4_oracle.hsc   copied and hashed only: never opened, never saved (its sha256 must be the recorded
                                    one before the start; checked again after HYSYS has gone)
           probe11_cs4_oracle.json  the oracle's readings, its repeatability, Turton's values
           probe13_cs4_segments_stages.json  optional: probe 13's 25-stage row, set beside part 4
  written  probe16_<stamp>.jsonl, probe16_<stamp>_summary.json   one record per step and per sample; the run in one structure
           probe16_<stamp>_stdout.txt, probe16_<stamp>_stderr.txt   by the shell's redirection
           probe16_cs4_oracle.hsc, probe16_cs4_oracle.json    the new oracle, written once, and its record, written at part
                                                               7's save and completed in place by parts 8 and 9; only when
                                                               part 7's guard and its read of the law pass
           probe16_part0_<stamp>.hsc                          the standalone PFR of part 0 (git-ignored)
           probe16_work_<tag>_<stamp>.hsc                     the copies HYSYS opens (main, R); git-ignored, never saved

Exit codes: 0 the run reached its end with the oracle saved (part 9 run or skipped); 7 a stop: a block's outcome is not
the one the next block needs, before the save a COM error at a call or the process gone with no deadline acting, or the
time budget at any time (nothing is saved as an oracle when before part 7's save); 8 a deadline ended a block, the
final close's included (deadline_step in the summary names it; after the save the oracle stays); 1 an error that is not
a COM error (a fault of the probe, or a HYSYS failure the probe judged and raised; the traceback in the log), the start
failing, the session's own HYSYS not ended (after a deadline's kill, the final close's included: deadline_step
"close"), or an error in part 8 or 9 after the save, a COM error and the process gone included (the oracle stays);
2 bad arguments, or a stamp whose log, summary, part 0's case or work copy exists; 3 the watchdog; 4 the start check
refused; 5 an input is missing or unreadable, the monitor's Win32 calls cannot be loaded, or a probe-16 oracle or record exists; 6 the probe-11 oracle is not the recorded one (checked before the start), or an
oracle file changed (probe 11's at any time, the new one after its save; an unreadable one is read again up to 5 times,
1 s apart).
The exit code and whether the run met its purpose (the new oracle saved with its record, and part 8's acceptance
tolerance in it; part 9 does not count; computed apart from the exit code, by the watchdog too) are written into the
summary and, unless the watchdog ended the run, into the log's done record.
"""


def stamp_type(text):
    try:
        datetime.strptime(text, "%Y%m%d_%H%M%S")
    except ValueError:
        raise argparse.ArgumentTypeError(f"{text!r} is not a stamp of the form YYYYMMDD_HHMMSS") from None
    return text


def parse_args(argv=None):
    """Probe 19's: --help ends here, before any file is written. --stamp replaces the stamp taken at start-up. A stamp
    whose log, summary, part 0's case or work copy (main or R) exists already is refused (exit 2; harness-8 of the review
    of 2026-11-28 added part 0's case and part 8's copy, which the run would otherwise refuse only later). Probe 14's
    --skip-part-9 is kept."""
    parser = argparse.ArgumentParser(prog="hysys_cs4_srk_beds_oracle.py", description=HELP, epilog=EPILOG, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--stamp", type=stamp_type, metavar="YYYYMMDD_HHMMSS",
                        help="the stamp in the names of the log, the summary and the work copies (default: the time of start-up)")
    parser.add_argument("--skip-part-9", action="store_true", help="leave out part 9 (the failed column points, about 2 minutes)")
    args = parser.parse_args(argv)
    if args.stamp:
        set_paths(RESULTS, args.stamp)
    for what, path in (("a log", PATHS["log"]), ("a summary", PATHS["summary"]), ("part 0's case", PATHS["part0"]),
                       ("a work copy", os.path.join(RESULTS, f"{WORK_PREFIX}main_{STAMP}.hsc")), ("a work copy", os.path.join(RESULTS, f"{WORK_PREFIX}R_{STAMP}.hsc"))):
        if os.path.exists(path):
            parser.error(f"{what} with this stamp exists already: {path}")
    return args


def entry(argv=None):
    """The command line: parse, run main(), and settle the exit code whatever path main() left by (probe 14's and probe
    19's); the code, purpose_met and what the new oracle's file is are written into the done record and the summary."""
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
                print(f"PROBE 16: {quit_error}", file=sys.stderr, flush=True)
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
                print(f"PROBE 16: the summary could not be written: {write_error}", file=sys.stderr, flush=True)
        code = 1
    if not APP["after_checked"]:
        oracles_after("end")
    if APP.get("watchdog_fired"):  # the watchdog's kill ended the run, whichever thread got here
        code = 3
    if APP["oracle11_changed"] or APP["oracle16_changed"]:  # whatever path main left by (probe 13's form)
        code = 6
    why = {0: "the run reached its end with the oracle saved",
           1: ("an error that is not a COM error (a fault of the probe, or a HYSYS failure the probe judged and raised; the traceback in the log), the start "
               "failing, the session's own HYSYS not ended (after a deadline's kill, the final close's included: see deadline_step), or an error in part 8 "
               "or 9 after the save (a COM error and the process gone included)"),
           4: "not started: the start check refused",
           5: "not started: an input is missing or unreadable, the monitor's Win32 calls cannot be loaded, or a probe-16 oracle or record exists",
           6: "AN ORACLE FILE CHANGED OR UNREADABLE, or the probe-11 oracle is not the recorded one",
           7: "stopped: a block's outcome is not the one the next block needs, a COM error before the save, or the time budget (the summary's outcomes)",
           8: "a deadline ended a block, the final close's included: see deadline_step, its outcome and the monitor's samples"}.get(code, "")
    summary = APP.get("summary")
    met = purpose(summary, code) if summary is not None else {"met": False, "why": "no summary: the run was refused before it began", "exit_code": code}
    rec("done", exit_code=code, why=why, purpose_met=met, oracle=oracle_state(), log=PATHS["log"], summary=PATHS["summary"])
    if summary is not None:
        try:
            summary["exit_code"] = code
            summary["purpose_met"] = met
            summary["oracle16"]["state"] = oracle_state()
            write_json(PATHS["summary"], summary)
        except Exception as write_error:
            print(f"PROBE 16: the summary's exit code could not be written: {write_error}", file=sys.stderr, flush=True)
    if code != 0:
        print(f"PROBE 16 ended with exit code {code} ({why}): see {PATHS['log']}", file=sys.stderr, flush=True)
    return code


if __name__ == "__main__":
    sys.exit(entry())
