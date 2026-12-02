# Brief B-S2: every agent outside the builder (the basis agent, the reviewer agent, A1, A2, A3)

Repository path: docs/optimization/sprint/briefs/BRIEF_B-S2_agents_general.md
Owner: the advising session. Carried out by stream B-S2, on machine A.
Written 2 December 2026, about 05:00, after Haochen approved the general-structure plan (briefs/AMENDMENTS.md, amendment 10).

`RULES.md` wins over this brief. `STRUCTURE.md` wins over this brief on the names of stages, files and fields. `ACCEPTANCE.md` owns the two acceptance lists.

## 1 Who you are and what your stream becomes

1. You are stream B-S2. You own the shared harness (`agents/_harness.py`) and every LLM agent of the system that is not the builder agent.
2. Your stream now builds two new agents of the chain: the basis agent (stage `basis`) and the reviewer agent (stage `accept`, comments only). It also moves A1 to the hand-over note of the base folder, and keeps A2 and A3.
3. You never start HYSYS and never open a `.hsc` file; every agent you write returns JSON only, and code checks it.

## 2 What you read first, in order

Your branch `sprint/b-s2-agents` does not hold the new documents. So: `git fetch`, then read each file with `git show origin/sprint/dec7:<path>`. Never read a sprint file at an older commit (`RULES.md`, rule 15).

1. `docs/optimization/sprint/RULES.md` in full.
2. This brief.
3. `docs/optimization/sprint/briefs/AMENDMENTS.md`, amendment 10.
4. `docs/optimization/sprint/STRUCTURE.md` in full. Your sections: 2, 3.3, 4.1, 4.2, 4.3, 4.8, 5, 9, 10, 12.
5. `docs/optimization/sprint/ACCEPTANCE.md`, sections 2 (line M7), 3 and 4 (point 4).
6. `docs/optimization/sprint/PARTS.md` (new; the advising session): rows P2, P10, P13, P14, P16.
7. `docs/optimization/sprint/TIMELINE.md` (new; the advising session): machine A and the gates NG1 to NG5.
8. `docs/optimization/sprint/USER_SHEET.md`, sections 1 to 3 and 6 (what the basis agent may read, and the assisted answers of fallback A).

If PARTS.md or TIMELINE.md is not on `origin/sprint/dec7` yet, go on with this brief and read them at your next step.

## 3 Your old brief

The old brief `briefs/BRIEF_B-S2_agents.md` stays in the repository as the record of 1 December. This brief wins where the two differ.

| Old section | State |
|---|---|
| 1 Goal | Withdrawn. Section 1 above replaces it. The harness description in it still holds. |
| 2 Owned files, rules | Holds, with section 7 below added. Its rule "B-S2 opens no `.hsc`" holds. |
| 3 What exists | Holds as a reference for `llm.py`, A2 and A3. Its A1 part is replaced by `STRUCTURE.md` 4.8. |
| 4 Steps 0 to 5 | Done (your note, commits ab573cf to 7f16881). Step 3's skeleton path becomes a bench test only (section 5, task 2). |
| 5 HYSYS and live checks | "No HYSYS" holds. Machine B and the live checks L0 to L3 are withdrawn; section 5, tasks 4 to 6 replace them. |
| 6 Logging | Holds. |
| 7 Interfaces | Holds for the harness, A2 and A3. A1's call changes: no skeleton, the base folder with `handover.json` (section 6). |
| 8 Progress note | Holds. The resume prompt is replaced (section 10). |
| 9 Review | Holds, with a new time: section 5, task 8. |
| 10 Stop and ask | Holds, except: live calls no longer need Haochen's word each time (section 5, the key file). |

Amendment 6, B-S2 items 3 to 7, still holds. Item 8 (A-S1 runs the model checks of A1 to A3 on cs4) is replaced: you run them (tasks 4 and 5). The hold of 2 December on A1's slot path ends: the approved plan makes the slot path the presented path of A1.

## 4 Your parts

Statuses, exactly five: `not built`; `built on stand-ins`; `passed alone on cs4 (bench input)`; `passes on sprint/int-gen-1`; `passed in the chain`.

| Part | cs4 test | Pass means | Evidence to keep | Today |
|---|---|---|---|---|
| P2 Basis agent | Produce the cs4 block from the cs4 fork record and the cs4 user sheet | The checks of `STRUCTURE.md` 4.3 pass (D0's validation without HYSYS). The block holds benzene in `required`, the heater substitution of the fired heater, a substitution of the reactor to plug-flow beds, and tears that cut both loops. The answer came from the model. Then R-S1's D0 run on it (P3) ends with exit 0. | `basis_block.json`, `agents/llm_calls.jsonl`, the SHA-256 of `basis_diff.json` (the diff against the hand block; unread until Mon 02:00, task 5) | not built |
| P10, reviewer half | The reviewer on the `acceptance.json` of A-S1's bench test of the checker | `review.json` is written; every remark passes the check in code; no code reads it to decide; a failed call changes no exit code | `review.json`, `agents/llm_calls.jsonl` | not built |
| P13 A1 from the note | One live call on the bench base folder | Answer from the model; at least 4 variables; at least one reactor variable | `variables.json`, `agents/a1_input.json`, `agents/llm_calls.jsonl` | built on stand-ins; no reactor slot |
| P14, A2 half | A2 on the screening of A-S1's agents-off cs4 search; then the agents-on smoke with A-S1 | A2 answers from the model; the search ends inside its deadline with rows in every phase | A2's call record, the search's `e4` record | built on stand-ins |
| P16, A3 half | A3 on the front of A-S1's agents-off cs4 search | A3 answers from the model; its recommended point is a verified front point; `recheck` passes | `a3_tradeoff.json`, `agents/llm_calls.jsonl` | built on stand-ins |

cs4 names and cs4 tests stand in this table and in bench tests only. They never go into a prompt, an instruction file or general code.

## 5 Your tasks, in order

Each task: stand-in tests first, own tests green, commit, push, update the note. Run tests with `C:\work\Sketch2Simulation_FYR_fork\.venv\Scripts\python.exe -m pytest tests/optim -k test_agents -q` from your worktree folder. (PowerShell does not expand a `*` pattern for pytest; use the `test_agents_*.py` form only from Git Bash.)

**Start on Wed morning on machine A, with nothing from anyone: tasks 0 to 3.** No live call and no HYSYS is needed for them.

0. **Read and set up.** Read section 2. Write the RESUME block (section 10) at the top of your note. Done: note pushed.
1. **The basis agent on stand-ins** (P2). New files `sketch2sim/optim/agents/basis_agent.py`, `sketch2sim/optim/agents/instructions/basis.md`, `tests/optim/test_agents_basis.py`.
   - Command: `python -m sketch2sim.optim.agents.basis_agent --run-folder DIR --answers JSON [--reactions JSON] [--live-llm]`. It writes `basis/<run_id>/basis_block.json` with the fields of `STRUCTURE.md` 4.3, or `questions.json` on a named stop, and its call records under `agents/`. Nothing else.
   - It reads only: `fork/logs/step9_topology.json`, `fork/logs/step7_unit_view.json`, `fork/fork_input.json`, `answers.json`, `reactions.json`, and, by code only, `fork/outputs/hysys_combined_latest.py` (next bullet; its SHA-256 goes into `inputs` of the block, as `STRUCTURE.md` 4.3 says). The prompt gets unit ids, types, labels, connections and the cycles (`completion.simple_cycles` on `completion.ir_graph`), the sheet after code has removed every `provenance` field and every book citation, the closed list `completion.CLOSED_LIST`, the package list, and `basis.md`. No image. No value of the fork's build. If `fork_input.json` is absent, its hash is null and the note says "bench only".
   - The condenser type for `hysys_stages` comes from `d0_driver.condenser_type` on `fork/outputs/hysys_combined_latest.py` (parsed by `d0_driver.read_fork_build`), read by code only (`STRUCTURE.md` 4.2) and never put into the prompt. If B-S1 and B-S2 decide by Thu 12:00 that stage `d0` converts instead, leave `hysys_stages` out of the block and tell the advising session, which changes `STRUCTURE.md` 4.3.
   - A choice that the sheet already answers (a package entry, an entry under `answers_to_questions`) is copied by code with `source` `answer` or `user_added`. The agent is not asked for it (`STRUCTURE.md` 4.1, item 3).
   - The check in code before the file is written: every check of `STRUCTURE.md` 4.3. Each entry of `substitute_units` must pass `completion.member_for`; note that it matches the `from` and `to` HYSYS type names of a member of `CLOSED_LIST`. Three tries through `run_agent`; the problems of a refused try go into the next try.
   - No fallback in code (`STRUCTURE.md` 4.3 and 5). After the last refused try, the stage writes `questions.json` with the harness's fallback reason, and the call record carries `source` `fallback`. The rule `case_basis.default_stages` is offered in the prompt as a hint only when its inputs are known before a solve. A fork record with no column or more than one column: a named stop, reason `column_count`.
   - Exit codes (proposed; the numbers of `spec_loop/__main__.py`, `EXIT`): 0 block written; 2 refused input; 6 named stop; 8 error. Write them into your note for C-R.
   - The package list and three checks need B-S1's code, which is not on your branch: `d0_driver.PACKAGE_ALIASES`, `d0_driver.resolve_package`, `d0_driver.hysys_stages`, `d0_driver.read_fork_build`, `d0_driver.condenser_type`, and the rows `COLUMN-STAGES-MIN` and `COLUMN-STAGES-MAX` of `spec_loop/defaults.csv`. Reach them through one small seam in `basis_agent.py`. On your branch the stand-in tests give the seam made-up values. On `sprint/int-gen-1` the seam imports B-S1's code. Copy no B-S1 code.
   - Pin entries: add `basis`, `builder` and `reviewer` to `_harness.AGENT_PIN`, with proposed values in your note (`STRUCTURE.md` 12, point 5).
   - Stand-in tests: a made-up drawing with a fired heater, a conversion reactor, one column and two cycles, and made-up names. Cases: accepted on try 1; refused for each check of 4.3 once; refused three times, then a named stop; a sheet with a package entry (copied, not asked); `column_count` with no column and with two columns; every call logged.
   - Done: tests green; pushed. Status: `built on stand-ins`.
2. **A1 from the hand-over note** (P13). Change `a1_variables.py` and `a1_slots.py`.
   - Remove the import of `specification.py` from `a1_variables.py`. Copy the map of HYSYS type names to registry kinds into your own module, without any case name.
   - A1 reads what `STRUCTURE.md` 4.8 names, and nothing else: `plain_base.json`, `gate_record.json`, the `structure_operations` of `d0_record.json`, `base_reads.json`, the beds of `physical.json`, the Recycle names of `lookup.json`, and `values` of `handover.json`. A slot is offered only on a value that the base specifies. No slot is put on a Recycle's tear or estimate stream (proposed here; the advising session confirms).
   - New: one reactor slot per bed, the bed length (`evaluator.write_kind` kind `bed_length`, registry entry `pfr` `TubeLengthValue`), with the bed's flow area from `physical.json`.
   - A bench base made by `export_from_d1` has no `handover.json`. Then A1 takes its slots from `base_reads.json` and the D0 record alone, and `a1_input.json` says "no hand-over note (bench base)". Such a run is bench only.
   - The skeleton path stays in the code as a bench test only. The search command of `STRUCTURE.md` 3.2 has no `--variables`, so the chain never reaches it.
   - Stand-in tests: a made-up base folder with a heater, a pump, a tee, a column and two plug-flow beds, with and without `handover.json`.
   - Done: tests green; at least one reactor variable when the base has a bed; pushed.
3. **The reviewer agent on stand-ins** (P10). New files `sketch2sim/optim/agents/reviewer.py`, `sketch2sim/optim/agents/instructions/reviewer.md`, `tests/optim/test_agents_reviewer.py`.
   - Command: `python -m sketch2sim.optim.agents.reviewer --run-folder DIR [--live-llm]`. It reads `accept/<run_id>/acceptance.json`, the counts by origin (code counts them from `loop/<run_id>/write_log.jsonl`), the `choices` of `basis_block.json`, and the last `report` of `rounds.jsonl`. It writes only `accept/<run_id>/review.json`.
   - Answer: remarks, each `about` (a check id or an object name), `kind` (`note` or `concern`), `text`. Check in code: the schema; `about` exists in the inputs; every number in a text is a number of its inputs (reuse A3's number check). Fallback: no remarks, labelled.
   - Fields of `review.json`: not decided. Propose `format`, `run_id`, `call_id`, `source`, `fallback_reason`, `remarks`, `counts` (notes, concerns), `inputs` (run ids and SHA-256) in your note. The advising session names them in `STRUCTURE.md`.
   - It never decides. Its exit code is 0 when `review.json` is written, with remarks or with the fallback; 8 only on an error of its own code.
   - Done: tests green; pushed. Due on `sprint/int-gen-1` by NG2, Fri 12:00.

**The key file.** Only Haochen copies it, after Wed 13:00, into the folder that your note names (your worktree folder). Before then you make no live call. After it, live calls are allowed for part tests on cs4 and on cs4's separation section, without asking each time (amendment 10). One call per agent per check; a second call only after a fix; every call counted in your note. Check outputs go to `C:\work\Sketch2Simulation_FYR_fork\logs\notes_A\b-s2_<check>_<n>` (git-ignored). `live_check` prints outcomes, error classes, problem counts and field names; you do not read the values that A1 wrote.

4. **First live calls of A1, A2 and A3 on the bench** (P13, P14, P16). Needs: the key file; A-S1's agents-off cs4 search folder (A-S1's note names it), read only; the bench base folder `runs/cs4_base_run6/`, read only.
   - A2 and A3: `live_check a2` and `live_check a3` on that search folder (commands in your note).
   - A1: add a `live_check a1` mode without `--skeleton`, then run it on the bench base folder. Checked on 2 Dec: `runs/cs4_base_run6/` holds no `base_reads.json` (its `physical.json` lists its beds). A1 needs a base value for every slot. So ask A-S1, by a request line, for a re-export with base reads (`runs/cs4_base_run6b`, the folder that `RULES.md` section 4 gives A-S1). The request line names every `base_reads` key that A1 needs on the bench base (what `a1_variables.load_base_inputs` reads for each slot that A1 offers there), and asks for the folder by Thu 12:00 (A-S1's brief, task 3a). A1's live call on the bench waits for it.
   - Done: each answer from the model, passing its check; the proposed status lines in your note. Gate NG1 (c).
5. **The basis agent live on cs4** (P2). Needs: the key file; the custodian's cs4 sheet (`docs/optimization/sprint/dev_cases/cs4/answers.json` and `reactions.json`, on `origin/sprint/custodian-cs4-sheet` until merged); a cs4 fork record.
   - Fork record: R-S1's P1 folder (R-S1's note names it). Until it exists, use the stored fork files `tests/optim/fixtures/cs4/step7_unit_view.json` and `step9_topology.json`, copied into a check folder under `fork/logs/`. That result is `passed alone on cs4 (bench input)` only.
   - Diff tool: new file `tests/optim/b_s2_basis_diff.py`. It compares the agent's block with the bench block `tests/optim/fixtures/cs4/cs4_completion.json` (the block of run 2 and of P3's bench half). It writes `basis_diff.json` into the check folder and prints only the file's SHA-256, which goes into your note. You do not open `basis_diff.json` and you do not read its counts or field names before the last run of record (Mon 02:00). No change of `basis.md` may follow from it. The advising session reads its counts after Mon 02:00, for `KNOWLEDGE_FLOW.md`.
   - Done: the block passes its checks and holds what P2 lists; the folder path and the block's SHA-256 go to R-S1 by a request line, for P3 (D0 on HYSYS). Gate NG1 (b): D0 exit 0 from this block by Thu 22:00.
6. **The agents-on smoke with A-S1** (P14). A-S1 runs it on machine A in its HYSYS turn. You give A-S1 the commit to run and answer its requests. Done: A-S1's note shows A1, A2 and A3 with source `llm`.
7. **Later, before the gates named.**
   - By Thu 12:00: the pin values and, with B-S1, the stage conversion `d0_driver.hysys_stages` (`STRUCTURE.md` 4.3).
   - Pushed by Thu 06:00, for the first build of `sprint/int-gen-1` at Thu 08:00 (`TIMELINE.md`, section 5, point 4): tasks 1 and 2, the pin entries, `a1_variables.py` without `specification.py`. The Thu 20:00 build is the one read for NG1.
   - Before NG3, Fri 20:00: the basis agent on cs4's separation section, with the custodian's sheet in `docs/optimization/sprint/dev_cases/cs4_separation/` (never `oracle2/answers.json`, a bench file). This waits for Haochen's decision of `USER_SHEET.md`, section 7, point 6: with option (b) there is no section sheet and no such task.
   - The image switch: the harness passes an image for `builder` only when the call's context carries `book` = `open`. `RULES.md` rule 23 already allows it; build it by NG2, Fri 12:00.
8. **Review.** One review agent over your diff before Thu 20:00 (validators, the fallback labels, no cs4 or test value in any file you own). Fix once. Then the reviewer half and the image switch get one more review before NG2.

## 6 Interfaces

| You write | Read by |
|---|---|
| `basis/<run_id>/basis_block.json`; `questions.json` on a named stop | stage `d0` (B-S1's loader), `accept`, `export`, `record_check` |
| `accept/<run_id>/review.json` | the report, `record_check` (line M7 only) |
| `agents/llm_calls.jsonl`, `agents/<agent>_<call_id>.json`, `agents/model_pin.json` (the harness) | `export` (hash link 12), `record_check`, P-S1's tables |
| `agents/a1_input.json`; A1's `variables_json` (the launcher writes `variables.json`) | the launcher, `record_check` |
| `a3_tradeoff.json`, `a3_tradeoff.md` | F2's report, `record_check` |

You read: the fork record (`STRUCTURE.md` 4.2); the user sheet (4.1); `acceptance.json`, `write_log.jsonl`, `rounds.jsonl` (4.5 to 4.7); the base folder (4.8); the search folder's `screening.json`, `variables.json`, `pareto_front.json`, `hv_history.csv`, `evaluations.jsonl` (4.9).

Requests go into "Requests to other streams" in your note, each addressed to one stream by name (`RULES.md` section 7). Requests you will need:

- B-S1: the loader of `basis_block.json` in `d0_driver.py`; the rows `COLUMN-STAGES-MIN` and `COLUMN-STAGES-MAX`; the values call renamed to `builder`; whether the builder imports your function that removes `provenance` from the sheet.
- A-S1: `run_search` calls A1 without a skeleton; `export-chain` copies `choices` from `basis_block.json`; stage `accept` starts the reviewer after the checker; a bench base with `base_reads.json` (task 4).
- C-R: the commands and exit codes of stages `basis` and `accept` (reviewer).
- R-S1: the P1 fork folder; P3 runs D0 with your block.

## 7 Files

You own (new or existing): `sketch2sim/optim/agents/__init__.py`, `_harness.py`, `a1_slots.py`, `a1_variables.py`, `a2_strategy.py`, `a3_tradeoff.py`, `live_check.py`, `handbook_heuristics.csv`; new: `agents/basis_agent.py`, `agents/reviewer.py`, `agents/instructions/basis.md`, `agents/instructions/reviewer.md`; `tests/optim/agents_guard.py`, `tests/optim/b_s2_helpers.py`, `tests/optim/b_s2_basis_diff.py`, `tests/optim/test_agents_*.py`; `docs/optimization/sprint/progress/B-S2.md`.

You must not edit: `sketch2sim/optim/agents/a4_correction.py` (A-S3); `spec_loop/` (B-S1); `acceptance.py`, `plain_base.py`, `run_search.py`, `record_check.py`, `base_lookup.py` (A-S1); `reaction_step.py`, `recycle_step.py`, `step_defaults.csv` (R-S1); `completion.py`, `completion_exec.py`, `completion_run.py`, `case_basis.py`; `tools/sprint/`, `tools/paper/`, `tools/hysys_probes/`; `specification*.py`; the fork's files outside `sketch2sim/optim` (`RULES.md` rule 10); every file that `RULES.md` section 4 freezes.

## 8 How a part is marked

After a test passes, write one proposed status line into your note, under "Proposed PARTS lines":

`P13 | passed alone on cs4 (bench input) | run folder <full path> | commit <sha> | evidence <files with SHA-256> | <UTC time>`

Use one of the five statuses only. The advising session copies proven lines into `PARTS.md`. You never edit `PARTS.md`. A failed test also gets a line, with what failed.

## 9 Gates that concern you

| Gate | Time | Your part in it | If missed |
|---|---|---|---|
| NG1 (b) | Thu 22:00 | D0 exit 0 from your basis block (task 5; R-S1 runs D0) | The hand block stays as bench input for P7; P2 keeps its last status in `PARTS.md`, with the failed test beside it; you keep working on it |
| NG1 (c) | Thu 22:00 | Live calls of A1, A2 and A3 on the bench (task 4) | A second session helps, on the advising session's word |
| NG2 | Fri 12:00 | The reviewer and the image switch on `sprint/int-gen-1` | Stage `accept` runs the checker alone; what line M7 then prints: not decided (the advising session) |
| NG3 | Fri 20:00 | The basis block of cs4's separation section (task 7) | No tag `test-freeze`; the section run waits |
| NG4, NG5 | Sat 12:00, Sun 12:00 | A1 from the note on the first accepted chain base; A1 to A3 live in the runs of record from Sat 12:00 | From Sat 20:00 fallback A: the sheet may gain counted answers; your code copies them with `source` `user_added` |

Each agent decides from the model. A fallback of the basis agent, A1, A2 or A3 makes a run a step, never the result. It is counted by `summarize`, printed by `record_check`, and listed in `handover.json`, `fallbacks`.

## 10 The RESUME block, moving, committing

1. The top of your note is a RESUME block: branch, last commit, the task in progress, the next step, the folder of the key file, open requests.
2. Commit and push after every task and every sub-step of about 30 to 60 minutes. Add files by path.
3. Machine A switches to the next account at about Wed 13:00. A fresh session continues from your note and its start prompt in `START_PROMPTS.md`. Resume prompt:

```
You continue sprint work stream B-S2 on machine A, in the working folder that progress/B-S2.md names.
git fetch. Read with git show origin/sprint/dec7:<path>: docs/optimization/sprint/RULES.md, briefs/BRIEF_B-S2_agents_general.md, briefs/AMENDMENTS.md (amendment 10), STRUCTURE.md. Read progress/B-S2.md on your branch.
Stay on sprint/b-s2-agents in that folder; git pull --ff-only. Read the requests addressed to B-S2 in the other branches' notes.
Do the next step that the RESUME block names, editing only files your stream owns. No HYSYS.
Commit and push after each step and update the RESUME block.
```

## 11 Forbidden for you

1. Everything in `RULES.md` section 3 holds, without exception.
2. The chain never loads a bench file (`STRUCTURE.md` section 10). Your chain code (`basis_agent.py`, `reviewer.py`, `a1_*.py`, `a2_strategy.py`, `a3_tradeoff.py`, `_harness.py`) imports no bench module and opens no bench file.
3. No cs4 value, no case name and no unit tag of any case in a prompt, an instruction file (`basis.md`, `reviewer.md`), `handbook_heuristics.csv`, or general code. In your new files this includes comments and docstrings. Stand-in tests use made-up names and round made-up numbers.
4. No test input: you open nothing of test 1 or test 2, and nothing under `C:\work\test sets`.
5. No image and no web for the basis agent, the reviewer agent, A1, A2 and A3. No web search for A1 on cs4 this week.
6. You never read the values of the hand-written cs4 block, skeleton or bounds. `live_check` gives you counts and field names only; the diff tool gives you only a hash.
7. No HYSYS, no `.hsc`, no `.env`. No edit of a file in section 7's "must not edit" list; ask its owner by a request line.
