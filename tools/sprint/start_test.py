r"""The start of a held-out test: one PowerShell command on one folder of the test's files.

    .venv\Scripts\python.exe tools\sprint\start_test.py --case LABEL --inputs FOLDER
        --machine {A,B,C} [--attempt N] [--step {both,chain,search}] [--account LABEL]
        [--print-only] [--image FILE] [--workbook FILE] [--answers FILE]
        [--source-sheet FILE] [--reactions FILE]

Stream A-S3, on the advising session's order of 5 December, about 17:00 UTC (amendment
180), and its correction of about 17:50 UTC. Haochen starts every recorded test himself,
by hand, in PowerShell, on any of the three machines: he puts the test's files into one
folder and runs this command, as the fork's first tool runs on a drawing. Without it a
test takes two long lines of tools/sprint/run_case.py with about twenty flags each, where a
typing mistake can cost an attempt. The helper writes those two lines from the files'
roles and from the code's own constants, and runs them. Every rule of a test's run stays
the chain's: the chain checks each line again. Run it once with --print-only first: it
shows which file took each role, the environment of the two lines and both lines, and
starts nothing.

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
3. The run folder is runs\a_test_LABEL_aN on machine A, runs\new_test_LABEL_aN on
   machine B and runs\c_test_LABEL_aN on machine C (N is --attempt, 1 unless given;
   RUN_FOLDERS: rule 15 of RULES.md walls runs\new_test_* on machine B and runs\c_test*
   on machine C by their names, and the stop time's amendment adds runs\a_test* on machine
   A). For --step both or chain it must not exist or be empty, else the helper stops (exit
   2: "this run folder is used: an attempt was started there"). For --step search it must
   exist.
4. The working tree: git status (--porcelain -z --untracked-files=all, with no optional
   lock, so that git writes nothing) may show one path only, the protected file
   tools\hysys_probes\results\probe16_cs4_oracle.hsc of a main checkout, untracked, or
   none. Any other path stops the helper (exit 2), and so does a status that cannot be
   read: the message gives how many paths of each kind stand there (untracked, modified,
   added and so on), never a path, which may be a test's file (status_refusal).
5. The marker is logs\notes_M\HYSYS_IN_USE_test.md (M is --machine). The helper stops
   (exit 2) while a HYSYS_IN_USE_*.md lies in logs\notes_M or in another logs\notes_*
   folder (the folders that the chain reads before each HYSYS stage: run_case.py,
   Chain.marker_folders), while tasklist shows an AspenHysys.exe, or when tasklist cannot
   be read (hysys_running): a stop at the chain's first HYSYS stage would count as an
   attempt. Then it makes the folder logs\notes_M where it is missing.
6. Line 1, the chain to the accepted base:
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
7. It prints which file took each role ("none" for a reaction sheet that is not there)
   and, by name, the files of the folder's top level that no role took. Then the commit
   of HEAD, the commit of the tag test-freeze where the tag exists, the number of lines
   of git status --porcelain, and the names of the variables of step 8 that this window
   holds (never a value), as facts that refuse nothing. Then it prints line 1 in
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
8. With --print-only it makes the checks of steps 1 to 5 (and makes no folder), prints
   which file took each role, then the environment of the two lines as the code reads it,
   and both lines, and starts nothing. The environment (environment): a sentence for each
   variable, with the one PowerShell line that this window takes before the lines start,
   or with no line where the chain sets the variable itself or the window keeps it (the
   model account). The live switch and the model
   client's time limit are named as run_case.py names them (LIVE_ENV, CLIENT_TIMEOUT_ENV),
   and their children as it lists them. The chain sets the live switch itself, and the
   time limit itself for its children of CLIENT_TIMEOUT_AGENTS; every other child keeps the
   window's limit, else .env's, else the code's own default (sketch2sim/config.py,
   load_dotenv: a variable that a process holds wins over .env's), and a test's lines set
   no S2S_ variable (amendment 70, 70.2, item 8, and 70.3, item 1): so the window holds
   none. Each setting that sketch2sim/config.py reads without the S2S_ prefix gets its own
   line, and the model account's variables that sketch2sim/llm.py reads a sentence (both
   lists read with ast: nothing of either file runs). .env is checked by hand, since the
   helper never reads it. Last, the names of those variables that this window holds now
   (held_names; never a value).
9. It writes no file of its own: the chain takes only a new or empty run folder.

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
"""The record check, whose profile numbers the lines carry (step 6), read with ast."""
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
RUN_FOLDERS = {"A": "a_test_{case}_a{attempt}", "B": "new_test_{case}_a{attempt}", "C": "c_test_{case}_a{attempt}"}
"""Each machine's run folder in runs (step 3; the correction of about 17:50 UTC, item 1):
rule 15 of RULES.md walls a test's run folder by its name, runs\\new_test_* on machine B and
runs\\c_test* on machine C, and the stop time's amendment adds runs\\a_test* on machine A."""
MACHINES = tuple(RUN_FOLDERS)
STEPS = ("both", "chain", "search")
STEP_LINES = {"both": (1, 2), "chain": (1,), "search": (2,)}
LINE_NAMES = {1: "the chain to the accepted base", 2: "the search"}
PROTECTED = "tools/hysys_probes/results/probe16_cs4_oracle.hsc"
"""The one path that the working tree may hold before a line starts (step 4; the
correction's item 3), as git status names it: the protected file of a main checkout, which
is untracked there."""
STATUS_ARGS = ("--no-optional-locks", "status", "--porcelain", "-z", "--untracked-files=all")
"""git status as step 4 reads it: each path in full, never quoted (-z), and each untracked
file by itself, never only the folder that holds it (--untracked-files=all); with no
optional lock, so that git neither takes the index's lock nor writes the index."""
FACT_STATUS_ARGS = ("--no-optional-locks", "status", "--porcelain")
"""git status as the facts of step 7 count its lines, with no optional lock as well."""
UNMERGED = ("DD", "AU", "UD", "UA", "DU", "AA", "UU")
"""The two letters of an unmerged path in git status --porcelain."""
KIND_LETTERS = {"M": "modified", "T": "type changed", "A": "added", "D": "deleted", "R": "renamed", "C": "copied"}
"""The kind of a path in git status --porcelain by its first letter that is no space."""
KINDS = ("untracked", "modified", "type changed", "added", "deleted", "renamed", "copied", "unmerged", "ignored", "other")
"""The kinds in the order that a refusal gives them."""
ENV_PREFIX = "S2S_"
"""The prefix of the pipeline's settings that sketch2sim/config.py reads from its process's
environment, else from .env (step 8); a few it reads without it (setting_names)."""
CONFIG = Path("sketch2sim") / "config.py"
"""The pipeline's settings (step 8): the names that its _env_ readers take, read with ast."""
CLIENT = Path("sketch2sim") / "llm.py"
"""The model client (step 8): the model account's variables that it reads, read with ast."""
ACCOUNT = re.compile(r"OPENAI_[A-Z0-9_]+")
"""The name of a variable of the model account, as sketch2sim/llm.py writes it."""
HELD = "variables of this window that a test's window holds none of (names only): {names}"
"""The names of the variables of step 8 that the window holds (step 7 and step 8)."""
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
    """What the checks of steps 1 to 5 leave: the two lines (the arguments of run_case.py),
    the run folder and the marker (both from the repository's root), the freeze tag, the
    test's folder, each role's file, the names of the folder's other top-level files, and,
    with --print-only, the environment of the two lines (step 8; empty otherwise)."""

    lines: tuple[list[str], list[str]]
    run_folder: Path
    marker: Path
    freeze_tag: str
    inputs: Path
    files: Mapping[str, Path | None]
    others: tuple[str, ...]
    environment: tuple[tuple[str, str | None], ...]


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
    (step 7). A function of its own, so that the tests replace it."""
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
    """The names of the files at the folder's top level that no role took (step 7)."""
    taken = {os.path.normcase(str(path)) for path in files.values() if path is not None}
    return tuple(path.name for path in top_files(folder) if os.path.normcase(str(absolute(path))) not in taken)


# --------------------------------------------------------------------------- the working tree


def status_entries(text: str) -> list[tuple[str, str]]:
    """The entries of git status --porcelain -z: each one's two letters and its path. The
    second path of a rename or a copy, the one it came from, is no entry of its own."""
    entries: list[tuple[str, str]] = []
    fields = iter(text.split("\0"))
    for field in fields:
        if not field:
            continue
        code, path = field[:2], field[3:]
        entries.append((code, path))
        if "R" in code or "C" in code:
            next(fields, None)
    return entries


def status_kind(code: str) -> str:
    """The kind of one path of git status --porcelain, from its two letters."""
    if code == "??":
        return "untracked"
    if code == "!!":
        return "ignored"
    if code in UNMERGED:
        return "unmerged"
    for letter in code:
        if letter in KIND_LETTERS:
            return KIND_LETTERS[letter]
    return "other"


def status_refusal(root: Path) -> str | None:
    """Why the working tree stops the helper, or None (step 4): git status may show the
    protected file of a main checkout, untracked, and nothing else. The message gives how
    many paths of each kind stand there and never a path, which may be a test's file."""
    text = git_text(root, STATUS_ARGS)
    if text is None:
        return "git status cannot be read: no line starts while it is not known what the working tree holds"
    counts = dict.fromkeys(KINDS, 0)
    for code, path in status_entries(text):
        if code == "??" and path.casefold() == PROTECTED.casefold():
            continue
        counts[status_kind(code)] += 1
    found = [f"{count} {kind} path{'' if count == 1 else 's'}" for kind, count in counts.items() if count]
    if not found:
        return None
    shown = PROTECTED.replace("/", "\\")
    return (
        f"git status shows {', '.join(found)} in the working tree (the helper names no path): no line starts while "
        f"it holds any path but {shown}, the protected file of a main checkout, untracked"
    )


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
    """Line 1 and line 2 (step 6), as the arguments of run_case.py."""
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


# --------------------------------------------------------------------------- the environment of the two lines


def in_words(names: Sequence[str]) -> str:
    """Names as a sentence lists them: "a", "a and b", "a, b and c"."""
    names = [str(name) for name in names]
    return ", ".join(names[:-1]) + " and " + names[-1] if len(names) > 1 else "".join(names)


def setting_names(root: Path) -> tuple[str, ...]:
    """The variables that sketch2sim/config.py reads: the first argument of each call of its
    _env_ readers, read with ast (nothing of the file runs, and .env is not read)."""
    path = root / CONFIG
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    found = {
        node.args[0].value
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id.startswith("_env_")
        and node.args
        and isinstance(node.args[0], ast.Constant)
        and isinstance(node.args[0].value, str)
    }
    return tuple(sorted(found))


def account_names(root: Path) -> tuple[str, ...]:
    """The model account's variables that sketch2sim/llm.py reads (each string of the file
    that is such a name as a whole), read with ast."""
    path = root / CLIENT
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    found = {
        node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and ACCOUNT.fullmatch(node.value)
    }
    return tuple(sorted(found))


def unprefixed(settings: Sequence[str]) -> list[str]:
    """The settings that config.py reads without the S2S_ prefix."""
    return [name for name in settings if not name.upper().startswith(ENV_PREFIX)]


def environment(
    run_case: ModuleType, settings: Sequence[str], account: Sequence[str]
) -> tuple[tuple[str, str | None], ...]:
    """The environment of the two lines as the code reads it (step 8): for each variable a
    sentence, and the one PowerShell line that this window takes before the lines start, or
    None where the chain sets the variable itself or the window keeps it. The names are
    run_case's own, config.py's (``settings``) and llm.py's (``account``)."""
    try:
        live, limit = str(run_case.LIVE_ENV), str(run_case.CLIENT_TIMEOUT_ENV)
        live_children, agent_children = in_words(run_case.LIVE_CHILDREN), in_words(run_case.AGENT_CHILDREN)
        limit_children = in_words(list(run_case.CLIENT_TIMEOUT_AGENTS))
    except (AttributeError, TypeError) as error:
        raise Refused(f"{RUN_CASE} does not name the environment of its children as the helper reads it ({error})") from None
    variables: list[tuple[str, str | None]] = [
        (
            f"{live}, the live switch: the chain sets it itself, from --live-llm, for {live_children} "
            f"({agent_children} with --agents on, which both lines give), and takes it from every other child; this "
            "window needs no line for it",
            None,
        ),
        (
            f"{limit}, the model client's time limit: the chain sets it itself, from the harness's pin, for "
            f"{limit_children}; every other child (the fork and the loop among them) keeps this window's, else .env's, "
            "else the code's own default, and a test's lines set none, so this window holds none",
            f"Remove-Item Env:{limit} -ErrorAction SilentlyContinue",
        ),
        (
            f"every other {ENV_PREFIX} variable (the models, their limits and the like): a test takes none from this "
            "window (what the chain needs, it sets for its children itself, S2S_HYSYS_KEEP_OPEN among them), so this "
            "window holds none",
            f"Get-ChildItem Env:{ENV_PREFIX}* | Remove-Item",
        ),
    ]
    for name in unprefixed(settings):
        variables.append(
            (
                f"{name}, which {CONFIG.as_posix()} reads without the {ENV_PREFIX} prefix: a test takes none from this "
                "window, so this window holds none",
                f"Remove-Item Env:{name} -ErrorAction SilentlyContinue",
            )
        )
    if account:
        variables.append(
            (
                f"{in_words(account)}, the model account's, which {CLIENT.as_posix()} reads: the lines take them from "
                "this window, else from .env, as every live run does (the key always, the others where they are set); "
                "the helper reads none of them, and no line",
                None,
            )
        )
    variables.append(
        (
            f".env: the code takes from it each variable that its own process does not hold ({CONFIG.as_posix()}, "
            "load_dotenv), so a variable that the chain takes from a child may come back from it; the helper never "
            f"reads .env, so its lines for the variables above are checked by hand ({ENV_PREFIX}: amendment 70, 70.3, "
            "item 1)",
            None,
        )
    )
    return tuple(variables)


def held_names(root: Path, environ: Mapping[str, str] | None = None) -> list[str]:
    """The names of the variables of step 8 that this process holds, as the window gave them
    and as the lines would inherit them: every S2S_ variable and each setting that config.py
    reads without the prefix; never a value. A fact that refuses nothing: where config.py
    cannot be read, the S2S_ variables alone."""
    environ = os.environ if environ is None else environ
    try:
        others = {name.upper() for name in unprefixed(setting_names(root))}
    except (OSError, SyntaxError, ValueError):
        others = set()
    return sorted(name for name in environ if name.upper().startswith(ENV_PREFIX) or name.upper() in others)


def held_line(root: Path) -> str:
    """The fact of held_names, as the helper prints it."""
    return HELD.format(names=", ".join(held_names(root)) or "none")


# --------------------------------------------------------------------------- steps 1 to 6


def prepare(args: argparse.Namespace, root: Path) -> Plan:
    """The checks of steps 1 to 5, the console's check of step 7 where lines are to start,
    the two lines of step 6 and, with --print-only, their environment (step 8); Refused
    stops the helper."""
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

    run_folder = Path("runs") / RUN_FOLDERS[args.machine].format(case=args.case, attempt=args.attempt)
    where = root / run_folder
    if args.step == "search":
        if not where.is_dir():
            raise Refused(f"{run_folder} does not exist: --step search runs the search of an attempt whose line 1 ran there")
    elif where.exists() and (not where.is_dir() or any(where.iterdir())):
        raise Refused(f"{run_folder}: {USED}")

    reason = status_refusal(root)
    if reason is not None:
        raise Refused(reason)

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
    variables: tuple[tuple[str, str | None], ...] = ()
    if args.print_only:
        try:
            settings, account = setting_names(root), account_names(root)
        except (OSError, SyntaxError, ValueError) as error:
            raise Refused(
                f"{CONFIG} or {CLIENT} cannot be read for the environment of the two lines ({type(error).__name__})"
            ) from None
        variables = environment(run_case, settings, account)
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
        environment=variables,
    )


# --------------------------------------------------------------------------- steps 7 and 8


def role_lines(plan: Plan) -> list[str]:
    """Which file took each role, and the names of the folder's other top-level files (step
    7): printed before anything starts."""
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
    status --porcelain (step 7): facts that refuse nothing (held_line follows them)."""
    head = git_text(root, ["rev-parse", "HEAD"])
    tagged = git_text(root, ["rev-parse", "-q", "--verify", f"refs/tags/{tag}^{{commit}}"])
    status = git_text(root, FACT_STATUS_ARGS)
    if head is None:
        tag_text = "not read (git)"
    else:
        tag_text = tagged.strip() if tagged and tagged.strip() else "not found"
    shown = None if status is None else sum(1 for line in status.splitlines() if line.strip())
    count = "not read (git)" if shown is None else f"{shown} line{'' if shown == 1 else 's'}"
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
        print("start_test: the environment of the two lines, as the code reads it:", flush=True)
        for sentence, line in plan.environment:
            print(f"start_test: {sentence}{':' if line is not None else ''}", flush=True)
            if line is not None:
                print(line, flush=True)
        print(f"start_test: {held_line(root)}", flush=True)
        for at, command in commands.items():
            print(f"start_test: line {at}, {LINE_NAMES[at]}:", flush=True)
            print(ps_line(command), flush=True)
        return 0
    for line in [*role_lines(plan), *facts(root, plan.freeze_tag), held_line(root)]:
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
