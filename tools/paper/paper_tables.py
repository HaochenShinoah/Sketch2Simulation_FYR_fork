"""The paper tables (sprint stream P-S1, task 6 of BRIEF_P-S1_audits.md; stage N6).

One command writes every table of the paper that P-S1 owns, each as Markdown and CSV, with a
manifest of its inputs::

    python -m tools.paper.paper_tables --out DIR
        [--chain-run DIR ...] [--search-run DIR ...]
        [--parts-ref REF] [--campaign FILE ...] [--campaign-ref REF:PATH ...]
        [--test-limits FILE] [--card-file FILE ...]

1. ``values_by_origin``: per chain run folder (``--chain-run``), the case and the count of
   each origin of ``tools/paper/values_by_origin.py`` (the row "section feed from the
   published solution" in a section run, the cold seeds), and whether its checks pass; a run
   that stopped before its base reads "no base".
2. ``audit_counts``: per run folder (chain and search), the no-cs4 audit's file
   ``audit/no_cs4_audit.json`` (hits, import and string hits, comment mentions, listed,
   allowed by class, registry and fork text mentions, the commit and the token list's
   SHA-256) and, when present, the open-book audit's file ``audit/open_book_audit.json``
   (passed, values of origin web, check (f) run or not); "no audit file" when it is absent.
   Per chain run folder, the prompt audit's file ``prompt_audit.txt`` (C-R): its result
   line, and its hits by place as the file lists them: in a prompt outside its card blocks;
   inside a card block of a prompt; in the drawing reader's answer or the fork's script.
   Then the hits that the result rests on (marked neither "also a value of the sheet" nor
   "printed on the drawing"), in all places and inside a card block. The hits inside card
   blocks stand apart from the other hits (amendment 133, 133.4, item 6 (c)); they count
   toward the result as the file counts them, so a run with the cards on whose counted hits
   all lie inside card blocks is read by these columns, not by its result alone (133.4,
   item 5 (b)). A count is of the file's hit lines (one per line id or text, place and
   mark). The file's own counts are checked against its hit lines (each place's heading, the
   line of all hits, and the line of the hits that the result rests on against the hit lines
   with no mark): a difference is a problem. "no prompt audit file" where it is absent; a
   search run folder holds none, and its cells stay empty. A file of a build before 8b509906
   (2 Dec, 21:19 UTC) lists its hits by no place: its result is read, and that is reported
   as a problem. With ``--search-only`` the folder's own file is read, which searches every
   logged prompt under the folder (the attempt's kept file is not read).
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
   On the chain's rows of the search, ``verify_wait_s`` is the key of the search's line of
   the chain's ``status.jsonl`` (amendment 117, 117.6, item 2 (a); a name that
   ``STRUCTURE.md`` is to take, amendment 133, 133.4, item 7): the part of the chain's wait
   for the launcher's cold verification, in seconds whatever the row's unit (divide it by 60
   to compare it with ``limit`` and ``given``), shown beside the search's limit (133.4, item
   6 (a)). The chain waits for the search child the deadline it gave it (``given``),
   plus ``verify_wait_s``, plus its grace of 5 minutes (C-R's ``child``): beyond the search's
   limit by ``verify_wait_s`` plus the grace where ``given`` equals the limit, and by less
   where the command's time left less. The lines of the search in ``status.jsonl`` and the
   entries of the search in the file (``search``, and in a retry ``search_stopped_<n>
   search`` before it) are paired in their order. Where their numbers differ, only the entry
   ``search`` gets the key, from the last line of the search (the folder's own search); where
   a line of ``status.jsonl`` cannot be read or is torn, no entry gets it; either is reported
   as a problem. Empty where the line holds no such key, and where the folder holds no
   ``status.jsonl`` (reported as a problem, amendment 144, 144.3).
   ``--test-limits`` is a file ``{"format": "s2s-test-limits-1", "limits": {what: {"limit",
   "unit"}}}`` taken from the tests' command lines once they are fixed at the tag: limits
   only, never a value of a test.
7. ``handbook``: the handbook cards of each agent whose cards were on (amendment 119; the
   page ``briefs/HANDBOOK_RAG_2026-12-04.md``, section 7, P-S1's row, and section 10, item
   6), one row per agents folder (as in ``agent_calls``) and agent, named as the switch names
   it (the harness's ``A1`` is ``a1``). Cards in the file: the rows below the header of each
   card file whose SHA-256 the call records' ``retrievals`` or the log's lines name
   (``card_file_sha256``), found among ``--card-file``, the repository's
   ``handbook_cards.csv`` and its versions in git; the rows as written, beside the count that
   the tool's loader refused (``cards_refused`` of the log). Retrievals: the lines of
   ``agents/handbook_log.jsonl`` (K-S1's log, one line per query), in all, by ``mode`` and by
   the ``stage`` of the cards each returned. Cards shown: the ids in each call record's
   ``retrievals.ids``, for the calls that sent a prompt, never read from the log (amendment
   133, 133.4, item 6 (b)); A1's ids include the returned cards that stand as handbook rows
   shown, not in its card block, and they count as shown (the page, section 5, step 2, as
   amended at 128.5). Cards named: the ids under a key
   ``cards`` in the accepted answer of each call record (the basis agent's ``package.cards``
   and ``column.cards``, A1's ``cards`` per variable, a remark's, a proposal's), with those
   named but not shown in the same call. A record whose ``retrievals`` names an
   ``error_class`` or holds no list of ids is a retrieval that failed (amendment 121, 121.4,
   item 3): the record of the harness's ``failed_retrieval`` (amendment 123, 123.3 (a)); the
   record of an unexpected error of K-S1's tool, outside its stage 2, which the tool absorbs:
   mode ``exact_only``, an ``error_class``, its seqs, and the card file's SHA-256 where the
   file had loaded (the advising session's ruling of Fri 4 Dec, 20:49); and any other record
   without a list of ids. Its seqs and its card file are read where it holds them; its call
   shows no card, whatever the log's lines under its seqs list (133.4, item 6 (b)), and every
   card its answer names is named and not shown. A failure of the
   tool's stage 2 (the embedding call's deadline or error, a pin mismatch) gives mode
   ``exact_only`` with the exact cards and no ``error_class``: a call that showed those cards.
   From B-S2's 263ae15a on (the page, section 3, item 11, as amended at 128.5), a failed
   record keeps the seqs of a retrieval that had returned before the exception at the call
   site, so its log lines stand in its call record; a failed record of an earlier build holds
   no seqs, and its lines are among those that the row's note counts as lines in no call
   record. A retrieval with an empty list of ids and no ``error_class`` is a call that showed
   no card. An agents folder with no log line and no record with ``retrievals`` gives no row
   (every agent's cards off).

It reads run folders, committed pages and the card files only, writes nothing but ``--out``
and never reads a test's run folder or test inputs. Refused (exit 2): a run folder or campaign file under a
test's run folder (``new_test_*``, ``c_test*``, ``a_test_*``) or a folder named ``test sets``; a run whose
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
import io
import json
import re
import subprocess
import sys
from collections import Counter
from collections.abc import Iterator, Mapping, Sequence
from pathlib import Path
from typing import Any

if __package__ in (None, ""):  # run as a file: make ``tools.paper`` importable
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from tools.paper import load_run, render_parts, values_by_origin  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
TEST_RUN_PATTERNS = ("new_test_*", "c_test*", "a_test_*")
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
    "here as converged and accepted; L3 the search ran; L4 F1 ends with the status `verified_front` and the "
    "report is written."
)
_LEVEL = re.compile(r"\bL([0-5])\b")
_FENCE = re.compile(r"^\s*(```|~~~)")
NO_CS4 = Path("audit") / "no_cs4_audit.json"
OPEN_BOOK = Path("audit") / "open_book_audit.json"
PROMPT_AUDIT = "prompt_audit.txt"
"""The chain's prompt audit in a chain run folder (C-R, ``tools/sprint/run_case.py``): every
logged prompt searched for the source sheet's values and texts and for the card files' book
titles and locators; its hits listed by place, each place under a heading with its count, then
the count of the hits that the result rests on, then the result line."""
PROMPT_PLACES = (
    ("prompt_hits_in_prompt", "hits in a prompt: "),
    ("prompt_hits_in_card_blocks", "hits inside a card block, listed apart: "),
    ("prompt_hits_reported_apart", "hits in the drawing reader's answer or the fork's script, reported apart: "),
)
"""Each place's column and the heading of ``prompt_audit.txt`` that counts its hit lines, which
follow it, each indented by two spaces (C-R's ``prompt_audit`` at 413532e). A file of a build
before the cards has no card blocks: no line "card blocks: " and no heading of them."""
PROMPT_BLOCKS_LINE = "card blocks: "
PROMPT_BLOCKS_NOT_READ = "card blocks: not read"
_PROMPT_COUNTED = re.compile(r"^hits not .+ and not .+: (\d+)$")
"""The line of the hits that the result rests on: those marked neither way."""
_UNMARKED_HIT = re.compile(r": \d+$")
"""A hit line with no mark ends in its count; a marked one in the mark, in brackets."""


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
                 "token_list_sha256", "open_book", "web_values", "check_f", "prompt_audit",
                 *(column for column, _ in PROMPT_PLACES), "prompt_hits_counted", "prompt_hits_counted_in_card_blocks")
AUDIT_NOTES = (
    "prompt_audit: the result line of the chain run folder's prompt_audit.txt (C-R) without its 'result: '; 'no "
    "result line' where the file holds none, 'unreadable (...)' where it cannot be read, 'no prompt audit file' "
    "where it is absent; empty for a search run folder, which holds none.",
    "prompt_hits_in_prompt, prompt_hits_in_card_blocks and prompt_hits_reported_apart: the file's hit lines by place "
    "(one per line id or text, place and mark): in a prompt outside its card blocks; inside a card block of a "
    "prompt, which stand apart from the other hits (amendment 133, 133.4, item 6 (c)); in the drawing reader's "
    "answer or the fork's script. 'not read' where the file says that its card blocks were not read; empty for a "
    "file of a build before the cards, and for one before 8b509906 (2 Dec, 21:19 UTC), which lists its hits by no "
    "place (a problem).",
    "prompt_hits_counted: the hits that the result rests on (marked neither 'also a value of the sheet' nor 'printed "
    "on the drawing'), in all places; prompt_hits_counted_in_card_blocks: those inside a card block. The hits inside "
    "card blocks count toward the result, so a run with the cards on whose counted hits all lie inside card blocks "
    "is read by these columns, not by its result alone (133.4, item 5 (b)). The file's own counts are checked "
    "against its hit lines; a difference is a problem.",
)


def prompt_audit_cells(path: Path) -> tuple[dict[str, Any], list[str]]:
    """The cells of a chain run folder's ``prompt_audit.txt``, and what in it is not of the form
    read here: the result line (the last line that begins with "result: "), the hit lines
    under each heading of ``PROMPT_PLACES``, the count of the hits that the result rests on, and
    those of them inside a card block (the hit lines there with no mark). The file's own counts
    are checked against its hit lines: each heading's, the line of all hits ("hits: ") and the
    line of the hits that the result rests on (C-R writes both as the sums of its places)."""
    lines = path.read_text(encoding="utf-8").splitlines()
    results = [line[len("result: "):] for line in lines if line.startswith("result: ")]
    cells: dict[str, Any] = {"prompt_audit": results[-1] if results else "no result line"}
    issues = [] if results else ["no result line"]
    blocks = [line for line in lines if line.startswith(PROMPT_BLOCKS_LINE)]
    if not blocks and not any(line.startswith(heading) for line in lines for _, heading in PROMPT_PLACES):
        issues.append("its hits are listed by no place (a form before 8b509906, 2 Dec, 21:19 UTC): only its result is read")
        return cells, issues
    listed_by: dict[str, list[str]] = {}
    for column, heading in PROMPT_PLACES:
        at = [k for k, line in enumerate(lines) if line.startswith(heading)]
        if len(at) != 1:
            if at or blocks or column != "prompt_hits_in_card_blocks":  # a build before the cards has none
                issues.append(f"the heading '{heading.rstrip(': ')}' stands {len(at)} time(s)")
            continue
        count = lines[at[0]][len(heading):]
        listed = []
        for line in lines[at[0] + 1:]:
            if not line.startswith("  "):
                break
            listed.append(line)
        if not count.isdigit() or int(count) != len(listed):
            issues.append(f"the heading '{heading.rstrip(': ')}' counts {count}, and {len(listed)} hit line(s) follow it")
            continue
        listed_by[column] = listed
        cells[column] = len(listed)
    if "prompt_hits_in_card_blocks" in listed_by:
        cells["prompt_hits_counted_in_card_blocks"] = sum(1 for line in listed_by["prompt_hits_in_card_blocks"] if _UNMARKED_HIT.search(line))
    if blocks and blocks[0].startswith(PROMPT_BLOCKS_NOT_READ):
        cells["prompt_hits_in_card_blocks"] = cells["prompt_hits_counted_in_card_blocks"] = "not read"
    counted = [int(match.group(1)) for match in map(_PROMPT_COUNTED.match, lines) if match]
    if len(counted) == 1:
        cells["prompt_hits_counted"] = counted[0]
    else:
        issues.append(f"the line of the hits that the result rests on stands {len(counted)} time(s)")
    if len(listed_by) == (len(PROMPT_PLACES) if blocks else len(PROMPT_PLACES) - 1):  # every place read
        hit_lines = [line for listed in listed_by.values() for line in listed]
        totals = [line[len("hits: "):] for line in lines if line.startswith("hits: ")]
        if len(totals) == 1 and totals[0] != str(len(hit_lines)):
            issues.append(f"the line of all hits counts {totals[0]}, and its places hold {len(hit_lines)} hit line(s)")
        unmarked = sum(1 for line in hit_lines if _UNMARKED_HIT.search(line))
        if len(counted) == 1 and counted[0] != unmarked:
            issues.append(f"the line of the hits that the result rests on counts {counted[0]}, and {unmarked} hit line(s) "
                          "of its places bear no mark")
    return cells, issues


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
        if kind == "chain":
            prompt = run / PROMPT_AUDIT
            if prompt.is_file():
                try:
                    cells, issues = prompt_audit_cells(prompt)
                    row.update(cells)
                    problems.extend(f"prompt audit of {run.name}: {issue}" for issue in issues)
                except (OSError, ValueError) as error:  # a UnicodeDecodeError is a ValueError
                    row["prompt_audit"] = f"unreadable ({type(error).__name__})"
                    problems.append(f"prompt audit of {run.name}: {row['prompt_audit']}")
            else:
                row["prompt_audit"] = "no prompt audit file"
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
CHAIN_STATUS_FILE = "status.jsonl"
"""The chain's file of its stages (C-R): one line per stage; the search's line holds
``verify_wait_s``, the part of the chain's wait for the launcher's cold verification, in
seconds (amendment 117, 117.6, item 2 (a); a name that ``STRUCTURE.md`` is to take: amendment
133, 133.4, item 7)."""
SEARCH_STAGE = "search"
"""The stage of the search: the last word of its entries' ``what`` in ``CHAIN_USE_FILE``
(``search``, and in a retry ``search_stopped_1 search``; the attempt that a ``--search-only``
command takes up holds no line of the search) and its lines' ``stage``."""
USE_COLUMNS = ("run_folder", "side", "search_run", "what", "use", "limit", "verify_wait_s", "given", "unit", "share_of_limit",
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


def search_waits(run: Path, run_name: str, entries: Sequence[dict[str, Any]], problems: list[str]) -> None:
    """``verify_wait_s`` of the lines of the search in the chain's ``status.jsonl`` on the entries
    of the search in its use record, paired in their order (amendment 133, 133.4, item 6 (a)).
    Where their numbers differ, on the entry ``search`` alone, from the last line (the folder's
    own search); where a line of the file cannot be read or is torn, or the file itself cannot
    be read, on none; each is reported. Nothing where the record holds no search; a missing
    status file is reported."""
    searches = [e for e in entries if e["what"].rsplit(" ", 1)[-1] == SEARCH_STAGE]
    path = run / CHAIN_STATUS_FILE
    if not searches:
        return
    if not path.is_file():
        problems.append(f"use beside limits of {run_name}: no {CHAIN_STATUS_FILE} beside the {len(searches)} "
                        f"entry(ies) of the search in {CHAIN_USE_FILE}; no verify_wait_s")
        return
    try:
        lines, unreadable, torn = _read_jsonl(path)
    except OSError as error:
        problems.append(f"use beside limits of {run_name}: {CHAIN_STATUS_FILE} unreadable ({type(error).__name__}); "
                        "no verify_wait_s")
        return
    if unreadable or torn:
        what = " and ".join(part for part in (f"{unreadable} unreadable line(s)" if unreadable else "",
                                              "a torn last line" if torn else "") if part)
        problems.append(f"use beside limits of {run_name}: {what} of {CHAIN_STATUS_FILE}; no verify_wait_s, since its "
                        "lines of the search may not pair")
        return
    waits = [line.get("verify_wait_s") for line in lines if line.get("stage") == SEARCH_STAGE]
    if len(waits) == len(searches):
        pairs = list(zip(searches, waits))
    else:
        problems.append(f"use beside limits of {run_name}: {CHAIN_STATUS_FILE} holds {len(waits)} line(s) of the search "
                        f"and {CHAIN_USE_FILE} {len(searches)} entry(ies) of it; verify_wait_s only on the entry "
                        f"'{SEARCH_STAGE}', from the last line")
        pairs = [(e, waits[-1]) for e in searches if e["what"] == SEARCH_STAGE] if waits else []
    for entry, wait in pairs:
        entry["verify_wait_s"] = wait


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
        if side == "chain":
            search_waits(path.parent, run_name, entries, problems)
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


# -- 7 the handbook cards (amendment 119) ------------------------------------------------------

HANDBOOK_LOG = "handbook_log.jsonl"
"""The handbook tool's log in an agents folder: one line per retrieval (one query), with ``seq``,
``agent`` (the switch's name), ``mode``, ``returned`` (each card's ``card_id``, ``stage`` and
``score``), ``card_file_sha256`` and ``cards_refused`` among the fields of K-S1's ``LOG_FIELDS``
(the page ``briefs/HANDBOOK_RAG_2026-12-04.md``, section 3, item 7)."""
HANDBOOK_VECTORS = "handbook_vectors.json"
"""The tool's vector cache in an agents folder: no record, so it is not read."""
CARD_FILE = "sketch2sim/optim/agents/handbook_cards.csv"
HANDBOOK_MODES = ("embedding", "exact_only")
HANDBOOK_STAGES = ("exact", "nearest")
SWITCH_NAME = {"A1": "a1"}
"""The harness calls A1 ``A1``; the switch, the tool and its log call it ``a1``."""
MAX_CARD_FILE_COMMITS = 500
"""The most commits of the card file's history read when a digest is looked for."""
NOT_FOUND = "not found"
UNREADABLE = "unreadable"
HANDBOOK_COLUMNS = (
    "run_folder", "side", "search_run", "agent", "card_file_sha256", "cards_in_file", "cards_refused",
    "calls_with_cards", "calls_retrieval_failed", "retrievals", "retrievals_embedding", "retrievals_exact_only",
    "returned_exact", "returned_nearest", "cards_shown", "cards_shown_distinct", "cards_named",
    "cards_named_distinct", "named_not_shown", "note",
)
HANDBOOK_NOTES = (
    "One row per agents folder and agent whose cards were on: a line of agents/handbook_log.jsonl or a call record "
    "with retrievals; an agents folder with neither gives no row. The agent is named as the switch names it: a1 is "
    "A1 of the table agent_calls.",
    "cards_in_file: the rows below the header of each card file whose SHA-256 the call records or the log name, in "
    "the order of card_file_sha256 ('not found' or 'unreadable' in its place); the rows as written, before the "
    "tool's loader refused any. cards_refused: the rows that the loader refused, as the log gives it.",
    "calls_with_cards: the call records with retrievals; calls_retrieval_failed: those whose retrievals name an "
    "error_class or hold no list of ids, a retrieval that failed: the harness's failed retrieval (a failure at the "
    "call site, or of the tool's import), an unexpected error of the tool outside its stage 2, which the tool absorbs "
    "(mode exact_only, an error_class, its seqs, and the card file's SHA-256 where the file had loaded), or any other "
    "record without a list of ids. The call ran with no card. A failure of the tool's stage 2 gives exact_only with "
    "the exact cards and no error_class: a call that showed those cards. A retrieval with an empty list of ids and no "
    "error_class is a call that showed no card, not a failed one.",
    "retrievals: the readable lines of the log, one per query; by mode, embedding or exact_only. returned_exact and "
    "returned_nearest: the cards those lines returned after the tool's cut, the cards it gave the call, by stage (a "
    "card returned for two queries of a call counts twice). A call whose retrieval then failed at its call site, or "
    "that sent no prompt, showed none of them. From B-S2's 263ae15a on, a failed record keeps the seqs of a "
    "retrieval that had returned, so its lines stand in its call record; a failed record of an earlier build holds "
    "none, and the note counts the lines of the log in no call record.",
    "cards_shown: the ids in each call record's retrievals.ids, for the calls that sent a prompt (a try or more) "
    "and whose retrieval did not fail, summed over the calls; never read from agents/handbook_log.jsonl: a record "
    "with an error_class showed none, whatever the log's lines under its seqs list (amendment 133, 133.4, item 6 "
    "(b)). A1's ids include the returned cards that stand as handbook rows shown, not in its card block, and they "
    "count as shown; cards_shown_distinct: each id once.",
    "cards_named: the ids under a key cards in the accepted answer of each call record, each once per call, summed "
    "over the calls (a call whose retrieval failed was shown none of them); cards_named_distinct: each id once; "
    "named_not_shown: those that the same call did not show.",
)


def _agents_folders(runs: Sequence[tuple[Path, str]]) -> list[tuple[str, str, str | None, Path]]:
    """``(run folder, side, search run, agents folder)`` as ``agent_calls`` reads them
    (``load_run.chain_and_search_agents``): a launcher's run folder is a search; a chain folder's
    own agents are the chain's and each ``search/<run_id>/`` a search; a search folder that lies
    inside a chain folder given too comes with that chain, once."""
    chains = [run.resolve() for run, kind in runs if kind == "chain"]
    done: set[Path] = set()
    out: list[tuple[str, str, str | None, Path]] = []
    for run, kind in runs:
        here = run.resolve()
        if here in done or (kind == "search" and any(_inside(here, c) for c in chains)):
            continue
        done.add(here)
        if (run / load_run.RUN_MANIFEST).is_file():
            out.append((run.name, "search", run.name, run / load_run.AGENTS_DIR))
            continue
        out.append((run.name, "chain", None, run / load_run.AGENTS_DIR))
        holder = run / load_run.SEARCH_DIR
        for search in sorted(d for d in holder.iterdir() if d.is_dir()) if holder.is_dir() else []:
            out.append((run.name, "search", search.name, search / load_run.AGENTS_DIR))
    return out


def named_cards(answer: Any) -> list[str]:
    """The card ids that an answer names: each string of a list under a key ``cards``, at any
    depth, in order."""
    found: list[str] = []

    def walk(item: Any) -> None:
        if isinstance(item, Mapping):
            for key, value in item.items():
                if key == "cards" and isinstance(value, list):
                    found.extend(v for v in value if isinstance(v, str))
                else:
                    walk(value)
        elif isinstance(item, list):
            for value in item:
                walk(value)

    walk(answer)
    return found


def count_cards(data: bytes) -> int:
    """The cards of a card file: its rows below the header that hold a cell (``csv.Error`` where
    the file is no CSV that can be read)."""
    rows = list(csv.reader(io.StringIO(data.decode("utf-8-sig", errors="replace"), newline="")))
    return sum(1 for row in rows[1:] if any(cell.strip() for cell in row))


def _git_bytes(*args: str) -> bytes | None:
    try:
        done = subprocess.run(["git", "--no-optional-locks", "-C", str(REPO), *args], capture_output=True, check=False, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return done.stdout if done.returncode == 0 else None


def _card_file_versions() -> Iterator[tuple[bytes, str]]:
    """The card file's versions in git, newest first: one ``git log --all --full-history
    --no-merges --raw`` names the blob that each commit wrote (at most ``MAX_CARD_FILE_COMMITS``
    commits; a version that only a merge wrote, a resolved conflict, is not read), and each blob
    is read once, when the caller asks for it."""
    listing = _git_bytes("log", "--all", "--full-history", "--no-merges", f"--max-count={MAX_CARD_FILE_COMMITS}",
                         "--no-abbrev", "--raw", "--format=commit %H", "--", CARD_FILE)
    commit, seen = "", set()
    for raw in (listing or b"").decode("utf-8", errors="replace").splitlines():
        if raw.startswith("commit "):
            commit = raw[len("commit "):].strip()
        elif raw.startswith(":"):
            fields = raw.split("\t", 1)[0].split()
            blob = fields[3] if len(fields) >= 5 else ""
            if blob and set(blob) != {"0"} and blob not in seen:
                seen.add(blob)
                data = _git_bytes("cat-file", "blob", blob)
                if data is not None:
                    yield data, f"{commit[:12]}:{CARD_FILE}"


def card_file_counts(wanted: set[str], card_files: Sequence[Path], problems: list[str]) -> dict[str, tuple[int | None, str]]:
    """``{sha256: (cards, where)}`` for each wanted digest found: the files given first, then the
    repository's card file, then its versions in git; ``cards`` is None where the file is no CSV
    that can be read (a problem)."""
    found: dict[str, tuple[int | None, str]] = {}

    def take(data: bytes, where: str) -> None:
        digest = hashlib.sha256(data).hexdigest()
        if digest in wanted and digest not in found:
            try:
                found[digest] = (count_cards(data), where)
            except csv.Error as error:
                found[digest] = (None, where)
                problems.append(f"handbook: the card file {where} cannot be read as CSV ({error})")

    for path in [*card_files, REPO / CARD_FILE]:
        if path.is_file():
            take(path.read_bytes(), str(path.resolve()))
    if wanted - set(found):
        for data, where in _card_file_versions():
            take(data, where)
            if not wanted - set(found):
                break
    return found


def _int(value: Any) -> int | None:
    return value if isinstance(value, int) and not isinstance(value, bool) else None


def _read_jsonl(path: Path) -> tuple[list[dict[str, Any]], int, bool]:
    """``(lines, unreadable, torn)``: one object per readable line; a line that is no JSON object
    is counted and not read; a last line without its line end (a stop during a write) is left
    out as torn."""
    data = path.read_bytes()
    end = data.rfind(b"\n") + 1
    lines: list[dict[str, Any]] = []
    unreadable = 0
    for raw in data[:end].split(b"\n"):
        if not raw.strip():
            continue
        try:
            item = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, ValueError):
            item = None
        if isinstance(item, dict):
            lines.append(item)
        else:
            unreadable += 1
    return lines, unreadable, bool(data[end:].strip())


def _handbook_folder(folder: Path, label: str, problems: list[str]) -> dict[str, Any] | None:
    """What one agents folder holds of the handbook, per agent (by the switch's names), or None
    when no agent's cards were on there."""
    notes: list[str] = []
    lines: list[dict[str, Any]] | None = None
    if (folder / HANDBOOK_LOG).is_file():
        lines, unreadable, torn = _read_jsonl(folder / HANDBOOK_LOG)
        if torn:
            notes.append(f"a torn last line of {HANDBOOK_LOG} left out")
        if unreadable:
            notes.append(f"{unreadable} unreadable line(s) in {HANDBOOK_LOG}")
            problems.append(f"handbook of {label}: {unreadable} line(s) of {HANDBOOK_LOG} are no JSON object (not counted)")
    agents: dict[str, dict[str, Any]] = {}

    def of(name: Any) -> dict[str, Any]:
        return agents.setdefault(SWITCH_NAME.get(str(name), str(name)), {
            "calls": 0, "failed": 0, "unsent": 0, "shown": 0, "shown_ids": set(), "named": 0, "named_ids": set(),
            "not_shown": 0, "record_seqs": set(), "log_seqs": set(), "lines": 0, "modes": Counter(),
            "stages": Counter(), "shas": set(), "refused": set(),
        })

    for path in sorted(folder.glob("*.json")):
        if path.name == HANDBOOK_VECTORS:
            continue
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as error:
            problems.append(f"handbook of {label}: {path.name} unreadable ({type(error).__name__})")
            continue
        if not isinstance(payload, Mapping) or payload.get("format") != load_run.RECORD_FORMAT:
            continue
        retrievals = payload.get("retrievals")
        if not isinstance(retrievals, Mapping):
            continue  # a call whose agent's cards were off
        entry = of(payload.get("agent"))
        entry["calls"] += 1
        seqs = retrievals.get("seqs")
        if isinstance(seqs, list):
            entry["record_seqs"].update(s for s in seqs if _int(s) is not None)
        if isinstance(retrievals.get("card_file_sha256"), str):
            entry["shas"].add(retrievals["card_file_sha256"])
        ids, error_class = retrievals.get("ids"), retrievals.get("error_class")
        failed = (isinstance(error_class, str) and bool(error_class)) or not isinstance(ids, list)
        unsent = _int(payload.get("tries")) == 0
        if failed:
            # the retrieval failed and the call ran with no card: the record of the harness's
            # failed_retrieval names the error's class (amendment 123, 123.3 (a)), and so does
            # the record of an unexpected error that K-S1's tool absorbs (the advising session's
            # ruling of Fri 4 Dec, 20:49); a record without a list of ids counts the same
            # (amendment 121, 121.4, item 3)
            entry["failed"] += 1
        elif unsent:
            entry["unsent"] += 1  # no try: no prompt, so no card was shown (a fallback such as llm_disabled)
        shown = [] if failed or unsent else [i for i in ids if isinstance(i, str)]
        entry["shown"] += len(shown)
        entry["shown_ids"].update(shown)
        named = set(named_cards(payload.get("answer"))) if payload.get("source") == "llm" else set()
        entry["named"] += len(named)
        entry["named_ids"].update(named)
        entry["not_shown"] += len(named - set(shown))
    for line in lines or []:
        entry = of(line.get("agent"))
        entry["lines"] += 1
        entry["modes"][str(line.get("mode"))] += 1
        returned = line.get("returned")
        for card in returned if isinstance(returned, list) else []:
            entry["stages"][str(card.get("stage")) if isinstance(card, Mapping) else "None"] += 1
        if _int(line.get("seq")) is not None:
            entry["log_seqs"].add(line["seq"])
        if isinstance(line.get("card_file_sha256"), str):
            entry["shas"].add(line["card_file_sha256"])
        if _int(line.get("cards_refused")) is not None:
            entry["refused"].add(line["cards_refused"])
    if not agents:
        return None
    return {"agents": agents, "log": lines is not None, "notes": notes}


def handbook_rows(runs: Sequence[tuple[Path, str]], card_files: Sequence[Path], problems: list[str],
                  inputs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    held = []
    try:
        folders = _agents_folders(runs)
    except Exception as error:  # noqa: BLE001 - reported; the other tables stand
        problems.append(f"handbook: the agents folders not listed ({type(error).__name__}: {error})")
        folders = []
    for run_name, side, search_run, folder in folders:
        label = run_name if search_run in (None, run_name) else f"{run_name}/{search_run}"
        try:
            got = _handbook_folder(folder, label, problems) if folder.is_dir() else None
        except Exception as error:  # noqa: BLE001 - the folder is reported, the table goes on
            problems.append(f"handbook of {label}: not read ({type(error).__name__}: {error})")
            continue
        if got is not None:
            held.append(({"run_folder": run_name, "side": side, "search_run": search_run}, got))
    wanted = {sha for _, got in held for entry in got["agents"].values() for sha in entry["shas"]}
    counts: dict[str, tuple[int | None, str]] = {}
    if wanted:
        try:
            counts = card_file_counts(wanted, card_files, problems)
        except Exception as error:  # noqa: BLE001 - reported; the rows stand without their counts
            problems.append(f"handbook: the card files not counted ({type(error).__name__}: {error})")
    for sha in sorted(counts):
        inputs.append({"card_file": counts[sha][1], "sha256": sha, "cards": counts[sha][0]})

    def cards_of(sha: str) -> str:
        if sha not in counts:
            return NOT_FOUND
        return UNREADABLE if counts[sha][0] is None else str(counts[sha][0])

    rows = []
    for base, got in held:
        for agent in sorted(got["agents"]):
            e = got["agents"][agent]
            shas = sorted(e["shas"])
            log = got["log"]
            note = list(got["notes"]) + ([] if log else [f"no {HANDBOOK_LOG}"])
            note += [f"mode {m}: {n}" for m, n in sorted(e["modes"].items()) if m not in HANDBOOK_MODES]
            note += [f"stage {s}: {n}" for s, n in sorted(e["stages"].items()) if s not in HANDBOOK_STAGES]
            if len(shas) > 1:
                note.append(f"{len(shas)} card files")
            if e["unsent"]:
                note.append(f"{e['unsent']} call(s) with cards sent no prompt (no try)")
            if log and e["record_seqs"] - e["log_seqs"]:
                note.append(f"{len(e['record_seqs'] - e['log_seqs'])} seq(s) of the call records not in the log")
            if e["log_seqs"] - e["record_seqs"]:
                note.append(f"{len(e['log_seqs'] - e['record_seqs'])} line(s) of the log in no call record")
            rows.append({
                **base, "agent": agent, "card_file_sha256": "; ".join(shas) or None,
                "cards_in_file": "; ".join(cards_of(s) for s in shas) or None,
                "cards_refused": "; ".join(str(v) for v in sorted(e["refused"])) or None,
                "calls_with_cards": e["calls"], "calls_retrieval_failed": e["failed"],
                "retrievals": e["lines"] if log else None,
                "retrievals_embedding": e["modes"].get("embedding", 0) if log else None,
                "retrievals_exact_only": e["modes"].get("exact_only", 0) if log else None,
                "returned_exact": e["stages"].get("exact", 0) if log else None,
                "returned_nearest": e["stages"].get("nearest", 0) if log else None,
                "cards_shown": e["shown"], "cards_shown_distinct": len(e["shown_ids"]),
                "cards_named": e["named"], "cards_named_distinct": len(e["named_ids"]),
                "named_not_shown": e["not_shown"], "note": "; ".join(note) or None,
            })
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
    parser.add_argument("--card-file", type=Path, action="append", default=[],
                        help="a handbook card file to count, besides the repository's and its versions in git (repeatable)")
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
        for path in args.card_file:
            where = _forbidden_place(path)
            if where:
                raise Refused(f"the card file {path} lies in {where}")
            if not path.is_file():
                raise Refused(f"the card file {path} is not a file")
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
    written += _write_table(args.out, "audit_counts", "The audits, per run", AUDIT_COLUMNS, audit_rows(runs, problems),
                            notes=AUDIT_NOTES)
    written += _write_table(args.out, "agent_calls", "Agent calls: the chain beside the search", AGENT_COLUMNS, agent_rows(runs, problems))
    written += _write_table(
        args.out, "use_beside_limits", "Use beside limits (one budget rule for every case)", USE_COLUMNS,
        use_rows(runs, test_limits, problems),
        notes=[f"Search side: the key {USE_KEY} of paper_summary.json (A-S1); chain side: the file {CHAIN_USE_FILE} of the chain run folder (C-R).",
               "given: the minutes a chain stage was given to run (C-R; 0 for a stage not started for want of time); empty where the record has none.",
               "verify_wait_s: on the chain's rows of the search, the key of the search's line of status.jsonl (C-R): the part of the "
               "chain's wait for the launcher's cold verification, in seconds, whatever the row's unit; divide it by 60 to compare it "
               "with limit and given. The chain waits for the search the deadline it gave it "
               "(given), plus verify_wait_s, plus its grace of 5 minutes: beyond the search's limit by verify_wait_s plus the grace "
               "where given equals the limit (amendment 133, 133.4, item 6 (a)), and by less where given is below it. Empty elsewhere. "
               "On a row of the search it is also empty where the chain run folder holds no status.jsonl, which is reported as "
               "a problem (amendment 144, 144.3).",
               "A limit that is null (A-S1's entries; C-R's for a copied fork) gives no share_of_limit.",
               "test_limit: the limit of the tests' command lines for the same item, when --test-limits gives it."],
    )
    written += _write_table(args.out, "handbook", "Handbook cards: retrievals, cards shown and cards named, per agent",
                            HANDBOOK_COLUMNS, handbook_rows(runs, args.card_file, problems, inputs), notes=HANDBOOK_NOTES)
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
