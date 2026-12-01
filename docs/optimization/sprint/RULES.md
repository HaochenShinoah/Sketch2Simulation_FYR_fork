# Sprint rules (read first, every session)

Repository: C:\work\Sketch2Simulation_FYR_fork (FORK), the same path on every machine. Base branch: sprint/dec7. Plan: docs/optimization/sprint/PLAN.md (its last section, "Three machines", and this page hold the corrections made after it was written). Your brief: docs/optimization/sprint/briefs/BRIEF_<stream>_<topic>.md (BRIEF_A-S1_launcher.md, BRIEF_A-S2_screening_capex.md, BRIEF_B-S1_spec_loop.md, BRIEF_B-S2_agents.md, BRIEF_C-R_rehearsal.md), read together with every amendment in briefs/AMENDMENTS.md that names your stream. The format of answer sheets and source sheets: docs/optimization/sprint/ANSWERS_FORMAT.md. The test freeze: docs/optimization/sprint/FREEZE.md. If this page and a brief disagree, this page wins; tell Haochen.

## 1 Target and dates

- Goal: the brief's closed loop on Aspen HYSYS V11. A drawing-built case, four checked LLM agents, a search with all four optimizer phases (Morris, Sobol, COBYQA backbone, trust-region BO, shrunk by settings), and a verified Pareto front over screening CapEx, OpEx and CO2e.
- Wed 2 Dec 18:00: merge 1.
- Thu 3 Dec night: checkpoint 1 (a cs4 front on HYSYS; the crop's base case converged). No merge. If the cs4 front is missed: cut to cs4 only; the tests become base-case attempts. If the cs4 front exists but the crop is late: the tests keep their full run if the crop or Oracle 3 reaches level L2 (section 2.1) by Friday 15:00; otherwise they become base-case attempts. (Decided by Haochen on 1 December.)
- Fri 4 Dec: 15:00 merge 2; 21:00 merge 3, full suite, tag rc1. Overnight: the rehearsals of record of the crop (machine B) and of Oracle 3 (machine C) from rc1.
- Sat 5 Dec: Haochen sets the tag test-freeze by 10:00, at the latest 12:00; test-facing code is frozen by that tag; after it, general fixes only (FREEZE.md rule 9). Attempt 1 of test 1 on machine B and of test 2 on machine C. Night: checkpoint 2 (cs4 with agents; each test at level L2 with its search running, or a stop record plus one general fix checked on a development case).
- Sun 6 Dec 22:00: both tests are closed (FREEZE.md rule 21).
- Mon 7 Dec morning: building ends, tag sprint-freeze. Wed 9 Dec: presentation. Thu 10 Dec: paper.
- Minimum target (set on 1 December): the cs4 run driven by all four agents (A1 to A4), with the crash-recovery demonstration. A cs4 front made with the agents switched off, or with an agent on its fallback, is a step on the way and not an acceptable final result. The two tests are the stretch goal: when time is short, test work is cut first, never the minimum target.

## 2 Cases and the freeze rule

| Case | Role | Source |
|---|---|---|
| cs4 (HDA) | Oracle 1, development | FORK\images\cs4.png; base = runs\m1_cs4\d1\20261130T202437Z-d2037d (run 6, git-ignored, copied to machines B and C by hand) |
| Oracle 2 | Development: dry run of the new-flowsheet path | crop of cs4.png to C-101, V-102/V-103, T-101; checked against a COPY of probe16_cs4_oracle.hsc |
| Oracle 3 | Development: second dry run of the new-flowsheet path, on machine C | docs\optimization\sprint\dev_cases\oracle3 (drawn by a script from its own source sheet; every value chosen by stream C-R; entered in FREEZE.md's development table before its first run) |
| Test 1 | ES22: two compressors, two coolers, a flash drum, one distillation column with a total condenser; no reaction, no recycle | C:\work\test sets\final\Established\ES22 (the files FREEZE.md lists) |
| Test 2 | The conventional column of Matsuda et al. (2010): a feed pump, a feed heater, one distillation column with a total condenser and a reflux drum, a reboiler, two product pumps, two product coolers; no reaction, no recycle | C:\work\test sets (the files FREEZE.md lists) |
| Test 3 | A reactor case | Not attempted unless a clean case is frozen in FREEZE.md. No reactor stream this week; a general reactor path is future work. |

- Test inputs are frozen by SHA-256 in docs/optimization/sprint/FREEZE.md. Check the hashes before every test run; on a mismatch, stop and ask.
- A test case is never tuned on. After the tag test-freeze only general changes are allowed, each tried on a development case first (FREEZE.md rule 9); each test has at most three attempts, each reported as "attempt N" with the level it reached (FREEZE.md rule 10).
- From a test drawing only what FREEZE.md rule 5 allows may be specs. Duties, powers, reflux, boil-up, product flows and stream tables are for comparison after the test is closed (FREEZE.md rules 6 and 21). The printed flow of the one target product may be used only as the production target of the settings workbook; it is never a specification (FREEZE.md rule 6a).

### 2.1 Levels of "runs fine"

Written before the tag test-freeze and never redefined after it. Each test attempt and each rehearsal reports the highest level it reached, with the evidence files.

| Level | Meaning | Evidence in the run folder |
|---|---|---|
| L0 Attempted | The case ran by the complete command with matching hashes and stopped at a named stage, or went further | freeze_check.txt, answer_check.txt, the command line, a stop record if it stopped |
| L1 Built | The fork built the case and D0 completed it with the answer sheet's components and package, as read back from HYSYS | fork\, the D0 record |
| L2 Base case runs | The spec loop accepted a base case within its repair rounds: every stream known, the column converged with 0 degrees of freedom, gate stage 1 ok, purity met, save-reopen-reread equal, every written value with an allowed source; plain_base.check_folder accepts the folder | loop\, base\, gate_record.json |
| L3 Search ran | The search finished its budget or its logged deadline with all four phases, and at least 10 converged rows carry all three objectives | the E1 ledger, the phase records, the agents' records |
| L4 Front and report | F1's re-solves of the front points pass, the F2 tables exist, and A3's text cites only numbers of those tables, or its labelled fallback is used | F1 records, F2 tables, A3's record |
| L5 Compared | After closure the result is set beside the printed comparison values. Reported, not graded. | comparison.md |

"A test case runs fine" means L4. L2 is the named floor, "base case runs".

## 3 Haochen's rules (no exceptions)

1. No pre-fed HYSYS file or calculated data for a test case.
2. Test cases are frozen by hash and never tuned on.
3. cs4 is the oracle (development) case.
4. Nothing of a test case or of the oracle's numbers goes into code, prompts or fixtures.
5. Handbook constants are marked DEFAULT wherever they appear.
6. Never read, print or copy FORK\.env (Haochen copies it himself).
7. tools\hysys_probes\results\probe11_cs4_oracle.hsc and probe16_cs4_oracle.hsc are never opened in place, re-saved or deleted. Work on copies.
8. Probe scripts and run drivers in tools\hysys_probes that have run are frozen.
9. No installs by any session on any machine; no change to .venv or pyproject.toml. Haochen sets up machines B and C once by hand from docs\optimization\sprint\setup\MACHINE_SETUP.md.
10. The fork's pipeline files (sketch2sim outside sketch2sim\optim) are not changed.
11. Python is always FORK\.venv\Scripts\python.exe.
12. HYSYS only under the light gate (section 5).
13. Commit on your own branch and push it. Never merge, rebase, reset or force-push.
14. The LLM model is pinned; every LLM call is logged in the run folder; fallbacks are counted.
15. A build session reads nothing under C:\work\test sets and nothing in the advising session's folders (C:\work\S2S_handover_* and its scratch folders). What a build session may know about a test case is its name and its unit types, as this page and PLAN.md give them. If you come across a value of a test case anywhere, do not use it, and say so in your progress note. Nor does a build session read: the publication or web page that a test is taken from (FREEZE.md cites it; a build session does not open or fetch it); the run folder of a test attempt (runs\new_test_* on machine B, runs\c_test* on machine C); any file of docs\optimization\sprint at an older commit than the head of sprint/dec7 or of a stream's branch (this covers FACTS.md before cdf6f11 and an earlier version of another stream's progress note; git diff of your own brief is allowed); the files of Claude's auto-memory for this repository, into which a build session also writes no fact of a test. Of FREEZE.md a build session reads only the Status, the table "Development cases", the section "Search profile, order and commands" and the rules of the freeze; it does not read the sections of the tests, the tables of answer sheets and source sheets, or the Disclosures.
16. No agent that proposes a specification value, a search variable or a bound receives a drawing image. Printed values reach such an agent only through the reader step: a model call that returns each printed value with its place, its quantity class and its unit, followed by a filter in code. The filter keeps the classes that FREEZE.md rule 5 names and drops every other class (duty, power, reflux, boil-up, any flow that is not a feed's; the flow of the target product is dropped too: FREEZE.md rule 6a allows it only as the workbook's production target). What it drops is logged in dropped_drawing_values.json in the run folder. The fork's record files and its generated script are read by code only: no part of them goes into the prompt of such an agent unless it has passed the same filter. A specification that the fork's build wrote from a dropped class is deactivated or replaced, and logged; the unit is then reset before the loop starts (for a column: its Reset), so that the loop does not start from an estimate solved under a printed result, and the reset is logged.
17. After a test attempt stops, a build session gets only the public stop record (stage, error class, code file and line), which the chain command writes without any number of the case. A fix is written only after a failing stand-in test, or a development-case run, that shows the same error class is committed.
18. Nobody computes the output of a DEFAULT rule (a stage count, a reflux start, a utility choice) for a test case before that test's attempt 1 has run.
19. A constant chosen by hand is a handbook value with its book, table and page. A table of species, if one is needed, is one whole published table, never a selection. Every general feature or DEFAULT that was asked for by someone who had seen a test is listed in docs\optimization\sprint\KNOWLEDGE_FLOW.md before the tag.
20. No test value goes into a document, brief, amendment, prompt, progress note or request. A test is described by its name and its unit types only. Before each push of docs\optimization\sprint the advising session runs the audit on the diff and on every progress note, with a list of forbidden values that is kept outside the repository and hashed in FREEZE.md: the anti-pre-feed audit script under tools\paper once it is pushed, and until then a plain text search for each entry of the list, its result kept in the advising session's log.

## 4 File ownership

One owner per file. A file not listed here is frozen for the sprint (this includes engine\ files other than loop.py and hypervolume.py, hysys\processes.py, m2_*.py, specification*.py, spec_manifest.py, tests\optim\fake_hysys.py, tests\optim\conftest.py, tests\optim\fixtures\, docs\optimization outside sprint\). Need a change in someone else's file? Write it under "Requests" in your progress note; the owner makes it. Need a change in a frozen file? Ask Haochen.

| Stream (machine, branch) | New files it owns | Existing files it alone may edit | Run folders |
|---|---|---|---|
| A-S1 launcher (A, sprint/a-s1-launcher) | sketch2sim\optim\run_search.py, plain_base.py, paper_log.py; tests\optim\test_run_search.py, test_plain_base.py; docs\optimization\sprint\BASE_FOLDER.md (the "plain base folder" format, binding for every stream once pushed) | pareto_run.py, nominal_report.py, pareto_verification.py, pareto_delivery.py, engine\hypervolume.py (additive only, and only when the brief's plan needs it; note it in the progress note) | runs\cs4_base_run6, runs\cs4_inputs, runs\cs4_s1_* |
| A-S2 screening CapEx (A, sprint/a-s2-screening-capex) | sketch2sim\optim\screening_sizing.py, hv_frame.py (the paper's fixed HV frame); tests\optim\test_screening_sizing.py, test_screening_engine.py, test_hv_frame.py; docs\optimization\sprint\A-S2_hand_check.md; tools\hysys_probes\screening_e1_cs4.py (only on Haochen's word; frozen once run) | metrics_engine.py; evaluator.py (additive only: screening-scope admission near lines 1797-1821 and ledger requests from other streams); settings\catalogue.py, settings\capex_inputs.py (screening rows and keys only); tools\optim\build_settings_template.py (screening rows only). Also owned but kept unchanged by the brief: sizing.py, metrics.py, capex_costing.py, opex.py, energy_co2e.py | runs\cs4_screening_* |
| A-S3 self-correction, from Thu (A, sprint/a-s3-correction) | sketch2sim\optim\agents\a4_correction.py; tests\optim\test_a4_correction.py | monitor.py, engine\loop.py, recovery.py | runs\cs4_a4_* |
| B-S1 spec loop (B, sprint/b-s1-spec-loop) | sketch2sim\optim\spec_loop\ (package: __init__, __main__, templates, defaults.csv, proposals, writer, status, values_agent, loop, accept, d0_driver); tools\hysys_probes\hysys_b_s1_probe20.py (frozen once run) and tools\hysys_probes\results\probe20_*.jsonl; tools\sprint\crop_oracle2.py, compare_oracle2.py; tests\optim\fake_spec_flowsheet.py, test_spec_loop_*.py, test_crop_oracle2.py, test_compare_oracle2.py; docs\optimization\sprint\oracle2\* | hysys\com_facts.py (_PROBE and the section range only), hysys\hysys_com_facts.json (add P20 entries, and P21 entries on C-R's request, only), tests\optim\test_hysys_com_facts.py (the refused-probe example and its error text only), docs\optimization\HYSYS_COM_OPTIMIZATION_FACTS.md (new section 31 and the regenerated appendix only). Also owned but kept unchanged by the brief: hysys\session.py, gate.py, completion.py, completion_exec.py, completion_run.py | runs\new_* except runs\new_test_* and runs\new_oracle3_* |
| B-S2 agents A1-A3 (B, sprint/b-s2-agents) | sketch2sim\optim\agents\__init__.py, _harness.py, a1_slots.py, a1_variables.py, a2_strategy.py, a3_tradeoff.py, handbook_heuristics.csv; sketch2sim\optim\case_basis.py (pure functions for the input side of a new case; B-S1 calls it); tests\optim\agents_guard.py, test_agents_*.py, test_case_basis.py | variables.py, constraints.py (only to add a missing check; the brief plans no edit) | none (stand-ins) |
| C-R rehearsal (C, sprint/c-r-rehearsal) | docs\optimization\sprint\dev_cases\oracle3\*; tools\sprint\draw_oracle3.py, run_case.py (the chain command), status.py; tools\hysys_probes\hysys_c_r_probe21a.py and hysys_c_r_probe21b.py (each frozen once run) and tools\hysys_probes\results\probe21*_*.jsonl; tests\optim\test_draw_oracle3.py, test_c_r_probe21.py, test_run_case.py, test_status.py, c_r_helpers.py; docs\optimization\sprint\REHEARSALS.md (the rehearsal log; every stream reads it) | none | runs\c_* except runs\c_test*; if C-R moves to machine B (section 6): runs\new_oracle3_* |
| Test attempts (B and C; launched by Haochen; read by a custody-side session in a clone of its own, C:\work\attempts_clone, which is not a worktree folder of the main checkout, so that it shares no Claude memory with a build session; on the branch sprint/attempt-log-b on machine B and sprint/attempt-log-c on machine C) | docs\optimization\sprint\ATTEMPTS_B.md (machine B's branch only), ATTEMPTS_C.md (machine C's branch only); one row per attempt with fixed columns (date, case, attempt, commit, answer-sheet version, level, names of the evidence files, and on a stop the stage, error class, code file and line of the public stop record); no free text and no value of a case | none | runs\new_test_* on machine B, runs\c_test* on machine C |
| Codex (any, sprint/codex-paper) | tools\paper\ (figure scripts that read run folders; the anti-pre-feed audit script) | none; no optimizer code | none |
| Haochen / advising session | docs\optimization\sprint\RULES.md, FREEZE.md, PLAN.md, FACTS.md, ANSWERS_FORMAT.md, START_PROMPTS.md, KNOWLEDGE_FLOW.md, briefs\ (with AMENDMENTS.md), setup\, evidence\ (after both tests are closed) | (merges) | none |

- Each stream also owns its progress note docs\optimization\sprint\progress\<stream>.md and any extra test helper it creates (tests\optim\<stream>_helpers.py). Extend FakeHysys by subclassing in your own helper, never by editing fake_hysys.py.
- Paper fields the E1 ledger does not hold (seed, arm, commit, settings hash) are written by run_search.py into its own file in the run folder, keyed by eval_id. A ledger change goes through A-S2 as a request.
- Machine A writes only runs\cs4_* and logs\notes_A; machine B only runs\new_* and logs\notes_B; machine C only runs\c_* and logs\notes_C. The folders runs\new_test_* and runs\c_test* are written only by a test attempt. Existing run folders are read-only. One exception: at the weekend machine A may check a general fix on a development case, into runs\cs4_devcheck_*, when machines B and C are both busy.

## 5 The light gate (before any HYSYS start)

- [ ] The piece that starts HYSYS has had one review agent, and its stand-in tests (tests\optim\fake_hysys.py) are green.
- [ ] No file logs\notes_<A|B|C>\HYSYS_IN_USE_*.md on this machine. Only one HYSYS run per machine at a time.
- [ ] Write the marker logs\notes_<A|B|C>\HYSYS_IN_USE_<stream>.md: stream, account, command, start time, deadline.
- [ ] For a test case: hashes match FREEZE.md.
- [ ] SHA-256 of probe11_cs4_oracle.hsc and probe16_cs4_oracle.hsc recorded (Get-FileHash -Algorithm SHA256) in the progress note. Expected on every machine (first computed on machine A, 1 Dec): probe11 e53fc107678c3ff87753acf06b2b65ff5dd0d1a6f9244fba43337fb9245b2b60, probe16 9d5ee289261abe28edbc5327f8cddb3e477fe4bc6bd982b27445c8744636d048. A mismatch: stop and ask.
- [ ] The base case is COPIED into the new run folder; the run opens only the copy.
- [ ] A wall deadline is set in the command (smoke 20 min; full search 4 h; probes 30 min unless the brief says otherwise).
- [ ] HYSYS starts through HysysSession, whose start check (hysys\session.py:417) must pass. If it refuses, stop; never kill a process you did not start. The chain command (tools\sprint\run_case.py) may end an AspenHysys.exe that it started itself: it takes a process census before and after the stage that starts HYSYS, records the process id that is new in its own second census, may end only that process, never any other, and logs it. (Approved by Haochen on 1 December.)
- [ ] Long searches run as plain background processes with the deadline inside.
- [ ] After: own HYSYS process ended; protected hashes equal to before; marker removed; result and run folder written in the progress note; commit and push. If a hash differs, stop all work and tell Haochen.

## 6 Branches

- Your branch is the one named in section 4, cut from sprint/dec7 (for example git switch -c sprint/a-s1-launcher origin/sprint/dec7). Push it with upstream on the first push.
- Commit and push after every step. Add files by path; never git add -A. Never commit .env, runs\, logs\, *.hsc or PDFs.
- Never merge, rebase, reset or force-push. git pull --ff-only on your own branch is allowed (another account may have pushed it).
- To read another stream's work, use git fetch and git show origin/<its branch>:<path>. Do not merge it.
- Merges into sprint/dec7 happen on Haochen's word at three times: Wednesday 18:00, Friday 15:00 and Friday 21:00 (then the tag rc1); on Saturday night only if a fix was made. The advising session runs the full suite on machine A on the merged tree before it pushes. A stream re-cuts its branch as <your branch>-r2, -r3 from the merged sprint/dec7 only when it needs merged code, and at a step boundary; otherwise it stays on its branch.
- Working folder: one stream per folder. On machine A each session works in its own worktree folder. On machine B, B-S1 works in the main checkout and B-S2 in the worktree folder C:\work\wt_b-s2. On machine C, C-R works in the main checkout. The progress note names the folder. A new account continues in that folder; if a worktree folder holds the branch, work there and do not switch to that branch anywhere else.
- If C-R moves to machine B (PLAN.md, "Three machines"), it works in the worktree folder C:\work\wt_C-R and runs other streams' commits detached in a second worktree folder, C:\work\wt_C-R_runs; machine B's main checkout stays B-S1's. Its run folders are runs\new_oracle3_* and its marker is logs\notes_B\HYSYS_IN_USE_C-R.md, both given by their full path under the main checkout. The fork loads .env from the working folder, so Haochen copies .env into C:\work\wt_C-R_runs himself.
- Running another stream's code: C-R on machine C, or a test attempt, runs a pushed commit from the machine's main checkout, detached at that commit (git switch --detach <commit>). Nothing is edited or committed while it is detached. The commit id and the output of git status go into the run's record. Afterwards the checkout returns to its branch. From the tag on, the main checkouts of machines B and C are used for runs only; a build session that writes a fix works in a worktree folder C:\work\wt_<stream>.
- A HYSYS step may start earlier than its planned day once its stand-in tests and its review are done.

## 7 Progress notes and resume

- Note: docs\optimization\sprint\progress\<stream>.md (not logs\notes_*, which is git-ignored). Sections: Working folder and branch; Done (step, commit); Next step; HYSYS runs (folder, hashes before/after, outcome); Decisions received; Requests to other streams (each addressed to one stream by name); Questions for Haochen; Resume prompt.
- Requests travel through git only. At the start of every step: git fetch, then read the requests addressed to your stream in the progress notes of the other branches and in REHEARSALS.md (git show origin/<branch>:<path>, or tools\sprint\status.py once it exists). Answer each in your own note: done with its commit, or refused with the reason.
- Update, commit and push it after every step, so any account can continue.
- Resume prompt (at most six lines; fill in <stream>, <brief> and <branch>; each brief carries its own filled-in copy):

```
You continue sprint work stream <stream> on machine <A|B|C>, in the working folder that progress/<stream>.md names.
Read docs/optimization/sprint/RULES.md, briefs/<brief>.md, briefs/AMENDMENTS.md and progress/<stream>.md in full.
git fetch; stay on <branch> in that folder (never switch to a branch that a worktree folder holds); git pull --ff-only.
Read the requests addressed to <stream> in the other branches' progress notes and in REHEARSALS.md.
Do the next step named in the progress note, editing only files your stream owns.
Commit and push after each step and update the progress note. HYSYS only under the light gate.
```

## 8 The 5-hour limit

- At most two build sessions per account at a time. Machine C runs one build session at a time.
- Each machine keeps a second account signed in. Switch when an account is used up; otherwise at about 08:30 and 14:00 on machine A, 08:45 and 14:15 on machine B, 09:00 and 14:30 on machine C, and before sleep. Before a planned switch: finish or park the step, commit, push, update the note.
- A session can stop at any moment. Keep steps small (about 30-60 min) and never leave work uncommitted longer than that.
- A long HYSYS search runs as its own process and survives the session; the next account reads its run folder.

## 9 Review, tests and logging

- Every step has stand-in tests first; tests never start HYSYS (fake_hysys.guard_real_hysys).
- Own tests green before each push: .venv\Scripts\python.exe -m pytest tests\optim\test_<yours>*.py -q.
- One review agent for every piece that touches HYSYS, before its first HYSYS use. Fix once and move on. After the review a probe or a development run starts without waiting for Haochen; he reads the result. (His word is still needed where a brief or this page asks for it: an answer sheet, a live model call, a merge, a tag, a test attempt. One standing exception, approved by Haochen on 1 December: stream C-R runs the fork's paid model calls for its own development case, Oracle 3, without asking each time.)
- Full suite (.venv\Scripts\python.exe -m pytest tests -q) on machine A on the merged tree before each merge is pushed.
- Logged for the paper from the first search: seed, arm, eval index, wall time, converged flag, failure class, restarts, variable vector, all objectives, commit, settings hash; every agent call (tries, errors, fallback, tokens, latency, model id); every A4 action and outcome.

## 10 Cut: do not build

- Structural flowsheet changes by A4, and "mark region".
- The W9 what-if pass.
- Benchmark side studies (engine harness comparisons, extra test problems).
- One-off host scripts (signed hosts, owner hosts, custody gates) in tools\hysys_probes.
- Also out: C1.1 literature search, G3 manifest edits, lifting D1's cs4 caps, ES46.
- NOT cut: the Sobol phase. All four optimizer phases stay, shrunk by settings (for example morris_r 4, backbone_evals_per_run 15).

## When to stop and ask Haochen

- A protected-file hash or a test-freeze hash differs.
- You need to edit a frozen file or another stream's file and the owner cannot.
- A rule here conflicts with your brief or the code.
- A HYSYS run hangs past its deadline, or the start check refuses twice.
- Anything would put test-case or oracle numbers into code, prompts or fixtures.
