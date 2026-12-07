FOR THE ADVISING SESSION: pieces 0, 1 and 2 are done and reviewed; piece 2 (the pin, `from-json --empty-pin` and the first way of `case-to-json`) goes in the commit "W-S2: piece 2" after eccf0065. Piece 3, the run script, is next. Two requests wait for your ruling (section "Requests"): may I run `ruff check`, and the format check of CI at the merge. 16:03 UTC, Mon 7 Dec.

# W-S2: the workbook inputs (progress note)

Branch folder: `C:\work\Sketch2Simulation_FYR_fork\.claude\worktrees\w-s2-workbook-inputs-cdaa4d`.
Branch: `sprint/w-s2-workbook-inputs`, cut from `9f6b2e6e18f30a5f19e6930f5e36d706ce04a71a` (amendment 226, section 226.6, item 1).
Preview folder: `C:\work\workbook_inputs_preview` (the early look and my trial conversions; outside the repository).
Order: amendment 226, sections 226.4 to 226.9 (937f2f06), with the rulings of amendment 227 (7ef36dc4), in `briefs/AMENDMENTS.md` on `origin/sprint/dec7`. Start text: page 18 of `startup/`, as 227 corrected it.

## RESUME

- My folder: `C:\work\Sketch2Simulation_FYR_fork\.claude\worktrees\w-s2-workbook-inputs-cdaa4d` (branch `sprint/w-s2-workbook-inputs`). Below, `<branch folder>` means this path.
- Done:
  - Piece 0, the base. W-S1's 13 files came over by path from `215a5a12` in one commit, 8950aaf2 (pushed). The package and the two test files had 0 diff lines against `215a5a12` at 14:59 UTC.
  - Piece 0, the runs. `self-check` and, for each of the seven cases, `from-json` and `compare`. All end with exit 0 (section "Piece 0"). No mend of the package was needed for today's loaders.
  - Piece 0, the review: one reader on the order's rules (it changed no code). One must (the RESUME lacked my folder's path) and eight shoulds, all on this note, fixed once in 5b2ba8ee.
  - Piece 1, the source workbook (section "Piece 1"): its catalogue, `source-new`, `source_convert.to_tables` and the writer, the self-check's seven `source_*` checks, and `tests/optim/test_case_sheet_source.py`. The three preview workbooks stand in `C:\work\workbook_inputs_preview\piece1\`, and the message with their paths went to the advising session at about 15:14 UTC. The review: three readers, fixed once. All in eccf0065, pushed; the line went to the advising session at about 15:34 UTC.
  - Piece 2, the pin (section "Piece 2"): `to-json --source-sheet` checks a typed `source_sheet_sha256` and fills an empty one at its place, and the record says `typed` or `filled`; without a source file an empty pin stays the loader's refusal; `from-json --empty-pin` and `compare --empty-pin` (227.3 item 1 (c)); the first way of `case-to-json` (227.3 item 3); the self-check `pin`; `tests/optim/test_case_sheet_pin.py`. Its review: two readers, no must, fixed once. In the commit "W-S2: piece 2" after eccf0065.
- Next:
  - Piece 3, the run script (226.6 item 5 with 227.3 items 3 to 6). Its draft stands at `C:\work\workbook_inputs_preview\scratch\run_case_study.ps1` (the original beside it as `run_case_study.orig.ps1`); it goes into the tree at piece 3's start. Then pieces 4 and 5 (226.6 items 6 and 7 with 227.3), each with its review, commit, push and line.
  - Open for piece 4, from piece 1's review: the source reader refuses a line id given twice, a parts row whose `line_id` names no line, and a `converted_from` that names no line; `source-from-json` checks the drawing record's `source_sheet` (its file name and its SHA-256) against the source file's raw bytes, because the workbook does not hold it. Its draft: `C:\work\workbook_inputs_preview\scratch\draft_source_from_tables.py`.
  - Open for piece 4, from piece 2's review: `--source-sheet` becomes one of two ways. Both ways together, or neither, is then a refusal with exit 3 and one line that names the flags, not a usage error (227.3 item 3 says "refusal"; exit 3 is the package's refusal). The test id `no_source_file` of `test_case_sheet_pin.py` changes with it. The image's SHA-256 cell is checked where typed and filled where empty; the record names its way under `image_sha256_cell` and holds `source_workbook` and `image`, each with its file and SHA-256 (the run script reads `workbook` and `source_workbook`).
  - Layout: I change the source workbook's layout once when Haochen's words come through the advising session.
- A successor must know:
  - The stream's folder is `C:\work\Sketch2Simulation_FYR_fork\.claude\worktrees\w-s2-workbook-inputs-cdaa4d`. Open the session on that folder and go on there with `git pull --ff-only` (the branch tracks `origin/sprint/w-s2-workbook-inputs` since about 15:36 UTC). Never open a second folder on the branch, never use `--ignore-other-worktrees`, never remove or move a worktree. If the app put you into another folder, change nothing there, tell the advising session, and stop (227.2 item 5).
  - No pytest on machine A until an amendment names machine A and the hour (227.2 item 1). A `Test-Path` that prints `False` does not free me, and a message alone does not either: the marker of the main checkout is the advising session's own. Never read the marker files. When that amendment comes, run the QUICK FILES (the owed test files of the block "Pushed without a test run on machine A", 226.6 item 8), mend once and clear the block.
  - What I start (227.2 item 2): the package's commands; plain Python in one process that calls the package (never a test function), and plain Python that compiles my files with `ast` (it runs none of them); the run script `case_studies\run_case_study.ps1` and its copy only with `-PrintOnly`. No Excel and no program through COM (openpyxl alone). No worktree command, no git command with the main checkout as its folder, no marker written or removed. `ruff check` is not in that list: I ran it up to about 15:40 UTC and start it no more until the advising session names it (section "Requests").
  - Outside my folder I touch the preview folder `C:\work\workbook_inputs_preview` alone (page 18, Environment). My drafts and check scripts stand in its folder `scratch\`. Until 15:59 UTC they stood in the app's scratch folder of this session; that was a second folder, which page 18 does not allow. None of them held a value of a set. I moved them, and that folder now holds nothing of this work (Log).
  - Readers (227.2 item 3): each reader's prompt holds, word for word, the folders that it never opens (the list of page 18's paragraph Environment, `C:\work\s2s_final`, `C:\work\s2s_reading`, and the whole of `C:\work\workbook_inputs_preview`, whose folders `piece0\Test1` to `Test6` and `piece2\Test1` to `Test6` hold sets' values), page 18's rule on the six sets, and the words "run nothing but git reads and file reads in this folder; quote no value of Test1 to Test6 in your answer".
  - The source workbook of cs4 in the preview was written with the writer alone (226.6 item 3), by a plain Python call in one process: `source_convert.to_tables(source, drawing)` on cs4's `source.json` and `drawing.json` (read with `commands.parse_json`), then `writer.workbook_bytes(writer.build_workbook(tables, catalogue.SOURCE_SHEETS))`, written with mode `xb` to `C:\work\workbook_inputs_preview\piece1\source_cs4.xlsx`. The other two by the package's commands: `source-new C:\work\workbook_inputs_preview\piece1\source_empty.xlsx` and `from-json --answers case_studies\cs4\answers.json --reactions case_studies\cs4\reactions.json C:\work\workbook_inputs_preview\piece1\case_cs4.xlsx`. Piece 4 brings the command `source-from-json`.
  - The command form: `Push-Location <branch folder>; $env:PYTHONPATH = '<branch folder>'; C:\work\Sketch2Simulation_FYR_fork\.venv\Scripts\python.exe -m sketch2sim.optim.case_sheet <command and its arguments>; Pop-Location`. Piece 0's two commands: `from-json --answers case_studies\CASE\answers.json [--reactions case_studies\CASE\reactions.json] --record C:\work\workbook_inputs_preview\piece0\CASE\sheet_conversion.json C:\work\workbook_inputs_preview\piece0\CASE\case_CASE.xlsx`, then `compare --workbook <that workbook> --answers <the same answers file> [--reactions <the same reactions file>]`. `--reactions` is for cs4 alone.
  - pytest, when allowed: name only the owed files, with `-p no:cacheprovider` and `--basetemp <branch folder>\.w_s2_pytest`. That folder is never added, and it is deleted after each run.
  - The six sets (Test1 to Test6), as page 18 has it with 227.2 item 4. No value of a set leaves the cases' files: no number, no name of a species, a stream, a unit or a process, and no words of a citation, in code, tests, this note, a commit message, a message or a reader's prompt. Of a set I write its label, a key, a sheet and a cell, a count, a hash, an exit code, and the code word and the place of a line that a package command prints, as printed (key names and positions, no value), and nothing else. I read a set's file only through the package's commands or through a script that prints key names, types, counts and hashes; a boolean is a count of 1 or 0 of a comparison that holds, and carries no value. If a command or a traceback prints a value of a set, I copy nothing of it anywhere, write here only "a command printed a value of TestN; nothing copied", and mend the command before its next run. The preview folders `piece0\Test1` to `Test6` and `piece2\Test1` to `Test6` hold the sets' values in workbooks (226.7 item 4 allows my trial conversions there). No reader may open them, and no message may point at them. Piece 1's message names only the three paths under `piece1\`.
  - The chain accepts a file under `runs\RUNNAME.sheets\` (to be written out in full at piece 3, as its done-line reading). `check_arguments` of `tools/sprint/run_case.py` refuses an input inside the run folder by `Path.is_relative_to(args.run_folder)`, which compares whole path parts, so `runs\RUNNAME.sheets\answers.json` is not inside `runs\RUNNAME`. The bench paths are refused by `under()`, which refuses a path when a bench path is that path or one of its parent folders. No bench path is the root, `runs\` itself or a folder `runs\*.sheets`: the bench list at 937f2f06 names only certain run folders under `runs\`. So no file under `runs\RUNNAME.sheets\` is under a bench path.

## Pushed without a test run on machine A

No amendment has yet named machine A and the hour for pytest (227.2 item 1; RULES.md section 5, the bullet Quiet machines), so no test file ran for these pushes. The block grows with each commit until that amendment comes. Each line names the commit and the test files owed for it.

- 8950aaf2: W-S1's package and its two test files, by path from `215a5a12`. Owed: `tests/optim/test_case_sheet.py`, `tests/optim/test_case_sheet_edges.py`.
- d6626062 and 5b2ba8ee: this note only. Nothing owed.
- eccf0065, piece 1: the package (catalogue, reader, writer, commands, examples, selfcheck, `__init__`, `__main__`, the new `source_convert.py`) and the new test file. Owed: `tests/optim/test_case_sheet.py`, `tests/optim/test_case_sheet_edges.py`, `tests/optim/test_case_sheet_source.py`.
- The commit "W-S2: piece 2" (after eccf0065): `commands.py`, `__main__.py`, `__init__.py`, `selfcheck.py` and the new test file. Owed: `tests/optim/test_case_sheet.py`, `tests/optim/test_case_sheet_edges.py`, `tests/optim/test_case_sheet_source.py`, `tests/optim/test_case_sheet_pin.py`.

## Requests

1. `ruff check` on my files (16:03 UTC). It is one process that reads the files and runs none of them; CI runs it too. It is not in the list of 227.2 item 2, so I start it no more until you name it. Until then I check by plain Python: each file compiles (`ast`), no import stands unused, no line passes 120 characters.
2. CI's format check at the merge into main (16:03 UTC). `.github/workflows` runs `ruff format --check sketch2sim/ tests/ tools/` on a pull request to main, with the line length 88 of `pyproject.toml`. The package and its tests, W-S1's lines as much as mine, are written to 120 characters, so that check would ask to reformat them. I reformat nothing now; it waits for your ruling at the merge.

## Decisions received

- Amendment 226 (937f2f06, committed 14:53 UTC, Mon 7 Dec): the order of this stream (226.4 to 226.9). Read before 8950aaf2.
- Amendment 227 (7ef36dc4, committed 15:26 UTC; read at about 15:35 UTC, before piece 2; the last amendment at the fetch of 15:34 UTC). It binds from piece 2 on. What it rules for me: no pytest on machine A until an amendment names machine A and the hour (227.2 item 1); what I start, and the words of a reader's prompt (227.2 items 2 and 3); two additions on the six sets (227.2 item 4); a successor's folder and the upstream, which I set at about 15:36 UTC (227.2 items 5 and 6); in `case_studies_excel` the pin's cell of every case workbook is empty and filled by the converter, the image's SHA-256 of every source workbook is typed and checked, and `from-json` gets a flag that leaves the pin's cell empty (227.3 item 1); an empty pin with `--source-sheet` is filled at its place (227.3 item 2); the one converter command `case-to-json --case-workbook FILE --out FOLDER` with either `--source-sheet FILE` or `--source-workbook FILE --image FILE`, and the three keys of the `drawing.json` that it writes (227.3 item 3); the exact rule of a case's form (227.3 item 4); the lines of `-PrintOnly` (227.3 item 5); the refusals of the new names (227.3 item 6); the lines of `.gitattributes` and `.gitignore` (227.3 item 7); the chain's own `answer_problems` in the test of the Excel copy, and one plain Python line for piece 4's done line (227.3 item 8); the README of `case_studies_excel` (227.3 item 9); smaller points (227.3 item 10). And 227.4 item 4: `case_studies/run_case_study.ps1`, `case_studies/show_runs.ps1`, `tests/optim/test_case_study_scripts.py` and `case_studies/README.md` pass to W-S2.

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

## Piece 2

The pin `source_sheet_sha256` (226.6 item 4, with 227.3 items 1 to 3), built from about 15:36 to 15:42 UTC:

- `to-json --source-sheet`: a typed pin is checked against the file's SHA-256 (a pin of another file stops with the code `source_sheet` at the cell, nothing written); an empty pin is filled with it, at its place after `status`, so that the file comes back byte for byte. A file that fills an empty pin must first pass the source format's check (`check_source` of the loader): else one line per problem, `source_loader` with `"file": "source"`, its place (`where`) and the loader's code word, never the check's text. The record holds `"source_sheet_sha256_cell": "typed"` or `"filled"`. Without `--source-sheet` an empty pin stays a refusal: the answers loader's line `answers_loader` at the case sheet's cell `E2`, with `"where": "source_sheet_sha256"` and `"loader_code": "format"`, and the folder made is removed.
- `from-json --empty-pin` writes the case workbook with the pin's cell empty and holds the rest; its record holds `"source_sheet_sha256_cell": "left empty"`. `compare --empty-pin` leaves the key out of the comparison (without the flag such a workbook gives exit 4, the line `absent` at `source_sheet_sha256`).
- `case-to-json --case-workbook FILE --out FOLDER --source-sheet FILE`, the first way of 227.3 item 3: it converts as `to-json --source-sheet` does, its record names the command `case-to-json`, and it refuses a folder that holds a file of any of its five fixed names (`source.json`, `answers.json`, `reactions.json`, `drawing.json`, `sheet_conversion.json`). Without its source file it is a usage error for now (exit 2): the flag is required while there is one way. Piece 4 adds the second way (`--source-workbook FILE --image FILE`); both together, or neither, then is a refusal with exit 3 (RESUME, Next).
- The self-check `pin` (seventeen checks now): both ways, in memory, the cell of the refusal by the catalogue's column order, and the source format's check. `self-check` exit 0 at about 15:39 UTC and again at about 15:56 UTC, after the review's fixes.

The trial, at about 15:40 UTC, with the package's commands only, into `C:\work\workbook_inputs_preview\piece2\CASE\`: `from-json --empty-pin` of the case's answers (and cs4's reactions), `compare --empty-pin` and `compare` without the flag, `case-to-json --source-sheet` with the case's `source.json`, and `to-json` without a source file.

| Case | `from-json --empty-pin` | `compare --empty-pin` | `compare` | `case-to-json` | `to-json`, no source |
|---|---|---|---|---|---|
| cs4 | 0 | 0 (8 lines `number_type`) | 4 | 0 | 3 (`answers_loader`) |
| Test1 | 0 | 0 | 4 | 0 | 3 (`answers_loader`) |
| Test2 | 0 | 0 | 4 | 0 | 3 (`answers_loader`) |
| Test3 | 0 | 0 | 4 | 0 | 3 (`answers_loader`) |
| Test4 | 0 | 0 | 4 | 0 | 3 (`answers_loader`) |
| Test5 | 0 | 0 | 4 | 0 | 3 (`answers_loader`) |
| Test6 | 0 | 0 | 4 | 0 | 3 (`answers_loader`) |

For each of the seven, a script that prints booleans only (a boolean is a count of 1 or 0 of a comparison that holds; it carries no value of a set): the converted `answers.json` equals the case's file by value, with the same key order; its pin is the SHA-256 of the case's `source.json`; the reactions are equal (cs4) or absent (the six sets); the record says `filled` and `case-to-json`. All true. On made-up files (`piece2\made_up\`): the converted file equals the original byte for byte, with the pin's cell and all eleven source_ref cells emptied (both fills from the one source file).

The review, two readers (the code with the tests; the order's rules), read-only, from about 15:43 to 15:58 UTC, fixed once:

- The code and the tests: no must. Fixed: a file that fills an empty pin must pass the source format's check (`source_loader`, above); the five fixed names of `case-to-json` are written out in the test, not taken from the constant under test; new tests for an empty pin with a source file that is not JSON (`json`) or missing (`unreadable`), and for one that is not a source sheet; the record's key `source_sheet_sha256_cell` (the answers file's `source_sheet_sha256` holds a hash, the record's a word); `__all__` sorted; the self-check's docstring wrapped; the self-check takes the refusal's cell from the catalogue, not from the reader's own map; the docstrings say that `case-to-json` makes its folder where it is missing. Carried to piece 4: both ways, or neither, as a refusal (RESUME, Next). Not taken: the pin column's `trimmed` mark (a pin with a space at one end stops as `source_sheet` with a source file, or as `answers_loader` without one, both at `E2`; W-S1's catalogue stays as it is). For the merge: CI's format check (Requests, item 2).
- The order's rules: no must. Fixed in this note: the ground of the block "Pushed without a test run on machine A" (227.2 item 1); the six sets as page 18 has them, with `piece2\Test1` to `Test6`; the drafts out of the app's scratch folder into the preview folder (RESUME); the reading of a boolean (above); both ways or neither as a refusal in piece 4; `ruff check` named, with a request; 227 in the line "Order:" and 227.4 item 4 under "Decisions received". In the tests: the exact list of `filled_source_ref`, and a test of `case-to-json` with a reaction.

The trial of these fixes, at about 15:57 UTC, by the package's commands on its made-up examples alone (`C:\work\workbook_inputs_preview\scratch\trial_piece2_fixes.py`, writing under `piece2\made_up_fixes\`): each new test's expected lines and exit codes came out as written, for `to-json` and for `case-to-json`. Then, at about 16:01 UTC, `case-to-json` again for the seven cases (`scratch\recheck_piece2.py`, from the case workbooks of the first trial into `piece2\CASE\out_fix\`): for each, exit 0, no line, and 6 of 6 comparisons hold (the four above, the record's `source_sheet_sha256_cell` is `filled`, and its command is `case-to-json`).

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
- 15:34 UTC (the commit's time): eccf0065, piece 1, pushed (owed files in the block); the line to the advising session at about 15:34 UTC.
- 15:34 UTC: `git fetch`. Amendment 227 (7ef36dc4) stands; read before piece 2 (section "Decisions received").
- About 15:36 UTC: the upstream set: `git branch --set-upstream-to=origin/sprint/w-s2-workbook-inputs` (227.2 item 6).
- About 15:36 to 15:42 UTC: piece 2 written; the trial of the seven cases (section "Piece 2").
- About 15:43 to 15:58 UTC: piece 2's review by two readers; their findings fixed once (section "Piece 2").
- 15:49 UTC: `git fetch`. No amendment after 227.
- 15:59 UTC: my drafts and check scripts copied from the app's scratch folder of this session into `C:\work\workbook_inputs_preview\scratch\`, each copy checked equal, and removed there, with the copies of five sprint pages (`AMENDMENTS.md`, `ANSWERS_FORMAT.md`, `CASE_WORKBOOK.md`, `USER_SHEET.md`, `W-S1.md`) that I had saved there to read; no file of that folder held a value of a set. From now on I use the preview folder alone.
