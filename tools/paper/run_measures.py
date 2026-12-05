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

Hard rules. (1) Nothing is printed but the paths written with their SHA-256 and the names
of the fields left empty with a reason code: no measure and no value of a run; an error is
printed by its class alone. (2) An ``--out`` inside a run folder or inside a git working
tree is refused (exit 2). (3) Nothing outside the run folder or folders is read (a frame
file that the summary names outside them is not read either), and inside them never a
transcript (the key ``transcript`` of a call record is dropped as the record is parsed), a
prompt audit, an audit file, the fork's step texts, or the ``inputs`` and ``argv`` of
``run_case_command.json`` (only the keys of ``COMMAND_KEYS`` are taken). (4) It may read a
test's run folder, the one paper tool allowed to: a person or a reading session runs it and
sees no value.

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
5. autonomy: the signs found (``AUTONOMY_SIGNS``), and ``autonomy_auto`` pass where none is;
   ``--autonomy-by-hand`` overrides it.
6. front: the verified front's size and the front's verification status (``load_run``'s
   facts ``verified_front_points``, ``front_points``, ``front_verification``).
7. hypervolume: of the VERIFIED front (its points' verified metrics) in the run's fixed frame
   (``hv_frame.json`` inside the run folders; the engine's ``hypervolume``), the base's own box
   (the margin cubed: the base sits at z = 0) and their ratio; the search rows' ``final_hv``
   kept apart under its own name; no verified point: 0, reason ``no_verified_front``.
8. wall time: the sum of the commands' durations from ``run_case_log.jsonl`` (a start line
   with its end line), with the launcher's own (``paper_summary.json``'s ``wall_s``) for a
   separate search run; the span from the first start to the last end; the stage minutes
   from ``status.jsonl``; the fork's mode; for a copied fork the stored fork's minutes are
   left empty (reason ``copied_fork``).
9. API cost: ``--api-cost-usd`` or empty (reason ``by_hand``); beside it the token sum of
   our agents' calls from every ``agents/llm_calls.jsonl`` read, and the fork's token sum
   from ``fork/logs/llm_calls.jsonl`` where the fork wrote one into the run folder (a copied
   fork's log is the stored fork's: ``fork_tokens_copied`` says so).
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

import argparse
import contextlib
import csv
import datetime as dt
import hashlib
import io
import json
import math
import re
import subprocess
import sys
from collections import Counter
from collections.abc import Iterator, Mapping, Sequence
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from tools.paper import load_run as lr  # noqa: E402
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
    "no_command_record", "copied_fork", "fake", "live_llm_not_on", "agents_not_on", "remark", "more_starts_than_lines",
    "search_stopped_folder", "basis_questions_then_basis_again", "launcher_invocations_more_than_one",
)
_SCHEMA_PROBLEM = re.compile(r"^\$[^\s:]*: ")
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
    "hv_verified_front", "hv_base_box", "hv_ratio", "final_hv_search_rows",
    "wall_time_s", "wall_span_s", "fork_mode", "fork_minutes_stored",
    "api_cost_usd", "api_cost_source", "agent_tokens", "fork_tokens",
    "calls_seven", "first_answers_refused_seven", "refusal_rate_answered_seven", "refusal_rate_calls_seven",
    "fallbacks_seven",
    "calls_all", "first_answers_refused_all", "refusal_rate_answered_all", "refusal_rate_calls_all", "fallbacks_all",
    "handbook_retrievals", "handbook_shown", "handbook_cited", "handbook_cited_not_shown",
)
BY_HAND = ("consistency_units", "consistency_streams", "consistency_connections", "consistency_components")
"""The four consistency columns: Haochen's scores by hand, always empty here."""
AGENT_TABLE_COLUMNS = (
    "agent", *AGENT_COUNT_KEYS, *AGENT_COUNTER_KEYS, "refusal_rate_answered", "refusal_rate_calls", *HANDBOOK_KEYS,
)


class Refused(Exception):
    """A command the tool will not run (exit 2); the message holds no value of a run."""


# -- small readers -----------------------------------------------------------------------------------


def _inside(path: Path, folder: Path) -> bool:
    try:
        path.resolve().relative_to(folder.resolve())
    except ValueError:
        return False
    return True


def _git_tree(path: Path) -> Path | None:
    here = path.resolve()
    for folder in (here, *here.parents):
        if (folder / ".git").exists():
            return folder
    return None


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
    """The fields left empty, each with its reason code."""

    def __init__(self) -> None:
        self.items: list[dict[str, str]] = []

    def __call__(self, field: str, reason: str) -> None:
        if not any(item["field"] == field for item in self.items):
            self.items.append({"field": field, "reason": reason})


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
        return {"value": "fail", "reason": "not_reached", "accepted": None, "searchable": None, "lines": None}
    blocking = data.get("blocking")
    passed = {}
    for line in blocking if isinstance(blocking, list) else []:
        if isinstance(line, Mapping) and line.get("id") in CONVERGENCE_LINES:
            passed[str(line["id"])] = line.get("passed") is True
    ok = all(passed.get(name) is True for name in CONVERGENCE_LINES)
    missing = [name for name in CONVERGENCE_LINES if name not in passed]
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
        units.append({"id": unit_id, "hysys_name": name, "kind": op.get("type"), "mark": mark})
    for key, value in units_table.items():
        if not isinstance(value, Mapping):
            continue
        if value.get("substituted_by"):
            units.append({"id": str(key), "hysys_name": None, "kind": None,
                          "mark": f"substituted by {value.get('substituted_by')}",
                          "objects": _names(value.get("objects"))})
        elif value.get("hysys_name") not in ops:
            units.append({"id": str(key), "hysys_name": value.get("hysys_name"), "kind": value.get("type"),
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
        units.append({"id": str(key), "hysys_name": name, "kind": kind if isinstance(kind, str) else None,
                      "mark": _inserted(str(key), kind)})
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
        out.append(f"| {i} | {_cell(u.get('id'))} | {_cell(u.get('hysys_name'))} | {_cell(u.get('kind'))} | {_cell(mark)} |")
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


def _autonomy(run: Path, chain: bool, command: Mapping[str, Any] | None, lines: Sequence[Mapping[str, Any]],
              log: Sequence[Mapping[str, Any]], launchers: Sequence[Path], by_hand: str | None,
              problems: list[str]) -> dict[str, Any]:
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
        if isinstance(invocations, list) and len(invocations) > 1:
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
                           "verified_points_used": 0, "points_beyond_reference": 0, "final_hv_search_rows": None,
                           "reason": None}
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
    points = []
    for p in tables.front:
        if p.get("verified") and all(_number(p.get(k)) is not None for k in names):
            points.append([(float(p[k]) - float(frame["base"][k])) / float(frame["scale"][k]) for k in names])
    out["verified_points_used"] = len(points)
    out["points_beyond_reference"] = sum(1 for z in points if any(a >= r for a, r in zip(z, reference, strict=True)))
    if not points:
        out["value"], out["reason"] = 0.0, "no_verified_front"
    else:
        try:
            from sketch2sim.optim.engine.hypervolume import hypervolume
        except Exception as error:  # noqa: BLE001 - numpy or moocore missing in this Python
            out["reason"] = f"hypervolume_unavailable ({type(error).__name__})"
            empty("hv_verified_front", "hypervolume_unavailable")
            return out
        out["value"] = float(hypervolume(points, reference))
    out["ratio"] = out["value"] / out["base_box"] if out["base_box"] else None
    return out


# -- 8 and 9: wall time and cost -------------------------------------------------------------------------


def _wall_time(run: Path, chain: bool, log: Sequence[Mapping[str, Any]], lines: Sequence[Mapping[str, Any]],
               separate: lr.RunTables | None, empty: _Empty) -> dict[str, Any]:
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
        "fork_minutes_stored": None,
    }
    parts = [v for v in (out["chain_s"], launcher_s) if v is not None]
    out["value_s"] = round(sum(parts), 3) if parts else None
    if out["value_s"] is None:
        empty("wall_time_s", "no_run_case_log" if chain else "not_a_chain_folder")
    if out["span_s"] is None:
        empty("wall_span_s", "no_run_case_log" if chain else "not_a_chain_folder")
    if separate is not None and launcher_s is None:
        empty("launcher_wall_s", "not_in_paper_summary")
    if fork_mode == "copied":
        empty("fork_minutes_stored", "copied_fork")
    elif fork_mode is None:
        empty("fork_mode", "no_fork_line" if chain else "not_a_chain_folder")
    return out


def _tokens_of(lines: Sequence[Mapping[str, Any]]) -> int:
    return sum(lr._usage_total(line.get("usage")) for line in lines)


def _cost(run: Path, chain: bool, usd: float | None, agent_tokens: int, fork_mode: Any, problems: list[str],
          empty: _Empty) -> dict[str, Any]:
    fork_log = run / FORK_CALL_LOG
    fork_tokens = _tokens_of(_jsonl(fork_log, problems, "fork/logs/llm_calls.jsonl")) if chain and fork_log.is_file() else None
    if usd is None:
        empty("api_cost_usd", "by_hand")
    if fork_tokens is None:
        empty("fork_tokens", "no_fork_call_log" if chain else "not_a_chain_folder")
    return {
        "usd": usd, "source": "--api-cost-usd" if usd is not None else None,
        "agent_tokens": agent_tokens, "fork_tokens": fork_tokens,
        "fork_tokens_copied": fork_mode == "copied" if fork_tokens is not None else None,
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
    chain = (run / COMMAND_FILE).is_file() or (run / STATUS_FILE).is_file() or (run / LOG_FILE).is_file()
    if not chain and not (run / lr.RUN_MANIFEST).is_file():
        chain = True  # a chain folder that stopped before its records: its fields are empty with reasons
    lines = _jsonl(run / STATUS_FILE, problems, STATUS_FILE) if chain else []
    log = _jsonl(run / LOG_FILE, problems, LOG_FILE) if chain else []
    command = _command(run / COMMAND_FILE, problems) if chain else None
    search_command = _command(run / SEARCH_COMMAND_FILE, problems) if chain else None
    level_data = _json(run / LEVEL_FILE, problems, LEVEL_FILE) if chain else None
    if chain and not lines:
        empty("stage_minutes", "no_status_lines")
    launchers, main, separate = _launchers(run, chain, lines, search_run)
    folders = [run] + ([separate] if separate is not None else [])
    loaded = _load_search(main, folders, problems) if main is not None else None
    if loaded is not None:
        problems.extend(f"search: {note}" for note in loaded.notes)
    # the search's fields come from a search folder read; without one each is empty with its reason
    tables = loaded if loaded is not None and loaded.search_folder is not None else None
    why = "no_search_folder" if main is None or (loaded is not None and loaded.search_folder is None) else (
        "search_unreadable" if loaded is None else None)
    agents = _agents(run, chain, launchers, problems)
    wall = _wall_time(run, chain, log, lines, tables if separate is not None else None, empty)
    data = {
        "format": FORMAT,
        "tool": {"name": TOOL, "commit": _tool_commit(), "dirty": _tool_dirty()},
        "made_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "run_folder": str(run),
        "search_run": str(separate) if separate is not None else None,
        "identity": _identity(run, chain, command, search_command, level_data, tables, empty, why),
        "level": _level(run, chain, level_data, tables, separate is not None, problems, empty),
        "convergence": _convergence(run, chain, lines, problems, empty),
        "consistency": _consistency(run, chain, lines, problems, empty),
        "autonomy": _autonomy(run, chain, command, lines, log, launchers, autonomy_by_hand, problems),
        "front": _front(tables, empty, why),
        "hypervolume": _hypervolume(tables, empty, why),
        "wall_time": wall,
        "api_cost": _cost(run, chain, api_cost_usd, agents["tokens"], wall["fork_mode"], problems, empty),
        "agents": agents,
    }
    data["csv_row"] = csv_row(data)
    data["empty"] = empty.items
    data["problems"] = problems
    return data


def _tool_commit() -> str | None:
    try:
        done = subprocess.run(["git", "-C", str(REPO), "rev-parse", "HEAD"], capture_output=True, text=True,
                              timeout=30, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return done.stdout.strip() or None if done.returncode == 0 else None


def _tool_dirty() -> bool | None:
    try:
        done = subprocess.run(["git", "-C", str(REPO), "status", "--porcelain", "--", "tools/paper"],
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
        "final_hv_search_rows": h["final_hv_search_rows"],
        "wall_time_s": w["value_s"], "wall_span_s": w["span_s"], "fork_mode": w["fork_mode"],
        "fork_minutes_stored": w["fork_minutes_stored"],
        "api_cost_usd": d["api_cost"]["usd"], "api_cost_source": d["api_cost"]["source"],
        "agent_tokens": d["api_cost"]["agent_tokens"], "fork_tokens": d["api_cost"]["fork_tokens"],
        "calls_seven": seven["calls"], "first_answers_refused_seven": seven["first_answers_refused"],
        "refusal_rate_answered_seven": seven["refusal_rate_answered"],
        "refusal_rate_calls_seven": seven["refusal_rate_calls"], "fallbacks_seven": seven["fallbacks"],
        "calls_all": eight["calls"], "first_answers_refused_all": eight["first_answers_refused"],
        "refusal_rate_answered_all": eight["refusal_rate_answered"],
        "refusal_rate_calls_all": eight["refusal_rate_calls"], "fallbacks_all": eight["fallbacks"],
        "handbook_retrievals": eight["retrievals"], "handbook_shown": eight["cards_shown"],
        "handbook_cited": eight["cards_cited"], "handbook_cited_not_shown": eight["cited_not_shown"],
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


def _write(path: Path, text: str) -> tuple[Path, str]:
    data = text.encode("utf-8")
    path.write_bytes(data)
    return path, hashlib.sha256(data).hexdigest()


def check_out(out: Path, runs: Sequence[Path]) -> None:
    for run in runs:
        if _inside(out, run):
            raise Refused("--out lies inside a run folder")
    if _git_tree(out) is not None:
        raise Refused("--out lies inside a git working tree")


def write_measures(data: Mapping[str, Any], out: Path) -> list[tuple[Path, str]]:
    name = data["identity"]["run_name"]
    out.mkdir(parents=True, exist_ok=True)
    text = json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    return [
        _write(out / f"{name}_measures.json", text),
        _write(out / f"{name}_measures.csv", _csv_text(CSV_COLUMNS, [data["csv_row"]])),
        _write(out / f"{name}_consistency_sheet.md", consistency_sheet(name, data["consistency"])),
    ]


# -- combine ------------------------------------------------------------------------------------------------------


def _read_costs(path: Path, problems: list[str]) -> dict[str, float]:
    rows = list(csv.reader(path.read_text(encoding="utf-8-sig").splitlines()))
    costs: dict[str, float] = {}
    for number, row in enumerate(rows[1:], start=2):
        if len(row) < 2 or not row[0].strip():
            continue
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


def combine(folder: Path, out: Path, costs_file: Path | None) -> tuple[list[tuple[Path, str]], list[dict[str, str]]]:
    problems: list[str] = []
    runs = []
    for path in sorted(folder.glob("*_measures.json")):
        data = _json(path, problems, path.name)
        if isinstance(data, Mapping) and data.get("format") == FORMAT:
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
    written = [
        _write(out / "runs_measures.csv", _csv_text(CSV_COLUMNS, rows)),
        _write(out / "runs_agent_counts.csv", _csv_text(AGENT_TABLE_COLUMNS, table)),
        _write(out / "runs_measures.json", json.dumps(combined, indent=2, ensure_ascii=False, allow_nan=False) + "\n"),
    ]
    return written, empty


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
    print(text, flush=True)


def main(argv: Sequence[str] | None = None) -> int:
    args_in = list(sys.argv[1:] if argv is None else argv)
    if args_in and args_in[0] == "combine":
        parser = argparse.ArgumentParser(prog="run_measures.py combine",
                                         description="The table of all runs and the sums of their agent counts.")
        parser.add_argument("folder", type=Path, help="the folder of the runs' *_measures.json files")
        parser.add_argument("--out", type=Path, required=True)
        parser.add_argument("--costs", type=Path, help="a hand-written CSV: run name, API cost in US dollars")
        args = parser.parse_args(args_in[1:])
        try:
            if not args.folder.is_dir():
                raise Refused("the folder of measures files does not exist")
            if args.costs is not None and not args.costs.is_file():
                raise Refused("--costs names no file")
            if _git_tree(args.out) is not None:
                raise Refused("--out lies inside a git working tree")
            written, empty = combine(args.folder, args.out, args.costs)
        except Refused as error:
            _say(f"refused: {error}")
            return 2
        except Exception as error:  # noqa: BLE001 - only the class: a message may hold a value
            _say(f"error: {type(error).__name__}")
            return 1
        for path, digest in written:
            _say(f"wrote {path} sha256 {digest}")
        for item in empty:
            _say(f"empty {item['field']}: {item['reason']}")
        return 0
    parser = argparse.ArgumentParser(prog="run_measures.py", description="The measures of one finished run.")
    parser.add_argument("run_folder", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--search-run", type=Path, help="the launcher's run folder of a search run on its own")
    parser.add_argument("--api-cost-usd", type=_usd)
    parser.add_argument("--autonomy-by-hand", choices=("pass", "fail"))
    args = parser.parse_args(args_in)
    try:
        if not args.run_folder.is_dir():
            raise Refused("the run folder does not exist")
        # absolute paths: the run's name is its folder's name even when given as "."
        args.run_folder = args.run_folder.resolve()
        args.out = args.out.resolve()
        if args.search_run is not None:
            args.search_run = args.search_run.resolve()
        if args.search_run is not None and not (
            (args.search_run / lr.RUN_MANIFEST).is_file() or (args.search_run / lr.SEARCH_DIR).is_dir()
        ):
            raise Refused("--search-run names no launcher's run folder (run_manifest.json or search/)")
        check_out(args.out, [args.run_folder] + ([args.search_run] if args.search_run is not None else []))
        data = measure(args.run_folder, search_run=args.search_run, api_cost_usd=args.api_cost_usd,
                       autonomy_by_hand=args.autonomy_by_hand)
        written = write_measures(data, args.out)
    except Refused as error:
        _say(f"refused: {error}")
        return 2
    except Exception as error:  # noqa: BLE001 - only the class: a message may hold a value
        _say(f"error: {type(error).__name__}")
        return 1
    for path, digest in written:
        _say(f"wrote {path} sha256 {digest}")
    for item in data["empty"]:
        _say(f"empty {item['field']}: {item['reason']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
