# REL-S2: the clean-up of the tree of `release` (amendment 251, part 1)

## RESUME

- Stands at: steps 0 to 6 of 251.3 done; the list of step 7 is in this note; 252.3 done (commit `1fc74b5c`); 252.4 points 1 to 6 done (`69732255`, `d3378daa`, `01231ab8`, `3f7d6e12`, the README mend `771d5e9a`, `0a6dff1b`; point 6 in this note). Step 8 of 251.3, for both orders (252.4, point 7): (a), (b) and (c) done; (d) the whole suite and (e) the review run. Then (f) and step 9.
- Order: `briefs/AMENDMENTS.md`, amendment 251 (commit `f146b41` of `sprint/dec7`), section 251.3, steps 0 to 9, with 251.4 (machine A and the hour for pytest).
- Walls: those of REL-S2's start message (the sets, FREEZE.md, other folders, machine A, git, no install).

## Working folder and branch

- W: `C:\work\Sketch2Simulation_FYR_fork\.claude\worktrees\rel-s2-cleanup-06d49d`, branch `release-cleanup`, cut from R = `ad01a3d1ec25c74d78ba8cdde46ee7f21be49a7e` (the head of `origin/release`), pushed with upstream.
- N: `C:\work\wt_rel2_note`, branch `sprint/rel-s2` (from `origin/sprint/dec7` at `f146b41`); this note is its one changed file.
- Temp folder of steps 3 and 8: `C:\work\rel2_tmp` (made in step 3, removed in step 8 (f)).
- Python: `C:\work\Sketch2Simulation_FYR_fork\.venv\Scripts\python.exe` with `PYTHONPATH` = W in the same command line. Check of 0 (c): Python 3.13.17, `sketch2sim.__file__` = `W\sketch2sim\__init__.py`.

## Done (step, commit)

- Step 0: (a) `git status --short` printed nothing; `git branch --list release-cleanup sprint/rel-s2` and `git ls-remote origin refs/heads/release-cleanup refs/heads/sprint/rel-s2` printed nothing; N did not exist. `git switch -c release-cleanup ad01a3d1` in W. (b) N made by `git worktree add --no-track -b sprint/rel-s2`. (c) the Python check above. (d) `git push -u origin release-cleanup` (the branch at R).
- Step 1, THE RECORD BEFORE THE REMOVAL, at R on `release-cleanup` before any change: `tests/optim/test_case_studies.py -q --tb=no`: `18 passed in 1.02s`; `tests/optim/test_case_studies_excel.py -q --tb=no`: `60 passed in 4.61s`. So at R the workbooks of the seven cases convert to the content of the JSON files, and the JSON folders pass their own tests.
- Step 2, commit `ad180c70`: `git mv case_studies_excel case`; `git rm -r -q case_studies` (70 entries in the index: 31 renames, 39 removals). `.gitattributes`: the lines 7 and 8 became the one line `case/** -text` (still the last line). `.gitignore`: the six patterns became `case/**/~$*`, `case/**/Thumbs.db`, `case/**/desktop.ini`, and the comment above them names `case`. No carriage return in either file.
- Step 3, commit `5ccbce10`, in the temp folder `C:\work\rel2_tmp` (made at this step):
  - (a) `git mv case/CASE/downloads/CASE.png case/CASE/CASE.png` for the seven cases; the seven empty folders `downloads` were removed (each was checked empty first).
  - (b) `case/run_case_study.ps1`, lines 475, 478 and 505: the drawing is `CASE.png` in the case folder (`$caseRel + '\' + $Case + '.png'`, and `($Case + '.png')` in the two lists of needed files).
  - (c) `case_sheet/catalogue.py` line 781 (the note of the cell `image_file`): `CASE.png`; `case_sheet/examples.py` line 136: `example.png`; `tests/optim/test_case_sheet_source_reader.py` line 475 follows. Its lines 480, 481 and 489 give `--image-file` a made-up text (`downloads/made_up.png`) and pin no text of the example: left as they are.
  - (d) Read `commands.py` lines 522 to 551 and the help of `source-from-json` and `case-to-json`. `source.json`, `drawing.json`, `answers.json` (and `reactions.json` of cs4) of `case_studies/CASE` at R were written into `C:\work\rel2_tmp\json_R\CASE` in Git Bash by `git show R:PATH > FILE`; `git hash-object --no-filters` gave the blob id of `git ls-tree` for each of the 25 files. No line of them was printed. `source-from-json --source ... --drawing ... --image-file CASE.png` into `C:\work\rel2_tmp\new\CASE`: cs4 exit 0 (no output line); Test1 to Test6 exit 6 (the lines `key_order` and one line `counts`, nothing else; 2, 3, 8, 4, 2 and 2 lines `key_order`); stderr empty for all seven. The command's output went into files of the temp folder and only its code words were counted (a small script that prints the key `code` alone), so no place of a set was printed.
  - THE CHECK of (d): for each case `case-to-json --case-workbook case/CASE/case_CASE.xlsx --source-workbook (old | new) --image case/CASE/CASE.png`, into two folders: all 14 conversions ended with exit 0, with no output line and an empty stderr. Compared by value with my script (it prints, per file, "same" or the top-level key and the count of differing leaves, never a deeper key and never a value): for each of the seven cases `answers.json`, `source.json` and (cs4) `reactions.json` are the same by value; `drawing.json` differs under the top-level key `images` in 1 leaf; on both sides the pin is the SHA-256 of that side's `source.json`, `source_sheet.sha256` is the SHA-256 of that side's `source.json`, and `images.sha256` is the SHA-256 of the drawing, so the one differing leaf is the drawing's name. So every new workbook took the place of its old one (byte copies, SHA-256 checked).
- Step 4, commit `b852bc66`: one README.
  - `README.md`: "Clone and install" became "Before the first run" (the steps 2 to 6 of `case_studies/README.md` at R; its step 1 stands once, in "What you need"). "Running one case" went into "Running a case", with "What the window shows", "Where the runs stand", "Where the results go" (merged with the old "Results" section), "After a stop" and "The two lines" under it. The nine sections of `case/README.md` stand under the new heading "The case folder"; its "Words used here" went to the places where each word is used (a run: "Running a case"; a run of record: the paragraph of the two forms; `record_check`: "Limits"; the cases: "The cases of this repository"; the loaders: "A new case", step 6; `-Machine B`: the bullet of `-Machine`), and "Running a case of this folder" went into "Running a case" and "Where the results go". "Sources" went into the cs4 bullet of "The cases of this repository".
  - Rule (c): one paragraph of "Running a case" says that the script also takes a case in the JSON form, that this tree holds none, and that the seven runs of record were made from JSON files of the same content (but for the drawing's file name, "Limits") at the commit `9f6b2e6`. Checked first by `git ls-tree` alone: the 22 JSON files of `case_studies` have the same blob ids at `9f6b2e6` and at R (between the two commits only `case_studies/README.md` and the two scripts differ).
  - Rule (a), said once: the sentences that the two sources both held now stand once ("No case folder holds a HYSYS file"; line 2 only after exit 0; the converter's console file; the files that the two lines take; the light gate of the protected file, now a pointer in step 4 of "Before the first run"; "Every case runs with `--kind development`", which stays in "The cases of this repository" and which line 1 shows).
  - Parts outside the moved text that the new tree made untrue were mended, and nothing else (rule (e)): "What a case may hold" (the sheet is the settings workbook and the two workbooks of the case; "One case differs" without "in both of its forms"); "The cases of this repository" (the cs4 bullet: its workbooks were written from byte copies of the JSON originals in `dev_cases/cs4`, its settings workbook is a byte copy of the one there, `cs4.png` is the parent project's drawing; checked by blob ids: R's `case_studies/cs4` JSON files = `dev_cases/cs4`, `case/cs4/setting_cs4.xlsx` = `dev_cases/cs4/setting_cs4.xlsx`, `case/cs4/cs4.png` = `images/cs4.png`); "Project structure" (no `images/`, one line `case/`, and "the run script" in the line of `run_case.py`). The title and the names are unchanged.
  - Facts checked in `case/run_case_study.ps1` before writing: the converter's line (lines 532 to 539), the order of line 1 (545 to 548), the default run name with `_xl` (452 to 455), the names taken and the record of `-SearchOnly` only in the workbook form (653 to 668), the retry line (769), `.env` read by its length alone (585 to 591).
  - Two sentences of the README hold once step 6 is done: "a test holds cs4's [settings workbook] equal to its original" and "which a test holds equal to their conversion by value" (the new test file of step 6).
  - `source-compare` was not run on the rewritten source workbooks (the order names no such run on the sets); the README keeps the exit codes of the old page for it, since it compares the image by its SHA-256 alone (`commands.py` line 594) and the check of step 3 found every converted `source.json` the same by value.
  - `git rm case/README.md`. `case/run_case_study.ps1`: lines 6 to 9, 15 and 689; `case/show_runs.ps1`: lines 5 to 7; `tests/optim/test_case_study_scripts.py`: its pins at lines 393 and 626. No carriage return in any of these files.
- Step 5, commit `0debc6b8`: `git mv images/cs1.png tests/fixtures/cs1.png`; `git rm -r -q images` (the eight other drawings). `tests/test_offline_pipeline.py` (lines 29, 125), `tests/test_fixer_loop.py` (51), `tests/test_generated_script_runs.py` (389): `tests/fixtures/cs1.png`. `tests/optim/test_crop_oracle2.py`: line 142 passes `ROOT / "case" / "cs4" / "cs4.png"` to `verify` in place of `crop.SOURCE`, line 152 hashes that file; line 149 and `crop.json` unchanged. `verify` reported no difference (the test passed): it reads the source's bytes and checks them against the SHA-256 of `crop.json`, never the path. `run_workflow.ipynb`: line 14 names `case/cs4/cs4.png`; line 35 is `image_path=\"case/cs4/cs4.png\",   # cs4 aromatics`; the notebook still parses as JSON (4 cells). Before the commit: the 4 test files, 26 passed.
- Step 6, commit `94da854e`: the tests.
  - New `tests/optim/test_case_folder.py`, 37 tests, from the two old files, which went by `git rm` (18 and 60 tests at R).
  - Kept, with the path of the new tree: from `test_case_studies.py`, "no stored HYSYS file and no run folder" and "`.gitattributes` keeps the folder byte for byte" (the line `case/** -text`; git's `check-attr` asked for the two scripts and `case/cs4/case_cs4.xlsx`). From `test_case_studies_excel.py`: the top (the two scripts, and the seven case folders among the folders), the four files of each case (`CASE.png` at the top of the case folder), the empty pin cell and the typed image hash (7), the three lines of `.gitignore` (the attribute line is held by the test before).
  - The cell `image_file`: `CASE.png` for each of the seven (each source workbook was written again in step 3; none kept its old workbook, so the old rule has no case).
  - The whole conversion (7 tests at R), split by its claims. For all seven: `case-to-json` ends with exit 0 and no line, writes its files, and the facts that the chain's checks read hold (the pin is the SHA-256 of the converted `source.json`; the case of `drawing.json` is the folder's name; its `images.sha256` is the drawing's; the freeze rules 1 to 3; the record's ways of the two cells; the chain's own `answer_problems` finds 0). These claims compare with no JSON file, so they keep their subject. For cs4 alone, by value against `dev_cases/cs4`: `source.json`, `answers.json` but the pin, `reactions.json`, the case of `drawing.json`, and the image's SHA-256 (= the original record's = the drawing's). Two facts were restated: "the case of `drawing.json` is the folder's" in place of "= the JSON record's case", and "`images.sha256` = the drawing's SHA-256" in place of "= the JSON record's = the drawing's", since the sets' JSON records are gone. Which cases hold reactions is now a constant (cs4 alone), in place of a look into the JSON folder.
  - For cs4 against `dev_cases/cs4`: `compare` (exit 0, `not_compared` once, `number_type` lines alone), `source-compare` (exit 0, `number_type` lines alone; it compares the image by its SHA-256, so the two names do not matter), the settings workbook as a byte copy, and the drawing's SHA-256 = the one of the original record.
  - `tests/optim/test_case_study_scripts.py`: lines 42 and 43 (`REPO / "case"`), 52 (`f"{CASE}.png"`), 281 (no folder `downloads`), 407, 415, 447 (`--image case_studies\Case9\Case9.png`), 1350 and 1355 (`case_studies\{CASE}\{CASE}.png`), 1488 (`["Case9.png"], "lacks Case9.png"`). The made-up clone keeps its folder names `case_studies` and `case_studies_excel`: they are made-up names (the script takes its folder from its own place), and the order names no other line. `tests/optim/test_results_page.py` line 1958: `ROOT / "case" / "run_case_study.ps1"`.
  - `ruff check` of the new file: all checks passed. No test was weakened; no code changed.
- 252.3, commit `1fc74b5c` (`README.md` alone, 10 lines in, 33 out): the README shows the workbook form alone. Each place was found by its text.
  - Item 1: the paragraph that began with `A case folder gives its inputs in one of two forms` now says that a case folder holds four files (the case workbook, the source workbook, the settings workbook and the drawing); its sentence on the seven runs of record stands as it was. Its sentence on a refused mix now names the three refusals of the script (`case/run_case_study.ps1` lines 487 to 501): the source workbook without the case workbook, `answers.json` or `reactions.json` beside the case workbook, and `source.json` or `drawing.json` beside the source workbook, each with one line that names the files; where two apply, the script gives the first. DECISION: I did not write "a folder that mixes workbooks and JSON files is refused", which item 1 allows: the script takes a case workbook with `source.json` and `drawing.json` in place of the source workbook (lines 484 to 486 and 502 to 507), so that sentence would not be true of every such folder. The `-PrintOnly` bullet and the list of refusals say "holds a mix of files that is refused" in place of "mixes the two forms"; the item of the names that a run takes and of `-SearchOnly` lost "in the workbook form" (the script takes these names wherever a workbook stands: lines 449 to 451 and 653 to 664). "The two lines" lost its sentence on `source.json` and `drawing.json` beside the case workbook (the words on the second way to give the source).
  - Item 2: the section "From JSON files to workbooks" went whole; in "The files of one case" the sentence that pointed to it became the two sentences of item 2.
  - Item 3: the rows 4, 6 and 7 of the exit table went: only `from-json`, `source-from-json`, `roundtrip`, `compare` and `source-compare` give these codes (`commands.py` line 134, and `_code` at lines 348 to 358, called only by `hold`, `source_hold`, `run_compare` and `run_source_compare`; `self-check` gives 0 or 5). The words "; or the flag `image_file`" went (only `source-from-json` gives that place, `commands.py` line 544). In "Filter, do not sort" the sentences on the compare went; in "Limits" the words "in either form" and the sentences on `source-compare` went. So the entry of step 4 on the exit codes of `source-compare` holds no more.
  - Item 4: the lines on `case-to-json`, on `runs\RUNNAME.sheets`, on what the JSON files of a run are and on what no stage reads stand as they were. No code and no test changed.
  - Check after the commit: the README holds no line with `from-json`, `source-from-json`, `` `compare` ``, `source-compare`, `roundtrip`, `From JSON files`, `two forms`, `JSON form`, `workbook form`, `either form`, `--image-file`, `--empty-pin`, `not_compared`, `key_order`, `absent_key` or `number_type`; no carriage return; `git status --short` printed nothing.
  - Kept in the code on purpose (item 4): the script's branch for a case folder of JSON files, and its branch for a case workbook with `source.json` and `drawing.json`; the README names neither. "lacks a file" in its list of refusals now reads against the four files.
- 252.4 point 1, commit `69732255`: the name Sketch2Solve.
  - `README.md`: the title `# Sketch2Solve`, and after the line of the licence badge the paragraph of two sentences of point 1 (a), word for word. The paragraph on Sketch2Simulation with its citation, the link to the upstream, the section "The pipeline of the original project" and the stage name `Sketch2Simulation Pipeline` are unchanged.
  - `pyproject.toml` line 8: the description of point 1 (b); nothing else of the file. `sketch2sim/optim/results_page/template.html` line 6 and `build.py` lines 649 and 994: the words of point 1 (c), only between the tags.
  - Checked first: the three files are unchanged since R, so the lines stood at their places of R; `git grep` over the tree (the sets and FREEZE.md left out) found the old title and the old description in these places alone, and no test or tool that names `pyproject`.
  - PROOF: `git show --numstat HEAD`: `1 1 pyproject.toml`, `1 1 template.html`, `2 2 build.py` (and `3 1 README.md`). `ruff check` of `build.py`: all checks passed (as at R). pytest of `tests/optim/test_results_page.py`: 220 passed (table below). No carriage return in the four files.
- 252.4 point 2, commit `d3378daa`: the install file.
  - `git mv docs/optimization/sprint/setup/requirements_machine_A.txt requirements_pinned.txt`; the empty folder `setup` that stayed in W was removed (`rmdir`). Line 3 of the file names `requirements_pinned.txt`; the byte-order mark stays (EF BB BF), 170 lines, no carriage return, 3339 bytes before and 3305 after (34, the shorter path).
  - `README.md`: one line held the old name (the install line), now `.venv\Scripts\python.exe -m pip install -r requirements_pinned.txt`; the row of the top files ends with `, requirements_pinned.txt`; the row of `docs/optimization/sprint/` lost ` and the install file (setup/)`.
  - The commit named the old path too (`git commit -- OLD NEW README.md`). PROOF: `git show --numstat -M HEAD`: `1 1 docs/optimization/sprint/setup/requirements_machine_A.txt => requirements_pinned.txt` and `3 3 README.md`; `git ls-tree -r --name-only HEAD -- docs/optimization/sprint/setup` printed nothing; `git grep -n requirements_machine_A -- README.md` printed nothing; `git status --short` printed nothing. The top `requirements.txt` is unchanged since R. No code and no test names the file; the pages that do are in the list of point 6 (`DATA.md` lines 67 and 87).
- 252.4 point 3, commit `01231ab8`: `check Task Manager` in place of `ask Haochen`.
  - The checks (i) and (ii) had been done before any edit (see "Decisions received"); both clean. The two files are unchanged since R, so the eleven lines stood at their places of R: `tools/sprint/run_case.py` 102, 522, 917 and 1889; `tests/optim/test_run_case.py` 2310, 2386, 2458, 2490, 2791 (docstring), 2825 and 3360. In each line the two words became the three words, nothing else; the three equal lines 2310, 2386 and 2458 by one replacement of all three.
  - PROOF: `git show --numstat HEAD`: `4 4 tools/sprint/run_case.py`, `7 7 tests/optim/test_run_case.py`. No `ask Haochen` is left in the two files; `ruff check` of both: all checks passed. pytest of `tests/optim/test_run_case.py`: 454 passed (table below).
  - Not changed, as the order says: `git grep -c "ask Haochen" -- sketch2sim tools` counts 14 lines, all in the six files that the order names (`run_search.py` 6, `hv_frame.py` 3, `spec_loop/__main__.py` 2, `agents/_harness.py` 1, `plain_base_bench.py` 1, `tools/paper/results_index.py` 1); the order counts eleven message texts. The README's sentence on messages that say `ask Haochen` stays.
- 252.4 point 4, commit `3f7d6e12`: the folder `benchmarks`.
  - `New-Item -ItemType Directory -Force tests\optim\fixtures\benchmarks_m2\branin_c20\qlognei_b25\seed_0`; then `git mv` of the one file (exit 0); `git ls-files tests/optim/fixtures/benchmarks_m2` printed that path; then `git rm -r -q benchmarks` (the other 59 files). No file of `benchmarks` was untracked or ignored before. `tests/optim/test_engine_config.py` line 777 and `tests/optim/test_engine_loop.py` line 684: the new path, nothing else. `README.md`: the row of `benchmarks/m2/` went. No test walks the folder `tests/optim/fixtures`, and no ignore rule takes the new path.
  - The commit named `benchmarks` too (63 entries: 1 rename, 59 removals, 3 changed files). PROOF: `git rev-parse HEAD:tests/optim/fixtures/benchmarks_m2/branin_c20/qlognei_b25/seed_0/optimizer_config.json` = `d055b707c26c4233d8b87df0ac1269b9baeeed2c`; `git ls-tree -r --name-only HEAD -- benchmarks` printed nothing; `Test-Path benchmarks`: False; `git grep -n benchmarks -- README.md` and `git grep -n "benchmarks/m2" HEAD -- tests` printed nothing; `git status --short` printed nothing. The two test files alone with `-rs`: 249 passed, no failed, no skipped. `sketch2sim/optim/engine/harness/` and `tools/paper/render_parts.py` left as they are.
- A README mend after point 4, commit `771d5e9a` (`README.md`, 1 line). DECISION: point 4 made one sentence of "Before the first run" untrue: the longest path in the clone had 77 characters (`docs/optimization/sprint/dev_cases/cs4_separation/setting_cs4_separation.xlsx`, at R and up to `1fc74b5c`); since `3f7d6e12` it is the moved fixture, 86 characters (`git ls-tree -r --name-only` of each commit, the lengths counted). The sentence now says 86 and, by its own count (259 - 77 - 2 = 180), at most 171 for the clone's folder. A folder of 172 to 180 characters, which the old sentence allowed, would break the checkout of that file where long paths are off. I took this as rule (b) of step 4 of 251.3 (every path of the README is that of the new tree); no point names this line, so the advising session may undo it. No test checks this number.
- 252.4 point 5, commit `0a6dff1b`: the address `https://github.com/HaochenShinoah/Sketch2Solve`.
  - (a) `README.md`: the clone line `git clone https://github.com/HaochenShinoah/Sketch2Solve.git C:\s2s`; no README line holds `HaochenShinoah/Sketch2Simulation_FYR_fork`; the link to the upstream stays.
  - (b) `sketch2sim/optim/web_block_general.txt`, part (d): `https://github.com/HaochenShinoah/Sketch2Solve` after the line of the private repository, `https://haochenshinoah.github.io/Sketch2Solve` after its project page; no line removed. The comment (now four lines, the first still `# (d)`) names three repositories: "This public repository, the private repository in which it was built, the repository it was forked from (README.md names it)", and "The three repositories, with every address under them, and their project pages:". None of the seven words of the test stands in it. The list: 148 entries, 4273 bytes, SHA-256 `7f0aea20fca9...` before; 150 entries, 4427 bytes, `dd9be52b0e77...` after.
  - (c) `tests/optim/test_web_wrapper.py`: the two addresses of the order at the head of the entries of kind (d) in `BLOCKED_BY_THE_GENERAL_PART`; the comments of kind (d) (in that list, and in `OPEN_UNDER_THE_GENERAL_PART`: "names three repositories") follow. Every line that stood stays.
  - (d) The pin check, again just before the edit: no file of the tree (sets and FREEZE.md left out) holds the first 12 hex digits of the list's SHA-256; the code and tests that name the file (`web_wrapper.py`, `spec_loop/__main__.py`, `run_case.py`, `test_web_wrapper.py`, `test_run_case.py`, `test_spec_loop_web_step.py`) compute its hash and count, and pin neither.
  - PROOF: `git show --numstat HEAD`: `1 1 README.md`, `6 3 web_block_general.txt`, `6 3 test_web_wrapper.py`; the test file alone: 132 passed, no failed. No carriage return; `ruff check` of the test file: passed. (e) The other places with the old address stay.
- 252.4 point 6: the list (d) of "Step 7" below; no page changed.
- Step 8 of 251.3, once for both orders (252.4, point 7), at `0a6dff1b` (pushed):
  - (a) and point 7 (a): `git status --short` printed nothing; `git ls-files images case_studies case_studies_excel` printed nothing; `git ls-files case` printed 30 paths: the two scripts and, in each of the seven case folders, exactly `case_CASE.xlsx`, `setting_CASE.xlsx`, `source_CASE.xlsx` and `CASE.png` (counted by a small script, no other name). `git ls-tree -r --name-only HEAD -- benchmarks docs/optimization/sprint/setup` printed nothing; `git ls-files requirements_pinned.txt tests/optim/fixtures/benchmarks_m2` printed the two paths.
  - (b) The order's line with `-PrintOnly` for each case, started from the top of W without `PYTHONPATH` (its output kept in files under `C:\work\rel2_tmp\step8`; only counts printed): the seven exit codes: cs4 0, Test1 0, Test2 0, Test3 0, Test4 0, Test5 0, Test6 0. Each printed 8 lines, 3 of them name `case\CASE\CASE.png` (the converter's line, line 1 and line 2); the error stream was empty.
  - (c) The converter's line that (b) printed (11 tokens), with `--out C:\work\rel2_tmp\step8\CASE.sheets` and `PYTHONPATH` = W: exit 0 for all seven, no output line, an empty error stream. Compared by value with `C:\work\rel2_tmp\json_R\CASE` (the files of `case_studies/CASE` at R, written in step 3 with their blob ids checked), by the script of step 3: `source.json` the same by value for all seven, and `reactions.json` of cs4 too; `drawing.json` differs under `images` in 1 leaf, the drawing's name. Two more leaves differ, for all seven: the pin `source_sheet_sha256` of `answers.json` and `source_sheet.sha256` of `drawing.json`. On each side both are the SHA-256 of that side's own `source.json` (the script's checks: True on both sides; `images.sha256` is the drawing's SHA-256 on both sides). They differ because the converter writes `source.json` in its one layout, equal by value to the file at R but not a byte copy ("Limits" of the README). DECISION: I take this as the result that (c) asks for: no content differs but the drawing's name, and the two leaves are hashes of bytes. The test at R compared in the same way (`tests/optim/test_case_studies_excel.py` at R, lines 155 to 167: "answers.json but the pin by value", and the pin and `source_sheet.sha256` as the SHA-256 of the converted `source.json`), and so does `tests/optim/test_case_folder.py` of step 6. The sentence of (c) did not count these two leaves: I tell the advising session.

## 252.3: the sentences removed from the README (for the page on the origin)

Word for word, in the order of the README before commit `1fc74b5c`. Under item 1 (I copied these too):

1. From the bullet of `-PrintOnly`, the words: "lacks a file or mixes the two forms (below)" (now: "lacks a file or holds a mix of files that is refused (below)").
2. "A case folder gives its inputs in one of two forms, which the script tells by the exact names of the files that stand."
3. "The workbook form, that of every case here: the case workbook `case_CASE.xlsx` in place of `answers.json` and `reactions.json`, and for the source either the source workbook `source_CASE.xlsx` or `source.json` with `drawing.json`."
4. "The script also takes a case in the JSON form, with `answers.json`, `source.json` and `drawing.json` (and `reactions.json` where the case has reactions) and neither workbook: such a case needs no conversion, its lines take the JSON files from the case folder, and its default run name has no `_xl`."
5. "This tree holds no case in that form."
6. "Any other mix of files is refused, with one line that names the files."
7. "Where two refusals apply, the script gives the first: a source workbook without a case workbook, then `answers.json` or `reactions.json` beside the case workbook, then the files of the source."
8. The item of the refusals: "no case folder has that name, or the case folder lacks a file or mixes the two forms;"
9. The item of the refusals: "without `-SearchOnly`, the run's folder, its results page or one of its console files exists already (in the workbook form also the folder `runs\RUNNAME.sheets` or its console file); with `-SearchOnly`, the run's folder does not exist (in the workbook form also where `runs\RUNNAME.sheets\sheet_conversion.json` does not stand);"
10. From "The two lines": "Where `source.json` and `drawing.json` stand beside the case workbook in place of the source workbook, the converter's line takes `--source-sheet case\CASE\source.json` in place of `--source-workbook` and `--image`, and line 1 takes that `source.json` too."

Under item 2:

11. From "The files of one case": "The package's own commands wrote the two workbooks of each case here, never by hand ("From JSON files to workbooks" below)."
12. The section "From JSON files to workbooks", whole:

~~~~text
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
~~~~

Under item 3:

13. The rows of the exit table: "| 4 | the contents differ (`roundtrip`, `compare` and `source-compare`) |", "| 6 | equal in every value, but the keys of an object stand in another order than in the file compared (lines `key_order`); `from-json` and `source-from-json` have written the workbook all the same |" and "| 7 | equal in every value that the code reads, but the empty list of limits of a reactions file is written in the other form (a line `absent_key`); `from-json` has written the workbook all the same |".
14. From the sentence on the places of a line, the words: "; or the flag `image_file`".
15. The item of "Filter, do not sort", before: "A sort of `lines` or `not_given` changes the order of the lines in the converted file, and a compare with the JSON files that the workbook came from (`source-compare`) then ends with exit 4. A sort of `parts` changes the order of an object's keys where it moves a key of the object before another, and the compare then ends with exit 6 (exit 0 where it moves none). The run reads the lines by their id, so a sort changes no value." (now: "A sort of `lines` or `not_given` changes the order of the lines in the converted file, and a sort of `parts` the order of an object's keys where it moves a key of the object before another. The run reads the lines by their id, so a sort changes no value.")
16. From the first item of "Limits", the words: "in either form,".
17. From the item of "Limits" on the order of keys: "So `source-compare` of these six source workbooks with their JSON files ends with exit 6 and says so in its lines (`key_order`, and a closing line `counts`); its lines also name the places of the whole numbers of the item above (`number_type`). `cs4` ends with exit 0, with `number_type` lines alone. Neither changes a value," (now: "The two are equal by value, and the run does not read the order of keys: ...").

## Step 7: lines of pages under docs/ that name the old places

No page under `docs/` was changed. The search: `git grep` for `case_studies`, `downloads`, `images/` and `images\` over `docs/*.md` with `FREEZE.md` left out by its path; each hit was printed with about 100 characters around it (a small script), and each line judged on the tree after steps 2 to 5.

(a) No longer true (page, line, what it says):
- `DATA.md` 5: a run started by `case_studies` script
- `DATA.md` 15: G1, the JSON folder of six cases
- `DATA.md` 17: G2, `case_studies_excel` with `downloads` drawings
- `DATA.md` 19: G3, cs4's JSON folder, copy of `images/cs4.png`
- `DATA.md` 21: G4, cs4's folder in `case_studies_excel`
- `DATA.md` 23: cs4's drawing is `images/cs4.png`
- `DATA.md` 49: G16, the drawings `images/cs1.png` to `cs9.png`
- `DATA.md` 87: audit not run on the two folders
- `DATA.md` 110: files changed since the runs, before this clean-up
- `KNOWLEDGE_FLOW.md` 24: cs4's image stands at `images/cs4.png`
- `ORIGIN.md` 3: results of `case_studies/Test1` to `Test6`
- `ORIGIN.md` 20: upstream's drawings `images/cs1.png` to `cs4.png`
- `ORIGIN.md` 21: the fork's drawings `images/cs5.png` to `cs9.png`
- `ORIGIN.md` 22: own work includes the two case folders
- `ORIGIN.md` 30: cs4's drawing is upstream's `images/cs4.png`
- `ORIGIN.md` 33: cs5's drawing `images/cs5.png` in the tree
- `ORIGIN.md` 87: public tree keeps the two folder READMEs
- `ORIGIN.md` 101: frozen hashes against the files in `case_studies/`
- `READING_A_RUN.md` 5: `case_studies\run_case_study.ps1` names the run `cs4_local1` (now `case\`, and the default name is `cs4_local1_xl`)
- `READING_A_RUN.md` 21: refusals in `case_studies/README.md`, "Running one case"
- `READING_A_RUN.md` 25: page explained in `case_studies/README.md`
- `READING_A_RUN.md` 52: the command `case_studies\show_runs.ps1 -Name cs4_*`
- `STRUCTURE.md` 50: the case scripts stand in `case_studies`
- `STRUCTURE.md` 80: no `source.json` beside `images/cs4.png`
- `STRUCTURE.md` 159: the guides are the two folder READMEs
- `STRUCTURE.md` 163: run script with its byte copy in `case_studies_excel`
- `STRUCTURE.md` 164: `case_studies/show_runs.ps1` and its byte copy
- `STRUCTURE.md` 165: converter by hand, `case_studies_excel/README.md`
- `STRUCTURE.md` 166: page by hand, `case_studies/README.md`
- `STRUCTURE.md` 168: both lines in `case_studies/README.md`
- `STRUCTURE.md` 170: the workbook form in `case_studies_excel/`; the JSON folders stay the record
- `dev_cases/cs4/SOURCES.md` 19: the drawing stands at `images/cs4.png`

(b) Still true, as history or as what a record names (listed so that no hit is left out): `HYSYS_COM_OPTIMIZATION_FACTS.md` 271 (the data of probe P12, 13 November, from `images/cs5.png`); `ORIGIN.md` 9 (the seven runs were starts of `case_studies/run_case_study.ps1`), 80 and 85 (the order of work of 7 December), 128 (a change of 6 December, when `case_studies/cs4` alone held `reactions.json`); `PARTS.md` 32, 43, 44 and 61 (the parts P0, P1 and P17 of the sprint, on `images/cs4.png`); `RULES.md` 9, 38, 116 and 213 (the sprint's rules and streams); `STRUCTURE.md` 64 and `USER_SHEET.md` 151 (the record `dev_cases/cs4/drawing.json`, which names `images/cs4.png`); `dev_cases/cs4/SOURCES.md` 273 and `dev_cases/cs4_separation/SOURCES.md` 22 (what the records name). `REFERENCE_LIST.md` 129 holds `images/` inside a web address, not the folder.

(c) Data records under `docs/` (not pages), left as they are: `dev_cases/cs4/drawing.json` line 8 (`images/cs4.png`, which the README's "Limits" explains), `dev_cases/cs4/source.json` line 4 (the cs4 citation line of step 3), `dev_cases/cs4_separation/source.json` line 4, `oracle2/crop.json` line 3 (step 5) and `oracle2/source.json` line 4.

(d) 252.4, point 6: lines that amendment 252 makes untrue (no page changed). The search: a small script over the pages that `git ls-files docs` names (`.md` and `.txt`, `FREEZE.md` never read) for `benchmarks`, the install file (`requirements_machine_A`, `setup/`, `setup\`), the name (`OpenAI API fork`, `Sketch2Solve`, `Search results`, `Sketch2Simulation`), the note of point 3 (`ask Haochen`, `Task Manager`), the form of a case (`two forms`, `JSON form`, `workbook form`, the four commands, `From JSON files to workbooks`), the old address (`HaochenShinoah`) and the pointers to a README; each hit printed with about 90 characters around it.
- No longer true, the five that 252.4 named: `DATA.md` 65 (G22: `benchmarks/m2/`, 60 files; now one file, under `tests/optim/fixtures/benchmarks_m2/`); `DATA.md` 67 (G23: `docs/optimization/sprint/setup/requirements_machine_A.txt`; now `requirements_pinned.txt` at the top); `DATA.md` 87 (`setup/requirements_machine_A.txt` among the files still in this tree; it stands as `requirements_pinned.txt`); `ORIGIN.md` 22 (`benchmarks/` among this project's own work; the folder is gone); `RULES.md` 81 (`docs\optimization\sprint\setup\MACHINE_SETUP.md` and `setup/MACHINE_SETUP.md`; no folder `setup` stands in this tree now, and that page never stood in it).
- No longer true, found beside them: `RULES.md` 121 (the table of who writes what names `setup\` among the folders of `docs/optimization/sprint`); `RULES.md` 170 and `STRUCTURE.md` 538 (the steps and the hash check of `setup/MACHINE_SETUP.md`, as `RULES.md` 81).
- The form of a case: no page names the README's section "From JSON files to workbooks" or says that the README shows two forms. The lines that say that this tree holds a case in the JSON form are those of the list (a) (`DATA.md` 15 and 19, the JSON folders that step 2 removed; `STRUCTURE.md` 170, "the JSON folders of `case_studies/` stay the record"). `STRUCTURE.md` 163 and 170 say that the run script takes a case folder in the JSON form or in the workbook form: still true of the script (252.3, item 4 keeps that branch), though the README now shows the workbook form alone. `DATA.md` 17 (G2 written by `from-json` and `source-from-json`), `DATA.md` 110 and `ORIGIN.md` 85 (the workbook form, as history): still true as history.
- The name: no page holds the README's title, the title of the results page or the description of `pyproject.toml`, and no page holds the address `HaochenShinoah/Sketch2Simulation_FYR_fork`. Still true: `REFERENCE_LIST.md` 1 (the title "Reference list for the Sketch2Simulation optimization plan", the plan's own name), `ORIGIN.md` 20 (the upstream), `RULES.md` 3, 169, 212 and 215 and the two `SOURCES.md` line 16 (the local folder `C:\work\Sketch2Simulation_FYR_fork` of the sprint's machines). `KNOWLEDGE_FLOW.md` 76 names "`README.md`, line 12": since point 1 that line is the item on the two instruction files, which the page means.
- The note of point 3: no page quotes the note `An AspenHysys.exe may be left: ask Haochen.`; `RULES.md` 107, 128 and 227 say "ask Haochen" as rules of the sprint, not as that note.
- Not made untrue by this order: `STRUCTURE.md` 9 and `ORIGIN.md` 153 and 156 (they list `setup/MACHINE_SETUP.md` and `setup/run6_base_manifest.sha256` among the pages that are not published); `dev_cases/oracle3/source.md` 163 and `oracle2/SOURCE_NOTES.md` 21 ("the handbook folder that `setup/MACHINE_SETUP.md` names", a page that this tree never held).

No test failed because of a page (to be confirmed by the whole suite of step 8 (d)).

## pytest runs (251.4, item 3)

Before each start the names `HYSYS_IN_USE_*.md` in `C:\work\Sketch2Simulation_FYR_fork\logs\notes_A` were listed (names alone): only `HYSYS_IN_USE_ADV_paper_run.md`, the advising session's own.

| What ran | Start (UTC) | End (UTC) | Last line |
| --- | --- | --- | --- |
| `tests/optim/test_case_studies.py -q --tb=no` (at R) | 17:31:15 | 17:31:21 | `18 passed in 1.02s` |
| `tests/optim/test_case_studies_excel.py -q --tb=no` (at R) | 17:31:21 | 17:31:27 | `60 passed in 4.61s` |
| `test_case_sheet_source_reader.py`, `test_case_sheet_source.py`, `test_case_sheet_case_to_json.py`, `test_case_sheet.py` (tests/optim, `-q`, after step 3, before its commit) | 17:36:04 | 17:36:21 | `267 passed in 15.45s` |
| `tests/test_offline_pipeline.py`, `tests/test_fixer_loop.py`, `tests/test_generated_script_runs.py`, `tests/optim/test_crop_oracle2.py` (`-q`, after step 5, before its commit) | 17:58:47 | 17:59:11 | `26 passed in 22.77s` |
| `tests/optim/test_case_folder.py` (`-q`, step 6, before its commit) | 18:03:29 | 18:03:33 | `37 passed in 1.66s` |
| `tests/optim/test_case_study_scripts.py`, `tests/optim/test_results_page.py` (`-q`, step 6, before its commit) | 18:03:39 | 18:08:33 | `335 passed in 292.00s (0:04:51)` |
| `tests/optim/test_results_page.py` (`-q`, 252.4 point 1, before its commit) | 18:24:16 | 18:24:33 | `220 passed in 15.03s` |
| `tests/optim/test_run_case.py` (`-q`, 252.4 point 3, before its commit) | 18:27:02 | 18:38:43 | `454 passed in 699.07s (0:11:39)` |
| `tests/optim/test_engine_config.py`, `tests/optim/test_engine_loop.py` (`-q -rs`, 252.4 point 4, before its commit) | 18:39:31 | 18:39:44 | `249 passed in 10.32s` (no skip line) |
| `tests/optim/test_web_wrapper.py` (`-q -rs`, 252.4 point 5, before its commit) | 18:42:08 | 18:42:13 | `132 passed in 3.30s` |

## Next step

- Step 8 of 251.3 once, for both orders (252.4, point 7): (a) and the proofs of point 7 (a); (b) and (c) for the seven cases; (d) the whole suite; (e) the review by up to three agents; (f) remove `C:\work\rel2_tmp`. Then step 9: the four lists and one message of at most ten lines.

## HYSYS runs

- None. No HYSYS, no run of a case and no live model call in this stream.

## Decisions received

- Amendment 251 (251.2: Haochen's words of 8 December, about 16:46 to 17:12 UTC; 251.3: the order; 251.4: pytest on machine A).
- The advising session's message of about 17:33 UTC (Haochen's word of about 17:31: the workbooks are the one input form of a case), received after the commit of step 4; amendment 252 (commit `9a9ed21` of `sprint/dec7`), read from the line `## 252. ` on: 252.3 (the README shows the workbook form alone), 252.4 (the second order: five small points, after step 6 of 251.3; its proof is step 8 of 251.3, once for both orders), 252.6, item 1 (no remote; nothing pushed outside `origin`).
- Before any edit of 252.4, point 3, its two checks: (i) `git grep` for `may be left` and `ask Haochen` over `sketch2sim`, `tools` and the two scripts of `case`: the note `HYSYS_LEFT_NOTE` (run_case.py line 917) is used at lines 4276, 4636 and 4650 only to build a note, and `_left_note` (line 1889) only returns its text; no line compares or matches the text of either note (the script's line 768 is its own message). (ii) `tools/paper/no_cs4_tokens.txt`: 0 token lines hold `Task` or `Manager`, case ignored. Before 252.4, point 5: no pin of the hash, the size or the count of `web_block_general.txt` in the tree (`git grep` for its SHA-256, full and first 16 digits, with the sets and `FREEZE.md` left out by path: no hit); the tests compute the hash and the count (`test_web_wrapper.py` 526, 698 with `>= 30`; `test_run_case.py` 3559, 3585).

## Requests to other streams

- None.

## Questions for Haochen

- None.

## Notes on the walls

- Before the order, while I looked for the newest amendment's number, one search printed the heading lines of amendments 246 to 250 of `briefs/AMENDMENTS.md`. Since then I read only the line number of `## 251.` and the text from that line on. No file of a set, no line of `FREEZE.md` and no value of a set was opened or printed.

## Resume prompt

```
You continue sprint work stream REL-S2 on machine A, in the working folder that progress/REL-S2.md names (W, branch release-cleanup; the note in N, branch sprint/rel-s2).
Read docs/optimization/sprint/RULES.md, briefs/AMENDMENTS.md from the line "## 251." on, and progress/REL-S2.md in full.
git fetch; stay on release-cleanup in W (never switch to release); git pull --ff-only.
Keep the walls of REL-S2's start message: never open a file of the sets Test1 to Test6 or FREEZE.md.
Do the next step named in the RESUME block, editing only the files that amendment 251 names.
Commit by path and push after each step and update this note. No HYSYS, no case run, no live model call.
```
