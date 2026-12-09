"""Start a held-out test: one PowerShell command on one folder of the test's files."""

from __future__ import annotations

import argparse
import ast
import importlib.util
import os
import platform
import re
import signal
import subprocess
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from types import ModuleType
from typing import Any

RUN_CASE = Path("tools") / "sprint" / "run_case.py"
RECORD_CHECK = Path("sketch2sim") / "optim" / "record_check.py"
TEST_CHAIN_DEADLINE_MIN = 460.0
PROFILE_CARDS: tuple[str, ...] = ("basis", "reviewer")
NEVER_CARDS = ("a1",)
MAX_ATTEMPTS = 3
COMMIT_ID = re.compile(r"[0-9a-fA-F]{7,40}")
NO_TAG = "the tag {tag} does not exist: no frozen test starts before it; or this clone has not fetched it: git fetch --tags"
NOT_AFTER_TAG = "the commit that --head names ({named}) is not the commit of the tag {tag} ({tagged}) or a later commit of its history"
SHALLOW = "this checkout is shallow: fetch its full history, then start again"
ANCESTRY_FAILED = (
    "git merge-base --is-ancestor failed (exit {code}): no line starts while it is not known whether the commit "
    "follows the tag"
)
MAIN_CHECKOUT = (
    "this folder is no full clone (its .git is not a folder): a test starts from a full clone, not from a linked "
    "worktree and not from a folder without .git"
)
FOREIGN_ENV = (
    "GIT_DIR",
    "GIT_WORK_TREE",
    "GIT_INDEX_FILE",
    "GIT_COMMON_DIR",
    "GIT_OBJECT_DIRECTORY",
    "GIT_ALTERNATE_OBJECT_DIRECTORIES",
    "GIT_CEILING_DIRECTORIES",
    "GIT_CONFIG_PARAMETERS",
    "GIT_CONFIG_COUNT",
    "PYTHONHOME",
    "PYTHONPATH",
    "PYTHONINSPECT",
    "PYTHONSAFEPATH",
    "PYTHONWARNINGS",
    "PYTHONOPTIMIZE",
    "PYTHONNOUSERSITE",
    "PYTHONUSERBASE",
)
OWN_GIT_DROPS = frozenset(name for name in FOREIGN_ENV if name.startswith("GIT_"))
ACCOUNT_SETTINGS = ("OPENAI_BASE_URL", "OPENAI_ORG_ID", "OPENAI_PROJECT_ID")
ACCOUNT_HELD = "the model account's variables beside the key that this window holds (names only): {names}"
KEY_BOTH = (
    "this window holds OPENAI_API_KEY and the root's .env sets it too: the window's key wins over the file's (a "
    "variable that the process holds wins: sketch2sim/config.py, load_dotenv)"
)
ATTEMPT = "attempt {attempt} of at most {most}: count the attempts of this test over all machines by hand"
MARKER_HAND = (
    "check by hand that no HYSYS runs and that no other run uses this machine; then delete the stale marker file "
    "by hand (RULES.md, section 5)"
)
MISSING_LEVEL = "where level.json is missing (exit 1), the attempt counts (96.6, item 1)"
KEY_ATTEMPT = (
    "the key attempt of {folder}\\level.json says whether this attempt counts; " + MISSING_LEVEL + "; a new attempt "
    "takes --attempt {next} and a new folder"
)
LAST_ATTEMPT = (
    "the key attempt of {folder}\\level.json says whether this attempt counts; " + MISSING_LEVEL + "; it was attempt "
    "{most} of at most {most}"
)
SAME_COPY = "run it from the root of the same copy"
LEVEL_FILE = "level.json"
END_LINE = "the run folder: {folder}; its {level_file}: {level} ({there}); this helper ends with exit {code}"
PROTECTED_NAMES: tuple[str, ...] = ("probe11_cs4_oracle.hsc", "probe16_cs4_oracle.hsc")
ENV_FILE = ".env"
KEY_ENV = "OPENAI_API_KEY"
PACKAGE = "sketch2sim"
PROFILE_KEYS: tuple[tuple[str, str], ...] = (
    ("--solve-budget", "optimizer.solve_budget"),
    ("--morris-r", "optimizer.morris_r"),
    ("--backbone-evals", "optimizer.backbone_evals_per_run"),
)
RUN_FOLDERS = {"A": "a_test_{case}_a{attempt}", "B": "new_test_{case}_a{attempt}", "C": "c_test_{case}_a{attempt}"}
MACHINES = tuple(RUN_FOLDERS)
STEPS = ("both", "chain", "search")
STEP_LINES = {"both": (1, 2), "chain": (1,), "search": (2,)}
LINE_NAMES = {1: "the chain to the accepted base", 2: "the search"}
PROTECTED = "tools/hysys_probes/results/probe16_cs4_oracle.hsc"
STATUS_ARGS = ("--no-optional-locks", "status", "--porcelain", "-z", "--untracked-files=all")
FACT_STATUS_ARGS = ("--no-optional-locks", "status", "--porcelain")
UNMERGED = ("DD", "AU", "UD", "UA", "DU", "AA", "UU")
KIND_LETTERS = {"M": "modified", "T": "type changed", "A": "added", "D": "deleted", "R": "renamed", "C": "copied"}
KINDS = ("untracked", "modified", "type changed", "added", "deleted", "renamed", "copied", "unmerged", "ignored", "other")
ENV_PREFIX = "S2S_"
CONFIG = Path("sketch2sim") / "config.py"
CLIENT = Path("sketch2sim") / "llm.py"
ACCOUNT = re.compile(r"OPENAI_[A-Z0-9_]+")
HELD = "variables of this window that a test's window holds none of (names only): {names}"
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
    pass


@dataclass(frozen=True)
class Role:
    key: str
    flag: str
    name: str
    ends: tuple[str, ...]
    exact: str | None = None
    word: str | None = None
    optional: bool = False

    def ends_text(self) -> str:
        return ", ".join(self.ends[:-1]) + " or " + self.ends[-1] if len(self.ends) > 1 else self.ends[0]

    def ending(self) -> str:
        extra = f" (a name that starts with {LOCK_FILE_START} does not count)" if self.key == "workbook" else ""
        return f"ending in {self.ends_text()}{extra}"

    def missing(self, folder: Path) -> str:
        if self.word is None:
            what = f"no file {self.ending()}"
        else:
            what = f"no {self.exact} and no .json file whose name holds {self.word!r}"
        return f"{self.name}: {what} in {folder}; put one there, or name it with {self.flag}"

    def too_many(self, folder: Path, hits: Sequence[Path]) -> str:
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


@dataclass(frozen=True)
class Plan:
    lines: tuple[list[str], list[str]]
    run_folder: Path
    marker: Path
    freeze_tag: str
    inputs: Path
    files: Mapping[str, Path | None]
    others: tuple[str, ...]
    environment: tuple[tuple[str, str | None], ...]
    head: str | None = None
    tagged: str | None = None
    deferred: tuple[str, ...] = ()
    key_both: bool = False


def load_run_case(root: Path) -> ModuleType:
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
    value = float(value)
    return str(int(value)) if value.is_integer() else repr(value)


def same_path(one: Path, other: Path) -> bool:
    try:
        return os.path.samefile(one, other)
    except OSError:
        return False


def python_refusal(root: Path) -> str | None:
    own = root / OWN_VENV
    if not own.is_dir():
        return f"this checkout has no {OWN_VENV} folder ({own})"
    if sys.prefix == sys.base_prefix:
        return f"this Python is no virtual environment's ({sys.executable})"
    if not same_path(Path(sys.prefix), own):
        return f"this Python is not the checkout's {OWN_VENV} ({sys.executable})"
    return None


def package_file() -> Path | None:
    where = getattr(sys.modules.get(PACKAGE), "__file__", None)
    return Path(where) if isinstance(where, str) and where else None


def package_refusal(root: Path, where: Path | None) -> str | None:
    if where is None:
        return (
            f"the package {PACKAGE} is not loaded with {RUN_CASE}: no line starts while it is not known which folder's "
            f"{PACKAGE} the lines would run"
        )
    try:
        inside = Path(os.path.normcase(where.resolve())).is_relative_to(Path(os.path.normcase(root.resolve())))
    except (OSError, ValueError):
        inside = False
    if inside:
        return None
    return (
        f"the package {PACKAGE} that {RUN_CASE} loaded lies at {where}, not under this root ({root}): the lines would "
        f"run that folder's code. Give this copy its own {OWN_VENV}, made in this folder, then start the helper again"
    )


def console_attached(streams: Sequence[Any] | None = None) -> bool:
    streams = (sys.stdin, sys.stdout, sys.stderr) if streams is None else streams
    try:
        return all(stream is not None and stream.isatty() for stream in streams)
    except (AttributeError, OSError, ValueError):
        return False


def absolute(path: Path) -> Path:
    return Path(os.path.abspath(path))


def top_files(folder: Path) -> list[Path]:
    return sorted((path for path in folder.iterdir() if path.is_file()), key=lambda path: path.name.lower())


def candidates(role: Role, files: Sequence[Path]) -> list[Path]:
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
    taken = {os.path.normcase(str(path)) for path in files.values() if path is not None}
    return tuple(path.name for path in top_files(folder) if os.path.normcase(str(absolute(path))) not in taken)


def status_entries(text: str) -> list[tuple[str, str]]:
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


def protected_refusal(root: Path) -> str | None:
    tools = root / "tools"
    home = PROTECTED.rsplit("/", 1)[0].replace("/", "\\")
    folders: set[str] = set()
    for name in PROTECTED_NAMES:
        try:
            found = sorted(tools.glob(f"*/results/{name}"))
        except OSError as error:
            return (
                f"the protected cases cannot be looked for under {tools} ({type(error).__name__}): no line starts while "
                "it is not known that the chain's light gates find them"
            )
        if len(found) != 1:
            return (
                f"the protected case {name} is found {len(found)} time{'' if len(found) == 1 else 's'} in a results "
                f"folder one level under {tools}, not once: the chain's light gates would refuse it, and the attempt "
                f"would count. Copy it from this machine's main checkout into the same path ({home}\\{name}), keep no "
                "other copy under tools, then start the helper again"
            )
        folders.add(os.path.normcase(str(found[0].parent)))
    if len(folders) != 1:
        return (
            f"the protected cases lie in {len(folders)} folders under {tools}, not one: the chain's light gates would "
            f"refuse them, and the attempt would count. Keep both in {home} alone, then start the helper again"
        )
    return None


def rev(root: Path, args: Sequence[str]) -> str | None:
    text = git_text(root, args)
    text = text.strip() if text else ""
    return text or None


def commit_check(root: Path, tag: str, wanted: str | None) -> tuple[str | None, str | None, str | None]:
    head = rev(root, ["rev-parse", "HEAD"])
    tagged = rev(root, ["rev-parse", "-q", "--verify", f"refs/tags/{tag}^{{commit}}"])
    if head is None:
        return "HEAD cannot be read (git): no line starts while its commit is not known", None, tagged
    if tagged is None:
        return NO_TAG.format(tag=tag), head, None
    if wanted is None:
        if head == tagged:
            return None, head, tagged
        return (
            f"HEAD is {head}, not the commit of the tag {tag} ({tagged}): a test starts from the tag's commit, or "
            "from a later commit that Haochen has ruled, named with --head",
            head,
            tagged,
        )
    named = rev(root, ["rev-parse", "-q", "--verify", f"{wanted}^{{commit}}"])
    if named is None:
        return f"--head names no commit of this checkout, or more than one: {wanted}", head, tagged
    if not named.startswith(wanted.lower()):
        return (
            f"--head {wanted} does not begin the id of the commit that git reads from it ({named}: git reads a "
            "branch or a tag of that name first, and a tag object's id as its commit): give the commit's own id",
            head,
            tagged,
        )
    if head != named:
        return f"HEAD is {head}, not the commit that --head names ({named})", head, tagged
    after = git_exit(root, ["merge-base", "--is-ancestor", tagged, named])
    if after == 0:
        return None, head, tagged
    if after == 1:
        reason = NOT_AFTER_TAG.format(named=named, tag=tag, tagged=tagged)
        if (git_text(root, ["rev-parse", "--is-shallow-repository"]) or "").strip() == "true":
            reason += f"; {SHALLOW}"
        return reason, head, tagged
    return ANCESTRY_FAILED.format(code="none" if after is None else after), head, tagged


def marker_folders(root: Path, machine: str) -> list[Path]:
    logs = root / "logs"
    folders = {logs / f"notes_{machine}"}
    if logs.is_dir():
        folders |= {path for path in logs.glob("notes_*") if path.is_dir()}
    return sorted(folders)


def standing_markers(root: Path, machine: str) -> list[Path]:
    found = {path for folder in marker_folders(root, machine) if folder.is_dir() for path in folder.glob(MARKER_GLOB)}
    return sorted(path.relative_to(root) for path in found)


def process_table(run_case: ModuleType) -> Any:
    return run_case.processes.WindowsProcessTable()


def pid_list(pids: Any) -> str:
    return ", ".join(str(pid) for pid in sorted(pids)) or "none"


def census_line(found: Any) -> str:
    return (
        f"the {HYSYS_IMAGE} entries, as the chain's census sorts them (decision 16): listed "
        f"{pid_list(found.listed)}; running {pid_list(found.running)}; ended {pid_list(found.ended)}; unreadable "
        f"{pid_list(found.unreadable)}"
    )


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
    stops = tuple(run_case.TEST_STOP_AFTER)
    if len(stops) != 1:
        raise Refused(f"{RUN_CASE}: TEST_STOP_AFTER names {len(stops)} stages; the helper takes a test's one stage")
    never = [name for name in cards if name in NEVER_CARDS]
    if never:
        raise Refused(f"PROFILE_CARDS names {in_words(never)}: A1's cards are never on a test's line")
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
    if _PLAIN.fullmatch(token) and (not token.startswith("-") or _FLAG.fullmatch(token)):
        return token
    return "'" + "".join(char * 2 if char in _QUOTES else char for char in token) + "'"


def ps_line(argv: Sequence[str]) -> str:
    words = [ps_word(token) for token in argv]
    call = "& " if words and words[0] != argv[0] else ""
    return call + " ".join(words)


def in_words(names: Sequence[str]) -> str:
    names = [str(name) for name in names]
    return ", ".join(names[:-1]) + " and " + names[-1] if len(names) > 1 else "".join(names)


def setting_names(root: Path) -> tuple[str, ...]:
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
    path = root / CLIENT
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    found = {
        node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and ACCOUNT.fullmatch(node.value)
    }
    return tuple(sorted(found))


def unprefixed(settings: Sequence[str]) -> list[str]:
    return [name for name in settings if not name.upper().startswith(ENV_PREFIX) and not ACCOUNT.fullmatch(name.upper())]


def environment(
    run_case: ModuleType, settings: Sequence[str], account: Sequence[str]
) -> tuple[tuple[str, str | None], ...]:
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
            "load_dotenv), so a variable that the chain takes from a child may come back from it; the helper reads "
            "the names of its lines, never a value, and a start stops where one sets an S2S_ variable, a setting above "
            "or a variable of git or Python that a test's window holds none of, or where neither this window nor .env "
            "holds the key; the model account's lines are left to the hand check (amendment 70, 70.3, item 1)",
            None,
        )
    )
    return tuple(variables)


def held_names(root: Path, environ: Mapping[str, str] | None = None) -> list[str]:
    environ = os.environ if environ is None else environ
    try:
        others = {name.upper() for name in unprefixed(setting_names(root))}
    except (OSError, SyntaxError, ValueError):
        others = set()
    others |= set(FOREIGN_ENV)
    return sorted(name for name in environ if name.upper().startswith(ENV_PREFIX) or name.upper() in others)


def env_file_names(path: Path) -> list[str] | None:
    if not path.is_file():
        return None
    raw = path.read_bytes()
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        text = raw.decode("utf-16")
    else:
        text = raw.decode("utf-8-sig", errors="replace")
    names: list[str] = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        if line.lower().startswith("export "):
            line = line[7:].strip()
        name = line.split("=", 1)[0].strip()
        if name:
            names.append(name)
    return names


def env_file_reasons(root: Path, environ: Mapping[str, str] | None = None) -> tuple[list[str], bool]:
    environ = os.environ if environ is None else environ
    window_key = any(name.upper() == KEY_ENV for name in environ)
    try:
        names = env_file_names(root / ENV_FILE)
    except (OSError, ValueError) as error:
        return [
            f"the root's {ENV_FILE} cannot be read for the names of its lines ({type(error).__name__}): no line starts "
            "while it is not known which settings it gives the lines"
        ], False
    file_key = names is not None and any(name.upper() == KEY_ENV for name in names)
    reasons: list[str] = []
    refused = held_names(root, dict.fromkeys(names or (), "")) if names else []
    if refused:
        shown = [name if _NAME.fullmatch(name) else "a name that is no plain name (not shown)" for name in refused]
        one = len(refused) == 1
        reasons.append(
            f"the root's {ENV_FILE} sets {in_words(shown)} (names only, never a value), which a test takes from no "
            f"{ENV_FILE} (a clean copy's key file holds its key and no {ENV_PREFIX} line: amendment 186, 186.2, item 5): "
            f"{CONFIG.as_posix()} would load {'it' if one else 'them'} into each line and stage that does not "
            f"hold {'it' if one else 'them'} (load_dotenv), with no trace on the command line. Take "
            f"{'that line' if one else 'those lines'} out of {ENV_FILE} by hand, then start the helper again"
        )
    if not window_key and not file_key:
        where = f"the root holds no {ENV_FILE}" if names is None else f"no line of the root's {ENV_FILE} sets it"
        reasons.append(
            f"this window holds no {KEY_ENV} and {where}: the first model call would fail inside the fork's stage, and "
            f"the attempt would count. Put this copy's key file ({ENV_FILE}) into the root, then start the helper again"
        )
    return reasons, window_key and file_key


def held_line(root: Path) -> str:
    return HELD.format(names=", ".join(held_names(root)) or "none")


def to_empty(run_case: ModuleType, held: Sequence[str]) -> list[str]:
    try:
        live = str(run_case.LIVE_ENV).upper()
    except AttributeError as error:
        raise Refused(f"{RUN_CASE} does not name the environment of its children as the helper reads it ({error})") from None
    return [name for name in held if name.upper() != live]


_NAME = re.compile(r"[A-Za-z0-9_]+")


def clear_line(name: str) -> str:
    if _NAME.fullmatch(name):
        return f"Remove-Item Env:{name}"
    return f"Remove-Item -LiteralPath {ps_word('Env:' + name)}"


def window_refusal(held: Sequence[str]) -> str | None:
    if not held:
        return None
    one = len(held) == 1
    lines = "\n".join(clear_line(name) for name in held)
    return (
        f"this window holds {in_words(held)}, which a test's window holds none of (names only, never a value): the "
        f"lines would take {'it' if one else 'them'} over. Clear {'it' if one else 'them'} for this window with the "
        f"line{'' if one else 's'} below, then start the helper again:\n{lines}"
    )


def prepare(args: argparse.Namespace, root: Path) -> Plan:
    if not (root / RUN_CASE).is_file():
        raise Refused(f"no {RUN_CASE} in {root}: start the helper from the repository's root")
    if not (root / ".git").is_dir():
        raise Refused(MAIN_CHECKOUT)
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
    reason = package_refusal(root, package_file())
    if reason is not None:
        raise Refused(reason)
    if not run_case.CASE_LABEL.fullmatch(args.case):
        raise Refused("--case is not a label that the chain takes (letters, digits, '.', '_', '-'; run_case.CASE_LABEL)")
    if args.account is not None and not run_case.CASE_LABEL.fullmatch(args.account):
        raise Refused("--account is not a label that the chain takes (letters, digits, '.', '_', '-'; never an address)")
    if not 1 <= args.attempt <= MAX_ATTEMPTS:
        raise Refused(f"--attempt counts from 1 to {MAX_ATTEMPTS}: a test has at most three attempts")
    if args.head is not None and not COMMIT_ID.fullmatch(args.head):
        raise Refused(f"--head is no commit id (7 to 40 hexadecimal digits): {args.head}")
    profile = profile_flags(root)

    try:
        files = find_inputs(args.inputs, {role.key: getattr(args, role.key) for role in ROLES})
        others = other_files(args.inputs, files)
    except OSError as error:
        raise Refused(
            f"the folder that --inputs names, or a file named on the line, cannot be listed or checked "
            f"({type(error).__name__}): no line starts while the test's files are not known"
        ) from None

    run_folder = Path("runs") / RUN_FOLDERS[args.machine].format(case=args.case, attempt=args.attempt)
    where = root / run_folder
    if args.step == "search":
        if not where.is_dir():
            raise Refused(f"{run_folder} does not exist: --step search runs the search of an attempt whose line 1 ran there")
    elif where.exists() and (not where.is_dir() or any(where.iterdir())):
        raise Refused(f"{run_folder}: {USED}")

    reason = protected_refusal(root)
    if reason is not None:
        raise Refused(reason)
    reason = status_refusal(root)
    if reason is not None:
        raise Refused(reason)
    deferred: list[str] = []
    reason, head, tagged = commit_check(root, run_case.FREEZE_TAG, args.head)
    if reason is not None:
        if not args.print_only:
            raise Refused(reason)
        deferred.append(reason)

    notes = Path("logs") / f"notes_{args.machine}"
    standing = standing_markers(root, args.machine)
    if standing:
        raise Refused(
            f"a HYSYS marker stands ({', '.join(str(path) for path in standing)}): no line starts while one stands "
            f"(a stop at the chain's first HYSYS stage would count as an attempt); {MARKER_HAND}"
        )
    try:
        found = run_case.processes.census(process_table(run_case))
        shown, may_start = census_line(found), bool(found.may_start)
    except Exception as error:  # noqa: BLE001 - a census that cannot be taken is a stop before any line
        raise Refused(
            f"the chain's census of the HYSYS processes cannot be taken ({type(error).__name__}: {error}): no line "
            f"starts while it is not known whether an {HYSYS_IMAGE} runs"
        ) from None
    print(f"start_test: {shown}", flush=True)
    if not may_start:
        raise Refused(str(found.refusal()))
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
    try:
        settings = setting_names(root)
        account = account_names(root) if args.print_only else ()
    except (OSError, SyntaxError, ValueError) as error:
        if args.print_only:
            what = f"{CONFIG} or {CLIENT} cannot be read for the environment of the two lines"
        else:
            what = f"{CONFIG} cannot be read for the check of this window's variables"
        raise Refused(f"{what} ({type(error).__name__})") from None
    variables = environment(run_case, settings, account) if args.print_only else ()
    reason = window_refusal(to_empty(run_case, held_names(root)))
    if reason is not None:
        if not args.print_only:
            raise Refused(reason)
        deferred.append(reason)
    reasons, key_both = env_file_reasons(root)
    for reason in reasons:
        if not args.print_only:
            raise Refused(reason)
        deferred.append(reason)
    if not args.print_only:
        try:
            (root / notes).mkdir(parents=True, exist_ok=True)
        except OSError as error:
            raise Refused(f"the folder {notes} cannot be made ({type(error).__name__}): the chain writes its marker there") from None
    return Plan(
        lines=lines,
        run_folder=run_folder,
        marker=notes / MARKER,
        freeze_tag=run_case.FREEZE_TAG,
        inputs=absolute(args.inputs),
        files=files,
        others=others,
        environment=variables,
        head=head,
        tagged=tagged,
        deferred=tuple(deferred),
        key_both=key_both,
    )


def role_lines(plan: Plan) -> list[str]:
    lines = []
    for role in ROLES:
        path = plan.files.get(role.key)
        lines.append(f"{role.name}: {path}" if path is not None else f"{role.name}: none (the lines carry no {role.flag})")
    others = ", ".join(plan.others) if plan.others else "none"
    lines.append(f"other files at the top level of {plan.inputs}, which no role took: {others}")
    return lines


def git_environment(environ: Mapping[str, str] | None = None) -> dict[str, str]:
    environ = os.environ if environ is None else environ
    return {name: value for name, value in environ.items() if name.upper() not in OWN_GIT_DROPS}


def git_text(root: Path, args: Sequence[str]) -> str | None:
    try:
        done = subprocess.run(
            ["git", *args], cwd=root, capture_output=True, timeout=60, check=False, env=git_environment()
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return done.stdout.decode("utf-8", "replace") if done.returncode == 0 else None


def git_exit(root: Path, args: Sequence[str]) -> int | None:
    try:
        done = subprocess.run(
            ["git", *args], cwd=root, capture_output=True, timeout=60, check=False, env=git_environment()
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return done.returncode


def account_held(environ: Mapping[str, str] | None = None) -> list[str]:
    environ = os.environ if environ is None else environ
    held = {name.upper() for name in environ}
    return [name for name in ACCOUNT_SETTINGS if name in held]


def facts(root: Path, plan: Plan) -> list[str]:
    status = git_text(root, FACT_STATUS_ARGS)
    shown = None if status is None else sum(1 for line in status.splitlines() if line.strip())
    count = "not read (git)" if shown is None else f"{shown} line{'' if shown == 1 else 's'}"
    if plan.tagged is not None:
        tag_text = plan.tagged
    else:
        tag_text = "no tag, or not read (git)" if plan.head is None else "no tag"
    return [
        f"HEAD: {plan.head or 'not read (git)'}",
        f"tag {plan.freeze_tag}: {tag_text}",
        f"git status --porcelain: {count}",
        f"node name of this machine (platform.node()): {platform.node() or 'not read'}",
        ACCOUNT_HELD.format(names=", ".join(account_held()) or "none"),
        *([KEY_BOTH] if plan.key_both else []),
    ]


def utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def run_line(argv: Sequence[str], root: Path) -> tuple[int, bool]:
    held: list[int] = []
    previous = signal.signal(signal.SIGINT, lambda signum, frame: held.append(signum))
    if previous is None:
        previous = signal.default_int_handler
    child = None
    interrupted = False
    while True:
        try:
            if child is None:
                try:
                    child = subprocess.Popen(list(argv), cwd=root)
                except BaseException:
                    signal.signal(signal.SIGINT, previous)
                    raise
            signal.signal(signal.SIGINT, previous)
            return child.wait(), interrupted or bool(held)
        except KeyboardInterrupt:
            if child is None:
                raise
            interrupted = True


def exit_code(code: int) -> int:
    return code - 2**32 if code >= 2**31 else code


def shown_code(code: int) -> str:
    signed = exit_code(code)
    return str(code) if signed == code else f"{code} ({signed} as PowerShell shows it)"


def search_alone(args: argparse.Namespace, plan: Plan) -> str:
    argv = [OWN_PYTHON, r"tools\sprint\start_test.py", "--case", args.case, "--inputs", str(plan.inputs)]
    argv += ["--machine", args.machine]
    for role in ROLES:
        named = getattr(args, role.key)
        if named is not None:
            argv += [role.flag, str(absolute(named))]
    if args.account is not None:
        argv += ["--account", args.account]
    if args.head is not None:
        argv += ["--head", args.head]
    return ps_line([*argv, "--step", "search", "--attempt", str(args.attempt)])


def after_the_lines(
    args: argparse.Namespace, plan: Plan, begun: Sequence[int], ended: Mapping[int, int], unstarted: int | None
) -> int:
    if 1 in begun and unstarted != 1 and ended.get(1) != 0:
        if args.attempt < MAX_ATTEMPTS:
            text = KEY_ATTEMPT.format(folder=plan.run_folder, next=args.attempt + 1)
        else:
            text = LAST_ATTEMPT.format(folder=plan.run_folder, most=MAX_ATTEMPTS)
        print(f"start_test: {text}", flush=True)
    if args.step == "both" and ended.get(1) == 0 and 2 not in ended:
        print(
            "start_test: line 2 did not run to its end here; for a line 1 that ended with exit 0 only, the search "
            "alone starts with:",
            flush=True,
        )
        print(search_alone(args, plan), flush=True)
        print(f"start_test: {SAME_COPY}", flush=True)
    if unstarted is not None or not begun:
        return REFUSED
    if args.step == "both" and 2 not in ended:
        first = exit_code(ended[1]) if 1 in ended else 0
        return first if first != 0 else 1
    last = list(ended.values())
    return exit_code(last[-1]) if last else 1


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
    parser.add_argument("--head", default=None, metavar="COMMIT")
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
        print("start_test: --print-only: nothing starts (the end of this print says whether a start would pass).", flush=True)
        for line in [*role_lines(plan), *facts(root, plan)]:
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
        if plan.deferred:
            for reason in plan.deferred:
                print(f"start_test: --print-only: a start would be refused (exit {REFUSED}): {reason}", file=sys.stderr, flush=True)
            return REFUSED
        print("start_test: --print-only: a start would pass every check above.", flush=True)
        return 0
    for line in [*role_lines(plan), *facts(root, plan), held_line(root)]:
        print(f"start_test: {line}", flush=True)
    print(f"start_test: {ATTEMPT.format(attempt=args.attempt, most=MAX_ATTEMPTS)}", flush=True)
    steps = STEP_LINES[args.step]
    begun: list[int] = []
    ended: dict[int, int] = {}
    unstarted: int | None = None
    try:
        for at in steps:
            print(f"start_test: line {at}, {LINE_NAMES[at]}, starts at {utc()}:", flush=True)
            print(ps_line(commands[at]), flush=True)
            begun.append(at)
            try:
                code, interrupted = run_line(commands[at], root)
            except OSError as error:
                print(f"start_test: line {at} could not be started ({type(error).__name__}: {error})", file=sys.stderr, flush=True)
                unstarted = at
                break
            ended[at] = code
            print(f"start_test: line {at} ended with exit {shown_code(code)} at {utc()}", flush=True)
            if interrupted:
                print(INTERRUPTED.format(at=at), flush=True)
            if code != 0 or interrupted:
                if at != steps[-1]:
                    why = "a Ctrl+C came" if interrupted else f"line {at} did not end with exit 0"
                    print(f"start_test: line {steps[-1]} does not start: {why}", flush=True)
                break
    except KeyboardInterrupt:
        done = "; ".join(f"line {at} ended with exit {shown_code(code)}" for at, code in ended.items())
        print(
            f"start_test: a Ctrl+C came outside the wait for a line's end: {done or 'no line ended'}; no further line "
            "starts",
            flush=True,
        )
    code = after_the_lines(args, plan, begun, ended, unstarted)
    folder = absolute(root / plan.run_folder)
    level = folder / LEVEL_FILE
    try:
        there = "there" if level.is_file() else "not there"
    except OSError:
        there = "not read"
    print(f"start_test: {END_LINE.format(folder=folder, level_file=LEVEL_FILE, level=level, there=there, code=code)}", flush=True)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
