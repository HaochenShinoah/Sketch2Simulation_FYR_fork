FOR THE ADVISING SESSION: piece 0 is done (self-check exit 0; from-json and compare exit 0 for all seven cases), and piece 1, the layout of the source workbook, is next. I ask nothing. 15:01 UTC, Mon 7 Dec.

# W-S2: the workbook inputs (progress note)

Branch folder: `C:\work\Sketch2Simulation_FYR_fork\.claude\worktrees\w-s2-workbook-inputs-cdaa4d`.
Branch: `sprint/w-s2-workbook-inputs`, cut from `9f6b2e6e18f30a5f19e6930f5e36d706ce04a71a` (amendment 226, section 226.6, item 1).
Preview folder: `C:\work\workbook_inputs_preview` (the early look and my trial conversions; outside the repository).
Order: amendment 226, sections 226.4 to 226.9, in `briefs/AMENDMENTS.md` on `origin/sprint/dec7` (937f2f06). Start text: page 18 of `startup/`.

## RESUME

- Done:
  - Piece 0, the base. W-S1's 13 files came over by path from `215a5a12` in one commit, 8950aaf2 (pushed). Since then the package and the two test files have 0 diff lines against `215a5a12`.
  - Piece 0, the runs. `self-check` and, for each of the seven cases, `from-json` and `compare`. All end with exit 0 (section "Piece 0"). No mend of the package was needed for today's loaders.
- Next:
  - The review of piece 0 (it changed no code: one light reader on the order's rules), then a line to the advising session.
  - Piece 1: the source workbook's catalogue and writer in the package. Then three workbooks go into `C:\work\workbook_inputs_preview\piece1\`: the empty source workbook, cs4's source workbook and cs4's case workbook. Then a message with the three full paths. I do not wait for an answer. I change the layout once when Haochen's words come through the advising session.
  - Then pieces 2 to 5 in order (226.6, items 4 to 7), each with its review, commit, push and line.
- A successor must know:
  - A marker `logs\notes_A\HYSYS_IN_USE_*.md` of the main checkout stands. Haochen's runs of record go on all three machines. So no pytest: look with `Test-Path` before every test run, and never read the marker files. The advising session says by message when the marker is gone. Then run the QUICK FILES, mend once and clear the block below.
  - Allowed under the marker: the package's own commands (`self-check`, `from-json`, `compare` and the rest) and `-PrintOnly` of my own run script in my own folder.
  - The command form: `Push-Location <branch folder>; $env:PYTHONPATH = '<branch folder>'; C:\work\Sketch2Simulation_FYR_fork\.venv\Scripts\python.exe -m sketch2sim.optim.case_sheet self-check; Pop-Location`.
  - pytest, when allowed: name only the owed files, with `-p no:cacheprovider` and `--basetemp <branch folder>\.w_s2_pytest`. That folder is never added, and it is deleted after each run.
  - The six sets (Test1 to Test6): no value of a set leaves the cases' files. Of a set I write its label, a key, a sheet and a cell, a count, a hash and an exit code, and nothing else.
  - The chain accepts a file under `runs\RUNNAME.sheets\`. `check_arguments` of `tools/sprint/run_case.py` refuses an input inside the run folder by `Path.is_relative_to(args.run_folder)`, which compares whole path parts. So `runs\RUNNAME.sheets\answers.json` is not inside `runs\RUNNAME`. The bench paths are refused by `under()`, also by `is_relative_to`, and none of them ends in `.sheets`. (Piece 3 will write this out in full as its done-line reading.)

## Pushed without a test run on machine A

A marker stood at each of these pushes (RULES.md, section 6). Each line names the commit and the test files owed for it.

- 8950aaf2: W-S1's package and its two test files, by path from `215a5a12`. Owed: `tests/optim/test_case_sheet.py`, `tests/optim/test_case_sheet_edges.py`.
- The commit of this note: the note only. Nothing owed.

## Requests

None.

## Decisions received

- Amendment 226 (937f2f06, committed 14:53 UTC, Mon 7 Dec): the order of this stream (226.4 to 226.9). Read before 8950aaf2. It is the last amendment on `origin/sprint/dec7` at the fetch of 15:00 UTC.

## Questions for Haochen

None.

## Piece 0

The base: 8950aaf2 holds the 13 files of W-S1 from `215a5a12`: the package `sketch2sim/optim/case_sheet/` (`__init__.py`, `__main__.py`, `catalogue.py`, `commands.py`, `compare.py`, `convert.py`, `examples.py`, `reader.py`, `selfcheck.py`, `tables.py`, `writer.py`), `tests/optim/test_case_sheet.py` and `tests/optim/test_case_sheet_edges.py`.

The runs, at about 14:56 to 14:59 UTC, in the branch folder at 8950aaf2. `from-json` took the case's `answers.json` (for cs4 also its `reactions.json`) and wrote `C:\work\workbook_inputs_preview\piece0\CASE\case_CASE.xlsx` with its record. `compare` held that workbook against the same files.

- `self-check`: exit 0.

| Case | `from-json` | `compare` | lines of `compare` |
|---|---|---|---|
| cs4 | 0 | 0 | 8, all `number_type` (below) |
| Test1 | 0 | 0 | 0 |
| Test2 | 0 | 0 | 0 |
| Test3 | 0 | 0 | 0 |
| Test4 | 0 | 0 | 0 |
| Test5 | 0 | 0 | 0 |
| Test6 | 0 | 0 | 0 |

cs4's eight lines are the known whole numbers written as floats, which are no difference: answers `values[1].value[0]` to `values[1].value[3]`, `values[4].value`, `values[5].value[2]`, `values[5].value[3]`; reactions `reactions[0].kinetics.parameter_sets[0].constants[0].value`.

The SHA-256 of cs4's workbook from piece 0 is `A72E765231B3BC29E2D59FA6F94F364B6B2DB6144DC9B74FE25919B15FC2ADEB`.

## Log

- Before 14:55 UTC: started from amendment 226. The worktree came with the branch `claude/w-s2-workbook-inputs-cdaa4d`. I cut `sprint/w-s2-workbook-inputs` at `9f6b2e6e` as the order says and work on it.
- 14:55 UTC (the commit's time): 8950aaf2, the base (piece 0), pushed. The marker stood, so it is listed in the block above.
- 14:56 to 14:59 UTC: piece 0's runs (section "Piece 0"). All exit 0.
- 15:00 UTC: `git fetch`. No amendment after 226.
