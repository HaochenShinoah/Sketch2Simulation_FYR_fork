"""The chain command: one launch builds a case from its drawing and user sheet to an
accepted base folder (and, for a test, searches on from it).

    python tools/sprint/run_case.py --kind {development,test} --case LABEL --image PNG
        --workbook XLSX --answers JSON --source-sheet JSON [--reactions JSON]
        --run-folder DIR --marker MD --deadline-min N [--agents {off,on}] [--live-llm]
        [--fork-from DIR] [--remark TEXT] [--free-rounds {on,off}] [--drawing-to-builder]
        [--web] [--stop-after STAGE] [--solve-budget N] [--morris-r N]
        [--backbone-evals N] [--seed N] [--variables JSON]

Stream C-R (BRIEF_C-R_chain.md, task 1; STRUCTURE.md, sections 2 and 3). Run it from the
repository's root (the folder that holds the key file). Each stage is a child process with
its deadline; the chain stops at the first exit code that is not zero. The stages, in
this order:

  checks   freeze_check.txt and answer_check.txt, with the workbook's own check
           (python -m sketch2sim.optim.settings check WORKBOOK); a failed check starts no
           stage
  fork     python -m sketch2sim.optim.spec_loop ... --stage fork; with --fork-from the
           folder is copied into <run folder>/fork/ instead (status line "copied")
  basis    python -m sketch2sim.optim.agents.basis_agent --run-folder DIR --answers JSON
           [--reactions JSON] [--live-llm]
  d0       python -m sketch2sim.optim.spec_loop ... --stage d0
  loop     python -m sketch2sim.optim.spec_loop ... --stage loop [--reactions JSON]
           --agents {off,on} [--live-llm] [--free-rounds {on,off}] [--drawing-to-builder]
           [--web]  (the build stage)
  accept   python -m sketch2sim.optim.acceptance --run-folder DIR --answers JSON --marker
           MD --deadline-min N; then, whenever accept/<run_id>/acceptance.json exists,
           python -m sketch2sim.optim.agents.reviewer --run-folder DIR [--live-llm]. The
           stage's exit code is the checker's: 0 accepted and searchable; 13 not accepted
           and 14 accepted, not searchable, each a stop before export
  export   python -m sketch2sim.optim.plain_base export-chain --run-folder DIR --case LABEL
           --kind KIND --image PNG --answers JSON --workbook XLSX [--reactions JSON]
  dry_run  python -m sketch2sim.optim.plain_base check <run folder>/base (the folder check)
  search   only with --kind test, or with --kind development --stop-after search (a
           rehearsal, never a run of record): python -m sketch2sim.optim.run_search --base
           <run folder>/base --workbook XLSX --run-folder <run folder>/search/<run_id>
           --arm engine --seed N --deadline-min M --verify-front --marker MD --stream S
           --agents {off,on} [--live-llm] [--solve-budget N] [--morris-r N]
           [--backbone-evals N] [--variables JSON]
  audit    always and last, also after a stop: python tools/paper/audit_no_cs4.py
           --run-folder DIR, and python tools/paper/audit_open_book.py --run-folder DIR
           when the book is open; then the chain's own prompt_audit.txt and level.json

A development run ends after dry_run (then audit). A test runs on to search, unless
--stop-after names the one value TEST_STOP_AFTER allows. The source sheet is never passed
to a child and never copied into the run folder: only the checks and the prompt audit
read it.

Flags:
  --kind               development (a development case) or test (a frozen test case)
  --case               the case's label; equal to the label of its answer and source sheets
  --image              the drawing
  --workbook           the settings workbook
  --answers            the answer sheet (ANSWERS_FORMAT.md; the package may be "not given")
  --source-sheet       the machine-readable source sheet (required for both kinds)
  --reactions          reactions.json (USER_SHEET.md, section 2.2), when the drawing has a
                       reactor; passed to basis, loop and export
  --run-folder         a new run folder (one chain per folder)
  --marker             logs/notes_<machine>/HYSYS_IN_USE_<stream>.md, passed to the stages
                       that start HYSYS, which write and remove it; the chain itself holds
                       no marker
  --deadline-min       the wall deadline of the whole chain, in minutes
  --agents, --live-llm passed to basis (--live-llm), loop, the reviewer (--live-llm) and
                       search; a chain run with --agents off is a part test
  --fork-from          development only: a fork folder of an earlier run, with its
                       fork_input.json; copied instead of running the fork; refused when
                       its image hash differs from --image, when it has no
                       fork_input.json, and when it lies under a path of the bench list
                       (STRUCTURE.md, section 10, first table)
  --remark             copied into run_case_command.json (export copies it into
                       handover.json)
  --free-rounds        on or off, passed to loop
  --drawing-to-builder, --web
                       development only: the open-book switches, passed to loop; either
                       one makes the book "open" (run_case_command.json, key "book")
  --stop-after         the last stage before audit: for a development case any stage from
                       checks to search (default dry_run); for a test only the values of
                       TEST_STOP_AFTER
  --solve-budget, --morris-r, --backbone-evals, --seed (default 1), --variables
                       passed to search (--variables: development only)
  --fake               stand-in children; accepted only when a test hands the chain its
                       stand-ins (main(argv, hooks=...))

Deadlines (minutes): checks 5, fork 45, basis 30, d0 20, loop 90, accept 30 (the reviewer
then gets up to 15 more), export 10, dry_run 10, search 240, audit 15. No stage gets more
than what is left of --deadline-min after a reserve of 15 for the audit (the log says
which rule set each deadline). A child that keeps its own --deadline-min (fork, d0, loop,
accept, search) gets a grace of 5 minutes more before the chain ends its process tree
(taskkill /T on the child's own process id); HYSYS, started through COM, is not in that
tree.

HYSYS: around fork (when it runs), d0, loop, accept and search the chain takes a process
census (sketch2sim.optim.hysys.processes.census). Before the stage it goes on only when no
AspenHysys.exe runs and no HYSYS_IN_USE_*.md lies in the marker's folder. After the stage
it may end only an AspenHysys.exe whose process id is new in that second census, by that
id and its recorded start time, logs it, and never touches any other process. Every child
gets S2S_HYSYS_KEEP_OPEN=0 and PYTHONPATH set to this checkout. A fork stage that exits 0
without an .hsc in <run folder>/fork/outputs is a stop.

Files written into the run folder:
  run_case_command.json    the command line, the commit, git status, the machine, the path of
                           the sketch2sim package, "book", "remark", "fork_from", and under
                           "inputs" the path and SHA-256 of every file a flag names (links 1,
                           2 and 9 of the hash chain, STRUCTURE.md 3.3)
  freeze_check.txt         each given file's SHA-256: a test's against FREEZE.md (found above
                           its table "Development cases"; FREEZE.md equal to its copy at the
                           tag test-freeze when that tag exists); a development case's
                           drawing against a JSON record beside its source sheet and the
                           source sheet against drawing.json; the commit, git status, the
                           machine, the HYSYS build. One line per file:
                           "<name>: sha256 <hex>: <where found>"
  answer_check.txt         checks 1 to 8 of ANSWERS_FORMAT.md
  status.jsonl             one line per stage: stage, start, end, exit_code, deadline_s,
                           timed_out, run_id (the newest run-id folder the stage made under
                           <stage>/, or null), mode ("run" or "copied"), and the exit code of
                           a second child (reviewer_exit, open_book_audit_exit) where there
                           is one
  run_case_log.jsonl       the census before and after each HYSYS stage, every process the
                           chain ended (id and start time), the deadline rule of each stage,
                           the source folder of --fork-from
  stage_<child>.out.txt, stage_<child>.err.txt   each child's output
  stop_record.json         on a stop: everything the chain knows about it
  stop_record_public.json  on a stop: the keys stage, error_class, code_file and line (a
                           string of digits, or null); no message text and no number
  prompt_audit.txt         every logged prompt (each llm_calls.jsonl under the run folder) and
                           the fork's script (fork/outputs/*.py), searched for each value of the
                           source sheet classed comparison only or production target, and for
                           each provenance text and citation of the sheet files; a hit is
                           named by the line's id, or by the file and key, never by its value
  level.json               the level of RULES.md section 2.1 that the evidence shows (key
                           "level": "L0" to "L4", or null)

Exit codes: 0 done (every stage up to the last one, and the audit, exit 0); 2 refused
before any stage (flags, files, --fork-from, a run folder in use); 3 a check failed
(freeze_check.txt or answer_check.txt), no stage started; 4 a stage stopped (its exit
code, its deadline, a fork build without an .hsc, accept's 13 or 14): see
stop_record_public.json; 5 a HYSYS stage could not start (an AspenHysys.exe runs, the
census failed, or a HYSYS marker is present); 6 an AspenHysys.exe that the chain's own
stage started could not be ended (ask Haochen); 7 every stage ran, but the audit stage did
not end with 0 (audit/no_cs4_audit.json); 8 an error of the chain itself
(stop_record.json).

The chain holds no path, name or value of any case; it imports nothing of the pipeline but
the process table (sketch2sim.optim.hysys.processes), and it reads no bench file: the
bench list comes from STRUCTURE.md itself.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
import os
import platform
import re
import secrets
import shutil
import subprocess
import sys
import time
import traceback
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:  # the process table of this checkout, not of another one
    sys.path.insert(0, str(REPO))

from sketch2sim.optim.hysys import processes  # noqa: E402

KINDS = ("development", "test")
STAGES = ("checks", "fork", "basis", "d0", "loop", "accept", "export", "dry_run", "search", "audit")
HYSYS_STAGES = ("fork", "d0", "loop", "accept", "search")
OWN_DEADLINE = ("fork", "d0", "loop", "accept", "search")
RUN_ID_STAGES = ("basis", "d0", "loop", "accept", "search")
TEST_STOP_AFTER: tuple[str, ...] = ("loop",)
"""The --stop-after values a test may take (a base-case attempt). Today "loop"; it becomes
("dry_run",) only on Haochen's word and with the new line in FREEZE.md (amendment 10.12,
point 1)."""
DEVELOPMENT_END = "dry_run"
STOP_AFTER = STAGES[:-1]
STAGE_CAP_MIN = {
    "checks": 5.0,
    "fork": 45.0,
    "basis": 30.0,
    "d0": 20.0,
    "loop": 90.0,
    "accept": 30.0,
    "export": 10.0,
    "dry_run": 10.0,
    "search": 240.0,
    "audit": 15.0,
}
REVIEWER_CAP_MIN = 15.0
RESERVE_MIN = 15.0
GRACE_S = 300.0
"""A child that keeps its own --deadline-min gets this much more before the chain ends it."""

FREEZE_MD = Path("docs") / "optimization" / "sprint" / "FREEZE.md"
STRUCTURE_MD = Path("docs") / "optimization" / "sprint" / "STRUCTURE.md"
FREEZE_TAG = "test-freeze"
DEV_TABLE_HEADING = re.compile(r"^##\s+Development cases\b", re.MULTILINE)
BENCH_HEADING = re.compile(r"^##\s+10\b.*bench", re.MULTILINE | re.IGNORECASE)
HYSYS_EXE_GLOB = ("Program Files/AspenTech", "Aspen HYSYS V*/AspenHysys.exe")
AUDIT_TOOL = Path("tools") / "paper" / "audit_no_cs4.py"
AUDIT_OPEN_BOOK = Path("tools") / "paper" / "audit_open_book.py"

EXIT = {
    "done": 0,
    "refused": 2,
    "checks": 3,
    "stopped": 4,
    "hysys_start": 5,
    "hysys_left": 6,
    "audit": 7,
    "error": 8,
}

SPEC_LOOP_EXITS = {
    2: "refused",
    3: "start_refused",
    4: "session",
    5: "hash_after",
    6: "named_stop",
    7: "stop_b",
    8: "error_exit",
    9: "hysys_left",
    10: "not_built",
    11: "wall_deadline",
    12: "limit_reached",
}
ACCEPT_EXITS = {
    2: "refused",
    3: "start_refused",
    4: "session",
    5: "hash_after",
    8: "error_exit",
    9: "hysys_left",
    11: "wall_deadline",
    13: "not_accepted",
    14: "not_searchable",
}
RUN_SEARCH_EXITS = {
    2: "inputs_refused",
    3: "blank_rows",
    4: "run_folder",
    5: "error_exit",
    6: "wall_deadline",
    7: "base_refused",
    8: "too_many_uncosted",
    9: "f1_f2_failed",
    10: "a4_stop",
    11: "not_of_record",
}
PLAIN_BASE_EXITS = {2: "refused", 7: "base_refused"}
SETTINGS_EXITS = {2: "workbook_refused", 3: "blank_rows", 4: "run_folder"}
EXIT_NAMES = {
    "checks": SETTINGS_EXITS,
    "fork": SPEC_LOOP_EXITS,
    "d0": SPEC_LOOP_EXITS,
    "loop": SPEC_LOOP_EXITS,
    "accept": ACCEPT_EXITS,
    "export": PLAIN_BASE_EXITS,
    "dry_run": PLAIN_BASE_EXITS,
    "search": RUN_SEARCH_EXITS,
}
CHILD_MODULE = {
    "checks": "sketch2sim/optim/settings/__main__.py",
    "fork": "sketch2sim/optim/spec_loop/__main__.py",
    "basis": "sketch2sim/optim/agents/basis_agent.py",
    "d0": "sketch2sim/optim/spec_loop/__main__.py",
    "loop": "sketch2sim/optim/spec_loop/__main__.py",
    "accept": "sketch2sim/optim/acceptance.py",
    "reviewer": "sketch2sim/optim/agents/reviewer.py",
    "export": "sketch2sim/optim/plain_base.py",
    "dry_run": "sketch2sim/optim/plain_base.py",
    "search": "sketch2sim/optim/run_search.py",
    "audit": "tools/paper/audit_no_cs4.py",
    "audit_open_book": "tools/paper/audit_open_book.py",
}

# ANSWERS_FORMAT.md
SPEC_QUANTITIES = (
    "temperature",
    "pressure",
    "pressure_drop",
    "flow",
    "composition",
    "purity",
    "stage_count",
    "feed_stage",
    "condenser_type",
    "property_package",
    "component_name",
)
COMPARISON_QUANTITIES = ("duty", "power", "reflux", "boil_up", "other")
UNITS = {
    "flow": ("kmol/h", "kg/h", "t/h"),
    "temperature": ("C",),
    "pressure": ("kPa", "bar", "MPa"),
    "pressure_drop": ("kPa", "bar", "MPa"),
    "composition": ("fraction",),
    "purity": ("fraction",),
    "stage_count": ("",),
    "feed_stage": ("",),
    "condenser_type": ("",),
    "property_package": ("",),
    "component_name": ("",),
}
BASES = ("mole", "mass")
PRESSURE_BASES = ("absolute", "gauge")
NOT_GIVEN = "not given"
AUDITED_CLASSES = ("comparison only", "production target")
TEXT_KEYS = ("provenance", "citation")
"""Keys of the sheet files whose texts never enter a prompt (STRUCTURE.md 4.1, point 4)."""
SEARCH_PHASE_ORIGINS = ("screening", "init", "backbone", "densify")
OBJECTIVES = ("capex_MUSD", "opex_MUSD_y", "co2e_kg_t")
MARKER_NAME = re.compile(r"HYSYS_IN_USE_([A-Za-z0-9][A-Za-z0-9_.-]*)\.md")
CASE_LABEL = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}")
RUN_ID = re.compile(r"\d{8}T\d{6}")


class Refused(ValueError):
    """The command is refused before any stage."""


class ChainError(RuntimeError):
    """An error of the chain itself."""


def utc() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def new_run_id() -> str:
    """A run id: a UTC time stamp and a short random suffix."""
    return dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + secrets.token_hex(3)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(Path(path).read_bytes())


def write_text(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8", newline="\n")


def write_json(path: Path, data: Any) -> None:
    write_text(path, json.dumps(data, indent=2, ensure_ascii=False, default=str) + "\n")


def append_jsonl(path: Path, data: Mapping[str, Any]) -> None:
    with open(path, "a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(dict(data), ensure_ascii=False, default=str) + "\n")


# --------------------------------------------------------------------------- hooks


@dataclass
class Hooks:
    """What a stand-in test hands the chain (``main(argv, hooks=...)``).

    ``child_command(child, argv)`` turns the real command line of a child (a stage name,
    or "reviewer" or "audit_open_book") into the stand-in's; ``table`` is the process
    table of the census; ``stage_caps_s`` overrides a stage's deadline in seconds;
    ``grace_s`` the grace of a child with its own deadline; ``after_child(child)`` runs
    after a child ended and before the second census; ``structure_md`` replaces the page
    that holds the bench list and ``freeze_md`` the freeze page of a test's check.
    """

    child_command: Callable[[str, list[str]], list[str]]
    table: Any
    stage_caps_s: Mapping[str, float] = field(default_factory=dict)
    grace_s: float = 1.0
    after_child: Callable[[str], None] = lambda child: None
    git: Callable[[Sequence[str]], str] | None = None
    structure_md: Path | None = None
    freeze_md: Path | None = None


# --------------------------------------------------------------------------- the machine


def git(args: Sequence[str], hooks: Hooks | None = None) -> str:
    if hooks is not None and hooks.git is not None:
        return hooks.git(args)
    try:
        done = subprocess.run(["git", *args], cwd=REPO, capture_output=True, timeout=60, check=False)
    except (OSError, subprocess.SubprocessError) as error:
        return f"git {' '.join(args)} failed: {error}"
    out = done.stdout.decode("utf-8", "replace").strip()
    if done.returncode != 0:
        return f"git {' '.join(args)} exit {done.returncode}: {done.stderr.decode('utf-8', 'replace').strip()}"
    return out


def hysys_build(skip: bool) -> str:
    """The file version of AspenHysys.exe, read without starting it (best effort)."""
    if skip:
        return "not read (stand-in run)"
    drive = Path(os.environ.get("SystemDrive", "C:") + "/")
    found = sorted((drive / HYSYS_EXE_GLOB[0]).glob(HYSYS_EXE_GLOB[1]))
    if not found:
        return "not found"
    try:
        import win32api  # noqa: PLC0415 - Windows only

        info = win32api.GetFileVersionInfo(str(found[-1]), "\\")
        ms, ls = info["FileVersionMS"], info["FileVersionLS"]
        return f"{found[-1].name} {ms >> 16}.{ms & 0xFFFF}.{ls >> 16}.{ls & 0xFFFF}"
    except Exception as error:  # noqa: BLE001 - recorded, never fatal
        return f"{found[-1].name}: version not read ({type(error).__name__})"


def bench_paths(page: Path) -> list[Path]:
    """The paths of the first table of the bench list (STRUCTURE.md, section 10): every
    path in back quotes in its first column. The chain reads the page, never a bench file."""
    try:
        text = Path(page).read_text(encoding="utf-8")
    except OSError:
        raise Refused(f"the bench list cannot be read: {page} is missing") from None
    heading = BENCH_HEADING.search(text)
    if heading is None:
        raise Refused(f"the bench list cannot be read: {page} has no section 10 on the bench")
    rows, started = [], False
    for line in text[heading.end():].splitlines():
        if line.startswith("|"):
            started = True
            rows.append(line)
        elif started:
            break
    found: list[Path] = []
    for row in rows[2:]:  # the header and its rule
        first = row.split("|")[1] if row.count("|") >= 2 else ""
        for token in re.findall(r"`([^`]+)`", first):
            if "/" in token:
                found.append((REPO / token.strip().rstrip("/")).resolve())
    if not found:
        raise Refused(f"the bench list cannot be read: no path in the first table of {page}")
    return found


# --------------------------------------------------------------------------- the checks


def _load_json(path: Path) -> Any:
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise Refused(f"{path} is not a readable JSON file ({type(error).__name__})") from None


def _strings(data: Any) -> Iterable[str]:
    if isinstance(data, str):
        yield data
    elif isinstance(data, Mapping):
        for value in data.values():
            yield from _strings(value)
    elif isinstance(data, (list, tuple)):
        for value in data:
            yield from _strings(value)


def input_files(args: argparse.Namespace) -> dict[str, Path]:
    """Every user-sheet file and the drawing, by the flag that names it."""
    files = {
        "image": args.image,
        "workbook": args.workbook,
        "answers": args.answers,
        "source sheet": args.source_sheet,
    }
    if args.reactions is not None:
        files["reactions"] = args.reactions
    return files


def freeze_check(args: argparse.Namespace, hooks: Hooks | None) -> tuple[bool, list[str]]:
    """The lines of freeze_check.txt and whether every check passed."""
    lines: list[str] = [
        f"freeze check, kind {args.kind}, {utc()}",
        f"commit: {git(['rev-parse', 'HEAD'], hooks)}",
        "git status --porcelain:",
        *(("  " + line) for line in (git(["status", "--porcelain"], hooks).splitlines() or ["(clean)"])),
        f"machine: {platform.node()}",
        f"HYSYS build: {hysys_build(args.fake or hooks is not None)}",
    ]
    hashes = {name: sha256_file(path) for name, path in input_files(args).items()}
    ok = True
    if args.kind == "test":
        page = hooks.freeze_md if hooks is not None and hooks.freeze_md is not None else REPO / FREEZE_MD
        text = Path(page).read_text(encoding="utf-8")
        tag = git(["rev-parse", "-q", "--verify", f"refs/tags/{FREEZE_TAG}"], hooks)
        if re.fullmatch(r"[0-9a-f]{40}", tag or ""):
            at_tag = git(["show", f"{FREEZE_TAG}:{FREEZE_MD.as_posix()}"], hooks)
            same = at_tag.strip() == text.strip()
            lines.append(f"FREEZE.md equal to its copy at the tag {FREEZE_TAG}: {'yes' if same else 'NO'}")
            ok &= same
        else:
            lines.append(f"FREEZE.md: the tag {FREEZE_TAG} does not exist; compared with the working copy")
        match = DEV_TABLE_HEADING.search(text)
        if match is None:
            lines.append("FREEZE.md has no heading 'Development cases': FAILED")
            return False, lines
        region = text[: match.start()].lower()
        for name, digest in hashes.items():
            rows = [i + 1 for i, row in enumerate(region.splitlines()) if digest in row]
            ok &= bool(rows)
            where = f"in FREEZE.md above 'Development cases', line {', '.join(map(str, rows))}" if rows else "NOT FOUND"
            lines.append(f"{name}: sha256 {digest}: {where}")
    else:
        # the case's own records: the JSON files beside its source sheet, other than the
        # sheet files; the drawing must be one they hash, and drawing.json's source sheet
        # must be this one
        folder = args.source_sheet.parent
        sheets = {path.resolve() for path in input_files(args).values()}
        records = sorted(p for p in folder.glob("*.json") if p.resolve() not in sheets)
        holders = []
        for record_path in records:
            try:
                record = json.loads(record_path.read_text(encoding="utf-8"))
            except (OSError, UnicodeDecodeError, json.JSONDecodeError):
                continue
            if hashes["image"] in set(_strings(record)):
                holders.append(record_path.name)
            if record_path.name == "drawing.json" and isinstance(record, Mapping):
                recorded = (record.get("source_sheet") or {}).get("sha256")
                same = recorded == hashes["source sheet"]
                ok &= same
                lines.append(f"source sheet: equal to drawing.json's: {'yes' if same else 'NO'}")
        ok &= bool(holders)
        for name, digest in hashes.items():
            if name == "image":
                where = f"in {', '.join(holders)}" if holders else "NOT FOUND in a record beside the source sheet"
            else:
                where = "development input"
            lines.append(f"{name}: sha256 {digest}: {where}")
    lines.append(f"result: {'pass' if ok else 'FAILED'}")
    return ok, lines


def _rule_exists(rule: str) -> bool:
    """A DEFAULT rule exists in the code: its name appears in a file under sketch2sim/
    (a defaults.csv row by its id)."""
    rule = str(rule).strip()
    if not rule:
        return False
    needle = rule.split("row", 1)[1].strip() if rule.startswith("defaults.csv row") else rule
    for path in (REPO / "sketch2sim").rglob("*"):
        if path.suffix not in (".py", ".csv") or not path.is_file():
            continue
        try:
            if needle in path.read_text(encoding="utf-8", errors="replace"):
                return True
        except OSError:
            continue
    return False


def iter_entries(sheet: Mapping[str, Any]) -> Iterable[tuple[str, Any]]:
    if sheet.get("property_package") not in (None, NOT_GIVEN):
        yield "property_package", sheet["property_package"]
    for i, entry in enumerate(sheet.get("components") or ()):
        yield f"components[{i}]", entry
    product = sheet.get("product")
    if isinstance(product, Mapping) and "purity" in product:
        yield "product.purity", product["purity"]
    for i, entry in enumerate(sheet.get("values") or ()):
        yield f"values[{i}]", entry
    for i, col in enumerate(sheet.get("columns") or ()):
        if isinstance(col, Mapping):
            for key in ("stages", "feed_stage", "condenser_type"):
                if col.get(key) not in (None, NOT_GIVEN):
                    yield f"columns[{i}].{key}", col[key]
    for i, item in enumerate(sheet.get("answers_to_questions") or ()):
        if isinstance(item, Mapping) and item.get("answer") not in (None, NOT_GIVEN):
            yield f"answers_to_questions[{i}]", item["answer"]


def answer_problems(sheet: Any, source: Any, source_sha256: str, case: str) -> list[str]:
    """Checks 1 to 6 and 8 of ANSWERS_FORMAT.md; check 7 is the workbook's own command. The
    package may be the literal "not given" (USER_SHEET.md, section 3)."""
    problems: list[str] = []
    if not isinstance(sheet, Mapping) or not isinstance(source, Mapping):
        return ["the answer sheet or the source sheet is not a JSON object"]
    if sheet.get("format") != "s2s-answers-1":
        problems.append("format: the answer sheet is not s2s-answers-1")
    if source.get("format") != "s2s-source-1":
        problems.append("format: the source sheet is not s2s-source-1")
    if not (sheet.get("case") == source.get("case") == case):
        problems.append("the case labels of --case, the answer sheet and the source sheet differ")
    if sheet.get("source_sheet_sha256") != source_sha256:
        problems.append("check 1: source_sheet_sha256 is not the SHA-256 of the source sheet")
    if "property_package" not in sheet:
        problems.append("format: property_package is missing (an entry or \"not given\")")
    lines = {
        line.get("id"): line
        for line in source.get("values") or ()
        if isinstance(line, Mapping)
    }
    audited = [line for line in lines.values() if line.get("class") in AUDITED_CLASSES]
    for where, entry in iter_entries(sheet):
        if not isinstance(entry, Mapping):
            problems.append(f"{where}: not an entry")
            continue
        quantity = entry.get("quantity")
        label = f"{where} ({entry.get('id')})"
        if quantity in COMPARISON_QUANTITIES:
            problems.append(f"check 3: {label}: a quantity that is comparison only")
            continue
        if quantity not in SPEC_QUANTITIES:
            problems.append(f"check 6: {label}: not a quantity class")
            continue
        if entry.get("unit") not in UNITS[quantity]:
            problems.append(f"check 6: {label}: a unit outside the list")
        if quantity in ("composition", "purity") and entry.get("basis") not in BASES:
            problems.append(f"check 6: {label}: a basis outside the list")
        if quantity == "pressure" and entry.get("pressure_basis") not in PRESSURE_BASES:
            problems.append(f"check 6: {label}: a pressure basis outside the list")
        location = entry.get("location") if isinstance(entry.get("location"), Mapping) else {}
        if quantity in ("flow", "composition") and not (
            location.get("kind") == "stream" and location.get("role") == "feed"
        ):
            problems.append(f"check 3: {label}: a {quantity} that is not a feed's")
        for line in audited:
            if line.get("place") == location and line.get("quantity") == quantity and line.get("value") == entry.get("value"):
                problems.append(f"check 3: {label}: repeats a line classed {line.get('class')} ({line.get('id')})")
        source_kind = entry.get("source")
        if source_kind == "DEFAULT":
            if entry.get("value") is not None:
                problems.append(f"check 5: {label}: a DEFAULT row carries a value")
            if not _rule_exists(entry.get("rule", "")):
                problems.append(f"check 5: {label}: its rule is not in the code")
            continue
        if source_kind not in ("drawing", "answer"):
            problems.append(f"{label}: source is not drawing, answer or DEFAULT")
            continue
        ref = entry.get("source_ref")
        line = lines.get(ref)
        check = "check 2" if source_kind == "drawing" else "check 4"
        if line is None:
            problems.append(f"{check}: {label}: source_ref names no line")
            continue
        if line.get("class") != "specification":
            problems.append(f"check 3: {label}: line {ref} is classed {line.get('class')}")
            continue
        if source_kind == "drawing" and line.get("reading") == "user":
            problems.append(f"check 2: {label}: line {ref} is the user's reading, not printed")
        for key in ("quantity", "value", "unit", "basis", "pressure_basis"):
            if entry.get(key) != line.get(key):
                problems.append(f"{check}: {label}: {key} differs from line {ref}")
        if location != line.get("place"):
            problems.append(f"{check}: {label}: the location differs from line {ref}")
    return problems


# --------------------------------------------------------------------------- the children


@dataclass
class ChildResult:
    child: str
    exit_code: int | None
    started: str
    ended: str
    deadline_s: float
    timed_out: bool = False
    stdout_tail: str = ""
    stderr_tail: str = ""
    command: list[str] = field(default_factory=list)
    killed_tree: dict[str, Any] | None = None


def end_child_tree(child: subprocess.Popen) -> dict[str, Any]:
    """End the child's process tree by its own process id (held open by this Popen, so
    the id is still the child's); HYSYS, started through COM, is not in that tree."""
    record: dict[str, Any] = {"pid": child.pid}
    if os.name == "nt":
        try:
            done = subprocess.run(
                ["taskkill", "/T", "/F", "/PID", str(child.pid)],
                capture_output=True,
                timeout=60,
                check=False,
            )
            record["taskkill_exit"] = done.returncode
        except (OSError, subprocess.SubprocessError) as error:
            record["taskkill_error"] = type(error).__name__
    try:
        child.kill()
    except OSError:
        pass
    return record


def run_child(name: str, command: list[str], *, folder: Path, deadline_s: float, env: Mapping[str, str]) -> ChildResult:
    out_path, err_path = folder / f"stage_{name}.out.txt", folder / f"stage_{name}.err.txt"
    started = utc()
    with open(out_path, "wb") as out, open(err_path, "wb") as err:
        try:
            child = subprocess.Popen(command, cwd=REPO, stdout=out, stderr=err, env=dict(env))
        except OSError as error:
            raise ChainError(f"the child {name} could not start: {type(error).__name__}") from None
        timed_out, killed = False, None
        try:
            code = child.wait(timeout=max(deadline_s, 0.001))
        except subprocess.TimeoutExpired:
            timed_out = True
            killed = end_child_tree(child)
            try:
                code = child.wait(timeout=60)
            except subprocess.TimeoutExpired:
                code = None
    return ChildResult(
        child=name,
        exit_code=code,
        started=started,
        ended=utc(),
        deadline_s=deadline_s,
        timed_out=timed_out,
        stdout_tail=_tail(out_path),
        stderr_tail=_tail(err_path),
        command=command,
        killed_tree=killed,
    )


def _tail(path: Path, limit: int = 20000) -> str:
    try:
        data = path.read_bytes()
    except OSError:
        return ""
    return data[-limit:].decode("utf-8", "replace")


_TRACE_FRAME = re.compile(r'File "([^"]+)", line (\d+)')
_TRACE_LAST = re.compile(r"^([A-Za-z_][A-Za-z0-9_.]*(?:Error|Exception|Stop|Refused|Exit|Timeout|Warning)[A-Za-z0-9_]*)\b")


def error_class_and_code(stage: str, result: ChildResult, folder: Path) -> tuple[str, str]:
    """The error class and the code location (``file:line``, repository-relative) of a
    stopped stage: the last Python traceback of the child's error output or of its log,
    else the name of its exit code and its command's module."""
    texts = [result.stderr_tail]
    log = folder / "spec_loop_log.jsonl"
    if stage in ("fork", "d0", "loop") and log.is_file():
        texts.append(_tail(log, 200000))
    frame, klass = None, None
    for raw in texts:
        # a traceback logged inside JSON has its quotes and backslashes escaped
        text = raw.replace("\\\\", "\x00").replace('\\"', '"').replace("\x00", "\\")
        frames = _TRACE_FRAME.findall(text)
        if frames:
            frame = frames[-1]
        for line in reversed(text.splitlines()):
            match = _TRACE_LAST.match(line.strip())
            if match:
                klass = match.group(1).rsplit(".", 1)[-1]
                break
        if frame:
            break
    if result.timed_out:
        klass = "deadline"
    elif klass is None:
        klass = EXIT_NAMES.get(stage, {}).get(result.exit_code, "exit_unknown")
    code = CHILD_MODULE.get(result.child, "tools/sprint/run_case.py")
    if frame is not None:
        path, line = frame
        try:
            rel = Path(path).resolve().relative_to(REPO).as_posix()
        except (ValueError, OSError):
            rel = Path(path).name
        code = f"{rel}:{line}"
    return klass, code


def public_record(stage: str, klass: str, location: str) -> dict[str, Any]:
    """stop_record_public.json: the stage, the error class, the code file and its line (a
    string of digits, or null): no message text and no JSON number."""
    match = re.fullmatch(r"(.+):(\d+)", location)
    code_file, line = (match.group(1), match.group(2)) if match else (location, None)
    return {"stage": stage, "error_class": klass, "code_file": code_file, "line": line}


# --------------------------------------------------------------------------- the audit


def _number_forms(value: float, unit: str) -> set[str]:
    """Text forms of a printed number, and of the same quantity in a unit of its family."""
    values = {float(value)}
    families = {
        "t/h": [1000.0],
        "kg/h": [0.001],
        "MW": [1000.0, 1e6],
        "kW": [0.001, 1000.0],
        "W": [0.001, 1e-6],
    }
    for factor in families.get(unit, []):
        values.add(float(value) * factor)
    forms: set[str] = set()
    for number in values:
        if not math.isfinite(number):
            continue
        text = f"{number:.10f}".rstrip("0").rstrip(".")
        forms.add(text)
        if number == int(number) and abs(number) >= 1000:
            forms.add(f"{int(number):,}")
    return forms


def _pattern(form: str) -> re.Pattern[str]:
    """The number as a whole token: no digit, and no dot or comma that belongs to a
    longer number, on either side ("2718," and "(2718)" match; "12718", "2718.5" and
    "2,718.5" do not); trailing zeros of a decimal are allowed."""
    escaped = re.escape(form)
    head = r"(?<![\d.])(?<!\d,)"
    tail = r"(?!\d|[.,]\d)"
    if "." in form:
        return re.compile(rf"{head}{escaped}0*{tail}")
    return re.compile(rf"{head}{escaped}(?:\.0+)?{tail}")


def sheet_texts(files: Mapping[str, Path]) -> list[tuple[str, str]]:
    """``(file:key, text)`` for every provenance text and citation of the JSON sheet files."""
    found: list[tuple[str, str]] = []

    def walk(data: Any, where: str, name: str) -> None:
        if isinstance(data, Mapping):
            for key, value in data.items():
                here = f"{where}.{key}" if where else str(key)
                if key in TEXT_KEYS and isinstance(value, str) and len(value.strip()) >= 6:
                    found.append((f"{name}:{here}", value))
                walk(value, here, name)
        elif isinstance(data, (list, tuple)):
            for i, value in enumerate(data):
                walk(value, f"{where}[{i}]", name)

    for label, path in files.items():
        if path is None or Path(path).suffix.lower() != ".json":
            continue
        try:
            data = json.loads(Path(path).read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            continue
        walk(data, "", label)
    return found


def _decoded(path: Path) -> str:
    """A searched file as text: a JSON lines file by the strings it holds, decoded."""
    text = path.read_text(encoding="utf-8", errors="replace")
    if path.suffix != ".jsonl":
        return text
    parts = []
    for raw in text.splitlines():
        try:
            parts.extend(_strings(json.loads(raw)))
        except ValueError:
            parts.append(raw)
    return "\n".join(parts)


def prompt_audit(source: Mapping[str, Any], folder: Path, sheet_files: Mapping[str, Path]) -> list[str]:
    files = sorted(p for p in folder.rglob("llm_calls.jsonl") if p.is_file())
    files += sorted(p for p in (folder / "fork" / "outputs").glob("*.py") if p.is_file())
    targets = [
        line
        for line in source.get("values") or ()
        if isinstance(line, Mapping) and line.get("class") in AUDITED_CLASSES
    ]
    texts_out = sheet_texts(sheet_files)
    lines = [
        "prompt audit (FREEZE.md rule 18; STRUCTURE.md 4.1, point 4): every logged prompt and the fork's script,",
        "searched for each value of the source sheet classed comparison only or production target, and for each",
        "provenance text and citation of the sheet files. A hit is named by the line's id, or by the file and key,",
        "never by its value. A number hit is a match of the number's text; it may be another quantity with the same number.",
        f"written: {utc()}",
        f"files searched: {len(files)}",
    ]
    for path in files:
        lines.append(f"  {path.relative_to(folder).as_posix()} sha256 {sha256_file(path)}")
    lines.append(f"lines searched: {', '.join(str(t.get('id')) for t in targets) or '(none)'}")
    lines.append(f"texts searched: {', '.join(name for name, _ in texts_out) or '(none)'}")
    raw = {path: path.read_text(encoding="utf-8", errors="replace") for path in files}
    decoded = {path: _decoded(path) for path in files}
    hits: list[str] = []
    for target in targets:
        value = target.get("value")
        numbers = list(value.values()) if isinstance(value, Mapping) else [value]
        patterns = []
        for number in numbers:
            if isinstance(number, (int, float)) and not isinstance(number, bool):
                patterns += [_pattern(form) for form in sorted(_number_forms(number, str(target.get("unit", ""))))]
        for path, text in raw.items():
            count = sum(len(p.findall(text)) for p in patterns)
            if count:
                hits.append(f"  {target.get('id')}: {path.relative_to(folder).as_posix()}: {count}")
    for name, text in texts_out:
        for path, content in decoded.items():
            count = content.count(text)
            if count:
                hits.append(f"  {name}: {path.relative_to(folder).as_posix()}: {count}")
    lines.append(f"hits: {len(hits)}")
    lines += hits
    lines.append(f"result: {'no hit' if not hits else 'HITS, listed above'}")
    return lines


# --------------------------------------------------------------------------- the level


def _norm(text: Any) -> str:
    return re.sub(r"[^0-9a-z]+", "", str(text).lower())


def _jsonl(path: Path) -> list[dict[str, Any]]:
    rows = []
    try:
        for raw in path.read_text(encoding="utf-8").splitlines():
            try:
                item = json.loads(raw)
            except ValueError:
                continue
            if isinstance(item, dict):
                rows.append(item)
    except OSError:
        pass
    return rows


def _json(path: Path) -> Any:
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def newest(folder: Path, name: str) -> Path | None:
    """The file ``name`` in the run-id folder with the greatest run id under ``folder``."""
    ids = sorted((p for p in folder.glob("*") if p.is_dir() and RUN_ID.match(p.name)), key=lambda p: p.name)
    for run in reversed(ids):
        if (run / name).is_file():
            return run / name
    return None


def level_record(folder: Path, codes: Mapping[str, int | None], checks_ok: bool) -> dict[str, Any]:
    """The highest level of RULES.md section 2.1 that the evidence files show."""
    evidence: dict[str, Any] = {}

    def done(level: str | None) -> dict[str, Any]:
        return {"format": "c-r-level-1", "level": level, "evidence": evidence, "written": utc()}

    # L0: the complete command with matching hashes, stopped at a named stage or further
    evidence["L0"] = {"checks": checks_ok, "command": (folder / "run_case_command.json").is_file()}
    if not (checks_ok and evidence["L0"]["command"]):
        return done(None)
    # L1: the fork built the case; D0 completed it with the basis block's components and
    # package, as read back from HYSYS
    builds = [p.name for p in (folder / "fork" / "outputs").glob("*.hsc") if "_attempt" not in p.stem]
    block_path = newest(folder / "basis", "basis_block.json")
    record_path = newest(folder / "d0", "d0_record.json")
    block = _json(block_path) if block_path else None
    record = _json(record_path) if record_path else None
    read_back = False
    if isinstance(block, Mapping) and isinstance(record, Mapping):
        basis = record.get("basis_change") or {}
        after = {_norm(name) for name in basis.get("components_after") or ()}
        want = {_norm(name) for name in block.get("required") or ()}
        package, wanted = _norm(basis.get("package_after")), _norm(block.get("package"))
        read_back = bool(want) and after == want and bool(package) and (package == wanted or package.startswith(wanted))
    evidence["L1"] = {
        "fork_hsc": builds,
        "basis_block": block_path.relative_to(folder).as_posix() if block_path else None,
        "d0_record": record_path.relative_to(folder).as_posix() if record_path else None,
        "d0_read_back_matches_the_basis_block": read_back,
        "exit": {stage: codes.get(stage) for stage in ("fork", "basis", "d0")},
    }
    if not (builds and read_back and all(codes.get(s) == 0 for s in ("fork", "basis", "d0"))):
        return done("L0")
    # L2: accepted and searchable, and the folder check accepts base/
    acceptance_path = newest(folder / "accept", "acceptance.json")
    acceptance = _json(acceptance_path) if acceptance_path else None
    accepted = isinstance(acceptance, Mapping) and acceptance.get("accepted") is True
    searchable = isinstance(acceptance, Mapping) and acceptance.get("searchable") is True
    evidence["L2"] = {
        "acceptance": acceptance_path.relative_to(folder).as_posix() if acceptance_path else None,
        "accepted": accepted,
        "searchable": searchable,
        "base": (folder / "base" / "plain_base.json").is_file(),
        "exit": {stage: codes.get(stage) for stage in ("loop", "accept", "export", "dry_run")},
    }
    if not (accepted and searchable and evidence["L2"]["base"] and codes.get("dry_run") == 0):
        return done("L1")
    # L3 and L4: the search in search/<run_id>/
    reached = "L2"
    for path in sorted((folder / "search").glob("*/search/*/paper_summary.json")):
        search_dir = path.parent
        summary = _json(path)
        if not isinstance(summary, Mapping):
            continue
        lines = _jsonl(search_dir / "paper_ledger.jsonl")
        origins = {line.get("origin") for line in lines}
        phases = all(origin in origins for origin in SEARCH_PHASE_ORIGINS)
        full = sum(1 for line in lines if line.get("converged") and all(line.get(k) is not None for k in OBJECTIVES))
        ended = summary.get("exit") in (0, 6) or summary.get("stop_rule") is not None
        a3 = _json(search_dir / "a3_tradeoff.json")
        a3_source = a3.get("source") if isinstance(a3, Mapping) else None
        front = summary.get("front") or {}
        f2 = (search_dir / "pareto_front.json").is_file()
        evidence["L3"] = {
            "search": search_dir.relative_to(folder).as_posix(),
            "phases_with_rows": sorted(o for o in origins if o in SEARCH_PHASE_ORIGINS),
            "converged_rows_with_three_objectives": full,
            "stop_rule": summary.get("stop_rule"),
            "exit": summary.get("exit"),
        }
        evidence["L4"] = {
            "front_verification": front.get("verification"),
            "verified_points": front.get("verified_points"),
            "pareto_front.json": f2,
            "a3_source": a3_source,
        }
        if phases and full >= 10 and ended:
            reached = "L3"
            if front.get("verification") == "verified_front" and f2 and a3_source in ("llm", "fallback"):
                reached = "L4"
    return done(reached)


# --------------------------------------------------------------------------- the chain


def parse(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="python tools/sprint/run_case.py",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--kind", choices=KINDS, required=True)
    parser.add_argument("--case", required=True)
    parser.add_argument("--image", type=Path, required=True)
    parser.add_argument("--workbook", type=Path, required=True)
    parser.add_argument("--answers", type=Path, required=True)
    parser.add_argument("--source-sheet", type=Path, required=True)
    parser.add_argument("--reactions", type=Path, default=None)
    parser.add_argument("--run-folder", type=Path, required=True)
    parser.add_argument("--marker", type=Path, required=True)
    parser.add_argument("--deadline-min", type=float, required=True)
    parser.add_argument("--agents", choices=("off", "on"), default="off")
    parser.add_argument("--live-llm", action="store_true")
    parser.add_argument("--fork-from", type=Path, default=None)
    parser.add_argument("--remark", default=None)
    parser.add_argument("--free-rounds", choices=("on", "off"), default=None)
    parser.add_argument("--drawing-to-builder", action="store_true")
    parser.add_argument("--web", action="store_true")
    parser.add_argument("--stop-after", choices=STOP_AFTER, default=None)
    parser.add_argument("--solve-budget", type=int, default=None)
    parser.add_argument("--morris-r", type=int, default=None)
    parser.add_argument("--backbone-evals", type=int, default=None)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--variables", type=Path, default=None)
    parser.add_argument("--fake", action="store_true")
    return parser.parse_args(argv)


def check_arguments(args: argparse.Namespace, hooks: Hooks | None) -> None:
    if args.fake and hooks is None:
        raise Refused("--fake runs only under the stand-in tests, which hand the chain its stand-ins")
    if not CASE_LABEL.fullmatch(args.case):
        raise Refused("--case is not a label (letters, digits, '.', '_', '-')")
    if not MARKER_NAME.fullmatch(args.marker.name):
        raise Refused("--marker is not named HYSYS_IN_USE_<stream>.md")
    if not (math.isfinite(args.deadline_min) and args.deadline_min > RESERVE_MIN):
        raise Refused(f"--deadline-min must be a number above the audit's reserve of {RESERVE_MIN:g}")
    args.book = "open" if (args.web or args.drawing_to_builder) else "closed"
    if args.kind == "test":
        if args.stop_after not in (None, *TEST_STOP_AFTER):
            raise Refused(f"with --kind test, --stop-after may only be one of {', '.join(TEST_STOP_AFTER)}")
        for flag, value in (
            ("--variables", args.variables),
            ("--fork-from", args.fork_from),
            ("--fake", args.fake or None),
            ("--web", args.web or None),
            ("--drawing-to-builder", args.drawing_to_builder or None),
        ):
            if value is not None:
                raise Refused(f"{flag} is for a development case only")
    for name in ("image", "workbook", "answers", "source_sheet", "reactions", "variables"):
        path = getattr(args, name)
        if path is None:
            continue
        path = path.resolve()
        setattr(args, name, path)
        if not path.is_file():
            raise Refused(f"--{name.replace('_', '-')} is not a file")
    if args.reactions is not None:
        reactions = _load_json(args.reactions)
        if not isinstance(reactions, Mapping) or reactions.get("format") != "s2s-reactions-1":
            raise Refused("--reactions is not an s2s-reactions-1 file")
    args.marker = args.marker.resolve()
    args.run_folder = args.run_folder.resolve()
    if (args.run_folder / "run_case_command.json").exists():
        raise Refused("the run folder holds a chain already: give a new --run-folder")
    for path in input_files(args).values():
        if path.is_relative_to(args.run_folder):
            raise Refused("a file of the user sheet lies inside the run folder")
    if args.fork_from is not None:
        check_fork_from(args, hooks)


def check_fork_from(args: argparse.Namespace, hooks: Hooks | None) -> None:
    """--fork-from: a folder with its fork_input.json, of this drawing, under no path of the
    bench list."""
    source = args.fork_from.resolve()
    args.fork_from = source
    if not source.is_dir():
        raise Refused("--fork-from is not a folder")
    page = hooks.structure_md if hooks is not None and hooks.structure_md is not None else REPO / STRUCTURE_MD
    for bench in bench_paths(page):
        if source == bench or source.is_relative_to(bench):
            raise Refused("--fork-from lies under a path of the bench list (STRUCTURE.md, section 10)")
    if source == args.run_folder or source.is_relative_to(args.run_folder):
        raise Refused("--fork-from lies inside the run folder")
    fork_input = source / "fork_input.json"
    if not fork_input.is_file():
        raise Refused("--fork-from holds no fork_input.json")
    record = _load_json(fork_input)
    recorded = (record.get("image") or {}).get("sha256") if isinstance(record, Mapping) else None
    if recorded != sha256_file(args.image):
        raise Refused("--fork-from was built from another drawing: its image.sha256 differs from --image")
    args.fork_input_sha256 = sha256_file(fork_input)


def child_command(args: argparse.Namespace, child: str, deadline_min: float, search_run: Path | None = None) -> list[str]:
    """The real command line of a child (STRUCTURE.md 3.1, point 7)."""
    python = sys.executable
    folder = str(args.run_folder)
    live = ["--live-llm"] if args.live_llm else []
    reactions = ["--reactions", str(args.reactions)] if args.reactions is not None else []
    if child == "checks":
        return [python, "-m", "sketch2sim.optim.settings", "check", str(args.workbook)]
    if child in ("fork", "d0", "loop"):
        command = [
            python, "-m", "sketch2sim.optim.spec_loop",
            "--case", args.case,
            "--image", str(args.image),
            "--answers", str(args.answers),
            "--settings", str(args.workbook),
            "--run-folder", folder,
            "--marker", str(args.marker),
            "--deadline-min", f"{deadline_min:g}",
            "--stage", child,
        ]
        if child == "loop":
            command += [*reactions, "--agents", args.agents, *live]
            if args.free_rounds is not None:
                command += ["--free-rounds", args.free_rounds]
            if args.drawing_to_builder:
                command.append("--drawing-to-builder")
            if args.web:
                command.append("--web")
        return command
    if child == "basis":
        return [python, "-m", "sketch2sim.optim.agents.basis_agent", "--run-folder", folder, "--answers", str(args.answers), *reactions, *live]
    if child == "accept":
        return [
            python, "-m", "sketch2sim.optim.acceptance",
            "--run-folder", folder,
            "--answers", str(args.answers),
            "--marker", str(args.marker),
            "--deadline-min", f"{deadline_min:g}",
        ]
    if child == "reviewer":
        return [python, "-m", "sketch2sim.optim.agents.reviewer", "--run-folder", folder, *live]
    if child == "export":
        return [
            python, "-m", "sketch2sim.optim.plain_base", "export-chain",
            "--run-folder", folder,
            "--case", args.case,
            "--kind", args.kind,
            "--image", str(args.image),
            "--answers", str(args.answers),
            "--workbook", str(args.workbook),
            *reactions,
        ]
    if child == "dry_run":
        return [python, "-m", "sketch2sim.optim.plain_base", "check", str(args.run_folder / "base")]
    if child == "search":
        stream = MARKER_NAME.fullmatch(args.marker.name).group(1)
        command = [
            python, "-m", "sketch2sim.optim.run_search",
            "--base", str(args.run_folder / "base"),
            "--workbook", str(args.workbook),
            "--run-folder", str(search_run),
            "--arm", "engine",
            "--seed", str(args.seed),
            "--deadline-min", f"{deadline_min:g}",
            "--verify-front",
            "--marker", str(args.marker),
            "--stream", stream,
            "--agents", args.agents,
            *live,
        ]
        for flag, value in (
            ("--solve-budget", args.solve_budget),
            ("--morris-r", args.morris_r),
            ("--backbone-evals", args.backbone_evals),
            ("--variables", args.variables),
        ):
            if value is not None:
                command += [flag, str(value)]
        return command
    if child == "audit":
        return [python, str(REPO / AUDIT_TOOL), "--run-folder", folder]
    if child == "audit_open_book":
        return [python, str(REPO / AUDIT_OPEN_BOOK), "--run-folder", folder]
    raise ChainError(f"no command for the child {child}")


def planned_stages(args: argparse.Namespace) -> list[str]:
    """The stages after checks and before audit that this command runs."""
    if args.kind == "test":
        last = args.stop_after or "search"
    else:
        last = args.stop_after or DEVELOPMENT_END
    run = list(STAGES[1:-1])
    if not (last == "search"):
        run.remove("search")
    if last in run:
        run = run[: run.index(last) + 1]
    elif last == "checks":
        run = []
    return run


class Chain:
    def __init__(self, args: argparse.Namespace, hooks: Hooks | None):
        self.args, self.hooks = args, hooks
        self.folder: Path = args.run_folder
        self.start = time.monotonic()
        self.total_s = args.deadline_min * 60.0
        self.codes: dict[str, int | None] = {}
        self.table = hooks.table if hooks is not None else processes.WindowsProcessTable()
        self.env = {
            **os.environ,
            "S2S_HYSYS_KEEP_OPEN": "0",
            "PYTHONIOENCODING": "utf-8",
            "PYTHONPATH": str(REPO),
        }

    def log(self, event: str, record: Mapping[str, Any] | None = None) -> None:
        append_jsonl(self.folder / "run_case_log.jsonl", {"utc": utc(), "event": event, **dict(record or {})})

    def left_s(self) -> float:
        return self.total_s - (time.monotonic() - self.start)

    def stage_deadline_s(self, stage: str, cap_min: float | None = None) -> tuple[float, str]:
        cap_s = (STAGE_CAP_MIN[stage] if cap_min is None else cap_min) * 60.0
        stand_in = self.hooks is not None and stage in self.hooks.stage_caps_s
        if stand_in:
            cap_s = float(self.hooks.stage_caps_s[stage])
        room = self.left_s() - (0.0 if stage == "audit" else RESERVE_MIN * 60.0)
        if stand_in:
            room = max(room, cap_s)
        if cap_s <= room:
            return cap_s, f"the stage's own deadline ({cap_s / 60:g} min)"
        return room, f"what is left of --deadline-min after the reserve ({room / 60:.1f} min)"

    def census(self, when: str, stage: str) -> processes.Census:
        found = processes.census(self.table)
        self.log(
            "census",
            {
                "when": when,
                "stage": stage,
                "listed": sorted(found.listed),
                "running": sorted(found.running),
                "ended": sorted(found.ended),
                "unreadable": sorted(found.unreadable),
                "started": {str(k): v for k, v in found.started.items()},
                "error": found.error,
                "may_start": found.may_start,
            },
        )
        return found

    def markers(self) -> list[str]:
        folder = self.args.marker.parent
        return sorted(p.name for p in folder.glob("HYSYS_IN_USE_*.md")) if folder.is_dir() else []

    def status(self, stage: str, result: ChildResult | None, *, run_id: str | None = None, mode: str = "run", **extra: Any) -> None:
        line = {
            "stage": stage,
            "start": result.started if result else utc(),
            "end": result.ended if result else utc(),
            "exit_code": result.exit_code if result else extra.pop("exit_code", None),
            "deadline_s": round(result.deadline_s, 3) if result else extra.pop("deadline_s", 0.0),
            "timed_out": result.timed_out if result else False,
            "run_id": run_id,
            "mode": mode,
            **extra,
        }
        self.codes[stage] = line["exit_code"]
        append_jsonl(self.folder / "status.jsonl", line)

    def command(self, child: str, deadline_min: float, search_run: Path | None = None) -> list[str]:
        command = child_command(self.args, child, deadline_min, search_run)
        if str(self.args.source_sheet) in command:
            raise ChainError("the source sheet would be passed to a child")
        if self.hooks is not None:
            command = self.hooks.child_command(child, command)
        return command

    def child(self, child: str, deadline_s: float, own: bool, search_run: Path | None = None) -> ChildResult:
        outer = deadline_s + ((self.hooks.grace_s if self.hooks else GRACE_S) if own else 0.0)
        command = self.command(child, deadline_s / 60.0, search_run)
        result = run_child(child, command, folder=self.folder, deadline_s=outer, env=self.env)
        if self.hooks is not None:
            self.hooks.after_child(child)
        return result

    def run_ids(self, stage: str) -> set[str]:
        """The run-id folders under <stage>/ (only the stages that make them)."""
        root = self.folder / stage
        if stage not in RUN_ID_STAGES or not root.is_dir():
            return set()
        return {p.name for p in root.iterdir() if p.is_dir() and RUN_ID.match(p.name)}

    def run_stage(self, stage: str) -> tuple[int, dict[str, Any] | None]:
        """Run one stage; returns the chain's exit code (0 to go on) and a stop record."""
        if stage == "fork" and self.args.fork_from is not None:
            return self.copy_fork()
        deadline_s, rule = self.stage_deadline_s(stage)
        if deadline_s <= 0:
            self.status(stage, None, exit_code=None, deadline_s=0.0)
            return EXIT["stopped"], self.stop(stage, None, "deadline", "tools/sprint/run_case.py", "no time left before the stage")
        self.log("stage_deadline", {"stage": stage, "deadline_s": deadline_s, "rule": rule})
        before = None
        if stage in HYSYS_STAGES:
            if self.markers():
                self.status(stage, None, exit_code=None, deadline_s=deadline_s)
                return EXIT["hysys_start"], self.stop(stage, None, "marker_present", "tools/sprint/run_case.py", "a HYSYS marker is present")
            before = self.census("before", stage)
            if not before.may_start:
                self.status(stage, None, exit_code=None, deadline_s=deadline_s)
                klass = "census_failed" if before.error else "hysys_running"
                return EXIT["hysys_start"], self.stop(stage, None, klass, "sketch2sim/optim/hysys/processes.py", before.refusal())
        known = self.run_ids(stage)
        search_run = None
        if stage == "search":
            run_id = new_run_id()
            search_run = self.folder / "search" / run_id
            search_run.parent.mkdir(parents=True, exist_ok=True)
        result = self.child(stage, deadline_s, stage in OWN_DEADLINE, search_run)
        made = sorted(self.run_ids(stage) - known)
        run_id = search_run.name if search_run is not None else (made[-1] if made else None)
        extra: dict[str, Any] = {}
        if stage == "accept" and run_id is not None and (self.folder / "accept" / run_id / "acceptance.json").is_file():
            review_s, _ = self.stage_deadline_s("accept", REVIEWER_CAP_MIN)
            review = self.child("reviewer", max(review_s, 0.0), False)
            extra["reviewer_exit"] = review.exit_code
        self.status(stage, result, run_id=run_id, **extra)
        left_code = self.end_new_hysys(stage, before) if before is not None else None
        if result.timed_out or result.exit_code != 0:
            klass, location = error_class_and_code(stage, result, self.folder)
            code = EXIT["hysys_left"] if left_code else EXIT["stopped"]
            return code, self.stop(stage, result, klass, location, "")
        if stage == "fork":
            builds = [p for p in (self.folder / "fork" / "outputs").glob("*.hsc") if "_attempt" not in p.stem]
            if not builds:
                return EXIT["stopped"], self.stop(stage, result, "no_hsc", "tools/sprint/run_case.py", "the fork stage exited 0 without an .hsc")
        if left_code:
            return left_code, self.stop(stage, result, "hysys_left", "tools/sprint/run_case.py", "a new AspenHysys.exe could not be ended")
        return EXIT["done"], None

    def copy_fork(self) -> tuple[int, dict[str, Any] | None]:
        started = utc()
        target = self.folder / "fork"
        if target.exists():
            raise ChainError("the run folder holds a fork folder already")
        shutil.copytree(self.args.fork_from, target)
        same = sha256_file(target / "fork_input.json") == self.args.fork_input_sha256
        self.log("fork_copied", {"source": str(self.args.fork_from), "fork_input_sha256": self.args.fork_input_sha256, "copy_equal": same})
        result = ChildResult("fork", 0 if same else None, started, utc(), 0.0)
        self.status("fork", result, mode="copied", source=str(self.args.fork_from))
        if not same:
            return EXIT["stopped"], self.stop("fork", result, "copy_differs", "tools/sprint/run_case.py", "the copied fork_input.json differs")
        return EXIT["done"], None

    def end_new_hysys(self, stage: str, before: processes.Census) -> int | None:
        """End every AspenHysys.exe new in the second census (its stage's own), by its id
        and recorded start time; returns the hysys_left exit code when one could not be."""
        after = self.census("after", stage)
        if after.error is not None:
            self.log("census_after_failed", {"stage": stage, "error": after.error})
            return EXIT["hysys_left"]
        new = sorted((after.running | after.unreadable) - before.listed)
        failed = []
        for pid in new:
            started = after.started.get(pid)
            if started is None:
                self.log("not_ended", {"stage": stage, "pid": pid, "reason": "no start time: the identity cannot be checked"})
                failed.append(pid)
                continue
            ok = self.table.kill(pid, started)
            self.log("ended" if ok else "not_ended", {"stage": stage, "pid": pid, "started": started})
            if not ok:
                failed.append(pid)
        return EXIT["hysys_left"] if failed else None

    def stop(self, stage: str, result: ChildResult | None, klass: str, location: str, note: str) -> dict[str, Any]:
        public = public_record(stage, klass, location)
        full = {
            **public,
            "exit_code": result.exit_code if result else None,
            "timed_out": result.timed_out if result else False,
            "deadline_s": result.deadline_s if result else None,
            "started": result.started if result else None,
            "ended": result.ended if result else None,
            "command": result.command if result else None,
            "killed_tree": result.killed_tree if result else None,
            "note": note,
            "stdout_tail": result.stdout_tail if result else "",
            "stderr_tail": result.stderr_tail if result else "",
        }
        write_json(self.folder / "stop_record.json", full)
        write_json(self.folder / "stop_record_public.json", public)
        return full

    def audit(self) -> int | None:
        """Stage audit: the audit of STRUCTURE.md section 10 always, the open-book audit when the book is open."""
        deadline_s, rule = self.stage_deadline_s("audit")
        self.log("stage_deadline", {"stage": "audit", "deadline_s": deadline_s, "rule": rule})
        result = self.child("audit", max(deadline_s, 0.0), False)
        extra: dict[str, Any] = {}
        code = result.exit_code
        if self.args.book == "open":
            second = self.child("audit_open_book", max(self.stage_deadline_s("audit")[0], 0.0), False)
            extra["open_book_audit_exit"] = second.exit_code
            if second.exit_code != 0:
                code = second.exit_code if code == 0 else code
        self.status("audit", result, **extra)
        self.codes["audit"] = code
        return code


def command_record(args: argparse.Namespace, argv: Sequence[str] | None, hooks: Hooks | None) -> dict[str, Any]:
    inputs = {name: {"path": str(path), "sha256": sha256_file(path)} for name, path in input_files(args).items()}
    if args.fork_from is not None:
        inputs["fork_from"] = {"path": str(args.fork_from), "sha256": args.fork_input_sha256, "file": "fork_input.json"}
    package = sys.modules.get("sketch2sim")
    return {
        "argv": list(argv if argv is not None else sys.argv[1:]),
        "kind": args.kind,
        "case": args.case,
        "book": args.book,
        "remark": args.remark,
        "fork_from": str(args.fork_from) if args.fork_from is not None else None,
        "agents": args.agents,
        "live_llm": bool(args.live_llm),
        "free_rounds": args.free_rounds,
        "drawing_to_builder": bool(args.drawing_to_builder),
        "web": bool(args.web),
        "inputs": inputs,
        "commit": git(["rev-parse", "HEAD"], hooks),
        "git_status": git(["status", "--porcelain"], hooks),
        "machine": platform.node(),
        "python": sys.executable,
        "sketch2sim_file": getattr(package, "__file__", None),
        "started": utc(),
        "deadline_min": args.deadline_min,
        "stop_after": args.stop_after,
        "stages": ["checks", *planned_stages(args), "audit"],
        "fake": bool(args.fake),
    }


def main(argv: Sequence[str] | None = None, *, hooks: Hooks | None = None) -> int:
    args = parse(argv)
    try:
        check_arguments(args, hooks)
    except Refused as error:
        print(f"refused: {error}", file=sys.stderr)
        return EXIT["refused"]
    folder = args.run_folder
    folder.mkdir(parents=True, exist_ok=True)
    chain = Chain(args, hooks)
    write_json(folder / "run_case_command.json", command_record(args, argv, hooks))
    code = EXIT["done"]
    checks_ok = False
    source: Mapping[str, Any] = {}
    try:
        frozen_ok, freeze_lines = freeze_check(args, hooks)
        write_text(folder / "freeze_check.txt", "\n".join(freeze_lines) + "\n")
        sheet = _load_json(args.answers)
        source = _load_json(args.source_sheet)
        problems = answer_problems(sheet, source, sha256_file(args.source_sheet), args.case)
        deadline_s, _ = chain.stage_deadline_s("checks")
        workbook = chain.child("checks", deadline_s, False)
        chain.status("checks", workbook)
        if workbook.exit_code != 0:
            problems.append("check 7: the settings workbook does not load (its check command's exit code is not 0)")
        answer_lines = [
            f"answer check (ANSWERS_FORMAT.md, checks 1 to 8), {utc()}",
            f"answer sheet sha256 {sha256_file(args.answers)}; source sheet sha256 {sha256_file(args.source_sheet)}",
            f"check 7, the workbook loads: {'yes' if workbook.exit_code == 0 else 'NO'}",
            *(f"problem: {p}" for p in problems),
            f"result: {'pass' if not problems else 'FAILED'}",
        ]
        write_text(folder / "answer_check.txt", "\n".join(answer_lines) + "\n")
        checks_ok = frozen_ok and not problems
        if not checks_ok:
            code = EXIT["checks"]
            chain.stop("checks", workbook, "check_failed", "tools/sprint/run_case.py", "freeze_check.txt or answer_check.txt failed")
        else:
            for stage in planned_stages(args):
                code, _ = chain.run_stage(stage)
                if code != EXIT["done"]:
                    break
    except Refused as error:
        code = EXIT["refused"]
        chain.log("refused", {"error": str(error)})
        print(f"refused: {error}", file=sys.stderr)
    except Exception as error:  # noqa: BLE001 - the chain's own error, recorded
        code = EXIT["error"]
        tb = traceback.extract_tb(error.__traceback__)
        where = f"tools/sprint/run_case.py:{tb[-1].lineno}" if tb else "tools/sprint/run_case.py"
        public = public_record("chain", type(error).__name__, where)
        write_json(folder / "stop_record.json", {**public, "message": str(error), "traceback": traceback.format_exc()})
        write_json(folder / "stop_record_public.json", public)
    finally:
        try:
            audit_code = chain.audit()
            if code == EXIT["done"] and audit_code != 0:
                code = EXIT["audit"]
        except Exception as error:  # noqa: BLE001 - recorded in the log
            chain.log("audit_failed", {"error": type(error).__name__})
            if code == EXIT["done"]:
                code = EXIT["audit"]
        try:
            if source:
                sheet_files = {"answers.json": args.answers, "source.json": args.source_sheet}
                if args.reactions is not None:
                    sheet_files["reactions.json"] = args.reactions
                write_text(folder / "prompt_audit.txt", "\n".join(prompt_audit(source, folder, sheet_files)) + "\n")
        except Exception as error:  # noqa: BLE001 - recorded in the log
            chain.log("prompt_audit_failed", {"error": type(error).__name__})
        try:
            write_json(folder / "level.json", level_record(folder, chain.codes, checks_ok))
        except Exception as error:  # noqa: BLE001 - recorded in the log
            chain.log("level_failed", {"error": type(error).__name__})
        chain.log("end", {"exit": code})
    print(json.dumps({"exit": code, "run_folder": str(folder)}))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
