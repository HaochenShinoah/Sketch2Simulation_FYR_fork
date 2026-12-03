"""The paper tables (sprint stream P-S1, task 6 of BRIEF_P-S1_audits.md; stage N6).

One command writes every table of the paper that P-S1 owns, each as Markdown and CSV, with a
manifest of its inputs::

    python -m tools.paper.paper_tables --out DIR
        [--chain-run DIR ...] [--search-run DIR ...]
        [--parts-ref REF] [--campaign FILE ...] [--campaign-ref REF:PATH ...]

1. ``values_by_origin``: per chain run folder (``--chain-run``), the case and the count of
   each origin of ``tools/paper/values_by_origin.py`` (the row "section feed from the
   published solution" in a section run, the cold seeds), and whether its checks pass; a run
   that stopped before its base reads "no base".
2. ``audit_counts``: per run folder (chain and search), the no-cs4 audit's file
   ``audit/no_cs4_audit.json`` (hits, import and string hits, comment mentions, listed,
   allowed by class, registry and fork text mentions, the commit and the token list's
   SHA-256) and, when present, the open-book audit's file ``audit/open_book_audit.json``
   (passed, values of origin web, check (f) run or not); "no audit file" when it is absent.
3. ``parts``: ``PARTS.md`` rendered with its evidence checked (``render_parts.py``), at
   ``--parts-ref`` (default ``origin/sprint/dec7``); skipped with ``--parts-ref none``.
4. ``campaign``: every started run of the campaign, from ``REHEARSALS.md``, from the sections
   of progress notes whose heading (level 2 or lower) begins with "Rehearsal", and, for the
   tests, from ``ATTEMPTS_B.md`` and ``ATTEMPTS_C.md`` (``--campaign FILE`` or
   ``--campaign-ref REF:PATH``). Every row of a table whose header has a column that begins
   with "Level" is one started run; rows after a blank line under the same heading continue
   the table. A run is counted once: a row that names a run folder already counted (column
   "Run folder"), and a source whose bytes were read already, are dropped and reported. The
   level is the first ``L0`` to ``L5`` in the row's level cell (a cell with two different
   levels is reported). The columns follow RULES.md section 2.1: started (every row); built
   (L1); converged and accepted (L2: the base case runs, accepted and searchable); search ran
   (L3); front and report (L4). Only the case, the level and the source of a row are used.
5. ``agent_calls``: per run folder, the agent calls of the chain (``basis``, ``reader``,
   ``builder``, ``reviewer``) beside those of the search (A1 to A4), from the harness's files
   (``load_run.chain_and_search_agents``): calls, tries, accepted tries, fallbacks, tokens. A
   search folder that lies inside a chain folder given too is read once.
6. ``use_beside_limits``: one budget rule for every case (Haochen's word of 3 Dec, about
   00:01, point 6; R41): each run's use beside its limits, and beside the limits of the
   tests' command lines (``--test-limits FILE``). The search side is the key ``USE_KEY`` of
   ``paper_summary.json`` in each ``search/<id>/`` of a launcher's run folder (A-S1); the chain
   side is the file ``CHAIN_USE_FILE`` of a chain run folder (C-R). Both are read in one form:
   a list of ``{"what", "use", "limit", "unit"}``, or a mapping from ``what`` to ``{"use",
   "limit", "unit"}`` (``used``/``value`` read as ``use``; ``cap``/``budget``/``deadline`` as
   ``limit``). The key and the file are named as A-S1 (a8d9fb5, f967e96) and C-R (09f6fb0)
   built them, both in the list form. A ``limit`` may be null (A-S1's entries; C-R's for a
   copied fork): such a row has no ``share_of_limit``. C-R's entries carry one more key,
   ``given``: the minutes a stage was given to run (below its cap where the command's own
   time left less; 0 for a stage not started for want of time; null for a copied fork),
   shown in its own column beside the limit and never read as one. Values are shown as the
   records hold them (C-R writes minutes to 4 places, so 0 shows as ``0.0``).
   ``--test-limits`` is a file ``{"format": "s2s-test-limits-1", "limits": {what: {"limit",
   "unit"}}}`` taken from the tests' command lines once they are fixed at the tag: limits
   only, never a value of a test.

It reads run folders and committed pages only, writes nothing but ``--out`` and never reads
a test's run folder or test inputs. Refused (exit 2): a run folder or campaign file under a
test's run folder (``new_test_*``, ``c_test*``) or a folder named ``test sets``; a run whose
``run_case_command.json`` records ``--kind test``; an output inside a run folder or inside the
repository (the worktree or its main checkout). Exit codes: 0 every table written with no
problem; 1 written, with problems (each in ``paper_tables_manifest.json``); 2 refused.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import fnmatch
import hashlib
import json
import re
import subprocess
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

if __package__ in (None, ""):  # run as a file: make ``tools.paper`` importable
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from tools.paper import load_run, render_parts, values_by_origin  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
TEST_RUN_PATTERNS = ("new_test_*", "c_test*")
TEST_SETS_FOLDER = "test sets"
LEVEL_COLUMNS = (
    ("built (L1)", 1),
    ("converged and accepted (L2)", 2),
    ("search ran (L3)", 3),
    ("front and report (L4)", 4),
)
"""The columns of the campaign table and the level each needs (RULES.md section 2.1)."""
CAMPAIGN_NOTE = (
    "A started run is a row of a table with a column Level; its level is the first L0 to L5 in that cell. "
    "Levels as RULES.md section 2.1: L1 the build ran; L2 the base case runs (accepted and searchable), read "
    "here as converged and accepted; L3 the search ran; L4 a verified front and its report."
)
_LEVEL = re.compile(r"\bL([0-5])\b")
_FENCE = re.compile(r"^\s*(```|~~~)")
NO_CS4 = Path("audit") / "no_cs4_audit.json"
OPEN_BOOK = Path("audit") / "open_book_audit.json"


class Refused(Exception):
    """A refusal (exit 2)."""


def _say(text: str) -> None:
    """Print, never failing on a console that cannot show a character."""
    encoding = getattr(sys.stdout, "encoding", None) or "utf-8"
    print(text.encode(encoding, errors="replace").decode(encoding, errors="replace"))


def _inside(path: Path, folder: Path) -> bool:
    try:
        path.resolve().relative_to(folder.resolve())
    except ValueError:
        return False
    return True


def _forbidden_place(path: Path) -> str | None:
    for part in path.resolve().parts:
        low = part.lower()
        if low == TEST_SETS_FOLDER:
            return f"a folder named '{TEST_SETS_FOLDER}'"
        if any(fnmatch.fnmatch(low, p) for p in TEST_RUN_PATTERNS):
            return "a test's run folder"
    return None


def _check_run(path: Path) -> None:
    if not path.is_dir():
        raise Refused(f"the run folder {path} is not a folder")
    where = _forbidden_place(path)
    if where:
        raise Refused(f"{path} lies in {where}; the paper tables never read one")
    command = path / "run_case_command.json"
    if command.is_file():
        try:
            data = json.loads(command.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            data = None
        argv = [str(a) for a in data.get("argv") or []] if isinstance(data, Mapping) else []
        kind = data.get("kind") if isinstance(data, Mapping) else None
        tested = kind == "test" or "--kind=test" in argv or any(a == "--kind" and b == "test" for a, b in zip(argv, argv[1:]))
        if tested:
            raise Refused(f"{path} is a run of a test (--kind test); the paper tables never read one")


def _git(*args: str) -> tuple[int, str]:
    try:
        done = subprocess.run(["git", "--no-optional-locks", "-C", str(REPO), *args], capture_output=True, text=True,
                              encoding="utf-8", errors="replace", check=False)
    except OSError:
        return 1, ""
    return done.returncode, done.stdout


def _tool_commit() -> str | None:
    code, head = _git("rev-parse", "HEAD")
    if code != 0:
        return None
    code, status = _git("status", "--porcelain")
    return head.strip() + ("+status-unknown" if code != 0 else ("+dirty" if status.strip() else ""))


def _write_table(out: Path, name: str, title: str, columns: Sequence[str], rows: Sequence[Mapping[str, Any]], notes: Sequence[str] = ()) -> list[Path]:
    def cell(value: Any) -> str:
        text = "" if value is None else str(value)
        return text.replace("|", "\\|").replace("\n", " ")

    lines = [f"# {title}", ""]
    if rows:
        lines += ["| " + " | ".join(columns) + " |", "|" + "---|" * len(columns)]
        lines += ["| " + " | ".join(cell(r.get(c)) for c in columns) + " |" for r in rows]
    else:
        lines.append("No row.")
    if notes:
        lines += ["", *(f"- {n}" for n in notes)]
    md = out / f"{name}.md"
    md.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    path = out / f"{name}.csv"
    with open(path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(columns)
        for r in rows:
            writer.writerow(["" if r.get(c) is None else r.get(c) for c in columns])
    return [md, path]


def _case_of(run: Path) -> str | None:
    path = run / "run_case_command.json"
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return str(data.get("case")) if isinstance(data, Mapping) and data.get("case") else None


# -- 1 values by origin ------------------------------------------------------------------------


def origin_columns() -> list[str]:
    return ["run_folder", "case", *(s for s, _ in values_by_origin.ORIGINS), "not on the list",
            values_by_origin.SECTION_ROW, "cold seeds", "values", "checks"]


def origin_rows(chain_runs: Sequence[Path], problems: list[str]) -> list[dict[str, Any]]:
    rows = []
    for run in chain_runs:
        row: dict[str, Any] = {"run_folder": run.name, "case": _case_of(run)}
        if not (run / values_by_origin.HANDOVER).is_file():
            row["checks"] = "no base (the run stopped before its base)"
            rows.append(row)
            continue
        try:
            report = values_by_origin.check(run)
        except Exception as error:  # noqa: BLE001 - the folder is listed with its reason
            row["checks"] = f"not read: {type(error).__name__}: {error}"
            problems.append(f"values by origin of {run.name}: {row['checks']}")
            rows.append(row)
            continue
        counts: dict[str, int] = {}
        feed = 0
        for entry in report.values:
            if report.row(entry) == values_by_origin.SECTION_ROW:
                feed += 1
                continue
            source = str(entry.get("source"))
            counts[source] = counts.get(source, 0) + 1
        for source, _name in values_by_origin.ORIGINS:
            row[source] = counts.pop(source, 0)
        row["not on the list"] = sum(counts.values())
        row[values_by_origin.SECTION_ROW] = feed if report.section_run else "-"
        row["cold seeds"] = len(report.cold_seeds)
        row["values"] = len(report.values)
        row["checks"] = "pass" if report.passed else "FAIL: " + "; ".join(n for n, ok, _ in report.checks if not ok)
        if not report.passed:
            problems.append(f"values by origin of {run.name}: a check fails")
        rows.append(row)
    return rows


# -- 2 audit counts ------------------------------------------------------------------------------


AUDIT_COLUMNS = ("run_folder", "kind", "no_cs4", "hits", "import_hits", "string_hits", "comment_mentions", "listed",
                 "allowed_hash_only", "allowed_own_name", "registry_mentions", "fork_text_mentions", "code_commit",
                 "token_list_sha256", "open_book", "web_values", "check_f")


def audit_rows(runs: Sequence[tuple[Path, str]], problems: list[str]) -> list[dict[str, Any]]:
    rows = []
    for run, kind in runs:
        row: dict[str, Any] = {"run_folder": run.name, "kind": kind}
        path = run / NO_CS4
        if path.is_file():
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                allowed = data.get("allowed") or []
                row.update(
                    no_cs4="0 hits" if data.get("hits") == 0 else "HITS",
                    hits=data.get("hits"),
                    import_hits=len(data.get("import_hits") or []),
                    string_hits=len(data.get("string_hits") or []),
                    comment_mentions=len(data.get("comment_mentions") or []),
                    listed=len(data.get("listed") or []),
                    allowed_hash_only=sum(1 for a in allowed if a.get("place") == "hash only"),
                    allowed_own_name=sum(1 for a in allowed if a.get("place") == "the audit's own name"),
                    registry_mentions=len(data.get("registry_mentions") or []) if "registry_mentions" in data else None,
                    fork_text_mentions=len(data.get("fork_text_mentions") or []) if "fork_text_mentions" in data else None,
                    code_commit=data.get("code_commit"),
                    token_list_sha256=data.get("token_list_sha256"),
                )
            except (OSError, ValueError, AttributeError) as error:
                row["no_cs4"] = f"unreadable ({type(error).__name__})"
                problems.append(f"audit counts of {run.name}: {row['no_cs4']}")
        else:
            row["no_cs4"] = "no audit file"
        book = run / OPEN_BOOK
        if book.is_file():
            try:
                data = json.loads(book.read_text(encoding="utf-8"))
                row["open_book"] = "pass" if data.get("passed") else "FAIL"
                row["web_values"] = data.get("web_values")
                f = (data.get("checks") or {}).get("f") or {}
                row["check_f"] = "not run" if f.get("passed") is None else ("pass" if f.get("passed") else "FAIL")
            except (OSError, ValueError, AttributeError) as error:
                row["open_book"] = f"unreadable ({type(error).__name__})"
                problems.append(f"open-book audit of {run.name}: {row['open_book']}")
        rows.append(row)
    return rows


# -- 4 the campaign --------------------------------------------------------------------------------


def tables_with_headings(text: str) -> list[tuple[list[tuple[int, str]], list[str], list[list[str]]]]:
    """Each Markdown table with the stack of headings (level, text) it stands under; rows after
    blank lines under the same heading continue the table; fenced code is skipped."""
    out: list[tuple[list[tuple[int, str]], list[str], list[list[str]]]] = []
    stack: list[tuple[int, str]] = []
    lines = text.replace("\r\n", "\n").split("\n")
    fenced = False
    i = 0
    while i < len(lines):
        line = lines[i]
        if _FENCE.match(line):
            fenced = not fenced
            i += 1
            continue
        if fenced:
            i += 1
            continue
        heading = re.match(r"(#+)\s*(.*)", line)
        if heading:
            depth = len(heading.group(1))
            stack = [(d, t) for d, t in stack if d < depth] + [(depth, heading.group(2).strip())]
        if line.lstrip().startswith("|") and i + 1 < len(lines) and re.fullmatch(r"\s*\|?[\s:|-]+\|?\s*", lines[i + 1]):
            header = render_parts.split_cells(line)
            rows: list[list[str]] = []
            i += 2
            while i < len(lines):
                if lines[i].lstrip().startswith("|"):
                    rows.append(render_parts.split_cells(lines[i]))
                    i += 1
                    continue
                # blank lines, then more rows with no new header: the same table goes on
                j = i
                while j < len(lines) and not lines[j].strip():
                    j += 1
                if j > i and j < len(lines) and lines[j].lstrip().startswith("|") and not (
                    j + 1 < len(lines) and re.fullmatch(r"\s*\|?[\s:|-]+\|?\s*", lines[j + 1])
                ):
                    i = j
                    continue
                break
            out.append((list(stack), header, rows))
            continue
        i += 1
    return out


def campaign_runs(label: str, text: str, problems: list[str]) -> list[dict[str, Any]]:
    """The started runs of one source, as (source, case, level, run folder)."""
    name = label.rsplit("/", 1)[-1].upper()
    attempts = name.startswith("ATTEMPTS")
    note = not (name.startswith("REHEARSALS") or attempts)
    runs = []
    for stack, header, rows in tables_with_headings(text):
        low = [h.strip().lower() for h in header]
        under_rehearsals = any(d >= 2 and t.lower().startswith("rehearsal") for d, t in stack)
        if note and not under_rehearsals:
            continue
        level_at = next((k for k, h in enumerate(low) if h.startswith("level")), None)
        if level_at is None:
            if rows and (attempts or (note and under_rehearsals)):
                problems.append(f"campaign source {label}: a table of {len(rows)} row(s) under '{stack[-1][1] if stack else ''}' has no column Level; its rows are not counted")
            continue
        case_at = low.index("case") if "case" in low else None
        folder_at = next((k for k, h in enumerate(low) if h.startswith("run folder")), None)
        for row in rows:
            if not any(c.strip() for c in row):
                continue
            cell = row[level_at] if level_at < len(row) else ""
            levels = [int(m) for m in _LEVEL.findall(cell)]
            if len(set(levels)) > 1:
                problems.append(f"campaign source {label}: a level cell names {len(set(levels))} levels; the first is taken")
            case = row[case_at] if case_at is not None and case_at < len(row) else ""
            case = re.sub(r"`([^`]*)`", r"\1", case).split(",")[0].split("(")[0].strip() or "?"
            folder = row[folder_at].strip().strip("`").replace("\\", "/").lower() if folder_at is not None and folder_at < len(row) else ""
            runs.append({"source": label, "case": case, "level": levels[0] if levels else None, "folder": folder or None})
    return runs


def campaign_rows(runs: Sequence[Mapping[str, Any]], problems: list[str]) -> list[dict[str, Any]]:
    seen: dict[str, str] = {}
    kept: list[Mapping[str, Any]] = []
    for run in runs:
        folder = run.get("folder")
        if folder and folder not in ("-", "none"):
            if folder in seen:
                problems.append(f"campaign: the run folder of a row of {run['source']} is already counted from {seen[folder]}; counted once")
                continue
            seen[folder] = str(run["source"])
        kept.append(run)
    groups: dict[tuple[str, str], list[Mapping[str, Any]]] = {}
    for run in kept:
        groups.setdefault((str(run["source"]), str(run["case"])), []).append(run)
    rows = []
    for (source, case), mine in sorted(groups.items()):
        row: dict[str, Any] = {"source": source, "case": case, "started": len(mine)}
        for column, n in LEVEL_COLUMNS:
            row[column] = sum(1 for r in mine if r["level"] is not None and r["level"] >= n)
        row["no level"] = sum(1 for r in mine if r["level"] is None)
        rows.append(row)
    if rows:
        total: dict[str, Any] = {"source": "all (each run once)", "case": "all"}
        for key in ("started", *(c for c, _ in LEVEL_COLUMNS), "no level"):
            total[key] = sum(r[key] for r in rows)
        rows.append(total)
    return rows


def _read_campaign(files: Sequence[Path], refs: Sequence[str], problems: list[str], inputs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    runs: list[dict[str, Any]] = []
    read: dict[str, str] = {}

    def take(label: str, text: str, extra: dict[str, Any]) -> None:
        digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
        inputs.append({"campaign": label, "sha256": digest, **extra})
        if digest in read:
            problems.append(f"campaign source {label}: the same text as {read[digest]}; read once")
            return
        read[digest] = label
        runs.extend(campaign_runs(label, text, problems))

    for path in files:
        try:
            text = path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError) as error:
            problems.append(f"campaign source {path}: unreadable ({type(error).__name__})")
            continue
        take(path.name, text, {})
    for spec in refs:
        ref, _, rel = spec.partition(":")
        code, text = _git("show", f"{ref}:{rel}")
        if code != 0 or not rel:
            problems.append(f"campaign source {spec}: cannot be read with git show")
            continue
        take(f"{ref}:{rel}", text.lstrip("\ufeff"), {"commit": _git("rev-parse", ref)[1].strip()})
    return runs


# -- the command ------------------------------------------------------------------------------------


USE_KEY = "use_beside_limits"
"""The key of ``paper_summary.json`` that holds a search's use beside its limits, as A-S1 built
it (a8d9fb5, f967e96; Haochen's point 6 of 3 Dec): a list of ``{"what", "use", "limit",
"unit"}``, ``limit`` a number or null."""
CHAIN_USE_FILE = "use_beside_limits.json"
"""The file of a chain run folder that holds each stage's minutes beside its cap, as C-R built
it (09f6fb0): the same list, each entry with one more key, ``given`` (the minutes the stage
was given to run)."""
USE_COLUMNS = ("run_folder", "side", "search_run", "what", "use", "limit", "given", "unit", "share_of_limit",
               "test_limit", "share_of_test_limit")
_USE_ALIASES = ("use", "used", "value")
_LIMIT_ALIASES = ("limit", "cap", "budget", "deadline")


def _first(entry: Mapping[str, Any], names: Sequence[str]) -> Any:
    return next((entry[n] for n in names if n in entry), None)


def use_entries(data: Any) -> list[dict[str, Any]]:
    """The entries of a use record, in either form; an entry without ``what`` is skipped."""
    if isinstance(data, Mapping):
        data = [{"what": k, **(v if isinstance(v, Mapping) else {"use": v})} for k, v in data.items()]
    out = []
    for entry in data if isinstance(data, list) else []:
        if isinstance(entry, Mapping) and entry.get("what") not in (None, ""):
            out.append({"what": str(entry["what"]), "use": _first(entry, _USE_ALIASES),
                        "limit": _first(entry, _LIMIT_ALIASES), "given": entry.get("given"),
                        "unit": entry.get("unit")})
    return out


def _share(use: Any, limit: Any) -> str | None:
    try:
        u, lim = float(use), float(limit)
    except (TypeError, ValueError):
        return None
    return f"{100 * u / lim:.0f} %" if lim else None


def use_rows(runs: Sequence[tuple[Path, str]], test_limits: Mapping[str, Any], problems: list[str]) -> list[dict[str, Any]]:
    """Each run's use beside its limits and beside the tests' limits (one budget rule)."""
    records: list[tuple[str, str, str | None, Path, str | None]] = []  # (run, side, search run, file, key)
    for run, kind in runs:
        if kind == "chain":
            records.append((run.name, "chain", None, run / CHAIN_USE_FILE, None))
            holder = run / load_run.SEARCH_DIR
            launchers = sorted(d for d in holder.iterdir() if d.is_dir()) if holder.is_dir() else []
        else:
            launchers = [run]
        for launcher in launchers:
            searches = sorted((launcher / load_run.SEARCH_DIR).glob(f"*/{load_run.PAPER_SUMMARY}"))
            if not searches:
                records.append((run.name, "search", launcher.name, launcher / load_run.PAPER_SUMMARY, USE_KEY))
            for summary in searches:
                records.append((run.name, "search", f"{launcher.name}/{summary.parent.name}" if kind == "chain" else summary.parent.name, summary, USE_KEY))
    rows = []
    for run_name, side, search_run, path, key in records:
        base = {"run_folder": run_name, "side": side, "search_run": search_run}
        if not path.is_file():
            rows.append({**base, "what": f"no use record ({path.name})"})
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as error:
            problems.append(f"use beside limits of {run_name}: {path.name} unreadable ({type(error).__name__})")
            continue
        if key is not None:
            if not isinstance(data, Mapping) or key not in data:
                rows.append({**base, "what": f"no key {key} in {path.name}"})
                continue
            data = data[key]
        entries = use_entries(data)
        listed = len(data) if isinstance(data, (list, Mapping)) else 0
        if not entries:
            problems.append(f"use beside limits of {run_name}: {path.name} holds no entry with 'what'")
        elif listed > len(entries):
            problems.append(f"use beside limits of {run_name}: {listed - len(entries)} entry(ies) of {path.name} without 'what' skipped")
        for e in entries:
            test = test_limits.get(e["what"])
            test_limit = test.get("limit") if isinstance(test, Mapping) else test
            rows.append({**base, **e, "share_of_limit": _share(e["use"], e["limit"]),
                         "test_limit": test_limit, "share_of_test_limit": _share(e["use"], test_limit)})
    return rows


def read_test_limits(path: Path | None) -> dict[str, Any]:
    if path is None:
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise Refused(f"the test limits {path} cannot be read ({type(error).__name__})") from None
    if not isinstance(data, Mapping) or data.get("format") != "s2s-test-limits-1" or not isinstance(data.get("limits"), Mapping):
        raise Refused(f"the test limits {path} are not of the format s2s-test-limits-1")
    return dict(data["limits"])


AGENT_COLUMNS = ("run_folder", "side", "search_run", "agent", "calls", "tries", "accepted_on_try_1", "accepted_on_try_2",
                 "accepted_on_try_3", "source_llm", "fallbacks", "fallback_reasons", "tokens_total", "latency_median_s", "note")


def agent_rows(runs: Sequence[tuple[Path, str]], problems: list[str]) -> list[dict[str, Any]]:
    rows = []
    chains = [run.resolve() for run, kind in runs if kind == "chain"]
    done: set[Path] = set()
    for run, kind in runs:
        here = run.resolve()
        if here in done or (kind == "search" and any(_inside(here, c) for c in chains)):
            continue  # read once: a search folder inside a chain folder given too comes with it
        done.add(here)
        try:
            found = load_run.chain_and_search_agents(run)
        except Exception as error:  # noqa: BLE001 - the folder is reported, the tables go on
            problems.append(f"agent calls of {run.name}: not read ({type(error).__name__}: {error})")
            continue
        rows += [{"run_folder": run.name, **row} for row in found]
    return rows


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m tools.paper.paper_tables", description="The paper tables of P-S1 (task 6).")
    parser.add_argument("--out", type=Path, required=True, help="the folder for the tables (outside the repository and every run folder)")
    parser.add_argument("--chain-run", type=Path, action="append", default=[], help="a chain run folder (repeatable)")
    parser.add_argument("--search-run", type=Path, action="append", default=[], help="a search run folder (repeatable)")
    parser.add_argument("--parts-ref", default="origin/sprint/dec7", help="the ref of PARTS.md ('none': skip)")
    parser.add_argument("--campaign", type=Path, action="append", default=[], help="REHEARSALS.md, a progress note or ATTEMPTS_*.md")
    parser.add_argument("--campaign-ref", action="append", default=[], help="the same, read as REF:PATH with git show")
    parser.add_argument("--test-limits", type=Path, help="the limits of the tests' command lines (format s2s-test-limits-1)")
    args = parser.parse_args(argv)
    problems: list[str] = []
    inputs: list[dict[str, Any]] = []
    written: list[Path] = []
    try:
        runs = [(p, "chain") for p in args.chain_run] + [(p, "search") for p in args.search_run]
        for run, _ in runs:
            _check_run(run)
            if _inside(args.out, run):
                raise Refused(f"the output {args.out} lies inside the run folder {run}")
        for path in args.campaign:
            where = _forbidden_place(path)
            if where:
                raise Refused(f"the campaign source {path} lies in {where}")
        test_limits = read_test_limits(args.test_limits)
        for repo in {REPO.resolve(), render_parts.main_checkout(REPO).resolve()}:
            if _inside(args.out, repo):
                raise Refused(f"the output {args.out} lies inside the repository {repo}")
    except Exception as error:  # noqa: BLE001 - every refusal is exit 2
        kind = "" if isinstance(error, Refused) else f"{type(error).__name__}: "
        _say_err(f"paper_tables refused: {kind}{error}")
        return 2
    args.out.mkdir(parents=True, exist_ok=True)
    for run, kind in runs:
        inputs.append({"run_folder": str(run.resolve()), "kind": kind})
    written += _write_table(args.out, "values_by_origin", "Values by origin, per chain run", origin_columns(),
                            origin_rows(args.chain_run, problems))
    written += _write_table(args.out, "audit_counts", "The audits, per run", AUDIT_COLUMNS, audit_rows(runs, problems))
    written += _write_table(args.out, "agent_calls", "Agent calls: the chain beside the search", AGENT_COLUMNS, agent_rows(runs, problems))
    written += _write_table(
        args.out, "use_beside_limits", "Use beside limits (one budget rule for every case)", USE_COLUMNS,
        use_rows(runs, test_limits, problems),
        notes=[f"Search side: the key {USE_KEY} of paper_summary.json (A-S1); chain side: the file {CHAIN_USE_FILE} of the chain run folder (C-R).",
               "given: the minutes a chain stage was given to run (C-R; 0 for a stage not started for want of time); empty where the record has none.",
               "A limit that is null (A-S1's entries; C-R's for a copied fork) gives no share_of_limit.",
               "test_limit: the limit of the tests' command lines for the same item, when --test-limits gives it."],
    )
    if args.test_limits is not None:
        inputs.append({"test_limits": str(args.test_limits), "sha256": hashlib.sha256(args.test_limits.read_bytes()).hexdigest()})
    campaign = campaign_rows(_read_campaign(args.campaign, args.campaign_ref, problems, inputs), problems)
    written += _write_table(args.out, "campaign", "The campaign: every started run",
                            ["source", "case", "started", *(c for c, _ in LEVEL_COLUMNS), "no level"], campaign, notes=[CAMPAIGN_NOTE])
    if args.parts_ref.lower() != "none":
        try:
            repo = render_parts.Repo(REPO, args.parts_ref, render_parts.main_checkout(REPO).resolve())
            tables = render_parts.parse_tables(repo.read_parts(render_parts.PARTS))
            if not tables:
                problems.append(f"PARTS.md at {args.parts_ref} holds no table")
            text, ok = render_parts.render(tables, repo)
            path = args.out / "parts.md"
            path.write_text(f"# PARTS.md rendered ({args.parts_ref}), evidence checked\n\n{text}", encoding="utf-8", newline="\n")
            written.append(path)
            if not ok:
                problems.append("PARTS.md: an evidence entry was not found")
            inputs.append({"parts": f"{args.parts_ref}:{render_parts.PARTS}", "commit": _git("rev-parse", args.parts_ref)[1].strip()})
        except Exception as error:  # noqa: BLE001 - reported; the other tables stand
            problems.append(f"PARTS.md at {args.parts_ref}: not rendered ({type(error).__name__}: {error})")
    manifest = {
        "format": "s2s-paper-tables-1",
        "made_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "tool_commit": _tool_commit(),
        "inputs": inputs,
        "outputs": [{"file": p.name, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()} for p in written],
        "problems": problems,
    }
    (args.out / "paper_tables_manifest.json").write_text(json.dumps(manifest, indent=1) + "\n", encoding="utf-8", newline="\n")
    _say(f"paper tables: {len(written)} file(s) in {args.out}; {len(problems)} problem(s)")
    for problem in problems:
        _say(f"problem: {problem}")
    return 0 if not problems else 1


def _say_err(text: str) -> None:
    encoding = getattr(sys.stderr, "encoding", None) or "utf-8"
    print(text.encode(encoding, errors="replace").decode(encoding, errors="replace"), file=sys.stderr)


if __name__ == "__main__":
    sys.exit(main())
