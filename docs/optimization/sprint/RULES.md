# Sprint rules (read first, every session)

Repository: C:\work\Sketch2Simulation_FYR_fork (FORK). Base branch: sprint/dec7. Plan: docs/optimization/sprint/PLAN.md (the corrections made after it was written are in this page). Your brief: docs/optimization/sprint/briefs/BRIEF_<stream>_<topic>.md (BRIEF_A-S1_launcher.md, BRIEF_A-S2_screening_capex.md, BRIEF_B-S1_spec_loop.md, BRIEF_B-S2_agents.md). The test freeze: docs/optimization/sprint/FREEZE.md. If this page and a brief disagree, this page wins; tell Haochen.

## 1 Target and dates

- Goal: the brief's closed loop on Aspen HYSYS V11. A drawing-built case, four checked LLM agents, a search with all four optimizer phases (Morris, Sobol, COBYQA backbone, trust-region BO, shrunk by settings), and a verified Pareto front over screening CapEx, OpEx and CO2e.
- Thu 3 Dec night: checkpoint 1 (a cs4 front on HYSYS; the crop's base case converged).
- Fri 4 Dec 22:00: test-facing code frozen; after that, general fixes only. Sat 5 Dec night: checkpoint 2 (cs4 with agents; ES22 converged and searching).
- Mon 7 Dec morning: building ends, tag sprint-freeze. Wed 9 Dec: presentation. Thu 10 Dec: paper.
- Floor if late: cs4 front with agents on fallback, and honest stop records for the tests.

## 2 Cases and the freeze rule

| Case | Role | Source |
|---|---|---|
| cs4 (HDA) | Oracle 1, development | FORK\images\cs4.png; base = runs\m1_cs4\d1\20261130T202437Z-d2037d (run 6, git-ignored, copied to machine B by hand) |
| Oracle 2 | Development: dry run of the new-flowsheet path | crop of cs4.png to C-101, V-102/V-103, T-101; checked against a COPY of probe16_cs4_oracle.hsc |
| Test 1 | ES22 C3 splitter | C:\work\test sets\final\Established\ES22 (ES22.png, setting_ES22.xlsx) |
| Test 2 | To be named by Haochen | no reaction, no recycle, one column; outside his test set |
| Test 3 (optional) | Once-through conversion reactor | only if frozen tonight and a reactor passes on a cs4 variant by Sat noon; else "not attempted" |

- Test inputs are frozen by SHA-256 in docs/optimization/sprint/FREEZE.md. Check the hashes before every test run; on a mismatch, stop and ask.
- A test case is never tuned on. After a test run only general changes are allowed, each tried on an oracle first; a rerun is reported as "attempt N".
- From a test drawing only feed, printed T/P and product purity may be specs. Duties, reflux, boil-up and stream tables are for comparison afterwards.

## 3 Haochen's rules (no exceptions)

1. No pre-fed HYSYS file or calculated data for a test case.
2. Test cases are frozen by hash and never tuned on.
3. cs4 is the oracle (development) case.
4. Nothing of a test case or of the oracle's numbers goes into code, prompts or fixtures.
5. Handbook constants are marked DEFAULT wherever they appear.
6. Never read, print or copy FORK\.env (Haochen copies it himself).
7. tools\hysys_probes\results\probe11_cs4_oracle.hsc and probe16_cs4_oracle.hsc are never opened in place, re-saved or deleted. Work on copies.
8. Probe scripts and run drivers in tools\hysys_probes that have run are frozen.
9. No installs; no change to .venv or pyproject.toml.
10. The fork's pipeline files (sketch2sim outside sketch2sim\optim) are not changed.
11. Python is always FORK\.venv\Scripts\python.exe.
12. HYSYS only under the light gate (section 5).
13. Commit on your own branch and push it. Never merge, rebase, reset or force-push.
14. The LLM model is pinned; every LLM call is logged in the run folder; fallbacks are counted.
15. A build session reads nothing under C:\work\test sets and nothing in the advising session's folders (C:\work\S2S_handover_* and its scratch folders). What a build session may know about a test case is its name and its unit types, as this page and PLAN.md give them. If you come across a value of a test case anywhere, do not use it, and say so in your progress note.

## 4 File ownership

One owner per file. A file not listed here is frozen for the sprint (this includes engine\ files other than loop.py and hypervolume.py, hysys\processes.py, m2_*.py, specification*.py, spec_manifest.py, tests\optim\fake_hysys.py, tests\optim\conftest.py, tests\optim\fixtures\, docs\optimization outside sprint\). Need a change in someone else's file? Write it under "Requests" in your progress note; the owner makes it. Need a change in a frozen file? Ask Haochen.

| Stream (machine, branch) | New files it owns | Existing files it alone may edit | Run folders |
|---|---|---|---|
| A-S1 launcher (A, sprint/a-s1-launcher) | sketch2sim\optim\run_search.py, plain_base.py, paper_log.py; tests\optim\test_run_search.py, test_plain_base.py; docs\optimization\sprint\BASE_FOLDER.md (the "plain base folder" format, binding for every stream once pushed) | pareto_run.py, nominal_report.py, pareto_verification.py, pareto_delivery.py, engine\hypervolume.py (additive only, and only when the brief's plan needs it; note it in the progress note) | runs\cs4_base_run6, runs\cs4_inputs, runs\cs4_s1_* |
| A-S2 screening CapEx (A, sprint/a-s2-screening-capex) | sketch2sim\optim\screening_sizing.py, hv_frame.py (the paper's fixed HV frame); tests\optim\test_screening_sizing.py, test_screening_engine.py, test_hv_frame.py; docs\optimization\sprint\A-S2_hand_check.md; tools\hysys_probes\screening_e1_cs4.py (only on Haochen's word; frozen once run) | metrics_engine.py; evaluator.py (additive only: screening-scope admission near lines 1797-1821 and ledger requests from other streams); settings\catalogue.py, settings\capex_inputs.py (screening rows and keys only); tools\optim\build_settings_template.py (screening rows only). Also owned but kept unchanged by the brief: sizing.py, metrics.py, capex_costing.py, opex.py, energy_co2e.py | runs\cs4_screening_* |
| A-S3 self-correction, from Thu (A, sprint/a-s3-correction) | sketch2sim\optim\agents\a4_correction.py; tests\optim\test_a4_correction.py | monitor.py, engine\loop.py, recovery.py | runs\cs4_a4_* |
| B-S1 spec loop (B, sprint/b-s1-spec-loop) | sketch2sim\optim\spec_loop\ (package: __init__, __main__, templates, defaults.csv, components, proposals, writer, status, values_agent, loop, accept, d0_driver); tools\hysys_probes\hysys_b_s1_probe20.py (frozen once run) and tools\hysys_probes\results\probe20_*.jsonl; tools\sprint\crop_oracle2.py, compare_oracle2.py; tests\optim\fake_spec_flowsheet.py, test_spec_loop_*.py, test_crop_oracle2.py, test_compare_oracle2.py; docs\optimization\sprint\oracle2\* | hysys\com_facts.py (_PROBE and the section range only), hysys\hysys_com_facts.json (add P20 entries only), tests\optim\test_hysys_com_facts.py (the refused-probe example and its error text only), docs\optimization\HYSYS_COM_OPTIMIZATION_FACTS.md (new section 31 and the regenerated appendix only). Also owned but kept unchanged by the brief: hysys\session.py, gate.py, completion.py, completion_exec.py, completion_run.py | runs\new_* |
| B-S2 agents A1-A3 (B, sprint/b-s2-agents) | sketch2sim\optim\agents\__init__.py, _harness.py, a1_slots.py, a1_variables.py, a2_strategy.py, a3_tradeoff.py, handbook_heuristics.csv; tests\optim\agents_guard.py, test_agents_*.py | variables.py, constraints.py (only to add a missing check; the brief plans no edit) | none (stand-ins) |
| Codex (any, sprint/codex-paper) | tools\paper\ (figure scripts that read run folders; the anti-pre-feed audit script) | none; no optimizer code | none |
| Haochen / advising session | docs\optimization\sprint\RULES.md, FREEZE.md (sessions only add log rows), briefs\ | (merges) | none |

- Each stream also owns its progress note docs\optimization\sprint\progress\<stream>.md and any extra test helper it creates (tests\optim\<stream>_helpers.py). Extend FakeHysys by subclassing in your own helper, never by editing fake_hysys.py.
- Paper fields the E1 ledger does not hold (seed, arm, commit, settings hash) are written by run_search.py into its own file in the run folder, keyed by eval_id. A ledger change goes through A-S2 as a request.
- Machine A writes only runs\cs4_* and logs\notes_A; machine B only runs\new_* and logs\notes_B. Existing run folders are read-only.

## 5 The light gate (before any HYSYS start)

- [ ] The piece that starts HYSYS has had one review agent, and its stand-in tests (tests\optim\fake_hysys.py) are green.
- [ ] No file logs\notes_<A|B>\HYSYS_IN_USE_*.md on this machine. Only one HYSYS run per machine at a time.
- [ ] Write the marker logs\notes_<A|B>\HYSYS_IN_USE_<stream>.md: stream, account, command, start time, deadline.
- [ ] For a test case: hashes match FREEZE.md.
- [ ] SHA-256 of probe11_cs4_oracle.hsc and probe16_cs4_oracle.hsc recorded (Get-FileHash -Algorithm SHA256) in the progress note. Expected (machine A, 1 Dec): probe11 e53fc107678c3ff87753acf06b2b65ff5dd0d1a6f9244fba43337fb9245b2b60, probe16 9d5ee289261abe28edbc5327f8cddb3e477fe4bc6bd982b27445c8744636d048. A mismatch: stop and ask.
- [ ] The base case is COPIED into the new run folder; the run opens only the copy.
- [ ] A wall deadline is set in the command (smoke 20 min; full search 4 h; probes 30 min unless the brief says otherwise).
- [ ] HYSYS starts through HysysSession, whose start check (hysys\session.py:417) must pass. If it refuses, stop; never kill a process you did not start.
- [ ] Long searches run as plain background processes with the deadline inside.
- [ ] After: own HYSYS process ended; protected hashes equal to before; marker removed; result and run folder written in the progress note; commit and push. If a hash differs, stop all work and tell Haochen.

## 6 Branches

- Your branch is the one named in section 4, cut from sprint/dec7 (for example git switch -c sprint/a-s1-launcher origin/sprint/dec7). Push it with upstream on the first push.
- Commit and push after every step. Add files by path; never git add -A. Never commit .env, runs\, logs\, *.hsc or PDFs.
- Never merge, rebase, reset or force-push. git pull --ff-only on your own branch is allowed (another account may have pushed it).
- To read another stream's work, use git fetch and git show origin/<its branch>:<path>. Do not merge it.
- Merges into sprint/dec7 happen only at the Thursday-night and Saturday-night checkpoints, on Haochen's word. After a checkpoint, continue on <your branch>-r2 cut from the merged sprint/dec7.

## 7 Progress notes and resume

- Note: docs\optimization\sprint\progress\<stream>.md (not logs\notes_*, which is git-ignored). Sections: Done (step, commit); Next step; HYSYS runs (folder, hashes before/after, outcome); Requests to other streams; Questions for Haochen; Resume prompt.
- Update, commit and push it after every step, so any account can continue.
- Resume prompt (at most six lines; fill in <stream>, <brief> and <branch>; each brief carries its own filled-in copy):

```
You continue sprint work stream <stream> in C:\work\Sketch2Simulation_FYR_fork.
Read docs/optimization/sprint/RULES.md, briefs/<brief>.md and progress/<stream>.md in full.
git fetch; git switch <branch>; git pull --ff-only.
Do the next step named in the progress note, editing only files your stream owns.
Commit and push after each step and update the progress note. HYSYS only under the light gate.
```

## 8 The 5-hour limit

- At most two build sessions per account at a time.
- Account switches at about 08:30, 14:00 and before sleep. Before a switch: finish or park the step, commit, push, update the note.
- A session can stop at any moment. Keep steps small (about 30-60 min) and never leave work uncommitted longer than that.
- A long HYSYS search runs as its own process and survives the session; the next account reads its run folder.

## 9 Review, tests and logging

- Every step has stand-in tests first; tests never start HYSYS (fake_hysys.guard_real_hysys).
- Own tests green before each push: .venv\Scripts\python.exe -m pytest tests\optim\test_<yours>*.py -q.
- One review agent for every piece that touches HYSYS, before its first HYSYS use. Fix once and move on.
- Full suite (.venv\Scripts\python.exe -m pytest tests -q) before each checkpoint merge.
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
