"""The start helper of a held-out test, tools/sprint/start_test.py (stream A-S3; the advising
session's order of 5 December, about 17:00 UTC, amendment 180, its correction of about
17:50 UTC, its order of about 19:17 UTC: the chain's census, the tag and the commit, the
cards, the window's variables, at most three attempts; and its order of about 20:20 UTC: the
tag's history, the main checkout and its .venv, git's and Python's variables, what follows a
line that did not go through; and its order of about 21:32 UTC: the protected cases, the key,
.env's settings, the package's place, more of the window's variables, texts, a Ctrl+C at a
line's start, and this repository's .gitignore in a made-up clone).

Stand-ins only. A test's files are empty files in a temporary folder; for the chain's own
argument checks the two sheets hold an empty JSON object and the reaction sheet its format,
which those checks read. The repository's root is a temporary folder with an empty stand-in
of tools/sprint/run_case.py and an empty .git folder; the code that the helper reads
(run_case.py and record_check.py) is this checkout's. The process table (given to the chain's
own census), git, the node name, the checks of the Python and of the console, and the start
of a line are stand-ins, except in the tests of those functions themselves, which give them
stand-in answers; the working tree's check and the check of the tag and HEAD also meet git
itself, in made-up repositories in temporary folders, after git's variables that name
another repository, work tree or index are taken from the test's process; one test makes the
temporary root itself such a repository and gives the process made-up places of git, which
the helper's own git must not read. No HYSYS, no model call, no start of run_case.py and no
file of any test: every label and name is made up. A .env is only ever a made-up file in a
temporary folder.
"""

from __future__ import annotations

import ast
import builtins
import importlib.util
import json
import shutil
import signal
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from sketch2sim.optim import record_check
from sketch2sim.optim.hysys import processes
from tests.optim import c_r_helpers
from tests.optim.fake_hysys import RealHysysRefused, no_real_hysys  # noqa: F401 - the guard, autouse

ROOT = Path(__file__).resolve().parents[2]
LABEL = "madeup"
NAMES = ("drawing.png", "made_up.xlsx", "answers.json", "source.json", "reactions.json")
"""A made-up test folder: one file for each role."""
HELD_START = "start_test: variables of this window that a test's window holds none of (names only): "
NODE_START = "start_test: node name of this machine (platform.node()): "
ACCOUNT_START = "start_test: the model account's variables beside the key that this window holds (names only): "
FACT_STARTS = (
    "start_test: HEAD: ", "start_test: tag ", "start_test: git status --porcelain: ", NODE_START, ACCOUNT_START, HELD_START
)
CENSUS_START = "start_test: the AspenHysys.exe entries, as the chain's census sorts them (decision 16): "
NOTHING_LISTED = "listed none; running none; ended none; unreadable none"
TAG_ARGS = ["rev-parse", "-q", "--verify", "refs/tags/test-freeze^{commit}"]
PRINT_ONLY_FIRST = "start_test: --print-only: nothing starts (the end of this print says whether a start would pass)."
PRINT_ONLY_PASSES = "start_test: --print-only: a start would pass every check above."
WOULD_BE_REFUSED = "start_test: --print-only: a start would be refused (exit 2): "
QUOTES = "'\u2018\u2019\u201a\u201b"
FOLDER_STARTS = {"A": "a_test", "B": "new_test", "C": "c_test"}
"""Each machine's run folder in runs, in the correction's words (item 1)."""
PROTECTED = "tools/hysys_probes/results/probe16_cs4_oracle.hsc"
"""The protected file of a main checkout, as git status names it (the correction's item 3)."""
ENVIRONMENT = "start_test: the environment of the two lines, as the code reads it:"
OUTSIDE_ASCII = chr(0xE9)
"""A letter outside ASCII for a made-up path, written so that this file stays ASCII."""
ATTEMPT_LINE = "start_test: attempt 1 of at most 3: count the attempts of this test over all machines by hand"
SEARCH_ALONE = (
    "start_test: line 2 did not run to its end here; for a line 1 that ended with exit 0 only, the search alone "
    "starts with:"
)
CTRL_C_OUTSIDE = "start_test: a Ctrl+C came outside the wait for a line's end: {done}; no further line starts"
NOT_AFTER = (
    f"the commit that --head names ({'1' * 40}) is not the commit of the tag test-freeze ({'2' * 40}) or a later "
    "commit of its history"
)
"""The stop where the commit that --head names does not follow the tag's (the advising
session's order of about 20:20 UTC, item 1), for the stand-in commits of ancestry_git."""
GIT_PLACES = (
    "GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES",
    "GIT_COMMON_DIR", "GIT_NAMESPACE", "GIT_CONFIG_PARAMETERS", "GIT_CONFIG_COUNT",
)
"""git's variables that would send a made-up repository's commits and its tag test-freeze into
a real repository: taken from the process before the first git call of a test that meets git
itself (the same order, item 5 (a))."""


def _load_helper():
    spec = importlib.util.spec_from_file_location("start_test", ROOT / "tools" / "sprint" / "start_test.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


start_test = _load_helper()
run_case = start_test.load_run_case(ROOT)
READ_PROFILE = start_test.profile_flags
READ_SETTINGS = start_test.setting_names
READ_ACCOUNT = start_test.account_names
REAL_RUN_LINE = start_test.run_line
REAL_PYTHON_REFUSAL = start_test.python_refusal
REAL_CONSOLE_ATTACHED = start_test.console_attached
REAL_PROCESS_TABLE = start_test.process_table
REAL_GIT_TEXT = start_test.git_text
REAL_GIT_EXIT = start_test.git_exit
REAL_PACKAGE_FILE = start_test.package_file
KEY_BOTH_LINE = (
    "start_test: this window holds OPENAI_API_KEY and the root's .env sets it too: the window's key wins over the "
    "file's (a variable that the process holds wins: sketch2sim/config.py, load_dotenv)"
)
SAME_COPY_LINE = "start_test: run it from the root of the same copy"


def stand_in_git(root, args):
    """git for the helper: a made-up HEAD with the freeze tag on its commit, and a clean status
    (both as the facts and as the working tree's check read it); no other commit."""
    args = list(args)
    if args in (["rev-parse", "HEAD"], TAG_ARGS):
        return "1" * 40 + "\n"
    if args in (list(start_test.FACT_STATUS_ARGS), list(start_test.STATUS_ARGS)):
        return ""
    return None


def stand_in_git_exit(root, args):
    """git's exit for the helper: git merge-base --is-ancestor passes (exit 0); the helper
    reads no other git command by its exit."""
    if list(args)[:2] == ["merge-base", "--is-ancestor"]:
        return 0
    raise AssertionError(f"git {list(args)} read by its exit")


class Table:
    """A stand-in of the chain's process table (run_case.processes.ProcessTable) for the
    chain's own census: the PIDs that tasklist would list and the entries that Get-Process
    would give (a PID without one has a thread count that cannot be read), a listing that
    fails, or a Get-Process call that fails (every listed PID unreadable). It ends no process."""

    def __init__(self, listed=(), entries=None, listing_error=None, entries_error=None):
        self.pids, self.found, self.listing_error = frozenset(listed), dict(entries or {}), listing_error
        self.entries_error = entries_error

    def listed(self):
        if self.listing_error is not None:
            raise run_case.processes.ProcessTableError(self.listing_error)
        return self.pids

    def entries(self, pids):
        if self.entries_error is not None:
            raise run_case.processes.ProcessTableError(self.entries_error)
        wanted = set(pids)
        return {pid: entry for pid, entry in self.found.items() if pid in wanted}

    def kill(self, pid, started):
        raise AssertionError("the helper ends no process")


def run_folder(machine: str = "A", attempt: int = 1) -> Path:
    """The run folder of an attempt on a machine, from the repository's root."""
    return Path("runs") / f"{FOLDER_STARTS[machine]}_{LABEL}_a{attempt}"


def no_start(argv, root):
    raise AssertionError(f"a line started: {argv}")


@pytest.fixture
def root(tmp_path, monkeypatch):
    """A temporary repository root, made the working folder: an empty stand-in of
    tools/sprint/run_case.py (step 1 asks only that it is there) and an empty .git folder (a
    main checkout's), this checkout's run_case.py, record_check.py, config.py and llm.py read
    in its place, the checkout's own Python, the console, a process table that lists nothing,
    stand-in git (the tag on HEAD; a commit that --head names follows the tag), a made-up node
    name, no variable of step 8 and none of the model account's beside the key in this
    process, a made-up key in this process and no .env, the two protected cases as empty files
    in tools/hysys_probes/results, the package sketch2sim under the root, and no line may
    start."""
    base = tmp_path / "root"
    (base / "tools" / "sprint").mkdir(parents=True)
    (base / "tools" / "sprint" / "run_case.py").write_bytes(b"")
    (base / ".git").mkdir()
    results = base / "tools" / "hysys_probes" / "results"
    results.mkdir(parents=True)
    for name in start_test.PROTECTED_NAMES:
        (results / name).write_bytes(b"")
    monkeypatch.chdir(base)
    monkeypatch.setattr(start_test, "load_run_case", lambda where: run_case)
    monkeypatch.setattr(start_test, "profile_flags", lambda where: READ_PROFILE(ROOT))
    monkeypatch.setattr(start_test, "setting_names", lambda where: READ_SETTINGS(ROOT))
    monkeypatch.setattr(start_test, "account_names", lambda where: READ_ACCOUNT(ROOT))
    for name in start_test.held_names(ROOT):
        monkeypatch.delenv(name)
    for name in start_test.ACCOUNT_SETTINGS:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("OPENAI_API_KEY", "made-up-key")
    monkeypatch.setattr(start_test, "package_file", lambda: base / "sketch2sim" / "__init__.py")
    monkeypatch.setattr(start_test, "python_refusal", lambda where: None)
    monkeypatch.setattr(start_test, "console_attached", lambda: True)
    monkeypatch.setattr(start_test, "process_table", lambda module: Table())
    monkeypatch.setattr(start_test, "git_text", stand_in_git)
    monkeypatch.setattr(start_test, "git_exit", stand_in_git_exit)
    monkeypatch.setattr(start_test.platform, "node", lambda: "made-up-node")
    monkeypatch.setattr(start_test, "run_line", no_start)
    return base


def make_inputs(folder: Path, names=NAMES) -> Path:
    """Empty files under made-up names."""
    folder.mkdir(parents=True, exist_ok=True)
    for name in names:
        (folder / name).write_bytes(b"")
    return folder


def argv(inputs: Path, *extra: str, machine: str = "A") -> list[str]:
    return ["--case", LABEL, "--inputs", str(inputs), "--machine", machine, *extra]


def plan_of(root: Path, inputs: Path, *extra: str, machine: str = "A"):
    return start_test.prepare(start_test.parse(argv(inputs, *extra, machine=machine)), root)


def refusal(capsys, inputs: Path, *extra: str, machine: str = "A") -> str:
    """The helper's run, which must stop with exit 2 before any line; its message."""
    capsys.readouterr()
    assert start_test.main(argv(inputs, *extra, machine=machine)) == 2
    err = capsys.readouterr().err
    assert err.startswith("start_test: refused (exit 2): ")
    return err


def commands(plan) -> dict[int, list[str]]:
    return {at: [sys.executable, str(start_test.RUN_CASE), *line] for at, line in enumerate(plan.lines, start=1)}


def expected_lines(files: dict[str, Path], *, cards=(), account=None, attempt=1, machine="A"):
    """The two lines in the order's words, with the numbers of this checkout's code: the
    profile's from record_check, the search's deadline from run_case."""
    head = [
        "--kind", "test",
        "--case", LABEL,
        "--image", str(files["image"]),
        "--workbook", str(files["workbook"]),
        "--answers", str(files["answers"]),
        "--source-sheet", str(files["source_sheet"]),
    ]
    if files.get("reactions") is not None:
        head += ["--reactions", str(files["reactions"])]
    head += [
        "--run-folder", str(run_folder(machine, attempt)),
        "--marker", str(Path("logs") / f"notes_{machine}" / "HYSYS_IN_USE_test.md"),
    ]
    agents = ["--agents", "on", "--live-llm"]
    if cards:
        agents += ["--cards", ",".join(cards)]
    if account is not None:
        agents += ["--account", account]
    agents += ["--free-rounds", "on"]
    flags = record_check.PROFILE_FLAGS
    profile = [
        "--solve-budget", str(flags["optimizer.solve_budget"][1]),
        "--morris-r", str(flags["optimizer.morris_r"][1]),
        "--backbone-evals", str(flags["optimizer.backbone_evals_per_run"][1]),
        "--seed", str(record_check.RECORD_SEED),
    ]
    search_deadline = run_case.TEST_SEARCH_DEADLINE_MIN
    assert float(search_deadline).is_integer()
    line1 = [*head, "--deadline-min", "460", *agents, "--stop-after", "dry_run", *profile]
    line2 = [*head, "--deadline-min", str(int(search_deadline)), *agents, "--search-only", *profile]
    return line1, line2


def files_of(inputs: Path, reactions: bool) -> dict[str, Path]:
    files = {
        "image": inputs / "drawing.png",
        "workbook": inputs / "made_up.xlsx",
        "answers": inputs / "answers.json",
        "source_sheet": inputs / "source.json",
    }
    if reactions:
        files["reactions"] = inputs / "reactions.json"
    return files


def facts_in(out: list[str]) -> list[str]:
    return [line for line in out if line.startswith(FACT_STARTS)]


# ---------------------------------------------------------------- step 2: the test's files by role


@pytest.mark.parametrize(
    ("names", "chosen"),
    [
        (
            ("Drawing.PNG", "made_up.xlsx", "~$made_up.xlsx", "answers.json", "old_answer.json", "source.json",
             "reactions.json", "made_up_notes.txt", "drawing.json"),
            {"image": "Drawing.PNG", "workbook": "made_up.xlsx", "answers": "answers.json",
             "source_sheet": "source.json", "reactions": "reactions.json"},
        ),
        (
            ("sketch.jpeg", "settings.XLSX", "made_up_answer_sheet.json", "made_up_source_sheet.json",
             "made_up_reaction_sheet.json"),
            {"image": "sketch.jpeg", "workbook": "settings.XLSX", "answers": "made_up_answer_sheet.json",
             "source_sheet": "made_up_source_sheet.json", "reactions": "made_up_reaction_sheet.json"},
        ),
        (
            ("sketch.jpg", "settings.xlsx", "answers.json", "source.json"),
            {"image": "sketch.jpg", "workbook": "settings.xlsx", "answers": "answers.json",
             "source_sheet": "source.json", "reactions": None},
        ),
    ],
    ids=["exact-names", "names-that-hold-the-word", "no-reaction-sheet"],
)
def test_each_role_is_found_at_the_folders_top_level(root, tmp_path, names, chosen):
    """Each role's one file, the case of a letter aside; an exact name wins over a name that
    holds the word; Excel's lock file, other files and a subfolder's files do not count; with no
    reaction sheet the lines carry no --reactions."""
    inputs = make_inputs(tmp_path / "inputs", names)
    (inputs / "made_up_subfolder").mkdir()
    (inputs / "made_up_subfolder" / "second.png").write_bytes(b"")
    found = start_test.find_inputs(inputs, {})
    assert found == {key: (inputs / name if name else None) for key, name in chosen.items()}
    plan = plan_of(root, inputs, "--print-only")
    for line in plan.lines:
        assert ("--reactions" in line) == (chosen["reactions"] is not None)
    assert plan.others == tuple(sorted((name for name in names if name not in chosen.values()), key=str.lower))


@pytest.mark.parametrize(
    ("gone", "role", "flag"),
    [
        ("drawing.png", "the drawing", "--image"),
        ("made_up.xlsx", "the workbook", "--workbook"),
        ("answers.json", "the answer sheet", "--answers"),
        ("source.json", "the source sheet", "--source-sheet"),
    ],
)
def test_a_role_with_no_file_stops_the_helper(root, tmp_path, capsys, gone, role, flag):
    inputs = make_inputs(tmp_path / "inputs", [name for name in NAMES if name != gone] + ["~$made_up.xlsx"])
    err = refusal(capsys, inputs)
    assert f"{role}: no " in err and f"; put one there, or name it with {flag}" in err


@pytest.mark.parametrize(
    ("names", "role", "listed"),
    [
        (("drawing.png", "made_up_second.jpg", "made_up.xlsx", "answers.json", "source.json"),
         "the drawing", "drawing.png, made_up_second.jpg"),
        (("drawing.png", "made_up.xlsx", "made_up_other.xlsx", "answers.json", "source.json"),
         "the workbook", "made_up.xlsx, made_up_other.xlsx"),
        (("drawing.png", "made_up.xlsx", "a_answer.json", "b_answer.json", "source.json"),
         "the answer sheet", "a_answer.json, b_answer.json"),
        (("drawing.png", "made_up.xlsx", "answers.json", "a_source.json", "b_source.json"),
         "the source sheet", "a_source.json, b_source.json"),
        (("drawing.png", "made_up.xlsx", "answers.json", "source.json", "a_reaction.json", "b_reaction.json"),
         "the reaction sheet", "a_reaction.json, b_reaction.json"),
    ],
)
def test_a_role_found_twice_stops_the_helper(root, tmp_path, capsys, names, role, listed):
    """More than one file for a role stops the helper, the optional reaction sheet too; the
    message names the role and the files' names, nothing they hold."""
    inputs = make_inputs(tmp_path / "inputs", names)
    err = refusal(capsys, inputs)
    assert f"{role}: " in err and f"({listed}); keep one there, or name it with --" in err


def test_one_file_for_two_roles_stops_the_helper(root, tmp_path, capsys):
    inputs = make_inputs(tmp_path / "inputs", ["drawing.png", "made_up.xlsx", "made_up_answer_source.json"])
    err = refusal(capsys, inputs)
    assert "one file for two roles, the answer sheet and the source sheet: made_up_answer_source.json" in err


def test_a_file_named_on_the_line_takes_the_place_of_the_search(root, tmp_path, capsys):
    """A file named on the line wins over the search for its role; it must be there, and end
    as the role's files do."""
    inputs = make_inputs(tmp_path / "inputs", [*NAMES, "made_up_second.png"])
    assert "the drawing: 2 files ending in .png, .jpg or .jpeg" in refusal(capsys, inputs)
    elsewhere = make_inputs(tmp_path / "elsewhere", ["chosen.png", "chosen_answers.json"])
    line1, line2 = plan_of(
        root, inputs, "--print-only",
        "--image", str(elsewhere / "chosen.png"),
        "--answers", str(elsewhere / "chosen_answers.json"),
    ).lines
    for line in (line1, line2):
        assert line[line.index("--image") + 1] == str(elsewhere / "chosen.png")
        assert line[line.index("--answers") + 1] == str(elsewhere / "chosen_answers.json")
        assert line[line.index("--workbook") + 1] == str(inputs / "made_up.xlsx")
    err = refusal(capsys, inputs, "--image", str(elsewhere / "made_up_missing.png"))
    assert "the drawing: --image names no file: " in err
    err = refusal(capsys, inputs, "--image", str(inputs / "made_up.xlsx"))
    assert "the drawing: --image names a file that does not end in .png, .jpg or .jpeg: " in err
    err = refusal(capsys, inputs, "--image", str(elsewhere / "chosen.png"), "--workbook", str(inputs / "answers.json"))
    assert "the workbook: --workbook names a file that does not end in .xlsx: " in err


def test_which_file_took_each_role_is_printed_before_anything_starts(root, tmp_path, monkeypatch, capsys):
    """Each role's file, "none" for a reaction sheet that is not there, and the names of the
    folder's other top-level files: with --print-only before the facts, the environment and
    the two lines, and before the facts, the attempt's sentence and line 1 where the lines
    start (a reaction sheet under another name shows there); the census's line comes first,
    as it is taken."""
    inputs = make_inputs(tmp_path / "inputs", [*NAMES[:-1], "rxn.json", "made_up_notes.txt"])
    shown = [
        f"start_test: the drawing: {inputs / 'drawing.png'}",
        f"start_test: the workbook: {inputs / 'made_up.xlsx'}",
        f"start_test: the answer sheet: {inputs / 'answers.json'}",
        f"start_test: the source sheet: {inputs / 'source.json'}",
        "start_test: the reaction sheet: none (the lines carry no --reactions)",
        f"start_test: other files at the top level of {inputs}, which no role took: made_up_notes.txt, rxn.json",
    ]
    capsys.readouterr()
    assert start_test.main(argv(inputs, "--print-only")) == 0
    out = capsys.readouterr().out.splitlines()
    assert out[0] == CENSUS_START + NOTHING_LISTED
    assert out[1] == PRINT_ONLY_FIRST
    assert out[2:8] == shown
    assert facts_in(out)[:5] == out[8:13]
    assert out[13] == ENVIRONMENT
    assert out.index("start_test: line 1, the chain to the accepted base:") > 13
    assert out[-1] == PRINT_ONLY_PASSES
    assert ATTEMPT_LINE not in out
    monkeypatch.setattr(start_test, "run_line", lambda command, where: (0, False))
    assert start_test.main(argv(inputs, "--step", "chain")) == 0
    out = capsys.readouterr().out.splitlines()
    assert out[0] == CENSUS_START + NOTHING_LISTED
    assert out[1:7] == shown
    assert facts_in(out) == out[7:13]
    assert out[13] == ATTEMPT_LINE
    assert out[14].startswith("start_test: line 1, the chain to the accepted base, starts at ")
    assert ENVIRONMENT not in out


# ---------------------------------------------------------------- step 6: the two lines


@pytest.mark.parametrize("reactions", [False, True], ids=["no-reaction-sheet", "reaction-sheet"])
@pytest.mark.parametrize("cards", [("basis", "reviewer"), ()], ids=["the-profiles-cards", "no-cards"])
def test_the_two_lines_are_the_ordered_lists(root, tmp_path, monkeypatch, reactions, cards):
    inputs = make_inputs(tmp_path / "inputs", NAMES if reactions else NAMES[:-1])
    monkeypatch.setattr(start_test, "PROFILE_CARDS", cards)
    files = files_of(inputs, reactions)
    assert plan_of(root, inputs, "--print-only").lines == expected_lines(files, cards=cards)
    plan = plan_of(root, inputs, "--print-only", "--attempt", "3", "--account", "made-up.account_2", machine="B")
    assert plan.lines == expected_lines(files, cards=cards, account="made-up.account_2", attempt=3, machine="B")


def chain_git(args):
    """git for the chain's own checks: a made-up HEAD and a clean status."""
    return "1" * 40 if list(args) == ["rev-parse", "HEAD"] else ""


@pytest.mark.parametrize("reactions", [False, True], ids=["no-reaction-sheet", "reaction-sheet"])
@pytest.mark.parametrize("cards", [("basis", "reviewer"), ()], ids=["the-profiles-cards", "no-cards"])
def test_both_lines_pass_the_chains_own_argument_checks(root, tmp_path, monkeypatch, reactions, cards):
    """run_case.parse and run_case.check_arguments refuse neither line: line 1 on its new run
    folder, line 2 on that folder once it holds a finished base-case attempt of line 1 (stand-in
    records in the chain's own form: run_case.command_record)."""
    inputs = make_inputs(tmp_path / "inputs", NAMES if reactions else NAMES[:-1])
    (inputs / "answers.json").write_text("{}", encoding="utf-8")
    (inputs / "source.json").write_text("{}", encoding="utf-8")
    if reactions:
        (inputs / "reactions.json").write_text(json.dumps({"format": "s2s-reactions-1"}), encoding="utf-8")
    monkeypatch.setattr(start_test, "PROFILE_CARDS", cards)
    plan = plan_of(root, inputs)
    line1, line2 = plan.lines
    hooks = run_case.Hooks(
        child_command=lambda child, line: list(line),
        table=None,
        git=chain_git,
        structure_md=c_r_helpers.write_structure_md(tmp_path / "STRUCTURE_made_up.md", ["runs/made_up_bench/"]),
    )
    first = run_case.parse(line1)
    run_case.check_arguments(first, hooks)
    assert (first.kind, first.stop_after, first.search_only, first.agents, first.live_llm) == ("test", "dry_run", False, "on", True)
    assert first.cards == (tuple(cards) or None)
    assert run_case.planned_stages(first)[-1] == "dry_run"
    folder = root / plan.run_folder
    folder.mkdir(parents=True)
    (folder / "run_case_log.jsonl").write_bytes(b"")
    (folder / "run_case_command.json").write_text(json.dumps(run_case.command_record(first, line1, hooks)), encoding="utf-8")
    (folder / "status.jsonl").write_text(json.dumps({"stage": "dry_run", "exit_code": 0}) + "\n", encoding="utf-8")
    second = run_case.parse(line2)
    try:
        run_case.check_arguments(second, hooks)
    finally:
        run_case.release_run_folder(second)
    assert second.search_only and second.stop_after is None
    assert second.deadline_min == run_case.TEST_SEARCH_DEADLINE_MIN
    assert run_case.planned_stages(second) == ["search"]


def test_the_chains_deadline_is_the_sum_of_run_cases_own_constants():
    """460: the caps of checks to dry_run (the loop's 180 since amendment 201, 201.1, item 2;
    370 before it), the reviewer's cap, the audit's reserve and a grace
    for each of those stages whose child keeps its own deadline (fork, d0, loop and accept);
    the least deadline that run_case asks of a development command from checks to dry_run."""
    stages = run_case.STAGES[: run_case.STAGES.index("dry_run") + 1]
    assert stages == ("checks", "fork", "basis", "d0", "loop", "accept", "export", "dry_run")
    own = [stage for stage in stages if stage in run_case.OWN_DEADLINE]
    assert own == ["fork", "d0", "loop", "accept"]
    total = (
        sum(run_case.STAGE_CAP_MIN[stage] for stage in stages)
        + run_case.REVIEWER_CAP_MIN
        + run_case.RESERVE_MIN
        + len(own) * run_case.GRACE_S / 60.0
    )
    assert start_test.TEST_CHAIN_DEADLINE_MIN == total == 460.0
    development = run_case.parse([
        "--kind", "development", "--case", LABEL, "--image", "a.png", "--workbook", "b.xlsx", "--answers", "c.json",
        "--source-sheet", "d.json", "--run-folder", "r", "--marker", "HYSYS_IN_USE_x.md", "--deadline-min", "1",
    ])
    assert run_case.least_deadline_min(development) == start_test.TEST_CHAIN_DEADLINE_MIN


def test_the_search_lines_deadline_is_read_from_the_build(root, tmp_path, monkeypatch):
    """Line 2 takes run_case.TEST_SEARCH_DEADLINE_MIN as the build holds it, and line 1 keeps
    its 460: a change of the search's deadline in run_case.py needs no change of the helper
    (the advising session's order of about 20:20 UTC, item 5 (b))."""
    inputs = make_inputs(tmp_path / "inputs")
    monkeypatch.setattr(run_case, "TEST_SEARCH_DEADLINE_MIN", 1234.0)
    line1, line2 = plan_of(root, inputs, "--print-only").lines
    assert line1.count("--deadline-min") == line2.count("--deadline-min") == 1
    assert line1[line1.index("--deadline-min") + 1] == "460"
    assert line2[line2.index("--deadline-min") + 1] == "1234"


def test_a_test_stops_after_one_stage_only(root, tmp_path, monkeypatch, capsys):
    """Where run_case.TEST_STOP_AFTER names more than one stage, the helper stops (exit 2),
    --print-only too, and names their number (the same order, item 5 (c))."""
    inputs = make_inputs(tmp_path / "inputs")
    monkeypatch.setattr(run_case, "TEST_STOP_AFTER", ("dry_run", "export"))
    for extra in ((), ("--print-only",)):
        assert refusal(capsys, inputs, *extra) == (
            f"start_test: refused (exit 2): {start_test.RUN_CASE}: TEST_STOP_AFTER names 2 stages; the helper takes a "
            "test's one stage\n"
        )
    assert not (root / "logs").exists()


def test_the_profile_numbers_are_record_checks_own():
    """220, 4 and 24 and the seed, read with ast, equal the constants as record_check holds them."""
    flags = record_check.PROFILE_FLAGS
    assert READ_PROFILE(ROOT) == [
        "--solve-budget", str(flags["optimizer.solve_budget"][1]),
        "--morris-r", str(flags["optimizer.morris_r"][1]),
        "--backbone-evals", str(flags["optimizer.backbone_evals_per_run"][1]),
        "--seed", str(record_check.RECORD_SEED),
    ]


def test_the_profiles_cards_are_the_basis_agents_and_the_reviewers():
    """basis and reviewer (the order of about 19:17 UTC, item 5), names that the chain
    forwards, in its switch's order; A1's never."""
    cards = start_test.PROFILE_CARDS
    assert cards == ("basis", "reviewer") and start_test.NEVER_CARDS == ("a1",)
    assert not set(cards) & set(start_test.NEVER_CARDS)
    assert all(card in run_case.CARDS_CHILD for card in cards)
    assert list(cards) == [card for card in run_case.CARD_AGENTS if card in cards]


def test_both_lines_carry_the_profiles_cards(root, tmp_path):
    """Both lines of a test carry --cards basis,reviewer, once; the chain gives basis to the
    basis agent and reviewer to the reviewer, and the search of line 2 takes neither."""
    inputs = make_inputs(tmp_path / "inputs")
    for line in plan_of(root, inputs, "--print-only").lines:
        assert line.count("--cards") == 1 and line[line.index("--cards") + 1] == "basis,reviewer"
        args = run_case.parse(line)
        assert args.cards == ("basis", "reviewer")
        assert run_case.card_flag(args, "basis") == ["--cards", "basis"]
        assert run_case.card_flag(args, "reviewer") == ["--cards", "reviewer"]
        assert run_case.card_flag(args, "search") == []


def test_a1s_cards_are_never_on_a_tests_line(root, tmp_path, monkeypatch, capsys):
    inputs = make_inputs(tmp_path / "inputs")
    monkeypatch.setattr(start_test, "PROFILE_CARDS", ("basis", "a1", "reviewer"))
    for extra in ((), ("--print-only",)):
        assert refusal(capsys, inputs, *extra) == (
            "start_test: refused (exit 2): PROFILE_CARDS names a1: A1's cards are never on a test's line\n"
        )
    assert not (root / "logs").exists()


# ---------------------------------------------------------------- steps 1, 3, 4 and 5: the stops before any line


def test_the_helper_runs_from_the_repositorys_root_only(root, tmp_path, capsys):
    inputs = make_inputs(tmp_path / "inputs")
    (root / "tools" / "sprint" / "run_case.py").unlink()
    assert "start the helper from the repository's root" in refusal(capsys, inputs)


def test_a_test_starts_from_a_main_checkout_only(root, tmp_path, capsys):
    """Where the root's .git is not a folder (a linked worktree's .git is a file) or is not
    there, the helper stops (exit 2), --print-only too, right after the check of run_case.py
    and before anything else is printed (amendment 181, 181.2, item 29; the advising session's
    order of about 20:20 UTC, item 2)."""
    inputs = make_inputs(tmp_path / "inputs")
    words = (
        "start_test: refused (exit 2): this folder is no full clone (its .git is not a folder): a test starts from a "
        "full clone, not from a linked worktree and not from a folder without .git\n"
    )
    (root / ".git").rmdir()
    (root / ".git").write_text("gitdir: C:/made_up/.git/worktrees/made_up\n", encoding="utf-8")
    for extra in ((), ("--print-only",)):
        capsys.readouterr()
        assert start_test.main(argv(inputs, *extra)) == 2
        assert capsys.readouterr() == ("", words)
    (root / ".git").unlink()
    assert refusal(capsys, inputs) == words
    assert not (root / "logs").exists() and not (root / "runs").exists()


def test_the_lines_run_with_the_checkouts_own_python(root, tmp_path, monkeypatch, capsys):
    """The chain and each of its stages run with the Python that starts the helper (run_case
    takes sys.executable for every child): the checkout must have its own .venv folder (the
    advising session's order of about 20:20 UTC, item 2), and this Python must be that virtual
    environment's; else a stop before anything starts, --print-only too."""
    inputs = make_inputs(tmp_path / "inputs")
    base = tmp_path / "made_up_python"
    other = tmp_path / "made_up_venv"
    base.mkdir()
    other.mkdir()
    monkeypatch.setattr(sys, "base_prefix", str(base))
    monkeypatch.setattr(sys, "prefix", str(other))
    no_venv = f"this checkout has no .venv folder ({root / '.venv'})"
    assert REAL_PYTHON_REFUSAL(root) == no_venv  # any virtual environment, where the checkout has no .venv
    (root / ".venv").write_bytes(b"")  # a file of that name is no folder
    assert REAL_PYTHON_REFUSAL(root) == no_venv
    (root / ".venv").unlink()
    (root / ".venv").mkdir()
    monkeypatch.setattr(sys, "prefix", str(base))
    assert REAL_PYTHON_REFUSAL(root).startswith("this Python is no virtual environment's (")
    monkeypatch.setattr(sys, "prefix", str(other))
    assert REAL_PYTHON_REFUSAL(root).startswith("this Python is not the checkout's .venv (")
    monkeypatch.setattr(sys, "prefix", str(root / ".venv"))
    assert REAL_PYTHON_REFUSAL(root) is None
    monkeypatch.setattr(start_test, "python_refusal", REAL_PYTHON_REFUSAL)
    assert start_test.main(argv(inputs, "--print-only")) == 0
    monkeypatch.setattr(sys, "prefix", str(other))
    err = refusal(capsys, inputs, "--print-only")
    assert "this Python is not the checkout's .venv" in err
    assert "start the helper with the checkout's own Python, .venv\\Scripts\\python.exe," in err
    (root / ".venv").rmdir()
    assert f"start_test: refused (exit 2): {no_venv}: start the helper with " in refusal(capsys, inputs)
    assert not (root / "logs").exists()


@pytest.mark.parametrize(
    ("extra", "words"),
    [
        (("--case", "made up"), "--case is not a label"),
        (("--case", "x" * 65), "--case is not a label"),
        (("--case", "made/up"), "--case is not a label"),
        (("--account", "made-up@account"), "--account is not a label"),
        (("--attempt", "0"), "--attempt counts from 1 to 3: a test has at most three attempts"),
        (("--attempt", "4"), "--attempt counts from 1 to 3: a test has at most three attempts"),
    ],
    ids=["space", "too-long", "slash", "account", "attempt-0", "attempt-4"],
)
def test_a_label_that_the_chain_refuses_is_refused(root, tmp_path, capsys, extra, words):
    inputs = make_inputs(tmp_path / "inputs")
    assert words in refusal(capsys, inputs, *extra)
    assert not (root / "runs").exists() and not (root / "logs").exists()


def test_a_used_run_folder_is_refused(root, tmp_path, capsys):
    inputs = make_inputs(tmp_path / "inputs")
    folder = root / run_folder()
    folder.mkdir(parents=True)
    assert start_test.main(argv(inputs, "--print-only")) == 0  # an empty folder is new to the chain
    (folder / "run_case_log.jsonl").write_bytes(b"")
    for step in ("both", "chain"):
        err = refusal(capsys, inputs, "--step", step)
        assert f"{run_folder()}: this run folder is used: an attempt was started there" in err
    assert start_test.main(argv(inputs, "--print-only", "--attempt", "2")) == 0  # the next attempt's folder is new
    (root / run_folder(attempt=2)).write_bytes(b"")  # a file in the folder's place
    assert "this run folder is used: an attempt was started there" in refusal(capsys, inputs, "--attempt", "2")


def test_the_search_step_needs_its_attempts_run_folder(root, tmp_path, capsys):
    inputs = make_inputs(tmp_path / "inputs")
    err = refusal(capsys, inputs, "--step", "search")
    assert "does not exist: --step search runs the search of an attempt whose line 1 ran there" in err
    folder = root / run_folder()
    folder.mkdir(parents=True)
    (folder / "run_case_log.jsonl").write_bytes(b"")
    assert start_test.main(argv(inputs, "--step", "search", "--print-only")) == 0


@pytest.mark.parametrize("machine", ["A", "B", "C"])
def test_each_machine_has_its_own_run_folder(root, tmp_path, capsys, machine):
    """runs\\a_test_LABEL_aN on machine A, runs\\new_test_LABEL_aN on machine B and
    runs\\c_test_LABEL_aN on machine C (rule 15 of RULES.md walls a test's run folder by its
    name): on both lines, in the check of a used folder and in that of --step search; another
    machine's folder is not this machine's."""
    assert start_test.MACHINES == ("A", "B", "C")
    inputs = make_inputs(tmp_path / "inputs")
    own = run_folder(machine, 2)
    plan = plan_of(root, inputs, "--print-only", "--attempt", "2", machine=machine)
    assert plan.run_folder == own
    for line in plan.lines:
        assert line[line.index("--run-folder") + 1] == str(own)
        assert line[line.index("--marker") + 1] == str(Path("logs") / f"notes_{machine}" / "HYSYS_IN_USE_test.md")
    for other in FOLDER_STARTS:
        if other != machine:
            (root / run_folder(other, 2)).mkdir(parents=True)
            (root / run_folder(other, 2) / "run_case_log.jsonl").write_bytes(b"")
    capsys.readouterr()
    assert start_test.main(argv(inputs, "--print-only", "--attempt", "2", machine=machine)) == 0
    err = refusal(capsys, inputs, "--step", "search", "--attempt", "2", machine=machine)
    assert f"{own} does not exist: --step search" in err
    (root / own).mkdir(parents=True)
    (root / own / "run_case_log.jsonl").write_bytes(b"")
    err = refusal(capsys, inputs, "--attempt", "2", machine=machine)
    assert f"{own}: this run folder is used: an attempt was started there" in err
    assert start_test.main(argv(inputs, "--step", "search", "--print-only", "--attempt", "2", machine=machine)) == 0


def status_git(porcelain, asked=None):
    """git whose status, as the working tree's check reads it, shows ``porcelain`` (None: it
    cannot be read); every other git command as stand_in_git."""

    def git(where, args):
        if list(args) == list(start_test.STATUS_ARGS):
            if asked is not None:
                asked.append(list(args))
            return porcelain
        return stand_in_git(where, args)

    return git


def stops_for_the_working_tree(kinds: str) -> str:
    """The whole stop for a working tree that holds more than the protected file: the kinds
    and numbers of its paths, and no path."""
    return (
        f"start_test: refused (exit 2): git status shows {kinds} in the working tree (the helper names no path): "
        "no line starts while it holds any path but tools\\hysys_probes\\results\\probe16_cs4_oracle.hsc, the "
        "protected file of a main checkout, untracked\n"
    )


@pytest.mark.parametrize(
    "porcelain",
    ["", f"?? {PROTECTED}\0", f"?? {PROTECTED.upper()}\0"],
    ids=["clean", "the-protected-file", "the-protected-file-in-other-letters"],
)
def test_the_working_tree_may_hold_the_protected_file_alone(root, tmp_path, monkeypatch, capsys, porcelain):
    """A clean working tree, or one that holds the protected file of a main checkout alone,
    untracked, lets the lines start (Windows names a path in any case of its letters); the
    status is read with each path in full (-z) and each untracked file by itself
    (--untracked-files=all), with no optional lock, so that git writes nothing, once for
    --print-only and once before a line starts."""
    assert start_test.STATUS_ARGS == ("--no-optional-locks", "status", "--porcelain", "-z", "--untracked-files=all")
    assert start_test.PROTECTED == PROTECTED
    inputs = make_inputs(tmp_path / "inputs")
    asked = []
    monkeypatch.setattr(start_test, "git_text", status_git(porcelain, asked))
    monkeypatch.setattr(start_test, "run_line", lambda command, where: (0, False))
    assert start_test.main(argv(inputs, "--print-only")) == 0
    assert start_test.main(argv(inputs, "--step", "chain")) == 0
    assert asked == [list(start_test.STATUS_ARGS)] * 2


@pytest.mark.parametrize(
    ("porcelain", "kinds"),
    [
        (f"?? {PROTECTED}\0?? made_up_inputs/drawing.png\0", "1 untracked path"),
        (f"?? made_up_inputs/drawing.png\0?? made up/answers {OUTSIDE_ASCII}.json\0", "2 untracked paths"),
        ("?? made_up_inputs/\0", "1 untracked path"),
        (f"?? {PROTECTED}.made_up\0", "1 untracked path"),
        (" M sketch2sim/made_up.py\0", "1 modified path"),
        (f"M  made_up_a.py\0MM made_up_b.py\0?? {PROTECTED}\0?? made_up_c.json\0", "1 untracked path, 2 modified paths"),
        ("A  made_up.png\0 D made_up.txt\0 T made_up_link\0", "1 type changed path, 1 added path, 1 deleted path"),
        ("R  made_up_new.json\0made_up_old.json\0", "1 renamed path"),
        ("C  made_up_copy.json\0made_up_first.json\0?? made_up_c.json\0", "1 untracked path, 1 copied path"),
        ("UU made_up.py\0AA made_up_b.py\0", "2 unmerged paths"),
        ("!! made_up_ignored.txt\0", "1 ignored path"),
        (f"A  {PROTECTED}\0", "1 added path"),
        (f" M {PROTECTED}\0", "1 modified path"),
        (f"R  made_up_new.hsc\0{PROTECTED}\0", "1 renamed path"),
    ],
    ids=[
        "a-test-file", "two-files", "a-folder", "a-near-name", "modified", "staged-and-not", "added-deleted-type",
        "renamed", "copied", "unmerged", "ignored", "the-protected-file-added", "the-protected-file-modified",
        "renamed-from-the-protected-file",
    ],
)
def test_any_other_path_in_the_working_tree_stops_the_helper(root, tmp_path, monkeypatch, capsys, porcelain, kinds):
    """Any path of git status but the protected file, untracked, stops the helper (exit 2),
    --print-only too, before any line and any folder, and so does the protected file itself
    in any other state: the message gives the paths' kinds and their numbers, and names no
    path, which may be a test's file (the whole message is known; a rename's or a copy's
    first path counts once). --step search, whose run folder must stand, stops the same way."""
    inputs = make_inputs(tmp_path / "inputs")
    monkeypatch.setattr(start_test, "git_text", status_git(porcelain))
    for extra in ((), ("--print-only",), ("--step", "chain")):
        assert refusal(capsys, inputs, *extra) == stops_for_the_working_tree(kinds)
    assert not (root / "logs").exists() and not (root / "runs").exists()
    (root / run_folder()).mkdir(parents=True)
    (root / run_folder() / "run_case_log.jsonl").write_bytes(b"")
    assert refusal(capsys, inputs, "--step", "search") == stops_for_the_working_tree(kinds)
    assert not (root / "logs").exists()


def test_a_status_that_cannot_be_read_stops_the_helper(root, tmp_path, monkeypatch, capsys):
    inputs = make_inputs(tmp_path / "inputs")
    monkeypatch.setattr(start_test, "git_text", status_git(None))
    for extra in ((), ("--print-only",)):
        err = refusal(capsys, inputs, *extra)
        assert "git status cannot be read: no line starts while it is not known what the working tree holds" in err
    assert not (root / "logs").exists()


@pytest.mark.skipif(shutil.which("git") is None, reason="git is not on this machine")
def test_the_working_trees_check_reads_gits_own_status(tmp_path, monkeypatch):
    """With git itself, in a made-up repository with no global or system configuration: an
    empty working tree, or the protected file alone in folders that git does not track,
    stops nothing; a file in an untracked folder counts by itself, a name with a space or a
    letter outside ASCII as one path, and a file added to the index as added. git's variables
    that name another repository, work tree or index are taken from the process first."""
    for name in GIT_PLACES:
        monkeypatch.delenv(name, raising=False)
    empty = tmp_path / "made_up_gitconfig"
    empty.write_bytes(b"")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(empty))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    repo = tmp_path / "made_up_repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", str(repo)], capture_output=True, check=True, timeout=60)
    assert start_test.status_refusal(repo) is None
    protected = repo.joinpath(*PROTECTED.split("/"))
    protected.parent.mkdir(parents=True)
    protected.write_bytes(b"")
    assert start_test.status_refusal(repo) is None
    (repo / f"made up {OUTSIDE_ASCII}").mkdir()
    (repo / f"made up {OUTSIDE_ASCII}" / "made_up drawing.png").write_bytes(b"")
    expected = stops_for_the_working_tree("1 untracked path")
    assert f"start_test: refused (exit 2): {start_test.status_refusal(repo)}\n" == expected
    (repo / "made_up.txt").write_bytes(b"made up")
    subprocess.run(["git", "-C", str(repo), "add", "made_up.txt"], capture_output=True, check=True, timeout=60)
    expected = stops_for_the_working_tree("1 untracked path, 1 added path")
    assert f"start_test: refused (exit 2): {start_test.status_refusal(repo)}\n" == expected


def tag_git(tag="1" * 40, head="1" * 40, named=None):
    """git with HEAD at ``head`` and the freeze tag at ``tag`` (None: no such commit or tag),
    each commit id of ``named`` resolving to its full commit; else as stand_in_git."""

    def git(where, args):
        args = list(args)
        if args == ["rev-parse", "HEAD"]:
            return None if head is None else head + "\n"
        if args == TAG_ARGS:
            return None if tag is None else tag + "\n"
        if args[:3] == ["rev-parse", "-q", "--verify"] and args[3].endswith("^{commit}"):
            full = (named or {}).get(args[3][: -len("^{commit}")])
            return None if full is None else full + "\n"
        return stand_in_git(where, args)

    return git


def test_no_test_starts_before_the_freeze_tag(root, tmp_path, monkeypatch, capsys):
    """Where the tag test-freeze does not exist, a start stops (exit 2) before any line and
    any folder; --print-only prints the facts ("no tag"), the environment and both lines, and
    then ends with exit 2 and the same reason. --step search stops the same way."""
    inputs = make_inputs(tmp_path / "inputs")
    monkeypatch.setattr(start_test, "git_text", tag_git(tag=None))
    words = (
        "the tag test-freeze does not exist: no frozen test starts before it; or this clone has not fetched it: git "
        "fetch --tags"
    )
    assert refusal(capsys, inputs) == f"start_test: refused (exit 2): {words}\n"
    assert not (root / "logs").exists()
    plan = plan_of(root, inputs, "--print-only")
    capsys.readouterr()
    assert start_test.main(argv(inputs, "--print-only")) == 2
    captured = capsys.readouterr()
    out = captured.out.splitlines()
    assert "start_test: tag test-freeze: no tag" in out and "start_test: HEAD: " + "1" * 40 in out
    assert out[-1] == start_test.ps_line(commands(plan)[2]) and PRINT_ONLY_PASSES not in out
    assert captured.err == f"{WOULD_BE_REFUSED}{words}\n"
    (root / run_folder()).mkdir(parents=True)
    (root / run_folder() / "run_case_log.jsonl").write_bytes(b"")
    assert refusal(capsys, inputs, "--step", "search") == f"start_test: refused (exit 2): {words}\n"


def test_head_must_be_the_tags_commit(root, tmp_path, monkeypatch, capsys):
    """The tag on HEAD's commit lets a start pass; on another commit it stops a start (exit 2)
    with both commits named, and --print-only ends with exit 2 after its print; a HEAD that
    git cannot read stops a start too."""
    inputs = make_inputs(tmp_path / "inputs")
    monkeypatch.setattr(start_test, "run_line", lambda command, where: (0, False))
    monkeypatch.setattr(start_test, "git_text", tag_git(tag="1" * 40))
    assert start_test.main(argv(inputs, "--print-only")) == 0
    assert start_test.main(argv(inputs, "--step", "chain")) == 0
    monkeypatch.setattr(start_test, "git_text", tag_git(tag="2" * 40))
    words = (
        f"HEAD is {'1' * 40}, not the commit of the tag test-freeze ({'2' * 40}): a test starts from the tag's "
        "commit, or from a later commit that Haochen has ruled, named with --head"
    )
    assert refusal(capsys, inputs, "--step", "chain") == f"start_test: refused (exit 2): {words}\n"
    capsys.readouterr()
    assert start_test.main(argv(inputs, "--print-only")) == 2
    captured = capsys.readouterr()
    assert "start_test: tag test-freeze: " + "2" * 40 in captured.out.splitlines()
    assert captured.err == f"{WOULD_BE_REFUSED}{words}\n"
    monkeypatch.setattr(start_test, "git_text", tag_git(head=None))
    err = refusal(capsys, inputs)
    assert err == "start_test: refused (exit 2): HEAD cannot be read (git): no line starts while its commit is not known\n"
    monkeypatch.setattr(start_test, "git_text", tag_git(head=None, tag=None))
    capsys.readouterr()
    assert start_test.main(argv(inputs, "--print-only")) == 2
    out = capsys.readouterr().out.splitlines()
    assert "start_test: HEAD: not read (git)" in out and "start_test: tag test-freeze: no tag, or not read (git)" in out


def test_head_names_a_ruled_commit_after_the_tag(root, tmp_path, monkeypatch, capsys):
    """--head COMMIT: HEAD must be that commit in place of the tag's (equal: a start passes;
    not equal, or no such commit: exit 2), and the tag must still exist; COMMIT is a commit id
    of 7 to 40 hexadecimal digits, else a stop at once, --print-only too, and the commit that
    git reads from it must begin with them (a branch of that name on HEAD's commit: exit 2)."""
    inputs = make_inputs(tmp_path / "inputs")
    monkeypatch.setattr(start_test, "run_line", lambda command, where: (0, False))
    ruled = {"1111111": "1" * 40, "3" * 40: "3" * 40, "5555555": "1" * 40}
    monkeypatch.setattr(start_test, "git_text", tag_git(tag="2" * 40, named=ruled))
    assert start_test.main(argv(inputs, "--print-only", "--head", "1111111")) == 0
    assert start_test.main(argv(inputs, "--step", "chain", "--head", "1111111")) == 0
    words = f"HEAD is {'1' * 40}, not the commit that --head names ({'3' * 40})"
    assert refusal(capsys, inputs, "--head", "3" * 40) == f"start_test: refused (exit 2): {words}\n"
    capsys.readouterr()
    assert start_test.main(argv(inputs, "--print-only", "--head", "3" * 40)) == 2
    assert capsys.readouterr().err == f"{WOULD_BE_REFUSED}{words}\n"
    err = refusal(capsys, inputs, "--head", "4444444")
    assert err == "start_test: refused (exit 2): --head names no commit of this checkout, or more than one: 4444444\n"
    words = (
        f"--head 5555555 does not begin the id of the commit that git reads from it ({'1' * 40}: git reads a branch or a "
        "tag of that name first, and a tag object's id as its commit): give the commit's own id"
    )
    assert refusal(capsys, inputs, "--head", "5555555") == f"start_test: refused (exit 2): {words}\n"
    monkeypatch.setattr(start_test, "git_text", tag_git(tag=None, named=ruled))
    err = refusal(capsys, inputs, "--head", "1111111")
    assert err == (
        "start_test: refused (exit 2): the tag test-freeze does not exist: no frozen test starts before it; or this "
        "clone has not fetched it: git fetch --tags\n"
    )
    for value in ("HEAD", "made-up-branch", "123456", "g" * 7, "1" * 41):
        err = refusal(capsys, inputs, "--print-only", "--head", value)
        assert err == f"start_test: refused (exit 2): --head is no commit id (7 to 40 hexadecimal digits): {value}\n"


def ancestry_git(code, asked=None):
    """git's exit for git merge-base --is-ancestor: ``code`` (None: git cannot start or does
    not end in time); each call recorded in ``asked``; no other git command is read by its
    exit."""

    def git_exit(where, args):
        args = list(args)
        assert args[:2] == ["merge-base", "--is-ancestor"]
        if asked is not None:
            asked.append(args)
        return code

    return git_exit


def test_the_commit_that_head_names_follows_the_tag(root, tmp_path, monkeypatch, capsys):
    """--head passes where git merge-base --is-ancestor ends with exit 0, a start and
    --print-only alike; git is given the tag's full id and the named commit's, never the
    typed text (the advising session's order of about 20:20 UTC, item 1)."""
    inputs = make_inputs(tmp_path / "inputs")
    asked = []
    monkeypatch.setattr(start_test, "git_text", tag_git(tag="2" * 40, named={"1111111": "1" * 40}))
    monkeypatch.setattr(start_test, "git_exit", ancestry_git(0, asked))
    monkeypatch.setattr(start_test, "run_line", lambda command, where: (0, False))
    assert start_test.main(argv(inputs, "--print-only", "--head", "1111111")) == 0
    assert start_test.main(argv(inputs, "--step", "chain", "--head", "1111111")) == 0
    assert asked == [["merge-base", "--is-ancestor", "2" * 40, "1" * 40]] * 2


@pytest.mark.parametrize(
    ("code", "shallow", "words"),
    [
        (1, "false\n", NOT_AFTER),
        (1, "true\n", NOT_AFTER + "; this checkout is shallow: fetch its full history, then start again"),
        (1, None, NOT_AFTER),
        (
            128,
            "true\n",
            "git merge-base --is-ancestor failed (exit 128): no line starts while it is not known whether the "
            "commit follows the tag",
        ),
        (
            None,
            "true\n",
            "git merge-base --is-ancestor failed (exit none): no line starts while it is not known whether the "
            "commit follows the tag",
        ),
    ],
    ids=["not-after-the-tag", "not-after-the-tag-shallow", "not-after-the-tag-unread", "exit-128", "no-exit"],
)
def test_a_commit_that_does_not_follow_the_tag_stops_a_start(root, tmp_path, monkeypatch, capsys, code, shallow, words):
    """Exit 1 of git merge-base --is-ancestor stops a start (exit 2) with both commits named,
    and where git rev-parse --is-shallow-repository prints true, with the word to fetch the
    full history; any other exit, or none, stops it too and names the exit; --print-only prints
    its facts, its environment and both lines, and ends with exit 2 and the same reason last."""
    inputs = make_inputs(tmp_path / "inputs")
    plain = tag_git(tag="2" * 40, named={"1111111": "1" * 40})

    def git(where, args):
        if list(args) == ["rev-parse", "--is-shallow-repository"]:
            return shallow
        return plain(where, args)

    monkeypatch.setattr(start_test, "git_text", git)
    monkeypatch.setattr(start_test, "git_exit", ancestry_git(code))
    assert refusal(capsys, inputs, "--head", "1111111") == f"start_test: refused (exit 2): {words}\n"
    assert not (root / "logs").exists()
    plan = plan_of(root, inputs, "--print-only", "--head", "1111111")
    capsys.readouterr()
    assert start_test.main(argv(inputs, "--print-only", "--head", "1111111")) == 2
    captured = capsys.readouterr()
    assert captured.out.splitlines()[-1] == start_test.ps_line(commands(plan)[2])
    assert captured.err == f"{WOULD_BE_REFUSED}{words}\n"


def test_the_helpers_own_git_has_a_time_limit_and_none_of_gits_places(tmp_path, monkeypatch):
    """git_text and git_exit start git in the checkout's root with a time limit of 60 seconds,
    its output captured (nothing printed), and an environment without GIT_DIR, GIT_WORK_TREE
    and GIT_INDEX_FILE in any case of their letters (git_environment; A-S3's review of the
    build of the order of about 20:20 UTC); where git cannot start or does not end in time,
    git_exit gives None, and so does git_text."""
    assert start_test.OWN_GIT_DROPS == {
        "GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR", "GIT_OBJECT_DIRECTORY",
        "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_CEILING_DIRECTORIES", "GIT_CONFIG_PARAMETERS", "GIT_CONFIG_COUNT",
    }
    assert start_test.OWN_GIT_DROPS <= set(start_test.FOREIGN_ENV)
    assert start_test.git_environment(
        {
            "GIT_DIR": "x", "git_work_tree": "y", "Git_Index_File": "z", "GIT_EDITOR": "e", "PYTHONPATH": "p",
            "GIT_CONFIG_COUNT": "1", "GIT_CEILING_DIRECTORIES": "c",
        }
    ) == {"GIT_EDITOR": "e", "PYTHONPATH": "p"}
    place = str(tmp_path / "made_up_elsewhere")
    for name in start_test.OWN_GIT_DROPS:
        monkeypatch.setenv(name, place)
    seen = []

    def answered(command, **kwargs):
        seen.append((command, kwargs))
        return subprocess.CompletedProcess(command, 0, stdout=b"made-up\n", stderr=b"")

    monkeypatch.setattr(start_test.subprocess, "run", answered)
    assert start_test.git_text(tmp_path, ["rev-parse", "HEAD"]) == "made-up\n"
    assert start_test.git_exit(tmp_path, ["merge-base", "--is-ancestor", "1" * 40, "2" * 40]) == 0
    assert [command for command, _ in seen] == [
        ["git", "rev-parse", "HEAD"], ["git", "merge-base", "--is-ancestor", "1" * 40, "2" * 40]
    ]
    for _, kwargs in seen:
        assert (kwargs["cwd"], kwargs["capture_output"], kwargs["timeout"]) == (tmp_path, True, 60)
        assert not {name.upper() for name in kwargs["env"]} & start_test.OWN_GIT_DROPS
        assert place not in kwargs["env"].values()

    def no_git(*args, **kwargs):
        raise FileNotFoundError("made-up: no git")

    def too_long(*args, **kwargs):
        raise subprocess.TimeoutExpired(["git"], 60)

    for stand_in in (no_git, too_long):
        monkeypatch.setattr(start_test.subprocess, "run", stand_in)
        assert start_test.git_exit(tmp_path, ["merge-base", "--is-ancestor", "1" * 40, "2" * 40]) is None
        assert start_test.git_text(tmp_path, ["rev-parse", "HEAD"]) is None


@pytest.mark.skipif(shutil.which("git") is None, reason="git is not on this machine")
def test_the_tag_and_head_are_read_by_git_itself(tmp_path, monkeypatch, capfd):
    """With git itself, in a made-up repository with no global or system configuration, after
    git's variables that name another repository, work tree or index are taken from the
    process: no tag stops; an annotated tag on HEAD is read as its commit and lets a start
    pass; --head takes a part of an id in capital letters; after a later commit, HEAD is not
    the tag's commit, --head names it and passes, and a branch named with hexadecimal digits
    on that commit does not stand in for a commit's id; a commit before the tag, and a commit
    of another history, are refused (git merge-base --is-ancestor ends with exit 1); git_exit
    prints nothing of git's error text."""
    for name in GIT_PLACES:
        monkeypatch.delenv(name, raising=False)
    empty = tmp_path / "made_up_gitconfig"
    empty.write_bytes(b"")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(empty))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    for role in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{role}_NAME", "made-up")
        monkeypatch.setenv(f"GIT_{role}_EMAIL", "made-up@example.invalid")
    repo = tmp_path / "made_up_repo"
    repo.mkdir()

    def git(*args):
        done = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, check=True, timeout=60)
        return done.stdout.decode("ascii").strip()

    git("init", "-q")
    git("commit", "-q", "--allow-empty", "-m", "made-up zero")
    zero = git("rev-parse", "HEAD")
    git("commit", "-q", "--allow-empty", "-m", "made-up first")
    first, tag = git("rev-parse", "HEAD"), "test-freeze"
    assert start_test.commit_check(repo, tag, None) == (start_test.NO_TAG.format(tag=tag), first, None)
    git("tag", "-a", tag, "-m", "made-up tag")
    assert git("rev-parse", f"refs/tags/{tag}") != first  # an annotated tag is an object of its own
    assert start_test.commit_check(repo, tag, None) == (None, first, first)
    assert start_test.commit_check(repo, tag, first[:9].upper()) == (None, first, first)
    git("commit", "-q", "--allow-empty", "-m", "made-up second")
    second = git("rev-parse", "HEAD")
    reason, head, tagged = start_test.commit_check(repo, tag, None)
    assert (head, tagged) == (second, first)
    assert reason.startswith(f"HEAD is {second}, not the commit of the tag {tag} ({first}): ")
    assert start_test.commit_check(repo, tag, second[:12]) == (None, second, first)
    assert start_test.commit_check(repo, tag, first) == (f"HEAD is {second}, not the commit that --head names ({first})", second, first)
    branch = next(name for name in ("abcdef0", "fedcba9") if not second.startswith(name))
    git("branch", branch, second)
    reason, head, tagged = start_test.commit_check(repo, tag, branch)
    assert reason.startswith(f"--head {branch} does not begin the id of the commit that git reads from it ({second}: ")
    git("checkout", "-q", zero)
    assert git("rev-parse", "--is-shallow-repository") == "false"
    before = start_test.NOT_AFTER_TAG.format(named=zero, tag=tag, tagged=first)
    assert start_test.commit_check(repo, tag, zero) == (before, zero, first)
    git("checkout", "-q", "--orphan", "made_up_side")
    git("commit", "-q", "--allow-empty", "-m", "x")
    side = git("rev-parse", "HEAD")
    elsewhere = start_test.NOT_AFTER_TAG.format(named=side, tag=tag, tagged=first)
    assert start_test.commit_check(repo, tag, side) == (elsewhere, side, first)
    capfd.readouterr()
    assert start_test.git_exit(repo, ["merge-base", "--is-ancestor", first, second]) == 0
    assert start_test.git_exit(repo, ["merge-base", "--is-ancestor", second, first]) == 1
    assert start_test.git_exit(repo, ["merge-base", "--is-ancestor", "f" * 40, first]) == 128
    assert capfd.readouterr() == ("", "")


@pytest.mark.skipif(shutil.which("git") is None, reason="git is not on this machine")
def test_gits_places_in_the_window_stop_a_start_by_name(root, tmp_path, monkeypatch, capsys):
    """With git itself, the temporary root made a made-up repository whose HEAD carries an
    annotated tag test-freeze: where the window holds GIT_DIR, GIT_WORK_TREE and
    GIT_INDEX_FILE (made-up places in a temporary folder, where no repository stands), the
    helper's own git still reads the root, so --print-only prints the root's facts and ends
    with the window's reason alone, which names the three with their lines and no value, with
    --head (git merge-base) too, and a start stops with that reason (A-S3's review of the build
    of the order of about 20:20 UTC)."""
    for name in GIT_PLACES:
        monkeypatch.delenv(name, raising=False)
    empty = tmp_path / "made_up_gitconfig"
    empty.write_bytes(b"")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(empty))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    for role in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{role}_NAME", "made-up")
        monkeypatch.setenv(f"GIT_{role}_EMAIL", "made-up@example.invalid")

    def git(*args):
        done = subprocess.run(["git", "-C", str(root), *args], capture_output=True, check=True, timeout=60)
        return done.stdout.decode("ascii").strip()

    (root / ".git").rmdir()
    git("init", "-q")
    git("add", "tools")
    git("commit", "-q", "-m", "made-up root")
    git("tag", "-a", "test-freeze", "-m", "made-up tag")
    head = git("rev-parse", "HEAD")
    inputs = make_inputs(tmp_path / "inputs")
    monkeypatch.setattr(start_test, "git_text", REAL_GIT_TEXT)
    monkeypatch.setattr(start_test, "git_exit", REAL_GIT_EXIT)
    assert start_test.main(argv(inputs, "--print-only")) == 0
    elsewhere = tmp_path / "made_up_elsewhere"
    for name, place in (("GIT_DIR", elsewhere / ".git"), ("GIT_WORK_TREE", elsewhere), ("GIT_INDEX_FILE", elsewhere / "index")):
        monkeypatch.setenv(name, str(place))
    reason = (
        "this window holds GIT_DIR, GIT_INDEX_FILE and GIT_WORK_TREE, which a test's window holds none of (names only, "
        "never a value): the lines would take them over. Clear them for this window with the lines below, then start "
        "the helper again:\nRemove-Item Env:GIT_DIR\nRemove-Item Env:GIT_INDEX_FILE\nRemove-Item Env:GIT_WORK_TREE"
    )
    for extra in ((), ("--head", head[:9])):
        capsys.readouterr()
        assert start_test.main(argv(inputs, "--print-only", *extra)) == 2
        captured = capsys.readouterr()
        out = captured.out.splitlines()
        assert f"start_test: HEAD: {head}" in out and f"start_test: tag test-freeze: {head}" in out
        assert "start_test: git status --porcelain: 0 lines" in out
        assert captured.err == f"{WOULD_BE_REFUSED}{reason}\n"
        assert str(elsewhere) not in captured.out + captured.err
    assert refusal(capsys, inputs) == f"start_test: refused (exit 2): {reason}\n"
    assert not elsewhere.exists() and not (root / "logs").exists()



def test_the_protected_cases_are_run_searchs_own():
    """The helper holds the protected cases' names itself and never imports run_search (which
    loads config.py and with it .env): they are run_search.PROTECTED_NAMES, read with ast, and
    the second one is the protected file that git status may show (the order of about 21:45
    UTC, item (a))."""
    read = start_test.module_constants(ROOT / "sketch2sim" / "optim" / "run_search.py", ("PROTECTED_NAMES",))
    assert read == {"PROTECTED_NAMES": start_test.PROTECTED_NAMES}
    assert start_test.PROTECTED == "tools/hysys_probes/results/" + start_test.PROTECTED_NAMES[1]
    tree = ast.parse((ROOT / "tools" / "sprint" / "start_test.py").read_text(encoding="utf-8"))
    imported = [alias.name for node in ast.walk(tree) if isinstance(node, ast.Import | ast.ImportFrom) for alias in node.names]
    imported += [node.module or "" for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)]
    assert imported and not any("run_search" in name or name.startswith("sketch2sim") for name in imported)


def move(source: Path, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    source.rename(target)


@pytest.mark.parametrize(
    "change",
    ["probe16-missing", "probe11-missing", "probe11-twice", "probe16-one-level-deeper", "two-folders"],
)
def test_a_protected_case_not_found_once_stops_the_helper(root, tmp_path, capsys, change):
    """Each protected case must be found exactly once in a results folder one level under the
    root's tools folder, and both in one folder, as the chain's light gates find them; else the
    helper stops (exit 2), --print-only too, before anything is printed, naming the file and
    the hand step (the order of about 21:32 UTC, item (a))."""
    inputs = make_inputs(tmp_path / "inputs")
    results = root / "tools" / "hysys_probes" / "results"
    first, second = start_test.PROTECTED_NAMES
    tools = Path.cwd() / "tools"
    found = {"probe16-missing": (second, 0), "probe11-missing": (first, 0), "probe11-twice": (first, 2)}
    if change == "probe16-missing":
        (results / second).unlink()
    elif change == "probe11-missing":
        (results / first).unlink()
    elif change == "probe11-twice":
        (root / "tools" / "made_up" / "results").mkdir(parents=True)
        (root / "tools" / "made_up" / "results" / first).write_bytes(b"")
    elif change == "probe16-one-level-deeper":
        move(results / second, results / "made_up" / second)
        found[change] = (second, 0)
    else:
        move(results / first, root / "tools" / "made_up" / "results" / first)
    if change in found:
        name, times = found[change]
        words = (
            f"the protected case {name} is found {times} times in a results folder one level under {tools}, not once: "
            "the chain's light gates would refuse it, and the attempt would count. Copy it from this machine's main "
            f"checkout into the same path (tools\\hysys_probes\\results\\{name}), keep no other copy under tools, then "
            "start the helper again"
        )
    else:
        words = (
            f"the protected cases lie in 2 folders under {tools}, not one: the chain's light gates would refuse them, "
            "and the attempt would count. Keep both in tools\\hysys_probes\\results alone, then start the helper again"
        )
    for extra in ((), ("--print-only",)):
        capsys.readouterr()
        assert start_test.main(argv(inputs, *extra)) == 2
        assert capsys.readouterr() == ("", f"start_test: refused (exit 2): {words}\n")
    assert not (root / "logs").exists() and not (root / "runs").exists()


def test_the_package_must_lie_under_the_root(root, tmp_path, monkeypatch, capsys):
    """After run_case.py is loaded, the package sketch2sim that it loaded must lie under the
    root, else the helper stops (exit 2), --print-only too, before anything is printed; and so
    where no such package is loaded. package_file reads the package that this process holds:
    in this test process, the one under this checkout's root, which passes (the order of about
    21:45 UTC, item (d))."""
    inputs = make_inputs(tmp_path / "inputs")
    elsewhere = tmp_path / "made_up_other_clone" / "sketch2sim" / "__init__.py"
    here = Path.cwd()
    words = (
        f"the package sketch2sim that tools\\sprint\\run_case.py loaded lies at {elsewhere}, not under this root "
        f"({here}): the lines would run that folder's code. Give this copy its own .venv, made in this folder, then "
        "start the helper again"
    )
    none = (
        "the package sketch2sim is not loaded with tools\\sprint\\run_case.py: no line starts while it is not known "
        "which folder's sketch2sim the lines would run"
    )
    for place, reason in ((elsewhere, words), (None, none)):
        monkeypatch.setattr(start_test, "package_file", lambda place=place: place)
        for extra in ((), ("--print-only",)):
            capsys.readouterr()
            assert start_test.main(argv(inputs, *extra)) == 2
            assert capsys.readouterr() == ("", f"start_test: refused (exit 2): {reason}\n")
    assert not (root / "logs").exists()
    sibling = root.parent / (root.name + "_other") / "sketch2sim" / "__init__.py"
    assert start_test.package_refusal(root, sibling) is not None
    assert start_test.package_refusal(root, root / "sketch2sim" / "__init__.py") is None
    assert start_test.package_refusal(Path(str(root).upper()), root / "sketch2sim" / "__init__.py") is None
    assert REAL_PACKAGE_FILE() is not None
    assert start_test.package_refusal(ROOT, REAL_PACKAGE_FILE()) is None
    monkeypatch.setitem(sys.modules, "sketch2sim", SimpleNamespace(__file__=str(elsewhere)))
    assert REAL_PACKAGE_FILE() == elsewhere
    monkeypatch.delitem(sys.modules, "sketch2sim")
    assert REAL_PACKAGE_FILE() is None


def test_a_start_needs_the_key(root, tmp_path, monkeypatch, capsys):
    """Where this window holds no OPENAI_API_KEY and no line of the root's .env sets it (no
    .env at all among them), a start stops (exit 2) before any line and any folder, and
    --print-only ends with exit 2 and the same reason; where both hold the key, a fact says
    that the window's wins. Presence only: no value is printed (the order of about 21:32 UTC,
    item (b))."""
    inputs = make_inputs(tmp_path / "inputs")
    value = "made-up-value-0452"
    monkeypatch.delenv("OPENAI_API_KEY")
    no_file = (
        "this window holds no OPENAI_API_KEY and the root holds no .env: the first model call would fail inside the "
        "fork's stage, and the attempt would count. Put this copy's key file (.env) into the root, then start the "
        "helper again"
    )
    assert refusal(capsys, inputs) == f"start_test: refused (exit 2): {no_file}\n"
    assert not (root / "logs").exists()
    capsys.readouterr()
    assert start_test.main(argv(inputs, "--print-only")) == 2
    assert capsys.readouterr().err == f"{WOULD_BE_REFUSED}{no_file}\n"
    (root / ".env").write_text(f"# OPENAI_API_KEY={value}\nMADE_UP_NAME={value}\n", encoding="utf-8")
    no_line = no_file.replace("the root holds no .env", "no line of the root's .env sets it")
    assert refusal(capsys, inputs) == f"start_test: refused (exit 2): {no_line}\n"
    monkeypatch.setattr(start_test, "run_line", lambda command, where: (0, False))
    (root / ".env").write_text(f"OPENAI_API_KEY={value}\n", encoding="utf-8")
    capsys.readouterr()
    assert start_test.main(argv(inputs, "--step", "chain")) == 0
    captured = capsys.readouterr()
    assert KEY_BOTH_LINE not in captured.out.splitlines() and value not in captured.out + captured.err
    monkeypatch.setenv("OPENAI_API_KEY", "made-up-value-0453")
    for extra in (("--step", "chain"), ("--print-only",)):
        capsys.readouterr()
        assert start_test.main(argv(inputs, *extra)) == 0
        captured = capsys.readouterr()
        out = captured.out.splitlines()
        assert out.index(KEY_BOTH_LINE) == out.index(ACCOUNT_START + "none") + 1
        assert value not in captured.out + captured.err and "made-up-value-0453" not in captured.out + captured.err


def test_dot_envs_settings_stop_a_start(root, tmp_path, monkeypatch, capsys):
    """A line of the root's .env that sets a variable that the window's check would refuse
    stops a start (exit 2), --print-only last with exit 2, naming each, never a value or a
    line, the live switch among them (a clean copy's key file holds no S2S_ line: amendment
    186, 186.2, item 5); the key and any other name stop nothing. The names are read as
    config.py's load_dotenv reads them (comments, lines without =, "export ", UTF-16 and
    UTF-8 with their marks), and a .env that cannot be read stops a start with the error's
    type alone (the order of about 21:32 UTC, item (c))."""
    inputs = make_inputs(tmp_path / "inputs")
    value = "made-up-value-0454"
    dotenv = root / ".env"
    dotenv.write_text(
        "\n".join([
            f"# S2S_COMMENTED={value}",
            f"OPENAI_API_KEY={value}",
            f"S2S_FIXER_MODEL={value}",
            f"export pythonpath = {value}",
            "  S2S_OPTIM_LIVE_LLM=1",
            f"DESCRIPTOR_MAX_IMAGE_WIDTH={value}",
            f"MADE_UP_OTHER={value}",
            f"no equals sign {value}",
            f"={value}",
            "",
        ]),
        encoding="utf-8",
    )
    assert start_test.env_file_names(dotenv) == [
        "OPENAI_API_KEY", "S2S_FIXER_MODEL", "pythonpath", "S2S_OPTIM_LIVE_LLM", "DESCRIPTOR_MAX_IMAGE_WIDTH",
        "MADE_UP_OTHER",
    ]
    reason = (
        "the root's .env sets DESCRIPTOR_MAX_IMAGE_WIDTH, S2S_FIXER_MODEL, S2S_OPTIM_LIVE_LLM and pythonpath (names "
        "only, never a value), which a test takes from no .env (a clean copy's key file holds its key and no S2S_ line: "
        "amendment 186, 186.2, item 5): sketch2sim/config.py would load them into each line and stage that does not "
        "hold them (load_dotenv), with no trace on the command line. Take those lines out of .env by hand, then start "
        "the helper again"
    )
    err = refusal(capsys, inputs)
    assert err == f"start_test: refused (exit 2): {reason}\n" and value not in err
    assert not (root / "logs").exists()
    capsys.readouterr()
    assert start_test.main(argv(inputs, "--print-only")) == 2
    captured = capsys.readouterr()
    assert captured.err == f"{WOULD_BE_REFUSED}{reason}\n" and value not in captured.out + captured.err
    dotenv.write_bytes(f"S2S_MADE_UP={value}\r\nOPENAI_API_KEY={value}\r\n".encode("utf-16"))
    assert start_test.env_file_names(dotenv) == ["S2S_MADE_UP", "OPENAI_API_KEY"]
    one = (
        "the root's .env sets {name} (names only, never a value), which a test takes from no .env (a clean copy's key "
        "file holds its key and no S2S_ line: amendment 186, 186.2, item 5): sketch2sim/config.py would load it into "
        "each line and stage that does not hold it (load_dotenv), with no trace on the command line. Take that line "
        "out of .env by hand, then start the helper again"
    )
    assert refusal(capsys, inputs) == f"start_test: refused (exit 2): {one.format(name='S2S_MADE_UP')}\n"
    dotenv.write_bytes(b"\xef\xbb\xbfS2S_MADE UP=" + value.encode("ascii") + b"\n")
    assert start_test.env_file_names(dotenv) == ["S2S_MADE UP"]
    assert "sets a name that is no plain name (not shown) (names only" in refusal(capsys, inputs)
    dotenv.write_bytes(b"\xff\xfe\x41")  # UTF-16 by its mark, with an odd count of bytes: it does not decode
    assert refusal(capsys, inputs) == (
        "start_test: refused (exit 2): the root's .env cannot be read for the names of its lines (UnicodeDecodeError): "
        "no line starts while it is not known which settings it gives the lines\n"
    )
    dotenv.write_text(f"OPENAI_API_KEY={value}\nS2S_OPTIM_LIVE_LLM=1\n", encoding="utf-8")
    err = refusal(capsys, inputs)
    assert err == f"start_test: refused (exit 2): {one.format(name='S2S_OPTIM_LIVE_LLM')}\n" and value not in err
    dotenv.write_text(f"OPENAI_API_KEY={value}\nMADE_UP_OTHER={value}\n", encoding="utf-8")
    monkeypatch.setattr(start_test, "run_line", lambda command, where: (0, False))
    capsys.readouterr()
    assert start_test.main(argv(inputs, "--step", "chain")) == 0

    def unreadable(path):
        raise PermissionError(f"made-up {value}")

    monkeypatch.setattr(start_test, "env_file_names", unreadable)
    err = refusal(capsys, inputs, "--attempt", "2")
    assert err == (
        "start_test: refused (exit 2): the root's .env cannot be read for the names of its lines (PermissionError): no "
        "line starts while it is not known which settings it gives the lines\n"
    )


def test_a_ctrl_c_while_a_line_starts_waits_for_its_child(tmp_path, monkeypatch):
    """A Ctrl+C that comes while a line starts is held until the child is in the helper's hand,
    and counts as one that came while the line ran: the helper waits for the child's own end
    and starts it once; afterwards, and after a start that fails, the handler of SIGINT is the
    one it was (the order of about 21:32 UTC, item (g))."""
    original = signal.getsignal(signal.SIGINT)
    made = []

    def popen(command, cwd=None):
        signal.getsignal(signal.SIGINT)(signal.SIGINT, None)
        made.append(FakeChild(command, cwd, 0))
        return made[-1]

    monkeypatch.setattr(start_test.subprocess, "Popen", popen)
    try:
        answer = REAL_RUN_LINE(["made_up_program", "--made-up"], tmp_path)
    except KeyboardInterrupt:
        pytest.fail("a Ctrl+C while the line started reached the helper")
    assert answer == (7, True)
    assert len(made) == 1 and made[0].waits == 1 and made[0].ended == []
    assert signal.getsignal(signal.SIGINT) is original
    made.clear()

    def popen_then_ctrl_c(command, cwd=None):
        made.append(FakeChild(command, cwd, 1))
        return made[-1]

    monkeypatch.setattr(start_test.subprocess, "Popen", popen_then_ctrl_c)
    assert REAL_RUN_LINE(["made_up_program"], tmp_path) == (7, True)
    assert len(made) == 1 and made[0].waits == 2
    assert signal.getsignal(signal.SIGINT) is original

    def refused(command, cwd=None):
        raise OSError("made-up failure")

    monkeypatch.setattr(start_test.subprocess, "Popen", refused)
    with pytest.raises(OSError, match="made-up failure"):
        REAL_RUN_LINE(["made_up_program"], tmp_path)
    assert signal.getsignal(signal.SIGINT) is original


def test_the_last_line_of_a_start_names_the_run_folder_its_level_json_and_the_exit(root, tmp_path, monkeypatch, capsys):
    """At the end of every start, one line: the run folder (absolute), its level.json ("there"
    or "not there") and the helper's exit code (the order of about 21:32 UTC, item (f))."""
    inputs = make_inputs(tmp_path / "inputs")

    def stand_in(command, where):
        folder = Path(where) / run_folder()
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "level.json").write_bytes(b"{}")
        return 4, False

    monkeypatch.setattr(start_test, "run_line", stand_in)
    capsys.readouterr()
    assert start_test.main(argv(inputs)) == 4
    out = capsys.readouterr().out.splitlines()
    assert out[-2] == key_attempt(1)
    assert out[-1] == end_line(1, "there", 4)


@pytest.mark.skipif(shutil.which("git") is None, reason="git is not on this machine")
def test_a_clean_copys_own_files_stop_nothing_in_the_status_check(tmp_path, monkeypatch):
    """With git itself and this repository's own .gitignore in a made-up clone: the files that a
    clean copy holds beside git's (.venv, .env, logs, runs and an egg-info folder) and the
    protected case that git does not hold stop nothing in the working tree's check, and any
    other file still does (the order of about 21:32 UTC, item (h)). No global or system
    configuration of git, and no default excludes file of the machine (XDG_CONFIG_HOME names
    an empty folder), so that only the repository's .gitignore keeps those files out."""
    for name in GIT_PLACES:
        monkeypatch.delenv(name, raising=False)
    empty = tmp_path / "made_up_gitconfig"
    empty.write_bytes(b"")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(empty))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    (tmp_path / "made_up_xdg").mkdir()
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "made_up_xdg"))
    for role in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{role}_NAME", "made-up")
        monkeypatch.setenv(f"GIT_{role}_EMAIL", "made-up@example.invalid")
    clone = tmp_path / "made_up_clone"
    clone.mkdir()

    def git(*args):
        subprocess.run(["git", "-C", str(clone), *args], capture_output=True, check=True, timeout=60)

    git("init", "-q")
    shutil.copyfile(ROOT / ".gitignore", clone / ".gitignore")
    results = clone / "tools" / "hysys_probes" / "results"
    results.mkdir(parents=True)
    (results / start_test.PROTECTED_NAMES[0]).write_bytes(b"made up")
    git("add", ".gitignore", "tools")
    git("commit", "-q", "-m", "made-up clone")
    assert start_test.status_refusal(clone) is None
    for folder in (".venv/Scripts", "logs/notes_A", "runs/made_up_run", "sketch2sim.egg-info"):
        (clone / folder).mkdir(parents=True)
        (clone / folder / "made_up.txt").write_bytes(b"made up")
    (clone / ".env").write_bytes(b"MADE_UP_NAME=made-up\n")
    (results / start_test.PROTECTED_NAMES[1]).write_bytes(b"made up")
    assert start_test.status_refusal(clone) is None
    (clone / "made_up.txt").write_bytes(b"made up")
    assert start_test.status_refusal(clone).startswith("git status shows 1 untracked path in the working tree ")


@pytest.mark.parametrize("folder", ["notes_A", "notes_B"])
def test_a_standing_marker_is_refused(root, tmp_path, capsys, folder):
    """A marker in logs\\notes_A, or in another logs\\notes_* folder (where the chain reads
    markers too), stops the helper, with the words to check by hand that no HYSYS runs and no
    other run uses the machine, and to delete the stale marker file by hand; a note that is no
    marker stops nothing."""
    inputs = make_inputs(tmp_path / "inputs")
    notes = root / "logs" / folder
    notes.mkdir(parents=True)
    (notes / "made_up_note.md").write_bytes(b"")
    assert start_test.main(argv(inputs, "--print-only")) == 0
    (notes / "HYSYS_IN_USE_made-up.md").write_bytes(b"")
    assert refusal(capsys, inputs) == (
        f"start_test: refused (exit 2): a HYSYS marker stands ({Path('logs') / folder / 'HYSYS_IN_USE_made-up.md'}): "
        "no line starts while one stands (a stop at the chain's first HYSYS stage would count as an attempt); check "
        "by hand that no HYSYS runs and that no other run uses this machine; then delete the stale marker file by "
        "hand (RULES.md, section 5)\n"
    )


@pytest.mark.parametrize(
    ("table", "shown"),
    [
        (Table(), NOTHING_LISTED),
        (
            Table([4242], {4242: processes.Entry(threads=0, started=1)}),
            "listed 4242; running none; ended 4242; unreadable none",
        ),
    ],
    ids=["nothing-listed", "an-entry-with-no-thread"],
)
def test_the_chains_census_lets_a_start_pass(root, tmp_path, monkeypatch, capsys, table, shown):
    """Nothing listed, or an entry with no thread (a process that has ended and that tasklist
    still lists): the chain's census lets its stages start, so the helper passes, --print-only
    and a start alike, and prints the census's line first."""
    inputs = make_inputs(tmp_path / "inputs")
    monkeypatch.setattr(start_test, "process_table", lambda module: table)
    monkeypatch.setattr(start_test, "run_line", lambda command, where: (0, False))
    for extra in (("--print-only",), ("--step", "chain")):
        capsys.readouterr()
        assert start_test.main(argv(inputs, *extra)) == 0
        assert capsys.readouterr().out.splitlines()[0] == CENSUS_START + shown


@pytest.mark.parametrize(
    ("table", "shown", "words"),
    [
        (
            Table([4242], {4242: processes.Entry(threads=12, started=1)}),
            "listed 4242; running 4242; ended none; unreadable none",
            "AspenHysys.exe is running (PID 4242). Close HYSYS and start again.",
        ),
        (
            Table([4242]),
            "listed 4242; running none; ended none; unreadable 4242",
            "the thread count of a listed AspenHysys.exe could not be read (PID 4242), so it is counted as running. "
            "Close HYSYS and start again.",
        ),
        (
            Table([4242, 77], {4242: processes.Entry(threads=0, started=1)}, entries_error="made-up failure"),
            "listed 77, 4242; running none; ended none; unreadable 77, 4242",
            "the thread count of a listed AspenHysys.exe could not be read (PID 77, 4242), so it is counted as "
            "running. Close HYSYS and start again.",
        ),
        (
            Table(listing_error="made-up failure of the list"),
            NOTHING_LISTED,
            "the HYSYS processes could not be listed (made-up failure of the list); nothing is started",
        ),
    ],
    ids=["one-running", "one-unreadable", "the-thread-counts-cannot-be-read", "a-listing-error"],
)
def test_the_chains_census_stops_a_start_where_the_chain_would_stop(
    root, tmp_path, monkeypatch, capsys, table, shown, words
):
    """An entry with a thread or more, one whose thread count cannot be read, a Get-Process call
    that failed (every listed entry unreadable, the one with no thread too), or a listing that
    failed: the chain's census lets no stage start, so the helper stops (exit 2), --print-only
    too, with the census's own words after its line, before any line and any folder."""
    inputs = make_inputs(tmp_path / "inputs")
    monkeypatch.setattr(start_test, "process_table", lambda module: table)
    for extra in ((), ("--print-only",)):
        capsys.readouterr()
        assert start_test.main(argv(inputs, *extra)) == 2
        captured = capsys.readouterr()
        assert captured.out.splitlines() == [CENSUS_START + shown]
        assert captured.err == f"start_test: refused (exit 2): {words}\n"
    assert not (root / "logs").exists() and not (root / "runs").exists()


def test_the_census_is_the_chains_own(root, tmp_path, monkeypatch, capsys):
    """The helper's table is the chain's, run_case.processes.WindowsProcessTable() (a stand-in
    module shows the call; in a test the repository's guard refuses the real table, as it
    refuses it to the chain), its census is run_case.processes.census, and a census that
    cannot be taken at all stops the helper (exit 2)."""
    made = object()
    assert REAL_PROCESS_TABLE(SimpleNamespace(processes=SimpleNamespace(WindowsProcessTable=lambda: made))) is made
    with pytest.raises(RealHysysRefused):
        REAL_PROCESS_TABLE(run_case)
    assert start_test.HYSYS_IMAGE == run_case.processes.IMAGE == processes.IMAGE
    inputs = make_inputs(tmp_path / "inputs")
    table, given = Table(), []
    real = run_case.processes.census

    def recorded(found):
        given.append(found)
        return real(found)

    monkeypatch.setattr(start_test, "process_table", lambda module: table)
    monkeypatch.setattr(run_case.processes, "census", recorded)
    assert start_test.main(argv(inputs, "--print-only")) == 0
    assert given == [table]

    def broken(found):
        raise ValueError("made-up failure")

    monkeypatch.setattr(run_case.processes, "census", broken)
    assert refusal(capsys, inputs) == (
        "start_test: refused (exit 2): the chain's census of the HYSYS processes cannot be taken (ValueError: "
        "made-up failure): no line starts while it is not known whether an AspenHysys.exe runs\n"
    )


def test_an_inputs_folder_that_cannot_be_listed_stops_the_helper(root, tmp_path, monkeypatch, capsys):
    """An OSError while the folder that --inputs names is listed stops the helper (exit 2),
    --print-only too, and the message names the error's type only, never a file of the folder
    (the advising session's order of about 20:20 UTC, item 6)."""
    inputs = make_inputs(tmp_path / "inputs")

    def unlistable(folder):
        raise PermissionError(13, "made-up failure", str(folder / "made_up_secret.json"))

    monkeypatch.setattr(start_test, "top_files", unlistable)
    for extra in ((), ("--print-only",)):
        assert refusal(capsys, inputs, *extra) == (
            "start_test: refused (exit 2): the folder that --inputs names, or a file named on the line, cannot be "
            "listed or checked (PermissionError): no line starts while the test's files are not known\n"
        )
    assert not (root / "logs").exists()


def test_a_notes_folder_that_cannot_be_made_stops_a_start(root, tmp_path, capsys):
    """Where logs\\notes_A cannot be made (here a file stands where the folder logs would be),
    a start stops (exit 2) with the error's type, before any line; --print-only makes no
    folder and passes (the same order, item 6)."""
    inputs = make_inputs(tmp_path / "inputs")
    (root / "logs").write_bytes(b"")
    assert start_test.main(argv(inputs, "--print-only")) == 0
    err = refusal(capsys, inputs)
    start = f"start_test: refused (exit 2): the folder {Path('logs') / 'notes_A'} cannot be made ("
    assert err.startswith(start) and err.endswith("): the chain writes its marker there\n")
    kind = err[len(start) : err.index(")", len(start))]
    assert issubclass(getattr(builtins, kind), OSError)


class Stream:
    """A stand-in of a standard stream: only whether it is the console."""

    def __init__(self, console: bool):
        self.console = console

    def isatty(self) -> bool:
        return self.console


def test_a_line_starts_only_with_the_console_passed_through(root, tmp_path, monkeypatch, capsys):
    """Where the helper's input or output is a pipe or a file, no line starts (exit 2) and
    nothing is made; --print-only starts nothing and needs no console."""
    assert REAL_CONSOLE_ATTACHED([Stream(True), Stream(True), Stream(True)]) is True
    for streams in (
        [Stream(False), Stream(True), Stream(True)],
        [Stream(True), Stream(False), Stream(True)],
        [Stream(True), Stream(True), Stream(False)],
        [None, Stream(True), Stream(True)],
        [object()],
    ):
        assert REAL_CONSOLE_ATTACHED(streams) is False
    inputs = make_inputs(tmp_path / "inputs")
    monkeypatch.setattr(start_test, "console_attached", lambda: False)
    err = refusal(capsys, inputs)
    assert "the helper's input or output is not the console (a pipe or a file" in err
    assert not (root / "logs").exists()
    assert start_test.main(argv(inputs, "--print-only")) == 0


# ---------------------------------------------------------------- steps 7 and 8: what is printed and started


def test_print_only_starts_no_process(root, tmp_path, monkeypatch, capsys):
    """--print-only makes the checks, prints the facts and both lines and starts nothing: no
    line, and of git only the working tree's check, HEAD, the tag and the facts' status; it
    makes no folder either. The process table and git are the fixture's stand-ins here: the
    real --print-only also starts tasklist (and Get-Process where an entry is listed) and
    git, as steps 4, 5 and 7 ask."""
    inputs = make_inputs(tmp_path / "inputs")
    plan = plan_of(root, inputs, "--print-only")

    def no_process(*args, **kwargs):
        raise AssertionError("a process started")

    asked = []

    def git(where, args):
        asked.append(list(args))
        return stand_in_git(where, args)

    monkeypatch.setattr(start_test, "run_line", REAL_RUN_LINE)
    monkeypatch.setattr(start_test, "git_text", git)
    monkeypatch.setattr(start_test.subprocess, "Popen", no_process)
    monkeypatch.setattr(start_test.subprocess, "run", no_process)
    capsys.readouterr()
    assert start_test.main(argv(inputs, "--print-only")) == 0
    out = capsys.readouterr().out.splitlines()
    for command in commands(plan).values():
        assert start_test.ps_line(command) in out
    assert facts_in(out) == [
        "start_test: HEAD: " + "1" * 40,
        "start_test: tag test-freeze: " + "1" * 40,
        "start_test: git status --porcelain: 0 lines",
        NODE_START + "made-up-node",
        ACCOUNT_START + "none",
        HELD_START + "none",
    ]
    assert asked == [list(start_test.STATUS_ARGS), ["rev-parse", "HEAD"], TAG_ARGS, list(start_test.FACT_STATUS_ARGS)]
    assert out[-1] == PRINT_ONLY_PASSES
    assert not (root / "logs").exists() and not (root / "runs").exists()


def test_print_only_prints_the_environment_of_the_two_lines(root, tmp_path, capsys):
    """After the roles and before the two lines, --print-only prints a sentence for each
    variable of the lines' environment with the one PowerShell line that the window takes,
    or with no line where the chain sets the variable itself (the live switch) or the window
    keeps it (the model account); the client's time limit, which the chain sets for some
    children only, takes its line, and so does each setting that config.py reads without the
    prefix; last, the names of those variables that the window holds. A run that starts the
    lines prints none of the environment."""
    inputs = make_inputs(tmp_path / "inputs")
    capsys.readouterr()
    assert start_test.main(argv(inputs, "--print-only")) == 0
    out = capsys.readouterr().out.splitlines()
    first, last = out.index(ENVIRONMENT), out.index("start_test: line 1, the chain to the accepted base:")
    assert first == 13  # after the census's line, the first line, the six of the roles and the five facts
    block = out[first + 1 : last]
    live, limit = run_case.LIVE_ENV, run_case.CLIENT_TIMEOUT_ENV
    assert (live, limit) == ("S2S_OPTIM_LIVE_LLM", "S2S_LLM_TIMEOUT")
    unprefixed = start_test.unprefixed(READ_SETTINGS(ROOT))
    assert unprefixed == ["DESCRIPTOR_MAX_IMAGE_WIDTH"]
    assert READ_ACCOUNT(ROOT) == ("OPENAI_API_KEY", "OPENAI_BASE_URL", "OPENAI_ORG_ID", "OPENAI_PROJECT_ID")
    assert [line for line in block if not line.startswith("start_test: ")] == [
        f"Remove-Item Env:{limit} -ErrorAction SilentlyContinue",
        "Get-ChildItem Env:S2S_* | Remove-Item",
        "Remove-Item Env:DESCRIPTOR_MAX_IMAGE_WIDTH -ErrorAction SilentlyContinue",
    ]
    sentences = [line for line in block if line.startswith("start_test: ")]
    assert len(sentences) == 7 and len(block) == 10
    assert sentences[0].startswith(f"start_test: {live}, the live switch: the chain sets it itself, from --live-llm, ")
    assert "for basis, loop, reviewer and search (loop and search with --agents on, which both lines give)" in sentences[0]
    assert sentences[0].endswith("; this window needs no line for it")
    assert sentences[1].startswith(f"start_test: {limit}, the model client's time limit: the chain sets it itself, ")
    assert "for basis, reviewer and search; every other child" in sentences[1] and sentences[1].endswith(":")
    assert block[block.index(sentences[1]) + 1] == f"Remove-Item Env:{limit} -ErrorAction SilentlyContinue"
    assert sentences[2].startswith("start_test: every other S2S_ variable") and sentences[2].endswith(":")
    assert "S2S_HYSYS_KEEP_OPEN among them" in sentences[2]
    assert '"S2S_HYSYS_KEEP_OPEN": "0"' in (ROOT / "tools" / "sprint" / "run_case.py").read_text(encoding="utf-8")
    assert block[block.index(sentences[2]) + 1] == "Get-ChildItem Env:S2S_* | Remove-Item"
    assert sentences[3].startswith("start_test: DESCRIPTOR_MAX_IMAGE_WIDTH, which sketch2sim/config.py reads without ")
    assert block[block.index(sentences[3]) + 1] == "Remove-Item Env:DESCRIPTOR_MAX_IMAGE_WIDTH -ErrorAction SilentlyContinue"
    assert sentences[4].startswith(
        "start_test: OPENAI_API_KEY, OPENAI_BASE_URL, OPENAI_ORG_ID and OPENAI_PROJECT_ID, the model account's, "
    )
    assert sentences[4].endswith("the helper reads none of them, and no line")
    assert sentences[5].startswith("start_test: .env: ") and "the helper reads the names of its lines, never a value" in sentences[5]
    assert block[-1] == sentences[6] == HELD_START + "none"


def test_the_environment_is_the_chains_as_its_code_reads_it(root, tmp_path, monkeypatch, capsys):
    """The sentences hold what run_case does with the composed lines: the live switch for each
    of its live children, the client's limit for those of CLIENT_TIMEOUT_AGENTS and not for the
    fork or the loop, which keep the window's; the names are those that run_case, config.py
    and llm.py give. A config.py that cannot be read stops --print-only and a start alike (a
    start needs its names for the window's check of step 7); a run_case that names none of
    its environment stops --print-only, never a start of the lines."""
    inputs = make_inputs(tmp_path / "inputs")
    for line in plan_of(root, inputs, "--print-only").lines:
        args = run_case.parse(line)
        assert all(run_case.runs_live(args, child) for child in run_case.LIVE_CHILDREN)
        assert all(run_case.sets_client_timeout(args, child) for child in run_case.CLIENT_TIMEOUT_AGENTS)
        assert not any(run_case.sets_client_timeout(args, child) for child in ("fork", "loop"))
    settings = READ_SETTINGS(ROOT)
    assert {"S2S_LLM_TIMEOUT", "S2S_FIXER_MODEL", "S2S_CONFIGURATION_MODEL", "DESCRIPTOR_MAX_IMAGE_WIDTH"} <= set(settings)
    made_up = SimpleNamespace(
        LIVE_ENV="MADE_UP_SWITCH",
        LIVE_CHILDREN=("made_a", "made_b"),
        AGENT_CHILDREN=("made_b",),
        CLIENT_TIMEOUT_ENV="MADE_UP_LIMIT",
        CLIENT_TIMEOUT_AGENTS={"made_a": "made_a"},
    )
    variables = start_test.environment(made_up, ("S2S_MADE_UP", "MADE_UP_WIDTH"), ("OPENAI_MADE_UP",))
    (live, none), (limit, line), (rest, rest_line), (width, width_line), (account, no_line), (dotenv, nothing) = variables
    assert none is None and no_line is None and nothing is None
    assert live.startswith("MADE_UP_SWITCH, the live switch: ") and "for made_a and made_b (made_b with --agents on" in live
    assert limit.startswith("MADE_UP_LIMIT, the model client's time limit: ") and "for made_a; every other child" in limit
    assert line == "Remove-Item Env:MADE_UP_LIMIT -ErrorAction SilentlyContinue"
    assert rest_line == "Get-ChildItem Env:S2S_* | Remove-Item"
    assert width.startswith("MADE_UP_WIDTH, which sketch2sim/config.py reads without the S2S_ prefix: ")
    assert width_line == "Remove-Item Env:MADE_UP_WIDTH -ErrorAction SilentlyContinue"
    assert account.startswith("OPENAI_MADE_UP, the model account's, which sketch2sim/llm.py reads: ")
    assert dotenv.startswith(".env: ")
    assert [text for text, _ in start_test.environment(made_up, (), ())] == [live, limit, rest, dotenv]
    with pytest.raises(start_test.Refused, match="does not name the environment of its children"):
        start_test.environment(SimpleNamespace(LIVE_ENV="MADE_UP_SWITCH"), (), ())
    monkeypatch.setattr(start_test, "run_line", lambda command, where: (0, False))

    def unreadable(where):
        raise OSError("made-up failure")

    monkeypatch.setattr(start_test, "setting_names", unreadable)
    for extra, words in (
        (("--print-only",), "sketch2sim/config.py or sketch2sim/llm.py cannot be read for the environment of the two lines"),
        (("--step", "chain"), "sketch2sim/config.py cannot be read for the check of this window's variables"),
    ):
        err = refusal(capsys, inputs, *extra)
        assert err.replace("\\", "/") == f"start_test: refused (exit 2): {words} (OSError)\n"
    monkeypatch.setattr(start_test, "setting_names", lambda where: READ_SETTINGS(ROOT))
    monkeypatch.delattr(run_case, "CLIENT_TIMEOUT_AGENTS")
    assert "does not name the environment of its children" in refusal(capsys, inputs, "--print-only")
    assert start_test.main(argv(inputs, "--step", "chain")) == 0


def test_the_windows_variables_stop_a_start(root, tmp_path, monkeypatch, capsys):
    """Where this window holds a variable that --print-only lists as to be emptied (every S2S_
    variable but the live switch, and each setting that config.py reads without the prefix),
    a start stops (exit 2) before any line and any folder, naming each, never a value, with
    the PowerShell line that clears it for this window; --print-only names them last in the
    environment, prints both lines, and then ends with exit 2 and the same reason. The live
    switch (for which --print-only gives no line: the chain sets it itself), the model
    account's variables, the key's among them, and any other variable stop nothing; the live
    switch is named among the facts all the same. The variables of git and of Python of
    FOREIGN_ENV stop a start too, each by itself and all at once (the advising session's order
    of about 20:20 UTC, item 3)."""
    inputs = make_inputs(tmp_path / "inputs")
    value = "made-up-value-0451"
    for name in ("OPENAI_API_KEY", "MADE_UP_OTHER", run_case.LIVE_ENV):
        monkeypatch.setenv(name, value)
    monkeypatch.setattr(start_test, "run_line", lambda command, where: (0, False))
    for extra in (("--print-only",), ("--step", "chain")):
        capsys.readouterr()
        assert start_test.main(argv(inputs, *extra)) == 0
        assert HELD_START + run_case.LIVE_ENV in capsys.readouterr().out.splitlines()
    shutil.rmtree(root / "logs")
    for name in ("S2S_LLM_TIMEOUT", "S2S_MADE_UP", "DESCRIPTOR_MAX_IMAGE_WIDTH"):
        monkeypatch.setenv(name, value)
    reason = (
        "this window holds DESCRIPTOR_MAX_IMAGE_WIDTH, S2S_LLM_TIMEOUT and S2S_MADE_UP, which a test's window holds "
        "none of (names only, never a value): the lines would take them over. Clear them for this window with the "
        "lines below, then start the helper again:\n"
        "Remove-Item Env:DESCRIPTOR_MAX_IMAGE_WIDTH\nRemove-Item Env:S2S_LLM_TIMEOUT\nRemove-Item Env:S2S_MADE_UP"
    )
    for extra in ((), ("--step", "search")):
        if extra:
            (root / run_folder()).mkdir(parents=True)
            (root / run_folder() / "run_case_log.jsonl").write_bytes(b"")
        err = refusal(capsys, inputs, *extra)
        assert err == f"start_test: refused (exit 2): {reason}\n" and value not in err
    assert not (root / "logs").exists()
    shutil.rmtree(root / "runs")  # the search's folder above; --print-only of both lines needs a new one
    capsys.readouterr()
    assert start_test.main(argv(inputs, "--print-only")) == 2
    captured = capsys.readouterr()
    assert captured.err == f"{WOULD_BE_REFUSED}{reason}\n"
    lines = captured.out.splitlines()
    named = HELD_START + "DESCRIPTOR_MAX_IMAGE_WIDTH, S2S_LLM_TIMEOUT, S2S_MADE_UP, S2S_OPTIM_LIVE_LLM"
    assert lines.index(named) == lines.index("start_test: line 1, the chain to the accepted base:") - 1
    assert value not in captured.out + captured.err

    def unreadable(where):
        raise OSError("made-up failure")

    monkeypatch.setattr(start_test, "setting_names", unreadable)
    assert start_test.held_names(root) == ["S2S_LLM_TIMEOUT", "S2S_MADE_UP", "S2S_OPTIM_LIVE_LLM"]
    monkeypatch.setattr(start_test, "setting_names", lambda where: READ_SETTINGS(ROOT))
    for name in ("S2S_LLM_TIMEOUT", "S2S_MADE_UP", "DESCRIPTOR_MAX_IMAGE_WIDTH"):
        monkeypatch.delenv(name)
    foreign = (
        "GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR", "GIT_OBJECT_DIRECTORY",
        "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_CEILING_DIRECTORIES", "GIT_CONFIG_PARAMETERS", "GIT_CONFIG_COUNT",
        "PYTHONHOME", "PYTHONPATH", "PYTHONINSPECT", "PYTHONSAFEPATH", "PYTHONWARNINGS", "PYTHONOPTIMIZE",
        "PYTHONNOUSERSITE", "PYTHONUSERBASE",
    )
    assert start_test.FOREIGN_ENV == foreign
    for name in foreign:
        monkeypatch.setenv(name, value)
        err = refusal(capsys, inputs)
        assert err == (
            f"start_test: refused (exit 2): this window holds {name}, which a test's window holds none of (names only, "
            "never a value): the lines would take it over. Clear it for this window with the line below, then start "
            f"the helper again:\nRemove-Item Env:{name}\n"
        )
        monkeypatch.delenv(name)
    for name in foreign:
        monkeypatch.setenv(name, value)
    capsys.readouterr()
    assert start_test.main(argv(inputs, "--print-only")) == 2
    captured = capsys.readouterr()
    assert captured.err.startswith(f"{WOULD_BE_REFUSED}this window holds {start_test.in_words(sorted(foreign))}, ")
    assert captured.err.endswith("\n".join(f"Remove-Item Env:{name}" for name in sorted(foreign)) + "\n")
    assert HELD_START + ", ".join([*sorted(foreign), run_case.LIVE_ENV]) in captured.out.splitlines()
    assert value not in captured.out + captured.err
    assert not (root / "logs").exists()
    monkeypatch.setattr(start_test, "setting_names", unreadable)
    assert start_test.held_names(root) == [*sorted(foreign), run_case.LIVE_ENV]


def test_each_variable_has_the_line_that_clears_it():
    """One variable in the singular; a name that is no plain name as a literal path, quoted;
    the model account's names are never among the settings to be emptied, and the live switch
    never among the names that stop a start, whatever the case of its letters (a run_case
    that does not name it stops the helper)."""
    assert start_test.window_refusal([]) is None
    switch = SimpleNamespace(LIVE_ENV="S2S_MADE_SWITCH")
    assert start_test.to_empty(switch, ["S2S_MADE_SWITCH", "S2S_MADE_UP", "s2s_made_switch"]) == ["S2S_MADE_UP"]
    assert start_test.to_empty(run_case, [run_case.LIVE_ENV]) == []
    with pytest.raises(start_test.Refused, match="does not name the environment of its children"):
        start_test.to_empty(SimpleNamespace(), ["S2S_MADE_UP"])
    one = start_test.window_refusal(["S2S_MADE_UP"])
    assert one.startswith("this window holds S2S_MADE_UP, which a test's window holds none of ")
    assert one.endswith("Clear it for this window with the line below, then start the helper again:\nRemove-Item Env:S2S_MADE_UP")
    assert start_test.clear_line("S2S_MADE UP") == "Remove-Item -LiteralPath 'Env:S2S_MADE UP'"
    assert start_test.clear_line("S2S_MADE[UP]") == "Remove-Item -LiteralPath 'Env:S2S_MADE[UP]'"
    assert start_test.unprefixed(("S2S_MADE_UP", "MADE_UP_WIDTH", "OPENAI_API_KEY", "openai_made_up")) == ["MADE_UP_WIDTH"]


@pytest.mark.parametrize(
    ("step", "ends", "started", "code"),
    [
        ("both", [(0, False), (0, False)], [1, 2], 0),
        ("both", [(4, False)], [1], 4),
        ("both", [(0, True)], [1], 1),
        ("both", [(0, False), (5, False)], [1, 2], 5),
        ("chain", [(0, False)], [1], 0),
        ("search", [(3, False)], [2], 3),
        ("both", [(0xC000013A, True)], [1], 0xC000013A - 2**32),
    ],
    ids=["both-end-0", "line-1-ends-4", "line-1-interrupted", "line-2-ends-5", "chain", "search", "windows-ctrl-c-code"],
)
def test_line_2_starts_only_after_line_1_ended_with_exit_0(root, tmp_path, monkeypatch, capsys, step, ends, started, code):
    """Line 2 follows only a line 1 that ended with exit 0 and met no Ctrl+C; the helper's
    exit code is the last line's (a Windows code of 2**31 or more as the same 32 bits, signed,
    and printed in both forms), and where line 2 of --step both did not run, never 0: line 1's
    code where that is not 0, else 1. The attempt's sentence comes right before line 1."""
    inputs = make_inputs(tmp_path / "inputs")
    if step == "search":
        folder = root / run_folder()
        folder.mkdir(parents=True)
        (folder / "run_case_log.jsonl").write_bytes(b"")
    planned = commands(plan_of(root, inputs, "--print-only", "--step", step))
    calls = []
    answers = list(ends)

    def stand_in(command, where):
        calls.append(list(command))
        assert Path(where).resolve() == root.resolve()
        return answers.pop(0)

    monkeypatch.setattr(start_test, "run_line", stand_in)
    capsys.readouterr()
    assert start_test.main(argv(inputs, "--step", step)) == code
    assert calls == [planned[at] for at in started]
    out = capsys.readouterr().out.splitlines()
    first = next(index for index, line in enumerate(out) if line.startswith(f"start_test: line {started[0]}, "))
    assert out[first - 1] == ATTEMPT_LINE
    for at, (end, interrupted) in zip(started, ends):
        assert start_test.ps_line(planned[at]) in out
        assert any(line.startswith(f"start_test: line {at} ended with exit {start_test.shown_code(end)} at ") for line in out)
        assert (start_test.INTERRUPTED.format(at=at) in out) is interrupted
    if code < 0:
        shown = "start_test: line 1 ended with exit 3221225786 (-1073741510 as PowerShell shows it) at "
        assert any(line.startswith(shown) for line in out)
    if step == "both" and started == [1]:
        assert any(line.startswith("start_test: line 2 does not start: ") for line in out)
    assert (root / "logs" / "notes_A").is_dir() and not any((root / "logs" / "notes_A").iterdir())


def test_a_windows_code_is_printed_in_both_forms():
    """A code of 2**31 or more in both forms, the unsigned number and the one that PowerShell
    shows; any other code as it is (the advising session's order of about 20:20 UTC, item 4
    (e))."""
    assert start_test.shown_code(0) == "0"
    assert start_test.shown_code(5) == "5"
    assert start_test.shown_code(2**31 - 1) == "2147483647"
    assert start_test.shown_code(2**31) == "2147483648 (-2147483648 as PowerShell shows it)"
    assert start_test.shown_code(0xC000013A) == "3221225786 (-1073741510 as PowerShell shows it)"


def answering(answers):
    """A stand-in start of a line: each answer in turn, an exit code with whether a Ctrl+C came,
    or an error that the start raises (an OSError, or a Ctrl+C outside the wait for the line's
    end); and the commands it was given."""
    calls = []

    def stand_in(command, where):
        calls.append(list(command))
        answer = answers.pop(0)
        if isinstance(answer, BaseException):
            raise answer
        return answer

    return stand_in, calls


def end_line(attempt: int, there: str, code: int, machine: str = "A") -> str:
    """The last line of a start (the order of about 21:32 UTC, item (f)), from the working
    folder, which is the temporary root."""
    folder = start_test.absolute(Path.cwd() / run_folder(machine, attempt))
    return (
        f"start_test: the run folder: {folder}; its level.json: {folder / 'level.json'} ({there}); this helper ends "
        f"with exit {code}"
    )


def key_attempt(attempt: int) -> str:
    """The sentence on the run folder's level.json after a line 1 that did not end with exit 0."""
    start = f"start_test: the key attempt of {run_folder(attempt=attempt)}\\level.json says whether this attempt counts; "
    start += "where level.json is missing (exit 1), the attempt counts (96.6, item 1); "
    if attempt < 3:
        return start + f"a new attempt takes --attempt {attempt + 1} and a new folder"
    return start + "it was attempt 3 of at most 3"


@pytest.mark.parametrize(
    ("step", "attempt", "answers", "code", "key", "alone", "ctrl_c"),
    [
        ("both", 1, [(4, False)], 4, True, False, None),
        ("both", 3, [(4, False)], 4, True, False, None),
        ("both", 1, [(0, True)], 1, False, True, None),
        ("both", 1, [OSError("made-up failure")], 2, False, False, None),
        ("both", 1, [(0, False), OSError("made-up failure")], 2, False, True, None),
        ("both", 1, [(0, False), KeyboardInterrupt()], 1, False, True, "line 1 ended with exit 0"),
        ("both", 1, [KeyboardInterrupt()], 1, True, False, "no line ended"),
        ("both", 2, [(0, False), (0xC000013A, True)], 0xC000013A - 2**32, False, False, None),
        ("chain", 2, [(3, False)], 3, True, False, None),
        ("chain", 1, [OSError("made-up failure")], 2, False, False, None),
        ("search", 1, [(3, False)], 3, False, False, None),
    ],
    ids=[
        "line-1-ends-4", "line-1-ends-4-last-attempt", "line-1-ends-0-interrupted", "line-1-not-started",
        "line-2-not-started", "ctrl-c-before-line-2", "ctrl-c-at-line-1", "line-2-interrupted", "chain-ends-3",
        "chain-not-started", "search-ends-3",
    ],
)
def test_what_follows_a_line_that_did_not_go_through(
    root, tmp_path, monkeypatch, capsys, step, attempt, answers, code, key, alone, ctrl_c
):
    """Where line 1 began and did not end with exit 0, the sentence on the run folder's
    level.json (the next attempt's flag, or none after the third); where --step both ran line
    1 to exit 0 and line 2 did not run to its end here, the helper's own command for the search
    alone, for such a line 1 only; a Ctrl+C outside the wait for a line's end ends the loop and
    names the lines that ended; exit 2 where a line could not be started, line 2 among them;
    where line 2 of --step both did not run, line 1's code, else 1 (the advising session's
    order of about 20:20 UTC, item 4)."""
    inputs = make_inputs(tmp_path / "inputs")
    if step == "search":
        (root / run_folder(attempt=attempt)).mkdir(parents=True)
        (root / run_folder(attempt=attempt) / "run_case_log.jsonl").write_bytes(b"")
    stand_in, calls = answering(list(answers))
    monkeypatch.setattr(start_test, "run_line", stand_in)
    capsys.readouterr()
    assert start_test.main(argv(inputs, "--step", step, "--attempt", str(attempt))) == code
    captured = capsys.readouterr()
    out = captured.out.splitlines()
    assert len(calls) == len(answers)
    assert f"start_test: attempt {attempt} of at most 3: count the attempts of this test over all machines by hand" in out
    assert (key_attempt(attempt) in out) is key
    assert not any("level.json" in line for line in out[:-1] if line != key_attempt(attempt))
    assert out[-1] == end_line(attempt, "not there", code)
    assert (SEARCH_ALONE in out) is alone
    assert (SAME_COPY_LINE in out) is alone
    if alone:
        assert out[out.index(SEARCH_ALONE) + 1] == start_test.ps_line([
            r".venv\Scripts\python.exe", r"tools\sprint\start_test.py", "--case", LABEL, "--inputs", str(inputs),
            "--machine", "A", "--step", "search", "--attempt", str(attempt),
        ])
        assert out[out.index(SEARCH_ALONE) + 2] == SAME_COPY_LINE
    shown = [line for line in out if line.startswith("start_test: a Ctrl+C came outside")]
    assert shown == ([] if ctrl_c is None else [CTRL_C_OUTSIDE.format(done=ctrl_c)])
    not_started = [
        f"start_test: line {at} could not be started (OSError: made-up failure)"
        for at, answer in zip(start_test.STEP_LINES[step], answers)
        if isinstance(answer, OSError)
    ]
    assert [line for line in captured.err.splitlines() if " could not be started " in line] == not_started


def test_the_search_alone_takes_this_starts_values(root, tmp_path, monkeypatch, capsys):
    """The helper's command for the search alone, after a line 1 that ended with exit 0 and a
    line 2 that could not be started, carries this start's case, folder, machine, files named
    on the line, account, --head and attempt, with --step search; read back word for word, it
    is a command that the helper takes once line 1's run folder stands (--print-only passes)."""
    inputs = make_inputs(tmp_path / "inputs")
    elsewhere = make_inputs(tmp_path / "elsewhere", ["chosen.png"])
    monkeypatch.setattr(start_test, "git_text", tag_git(named={"1111111": "1" * 40}))
    stand_in, calls = answering([(0, False), OSError("made-up failure")])
    monkeypatch.setattr(start_test, "run_line", stand_in)
    extra = ("--attempt", "2", "--account", "made-up.account_2", "--head", "1111111", "--image", str(elsewhere / "chosen.png"))
    capsys.readouterr()
    assert start_test.main(argv(inputs, *extra, machine="B")) == 2
    out = capsys.readouterr().out.splitlines()
    words = ps_words(out[out.index(SEARCH_ALONE) + 1])
    assert words[:2] == [r".venv\Scripts\python.exe", r"tools\sprint\start_test.py"]
    again = start_test.parse(words[2:])
    assert (again.case, again.inputs, again.machine, again.attempt, again.step) == (LABEL, inputs, "B", 2, "search")
    assert (again.image, again.account, again.head, again.print_only) == (
        elsewhere / "chosen.png", "made-up.account_2", "1111111", False
    )
    assert (again.workbook, again.answers, again.source_sheet, again.reactions) == (None, None, None, None)
    (root / run_folder("B", 2)).mkdir(parents=True)
    (root / run_folder("B", 2) / "run_case_log.jsonl").write_bytes(b"")
    assert start_test.main([*words[2:], "--print-only"]) == 0


def test_the_facts_are_printed_before_line_1(root, tmp_path, monkeypatch, capsys):
    """HEAD's commit and the tag's, the number of lines of git status --porcelain (its own
    count, beside the working tree's check), the machine's node name, which of the model
    account's variables beside the key this window holds (names only, never the key's; the
    advising session's order of about 20:20 UTC, item 3), and the window's names (none, since
    they stop a start)."""
    inputs = make_inputs(tmp_path / "inputs")
    monkeypatch.setattr(start_test, "run_line", lambda command, where: (0, False))
    capsys.readouterr()
    assert start_test.main(argv(inputs, "--step", "chain")) == 0
    assert facts_in(capsys.readouterr().out.splitlines()) == [
        "start_test: HEAD: " + "1" * 40,
        "start_test: tag test-freeze: " + "1" * 40,
        "start_test: git status --porcelain: 0 lines",
        NODE_START + "made-up-node",
        ACCOUNT_START + "none",
        HELD_START + "none",
    ]
    assert start_test.FACT_STATUS_ARGS == ("--no-optional-locks", "status", "--porcelain")

    def git_with_status(where, args, status=" M made_up.txt\n?? made_up_other.txt\n"):
        return status if list(args) == list(start_test.FACT_STATUS_ARGS) else stand_in_git(where, args)

    monkeypatch.setattr(start_test, "git_text", git_with_status)
    assert start_test.main(argv(inputs, "--step", "chain")) == 0
    assert facts_in(capsys.readouterr().out.splitlines())[2] == "start_test: git status --porcelain: 2 lines"
    monkeypatch.setattr(start_test, "git_text", lambda where, args: git_with_status(where, args, f"?? {PROTECTED}\n"))
    assert start_test.main(argv(inputs, "--step", "chain")) == 0
    assert facts_in(capsys.readouterr().out.splitlines())[2] == "start_test: git status --porcelain: 1 line"
    monkeypatch.setattr(start_test, "git_text", lambda where, args: git_with_status(where, args, None))
    monkeypatch.setattr(start_test.platform, "node", lambda: "")
    assert start_test.main(argv(inputs, "--step", "chain")) == 0
    assert facts_in(capsys.readouterr().out.splitlines())[2:4] == [
        "start_test: git status --porcelain: not read (git)",
        NODE_START + "not read",
    ]
    assert start_test.ACCOUNT_SETTINGS == tuple(name for name in READ_ACCOUNT(ROOT) if name != "OPENAI_API_KEY")
    value = "made-up-value-0452"
    for name in ("OPENAI_API_KEY", "OPENAI_PROJECT_ID", "openai_base_url"):
        monkeypatch.setenv(name, value)
    for extra in (("--step", "chain"), ("--print-only",)):
        capsys.readouterr()
        assert start_test.main(argv(inputs, *extra)) == 0
        out = capsys.readouterr().out
        assert facts_in(out.splitlines())[4] == ACCOUNT_START + "OPENAI_BASE_URL, OPENAI_PROJECT_ID"
        assert not any("OPENAI_API_KEY" in line for line in facts_in(out.splitlines()))
        assert value not in out


def test_the_helper_writes_no_file_of_its_own(root, tmp_path, monkeypatch):
    inputs = make_inputs(tmp_path / "inputs")
    before = set(tmp_path.rglob("*"))
    assert start_test.main(argv(inputs, "--print-only")) == 0
    assert set(tmp_path.rglob("*")) == before
    monkeypatch.setattr(start_test, "run_line", lambda command, where: (0, False))
    assert start_test.main(argv(inputs)) == 0
    assert set(tmp_path.rglob("*")) - before == {root / "logs", root / "logs" / "notes_A"}


class FakeChild:
    """A started line whose first waits each meet a Ctrl+C; it records any attempt to end it."""

    def __init__(self, command, cwd=None, interrupts=1):
        self.command, self.cwd, self.interrupts = command, cwd, interrupts
        self.waits = 0
        self.ended = []

    def wait(self, timeout=None):
        self.waits += 1
        if self.waits <= self.interrupts:
            raise KeyboardInterrupt
        return 7

    def kill(self):
        self.ended.append("kill")

    def terminate(self):
        self.ended.append("terminate")

    def send_signal(self, signal):
        self.ended.append("signal")


@pytest.mark.parametrize("interrupts", [1, 2])
def test_a_ctrl_c_leaves_the_chain_to_end_by_itself(tmp_path, monkeypatch, interrupts):
    """run_line waits on through each Ctrl+C for the chain's own end and never ends it."""
    made = []

    def popen(command, cwd=None):
        made.append(FakeChild(command, cwd, interrupts))
        return made[-1]

    monkeypatch.setattr(start_test.subprocess, "Popen", popen)
    assert REAL_RUN_LINE(["made_up_program", "--made-up"], tmp_path) == (7, True)
    assert len(made) == 1 and made[0].waits == interrupts + 1 and made[0].ended == [] and made[0].cwd == tmp_path


def ps_words(text: str) -> list[str]:
    """The words of one PowerShell line as ps_line writes it, read back as PowerShell reads
    them: bare words, and single-quoted strings in which a quote followed by a quote is the
    second one (the test's own reader, for a round trip)."""
    if text.startswith("& "):
        text = text[2:]
    words: list[str] = []
    at = 0
    while at < len(text):
        if text[at] == " ":
            at += 1
        elif text[at] in QUOTES:
            word = []
            at += 1
            while True:
                if text[at] in QUOTES:
                    if at + 1 < len(text) and text[at + 1] in QUOTES:
                        word.append(text[at + 1])
                        at += 2
                        continue
                    at += 1
                    break
                word.append(text[at])
                at += 1
            words.append("".join(word))
        else:
            end = text.find(" ", at)
            end = len(text) if end < 0 else end
            words.append(text[at:end])
            at = end
    return words


def test_a_line_can_be_pasted_into_powershell():
    plain = [r"C:\made_up\.venv\Scripts\python.exe", r"tools\sprint\run_case.py", "--kind", "test",
             "--deadline-min", "1275", "--case", "made.up_1-2", "--seed", "1"]
    assert start_test.ps_line(plain) == " ".join(plain)
    assert start_test.ps_word(r"C:\made up\drawing.png") == r"'C:\made up\drawing.png'"
    assert start_test.ps_word("made'up") == "'made''up'"
    assert start_test.ps_word("made\u2019up") == "'made\u2019\u2019up'"
    assert start_test.ps_word("basis,a1,reviewer") == "'basis,a1,reviewer'"
    assert start_test.ps_word("$made_up") == "'$made_up'"
    assert start_test.ps_word("") == "''"
    assert start_test.ps_word("-made.up") == "'-made.up'"
    assert start_test.ps_line([r"C:\made up\python.exe", "--kind", "test"]) == r"& 'C:\made up\python.exe' --kind test"


def test_a_whole_line_reads_back_from_its_powershell_text(root, tmp_path):
    """Both composed lines, with paths that hold a space and quotes, the cards and an account,
    come back word for word from the one line that ps_line prints, and a quoted program takes
    the call operator."""
    inputs = make_inputs(tmp_path / "made up's inputs")
    curly = inputs / "made\u2019up answers.json"
    curly.write_bytes(b"")
    plan = plan_of(root, inputs, "--print-only", "--account", "made-up.account_2", "--answers", str(curly))
    for command in commands(plan).values():
        for program in (command[0], r"C:\made up\python.exe"):
            whole = [program, *command[1:]]
            text = start_test.ps_line(whole)
            assert "\n" not in text and ps_words(text) == whole
            assert text.startswith("& ") == (start_test.ps_word(program) != program)
            assert text.startswith("& ") == (program != command[0])
            assert "'basis,reviewer'" in text
            assert "made up''s inputs" in text and "made\u2019\u2019up answers.json" in text
