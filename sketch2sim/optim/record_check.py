"""The check command of a run of record (amendment 6, "The definition of done", item 11;
sprint stream A-S1, step 7, part 3).

``python -m sketch2sim.optim.record_check <run folder> [--fork-root FORK]``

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

The run of record's command (item 1) is fixed by the definition of done: arm engine,
``--agents on --live-llm --crash-drill-after K``, seed 1, the cs4 workbook's solve budget
150 and Morris r 4 (no override), a wall deadline of 4 hours, cs4's run-6 plain base; and,
for item 7's re-solves of the front, ``--verify-front``.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import subprocess
import sys
from collections import Counter
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from sketch2sim.optim import paper_log
from sketch2sim.optim.engine.loop import STOP_BUDGET, STOP_COLLAPSE, STOP_PLATEAU
from sketch2sim.optim.evaluator import SEARCH_ORIGINS
from sketch2sim.optim.run_folder import write_json_atomic

__all__ = [
    "FORMAT",
    "OUTPUT",
    "RecordCheckError",
    "Seams",
    "check",
    "default_seams",
    "main",
    "write",
]

FORMAT = "a-s1-record-check-1"
OUTPUT = "record_check.json"
FREEZE_TAG = "sprint-freeze"

# the run of record (amendment 6, "The definition of done", item 1)
RECORD_ARM = "engine"
RECORD_SEED = 1
RECORD_BUDGET = 150
RECORD_MORRIS_R = 4
RECORD_DEADLINE_MIN = 240.0
RECORD_BASE_SHA256 = "7eeda86b51312ef9641214b42dc6c658af2a8d6c21d7183d8a838638616dc7f7"
"""run 6's ``base.hsc``, the base of cs4's plain base folder ``runs/cs4_base_run6``
(progress/A-S1.md, "Step 2 run"): a development case's file, not a test's."""
OWN_OVERRIDES = ("launcher:--run-folder", "launcher:--seed")
"""The launcher's two overrides of every run; any other means the workbook was not the
cs4 workbook as it stands."""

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
SESSION_ENDS = ("exit", "restart")

# the record names of amendment 6 (B-S2's and A-S3's files, read only)
AGENTS_DIR = "agents"
CALLS_FILE = "llm_calls.jsonl"
PIN_FILE = "model_pin.json"
PIN_FORMAT = "b-s2-pin-1"
RECORD_FORMAT = "b-s2-agent-record-1"
A1_INPUT = "a1_input.json"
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
        events_file=a4_correction.EVENTS_FILE,
    )


def git_runner(root: Path) -> Callable[[Sequence[str]], tuple[int, str]]:
    def run(args: Sequence[str]) -> tuple[int, str]:
        try:
            done = subprocess.run(
                ["git", "-C", str(root), *args],
                capture_output=True,
                text=True,
                timeout=60,
            )
        except (OSError, subprocess.SubprocessError) as error:
            return 127, str(error)
        return done.returncode, done.stdout

    return run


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
        """A4's decision at the crash trigger of the drill: the trigger of kind ``crash``
        whose rows hold the drill's next eval id, and its decision line."""
        drills = [e for e in self.events if e.get("event") == "crash_drill"]
        if len(drills) != 1:
            return None, f"{len(drills)} crash_drill lines, not one"
        row = drills[0].get("before_eval_id")
        triggers = [
            e
            for e in self.events
            if e.get("event") == "trigger"
            and e.get("kind") == "crash"
            and (row in (e.get("eval_ids") or []) or e.get("at_eval_id") == row)
        ]
        if not triggers:
            return None, f"no crash trigger holds the drill's row {row}"
        tid = triggers[0].get("trigger_id")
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
        "deadline_min": RECORD_DEADLINE_MIN,
        "base_sha256": RECORD_BASE_SHA256,
        "code_dirty": False,
    }
    for n, record in enumerate(f.launchers, 1):
        for key, value in want.items():
            if record.get(key) != value:
                problems.append(f"invocation {n}: {key} is {record.get(key)!r}, not {value!r}")
        drill = record.get("crash_drill")
        if not (isinstance(drill, Mapping) and isinstance(drill.get("after_rows"), int)):
            problems.append(f"invocation {n}: no --crash-drill-after")
        extra = [
            o.get("provenance")
            for o in record.get("overrides") or []
            if isinstance(o, Mapping) and o.get("provenance") not in OWN_OVERRIDES
        ]
        if extra:
            problems.append(f"invocation {n}: overrides beyond the run folder and the seed: {extra}")
    same = (
        "arm", "seed", "agents", "live_llm", "try_of_record", "deadline_min", "costing",
        "verify_front", "plain_base_sha256", "base_sha256", "code_commit", "overrides",
        "crash_drill",
    )
    for n, record in enumerate(f.launchers[1:], 2):
        differ = [k for k in same if record.get(k) != f.launchers[0].get(k)]
        if differ:
            problems.append(f"invocation {n} is not the same command: {', '.join(differ)} differ")
    resolved = _json(f.run / "settings_resolved.json")
    optimizer = resolved.get("optimizer") or {}
    for key, value in (("solve_budget", RECORD_BUDGET), ("morris_r", RECORD_MORRIS_R)):
        got = (optimizer.get(key) or {}).get("value")
        if got != value:
            problems.append(f"settings: optimizer.{key} is {got!r}, not {value!r}")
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
    if problems:
        return FAIL, problems
    return (PENDING if pending else PASS), notes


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
    model = seams.configured_model()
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


def _item3(f: Folder, seams: Seams, git: Any) -> Result:
    problems: list[str] = []
    path = f.run / "variables.json"
    data = _json(path)
    a1 = f.records_of("A1")
    if len(a1) != 1:
        problems.append(f"{len(a1)} A1 records, not one: A1 is called once per folder")
    else:
        if a1[0].get("source") != "llm":
            problems.append(f"the A1 record's source is {a1[0].get('source')!r}, not llm")
        if a1[0].get("value") != data:
            problems.append("variables.json is not the output of the A1 record")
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
    return (FAIL, problems) if problems else (PASS, [f"{len(held)} held variables still held"])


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
    stop = _json(f.search / "search.json").get("stop_rule")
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
    return (FAIL, problems) if problems else (PASS, notes)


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
    return (FAIL, problems + notes) if problems else (PASS, notes)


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


# -- the check and its record -----------------------------------------------------------------


def check(
    run_folder: str | Path,
    *,
    seams: Seams | None = None,
    git: Callable[[Sequence[str]], tuple[int, str]] | None = None,
) -> dict[str, Any]:
    """The eight items of one run folder; an item whose file is missing or unreadable
    fails with the reason."""
    seams = seams or default_seams()
    folder = Folder(Path(run_folder), seams.events_file)
    if git is None:
        from sketch2sim.optim.plain_base import repo_root

        git = git_runner(repo_root())
    items = []
    for number, item in ITEMS:
        try:
            status, details = item(folder, seams, git)
        except FileNotFoundError as error:
            missing = Path(error.filename).name if error.filename else str(error)
            status, details = FAIL, [f"{missing} is missing"]
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
            status, details = FAIL, [f"cannot be checked: {type(error).__name__}: {error}"]
        items.append({"item": number, "name": NAMES[number], "status": status, "details": details})
    return {
        "format": FORMAT,
        "run_folder": str(folder.run),
        "search_folder": str(folder.search),
        "checked_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "items": items,
        "passed": all(i["status"] in (PASS, PENDING) for i in items),
        "llm_calls_sha256": _sha256(folder.agents / CALLS_FILE),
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
    lines.append("run of record: " + ("YES" if result["passed"] else "NO (a step)"))
    return lines


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m sketch2sim.optim.record_check",
        description="Check one run folder against the definition of done (amendment 6).",
    )
    parser.add_argument("run_folder", type=Path)
    parser.add_argument("--fork-root", type=Path, help="the repository git is asked about")
    args = parser.parse_args(argv)
    try:
        result = check(
            args.run_folder,
            git=git_runner(args.fork_root) if args.fork_root is not None else None,
        )
    except RecordCheckError as error:
        print(f"refused: {error}")
        return 2
    for line in render(result):
        print(line)
    path = write(args.run_folder, result)
    print(f"{OUTPUT}: {path} (SHA-256 {_sha256(path)}); {CALLS_FILE} SHA-256 {result['llm_calls_sha256']}")
    return 0 if result["passed"] else 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
