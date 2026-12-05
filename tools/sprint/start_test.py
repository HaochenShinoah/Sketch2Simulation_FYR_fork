r"""The start of a held-out test: one PowerShell command on one folder of the test's files.

    .venv\Scripts\python.exe tools\sprint\start_test.py --case LABEL --inputs FOLDER
        --machine {A,B,C} [--attempt N] [--step {both,chain,search}] [--account LABEL]
        [--print-only] [--image FILE] [--workbook FILE] [--answers FILE]
        [--source-sheet FILE] [--reactions FILE]

Stream A-S3, on the advising session's order of 5 December, about 17:00 UTC (amendment
180). Haochen starts every recorded test himself, by hand, in PowerShell, on any of the
three machines: he puts the test's files into one folder and runs this command, as the
fork's first tool runs on a drawing. Without it a test takes two long lines of
tools/sprint/run_case.py with about twenty flags each, where a typing mistake can cost an
attempt. The helper writes those two lines from the files' roles and from the code's own
constants, and runs them. Every rule of a test's run stays the chain's: the chain checks
each line again. Run it once with --print-only first: it shows which file took each role
and both lines, and starts nothing.

What it does, in this order:

1. It runs from the repository's root, with the checkout's own Python: where
   tools\sprint\run_case.py is not there, or where this Python is no virtual
   environment's (or is not the checkout's .venv, where the checkout has one), it stops
   (exit 2), because the chain and each of its stages run with the Python that starts the
   helper (python_refusal). It loads run_case.py by its path (as
   tests/optim/c_r_helpers.py, load_run_case, does) and takes from it CASE_LABEL (--case
   and --account must be such labels), TEST_STOP_AFTER, TEST_SEARCH_DEADLINE_MIN and
   FREEZE_TAG. From sketch2sim/optim/record_check.py it reads PROFILE_FLAGS and
   RECORD_SEED with ast, so that nothing of the pipeline runs in its own process (the
   chain's own process loads none of it either).
2. It finds the test's files in FOLDER, at its top level only, by role, and never opens
   one: it checks that each exists. The drawing: the one file ending in .png, .jpg or
   .jpeg. The workbook: the one file ending in .xlsx (a name that starts with ~$, Excel's
   lock file, does not count). The answer sheet: answers.json, else the one .json file
   whose name holds "answer". The source sheet: source.json, else the one .json file
   whose name holds "source". The reaction sheet, where there is one: reactions.json,
   else the one .json file whose name holds "reaction"; where there is none, the lines
   carry no --reactions. The case of a letter does not count. A file named on the line
   (--image and so on) takes the place of the search for its role, and must end as the
   role's files do. A role with no file or with more than one stops the helper (exit 2),
   and so does one file found for two roles: the message names the role and the file
   names, never anything a file holds.
3. The run folder is runs\new_test_LABEL_aN (N is --attempt, 1 unless given). For --step
   both or chain it must not exist or be empty, else the helper stops (exit 2: "this run
   folder is used: an attempt was started there"). For --step search it must exist.
4. The marker is logs\notes_M\HYSYS_IN_USE_test.md (M is --machine). The helper stops
   (exit 2) while a HYSYS_IN_USE_*.md lies in logs\notes_M or in another logs\notes_*
   folder (the folders that the chain reads before each HYSYS stage: run_case.py,
   Chain.marker_folders), while tasklist shows an AspenHysys.exe, or when tasklist cannot
   be read (hysys_running): a stop at the chain's first HYSYS stage would count as an
   attempt. Then it makes the folder logs\notes_M where it is missing.
5. Line 1, the chain to the accepted base:
     run_case.py --kind test --case LABEL --image ... --workbook ... --answers ...
       --source-sheet ... [--reactions ...] --run-folder ... --marker ...
       --deadline-min TEST_CHAIN_DEADLINE_MIN --agents on --live-llm [--cards CARDS]
       [--account LABEL] --free-rounds on --stop-after TEST_STOP_AFTER
       --solve-budget N --morris-r N --backbone-evals N --seed RECORD_SEED
   Line 2, the search: the same, with --deadline-min TEST_SEARCH_DEADLINE_MIN and with
   --search-only in place of --stop-after. The three numbers of the profile are the
   values of record_check.PROFILE_FLAGS (PROFILE_KEYS). CARDS are PROFILE_CARDS; where
   that is empty, the lines carry no --cards. Both lines are parsed by the chain's own
   parser (run_case.parse) before anything starts.
6. It prints which file took each role ("none" for a reaction sheet that is not there)
   and, by name, the files of the folder's top level that no role took. Then the commit
   of HEAD, the commit of the tag test-freeze where the tag exists, and the number of
   lines of git status --porcelain, as facts that refuse nothing. Then it prints line 1 in
   full, as one line that can be pasted into PowerShell, and the UTC time; it runs line 1
   with this same Python, with the console passed through, and prints its exit code and
   the UTC time. With --step both, line 2 follows in the same way, only after line 1
   ended with exit 0 and no Ctrl+C came. A line starts only where the helper's input and
   output are the console: where one is a pipe or a file (|, >, 2>&1, Tee-Object), the
   helper stops before any line (exit 2; console_attached), since the console would not
   be passed through, and Windows PowerShell may end a piped command's whole process tree
   at a Ctrl+C, the chain's before it writes its records. A Ctrl+C reaches the chain
   itself, which ends its child and writes its records: the helper waits for the chain's
   own end, never ends it, and starts no further line.
7. With --print-only it makes the checks of steps 1 to 4 (and makes no folder), prints
   which file took each role and both lines, and starts nothing.
8. It writes no file of its own: the chain takes only a new or empty run folder.

Exit codes: 2 when the helper stopped before a line started (the reason is printed); 0
with --print-only after its checks; otherwise the exit code of the last line it ran (an
interrupted chain's 0xC000013A as PowerShell shows it, -1073741510).
"""

from __future__ import annotations

import argparse
import ast
import csv
import importlib.util
import io
import os
import re
import subprocess
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from types import ModuleType
from typing import Any

RUN_CASE = Path("tools") / "sprint" / "run_case.py"
"""The chain command, from the repository's root (step 1)."""
RECORD_CHECK = Path("sketch2sim") / "optim" / "record_check.py"
"""The record check, whose profile numbers the lines carry (step 5), read with ast."""
TEST_CHAIN_DEADLINE_MIN = 370.0
"""--deadline-min of line 1: the caps of the stages checks to dry_run (5, 95, 30, 50, 90,
30, 10 and 10), the reviewer's 15, the audit's reserve of 15, and a grace of 5 for each of
fork, d0, loop and accept, whose children keep their own deadline; the least deadline that
run_case.py asks of a development command from checks to dry_run. A test pins it to that
sum of run_case.py's own constants."""
PROFILE_CARDS: tuple[str, ...] = ()
"""--cards of both lines: the agents whose handbook cards a recorded test runs with, in the
order of run_case.CARD_AGENTS. The stop time's amendment sets it; empty, the lines carry no
--cards. The helper's own line takes no --cards: a recorded test always runs the profile's
cards."""
PROFILE_KEYS: tuple[tuple[str, str], ...] = (
    ("--solve-budget", "optimizer.solve_budget"),
    ("--morris-r", "optimizer.morris_r"),
    ("--backbone-evals", "optimizer.backbone_evals_per_run"),
)
"""The chain's flag for each profile number, and its entry in record_check.PROFILE_FLAGS
(whose value is the one value that the flag may give in a search of record)."""
MACHINES = ("A", "B", "C")
STEPS = ("both", "chain", "search")
STEP_LINES = {"both": (1, 2), "chain": (1,), "search": (2,)}
LINE_NAMES = {1: "the chain to the accepted base", 2: "the search"}
RUN_FOLDER = "new_test_{case}_a{attempt}"
MARKER = "HYSYS_IN_USE_test.md"
MARKER_GLOB = "HYSYS_IN_USE_*.md"
HYSYS_IMAGE = "AspenHysys.exe"
LOCK_FILE_START = "~$"
OWN_VENV = ".venv"
OWN_PYTHON = r".venv\Scripts\python.exe"
USED = "this run folder is used: an attempt was started there"
REFUSED = 2
INTERRUPTED = (
    "start_test: a Ctrl+C came while line {at} ran: the helper ended nothing (the chain ends its child "
    "and writes its records itself; its own last line says what the run folder still takes)"
)


class Refused(Exception):
    """A stop of the helper before any line starts (exit 2); the message says why."""


@dataclass(frozen=True)
class Role:
    """One of the test's files: its flag on the chain's line, and how the helper finds it."""

    key: str
    flag: str
    name: str
    ends: tuple[str, ...]
    exact: str | None = None
    word: str | None = None
    optional: bool = False

    def ends_text(self) -> str:
        """The role's endings, in words."""
        return ", ".join(self.ends[:-1]) + " or " + self.ends[-1] if len(self.ends) > 1 else self.ends[0]

    def ending(self) -> str:
        """The endings that count for the role in the search, in words."""
        extra = f" (a name that starts with {LOCK_FILE_START} does not count)" if self.key == "workbook" else ""
        return f"ending in {self.ends_text()}{extra}"

    def missing(self, folder: Path) -> str:
        """The stop when no file counts for the role."""
        if self.word is None:
            what = f"no file {self.ending()}"
        else:
            what = f"no {self.exact} and no .json file whose name holds {self.word!r}"
        return f"{self.name}: {what} in {folder}; put one there, or name it with {self.flag}"

    def too_many(self, folder: Path, hits: Sequence[Path]) -> str:
        """The stop when more than one file counts for the role: their names, nothing else."""
        if self.word is None:
            what = f"{len(hits)} files {self.ending()}"
        else:
            what = f"no {self.exact}, and {len(hits)} .json files whose names hold {self.word!r}"
        names = ", ".join(path.name for path in hits)
        return f"{self.name}: {what} in {folder} ({names}); keep one there, or name it with {self.flag}"


ROLES: tuple[Role, ...] = (
    Role("image", "--image", "the drawing", (".png", ".jpg", ".jpeg")),
    Role("workbook", "--workbook", "the workbook", (".xlsx",)),
    Role("answers", "--answers", "the answer sheet", (".json",), "answers.json", "answer"),
    Role("source_sheet", "--source-sheet", "the source sheet", (".json",), "source.json", "source"),
    Role("reactions", "--reactions", "the reaction sheet", (".json",), "reactions.json", "reaction", optional=True),
)
"""The roles in the order of their flags on the chain's line."""


@dataclass(frozen=True)
class Plan:
    """What the checks of steps 1 to 4 leave: the two lines (the arguments of run_case.py),
    the run folder and the marker (both from the repository's root), the freeze tag, the
    test's folder, each role's file, and the names of the folder's other top-level files."""

    lines: tuple[list[str], list[str]]
    run_folder: Path
    marker: Path
    freeze_tag: str
    inputs: Path
    files: Mapping[str, Path | None]
    others: tuple[str, ...]


# --------------------------------------------------------------------------- the code's constants


def load_run_case(root: Path) -> ModuleType:
    """tools/sprint/run_case.py of this checkout, loaded by its path (as
    tests/optim/c_r_helpers.py, load_run_case, does)."""
    path = root / RUN_CASE
    spec = importlib.util.spec_from_file_location("start_test_run_case", path)
    if spec is None or spec.loader is None:
        raise ImportError(f"no module at {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    try:
        spec.loader.exec_module(module)
    except BaseException:
        sys.modules.pop(spec.name, None)
        raise
    return module


def module_constants(path: Path, names: Sequence[str]) -> dict[str, Any]:
    """The module-level constants ``names`` of a Python file, read with ast: nothing of the
    file runs. A name assigned twice keeps its last value, as the module would."""
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    found: dict[str, Any] = {}
    for node in tree.body:
        if isinstance(node, ast.Assign):
            targets, value = node.targets, node.value
        elif isinstance(node, ast.AnnAssign) and node.value is not None:
            targets, value = [node.target], node.value
        else:
            continue
        for target in targets:
            if isinstance(target, ast.Name) and target.id in names:
                found[target.id] = ast.literal_eval(value)
    return found


def _whole(value: Any, least: int) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= least


def profile_flags(root: Path) -> list[str]:
    """The profile's numbers on both lines: --solve-budget, --morris-r and --backbone-evals
    from record_check.PROFILE_FLAGS, and --seed from record_check.RECORD_SEED."""
    try:
        constants = module_constants(root / RECORD_CHECK, ("PROFILE_FLAGS", "RECORD_SEED"))
    except (OSError, SyntaxError, ValueError, TypeError) as error:
        raise Refused(f"{RECORD_CHECK} cannot be read for the profile's numbers ({type(error).__name__})") from None
    flags = constants.get("PROFILE_FLAGS")
    words: list[str] = []
    for flag, key in PROFILE_KEYS:
        entry = flags.get(key) if isinstance(flags, Mapping) else None
        value = entry[1] if isinstance(entry, tuple) and len(entry) == 2 else None
        if not _whole(value, 1):
            raise Refused(f"{RECORD_CHECK}: PROFILE_FLAGS holds no whole number for {key!r} ({flag})")
        words += [flag, str(value)]
    seed = constants.get("RECORD_SEED")
    if not _whole(seed, 0):
        raise Refused(f"{RECORD_CHECK}: RECORD_SEED is not a whole number")
    return [*words, "--seed", str(seed)]


def number(value: float) -> str:
    """A deadline as the line gives it: a whole number without its ".0", else in full."""
    value = float(value)
    return str(int(value)) if value.is_integer() else repr(value)


# --------------------------------------------------------------------------- the Python and the console


def same_path(one: Path, other: Path) -> bool:
    try:
        return os.path.samefile(one, other)
    except OSError:
        return False


def python_refusal(root: Path) -> str | None:
    """Why this Python may not start the lines, or None (step 1). The chain runs with it, and
    so does each of its stages (run_case.child_command takes sys.executable), so it must be a
    virtual environment's, and the checkout's own .venv where the checkout has one. A
    function of its own, so that the tests replace it."""
    if sys.prefix == sys.base_prefix:
        return f"this Python is no virtual environment's ({sys.executable})"
    own = root / OWN_VENV
    if own.is_dir() and not same_path(Path(sys.prefix), own):
        return f"this Python is not the checkout's {OWN_VENV} ({sys.executable})"
    return None


def console_attached(streams: Sequence[Any] | None = None) -> bool:
    """Whether the helper's input and output are the console, which each line takes over
    (step 6). A function of its own, so that the tests replace it."""
    streams = (sys.stdin, sys.stdout, sys.stderr) if streams is None else streams
    try:
        return all(stream is not None and stream.isatty() for stream in streams)
    except (AttributeError, OSError, ValueError):
        return False


# --------------------------------------------------------------------------- the test's files


def absolute(path: Path) -> Path:
    return Path(os.path.abspath(path))


def top_files(folder: Path) -> list[Path]:
    """The files at the folder's top level, by name, the case of a letter aside."""
    return sorted((path for path in folder.iterdir() if path.is_file()), key=lambda path: path.name.lower())


def candidates(role: Role, files: Sequence[Path]) -> list[Path]:
    """The files of ``files`` that count for ``role`` (step 2)."""
    if role.exact is not None:
        exact = [path for path in files if path.name.lower() == role.exact]
        if exact:
            return exact
    found = [path for path in files if path.name.lower().endswith(role.ends)]
    if role.word is not None:
        found = [path for path in found if role.word in path.name.lower()]
    if role.key == "workbook":
        found = [path for path in found if not path.name.startswith(LOCK_FILE_START)]
    return found


def find_inputs(folder: Path, given: Mapping[str, Path | None]) -> dict[str, Path | None]:
    """Each role's file (step 2): the file named on the line, else the one file of the
    folder's top level that counts for it; None for a reaction sheet that is not there."""
    if not folder.is_dir():
        raise Refused(f"--inputs names no folder: {folder}")
    files = top_files(folder)
    found: dict[str, Path | None] = {}
    for role in ROLES:
        named = given.get(role.key)
        if named is not None:
            if not named.is_file():
                raise Refused(f"{role.name}: {role.flag} names no file: {named}")
            if not named.name.lower().endswith(role.ends):
                raise Refused(f"{role.name}: {role.flag} names a file that does not end in {role.ends_text()}: {named}")
            found[role.key] = absolute(named)
            continue
        hits = candidates(role, files)
        if len(hits) == 1:
            found[role.key] = absolute(hits[0])
        elif not hits and role.optional:
            found[role.key] = None
        elif not hits:
            raise Refused(role.missing(folder))
        else:
            raise Refused(role.too_many(folder, hits))
    seen: dict[str, Role] = {}
    for role in ROLES:
        path = found[role.key]
        if path is None:
            continue
        other = seen.get(os.path.normcase(str(path)))
        if other is not None:
            raise Refused(
                f"one file for two roles, {other.name} and {role.name}: {path.name}; name each with its flag "
                f"({other.flag}, {role.flag})"
            )
        seen[os.path.normcase(str(path))] = role
    return found


def other_files(folder: Path, files: Mapping[str, Path | None]) -> tuple[str, ...]:
    """The names of the files at the folder's top level that no role took (step 6)."""
    taken = {os.path.normcase(str(path)) for path in files.values() if path is not None}
    return tuple(path.name for path in top_files(folder) if os.path.normcase(str(absolute(path))) not in taken)


# --------------------------------------------------------------------------- HYSYS and its markers


def marker_folders(root: Path, machine: str) -> list[Path]:
    """logs\\notes_<machine> and every other logs\\notes_* folder: the folders that the
    chain reads for markers before each HYSYS stage (run_case.py, Chain.marker_folders: the
    marker's own folder and its notes_* siblings)."""
    logs = root / "logs"
    folders = {logs / f"notes_{machine}"}
    if logs.is_dir():
        folders |= {path for path in logs.glob("notes_*") if path.is_dir()}
    return sorted(folders)


def standing_markers(root: Path, machine: str) -> list[Path]:
    """Every HYSYS_IN_USE_*.md in those folders, from the repository's root."""
    found = {path for folder in marker_folders(root, machine) if folder.is_dir() for path in folder.glob(MARKER_GLOB)}
    return sorted(path.relative_to(root) for path in found)


def hysys_running() -> bool:
    """Whether tasklist shows an AspenHysys.exe; OSError when its list cannot be read. A
    function of its own, so that the tests replace it."""
    command = ["tasklist", "/FI", f"IMAGENAME eq {HYSYS_IMAGE}", "/FO", "CSV", "/NH"]
    try:
        done = subprocess.run(command, capture_output=True, timeout=60, check=False)
    except subprocess.SubprocessError as error:
        raise OSError(f"tasklist: {type(error).__name__}") from None
    if done.returncode != 0:
        raise OSError(f"tasklist ended with exit {done.returncode}")
    rows = csv.reader(io.StringIO(done.stdout.decode("latin-1")))
    return any(row and row[0].strip().lower() == HYSYS_IMAGE.lower() for row in rows)


# --------------------------------------------------------------------------- the two lines


def compose(
    run_case: ModuleType,
    files: Mapping[str, Path | None],
    profile: Sequence[str],
    *,
    case: str,
    run_folder: Path,
    marker: Path,
    account: str | None,
    cards: Sequence[str],
) -> tuple[list[str], list[str]]:
    """Line 1 and line 2 (step 5), as the arguments of run_case.py."""
    stops = tuple(run_case.TEST_STOP_AFTER)
    if len(stops) != 1:
        raise Refused(f"{RUN_CASE}: TEST_STOP_AFTER names {len(stops)} stages; the helper takes a test's one stage")
    head = ["--kind", "test", "--case", case]
    for role in ROLES:
        path = files.get(role.key)
        if path is not None:
            head += [role.flag, str(path)]
    head += ["--run-folder", str(run_folder), "--marker", str(marker)]
    agents = ["--agents", "on", "--live-llm"]
    if cards:
        agents += ["--cards", ",".join(cards)]
    if account is not None:
        agents += ["--account", account]
    agents += ["--free-rounds", "on"]
    line1 = [*head, "--deadline-min", number(TEST_CHAIN_DEADLINE_MIN), *agents, "--stop-after", stops[0], *profile]
    line2 = [*head, "--deadline-min", number(run_case.TEST_SEARCH_DEADLINE_MIN), *agents, "--search-only", *profile]
    return line1, line2


_PLAIN = re.compile(r"[A-Za-z0-9_.:=+\\/-]+")
_FLAG = re.compile(r"--?[A-Za-z0-9][A-Za-z0-9-]*")
_QUOTES = "'‘’‚‛"


def ps_word(token: str) -> str:
    """One word of a PowerShell line: as it is where PowerShell passes it unchanged, else in
    single quotes (a literal string; a quote inside it doubled)."""
    if _PLAIN.fullmatch(token) and (not token.startswith("-") or _FLAG.fullmatch(token)):
        return token
    return "'" + "".join(char * 2 if char in _QUOTES else char for char in token) + "'"


def ps_line(argv: Sequence[str]) -> str:
    """A command as one line that can be pasted into PowerShell; a quoted program takes the
    call operator."""
    words = [ps_word(token) for token in argv]
    call = "& " if words and words[0] != argv[0] else ""
    return call + " ".join(words)


# --------------------------------------------------------------------------- steps 1 to 5


def prepare(args: argparse.Namespace, root: Path) -> Plan:
    """The checks of steps 1 to 4, the console's check of step 6 where lines are to start,
    and the two lines of step 5; Refused stops the helper."""
    if not (root / RUN_CASE).is_file():
        raise Refused(f"no {RUN_CASE} in {root}: start the helper from the repository's root")
    reason = python_refusal(root)
    if reason is not None:
        raise Refused(
            f"{reason}: start the helper with the checkout's own Python, {OWN_PYTHON}, from the repository's "
            "root (the chain and each of its stages run with the Python that starts it)"
        )
    try:
        run_case = load_run_case(root)
    except Exception as error:  # noqa: BLE001 - any failure to load is a stop before any line
        raise Refused(f"{RUN_CASE} cannot be loaded ({type(error).__name__}: {error})") from None
    if not run_case.CASE_LABEL.fullmatch(args.case):
        raise Refused("--case is not a label that the chain takes (letters, digits, '.', '_', '-'; run_case.CASE_LABEL)")
    if args.account is not None and not run_case.CASE_LABEL.fullmatch(args.account):
        raise Refused("--account is not a label that the chain takes (letters, digits, '.', '_', '-'; never an address)")
    if args.attempt < 1:
        raise Refused("--attempt counts from 1")
    profile = profile_flags(root)

    files = find_inputs(args.inputs, {role.key: getattr(args, role.key) for role in ROLES})

    run_folder = Path("runs") / RUN_FOLDER.format(case=args.case, attempt=args.attempt)
    where = root / run_folder
    if args.step == "search":
        if not where.is_dir():
            raise Refused(f"{run_folder} does not exist: --step search runs the search of an attempt whose line 1 ran there")
    elif where.exists() and (not where.is_dir() or any(where.iterdir())):
        raise Refused(f"{run_folder}: {USED}")

    notes = Path("logs") / f"notes_{args.machine}"
    standing = standing_markers(root, args.machine)
    if standing:
        raise Refused(
            f"a HYSYS marker stands ({', '.join(str(path) for path in standing)}): no line starts while one stands "
            "(a stop at the chain's first HYSYS stage would count as an attempt)"
        )
    try:
        running = hysys_running()
    except OSError as error:
        raise Refused(f"the process list cannot be read ({error}): no line starts while it is not known whether an {HYSYS_IMAGE} runs") from None
    if running:
        raise Refused(f"tasklist shows an {HYSYS_IMAGE}: no line starts while one runs (a stop at the chain's first HYSYS stage would count as an attempt)")
    if not args.print_only and not console_attached():
        raise Refused(
            "the helper's input or output is not the console (a pipe or a file: |, >, 2>&1, Tee-Object): start it on "
            "its own in a PowerShell window; each line runs with the console passed through, and Windows PowerShell "
            "may end a piped command's whole process tree at a Ctrl+C, the chain's before it writes its records"
        )

    lines = compose(
        run_case,
        files,
        profile,
        case=args.case,
        run_folder=run_folder,
        marker=notes / MARKER,
        account=args.account,
        cards=PROFILE_CARDS,
    )
    for at, line in enumerate(lines, start=1):
        try:
            run_case.parse(line)
        except SystemExit:
            raise Refused(f"the chain's own parser refuses line {at} as composed (its message is above)") from None
    if not args.print_only:
        (root / notes).mkdir(parents=True, exist_ok=True)
    return Plan(
        lines=lines,
        run_folder=run_folder,
        marker=notes / MARKER,
        freeze_tag=run_case.FREEZE_TAG,
        inputs=absolute(args.inputs),
        files=files,
        others=other_files(args.inputs, files),
    )


# --------------------------------------------------------------------------- steps 6 and 7


def role_lines(plan: Plan) -> list[str]:
    """Which file took each role, and the names of the folder's other top-level files (step
    6): printed before anything starts."""
    lines = []
    for role in ROLES:
        path = plan.files.get(role.key)
        lines.append(f"{role.name}: {path}" if path is not None else f"{role.name}: none (the lines carry no {role.flag})")
    others = ", ".join(plan.others) if plan.others else "none"
    lines.append(f"other files at the top level of {plan.inputs}, which no role took: {others}")
    return lines


def git_text(root: Path, args: Sequence[str]) -> str | None:
    """The output of one git command in the checkout, or None where it fails."""
    try:
        done = subprocess.run(["git", *args], cwd=root, capture_output=True, timeout=60, check=False)
    except (OSError, subprocess.SubprocessError):
        return None
    return done.stdout.decode("utf-8", "replace") if done.returncode == 0 else None


def facts(root: Path, tag: str) -> list[str]:
    """The commit of HEAD, the commit of the freeze tag, and the number of lines of git
    status --porcelain (step 6): facts that refuse nothing."""
    head = git_text(root, ["rev-parse", "HEAD"])
    tagged = git_text(root, ["rev-parse", "-q", "--verify", f"refs/tags/{tag}^{{commit}}"])
    status = git_text(root, ["status", "--porcelain"])
    if head is None:
        tag_text = "not read (git)"
    else:
        tag_text = tagged.strip() if tagged and tagged.strip() else "not found"
    count = "not read (git)" if status is None else f"{sum(1 for line in status.splitlines() if line.strip())} lines"
    return [
        f"HEAD: {head.strip() if head and head.strip() else 'not read (git)'}",
        f"tag {tag}: {tag_text}",
        f"git status --porcelain: {count}",
    ]


def utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def run_line(argv: Sequence[str], root: Path) -> tuple[int, bool]:
    """Start one line with this Python, with the console passed through, and wait for its own
    end: its exit code, and whether a Ctrl+C came. A Ctrl+C reaches the chain itself, which
    ends its child and writes its records; the helper keeps waiting and never ends the chain
    (on Windows the wait ends only with the chain anyway)."""
    interrupted = False
    child = subprocess.Popen(list(argv), cwd=root)
    while True:
        try:
            return child.wait(), interrupted
        except KeyboardInterrupt:
            interrupted = True


def exit_code(code: int) -> int:
    """A line's exit code as this process returns it: a Windows code of 2**31 or more (an
    interrupted chain's 0xC000013A) as the same 32 bits, signed, as PowerShell shows it."""
    return code - 2**32 if code >= 2**31 else code


def parse(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog=r"python tools\sprint\start_test.py",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--case", required=True, metavar="LABEL")
    parser.add_argument("--inputs", type=Path, required=True, metavar="FOLDER")
    parser.add_argument("--machine", choices=MACHINES, required=True)
    parser.add_argument("--attempt", type=int, default=1, metavar="N")
    parser.add_argument("--step", choices=STEPS, default="both")
    parser.add_argument("--account", default=None, metavar="LABEL")
    parser.add_argument("--print-only", action="store_true")
    for role in ROLES:
        parser.add_argument(role.flag, dest=role.key, type=Path, default=None, metavar="FILE")
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse(argv)
    root = Path.cwd()
    try:
        plan = prepare(args, root)
    except Refused as error:
        print(f"start_test: refused (exit {REFUSED}): {error}", file=sys.stderr, flush=True)
        return REFUSED
    commands = {at: [sys.executable, str(RUN_CASE), *line] for at, line in enumerate(plan.lines, start=1)}
    if args.print_only:
        print("start_test: --print-only: the checks passed; nothing starts.", flush=True)
        for line in role_lines(plan):
            print(f"start_test: {line}", flush=True)
        for at, command in commands.items():
            print(f"start_test: line {at}, {LINE_NAMES[at]}:", flush=True)
            print(ps_line(command), flush=True)
        return 0
    for line in [*role_lines(plan), *facts(root, plan.freeze_tag)]:
        print(f"start_test: {line}", flush=True)
    steps = STEP_LINES[args.step]
    code = REFUSED
    for at in steps:
        print(f"start_test: line {at}, {LINE_NAMES[at]}, starts at {utc()}:", flush=True)
        print(ps_line(commands[at]), flush=True)
        try:
            code, interrupted = run_line(commands[at], root)
        except OSError as error:
            print(f"start_test: line {at} could not be started ({type(error).__name__}: {error})", file=sys.stderr, flush=True)
            return REFUSED
        print(f"start_test: line {at} ended with exit {code} at {utc()}", flush=True)
        if interrupted:
            print(INTERRUPTED.format(at=at), flush=True)
        if code != 0 or interrupted:
            if at != steps[-1]:
                why = "a Ctrl+C came" if interrupted else f"line {at} did not end with exit 0"
                print(f"start_test: line {steps[-1]} does not start: {why}", flush=True)
            break
    return exit_code(code)


if __name__ == "__main__":
    raise SystemExit(main())
