# REL-S2: the clean-up of the tree of `release` (amendment 251, part 1)

## RESUME

- Stands at: steps 0 to 3 of 251.3 done. Next: step 4 (one README).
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

## pytest runs (251.4, item 3)

Before each start the names `HYSYS_IN_USE_*.md` in `C:\work\Sketch2Simulation_FYR_fork\logs\notes_A` were listed (names alone): only `HYSYS_IN_USE_ADV_paper_run.md`, the advising session's own.

| What ran | Start (UTC) | End (UTC) | Last line |
| --- | --- | --- | --- |
| `tests/optim/test_case_studies.py -q --tb=no` (at R) | 17:31:15 | 17:31:21 | `18 passed in 1.02s` |
| `tests/optim/test_case_studies_excel.py -q --tb=no` (at R) | 17:31:21 | 17:31:27 | `60 passed in 4.61s` |
| `test_case_sheet_source_reader.py`, `test_case_sheet_source.py`, `test_case_sheet_case_to_json.py`, `test_case_sheet.py` (tests/optim, `-q`, after step 3, before its commit) | 17:36:04 | 17:36:21 | `267 passed in 15.45s` |

## Next step

- Step 4: one README (the sections of `case_studies/README.md` at R and of `case/README.md` into the top `README.md`), then `git rm case/README.md`; the run script's lines 6 to 9, 15 and 689, and the lines 5 to 7 of `show_runs.ps1`; the pins of `test_case_study_scripts.py` (its lines 393 to 394 and 626).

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
