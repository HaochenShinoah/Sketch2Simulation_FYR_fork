r"""The start of a held-out test: one PowerShell command on one folder of the test's files.

    .venv\Scripts\python.exe tools\sprint\start_test.py --case LABEL --inputs FOLDER
        --machine {A,B,C} [--attempt N] [--step {both,chain,search}] [--account LABEL]
        [--head COMMIT] [--print-only] [--image FILE] [--workbook FILE] [--answers FILE]
        [--source-sheet FILE] [--reactions FILE]

Stream A-S3, on the advising session's order of 5 December, about 17:00 UTC (amendment
180), its correction of about 17:50 UTC, its order of about 19:17 UTC (its readers'
ruling and Haochen's answers: the chain's census, the tag and the commit, the cards, the
window's variables, at most three attempts), its order of about 20:20 UTC (its readers'
changes: the tag's history, the main checkout and its .venv, git's and Python's variables,
what follows a line that did not go through) and its order of about 21:32 UTC (amendment
186, 186.3, item 3: for Haochen's clean copies, the protected cases, the key, .env's
settings, the package's place, more of the window's variables, texts, a Ctrl+C at a line's
start). Haochen starts every recorded test himself, by hand, in PowerShell, on any of the
three machines: he puts the test's files into one folder and runs this command, as the
fork's first tool runs on a drawing. Without it a
test takes two long lines of tools/sprint/run_case.py with about twenty flags each, where a
typing mistake can cost an attempt. The helper writes those two lines from the files'
roles and from the code's own constants, and runs them. Every rule of a test's run stays
the chain's: the chain checks each line again. Run it once with --print-only first: it
shows which file took each role, the environment of the two lines and both lines, and
starts nothing.

What it does, in this order:

1. It runs from the repository's root, with the checkout's own Python: where
   tools\sprint\run_case.py is not there, it stops (exit 2). It runs from a full clone
   only: where the root's .git is not a folder (a linked worktree holds a .git file), it
   stops (exit 2: "this folder is no full clone (its .git is not a folder): a test starts
   from a full clone, not from a linked worktree and not from a folder without .git"). And
   where the checkout has no .venv folder, or this Python is no virtual
   environment's or not the checkout's .venv, it stops (exit 2), because the chain and each
   of its stages run with the Python that starts the helper (python_refusal). It loads
   run_case.py by its path (load_run_case, as
   tests/optim/c_r_helpers.py loads it): that runs the top level of run_case.py, which
   puts the repository's root on sys.path and imports sketch2sim.optim.hysys (its modules
   processes and session; sketch2sim/config.py is not among them, so config.py reads no
   .env in the helper's process: the helper reads the names of .env's lines itself, step 7).
   Where the package sketch2sim that this loads does not lie under the root (a .venv made
   or installed for another folder: the lines would run that folder's code), it stops (exit
   2; package_refusal). From it the helper takes CASE_LABEL (--case and --account must be
   such labels), TEST_STOP_AFTER, TEST_SEARCH_DEADLINE_MIN, FREEZE_TAG, its parser (step
   6), the names of the lines' environment (step 8) and its census of the HYSYS processes
   (step 5).
   From sketch2sim/optim/record_check.py it reads PROFILE_FLAGS and RECORD_SEED with ast,
   so that record_check.py never runs in the helper's process (run_case.py does not
   import it either).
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
   names, never anything a file holds. Where the folder cannot be listed, or a file named
   on the line cannot be checked (an OSError), it stops (exit 2) and names the error's type
   only, never a file of the folder.
3. The run folder is runs\a_test_LABEL_aN on machine A, runs\new_test_LABEL_aN on
   machine B and runs\c_test_LABEL_aN on machine C (N is --attempt, 1 unless given, at
   most 3, since a test has at most three attempts, MAX_ATTEMPTS; LABEL as it is typed;
   RUN_FOLDERS: rule 15 of RULES.md walls runs\new_test_* on machine B and runs\c_test*
   on machine C by their names, and the stop time's amendment adds runs\a_test* on machine
   A). For --step both or chain it must not exist or be empty, else the helper stops (exit
   2: "this run folder is used: an attempt was started there"). For --step search it must
   exist.
4. The protected cases (protected_refusal): each of PROTECTED_NAMES (probe11_cs4_oracle.hsc
   and probe16_cs4_oracle.hsc, as run_search.PROTECTED_NAMES names them) must be found
   exactly once in a results folder one level under the root's tools folder, and both in one
   folder, as the chain's light gates find them; else a stop (exit 2) that names the file
   and the hand step (copy it from the machine's main checkout into the same path,
   tools\hysys_probes\results). The second one is no file of git, so a new clone lacks it,
   and the gates would refuse the chain's stage and the attempt would count. No hash: the
   gates check the hashes. The working tree: git status (--porcelain -z
   --untracked-files=all, with no optional lock, so that git writes nothing) may show one path only, the protected file
   tools\hysys_probes\results\probe16_cs4_oracle.hsc of a main checkout, untracked, or
   none. Any other path stops the helper (exit 2), and so does a status that cannot be
   read: the message gives how many paths of each kind stand there (untracked, modified,
   added and so on), never a path, which may be a test's file (status_refusal). Then the
   tag test-freeze (run_case.FREEZE_TAG) and HEAD (commit_check): where git rev-parse -q
   --verify refs/tags/test-freeze^{commit} gives nothing, the helper stops (exit 2: "the
   tag test-freeze does not exist: no frozen test starts before it; or this clone has not
   fetched it: git fetch --tags"); and HEAD must be the
   tag's commit, else a stop (exit 2) that names both commits. Where --head COMMIT is
   given (a change after the tag that Haochen has ruled), HEAD must be that commit in
   place of the tag's, and the tag must still exist; COMMIT is a commit id of 7 to 40
   hexadecimal digits that this checkout holds (COMMIT_ID), and the id of the commit that
   git reads from it must begin with those digits (git reads a branch or a tag of that
   name first). That commit must also be the tag's commit or a later commit of its
   history: git merge-base --is-ancestor TAGGED NAMED, with the two full ids (git_exit).
   Exit 1 stops the helper (exit 2: "the commit that --head names (NAMED) is not the commit
   of the tag test-freeze (TAGGED) or a later commit of its history", and where git
   rev-parse --is-shallow-repository prints true, "this checkout is shallow: fetch its full
   history, then start again"); any other exit, or a git that cannot start or does not end
   in time, stops it too (exit 2), with the exit ("none" for the latter). With --print-only
   these reasons wait for its end, as the other reasons of the commit do. The helper's own
   git commands run without git's variables of FOREIGN_ENV (git_environment), so that they
   read the checkout at the root whatever this window holds; where the window holds one of
   them, the stop is the window's (step 7).
5. The marker is logs\notes_M\HYSYS_IN_USE_test.md (M is --machine). The helper stops
   (exit 2) while a HYSYS_IN_USE_*.md lies in logs\notes_M or in another logs\notes_*
   folder (the folders that the chain reads before each HYSYS stage: run_case.py,
   Chain.marker_folders); the message says to check by hand that no HYSYS runs and that
   no other run uses this machine, and then to delete the stale marker file by hand
   (RULES.md, section 5). Then it takes the chain's own census of the AspenHysys.exe
   entries, as the chain takes it before each HYSYS stage (decision 16):
   run_case.processes.census of a WindowsProcessTable (process_table: tasklist, and
   Get-Process for the thread counts). It prints one line with the PIDs listed, running,
   ended and unreadable ("none" for an empty set; census_line), and where the census lets
   no stage start (may_start: an entry with a thread or more, one whose thread count
   cannot be read, or a listing that failed) it stops (exit 2) with the census's own
   words (refusal). So it stops where the chain would stop at its first HYSYS stage, which
   would count as an attempt, and nowhere else: an entry with no thread lets it pass. Then
   it makes the folder logs\notes_M where it is missing (an OSError there stops it, exit
   2, with the error's type).
6. Line 1, the chain to the accepted base:
     run_case.py --kind test --case LABEL --image ... --workbook ... --answers ...
       --source-sheet ... [--reactions ...] --run-folder ... --marker ...
       --deadline-min TEST_CHAIN_DEADLINE_MIN --agents on --live-llm [--cards CARDS]
       [--account LABEL] --free-rounds on --stop-after TEST_STOP_AFTER
       --solve-budget N --morris-r N --backbone-evals N --seed RECORD_SEED
   Line 2, the search: the same, with --deadline-min TEST_SEARCH_DEADLINE_MIN and with
   --search-only in place of --stop-after. The three numbers of the profile are the
   values of record_check.PROFILE_FLAGS (PROFILE_KEYS). CARDS are PROFILE_CARDS,
   basis,reviewer: the basis agent's and the reviewer's cards; A1's are never on a test's
   line (NEVER_CARDS: a stop, exit 2), and where PROFILE_CARDS is empty, the lines carry
   no --cards. Both lines are parsed by the chain's own parser (run_case.parse) before
   anything starts.
7. Where this window holds a variable that a test's window holds none of (every
   S2S_ variable but the live switch, which the chain takes from every child and sets
   itself, so that the window needs no line for it (to_empty), each setting that
   sketch2sim/config.py reads without the prefix, and the variables of git and of Python
   of FOREIGN_ENV: GIT_DIR, GIT_WORK_TREE, GIT_INDEX_FILE, GIT_COMMON_DIR,
   GIT_OBJECT_DIRECTORY, GIT_ALTERNATE_OBJECT_DIRECTORIES, GIT_CEILING_DIRECTORIES,
   GIT_CONFIG_PARAMETERS, GIT_CONFIG_COUNT, PYTHONHOME, PYTHONPATH, PYTHONINSPECT,
   PYTHONSAFEPATH, PYTHONWARNINGS, PYTHONOPTIMIZE, PYTHONNOUSERSITE and PYTHONUSERBASE; never
   the model account's, the key's among them), the helper stops (exit 2) before any line,
   names each such variable, never a value, and prints for each the PowerShell line that
   clears it for this window (window_refusal). Python's variables act on the helper's own
   Python too: with PYTHONINSPECT, Python opens its interactive prompt after the helper's
   stop, which loses the exit code 2 (leave the prompt with exit()), and a wrong PYTHONHOME
   or PYTHONPATH may keep the helper from starting at all. Where a line of the root's .env
   sets such a variable or the live switch (a clean copy's key file holds its key and no
   S2S_ line: amendment 186, 186.2, item 5), it stops too (exit 2), naming each: config.py
   would load it into each line and stage that does not hold it, with no trace on the
   command line. The helper
   reads only the names of .env's lines, as config.py's load_dotenv reads them
   (env_file_names), and prints only the names that stop it, never a value and never a line;
   where .env cannot be read, it stops with the error's type alone. And where this window
   holds no OPENAI_API_KEY and no line of the root's .env sets it (no .env at all among
   them), it stops (exit 2): the first model call would fail inside the fork's stage, and the
   attempt would count (env_file_reasons). Otherwise it prints
   which file took each role ("none" for a reaction sheet that is not there) and, by name,
   the files of the folder's top level that no role took. Then the facts: the commit of
   HEAD, the commit of the tag test-freeze ("no tag" where it does not exist), the number
   of lines of git status --porcelain, the machine's node name (platform.node()), which of
   the model account's variables beside the key (ACCOUNT_SETTINGS: OPENAI_BASE_URL,
   OPENAI_ORG_ID and OPENAI_PROJECT_ID) this window holds, or "none" (names only; the key's
   variable is never named there), where both this window and .env hold the key, that the
   window's wins (config.py, load_dotenv: a variable that the process holds wins over
   .env's), and the names of the S2S_ variables, the settings and
   FOREIGN_ENV's that this window holds (held_names: the live switch at most, since the
   others stop it; never a value). Then
   the sentence "attempt N of at most 3: count the attempts of this test over all machines
   by hand". Then it prints line 1 in full, as one line that can be pasted into
   PowerShell, and the UTC time; it runs line 1 with this same Python, with the console
   passed through, and prints its exit code and the UTC time (where Windows gives a code
   of 2**31 or more, both forms: the unsigned number and the one that PowerShell shows).
   With --step both, line 2 follows in the same way, only after line 1 ended with exit 0
   and no Ctrl+C came. A line starts only where the helper's input and
   output are the console: where one is a pipe or a file (|, >, 2>&1, Tee-Object), the
   helper stops before any line (exit 2; console_attached), since the console would not
   be passed through, and Windows PowerShell may end a piped command's whole process tree
   at a Ctrl+C, the chain's before it writes its records. A Ctrl+C reaches the chain
   itself, which ends its child and writes its records: the helper waits for the chain's
   own end, never ends it, and starts no further line; a Ctrl+C that comes while a line
   starts is held until the line's process is in the helper's hand, and then counts as one
   that came while the line ran (run_line); a Ctrl+C that comes outside the
   wait for a line's end (between the lines, say) ends the helper's loop: it prints which
   lines ended, with their exit codes, and that no further line starts. After the lines
   (after_the_lines): where line 1 started and did not end with exit 0, it prints "the key
   attempt of RUN_FOLDER\level.json says whether this attempt counts; where level.json is
   missing (exit 1), the attempt counts (96.6, item 1); a new attempt takes --attempt N+1
   and a new folder" (for attempt 3, the last, that it was attempt 3 of at most 3); where
   --step both ran line 1 to exit 0 and line 2 did not run to its end, it prints the
   helper's own command for the search alone, with this start's values (search_alone:
   .venv\Scripts\python.exe tools\sprint\start_test.py ... --step search --attempt N), for a
   line 1 that ended with exit 0 only, and "run it from the root of the same copy". Last, at
   the end of every start, one line: the run folder (absolute), its level.json ("there" or
   "not there") and the helper's exit code.
8. With --print-only it makes the checks of steps 1 to 5 (and makes no folder), prints
   which file took each role, the facts of step 7, then the environment of the two lines
   as the code reads it, and both lines, and starts nothing. Last it says whether a start
   would pass: where a start would stop for the tag or the commit (step 4), for this
   window's variables, for .env's names or for the key (step 7), it prints each reason after
   all of that and ends with
   exit 2; otherwise with exit 0. Every other stop (steps 1 to 6: a marker, the census,
   the parser, config.py and the like) ends it at once with its own reason alone, as at a
   start, so that a reason of the tag or the commit that waits shows only in the next run
   of --print-only. The environment (environment): a sentence for each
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
   lists read with ast: nothing of either file runs). The helper reads only the names of
   .env's lines (step 7); the model account's lines are left to the hand check. Last, the names of those variables, and of FOREIGN_ENV's, that
   this window holds now (held_names; never a value): FOREIGN_ENV has no sentence of its
   own there, and where the window holds one, the reason that ends --print-only gives its
   line.
9. It writes no file of its own: the chain takes only a new or empty run folder.

Exit codes: 2 when the helper stopped before a line started (the reason is printed), and
with --print-only where a start would stop for the tag, the commit, this window's
variables, .env's names or the key; 2 also where a line could not be started (an OSError at its start), line 2
among them after a line 1 that ran; 0 with --print-only where a start would pass those
checks too. Otherwise, where line 2 of --step both did not run to its end (line 1 did not
end with exit 0, or a Ctrl+C came), never 0: line 1's code where that is not 0, else 1.
Otherwise the exit code of the last line it ran (an interrupted chain's 0xC000013A as
PowerShell shows it, -1073741510).
"""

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
"""The chain command, from the repository's root (step 1)."""
RECORD_CHECK = Path("sketch2sim") / "optim" / "record_check.py"
"""The record check, whose profile numbers the lines carry (step 6), read with ast."""
TEST_CHAIN_DEADLINE_MIN = 460.0
"""--deadline-min of line 1: the caps of the stages checks to dry_run (5, 95, 30, 50, 180,
30, 10 and 10; the loop's 180 since amendment 201, 201.1, item 2, so 370 before it), the
reviewer's 15, the audit's reserve of 15, and a grace of 5 for each of fork, d0, loop and
accept, whose children keep their own deadline; the least deadline that
run_case.py asks of a development command from checks to dry_run. A test pins it to that
sum of run_case.py's own constants."""
PROFILE_CARDS: tuple[str, ...] = ("basis", "reviewer")
"""--cards of both lines: the agents whose handbook cards a recorded test runs with, in the
order of run_case.CARD_AGENTS: the basis agent and the reviewer, as Haochen's answers on the
stop time's page set them (the advising session's order of about 19:17 UTC on 5 December,
item 5). The chain gives each name to its own child only (run_case.card_flag), so line 2,
which runs the search alone, passes neither on. Empty, the lines would carry no --cards. The
helper itself takes no --cards: a recorded test always runs the profile's cards."""
NEVER_CARDS = ("a1",)
"""Names that never stand in --cards of a test's line: A1's cards (the same order, item 5).
compose stops the helper (exit 2) where PROFILE_CARDS holds one."""
MAX_ATTEMPTS = 3
"""A test has at most three attempts (the same order, item 7): --attempt counts from 1 to 3."""
COMMIT_ID = re.compile(r"[0-9a-fA-F]{7,40}")
"""--head COMMIT: a commit id of 7 to 40 hexadecimal digits, so that no other name of a
commit (a branch, HEAD itself) can stand in for a ruled commit (the same order, item 4);
commit_check also asks that the commit git reads from it begins with those digits, since
git reads a branch or a tag of that name first."""
NO_TAG = "the tag {tag} does not exist: no frozen test starts before it; or this clone has not fetched it: git fetch --tags"
"""The stop where the freeze tag does not exist (the same order, item 4), or where a clone
has not fetched it (the advising session's order of about 21:32 UTC, item (f))."""
NOT_AFTER_TAG = "the commit that --head names ({named}) is not the commit of the tag {tag} ({tagged}) or a later commit of its history"
"""The stop where the commit that --head names does not follow the tag's commit in its
history (git merge-base --is-ancestor ends with exit 1; the advising session's order of
about 20:20 UTC on 5 December, item 1)."""
SHALLOW = "this checkout is shallow: fetch its full history, then start again"
"""Added to NOT_AFTER_TAG where git rev-parse --is-shallow-repository prints true: a shallow
checkout may lack the commits between the tag and HEAD (the same order, item 1)."""
ANCESTRY_FAILED = (
    "git merge-base --is-ancestor failed (exit {code}): no line starts while it is not known whether the commit "
    "follows the tag"
)
"""The stop where git merge-base --is-ancestor ends with another exit than 0 or 1, or where
git cannot start or does not end in time ("none"; the same order, item 1)."""
MAIN_CHECKOUT = (
    "this folder is no full clone (its .git is not a folder): a test starts from a full clone, not from a linked "
    "worktree and not from a folder without .git"
)
"""The stop where the root's .git is not a folder (a linked worktree holds a .git file; the
same order, item 2; its text from the order of about 21:32 UTC, item (f): Haochen starts
each test from a new full clone)."""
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
"""Variables of git and of Python that a test's window holds none of (the same order, item
3, and the order of about 21:32 UTC, item (e), each by its name): git's would turn the
chain's git to another repository, work tree, index, object store or configuration, and
Python's would give the lines another library, other modules first, other warnings, other
assertions or an interactive prompt at their end. held_names gives them, so that
window_refusal stops a start on each."""
OWN_GIT_DROPS = frozenset(name for name in FOREIGN_ENV if name.startswith("GIT_"))
"""The variables of git of FOREIGN_ENV, which the helper's own git commands run without
(git_environment): its checks and facts read the checkout at the root whatever this window
holds, so that the stop for such a variable is the window's, which names it with its line,
and not a check of git that it misleads (A-S3's review of the build of the same order)."""
ACCOUNT_SETTINGS = ("OPENAI_BASE_URL", "OPENAI_ORG_ID", "OPENAI_PROJECT_ID")
"""The model account's variables beside the key that sketch2sim/llm.py reads: a fact names
those that this window holds, never a value (the same order, item 3); the key's variable is
never named there."""
ACCOUNT_HELD = "the model account's variables beside the key that this window holds (names only): {names}"
"""The fact of ACCOUNT_SETTINGS (step 7)."""
KEY_BOTH = (
    "this window holds OPENAI_API_KEY and the root's .env sets it too: the window's key wins over the file's (a "
    "variable that the process holds wins: sketch2sim/config.py, load_dotenv)"
)
"""The fact where both this window and .env hold the key (the order of about 21:32 UTC, item
(b)); never a value."""
ATTEMPT = "attempt {attempt} of at most {most}: count the attempts of this test over all machines by hand"
"""The sentence that a start prints before line 1 (the same order, item 6)."""
MARKER_HAND = (
    "check by hand that no HYSYS runs and that no other run uses this machine; then delete the stale marker file "
    "by hand (RULES.md, section 5)"
)
"""Added to the marker's stop (the same order, item 6)."""
MISSING_LEVEL = "where level.json is missing (exit 1), the attempt counts (96.6, item 1)"
"""Part of KEY_ATTEMPT and LAST_ATTEMPT (the order of about 21:32 UTC, item (f))."""
KEY_ATTEMPT = (
    "the key attempt of {folder}\\level.json says whether this attempt counts; " + MISSING_LEVEL + "; a new attempt "
    "takes --attempt {next} and a new folder"
)
"""Printed where line 1 started and did not end with exit 0 (the same order, item 4 (c))."""
LAST_ATTEMPT = (
    "the key attempt of {folder}\\level.json says whether this attempt counts; " + MISSING_LEVEL + "; it was attempt "
    "{most} of at most {most}"
)
"""KEY_ATTEMPT for the last attempt, which has no next one (MAX_ATTEMPTS)."""
SAME_COPY = "run it from the root of the same copy"
"""Printed after the command for the search alone (the order of about 21:32 UTC, item (f))."""
LEVEL_FILE = "level.json"
END_LINE = "the run folder: {folder}; its {level_file}: {level} ({there}); this helper ends with exit {code}"
"""The last line of every start (the order of about 21:32 UTC, item (f))."""
PROTECTED_NAMES: tuple[str, ...] = ("probe11_cs4_oracle.hsc", "probe16_cs4_oracle.hsc")
"""The protected cases, as sketch2sim/optim/run_search.py names them (PROTECTED_NAMES): held
here, since importing run_search would load sketch2sim/config.py and with it .env; a test
pins them to run_search's, read with ast (the order of about 21:32 UTC, item (a))."""
ENV_FILE = ".env"
"""The key file at the root, from which sketch2sim/config.py loads each variable that its
process does not hold (load_dotenv)."""
KEY_ENV = "OPENAI_API_KEY"
"""The key's variable, which sketch2sim/llm.py reads (the order of about 21:32 UTC, item (b))."""
PACKAGE = "sketch2sim"
"""The package whose place the helper checks after loading run_case.py (the order of about
21:45 UTC, item (d))."""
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
    with --print-only, the environment of the two lines (step 8; empty otherwise); HEAD's
    commit and the tag's (None where git gave none); and, with --print-only, the reasons for
    which a start would stop at the tag, the commit or the window's variables, which it
    prints last (step 8; a start stops at once and leaves none)."""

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
    so does each of its stages (run_case.child_command takes sys.executable), so it must be
    the checkout's own .venv, and the checkout must have one (the advising session's order of
    about 20:20 UTC, item 2). A function of its own, so that the tests replace it."""
    own = root / OWN_VENV
    if not own.is_dir():
        return f"this checkout has no {OWN_VENV} folder ({own})"
    if sys.prefix == sys.base_prefix:
        return f"this Python is no virtual environment's ({sys.executable})"
    if not same_path(Path(sys.prefix), own):
        return f"this Python is not the checkout's {OWN_VENV} ({sys.executable})"
    return None


def package_file() -> Path | None:
    """The file of the package sketch2sim that this process has loaded (load_run_case loads it
    with run_case.py), or None where none is loaded. A function of its own, so that the tests
    replace it."""
    where = getattr(sys.modules.get(PACKAGE), "__file__", None)
    return Path(where) if isinstance(where, str) and where else None


def package_refusal(root: Path, where: Path | None) -> str | None:
    """Why the place of the package sketch2sim stops the helper, or None (step 1; the order of
    about 21:32 UTC, item (d)): the package that run_case.py loaded must lie under the root,
    else the lines would run another folder's code (a .venv made or installed for another
    folder)."""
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


def protected_refusal(root: Path) -> str | None:
    """Why the protected cases stop a start, or None (step 4; the order of about 21:32 UTC,
    item (a)): each name of PROTECTED_NAMES must be found exactly once in a results folder one
    level under the root's tools folder, and both in one folder, as the chain's light gates
    find them (run_search.default_protected; spec_loop's protected_folder). No hash: the gates
    check the hashes."""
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
    """The one commit id that a git rev-parse prints, or None where it prints none or fails."""
    text = git_text(root, args)
    text = text.strip() if text else ""
    return text or None


def commit_check(root: Path, tag: str, wanted: str | None) -> tuple[str | None, str | None, str | None]:
    """Why the tag or HEAD stops a start, or None, with HEAD's commit and the tag's (step 4;
    the advising session's order of about 19:17 UTC, item 4): the tag must exist, and HEAD
    must be its commit, or the commit that --head names (``wanted``, already a COMMIT_ID),
    the tag existing all the same. That commit's id must begin with ``wanted``: git reads a
    branch or a tag of that name before a commit's id, so a branch named with hexadecimal
    digits would stand in for the commit otherwise. And it must be the tag's commit or a
    later one of its history: git merge-base --is-ancestor of the two full ids, never of the
    typed text (the advising session's order of about 20:20 UTC, item 1)."""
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


def process_table(run_case: ModuleType) -> Any:
    """The chain's own table of the AspenHysys.exe entries, as the chain takes it before each
    HYSYS stage (run_case.py's processes.WindowsProcessTable: tasklist, and Get-Process for
    the thread counts; decision 16). A function of its own, so that the tests give a
    stand-in table to the chain's own census."""
    return run_case.processes.WindowsProcessTable()


def pid_list(pids: Any) -> str:
    """PIDs as the census line gives them: in order, comma-separated, else "none"."""
    return ", ".join(str(pid) for pid in sorted(pids)) or "none"


def census_line(found: Any) -> str:
    """The chain's census as one line (step 5): the PIDs listed, running, ended and
    unreadable."""
    return (
        f"the {HYSYS_IMAGE} entries, as the chain's census sorts them (decision 16): listed "
        f"{pid_list(found.listed)}; running {pid_list(found.running)}; ended {pid_list(found.ended)}; unreadable "
        f"{pid_list(found.unreadable)}"
    )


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
    """The settings that config.py reads without the S2S_ prefix, the model account's aside:
    the key's variable and its like are never among the variables that a test's window holds
    none of (the advising session's order of about 19:17 UTC, item 6)."""
    return [name for name in settings if not name.upper().startswith(ENV_PREFIX) and not ACCOUNT.fullmatch(name.upper())]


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
            "load_dotenv), so a variable that the chain takes from a child may come back from it; the helper reads "
            "the names of its lines, never a value, and a start stops where one sets an S2S_ variable, a setting above "
            "or a variable of git or Python that a test's window holds none of, or where neither this window nor .env "
            "holds the key; the model account's lines are left to the hand check (amendment 70, 70.3, item 1)",
            None,
        )
    )
    return tuple(variables)


def held_names(root: Path, environ: Mapping[str, str] | None = None) -> list[str]:
    """The names of the variables of step 8 that this process holds, as the window gave them
    and as the lines would inherit them: every S2S_ variable, each setting that config.py
    reads without the prefix, and the variables of git and of Python of FOREIGN_ENV (the
    advising session's order of about 20:20 UTC, item 3); never a value. The fact of step 7
    (held_line), and through to_empty the window's stop; where config.py cannot be read, the
    S2S_ variables and FOREIGN_ENV alone (a start has stopped before then: prepare reads
    config.py before the window's check)."""
    environ = os.environ if environ is None else environ
    try:
        others = {name.upper() for name in unprefixed(setting_names(root))}
    except (OSError, SyntaxError, ValueError):
        others = set()
    others |= set(FOREIGN_ENV)
    return sorted(name for name in environ if name.upper().startswith(ENV_PREFIX) or name.upper() in others)


def env_file_names(path: Path) -> list[str] | None:
    """The names that the lines of a .env file set, as sketch2sim/config.py's load_dotenv reads
    them: UTF-16 where the file begins with its mark, else UTF-8 (a mark dropped, a byte that
    is no UTF-8 replaced); a line that is empty, a comment or holds no = sets nothing; an
    "export " before the name is dropped; the name is the text before the line's first =,
    stripped. None where there is no such file. Never a value: the text after the = is
    dropped as each line is read, and nothing of it is kept or printed (the order of about
    21:45 UTC, item (c))."""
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
    """Why the root's .env or the key stops a start (step 7; the order of about 21:32 UTC,
    items (b) and (c)), and whether both this window and .env hold the key. A line of .env
    that sets a variable of held_names (every S2S_ variable, the live switch among them, since a
    clean copy's key file holds no S2S_ line (amendment 186, 186.2, item 5), each setting that
    config.py reads without the prefix, and FOREIGN_ENV's) stops a start, named, never with a
    value; a .env that cannot be read stops it with the error's
    type alone; and so does a key that neither this window nor a line of .env holds."""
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
    """The fact of held_names, as the helper prints it."""
    return HELD.format(names=", ".join(held_names(root)) or "none")


def to_empty(run_case: ModuleType, held: Sequence[str]) -> list[str]:
    """The names of ``held`` that --print-only lists as to be emptied (step 8), the ones that
    stop a start (step 7): each but the live switch (run_case.LIVE_ENV), for which this
    window needs no line, since the chain takes it from every child and sets it itself for
    its live children (run_case.py: child_answer, Chain's environment, Chain.child)."""
    try:
        live = str(run_case.LIVE_ENV).upper()
    except AttributeError as error:
        raise Refused(f"{RUN_CASE} does not name the environment of its children as the helper reads it ({error})") from None
    return [name for name in held if name.upper() != live]


_NAME = re.compile(r"[A-Za-z0-9_]+")


def clear_line(name: str) -> str:
    """The PowerShell line that clears one variable for this window: its name as it is where
    it is a plain name, else as a literal path, quoted."""
    if _NAME.fullmatch(name):
        return f"Remove-Item Env:{name}"
    return f"Remove-Item -LiteralPath {ps_word('Env:' + name)}"


def window_refusal(held: Sequence[str]) -> str | None:
    """Why this window's variables stop a start, or None (step 7; the advising session's order
    of about 19:17 UTC, item 6): the variables of step 8 that a test's window holds none of
    and that this window holds (``held``: to_empty of held_names), each named, never with a
    value, and each with the PowerShell line that clears it for this window."""
    if not held:
        return None
    one = len(held) == 1
    lines = "\n".join(clear_line(name) for name in held)
    return (
        f"this window holds {in_words(held)}, which a test's window holds none of (names only, never a value): the "
        f"lines would take {'it' if one else 'them'} over. Clear {'it' if one else 'them'} for this window with the "
        f"line{'' if one else 's'} below, then start the helper again:\n{lines}"
    )


# --------------------------------------------------------------------------- steps 1 to 6


def prepare(args: argparse.Namespace, root: Path) -> Plan:
    """The checks of steps 1 to 5 (the census's line printed as it is taken), the console's
    check of step 7 where lines are to start, the two lines of step 6, the window's check of
    step 7 and, with --print-only, the lines' environment (step 8); Refused stops the
    helper. With --print-only the stops for the tag, the commit and the window's variables
    wait in the plan (deferred), so that the facts, the environment and both lines are
    printed first."""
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
    except OSError as error:  # the error's type only: its text may name a file of the folder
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


def git_environment(environ: Mapping[str, str] | None = None) -> dict[str, str]:
    """The environment of the helper's own git commands: this process's, without the
    variables of OWN_GIT_DROPS (git's of FOREIGN_ENV, in any case of their letters), so that
    git reads the checkout at the root (its working folder)."""
    environ = os.environ if environ is None else environ
    return {name: value for name, value in environ.items() if name.upper() not in OWN_GIT_DROPS}


def git_text(root: Path, args: Sequence[str]) -> str | None:
    """The output of one git command in the checkout (with git_environment), or None where it
    fails."""
    try:
        done = subprocess.run(
            ["git", *args], cwd=root, capture_output=True, timeout=60, check=False, env=git_environment()
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return done.stdout.decode("utf-8", "replace") if done.returncode == 0 else None


def git_exit(root: Path, args: Sequence[str]) -> int | None:
    """The exit code of one git command in the checkout (with git_environment), or None where
    git cannot start or does not end within its time; it prints nothing of git's output or
    error text (the advising session's order of about 20:20 UTC, item 1)."""
    try:
        done = subprocess.run(
            ["git", *args], cwd=root, capture_output=True, timeout=60, check=False, env=git_environment()
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return done.returncode


def account_held(environ: Mapping[str, str] | None = None) -> list[str]:
    """The names of ACCOUNT_SETTINGS that this process holds, in that order; never a value,
    and never the key's variable."""
    environ = os.environ if environ is None else environ
    held = {name.upper() for name in environ}
    return [name for name in ACCOUNT_SETTINGS if name in held]


def facts(root: Path, plan: Plan) -> list[str]:
    """The facts of step 7: the commit of HEAD and that of the freeze tag, as step 4 read them
    ("no tag" where the tag does not exist; where HEAD could not be read either, git may have
    failed, so "no tag, or not read (git)"), the number of lines of git status --porcelain,
    the machine's node name, and which of the model account's variables beside the key this
    window holds (held_line follows them at a start, and after the environment with
    --print-only)."""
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
    """Start one line with this Python, with the console passed through, and wait for its own
    end: its exit code, and whether a Ctrl+C came. A Ctrl+C reaches the chain itself, which
    ends its child and writes its records; the helper keeps waiting and never ends the chain
    (on Windows the wait ends only with the chain anyway). The start (Popen) stands inside
    the loop's try, and a Ctrl+C that comes while the line starts is held (a handler of
    SIGINT that notes it) until the child is in the helper's hand, and then counts as a
    Ctrl+C that came while the line ran: so a Ctrl+C right after the child's start never
    leaves the helper without the child (the order of about 21:32 UTC, item (g)). A start
    that fails gives the handler back and lets its error go; a child is never started twice."""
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
    """A line's exit code as this process returns it: a Windows code of 2**31 or more (an
    interrupted chain's 0xC000013A) as the same 32 bits, signed, as PowerShell shows it."""
    return code - 2**32 if code >= 2**31 else code


def shown_code(code: int) -> str:
    """A line's exit code as the helper prints it: where exit_code changes it, both forms,
    the unsigned number and the one that PowerShell shows (the advising session's order of
    about 20:20 UTC, item 4 (e))."""
    signed = exit_code(code)
    return str(code) if signed == code else f"{code} ({signed} as PowerShell shows it)"


def search_alone(args: argparse.Namespace, plan: Plan) -> str:
    """The helper's own command for the search alone, with this start's values (the same
    order, item 4 (c)): the same case, folder, machine, files named on the line, account and
    --head, with --step search and the same --attempt; for a line 1 that ended with exit 0
    only."""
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
    """What the helper prints after its lines, and its exit code (the same order, item 4).
    Where line 1 started and did not end with exit 0: the sentence on the run folder's
    level.json (KEY_ATTEMPT; LAST_ATTEMPT for the last attempt). Where --step both ran line 1
    to exit 0 and line 2 did not run to its end here: the helper's command for the search
    alone (search_alone). The exit code: 2 where a line could not be started, or where no
    line began; with --step both and no end of line 2, line 1's code where that is not 0,
    else 1, never 0; otherwise the code of the last line that ended."""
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
