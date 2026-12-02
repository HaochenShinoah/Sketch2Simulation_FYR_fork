"""The chain command: one launch runs a case from its drawing to its report.

    python tools/sprint/run_case.py --kind {development,test} --case LABEL --image PNG
        --workbook XLSX --answers JSON [--source-sheet JSON] --run-folder DIR --marker MD
        --deadline-min N [--solve-budget N] [--morris-r N] [--backbone-evals N] [--seed N]
        [--agents {off,on}] [--live-llm] [--variables JSON] [--stop-after STAGE]

Stream C-R (brief section 6). Run it from the repository's root (the folder that holds
the key file). It runs, in order, each as a child process with its deadline, and stops at
the first exit code that is not zero:

  checks   freeze_check.txt and answer_check.txt, with the workbook check
           (python -m sketch2sim.optim.settings check); a failed check starts no stage
  fork     python -m sketch2sim.optim.spec_loop ... --stage fork   (the fork's build)
  d0       python -m sketch2sim.optim.spec_loop ... --stage d0     (D0)
  loop     python -m sketch2sim.optim.spec_loop ... --stage loop   (the spec loop)
  dry_run  python -m sketch2sim.optim.run_search ... --arm engine --dry-run
  search   python -m sketch2sim.optim.run_search ... --arm engine --verify-front
           (A1, Morris, A2, the four phases, F1 with its re-solves, F2, A3)

and then always the prompt audit (prompt_audit.txt) and the level reached (level.json).
The spec loop's command gets --case, --image, --answers, --settings (the workbook),
--run-folder (the run folder itself) and --marker; run_search gets --base <run
folder>/base, --workbook, --run-folder (the run folder itself), --arm engine, --stream
(from the marker's name HYSYS_IN_USE_<stream>.md), --marker and the search flags given
here. Each child gets its stage's deadline as its own --deadline-min. The source sheet is
never passed to a child and never copied into the run folder: only the checks and the
prompt audit read it.

Flags:
  --kind            development (a development case) or test (a frozen test case)
  --case            the case's label; equal to the label of its answer and source sheets
  --image           the drawing
  --workbook        the settings workbook
  --answers         the answer sheet (ANSWERS_FORMAT.md)
  --source-sheet    the machine-readable source sheet; required for a test; for a
                    development case it defaults to source.json beside the image
  --run-folder      a new run folder (one chain per folder)
  --marker          logs/notes_<machine>/HYSYS_IN_USE_<stream>.md, passed to the children,
                    which write and remove it; the chain itself holds no marker
  --deadline-min    the wall deadline of the whole chain, in minutes
  --solve-budget, --morris-r, --backbone-evals, --seed, --agents, --live-llm
                    passed to run_search (the search profile; --seed defaults to 1)
  --variables       development only: a variables file for run_search (needed there with
                    --agents off)
  --stop-after      the last stage to run: any stage for a development case; for a test
                    only loop
  --fake            stand-in children; accepted only when a test hands the chain its
                    stand-ins (main(argv, hooks=...))

Deadlines (minutes): checks 5, fork 45, d0 20, loop 40, dry_run 15; the search gets 240 or
what is left of --deadline-min after a reserve of 15 for the audit, whichever is shorter
(the log says which). No stage gets more than what is left of --deadline-min after the
reserve. A child that passes its deadline (plus a grace of 5 minutes for a child that
keeps its own --deadline-min) has its process tree ended (taskkill /T on the child's own
process id); HYSYS, started through COM, is not in that tree.

HYSYS: around fork, d0, loop and search the chain takes a process census
(sketch2sim.optim.hysys.processes.census). Before the stage: it goes on only when no
AspenHysys.exe runs and no HYSYS_IN_USE_*.md lies in the marker's folder. After the stage
it may end only an AspenHysys.exe whose process id is new in that second census, by that
id and its recorded start time (the identity-checked kill of the process table), logs
it, and never touches any other process. S2S_HYSYS_KEEP_OPEN is set to 0 for every child.
A fork stage that exits 0 without an .hsc in <run folder>/fork/outputs is a stop.

Files written into the run folder:
  run_case_command.json    the command line, the commit, git status, the machine
  freeze_check.txt         each given file's SHA-256 against FREEZE.md (a test: found in
                           FREEZE.md above its table "Development cases"; equal to the
                           file at the tag test-freeze when that tag exists) or against
                           the case's own drawing.json and source sheet (a development
                           case); the commit, git status, the machine, the HYSYS build
  answer_check.txt         checks 1 to 8 of ANSWERS_FORMAT.md
  status.jsonl             one line per stage: stage, start, end, exit code, deadline
  run_case_log.jsonl       the census before and after each HYSYS stage, every process
                           the chain ended (id and start time), the deadline rule
  stage_<stage>.out.txt, stage_<stage>.err.txt   each child's output
  stop_record.json         on a stop: everything the chain knows about it
  stop_record_public.json  on a stop: the keys stage, error_class, code_file and line (a
                           string of digits, or null); no message text and no number
  prompt_audit.txt         every logged prompt (each llm_calls.jsonl under the run folder)
                           and the fork's script (fork/outputs/*.py), searched for each
                           value of the source sheet classed comparison only or production
                           target; a hit is named by the line's id, never by its value
  level.json               the level of RULES.md section 2.1 that the evidence shows

Exit codes: 0 done (every stage up to --stop-after); 2 refused before any stage (flags,
files, a run folder in use); 3 a check failed (freeze_check.txt or answer_check.txt), no
stage started; 4 a stage stopped (its exit code, its deadline, or a fork build without an
.hsc): see stop_record_public.json; 5 a HYSYS stage could not start (an AspenHysys.exe
runs, the census failed, or a HYSYS marker is present); 6 an AspenHysys.exe that the
chain's own stage started could not be ended (ask Haochen); 8 an error of the chain
itself (stop_record.json).

The chain holds no path, name or value of any case; it imports nothing of the pipeline
but the process table (sketch2sim.optim.hysys.processes).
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
STAGES = ("checks", "fork", "d0", "loop", "dry_run", "search")
HYSYS_STAGES = ("fork", "d0", "loop", "search")
TEST_STOP_AFTER = ("loop",)
STAGE_CAP_MIN = {"checks": 5.0, "fork": 45.0, "d0": 20.0, "loop": 40.0, "dry_run": 15.0, "search": 240.0}
RESERVE_MIN = 15.0
GRACE_S = 300.0
"""A child that keeps its own --deadline-min gets this much more before the chain ends it."""
SETTINGS_CHECK_S = 300.0
OWN_DEADLINE = ("fork", "d0", "loop", "dry_run", "search")

FREEZE_MD = Path("docs") / "optimization" / "sprint" / "FREEZE.md"
FREEZE_TAG = "test-freeze"
DEV_TABLE_HEADING = re.compile(r"^##\s+Development cases\b", re.MULTILINE)
HYSYS_EXE_GLOB = ("Program Files/AspenTech", "Aspen HYSYS V*/AspenHysys.exe")

EXIT = {"done": 0, "refused": 2, "checks": 3, "stopped": 4, "hysys_start": 5, "hysys_left": 6, "error": 8}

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
SETTINGS_EXITS = {2: "workbook_refused", 3: "blank_rows", 4: "run_folder"}
CHILD_MODULE = {
    "fork": "sketch2sim/optim/spec_loop/__main__.py",
    "d0": "sketch2sim/optim/spec_loop/__main__.py",
    "loop": "sketch2sim/optim/spec_loop/__main__.py",
    "dry_run": "sketch2sim/optim/run_search.py",
    "search": "sketch2sim/optim/run_search.py",
    "checks": "sketch2sim/optim/settings/__main__.py",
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
SEARCH_PHASE_ORIGINS = ("screening", "init", "backbone", "densify")
OBJECTIVES = ("capex_MUSD", "opex_MUSD_y", "co2e_kg_t")
MARKER_NAME = re.compile(r"HYSYS_IN_USE_([A-Za-z0-9][A-Za-z0-9_.-]*)\.md")
CASE_LABEL = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}")


class Refused(ValueError):
    """The command is refused before any stage."""


class ChainError(RuntimeError):
    """An error of the chain itself."""


def utc() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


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

    ``child_command(stage, argv)`` turns the real child command line into the stand-in's;
    ``table`` is the process table of the census; ``stage_caps_s`` overrides a stage's
    deadline in seconds; ``grace_s`` the grace of a child with its own deadline;
    ``after_child(stage)`` runs after a child ended and before the second census.
    """

    child_command: Callable[[str, list[str]], list[str]]
    table: Any
    stage_caps_s: Mapping[str, float] = field(default_factory=dict)
    grace_s: float = 1.0
    after_child: Callable[[str], None] = lambda stage: None
    git: Callable[[Sequence[str]], str] | None = None


# --------------------------------------------------------------------------- the machine


def git(args: Sequence[str], hooks: Hooks | None = None) -> str:
    if hooks is not None and hooks.git is not None:
        return hooks.git(args)
    try:
        done = subprocess.run(
            ["git", *args], cwd=REPO, capture_output=True, timeout=60, check=False
        )
    except (OSError, subprocess.SubprocessError) as error:
        return f"git {' '.join(args)} failed: {error}"
    out = done.stdout.decode("utf-8", "replace").strip()
    if done.returncode != 0:
        return f"git {' '.join(args)} exit {done.returncode}: {done.stderr.decode('utf-8', 'replace').strip()}"
    return out


def hysys_build(fake: bool) -> str:
    """The file version of AspenHysys.exe, read without starting it (best effort)."""
    if fake:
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
    given = {
        "image": args.image,
        "workbook": args.workbook,
        "answers": args.answers,
        "source sheet": args.source_sheet,
    }
    hashes = {name: sha256_file(path) for name, path in given.items()}
    ok = True
    if args.kind == "test":
        freeze_path = REPO / FREEZE_MD
        text = freeze_path.read_text(encoding="utf-8")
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
            found = bool(rows)
            ok &= found
            where = f"line {', '.join(map(str, rows))}" if found else "NOT FOUND"
            lines.append(f"{name}: sha256 {digest}: in FREEZE.md above 'Development cases': {where}")
    else:
        # the case's own records: the JSON files beside its source sheet, other than the
        # two sheets; the drawing must be one they hash, and drawing.json's source sheet
        # must be this one
        folder = args.source_sheet.parent
        sheets = {args.source_sheet.resolve(), args.answers.resolve()}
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
                lines.append(f"source sheet: sha256 {hashes['source sheet']}: equal to drawing.json's: {'yes' if same else 'NO'}")
        ok &= bool(holders)
        where = ", ".join(holders) if holders else "NOT FOUND in a record beside the source sheet"
        lines.append(f"image: sha256 {hashes['image']}: in {where}")
        lines.append(f"workbook: sha256 {hashes['workbook']}")
        lines.append(f"answers: sha256 {hashes['answers']}")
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
    if "property_package" in sheet:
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
    """Checks 1 to 6 and 8 of ANSWERS_FORMAT.md; check 7 is the workbook's own command."""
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


# --------------------------------------------------------------------------- the stages


@dataclass
class StageResult:
    stage: str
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


def run_child(stage: str, command: list[str], *, folder: Path, deadline_s: float, env: Mapping[str, str]) -> StageResult:
    out_path, err_path = folder / f"stage_{stage}.out.txt", folder / f"stage_{stage}.err.txt"
    started = utc()
    with open(out_path, "wb") as out, open(err_path, "wb") as err:
        try:
            child = subprocess.Popen(command, cwd=REPO, stdout=out, stderr=err, env=dict(env))
        except OSError as error:
            raise ChainError(f"the child of stage {stage} could not start: {type(error).__name__}") from None
        timed_out, killed = False, None
        try:
            code = child.wait(timeout=deadline_s)
        except subprocess.TimeoutExpired:
            timed_out = True
            killed = end_child_tree(child)
            try:
                code = child.wait(timeout=60)
            except subprocess.TimeoutExpired:
                code = None
    return StageResult(
        stage=stage,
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


def error_class_and_code(result: StageResult, folder: Path) -> tuple[str, str]:
    """The error class and the code location (``file:line``, repository-relative) of a
    stopped stage: the last Python traceback of the child's error output or of its log,
    else the name of its exit code and its command's module."""
    texts = [result.stderr_tail]
    log = folder / "spec_loop_log.jsonl"
    if result.stage in ("fork", "d0", "loop") and log.is_file():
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
        names = SPEC_LOOP_EXITS if result.stage in ("fork", "d0", "loop") else RUN_SEARCH_EXITS
        if result.stage == "checks":
            names = SETTINGS_EXITS
        klass = names.get(result.exit_code, "exit_unknown")
    code = CHILD_MODULE.get(result.stage, "tools/sprint/run_case.py")
    if frame is not None:
        path, line = frame
        try:
            rel = Path(path).resolve().relative_to(REPO).as_posix()
        except (ValueError, OSError):
            rel = Path(path).name
        code = f"{rel}:{line}"
    return klass, code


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


def prompt_audit(source: Mapping[str, Any], folder: Path) -> list[str]:
    files = sorted(p for p in folder.rglob("llm_calls.jsonl") if p.is_file())
    files += sorted(p for p in (folder / "fork" / "outputs").glob("*.py") if p.is_file())
    targets = [
        line
        for line in source.get("values") or ()
        if isinstance(line, Mapping) and line.get("class") in AUDITED_CLASSES
    ]
    lines = [
        "prompt audit (FREEZE.md rule 18): every logged prompt and the fork's script, searched for each value",
        "of the source sheet classed comparison only or production target. A hit is named by the line's id,",
        "never by its value. A hit is a match of the number's text; it may be another quantity with the same number.",
        f"written: {utc()}",
        f"files searched: {len(files)}",
    ]
    for path in files:
        lines.append(f"  {path.relative_to(folder).as_posix()} sha256 {sha256_file(path)}")
    lines.append(f"lines searched: {', '.join(str(t.get('id')) for t in targets) or '(none)'}")
    texts = {path: path.read_text(encoding="utf-8", errors="replace") for path in files}
    hits: list[str] = []
    for target in targets:
        value = target.get("value")
        numbers = list(value.values()) if isinstance(value, Mapping) else [value]
        patterns = []
        for number in numbers:
            if isinstance(number, (int, float)) and not isinstance(number, bool):
                patterns += [_pattern(form) for form in sorted(_number_forms(number, str(target.get("unit", ""))))]
        for path, text in texts.items():
            count = sum(len(p.findall(text)) for p in patterns)
            if count:
                hits.append(f"  {target.get('id')}: {path.relative_to(folder).as_posix()}: {count}")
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


def level_record(folder: Path, sheet: Mapping[str, Any], stages: Mapping[str, StageResult], checks_ok: bool) -> dict[str, Any]:
    """The highest level of RULES.md section 2.1 that the evidence files show."""
    evidence: dict[str, Any] = {}
    reached = None

    def code(stage: str) -> int | None:
        result = stages.get(stage)
        return None if result is None else result.exit_code

    # L0: the complete command with matching hashes, stopped at a named stage or further
    l0 = checks_ok and (folder / "run_case_command.json").is_file()
    evidence["L0"] = {"freeze_check.txt": checks_ok, "answer_check.txt": checks_ok, "command": "run_case_command.json"}
    if not l0:
        return {"format": "c-r-level-1", "level": None, "evidence": evidence, "written": utc()}
    reached = "L0"
    # L1: the fork built the case; D0 completed it with the sheet's components and package
    builds = [p.name for p in (folder / "fork" / "outputs").glob("*.hsc") if "_attempt" not in p.stem]
    records = sorted((folder / "d0").glob("*/d0_record.json"))
    want_components = {_norm(e.get("value")) for e in sheet.get("components") or () if isinstance(e, Mapping)}
    want_package = _norm((sheet.get("property_package") or {}).get("value"))
    d0_ok = False
    for path in records:
        try:
            basis = (json.loads(path.read_text(encoding="utf-8")).get("basis_change") or {})
        except (OSError, ValueError):
            continue
        after = {_norm(name) for name in basis.get("components_after") or ()}
        package = _norm(basis.get("package_after"))
        if after == want_components and package and (package == want_package or package.startswith(want_package)):
            d0_ok = True
    evidence["L1"] = {"fork_hsc": builds, "d0_records": [p.relative_to(folder).as_posix() for p in records], "d0_read_back_matches": d0_ok, "d0_exit": code("d0")}
    if not (builds and d0_ok and code("fork") == 0 and code("d0") == 0):
        return {"format": "c-r-level-1", "level": reached, "evidence": evidence, "written": utc()}
    reached = "L1"
    # L2: the spec loop accepted a base case; plain_base.check_folder accepts it (the dry run)
    gate = folder / "base" / "gate_record.json"
    try:
        gate_ok = json.loads(gate.read_text(encoding="utf-8")).get("status") == "ok"
    except (OSError, ValueError):
        gate_ok = False
    plain = (folder / "base" / "plain_base.json").is_file()
    evidence["L2"] = {"loop_exit": code("loop"), "base/gate_record.json status ok": gate_ok, "base/plain_base.json": plain, "dry_run_exit": code("dry_run")}
    if not (code("loop") == 0 and gate_ok and plain and code("dry_run") == 0):
        return {"format": "c-r-level-1", "level": reached, "evidence": evidence, "written": utc()}
    reached = "L2"
    # L3: the search ran its budget or its logged deadline, all four phases, 10 rows with all objectives
    summaries = sorted((folder / "search").glob("*/paper_summary.json"))
    l3, l4 = False, False
    for path in summaries:
        search_dir = path.parent
        try:
            summary = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        lines = _jsonl(search_dir / "paper_ledger.jsonl")
        origins = {line.get("origin") for line in lines}
        phases = all(origin in origins for origin in SEARCH_PHASE_ORIGINS)
        full = sum(
            1
            for line in lines
            if line.get("converged") and all(line.get(k) is not None for k in OBJECTIVES)
        )
        ended = summary.get("exit") in (0, 6) or summary.get("stop_rule") is not None
        evidence["L3"] = {
            "search": search_dir.relative_to(folder).as_posix(),
            "phases_with_rows": sorted(o for o in origins if o in SEARCH_PHASE_ORIGINS),
            "converged_rows_with_three_objectives": full,
            "stop_rule": summary.get("stop_rule"),
            "exit": summary.get("exit"),
        }
        l3 = phases and full >= 10 and ended
        front = summary.get("front") or {}
        a3_path = search_dir / "a3_tradeoff.json"
        try:
            a3_source = json.loads(a3_path.read_text(encoding="utf-8")).get("source")
        except (OSError, ValueError):
            a3_source = None
        f2 = (search_dir / "pareto_front.json").is_file()
        evidence["L4"] = {
            "front_verification": front.get("verification"),
            "verified_points": front.get("verified_points"),
            "pareto_front.json": f2,
            "a3_source": a3_source,
        }
        l4 = l3 and front.get("verification") == "verified_front" and f2 and a3_source in ("llm", "fallback")
    if l3:
        reached = "L3"
    if l4:
        reached = "L4"
    return {"format": "c-r-level-1", "level": reached, "evidence": evidence, "written": utc()}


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
    parser.add_argument("--source-sheet", type=Path, default=None)
    parser.add_argument("--run-folder", type=Path, required=True)
    parser.add_argument("--marker", type=Path, required=True)
    parser.add_argument("--deadline-min", type=float, required=True)
    parser.add_argument("--solve-budget", type=int, default=None)
    parser.add_argument("--morris-r", type=int, default=None)
    parser.add_argument("--backbone-evals", type=int, default=None)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--agents", choices=("off", "on"), default="off")
    parser.add_argument("--live-llm", action="store_true")
    parser.add_argument("--variables", type=Path, default=None)
    parser.add_argument("--stop-after", choices=STAGES, default=None)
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
    if args.kind == "test":
        if args.source_sheet is None:
            raise Refused("--source-sheet is required for a test")
        if args.stop_after not in (None, *TEST_STOP_AFTER):
            raise Refused("with --kind test, --stop-after may only be loop")
        if args.variables is not None:
            raise Refused("--variables is for a development case only")
        if args.fake:
            raise Refused("--fake is for a development case only")
    if args.source_sheet is None:
        args.source_sheet = args.image.parent / "source.json"
    for name in ("image", "workbook", "answers", "source_sheet", "variables"):
        path = getattr(args, name)
        if path is None:
            continue
        path = path.resolve()
        setattr(args, name, path)
        if not path.is_file():
            raise Refused(f"--{name.replace('_', '-')} is not a file")
    args.marker = args.marker.resolve()
    args.run_folder = args.run_folder.resolve()
    if (args.run_folder / "run_case_command.json").exists():
        raise Refused("the run folder holds a chain already: give a new --run-folder")
    if args.source_sheet.resolve().is_relative_to(args.run_folder):
        raise Refused("the source sheet lies inside the run folder")


def child_commands(args: argparse.Namespace, stage: str, deadline_min: float) -> list[str]:
    python = sys.executable
    if stage == "checks":
        return [python, "-m", "sketch2sim.optim.settings", "check", str(args.workbook)]
    if stage in ("fork", "d0", "loop"):
        return [
            python, "-m", "sketch2sim.optim.spec_loop",
            "--case", args.case,
            "--image", str(args.image),
            "--answers", str(args.answers),
            "--settings", str(args.workbook),
            "--run-folder", str(args.run_folder),
            "--marker", str(args.marker),
            "--deadline-min", f"{deadline_min:g}",
            "--stage", stage,
        ]
    stream = MARKER_NAME.fullmatch(args.marker.name).group(1)
    command = [
        python, "-m", "sketch2sim.optim.run_search",
        "--base", str(args.run_folder / "base"),
        "--workbook", str(args.workbook),
        "--run-folder", str(args.run_folder),
        "--arm", "engine",
        "--seed", str(args.seed),
        "--deadline-min", f"{deadline_min:g}",
        "--marker", str(args.marker),
        "--stream", stream,
        "--agents", args.agents,
    ]
    for flag, value in (
        ("--solve-budget", args.solve_budget),
        ("--morris-r", args.morris_r),
        ("--backbone-evals", args.backbone_evals),
        ("--variables", args.variables),
    ):
        if value is not None:
            command += [flag, str(value)]
    if args.live_llm:
        command.append("--live-llm")
    command.append("--dry-run" if stage == "dry_run" else "--verify-front")
    return command


def public_record(stage: str, klass: str, location: str) -> dict[str, Any]:
    """stop_record_public.json: the stage, the error class, the code file and its line (a
    string of digits, or null): no message text and no JSON number."""
    match = re.fullmatch(r"(.+):(\d+)", location)
    code_file, line = (match.group(1), match.group(2)) if match else (location, None)
    return {"stage": stage, "error_class": klass, "code_file": code_file, "line": line}


class Chain:
    def __init__(self, args: argparse.Namespace, hooks: Hooks | None):
        self.args, self.hooks = args, hooks
        self.folder: Path = args.run_folder
        self.start = time.monotonic()
        self.total_s = args.deadline_min * 60.0
        self.results: dict[str, StageResult] = {}
        self.table = hooks.table if hooks is not None else processes.WindowsProcessTable()
        self.env = {**os.environ, "S2S_HYSYS_KEEP_OPEN": "0", "PYTHONIOENCODING": "utf-8"}

    def log(self, event: str, record: Mapping[str, Any] | None = None) -> None:
        append_jsonl(self.folder / "run_case_log.jsonl", {"utc": utc(), "event": event, **dict(record or {})})

    def left_s(self) -> float:
        return self.total_s - (time.monotonic() - self.start)

    def stage_deadline_s(self, stage: str) -> tuple[float, str]:
        cap_s = STAGE_CAP_MIN[stage] * 60.0
        if self.hooks is not None and stage in self.hooks.stage_caps_s:
            cap_s = float(self.hooks.stage_caps_s[stage])
        room = self.left_s() - RESERVE_MIN * 60.0
        if self.hooks is not None and stage in self.hooks.stage_caps_s:
            room = max(room, cap_s)
        if cap_s <= room:
            return cap_s, f"the stage's own deadline ({cap_s / 60:g} min)"
        return room, f"what is left of --deadline-min after the reserve of {RESERVE_MIN:g} min ({room / 60:.1f} min)"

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

    def status(self, result: StageResult) -> None:
        append_jsonl(
            self.folder / "status.jsonl",
            {
                "stage": result.stage,
                "start": result.started,
                "end": result.ended,
                "exit_code": result.exit_code,
                "deadline_s": round(result.deadline_s, 3),
                "timed_out": result.timed_out,
            },
        )

    def command_for(self, stage: str, deadline_min: float) -> list[str]:
        command = child_commands(self.args, stage, deadline_min)
        if str(self.args.source_sheet) in command:
            raise ChainError("the source sheet would be passed to a child")
        if self.hooks is not None:
            command = self.hooks.child_command(stage, command)
        return command

    def run_stage(self, stage: str) -> tuple[int, dict[str, Any] | None]:
        """Run one stage; returns the chain's exit code (0 to go on) and a stop record."""
        deadline_s, rule = self.stage_deadline_s(stage)
        if deadline_s <= 0:
            result = StageResult(stage, None, utc(), utc(), 0.0, timed_out=True)
            self.status(result)
            return EXIT["stopped"], self.stop_record(result, "deadline", "tools/sprint/run_case.py", "no time left before the stage")
        own = stage in OWN_DEADLINE
        child_deadline_min = deadline_s / 60.0
        outer_s = deadline_s + ((self.hooks.grace_s if self.hooks else GRACE_S) if own else 0.0)
        self.log("stage_deadline", {"stage": stage, "deadline_s": deadline_s, "rule": rule, "outer_s": outer_s})
        before = None
        if stage in HYSYS_STAGES:
            others = self.markers()
            if others:
                result = StageResult(stage, None, utc(), utc(), deadline_s)
                self.status(result)
                return EXIT["hysys_start"], self.stop_record(result, "marker_present", "tools/sprint/run_case.py", "a HYSYS marker is present")
            before = self.census("before", stage)
            if not before.may_start:
                result = StageResult(stage, None, utc(), utc(), deadline_s)
                self.status(result)
                klass = "census_failed" if before.error else "hysys_running"
                return EXIT["hysys_start"], self.stop_record(result, klass, "sketch2sim/optim/hysys/processes.py", before.refusal())
        command = self.command_for(stage, child_deadline_min)
        result = run_child(stage, command, folder=self.folder, deadline_s=outer_s, env=self.env)
        result.deadline_s = outer_s
        self.results[stage] = result
        self.status(result)
        if self.hooks is not None:
            self.hooks.after_child(stage)
        left_code = None
        if before is not None:
            left_code = self.end_new_hysys(stage, before)
        if result.timed_out or result.exit_code != 0:
            klass, location = error_class_and_code(result, self.folder)
            code = EXIT["hysys_left"] if left_code else EXIT["stopped"]
            return code, self.stop_record(result, klass, location, "")
        if stage == "fork":
            builds = [p for p in (self.folder / "fork" / "outputs").glob("*.hsc") if "_attempt" not in p.stem]
            if not builds:
                return EXIT["stopped"], self.stop_record(result, "no_hsc", "tools/sprint/run_case.py", "the fork stage exited 0 without an .hsc")
        if left_code:
            return left_code, self.stop_record(result, "hysys_left", "tools/sprint/run_case.py", "a new AspenHysys.exe could not be ended")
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

    def stop_record(self, result: StageResult, klass: str, location: str, note: str) -> dict[str, Any]:
        public = public_record(result.stage, klass, location)
        full = {
            **public,
            "exit_code": result.exit_code,
            "timed_out": result.timed_out,
            "deadline_s": result.deadline_s,
            "started": result.started,
            "ended": result.ended,
            "command": result.command,
            "killed_tree": result.killed_tree,
            "note": note,
            "stdout_tail": result.stdout_tail,
            "stderr_tail": result.stderr_tail,
        }
        write_json(self.folder / "stop_record.json", full)
        write_json(self.folder / "stop_record_public.json", public)
        return full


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
    write_json(
        folder / "run_case_command.json",
        {
            "argv": list(argv if argv is not None else sys.argv[1:]),
            "kind": args.kind,
            "case": args.case,
            "commit": git(["rev-parse", "HEAD"], hooks),
            "git_status": git(["status", "--porcelain"], hooks),
            "machine": platform.node(),
            "python": sys.executable,
            "started": utc(),
            "deadline_min": args.deadline_min,
            "stop_after": args.stop_after,
            "fake": bool(args.fake),
        },
    )
    code = EXIT["done"]
    checks_ok = False
    sheet: Mapping[str, Any] = {}
    source: Mapping[str, Any] = {}
    try:
        # the checks: freeze_check.txt, answer_check.txt and the workbook's own check
        frozen_ok, freeze_lines = freeze_check(args, hooks)
        write_text(folder / "freeze_check.txt", "\n".join(freeze_lines) + "\n")
        sheet = _load_json(args.answers)
        source = _load_json(args.source_sheet)
        problems = answer_problems(sheet, source, sha256_file(args.source_sheet), args.case)
        deadline_s, _ = chain.stage_deadline_s("checks")
        workbook = run_child("checks", chain.command_for("checks", deadline_s / 60.0), folder=folder, deadline_s=min(deadline_s, SETTINGS_CHECK_S), env=chain.env)
        chain.results["checks"] = workbook
        chain.status(workbook)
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
            chain.stop_record(workbook, "check_failed", "tools/sprint/run_case.py", "freeze_check.txt or answer_check.txt failed")
        elif args.stop_after != "checks":
            for stage in STAGES[1:]:
                code, _ = chain.run_stage(stage)
                if code != EXIT["done"] or stage == args.stop_after:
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
            if source:
                write_text(folder / "prompt_audit.txt", "\n".join(prompt_audit(source, folder)) + "\n")
        except Exception as error:  # noqa: BLE001 - recorded in the log
            chain.log("audit_failed", {"error": type(error).__name__})
        try:
            write_json(folder / "level.json", level_record(folder, sheet, chain.results, checks_ok))
        except Exception as error:  # noqa: BLE001 - recorded in the log
            chain.log("level_failed", {"error": type(error).__name__})
        chain.log("end", {"exit": code})
    print(json.dumps({"exit": code, "run_folder": str(folder)}))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
