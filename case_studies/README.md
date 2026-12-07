# Case studies

Seven case studies of the optimization layer:

- `cs4`, the development case, from the parent project's drawing;
- `Test1` to `Test6`.

Each case folder holds the inputs of one run in the sets' form, and nothing else. The folder holds no HYSYS file, no stored fork and no result of a run. Git keeps every file here byte for byte (`.gitattributes`, `case_studies/** -text`).

## The files of one case

| File | Read by |
| --- | --- |
| `downloads/CASE.png`, the drawing | `--image` |
| `setting_CASE.xlsx`, the settings workbook. Do not save it in Excel: each run records its SHA-256, and line 2 refuses a workbook that differs from line 1's. | `--workbook` |
| `answers.json`, the answer sheet | `--answers` |
| `source.json`, the source sheet | `--source-sheet` |
| `reactions.json` (in `cs4` only) | `--reactions` |
| `drawing.json` | the stage `checks`, which finds it beside the source sheet: it holds the SHA-256 of the drawing (under `images`) and of the source sheet (`source_sheet`, `sha256`) |

## Before the first run

1. Windows, Aspen HYSYS V11 (opened once by hand), and Python 3.13 and Git on the PATH.
2. A full clone made with git. A zip download does not run, because the commands need git. Clone into a short folder, as in `C:\s2s`. A long path can break a run on Windows.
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

4. The key file `.env` in the clone's top folder: one line `OPENAI_API_KEY=...` with your key, and no line that begins with `S2S_`. Git ignores this file. The two scripts here never open it; the Python code reads the key from it.
5. The protected file `tools\hysys_probes\results\probe16_cs4_oracle.hsc`. Git does not hold it, and without it every HYSYS stage refuses: the light gate hashes it before and after each HYSYS stage, as a guard that it stays unchanged, and never opens it as a HYSYS case. Before the first run, copy it there by hand from the authors. When it is missing, the stage `fork`, the first HYSYS stage, stops at once (chain exit 4), and the file `runs\RUNNAME\stage_fork.err.txt` holds the message `the protected case probe16_cs4_oracle.hsc is found 0 times`. Check it with `(Get-FileHash -Algorithm SHA256 tools\hysys_probes\results\probe16_cs4_oracle.hsc).Hash`. It must print `9D5EE289261ABE28EDBC5327F8CDDB3E477FE4BC6BD982B27445C8744636D048`. Nobody opens this file.
6. `git status --porcelain` prints one line only: `?? tools/hysys_probes/results/probe16_cs4_oracle.hsc`. Nothing at all means that the protected file is missing.

## Running one case

From the root of the clone, in Windows PowerShell 5.1:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\case_studies\run_case_study.ps1 -Case Test1 -Machine B
```

- `-Case` names a case folder: `cs4`, or `Test1` to `Test6`.
- `-Machine` is a short label of the computer (letters and digits, at most 12; default `local`). `-Attempt` is a whole number from 1 (default 1).
- The run is named after the case, the machine and the attempt, as in `Test1_B1`, unless `-RunName` gives another name. A name may hold letters, digits, `_` and `-` only, and a name that begins with `a_test`, `new_test`, `c_test` or `_` is refused.
- `-PrintOnly` prints the facts that the script checks and the two lines that it would run, and starts nothing. Begin with it. It refuses only a case folder that lacks a file, so the other refusals below come only at the real start.
- `-StopAfter STAGE`, with one stage from `checks` to `dry_run`, makes a check run that ends at that stage, with no search.
- `-SearchOnly` runs line 2 alone, into the run folder that line 1 made.
- `-Py` names the Python to use (default: the clone's `.venv\Scripts\python.exe`).

The script runs line 1 (the chain, from the drawing to the dry run). Only where line 1 ends with exit 0 and no `-StopAfter` was given does it run line 2 (the search). It makes no retry of its own: "After a stop" below says what to do. The script never removes a marker and never ends a process. Its own exit code is that of the last command that ran.

It refuses to start, with one line that says why, exit code 2 and nothing written, where:
- the case folder lacks a file;
- the Python is missing;
- the clone holds a change other than the protected file;
- the window holds `PYTHONPATH` or a variable whose name begins with `S2S_`;
- no key file and no `OPENAI_API_KEY` are there;
- without `-SearchOnly`, the run's folder or one of its console files exists already; with `-SearchOnly`, the run's folder does not exist.

A refusal of the script is not a stop of the chain: fix what its line names, then start again.

## What the window shows

While a command runs, the script reads the run folder's own records and prints:
- a line when a stage starts, with its number of ten, its name and what it does, as in `[2/10 fork] Reading the drawing and building the first flowsheet...`;
- a line when the stage ends, with its exit code and how long it took;
- while a stage runs for more than two minutes, a line every two minutes with the time so far;
- while the search runs, a line at most every five minutes with the budgeted solves done so far of the 220, the phase and the time so far, as in `[9/10 search] 37 of 220 budgeted solves done, phase: backbone; 41 min so far`;
- at the end, `run RUNNAME: chain exit N; search exit N` (or `search not run`).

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

Line 1 ends with an audit of its own, which is shown without a number.

## Where the runs stand

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\case_studies\show_runs.ps1
```

For each run folder under `runs`, it prints:
- the case;
- whether the run is in its chain or in its search;
- whether it is running;
- the stage it is in, and the stages that have ended with their exit codes;
- the exits of its end rows and the search's rows so far;
- whether a stop record stands in its folder, and the run's level where `level.json` exists.

It writes nothing and starts nothing. `-Runs FOLDER` and `-Name PATTERN` choose other run folders.

## Where the results go

Each run writes its folder `runs\RUNNAME`, which git ignores. The console files stand beside that folder: `runs\RUNNAME.console.txt` for line 1, and `runs\RUNNAME.search.console.txt` for line 2.

## After a stop

Read the last lines of the console file. The chain's exit codes:
- 0: done: every stage and the audit ended with 0;
- 2: refused before any stage;
- 3: a check failed, and no stage started;
- 4: a stage stopped: `stop_record_public.json` in the run folder says why;
- 5: a HYSYS stage could not start: an `AspenHysys` process ran, the process check failed, or a marker file was there;
- 6: a new `AspenHysys` process was left open after a stage;
- 7: every stage ran, but the audit did not end with 0;
- 8: an error of the chain itself.

Check that no `AspenHysys` process runs and that no file `logs\notes_*\HYSYS_IN_USE_*.md` is left. If a marker file is left, do not delete it and start nothing more: tell the authors.

Where line 2 ends with exit 4 or 5, the script says which of two things happened:
- the search stopped before it began: the same line with `-SearchOnly` starts it again;
- the search ran and stopped: `stop_record_public.json` in the run folder says why, and the script prints no line to start it again.

After exit 2, 3, 6 or 7 of the chain, start nothing more and tell the authors. After a search that stopped before it began, use `-SearchOnly` (above). In every other case, start the case again with the next attempt (`-Attempt 2`).

## The two lines

With `CASE`, `RUNNAME` and `MACHINE` filled in, and paths from the root, the script runs these lines with its Python.

Line 1:

```
tools\sprint\run_case.py --kind development --case CASE --image case_studies\CASE\downloads\CASE.png --workbook case_studies\CASE\setting_CASE.xlsx --answers case_studies\CASE\answers.json --source-sheet case_studies\CASE\source.json --run-folder runs\RUNNAME --marker logs\notes_MACHINE\HYSYS_IN_USE_CS-MACHINE.md --deadline-min 460 --agents on --live-llm --cards basis,reviewer --free-rounds on --stop-after dry_run --solve-budget 220 --morris-r 4 --backbone-evals 24 --seed 1 --search-nets test
```

Where the case folder holds `reactions.json`, the line also carries `--reactions case_studies\CASE\reactions.json`. With `-StopAfter STAGE`, that stage stands in place of `dry_run`.

Line 2 is the same line with `--deadline-min 1800`, and with `--search-only` in place of `--stop-after dry_run`.

Every case runs with `--kind development`. By `--search-nets test`, its search line carries the four numbers of a test's search line: A4's two caps (`TEST_A4_CAPS`) and the HYSYS session's restart pair (`SEARCH_RESTART`), both in `tools/sprint/run_case.py`.

## Sources

cs4's sources are listed in `docs/optimization/sprint/dev_cases/cs4/SOURCES.md`. cs4's files here are byte copies of the originals in that folder and of `images/cs4.png`. cs4's `drawing.json` names the original place `images/cs4.png`. The stage `checks` uses only the two SHA-256 values in it and never opens that path.

Stored cs4 files also stand among the unit tests' fixtures (`tests/optim/fixtures`) and the probes' results (`tools/hysys_probes/results`). The chain refuses a run whose flags name a file of the bench list (`docs/optimization/sprint/STRUCTURE.md`, section 10), and no code of a run names the other fixtures. One exception is stated there: the light gate hashes the two protected oracle cases before and after each HYSYS stage, and opens them for nothing else.
