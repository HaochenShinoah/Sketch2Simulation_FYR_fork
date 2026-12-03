# TIMELINE: stages, gates and machines from Wed 2 Dec to Mon 7 Dec 2026

Repository path: docs/optimization/sprint/TIMELINE.md
Owner: the advising session (on the next account: its successor). A change of a gate needs Haochen's word.
Written Wed 2 Dec, about 05:00, after Haochen approved the general-structure plan (`briefs/AMENDMENTS.md`, amendment 10). Revised the same morning after five reviewers read it, and in a final pass; the conditions of the gates (column "What must be true") did not change (NG3's row now also states what it already implied). All times are laptop time (UTC). `RULES.md` wins over this page. The parts P0 to P18 and P12b: `PARTS.md`. The chain and its files: `STRUCTURE.md`. Brought in line with amendment 13 (R-S1 stays on machine A; machine C runs only C-R; all of machine A's streams run at once) on 2 December 2026 at about 15:45.

All hours below are estimates. Nothing is measured. No general build with a reactor or a recycle has ever run in this project.

## 1 The stages N0 to N6

| Stage | From, to | Work |
|---|---|---|
| N0 Plan and restart | Wed 03:00 to Wed 13:00 | The plan documents are written, reviewed and pushed (about 07:00). The agents-off search S3 ends and is recorded. From about 07:00 the streams work on machine A (section 3). |
| N1 First contact | Wed 13:00 to Thu 22:00 | Machine B: the door and round 0 on cs4's separation section. Machine C: C-R (section 4, machine C). Machine A: the crash smoke, the first live calls of A1, A2 and A3, the checker's bench test; R-S1's first tries of the reaction step and D0 from the basis agent's block (amendment 13). |
| Integration | Thu 08:00 and Thu 20:00 | `sprint/int-gen-1` is built (section 5): a first build at 08:00; the build read for NG1 at 20:00. Whole cs4 runs on machine B only from a green build, and not before Fri 20:00. (amendments 52 and 54) By Haochen's words of Thu 3 Dec, Fri 20:00 is no longer a limit, and section 5, point 6, holds one exception to the green build for Thu 3 and Fri 4 Dec. |
| N2 Sections | Thu 22:00 to Fri 20:00 | The separation section through the builder, the column step, acceptance, export and one evaluation. The reaction step on SRK and on Peng-Robinson. The open-book builder on stand-ins, then on Oracle 3 from Fri 12:00. |
| N3 Whole cs4 | Fri 20:00 to Sun 12:00 | On machine B: the parts of `STRUCTURE.md` 6.1, long order, then acceptance and export. |
| N4 Campaign | Fri 12:00 to Mon 08:00 (results may be added until Tue 8 Dec 18:00) | Machine C: Oracle 3 closed-book and open-book. After the tag `test-freeze`: attempt 1 of test 1 and of test 2. Further unseen drawings only if time is left. |
| N5 Runs of record | Sat 12:00 to Mon 02:00 | Machine A: search runs of record (section 6). Saturday: the section run. Whole cs4 only from a chain run made at the commit of the NG5 merge (section 6, point 2). |
| N6 Close | Mon 02:00 to Mon 08:00 | Last start of a run: Mon 02:00. A fix merge at 07:00, only on Haochen's word. The paper tools write the tables. Mon 08:00: everything pushed; `PARTS.md` final. |

## 2 The gates NG1 to NG5

Amendment 10 withdraws the gates G1 to G8 of amendment 6. A gate is decided from the files named below and from commit times in git. It is never decided from a progress note alone: some notes ran 1 to 1.5 h fast. "Run folder" means the chain run folder of `STRUCTURE.md` 3.1. A command of the `spec_loop` package writes no exit code into `command.jsonl`; its exit code is the field `exit` of the `end` line of `spec_loop_log.jsonl` (`spec_loop/__main__.py`, `EXIT`). A run through `run_case.py` has its exit codes in `status.jsonl`.

| Gate | Time | What must be true | What is read to decide | If it is missed |
|---|---|---|---|---|
| NG1 | Thu 22:00 | (a) The door wrote round 0 on HYSYS and read it back, on the separation section. (b) D0 ended with exit 0 from the basis agent's block, on whole cs4. (c) The crash smoke ran, and A1, A2 and A3 each gave one accepted live answer on the bench. | (a) B-S1's run folder: `loop/<run_id>/write_log.jsonl` (every `round0` line `ok` and `read_back_ok` true). (b) R-S1's run folder of its task 6, on machine A since amendment 13, `runs\cs4_r-s1_chain_<stamp>`: `basis/<run_id>/basis_block.json` (no fallback), `d0/<run_id>/d0_record.json`, and exit 0 in the `end` line of `spec_loop_log.jsonl` for the `--stage d0` command. (c) A-S3's run folder: `a4_events.jsonl`; the bench run folders' `agents/llm_calls.jsonl`. | (a) One more day on machine B; NG2's part on B moves with it. (b) The hand block stays as bench input for P7. P2 keeps its current status in `PARTS.md`, and the failed run goes into its evidence column (`PARTS.md` section 2, rule 3). (c) A second session on machine A helps. |
| NG2 | Fri 12:00 | (a) One reactor bed solved by the general reaction step. (b) The free rounds ended one HYSYS run of the build stage without a fault of their own code. | (a) R-S1's try folder, on machine A since amendment 13, `runs\cs4_r-s1_p7_<stamp>` (its task 5 driver, probe 23): `steps/<n>_reaction.json` with a bed `solved` true, run with a commit of `reaction_step.py` that is on `sprint/int-gen-1`; or, in a build-stage run, `loop/<run_id>/steps/<n>_reaction.json`. (b) B-S1's run folder of a build-stage run whose `loop/<run_id>/loop_result.json` reads `free_rounds` "on" (with its `stop_reason`) and whose `rounds.jsonl` holds a free round (`by` "llm"): the exit code is neither 8 (error) nor 9 (a HYSYS left behind). | (a) NG4 moves with it; R-S1 goes on, on machine A, in the HYSYS order of `briefs/AMENDMENTS.md`, amendment 13, 13.3 (section 4, machine A). Peng-Robinson fails: the advising session writes it in P7's row of `PARTS.md` and in `STRUCTURE.md` section 11, item 3, as a stated limit. No instruction file gets this line. If the basis agent then picks a package that the reaction step cannot run, that is a visible failed row in `PARTS.md`. A line in an instruction file needs Haochen's word; `KNOWLEDGE_FLOW.md` section 5 then says that the package of every later chain run was steered by a result learned on cs4. (b) Free rounds off: every later command carries `--free-rounds off`, and the fixed menu runs (`STRUCTURE.md` 6.5). |
| NG3 | Fri 20:00 | The separation section is accepted and exported by a chain run from `sprint/int-gen-1`, and one evaluation ran on its base folder. (Already implied, and not a new condition: probe 20 has run and B-S1's note names the verified molecular-weight members. Without them the acceptance checker exits 2: `ACCEPTANCE.md`, section 4, point 3. The section's sheet also needs Haochen's decision of `USER_SHEET.md`, section 7, point 6.) | The run folder: `accept/<run_id>/acceptance.json` (`accepted` and `searchable` true, exit 0); `base/handover.json`; stage `dry_run` with exit 0 in `status.jsonl`. The evaluation (section 4, machine B, Fri 12:00-24:00): `runs\new_sec_e1_<n>\evaluations.jsonl`, one row with CapEx, OpEx and CO2e, and A1's line in its `agents\llm_calls.jsonl`. | No tag `test-freeze`: no frozen test and no unseen drawing starts. B-S1 stays on the section first, because fallback B needs its base. The advising session reads NG3 again at Sat 08:00, Sat 20:00 and Sun 08:00; the NG3 merge, the tag and the test attempts move with it. Slots R1 to R5 run bench part tests (P13 to P16, agents on) until a section base from the NG3 merge's commit exists. If NG3 does not hold by Sun 08:00, the advising session reports it; whether the tests get an attempt this week is Haochen's decision. |
| NG4 | Sat 12:00 | Whole cs4 solved with every Recycle still ignored (the part `open_loop`). | The whole-cs4 run folder: `loop/<run_id>/spec_loop_log.jsonl`, the event `pass_test` of part `open_loop` with `passed` true, and `checkpoints/open_loop.hsc` (amendment 22: B-S1 moved the pass field from `rounds.jsonl` to the event log; the condition is unchanged; Haochen's word of 2 December, about 22:39, point 12). | Machine C helps whole cs4 after its test attempt. From Sat 20:00 fallback A is allowed (section 8, item 6). |
| NG5 | Sun 12:00 | An accepted whole-cs4 base folder. | The whole-cs4 run folder: `accept/<run_id>/acceptance.json` (`accepted` and `searchable` true); `plain_base check` exit 0. Then the NG5 merge (section 6, point 2), the whole-cs4 chain run of record from its commit, and the tag `test-freeze-2`; the merge and the tag each on Haochen's word. | The section run (fallback B) is the headline. Fallback A goes on until the last start, Mon 02:00. Each part is reported by its row in `PARTS.md`. There is no fallback C. |

Two further checks have no gate number. Thu 20:00: `sprint/int-gen-1` is green (section 5); if not, no whole-cs4 run starts on machine B. (amendment 54) One exception for Thu 3 and Fri 4 Dec, by Haochen's word of Thu 3 Dec, about 22:06: section 5, point 6. Sat 20:00: Oracle 3 has an accepted base through the tagged chain (read: Oracle 3's `acceptance.json`); if not, further unseen drawings (those after the two frozen tests) get base-case attempts only (the chain stops after `dry_run`), and machine C helps whole cs4 if NG4 was missed. This check changes nothing for test 1 and test 2: their command lines change only before the tag, on Haochen's word (`FREEZE.md`, section "Search profile, order and commands", last line). (amendment 45) NG1, by Haochen's word of Thu 3 Dec, about 15:52: a part of NG1 whose rerun has not ended at Thu 22:00 is read when the rerun has ended, in the night from Thursday to Friday, on the same build; the reading states the time of the rerun's end and the time of the reading. A rerun that fails is read as failed. If Haochen's copy of part (a)'s run folder is not on machine A at the reading, part (a) is read from the byte copies of five files of that folder that B-S1 commits beside its note, each checked against the folder's committed list of SHA-256 values. (amendment 54) NG2, by Haochen's word of Thu 3 Dec, about 22:06: part (b) is read from the byte copies of five files of B-S1's folder `runs\new_ng1a-rerun_20261203T1903Z` that B-S1 committed beside its note, each checked against the folder's committed list of SHA-256 values, without his copy of the folder on machine A.

## 3 Wednesday on machine A, before 13:00

1. About 05:00 to 07:00: the advising session writes and reviews the plan documents. The search S3 runs (launcher started 03:07:27, wall deadline 07:07, then F1's re-solves).
2. About 07:00: the plan documents are pushed on `sprint/dec7`. Each stream gets its new brief by a message from the advising session, in this order: R-S1, B-S1, A-S3, A-S1, the custodian, B-S2, C-R, P-S1.
3. From then until 13:00, on machine A under the first account: A-S1, A-S3, B-S2, B-S1, R-S1, C-R, P-S1 and the custodian. Each does the first task of its new brief that needs nothing from another stream. Each keeps a RESUME block at the top of its note, and commits and pushes after every step.
4. HYSYS on machine A: one user at a time, under the light gate, with the marker file `logs\notes_A\HYSYS_IN_USE_<stream>.md` (`RULES.md`, section 5). The order:
   1. A-S1: the agents-off search S3 ends, then F1 and F2 (until about 07:45). A-S1 records it and tells A-S3 that the slot is free.
   2. A-S3: the crash-only smoke H1 (no live model call before 13:00, so it shows the crash path, not A4's model answer). Expected end: 08:45.
   3. B-S1: probe 20. Expected end: 09:45.
   4. Then whoever has a reviewed script. When R-S1 and B-S1 both wait, R-S1 goes first. R-S1's scripts: P1, the fork re-run on `images/cs4.png` (expected end 11:00); then D0 with the hand block (task 4; expected end 12:30).
   5. A run that cannot end by 13:00 does not start. No stream starts HYSYS on machine A from 13:00 to 15:00 (amendment 7: the licence check).
   6. What did not run moves. Probe 20: to machine B from 15:00. P1 and task 4's D0: they stay on machine A and run there from 15:00, from machine A's main checkout, in the order of `briefs/AMENDMENTS.md`, amendment 13, 13.3 (section 4, machine A). The move of P1 to machine C is withdrawn (amendment 13).
5. Live model calls before 13:00: the key file is only in the main checkout `C:\work\Sketch2Simulation_FYR_fork`, and only Haochen copies it. So the one live run before 13:00 is P1, started from the main checkout. Every other live call waits for 13:00.
6. Usage guard, read by the advising session at every look (weekly, all models). Below 88 %: every session works. From 88 %: C-R, P-S1 and A-S2 pause at a step boundary. From 92 %: every session pauses at a step boundary with its RESUME block written. The rest, up to 95 %, is for the report at 12:10 and the handover to the next account.
7. 12:10: the report for Haochen is ready. 13:00: B-S1 moves to machine B. 14:30: C-R moves to machine C; R-S1 stays on machine A (amendment 13). On each, a fresh session under a fresh account continues from the stream's note and its start prompt in `START_PROMPTS.md`.

## 4 The three machines, by half days

One HYSYS run per machine at a time. "Bench" means bench input (`STRUCTURE.md`, section 10). Part tests on bench input are never results.

### Machine A (A-S1, A-S2 short, A-S3, B-S2, P-S1, R-S1, the custodian, the advising session)

From Wed 2 Dec, about 14:30, all of machine A's streams run at once (amendment 13, 13.2, point 1). R-S1 stays on machine A (amendment 13). Its cells below were in the table of machine C before amendment 13. Its folders: the worktree folder `C:\work\Sketch2Simulation_FYR_fork\.claude\worktrees\r-s1-steps-90ab16`; for the code of other streams, `C:\work\wt_r-s1_runs` on machine A; run folders `runs\cs4_r-s1_*`; marker `logs\notes_A\HYSYS_IN_USE_R-S1.md`.

| Half day | Streams at work | HYSYS runs, in order | Part tests |
|---|---|---|---|
| Wed 13:00-24:00 | A-S1: `acceptance.py`, `export-chain`, `base_lookup.py`, `record_check` along the chain, on stand-ins. B-S2: live calls of A1, A2, A3 on the bench; the basis agent against D0's checks without HYSYS. A-S2: the reactor price, P12b on stand-ins. P-S1: the audit tool. The custodian: the cs4 sheet. R-S1 (from 14:30): the reaction step on stand-ins. | none 13:00-15:00; then A-S3's H1 if it did not run in the morning; then A-S1's bench re-export `runs\cs4_base_run6b` with base reads (its task 3a; a HYSYS read of at most 20 min, only if a value is not in a record of run 6; due by Thu 12:00). R-S1, from 15:00: if P1 did not run in the morning, first P1 (the fork re-run, from machine A's main checkout), then task 4's D0; then P7 on SRK. | P0, P2 (no HYSYS), P13, P16 (A3 live); R-S1: P1 and P3 bench half (only if run then), P7 |
| Thu 00:00-12:00 | as above; 08:00 the advising session builds `sprint/int-gen-1` (section 5) | A-S1: the checker's bench test (four copies; after P0's `answers.json` and after probe 20's verified members stand in B-S1's note). A-S3: the crash smoke with A4's live call. R-S1: the reaction step on SRK. | P10, P15; R-S1: P7 |
| Thu 12:00-24:00 | as above; the advising session builds `sprint/int-gen-1` again at 20:00 | the agents-on smoke on the bench (60 min planned; its deadline is at least three times its dry run's expected time, rule 24; amendment 22; it is not part of NG1: it starts on the advising session's word after both NG1 reruns, not before about 19:30, or it moves to Friday, amendment 32, 32.3); A-S2's evaluation with the split workbook, from the build for part tests of its slot (amendment 27, 27.4). R-S1: D0 from P2's block, in `C:\work\wt_r-s1_runs`, run folder `runs\cs4_r-s1_chain_<stamp>` (NG1 (b) at 22:00); reaction tries | P14, P12b; NG1 (c) at 22:00; R-S1: P2, P3 chain half, P7 |
| Fri 00:00-12:00 | A-S1, B-S2 (the reviewer agent; the image for `builder`), A-S3, P-S1, R-S1 | F1 and F2 on S3's ledger without the two cs4 files; then one full agents-on search on the bench, a part test of P13 to P16 together. R-S1: the reaction step on Peng-Robinson; one bed solved (NG2 at 12:00); then, on a passed P7 case, the bench try of the recycle step (probe 24: mode `seed`, then mode `close`), planned before 12:00 | P16, P17 (first audit count); R-S1: P7, P9 (bench try) |
| Fri 12:00-24:00 | as above. R-S1 writes the recycle step on stand-ins. From 20:00 its steps run inside the whole-cs4 runs that B-S1 starts on machine B; R-S1 starts no HYSYS there, and its session stays on machine A, in its worktree folder (decided by the advising session on Thu 3 Dec; amendment 32). | the full agents-on bench search ends (at most 5 h planned; on cs4 its deadline is a safety net of at least three times its expected time, rule 24; amendment 22). R-S1: the bench try of the recycle step (probe 24) before 20:00 at the latest, if it did not run in the morning. | P13 to P16 (bench); R-S1: P9 (bench try) |
| Sat 00:00-12:00 | A-S1 prepares the runs of record; Haochen copies the section's chain run folder from machine B | none needed; a bench rerun if a slot is free | P11 (the copy is checked by its hashes) |
| Sat 12:00-24:00 | A-S1 starts the runs of record | R1 12:00, R2 17:00, R3 22:00 (section 6) | P12 to P17 in the chain, section |
| Sun 00:00-12:00 | as above | R3 ends; R4 03:00; R5 08:00 | as above |
| Sun 12:00-24:00 | as above; Haochen copies the whole-cs4 chain run folder made at the NG5 merge's commit | R6 13:00, R7 18:00, R8 23:00: whole cs4 only from a chain run at the NG5 merge's commit; else the section | P12 to P17 in the chain, whole |
| Mon 00:00-08:00 | the advising session: `PARTS.md` final; P-S1: the tables | the last start 02:00; fix merge 07:00 on Haochen's word | none new |

From Wed 15:00 to Thu 12:00 the order of the HYSYS users on machine A is that of `briefs/AMENDMENTS.md`, amendment 13, 13.3, which replaces amendment 12, 12.4 (an assignment that the advising session made on Haochen's word of about 14:25; he may change any line of it). The users are A-S1, A-S3, A-S2 and R-S1. It replaces the column "HYSYS runs, in order" of the rows above for those hours.

The prompt reading (`KNOWLEDGE_FLOW.md`, section 2, row 7 (b)). The advising session starts one fresh session, opened on a folder outside the repository's checkouts. It reads only the prompt texts and instruction files at the commit, and lists every hint that fits cs4 better than a general case. First reading: before the tag `test-freeze` (by NG3, Fri 20:00). Second reading: before the first run of record (Sat 12:00). Output: `docs/optimization/sprint/PROMPT_READING.md` (new file; owner: the advising session). It needs no HYSYS and no place among machine A's build sessions.

### Machine B (B-S1; from Fri 20:00 R-S1's steps run inside the whole-cs4 runs that B-S1 starts)

"R-S1" in the rows from Fri 20:00 means: R-S1's reaction and recycle steps run inside the whole-cs4 runs. B-S1 starts every one of these runs. R-S1 starts no HYSYS on machine B. From Fri 20:00 R-S1's session stays on machine A, in its worktree folder; it reads the step records of these runs from B-S1's note and from Haochen's copies in `C:\work\from_machine_B` on machine A (amendment 32).

| Half day | Streams at work | HYSYS runs, in order | Part tests |
|---|---|---|---|
| Wed 13:00-24:00 | B-S1 (fresh account): review 3's blockers | from 15:00: probe 20 if it did not run on A; the first contact with the section | P4 |
| Thu 00:00-12:00 | B-S1: the write log, the read-back, `logged_block`, the basis-block loader, `fork_input.json`, the flags | the section: D0 and round 0 | P4, P5 |
| Thu 12:00-24:00 | B-S1 | the section: round 0 (NG1 (a) at 22:00) | P4, P5 |
| Fri 00:00-12:00 | B-S1: `free_rounds.py`, `column_step.py` | the section: the column step, the free rounds (NG2 at 12:00) | P6, P8 |
| Fri 12:00-24:00 | B-S1; R-S1's steps from 20:00 | the section's chain run from `sprint/int-gen-1`; then, before 20:00, the one evaluation on its base folder (below) (NG3 at 20:00); after the NG3 merge, the section's chain run from the merge commit (it is the rehearsal that `FREEZE.md` rule 11 asks for between the merge and the tag, and the section's chain run of record); then the tag on Haochen's word; then whole cs4 | P10, P11, P12, P17 (section) |
| Sat 00:00-12:00 | B-S1, R-S1 | whole cs4: parts 1 to 4 of the long order of `STRUCTURE.md` 6.1 (NG4 at 12:00) | P5, P7, P8 (whole; P8 on its start pair only) |
| Sat 12:00-24:00 | B-S1, R-S1 | whole cs4: parts 5 to 9 of the long order (the Recycles, the sizing again, the column's final pair). From 20:00 fallback A is allowed. | P7, P8, P9 |
| Sun 00:00-12:00 | B-S1, R-S1 | whole cs4: the rest of the long order, accept, export (NG5 at 12:00) | P9, P10, P11 (whole) |
| Sun 12:00-24:00 | B-S1, R-S1 | after the NG5 merge: the whole-cs4 chain run from its commit (about 3 h); then the section's chain run again (`FREEZE.md` rule 9); a repeat from a fix commit, if needed | as above |
| Mon 00:00-08:00 | B-S1, R-S1 | the last start 02:00 | none new |

The one evaluation of NG3. B-S1 runs it on machine B right after the section's chain run, detached in `C:\work\wt_b_runs` at the same `sprint/int-gen-1` commit, with the marker `logs\notes_B\HYSYS_IN_USE_B-S1.md`. The command is A-S1's launcher, `python -m sketch2sim.optim.run_search --base <chain run folder>\base --workbook <the section's workbook> --run-folder C:\work\Sketch2Simulation_FYR_fork\runs\new_sec_e1_<n> --arm engine --seed 1 --solve-budget 1 --deadline-min 20 --agents on --live-llm --marker <marker>`, with no `--variables`: A1 works from `handover.json` (part P13). If A-S1's note gives a newer one-evaluation command, that one holds. On the section `--deadline-min 20` is a safety net (rule 24): the deadline is the larger of 20 minutes and three times the dry run's expected time for the A1 call and the evaluation (amendment 22).

`FREEZE.md` rule 8 names machine B for test 1. Machine B is full with whole cs4 from Fri 20:00. Where test 1's attempt 1 runs is not decided; Haochen decides at the tag (section 7).

Added on 2 Dec, about 18:40 (`briefs/AMENDMENTS.md`, amendment 20, 20.6; Haochen accepted the plan at about 18:14): six candidate tests. A candidate becomes a test only when the custodian of test inputs has completed it and Haochen has confirmed it by Fri 4 Dec 18:00; what is not complete then is dropped. The two frozen tests keep their places and get attempt 1 from the tag. The new tests follow them in the order of the list, as machine time allows, one whole attempt at a time on a machine (B, C, and A after the cs4 run of record).

### Machine C (C-R)

Machine C runs only C-R, and machine C's HYSYS is C-R's alone (amendment 13, 13.2, point 3). R-S1's cells of the rows Wed 14:30 to Fri 24:00 stood in this table before amendment 13; they are now in the table of machine A.

| Half day | Streams at work | HYSYS runs, in order | Part tests |
|---|---|---|---|
| Wed 14:30-24:00 | C-R (fresh account): the 30-minute check of the key (web search, tool calls); the new stages of `run_case.py` on stand-ins. | none planned | none |
| Thu 00:00-12:00 | C-R | C-R: Oracle 3's fork record (after Haochen approves its sheet). | none |
| Thu 12:00-24:00 | C-R | none planned | none |
| Fri 00:00-12:00 | C-R: `web_wrapper.py` | none planned | P18 (offline) |
| Fri 12:00-24:00 | C-R | C-R: Oracle 3 closed-book through the chain, then Oracle 3 open-book (label "open-book run"). | P17, P18 (Oracle 3) |
| Sat 00:00-12:00 | C-R | after the tag: test 2's attempt 1, started by Haochen (`FREEZE.md` rule 8 names machine C for it) | none (a test) |
| Sat 12:00-24:00 | C-R | Oracle 3 through the tagged chain (check at 20:00); whole-cs4 help if NG4 was missed | P17 (Oracle 3) |
| Sun 00:00-12:00 | C-R | further unseen drawings only if time is left; whole-cs4 help | none |
| Sun 12:00-24:00 | C-R | Oracle 3 again from the NG5 merge's commit (`FREEZE.md` rule 9); then as above | P17 (Oracle 3) |
| Mon 00:00-08:00 | C-R | the last start 02:00 | none |

## 4a If a laptop fails at Wed 15:00

Proposed by the advising session. Haochen decides at Wed 15:00 (`setup/MACHINE_SETUP.md`, time box). A failed machine does stand-in work only.

1. Laptop B fails. B-S1 works on machine A from Wed 15:00, in its worktree folder. Machine A's HYSYS order becomes B-S1, then A-S1, then A-S3. A-S1's bench search moves to the nights. Test 1 runs on machine C after test 2 (this changes `FREEZE.md` rule 8 and needs his word).
2. Laptop C fails. C-R works on stand-ins on machine A. R-S1 is already on machine A (amendment 13), so nothing changes for R-S1. Oracle 3 and the open-book runs are cut (section 8). Test 2 runs on machine B after test 1 (`FREEZE.md` rule 8 already allows this).
3. Both fail. B-S1 and R-S1 share machine A's HYSYS. The frozen tests are not attempted. The runs of record keep machine A's nights.

## 5 The integration branch `sprint/int-gen-1`

1. The advising session (or its successor) builds `sprint/int-gen-1` from `sprint/dec7` and every pushed stream head: B-S1, R-S1, B-S2, A-S1, A-S2, A-S3, C-R, P-S1, the custodian, C-CB. Only pushed heads. It builds on machine A, in the detached worktree folder `C:\work\wt_int_gen` (new; made once with `git worktree add --detach`), and pushes the result as `sprint/int-gen-1`. The suites run there with the main checkout's `.venv` Python and `PYTHONPATH` set to that folder. It records each head's commit in `PARTS.md`, section 5.
2. Nobody commits on it. Nobody re-cuts from it. It is never merged into `sprint/dec7`. A merge into `sprint/dec7` happens only on Haochen's word.
3. The advising session writes no code. A conflict in code goes to the two owners, each in its own progress note. They resolve it on their own branches, and the build is repeated.
4. The builds: on Thu 3 Dec, night builds while a marker stands on machine A (the build of Thu 08:00 was one of them, 3fc8dc1), a build at about 16:00, the gate build at about 18:10 with the freeze of amendment 31 (31.4), the build of Thu 20:00 under that freeze (the build read for NG1) and one at about 22:15 after the reading, with no build from 16:10 to 18:10 (amendments 30 and 31); then Fri 12:00 and Fri 18:00 (before NG3), and on a stream's request. A later build merges the newer pushed heads on top. The branch is never rewritten. Each build gets its line in `PARTS.md`, section 5. A-S2's evaluation runs from the build for part tests of its slot (amendment 27, 27.4, item 3 (a)); no separate branch is made for it.
5. "Green" means all three: (a) every head merged with no conflict left; (b) every stand-in test file that each stream's note lists passes on the tree; (c) the full suites `tests\optim` and `tests\paper` run on the tree, and every failure is on the list of known environment failures (the 21 `test_m2_*` failures that A-S1's note gives for a worktree folder; and the 3 tests of `tests/optim/test_m2_run6_evidence.py` that pin the exact source of `hysys/com_facts.py`: decided by Haochen on 2 December, about 14:25; `briefs/AMENDMENTS.md`, amendment 13). P-S1's audit counts the hits on the tree; the count is recorded, and it is not a condition of green.
6. After green: from Fri 20:00 (after P1's fork folder is copied to machine B), machine B runs whole cs4 from the build's commit, detached in `C:\work\wt_b_runs`. A HYSYS run from `sprint/int-gen-1` is a part test, never a run of record. (amendment 54) One exception, by Haochen's word of Thu 3 Dec, about 22:06: on Thu 3 and Fri 4 Dec a development run of whole cs4 on machine B may start from a build that is not green by point 5, when the entry of machine C's suite runner on that build (`SUITES_C.md` on `sprint/c-suites`) shows no new failure and no new error, without a full suite on machine A. The start time of Fri 20:00 is no longer a limit (amendment 52, 52.2, item 1, and 52.4, item 2). From Sat 5 Dec point 5 holds as written, unless Haochen says otherwise.
7. Added on 2 Dec, about 18:40 (`briefs/AMENDMENTS.md`, amendment 20, 20.2.3): the builds for the fold of a drawn reflux return. Every piece pushed by Thu 3 Dec 18:00. Target: the build of Thu 20:00. Done before it: C-R ran Oracle 3 into `runs\c_oracle3_3` from night build 4 (748bc54) on Thu 3 Dec, 05:03 to 05:12, by its own record (amendment 30). Oracle 3's next run waits for the build of Fri 12:00 (amendment 30, 30.7, item 5 (c)). The last build that still helps before the tag: Fri 18:00. A fold that is not in the build of Fri 18:00 does not enter before the tag.

## 6 The runs of record on machine A, from Sat 12:00

1. A run of record is two launches: the chain command (on machine B) and the search command (on machine A), joined by the hash chain (`STRUCTURE.md`, 3.3). Both start from a commit of `sprint/dec7` made by a merge on Haochen's word, with an empty `git status`: the NG3 merge for the section; the NG5 merge (point 2) for whole cs4. `RULES.md`, section 6, names both merges. A chain run from `sprint/int-gen-1` is never a run of record.
2. The NG5 merge. When NG5 holds, the advising session proposes a merge of the heads on which NG5 was read. Haochen gives his word. The advising session runs the full suite on machine A. `FREEZE.md` rule 9 applies: the change is tried on every development case whose command runs a changed file. B-S1 first runs the whole-cs4 chain command from the merge commit on machine B (about 3 h); this is cs4's try. Then B-S1 re-runs the section's chain on machine B, and C-R re-runs Oracle 3 on machine C. Haochen copies the whole-cs4 run folder to machine A; its search takes the next free slot of point 5. Target: merge by Sun 14:00, chain run by Sun 17:00, search in slot R7 at Sun 18:00. If NG5 is late, the NG5 merge follows it; the last useful merge is about Sun 19:00 (slot R8). If the chain run from the merge commit is not accepted, whole cs4 has no run of record and is reported by its part rows.
3. The copy. Haochen copies the whole chain run folder from machine B to machine A by hand, to the same path under `C:\work\Sketch2Simulation_FYR_fork\runs\`. A-S1 then runs `python -m sketch2sim.optim.plain_base check <run folder>/base`. `record_check` checks the copy by its hashes at the end of the search.
4. The search command: `STRUCTURE.md`, 3.2, with `--agents on --live-llm --try-of-record --crash-drill-after K --verify-front`. On cs4 and its separation section the budget is the designed sum of the phases (which workbook rows hold it is decided after D1-2, with Haochen; amendment 22, 22.11, item 1), and the deadline is a safety net of at least three times the measured time (rule 24; amendment 21B, 21B.3); their values are decided after the rehearsal D1-2, with Haochen (21B.3, point 3) (amendment 22). Other cases: budget 150; deadline 4 h. For other cases the budget and the deadline of a run of record are not decided: A-S1 proposes, and the advising session decides before Sat 12:00 (amendment 11, 11.5; `STRUCTURE.md`, section 12, point 15). Then `python -m sketch2sim.optim.record_check <search run folder> --chain-run <chain run folder>`. A-S1 starts each run under the light gate.
5. The slots (each about 5 h: the search, F1, the check). On cs4 and its separation section a run of record keeps its slot until it ends, and the next slot starts after it; so fewer runs of record fit, and no run of record starts after Mon 02:00 (`RULES.md` section 1; Haochen's word of 2 December, about 22:39, point 4; amendment 22; a run still going at Mon 08:00: amendment 22, 22.11, item 4):

| Slot | Start | Case |
|---|---|---|
| R1 | Sat 12:00 | the separation section (fallback B), from the NG3 merge's commit |
| R2 | Sat 17:00 | the section again if R1 failed; else a bench part test or a rest |
| R3 | Sat 22:00 | the section; whole cs4 only from a chain run at the NG5 merge's commit |
| R4 | Sun 03:00 | the same rule |
| R5 | Sun 08:00 | the same rule |
| R6 | Sun 13:00 | whole cs4 only from a chain run at the NG5 merge's commit; else the section |
| R7 | Sun 18:00 | the same rule (the planned slot for whole cs4) |
| R8 | Sun 23:00 | the same rule; the smaller search profile if no full run has passed by Sun 18:00 (amendment 7, item 8) |

The plan expected about 6 slots; 8 fit, so two are a reserve for reruns. No run starts after Mon 02:00. Any later search on an accepted folder counts; the tries reuse one base. A front with the agents off is never a result.

## 7 Haochen's own actions, by time

| When | Action |
|---|---|
| Wed 13:00 | Read the advising session's report (ready at 12:10). Taken on 2 Dec at about 12:20 (`briefs/AMENDMENTS.md`, amendment 11): `USER_SHEET.md` section 2.1 (a temperature or pressure that the problem text sets for a unit may go into the sheet); the feed of cs4's separation section (option (a)); `USER_SHEET.md`, section 4, point 9 (the book's general tables, with the page); `KNOWLEDGE_FLOW.md`, section 4 (only the SHA-256 until attempt 1 of both tests has ended); how many build sessions run at once on machine A's next account (two: A-S1 and B-S2; replaced at about 14:25 by amendment 13: all of machine A's streams run at once); the order of the build's parts for flowsheets with Recycles; the cs4 fork build of part P1 kept; the product purity of the cs4 sheet as the user's requirement. Still his: his look at Oracle 3's source sheet and images (C-R's note, question 1), then his approval; Oracle 3's fork stage waits for it. The line of `FREEZE.md` on a base-case attempt (`--stop-after dry_run`) and where test 1 runs: before the tag (amendment 11, 11.5). |
| Wed 13:10 | Switch machine A to the next account. Start the advising session's successor first, from `START_PROMPTS.md`, section D0, and give it the path of the advising session's state folder in the first message. Copy the key file into `C:\work\wt_a_runs` and into each machine-A folder that a progress note names for it. Make the custodian's clone `C:\work\custodian_clone` (`setup/MACHINE_SETUP.md`, section "Machine A, Wed 13:10"). Restart machine A's sessions from `START_PROMPTS.md`, section D. |
| Wed 13:30-15:00 | Laptops B and C: the HYSYS build, three HYSYS licences at once, the test suite (`setup/MACHINE_SETUP.md`). No stream starts HYSYS on machine A meanwhile. Then the key file into each main checkout. Copy P1's fork folder to machine C, for C-R (`startup/1_CHECKLIST.md`, item 11). No other run folder of R-S1 is copied to machine C (amendment 13). Start B-S1 on machine B; from 14:30 C-R on machine C (`START_PROMPTS.md`, sections B and C). R-S1 stays on machine A (amendment 13). A failed laptop: section 4a. |
| Wed 16:00 | Start the custodian of test inputs (`START_PROMPTS.md`, section F). |
| When a note asks | Copy the key file into `C:\work\wt_b_runs` (machine B) once this folder exists. On machine A also into `C:\work\wt_b-s2_runs` (new on Wed 2 Dec; `briefs/AMENDMENTS.md`, amendment 12, 12.5, item 2) and into `C:\work\wt_r-s1_runs` (on machine A; `briefs/AMENDMENTS.md`, amendment 13). |
| Thu by 20:00 | Confirm the cs4 sheet's values against the pages, in writing (its status goes from "draft" to confirmed). (`STRUCTURE.md`, section 12, point 1, is decided: amendment 18, K7.) A confirmed sheet is in the gate build of Thu 18:10 only if the custodian has pushed it by 18:00 (`briefs/AMENDMENTS.md`, amendment 30, 30.4). |
| Fri by 18:00 | Confirm each answer value of test 1 and test 2, one by one, and enter their rows in `FREEZE.md` before the tag (`FREEZE.md` rules 4 and 17). Copy P1's fork folder, F62-1 (`runs\cs4_r-s1_fork62_20261202T200722Z`), to machine B: it is needed there by Fri 20:00 (amendment 22, 22.8, item 5 (3)) and is checked there against R-S1's committed list of SHA-256 values. |
| Fri, at NG3 (about 20:00) | His word for the NG3 merge. The development cases are rehearsed from the merge commit (`FREEZE.md` rules 8 and 11). Then his word for the tag `test-freeze`. No tag and no merge without it. Decide where test 1's attempt 1 runs (section 4, machine B). Proposed: on machine C after test 2's attempt, which changes `FREEZE.md` rule 8 and the order line of its section "Search profile, order and commands", and so needs his word before the tag. |
| Fri 20:00-22:00 | Copy the test inputs to the machines that run a test, make `C:\work\attempts_clone`, start the two reader sessions (`setup/MACHINE_SETUP.md`, step 9). |
| After the tag | Start attempt 1 of test 1 and of test 2, each with the one command of `FREEZE.md` rule 20, in the order that `FREEZE.md` gives. Copy the key file into `C:\work\wt_b-s1` (machine B) and `C:\work\wt_c-r` (machine C) once B-S1 and C-R have made these folders. |
| Sat before 12:00 | Copy the section's chain run folder from machine B to machine A (section 6). |
| Sat to Mon, after each whole-cs4 run on machine B | Copy the run folder to `C:\work\from_machine_B` on machine A (amendment 22, 22.8, item 5 (4); amendment 32, 32.2). It is checked there against the list of SHA-256 values that B-S1 commits beside its note, and R-S1 reads its step records from it. If you would rather not make these copies, say so: R-S1 then reads the records from B-S1's note only. |
| Sat before 20:00 | Decide `USER_SHEET.md`, section 6, point 7 (sources and places of assisted answers). From 20:00: confirm in writing each assisted answer that the custodian writes. |
| Sun, after NG5 | His word for the NG5 merge of the heads on which NG5 was read into `sprint/dec7` (section 6, point 2; `RULES.md` section 6). Then B-S1 runs the whole-cs4 chain run of record on machine B from the merge commit. Then copy that chain run folder from machine B to machine A. Then his word for the tag `test-freeze-2`. |
| Mon 07:00 | His word for a fix merge, if one waits. |
| Any time | Switch a machine's account when a limit is used up. |

## 8 What is cut first when late (in this order)

1. Further unseen drawings after the two frozen tests.
2. Further open-book runs of Oracle 3 after its first (`RULES.md` rule 23 allows open-book runs only on Oracle 3, one mechanics run on the section, and on a test only after its closed-book attempts and on Haochen's word).
3. P-S1's renderer of `PARTS.md` and any paper table beyond the no-cs4 audit and the table "values by origin".
4. The reviewer agent's live call. Its labelled fallback (no remarks) does not fail a run of record.
5. The free rounds: at NG2, `--free-rounds off` and the fixed menu.
6. Whole cs4 without added answers: from Sat 20:00 fallback A (counted textbook answers where an agent failed, under the source rule of `USER_SHEET.md`).
7. Whole cs4 as the headline: at Sun 12:00 the section run (fallback B) takes its place.
8. The full search profile: the smaller profile in the last slot (section 6).

Never cut: the no-cs4 audit, `record_check`, the five blocking lines of `ACCEPTANCE.md`, the crash drill, live agent calls in a run of record, the freeze of the two tests, the integrity records.

## 9 The gates that are expected to slip

The measured pace is about one day and three HYSYS runs for each new step that talks to HYSYS.

1. NG2 is expected to slip: the reaction step has never run outside D1's cs4 guards, and never on Peng-Robinson.
2. NG5 is expected to slip: recycle closure without hand-fed estimates has never been done in this project.
3. NG4 slips when NG2 slips.
4. NG3 is expected to slip by up to one day: five new HYSYS-facing steps lie on its path (the door, the values agent, the column step, the free rounds, acceptance and export through the chain). Section 2, NG3, says what happens then.
5. The estimates of 2 Dec (nothing measured): an accepted whole-cs4 base by Sun 12:00 without added answers, about 15 %; with textbook answers, about 35 %; the section run as a passing run of record, about 30 %.
