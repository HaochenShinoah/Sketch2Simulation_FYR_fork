"""The start helper of a held-out test, tools/sprint/start_test.py (stream A-S3; the advising
session's order of 5 December, about 17:00 UTC; amendment 180).

Stand-ins only. A test's files are empty files in a temporary folder; for the chain's own
argument checks the two sheets hold an empty JSON object and the reaction sheet its format,
which those checks read. The repository's root is a temporary folder with an empty stand-in
of tools/sprint/run_case.py; the code that the helper reads (run_case.py and record_check.py)
is this checkout's. The process list, git, the checks of the Python and of the console, and
the start of a line are stand-ins, except in the tests of those functions themselves, which
give them stand-in answers. No HYSYS, no model call, no start of run_case.py and no file of
any test: every label and name is made up.
"""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

from sketch2sim.optim import record_check
from sketch2sim.optim.hysys import processes
from tests.optim import c_r_helpers
from tests.optim.fake_hysys import no_real_hysys  # noqa: F401 - the guard, autouse

ROOT = Path(__file__).resolve().parents[2]
LABEL = "madeup"
NAMES = ("drawing.png", "made_up.xlsx", "answers.json", "source.json", "reactions.json")
"""A made-up test folder: one file for each role."""
FACT_STARTS = ("start_test: HEAD: ", "start_test: tag ", "start_test: git status --porcelain: ")
QUOTES = "'\u2018\u2019\u201a\u201b"


def _load_helper():
    spec = importlib.util.spec_from_file_location("start_test", ROOT / "tools" / "sprint" / "start_test.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


start_test = _load_helper()
run_case = start_test.load_run_case(ROOT)
READ_PROFILE = start_test.profile_flags
REAL_RUN_LINE = start_test.run_line
REAL_GIT_TEXT = start_test.git_text
REAL_PYTHON_REFUSAL = start_test.python_refusal
REAL_CONSOLE_ATTACHED = start_test.console_attached


def stand_in_git(root, args):
    """git for the helper's facts: a made-up HEAD, no freeze tag, a clean status."""
    args = list(args)
    if args == ["rev-parse", "HEAD"]:
        return "1" * 40 + "\n"
    if args == ["status", "--porcelain"]:
        return ""
    return None


def no_start(argv, root):
    raise AssertionError(f"a line started: {argv}")


@pytest.fixture
def root(tmp_path, monkeypatch):
    """A temporary repository root, made the working folder: an empty stand-in of
    tools/sprint/run_case.py (step 1 asks only that it is there), this checkout's run_case.py
    and record_check.py read in its place, the checkout's own Python, the console, no HYSYS,
    stand-in git, and no line may start."""
    base = tmp_path / "root"
    (base / "tools" / "sprint").mkdir(parents=True)
    (base / "tools" / "sprint" / "run_case.py").write_bytes(b"")
    monkeypatch.chdir(base)
    monkeypatch.setattr(start_test, "load_run_case", lambda where: run_case)
    monkeypatch.setattr(start_test, "profile_flags", lambda where: READ_PROFILE(ROOT))
    monkeypatch.setattr(start_test, "python_refusal", lambda where: None)
    monkeypatch.setattr(start_test, "console_attached", lambda: True)
    monkeypatch.setattr(start_test, "hysys_running", lambda: False)
    monkeypatch.setattr(start_test, "git_text", stand_in_git)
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


def refusal(capsys, inputs: Path, *extra: str) -> str:
    """The helper's run, which must stop with exit 2 before any line; its message."""
    capsys.readouterr()
    assert start_test.main(argv(inputs, *extra)) == 2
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
        "--run-folder", str(Path("runs") / f"new_test_{LABEL}_a{attempt}"),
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
    line1 = [*head, "--deadline-min", "370", *agents, "--stop-after", "dry_run", *profile]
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
    folder's other top-level files: with --print-only before the two lines, and before the
    facts and line 1 where the lines start (a reaction sheet under another name shows there)."""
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
    assert out[0] == "start_test: --print-only: the checks passed; nothing starts."
    assert out[1:7] == shown
    assert out[7] == "start_test: line 1, the chain to the accepted base:"
    monkeypatch.setattr(start_test, "run_line", lambda command, where: (0, False))
    assert start_test.main(argv(inputs, "--step", "chain")) == 0
    out = capsys.readouterr().out.splitlines()
    assert out[:6] == shown
    assert facts_in(out) == out[6:9]
    assert out[9].startswith("start_test: line 1, the chain to the accepted base, starts at ")


# ---------------------------------------------------------------- step 5: the two lines


@pytest.mark.parametrize("reactions", [False, True], ids=["no-reaction-sheet", "reaction-sheet"])
@pytest.mark.parametrize("cards", [(), ("basis", "a1", "reviewer")], ids=["no-cards", "cards"])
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
@pytest.mark.parametrize("cards", [(), ("basis", "a1", "reviewer")], ids=["no-cards", "cards"])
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
    """370: the caps of checks to dry_run, the reviewer's cap, the audit's reserve and a grace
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
    assert start_test.TEST_CHAIN_DEADLINE_MIN == total == 370.0
    development = run_case.parse([
        "--kind", "development", "--case", LABEL, "--image", "a.png", "--workbook", "b.xlsx", "--answers", "c.json",
        "--source-sheet", "d.json", "--run-folder", "r", "--marker", "HYSYS_IN_USE_x.md", "--deadline-min", "1",
    ])
    assert run_case.least_deadline_min(development) == start_test.TEST_CHAIN_DEADLINE_MIN


def test_the_profile_numbers_are_record_checks_own():
    """220, 4 and 24 and the seed, read with ast, equal the constants as record_check holds them."""
    flags = record_check.PROFILE_FLAGS
    assert READ_PROFILE(ROOT) == [
        "--solve-budget", str(flags["optimizer.solve_budget"][1]),
        "--morris-r", str(flags["optimizer.morris_r"][1]),
        "--backbone-evals", str(flags["optimizer.backbone_evals_per_run"][1]),
        "--seed", str(record_check.RECORD_SEED),
    ]


def test_the_profiles_cards_are_names_that_the_chain_forwards():
    cards = start_test.PROFILE_CARDS
    assert isinstance(cards, tuple) and len(set(cards)) == len(cards)
    assert all(card in run_case.CARDS_CHILD for card in cards)
    assert list(cards) == [card for card in run_case.CARD_AGENTS if card in cards]


# ---------------------------------------------------------------- steps 1, 3 and 4: the stops before any line


def test_the_helper_runs_from_the_repositorys_root_only(root, tmp_path, capsys):
    inputs = make_inputs(tmp_path / "inputs")
    (root / "tools" / "sprint" / "run_case.py").unlink()
    assert "start the helper from the repository's root" in refusal(capsys, inputs)


def test_the_lines_run_with_the_checkouts_own_python(root, tmp_path, monkeypatch, capsys):
    """The chain and each of its stages run with the Python that starts the helper (run_case
    takes sys.executable for every child): a virtual environment's, and the checkout's own
    .venv where the checkout has one; else a stop before anything starts, --print-only too."""
    inputs = make_inputs(tmp_path / "inputs")
    base = tmp_path / "made_up_python"
    other = tmp_path / "made_up_venv"
    base.mkdir()
    other.mkdir()
    monkeypatch.setattr(sys, "base_prefix", str(base))
    monkeypatch.setattr(sys, "prefix", str(base))
    assert REAL_PYTHON_REFUSAL(root).startswith("this Python is no virtual environment's (")
    monkeypatch.setattr(sys, "prefix", str(other))
    assert REAL_PYTHON_REFUSAL(root) is None  # a checkout with no .venv of its own: any virtual environment
    (root / ".venv").mkdir()
    assert REAL_PYTHON_REFUSAL(root).startswith("this Python is not the checkout's .venv (")
    monkeypatch.setattr(sys, "prefix", str(root / ".venv"))
    assert REAL_PYTHON_REFUSAL(root) is None
    monkeypatch.setattr(start_test, "python_refusal", REAL_PYTHON_REFUSAL)
    assert start_test.main(argv(inputs, "--print-only")) == 0
    monkeypatch.setattr(sys, "prefix", str(other))
    err = refusal(capsys, inputs, "--print-only")
    assert "this Python is not the checkout's .venv" in err
    assert "start the helper with the checkout's own Python, .venv\\Scripts\\python.exe," in err


@pytest.mark.parametrize(
    ("extra", "words"),
    [
        (("--case", "made up"), "--case is not a label"),
        (("--case", "x" * 65), "--case is not a label"),
        (("--case", "made/up"), "--case is not a label"),
        (("--account", "made-up@account"), "--account is not a label"),
        (("--attempt", "0"), "--attempt counts from 1"),
    ],
    ids=["space", "too-long", "slash", "account", "attempt"],
)
def test_a_label_that_the_chain_refuses_is_refused(root, tmp_path, capsys, extra, words):
    inputs = make_inputs(tmp_path / "inputs")
    assert words in refusal(capsys, inputs, *extra)
    assert not (root / "runs").exists() and not (root / "logs").exists()


def test_a_used_run_folder_is_refused(root, tmp_path, capsys):
    inputs = make_inputs(tmp_path / "inputs")
    folder = root / "runs" / f"new_test_{LABEL}_a1"
    folder.mkdir(parents=True)
    assert start_test.main(argv(inputs, "--print-only")) == 0  # an empty folder is new to the chain
    (folder / "run_case_log.jsonl").write_bytes(b"")
    for step in ("both", "chain"):
        err = refusal(capsys, inputs, "--step", step)
        assert f"{Path('runs') / f'new_test_{LABEL}_a1'}: this run folder is used: an attempt was started there" in err
    assert start_test.main(argv(inputs, "--print-only", "--attempt", "2")) == 0  # the next attempt's folder is new
    (root / "runs" / f"new_test_{LABEL}_a2").write_bytes(b"")  # a file in the folder's place
    assert "this run folder is used: an attempt was started there" in refusal(capsys, inputs, "--attempt", "2")


def test_the_search_step_needs_its_attempts_run_folder(root, tmp_path, capsys):
    inputs = make_inputs(tmp_path / "inputs")
    err = refusal(capsys, inputs, "--step", "search")
    assert "does not exist: --step search runs the search of an attempt whose line 1 ran there" in err
    folder = root / "runs" / f"new_test_{LABEL}_a1"
    folder.mkdir(parents=True)
    (folder / "run_case_log.jsonl").write_bytes(b"")
    assert start_test.main(argv(inputs, "--step", "search", "--print-only")) == 0


@pytest.mark.parametrize("folder", ["notes_A", "notes_B"])
def test_a_standing_marker_is_refused(root, tmp_path, capsys, folder):
    """A marker in logs\\notes_A, or in another logs\\notes_* folder (where the chain reads
    markers too), stops the helper; a note that is no marker stops nothing."""
    inputs = make_inputs(tmp_path / "inputs")
    notes = root / "logs" / folder
    notes.mkdir(parents=True)
    (notes / "made_up_note.md").write_bytes(b"")
    assert start_test.main(argv(inputs, "--print-only")) == 0
    (notes / "HYSYS_IN_USE_made-up.md").write_bytes(b"")
    err = refusal(capsys, inputs)
    assert f"a HYSYS marker stands ({Path('logs') / folder / 'HYSYS_IN_USE_made-up.md'})" in err


def test_a_hysys_process_is_refused(root, tmp_path, monkeypatch, capsys):
    inputs = make_inputs(tmp_path / "inputs")
    monkeypatch.setattr(start_test, "hysys_running", lambda: True)
    assert "tasklist shows an AspenHysys.exe" in refusal(capsys, inputs)

    def unreadable():
        raise OSError("made-up failure of the list")

    monkeypatch.setattr(start_test, "hysys_running", unreadable)
    assert "the process list cannot be read (made-up failure of the list)" in refusal(capsys, inputs)
    assert not (root / "logs").exists()


def test_hysys_running_reads_tasklists_list(monkeypatch):
    """The process check asks tasklist for the image of the chain's process table and reads its
    CSV rows; a list that cannot be read is an OSError."""
    assert start_test.HYSYS_IMAGE == processes.IMAGE
    answer = {"code": 0, "out": b""}
    asked = []

    def fake_run(command, **kwargs):
        asked.append(list(command))
        if answer.get("raise"):
            raise subprocess.TimeoutExpired(command, 60)
        return subprocess.CompletedProcess(command, answer["code"], stdout=answer["out"], stderr=b"")

    monkeypatch.setattr(start_test.subprocess, "run", fake_run)
    answer["out"] = b'"AspenHysys.exe","4242","Console","1","512,000 K"\r\n'
    assert start_test.hysys_running() is True
    assert asked[0][:3] == ["tasklist", "/FI", "IMAGENAME eq AspenHysys.exe"]
    answer["out"] = b"INFO: No tasks are running which match the specified criteria.\r\n"
    assert start_test.hysys_running() is False
    answer["out"] = bytes([0xD0, 0xC5, 0xCF, 0xA2]) + b": made-up words of another language, with a comma\r\n"
    assert start_test.hysys_running() is False
    answer["out"] = b'"made_up.exe","1","Console","1","1 K"\r\n'
    assert start_test.hysys_running() is False
    answer["code"] = 1
    with pytest.raises(OSError):
        start_test.hysys_running()
    answer["raise"] = True
    with pytest.raises(OSError):
        start_test.hysys_running()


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


# ---------------------------------------------------------------- steps 6 and 7: what is printed and started


def test_print_only_starts_no_process(root, tmp_path, monkeypatch, capsys):
    """--print-only makes the checks, prints both lines and starts nothing: no line, no git;
    it makes no folder either. The process check is the fixture's stand-in here: the real
    --print-only also starts tasklist, as step 4 asks."""
    inputs = make_inputs(tmp_path / "inputs")
    plan = plan_of(root, inputs, "--print-only")

    def no_process(*args, **kwargs):
        raise AssertionError("a process started")

    monkeypatch.setattr(start_test, "run_line", REAL_RUN_LINE)
    monkeypatch.setattr(start_test, "git_text", REAL_GIT_TEXT)
    monkeypatch.setattr(start_test.subprocess, "Popen", no_process)
    monkeypatch.setattr(start_test.subprocess, "run", no_process)
    capsys.readouterr()
    assert start_test.main(argv(inputs, "--print-only")) == 0
    out = capsys.readouterr().out.splitlines()
    for command in commands(plan).values():
        assert start_test.ps_line(command) in out
    assert facts_in(out) == []
    assert not (root / "logs").exists() and not (root / "runs").exists()


@pytest.mark.parametrize(
    ("step", "ends", "started", "code"),
    [
        ("both", [(0, False), (0, False)], [1, 2], 0),
        ("both", [(4, False)], [1], 4),
        ("both", [(0, True)], [1], 0),
        ("both", [(0, False), (5, False)], [1, 2], 5),
        ("chain", [(0, False)], [1], 0),
        ("search", [(3, False)], [2], 3),
        ("both", [(0xC000013A, True)], [1], 0xC000013A - 2**32),
    ],
    ids=["both-end-0", "line-1-ends-4", "line-1-interrupted", "line-2-ends-5", "chain", "search", "windows-ctrl-c-code"],
)
def test_line_2_starts_only_after_line_1_ended_with_exit_0(root, tmp_path, monkeypatch, capsys, step, ends, started, code):
    """Line 2 follows only a line 1 that ended with exit 0 and met no Ctrl+C; the helper's
    exit code is the last line's (a Windows code of 2**31 or more as the same 32 bits, signed)."""
    inputs = make_inputs(tmp_path / "inputs")
    if step == "search":
        folder = root / "runs" / f"new_test_{LABEL}_a1"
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
    for at, (end, interrupted) in zip(started, ends):
        assert start_test.ps_line(planned[at]) in out
        assert any(line.startswith(f"start_test: line {at} ended with exit {end} at ") for line in out)
        assert (start_test.INTERRUPTED.format(at=at) in out) is interrupted
    if step == "both" and started == [1]:
        assert any(line.startswith("start_test: line 2 does not start: ") for line in out)
    assert (root / "logs" / "notes_A").is_dir() and not any((root / "logs" / "notes_A").iterdir())


def test_the_facts_are_printed_and_refuse_nothing(root, tmp_path, monkeypatch, capsys):
    inputs = make_inputs(tmp_path / "inputs")
    monkeypatch.setattr(start_test, "run_line", lambda command, where: (0, False))
    capsys.readouterr()
    assert start_test.main(argv(inputs, "--step", "chain")) == 0
    assert facts_in(capsys.readouterr().out.splitlines()) == [
        "start_test: HEAD: " + "1" * 40,
        "start_test: tag test-freeze: not found",
        "start_test: git status --porcelain: 0 lines",
    ]

    def git_with_tag(where, args):
        args = list(args)
        if args == ["rev-parse", "-q", "--verify", "refs/tags/test-freeze^{commit}"]:
            return "2" * 40 + "\n"
        if args == ["status", "--porcelain"]:
            return " M made_up.txt\n?? made_up_other.txt\n"
        return stand_in_git(where, args)

    monkeypatch.setattr(start_test, "git_text", git_with_tag)
    assert start_test.main(argv(inputs, "--step", "chain")) == 0
    assert facts_in(capsys.readouterr().out.splitlines()) == [
        "start_test: HEAD: " + "1" * 40,
        "start_test: tag test-freeze: " + "2" * 40,
        "start_test: git status --porcelain: 2 lines",
    ]
    monkeypatch.setattr(start_test, "git_text", lambda where, args: None)
    assert start_test.main(argv(inputs, "--step", "chain")) == 0
    assert facts_in(capsys.readouterr().out.splitlines()) == [
        "start_test: HEAD: not read (git)",
        "start_test: tag test-freeze: not read (git)",
        "start_test: git status --porcelain: not read (git)",
    ]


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


def test_a_whole_line_reads_back_from_its_powershell_text(root, tmp_path, monkeypatch):
    """Both composed lines, with paths that hold a space and quotes, the cards and an account,
    come back word for word from the one line that ps_line prints, and a quoted program takes
    the call operator."""
    inputs = make_inputs(tmp_path / "made up's inputs")
    curly = inputs / "made\u2019up answers.json"
    curly.write_bytes(b"")
    monkeypatch.setattr(start_test, "PROFILE_CARDS", ("basis", "a1", "reviewer"))
    plan = plan_of(root, inputs, "--print-only", "--account", "made-up.account_2", "--answers", str(curly))
    for command in commands(plan).values():
        for program in (command[0], r"C:\made up\python.exe"):
            whole = [program, *command[1:]]
            text = start_test.ps_line(whole)
            assert "\n" not in text and ps_words(text) == whole
            assert text.startswith("& ") == (start_test.ps_word(program) != program)
            assert text.startswith("& ") == (program != command[0])
            assert "'basis,a1,reviewer'" in text
            assert "made up''s inputs" in text and "made\u2019\u2019up answers.json" in text
