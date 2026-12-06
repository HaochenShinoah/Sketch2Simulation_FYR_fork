"""The measures of one finished run: the columns of the paper's table of measures and the
counts of its section on agent behaviour (sprint stream P-S1; the advising session's order
of Sat 5 Dec, about 21:40 UTC, for amendment 185, 185.1).

    python tools/paper/run_measures.py RUN_FOLDER --out DIR [--search-run DIR2]
        [--api-cost-usd X] [--autonomy-by-hand pass|fail]
    python tools/paper/run_measures.py combine DIR --out DIR3 [--costs FILE.csv]

also as ``python -m tools.paper.run_measures``. It runs from any working folder with any
Python that can import ``sketch2sim``: it puts its own repository root on ``sys.path`` for
``tools.paper`` (and ``sketch2sim``, where that Python has no other).

``RUN_FOLDER`` is a chain run folder (``tools/sprint/run_case.py``). A test's two command
lines (its base-case attempt and its ``--search-only`` line) write one folder, with the
launcher's run folder inside it as ``search/<run_id>/``. A run whose search the launcher ran
as a command of its own has a chain folder and a separate launcher's run folder, given with
``--search-run``. A launcher's run folder given as ``RUN_FOLDER`` is read as a search alone
(the chain's fields left empty, reason ``not_a_chain_folder``). Three files are written into
``DIR``, NAME being the run folder's name: ``NAME_measures.json`` (format ``FORMAT``),
``NAME_measures.csv`` (one header line, one row: ``CSV_COLUMNS``) and
``NAME_consistency_sheet.md``. ``combine`` reads every ``*_measures.json`` of ``DIR`` and
writes into ``DIR3`` the table of all runs (``runs_measures.csv``), the sums of the agent
counts over the runs, per agent and in the two totals (``runs_agent_counts.csv``), and both
in ``runs_measures.json``; ``--costs`` is a hand-written CSV with a header, the run's name in
its first column and the API cost in US dollars in its second, whose cost takes the place of
the cost that the run's file holds.

Hard rules. (1) Nothing is printed but lines of six fixed kinds, none with a measure or a
value of a run: ``wrote PATH sha256 HEX`` for each file written; ``empty FIELD: REASON`` for
a field left empty and ``reason FIELD: REASON`` for a field filled with a reason beside it
(every name and code that may stand there is in ``FIELDS`` and ``REASONS``; ``combine`` has
one form of its own, ``empty api_cost_usd of RUN: by_hand``, RUN being a run's name);
``problems: N``, the count of the problems that the JSON file lists; ``refused: WHY`` (exit 2,
nothing written); ``error: CLASS`` (exit 1: the class of the error alone, never its message;
``error: KeyboardInterrupt`` included). The last line is printed after the error is handled,
outside every except block, so that an error while it prints (a failed print, a second
interrupt) carries no earlier error; and as a command the interpreter's hooks for an uncaught
error and for an error that cannot be raised print ``error: CLASS`` alone too, on the output
(on the error output where the output fails), never a message, a traceback or a chained error
(193.4, item 4). Python's warnings are off, so nothing reaches the error output but the lines
of ``argparse`` for a mistyped command. (2) An ``--out`` is
refused (exit 2) where it lies inside a run folder or a git working tree, where it or a
folder above it holds ``run_case_log.jsonl``, ``status.jsonl`` or ``run_manifest.json``, or
where ``pack_run.check_place`` refuses it (a part of its path named like a test's run
folder, ``test sets`` or a key folder); each check is made on the path as given and on the
resolved path, without a long-path prefix. (3) Nothing outside the run folder or folders is read (a frame file that
the summary names outside them is not read either), and inside them a transcript, a prompt
audit, an audit file, the fork's step texts and the ``inputs`` and ``argv`` of
``run_case_command.json`` are never kept, printed or written: the key ``transcript`` of a
call record is dropped as this tool parses the record (``paper_tables``' handbook reader and
``load_run``, which it calls, may hold one in memory while they parse), and of a command
record only the keys of ``COMMAND_KEYS`` are taken. (4) It may read a test's run folder, the
one paper tool allowed to: a person or a reading session runs it and sees no value.

Refusals besides (2), each before anything is written: a Python whose own flag
``dont_write_bytecode`` is 0 (run the tool with ``python -B``); a chain folder whose
``run_case_log.jsonl`` cannot be read, holds no start line, or whose last ``start`` line has
no ``end`` line after it (the rule of ``run_case.py``: the command may still run, or it ended
without its records); a launcher's run folder, given as the run folder or with
``--search-run``, whose ``run_manifest.json`` cannot be read or holds no invocation, or whose
last invocation has no ``ended`` (the key absent or None; its text is never printed); a
``--search-run`` folder inside the run folder; a run folder or ``--search-run`` folder that is
a link or a junction (``pack_run._is_link``) on the path as given (the folder itself, no part
of the path above it: the path is then resolved) or that holds one (on the resolved path); for
``combine``, an ``--out`` that is its input folder or lies inside it. The three files are
written under temporary names first and then renamed. The module sets
``sys.dont_write_bytecode`` before its imports and calls git with ``--no-optional-locks``. It
needs a Python that holds numpy and moocore (the engine's hypervolume).

The fields (each with its source in the JSON):

1. identity: the case, the kind, the machine, the commit, the search line's commit where it
   differs, and the attempt (``level.json``'s key ``attempt``: counts, exit, interrupted),
   from ``run_case_command.json`` (and ``run_case_command_search.json``); the tool's commit;
   the time made; the SHA-256 of ``level.json``, ``paper_summary.json`` and
   ``pareto_front.json`` (those of the search folder read).
2. level: ``level.json``'s key ``level``; with ``--search-run``, the level that the search
   evidence shows as ``results_index.search_level`` derives it, where it is L3 or above (else
   ``level.json``'s); ``level_source`` names the source used.
3. convergence: pass where the blocking lines B1, B2 and B5 of ``acceptance.json`` (the
   accept stage's, ``accept/<run_id>/``) all passed: the saved base case reopened;
   ``accepted`` and ``searchable`` beside it; no file: fail, reason ``not_reached``.
4. consistency: the sheet for Haochen's scoring by hand against the drawing (the four scores
   are NOT computed; the CSV leaves their columns empty): the model's units (id, HYSYS name,
   kind; the units inserted, ``TEE_FROM_``, ``MIXER_TO_`` and Recycle operations, and the
   substituted units with their objects, marked as such), the material streams with from and
   to, the distinct unit-to-unit connections, and the components with the property package;
   counts on top. Source: D0's ``d0_record.json`` (``d0/<run_id>/``) first (its handle table,
   its ``structure_operations`` as read back, its ``basis_change``), else the fork's
   ``fork/logs/step9_topology.json``, else none.
5. autonomy: the signs found (``AUTONOMY_SIGNS``, each with the file where it was found; the
   four checks of a command record, ``fake``, ``live_llm``, ``agents`` and ``remark``, also on
   ``run_case_command_search.json``; ``interrupted`` from an end line of ``run_case_log.jsonl``
   or from ``level.json``'s ``attempt.interrupted``; ``launcher_invocations_more_than_one``
   counts only the invocations whose ``ended`` does not begin with ``dry run:``), and
   ``autonomy_auto`` pass where none is; ``--autonomy-by-hand`` overrides it.
6. front: the verified front's size and the front's verification status (``load_run``'s
   facts ``verified_front_points``, ``front_points``, ``front_verification``). The measured
   launcher's end (``search_end``, 193.4, item 4): where its last invocation's ``ended`` does
   not begin with ``done:`` (an exit 9 or another stop, which may be resumed), the line
   ``reason search_end: launcher_not_done``, the search's fields read as they stand; where the
   launcher inside a chain folder (``search/<run_id>/``) has no ``ended`` in its last
   invocation (a search child that the chain ended at its deadline, or otherwise without its
   records), its search is not read and the search's fields are empty with
   ``search_not_ended``. The text of ``ended`` is compared in code and never printed; the JSON
   keeps the code alone (``search_end``: the launcher's folder name and ``done``, ``not_done``
   or ``not_ended``).
7. hypervolume: of the VERIFIED front (its points' verified metrics) in the run's fixed frame
   (``hv_frame.json`` inside the run folders; the engine's ``hypervolume``), the base's own box
   (the margin cubed: the base sits at z = 0) and their ratio; the search rows' ``final_hv``
   kept apart under its own name; no verified point: 0, reason ``no_verified_front``; verified
   points without an objective are left out and counted (``verified_points_skipped``).
8. wall time: the sum of the commands' durations from ``run_case_log.jsonl`` (a start line
   with its end line), with the launcher's own (``paper_summary.json``'s ``wall_s``) for a
   separate search run; the span from the first start to the last end; the stage minutes
   from ``status.jsonl``; the fork's mode; for a copied fork (the fork's mode ``copied``, or
   ``fork_from`` in the command record) the stored fork's minutes are left empty (reason
   ``copied_fork``); where a command has no end line, both sums are left
   empty (reason ``command_without_end``).
9. API cost: ``--api-cost-usd`` or empty (reason ``by_hand``); beside it the token sum of
   our agents' calls from every ``agents/llm_calls.jsonl`` read, and the fork's token sum
   from ``fork/logs/llm_calls.jsonl`` where the fork wrote one into the run folder; for a
   copied fork that log is the stored fork's, so ``fork_tokens`` is left empty (reason
   ``copied_fork``) and its sum kept as ``fork_tokens_stored``.
10. agents: per harness name (``AGENTS``) and in two totals, the seven agents (all but the
   reader) and all eight: calls; first tries that returned an answer (accepted or refused);
   first answers refused; refused and then accepted after feedback; refused and then the
   fallback; fallbacks with their reasons; first tries that ended otherwise (``llm_error``,
   ``deadline``, ``pin_not_kept``); tries, tokens and seconds (from ``llm_calls.jsonl``); the
   rate of first answers refused over the first tries answered, and over all calls. From
   ``try_outcomes`` and ``errors`` of every call record of format ``b-s2-agent-record-1`` in
   the chain's ``agents/`` and in each launcher's ``agents/``.
11. refusal classes: each refused try by class only (``REFUSAL_CLASSES``, from the harness's
   problem forms; ``unknown`` where a refused try holds no problem), never a text; for all
   refused tries and for the first answers refused.
12. handbook: retrievals (by mode), cards returned (exact, nearest), cards shown, cards cited,
   cited but not shown, per agent and in all (``paper_tables``' reader of the handbook table,
   over the same agents folders).

Exit codes: 0 written; 2 refused; 1 an error (its class printed).
"""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True  # before every import below: no __pycache__ beside the code (item (i))

import warnings  # noqa: E402


def _class_alone(kind: object, value: object = None, traceback: object = None) -> None:
    """The interpreter's hook for an uncaught error and for an error that cannot be raised, when the
    tool runs as a command (193.4, item 4): ``error: CLASS`` alone, never the error's message, its
    traceback or an error chained to it; on the output, else on the error output, else nowhere."""
    try:
        line = f"error: {getattr(kind, '__name__', 'BaseException')}\n"
    except BaseException:  # noqa: BLE001 - nothing is printed
        return
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.write(line)
            stream.flush()
            return
        except BaseException:  # noqa: BLE001 - the next stream, or none
            continue


if __name__ == "__main__":  # as a command, before the imports below: Python's warnings off (190.8, item 4)
    warnings.simplefilter("ignore")
    sys.excepthook = _class_alone  # and the class alone for an uncaught error (193.4, item 4)
    sys.unraisablehook = lambda unraisable: _class_alone(unraisable.exc_type)

import argparse  # noqa: E402
import contextlib  # noqa: E402
import csv  # noqa: E402
import datetime as dt  # noqa: E402
import hashlib  # noqa: E402
import io  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
import os  # noqa: E402
import re  # noqa: E402
import subprocess  # noqa: E402
from collections import Counter  # noqa: E402
from collections.abc import Callable, Iterator, Mapping, Sequence  # noqa: E402
from pathlib import Path  # noqa: E402
from typing import Any  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from tools.paper import load_run as lr  # noqa: E402
from tools.paper import pack_run as pr  # noqa: E402
from tools.paper import paper_tables as pt  # noqa: E402
from tools.paper import results_index as ri  # noqa: E402

__all__ = [
    "AGENTS",
    "CSV_COLUMNS",
    "FORMAT",
    "Refused",
    "combine",
    "main",
    "measure",
    "refusal_class",
    "write_measures",
]

FORMAT = "s2s-run-measures-1"
COMBINED_FORMAT = "s2s-runs-measures-1"
TOOL = "tools/paper/run_measures.py"

COMMAND_FILE = "run_case_command.json"
SEARCH_COMMAND_FILE = "run_case_command_search.json"
LEVEL_FILE = "level.json"
STATUS_FILE = "status.jsonl"
LOG_FILE = "run_case_log.jsonl"
ACCEPTANCE_FILE = "acceptance.json"
D0_RECORD = "d0_record.json"
TOPOLOGY = Path("fork") / "logs" / "step9_topology.json"
FORK_CALL_LOG = Path("fork") / "logs" / "llm_calls.jsonl"
QUESTIONS_FILE = "questions.json"
STOPPED_SEARCH = "search_stopped_"

COMMAND_KEYS = (
    "kind", "case", "machine", "commit", "fork_from", "fake", "live_llm", "agents", "remark",
    "search_only", "stop_after", "started", "cards", "book", "web", "free_rounds", "drawing_to_builder",
)
"""The keys taken from a command record; ``inputs`` and ``argv`` never are."""
CONVERGENCE_LINES = ("B1", "B2", "B5")
AGENTS = ("basis", "reader", "builder", "reviewer", "A1", "A2", "A3", "A4")
SEVEN = tuple(a for a in AGENTS if a != "reader")
ANSWERED = ("accepted", "rejected")
OTHER_ENDS = ("llm_error", "deadline", "pin_not_kept")
REFUSAL_CLASSES = ("invalid_json", "not_object", "schema", "agent_check", "check_error")
INSERTED_PREFIXES = ("TEE_FROM_", "MIXER_TO_")
RECYCLE_ID = re.compile(r"RCY-\d+")
LINES_OF_KIND = {"test": 2, "development": 2}
"""The most command lines of a run of each kind: a test's base-case attempt and its search
line; a development run's one line, and at most one search line after it. More than one
line without ``--search-only``, or more than one with it, is a sign as well."""
AUTONOMY_SIGNS = (
    "no_command_record", "copied_fork", "fake", "live_llm_not_on", "agents_not_on", "remark", "interrupted",
    "more_starts_than_lines", "search_stopped_folder", "basis_questions_then_basis_again",
    "launcher_invocations_more_than_one",
)
RUN_FILES = (LOG_FILE, STATUS_FILE, "run_manifest.json")
"""Files of a run folder: an ``--out`` at or below a folder that holds one is refused."""
LOG_UNREADABLE = "run_case_log.jsonl of the run folder cannot be read (it is missing or cannot be opened)"
NOT_ENDED = ("the last command in the run folder has no end line after its start line in run_case_log.jsonl: "
             "the command may still run, or it ended without its records")
NO_BYTECODE = "Python's own flag dont_write_bytecode is 0: run the tool with python -B"
_SCHEMA_PROBLEM = re.compile(r"^\$.*?: ")
"""A schema problem of the harness: ``$`` and any text up to the first ``: `` (item (n))."""
_RUN_ID = re.compile(r"[0-9A-Za-z][0-9A-Za-z_.-]*")

AGENT_COUNT_KEYS = (
    "calls", "first_tries_answered", "first_answers_refused", "refused_then_accepted", "refused_then_fallback",
    "fallbacks", "calls_without_try", "tries", "refused_tries", "tokens", "seconds", "calls_without_record",
)
AGENT_COUNTER_KEYS = ("fallback_reasons", "first_tries_other", "refused_tries_by_class", "first_refusals_by_class")
HANDBOOK_KEYS = (
    "calls_with_cards", "calls_retrieval_failed", "retrievals", "retrievals_embedding", "retrievals_exact_only",
    "returned_exact", "returned_nearest", "cards_shown", "cards_cited", "cited_not_shown",
)

CSV_COLUMNS = (
    "run_name", "case", "kind", "machine", "commit", "search_commit", "attempt_counts", "tool_commit", "made_utc",
    "level", "level_source",
    "convergence", "accepted", "searchable",
    "consistency_units", "consistency_streams", "consistency_connections", "consistency_components",
    "model_units", "model_units_inserted", "model_units_substituted", "model_streams", "model_connections",
    "model_components", "consistency_source",
    "autonomy", "autonomy_source", "autonomy_signs",
    "front_verified_points", "front_points", "front_verification",
    "hv_verified_front", "hv_base_box", "hv_ratio", "final_hv_search_rows", "hv_verified_points_skipped",
    "wall_time_s", "wall_span_s", "fork_mode", "fork_minutes_stored",
    "api_cost_usd", "api_cost_source", "agent_tokens", "fork_tokens",
    "calls_seven", "first_answers_refused_seven", "refusal_rate_answered_seven", "refusal_rate_calls_seven",
    "fallbacks_seven", "calls_without_record_seven",
    "calls_all", "first_answers_refused_all", "refusal_rate_answered_all", "refusal_rate_calls_all", "fallbacks_all",
    "calls_without_record_all",
    "handbook_retrievals", "handbook_shown", "handbook_cited", "handbook_cited_not_shown",
    "reasons", "problems_count",
)
BY_HAND = ("consistency_units", "consistency_streams", "consistency_connections", "consistency_components")
"""The four consistency columns: Haochen's scores by hand, always empty here."""
FIELDS = frozenset({
    "case", "kind", "machine", "commit", "attempt", "level_json_sha256", "paper_summary_sha256", "pareto_front_sha256",
    "level", "convergence", "accepted", "searchable", "consistency_source", "model_components", "model_unit_kind",
    *BY_HAND, "front_verified_points", "front_points", "front_verification", "hv_verified_front",
    "final_hv_search_rows", "verified_points_skipped", "wall_time_s", "wall_span_s", "launcher_wall_s",
    "fork_minutes_stored", "fork_mode", "stage_minutes", "api_cost_usd", "fork_tokens", "search_end",
})
"""Every field that a line ``empty FIELD: REASON`` or ``reason FIELD: REASON`` may name."""
REASONS = frozenset({
    "not_a_chain_folder", "no_command_record", "no_level_file", "no_attempt_in_level_file", "no_search_folder",
    "search_unreadable", "no_paper_summary", "no_pareto_front", "not_reached", "a_line_failed", "lines_missing",
    "no_d0_record_or_topology", "not_in_source", "by_hand", "not_in_paper_summary", "no_frame_in_run_folder",
    "no_verified_front", "hypervolume_unavailable", "verified_point_without_objective", "no_run_case_log",
    "command_without_end", "copied_fork", "no_fork_line", "no_status_lines", "no_fork_call_log",
    "search_not_ended", "launcher_not_done",
})
"""Every reason code that such a line may give: codes only, never a value."""
AGENT_TABLE_COLUMNS = (
    "agent", *AGENT_COUNT_KEYS, *AGENT_COUNTER_KEYS, "refusal_rate_answered", "refusal_rate_calls", *HANDBOOK_KEYS,
)


class Refused(Exception):
    """A command the tool will not run (exit 2); the message holds no value of a run."""


# -- small readers -----------------------------------------------------------------------------------


def _strip_prefix(text: str) -> str:
    """A path's text without a long-path prefix (``\\\\?\\``, ``\\\\?\\UNC\\``)."""
    if text.startswith("\\\\?\\UNC\\"):
        return "\\\\" + text[8:]
    if text.startswith("\\\\?\\"):
        return text[4:]
    return text


def _resolved(path: Path) -> Path:
    """The absolute path with its links resolved, without a long-path prefix."""
    return Path(_strip_prefix(str(Path(path).resolve())))


def _as_given(path: Path) -> Path:
    """The absolute path as given (no link resolved), without a long-path prefix (190.8, item 4)."""
    return Path(_strip_prefix(os.path.abspath(str(path))))


def _inside(path: Path, folder: Path) -> bool:
    try:
        Path(os.path.normcase(str(_resolved(path)))).relative_to(Path(os.path.normcase(str(_resolved(folder)))))
    except ValueError:
        return False
    return True


def _git_tree(path: Path) -> Path | None:
    """The folder at or above the absolute path ``path`` that holds ``.git``, or None."""
    for folder in (path, *path.parents):
        if (folder / ".git").exists():
            return folder
    return None


def _run_file_above(path: Path) -> str | None:
    """The name of a run's file (``RUN_FILES``) in the absolute path ``path`` or a folder above it."""
    for folder in (path, *path.parents):
        for name in RUN_FILES:
            if (folder / name).exists():
                return name
    return None


def _check_links(folder: Path, what: str) -> None:
    """Refuse a run folder that is or holds a link or a junction (``pack_run._is_link``)."""
    if pr._is_link(folder):
        raise Refused(f"the {what} is a link or a junction")
    for here, dirs, files in os.walk(folder, followlinks=False):
        for name in (*dirs, *files):
            if pr._is_link(Path(here) / name):
                raise Refused(f"the {what} holds a link or a junction")


def _unfinished(log: Sequence[Mapping[str, Any]]) -> str | None:
    """Why a chain folder's last command has not ended, or None (``run_case.py``'s rule: the last
    start line of ``run_case_log.jsonl`` has an end line after it)."""
    events = [line.get("event") for line in log if isinstance(line, Mapping)]
    starts = [index for index, event in enumerate(events) if event == "start"]
    if not starts:
        return "run_case_log.jsonl of the run folder holds no start line"
    if "end" not in events[starts[-1] + 1:]:
        return NOT_ENDED
    return None


def _last_invocation(folder: Path, what: str) -> tuple[Mapping[str, Any] | None, str | None]:
    """``(the last invocation of a launcher's run folder, None)``, or ``(None, why)`` where its
    ``run_manifest.json`` cannot be read or holds no invocation, or its last invocation has no
    ``ended`` (the key absent or None, as ``run_search`` itself reads it; 190.8, item 4)."""
    try:
        data = json.loads((folder / lr.RUN_MANIFEST).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError):
        return None, f"run_manifest.json of the {what} cannot be read (it is missing or no JSON)"
    invocations = data.get("invocations") if isinstance(data, Mapping) else None
    if not isinstance(invocations, list) or not invocations or not isinstance(invocations[-1], Mapping):
        return None, f"run_manifest.json of the {what} holds no invocation"
    if invocations[-1].get("ended") is None:
        return None, (f"the last invocation in run_manifest.json of the {what} has no ended key: the search may "
                      "still run, or it ended without its records")
    return invocations[-1], None


def _launcher_not_ended(folder: Path, what: str) -> str | None:
    """Why a launcher's run folder may not be read yet, or None (``_last_invocation``). The text of
    ``ended`` is never printed."""
    return _last_invocation(folder, what)[1]


def _launcher_end(folder: Path) -> str:
    """How the last invocation of a launcher's run folder ended, as a code (193.4, item 4): ``done``
    where its ``ended`` begins with ``done:``, ``not_done`` where it begins otherwise (or is no
    text), ``not_ended`` where ``_last_invocation`` finds none that has ended. The text is compared
    here and not kept."""
    last, _why = _last_invocation(folder, "launcher's run folder")
    if last is None:
        return "not_ended"
    ended = last.get("ended")
    return "done" if isinstance(ended, str) and ended.startswith("done:") else "not_done"


def _dry_run(entry: Any) -> bool:
    """An invocation whose ``ended`` begins with ``dry run:`` (193.4, item 4); the text is compared
    here and never kept."""
    return isinstance(entry, Mapping) and isinstance(entry.get("ended"), str) and entry["ended"].startswith("dry run:")


def _read_log(path: Path, problems: list[str]) -> list[dict[str, Any]]:
    """The lines of a chain folder's ``run_case_log.jsonl``; refused where it cannot be read."""
    if not path.is_file():
        raise Refused(LOG_UNREADABLE)
    try:
        lines, unreadable, torn = pt._read_jsonl(path)
    except (OSError, UnicodeDecodeError):
        raise Refused(LOG_UNREADABLE) from None
    if unreadable:
        problems.append(f"{LOG_FILE}: {unreadable} line(s) are no JSON object (not read)")
    if torn:
        problems.append(f"{LOG_FILE}: a torn last line left out")
    return lines


def _sha256(path: Path | None) -> str | None:
    return lr.sha256_file(path) if path is not None else None


def _no_transcript(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    return {key: value for key, value in pairs if key != "transcript"}


def _json(path: Path | None, problems: list[str], what: str, *, record: bool = False) -> Any:
    if path is None or not path.is_file():
        return None
    try:
        text = path.read_text(encoding="utf-8")
        return json.loads(text, object_pairs_hook=_no_transcript) if record else json.loads(text)
    except (OSError, UnicodeDecodeError, ValueError) as error:
        problems.append(f"{what}: not read ({type(error).__name__})")
        return None


def _jsonl(path: Path, problems: list[str], what: str) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    try:
        lines, unreadable, torn = pt._read_jsonl(path)
    except OSError as error:
        problems.append(f"{what}: not read ({type(error).__name__})")
        return []
    if unreadable:
        problems.append(f"{what}: {unreadable} line(s) are no JSON object (not read)")
    if torn:
        problems.append(f"{what}: a torn last line left out")
    return lines


def _command(path: Path, problems: list[str]) -> dict[str, Any] | None:
    """The keys of ``COMMAND_KEYS`` of a command record (never ``inputs`` or ``argv``)."""
    data = _json(path, problems, path.name)
    if not isinstance(data, Mapping):
        return None
    return {key: data.get(key) for key in COMMAND_KEYS if key in data}


def _utc(text: Any) -> dt.datetime | None:
    if not isinstance(text, str) or not text:
        return None
    try:
        stamp = dt.datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    return stamp if stamp.tzinfo is not None else stamp.replace(tzinfo=dt.timezone.utc)


def _number(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    return number if math.isfinite(number) else None


def _rate(part: int, whole: int) -> float | None:
    return round(part / whole, 4) if whole else None


def _last_run_id(lines: Sequence[Mapping[str, Any]], stage: str) -> str | None:
    found = [str(line["run_id"]) for line in lines if line.get("stage") == stage and isinstance(line.get("run_id"), str)]
    return found[-1] if found else None


def _stage_file(run: Path, stage: str, name: str, lines: Sequence[Mapping[str, Any]]) -> Path | None:
    """``<stage>/<run_id>/<name>`` for the stage's last run id in ``status.jsonl``; else the
    newest ``<stage>/*/<name>`` by name."""
    run_id = _last_run_id(lines, stage)
    if run_id and _RUN_ID.fullmatch(run_id) and (run / stage / run_id / name).is_file():
        return run / stage / run_id / name
    holder = run / stage
    found = sorted(holder.glob(f"*/{name}")) if holder.is_dir() else []
    return found[-1] if found else None


class _Empty:
    """The fields left empty (``items``) and the fields filled with a reason beside them
    (``notes``), each with its code; only names of ``FIELDS`` and codes of ``REASONS``."""

    def __init__(self) -> None:
        self.items: list[dict[str, str]] = []
        self.notes: list[dict[str, str]] = []

    @staticmethod
    def _known(field: str, reason: str) -> None:
        if field not in FIELDS or reason not in REASONS:
            raise ValueError("a field or a reason outside FIELDS and REASONS")

    def __call__(self, field: str, reason: str) -> None:
        self._known(field, reason)
        if not any(item["field"] == field for item in self.items):
            self.items.append({"field": field, "reason": reason})

    def note(self, field: str, reason: str) -> None:
        self._known(field, reason)
        if not any(item["field"] == field for item in self.notes):
            self.notes.append({"field": field, "reason": reason})

    def codes(self) -> str | None:
        """The CSV file's column ``reasons``: ``FIELD:REASON`` for each, codes only."""
        return "; ".join(f"{x['field']}:{x['reason']}" for x in (*self.items, *self.notes)) or None


# -- the search: load_run on the launcher's run folder, its frame read inside the run folders only --


@contextlib.contextmanager
def _frames_inside(folders: Sequence[Path]) -> Iterator[None]:
    """``load_run`` with its frame looked for inside ``folders`` only (rule 3): the launcher's
    ``hv_frame.json``, or a file that the summary names by an absolute path inside them. A
    frame whose hash is not the summary's is not taken (a note)."""
    original = lr._frame_of

    def inside_only(folder: Path, summary: Mapping[str, Any], notes: list[str]):
        expected = summary.get("hv_frame_sha256")
        candidates = [folder / lr.FRAME_FILE]
        named = summary.get("hv_frame")
        if isinstance(named, str) and named and Path(named).is_absolute():
            candidates.append(Path(named))
        for path in candidates:
            if not path.is_file() or not any(_inside(path, root) for root in folders):
                continue
            frame, digest = lr.read_frame(path)
            if expected in (None, digest):
                return frame, digest, path
            notes.append("a frame file inside the run folders does not match the summary's frame hash; not taken")
        if isinstance(named, str) and named and not any(
            Path(named).is_absolute() and _inside(Path(named), root) for root in folders
        ):
            notes.append("the summary names a frame file outside the run folders (or by a relative path): not read")
        return None, expected if isinstance(expected, str) else None, None

    lr._frame_of = inside_only
    try:
        yield
    finally:
        lr._frame_of = original


def _load_search(launcher: Path, folders: Sequence[Path], problems: list[str]) -> lr.RunTables | None:
    try:
        with _frames_inside(folders):
            return lr.load_run(launcher)
    except Exception as error:  # noqa: BLE001 - the search's fields are left empty with a reason
        problems.append(f"the search {launcher.name}: not read ({type(error).__name__})")
        return None


# -- 1 to 3: identity, level, convergence -------------------------------------------------------------


def _identity(run: Path, chain: bool, command: Mapping[str, Any] | None, search_command: Mapping[str, Any] | None,
              level: Any, tables: lr.RunTables | None, empty: _Empty, why: str | None) -> dict[str, Any]:
    command = command or {}
    attempt = level.get("attempt") if isinstance(level, Mapping) else None
    attempt = {k: attempt.get(k) for k in ("counts", "exit", "interrupted")} if isinstance(attempt, Mapping) else None
    search_commit = (search_command or {}).get("commit")
    search = tables.search_folder if tables is not None else None
    out = {
        "run_name": run.name,
        "case": command.get("case"),
        "kind": command.get("kind"),
        "machine": command.get("machine"),
        "commit": command.get("commit"),
        "search_commit": search_commit if search_commit not in (None, command.get("commit")) else None,
        "launcher_commits": list(tables.facts.get("code_commits") or []) if tables is not None else None,
        "attempt": attempt,
        "level_json_sha256": _sha256(run / LEVEL_FILE),
        "paper_summary_sha256": _sha256(search / lr.PAPER_SUMMARY) if search is not None else None,
        "pareto_front_sha256": _sha256(search / lr.FRONT_FILE) if search is not None else None,
        "search_folder": search.relative_to(run).as_posix() if search is not None and _inside(search, run) else (
            search.name if search is not None else None),
    }
    if not chain:
        for field in ("case", "kind", "machine", "commit", "attempt", "level_json_sha256"):
            empty(field, "not_a_chain_folder")
    else:
        if not command:
            for field in ("case", "kind", "machine", "commit"):
                empty(field, "no_command_record")
        if attempt is None:
            empty("attempt", "no_level_file" if not (run / LEVEL_FILE).is_file() else "no_attempt_in_level_file")
        if out["level_json_sha256"] is None:
            empty("level_json_sha256", "no_level_file")
    if out["paper_summary_sha256"] is None:
        empty("paper_summary_sha256", (why or "no_search_folder") if search is None else "no_paper_summary")
    if out["pareto_front_sha256"] is None:
        empty("pareto_front_sha256", (why or "no_search_folder") if search is None else "no_pareto_front")
    if tables is not None and tables.facts.get("code_commit") and not out["commit"]:
        out["commit"] = tables.facts.get("code_commit")
    return out


def _level(run: Path, chain: bool, level: Any, tables: lr.RunTables | None, separate: bool,
           problems: list[str], empty: _Empty) -> dict[str, Any]:
    notes: list[str] = []
    chain_level = ri._chain_level(run, notes) if chain and (run / LEVEL_FILE).is_file() else None
    problems.extend(f"level: {n}" for n in notes)
    found, why = ri.search_level(tables) if tables is not None else (None, [])
    out = {"value": chain_level, "source": LEVEL_FILE if chain_level is not None else None,
           "level_json": chain_level, "search_evidence": found, "search_evidence_short_of": why}
    if (separate or not chain) and found in ri.LEVELS_SEARCH:
        out["value"], out["source"] = found, "search evidence (results_index.search_level)"
    if out["value"] is None:
        empty("level", "no_level_file" if chain else "no_search_folder")
    return out


def _convergence(run: Path, chain: bool, lines: Sequence[Mapping[str, Any]], problems: list[str],
                 empty: _Empty) -> dict[str, Any]:
    path = _stage_file(run, "accept", ACCEPTANCE_FILE, lines) if chain else None
    data = _json(path, problems, ACCEPTANCE_FILE)
    if not isinstance(data, Mapping):
        if not chain:
            empty("convergence", "not_a_chain_folder")
            return {"value": None, "reason": "not_a_chain_folder"}
        empty("accepted", "not_reached")
        empty("searchable", "not_reached")
        empty.note("convergence", "not_reached")
        return {"value": "fail", "reason": "not_reached", "accepted": None, "searchable": None, "lines": None}
    blocking = data.get("blocking")
    passed = {}
    for line in blocking if isinstance(blocking, list) else []:
        if isinstance(line, Mapping) and line.get("id") in CONVERGENCE_LINES:
            passed[str(line["id"])] = line.get("passed") is True
    ok = all(passed.get(name) is True for name in CONVERGENCE_LINES)
    missing = [name for name in CONVERGENCE_LINES if name not in passed]
    if not ok:
        empty.note("convergence", "lines_missing" if missing else "a_line_failed")
    return {
        "value": "pass" if ok else "fail",
        "reason": None if ok else ("lines_missing" if missing else "a_line_failed"),
        "lines": passed,
        "accepted": data.get("accepted") if isinstance(data.get("accepted"), bool) else None,
        "searchable": data.get("searchable") if isinstance(data.get("searchable"), bool) else None,
        "source": path.relative_to(run).as_posix() if path is not None else None,
    }


# -- 4: the consistency sheet --------------------------------------------------------------------------


def _inserted(unit_id: str | None, kind: Any) -> str | None:
    if unit_id:
        for prefix in INSERTED_PREFIXES:
            if unit_id.startswith(prefix):
                return f"inserted ({prefix})"
        if RECYCLE_ID.fullmatch(unit_id):
            return "inserted (Recycle)"
    if isinstance(kind, str) and kind.strip().lower() == "recycle":
        return "inserted (Recycle)"
    return None


def _names(items: Any) -> list[str]:
    out = []
    for item in items if isinstance(items, list) else []:
        name = item.get("hysys_name") if isinstance(item, Mapping) else item
        if isinstance(name, str):
            out.append(name)
    return out


def _streams_and_connections(ops: Mapping[str, Mapping[str, Any]], stream_ids: Mapping[str, str],
                             listed: Sequence[str], energy: set[str]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    producers: dict[str, list[str]] = {}
    consumers: dict[str, list[str]] = {}
    for name, op in ops.items():
        for stream in _names(op.get("products")):
            producers.setdefault(stream, []).append(name)
        for stream in _names(op.get("feeds")):
            consumers.setdefault(stream, []).append(name)
    order = list(dict.fromkeys([*listed, *producers, *consumers]))
    streams = []
    pairs: Counter[tuple[str, str]] = Counter()
    for name in order:
        if name in energy:
            continue
        sources, targets = producers.get(name, []), consumers.get(name, [])
        streams.append({
            "id": stream_ids.get(name), "hysys_name": name,
            "from": "; ".join(sources) or None, "to": "; ".join(targets) or None,
        })
        for a in sources:
            for b in targets:
                pairs[(a, b)] += 1
    connections = [{"from": a, "to": b, "streams": n} for (a, b), n in pairs.items()]
    return streams, connections


def _kind(kind: Any) -> dict[str, Any]:
    """A unit's kind, or none with the reason ``not_in_source`` where the source has no type."""
    return {"kind": kind} if isinstance(kind, str) and kind else {"kind": None, "kind_reason": "not_in_source"}


def _from_d0(data: Mapping[str, Any]) -> dict[str, Any]:
    table = data.get("handle_table") if isinstance(data.get("handle_table"), Mapping) else {}
    units_table = table.get("units") if isinstance(table.get("units"), Mapping) else {}
    streams_table = table.get("streams") if isinstance(table.get("streams"), Mapping) else {}
    energy_table = table.get("energy_streams") if isinstance(table.get("energy_streams"), Mapping) else {}
    ops_raw = data.get("structure_operations") if isinstance(data.get("structure_operations"), Mapping) else {}
    ops = {str(k): v for k, v in ops_raw.items() if isinstance(v, Mapping)}
    energy = {str(v.get("hysys_name")) for v in energy_table.values() if isinstance(v, Mapping) and v.get("hysys_name")}
    unit_ids = {str(v["hysys_name"]): str(k) for k, v in units_table.items()
                if isinstance(v, Mapping) and isinstance(v.get("hysys_name"), str)}
    object_of: dict[str, str] = {}
    for key, value in units_table.items():
        if isinstance(value, Mapping) and value.get("substituted_by"):
            for name in _names(value.get("objects")):
                object_of[name] = str(key)
    units = []
    for name, op in ops.items():
        unit_id = unit_ids.get(name)
        mark = _inserted(unit_id, op.get("type"))
        if unit_id is None and name in object_of:
            mark = f"object of the substituted unit {object_of[name]}"
        units.append({"id": unit_id, "hysys_name": name, **_kind(op.get("type")), "mark": mark})
    for key, value in units_table.items():
        if not isinstance(value, Mapping):
            continue
        if value.get("substituted_by"):
            units.append({"id": str(key), "hysys_name": None, "kind": None,
                          "mark": f"substituted by {value.get('substituted_by')}",
                          "objects": _names(value.get("objects"))})
        elif value.get("hysys_name") not in ops:
            units.append({"id": str(key), "hysys_name": value.get("hysys_name"), **_kind(value.get("type")),
                          "mark": _inserted(str(key), value.get("type")) or "not among the operations read back"})
    stream_ids = {str(v["hysys_name"]): str(k) for k, v in streams_table.items()
                  if isinstance(v, Mapping) and isinstance(v.get("hysys_name"), str)}
    streams, connections = _streams_and_connections(ops, stream_ids, list(stream_ids), energy)
    basis = data.get("basis_change") if isinstance(data.get("basis_change"), Mapping) else {}
    components = basis.get("components_after") if isinstance(basis.get("components_after"), list) else None
    components_source = "basis_change.components_after"
    if components is None and isinstance(data.get("component_order"), list):
        components, components_source = data["component_order"], "component_order"
    completion = data.get("completion") if isinstance(data.get("completion"), Mapping) else {}
    package = basis.get("package_after")
    package_source = "basis_change.package_after"
    if not isinstance(package, str) or not package:
        to = (completion.get("property_package") or {}).get("to") if isinstance(completion.get("property_package"), Mapping) else None
        package, package_source = (to, "completion.property_package.to") if isinstance(to, str) else (None, None)
    return {
        "units": units, "streams": streams, "connections": connections,
        "components": [str(c) for c in components] if components is not None else None,
        "components_source": components_source if components is not None else None,
        "property_package": package, "property_package_source": package_source,
    }


def _from_topology(data: Mapping[str, Any]) -> dict[str, Any]:
    units_raw = data.get("units") if isinstance(data.get("units"), Mapping) else {}
    units, ops = [], {}
    for key, value in units_raw.items():
        if not isinstance(value, Mapping):
            continue
        name = value.get("name") if isinstance(value.get("name"), str) else str(key)
        kind = value.get("type", value.get("kind"))
        units.append({"id": str(key), "hysys_name": name, **_kind(kind), "mark": _inserted(str(key), kind)})
        ops[name] = value
    streams, connections = _streams_and_connections(ops, {}, [], set())
    return {"units": units, "streams": streams, "connections": connections, "components": None,
            "components_source": None, "property_package": None, "property_package_source": None}


def _consistency(run: Path, chain: bool, lines: Sequence[Mapping[str, Any]], problems: list[str],
                 empty: _Empty) -> dict[str, Any]:
    source, path, got = None, None, None
    if chain:
        path = _stage_file(run, "d0", D0_RECORD, lines)
        data = _json(path, problems, D0_RECORD)
        if isinstance(data, Mapping):
            source, got = D0_RECORD, _from_d0(data)
        elif (run / TOPOLOGY).is_file():
            path = run / TOPOLOGY
            data = _json(path, problems, TOPOLOGY.name)
            if isinstance(data, Mapping):
                source, got = TOPOLOGY.name, _from_topology(data)
    if got is None:
        got = {"units": [], "streams": [], "connections": [], "components": None, "components_source": None,
               "property_package": None, "property_package_source": None}
        empty("consistency_source", "not_a_chain_folder" if not chain else "no_d0_record_or_topology")
    elif got["components"] is None:
        empty("model_components", "not_in_source")
    units = got["units"]
    if any(u.get("kind_reason") for u in units):
        empty("model_unit_kind", "not_in_source")
    counts = {
        "units": len(units),
        "units_inserted": sum(1 for u in units if str(u.get("mark") or "").startswith("inserted")),
        "units_substituted": sum(1 for u in units if str(u.get("mark") or "").startswith("substituted")),
        "streams": len(got["streams"]),
        "connections": len(got["connections"]),
        "components": len(got["components"]) if got["components"] is not None else None,
    }
    for field in BY_HAND:
        empty(field, "by_hand")
    return {
        "source": source,
        "source_file": path.relative_to(run).as_posix() if source is not None and path is not None else None,
        "source_sha256": _sha256(path) if source is not None else None,
        "counts": counts,
        "scores_by_hand": {"units": None, "streams": None, "connections": None, "components": None},
        **got,
    }


def _cell(text: Any) -> str:
    return "" if text is None else str(text).replace("|", "\\|").replace("\n", " ")


def consistency_sheet(name: str, c: Mapping[str, Any]) -> str:
    """The Markdown sheet for scoring by hand; the scores are left blank."""
    counts = c["counts"]
    out = [
        f"# Consistency sheet: {name}",
        "",
        "For Haochen's scoring by hand against the drawing; the four scores are not computed here.",
        "",
        "Streams and units that the builder added carry no mark here, and the connections run through the "
        "inserted units (tees, mixers, recycles), so the counts can be larger than the drawing's.",
        "",
        f"Source: {c['source'] or 'none'}" + (f" (`{c['source_file']}`, SHA-256 {c['source_sha256']})" if c["source"] else ""),
        "",
        "| Units | Inserted | Substituted | Material streams | Connections | Components |",
        "|---|---|---|---|---|---|",
        "| " + " | ".join(_cell(counts[k]) for k in ("units", "units_inserted", "units_substituted", "streams",
                                                     "connections", "components")) + " |",
        "",
        f"Property package: {_cell(c['property_package']) or 'not in the source'}",
        "",
        "## Scores (by hand)",
        "",
        "- Units: ",
        "- Material streams: ",
        "- Connections: ",
        "- Components and property package: ",
        "",
        "## Units",
        "",
        "| # | Id | HYSYS name | Kind | Mark |",
        "|---|---|---|---|---|",
    ]
    for i, u in enumerate(c["units"], start=1):
        mark = u.get("mark") or ""
        if u.get("objects"):
            mark = f"{mark}: {', '.join(u['objects'])}"
        kind = _cell(u.get("kind")) or ("not in source" if u.get("kind_reason") else "")
        out.append(f"| {i} | {_cell(u.get('id'))} | {_cell(u.get('hysys_name'))} | {kind} | {_cell(mark)} |")
    out += ["", "## Material streams", "", "| # | Id | HYSYS name | From | To |", "|---|---|---|---|---|"]
    for i, s in enumerate(c["streams"], start=1):
        out.append(f"| {i} | {_cell(s.get('id'))} | {_cell(s.get('hysys_name'))} | {_cell(s.get('from')) or '-'} | "
                   f"{_cell(s.get('to')) or '-'} |")
    out += ["", "## Connections (distinct unit to unit)", "", "| # | From | To | Streams |", "|---|---|---|---|"]
    for i, k in enumerate(c["connections"], start=1):
        out.append(f"| {i} | {_cell(k['from'])} | {_cell(k['to'])} | {k['streams']} |")
    out += ["", "## Components", ""]
    if c["components"] is None:
        out.append("Not in the source.")
    else:
        out += ["| # | Component |", "|---|---|"]
        out += [f"| {i} | {_cell(x)} |" for i, x in enumerate(c["components"], start=1)]
    return "\n".join(out) + "\n"


# -- 5: autonomy -------------------------------------------------------------------------------------------


def _autonomy(run: Path, chain: bool, command: Mapping[str, Any] | None, search_command: Mapping[str, Any] | None,
              level: Any, lines: Sequence[Mapping[str, Any]], log: Sequence[Mapping[str, Any]],
              launchers: Sequence[Path], by_hand: str | None, problems: list[str]) -> dict[str, Any]:
    signs: list[dict[str, Any]] = []

    def sign(code: str, where: str) -> None:
        signs.append({"sign": code, "where": where})

    if chain:
        if not command:  # nothing tells how the run was started: one sign, not the signs of its keys
            sign("no_command_record", COMMAND_FILE)
        command = command or {}
        if command.get("fork_from"):
            sign("copied_fork", COMMAND_FILE)
        elif any(line.get("stage") == "fork" and line.get("mode") == "copied" for line in lines):
            sign("copied_fork", STATUS_FILE)
        if command and command.get("fake") is True:
            sign("fake", COMMAND_FILE)
        if command and command.get("live_llm") is not True:
            sign("live_llm_not_on", COMMAND_FILE)
        if command and command.get("agents") != "on":
            sign("agents_not_on", COMMAND_FILE)
        if command.get("remark"):
            sign("remark", COMMAND_FILE)
        if search_command:  # the four checks of a command record, on the search line's own (item (d))
            if search_command.get("fake") is True:
                sign("fake", SEARCH_COMMAND_FILE)
            if search_command.get("live_llm") is not True:
                sign("live_llm_not_on", SEARCH_COMMAND_FILE)
            if search_command.get("agents") != "on":
                sign("agents_not_on", SEARCH_COMMAND_FILE)
            if search_command.get("remark"):
                sign("remark", SEARCH_COMMAND_FILE)
        if any(line.get("event") == "end" and line.get("interrupted") for line in log):
            sign("interrupted", LOG_FILE)
        attempt = level.get("attempt") if isinstance(level, Mapping) else None
        if isinstance(attempt, Mapping) and attempt.get("interrupted"):
            sign("interrupted", LEVEL_FILE)
        starts = [line for line in log if line.get("event") == "start"]
        base = sum(1 for line in starts if line.get("search_only") is not True)
        if base > 1 or len(starts) - base > 1 or len(starts) > LINES_OF_KIND.get(str(command.get("kind")), 2):
            sign("more_starts_than_lines", LOG_FILE)
        if any(d.is_dir() and d.name.startswith(STOPPED_SEARCH) for d in run.iterdir()):
            sign("search_stopped_folder", run.name)
        holder = run / "basis"
        basis_runs = sorted(d for d in holder.iterdir() if d.is_dir()) if holder.is_dir() else []
        for i, folder in enumerate(basis_runs):
            if (folder / QUESTIONS_FILE).is_file() and i < len(basis_runs) - 1:
                sign("basis_questions_then_basis_again", f"basis/{folder.name}")
                break
    for launcher in launchers:
        manifest = _json(launcher / lr.RUN_MANIFEST, problems, lr.RUN_MANIFEST)
        invocations = manifest.get("invocations") if isinstance(manifest, Mapping) else None
        # a dry run's invocation is no resume: only the others are counted (193.4, item 4)
        if isinstance(invocations, list) and sum(1 for entry in invocations if not _dry_run(entry)) > 1:
            sign("launcher_invocations_more_than_one", f"{launcher.name}/{lr.RUN_MANIFEST}")
    auto = "pass" if not signs else "fail"
    return {
        "signs": signs, "autonomy_auto": auto, "autonomy_by_hand": by_hand,
        "value": by_hand or auto, "source": "by hand" if by_hand else "signs",
    }


# -- 6 and 7: the front and its hypervolume ------------------------------------------------------------


def _front(tables: lr.RunTables | None, empty: _Empty, why: str | None) -> dict[str, Any]:
    if tables is None:
        for field in ("front_verified_points", "front_points", "front_verification"):
            empty(field, why or "no_search_folder")
        return {"verified_points": None, "points": None, "verification": None, "not_shown": None}
    f = tables.facts
    if f.get("front_verification") is None:
        empty("front_verification", "not_in_paper_summary")
    return {
        "verified_points": f.get("verified_front_points"),
        "points": f.get("front_points"),
        "verification": f.get("front_verification"),
        "not_shown": bool(f.get("front_not_shown")),
    }


def _hypervolume(tables: lr.RunTables | None, empty: _Empty, why: str | None) -> dict[str, Any]:
    out: dict[str, Any] = {"value": None, "base_box": None, "ratio": None, "margin": None, "frame_sha256": None,
                           "verified_points_used": 0, "verified_points_skipped": 0, "points_beyond_reference": 0,
                           "final_hv_search_rows": None, "reason": None}
    if tables is None:
        out["reason"] = why or "no_search_folder"
        for field in ("hv_verified_front", "final_hv_search_rows"):
            empty(field, out["reason"])
        return out
    out["final_hv_search_rows"] = _number(tables.facts.get("final_hv"))
    if out["final_hv_search_rows"] is None:
        empty("final_hv_search_rows", "not_in_paper_summary")
    frame = tables.frame
    if not isinstance(frame, Mapping):
        out["reason"] = "no_frame_in_run_folder"
        empty("hv_verified_front", out["reason"])
        return out
    out["frame_sha256"] = tables.frame_sha256
    names = lr.OBJECTIVES
    reference = [float(frame["reference"][k]) for k in names]
    out["margin"] = _number(frame.get("margin"))
    out["base_box"] = math.prod(reference)  # the base sits at z = 0 on every axis
    verified = [p for p in tables.front if p.get("verified")]
    points = []
    for p in verified:
        if all(_number(p.get(k)) is not None for k in names):
            points.append([(float(p[k]) - float(frame["base"][k])) / float(frame["scale"][k]) for k in names])
    out["verified_points_used"] = len(points)
    out["verified_points_skipped"] = len(verified) - len(points)
    out["points_beyond_reference"] = sum(1 for z in points if any(a >= r for a, r in zip(z, reference, strict=True)))
    if out["verified_points_skipped"]:
        empty.note("verified_points_skipped", "verified_point_without_objective")
    if not verified:
        out["value"], out["reason"] = 0.0, "no_verified_front"
        empty("hv_verified_front", "no_verified_front")  # the value stays 0: the line names the reason
    elif not points:
        out["reason"] = "verified_point_without_objective"
        empty("hv_verified_front", out["reason"])
        return out
    else:
        try:  # the import and the call in one guarded block: numpy or moocore missing or failing
            from sketch2sim.optim.engine.hypervolume import hypervolume

            out["value"] = float(hypervolume(points, reference))
        except Exception as error:  # noqa: BLE001 - the field stays empty with its reason
            out["reason"] = f"hypervolume_unavailable ({type(error).__name__})"
            empty("hv_verified_front", "hypervolume_unavailable")
            return out
    out["ratio"] = out["value"] / out["base_box"] if out["base_box"] else None
    return out


# -- 8 and 9: wall time and cost -------------------------------------------------------------------------


def _wall_time(run: Path, chain: bool, log: Sequence[Mapping[str, Any]], lines: Sequence[Mapping[str, Any]],
               separate: lr.RunTables | None, empty: _Empty, fork_from: bool = False) -> dict[str, Any]:
    commands: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None
    for line in log:
        event, stamp = line.get("event"), _utc(line.get("utc"))
        if event == "start":
            if current is not None:
                commands.append(current)
            current = {"start": stamp, "end": None, "search_only": line.get("search_only") is True}
        elif event == "end" and current is not None:
            current["end"] = stamp
            commands.append(current)
            current = None
    if current is not None:
        commands.append(current)
    durations = [(c["end"] - c["start"]).total_seconds() for c in commands if c["start"] and c["end"]]
    starts = [c["start"] for c in commands if c["start"]]
    ends = [c["end"] for c in commands if c["end"]]
    stages = []
    for line in lines:
        start, end = _utc(line.get("start")), _utc(line.get("end"))
        stages.append({
            "stage": line.get("stage"), "mode": line.get("mode"), "exit_code": line.get("exit_code"),
            "minutes": round((end - start).total_seconds() / 60.0, 4) if start and end else None,
        })
    fork = next((line for line in reversed(lines) if line.get("stage") == "fork"), None)
    fork_mode = fork.get("mode") if fork is not None else None
    launcher_s = _number(separate.facts.get("wall_s")) if separate is not None else None
    if separate is not None and launcher_s is None:
        summary = _json(separate.search_folder / lr.PAPER_SUMMARY, [], lr.PAPER_SUMMARY) if separate.search_folder else None
        launcher_s = _number(summary.get("wall_s")) if isinstance(summary, Mapping) else None
    out = {
        "commands": len(commands),
        "commands_without_end": sum(1 for c in commands if c["end"] is None),
        "chain_s": round(sum(durations), 3) if durations else None,
        "launcher_s": launcher_s,
        "value_s": None,
        "span_s": round((max(ends) - min(starts)).total_seconds(), 3) if starts and ends else None,
        "stage_minutes": stages,
        "fork_mode": fork_mode,
        "fork_copied": fork_mode == "copied" or fork_from,
        "fork_minutes_stored": None,
    }
    parts = [v for v in (out["chain_s"], launcher_s) if v is not None]
    out["value_s"] = round(sum(parts), 3) if parts else None
    if out["commands_without_end"]:  # a sum without that command's time would be too small
        out["value_s"], out["span_s"] = None, None
        empty("wall_time_s", "command_without_end")
        empty("wall_span_s", "command_without_end")
    if out["value_s"] is None:
        empty("wall_time_s", "no_run_case_log" if chain else "not_a_chain_folder")
    if out["span_s"] is None:
        empty("wall_span_s", "no_run_case_log" if chain else "not_a_chain_folder")
    if separate is not None and launcher_s is None:
        empty("launcher_wall_s", "not_in_paper_summary")
    if out["fork_copied"]:  # the fork's mode copied, or a command record that holds fork_from (190.8, item 4)
        empty("fork_minutes_stored", "copied_fork")
    if fork_mode is None:
        empty("fork_mode", "no_fork_line" if chain else "not_a_chain_folder")
    return out


def _tokens_of(lines: Sequence[Mapping[str, Any]]) -> int:
    return sum(lr._usage_total(line.get("usage")) for line in lines)


def _cost(run: Path, chain: bool, usd: float | None, agent_tokens: int, copied: bool, problems: list[str],
          empty: _Empty) -> dict[str, Any]:
    fork_log = run / FORK_CALL_LOG
    fork_tokens = _tokens_of(_jsonl(fork_log, problems, "fork/logs/llm_calls.jsonl")) if chain and fork_log.is_file() else None
    if usd is None:
        empty("api_cost_usd", "by_hand")
    if copied:  # the log is the stored fork's: kept apart, under its own name
        empty("fork_tokens", "copied_fork")
    elif fork_tokens is None:
        empty("fork_tokens", "no_fork_call_log" if chain else "not_a_chain_folder")
    return {
        "usd": usd, "source": "--api-cost-usd" if usd is not None else None,
        "agent_tokens": agent_tokens, "fork_tokens": None if copied else fork_tokens,
        "fork_tokens_stored": fork_tokens if copied else None,
    }


# -- 10 to 12: the agents ------------------------------------------------------------------------------------


def refusal_class(problems: Any) -> str:
    """The class of one refused try, from the first of its problems as the harness words them
    (``_harness._check``); the text itself is never kept."""
    first = next((p for p in problems if isinstance(p, str)), None) if isinstance(problems, list) else None
    if first is None:
        return "unknown"
    if first.startswith("the answer is not valid JSON"):
        return "invalid_json"
    if first.startswith("the answer must be one JSON object"):
        return "not_object"
    if first.startswith("the check in code failed:"):
        return "check_error"
    if _SCHEMA_PROBLEM.match(first):
        return "schema"
    return "agent_check"


def _blank() -> dict[str, Any]:
    return {**{k: 0 for k in AGENT_COUNT_KEYS}, "seconds": 0.0, **{k: Counter() for k in AGENT_COUNTER_KEYS},
            **{k: 0 for k in HANDBOOK_KEYS}}


def _agents_folders(run: Path, chain: bool, launchers: Sequence[Path]) -> list[tuple[str, str | None, Path]]:
    out: list[tuple[str, str | None, Path]] = []
    seen: set[Path] = set()
    for side, name, folder in ([("chain", None, run / lr.AGENTS_DIR)] if chain else []) + [
        ("search", launcher.name, launcher / lr.AGENTS_DIR) for launcher in launchers
    ]:
        here = folder.resolve()
        if here not in seen and folder.is_dir():
            seen.add(here)
            out.append((side, name, folder))
    return out


def _count_folder(folder: Path, counts: dict[str, dict[str, Any]], problems: list[str]) -> int:
    """Add one agents folder's calls to ``counts``; returns the folder's token sum."""
    tries = _jsonl(folder / lr.CALL_LOG, problems, f"{folder.parent.name}/agents/{lr.CALL_LOG}")
    record_calls: dict[str, set[str]] = {}
    for path in sorted(folder.glob("*.json")):
        if path.name in (lr.AGENT_SUMMARY, lr.MODEL_PIN, pt.HANDBOOK_VECTORS):
            continue
        rec = _json(path, problems, f"agents/{path.name}", record=True)
        if not isinstance(rec, Mapping) or rec.get("format") != lr.RECORD_FORMAT:
            continue
        agent = str(rec.get("agent"))
        c = counts.setdefault(agent, _blank())
        record_calls.setdefault(agent, set()).add(str(rec.get("call_id")))
        c["calls"] += 1
        outcomes = [str(o) for o in rec.get("try_outcomes") or []] if isinstance(rec.get("try_outcomes"), list) else []
        errors = rec.get("errors") if isinstance(rec.get("errors"), list) else []
        c["tries"] += len(outcomes)
        if not outcomes:
            c["calls_without_try"] += 1
        else:
            first = outcomes[0]
            if first in ANSWERED:
                c["first_tries_answered"] += 1
            if first == "rejected":
                c["first_answers_refused"] += 1
                c["first_refusals_by_class"][refusal_class(errors[0] if errors else None)] += 1
                if rec.get("source") == "llm":
                    c["refused_then_accepted"] += 1
                elif rec.get("source") == "fallback":
                    c["refused_then_fallback"] += 1
            elif first in OTHER_ENDS:
                c["first_tries_other"][first] += 1
            elif first != "accepted":
                c["first_tries_other"]["unknown"] += 1
        for i, outcome in enumerate(outcomes):
            if outcome == "rejected":
                c["refused_tries"] += 1
                c["refused_tries_by_class"][refusal_class(errors[i] if i < len(errors) else None)] += 1
        if rec.get("source") == "fallback":
            c["fallbacks"] += 1
            c["fallback_reasons"][str(rec.get("fallback_reason"))] += 1
    total = 0
    line_calls: dict[str, set[str]] = {}
    for line in tries:
        agent = str(line.get("agent"))
        c = counts.setdefault(agent, _blank())
        tokens = lr._usage_total(line.get("usage"))
        c["tokens"] += tokens
        total += tokens
        seconds = _number(line.get("duration_s"))
        c["seconds"] = round(c["seconds"] + (seconds or 0.0), 3)
        line_calls.setdefault(agent, set()).add(str(line.get("call_id")))
    for agent, ids in line_calls.items():
        counts[agent]["calls_without_record"] += len(ids - record_calls.get(agent, set()))
    return total


def _handbook_folder(folder: Path, label: str, counts: dict[str, dict[str, Any]], problems: list[str]) -> None:
    got = pt._handbook_folder(folder, label, problems)
    if got is None:
        return
    switch = {v: k for k, v in pt.SWITCH_NAME.items()}
    for name, e in got["agents"].items():
        c = counts.setdefault(switch.get(name, name), _blank())
        c["calls_with_cards"] += e["calls"]
        c["calls_retrieval_failed"] += e["failed"]
        c["retrievals"] += e["lines"]
        c["retrievals_embedding"] += e["modes"].get("embedding", 0)
        c["retrievals_exact_only"] += e["modes"].get("exact_only", 0)
        c["returned_exact"] += e["stages"].get("exact", 0)
        c["returned_nearest"] += e["stages"].get("nearest", 0)
        c["cards_shown"] += e["shown"]
        c["cards_cited"] += e["named"]
        c["cited_not_shown"] += e["not_shown"]


def _plain(c: Mapping[str, Any]) -> dict[str, Any]:
    out = {k: (dict(sorted(v.items())) if isinstance(v, Counter) else v) for k, v in c.items()}
    out["refusal_rate_answered"] = _rate(c["first_answers_refused"], c["first_tries_answered"])
    out["refusal_rate_calls"] = _rate(c["first_answers_refused"], c["calls"])
    return out


def _total(counts: Mapping[str, Mapping[str, Any]], names: Sequence[str]) -> dict[str, Any]:
    total = _blank()
    for name in names:
        c = counts.get(name)
        if c is None:
            continue
        for key, value in c.items():
            if key in AGENT_COUNTER_KEYS:
                total[key].update(Counter({k: int(v) for k, v in dict(value).items()}))
            elif key in total and not key.startswith("refusal_rate"):
                total[key] = round(total[key] + value, 3) if key == "seconds" else total[key] + value
    return _plain(total)


def _agents(run: Path, chain: bool, launchers: Sequence[Path], problems: list[str]) -> dict[str, Any]:
    counts: dict[str, dict[str, Any]] = {}
    tokens = 0
    folders = _agents_folders(run, chain, launchers)
    for side, name, folder in folders:
        label = run.name if side == "chain" else f"{run.name}/{name}"
        tokens += _count_folder(folder, counts, problems)
        try:
            _handbook_folder(folder, label, counts, problems)
        except Exception as error:  # noqa: BLE001 - the handbook's fields stay as counted so far
            problems.append(f"handbook of {label}: not read ({type(error).__name__})")
    others = sorted(set(counts) - set(AGENTS))
    if others:
        problems.append(f"call records of agents outside the eight: {', '.join(others)} (not in the totals)")
    return {
        "folders": [{"side": side, "search_run": name, "folder": folder.relative_to(run).as_posix()
                     if _inside(folder, run) else f"{folder.parent.name}/{folder.name}"} for side, name, folder in folders],
        "per_agent": {name: _plain(counts.get(name, _blank())) for name in (*AGENTS, *others)},
        "totals": {"seven": _total(counts, SEVEN), "all_eight": _total(counts, AGENTS)},
        "tokens": tokens,
    }


# -- one run ------------------------------------------------------------------------------------------------


def _launchers(run: Path, chain: bool, lines: Sequence[Mapping[str, Any]],
               search_run: Path | None) -> tuple[list[Path], Path | None, Path | None]:
    """``(every launcher's run folder, the one whose search is measured, the separate one)``."""
    if not chain:
        return [run], run, None
    holder = run / lr.SEARCH_DIR
    inside = sorted(d for d in holder.iterdir() if d.is_dir()) if holder.is_dir() else []
    own = _last_run_id(lines, "search")
    main = next((d for d in inside if d.name == own), inside[-1] if inside else None)
    if search_run is not None:
        return [*inside, search_run], search_run, search_run
    return inside, main, None


def measure(run: Path, *, search_run: Path | None = None, api_cost_usd: float | None = None,
            autonomy_by_hand: str | None = None) -> dict[str, Any]:
    """Every field of one run, as the JSON file holds them."""
    problems: list[str] = []
    empty = _Empty()
    if search_run is not None and _inside(search_run, run):
        raise Refused("--search-run lies inside the run folder")
    _check_links(run, "run folder")
    if search_run is not None:
        _check_links(search_run, "--search-run folder")
    chain = (run / COMMAND_FILE).is_file() or (run / STATUS_FILE).is_file() or (run / LOG_FILE).is_file()
    if not chain and not (run / lr.RUN_MANIFEST).is_file():
        chain = True  # a chain folder without its records: the refusal below says so
    for folder, what in ((None if chain else run, "run folder"), (search_run, "--search-run folder")):
        if folder is not None:  # a launcher's run folder: its last invocation has ended (190.8, item 4)
            not_ended = _launcher_not_ended(folder, what)
            if not_ended:
                raise Refused(not_ended)
    lines = _jsonl(run / STATUS_FILE, problems, STATUS_FILE) if chain else []
    log = _read_log(run / LOG_FILE, problems) if chain else []
    unfinished = _unfinished(log) if chain else None
    if unfinished:
        raise Refused(unfinished)
    command = _command(run / COMMAND_FILE, problems) if chain else None
    search_command = _command(run / SEARCH_COMMAND_FILE, problems) if chain else None
    level_data = _json(run / LEVEL_FILE, problems, LEVEL_FILE) if chain else None
    if chain and not lines:
        empty("stage_minutes", "no_status_lines")
    launchers, main, separate = _launchers(run, chain, lines, search_run)
    # how the measured launcher's last invocation ended, by a code (193.4, item 4); where it has not ended (a
    # search child that the chain ended at its deadline, or without its records), its search is not read
    end = _launcher_end(main) if main is not None else None
    cut = end == "not_ended"
    folders = [run] + ([separate] if separate is not None else [])
    loaded = _load_search(main, folders, problems) if main is not None and not cut else None
    if loaded is not None:
        problems.extend(f"search: {note}" for note in loaded.notes)
    # the search's fields come from a search folder read; without one each is empty with its reason
    tables = loaded if loaded is not None and loaded.search_folder is not None else None
    why = "search_not_ended" if cut else (
        "no_search_folder" if main is None or (loaded is not None and loaded.search_folder is None) else (
            "search_unreadable" if loaded is None else None))
    if end == "not_done":  # an exit 9 or another stop, which may be resumed: the fields are read as they stand
        empty.note("search_end", "launcher_not_done")
    agents = _agents(run, chain, launchers, problems)
    wall = _wall_time(run, chain, log, lines, tables if separate is not None else None, empty,
                      bool((command or {}).get("fork_from")))
    data = {
        "format": FORMAT,
        "tool": {"name": TOOL, "commit": _tool_commit(), "dirty": _tool_dirty()},
        "made_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "run_folder": str(run),
        "search_run": str(separate) if separate is not None else None,
        "search_end": {"launcher": main.name if main is not None else None, "end": end},
        "identity": _identity(run, chain, command, search_command, level_data, tables, empty, why),
        "level": _level(run, chain, level_data, tables, separate is not None, problems, empty),
        "convergence": _convergence(run, chain, lines, problems, empty),
        "consistency": _consistency(run, chain, lines, problems, empty),
        "autonomy": _autonomy(run, chain, command, search_command, level_data, lines, log, launchers, autonomy_by_hand,
                              problems),
        "front": _front(tables, empty, why),
        "hypervolume": _hypervolume(tables, empty, why),
        "wall_time": wall,
        "api_cost": _cost(run, chain, api_cost_usd, agents["tokens"], wall["fork_copied"], problems, empty),
        "agents": agents,
    }
    data["empty"] = empty.items
    data["reasons"] = empty.notes
    data["reason_codes"] = empty.codes()
    data["problems"] = problems
    data["csv_row"] = csv_row(data)
    return data


def _tool_commit() -> str | None:
    try:
        done = subprocess.run(["git", "--no-optional-locks", "-C", str(REPO), "rev-parse", "HEAD"], capture_output=True,
                              text=True, timeout=30, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return done.stdout.strip() or None if done.returncode == 0 else None


def _tool_dirty() -> bool | None:
    try:
        done = subprocess.run(["git", "--no-optional-locks", "-C", str(REPO), "status", "--porcelain", "--", "tools/paper"],
                              capture_output=True, text=True, timeout=30, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return bool(done.stdout.strip()) if done.returncode == 0 else None


def csv_row(d: Mapping[str, Any]) -> dict[str, Any]:
    i, c, h, w, a = d["identity"], d["consistency"], d["hypervolume"], d["wall_time"], d["agents"]
    seven, eight = a["totals"]["seven"], a["totals"]["all_eight"]
    attempt = i.get("attempt") or {}
    return {
        "run_name": i["run_name"], "case": i["case"], "kind": i["kind"], "machine": i["machine"],
        "commit": i["commit"], "search_commit": i["search_commit"], "attempt_counts": attempt.get("counts"),
        "tool_commit": d["tool"]["commit"], "made_utc": d["made_utc"],
        "level": d["level"]["value"], "level_source": d["level"]["source"],
        "convergence": d["convergence"]["value"], "accepted": d["convergence"].get("accepted"),
        "searchable": d["convergence"].get("searchable"),
        **{k: None for k in BY_HAND},
        "model_units": c["counts"]["units"], "model_units_inserted": c["counts"]["units_inserted"],
        "model_units_substituted": c["counts"]["units_substituted"], "model_streams": c["counts"]["streams"],
        "model_connections": c["counts"]["connections"], "model_components": c["counts"]["components"],
        "consistency_source": c["source"],
        "autonomy": d["autonomy"]["value"], "autonomy_source": d["autonomy"]["source"],
        "autonomy_signs": "; ".join(s["sign"] for s in d["autonomy"]["signs"]) or None,
        "front_verified_points": d["front"]["verified_points"], "front_points": d["front"]["points"],
        "front_verification": d["front"]["verification"],
        "hv_verified_front": h["value"], "hv_base_box": h["base_box"], "hv_ratio": h["ratio"],
        "final_hv_search_rows": h["final_hv_search_rows"], "hv_verified_points_skipped": h.get("verified_points_skipped"),
        "wall_time_s": w["value_s"], "wall_span_s": w["span_s"], "fork_mode": w["fork_mode"],
        "fork_minutes_stored": w["fork_minutes_stored"],
        "api_cost_usd": d["api_cost"]["usd"], "api_cost_source": d["api_cost"]["source"],
        "agent_tokens": d["api_cost"]["agent_tokens"], "fork_tokens": d["api_cost"]["fork_tokens"],
        "calls_seven": seven["calls"], "first_answers_refused_seven": seven["first_answers_refused"],
        "refusal_rate_answered_seven": seven["refusal_rate_answered"],
        "refusal_rate_calls_seven": seven["refusal_rate_calls"], "fallbacks_seven": seven["fallbacks"],
        "calls_without_record_seven": seven["calls_without_record"],
        "calls_all": eight["calls"], "first_answers_refused_all": eight["first_answers_refused"],
        "refusal_rate_answered_all": eight["refusal_rate_answered"],
        "refusal_rate_calls_all": eight["refusal_rate_calls"], "fallbacks_all": eight["fallbacks"],
        "calls_without_record_all": eight["calls_without_record"],
        "handbook_retrievals": eight["retrievals"], "handbook_shown": eight["cards_shown"],
        "handbook_cited": eight["cards_cited"], "handbook_cited_not_shown": eight["cited_not_shown"],
        "reasons": d.get("reason_codes"), "problems_count": len(d.get("problems") or []),
    }


# -- writing ---------------------------------------------------------------------------------------------------


def _csv_text(columns: Sequence[str], rows: Sequence[Mapping[str, Any]]) -> str:
    handle = io.StringIO()
    writer = csv.DictWriter(handle, fieldnames=list(columns), lineterminator="\n", extrasaction="ignore")
    writer.writeheader()
    for row in rows:
        writer.writerow({k: ("" if row.get(k) is None else _flat(row.get(k))) for k in columns})
    return handle.getvalue()


def _flat(value: Any) -> Any:
    if isinstance(value, Mapping):
        return "; ".join(f"{k}: {v}" for k, v in value.items())
    if isinstance(value, (list, tuple)):
        return "; ".join(str(v) for v in value)
    return value


def _write_all(out: Path, files: Sequence[tuple[str, str]]) -> list[tuple[Path, str]]:
    """Write every file under a temporary name first, then rename each (item (l)); no temporary
    file is left behind, also where a step fails."""
    staged: list[tuple[Path, Path, str]] = []
    try:
        for name, text in files:
            data = text.encode("utf-8")
            temp = out / f".{name}.{os.getpid()}.tmp"
            temp.write_bytes(data)
            staged.append((temp, out / name, hashlib.sha256(data).hexdigest()))
        written = []
        for temp, final, digest in staged:
            os.replace(temp, final)
            written.append((final, digest))
        return written
    finally:
        for temp, _final, _digest in staged:
            if temp.exists():
                temp.unlink()


def check_out(out: Path, runs: Sequence[Path]) -> None:
    """Refuse an ``--out`` inside a run folder, at or below a folder that holds a run's file, inside a
    git working tree, or in a place that ``pack_run.check_place`` refuses (item (h)); each check on the
    path as given and on the resolved path (190.8, item 4)."""
    for run in runs:
        if _inside(out, run):
            raise Refused("--out lies inside a run folder")
    forms = list(dict.fromkeys((_as_given(out), _resolved(out))))
    for form in forms:
        held = _run_file_above(form)
        if held is not None:
            raise Refused(f"--out lies in a run folder: it or a folder above it holds {held}")
    if any(_git_tree(form) is not None for form in forms):
        raise Refused("--out lies inside a git working tree")
    for form in forms:  # pack_run's walled names on each form's own parts (check_place resolves the path itself)
        for part in form.parts:
            reason = pr._forbidden_name(part)
            if reason:
                raise Refused(f"the --out folder {form} lies in {reason} ({part})")
        try:
            pr.check_place(form, "--out folder")
        except pr.Refused as error:
            raise Refused(str(error)) from None


def write_measures(data: Mapping[str, Any], out: Path) -> list[tuple[Path, str]]:
    name = data["identity"]["run_name"]
    out.mkdir(parents=True, exist_ok=True)
    text = json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    return _write_all(out, [
        (f"{name}_measures.json", text),
        (f"{name}_measures.csv", _csv_text(CSV_COLUMNS, [data["csv_row"]])),
        (f"{name}_consistency_sheet.md", consistency_sheet(name, data["consistency"])),
    ])


# -- combine ------------------------------------------------------------------------------------------------------


COSTS_HEADER = ("run", "cost")


def _read_costs(path: Path, problems: list[str]) -> dict[str, float]:
    """The hand-written costs: the first line is the header ``run,cost`` (else refused); a short
    line and a run given twice are problems (the first line of a run is kept)."""
    rows = list(csv.reader(path.read_text(encoding="utf-8-sig").splitlines()))
    if not rows or tuple(cell.strip().lower() for cell in rows[0][:2]) != COSTS_HEADER:
        raise Refused("the first line of the costs file is not the header run,cost")
    costs: dict[str, float] = {}
    seen: set[str] = set()
    for number, row in enumerate(rows[1:], start=2):
        if not any(cell.strip() for cell in row):
            continue  # an empty line
        if len(row) < 2 or not row[0].strip():
            problems.append(f"costs file, line {number}: a short line (no run name or no cost); not read")
            continue
        if row[0].strip() in seen:
            problems.append(f"costs file, line {number}: a run given twice; the first line is kept")
            continue
        seen.add(row[0].strip())
        try:
            value = float(row[1])
        except ValueError:
            problems.append(f"costs file, line {number}: the cost is no number")
            continue
        if not math.isfinite(value) or value < 0:
            problems.append(f"costs file, line {number}: the cost is not a finite number at or above 0")
            continue
        costs[row[0].strip()] = value
    return costs


def combine(folder: Path, out: Path,
            costs_file: Path | None) -> tuple[list[tuple[Path, str]], list[dict[str, str]], list[str]]:
    """``(the files written, the empty fields, the problems)``; one run's name in two files is
    refused before anything is written."""
    problems: list[str] = []
    runs = []
    files_of: dict[str, str] = {}
    for path in sorted(folder.glob("*_measures.json")):
        data = _json(path, problems, path.name)
        if isinstance(data, Mapping) and data.get("format") == FORMAT:
            name = str(data["identity"]["run_name"])
            if name in files_of:
                raise Refused(f"one run name stands in two measures files: {files_of[name]} and {path.name}")
            files_of[name] = path.name
            runs.append(data)
        else:
            problems.append(f"{path.name}: not a {FORMAT} file (not read)")
    costs = _read_costs(costs_file, problems) if costs_file is not None else {}
    names = {r["identity"]["run_name"] for r in runs}
    for name in sorted(set(costs) - names):
        problems.append(f"costs file: a run that no measures file holds: {name}")
    rows, empty = [], []
    for r in runs:
        row = dict(r["csv_row"])
        name = row["run_name"]
        if name in costs:
            row["api_cost_usd"], row["api_cost_source"] = costs[name], "costs file"
        if row.get("api_cost_usd") is None:
            empty.append({"field": f"api_cost_usd of {name}", "reason": "by_hand"})
        rows.append(row)
    per_agent: dict[str, dict[str, Any]] = {}
    for r in runs:
        for name, c in r["agents"]["per_agent"].items():
            total = per_agent.setdefault(name, _blank())
            for key in total:
                if key in AGENT_COUNTER_KEYS:
                    total[key].update(Counter({k: int(v) for k, v in dict(c.get(key) or {}).items()}))
                elif isinstance(c.get(key), (int, float)) and not isinstance(c.get(key), bool):
                    total[key] = round(total[key] + c[key], 3) if key == "seconds" else total[key] + c[key]
    names_seen = [*AGENTS, *sorted(set(per_agent) - set(AGENTS))]
    table = [{"agent": n, **_plain(per_agent.get(n, _blank()))} for n in names_seen]
    table.append({"agent": "seven (all but the reader)", **_total(per_agent, SEVEN)})
    table.append({"agent": "all eight", **_total(per_agent, AGENTS)})
    out.mkdir(parents=True, exist_ok=True)
    combined = {
        "format": COMBINED_FORMAT, "tool": {"name": TOOL, "commit": _tool_commit()},
        "made_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "runs": [r["identity"]["run_name"] for r in runs], "rows": rows, "agent_counts": table,
        "costs_file_sha256": _sha256(costs_file) if costs_file is not None else None,
        "empty": empty, "problems": problems,
    }
    written = _write_all(out, [
        ("runs_measures.csv", _csv_text(CSV_COLUMNS, rows)),
        ("runs_agent_counts.csv", _csv_text(AGENT_TABLE_COLUMNS, table)),
        ("runs_measures.json", json.dumps(combined, indent=2, ensure_ascii=False, allow_nan=False) + "\n"),
    ])
    return written, empty, problems


# -- the command --------------------------------------------------------------------------------------------------


def _usd(text: str) -> float:
    try:
        value = float(text)
    except ValueError:
        raise argparse.ArgumentTypeError("--api-cost-usd takes a number") from None
    if not math.isfinite(value) or value < 0:
        raise argparse.ArgumentTypeError("--api-cost-usd takes a finite number at or above 0")
    return value


def _say(text: str) -> None:
    """Print, never failing on a console that cannot show a character (``paper_tables``' rule)."""
    encoding = getattr(sys.stdout, "encoding", None) or "utf-8"
    print(text.encode(encoding, errors="replace").decode(encoding, errors="replace"), flush=True)


def _report(written: Sequence[tuple[Path, str]], empty: Sequence[Mapping[str, str]],
            notes: Sequence[Mapping[str, str]], problems: int) -> None:
    """The lines of rule 1: the files written, the empty fields, the reasons, the count of problems."""
    for path, digest in written:
        _say(f"wrote {path} sha256 {digest}")
    for item in empty:
        _say(f"empty {item['field']}: {item['reason']}")
    for item in notes:
        _say(f"reason {item['field']}: {item['reason']}")
    _say(f"problems: {problems}")


def _bytecode_flag() -> int:
    """Python's own flag ``dont_write_bytecode`` (``-B`` or ``PYTHONDONTWRITEBYTECODE``), not the
    module's ``sys.dont_write_bytecode``."""
    return sys.flags.dont_write_bytecode


def main(argv: Sequence[str] | None = None) -> int:
    """The command; Python's warnings are off while it runs (190.8, item 4)."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return _main(argv)


def _main(argv: Sequence[str] | None) -> int:
    args_in = list(sys.argv[1:] if argv is None else argv)
    if args_in and args_in[0] == "combine":
        parser = argparse.ArgumentParser(prog="run_measures.py combine",
                                         description="The table of all runs and the sums of their agent counts.")
        parser.add_argument("folder", type=Path, help="the folder of the runs' *_measures.json files")
        parser.add_argument("--out", type=Path, required=True)
        parser.add_argument("--costs", type=Path, help="a hand-written CSV: run name, API cost in US dollars")
        args = parser.parse_args(args_in[1:])
        return _finish(lambda: _combine_command(args))
    parser = argparse.ArgumentParser(prog="run_measures.py", description="The measures of one finished run.")
    parser.add_argument("run_folder", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--search-run", type=Path, help="the launcher's run folder of a search run on its own")
    parser.add_argument("--api-cost-usd", type=_usd)
    parser.add_argument("--autonomy-by-hand", choices=("pass", "fail"))
    args = parser.parse_args(args_in)
    return _finish(lambda: _run_command(args))


def _finish(body: Callable[[], None]) -> int:
    """Run a command's body and print its last line: ``refused: WHY`` (2) or ``error: CLASS`` (1),
    else nothing more (0). The line is printed after the error is handled, outside every except
    block, so that an error while it prints (a failed print, a second interrupt) carries no earlier
    error whose message could reach a traceback (193.4, item 4)."""
    refusal: str | None = None
    failure: str | None = None
    try:
        body()
    except Refused as error:
        refusal = str(error)
    except BaseException as error:  # noqa: BLE001 - only the class (a message may hold a value); KeyboardInterrupt too
        failure = type(error).__name__
    if refusal is not None:
        _say(f"refused: {refusal}")
        return 2
    if failure is not None:
        _say(f"error: {failure}")
        return 1
    return 0


def _combine_command(args: argparse.Namespace) -> None:
    if not _bytecode_flag():
        raise Refused(NO_BYTECODE)
    if not args.folder.is_dir():
        raise Refused("the folder of measures files does not exist")
    if args.costs is not None and not args.costs.is_file():
        raise Refused("--costs names no file")
    check_out(args.out, [])
    if _inside(args.out, args.folder):
        raise Refused("--out is the folder of the measures files or lies inside it")
    written, empty, problems = combine(args.folder, _resolved(args.out), args.costs)
    _report(written, empty, [], len(problems))


def _run_command(args: argparse.Namespace) -> None:
    if not _bytecode_flag():
        raise Refused(NO_BYTECODE)
    if not args.run_folder.is_dir():
        raise Refused("the run folder does not exist")
    for given, what in ((args.run_folder, "run folder"), (args.search_run, "--search-run folder")):
        # the path as given (190.8, item 4): the folder itself, no part above it (the path is resolved below)
        if given is not None and pr._is_link(_as_given(given)):
            raise Refused(f"the {what} is a link or a junction")
    # absolute paths: the run's name is its folder's name even when given as "."
    run = _resolved(args.run_folder)
    search_run = _resolved(args.search_run) if args.search_run is not None else None
    if search_run is not None and not (
        (search_run / lr.RUN_MANIFEST).is_file() or (search_run / lr.SEARCH_DIR).is_dir()
    ):
        raise Refused("--search-run names no launcher's run folder (run_manifest.json or search/)")
    check_out(args.out, [run] + ([search_run] if search_run is not None else []))
    data = measure(run, search_run=search_run, api_cost_usd=args.api_cost_usd,
                   autonomy_by_hand=args.autonomy_by_hand)
    written = write_measures(data, _resolved(args.out))
    _report(written, data["empty"], data["reasons"], len(data["problems"]))


if __name__ == "__main__":
    sys.exit(main())
