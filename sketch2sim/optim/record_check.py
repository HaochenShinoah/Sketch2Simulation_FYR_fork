"""The check command of a run of record (amendment 6, "The definition of done", item 11;
sprint stream A-S1, step 7, part 3).

``python -m sketch2sim.optim.record_check <search run folder> [--chain-run DIR]
[--fork-root FORK] [--prompt-audit-read N:SHA256]``

reads one launcher run folder and prints one line per item 1 to 8 of the definition of
done: PASS, FAIL with its reasons under it, or, for item 1 only, TAG PENDING while the
tag ``sprint-freeze`` does not exist (that line does not fail then). It checks the call id
links of item 2 (the records of A1, A2 and A3 and A4's decision at the crash trigger, each
to an accepted live try of ``agents/llm_calls.jsonl`` with the pinned model) and writes
``record_check.json`` into the run folder, with the SHA-256 of
``agents/llm_calls.jsonl`` (both go into the results index). Exit 0 when every item
passes (a pending tag included), 1 when an item fails, 2 when the folder cannot be read as
a launcher run folder or the other streams' modules are not on this tree.

It only reads files and asks git about the commit: it starts no HYSYS and calls no model.
The other streams' code comes through :class:`Seams` (B-S2's ``summarize``,
``configured_model``, ``AGENT_PIN`` and A3's ``recheck``; A-S3's ``check_a4``), imported
by :func:`default_seams` when the command runs, so that the tests use stand-ins.

The run of record's command (item 1) is fixed by the definition of done, as amendment
10, item 4, and the amendments after it change it: arm engine, ``--agents on --live-llm
--try-of-record --crash-drill-after init2`` (the plan's ``crash_drill.given`` reads
:data:`RECORD_DRILL`; 146.2, item 2, and 150.4, item 3),
seed 1, the search profile that the run's own workbook gives (no override but the run
folder, the seed and the profile's fixed flags at their values, :data:`PROFILE_FLAGS`, and
no other setting whose provenance is the launcher's), a wall deadline of
:data:`RECORD_DEADLINE_MIN` (amendments 100, 177 and 179); and, for item 7's re-solves of the front, ``--verify-front``. The one setting
that the launcher sets itself is ``optimizer.sobol_factor`` by its initial design rule
(:func:`initial_design_factor`, amendments 77 and 152): item 1 accepts exactly the rule's value for
the run's count of searched variables and the workbook's value, and no other. A resume is
the same command: item 1 compares the launcher's records of every invocation, A4's caps
and the restart limits included (amendment 84, 84.4, item 5).

Then it follows the hash chain (STRUCTURE.md, 3.3; brief A-S1, intake, task 4) from the
search back to the drawing, one line per link: links 10, 8 and 7 (the base folder the
search ran on, its files, the accepted case, made by the chain and not a bench base),
links 1 to 6, 12 and 13 (the drawing, the user sheet, the fork record (where stage d0
folded a drawn reflux return, the fold worked out again by this module's own code:
amendment 20, 20.2.2, point 10), the basis block,
D0's case, the write log, the chain run's call log and pin, the search's workbook), the run
ids of the stage results against ``status.jsonl``, link 2 against the record (the table of
the custodian's inputs in ``FREEZE.md`` at the run's commit, the only part of that file it
reads), the input paths (the chain's and the search's own) against the bench list and the
workbook's rows, the chain run as a
run of record (both commits on the first-parent history of ``origin/sprint/dec7``, else
"not a commit of sprint/dec7"), and the two audits; then the lines of point 6. The bench
list, the folder rule and the audit's file names are read from ``STRUCTURE.md`` as it
stands at the chain run's commit. ``--chain-run`` is the chain run folder; by default the
parent of the base folder that the search ran on. Every git question goes through one
callable, which the tests replace.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import math
import re
import subprocess
import sys
import tempfile
from collections import Counter
from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timezone
from fractions import Fraction
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Any

from sketch2sim.optim import paper_log
from sketch2sim.optim.engine.config import KEEP_DEFAULT
from sketch2sim.optim.engine.loop import STOP_BUDGET, STOP_COLLAPSE, STOP_PLATEAU
from sketch2sim.optim.evaluator import SEARCH_ORIGINS
from sketch2sim.optim.pareto_verification import _MIN_PAIRS as F1_MIN_PAIRS
from sketch2sim.optim.pareto_verification import UNCLAIMED_RECORD, UNSAVED_RECORD
from sketch2sim.optim.run_folder import write_json_atomic

__all__ = [
    "FORMAT",
    "INIT_RULE_KEY",
    "INIT_RULE_PROVENANCE",
    "OUTPUT",
    "RecordCheckError",
    "Seams",
    "check",
    "default_seams",
    "initial_design_factor",
    "initial_design_floor",
    "initial_design_rows_needed",
    "main",
    "prompt_audit_read_value",
    "write",
]

FORMAT = "a-s1-record-check-1"
DENSIFY_RECORD_KEY = "densify_after_unresolved_backbone"
"""The key of ``search.json`` that A-S3's engine writes when its Bayesian phase follows a
backbone whose only incomplete runs ended on ``numerical_identity_unresolved`` (eb53977's
``loop.DENSIFY_AFTER_UNRESOLVED``; named here, as an engine without it is not imported)."""
BACKBONE_RUNS_KEY = "backbone_runs"
"""The key of ``search.json`` that the launcher writes when an engine search returns (the
advising session's ruling of 3 Dec 2026, 02:51; ``run_search.BACKBONE_RUNS_KEY``, named here as
the densify record's key is): each backbone run's report with ``n`` and ``model_steps``."""
OUTPUT = "record_check.json"
FREEZE_TAG = "sprint-freeze"

# the run of record (amendment 6, "The definition of done", item 1)
RECORD_ARM = "engine"
RECORD_SEED = 1
RECORD_DEADLINE_MIN = 1190.0
"""The run of record's wall deadline (rule 24; provisional, by Haochen's rule of 177.1, item 2,
as amendment 179, 179.8, item 5, rules it, in place of the 785 of amendment 177 and the 730 of
amendment 100): at least three times T = 396.5 min, the search's time up to F1's start, rounded
up to 5. T is the longer of the two whole-case searches from ced449f, machine B's (354.5 min
measured), with A2's and A4's own calls taken out and their caps with the waits put in (1260 s
and 1360 s); the rest stays as measured (A-S1's note, its section "178.6, item 2"). A limit,
not a plan: a run ends when its work is done. It stands until the stop time's amendment names
it (179.8, item 7)."""
RECORD_CARDS: tuple[list[str] | None, ...] = (None, ["a1"])
"""The launcher record's values of ``cards`` that item 1 accepts in a run of record (the
readers' l_launch-2; amendment 137, 137.6, item 6, in place of 133.3, item 2): null, A1's cards
off, and ``["a1"]``, A1's cards on, as the advising session proposes. The two values become final
with the stop time's amendment, on Haochen's word where the profile's fixed lines change. Item 1
fails any other value and prints the run's value; the tuple ``same`` keeps a resume on one
value. An older launcher record without the key reads as null, which is meant."""
RECORD_DRILL = "init2"
"""What the launcher's plan records as ``crash_drill.given`` when the command carries
``--crash-drill-after init2``, the word that the definition of done asks of a run of record
(amendment 146, 146.2, item 2): the drill's crash falls on the initial design's second row.
Item 1 fails a plan that was given a number, and one made by a launcher before the word, which
records no ``given`` (amendment 150, 150.4, item 3). The launcher's own name for the word is
``run_search.DRILL_INIT2``; a test holds the two equal."""
OWN_OVERRIDES = ("launcher:--run-folder", "launcher:--seed")
"""The launcher's two overrides of every run; any other means that the search did not run
with the profile of its own workbook as it stands (but the initial design rule's, below, and
the profile's fixed flags at their values, :data:`PROFILE_FLAGS`)."""
PROFILE_FLAGS: dict[str, tuple[str, int]] = {
    "optimizer.solve_budget": ("launcher:--solve-budget", 220),
    "optimizer.morris_r": ("launcher:--optimizer morris_r", 4),
    "optimizer.backbone_evals_per_run": ("launcher:--optimizer backbone_evals_per_run", 24),
    "optimizer.stopping.hv_window": ("launcher:--optimizer stopping.hv_window", 1000),
    # one evaluation's time limit, given as --optimizer eval_timeout_s=120 (amendment 100;
    # rule 24): about 3.6 times the slowest solve, 33.2 s, measured on the bench search of
    # 4 Dec (a recovery solve), in place of the workbook's placeholder of 60 s
    "optimizer.eval_timeout_s": ("launcher:--optimizer eval_timeout_s", 120),
}
"""The profile's fixed flags of the run of record (the advising session's message of 4 Dec,
13:22, item 1; amendments 98 and 100; the profile of amendment 96): each setting's path, the
launcher's provenance of its flag, and the one value that the flag may give. A flag of this
table at its value is no override beyond the profile, in the launcher's record and in
``settings_resolved.json``; any other flag, and a flag of this table at any other value or on
any other path, fails item 1 as before. The table does not require the flags: a run without
one runs its workbook's value."""

# the launcher's initial design rule (proposal (A) of A-S1's note; amendment 77). Defined here,
# beside the run of record's other definitions, so that the launcher and this check use one
# function, and this check imports no launcher (a tree may lack the launcher's cost engine).
INIT_RULE_KEY = "initial_design"
"""The key of the launcher's record of each invocation (``run_manifest.json``) that holds the
rule's ``searched``, ``start``, ``value``, ``by``, ``stored``, ``pairs_needed`` and
``pairs_floor``."""
INIT_RULE_PROVENANCE = "launcher:initial design rule"
"""The provenance of ``optimizer.sobol_factor`` where the rule raised it."""
INIT_RULE_PATH = "optimizer.sobol_factor"
"""The one setting that the rule sets; its provenance on any other is an override."""
INIT_RULE_BY = "rule"
"""``by`` of a value that the rule gave (the others say why the rule did not act)."""
INIT_RULE_LOSS = Fraction(1, 2)
"""The share of the pair subjects (the rows of origin base, screening and init) that the rule
allows to give no pair: a row that does not converge gives none, and a pair is lost when its
re-solve does not converge (amendment 152, 152.3, item 1: half). Measured on the separation
section's searches of 4 and 5 Dec: 18 of 37 rows on machine B (17 ``column_unconverged`` and
the drill's crash), 9 of 37 on machine C, and 1 of 37 on machine A (a re-solve); 1 of 59 in
each of machine A's four searches of the whole case. It replaces amendment 77's margin of 3
pairs above F1's minimum, which counted as if every row converged."""
INIT_RULE_DRILL_ROWS = 1
"""The rows of the initial design that the crash drill takes by plan, beyond the share above:
since amendment 146 its crash falls on the design's second row, which gives no pair. The rule
counts it in every run, as it is a function of the number of searched variables only."""


def initial_design_rows_needed(
    loss: Fraction = INIT_RULE_LOSS, drill_rows: int = INIT_RULE_DRILL_ROWS
) -> int:
    """The least count of pair subjects that keeps F1's minimum of usable eps pairs when the
    share ``loss`` of them, rounded up, gives no pair and the drill takes ``drill_rows`` more:
    42 at a half with one drill row, 63 at two thirds (amendment 152, 152.3)."""
    if not isinstance(loss, Fraction) or not 0 <= loss < 1:
        raise ValueError(
            f"the initial design rule takes an exact share of at least 0 and below 1, not {loss!r}"
        )
    if isinstance(drill_rows, bool) or not isinstance(drill_rows, int) or drill_rows < 0:
        raise ValueError(
            f"the initial design rule takes a whole count of drill rows, not {drill_rows!r}"
        )
    rows = F1_MIN_PAIRS + drill_rows
    while rows - math.ceil(rows * loss) - drill_rows < F1_MIN_PAIRS:
        rows += 1
    return rows


INIT_RULE_PAIRS_NEEDED = initial_design_rows_needed()
"""The pair subjects that the initial design must guarantee (:func:`initial_design_floor`): 42,
the launcher record's ``pairs_needed``. A record that holds another count was made with other
constants of the rule, and item 1 names it so."""


def initial_design_floor(searched: int, factor: int) -> int:
    """The eps pair subjects that the initial design guarantees for ``searched`` searched
    variables at ``sobol_factor`` = ``factor`` when each of its rows converges (the engine
    makes one pair per converged row of origin base, screening or init, and none for a row
    that E1 serves from the ledger): the base row with one Morris trajectory, at least
    ``searched`` + 1 distinct rows (the trajectory's points are distinct, as each step moves
    one more variable, and the base row can repeat one of them, where an initial value lies on
    the Morris grid; a point that another trajectory repeats is served, so not counted); and
    ``factor`` x (k + 1) scrambled Sobol points, with k the least count that E4's default and
    A2 keep: every searched variable up to ``KEEP_DEFAULT``, at least ``KEEP_DEFAULT`` above
    it."""
    kept = min(searched, KEEP_DEFAULT)
    return (searched + 1) + factor * (kept + 1)


def initial_design_factor(searched: int, start: int) -> int:
    """The launcher's initial design rule: the least ``sobol_factor`` at or above ``start``
    (the workbook's value) whose design guarantees :data:`INIT_RULE_PAIRS_NEEDED` pair subjects
    (:func:`initial_design_floor`), so that F1's minimum of usable eps pairs remains when the
    share :data:`INIT_RULE_LOSS` of them gives no pair and the drill takes
    :data:`INIT_RULE_DRILL_ROWS` more (amendment 152). A function of the number of searched
    variables only, with no case name; ``start`` stands wherever it already gives the pairs (at
    ``start`` 2: from 27 searched variables up; at ``start`` 1: from 34 up). For one searched
    variable the rule gives 20, the workbooks' maximum."""
    for name, value in (("searched", searched), ("start", start)):
        if isinstance(value, bool) or not isinstance(value, int) or value < 1:
            raise ValueError(
                f"the initial design rule takes a whole {name} of at least 1, not {value!r}"
            )
    factor = start
    while initial_design_floor(searched, factor) < INIT_RULE_PAIRS_NEEDED:
        factor += 1
    return factor


AGENTS = ("A1", "A2", "A3", "A4")
DRIVING = ("A1", "A2", "A3")
STOP_RULES = (STOP_BUDGET, STOP_PLATEAU, STOP_COLLAPSE)
PHASES = ("screening", "init", "backbone", "densify")
OBJECTIVES = ("capex_MUSD", "opex_MUSD_y", "co2e_kg_t")
MIN_CONVERGED = 10
A1_FORBIDDEN_KEYS = ("lower", "upper", "class", "confidence", "justification")
A1_FALLBACK_PROVENANCE = "default:a1_fallback"
F1_PASSED = "verified_front"
F2_FILES = ("report.md", "basis_sheet.md", "hv_history.csv")
SESSION_LOG = "session_log.jsonl"
SESSION_ENDS = ("exit", "restart", "recycle")
"""The session log's records that end the process they name: the quit, G1's restart, and the
planned restart ``recycle`` (Haochen's word of 4 Dec 2026, about 00:34; A-S3's 1bff9c4,
point 3: the shape of ``restart``, the new process in the next record ``start``)."""

# the record names of amendment 6 (B-S2's and A-S3's files, read only)
AGENTS_DIR = "agents"
CALLS_FILE = "llm_calls.jsonl"
PIN_FILE = "model_pin.json"
PIN_FORMAT = "b-s2-pin-1"
RECORD_FORMAT = "b-s2-agent-record-1"
A1_INPUT = "a1_input.json"
A1_OUTCOME = "a1_outcome.json"
"""The launcher's record of A1 (``run_search.A1_RECORD_FILE``): under :data:`OUTLET_ENTRIES`
it holds the entries that the launcher added to A1's answer, one per outlet that D0 added
(open point 16 of ``STRUCTURE.md``)."""
OUTLET_ENTRIES = "outlet_entries"
"""``run_search.OUTLET_ENTRIES_KEY``."""
OUTLET_PREFIX = "outlet_"
"""``variables.OUTLET_PREFIX``: the id of an outlet's entry begins with it."""
SHEET_ENTRIES = "sheet_entries"
"""``run_search.SHEET_ENTRIES_KEY``: under it :data:`A1_OUTCOME` holds the entries that the
launcher added to A1's answer from the user sheet's limits, one per bed, after the outlet
entries (amendment 119, 119.5)."""
SHEET_PREFIX = "sheet_limit_"
"""``run_search.SHEET_PREFIX``: the id of an entry of the sheet's limits begins with it."""
SHEET_LIMITS = "sheet_limits"
"""``run_search.SHEET_LIMITS_KEY``: the launcher record's limits of the user sheet, applied
and not applied (amendment 121 names the key until ``STRUCTURE.md`` is amended)."""
AGENT_SUMMARY = "summary.json"
A3_FILE = "a3_tradeoff.json"
FRONT_FILE = "pareto_front.json"
A4_SUMMARY = "a4_summary.json"
SUMMARY_KEYS = ("calls", "tries", "accepted_on_try", "fallbacks", "tokens", "latency_s")

NAMES = {
    1: "one command, one folder, one commit",
    2: "the pin and the call log",
    3: "A1 drove",
    4: "A2 drove",
    5: "A3 drove",
    6: "A4 decided at the crash, from the model",
    7: "the search and the front",
    8: "counts",
}
PASS, FAIL, PENDING = "pass", "fail", "tag pending"


class RecordCheckError(Exception):
    """The folder cannot be read as a launcher run folder, or the other streams' modules
    are not on this tree (exit 2)."""


@dataclass(frozen=True)
class Seams:
    """The other streams' code the check uses (B-S2's and A-S3's, as pushed at
    ``886cfb3`` and ``66fd67d``)."""

    check_a4: Callable[..., Sequence[tuple[str, bool, str]]]
    a3_recheck: Callable[[Path, Sequence[Mapping[str, Any]], str], Sequence[str]]
    summarize: Callable[[Path], Mapping[str, Any]]
    configured_model: Callable[[], str]
    pins: Mapping[str, Mapping[str, Any]]
    # the row ids of the table that A1 reads, as the build ships it (amendment 134, 134.4,
    # item 1); it may raise, and then item 8's note line gives no figure
    a1_table_ids: Callable[[], frozenset[str]]
    events_file: str = "a4_events.jsonl"


def default_seams() -> Seams:
    try:
        from sketch2sim.optim.agents import _harness, a3_tradeoff, a4_correction
    except ImportError as error:
        raise RecordCheckError(
            f"B-S2's or A-S3's modules are not on this tree ({error})"
        ) from None
    return Seams(
        check_a4=a4_correction.check_a4,
        a3_recheck=a3_tradeoff.recheck,
        summarize=_harness.summarize,
        configured_model=_harness.configured_model,
        pins={
            agent: {
                "effort": entry.effort,
                "max_output_tokens": entry.max_output_tokens,
                "deadline_s": entry.deadline_s,
            }
            for agent, entry in _harness.AGENT_PIN.items()
        },
        a1_table_ids=shipped_a1_table_ids,
        events_file=a4_correction.EVENTS_FILE,
    )


def shipped_a1_table_ids() -> frozenset[str]:
    """The row ids of the table that A1 reads, as the build ships it: B-S2's
    ``a1_variables.load_handbook`` on its ``HANDBOOK_CSV`` (amendment 134, 134.4, item 1). The
    rows are cards too, with the same ids, and A1's base prompt shows them by id. Raises where
    the table cannot be read: the module or the file absent, or the file refused."""
    from sketch2sim.optim.agents import a1_variables

    path = Path(a1_variables.HANDBOOK_CSV)
    if not path.is_file():
        raise FileNotFoundError(f"no {path.name} on this tree")
    return frozenset(row.row_id for row in a1_variables.load_handbook(path))


def git_runner(root: Path) -> Callable[[Sequence[str]], tuple[int, str]]:
    def run(args: Sequence[str]) -> tuple[int, str]:
        try:
            done = subprocess.run(  # UTF-8, not the locale's code page: the files are UTF-8
                ["git", "-C", str(root), *args],
                capture_output=True,
                encoding="utf-8",
                errors="replace",
                timeout=60,
            )
        except (OSError, subprocess.SubprocessError) as error:
            return 127, str(error)
        return done.returncode, done.stdout

    return run


def git_bytes_runner(root: Path) -> Callable[[Sequence[str]], tuple[int, bytes]]:
    """git with its output as bytes, never decoded: the stored form of a file at a commit,
    which a decoding could change (amendment 136, 136.1, item 5)."""

    def run(args: Sequence[str]) -> tuple[int, bytes]:
        try:
            done = subprocess.run(["git", "-C", str(root), *args], capture_output=True, timeout=60)
        except (OSError, subprocess.SubprocessError) as error:
            return 127, str(error).encode("utf-8", "replace")
        return done.returncode, done.stdout

    return run


def _no_git_bytes(args: Sequence[str]) -> tuple[int, bytes]:
    """The stand-in where no bytes-capable git was given: every read fails, and so does each
    link that needs an input of a chain run of kind development."""
    return 127, b"no git for bytes was given"


# -- reading the folder ---------------------------------------------------------------------


def _json(path: Path) -> Any:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _lines(path: Path) -> list[dict[str, Any]]:
    """The JSON lines of a file (none when it does not exist); a line that is not a
    JSON object raises, so that the item reading it fails with the reason."""
    path = Path(path)
    if not path.is_file():
        return []
    out = []
    for number, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if raw.strip():
            item = json.loads(raw)
            if not isinstance(item, dict):
                raise ValueError(f"{path.name} line {number} is not a JSON object")
            out.append(item)
    return out


def _sha256(path: Path) -> str | None:
    path = Path(path)
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None


def _number(value: Any) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
    )


def _keys(value: Any) -> set[str]:
    if isinstance(value, Mapping):
        return set(map(str, value)) | {k for v in value.values() for k in _keys(v)}
    if isinstance(value, list):
        return {k for v in value for k in _keys(v)}
    return set()


class Folder:
    """The files of one run folder, read once."""

    def __init__(self, run: Path, events_file: str) -> None:
        self.run = Path(run)
        manifest = self.run / "run_manifest.json"
        if not manifest.is_file():
            raise RecordCheckError(f"{self.run}: no run_manifest.json; not a run folder")
        try:
            self.manifest = _json(manifest)
        except (OSError, ValueError) as error:
            raise RecordCheckError(f"{manifest}: {error}") from None
        self.invocations = [
            e for e in self.manifest.get("invocations") or [] if isinstance(e, Mapping)
        ]
        root = self.run / "search"
        self.searches = sorted(p for p in root.iterdir() if p.is_dir()) if root.is_dir() else []
        if len(self.searches) != 1:
            raise RecordCheckError(
                f"{self.run}: {len(self.searches)} search folders; a run of record has one"
            )
        self.search = self.searches[0]
        self.agents = self.run / AGENTS_DIR
        self.events_file = events_file
        self._cache: dict[str, Any] = {}

    def cached(self, key: str, load: Callable[[], Any]) -> Any:
        if key not in self._cache:
            self._cache[key] = load()
        return self._cache[key]

    @property
    def launchers(self) -> list[Mapping[str, Any]]:
        return [e["launcher"] for e in self.invocations if isinstance(e.get("launcher"), Mapping)]

    @property
    def rows(self) -> list[dict[str, Any]]:
        return self.cached(
            "rows",
            lambda: sorted(_lines(self.search / "evaluations.jsonl"), key=lambda r: r.get("eval_id", 0)),
        )

    @property
    def summary(self) -> Mapping[str, Any]:
        return self.cached("summary", lambda: _json(self.search / paper_log.PAPER_SUMMARY))

    @property
    def records(self) -> list[dict[str, Any]]:
        """B-S2's agent records (``<agent>_<call_id>.json``), oldest first."""

        def load() -> list[dict[str, Any]]:
            found = []
            for path in sorted(self.agents.glob("*.json")) if self.agents.is_dir() else []:
                try:
                    payload = _json(path)
                except (OSError, ValueError):
                    continue
                if isinstance(payload, dict) and payload.get("format") == RECORD_FORMAT:
                    found.append(payload)
            return sorted(found, key=lambda r: (r.get("started_utc") or "", r.get("call_id") or ""))

        return self.cached("records", load)

    def records_of(self, agent: str) -> list[dict[str, Any]]:
        return [r for r in self.records if r.get("agent") == agent]

    @property
    def tries(self) -> list[dict[str, Any]]:
        return self.cached("tries", lambda: _lines(self.agents / CALLS_FILE))

    @property
    def pin(self) -> Mapping[str, Any]:
        return self.cached("pin", lambda: _json(self.agents / PIN_FILE))

    @property
    def events(self) -> list[dict[str, Any]]:
        return self.cached("events", lambda: _lines(self.search / self.events_file))

    def crash_decision(self) -> tuple[Mapping[str, Any] | None, str]:
        """A4's decision at the crash trigger of the drill: the one trigger of kind ``crash``
        whose ``at_eval_id`` is the drill line's ``before_eval_id``, and its decision line. The
        trigger is found by its row, as A-S3's ``check_a4`` finds it, since the window of a later
        crash's trigger can hold the drill's row too (amendment 147, 147.3, item 2)."""
        drills = [e for e in self.events if e.get("event") == "crash_drill"]
        if len(drills) != 1:
            return None, f"{len(drills)} crash_drill lines, not one"
        row = drills[0].get("before_eval_id")
        if isinstance(row, bool) or not isinstance(row, int):  # True would match row 1
            return None, f"the crash_drill line's before_eval_id is {row!r}, not a whole number"
        triggers = {
            e.get("trigger_id")
            for e in self.events
            if e.get("event") == "trigger"
            and e.get("kind") == "crash"
            and e.get("at_eval_id") == row
        }
        if not triggers:
            return None, f"no crash trigger at the drill's row {row}"
        if len(triggers) != 1:
            return None, f"{len(triggers)} crash triggers at the drill's row {row}, not one"
        [tid] = triggers
        decisions = [
            e for e in self.events if e.get("event") == "decision" and e.get("trigger_id") == tid
        ]
        if len(decisions) != 1:
            return None, f"the crash trigger {tid} has {len(decisions)} decision lines"
        return decisions[0], ""

    def session_events(self) -> list[dict[str, Any]]:
        return [e for path in sorted(self.run.rglob(SESSION_LOG)) for e in _lines(path)]


# -- the items --------------------------------------------------------------------------------


Result = tuple[str, list[str]]


def _item1(f: Folder, seams: Seams, git: Callable[[Sequence[str]], tuple[int, str]]) -> Result:
    problems: list[str] = []
    notes: list[str] = []
    if not f.invocations:
        problems.append("run_manifest.json lists no invocation")
    if len(f.launchers) != len(f.invocations):
        problems.append("an invocation has no launcher record: made by another command")
    want = {
        "arm": RECORD_ARM,
        "seed": RECORD_SEED,
        "agents": True,
        "live_llm": True,
        "try_of_record": True,  # TIMELINE.md, section 6, point 4 (150.4, item 3)
        "deadline_min": RECORD_DEADLINE_MIN,
        "code_dirty": False,
    }
    for n, record in enumerate(f.launchers, 1):
        for key, value in want.items():
            if record.get(key) != value:
                problems.append(f"invocation {n}: {key} is {record.get(key)!r}, not {value!r}")
        if record.get("cards") not in RECORD_CARDS:  # the readers' l_launch-2 (137.6, item 6)
            problems.append(f"invocation {n}: cards is {record.get('cards')!r}, not one of {list(RECORD_CARDS)!r}")
        drill = record.get("crash_drill")
        if not (isinstance(drill, Mapping) and isinstance(drill.get("after_rows"), int)):
            problems.append(f"invocation {n}: no --crash-drill-after")
        elif drill.get("given") != RECORD_DRILL:  # 146.2, item 2 (150.4, item 3)
            problems.append(
                f"invocation {n}: crash_drill.given is {drill.get('given')!r}, not "
                f"{RECORD_DRILL!r}: the command did not carry --crash-drill-after {RECORD_DRILL}"
            )
        extra = [
            _override_shown(o)
            for o in record.get("overrides") or []
            if isinstance(o, Mapping)
            and o.get("provenance") not in OWN_OVERRIDES
            and (o.get("provenance"), o.get("path")) != (INIT_RULE_PROVENANCE, INIT_RULE_PATH)
            and not _profile_flag(o.get("provenance"), o.get("path"), o.get("launcher"))
        ]
        if extra:
            problems.append(f"invocation {n}: overrides beyond the run folder and the seed: {extra}")
    problems.extend(_initial_design_problems(f))
    # a resume is the same command: the launcher's records as given, A4's caps, the restart
    # limits and the handbook's switch included, where None (the code's own default, or no
    # switch) differs from a value given
    # (amendment 84, 84.4, item 5: a resume with A4's call cap lowered silences A4, as its
    # observer rebuilds the calls made from a4_events.jsonl)
    same = (
        "arm", "seed", "agents", "live_llm", "try_of_record", "deadline_min", "costing",
        "verify_front", "plain_base_sha256", "base_sha256", "workbook_sha256", "code_commit",
        "overrides", "crash_drill",
        "restart_limit", "restart_wait_step_s", "a4_max_calls", "a4_wall_cap_s",
        "cards",  # briefs/HANDBOOK_RAG_2026-12-04.md, section 4, item 2
    )
    for n, record in enumerate(f.launchers[1:], 2):
        differ = [k for k in same if record.get(k) != f.launchers[0].get(k)]
        if _sheet_sha256(record) != _sheet_sha256(f.launchers[0]):  # 119.5, point 6
            differ.append("sheet_limits.sha256")
        if differ:
            problems.append(f"invocation {n} is not the same command: {', '.join(differ)} differ")
    for where, provenance in _launcher_settings(_json(f.run / "settings_resolved.json")):
        problems.append(f"settings: {where} was set by the launcher ({provenance}), not by the run's workbook")
    commits = {record.get("code_commit") for record in f.launchers}
    pending = False
    if len(commits) != 1 or not all(isinstance(c, str) and c for c in commits):
        problems.append(f"the invocations ran at {len(commits)} commits, not one")
    else:
        [commit] = commits
        code, out = git(["branch", "-r", "--contains", commit])
        if code != 0 or not out.strip():
            problems.append(f"commit {commit[:12]} is on no remote branch: not pushed")
        code, _ = git(["rev-parse", "-q", "--verify", f"refs/tags/{FREEZE_TAG}"])
        if code != 0:
            pending = True
            notes.append(f"the tag {FREEZE_TAG} does not exist yet")
        else:
            code, _ = git(["merge-base", "--is-ancestor", commit, FREEZE_TAG])
            if code != 0:
                problems.append(f"the tag {FREEZE_TAG} does not hold commit {commit[:12]}")
            else:
                notes.append(f"the tag {FREEZE_TAG} holds commit {commit[:12]}")
    last = f.invocations[-1] if f.invocations else {}
    if not str(last.get("ended") or "").startswith("done:"):
        problems.append(f"the last invocation ended {last.get('ended')!r}, not done")
    if f.summary.get("exit") != 0:
        problems.append(f"paper_summary.json: exit {f.summary.get('exit')!r}, not 0")
    notes.append(f"the handbook switch of this run: cards {(f.launchers[0].get('cards') if f.launchers else None)!r} (133.3, item 2)")
    if problems:
        return FAIL, problems
    return (PENDING if pending else PASS), notes


def _initial_design_problems(f: Folder) -> list[str]:
    """Item 1's check of the launcher's initial design rule (amendment 77): each invocation
    ran with exactly the rule's ``sobol_factor`` for the run's count of searched variables
    (``variables.json``: a non-empty ``opposed_by``, the engine's rule W8) and the workbook's
    value, and with no other: its record, its overrides and ``settings_resolved.json``."""
    try:
        data = _json(f.run / "variables.json")
        settings = _json(f.run / "settings_resolved.json")
    except (OSError, ValueError) as error:
        return [f"the initial design rule cannot be checked: {error}"]
    searched = sum(
        1
        for v in data.get("variables") or []
        if isinstance(v, Mapping) and isinstance(v.get("opposed_by"), list) and v["opposed_by"]
    )
    problems: list[str] = []
    wants: set[tuple[Any, int]] = set()
    for n, record in enumerate(f.launchers, 1):
        design = record.get(INIT_RULE_KEY)
        if not isinstance(design, Mapping):
            problems.append(
                f"invocation {n}: no {INIT_RULE_KEY} record: made by a launcher before the "
                "initial design rule"
            )
            continue
        start = design.get("start")
        try:
            want = initial_design_factor(searched, start)
        except ValueError as error:
            problems.append(f"invocation {n}: {error}")
            continue
        wants.add((start, want))
        # the record's own count of pairs too, so that a run made with other constants of the
        # rule (F1's minimum, the share without a pair, the drill's rows, KEEP_DEFAULT; the
        # margin of 3 before amendment 152) is named as such
        needed, floor = INIT_RULE_PAIRS_NEEDED, initial_design_floor(searched, want)
        held = tuple(design.get(k) for k in ("searched", "value", "by", "pairs_needed", "pairs_floor"))
        if held != (searched, want, INIT_RULE_BY, needed, floor):
            problems.append(
                f"invocation {n}: {INIT_RULE_KEY} holds sobol_factor {held[1]!r} for {held[0]!r} "
                f"searched variables (by {held[2]!r}; pairs {held[4]!r} of {held[3]!r}); the rule "
                f"gives {want} for the {searched} of variables.json and the start {start} "
                f"(pairs {floor} of {needed})"
            )
        given = [
            dict(o)
            for o in record.get("overrides") or []
            if isinstance(o, Mapping) and o.get("path") == INIT_RULE_PATH
        ]
        expected = (
            [{"path": INIT_RULE_PATH, "workbook": start, "launcher": want,
              "provenance": INIT_RULE_PROVENANCE}]
            if want != start
            else []
        )
        if given != expected:
            problems.append(
                f"invocation {n}: the overrides of optimizer.sobol_factor are {given}, "
                f"not {expected}"
            )
    if len(wants) > 1:
        problems.append(f"the invocations' {INIT_RULE_KEY} records differ: {sorted(wants, key=str)}")
    elif wants:
        [(start, want)] = wants
        node = (settings.get("optimizer") or {}).get("sobol_factor") if isinstance(settings, Mapping) else None
        value = node.get("value") if isinstance(node, Mapping) else None
        provenance = node.get("provenance") if isinstance(node, Mapping) else None
        by_launcher = isinstance(provenance, str) and provenance.startswith("launcher:")
        if value != want or (by_launcher if want == start else provenance != INIT_RULE_PROVENANCE):
            problems.append(
                f"settings_resolved.json: optimizer.sobol_factor is {value!r} ({provenance!r}); "
                f"the rule gives {want}"
                + (f" ({INIT_RULE_PROVENANCE})" if want != start else " (the workbook's)")
            )
    return problems


def _profile_flag(provenance: Any, path: Any, value: Any) -> bool:
    """Whether a setting that the launcher set is one of the profile's fixed flags at its
    value (:data:`PROFILE_FLAGS`): the flag's provenance, on its path, with its number."""
    flag = PROFILE_FLAGS.get(path) if isinstance(path, str) else None
    return (
        flag is not None
        and provenance == flag[0]
        and isinstance(value, int | float)
        and not isinstance(value, bool)
        and value == flag[1]
    )


def _override_shown(override: Mapping[str, Any]) -> Any:
    """An override as item 1 names it: its provenance, with the value beside the profile's
    where the flag is one of :data:`PROFILE_FLAGS` at another value."""
    provenance = override.get("provenance")
    flag = PROFILE_FLAGS.get(override.get("path")) if isinstance(override.get("path"), str) else None
    if flag is not None and provenance == flag[0]:
        return f"{provenance} {override.get('launcher')!r} (the profile's value is {flag[1]!r})"
    return provenance


def _launcher_settings(node: Any, where: str = "") -> list[tuple[str, str]]:
    """Every resolved setting whose provenance is the launcher's, but the run folder's
    name, the seed and the profile's fixed flags at their values (:data:`PROFILE_FLAGS`):
    the search profile then is not the one its workbook gives. The initial design rule's
    ``sobol_factor`` is judged by :func:`_initial_design_problems`."""
    found: list[tuple[str, str]] = []
    if isinstance(node, Mapping):
        provenance = node.get("provenance")
        if isinstance(provenance, str) and provenance.startswith("launcher:"):
            path = where.rstrip(".")
            if (
                provenance not in OWN_OVERRIDES
                and (provenance, path) != (INIT_RULE_PROVENANCE, INIT_RULE_PATH)
                and not _profile_flag(provenance, path, node.get("value"))
            ):
                found.append((path, provenance))
            return found
        for key, child in node.items():
            found.extend(_launcher_settings(child, f"{where}{key}."))
    return found


def _named_calls(f: Folder) -> list[tuple[str, str]]:
    """The (agent, call id) of each record of source llm that the definition names: A1's,
    A2's and A3's one record, A4's decision at the crash trigger."""
    named = []
    for agent in DRIVING:
        for record in f.records_of(agent):
            if record.get("source") == "llm" and isinstance(record.get("call_id"), str):
                named.append((agent, record["call_id"]))
    decision, _ = f.crash_decision()
    if decision is not None and decision.get("source") == "llm":
        named.append(("A4", str(decision.get("call_id"))))
    return named


def _counts(summary: Mapping[str, Any]) -> Any:
    return {"agents": summary.get("agents"), "totals": summary.get("totals")}


def _item2(f: Folder, seams: Seams, git: Any) -> Result:
    problems: list[str] = []
    pin = f.pin
    if pin.get("format") != PIN_FORMAT or not isinstance(pin.get("agents"), Mapping):
        return FAIL, [f"{PIN_FILE}: not a pin file of format {PIN_FORMAT}"]
    entries = pin["agents"]
    try:  # the readers' l_launch-5 (137.6, item 4): a line, never a traceback
        model = seams.configured_model()
    except Exception as error:  # noqa: BLE001
        return FAIL, [
            f"the configured model cannot be read ({type(error).__name__}: {error}): run record_check in the "
            "run line's own shell (135.3, item 2 (b))"
        ]
    for agent in AGENTS:
        entry = entries.get(agent)
        if not isinstance(entry, Mapping):
            problems.append(f"{PIN_FILE} has no entry for {agent}")
            continue
        if entry.get("model") != model:
            problems.append(f"{agent}: pinned model {entry.get('model')!r}, the configuration's is {model!r}")
        if entry.get("live") is not True:
            problems.append(f"{agent}: the pin is not live")
        for key, value in (seams.pins.get(agent) or {}).items():
            if entry.get(key) != value:
                problems.append(f"{agent}: pinned {key} {entry.get(key)!r}, the agent's pin is {value!r}")
    for t in f.tries:
        entry = entries.get(t.get("agent")) or {}
        where = f"{t.get('agent')} call {t.get('call_id')} try {t.get('try')}"
        if t.get("live") is not True:
            problems.append(f"{where}: not live")
        for field, key in (
            ("requested_model", "model"),
            ("reasoning_effort", "effort"),
            ("max_output_tokens", "max_output_tokens"),
        ):
            if t.get(field) != entry.get(key):
                problems.append(f"{where}: {field} {t.get(field)!r}, pinned {entry.get(key)!r}")
        if t.get("outcome") == "accepted" and t.get("stripped_params"):
            problems.append(f"{where}: accepted with stripped_params {t.get('stripped_params')!r}")
    for agent in DRIVING:
        ids = {t.get("call_id") for t in f.tries if t.get("agent") == agent}
        if len(ids) != 1:
            problems.append(f"{CALLS_FILE} holds {len(ids)} call ids of {agent}, not one")
    for agent, call_id in _named_calls(f):
        pinned = (entries.get(agent) or {}).get("model")
        linked = [
            t
            for t in f.tries
            if t.get("call_id") == call_id
            and t.get("agent") == agent
            and t.get("outcome") == "accepted"
            and t.get("live") is True
            and t.get("requested_model") == pinned
        ]
        if not linked:
            problems.append(
                f"{agent} call {call_id}: no accepted live try with the pinned model in {CALLS_FILE}"
            )
    stored = _json(f.agents / AGENT_SUMMARY)
    if _counts(stored) != _counts(seams.summarize(f.agents)):
        problems.append(f"{AGENTS_DIR}/{AGENT_SUMMARY} differs from the counts of {CALLS_FILE}")
    return (FAIL, problems) if problems else (PASS, [f"{len(_named_calls(f))} call ids linked"])


def _outlet_entries(f: Folder, problems: list[str]) -> list[Any]:
    """The entries that the launcher added to A1's answer (:data:`OUTLET_ENTRIES` of
    :data:`A1_OUTCOME`; none in a folder written before open point 16's check), each an
    object whose id begins with :data:`OUTLET_PREFIX`."""
    outcome = _json_or(f.agents / A1_OUTCOME, {})
    added = outcome.get(OUTLET_ENTRIES) if isinstance(outcome, Mapping) else None
    if added is None:
        return []
    wrong = not isinstance(added, list) or not all(
        isinstance(e, Mapping) and str(e.get("id", "")).startswith(OUTLET_PREFIX) for e in added
    )
    if wrong:
        problems.append(f"{A1_OUTCOME}: {OUTLET_ENTRIES} is not a list of outlet entries")
        return []
    return added


def _sheet_entries(f: Folder, problems: list[str]) -> list[Any]:
    """The entries that the launcher added to A1's answer from the user sheet's limits
    (:data:`SHEET_ENTRIES` of :data:`A1_OUTCOME`; none where no sheet was given), each an
    object whose id begins with :data:`SHEET_PREFIX`."""
    outcome = _json_or(f.agents / A1_OUTCOME, {})
    added = outcome.get(SHEET_ENTRIES) if isinstance(outcome, Mapping) else None
    if added is None:
        return []
    wrong = not isinstance(added, list) or not all(
        isinstance(e, Mapping) and str(e.get("id", "")).startswith(SHEET_PREFIX) for e in added
    )
    if wrong:
        problems.append(f"{A1_OUTCOME}: {SHEET_ENTRIES} is not a list of the sheet's entries")
        return []
    return added


def _item3(f: Folder, seams: Seams, git: Any) -> Result:
    problems: list[str] = []
    path = f.run / "variables.json"
    data = _json(path)
    added = _outlet_entries(f, problems)
    sheet = _sheet_entries(f, problems)
    a1 = f.records_of("A1")
    if len(a1) != 1:
        problems.append(f"{len(a1)} A1 records, not one: A1 is called once per folder")
    else:
        if a1[0].get("source") != "llm":
            problems.append(f"the A1 record's source is {a1[0].get('source')!r}, not llm")
        # A1's answer, with the launcher's outlet entries at the end of its constraints
        # (open point 16) and after them the entries of the user sheet's limits (119.5):
        # exactly those, and nothing else, beyond A1's answer
        expected = a1[0].get("value")
        if (added or sheet) and isinstance(expected, Mapping):
            held = expected.get("constraints")
            expected = {
                **expected,
                "constraints": [*(held if isinstance(held, list) else []), *added, *sheet],
            }
        if expected != data:
            problems.append(
                "variables.json is not the output of the A1 record"
                + (f" with the {len(added)} outlet entries of {A1_OUTCOME}" if added else "")
                + (f" and the {len(sheet)} entries of the user sheet's limits" if sheet else "")
            )
    # the file's outlet entries are those that every launcher's outlet_check judged against
    # the outlets that D0 added and B3's tau, each with its tau (A-S1's review of 4 Dec, point 3)
    constraints = data.get("constraints")
    in_file = {
        str(c.get("id")): c
        for c in (constraints if isinstance(constraints, list) else ())
        if isinstance(c, Mapping) and str(c.get("id", "")).startswith(OUTLET_PREFIX)
    }
    limits = {
        i: c["limit"].get("value") if isinstance(c.get("limit"), Mapping) else None
        for i, c in in_file.items()
    }
    for launcher in f.launchers:
        check = launcher.get("outlet_check")
        if not isinstance(check, Mapping):
            continue
        entries = check.get("entries")
        if check.get("items") and not entries:
            problems.append(
                f"the search ran with no outlet entry for the {check.get('items')} outlets "
                "that D0 added (the launcher's outlet_check)"
            )
        elif entries:
            tau = check.get("tau")
            if (
                not isinstance(entries, list)
                or set(map(str, entries)) != set(in_file)
                or not isinstance(tau, Mapping)
                or any(tau.get(i) != value for i, value in limits.items())
            ):
                problems.append(
                    "the launcher's outlet_check does not hold variables.json's outlet "
                    f"entries with their tau: {entries!r}, {tau!r}"
                )
    digest = _sha256(path)
    papers = {line.get("variables_sha256") for line in _lines(f.search / paper_log.PAPER_LEDGER)}
    if papers != {digest}:
        problems.append("the paper ledger's variables_sha256 is not variables.json's SHA-256")
    entries = [*(data.get("variables") or []), *(data.get("structural_tier") or [])]
    fallen = [v.get("id") for v in entries if isinstance(v, Mapping) and v.get("provenance") == A1_FALLBACK_PROVENANCE]
    if fallen:
        problems.append(f"variables with the provenance {A1_FALLBACK_PROVENANCE}: {fallen}")
    given = _json(f.agents / A1_INPUT)
    found = sorted(_keys(given) & set(A1_FORBIDDEN_KEYS))
    if found:
        problems.append(f"{A1_INPUT} holds the keys {found}")
    held = {v.get("id") for v in given.get("variables") or [] if isinstance(v, Mapping) and v.get("held")}
    still = {
        v.get("id")
        for v in data.get("variables") or []
        if isinstance(v, Mapping) and v.get("opposed_by") == []
    }
    if not held <= still:
        problems.append(f"held in the skeleton but not held now: {sorted(held - still)}")
    passed = [f"{len(held)} held variables still held"]
    if added:
        passed.append(f"{len(added)} outlet entries added by the launcher: {[e.get('id') for e in added]}")
    if sheet:
        passed.append(
            f"{len(sheet)} entries of the user sheet's limits added by the launcher: "
            f"{[e.get('id') for e in sheet]}"
        )
    return (FAIL, problems) if problems else (PASS, passed)


def _item4(f: Folder, seams: Seams, git: Any) -> Result:
    problems: list[str] = []
    e4 = (_json(f.search / "search.json").get("e4") or {})
    rules = e4.get("rules") or {}
    if e4.get("source") != "llm":
        problems.append(f"search.json e4.source is {e4.get('source')!r}, not llm")
    if not str(rules.get("kept") or "").startswith("A2:"):
        problems.append("search.json e4.rules.kept does not begin with 'A2:'")
    a2 = f.records_of("A2")
    if len(a2) != 1 or a2[0].get("source") != "llm":
        problems.append(f"A2 records: {[r.get('source') for r in a2]}, not one of source llm")
    elif rules.get("a2_call_id") != a2[0].get("call_id"):
        problems.append("e4.rules.a2_call_id is not the A2 record's call id")
    return (FAIL, problems) if problems else (PASS, [])


def _item5(f: Folder, seams: Seams, git: Any) -> Result:
    problems: list[str] = []
    record = _json(f.search / A3_FILE)
    if record.get("source") != "llm":
        problems.append(f"{A3_FILE}: source {record.get('source')!r}, not llm")
    chosen = (record.get("answer") or {}).get("recommended_eval_id")
    front = _json(f.search / FRONT_FILE)
    verified = {
        p.get("eval_id")
        for p in front.get("points") or []
        if isinstance(p, Mapping) and p.get("verified") is True
    }
    if chosen not in verified:
        problems.append(f"the recommended point {chosen!r} is not a verified point of {FRONT_FILE}")
    base_case_id = next(
        (e.get("base_case_id") for e in reversed(f.invocations) if e.get("base_case_id")), None
    )
    found = list(seams.a3_recheck(f.search, f.rows, str(base_case_id)))
    if found:
        problems.append("A3's check fails on the stored answer: " + "; ".join(map(str, found)))
    a3 = f.records_of("A3")
    if [r.get("source") for r in a3] != ["llm"]:
        problems.append(f"A3 records: {[r.get('source') for r in a3]}, not one of source llm")
    elif a3[0].get("call_id") != record.get("call_id"):
        problems.append(f"{A3_FILE}'s call id is not the A3 record's")
    return (FAIL, problems) if problems else (PASS, [])


def _item6(f: Folder, seams: Seams, git: Any) -> Result:
    lines = list(seams.check_a4(f.search, run_folder=f.run))
    failed = [f"{name}: {text}" for name, passed, text in lines if not passed]
    if len(lines) != 6:
        failed.append(f"check_a4 gave {len(lines)} lines, not 6")
    return (FAIL, failed) if failed else (PASS, [f"{len(lines)} A4 lines pass"])


def _item7(f: Folder, seams: Seams, git: Any) -> Result:
    problems: list[str] = []
    rows = f.rows
    origins = Counter(r.get("origin") for r in rows)
    empty = [p for p in PHASES if not origins.get(p)]
    if empty:
        problems.append(f"no rows in the phase(s) {', '.join(empty)}")
    converged = [
        r
        for r in rows
        if r.get("origin") in SEARCH_ORIGINS
        and isinstance(r.get("gate"), Mapping)
        and r["gate"].get("status") == "ok"
        and all(_number((r.get("metrics") or {}).get(k)) for k in OBJECTIVES)
    ]
    if len(converged) < MIN_CONVERGED:
        problems.append(f"{len(converged)} converged rows carry the three objectives, not {MIN_CONVERGED}")
    record = _json(f.search / "search.json")
    stop = record.get("stop_rule")
    if stop not in STOP_RULES:
        problems.append(f"the search did not end by an engine stop rule (stop_rule {stop!r})")
    for n, entry in enumerate(f.invocations, 1):
        ended = str(entry.get("ended") or "")
        if ended.startswith("error exit") or ended.startswith("stop: A4"):
            problems.append(f"invocation {n} ended {ended!r}")
    front = f.summary.get("front") or {}
    if front.get("verification") != F1_PASSED:
        problems.append(f"F1: {front.get('verification')!r}, not {F1_PASSED}")
    if f.launchers and f.launchers[-1].get("verify_front") is not True:
        problems.append("the last invocation ran without --verify-front: F1 re-solved no point")
    missing = [name for name in F2_FILES if not (f.search / name).is_file()]
    if missing:
        problems.append(f"F2: {', '.join(missing)} missing")
    events = f.session_events()
    started = [e.get("pid") for e in events if e.get("event") == "start" and isinstance(e.get("pid"), int)]
    ended_pids = {e.get("pid") for e in events if e.get("event") in SESSION_ENDS}
    left = [pid for pid in started if pid not in ended_pids]
    if not started:
        problems.append(f"no {SESSION_LOG} under the run folder names a started HYSYS")
    if left:
        problems.append(f"HYSYS process(es) {left} of the run have no end in the session log")
    gate = f.summary.get("light_gate") or {}
    if gate.get("changed") != []:
        problems.append(f"protected files changed or not compared: {gate.get('changed')!r}")
    if gate.get("marker_removed") is not True:
        problems.append("the marker was not removed")
    notes = [f"{len(converged)} converged rows with the three objectives; stop rule {stop}"]
    always = []  # printed whether item 7 passes or fails
    if DENSIFY_RECORD_KEY in record:
        line = _after_unresolved(record[DENSIFY_RECORD_KEY], rows)
        (always if line else problems).append(
            line or f"search.json's {DENSIFY_RECORD_KEY} is not a record of runs"
        )
    always.append(_backbone_line(record))  # the ruling of 3 Dec, 02:51: information only
    always.append(_use_line(f.summary))  # R41: information, never a problem
    always += _sheet_lines(f.launchers)  # 119.5, point 6: information, never a problem
    always += _set_aside_lines(f.search)  # 113.3, point (a): information, never a problem
    always += _unsaved_lines(f.search)  # 180.5, item 1 (b): information, no problem
    return (FAIL, problems + always) if problems else (PASS, notes + always)


def _set_aside_lines(search: Path) -> list[str]:
    """F1's set-asides (amendment 113, 113.3, point (a)): one line of information for each
    line of ``verified_unclaimed.jsonl`` in the search folder, never a problem. A verify case
    that no ledger row claimed was moved aside, unchanged, before its point was solved again
    (``pareto_verification._set_aside_unclaimed``); this record and the moved file are its
    only trace. Nothing when the record does not exist; a line that cannot be read (a stop
    in the middle of a line) is named as such. A line written by a build before the key
    ``verifying_run_id`` names the run ``run_id`` (the readers' a1_limits-6)."""
    path = search / UNCLAIMED_RECORD
    if not path.is_file():
        return []
    head = f"F1 set aside ({UNCLAIMED_RECORD}"
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError as error:
        return [f"{head}): the record could not be read: {error}"]
    out = []
    for number, raw in enumerate(text.splitlines(), 1):
        if not raw.strip():
            continue
        try:
            line = json.loads(raw)
        except ValueError:
            line = None
        if not isinstance(line, Mapping):
            out.append(f"{head} line {number}): not a readable line")
            continue
        out.append(
            f"{head} line {number}): {line.get('event')}, subject {line.get('subject')}, "
            f"{line.get('case')} to {line.get('moved_to')}"
            + (f", {line.get('bytes')} bytes" if "bytes" in line else "")
            + (f", sha256 {line.get('sha256')}" if "sha256" in line else "")
            + f", verifying run {line.get('verifying_run_id', line.get('run_id'))}, "
            f"at {line.get('at_utc')}"
            + (f", error: {line.get('error')}" if "error" in line else "")
        )
    return out


def _unsaved_lines(search: Path) -> list[str]:
    """F1's set-asides of a save that wrote no file (amendment 180, 180.5, item 1 (b)): one
    line of information for each line of ``verified_unsaved.jsonl`` in the search folder,
    beside :func:`_set_aside_lines`, never a problem. A verify solve converged and E1
    appended its row, but its case was not written (nothing under its name, or an empty
    file), and F1 set its subject aside as not verified
    (``pareto_verification._record_unsaved``); this record is its only trace. Nothing when
    the record does not exist; a line that cannot be read (a stop in the middle of a line)
    is named as such."""
    path = search / UNSAVED_RECORD
    if not path.is_file():
        return []
    head = f"F1 set aside as not verified ({UNSAVED_RECORD}"
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError as error:
        return [f"{head}): the record could not be read: {error}"]
    out = []
    for number, raw in enumerate(text.splitlines(), 1):
        if not raw.strip():
            continue
        try:
            line = json.loads(raw)
        except ValueError:
            line = None
        if not isinstance(line, Mapping):
            out.append(f"{head} line {number}): not a readable line")
            continue
        out.append(
            f"{head} line {number}): {line.get('event')}, subject {line.get('subject')}, "
            f"verify row {line.get('verify_eval_id')}, {line.get('case')}, "
            f"verifying run {line.get('verifying_run_id')}, at {line.get('at_utc')}"
        )
    return out


def _backbone_line(record: Any) -> str:
    """``search.json``'s key ``backbone_runs`` on one line (the advising session's ruling of
    3 Dec 2026, 02:51): "run <backbone_run> (<name>) ended on <reason> after <objective_calls>
    calls, n <n>, <model_steps> model steps" for each run, "none ran" for an empty list. A
    record without the key (one written before it, as F1-1's, F1-2's and D1-2's) is named, as
    is another value under it: no reader requires the key, so the line changes no status."""
    if not isinstance(record, Mapping) or BACKBONE_RUNS_KEY not in record:
        return f"backbone runs: search.json has no key {BACKBONE_RUNS_KEY} (a record written before the key)"
    value = record[BACKBONE_RUNS_KEY]
    head = f"backbone runs (search.json's {BACKBONE_RUNS_KEY}): "
    if not isinstance(value, list):
        return head + f"not a list: {value!r}"
    if not value:
        return head + "none ran"
    parts = []
    for run in value:
        if not isinstance(run, Mapping):
            parts.append(f"not a run: {run!r}")
            continue
        n, steps = run.get("n"), run.get("model_steps")
        parts.append(
            f"run {run.get('backbone_run')} ({run.get('name')}) ended on {run.get('reason')} "
            f"after {run.get('objective_calls')} calls, "
            + ("n not known" if n is None else f"n {n}")
            + (", model steps not known" if steps is None else f", {steps} model steps")
        )
    return head + "; ".join(parts)


def _use_line(summary: Any) -> str:
    """``paper_summary.json``'s use beside limits on one line (amendment 23, 23.8, A-S1,
    item 5; R41): "<what> <use> of <limit> <unit>" for each entry, "<what> <use> <unit>"
    where no limit applies, "<what> not known" where the use is null; a summary without the
    key, or with another value under it, is named."""
    if not isinstance(summary, Mapping) or paper_log.USE_KEY not in summary:
        return f"use beside limits: {paper_log.PAPER_SUMMARY} has no key {paper_log.USE_KEY}"
    value = summary[paper_log.USE_KEY]
    if not isinstance(value, list):
        return f"use beside limits: {paper_log.USE_KEY} is not a list: {value!r}"
    parts = []
    for entry in value:
        if not isinstance(entry, Mapping):
            parts.append(f"not an entry: {entry!r}")
            continue
        what, use, limit, unit = (entry.get(k) for k in ("what", "use", "limit", "unit"))
        if use is None:
            parts.append(f"{what} not known" + (f" (limit {limit} {unit})" if limit is not None else ""))
        elif limit is None:
            parts.append(f"{what} {use} {unit}")
        else:
            parts.append(f"{what} {use} of {limit} {unit}")
    return "use beside limits: " + "; ".join(parts)


def _after_unresolved(value: Any, rows: Sequence[Mapping[str, Any]]) -> str | None:
    """The line that says when the Bayesian phase started after an incomplete backbone, from
    search.json's record and the first ``densify`` row, or None for a record it cannot read."""
    runs = value.get("runs") if isinstance(value, Mapping) else None
    if not isinstance(runs, list) or not runs or not all(isinstance(r, Mapping) for r in runs):
        return None
    ended = "; ".join(
        f"run {r.get('subproblem')} ({r.get('name')}) ended on {r.get('reason')} after "
        f"{r.get('objective_calls')} calls"
        for r in runs
    )
    first = next((r.get("eval_id") for r in rows if r.get("origin") == "densify"), None)
    return (
        f"the Bayesian phase started after an incomplete backbone ({DENSIFY_RECORD_KEY}): "
        f"{ended}; not started: {value.get('not_started')}; first densify row: eval_id {first}"
    )


def _item8(f: Folder, seams: Seams, git: Any) -> Result:
    problems: list[str] = []
    per = _json(f.agents / AGENT_SUMMARY).get("agents") or {}
    for agent in AGENTS:
        entry = per.get(agent)
        if not isinstance(entry, Mapping):
            problems.append(f"{AGENT_SUMMARY} has no counts for {agent}")
            continue
        lacking = [k for k in SUMMARY_KEYS if k not in entry]
        latency = entry.get("latency_s")
        if not (isinstance(latency, Mapping) and {"median", "max"} <= set(latency)):
            lacking.append("latency_s median and max")
        if lacking:
            problems.append(f"{agent}: no {', '.join(lacking)}")
    for agent in DRIVING:
        fallbacks = (per.get(agent) or {}).get("fallbacks") or {}
        total = sum(v for v in fallbacks.values() if isinstance(v, int))
        if total:
            problems.append(f"{agent} has {total} fallback(s): {fallbacks}")
    decision, why = f.crash_decision()
    if decision is None:
        problems.append(f"A4 at the crash trigger: {why}")
    elif decision.get("source") != "llm":
        problems.append(
            f"A4 at the crash trigger: a fallback ({decision.get('fallback_reason')}), not the model"
        )
    others = _json(f.search / A4_SUMMARY)
    notes = [
        "A4 at the other triggers: fallbacks "
        f"{others.get('fallbacks_by_kind_and_reason')}, errors {others.get('errors_by_kind')}, "
        f"not asked {others.get('not_asked')}, not decided {others.get('not_decided')}"
    ]
    switched = any(record.get("cards") for record in f.launchers)
    retrievals = _handbook_note("the search run", f.agents / paper_log.HANDBOOK_LOG, switched)
    if retrievals is not None:  # beside the fallbacks; never a problem
        notes.append(retrievals)
    for line in (
        _unretrieved_note(f.records),
        _shown_in_justification_note(f, seams.a1_table_ids),
    ):
        if line is not None:  # beside the retrievals; never a problem
            notes.append(line)
    return (FAIL, problems + notes) if problems else (PASS, notes)


def _unretrieved_note(records: Sequence[Mapping[str, Any]]) -> str | None:
    """Per agent, the calls with cards on whose record holds ``retrievals.seqs`` [] and an
    ``error_class`` (the readers' e_a1cards-7): a retrieval that failed before the tool wrote a
    line of its log, so the log's counts miss the call. Information beside the log's counts,
    never a problem. None where no call record holds ``retrievals`` (no call had cards on)."""
    on = [r for r in records if isinstance(r.get("retrievals"), Mapping)]
    if not on:
        return None
    failed: dict[str, dict[str, int]] = {}
    for record in on:
        retrievals = record["retrievals"]
        error = retrievals.get("error_class")
        if retrievals.get("seqs") == [] and isinstance(error, str) and error:
            by = failed.setdefault(str(record.get("agent")), {})
            by[error] = by.get(error, 0) + 1
    head = (
        "calls with cards on whose record holds no retrieval (retrievals.seqs [] and an "
        "error_class)"
    )
    if not failed:
        return f"{head}: none of {len(on)}"
    parts = [
        f"{agent} {sum(by.values())} (" + ", ".join(f"{e} {n}" for e, n in by.items()) + ")"
        for agent, by in failed.items()
    ]
    return f"{head}: {'; '.join(parts)}; {len(on)} call(s) with cards on in all"


def _shown_in_justification_note(
    f: Folder, table_ids: Callable[[], frozenset[str]]
) -> str | None:
    """The card ids shown to A1 (``retrievals.ids`` of its call records) that a variable's
    ``justification`` in ``variables.json`` names (the readers' e_a1cards-4), counted as B-S2's
    ``in_justification`` of ``live_check`` counts them (amendment 134, 134.4, item 1): whole
    ids (the judge's j_launch-5), with the ids of the table's rows left out (``table_ids``, the
    rows of the table that the build ships: they are cards too, with the same ids, and A1's
    base prompt shows them by id). Where the table cannot be read, the line says so and gives
    no figure. A1's card lines keep card ids out of the justification, and no answer is refused
    because of cards, so this is a count, never a problem. None where no call of A1 had its
    cards on."""
    a1_on = [r for r in f.records_of("A1") if isinstance(r.get("retrievals"), Mapping)]
    if not a1_on:
        return None
    head = "card ids shown to A1 that a justification of variables.json names"
    try:
        rows = frozenset(table_ids())
    except Exception as error:  # noqa: BLE001 - a note line, never a problem
        return (
            f"{head}: no figure, as the table of A1's rows cannot be read "
            f"({type(error).__name__}: {error}; 134.4, item 1)"
        )
    shown = list(
        dict.fromkeys(
            i
            for r in a1_on
            for i in (r["retrievals"].get("ids") or [])
            if isinstance(i, str) and i
        )
    )
    counted = [i for i in shown if i not in rows]
    data = _json_or(f.run / "variables.json", {})
    variables = data.get("variables") if isinstance(data, Mapping) else None
    texts = [
        v["justification"]
        for v in (variables if isinstance(variables, list) else [])
        if isinstance(v, Mapping) and isinstance(v.get("justification"), str)
    ]
    found = [i for i in counted if any(names_whole_id(text, i) for text in texts)]
    return (
        f"{head}: {len(found)} of {len(counted)}"
        + (f" ({', '.join(found)})" if found else "")
        + f"; the table's rows left out: {len(shown) - len(counted)} of the {len(shown)} shown"
    )


def names_whole_id(text: str, card_id: str) -> bool:
    """Whether ``text`` names ``card_id`` as a whole id: neither a word character nor a hyphen
    on either side, as ``live_check.in_justification`` matches (amendment 134, 134.4, item 1;
    the judge's j_launch-5). So MU-S1 is not named inside MU-S10, MU-S1-b or XMU-S1, and TW-19
    is not named inside TW-192."""
    return re.search(rf"(?<![\w-]){re.escape(card_id)}(?![\w-])", text) is not None


def _handbook_note(which: str, log: Path, switched: bool) -> str | None:
    """The note line of the handbook's retrievals in one run folder, per agent and by mode
    (``briefs/HANDBOOK_RAG_2026-12-04.md``, section 3, item 8; :func:`paper_log.handbook_counts`):
    information printed beside the fallbacks. An ``exact_only`` retrieval never fails an item
    or the chain's record line. None, so that the output is today's, where the run gave no
    switch and holds no log."""
    counts = paper_log.handbook_counts(log)
    if not counts["present"] and not switched:
        return None
    where = f"handbook retrievals of {which} ({AGENTS_DIR}/{paper_log.HANDBOOK_LOG})"
    if not counts["present"]:
        return f"{where}: none, no log"
    if "error" in counts:
        return f"{where}: not readable ({counts['error']})"
    parts = [
        f"{agent} {sum(modes.values())} (" + ", ".join(f"{m} {n}" for m, n in modes.items()) + ")"
        for agent, modes in counts["by_agent"].items()
    ]
    text = f"{where}: {'; '.join(parts) if parts else 'none'}"
    if counts["unreadable"]:
        text += f"; {counts['unreadable']} line(s) not readable"
    return text


def _sheet_sha256(record: Mapping[str, Any]) -> Any:
    """The SHA-256 of the user sheet that an invocation was given (the launcher record's
    :data:`SHEET_LIMITS`; None where none was given): a resume with another sheet, or with
    none, is not the same command (119.5, point 6)."""
    sheet = record.get(SHEET_LIMITS)
    return sheet.get("sha256") if isinstance(sheet, Mapping) else None


def _sheet_lines(launchers: Sequence[Mapping[str, Any]]) -> list[str]:
    """The user sheet's limits as the last invocation's launcher recorded them, those not
    applied with why (119.5, point 6): one line, information printed whether item 7 passes
    or fails, never a problem. Where the last launcher record holds the key with null (no sheet
    given to the search), one line says so, as a bench base cannot tell whether its case's
    sheet gives a limit (the judge's j_launch-4; 121.2, item 5; 133.4, item 4 (a)). No line
    for a launcher record from before the key."""
    last = launchers[-1] if launchers else {}
    record = last.get(SHEET_LIMITS) if isinstance(last, Mapping) else None
    if record is None and isinstance(last, Mapping) and SHEET_LIMITS in last:
        return [
            "the user sheet: none given to the search (where the plain base holds no "
            "handover.json, this check cannot tell whether the case's sheet gives a limit; "
            "121.2, item 5)"
        ]
    if not isinstance(record, Mapping):
        return []
    applied = [
        f"{a.get('limit')} at {len(a.get('beds') or {})} bed outlet(s)"
        for a in record.get("applied") or ()
        if isinstance(a, Mapping)
    ]
    missing = [
        f"{n.get('limit') or 'the sheet'} ({n.get('why')})"
        for n in record.get("not_applied") or ()
        if isinstance(n, Mapping)
    ]
    return [
        f"the user sheet's limits (SHA-256 {record.get('sha256')}): applied "
        f"{', '.join(applied) or 'none'}; not applied: {'; '.join(missing) or 'none'}"
    ]


ITEMS: tuple[tuple[int, Callable[..., Result]], ...] = (
    (1, _item1),
    (2, _item2),
    (3, _item3),
    (4, _item4),
    (5, _item5),
    (6, _item6),
    (7, _item7),
    (8, _item8),
)


# -- the hash chain between the chain run and the search run (STRUCTURE.md, 3.3) -------------

DEC7 = "origin/sprint/dec7"
NOT_DEC7 = "not a commit of sprint/dec7"
FREEZE_FILE = "docs/optimization/sprint/FREEZE.md"
FREEZE_TABLE = "Inputs of development cases written by the custodian"
"""The one table of FREEZE.md that this module reads (brief A-S1, intake, task 4): the
rows of the custodian's inputs of the development cases; never a section of a test."""
STRUCTURE_FILE = "docs/optimization/sprint/STRUCTURE.md"
BENCH_SECTION = "## 10 The bench list"
OUTSIDE_RULE = re.compile(r"and outside `([^`]+/)`(?: \(the crop image `([^`]+)` for `--image` excepted\))?")
"""STRUCTURE.md 3.3, point 3: the folder outside the bench list in which no input may lie,
and the one image in it that ``--image`` may name."""
AUDIT_RECORD = re.compile(r"`(audit/[^`/]+\.json)`")
TOKEN_LIST = re.compile(r"`(tools/[^`]+\.txt)`[^`]*? holds two classes of tokens")
"""The audit's file names, as section 10 of STRUCTURE.md gives them at the run's commit:
the bench paths, the folder rule and these names are all read from the rules of the run's
own commit, so this module names no case, no bench path and no audit file."""
CHAIN_AGENTS = ("basis", "builder")
"""The chain's agents whose fallback fails a run of record (STRUCTURE.md 3.3, point 4); a
fallback of the reviewer is printed and does not fail."""
SEARCH_INPUTS = (("workbook", "--workbook"), ("variables", "--variables"), ("plain_base", "--base"))
"""The search's own input paths, as each invocation's launcher record keeps them (its key and
the flag that gave it): held against the bench list as the chain's inputs are (amendment 22,
22.8, item 9, R37)."""
SHEET_FILES = ("answers", "reactions", "workbook")
SHEET_INPUTS = ("answers", "reactions", "source sheet", "workbook")
WORKBOOK_KEYS = ("scope", "item", "item_or_service")
"""The key columns of the workbook's tables (USER_SHEET.md, section 1, rule 3)."""
GENERAL_SCOPE_NAME = "GENERIC_SCOPE"
"""The settings loader's constant that holds the general scope's value
(``settings.capex_inputs``, A-S2's; amendment 23, R50). In every run of record, whatever
its case, a workbook row of any other scope fails link 2; where the loader names no such
constant, every scoped row fails."""
STAGE_RESULTS = (
    ("basis", "basis_block.json"),
    ("d0", "d0_record.json"),
    ("loop", "loop_result.json"),
    ("accept", "acceptance.json"),
)
"""Each stage's result file: "complete" means that it exists (STRUCTURE.md, 3.1)."""
UNUSED_KEY = "answers_unused"
"""The key of the judged build's ``loop_result.json`` that B-S1's loop writes (amendment 26,
26.4, item 7): one entry ``{"id", "reason"}`` for each answer of the sheet that no slot holds,
no derived entry names and no accepted proposal cites. It stops nothing; record_check prints
it after the links (:func:`_unused_line`)."""
FORK_CASES = Path("fork") / "outputs"
UNIT_VIEW = Path("fork") / "logs" / "step7_unit_view.json"
TOPOLOGY = Path("fork") / "logs" / "step9_topology.json"
BUILD_SCRIPT = FORK_CASES / "hysys_combined_latest.py"
BLOCK_FORK_FILES = (
    ("unit_view_sha256", UNIT_VIEW),
    ("topology_sha256", TOPOLOGY),
    ("fork_input_sha256", Path("fork") / "fork_input.json"),
    ("build_script_sha256", BUILD_SCRIPT),
)
"""The fork's files that the basis block's ``inputs`` names (STRUCTURE.md 4.3; the names
as B-S2 writes them): each, when named, must hash to the file (null: no such file)."""
_HEX = re.compile(r"\b[0-9a-f]{64}\b")


def _sha(path: Any) -> str | None:
    return _sha256(Path(path)) if path is not None and Path(path).is_file() else None


def _json_or(path: Path | None, default: Any = None) -> Any:
    if path is None:
        return default
    try:
        return _json(path)
    except (OSError, ValueError):
        return default


def _lines_or(path: Path) -> list[dict[str, Any]]:
    try:
        return _lines(path)
    except (OSError, ValueError):
        return []


def _greatest_run(stage_dir: Path, last_file: str) -> Path | None:
    """The complete result with the greatest run id (STRUCTURE.md, 3.1): run ids sort by
    their names; folder times are never used."""
    if not stage_dir.is_dir():
        return None
    runs = sorted((p for p in stage_dir.iterdir() if p.is_dir()), key=lambda p: p.name, reverse=True)
    return next((p for p in runs if (p / last_file).is_file()), None)


def table_hashes(text: str, title: str) -> set[str]:
    """The SHA-256 values of the one table that follows the line holding ``title``."""
    lines = text.splitlines()
    start = next((i for i, line in enumerate(lines) if title in line), None)
    if start is None:
        return set()
    found: set[str] = set()
    in_table = False
    for line in lines[start + 1 :]:
        if line.startswith("|"):
            in_table = True
            found |= set(_HEX.findall(line))
        elif in_table or line.startswith("#"):
            break
    return found


def bench_paths(structure_text: str) -> list[str]:
    """The paths of the first table of STRUCTURE.md's bench list (section 10): the folders
    and files that the chain never reads. A path is a folder (ending in ``/``) or a file
    (its last part has an extension); anything else in a cell, such as a branch name, is
    not a path. A bare file name lies in the folder of the path named before it."""
    lines = structure_text.splitlines()
    start = next((i for i, line in enumerate(lines) if line.startswith(BENCH_SECTION)), None)
    if start is None:
        return []
    paths: list[str] = []
    in_table = False
    for line in lines[start + 1 :]:
        if line.startswith("|"):
            in_table = True
            folder = ""
            for item in re.findall(r"`([^`]+)`", line.split("|")[1]):
                item = item.strip()
                last = item.rstrip("/").rsplit("/", 1)[-1]
                if "/" in item and (item.endswith("/") or "." in last.lstrip(".")):
                    paths.append(item)
                    folder = item if item.endswith("/") else item.rsplit("/", 1)[0] + "/"
                elif "/" not in item and folder and "." in item.lstrip("."):
                    paths.append(folder + item)
        elif in_table:
            break
    return paths


def _section10(structure_text: str) -> str:
    start = structure_text.find(BENCH_SECTION)
    if start < 0:
        return ""
    end = structure_text.find("\n## ", start + len(BENCH_SECTION))
    return structure_text[start:] if end < 0 else structure_text[start:end]


def _under(path: str, bench: str) -> bool:
    """Whether ``path`` (absolute or relative) lies at or under the repository path
    ``bench``."""
    normal = path.replace("\\", "/").lower().rstrip("/")
    target = bench.replace("\\", "/").lower().rstrip("/")
    return f"/{target}/" in f"/{normal}/" or normal == target


def _tag_like(value: str) -> bool:
    return any(ch.isdigit() for ch in value)


class ChainRun:
    """The files of the chain run that ``record_check`` reads (read only; a missing file
    reads as empty, and the link that needs it fails)."""

    def __init__(self, run: Path) -> None:
        self.run = r = Path(run)
        self.base = r / "base"
        self.command = _json_or(r / "run_case_command.json", {}) or {}
        self.status = _lines_or(r / "status.jsonl")
        self.freeze = (r / "freeze_check.txt").read_text(encoding="utf-8") if (r / "freeze_check.txt").is_file() else ""
        self.fork_input = _json_or(r / "fork" / "fork_input.json", {}) or {}
        self.handover = _json_or(self.base / "handover.json", {}) or {}
        self.acceptance = _json_or(self.base / "acceptance.json", {}) or {}
        self.index = _json_or(self.base / "plain_base.json", {}) or {}
        self.dirs: dict[str, Path | None] = {}
        for stage, last in STAGE_RESULTS:
            self.dirs[stage] = _greatest_run(r / stage, last)
        build = (self.acceptance.get("inputs") or {}).get("build_run_id")
        self.dirs["loop"] = r / "loop" / str(build) if build else None  # the build the checker judged
        accepted = _sha(self.base / "acceptance.json")
        self.dirs["accept"] = next(
            (
                p
                for p in sorted((r / "accept").glob("*"), key=lambda p: p.name, reverse=True)
                if accepted is not None and _sha(p / "acceptance.json") == accepted
            ),
            None,
        )
        self.basis = _json_or(self._file("basis", "basis_block.json"), {}) or {}
        self.d0 = _json_or(self._file("d0", "d0_record.json"), {}) or {}
        self.tries = _lines_or(r / "agents" / "llm_calls.jsonl")

    def _file(self, stage: str, name: str) -> Path | None:
        folder = self.dirs.get(stage)
        return folder / name if folder is not None else None

    def input_path(self, name: str) -> Path | None:
        entry = (self.command.get("inputs") or {}).get(name)
        path = entry.get("path") if isinstance(entry, Mapping) else None
        return Path(path) if path else None

    @property
    def commit(self) -> str:
        return str(self.command.get("commit") or "")

    def code_folder(self) -> str | None:
        """The chain's code folder: the parent of the folder of the package file that
        ``run_case_command.json`` records (:data:`CODE_PACKAGE_KEY`, ``.../sketch2sim/
        __init__.py``); None where it records none, or another file."""
        value = self.command.get(CODE_PACKAGE_KEY)
        parts = _parts(value) if isinstance(value, str) else []
        if len(parts) < 3 or [p.casefold() for p in parts[-2:]] != ["sketch2sim", "__init__.py"]:
            return None
        return str(PureWindowsPath(value).parent.parent)


def _link(number: Any, name: str, problems: Sequence[str], notes: Sequence[str] = ()) -> dict[str, Any]:
    return {
        "link": number,
        "name": name,
        "status": FAIL if problems else PASS,
        "details": list(problems) or list(notes),
    }


def _git_text(git: Callable[[Sequence[str]], tuple[int, str]], commit: str, path: str) -> str | None:
    if not commit:
        return None
    code, text = git(["show", f"{commit}:{path}"])
    return text if code == 0 else None


# -- the chain's recorded inputs, read from git at the chain's commit (amendment 136, 136.1,
# item 5) ----------------------------------------------------------------------------------

CODE_PACKAGE_KEY = "sketch2sim_file"
"""``run_case_command.json``'s key for the package file that the chain ran
(``sketch2sim.__file__``): the parent of its folder is the chain's code folder."""
STORED_FORM = "the stored form"
"""The one form of an input read from git that counts (amendment 137, 137.6, item 7): its bytes
as git stores them at the chain's commit."""
AS_IT_IS = "the file as it is"
NOT_A_FILE = "is not a file on this machine: not hashed (135.3, item 3)"
"""The words for a recorded path with no file on this machine (the readers' l_launch-6; 137.6,
item 5), in place of the words of a hash difference."""


@dataclass(frozen=True)
class InputBytes:
    """The bytes of one recorded input of the chain run and where they came from: ``sha256`` is
    the SHA-256 of ``data`` in ``form`` (the stored form, read from git, or the file as it is);
    ``shown`` names the bytes in a line (the commit and the path in git, or the file's path);
    ``local`` is the file at the recorded path, where the bytes are read from a file;
    ``problem`` says why there are no bytes, and then the link that needs them fails."""

    where: str
    file_name: str
    shown: str = ""
    form: str = STORED_FORM
    sha256: str | None = None
    data: bytes | None = None
    local: Path | None = None
    problem: str | None = None


class ChainInputs:
    """The recorded inputs of a chain run, each read once (amendment 136, 136.1, item 5, as
    amendment 137, 137.6, item 7, changes it). For a chain run of kind development, each input
    is read from git at the chain's commit, at its path inside the chain's code folder, as bytes
    and never through a text decoding, and never from the recorded absolute path: the line of
    each link says the commit and the path, and an input outside that folder, a commit that the
    local repository does not hold or a path that the commit does not hold is a problem, with
    no other file hashed in its place. Only the stored form counts, for every input: where a
    recorded SHA-256 differs from it, the line says so and the link fails with its problem
    line. A chain run of any other kind (a test's) keeps the recorded paths, as its inputs are
    no files of the repository; a path with no file there is a problem (l_launch-6)."""

    def __init__(
        self,
        chain: ChainRun,
        git: Callable[[Sequence[str]], tuple[int, str]],
        git_bytes: Callable[[Sequence[str]], tuple[int, bytes]] | None = None,
    ) -> None:
        self.chain, self.git = chain, git
        self.git_bytes = git_bytes or _no_git_bytes
        self._read: dict[str, InputBytes | None] = {}

    def get(self, name: str) -> InputBytes | None:
        """The input's bytes; None where ``run_case_command.json`` records no such input."""
        if name not in self._read:
            entry = (self.chain.command.get("inputs") or {}).get(name)
            path = entry.get("path") if isinstance(entry, Mapping) else None
            if not isinstance(path, str) or not path.strip():
                self._read[name] = None
            elif self.chain.command.get("kind") == "development":
                self._read[name] = self._from_git(path)
            else:
                self._read[name] = _from_path(path)
        return self._read[name]

    def held(self, name: str, wanted: Collection[Any]) -> tuple[str | None, list[str], list[str]]:
        """The input's SHA-256 to hold against the record (None without bytes), the line that
        says where its bytes came from and whether they match one of ``wanted``, and the
        problem lines."""
        got = self.get(name)
        if got is None:
            return None, [], []
        if got.problem is not None:
            return None, [], [f"{name}: {got.problem}"]
        matched = "matches" if got.sha256 in wanted else "does not match"
        return got.sha256, [f"{name}: {got.where}; {got.form} {matched}"], []

    def _from_git(self, path: str) -> InputBytes:
        chain, name = self.chain, _file_name(path)
        commit, folder = chain.commit, chain.code_folder()
        nothing = "nothing is read in its place (136.1, item 5)"
        if not commit:
            return InputBytes(path, name, problem=f"run_case_command.json records no commit: {nothing}")
        if folder is None:
            return InputBytes(
                path,
                name,
                problem=f"run_case_command.json records no {CODE_PACKAGE_KEY} (.../sketch2sim/__init__.py), "
                f"so the chain's code folder is not known: {nothing}",
            )
        rel = _inside(path, folder)
        if rel is None:
            return InputBytes(path, name, problem=f"{path} lies outside the chain's code folder {folder}: {nothing}")
        where = f"read from git at {commit[:12]}:{rel}"
        if self.git(["cat-file", "-e", f"{commit}^{{commit}}"])[0] != 0:
            return InputBytes(where, name, problem=f"the local repository does not hold the chain's commit {commit}: {nothing}")
        code, kind = self.git(["cat-file", "-t", f"{commit}:{rel}"])
        if code != 0 or kind.strip() != "blob":
            return InputBytes(where, name, problem=f"the chain's commit {commit[:12]} holds no file {rel}: {nothing}")
        code, data = self.git_bytes(["cat-file", "blob", f"{commit}:{rel}"])
        if code != 0 or not isinstance(data, bytes):
            return InputBytes(where, name, problem=f"git gave no bytes of {rel} at {commit[:12]} (exit {code})")
        return InputBytes(where, name, f"{commit[:12]}:{rel}", STORED_FORM, hashlib.sha256(data).hexdigest(), data)


def _from_path(path: str) -> InputBytes:
    """The bytes at the recorded path (a chain run of kind test, or of a kind that the record
    line refuses): the file as it is. A path with no file on this machine is a problem in the
    readers' words (l_launch-6), never the words of a hash difference."""
    file = Path(path)
    where = f"the file at the recorded path {path}"
    if not file.is_file():
        return InputBytes(where, file.name, path, AS_IT_IS, local=file, problem=f"{path} {NOT_A_FILE}")
    data = file.read_bytes()
    return InputBytes(where, file.name, path, AS_IT_IS, hashlib.sha256(data).hexdigest(), data, file)


def _parts(path: str) -> list[str]:
    return [part for part in path.replace("\\", "/").split("/") if part not in ("", ".")]


def _absolute(path: str) -> bool:
    return PureWindowsPath(path).is_absolute() or PurePosixPath(path.replace("\\", "/")).is_absolute()


def _inside(path: str, folder: str) -> str | None:
    """The part of ``path`` below ``folder``, with forward slashes and the case as recorded
    (git's paths keep their case); None where ``path`` does not lie inside ``folder``. Both
    are compared as Windows paths: absolute, either slash, the case of each part ignored."""
    if not (_absolute(path) and _absolute(folder)):
        return None
    inner, outer = _parts(path), _parts(folder)
    if not outer or len(inner) <= len(outer) or ".." in inner:
        return None
    if [p.casefold() for p in inner[: len(outer)]] != [p.casefold() for p in outer]:
        return None
    return "/".join(inner[len(outer) :])


def _file_name(path: str) -> str:
    parts = _parts(path)
    return parts[-1] if parts else path


# -- the fold of a drawn reflux return, worked out again (amendment 20, 20.2.2, point 10) ----

FOLD_FILE = "fold_record.json"
D0_DRIVER = "d0_driver_{run_id}.json"
FOLD_COLUMNS = frozenset({"distillation"})
"""The fork template's column type (``TYPES[...][0]`` of the build script)."""
FOLD_TEES = frozenset({"teeop"})
FOLD_WAY = frozenset({"pumpop", "valveop", "mixerop"})
"""The only units that may lie between a column's distillate and the tee of a folded return,
each with one inlet and one outlet (:func:`_return_of` traces no other): a pump, a valve or
a mixer (20.2.2, point 2 (c), as amendment 24, 24.2, item 4, reads it; the fork renders a
drawn junction that splits as such a mixer followed by its normaliser's tee)."""
FOLD_STAGE = 1
TOP_ROLES = ("distillate", "overhead_vapour")
FOLDED_ROLE = "distillate"
BOTTOM_ROLE = "bottoms"
HEATERS = frozenset({"heaterop"})
NOT_REPRODUCED = "fold not reproduced"
ATTEMPT = "_attempt"
"""The mark of an attempt's case that the fork keeps beside its final case."""
PROMPT_AUDIT = "prompt_audit.txt"
"""The chain run's prompt audit (C-R's ``tools/sprint/run_case.py``); its result line is
its last line that begins with ``result: `` (amendment 21A, 21A.6, R12 (b))."""
PROMPT_AUDIT_READ = "prompt_audit_read"
"""The key of the link ``prompt audit`` in ``record_check.json`` when the command names the
amendment that has read the hit lines of the chain run's prompt audit
(``--prompt-audit-read``; amendment 155, 155.2, item 2 (d)): ``amendment``, a whole number,
and ``sha256``, the 64 hex digits of the file that it read. Without the flag the key is
absent, never null."""


def prompt_audit_read_value(text: str) -> tuple[int, str]:
    """The value of ``--prompt-audit-read`` (155.2, item 2 (a)): a whole amendment number, a
    colon and the 64 hex digits of the SHA-256 of the ``prompt_audit.txt`` that the
    amendment read, upper case read as lower case. Anything else is refused with
    ``argparse.ArgumentTypeError``, which the parser turns into a usage error (exit 2)."""
    match = re.fullmatch(r"([1-9][0-9]*):([0-9A-Fa-f]{64})", text)
    if match is None:
        raise argparse.ArgumentTypeError(
            "takes N:SHA256, a whole amendment number, a colon and the 64 hex digits of the "
            f"SHA-256 of the prompt_audit.txt that it read, not {text!r}"
        )
    return int(match.group(1)), match.group(2).lower()


GATE_FILES = ("gate_inputs.json", "gate_record.json")
"""The checker's gate files, which ``base/`` holds as byte copies of the accept folder's
(``ACCEPTANCE.md``, line 59; amendment 21A, 21A.6, R7 (3))."""
UNRECORDED = "unrecorded files in fork/outputs"
BUILD_HELPERS: dict[str, tuple[str, ...]] = {
    "add_unit": ("key", "name", "type_names"),
    "add_stream": ("key", "name"),
    "connect": ("unit_key", "stream_key", "role"),
    "connect_column_feed": ("unit_key", "stream_key", "stage", "position"),
    "connect_column_product": ("unit_key", "stream_key", "role", "stage", "phase"),
}
"""The fork template's build helpers that the fold reads, with their parameters in order
(``sketch2sim/instructions/hysys_template_base.py``): a call's arguments are bound to these
names by position and by keyword."""


@dataclass
class FoldBuild:
    """What record_check reads of the fork's build script for the fold: each unit's type,
    each stream's name, the connections, each column's feeds with their place (stage,
    position) and each column's products with their roles."""

    types: dict[str, str]
    names: dict[str, str]
    connections: list[tuple[str, str, str]]
    feeds: dict[str, list[tuple[str, dict[str, Any]]]]
    products: dict[str, dict[str, str]]

    def inlets(self, unit: str) -> list[str]:
        return [s for u, s, role in self.connections if u == unit and role.endswith("_in")]

    def outlets(self, unit: str) -> list[str]:
        return [s for u, s, role in self.connections if u == unit and not role.endswith("_in")]

    def producer(self, stream: str) -> str | None:
        for unit, s, role in self.connections:
            if s == stream and not role.endswith("_in"):
                return unit
        return next((c for c, made in self.products.items() if stream in made), None)

    def column(self, unit: str) -> bool:
        return self.types.get(unit) in FOLD_COLUMNS or unit in self.products


def read_fold_build(script: Path) -> FoldBuild:
    """The fork's generated script, read by record_check's own code (it is never run, and
    nothing of ``spec_loop`` is imported for it): the module-level calls of the template's
    build helpers, as :data:`BUILD_HELPERS` binds them. A call that it cannot read raises
    ``ValueError``."""
    tree = ast.parse(Path(script).read_text(encoding="utf-8"))
    kinds: dict[str, list[Any]] = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "TYPES" for t in node.targets):
            kinds = {str(k): list(v) for k, v in ast.literal_eval(node.value).items()}
    build = FoldBuild({}, {}, [], {}, {})
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        for call in (n for n in ast.walk(node) if isinstance(n, ast.Call)):
            helper = call.func.id if isinstance(call.func, ast.Name) else None
            if helper not in BUILD_HELPERS:
                continue
            names = BUILD_HELPERS[helper]
            if len(call.args) > len(names) or any(k.arg not in names for k in call.keywords):
                raise ValueError(f"line {call.lineno}: {helper} with arguments record_check cannot bind")
            bound = {**dict(zip(names, call.args)), **{str(k.arg): k.value for k in call.keywords}}
            if helper == "add_unit":
                given = bound["type_names"]
                if isinstance(given, ast.Subscript) and isinstance(given.value, ast.Name) and given.value.id == "TYPES":
                    listed = kinds.get(ast.literal_eval(given.slice)) or [None]
                else:
                    listed = list(ast.literal_eval(given)) or [None]
                build.types[ast.literal_eval(bound["key"])] = str(listed[0])
                continue
            value = {k: ast.literal_eval(v) for k, v in bound.items()}
            if helper == "add_stream":
                build.names[value["key"]] = value["name"]
            elif helper == "connect":
                build.connections.append((value["unit_key"], value["stream_key"], value["role"]))
            elif helper == "connect_column_feed":
                place = {"stage": value.get("stage"), "position": value.get("position")}
                build.feeds.setdefault(value["unit_key"], []).append((value["stream_key"], place))
            else:
                build.products.setdefault(value["unit_key"], {})[value["stream_key"]] = value["role"]
    return build


def _return_of(build: FoldBuild, column: str, feed: str, place: Mapping[str, Any]) -> dict[str, Any] | None:
    """The way from a column's feed back to a product of the same column, when the feed is a
    drawn return; else None. Upstream through units that are not columns and have one inlet:
    the first tee met is the way's tee (any number of outlets); every other unit has one
    outlet. A way to the top needs a tee; a way to the bottoms a tee or a heater."""
    products = build.products.get(column, {})
    stream, tee, tee_outlet = feed, None, None
    near: list[str] = []
    far: list[str] = []
    seen = {feed}
    while stream not in products:
        unit = build.producer(stream)
        if unit is None or unit not in build.types or build.column(unit):
            return None
        inlets = build.inlets(unit)
        if len(inlets) != 1:
            return None
        if build.types[unit] in FOLD_TEES and tee is None:
            tee, tee_outlet = unit, stream
        elif len(build.outlets(unit)) != 1:
            return None
        else:
            (near if tee is None else far).append(unit)
        stream = inlets[0]
        if stream in seen:
            return None
        seen.add(stream)
    role = products[stream]
    heater = any(build.types[u] in HEATERS for u in near)
    if not ((role in TOP_ROLES and tee) or (role == BOTTOM_ROLE and (tee or heater))):
        return None
    return {
        "column": column, "returned": feed, "role": role, "tee": tee, "tee_outlet": tee_outlet,
        "after": near if tee else [], "via": far if tee else near, "place": dict(place),
    }


def refold(build: FoldBuild, unit_view: Any, topology: Any) -> tuple[Any, Any, list[tuple[str, str]], list[str]]:
    """The fold of the rule of amendment 20, 20.2.2, point 2, worked out by record_check's own
    code: copies of step 7 and step 9 without each returned stream that the rule folds, the
    folds (column, returned stream) and every return found that the rule does not fold, with
    its reason. A folded return enters its column on tray stage 1 (no position); a tee with
    one inlet makes it directly; the tee's inlet comes from the same column's distillate,
    directly or through pumps, valves and mixers, each with one inlet and one outlet
    (amendment 24, 24.2, item 4); the tee has another
    outlet and makes no other return. Not worked out again: the stop on an answer with origin
    ``user_added`` (a stage d0 that met it wrote no fold)."""
    ways = [
        way
        for column, feeds in build.feeds.items()
        for feed, place in feeds
        if (way := _return_of(build, column, feed, place)) is not None
    ]
    tees = Counter(w["tee"] for w in ways if w["tee"])
    view, topo = json.loads(json.dumps(unit_view)), json.loads(json.dumps(topology))
    folds: list[tuple[str, str]] = []
    unfolded: list[str] = []
    for way in ways:
        reason = None
        if way["role"] == BOTTOM_ROLE:
            reason = "a boil-up return"
        elif way["role"] != FOLDED_ROLE:
            reason = "the overhead vapour"
        elif way["after"]:
            reason = "a unit between the tee and the column"
        elif any(build.types[u] not in FOLD_WAY for u in way["via"]):
            reason = "a unit on the way that is not a pump or a valve, or a mixer with one inlet and one outlet"
        elif way["place"].get("position") is not None:
            reason = "it enters by a position"
        elif way["place"].get("stage") != FOLD_STAGE:
            reason = "it enters on another stage than 1"
        elif not [s for s in build.outlets(way["tee"]) if s != way["tee_outlet"]]:
            reason = "the tee has no other outlet"
        elif tees[way["tee"]] > 1:
            reason = "one tee makes two returns"
        if reason:
            unfolded.append(f"{way['column']} <- {way['returned']} ({reason})")
            continue
        key, tee, column = way["returned"], way["tee"], way["column"]
        units = {str(u.get("unit_id")): u for u in view["units_unit_view"]}
        for unit, side in ((tee, "streams_out"), (column, "streams_in")):
            units[unit][side] = [e for e in units[unit][side] if str(e.get("id")) != key]
        for unit, side in ((tee, "products"), (column, "feeds")):
            topo["units"][unit][side].remove(build.names[key])
        folds.append((column, key))
    return view, topo, folds, unfolded


def recorded_fold(chain: ChainRun, name: str) -> bool:
    """Whether a subfolder ``fold_<run id>`` of ``fork/outputs`` is the fold folder of a d0
    run that ``status.jsonl`` records and whose own ``d0_driver_<run id>.json`` names it (an
    earlier attempt of stage d0, which writes its fold folder before its HYSYS steps)."""
    if not name.startswith("fold_"):
        return False
    run_id = name[len("fold_"):]
    ran = {str(line.get("run_id")) for line in chain.status if line.get("stage") == "d0"}
    driver = _json_or(chain.run / D0_DRIVER.format(run_id=run_id), {})
    fold = driver.get("fold") if isinstance(driver, Mapping) else None
    folder = str((fold or {}).get("folder") or "").replace("\\", "/") if isinstance(fold, Mapping) else ""
    return run_id in ran and folder == (FORK_CASES / name).as_posix()


def fold_problems(chain: ChainRun, fold: Mapping[str, Any], run_id: str) -> list[str]:
    """Link 3 where ``d0_driver_<run_id>.json`` names a fold (20.2.2, point 10): (i) the
    fork's case, step 7 and step 9 hash to the record's ``original`` entries; (ii) the three
    folded copies hash to ``d0_record.json``'s ``inputs.hashes`` and to the record's
    ``folded`` entries, and ``case_path`` names the copy; (iii) the fold, worked out again
    from the fork's files by :func:`refold`, gives the folded copies (as parsed JSON)."""
    problems: list[str] = []
    folder = FORK_CASES / f"fold_{run_id}"
    if str(fold.get("folder") or "").replace("\\", "/") != folder.as_posix():
        problems.append(f"the fold record's folder is {fold.get('folder')!r}, not {folder.as_posix()}")
    hashes = fold.get("hashes") or {}
    original, folded = hashes.get("original") or {}, hashes.get("folded") or {}
    # the fork's executor keeps each attempt as <case>_attemptN.hsc and copies the
    # successful one to <case>.hsc (agent_utils._keep_successful_case): the final case
    cases = sorted(p for p in (chain.run / FORK_CASES).glob("*.hsc") if ATTEMPT not in p.stem)
    if len(cases) != 1:
        problems.append(f"{len(cases)} built cases in {FORK_CASES.as_posix()}/, not one")
    case = cases[0] if cases else None
    fork_files = (("case", case), (UNIT_VIEW.name, chain.run / UNIT_VIEW), (TOPOLOGY.name, chain.run / TOPOLOGY))
    for key, path in fork_files:
        if path is None or original.get(key) != _sha(path):
            problems.append(f"the fold record's hashes.original.{key} is not the fork's file")
    inputs = chain.d0.get("inputs") or {}
    d0_hashes = inputs.get("hashes") or {}
    copies = (
        ("case", "case", None if case is None else chain.run / folder / case.name),
        ("unit_view", UNIT_VIEW.name, chain.run / folder / UNIT_VIEW.name),
        ("topology", TOPOLOGY.name, chain.run / folder / TOPOLOGY.name),
    )
    for d0_key, record_key, path in copies:
        digest = _sha(path)
        if digest is None:
            problems.append(f"no folded copy {record_key} in {folder.as_posix()}/")
        elif d0_hashes.get(d0_key) != digest:
            problems.append(f"d0_record.json: inputs.hashes.{d0_key} is not the folded copy's")
        elif folded.get(record_key) != digest:
            problems.append(f"the fold record's hashes.folded.{record_key} is not the folded copy's")
    named = PureWindowsPath(str(inputs.get("case_path") or "")).parts[-2:]
    if case is not None and named != (folder.name, case.name):
        problems.append(f"d0_record.json: inputs.case_path does not name {folder.name}/{case.name}")
    if _json_or(chain.run / folder / FOLD_FILE) != json.loads(json.dumps(fold)):
        problems.append(f"{FOLD_FILE} is not the block fold of {D0_DRIVER.format(run_id=run_id)}")
    if fold.get("not_folded"):
        problems.append("the fold record lists returns not folded, and stage d0 went on")
    try:
        view, topo, folds, unfolded = refold(
            read_fold_build(chain.run / BUILD_SCRIPT), _json(chain.run / UNIT_VIEW), _json(chain.run / TOPOLOGY)
        )
    except (OSError, ValueError, KeyError, TypeError, SyntaxError) as error:
        return problems + [f"{NOT_REPRODUCED}: {type(error).__name__}: {error}"]
    recorded = sorted((str(f.get("column")), str(f.get("returned"))) for f in fold.get("folds") or () if isinstance(f, Mapping))
    if unfolded:
        problems.append(f"{NOT_REPRODUCED}: returns that the rule does not fold: {'; '.join(unfolded)}")
    if recorded != sorted(folds):
        problems.append(f"{NOT_REPRODUCED}: the record folds {recorded}, the rule {sorted(folds)}")
    if view != _json_or(chain.run / folder / UNIT_VIEW.name) or topo != _json_or(chain.run / folder / TOPOLOGY.name):
        problems.append(
            f"{NOT_REPRODUCED}: the folded step 7 and step 9 are not the fork's without the returned "
            "stream(s) that the rule folds"
        )
    return problems


def chain_links(
    f: "Folder",
    chain: ChainRun,
    git: Callable[[Sequence[str]], tuple[int, str]],
    git_bytes: Callable[[Sequence[str]], tuple[int, bytes]] | None = None,
    prompt_audit_read: tuple[int, str] | None = None,
) -> list[dict[str, Any]]:
    """The lines of STRUCTURE.md 3.3, points 2 to 5: one per link, then the run ids, the
    record of the inputs, the chain run as a run of record and the two audits. The chain's
    recorded inputs are read as :class:`ChainInputs` reads them (136.1, item 5).
    ``prompt_audit_read`` is ``--prompt-audit-read``'s amendment and SHA-256 (155.2, item 2)."""
    from sketch2sim.optim import plain_base as pb
    from sketch2sim.optim.completion_run import read_block

    inputs = ChainInputs(chain, git, git_bytes)
    out: list[dict[str, Any]] = []
    launcher = f.launchers[-1] if f.launchers else {}
    handover, acceptance, index = chain.handover, chain.acceptance, chain.index
    taken = acceptance.get("inputs") or {}
    note_chain = handover.get("chain") or {}
    sheet = note_chain.get("user_sheet") or {}
    structure = _git_text(git, chain.commit, STRUCTURE_FILE) or ""

    # links 10, 8 and 7, with the producer (point 2)
    problems = []
    if launcher.get("plain_base_sha256") != _sha(chain.base / "plain_base.json"):
        problems.append("plain_base.json is not the folder the search ran on (run_manifest.json)")
    if launcher.get("base_sha256") != _sha(chain.base / "base.hsc"):
        problems.append("base.hsc is not the case the search ran on (run_manifest.json)")
    out.append(_link(10, "the search ran on this base folder", problems))
    try:
        pb.check_folder(chain.base)
        problems = []
    except pb.PlainBaseError as error:
        problems = [f"plain_base check: {p}" for p in error.problems]
    out.append(_link(8, "the base folder's files hash to plain_base.json", problems))
    problems = []
    if acceptance.get("accepted") is not True:
        problems.append("acceptance.json does not read accepted: true")
    if (acceptance.get("case") or {}).get("sha256") != (index.get("base") or {}).get("sha256"):
        problems.append("acceptance.json's case.sha256 is not plain_base.json's base.sha256")
    if taken.get("inputs_check") == "bench":
        problems.append('acceptance.json is a "bench" check of the checker')
    searched = _json_or(Path(str(launcher["plain_base"])) / "plain_base.json", {}) if launcher.get("plain_base") else {}
    stages = {(index.get("producer") or {}).get("stage"), ((searched or {}).get("producer") or {}).get("stage")}
    if "d1" in stages:  # the folder the search ran on, or the chain run's own
        problems.append("producer.stage is 'd1': a bench base")
    elif (index.get("producer") or {}).get("stage") != pb.CHAIN_STAGE:
        problems.append(f"producer.stage is {(index.get('producer') or {}).get('stage')!r}, not {pb.CHAIN_STAGE!r}")
    if chain.dirs.get("accept") is None:
        problems.append("no accept/<run_id>/acceptance.json of which base/acceptance.json is the copy")
    for name in GATE_FILES:  # R7 (3): the checker's own files, never the builder's
        copied, made = _sha(chain.base / name), _sha(chain._file("accept", name))
        if copied is None or copied != made:
            problems.append(f"base/{name} is not a byte copy of accept/<run_id>/{name}")
    out.append(_link(7, "the accepted case is the base, made by the chain", problems))

    # link 1: the drawing (point 3); its line says where its bytes came from (136.1, item 5)
    problems = []
    image = (index.get("image") or {}).get("sha256")
    if not image or f"sha256 {image}" not in chain.freeze:
        problems.append("freeze_check.txt names another drawing than plain_base.json")
    if (chain.fork_input.get("image") or {}).get("sha256") != image:
        problems.append("fork/fork_input.json names another drawing than plain_base.json")
    digest, where, unread = inputs.held("image", {image})
    problems += unread
    if not unread and digest != image:
        problems.append("the drawing that run_case_command.json names does not hash to plain_base.json's image.sha256")
    out.append(_link(1, "the drawing", problems + where if problems else [], where))

    # link 2: the user sheet, in each record that names a file of it
    problems, notes = [], []
    block_inputs = chain.basis.get("inputs") or {}
    for name in SHEET_FILES:
        recorded = sheet.get(f"{name}_sha256")
        digest, where, unread = inputs.held(name, {recorded})
        problems += unread
        notes += where
        if not unread and digest != recorded:
            problems.append(f"{name}: the file does not hash to handover.json's chain.user_sheet entry")
        if name != "workbook" and block_inputs.get(f"{name}_sha256") != recorded:
            problems.append(f"{name}: basis_block.json's inputs.{name}_sha256 names another file")
        if f"{name}_sha256" in taken and taken.get(f"{name}_sha256") != recorded:
            problems.append(f"{name}: acceptance.json names another file")
    # the search was given the sheet that the hand-over note names, or none where it names
    # none (amendment 126, item 1): never a constant of the profile in item 1's want
    named = sheet.get("reactions_sha256")
    for n, record in enumerate(f.launchers, 1):
        if _sheet_sha256(record) != named:
            given = (  # the readers' e_launch-5: an older launcher named as such
                f"run_manifest.json sheet_limits.sha256 {_sheet_sha256(record)}"
                if SHEET_LIMITS in record
                else "run_manifest.json holds no sheet_limits: a launcher record from before the key"
            )
            problems.append(
                f"invocation {n}: the search's user sheet ({given}) is not handover.json's "
                f"chain.user_sheet.reactions_sha256 {named}"
            )
    out.append(_link(2, "the user sheet", problems + notes if problems else [], notes))

    # links 3 to 6 and 12, in the chain run folder
    hashes = (chain.d0.get("inputs") or {}).get("hashes") or {}
    problems, notes = [], []
    d0_run = chain.dirs.get("d0")
    driver = _json_or(chain.run / D0_DRIVER.format(run_id=d0_run.name), {}) if d0_run is not None else {}
    fold = (driver or {}).get("fold") if isinstance(driver, Mapping) else None
    outputs = chain.run / FORK_CASES
    subfolders = sorted(p.name for p in outputs.iterdir() if p.is_dir()) if outputs.is_dir() else []
    folded_copy: dict[str, Path] = {}
    if isinstance(fold, Mapping) and fold.get("folds") and d0_run is not None:
        # the fold of a drawn reflux return (amendment 20, 20.2.2, point 10)
        problems += fold_problems(chain, fold, d0_run.name)
        notes.append(f"fold: {len(fold['folds'])} return(s) folded")
        subfolders = [n for n in subfolders if n != f"fold_{d0_run.name}"]
        folded_copy = {"unit_view": outputs / f"fold_{d0_run.name}" / UNIT_VIEW.name,
                       "topology": outputs / f"fold_{d0_run.name}" / TOPOLOGY.name}
    else:
        for key, rel in (("unit_view", UNIT_VIEW), ("topology", TOPOLOGY)):
            if hashes.get(key) != _sha(chain.run / rel):
                problems.append(f"d0_record.json: inputs.hashes.{key} is not the fork record's {rel.as_posix()}")
        built = {_sha(p) for p in outputs.glob("*.hsc")}
        if not hashes.get("case") or hashes.get("case") not in built:
            problems.append(f"d0_record.json: inputs.hashes.case is not a built case in {FORK_CASES.as_posix()}/")
    subfolders = [n for n in subfolders if not recorded_fold(chain, n)]
    if subfolders:
        problems.append(f"{UNRECORDED}: {', '.join(subfolders)}")
    for key, rel in (("unit_view", UNIT_VIEW), ("topology", TOPOLOGY)):
        allowed = {_sha(chain.run / rel), _sha(folded_copy.get(key))} - {None}
        if f"{key}_sha256" in taken and taken[f"{key}_sha256"] not in (allowed or {None}):
            problems.append(f"acceptance.json: {key}_sha256 is not the fork record's {rel.as_posix()}")
    for key, rel in BLOCK_FORK_FILES:  # the basis block names them too (B-S2's names)
        allowed = {_sha(chain.run / rel), _sha(folded_copy.get(key.removesuffix("_sha256")))} - {None}
        if key in block_inputs and block_inputs[key] not in (allowed or {None}):
            problems.append(f"basis_block.json: inputs.{key} is not the fork record's {rel.as_posix()}")
    out.append(_link(3, "the fork record", problems + notes if problems else [], notes))
    problems = []
    basis_file = chain._file("basis", "basis_block.json")
    try:
        canonical = read_block(chain.basis.get("block") or {}).sha256
    except Exception as error:  # noqa: BLE001 - named in the line
        canonical = None
        problems.append(f"basis_block.json: the block cannot be read ({type(error).__name__}: {error})")
    if canonical is not None and canonical != hashes.get("completion_block"):
        problems.append("d0_record.json was made from another basis block (inputs.hashes.completion_block)")
    if note_chain.get("basis_block_sha256") != _sha(basis_file):
        problems.append("handover.json names another basis_block.json")
    if "basis_block_sha256" not in taken:  # R11, R16: a missing key fails, never skips
        problems.append("acceptance.json names no basis_block_sha256")
    elif taken["basis_block_sha256"] != _sha(basis_file):
        problems.append("acceptance.json names another basis_block.json")
    out.append(_link(4, "the basis block", problems))
    problems = []
    if (chain.d0.get("completed_case") or {}).get("sha256") != _sha(chain._file("d0", "completed.hsc")):
        problems.append("d0/<run_id>/completed.hsc does not hash to the D0 record's completed_case.sha256")
    if "d0_record_sha256" not in taken:  # R11, R16
        problems.append("acceptance.json names no d0_record_sha256")
    elif taken["d0_record_sha256"] != _sha(chain._file("d0", "d0_record.json")):
        problems.append("acceptance.json names another d0_record.json")
    out.append(_link(5, "D0's completed case", problems))
    write_log = _sha(chain._file("loop", "write_log.jsonl"))
    problems = []
    if write_log is None:
        problems.append("the write log of the build the checker judged is missing")
    if taken.get("write_log_sha256") != write_log:
        problems.append("the write log is not the one the checker judged (acceptance.json)")
    if note_chain.get("write_log_sha256") != write_log:
        problems.append("handover.json names another write log")
    out.append(_link(6, "the write log", problems))
    problems = []
    for key, rel in (("llm_calls_sha256", "agents/llm_calls.jsonl"), ("model_pin_sha256", "agents/model_pin.json")):
        if note_chain.get(key) != _sha(chain.run / rel):
            problems.append(f"{rel} of the chain run does not hash to handover.json's chain.{key}")
    out.append(_link(12, "the chain run's call log and pin", problems))

    # link 13: the search's workbook
    problems = []
    if not launcher.get("workbook_sha256") or launcher.get("workbook_sha256") != sheet.get("workbook_sha256"):
        problems.append("the search's workbook is not the chain's (run_manifest.json's workbook_sha256 against handover.json)")
    out.append(_link(13, "the search's workbook", problems))

    # the run ids under inputs are those of status.jsonl
    problems = []
    ran = {str(line.get("run_id")) for line in chain.status if line.get("run_id")}
    for stage, last in STAGE_RESULTS:
        folder = chain.dirs.get(stage)
        if folder is None or not (folder / last).is_file():
            problems.append(f"{stage}: no complete result")
            continue
        if folder.name not in ran:
            problems.append(f"{stage}: the run id {folder.name} is not in status.jsonl")
        for key, value in _run_ids((_json_or(folder / last, {}) or {}).get("inputs")):
            if str(value) not in ran:
                problems.append(f"{stage}: inputs.{key} {value} is not in status.jsonl")
    out.append(_link("run ids", "the stage results are those of status.jsonl", problems))

    # R12 (b): the result line of the chain run's prompt audit
    audit = chain.run / PROMPT_AUDIT
    found = [
        line for line in audit.read_text(encoding="utf-8").splitlines() if line.startswith("result: ")
    ] if audit.is_file() else []
    # the readers' l_launch-4 (137.6, item 3): the last result line; one that reads HITS fails,
    # as a chain run whose prompt audit reads HITS is of record only after an amendment has read
    # its hit lines
    last = found[-1] if found else None
    notes = found[-1:]
    # 155.2, item 2 (b): with --prompt-audit-read, the file must be the one that the named
    # amendment read (its SHA-256), whatever its result line; then a HITS line passes
    digest = _sha256(audit)
    if last is None:
        problems = [f"{PROMPT_AUDIT}: " + ("no result line" if audit.is_file() else "missing")]
    elif prompt_audit_read is not None and digest != prompt_audit_read[1]:
        problems = [
            f"{PROMPT_AUDIT}: SHA-256 {str(digest)[:12]}, where --prompt-audit-read names "
            f"{prompt_audit_read[1][:12]} as read by amendment {prompt_audit_read[0]}"
        ]
    elif last.startswith("result: HITS") and prompt_audit_read is None:
        problems = [
            f"{PROMPT_AUDIT}: {last}: a run of record needs 'result: no hit' or 'result: no hit that is not ...', "
            "or an amendment that has read its hit lines (133.4, item 5 (b)), named by "
            "--prompt-audit-read <amendment>:<sha256> (155.2, item 2)"
        ]
    elif last.startswith("result: HITS"):
        problems, notes = [], [f"{last} (read by amendment {prompt_audit_read[0]})"]
    else:
        problems = []
    entry = _link("prompt audit", "the chain run's prompt audit", problems, notes)
    if prompt_audit_read is not None:  # 155.2, item 2 (d)
        amendment, sha256 = prompt_audit_read
        entry[PROMPT_AUDIT_READ] = {"amendment": amendment, "sha256": sha256}
    out.append(entry)
    out.append(_record_line(chain, git, structure, _search_inputs(f), inputs))
    out.append(_chain_record_line(f, chain, git))
    out.append(_audit_line(f, chain, git, structure))
    return out


def _run_ids(inputs: Any, where: str = "") -> list[tuple[str, Any]]:
    found: list[tuple[str, Any]] = []
    if isinstance(inputs, Mapping):
        for key, value in inputs.items():
            name = f"{where}{key}"
            if str(key).endswith("run_id") and value is not None:
                found.append((name, value))
            elif isinstance(value, Mapping):
                found.extend(_run_ids(value, f"{name}."))
    return found


def _search_inputs(f: Folder) -> list[tuple[str, str]]:
    """Each path that an invocation of the search took as input (:data:`SEARCH_INPUTS`), named
    by its flag and invocation."""
    found = []
    for n, record in enumerate(f.launchers, 1):
        for key, flag in SEARCH_INPUTS:
            value = record.get(key)
            if isinstance(value, str) and value.strip():
                found.append((f"search {flag} (invocation {n})", value))
    return found


def _record_line(
    chain: ChainRun,
    git: Any,
    structure: str,
    search_inputs: Sequence[tuple[str, str]] = (),
    inputs: ChainInputs | None = None,
) -> dict[str, Any]:
    """Link 2 against the record, the input paths against the bench list (the chain's, and
    the search's own: R37), and the workbook's rows (STRUCTURE.md 3.3, point 3, its last
    sentences): a row of a scope other than the general one (R50), a key that is the case
    or a unit tag of the drawing. A development chain run's inputs are read as
    :class:`ChainInputs` reads them, and the line says where their bytes came from; a
    workbook whose rows cannot be checked is a problem in :func:`_workbook_unread`'s words
    (135.3, item 4; the readers' l_launch-3)."""
    problems: list[str] = []
    notes: list[str] = []
    inputs = inputs if inputs is not None else ChainInputs(chain, git)
    commit, kind = chain.commit, chain.command.get("kind")
    given = [(name, chain.input_path(name)) for name in SHEET_INPUTS]
    given = [(name, path) for name, path in given if path is not None]
    if kind == "development":
        rows = table_hashes(_git_text(git, commit, FREEZE_FILE) or "", FREEZE_TABLE)
        if not rows:
            problems.append(f"FREEZE.md at {commit[:12]} has no table of the custodian's inputs")
        for name, path in given:
            digest, where, unread = inputs.held(name, rows)
            problems += unread
            notes += where
            if rows and not unread and digest not in rows:
                problems.append(f"{name}: {path.name} is in no row of FREEZE.md's table of the custodian's inputs at {commit[:12]}")
    elif kind == "test":  # the checks stage held them against the test's rows (FREEZE.md rule 7)
        for name, path in given:
            digest, _, unread = inputs.held(name, ())
            problems += unread  # a path with no file here, in the readers' words (l_launch-6)
            if not unread and f"sha256 {digest}" not in chain.freeze:
                problems.append(f"{name}: {path.name} is not in freeze_check.txt")
    else:
        problems.append(f"run_case_command.json: kind {kind!r} is neither development nor test")
    bench = bench_paths(structure)
    rule = OUTSIDE_RULE.search(structure)
    if not bench:
        problems.append(f"{STRUCTURE_FILE} at {commit[:12]} has no bench list")
    if rule is None:
        problems.append(f"{STRUCTURE_FILE} at {commit[:12]} names no folder outside the bench list (3.3, point 3)")
    paths = [(name, str((entry or {}).get("path") or "")) for name, entry in (chain.command.get("inputs") or {}).items()]
    if chain.command.get("fork_from"):
        paths.append(("fork_from", str(chain.command["fork_from"])))
    paths.extend(search_inputs)
    for name, path in paths:
        hits = [b for b in bench if _under(path, b)]
        if hits:
            problems.append(f"{name}: {path} lies under the bench path {hits[0]}")
        if rule is not None and _under(path, rule.group(1)):
            excepted = name == "image" and rule.group(2) and path.replace("\\", "/").lower().endswith(rule.group(2).lower())
            if not excepted:
                problems.append(f"{name}: {path} lies under {rule.group(1)}")
    case = str(chain.command.get("case") or "").strip().casefold()
    tags = _drawing_tags(chain)
    keys, why = _chain_workbook(inputs)
    if why:  # the readers' l_launch-3 (137.6, item 2): rows that were not checked are named
        problems.append(why)
    problems.extend(_scope_problems(keys))
    for where, value in keys:
        key = value.strip().casefold()
        same_case = bool(case) and (key == case or any(case.startswith(key + s) or key.startswith(case + s) for s in "_- "))
        if same_case or key in tags:
            problems.append(f"workbook: the row {where} is keyed by {value!r} (the case or a unit tag of the drawing)")
    problems = list(dict.fromkeys(problems))  # an input that cannot be read is named once
    return _link(
        "record",
        "link 2 against the record; the bench list; the workbook's rows",
        problems + notes if problems else [],
        notes,
    )


def _drawing_tags(chain: ChainRun) -> set[str]:
    """The unit tags of the drawing: each unit id and name of the fork record that holds a
    digit."""
    names: set[str] = set()
    view = _json_or(chain.run / UNIT_VIEW, {}) or {}
    for unit in view.get("units_unit_view") or ():
        if isinstance(unit, Mapping):
            names |= {str(unit.get("unit_id") or ""), str(unit.get("unit_name") or "")}
    topology = _json_or(chain.run / TOPOLOGY, {}) or {}
    for uid, unit in (topology.get("units") or {}).items():
        names |= {str(uid), str((unit or {}).get("name") or "") if isinstance(unit, Mapping) else ""}
    return {n.strip().casefold() for n in names if n.strip() and _tag_like(n)}


def general_scope() -> str | None:
    """The general scope's value, from the settings loader's own constant
    (:data:`GENERAL_SCOPE_NAME`); None where the loader names none."""
    from sketch2sim.optim.settings import capex_inputs

    value = getattr(capex_inputs, GENERAL_SCOPE_NAME, None)
    return value if isinstance(value, str) and value.strip() else None


def _scope_problems(keys: Sequence[tuple[str, str]]) -> list[str]:
    """R50: each scope of the workbook's rows other than the general scope, with its
    number of rows and the first of them; a loader that names no general scope fails every
    scoped row."""
    scoped = [(where, value) for where, value in keys if where.endswith(".scope")]
    if not scoped:
        return []
    general = general_scope()
    if general is None:
        return [
            "workbook: the settings loader names no general scope "
            f"(settings.capex_inputs.{GENERAL_SCOPE_NAME}), so its {len(scoped)} scoped rows fail"
        ]
    others: dict[str, list[str]] = {}
    for where, value in scoped:
        if value.strip().casefold() != general.strip().casefold():
            others.setdefault(value, []).append(where)
    return [
        f"workbook: {len(wheres)} {'row' if len(wheres) == 1 else 'rows'} of scope {value!r}, "
        f"not the general scope {general!r} (the first: {wheres[0]})"
        for value, wheres in others.items()
    ]


def _chain_workbook(inputs: ChainInputs) -> tuple[list[tuple[str, str]], str | None]:
    """The keys of the chain's workbook (:func:`_workbook_keys`) and the line that says why its
    rows were not checked (:func:`_workbook_unread`; None where they were), read where its
    bytes came from: the file at its recorded path, or, for bytes from git (136.1, item 5), a
    copy under the recorded file name in a temporary folder, as the settings loader reads files;
    the line then names the commit and the path in place of the copy."""
    got = inputs.get("workbook")
    if got is None:
        return [], _workbook_unread(None)
    if got.local is not None:  # a file at its recorded path, or none there
        return _workbook_keys(got.local), _workbook_unread(got.local)
    if got.problem is not None:  # the same line as the input's own, so it is named once
        return [], f"workbook: {got.problem}"
    with tempfile.TemporaryDirectory(prefix="record_check_", ignore_cleanup_errors=True) as folder:
        copy = Path(folder) / got.file_name
        copy.write_bytes(got.data or b"")
        why = _workbook_unread(copy)
        return _workbook_keys(copy), (why.replace(str(copy), got.shown) if why else None)


def _workbook_unread(path: Path | None) -> str | None:
    """Why the workbook's rows were not checked (the readers' l_launch-3; 135.3, item 4): no
    workbook path, a path that is no file on this machine, or a file that the settings loader
    refuses (its message's lines joined into one); None where :func:`_workbook_keys` reads its
    rows. Before, all three gave no key, and the line passed with no row read."""
    if path is None:
        return "workbook: run_case_command.json names no workbook"
    if not path.is_file():
        return f"workbook: {path} is not a file on this machine: its rows were not checked"
    from sketch2sim.optim.settings import SettingsError, load_settings

    try:
        load_settings(path)
    except (SettingsError, OSError, ValueError) as error:
        reason = " ".join(line.strip() for line in str(error).splitlines() if line.strip())
        return f"workbook: {path} cannot be read ({type(error).__name__}: {reason}): its rows were not checked"
    return None


def _workbook_keys(path: Path | None) -> list[tuple[str, str]]:
    """Every value of a key column of the workbook's tables, with where it stands."""
    if path is None or not path.is_file():
        return []
    from sketch2sim.optim.settings import SettingsError, load_settings

    try:
        data = load_settings(path).data
    except (SettingsError, OSError, ValueError):  # C0 refuses it: the search never ran on it
        return []
    found: list[tuple[str, str]] = []

    def walk(node: Any, where: str) -> None:
        if isinstance(node, Mapping):
            for key in WORKBOOK_KEYS:
                value = node.get(key)
                value = value.get("value") if isinstance(value, Mapping) else value
                if isinstance(value, str) and value.strip():
                    found.append((f"{where}.{key}", value))
            for key, child in node.items():
                walk(child, f"{where}.{key}")
        elif isinstance(node, list):
            for i, child in enumerate(node):
                walk(child, f"{where}[{i}]")

    walk(data, "settings")
    return found


def dec7_commits(git: Callable[[Sequence[str]], tuple[int, str]]) -> set[str]:
    code, text = git(["rev-list", "--first-parent", DEC7])
    return set(text.split()) if code == 0 else set()


def _chain_record_line(f: "Folder", chain: ChainRun, git: Any) -> dict[str, Any]:
    """STRUCTURE.md 3.3, point 4: the chain run was a run of record."""
    problems, notes = [], []
    command = chain.command
    if command.get("agents") != "on" or command.get("live_llm") is not True:
        problems.append("run_case_command.json does not hold --agents on and --live-llm")
    if command.get("git_status"):
        problems.append("run_case_command.json's git_status is not empty")
    producer = (chain.index.get("producer") or {}).get("code_commit")
    if not chain.commit or chain.commit != producer:
        problems.append("run_case_command.json's commit is not plain_base.json's producer.code_commit")
    on_dec7 = dec7_commits(git)
    searched = sorted({str(r.get("code_commit")) for r in f.launchers}) or ["None"]
    for what, commit in [("the chain run", chain.commit or "None")] + [("the search", c) for c in searched]:
        if commit not in on_dec7:
            problems.append(f"{NOT_DEC7}: {what} ran at {commit}")
    accepted_live = {
        t.get("call_id") for t in chain.tries if t.get("outcome") == "accepted" and t.get("live") is True
    }
    calls = [c.get("call_id") for c in chain.basis.get("choices") or () if c.get("source") == "llm"]
    calls += [c.get("call_id") for c in chain.handover.get("choices") or () if c.get("call_id")]
    calls += [v.get("ref") for v in chain.handover.get("values") or () if v.get("source") == "llm"]
    loop = chain.dirs.get("loop")
    if loop is not None:
        calls += [r.get("call_id") for r in _lines_or(loop / "rounds.jsonl") if r.get("by") == "llm"]
    missing = sorted({str(c) for c in calls if c not in accepted_live})
    if missing:
        problems.append(f"calls without an accepted live try in agents/llm_calls.jsonl: {', '.join(missing)}")
    for entry in chain.handover.get("fallbacks") or ():
        text = f"a fallback of the {entry.get('agent')} agent ({entry.get('reason')})"
        (problems if entry.get("agent") in CHAIN_AGENTS else notes).append(text)
    retrievals = _handbook_note(
        "the chain run", chain.run / AGENTS_DIR / paper_log.HANDBOOK_LOG, bool(command.get("cards"))
    )
    if retrievals is not None:  # beside the fallbacks; never a problem
        notes.append(retrievals)
    return _link("chain record", "the chain run was a run of record", problems, notes)


def _audit_records(f: "Folder", chain: ChainRun, structure: str) -> list[tuple[str, Path, str]]:
    names = AUDIT_RECORD.findall(_section10(structure))
    record = names[0] if names else None
    commits = sorted({str(r.get("code_commit")) for r in f.launchers}) or ["None"]
    return [
        ("the chain run", chain.run / record if record else None, chain.commit),
        ("the search", f.run / record if record else None, commits[-1] if len(commits) == 1 else ", ".join(commits)),
    ]


def _audit_line(f: "Folder", chain: ChainRun, git: Any, structure: str) -> dict[str, Any]:
    """STRUCTURE.md 3.3, point 5: both audits read 0 hits for the commit of their run."""
    problems = []
    section = _section10(structure)
    if not AUDIT_RECORD.findall(section):
        problems.append(f"{STRUCTURE_FILE} at {chain.commit[:12]} names no audit record in section 10")
    tokens_at = TOKEN_LIST.findall(section)
    if not tokens_at:
        problems.append(f"{STRUCTURE_FILE} at {chain.commit[:12]} names no token list in section 10")
    for what, path, commit in _audit_records(f, chain, structure):
        if path is None:
            continue
        audit = _json_or(path)
        if not isinstance(audit, Mapping):
            problems.append(f"{what}: {path.relative_to(path.parent.parent).as_posix()} is missing or unreadable")
            continue
        if audit.get("hits") != 0:
            problems.append(f"{what}: the no-case audit reads {audit.get('hits')!r} hits")
        if audit.get("code_commit") != commit:
            problems.append(f"{what}: the audit is of commit {audit.get('code_commit')}, not {commit}")
        if tokens_at:
            text = _git_text(git, str(commit), tokens_at[0])
            token_sha = hashlib.sha256(text.encode("utf-8")).hexdigest() if text is not None else None
            if token_sha is None or audit.get("token_list_sha256") != token_sha:
                problems.append(f"{what}: the audit's token_list_sha256 is not the token list committed at {str(commit)[:12]}")
    return _link("audit", "both audits read 0 hits", problems)


def audit_hashes(f: "Folder", chain: ChainRun, git: Any) -> dict[str, str | None]:
    structure = _git_text(git, chain.commit, STRUCTURE_FILE) or ""
    return {what: _sha(path) for what, path, _ in _audit_records(f, chain, structure)}


def chain_info(chain: ChainRun) -> list[str]:
    """The lines of STRUCTURE.md 3.3, point 6, after the links."""
    note = chain.handover
    note_chain = note.get("chain") or {}
    accept = chain.dirs.get("accept")
    review = _json_or(accept / "review.json") if accept is not None else None
    remarks = review.get("remarks") if isinstance(review, Mapping) else None
    kinds = [r.get("kind") for r in remarks or () if isinstance(r, Mapping)]
    user_added = sum(1 for v in note.get("values") or () if v.get("source") == "user_added")
    return [
        f"label: {note.get('label')}",
        f"remark: {note.get('remark')}",
        f"book: {note.get('book')}",
        f"free_rounds: {chain.command.get('free_rounds')}",
        f"fork_written_by: {note_chain.get('fork_written_by')}",
        f"fork_source_folder: {note_chain.get('fork_source_folder')}",
        f"fork_code_commit: {note_chain.get('fork_code_commit')}",
        f"attempts: {json.dumps(note.get('attempts'), sort_keys=True)}",
        (
            f"M7 (review.json): {kinds.count('note')} notes, {kinds.count('concern')} concerns"
            if isinstance(remarks, list)
            else "M7 (review.json): not available"
        ),
        f"values with origin user_added: {user_added}",
        _unused_line(chain),
    ]


def _unused_line(chain: ChainRun) -> str:
    """The answers of the sheet that the judged build did not use, on one line (amendment 26,
    26.4, item 7): "answers of the sheet not used: <n>: <ids>" from its ``loop_result.json``'s
    key ``answers_unused`` ("0: none" for an empty list). A record without the key (one
    written before it), a judged build without the file and another value under the key are
    named. Information only: it changes no link."""
    head = "answers of the sheet not used: "
    record = _json_or(chain._file("loop", "loop_result.json"))
    if not isinstance(record, Mapping):
        return head + "no loop_result.json of the build the checker judged"
    if UNUSED_KEY not in record:
        return head + f"loop_result.json has no key {UNUSED_KEY} (a record written before the key)"
    value = record[UNUSED_KEY]
    if not isinstance(value, list):
        return head + f"{UNUSED_KEY} is not a list: {value!r}"
    ids = [str(e.get("id")) if isinstance(e, Mapping) else f"not an entry: {e!r}" for e in value]
    return head + f"{len(ids)}: " + (", ".join(ids) if ids else "none")


# -- the check and its record -----------------------------------------------------------------


def check(
    run_folder: str | Path,
    *,
    chain_run: str | Path | None = None,
    seams: Seams | None = None,
    git: Callable[[Sequence[str]], tuple[int, str]] | None = None,
    git_bytes: Callable[[Sequence[str]], tuple[int, bytes]] | None = None,
    prompt_audit_read: tuple[int, str] | None = None,
) -> dict[str, Any]:
    """The eight items of one search run folder, then the hash chain to its chain run
    folder; an item or a link whose file is missing or unreadable fails with the reason.
    ``git_bytes`` gives a development chain run's inputs at its commit (136.1, item 5); by
    default it asks the same repository as ``git``, and where only ``git`` is given, those
    inputs cannot be read and their links fail. ``prompt_audit_read`` (the amendment and the
    SHA-256 of ``--prompt-audit-read``, 155.2, item 2) goes to the link ``prompt audit``."""
    seams = seams or default_seams()
    folder = Folder(Path(run_folder), seams.events_file)
    if git is None:
        from sketch2sim.optim.plain_base import repo_root

        root = repo_root()
        git = git_runner(root)
        git_bytes = git_bytes or git_bytes_runner(root)
    items = []
    for number, item in ITEMS:
        try:
            status, details = item(folder, seams, git)
        except FileNotFoundError as error:
            missing = Path(error.filename).name if error.filename else str(error)
            status, details = FAIL, [f"{missing} is missing"]
        except Exception as error:  # noqa: BLE001 - every item and link gets a line (l_launch-5)
            status, details = FAIL, [f"cannot be checked: {type(error).__name__}: {error}"]
        items.append({"item": number, "name": NAMES[number], "status": status, "details": details})
    if chain_run is None:
        base = next((r.get("plain_base") for r in reversed(folder.launchers) if r.get("plain_base")), None)
        chain_run = Path(str(base)).parent if base else None
    links: list[dict[str, Any]] = []
    info: list[str] = []
    audits: dict[str, str | None] = {}
    if chain_run is None:
        links = [_link("chain", "the chain run folder", ["no chain run: the launcher names no base folder"])]
    elif not Path(chain_run).is_dir():
        links = [_link("chain", "the chain run folder", [f"{chain_run} is not a folder"])]
    else:
        try:
            chain = ChainRun(Path(chain_run))
            links = chain_links(folder, chain, git, git_bytes, prompt_audit_read)
            info = chain_info(chain)
            audits = audit_hashes(folder, chain, git)
        except Exception as error:  # noqa: BLE001 - every item and link gets a line (l_launch-5)
            links = [_link("chain", "the chain run folder", [f"cannot be checked: {type(error).__name__}: {error}"])]
    return {
        "format": FORMAT,
        "run_folder": str(folder.run),
        "search_folder": str(folder.search),
        "chain_run": None if chain_run is None else str(chain_run),
        "checked_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "items": items,
        "links": links,
        "chain_info": info,
        "passed": all(i["status"] in (PASS, PENDING) for i in items)
        and bool(links)
        and all(link["status"] == PASS for link in links),
        "llm_calls_sha256": _sha256(folder.agents / CALLS_FILE),
        "audit_sha256": audits,
        "code_commits": sorted({str(r.get("code_commit")) for r in folder.launchers}),
    }


def write(run_folder: str | Path, result: Mapping[str, Any]) -> Path:
    path = Path(run_folder) / OUTPUT
    write_json_atomic(path, dict(result))
    return path


def render(result: Mapping[str, Any]) -> list[str]:
    lines = []
    for item in result["items"]:
        lines.append(f"item {item['item']} ({item['name']}): {item['status'].upper()}")
        lines.extend(f"  - {d}" for d in item["details"])
    for link in result.get("links") or ():
        lines.append(f"link {link['link']} ({link['name']}): {link['status'].upper()}")
        lines.extend(f"  - {d}" for d in link["details"])
    lines.extend(result.get("chain_info") or ())
    lines.append(("PASS" if result["passed"] else "FAIL") + ": run of record: " + ("YES" if result["passed"] else "NO (a step)"))
    return lines


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m sketch2sim.optim.record_check",
        description=(
            "Check one search run folder against the definition of done (amendment 6) and "
            "along the hash chain to its chain run folder (STRUCTURE.md, 3.3)."
        ),
    )
    parser.add_argument("run_folder", type=Path)
    parser.add_argument("--chain-run", type=Path, help="the chain run folder (default: the base folder's parent)")
    parser.add_argument("--fork-root", type=Path, help="the repository git is asked about")
    parser.add_argument(
        "--prompt-audit-read",
        type=prompt_audit_read_value,
        metavar="N:SHA256",
        help="the amendment that has read the hit lines of the chain run's prompt audit, and the "
        "SHA-256 of the prompt_audit.txt that it read (amendment 155, 155.2, item 2)",
    )
    args = parser.parse_args(argv)
    try:
        result = check(
            args.run_folder,
            chain_run=args.chain_run,
            git=git_runner(args.fork_root) if args.fork_root is not None else None,
            git_bytes=git_bytes_runner(args.fork_root) if args.fork_root is not None else None,
            prompt_audit_read=args.prompt_audit_read,
        )
    except RecordCheckError as error:
        print(f"refused: {error}")
        return 2
    for line in render(result):
        print(line)
    path = write(args.run_folder, result)
    print(f"{OUTPUT}: {path} (SHA-256 {_sha256(path)}); {CALLS_FILE} SHA-256 {result['llm_calls_sha256']}")
    for what, digest in (result.get("audit_sha256") or {}).items():
        print(f"audit of {what}: SHA-256 {digest}")
    return 0 if result["passed"] else 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
