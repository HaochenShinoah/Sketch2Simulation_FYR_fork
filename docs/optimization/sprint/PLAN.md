# Sprint plan to Monday 7 December 2026

Building finished by Monday 7 December, morning. Corrections made after this plan was written are in RULES.md: all four optimizer phases stay (shrunk by settings), and every search logs what the paper needs (seed, arm, baseline at equal budget).

## Target

One general structure is shown working: four LLM agents with code checks around Aspen HYSYS. It takes a case that the fork built from a drawing to a converged, self-consistent base case. It then proposes bounded variables, steers Morris screening and a COBYQA/trust-region BO search, recovers from failures and crashes, and returns a verified three-objective Pareto front (screening CapEx, OpEx, CO2e; energy and purity tracked). It was developed on HDA and run once on tests frozen beforehand, within a stated set of unit types.

## Structure

- Fixed code chain: fork build, then D0, then base case (cs4: existing D1 run 6; new cases: spec loop), then E1/E2, then engine run_search, then F1/F2. One command for each run: optim/run_search.py.
- Shared harness optim/agents/_harness.py: llm.chat with a JSON schema, a check in code, the errors fed back, 3 tries, then a labelled fallback. The model is pinned and every call is logged in the run folder.
- A1 Variables & Constraints: code templates fill each unit's degrees of freedom. The LLM gives values (drawing, user answers, handbook rows marked DEFAULT) and writes variables.json with bounds. Checked by parse_variables, check_bounds and the COM registry.
- A2 Strategy: reads the Morris rows and returns E4Fields (kept variables, log flags, backbone choice). Checked against default_e4's rules; falls back to default_e4.
- A3 Multi-objective: code computes the objectives and the F1-verified front. The LLM writes the trade-offs and picks a point, and may cite only numbers found in the F2 tables.
- A4 Self-correction: G1/G2 and session.restart handle crashes. The LLM picks one action from a menu for a failure cluster or a base case that will not converge (reset, restart, shrink a bound, relax a heuristic limit by 10% or less, stop).
- Dropped and stated as future work: structural flowsheet changes, Sobol, W9, the literature search and G3 manifest edits.

## Cases

- Oracle 1, cs4 HDA (development): run 6 base (runs/m1_cs4/d1/20261130T202437Z-d2037d), 7 plain variables. Every new piece runs here first.
- Oracle 2, development: crop FORK\images\cs4.png to the separation section (C-101, V-102/V-103, T-101). Its base case is checked against probe16_cs4_oracle.hsc. This is the dry run of the new-flowsheet path.
- Test 1, frozen tonight: ES22 C3 splitter (six units, one column, PR, no reaction, no recycle). Specs come only from the feed, the printed T/P and the purity. Reflux, duties and boil-up are for comparison afterwards.
- Test 2, frozen tonight: a published flowsheet outside the set that Haochen picks. No reaction, no recycle, one column, a different mixture or package. Drop ES46: the fork wires recycles with no Recycle block, and its reactor is liquid-phase.
- Optional Test 3, frozen tonight: a once-through conversion-reactor case. Run it only if a conversion reactor passes on a cs4 variant by Saturday noon. Otherwise report it as 'not attempted'.

## What is cut

- CapEx becomes a screening estimate by equipment class: highest port pressure, holdup and Souders-Brown sizing; a unit hotter than 400 C is priced as stainless steel; a size above a cost curve's range is priced as parallel equal units and flagged. Cost: the inputs are class defaults instead of one sourced value per item. The estimate is in the same accuracy class as the strict costing (a study estimate: the textbook gives about +40 % to -25 % on a plant total for estimates of this kind) and is labelled so. The strict cs4 value is empty at every point, so after the search the same sizes are re-priced with cs4's own material rows as a second column. (Corrected on 1 December; see briefs/AMENDMENTS.md.)
- New base cases come from code spec templates plus LLM values plus at most 3 A4 repair rounds, not from D1's strict manifest. Cost: 'converged and self-consistent', not 'correct'.
- Tests are restricted to no recycle and one column, with a reactor only as the optional Test 3. Cost: the paper states this scope of unit types plainly.
- No structural changes by A4. Cost: one bullet of the brief is not met and is named as future work.
- Single seed and small budgets (150 on cs4, 60-80 on tests). Cost: demonstrations with n stated, no significance claims.
- cs4 search on run 6 with 7 variables; the quench and the linked condenser come later. Cost: a smaller space, and the base sits on the 655 C limit, so expect a low feasible share.
- Custody gate and signed one-off hosts are replaced by a light gate plus run folders, hashes and logged LLM calls. Cost: a thinner audit trail, shown openly.

## Day by day

- Tue 1 night: stop Codex with codex\STOP_PROMPT.txt. Commit its tree and push (the branch has no upstream). Freeze the tests with hashes and push. runs/ is gitignored (.gitignore:4), so copy the run 6 folder and probe16 .hsc to machine B by hand and check the hashes. Fresh account on both machines at about 23:30. Night: stand-in work only, no HYSYS.
- Wed 2: switch accounts at about 08:30 and 14:00. A: screening CapEx and run_search on FakeHysys; after lunch, one E1 on HYSYS with the screening scope and the new density reads; evening, a smoke search (budget 5, 20 min). B: 09:00 first-contact check, then the probe (valve, duty, reflux/distillate goals, MW, conversion-reactor members); fork build of the crop, then D0. Fallback: a second smoke run Thursday morning.
- Thu 3: switch accounts at 08:30, 14:00 and bedtime. A: the full cs4 search (150 evaluations, 4 h deadline) runs as a plain process, then F1/F2. A4's router is built. B: spec loop on the crop, 2-3 runs, checked against probe16. A2 and A3 on stand-ins. CHECKPOINT: a cs4 ledger with three objectives on converged rows plus a front, and the crop's base case converged. If missed, cut to cs4 only; tests become base-case attempts.
- Fri 4: A: agent-driven cs4 run. A1 writes the bounds, A2 chooses after Morris, A3 writes the report. A4 runs on wide bounds, and HYSYS is killed once mid-run. B: the whole new-case command on the crop, end to end, with a small search (budget 30). Conversion reactor on a cs4 variant only if Test 3 is frozen. 22:00: test-facing code is frozen; after that, general fixes only.
- Sat 5: switch accounts at 08:30 and 14:00, and again before sleep. B: ES22 attempt 1 from the drawing, the workbook and the user's answers: fork build, D0, spec loop, A1, Morris, A2. Search overnight (budget about 80) as a plain process. A: cs4 experiments, single seed (A1 against hand bounds, A2 against default_e4). CHECKPOINT: cs4 agent front with transcripts, and ES22 converged with its search running. Otherwise a stop record and one logged general fix as attempt 2.
- Sun 6: B: ES22 F1/F2 and A3, compared with the printed reflux and duties only now. Afternoon: Test 2 attempt 1 (base case, then search, budget about 60). A: Test 3 if it is ready, otherwise a repeat of the crash demo. Evening: full suite, one review agent across the diff, commit on his word. Fallback: report Test 2 as a stop at its stage; never tune on it.
- Mon 7 morning: tag sprint-freeze. Write the results index (run folder, ledger, front, transcripts, questions and answers per case) and a one-page experiment guide. Haochen reruns one command on each machine himself. Fallback: ship the last tagged runs and label every unfinished item 'attempted, outcome X'.

## Work streams

- A-S1 Launcher (machine A, cs4): new optim/run_search.py (plain D1-folder admission, Evaluator, guarded_search, pareto_run), runs/cs4_* and the cs4 search workbook. First task: end to end on FakeHysys. It defines the 'plain base folder' that the spec loop must also write.
- A-S2 Screening CapEx (machine A): screening_sizing.py, a class-based cost table from the D0 record, the 'screening' scope in metrics_engine (sole owner), class rows in build_settings_template, a utility rule by temperature. First task: a hand check against Turton on two cs4 units.
- B-S1 Spec loop (machine B, new cases): the probe, then spec_loop.py on HysysSession (IsKnown, CfsConverged, DOF reads), templates per unit type, output in the plain base-folder format; owns runs/new_*. First task: crop cs4.png and write the probe.
- B-S2 Agents A1-A3 (machine B): agents/_harness.py, a1_variables.py with a handbook CSV, a2_strategy.py, a3_tradeoff.py. First task: the harness with a fake model, 3 tries, a fallback and a log.
- A-S3 from Thursday (machine A): a4_correction.py, failure clustering in monitor.py and the phase hook in loop.py (sole owner of both), spec_edits.jsonl.
- Codex (two limits): stop cleanly tonight, then only tools/paper/: figure scripts that read run folders, plus the anti-pre-feed audit script, run Thursday and Sunday. No optimizer code.

## Light rules

- Each machine writes only its own folders (A: runs/cs4_*, logs/notes_A; B: runs/new_*, logs/notes_B). Code files have one owner. Pull before each session; push its own branch after each step.
- At most 2 build sessions per account at a time. After each step a session writes a progress note with a ready resume prompt, so a new account can continue.
- Sessions may start HYSYS under the light gate: start check, a copy of the base, deadline, protected-file hashes before and after, a marker note. Long searches run as plain processes.
- One review agent per piece that touches HYSYS; stand-in tests for everything; fix once and move on.
- Tests stay frozen by hash; the freeze is checked before each run. After a run only general changes are allowed, each tried on an oracle first, and a rerun is reported as attempt N.
- No test-set or oracle values in code, prompts or fixtures. Handbook constants are marked DEFAULT. The audit script must pass before the freeze.
- The LLM model is pinned, every call is logged, and fallbacks are counted in the report.

