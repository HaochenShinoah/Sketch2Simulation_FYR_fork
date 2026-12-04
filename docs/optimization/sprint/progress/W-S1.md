FOR THE ADVISING SESSION: the early look is ready (the empty template and the bench case's filled workbook, paths below, sent to you at 19:19 UTC) and all six commands and the self-check exist and pass 29 stand-in tests; I ask for Haochen's words on the layout when he has opened the two workbooks; 19:30 UTC, Fri 4 Dec.

# W-S1: the case workbook (progress note)

Branch folder: `C:\work\Sketch2Simulation_FYR_fork\.claude\worktrees\nifty-mcnulty-5a7584` (branch `sprint/w-s1-case-sheet`, cut from `origin/sprint/dec7` at `da2e6bb6`).
Run folder: `C:\work\w_s1_run` (a plain export of build `69fe5de`; it stands until the re-cut). Preview folder: `C:\work\case_workbook_preview`.
Brief: `briefs/CASE_WORKBOOK_2026-12-04.md`. Start prompt: `startup/11_PROMPT_case_workbook.md`.

## RESUME

- Done (first push, see the log for its commit): the package `sketch2sim/optim/case_sheet/` with the catalogue, the strict reader, the writer, the conversion both ways, the comparison, the six commands (`new`, `check`, `to-json`, `from-json`, `roundtrip`, `compare`) and `self-check`; the made-up examples; the test file `tests/optim/test_case_sheet.py` (29 tests, all pass in the run folder at 19:28 UTC, no marker standing).
- The early look: `C:\work\case_workbook_preview\case_template.xlsx` (the empty workbook of `new`) and `C:\work\case_workbook_preview\case_cs4.xlsx` (`from-json` on the committed bench answers.json and reactions.json). Nothing of that folder is committed.
- Next: wait for Haochen's words on the layout and change it once; meanwhile one review of each piece by up to three reader agents, fixed once; more stand-in tests where the readers find gaps; the done line on the three development cases from the final code; then the BUILD REQUEST.
- A successor must know: the code runs only in the run folder until the NG3 merge (the branch's tree lacks `spec_loop/answers.py` and `reaction_step.py`). Copy the package and the test file into the run folder byte for byte before each run. Run from that folder: `Push-Location C:\work\w_s1_run; $env:PYTHONPATH = 'C:\work\w_s1_run'; C:\work\Sketch2Simulation_FYR_fork\.venv\Scripts\python.exe -m sketch2sim.optim.case_sheet self-check; Pop-Location`. Pytest only when no marker `logs\notes_A\HYSYS_IN_USE_*.md` stands, with `-p no:cacheprovider --basetemp C:\work\w_s1_run\_pytest`, on `tests/optim/test_case_sheet.py` only.
- The run folder stands. Its subfolders `_out` and `_pytest` are mine (outputs of runs); nothing in its exported tree is edited.

## Requests

1. To R-S1 (`sketch2sim/optim/reaction_step.py`), no hurry, after the tag is fine: the words of a limit's quantity (`temperature`, `pressure`) and bound (`max`, `min`) live inside `read_reactions`, so the catalogue cannot import them, as section 2, item 2 of the brief asks. Please give them module-level names (for example `LIMIT_QUANTITIES` and `LIMIT_BOUNDS`). Until then the catalogue holds the two short lists itself, and two stand-in tests pin them against `read_reactions` (each word of the catalogue is taken; a word outside it is refused). For the advising session: this is the one place where a closed list is held, not imported; I ask your ruling on it.

No request addressed to W-S1 was found in the progress notes of the other branches at 19:22 UTC.

## Decisions received

- Amendment 123 (`da2e6bb6`, read at the start, 18:50 UTC): the stream, its brief and its rules.
- Amendment 124 (`ed8bd706`, read at 19:21 UTC): no marker stands on machine A, so its streams run their owed tests now (124.2, item 3); the W-S1 session started on Haochen's click (124.3). Nothing else for W-S1.
- Amendment 125 (`450bb2b2`, read at 19:21 UTC): nothing for W-S1.

## Questions for Haochen

1. For the early look, one point of the proposal that the rulings changed: the proposal says that the converter numbers an entry's id where the id cell is empty. Ruling A.1 says that an empty cell means an absent key, and the round trip needs that, so the converter numbers nothing: the person types each id (`a01`, `a02` ...), and `to-json` stops (the loader names the cell) when one is missing. If you want the numbering, say so with your words on the layout.

## Decisions taken by W-S1 (for the readers)

1. The product sheet has a `purity_rule` cell beside `purity_id`, `purity_source` and `purity_source_ref` (A.1 lists three): the purity is an answer entry, which may have a `rule`, and A.1, item 5 asks one cell for every key.
2. `compositions` and `columns` have no audit cells: their entries' audit cells are on the entry's row of `values` (or `answers_to_questions`), so each key keeps exactly one cell.
3. The condenser type has no dropdown of its own. It is typed in the `value` cell of its row of `values`, and that column holds the value of every quantity, so a dropdown there would refuse every other value. Every other closed list of A.13 is a dropdown.
4. `check` refuses a word outside its dropdown's list (code `not_in_list`): a pasted cell passes Excel's dropdown unchecked.
5. A quantity without a unit (stage count, feed stage, condenser type, package, component name) has an empty unit cell, read as the unit `""`. A DEFAULT row's empty value cell is read as `null`.
6. `reactions.json` is written when the case sheet gives `reactions_version` or a reaction sheet has a row. Its `case` is the case sheet's one `case` cell, so `from-json` refuses a reactions file whose `case` differs from the answer file's.
7. `catalyst` is one of the words `true`, `false`, `unknown`, written as `true`, `false` or `"unknown"`; `fitted_range` is `unknown` or `ranges` (the ranges on `fitted_ranges`).
8. `from-json` makes the workbook and reads it back in memory first, and writes it only when it holds both files' content (else the line `not_held` and each difference). With `--record FILE` it also writes a record `sheet_conversion.json` (the custodian's task 7 asks for one in each case folder).
9. No command writes over an existing file (code `exists`, naming the file by its role, `dest` or `record`, or by the converter's own file name).
10. A problem line is one JSON object: `code`, then `sheet` and `cell`, or `file` and `where` (a key path; a key that names a component, a species or a constant is named by its position). Exit codes: 0 done, 2 usage, 3 refused, 4 the contents differ, 5 internal.
11. Headers are found by their names, so a person may move a column; a single sheet (`case`, `product`) is read from row 2 only.

## Log

- 18:50 UTC: started; branch cut from `origin/sprint/dec7` at `da2e6bb6`; run folder made as a plain export of `69fe5de`.
- 19:19 UTC: early look written (`new` and `from-json`, both exit 0; `check` and `compare` on the filled workbook, exit 0) and its two paths sent to the advising session.
- 19:22 UTC: in the run folder, for each of the three development cases, `from-json`, `to-json` (the real loaders accept the output) and `roundtrip` end with exit 0; the converted files differ from the hand files only in the lines of the whole-valued floats that the judge counted (8, 2 and 2). This is a first reading, not the done line, which is run again from the final code.
- 19:28 UTC: `tests/optim/test_case_sheet.py`, 29 passed (run folder, no marker). My first pytest run of 19:27 wrote its temporary files under the user's temp folder (made-up values only); every later run uses `--basetemp` inside the run folder.
