# Case studies

Seven case studies of the optimization layer:

- `cs4`, the development case, from the parent project's drawing;
- `Test1` to `Test6`.

Each case folder holds the inputs of one run, and nothing else. No case folder holds a HYSYS file, a stored output of the stage `fork` or a result of a run. Git keeps every file here byte for byte (`.gitattributes`, `case_studies/** -text`).

## The files of one case

| File | Read by |
| --- | --- |
| `downloads/CASE.png`, the drawing | `--image` |
| `setting_CASE.xlsx`, the settings workbook. Do not save it in Excel: each run records its SHA-256, and line 2 refuses a workbook that differs from line 1's. | `--workbook` |
| `answers.json`, the answer sheet | `--answers` |
| `source.json`, the source sheet | `--source-sheet` |
| `reactions.json` (in `cs4` only) | `--reactions` |
| `drawing.json` | the stage `checks`, which finds it beside the source sheet: it holds the SHA-256 of the drawing (under `images`) and of the source sheet (`source_sheet`, `sha256`) |

What these files are, as the chain's code (`tools/sprint/run_case.py`) and the case `cs4` show them:

- `answers.json` is the user's sheet of specifications: the components, the product and its purity, and the values of the feeds and of the units that the problem text sets. Each entry names its source: `drawing` or `answer`, with the id of a line of `source.json` in `source_ref`, or `DEFAULT`, with a rule of the code. It is an input of the run, not a list of expected results. In `cs4` the property package stands there as `not given`: an agent chooses it. The answer check of the stage `checks` refuses an entry whose quantity is kept for comparison (`duty`, `power`, `reflux`, `boil_up`, `other`), and a flow or a composition that is not a feed's (check 3 of `docs/optimization/sprint/ANSWERS_FORMAT.md`).
- `source.json` keeps what the publication prints: its citation, and one line per printed value, with an id, a place, a quantity, a value, a unit and a class. The class says what may reach a stage. A line classed `specification` is one that `answers.json` may take: the answer check holds each entry equal to the line that it names (checks 2 and 4). A line classed `comparison only` never reaches a stage: the answer check refuses an entry that names such a line or repeats it (check 3), and the prompt audit (below) looks for its value in every prompt. One line at most is classed `production target`, the printed flow of the target product: the answer check refuses an entry that names or repeats it (check 3), the run takes its production target from the settings workbook, and the prompt audit looks for its value in every prompt. In the source sheets of `Test1` to `Test6` some lines were changed or added after the six sets were opened to the build sessions on 6 December 2026, about 15:59 UTC (`docs/optimization/sprint/ORIGIN.md`, 3.3, lists the kinds of change).
- The chain never passes `source.json` itself to a stage. In `tools/sprint/run_case.py`, `Chain.command` stops the run with the error `the source sheet would be passed to a child` where the command line of a stage would name the sheet, and the sheet is never copied into the run folder. Only two parts of the chain itself read it: the answer check (`answer_check.txt` in the run folder) and the prompt audit (`prompt_audit.txt`).
- The prompt audit searches every prompt that the run logged (the strings of each `llm_calls.jsonl` and the transcript of each agent record) and the fork's script (the script that the stage `fork` writes, `fork\outputs\*.py` in the run folder) for each value of a line classed `comparison only` or `production target`, also in its other units and forms, and for each provenance text and citation of the sheet files. It names a hit by the line's id, never by its value. Some hits bear a mark that the file explains, as `also a value of the sheet` where the number is also the value of a `specification` line, which the user gives. The result rests on the hits that bear no mark.
- `drawing.json` holds the SHA-256 of the drawing and of `source.json`. The stage `checks` compares both with the files of the run.

## Before the first run

1. Windows, Aspen HYSYS V11 (opened once by hand), and Python 3.13 and Git on the PATH.
2. A full clone made with git. A zip download does not run, because the commands need git. Clone into a short folder, as in `C:\s2s`. A long path can break a run on Windows, which allows 259 characters in a path: the longest path in the clone has 77 characters below the clone's folder, so that folder's own path may have at most 180.
3. The environment, in the clone's top folder:

   ```powershell
   py -3.13 -m venv .venv
   .venv\Scripts\python.exe -m pip install -r docs\optimization\sprint\setup\requirements_machine_A.txt
   .venv\Scripts\python.exe -m pip install --no-deps -e .
   ```

   Then this line must print `ok`:

   ```powershell
   .venv\Scripts\python.exe -c "import sketch2sim, torch, botorch, scipy, SALib, win32com.client; print('ok')"
   ```

4. The key file `.env` in the clone's top folder: one line `OPENAI_API_KEY=...` with your key, and no line that begins with `S2S_`. Git ignores this file. The two scripts here never open it; the Python code reads the key from it. A `.env` of 0 bytes counts as none, and the facts of `-PrintOnly` then say `.env at the root: empty`.
5. The protected file `tools\hysys_probes\results\probe16_cs4_oracle.hsc` is in the repository. The light gate hashes it before and after each HYSYS stage, as a guard that it stays unchanged, and never opens it as a HYSYS case. A run refuses if it is missing: the run script refuses to start in a plain clone, before any stage (`-PrintOnly` does not ask for it). Line 1 started by hand without it stops at once at the stage `fork`, the first HYSYS stage (chain exit 4), and the file `runs\RUNNAME\stage_fork.err.txt` holds the message `the protected case probe16_cs4_oracle.hsc is found 0 times`. Check it with `(Get-FileHash -Algorithm SHA256 tools\hysys_probes\results\probe16_cs4_oracle.hsc).Hash`. It must print `9D5EE289261ABE28EDBC5327F8CDDB3E477FE4BC6BD982B27445C8744636D048`. Never open it in HYSYS.
6. `git status --porcelain` prints nothing.

## Running one case

From the root of the clone, in Windows PowerShell 5.1:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\case_studies\run_case_study.ps1 -Case Test1 -Machine B
```

- `-Case` names a case folder: `cs4`, or `Test1` to `Test6`. The script takes its case folders from its own folder, so a copy of it in another folder runs that folder's cases.
- `-Machine` is a short label of the computer (letters and digits, at most 12; default `local`). `-Attempt` is a whole number from 1 (default 1).
- The run is named after the case, the machine and the attempt, as in `Test1_B1`, unless `-RunName` gives another name. A name may hold letters, digits, `_` and `-` only. A name that begins with `_`, `a_test`, `new_test` or `c_test`, in capitals or not, is refused: these names mark closed run folders, which `show_runs.ps1` never opens.
- `-PrintOnly` prints a line of facts (the commit, the Python, whether `.env` is there and whether it is empty, whether `OPENAI_API_KEY` is in the window, and how many lines `git status --porcelain` prints), the root, the two lines, and which of them would run. It starts nothing and writes nothing. Begin with it. It refuses only an unknown argument, a parameter out of its form, a closed run name, `-StopAfter` given with `-SearchOnly`, and a case folder that does not stand, lacks a file or mixes the two forms ("The workbook form" below), so the script's other refusals, listed below, come only at the real start.
- `-StopAfter STAGE`, with one stage from `checks` to `dry_run`, makes a check run that ends at that stage, with no search. Where a check run with `-StopAfter dry_run` ends with exit 0, the script prints `the search can follow:` and under it the line that starts the search with `-SearchOnly`.
- `-SearchOnly` runs line 2 alone, into the run folder that line 1 made: give line 1's `-Case` and `-Machine`, and its `-Attempt` or `-RunName`.
- `-Py` names the Python to use (default: the clone's `.venv\Scripts\python.exe`).

The script runs line 1 (the chain, from the drawing to the dry run). Only where line 1 ends with exit 0 and no `-StopAfter` was given does it run line 2 (the search). It makes no retry of its own: "After a stop" below says what to do. The script never removes a marker and never ends a process. Its own exit code is that of the last of the two lines that ran, which the results page (below) never changes, and 2 where the conversion of the workbook form did not end with exit 0 or the script stopped while it ran.

It refuses to start, with one line that begins with `refused:` and says why, exit code 2 and nothing written, where:
- an argument is unknown, as a misspelt parameter (`unknown argument(s): ...`);
- a parameter is out of its form, or `-StopAfter` and `-SearchOnly` are both given;
- no case folder has that name, or the case folder lacks a file or mixes the two forms;
- the Python is missing;
- the window holds `PYTHONPATH` or a variable whose name begins with `S2S_`;
- no key file and no `OPENAI_API_KEY` are there (a `.env` of 0 bytes counts as none);
- without `-SearchOnly`, the run's folder, its results page or one of its console files exists already (in the workbook form also the folder `runs\RUNNAME.sheets` or its console file); with `-SearchOnly`, the run's folder does not exist (in the workbook form also where `runs\RUNNAME.sheets\sheet_conversion.json` does not stand);
- a path of the two lines, of the converter's line, of the Python or of a console file holds a double quote or a percent sign, or ends with a backslash;
- in a plain clone, the protected file `tools\hysys_probes\results\probe16_cs4_oracle.hsc` does not stand (in a git worktree the chain looks under the main checkout, and the script says so in one line);
- a marker file `logs\notes_*\HYSYS_IN_USE_*.md` stands under the root;
- git is missing, or the folder is not a git clone;
- the clone holds a change other than the protected file.

A refusal of the script is not a stop of the chain: fix what its line names, then start again. A marker file is the one exception: never delete it. While `show_runs.ps1` shows a run of this clone as running, wait for its end; otherwise open an issue in the repository.

## What the window shows

The window shows the script's own lines only. The chain's output goes to the console file. While a command runs, the script reads the run folder's own records and prints:
- a line when a stage starts, with its number of ten, its name and what it does, as in `[2/10 Sketch2Simulation Pipeline] Reading the drawing and building the first flowsheet...`;
- a line when the stage ends, with its exit code and how long it took, as in `[2/10 Sketch2Simulation Pipeline] done: exit 0 in 41m09s`. A stage whose child did not start shows `not started`. The stage `checks` shows no time: its line is `[1/10 checks] passed`, or `[1/10 checks] FAILED: ...` with the chain's exit code. After a failed answer check or freeze check (chain exit 3), that line names `runs\RUNNAME\answer_check.txt` and `runs\RUNNAME\freeze_check.txt`. Where only the audit follows it, the window shows `[1/10 checks] ended; its verdict follows after the audit`, and the verdict comes after the audit's line;
- while a stage other than the search runs for more than two minutes, a line every two minutes with the time so far, as in `[4/10 d0] still running, 2m00s so far`. The loop adds its round and part;
- while the search runs, a line at most every five minutes with the budgeted solves done so far of the 220, the phase and the time so far, as in `[9/10 search] 37 of 220 budgeted solves done, phase: COBYQA; 41 min so far`;
- after one Ctrl+C, `interrupted at STAGE: the build runs its audit and writes its records, then its last line; do not close this window`. The run then ends with `run RUNNAME: build interrupted at STAGE (no exit code); search not run` (for line 2: `search interrupted at STAGE (no exit code)`), and with `HYSYS and the marker may be left: check Task Manager and logs\notes_* before a new start; the script removes nothing`. Line 2 does not start after it. A Ctrl+C during the results page step (below) prints none of these lines: the script waits for the page command's end, then ends with line 2's closing lines and exit code, where a Ctrl+C during the conversion of the workbook form ends with exit 2;
- at the end, `level: LEVEL` from `level.json` (the highest level of `docs/optimization/sprint/RULES.md`, section 2.1, that the run reached) and, after line 2, `line 1 level: LEVEL` from `attempt_level.json`, each where its file stands. Then `run RUNNAME: build exit N; search exit N`, or `search not run` where line 2 did not run. With `-SearchOnly` that line begins `run RUNNAME: build not run (-SearchOnly)`.

The ten stages, in their order:
1. `checks`
2. `fork`
3. `basis`
4. `d0`
5. `loop`
6. `accept`
7. `export`
8. `dry_run`
9. `search`
10. `audit`

Line 1 ends with an audit of its own, shown as `[audit]`. The audit of line 2 is stage 10, `[10/10 audit]`.

The window and the table of `show_runs.ps1` name stage 2 `Sketch2Simulation Pipeline` and show the phase of the search by a word for each origin of the ledger (`Morris Screening` for `screening`, `Sobol' Sequence` for `init`, `COBYQA` for `backbone`, `Bayesian Optimisation` for `densify`, and `base` as `base`), while what one types for `-StopAfter`, the command of the chain that the window prints, the names inside a run folder and the chain's own notes keep the key `fork`.

In the window and in the table of `show_runs.ps1`, the script's own lines say `build` for what this page calls the chain, as in `build exit N`. The chain's own words keep the word chain: its reason behind `the build says: `, and the place `chain` in a line with `interrupted at chain`, which the records give for a Ctrl+C outside a stage's own child.

## Where the runs stand

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\case_studies\show_runs.ps1
```

For each folder under `runs` that holds `run_case_log.jsonl`, it prints its name and:
- the case;
- whether the run is in its chain or in its search (the table shows `build` or `search`);
- whether it is running;
- the last stage that its last command started, and since when;
- the stages that its last command has ended, with their exit codes (`checks` shows `passed` or `FAILED`, and a stage whose child did not start shows `not started`);
- the exits of its end rows, and the search's budgeted solves done so far of the 220, with the phase;
- whether `stop_record_public.json` stands, and the folders `search_stopped_N` that a search started again left (`stopped searches`);
- the run's `level` (from `level.json`) and, after line 2, `line 1 level` (from `attempt_level.json`), each where its file stands.

It writes nothing and starts nothing. `-Runs FOLDER` reads another runs folder. `-Name PATTERN` shows only the folders whose names fit it, as in `-Name Test1_*`. A closed run folder, whose name begins with `_`, `a_test`, `new_test` or `c_test`, is never shown or opened, also where `-Name` fits it. A `-Runs` that names one is refused with exit 2, as are a `-Runs` that names no folder (`no such folder`) and an unknown argument. Before the first run it prints `no run yet: the folder runs does not exist`, and where no folder fits, `no run folder`; both end with exit 0.

## Where the results go

Each run writes its folder `runs\RUNNAME`, which git ignores. The console files stand beside that folder: `runs\RUNNAME.console.txt` for line 1, `runs\RUNNAME.search.console.txt` for line 2, and `runs\RUNNAME.results.console.txt` for the results page (below). In the workbook form the converted files stand beside it too, in `runs\RUNNAME.sheets`, with the converter's console file `runs\RUNNAME.sheets.console.txt`. Where `-SearchOnly` starts again a search that stopped before it began, the chain first moves that search's records into `runs\RUNNAME\search_stopped_1` (then `_2`, and so on), and the new output follows in the same search console file.

After a line 2 that ended with exit 0, also with `-SearchOnly`, one more step writes a results page for a person: `runs\RUNNAME.results.html`, beside the run folder, whose files it only reads. Its output goes to `runs\RUNNAME.results.console.txt`, written new at each start of the step. Where the page is written, the window shows `results page: runs\RUNNAME.results.html` once, just above the closing lines (the levels and `run RUNNAME: ...`). The step does not start after a check run (`-StopAfter`) or after a line that failed or was interrupted. Where the run lacks what a page needs (`level.json` with the key `evidence.L3.search`, and in that search folder a `pareto_front.json` with at least one point that has a whole-number `eval_id` and three finite objectives in `metrics_verified`), the window shows no such line, and the step's console file says why. With `-SearchOnly` the page of an earlier search of the run may stand: the step replaces it where its command ends with exit 0, and leaves it as it was otherwise. The page step never changes the closing lines or the script's exit code, also where it fails or a Ctrl+C stops it. To build the page of a run by hand, start `.venv\Scripts\python.exe -m sketch2sim.optim.results_page --run runs\RUNNAME` from the root of the clone; `--out FILE` writes the page elsewhere, never inside the run folder. It ends with exit 0 where it wrote the page, 2 for a wrong argument, 3 where the run lacks what a page needs, 5 for an error of its own, and 130 after a Ctrl+C; its one line on standard output (none after a Ctrl+C) names the page, or what is wrong, never a value of the run.

## After a stop

Read the last lines of the console file. The chain's exit codes:
- 0: done: every stage and the audit ended with 0;
- 1: the chain broke off without its records (the window shows `[N/10 STAGE] ended without its record (build exit 1)` for the stage that ran, or a line that says that the command wrote no record);
- 2: refused before any stage;
- 3: a check failed (`answer_check.txt` or `freeze_check.txt` in the run folder says which); only the audit ran after it;
- 4: a stage stopped: `stop_record_public.json` in the run folder says why;
- 5: a HYSYS stage could not start: an `AspenHysys` process ran, the process check failed, or a marker file was there;
- 6: a new `AspenHysys` process was left open after a stage;
- 7: every stage ran, but the audit did not end with 0;
- 8: an error of the chain itself.

Check that no `AspenHysys` process runs and that no file `logs\notes_*\HYSYS_IN_USE_*.md` is left. If a marker file is left, do not delete it and start nothing more: open an issue in the repository.

A refusal by the chain itself shows as the chain's reason, `the build says: refused: ...`, and under it `refused by the build (exit 2); see the console file runs\RUNNAME.console.txt`. After exit 5 or 6, and after a Ctrl+C while a line runs, the script prints `HYSYS and the marker may be left: check Task Manager and logs\notes_* before a new start; the script removes nothing`.

Where line 2 does not end with exit 0 and the chain wrote its records (a refusal of the chain shows as above), the script first prints the note of the chain's last line, where there is one, word for word, as `the build's note: ...`. The note says whether a retry may follow. Where it, or another message of the code, says `ask Haochen`, open an issue in the repository. Then the script prints one of these:
- `the search stopped before it began (exit N): ...`, and under it the line that starts the search again, as in `powershell -NoProfile -ExecutionPolicy Bypass -File case_studies\run_case_study.ps1 -Case Test1 -Machine B -RunName Test1_B1 -SearchOnly`. It comes only where the search's child did not start and line 2 ended with an exit code. Run that line only once no `AspenHysys` process runs and no marker file is left;
- `no search row was written (build exit N); no retry in this run folder; see the build's note`;
- `the search ended with exit 0; the command ended with exit N (see the audit line above); no retry in this run folder`;
- `the search ran and stopped; no retry in this run folder`.

After a Ctrl+C in line 2, one of the last three comes, never the first.

Where it stands, `stop record: runs\RUNNAME\stop_record_public.json stands` follows. That file says why the search stopped.

After exit 2, 3, 6, 7 or 8 of line 1 or line 2 (`build exit N` or `search exit N` in the window's last line), start nothing more and open an issue in the repository, even where the window offers the `-SearchOnly` line. After a search that stopped before it began, use `-SearchOnly` (above). In every other case, start the case again with the next attempt (`-Attempt 2`, or a new `-RunName` where one was given).

## The two lines

With `CASE`, `RUNNAME` and `MACHINE` filled in, and paths from the root, the script runs these lines with its Python. Each line runs in the root, with `PYTHONPATH` set to the root for that command alone.

Line 1:

```
tools\sprint\run_case.py --kind development --case CASE --image case_studies\CASE\downloads\CASE.png --workbook case_studies\CASE\setting_CASE.xlsx --answers case_studies\CASE\answers.json --source-sheet case_studies\CASE\source.json --run-folder runs\RUNNAME --marker logs\notes_MACHINE\HYSYS_IN_USE_CS-MACHINE.md --deadline-min 460 --agents on --live-llm --cards basis,reviewer --free-rounds on --stop-after dry_run --solve-budget 220 --morris-r 4 --backbone-evals 24 --seed 1 --search-nets test
```

Where the case folder holds `reactions.json`, both lines end with `--reactions case_studies\CASE\reactions.json`. With `-StopAfter STAGE`, that stage stands in place of `dry_run`.

Line 2 is the same line with `--deadline-min 1800`, and with `--search-only` in place of `--stop-after dry_run`.

Every case runs with `--kind development`. By `--search-nets test`, its search line carries the four numbers that the project had fixed for the search line of a held-out test (a line with `--kind test`; `docs/optimization/sprint/ORIGIN.md` says what the held-out tests were): the two caps of the agent A4, which the search calls after a crash, a cluster of failed points or a base case that did not converge (`TEST_A4_CAPS`: its calls and its time), and the HYSYS session's restart pair (`SEARCH_RESTART`), both in `tools/sprint/run_case.py`.

## The workbook form

A case folder may give its inputs as workbooks in place of JSON files. The case folders here stay in the JSON form. The script tells the form by the files that stand, by their exact names:

- the JSON form: `answers.json`, `source.json` and `drawing.json` (and `reactions.json` where the case has reactions), and neither `case_CASE.xlsx` nor `source_CASE.xlsx`;
- the workbook form: `case_CASE.xlsx` in place of `answers.json` and `reactions.json`, and for the source either `source.json` with `drawing.json`, or `source_CASE.xlsx` in place of both. The settings workbook and the drawing stay as they are.

Any other mix is refused, with one line that names the files. Where two refusals apply, the script gives the first: a source workbook without a case workbook, then `answers.json` or `reactions.json` beside the case workbook, then the files of the source. A file whose name begins with `~$`, which Excel writes beside an open workbook, does not count.

In the workbook form the script first starts the converter, `python -m sketch2sim.optim.case_sheet case-to-json`, which writes the JSON files into the folder `runs\RUNNAME.sheets`. Its output goes to its own console file, `runs\RUNNAME.sheets.console.txt`. The window shows `[sheets] Converting the workbooks into the JSON files...`, then `[sheets] done: exit 0 in 0m02s`. At another exit code the window shows `[sheets] FAILED: exit N ...` and the converter's lines, which name the place, never a value, then `run RUNNAME: converter exit N; no line started`, and the script ends with exit 2. A Ctrl+C during the conversion stops the converter too, with exit 130, or with -1073741510 (0xC000013A) where the Ctrl+C comes before the converter's own handler; the script takes either code as its own stop. It waits for the converter's end, shows the same lines, then `run RUNNAME: this script stopped while the converter ran; converter exit N; no line started`, and ends with exit 2. After exit 0 the two lines take `--answers` from that folder, `--reactions` where the converter wrote `reactions.json`, and `--source-sheet` from that folder where the source came from `source_CASE.xlsx`. `-PrintOnly` prints the converter's line before line 1, the two lines without `--reactions`, and one line that says when they also take it.

With `-SearchOnly` nothing is converted. Line 2 takes the files that the conversion wrote for line 1, so `runs\RUNNAME.sheets` and its record `sheet_conversion.json` must stand. Where a workbook has changed since, the script says so in one line, and line 2 still takes the files of that folder.

A run in the workbook form is a development run and not a run of record (one of the project's own runs whose results are reported, started from the JSON folders here at one fixed commit; the runs of record were development runs as well, as every run of the script is), and its default name ends with `_xl`, as in `Test1_B1_xl`. `show_runs.ps1` shows it as any other run. The folder `runs\RUNNAME.sheets` holds no `run_case_log.jsonl`, so it is not listed.

## Sources

cs4's sources are listed in `docs/optimization/sprint/dev_cases/cs4/SOURCES.md`. cs4's files here are byte copies of the originals in that folder and of `images/cs4.png`. cs4's `drawing.json` names the original place `images/cs4.png`. The stage `checks` uses only the two SHA-256 values in it and never opens that path.

Stored cs4 files also stand among the unit tests' fixtures (`tests/optim/fixtures`) and the probes' results (`tools/hysys_probes/results`). The chain refuses a run whose flags name a file of the bench list (`docs/optimization/sprint/STRUCTURE.md`, section 10), and no code of a run names the other fixtures. One exception is stated there: the light gate hashes the two protected oracle cases before and after each HYSYS stage, and opens them for nothing else.
