# REL-S2: the clean-up of the tree of `release` (amendment 251, part 1)

## RESUME

- Stands at: steps 0 to 5 of 251.3 done. Next: step 6 (the tests).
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

## pytest runs (251.4, item 3)

Before each start the names `HYSYS_IN_USE_*.md` in `C:\work\Sketch2Simulation_FYR_fork\logs\notes_A` were listed (names alone): only `HYSYS_IN_USE_ADV_paper_run.md`, the advising session's own.

| What ran | Start (UTC) | End (UTC) | Last line |
| --- | --- | --- | --- |
| `tests/optim/test_case_studies.py -q --tb=no` (at R) | 17:31:15 | 17:31:21 | `18 passed in 1.02s` |
| `tests/optim/test_case_studies_excel.py -q --tb=no` (at R) | 17:31:21 | 17:31:27 | `60 passed in 4.61s` |
| `test_case_sheet_source_reader.py`, `test_case_sheet_source.py`, `test_case_sheet_case_to_json.py`, `test_case_sheet.py` (tests/optim, `-q`, after step 3, before its commit) | 17:36:04 | 17:36:21 | `267 passed in 15.45s` |
| `tests/test_offline_pipeline.py`, `tests/test_fixer_loop.py`, `tests/test_generated_script_runs.py`, `tests/optim/test_crop_oracle2.py` (`-q`, after step 5, before its commit) | 17:58:47 | 17:59:11 | `26 passed in 22.77s` |

## Next step

- Step 6: the tests (`tests/optim/test_case_folder.py` from the two old files, which go by `git rm`; `test_case_study_scripts.py` lines 42 to 43 and the lines of `downloads`; `test_results_page.py` line 1958).

## HYSYS runs

- None. No HYSYS, no run of a case and no live model call in this stream.

## Decisions received

- Amendment 251 (251.2: Haochen's words of 8 December, about 16:46 to 17:12 UTC; 251.3: the order; 251.4: pytest on machine A).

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
