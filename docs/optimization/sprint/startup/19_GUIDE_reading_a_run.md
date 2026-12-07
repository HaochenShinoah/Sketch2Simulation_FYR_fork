# How to read the output of one run: a guide for a reader who is new to the project

Written by the advising session on machine A on Monday 7 December (amendment 232), on Haochen's request. Three readers mapped every file of a run from the code at the commit of the runs, `9f6b2e6e`, and a second reader checked each map against the code. No run folder was opened for it. Every line on this page only reads, and each line was tested on a made-up folder in Windows PowerShell 5.1. The example is the run `Test1_B1` in the clone `C:\work\s2s_final`; for another run, put its name in place of `Test1_B1`.

## What the system does

1. Line 1, "the chain": it reads the drawing of a process and the user's sheet, and builds a HYSYS case of that process which meets the product claim. This case is called the base case.
2. Line 2, "the search": it changes a few design variables of the base case within ranges. Each new design is solved in HYSYS, and three numbers are worked out for it: CapEx, OpEx and CO2e. All three are better when smaller.
3. The end: each design that may be on the front is solved once more from a fresh start. A design is kept when this second solve works and keeps the limits, and when no other design is better in all three numbers, each by more than a tolerance `epsilon`. The run measures `epsilon` itself. So the kept set is an epsilon-front, not an exact Pareto front: it can hold designs that another design beats in all three numbers. "Verified" means only that the second solve worked. It does not mean that the two solves agree. Then a report and a trade-off text are written.

## Where the output is

One run writes one folder in the clone: `C:\work\s2s_final\runs\Test1_B1\`. The name is the case, the machine and the attempt; a second attempt would be `Test1_B2`. Beside the folder stand two text files with what the two lines printed: `runs\Test1_B1.console.txt` and `runs\Test1_B1.search.console.txt`.

Two rules first:
- Read the folder of a run only after that run has ended. Then reading is safe, also while another run goes on the same machine: Notepad, a browser, the lines below. While a run still goes, look at it with `show_runs.ps1` alone. A `Get-Content` holds a file for a moment. If the chain moves that file in that moment, the chain fails. At the start of line 2 the chain moves `level.json` to `attempt_level.json`, and a failed move ends line 2 with exit 1 and spends the run. Never save anything inside a run folder. The folder `base` must hold exactly its own files, unchanged. One more file or one changed file makes the folder check refuse it.
- Never open a `.hsc` file where it stands: copy it to a folder outside the clone and open the copy. Opening a `.hsc` file, a copy too, starts HYSYS. So open a copy only on a machine where no run goes. A HYSYS that you start while a run goes harms the run. At the end of a stage of line 1 the chain closes every new HYSYS, yours too. If yours still runs when the next HYSYS stage begins, that stage does not start (exit 5). In line 2 the search sees your HYSYS at its end, stops with an error and writes no report.

## Step 1. Did the run work? The file `level.json`

```text
Get-Content C:\work\s2s_final\runs\Test1_B1\level.json -Raw -Encoding UTF8
```

The key `level` is the verdict:

| Level | It means |
|---|---|
| `L0` | The inputs passed the checks, and the command was recorded. |
| `L1` | The first flowsheet was built from the drawing and completed with the components and the property package of the design basis. |
| `L2` | The base case was built to the product claim, it was accepted, and the folder for the search is complete. This is a full line 1. |
| `L3` | The search ended by one of its rules, with designs from all its four phases and at least 10 solved designs that carry all three numbers. |
| `L4` | F1 ended with the status `verified_front`, and the front file and the trade-off text were written. Only `L4` is a full pass. `L4` says that the run ended well. It says nothing about how many designs the front holds, or whether they show a trade-off. |

Under `evidence` stands, level by level, what was found. The first level that was not reached has an entry that shows what is missing; the levels above it have no entry. While line 2 runs, `level.json` is not there: line 1's record then stands in `attempt_level.json`. The file `attempt_level.json` is the same record for line 1 alone, and `L2` is its best value. So a full pass reads "line 1 level `L2`, level `L4`". The rule of the levels is `RULES.md`, section 2.1.

Where all runs of a clone stand, also while one runs (start it in `C:\work\s2s_final`):

```text
powershell -NoProfile -ExecutionPolicy Bypass -File case_studies\show_runs.ps1 -Name Test1_*
```

## Step 2. The result: the search's own folder

The result lies deep in the run folder, in `search\RUN_ID\search\NAME\`. RUN_ID is a time stamp, and NAME is a row of 64 signs. These lines print the path and open the folder. They work once line 2 has ended. If they print the run folder itself, line 2 has not ended yet, and the result is not there:

```text
$r = 'C:\work\s2s_final\runs\Test1_B1'; $l = Get-Content "$r\level.json" -Raw -Encoding UTF8 | ConvertFrom-Json; $s = (Resolve-Path (Join-Path $r $l.evidence.L3.search)).Path; $s; Invoke-Item $s
```

Read the files there in this order. The lines of this step use `$r` and `$s` from the lines above, so stay in the same window.

1. `report.md` (open it with Notepad). The main report. First read the section "Verification and outcomes": the line "Front counts" gives the number of delivered designs, and after "Not plainly dominated by another delivered point" how many of them form the plain Pareto front. The table "Nearest-rank 95th percentile and linear interpolation" gives `epsilon` of each number and the number of pairs behind it. Then go to "Verified designs". First comes a table with one row per design of the front: its CapEx, OpEx, CO2e, energy use, purity and some more. Then comes the table "Operating variables across verified designs", with one row for each design variable in each design. Then comes a table of the costs. The results there come from the second, fresh solve; the values of the design variables are the inputs of each design. The column "Subject" is the number of the design, its `eval_id`.
2. `a3_tradeoff.md`. A short text in words: what you gain and what you pay when you go from one design of the front to another, and which design it recommends. Its line "Source" says whether the model wrote the text or a fixed rule did (the fallback). Both are allowed.
3. `plots\fronts.html`. A chart of every delivered design, with the values of its second solve. Open it in a browser; it needs no internet. It does not mark which designs form the plain Pareto front, so it can show many designs that another design beats in all three numbers. Read the count `strict_front_points` (item 7) beside it.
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

`rows` is the number of designs tried, of a budget of 220. `feasible` is how many of them solved and kept every limit. `stop_rule` is why the search ended; `solve_budget` means that the budget was used up. `verified_points` is the number of designs that F1 delivered. Under `counts`, `strict_front_points` is how many of them no other delivered design beats in all three numbers: this is the plain Pareto front. When the two numbers are far apart, most designs in the plot are beaten designs.

8. `paper_ledger.jsonl`. One line per design that the search tried, and some check lines. These lines show the designs as a table and then count them by phase:

```text
$g = Get-Content "$s\paper_ledger.jsonl" -Encoding UTF8 | ForEach-Object { $_ | ConvertFrom-Json } | Where-Object { $null -ne $_.eval_index }; $g | Format-Table eval_index, origin, converged, feasible, capex_MUSD, opex_MUSD_y, co2e_kg_t, purity -AutoSize; $g | Group-Object origin | Format-Table Name, Count -AutoSize
```

`origin` is the phase that tried the design: `base` (the base case itself), `screening` (which variables matter), `init` (designs spread evenly over the ranges), `backbone` (several runs of an optimiser), `densify` (more designs near the best ones).

## Step 3. The base case, and how line 1 built it

All paths are under `runs\Test1_B1\`. RUN_ID is a folder named by a time stamp.

| Question | File |
|---|---|
| What does the base case look like? | `base\base.hsc` (copy first) |
| Was it accepted? | `stage_accept.out.txt`, four short lines: `ACCEPTED: yes` and `SEARCHABLE: yes` are what counts. The details stand in `accept\RUN_ID\acceptance.json` |
| What was read from the drawing? | `fork\logs\step7_unit_view.json` |
| Which property package, components and column data were chosen, and from which source? | `basis\RUN_ID\basis_block.json` |
| How was the first flowsheet completed? | `d0\RUN_ID\d0_record.json` |
| How was the case brought to the product claim? | `loop\RUN_ID\loop_result.json` (`solved`, `rounds`), and step by step `loop\RUN_ID\rounds.jsonl` |
| One summary of the choices, and of where each value came from | `base\handover.json` |

## Step 4. How the run went

```text
Get-Content "$r\status.jsonl" -Encoding UTF8 | ForEach-Object { $_ | ConvertFrom-Json } | Format-Table stage, exit_code, start, end -AutoSize
```

This prints one row per stage. Line 1 writes nine rows (`checks`, `fork`, `basis`, `d0`, `loop`, `accept`, `export`, `dry_run`, `audit`), and line 2 adds `search` and `audit`. A good run has `exit_code` 0 in every row. The other files of this kind:

- `answer_check.txt` and `freeze_check.txt`: the checks of the inputs before the run.
- `audit\no_cs4_audit.json`: the audit followed the code that the run used, the texts that its agents read and the paths in the run's records. It looks for the stored files and names of the development case cs4. Its `hits` must be 0.
- `prompt_audit.txt`: the chain searched every text sent to the model, and the fork's script, for each value of the user's sheet that the model must not see. Each hit is listed by its place, never by its value. A person must read each place. Its last line `result: HITS, listed above` means that such places exist. It is no failure of the run, and the level does not look at it.
- `use_beside_limits.json`: how long each step took, beside its time limit.
- `stop_record_public.json`: it exists only when a stage stopped, and it says why.

## The table of the reading session, cell by cell

| Cell | Where it comes from, and what is good |
|---|---|
| line 1 exits by stage, end row | `status.jsonl` and `run_case_log.jsonl`; all 0 |
| line 1 level | `attempt_level.json`; `L2` |
| `search`, `audit`, end row | the same two files, for line 2; all 0 |
| launcher end | the last word of the search program itself: in `search\RUN_ID\run_manifest.json`, key `invocations`, the `ended` of the last entry. `done: engine search, stop solve_budget` means that it used its whole budget. Another word after `stop` names the rule that ended it earlier |
| front verification | `paper_summary.json`; `verified_front` |
| level | `level.json`; `L4` |
| stop record | `none` |
| the rows `client_timeout` | each records a time limit that was set at the start of a step. No error |

## A run that ended with every exit 0 below `L4`

The run `Test3_B1` of 7 December is the example. Step 1 shows `L2`, and under `evidence.L3` the list `phases_with_rows` has no `densify`. The count by phase at number 8 of step 2 shows the same: no design of `densify`. `stop_rule` in `paper_summary.json` reads `collapse with no new row`: every design that the last phase proposed was one that the search had already solved, so that phase wrote no row, and the search ended by its own rule. Its front file and its trade-off text are there all the same, and they are read like those of `Test1_B1`.

## Traps

1. The numbers of the second solve stand only in `report.md` and under `metrics_verified` in `pareto_front.json`. A line of the ledger holds the number of the first solve, from the search. 'Checked' means that the second solve worked, not that the two solves agree.
2. There are three counts of a front. `front_size` in `paper_summary.json` is the plain front of the first solves of the search. `front.verified_points`, and the number of points in `pareto_front.json`, is the delivered epsilon-front. `front.counts.strict_front_points` is the plain front of the delivered designs. Only the last one is a Pareto front in the usual sense.
3. Two recommended designs can differ: the pick of the weights (`recommended.hsc`) and the pick of the trade-off text.
4. Units: CapEx in million USD, as a study estimate; OpEx in million USD per year; CO2e in kg per tonne of product.
5. Once line 2 has started, the files whose names begin with `attempt_` belong to line 1.
6. In `status.jsonl`, `deadline_s` is the time limit of a stage, not the time it took.
7. A line of the ledger whose `converged` is false is a design that the search tried and HYSYS did not solve. Its numbers do not count, but it used one place of the budget.
8. The path of the result holds two ids: RUN_ID under `search` is the chain's, and the `run_id` inside `paper_summary.json` is the search program's own.

## The other files of a run folder

A first reading needs none of them. They are here so that no file is a riddle.

| Where | Files | What they are |
|---|---|---|
| the run folder | `run_case_command.json`, `run_case_command_search.json`, `run_case_log.jsonl`, `spec_loop_log.jsonl` | the commands of line 1 and line 2 as recorded; the chain's own diary: a row for each start, each stage's time limit and each end; and the diary of the stages `fork`, `d0` and `loop` |
| the run folder | `stage_NAME.out.txt`, `stage_NAME.err.txt` | what each stage printed; open them after a fault |
| the run folder | `attempt_prompt_audit.txt`, `attempt_use_beside_limits.json`, `audit\attempt_no_cs4_audit.json` | line 1's copies of the files that line 2 writes again |
| the run folder | `search_stopped_1` and so on | the records of a search that stopped before it began and was started again |
| `agents` | one file for each call of a model in line 1, and `llm_calls.jsonl` | what was asked and what was answered |
| `fork` | `fork_input.json`, `outputs`, `logs` | the record of what the fork ran on (the drawing and its hash); the first flowsheet as built from the drawing (a `.hsc` file) with the script that built it; and the steps of the reading |
| `loop\RUN_ID` | `built.hsc`, `work.hsc`, `checkpoints`, `write_log.jsonl`, `export` | steps on the way to the base case. Only `base\base.hsc` is the accepted case |
| `accept\RUN_ID` | `accepted.hsc`, `gate_record.json`, `review.json` | the accepted case, the check of the product claim, and the remarks of the reviewer |
| `base` | `plain_base.json`, `gate_inputs.json`, `lookup.json`, `physical.json`, `spec_manifest.json` and copies of the records | what the search needs of the base case |
| `search\RUN_ID` | `run_manifest.json`, `variables.json`, `settings_resolved.json`, `agents`, `audit`, `work` | the search program's own record, the variables as chosen, the settings as read from the workbook, and the records of its model calls |
| `search\RUN_ID\search\NAME` | `evaluations.jsonl`, `search.json`, `screening.json`, `hv_history.csv`, `hv_curve.csv`, `basis_sheet.md`, `a3_tradeoff.json`, `verified`, `pareto\point_N.json` | the full ledger, the search's record of its phases, the tables of how the front grew, the design basis as a page, and the case of each second solve |
