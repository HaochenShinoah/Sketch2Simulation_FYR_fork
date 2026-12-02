# Brief A-S2: short cost tasks for the general chain

Repository path: docs/optimization/sprint/briefs/BRIEF_A-S2_cost_general.md
Owner: the advising session. Carried out by a short new session of stream A-S2 on machine A.
Written 2 December 2026, about 05:00, after Haochen approved the general-structure plan (briefs/AMENDMENTS.md, amendment 10).

## 1 Who you are and what your stream becomes

1. You are a short new session of build stream A-S2. A-S2 built the screening CapEx (`screening_sizing.py`, the screening scope of `metrics_engine.py`) and the fixed hypervolume frame, and then parked.
2. You do three things: the plug-flow reactor is priced from the bed volume that the base folder gives, not from a search variable; the workbook split (part P12b); and a list of the cs4 names in `metrics_engine.py`, with a proposal for each (task 6; its code waits for the advising session's word).
3. You park when tasks 1 to 5 and the list of task 6 are pushed and recorded. You resume for the code of task 6 only on the advising session's word. You start when the advising session sends your start prompt.

## 2 What you read first, in order

Run `git fetch` first. Your branch `sprint/a-s2-screening-capex` does not hold the new documents. So read each file as it stands on the remote: `git show origin/sprint/dec7:docs/optimization/sprint/<name>`.

1. `RULES.md` (it wins over every brief).
2. This brief.
3. Amendment 10 in `briefs/AMENDMENTS.md`.
4. `STRUCTURE.md`: sections 3.2, 4.6, 4.8, 10 and 12 (points 1 and 2).
5. `ACCEPTANCE.md`: section 1 only (what an accepted base is).
6. `PARTS.md`: rows P12 and P12b.
7. `TIMELINE.md`: the HYSYS slots of machine A.
8. `USER_SHEET.md`: the row of `setting_<case>.xlsx` and the paragraph on rows with scope `cs4`.

Then read your progress note `progress/A-S2.md` in full, and A-S1's note (`git show origin/sprint/a-s1-launcher:docs/optimization/sprint/progress/A-S1.md`), row S1 of "Tries" and section "HYSYS runs", S1. That row is the evaluation of 02:49 (it ended at 02:48:57). Its three numbers are your target. Do not copy them into any file but your note.

## 3 Your old brief

`BRIEF_A-S2_screening_capex.md` and amendments 1, 3 and 6 are the record of 1 December. Where they differ from this brief, this brief wins.

| Old text | State |
|---|---|
| Sections 1 and 4 (goal, steps 0 to 8) | Done. |
| Section 2 (owned files) | Holds. Section 7 of this brief widens it for P12b. |
| Section 3 (what exists) | Holds as a map of the code. |
| Section 5 (HYSYS use) | The light gate holds. The one run of section 5 is done (02:49). Section 5 of this brief adds one more. |
| Sections 6 and 7 (paper log, interfaces) | Hold. |
| Sections 8 and 9 | Replaced by section 10 of this brief and by `RULES.md`, section 7. One review agent before any HYSYS use still holds. |
| Section 10 (stop and ask) | Holds. |
| Amendment 6, A-S2 (parked; `evaluator.py`'s crash path passes to A-S3) | Holds. You edit no line of the crash path. |

## 4 Your parts

Statuses, exactly: `not built`; `built on stand-ins`; `passed alone on cs4 (bench input)`; `passes on sprint/int-gen-1`; `passed in the chain`.

| Part | cs4 test | Pass means | Evidence to keep |
|---|---|---|---|
| P12 Evaluator and cost (your piece; A-S1 owns the row) | Stand-in: a base with a plug-flow reactor and no bed variable. On HYSYS later, by A-S1, on whole cs4's chain base. | CapEx is a number at every converged point; the reactor's item is sized from the base folder's bed volume, flagged | the stand-in test; later A-S1's ledger row |
| P12b Workbook split | One evaluation on HYSYS: the bench base, the general workbook plus the cs4 price sheet | The same three numbers as the evaluation of 02:49 (CapEx, OpEx, CO2e) | the ledger row; a diff of the two ledger rows |

"The same" means: each number equal to the ledger row of 02:49 within a relative difference of 1e-6. A larger difference is a finding: write both rows into your note and stop.

## 5 Your tasks, in order

Tasks 1 to 4 and the list of task 6 need nothing from anyone. No live model call is needed. HYSYS only in task 5, in your turn.

**Task 1. A stand-in test that fails today.** In `tests/optim/test_screening_engine.py`: a small plant of made-up names with one plug-flow reactor bed, run through the screening engine and one E1 evaluation on FakeHysys, with no variable of kind `bed_length`. Today E1 puts bed volumes into the row only from such variables (`evaluator.py`, `_raw`), so the reactor item has no size. The point becomes `sizing_failed` (`screening_sizing.py`: "the bed volume of ... is not in the row"), or the engine names a static gap at build (`metrics_engine.py`, the check `spec.size == "bed_volume"`). The test asserts a CapEx number. Commit it marked as an expected failure, with the reason you saw. Done: the test fails for exactly that reason.

**Task 2. The fix.** At every point the bed volume is the base folder's value. When a search variable moves that bed, the point's own value replaces it, as today. A held value carries a flag, for example "bed volume held at the base folder's value".
1. The field is decided: `volume_m3` in each entry of `beds` of `physical.json` (`STRUCTURE.md`, 4.6 and 4.8, change 4). It is the bed volume as the reaction step wrote it and read it back. Today `physical.json` `beds` holds `hysys_name`, `outlet`, `area_m2`, `void_fraction` only, and `plain_base.check_folder` refuses any other key. A-S1 changes the format check and `BASE_FOLDER.md` (its brief, task 3). B-S1 writes the field (its brief, task 5 (b)). Until both are pushed, your stand-in test builds its own base folder with the field.
2. Build the fix behind one function that reads the base volumes, so that the field name can change in one place.
3. Your files only: `metrics_engine.py`, `screening_sizing.py`, and `evaluator.py` outside the crash path. The launcher's engine factory (`run_search._default_engine`) is A-S1's: write a request line to A-S1 for the one keyword it must pass.
4. Remove the expected-failure mark. The development golden digest and the strict golden digest stay unchanged.
Done: task 1's test passes; P12 (your piece) "built on stand-ins"; requests written.

**Task 3. The split: your design first.** Write about ten lines into your note before any code:
1. The chain takes one workbook per case (`--workbook`). The case's workbook is `setting_<case>.xlsx`, made with `python -m sketch2sim.optim.settings new` (`USER_SHEET.md`). So the split means: (a) the template that `settings new` gives holds no row written for cs4; (b) the case's rows (sheet `run`, and the rows of `utilities`, `prices`, `economics` that the case sets) live in the case's workbook only; this is "the price sheet of the case"; (c) the rows written for cs4 stay available to the bench (the strict cs4 path and its tests) from a bench file that the chain never loads.
2. List every row written for cs4: rows with scope `cs4` (`_cs4_capex_items` and the other `scope="cs4"` rows of `tools/optim/build_settings_template.py`; `CS4_CLASSES` of `settings/capex_inputs.py`), rows that name a cs4 unit, and price or material rows added for cs4's species. For each: move to the bench, or keep as a general table row with its source. Ask the advising session about any row you are unsure of.
3. List the existing tests that assert these rows (your note names four), and whether the split changes them.
4. Say how the two parts are joined for the chain (one workbook file) and for the bench.

**Task 4. The split, on stand-ins.**
1. Build the design of task 3. The screening path reads nothing written for cs4.
2. The existing strict tests stay green unchanged. A change of a frozen test, or of `settings/loader.py` (for example its rule that the three scoped CapEx tables appear together), needs a request line to the advising session and its word first.
3. Make the bench price sheet: the case's rows exactly as they stand in `runs\cs4_inputs\cs4_search.xlsx` (A-S1's bench workbook, read only), on the general template, in `runs\cs4_screening_p12b_inputs\` (git-ignored). Change no value.
4. `python -m sketch2sim.optim.settings check` ends with exit 0 on the new template and on the bench sheet.
5. A stand-in test: the screening outputs of the development-shaped plant are the same with the old workbook and with the general template plus the case's rows.
6. One review agent over the diff before task 5.
Done: P12b "built on stand-ins".

**Task 5. One evaluation on HYSYS, in your turn.**
1. Use the Thu 08:00 build of `sprint/int-gen-1` (`TIMELINE.md`, section 5, point 4). No separate branch is made. So push tasks 1 to 4 by Thu 06:00. Run nothing before `PARTS.md`, section 5, names that build with your head in it.
2. Run it detached in `C:\work\wt_a_runs` at that build's commit. One run at a time in that folder: agree the slot with A-S1 and A-S3 through the notes. Machine A's order of HYSYS users is in `TIMELINE.md`. No HYSYS start on Wed 13:00 to 15:00 (amendment 7, item 5), unless amendment 10 says otherwise.
3. The command: row S1's command in A-S1's note, with only these changed: `--workbook` your bench price sheet; `--run-folder C:\work\Sketch2Simulation_FYR_fork\runs\cs4_screening_p12b_1`; `--marker C:\work\Sketch2Simulation_FYR_fork\logs\notes_A\HYSYS_IN_USE_A-S2.md`. First with `--dry-run`. Light gate of `RULES.md`, section 5: the protected hashes before and after, the marker, the deadline.
4. Compare the base row with the row of 02:49 (section 4).
Done: P12b "passed alone on cs4 (bench input)", or a finding with both rows.

**Task 6. The cs4 names in `metrics_engine.py`: the list now, the code only on the advising session's word.** `STRUCTURE.md`, section 10 counts `metrics_engine.py` as a hit of the string audit until its owner clears it. The run of record needs 0 hits. Who clears the cost code is open point 2 of `STRUCTURE.md`, section 12 (proposed: you; the advising session decides by Fri 20:00).
1. After task 4, list in your note every cs4 name in `metrics_engine.py` that the screening path of a chain base reaches. Among them: the table `_CS4_CARBON_ATOMS`; the text of `FLAG_PURGE_CO2`; the purge stream that the plan builder finds by cs4 names (the field `cs4_purge_stream`); the constant `FULL_STUDY_VERSION` (its text holds the case name; `evaluator.py` uses it). Add the one error text of `evaluator.py`'s screening-scope admission that holds the word cs4 ("scoped physical reads require the authenticated cs4 costing plan"): `RULES.md`, section 4, lets you change the wording of that one text, and nothing else of that block. For each: your proposal (move to a bench module, or a general form) and the tests that it changes.
2. Your proposal for the purge-combustion potential. Checked on 2 Dec: it is an entry of the breakdown (`co2e_kg_h`, `purge_combustion`); the CO2e objective `co2e_kg_t` does not include it. Proposal: for a chain base it is not computed and carries a flag that says why. How the flag "purge combustion" becomes case-free is open point 12 of `STRUCTURE.md`, section 12: you propose, the advising session decides, by NG3 (Fri 20:00). Carbon atoms per component from a general source: not decided; no document names such a source; the advising session decides.
3. Write the list and the proposals as one request line to the advising session. Write no code for this task before its word.
4. After its word: a stand-in test with made-up species; the CO2e objective unchanged; the strict cs4 path and its tests unchanged on the bench; no string-audit hit for these names in `metrics_engine.py`.
Done: the list pushed in your note; after the word, the code pushed before Sat 12:00 (the first run of record).

## 6 Interfaces

You read: the base folder (`BASE_FOLDER.md`): `physical.json` (`beds`), `d0_record.json` (`structure_operations`), `plain_base.json`; the workbook. You write: the ledger fields of E2 as today (`capex_screening_items` and the flags); your run folders.

Requests go as one line in your note's "Requests", addressed to one stream (`RULES.md`, section 7):
- the advising session: any frozen test or loader change (task 4); the list and proposals of task 6.
- A-S1: the keyword in `_default_engine` (task 2); `check_folder` and `BASE_FOLDER.md` accept `volume_m3` in `beds`; `FULL_STUDY_NAME` in `plain_base.py` can go only when `metrics_engine.py` no longer switches on that run name (`STRUCTURE.md`, section 12, point 2: not decided, not your task now; write in your note what you found).
- B-S1: `volume_m3` in each entry of `beds` from `physical_for` (`STRUCTURE.md`, 4.6).
- the custodian, through the advising session: the commit from which `settings new` gives the general template.

## 7 Files

You own, as before: `sketch2sim/optim/screening_sizing.py`, `hv_frame.py`; `tests/optim/test_screening_sizing.py`, `test_screening_engine.py`, `test_hv_frame.py`, `a_s2_helpers.py`; `docs/optimization/sprint/A-S2_hand_check.md`; your note. Additive edits: `metrics_engine.py`; `evaluator.py` outside the crash path (`_raise_if_crashed`, `_recover_crash`, `_restart_base` are A-S3's).

For P12b only, this brief lets you edit beyond the "screening rows only" limit of `RULES.md`, section 4: `tools/optim/build_settings_template.py`, the shipped template `sketch2sim/optim/settings/optim_settings.xlsx`, `settings/catalogue.py`, `settings/capex_inputs.py`; and `sizing.py`, `capex_costing.py` only where the split needs it, with the strict outputs unchanged. If amendment 10 says otherwise, amendment 10 wins. A bench file that you create is a new file: name it in your note, for the bench list of `STRUCTURE.md`, section 10. Run folders: `runs\cs4_screening_*`.

You must not edit: `settings/loader.py` and every frozen test without the advising session's word; `run_search.py`, `plain_base.py`, `paper_log.py`, `record_check.py`, `acceptance.py` (A-S1); `engine/`, `monitor.py`, `recovery.py`, `evaluator.py`'s crash path (A-S3); `agents/` (B-S2); `spec_loop/` (B-S1); the fork's pipeline; `tools/hysys_probes/`; test fixtures; every plan document.

## 8 How a part is marked

After a test passes, write one proposed status line into your note, under "Proposed PARTS lines":

`P12b | passed alone on cs4 (bench input) | runs\cs4_screening_p12b_1 | <commit> | <date and time>`

Use only the five statuses of section 4. The advising session copies proven lines into `PARTS.md`. A failed test gets a line too, with the reason.

## 9 Gates

| Gate | What concerns you | If missed |
|---|---|---|
| Integration: the first build Thu 08:00 (push by Thu 06:00), the build read for NG1 Thu 20:00 | Tasks 1 to 4 pushed; your stand-in tests pass on `sprint/int-gen-1` | The search on a chain base with a reactor prices nothing for it (`sizing_failed`); whole cs4 cannot reach a front |
| NG3, Fri 20:00 | The separation section's evaluation uses the general workbook | The section's evaluation (a part test) runs with the old template; no search of record starts on the section until its workbook of version 2 exists (`USER_SHEET.md`, section 1, rule 3; `record_check` fails a workbook with a row of scope `cs4`) |
| Sat 12:00 (first run of record) | Task 6's code, if the advising session gave its word | The audit counts the names of task 6 as hits; `record_check` cannot print PASS |

Usage: from 88 % of the account's week your session pauses at a step boundary, with its RESUME block written.

## 10 RESUME, accounts, commits

1. Keep a RESUME block at the top of your note: the state, the next step, and what not to do. Machine A switches to the next account at about Wed 13:00.
2. The working folder stays `C:\work\Sketch2Simulation_FYR_fork\.claude\worktrees\a-s2-screening-capex-72954b`, branch `sprint/a-s2-screening-capex`. Python: `C:\work\Sketch2Simulation_FYR_fork\.venv\Scripts\python.exe`, run from that folder.
3. After every step: tests green, the note updated, commit by path, push. Never `git add -A`.
4. Record amendment 10 under "Decisions received". When tasks 1 to 5 and the list of task 6 are pushed and recorded, write PARKED at the top of the note and stop. Task 6's code starts only on the advising session's word.

## 11 Forbidden

1. Everything of `RULES.md`, section 3. Never read `.env`.
2. The chain never loads a bench file (`STRUCTURE.md`, section 10). Your new code holds no cs4 token, in comments and docstrings too.
3. No cs4 value in a prompt, an instruction file or general code. You write no prompt and no DEFAULT rule for a new flowsheet.
4. The three numbers of 02:49 go into no file but your note.
5. No test input: never open anything under `C:\work\test sets` or a test's run folder.
6. Never end a HYSYS that you did not start. Never merge, rebase, reset or force-push.
