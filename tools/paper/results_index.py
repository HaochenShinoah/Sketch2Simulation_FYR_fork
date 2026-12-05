"""The results index: one Markdown table per case from a list of run folders (sprint
stream P-S1, script 5).

Run from the repository with
``python -m tools.paper.results_index RUN [RUN ...] [--out FILE.md] [--json FILE] [--case NAME]``.

One row per run folder, never fewer: a folder that cannot be read is listed with the
reason. The columns: the folder, the commit (``*`` when the tree was dirty), the arm and
seed, the budget, the level reached (RULES.md section 2.1), the size of the delivered
epsilon-front (the points of ``pareto_front.json``) and its counts (amendment 157, 157.4,
item 4; ``STRUCTURE.md``, 4.10), the outcome, and for an agent-driven run which agents
acted from the model,
with A4's fallbacks and errors at the other kinds of trigger (amendment 6, line 10), and
in a column of its own A4's ends that did not come from the model at the crashes other
than the drill's (amendment 155, 155.3, item 4: such a crash fails no run).
The front's counts: the points outside epsilon in an objective and in any of the five
reported metrics (``within_epsilon`` false), the points that no other delivered point
plainly dominates, the distinct designs, and the rows solved again with those of them
not delivered. They are the ``front.counts`` of ``paper_summary.json``; they are counted
here (``load_run.front_counts``) only where ``pareto_front.json`` exists and there is no
summary, or its count failed, or it comes from a build before amendment 157, 157.3;
where the summary shows that F1 delivered nothing in its last invocation, or is in no
known form, there are none (amendment 162, 162.3, item 2). One line under each table
names, for each run, their source and why. The summary's ``front_size`` is another count (the plain front of
the search rows on their search values, 157.1, item 5), and no column shows it.
Below each table, for every run with the agents, the SHA-256 of
``agents/llm_calls.jsonl`` and of ``record_check.json`` and what the check says
(amendment 6, line 11).

The case is the name in the run's ``base_case_id`` (``<case>-<16 hex>``), or ``--case``.
A folder made by the chain command (``tools/sprint/run_case.py``) holds the launcher's
run folder two levels down, as ``search/<run_id>/`` (STRUCTURE.md 3.1); a folder one level
down is looked for too. A try that A1's fallback ended before
its search (the launcher's exit 11 in a try of record) has only the agents' files; it is
listed from them, with the agents' commit. The outcome names the launcher's exit codes
0 and 2 to 11 (10: stopped by A4; 11: a try of record ended on a fallback of A1, A2 or
A3). The commit column shows every commit the folder's invocations ran at.

The level: the chain command writes ``level.json`` (its key ``level``); when the folder
holds one, that level is shown. Otherwise the level is read here from the launcher's
evidence, for the levels a search can show (RULES.md section 2.1):

- L3 Search ran: every one of the four phases has rows (Morris, Sobol, the COBYQA
  backbone, the trust-region BO), at least 10 converged search rows carry all three
  objectives, and the search ended by an engine stop rule or by its logged wall deadline;
- L4 Front and report: L3, ``pareto_front.json`` holds verified points only (at least
  one), F2's tables exist (``report.md``, ``hv_history.csv``) and A3's record exists
  (from the model, or its labelled fallback);
- L5 Compared: ``comparison.md`` exists.

A launcher run that starts from an accepted base (the bench's runs from D1's run 6) has no
evidence of L0 to L2; its level is marked ``*`` (the search levels only). A random or
Latin-hypercube run is a comparison arm and has no phases: its level is ``-``. When a
``level.json`` and the evidence read here disagree, a note says so.

Below the tables a fixed paragraph says that rows of different chain runs are searches on
different bases (two chain runs from the same inputs gave two different accepted bases,
amendment 140, 140.1, item 5) and that from version 3 of the sheets the whole case's OpEx
prices one more feed (140.2, item 7; 46.5, item 4): the index shows neither the base nor
the version of a row.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import subprocess
import sys
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

if __package__ in (None, ""):  # run as a file: make ``tools.paper`` importable
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from tools.paper import load_run as lr  # noqa: E402

__all__ = ["IndexRow", "index_row", "main", "markdown", "search_level"]

LEVEL_FILE = "level.json"
STOP_RECORD = "stop_record_public.json"
STATUS_LINES = "status.jsonl"
COMPARISON = "comparison.md"
ENGINE_STOP_RULES: tuple[str, ...] = ("solve_budget", "plateau", "collapse with no new row")
"""The engine's stop rules (``engine/loop.py``), as A-S3's check reads them."""
PHASES: tuple[str, ...] = ("Morris", "Sobol", "COBYQA backbone", "trust-region BO")
MIN_CONVERGED = 10
EXIT_MEANING: dict[int, str] = {
    0: "done",
    2: "inputs or settings refused",
    3: "blank required rows",
    4: "run folder refused",
    5: "error exit",
    6: "wall deadline reached (resumable)",
    7: "plain base refused",
    8: "stopped: too many points without a CapEx (ask Haochen)",
    9: "search stored; F1/F2 failed",
    10: "stopped by A4 (resumable)",
    11: "a try of record ended on a fallback of A1, A2 or A3 (a step)",
}
"""The launcher's exit codes (``run_search.py``'s docstring at A-S1's head of 2 Dec)."""
LEVELS_SEARCH: tuple[str, ...] = ("L3", "L4", "L5")


@dataclass
class IndexRow:
    case: str
    folder: str
    commit: str = ""
    arm: str = ""
    seed: str = ""
    budget: str = ""
    level: str = ""
    level_source: str = ""
    front: str = ""
    front_counts: dict[str, Any] | None = None
    front_counts_source: str = ""
    front_counts_reason: str = ""
    front_not_shown: str = ""
    outcome: str = ""
    agents: str = ""
    agents_on: bool = False
    a4_not_from_model_other_crashes: str = ""
    llm_calls_sha256: str = ""
    record_check_sha256: str = ""
    record_check: str = ""
    notes: list[str] = field(default_factory=list)


def _read_json(path: Path) -> Any | None:
    try:
        return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None
    except (OSError, ValueError):
        return "unreadable"


def _launcher_folder(path: Path, notes: list[str]) -> Path | None:
    """The launcher's run folder: ``path`` itself, a search folder's run folder, or a
    child of ``path`` that holds ``search/<id>/evaluations.jsonl``; failing these, a
    folder with the launcher's manifest or the agents' folder (a try that stopped before
    its search)."""

    def holds_search(folder: Path) -> bool:
        root = folder / lr.SEARCH_DIR
        return root.is_dir() and any((d / lr.E1_LEDGER).is_file() for d in root.iterdir() if d.is_dir())

    def started(folder: Path) -> bool:
        return (folder / lr.RUN_MANIFEST).is_file() or (folder / lr.AGENTS_DIR).is_dir()

    def inside(predicate) -> list[Path]:
        """Folders one level down, and two levels down as ``search/<run_id>/`` (the chain
        command's place of the launcher's run folder, STRUCTURE.md 3.1); by name, so that
        the newest run id comes last."""
        found = []
        for base in (path, path / lr.SEARCH_DIR):
            if base.is_dir():
                found += [d for d in base.iterdir() if d.is_dir() and predicate(d)]
        return sorted(found, key=lambda d: (d.name, str(d)))

    if (path / lr.E1_LEDGER).is_file() and path.parent.name == lr.SEARCH_DIR:
        return path.parent.parent
    if holds_search(path):
        return path
    children = inside(holds_search)
    if len(children) > 1:
        notes.append(f"{len(children)} launcher folders inside; {children[-1].relative_to(path).as_posix()} is read")
    if children:
        return children[-1]
    if started(path):
        return path
    begun = inside(started)
    return begun[-1] if begun else None


def search_level(tables: lr.RunTables) -> tuple[str, list[str]]:
    """The search levels (L3, L4, L5) that the launcher's evidence shows, with the
    reason a level is not reached."""
    f = tables.facts
    why: list[str] = []
    if f.get("arm") not in (None, "engine"):
        return "-", [f"a {f.get('arm')} comparison arm has no phases"]
    rows = f.get("phase_rows") or {}
    missing = [p for p in PHASES if not rows.get(p)]
    if missing:
        why.append(f"no rows in {', '.join(missing)}")
    if (f.get("converged_rows_with_objectives") or 0) < MIN_CONVERGED:
        why.append(
            f"{f.get('converged_rows_with_objectives') or 0} converged rows with all three objectives "
            f"(at least {MIN_CONVERGED})"
        )
    ended_by_rule = f.get("stop_rule") in ENGINE_STOP_RULES
    ended_by_deadline = f.get("exit") == 6 or "wall deadline" in str(f.get("ended") or "")
    if not (ended_by_rule or ended_by_deadline):
        why.append(f"not ended by a stop rule or its deadline (stop {f.get('stop_rule')}, exit {f.get('exit')})")
    if why:
        return "below L3", why
    level = "L3"
    front = tables.front
    if not front:
        why.append("no delivered epsilon-front")
    elif not all(p["verified"] for p in front):
        why.append("a front point is not verified")
    if not f.get("f2_tables"):
        why.append(f"F2's tables ({', '.join(lr.F2_FILES)}) missing")
    if f.get("a3_source") is None:
        why.append("no A3 record")
    if why:
        return level, why
    level = "L4"
    if (tables.folder / COMPARISON).is_file():
        level = "L5"
    return level, why


def _record_check(data: Any) -> str:
    """Pass or fail from ``record_check.json`` (A-S1's check command), however it holds it."""
    if data is None:
        return ""
    if not isinstance(data, Mapping):
        return "present (format not read)"
    items = data.get("items")  # A-S1's record_check.json: items with a status
    statuses = (
        [(i.get("item"), str(i.get("status"))) for i in items if isinstance(i, Mapping)]
        if isinstance(items, list)
        else []
    )
    for key in ("passed", "pass", "ok"):
        if isinstance(data.get(key), bool):
            if not data[key]:
                failed = [str(n) for n, status in statuses if status == "fail"]
                return f"fail (items {', '.join(failed)})" if failed else "fail"
            pending = any(status == "tag pending" for _, status in statuses)
            return "pass (tag pending)" if pending else "pass"
    result = data.get("result")
    if isinstance(result, str) and result.lower() in ("pass", "fail"):
        return result.lower()
    lines = data.get("lines")
    if isinstance(lines, list) and lines and all(isinstance(x, Mapping) for x in lines):
        verdicts = []
        for number, line in enumerate(lines, start=1):
            value = next((line[k] for k in ("pass", "passed", "ok") if isinstance(line.get(k), bool)), None)
            if value is None:
                return "present (format not read)"
            verdicts.append((line.get("line", number), value))
        failed = [str(n) for n, ok in verdicts if not ok]
        return "pass" if not failed else f"fail (lines {', '.join(failed)})"
    return "present (format not read)"


def _outcome(f: Mapping[str, Any]) -> str:
    code = f.get("exit")
    if code is None:
        acted = f.get("acted_from_model") or {}
        if f.get("search_id") is None and str(acted.get("A1", "")).startswith("fallback"):
            return (
                f"stopped before the search: A1 {acted['A1']} (a try of record ends here with "
                "exit 11; a step)"
            )
        ended = f.get("ended")
        return f"no summary yet ({ended})" if ended else "no summary yet (running, or stopped by hand)"
    meaning = EXIT_MEANING.get(int(code), "unknown exit")
    stop = f" ({f['stop_rule']})" if f.get("stop_rule") and int(code) == 0 else ""
    return f"exit {code}: {meaning}{stop}"


def _agents_text(f: Mapping[str, Any]) -> str:
    acted = f.get("acted_from_model") or {}
    if not f.get("agents_on"):
        return "agents off"
    model = [a for a in ("A1", "A2", "A3") if acted.get(a) == "model"]
    others = [f"{a} {acted.get(a)}" for a in ("A1", "A2", "A3") if acted.get(a) != "model"]
    parts = [f"{', '.join(model)} from the model" if model else "none of A1 to A3 from the model"]
    parts += others
    parts.append(f"A4 {acted.get('A4', 'unknown')}")
    parts.append(
        f"A4 at other kinds of trigger: {f.get('a4_fallbacks_other', 0)} fallback(s), "
        f"{f.get('a4_errors_other', 0)} error(s), {f.get('a4_not_asked_other', 0)} not asked"
    )
    return "; ".join(parts)


def _chain_level(path: Path, notes: list[str]) -> str | None:
    data = _read_json(path / LEVEL_FILE)
    if data is None:
        return None
    if data == "unreadable":
        notes.append(f"{LEVEL_FILE} cannot be read")
        return None
    if isinstance(data, Mapping) and "level" in data:
        level = data["level"]
        if level is None:
            notes.append(f"{LEVEL_FILE} names no level (none reached)")
            return "none"
        return f"L{level}" if isinstance(level, int) and not isinstance(level, bool) else str(level)
    if isinstance(data, str):
        return data
    notes.append(f"{LEVEL_FILE} holds no key 'level'")
    return None


def _short(commit: str) -> str:
    return commit[:12] if len(commit) >= 12 else commit


def _chain_stop(path: Path) -> str | None:
    data = _read_json(path / STOP_RECORD)
    if not isinstance(data, Mapping):
        return None
    parts = [str(data.get(k)) for k in ("stage", "error_class") if data.get(k)]
    where = ":".join(str(data.get(k)) for k in ("code_file", "line") if data.get(k) is not None)
    return "stopped at " + " ".join(parts) + (f" ({where})" if where else "")


def index_row(path: str | Path, *, case: str | None = None) -> IndexRow:
    """One row of the index for one run folder; never raises for a bad folder."""
    path = Path(path)
    row = IndexRow(case=case or "unknown case", folder=path.name)
    try:
        return _index_row(path, row, case)
    except Exception as error:  # noqa: BLE001 - a run is never dropped from the index
        row.outcome = f"unreadable: {type(error).__name__}: {error}"
        row.notes.append(row.outcome)
        return row


def _index_row(path: Path, row: IndexRow, case: str | None) -> IndexRow:
    notes = row.notes
    if not path.is_dir():
        row.outcome = "folder missing"
        return row
    chain_level = _chain_level(path, notes)
    stop = _chain_stop(path)
    launcher = _launcher_folder(path, notes)
    tables = None
    if launcher is not None:
        try:
            tables = lr.load_run(launcher)
        except lr.LoadError as error:
            row.outcome = f"unreadable: {error}"
            notes.append(str(error))
    if tables is not None:
        f = tables.facts
        row.case = case or f.get("case") or row.case
        commits = [_short(str(c)) for c in (f.get("code_commits") or [f.get("code_commit") or ""]) if c]
        row.commit = " / ".join(commits) + ("*" if f.get("code_dirty") else "")
        if len(commits) > 1:
            notes.append(f"the invocations ran at {len(commits)} commits: {', '.join(commits)}")
        row.arm = str(f.get("arm") or "")
        row.seed = "" if f.get("seed") is None else str(f["seed"])
        row.budget = "" if f.get("budget") is None else str(f["budget"])
        # the number of points of pareto_front.json (amendment 162, 162.3, item 4); "-" where the summary is in no
        # known form, as the number delivered is then not known (amendment 169, 169.3, item 2 (c)), and for a
        # comparison arm without points, as F1 does not run for it (172.4, item 6 (c))
        unknown = f.get("front_counts_source") == "none" and str(f.get("front_counts_reason") or "").startswith(
            lr.UNKNOWN_FORM
        )
        row.front = (
            "-" if unknown else str(f.get("front_points") or 0) if tables.front or f.get("arm") == "engine" else "-"
        )
        counts = f.get("front_counts")
        row.front_counts = dict(counts) if isinstance(counts, Mapping) else None
        row.front_counts_source = str(f.get("front_counts_source") or "")
        row.front_counts_reason = str(f.get("front_counts_reason") or "")
        row.front_not_shown = str(f.get("front_not_shown") or "")
        row.outcome = _outcome(f)
        row.agents = _agents_text(f)
        row.agents_on = bool(f.get("agents_on"))
        row.a4_not_from_model_other_crashes = (
            str(f.get("a4_not_from_model_other_crashes", 0)) if row.agents_on else "-"
        )
        row.llm_calls_sha256 = f.get("llm_calls_sha256") or ""
        row.record_check_sha256 = f.get("record_check_sha256") or ""
        row.record_check = _record_check(f.get("record_check"))
        found, why = search_level(tables)
        # the line of the sources under the table says that a front file is not shown (amendment 165, 165.6)
        notes.extend(n for n in tables.notes if n != f.get("front_not_shown"))
        if chain_level is not None:
            row.level, row.level_source = chain_level, LEVEL_FILE
            if found != "-" and found != chain_level and (chain_level in LEVELS_SEARCH or found in LEVELS_SEARCH):
                notes.append(f"{LEVEL_FILE} says {chain_level}; the search evidence read here shows {found}")
        else:
            row.level = found if found in ("-", "below L3") else f"{found}*"
            row.level_source = "search evidence"
        if why and found != "-":
            notes.append(f"not {('L4' if found == 'L3' else 'L3')}: " + "; ".join(why))
    else:
        if chain_level is not None:
            row.level, row.level_source = chain_level, LEVEL_FILE
        else:
            row.level, row.level_source = "?", "no evidence"
        row.outcome = row.outcome or "no search folder"
    if stop:
        row.outcome = f"{stop}; {row.outcome}" if row.outcome else stop
    return row


def _cell(text: Any) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ")


COUNT_SOURCES: dict[str, str] = {
    "summary": "from paper_summary.json (front.counts)",
    "computed": "computed here from pareto_front.json, search.json and the ledger",
    "none": "none",
}
"""What the note under each table says of the source of a run's front counts."""


def _count_cells(r: IndexRow) -> tuple[str, str, str, str]:
    """The four cells of the front's counts (amendment 157, 157.4, item 4): outside epsilon
    in an objective / in any reported metric (with the points whose ``within_epsilon`` is
    unknown), the plain Pareto points, the distinct designs, and the rows solved again /
    not delivered; ``-`` where a count is missing."""
    c = r.front_counts
    if not isinstance(c, Mapping):
        return "-", "-", "-", "-"

    def n(key: str) -> str:
        value = c.get(key)
        return "-" if value is None else str(value)

    unknown = c.get("within_epsilon_unknown_points")
    any_cell = n("outside_epsilon_points") + (f" ({unknown} unknown)" if unknown else "")
    return (
        f"{n('outside_epsilon_objective_points')} / {any_cell}",
        n("strict_front_points"),
        n("distinct_designs"),
        f"{n('resolved_subjects')} / {n('resolved_not_delivered')}",
    )


def _count_source(r: IndexRow) -> str:
    """Where a run's front counts come from and why, for the line under its table (amendment
    162, 162.3, item 4: also when the summary's count failed)."""
    if not r.front_counts_source:
        return "none (the run was not read)"
    text = COUNT_SOURCES.get(r.front_counts_source, r.front_counts_source)
    if r.front_counts_reason:
        text += f" ({r.front_counts_reason})"
    if r.front_not_shown:  # amendment 165, 165.6, item 2
        older = " (it may be older than the run's last invocation)" if r.front_counts_reason.startswith(
            lr.NO_DELIVERY
        ) else ""
        text += f"; {lr.FRONT_FILE} stands in the folder and is not shown{older}"
    disposition = (r.front_counts or {}).get("not_delivered_by_disposition")
    if isinstance(disposition, Mapping) and disposition:
        text += "; not delivered, by F1's disposition: " + ", ".join(f"{k} {v}" for k, v in disposition.items())
    return text


def markdown(rows: Sequence[IndexRow], *, title: str = "Results index") -> str:
    lines = [f"# {title}", ""]
    stamp = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    lines += [f"Written {stamp} by `tools/paper/results_index.py` from {len(rows)} run folder(s).", ""]
    for case in sorted({r.case for r in rows}):
        mine = [r for r in rows if r.case == case]
        lines += [
            f"## Case `{case}`",
            "",
            "| run folder | commit | arm | seed | budget | level | epsilon-front (delivered) | outside eps (objective / "
            "any) | plain Pareto | distinct designs | solved again / not delivered | outcome | agents that acted from "
            "the model | A4 not from the model at other crashes |",
            "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|",
        ]
        for r in mine:
            lines.append(
                "| " + " | ".join(
                    _cell(x)
                    for x in (
                        r.folder, r.commit, r.arm, r.seed, r.budget, r.level, r.front, *_count_cells(r), r.outcome,
                        r.agents or "-", r.a4_not_from_model_other_crashes or "-",
                    )
                ) + " |"
            )
        lines += [
            "",
            "Front counts (`STRUCTURE.md`, 4.10): "
            + "; ".join(f"{_cell(r.folder)}: {_cell(_count_source(r))}" for r in mine)
            + ".",
        ]
        agent_rows = [r for r in mine if r.agents_on]
        if agent_rows:
            lines += [
                "",
                "| run folder | SHA-256 of agents/llm_calls.jsonl | SHA-256 of record_check.json | record check |",
                "|---|---|---|---|",
            ]
            for r in agent_rows:
                lines.append(
                    f"| {_cell(r.folder)} | {r.llm_calls_sha256 or '-'} | {r.record_check_sha256 or '-'} | {_cell(r.record_check or 'not run')} |"
                )
        noted = [r for r in mine if r.notes]
        if noted:
            lines += ["", "Notes:", ""]
            for r in noted:
                for note in r.notes:
                    lines.append(f"- {_cell(r.folder)}: {_cell(note)}")
        lines.append("")
    lines += [
        "Levels: RULES.md section 2.1. `*`: the search levels only (a launcher run from an "
        "accepted base has no evidence of L0 to L2). `-`: a comparison arm, which has no phases.",
        "",
        "Front (amendment 157; `STRUCTURE.md`, 4.10): the delivered front is an epsilon-front, not an exact "
        "Pareto set. `epsilon-front (delivered)`: the points of `pareto_front.json` that the run vouches for; "
        "where the summary shows that F1 delivered nothing in its last invocation (then that file may be older "
        "than that invocation), or is in no known form, such a file is not shown, and the line under the table "
        "says that it stands in the folder and why (amendment 165, 165.6). The cell is 0 where the summary of a "
        "run of the engine shows that F1 delivered nothing, `-` for a comparison arm, as F1 does not run for it "
        "(amendment 172, 172.4, item 6 (c)), and `-` where the summary is in no known form, as the number of "
        "points delivered is then not known (amendment 169, 169.3). `outside eps (objective / "
        "any)`: the points whose second solve differs from their search values by more than `epsilon` in one of "
        "the three objectives / in any of the five reported metrics (`within_epsilon` false); `(N unknown)` after the "
        "second number: N points whose `within_epsilon` is null or missing (no metric was found outside its "
        "`epsilon`, and a value was missing or invalid, such as a purity outside 0 to 1, or an `epsilon` was "
        "missing). `plain "
        "Pareto`: the points with three finite objectives that no other such point plainly dominates. `distinct "
        "designs`: the different designs among the delivered points. `solved again / not delivered`: the search "
        "rows of the run's "
        "base solved a second time, and those of them not delivered. `-`: no count (a run without counts; the "
        "line under its table says why). The counts are the summary's `front.counts`; they are counted here only "
        "where `pareto_front.json` exists and there is no `paper_summary.json`, or its count failed, or it comes "
        "from a build before amendment 157, 157.3; where the summary shows that F1 delivered nothing in its last "
        "invocation, or is in no known form, there are none (amendment 162, 162.3). The line under each table "
        "names each run's source and why. The summary's `front_size` (the plain front of the "
        "search rows on their search values) is another count and is not shown.",
        "",
        "Bases and sheets (amendment 140): each run searched the base that its own chain run made, and two "
        "chain runs from the same inputs gave two different accepted bases (140.1, item 5), so rows of "
        "different chain runs are searches on different bases; from version 3 of the sheets on, the whole "
        "case's OpEx prices one feed that version 1 left out (140.2, item 7; 46.5, item 4), so runs on the "
        "two versions do not share one OpEx. The index shows neither the base nor the version of a row; a "
        "table that sets such rows side by side says so.",
        "",
    ]
    return "\n".join(lines)


def _tools_commit() -> str | None:
    try:
        done = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=False,
                              cwd=Path(__file__).resolve().parent)
    except OSError:
        return None
    return done.stdout.strip() or None


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m tools.paper.results_index",
        description="One Markdown table per case from a list of run folders.",
    )
    parser.add_argument("runs", nargs="*", type=Path, help="run folders")
    parser.add_argument("--from-file", type=Path, help="a text file with one run folder per line")
    parser.add_argument("--case", help="the case name for every folder given (else from base_case_id)")
    parser.add_argument("--out", type=Path, help="write the Markdown here (else print it)")
    parser.add_argument("--json", type=Path, help="also write the rows as JSON here")
    parser.add_argument("--title", default="Results index")
    args = parser.parse_args(argv)
    folders = list(args.runs)
    if args.from_file is not None:
        if not args.from_file.is_file():
            print(f"results_index refused: {args.from_file} does not exist", file=sys.stderr)
            return 2
        folders += [
            Path(line.strip())
            for line in args.from_file.read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.lstrip().startswith("#")
        ]
    if not folders:
        print("results_index refused: no run folder given", file=sys.stderr)
        return 2
    for target in (args.out, args.json):
        if target is None:
            continue
        try:
            lr.check_out_folder(target.parent, [f for f in folders if f.is_dir()])
        except lr.LoadError as error:
            print(f"results_index refused: {error}", file=sys.stderr)
            return 2
    rows = [index_row(folder, case=args.case) for folder in folders]
    text = markdown(rows, title=args.title)
    if args.out is not None:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text, encoding="utf-8")
        print(f"written: {args.out}")
    else:
        sys.stdout.write(text)
    if args.json is not None:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(
            json.dumps({"tools_commit": _tools_commit(), "rows": [asdict(r) for r in rows]}, indent=1) + "\n",
            encoding="utf-8",
        )
        print(f"written: {args.json}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
