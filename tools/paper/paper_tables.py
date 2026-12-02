"""The paper tables (sprint stream P-S1, task 6 of BRIEF_P-S1_audits.md; stage N6).

One command writes every table of the paper that P-S1 owns, each as Markdown and CSV, with a
manifest of its inputs::

    python -m tools.paper.paper_tables --out DIR
        [--chain-run DIR ...] [--search-run DIR ...]
        [--parts-ref REF] [--campaign FILE ...] [--campaign-ref REF:PATH ...]

1. ``values_by_origin``: per chain run folder (``--chain-run``), the case and the count of
   each origin of ``tools/paper/values_by_origin.py`` (the row "section feed from the
   published solution" in a section run, the cold seeds), and whether its checks pass.
2. ``audit_counts``: per run folder (chain and search), the no-cs4 audit's file
   ``audit/no_cs4_audit.json`` (hits, import and string hits, comment mentions, listed,
   allowed by class, registry and fork text mentions, the commit and the token list's
   SHA-256) and, when present, the open-book audit's file ``audit/open_book_audit.json``
   (passed, values of origin web, check (f) run or not). A run folder without an audit file
   is listed with "no audit file".
3. ``parts``: ``PARTS.md`` rendered with its evidence checked (``render_parts.py``), at
   ``--parts-ref`` (default ``origin/sprint/dec7``); skipped with ``--parts-ref none``.
4. ``campaign``: every started run of the campaign, counted from the rows of
   ``REHEARSALS.md``, of the "Rehearsals" sections of progress notes, and, for the tests, of
   the fixed-column rows of ``ATTEMPTS_B.md`` and ``ATTEMPTS_C.md`` (``--campaign FILE`` or
   ``--campaign-ref REF:PATH``). Every row of a table with a column "Level" is one started run
   (in a progress note only the tables under a heading that names rehearsals). Counts per
   source and case: started; reached L2 (an accepted base); reached L3 (the search ran to its
   end); reached L4 (a verified front and its report): the level is the first ``L0`` to
   ``L5`` in the row's cell "Level" (none counts as started only). The rows themselves are
   not copied: only their case, level and source.
5. ``agent_calls``: per run folder, the agent calls of the chain (``basis``, ``reader``,
   ``builder``, ``reviewer``) beside those of the search (A1 to A4), from the harness's files
   (``load_run.chain_and_search_agents``): calls, tries, accepted tries, fallbacks, tokens.

It reads run folders and committed pages only, writes nothing but ``--out`` (refused inside a
run folder or inside the repository) and never reads a test's run folder (``runs/new_test_*``,
``runs/c_test*``: refused). Exit codes: 0 every table written; 1 written, but a check of
the tables failed (a values-by-origin check, an evidence entry of PARTS.md, an unreadable
source; each is named in ``paper_tables_manifest.json``); 2 refused.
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
LEVELS = ("L2", "L3", "L4")
_LEVEL = re.compile(r"\bL([0-5])\b")
NO_CS4 = Path("audit") / "no_cs4_audit.json"
OPEN_BOOK = Path("audit") / "open_book_audit.json"


class Refused(Exception):
    """A refusal (exit 2)."""


def _inside(path: Path, folder: Path) -> bool:
    try:
        path.resolve().relative_to(folder.resolve())
    except ValueError:
        return False
    return True


def _check_run(path: Path) -> None:
    if not path.is_dir():
        raise Refused(f"the run folder {path} is not a folder")
    for part in path.resolve().parts:
        if any(fnmatch.fnmatch(part.lower(), p) for p in TEST_RUN_PATTERNS):
            raise Refused(f"{path} is a test's run folder; the paper tables never read one")


def _git(*args: str) -> tuple[int, str]:
    try:
        done = subprocess.run(["git", "--no-optional-locks", "-C", str(REPO), *args], capture_output=True, text=True,
                              encoding="utf-8", errors="replace", check=False)
    except OSError:
        return 1, ""
    return done.returncode, done.stdout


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
    for name in ("run_case_command.json",):
        path = run / name
        if path.is_file():
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                return None
            return str(data.get("case")) if isinstance(data, Mapping) and data.get("case") else None
    return None


# -- 1 values by origin ------------------------------------------------------------------------


def origin_rows(chain_runs: Sequence[Path], problems: list[str]) -> list[dict[str, Any]]:
    rows = []
    for run in chain_runs:
        row: dict[str, Any] = {"run_folder": run.name, "case": _case_of(run)}
        try:
            report = values_by_origin.check(run)
        except Exception as error:  # noqa: BLE001 - the folder is listed with its reason
            row["checks"] = f"not read: {type(error).__name__}: {error}"
            problems.append(f"values by origin of {run.name}: {row['checks']}")
            rows.append(row)
            continue
        feed = set(report.section_feed)
        counts: dict[str, int] = {}
        for entry in report.values:
            source = str(entry.get("source"))
            if source == "answer" and values_by_origin._key(entry) in feed:
                continue
            counts[source] = counts.get(source, 0) + 1
        for source, _name in values_by_origin.ORIGINS:
            row[source] = counts.pop(source, 0)
        row["not on the list"] = sum(counts.values())
        row[values_by_origin.SECTION_ROW] = len(feed) if report.section_run else "-"
        row["cold seeds"] = len(report.cold_seeds)
        row["values"] = len(report.values)
        row["checks"] = "pass" if report.passed else "FAIL: " + "; ".join(n for n, ok, _ in report.checks if not ok)
        if not report.passed:
            problems.append(f"values by origin of {run.name}: a check fails")
        rows.append(row)
    return rows


def origin_columns() -> list[str]:
    return ["run_folder", "case", *(s for s, _ in values_by_origin.ORIGINS), "not on the list",
            values_by_origin.SECTION_ROW, "cold seeds", "values", "checks"]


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


def _tables_with_headings(text: str) -> list[tuple[list[str], list[str], list[list[str]]]]:
    """Each Markdown table with the stack of headings it stands under."""
    out = []
    stack: list[tuple[int, str]] = []
    lines = text.replace("\r\n", "\n").split("\n")
    i = 0
    while i < len(lines):
        line = lines[i]
        heading = re.match(r"(#+)\s*(.*)", line)
        if heading:
            depth = len(heading.group(1))
            stack = [(d, t) for d, t in stack if d < depth] + [(depth, heading.group(2).strip())]
        if line.lstrip().startswith("|") and i + 1 < len(lines) and re.fullmatch(r"\s*\|?[\s:|-]+\|?\s*", lines[i + 1]):
            header = render_parts._cells(line)
            rows = []
            i += 2
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                rows.append(render_parts._cells(lines[i]))
                i += 1
            out.append(([t for _, t in stack], header, rows))
            continue
        i += 1
    return out


def campaign_runs(label: str, text: str) -> list[dict[str, Any]]:
    """The started runs of one source: each row of a table with a column "Level" (in a
    progress note only under a heading that names rehearsals), as (source, case, level)."""
    name = label.rsplit("/", 1)[-1].upper()
    note = not (name.startswith("REHEARSALS") or name.startswith("ATTEMPTS"))
    runs = []
    for headings, header, rows in _tables_with_headings(text):
        low = [h.strip().lower() for h in header]
        if "level" not in low:
            continue
        if note and not any("rehears" in h.lower() for h in headings):
            continue
        at_level, at_case = low.index("level"), (low.index("case") if "case" in low else None)
        for row in rows:
            if not any(c.strip() for c in row):
                continue
            cell = row[at_level] if at_level < len(row) else ""
            found = _LEVEL.search(cell)
            case = row[at_case] if at_case is not None and at_case < len(row) else ""
            case = re.sub(r"`([^`]*)`", r"\1", case).split(",")[0].split("(")[0].strip() or "?"
            runs.append({"source": label, "case": case, "level": int(found.group(1)) if found else None})
    return runs


def campaign_rows(runs: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    groups: dict[tuple[str, str], list[Mapping[str, Any]]] = {}
    for run in runs:
        groups.setdefault((str(run["source"]), str(run["case"])), []).append(run)
    rows = []
    for (source, case), mine in sorted(groups.items()):
        row: dict[str, Any] = {"source": source, "case": case, "started": len(mine)}
        for level in LEVELS:
            n = int(level[1])
            row[f"reached {level}"] = sum(1 for r in mine if r["level"] is not None and r["level"] >= n)
        row["no level"] = sum(1 for r in mine if r["level"] is None)
        rows.append(row)
    if rows:
        total: dict[str, Any] = {"source": "all", "case": "all"}
        for key in ("started", *(f"reached {lv}" for lv in LEVELS), "no level"):
            total[key] = sum(r[key] for r in rows)
        rows.append(total)
    return rows


def _read_campaign(files: Sequence[Path], refs: Sequence[str], problems: list[str], inputs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    runs: list[dict[str, Any]] = []
    for path in files:
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as error:
            problems.append(f"campaign source {path}: unreadable ({type(error).__name__})")
            continue
        inputs.append({"campaign": str(path), "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest()})
        runs += campaign_runs(path.name, text)
    for spec in refs:
        ref, _, rel = spec.partition(":")
        code, text = _git("show", f"{ref}:{rel}")
        if code != 0 or not rel:
            problems.append(f"campaign source {spec}: cannot be read with git show")
            continue
        commit = _git("rev-parse", ref)[1].strip()
        inputs.append({"campaign": spec, "commit": commit, "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest()})
        runs += campaign_runs(f"{ref}:{rel}", text)
    return runs


# -- the command ------------------------------------------------------------------------------------


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m tools.paper.paper_tables", description="The paper tables of P-S1 (task 6).")
    parser.add_argument("--out", type=Path, required=True, help="the folder for the tables (outside the repository and every run folder)")
    parser.add_argument("--chain-run", type=Path, action="append", default=[], help="a chain run folder (repeatable)")
    parser.add_argument("--search-run", type=Path, action="append", default=[], help="a search run folder (repeatable)")
    parser.add_argument("--parts-ref", default="origin/sprint/dec7", help="the ref of PARTS.md ('none': skip)")
    parser.add_argument("--campaign", type=Path, action="append", default=[], help="REHEARSALS.md, a progress note or ATTEMPTS_*.md")
    parser.add_argument("--campaign-ref", action="append", default=[], help="the same, read as REF:PATH with git show")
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
        if _inside(args.out, REPO):
            raise Refused(f"the output {args.out} lies inside the repository")
        args.out.mkdir(parents=True, exist_ok=True)
        for run, kind in runs:
            inputs.append({"run_folder": str(run.resolve()), "kind": kind})
        written += _write_table(args.out, "values_by_origin", "Values by origin, per chain run", origin_columns(),
                                origin_rows(args.chain_run, problems))
        written += _write_table(args.out, "audit_counts", "The audits, per run", AUDIT_COLUMNS, audit_rows(runs, problems))
        agent_rows = []
        for run, _ in runs:
            for row in load_run.chain_and_search_agents(run):
                agent_rows.append({"run_folder": run.name, **row})
        agent_columns = ["run_folder", "side", "search_run", "agent", "calls", "tries", "accepted_on_try_1", "accepted_on_try_2",
                         "accepted_on_try_3", "source_llm", "fallbacks", "fallback_reasons", "tokens_total", "latency_median_s"]
        written += _write_table(args.out, "agent_calls", "Agent calls: the chain beside the search", agent_columns, agent_rows)
        campaign = campaign_rows(_read_campaign(args.campaign, args.campaign_ref, problems, inputs))
        written += _write_table(
            args.out, "campaign", "The campaign: every started run", ["source", "case", "started", *(f"reached {lv}" for lv in LEVELS), "no level"],
            campaign, notes=["A run is a row of a table with a column Level; its level is the first L0 to L5 in that cell."],
        )
        if args.parts_ref.lower() != "none":
            repo = render_parts.Repo(REPO, args.parts_ref, render_parts._main_checkout(REPO).resolve())
            tables = render_parts.parse_tables(repo.read_parts(render_parts.PARTS))
            text, ok = render_parts.render(tables, repo)
            path = args.out / "parts.md"
            path.write_text(f"# PARTS.md rendered ({args.parts_ref}), evidence checked\n\n{text}", encoding="utf-8", newline="\n")
            written.append(path)
            if not ok:
                problems.append("PARTS.md: an evidence entry was not found")
            inputs.append({"parts": f"{args.parts_ref}:{render_parts.PARTS}", "commit": _git("rev-parse", args.parts_ref)[1].strip()})
    except Exception as error:  # noqa: BLE001 - every failure is exit 2
        kind = "" if isinstance(error, (Refused, render_parts.Refused)) else f"{type(error).__name__}: "
        print(f"paper_tables refused: {kind}{error}", file=sys.stderr)
        return 2
    manifest = {
        "format": "s2s-paper-tables-1",
        "made_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "tool_commit": _git("rev-parse", "HEAD")[1].strip() or None,
        "inputs": inputs,
        "outputs": [{"file": p.name, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()} for p in written],
        "problems": problems,
    }
    (args.out / "paper_tables_manifest.json").write_text(json.dumps(manifest, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"paper tables: {len(written)} file(s) in {args.out}; {len(problems)} problem(s)")
    for problem in problems:
        print(f"problem: {problem}")
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
