"""The two PowerShell scripts of the folder ``case_studies`` (amendment 217, 217.2, items 5 to 7,
with the advising session's points of 7 December). The run script takes its cases' folder from
its own place, so that a byte copy in ``case_studies_excel`` runs that folder's cases (amendment
226, 226.5 item 8).

``run_case_study.ps1`` runs one case study by the two lines of the chain command and shows the
progress in the window, stage by stage; ``show_runs.ps1`` shows where every run stands and
writes nothing. Each test makes a made-up clone under pytest's temporary folder: a git checkout
with one commit, holding the two scripts, a made-up case folder and a stand-in for
``tools/sprint/run_case.py`` that writes the records of a run folder step by step, as its plan
file says, and prints the chain's last line (no real case folder, no HYSYS, no model). The
scripts are started as a user starts them: ``powershell.exe -NoProfile -NonInteractive
-ExecutionPolicy Bypass -File SCRIPT ...`` in the made-up clone, with no PYTHONPATH, no S2S_ name
and a dummy OPENAI_API_KEY in the window; one test sends a real Ctrl+C to a console made without
a window. Windows only: the scripts are for Windows PowerShell 5.1.

The workbook form (amendment 226, 226.6 item 5; amendment 227, 227.3 items 4 to 6; amendment
228, 228.3 items 5 to 8): a made-up case folder with made-up bytes in place of the two
workbooks, and a stand-in for the package's command ``case-to-json`` in the made-up clone,
which writes its files and its record as its plan says (no real workbook is read or written).
The stand-in is a regular package ``sketch2sim`` at the clone's root, which is the line's folder
and its PYTHONPATH, so Python finds it before the editable install of the real package, whose
finder comes last.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
RUN_SCRIPT = REPO / "case_studies" / "run_case_study.ps1"
SHOW_SCRIPT = REPO / "case_studies" / "show_runs.ps1"
POWERSHELL = shutil.which("powershell.exe") or shutil.which("powershell")
GIT = shutil.which("git")

pytestmark = pytest.mark.skipif(
    sys.platform != "win32" or POWERSHELL is None, reason="the scripts are for Windows PowerShell"
)

CASE = "Case9"
FIVE = ("answers.json", "source.json", "drawing.json", f"setting_{CASE}.xlsx", f"downloads\\{CASE}.png")
SHARED_BEGIN = "# ---- shared reading of the run records: begin"
SHARED_END = "# ---- shared reading of the run records: end"
INTERRUPTED = 0xC000013A
# six budgeted rows (base, screening, init, backbone, densify), check rows between and after them
LEDGER = ["base", "screening", "screening", "init", "backbone", "verify", "eps_pair", "densify", "drift_check"]
HYSYS_LEFT = ("HYSYS and the marker may be left: check Task Manager and logs\\notes_* before a new start;"
              " the script removes nothing")
PROTECTED = "tools/hysys_probes/results/probe16_cs4_oracle.hsc"

STAND_IN = r'''"""A stand-in for tools/sprint/run_case.py: it writes the records of a run folder step by step."""
import json
import os
import sys
import time
from datetime import datetime, timedelta, timezone

CHAIN = ["checks", "fork", "basis", "d0", "loop", "accept", "export", "dry_run"]
RUN_ID = "20261207T000000Z-0a0b0c"


def utc(back=0.0):
    return (datetime.now(timezone.utc) - timedelta(seconds=back)).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def append(path, row):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a", encoding="utf-8", newline="\n") as handle:
        handle.write((row if isinstance(row, str) else json.dumps(row)) + "\n")


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)


args = sys.argv[1:]
folder = args[args.index("--run-folder") + 1]
search_only = "--search-only" in args
with open("stand_in.json", encoding="utf-8") as handle:
    plan = json.load(handle).get("2" if search_only else "1", {})
print("stand-in line", "2" if search_only else "1")
print("stand-in argv", json.dumps(sys.argv))
print("stand-in cwd", os.getcwd())
for name in ("PYTHONPATH", "PYTHONIOENCODING", "PYTHONUNBUFFERED"):
    print("stand-in", name, os.environ.get(name))
sys.stdout.flush()
print("stand-in error output", file=sys.stderr)
sys.stderr.flush()
if plan.get("refuse"):
    print("refused: the stand-in refuses this line", file=sys.stderr)
    sys.exit(2)
log = os.path.join(folder, "run_case_log.jsonl")
status = os.path.join(folder, "status.jsonl")
append(log, {"utc": utc(), "event": "start", "pid": os.getpid(), "kind": "development",
             "case": args[args.index("--case") + 1], "search_only": search_only})
# as the chain's line 1: run_case_log.jsonl stays open for writing for the command's whole life, with
# a lock on one byte at 1 << 30, far beyond the end of the file (while it is open for writing, a read
# that does not share writing fails)
import msvcrt
lock_handle = open(log, "a+b")
lock_handle.seek(1 << 30)
msvcrt.locking(lock_handle.fileno(), msvcrt.LK_NBLCK, 1)
if search_only:
    # as the chain: a retry first moves the stopped search command's records into search_stopped_N
    # (its level.json among them), then line 1's level.json is kept as attempt_level.json
    if os.path.exists(os.path.join(folder, "run_case_command_search.json")):
        number = 1
        while os.path.exists(os.path.join(folder, "search_stopped_%d" % number)):
            number += 1
        os.makedirs(os.path.join(folder, "search_stopped_%d" % number))
        for name in ("stop_record.json", "stop_record_public.json", "level.json"):
            if os.path.exists(os.path.join(folder, name)):
                os.replace(os.path.join(folder, name), os.path.join(folder, "search_stopped_%d" % number, name))
    if os.path.exists(os.path.join(folder, "level.json")):
        os.replace(os.path.join(folder, "level.json"), os.path.join(folder, "attempt_level.json"))
    write(os.path.join(folder, "run_case_command_search.json"), "{}\n")
stages = ["search"] if search_only else CHAIN[: CHAIN.index(args[args.index("--stop-after") + 1]) + 1]
code = 0
interrupted = None
audit_hold = 0.1
for stage in stages:
    append(log, {"utc": utc(plan.get("backdate", {}).get(stage, 0.0)), "event": "stage_deadline", "stage": stage,
                 "deadline_s": 60.0, "rule": "stand-in"})
    start = utc()
    child_end = None
    extra = {"run_id": RUN_ID} if stage == "search" else {}
    if stage == "checks":
        time.sleep(0.05)
        child_end = utc()
        append(log, {"utc": utc(), "event": "stage_deadline", "stage": "loader", "deadline_s": 9.0, "rule": "stand-in"})
        extra["loader_exit"] = 0
    if stage == "accept":
        time.sleep(0.05)
        child_end = utc()
        append(log, {"utc": utc(), "event": "stage_deadline", "stage": "reviewer", "deadline_s": 9.0, "rule": "stand-in"})
        extra["reviewer_exit"] = 0
    if stage == "loop" and plan.get("rounds"):
        for n in (1, 2, 3):
            append(os.path.join(folder, "loop", "20261207T000000Z-0a0b0c", "rounds.jsonl"), {"round": n, "part": "P%d" % n})
    if stage == "search" and plan.get("ledger"):
        ledger = os.path.join(folder, "search", RUN_ID, "search", "20261207T000100Z-0d0e0f", "evaluations.jsonl")
        for origin in plan["ledger"]:
            # two keys that differ only in case, as a ledger row may hold
            append(ledger, {"origin": origin, "x": {"T_in": 1.0, "t_in": 2.0}})
        append(ledger, "no json")
        if plan.get("decoy"):
            # a launcher folder newer by name than the search row's run_id: not this search's ledger
            append(os.path.join(folder, "search", "20261207T235959Z-0f0f0f", "search", "20261207T235959Z-0e0e0e",
                                "evaluations.jsonl"), {"origin": "base"})
    if stage == plan.get("ctrl_c_at"):
        # a real Ctrl+C of the console comes while the stage waits; the records follow, as the chain's
        try:
            write(os.path.join(folder, "ctrl_c_ready.txt"), str(os.getpid()))
            time.sleep(90)
        except KeyboardInterrupt:
            append(status, {"stage": stage, "start": start, "end": utc(), "exit_code": 1, "timed_out": False,
                            "child_started": True, "interrupted": True})
            append(log, {"utc": utc(), "event": "interrupted", "at": stage})
            print("interrupted at " + stage + ": the stand-in runs its audit", file=sys.stderr, flush=True)
            interrupted = stage
            audit_hold = plan.get("audit_hold", 6.0)
            break
    else:
        time.sleep(plan.get("hold", {}).get(stage, 0.3))
    if stage == plan.get("no_record_at"):
        sys.exit(plan["exit"])
    if stage == plan.get("interrupt_at"):
        append(status, {"stage": stage, "start": start, "end": utc(), "exit_code": plan.get("stage_code", 1),
                        "timed_out": False, "child_started": plan.get("child_started", True), "interrupted": True, **extra})
        append(log, {"utc": utc(), "event": "interrupted", "at": stage})
        print("interrupted at " + stage + ": the stand-in runs its audit", file=sys.stderr)
        interrupted = stage
        break
    if stage == plan.get("stop_at"):
        append(status, {"stage": stage, "start": start, "end": utc(), "exit_code": plan.get("stage_code"),
                        "timed_out": plan.get("timed_out", False), "child_started": plan.get("child_started", True),
                        **extra})
        if plan.get("stop_record"):
            for name in ("stop_record_public.json", "stop_record.json"):
                write(os.path.join(folder, name), "{}")
        code = plan["exit"]
        break
    append(status, {"stage": stage, "start": start, "end": child_end or utc(), "exit_code": 0, "timed_out": False,
                    "child_started": True, **extra})
    if stage == plan.get("fail_after"):
        code = plan["exit"]
        break
append(log, {"utc": utc(), "event": "stage_deadline", "stage": "audit", "deadline_s": 60.0, "rule": "stand-in"})
start = utc()
time.sleep(audit_hold)
append(status, {"stage": "audit", "start": start, "end": utc(), "exit_code": 0, "timed_out": False, "child_started": True})
if plan.get("level"):
    write(os.path.join(folder, "level.json"), json.dumps({"level": plan["level"]}))
note = plan.get("note", "The stand-in's note.")
if interrupted:
    append(log, {"utc": utc(), "event": "end", "exit": None, "interrupted": interrupted, "attempt": {}})
    print(json.dumps({"exit": None, "interrupted": interrupted, "run_folder": folder, "note": note}), flush=True)
    raise KeyboardInterrupt
append(log, {"utc": utc(), "event": "end", "exit": code, "attempt": {}})
last = {"exit": code, "run_folder": folder}
if search_only and code != 0:
    last["note"] = note
print(json.dumps(last), flush=True)
print("a line after the last line, no JSON", flush=True)
sys.exit(code)
'''

DRIVER = r'''"""Starts the run script in this process's own console (the test makes it without a window),
sends one Ctrl+C to that console once the stand-in waits in its stage, and writes what it saw.
Usage: driver.py SPEC.json"""
import ctypes
import json
import os
import signal
import subprocess
import sys
import time

spec = json.load(open(sys.argv[1], encoding="utf-8"))
result = {}
k32 = ctypes.windll.kernel32
pids = (ctypes.c_uint * 16)()
result["console"] = k32.GetConsoleProcessList(pids, 16)
if result["console"] > 2:  # this driver and the launcher of its Python, no other process
    result["abort"] = "the console is shared with other processes"
else:
    k32.SetConsoleCtrlHandler(None, False)  # Ctrl+C on, for the processes started from here
    signal.signal(signal.SIGINT, signal.SIG_IGN)  # the driver itself takes no Ctrl+C
    with open(spec["window"], "wb") as window:
        child = subprocess.Popen(spec["command"], cwd=spec["cwd"], env=spec["env"], stdout=window,
                                 stderr=subprocess.STDOUT)
        deadline = time.time() + 120
        while not os.path.exists(spec["ready"]) and child.poll() is None and time.time() < deadline:
            time.sleep(0.1)
        result["ready"] = os.path.exists(spec["ready"])
        if result["ready"]:
            time.sleep(1.0)
            result["sent"] = bool(k32.GenerateConsoleCtrlEvent(0, 0))
        try:
            child.wait(timeout=150)
        except subprocess.TimeoutExpired:
            child.kill()
            child.wait()
            result["killed"] = True
        result["exit"] = child.returncode
with open(spec["result"], "w", encoding="utf-8") as handle:
    json.dump(result, handle)
'''


def git(root: Path, *args: str) -> None:
    subprocess.run(["git", "-c", "user.name=stand-in", "-c", "user.email=stand-in@example.invalid",
                    "-c", "commit.gpgsign=false", *args], cwd=root, check=True, capture_output=True,
                   env=child_env(root.parent))


def make_tree(tmp_path: Path, *, reactions: bool = False, env_file: bool = False, plan: dict | None = None,
              clone: bool = True, books: str = "", page: str | None = None) -> Path:
    """A made-up clone: the two scripts, one made-up case folder with the five files (and
    ``reactions.json`` where asked), the stand-in and its plan, and (with ``clone``) a git checkout
    with one commit; runs, logs, .env and the plan are ignored by git, as in the clone. With
    ``books`` (``case`` or ``both``) the case folder is in the workbook form, with the stand-in
    converter (``put_books``). With ``page`` (the text of its ``__init__.py``) the stand-in of the
    results page stands as its package (``put_page``)."""
    if clone and GIT is None:
        pytest.skip("git is missing: the made-up tree is a git checkout")
    root = tmp_path / "clone"
    (root / "case_studies" / CASE / "downloads").mkdir(parents=True)
    shutil.copyfile(RUN_SCRIPT, root / "case_studies" / RUN_SCRIPT.name)
    shutil.copyfile(SHOW_SCRIPT, root / "case_studies" / SHOW_SCRIPT.name)
    folder = root / "case_studies" / CASE
    for name in FIVE:
        (folder / name).write_bytes(b"made-up\n")
    if reactions:
        (folder / "reactions.json").write_bytes(b"{}\n")
    (root / "tools" / "sprint").mkdir(parents=True)
    (root / "tools" / "sprint" / "run_case.py").write_text(STAND_IN, encoding="utf-8", newline="\n")
    set_plan(root, plan or {"1": {}, "2": {}})
    (root / ".gitignore").write_text("runs/\nlogs/\n.env\nstand_in.json\n", encoding="ascii", newline="\n")
    if env_file:
        (root / ".env").write_bytes(b"made-up\n")
    if books:
        put_books(root, books)
    if page is not None:
        put_page(root, init=page)
    if clone:
        git(root, "init", "-q")
        git(root, "add", "-A")
        git(root, "commit", "-q", "-m", "made-up tree")
    # the protected file stands at the root, untracked: the one line of git status that is allowed
    (root / PROTECTED).parent.mkdir(parents=True, exist_ok=True)
    (root / PROTECTED).write_bytes(b"made-up\n")
    return root


def set_plan(root: Path, plan: dict) -> None:
    (root / "stand_in.json").write_text(json.dumps(plan), encoding="utf-8")


def child_env(tmp_path: Path, *, key: bool = True, **extra: str) -> dict[str, str]:
    """The window of a test: no name that begins with PYTHON, no S2S_ name, a dummy OPENAI_API_KEY (unless ``key`` is
    false); git reads no system or user config and no user ignore file (HOME and XDG_CONFIG_HOME
    point into the temporary folder), and stops its search for a repository at the temporary folder."""
    env = {
        name: value
        for name, value in os.environ.items()
        if name.upper() not in ("OPENAI_API_KEY", "PSMODULEPATH", "HOME", "XDG_CONFIG_HOME")
        and not name.upper().startswith(("S2S_", "GIT_", "PYTHON"))
    }
    empty = tmp_path / "gitconfig_empty"
    if not empty.exists():
        empty.write_bytes(b"")
    env.update({"GIT_CEILING_DIRECTORIES": str(tmp_path), "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": str(empty),
                "HOME": str(tmp_path / "home"), "XDG_CONFIG_HOME": str(tmp_path / "xdg")})
    if key:
        env["OPENAI_API_KEY"] = "made-up-for-the-test"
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


def run_script(root: Path, args: list[str], *, key: bool = True, **extra: str) -> subprocess.CompletedProcess:
    return run_ps(root / "case_studies" / RUN_SCRIPT.name, args, cwd=root, env=child_env(root.parent, key=key, **extra))


def snapshot(top: Path) -> dict[str, tuple[int, int]]:
    """Every file and folder under ``top`` but git's own, with its size and its time of change."""
    found = {}
    for path in top.rglob("*"):
        if ".git" in path.relative_to(top).parts:
            continue
        stat = path.stat()
        found[str(path.relative_to(top))] = (stat.st_size if path.is_file() else 0, stat.st_mtime_ns)
    return found


def console_text(root: Path, name: str) -> str:
    raw = (root / "runs" / name).read_bytes()
    assert not raw.startswith(b"\xef\xbb\xbf"), "the console file is UTF-8 without a byte order mark"
    return raw.decode("utf-8")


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
    for text in (run_text.decode("ascii"), show_text.decode("ascii")):
        # no variable of the window is set, and the full stop record is never named
        assert not re.search(r"\$env:\w+\s*=", text)
        assert "stop_record.json" not in text
        # every record is read through a FileStream with sharing, never by ReadAllLines
        assert "ReadAllLines" not in text
    assert ("powershell -NoProfile -ExecutionPolicy Bypass -File case_studies\\run_case_study.ps1 -Case cs4 -Machine A"
            " -PrintOnly") in run_text.decode("ascii")


# ----------------------------------------------------------------------------- (f) -PrintOnly


@pytest.mark.parametrize("reactions", [True, False], ids=["with_reactions", "without_reactions"])
def test_print_only_prints_the_two_lines_exactly(tmp_path: Path, reactions: bool) -> None:
    root = make_tree(tmp_path, reactions=reactions)
    before = snapshot(root)
    result = run_script(root, ["-Case", CASE, "-Machine", "B", "-Attempt", "2", "-Py", sys.executable, "-PrintOnly"])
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
    assert re.search(r"facts: \d{4}-\d\d-\d\d \d\d:\d\d:\d\d UTC ; head [0-9a-f]{8} ; machine ", facts[0])
    assert f"python {sys.executable} ;" in facts[0]
    assert ".env at the root: no" in facts[0] and "OPENAI_API_KEY in the window: yes" in facts[0]
    assert facts[0].endswith("git status --porcelain lines: 1")
    assert out[-1] == ("each line runs in the root with this Python, PYTHONPATH set to the root for the command alone;"
                       " -PrintOnly started nothing")
    assert snapshot(root) == before


@pytest.mark.parametrize("reactions", [True, False], ids=["with_reactions", "without_reactions"])
def test_print_only_in_the_json_form_prints_exactly_its_lines(tmp_path: Path, reactions: bool) -> None:
    # exactly the lines of the JSON form, with no line of the converter (amendment 227, 227.3 item 5); the test
    # above keeps its two assertions as they stood at 9f6b2e6e (amendment 234, 234.4 item 6 (b))
    root = make_tree(tmp_path, reactions=reactions)
    before = snapshot(root)
    result = run_script(root, ["-Case", CASE, "-Machine", "B", "-Attempt", "2", "-Py", sys.executable, "-PrintOnly"])
    assert result.returncode == 0, result.stdout + result.stderr
    head = (r"tools\sprint\run_case.py --kind development --case Case9 --image case_studies\Case9\downloads\Case9.png"
            r" --workbook case_studies\Case9\setting_Case9.xlsx --answers case_studies\Case9\answers.json"
            r" --source-sheet case_studies\Case9\source.json --run-folder runs\Case9_B2"
            r" --marker logs\notes_B\HYSYS_IN_USE_CS-B.md")
    more = r" --reactions case_studies\Case9\reactions.json" if reactions else ""
    out = lines_of(result)
    assert out[0].startswith("facts: ") and out[1].startswith("root: ")
    assert out[2:] == [f"line 1: {head} --deadline-min 460{FLAGS} --stop-after dry_run{NETS}{more}",
                       f"line 2: {head} --deadline-min 1800{FLAGS} --search-only{NETS}{more}",
                       "line 2 runs only after line 1 has ended with exit 0", LAST_PRINT_ONLY]
    assert snapshot(root) == before


def test_print_only_takes_stop_after_and_the_default_names(tmp_path: Path) -> None:
    root = make_tree(tmp_path)
    result = run_script(root, ["-Case", CASE, "-StopAfter", "d0", "-PrintOnly"])
    assert result.returncode == 0, result.stdout + result.stderr
    out = lines_of(result)
    line1 = next(line for line in out if line.startswith("line 1: "))
    assert r"--run-folder runs\Case9_local1 --marker logs\notes_local\HYSYS_IN_USE_CS-local.md" in line1
    assert " --stop-after d0 " in line1 and "dry_run" not in line1
    assert any(line.startswith("line 2: ") for line in out)
    # the default Python is the clone's own .venv, which this made-up tree lacks: -PrintOnly says so and goes on
    facts = next(line for line in out if line.startswith("facts: "))
    assert "python " + str(root / ".venv" / "Scripts" / "python.exe") + " (missing)" in facts
    assert not (root / "runs").exists() and not (root / "logs").exists()


def test_print_only_refuses_only_a_case_folder_that_lacks_a_file(tmp_path: Path) -> None:
    root = make_tree(tmp_path)
    # a window with PYTHONPATH and S2S_ and no key: -PrintOnly prints all the same
    ok = run_script(root, ["-Case", CASE, "-PrintOnly"], key=False, PYTHONPATH="x", S2S_MADE_UP="1")
    assert ok.returncode == 0, ok.stdout + ok.stderr
    (root / "case_studies" / CASE / "source.json").unlink()
    refused = run_script(root, ["-Case", CASE, "-PrintOnly"])
    assert refused.returncode == 2
    assert len(lines_of(refused)) == 1 and "source.json" in lines_of(refused)[0]
    assert not (root / "runs").exists() and not (root / "logs").exists()


# ----------------------------------------------------------------------------- (g) the refusals


def assert_refused(result: subprocess.CompletedProcess, root: Path, before: dict, *words: str) -> None:
    out = lines_of(result)
    assert result.returncode == 2, result.stdout + result.stderr
    assert len(out) == 1 and out[0].startswith("refused: "), out
    for word in words:
        assert word in out[0], out[0]
    assert snapshot(root) == before, "a refusal writes nothing"


@pytest.mark.parametrize("missing", FIVE)
def test_refused_when_the_case_folder_lacks_a_file(tmp_path: Path, missing: str) -> None:
    root = make_tree(tmp_path)
    (root / "case_studies" / CASE / missing).unlink()
    before = snapshot(root)
    assert_refused(run_script(root, ["-Case", CASE, "-Py", sys.executable]), root, before, missing)


def test_refused_without_the_case_folder(tmp_path: Path) -> None:
    root = make_tree(tmp_path)
    before = snapshot(root)
    assert_refused(run_script(root, ["-Case", "Case8", "-Py", sys.executable]), root, before, "Case8")


def test_refused_when_the_python_is_missing(tmp_path: Path) -> None:
    root = make_tree(tmp_path)
    before = snapshot(root)
    nowhere = tmp_path / "nowhere" / "python.exe"
    assert_refused(run_script(root, ["-Case", CASE, "-Py", str(nowhere)]), root, before, "Python")
    # the default, the clone's own .venv, is missing in the made-up tree as well
    assert_refused(run_script(root, ["-Case", CASE]), root, before, "Python")


@pytest.mark.parametrize("name", ["PYTHONPATH", "S2S_MADE_UP"])
def test_refused_when_the_window_holds_pythonpath_or_s2s(tmp_path: Path, name: str) -> None:
    root = make_tree(tmp_path)
    before = snapshot(root)
    assert_refused(run_script(root, ["-Case", CASE, "-Py", sys.executable], **{name: "x"}), root, before, name)


def test_refused_without_a_key_file_or_the_key_name(tmp_path: Path) -> None:
    root = make_tree(tmp_path)
    before = snapshot(root)
    assert_refused(run_script(root, ["-Case", CASE, "-Py", sys.executable], key=False), root, before, ".env",
                   "OPENAI_API_KEY")
    # a .env of 0 bytes counts as none (its length alone is read)
    (root / ".env").write_bytes(b"")
    before = snapshot(root)
    assert_refused(run_script(root, ["-Case", CASE, "-Py", sys.executable], key=False), root, before, ".env",
                   "OPENAI_API_KEY")
    facts = [line for line in lines_of(run_script(root, ["-Case", CASE, "-Py", sys.executable, "-PrintOnly"], key=False))
             if line.startswith("facts: ")]
    assert len(facts) == 1 and ".env at the root: empty ;" in facts[0]
    # a file .env that is not empty is enough: the next check refuses, not this one
    (root / ".env").write_bytes(b"made-up\n")
    (root / "runs" / "Case9_local1").mkdir(parents=True)
    result = run_script(root, ["-Case", CASE, "-Py", sys.executable], key=False)
    assert result.returncode == 2 and "runs\\Case9_local1" in result.stdout and "OPENAI_API_KEY" not in result.stdout


@pytest.mark.parametrize("taken", ["runs\\Case9_local1", "runs\\Case9_local1.console.txt", "runs\\Case9_local1.search.console.txt"])
def test_refused_when_the_run_folder_or_a_console_file_stands(tmp_path: Path, taken: str) -> None:
    root = make_tree(tmp_path)
    path = root / taken
    path.parent.mkdir(parents=True, exist_ok=True)
    if taken.endswith(".txt"):
        path.write_bytes(b"")
    else:
        path.mkdir()
    before = snapshot(root)
    assert_refused(run_script(root, ["-Case", CASE, "-Py", sys.executable]), root, before, taken)


def test_refused_with_search_only_when_the_run_folder_does_not_stand(tmp_path: Path) -> None:
    root = make_tree(tmp_path)
    before = snapshot(root)
    assert_refused(run_script(root, ["-Case", CASE, "-Py", sys.executable, "-SearchOnly"]), root, before,
                   "runs\\Case9_local1", "-SearchOnly")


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
    before = snapshot(root)
    assert_refused(run_script(root, ["-Case", CASE, "-Py", sys.executable, *args]), root, before, word)


def test_refused_for_a_percent_sign_in_an_argument(tmp_path: Path) -> None:
    # each argument goes to cmd.exe in double quotes, where %NAME% would still be expanded
    root = make_tree(tmp_path)
    odd = tmp_path / "py%PATH%" / "python.exe"
    odd.parent.mkdir()
    odd.write_bytes(b"")
    before = snapshot(root)
    assert_refused(run_script(root, ["-Case", CASE, "-Py", str(odd)]), root, before, "percent sign", str(odd))


def test_refused_when_git_status_shows_more_than_the_protected_file(tmp_path: Path) -> None:
    root = make_tree(tmp_path)
    (root / "stray.txt").write_bytes(b"x")
    before = snapshot(root)
    assert_refused(run_script(root, ["-Case", CASE, "-Py", sys.executable, "-StopAfter", "checks"]), root, before,
                   "git status --porcelain", "stray.txt")


def test_refused_when_the_protected_file_is_tracked_and_changed(tmp_path: Path) -> None:
    root = make_tree(tmp_path)
    git(root, "add", PROTECTED)
    git(root, "commit", "-q", "-m", "the protected file tracked")
    (root / PROTECTED).write_bytes(b"changed\n")
    before = snapshot(root)
    assert_refused(run_script(root, ["-Case", CASE, "-Py", sys.executable]), root, before,
                   "git status --porcelain", " M " + PROTECTED)


def test_refused_when_the_protected_file_does_not_stand_in_a_clone(tmp_path: Path) -> None:
    root = make_tree(tmp_path)
    (root / PROTECTED).unlink()
    before = snapshot(root)
    result = run_script(root, ["-Case", CASE, "-Py", sys.executable])
    assert_refused(result, root, before)
    assert lines_of(result) == ["refused: tools\\hysys_probes\\results\\probe16_cs4_oracle.hsc does not stand at the root:"
                                " every HYSYS stage of every case needs it (case_studies\\README.md, Before the first run)"]
    # -PrintOnly does not ask for it
    assert run_script(root, ["-Case", CASE, "-Py", sys.executable, "-PrintOnly"]).returncode == 0


def test_refused_when_a_hysys_marker_stands(tmp_path: Path) -> None:
    root = make_tree(tmp_path)
    marker = root / "logs" / "notes_Z" / "HYSYS_IN_USE_CS-Z.md"
    marker.parent.mkdir(parents=True)
    marker.write_bytes(b"made-up\n")
    before = snapshot(root)
    result = run_script(root, ["-Case", CASE, "-Py", sys.executable])
    assert_refused(result, root, before)
    assert lines_of(result) == ["refused: a HYSYS marker stands: logs\\notes_Z\\HYSYS_IN_USE_CS-Z.md (a run is going in"
                                " this clone, or one was killed; the script removes nothing)"]
    assert marker.exists()


@pytest.mark.parametrize("args", [["-PrintOnyl"], ["-StopAftr", "fork"]], ids=["PrintOnyl", "StopAftr"])
def test_refused_for_an_unknown_argument(tmp_path: Path, args: list[str]) -> None:
    root = make_tree(tmp_path)
    before = snapshot(root)
    result = run_script(root, ["-Case", CASE, "-Py", sys.executable, *args])
    assert_refused(result, root, before, "unknown argument(s): " + args[0], "check the spelling")
    assert not (root / "runs").exists()


def test_refused_outside_a_clone(tmp_path: Path) -> None:
    if GIT is None:
        pytest.skip("git is missing")
    root = make_tree(tmp_path, clone=False)
    before = snapshot(root)
    assert_refused(run_script(root, ["-Case", CASE, "-Py", sys.executable]), root, before, "git status failed")


def test_refused_when_git_is_missing(tmp_path: Path) -> None:
    root = make_tree(tmp_path)
    windows = os.environ.get("SystemRoot", r"C:\Windows")
    bare = os.pathsep.join([os.path.join(windows, "System32"), windows,
                            os.path.join(windows, "System32", "WindowsPowerShell", "v1.0")])
    if shutil.which("git", path=bare) is not None:
        pytest.skip("git stands in the folders of Windows itself")
    before = snapshot(root)
    assert_refused(run_script(root, ["-Case", CASE, "-Py", sys.executable], PATH=bare), root, before, "git is missing")


# ----------------------------------------------------------------------------- (h) the progress


def assert_in_order(out: list[str], expected: list[str]) -> None:
    at = 0
    for want in expected:
        while at < len(out) and not (out[at].startswith(want) if isinstance(want, str) else want.fullmatch(out[at])):
            at += 1
        assert at < len(out), f"no line {want!r} in order; lines: {out}"
        at += 1


def run_lines(root: Path, args: list[str]) -> tuple[subprocess.CompletedProcess, list[str]]:
    result = run_script(root, args)
    return result, lines_of(result)


CHAIN = ["checks", "fork", "basis", "d0", "loop", "accept", "export", "dry_run"]
WORDS = {
    "checks": "Checking the drawing, sheets and workbook",
    "fork": "Reading the drawing and building the first flowsheet",
    "basis": "Writing the design basis from the user sheet",
    "d0": "Completing the flowsheet in HYSYS (D0)",
    "loop": "Building the case to meet the product claim",
    "accept": "Checking the built case; the reviewer comments",
    "export": "Writing the base folder for the search",
    "dry_run": "Checking the base folder, no HYSYS",
    "search": "Searching designs, then the front and report",
    "audit": "Auditing the run folder and writing the level",
}


def label(stage: str, search_line: bool = False) -> str:
    if stage == "audit" and not search_line:
        return "[audit]"
    shown = "Sketch2Simulation Pipeline" if stage == "fork" else stage
    return f"[{(CHAIN + ['search', 'audit']).index(stage) + 1}/10 {shown}]"


def chain_lines(last: str = "dry_run") -> list:
    """The lines of line 1 from its start to the audit, for a chain whose stages all end with exit 0."""
    lines: list = []
    for stage in CHAIN[: CHAIN.index(last) + 1]:
        lines.append(f"{label(stage)} {WORDS[stage]}...")
        if stage == "checks":
            continue
        if stage == "fork":
            lines.insert(-1, "[1/10 checks] passed")
        tail = r"; reviewer exit 0" if stage == "accept" else ""
        lines.append(re.compile(re.escape(f"{label(stage)} done: exit 0 in ") + r"\dm\d\ds" + re.escape(tail)))
    lines.append(f"[audit] {WORDS['audit']}...")
    lines.append(re.compile(re.escape("[audit] done: exit 0 in ") + r"\dm\d\ds"))
    return lines


def test_progress_of_a_whole_run_chain_then_search(tmp_path: Path) -> None:
    # the loop and the search hold for 8 s with a start row back-dated by 130 s and 310 s, so
    # that the two-minute line of the loop and the five-minute line of the search come at once
    plan = {"1": {"rounds": True, "hold": {"loop": 8.0}, "backdate": {"loop": 130}, "level": "LA"},
            "2": {"ledger": LEDGER, "hold": {"search": 8.0}, "backdate": {"search": 310}, "level": "LB"}}
    root = make_tree(tmp_path, reactions=True, plan=plan)
    # the protected file that git does not hold (make_tree writes it) is the one line of git status allowed
    result, out = run_lines(root, ["-Case", CASE, "-Machine", "B", "-Py", sys.executable])
    assert result.returncode == 0, "\n".join(out) + result.stderr
    expected = ["line 1: the build (stages 1 to 8, checks to dry_run)", "start ",
                r"the command's output goes to runs\Case9_B1.console.txt", r"the build command has taken runs\Case9_B1 (process "]
    expected += chain_lines()
    loop_beat = re.compile(re.escape("[5/10 loop] still running, ") + r"2m\d\ds so far; round 3, part P3")
    expected.insert(expected.index(f"[5/10 loop] {WORDS['loop']}...") + 1, loop_beat)
    expected += ["line 2: the search (stages 1 to 8 were line 1)", "start ",
                 r"the command's output goes to runs\Case9_B1.search.console.txt", r"the build command has taken runs\Case9_B1 (process ",
                 f"[9/10 search] {WORDS['search']}...",
                 "[9/10 search] 6 of 220 budgeted solves done, phase: Bayesian Optimisation; 5 min so far",
                 re.compile(re.escape("[9/10 search] done: exit 0 in ") + r"0m0\ds"
                            + re.escape("; 6 of 220 budgeted solves done, phase: Bayesian Optimisation")),
                 f"[10/10 audit] {WORDS['audit']}...",
                 re.compile(re.escape("[10/10 audit] done: exit 0 in ") + r"0m0\ds")]
    assert_in_order(out, expected)
    assert out[0] == "line 1: the build (stages 1 to 8, checks to dry_run)"
    # the last lines: the level of line 2 (level.json) and of line 1 (attempt_level.json), then the run
    assert out[-3:] == ["level: LB", "line 1 level: LA", "run Case9_B1: build exit 0; search exit 0"]
    # the inner steps loader and reviewer print no line; checks shows no exit code of its own
    assert not any("loader" in line or "[reviewer" in line for line in out)
    assert not any(line.startswith("[1/10 checks] done") for line in out)
    # a line that ends with exit 0 brings no note of the chain
    assert not any(line.startswith("the build's note") for line in out)
    # exactly one two-minute line of the loop and one five-minute line of the search
    assert len([line for line in out if line.startswith("[5/10 loop] still running, ")]) == 1
    assert len([line for line in out if line.startswith("[9/10 search] ") and line.endswith(" min so far")]) == 1
    # the chain command got line 1 and line 2 as -PrintOnly prints them
    printed = lines_of(run_script(root, ["-Case", CASE, "-Machine", "B", "-Py", sys.executable, "-PrintOnly"]))
    for name, number in (("Case9_B1.console.txt", "1"), ("Case9_B1.search.console.txt", "2")):
        argv = [row for row in console_text(root, name).splitlines() if row.startswith("stand-in argv ")]
        given = [row for row in printed if row.startswith(f"line {number}: ")]
        assert len(argv) == 1 and len(given) == 1
        assert json.loads(argv[0][len("stand-in argv "):]) == given[0][len(f"line {number}: "):].split(" ")
    # the console files: the first line, everything the command printed, the last line
    for name, line in (("Case9_B1.console.txt", "1"), ("Case9_B1.search.console.txt", "2")):
        text = console_text(root, name)
        rows = [row for row in text.splitlines() if row.strip()]
        assert rows[0].startswith("start ") and r"args: tools\sprint\run_case.py --kind development" in rows[0]
        assert ".env at the root: no" in rows[0] and "OPENAI_API_KEY in the window: yes" in rows[0]
        assert f"stand-in line {line}" in text and "stand-in error output" in text
        assert f"stand-in cwd {root}" in text and f"stand-in PYTHONPATH {root}" in text
        assert "stand-in PYTHONIOENCODING utf-8" in text and "stand-in PYTHONUNBUFFERED 1" in text
        assert re.fullmatch(r"end \d{4}-\d\d-\d\d \d\d:\d\d:\d\d UTC ; exit 0", rows[-1])
    assert (root / "logs" / "notes_B").is_dir()


def test_progress_when_a_stage_fails_no_search(tmp_path: Path) -> None:
    plan = {"1": {"stop_at": "loop", "stage_code": 3, "timed_out": True, "exit": 4, "stop_record": True}, "2": {}}
    root = make_tree(tmp_path, plan=plan)
    result, out = run_lines(root, ["-Case", CASE, "-Py", sys.executable])
    assert result.returncode == 4, "\n".join(out) + result.stderr
    assert_in_order(out, chain_lines("d0")[:-2] + [
        f"[5/10 loop] {WORDS['loop']}...",
        re.compile(re.escape("[5/10 loop] FAILED: exit 3 in ") + r"0m0\ds \(timed out\)"),
        "[audit] ", r"stop record: runs\Case9_local1\stop_record_public.json stands",
        "run Case9_local1: build exit 4; search not run"])
    assert out[-1] == "run Case9_local1: build exit 4; search not run"
    assert not any(line.startswith(("[6/10 accept]", "[9/10 search]", "line 2", "the build's note")) for line in out)
    assert not (root / "runs" / "Case9_local1.search.console.txt").exists()


def test_a_child_ended_at_its_deadline_without_an_exit_code_reads_failed_not_not_started(tmp_path: Path) -> None:
    # the chain writes exit_code null with timed_out true where the child that it ended at the stage's
    # deadline has not exited within its wait: the child ran (child_started true), so both scripts read
    # the row as a stage that failed by its deadline, not as a stage whose child did not start
    plan = {"1": {"stop_at": "loop", "stage_code": None, "timed_out": True, "child_started": True, "exit": 4}, "2": {}}
    root = make_tree(tmp_path, plan=plan)
    result, out = run_lines(root, ["-Case", CASE, "-Py", sys.executable])
    assert result.returncode == 4, "\n".join(out) + result.stderr
    assert_in_order(out, [f"[5/10 loop] {WORDS['loop']}...",
                          "[5/10 loop] FAILED: no exit code (timed out)",
                          "run Case9_local1: build exit 4; search not run"])
    assert not any("not started" in line for line in out)
    shown = run_ps(root / "case_studies" / SHOW_SCRIPT.name, [], cwd=root, env=child_env(tmp_path))
    assert shown.returncode == 0, shown.stdout + shown.stderr
    block = block_of(lines_of(shown), "Case9_local1")
    ended = [line for line in block if line.startswith("    ended stages: ")]
    assert len(ended) == 1 and ", loop no exit code (timed out)" in ended[0], block
    assert not any("not started" in line for line in block), block


def test_a_check_run_stops_after_its_stage(tmp_path: Path) -> None:
    root = make_tree(tmp_path, plan={"1": {"level": "LA"}, "2": {}})
    result, out = run_lines(root, ["-Case", CASE, "-Py", sys.executable, "-StopAfter", "basis"])
    assert result.returncode == 0, "\n".join(out) + result.stderr
    assert out[0] == "line 1: the build (stages 1 to 3, checks to basis), a check run"
    assert_in_order(out, chain_lines("basis") + ["level: LA", "run Case9_local1: build exit 0; search not run"])
    assert not any(line.startswith(("[4/10 d0]", "line 1 level")) for line in out)
    assert out[-1] == "run Case9_local1: build exit 0; search not run"


def test_a_check_run_to_the_dry_run_names_the_search_that_can_follow(tmp_path: Path) -> None:
    root = make_tree(tmp_path, plan={"1": {"level": "LA"}, "2": {}})
    result, out = run_lines(root, ["-Case", CASE, "-Py", sys.executable, "-StopAfter", "dry_run"])
    assert result.returncode == 0, "\n".join(out) + result.stderr
    assert out[-4:] == ["the search can follow:",
                        "    powershell -NoProfile -ExecutionPolicy Bypass -File case_studies\\run_case_study.ps1 -Case Case9"
                        f" -Machine local -RunName Case9_local1 -SearchOnly -Py '{sys.executable}'",
                        "level: LA", "run Case9_local1: build exit 0; search not run"]


def test_checks_pass_by_the_end_row_when_no_stage_follows(tmp_path: Path) -> None:
    root = make_tree(tmp_path)
    result, out = run_lines(root, ["-Case", CASE, "-Py", sys.executable, "-StopAfter", "checks"])
    assert result.returncode == 0, "\n".join(out) + result.stderr
    assert_in_order(out, [f"[1/10 checks] {WORDS['checks']}...", "[1/10 checks] ended; its verdict follows after the audit",
                          "[audit] ", "[audit] done: exit 0", "[1/10 checks] passed",
                          "run Case9_local1: build exit 0; search not run"])


def test_checks_pass_where_the_audit_alone_ends_with_exit_7(tmp_path: Path) -> None:
    root = make_tree(tmp_path, plan={"1": {"fail_after": "checks", "exit": 7}, "2": {}})
    result, out = run_lines(root, ["-Case", CASE, "-Py", sys.executable, "-StopAfter", "checks"])
    assert result.returncode == 7, "\n".join(out) + result.stderr
    assert_in_order(out, ["[1/10 checks] ended; its verdict follows after the audit", "[audit] done: exit 0",
                          "[1/10 checks] passed", "run Case9_local1: build exit 7; search not run"])
    assert not any("FAILED" in line for line in out)
    shown = run_ps(root / "case_studies" / SHOW_SCRIPT.name, [], cwd=root, env=child_env(tmp_path))
    ended = [line for line in block_of(lines_of(shown), "Case9_local1") if line.startswith("    ended stages: ")]
    assert len(ended) == 1 and ended[0].startswith("    ended stages: checks passed"), ended


def test_checks_that_fail_with_exit_3(tmp_path: Path) -> None:
    root = make_tree(tmp_path, plan={"1": {"fail_after": "checks", "exit": 3}, "2": {}})
    result, out = run_lines(root, ["-Case", CASE, "-Py", sys.executable])
    assert result.returncode == 3, "\n".join(out) + result.stderr
    assert_in_order(out, [f"[1/10 checks] {WORDS['checks']}...", "[1/10 checks] ended; its verdict follows after the audit",
                          "[audit] done: exit 0",
                          "[1/10 checks] FAILED: the answer check or the freeze check (see runs\\Case9_local1\\answer_check.txt,"
                          " runs\\Case9_local1\\freeze_check.txt); build exit 3",
                          "run Case9_local1: build exit 3; search not run"])
    assert not any("passed" in line or line.startswith("[2/10 Sketch2Simulation Pipeline]") for line in out)


def test_search_only_after_a_search_that_stopped_before_it_began(tmp_path: Path) -> None:
    note = "The search stopped before its child process started (made-up words of the stand-in)."
    plan = {"1": {"level": "LA"},
            "2": {"stop_at": "search", "stage_code": None, "child_started": False, "exit": 5, "note": note, "level": "LB"}}
    root = make_tree(tmp_path, plan=plan)
    first, out = run_lines(root, ["-Case", CASE, "-Py", sys.executable])
    assert first.returncode == 5, "\n".join(out) + first.stderr
    # a row without an exit code, or with child_started false: not started, and no count of the ledger
    assert "[9/10 search] not started (exit code none)" in out
    hint = [line for line in out if "stopped before it began" in line]
    assert len(hint) == 1 and "-SearchOnly" in hint[0] and "AspenHysys" in hint[0] and "HYSYS_IN_USE_" in hint[0]
    retry = ("    powershell -NoProfile -ExecutionPolicy Bypass -File case_studies\\run_case_study.ps1 -Case Case9"
             f" -Machine local -RunName Case9_local1 -SearchOnly -Py '{sys.executable}'")
    # the chain's note, word for word, then the -SearchOnly line (child_started false, the end row's exit a number)
    at = out.index(hint[0])
    assert out[at - 1] == "the build's note: " + note
    assert out[at + 1] == retry
    assert out[-4:] == [HYSYS_LEFT, "level: LB", "line 1 level: LA", "run Case9_local1: build exit 0; search exit 5"]
    assert not any(line.startswith("the search ran and stopped") for line in out)
    # a -SearchOnly line that ends without the chain's last line: the note of the command before it,
    # in the same console file, is not taken
    set_plan(root, {"1": {}, "2": {"no_record_at": "search", "exit": 1}})
    cut, out = run_lines(root, ["-Case", CASE, "-Py", sys.executable, "-SearchOnly"])
    assert cut.returncode == 1, "\n".join(out) + cut.stderr
    assert "[9/10 search] ended without its record (build exit 1)" in out
    assert not any(line.startswith("the build's note") or "stopped before it began" in line for line in out)
    # the stopped search's level.json went into search_stopped_1: line 1's level stands
    assert out[-3:] == ["no search row was written (build exit 1); no retry in this run folder; see the build's note",
                        "line 1 level: LA", "run Case9_local1: build not run (-SearchOnly); search exit 1"]
    # the same line with -SearchOnly: line 2 alone, into the run folder of line 1; the console file goes on
    set_plan(root, {"1": {}, "2": {"ledger": ["base", "screening", "init"]}})
    again, out = run_lines(root, ["-Case", CASE, "-Py", sys.executable, "-SearchOnly"])
    assert again.returncode == 0, "\n".join(out) + again.stderr
    assert out[0] == "line 2: the search (stages 1 to 8 were line 1)"
    assert not any(line.startswith(("[1/10 checks]", "the build's note")) for line in out)
    assert_in_order(out, [f"[9/10 search] {WORDS['search']}...",
                          re.compile(re.escape("[9/10 search] done: exit 0 in ") + r"0m0\ds"
                                     + re.escape("; 3 of 220 budgeted solves done, phase: Sobol' Sequence")),
                          "[10/10 audit] done: exit 0", "run Case9_local1: build not run (-SearchOnly); search exit 0"])
    text = console_text(root, "Case9_local1.search.console.txt")
    assert len([row for row in text.splitlines() if row.startswith("start ")]) == 3
    assert len([row for row in text.splitlines() if row.startswith("end ")]) == 3
    assert text.rstrip().splitlines()[-1].endswith("; exit 0")


def test_a_search_that_ran_and_stopped_gets_no_retry_line(tmp_path: Path) -> None:
    note = "The run folder holds a search command (made-up words of the stand-in)."
    plan = {"1": {}, "2": {"stop_at": "search", "stage_code": 1, "child_started": True, "exit": 4, "stop_record": True,
                           "ledger": ["base", "screening"], "decoy": True, "note": note}}
    root = make_tree(tmp_path, plan=plan)
    result, out = run_lines(root, ["-Case", CASE, "-Py", sys.executable])
    assert result.returncode == 4, "\n".join(out) + result.stderr
    # the ledger of the search row's run_id, not the launcher folder that is newer by name
    assert_in_order(out, [re.compile(re.escape("[9/10 search] FAILED: exit 1 in ") + r"0m0\ds"
                                     + re.escape("; 2 of 220 budgeted solves done, phase: Morris Screening")),
                          "the build's note: " + note,
                          "the search ran and stopped; no retry in this run folder",
                          "stop record: runs\\Case9_local1\\stop_record_public.json stands",
                          "run Case9_local1: build exit 0; search exit 4"])
    assert out[-1] == "run Case9_local1: build exit 0; search exit 4"
    assert not any("-SearchOnly" in line for line in out)


def test_a_search_that_ended_with_0_in_a_command_that_did_not(tmp_path: Path) -> None:
    root = make_tree(tmp_path, plan={"1": {}, "2": {"fail_after": "search", "exit": 7}})
    result, out = run_lines(root, ["-Case", CASE, "-Py", sys.executable])
    assert result.returncode == 7, "\n".join(out) + result.stderr
    assert out[-2:] == ["the search ended with exit 0; the command ended with exit 7 (see the audit line above);"
                        " no retry in this run folder", "run Case9_local1: build exit 0; search exit 7"]


def test_a_ctrl_c_in_the_search_spends_it_also_before_its_child_started(tmp_path: Path) -> None:
    # the search's row says child_started false, but the end row's exit is null: no -SearchOnly line
    note = "Interrupted (Ctrl+C); made-up words of the stand-in."
    plan = {"1": {}, "2": {"interrupt_at": "search", "stage_code": None, "child_started": False, "note": note}}
    root = make_tree(tmp_path, plan=plan)
    result, out = run_lines(root, ["-Case", CASE, "-Py", sys.executable])
    assert result.returncode & 0xFFFFFFFF == INTERRUPTED, "\n".join(out) + result.stderr
    assert_in_order(out, [f"[9/10 search] {WORDS['search']}...",
                          "[9/10 search] interrupted (Ctrl+C): exit code none in ",
                          "interrupted at search: the build runs its audit",
                          "[10/10 audit] done: exit 0",
                          "the build's note: " + note,
                          "the search ran and stopped; no retry in this run folder"])
    assert out[-2:] == ["run Case9_local1: build exit 0; search interrupted at search (no exit code)", HYSYS_LEFT]
    assert not any("-SearchOnly" in line or "stopped before it began" in line for line in out)
    # no ledger: no solve recorded yet
    assert any(line.startswith("[9/10 search] interrupted (Ctrl+C): exit code none in ")
               and line.endswith("; no solve recorded yet (preparing)") for line in out), out


def test_an_interrupt_of_the_chain(tmp_path: Path) -> None:
    root = make_tree(tmp_path, plan={"1": {"interrupt_at": "d0", "level": "LI"}, "2": {}})
    result, out = run_lines(root, ["-Case", CASE, "-Py", sys.executable])
    assert result.returncode & 0xFFFFFFFF == INTERRUPTED, "\n".join(out) + result.stderr
    assert_in_order(out, chain_lines("basis")[:-2] + [
        f"[4/10 d0] {WORDS['d0']}...",
        re.compile(re.escape("[4/10 d0] interrupted (Ctrl+C): exit code 1 in ") + r"0m0\ds"),
        "interrupted at d0: the build runs its audit and writes its records, then its last line; do not close this window",
        "[audit] done: exit 0"])
    assert out[-3:] == ["level: LI", "run Case9_local1: build interrupted at d0 (no exit code); search not run", HYSYS_LEFT]
    assert not any(line.startswith("the build's note") for line in out)
    assert not (root / "runs" / "Case9_local1.search.console.txt").exists()
    last = console_text(root, "Case9_local1.console.txt").rstrip().splitlines()[-1]
    assert re.fullmatch(r"end \d{4}-\d\d-\d\d \d\d:\d\d:\d\d UTC ; exit -1073741510", last)


@pytest.mark.parametrize("audit_hold", [6.0, 0.0], ids=["chain_ends_after_the_poll", "chain_ends_within_the_poll"])
def test_one_real_ctrl_c_reaches_the_chain_and_the_script_waits_for_its_records(tmp_path: Path, audit_hold: float) -> None:
    # the script runs in a console of its own (made without a window), and one Ctrl+C goes to every
    # process of that console, as when a user presses it: this script, cmd.exe and the stand-in. The
    # chain ends 6 s after the Ctrl+C (the script's stop comes while it still runs), or at once (within
    # the script's wait of 3 s, so that the stop may come only after the chain's end)
    root = make_tree(tmp_path, plan={"1": {"ctrl_c_at": "d0", "level": "LC", "audit_hold": audit_hold}, "2": {}})
    spec = {
        "command": [POWERSHELL, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File",
                    str(root / "case_studies" / RUN_SCRIPT.name), "-Case", CASE, "-Py", sys.executable],
        "cwd": str(root), "env": child_env(tmp_path), "ready": str(root / "runs" / "Case9_local1" / "ctrl_c_ready.txt"),
        "window": str(tmp_path / "window.txt"), "result": str(tmp_path / "result.json"),
    }
    (tmp_path / "driver.py").write_text(DRIVER, encoding="utf-8")
    (tmp_path / "spec.json").write_text(json.dumps(spec), encoding="utf-8")
    subprocess.run([sys.executable, str(tmp_path / "driver.py"), str(tmp_path / "spec.json")], cwd=tmp_path,
                   creationflags=subprocess.CREATE_NO_WINDOW, timeout=300)
    for _ in range(300):
        if (tmp_path / "result.json").exists():
            break
        time.sleep(0.1)
    seen = json.loads((tmp_path / "result.json").read_text(encoding="utf-8"))
    if seen.get("abort"):
        pytest.skip(seen["abort"])
    window = (tmp_path / "window.txt").read_bytes().decode("utf-8", "replace")
    out = [line.rstrip() for line in window.splitlines() if line.strip()]
    assert seen.get("ready") and seen.get("sent") and not seen.get("killed"), (seen, out)
    assert seen["exit"] & 0xFFFFFFFF == INTERRUPTED, (seen, out)
    # the script waited while the chain wrote its records, and showed them
    if audit_hold > 3.0:
        assert "waiting for the build to write its interrupt records" in out, out
    assert_in_order(out, [f"[4/10 d0] {WORDS['d0']}...",
                          re.compile(re.escape("[4/10 d0] interrupted (Ctrl+C): exit code 1 in ") + r"\dm\d\ds"),
                          "interrupted at d0: the build runs its audit and writes its records, then its last line;"
                          " do not close this window",
                          f"[audit] {WORDS['audit']}...",
                          re.compile(re.escape("[audit] done: exit 0 in ") + r"0m0\ds")])
    assert out[-3:] == ["level: LC", "run Case9_local1: build interrupted at d0 (no exit code); search not run", HYSYS_LEFT]
    text = console_text(root, "Case9_local1.console.txt")
    assert '{"exit": null, "interrupted": "d0"' in text
    assert re.fullmatch(r"end \d{4}-\d\d-\d\d \d\d:\d\d:\d\d UTC ; exit -1073741510", text.rstrip().splitlines()[-1])
    assert not (root / "runs" / "Case9_local1.search.console.txt").exists()


def test_a_refusal_of_the_chain(tmp_path: Path) -> None:
    root = make_tree(tmp_path, plan={"1": {"refuse": True}, "2": {}})
    result, out = run_lines(root, ["-Case", CASE, "-Py", sys.executable])
    assert result.returncode == 2, "\n".join(out) + result.stderr
    assert out[-3:] == ["the build says: refused: the stand-in refuses this line",
                        "refused by the build (exit 2); see the console file runs\\Case9_local1.console.txt",
                        "run Case9_local1: build exit 2; search not run"]
    assert not any(line.startswith("[") for line in out)
    text = console_text(root, "Case9_local1.console.txt")
    assert "refused: the stand-in refuses this line" in text and text.rstrip().endswith("; exit 2")


def test_a_stage_that_ended_without_its_record(tmp_path: Path) -> None:
    root = make_tree(tmp_path, plan={"1": {"no_record_at": "basis", "exit": 1}, "2": {}})
    result, out = run_lines(root, ["-Case", CASE, "-Py", sys.executable])
    assert result.returncode == 1, "\n".join(out) + result.stderr
    assert_in_order(out, ["[1/10 checks] passed", "[2/10 Sketch2Simulation Pipeline] done: exit 0", f"[3/10 basis] {WORDS['basis']}...",
                          "[3/10 basis] ended without its record (build exit 1)",
                          "run Case9_local1: build exit 1; search not run"])


# ----------------------------------------------------------------------------- (i) show_runs.ps1


def write_rows(path: Path, rows: list) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write((row if isinstance(row, str) else json.dumps(row)) + "\n")


def stamp(when: datetime) -> str:
    return when.strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def block_of(out: list[str], name: str) -> list[str]:
    at = next(i for i, line in enumerate(out) if line.startswith(name + " ; "))
    end = next((i for i in range(at + 1, len(out)) if not out[i].startswith("    ")), len(out))
    return out[at:end]


def test_show_runs_prints_the_state_the_stage_and_the_rows(tmp_path: Path) -> None:
    root = make_tree(tmp_path)
    runs = tmp_path / "some_runs"
    t = "2026-12-07T04:%02d:00.000000Z"
    chain = CHAIN
    # B1: line 1 and line 2 ended in one folder; the level of each; the ledger of the search row's
    # run_id (a launcher folder newer by name is not taken); two stopped searches
    write_rows(runs / "Case9_B1" / "run_case_log.jsonl",
               [{"utc": t % 0, "event": "start", "pid": 999999996, "case": CASE, "search_only": False}]
               + [{"utc": t % (i + 1), "event": "stage_deadline", "stage": s} for i, s in enumerate(chain + ["audit"])]
               + [{"utc": t % 10, "event": "end", "exit": 0},
                  {"utc": t % 20, "event": "start", "pid": 999999996, "case": CASE, "search_only": True},
                  {"utc": t % 21, "event": "stage_deadline", "stage": "search"},
                  {"utc": t % 30, "event": "stage_deadline", "stage": "audit"},
                  {"utc": t % 31, "event": "end", "exit": 0}])
    write_rows(runs / "Case9_B1" / "status.jsonl",
               [{"stage": s, "start": t % (i + 1), "end": t % (i + 2), "exit_code": 0} for i, s in enumerate(chain + ["audit"])]
               + [{"stage": "search", "start": t % 21, "end": t % 30, "exit_code": 0, "run_id": "20261207T042000Z-0a0b0c"},
                  {"stage": "audit", "start": t % 30, "end": t % 31, "exit_code": 0}])
    write_rows(runs / "Case9_B1" / "search" / "20261207T042000Z-0a0b0c" / "search" / "20261207T042100Z-0d0e0f" / "evaluations.jsonl",
               [{"origin": origin, "x": {"T_in": 1.0, "t_in": 2.0}} for origin in LEDGER] + ["no json"])
    write_rows(runs / "Case9_B1" / "search" / "20261207T235959Z-0f0f0f" / "search" / "20261207T235959Z-0e0e0e" / "evaluations.jsonl",
               [{"origin": "base"}])
    for name in ("search_stopped_10", "search_stopped_2", "search_stopped_1", "search_stopped_x"):
        (runs / "Case9_B1" / name).mkdir(parents=True)
    (runs / "Case9_B1" / "level.json").write_text(json.dumps({"level": "L3"}), encoding="utf-8")
    (runs / "Case9_B1" / "attempt_level.json").write_text(json.dumps({"level": "L2"}), encoding="utf-8")
    # B2: a chain that runs: a python whose start time fits the start row; the loop's round and part
    sleeper = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(120)"],
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    try:
        now = datetime.now(timezone.utc)
        write_rows(runs / "Case9_B2" / "run_case_log.jsonl",
                   [{"utc": stamp(now), "event": "start", "pid": sleeper.pid, "case": CASE, "search_only": False}]
                   + [{"utc": stamp(now + timedelta(seconds=i + 1)), "event": "stage_deadline", "stage": s}
                      for i, s in enumerate(["checks", "loader", "fork", "basis", "d0", "loop"])]
                   + ["no json"])
        write_rows(runs / "Case9_B2" / "status.jsonl",
                   [{"stage": s, "start": stamp(now + timedelta(seconds=i + 1)), "end": stamp(now + timedelta(seconds=i + 2)),
                     "exit_code": 0} for i, s in enumerate(["checks", "fork", "basis", "d0"])])
        write_rows(runs / "Case9_B2" / "loop" / "20261207T000000Z-0a0b0c" / "rounds.jsonl",
                   [{"round": 1, "part": "P1"}, {"round": 2, "part": "P2"}])
        # B3: no end row, the process is gone; a public stop record; a stage without an exit code
        write_rows(runs / "Case9_B3" / "run_case_log.jsonl",
                   [{"utc": t % 0, "event": "start", "pid": 999999996, "case": CASE, "search_only": False},
                    {"utc": t % 5, "event": "stage_deadline", "stage": "loop"}])
        write_rows(runs / "Case9_B3" / "status.jsonl",
                   [{"stage": "fork", "start": t % 2, "end": t % 3, "exit_code": 0, "child_started": False},
                    {"stage": "basis", "start": t % 3, "end": t % 4, "exit_code": None},
                    {"stage": "d0", "start": t % 4, "end": t % 5, "exit_code": 0, "child_started": True}])
        (runs / "Case9_B3" / "stop_record_public.json").write_text("{}", encoding="utf-8")
        # B4: no end row; the pid is a python (this test's own) that started long before the row
        later = stamp(datetime.now(timezone.utc) + timedelta(hours=1))
        write_rows(runs / "Case9_B4" / "run_case_log.jsonl",
                   [{"utc": later, "event": "start", "pid": os.getpid(), "case": CASE, "search_only": False}])
        # B5: checks failed (exit 3); only the full stop record, which show_runs does not take; level null
        write_rows(runs / "Case9_B5" / "run_case_log.jsonl",
                   [{"utc": t % 0, "event": "start", "pid": 999999996, "case": CASE, "search_only": False},
                    {"utc": t % 1, "event": "stage_deadline", "stage": "checks"},
                    {"utc": t % 2, "event": "stage_deadline", "stage": "audit"},
                    {"utc": t % 3, "event": "end", "exit": 3}])
        write_rows(runs / "Case9_B5" / "status.jsonl",
                   [{"stage": "checks", "start": t % 1, "end": t % 2, "exit_code": 0},
                    {"stage": "audit", "start": t % 2, "end": t % 3, "exit_code": 0}])
        (runs / "Case9_B5" / "stop_record.json").write_text("{}", encoding="utf-8")
        (runs / "Case9_B5" / "level.json").write_text(json.dumps({"level": None}), encoding="utf-8")
        # B6: an interrupt in d0; a level.json that does not parse
        write_rows(runs / "Case9_B6" / "run_case_log.jsonl",
                   [{"utc": t % 0, "event": "start", "pid": 999999996, "case": CASE, "search_only": False},
                    {"utc": t % 4, "event": "stage_deadline", "stage": "d0"},
                    {"utc": t % 5, "event": "interrupted", "at": "d0"},
                    {"utc": t % 6, "event": "stage_deadline", "stage": "audit"},
                    {"utc": t % 7, "event": "end", "exit": None, "interrupted": "d0"}])
        write_rows(runs / "Case9_B6" / "status.jsonl",
                   [{"stage": "d0", "start": t % 4, "end": t % 5, "exit_code": 1, "interrupted": True},
                    {"stage": "audit", "start": t % 6, "end": t % 7, "exit_code": 0}])
        (runs / "Case9_B6" / "level.json").write_text("not json", encoding="utf-8")
        # B8: no end row; the pid is a python (the sleeper) that started long after the row: Windows
        # gave the pid again, so the run's own process is gone
        write_rows(runs / "Case9_B8" / "run_case_log.jsonl",
                   [{"utc": stamp(datetime.now(timezone.utc) - timedelta(hours=1)), "event": "start", "pid": sleeper.pid,
                     "case": CASE, "search_only": False}])
        # not shown: the closed run folders (also where -Name fits them), and a folder without run_case_log.jsonl
        for closed in ("_q_images", "a_test_Case9_A1", "new_test_Case9", "C_TEST_Case9"):
            write_rows(runs / closed / "run_case_log.jsonl", [{"utc": t % 0, "event": "start", "pid": 1, "case": CASE}])
        (runs / "Case9_B7").mkdir()
        before = snapshot(tmp_path)
        result = run_ps(root / "case_studies" / SHOW_SCRIPT.name, ["-Runs", str(runs)], cwd=root, env=child_env(tmp_path))
        out = lines_of(result)
        assert result.returncode == 0, "\n".join(out) + result.stderr
        assert snapshot(tmp_path) == before, "show_runs.ps1 must write nothing"
        assert re.match(r"show_runs \d{4}-\d\d-\d\d \d\d:\d\d:\d\d UTC ; runs folder ", out[0])
        heads = [line for line in out if line.startswith("Case9_")]
        assert heads == [
            "Case9_B1 ; case Case9 ; search ; ended",
            f"Case9_B2 ; case Case9 ; build ; RUNNING (process {sleeper.pid})",
            "Case9_B3 ; case Case9 ; build ; no end row and the process is gone (process 999999996)",
            f"Case9_B4 ; case Case9 ; build ; no end row and the process is gone (process {os.getpid()})",
            "Case9_B5 ; case Case9 ; build ; ended",
            "Case9_B6 ; case Case9 ; build ; ended",
            f"Case9_B8 ; case Case9 ; build ; no end row and the process is gone (process {sleeper.pid})",
        ]
        assert not any(word in line for line in out[1:] for word in ("_q_images", "_test_", "TEST", "Case9_B7"))
        assert block_of(out, "Case9_B1")[1:] == [
            "    stage: [10/10 audit] since 2026-12-07 04:30:00 UTC",
            "    ended stages: search 0, audit 0",
            "    end rows: exit 0, exit 0",
            "    search: 6 of 220 budgeted solves done, phase: Bayesian Optimisation",
            "    stop record: none",
            "    stopped searches: search_stopped_1, search_stopped_2, search_stopped_10",
            "    level: L3",
            "    line 1 level: L2",
        ]
        b2 = block_of(out, "Case9_B2")
        assert re.fullmatch(r"    stage: \[5/10 loop\] since \d{4}-\d\d-\d\d \d\d:\d\d:\d\d UTC ; round 2, part P2", b2[1])
        # no level.json and no attempt_level.json: no level line
        assert b2[2:] == ["    ended stages: checks passed, Sketch2Simulation Pipeline 0, basis 0, d0 0", "    end rows: none",
                          "    search: no search folder", "    stop record: none"]
        assert block_of(out, "Case9_B3")[1:] == [
            "    stage: [5/10 loop] since 2026-12-07 04:05:00 UTC", "    ended stages: Sketch2Simulation Pipeline not started, basis not started, d0 0",
            "    end rows: none", "    search: no search folder", "    stop record: stop_record_public.json stands"]
        assert block_of(out, "Case9_B5")[1:4] == [
            "    stage: [audit] since 2026-12-07 04:02:00 UTC",
            "    ended stages: checks FAILED (see answer_check.txt, freeze_check.txt), audit 0", "    end rows: exit 3"]
        assert block_of(out, "Case9_B5")[5:] == ["    stop record: none", "    level: null"]
        assert block_of(out, "Case9_B6")[2:4] == ["    ended stages: d0 interrupted, audit 0", "    end rows: interrupted at d0"]
        assert block_of(out, "Case9_B6")[-1] == "    level: level.json does not parse"
        # -Name takes one pattern; a closed run folder stays closed also where the pattern fits it
        one = run_ps(root / "case_studies" / SHOW_SCRIPT.name, ["-Runs", str(runs), "-Name", "*B3"], cwd=root,
                     env=child_env(tmp_path))
        assert one.returncode == 0
        assert [line for line in lines_of(one) if line.startswith("Case9_")] == [heads[2]]
        for pattern in ("*test*", "a_test*", "_*"):
            closed = run_ps(root / "case_studies" / SHOW_SCRIPT.name, ["-Runs", str(runs), "-Name", pattern], cwd=root,
                            env=child_env(tmp_path))
            assert closed.returncode == 0 and lines_of(closed)[1:] == ["no run folder"], lines_of(closed)
        assert snapshot(tmp_path) == before, "show_runs.ps1 must write nothing"
    finally:
        sleeper.kill()
        sleeper.wait(timeout=30)


def test_show_runs_reads_the_clone_runs_folder_by_default(tmp_path: Path) -> None:
    root = make_tree(tmp_path)
    # no folder runs yet: said, exit 0; a misspelt parameter: refused, exit 2
    none = run_ps(root / "case_studies" / SHOW_SCRIPT.name, [], cwd=root, env=child_env(tmp_path))
    assert none.returncode == 0 and lines_of(none)[-1] == "no run yet: the folder runs does not exist", none.stdout
    typo = run_ps(root / "case_studies" / SHOW_SCRIPT.name, ["-Nmae", "x"], cwd=root, env=child_env(tmp_path))
    assert typo.returncode == 2 and lines_of(typo)[-1].startswith("unknown argument(s): -Nmae"), typo.stdout
    write_rows(root / "runs" / "Case9_A1" / "run_case_log.jsonl",
               [{"utc": "2026-12-07T04:00:00.000000Z", "event": "start", "pid": 999999996, "case": CASE, "search_only": False}])
    result = run_ps(root / "case_studies" / SHOW_SCRIPT.name, [], cwd=root, env=child_env(tmp_path))
    assert result.returncode == 0, result.stdout + result.stderr
    assert "Case9_A1 ; case Case9 ; build ; no end row and the process is gone (process 999999996)" in lines_of(result)
    missing = run_ps(root / "case_studies" / SHOW_SCRIPT.name, ["-Runs", str(tmp_path / "none")], cwd=root,
                     env=child_env(tmp_path))
    assert missing.returncode == 2 and lines_of(missing)[-1] == "no such folder"
    # -Runs that names a closed run folder, or a folder inside one of the clone's runs folder: refused
    write_rows(root / "runs" / "_q_images" / "inner" / "Case9_A2" / "run_case_log.jsonl",
               [{"utc": "2026-12-07T04:00:00.000000Z", "event": "start", "pid": 999999996, "case": CASE}])
    write_rows(tmp_path / "elsewhere" / "a_test_runs" / "Case9_A3" / "run_case_log.jsonl",
               [{"utc": "2026-12-07T04:00:00.000000Z", "event": "start", "pid": 999999996, "case": CASE}])
    for closed in (root / "runs" / "_q_images", root / "runs" / "_q_images" / "inner", tmp_path / "elsewhere" / "a_test_runs"):
        refused = run_ps(root / "case_studies" / SHOW_SCRIPT.name, ["-Runs", str(closed)], cwd=root, env=child_env(tmp_path))
        out = lines_of(refused)
        assert refused.returncode == 2 and out[-1].startswith("a closed run folder"), out
        assert not any("Case9_A" in line for line in out)


# ----------------------------------------------------------------------------- (j) the workbook form


CONVERTER = r'''"""A stand-in for python -m sketch2sim.optim.case_sheet case-to-json: it writes the files of a
conversion and its record into --out, as the plan file's key "convert" says, or prints the plan's
lines and ends with the plan's exit code, or (with the key "wait", the file that it writes when it
waits) waits for a Ctrl+C of its console and then, after the key "hold" (seconds), ends with exit 130,
as the package does."""
import hashlib
import json
import os
import sys
import time

args = sys.argv[1:]
print("stand-in converter argv", json.dumps(args))
print("stand-in converter cwd", os.getcwd())
for name in ("PYTHONPATH", "PYTHONIOENCODING", "PYTHONUNBUFFERED"):
    print("stand-in converter", name, os.environ.get(name))
sys.stdout.flush()
with open("stand_in.json", encoding="utf-8") as handle:
    plan = json.load(handle).get("convert", {})
if plan.get("wait"):
    # a real Ctrl+C of the console comes while the converter waits, before it has written anything; then the
    # converter holds for the plan's "hold" (seconds) before its exit 130
    try:
        with open(plan["wait"], "w", encoding="utf-8") as handle:
            handle.write(str(os.getpid()))
        time.sleep(90)
    except KeyboardInterrupt:
        print("stand-in converter interrupted", flush=True)
        time.sleep(plan.get("hold", 0))
        sys.exit(130)
    print("stand-in converter: no Ctrl+C came", flush=True)
    sys.exit(9)
if plan.get("exit"):
    for line in plan.get("lines", []):
        print(json.dumps(line))
    sys.exit(plan["exit"])


def value(flag):
    return args[args.index(flag) + 1]


def sha256(path):
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


out = value("--out")
os.makedirs(out)
names = ["answers.json"] + (["reactions.json"] if plan.get("reactions") else [])
book = value("--case-workbook")
record = {"format": "s2s-sheet-conversion-1", "command": "case-to-json",
          "workbook": {"file": os.path.basename(book), "sha256": sha256(book)}}
if "--source-workbook" in args:
    names = ["source.json"] + names + ["drawing.json"]
    record["source_workbook"] = {"file": os.path.basename(value("--source-workbook")),
                                 "sha256": sha256(value("--source-workbook"))}
for name in names:
    with open(os.path.join(out, name), "w", encoding="utf-8") as handle:
        handle.write("{}\n")
record["outputs"] = [{"file": name, "sha256": sha256(os.path.join(out, name))} for name in names]
with open(os.path.join(out, "sheet_conversion.json"), "w", encoding="utf-8") as handle:
    json.dump(record, handle)
print("stand-in converter wrote", " ".join(names))
'''

BOOK = f"case_{CASE}.xlsx"
SOURCE_BOOK = f"source_{CASE}.xlsx"
MIXES = "mixes the two forms: {} (give the workbooks or the JSON files, not both)"
# the one line of -PrintOnly on --reactions, without and with -SearchOnly (amendment 227, 227.3 item 5 (b))
SHEETS_NOTE = ("lines 1 and 2 also take --reactions {0}\\reactions.json when the conversion writes that file;"
               " the converter runs first, and line 1 only after its exit 0")
SEARCH_ONLY_NOTE = ("with -SearchOnly the converter does not run: line 2 takes the files of {0}, which must stand"
                    " with its record sheet_conversion.json, and also --reactions {0}\\reactions.json where that"
                    " file stands")
LAST_PRINT_ONLY = ("each line runs in the root with this Python, PYTHONPATH set to the root for the command alone;"
                   " -PrintOnly started nothing")
FLAGS = " --agents on --live-llm --cards basis,reviewer --free-rounds on"
NETS = " --solve-budget 220 --morris-r 4 --backbone-evals 24 --seed 1 --search-nets test"


def put_books(root: Path, books: str) -> None:
    """The made-up case folder in the workbook form (amendment 226, 226.5 item 3; amendment 227,
    227.3 item 4): ``case_Case9.xlsx`` in place of ``answers.json``, and with ``both`` also
    ``source_Case9.xlsx`` in place of ``source.json`` and ``drawing.json``; the stand-in converter
    as the package ``sketch2sim.optim.case_sheet`` of the made-up clone; and git ignores
    ``__pycache__``, as the clone does."""
    assert books in ("case", "both"), books
    folder = root / "case_studies" / CASE
    (folder / "answers.json").unlink()
    (folder / BOOK).write_bytes(b"made-up case workbook\n")
    if books == "both":
        for name in ("source.json", "drawing.json"):
            (folder / name).unlink()
        (folder / SOURCE_BOOK).write_bytes(b"made-up source workbook\n")
    package = root / "sketch2sim" / "optim" / "case_sheet"
    package.mkdir(parents=True)
    for init in (root / "sketch2sim", root / "sketch2sim" / "optim", package):
        (init / "__init__.py").write_bytes(b"")
    (package / "__main__.py").write_text(CONVERTER, encoding="utf-8", newline="\n")
    with open(root / ".gitignore", "a", encoding="ascii", newline="\n") as handle:
        handle.write("__pycache__/\n")


def sha256_of(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def workbook_lines(books: str, run: str, machine: str) -> list[str]:
    """The converter's line and the two lines that -PrintOnly prints in the workbook form, without
    ``--reactions`` (amendment 227, 227.3 items 3 and 5)."""
    sheets = rf"runs\{run}.sheets"
    convert = (r"-m sketch2sim.optim.case_sheet case-to-json"
               rf" --case-workbook case_studies\{CASE}\{BOOK} --out {sheets}")
    if books == "both":
        source = sheets + r"\source.json"
        convert += (rf" --source-workbook case_studies\{CASE}\{SOURCE_BOOK}"
                    rf" --image case_studies\{CASE}\downloads\{CASE}.png")
    else:
        source = rf"case_studies\{CASE}\source.json"
        convert += f" --source-sheet {source}"
    head = (rf"tools\sprint\run_case.py --kind development --case {CASE}"
            rf" --image case_studies\{CASE}\downloads\{CASE}.png --workbook case_studies\{CASE}\setting_{CASE}.xlsx"
            rf" --answers {sheets}\answers.json --source-sheet {source}"
            rf" --run-folder runs\{run} --marker logs\notes_{machine}\HYSYS_IN_USE_CS-{machine}.md")
    return [f"converter: {convert}", f"line 1: {head} --deadline-min 460{FLAGS} --stop-after dry_run{NETS}",
            f"line 2: {head} --deadline-min 1800{FLAGS} --search-only{NETS}"]


@pytest.mark.parametrize("books", ["both", "case"], ids=["source_workbook", "source_json"])
def test_print_only_in_the_workbook_form_prints_the_converter_line_and_the_two_lines(tmp_path: Path,
                                                                                    books: str) -> None:
    root = make_tree(tmp_path, books=books)
    before = snapshot(root)
    result = run_script(root, ["-Case", CASE, "-Machine", "B", "-Attempt", "2", "-Py", sys.executable, "-PrintOnly"])
    assert result.returncode == 0, result.stdout + result.stderr
    out = lines_of(result)
    assert out[0].startswith("facts: ") and out[1].startswith("root: ")
    # the converter's line under its own name before line 1, the two lines without --reactions, and one line
    # on that flag (amendment 227, 227.3 item 5 (b))
    assert out[2:] == workbook_lines(books, "Case9_B2_xl", "B") + [
        SHEETS_NOTE.format(r"runs\Case9_B2_xl.sheets"),
        "line 2 runs only after line 1 has ended with exit 0",
        LAST_PRINT_ONLY,
    ]
    assert snapshot(root) == before


@pytest.mark.parametrize("books", ["both", "case"], ids=["source_workbook", "source_json"])
def test_print_only_in_the_workbook_form_with_search_only(tmp_path: Path, books: str) -> None:
    root = make_tree(tmp_path, books=books)
    result = run_script(root, ["-Case", CASE, "-Py", sys.executable, "-SearchOnly", "-PrintOnly"])
    assert result.returncode == 0, result.stdout + result.stderr
    assert lines_of(result)[2:] == workbook_lines(books, "Case9_local1_xl", "local") + [
        SEARCH_ONLY_NOTE.format(r"runs\Case9_local1_xl.sheets"),
        "with -SearchOnly line 2 alone runs, into the run folder that line 1 made",
        LAST_PRINT_ONLY,
    ]
    assert not (root / "runs").exists() and not (root / "logs").exists()


def test_a_run_name_given_in_the_workbook_form_takes_no_suffix(tmp_path: Path) -> None:
    # _xl is added to the default name alone
    root = make_tree(tmp_path, books="both")
    result = run_script(root, ["-Case", CASE, "-RunName", "Mine_1", "-Py", sys.executable, "-PrintOnly"])
    assert result.returncode == 0, result.stdout + result.stderr
    assert lines_of(result)[2:5] == workbook_lines("both", "Mine_1", "local")


def test_the_case_folders_are_those_of_the_scripts_own_folder(tmp_path: Path) -> None:
    root = make_tree(tmp_path)
    copy = root / "case_studies_excel"
    shutil.copytree(root / "case_studies" / CASE, copy / CASE)
    shutil.copyfile(RUN_SCRIPT, copy / RUN_SCRIPT.name)
    args = ["-Case", CASE, "-Machine", "B", "-Py", sys.executable, "-PrintOnly"]
    here = run_script(root, args)
    # the copy reads its own folder alone: the case folder of case_studies goes
    shutil.rmtree(root / "case_studies" / CASE)
    there = run_ps(copy / RUN_SCRIPT.name, args, cwd=root, env=child_env(tmp_path))
    assert here.returncode == 0 and there.returncode == 0, there.stdout + there.stderr
    lines = [line for line in lines_of(there) if not line.startswith("facts: ")]
    assert lines == [line.replace("case_studies\\", "case_studies_excel\\") for line in lines_of(here)
                     if not line.startswith("facts: ")]
    assert any(r"--answers case_studies_excel\Case9\answers.json" in line for line in lines)
    # its refusals name its own folder
    missing = run_ps(copy / RUN_SCRIPT.name, ["-Case", "Case8", "-PrintOnly"], cwd=root, env=child_env(tmp_path))
    assert missing.returncode == 2 and lines_of(missing) == ["refused: no case folder case_studies_excel\\Case8"]
    (copy / CASE / "source.json").unlink()
    lacking = run_ps(copy / RUN_SCRIPT.name, ["-Case", CASE, "-PrintOnly"], cwd=root, env=child_env(tmp_path))
    assert lacking.returncode == 2
    assert lines_of(lacking) == ["refused: the case folder case_studies_excel\\Case9 lacks source.json"]


def test_a_check_run_from_the_copy_names_the_copy_in_the_line_of_the_search(tmp_path: Path) -> None:
    # the copy, committed (the clone must be clean), runs line 1 from its own case folder, and the line that
    # it gives for the search starts the copy (amendment 226, 226.5 item 8)
    root = make_tree(tmp_path, plan={"1": {"level": "LA"}, "2": {}})
    copy = root / "case_studies_excel"
    shutil.copytree(root / "case_studies" / CASE, copy / CASE)
    shutil.copyfile(RUN_SCRIPT, copy / RUN_SCRIPT.name)
    git(root, "add", "case_studies_excel")
    git(root, "commit", "-q", "-m", "the copy")
    result = run_ps(copy / RUN_SCRIPT.name, ["-Case", CASE, "-Py", sys.executable, "-StopAfter", "dry_run"],
                    cwd=root, env=child_env(tmp_path))
    out = lines_of(result)
    assert result.returncode == 0, "\n".join(out) + result.stderr
    assert out[-4:] == ["the search can follow:",
                        "    powershell -NoProfile -ExecutionPolicy Bypass -File case_studies_excel\\run_case_study.ps1"
                        f" -Case Case9 -Machine local -RunName Case9_local1 -SearchOnly -Py '{sys.executable}'",
                        "level: LA", "run Case9_local1: build exit 0; search not run"]
    argv = [row for row in console_text(root, "Case9_local1.console.txt").splitlines()
            if row.startswith("stand-in argv ")]
    assert len(argv) == 1
    taken = json.loads(argv[0][len("stand-in argv "):])
    assert taken[taken.index("--answers") + 1] == r"case_studies_excel\Case9\answers.json"


def test_a_file_that_excel_writes_beside_an_open_workbook_does_not_count(tmp_path: Path) -> None:
    root = make_tree(tmp_path)
    args = ["-Case", CASE, "-Py", sys.executable, "-PrintOnly"]
    plain = [line for line in lines_of(run_script(root, args)) if not line.startswith("facts: ")]
    for name in (f"~${BOOK}", f"~${SOURCE_BOOK}"):
        (root / "case_studies" / CASE / name).write_bytes(b"made-up\n")
    result = run_script(root, args)
    assert result.returncode == 0, result.stdout + result.stderr
    assert [line for line in lines_of(result) if not line.startswith("facts: ")] == plain
    # beside the case workbook too: the source stays JSON beside the file of an open source workbook, and no mix
    books = make_tree(tmp_path / "books", books="case")
    for name in (f"~${BOOK}", f"~${SOURCE_BOOK}"):
        (books / "case_studies" / CASE / name).write_bytes(b"made-up\n")
    result = run_script(books, args)
    assert result.returncode == 0, result.stdout + result.stderr
    converter = [line for line in lines_of(result) if line.startswith("converter: ")]
    assert len(converter) == 1, converter
    assert converter[0].endswith(r" --source-sheet case_studies\Case9\source.json"), converter


@pytest.mark.parametrize(
    "books, add, drop, words",
    [
        ("case", ["answers.json"], [], MIXES.format(f"{BOOK}, answers.json")),
        ("case", ["reactions.json"], [], MIXES.format(f"{BOOK}, reactions.json")),
        ("case", ["answers.json", "reactions.json"], [], MIXES.format(f"{BOOK}, answers.json, reactions.json")),
        ("both", ["source.json"], [], MIXES.format(f"{SOURCE_BOOK}, source.json")),
        ("both", ["drawing.json"], [], MIXES.format(f"{SOURCE_BOOK}, drawing.json")),
        ("both", ["source.json", "drawing.json"], [], MIXES.format(f"{SOURCE_BOOK}, source.json, drawing.json")),
        # where both apply, the first (amendment 228, 228.3 item 8): the JSON files beside the case
        # workbook, and the source's files are not named
        ("both", ["answers.json", "source.json", "drawing.json"], [], MIXES.format(f"{BOOK}, answers.json")),
        ("both", [], [BOOK], f"holds {SOURCE_BOOK} without {BOOK}: give both workbooks, or the JSON files alone"),
        ("case", [], ["source.json", "drawing.json"],
         f"lacks its source: {SOURCE_BOOK}, or source.json with drawing.json"),
        ("case", [], ["source.json"], "lacks source.json"),
        ("case", [], ["drawing.json"], "lacks drawing.json"),
        ("both", [], ["setting_Case9.xlsx"], "lacks setting_Case9.xlsx"),
        ("both", [], ["downloads\\Case9.png"], "lacks downloads\\Case9.png"),
    ],
    ids=["case_answers", "case_reactions", "case_both_json", "source_source", "source_drawing", "source_both_json",
         "first_of_two", "source_book_alone", "no_source", "no_source_json", "no_drawing", "no_setting", "no_image"],
)
def test_refused_for_a_case_folder_out_of_both_forms(tmp_path: Path, books: str, add: list[str], drop: list[str],
                                                     words: str) -> None:
    root = make_tree(tmp_path, books=books)
    folder = root / "case_studies" / CASE
    for name in add:
        (folder / name).write_bytes(b"made-up\n")
    for name in drop:
        (folder / name).unlink()
    before = snapshot(root)
    assert_refused(run_script(root, ["-Case", CASE, "-Py", sys.executable]), root, before,
                   f"refused: the case folder case_studies\\{CASE} {words}")


def test_print_only_refuses_a_case_folder_that_mixes_the_two_forms(tmp_path: Path) -> None:
    root = make_tree(tmp_path, books="both")
    (root / "case_studies" / CASE / "answers.json").write_bytes(b"made-up\n")
    result = run_script(root, ["-Case", CASE, "-PrintOnly"])
    assert result.returncode == 2
    mix = MIXES.format(f"{BOOK}, answers.json")
    assert lines_of(result) == [f"refused: the case folder case_studies\\{CASE} {mix}"]
    assert not (root / "runs").exists() and not (root / "logs").exists()


@pytest.mark.parametrize("taken", ["runs\\Case9_local1_xl.sheets", "runs\\Case9_local1_xl.sheets.console.txt"])
def test_refused_when_the_folder_of_the_conversion_or_its_console_file_stands(tmp_path: Path, taken: str) -> None:
    root = make_tree(tmp_path, books="both")
    path = root / taken
    path.parent.mkdir(parents=True, exist_ok=True)
    if taken.endswith(".txt"):
        path.write_bytes(b"")
    else:
        path.mkdir()
    before = snapshot(root)
    assert_refused(run_script(root, ["-Case", CASE, "-Py", sys.executable]), root, before,
                   f"refused: {taken} stands already: a run name takes one line 1 and one line 2")


@pytest.mark.parametrize("folder", [True, False], ids=["no_record", "no_folder"])
def test_refused_with_search_only_in_the_workbook_form_without_the_conversion_record(tmp_path: Path,
                                                                                    folder: bool) -> None:
    # the folder of the conversion without its record, or no such folder (amendment 228, 228.3 item 6)
    root = make_tree(tmp_path, books="both")
    (root / "runs" / "Case9_local1_xl").mkdir(parents=True)
    if folder:
        (root / "runs" / "Case9_local1_xl.sheets").mkdir()
    before = snapshot(root)
    assert_refused(run_script(root, ["-Case", CASE, "-Py", sys.executable, "-SearchOnly"]), root, before,
                   r"refused: with -SearchOnly the folder runs\Case9_local1_xl.sheets"
                   " and its record sheet_conversion.json must stand")


@pytest.mark.parametrize("which", ["git_status", "marker", "argument"])
def test_the_refusals_before_a_start_come_before_the_conversion(tmp_path: Path, which: str) -> None:
    # in the workbook form too: the refusal is one line, the converter does not start, and nothing is written
    root = make_tree(tmp_path, books="both")
    py = sys.executable
    if which == "git_status":
        (root / "made_up.txt").write_bytes(b"made-up\n")
        words = ("refused: git status --porcelain shows 1 line(s) beside the protected file,"
                 " the first: ?? made_up.txt (start from a clean clone)")
    elif which == "marker":
        marker = root / "logs" / "notes_Z" / "HYSYS_IN_USE_CS-Z.md"
        marker.parent.mkdir(parents=True)
        marker.write_bytes(b"made-up\n")
        words = r"refused: a HYSYS marker stands: logs\notes_Z\HYSYS_IN_USE_CS-Z.md (a run is going in this clone"
    else:
        odd = tmp_path / "made%up" / "python.exe"
        odd.parent.mkdir()
        odd.write_bytes(b"")
        py = str(odd)
        words = "refused: an argument holds a double quote or a percent sign or ends with a backslash: " + py
    before = snapshot(root)
    assert_refused(run_script(root, ["-Case", CASE, "-Py", py]), root, before, words)
    assert not (root / "runs").exists()


@pytest.mark.parametrize("books, reactions", [("both", True), ("case", False)], ids=["source_workbook", "source_json"])
def test_a_whole_run_in_the_workbook_form_converts_before_line_1(tmp_path: Path, books: str, reactions: bool) -> None:
    root = make_tree(tmp_path, books=books, plan={"1": {}, "2": {}, "convert": {"reactions": reactions}})
    result, out = run_lines(root, ["-Case", CASE, "-Machine", "B", "-Py", sys.executable])
    assert result.returncode == 0, "\n".join(out) + result.stderr
    # the converter's start and end in the form of the stage lines, then line 1 and line 2 as in the JSON form
    assert out[0] == "[sheets] Converting the workbooks into the JSON files..."
    assert re.fullmatch(re.escape("[sheets] done: exit 0 in ") + r"\dm\d\ds", out[1]), out[1]
    assert out[2] == "line 1: the build (stages 1 to 8, checks to dry_run)"
    assert_in_order(out, chain_lines() + ["line 2: the search (stages 1 to 8 were line 1)",
                                          f"[9/10 search] {WORDS['search']}...", "[10/10 audit] done: exit 0"])
    assert out[-1] == "run Case9_B1_xl: build exit 0; search exit 0"
    # the chain got the lines that -PrintOnly prints, and --reactions last only where the converter wrote that file
    printed = lines_of(run_script(root, ["-Case", CASE, "-Machine", "B", "-Py", sys.executable, "-PrintOnly"]))
    more = ["--reactions", r"runs\Case9_B1_xl.sheets\reactions.json"] if reactions else []
    for name, number in (("Case9_B1_xl.console.txt", "1"), ("Case9_B1_xl.search.console.txt", "2")):
        argv = [row for row in console_text(root, name).splitlines() if row.startswith("stand-in argv ")]
        given = [row for row in printed if row.startswith(f"line {number}: ")]
        assert len(argv) == 1 and len(given) == 1
        assert json.loads(argv[0][len("stand-in argv "):]) == given[0][len(f"line {number}: "):].split(" ") + more
    # the converter's console file: its first line, all that it printed, its last line
    convert = next(row for row in printed if row.startswith("converter: "))[len("converter: "):]
    text = console_text(root, "Case9_B1_xl.sheets.console.txt")
    rows = [row for row in text.splitlines() if row.strip()]
    assert rows[0].startswith("start ") and rows[0].endswith(" ; args: " + convert)
    argv = [row for row in rows if row.startswith("stand-in converter argv ")]
    assert len(argv) == 1 and json.loads(argv[0][len("stand-in converter argv "):]) == convert.split(" ")[2:]
    assert f"stand-in converter cwd {root}" in text and f"stand-in converter PYTHONPATH {root}" in text
    assert "stand-in converter PYTHONIOENCODING utf-8" in text and "stand-in converter PYTHONUNBUFFERED 1" in text
    assert re.fullmatch(r"end \d{4}-\d\d-\d\d \d\d:\d\d:\d\d UTC ; exit 0", rows[-1])
    wrote = ["answers.json", "sheet_conversion.json"] + (["reactions.json"] if reactions else [])
    wrote += ["drawing.json", "source.json"] if books == "both" else []
    assert sorted(path.name for path in (root / "runs" / "Case9_B1_xl.sheets").iterdir()) == sorted(wrote)
    # show_runs.ps1 shows the run as any other; the folder of the conversion is no run folder
    shown = run_ps(root / "case_studies" / SHOW_SCRIPT.name, [], cwd=root, env=child_env(tmp_path))
    assert shown.returncode == 0, shown.stdout + shown.stderr
    listed = [line for line in lines_of(shown) if line.startswith("Case9_")]
    assert listed == ["Case9_B1_xl ; case Case9 ; search ; ended"]


def test_a_conversion_that_fails_starts_no_line(tmp_path: Path) -> None:
    problems = [{"code": "empty", "sheet": "case", "cell": "B2"}, {"code": "not_text", "sheet": "values", "cell": "C3"}]
    root = make_tree(tmp_path, books="both", plan={"1": {}, "2": {}, "convert": {"exit": 3, "lines": problems}})
    result, out = run_lines(root, ["-Case", CASE, "-Py", sys.executable])
    assert result.returncode == 2, "\n".join(out) + result.stderr
    assert out[0] == "[sheets] Converting the workbooks into the JSON files..."
    assert re.fullmatch(re.escape("[sheets] FAILED: exit 3 in ") + r"\dm\d\ds", out[1]), out[1]
    # the converter's lines, as it printed them, then the run's last line
    assert [row for row in out if row.startswith("{")] == [json.dumps(problem) for problem in problems]
    assert out[-1] == (r"run Case9_local1_xl: converter exit 3; no line started"
                       r" (see the console file runs\Case9_local1_xl.sheets.console.txt)")
    assert not any(row.startswith(("line 1", "line 2", "[1/10")) for row in out)
    for name in ("Case9_local1_xl", "Case9_local1_xl.console.txt", "Case9_local1_xl.sheets"):
        assert not (root / "runs" / name).exists()
    assert console_text(root, "Case9_local1_xl.sheets.console.txt").rstrip().endswith("; exit 3")
    # the same run name again: its console file stands, so the script refuses, as after a refused line
    before = snapshot(root)
    assert_refused(run_script(root, ["-Case", CASE, "-Py", sys.executable]), root, before,
                   r"refused: runs\Case9_local1_xl.sheets.console.txt stands already")


def test_one_real_ctrl_c_in_the_conversion_starts_no_line(tmp_path: Path) -> None:
    # as the test of one real Ctrl+C in the chain: the script runs in a console of its own (made without a
    # window), and one Ctrl+C goes to every process of that console while the stand-in converter waits. The
    # converter ends with exit 130, as the package does, after a hold of 2 s, so that the stop of the script is
    # set before the script's wait for the converter ends. PowerShell raises that stop neither inside the one
    # call $child.WaitForExit() nor before $stopped = $false, and holds it back while the finally runs: the
    # script takes the exit 130 as its own stop, writes the console file's last line and the window's end line
    # with the converter's lines, says that it stopped while the converter ran, starts no line and ends with
    # exit 2 (amendment 234, 234.4 item 6 (c))
    ready = tmp_path / "convert_ready.txt"
    root = make_tree(tmp_path, books="both", plan={"1": {}, "2": {}, "convert": {"wait": str(ready), "hold": 2.0}})
    spec = {
        "command": [POWERSHELL, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File",
                    str(root / "case_studies" / RUN_SCRIPT.name), "-Case", CASE, "-Py", sys.executable],
        "cwd": str(root), "env": child_env(tmp_path), "ready": str(ready),
        "window": str(tmp_path / "window.txt"), "result": str(tmp_path / "result.json"),
    }
    (tmp_path / "driver.py").write_text(DRIVER, encoding="utf-8")
    (tmp_path / "spec.json").write_text(json.dumps(spec), encoding="utf-8")
    subprocess.run([sys.executable, str(tmp_path / "driver.py"), str(tmp_path / "spec.json")], cwd=tmp_path,
                   creationflags=subprocess.CREATE_NO_WINDOW, timeout=300)
    for _ in range(300):
        if (tmp_path / "result.json").exists():
            break
        time.sleep(0.1)
    seen = json.loads((tmp_path / "result.json").read_text(encoding="utf-8"))
    if seen.get("abort"):
        pytest.skip(seen["abort"])
    window = (tmp_path / "window.txt").read_bytes().decode("utf-8", "replace")
    out = [line.rstrip() for line in window.splitlines() if line.strip()]
    assert seen.get("ready") and seen.get("sent") and not seen.get("killed"), (seen, out)
    assert seen["exit"] == 2, (seen, out)
    last = (r"run Case9_local1_xl: this script stopped while the converter ran; converter exit 130; no line started"
            r" (see the console file runs\Case9_local1_xl.sheets.console.txt)")
    assert_in_order(out, ["[sheets] Converting the workbooks into the JSON files...",
                          re.compile(re.escape("[sheets] FAILED: exit 130 in ") + r"\dm\d\ds"),
                          "stand-in converter argv ", "stand-in converter interrupted", last])
    assert out[-1] == last, out
    # the window's end line came after the converter's end: the Ctrl+C after 1 s, then the hold of 2 s
    span = re.fullmatch(r"\[sheets\] FAILED: exit 130 in (\d+)m(\d\d)s",
                        next(row for row in out if row.startswith("[sheets] FAILED: ")))
    assert span and int(span[1]) * 60 + int(span[2]) >= 3, out
    assert not any(row.startswith(("line 1", "line 2", "[1/10")) for row in out)
    for name in ("Case9_local1_xl", "Case9_local1_xl.console.txt", "Case9_local1_xl.sheets"):
        assert not (root / "runs" / name).exists()
    rows = console_text(root, "Case9_local1_xl.sheets.console.txt").rstrip().splitlines()
    assert "stand-in converter interrupted" in rows
    assert re.fullmatch(r"end \d{4}-\d\d-\d\d \d\d:\d\d:\d\d UTC ; exit 130", rows[-1]), rows


@pytest.mark.parametrize("books, reactions", [("both", True), ("case", False)], ids=["source_workbook", "source_json"])
def test_search_only_in_the_workbook_form_takes_the_files_of_the_conversion(tmp_path: Path, books: str,
                                                                            reactions: bool) -> None:
    # the folder of the conversion holds the files that its form yields, with the record of the workbooks
    root = make_tree(tmp_path, books=books)
    folder = root / "case_studies" / CASE
    sheets = root / "runs" / "Case9_local1_xl.sheets"
    sheets.mkdir(parents=True)
    names = ["answers.json"] + (["reactions.json"] if reactions else [])
    record = {"workbook": {"file": BOOK, "sha256": sha256_of(folder / BOOK)}}
    if books == "both":
        names += ["source.json", "drawing.json"]
        record["source_workbook"] = {"file": SOURCE_BOOK, "sha256": sha256_of(folder / SOURCE_BOOK)}
    for name in names:
        (sheets / name).write_bytes(b"{}\n")
    (sheets / "sheet_conversion.json").write_text(json.dumps(record), encoding="utf-8")
    (root / "runs" / "Case9_local1_xl").mkdir()
    args = ["-Case", CASE, "-Py", sys.executable, "-SearchOnly"]
    result, out = run_lines(root, args)
    assert result.returncode == 0, "\n".join(out) + result.stderr
    # nothing is converted, and no workbook has changed since the record: no note
    assert out[0] == "line 2: the search (stages 1 to 8 were line 1)"
    assert not any(line.startswith(("note: ", "[sheets]")) for line in out)
    assert out[-1] == "run Case9_local1_xl: build not run (-SearchOnly); search exit 0"
    assert not (root / "runs" / "Case9_local1_xl.sheets.console.txt").exists()
    # line 2 as -PrintOnly -SearchOnly prints it, with --reactions last where the folder holds that file
    printed = [line for line in lines_of(run_script(root, [*args, "-PrintOnly"])) if line.startswith("line 2: ")]
    more = ["--reactions", r"runs\Case9_local1_xl.sheets\reactions.json"] if reactions else []
    argv = [row for row in console_text(root, "Case9_local1_xl.search.console.txt").splitlines()
            if row.startswith("stand-in argv ")]
    assert len(argv) == 1 and len(printed) == 1
    assert json.loads(argv[0][len("stand-in argv "):]) == printed[0][len("line 2: "):].split(" ") + more
    # every workbook changed since the conversion (and committed: the clone must be clean): one note line
    # that names them, and line 2 still takes the files of the conversion
    changed = [BOOK] + ([SOURCE_BOOK] if books == "both" else [])
    for name in changed:
        (folder / name).write_bytes(b"made-up workbook, changed\n")
    git(root, "commit", "-q", "-am", "the workbooks changed")
    again, out = run_lines(root, args)
    assert again.returncode == 0, "\n".join(out) + again.stderr
    assert out[0] == (rf"note: {', '.join(changed)} changed since runs\Case9_local1_xl.sheets was written;"
                      " line 2 takes the files of that folder, as line 1 did")
    assert out[1] == "line 2: the search (stages 1 to 8 were line 1)"
    assert not (root / "runs" / "Case9_local1_xl.sheets.console.txt").exists()


# ----------------------------------------------------------------------------- the results page

# The one step after line 2 (amendment 235, 235.3 items 7 and 9 (d)): a stand-in for the command
# python -m sketch2sim.optim.results_page as the package of the made-up clone, made as the stand-in
# converter is. It notes each of its starts in the file page_calls.txt of the folder runs.
PAGE = r'''"""A stand-in for python -m sketch2sim.optim.results_page: it notes its start in the file
page_calls.txt of the folder runs, prints what it got, and ends as the plan file's key "page" says:
it writes the page beside the run folder unless "write" is false, prints the page's path at exit 0,
and ends with "exit" (0 by default); with "wait" (the file that it writes when it waits) it waits for
a Ctrl+C of its console and then, after "hold" (seconds), ends with exit 130, as the package does."""
import json
import os
import sys
import time

args = sys.argv[1:]
with open(os.path.join("runs", "page_calls.txt"), "a", encoding="utf-8") as handle:
    handle.write(json.dumps(args) + "\n")
print("stand-in page argv", json.dumps(args))
print("stand-in page cwd", os.getcwd())
for name in ("PYTHONPATH", "PYTHONIOENCODING", "PYTHONUNBUFFERED"):
    print("stand-in page", name, os.environ.get(name))
sys.stdout.flush()
print("stand-in page error output", file=sys.stderr, flush=True)
with open("stand_in.json", encoding="utf-8") as handle:
    plan = json.load(handle).get("page", {})
if plan.get("wait"):
    try:
        with open(plan["wait"], "w", encoding="utf-8") as handle:
            handle.write(str(os.getpid()))
        time.sleep(90)
    except KeyboardInterrupt:
        print("stand-in page interrupted", flush=True)
        time.sleep(plan.get("hold", 0))
        sys.exit(130)
    print("stand-in page: no Ctrl+C came", flush=True)
    sys.exit(9)
page = args[args.index("--run") + 1] + ".results.html"
if plan.get("write", True):
    with open(page, "w", encoding="utf-8") as handle:
        handle.write("<!DOCTYPE html><title>made-up page</title>\n")
code = plan.get("exit", 0)
if code == 0:
    print(page)
sys.exit(code)
'''
# a package that Python cannot import: python -m ends with exit 1 before the stand-in runs
CANNOT_START = 'raise ImportError("made-up: this package cannot be imported")\n'


def put_page(root: Path, *, init: str = "") -> None:
    """The stand-in as the package ``sketch2sim.optim.results_page`` of the made-up clone, with an
    ``__init__.py`` at each level (``init`` as its own), written before the commit of ``make_tree``
    (amendment 236, 236.3 item 8 (a)); git ignores ``__pycache__``, as the clone does."""
    package = root / "sketch2sim" / "optim" / "results_page"
    package.mkdir(parents=True)
    for folder in (root / "sketch2sim", root / "sketch2sim" / "optim"):
        if not (folder / "__init__.py").exists():
            (folder / "__init__.py").write_bytes(b"")
    (package / "__init__.py").write_text(init, encoding="utf-8", newline="\n")
    (package / "__main__.py").write_text(PAGE, encoding="utf-8", newline="\n")
    ignore = root / ".gitignore"
    if "__pycache__/" not in ignore.read_text(encoding="ascii").splitlines():
        with open(ignore, "a", encoding="ascii", newline="\n") as handle:
            handle.write("__pycache__/\n")


def closing(run: str) -> list[str]:
    """The last three lines of a whole run whose line 1 wrote the level LA and line 2 the level LB, as
    the script prints them without the step."""
    return ["level: LB", "line 1 level: LA", f"run {run}: build exit 0; search exit 0"]


def page_rows(root: Path, run: str, code: int) -> list[str]:
    """The step's console file, UTF-8 without a byte order mark: its first line with the facts and the
    arguments, all that the command printed, and its last line with the command's exit code."""
    rows = [row for row in console_text(root, f"{run}.results.console.txt").splitlines() if row.strip()]
    assert rows[0].startswith("start ") and rows[0].endswith(
        rf" ; args: -m sketch2sim.optim.results_page --run runs\{run}"), rows
    assert ".env at the root: no" in rows[0] and "OPENAI_API_KEY in the window: yes" in rows[0], rows
    assert re.fullmatch(rf"end \d{{4}}-\d\d-\d\d \d\d:\d\d:\d\d UTC ; exit {code}", rows[-1]), rows
    return rows


def page_calls(root: Path) -> list[list[str]]:
    """The arguments of each start of the stand-in, in order."""
    calls = root / "runs" / "page_calls.txt"
    if not calls.exists():
        return []
    return [json.loads(row) for row in calls.read_text(encoding="utf-8").splitlines()]


AUDIT_DONE = re.compile(re.escape("[10/10 audit] done: exit 0 in ") + r"0m0\ds")


def test_a_whole_run_writes_the_results_page_and_one_line_above_the_closing_lines(tmp_path: Path) -> None:
    root = make_tree(tmp_path, plan={"1": {"level": "LA"}, "2": {"level": "LB"}}, page="")
    result, out = run_lines(root, ["-Case", CASE, "-Machine", "B", "-Py", sys.executable])
    assert result.returncode == 0, "\n".join(out) + result.stderr
    # the one new line, once: after the audit of line 2 and above the closing lines, which stay as they are
    line = r"results page: runs\Case9_B1.results.html"
    assert out.count(line) == 1, out
    assert_in_order(out, ["line 2: the search (stages 1 to 8 were line 1)", AUDIT_DONE, line])
    assert out[-4:] == [line] + closing("Case9_B1")
    # the command got the run folder, once, and ran in the root with PYTHONPATH set to the root for it alone
    assert page_calls(root) == [["--run", r"runs\Case9_B1"]]
    rows = page_rows(root, "Case9_B1", 0)
    assert f"stand-in page cwd {root}" in rows and f"stand-in page PYTHONPATH {root}" in rows
    assert "stand-in page PYTHONIOENCODING utf-8" in rows and "stand-in page PYTHONUNBUFFERED 1" in rows
    assert "stand-in page error output" in rows and r"runs\Case9_B1.results.html" in rows
    assert (root / "runs" / "Case9_B1.results.html").read_text(encoding="utf-8").startswith("<!DOCTYPE html>")


@pytest.mark.parametrize(("page", "init", "code"), [
    ({"exit": 3, "write": False}, "", 3),
    ({"exit": 5}, "", 5),
    ({"write": False}, "", 0),
    ({}, CANNOT_START, 1),
], ids=["exit_3", "exit_5_beside_a_page", "exit_0_without_a_page", "a_module_that_cannot_start"])
def test_a_results_page_step_that_writes_no_page_prints_no_line_and_keeps_the_closing_lines(
        tmp_path: Path, page: dict, init: str, code: int) -> None:
    # exit 3 (no page for this run), exit 5 (an error of the builder; here a page stands all the same), exit 0
    # with no page, and a package that Python cannot import: no window line, the console file holds the
    # reason, and the closing lines and the exit code are those of line 2 (235.3 item 7 (d) and (e))
    root = make_tree(tmp_path, plan={"1": {"level": "LA"}, "2": {"level": "LB"}, "page": page}, page=init)
    result, out = run_lines(root, ["-Case", CASE, "-Machine", "B", "-Py", sys.executable])
    assert result.returncode == 0, "\n".join(out) + result.stderr
    assert not any(line.startswith("results page") for line in out), out
    # the step prints nothing: line 2's audit line stands right above the closing lines
    assert AUDIT_DONE.fullmatch(out[-4]) and out[-3:] == closing("Case9_B1"), out
    rows = page_rows(root, "Case9_B1", code)
    if init:
        assert page_calls(root) == [], rows
        assert any("made-up: this package cannot be imported" in row for row in rows), rows
    else:
        assert page_calls(root) == [["--run", r"runs\Case9_B1"]]


@pytest.mark.parametrize(("plan", "args", "code", "last", "page"), [
    ({"1": {}, "2": {"fail_after": "search", "exit": 7}}, [], 7,
     ["the search ended with exit 0; the command ended with exit 7 (see the audit line above);"
      " no retry in this run folder", "run Case9_local1: build exit 0; search exit 7"], ""),
    ({"1": {}, "2": {"interrupt_at": "search", "stage_code": None, "child_started": False}}, [], INTERRUPTED,
     ["run Case9_local1: build exit 0; search interrupted at search (no exit code)", HYSYS_LEFT], ""),
    ({"1": {"level": "LA"}, "2": {}}, ["-StopAfter", "basis"], 0,
     ["level: LA", "run Case9_local1: build exit 0; search not run"], ""),
    # a whole run in a clone without the package (236.3 item 3): the step does not start
    ({"1": {"level": "LA"}, "2": {"level": "LB"}}, [], 0, closing("Case9_local1"), None),
], ids=["line_2_exit_7", "line_2_interrupted", "a_check_run", "no_package"])
def test_the_results_page_step_does_not_start_without_a_line_2_that_ended_with_exit_0(
        tmp_path: Path, plan: dict, args: list[str], code: int, last: list[str], page: str | None) -> None:
    root = make_tree(tmp_path, plan=plan, page=page)
    result, out = run_lines(root, ["-Case", CASE, "-Py", sys.executable, *args])
    assert result.returncode & 0xFFFFFFFF == code, "\n".join(out) + result.stderr
    assert out[-len(last):] == last
    assert not any(line.startswith("results page") for line in out), out
    if page is None:
        assert AUDIT_DONE.fullmatch(out[-4]), out
    assert page_calls(root) == []
    for name in ("Case9_local1.results.console.txt", "Case9_local1.results.html"):
        assert not (root / "runs" / name).exists()


def test_one_real_ctrl_c_in_the_results_page_step_keeps_the_closing_lines_and_the_exit_code(tmp_path: Path) -> None:
    # as the tests of one real Ctrl+C in the chain and in the conversion: one Ctrl+C goes to every process of
    # the script's console while the stand-in waits, and the stand-in ends with exit 130 after a hold of 2 s, as
    # the package does. The step writes its console file's last line and no window line; the closing lines and
    # the exit code are those of line 2 (235.3 item 7 (e))
    ready = tmp_path / "page_ready.txt"
    plan = {"1": {"level": "LA"}, "2": {"level": "LB"}, "page": {"wait": str(ready), "hold": 2.0}}
    root = make_tree(tmp_path, plan=plan, page="")
    spec = {
        "command": [POWERSHELL, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File",
                    str(root / "case_studies" / RUN_SCRIPT.name), "-Case", CASE, "-Machine", "B",
                    "-Py", sys.executable],
        "cwd": str(root), "env": child_env(tmp_path), "ready": str(ready),
        "window": str(tmp_path / "window.txt"), "result": str(tmp_path / "result.json"),
    }
    (tmp_path / "driver.py").write_text(DRIVER, encoding="utf-8")
    (tmp_path / "spec.json").write_text(json.dumps(spec), encoding="utf-8")
    subprocess.run([sys.executable, str(tmp_path / "driver.py"), str(tmp_path / "spec.json")], cwd=tmp_path,
                   creationflags=subprocess.CREATE_NO_WINDOW, timeout=300)
    for _ in range(300):
        if (tmp_path / "result.json").exists():
            break
        time.sleep(0.1)
    seen = json.loads((tmp_path / "result.json").read_text(encoding="utf-8"))
    if seen.get("abort"):
        pytest.skip(seen["abort"])
    window = (tmp_path / "window.txt").read_bytes().decode("utf-8", "replace")
    out = [line.rstrip() for line in window.splitlines() if line.strip()]
    assert seen.get("ready") and seen.get("sent") and not seen.get("killed"), (seen, out)
    assert seen["exit"] == 0, (seen, out)
    assert out[-3:] == closing("Case9_B1"), out
    # the step prints nothing in the window: line 2's audit line stands right above the closing lines
    assert AUDIT_DONE.fullmatch(out[-4]), out
    assert not any(line.startswith("results page") for line in out), out
    assert not (root / "runs" / "Case9_B1.results.html").exists()
    assert "stand-in page interrupted" in page_rows(root, "Case9_B1", 130)


def test_a_whole_run_in_the_workbook_form_writes_the_results_page(tmp_path: Path) -> None:
    plan = {"1": {"level": "LA"}, "2": {"level": "LB"}, "convert": {}}
    root = make_tree(tmp_path, books="case", plan=plan, page="")
    result, out = run_lines(root, ["-Case", CASE, "-Machine", "B", "-Py", sys.executable])
    assert result.returncode == 0, "\n".join(out) + result.stderr
    line = r"results page: runs\Case9_B1_xl.results.html"
    assert out.count(line) == 1, out
    assert out[-4:] == [line] + closing("Case9_B1_xl")
    assert page_calls(root) == [["--run", r"runs\Case9_B1_xl"]]
    assert r"runs\Case9_B1_xl.results.html" in page_rows(root, "Case9_B1_xl", 0)
    assert (root / "runs" / "Case9_B1_xl.results.html").is_file()


@pytest.mark.parametrize("taken", ["runs\\Case9_local1.results.html", "runs\\Case9_local1.results.console.txt"])
def test_refused_where_the_results_page_or_its_console_file_stands_but_not_with_search_only(
        tmp_path: Path, taken: str) -> None:
    # amendment 236, 236.3 items 1 and 8 (d): without -SearchOnly the page of the run name and its console file
    # are taken names too; with -SearchOnly no taken name is asked
    root = make_tree(tmp_path, page="")
    (root / "runs").mkdir()
    (root / taken).write_bytes(b"made-up\n")
    before = snapshot(root)
    assert_refused(run_script(root, ["-Case", CASE, "-Py", sys.executable]), root, before,
                   f"refused: {taken} stands already: a run name takes one line 1 and one line 2")
    (root / "runs" / "Case9_local1").mkdir()
    result, out = run_lines(root, ["-Case", CASE, "-Py", sys.executable, "-SearchOnly"])
    assert result.returncode == 0, "\n".join(out) + result.stderr
    assert out[0] == "line 2: the search (stages 1 to 8 were line 1)"
    assert out[-1] == "run Case9_local1: build not run (-SearchOnly); search exit 0"


@pytest.mark.parametrize(("page", "code"), [({}, 0), ({"exit": 3, "write": False}, 3)],
                         ids=["exit_0_replaces_the_page", "exit_3_leaves_the_older_page"])
def test_search_only_writes_the_results_page_anew_only_where_its_command_ends_with_exit_0(
        tmp_path: Path, page: dict, code: int) -> None:
    # 236.3 items 1 and 6: a -SearchOnly start whose line 2 ends with exit 0 reaches the step; the page of an
    # earlier search of the run stands and refuses nothing; the command's exit 0 replaces it, any other exit
    # leaves it as it was; the step's console file is written new at each start
    root = make_tree(tmp_path, plan={"1": {"level": "LA"}, "2": {"level": "LB"}}, page="")
    first, out = run_lines(root, ["-Case", CASE, "-Py", sys.executable])
    assert first.returncode == 0, "\n".join(out) + first.stderr
    older = root / "runs" / "Case9_local1.results.html"
    older.write_bytes(b"made-up older page\n")
    set_plan(root, {"1": {}, "2": {"level": "LB"}, "page": page})
    again, out = run_lines(root, ["-Case", CASE, "-Py", sys.executable, "-SearchOnly"])
    assert again.returncode == 0, "\n".join(out) + again.stderr
    assert out[0] == "line 2: the search (stages 1 to 8 were line 1)"
    last = ["level: LB", "line 1 level: LA", "run Case9_local1: build not run (-SearchOnly); search exit 0"]
    line = r"results page: runs\Case9_local1.results.html"
    if code == 0:
        assert out[-4:] == [line] + last, out
        assert older.read_text(encoding="utf-8").startswith("<!DOCTYPE html>")
    else:
        assert AUDIT_DONE.fullmatch(out[-4]) and out[-3:] == last, out
        assert older.read_bytes() == b"made-up older page\n"
    assert page_calls(root) == [["--run", r"runs\Case9_local1"]] * 2
    rows = page_rows(root, "Case9_local1", code)
    assert [row for row in rows if row.startswith(("start ", "end "))] == [rows[0], rows[-1]], rows


def test_an_error_of_the_results_page_step_stays_out_of_the_window(tmp_path: Path) -> None:
    # 236.3 item 5: a folder at the place of the step's console file (with -SearchOnly no start refuses it): the
    # file cannot be written and the command does not start; the window shows nothing of the step, and the
    # closing lines and the exit code are those of line 2
    root = make_tree(tmp_path, plan={"1": {}, "2": {"level": "LB"}}, page="")
    (root / "runs" / "Case9_local1.results.console.txt").mkdir(parents=True)
    (root / "runs" / "Case9_local1").mkdir()
    result, out = run_lines(root, ["-Case", CASE, "-Py", sys.executable, "-SearchOnly"])
    assert result.returncode == 0, "\n".join(out) + result.stderr
    assert AUDIT_DONE.fullmatch(out[-3]), out
    assert out[-2:] == ["level: LB", "run Case9_local1: build not run (-SearchOnly); search exit 0"]
    assert not any("results" in line for line in out), out
    assert page_calls(root) == []
    assert (root / "runs" / "Case9_local1.results.console.txt").is_dir()
    assert not (root / "runs" / "Case9_local1.results.html").exists()


# ----------------------------------------------------------------------------- the words of the window

# amendment 236, 236.4: the shown name of stage 2 and the shown word of each origin of a budgeted row
FORK_SHOWN = "Sketch2Simulation Pipeline"
PHASE_SHOWN = {"base": "base", "screening": "Morris Screening", "init": "Sobol' Sequence", "backbone": "COBYQA",
               "densify": "Bayesian Optimisation"}


def test_show_runs_shows_the_word_of_each_phase(tmp_path: Path) -> None:
    # 236.4 item 8 (a): one made-up run folder for each origin that a budgeted row can carry, the newest budgeted
    # row of its ledger with that origin; the shared block is the same text in both scripts, so the search line
    # of the window shows the same words
    root = make_tree(tmp_path)
    runs = tmp_path / "some_runs"
    t = "2026-12-07T05:%02d:00.000000Z"
    for number, origin in enumerate(PHASE_SHOWN, start=1):
        folder = runs / f"Case9_P{number}"
        write_rows(folder / "run_case_log.jsonl",
                   [{"utc": t % 0, "event": "start", "pid": 999999996, "case": CASE, "search_only": True},
                    {"utc": t % 1, "event": "stage_deadline", "stage": "search"},
                    {"utc": t % 2, "event": "end", "exit": 0}])
        ledger = folder / "search" / "20261207T050000Z-0a0b0c" / "search" / "20261207T050100Z-0d0e0f"
        rows = [{"origin": "base"}] + ([] if origin == "base" else [{"origin": origin}])
        write_rows(ledger / "evaluations.jsonl", rows)
    result = run_ps(root / "case_studies" / SHOW_SCRIPT.name, ["-Runs", str(runs)], cwd=root, env=child_env(tmp_path))
    out = lines_of(result)
    assert result.returncode == 0, "\n".join(out) + result.stderr
    for number, (origin, word) in enumerate(PHASE_SHOWN.items(), start=1):
        solves = 1 if origin == "base" else 2
        search = [line for line in block_of(out, f"Case9_P{number}") if line.startswith("    search: ")]
        assert search == [f"    search: {solves} of 220 budgeted solves done, phase: {word}"], out


def test_a_check_run_to_stage_2_shows_its_new_name_and_passes_the_key(tmp_path: Path) -> None:
    # 236.4 item 8 (b): -StopAfter fork is taken as today; the window shows the stage's new name, and the chain's
    # stand-in still gets --stop-after fork
    root = make_tree(tmp_path, plan={"1": {"level": "LA"}, "2": {}})
    args = ["-Case", CASE, "-Py", sys.executable, "-StopAfter", "fork"]
    printed = lines_of(run_script(root, [*args, "-PrintOnly"]))
    assert (f"with -StopAfter line 1 alone runs and ends after stage {FORK_SHOWN}: a check run, no search"
            in printed), printed
    # the chain's command that -PrintOnly prints keeps the key (the advising session's corrections of about
    # 01:33 UTC, items 14 and 15)
    command = [line for line in printed if line.startswith("line 1: ")]
    assert len(command) == 1 and " --stop-after fork " in command[0] + " ", printed
    result, out = run_lines(root, args)
    assert result.returncode == 0, "\n".join(out) + result.stderr
    assert out[0] == f"line 1: the build (stages 1 to 2, checks to {FORK_SHOWN}), a check run"
    assert_in_order(out, [f"[2/10 {FORK_SHOWN}] {WORDS['fork']}...",
                          re.compile(re.escape(f"[2/10 {FORK_SHOWN}] done: exit 0 in ") + r"0m0\ds"),
                          "level: LA", "run Case9_local1: build exit 0; search not run"])
    argv = [row for row in console_text(root, "Case9_local1.console.txt").splitlines()
            if row.startswith("stand-in argv ")]
    assert len(argv) == 1
    given = json.loads(argv[0][len("stand-in argv "):])
    assert given[given.index("--stop-after") + 1] == "fork"


def test_an_interrupt_at_stage_2_shows_its_new_name_in_the_window_and_in_show_runs(tmp_path: Path) -> None:
    # 236.4 item 8 (c): the line after the Ctrl+C, the closing line, and the line "end rows:" of show_runs.ps1 for
    # this run, whose end row holds an interrupt at fork
    root = make_tree(tmp_path, plan={"1": {"interrupt_at": "fork", "level": "LI"}, "2": {}})
    result, out = run_lines(root, ["-Case", CASE, "-Py", sys.executable])
    assert result.returncode & 0xFFFFFFFF == INTERRUPTED, "\n".join(out) + result.stderr
    beat = re.escape(f"[2/10 {FORK_SHOWN}] interrupted (Ctrl+C): exit code 1 in ") + r"0m0\ds"
    assert_in_order(out, [f"[2/10 {FORK_SHOWN}] {WORDS['fork']}...", re.compile(beat),
                          f"interrupted at {FORK_SHOWN}: the build runs its audit and writes its records, then its last"
                          " line; do not close this window", "[audit] done: exit 0"])
    assert out[-3:] == ["level: LI",
                        f"run Case9_local1: build interrupted at {FORK_SHOWN} (no exit code); search not run", HYSYS_LEFT]
    # the line "ended stages:" takes its text from a status row of fork with "interrupted": true, which the
    # stand-in's plan key interrupt_at writes; an end row alone gives no such text (the corrections of about
    # 01:59 UTC, item 27)
    status = root / "runs" / "Case9_local1" / "status.jsonl"
    rows = [json.loads(row) for row in status.read_text(encoding="utf-8").splitlines()]
    assert [row["stage"] for row in rows if row.get("interrupted") is True] == ["fork"], rows
    # a made-up folder before it by name, whose end row has a null exit and no field "interrupted" (the
    # corrections of about 01:33 UTC, item 13): the typed parameter of Get-ShownStage takes the missing stage
    # as an empty text, and the folder after it is still shown
    write_rows(root / "runs" / "Case9_local0" / "run_case_log.jsonl",
               [{"utc": "2026-12-07T05:00:00.000000Z", "event": "start", "pid": 999999996, "case": CASE,
                 "search_only": False},
                {"utc": "2026-12-07T05:01:00.000000Z", "event": "end", "exit": None}])
    shown = run_ps(root / "case_studies" / SHOW_SCRIPT.name, [], cwd=root, env=child_env(tmp_path))
    assert shown.returncode == 0, shown.stdout + shown.stderr
    heads = [line.split(" ; ")[0] for line in lines_of(shown) if line.startswith("Case9_")]
    assert heads == ["Case9_local0", "Case9_local1"], lines_of(shown)
    assert "    end rows: interrupted at" in block_of(lines_of(shown), "Case9_local0"), lines_of(shown)
    block = block_of(lines_of(shown), "Case9_local1")
    assert f"    end rows: interrupted at {FORK_SHOWN}" in block, block
    assert any(line.startswith("    ended stages: ") and f"{FORK_SHOWN} interrupted" in line for line in block), block


# ----------------------------------------------------------------------------- the word build

# amendment 238, 238.3 (piece 9): every text that the two scripts show in the window or in the table says build
# where it said chain; the names of the code, the comments, the chain's own words, the files, the keys and the
# arguments stay. The reader below gives every quoted text of a script by the PowerShell parser (nothing runs).
QUOTED_TEXTS = r"""$kinds = 'StringLiteral', 'StringExpandable', 'HereStringLiteral', 'HereStringExpandable'
function Get-Texts($List, [string]$File) {
    foreach ($token in $List) {
        $inner = @()
        if ($token -is [System.Management.Automation.Language.StringExpandableToken] -and $token.NestedTokens) {
            $inner = @($token.NestedTokens)
        }
        if ($kinds -contains [string]$token.Kind) {
            # a name of the code inside an expandable text (a variable, a subexpression) is no quoted text
            $text = $token.Text
            if ($inner.Count -gt 0) {
                $start = $token.Extent.StartOffset
                $covered = New-Object 'bool[]' $text.Length
                foreach ($name in $inner) {
                    for ($i = $name.Extent.StartOffset - $start; $i -lt $name.Extent.EndOffset - $start; $i++) {
                        $covered[$i] = $true
                    }
                }
                $text = -join @(0..($text.Length - 1) | Where-Object { -not $covered[$_] } | ForEach-Object { $text[$_] })
            }
            [pscustomobject]@{ file = $File; line = $token.Extent.StartLineNumber; text = $text }
        }
        if ($inner.Count -gt 0) { Get-Texts $inner $File }
    }
}
$found = foreach ($path in $args) {
    $tokens = $null
    $errors = $null
    [void][System.Management.Automation.Language.Parser]::ParseFile($path, [ref]$tokens, [ref]$errors)
    if ($errors.Count -gt 0) { throw ('the parser finds an error in ' + $path) }
    Get-Texts $tokens ([System.IO.Path]::GetFileName($path))
}
ConvertTo-Json -InputObject @($found) -Compress
"""


def test_no_quoted_text_of_the_two_scripts_says_chain(tmp_path: Path) -> None:
    """238.3 item 5: no quoted text of the run script or of show_runs.ps1 outside comments holds the word chain,
    without regard to case. The PowerShell parser reads the two scripts' text: a string token is a quoted text, a
    comment is a token of its own kind, a name between two texts (such as ``$script:ChainText``) is no string
    token, and a name of the code inside an expandable text is cut out of it first."""
    reader = tmp_path / "quoted_texts.ps1"
    reader.write_text(QUOTED_TEXTS, encoding="ascii")
    result = run_ps(reader, [str(RUN_SCRIPT), str(SHOW_SCRIPT)], cwd=tmp_path, env=child_env(tmp_path, key=False))
    assert result.returncode == 0, result.stdout + result.stderr
    texts = json.loads(result.stdout)
    run_texts = [entry["text"] for entry in texts if entry["file"] == RUN_SCRIPT.name]
    show_texts = [entry["text"] for entry in texts if entry["file"] == SHOW_SCRIPT.name]
    # the parser read both scripts: texts that piece 9 changed stand among them
    assert "'build exit '" in run_texts and "'the build says: '" in run_texts, run_texts
    assert "'build'" in show_texts, show_texts
    assert [entry for entry in texts if "chain" in entry["text"].lower()] == []
