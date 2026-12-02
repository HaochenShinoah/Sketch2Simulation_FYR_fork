# Brief A-S1: the intake of the general chain, and the search launcher

Repository path: docs/optimization/sprint/briefs/BRIEF_A-S1_intake.md
Owner: the advising session. Carried out by stream A-S1 on machine A.
Written 2 December 2026, about 05:00, after Haochen approved the general-structure plan (briefs/AMENDMENTS.md, amendment 10).

## 1 Who you are and what your stream becomes

1. You are build session A-S1. You built the search launcher (`run_search.py`), the plain base folder (`plain_base.py`), the paper ledger and `record_check.py`.
2. Your stream now also becomes the intake of the general chain: the acceptance checker, the hand-over check, the general exporter, and `record_check` along the hash chain.
3. You keep the launcher and run the runs of record on machine A from Saturday 12:00.

## 2 What you read first, in order

Run `git fetch` first. Your branch `sprint/a-s1-launcher` does not hold the new documents. So read each file as it stands on the remote: `git show origin/sprint/dec7:docs/optimization/sprint/<name>`.

1. `RULES.md` (it wins over every brief).
2. This brief.
3. Amendment 10 in `briefs/AMENDMENTS.md`.
4. `STRUCTURE.md` (it wins over this brief on the names of stages, files and fields).
5. `ACCEPTANCE.md` (the two lists, the fields of `acceptance.json`, the bench test).
6. `PARTS.md` (your rows: P10, P11, P12, P14, P16, P17).
7. `TIMELINE.md` (the HYSYS slots of machine A, the gates).
8. `USER_SHEET.md`, sections on `answers.json` and the workbook only (the checker reads `product`; link 2 hashes the sheet files).

Then read your progress note `progress/A-S1.md` in full.

## 3 Your old brief

`BRIEF_A-S1_launcher.md` and amendments 3 and 6 (the parts that name A-S1) are the record of 1 December. Where they differ from this brief, this brief wins.

| Old text | State |
|---|---|
| Old brief, section 2 (owned files) | Holds. Section 7 of this brief adds new files. |
| Old brief, section 3 (what exists) | Holds as a map of the code. The parts on `specification.plan_d1` and `specification_exec.case_lookup` are bench now (`STRUCTURE.md`, section 10). |
| Old brief, section 4 (steps 1 to 7) | Done. Step 2 (`export_from_d1`) becomes a bench tool (task 3). |
| Old brief, section 5 (HYSYS use) | The light gate holds. The run table is withdrawn. |
| Old brief, section 6 (paper log) | Holds. |
| Old brief, section 7.1 to 7.4 (interfaces) | Hold, with the four additive changes of `STRUCTURE.md`, 4.8. |
| Old brief, sections 8 and 9 | Replaced by section 10 of this brief and by `RULES.md`, section 7. One review agent before any first HYSYS use still holds. |
| Old brief, section 10 (stop and ask) | Holds, without the `plan_d1` line and the frame line (answered). |
| Amendment 3, items 1 to 5 | Done or answered. Item 6 (paper searches on run 6's base) is withdrawn. |
| Amendment 6, A-S1 items 1 to 7 | Withdrawn where they use run 6's base for a run of record (the tries `runs\cs4_min_<n>` on run 6, A1 from the hand-written skeleton, the definition of done pinned to run 6). The hooks you built (A1, A2, A3, A4, the drill, `--try-of-record`) stay. |

## 4 Your parts

Statuses, exactly: `not built`; `built on stand-ins`; `passed alone on cs4 (bench input)`; `passes on sprint/int-gen-1`; `passed in the chain`.

| Part | cs4 test | Pass means | Evidence to keep |
|---|---|---|---|
| P10 Acceptance (your half: the checker) | `ACCEPTANCE.md`, section 6: a copy of run 6's `base.hsc` must pass; three broken copies must fail | ACCEPTED yes for the copy; ACCEPTED no for each broken copy, on its intended line (B2, B4, B3); the benchmark list printed for all four | four `acceptance.json`; the bench script's record of each edit with its SHA-256 (in your note) |
| P11 Hand-over (intake half) | `export-chain` on the separation section's chain run folder, later on whole cs4 | `plain_base check` exit 0 on `base/`; `handover.json` passes its check; one evaluation runs from the folder | `base/`, its hashes, the check output |
| P12 Evaluator and cost | One evaluation on the bench (done at 02:49), then one on a base made by the chain | Three numbers (CapEx, OpEx, CO2e); on whole cs4 the plug-flow reactor is priced from the base folder's bed volume | the ledger row |
| P14 A2 and engine (your half) | The agents-off search S3 (running now); then the agents-on smoke on the bench with B-S2 | The search ends inside its deadline with rows in every phase; in the smoke A2 answers from the model | ledger, `paper_summary.json`, `agents/summary.json` |
| P16 F1, F2, A3 (your half: F1 and F2) | On S3's ledger | F1's front is verified; `report.md` is written without `design_basis.json` and `modelling_register.json`; the F2 tests stay green | front files, `report.md` |
| P17 (your half: `record_check`) | One chain run from `images/cs4.png`, then its search | `record_check` prints PASS through links 1 to 13 of `STRUCTURE.md`, 3.3 | `record_check.json`, both run folders |

## 5 Your tasks, in order

"Morning" means Wed 2 Dec before 13:00 on machine A. Tasks marked MORNING need nothing from anyone. No live model call is possible before Haochen copies the key file (about Wed 13:00). HYSYS only in your turn (`TIMELINE.md`). No HYSYS start on machine A on Wed 13:00 to 15:00 (amendment 7, item 5), unless amendment 10 says otherwise.

**Task 1 (MORNING; HYSYS run already running).** Let the agents-off search S3 end, with F1 and F2 (your note, RESUME block and row S3).
1. Do not end its HYSYS or its launcher by hand.
2. When it has ended: record it under "HYSYS runs" and in row S3. It is the part test of P14 and P16. It is never a result.
3. Exit 6 (wall deadline): do not resume it. Write it, and ask the advising session in your note.
4. Write "HYSYS slot free since HH:MM" at the top of your note. Tell A-S3 in one line, as your RESUME block says. Push.
Done: row S3 complete; proposed status lines for P14 and P16 (section 8), or the reason why not.

**Task 2 (MORNING on stand-ins; HYSYS later in your turn).** The acceptance checker of `ACCEPTANCE.md`: `sketch2sim/optim/acceptance.py` (new file, A-S1) with `tests/optim/test_acceptance.py` (new file, A-S1). Command and exit codes: `ACCEPTANCE.md`, sections 3 and 4.
1. Stand-ins first. Each line B1 to B5 has one passing and one failing stand-in test. Also test: a `gate_inputs.json` claim that differs from the D0 record gives "not accepted" with `gate_inputs_mismatch`; `--bench` writes `inputs_check: "bench"`; exit codes 0, 13, 14.
2. The checker takes its places from the D0 record, the fork record and the user sheet, never from a builder file without checking it (`ACCEPTANCE.md`, section 4, point 3). Molecular weights: the checker reads each one from HYSYS, through the members that probe 20 verified (B-S1's note names them), and records its source. There is no table fallback. Until those members stand in B-S1's note, the checker refuses with exit 2 and the reason "molecular weights not verified" (`ACCEPTANCE.md`, section 4, point 3). Never call `accept.accept` (bench), and do not use the table branch of B-S1's `spec_loop/accept.molecular_weights_for`.
3. M4's sign part reads `not measured` until you have a verified read with its source. M2 reads `not measured`.
4. Push the checker by Wed 20:00 (target). The latest is the integration, Thu 20:00. Until the checker is on `sprint/int-gen-1` and has passed its bench test, a result of the build stage is "solved, not judged" (`ACCEPTANCE.md`, section 7, point 2). If you miss Wed 20:00, write the new time at the top of your note.
5. The bench script (new file, A-S1; proposed name `tools/bench/acceptance_bench.py`; tell the advising session the name, for the bench list of `STRUCTURE.md`, section 10). It makes the three broken copies of `runs\cs4_base_run6\base.hsc`, on copies only, and records each edit and SHA-256.
6. One review agent over the checker and the bench script before the first HYSYS use.
7. The bench test on HYSYS, in your turn, under the light gate, into `runs\cs4_s1_accept_<n>`. It needs the custodian's `dev_cases/cs4/answers.json` at its recorded hash (`ACCEPTANCE.md`, section 6, point 1). Until that file is pushed, the HYSYS part waits.
Done: P10 "passed alone on cs4 (bench input)" with four `acceptance.json`.
The builder's sessions (B-S1, R-S1) never edit the checker. A request from them comes as a line in their note.

**Task 3 (MORNING).** The hand-over in `plain_base.py`.
1. A base made by the chain has `producer.stage` `"spec_loop"`. `STRUCTURE.md`, 4.8, keeps this name: add no new stage name. `"d1"` stays readable as a bench base.
2. `check_folder` takes the optional entries `acceptance.json` and `handover.json` (`STRUCTURE.md`, 4.8, change 2). For `producer.stage` `"spec_loop"` both are required. It checks `handover.json` against 4.8 (`format` "s2s-handover-1", every field, types), and checks that `acceptance.json` reads `accepted: true` with `case.sha256` equal to `base.sha256`. It also accepts `volume_m3` in each entry of `beds` of `physical.json` (`STRUCTURE.md`, 4.6 and 4.8, change 4); name the field in `BASE_FOLDER.md`. A-S2's cost estimate reads it.
3. The subcommand `export-chain` (`STRUCTURE.md`, 3.1, point 7; 3.3; 4.8). It runs only after the checker's exit 0. It takes `gate_inputs.json` and `gate_record.json` from `accept/<run_id>/`, never the builder's. It re-hashes every file of links 1, 2, 4, 6 and 12 and refuses to run when one differs. It writes `handover.json`: `book` and `remark` read from `<run folder>/run_case_command.json` (C-R writes them; `export-chain` has no `--remark` flag); `label` by code from `book` and `--kind`, as `STRUCTURE.md`, 4.8 says; `chain` (with `fork_written_by` and `fork_code_commit`, copied from `fork_input.json`, and `fork_source_folder`, the `--fork-from` folder of `run_case_command.json` or null), `attempts`, `choices`, `values`, `origin_counts`, `fallbacks`.
4. `sketch2sim/optim/base_lookup.py` (new file, A-S1): the lookup of every evaluation, built from `plain_base.LookupPlan`. `run_search.py` then no longer imports `specification_exec`.
5. Move `export_from_d1` out of `plain_base.py` into a bench module (new file, A-S1; proposed name `sketch2sim/optim/plain_base_bench.py`). Its tests move with it.
6. Clear the cs4 strings that `STRUCTURE.md`, section 10, lists under A-S1 in `plain_base.py` and `run_search.py`, and remove the import of `m2_invocation` from `pareto_run.py` (it imports `single_invocation` and `stable_reader`; replace their two uses with general code in a file you own). `FULL_STUDY_NAME` goes only after A-S2's `metrics_engine.py` stops switching on that run name (`STRUCTURE.md`, section 12, point 2; a request line to A-S2).
7. If Haochen chooses (a) in `ACCEPTANCE.md`, section 3, point 4 (by Thu 20:00): `check_folder`, `export-chain` and the launcher take a base whose only gate label is `balance`, and print the label.
Done: stand-in tests for a chain base that passes and for each missing or changed file; P11 "built on stand-ins".

**Task 3a (on B-S2's request; by Thu 12:00). A bench base with base reads.** B-S2's brief, task 4: A1's live call on the bench (part P13, gate NG1 (c)) needs a base value for every slot. `runs\cs4_base_run6\` has no `base_reads.json`, and `export-d1` takes no base reads today.
1. Re-export run 6's base into `runs\cs4_base_run6b\`, with `export_from_d1` from the bench module of task 3, point 5. Add one input for the base reads, in the form `{"<object>|<name>|<member>|<unit>": value}` of `BASE_FOLDER.md`. The keys: those that B-S2's request line names (what `agents/a1_variables.load_base_inputs` reads for each slot that A1 offers on that base).
2. Where each value comes from: a record of run 6 that already holds the read value, or a HYSYS read. A HYSYS read: on a copy of `base.hsc`, only members that the registry verifies, one review agent first, then in your HYSYS turn under the light gate, with your marker file and a deadline of 20 minutes. Your first turn after Wed 15:00 (`TIMELINE.md`, section 4, machine A).
3. In your note: the folder path, its SHA-256 list, and for each key where its value came from. Answer B-S2's request with one line in your note.
4. It is a bench folder: never a result, never on the chain's path, never the base of a run of record.
Done: `python -m sketch2sim.optim.plain_base check runs\cs4_base_run6b` exit 0; the folder holds `base_reads.json`; B-S2 is told.

**Task 4 (MORNING).** `record_check.py` along the hash chain (`STRUCTURE.md`, 3.3, points 1 to 6). New flag `--chain-run DIR`. Remove `RECORD_BASE_SHA256` and the pins of item 1 (workbook, budget 150, Morris r 4); item 1 compares the run with its own workbook's profile. The old pin stays only inside a bench test. Link 13: the launcher (`run_search.py`) writes the SHA-256 of the file that `--workbook` names into `run_manifest.json`; you choose the field name and write it in your note. `record_check`, point 3, compares it with `chain.user_sheet.workbook_sha256` of `handover.json`; a difference is FAIL. Point 6: `record_check` prints `fork_written_by`, `fork_source_folder` and `fork_code_commit` among its lines. A base with `producer.stage` `"d1"` is FAIL. Also FAIL, with the line "not a commit of sprint/dec7": `producer.code_commit` or the search's `code_commit` (in `run_manifest.json`) is not on the first-parent history of `origin/sprint/dec7` (`git rev-list --first-parent origin/sprint/dec7`); print which commit. So a run from `sprint/int-gen-1` or from a stream branch never passes. Make this git query replaceable in the stand-in tests. Point 3 also checks link 2 against the record (`STRUCTURE.md`, 3.3, point 3, its last sentences): the user-sheet hashes against the rows of `FREEZE.md` at the run's commit (read with `git show <commit>:docs/optimization/sprint/FREEZE.md`; read only that table, never a test section), the input paths of `run_case_command.json` against the bench list, and the workbook's rows of scope `cs4`; each failure is FAIL with a line naming the file. Stand-in tests for each. Stand-in test: a chain run folder and a search run folder made on stand-ins pass; each broken link fails; a `"bench"` acceptance fails. Open point 9 of `STRUCTURE.md`, section 12 (who starts the audit on a search run folder) is decided with P-S1 by Thu 20:00.
Done: P17 (your half) "built on stand-ins".

**Task 5 (MORNING).** F2 without cs4 files. `nominal_report.py` writes `report.md` for a run whose folder has no `design_basis.json` and no `modelling_register.json`. The cs4-only parts are the R-101 shell costing comparison (`_reactor_shell_comparison`), the R-101 entries read in `format_basis`, and the scenario sections that import `scenario_evidence` and `scenario_materiality` (bench). For a chain base they are left out, each with one line that says why. The basis section takes the package and components from the base folder (`handover.json`). This answers your old question 4: option (a). Additive only. The tests `test_nominal_report.py`, `test_pareto_delivery.py`, `test_pareto_run.py` stay green.
Done: a stand-in run through F1 and F2 with neither file; P16 (your half) "built on stand-ins".

**Task 6.** The general exporter is yours: `export-chain` (task 3, point 3). Nothing more here.

**Task 7 (Wed from 13:00; needs the key file, B-S2's and A-S3's pushed code; HYSYS in your turn).**
1. With B-S2: the agents-on smoke on the bench base, as amendment 6, A-S1 item 4, gives it (Morris r 2, budget 50, the drill after row 25, 60 minutes), detached in `C:\work\wt_a_runs` at a pushed commit or on `sprint/int-gen-1`. How A1 gets its slots on the bench base follows B-S2's note.
2. With A-S3: the crash drill in that run. A-S3's own crash-only test H1 comes first in the slot order.
These are part tests (P14, P15) on bench input. They are never results.

**Task 8 (from Sat 12:00; needs an accepted base from the chain).** The runs of record on machine A, by `TIMELINE.md`.
1. First the section run (fallback B). It starts only on a base folder whose chain run started from a commit of `sprint/dec7` made by a merge on Haochen's word (the NG3 merge for the section; the NG5 merge for whole cs4), with an empty `git status` (`TIMELINE.md`, section 6, point 1). A base accepted on `sprint/int-gen-1` (gate NG3) is a part test, never the base of a run of record.
2. Then whole cs4, from the hour its base folder exists, under the same rule.
3. Each: the search command of `STRUCTURE.md`, 3.2, then `python -m sketch2sim.optim.record_check <search run folder> --chain-run <chain run folder>`. A base made on machine B is copied by Haochen. `record_check` verifies the copy.
4. Search run folders: `runs\cs4_min_sec_<n>` for the section, `runs\cs4_min_<n>` for whole cs4. Every started run gets a row in "Tries".
5. Run every search of record detached in `C:\work\wt_a_runs` at a commit of `sprint/dec7`: the merge commit from which its chain run started (`git switch --detach <commit>`; edit and commit nothing there). Use `$env:PYTHONPATH = 'C:\work\wt_a_runs'` in the same command line, with an empty `git status`. A search started from your worktree folder records a commit of `sprint/a-s1-launcher`, and `record_check` prints FAIL "not a commit of sprint/dec7".

## 6 Interfaces

You write (names from `STRUCTURE.md`): `accept/<run_id>/` (`acceptance.json`, `accepted.hsc`, `gate_inputs.json`, `gate_record.json`, `gate_record_nopin.json`); `base/` with `acceptance.json` (byte copy) and `handover.json`; the search outputs of 4.9; `record_check.json`.

You read: `fork/` (`logs/step7_unit_view.json`, `logs/step9_topology.json`, `fork_input.json`); `basis/<run_id>/basis_block.json`; `d0/<run_id>/d0_record.json`; `loop/<run_id>/` (`built.hsc`, `write_log.jsonl`, `loop_result.json`, `export/`); `agents/llm_calls.jsonl`, `agents/model_pin.json`; `status.jsonl`, `freeze_check.txt`, `run_case_command.json`; `audit/no_cs4_audit.json`; `review.json` (print M7 only; never decide on it). A stage reads the complete result with the greatest run id.

Requests go as one line in your note's "Requests", addressed to one stream (`RULES.md`, section 7):
- B-S1: the export parts and their fields (4.6: `beds`, `names.recycle`, `recycles`); stage `loop` writes no `base/` and no exit 13.
- B-S2: the reviewer reads `acceptance.json` only; A1 reads `values` of `handover.json`. You answer B-S2's request for the bench re-export `runs\cs4_base_run6b` (task 3a).
- C-R: `run_case.py` calls your commands for `accept` and `export`; `level_record` reads `acceptance.json`.
- A-S2: the held bed volume (its brief, task 2) needs one keyword in your `_default_engine`; `FULL_STUDY_NAME` (task 3, point 6).
- P-S1: the audit tool's output fields; open point 9.
- A-S3: the HYSYS slot; the A4 hooks stay as they are.

## 7 Files

You own (existing): `sketch2sim/optim/run_search.py`, `plain_base.py`, `paper_log.py`, `record_check.py`; `tests/optim/test_run_search.py`, `test_plain_base.py`, `test_record_check.py`, `a_s1_helpers.py`; `docs/optimization/sprint/BASE_FOLDER.md`; your note. Additive only: `pareto_run.py` (except task 3, point 6), `nominal_report.py`, `pareto_verification.py`, `pareto_delivery.py`, `engine/hypervolume.py`.

You own (new): `sketch2sim/optim/acceptance.py`, `sketch2sim/optim/base_lookup.py`, the bench module of task 3 point 5, the bench script of task 2 point 5, `tests/optim/test_acceptance.py`, `tests/optim/test_base_lookup.py`. Run folders: `runs\cs4_*` as `RULES.md`, section 4 gives you; `logs\notes_A\HYSYS_IN_USE_A-S1.md`.

You must not edit: `evaluator.py`, `metrics_engine.py`, `screening_sizing.py`, the cost and settings files (A-S2; `evaluator.py`'s crash path: A-S3); `engine/loop.py`, `monitor.py`, `recovery.py`, `agents/a4_correction.py` (A-S3); `agents/` (B-S2); `spec_loop/`, `gate.py`, `completion*.py`, `hysys/` (B-S1); `reaction_step.py`, `recycle_step.py`, `step_defaults.csv` (R-S1); `tools/sprint/`, `web_wrapper.py` (C-R); `tools/paper/` (P-S1); `case_basis.py`; the fork's pipeline; `tools/hysys_probes/`; test fixtures; `STRUCTURE.md`, `ACCEPTANCE.md` and every plan document (the advising session). Open point 3 of `STRUCTURE.md`, section 12 (the `m2_*` imports in `evaluator.py`) is decided by the advising session; until then you do not touch that file.

## 8 How a part is marked

After a test passes, write one proposed status line into your note, under "Proposed PARTS lines":

`P10 | passed alone on cs4 (bench input) | runs\cs4_s1_accept_<n> | <commit> | <date and time>`

Use only the five statuses of section 4. The advising session copies proven lines into `PARTS.md`. A failed test gets a line too, with the reason. Every started run is counted.

## 9 Gates

Gates are read from git and file times. Times: `TIMELINE.md`.

| Gate | What concerns you | If missed |
|---|---|---|
| Integration: the first build Thu 08:00 (push by Thu 06:00), the build read for NG1 Thu 20:00 | `acceptance.py`, `export-chain`, `base_lookup.py`, the new `record_check` are on your pushed head; your stand-in tests pass on `sprint/int-gen-1` | No whole-cs4 run until green |
| NG1, Thu 22:00 | (c) the bench re-export of task 3a by Thu 12:00 (A1's live call waits for it); the agents-on smoke and the crash drill on the bench (task 7) | A second session helps |
| NG3, Fri 20:00 | Your checker has passed its bench test; it accepts the separation section's base on `sprint/int-gen-1`; `export-chain` writes `base/`; one evaluation runs from it | No tag `test-freeze`; no unseen drawing starts |
| NG5, Sun 12:00 | Your checker judges the whole-cs4 base | The section run is the run of record |

NG2 (Fri 12:00) and NG4 (Sat 12:00) are the builder's. From Sat 20:00 fallback A may add counted answers to the sheet; your code does not change for it.

## 10 RESUME, accounts, commits

1. Keep a RESUME block at the top of your note: the state, any running process with its PID and run folder, the next step, and what not to do. Machine A switches to the next account at about Wed 13:00. A fresh session continues from that block.
2. The working folder stays `C:\work\Sketch2Simulation_FYR_fork\.claude\worktrees\a-s1-launcher-7e7198`, branch `sprint/a-s1-launcher`. Python: `C:\work\Sketch2Simulation_FYR_fork\.venv\Scripts\python.exe`, run from that folder.
3. After every step: your tests green, the note updated, commit by path, push. Never `git add -A`.
4. Record amendment 10 under "Decisions received".

## 11 Forbidden

1. Everything of `RULES.md`, section 3. Never read `.env`.
2. The chain never loads a bench file (`STRUCTURE.md`, section 10). Your new files hold no cs4 token, in comments and docstrings too.
3. No cs4 value in a prompt, an instruction file or general code. You write no prompt and no DEFAULT rule.
4. No test input: never open anything under `C:\work\test sets` or a test's run folder.
5. You write no line of the builder. The builder's sessions write no line of the checker.
6. After the builder's first HYSYS run, a pass rule changes only by a dated amendment of `ACCEPTANCE.md` on Haochen's word.
7. A front with the agents off, and anything from run 6's base, is never a result.
8. Never end a HYSYS that you did not start. Never merge, rebase, reset or force-push.
