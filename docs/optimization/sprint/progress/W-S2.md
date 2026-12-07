FOR THE ADVISING SESSION: pieces 0 and 1 are done and reviewed (piece 1: the source workbook's layout, its three preview workbooks under `C:\work\workbook_inputs_preview\piece1\`, self-check exit 0, three readers fixed once); piece 2, the pin of `to-json`, is next. I ask nothing. 15:35 UTC, Mon 7 Dec.

# W-S2: the workbook inputs (progress note)

Branch folder: `C:\work\Sketch2Simulation_FYR_fork\.claude\worktrees\w-s2-workbook-inputs-cdaa4d`.
Branch: `sprint/w-s2-workbook-inputs`, cut from `9f6b2e6e18f30a5f19e6930f5e36d706ce04a71a` (amendment 226, section 226.6, item 1).
Preview folder: `C:\work\workbook_inputs_preview` (the early look and my trial conversions; outside the repository).
Order: amendment 226, sections 226.4 to 226.9, in `briefs/AMENDMENTS.md` on `origin/sprint/dec7` (937f2f06). Start text: page 18 of `startup/`.

## RESUME

- My folder: `C:\work\Sketch2Simulation_FYR_fork\.claude\worktrees\w-s2-workbook-inputs-cdaa4d` (branch `sprint/w-s2-workbook-inputs`). Below, `<branch folder>` means this path.
- Done:
  - Piece 0, the base. W-S1's 13 files came over by path from `215a5a12` in one commit, 8950aaf2 (pushed). The package and the two test files had 0 diff lines against `215a5a12` at 14:59 UTC.
  - Piece 0, the runs. `self-check` and, for each of the seven cases, `from-json` and `compare`. All end with exit 0 (section "Piece 0"). No mend of the package was needed for today's loaders.
  - Piece 0, the review: one reader on the order's rules (it changed no code). One must (the RESUME lacked my folder's path) and eight shoulds, all on this note, fixed once in 5b2ba8ee.
  - Piece 1, the source workbook (section "Piece 1"): its catalogue, `source-new`, `source_convert.to_tables` and the writer, the self-check's seven `source_*` checks, and `tests/optim/test_case_sheet_source.py`. The three preview workbooks stand in `C:\work\workbook_inputs_preview\piece1\`, and the message with their paths went to the advising session at about 15:14 UTC. The review: three readers, fixed once. All in the commit "W-S2: piece 1" after 5b2ba8ee.
- Next:
  - Piece 2: `to-json --source-sheet` fills an empty `source_sheet_sha256` with the given file's SHA-256 and the record says so; a typed one is checked as today; without `--source-sheet` an empty one stays a refusal. The self-check covers both ways; the tests are written.
  - Then pieces 3 to 5 in order (226.6, items 5 to 7), each with its review, commit, push and line.
  - Open for piece 4, from piece 1's review: the source reader refuses a line id given twice, a parts row whose `line_id` names no line, and a `converted_from` that names no line; `source-from-json` checks the drawing record's `source_sheet` (its file name and its SHA-256) against the source file's raw bytes, because the workbook does not hold it.
  - Layout: I change the source workbook's layout once when Haochen's words come through the advising session.
- A successor must know:
  - A marker `logs\notes_A\HYSYS_IN_USE_*.md` of the main checkout stands. Haochen's runs of record go on all three machines. So no pytest: look with `Test-Path` before every test run, and never read the marker files. The advising session says by message when the marker is gone. Then run the QUICK FILES (the owed test files of the block "Pushed without a test run on machine A", 226.6 item 8), mend once and clear the block.
  - Allowed under the marker: the package's own commands and `-PrintOnly` of my own run script in my own folder; plain Python in one process that calls the package (never a test function).
  - The source workbook of cs4 in the preview was written with the writer alone (226.6 item 3), by a plain Python call in one process: `source_convert.to_tables(source, drawing)` on cs4's `source.json` and `drawing.json` (read with `commands.parse_json`), then `writer.workbook_bytes(writer.build_workbook(tables, catalogue.SOURCE_SHEETS))`, written with mode `xb` to `C:\work\workbook_inputs_preview\piece1\source_cs4.xlsx`. The other two by the package's commands: `source-new C:\work\workbook_inputs_preview\piece1\source_empty.xlsx` and `from-json --answers case_studies\cs4\answers.json --reactions case_studies\cs4\reactions.json C:\work\workbook_inputs_preview\piece1\case_cs4.xlsx`. Piece 4 brings the command `source-from-json`.
  - The command form: `Push-Location <branch folder>; $env:PYTHONPATH = '<branch folder>'; C:\work\Sketch2Simulation_FYR_fork\.venv\Scripts\python.exe -m sketch2sim.optim.case_sheet <command and its arguments>; Pop-Location`. Piece 0's two commands: `from-json --answers case_studies\CASE\answers.json [--reactions case_studies\CASE\reactions.json] --record C:\work\workbook_inputs_preview\piece0\CASE\sheet_conversion.json C:\work\workbook_inputs_preview\piece0\CASE\case_CASE.xlsx`, then `compare --workbook <that workbook> --answers <the same answers file> [--reactions <the same reactions file>]`. `--reactions` is for cs4 alone.
  - pytest, when allowed: name only the owed files, with `-p no:cacheprovider` and `--basetemp <branch folder>\.w_s2_pytest`. That folder is never added, and it is deleted after each run.
  - The six sets (Test1 to Test6): no value of a set leaves the cases' files. Of a set I write its label, a key, a sheet and a cell, a count, a hash and an exit code, and nothing else. The folders `C:\work\workbook_inputs_preview\piece0\Test1` to `Test6` hold the sets' values in workbooks (226.7, item 4, allows my trial conversions there). No reader may open them, and no message may point at them. Piece 1's message names only the three paths under `piece1\`.
  - The chain accepts a file under `runs\RUNNAME.sheets\` (to be written out in full at piece 3, as its done-line reading). `check_arguments` of `tools/sprint/run_case.py` refuses an input inside the run folder by `Path.is_relative_to(args.run_folder)`, which compares whole path parts, so `runs\RUNNAME.sheets\answers.json` is not inside `runs\RUNNAME`. The bench paths are refused by `under()`, which refuses a path when a bench path is that path or one of its parent folders. No bench path is the root, `runs\` itself or a folder `runs\*.sheets`: the bench list at 937f2f06 names only certain run folders under `runs\`. So no file under `runs\RUNNAME.sheets\` is under a bench path.

## Pushed without a test run on machine A

A marker stood at each of these pushes (RULES.md, section 6). Each line names the commit and the test files owed for it.

- 8950aaf2: W-S1's package and its two test files, by path from `215a5a12`. Owed: `tests/optim/test_case_sheet.py`, `tests/optim/test_case_sheet_edges.py`.
- d6626062 and 5b2ba8ee: this note only. Nothing owed.
- The commit "W-S2: piece 1" (after 5b2ba8ee): the package (catalogue, reader, writer, commands, examples, selfcheck, `__init__`, `__main__`, the new `source_convert.py`) and the new test file. Owed: `tests/optim/test_case_sheet.py`, `tests/optim/test_case_sheet_edges.py`, `tests/optim/test_case_sheet_source.py`.

## Requests

None.

## Decisions received

- Amendment 226 (937f2f06, committed 14:53 UTC, Mon 7 Dec): the order of this stream (226.4 to 226.9). Read before 8950aaf2. It is the last amendment on `origin/sprint/dec7` at the fetch of 15:24 UTC.

## Questions for Haochen

None.

## Piece 0

The base: 8950aaf2 holds the 13 files of W-S1 from `215a5a12`: the package `sketch2sim/optim/case_sheet/` (`__init__.py`, `__main__.py`, `catalogue.py`, `commands.py`, `compare.py`, `convert.py`, `examples.py`, `reader.py`, `selfcheck.py`, `tables.py`, `writer.py`), `tests/optim/test_case_sheet.py` and `tests/optim/test_case_sheet_edges.py`.

The runs, at about 14:56 to 14:59 UTC, in the branch folder at 8950aaf2, by the command forms of the RESUME. `from-json` took the case's `answers.json` (for cs4 also its `reactions.json`) and wrote `C:\work\workbook_inputs_preview\piece0\CASE\case_CASE.xlsx` with its record `sheet_conversion.json` beside it. `compare` held that workbook against the same files.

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

cs4's eight lines are the whole numbers written as floats that 226.5, item 7, counts for cs4 (7 in its answers, 1 in its reactions). They are no difference (A.4): `compare` lists them as `number_type` and ends with exit 0. The places: answers `values[1].value[0]` to `values[1].value[3]`, `values[4].value`, `values[5].value[2]`, `values[5].value[3]`; reactions `reactions[0].kinetics.parameter_sets[0].constants[0].value`.

## Piece 1

The source workbook `source_CASE.xlsx` (226.6 item 3; 226.5 items 6 and 7). Four sheets, all from the catalogue in code (`catalogue.SOURCE_SHEETS`):

- `source`, one row: `case`, `citation`, `image_file`, `image_sha256` (an empty `image_sha256` is filled by the converter from the image).
- `lines`, one row per line of `values`: `id`, `quantity`, the place (`kind`, `label`, `role`, `port`, `part`), `class`, `value` (a number) or `value_text` (a text), `unit` (an empty cell is the empty unit), `basis`, `pressure_basis`; then the audit columns at the right: `converted_from`, `arithmetic`, `reading`, `value_added_in_copy`, `note`.
- `parts`, one row per part of a value that is an object or a list: `line_id`, `key` (a part under a name), `position` (an element of a list, from 1), `value` or `value_text`.
- `not_given`, one row per row that the source does not give: `quantity`, the place, `answer`.

Text columns are text cells ('@'); each closed list has its dropdown, imported from the loader; the word of `reading` is the one exception, held against the loader's check 2 by the self-check `source_readings` and a stand-in test. The drawing record's `source_sheet` is not held: the converter writes it from the source file that it writes. The oracle case's top-level `drawing` block is refused as an unknown key (226.5 item 6).

The runs, at about 15:13 UTC, in the branch folder, as the RESUME says: `source-new` exit 0, the plain Python call for cs4's source workbook exit 0, `from-json` for cs4 exit 0, `self-check` exit 0. After the review's fixes, at 15:31 UTC: `self-check` exit 0 (sixteen checks), `ruff check` of the package and the new test file clean, and `to_tables` on the seven cases' `source.json` and `drawing.json` with 0 problems each:

| Case | problems | rows of `lines` | rows of `parts` | rows of `not_given` |
|---|---|---|---|---|
| cs4 | 0 | 489 | 117 | 5 |
| Test1 | 0 | 47 | 27 | 8 |
| Test2 | 0 | 53 | 3 | 1 |
| Test3 | 0 | 65 | 175 | 0 |
| Test4 | 0 | 55 | 25 | 0 |
| Test5 | 0 | 49 | 61 | 1 |
| Test6 | 0 | 50 | 61 | 1 |

The review, three readers (the code, the tests, the order's rules), read-only, after 15:14 UTC, fixed once:

- The code: three musts, all fixed. A line id given twice is refused; an `images` or `source_sheet` object without its file or its SHA-256 is refused; the word of `reading` gets its pin (above). Its shoulds fixed: the self-check's message check covers the cells' own rules too, the self-check's table check compares all four sheets and wants no reader problem, an id that its cell refuses is not refused twice, the docstrings name no command that does not stand yet, the package docstring names `source-new` and the four sheets, and a test comment names no case. Left for piece 4: the check of `source_sheet` against the source file's bytes (RESUME, Next).
- The tests: all 47 items would pass, none vacuous. Fixed: whole-list asserts for one change and one cell rule. Left as it stands: a branch for a dropdown on a one-row sheet, which the source workbook does not use yet (the branch is right for it).
- The order's rules: no must; five shoulds, all fixed or carried: the reading pin, the docstrings, the package docstring, this note (the owed files, the runs, the exact preview calls), and the reader's checks for piece 4.

## Log

- Before 14:55 UTC: started from amendment 226. The worktree came with the branch `claude/w-s2-workbook-inputs-cdaa4d`. I cut `sprint/w-s2-workbook-inputs` at `9f6b2e6e` as the order says and work on it.
- 14:55 UTC (the commit's time): 8950aaf2, the base (piece 0), pushed. The marker stood, so it is listed in the block above.
- 14:56 to 14:59 UTC: piece 0's runs (section "Piece 0"). All exit 0.
- 15:00 UTC: `git fetch`. No amendment after 226.
- 15:03 UTC: d6626062, this note with piece 0, pushed.
- 15:04 to 15:11 UTC: piece 0's review, one reader on the order's rules (read-only git; it opened no file of a set). It found piece 0's done line met and the base exact: 8950aaf2 adds exactly the 13 files, each equal to its blob at `215a5a12`. One must: the RESUME lacked my folder's path. Eight shoulds on this note: line 1 against the RESUME, the note's own commit by its hash, the command forms and the record's path, a hash that served nothing (removed), the source of cs4's count, the sets' values in the preview folder, the reading of `under()`, and the QUICK FILES. All fixed once in this rewrite.
- 15:12 UTC: `git fetch`. No amendment after 226. The marker stands.
- 15:13 UTC: piece 1's three preview workbooks written (section "Piece 1"); the message with their three paths sent to the advising session at about 15:14 UTC.
- 15:14 to 15:31 UTC: piece 1's review by three readers; their findings fixed once.
- 15:24 UTC: `git fetch`. No amendment after 226. The marker stands.
