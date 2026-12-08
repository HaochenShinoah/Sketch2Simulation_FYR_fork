# Sketch2Simulation (OpenAI API fork)

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Sketch2Simulation converts a process sketch image into an executable Aspen HYSYS Python script through a multi-agent pipeline (Bahamdan, Pajak, Hedengren, del Rio Chanona, *Sketch2Simulation: Automating Flowsheet Generation via Multi Agent Large Language Models*, arXiv:2603.24629, 2026).

This fork of [OptiMaL-PSE-Lab/Sketch2Simulation](https://github.com/OptiMaL-PSE-Lab/Sketch2Simulation) differs from the original in three ways:

1. **Every model call goes through the OpenAI API.** The original mixed Ollama-cloud (Gemini 3 Flash) with locally served Qwen models and a local sentence-transformer for retrieval. Here one client layer (`sketch2sim/llm.py`) serves all seven agents and the RAG embeddings, so the pipeline runs on an ordinary laptop with an API key and no GPU.
2. **The two agent instruction files are included.** `instantiation_instructions_simple_v5.txt` and `configuration_instructions_simple_v5.txt` were withheld from the original release; this fork ships recreated versions (see [Instruction files](#instruction-files) for how they were built and what is and is not verified).
3. **An optimization layer is added** (`sketch2sim/optim/`). It takes a process drawing and a user sheet. LLM agents complete a base case in Aspen HYSYS from them, and code checks every answer of an agent. After a first stage that checks the inputs, the pipeline of the original project reads the drawing and builds the first flowsheet. A search then works on the accepted base case, in four phases that the window of a run names Morris Screening, Sobol' Sequence, COBYQA and Bayesian Optimisation. A run returns a front of designs over CapEx, OpEx and CO2e, with a report.

---

## What you need

- Windows, with a licensed Aspen HYSYS V11 that has been opened once by hand.
- Python 3.13 and Git on the PATH.
- An OpenAI API key, in a key file `.env` (below).

## Before the first run

1. A full clone made with git. A zip download does not run, because the run script needs git. Clone into a short folder, as in `C:\s2s`. A long path can break a run on Windows, which allows 259 characters in a path: the longest path in the clone has 77 characters below the clone's folder, so that folder's own path may have at most 180. In Windows PowerShell:

   ```powershell
   git clone https://github.com/HaochenShinoah/Sketch2Simulation_FYR_fork.git C:\s2s
   cd C:\s2s
   ```

2. The environment, in the clone's top folder:

   ```powershell
   py -3.13 -m venv .venv
   .venv\Scripts\python.exe -m pip install -r docs\optimization\sprint\setup\requirements_machine_A.txt
   .venv\Scripts\python.exe -m pip install --no-deps -e .
   ```

   Then this line must print `ok`:

   ```powershell
   .venv\Scripts\python.exe -c "import sketch2sim, torch, botorch, scipy, SALib, win32com.client; print('ok')"
   ```

   The install file also installs pytest, ruff and the notebook's kernel.

3. The key file `.env` in the clone's top folder: one line `OPENAI_API_KEY=...` with your key, and no line that begins with `S2S_`. Git ignores this file. The two scripts of the folder `case` never open it, so its lines are yours to check: the run script reads only whether the file stands and how long it is. The Python code reads the key from it. A `.env` of 0 bytes counts as none, and the facts of `-PrintOnly` then say `.env at the root: empty`. The PowerShell window sets neither `PYTHONPATH` nor a variable whose name begins with `S2S_`: the run script refuses both.
4. The protected file `tools\hysys_probes\results\probe16_cs4_oracle.hsc` is in the repository, one of the two bench files that "The cases of this repository" below describes. A run refuses if it is missing: the run script refuses to start in a plain clone, before any stage (`-PrintOnly` does not ask for it). Line 1 started by hand without it stops at once at the stage `fork`, the first HYSYS stage (chain exit 4), and the file `runs\RUNNAME\stage_fork.err.txt` holds the message `the protected case probe16_cs4_oracle.hsc is found 0 times`. Check it with `(Get-FileHash -Algorithm SHA256 tools\hysys_probes\results\probe16_cs4_oracle.hsc).Hash`. It must print `9D5EE289261ABE28EDBC5327F8CDDB3E477FE4BC6BD982B27445C8744636D048`. Never open it in HYSYS.
5. `git status --porcelain` prints nothing.

## Running a case

A run is one start of the run script for one case. The script first converts the two workbooks of the case into JSON files ("What the conversion writes, and where" below), then starts two command lines, one after the other. Line 1, the chain, builds and accepts a base case from the drawing, in the stages from `checks` to `dry_run`. Line 2, the search, the optimization itself, starts only where line 1 has ended with exit 0 and no `-StopAfter` was given. From the clone's top folder, in Windows PowerShell 5.1:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\case\run_case_study.ps1 -Case Test1 -Machine B
```

- `-Case` names a case folder of the folder `case`: `cs4`, `Test1` to `Test6`, or a case of your own ("A new case" below). The script takes its case folders from its own folder, so a copy of it in another folder runs that folder's cases.
- `-Machine` is a short label of the computer, letters and digits, at most 12 (default `local`); the `B` of the examples is only such a label. `-Attempt` is a whole number from 1 (default 1).
- The run is named after the case, the machine and the attempt, with `_xl` at the end, as in `Test1_B1_xl`, unless `-RunName` gives another name, which is taken as it is. A name may hold letters, digits, `_` and `-` only. A name that begins with `_`, `a_test`, `new_test` or `c_test`, in capitals or not, is refused: these names mark closed run folders, which `show_runs.ps1` never opens.
- `-PrintOnly` prints a line of facts (the commit, the Python, whether `.env` is there and whether it is empty, whether `OPENAI_API_KEY` is in the window, and how many lines `git status --porcelain` prints), the root, the converter's line, the two lines without `--reactions` and one line that says when they also take it, and which of them would run. It starts nothing and writes nothing. Begin with it. It refuses only an unknown argument, a parameter out of its form, a closed run name, `-StopAfter` given with `-SearchOnly`, and a case folder that does not stand, lacks a file or mixes the two forms (below), so the script's other refusals, listed below, come only at the real start.
- `-StopAfter STAGE`, with one stage from `checks` to `dry_run`, makes a check run that ends at that stage, with no search. Where a check run with `-StopAfter dry_run` ends with exit 0, the script prints `the search can follow:` and under it the line that starts the search with `-SearchOnly`.
- `-SearchOnly` runs line 2 alone, into the run folder that line 1 made: give line 1's `-Case` and `-Machine`, and its `-Attempt` or `-RunName`. Nothing is converted: line 2 takes the files that the conversion wrote for line 1, so `runs\RUNNAME.sheets` and its record `sheet_conversion.json` must stand. Where a workbook has changed since, the script says so in one line, and line 2 still takes the files of that folder.
- `-Py` names the Python to use (default: the clone's `.venv\Scripts\python.exe`).

The script makes no retry of its own: "After a stop" below says what to do. It never removes a marker and never ends a process. Its own exit code is that of the last of the two lines that ran, which the results page (below) never changes, and 2 where the conversion did not end with exit 0 or the script stopped while it ran.

A case folder gives its inputs in one of two forms, which the script tells by the exact names of the files that stand. The workbook form, that of every case here: the case workbook `case_CASE.xlsx` in place of `answers.json` and `reactions.json`, and for the source either the source workbook `source_CASE.xlsx` or `source.json` with `drawing.json`. The script also takes a case in the JSON form, with `answers.json`, `source.json` and `drawing.json` (and `reactions.json` where the case has reactions) and neither workbook: such a case needs no conversion, its lines take the JSON files from the case folder, and its default run name has no `_xl`. This tree holds no case in that form. The seven runs of record, the project's own runs whose results are reported, were made from JSON files of the same content as the workbooks here, but for the drawing's file name ("Limits" below), at the commit `9f6b2e6` of the project's history. Any other mix of files is refused, with one line that names the files. Where two refusals apply, the script gives the first: a source workbook without a case workbook, then `answers.json` or `reactions.json` beside the case workbook, then the files of the source. A file whose name begins with `~$`, which Excel writes beside an open workbook, does not count.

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

### What the window shows

The window shows the script's own lines only. The output of the converter and of the chain goes to the console files ("Where the results go" below).

The conversion comes first. The window shows `[sheets] Converting the workbooks into the JSON files...`, then `[sheets] done: exit 0 in 0m02s`. At another exit code it shows `[sheets] FAILED: exit N ...` and the converter's lines, which name the place, never a value, then `run RUNNAME: converter exit N; no line started`, and the script ends with exit 2. A Ctrl+C during the conversion stops the converter too, with exit 130, or with -1073741510 (0xC000013A) where the Ctrl+C comes before the converter's own handler; the script takes either code as its own stop. It waits for the converter's end, shows the same lines, then `run RUNNAME: this script stopped while the converter ran; converter exit N; no line started`, and ends with exit 2.

While a command runs, the script reads the run folder's own records and prints:
- a line when a stage starts, with its number of ten, its name and what it does, as in `[2/10 Sketch2Simulation Pipeline] Reading the drawing and building the first flowsheet...`;
- a line when the stage ends, with its exit code and how long it took, as in `[2/10 Sketch2Simulation Pipeline] done: exit 0 in 41m09s`. A stage whose child did not start shows `not started`. The stage `checks` shows no time: its line is `[1/10 checks] passed`, or `[1/10 checks] FAILED: ...` with the chain's exit code. After a failed answer check or freeze check (chain exit 3), that line names `runs\RUNNAME\answer_check.txt` and `runs\RUNNAME\freeze_check.txt`. Where only the audit follows it, the window shows `[1/10 checks] ended; its verdict follows after the audit`, and the verdict comes after the audit's line;
- while a stage other than the search runs for more than two minutes, a line every two minutes with the time so far, as in `[4/10 d0] still running, 2m00s so far`. The loop adds its round and part;
- while the search runs, a line at most every five minutes with the budgeted solves done so far of the 220, the phase of the newest solve and the time so far, as in `[9/10 search] 37 of 220 budgeted solves done, phase: COBYQA; 41 min so far`;
- after one Ctrl+C, `interrupted at STAGE: the build runs its audit and writes its records, then its last line; do not close this window`. The run then ends with `run RUNNAME: build interrupted at STAGE (no exit code); search not run` (for line 2: `search interrupted at STAGE (no exit code)`), and with `HYSYS and the marker may be left: check Task Manager and logs\notes_* before a new start; the script removes nothing`. Line 2 does not start after it. A Ctrl+C during the results page step (below) prints none of these lines: the script waits for the page command's end, then ends with line 2's closing lines and exit code;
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

### Where the runs stand

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\case\show_runs.ps1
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

It writes nothing and starts nothing. `-Runs FOLDER` reads another runs folder. `-Name PATTERN` shows only the folders whose names fit it, as in `-Name Test1_*`. A closed run folder, whose name begins with `_`, `a_test`, `new_test` or `c_test`, is never shown or opened, also where `-Name` fits it. A `-Runs` that names one is refused with exit 2, as are a `-Runs` that names no folder (`no such folder`) and an unknown argument. Before the first run it prints `no run yet: the folder runs does not exist`, and where no folder fits, `no run folder`; both end with exit 0. The folder `runs\RUNNAME.sheets` holds no `run_case_log.jsonl`, so it is not listed.

### Where the results go

Each run writes its folder `runs\RUNNAME` in the clone's top folder, which git ignores. The console files stand beside that folder: `runs\RUNNAME.console.txt` for line 1, `runs\RUNNAME.search.console.txt` for line 2, and `runs\RUNNAME.results.console.txt` for the results page (below). The converted files stand beside it too, in `runs\RUNNAME.sheets`, with the converter's console file `runs\RUNNAME.sheets.console.txt`. Where `-SearchOnly` starts again a search that stopped before it began, the chain first moves that search's records into `runs\RUNNAME\search_stopped_1` (then `_2`, and so on), and the new output follows in the same search console file.

After a line 2 that ended with exit 0, also with `-SearchOnly`, one more step writes a results page for a person: `runs\RUNNAME.results.html` (as `runs\Test1_B1_xl.results.html`), beside the run folder, whose files it only reads. Its output goes to `runs\RUNNAME.results.console.txt`, written new at each start of the step. Where the page is written, the window shows `results page: runs\RUNNAME.results.html` once, just above the closing lines (the levels and `run RUNNAME: ...`). The step does not start after a check run (`-StopAfter`) or after a line that failed or was interrupted. Where the run lacks what a page needs (`level.json` with the key `evidence.L3.search`, and in that search folder a `pareto_front.json` with at least one point that has a whole-number `eval_id` and three finite objectives in `metrics_verified`), the window shows no such line, and the step's console file says why. With `-SearchOnly` the page of an earlier search of the run may stand: the step replaces it where its command ends with exit 0, and leaves it as it was otherwise. The page step never changes the closing lines or the script's exit code, also where it fails or a Ctrl+C stops it. To build the page of a run by hand, from the root of the clone:

```powershell
.venv\Scripts\python.exe -m sketch2sim.optim.results_page --run runs\RUNNAME
```

`--out FILE` writes the page elsewhere, never inside the run folder. The command ends with exit 0 where it wrote the page, 2 for a wrong argument, 3 where the run lacks what a page needs, 5 for an error of its own, and 130 after a Ctrl+C; its one line on standard output (none after a Ctrl+C) names the page, or what is wrong, never a value of the run.

[READING_A_RUN.md](docs/optimization/sprint/READING_A_RUN.md) is a guide to reading a run.

### After a stop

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
- `the search stopped before it began (exit N): ...`, and under it the line that starts the search again, as in `powershell -NoProfile -ExecutionPolicy Bypass -File case\run_case_study.ps1 -Case Test1 -Machine B -RunName Test1_B1_xl -SearchOnly`. It comes only where the search's child did not start and line 2 ended with an exit code. Run that line only once no `AspenHysys` process runs and no marker file is left;
- `no search row was written (build exit N); no retry in this run folder; see the build's note`;
- `the search ended with exit 0; the command ended with exit N (see the audit line above); no retry in this run folder`;
- `the search ran and stopped; no retry in this run folder`.

After a Ctrl+C in line 2, one of the last three comes, never the first.

Where it stands, `stop record: runs\RUNNAME\stop_record_public.json stands` follows. That file says why the search stopped.

After exit 2, 3, 6, 7 or 8 of line 1 or line 2 (`build exit N` or `search exit N` in the window's last line), start nothing more and open an issue in the repository, even where the window offers the `-SearchOnly` line. After a search that stopped before it began, use `-SearchOnly` (above). In every other case, start the case again with the next attempt (`-Attempt 2`, or a new `-RunName` where one was given).

### The two lines

With `CASE`, `RUNNAME` and `MACHINE` filled in, and paths from the root, the script runs these lines with its Python. Each line runs in the root, with `PYTHONPATH` set to the root for that command alone.

The converter's line, before line 1:

```
-m sketch2sim.optim.case_sheet case-to-json --case-workbook case\CASE\case_CASE.xlsx --out runs\RUNNAME.sheets --source-workbook case\CASE\source_CASE.xlsx --image case\CASE\CASE.png
```

Line 1:

```
tools\sprint\run_case.py --kind development --case CASE --image case\CASE\CASE.png --workbook case\CASE\setting_CASE.xlsx --answers runs\RUNNAME.sheets\answers.json --source-sheet runs\RUNNAME.sheets\source.json --run-folder runs\RUNNAME --marker logs\notes_MACHINE\HYSYS_IN_USE_CS-MACHINE.md --deadline-min 460 --agents on --live-llm --cards basis,reviewer --free-rounds on --stop-after dry_run --solve-budget 220 --morris-r 4 --backbone-evals 24 --seed 1 --search-nets test
```

Where the conversion wrote `reactions.json`, both lines end with `--reactions runs\RUNNAME.sheets\reactions.json`. With `-StopAfter STAGE`, that stage stands in place of `dry_run`. Where `source.json` and `drawing.json` stand beside the case workbook in place of the source workbook, the converter's line takes `--source-sheet case\CASE\source.json` in place of `--source-workbook` and `--image`, and line 1 takes that `source.json` too.

Line 2 is the same line with `--deadline-min 1800`, and with `--search-only` in place of `--stop-after dry_run`.

By `--search-nets test`, the search line of every case carries the four numbers that the project had fixed for the search line of a held-out test (a line with `--kind test`; `docs/optimization/sprint/ORIGIN.md` says what the held-out tests were): the two caps of the agent A4, which the search calls after a crash, a cluster of failed points or a base case that did not converge (`TEST_A4_CAPS`: its calls and its time), and the HYSYS session's restart pair (`SEARCH_RESTART`), both in `tools/sprint/run_case.py`.

## The case folder

### The files of one case

Each case folder of `case` holds the inputs of one run, and nothing else: no HYSYS file, no stored output of the stage `fork` and no result of a run. Git keeps every file of `case` byte for byte (`.gitattributes`, `case/** -text`). A case folder holds four files:

| File | What it is |
| --- | --- |
| `CASE.png`, the drawing | the process drawing, which the chain reads (`--image`) |
| `setting_CASE.xlsx`, the settings workbook | the settings of the run ("The settings workbook" below), which the chain reads (`--workbook`). Do not save the settings workbooks of the seven cases in Excel: a test holds cs4's equal to its original, and each run records the workbook's SHA-256, so line 2 refuses a workbook that differs from line 1's. A new case makes its own ("A new case", step 3). |
| `case_CASE.xlsx`, the case workbook | the answer sheet (`answers.json`), and the reactions (`reactions.json`) where the case has them (`cs4` alone) |
| `source_CASE.xlsx`, the source workbook | the source sheet (`source.json`), with the case label, the image's file name and the image's SHA-256 of the drawing record (`drawing.json`) |

In `cs4`, `case_cs4.xlsx` becomes `answers.json` and `reactions.json`, and `source_cs4.xlsx` becomes `source.json` and, with the image, `drawing.json` ("What the conversion writes, and where" below). `setting_cs4.xlsx` and `cs4.png` go to the run as they are. [ANSWERS_FORMAT.md](docs/optimization/sprint/ANSWERS_FORMAT.md) gives the format of the answer and source sheets.

What the JSON files are, as the chain's code (`tools/sprint/run_case.py`) and the case `cs4` show them:

- `answers.json` is the user's sheet of specifications: the components, the product and its purity, and the values of the feeds and of the units that the problem text sets. Each entry names its source: `drawing` or `answer`, with the id of a line of `source.json` in `source_ref`, or `DEFAULT`, with a rule of the code. It is an input of the run, not a list of expected results. In `cs4` the property package stands there as `not given`: an agent chooses it. The answer check of the stage `checks` refuses an entry whose quantity is kept for comparison (`duty`, `power`, `reflux`, `boil_up`, `other`), and a flow or a composition that is not a feed's (check 3 of `docs/optimization/sprint/ANSWERS_FORMAT.md`).
- `source.json` keeps what the publication prints: its citation, and one line per printed value, with an id, a place, a quantity, a value, a unit and a class. The class says what may reach a stage. A line classed `specification` is one that `answers.json` may take: the answer check holds each entry equal to the line that it names (checks 2 and 4). A line classed `comparison only` never reaches a stage: the answer check refuses an entry that names such a line or repeats it (check 3), and the prompt audit (below) looks for its value in every prompt. One line at most is classed `production target`, the printed flow of the target product: the answer check refuses an entry that names or repeats it (check 3), the run takes its production target from the settings workbook, and the prompt audit looks for its value in every prompt. In the source sheets of `Test1` to `Test6` some lines were changed or added after the six sets were opened to the build sessions on 6 December 2026, about 15:59 UTC (`docs/optimization/sprint/ORIGIN.md`, 3.3, lists the kinds of change).
- The chain never passes `source.json` itself to a stage. In `tools/sprint/run_case.py`, `Chain.command` stops the run with the error `the source sheet would be passed to a child` where the command line of a stage would name the sheet, and the sheet is never copied into the run folder. Only two parts of the chain itself read it: the answer check (`answer_check.txt` in the run folder) and the prompt audit (`prompt_audit.txt`).
- The prompt audit searches every prompt that the run logged (the strings of each `llm_calls.jsonl` and the transcript of each agent record) and the fork's script (the script that the stage `fork` writes, `fork\outputs\*.py` in the run folder) for each value of a line classed `comparison only` or `production target`, also in its other units and forms, and for each provenance text and citation of the sheet files. It names a hit by the line's id, never by its value. Some hits bear a mark that the file explains, as `also a value of the sheet` where the number is also the value of a `specification` line, which the user gives. The result rests on the hits that bear no mark.
- `drawing.json` holds the SHA-256 of the drawing (under `images`) and of `source.json` (`source_sheet`, `sha256`). The stage `checks` finds it beside the source sheet and compares both with the files of the run.

The package's own commands wrote the two workbooks of each case here, never by hand ("From JSON files to workbooks" below). The cell `source_sheet_sha256` of each case workbook is empty: the conversion fills it with the SHA-256 of the source file that it writes. The cell `image_sha256` of each source workbook here is typed, and the conversion checks it against the image. A SHA-256 in either cell is written as 64 hexadecimal digits in lower-case letters, as the cell's note says. The conversion compares a typed hash exactly, so it refuses the same digits in upper-case letters (exit 3).

### What the conversion writes, and where

At the real start, before line 1, the script converts the two workbooks with `case-to-json` into the folder `runs\RUNNAME.sheets`; the converter's line, and the files that the two lines then take from that folder, stand in "The two lines" above. The conversion writes, in this order:

- `source.json`;
- `answers.json`, its pin `source_sheet_sha256` filled with the SHA-256 of that `source.json`;
- `reactions.json`, where the case workbook holds a reaction;
- `drawing.json`, with the case, the source file and its SHA-256, and the image's file name and its SHA-256;
- the record `sheet_conversion.json`, with the SHA-256 of each workbook, of the image and of each file written.

"What the window shows" above says what the window shows while the conversion runs, after a failed one and after a Ctrl+C, and "Where the results go" where the converter's console file stands.

### A new case

1. Make the case folder `case\CASE` beside the seven, where `CASE` is the case label: a short label of letters and digits (`_` and `-` are also taken), beginning with a letter or a digit, of at most 64 characters, since the chain takes no longer label (`CASE_LABEL` in `tools/sprint/run_case.py`).
2. Write the two empty workbooks, from the root of the clone, with the environment of "Before the first run":

   ```powershell
   .venv\Scripts\python.exe -m sketch2sim.optim.case_sheet new case\CASE\case_CASE.xlsx
   .venv\Scripts\python.exe -m sketch2sim.optim.case_sheet source-new case\CASE\source_CASE.xlsx
   ```

3. Put the drawing as `CASE.png` into the case folder. Make the settings workbook `setting_CASE.xlsx` from the template that the repository ships, fill its sheet `run` (`run_name` first, then `production_target` with its unit, `t/y` or `kg/h`, `product_name`, `purity_min` where the case sets one, and `operating_hours`) and the rows of `utilities`, `prices` and `economics` only where the published text prints a value for the case, save it, and check it:

   ```powershell
   .venv\Scripts\python.exe -m sketch2sim.optim.settings new case\CASE\setting_CASE.xlsx
   .venv\Scripts\python.exe -m sketch2sim.optim.settings check case\CASE\setting_CASE.xlsx
   ```

   `new` refuses a file that stands already. "The settings workbook" below, and section 1 of `docs/optimization/sprint/USER_SHEET.md`, say what this workbook holds. It is yours: save it in Excel while you fill it. Once a run has started, leave it as it is: the table of "The files of one case" says why.
4. Fill the source workbook first. Each header cell has a note: point at the cell to read it. In sheet `source`, type the case label into the cell `case`, the source into `citation`, and `CASE.png` into `image_file`. Leave `image_sha256` empty: the conversion fills it with the image's SHA-256 (a typed one is 64 hexadecimal digits in lower-case letters). In sheet `lines`, one line of the source per row, each with an id of its own: type `p01` in the first row and drag it down, and Excel counts on. A value made of parts (a composition or a list) goes into sheet `parts`, one row per part. Sheet `not_given` records what the source does not give.
5. Fill the case workbook. Its sheets, in their order: `case`, one row: the case label in `case` (the same as in the source workbook: the conversion refuses two workbooks that name different cases), `answers_version` 1, `status` `draft` (or `confirmed`, once the user has confirmed each value), and `package` `not given`, since the agent chooses the property package (section 3 of `docs/optimization/sprint/USER_SHEET.md` lists what no file that a stage reads may hold, the property package, a column's stage count and its feed stage among them; but the case `Test2` gives the last two, as `docs/optimization/sprint/ORIGIN.md`, 3.3, says); `reactions_version` only where the case has reactions; leave `source_sheet_sha256` empty. `components`: one component per row, by its HYSYS library name. `product`: the product stream's label on the drawing, its component, and its purity as a mole fraction. `values`: one answer entry per row, the feed values and the values that a row of `columns` names. `compositions`: the fractions of each composition, one row per component. `columns`: one distillation column per row, where the drawing has one, with `stages` and `feed_stage` `not given`. `answers_to_questions`: assisted answers only, after a failed run, from version 2; leave it empty at first. The seven sheets from `reactions` to `limits` hold the reactions and the limits on a unit, only where the drawing has a reactor (of the seven cases here, `cs4` alone). Each header cell has a note, and `docs/optimization/sprint/USER_SHEET.md` says what a case may hold and where each value must come from. In an entry whose source is `drawing` or `answer`, the cell `source_ref` names the id of the source's line (for the package and the purity, the cells `package_source_ref` and `purity_source_ref`). Left empty, such a cell is filled by the conversion with the id of the one line that has the entry's quantity, value, unit, bases and place, and the conversion stops where no line or more than one line has them.
6. Check the case workbook alone, then both workbooks together by the conversion into a new folder of your own. The command makes the folder, and it refuses a file of its names that stands there already, so give each check a new folder, or delete the old one first:

   ```powershell
   .venv\Scripts\python.exe -m sketch2sim.optim.case_sheet check case\CASE\case_CASE.xlsx
   .venv\Scripts\python.exe -m sketch2sim.optim.case_sheet case-to-json --case-workbook case\CASE\case_CASE.xlsx --source-workbook case\CASE\source_CASE.xlsx --image case\CASE\CASE.png --out runs\CASE_check
   ```

   Exit 0 means that the two workbooks convert and that the loaders accept the JSON files written: the loaders are the code that reads a JSON file of a case (`answers.json`, `source.json`, `reactions.json`) and checks it against its format before a stage uses it. The chain's own answer check comes later, at the first stage of a run (`checks`). At any other exit the command prints one line for each problem ("Exit codes and output lines" below).
7. Commit the files of the case folder, added by name, before the first run ("Limits" below).

### Exit codes and output lines

Each command of the package, `python -m sketch2sim.optim.case_sheet COMMAND`, ends with one of these exit codes:

| Exit | Meaning |
| --- | --- |
| 0 | done |
| 2 | a usage error: the command or a flag is missing, unknown, or not allowed with another; the command prints its usage and the line `{"code": "usage"}` |
| 3 | refused: a problem of an input file, of a path, of a workbook or of a loader, one line for each; the command leaves no file written |
| 4 | the contents differ (`roundtrip`, `compare` and `source-compare`) |
| 5 | an error of the converter itself: the line `{"code": "internal"}`; for `self-check`, one line `self_check` for each check that fails |
| 6 | equal in every value, but the keys of an object stand in another order than in the file compared (lines `key_order`); `from-json` and `source-from-json` have written the workbook all the same |
| 7 | equal in every value that the code reads, but the empty list of limits of a reactions file is written in the other form (a line `absent_key`); `from-json` has written the workbook all the same |
| 130 | stopped by Ctrl+C; the command removes what it had written |

Each line of the output is one JSON object. It names the problem by a code word and its place, never a value. For example, `check` prints this line for a made-up case workbook whose cell `status` holds a word that is not in its list:

```text
{"code": "not_in_list", "sheet": "case", "cell": "D2", "rule": "a cell with a list holds one of the words of its list, which are the formats' words"}
```

`code` names the kind of problem. `sheet` and `cell` give its place in a workbook; for a missing column, `sheet` and, in `where`, the column's name. Any other place is given by `file`, the role of a file (as `source_workbook` or `image`), and by `where`: a key path inside the file; the word `file` for the whole file, or `loader` where a loader stops with an error other than its own refusal; the role of a path of the command line (as `dest`, the workbook to write, or `out`, the folder of `case-to-json`); the name of a file that the command writes, where it stands already (as `answers.json`); or the flag `image_file`. A line of a loader's refusal may also give `loader_code`, the loader's own word for the problem. `rule` gives the rule that the place breaks, where the line has one.

### From JSON files to workbooks

A case that stands as JSON files is written into the two workbooks by these commands of the package, from the root of the clone, where `FOLDER` holds the JSON files of the case and `CASE` is its label:

```powershell
.venv\Scripts\python.exe -m sketch2sim.optim.case_sheet from-json --answers FOLDER\answers.json --empty-pin case\CASE\case_CASE.xlsx
.venv\Scripts\python.exe -m sketch2sim.optim.case_sheet source-from-json --source FOLDER\source.json --drawing FOLDER\drawing.json --image-file CASE.png case\CASE\source_CASE.xlsx
```

Where the case has reactions, the first command also takes `--reactions FOLDER\reactions.json` (before `--empty-pin`). `--empty-pin` leaves the cell `source_sheet_sha256` empty, so that the conversion fills it; `--image-file` gives the text of the cell `image_file` in place of the drawing record's. Each command refuses a workbook that stands already (exit 3). `from-json` also takes a record file, `--record FILE`; the workbook is the same without it. Each workbook is then compared with the files that it came from:

```powershell
.venv\Scripts\python.exe -m sketch2sim.optim.case_sheet compare --workbook case\CASE\case_CASE.xlsx --answers FOLDER\answers.json --empty-pin
.venv\Scripts\python.exe -m sketch2sim.optim.case_sheet source-compare --workbook case\CASE\source_CASE.xlsx --source FOLDER\source.json --drawing FOLDER\drawing.json
```

Where the case has reactions, `compare` also takes `--reactions FOLDER\reactions.json`. With `--empty-pin`, `compare` leaves the pin out and says so in one line (`not_compared`).

The workbooks of the seven cases here were written by these commands from the JSON files of the project's history, and the source workbooks were written again with `--image-file CASE.png` when the drawings were put beside them. `from-json` ended with exit 0 for all seven cases, `source-from-json` with exit 0 for `cs4` and with exit 6 for `Test1` to `Test6`, for the reason of the item on the order of keys in "Limits", and `compare` with exit 0 for all seven; for `source-compare`, see "Limits".

### Filter, do not sort

The sheets `lines`, `parts` and `not_given` of a source workbook carry an auto filter, and `lines` keeps `id`, `quantity`, `kind` and `label` in view. Filter to find rows; do not sort.

- Clear every filter (Data, Clear) before you save. A row that a filter hides is a hidden row, and the converter refuses a hidden row (exit 3).
- A sort of `lines` or `not_given` changes the order of the lines in the converted file, and a compare with the JSON files that the workbook came from (`source-compare`) then ends with exit 4. A sort of `parts` changes the order of an object's keys where it moves a key of the object before another, and the compare then ends with exit 6 (exit 0 where it moves none). The run reads the lines by their id, so a sort changes no value.
- A sort by id does not bring back the order. If you sorted by mistake, close the workbook without saving.

### Limits

- The record check `record_check` is a check that the project wrote for an older definition of a run of record: among other things, it reads each input of a run from git at the run's commit and checks that it is the file that git holds there. It is not changed for runs from workbooks. No run of the run script passes it, in either form, and the seven runs that the project reports do not pass it either (`docs/optimization/sprint/ORIGIN.md`, section 5, item 9).
- A converted file is equal by value to the JSON file that its workbook was written from, not a byte copy. Every file that the converter writes has one layout (indent 2, ASCII, one line feed at the end, a fixed key order), and the same workbooks give the same bytes on every conversion.
- A whole number that a JSON file writes with a decimal point, as 2.0, comes back as a whole number, 2. This changes no value. Such numbers stand in cs4's answers (7) and reactions (1), whose text reaches a prompt, so a prompt of a run from the workbooks may differ from the prompt of a run from the JSON files in these numbers and in its spacing. They also stand in the source files of cs4 and of five of the six cases `Test1` to `Test6`, which no prompt reads.
- A workbook keeps no order of a line's keys: its columns give one fixed order. In the JSON source files that the workbooks of `Test1` to `Test6` were written from, some lines hold their keys in another order than the converter writes. The two are equal by value. So `source-compare` of these six source workbooks with their JSON files ends with exit 6 and says so in its lines (`key_order`, and a closing line `counts`); its lines also name the places of the whole numbers of the item above (`number_type`). `cs4` ends with exit 0, with `number_type` lines alone. Neither changes a value, and the run does not read the order of keys: no prompt reads `source.json`, only the chain's own checks read it, a line by its keys, and the pin of a converted case is the SHA-256 of the converted source file.
- The cell `image_file` of each source workbook holds `CASE.png`, the drawing's name in its case folder, and so does each converted `drawing.json`. The original drawing record of cs4, `docs/optimization/sprint/dev_cases/cs4/drawing.json`, names `images/cs4.png`, where the drawing stood until the folders of this tree took their present form. No check reads the name: the run checks the image by its SHA-256 alone.
- The script runs only with a clean git status. After you save a workbook or add a case folder, commit the files, added by name, before the script starts. Opening a workbook without saving changes nothing.

## What a case may hold

The user sheet is what a user writes by hand for one case, beside the drawing. The chain gets nothing else about the case. The sheet is the settings workbook and the two workbooks of the case, which become `answers.json`, `source.json` and, where the drawing has a reactor, `reactions.json` ("The case folder" above). [USER_SHEET.md](docs/optimization/sprint/USER_SHEET.md) gives the rules, and [ANSWERS_FORMAT.md](docs/optimization/sprint/ANSWERS_FORMAT.md) the format of the answer and source sheets.

- A sheet may hold the classes U1 to U9 (`USER_SHEET.md`, section 2.1): feed conditions, component names, the product and its purity, the production target, kinetics, limits, utilities, prices and economics, and unit conditions that the problem text sets.
- A sheet never holds the classes F1 to F11 (section 3). Among them are the property package, the number of reactor beds, a column's stage count and feed stage, and every solved result. Each is an agent's choice or a solved result. One case differs: the answer sheet of `Test2` gives the stage count of its column, which its publication prints, and its feed stage, which is a user's reading of a number that the publication prints. No agent chooses these two in a run of `Test2` ([ORIGIN.md](docs/optimization/sprint/ORIGIN.md), 3.3). `ANSWERS_FORMAT.md` allows an answer entry of a stage count, a feed stage or a property package where the source prints or states it; no answer sheet of the seven cases gives a property package. A source sheet may still list such a value in a line classed comparison only, which only the answer check and the prompt audit of the chain read: the source sheet of `cs4` lists its package, its stage count and its feed stage in this way.
- The chain works with closed lists ([STRUCTURE.md](docs/optimization/sprint/STRUCTURE.md), section 1): the substitutions that the case completion may make, the property packages that it can write, the unit types with value slots (feed, heater, cooler, pump, compressor, valve, flash drum, mixer, tee, distillation column, and a tank), the three general steps (reaction, column, recycle), and one column per base case. A unit or a choice outside a list is a named stop with `questions.json`. It is never skipped silently.

### The settings workbook

The settings workbook of a case holds the numbers that a user may set: the run's name and production target, economics, utilities, prices, emission factors, sizing constants, cost correlations and the optimizer's settings. The template is `sketch2sim/optim/settings/optim_settings.xlsx`. Its `readme` sheet lists every key. From the clone's top folder:

```powershell
.venv\Scripts\python.exe -m sketch2sim.optim.settings new FILE.xlsx
.venv\Scripts\python.exe -m sketch2sim.optim.settings check FILE.xlsx
```

`new` copies the template into a new file. `check` says `accepted` when the workbook loads.

## The cases of this repository

- `cs4` is the development case. The chain was built with access to it, and its label is "case study developed with access". The label goes with the kind of a run (`--kind development`), not with the case, and the run script starts every case with that kind, so the base folder of every run that it starts carries this label. Its sources are listed in `docs/optimization/sprint/dev_cases/cs4/SOURCES.md`. Its two workbooks were written from byte copies of the JSON originals in that folder, which a test holds equal to their conversion by value; its settings workbook is a byte copy of the one there, and `cs4.png` is the parent project's drawing.
- `Test1` to `Test6` are six more cases. They come from six of eight test sets whose files were kept from the build sessions (the AI coding sessions that wrote most of the code of the optimization layer) until 6 December 2026, about 15:59 UTC; some facts about them had reached build sessions before that minute, as [ORIGIN.md](docs/optimization/sprint/ORIGIN.md) lists. Since then they are case studies developed with access, like `cs4`: some of their files were changed, the code was mended after their stops, and the two sets that had not passed the chain at the commit then in use were dropped (one of them had passed it only in two trial runs with changes that were never merged; the project's design log, which is not in this repository, gives no reason of the repository's owner). The runs that the project reports were made after that minute. Attempts that started before it were blind attempts; section 3.4 of that page says what the design log holds of them. Read section 3 of that page before you rely on a result of the six.

Pages on the cases and the data:

- [FREEZE.md](docs/optimization/sprint/FREEZE.md): the freeze of the eight test sets of that time under their old labels, with the hashes of their files as they were frozen, the table of the development cases, the log of the test runs with the row of the opening, and the disclosures of who saw what. The rename after the opening wrote the new label of the case into the answer sheet and the source sheet (`answers.json`, `source.json`), the drawing record (`drawing.json`) and the settings workbook of each of `Test1` to `Test6`, and some of these files were also changed, so no sheet and no workbook has its frozen hash; only the drawings kept their bytes ([ORIGIN.md](docs/optimization/sprint/ORIGIN.md), 3.1 and 3.3).
- [KNOWLEDGE_FLOW.md](docs/optimization/sprint/KNOWLEDGE_FLOW.md): where each kind of knowledge comes from, who may read it and where it ends up.
- [PROMPT_READING.md](docs/optimization/sprint/PROMPT_READING.md): the first two readings of the agents' prompt texts, with 9 hints that fit cs4 better than a general case. A third reading found 23 hints in 40 items; `KNOWLEDGE_FLOW.md`, section 5, item 16, sums it up, and its full list is not in this tree.
- [DATA.md](docs/optimization/sprint/DATA.md): every group of data files, and what it is.
- [ORIGIN.md](docs/optimization/sprint/ORIGIN.md): where the code comes from, and the order of the development and of the work with the test sets.
- [READING_A_RUN.md](docs/optimization/sprint/READING_A_RUN.md): a guide to reading a run.

Two HYSYS cases of the development case cs4 are in the repository, `tools/hysys_probes/results/probe11_cs4_oracle.hsc` and `tools/hysys_probes/results/probe16_cs4_oracle.hsc`. They are bench files: the light gate hashes both before and after each HYSYS stage and opens them for nothing else, and no stage opens them as a HYSYS case ([STRUCTURE.md](docs/optimization/sprint/STRUCTURE.md), section 10). `probe16_cs4_oracle.hsc` entered git on 8 December 2026: the seven runs that the project reports hashed a copy that git did not hold then. The light gate refuses a start where a copy has another SHA-256 than the one that the code expects (`PROTECTED_SHA256` in `sketch2sim/optim/run_search.py`, and the same two values in `PROTECTED` in `sketch2sim/optim/spec_loop/__main__.py`, which refuses in the same way), and the committed file has that SHA-256 ([DATA.md](docs/optimization/sprint/DATA.md), section 6). Stored cs4 files also stand among the unit tests' fixtures (`tests/optim/fixtures`) and the probes' results (`tools/hysys_probes/results`). The chain refuses a run whose flags name a file of the bench list (`STRUCTURE.md`, section 10), and no code of a run names the other fixtures.

## How the layer is built

[STRUCTURE.md](docs/optimization/sprint/STRUCTURE.md) describes the general chain: its stages, the files that one stage hands to the next, and its agents. [PARTS.md](docs/optimization/sprint/PARTS.md) lists the 20 parts of the chain and their status. More pages:

| Page | What it holds |
|---|---|
| [ACCEPTANCE.md](docs/optimization/sprint/ACCEPTANCE.md) | when a built case may go to the search |
| [BASE_FOLDER.md](docs/optimization/sprint/BASE_FOLDER.md) | the base folder that the chain hands to the search |
| [A-S2_hand_check.md](docs/optimization/sprint/A-S2_hand_check.md) | two equipment classes priced by hand and by the code, on invented numbers |
| [MANIFEST_SCHEMAS.md](docs/optimization/MANIFEST_SCHEMAS.md) | the data contracts between the agents |
| [HYSYS_COM_OPTIMIZATION_FACTS.md](docs/optimization/HYSYS_COM_OPTIMIZATION_FACTS.md) | HYSYS COM facts for the optimization layer |
| [REFERENCE_LIST.md](docs/optimization/REFERENCE_LIST.md) | the reference list of the layer |
| [HYSYS_COM_FACTS.md](docs/HYSYS_COM_FACTS.md) | HYSYS COM facts behind the template and the instruction files |

## Tests

From the clone's top folder, after the install above:

```powershell
.venv\Scripts\python.exe -m pytest -q
```

The suite needs no API key and no network: `tests/conftest.py` puts a fake in place of the model layer. The tests of the layer use stand-ins of HYSYS (`tests/optim/fake_hysys.py`).

---

## The pipeline of the original project

The sections below describe the pipeline as it runs on its own. Its commands start `python`: in a window without an active environment, write `.venv\Scripts\python.exe` in its place.

> **Prerequisites:** a licensed installation of **Aspen HYSYS** with COM access (Windows) is needed for the execution stage (Step 9). Steps 1–8 run anywhere and can be stopped before execution (`execute=False`) to inspect the generated script.

### Pipeline overview

| Step | Agent / module | What it does | Backed by |
|------|----------------|--------------|-----------|
| 1 | Descriptor | Describes the process in the sketch | vision LLM |
| 2 | Description Validator | Flags repetition, contradictions, nonsense | LLM (JSON) |
| 3 | Extractor | Description (+ sketch) → JSON intermediate representation | vision LLM, Structured Outputs |
| 4A | Mixing-points normalizer | Inserts explicit mixers in front of single-inlet units that receive several streams; recognises fired heaters (by name, or a heater with a flue gas out or a fuel stream in, which tags the unit "fired heater"), keeps their burner streams out of the process pass and merges fuel + air into one burner feed through `MIXER_TO_<unit>_BURNER`; a heater or cooler drawn with two inlets and two outlets is tagged "heat exchanger" and only the inlets that no outlet continues are mixed; heat-duty labels drawn as streams (Q-trim, Q-101) are dropped | rules |
| 4B | Coupling normalizer | Folds condenser / reflux drum / reflux pump / reboiler into their column (runs before the tees are inserted, so the reflux return still reaches the column); drops the utility streams of the folded units (cooling water, steam) and the internal reflux line of the column, listed under `removed_streams` | rules |
| 4C | Splitting-points normalizer | Inserts explicit tees after single-outlet units or vessel ports that feed several streams; the flue gas of a fired heater is never teed | rules |
| 5 | Basis Agent | Case name, property package, HYSYS component list | LLM + RAG (OpenAI embeddings) |
| 6 | Instantiation Agent | Unit operations and material streams (template Steps 4–5) | LLM + instruction file |
| 7 | Unit IN/OUT view | Unit-centric view of the stream graph | rules |
| 8 | Configuration Agent | Connects streams to unit ports (template Step 6) | LLM + instruction file |
| 9 | Executor + Fixer | Runs the script against HYSYS, one HYSYS instance per attempt (every attempt quits its instance; set `S2S_HYSYS_KEEP_OPEN=1` to keep a successful one open); on failure the Fixer repairs Steps 2–6 from the runtime log (3 retries) | HYSYS COM + LLM |

The orchestration lives in `sketch2sim/pipeline.py` (`PipelineConfig` / `run_pipeline`); each agent is a one-node LangGraph graph as in the original.

### Configure the API key

```bash
# Windows (PowerShell): setx OPENAI_API_KEY "sk-..."   then open a new terminal
export OPENAI_API_KEY=sk-...
```

A `.env` file in the repository root (`OPENAI_API_KEY=sk-...`, one `KEY=value` per line) is read automatically; it is git-ignored.

Optional variables (all have defaults, see `sketch2sim/config.py`):

| Variable | Purpose | Default |
|----------|---------|---------|
| `S2S_DESCRIPTOR_MODEL`, `S2S_EXTRACTOR_MODEL` | vision models for Steps 1 and 3 | `gpt-6.2-astra` |
| `S2S_DESCRIPTION_VALIDATOR_MODEL` | Step 2 | `gpt-6.2-astra` |
| `S2S_BASIS_MODEL`, `S2S_INSTANTIATION_MODEL` | code agents (simpler) | `gpt-6.2-astra` |
| `S2S_CONFIGURATION_MODEL`, `S2S_FIXER_MODEL` | code agents (harder) | `gpt-6.2-astra` |
| `S2S_EMBEDDING_MODEL` | RAG embeddings | `text-embedding-3-small` |
| `S2S_LLM_REASONING_EFFORT` | reasoning effort for reasoning-capable models (`none`, `minimal`, `low`, `medium`, `high`, `xhigh`, `max`); a level the model rejects is retried one level lower and the change is logged | `max` |
| `S2S_LLM_TEMPERATURE`, `S2S_LLM_SEED` | deterministic decoding of the paper (dropped automatically where a model rejects them) | `0.0`, `42` |
| `S2S_OPENAI_API_MODE` | `responses` (default) or `chat` for OpenAI-compatible gateways | `responses` |
| `S2S_OPENAI_STORE` | `1` lets the Responses API keep responses server-side for 30 days | `0` |
| `OPENAI_BASE_URL`, `OPENAI_ORG_ID`, `OPENAI_PROJECT_ID` | alternative endpoint / org / project | unset |
| `S2S_*_MAX_OUTPUT_TOKENS` | per-agent output caps (reasoning tokens count against them, so they are sized for effort `max`); a cap above the model's maximum is clamped to the maximum the API reports and the change is logged | 32k–128k |
| `S2S_LLM_TIMEOUT`, `S2S_LLM_MAX_RETRIES` | per-request timeout (s) and SDK retries on transient errors | `3600`, `3` |
| `S2S_LLM_BACKGROUND`, `S2S_LLM_POLL_INTERVAL` | `1` runs Responses API calls in background mode (submit, then poll every N s), so a proxy or firewall that drops idle connections cannot kill a long reasoning call; the stored response is deleted after retrieval unless `S2S_OPENAI_STORE=1` | `1`, `5` |
| `S2S_EXECUTOR_TIMEOUT`, `S2S_PYTHON_EXECUTABLE` | HYSYS script timeout (s) and interpreter | `600`, current interpreter |
| `S2S_HSC_DIR` | where the generated script saves the `.hsc` | `outputs/` |
| `S2S_HSC_SUFFIX` | suffix of the case file of one attempt (`_attemptN`); set by the executor, not by hand | unset |
| `S2S_HYSYS_KEEP_OPEN` | `0` quits every HYSYS instance the scripts start (open the saved `.hsc` to look at the flowsheet); `1` keeps the instance of a successful run open, which must then be closed before the next run (a script started next to an open HYSYS attaches to it instead of starting its own process, and `SimulationCases.Add` fails) | `0` |
| `S2S_STRICT_CONNECTIONS` | `0` → missing stream connections do not fail the script | `1` |

### Aspen HYSYS (execution stage only)

Install HYSYS, open it once interactively, and check that `python -c "from win32com.client import Dispatch; Dispatch('HYSYS.Application')"` opens it from the project environment. Run the pipeline with HYSYS closed.

### How to run

**Notebook:** open `run_workflow.ipynb` from the repository root, pick the kernel of the virtual environment, edit the `PipelineConfig` cell (image, models, `execute`) and run all cells.

**Command line:**

```bash
python -m sketch2sim.pipeline case/cs4/cs4.png               # full run incl. HYSYS
python -m sketch2sim.pipeline case/cs4/cs4.png --no-execute  # stop after the merged script
python -m sketch2sim.pipeline case/cs4/cs4.png --text-only-extractor # extractor sees text only (release-code behaviour)
```

Outputs:

- `logs/step*_…` – every intermediate artefact (description, validation, extraction, normalised structures, unit view, prompts, raw model outputs)
- `logs/llm_calls.jsonl` – one line per model call (model, tokens, duration, parameters dropped)
- `outputs/hysys_basis_*.py`, `hysys_instantiation_*.py`, `hysys_configuration_*.py`, `outputs/hysys_combined_latest.py` – generated scripts
- `outputs/<case name>_attemptN.hsc` and `outputs/<case name>_attemptN_topology.json` – the case each attempt saved and the per-unit feeds/products read back from it; the successful attempt is copied to `outputs/<case name>.hsc`

"Success" means the generated script built and saved the case with every listed stream attached, verified by reading the unit ports back (`AttachedFeeds` / `AttachedProducts`) after each connection and again before saving (exit code 0). A connection that HYSYS accepts without attaching anything counts as a failure, and the topology JSON lets a run be audited without opening HYSYS. As in the paper, the case is built, not solved.

**What HYSYS still reports.** A built case still shows "Required Info" messages: energy streams, reaction sets, column specifications and stream conditions (temperature, pressure, flow, composition) are not part of this pipeline, so pumps ask for an energy stream, reactors for a reaction set, columns for specifications and feed streams for conditions. This is the expected state of a case that is built, not specified; it does not mean a connection is missing.

### Instruction files

`sketch2sim/instructions/` contains three files the code agents work with:

- `hysys_template_base.py` – the script skeleton with the Step 1–7 markers. Compared with the original it has a helper block (Step 3b) that the agents call instead of writing raw COM calls: `add_unit`, `add_stream`, `connect`, `connect_energy`, `connect_column_feed`, `connect_column_product`, `skip`. `TYPES` holds one verified HYSYS type string per equipment category and `PORTS` one verified port member per connection role; `add_unit` loads the column template (`LoadColumnTemplate`) right after creating a column, and every helper reads the attachment back from the unit's `AttachedFeeds` / `AttachedProducts` and logs it. `finish_connections()` re-checks every attachment and makes the script exit with code 2 when a listed connection could not be made, which triggers the Fixer with the exact COM error texts. The file head and Step 1 (HYSYS start-up with its retry and PID log), Step 3b and Step 7 (summary, save, exit code) are owned by the template: the pipeline re-inserts them from the basis output (a verbatim copy of the template with the case name filled in) before every execution, so the Fixer can only change Steps 2–6 of the agents' code.
- `instantiation_instructions_simple_v5.txt` – how to map sketch equipment to the `TYPES` categories, naming rules, what not to do, worked examples (case studies 1 and 4).
- `configuration_instructions_simple_v5.txt` – port roles per unit category, outlet roles from `connect_point`, column feed/product rules, worked examples.

**How verified these are.** The original files were written against a live HYSYS V11; this fork's versions were first recreated from the paper, the released code and public HYSYS automation code, and then **verified live on Aspen HYSYS V11 on 2026-10-22**: a discovery run over every template category and port member (made with `tools/hysys_discover_com_api.py`, below; its report is not part of this repository) plus a series of column, fired-heater, separator and lifecycle experiments whose results are recorded, with the negative results, in [`docs/HYSYS_COM_FACTS.md`](docs/HYSYS_COM_FACTS.md). Every type string in `TYPES` and every port member in `PORTS` creates or attaches what it claims on V11, including the ones that were guesses before: `sep3op` (3-phase separator), `kineticreactorop` / `pfreactorop` (CSTR / PFR), `threephase` / `liqliqextractor` (3-phase column / extractor), the fired-heater members `RadInlet.Add / RadOutlet.Add / CombustionProduct / BurnerFeed`, the column recipe (`Operations.Add` creates an empty shell; `LoadColumnTemplate` installs `Main Tower` / `Condenser` / `Reboiler`; feeds through `AddFeedStream` on the tray section, products through `TopVapourProduct / TopLiquidProduct / TopWaterProduct / BtmLiquidProduct`, side draws through `AddDrawStream`), and the fact that a 2-phase vessel accepts `HeavyLiquidProduct` without attaching anything, which is why the helper block verifies every attachment by reading the ports back. Still unverified: the product members of `kineticreactorop` and `pfreactorop` (`Product` on the PFR), connections on the shortcut column (`shdistop` has no `ColumnFlowsheet`), and the `rebabs` / `refabs` / `liqliqex` template names (their no-argument form was verified).

**Re-checking on another HYSYS version.** Run, with HYSYS closed:

```bash
python tools/hysys_discover_com_api.py            # writes logs/hysys_com_discovery.{json,md}
python tools/hysys_discover_com_api.py --visible  # show the HYSYS window
```

It reads `TYPES` and `PORTS` from the template, starts its own HYSYS instance (`DispatchEx`, retrying `SimulationCases.Add` while HYSYS starts), creates a scratch case, tries every candidate type string in the template's order, lists the stream-port members of every object HYSYS creates, probes every template port member with real streams and reads `AttachedFeeds` / `AttachedProducts` back after each probe, so the report distinguishes "attached" from "accepted but not attached"; columns get their template loaded and their feed, product and side-draw members probed the same way. At the end it quits its instance and waits until the process has exited. The report says per category whether the template's first choice worked; use it to edit `TYPES` / `PORTS` and the instruction files when a HYSYS version behaves differently.

### Models

Defaults are set in `sketch2sim/config.py` and can be overridden per agent through the environment. The original mapping is kept for reference.

| Agent | Original (paper) | This fork (default) |
|-------|------------------|---------------------|
| Descriptor | Gemini 3 Flash (Ollama cloud) | `gpt-6.2-astra` |
| Description Validator | Qwen3-VL 8B (local) | `gpt-6.2-astra` |
| Extractor | Gemini 3 Flash (Ollama cloud) | `gpt-6.2-astra` |
| Basis / Instantiation | Qwen2.5-Coder 7B (local) | `gpt-6.2-astra` |
| Configuration / Fixer | Qwen3-Coder 30B (local) | `gpt-6.2-astra` |
| RAG embeddings | all-MiniLM-L6-v2 (local) | `text-embedding-3-small` |

Decoding follows the paper where the API allows it (temperature 0, seed 42 in Chat Completions mode). Reasoning models accept sampling parameters only with reasoning effort `none`, so with the default effort (`max`) the temperature is not sent. The effort is the top of the API's ladder; if a model rejects a level, the call is retried one level lower (`max` → `xhigh` → `high` → …), the accepted level is remembered for that model, and the change is recorded in `logs/llm_calls.jsonl`, as is any other parameter a model rejects, so every run stays auditable. The `gpt-6.2-astra` id was in the model list of the OpenAI API on 2 December 2026, when it replaced `gpt-6-astra` as the default; check the OpenAI model page when a model is retired and override with the `S2S_*_MODEL` variables.

### Status

Research/prototype workflow, ported to the OpenAI API. Steps 1–8 are exercised offline by the tests; Step 9 and the HYSYS COM type strings and member names were confirmed live on Aspen HYSYS V11 on 2026-10-22 (`docs/HYSYS_COM_FACTS.md`); re-run `tools/hysys_discover_com_api.py` before trusting them on another HYSYS version.

---

## Project structure

```text
.
├── README.md, LICENSE, pyproject.toml, requirements.txt
├── run_workflow.ipynb                  # notebook entry point of the pipeline (PipelineConfig + run_pipeline)
├── case/                               # cs4 and Test1 to Test6 as workbooks with their drawings; run_case_study.ps1, show_runs.ps1
├── sketch2sim/
│   ├── config.py                       # models, decoding, timeouts (env-driven)
│   ├── llm.py                          # the only module that talks to the OpenAI API
│   ├── pipeline.py                     # the nine steps; CLI `python -m sketch2sim.pipeline`
│   ├── agents/                         # descriptor, validator, extractor, basis, instantiation,
│   │                                   # configuration, fixer, executor
│   ├── mixing_points_normalizer.py, splitting_points_normalizer.py, coupling_normalizer.py,
│   │   merge_simulation_scripts.py
│   ├── utils/                          # orchestration, logging, unit-view helpers
│   ├── RAG/                            # components_list.xlsx, mixture_recipes.txt, the retrieval code
│   ├── instructions/                   # hysys_template_base.py + the two instruction files
│   └── optim/                          # the optimization layer
│       ├── agents/                     # the LLM agents of the layer, their harness, instructions and handbook tables
│       ├── spec_loop/                  # the stages fork, d0 and loop: unit templates, proposed values, checked writes to HYSYS
│       ├── hysys/                      # the HYSYS session and the registry of verified COM members
│       ├── engine/                     # the search engine
│       ├── case_sheet/                 # the case workbooks and their conversion into JSON files
│       ├── results_page/               # the results page of a run
│       └── settings/                   # the settings workbook template and its loader
├── tools/
│   ├── sprint/run_case.py              # the chain command that the run script starts
│   ├── hysys_discover_com_api.py       # HYSYS COM probe with read-back (Windows; re-run on a new HYSYS version)
│   ├── hysys_probes/                   # the HYSYS probes of the layer and their results, the two cs4 cases among them
│   ├── optim/                          # the builder of the settings workbook template, and two scripts of the layer
│   ├── paper/                          # the audits of a run, and the tables and figures of the authors' paper on this layer
│   └── bench/                          # bench scripts
├── benchmarks/m2/                      # runs of the search engine's harness on two test problems (branin_c20, branin_c50)
├── docs/
│   ├── HYSYS_COM_FACTS.md              # COM facts verified on Aspen HYSYS V11, incl. negative results
│   └── optimization/                   # the data contracts, COM facts and reference list of the layer
│       └── sprint/                     # the pages of the general chain and of the test sets, the development
│                                       # sheets (dev_cases/, oracle2/) and the install file (setup/)
└── tests/                              # offline test suite (fake model layer); no API key needed
    ├── optim/                          # tests of the optimization layer
    └── paper/                          # tests of tools/paper
```

## Pages that are not in this repository

The code, its comments, the settings workbooks and the pages under `docs/` cite amendments, briefs and progress notes of the sprint (the build phase whose pages stand in `docs/optimization/sprint/`), and plan pages of before the sprint (for example `AGENT_STRUCTURE_PLAN.md`, or the "plan section N" of each settings workbook). They belong to the project's design log, which the authors keep in a private repository and show on request.

A reader with a question opens an issue in the repository.
