"""Run 2 of docs/optimization/M1_RUN_PLAN.md (section 3.1, the entry of 2026-11-28): D0, the case completion, on the real cs4 build.

D0 (sketch2sim/optim/completion.py, completion_exec.py and completion_run.py) completes the fork's unsolved build of Turton's
toluene hydrodealkylation plant (cs4_v12): the package to SRK with its components (decision 15 (5), W16.3), H-101's fired
heater as a heater, R-101 as two beds and a quench mixer (decision 15 (1), without their reaction set and geometry, which D1
writes), V-101's vapour outlet, the seven energy streams with their utility tags, the Recycles RCY-1 and RCY-2 with empty
estimate streams and IsIgnored True, T-101 at 25 stages with its feed at stage 12 and its purity and recovery specifications
created inactive; then it checks the completed inventory against its own plan, saves the case and writes d0_record.json. It
was built and reviewed on its stand-in (tests/optim/standin_fork_build.py; sessions B, B2 and B3) and has never run on HYSYS.
This run is its first. D0 opens, completes, saves and closes the case itself, and every COM call it makes runs in one of its
deadline blocks (D0Timeouts) and is logged as soon as it returns. This driver owns what D0 does not (orch_decisions_b_stage2.md,
point 17): the input checks, the census, the copy of the build into the run folder, the start, run_id, the log, D0's timeouts
and a watchdog above their sum, the monitor, the end checks, the exit codes, and the comparison of the result with its
reference while no oracle exists. Its own COM calls are HysysSession's: the start (DispatchEx and the write of Visible) and the
quit.

Inputs (read only): the fork's build C:/work/Archive/outputs/cs4_v12/ (Toluene Hydrodealkylation.hsc, sha256
e4286f9f...d2ec, the build probe 11 completed: its copy in runs/m1_cs4_oracle/fork/outputs/ has the same sha256) and its IR,
C:/work/Archive/logs/cs4_v12/ (step7_unit_view.json, step9_topology.json and step1_descriptor_result.txt, pinned by sha256:
SOURCE_SHA256); the hand-written design basis (tests/optim/fixtures/cs4_inputs/design_basis.json: components.required and
property_package.name), the completion block (tests/optim/fixtures/cs4/cs4_completion.json), the manifest
(tests/optim/fixtures/cs4_inputs/spec_manifest.json, through spec_manifest.d0_arguments: T-101's two specifications, its
stage count 25 and feed stage 12, and the seven units' utilities with their names), the settings workbook's utilities
(sketch2sim/optim/settings/optim_settings.xlsx, tbl_utilities: each utility's hysys_utility_tag, with the catalogue's
needs_tag, as tests/optim/test_completion_run.py's workbook_utilities builds the table), the tracked sample of D0's record
(tests/optim/fixtures/cs4/d0_record_sample.json, the reference below), these five pinned by the sha256 the review and the
go-ahead saw (INPUT_SHA256); and the probe-11 oracle (its sha256 only, before and after; it is never opened).

The steps (each reached step gets an outcome in the summary's "outcomes", written to the log as soon as it is known):
  0.inputs     every input read and checked before anything is copied or started: the probe-11 oracle's sha256 is the
               recorded one (else exit 6; missing or unreadable, exit 5); the source build's pinned files are there with
               their recorded sha256; the five other inputs at their pinned sha256; the design basis, the block and the
               manifest read by their strict readers; the manifest checked against the block (spec_manifest.check_completion);
               D0's arguments made (spec_manifest.d0_arguments, which refuses a unit with no utility); D0's own checks of
               its step 0 run on the sources' IR (ir_graph, topology_energy, check_arguments); every input's sha256 recorded.
               Every check runs, so that one refusal lists every problem. A failure is exit 5
  0.census     the census of decision 16 (sketch2sim.optim.hysys.census): it must print running [] and may_start True, else
               exit 4 and nothing is copied or started
  0.copy       the run folder runs/m1_cs4/ (git-ignored; the one place outside the results that the run writes, by session
               A5's task): every file of the source build's two folders copied once into fork/outputs/ and fork/logs/ (the
               decision of 2026-11-12: the run folder holds the fork's IR and .hsc under fork/), each copy's sha256 equal to
               its source's; when fork/ exists already, nothing is copied and every file there must equal its source (same
               names, same sha256). Then the Descriptor text's sha256 is recorded in run_manifest.json
               (RunFolder.record_input, as the run folder's docstring asks of the stage that copies a build in), and the IR
               is read from the copy (completion_run.load_ir). A failure is exit 5
  1.start      HysysSession (visible False), its start check, DispatchEx under its start timer (300 s); PID and start time
               recorded; the monitor starts
  2 (D0)       completion_run.run_d0 on the copy, with run_id (run_folder.new_run_id), the driver's log and D0Timeouts below.
               The driver follows D0's own log to name the step that runs (D0Tracker): D0 logs a step when it ends, and the
               step after it is the one that runs. The steps: d0.inputs (D0's step 0), d0.open, d0.read (the case and the
               columns' specification names), d0.plan (P1, P2, P4), d0.build (the check of the block's given lists, then the
               planning), d0.basis_change, d0.basis_release, d0.verdict (the basis change's read-back checks after its
               release, the package and the removals, then P3), d0.structure, d0.structure_release, d0.tags, d0.column,
               d0.specs, d0.read_completed, d0.inventory (step 9: a note that lists problems ends the step as failed),
               d0.save (the handle table and d0/<run_id>/ made, then SaveAs), d0.save_wait, d0.close, d0.record; at stop
               (b), d0.close (unsaved) and d0.stop_b. A deadline's step is named when the session logs its timeout record,
               as the block ends and before D0 logs anything after it (name_deadline): after a kill each later call of
               the block fails at once, so the block that was cut keeps its name; four blocks log their step's last record
               inside their own deadline (d0.read, d0.basis_change, d0.save, d0.close: INSIDE_BLOCK), and when such a
               block's last call returns as the kill acts, the deadline is named by the bound in the timeout record and
               the step named after it gets "not entered". The same naming holds for a deadline whose kill could not end
               HYSYS (exit 1) and for stop (b)'s Close, which D0 records and goes past (exit 7)
  3.quit       the session's own HYSYS quit (killed by its PID and start time only when it does not end)
  3.checks     the census again (no AspenHysys.exe of this run left, one whose thread count cannot be read counted as
               running), the oracle's sha256 again (read up to 5 more times 1 s
               apart before it counts as unreadable), the sources' sha256 again, the run folder's fork/ again (D0 never writes
               fork/: every file there equal to its source, none added, the added names listed; not judged when the session's
               own HYSYS could not be ended, since it may hold the copy open), the other inputs' sha256 again (recorded only:
               D0 was given their values at 0.inputs, and another session may edit a fixture), and D0's outputs: for a
               completed run d0/<run_id>/d0_record.json, read strictly, with its completed_case equal to completed.hsc's size
               and sha256 and its run_id this run's; at stop (b), also when run_d0 raised after D0 logged its stop (b) note
               (a Close that raised), questions.json and report.md at the folder's root, questions.json naming this run_id,
               and no d0/<run_id>/. D0's small outputs are copied into tools/hysys_probes/results/
               (run2_<stamp>_d0_record.json, _questions.json, _report.md); the case stays in the run folder
  3.reference  what the run is checked against while no oracle exists (P16 has not built one): D0's own step 9 (inside D0:
               the completed inventory against its plan; any difference is D0's error exit), and here the run's
               d0_record.json against the tracked sample, the record the same D0 code writes on the cs4 stand-in. Up to 300
               differences are listed, each value cut at 300 characters, the count always given. Those the sample's notes
               name as stand-in artefacts (E-103's test utility, the stand-in's feed stage after the resize, its unknown stage
               pressures) are marked expected, and so is a list that differs only in order (D0's step 9 compares sorted
               lists: HYSYS's order of names is not recorded); the others are findings about the stand-in against HYSYS.
               Recorded, never judged: no difference changes the exit code. Section 3's check against run 1's oracle needs
               the oracle's inventory (each operation's type and ports); P16's record, as planned, holds operation names
               only, so the check needs either such an inventory in P16's record or a later run that reads the oracle

The bounds. D0's twelve deadlines (D0Timeouts, seconds): open 120, read 120 (each of the two reads), change 120 (the whole basis
change, from the first read of the basis, the components, to the read-backs after EndBasisChange: run 1a's write of the
package waited on a box), basis_release 330, structure 120, structure_release 330, tags 120, column 330, specs 330, save 120,
save_wait 30 (a file check, not a COM call), close 120. 120 s is the probes' bound for a block of calls (probe 11's phase A
made the same kinds of calls on this build, on Peng-Robinson, in about 1.1 s: its log probe11_20261113_011736.jsonl, from the
open's record at t = 27.24 s to A.column's at 28.36 s, the basis change about 0.8 s of it). 330 s, the approved bound of a
release (run plan section 2.2), is given to the two releases and to the column and specification blocks, whose writes change
the column with the solver free and may start a solve (the tags are written with the solver free too, and are not expected to
start one). Their sum for one column, total(1), is 2310 s. The watchdog is 3100 s, above its floor of 2830 s: total(1), the
start timer (300 s), the wait for the new PID (10 s) and the worse of two ends, the quit after D0's last block (Quit up to
quit_wait_s, 90 s, the wait for the process to leave up to 90 s, then a kill and kill_wait_s, 30 s: 210 s) or a deadline's
kill (two waits of kill_wait_s, 60 s; no Quit is made after it). The 270 s left cover the driver's own work, the
process-table commands (each up to 60 s) and the write of Visible after the start, which only the watchdog bounds. The driver
refuses to start when the watchdog is below the floor plus 200 s (exit 2, before anything is written). This departs from run
plan section 1 ("twice the estimated time", about 4 minutes here), as point 17 of orch_decisions_b_stage2.md decides: "a
watchdog above the sum of all D0's deadlines". The monitor is probe 19's (the same samples, rule, verdicts and per-interval
series, and the sqlservr.exe processes listed again before each release); its step names and its window baselines come from
D0's log. It samples the session's own AspenHysys.exe every 5 s from the start to the quit: its CPU seconds, whether it has
exited, its working set, its top-level windows and the texts of a dialog's or a new window's children. It never calls HYSYS.
The step a deadline ended is classified from its own samples by probe 15's rule: "solving" at 0.5 CPU s per s or more over
the last 60 s; below 0.05, "waiting: a dialog (#32770)", "waiting: a new window of another class" or "waiting: no new window";
else "unclear". The window baseline is the sample taken when D0 has opened the case (after the start, if the open stalls).
The watchdog, when it fires, kills the session's own HYSYS, writes the summary (the steps reached, the running step's outcome,
the classification, the oracle, the sources, fork/ unless its kill failed, the other inputs, D0's files checked and copied
as far as D0 wrote them) and ends the process with exit 6 when the oracle, a source or fork/ changed, else 3. A Ctrl+C
during the end steps (the quit, the census after, the oracle, the end checks, the summary) is counted by a SIGINT handler
and recorded, never raised, so that every end step runs; the run then ends with exit 1. A source folder or a folder of
fork/ that cannot be listed is a problem of the end checks (exit 6), not an error of the driver.

Exit codes: 0 D0 completed (run_d0 returned "completed": the case saved, d0_record.json written) and the end checks passed;
7 D0 stopped (b) (questions.json and report.md written; P1, P2 or P4 failed before the basis change, or P3 after it); a
deadline that ends stop (b)'s unsaved Close leaves the stop standing (exit 7), and the Close is named in deadline_step and
classified; 8 a deadline of D0 ended a block (HysysSession's SessionTimeout; deadline_step names the block, the monitor
classifies it); 9 D0's error exit: a CompletionError (a read-back or the inventory not as planned, a reaction set attached
before the switch, a name that does not resolve) or a COM error D0 let propagate (pywintypes.com_error, pywin32's
AttributeError forms, an RPC code of a server gone). The log keeps the failed call and every earlier result (point 16), and
D0 makes no further release, save or Close after it; an exit 9 at the wait for the saved file or at the Close of the completed
case leaves d0/<run_id>/ (with completed.hsc when the save wrote it) and no d0_record.json, and at stop (b) a Close that raises
comes after questions.json and report.md; 10 any other exception out of run_d0 (a defect of D0's code, an error of its file
writes, or a call the session refused: the traceback names it), or D0's files not as its result says; 1 a fault of this
driver, the start failing other than by the start check, the session's own HYSYS not ended (by a quit, or by a deadline's
kill: a SessionError that says it "could not be ended"), or Ctrl+C (recorded; the end steps still run); 2 bad arguments, a
stamp whose files exist, or the watchdog below its floor plus 200 s; 3 the watchdog; 4 the start check refused (the census
before the copy, or HysysSession's own check, also just after DispatchEx when no single new process can be told its own);
5 an input missing, unreadable, not at its pinned sha256 or failing its check, or the copy not equal to its source; 6 the
probe-11 oracle not the recorded one before the start, or changed or unreadable at the end, or a source file or a file of
the run folder's fork/ changed or unreadable during the run. 6 outranks the watchdog's 3 and a failed quit's 1.

Its purpose (the auto-mode rule of two runs in a row that stop short): D0 opened the case on HYSYS and every reached step has
a recorded outcome. A run that ends with exit code 0, 7, 8, 9 or 10, with d0.open reached and an outcome for every step it
reached (the summary's "purpose_met"), has met its purpose, whatever D0's result: a stop (b), a deadline, an error exit or a
defect of D0 is what the run is there to find. It stops short on exit 1 to 6, and when D0 ended before it opened the case.

Files: tools/hysys_probes/results/run2_<stamp>.jsonl (the log: every record of D0, of the session and of the monitor, one JSON
line each, written as it comes; a record that cannot be written there is printed on stderr), run2_<stamp>_summary.json, and
the copies of D0's small outputs; the stdout and the stderr are redirected by the command line to run2_<stamp>_stdout.txt
and _stderr.txt. The run folder runs/m1_cs4/ holds fork/ (the copies), run_manifest.json, and D0's
d0/<run_id>/completed.hsc and d0_record.json (or questions.json and report.md).

  --check-inputs   step 0.inputs only, against the real inputs: prints D0's arguments, the timeouts, the watchdog and its
                   floor, and the hashes; starts no HYSYS and writes no file (exit 0 when every check passes, 5 or 6 when
                   one fails, 2 when the watchdog is below its floor plus 200 s)

Run (Git Bash, from the fork's root; the go-ahead first, then --check-inputs, the census and the marker note):
  stamp=$(date +%Y%m%d_%H%M%S); .venv/Scripts/python.exe -X utf8 tools/hysys_probes/hysys_cs4_run2_d0.py --stamp $stamp \\
      > tools/hysys_probes/results/run2_${stamp}_stdout.txt 2> tools/hysys_probes/results/run2_${stamp}_stderr.txt
"""

from __future__ import annotations

import argparse
import ctypes
import hashlib
import inspect
import json
import math
import os
import re
import shutil
import signal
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
if REPO not in sys.path:  # the fork's package: D0, HysysSession, the readers
    sys.path.insert(0, REPO)

RESULTS = os.path.join(HERE, "results")
STAMP = datetime.now().strftime("%Y%m%d_%H%M%S")
T0 = time.time()

# ------------------------------------------------------------------ the inputs, pinned (step 0.inputs)
CASE_FILE = "Toluene Hydrodealkylation.hsc"
IR_FILES = ("step7_unit_view.json", "step9_topology.json")  # completion_run.IR_FILES
DESCRIPTOR_FILE = "step1_descriptor_result.txt"  # run_folder.DESCRIPTOR_TEXT's file
ORACLE11_SHA256 = "e53fc107678c3ff87753acf06b2b65ff5dd0d1a6f9244fba43337fb9245b2b60"  # facts file sections 19 to 22
SOURCE_SHA256 = {  # the cs4_v12 build as probe 11 copied it (runs/m1_cs4_oracle/fork/, the same sha256): read on 2026-11-28
    ("outputs", CASE_FILE): "e4286f9fd70c3d36e7adf35406033e4e0a1579e682e395fcef9733351642d2ec",
    ("logs", "step7_unit_view.json"): "57a5750155791aa7d508e1a4afe5d63679cbdfafc7fc90d6cb41d03b4c1c6171",
    ("logs", "step9_topology.json"): "fe912f17d1f4d47b859edc64b2e14f0c87874fba4c142bb91b51033cff9e1fa5",
    ("logs", DESCRIPTOR_FILE): "b77ecd070b5d4588d9b16b206b41e2535dd991deebb37a92d2a5338ccee5fbba",
}
INPUT_SHA256 = {  # the other inputs as the review and the go-ahead saw them (2026-11-28; the manifest after f2_utilities_note_2.md)
    "design_basis": "2b8d5a87ea8430353b5fba3948a0001380b7b5df2aac5b1b0e2b34387d00ea4b",
    "completion_block": "06ac351393b8538b8b1cc64d71b2a474947a838ecc30fc6b999c3226824312d8",
    "manifest": "2a8c6309cd70a14ba03ddd5d3dc3b8cb0dd576b7b14644555f433d42f40f6cae",
    "workbook": "fb131b0ab2a073762e7e4eeb589622841f6c7b840d9f7b2cba0ab0ef544558e6",
    "sample": "d50b67d8f5239582462c960f7120247b5f1893e0c5e5fa0b1002ea296b32af2d",
}
CONFIG = {  # every place the driver reads or writes outside its results; the tests point them at copies
    "runs_root": os.path.join(REPO, "runs"),
    "run_name": "m1_cs4",  # M1_RUN_PLAN.md section 3: runs/m1_cs4/fork/
    "sources": {"outputs": r"C:\work\Archive\outputs\cs4_v12", "logs": r"C:\work\Archive\logs\cs4_v12"},
    "source_sha256": dict(SOURCE_SHA256),
    "oracle": os.path.join(HERE, "results", "probe11_cs4_oracle.hsc"),  # never opened: hashed only
    "oracle_sha256": ORACLE11_SHA256,
    "design_basis": os.path.join(REPO, "tests", "optim", "fixtures", "cs4_inputs", "design_basis.json"),
    "completion_block": os.path.join(REPO, "tests", "optim", "fixtures", "cs4", "cs4_completion.json"),
    "manifest": os.path.join(REPO, "tests", "optim", "fixtures", "cs4_inputs", "spec_manifest.json"),
    "workbook": os.path.join(REPO, "sketch2sim", "optim", "settings", "optim_settings.xlsx"),
    "sample": os.path.join(REPO, "tests", "optim", "fixtures", "cs4", "d0_record_sample.json"),
    "input_sha256": dict(INPUT_SHA256),  # a test that points the driver at changed copies empties it
}

# ------------------------------------------------------------------ the bounds
TIMEOUTS = {  # D0Timeouts, seconds (module docstring, "The bounds")
    "open_s": 120.0,
    "read_s": 120.0,
    "change_s": 120.0,
    "basis_release_s": 330.0,
    "structure_s": 120.0,
    "structure_release_s": 330.0,
    "tags_s": 120.0,
    "column_s": 330.0,
    "specs_s": 330.0,
    "save_s": 120.0,
    "save_wait_s": 30.0,
    "close_s": 120.0,
}
COLUMNS = 1  # cs4 has one column, T-101: D0Timeouts.total(COLUMNS)
WATCHDOG_S = 3100.0
DRIVER_MARGIN_S = 200.0  # the watchdog's least margin above D0's deadlines and the session's own bounds (a test pins it)
SESSION_BOUNDS = ("kill_wait_s", "start_timeout_s", "quit_wait_s", "pid_wait_s")  # HysysSession's, read by watchdog_floor
STEP_TIMEOUT = {  # the D0 step a deadline can end, and the field of D0Timeouts that bounds it
    "d0.open": "open_s", "d0.read": "read_s", "d0.basis_change": "change_s", "d0.basis_release": "basis_release_s",
    "d0.structure": "structure_s", "d0.structure_release": "structure_release_s", "d0.tags": "tags_s", "d0.column": "column_s",
    "d0.specs": "specs_s", "d0.read_completed": "read_s", "d0.save": "save_s", "d0.close": "close_s",
}
MONITOR_S = 5.0
TRAIL_S = 60.0  # the classification's window: the last 60 s of a step
CPU_SOLVING = 0.5  # CPU s per s at or above which a stall is classified "solving"
CPU_WAITING = 0.05  # CPU s per s below which a stall is classified as waiting
DIALOG_CLASS = "#32770"  # the window class of a Windows dialog box
START_WINDOW_S = 60.0  # the watchdog's fallback takes only a process that started this soon after the start began
FILETIME_EPOCH_S = 11644473600  # seconds from 1601-01-01 to 1970-01-01: a Windows FILETIME from time.time()
ORACLE_REREADS = 5  # an oracle that cannot be read at the end is read again up to 5 times, 1 s apart (probe 19's M-e)
ORACLE_REREAD_S = 1.0

EXIT = {0: "D0 completed",
        1: "a fault of the driver, the start failing other than by the start check, the session's own HYSYS not ended, "
           "or an interruption (Ctrl+C)",
        2: "bad arguments, a stamp whose files exist, or the watchdog not above its floor",
        3: "the watchdog", 4: "the start check refused (before or just after DispatchEx)",
        5: "an input missing, unreadable, not the reviewed one or failing its check, or the copy not equal to its source",
        6: "the oracle not the recorded one, or the oracle, a source or the run folder's fork/ changed or unreadable at the end",
        7: "D0 stopped (b)", 8: "a deadline of D0 ended a block", 9: "D0's error exit (a CompletionError or a COM error)",
        10: "another exception out of run_d0 (a defect of D0's code or of its file writes), or D0's files not as its result "
            "says"}
PURPOSE_CODES = (0, 7, 8, 9, 10)

COM_ERROR_TYPES: tuple = ()  # pywintypes.com_error, added when pywin32 is there (is_com_error); a test adds its stand-in's
try:
    import pywintypes as _pywintypes

    COM_ERROR_TYPES = (_pywintypes.com_error,)
except ImportError:  # pragma: no cover - pywin32 is in the fork's .venv
    pass
RPC_GONE = ("-2147023170", "-2147023174", "-2147023169")  # RPC_S_CALL_FAILED, RPC_S_SERVER_UNAVAILABLE, RPC_S_CALL_FAILED_DNE

APP: dict = {}
PATHS: dict = {}


def set_paths(results, stamp):
    """Every file this run writes under its results folder, from the folder and the stamp (the tests point it elsewhere)."""
    global RESULTS, STAMP
    RESULTS, STAMP = results, stamp
    PATHS.update(
        log=os.path.join(results, f"run2_{stamp}.jsonl"),
        summary=os.path.join(results, f"run2_{stamp}_summary.json"),
        d0_record=os.path.join(results, f"run2_{stamp}_d0_record.json"),
        questions=os.path.join(results, f"run2_{stamp}_questions.json"),
        report=os.path.join(results, f"run2_{stamp}_report.md"),
    )


def reset_state():
    APP.clear()
    APP.update(rec_lock=threading.Lock(), write_lock=threading.Lock(), table=None, session=None, monitor=None, sampler=None,
               summary=None, tracker=None, listed_before=frozenset(), start_pending=False, start_filetime=None,
               baseline_windows=None, labels=[], watchdog_fired=None, quit_failed=None, oracle_changed=False, sha11_after=None,
               session_records={}, exit=os._exit, logging=True)


set_paths(RESULTS, STAMP)
reset_state()


class InputError(Exception):
    """An input is missing, unreadable or fails its check: exit 5 (6 for the probe-11 oracle)."""

    def __init__(self, problems, code=5):
        super().__init__("; ".join(problems))
        self.problems, self.code = list(problems), code


# ------------------------------------------------------------------ the log and small helpers (probe 19's)
def plain(value):
    """A value json writes as it is; anything else as its repr(), which on a COM object makes no COM call (probe 19's)."""
    if isinstance(value, (bool, int, float, str)) or value is None:
        return value
    if isinstance(value, (tuple, list)):
        return [plain(v) for v in value]
    if isinstance(value, dict):
        return {str(k): plain(v) for k, v in value.items()}
    return repr(value)


def rec(event, **kw):
    """One JSON line per record: on stdout (cut at 700 characters) first, then in the log, written and flushed at once,
    under a lock (the monitor writes from its own thread). Never raises, so that a fault of the log never becomes an error
    inside D0's calls: a record that cannot be written to the log is printed on stderr (cut at 2000 characters)."""
    line = None
    try:
        with APP["rec_lock"]:
            entry = {"t": round(time.time() - T0, 2), "event": event, **kw}
            line = json.dumps(entry, default=repr, ensure_ascii=False)
            print(f"[{entry['t']:8.2f}s] {event}: {json.dumps(kw, default=repr, ensure_ascii=False)[:700]}", flush=True)
            if APP.get("logging"):
                with open(PATHS["log"], "a", encoding="utf-8") as handle:
                    handle.write(line + "\n")
            return entry
    except Exception as error:  # noqa: BLE001 - the log must not raise into D0
        try:
            text = line if line is not None else repr({"event": event, **kw})
            print(f"RUN 2: a log record could not be written ({type(error).__name__}: {error}): {text[:2000]}",
                  file=sys.stderr, flush=True)
        except Exception:  # noqa: BLE001
            pass
        return None


def err(error):
    return str(error).replace("\n", " ")[:500]


PYWIN32_ATTRIBUTE_ERROR = re.compile(r"Property '[^']+' can not be set\.|[^\s']+\.[^\s']+")
"""pywin32's two AttributeError forms on a dynamic dispatch object (win32com/client/dynamic.py): a failed lookup,
"<name>.<member>" (the name is "<unknown>" for an object a property returned, else the method that returned it: "Open.Close",
"Item.SetUtilityTagName"; facts file section 19 and the logs of probes 14 and 1), and a refused put, "Property '<name>.<member>'
can not be set.". Python's own AttributeError texts hold spaces, so they never match."""


def is_com_error(error):
    """A COM error: pywin32's pywintypes.com_error (COM_ERROR_TYPES); an AttributeError in one of pywin32's two forms
    (PYWIN32_ATTRIBUTE_ERROR); or an error whose text carries an RPC code of a server that has gone."""
    if COM_ERROR_TYPES and isinstance(error, COM_ERROR_TYPES):
        return True
    if isinstance(error, AttributeError) and PYWIN32_ATTRIBUTE_ERROR.fullmatch(str(error)):
        return True
    return any(code in str(error) for code in RPC_GONE)


def write_json(path, payload):
    """Through a temporary file and os.replace, under one lock, with an in-place fallback (probe 19's)."""
    tmp = f"{path}.{os.getpid()}.{threading.get_ident()}.tmp"
    text = json.dumps(payload, indent=1, default=repr, ensure_ascii=False)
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
    line = "!" * 100 + f"\nRUN 2: {text}\n" + "!" * 100
    print(line, flush=True)
    print(line, file=sys.stderr, flush=True)


def outcome(step, status, **detail):
    """A step's outcome, in the summary and in the log at once (the first outcome of a step stands; a later one is added
    under "then")."""
    summary = APP.get("summary")
    entry = {"status": status, **{k: plain(v) for k, v in detail.items()}}
    if summary is not None:
        known = summary["outcomes"].get(step)
        if known is None:
            summary["outcomes"][step] = entry
        else:
            known.setdefault("then", []).append(entry)
    rec("outcome", step=step, **entry)
    return entry


def label(name):
    """The step that runs now: for the monitor's samples and the summary's list of reached steps. Before each release the
    monitor lists the sqlservr.exe processes again (probe 19 did so before its release)."""
    if name not in APP["labels"]:
        APP["labels"].append(name)
    monitor = APP.get("monitor")
    if monitor is not None:
        if name in ("d0.basis_release", "d0.structure_release"):
            monitor.refresh_due = True  # listed by the monitor's own thread, outside D0's deadlines
        monitor.set(name)


# ------------------------------------------------------------------ D0's steps, from D0's own log
NOTE_STEPS = {  # a "d0" note's step: (the D0 step it ends, the D0 step that runs next); D0 logs a step when it ends
    "inputs": ("d0.inputs", "d0.open"),
    "open": ("d0.open", "d0.read"),
    "read": (None, None),  # the case read: inside d0.read's block, the specification names follow
    "read_specs": ("d0.read", "d0.plan"),
    "plan": ("d0.plan", "d0.build"),  # or d0.close, when P1, P2 or P4 failed: stop (b)
    "build": ("d0.build", "d0.basis_change"),
    "verdict": ("d0.verdict", "d0.structure"),  # or d0.close, when P3 failed: stop (b)
    "structure": ("d0.structure", "d0.structure_release"),
    "release": ("d0.structure_release", "d0.tags"),
    "tags": ("d0.tags", "d0.column"),
    "column": ("d0.column", "d0.specs"),
    "specs": ("d0.specs", "d0.read_completed"),
    "read_completed": ("d0.read_completed", "d0.inventory"),
    "inventory": ("d0.inventory", "d0.save"),
    "save_as": ("d0.save", "d0.save_wait"),
    "saved": ("d0.save_wait", "d0.close"),
    "close": ("d0.close", "d0.record"),  # or d0.stop_b after stop (b)'s unsaved close
    "stop_b": ("d0.stop_b", None),
    "record": ("d0.record", None),
}
BLOCK_EVENTS = {  # D0's events inside a block: the step they belong to
    "d0.basis_change": "d0.basis_change",
    "d0.structure": "d0.structure",
    "d0.release": "d0.structure_release",
    "d0.tags": "d0.tags",
    "d0.column": "d0.column",
    "d0.specs": "d0.specs",
}
NOTE_DETAIL = ("path", "outcome", "waited_s", "problems", "questions", "report", "completed_case", "recycles", "tags",
               "column", "specs", "unit_id")  # the keys of a note kept in its step's outcome (the log keeps the whole note)


def preflight_stopped(preflight):
    """Preflight.stopped from its record: a check whose "passed" is False (P3 pending reads None)."""
    checks = preflight.get("checks") if isinstance(preflight, dict) else None
    return isinstance(checks, list) and any(isinstance(c, dict) and c.get("passed") is False for c in checks)


INSIDE_BLOCK = ("d0.read", "d0.basis_change", "d0.save", "d0.close")
"""The D0 steps whose last record is logged inside their own deadline block (completion_run._from_open's read_specs note;
change_basis's read of package_after; _complete's save_as and close notes): when the block's last call returns as the
deadline's kill acts, the block logs that record, the tracker names the next step, and the deadline is raised as the block
ends. run_d0_step then names the block by the bound in the session's timeout record."""


class D0Tracker:
    """Which of D0's steps runs, from D0's own log records. D0 logs a step when it ends ("d0" notes, completion_run) and each
    call inside a block as it returns (its block events); the step after an ended one is the one that runs. A step ends with
    the outcome "ok", or with the note's own outcome when that says the call raised or did not return, or, for step 9's
    inventory note, when it lists problems (D0 raises its error exit right after that note)."""

    def __init__(self, on_start=None, on_end=None):
        self.running = None
        self.reached = []
        self.ended = {}
        self.saved = False
        self.stop_b_noted = False  # D0's own stop (b) note came: its questions.json and report.md are this run's
        self.last_ended = None
        self.events_in_running = 0  # D0's records since the running step was named (0: none came from it)
        self.on_start, self.on_end = on_start, on_end
        self.start("d0.inputs")  # D0's step 0 runs from the call of run_d0

    def start(self, step):
        if step is None or step == self.running:
            return
        self.running = step
        self.events_in_running = 0
        if step not in self.reached:
            self.reached.append(step)
        if self.on_start is not None:
            self.on_start(step)

    def end(self, step, status="ok", **detail):
        if step not in self.reached:
            self.reached.append(step)
        if step not in self.ended:
            self.ended[step] = status
            if self.on_end is not None:
                self.on_end(step, status, detail)
        self.last_ended = step
        if self.running == step:
            self.running = None

    def update(self, event, record):
        before = self.running
        self._update(event, record)
        if self.running is not None and self.running == before:
            self.events_in_running += 1

    def _update(self, event, record):
        if event == "d0":
            self._note(record)
        elif event in BLOCK_EVENTS:
            self.start(BLOCK_EVENTS[event])
            if event == "d0.basis_change":
                if record.get("read") == "package_after":  # the last read of the change block
                    self.end("d0.basis_change")
                    self.start("d0.basis_release")
                elif record.get("call") == "release":  # change_basis logs the release after it returned
                    self.end("d0.basis_release")
                    self.start("d0.verdict")
        elif event == "d0.read":
            self.start("d0.read_completed" if "d0.specs" in self.reached or "d0.column" in self.reached else "d0.read")

    def _note(self, record):
        step = record.get("step")
        if step not in NOTE_STEPS:
            return
        ended, following = NOTE_STEPS[step]
        said = str(record.get("outcome") or "")
        failed = said.startswith("raised") or said.startswith("did not return")
        if step == "inventory" and record.get("problems"):  # D0 raises its error exit right after this note (step 9)
            said, failed = f"failed: step 9 found {len(record['problems'])} difference(s) from the plan", True
        if step in ("plan", "verdict") and preflight_stopped(record.get("preflight")):
            following = "d0.close"
        if step == "saved":
            self.saved = True
        if step == "stop_b":
            self.stop_b_noted = True
        if step == "close" and not self.saved:
            following = "d0.stop_b"  # stop (b)'s unsaved close: D0 writes its files whatever the close did
        elif failed:
            following = None  # D0 raises at once after a save, a Close or step 9 that failed
        if ended is not None:
            if ended not in self.reached:  # a step that ends without having been named running (none in D0's order)
                self.start(ended)
            detail = {k: record[k] for k in NOTE_DETAIL if k in record}
            if step in ("plan", "verdict"):
                detail["preflight_stopped"] = preflight_stopped(record.get("preflight"))
            self.end(ended, said if failed else "ok", **detail)
        if following is not None:
            self.start(following)


# ------------------------------------------------------------------ step 0.inputs
def source_listing():
    """Every file of the source build's two folders with its sha256: {"outputs": {name: sha256}, "logs": {...}}. A folder
    inside a source folder is a problem (the copy is flat)."""
    listing, problems = {}, []
    for kind, folder in CONFIG["sources"].items():
        if not os.path.isdir(folder):
            problems.append(f"the source folder {folder} is missing")
            continue
        files = {}
        try:
            names = sorted(os.listdir(folder))
        except OSError as error:  # a folder that exists and cannot be listed is a problem, never an escaping error
            problems.append(f"the source folder {folder} cannot be listed ({type(error).__name__}: {err(error)})")
            listing[kind] = files
            continue
        for name in names:
            path = os.path.join(folder, name)
            if os.path.isdir(path):
                problems.append(f"the source folder {folder} holds a folder, {name}: the copy is flat")
                continue
            try:
                files[name] = sha256_of(path)
            except OSError as error:
                problems.append(f"the source file {path} cannot be read ({type(error).__name__}: {err(error)})")
        listing[kind] = files
    for (kind, name), wanted in CONFIG["source_sha256"].items():
        got = listing.get(kind, {}).get(name)
        if kind in listing and got is None and os.path.isfile(os.path.join(CONFIG["sources"][kind], name)):
            continue  # unreadable: listed above
        if kind in listing and got is None:
            problems.append(f"the source file {os.path.join(CONFIG['sources'][kind], name)} is missing")
        elif got is not None and got != wanted:
            problems.append(f"the source file {name} has sha256 {got}, not the recorded {wanted}")
    if problems:
        raise InputError(problems)
    return listing


def oracle_sha256():
    path = CONFIG["oracle"]
    if not os.path.isfile(path):
        raise InputError([f"the probe-11 oracle {path} is missing"], 5)
    try:
        sha = sha256_of(path)
    except OSError as error:
        raise InputError([f"the probe-11 oracle {path} cannot be read ({type(error).__name__}: {err(error)})"], 5) from error
    if sha != CONFIG["oracle_sha256"]:
        raise InputError([f"the probe-11 oracle has sha256 {sha}, not the recorded {CONFIG['oracle_sha256']}"], 6)
    return sha


def workbook_utilities(path):
    """The utilities table as session F's d0_arguments takes it: each tbl_utilities row's hysys_utility_tag, with the
    settings catalogue's needs_tag (as tests/optim/test_completion_run.py's workbook_utilities builds it)."""
    from sketch2sim.optim.settings import loader
    from sketch2sim.optim.settings.catalogue import UTILITY_RULES

    content = loader.read_workbook(path)
    table = {}
    for row in content.wide["tbl_utilities"]:
        name = row.get("utility")
        table[name] = {"hysys_utility_tag": row.get("hysys_utility_tag"), "needs_tag": UTILITY_RULES[name].needs_tag}
    return table


def check_inputs():
    """Step 0.inputs: every input read and checked; nothing written, nothing started. Returns what D0 is given and what the
    record keeps; raises InputError with every problem found (each check runs, so that one refusal lists them all)."""
    from sketch2sim.optim import spec_manifest
    from sketch2sim.optim.completion import ir_graph
    from sketch2sim.optim.completion_run import check_arguments, load_json, read_block, topology_energy
    from sketch2sim.optim.design_basis import load_design_basis

    oracle = oracle_sha256()  # exit 6 before anything else when the oracle is not the recorded one
    problems = []
    got = {"oracle_sha256": oracle}

    def attempt(what, fn):
        try:
            return fn()
        except Exception as error:  # noqa: BLE001 - each problem is listed with its input
            problems.append(f"{what}: {type(error).__name__}: {err(error)}")
            return None

    try:
        got["sources"] = source_listing()
    except InputError as error:
        problems.extend(error.problems)
    hashes = {}
    for key in ("design_basis", "completion_block", "manifest", "workbook", "sample"):
        hashes[key] = attempt(f"the {key.replace('_', ' ')} {CONFIG[key]}", lambda key=key: sha256_of(CONFIG[key]))
    got["hashes"] = hashes
    for key, wanted in (CONFIG.get("input_sha256") or {}).items():
        if hashes.get(key) is not None and hashes[key] != wanted:
            problems.append(f"the {key.replace('_', ' ')} {CONFIG[key]} has sha256 {hashes[key]}, not the reviewed {wanted}")
    basis = attempt("the design basis", lambda: load_design_basis(CONFIG["design_basis"]))
    if basis is not None:
        got["required"] = [str(s) for s in basis.components.required]
        got["package"] = str(basis.property_package.name)
    raw_block = attempt("the completion block", lambda: load_json(CONFIG["completion_block"]))
    block = attempt("the completion block", lambda: read_block(raw_block)) if raw_block is not None else None
    spec = attempt("the manifest", lambda: spec_manifest.read_specification(CONFIG["manifest"]))
    utilities = attempt("the workbook's utilities", lambda: workbook_utilities(CONFIG["workbook"]))
    if block is not None and spec is not None:
        attempt("the manifest against the completion block (spec_manifest.check_completion)",
                lambda: spec_manifest.check_completion(spec, beds=block.beds, tears=block.recycles,
                                                       energy_units=block.energy_units))
    handed = None
    if block is not None and spec is not None and utilities is not None:
        handed = attempt("D0's arguments (spec_manifest.d0_arguments)",
                         lambda: spec_manifest.d0_arguments(spec, energy_units=block.energy_units, utilities=utilities))
    folder = CONFIG["sources"]["logs"]
    unit_view = attempt("the source's step7_unit_view.json", lambda: load_json(os.path.join(folder, IR_FILES[0])))
    topology = attempt("the source's step9_topology.json", lambda: load_json(os.path.join(folder, IR_FILES[1])))
    graph = attempt("the IR graph (completion.ir_graph)", lambda: ir_graph(unit_view)) if unit_view is not None else None
    if topology is not None:
        attempt("step 9's topology (completion_run.topology_energy)", lambda: topology_energy(topology))
    if None not in (block, graph, handed, basis):
        attempt("D0's checks of its step 0 (completion_run.check_arguments)",
                lambda: check_arguments(block, graph, required=got["required"], package=got["package"],
                                        columns=handed["columns"], energy_streams=handed["energy_streams"]))
    sample = attempt("the sample record", lambda: load_json(CONFIG["sample"]))
    if problems:
        raise InputError(problems)
    got.update(block=raw_block, energy_units=list(block.energy_units), columns=handed["columns"],
               energy_streams=handed["energy_streams"], utilities=utilities, sample=sample)
    return got


def input_digest(got):
    """What the log and the summary keep of the inputs (D0's arguments as given, every hash; not the sample itself)."""
    return {"oracle_sha256": got["oracle_sha256"], "sources": got["sources"], "hashes": got["hashes"],
            "required": got["required"], "package": got["package"], "energy_units": got["energy_units"],
            "columns": got["columns"], "energy_streams": got["energy_streams"]}


# ------------------------------------------------------------------ step 0.copy
def fork_listing(folder):
    """Every file of the run folder's fork/outputs and fork/logs with its sha256 (None for a kind whose folder is missing)."""
    out = {}
    for kind, path in (("outputs", folder.fork_output_dir), ("logs", folder.fork_log_dir)):
        try:
            entries = sorted(path.iterdir()) if path.is_dir() else None
        except OSError as error:  # a folder that cannot be listed is a value that fails the comparison, never an error
            out[kind] = {"<unreadable>": f"{type(error).__name__}: {err(error)}"}
            continue
        if entries is None:
            out[kind] = None
            continue
        files = {}
        for p in entries:
            try:
                files[p.name] = sha256_of(p) if p.is_file() else "a folder"
            except OSError as error:
                files[p.name] = f"unreadable: {type(error).__name__}: {err(error)}"
        out[kind] = files
    return out


def copy_build(folder, run_id, sources):
    """Step 0.copy: the source build's two folders copied once into fork/outputs and fork/logs, or, when fork/ exists,
    checked equal to the sources; then the Descriptor text's sha256 recorded and the IR read from the copy."""
    from sketch2sim.optim.completion_run import load_ir

    fork = folder.path / "fork"
    mode = "checked: fork/ existed" if fork.exists() else "copied"
    if mode == "copied":
        for kind, target in (("outputs", folder.fork_output_dir), ("logs", folder.fork_log_dir)):
            target.mkdir(parents=True)
            for name in sources[kind]:
                shutil.copyfile(os.path.join(CONFIG["sources"][kind], name), target / name)
    copied = fork_listing(folder)
    problems = [f"fork/{kind}: {copied[kind]!r} is not the source's listing" for kind in ("outputs", "logs")
                if copied[kind] != sources[kind]]
    if problems:
        raise InputError(problems)
    descriptor = folder.record_input("descriptor_text", folder.descriptor_text, run_id=run_id)
    ir = load_ir(folder)
    for name in IR_FILES:
        if ir.files.get(name) != sources["logs"].get(name):
            raise InputError([f"the IR read from the copy, {name}, does not hash as its source"])
    return {"mode": mode, "run_folder": str(folder.path), "files": copied, "descriptor_text_sha256": descriptor}, ir


# ------------------------------------------------------------------ the monitor (probe 19's, unchanged but for its names)
def safe(fn):
    """fn(), or {"error": text}: a failed read becomes a logged value."""
    try:
        return fn()
    except Exception as error:  # noqa: BLE001
        return {"error": err(error)}


def fl(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    v = float(value)
    return None if math.isnan(v) else v


class WinSampler:
    """What the monitor reads about a process, through Win32 calls (ctypes); it never calls HYSYS. A failed read raises,
    and the monitor logs it as an error value (probe 19's)."""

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
        self.u32.SendMessageTimeoutW.argtypes = [wintypes.HWND, wintypes.UINT, ctypes.c_size_t, ctypes.c_void_p, wintypes.UINT,
                                                 wintypes.UINT, ctypes.POINTER(ctypes.c_size_t)]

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
            _fields_ = [("cb", self.wt.DWORD), ("PageFaultCount", self.wt.DWORD), ("PeakWorkingSetSize", ctypes.c_size_t),
                        ("WorkingSetSize", ctypes.c_size_t), ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                        ("QuotaPagedPoolUsage", ctypes.c_size_t), ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                        ("QuotaNonPagedPoolUsage", ctypes.c_size_t), ("PagefileUsage", ctypes.c_size_t),
                        ("PeakPagefileUsage", ctypes.c_size_t)]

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
        """(text, how it was read): GetWindowTextW, or, when that is empty and ``fallback`` is set, WM_GETTEXT sent with
        SendMessageTimeoutW (SMTO_ABORTIFHUNG | SMTO_BLOCK, 500 ms)."""
        buf = ctypes.create_unicode_buffer(512)
        self.u32.GetWindowTextW(hwnd, buf, 512)
        if buf.value or not fallback:
            return buf.value, "GetWindowTextW" if buf.value else None
        result = ctypes.c_size_t(0)
        buf = ctypes.create_unicode_buffer(512)
        sent = self.u32.SendMessageTimeoutW(hwnd, self.WM_GETTEXT, 512, ctypes.cast(buf, ctypes.c_void_p),
                                            self.SMTO_BLOCK | self.SMTO_ABORTIFHUNG, 500, ctypes.byref(result))
        if not sent:
            return "", f"WM_GETTEXT failed or timed out (error {ctypes.get_last_error()})"
        return buf.value, "WM_GETTEXT" if buf.value else None

    SENDS_PER_SAMPLE = 10  # WM_GETTEXT sends in one sample, at most (each waits up to 500 ms on a busy thread)

    def windows(self, pid, known=None):
        """The process's top-level windows: handle, class, title, visible; for a dialog (#32770), and, once ``known`` holds
        the baseline's handles, for a window whose handle is not in it, the child windows too."""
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
        for line in run.stdout.decode("mbcs", "replace").splitlines():  # as sketch2sim/optim/hysys/processes.py decodes it
            cells = [c.strip('"') for c in line.split('","')]
            if len(cells) >= 2 and cells[0].strip('"').lower() == image.lower():
                try:
                    pids.append(int(cells[1]))
                except ValueError:
                    pass
        return pids


class Monitor:
    """A thread that samples the session's own process every MONITOR_S seconds and writes a "monitor" record; it never
    calls HYSYS (probe 19's). ``label`` names the step that runs, ``since`` when it began; the baseline's window handles are
    passed to the sampler as known, so that a new window's children are read."""

    def __init__(self, sampler, pid, interval):
        self.sampler, self.pid, self.interval = sampler, pid, interval
        self.samples = []
        self.label, self.since = "1.start", time.time()
        self.known = None
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, name="run2-monitor", daemon=True)
        self.sql_pids, self.sql_error = [], None
        self.refresh_due = False  # set by label() before a release; the monitor's thread lists sqlservr.exe again
        self.refresh_sql()

    def refresh_sql(self):
        """List the sqlservr.exe processes again, keeping the ones found before (probe 19's)."""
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
                if self.refresh_due:
                    self.refresh_due = False
                    self.refresh_sql()
                self.sample()
            except Exception as error:  # noqa: BLE001 - a sampling error is kept, and the monitor goes on
                rec("monitor.error", error=f"{type(error).__name__}: {err(error)}")

    def start(self):
        rec("monitor.start", pid=self.pid, interval_s=self.interval, sqlservr_pids=self.sql_pids, sqlservr_error=self.sql_error)
        self._thread.start()

    def stop(self):
        self._stop.set()
        if self._thread.is_alive():
            self._thread.join(timeout=self.interval + 5.0)


def classify(samples, baseline_windows, step, deadline_s=None):
    """Probe 15's rule for a stall (module docstring), from the samples taken while ``step`` ran (probe 19's)."""
    usable = [s for s in samples if s["label"] == step and fl(s.get("cpu_s")) is not None and s.get("exited") is not True
              and (deadline_s is None or fl(s.get("age_s")) is None or s["age_s"] <= deadline_s + 1.0)]
    out = {"label": step, "samples": len(usable),
           "rule": f"over the last {TRAIL_S:.0f} s: solving at >= {CPU_SOLVING} CPU s per s; waiting below {CPU_WAITING}",
           "note": "derived from the monitor's samples (a rule of the probes), not a HYSYS reading"}
    base = {w.get("hwnd"): w for w in baseline_windows} if isinstance(baseline_windows, list) else {}
    new = []
    for s in samples:
        if s["label"] == step and isinstance(s.get("windows"), list):
            for w in s["windows"]:
                was = base.get(w.get("hwnd"))
                if (was is None or (was.get("visible") is False and w.get("visible") is True)) and \
                        all(n.get("hwnd") != w.get("hwnd") for n in new):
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
    out["series"] = [{"t": b["t"], "cpu_rate": round((b["cpu_s"] - a["cpu_s"]) / (b["t"] - a["t"]), 3)}
                     for a, b in zip(usable, usable[1:]) if b["t"] > a["t"]]
    dialogs = [w for w in new if w.get("class") == DIALOG_CLASS]
    others = sorted({str(w.get("class")) for w in new if w.get("class") != DIALOG_CLASS})
    if rate is None:
        out["verdict"] = "unclear: no time between the samples"
    elif rate >= CPU_SOLVING:
        out["verdict"] = "solving"
    elif rate < CPU_WAITING:
        if dialogs:
            out["verdict"] = "waiting: a dialog (#32770)"
        elif others:
            out["verdict"] = f"waiting: a new window of another class ({', '.join(others)})"
        else:
            out["verdict"] = "waiting: no new window"
    else:
        out["verdict"] = "unclear"
    return out


def take_baseline(why):
    """One monitor sample whose windows become the baseline of the classification (when D0 has opened the case)."""
    monitor = APP.get("monitor")
    if monitor is None:
        return
    s = safe(monitor.sample)
    windows = s.get("windows") if isinstance(s, dict) else None
    if isinstance(windows, list):
        APP["baseline_windows"] = windows
        monitor.known = [w.get("hwnd") for w in windows]
    rec("monitor.baseline", why=why, windows=len(windows) if isinstance(windows, list) else windows)


# ------------------------------------------------------------------ the log D0 is given
def d0_log(event, record):
    """The log callable D0 is given (point 17): each record written at once, and D0's step followed (D0Tracker). It never
    raises into D0."""
    try:
        rec(event, **{str(k): v for k, v in dict(record).items()})
        tracker = APP.get("tracker")
        if tracker is not None:
            tracker.update(event, record)
            if event == "d0" and record.get("step") == "open":
                take_baseline("D0 has opened the case")
    except Exception as error:  # noqa: BLE001 - recorded; the log must not raise into D0
        rec("log.error", error=f"{type(error).__name__}: {err(error)}", source_event=str(event))


def name_deadline(seconds):
    """The D0 step whose deadline fired, from the tracker's state when the session logs its timeout record: as the block
    ends, before D0 logs anything after it (D0 may go on: stop (b) writes its files after a Close's deadline). It is the
    running step; or, when that step has no record yet, the last ended step logs its last record inside its own deadline
    (INSIDE_BLOCK) and has the timeout's bound while the running step has not, that last ended step; or, when no step runs,
    the last ended step. It applies to every deadline: the SessionTimeout (exit 8), the SessionError of a deadline whose kill
    could not end HYSYS (exit 1), and a deadline that D0 records and goes past (stop (b)'s Close, exit 7)."""
    tracker = APP.get("tracker")
    if tracker is None:
        return None
    running, last = tracker.running, tracker.last_ended
    if running is None:
        return last
    if (tracker.events_in_running == 0 and last in INSIDE_BLOCK and seconds is not None
            and TIMEOUTS.get(STEP_TIMEOUT.get(last)) == seconds and TIMEOUTS.get(STEP_TIMEOUT.get(running)) != seconds):
        return last
    return running


def session_log(event, record):
    APP["session_records"][event] = dict(record)
    if event == "timeout":  # a deadline of D0 fired: its step is named now (name_deadline)
        APP["deadline_named"] = name_deadline(record.get("seconds"))
    rec(f"session.{event}", **record)


# ------------------------------------------------------------------ step 3: the end checks and the reference
def oracle_after(where):
    """The oracle's sha256 against the recorded one, read again up to ORACLE_REREADS times before it counts as
    unreadable; a difference is logged and printed loudly, and makes the exit code 6."""
    path, error = CONFIG["oracle"], None
    for attempt in range(1 + ORACLE_REREADS):
        try:
            APP["sha11_after"] = sha256_of(path)
            break
        except OSError as caught:
            error = caught
            if attempt < ORACLE_REREADS:
                time.sleep(ORACLE_REREAD_S)
    else:
        APP["sha11_after"] = f"unreadable: {type(error).__name__}: {err(error)}"
    APP["oracle_changed"] = APP["sha11_after"] != CONFIG["oracle_sha256"]
    rec("oracle11.after", where=where, sha256=APP["sha11_after"], unchanged=not APP["oracle_changed"])
    if APP["oracle_changed"]:
        banner(f"THE PROBE-11 ORACLE CHANGED OR CANNOT BE READ ({where}): {path}")
    return APP["oracle_changed"]


def still_running():
    """The running AspenHysys.exe processes after the quit, the entries listed before the start left out (probe 19's)."""
    from sketch2sim.optim.hysys import census

    table = APP["table"]
    if table is None:
        return []
    now = census(table)
    # an entry whose thread count cannot be read counts as running, as the start check of decision 16 counts it
    left = sorted((now.running | now.unreadable) - APP["listed_before"]) if now.error is None else f"unknown: {now.error}"
    if left:
        print(f"RUN 2: AspenHysys.exe is still running (or its thread count cannot be read) at the exit: {left}. The driver "
              "kills only the process it started. Unless you started HYSYS yourself during the run, end it in the Task "
              "Manager.", file=sys.stderr, flush=True)
    return left


def stopped_b(tracker):
    """D0 logged its stop (b) note: questions.json and report.md are written (also when run_d0 raised after them, a Close
    that raised: rendering 13 of stage 2's task 1)."""
    return tracker is not None and getattr(tracker, "stop_b_noted", False)


def d0_outputs(folder, run_id, result, tracker=None):
    """D0's files against its result (point 7: the record is the commit point). Returns (problems, what was found). For a
    completed run: the record, read strictly, with completed_case equal to the file and this run_id. At stop (b): both root
    files, questions.json naming this run_id, and no d0/<run_id>/."""
    from sketch2sim.optim.completion_run import COMPLETED_CASE, D0_DIR, QUESTIONS_FILE, RECORD_FILE, REPORT_FILE, load_json

    out = folder.path / D0_DIR / run_id
    questions = folder.path / QUESTIONS_FILE
    found = {"d0_dir": sorted(p.name for p in out.iterdir()) if out.is_dir() else None,
             "questions": questions.is_file(), "report": (folder.path / REPORT_FILE).is_file()}
    problems = []
    if result is not None and result.outcome == "completed":
        record_path, case = out / RECORD_FILE, out / COMPLETED_CASE
        if not record_path.is_file() or not case.is_file():
            problems.append(f"completed, and {out} holds {found['d0_dir']}")
            return problems, found
        record = load_json(record_path)
        found["record"] = str(record_path)
        cc = record.get("completed_case") or {}
        actual = {"path": f"{D0_DIR}/{run_id}/{COMPLETED_CASE}", "size": case.stat().st_size, "sha256": sha256_of(case)}
        found["completed_case"] = actual
        if cc != actual:
            problems.append(f"the record's completed_case {cc} is not the file's {actual}")
        if record.get("run_id") != run_id:
            problems.append(f"the record's run_id {record.get('run_id')!r} is not {run_id!r}")
        if str(result.record) != str(record_path) or str(result.case) != str(case):
            problems.append(f"the result names {result.record} and {result.case}")
    elif (result is not None and result.outcome == "stop_b") or stopped_b(tracker):
        if not (found["questions"] and found["report"]):
            problems.append("stop (b), and questions.json or report.md is missing")
        else:
            named = safe(lambda: load_json(questions).get("run_id"))
            found["questions_run_id"] = named
            if named != run_id:
                problems.append(f"stop (b), and questions.json names run_id {named!r}, not {run_id!r}")
        if found["d0_dir"] is not None:
            problems.append(f"stop (b), and {out} exists")
    return problems, found


def copy_outputs(folder, run_id, result, tracker=None):
    """D0's small outputs copied into the results folder (the run folder is git-ignored): its record, or stop (b)'s files
    whenever D0 logged its stop (b) note in this run (a later stop (b) replaces the root files, so an earlier run's files
    are never copied as this run's)."""
    from sketch2sim.optim.completion_run import QUESTIONS_FILE, RECORD_FILE, REPORT_FILE, load_json

    copied = {}
    pairs = [(folder.path / "d0" / run_id / RECORD_FILE, PATHS["d0_record"])]
    if (result is not None and result.outcome == "stop_b") or stopped_b(tracker):
        named = safe(lambda: load_json(folder.path / QUESTIONS_FILE).get("run_id"))
        if named == run_id:  # never an earlier run's root files as this run's
            pairs += [(folder.path / QUESTIONS_FILE, PATHS["questions"]), (folder.path / REPORT_FILE, PATHS["report"])]
    for source, target in pairs:
        if source.is_file():
            shutil.copyfile(source, target)
            copied[os.path.basename(target)] = sha256_of(target)
    return copied


REFERENCE_SKIPPED = ("run_id", "inputs", "completed_case")  # run-specific by design: the run's own id, hashes and file
REFERENCE_EXPECTED = {  # paths where the sample holds a stand-in artefact (b2_stage2b_handback.md, section 3)
    "tags.E-103.utility": "the sample's E-103 utility is a test value (MP Steam); the manifest names LP Steam",
    "tags.E-103.hysys_utility_tag": "as tags.E-103.utility",
    "tags.E-103.read_back": "as tags.E-103.utility",
    "columns.T-101.feed_stages_after_resize": "the stand-in's rounding of 12.5 (13__Main Tower); HYSYS's move is not recorded",
    "columns.T-101.top_kPa": "the stand-in's stage pressures read unknown (null)",
    "columns.T-101.bottom_kPa": "the stand-in's stage pressures read unknown (null)",
}
REFERENCE_ORDER = ("the same items in another order (D0's step 9 compares sorted lists, since HYSYS's order of names is "
                   "not recorded)")
REFERENCE_LIMIT = 300  # differences listed, at most (the count is always given); each value is cut at 300 characters
ABSENT = "<absent>"


def same(a, b):
    if isinstance(a, bool) or isinstance(b, bool):
        return a is b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        if math.isnan(a) or math.isnan(b):
            return False
        return a == b or abs(a - b) <= 1e-9 * max(abs(a), abs(b))
    return a == b


def canonical(value):
    return json.dumps(value, sort_keys=True, default=repr, ensure_ascii=False)


def order_only(sample, run):
    """Two lists that differ only in the order of their items."""
    return (isinstance(sample, list) and isinstance(run, list) and canonical(sample) != canonical(run)
            and sorted(map(canonical, sample)) == sorted(map(canonical, run)))


def differences(sample, run, path=""):
    """Every place where two JSON values differ: (path, the sample's value, the run's). Mappings are compared key by key;
    lists of the same length item by item, unless they differ only in order (one difference, the whole lists); a list
    whose length differs is one difference."""
    if isinstance(sample, dict) and isinstance(run, dict):
        for key in sorted(set(sample) | set(run), key=str):
            where = f"{path}.{key}" if path else str(key)
            if key not in sample:
                yield where, ABSENT, run[key]
            elif key not in run:
                yield where, sample[key], ABSENT
            else:
                yield from differences(sample[key], run[key], where)
    elif isinstance(sample, list) and isinstance(run, list) and len(sample) == len(run) and not order_only(sample, run):
        for index, (a, b) in enumerate(zip(sample, run)):
            yield from differences(a, b, f"{path}[{index}]")
    elif isinstance(sample, list) and isinstance(run, list):
        if canonical(sample) != canonical(run):
            yield path, sample, run
    elif not same(sample, run):
        yield path, sample, run


def short(value):
    text = json.dumps(value, default=repr, ensure_ascii=False)
    return value if len(text) <= 300 else text[:300] + "..."


def compare_with_sample(record, sample):
    """Step 3.reference: the run's d0_record.json against the tracked sample, recorded, never judged."""
    found = []
    for key in sorted(set(sample) | set(record), key=str):
        if key in REFERENCE_SKIPPED:
            continue
        for where, a, b in differences({key: sample.get(key, ABSENT)}, {key: record.get(key, ABSENT)}):
            reason = next((why for p, why in REFERENCE_EXPECTED.items() if where == p or where.startswith(p + "[")), None)
            if reason is None and order_only(a, b):
                reason = REFERENCE_ORDER
            found.append({"path": where, "sample": short(a), "run": short(b), "expected": reason})
    unexpected = [d for d in found if d["expected"] is None]
    return {"against": "tests/optim/fixtures/cs4/d0_record_sample.json (D0's record on the cs4 stand-in)",
            "skipped_keys": list(REFERENCE_SKIPPED), "differences": len(found), "unexpected": len(unexpected),
            "expected": len(found) - len(unexpected), "listed": found[:REFERENCE_LIMIT],
            "note": "recorded, never judged: an unexpected difference is a place where the stand-in and HYSYS differ"}


# ------------------------------------------------------------------ the watchdog (probe 19's)
def watchdog(seconds):
    """After ``seconds`` kill the session's own HYSYS (its PID and start time) and leave, with the summary written first
    (the status, the step that ran with its outcome "ended by the watchdog", the reached steps, the monitor's
    classification, the oracle's hash, the sources and fork/ as far as they can be read, the processes) and a line on
    stderr. While the start is still pending, probe 13's rule is used instead (exactly one new running AspenHysys.exe that
    started within the window). The exit code is 6 when the oracle, a source or fork/ changed, else 3 (as finish's)."""
    from sketch2sim.optim.hysys import census

    time.sleep(seconds)
    pid = started = None
    killed = False
    changed = False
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
        tracker = APP.get("tracker")
        running = tracker.running if tracker is not None and tracker.running is not None else (
            APP["labels"][-1] if APP["labels"] else None)
        rec("watchdog", seconds=seconds, pid=pid, started=started, killed=killed, running=running, **found)
        print(f"RUN 2: watchdog after {seconds} s: PID {pid} killed {killed}; see {PATHS['log']}", file=sys.stderr, flush=True)
        if killed:
            deadline = time.monotonic() + 10.0
            while time.monotonic() < deadline and pid in census(table).running:
                time.sleep(0.5)
        for what, fn in (("oracle", lambda: oracle_after("watchdog")), ("processes", still_running)):
            try:
                APP[f"watchdog_{what}"] = fn()
            except Exception as error:  # noqa: BLE001
                print(f"RUN 2: the watchdog's look at the {what}: {error}", file=sys.stderr, flush=True)
        try:
            summary = APP["summary"]
            if summary is not None:
                got, folder = APP.get("got"), APP.get("folder")
                if got is not None:
                    try:
                        summary["sources_after"] = {"unchanged": source_listing() == got["sources"]}
                    except InputError as error:  # a pinned source changed, went missing or cannot be read
                        summary["sources_after"] = {"unchanged": False, "problems": error.problems}
                    before = got.get("hashes") or {}
                    hashes_now = {key: safe(lambda key=key: sha256_of(CONFIG[key])) for key in before}
                    summary["inputs_after"] = {"changed": sorted(k for k, v in hashes_now.items() if v != before[k]),
                                               "hashes": hashes_now}
                if got is not None and folder is not None:
                    if killed:
                        summary["fork_after"] = safe(lambda: {"unchanged": fork_listing(folder) == {
                            k: got["sources"][k] for k in ("outputs", "logs")}})
                    else:  # as finish after a failed quit: HYSYS may still hold the copy open
                        summary["fork_after"] = {"unchanged": None, "note": "not judged: the watchdog could not end the "
                                                 "session's own HYSYS, which may hold the copy open"}
                    run_id = summary.get("run_id")
                    if run_id:
                        summary["outputs"] = safe(lambda: dict(zip(("problems", "found"), d0_outputs(folder, run_id, None,
                                                                                                    tracker))))
                        copied = safe(lambda: copy_outputs(folder, run_id, None, tracker))
                        if isinstance(summary["outputs"], dict):
                            summary["outputs"]["copied"] = copied
                changed = bool(APP.get("oracle_changed")) or any(
                    isinstance(summary.get(k), dict) and summary[k].get("unchanged") is False
                    for k in ("sources_after", "fork_after"))
                code = 6 if changed else 3
                if running is not None:
                    outcome(running, "ended by the watchdog", seconds=seconds)
                summary["reached"] = list(APP["labels"])
                summary["d0"]["running_at_end"] = running
                summary["status"] = f"watchdog after {seconds} s (PID {pid} killed {killed})"
                summary["exit_code"] = code
                summary["exit_meaning"] = EXIT[code]
                summary["purpose_met"] = {"met": False, "why": "the watchdog ended the run", "reached": list(APP["labels"]),
                                          "missing": [s for s in APP["labels"] if s not in summary["outcomes"]]}
                summary["still_running"] = APP.get("watchdog_processes")
                summary["oracle11"].update(sha256_after=APP["sha11_after"], unchanged=not APP["oracle_changed"])
                monitor = APP.get("monitor")
                if monitor is not None and running is not None:
                    summary["monitor"] = {"at_end": classify(list(monitor.samples), APP.get("baseline_windows"), running,
                                                             TIMEOUTS.get(STEP_TIMEOUT.get(running)))}
                write_json(PATHS["summary"], summary)
        except Exception as error:  # noqa: BLE001
            print(f"RUN 2: the watchdog's summary: {error}", file=sys.stderr, flush=True)
    finally:  # whatever failed above, the run ends here
        APP["exit"](6 if changed or APP.get("oracle_changed") else 3)


def start_watchdog(seconds):
    threading.Thread(target=watchdog, args=(seconds,), name="run2-watchdog", daemon=True).start()


def session_bounds(session_options=None):
    """HysysSession's bounds that the watchdog's floor reads: its defaults, with any a test gives in its options."""
    from sketch2sim.optim.hysys import HysysSession

    params = inspect.signature(HysysSession.__init__).parameters
    bounds = {name: float(params[name].default) for name in SESSION_BOUNDS}
    bounds.update({k: float(v) for k, v in (session_options or {}).items() if k in SESSION_BOUNDS})
    return bounds


def watchdog_floor(bounds):
    """What the watchdog must lie above: D0's deadlines for one column (D0Timeouts.total), the start (the start timer and
    the wait for the new PID), and the worse of two ends: the quit after D0's last block (Quit up to quit_wait_s, the wait
    for the process to leave up to quit_wait_s, then a kill and kill_wait_s), or a deadline that fires (its kill's two waits
    of kill_wait_s; the quit then makes no Quit, since the case and the application are gone)."""
    from sketch2sim.optim.completion_run import D0Timeouts

    b = bounds if isinstance(bounds, dict) else {k: getattr(bounds, k) for k in SESSION_BOUNDS}
    end = max(2 * b["kill_wait_s"], 2 * b["quit_wait_s"] + b["kill_wait_s"])
    return D0Timeouts(**TIMEOUTS).total(COLUMNS) + b["start_timeout_s"] + b["pid_wait_s"] + end


# ------------------------------------------------------------------ main
def new_summary():
    from sketch2sim.optim.completion_run import D0Timeouts

    total = D0Timeouts(**TIMEOUTS).total(COLUMNS)
    return {"run": "run 2", "stamp": STAMP, "run_plan": "docs/optimization/M1_RUN_PLAN.md, section 3.1 (run 2's entry)",
            "script": "tools/hysys_probes/hysys_cs4_run2_d0.py", "script_sha256": APP.get("script_sha256"),
            "log": os.path.basename(PATHS["log"]), "status": "started", "exit_code": None, "exit_meaning": None,
            "purpose_met": None, "run_folder": os.path.join(CONFIG["runs_root"], CONFIG["run_name"]), "run_id": None,
            "timeouts": dict(TIMEOUTS), "timeouts_total_s": total, "watchdog_s": WATCHDOG_S,
            "watchdog_floor_s": APP.get("watchdog_floor_s"), "monitor_s": MONITOR_S,
            "inputs": None, "census_before": None, "copy": None, "start": None,
            "d0": {"result": None, "error": None, "running_at_end": None}, "reached": [], "outcomes": {},
            "deadline_step": None, "monitor": None, "outputs": None, "reference": None, "session_exit": None,
            "still_running": None, "oracle11": {"sha256_before": None, "sha256_after": None, "unchanged": None},
            "sources_after": None, "fork_after": None, "inputs_after": None}


def purpose(summary, code):
    """The run's purpose (run plan section 3.1): D0 opened the case on HYSYS (d0.open reached) and the run ended with exit
    code 0, 7, 8, 9 or 10, every reached step having an outcome."""
    reached = summary["reached"]
    missing = [s for s in reached if s not in summary["outcomes"]]
    opened = "d0.open" in reached
    met = code in PURPOSE_CODES and not missing and opened
    why = (f"exit code {code}: {EXIT.get(code, '?')}" if code not in PURPOSE_CODES else
           f"steps without an outcome: {missing}" if missing else
           "D0 ended before it opened the case: no COM call of D0 was made" if not opened else
           "D0 ran on HYSYS and every reached step has a recorded outcome")
    return {"met": met, "why": why, "reached": reached, "missing": missing}


def d0_failure(error):
    """The exit code and the kind of an exception out of run_d0 (point 16)."""
    from sketch2sim.optim.completion import CompletionError
    from sketch2sim.optim.hysys import SessionError, SessionTimeout

    if isinstance(error, SessionTimeout):
        return 8, "deadline"
    if isinstance(error, SessionError):
        if "could not be ended" in str(error):  # session.py, _after_timeout: the kill did not end the own HYSYS
            return 1, "the session's own HYSYS could not be ended"
        return 10, "raised (not D0's error exit: the session refused a call of D0)"
    if isinstance(error, CompletionError):
        return 9, "D0's error exit (CompletionError)"
    if is_com_error(error):
        return 9, "D0's error exit (a COM error)"
    return 10, "raised (not D0's error exit: a defect of D0's code or an error of its file writes)"


def blamed_step(tracker, code):
    """The D0 step an exception out of run_d0 belongs to: the step that runs, else the last that ended. For a deadline
    (code 8) with no record from the running step yet: when the last ended step is one whose last record is logged inside
    its block (INSIDE_BLOCK), and the session's timeout record gives that step's bound and not the running step's, the
    deadline was that block's (its last call returned as the kill acted)."""
    step = tracker.running or tracker.last_ended or "d0.inputs"
    if code != 8 or tracker.running is None or tracker.events_in_running:
        return step
    seconds = (APP["session_records"].get("timeout") or {}).get("seconds")
    last = tracker.last_ended
    bound = TIMEOUTS.get(STEP_TIMEOUT.get(last))
    if last in INSIDE_BLOCK and seconds is not None and bound == seconds and TIMEOUTS.get(STEP_TIMEOUT.get(step)) != seconds:
        return last
    return step


def classify_deadline(step):
    monitor = APP.get("monitor")
    if monitor is None:
        return {"label": step, "samples": 0, "verdict": "unclear: the monitor did not run"}
    return classify(list(monitor.samples), APP.get("baseline_windows"), step, TIMEOUTS.get(STEP_TIMEOUT.get(step)))


def deadline_detail(judged):
    return {"classification": judged.get("verdict"),
            "new_windows": [{"class": w.get("class"), "title": w.get("title"), "visible": w.get("visible"),
                             "texts": [c.get("text") for c in w.get("children", [])]} for w in judged.get("new_windows", [])]}


def run_d0_step(session, folder, run_id, got, ir, summary):
    """Step 2: run_d0 under the tracker. Returns (exit code, D0Result or None)."""
    from sketch2sim.optim.completion_run import D0Timeouts, run_d0

    tracker = D0Tracker(on_start=label, on_end=lambda step, status, detail: outcome(step, status, **detail))
    APP["tracker"] = tracker
    case_path = folder.fork_output_dir / CASE_FILE
    try:
        result = run_d0(session, folder=folder, run_id=run_id, case_path=case_path, ir=ir, block=got["block"],
                        required=got["required"], package=got["package"], columns=got["columns"],
                        energy_streams=got["energy_streams"], timeouts=D0Timeouts(**TIMEOUTS), log=d0_log)
    except Exception as error:  # noqa: BLE001 - classified: D0's exits and its defects
        code, kind = d0_failure(error)
        named = APP.get("deadline_named")
        deadline = named is not None and (code == 8 or (code == 1 and "could not be ended" in str(error)))
        step = named if deadline else blamed_step(tracker, code)
        detail = {"error": f"{type(error).__name__}: {err(error)}", "kind": kind}
        if code in (1, 10):
            detail["traceback"] = traceback.format_exc()[-3000:]
        if code == 8 or deadline:
            summary["deadline_step"] = step
            judged = classify_deadline(step)
            summary["monitor"] = {"deadline": judged}
            detail.update(deadline_detail(judged), timeout=APP["session_records"].get("timeout"))
        status = "deadline" if code == 8 else kind
        if step in tracker.ended:  # the step ended (its note logged) before the error: the error comes after it
            outcome(step, f"then {status}", **detail)
        else:
            tracker.end(step, f"{status}: {type(error).__name__}: {err(error)}", **detail)
        if tracker.running is not None and tracker.running != step:  # named after the block's last record (INSIDE_BLOCK)
            tracker.end(tracker.running, f"not entered: the deadline of {step} fired as its block ended")
        summary["d0"].update(error=f"{type(error).__name__}: {err(error)}", kind=kind, running_at_end=step)
        rec("d0.raised", step=step, kind=kind, error=f"{type(error).__name__}: {err(error)}",
            traceback=traceback.format_exc()[-3000:])
        return code, None
    except BaseException:  # Ctrl+C: the running step's outcome first; main records the interruption
        if tracker.running is not None:
            tracker.end(tracker.running, "interrupted")
        raise
    finally:
        summary["reached"] = list(APP["labels"])
    summary["d0"]["result"] = {"outcome": result.outcome, "close": result.close, "record": str(result.record) if result.record
                               else None, "case": str(result.case) if result.case else None,
                               "questions": str(result.questions) if result.questions else None,
                               "report": str(result.report) if result.report else None,
                               "preflight_passed": result.preflight.passed, "preflight_stopped": result.preflight.stopped}
    for step in list(tracker.reached):  # a step D0 returned from without its note (none is expected) gets the result
        if step not in tracker.ended:
            tracker.end(step, f"D0 returned {result.outcome!r} with this step open")
    caught = APP.get("deadline_named")  # a deadline that D0 recorded and went past: stop (b)'s Close; the stop stands
    if caught is None:
        caught = next((step for step, status in tracker.ended.items() if str(status).startswith("did not return")), None)
    if caught is not None and summary["deadline_step"] is None:
        summary["deadline_step"] = caught
        judged = classify_deadline(caught)
        summary["monitor"] = {"deadline": judged}
        outcome(caught, "then classified: the deadline ended this call; D0's stop (b) stands", **deadline_detail(judged))
    return (0 if result.outcome == "completed" else 7), result


def end_checks(summary, folder, run_id, result, code, got):
    """Step 3.checks: the sources, fork/ and the other inputs against the start, D0's files against its result. Returns
    the exit code."""
    label("3.checks")
    problems = []
    try:
        sources_now = source_listing()
        summary["sources_after"] = {"unchanged": sources_now == got["sources"]}
        if sources_now != got["sources"]:
            problems.append("a source file changed during the run")
    except InputError as error:
        summary["sources_after"] = {"unchanged": False, "problems": error.problems}
        problems.extend(error.problems)
    hashes_now = {key: safe(lambda key=key: sha256_of(CONFIG[key])) for key in got["hashes"]}
    changed_inputs = sorted(key for key, sha in hashes_now.items() if sha != got["hashes"][key])
    summary["inputs_after"] = {"unchanged": not changed_inputs, "changed": changed_inputs, "hashes": hashes_now,
                               "note": "D0 was given these inputs as values read at 0.inputs: a change after it is recorded "
                                       "(another session may edit a fixture) and does not change the exit code"}
    if changed_inputs:
        rec("inputs.changed", changed=changed_inputs)
    fork_now = fork_listing(folder)
    expected = {k: got["sources"][k] for k in ("outputs", "logs")}
    added = {k: sorted(set(fork_now.get(k) or {}) - set(expected[k])) for k in expected}
    summary["fork_after"] = {"unchanged": fork_now == expected, "added": added, "files": fork_now}
    if fork_now != expected:
        if APP["quit_failed"]:  # HYSYS may hold the copy open: not judged, and the exit stays 1
            summary["fork_after"]["note"] = "not judged: the session's own HYSYS could not be ended and may hold the copy open"
        else:
            problems.append("the run folder's fork/ changed or cannot be read at the end (D0 never writes fork/)")
    if APP["oracle_changed"]:
        problems.append("the probe-11 oracle changed or cannot be read")
    tracker = APP.get("tracker")
    outputs_problems, found = d0_outputs(folder, run_id, result, tracker)
    summary["outputs"] = {"problems": outputs_problems, "found": found,
                          "copied": copy_outputs(folder, run_id, result, tracker)}
    if problems:
        outcome("3.checks", "failed", problems=problems + outputs_problems)
        return 6
    if outputs_problems:
        outcome("3.checks", "D0's files are not as its result says", problems=outputs_problems)
        return 10 if code in (0, 7) else code
    outcome("3.checks", "ok", inputs_changed_after_their_read=changed_inputs)
    return code


def reference_step(summary, folder, run_id, result, got):
    label("3.reference")
    if result is None or result.outcome != "completed":
        summary["reference"] = {"not_compared": "D0 wrote no d0_record.json in this run"}
        outcome("3.reference", "not compared: no record")
        return
    from sketch2sim.optim.completion_run import load_json

    record = load_json(result.record)
    summary["reference"] = compare_with_sample(record, got["sample"])
    outcome("3.reference", "compared (recorded, never judged)", differences=summary["reference"]["differences"],
            unexpected=summary["reference"]["unexpected"])


def steps(state, summary, *, table, dispatch, sampler, session_options):
    """Steps 0.inputs to 2: returns the exit code; ``state`` keeps what the end steps need (the folder, run_id, the
    session, the inputs, D0's result), so that they run whatever happened here."""
    from sketch2sim.optim.hysys import HysysSession, StartRefused, WindowsProcessTable, census
    from sketch2sim.optim.run_folder import RunFolder, new_run_id

    label("0.inputs")
    try:
        got = check_inputs()
    except InputError as error:
        outcome("0.inputs", "refused", problems=error.problems)
        summary["status"] = f"refused: {err(error)}"
        return error.code
    state["got"] = APP["got"] = got
    summary["inputs"] = input_digest(got)
    summary["oracle11"]["sha256_before"] = got["oracle_sha256"]
    outcome("0.inputs", "ok", e103=got["energy_streams"].get("E-103"))
    label("0.census")
    table = table if table is not None else WindowsProcessTable()
    APP["table"] = table
    before = census(table)
    APP["listed_before"] = before.listed if before.error is None else frozenset()
    summary["census_before"] = {"running": sorted(before.running), "ended": sorted(before.ended),
                                "unreadable": sorted(before.unreadable), "may_start": before.may_start, "error": before.error}
    if not before.may_start:
        outcome("0.census", "refused", **summary["census_before"])
        summary["status"] = "refused: the census does not allow a start"
        return 4
    outcome("0.census", "ok", **summary["census_before"])
    label("0.copy")
    run_id = new_run_id()
    summary["run_id"] = state["run_id"] = run_id
    folder = RunFolder(CONFIG["runs_root"], CONFIG["run_name"])
    try:
        copied, ir = copy_build(folder, run_id, got["sources"])
    except Exception as error:  # noqa: BLE001 - an input problem (InputError, RunFolderError, an IR file unreadable)
        outcome("0.copy", "refused", error=f"{type(error).__name__}: {err(error)}")
        summary["status"] = f"refused at the copy: {err(error)}"
        return 5
    summary["copy"] = copied
    state["folder"] = APP["folder"] = folder
    outcome("0.copy", "ok", mode=copied["mode"])
    label("1.start")
    session = HysysSession(table, dispatch, visible=False, log=session_log, **(session_options or {}))
    APP["session"] = state["session"] = session
    start_watchdog(WATCHDOG_S)
    APP["start_filetime"] = int((time.time() + FILETIME_EPOCH_S) * 10**7)
    APP["start_pending"] = True
    began = time.time()
    try:
        session.start()
    except StartRefused as error:
        outcome("1.start", "refused", error=err(error))
        summary["status"] = f"refused: {err(error)}"
        return 4
    except Exception as error:  # noqa: BLE001 - the start failed: recorded, the run ends (exit 1)
        outcome("1.start", "failed", error=f"{type(error).__name__}: {err(error)}", traceback=traceback.format_exc()[-2000:])
        summary["status"] = f"the start failed: {type(error).__name__}: {err(error)}"
        return 1
    finally:
        APP["start_pending"] = False
    summary["start"] = {"pid": session.own_pid, "started": session.own_started, "seconds": round(time.time() - began, 2)}
    outcome("1.start", "ok", **summary["start"])
    try:
        APP["sampler"] = sampler if sampler is not None else WinSampler()
        monitor = Monitor(APP["sampler"], session.own_pid, MONITOR_S)
        APP["monitor"] = monitor
        monitor.start()
        take_baseline("after the start")
    except (OSError, AttributeError) as error:  # the run goes on without the monitor; its absence is recorded
        rec("monitor.unavailable", error=f"{type(error).__name__}: {err(error)}")
    code, result = run_d0_step(session, folder, run_id, got, ir, summary)
    state["result"] = result
    summary["status"] = f"D0 {result.outcome}" if result is not None else f"D0 raised in {summary['d0']['running_at_end']}"
    return code


def noted_interrupt(signum, frame):
    """The SIGINT handler while finish() runs: a Ctrl+C is counted, never raised, so that every end step (the quit, the
    census after, the oracle, the sources, fork/, D0's files, the summary) still runs. It does not log (rec takes a lock
    that is not re-entrant); finish() records the count."""
    APP["interrupted_in_finish"] = APP.get("interrupted_in_finish", 0) + 1


def finish(state, summary, code):
    """Step 3, whatever steps() did: the quit, the end checks, the reference, the exit code and the summary. main() runs
    it with noted_interrupt as the SIGINT handler."""
    session, folder, got, result = state.get("session"), state.get("folder"), state.get("got"), state.get("result")
    if session is not None:
        label("3.quit")
        try:
            session.quit()
            outcome("3.quit", "ok", exit=APP["session_records"].get("exit"))
        except BaseException as error:  # noqa: BLE001 - HYSYS not ended, or Ctrl+C in the quit: recorded; the end steps go on
            APP["quit_failed"] = f"{type(error).__name__}: {err(error)}"
            outcome("3.quit", "failed" if isinstance(error, Exception) else "interrupted", error=APP["quit_failed"])
            print(f"RUN 2: {type(error).__name__}: {error}", file=sys.stderr, flush=True)
        if APP.get("monitor") is not None:
            APP["monitor"].stop()
        summary["still_running"] = safe(still_running)
        summary["session_exit"] = APP["session_records"].get("exit")
    if summary["oracle11"]["sha256_before"] is not None:
        oracle_after("after HYSYS has gone")
        summary["oracle11"].update(sha256_after=APP["sha11_after"], unchanged=not APP["oracle_changed"])
    if folder is not None and got is not None:
        try:
            code = end_checks(summary, folder, state["run_id"], result, code, got)
            if code in (0, 7):
                reference_step(summary, folder, state["run_id"], result, got)
        except BaseException as error:  # noqa: BLE001 - a fault of the driver in its end checks, or Ctrl+C there
            outcome(APP["labels"][-1], "raised (a fault of the driver)" if isinstance(error, Exception) else "interrupted",
                    error=f"{type(error).__name__}: {err(error)}", traceback=traceback.format_exc()[-2000:])
            code = 1
    if APP["quit_failed"] and code in PURPOSE_CODES:
        code = 1
    if APP["watchdog_fired"] and code != 6:  # as the watchdog's own exit: 6 (the oracle, a source, fork/) outranks 3
        code = 3
    if APP["oracle_changed"]:
        code = 6
    if APP.get("interrupted_in_finish"):  # a Ctrl+C during the end steps: counted by noted_interrupt, now recorded
        rec("interrupted", during="the end steps", count=APP["interrupted_in_finish"])
        summary["interrupted_in_the_end_steps"] = APP["interrupted_in_finish"]
        code = 1 if code in PURPOSE_CODES else code
    summary["reached"] = list(APP["labels"])
    summary["exit_code"] = code
    summary["exit_meaning"] = EXIT.get(code)
    summary["purpose_met"] = purpose(summary, code)
    if summary["status"] == "started":
        summary["status"] = EXIT.get(code)
    rec("summary", status=summary["status"], exit_code=code, purpose_met=summary["purpose_met"]["met"],
        outcomes={k: v.get("status") for k, v in summary["outcomes"].items()})
    write_json(PATHS["summary"], summary)
    return code


def main(argv=None, *, table=None, dispatch=None, sampler=None, session_options=None):
    args = parse_args(argv)
    if args.stamp:
        set_paths(RESULTS, args.stamp)
    if args.check_inputs:
        return check_only()
    floor = watchdog_floor(session_bounds(session_options))
    APP["watchdog_floor_s"] = floor
    if WATCHDOG_S < floor + DRIVER_MARGIN_S:  # a guard on the constants, before anything is written (a test pins them)
        print(f"RUN 2: the watchdog ({WATCHDOG_S} s) is not above its floor ({floor} s) plus {DRIVER_MARGIN_S} s",
              file=sys.stderr, flush=True)
        return 2
    existing = [p for p in (PATHS["log"], PATHS["summary"]) if os.path.exists(p)]
    if existing:
        print(f"RUN 2: the stamp {STAMP} is used already: {existing}", file=sys.stderr, flush=True)
        return 2
    os.makedirs(RESULTS, exist_ok=True)
    APP["script_sha256"] = safe(lambda: sha256_of(os.path.abspath(__file__)))
    rec("start", run="run 2", stamp=STAMP, script_sha256=APP["script_sha256"], timeouts=TIMEOUTS, watchdog_s=WATCHDOG_S,
        watchdog_floor_s=floor, monitor_s=MONITOR_S, config={k: v for k, v in CONFIG.items() if k != "source_sha256"},
        python=sys.version.split()[0], stdout_note=STDOUT_NOTE)
    summary = new_summary()
    APP["summary"] = summary
    write_json(PATHS["summary"], summary)
    state = {}
    code = 1
    try:
        code = steps(state, summary, table=table, dispatch=dispatch, sampler=sampler, session_options=session_options)
    except KeyboardInterrupt:  # Ctrl+C: recorded; the end steps run and the run ends with their exit code
        rec("interrupted")
        where = APP["labels"][-1] if APP["labels"] else "0.inputs"
        if where not in summary["outcomes"]:
            outcome(where, "interrupted")
        summary["status"] = "interrupted: KeyboardInterrupt"
        code = 1
    except Exception as error:  # noqa: BLE001 - a fault of the driver (exit 1)
        rec("error", traceback=traceback.format_exc()[-3000:])
        where = APP["labels"][-1] if APP["labels"] else "0.inputs"
        outcome(where, "raised (a fault of the driver)", error=f"{type(error).__name__}: {err(error)}")
        summary["status"] = f"error of the driver: {type(error).__name__}: {err(error)}"
        summary["error"] = traceback.format_exc()[-2000:]
        code = 1
    finally:
        try:
            previous = signal.signal(signal.SIGINT, noted_interrupt)  # a Ctrl+C now is counted, and the end steps go on
        except ValueError:  # not the main thread: no handler can be set there
            previous = None
        try:
            code = finish(state, summary, code)
        finally:
            if previous is not None:
                signal.signal(signal.SIGINT, previous)
    return code


def check_only():
    """--check-inputs: step 0.inputs against the real inputs, printed; no HYSYS, no file written."""
    APP["logging"] = False
    floor = watchdog_floor(session_bounds())
    if WATCHDOG_S < floor + DRIVER_MARGIN_S:
        print(json.dumps({"check_inputs": "refused", "exit_code": 2, "problems": [
            f"the watchdog ({WATCHDOG_S} s) is not above its floor ({floor} s) plus {DRIVER_MARGIN_S} s"]}), flush=True)
        return 2
    try:
        got = check_inputs()
    except InputError as error:
        print(json.dumps({"check_inputs": "refused", "exit_code": error.code, "problems": error.problems}, indent=1,
                         ensure_ascii=False), flush=True)
        return error.code
    from sketch2sim.optim.completion_run import D0Timeouts

    digest = input_digest(got)
    digest.update(check_inputs="passed", timeouts=TIMEOUTS, timeouts_total_s=D0Timeouts(**TIMEOUTS).total(COLUMNS),
                  watchdog_s=WATCHDOG_S, watchdog_floor_s=watchdog_floor(session_bounds()),
                  run_folder=os.path.join(CONFIG["runs_root"], CONFIG["run_name"]),
                  run_folder_exists=os.path.exists(os.path.join(CONFIG["runs_root"], CONFIG["run_name"])))
    print(json.dumps(digest, indent=1, ensure_ascii=False, default=repr), flush=True)
    return 0


HELP = """\
Run 2 of docs/optimization/M1_RUN_PLAN.md (section 3.1): D0, the case completion, on a copy of the fork's cs4 build (the
first run of D0 on HYSYS). It checks every input, runs the census, copies the build into runs/m1_cs4/fork/, starts HYSYS
through HysysSession, calls completion_run.run_d0 with D0's twelve deadlines and a watchdog of 3100 s above their sum and
the session's own bounds, watches the process, quits HYSYS and checks that the probe-11 oracle, the sources and the copy
are unchanged and that D0's files are as its result says; then it compares D0's record with the tracked stand-in sample
(recorded, never judged).
Exit codes: 0 D0 completed; 7 D0 stopped (b); 8 a deadline of D0 ended a block; 9 D0's error exit (a CompletionError or a
COM error); 10 another exception out of run_d0, or D0's files not as its result says; 1 a fault of the driver, the start
failing other than by the start check, the session's own HYSYS not ended, or Ctrl+C; 2 bad arguments, a used stamp, or the
watchdog not above its floor; 3 the watchdog; 4 the start check refused; 5 an input missing, unreadable, not the reviewed
one or failing its check, or the copy not equal to its source; 6 the oracle not the recorded one, or the oracle, a source
or the copy changed or unreadable at the end."""


def stamp_type(text):
    try:
        datetime.strptime(text, "%Y%m%d_%H%M%S")
    except ValueError:
        raise argparse.ArgumentTypeError(f"a stamp is YYYYmmdd_HHMMSS, not {text!r}") from None
    return text


def parse_args(argv=None):
    parser = argparse.ArgumentParser(prog="hysys_cs4_run2_d0.py", description=HELP,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--stamp", type=stamp_type, default=None,
                        help="the stamp of the result files, YYYYmmdd_HHMMSS (default: now); a used stamp is refused")
    parser.add_argument("--check-inputs", action="store_true",
                        help="check the inputs only and print D0's arguments: no HYSYS, no file written")
    return parser.parse_args(argv)


def entry(argv=None):
    try:
        code = main(argv)
    except SystemExit:
        raise
    except BaseException:
        traceback.print_exc()
        code = 1
    sys.exit(code)


if __name__ == "__main__":
    entry()
