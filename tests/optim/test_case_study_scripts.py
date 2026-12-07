"""The two PowerShell scripts of the folder ``case_studies`` (amendment 217, 217.2, items 5 to 7).

``run_case_study.ps1`` runs one case study by the two lines of the chain command and shows the
progress in the window, stage by stage; ``show_runs.ps1`` shows where every run stands and
writes nothing. Each test copies the two scripts into a made-up tree under pytest's temporary
folder, with a made-up case folder and, where a line is started, a stand-in for
``tools\\sprint\\run_case.py`` that writes the rows of a run folder step by step: no real case
folder, no HYSYS and no model. Windows only: the scripts are for Windows PowerShell 5.1.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
RUN_SCRIPT = REPO / "case_studies" / "run_case_study.ps1"
SHOW_SCRIPT = REPO / "case_studies" / "show_runs.ps1"
POWERSHELL = shutil.which("powershell.exe") or shutil.which("powershell")

pytestmark = pytest.mark.skipif(
    sys.platform != "win32" or POWERSHELL is None, reason="the scripts are for Windows PowerShell"
)

CASE = "Case9"
FIVE = ("answers.json", "source.json", "drawing.json", f"setting_{CASE}.xlsx", f"downloads\\{CASE}.png")
SHARED_BEGIN = "# ---- shared reading of the run records: begin"
SHARED_END = "# ---- shared reading of the run records: end"

STAND_IN = r'''"""A stand-in for tools/sprint/run_case.py: it writes the records of a run folder step by step."""
import json
import os
import sys
import time
from datetime import datetime, timezone

CHAIN = ["checks", "fork", "basis", "d0", "loop", "accept", "export", "dry_run"]


def utc():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def append(path, row):
    with open(path, "a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(row) + "\n")


args = sys.argv[1:]
folder = args[args.index("--run-folder") + 1]
search_only = "--search-only" in args
with open("stand_in.json", encoding="utf-8") as handle:
    plan = json.load(handle).get("2" if search_only else "1", {})
os.makedirs(folder, exist_ok=True)
log = os.path.join(folder, "run_case_log.jsonl")
status = os.path.join(folder, "status.jsonl")
append(log, {"utc": utc(), "event": "start", "pid": os.getpid(), "kind": "development",
             "case": args[args.index("--case") + 1], "search_only": search_only})
print("stand-in line", "2" if search_only else "1")
print("stand-in cwd", os.getcwd())
print("stand-in pythonpath", os.environ.get("PYTHONPATH"))
sys.stdout.flush()
print("stand-in error output", file=sys.stderr)
sys.stderr.flush()
stages = ["search"] if search_only else CHAIN[: CHAIN.index(args[args.index("--stop-after") + 1]) + 1]
code = 0
for stage in stages:
    append(log, {"utc": utc(), "event": "stage_deadline", "stage": stage, "deadline_s": 60.0, "rule": "stand-in"})
    start = utc()
    if stage == "checks":
        append(log, {"utc": utc(), "event": "stage_deadline", "stage": "loader", "deadline_s": 9.0, "rule": "stand-in"})
    if stage == "search" and plan.get("search_rows"):
        ledger = os.path.join(folder, "search", "20261207T000000Z-0a0b0c", "evaluations.jsonl")
        os.makedirs(os.path.dirname(ledger), exist_ok=True)
        for n in range(plan["search_rows"]):
            append(ledger, {"n": n})
            time.sleep(0.02)
        with open(ledger, "a", encoding="utf-8", newline="\n") as handle:
            handle.write("no json\n")
    time.sleep(0.3)
    if stage == plan.get("stop_at"):
        append(status, {"stage": stage, "start": start, "end": utc(), "exit_code": plan.get("stage_code"),
                        "child_started": plan.get("child_started", True)})
        code = plan["exit"]
        break
    append(status, {"stage": stage, "start": start, "end": utc(), "exit_code": 0, "child_started": True})
append(log, {"utc": utc(), "event": "stage_deadline", "stage": "audit", "deadline_s": 60.0, "rule": "stand-in"})
start = utc()
time.sleep(0.1)
append(status, {"stage": "audit", "start": start, "end": utc(), "exit_code": 0, "child_started": True})
append(log, {"utc": utc(), "event": "end", "exit": code})
sys.exit(code)
'''


def make_tree(tmp_path: Path, *, reactions: bool = False, env_file: bool = True) -> Path:
    """A made-up clone: the two scripts, one made-up case folder with the five files (and
    ``reactions.json`` where asked), and an empty ``.env`` (the script asks only whether it stands)."""
    root = tmp_path / "clone"
    (root / "case_studies" / CASE / "downloads").mkdir(parents=True)
    shutil.copyfile(RUN_SCRIPT, root / "case_studies" / RUN_SCRIPT.name)
    shutil.copyfile(SHOW_SCRIPT, root / "case_studies" / SHOW_SCRIPT.name)
    folder = root / "case_studies" / CASE
    for name in FIVE:
        (folder / name).write_bytes(b"made-up\n")
    if reactions:
        (folder / "reactions.json").write_bytes(b"{}\n")
    if env_file:
        (root / ".env").write_bytes(b"")
    return root


def add_stand_in(root: Path, plan: dict) -> None:
    (root / "tools" / "sprint").mkdir(parents=True, exist_ok=True)
    (root / "tools" / "sprint" / "run_case.py").write_text(STAND_IN, encoding="utf-8")
    (root / "stand_in.json").write_text(json.dumps(plan), encoding="utf-8")


def make_git(root: Path) -> None:
    """The made-up tree as a git repository with one commit and a clean status."""
    (root / ".gitignore").write_text("runs/\nlogs/\n", encoding="ascii")

    def git(*args: str) -> None:
        subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)

    git("init", "-q")
    git("add", "-A")
    git("-c", "user.name=stand-in", "-c", "user.email=stand-in@example.invalid", "-c", "commit.gpgsign=false",
        "commit", "-q", "-m", "made-up tree")


def child_env(tmp_path: Path, **extra: str) -> dict[str, str]:
    """The window of a test: no PYTHONPATH, no S2S_ variable, no OPENAI_API_KEY (unless given), and
    git stops its search for a repository at the temporary folder."""
    env = {
        key: value
        for key, value in os.environ.items()
        if key.upper() not in ("PYTHONPATH", "OPENAI_API_KEY", "PSMODULEPATH") and not key.upper().startswith("S2S_")
    }
    env["GIT_CEILING_DIRECTORIES"] = str(tmp_path)
    env.update(extra)
    return env


def run_ps(script: Path, args: list[str], *, cwd: Path, env: dict[str, str]) -> subprocess.CompletedProcess:
    return subprocess.run(
        [POWERSHELL, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", str(script), *args],
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=300,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )


def lines_of(result: subprocess.CompletedProcess) -> list[str]:
    return [line.rstrip() for line in result.stdout.splitlines() if line.strip()]


def run_script(root: Path, tmp_path: Path, args: list[str], **extra: str) -> subprocess.CompletedProcess:
    return run_ps(root / "case_studies" / RUN_SCRIPT.name, args, cwd=tmp_path, env=child_env(tmp_path, **extra))


def written(root: Path) -> list[str]:
    return [name for name in ("runs", "logs") if (root / name).exists()]


# ----------------------------------------------------------------------------- the files


def test_both_scripts_are_ascii_and_share_one_reading_of_the_records() -> None:
    run_text = RUN_SCRIPT.read_bytes()
    show_text = SHOW_SCRIPT.read_bytes()
    assert all(byte < 128 for byte in run_text), "run_case_study.ps1 must be ASCII only (Windows PowerShell 5.1)"
    assert all(byte < 128 for byte in show_text), "show_runs.ps1 must be ASCII only (Windows PowerShell 5.1)"

    def shared(text: str) -> str:
        assert text.count(SHARED_BEGIN) == 1 and text.count(SHARED_END) == 1
        return text[text.index(SHARED_BEGIN): text.index(SHARED_END)].replace("\r\n", "\n")

    assert shared(run_text.decode("ascii")) == shared(show_text.decode("ascii"))


# ----------------------------------------------------------------------------- (f) -PrintOnly


@pytest.mark.parametrize("reactions", [True, False], ids=["with_reactions", "without_reactions"])
def test_print_only_prints_the_two_lines_exactly(tmp_path: Path, reactions: bool) -> None:
    root = make_tree(tmp_path, reactions=reactions)
    result = run_script(root, tmp_path, ["-Case", CASE, "-Machine", "B", "-Attempt", "2", "-Py", sys.executable, "-PrintOnly"])
    assert result.returncode == 0, result.stdout + result.stderr
    line1 = (
        r"tools\sprint\run_case.py --kind development --case Case9 --image case_studies\Case9\downloads\Case9.png"
        r" --workbook case_studies\Case9\setting_Case9.xlsx --answers case_studies\Case9\answers.json"
        r" --source-sheet case_studies\Case9\source.json --run-folder runs\Case9_B2"
        r" --marker logs\notes_B\HYSYS_IN_USE_CS-B.md --deadline-min 460 --agents on --live-llm"
        r" --cards basis,reviewer --free-rounds on --stop-after dry_run --solve-budget 220 --morris-r 4"
        r" --backbone-evals 24 --seed 1 --search-nets test"
    )
    line2 = (
        r"tools\sprint\run_case.py --kind development --case Case9 --image case_studies\Case9\downloads\Case9.png"
        r" --workbook case_studies\Case9\setting_Case9.xlsx --answers case_studies\Case9\answers.json"
        r" --source-sheet case_studies\Case9\source.json --run-folder runs\Case9_B2"
        r" --marker logs\notes_B\HYSYS_IN_USE_CS-B.md --deadline-min 1800 --agents on --live-llm"
        r" --cards basis,reviewer --free-rounds on --search-only --solve-budget 220 --morris-r 4"
        r" --backbone-evals 24 --seed 1 --search-nets test"
    )
    if reactions:
        line1 += r" --reactions case_studies\Case9\reactions.json"
        line2 += r" --reactions case_studies\Case9\reactions.json"
    out = lines_of(result)
    assert f"line 1: {line1}" in out
    assert f"line 2: {line2}" in out
    facts = [line for line in out if line.startswith("facts: ")]
    assert len(facts) == 1
    assert f"python {sys.executable}" in facts[0]
    assert ".env at the root: yes" in facts[0] and "OPENAI_API_KEY in the window: no" in facts[0]
    assert re.search(r"facts: \d{4}-\d\d-\d\d \d\d:\d\d:\d\d UTC ; head ", facts[0])
    assert written(root) == []


def test_print_only_takes_stop_after_and_the_default_names(tmp_path: Path) -> None:
    root = make_tree(tmp_path)
    result = run_script(root, tmp_path, ["-Case", CASE, "-StopAfter", "d0", "-PrintOnly"])
    assert result.returncode == 0, result.stdout + result.stderr
    out = lines_of(result)
    line1 = next(line for line in out if line.startswith("line 1: "))
    assert r"--run-folder runs\Case9_local1 --marker logs\notes_local\HYSYS_IN_USE_CS-local.md" in line1
    assert " --stop-after d0 " in line1 and "dry_run" not in line1
    assert any(line.startswith("line 2: ") for line in out)
    # the default Python is the clone's own .venv, which this made-up tree lacks: -PrintOnly says so and goes on
    facts = next(line for line in out if line.startswith("facts: "))
    assert "python " + str(root / ".venv" / "Scripts" / "python.exe") + " (missing)" in facts
    assert written(root) == []


def test_print_only_refuses_only_a_case_folder_that_lacks_a_file(tmp_path: Path) -> None:
    root = make_tree(tmp_path, env_file=False)
    # a window with PYTHONPATH and S2S_ and no key: -PrintOnly prints all the same
    ok = run_script(root, tmp_path, ["-Case", CASE, "-PrintOnly"], PYTHONPATH="x", S2S_MADE_UP="1")
    assert ok.returncode == 0, ok.stdout + ok.stderr
    (root / "case_studies" / CASE / "source.json").unlink()
    refused = run_script(root, tmp_path, ["-Case", CASE, "-PrintOnly"])
    assert refused.returncode == 2
    assert len(lines_of(refused)) == 1 and "source.json" in lines_of(refused)[0]
    assert written(root) == []


# ----------------------------------------------------------------------------- (g) the refusals


def assert_refused(result: subprocess.CompletedProcess, root: Path, *words: str) -> None:
    out = lines_of(result)
    assert result.returncode == 2, result.stdout + result.stderr
    assert len(out) == 1 and out[0].startswith("refused: "), out
    for word in words:
        assert word in out[0], out[0]
    assert written(root) == []


@pytest.mark.parametrize("missing", FIVE)
def test_refused_when_the_case_folder_lacks_a_file(tmp_path: Path, missing: str) -> None:
    root = make_tree(tmp_path)
    (root / "case_studies" / CASE / missing).unlink()
    result = run_script(root, tmp_path, ["-Case", CASE, "-Py", sys.executable])
    assert_refused(result, root, missing.replace("\\", "\\"))


def test_refused_without_the_case_folder(tmp_path: Path) -> None:
    root = make_tree(tmp_path)
    assert_refused(run_script(root, tmp_path, ["-Case", "Case8", "-Py", sys.executable]), root, "Case8")


def test_refused_when_the_python_is_missing(tmp_path: Path) -> None:
    root = make_tree(tmp_path)
    nowhere = tmp_path / "nowhere" / "python.exe"
    assert_refused(run_script(root, tmp_path, ["-Case", CASE, "-Py", str(nowhere)]), root, "python")
    # the default, the clone's own .venv, is missing in the made-up tree as well
    assert_refused(run_script(root, tmp_path, ["-Case", CASE]), root, "python")


@pytest.mark.parametrize("name", ["PYTHONPATH", "S2S_MADE_UP"])
def test_refused_when_the_window_holds_pythonpath_or_s2s(tmp_path: Path, name: str) -> None:
    root = make_tree(tmp_path)
    result = run_script(root, tmp_path, ["-Case", CASE, "-Py", sys.executable], **{name: "x"})
    assert_refused(result, root, name)


def test_refused_without_a_key_file_or_the_key_name(tmp_path: Path) -> None:
    root = make_tree(tmp_path, env_file=False)
    assert_refused(run_script(root, tmp_path, ["-Case", CASE, "-Py", sys.executable]), root, ".env", "OPENAI_API_KEY")
    # the name in the window is enough: the next check refuses (the run folder stands), not this one
    (root / "runs" / "Case9_local1").mkdir(parents=True)
    result = run_script(root, tmp_path, ["-Case", CASE, "-Py", sys.executable], OPENAI_API_KEY="made-up")
    assert result.returncode == 2 and "runs\\Case9_local1" in result.stdout and "OPENAI_API_KEY" not in result.stdout
    shutil.rmtree(root / "runs")


@pytest.mark.parametrize("taken", ["runs\\Case9_local1", "runs\\Case9_local1.console.txt", "runs\\Case9_local1.search.console.txt"])
def test_refused_when_the_run_folder_or_a_console_file_stands(tmp_path: Path, taken: str) -> None:
    root = make_tree(tmp_path)
    path = root / taken
    path.parent.mkdir(parents=True, exist_ok=True)
    if taken.endswith(".txt"):
        path.write_bytes(b"")
    else:
        path.mkdir()
    result = run_script(root, tmp_path, ["-Case", CASE, "-Py", sys.executable])
    out = lines_of(result)
    assert result.returncode == 2 and len(out) == 1 and out[0].startswith("refused: ") and taken in out[0]
    assert not (root / "logs").exists()


def test_refused_with_search_only_when_the_run_folder_does_not_stand(tmp_path: Path) -> None:
    root = make_tree(tmp_path)
    result = run_script(root, tmp_path, ["-Case", CASE, "-Py", sys.executable, "-SearchOnly"])
    assert_refused(result, root, "runs\\Case9_local1", "-SearchOnly")


@pytest.mark.parametrize(
    "args, word",
    [
        (["-Machine", "B-1"], "-Machine"),
        (["-Machine", "ABCDEFGHIJKLM"], "-Machine"),
        (["-Attempt", "0"], "-Attempt"),
        (["-Attempt", "x"], "-Attempt"),
        (["-RunName", "a b"], "-RunName"),
        (["-RunName", "a_test_1"], "-RunName"),
        (["-RunName", "new_test_1"], "-RunName"),
        (["-RunName", "C_TEST_1"], "-RunName"),
        (["-RunName", "_q_1"], "-RunName"),
        (["-StopAfter", "search"], "-StopAfter"),
        (["-StopAfter", "d0", "-SearchOnly"], "-SearchOnly"),
    ],
)
def test_refused_for_a_parameter_out_of_its_form(tmp_path: Path, args: list[str], word: str) -> None:
    root = make_tree(tmp_path)
    assert_refused(run_script(root, tmp_path, ["-Case", CASE, "-Py", sys.executable, *args]), root, word)


def test_refused_when_git_status_shows_more_than_the_protected_file(tmp_path: Path) -> None:
    root = make_tree(tmp_path)
    add_stand_in(root, {"1": {}, "2": {}})
    make_git(root)
    (root / "stray.txt").write_bytes(b"x")
    assert_refused(run_script(root, tmp_path, ["-Case", CASE, "-Py", sys.executable, "-StopAfter", "checks"]), root, "git status")


# ----------------------------------------------------------------------------- (h) the progress


def stage_lines(out: list[str]) -> list[str]:
    return [line for line in out if line.startswith("[")]


def assert_in_order(out: list[str], expected: list[str]) -> None:
    at = 0
    for want in expected:
        while at < len(out) and not out[at].startswith(want):
            at += 1
        assert at < len(out), f"no line starting with {want!r} in order; lines: {out}"
        at += 1


CHAIN_WORDS = [
    ("[1/10 checks]", "checks"), ("[2/10 fork]", "fork"), ("[3/10 basis]", "basis"), ("[4/10 d0]", "d0"),
    ("[5/10 loop]", "loop"), ("[6/10 accept]", "accept"), ("[7/10 export]", "export"), ("[8/10 dry_run]", "dry_run"),
]


def test_progress_of_a_whole_run_chain_then_search(tmp_path: Path) -> None:
    root = make_tree(tmp_path, reactions=True)
    add_stand_in(root, {"1": {}, "2": {"search_rows": 5}})
    # the protected file that git does not hold is the one line of git status that is allowed
    protected = root / "tools" / "hysys_probes" / "results" / "probe16_cs4_oracle.hsc"
    make_git(root)
    protected.parent.mkdir(parents=True)
    protected.write_bytes(b"made-up")
    result = run_script(root, tmp_path, ["-Case", CASE, "-Machine", "B", "-Py", sys.executable])
    out = lines_of(result)
    assert result.returncode == 0, "\n".join(out) + result.stderr
    expected: list[str] = []
    for label, _ in CHAIN_WORDS:
        expected += [label + " ", label + " Done: exit 0"]
    expected += ["[audit] ", "[audit] Done: exit 0", "[9/10 search] ", "[9/10 search] Done: exit 0", "[10/10 audit] ",
                 "[10/10 audit] Done: exit 0"]
    assert_in_order(stage_lines(out), expected)
    starts = [line for line in stage_lines(out) if line.endswith("...")]
    assert [line.split("]")[0] + "]" for line in starts] == [label for label, _ in CHAIN_WORDS] + ["[audit]", "[9/10 search]", "[10/10 audit]"]
    assert any(line.startswith("[2/10 fork] Reading the drawing and building the first flowsheet...") for line in out)
    search_done = next(line for line in out if line.startswith("[9/10 search] Done"))
    assert "rows written: 5 of the budget of 220" in search_done
    assert out[-1] == "run Case9_B1: chain exit 0; search exit 0"
    # the console files: the first line, everything the command printed, the last line
    for name, line in (("Case9_B1.console.txt", "1"), ("Case9_B1.search.console.txt", "2")):
        text = (root / "runs" / name).read_text(encoding="utf-8-sig")
        rows = [row for row in text.splitlines() if row.strip()]
        assert rows[0].startswith("start ") and r"args: tools\sprint\run_case.py --kind development" in rows[0]
        assert ".env at the root: yes" in rows[0] and "OPENAI_API_KEY in the window: no" in rows[0]
        assert f"stand-in line {line}" in text and "stand-in error output" in text
        assert f"stand-in cwd {root}" in text and f"stand-in pythonpath {root}" in text
        assert re.fullmatch(r"end \d{4}-\d\d-\d\d \d\d:\d\d:\d\d UTC ; exit 0", rows[-1])
    assert (root / "logs" / "notes_B").is_dir()


def test_progress_when_the_chain_stops_no_search(tmp_path: Path) -> None:
    root = make_tree(tmp_path)
    add_stand_in(root, {"1": {"stop_at": "loop", "stage_code": 3, "exit": 4}, "2": {}})
    make_git(root)
    result = run_script(root, tmp_path, ["-Case", CASE, "-Py", sys.executable])
    out = lines_of(result)
    assert result.returncode == 4, "\n".join(out) + result.stderr
    assert_in_order(stage_lines(out), ["[4/10 d0] Done: exit 0", "[5/10 loop] ", "[5/10 loop] Stopped: exit 3", "[audit] "])
    assert not any(line.startswith("[9/10 search]") for line in out)
    assert out[-1] == "run Case9_local1: chain exit 4; search not run"
    assert not (root / "runs" / "Case9_local1.search.console.txt").exists()


def test_a_check_run_stops_after_its_stage(tmp_path: Path) -> None:
    root = make_tree(tmp_path)
    add_stand_in(root, {"1": {}, "2": {}})
    make_git(root)
    result = run_script(root, tmp_path, ["-Case", CASE, "-Py", sys.executable, "-StopAfter", "basis"])
    out = lines_of(result)
    assert result.returncode == 0, "\n".join(out) + result.stderr
    assert_in_order(stage_lines(out), ["[3/10 basis] Done: exit 0", "[audit] Done: exit 0"])
    assert not any(line.startswith("[4/10 d0]") for line in out)
    assert out[-1] == "run Case9_local1: chain exit 0; search not run"


def test_search_only_after_a_search_that_stopped_before_it_began(tmp_path: Path) -> None:
    root = make_tree(tmp_path)
    add_stand_in(root, {"1": {}, "2": {"stop_at": "search", "stage_code": None, "child_started": False, "exit": 5}})
    make_git(root)
    first = run_script(root, tmp_path, ["-Case", CASE, "-Py", sys.executable])
    out = lines_of(first)
    assert first.returncode == 5, "\n".join(out) + first.stderr
    assert out[-1] == "run Case9_local1: chain exit 0; search exit 5"
    hint = [line for line in out if "stopped before it began" in line]
    assert len(hint) == 1 and "-SearchOnly" in hint[0] and "AspenHysys" in hint[0] and "HYSYS_IN_USE_" in hint[0]
    # the same line with -SearchOnly: line 2 alone, into the run folder of line 1; the console file goes on
    (root / "stand_in.json").write_text(json.dumps({"1": {}, "2": {"search_rows": 3}}), encoding="utf-8")
    subprocess.run(["git", "-c", "user.name=stand-in", "-c", "user.email=stand-in@example.invalid", "-c",
                    "commit.gpgsign=false", "commit", "-q", "-am", "plan"], cwd=root, check=True, capture_output=True)
    again = run_script(root, tmp_path, ["-Case", CASE, "-Py", sys.executable, "-SearchOnly"])
    out = lines_of(again)
    assert again.returncode == 0, "\n".join(out) + again.stderr
    assert not any(line.startswith("[1/10 checks]") for line in out)
    assert_in_order(stage_lines(out), ["[9/10 search] ", "[9/10 search] Done: exit 0", "[10/10 audit] Done: exit 0"])
    assert "rows written: 3 of the budget of 220" in next(line for line in out if line.startswith("[9/10 search] Done"))
    assert out[-1] == "run Case9_local1: chain not run (-SearchOnly); search exit 0"
    text = (root / "runs" / "Case9_local1.search.console.txt").read_text(encoding="utf-8-sig")
    assert [row for row in text.splitlines() if row.startswith("start ")].__len__() == 2
    assert text.rstrip().splitlines()[-1].endswith("; exit 0")


# ----------------------------------------------------------------------------- (i) show_runs.ps1


def write_rows(path: Path, rows: list) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write((row if isinstance(row, str) else json.dumps(row)) + "\n")


def test_show_runs_prints_the_state_the_stage_and_the_rows(tmp_path: Path) -> None:
    root = make_tree(tmp_path)
    runs = tmp_path / "some_runs"
    t = "2026-12-07T04:%02d:00.000000Z"
    chain = ["checks", "fork", "basis", "d0", "loop", "accept", "export", "dry_run"]
    # an ended chain line, with its level
    write_rows(runs / "Case9_B1" / "run_case_log.jsonl",
               [{"utc": t % 0, "event": "start", "pid": 999999996, "case": CASE, "search_only": False}]
               + [{"utc": t % (i + 1), "event": "stage_deadline", "stage": s} for i, s in enumerate(chain + ["audit"])]
               + [{"utc": t % 20, "event": "end", "exit": 0}])
    write_rows(runs / "Case9_B1" / "status.jsonl",
               [{"stage": s, "start": t % (i + 1), "end": t % (i + 2), "exit_code": 0} for i, s in enumerate(chain + ["audit"])])
    (runs / "Case9_B1" / "level.json").write_text(json.dumps({"level": "L2"}), encoding="utf-8")
    # a search that runs (this test's own process stands for it), with rows in its ledger and a row that is no JSON
    write_rows(runs / "Case9_B2" / "run_case_log.jsonl",
               [{"utc": t % 0, "event": "start", "pid": 999999996, "case": CASE, "search_only": False},
                {"utc": t % 9, "event": "end", "exit": 0},
                {"utc": t % 10, "event": "start", "pid": os.getpid(), "case": CASE, "search_only": True},
                {"utc": t % 11, "event": "stage_deadline", "stage": "search"},
                "no json"])
    write_rows(runs / "Case9_B2" / "status.jsonl", [{"stage": "dry_run", "start": t % 8, "end": t % 9, "exit_code": 0}])
    write_rows(runs / "Case9_B2" / "search" / "20261207T041100Z-0a0b0c" / "evaluations.jsonl", [{"n": n} for n in range(7)] + ["no json"])
    # a chain line with no end row whose process is gone, with a stop record
    write_rows(runs / "Case9_B3" / "run_case_log.jsonl",
               [{"utc": t % 0, "event": "start", "pid": 999999996, "case": CASE, "search_only": False},
                {"utc": t % 5, "event": "stage_deadline", "stage": "loop"}])
    write_rows(runs / "Case9_B3" / "status.jsonl", [{"stage": "d0", "start": t % 4, "end": t % 5, "exit_code": 0}])
    (runs / "Case9_B3" / "stop_record_public.json").write_text("{}", encoding="utf-8")
    # not shown: a folder whose name begins with _, and one without run_case_log.jsonl
    write_rows(runs / "_q_images" / "run_case_log.jsonl", [{"utc": t % 0, "event": "start", "pid": 1, "case": CASE}])
    (runs / "Case9_B4").mkdir()
    before = sorted(str(path) for path in tmp_path.rglob("*"))
    result = run_ps(root / "case_studies" / SHOW_SCRIPT.name, ["-Runs", str(runs)], cwd=tmp_path, env=child_env(tmp_path))
    out = lines_of(result)
    assert result.returncode == 0, "\n".join(out) + result.stderr
    assert sorted(str(path) for path in tmp_path.rglob("*")) == before, "show_runs.ps1 must write nothing"
    assert re.match(r"show_runs \d{4}-\d\d-\d\d \d\d:\d\d:\d\d UTC ", out[0])
    heads = [line for line in out if not line.startswith(" ") and line.startswith("Case9_")]
    assert heads == [
        "Case9_B1 ; case Case9 ; chain ; ended",
        f"Case9_B2 ; case Case9 ; search ; RUNNING (process {os.getpid()})",
        "Case9_B3 ; case Case9 ; chain ; no end row and the process is gone (process 999999996)",
    ]
    assert not any("_q_images" in line or "Case9_B4" in line for line in out)
    text = result.stdout
    block = {name: text[text.index(name + " ; "):] for name in ("Case9_B1", "Case9_B2", "Case9_B3")}
    assert "stage: [audit] since 2026-12-07 04:09:00 UTC" in block["Case9_B1"].split("Case9_B2")[0]
    assert "ended stages: checks 0, fork 0, basis 0, d0 0, loop 0, accept 0, export 0, dry_run 0, audit 0" in block["Case9_B1"]
    assert "end rows: exit 0" in block["Case9_B1"].split("Case9_B2")[0]
    assert "level: L2" in block["Case9_B1"].split("Case9_B2")[0]
    assert "stop record: none" in block["Case9_B1"].split("Case9_B2")[0]
    b2 = block["Case9_B2"].split("Case9_B3")[0]
    assert "stage: [9/10 search] since 2026-12-07 04:11:00 UTC" in b2
    assert "search rows: 7 of the budget of 220" in b2
    assert "end rows: exit 0" in b2 and "level: no level.json" in b2
    b3 = block["Case9_B3"]
    assert "stage: [5/10 loop] since 2026-12-07 04:05:00 UTC" in b3
    assert "ended stages: d0 0" in b3 and "end rows: none" in b3
    assert "stop record: stands" in b3 and "search rows: none" in b3
    # -Name takes one pattern
    one = run_ps(root / "case_studies" / SHOW_SCRIPT.name, ["-Runs", str(runs), "-Name", "*B3"], cwd=tmp_path, env=child_env(tmp_path))
    assert one.returncode == 0
    assert [line for line in lines_of(one) if line.startswith("Case9_")] == [heads[2]]


def test_show_runs_reads_the_clone_runs_folder_by_default(tmp_path: Path) -> None:
    root = make_tree(tmp_path)
    write_rows(root / "runs" / "Case9_A1" / "run_case_log.jsonl",
               [{"utc": "2026-12-07T04:00:00.000000Z", "event": "start", "pid": 999999996, "case": CASE, "search_only": False}])
    result = run_ps(root / "case_studies" / SHOW_SCRIPT.name, [], cwd=tmp_path, env=child_env(tmp_path))
    assert result.returncode == 0, result.stdout + result.stderr
    assert "Case9_A1 ; case Case9 ; chain ; no end row and the process is gone (process 999999996)" in lines_of(result)
