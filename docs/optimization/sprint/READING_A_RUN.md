# How to read the output of one run

Repository path: docs/optimization/sprint/READING_A_RUN.md

This page is for a reader who is new to the project. It says where the output of one run stands, and in which order to read it. Every line on this page only reads. Type the lines in Windows PowerShell 5.1, in a window that stands in the top folder of your clone. The example is the run `cs4_local1_xl`: the case `cs4`, the machine label `local` and attempt 1, with `_xl` at the end, as for every run from the workbooks of a case. That is the name which `case\run_case_study.ps1 -Case cs4` gives a run by itself. For another run, put its name in the place of `cs4_local1_xl`.

How this page was made: on 7 December 2026 three AI readers mapped every file of a run from the code at the commit of the project's own runs, `9f6b2e6e`, and a second reader checked each map against the code. No run folder was opened for it. Seven of the page's eight command lines (all but the line of `show_runs.ps1`) were tested on a made-up folder in Windows PowerShell 5.1, in an earlier form that gave the run folder by its full path. The form of this page, with a path below the top folder of the clone, was not tested again. The results page (step 0) was added after that commit; the files inside a run folder are the same.

## What the system does

1. The run script starts one command twice, once for each line: the chain command, `tools\sprint\run_case.py`. The window of the run script calls the chain command "the build". Line 2 starts only after line 1 has ended well. Line 1 reads the drawing of a process and the user's sheet, and builds a HYSYS case of that process which meets the product claim. This case is called the base case.
2. Line 2 is the search: it changes a few design variables of the base case within ranges. Each new design is solved in HYSYS, and three numbers are worked out for it: CapEx, OpEx and CO2e. All three are better when smaller.
3. The end, which the code calls F1 (it is not the class F1 of the user sheet): each design that may be on the front is solved once more from a fresh start. A design is kept on two conditions. First, its second solve works, gives a valid purity, and misses no limit by more than a tolerance `epsilon_g`. Second, no other design is better in all three numbers, each by more than a tolerance `epsilon`. The run measures both tolerances itself. So a kept design can miss a limit by a small amount. And the kept set is an epsilon-front, not an exact Pareto front: it can hold a design that another design dominates. "Dominates" means here: the other design is at least as good in all three numbers and better in one. "Verified" means only that the second solve passed the first condition. It does not mean that the two solves agree. Then a report and a trade-off text are written.

## Where the output is

One run writes one folder in the clone: `runs\cs4_local1_xl\`. The name is the case, the machine and the attempt, with `_xl` at the end; a second attempt would be `cs4_local2_xl`. Beside the folder stand two text files with what the two lines printed, `runs\cs4_local1_xl.console.txt` and `runs\cs4_local1_xl.search.console.txt`, and after a full run the results page `runs\cs4_local1_xl.results.html` (step 0). A run from the workbooks of a case also leaves there the folder `runs\cs4_local1_xl.sheets`, with the files that the converter wrote from the workbooks, and the converter's console file `runs\cs4_local1_xl.sheets.console.txt`. Git ignores the folder `runs`.

Two rules first:
- Read the folder of a run only after that run has ended. Then reading is safe, also while another run goes on the same machine: Notepad, a browser, the lines below. While a run still goes, look at it with `show_runs.ps1` alone. A `Get-Content` holds a file for a moment. If the chain moves that file in that moment, the chain fails. At the start of line 2 the chain renames four files of line 1: `audit\no_cs4_audit.json`, `prompt_audit.txt`, `level.json` and `use_beside_limits.json` get the prefix `attempt_`. If one rename fails, line 2 ends at once with exit 1, before the search has started, and the run script then says `no retry in this run folder`. Never save anything inside a run folder. The folder `base` must hold exactly its own files, unchanged. One more file or one changed file makes the folder check refuse it.
- Never open a `.hsc` file where it stands: copy it to a folder outside the clone and open the copy. Opening a `.hsc` file, a copy too, starts HYSYS. So open a copy only on a machine where no run goes. A HYSYS that you start while a run goes harms the run, in three ways. First, a stage that works with HYSYS (`fork`, `accept`, `search`) can count your HYSYS as one that it left behind. That stage then ends with an error and the run stops; a search that ends so writes no report. The marker file of the stage stays (`logs\notes_local\HYSYS_IN_USE_CS-local.md` for the machine label `local`), and the run script refuses every later start in this clone while the marker stands (the top `README.md`, section "Running a case", the list of refusals). Do not delete the marker yourself: the section "After a stop" of that page says what to do. Second, at the end of a stage the chain ends every new HYSYS, yours too. Third, if yours still runs when the next HYSYS stage of line 1 begins, that stage does not start (exit 5).

## Step 0. The quick view: the results page

After a line 2 that ended with exit 0, the run script writes one page for a person: `runs\cs4_local1_xl.results.html`, beside the run folder. Open it in a browser. It is one file and needs no internet. It has three parts: the verified epsilon-Pareto front, the plain Pareto front and the report. It is built from `level.json` and from four files of the search folder of step 2 (`pareto_front.json`, `a3_tradeoff.json`, `paper_summary.json` and `report.md`), and it changes none of them. If the page is not there, the file `runs\cs4_local1_xl.results.console.txt` says why. The top `README.md`, section "Where the results go", says when the page is written and how to build it by hand.

The steps below go to the files themselves.

## Step 1. Did the run work? The file `level.json`

```text
Get-Content runs\cs4_local1_xl\level.json -Raw -Encoding UTF8
```

The key `level` is the verdict:

| Level | It means |
|---|---|
| `L0` | The inputs passed the checks, and the command was recorded. |
| `L1` | The first flowsheet was built from the drawing and completed with the components and the property package of the design basis. |
| `L2` | The base case was built to the product claim, it was accepted and found searchable, `base\plain_base.json` was written, and the folder check (the stage `dry_run`) ended with exit 0. This is a full line 1. |
| `L3` | The search ended by one of its stop rules, by its budget or by its deadline, with rows from all its four phases and at least 10 converged lines of the ledger that carry all three numbers (check lines count too). |
| `L4` | F1 ended with the status `verified_front`, and the front file and the trade-off text were written. Only `L4` is a full pass. `L4` says that the run ended well. It says nothing about how many designs the front holds, or whether they show a trade-off. |

The key `level` can also be `null`: the checks of the inputs failed, or the command was not recorded. A line that ends with exit 1 writes no `level.json`. `RULES.md`, section 2.1, names one more level, `L5`; the code does not grade it, and it never stands here.

Under `evidence` stands, level by level, what was found. The entries `L0`, `L1` and `L2` are written one after the other, and the record stops at the first of them that was not reached: that entry shows what is missing. The entries `L3` and `L4` are written together as soon as the search folder holds `paper_summary.json`, also when the level stays `L2`. A run with no search result has neither of the two. While line 2 runs, `level.json` is not there: line 1's record then stands in `attempt_level.json`. The file `attempt_level.json` is the same record for line 1 alone, and `L2` is its best value. So a full pass reads "line 1 level `L2`, level `L4`". The rule of the levels is `RULES.md`, section 2.1.

Where all runs of a clone stand, also while one runs:

```text
powershell -NoProfile -ExecutionPolicy Bypass -File case\show_runs.ps1 -Name cs4_*
```

## Step 2. The result: the search's own folder

The result lies deep in the run folder, in `search\RUN_ID\search\NAME\`. RUN_ID is a UTC time stamp with a short random part, as `20261207T101500Z-1a2b3c`, and NAME is a row of 64 signs. These lines print the path and open the folder. Use them only after the whole run has ended (the first rule above). If they print the run folder itself, this run has no search result: line 2 did not run, or it stopped before it wrote its summary. Then read step 4 and the console files.

```text
$r = 'runs\cs4_local1_xl'; $l = Get-Content "$r\level.json" -Raw -Encoding UTF8 | ConvertFrom-Json; $s = (Resolve-Path (Join-Path $r $l.evidence.L3.search)).Path; $s; Invoke-Item $s
```

Read the files there in this order. The lines of this step use `$r` and `$s` from the lines above, so stay in the same window.

1. `report.md` (open it with Notepad). The main report. First read the section "Verification and outcomes" (where the front holds designs, it stands after "Verified designs" in the file): the line "Front counts" gives the number of delivered designs, and after "Not plainly dominated by another delivered point" how many of them form the plain Pareto front. The table with the column "Metric" gives `epsilon` in the unit of each number. The table "Nearest-rank 95th percentile and linear interpolation" gives the number of pairs behind each `epsilon` (column "Usable pairs") and the width that F1 measured (column "Nearest-rank width", in the unit of the column "Width unit"). Then go to "Verified designs". First comes a table with one row per design of the front: its CapEx, OpEx, CO2e, energy use, purity and some more. Then comes the table "Operating variables across verified designs", with one row for each design variable in each design. Then comes a table of the costs. The results there come from the second, fresh solve; the values of the design variables are the inputs of each design. The column "Subject" is the number of the design, its `eval_id`.
2. `a3_tradeoff.md`. A short text in words: what you gain and what you pay when you go from one design of the front to another, and which design it recommends. Its line "Source" says whether the model wrote the text or a fixed rule did (the fallback). Both are allowed.
3. `plots\fronts.html`. A chart of every delivered design, with the values of its second solve. Open it in a browser; it needs no internet. It does not mark which designs form the plain Pareto front, so it can show many designs that another design dominates. Read the count `strict_front_points` (item 7) beside it.
4. `pareto_front.json`. The delivered epsilon-front as exact numbers (see point 3 of "What the system does"). The file name does not mean an exact Pareto front. These lines show two tables, first the checked numbers and then the designs, and last the number of the design that the weights of the settings workbook pick:

```text
$f = Get-Content "$s\pareto_front.json" -Raw -Encoding UTF8 | ConvertFrom-Json; $f.points | Select-Object eval_id -ExpandProperty metrics_verified | Format-Table eval_id, capex_MUSD, opex_MUSD_y, co2e_kg_t, energy_GJ_t, purity -AutoSize; $f.points | Select-Object eval_id -ExpandProperty x | Format-Table -AutoSize; $f.selection.recommended_case_id
```

5. `variables.json`. What the search was allowed to change: for each variable its `id`, `unit`, `lower`, `upper` and `initial`, which is its value in the base case. The limits that every design must keep, such as the lowest purity, stand under `constraints`.

```text
(Get-Content "$s\variables.json" -Raw -Encoding UTF8 | ConvertFrom-Json).variables | Format-Table id, equipment, unit, lower, upper, initial -AutoSize
```

6. `pareto\point_N.hsc` and `recommended.hsc`. The HYSYS case of each design of the front, where N is its `eval_id`, and a copy of the one that the weights pick. Copy first, and open the copy only on a machine where no run goes, as said above.
7. `paper_summary.json`. The search in a few numbers:

```text
$p = Get-Content "$s\paper_summary.json" -Raw -Encoding UTF8 | ConvertFrom-Json; $p | Format-List budget, rows, feasible, stop_rule, exit; $p.front | Format-List verification, verified_points; $p.front.counts | Format-List
```

`rows` is the number of designs tried, of a budget of 220. `feasible` is how many of them solved and kept every limit. `stop_rule` is why the search ended; `solve_budget` means that the budget was used up. `verified_points` is the number of designs that F1 delivered. Under `counts`, `strict_front_points` is how many of them no other delivered design dominates: this is the plain Pareto front of the delivered designs. When the two numbers are far apart, most designs in the plot are dominated designs.

8. `paper_ledger.jsonl`. One line per design that the search tried, and some check lines. These lines show the designs as a table and then count them by phase:

```text
$g = Get-Content "$s\paper_ledger.jsonl" -Encoding UTF8 | ForEach-Object { $_ | ConvertFrom-Json } | Where-Object { $null -ne $_.eval_index }; $g | Format-Table eval_index, origin, converged, feasible, capex_MUSD, opex_MUSD_y, co2e_kg_t, purity -AutoSize; $g | Group-Object origin | Format-Table Name, Count -AutoSize
```

`origin` is the phase that tried the design: `base` (the base case itself), `screening` (which variables matter), `init` (designs spread evenly over the ranges), `backbone` (several runs of an optimiser), `densify` (more designs near the best ones). The window of the run script and `show_runs.ps1` show these phases by other words: `Morris Screening` for `screening`, `Sobol' Sequence` for `init`, `COBYQA` for `backbone` and `Bayesian Optimisation` for `densify`.

## Step 3. The base case, and how line 1 built it

All paths are under `runs\cs4_local1_xl\`. RUN_ID is a folder named as in step 2; each stage has a RUN_ID of its own.

| Question | File |
|---|---|
| What does the base case look like? | `base\base.hsc` (copy first) |
| Was it accepted? | `stage_accept.out.txt`: a first line (the checker, the code and the run id), then four short lines; `ACCEPTED: yes` and `SEARCHABLE: yes` are what counts. The details stand in `accept\RUN_ID\acceptance.json` |
| What was read from the drawing? | `fork\logs\step7_unit_view.json` |
| Which property package, components and column data were chosen, and from which source? | `basis\RUN_ID\basis_block.json` |
| How was the first flowsheet completed? | `d0\RUN_ID\d0_record.json` |
| How was the case brought to the product claim? | `loop\RUN_ID\loop_result.json` (`solved`, `rounds`), and step by step `loop\RUN_ID\rounds.jsonl` |
| One summary of the choices, and of where each value came from | `base\handover.json` |

## Step 4. How the run went

```text
Get-Content "$r\status.jsonl" -Encoding UTF8 | ForEach-Object { $_ | ConvertFrom-Json } | Format-Table stage, exit_code, start, end -AutoSize
```

The line uses `$r` from step 2; in a new window first type `$r = 'runs\cs4_local1_xl'`. It prints one row per stage. Line 1 writes nine rows (`checks`, `fork`, `basis`, `d0`, `loop`, `accept`, `export`, `dry_run`, `audit`), and line 2 adds `search` and `audit`. A good run has `exit_code` 0 in every row. The other files of this kind:

- `answer_check.txt` and `freeze_check.txt`: the checks of the inputs before the run.
- `audit\no_cs4_audit.json`: the audit followed the code that the run used, the texts that its agents read and the paths in the run's records. It looks for the stored files and names of the development case cs4. Its `hits` must be 0.
- `prompt_audit.txt`: the chain searched every text sent to the model, and the fork's script, for each value of the source sheet (`source.json`) that is classed as comparison only or as production target, and for each provenance text and citation of the sheet files. Each hit is listed by its place, never by its value. A person must read each place. Its last line `result: HITS, listed above` means that such places exist. It is no failure of the run, and the level does not look at it.
- `use_beside_limits.json`: how long each step took, beside its time limit.
- `stop_record_public.json`: it exists only when a stage stopped, and it says why.

## The check table of the project's own runs, cell by cell

For each of its own runs the project filled one table. Its cells, and where each one comes from:

| Cell | Where it comes from, and what is good |
|---|---|
| line 1 exits by stage, end row | `status.jsonl` and `run_case_log.jsonl`; all 0 |
| line 1 level | `attempt_level.json`; `L2` |
| `search`, `audit`, end row | the same two files, for line 2; all 0 |
| launcher end | how the search program itself ended. Open `search\RUN_ID\run_manifest.json`, go to the key `invocations` and read `ended` in its last entry. `done: engine search, stop solve_budget` means that the search used its whole budget. Another word after `stop` names the rule that ended the search earlier. A text that begins with `stop:`, `stop (a):`, `STOP:` or `error exit:` means that the search did not end well, and so does a last entry with no `ended` at all. `stop_record_public.json` names the stage and the class of the stop, and `stop_record.json` holds everything that the chain knows about it |
| front verification | `paper_summary.json`; `verified_front` |
| level | `level.json`; `L4` |
| stop record | `none` |
| the rows `client_timeout` | each records the time limit of one model call that the chain gave to the basis agent, the reviewer or the search. No error |

## A run that ended with every exit 0 below `L4`

A run can end so. Step 1 then shows `L2` or `L3`. At `L3`, the entry `front_verification` under `evidence.L4` is not `verified_front`, or the front file or the trade-off text is missing. At `L2`, fewer than 10 lines carry all three numbers, or the list `phases_with_rows` under `evidence.L3` lacks a phase, for example `densify`. For a missing phase, the count by phase at number 8 of step 2 shows the same: no design of that phase. One cause is the stop rule `collapse with no new row` in `paper_summary.json`: every design that the last phase proposed was one that the search had already solved, so that phase wrote no row, and the search ended by its own rule. The front file and the trade-off text are there all the same, and they are read like those of a run at `L4`.

## Traps

1. A search line of the ledger (a line with `eval_index`) holds the numbers of the first solve, from the search. `pareto_front.json` holds the first solve too, under `metrics_search`. The numbers of the second solve stand under `metrics_verified` in `pareto_front.json` and in `pareto\point_N.json`, in `report.md`, in `plots\fronts.html`, on the results page, and in the ledger's check lines of the origin `verify`. 'Verified' means that the second solve passed the first condition of point 3 of "What the system does", not that the two solves agree.
2. There are three counts of a front. `front_size` in `paper_summary.json` is the plain Pareto front of the first solves of the search (equal points count once). `front.verified_points`, and the number of points in `pareto_front.json`, is the delivered epsilon-front. `front.counts.strict_front_points` is the plain Pareto front of the delivered designs, by their second solves. Only the last one is the plain Pareto front of what the run delivers.
3. Two recommended designs can differ: the pick of the weights (`recommended.hsc`) and the pick of the trade-off text.
4. Units: CapEx in million USD, as a study estimate; OpEx in million USD per year; CO2e in kg per tonne of product.
5. Once line 2 has started, the files whose names begin with `attempt_` belong to line 1.
6. In `status.jsonl`, `deadline_s` is the time limit of a stage, not the time it took.
7. A search line of the ledger (with `eval_index`) whose `converged` is false is a design that the search tried and HYSYS did not solve. Its numbers do not count, but it used one place of the budget. A check line that did not converge used none.
8. The path of the result holds two ids: RUN_ID under `search` is the chain's, and the `run_id` inside `paper_summary.json` is the search program's own.

## The other files of a run folder

A first reading needs none of them. The table holds the main ones; it is not complete.

| Where | Files | What they are |
|---|---|---|
| the run folder | `run_case_command.json`, `run_case_command_search.json`, `run_case_log.jsonl`, `spec_loop_log.jsonl` | the commands of line 1 and line 2 as recorded; the chain's own diary: a row for each start, each stage's time limit and each end; and the diary of the stages `fork`, `d0` and `loop` |
| the run folder | `stage_NAME.out.txt`, `stage_NAME.err.txt` | what each stage printed; open them after a fault |
| the run folder | `attempt_level.json` (step 1), `attempt_prompt_audit.txt`, `attempt_use_beside_limits.json`, `audit\attempt_no_cs4_audit.json` | line 1's own files, renamed when line 2 starts; line 2 then writes each of the four again under its first name |
| the run folder | `search_stopped_1` and so on | the records of a search that stopped before it began and was started again |
| `agents` | one file for each call of a model in line 1, and `llm_calls.jsonl` | what was asked and what was answered |
| `fork` | `fork_input.json`, `outputs`, `logs` | the record of what the fork ran on (the drawing and its hash); the first flowsheet as built from the drawing (a `.hsc` file) with the script that built it; and the steps of the reading |
| `loop\RUN_ID` | `built.hsc`, `work.hsc`, `checkpoints`, `write_log.jsonl`, `export` | steps on the way to the base case. Only `base\base.hsc` is the accepted case |
| `accept\RUN_ID` | `accepted.hsc`, `gate_record.json`, `review.json` | the accepted case, the check of the product claim, and the remarks of the reviewer |
| `base` | `plain_base.json`, `gate_inputs.json`, `lookup.json`, `physical.json`, `spec_manifest.json` and copies of the records | what the search needs of the base case |
| `search\RUN_ID` | `run_manifest.json`, `variables.json`, `settings_resolved.json`, `agents`, `audit`, `work` | the search program's own record, the variables as chosen, the settings as read from the workbook, and the records of its model calls |
| `search\RUN_ID\search\NAME` | `evaluations.jsonl`, `search.json`, `screening.json`, `hv_history.csv`, `hv_curve.csv`, `basis_sheet.md`, `a3_tradeoff.json`, `verified`, `pareto\point_N.json` | the full ledger, the search's record of its phases, the tables of how the front grew, the design basis as a page, and the case of each second solve |
