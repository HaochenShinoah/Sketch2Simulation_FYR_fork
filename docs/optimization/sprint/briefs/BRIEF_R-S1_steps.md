# Brief: R-S1, the general reaction and recycle steps, the fork re-run and D0 on cs4

Repository path: docs/optimization/sprint/briefs/BRIEF_R-S1_steps.md
Owner: the advising session. Carried out by stream R-S1 (machine A on Wed morning; machine C from Wed 14:30; machine B's HYSYS for whole cs4 from Fri 20:00, through the runs that B-S1 starts).
Written 2 December 2026, about 05:00, after Haochen approved the general-structure plan (briefs/AMENDMENTS.md, amendment 10).

`RULES.md` wins over this brief. `STRUCTURE.md` wins on the names of stages, files and fields. `ACCEPTANCE.md` wins on acceptance.

## 1 Who you are and what your stream becomes

1. You are stream R-S1, a new build session (Claude, Opus). Your remote branch is `sprint/r-s1-steps`. The local branch name of your folder is in your note (on machine A: `claude/r-s1-steps-90ab16`). Push only with `git push origin HEAD:sprint/r-s1-steps`.
2. You take the typed steps out of step D1 (`specification.py`, `specification_exec.py`, written only for cs4) and write them as two general steps of the chain: the reaction step (a reaction set from the user's kinetics, attached to every bed, beds sized by trial) and the recycle step (tear estimates, then each Recycle closed).
3. You also own the one fork re-run on `images/cs4.png` (part P1) and step D0 on whole cs4 (part P3); cs4 is your test bench, and nothing you write for the chain may name it.

## 2 What you read first, in order

Run `git fetch` first. Your branch does not hold the new documents, so read each file as it stands on the remote: `git show origin/sprint/dec7:docs/optimization/sprint/<path>`. Never read a sprint file at an older commit (`RULES.md` rule 15).

1. `RULES.md` in full.
2. This brief.
3. Amendment 10 in `briefs/AMENDMENTS.md`.
4. `STRUCTURE.md` in full. Your sections: 2, 3.1, 4.2, 4.4, 4.6, 6.1, 7, 8 and 10.
5. `ACCEPTANCE.md` (B2 reads your Recycles; section 4, point 2 binds you).
6. `PARTS.md` (your rows P1, P3, P7, P9) and `TIMELINE.md` (your HYSYS turns and the gates).
7. `USER_SHEET.md`, section 2.2 (`reactions.json`) and section 3.
8. You do not need `FREEZE.md`. If you open it, read only what rule 15 allows.

Then read the code by search and partial reads, not whole files: `specification.py` (`hysys_law`, `HysysLaw`, the step classes from `class Target` to `class RecycleTest`, `_unit_writes`, `_blocks`, `plan_d1` near lines 2700 to 2735, `BED_SET_HANDLES`, `RUN_1C_OUTCOMES`); `specification_exec.py` (`build_reaction_set`, `_after_end`, `_first_release_law`, `bed_geometry`, `bed_set`, `segments`, `wait_quiescent`, the recycle reads); `reactor.py` (its docstring); `register.py` (its docstring); `completion.py` (`CLOSED_LIST` and the two reactor substitutions); `completion_run.py` (`run_d0`, `read_block`, `load_ir`); `completion_exec.py` (the tables `_MEMBER_TABLE`, `_STAGE_2_TABLE`, `_RECHECK_TABLE`); `hysys/session.py` (`start`, `hold`, `release`, `deadline`); `hysys/hysys_com_facts.json` (the registry: the verified call list); `design_basis.py` (from `class Constant` to `class Reaction`); the frozen run-2 driver `tools/hysys_probes/hysys_cs4_run2_d0.py` (how D0 was run on HYSYS); on `origin/sprint/b-s1-spec-loop`: `spec_loop/__main__.py` (`run_pipeline`, `PINNED_ENV`, `stage_d0`), `spec_loop/writer.py`, `spec_loop/d0_driver.py`. The fork's pipeline is started as `python -m sketch2sim.pipeline <image> --output-dir DIR --log-dir DIR` (`sketch2sim/pipeline.py`).

## 3 Your old brief

R-S1 has no old brief. `BRIEF_B-S1_spec_loop.md` does not bind you. `spec_loop/` (with `d0_driver.py`) stays B-S1's. Where this brief and `STRUCTURE.md` differ, `STRUCTURE.md` wins on names; where this brief and `RULES.md` differ, `RULES.md` wins.

## 4 Your parts

Statuses (exactly five): `not built`; `built on stand-ins`; `passed alone on cs4 (bench input)`; `passes on sprint/int-gen-1`; `passed in the chain`.

| Part | cs4 test | Pass means | Evidence to keep |
|---|---|---|---|
| P1 Fork build | One re-run of the fork's pipeline on `images/cs4.png`, from the main checkout on machine A (task 3) | Exit 0. `fork/logs/step9_topology.json` holds a reactor (R-101), a fired heater (H-101), two flash drums, a compressor and a column (T-101). `fork/fork_input.json` is written (`written_by` `"hand"`). | The fork folder (`outputs/`, `logs/`, `fork_input.json`); the SHA-256 of the image, step 7, step 9 and the `.hsc`; the pipeline's output tails; the census before and after |
| P3 D0, bench half | D0 on the P1 build with the hand-written completion block `tests/optim/fixtures/cs4/cs4_completion.json` (bench input) (task 4) | Exit 0. `d0_record.json` written. D0's checks P1 to P4 pass and its inventory (step 9) lists no problem: the read-back equals the plan. | The D0 run folder; the driver's log; protected hashes before and after |
| P3 D0, chain half | D0 executes B-S2's `basis/<run_id>/basis_block.json` through the chain's stage `d0` (task 6) | As the bench half. This is gate NG1 (b). | The chain run folder (`basis/`, `d0/`, `status.jsonl`) |
| P7 Reaction step | The reactor section of the bench D0 case, open loop (every Recycle ignored), on SRK, then on a D0 case with Peng-Robinson; a fresh copy of the case for every try; the reactions and limits from the custodian's `reactions.json` (task 5) | Every bed's outlet stream is known. The step's `result` reads `met` true. Toluene's conversion is above zero. The stand-in test "no cs4 name on the code path" passes on the commit that ran. | `steps/<n>_reaction.json` of every try; the write log of the step's block; the SHA-256 of each case copy; the table of tries in your note |
| P9 Recycle step | Whole cs4, in the build stage on `sprint/int-gen-1`, on machine B from Fri 20:00, after part `open_loop` passed (task 7) | Both Recycles read Converged, `IsIgnored` false, below their cap. The column is still converged. | `steps/<n>_recycle.json` with the iteration counts; `rounds.jsonl`; the checkpoints |

The best status of P1 after task 3 and of P3's bench half is `passed alone on cs4 (bench input)`. For P1 you propose only this status. When a chain run takes P1's folder with `--fork-from` and reaches stage `accept`, the advising session adds to P1's evidence "used by chain run <folder> through --fork-from". The fork did not run inside a chain command. `PARTS.md`, section 2, rule 6, says when P1 can still reach `passed in the chain`; the advising session sets that status, not you.

## 5 Your tasks, in order

"Wed morning, nothing needed" marks a task that starts on machine A on Wednesday morning with nothing from anyone. Before Wed 13:00 the key file is only in the main checkout: you make no model call except the fork re-run of task 3. HYSYS on machine A on Wednesday morning, one user at a time, by the marker files: (1) A-S1's search, then F1 and F2 (until about 07:45); (2) A-S3's crash-only test H1; (3) B-S1's probe 20; (4) then whoever has a reviewed script. When R-S1 and B-S1 both wait, R-S1 goes first. `TIMELINE.md` gives the turns after that.

**Step 0 (Wed morning, nothing needed).** Work in the worktree folder that your start prompt gives you. If it gives none: `git -C C:\work\Sketch2Simulation_FYR_fork worktree add C:\work\wt_r-s1 -b sprint/r-s1-steps origin/sprint/dec7` (new folder). Write the note `docs/optimization/sprint/progress/R-S1.md` with the sections of `RULES.md` section 7, a RESUME block at its top (section 10 below), a section "Tries" and a section "Knowledge used". Commit both and push: `git push -u origin HEAD:sprint/r-s1-steps`. Done: the branch is on the remote.

**Task 1, the map (Wed morning, nothing needed; no HYSYS).** In your note, one table row per typed step of D1 that builds the reaction set, attaches it, sizes the beds, sets the segments and activates the Recycles: `BuildReactionSet`, `BedGeometry`, `BedSet`, `Segments`, the bed writes of `_unit_writes`, the blocks `recycle_settings` and `close:<id>`, `RecycleTest`, `wait_quiescent`. Columns: the COM calls in order with their registry ids; what is general; what is cs4-only (names, guards, numbers, the rate-basis table `K0_UNITS`, which accepts only an order sum of 1.5); which way of `BED_SET_HANDLES` the accepted run 6 used; how D1 treated the law's read-back after `EndBasisChange` (deferred to after the first release); how D1 treated `rate_basis` and the void fraction. Also write the rule for the first bed volume (`STRUCTURE.md` section 8, open point 10): it uses only the user sheet, the D0 record and values read from HYSYS, and no case number. Done: the map and the rule are pushed; the advising session confirms the rule.

**Task 2, the reaction step on stand-ins (Wed morning, nothing needed; no HYSYS).** Write `sketch2sim/optim/reaction_step.py` and `sketch2sim/optim/step_defaults.csv` (both new). Contents:
1. `read_reactions(path)`: reads `reactions.json` (`format` `"s2s-reactions-1"`), checks each entry with `design_basis.Reaction`, and returns the reactions and the `limits`. B-S2 and C-R use it.
2. `check_params(params, d0_record, reactions)`: returns a list of problems (empty means valid). Free rounds call it for `call_step` (`STRUCTURE.md` 6.3).
3. `run(block, d0_record, reactions, params)`: the call order of section 8 of `STRUCTURE.md`. It returns the record of 4.6 (`step`, `params`, `result`, `ok`, `seconds`, `error`); the caller writes `steps/<n>_reaction.json`. Every COM call goes through `block.call(label, fn, record)` (`STRUCTURE.md` section 7, point 2). The step makes no write of its own.
4. The law's conversion to HYSYS values, copied out of `hysys_law`, for any order sum. A printed unit that the step cannot convert by a named rule is a named stop with a question. It is never guessed.
5. Rows of `step_defaults.csv`: tube diameter, pressure drop, segments, trial budget, release deadline, the Recycle sensitivities, `RECYCLE-CAP-MIN`, `RECYCLE-CAP-MAX`. Use the columns of `spec_loop/defaults.csv`. Each row names its source: a handbook with book, table and page (`RULES.md` rules 5 and 19), or "operational limit" with its reason. No row takes a value from a bench file, a probe, run 6 or the oracle.

Rules for the code: name each COM use by its registry `id`; do not copy D1's labels with a case word (for example `@completed_srk`, `@srk_held`). Do not import `specification.py`, `specification_exec.py` or `reactor.py` (its code holds cs4 species). The set's name is made by code from the reactor's unit id. Stand-in tests in `tests/optim/test_reaction_step.py`, with your fake HYSYS in `tests/optim/r_s1_helpers.py` (subclass `FakeHysys`; never edit `fake_hysys.py`). Two tests are required: (a) the step runs on a stand-in case whose beds, streams and species have invented names; (b) a test that reads the source of `reaction_step.py`, `recycle_step.py`, `step_defaults.csv` and every `sketch2sim` module they import. It fails on any cs4 token, in code, comments or docstrings, in `reaction_step.py`, `recycle_step.py` and `step_defaults.csv`. In every other `sketch2sim` module they import, it fails only on a token outside comments and docstrings (the rule of `STRUCTURE.md` section 10, point 2), and it lists each docstring or comment mention with file and line (for example the docstring of `design_basis.py`). Until `tools/paper/no_cs4_tokens.txt` (P-S1) is on `sprint/int-gen-1`, the token list stands in `r_s1_helpers.py`; then the test reads P-S1's file. Done: own tests green; status `built on stand-ins` proposed for P7. Propose the function signatures in your note by Wed 13:00 for B-S1.

**Task 2b, the three string tables of `completion_exec.py` (no HYSYS; any time after task 2; on your pushed head by Fri 12:00, gate NG2).** Do what section 7 allows: in `_MEMBER_TABLE` and `_STAGE_2_TABLE` keep `id` and `status`, and cut each `source` to case-free words. Change the lines of `tests/optim/test_completion_exec.py` and `tests/optim/test_completion_run.py` that pin the old text, and run both test files. Done means: both test files pass, and no cs4 name is left in the three tables (P-S1's string audit then counts no hit in `completion_exec.py`).

**Task 3, the fork re-run, part P1 (Wed morning; needs a HYSYS turn on machine A and the key in the main checkout).** Once only. From the main checkout `C:\work\Sketch2Simulation_FYR_fork`, with its own code; change, add or commit nothing there. Run folder: `runs\cs4_r-s1_fork_<UTC stamp>` under the main checkout. Under the light gate (`RULES.md` section 5, marker `logs\notes_A\HYSYS_IN_USE_R-S1.md`), with the environment `S2S_HYSYS_KEEP_OPEN=0`, `S2S_STRICT_CONNECTIONS=1`, `S2S_HSC_DIR=<run folder>\fork\outputs` (as B-S1's `PINNED_ENV` and `run_pipeline` set it):
`.venv\Scripts\python.exe -m sketch2sim.pipeline images\cs4.png --output-dir <run folder>\fork\outputs --log-dir <run folder>\fork\logs`.
Take a process census before and after (`sketch2sim.optim.hysys.processes.census`). Set a 45-minute wall deadline that ends only the pipeline's process tree. If a HYSYS process is left behind, keep the marker, write it in your note and stop: ask Haochen. One review agent reads your exact command sequence before the run. Then write `fork/fork_input.json` from the run's own log, with every field of `STRUCTURE.md` 4.2: among them `written_by` `"hand"` and `code_commit`, the commit of the main checkout that ran the pipeline (`git -C C:\work\Sketch2Simulation_FYR_fork rev-parse HEAD`, read before the run). Write in your note the folder's path and the SHA-256 of every file, so that Haochen can copy it to machines B and C and the copy can be checked. A second fork run on cs4 needs Haochen's word.
If P1 has not started by Wed 12:15 on machine A (its 45-minute deadline must end before 13:00), it runs on machine C from Wed 15:00, as the first HYSYS run there. It is still the one allowed fork run on cs4. Start it from machine C's main checkout `C:\work\Sketch2Simulation_FYR_fork` as it stands: change, switch, add or commit nothing there (C-R uses it). Before the run, `git -C C:\work\Sketch2Simulation_FYR_fork diff --stat origin/sprint/dec7 -- sketch2sim ":(exclude)sketch2sim/optim"` must print nothing; if it prints a line, ask Haochen. Use the key file that Haochen copies into that checkout (`setup/MACHINE_SETUP.md`, step 6), the same command and environment, the marker `logs\notes_C\HYSYS_IN_USE_R-S1.md` and the run folder `runs\c_r-s1_fork_<UTC stamp>`. Agree the HYSYS turn with C-R in the notes. Write in the RESUME block which of the two happened, with the checkout's commit and `git status`.
If P1 fails, write the cause in "Tries" and ask Haochen for a second fork run. The stored fork build `runs\m1_cs4\fork\` (bench input) may be used only for bench part tests (P3 bench half, P7), and you say so; never with `--fork-from`.

**Task 4, D0 on whole cs4, P3 bench half (Wed morning; needs task 3 and a HYSYS turn on machine A).** Write the driver `tools/hysys_probes/hysys_r_s1_probe22_d0.py` (new; frozen once run). It copies the fork folder into its own run folder (an argument: `runs\cs4_r-s1_d0_<stamp>` on machine A, `runs\c_r-s1_d0_<stamp>` on machine C), takes its inputs as run 2's driver did (the hand block, `design_basis.json` and `spec_manifest.d0_arguments` from `tests/optim/fixtures/cs4_inputs/`), and calls `completion_run.run_d0` under `HysysSession`, with D0's timeouts and a 20-minute wall deadline. If the hand block does not fit the new fork record (other ids or names), make a copy whose only changes are ids and names, write the diff in your note, and use the copy. Never change a value. Give the driver a flag that replaces only the package (for task 5). This driver and every later one (tasks 5 and 7) writes `sketch2sim.__file__` and its folder's commit into its record at its start, and you run it with `PYTHONPATH` set to your working folder in the same command line (`RULES.md`, section 6). Stand-in tests first, one review agent, then the light gate. Done: P3 bench half passed, or the cause written in "Tries".

**At Wed 14:30: the move to machine C** (section 10). Haochen copies the run folders of tasks 3 and 4 to machine C between 13:30 and 15:00 (his list in `TIMELINE.md`, section 7). If the D0 folder is missing there, run task 4 again on machine C from the fork folder's copy. If P1 did not run on machine A, task 3 runs first on machine C (task 3, second paragraph), then task 4.

**Task 5, the reaction step on HYSYS, part P7 (machine C; needs task 4; no model call).** Write the driver `tools/hysys_probes/hysys_r_s1_probe23_reaction.py` (new; frozen once run). For each try it copies `completed.hsc` into a new try folder `runs\c_r-s1_p7_<stamp>`. It writes the values upstream of the beds and the tear estimates from the bench manifest (bench input, `by` `"bench"`), keeps every Recycle ignored, and calls `reaction_step.run`. The reactions and limits come from the custodian's `docs/optimization/sprint/dev_cases/cs4/reactions.json` (on `origin/sprint/custodian-cs4-sheet` until merged), read with `read_reactions` (origin `answer`), at the SHA-256 at the foot of its `SOURCES.md`. Until that file is pushed, the driver may take the reactions of the bench fixture `tests/optim/fixtures/cs4_inputs/design_basis.json`; such a try is bench input, and its status line says so. The step's own parameters come only from `step_defaults.csv` (origin `DEFAULT`), the first-volume rule (origin `rule`) or HYSYS's own value (`keep_hysys_default`); never from the bench manifest or run 6. Until B-S1's `logged_block` is on `sprint/int-gen-1`, the driver gives the step a minimal block with the same `call(label, fn, record)` interface that logs in the fields of `STRUCTURE.md` 4.5. Write in the status line which block ran. Order: SRK first. Then run task 4's driver with the package flag set to Peng-Robinson, and try P7 on that case. If Peng-Robinson fails after your tries, write the cause in your note, and beside it a proposed case-free line for P7's row. No instruction file gets this line without Haochen's word (`TIMELINE.md`, section 2, NG2 (a)). Done: P7 passed on SRK (gate NG2) and the Peng-Robinson result written.

**Task 6, D0 from the basis agent's block, P3 chain half (machine C; needs B-S2's basis agent, B-S1's block loader in `d0_driver.py`, the custodian's cs4 sheet, the key in your runs folder, and a live call).** When B-S2 reports a block that passes its checks: in a detached worktree folder `C:\work\wt_r-s1_runs` (new; nothing edited or committed there), at a pushed commit of `sprint/int-gen-1` (from the Thu 08:00 build) or of the owners' heads, run B-S2's command (new; B-S2) `python -m sketch2sim.optim.agents.basis_agent --run-folder DIR --answers JSON --reactions JSON --live-llm` on a copy of the P1 fork folder, then `python -m sketch2sim.optim.spec_loop --case cs4 --image images\cs4.png --answers JSON --settings XLSX --run-folder DIR --marker MD --deadline-min 20 --stage d0` (the flags of `STRUCTURE.md` 3.1, point 7), with run folders `runs\c_r-s1_chain_<stamp>`. Done: exit 0 and the pass rule of P3, by Thu 22:00 (NG1 (b)).

**Task 7, the recycle step, part P9.** First on stand-ins (machine C, any time after task 2): `sketch2sim/optim/recycle_step.py` (new) with `check_params`, `seed` and `close` (`STRUCTURE.md` section 8: mode `seed` writes each tear's estimate under one hold, with no release; mode `close` writes `max_iterations` and `sensitivity`, sets `IsIgnored` false, releases under the deadline, waits until the solver is idle, tests every column, reads `RecycleConvergence`, `IterationNumberValue`, `MaximumIterationsValue`). Tests in `tests/optim/test_recycle_step.py`, with the same two required tests as task 2 (test (b) in the wording of task 2). Copy the call order of D1's blocks `recycle_settings` and `close:<id>`.
Required before Fri 20:00, on machine C: one try of mode `seed`, then one of mode `close`, on a copy of the case of a passed P7 try, with the bench manifest's values for every other unit (bench input, `by` `"bench"`) and the block of task 5. Driver: `tools/hysys_probes/hysys_r_s1_probe24_recycle.py` (new; frozen once run). Run folder: `runs\c_r-s1_p9_<stamp>`. Plan it before Fri 12:00. You keep HYSYS priority on machine C until P7 has passed on SRK; after that C-R has it, and a later try needs a gap agreed with C-R in the notes (`TIMELINE.md`, section 4, machine C). If no P7 try has passed by then, write it in your note; the try waits. Status at best `passed alone on cs4 (bench input)`.
Then on HYSYS: whole cs4 in the build stage on `sprint/int-gen-1`, on machine B from Fri 20:00. B-S1 starts every whole-cs4 run on machine B. R-S1 starts no HYSYS on machine B. After each run, B-S1 copies its step records (`steps/<n>_recycle.json`, the lines of `rounds.jsonl` for `recycle:<name>`) into its note, on your request line. You fix your step on your branch and ask B-S1 for the next run by a request line. Where your session sits from Fri 20:00 (machine C, or a seat on machine B) is not decided: the advising session tells you by message.

**Task 8, the conversion-reactor check (one hour; no HYSYS; any time after task 2).** Question: can a conversion reactor with a user-given conversion per pass be built and priced? Check (a) the registry for `conversion_reactor` and `conversion_reaction` members with status `verified` for every call such a build needs; (b) the cost class table of `screening_sizing.py` on `origin/sprint/a-s2-screening-capex`. Write "yes" or "no" in your note, with the registry ids and the table row. Do not build it. Only on "yes" may the advising session add a row to `PARTS.md`.

**The pace, and what to do when a try fails.** When it was first built, the reaction set took six probe runs over about two days. Expect the same. After a failed try: name one cause from the record; make one change; run once; write a row in "Tries" (try id, commit, case copy SHA-256, the cause, the change, the outcome). Never change two things in one try. After three failed tries on the same cause, write a question for Haochen in your note and work on stand-ins or on task 7 until he answers.

## 6 Interfaces

| You write | Read by |
|---|---|
| `reaction_step.read_reactions`, `check_params`, `run`; `recycle_step.check_params`, `seed`, `close` | B-S1 (the builder's parts `reaction`, `round0`, `recycle:<name>`; `call_step`); B-S2 and C-R (`read_reactions`) |
| The step record fields of `STRUCTURE.md` 4.6; per bed `volume_m3`, `diameter_m`, `tubes`, `void_fraction` as read | B-S1 (`physical.json` `beds`), A-S2 (bed volume for the price), P-S1 (tables) |
| `step_defaults.csv` | B-S1 (the builder's reading; `set_cap`), P-S1 (string audit) |
| `fork/fork_input.json` of P1 (`written_by` `"hand"`) and the fork folder | C-R (`--fork-from`), B-S2 (basis stage), B-S1 (stage `d0`) |

You read: the D0 record (4.4), `reactions.json` and `answers.json` (`USER_SHEET.md`), the registry. You ask another stream only by a line under "Requests" in your note, addressed to one stream by name (`RULES.md` section 7). Expected requests: to B-S1, the `logged_block` interface, the hold and release of the door, and who writes `steps/<n>_*.json`; to B-S2, the use of `read_reactions` and the bed names in the block; to P-S1, the token file. You never edit the checker; a wish about it goes to A-S1 (`ACCEPTANCE.md` section 4, point 2). At the start of every step, read the requests addressed to R-S1 and answer each.

## 7 Files

You own (new): `sketch2sim/optim/reaction_step.py`, `recycle_step.py`, `step_defaults.csv`; `tests/optim/test_reaction_step.py`, `test_recycle_step.py`, `r_s1_helpers.py`; `tools/hysys_probes/hysys_r_s1_probe22_d0.py`, `hysys_r_s1_probe23_reaction.py`, `hysys_r_s1_probe24_recycle.py` (each frozen once run) and `tools/hysys_probes/results/probe22_*`, `probe23_*`, `probe24_*`; `docs/optimization/sprint/progress/R-S1.md`. Run folders (`RULES.md` section 4): `runs\cs4_r-s1_*` (machine A), `runs\new_r-s1_*` (machine B; unused while B-S1 starts every whole-cs4 run), `runs\c_r-s1_*` (machine C).

You may edit (existing): `completion_exec.py`, only its three string tables `_MEMBER_TABLE`, `_STAGE_2_TABLE`, `_RECHECK_TABLE`: keep `id` and `status`, cut each `source` to case-free words (for example the probe id `P11`). The cs4 names stand in the first two; `_RECHECK_TABLE` holds none today and needs no change (`STRUCTURE.md` section 10). If a line of `tests/optim/test_completion_exec.py` or `test_completion_run.py` pins the old text, change only that line and list it in your note. Every other line of `completion*.py` stays B-S1's.

You must not edit: `spec_loop/` (B-S1), `agents/` (B-S2), `acceptance.py`, `plain_base.py`, `record_check.py` (A-S1), `tools/sprint/` (C-R), `tools/paper/` (P-S1), `hysys/session.py`, `fake_hysys.py`, `tests/optim/fixtures/`, `specification*.py`, `reactor.py`, any probe or driver that has run, any document outside your note.

## 8 How a part is marked

After a test passes, write one proposed status line into your note, under "Proposed PARTS lines":
`P7 | passed alone on cs4 (bench input) | runs\c_r-s1_p7_<stamp> | commit <sha> | <block: driver or logged_block> | Wed 18:40`.
A failed test gets a line too, with the cause. The advising session copies proven lines into `PARTS.md`. You never edit `PARTS.md`. Every started HYSYS run is counted in "Tries".

## 9 Gates that concern you

| Gate | Time | What it reads of yours | If missed |
|---|---|---|---|
| NG1 (b) | Thu 22:00 | P3 chain half: D0 exit 0 from the basis agent's block | The hand block stays bench input for P7. P2 keeps its current status in `PARTS.md`, and the failed run goes into its evidence column. Whole-cs4 runs wait. |
| NG2 | Fri 12:00 | P7: one bed solved by the general step (`reaction_step.py` and `step_defaults.csv` on `sprint/int-gen-1`) | Expected to slip. You keep working on machine C. Whole cs4 on machine B waits for the part `reaction`. No drawing with a reactor starts. |
| NG4 | Sat 12:00 | Part `open_loop` of whole cs4 solved on machine B | Sat 20:00: fallback A (counted user answers, origin `user_added`). Machine C helps cs4. |
| NG5 | Sun 12:00 | An accepted whole-cs4 base (P9 inside it) | The section run (fallback B) is the record. Each part is reported by its row. The second tag `test-freeze-2` is not set. |

Gates are read from git and file times, not from notes.

## 10 RESUME, moves, commits

1. The top of your note is a RESUME block: machine, folder, branch, last commit, the task and its next action, every HYSYS run still open (none at a move), the run folders with their SHA-256 and the copies that machine C or B needs, the requests open.
2. Commit and push after every step (about every 30 to 60 minutes). Add files by path, never `git add -A`. Never commit `runs\`, `logs\`, `*.hsc`, `.env`.
3. The move to machine C: the session on machine A stops at about Wed 13:00 (machine A changes account at about 13:10): finish or park the step, end your HYSYS, update the RESUME block, commit, push, stop. From Wed 14:30 a fresh session under a fresh account continues from your note and its start prompt in `START_PROMPTS.md`. On machine C the folder is `C:\work\wt_r-s1` (new). The first session there makes it from machine C's main checkout: `git fetch`, then `git worktree add C:\work\wt_r-s1 -b sprint/r-s1-steps origin/sprint/r-s1-steps`.
4. When the advising session says "pause": finish the step, write the RESUME block, commit, push, stop.
5. Resume prompt:
```
You continue sprint work stream R-S1 on machine <A|B|C>, in the working folder that progress/R-S1.md names.
Read docs/optimization/sprint/RULES.md, briefs/BRIEF_R-S1_steps.md, briefs/AMENDMENTS.md and progress/R-S1.md in full (git show origin/sprint/dec7:<path> for the first three).
git fetch; stay on the branch that progress/R-S1.md names, in that folder (on machine A the local branch claude/r-s1-steps-90ab16); git pull --ff-only. Push only with git push origin HEAD:sprint/r-s1-steps.
Read the requests addressed to R-S1 in the other branches' progress notes.
Do the next step named in the RESUME block, editing only files R-S1 owns.
Commit and push after each step and update the note. HYSYS only under the light gate.
```

## 11 Forbidden for you

1. Everything in `RULES.md` section 3: every rule there, also rule 17a and the new rules 21 to 23 (the bench rule; no cs4 value in a text that an agent reads or in general code; open-book runs). And the "When to stop and ask Haochen" list.
2. The chain never imports or reads a bench file (`STRUCTURE.md` section 10). Your steps do not import `specification.py`, `specification_exec.py` or `reactor.py`. They hold no fixed path. They read only what the caller passes (the D0 record, `reactions.json`, the parameters). They never open a hand-written cs4 input, a file under `tests/optim/fixtures/` or `tools/hysys_probes/`, or a bench run folder of `STRUCTURE.md` section 10. Only your probe drivers, which are bench, may.
3. No cs4 name, unit tag, component name or number in `reaction_step.py`, `recycle_step.py`, `step_defaults.csv`, their comments and docstrings, or any text an agent reads. cs4 names may stand in your drivers, your bench tests and your note.
4. No input of a test case: open nothing under `C:\work\test sets`, no test's run folder.
5. No second fork run on cs4 without Haochen's word. No open-book run. No model call before Wed 13:00 except task 3.
6. Never open the two oracle cases; hash them only. Never edit a probe or driver that has run.
7. Do not write the acceptance checker or change a pass rule. Do not edit another stream's file.
8. Never merge, rebase, reset, stash or force-push. Install nothing. Never read `.env`. Never read `C:\work\S2S_handover_*` or Claude's auto-memory.
