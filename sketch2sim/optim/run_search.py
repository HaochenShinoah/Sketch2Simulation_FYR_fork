"""The reusable search launcher: one command runs one search (sprint brief A-S1, steps
4 and 5).

``python -m sketch2sim.optim.run_search --base B --variables V --workbook W --run-folder R
--arm {engine,random,lhs} --seed N --deadline-min M [--verify-front] [--dry-run]
[--protected P ...] [--marker M] [--hv-frame F] [--agents {off,on}] [--live-llm]
[--try-of-record] [--crash-drill-after K|init2] [--ablation no_backbone|no_initial_design]``

From a plain base folder (``plain_base``), a variables file, a settings workbook and a run
folder it: checks the base; runs C0 with two overrides (``run.run_name`` from the run
folder, ``optimizer.seed`` from ``--seed``), and, at the engine arm, a third where the
initial design rule raises ``optimizer.sobol_factor`` (:func:`initial_design`, amendment 77);
copies ``base.hsc`` into ``<run folder>/work/<run_id>/``; builds E2's engine
(``make_engine``) and E1 on a ``HysysSession`` (or a stand-in); runs the four-phase engine through
``monitor.guarded_search``, or a random / Latin-hypercube baseline through the same
evaluator at the same budget; then, at the engine arm, F1 and the chain report for a base made
by the chain (the chain module ``chain_report``, which holds copies of them), or F1 and F2's
bench report for a bench base, which the bench module hands over (``finish_bench``): the
launcher imports neither module of the bench report (amendment 28, 28.2, item 2). Every E1
row gets a paper-ledger line (``paper_log``); every run writes the hypervolume curve (when the
fixed frame exists) and ``paper_summary.json``.

Exit codes: 0 done; 2 inputs or settings refused; 3 blank required rows; 4 run folder;
5 error exit (the monitor's, the light gate's, a changed protected file); 6 wall deadline
reached (resumable: the same command again continues the search; also before a cold
verification); 7 plain base refused, or --reactions missing where its hand-over note names a
reactions sheet (133.3, item 1); 8 stopped because more than one point in ten could
not be costed (ask Haochen); 9 the search is stored but F1/F2 failed (the JSON line's
``front`` says why); 10 stopped by A4 (its ``stop``, or the switch for the tries of record
when the drill's crash trigger got no decision from the model; resumable); 11 a try of
record ended because A1, A2 or A3 took its fallback. A wall deadline is checked between
evaluations: one evaluation can overrun it by E1's own limits (written into the marker).
Exit 1 is the run-level watchdog's (:class:`Watchdog`): a launcher that hung (a HYSYS start
that never returns, or past the run's limit) is ended with the traceback of every thread in
``work/<run_id>/watchdog.txt``; its marker stays, as a HYSYS left behind asks.

The agents (amendment 6, A-S1 item 3) sit behind two seams: :class:`AgentHooks` (B-S2's A1
to A3 and ``summarize``) and :class:`A4Hooks` (A-S3's observer, crash drill and A4).
``--agents on`` uses both; ``--crash-drill-after K`` alone uses the second with the agents
off (the crash-only smoke). Without either flag the search is exactly the agents-off
search: no observer, no chooser.

A point the CapEx estimate cannot size or price counts as a failed point (Haochen, 1 Dec
20:12): the search sees, through :func:`engine_view`, a converged E1 row with a null
``capex_MUSD`` as a failed row of class ``sizing_failed`` with its reasons, instead of
the engine's ``ObjectiveMissing`` error exit. E1's ledger keeps what E1 measured.

The light gate (RULES.md section 5) is inside the launcher: before HYSYS starts it
refuses when any ``HYSYS_IN_USE_*.md`` lies in the marker's folder, hashes the protected
files and writes the marker; afterwards, even on an error, it hashes them again, removes
the marker and prints the comparison. ``--dry-run`` does every step and check up to the
search folder and starts no HYSYS.
"""

from __future__ import annotations

import argparse
import copy
import dataclasses
import datetime as dt
import inspect
from dataclasses import dataclass
import json
import math
import os
import shutil
import subprocess
import sys
import time
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any

import numpy as np

from sketch2sim.optim import evaluator as e1
from sketch2sim.optim import cost_engine, metrics, monitor, paper_log, recovery
from sketch2sim.optim import plain_base as pb
from sketch2sim.optim import base_lookup
from sketch2sim.optim.chain_report import finish_nominal_search as finish_chain_search
from sketch2sim.optim.chain_report import write_chain_report
from sketch2sim.optim.constraints import ConstraintError, Read, parse_constraint
from sketch2sim.optim.engine.config import (
    ABLATIONS,
    E4_OFFER,
    KEEP_DEFAULT,
    NO_BACKBONE,
    NO_INITIAL_DESIGN,
    optimizer_settings,
)
from sketch2sim.optim.engine.loop import STOP_BUDGET
from sketch2sim.optim.engine.loop import run_search as engine_search
from sketch2sim.optim.engine.record import SEARCH_JSON, RecordError, SearchRecord, read_json
from sketch2sim.optim.engine.space import SearchSpec, SpaceError
from sketch2sim.optim.record_check import (
    F1_MIN_PAIRS,
    INIT_RULE_BY,
    INIT_RULE_KEY,
    INIT_RULE_DRILL_ROWS,
    INIT_RULE_LOSS,
    INIT_RULE_PAIRS_NEEDED,
    INIT_RULE_PATH,
    INIT_RULE_PROVENANCE,
    initial_design_factor,
    initial_design_floor,
)
from sketch2sim.optim.run_folder import RunFolder, RunFolderError, write_json_atomic
from sketch2sim.optim.settings import (
    BlankRequiredRows,
    SettingsError,
    freeze_settings,
    load_settings,
)
from sketch2sim.optim.variables import (
    CLASS_OF_KIND,
    ID_FORBIDDEN,
    OUTLET_PREFIX,
    VariablesError,
    check_bounds,
    check_outlets,
    check_ready_for_search,
    outlet_entries,
    parse_variables,
)

__all__ = [
    "ARMS",
    "LAUNCHER_VERSION",
    "SHEET_LIMITS_KEY",
    "SHEET_PREFIX",
    "SIZING_FAILED",
    "A4Hooks",
    "AgentHooks",
    "CARDS_AGENTS",
    "DeadlineReached",
    "LightGate",
    "ScreeningFold",
    "TooManyUnsized",
    "ablation_lines",
    "baseline_search",
    "bed_variables_of",
    "command_parser",
    "design_budget_lines",
    "design_lines",
    "design_points",
    "engine_view",
    "fold_screening_units",
    "initial_design",
    "main",
    "parse_cards",
    "read_sheet_limits",
    "run",
    "stored_design_problem",
    "sheet_check",
    "sheet_limits_due",
    "unserved_reads",
    "unsized",
    "with_cards",
    "with_sheet_entries",
]

LAUNCHER_VERSION = "a-s1-7"
"""Bumped by hand when a change can change a ledger row or a paper line. ``a-s1-4``: the
launcher record's ``cards`` and ``sheet_limits``, the sheet's entries in the gate's slacks, and
A1's record's ``sheet_sha256`` and ``cards_switch`` (amendment 126). ``a-s1-5``: A1's record
writes ``cards_switch`` only where ``--cards`` is given and ``cards`` (A1's cards per variable)
only where it names a1 (128.3, e_launch-1; 126.7, item 3), and a missing ``--reactions`` where
the hand-over note names a sheet is refused with exit 7 (amendment 121, push 2; 133.3, item 1).
``a-s1-6``: the crash drill's plan records ``given`` (the number or the word ``init2`` that the
command gave) and no longer the budget's middle third (amendment 146). ``a-s1-7``: the initial
design rule keeps F1's 20 pairs when half of the base, Morris and Sobol rows give no pair and the
drill takes one more, 42 pair subjects in place of 23 (amendment 152, 152.3); with two guards
(amendment 153, 153.2, items 3 and 4): a stored record of the rule with other constants is refused
under ``--try-of-record`` and named otherwise, and the design's lines set the rows before the
backbone against the budget.
The string is written into the launcher record (``launcher_version``), ``paper_summary.json``
and the last line; no code compares it (133.4, item 4 (e))."""

DRILL_INIT2 = "init2"
"""``--crash-drill-after init2`` (amendment 146): the drill's crash falls on the initial design's
second row. The launcher works the row out at the drill's plan, once the variables are known
(A1's answer, or its stored record on a start or a resume): the base row, the Morris rows
r x (d + 1) for d searched variables, and the design's first row, so ``after_rows`` is
2 + r x (d + 1), on the engine arm only. The dry run and the start of one run folder give the
same word, so their plans are equal (item 1 of the record check)."""

DENSIFY_KEYWORD = "densify_after_unresolved"
"""A-S3's opt-in keyword of the engine's ``run_search`` (the ruling of 2 Dec 2026, 21:21): with
True the Bayesian phase also starts when every incomplete backbone run ended on
``numerical_identity_unresolved``. The engine arm passes True always, where the engine takes it."""
DENSIFY_RECORD_KEY = "densify_after_unresolved_backbone"
"""The key of ``search.json`` that records the opt-in's use, shown in ``paper_summary.json`` and
in the last line."""
BACKBONE_RUNS_KEY = "backbone_runs"
"""The key of ``search.json`` that the launcher writes when an engine search returns (the
advising session's ruling of 3 Dec 2026, 02:51): each backbone run's report as the engine gives
it, with ``n`` and ``model_steps`` (``backbone_runs``). Additive: an empty list where no backbone
run ran, and no reader requires it, as the records written before it lack it (F1-1, F1-2, D1-2).
Written only where the engine entered the search; the same command on a stopped search keeps
the stored list."""
PIN_BEFORE_OPT_IN = (
    "holds no {key}: it was written before the launcher pinned the opt-in, so an engine search "
    "in it is resumed only by the build that started it (run_manifest.json names its commit); "
    "or use another run folder"
)
"""The refusal of an engine search whose ``launcher_search.json`` predates the opt-in in the pin
(the advising session's word of 2 Dec 2026, 22:07): such a pin cannot say which way the
search took after an unresolved backbone. The random and LHS arms read it as null."""
ABLATION_KEYWORD = "ablation"
"""The engine's keyword of the ablation switch (``--ablation``; amendment 240, 240.5), and its key
in the launcher record, the pin of the search folder, ``paper_summary.json`` and the run's last
JSON line, each written only where the switch is given: a run without it writes them as before
the switch existed. The switch removes one phase of the engine arm for an experiment, never in a
try of record. The pin holds one search folder to one switch: a resume with another switch or
none ends at step 5 (exit 4) and is told to give the pinned one again. ``no_initial_design`` in
a run folder begun with an initial design ends before C0 (exit 4): its search folder would be
another one, which no pin guards."""

ARMS: tuple[str, ...] = ("engine", "random", "lhs")

EXIT_DONE = 0
EXIT_SETTINGS = 2
EXIT_BLANK = 3
EXIT_RUN_FOLDER = 4
EXIT_ERROR = monitor.EXIT_CODE  # 5
EXIT_DEADLINE = 6
EXIT_BASE = 7
EXIT_ASK = 8
EXIT_F1 = 9
EXIT_A4_STOP = 10
EXIT_NOT_OF_RECORD = 11

AGENTS_DIR = "agents"
SUMMARY_FILE = "summary.json"
LLM_TIMEOUT_ENV = "S2S_LLM_TIMEOUT"
"""The environment variable behind ``sketch2sim.config.LLM_TIMEOUT``: with ``--live-llm``
it must not be longer than the pin's longest deadline (amendment 6, A-S1 item 3)."""

SIZING_FAILED = "sizing_failed"
"""The failure class of a converged point whose CapEx estimate cannot be computed."""

SIZING_STOP_SHARE = 0.1
SIZING_STOP_MIN_ROWS = 10
"""More than one search row in ten unsized, counted from ten search rows on: the run
stops and asks (Haochen's rule of 1 Dec 20:12, "more than about one point in ten")."""

WORK_DIR = "work"
STOP_DESIGN = "design_exhausted"
"""A baseline's stop when its seeded points are spent before the budget (rows served
from the ledger cost nothing)."""

PROTECTED_NAMES: tuple[str, ...] = ("probe11_cs4_oracle.hsc", "probe16_cs4_oracle.hsc")
"""The protected oracle cases (RULES.md rule 7), found by name in the probe results
folder under FORK's ``tools`` folder."""
PROTECTED_SHA256: Mapping[str, str] = {
    PROTECTED_NAMES[0]: "e53fc107678c3ff87753acf06b2b65ff5dd0d1a6f9244fba43337fb9245b2b60",
    PROTECTED_NAMES[1]: "9d5ee289261abe28edbc5327f8cddb3e477fe4bc6bd982b27445c8744636d048",
}
"""The SHA-256 of each protected file that RULES.md, section 5 expects on every machine;
the light gate stops on another ("a mismatch: stop and ask"; amendment 21A, 21A.6, R11
and R17). A protected file of another name (a test's) has no expected value."""

MARKER_PREFIX = "HYSYS_IN_USE_"


class DeadlineReached(e1.EvaluatorStop):
    """The wall deadline: a stop of the search, not an error; the same command resumes
    it (E1 serves every stored row from its ledger)."""


class AskHaochen(e1.EvaluatorStop):
    """A stop whose question goes to Haochen (exit 8)."""


class TooManyUnsized(AskHaochen):
    """More than one point in ten could not be costed: the search stops (exit 8) and the
    question goes to Haochen."""


class BaseUnsized(AskHaochen):
    """The base row could not be costed (or its frame refused): no hypervolume frame can
    be made from it (A-S2's request; amendment 3, item 3): stop and ask."""


SCREENING_BASIS = "screening_basis.json"
"""The run's screening basis (the material classes), written once after the base row by
A-S2's ``screening_sizing.write_screening_basis`` (amendment 1, rule 1)."""
A1_RECORD_FILE = "a1_outcome.json"
"""A1's outcome (source, call id, fallback reason, tries) with the SHA-256 of the
``variables.json`` it wrote, in the run folder's ``agents`` folder: a resume reuses that
file only with this record, and judges it by the switch for tries of record."""
CARDS_AGENTS: tuple[str, ...] = ("a1",)
"""The agents of the search that take the handbook's cards: A1 only. The switch ``--cards``
names none (left out) or these; the chain's other names (``basis``, ``reviewer``,
``builder``) are refused here (``briefs/HANDBOOK_RAG_2026-12-04.md``, section 4, item 1)."""
A1_CARD_NAME = "a1"
"""A1's name in the switch ``--cards``; the harness's own name of A1 stays ``A1``."""
CARDS_KEY = "cards"
"""The key of each invocation's launcher record that holds the switch: the names given, or
None when the flag is left out (section 4, item 2); never written into ``handover.json``."""
A1_SHEET_KEY = "sheet_sha256"
"""The key of A1's record with the user sheet's SHA-256 that its answer was written with (None
where no sheet was read), so that a resume with another sheet, or one that gains or drops the
sheet, is refused at launch (amendment 126, item 4)."""
A1_CARDS_SWITCH_KEY = "cards_switch"
"""The key of A1's record with the switch ``--cards`` that its answer was written with (the
names), so that a resume with another switch is refused at launch (amendment 126, item 4).
Written only where the switch is given: with ``--cards`` left out, A1's record is today's (the
readers' e_launch-1), and a record of ``a-s1-4`` or later without the key was written without
the switch. Not ``cards``: that key holds A1's cards per variable (:data:`A1_CARDS_KEY`)."""
A1_CARDS_KEY = "cards"
"""The key of A1's record with A1's cards per variable, read from the ``answer`` of A1's call
record (the harness's ``find_record``), written only where ``--cards`` names ``a1``
(``briefs/HANDBOOK_RAG_2026-12-04.md``, section 7, A-S1's row; 126.7, item 3): with ``a1`` off
the record is byte for byte today's."""
OUTLET_ENTRIES_KEY = "outlet_entries"
"""The key of A1's record that holds the entries the launcher added to A1's answer, one per
outlet that D0 added (open point 16 of ``STRUCTURE.md``): ``variables.json`` is A1's answer
with these at the end of ``constraints`` (``record_check``, item 3)."""
AUDIT_TOOL = Path("tools") / "paper" / "audit_no_cs4.py"
"""The no-cs4 audit (P-S1's; RULES.md rule 21), run by its path from the launcher's own tree."""
AUDIT_FILE = Path("audit") / "no_cs4_audit.json"
"""The file the audit writes into the run folder it is given (STRUCTURE.md, section 10)."""
AUDIT_LIMIT_S = 900.0
"""The audit's time limit: the cap of the chain's stage ``audit`` (15 min; amendment 12)."""
CODE_TREE = Path(__file__).resolve().parents[2]
"""The tree whose code runs (the folder that holds this ``sketch2sim``)."""
WATCHDOG_FILE = "watchdog.txt"
WATCH_TAIL_MIN = 120.0
"""The run's limit beyond the wall deadline and one evaluation's overrun, for the search;
F1's cold verification gets its own limit from its start (:data:`WATCH_F1_MIN`), and the
watchdog ends with the light gate, before F2's report and A3, which use no HYSYS."""
WATCH_F1_MIN = 375.0
"""F1's cold verification, counted from its start: each of its re-solves is one
evaluation under E1's own limits, and each HYSYS start under its tight bound; F1's
session takes the run's restart limit and wait, so F1 is armed at this limit plus one
evaluation's overrun at those values (:func:`overrun_s`; A-S1's review of 3 Dec,
point 2), and it only ends a hang that neither bounds (review of the launcher, S2).
375 min is three times F = 125 min, F1's time on machine B's whole-case search of 5 Dec
taken by its one whole HYSYS process (the advising session's message of 16:52 UTC, (1)),
on Haochen's word of 5 Dec, about 19:04 UTC (the page's point 9; amendment 181; rule 24).
Before it: 255 min, three times the verification's 85 min on the bench search of 4 Dec
(amendment 100)."""
SESSION_LIMITS_S: tuple[int, ...] = (300, 120, 90, 30)
"""The session's start, open, quit and kill limits (s) that one HYSYS restart can spend:
with eval_timeout_s and its one retry they bound one evaluation's overrun of the wall
deadline (:func:`overrun_s`)."""
RESTART_KEYWORDS: tuple[str, ...] = (
    "max_restarts_without_solve",
    "restart_wait_step_s",
    "restart_wait_max_s",
)
"""``HysysSession``'s keywords of the restart limit in a row and its growing wait (A-S3's
cdeb7c2; amendment 22, 22.3, item 9): --restart-limit and --restart-wait-step-s reach the
first two; the third keeps the session's own default."""
WATCH_START_MARGIN_S = 120.0
"""A HYSYS start is bounded by the session's own start limit and its wait for the process
id, plus this margin; past it the watchdog ends the launcher (a ``DispatchEx`` that never
returns: A-S3's review of H1's path, point 1)."""


class Watchdog:
    """The run-level watchdog (A-S3's review of H1's path, point 1): ``faulthandler``'s
    ``dump_traceback_later(..., exit=True)``, armed when the marker is written with the run's
    limit, tightened around each HYSYS start (:meth:`tight`), cancelled when the light gate
    has closed. When it fires, the traceback of every thread goes to its record and the
    process ends with exit 1, leaving the marker (a HYSYS left behind keeps it). One timer
    at a time: :meth:`tight` arms the shorter of its bound and what is left of the run's
    limit, and arms the rest of the run's limit again afterwards."""

    def __init__(
        self,
        record: Path,
        *,
        clock: Callable[[], float] = time.monotonic,
        handler: Any = None,
    ) -> None:
        import faulthandler

        self.record, self.clock = Path(record), clock
        self.handler = handler or faulthandler
        self.until: float | None = None
        self.handle: Any = None
        self.armed: list[tuple[str, float]] = []

    def _set(self, seconds: float, why: str) -> None:
        if self.handle is None:
            self.record.parent.mkdir(parents=True, exist_ok=True)
            self.handle = open(self.record, "a", encoding="utf-8")
        seconds = max(1.0, float(seconds))
        self.handle.write(f"{_now()} armed for {seconds:.0f} s: {why}\n")
        self.handle.flush()
        self.armed.append((why, seconds))
        self.handler.dump_traceback_later(seconds, repeat=False, file=self.handle, exit=True)

    def arm(self, seconds: float, why: str = "the run's limit") -> None:
        self.until = self.clock() + float(seconds)
        self._set(seconds, why)

    def tight(self, seconds: float, why: str) -> Any:
        from contextlib import contextmanager

        @contextmanager
        def bounded():
            left = None if self.until is None else self.until - self.clock()
            self._set(seconds if left is None else min(float(seconds), left), why)
            try:
                yield
            finally:
                if self.until is not None:
                    self._set(self.until - self.clock(), "the run's limit again")
                else:
                    self.cancel()

        return bounded()

    def cancel(self) -> None:
        self.handler.cancel_dump_traceback_later()
        self.until = None
        if self.handle is not None:
            try:
                self.handle.write(f"{_now()} cancelled\n")
                self.handle.close()
            except OSError:
                pass
            self.handle = None


def run_audit(
    run_folder: Path,
    *,
    tree: Path = CODE_TREE,
    output: Path | None = None,
    limit_s: float = AUDIT_LIMIT_S,
    runner: Callable[..., Any] = subprocess.run,
) -> dict[str, Any]:
    """The no-cs4 audit of a search run folder, at the launcher's end (STRUCTURE.md,
    section 12, point 9, agreed with P-S1): ``python <tree>/tools/paper/audit_no_cs4.py
    --run-folder <run folder>``, a child of this Python with ``PYTHONPATH`` set to the tree,
    for at most ``limit_s`` seconds; its output goes to ``output``. Returns the record that
    the launcher writes (the tool, its exit code, the audit file and their SHA-256, or why
    it did not run). It never raises: the launcher's exit code does not depend on it, and
    ``record_check`` judges the audit file."""
    tool = Path(tree) / AUDIT_TOOL
    record: dict[str, Any] = {"tool": str(tool), "limit_s": limit_s}
    try:
        if not tool.is_file():
            return {**record, "ran": False, "note": "no audit tool on this tree"}
        record["tool_sha256"] = _sha256(tool)
        env = {**os.environ, "PYTHONPATH": str(tree)}
        begun = time.monotonic()
        try:
            done = runner(
                [sys.executable, str(tool), "--run-folder", str(run_folder)],
                cwd=str(tree), env=env, capture_output=True, text=True,
                encoding="utf-8", errors="replace", timeout=limit_s,
            )
        except subprocess.TimeoutExpired:
            return {**record, "ran": True, "exit": None, "note": f"no result within {limit_s} s"}
        except OSError as error:
            return {**record, "ran": False, "note": f"not started: {type(error).__name__}: {error}"}
        if output is not None:
            try:
                Path(output).write_text(f"{done.stdout or ''}{done.stderr or ''}", encoding="utf-8")
            except OSError:
                pass
        audit = Path(run_folder) / AUDIT_FILE
        return {
            **record,
            "ran": True,
            "exit": done.returncode,
            "seconds": round(time.monotonic() - begun, 1),
            "file": str(audit) if audit.is_file() else None,
            "sha256": _sha256(audit) if audit.is_file() else None,
            "output": str(output) if output is not None else None,
        }
    except Exception as error:  # noqa: BLE001 - it never raises (review of the launcher, S3)
        return {**record, "note": f"audit failed: {type(error).__name__}: {error}"}


FRAME_FILE = "hv_frame.json"
"""The fixed hypervolume frame the launcher writes into the run folder from the base row
when no ``--hv-frame`` is given (amendment 3, item 3)."""


# -- the engine's view of E1: an unsized point is a failed point -------------------------


def unsized(row: Mapping[str, Any]) -> bool:
    """A converged E1 row (stage 1 passed) whose CapEx the estimate could not give."""
    gate_record = row.get("gate") if isinstance(row, Mapping) else None
    if not isinstance(gate_record, Mapping) or gate_record.get("status") != "ok":
        return False
    metrics = row.get("metrics")
    value = metrics.get("capex_MUSD") if isinstance(metrics, Mapping) else None
    return value is None or isinstance(value, bool) or not isinstance(value, (int, float))


def sizing_reasons(row: Mapping[str, Any]) -> list[str]:
    """Why the estimate could not cost a point, as E2 left it in the row
    (``e2_breakdown.capex_gaps`` and the like, then ``e2_flags``)."""
    reasons: list[str] = []
    breakdown = row.get("e2_breakdown")
    if isinstance(breakdown, Mapping):
        for key in ("capex_gaps", "capex_missing", "gaps", "missing"):
            value = breakdown.get(key)
            if isinstance(value, Mapping):
                reasons += [f"{k}: {v}" for k, v in value.items()]
            elif isinstance(value, (list, tuple)):
                reasons += [str(v) for v in value]
            elif isinstance(value, str) and value.strip():
                reasons.append(value)
    flags = row.get("e2_flags")
    if isinstance(flags, Mapping):  # MetricsEngine: {subject: [texts]}, "missing: ..."
        for text in flags.get("capex_MUSD") or ():
            if isinstance(text, str) and text.startswith("missing:"):
                reasons.append(text)
    elif isinstance(flags, (list, tuple)):
        for flag in flags:
            reasons.append(flag if isinstance(flag, str) else json.dumps(flag, sort_keys=True))
    return reasons or ["the metrics engine gave no CapEx and no reason"]


def engine_view(row: Mapping[str, Any]) -> Mapping[str, Any]:
    """The row the search sees: the row itself, or, for an unsized point, a copy whose
    stage 1 failed with class ``sizing_failed`` and whose ``costing_failure`` keeps the
    reasons and E1's own gate status."""
    if not unsized(row):
        return row
    view = copy.deepcopy(dict(row))
    view["gate"] = {**view["gate"], "status": "failed", "failure_label": SIZING_FAILED}
    view["costing_failure"] = {
        "failure_class": SIZING_FAILED,
        "e1_gate_status": row["gate"]["status"],
        "reasons": sizing_reasons(row),
        "rule": "a point the estimate cannot size counts as a failed point "
        "(Haochen, 1 Dec 2026 20:12)",
    }
    return view


def unsized_share(rows: Sequence[Mapping[str, Any]]) -> tuple[int, int]:
    """(unsized search rows, search rows) of the rows the search has seen."""
    search = [r for r in rows if r.get("origin") in e1.SEARCH_ORIGINS]
    failed = sum(
        1
        for r in search
        if isinstance(r.get("gate"), Mapping) and r["gate"].get("failure_label") == SIZING_FAILED
    )
    return failed, len(search)


class _Refused(Exception):
    """A refusal before HYSYS, with its exit code."""

    def __init__(self, code: int, message: str) -> None:
        super().__init__(message)
        self.code = code


# -- small helpers ------------------------------------------------------------------------


def fork_root() -> Path:
    """The main checkout (FORK) of the repository this code runs from, also from a git
    worktree: the parent of git's common directory. The marker folder and the protected
    files are FORK's, one set per machine. Refused (never a silent fallback to the
    worktree, whose copies would be the wrong files) when git cannot say."""
    here = pb.repo_root()
    try:
        common = subprocess.run(
            ["git", "-C", str(here), "rev-parse", "--path-format=absolute", "--git-common-dir"],
            capture_output=True,
            text=True,
            timeout=30,
            check=True,
        ).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        common = ""
    if not common:
        raise _Refused(EXIT_SETTINGS, "FORK cannot be found through git: pass --fork-root")
    return Path(common).parent


def default_protected(root: Path | None = None) -> tuple[Path, ...]:
    """Each protected oracle case, found by name exactly once under FORK's ``tools``."""
    root = Path(root) if root is not None else fork_root()
    found = []
    for name in PROTECTED_NAMES:
        paths = sorted((root / "tools").glob(f"*/results/{name}"))
        if len(paths) != 1:
            raise _Refused(
                EXIT_ERROR,
                f"light gate: {name} found {len(paths)} times under {root / 'tools'}, "
                "not once: pass --protected",
            )
        found += paths
    return tuple(found)


def default_marker(root: Path | None = None) -> Path:
    root = Path(root) if root is not None else fork_root()
    return root / "logs" / "notes_A" / f"{MARKER_PREFIX}A-S1.md"


def _sha256(path: Path) -> str:
    return pb.sha256_file(path)


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def _override(data: dict, block: str, key: str, value: Any, provenance: str) -> dict:
    """Set ``<block>.<key>`` (``key`` may be dotted, as ``stopping.hv_window``) in the
    loaded settings before they are frozen; returns the record of the override."""
    node: Any = data.get(block, {})
    parts = key.split(".")
    for part in parts[:-1]:
        node = node.get(part) if isinstance(node, dict) else None
    entry = node.get(parts[-1]) if isinstance(node, dict) else None
    if not isinstance(entry, dict) or "value" not in entry:
        raise _Refused(EXIT_SETTINGS, f"the settings have no {block}.{key} to override")
    before = entry["value"]
    entry["value"] = value
    entry["provenance"] = provenance
    return {"path": f"{block}.{key}", "workbook": before, "launcher": value, "provenance": provenance}


def _optimizer_override(
    data: dict, ranges: Mapping[str, Any], key: str, text: Any
) -> dict:
    """One ``--optimizer KEY=VALUE`` override of the search-size settings (a frozen test
    workbook is never copied and edited): parsed as the workbook's own value is (a whole
    number stays whole), inside the workbook row's own range, recorded like ``--seed``."""
    if key == "seed":
        raise _Refused(EXIT_SETTINGS, "the seed is set with --seed, not --optimizer")
    node: Any = data.get("optimizer", {})
    for part in key.split("."):
        node = node.get(part) if isinstance(node, dict) else None
    if not isinstance(node, dict) or "value" not in node:
        raise _Refused(EXIT_SETTINGS, f"--optimizer: the settings have no optimizer.{key}")
    current = node["value"]
    try:
        if isinstance(current, int) and not isinstance(current, bool):
            number = float(text)
            if not number.is_integer():
                raise ValueError(f"{text!r} is not a whole number")
            value: Any = int(number)
        else:
            value = float(text)
            if not math.isfinite(value):
                raise ValueError(f"{text!r} is not finite")
    except (TypeError, ValueError) as error:
        raise _Refused(EXIT_SETTINGS, f"--optimizer {key}: {error}") from None
    low, high = ranges.get(f"optimizer.{key}", (None, None))
    if key != "solve_budget" and (
        (low is not None and value < low) or (high is not None and value > high)
    ):
        raise _Refused(
            EXIT_SETTINGS,
            f"--optimizer {key}={value} lies outside the workbook row's range [{low}, {high}]",
        )
    return _override(data, "optimizer", key, value, f"launcher:--optimizer {key}")


# -- the initial design rule (proposal (A) of A-S1's note; amendment 77) ---------------------

DESIGN_BY_OPTIMIZER = "--optimizer sobol_factor"
"""``by`` of the record where ``--optimizer sobol_factor`` gives the value: it stands, and the
rule does not act."""
DESIGN_BY_EARLIER = "a run folder whose earlier invocations ran before the rule"
"""``by`` of the record where the run folder's earlier invocations wrote a launcher record
without the rule's: their value stands, so that the search goes on as it began."""


def _earlier_design(run_folder: Path) -> tuple[bool, Mapping[str, Any] | None]:
    """Whether an earlier invocation of the run folder wrote a launcher record, and the
    rule's record (``INIT_RULE_KEY``) of the first one that holds it; read before C0."""
    try:
        manifest = RunFolder(run_folder.parent, run_folder.name).read_manifest() or {}
    except RunFolderError as error:
        raise _Refused(EXIT_RUN_FOLDER, f"run folder: {error}") from None
    launchers = [
        e["launcher"]
        for e in manifest.get("invocations") or []
        if isinstance(e, Mapping) and isinstance(e.get("launcher"), Mapping)
    ]
    stored = next(
        (r[INIT_RULE_KEY] for r in launchers if isinstance(r.get(INIT_RULE_KEY), Mapping)),
        None,
    )
    return bool(launchers), stored


BACKBONE_RUNS = 5
"""The backbone's runs, one per subproblem (``engine.config.BackbonePhase.runs``), each of at
most ``optimizer.backbone_evals_per_run`` rows: a fixed allowance, so that a larger initial
design takes its rows from the last phase (amendment 153, 153.1, item 4)."""


def stored_design_problem(stored: Mapping[str, Any], searched: int, start: int) -> str | None:
    """Guard 1 (amendment 153, 153.2, item 3): the line for a run folder whose first record of
    the initial design was made by the rule with other constants, its ``pairs_needed`` not
    :data:`INIT_RULE_PAIRS_NEEDED` or its value not what this build's rule gives for the same
    count of searched variables and start; None for a record of this rule, and for a value
    that the rule did not set (``--optimizer sobol_factor``, a run folder from before it)."""
    if stored.get("by") != INIT_RULE_BY:
        return None
    want = initial_design_factor(searched, start)
    value, needed = stored.get("value"), stored.get("pairs_needed")
    if needed == INIT_RULE_PAIRS_NEEDED and value == want:
        return None
    return (
        "the run folder's first record of the initial design was made by the rule with other "
        f"constants: sobol_factor {value!r} for {searched} searched variables (pairs "
        f"{stored.get('pairs_floor')!r} of {needed!r}), where this build's rule gives "
        f"sobol_factor {want} (pairs {initial_design_floor(searched, want)} of "
        f"{INIT_RULE_PAIRS_NEEDED}): start a fresh run folder with a dry run on this build"
    )


def design_budget_lines(
    record: Mapping[str, Any], *, budget: int, morris_r: int, evals_per_run: int
) -> list[str]:
    """Guard 2 (amendment 153, 153.2, item 4): the rows before the backbone (the base row, the
    Morris rows and the Sobol rows) against the solve budget, as a range over the variables
    that A2 may keep (every searched variable up to ``KEEP_DEFAULT``; from ``KEEP_DEFAULT`` to
    ``E4_OFFER`` above it, more only where under-sampled ones are kept), and the rows that
    remain for the last phase after :data:`BACKBONE_RUNS` full backbone runs. A warning where
    the budget does not exceed the rows before the backbone, and one where no row may remain
    for the last phase (item 7 of ``record_check``). Lines only: no refusal, no record."""
    n, factor = record["searched"], record["value"]
    kept = range(min(n, KEEP_DEFAULT), min(n, E4_OFFER) + 1)
    morris = morris_r * (n + 1)
    before = {k: 1 + morris + factor * (k + 1) for k in kept}
    backbone = BACKBONE_RUNS * evals_per_run
    left = {k: max(0, budget - rows - backbone) for k, rows in before.items()}
    low, high = kept[0], kept[-1]

    def span(a: int, b: int) -> str:
        return str(a) if a == b else f"{a} to {b}"

    if low == high:
        sobol, over = f"{factor} x ({low} + 1)", f"the {n} searched variables"
    else:
        sobol = f"{factor} x ({low} + 1) to {factor} x ({high} + 1)"
        over = f"the {low} to {high} variables that A2 may keep" + (
            " (more if it keeps under-sampled ones)" if n > E4_OFFER else ""
        )
    lines = [
        f"initial design: {span(before[low], before[high])} rows before the backbone of the "
        f"budget of {budget} (the base row, {morris_r} x ({n} + 1) Morris rows and {sobol} "
        f"Sobol rows for {over}); {span(left[high], left[low])} rows remain for the last "
        f"phase after {BACKBONE_RUNS} full backbone runs of {evals_per_run} rows"
    ]

    def where(failing: list[int]) -> str:
        return "" if failing[0] == low else f" if A2 keeps {failing[0]} or more variables"

    inside = [k for k in kept if budget <= before[k]]
    empty = [k for k in kept if left[k] == 0]
    if inside:
        lines.append(
            f"initial design: WARNING: the budget of {budget} does not exceed the rows before "
            f"the backbone{where(inside)}: the search ends inside the initial design with no eps "
            "pair, no backbone and no front"
        )
    elif empty:
        lines.append(
            f"initial design: WARNING: no row may remain for the last phase after "
            f"{BACKBONE_RUNS} full backbone runs{where(empty)}: item 7 of record_check (the "
            "search and the front) then finds no rows in the phase densify"
        )
    return lines


def _same_but_the_switch(earlier: Any, pin: Mapping[str, Any]) -> bool:
    """Whether a stored pin and this run's pin differ in the ablation switch alone (amendment
    240, 240.5): a resume typed with another switch or none, told to give the pinned one."""
    if not isinstance(earlier, Mapping):
        return False
    rest = {key: value for key, value in earlier.items() if key != ABLATION_KEYWORD}
    mine = {key: value for key, value in pin.items() if key != ABLATION_KEYWORD}
    return rest == mine and earlier.get(ABLATION_KEYWORD) != pin.get(ABLATION_KEYWORD)


def _switch_words(pin: Mapping[str, Any]) -> str:
    value = pin.get(ABLATION_KEYWORD)
    return "no --ablation" if value is None else f"--ablation {value}"


def _no_design_in_a_designed_folder(run_folder: Path) -> str | None:
    """The refusal of ``--ablation no_initial_design`` in a run folder whose first engine
    invocation took an initial design, by the rule (which raises ``optimizer.sobol_factor``)
    or by ``--optimizer sobol_factor`` (amendment 240, 240.5; the workflow review of 8
    December). The switch keeps the workbook's start there, so its search identity and its
    search folder would be other ones, where no pin refuses it: a second search would start in
    the run folder. None for a fresh run folder, for one begun with the switch (a later start
    without it records ``DESIGN_BY_EARLIER``, never the rule's or the option's ``by``) and for
    one from before the rule: there the pin of the search folder decides. Read before C0, so
    a refused start records nothing and closes nothing."""
    _, stored = _earlier_design(run_folder)
    if stored is None or stored.get("by") not in (INIT_RULE_BY, DESIGN_BY_OPTIMIZER):
        return None
    return (
        "this run folder was begun with an initial design (its first record holds "
        f"sobol_factor {stored.get('value')!r}, by {stored.get('by')}), and --ablation "
        f"{NO_INITIAL_DESIGN} has none: give the run folder's own command again, or use "
        "another run folder"
    )


def ablation_lines(
    ablation: str,
    *,
    searched: int,
    factor: int,
    budget: int,
    morris_r: int,
    evals_per_run: int,
) -> list[str]:
    """The lines of the dry run and the run's log on an ablation run's shortened plan
    (amendment 240, 240.5), in place of the budget lines of :func:`design_budget_lines`: what
    the switch removes; the rows before the last phase (the base row, the Morris rows, the
    Sobol rows of ``factor`` unless :data:`NO_INITIAL_DESIGN` removes them, and
    :data:`BACKBONE_RUNS` full backbone runs unless :data:`NO_BACKBONE` removes them) against
    the solve budget, over the variables that A2 may keep, and the rows that remain for the
    last phase. A warning where the budget is below the rows before the frozen boundary (the
    search ends before its eps pairs), else one where no row may remain for the last phase (an
    eps pair or a drift check does not count against the budget); without the initial design,
    one where the base and Morris rows give fewer pair subjects than F1 needs, else fewer than
    the initial design rule asks for. Lines only: no refusal, no record."""
    n = searched
    kept = range(min(n, KEEP_DEFAULT), min(n, E4_OFFER) + 1)
    morris = morris_r * (n + 1)
    # the rows before the frozen boundary, then those before the last phase
    sobol = {k: 0 if ablation == NO_INITIAL_DESIGN else factor * (k + 1) for k in kept}
    head = {k: 1 + morris + sobol[k] for k in kept}
    backbone = 0 if ablation == NO_BACKBONE else BACKBONE_RUNS * evals_per_run
    before = {k: rows + backbone for k, rows in head.items()}
    left = {k: max(0, budget - rows) for k, rows in before.items()}
    low, high = kept[0], kept[-1]

    def span(a: int, b: int) -> str:
        return str(a) if a == b else f"{a} to {b}"

    if ablation == NO_BACKBONE:
        removed = (
            "phase 2 (the backbone) is skipped; phase 3 takes its frame and its required slacks "
            "from the rows of phases 0 and 1, and the rest of the budget"
        )
        parts, over = f"{factor} x ({low} + 1) Sobol rows", f"the {n} searched variables"
        if low != high:
            parts = f"{factor} x ({low} + 1) to {factor} x ({high} + 1) Sobol rows"
            over = f"the {low} to {high} variables that A2 may keep" + (
                " (more if it keeps under-sampled ones)" if n > E4_OFFER else ""
            )
    else:
        removed = (
            "phase 1 (the Sobol design) is skipped and the launcher's initial design rule does "
            "not act (optimizer.sobol_factor stays in the settings and the search identity, and "
            "takes no row); the reference point and the frame are frozen after phase 0, with eps "
            "pairs for the converged base and Morris rows only; no Morris row is a start, so the "
            "first backbone run starts from the base row, and a base row that fails leaves the "
            "backbone no start"
        )
        # with no Sobol rows, no count of the plan depends on what A2 keeps
        parts = f"{BACKBONE_RUNS} full backbone runs of {evals_per_run} rows"
        over = f"the {n} searched variables"
    lines = [
        f"ablation: --ablation {ablation}: {removed}",
        f"ablation: {span(before[low], before[high])} rows before the last phase of the budget "
        f"of {budget} (the base row, {morris_r} x ({n} + 1) Morris rows and {parts}, for "
        f"{over}); {span(left[high], left[low])} rows remain for the last phase",
    ]

    def where(failing: list[int]) -> str:
        return "" if failing[0] == low else f" if A2 keeps {failing[0]} or more variables"

    inside = [k for k in kept if budget < head[k]]
    empty = [k for k in kept if left[k] == 0]
    if inside:
        lines.append(
            f"ablation: WARNING: the budget of {budget} is below the rows before the frozen "
            f"boundary{where(inside)}: the search ends before it, with no eps pair and no front"
        )
    elif empty:
        lines.append(
            f"ablation: WARNING: no row may remain for the last phase{where(empty)}: item 7 of "
            "record_check (the search and the front) then finds no rows in the phase densify"
        )
    if ablation == NO_INITIAL_DESIGN:
        most = 1 + morris  # one pair at most for each distinct converged base or Morris row
        if most < F1_MIN_PAIRS:
            lines.append(
                f"ablation: WARNING: the base row and the {morris} Morris rows give at most "
                f"{most} eps pairs, below the {F1_MIN_PAIRS} usable pairs of F1's calibration: "
                "F1 then ends with insufficient_calibration and no verified front"
            )
        elif most < INIT_RULE_PAIRS_NEEDED:
            lines.append(
                f"ablation: WARNING: the base row and the {morris} Morris rows give at most "
                f"{most} eps pairs (one for each distinct converged row; {n + 1} distinct rows "
                f"are sure), fewer than the {INIT_RULE_PAIRS_NEEDED} pair subjects that the "
                f"initial design rule asks for so that F1 keeps its {F1_MIN_PAIRS} usable pairs "
                "(amendment 152): F1 may end with insufficient_calibration and no verified front"
            )
    return lines


def initial_design(
    run_folder: Path,
    data: dict,
    searched: int,
    *,
    start: int,
    explicit: bool,
    ranges: Mapping[str, Any],
    try_of_record: bool = False,
) -> tuple[dict[str, Any], dict | None, list[str]]:
    """This invocation's ``optimizer.sobol_factor`` (amendment 77): the rule's record for the
    launcher's record (``INIT_RULE_KEY``) and the override that sets it in ``data`` before C0
    freezes it, or None where ``start`` (the workbook's value, or ``--optimizer``'s) stands.
    The launcher calls it for the engine arm only: the baseline arms have no Sobol design
    and no eps pairs.

    The run folder's first record holds the value: a resume reads it there and computes
    nothing, and a count of searched variables or a start other than the stored ones, or an
    ``--optimizer sobol_factor`` other than the stored value, is refused (exit 4). A first
    invocation takes :func:`initial_design_factor` of the number of searched variables,
    inside the workbook row's range (else exit 2), unless ``--optimizer sobol_factor`` gives
    the value (``explicit``): it stands, and the rule does not act. A run folder whose
    earlier invocations ran before the rule keeps its start, as they ran. The frozen
    settings then hold the value with its provenance, which F1 reads as every setting of
    the run.

    Guard 1 (amendment 153, 153.2, item 3): a stored record made by the rule with other
    constants (:func:`stored_design_problem`) is refused under ``try_of_record`` (exit 4),
    with a line that says to start a fresh run folder with a dry run on this build; without
    it the stored value stands and the line comes back as a warning, the third item returned
    (the design's lines, printed after :func:`design_lines`)."""
    earlier, stored = _earlier_design(run_folder)
    cautions: list[str] = []
    if stored is not None:
        value = stored.get("value")
        if (
            (stored.get("searched"), stored.get("start")) != (searched, start)
            or isinstance(value, bool)
            or not isinstance(value, int)
            or value < start
        ):
            raise _Refused(
                EXIT_RUN_FOLDER,
                "the run folder's first record of the initial design holds sobol_factor "
                f"{value!r} for {stored.get('searched')!r} searched variables and the start "
                f"{stored.get('start')!r}, and this invocation has {searched} and {start}: "
                "use another run folder",
            )
        if explicit and value != start:
            raise _Refused(
                EXIT_RUN_FOLDER,
                f"--optimizer sobol_factor={start} is not the run folder's stored sobol_factor "
                f"{value}: use another run folder",
            )
        problem = stored_design_problem(stored, searched, start)
        if problem is not None:
            if try_of_record:
                raise _Refused(EXIT_RUN_FOLDER, problem)
            cautions.append(f"initial design: WARNING: {problem}")
        by, read = stored.get("by"), True
    elif earlier:
        value, by, read = start, DESIGN_BY_EARLIER, False
    elif explicit:
        value, by, read = start, DESIGN_BY_OPTIMIZER, False
    else:
        value, by, read = initial_design_factor(searched, start), INIT_RULE_BY, False
        low, high = ranges.get(INIT_RULE_PATH, (None, None))
        if (low is not None and value < low) or (high is not None and value > high):
            raise _Refused(
                EXIT_SETTINGS,
                f"the initial design rule gives sobol_factor {value} for {searched} searched "
                f"variables, outside the workbook row's range [{low}, {high}]",
            )
    override = (
        _override(data, "optimizer", "sobol_factor", value, INIT_RULE_PROVENANCE)
        if value != start
        else None
    )
    record = {
        "searched": searched,
        "start": start,
        "value": value,
        "by": by,
        "stored": read,
        "pairs_needed": INIT_RULE_PAIRS_NEEDED,
        "pairs_floor": initial_design_floor(searched, value),
    }
    return record, override, cautions


def design_lines(record: Mapping[str, Any]) -> list[str]:
    """The two lines of the dry run and the run's log on the initial design (amendment 77,
    condition (d)): its ``sobol_factor`` and where the value comes from; then why the design
    was enlarged, or that it was not."""
    n, start, value = record["searched"], record["start"], record["value"]
    needed, floor = record["pairs_needed"], record["pairs_floor"]

    def sobol(factor: int) -> str:
        kept = min(n, KEEP_DEFAULT) + 1
        return f"{factor} x {kept}" + ("" if n <= KEEP_DEFAULT else " or more")

    if record["stored"]:
        source = "as the run folder's first record holds it (read, not computed again)"
    elif record["by"] == INIT_RULE_BY:
        source = f"by the launcher's initial design rule (the workbook gives {start})"
    else:
        source = f"as given: {record['by']} (the launcher's rule does not act)"
    lines = [f"initial design: sobol_factor {value} for {n} searched variables, {source}"]
    reason = (
        f"F1 needs {F1_MIN_PAIRS} usable eps pairs, kept when {INIT_RULE_LOSS.numerator} in "
        f"{INIT_RULE_LOSS.denominator} of the base, Morris and Sobol rows give no pair and the "
        f"drill takes {INIT_RULE_DRILL_ROWS} more ({needed}), one pair per distinct converged "
        "base, Morris or Sobol row"
    )
    if value > start:
        lines.append(
            f"initial design enlarged from {sobol(start)} to {sobol(value)} Sobol points: "
            f"{reason}; the base row with one Morris trajectory (at least {n + 1} distinct rows, "
            "as the base can repeat one Morris point) and the Sobol points guarantee "
            f"{initial_design_floor(n, start)} at {start} and {floor} at {value}"
        )
    else:
        lines.append(
            f"initial design not enlarged: the base row with one Morris trajectory (at least "
            f"{n + 1} distinct rows) and {sobol(value)} Sobol points guarantee {floor}; {reason}"
            + ("" if floor >= needed else f"; {floor} lies below the {needed}")
        )
    return lines


# -- the baseline arms -----------------------------------------------------------------------


def design_points(kind: str, spec: SearchSpec, n: int, seed: int) -> list[dict[str, float]]:
    """``n`` seeded points over the searched variables' bounds, the held ones at
    ``initial``: uniform (``random``) or a Latin hypercube with one stratum per point
    (``lhs``)."""
    if kind not in ("random", "lhs"):
        raise ValueError(f"no design {kind!r}")
    searched = [c for c in spec.candidates if c.searched]
    rng = np.random.Generator(np.random.PCG64(seed))
    if n <= 0:
        return []
    if kind == "random":
        unit = rng.random((n, len(searched)))
    else:
        unit = np.empty((n, len(searched)))
        for j in range(len(searched)):
            unit[:, j] = (rng.permutation(n) + rng.random(n)) / n
    points = []
    for i in range(n):
        x = {c.id: float(c.initial) for c in spec.candidates}
        for j, c in enumerate(searched):
            x[c.id] = float(c.lower + unit[i, j] * (c.upper - c.lower))
        points.append(x)
    return points


def baseline_search(
    evaluate: Callable[[e1.Request], Any],
    rows: Callable[[], Sequence[Mapping[str, Any]]],
    *,
    kind: str,
    spec: SearchSpec,
    base_request: e1.Request,
    budget: int,
    seed: int,
) -> str:
    """The base row, then seeded points (origin ``init``) through the same E1 until its
    search rows reach ``budget``; returns the stop rule."""

    def count() -> int:
        return sum(1 for r in rows() if r.get("origin") in e1.SEARCH_ORIGINS)

    try:
        evaluate(base_request)
        for x in design_points(kind, spec, budget - 1, seed):
            if count() >= budget:
                break
            evaluate(e1.Request(x=x, origin="init"))
    except e1.BudgetSpent:
        pass
    return STOP_BUDGET if count() >= budget else STOP_DESIGN


# -- the light gate (RULES.md section 5) ---------------------------------------------------


class LightGate:
    """The marker and the protected hashes around one HYSYS use."""

    def __init__(
        self,
        marker: Path,
        protected: Sequence[Path],
        *,
        stream: str,
        command: str,
        deadline: str,
        echo: Callable[[str], Any] = print,
        progress_note: Path | None = None,
    ) -> None:
        self.marker = Path(marker)
        self.protected = tuple(Path(p) for p in protected)
        self.stream = stream
        self.command = command
        self.deadline = deadline
        self.echo = echo
        self.progress_note = progress_note
        self.before: dict[str, str] = {}
        self.written = False

    def foreign_markers(self) -> list[str]:
        """Every marker in the marker's folder and its ``notes_*`` siblings (RULES.md:
        no ``logs\\notes_<A|B>\\HYSYS_IN_USE_*.md`` on this machine)."""
        folder = self.marker.parent
        folders = {folder}
        if folder.parent.is_dir():
            folders |= {p for p in folder.parent.glob("notes_*") if p.is_dir()}
        return sorted(
            str(p) for f in folders if f.is_dir() for p in f.glob(f"{MARKER_PREFIX}*.md")
        )

    def check(self) -> None:
        """Refuse a foreign marker and a missing protected file; hash the files."""
        held = self.foreign_markers()
        if held:
            raise _Refused(
                EXIT_ERROR, f"light gate: {', '.join(held)}: another run holds HYSYS"
            )
        if not self.protected:
            raise _Refused(EXIT_ERROR, "light gate: no protected file named")
        missing = [str(p) for p in self.protected if not p.is_file()]
        if missing:
            raise _Refused(EXIT_ERROR, f"light gate: protected file(s) missing: {missing}")
        self.before = {str(p): _sha256(p) for p in self.protected}
        wrong = [
            f"{p}: {h}, not {PROTECTED_SHA256[Path(p).name]}"
            for p, h in self.before.items()
            if Path(p).name in PROTECTED_SHA256 and h != PROTECTED_SHA256[Path(p).name]
        ]
        if wrong:
            raise _Refused(
                EXIT_ERROR,
                "light gate: a protected file is not the one RULES.md section 5 names "
                "(stop and ask Haochen): " + "; ".join(wrong),
            )

    def write(self, **extra: Any) -> None:
        self.marker.parent.mkdir(parents=True, exist_ok=True)
        lines = [
            f"# HYSYS in use: {self.stream}",
            "",
            f"- stream: {self.stream}",
            f"- account: {os.environ.get('USERNAME', 'unknown')}",
            f"- command: {self.command}",
            f"- start: {_now()}",
            f"- deadline: {self.deadline}",
            f"- launcher pid: {os.getpid()}",
            *(f"- {k}: {v}" for k, v in extra.items()),
            "",
            "Protected files, SHA-256 before:",
            *(f"- {p}: {h}" for p, h in self.before.items()),
            "",
        ]
        try:  # an exclusive create: two launchers cannot both hold the marker
            with open(self.marker, "x", encoding="utf-8") as handle:
                handle.write("\n".join(lines))
        except FileExistsError:
            raise _Refused(
                EXIT_ERROR, f"light gate: {self.marker} appeared: another run holds HYSYS"
            ) from None
        self.written = True

    def add(self, **extra: Any) -> None:
        if self.written and self.marker.is_file():
            with open(self.marker, "a", encoding="utf-8") as handle:
                for k, v in extra.items():
                    handle.write(f"- {k}: {v}\n")

    def close(self, left_behind: Sequence[Any] = ()) -> list[str]:
        """Hash the protected files again, print the comparison, write a STOP line on a
        change, and remove the marker whatever happens, unless a HYSYS of the run is left
        behind (``left_behind``: its process ids): then the marker stays, with a line that
        says so (RULES.md section 5: a HYSYS left behind keeps the marker); returns the
        changed paths. A file that cannot be read now counts as CHANGED (fail-safe)."""
        changed: list[str] = []
        if left_behind and self.written:
            line = (
                f"HYSYS LEFT BEHIND ({_now()}, launcher): {list(left_behind)}; the marker "
                "stays: end that HYSYS in the Task Manager, then remove this marker"
            )
            try:
                self.add(left_behind=line)
            except OSError as error:
                self.echo(f"the left-behind line could not be written: {error}")
            self.echo(line)
        try:
            after = {}
            for p in self.before:
                try:
                    after[p] = _sha256(Path(p))
                except OSError as error:
                    after[p] = f"unreadable ({type(error).__name__})"
            changed = [p for p in self.before if after[p] != self.before[p]]
            for p in self.before:
                state = "unchanged" if p not in changed else "CHANGED"
                self.echo(f"protected {p}: before {self.before[p]} after {after[p]} ({state})")
            if changed:
                line = (
                    f"STOP ({_now()}, launcher): protected file hash changed: {changed}; "
                    "stop all work and tell Haochen."
                )
                self.echo(line)
                if self.progress_note is not None:
                    try:
                        with open(self.progress_note, "a", encoding="utf-8") as handle:
                            handle.write(f"\n{line}\n")
                    except OSError as error:
                        self.echo(f"the STOP line could not be written: {error}")
        finally:
            if self.written and not left_behind:
                try:
                    self.marker.unlink()
                except FileNotFoundError:
                    pass
                self.written = False
                self.echo(f"marker removed: {self.marker}")
            elif self.written:
                self.echo(f"marker kept: {self.marker}")
        return changed


def screening_basis_step(
    *, costing: str, basis_path: Path, served: bool, failed: bool, write: Callable[[], Any]
) -> None:
    """The screening basis at the run's first base row (review of the launcher, S4): with
    the screening estimate and no basis in the run folder, it is written now, before any
    stop at that row (an unsized base row may decide no basis: then nothing is written and
    the stop that follows names the row); a base row served from the ledger with no basis
    is the named stop :class:`AskHaochen`, since this process's engine priced no row."""
    if costing != "screening" or Path(basis_path).exists():
        return
    if served:
        raise AskHaochen(
            f"the base row is stored, but this run folder has no {SCREENING_BASIS}: the "
            "screening estimate cannot be rebuilt from a stored row; start a new run "
            "folder, or ask Haochen"
        )
    try:
        write()
    except Exception:  # noqa: BLE001 - only an unsized base row may decide no basis
        if not failed:
            raise


def left_behind(table: Any, before: frozenset[int] | None, sessions: Sequence[Any]) -> list[Any]:
    """The HYSYS processes of this run that still run at its end (review of the launcher,
    finding B1): each session's own process id that the session kept because it could not
    end it, and every AspenHysys.exe that runs now (or whose thread count cannot be read)
    and did not run before the run's first start (a start that returned late, with its
    ownership unverified, holds no id of its own). A census that cannot be read now counts
    as a HYSYS left behind (fail-safe: the marker stays)."""
    found: set[Any] = {
        s.own_pid for s in sessions if isinstance(getattr(s, "own_pid", None), int)
    }
    if table is not None:
        from sketch2sim.optim.hysys.processes import census

        try:
            now = census(table)
        except Exception as error:  # noqa: BLE001 - fail-safe, named
            now, problem = None, f"the HYSYS processes could not be listed ({type(error).__name__})"
        else:
            problem = None if now.error is None else f"the HYSYS processes could not be listed ({now.error})"
        if problem is not None:
            found.add(problem)
        elif before is not None:
            found |= set((now.running | now.unreadable) - before)
    return sorted(found, key=str)


# -- the run -------------------------------------------------------------------------------


F2_HAND_FILES: tuple[str, ...] = ("design_basis.json", "modelling_register.json")
"""The two hand-written files from which F2 writes its bench report (a bench run places
them in its run folder; a chain run has neither)."""
BENCH_MODULE = "the bench launcher, the module run_search_strict of the repository's bench tools folder"
"""The bench module named in words, never as a command line or a path: the chain's code
holds no command that starts a bench module (P-S1's no-cs4 audit follows a command line
written in a string of the chain; its request of 3 Dec, about 00:10)."""
BENCH_F2_REFUSAL = (
    "this run folder holds F2's two hand-written files ({files}), and no bench costing is "
    "registered in this process: E1 would label the search with the chain's label, and F2's "
    "bench report, which loads the bench costing, would refuse the search's identity; start "
    "a bench run with " + BENCH_MODULE + ", which registers the bench costing first "
    "(amendment 19, 19.3, D3; ruling (a) of 2 Dec)"
)
"""The refusal (exit 2, before any HYSYS start) of a bench run started without the bench
module: the search label depends on the costing registered when E1 reads it."""
BENCH_BASE_REFUSAL = (
    "this plain base holds no hand-over note (handover.json), so it is a bench base, and no "
    "bench costing is registered in this process: E1 would label a search with the chain's "
    "label, and at the engine arm F2's bench report, which loads the bench costing, would "
    "refuse the search's identity after the whole search; start every run on a bench base, "
    "at any arm and a dry run too, with " + BENCH_MODULE + ", which registers the bench "
    "costing first (amendment 38, 38.2 (i))"
)
"""The refusal (exit 2, right after the base is loaded, before any HYSYS start) of a run on a
bench base without a registered costing, whatever the run folder holds: at the engine arm F1
writes F2's bench report for every base without ``handover.json`` (step 9). 38.2 (i) names no
arm, so a run at another arm and a dry run are refused the same way."""
BENCH_HOOK_REFUSAL = (
    "this plain base holds no hand-over note (handover.json), so it is a bench base, whose F1 "
    "and F2 at the engine arm write the bench report; the launcher loads no module of the "
    "bench report, and no caller handed over F1 and F2 of a bench base (finish_bench); start "
    "every run on a bench base, at any arm and a dry run too, with " + BENCH_MODULE + ", "
    "which hands them over (amendment 28, 28.2, item 2 (iii))"
)
"""The refusal (exit 2, right after the base is loaded and the costing checked, before any
HYSYS start) of a run on a bench base without ``finish_bench``, or with one that cannot be
called (A-S1's review of proposal 2, finding 2) or cannot take step 9's call (A-S3's review
of proposal 2, nit 1). As for :data:`BENCH_BASE_REFUSAL`, no arm is named: every run on a
bench base starts from the bench module, which hands them over."""
F1_NO_OUTCOME = (
    "F1 and F2 returned no outcome, so there is no front and no report (for a bench base, the "
    "finish_bench handed over is not F1 and F2 of a bench base)"
)
"""F1's failure (exit 9, the search stored) when step 9's F1 returns None: a ``finish_bench``
that is not ``pareto_run.finish_nominal_search``, such as the chain module's copy of F1
called with ``bench_report=True``, which runs off the end of its cut (A-S1's review of
proposal 2, finding 2). Neither F1 that the launcher uses returns None."""


def _require_outcome(outcome: Any) -> None:
    """Step 9: F1's failure (a ``ValueError`` with :data:`F1_NO_OUTCOME`, which step 9 takes
    as F1's error, exit 9) when F1 returned None."""
    if outcome is None:
        raise ValueError(F1_NO_OUTCOME)


def _front_counts(outcome: Any) -> dict[str, Any] | None:
    """``front.counts`` of the JSON line and of ``paper_summary.json`` (``STRUCTURE.md`` 4.10;
    amendment 157, 157.3, item 2): :func:`paper_log.front_counts` of F1's delivery, null where
    F1 wrote no delivery, and ``{"error": "Class: text"}`` where the count fails. The counts
    are printed and never checked, so they never change the exit code."""
    try:
        delivery = outcome.delivery
        if delivery is None:
            return None
        verification = outcome.verification
        return paper_log.front_counts(
            delivery.points,
            verification.rows,
            verification.dispositions,
            verification.epsilon,
            verification.base_case_id,
        )
    except Exception as error:  # noqa: BLE001 - a count never ends a run (157.3, item 2)
        return {"error": f"{type(error).__name__}: {error}"}


def _takes_step_9s_call(hook: Any, verify_front: bool) -> bool:
    """Step 1: whether ``hook``, F1 and F2 of a bench base, can be called and takes step 9's
    call, ``(search_dir, run_id=..., evaluator=..., bench_report=True)``, the evaluator only
    with the cold verification (A-S3's review of proposal 2, nit 1). A hook whose signature
    cannot be read does not."""
    if not callable(hook):
        return False
    evaluator = {"evaluator": None} if verify_front else {}
    try:
        inspect.signature(hook).bind(Path(), run_id="", **evaluator, bench_report=True)
    except (TypeError, ValueError):
        return False
    return True

COSTINGS: tuple[str, ...] = ("screening",)
"""``--costing``: A-S2's screening estimate by equipment class, priced by the chain's
cost engine (``cost_engine``). The strict engine of before the sprint is a bench engine:
the launcher imports no strict cost module, and a bench run that needs it runs through
the bench launcher (:data:`BENCH_MODULE`), which gives the launcher its engine (amendment
19, 19.3, D3)."""


FOLD_SIZED_FROM_OWN_READS: tuple[str, ...] = (
    "heater",
    "cooler",
    "fired_heater",
    "pump",
    "compressor",
    "column",
)
"""The screening kinds whose row is sized from a read keyed by its own unit: a duty (a heater,
a cooler, a fired heater; a column's condenser and reboiler), a power (a pump, a compressor) or
a column's stage count (the screening build of ``cost_engine.MetricsEngine``). A fold cannot
hold such a row, as the manifest keys those reads by the objects (:func:`fold_screening_units`;
amendment 165, (c))."""


@dataclass(frozen=True)
class ScreeningFold:
    """What :func:`fold_screening_units` gives: the screening engine's plan; each D0 unit that
    holds units of the manifest other than itself, with them (``folded``); the rows of the cost
    table without a cost item that no unit of the manifest names (``unnamed``); each bed
    variable (id, bed) that no plug-flow row of the plan prices (``unpriced``); the lines to
    print; and the fold map, each folded unit of the manifest with its row (``fold_map``)."""

    plan: Any
    folded: Mapping[str, tuple[str, ...]]
    unnamed: tuple[str, ...]
    unpriced: tuple[tuple[str, str], ...]
    lines: tuple[str, ...]
    fold_map: Mapping[str, str] = dataclasses.field(default_factory=dict)


def fold_screening_units(
    plan: Any,
    d0_record: Any,
    table: Any,
    *,
    beds: Sequence[tuple[str, str]] = (),
    provisional: Mapping[str, Any] | None = None,
) -> ScreeningFold:
    """The screening engine's plan with each unit of the manifest on its one row of the cost
    table (amendment 165, the order for A-S1, (a) to (c); amendment 166, 166.1, item 3).

    The cost table holds one row per unit of D0's handle table (A-S2's ``build_cost_table``
    over ``units_from_d0``); the plan holds one unit per unit of the manifest
    (``cost_engine.plan_from_manifest``). Where D0 substituted a unit by several objects
    (``handle_table.units.<id>.objects``, written with ``substituted_by``), the spec loop's
    manifest may name each object as a unit of its own, by the object's HYSYS name. A unit of
    the manifest is on the row of the D0 unit of its id, or on the row of the D0 unit whose
    ``objects`` name it (``hysys_name``); the plan's ``units`` then hold that D0 unit once. No
    unit name is read from anything but these two records. Nothing else of the plan changes:
    every energy stream keeps its key and its unit, so E1's reads, OpEx and CO2e stay the
    manifest's, and a plug-flow row is sized from its beds by their HYSYS names, as E1 writes a
    bed variable's volume. Where nothing folds, the plan comes back as it came (the engine's
    configuration hash does not change).

    Refused (exit 2), each problem with its names, none hidden by another: an operation that
    stands twice in D0's handle table (under two units, or twice under one); a unit of the
    manifest that is no unit of D0's handle table and no object of a substituted unit; a unit
    of the manifest that is a unit of D0's handle table and also an object of another one; a
    unit of D0's handle table that the manifest names both by its id and by its objects (it
    would be costed twice); a folded row sized from a read keyed by its own unit
    (:data:`FOLD_SIZED_FROM_OWN_READS`); a folded unit of the manifest that carries what the
    cost table reads under a unit of D0's handle table only (a stage count, a column's
    condenser or reboiler, or a compressor's efficiency); a priced row that no unit of the
    manifest reaches (the engine would leave its CapEx out). A folded unit's own energy stream
    keeps its key: E1 reads it, OpEx and CO2e price it by its utility, and the row it folds
    into reads no duty, power or utility (a row that does is refused). The fold's line names
    each such stream with its utility and any D0 tag that the manifest names provisional for
    it (``provisional``, from ``utilities_from_manifest``): no row reads either, as the kinds
    of row that a fold keeps take no class from a utility (amendment 168, 168.3, item 6 (3)).
    Named in a line, not refused: a row without a cost item that no unit of the manifest
    names. ``beds`` (each
    bed variable's id and bed, :func:`bed_variables_of`) only names the variables that write a
    folded row, and those whose bed no kept plug-flow row prices (``unpriced``). A plan or a
    table of another kind passes through untouched: the engine names it."""
    if not isinstance(plan, cost_engine.EnginePlan) or not isinstance(table, Mapping):
        return ScreeningFold(plan, {}, (), (), ())
    handles = d0_record.get("handle_table") if isinstance(d0_record, Mapping) else None
    entries = handles.get("units") if isinstance(handles, Mapping) else None
    stands: dict[str, list[str]] = {}  # each operation of D0's handle table: its units, repeated
    owner: dict[str, str] = {}  # each object of a substituted unit: that unit
    substituted: dict[str, Any] = {}
    for unit_id, entry in sorted(entries.items()) if isinstance(entries, Mapping) else ():
        if not isinstance(entry, Mapping):
            continue
        objects = entry.get("objects")
        if isinstance(objects, Sequence) and not isinstance(objects, (str, bytes)):
            substituted[str(unit_id)] = entry.get("substituted_by")
            names = [o.get("hysys_name") if isinstance(o, Mapping) else None for o in objects]
            for name in names:
                if isinstance(name, str):
                    owner.setdefault(name, str(unit_id))
        else:
            names = [entry.get("hysys_name")]
        for name in names:
            if isinstance(name, str):
                stands.setdefault(name, []).append(str(unit_id))
    problems = [
        f"the operation {name!r} stands under D0's units {units}"
        for name, units in sorted(stands.items())
        if len(units) > 1
    ]
    rows: dict[str, list[str]] = {}
    for unit in plan.units:
        home = owner.get(unit)
        if unit in table and home not in (None, unit):
            problems.append(
                f"the manifest's unit {unit!r} is D0's unit {unit!r} and also an object of "
                f"D0's unit {home!r}"
            )
        elif unit in table:
            rows.setdefault(unit, []).append(unit)
        elif home is not None and home in table:
            rows.setdefault(home, []).append(unit)
        else:
            problems.append(
                f"the manifest's unit {unit!r} is no unit of D0's handle table and no object "
                "of a substituted unit"
            )
    for row, units in sorted(rows.items()):
        if row in units and len(units) > 1:
            problems.append(
                f"D0's unit {row!r} stands in the manifest under its id and as its objects "
                f"{sorted(u for u in units if u != row)}, so it would be costed twice"
            )
    if problems:
        raise _Refused(
            EXIT_SETTINGS,
            "the screening cost needs each unit of the manifest on exactly one row of its "
            f"table (a unit of D0's handle table): {'; '.join(problems)}",
        )
    folded = {
        row: tuple(sorted(units)) for row, units in sorted(rows.items()) if units != [row]
    }
    fold_map = {unit: row for row, units in folded.items() for unit in units}
    for row, units in folded.items():
        specs = table[row]
        kinds = (
            []
            if isinstance(specs, str)
            else sorted({getattr(s, "kind", "") for s in specs} & set(FOLD_SIZED_FROM_OWN_READS))
        )
        if kinds:
            problems.append(
                f"the manifest's units {list(units)} would fold into D0's unit {row!r}, whose "
                f"row ({', '.join(kinds)}) is sized from a duty, a power or a stage count read "
                "under the unit's own key, and the manifest keys them by the objects"
            )
    for unit, row in sorted(fold_map.items()):
        carries = []
        if unit in plan.columns:
            carries.append("a stage count")
        if any(s.unit == unit and s.key != unit for s in plan.energy_streams):
            carries.append("a column's condenser or reboiler")
        if unit in plan.compressor_efficiency:
            carries.append("a compressor's efficiency")
        if carries:
            problems.append(
                f"the manifest's unit {unit!r} would fold into D0's unit {row!r} but carries "
                f"{', '.join(carries)}, which the cost table reads under D0's unit only"
            )
    unnamed = tuple(sorted(set(table) - set(rows)))
    priced = [u for u in unnamed if not isinstance(table[u], str)]
    if priced:
        problems.append(
            f"the rows {priced} of the cost table are priced and no unit of the manifest "
            "reaches them, so the engine would leave their CapEx out"
        )
    if problems:
        raise _Refused(
            EXIT_SETTINGS,
            f"the screening cost cannot hold the manifest's units: {'; '.join(problems)} (a "
            "fold holds a row sized by volume or a unit without a cost item, and units of the "
            "manifest that carry no stage count, column duty or efficiency)",
        )
    written: dict[str, list[str]] = {}
    for variable_id, bed in beds:
        written.setdefault(bed, []).append(variable_id)
    tags = provisional or {}  # a D0 tag that the manifest names provisional, by unit
    lines = []
    for row, units in folded.items():
        specs = table[row]
        if isinstance(specs, str):
            how, operations = specs, []
        else:
            how = "; ".join(
                f"a plug-flow reactor sized by the sum of the bed volumes of {list(s.operations)}"
                if s.kind == "pfr"
                else f"{s.key} ({s.kind}) over {list(s.operations)}"
                for s in specs
            )
            operations = [name for s in specs for name in s.operations]
        variables = sorted(v for name in operations for v in written.get(name, ()))
        energy = [
            f"{s.key!r} ({s.utility}"
            + (f"; D0's provisional tag {tags[s.key]!r}" if s.key in tags else "")
            + ")"
            for s in plan.energy_streams
            if s.unit in units
        ]
        lines.append(
            f"the screening cost folds the manifest's units {list(units)} into D0's unit "
            f"{row!r} (substituted_by {substituted.get(row)!r}): one row, {how}; the bed "
            f"variables that write it: {variables or 'none'}; energy streams kept under their "
            "own keys (E1 reads them, OpEx and CO2e price them; the row's CapEx reads no duty, "
            f"power or utility): {', '.join(energy) or 'none'}"
        )
    if fold_map:
        lines.append(
            "the screening cost's fold map (a unit of the manifest -> its row, a unit of D0's "
            f"handle table): {dict(sorted(fold_map.items()))}"
        )
    if unnamed:
        lines.append(
            f"the screening cost table's rows {list(unnamed)} hold no cost item and no unit "
            "of the manifest names them: the engine leaves them out"
        )
    priced_beds = {
        name
        for row in rows
        if not isinstance(table[row], str)
        for s in table[row]
        if getattr(s, "kind", None) == "pfr"
        for name in s.operations
    }
    unpriced = tuple((v, bed) for v, bed in beds if bed not in priced_beds)
    kept = dataclasses.replace(plan, units=tuple(sorted(rows))) if folded else plan
    return ScreeningFold(kept, folded, unnamed, unpriced, tuple(lines), fold_map)


def bed_variables_of(parsed: Any) -> tuple[tuple[str, str], ...]:
    """Each variable that writes a bed's volume (E1's write kind ``bed_length``), as its id and
    the bed's HYSYS name (the key of E1's ``bed_volumes_m3``). A variable that E1 cannot write
    is left to E1's own refusal."""
    found = []
    for variable in getattr(parsed, "variables", None) or ():
        try:
            kind = e1.write_kind(variable)
        except e1.EvaluatorError:
            continue
        if kind == "bed_length":
            found.append((variable.id, variable.hysys_handle.name))
    return tuple(found)


def _default_engine(
    settings: Mapping[str, Any],
    energy_plan: Any,
    base: pb.PlainBase,
    *,
    costing: str = "screening",
    basis_path: Path | None = None,
    bed_variables: Sequence[tuple[str, str]] | None = None,
    echo: Callable[[str], Any] | None = None,
) -> Any:
    """E2's engine from the frozen settings and the energy plan (brief section 7.4):
    A-S2's screening factory (``screening_sizing.build_cost_table`` over the plain
    base's D0 record, each energy unit's utility the manifest's, then the chain's
    ``cost_engine.MetricsEngine(..., costing_scope="screening")``). Never a silent
    fallback: a screening estimate that is
    not on this tree is refused. A run resumed in a new process rebuilds the screening
    engine with the material classes its base row fixed (``basis_path``, A-S2's request
    under amendment 1, rule 1). The engine's plan is :func:`fold_screening_units`'s (amendment
    165): its lines go to ``echo``, and a bed variable (``bed_variables``, from
    :func:`bed_variables_of`) that no plug-flow row prices is refused, as its volume would cost
    nothing."""
    if costing not in COSTINGS:  # D3: a bench engine comes from a bench module
        raise _Refused(EXIT_SETTINGS, f"--costing is one of {', '.join(COSTINGS)}, not {costing!r}")
    try:
        from sketch2sim.optim import screening_sizing  # A-S2's, from the merge on
    except ImportError:
        raise _Refused(
            EXIT_SETTINGS,
            "the screening CapEx estimate (A-S2's screening_sizing) is not on this "
            "tree: merge it",
        ) from None
    reader = getattr(screening_sizing, "utilities_from_manifest", None)
    if reader is None:
        raise _Refused(
            EXIT_SETTINGS,
            "the screening estimate on this tree reads no utility from the manifest "
            "(A-S2's utilities_from_manifest, amendment 19, 19.2, point 3): merge it",
        )
    # each energy unit's utility is the manifest's (amendment 19, 19.2, point 4): a D0 tag
    # that differs from it yields only where the manifest names that tag provisional
    utilities, provisional = reader(base.manifest)
    table = screening_sizing.build_cost_table(
        screening_sizing.units_from_d0(base.d0_record),
        utilities=utilities,
        provisional=provisional,
    )
    # amendments 165 and 166: each unit of the manifest on its one row (a unit that D0
    # substituted by objects, which the manifest names as units of their own, is priced once);
    # a priced row is never left out (a stop), a row without a cost item only with a line, and
    # a bed variable that costs nothing stops before the search
    fold = fold_screening_units(
        energy_plan, base.d0_record, table, beds=bed_variables or (), provisional=provisional
    )
    for line in fold.lines:
        if echo is not None:
            echo(line)
    if fold.unpriced:
        raise _Refused(
            EXIT_SETTINGS,
            f"a bed variable costs nothing: {[v for v, _ in fold.unpriced]} write the beds "
            f"{[b for _, b in fold.unpriced]}, which no plug-flow row of the screening cost "
            f"prices (its rows: {list(fold.plan.units)})",
        )
    resumed: dict[str, Any] = {}
    if basis_path is not None and Path(basis_path).is_file():
        stored = json.loads(Path(basis_path).read_text(encoding="utf-8"))
        resumed["material_classes"] = stored["material_classes"]
    held = _held_bed_volumes(screening_sizing, base)
    if held:  # a base made by the chain holds each bed's volume (A-S2's request, 15:01)
        resumed["base_bed_volumes_m3"] = held
    return cost_engine.MetricsEngine(
        settings=settings,
        plan=fold.plan,
        cost_table=table,
        costing_scope="screening",
        **resumed,
    )


def _launcher_engine(costing: str, basis_path: Path) -> Callable[..., Any]:
    """The launcher's own engine (no ``make_engine`` given): :func:`_default_engine`, looked up
    at each call (a test may replace it), with step 4's keywords that it takes."""

    def make(settings: Any, plan: Any, base: Any, **more: Any) -> Any:
        target = _default_engine
        given = {k: v for k, v in more.items() if _accepts_keyword(target, k)}
        return target(settings, plan, base, costing=costing, basis_path=basis_path, **given)

    return make


def _accepts_keyword(target: Any, name: str) -> bool:
    try:
        parameters = inspect.signature(target).parameters
    except (TypeError, ValueError):
        return False
    return name in parameters or any(
        p.kind is inspect.Parameter.VAR_KEYWORD for p in parameters.values()
    )


def _held_bed_volumes(screening_sizing: Any, base: pb.PlainBase) -> dict[str, float]:
    """The base folder's bed volumes (``physical.json``, ``volume_m3``), read by A-S2's one
    reader ``screening_sizing.base_bed_volumes``, for ``MetricsEngine(base_bed_volumes_m3=)``.
    A base without them (the bench base) gives ``{}``: the engine and its configuration stay
    as they were. A base with them on a tree whose estimate cannot take them is refused,
    never priced without its beds."""
    beds = (base.physical or {}).get("beds") or ()
    if not any(isinstance(b, Mapping) and pb.BED_OPTIONAL_KEYS[0] in b for b in beds):
        return {}
    reader = getattr(screening_sizing, "base_bed_volumes", None)
    if reader is None or not _accepts_keyword(cost_engine.MetricsEngine, "base_bed_volumes_m3"):
        raise _Refused(
            EXIT_SETTINGS,
            "the base folder holds bed volumes (physical.json volume_m3), and this tree's "
            "screening estimate cannot take them (A-S2's base_bed_volumes and "
            "MetricsEngine(base_bed_volumes_m3=...))",
        )
    try:
        return dict(reader(base.physical))
    except Exception as error:  # noqa: BLE001 - A-S2's reader names a bad volume
        raise _Refused(EXIT_SETTINGS, f"the base folder's bed volumes: {error}") from None


def session_restart_defaults() -> tuple[bool, int, float, float]:
    """Whether this tree's ``HysysSession`` takes :data:`RESTART_KEYWORDS`, with its own
    defaults of the restart limit in a row, the wait step and the longest wait (a tree
    without them: 3 restarts and no wait)."""
    try:
        from sketch2sim.optim.hysys import HysysSession
    except ImportError:
        return False, 3, 0.0, 0.0
    parameters = inspect.signature(HysysSession.__init__).parameters
    if not all(k in parameters for k in RESTART_KEYWORDS):
        return False, 3, 0.0, 0.0
    limit, step, most = (parameters[k].default for k in RESTART_KEYWORDS)
    return True, int(limit), float(step), float(most)


def overrun_s(timeout_s: float, restart_limit: int, wait_step_s: float, wait_max_s: float) -> float:
    """One evaluation's overrun of the wall deadline by E1's own limits (E1 checks no wall
    deadline inside one evaluation): eval_timeout_s with one retry, then up to
    ``restart_limit`` HYSYS restarts in a row at the session's limits
    (:data:`SESSION_LIMITS_S`), each after the first waiting ``wait_step_s`` times
    (n - 1), at most ``wait_max_s`` (amendment 22, 22.3, items 9 and 13)."""
    waits = sum(min(wait_step_s * (n - 1), wait_max_s) for n in range(2, restart_limit + 1))
    return 2.0 * timeout_s + restart_limit * sum(SESSION_LIMITS_S) + waits


def copy_session(
    copy_path: Path,
    sha256: str,
    log_path: Path | None = None,
    *,
    on_pid: Callable[[Any], Any] | None = None,
    watchdog: Watchdog | None = None,
    **options: Any,
) -> Any:
    """The real ``HysysSession`` that opens only the working copy, after checking its
    SHA-256 before every open and every reopen of a restart (the M2 driver's
    ``M2Session.open`` guard), with the session's own log in the run folder.
    ``on_pid`` gets the process id of each start the session logs, as soon as it is
    logged (the launcher writes it into the marker, before any row of a restart is
    stored). With ``watchdog``, each start (the first and every restart's) runs under its
    tight bound: the session's start limit and process-id wait, plus
    :data:`WATCH_START_MARGIN_S`. ``options`` go to ``HysysSession`` (tests give the fake's
    table and dispatch)."""
    import threading

    from sketch2sim.optim.hysys import HysysSession, SessionError

    copy_path = Path(copy_path).resolve()
    lock = threading.Lock()

    def log(event: str, fields: dict) -> None:  # the session's timer thread calls it too
        if log_path is not None:
            line = json.dumps({"at": _now(), "event": event, **fields}, default=str)
            with lock, open(log_path, "a", encoding="utf-8") as handle:
                handle.write(line + "\n")
        if event == "start" and on_pid is not None:
            try:
                on_pid(fields.get("pid"))
            except Exception:  # noqa: BLE001 - noting the id must never break a start;
                pass  # the launcher notes it again after the start and after each restart

    class CopySession(HysysSession):
        def start(self) -> None:
            if watchdog is None:
                return super().start()
            bound = float(self.start_timeout_s) + float(self.pid_wait_s) + WATCH_START_MARGIN_S
            with watchdog.tight(bound, "a HYSYS start"):
                return super().start()

        def open(self, path: Any) -> Any:
            if Path(path).resolve() != copy_path:
                raise SessionError(f"asked to open {path}, not the working copy {copy_path}")
            if pb.sha256_file(copy_path) != sha256:
                raise SessionError(f"the working copy {copy_path} changed before its open")
            return super().open(path)

    return CopySession(**{"visible": False, "log": log, **options})


def _default_lookup(session: Any, base: pb.PlainBase) -> Any:
    """The lookup of every evaluation (STRUCTURE.md 3.2): ``base_lookup``, built from the
    base folder's lookup plan alone."""
    return base_lookup.case_lookup(session, base.lookup_plan())


def _check_engine(engine: Any) -> None:
    if not callable(engine):
        raise _Refused(EXIT_SETTINGS, "the metrics engine is not callable")
    version = getattr(engine, "version", None)
    if not isinstance(version, str) or not version.strip():
        raise _Refused(EXIT_SETTINGS, "the metrics engine declares no version")
    # the scoped and study versions are those that a costing module outside the chain
    # registers (metrics.registered_costing, amendment 19, 19.3, D2): none in a chain
    # process, which loads no strict cost module (D3)
    registered = (getattr(metrics, "registered_costing", None) or (lambda: None))()
    registered = registered if isinstance(registered, Mapping) else {}
    scoped = {*(registered.get("scoped_versions") or ()), registered.get("full_study_version")}
    if version in scoped - {None}:
        raise _Refused(
            EXIT_SETTINGS,
            f"the metrics engine is the scoped version {version!r}, which E1 admits only "
            "with an authenticated costing plan of its own; the launcher takes the "
            "screening engine, or on the bench the engine of a bench module",
        )
    for name in ("read_plan", "missing_by_objective"):
        if not hasattr(engine, name):
            raise _Refused(EXIT_SETTINGS, f"the metrics engine has no {name}")


def chain_basis(base: pb.PlainBase) -> dict[str, Any]:
    """The basis of F2's report for a base made by the chain (brief A-S1, intake, task 5):
    from its hand-over note and its gate inputs, never from a hand-written file."""
    note = base.handover or {}
    choices = [c for c in note.get("choices") or () if isinstance(c, Mapping)]
    package = next((c.get("value") for c in choices if c.get("what") == "package"), None)
    return {
        "label": note.get("label"),
        "remark": note.get("remark"),
        "book": note.get("book"),
        "package": package,
        "components": list(base.gate_inputs.component_order),
        "origin_counts": dict(note.get("origin_counts") or {}),
        "choices": choices,
        # amendment 23, R40: each energy stream that D0 removed; None for a base whose
        # note was exported before the record of them
        pb.HANDOVER_REMOVED: (
            [dict(e) for e in note[pb.HANDOVER_REMOVED] if isinstance(e, Mapping)]
            if isinstance(note.get(pb.HANDOVER_REMOVED), list)
            else None
        ),
    }


def science_reads(engine: Any, base: pb.PlainBase) -> dict[str, dict[str, Read]]:
    """E1's raw read plan, as the M2 driver's science reads build it: every entry of
    ``engine.read_plan()`` by group and key, plus one bed-outlet temperature per bed of
    the plain base (``bed_T_out_C``, a group E1 fills from its caller's plan only)."""
    plan: dict[str, dict[str, Read]] = {}
    for entry in engine.read_plan():
        group, key = entry["group"], entry["key"]
        if key in plan.setdefault(group, {}):
            raise _Refused(EXIT_SETTINGS, f"the engine reads {group}.{key} twice")
        plan[group][key] = Read.model_validate(
            {f: entry[f] for f in ("object", "name", "member", "unit", "components")}
        )
    if base.beds:
        plan["bed_T_out_C"] = {
            bed.hysys_name: Read(object="stream", name=bed.outlet, member="Temperature", unit="C")
            for bed in base.beds
        }
    return plan


# -- the agents behind one seam (brief step 7; amendment 6, A-S1 item 3) ------------------


class NotOfRecord(e1.EvaluatorStop):
    """With the switch for the tries of record: A1, A2 or A3 took its fallback, so the
    run cannot count; it ends at once (exit 11) and is kept as a step."""


@dataclass(frozen=True)
class AgentHooks:
    """A1 to A3 behind one seam, so the launcher's wiring is tested with stand-ins and
    B-S2's modules (A1 to A3, the harness's context and ``summarize``) come with the
    merge. A1's, A2's and A3's outcomes carry ``source``, ``call_id`` and
    ``fallback_reason``; the launcher writes no prompt and no DEFAULT rule."""

    context: Callable[[Path, bool], Any]
    propose_variables: Callable[[Path, Path | None, Any], tuple[Mapping[str, Any], Any]]
    make_e4_chooser: Callable[[Any], Callable[..., Any]]
    write_tradeoff: Callable[[Path, Sequence[Mapping[str, Any]], str, Any], Any]
    summarize: Callable[[Path], Mapping[str, Any]]
    llm_timeout_s: float
    pin_deadlines_s: Mapping[str, float]
    a3_input_error: type[BaseException] = ValueError
    """A3's own refusal of its inputs (B-S2's ``A3InputError``): recorded as not run; any
    other error of A3 is recorded as an error, which a try of record does not pass."""
    wired_card_agents: tuple[str, ...] | None = None
    """The agents whose cards are wired in this commit: the harness's ``WIRED_CARD_AGENTS``
    (B-S2), None where the harness names none. ``--cards`` naming an agent outside it is
    refused (exit 2; amendment 126, item 2)."""
    find_record: Callable[[Path, str], Path] | None = None
    """The harness's ``find_record(log_dir, call_id)`` (B-S2): the path of a call's record in
    the agents' folder, from which A1's cards per variable are read where ``--cards`` names
    ``a1`` (:data:`A1_CARDS_KEY`); None where the harness has none."""


@dataclass(frozen=True)
class A4Hooks:
    """A4 behind one seam (stream A-S3): ``make_observer`` takes the keywords of
    ``monitor.A4Observer``, ``make_drill(after_rows)`` is ``monitor.CrashDrill``,
    ``make_decider(ctx)`` is ``a4_correction.make_decider``, ``stop_type`` is
    ``monitor.A4Stop`` (an ``EvaluatorStop`` with ``reason``). The observer goes to
    ``monitor.guarded_search(..., observer=...)``."""

    make_observer: Callable[..., Any]
    make_drill: Callable[[int], Any]
    make_decider: Callable[[Any], Any]
    stop_type: type
    events_file: str = "a4_events.jsonl"
    summary_file: str = "a4_summary.json"


A4_COUNTS: tuple[str, ...] = (
    "triggers",
    "calls",
    "a4_wall_s",
    "decisions_by_source",
    "decisions_by_action",
    "fallbacks_by_kind_and_reason",
    "errors_by_kind",
    "not_asked",
    "not_decided",
    "withheld",
    "restarts_by_a4",
    "restarts_by_g1",
    "drill",
)
"""The counts of ``a4_summary.json`` (format ``a-s3-a4-summary-1``) that
``paper_summary.json`` carries (A-S3's request 5). ``withheld`` came later (A-S3's
01df8e9: the actions withheld from A4's menu, counted by trigger kind and action, once per
trigger, such as ``stop`` at a cluster in the engine's last phase), so that the summary a
paper cites shows how often a stop was withheld; a summary written before it reads as
:data:`A4_COUNTS_ABSENT` says."""

A4_COUNTS_ABSENT: dict[str, Any] = {"withheld": {}}
"""What a count that an older ``a4_summary.json`` lacks reads as: no action withheld, a
zero and never an error. A count not named here reads as None, as before."""


def default_a4_hooks() -> A4Hooks:
    """A-S3's observer, crash drill and A4: refused while they are not on this tree (they
    are not in merge 1; the integration tree holds them)."""
    names = ("A4Observer", "CrashDrill", "A4Stop")
    missing = [n for n in names if not hasattr(monitor, n)]
    if missing:
        raise _Refused(
            EXIT_SETTINGS,
            f"A-S3's A4 observer is not on this tree (monitor lacks {', '.join(missing)}): "
            "--agents on and --crash-drill-after need it",
        )
    try:
        from sketch2sim.optim.agents import a4_correction
    except ImportError as error:
        raise _Refused(
            EXIT_SETTINGS, f"A-S3's a4_correction is not on this tree ({error})"
        ) from None
    return A4Hooks(
        make_observer=monitor.A4Observer,
        make_drill=monitor.CrashDrill,
        make_decider=a4_correction.make_decider,
        stop_type=monitor.A4Stop,
        events_file=a4_correction.EVENTS_FILE,
        summary_file=a4_correction.SUMMARY_FILE,
    )


def a4_counts(search_dir: Path, summary_file: str) -> dict[str, Any] | None:
    """The counts of ``<search folder>/a4_summary.json`` for ``paper_summary.json``, or
    None when the run made no A4 summary; an unreadable file is named, never patched."""
    path = Path(search_dir) / summary_file
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        return {"unreadable": f"{type(error).__name__}: {error}"}
    counts = {k: data.get(k, copy.deepcopy(A4_COUNTS_ABSENT.get(k))) for k in A4_COUNTS}
    counts["format"] = data.get("format")
    counts["file_sha256"] = paper_log.sha256_of(path)
    return counts


def _json_value(value: Any) -> Any:
    """``value`` as ``search.json`` takes it (``SearchRecord.update`` writes with
    ``allow_nan=False``): a numpy scalar or array as its Python value, a tuple as a list, a
    mapping's keys as text, a non-finite number as its text (``"inf"``, ``"-inf"``, ``"nan"``)
    and any other object as its text."""
    if isinstance(value, np.ndarray):
        value = value.tolist()
    elif isinstance(value, np.generic):
        value = value.item()
    if isinstance(value, float) and not math.isfinite(value):
        return str(value)
    if isinstance(value, Mapping):
        return {str(k): _json_value(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_value(v) for v in value]
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    return str(value)


def backbone_runs(events: Any) -> list[dict[str, Any]]:
    """Each backbone run's report among an engine search's ``events`` (``result.events``: the
    entries with the key ``backbone_run``, as ``engine/loop.py``'s ``_report_backbone`` appends
    them), as ``search.json`` takes it (``_json_value``), with two keys added (the advising
    session's ruling of 3 Dec 2026, 02:51): ``n``, the variables E4 kept, as the length of the
    run's first point in unit coordinates (``first_unit``, the engine's own count of the
    interpolation set, ``2 * len(first_unit) + 1``), else of its selected start; and
    ``model_steps`` = max(0, ``objective_calls`` - (2n + 1)): COBYQA's first 2n + 1 calls build
    its interpolation set, each later call is a model-based step (A-S1's note, "The backbone's
    model-based steps"). Both are null where the report gives no point or no whole number of
    calls; the list is empty where no backbone run ran."""
    runs: list[dict[str, Any]] = []
    for event in events or ():
        if not isinstance(event, Mapping) or "backbone_run" not in event:
            continue
        run = _json_value(event)
        n = next(
            (len(run[k]) for k in ("first_unit", "selected_start_unit") if isinstance(run.get(k), list)),
            None,
        )
        calls = run.get("objective_calls")
        known = n is not None and isinstance(calls, int) and not isinstance(calls, bool)
        run["n"] = n
        run["model_steps"] = max(0, calls - (2 * n + 1)) if known else None
        runs.append(run)
    return runs


def session_log_events(path: Path) -> list[dict[str, Any]]:
    """The events of one session log (``work/<run id>/session_log.jsonl``), in order; a
    line that is not a JSON object is left out; no file: none."""
    path = Path(path)
    if not path.is_file():
        return []
    events = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            value = json.loads(line)
        except ValueError:
            continue
        if isinstance(value, dict):
            events.append(value)
    return events


def use_beside_limits(
    *,
    rows: Sequence[Mapping[str, Any]],
    budget: Any,
    wall_s: float,
    deadline_min: float,
    session_events: Sequence[Mapping[str, Any]],
    restart_limit: Any,
    a4: Mapping[str, Any] | None,
    a4_caps: Mapping[str, Any] | None,
    backbone_runs: Sequence[Mapping[str, Any]] | None,
    calls_per_run: Any,
) -> list[dict[str, Any]]:
    """Each use of the run beside its limit, for ``paper_summary.json``'s key
    :data:`paper_log.USE_KEY` (amendment 23, 23.8, A-S1, item 5; R41; Haochen's point 6), in
    this order: the search rows of each phase (E1's search origins; no limit) and in all
    beside the solve budget; this invocation's wall minutes beside its deadline; this
    invocation's HYSYS restarts in all (no limit) and the most in a row beside the restart
    limit (the session log's ``restart`` events, whose ``count`` is the restart's place in a
    row with no completed solve; F1's session logs into the same file); A4's calls,
    seconds and restarts beside its caps (``max_calls``, ``a4_wall_cap_s`` and, by amendment
    26, 26.3, item 1, ``max_restarts_by_a4``), only where A4's observer ran (``a4``: the
    counts of ``a4_summary.json``); each backbone run's calls beside the calls per run, one
    per entry of ``backbone_runs`` (the engine's events where the search was entered, else
    the list stored in ``search.json``). A use or a limit that is not known is null."""

    def entry(what: str, use: Any, limit: Any, unit: str) -> dict[str, Any]:
        return {"what": what, "use": use, "limit": limit, "unit": unit}

    origins: dict[str, int] = {}
    for row in rows:
        origin = row.get("origin")
        if origin in e1.SEARCH_ORIGINS:
            origins[origin] = origins.get(origin, 0) + 1
    out = [entry(f"search rows: {o}", origins.get(o, 0), None, "rows") for o in e1.SEARCH_ORIGINS]
    out.append(entry("search rows in all", sum(origins.values()), budget, "rows"))
    out.append(entry("minutes of this invocation", round(wall_s / 60.0, 1), deadline_min, "min"))
    restarts = [e for e in session_events if e.get("event") == "restart"]
    places = [
        e["count"]
        for e in restarts
        if isinstance(e.get("count"), int) and not isinstance(e.get("count"), bool)
    ]
    out.append(entry("HYSYS restarts of this invocation", len(restarts), None, "restarts"))
    out.append(entry("most HYSYS restarts in a row", max(places, default=0), restart_limit, "restarts"))
    if a4 is not None:
        caps = a4_caps or {}
        out.append(entry("A4 calls", a4.get("calls"), caps.get("max_calls"), "calls"))
        out.append(entry("A4 seconds", a4.get("a4_wall_s"), caps.get("a4_wall_cap_s"), "s"))
        # amendment 26, 26.3, item 1: A4's restarts beside their cap
        out.append(entry("A4 restarts", a4.get("restarts_by_a4"), caps.get("max_restarts_by_a4"), "restarts"))
    for run in backbone_runs or ():
        out.append(
            entry(f"backbone run {run.get('backbone_run')}: calls", run.get("objective_calls"), calls_per_run, "calls")
        )
    return out


def g1_restart_pids(row: Mapping[str, Any]) -> list[int]:
    """The process ids of G1's restarts in one E1 row (``g1_events``: an event
    ``restart`` with outcome ``reopened`` and an integer ``pid``)."""
    events = row.get("g1_events")
    pids = []
    for event in events if isinstance(events, list) else ():
        if not isinstance(event, Mapping):
            continue
        pid = event.get("pid")
        if (
            event.get("event") == "restart"
            and event.get("outcome") == "reopened"
            and isinstance(pid, int)
            and not isinstance(pid, bool)
        ):
            pids.append(pid)
    return pids


def default_agent_hooks() -> AgentHooks:
    """B-S2's agents and harness: refused while they are not on this tree."""
    try:
        from sketch2sim.optim.agents import _harness, a1_variables, a2_strategy, a3_tradeoff
    except ImportError as error:
        raise _Refused(
            EXIT_SETTINGS,
            f"--agents on: B-S2's agents are not on this tree ({error}); they arrive "
            "with merge 1",
        ) from None
    from sketch2sim import config

    def propose(base_folder: Path, skeleton: Path | None, ctx: Any) -> tuple[Mapping, Any]:
        inputs = a1_variables.load_base_inputs(base_folder, skeleton)
        result = a1_variables.propose(inputs, ctx, reader=None)  # base values: see A1
        return result.variables_json, result.outcome

    def tradeoff(folder: Path, rows: Sequence[Mapping], base_case_id: str, ctx: Any) -> Any:
        return a3_tradeoff.write_tradeoff(folder, rows, base_case_id, ctx).outcome

    return AgentHooks(
        context=lambda log_dir, live: _harness.AgentContext(log_dir=log_dir, live=live),
        propose_variables=propose,
        make_e4_chooser=a2_strategy.make_e4_chooser,
        write_tradeoff=tradeoff,
        summarize=_harness.summarize,
        llm_timeout_s=float(config.LLM_TIMEOUT),
        pin_deadlines_s={k: float(v.deadline_s) for k, v in _harness.AGENT_PIN.items()},
        a3_input_error=getattr(a3_tradeoff, "A3InputError", ValueError),
        wired_card_agents=wired_agents(getattr(_harness, "WIRED_CARD_AGENTS", None)),
        find_record=getattr(_harness, "find_record", None),
    )


def wired_agents(value: Any) -> tuple[str, ...] | None:
    """The harness's ``WIRED_CARD_AGENTS`` as a tuple of names; None where it is missing or is
    not a collection of names (then no agent counts as wired)."""
    if isinstance(value, (tuple, list, set, frozenset)) and all(isinstance(n, str) for n in value):
        return tuple(value)
    return None


def unwired_cards(cards: tuple[str, ...], wired: tuple[str, ...] | None) -> str | None:
    """The refusal of a switch ``--cards`` that names an agent whose cards this commit does not
    wire (amendment 126, item 2), or None where each named agent is wired."""
    missing = [n for n in cards if wired is None or n not in wired]
    if not missing:
        return None
    reason = (
        "the harness has no WIRED_CARD_AGENTS"
        if wired is None
        else f"the harness's WIRED_CARD_AGENTS names {', '.join(wired) or 'none'}"
    )
    return (
        f"--cards {','.join(cards)}: the cards of {', '.join(missing)} are not wired in this "
        f"commit ({reason}); leave --cards out, or use a build that wires them"
    )


def parse_cards(value: str | Sequence[str] | None) -> tuple[str, ...] | None:
    """The switch ``--cards`` (``briefs/HANDBOOK_RAG_2026-12-04.md``, section 4, item 1): None
    when it is left out, so the command is today's; otherwise the names, a comma-separated
    list, sorted. Each must be one of :data:`CARDS_AGENTS` and given once; anything else
    raises ValueError (the launcher refuses the run, exit 2)."""
    if value is None:
        return None
    given = value.split(",") if isinstance(value, str) else list(value)
    names = [str(n).strip() for n in given]
    if not names or not all(names):
        raise ValueError(
            f"--cards is a comma-separated list of agents ({', '.join(CARDS_AGENTS)}), not {value!r}"
        )
    unknown = [n for n in names if n not in CARDS_AGENTS]
    if unknown:
        raise ValueError(
            f"--cards on the search command takes only {', '.join(CARDS_AGENTS)}, not "
            f"{', '.join(unknown)} (the chain command passes each child its own agents)"
        )
    if len(set(names)) != len(names):
        raise ValueError(f"--cards names an agent twice: {value!r}")
    return tuple(sorted(names))


def with_cards(ctx: Any, cards: tuple[str, ...] | None) -> Any:
    """The agents' context with the switch set: ``dataclasses.replace`` on the context that
    ``hooks.context(log_dir, live)`` returns, whose two-argument call does not change
    (``briefs/HANDBOOK_RAG_2026-12-04.md``, section 3, item 11). With the switch left out
    (None) the context is returned as it is, untouched. A context that takes no field
    ``cards`` (a tree without B-S2's hook in ``agents/_harness.py``), or that refuses the
    names, is refused (exit 2)."""
    if cards is None:
        return ctx
    try:
        return dataclasses.replace(ctx, **{CARDS_KEY: frozenset(cards)})
    except Exception as error:  # noqa: BLE001 - TypeError without the field, the harness's own refusal
        raise _Refused(
            EXIT_SETTINGS,
            f"--cards: the agents' context on this tree takes no cards ({type(error).__name__}: "
            f"{error}); B-S2's hook in agents/_harness.py gives AgentContext the field",
        ) from None


def stored_switches(
    kept: Mapping[str, Any], run_folder: Path
) -> tuple[str | None, list[str] | None]:
    """The user sheet's SHA-256 and the switch ``--cards`` that A1's stored answer was written
    with (amendment 126, item 4): from A1's record (:data:`A1_SHEET_KEY`, and
    :data:`A1_CARDS_SWITCH_KEY`, which is written only where the switch is given, so a record
    of ``a-s1-4`` or later without it was written with ``--cards`` left out; the readers'
    e_launch-1). A record written before ``a-s1-4`` holds neither: both then come from the
    launcher record of the invocation that asked A1, whose A1 outcome is not a reused one
    (e_launch-2), never from a later invocation's. A folder whose manifest holds no such record
    is refused (exit 2): its sheet and switch are unknown."""
    if A1_SHEET_KEY in kept:
        # a record of a-s1-4 or later: one without the switch's key was written with --cards
        # left out (e_launch-1)
        return kept.get(A1_SHEET_KEY), kept.get(A1_CARDS_SWITCH_KEY)
    try:
        manifest = RunFolder(run_folder.parent, run_folder.name).read_manifest() or {}
    except RunFolderError as error:
        raise _Refused(EXIT_RUN_FOLDER, f"run folder: {error}") from None
    writer = next(
        (
            e["launcher"]
            for e in manifest.get("invocations") or []
            if isinstance(e, Mapping)
            and isinstance(e.get("launcher"), Mapping)
            and _asked_a1(e["launcher"])
        ),
        None,
    )
    if writer is None:
        raise _Refused(
            EXIT_SETTINGS,
            "this run folder holds no launcher record of the invocation that asked A1, so the "
            "sheet and the switch that A1's answer was written with are unknown: start a new run "
            "folder",
        )
    record = writer.get(SHEET_LIMITS_KEY)
    return (record.get("sha256") if isinstance(record, Mapping) else None), writer.get(CARDS_KEY)


def _asked_a1(launcher: Mapping[str, Any]) -> bool:
    """Whether a launcher record is that of an invocation that asked A1: it holds A1's outcome,
    and that outcome is not a reused one (a resume reuses A1's stored answer)."""
    outcomes = launcher.get("agent_outcomes")
    a1 = outcomes.get("A1") if isinstance(outcomes, Mapping) else None
    return isinstance(a1, Mapping) and not a1.get("reused")


def a1_cards_of(
    find: Callable[[Path, str], Path] | None, log_dir: Path, outcome: Any
) -> tuple[dict[str, list[str]] | None, str | None]:
    """A1's cards per variable (``briefs/HANDBOOK_RAG_2026-12-04.md``, section 7, A-S1's row;
    126.7, item 3): the field ``cards`` of each variable of the ``answer`` in A1's call record,
    which the harness's ``find_record`` finds by the outcome's call id. A variable without the
    field names none; an answer that was not taken (A1's fallback) names none. ``(None, why)``
    where the record cannot be read: the search goes on, and the launcher says why."""
    call_id = getattr(outcome, "call_id", None)
    if find is None:
        return None, "the harness has no find_record"
    if not isinstance(call_id, str) or not call_id:
        return None, "A1's outcome has no call id"
    try:
        record = json.loads(Path(find(Path(log_dir), call_id)).read_text(encoding="utf-8"))
    # any error: the search goes on, as record_base_slacks does, so that a paid A1 answer whose
    # variables.json is written always gets its A1 record (the judge's j_launch-6; 133.4, item 4 (c))
    except Exception as error:  # noqa: BLE001 - the search goes on
        return None, f"{type(error).__name__}: {error}"
    if not isinstance(record, Mapping):
        return None, "A1's call record is not a JSON object"
    if record.get("source") != "llm":
        return {}, None
    answer = record.get("answer")
    variables = answer.get("variables") if isinstance(answer, Mapping) else None
    if not isinstance(variables, list):
        return None, "A1's call record holds no answer with a list of variables"
    out: dict[str, list[str]] = {}
    for item in variables:
        if isinstance(item, Mapping) and isinstance(item.get("id"), str):
            given = item.get("cards")
            out[item["id"]] = (
                list(dict.fromkeys(c for c in given if isinstance(c, str)))
                if isinstance(given, list)
                else []
            )
    return out, None


def sheet_ids_in(path: Path | None) -> list[str]:
    """The ids with the reserved prefix (:data:`SHEET_PREFIX`) in a ``--variables`` file
    (amendment 126, item 4); none where no file is given or it cannot be read as JSON (the
    parse of the variables refuses such a file later)."""
    if path is None:
        return []
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    constraints = data.get("constraints") if isinstance(data, Mapping) else None
    if not isinstance(constraints, list):
        return []
    return [
        str(c["id"])
        for c in constraints
        if isinstance(c, Mapping) and str(c.get("id") or "").startswith(SHEET_PREFIX)
    ]


OUTLET_FLOW = ("stream", "MolarFlow", "kgmole/h")
"""(object, member, unit) of the drawn outlet's flow that B3 records (``acceptance.OUTLET_FLOW``)."""


def outlet_items(base: Any) -> list[Any]:
    """The ``completion.add_outlets`` items of the base folder's D0 record (none when it
    has none)."""
    completion = base.d0_record.get("completion")
    items = completion.get("add_outlets") if isinstance(completion, Mapping) else None
    return list(items) if isinstance(items, list) else []


def b3_outlet_reader(acceptance: Mapping[str, Any] | None) -> Callable[[Read], Any] | None:
    """The base-case reader that the outlet entries take tau from (open point 16 of
    ``STRUCTURE.md``): the flow of each drawn outlet as B3 recorded it in the base folder's
    ``acceptance.json`` (B3's ``read.outlets``, ``drawn`` and ``drawn_flow``). Any other read,
    and a drawn outlet that B3 did not record, read None: ``variables.outlet_entry`` then
    writes no tau. None for a bench base, which has no ``acceptance.json``."""
    if acceptance is None:
        return None
    blocking = acceptance.get("blocking") if isinstance(acceptance, Mapping) else None
    b3 = next(
        (b for b in blocking or () if isinstance(b, Mapping) and b.get("id") == "B3"), None
    )
    read = b3.get("read") if isinstance(b3, Mapping) else None
    outlets = read.get("outlets") if isinstance(read, Mapping) else None
    flows = {
        o["drawn"]: o.get("drawn_flow")
        for o in (outlets if isinstance(outlets, list) else ())
        if isinstance(o, Mapping) and isinstance(o.get("drawn"), str)
    }

    def reader(read: Read) -> Any:
        if (read.object, read.member, read.unit) != OUTLET_FLOW or read.components:
            return None
        return flows.get(read.name)

    return reader


def outlet_entries_due(base: Any, skeleton: Path | None) -> list[dict[str, Any]]:
    """The entries of the outlets that D0 added, formed before A1 is asked and before the
    run folder is written (open point 16 of ``STRUCTURE.md``; A-S1's review of 4 Dec, the
    launcher, points 1 and 2): one ``upper_limit`` per item, written by
    ``variables.outlet_entries`` with tau from B3's record (:func:`b3_outlet_reader`). None
    on a bench base or when the D0 record adds no outlet. Refused before A1: an outlet whose
    tau B3's record cannot give (exit 7); an entry on a stream that the base's lookup does
    not serve, and an ``outlet_`` entry of the skeleton (which A1 keeps, so it is not added
    again) that is not the entry written here (exit 2)."""
    items = outlet_items(base)
    reader = b3_outlet_reader(base.acceptance)
    if not items or reader is None:
        return []
    try:
        entries = outlet_entries(items, reader)
    except VariablesError as error:
        raise _Refused(
            EXIT_BASE,
            f"the outlets that D0 added: {error} (tau comes from check B3's record in "
            f"{Path(base.folder) / 'acceptance.json'})",
        ) from None
    served = base.lookup_plan().lookup_names.get("stream", frozenset())
    problems = [
        f"{e['id']}: the plain base's lookup does not serve the stream {e['read'].get('name')!r}"
        for e in entries
        if e["read"].get("name") not in served
    ]
    try:
        given = json.loads(Path(skeleton).read_text(encoding="utf-8")) if skeleton else {}
    except (OSError, ValueError):
        given = {}  # A1 refuses a skeleton it cannot read, before any call
    held = given.get("constraints") if isinstance(given, Mapping) else None
    written = {e["id"]: json.loads(json.dumps(e)) for e in entries}
    problems += [
        f"the skeleton {skeleton} holds {c.get('id')!r}, which is not the entry that check "
        "B3's record gives at this base"
        for c in (held if isinstance(held, list) else ())
        if isinstance(c, Mapping)
        and str(c.get("id", "")).startswith(OUTLET_PREFIX)
        and written.get(c.get("id")) != c
    ]
    if problems:
        raise _Refused(
            EXIT_SETTINGS, "variables: the outlets that D0 added: " + "; ".join(problems)
        )
    return entries


def with_outlet_entries(
    proposed: Mapping[str, Any], entries: Sequence[Mapping[str, Any]]
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """A1's answer and the entries of the outlets that D0 added (:func:`outlet_entries_due`),
    outside A1's answer (open point 16 of ``STRUCTURE.md``), at the end of ``constraints``;
    an entry whose id A1's answer already holds is not added (:func:`outlet_check` then
    judges it). Returns the file to write and the entries added."""
    data = dict(proposed)
    if not entries:
        return data, []
    constraints = data.get("constraints")
    held = list(constraints) if isinstance(constraints, list) else []
    present = {c.get("id") for c in held if isinstance(c, Mapping)}
    added = [e for e in entries if e["id"] not in present]
    if added:
        data["constraints"] = [*held, *added]
    return data, added


def outlet_check(parsed: Any, base: Any) -> dict[str, Any] | None:
    """The outlets that D0 added, against the file the search uses, before HYSYS starts
    (open point 16 of ``STRUCTURE.md``): on a chain base whose D0 record adds outlets, a file
    that holds ``outlet_`` entries must hold exactly one per item, each with B3's tau
    (:func:`check_outlets` with :func:`b3_outlet_reader`), on a stream that the base's
    lookup serves; otherwise the run is refused (exit 2). A file that holds none (the agents
    off, or a run folder written before this check) is run as before, and the record says
    so. None on a bench base or when the D0 record adds no outlet."""
    items = outlet_items(base)
    reader = b3_outlet_reader(base.acceptance)
    if not items or reader is None:
        return None
    entries = [e for e in parsed.outcome_entries() if e.id.startswith(OUTLET_PREFIX)]
    if not entries:
        return {
            "items": len(items),
            "entries": [],
            "note": "the file holds no outlet entry: no point is judged on the flow of an "
            "outlet that D0 added",
        }
    try:
        problems = list(check_outlets(parsed, items, reader))
    except VariablesError as error:
        problems = list(error.problems)
    if not problems:  # each entry is then an upper_limit on its outlet's flow
        served = base.lookup_plan().lookup_names.get("stream", frozenset())
        problems = [
            f"{e.id}: the plain base's lookup does not serve the stream "
            f"{e.constraint.read.name!r}"
            for e in entries
            if e.constraint.read.name not in served
        ]
    if problems:
        raise _Refused(
            EXIT_SETTINGS, "variables: the outlets that D0 added: " + "; ".join(problems)
        )
    return {
        "items": len(items),
        "entries": [e.id for e in entries],
        "tau": {e.id: e.constraint.limit.value for e in entries},
    }


# -- the user sheet's limits at the beds (amendment 119, 119.5; push 1 of amendment 121) ----

SHEET_PREFIX = "sheet_limit_"
"""The prefix of the entries that code writes from the user sheet's limits (119.5, point 3):
one per bed of a reactor unit that a temperature limit names. Reserved for those entries, as
``outlet_`` is for the outlets that D0 added."""
SHEET_LIMITS_KEY = "sheet_limits"
"""The key of the launcher record with the sheet's limits, applied and not applied (119.5,
point 6; amendment 121 names the key until ``STRUCTURE.md`` is amended). None where no sheet
is given and the base names none: today's record."""
SHEET_ENTRIES_KEY = "sheet_entries"
"""The key of A1's record with the sheet's entries that code added after A1's answer (beside
``outlet_entries``); written only where a sheet is given or named."""
SHEET_FORMAT = "s2s-reactions-1"
"""The format of the user sheet's ``reactions.json`` (``USER_SHEET.md``, 2.2)."""
SHEET_BED_TYPE = "pfreactorop"
"""A plug-flow bed among the objects of a substitution of the D0 record (R-S1's
``reactor_beds``)."""
SHEET_JUDGED_AT = "bed_outlets"
"""Where the search judges a limit that the sheet places at a reactor unit: at each bed's
outlet, where the base's build applies it (amendment 121, change 5)."""
SHEET_NOT_JUDGED = (
    "the beds' inlets: a limit that the sheet places at a reactor unit is judged at each bed's "
    "outlet only, where the base's build applies it"
)
SHEET_READ: Mapping[str, str] = {
    "object": "stream",
    "member": "Temperature",
    "unit": "C",
}
"""The read of a bed outlet's temperature without its name: the read of ``raw.bed_T_out_C``
(:func:`science_reads`)."""
SHEET_SCALE_FROM = (
    "settings sizing.dT_min_C: the scale of a temperature margin is the minimum approach "
    "temperature (plan section 7.1)"
)
SHEET_UNJUDGED = {
    "agents_off": "the agents off: the --variables file is used as it is and holds no entry on "
    "this bed outlet's temperature at least as tight (119.5, point 5)",
    "resumed": "A1's stored answer, which this resume reuses, holds no entry on this bed "
    "outlet's temperature at least as tight (it was written without the sheet)",
    "fresh": "the file holds no entry on this bed outlet's temperature at least as tight",
}
"""Why a bed is named not applied, by where the file the search uses comes from."""


@dataclass(frozen=True)
class SheetLimit:
    """One entry of the sheet's ``limits``, as R-S1's ``read_reactions`` reads it, with its
    position in the list."""

    index: int
    id: str
    quantity: str
    unit_id: str
    bound: str
    value: float
    unit: str

    def record(self) -> dict[str, Any]:
        return {
            "limit": self.id,
            "quantity": self.quantity,
            "unit_id": self.unit_id,
            "bound": self.bound,
            "value": self.value,
            "unit": self.unit,
        }


@dataclass(frozen=True)
class SheetBed:
    """One bed at which a temperature limit of the sheet is judged, with the entry that code
    writes there."""

    limit: SheetLimit
    bed: str
    outlet: str
    entry: Mapping[str, Any]


@dataclass(frozen=True)
class SheetPlan:
    """The sheet's limits for one run, formed before A1 is asked (119.5, points 1 to 3):
    the file and its SHA-256 (None where no sheet is given), what its SHA-256 was checked
    against, the beds with their entries and the limits not applied with why."""

    file: str | None
    sha256: str | None
    against: str
    beds: tuple[SheetBed, ...]
    not_applied: tuple[Mapping[str, Any], ...]


def read_sheet_limits(path: str | os.PathLike[str]) -> tuple[SheetLimit, ...]:
    """The ``limits`` of a user sheet's ``reactions.json`` (format ``s2s-reactions-1``,
    ``USER_SHEET.md`` 2.2), with the checks of R-S1's ``read_reactions``: each limit has an
    id, a quantity ``temperature`` or ``pressure``, a location of kind ``unit`` with its
    label, a bound ``max`` or ``min``, a value and a unit; and, so that each entry has its own
    id, a finite value and an id given once. The reactions are the basis agent's and R-S1's,
    not read here. Raises ValueError with every problem."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise ValueError(
            f"{path} cannot be read as JSON ({type(error).__name__}: {error})"
        ) from None
    if not isinstance(data, Mapping) or data.get("format") != SHEET_FORMAT:
        raise ValueError(f"{path} is not a reactions file of format {SHEET_FORMAT!r}")
    given = data.get("limits") or []
    if not isinstance(given, list):
        raise ValueError(f"{path}: limits is a list")
    problems: list[str] = []
    limits: list[SheetLimit] = []
    for i, entry in enumerate(given):
        where = f"limits[{i}]"
        if not isinstance(entry, Mapping):
            problems.append(f"{where}: not a JSON object")
            continue
        location = entry.get("location")
        try:
            limit = SheetLimit(
                i,
                str(entry["id"]),
                str(entry["quantity"]),
                str(location["label"]),  # type: ignore[index]
                str(entry["bound"]),
                float(entry["value"]),
                str(entry["unit"]),
            )
        except (KeyError, TypeError, ValueError) as error:
            problems.append(f"{where}: {type(error).__name__}: {error}")
            continue
        if not isinstance(location, Mapping) or location.get("kind") != "unit":
            problems.append(f"{where}: a limit is placed at a unit")
        if limit.quantity not in ("temperature", "pressure"):
            problems.append(f"{where}: quantity {limit.quantity!r}")
        if limit.bound not in ("max", "min"):
            problems.append(f"{where}: bound {limit.bound!r}")
        if not math.isfinite(limit.value):
            problems.append(f"{where}: value {limit.value!r} is not a finite number")
        if any(other.id == limit.id for other in limits):
            problems.append(f"{where}: the id {limit.id!r} is given twice")
        limits.append(limit)
    if problems:
        raise ValueError(f"{path}: " + "; ".join(problems))
    return tuple(limits)


def sheet_beds(base: Any, units: set[str]) -> dict[str, list[tuple[str, str]]]:
    """Per reactor unit id of ``units``, its plug-flow beds in flow order with their outlets:
    the objects of type ``pfreactorop`` of the unit's substitution in the D0 record's
    ``completion.substitute_units`` (R-S1's ``reactor_beds``), each with the first product
    that the record names as its outlet. Each must be a bed of ``physical.json`` with the same
    name and outlet, on a stream that the base's lookup serves; otherwise the run is refused
    (exit 7). A bench base takes its beds from the same two files."""
    completion = base.d0_record.get("completion")
    subs = (
        completion.get("substitute_units") if isinstance(completion, Mapping) else None
    )
    held = {b.hysys_name: b.outlet for b in base.beds}
    served = base.lookup_plan().lookup_names.get("stream", frozenset())
    out: dict[str, list[tuple[str, str]]] = {}
    problems: list[str] = []
    for sub in subs if isinstance(subs, list) else ():
        if not isinstance(sub, Mapping) or str(sub.get("unit_id")) not in units:
            continue
        unit = str(sub.get("unit_id"))
        objects = sub.get("objects")
        for item in objects if isinstance(objects, list) else ():
            if not isinstance(item, Mapping) or item.get("type") != SHEET_BED_TYPE:
                continue
            name = item.get("hysys_name")
            products = item.get("products")
            outlet = products[0] if isinstance(products, list) and products else None
            where = f"the D0 record's bed {name!r} of {unit}"
            if not isinstance(name, str) or name not in held:
                problems.append(f"{where} is not a bed of physical.json")
            elif held[name] != outlet:
                problems.append(
                    f"{where} has the outlet {outlet!r}, physical.json {held[name]!r}"
                )
            elif outlet not in served:
                problems.append(
                    f"{where}: the plain base's lookup does not serve the stream {outlet!r}"
                )
            else:
                out.setdefault(unit, []).append((name, outlet))
    if problems:
        raise _Refused(EXIT_BASE, "the user sheet's limits: " + "; ".join(problems))
    return out


def sheet_entry_id(limit_id: str, bed: str) -> str:
    """``sheet_limit_<limit id>_<bed>``, each character that an id never holds
    (``variables.ID_FORBIDDEN``) written as ``_``; the entry's note keeps both names."""
    raw = f"{SHEET_PREFIX}{limit_id}_{bed}"
    return "".join("_" if c in ID_FORBIDDEN else c for c in raw)


def sheet_entry(
    limit: SheetLimit, bed: str, outlet: str, scale: float, sha256: str
) -> dict[str, Any]:
    """The entry of one temperature limit at one bed, as code writes it (119.5, point 3): an
    ``upper_limit`` for ``max``, a ``lower_limit`` for ``min``, on the bed outlet's
    ``Temperature`` in C (the read of ``raw.bed_T_out_C``), at the sheet's value exactly
    with no allowance (amendment 121, change 4), scaled by the settings' ``sizing.dT_min_C``
    in K. Raises :class:`ConstraintError` where the catalogue refuses it."""
    entry = {
        "id": sheet_entry_id(limit.id, bed),
        "kind": "outcome",
        "type": "upper_limit" if limit.bound == "max" else "lower_limit",
        "class": CLASS_OF_KIND["outcome"],
        "read": {
            "object": SHEET_READ["object"],
            "name": outlet,
            "member": SHEET_READ["member"],
            "unit": SHEET_READ["unit"],
        },
        "limit": {
            "value": limit.value,
            "unit": limit.unit,
            "note": (
                f"the user sheet's limit {limit.id}: {limit.quantity} {limit.bound} "
                f"{limit.value:g} {limit.unit} at the unit {limit.unit_id}, judged at the outlet "
                f"of its bed {bed} (amendment 119, 119.5)"
            ),
        },
        "source": (
            f"user sheet reactions.json (SHA-256 {sha256}), limits[{limit.index}], id "
            f"{limit.id}: written by code (amendment 119, 119.5)"
        ),
        "slack_scale": {"value": float(scale), "unit": "K", "from": SHEET_SCALE_FROM},
    }
    parse_constraint(
        {k: entry[k] for k in ("type", "read", "limit", "source", "slack_scale")}
    )
    return entry


def _sheet_reserved_problems(
    constraints: Any, written: Mapping[str, Mapping[str, Any]], where: str
) -> list[str]:
    """An entry with the reserved prefix must be an entry that code writes from the sheet
    given, unchanged (119.5, point 4: as for ``outlet_``)."""
    problems = []
    for c in constraints if isinstance(constraints, list) else ():
        if not isinstance(c, Mapping) or not str(c.get("id", "")).startswith(
            SHEET_PREFIX
        ):
            continue
        want = written.get(c.get("id"))
        if want is None:
            problems.append(
                f"{where} holds {c.get('id')!r}, which stands for no bed limit of the sheet given"
            )
        elif json.loads(json.dumps(c)) != json.loads(json.dumps(want)):
            problems.append(
                f"{where} holds {c.get('id')!r}, which is not the entry that code writes from the sheet"
            )
    return problems


def sheet_limits_due(
    base: Any,
    reactions: Path | None,
    skeleton: Path | None,
    settings: Mapping[str, Any],
) -> SheetPlan | None:
    """The user sheet's limits, read and checked before A1 is asked and before the run folder
    is written (119.5, points 1 to 3; amendment 121, changes 2 and 3). None where no sheet is
    given and the base names none (today's run).

    * A base made by the chain: the sheet's SHA-256 must be the hand-over note's
      ``chain.user_sheet.reactions_sha256``, and a sheet given where the note names none is
      refused (exit 7). Where the note names a sheet and none is given, the search is refused
      (exit 7), before any agent call, any session and any run folder (amendment 121, push 2;
      126.7, item 6; 133.3, item 1).
    * A bench base (no ``handover.json``): the sheet is taken, its SHA-256 not checked.
    * Each temperature limit in C at a reactor unit gives one entry per bed of the unit
      (:func:`sheet_beds`, :func:`sheet_entry`). A pressure limit, a temperature in another
      unit and a unit with no plug-flow bed are named not applied, with why.
    * A skeleton's entry with the reserved prefix that is not the entry written here is
      refused (exit 2), as A1 keeps the skeleton's constraints."""
    note = base.handover
    chain = note.get("chain") if isinstance(note, Mapping) else None
    sheet = chain.get("user_sheet") if isinstance(chain, Mapping) else None
    named = sheet.get("reactions_sha256") if isinstance(sheet, Mapping) else None
    if reactions is None:
        if note is None or named is None:
            return None
        raise _Refused(
            EXIT_BASE,
            "no sheet given to the search: --reactions is missing, and the hand-over note names "
            f"a reactions sheet (SHA-256 {named}): give --reactions with that sheet (amendment "
            "121, push 2; 126.7, item 6)",
        )
    try:
        digest = _sha256(Path(reactions))
    except OSError as error:
        raise _Refused(
            EXIT_SETTINGS, f"--reactions: {reactions} cannot be read ({error})"
        ) from None
    if note is not None:
        if named is None:
            raise _Refused(
                EXIT_BASE,
                f"--reactions {reactions}: the plain base's hand-over note names no reactions "
                "sheet (chain.user_sheet.reactions_sha256 is null): the chain built this base "
                "without one",
            )
        if named != digest:
            raise _Refused(
                EXIT_BASE,
                f"--reactions {reactions}: its SHA-256 {digest} is not the one that the plain "
                f"base's hand-over note names ({named}): not the sheet this base was built from",
            )
        against = "equal to the hand-over note's chain.user_sheet.reactions_sha256"
    else:
        against = "not checked: a bench base holds no handover.json"
    try:
        limits = read_sheet_limits(reactions)
    except ValueError as error:
        raise _Refused(EXIT_SETTINGS, f"--reactions: {error}") from None
    not_applied: list[Mapping[str, Any]] = []
    judged: list[SheetLimit] = []
    for limit in limits:
        if limit.quantity != "temperature":
            why = f"a {limit.quantity} limit: the search judges the sheet's temperature limits only (119.5)"
        elif limit.unit != "C":
            why = (
                f"a temperature limit in {limit.unit!r}: the search reads the beds' outlets in C, "
                "as the base's build does"
            )
        else:
            judged.append(limit)
            continue
        not_applied.append({**limit.record(), "why": why})
    beds = sheet_beds(base, {limit.unit_id for limit in judged}) if judged else {}
    scale = None
    if judged:
        node = (settings.get("sizing") or {}).get("dT_min_C")
        scale = node.get("value") if isinstance(node, Mapping) else None
        if (
            isinstance(scale, bool)
            or not isinstance(scale, (int, float))
            or not scale > 0
        ):
            raise _Refused(
                EXIT_SETTINGS,
                f"the user sheet's limits: the settings' sizing.dT_min_C is {scale!r}, not a "
                "number above 0 (the scale of a temperature margin, plan section 7.1)",
            )
    planned: list[SheetBed] = []
    for limit in judged:
        at = beds.get(limit.unit_id)
        if not at:
            why = (
                f"{limit.unit_id} has no plug-flow bed in the D0 record's "
                "completion.substitute_units: no outlet to judge the limit at"
            )
            not_applied.append({**limit.record(), "why": why})
            continue
        for bed, outlet in at:
            try:
                entry = sheet_entry(limit, bed, outlet, float(scale), digest)  # type: ignore[arg-type]
            except ConstraintError as error:
                raise _Refused(
                    EXIT_SETTINGS,
                    f"the user sheet's limit {limit.id} at {bed}: {error}",
                ) from None
            planned.append(SheetBed(limit, bed, outlet, entry))
    ids = [b.entry["id"] for b in planned]
    twice = sorted({i for i in ids if ids.count(i) > 1})
    if twice:
        raise _Refused(
            EXIT_SETTINGS, f"the user sheet's limits give the entry id(s) {twice} twice"
        )
    written = {b.entry["id"]: b.entry for b in planned}
    try:
        given = (
            json.loads(Path(skeleton).read_text(encoding="utf-8")) if skeleton else {}
        )
    except (OSError, ValueError):
        given = {}  # A1 or the variables check refuses a file it cannot read
    problems = _sheet_reserved_problems(
        given.get("constraints") if isinstance(given, Mapping) else None,
        written,
        f"the file {skeleton}",
    )
    if problems:
        raise _Refused(
            EXIT_SETTINGS, "variables: the user sheet's limits: " + "; ".join(problems)
        )
    return SheetPlan(
        str(reactions), digest, against, tuple(planned), tuple(not_applied)
    )


def _bed_entries(constraints: Sequence[Any], bed: SheetBed) -> list[tuple[str, float]]:
    """(id, limit) of each outcome entry of the file, other than the sheet's own, that judges
    the bed outlet's temperature in C with the same bound as the sheet's entry, a number as
    its limit."""
    out = []
    for c in constraints:
        if (
            not isinstance(c, Mapping)
            or c.get("kind") != "outcome"
            or c.get("type") != bed.entry["type"]
            or str(c.get("id", "")).startswith(SHEET_PREFIX)
        ):
            continue
        read, limit = c.get("read"), c.get("limit")
        if not (isinstance(read, Mapping) and isinstance(limit, Mapping)):
            continue
        if {**SHEET_READ, "name": bed.outlet} != {
            k: read.get(k) for k in ("object", "name", "member", "unit")
        }:
            continue
        value = limit.get("value")
        if (
            read.get("components")
            or limit.get("unit") != "C"
            or isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not math.isfinite(value)
        ):
            continue
        out.append((str(c.get("id")), float(value)))
    return out


def _as_tight(value: float, limit: SheetLimit) -> bool:
    """An entry's limit at least as tight as the sheet's (amendment 121, change 1)."""
    return value <= limit.value if limit.bound == "max" else value >= limit.value


def with_sheet_entries(
    proposed: Mapping[str, Any], plan: SheetPlan | None
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """A1's answer and the sheet's entries at the end of ``constraints`` (119.5, point 3; 4 as
    amendment 121, change 1, has it): for each bed the sheet's entry is left out where the
    answer holds an entry on the same read with the same bound at least as tight, or the
    sheet's entry itself (:func:`sheet_check` judges it); beside a looser one it is added, and
    the record names the pair. Returns the file to write and the entries added."""
    data = dict(proposed)
    if plan is None or not plan.beds:
        return data, []
    constraints = data.get("constraints")
    held = list(constraints) if isinstance(constraints, list) else []
    present = {c.get("id") for c in held if isinstance(c, Mapping)}
    added = [
        json.loads(json.dumps(b.entry))
        for b in plan.beds
        if b.entry["id"] not in present
        and not any(_as_tight(v, b.limit) for _, v in _bed_entries(held, b))
    ]
    if added:
        data["constraints"] = [*held, *added]
    return data, added


def sheet_check(
    variables_json: Mapping[str, Any], plan: SheetPlan | None, *, source: str
) -> dict[str, Any] | None:
    """The record of the sheet's limits against the file the search uses, before HYSYS
    starts (119.5, point 6; amendment 121, changes 1 and 5): for each limit applied, the
    entries that judge it at the bed outlets, by bed, and the pairs where the sheet's entry
    stands beside a looser one; each limit not applied, with why (a bed whose outlet no entry
    judges at least as tightly is named with its limit). An entry with the reserved prefix
    that is not the entry written here is refused (exit 2). ``source``: ``agents_off``,
    ``resumed`` or ``fresh`` (:data:`SHEET_UNJUDGED`). None where ``plan`` is None."""
    if plan is None:
        return None
    constraints = variables_json.get("constraints")
    held = list(constraints) if isinstance(constraints, list) else []
    if plan.file is not None:
        written = {b.entry["id"]: b.entry for b in plan.beds}
        problems = _sheet_reserved_problems(held, written, "variables.json")
        if problems:
            raise _Refused(
                EXIT_SETTINGS,
                "variables: the user sheet's limits: " + "; ".join(problems),
            )
    present = {c.get("id") for c in held if isinstance(c, Mapping)}
    applied: dict[str, dict[str, Any]] = {}
    unjudged: dict[str, tuple[SheetLimit, list[str]]] = {}
    for b in plan.beds:
        others = _bed_entries(held, b)
        tight = [i for i, v in others if _as_tight(v, b.limit)]
        if b.entry["id"] in present:
            by = [b.entry["id"], *tight]
            pairs = [
                {"bed": b.bed, "entry": i, "limit": v, "sheet_entry": b.entry["id"]}
                for i, v in others
                if not _as_tight(v, b.limit)
            ]
        elif tight:
            by, pairs = tight, []
        else:
            unjudged.setdefault(b.limit.id, (b.limit, []))[1].append(b.bed)
            continue
        item = applied.setdefault(
            b.limit.id,
            {
                **b.limit.record(),
                "judged_at": SHEET_JUDGED_AT,
                "entries": [],
                "beds": {},
                "pairs": [],
            },
        )
        item["entries"] = list(dict.fromkeys([*item["entries"], *by]))
        item["beds"][b.bed] = by
        item["pairs"].extend(pairs)
    not_applied = [dict(n) for n in plan.not_applied]
    for limit, beds in unjudged.values():
        not_applied.append(
            {**limit.record(), "beds": beds, "why": SHEET_UNJUDGED.get(source, source)}
        )
    return {
        "file": plan.file,
        "sha256": plan.sha256,
        "against": plan.against,
        "applied": list(applied.values()),
        "not_applied": not_applied,
        "not_judged": SHEET_NOT_JUDGED,
    }


def sheet_line(record: Mapping[str, Any]) -> str:
    """The launcher's one line on the user sheet's limits (119.5, point 6)."""
    applied = [
        f"{a['limit']} ({a['quantity']} {a['bound']} {a['value']:g} {a['unit']} at "
        f"{a['unit_id']}) at {len(a['beds'])} bed outlet(s) by {', '.join(a['entries'])}"
        for a in record.get("applied") or ()
    ]
    missing = [
        f"{n.get('limit') or 'the sheet'}: {n.get('why')}"
        for n in record.get("not_applied") or ()
    ]
    return (
        f"the user sheet's limits ({record.get('file') or 'no file given'}, SHA-256 "
        f"{record.get('sha256')}; {record.get('against')}): applied {'; '.join(applied) or 'none'}; "
        f"NOT APPLIED {'; '.join(missing) or 'none'}"
    )


def sheet_base_slacks(
    record: Mapping[str, Any] | None, row: Mapping[str, Any]
) -> tuple[Mapping[str, Any] | None, list[str]]:
    """The record with the base row's signed slack (K; None where the row measured none) of
    each entry that judges an applied limit, under ``base_row_slack`` (amendment 121, change
    4), and one line per limit that the base row is past. The sheet's value is kept exactly,
    with no allowance, and the search goes on."""
    if not isinstance(record, Mapping) or not record.get("applied"):
        return record, []
    gate = row.get("gate") if isinstance(row.get("gate"), Mapping) else {}
    slacks = gate.get("slacks") if isinstance(gate.get("slacks"), Mapping) else {}
    out = copy.deepcopy(dict(record))
    lines = []
    for item in out["applied"]:
        values: dict[str, float | None] = {}
        for entry_id in item["entries"]:
            value = slacks.get(entry_id)
            good = (
                isinstance(value, (int, float))
                and not isinstance(value, bool)
                and math.isfinite(value)
            )
            values[entry_id] = float(value) if good else None
        item["base_row_slack"] = values
        past = [
            f"{i} by {-v:.4g} K" for i, v in values.items() if v is not None and v < 0
        ]
        if past:
            lines.append(
                f"the base row is past the user sheet's limit {item['limit']} ({item['quantity']} "
                f"{item['bound']} {item['value']:g} {item['unit']} at {item['unit_id']}): "
                + ", ".join(past)
                + "; the sheet's value is kept exactly, with no allowance, and the search goes on"
            )
    return out, lines


def _outcome_record(outcome: Any) -> dict[str, Any]:
    return {
        "source": getattr(outcome, "source", None),
        "call_id": getattr(outcome, "call_id", None),
        "fallback_reason": getattr(outcome, "fallback_reason", None),
        "tries": getattr(outcome, "tries", None),
    }


def _bench_costing_registered() -> bool:
    """Whether a costing module outside the chain has registered its costing in this
    process (``metrics.registered_costing``; a bench module does, as it loads the bench's
    engine)."""
    return (getattr(metrics, "registered_costing", None) or (lambda: None))() is not None


def _takes_opt_in() -> bool:
    """Whether the engine's ``run_search`` on this tree takes A-S3's opt-in (by its signature)."""
    return DENSIFY_KEYWORD in inspect.signature(engine_search).parameters


def _search_record(search_dir: Path) -> Mapping[str, Any]:
    """The engine's ``search.json`` of the search folder, read by the engine's own reader (no
    NaN), or ``{}`` where it is absent or unreadable."""
    try:
        data = read_json(search_dir / SEARCH_JSON)
    except RecordError:
        return {}
    return data if isinstance(data, Mapping) else {}


def _summary_line(**fields: Any) -> str:
    return json.dumps(fields, ensure_ascii=True, default=str)


def run(
    *,
    base: str | os.PathLike[str],
    variables: str | os.PathLike[str] | None,
    workbook: str | os.PathLike[str],
    run_folder: str | os.PathLike[str],
    arm: str,
    seed: int,
    deadline_min: float,
    verify_front: bool = False,
    make_session: Callable[[Path], Any] | None = None,
    make_engine: Callable[[Mapping[str, Any], Any, pb.PlainBase], Any] | None = None,
    finish_bench: Callable[..., Any] | None = None,
    make_lookup: Callable[[Any, pb.PlainBase], Any] | None = None,
    clock: Callable[[], float] | None = None,
    sleep: Callable[[float], None] | None = None,
    wall: Callable[[], float] | None = None,
    marker: str | os.PathLike[str] | None = None,
    protected: Sequence[str | os.PathLike[str]] | None = None,
    dry_run: bool = False,
    solve_budget: int | None = None,
    optimizer: Mapping[str, Any] | None = None,
    init_rule: bool = True,
    costing: str = "screening",
    hv_frame: str | os.PathLike[str] | None = None,
    frame_module: Any = None,
    fork: str | os.PathLike[str] | None = None,
    progress_note: str | os.PathLike[str] | None = None,
    agents: bool = False,
    live_llm: bool = False,
    try_of_record: bool = False,
    cards: str | Sequence[str] | None = None,
    reactions: str | os.PathLike[str] | None = None,
    agent_hooks: AgentHooks | None = None,
    crash_drill_after: int | str | None = None,
    ablation: str | None = None,
    restart_limit: int | None = None,
    restart_wait_step_s: float | None = None,
    a4_max_calls: int | None = None,
    a4_wall_cap_s: float | None = None,
    a4_hooks: A4Hooks | None = None,
    processes: Any = None,
    audit: Callable[[Path], Mapping[str, Any]] | None = None,
    watchdog: Watchdog | None = None,
    stream: str = "A-S1",
    command: str = "run_search.run",
    echo: Callable[[str], Any] = print,
) -> int:
    """Run one search; returns the exit code (module docstring). Every argument after
    ``verify_front`` is a seam for tests or for the CLI (``audit``: the no-cs4 audit of the
    run folder at the end, :func:`run_audit` when None; ``watchdog``: the run-level
    watchdog, a :class:`Watchdog` over ``work/<run_id>/watchdog.txt`` when None).
    ``finish_bench``: F1 and F2 of a bench base (a base without ``handover.json``), F2's bench
    report included, called at the engine arm as ``pareto_run.finish_nominal_search`` is
    (``search_dir, run_id=..., evaluator=..., bench_report=True``); the bench module hands it
    over (:data:`BENCH_MODULE`), as the launcher imports no module of the bench report
    (amendment 28, 28.2, item 2 (iii)). None, anything that cannot be called, or a callable
    that cannot take that call (the evaluator only with ``verify_front``): a bench base is
    refused (exit 2, before HYSYS); a base made by the chain never uses it. If it returns
    None, that is F1's failure (:data:`F1_NO_OUTCOME`, exit 9).
    ``cards``: the switch ``--cards`` (:func:`parse_cards`; None: left out, today's command).
    ``reactions``: the user sheet's ``reactions.json`` (``--reactions``), whose limits are
    judged at the beds' outlets (:func:`sheet_limits_due`; None: none given).
    ``init_rule``: the initial design rule (:func:`initial_design`), at the engine arm; the
    command line always takes it, and only the stand-in tests written before the rule set it
    False, so that their small designs stay as they were (no record, no line, no override).
    ``ablation``: the switch ``--ablation`` (amendment 240, 240.5; None: left out, today's
    command), one of ``engine.config.ABLATIONS``, on the engine arm only and never with
    ``try_of_record``; it reaches the engine as :data:`ABLATION_KEYWORD`."""
    clock = clock or time.monotonic
    sleep = sleep or time.sleep
    wall = wall or time.monotonic
    run_folder = Path(run_folder)
    started = wall()
    state: dict[str, Any] = {"run_id": None, "search_id": None, "stop_rule": None, "rows": 0}

    def finish(code: int, message: str | None = None) -> int:
        if message:
            echo(message)
        echo(
            _summary_line(
                run_id=state["run_id"],
                arm=arm,
                seed=seed,
                search_id=state["search_id"],
                stop_rule=state["stop_rule"],
                rows=state["rows"],
                front=state.get("front"),
                densify_after_unresolved_backbone=state.get(DENSIFY_RECORD_KEY),
                # the switch only where given (amendment 240, 240.5): the line names the plan
                **({ABLATION_KEYWORD: ablation} if ablation is not None else {}),
                exit=code,
            )
        )
        return code

    try:
        return _run(
            base=Path(base),
            variables=None if variables is None else Path(variables),
            workbook=Path(workbook),
            run_folder=run_folder,
            arm=arm,
            seed=seed,
            deadline_min=deadline_min,
            verify_front=verify_front,
            make_session=make_session,
            make_engine=make_engine or _launcher_engine(costing, run_folder / SCREENING_BASIS),
            costing=costing if make_engine is None else "injected",
            finish_bench=finish_bench,
            make_lookup=make_lookup or _default_lookup,
            clock=clock,
            sleep=sleep,
            wall=wall,
            started=started,
            marker=Path(marker) if marker is not None else None,
            protected=protected,
            dry_run=dry_run,
            solve_budget=solve_budget,
            optimizer=dict(optimizer or {}),
            init_rule=init_rule,
            hv_frame=Path(hv_frame) if hv_frame is not None else None,
            frame_module=frame_module,
            fork=Path(fork) if fork is not None else None,
            progress_note=Path(progress_note) if progress_note is not None else None,
            agents=agents,
            live_llm=live_llm,
            try_of_record=try_of_record,
            cards=cards,
            reactions=Path(reactions) if reactions is not None else None,
            agent_hooks=agent_hooks,
            crash_drill_after=crash_drill_after,
            ablation=ablation,
            restart_limit=restart_limit,
            restart_wait_step_s=restart_wait_step_s,
            a4_max_calls=a4_max_calls,
            a4_wall_cap_s=a4_wall_cap_s,
            a4_hooks=a4_hooks,
            processes=processes,
            audit=audit,
            watchdog=watchdog,
            stream=stream,
            command=command,
            echo=echo,
            state=state,
            finish=finish,
        )
    except _Refused as refusal:
        return finish(refusal.code, f"refused: {refusal}")
    except Exception as error:  # noqa: BLE001 - every exit records its end and its line
        text = f"error exit: launcher: {type(error).__name__}: {error}"
        folder = state.get("folder")
        if folder is not None:
            try:
                manifest = folder.read_manifest() or {}
                entry = next(
                    (e for e in manifest.get("invocations", []) if e.get("run_id") == folder.run_id),
                    {},
                )
                if entry.get("ended") is None:
                    folder.update_invocation(ended=text)
            except Exception as problem:  # noqa: BLE001 - the original error is reported
                echo(f"ended could not be written: {problem}")
        return finish(EXIT_ERROR, text)


def _lookup_serves(plan: pb.LookupPlan, word: str, name: str) -> bool:
    """Whether the plain base's lookup reaches the object ``word`` ``name``: a word of the
    lookup itself by the names that ``lookup.json`` lists for it; E1's own words
    ``tray_section`` and ``column_spec`` through the lookup's one column, each as E1's
    evaluator takes its column: a tray section's column is the part of its name before the
    last "/"; a column specification's handle names the column itself, its spec apart."""
    if word in plan.lookup_names:
        # only the words the lookup itself serves (review of the launcher, N3: the
        # plan's column_energy_stream is no word of base_lookup.GATE_WORDS)
        return word in base_lookup.GATE_WORDS and name in plan.lookup_names[word]
    if word == "tray_section":
        # name.rpartition("/"), as the evaluator's read of a tray section (amendment 169,
        # 169.1, item 3 (a)): a column whose own name holds a slash is reached
        return plan.column is not None and name.rpartition("/")[0] == plan.column
    if word == "column_spec":
        # the whole name, as the evaluator resolves a handle (the column's flowsheet by the
        # handle's name, then its spec; amendment 170, 170.4)
        return plan.column is not None and name == plan.column
    return False


def _handle_problems(parsed: Any, plan: pb.LookupPlan) -> list[str]:
    """Each variable whose handle names an object the plain base's lookup does not
    serve (checked before HYSYS starts; E1's own words reach the column)."""
    problems = []
    for variable in parsed.all_variables():
        handle = variable.hysys_handle
        if not _lookup_serves(plan, handle.object, handle.name):
            problems.append(f"{variable.id} ({handle.object} {handle.name!r})")
    return problems


def unserved_reads(reads: Mapping[str, Mapping[str, Any]], plan: pb.LookupPlan) -> list[str]:
    """Each read of E1's raw read plan (:func:`science_reads`: the metrics engine's reads, the
    stream pressures, temperatures and flows of each costed row among them, and the beds'
    outlet temperatures) whose object the plain base's lookup does not serve, as its group,
    key, word and name. E1 would stop at the first row with the lookup's own error; the
    launcher refuses it before HYSYS starts, in the dry run too (amendment 166, 166.1, item 3
    (e)). A read of the word ``column_spec`` is never served: E1 reaches a column
    specification through a variable's handle only, which names its spec apart, and its
    reads reach no such object (amendment 170, 170.4)."""
    problems = []
    for group, entries in sorted(reads.items()):
        for key, read in sorted(entries.items()):
            word, name = getattr(read, "object", None), getattr(read, "name", None)
            if (
                not (isinstance(word, str) and isinstance(name, str))
                or word == "column_spec"
                or not _lookup_serves(plan, word, name)
            ):
                problems.append(f"{group}.{key} ({word} {name!r})")
    return problems


def _run(**a: Any) -> int:  # noqa: C901 - one straight sequence, as the brief lists it
    echo, state, finish = a["echo"], a["state"], a["finish"]
    arm, seed = a["arm"], a["seed"]
    # 0. the arguments
    if arm not in ARMS:
        raise _Refused(EXIT_SETTINGS, f"--arm is one of {', '.join(ARMS)}, not {arm!r}")
    if isinstance(seed, bool) or not isinstance(seed, int) or seed < 0:
        raise _Refused(EXIT_SETTINGS, f"--seed is a whole number of at least 0, not {seed!r}")
    deadline_min = a["deadline_min"]
    if not (isinstance(deadline_min, (int, float)) and math.isfinite(deadline_min) and deadline_min > 0):
        raise _Refused(EXIT_SETTINGS, "--deadline-min is a number of minutes above 0")
    if a["costing"] not in (*COSTINGS, "injected"):
        raise _Refused(EXIT_SETTINGS, f"--costing is one of {', '.join(COSTINGS)}")
    ablation = a["ablation"]
    if ablation is not None:  # amendment 240, 240.5: one phase removed, for an experiment
        if ablation not in ABLATIONS:
            raise _Refused(
                EXIT_SETTINGS, f"--ablation is one of {', '.join(ABLATIONS)}, not {ablation!r}"
            )
        if arm != "engine":
            raise _Refused(
                EXIT_SETTINGS,
                f"--ablation {ablation}: the switch removes a phase of the engine arm, not of "
                f"the {arm} arm",
            )
        if a["try_of_record"]:
            raise _Refused(
                EXIT_SETTINGS,
                f"--ablation {ablation} with --try-of-record: an ablation run is never a run "
                "of record",
            )
        if a["crash_drill_after"] == DRILL_INIT2 and ablation == NO_INITIAL_DESIGN:
            raise _Refused(
                EXIT_SETTINGS,
                f"--crash-drill-after {DRILL_INIT2} with --ablation {ablation}: the search has "
                "no initial design",
            )
        if ABLATION_KEYWORD not in inspect.signature(engine_search).parameters:
            raise _Refused(
                EXIT_SETTINGS,
                f"--ablation: the engine on this tree takes no {ABLATION_KEYWORD}",
            )
    held = [n for n in F2_HAND_FILES if (Path(a["run_folder"]) / n).is_file()]
    if len(held) == len(F2_HAND_FILES) and not _bench_costing_registered():
        raise _Refused(EXIT_SETTINGS, BENCH_F2_REFUSAL.format(files=", ".join(held)))
    agents = bool(a["agents"])
    if a["live_llm"] and not agents:
        raise _Refused(EXIT_SETTINGS, "--live-llm needs --agents on")
    if a["try_of_record"] and not agents:
        raise _Refused(EXIT_SETTINGS, "--try-of-record needs --agents on")
    if a["variables"] is None and not agents:  # A1 proposes them (amendment 3, item 2)
        raise _Refused(EXIT_SETTINGS, "--variables is required with --agents off")
    try:  # the handbook's switch (briefs/HANDBOOK_RAG_2026-12-04.md, section 4)
        cards = parse_cards(a["cards"])
    except ValueError as error:
        raise _Refused(EXIT_SETTINGS, str(error)) from None
    if cards is not None and not (agents and a["live_llm"]):
        raise _Refused(
            EXIT_SETTINGS, "--cards needs --agents on and --live-llm, as on the chain command"
        )
    hooks: AgentHooks | None = None
    if agents:
        hooks = a["agent_hooks"] or default_agent_hooks()
        if a["live_llm"]:
            longest = max(hooks.pin_deadlines_s.values())
            if hooks.llm_timeout_s > longest:
                raise _Refused(
                    EXIT_SETTINGS,
                    f"--live-llm: the client's time limit ({hooks.llm_timeout_s:g} s) is "
                    f"longer than the pin's longest deadline ({longest:g} s): set "
                    f"{LLM_TIMEOUT_ENV}={longest:g} in the shell and start again",
                )
        if cards is not None:  # refused before anything is written
            refusal = unwired_cards(cards, hooks.wired_card_agents)  # amendment 126, item 2
            if refusal is not None:
                raise _Refused(EXIT_SETTINGS, refusal)
            # a context without the field
            with_cards(hooks.context(Path(a["run_folder"]) / AGENTS_DIR, bool(a["live_llm"])), cards)
        if a["arm"] == "engine" and "e4_chooser" not in inspect.signature(engine_search).parameters:
            raise _Refused(
                EXIT_SETTINGS,
                "--agents on: the engine on this tree takes no e4_chooser (A-S3's hook "
                "arrives with merge 1)",
            )
    # the drill's row as the command gave it, a whole number or the word init2, which the
    # plan below works out once the variables are known (amendment 146); drill_after is the
    # number, None until then for the word
    drill_given = a["crash_drill_after"]
    if drill_given is not None and drill_given != DRILL_INIT2 and (
        isinstance(drill_given, bool) or not isinstance(drill_given, int) or drill_given < 1
    ):
        raise _Refused(
            EXIT_SETTINGS,
            f"--crash-drill-after is a whole number of at least 1 or the word {DRILL_INIT2}, "
            f"not {drill_given!r}",
        )
    if drill_given == DRILL_INIT2 and arm != "engine":
        raise _Refused(
            EXIT_SETTINGS,
            f"--crash-drill-after {DRILL_INIT2}: the initial design's rows are the engine arm's "
            f"alone, not the {arm} arm's",
        )
    drill_after: int | None = drill_given if isinstance(drill_given, int) else None
    a4: A4Hooks | None = None
    if agents or drill_given is not None:  # A4 decides; the drill runs in its observer
        a4 = a["a4_hooks"] or default_a4_hooks()
        if "observer" not in inspect.signature(monitor.guarded_search).parameters:
            raise _Refused(
                EXIT_SETTINGS,
                "monitor.guarded_search on this tree takes no observer (A-S3's A4 "
                "observer is not on this tree)",
            )
    # amendment 22, 22.3, items 9 to 11: the restart limit, its wait and A4's caps reach the
    # code only from these flags (how a run of record gets them: 22.11, item 1, with Haochen)
    takes_restarts, restart_n, restart_step_s, restart_most_s = session_restart_defaults()
    session_options: dict[str, Any] = {}
    for flag, keyword, value, rule in (
        ("--restart-limit", RESTART_KEYWORDS[0], a["restart_limit"], "a whole number of at least 1"),
        ("--restart-wait-step-s", RESTART_KEYWORDS[1], a["restart_wait_step_s"], "a number of seconds of at least 0"),
    ):
        if value is None:
            continue
        whole = isinstance(value, int) and not isinstance(value, bool)
        good = (
            whole and value >= 1
            if keyword == RESTART_KEYWORDS[0]
            else (whole or isinstance(value, float)) and math.isfinite(value) and value >= 0
        )
        if not good:
            raise _Refused(EXIT_SETTINGS, f"{flag} is {rule}, not {value!r}")
        if not takes_restarts:
            raise _Refused(
                EXIT_SETTINGS,
                f"{flag}: the HYSYS session on this tree takes no {keyword} (A-S3's cdeb7c2)",
            )
        session_options[keyword] = value
    restart_n = session_options.get(RESTART_KEYWORDS[0], restart_n)
    restart_step_s = float(session_options.get(RESTART_KEYWORDS[1], restart_step_s))
    a4_caps = {
        key: value
        for key, value in (("max_calls", a["a4_max_calls"]), ("a4_wall_cap_s", a["a4_wall_cap_s"]))
        if value is not None
    }
    a4_settings = None
    if a4_caps:
        if a4 is None:
            raise _Refused(
                EXIT_SETTINGS,
                "--a4-max-calls and --a4-wall-cap-s are A4's caps: they need A4's observer "
                "(--agents on or --crash-drill-after)",
            )
        settings_type = getattr(monitor, "A4Settings", None)
        if settings_type is None:
            raise _Refused(EXIT_SETTINGS, "A4's caps: monitor on this tree has no A4Settings (A-S3's)")
        try:
            a4_settings = settings_type(**a4_caps)
        except (TypeError, ValueError) as error:
            raise _Refused(EXIT_SETTINGS, f"A4's caps: {error}") from None
    fork = a["fork"] or fork_root()
    marker = a["marker"] or default_marker(fork)
    held = LightGate(marker, (), stream="", command="", deadline="").foreign_markers()
    if held:  # before C0 writes anything into the run folder
        raise _Refused(EXIT_ERROR, f"light gate: {', '.join(held)}: another run holds HYSYS")

    # 1. the plain base
    try:
        base = pb.check_folder(a["base"])
        image = base.check_image(fork)
    except pb.PlainBaseError as error:
        raise _Refused(EXIT_BASE, f"plain base: {error}") from None
    if base.handover is None and not _bench_costing_registered():
        raise _Refused(EXIT_SETTINGS, BENCH_BASE_REFUSAL)
    if base.handover is None and not _takes_step_9s_call(a["finish_bench"], a["verify_front"]):
        raise _Refused(EXIT_SETTINGS, BENCH_HOOK_REFUSAL)
    if drill_given is not None and base.kind == "test":
        raise _Refused(
            EXIT_SETTINGS,
            "--crash-drill-after: the crash drill is never part of a test's run (the "
            "plain base is of kind test)",
        )
    run_folder: Path = a["run_folder"]

    # the settings workbook and the launcher's overrides, read and checked before A1 (so
    # that a refused workbook or drill row costs no model call) and before C0 writes
    try:
        loaded = load_settings(a["workbook"])
    except SettingsError as error:
        raise _Refused(EXIT_SETTINGS, f"settings: {error}") from None
    data = copy.deepcopy(loaded.data)
    overrides = [
        _override(data, "run", "run_name", run_folder.name, "launcher:--run-folder"),
        _override(data, "optimizer", "seed", seed, "launcher:--seed"),
    ]
    budget = a["solve_budget"]
    if budget is not None:
        if isinstance(budget, bool) or not isinstance(budget, int) or budget < 1:
            raise _Refused(EXIT_SETTINGS, f"--solve-budget is a whole number of at least 1, not {budget!r}")
        # outside the search identity (settings.loader.SEARCH_IDENTITY_EXCLUDED), as
        # run.run_name is; C0's row minimum (10) is for searches, not the milestone
        # checks of one and five evaluations (brief section 5)
        overrides.append(
            _override(data, "optimizer", "solve_budget", budget, "launcher:--solve-budget")
        )
    for key, text in (a["optimizer"] or {}).items():
        if key == "solve_budget" and budget is not None:
            raise _Refused(EXIT_SETTINGS, "solve_budget given by --solve-budget and --optimizer")
        overrides.append(_optimizer_override(data, loaded.ranges, key, text))
    try:  # the engine's own checks of the optimizer block, before anything is written
        early = optimizer_settings(data)
    except ValueError as error:
        raise _Refused(EXIT_SETTINGS, f"optimizer settings: {error}") from None
    if drill_after is not None and drill_after >= early.solve_budget:
        raise _Refused(
            EXIT_SETTINGS,
            f"--crash-drill-after {drill_after}: at or past the solve budget "
            f"({early.solve_budget}), so the drill would never run",
        )

    # the user sheet's limits at the beds (amendment 119, 119.5; push 1 of amendment 121),
    # read and checked before A1, so that a refused sheet costs no model call
    sheet = sheet_limits_due(base, a["reactions"], a["variables"], data)
    if sheet is None or sheet.file is None:  # amendment 126, item 4
        held = sheet_ids_in(a["variables"])
        if held:
            raise _Refused(
                EXIT_SETTINGS,
                f"{a['variables']} holds entries of the user sheet ({', '.join(held)}) but no "
                "sheet is given: give --reactions",
            )

    # A1, once per run folder, before the variables are parsed: the --variables file is
    # its skeleton; the written <run folder>/variables.json is what the search uses, and
    # a resume reuses it without calling A1 again
    ctx = None
    if hooks is not None:
        ctx = with_cards(hooks.context(run_folder / AGENTS_DIR, bool(a["live_llm"])), cards)
        written = run_folder / "variables.json"
        a1_file = run_folder / AGENTS_DIR / A1_RECORD_FILE
        if written.exists():
            # a resume: A1's stored answer, read back with the file's hash and judged by
            # the switch for tries of record as a new answer is (review of the launcher, S1)
            try:
                kept = json.loads(a1_file.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                kept = None
            if not isinstance(kept, Mapping) or kept.get("variables_sha256") != _sha256(written):
                raise _Refused(
                    EXIT_SETTINGS,
                    f"{written} has no record of A1 that matches it ({a1_file}): it was not "
                    "written by A1 through this launcher; start a new run folder",
                )
            # the sheet and the switch that A1's answer was written with (amendment 126,
            # item 4): a resume that gains, drops or changes either is refused at launch
            stored_sheet, stored_switch = stored_switches(kept, run_folder)
            given_sheet = None if sheet is None else sheet.sha256
            if stored_sheet != given_sheet:
                raise _Refused(
                    EXIT_SETTINGS,
                    f"this run folder's A1 answer was written with user sheet {stored_sheet}, "
                    f"and this resume gives {given_sheet}: give --reactions as at the start, "
                    "or start a new run folder",
                )
            given_switch = list(cards) if cards is not None else None
            if stored_switch != given_switch:
                raise _Refused(
                    EXIT_SETTINGS,
                    f"this run folder's A1 answer was written with --cards {stored_switch}, and "
                    f"this resume gives {given_switch}: give --cards as at the start, or start a "
                    "new run folder",
                )
            state["agents"] = {"A1": {**kept, "reused": True, "file": str(written)}}
            if a["try_of_record"] and kept.get("source") != "llm":
                raise _Refused(
                    EXIT_NOT_OF_RECORD,
                    "try of record: A1's stored answer is not from the model "
                    f"({kept.get('fallback_reason')}); the run is a step",
                )
        else:
            # the outlets that D0 added: one entry each, outside A1's answer (open point
            # 16), formed before A1, so that a refusal costs no model call
            due = outlet_entries_due(base, a["variables"])
            (run_folder / AGENTS_DIR).mkdir(parents=True, exist_ok=True)
            try:
                proposed, outcome = hooks.propose_variables(base.folder, a["variables"], ctx)
            except ValueError as error:  # A1's own refusal of its inputs, before any call
                raise _Refused(EXIT_SETTINGS, f"A1: {error}") from None
            proposed, added = with_outlet_entries(proposed, due)
            proposed, sheet_added = with_sheet_entries(proposed, sheet)
            write_json_atomic(written, proposed)
            skeleton = a["variables"]
            a1_on = cards is not None and A1_CARD_NAME in cards
            a1_cards = None
            if a1_on:  # 126.7, item 3: only where --cards names a1
                a1_cards, why = a1_cards_of(hooks.find_record, run_folder / AGENTS_DIR, outcome)
                if why is not None:
                    echo(
                        f"A1's cards per variable could not be read from its call record ({why}): "
                        f"the key {A1_CARDS_KEY} of {A1_RECORD_FILE} is null; the search goes on"
                    )
            a1_record = {
                **_outcome_record(outcome),
                "skeleton": None if skeleton is None else str(skeleton),
                "skeleton_sha256": None if skeleton is None else _sha256(skeleton),
                "variables_sha256": _sha256(written),
                OUTLET_ENTRIES_KEY: added,
                **({SHEET_ENTRIES_KEY: sheet_added} if sheet is not None else {}),
                A1_SHEET_KEY: None if sheet is None else sheet.sha256,
                # e_launch-1: the switch's key only where --cards is given
                **({A1_CARDS_SWITCH_KEY: list(cards)} if cards is not None else {}),
                **({A1_CARDS_KEY: a1_cards} if a1_on else {}),
            }
            write_json_atomic(a1_file, a1_record)
            state["agents"] = {"A1": a1_record}
            if a["try_of_record"] and getattr(outcome, "source", None) != "llm":
                raise _Refused(
                    EXIT_NOT_OF_RECORD,
                    "try of record: A1 took its fallback "
                    f"({getattr(outcome, 'fallback_reason', None)}); the run is a step",
                )
        a["variables"] = written

    # the variables (the file the search uses)
    try:
        variables_bytes = a["variables"].read_bytes()
        variables_json = json.loads(variables_bytes.decode("utf-8"))
        parsed = parse_variables(variables_json)
        check_ready_for_search(parsed)
        problems = check_bounds(parsed)
        if problems:
            raise VariablesError(list(problems))
        spec = SearchSpec.from_variables(parsed)
    except (OSError, ValueError, VariablesError, SpaceError) as error:
        raise _Refused(EXIT_SETTINGS, f"variables: {error}") from None
    try:
        areas = base.bed_areas_m2(parsed)
        voids = base.bed_void_fractions(parsed)
        flows = base.reference_flows_kgmole_h(parsed)
    except pb.PlainBaseError as error:
        raise _Refused(EXIT_BASE, f"plain base against the variables: {error}") from None
    unserved = _handle_problems(parsed, base.lookup_plan())
    if unserved:
        raise _Refused(
            EXIT_SETTINGS,
            "variables whose handle the plain base's lookup does not serve: "
            + ", ".join(unserved),
        )
    outlets = outlet_check(parsed, base)
    if outlets is not None:
        if outlets["entries"]:
            echo(
                f"outlets that D0 added: {len(outlets['entries'])} upper_limit entries, tau "
                "from check B3's record: "
                + ", ".join(f"{k} {v!r} kgmole/h" for k, v in outlets["tau"].items())
            )
        else:
            echo(f"outlets that D0 added: {outlets['items']}; {outlets['note']}")
    if not agents:
        sheet_source = "agents_off"
    elif (state.get("agents") or {}).get("A1", {}).get("reused"):
        sheet_source = "resumed"
    else:
        sheet_source = "fresh"
    sheet_record = sheet_check(variables_json, sheet, source=sheet_source)
    if sheet_record is not None:
        echo(sheet_line(sheet_record))

    # the initial design rule (amendment 77): a function of the number of searched
    # variables only, now that it is known and before C0 freezes the settings; the value
    # goes into the run's record, where a resume reads it (initial_design). The engine arm
    # only: the baseline arms have no Sobol design and no eps pairs (A-S1's review, point 3)
    design = None
    # without the initial design (amendment 240, 240.5) the rule does not act: no record, no
    # override, sobol_factor as the workbook or --optimizer gives it; a run folder begun with
    # an initial design is refused, as its search folder would be another one
    if ablation == NO_INITIAL_DESIGN:
        begun = _no_design_in_a_designed_folder(run_folder)
        if begun is not None:
            raise _Refused(EXIT_RUN_FOLDER, begun)
    if a["init_rule"] and arm == "engine" and ablation != NO_INITIAL_DESIGN:
        design, design_override, design_warnings = initial_design(
            run_folder,
            data,
            len(spec.searched),
            start=early.sobol_factor,
            explicit="sobol_factor" in (a["optimizer"] or {}),
            ranges=loaded.ranges,
            try_of_record=bool(a["try_of_record"]),  # guard 1 (153.2, item 3)
        )
        if design_override is not None:
            overrides.append(design_override)
        # guard 2 (153.2, item 4): the rows before the backbone against the budget
        budget_lines = design_budget_lines(
            design,
            budget=early.solve_budget,
            morris_r=early.morris_r,
            evals_per_run=early.backbone_evals_per_run,
        )
        shown = budget_lines if ablation is None else []  # an ablation run: its own lines
        for line in design_lines(design) + design_warnings + shown:
            echo(line)
    if ablation is not None:  # the shortened plan (amendment 240, 240.5)
        for line in ablation_lines(
            ablation,
            searched=len(spec.searched),
            factor=design["value"] if design is not None else early.sobol_factor,
            budget=early.solve_budget,
            morris_r=early.morris_r,
            evals_per_run=early.backbone_evals_per_run,
        ):
            echo(line)

    # 2. C0 with the launcher's overrides (read and checked above, before A1)
    drill_plan = None
    if drill_given is not None:
        # the base row, then (engine arm) the Morris rows: r x (d + 1) for d searched
        searched_n = len(spec.searched)
        morris = early.morris_r * (searched_n + 1) if arm == "engine" else 0
        worked = ""
        if drill_given == DRILL_INIT2:
            # after the initial design's first row (amendment 146): the base row, the Morris
            # rows and that row
            worked = f" ({DRILL_INIT2}: 2 + {early.morris_r} x ({searched_n} + 1))"
            if 2 + morris >= early.solve_budget:
                raise _Refused(
                    EXIT_SETTINGS,
                    f"--crash-drill-after {DRILL_INIT2}: row {2 + morris}{worked} is at or past "
                    f"the solve budget ({early.solve_budget}), so the drill would never run",
                )
        drill_after = 2 + morris if drill_given == DRILL_INIT2 else int(drill_given)
        drill_plan = {
            "after_rows": drill_after,
            "given": drill_given,
            "budget": early.solve_budget,
            "base_rows": 1,
            "morris_rows": morris,
            "after_base_and_morris": drill_after > 1 + morris,
        }
        echo(
            f"crash drill: after search row {drill_after} of a budget of "
            f"{early.solve_budget}{worked}; the base row is row 1 and the Morris rows end at "
            f"row {1 + morris}; the drill's crash falls on row {drill_after + 1}"
        )
    state["overrides"] = overrides
    loaded = dataclasses.replace(loaded, data=data)
    folder = RunFolder(run_folder.parent, run_folder.name)
    try:
        inputs = folder.check_inputs(image)
        folder.begin_invocation(
            inputs=inputs,
            workbook_bytes=loaded.workbook_bytes,
            workbook_sha256=loaded.workbook_sha256,
            loader_version=loaded.data["loader_version"],
        )
    except RunFolderError as error:
        raise _Refused(EXIT_RUN_FOLDER, f"run folder: {error}") from None
    state["run_id"] = run_id = folder.run_id
    state["folder"] = folder
    if loaded.blank_required:
        folder.update_invocation(
            ended="stop: blank required workbook rows", blank_required=loaded.blank_required
        )
        raise _Refused(EXIT_BLANK, f"blank required rows: {loaded.blank_required}")
    try:
        frozen = freeze_settings(loaded, folder)
    except BlankRequiredRows as error:
        folder.update_invocation(ended=f"stop: {error}")
        raise _Refused(EXIT_BLANK, str(error)) from None
    except RunFolderError as error:
        raise _Refused(EXIT_RUN_FOLDER, f"run folder: {error}") from None
    settings = frozen.data
    commit, dirty = pb.code_identity()

    def stop(code: int, message: str) -> int:
        folder.update_invocation(ended=f"stop: {message}")
        return finish(code, f"refused: {message}")

    variables_sha256 = _sha256(a["variables"])
    folder.update_invocation(
        launcher={
            "arm": arm,
            "seed": seed,
            "overrides": overrides,
            **({INIT_RULE_KEY: design} if design is not None else {}),
            **({ABLATION_KEYWORD: ablation} if ablation is not None else {}),
            "code_commit": commit,
            "code_dirty": dirty,
            "launcher_version": LAUNCHER_VERSION,
            "plain_base": str(base.folder),
            "plain_base_sha256": base.index_sha256,
            "base_sha256": base.base_sha256,
            "workbook": str(a["workbook"]),
            "workbook_sha256": loaded.workbook_sha256,  # link 13 of the hash chain
            "variables": str(a["variables"]),
            "variables_sha256": variables_sha256,
            "deadline_min": deadline_min,
            "verify_front": a["verify_front"],
            "costing": a["costing"],
            "dry_run": a["dry_run"],
            "agents": agents,
            "live_llm": bool(a["live_llm"]),
            "try_of_record": bool(a["try_of_record"]),
            CARDS_KEY: list(cards) if cards is not None else None,
            SHEET_LIMITS_KEY: sheet_record,  # amendment 121 names the key
            "agent_outcomes": state.get("agents"),
            "outlet_check": outlets,
            "a4_observer": a4 is not None,
            "crash_drill": drill_plan,
            # amendment 22, 22.3, items 9 to 11: as given (None: the code's own default)
            "restart_limit": a["restart_limit"],
            "restart_wait_step_s": a["restart_wait_step_s"],
            "a4_max_calls": a["a4_max_calls"],
            "a4_wall_cap_s": a["a4_wall_cap_s"],
            "command": a["command"],
            "marker": str(marker),
        }
    )

    # 3. the working copy of base.hsc
    work = folder.path / WORK_DIR / run_id
    work.mkdir(parents=True, exist_ok=False)
    copy_path = work / pb.BASE_FILE
    before = _sha256(base.base_path)
    shutil.copyfile(base.base_path, copy_path)
    copied, after = _sha256(copy_path), _sha256(base.base_path)
    if not before == copied == after == base.base_sha256:
        return stop(EXIT_BASE, f"base.hsc changed around its copy ({before}, {copied}, {after})")

    # 4. E2's engine and the science reads
    gate_inputs = base.gate_inputs
    try:
        energy_plan = cost_engine.plan_from_manifest(
            base.manifest,
            product=gate_inputs.product.component,
            components=gate_inputs.component_order,
            molecular_weights=gate_inputs.molecular_weights,
            feeds=base.feed_materials,
            credited_streams=base.credited_stream_ids,
        )
        if a["costing"] in COSTINGS:  # the launcher's own engine: the fold's lines and beds
            engine = a["make_engine"](
                settings, energy_plan, base, bed_variables=bed_variables_of(parsed), echo=echo
            )
        else:  # an engine given (a bench module or a test): its plan as before
            engine = a["make_engine"](settings, energy_plan, base)
        _check_engine(engine)
        reads = science_reads(engine, base)
        unserved = unserved_reads(reads, base.lookup_plan())
        if unserved:  # amendment 166: E1 would stop at the first row with the lookup's error
            raise _Refused(
                EXIT_SETTINGS,
                "the metrics engine reads objects that the plain base's lookup does not "
                f"serve, so E1 would stop at the first row: {', '.join(unserved)}",
            )
    except _Refused as refusal:
        return stop(refusal.code, str(refusal))
    except Exception as error:  # noqa: BLE001 - recorded, then refused
        return stop(EXIT_SETTINGS, f"the metrics engine: {error}")

    # 5. the search folder and the attribution
    identity = e1.search_identity(base.manifest_sha256, parsed, settings)
    state["search_id"] = search_id = identity.search_id
    search_dir = folder.path / "search" / search_id
    search_dir.mkdir(parents=True, exist_ok=True)
    stored = search_dir / "variables.json"
    if stored.exists():
        earlier = json.loads(stored.read_text(encoding="utf-8"))
        if e1.search_identity(base.manifest_sha256, earlier, settings) != identity:
            return stop(EXIT_RUN_FOLDER, f"{stored} is not this search's variables")
    else:
        write_json_atomic(stored, parsed.as_json())
    opts = optimizer_settings(settings)
    # The arm, the seed and the base are pinned to the search folder at first use: the
    # search identity does not hold the arm, and a resume under another arm or base
    # would mix rows (an LHS design also depends on its budget). So is the opt-in after
    # an unresolved backbone: a resume by an engine that takes it or not would take
    # another way after the backbone unnoticed.
    pin = {
        "arm": arm,
        "seed": seed,
        "base_sha256": base.base_sha256,
        "plain_base_sha256": base.index_sha256,
        "lhs_budget": opts.solve_budget if arm == "lhs" else None,
        DENSIFY_KEYWORD: True if arm == "engine" and _takes_opt_in() else None,
        # the ablation switch (amendment 240, 240.5) only where given: a resume must give it
        **({ABLATION_KEYWORD: ablation} if ablation is not None else {}),
    }
    pinned = search_dir / "launcher_search.json"
    if pinned.exists():
        earlier = json.loads(pinned.read_text(encoding="utf-8"))
        if DENSIFY_KEYWORD not in earlier:  # a pin from before the opt-in was pinned
            if arm == "engine":
                return stop(
                    EXIT_RUN_FOLDER,
                    f"{pinned} " + PIN_BEFORE_OPT_IN.format(key=DENSIFY_KEYWORD),
                )
            earlier = {**earlier, DENSIFY_KEYWORD: None}
        if earlier != pin and _same_but_the_switch(earlier, pin):  # amendment 240, 240.5
            return stop(
                EXIT_RUN_FOLDER,
                f"this search folder was run with {_switch_words(earlier)}, not "
                f"{_switch_words(pin)}: give its switch again (the same command), as the pin "
                f"{pinned} holds it",
            )
        if earlier != pin:
            return stop(
                EXIT_RUN_FOLDER,
                f"this search folder was run with {earlier}, not {pin}: use another run folder",
            )
    else:
        write_json_atomic(pinned, pin)
    if hooks is not None and arm == "engine":
        # a resume: the engine reuses the stored e4 and asks A2 no more, so A2's stored
        # choice is read back and judged by the switch for tries of record before HYSYS
        # starts, as a new choice is (review of the launcher, S1)
        try:
            record_data = json.loads((search_dir / "search.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            record_data = None
        stored_e4 = record_data.get("e4") if isinstance(record_data, Mapping) else None
        if isinstance(stored_e4, Mapping):
            source = stored_e4.get("source")
            state.setdefault("agents", {})["A2"] = {
                "stored": True,
                "source": source,
                "rules": dict(stored_e4.get("rules") or {}),
            }
            if a["try_of_record"] and source != "llm":
                return stop(
                    EXIT_NOT_OF_RECORD,
                    f"try of record: A2's stored choice is not from the model (source {source!r}); "
                    "the run is a step",
                )
    base_case_id = f"{base.case_name}-{base.base_sha256[:16]}"
    folder.update_invocation(
        base_case_id=base_case_id,
        search_id=search_id,
        manifest_sha256=identity.manifest_sha256,
        settings_identity_sha256=identity.settings_identity_sha256,
    )
    deadline_at = a["started"] + 60.0 * deadline_min
    deadline_text = (
        dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=deadline_min)
    ).isoformat(timespec="seconds")
    timeout_s = float(settings["optimizer"]["eval_timeout_s"]["value"])
    # E1 checks no wall deadline inside one evaluation: its own limits bound the overrun,
    # with the restart limit and the wait that this run's session takes (amendment 22)
    overrun_min = overrun_s(timeout_s, restart_n, restart_step_s, restart_most_s) / 60.0

    # the engine's named gaps refuse before any HYSYS start (the engine's own check)
    missing = engine.missing_by_objective
    named = [k for k in paper_log.OBJECTIVES if isinstance(missing, Mapping) and missing.get(k)]
    if arm == "engine" and named:
        text = "; ".join(f"{k}: {', '.join(map(str, missing[k]))}" for k in named)
        folder.update_invocation(
            ended=f"error exit: objective_missing: ObjectiveMissing before any solve: {text}"
        )
        return finish(EXIT_ERROR, f"error exit: ObjectiveMissing before any solve: {text}")

    # the light gate's checks
    try:
        protected = (
            tuple(Path(p) for p in a["protected"])
            if a["protected"] is not None
            else default_protected(fork)
        )
        light = LightGate(
            marker,
            protected,
            stream=a["stream"],
            command=a["command"],
            deadline=f"{deadline_text} (one evaluation may overrun it by up to about "
            f"{overrun_min:.0f} min: E1's own limits)",
            echo=echo,
            progress_note=a["progress_note"],
        )
        light.check()
    except _Refused as refusal:
        return stop(refusal.code, str(refusal))
    if a["dry_run"]:
        light.write(run_folder=folder.path, run_id=run_id, arm=arm, seed=seed, dry_run=True)
        echo(f"marker written: {light.marker}")
        if light.close():
            return stop(EXIT_ERROR, "STOP: a protected file changed during the dry run")
        folder.update_invocation(ended="dry run: every check passed; no HYSYS started")
        return finish(EXIT_DONE, "dry run: every check passed; no HYSYS started")

    facts = paper_log.RunFacts(
        seed=seed,
        arm=arm,
        code_commit=commit,
        code_dirty=dirty,
        settings_sha256=settings["sha256"],
        settings_identity_sha256=identity.settings_identity_sha256,
        variables_sha256=variables_sha256,
        base_sha256=base.base_sha256,
        plain_base_sha256=base.index_sha256,
        launcher_version=LAUNCHER_VERSION,
    )
    wall = a["wall"]
    papers: dict[str, paper_log.PaperLedger] = {}

    def paper_ledger() -> paper_log.PaperLedger:
        """Opened once E1 holds the search folder's lock (it may cut a torn last line)."""
        if "paper" not in papers:
            papers["paper"] = paper_log.PaperLedger(
                search_dir, facts, spec.required_slacks or (), wall=wall
            )
        return papers["paper"]

    make_session = a["make_session"] or (
        lambda path: copy_session(
            path,
            base.base_sha256,
            work / "session_log.jsonl",
            on_pid=note_pid,
            watchdog=watch,
            **session_options,
        )
    )
    views: dict[int, Mapping[str, Any]] = {}
    noted_pids: set[int] = set()

    def note_pid(pid: Any) -> None:
        """Each process id of the run's own HYSYS goes into the marker once: the first
        start, G1's restarts after a crash, A4's restarts (the observer's ``on_restart``)."""
        if isinstance(pid, int) and not isinstance(pid, bool) and pid not in noted_pids:
            light.add(hysys_pid=pid)
            noted_pids.add(pid)  # only once the line is written: a failed write is tried again

    def view(row: Mapping[str, Any]) -> Mapping[str, Any]:
        """``engine_view``, once per eval_id (a ledger row never changes)."""
        if not unsized(row):
            return row
        if row["eval_id"] not in views:
            views[row["eval_id"]] = engine_view(row)
        return views[row["eval_id"]]

    module = a["frame_module"] if a["frame_module"] is not None else paper_log.load_frame_module()
    frame_path = a["hv_frame"] if a["hv_frame"] is not None else folder.path / FRAME_FILE
    basis_path = folder.path / SCREENING_BASIS
    based: dict[str, bool] = {}

    def record_base_slacks(row: Mapping[str, Any]) -> None:
        """Amendment 121, change 4: the base row's slack of each entry that judges an
        applied limit of the sheet, into this invocation's launcher record, and one line
        where the base row is past one; the search goes on, whatever happens here (the
        readers' a1_limits-8: an error of the slacks' own reading is caught too)."""
        try:
            updated, lines = sheet_base_slacks(sheet_record, row)
            for line in lines:
                echo(line)
            manifest = folder.read_manifest() or {}
            entry = next(
                (
                    e
                    for e in manifest.get("invocations") or []
                    if isinstance(e, Mapping) and e.get("run_id") == folder.run_id
                ),
                None,
            )
            launcher = entry.get("launcher") if isinstance(entry, Mapping) else None
            if isinstance(launcher, Mapping):
                folder.update_invocation(
                    launcher={**launcher, SHEET_LIMITS_KEY: updated}
                )
        except Exception as error:  # noqa: BLE001 - the search goes on whatever happens here
            echo(
                f"the base row's slack at the sheet's limits could not be recorded: "
                f"{type(error).__name__}: {error}"
            )

    def after_base(row: Mapping[str, Any], *, served: bool = False) -> None:
        """Once per run, at the first base row (paid or served): the screening basis is
        written once, before any stop (review of the launcher, S4); without
        ``--hv-frame`` the frame file is made from this row. A base row served from the
        ledger with no basis in the run folder is a named stop: the engine of this
        process priced no row, so the basis cannot be written now."""
        if based:
            return
        based["done"] = True
        failed = isinstance(row.get("gate"), Mapping) and (
            row["gate"].get("failure_label") == SIZING_FAILED
        )
        def write_basis() -> None:
            from sketch2sim.optim import screening_sizing  # A-S2's (the engine needs it)

            screening_sizing.write_screening_basis(basis_path, engine)

        screening_basis_step(
            costing=a["costing"], basis_path=basis_path, served=served, failed=failed,
            write=write_basis,
        )
        if a["hv_frame"] is None and failed:
            raise BaseUnsized(
                "the base row could not be costed, so no hypervolume frame can be made "
                "from it: ask Haochen"
            )
        if a["hv_frame"] is None and not frame_path.exists() and module is not None:
            try:
                module.write_frame(frame_path, module.fixed_frame(row["metrics"]))
            except ValueError as error:  # hv_frame's FrameError: never patched
                raise BaseUnsized(
                    f"no hypervolume frame from the base row ({error}): ask Haochen"
                ) from None
        if sheet_record is not None and sheet_record.get("applied"):
            record_base_slacks(row)

    def a2_chooser(inner: Callable[..., Any]) -> Callable[..., Any]:
        """A2's chooser, its source kept for the record; with the switch for tries of
        record a fallback ends the run at once (amendment 6, A-S1 item 3)."""

        def chooser(result: Any, chosen_spec: Any) -> Any:
            e4 = inner(result, chosen_spec)
            source = getattr(e4, "source", None)
            state.setdefault("agents", {})["A2"] = {
                "source": source,
                "rules": dict(getattr(e4, "rules", None) or {}),
            }
            if a["try_of_record"] and source != "llm":
                raise NotOfRecord(
                    f"try of record: A2 took its fallback (source {source!r}); the run is a step"
                )
            return e4

        return chooser

    def with_paper(search: Callable[..., Any]) -> Callable[..., Any]:
        def call(evaluate: Callable[[e1.Request], Any], rows: Callable[[], Any], **kwargs: Any) -> Any:
            def seen() -> list[Mapping[str, Any]]:
                return [view(r) for r in rows()]

            def timed(request: e1.Request) -> Any:
                if wall() >= deadline_at:
                    raise DeadlineReached(
                        f"the wall deadline of {deadline_min} min is reached"
                    )
                t0 = wall()
                result = evaluate(request)
                row = view(result.row)
                if not result.served:
                    for pid in g1_restart_pids(result.row):
                        note_pid(pid)
                    paper_ledger().record(row, seen(), wall_s=wall() - t0)
                if request.origin == "base":
                    after_base(row, served=bool(result.served))
                failed, total = unsized_share(seen())
                if total >= SIZING_STOP_MIN_ROWS and failed > SIZING_STOP_SHARE * total:
                    raise TooManyUnsized(
                        f"{failed} of {total} search rows could not be costed (more "
                        "than one in ten): ask Haochen"
                    )
                return result if row is result.row else dataclasses.replace(result, row=row)

            return search(timed, seen, **kwargs)

        return call

    def build(session: Any) -> e1.Evaluator:
        return e1.Evaluator(
            session=session,
            lookup=a["make_lookup"](session, base),
            base_case_path=copy_path,
            search_folder=search_dir,
            variables=parsed,
            inputs=gate_inputs,
            settings=settings,
            run_id=run_id,
            base_case_id=base_case_id,
            manifest_sha256=base.manifest_sha256,
            search_settings=base.search_settings(),
            reporting_settings=base.reporting_settings(),
            bed_areas_m2=areas,
            bed_void_fractions=voids,
            reference_flows_kgmole_h=flows,
            raw_reads=reads,
            utilities={s.key: s.utility for s in energy_plan.energy_streams},
            metrics_engine=engine,
            ladder=recovery.Ladder(hysys_gone=lambda: session.app is None, clock=a["clock"]),
            clock=a["clock"],
            sleep=a["sleep"],
        )

    sessions: list[Any] = []

    def start(guard: monitor.Guard) -> Any:
        session = make_session(copy_path)
        sessions.append(session)  # each one is asked at the end whether its HYSYS ended
        guard.register(session=session)
        session.start()
        note_pid(getattr(session, "own_pid", None))
        return session

    def observe(session: Any, evaluator: Any) -> dict[str, Any]:
        """A4's observer for ``guarded_search`` (A-S3's request 1), or nothing: without
        ``--agents on`` and ``--crash-drill-after`` no observer is made at all. With the
        agents off, A4 is not asked (each trigger is logged) and the drill still runs."""
        if a4 is None:
            return {}
        observer = a4.make_observer(
            session=session,
            evaluator=evaluator,
            events_path=search_dir / a4.events_file,
            decide=a4.make_decider(ctx) if hooks is not None else None,
            view=view,
            drill=a4.make_drill(drill_after) if drill_after is not None else None,
            on_restart=note_pid,
            stop_on_fallback=bool(a["try_of_record"]),
            variables=parsed,
            solve_budget=opts.solve_budget,
            **({"settings": a4_settings} if a4_settings is not None else {}),
        )
        return {"observer": observer}

    def a3_step(code: int, message: str | None) -> tuple[int, str | None]:
        """A3 after F1, with no HYSYS running. A stored ``a3_tradeoff.json`` is read back
        and judged by the switch for tries of record as a new answer is (review of the
        launcher, S1); A3's own refusal of its inputs is recorded as not run; any other
        error is recorded, and in a try of record it ends the try as a step (S3)."""
        stored = search_dir / "a3_tradeoff.json"
        record: dict[str, Any]
        if stored.exists():
            try:
                kept = json.loads(stored.read_text(encoding="utf-8"))
            except (OSError, ValueError) as error:
                kept = {"error": f"unreadable: {type(error).__name__}: {error}"}
            record = {
                "stored": True,
                "source": kept.get("source") if isinstance(kept, Mapping) else None,
                "call_id": kept.get("call_id") if isinstance(kept, Mapping) else None,
                "fallback_reason": kept.get("fallback_reason") if isinstance(kept, Mapping) else None,
            }
        else:
            try:
                a3 = hooks.write_tradeoff(search_dir, e1.Ledger(search_dir).rows, base_case_id, ctx)
            except getattr(hooks, "a3_input_error", ValueError) as error:  # A3's own refusal
                state.setdefault("agents", {})["A3"] = {"not_run": str(error)}
                return code, message
            except Exception as error:  # noqa: BLE001 - recorded, never an error exit
                record = {"source": None, "error": f"{type(error).__name__}: {error}"}
            else:
                record = _outcome_record(a3)
        state.setdefault("agents", {})["A3"] = record
        if a["try_of_record"] and record.get("source") != "llm":
            why = (
                f"A3 failed ({record['error']})"
                if record.get("error")
                else f"A3 took its fallback ({record.get('fallback_reason')}"
                + ("; stored" if record.get("stored") else "")
                + ")"
            )
            message = f"stop: try of record: {why}; the run is a step"
            folder.update_invocation(ended=message)
            return EXIT_NOT_OF_RECORD, message
        return code, message

    # 6-7. the guard, the session, E1 and the search
    table = a["processes"]
    if table is None and a["make_session"] is None:  # the real run: machine A's table
        from sketch2sim.optim.hysys.processes import WindowsProcessTable

        table = WindowsProcessTable()
    before_start: frozenset[int] | None = None
    if table is not None:  # the census before the run's first start (review, B1)
        from sketch2sim.optim.hysys.processes import census

        try:
            first = census(table)
            if first.error is None:
                before_start = frozenset(first.running | first.unreadable)
        except Exception:  # noqa: BLE001 - then only the sessions' own ids are checked
            before_start = None
    light.write(run_folder=folder.path, run_id=run_id, arm=arm, seed=seed)
    a4_stop: tuple[type, ...] = (a4.stop_type,) if a4 is not None else ()
    code, message = EXIT_DONE, None
    watch = a["watchdog"] or Watchdog(work / WATCHDOG_FILE)
    f1_ran, f1_error, outcome = False, None, None
    behind: list[Any] = []
    changed: list[str] = []
    try:
        watch.arm(60.0 * (deadline_min + overrun_min + WATCH_TAIL_MIN))  # A-S3's point 1
        try:
            with monitor.error_exit(folder) as guard:
                session = start(guard)
                evaluator = build(session)
                guard.register(evaluator=evaluator)
                paper_ledger()  # E1 holds the folder's lock now
                if evaluator.search_identity != identity:
                    raise e1.EvaluatorError("E1 verified a different search identity")
                # A4's observer wraps E1's evaluate inside guarded_search; the paper's
                # wrapper (with_paper) stays outside it
                observed = observe(session, evaluator)
                if arm == "engine":
                    chooser_kwargs: dict[str, Any] = {}
                    if hooks is not None:  # A2 through A-S3's e4_chooser
                        chooser_kwargs["e4_chooser"] = a2_chooser(hooks.make_e4_chooser(ctx))
                    if pin[DENSIFY_KEYWORD]:  # always where the engine takes it (ruling 21:21)
                        chooser_kwargs[DENSIFY_KEYWORD] = True
                        state[DENSIFY_KEYWORD] = True
                    if ablation is not None:  # amendment 240, 240.5: only where given
                        chooser_kwargs[ABLATION_KEYWORD] = ablation
                    result = monitor.guarded_search(
                        guard,
                        evaluator,
                        with_paper(engine_search),
                        **observed,
                        base_case_id=base_case_id,
                        spec=spec,
                        settings=opts,
                        record=SearchRecord(search_dir),
                        search_id=search_id,
                        search_identity=identity,
                        settings_sha256=settings["sha256"],
                        missing=engine.missing_by_objective,
                        **chooser_kwargs,
                    )
                    state["stop_rule"] = result.stop_rule
                    # each backbone run's report with n and model_steps, into search.json (the
                    # ruling of 3 Dec, 02:51) and for the use beside limits (R41); written
                    # before F1 and F2, whose records read search.json after it. A search that
                    # has stopped is not entered again (the same command for F1, F2 or A3):
                    # the engine returns no event, so the stored runs stay as written (A-S1's
                    # review of 3 Dec, point 1)
                    if getattr(result, "entered", True):
                        state["backbone_runs"] = backbone_runs(getattr(result, "events", None))
                        SearchRecord(search_dir).set(BACKBONE_RUNS_KEY, state["backbone_runs"])
                    else:
                        stored = _search_record(search_dir).get(BACKBONE_RUNS_KEY)
                        state["backbone_runs"] = list(stored) if isinstance(stored, list) else []
                else:
                    state["stop_rule"] = monitor.guarded_search(
                        guard,
                        evaluator,
                        with_paper(baseline_search),
                        **observed,
                        kind=arm,
                        spec=spec,
                        base_request=evaluator.base_request(),
                        budget=opts.solve_budget,
                        seed=seed,
                    )
        except DeadlineReached as reached:
            code, message = EXIT_DEADLINE, f"deadline: {reached} (resumable: run the same command)"
            folder.update_invocation(ended=f"stop: wall deadline reached ({deadline_min} min); resumable")
        except AskHaochen as stopped:
            code, message = EXIT_ASK, f"stop: {stopped}"
            folder.update_invocation(ended=f"stop: {stopped}")
        except NotOfRecord as stopped:
            code, message = EXIT_NOT_OF_RECORD, f"stop: {stopped}"
            folder.update_invocation(ended=f"stop: {stopped}")
        except a4_stop as stopped:  # A4's stop (A-S3's request 2); () catches nothing
            reason = getattr(stopped, "reason", None) or str(stopped)
            code, message = EXIT_A4_STOP, f"stop: A4: {reason}; resumable"
            folder.update_invocation(ended=message)
        except monitor.ErrorExit as error:
            code, message = EXIT_ERROR, f"error exit: {error.kind}: {error.message}"
        # 9. F1 for the engine arm, with or without a cold verification (the last HYSYS): for a
        # base made by the chain the chain module's copy of F1 (its report follows, below), for
        # a bench base F1 and F2 as the bench module handed them over (amendment 28, 28.2,
        # item 2); the launcher imports neither module of the bench report
        if code == EXIT_DONE and arm == "engine":
            finish_nominal_search = (
                finish_chain_search if base.handover is not None else a["finish_bench"]
            )
            f1_ran = True
            try:
                if a["verify_front"] and wall() >= deadline_at:
                    # no second HYSYS after the deadline: rerun with --verify-front
                    code = EXIT_DEADLINE
                    message = (
                        "deadline: the cold verification was not started (the wall "
                        "deadline is reached; rerun the same command)"
                    )
                    folder.update_invocation(
                        ended="stop: wall deadline reached before the cold verification; resumable"
                    )
                elif a["verify_front"]:
                    # F1's own limit, counted from its start (review of the launcher, S2),
                    # with one evaluation's overrun at the run's restart limit and wait
                    watch.arm(60.0 * (WATCH_F1_MIN + overrun_min), "F1's cold verification")
                    with monitor.error_exit(folder) as guard:
                        checker = build(start(guard))
                        guard.register(evaluator=checker)
                        try:
                            outcome = finish_nominal_search(
                                search_dir, run_id=run_id, evaluator=checker,
                                bench_report=base.handover is None,
                            )
                            _require_outcome(outcome)
                        except (ValueError, OSError, RunFolderError) as error:
                            f1_error = error  # not a HYSYS error: the guard ends normally
                else:
                    # a base made by the chain takes the chain report, never the bench
                    # report, whose modules register the bench costing (D3)
                    outcome = finish_nominal_search(
                        search_dir, run_id=run_id, bench_report=base.handover is None
                    )
                    _require_outcome(outcome)
            except monitor.ErrorExit as error:
                code, message = EXIT_ERROR, f"error exit in F1: {error.kind}: {error.message}"
            except (ValueError, OSError, RunFolderError) as error:
                f1_error = error
    finally:
        # the last HYSYS session has ended: the census, then the gate, then the watchdog
        # (review of the launcher, B1, S2 and N2), before F2's report and A3, which use no
        # HYSYS and so hold no slot
        try:
            behind = left_behind(table, before_start, sessions)
            changed = light.close(left_behind=behind)
        finally:
            watch.cancel()
    if behind:
        code = EXIT_ERROR
        message = (
            f"error exit: a HYSYS of this run is left behind ({behind}); the marker stays: "
            "end that HYSYS in the Task Manager, then remove the marker"
        )
        folder.update_invocation(ended=message)
    if changed:
        code, message = EXIT_ERROR, f"STOP: protected file hash changed: {changed}"
        folder.update_invocation(ended=message)  # the run's own record says why it stopped
    if f1_ran and not changed and not behind:
        chain_report = chain_error = None
        if (
            outcome is not None
            and outcome.report is None
            and outcome.delivery is not None
            and base.handover is not None
        ):  # F2 on a base made by the chain, without the two hand-written files
            try:
                chain_report = write_chain_report(
                    search_dir,
                    outcome.verification,
                    outcome.delivery,
                    settings=settings,
                    variables=json.loads(
                        (search_dir / "variables.json").read_text(encoding="utf-8")
                    ),
                    basis=chain_basis(base),
                )
                outcome = dataclasses.replace(outcome, report=chain_report)
            except Exception as error:  # noqa: BLE001 - named in the JSON line (review, S3)
                chain_error = f"{type(error).__name__}: {error}"
        if outcome is not None:
            state["front"] = {
                "verification": outcome.verification.status,
                "verified_points": len(outcome.verification.front),
                "finished": outcome.finished,
                "notes": list(outcome.source_notes),
                "counts": _front_counts(outcome),
            }
            if chain_report is not None or chain_error is not None:
                state["front"]["report"] = (
                    "chain" if chain_report is not None else f"chain report failed: {chain_error}"
                )
        # an error exit of F1's guard (say, its Evaluator could not be closed) stands over
        # F1's own failure: exit 5 and the ended that the guard wrote stay (the advising
        # session's ruling on F1's stop at the restart limit, 5 Dec)
        if f1_error is not None and code != EXIT_ERROR:
            state["front"] = {"verification": None, "error": str(f1_error)}
            code = EXIT_F1
            message = f"the search is stored; F1/F2 did not finish: {f1_error}"
            folder.update_invocation(ended=f"stop: F1/F2 failed: {f1_error}")
        # A3 after F1, once per search folder (also when the same command runs again
        # on a finished folder that holds no A3 record), with no HYSYS running
        if hooks is not None and outcome is not None and code == EXIT_DONE:
            code, message = a3_step(code, message)
    if changed:
        audit = {"ran": False, "note": "not run: a protected file changed (STOP)"}
    elif behind:
        audit = {"ran": False, "note": "not run: a HYSYS of this run is left behind"}
    else:  # HYSYS has ended and the marker is gone: the audit of this run folder
        audit = (a["audit"] or (lambda path: run_audit(path, output=work / "audit_output.txt")))(
            folder.path
        )
    folder.update_invocation(audit=audit)
    state["audit"] = audit

    # the paper records, for every arm and every exit
    rows = [view(r) for r in e1.Ledger(search_dir).rows]
    state["rows"] = sum(1 for r in rows if r.get("origin") in e1.SEARCH_ORIGINS)
    paper = paper_ledger()
    paper.reconcile(rows)
    lines = paper.ordered(rows)
    hv_note = None
    try:
        drawn = paper_log.hv_curve(search_dir, lines, frame_path, module)
    except Exception as error:  # noqa: BLE001 - FrameError and the like: recorded, never patched
        drawn, hv_note = None, f"hv_frame refused: {error}"
    curve, frame_sha256 = drawn if drawn is not None else (None, None)
    if drawn is None and hv_note is None:
        hv_note = (
            "no hv_frame module on this branch"
            if module is None
            else f"no frame file at {frame_path}"
        )
    search_lines = [x for x in lines if x.get("eval_index") is not None]
    feasible = sum(1 for x in search_lines if x["feasible"] and x["converged"])
    unsized_rows = sum(1 for x in search_lines if x["failure_class"] == SIZING_FAILED)
    state[DENSIFY_RECORD_KEY] = _search_record(search_dir).get(DENSIFY_RECORD_KEY)
    summary = {
        "arm": arm,
        "seed": seed,
        "run_id": run_id,
        "search_id": search_id,
        "budget": opts.solve_budget,
        "rows": state["rows"],
        "checks": sum(1 for r in rows if r.get("origin") in e1.CHECK_ORIGINS),
        "stop_rule": state["stop_rule"],
        "wall_s": wall() - a["started"],
        "restarts": sum(x["restarts"] for x in lines),
        "feasible": feasible,
        "feasible_share": (feasible / len(search_lines)) if search_lines else None,
        "sizing_failed": unsized_rows,
        "sizing_failed_share": (unsized_rows / len(search_lines)) if search_lines else None,
        "energy_bound": e1.energy_bound_record(rows, base_case_id),  # amendment 47
        "final_hv": curve[-1][1] if curve else None,
        "front_size": paper_log.front_size(lines),
        "front": state.get("front"),
        DENSIFY_KEYWORD: state.get(DENSIFY_KEYWORD),
        DENSIFY_RECORD_KEY: state[DENSIFY_RECORD_KEY],
        "objective_labels": dict(paper_log.OBJECTIVE_LABELS),
        "overrides": state.get("overrides"),
        "costing": a["costing"],
        "engine_version": engine.version,
        "engine_configuration_sha256": getattr(engine, "configuration_sha256", None),
        "hv_frame": str(frame_path) if frame_path.is_file() else None,
        "hv_frame_written_by_this_run_folder": a["hv_frame"] is None,
        "hv_frame_sha256": frame_sha256,
        "hv_frame_file_sha256": paper_log.sha256_of(frame_path),
        "screening_basis_sha256": paper_log.sha256_of(basis_path),
        "hv_note": hv_note,
        "audit": state.get("audit"),
        "exit": code,
        "launcher_version": LAUNCHER_VERSION,
        "code_commit": commit,
        "code_dirty": dirty,
    }
    if ablation is not None:  # amendment 240, 240.5: only where given
        summary[ABLATION_KEYWORD] = ablation
    if hooks is not None:  # the counts of every agent call (B-S2's summarize)
        try:
            counts = hooks.summarize(run_folder / AGENTS_DIR)
            write_json_atomic(run_folder / AGENTS_DIR / SUMMARY_FILE, counts)
        except Exception as error:  # noqa: BLE001 - recorded; the exit code stays (review, S3)
            counts = {"error": f"{type(error).__name__}: {error}"}
        summary["agents"] = {"outcomes": state.get("agents"), "summary": counts}
    if cards is not None:  # the retrievals per agent and by mode, for the paper (section 11)
        summary[paper_log.HANDBOOK_KEY] = {
            CARDS_KEY: list(cards),
            **paper_log.handbook_counts(run_folder / AGENTS_DIR / paper_log.HANDBOOK_LOG),
        }
    summary["crash_drill"] = drill_plan
    summary["light_gate"] = {  # for the check command's item 7
        "marker": str(light.marker),
        "marker_removed": not light.marker.exists(),
        "protected_before": dict(light.before),
        "changed": list(changed),
    }
    if a4 is not None:  # the counts of a4_summary.json (A-S3's request 5)
        summary["a4"] = a4_counts(search_dir, a4.summary_file)
    # R41: each use beside its limit; A4's caps are the run's flags or monitor's defaults
    caps_from = a4_settings
    if caps_from is None and a4 is not None and getattr(monitor, "A4Settings", None) is not None:
        caps_from = monitor.A4Settings()
    summary[paper_log.USE_KEY] = use_beside_limits(
        rows=rows,
        budget=opts.solve_budget,
        wall_s=summary["wall_s"],
        deadline_min=deadline_min,
        session_events=session_log_events(work / "session_log.jsonl"),
        restart_limit=restart_n,
        a4=summary.get("a4"),
        a4_caps=None
        if caps_from is None
        else {
            "max_calls": caps_from.max_calls,
            "a4_wall_cap_s": caps_from.a4_wall_cap_s,
            "max_restarts_by_a4": getattr(caps_from, "max_restarts_by_a4", None),
        },
        backbone_runs=state.get("backbone_runs"),
        calls_per_run=getattr(opts, "backbone_evals_per_run", None),
    )
    paper_log.write_summary(search_dir, summary)
    if code == EXIT_DONE:
        folder.update_invocation(ended=f"done: {arm} search, stop {state['stop_rule']}")
    return finish(code, message)


# -- the command line ----------------------------------------------------------------------


def command_parser(prog: str = "python -m sketch2sim.optim.run_search") -> argparse.ArgumentParser:
    """The launcher's command line as :func:`main` reads it (``prog`` as in :func:`main`). A
    bench module reads its command with it before it calls :func:`main` (the bench
    launcher, :data:`BENCH_MODULE`, for the names it refuses)."""
    parser = argparse.ArgumentParser(
        prog=prog,
        description="Run one search from a plain base folder (sprint brief A-S1).",
    )
    parser.add_argument("--base", type=Path, required=True, help="the plain base folder")
    parser.add_argument(
        "--variables", type=Path, help="required with --agents off; with --agents on A1 proposes"
    )
    parser.add_argument("--workbook", type=Path, required=True)
    parser.add_argument("--run-folder", type=Path, required=True, help="runs/<name>")
    parser.add_argument("--arm", choices=ARMS, required=True)
    parser.add_argument(
        "--costing",
        choices=COSTINGS,
        default="screening",
        help="CapEx: A-S2's screening estimate (the only one; a bench run with the strict "
        "engine goes through " + BENCH_MODULE + ")",
    )
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--deadline-min", type=float, required=True)
    parser.add_argument("--verify-front", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument(
        "--solve-budget", type=int, help="override optimizer.solve_budget (recorded)"
    )
    parser.add_argument(
        "--optimizer",
        action="append",
        metavar="KEY=VALUE",
        help="override one optimizer setting (morris_r=4, stopping.hv_window=20 ...), "
        "inside the workbook row's range, recorded like --seed; repeatable",
    )
    parser.add_argument(
        "--morris-r", type=int, help="the same as --optimizer morris_r=N"
    )
    parser.add_argument(
        "--backbone-evals",
        type=int,
        help="the same as --optimizer backbone_evals_per_run=N",
    )
    parser.add_argument("--protected", type=Path, action="append")
    parser.add_argument("--marker", type=Path)
    parser.add_argument("--hv-frame", type=Path)
    parser.add_argument("--progress-note", type=Path)
    parser.add_argument("--stream", default="A-S1")
    parser.add_argument(
        "--fork-root", type=Path, help="FORK (default: the main checkout of this code)"
    )
    parser.add_argument("--agents", choices=("off", "on"), default="off")
    parser.add_argument("--live-llm", action="store_true")
    parser.add_argument(
        "--cards",
        metavar="AGENTS",
        help="the agents that get the handbook's cards, a comma-separated list: here only "
        "a1 (left out: no agent); needs --agents on and --live-llm",
    )
    parser.add_argument(
        "--reactions",
        type=Path,
        metavar="PATH",
        help="the user sheet's reactions.json: each temperature limit at a reactor unit is "
        "judged at its beds' outlets (one entry per bed); on a base made by the chain its "
        "SHA-256 must be the hand-over note's",
    )
    parser.add_argument(
        "--try-of-record",
        action="store_true",
        help="end the run at once when A1, A2 or A3 takes its fallback (or A4 at the "
        "drill's crash trigger): no HYSYS time on a run that cannot count",
    )
    parser.add_argument(
        "--crash-drill-after",
        type=_drill_row,
        metavar="K|init2",
        help="end the run's own HYSYS once, after search row K, or with init2 after the "
        "initial design's first row (worked out once the variables are known: 2 + morris_r x "
        "(searched + 1)); a development case only, never a test; also with --agents off: the "
        "crash-only smoke",
    )
    parser.add_argument(
        "--ablation",
        action="append",
        choices=ABLATIONS,
        help="remove one phase of the engine arm for an experiment, once per run and never "
        "with --try-of-record: no_backbone skips phase 2, no_initial_design skips phase 1 "
        "(amendment 240); give the same switch to the dry run and every resume",
    )
    parser.add_argument(
        "--restart-limit",
        type=int,
        metavar="N",
        help="HYSYS restarts in a row before the session stops (the session's own default "
        "when absent; amendment 22, 22.3, item 9)",
    )
    parser.add_argument(
        "--restart-wait-step-s",
        type=float,
        metavar="S",
        help="the wait before each restart after the first in a row: S times (n - 1) s, "
        "at most the session's longest wait",
    )
    parser.add_argument(
        "--a4-max-calls", type=int, metavar="N", help="A4's calls per run (with A4's observer)"
    )
    parser.add_argument(
        "--a4-wall-cap-s", type=float, metavar="S", help="A4's time per run, s (with A4's observer)"
    )
    return parser


def _drill_row(text: str) -> int | str:
    """``--crash-drill-after`` on the command line: a whole number as a number, any other text
    as given, so that the launcher's own check takes the word ``init2`` and refuses the rest
    with exit 2 (amendment 146)."""
    try:
        return int(text)
    except ValueError:
        return text


def main(
    argv: Sequence[str] | None = None,
    *,
    make_engine: Callable[[Mapping[str, Any], Any, pb.PlainBase], Any] | None = None,
    finish_bench: Callable[..., Any] | None = None,
    prog: str = "python -m sketch2sim.optim.run_search",
) -> int:
    """The command line. ``make_engine``: the engine of a bench module that runs the
    launcher with an engine of its own (the bench launcher, :data:`BENCH_MODULE`; the run's
    costing is then recorded as ``injected``); None: the chain's screening engine.
    ``finish_bench``: F1 and F2 of a bench base, which the bench module hands over (``run``);
    None: a bench base is refused.
    ``prog``: the command as it was started, recorded in the run manifest (a bench
    module names itself, so that its command runs again as it ran)."""
    args = command_parser(prog).parse_args(argv)
    optimizer: dict[str, str] = {}
    for item in args.optimizer or ():
        key, sep, value = item.partition("=")
        if not sep or not key.strip() or key.strip() in optimizer:
            print(f"refused: --optimizer is KEY=VALUE, once per key, not {item!r}")
            return EXIT_SETTINGS
        optimizer[key.strip()] = value.strip()
    for key, value in (
        ("morris_r", args.morris_r),
        ("backbone_evals_per_run", args.backbone_evals),
    ):
        if value is not None:
            if key in optimizer:
                print(f"refused: {key} given twice (an alias and --optimizer)")
                return EXIT_SETTINGS
            optimizer[key] = str(value)
    if args.ablation is not None and len(args.ablation) > 1:  # amendment 240: one per run
        print(f"refused: --ablation is given once per run, not {', '.join(args.ablation)}")
        return EXIT_SETTINGS
    return run(
        base=args.base,
        variables=args.variables,
        workbook=args.workbook,
        run_folder=args.run_folder,
        arm=args.arm,
        seed=args.seed,
        deadline_min=args.deadline_min,
        verify_front=args.verify_front,
        dry_run=args.dry_run,
        solve_budget=args.solve_budget,
        optimizer=optimizer,
        costing="injected" if make_engine is not None else args.costing,
        make_engine=make_engine,
        finish_bench=finish_bench,
        protected=args.protected,
        marker=args.marker,
        hv_frame=args.hv_frame,
        progress_note=args.progress_note,
        fork=args.fork_root,
        stream=args.stream,
        agents=args.agents == "on",
        live_llm=args.live_llm,
        try_of_record=args.try_of_record,
        cards=args.cards,
        reactions=args.reactions,
        crash_drill_after=args.crash_drill_after,
        ablation=args.ablation[0] if args.ablation else None,
        restart_limit=args.restart_limit,
        restart_wait_step_s=args.restart_wait_step_s,
        a4_max_calls=args.a4_max_calls,
        a4_wall_cap_s=args.a4_wall_cap_s,
        command=" ".join([prog, *(argv or sys.argv[1:])]),
    )


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
