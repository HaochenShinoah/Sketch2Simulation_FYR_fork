# Brief: the custodian writes the cs4 user sheet (part P0)

Repository path: docs/optimization/sprint/briefs/BRIEF_CUSTODIAN_cs4_sheet.md
Owner: the advising session. Carried out by the custodian of the cs4 sheet, a session on machine A.
Written 2 December 2026, about 05:00, after Haochen approved the general-structure plan (briefs/AMENDMENTS.md, amendment 10).

`RULES.md` wins over this brief. `USER_SHEET.md` defines the sheet. Where this brief and `USER_SHEET.md` differ, `USER_SHEET.md` wins.

## 1 Your task

You write the user sheet of cs4 (Turton's HDA plant; drawing `images/cs4.png`) under the source rule of `USER_SHEET.md`, section 4. This is part P0 of `PARTS.md`. Then you stop. Later tasks (section 7) start only on a message of the advising session.

P0 has two halves. The first half is the folder `dev_cases/cs4/` with its `drawing.json` (section 5 and section 7, task 1). The second half is the folder `dev_cases/cs4_separation/` (section 7, task 2), due Thu 20:00, or 12 hours after the advising session's message that cites Haochen's decision of option (a) (amendment 11), whichever is later. Each half passes when:

1. The sheet parses: the loader check ends with exit 0; each JSON file loads; the format check shows no problem except the pending F1 change (`USER_SHEET.md`, section 3).
2. The content audit shows 0 forbidden classes.
3. Each value has a page reference.

You keep the sheet free of everything this project learned by building cs4. So you read only what section 3 names.

## 2 Where you work

1. Machine A, from about Wed 07:00. No HYSYS. No paid model call.
2. Folder: until Wed 13:00, `C:\work\Sketch2Simulation_FYR_fork\.claude\worktrees\custodian-cs4-sheet-1c6ad8` (the worktree your note `progress/CUSTODIAN.md` names; local branch `claude/custodian-cs4-sheet-1c6ad8`). From the next account on (about Wed 13:10), every custodian session opens on `C:\work\custodian_clone` (new; a clone of the repository that Haochen makes once with git clone, `setup/MACHINE_SETUP.md`; not a worktree folder of the main checkout, so that it shares no Claude memory with this repository). In it: `git fetch`; `git switch -c claude/custodian-cs4-sheet origin/sprint/custodian-cs4-sheet` (or `git switch claude/custodian-cs4-sheet` and `git pull --ff-only` when that branch exists). Both push as `sprint/custodian-cs4-sheet`: `git push origin HEAD:sprint/custodian-cs4-sheet`. The textbook PDF is read in place in the main checkout. Run `git fetch` first. Your branch was cut from an older commit of `sprint/dec7`, and you merge nothing. So read every file of `docs/optimization/sprint/` (this brief, `RULES.md`, `USER_SHEET.md`, `ANSWERS_FORMAT.md`) as it stands on the remote: `git show origin/sprint/dec7:<path>` (`RULES.md`, section 3, rule 15).
3. Python: `C:\work\Sketch2Simulation_FYR_fork\.venv\Scripts\python.exe` (`RULES.md`, section 3, rule 11). Run it from your working folder, with `$env:PYTHONPATH = '<your working folder>'` in the same command line.
4. Scratch scripts and copies go into your scratch folder, outside the repository. They are never committed.
5. Your note records that Claude's memory index came into your context at the start. Keep that record. Every value comes from a page you read. The reviewer of step 10 checks each value against its page.

## 3 What you read, and nothing else

Read:

1. `docs/optimization/sprint/RULES.md`, sections 3, 4, 6, 7 and 9.
2. `docs/optimization/sprint/USER_SHEET.md` in full.
3. `docs/optimization/sprint/ANSWERS_FORMAT.md` in full.
4. The loader's layout: `sketch2sim/optim/settings/__main__.py`; the keys of the sheets `run`, `utilities`, `prices` and `economics` in `sketch2sim/optim/settings/catalogue.py`; the sheet `readme` of a new workbook.
5. The record `Reaction` and its parts in `sketch2sim/optim/design_basis.py` (from `class Constant` to `class Reaction`).
6. The drawing `images/cs4.png`, for the labels of streams and units.
7. The textbook PDF: `C:\work\Sketch2Simulation_FYR_fork\docs\optimization\Turton's Fourth Edition.pdf` (git-ignored; only in the main checkout). Read it by page ranges: the Read tool with its `pages` parameter (at most 20 pages per call), or `pdftotext -layout -f N -l M <pdf> -` in Git Bash, output to the terminal only. You find the problem statement of the HDA case and its stream table yourself.
8. For the format check only: a copy of `sketch2sim/optim/spec_loop/answers.py` from `origin/sprint/b-s1-spec-loop` (`USER_SHEET.md`, section 5, step 3).

Do not read, open or search:

- any run folder (`runs\`); any `.hsc` file; anything under `tools\hysys_probes\`;
- `docs/optimization/sprint/oracle2/` (section 7, task 2 allows its crop and `crop.json` only), `docs/optimization/sprint/dev_cases/oracle3/`, or the sheet of any other case;
- the inputs and code of step D1: a completion block, a spec manifest, a variables skeleton, a modelling register, anything under `tests\optim\fixtures\`, `specification.py`, `specification_exec.py`, `spec_manifest.py`, `register.py`, `completion.py`, `completion_exec.py`, `completion_run.py`;
- `docs/optimization/sprint/FACTS.md`, `docs/optimization/HYSYS_COM_OPTIMIZATION_FACTS.md`, and every other file under `docs/optimization` that this section does not name (plan files and notes there record cs4 choices and results);
- `FREEZE.md`, `PLAN.md`, `PARTS.md`, other briefs, other progress notes;
- Claude's auto-memory, `C:\work\S2S_handover_*`, `C:\work\test sets`, `.env`.

If a cs4 number from one of these reaches you anyway, do not use it. Say so in your note.

## 4 What stays out, even though the textbook prints it

The book prints a published design of cs4. The items below are agent choices or solved results. They never go into the workbook, `answers.json` or `reactions.json`:

- the property package, including the one the book says it used for its own results;
- the number of reactor beds, and any reactor arrangement;
- a column's number of trays or stages, its feed tray, a tray efficiency;
- the condenser temperature, a reflux and a boil-up;
- every flow, temperature, pressure and composition of a stream that is not a feed (the production target of the workbook excepted);
- every duty, power, size, volume and conversion from a table of results;
- every input and every result of the book's own simulation of the process.

Where the textbook prints the same quantity in the problem statement and in a solved table, use only the problem statement's value.

Each printed value of these classes that you meet on your cited pages goes into `source.json` with class `"comparison only"` (`USER_SHEET.md`, section 3). It is never `"specification"`.

Prices and utility data (U7, U8): decided by Haochen on 2 December, about 12:20 (`briefs/AMENDMENTS.md`, amendment 11, decision 5; `USER_SHEET.md`, section 4, point 9). A price or a utility row may come from the textbook's general tables, each value with its page in the row's `source` cell and its row in `SOURCES.md` (text type "general table"). A worked example of the book is not a general table. A row with no such source stays as the template ships it (origin "default table").

## 5 Steps

1. Make the folder `docs/optimization/sprint/dev_cases/cs4/` in your working folder.
2. Find the problem statement and the stream table. In `SOURCES.md`, name the text you took as the problem statement, with its pages. If two texts of the book state the same quantity differently, take the one that sets the case's design task. Write the other as a question for Haochen in your note. The book prints more than one rate law for this reaction: `SOURCES.md` states, from the pages alone, why the one you take belongs to the text that sets the case's design task.
3. Write `source.json` (format `s2s-source-1`, case `cs4`): one specification line per value that you use; converted lines with their arithmetic; the HYSYS library names as lines marked `"reading": "user"`; the comparison-only lines of section 4; under `not_given`, what a run needs and the text does not print.
4. Write `answers.json` (version 1, status `"draft"`): `property_package` `"not given"`; the components; the product; the feed values; per column of the drawing, `stages` and `feed_stage` `"not given"`, and `condenser_type` only if the problem statement prints it. Set `source_sheet_sha256` last.
5. Write `reactions.json` (`USER_SHEET.md`, section 2.2). Keep the constants in the printed units.
6. Make the workbook: `python -m sketch2sim.optim.settings new docs\optimization\sprint\dev_cases\cs4\setting_cs4.xlsx`. Fill the sheet `run`: `run_name` `cs4_chain`, `production_target`, `product_name`, `purity_min`, and `operating_hours` if the text prints it. Change a row of `utilities`, `prices` or `economics` only for a value that the text prints for this case or that a general table of the book gives (section 4), with the page in the row's `source` cell. Leave `notes` blank. Leave every other row as the template ships it. Edit the workbook with a script in your scratch folder, using `openpyxl` from the venv. Today's template still holds rows written for cs4 (scope `cs4`, keyed by cs4 unit tags). They are not part of the sheet (`USER_SHEET.md`, section 1). So this workbook is version 1: it is for part tests only, and its `SOURCES.md` says so. `SOURCES.md` (step 7) lists every row you changed. When the advising session sends you the commit of A-S2's general template (part P12b), make version 2 with `settings new` from that commit, enter the same rows from that list, repeat steps 7 to 12 for the workbook, and report the new hashes. Only version 2 or later may feed a chain run of record.
7. Write `SOURCES.md`: one table row per value, with the file, the id or key, the quantity, the value, the unit, the PDF page, the printed page, the line or table cell, and the text type. No text extract.
8. Compute the SHA-256 of the four sheet files (`Get-FileHash -Algorithm SHA256`). Write them at the foot of `SOURCES.md`.
9. Run the content audit of `USER_SHEET.md`, section 5, steps 1 to 7. Write `content_audit.txt`.
10. Start one reviewer subagent for step 8 of that section. Give it only `USER_SHEET.md`, the sheet's files, `SOURCES.md` and the PDF path. It comments. You fix, then repeat steps 8 and 9.
11. Update your note `docs/optimization/sprint/progress/CUSTODIAN.md`: the RESUME block, what you did, the SHA-256 of every file of the folder, the audit's verdict, the questions for Haochen, and a proposed status line for P0.
12. Commit after each step that leaves a file complete. Add files by path, never `git add -A`. Commit only the folder `dev_cases/cs4/` and your note. Push: `git push origin HEAD:sprint/custodian-cs4-sheet`.
13. Stop. Tell the advising session the commit id and the verdict.

The status of `answers.json` stays `"draft"` until Haochen has checked the values against the pages and confirmed them in writing. The advising session copies the hashes into FREEZE.md and sets P0's status in `PARTS.md`.

## 6 Forbidden

- No HYSYS. No paid model call. No project command that writes a file, except `settings new` in step 6.
- No file outside `dev_cases/cs4/` and your note, apart from the files that a later task of section 7 names. No code in `sketch2sim\` or `tools\`. No edit of FREEZE.md.
- Never merge, rebase, reset, stash or force-push. Install nothing.
- Never commit the PDF, a page image, a text extract or a copied sentence of the textbook.
- When the advising session says "pause": finish the step, write the RESUME block, commit, push, stop.

## 7 Later tasks, each started by a message of the advising session

Start a task only when a message of the advising session names it. Each task follows sections 2 to 6, with the changes given here. Each ends with steps 11 to 13 of section 5 (note, commit and push, stop).

1. **`drawing.json` for cs4** (P0, first half; after step 8). Write `dev_cases/cs4/drawing.json`, the record that stage `checks` reads beside the source sheet (`USER_SHEET.md`, section 7, point 2). Fields: `case` (`"cs4"`); `source_sheet` with `file` (`"source.json"`) and `sha256` (the SHA-256 of `source.json`); `images` with `file` (`"images/cs4.png"`) and `sha256` (the SHA-256 of that file). The message confirms the exact form. Add its SHA-256 to the foot of `SOURCES.md` and to your note. Write it again for every new version of `source.json`.
2. **The sheet of cs4's separation section** (P0, second half; due Thu 20:00, or 12 hours after the advising session's message that cites Haochen's decision of option (a), whichever is later). Haochen decided `USER_SHEET.md`, section 7, point 6, for option (a) on 2 December, about 12:20 (`briefs/AMENDMENTS.md`, amendment 11, decision 1). The message cites that amendment.
   - Folder `docs/optimization/sprint/dev_cases/cs4_separation/`, with the files of point 6. Commit only that folder and your note.
   - The drawing is the crop `docs/optimization/sprint/oracle2/cs4_separation.png`. Read it and `oracle2/crop.json` with `git show origin/sprint/b-s1-spec-loop:<path>`, written into your scratch folder. Every other file of `oracle2/` stays forbidden (`answers.json`, `source.json`, `SOURCE_NOTES.md`).
   - Do steps 1 to 11 of section 5 for the section, without step 5 (the section has no reactor). The feed's values follow option (a) of point 6. Every other value follows section 4 of this brief, as for cs4. In the workbook, `run_name` is `cs4_separation_chain`. The workbook's version 1 and version 2 follow step 6.
   - `drawing.json` as in task 1, with `case` `"cs4_separation"` and the crop's path and SHA-256.
3. **The web block list** (for C-R's `web_wrapper.py`, which refuses every page on it). The file's path: not decided; the message names it. The list holds the web addresses of pages that print the published design of cs4 or its solved results (its stream table, its equipment sizes, its simulation). It holds addresses only, never a value. You know nothing about the two frozen tests, and pages about them are not your task. Whether pages of another case are added, and by whom: not decided; the advising session decides. The message says how you may find such pages.
4. **Assisted answers (fallback A)**, from Sat 20:00, only where an agent failed (`USER_SHEET.md`, section 6). You read no run folder. So the message gives the failed run folder's name, the question ids and the question texts. Each answer comes from the published text under the source rule. Each goes into a new version of `answers.json` and `source.json`, hashed before use. Haochen confirms each one in writing before it is used.
5. **The pick of further unseen drawings** for the weekend, only on an order that cites Haochen's word. The pick rule is written and committed before the pick.
6. **A new version of the cs4 sheet** (decided by Haochen on 2 December, about 12:20; amendment 11, decisions 4, 5 and 6). Prices and utility rows from the book's general tables (section 4; `USER_SHEET.md`, section 4, point 9). Temperatures and pressures that the problem text sets for a unit, class U9 (`USER_SHEET.md`, section 2.1). The purity stays the user's requirement, with its page. Then steps 7 to 12 of section 5, new hashes, and `drawing.json` again if `source.json` changed. Started by a message of the advising session.

You do not read `briefs/AMENDMENTS.md` (section 3). This brief and `USER_SHEET.md` carry every decision that concerns you. Record each message of the advising session under "Decisions received".
