# Sprint plan to Monday 7 December 2026

## Read first: the plan since 2 December 2026, about 03:40

1. Since 2 December, about 03:40, the plan is: `STRUCTURE.md` (the one general chain, its hand-over files, its agents, the bench list), `ACCEPTANCE.md` (the two lists), `PARTS.md` (the parts, their cs4 tests and their status), `TIMELINE.md` (the stages N0 to N6 and the gates NG1 to NG5), and amendment 10 in `briefs/AMENDMENTS.md`. `USER_SHEET.md` and `KNOWLEDGE_FLOW.md` go with them. `RULES.md` wins over all of them.
2. In short: one structure is presented, the general chain from the drawing. cs4 is the test bench of every part and the first case through the whole chain. The minimum target, fallbacks A and B and the gates are in `RULES.md`, section 1, and amendment 10.
3. The text below this banner is the plan of 1 December. It is kept as a record, unchanged but for the two lines that item 4 names. Where it differs from the documents of item 1, those documents hold.
4. Withdrawn from the text below: the two routes to a base case (D1's run 6 for cs4, the spec loop for new drawings); the minimum target on run 6 and its gates G1 to G8; the machine roles; merges 1 to 3 and the tag `rc1`; the day-by-day rows; the reserve rule; the list "What is cut first when late". One change was made to the record itself, on 2 December: the two lines on test 1 and test 2 in the list "Cases" lost their unit lists (`FREEZE.md`, Disclosures; git history keeps the old lines). What a build session may know of a test is what `RULES.md`, section 2, gives (rule 15).
5. Still holds from the text below:
   - "Structure": the shared harness and the agents A2, A3 and A4 (A1 now works from the base folder's hand-over note; the chain is `STRUCTURE.md`).
   - "What is cut": the screening CapEx and its approved cost rules; no structural changes by A4; a single seed and small budgets; the light gate in place of the custody gate.
   - "Light rules", as `RULES.md` now words them.
   - "Development cases": the rules for a development case and the row of Oracle 3.
   - "Protocol of the two tests", items 1 to 5 and 7 to 13; item 6 (the tags) is now `FREEZE.md` rule 11.
   - "Levels of runs fine", as `RULES.md`, section 2.1, now words levels L1, L2 and L4. Where the record below says a verified front or a Pareto front, it means the epsilon-front of `RULES.md`, section 2.1 (amendment 157).
   - "Stated limits (for the paper)".

## The plan of 1 December (record)

Building finished by Monday 7 December, morning. Corrections made after this plan was written are in RULES.md and in the last section of this page, "Three machines": all four optimizer phases stay (shrunk by settings), every search logs what the paper needs (seed, arm, baseline at equal budget), and a third machine rehearses the new-flowsheet path and runs the second test. The minimum target of the sprint, set by Haochen on 1 December, is the cs4 run driven by all four agents, with the crash-recovery demonstration; its gates and its order of priority are in the section "Minimum target: gates and order".

## Target

One general structure is shown working: four LLM agents with code checks around Aspen HYSYS. It takes a case that the fork built from a drawing to a converged, self-consistent base case. It then proposes bounded variables, steers Morris screening and a COBYQA/trust-region BO search, recovers from failures and crashes, and returns a verified three-objective Pareto front (screening CapEx, OpEx, CO2e; energy and purity tracked). It was developed on HDA and run once on tests frozen beforehand, within a stated set of unit types.

## Structure

- Fixed code chain: fork build, then D0, then base case (cs4: existing D1 run 6; new cases: spec loop), then E1/E2, then engine run_search, then F1/F2. One command for each search: optim/run_search.py. A new case runs from its drawing by one launch of tools/sprint/run_case.py (FREEZE.md rule 20).
- Shared harness optim/agents/_harness.py: llm.chat with a JSON schema, a check in code, the errors fed back, 3 tries, then a labelled fallback. The model is pinned and every call is logged in the run folder. The pin is the model that the fork's configuration already uses; its id and settings are fixed at the first live call and written into every run folder.
- A1 Variables & Constraints: code templates fill each unit's degrees of freedom. The LLM gives values (drawing, user answers, handbook rows marked DEFAULT) and writes variables.json with bounds. Checked by parse_variables, check_bounds and the COM registry. On cs4 the candidate handles and the constraints come from the skeleton file without bounds; the model decides which are searched, and every bound (decided on 1 December; the paper says so).
- A2 Strategy: reads the Morris rows and returns E4Fields (kept variables, log flags, backbone choice). Checked against default_e4's rules; falls back to default_e4.
- A3 Multi-objective: code computes the objectives and the F1-verified front. The LLM writes the trade-offs and picks a point, and may cite only numbers found in the F2 tables.
- A4 Self-correction: G1/G2 and session.restart handle crashes. The LLM picks one action from a menu for a failure cluster or a base case that will not converge (reset, restart, shrink a bound, relax a heuristic limit by 10% or less, stop). Built in tiers (amendment 6): first the crash trigger with continue, reset, restart and stop; then the bound shrink; last the limit relax, on the stand-in only.
- Dropped and stated as future work: structural flowsheet changes, W9, the literature search and G3 manifest edits. (The Sobol phase stays: RULES.md section 10.)

## Cases

- Oracle 1, cs4 HDA (development): run 6 base (runs/m1_cs4/d1/20261130T202437Z-d2037d), 7 plain variables. Every new piece runs here first.
- Oracle 2, development: crop FORK\images\cs4.png to the separation section (C-101, V-102/V-103, T-101). Its base case is checked against probe16_cs4_oracle.hsc. This is the dry run of the new-flowsheet path.
- Oracle 3, development (added 1 December): a small train around one column with a total condenser, on another mixture and package than cs4. Designed and drawn by stream C-R on machine C. The second dry run of the new-flowsheet path.
- Test 1, frozen: ES22 (on 2 December the unit list that stood here was taken out; FREEZE.md, Disclosures). Specifications come only from what FREEZE.md rule 5 allows. Reflux, duties and boil-up are for comparison after the test is closed.
- Test 2, frozen (on 2 December the unit list that stood here was taken out; FREEZE.md, Disclosures), from outside the test set. ES46 is dropped: the fork wires recycles with no Recycle block, and its reactor is liquid-phase.
- Test 3, a reactor case: not attempted unless a clean case is frozen in FREEZE.md. There is no reactor stream this week; a general reactor path is future work.

## What is cut

- CapEx becomes a screening estimate by equipment class: highest port pressure, holdup and Souders-Brown sizing; a unit hotter than 400 C is priced as stainless steel; a size above a cost curve's range is priced as parallel equal units and flagged. Cost: the inputs are class defaults instead of one sourced value per item. The estimate is in the same accuracy class as the strict costing (a study estimate: the textbook gives about +40 % to -25 % on a plant total for estimates of this kind) and is labelled so. The strict cs4 value is empty at every point, so after the search the same sizes are re-priced with cs4's own material rows as a second column. (Corrected on 1 December; see briefs/AMENDMENTS.md.)
- New base cases come from code spec templates plus LLM values plus at most 3 A4 repair rounds, not from D1's strict manifest. Cost: 'converged and self-consistent', not 'correct'.
- Tests are restricted to no reaction, no recycle and one column; a general reactor path is future work. Cost: the paper states this scope of unit types plainly.
- No structural changes by A4. Cost: one bullet of the brief is not met and is named as future work.
- Single seed and small budgets (150 on cs4, 80 on new cases). Cost: demonstrations with n stated, no significance claims.
- cs4 search on run 6 with 7 variables; the quench and the linked condenser come later. Cost: a smaller space, and the base sits on the 655 C limit, so expect a low feasible share.
- Custody gate and signed one-off hosts are replaced by a light gate plus run folders, hashes and logged LLM calls. Cost: a thinner audit trail, shown openly.

## Day by day

- The day-by-day rows are in the section "Three machines" at the end of this page. They replace the rows written for two machines on 1 December, which stay in the git history.

## Work streams

- A-S1 Launcher (machine A, cs4): new optim/run_search.py (plain D1-folder admission, Evaluator, guarded_search, pareto_run), runs/cs4_* and the cs4 search workbook. First task: end to end on FakeHysys. It defines the 'plain base folder' that the spec loop must also write.
- A-S2 Screening CapEx (machine A): screening_sizing.py, a class-based cost table from the D0 record, the 'screening' scope in metrics_engine (sole owner), class rows in build_settings_template, a utility rule by temperature. First task: a hand check against Turton on two cs4 units.
- B-S1 Spec loop (machine B, new cases): the probe, then spec_loop.py on HysysSession (IsKnown, CfsConverged, DOF reads), templates per unit type, output in the plain base-folder format; owns runs/new_* (not runs/new_test_*, the folders of the test attempts). First task: crop cs4.png and write the probe.
- B-S2 Agents A1-A3 (machine B): agents/_harness.py, a1_variables.py with a handbook CSV, a2_strategy.py, a3_tradeoff.py. First task: the harness with a fake model, 3 tries, a fallback and a log.
- A-S3 (machine A), from Wednesday 2 December, as soon as A-S2 has run its one cs4 evaluation on HYSYS (target 14:00) and has parked, and A-S3's brief is pushed. It takes A-S2's place as the second build session of machine A's account; it is not a third session. Work: the e4_chooser hook in loop.py first, pushed alone; then a4_correction.py, the observer and the crash drill in monitor.py (sole owner of monitor.py and loop.py); the crash path in evaluator.py, additive only, once the file has passed from A-S2; spec_edits.jsonl with the bound shrink. Brief: briefs/BRIEF_A-S3_self_correction.md.
- Codex (two limits): stop cleanly on 1 December, then only tools/paper/: figure scripts that read run folders, plus the anti-pre-feed audit script, run Thursday and Sunday. No optimizer code.
- C-R (machine C), the test attempts and the custodian: see "Three machines" at the end of this page, and briefs/BRIEF_C-R_rehearsal.md. The changes to A-S1, A-S2, B-S1 and B-S2 are amendments 3 and 4 in briefs/AMENDMENTS.md. Amendment 6 holds the changes for the minimum target and the short stream C-CB (machine C, Wednesday morning: case_basis.py).

## Light rules

- Each machine writes only its own folders (A: runs/cs4_*, logs/notes_A; B: runs/new_*, logs/notes_B; C: runs/c_*, logs/notes_C; runs/new_test_* and runs/c_test* only by a test attempt). Code files have one owner. Pull before each session; push its own branch after each step.
- At most 2 build sessions per account at a time. After each step a session writes a progress note with a ready resume prompt, so a new account can continue.
- Sessions may start HYSYS under the light gate: start check, a copy of the base, deadline, protected-file hashes before and after, a marker note. Long searches run as plain processes.
- One review agent per piece that touches HYSYS; stand-in tests for everything; fix once and move on.
- Tests stay frozen by hash; the freeze is checked before each run. After the tag only general changes are allowed, each tried on a development case first; at most three attempts per test, each reported as attempt N with the level it reached.
- No test-set or oracle values in code, prompts or fixtures. Handbook constants are marked DEFAULT. The audit script must pass before the freeze.
- The LLM model is pinned, every call is logged, and fallbacks are counted in the report.

## Three machines (added 1 December, evening)

A third laptop, machine C, joins the sprint. Monday 7 December does not move. Machine C is used so that both test cases get a fair, early and logged run. It is not used to finish earlier. The third machine does not change machine A's work on cs4; the minimum target sets its order (the section "Minimum target: gates and order").

This section replaces the day-by-day rows and the "Work streams" list above where they differ. The rules that go with it are in RULES.md and FREEZE.md.

### Role of each machine

| Machine | Role | Streams |
|---|---|---|
| A | cs4 only: the launcher, the screening CapEx, the agent-driven run with the crash demo (the minimum target, which comes first on this machine), the paper searches in the HYSYS slots that no agent-driven try needs. At the weekend it may also check a general fix on a development case when B and C are both busy and no agent-driven try waits for the slot. It never runs a test case. | A-S1; A-S2 until it has run its one cs4 evaluation on HYSYS on Wednesday (target 14:00), after that only if merge 1 shows a fault in its files; A-S3 once A-S2 has parked and A-S3's brief is pushed, in A-S2's place as the second build session of machine A's account (never a third session: it pauses while A-S2 is resumed) |
| B | Builds the path from a new drawing to a base case and proves it on the cs4 crop (Oracle 2). From the tag: the attempts of test 1. | B-S1 (main checkout), B-S2 (its own worktree folder); the two share machine B's account |
| C | Rehearsal machine and second test machine. C-R owns only new files that the pipeline does not import. It runs other streams' pushed commands on a second development case (Oracle 3) and sends each failure to the file's owner. From the tag: the attempts of test 2. On Wednesday morning the short stream C-CB writes `case_basis.py` here, on stand-ins. Machine C's account is the reserve of the minimum target (the section "Minimum target: gates and order"). | C-R; C-CB (Wednesday 09:00 to 13:00 only) |
| none (a chat session) | Custody of test inputs: source sheets, workbooks, answer sheets, reading test attempts, the evidence folders. It writes no code, brief or prompt. | Custodian |

Why C-R owns no pipeline code: the four build streams keep their files, so no new interface and no new code branch sits on the critical chain. What limits the chain is first contact with HYSYS, reviews and merges, not typing speed. The one pipeline file written on machine C is `case_basis.py`: pure functions with no HYSYS, taken from B-S2 so that B-S2 works on the agents first (amendment 6).

### New and changed streams

**C-R, rehearsal runner (new; machine C; branch `sprint/c-r-rehearsal`).** Brief: `briefs/BRIEF_C-R_rehearsal.md`. It designs and draws Oracle 3, writes two probes (21a, 21b), writes the chain command `tools\sprint\run_case.py` and the status page `tools\sprint\status.py`, runs the new-case command on Oracle 3 at other streams' pushed commits, and keeps the rehearsal log `REHEARSALS.md`. It edits no file of another stream. Starts Wednesday 09:00.

**Test attempts (new; not a build stream).** A test attempt is one launch of `run_case.py --kind test` with the literal command that FREEZE.md holds. Haochen launches it. A custody-side reader session reads the output and writes the level and the public stop record into `ATTEMPTS_<machine>.md` on its machine's own branch (`sprint/attempt-log-b` or `sprint/attempt-log-c`), so that the two machines never push the same branch. The reader works in a clone of its own (`C:\work\attempts_clone`), not in a worktree folder of the main checkout, so that it shares no Claude memory with a build session. The file has fixed columns and no free text. Nobody edits code or inputs during an attempt.

**Custodian (new; no repository work).** It handles every test input from Wednesday on. The advising session, which writes rules and briefs, touches no test input after 1 December.

**B-S1, spec loop (brief amended before its start; amendment 4 in `briefs/AMENDMENTS.md`).**

- The answer sheet follows `ANSWERS_FORMAT.md` (one generic format for every case).
- `spec_loop\components.py` is not written. Molecular weights and normal boiling points are read from HYSYS at run time where a probe has verified the read; otherwise they come from `case_basis` (stream C-CB).
- Step order: `d0_driver.py` and the stages `fork` and `d0` of the command come before the loop steps, because D0 on the crop does not wait for the loop.
- Templates: a total condenser is written when the fork's record shows no overhead vapour product; a pump slot for the outlet pressure; the column's start values come from `case_basis` (distillate rate from the feed and the purity, reflux from `default_reflux`).
- The release deadline and the column's iteration cap follow one general rule by stage count, set from probe 21b's timing, marked DEFAULT.
- `d0_driver.py`: the property-package spelling that reads back (probe 21a), kept in a small alias table; the components of the answer sheet replace the fork's guessed list in full; a column with more than one feed after the fork's folding is a named stop that writes `questions.json`; a feed given on a mass basis is converted by `case_basis`; a stage count answered "not given" takes `case_basis.default_stages`, logged DEFAULT; `physical.json` carries `credited_stream_ids: []` and a material id for every feed.
- The value agent works in two steps (RULES.md section 3, rule 16): a reader call that sees the drawing and returns typed values; a filter in code; a filler call that never sees the drawing. Acceptance refuses a written value whose source is a dropped class.
- After the fork build, `d0_driver` lists every specification the fork's build wrote (duties, reflux, flows). One of a dropped class is replaced by the template's slot or deactivated before the loop, and logged in `dropped_drawing_values.json` (RULES.md rule 16).
- A repair-menu item is added only if a stand-in test or a development run has fired it before the tag.
- The command takes `--settings`, `--run-folder` and `--marker`.
- After `export_base`: `run_search --dry-run` on the new plain base folder; the objective gaps it names go into the progress note.
- Registry entries P21 are added on C-R's request.

**B-S2, agents A1 to A3 (amendment 6).** `case_basis.py` is no longer its work. Order: the harness, one live call through it, A2, A1, A3. Its test-side work (A1 offline on the crop and on Oracle 3, answers to C-R's requests) waits until A1 to A3 are pushed. It keeps sharing machine B's account with B-S1; when the account is used up, Haochen switches it.

**C-CB, case basis (new short stream; one new file; the text of amendment 4, moved from B-S2 by amendment 6; decided by Haochen on 1 December).** Machine C, Wednesday 09:00 to 13:00, beside C-R on machine C's account, on stand-ins only. Branch `sprint/c-cb-case-basis`, cut from `sprint/dec7` and merged at merge 1. It is a build session under every rule: it opens no test file, and RULES.md rules 18 and 19 bind it. The file is never written by A-S1 or A-S2. For the citations of its constants Haochen copies the textbook PDF and the handbook folder to machine C before 09:00, as on machine B (amendment 6). `sketch2sim\optim\case_basis.py` with tests, pushed by Wednesday 13:00. Pure functions, no HYSYS, no species list chosen by hand:

- `mass_to_molar_feed(flow, unit, composition, basis, molecular_weights)`;
- `to_kpa_abs(value, unit, gauge)`;
- `default_stages(alpha, x_distillate, x_bottoms, ...)`: minimum stages by Fenske, a DEFAULT multiple of it, the feed stage by Kirkbride, clipped to a declared DEFAULT range;
- `default_reflux(alpha, x_feed, x_distillate)`: minimum reflux by Underwood for a saturated-liquid feed, times a DEFAULT factor;
- `alpha_from_boiling_points(tb_light, tb_heavy, pressure)`: a DEFAULT estimate when no better value is at hand.

Every constant carries DEFAULT and a handbook citation (book, table, page) that is fixed before the function is run on any case. If a table of species is needed after all, it is one whole published table with one citation, never a selection.

**A-S2, screening CapEx (amendment 3, as its step 6b; stand-in only).**

- `utility_for_duty` never refuses. Cooling water when its approach rule holds; otherwise the refrigeration row the settings template already has, priced and flagged `utility_fallback`. (Approved by Haochen on 1 December.)
- A feed whose material has no price row: in the screening scope its fixed cost is left out of OpEx, flagged `feed_cost_excluded_no_price`, the same at every point. A price row applies only to a stream named as a purchased feed. (Approved by Haochen on 1 December.)
- A temperature cross at a converged point is a sizing failure under amendment 1, rule 4. Nothing new is built; one stand-in test shows it.
- The product-name join between the evaluator and the engine is tested on a stand-in that is not cs4-shaped.
- A golden test: cs4's outputs do not change. The cs4 E1 of Wednesday runs on the last green commit.
- A-S2 parks once it has run the cs4 E1 (target Wednesday 14:00) and has named the lines of the crash path of `evaluator.py` in its note. `evaluator.py` then passes to A-S3 for the crash path, additive only. A-S2 is resumed only if merge 1 shows a fault in its files; A-S3 pauses for that time (amendment 6).

**A-S1, launcher (amendment 3).**

- `--morris-r` and `--backbone-evals`, recorded like `--solve-budget` (a frozen workbook is never edited).
- `--variables` is optional with `--agents on` (a new case has no skeleton file).
- Without `--hv-frame` the launcher writes `hv_frame.json` from the base row.
- A stand-in end-to-end test on a plain base with no reactor and no recycle, through the front and report code.
- Paper searches on cs4, in machine A's free HYSYS slots only and after the agent-driven tries: random seed 1 first, then engine seeds 2 and 3, then random seeds 2 and 3; Latin hypercube only if time allows.
- For the minimum target (amendment 6): a reader of cs4's base values for A1 that needs no HYSYS; the agent hooks of its step 7 behind a module seam; the drill flag `--crash-drill-after`; the switch that ends a try on a fallback (the section "Minimum target: gates and order"); the check command `record_check.py`.

**Advising session (documents only).** `ANSWERS_FORMAT.md` (the answer sheet and the machine-readable source sheet), `KNOWLEDGE_FLOW.md` (which general feature or DEFAULT was asked for by a planner who had seen the tests, with its citation), the amendments, the audit of every document push against a list of forbidden test values that is kept outside the repository. For the minimum target (amendment 6): the brief of A-S3, the integration tree of the cs4 path on Thursday at 20:00, and A4's settings listed in `KNOWLEDGE_FLOW.md` before the tag `test-freeze`.

### Development cases

| Case | What | What it exercises | Who designed it |
|---|---|---|---|
| Oracle 1, cs4 | The full HDA plant on the run-6 base | The launcher, the screening CapEx, four optimizer phases, four agents, crash recovery, the paper searches | The fork's own drawing |
| Oracle 2, the cs4 crop | cs4's separation section: compressor, coolers, flash drums, one column with a partial condenser; SRK | The fork build of a new drawing, D0, the spec loop, acceptance, the plain base folder, a search on a new base | B-S1, by a script crop of the fork's drawing; answers cited from the textbook |
| Oracle 3 (new) | A small train around one column with a total condenser: feed pump, steam feed heater, column, reflux drum, overhead pump and split, reboiler, product pump, two product coolers; a paraffin mixture; Peng-Robinson | A second property package; components named only in the answer sheet; a total condenser; an overhead drawn as drum, pump, split; a feed flow in a unit other than kmol/h, with a composition basis chosen by C-R; no printed stage count; pumps on saturated liquid; one cooler on each side of the cooling-water limit; a printed flow of the target product, used only as the workbook's production target; at least two printed comparison-only values chosen by C-R, which the class filter must drop | C-R, a session that opens no test file and knows the tests only by the names and unit types of RULES.md, from a list of general options. The list was written by a planner who had seen both tests; FREEZE.md states this. |

Rules for a development case (FREEZE.md rule 12): it is entered in the development table before its first run; it does not come from a test's publication; it does not have a test's component set; it is not traced from a test drawing; it takes no number from a test source. No total-condenser variant of the cs4 crop is made: the total condenser is rehearsed on Oracle 3's mixture.

Oracle 3 is drawn twice by one script from one source sheet: a clean rendering, and a degraded one (lower resolution, compression artefacts, a slight rotation, generic tags) that stands in for a scanned figure.

### Day by day (replaces the rows above from Tuesday night)

- **Tue 1 night.** A: A-S1 and A-S2 go on, stand-in only. B: setup finished, the textbook PDF and the handbook folder copied; B-S1 and B-S2 start when the amended documents are pushed. If the documents are late, B-S1 starts on its steps 0 and 1 and B-S2 on its step 1, which the amendments do not touch. C: clone, environment, package install left running. Documents: rules, freeze amendments, amendments 3 to 6, the C-R brief, `ANSWERS_FORMAT.md`; test 2's workbook and source sheet hashed. No HYSYS.
- **Wed 2.** C, 07:45 to 08:45: HYSYS build and licence check by hand while no session runs HYSYS; hand copies with hash checks (for C-CB also the textbook PDF and the handbook folder); the suite. 09:00: C-R starts; the short stream C-CB starts beside it and writes `case_basis` with its tests on stand-ins, pushed by 13:00. A: step 6b, one cs4 E1 (target 14:00), milestone 2; A-S1 gives A1 a reader of cs4's base values that needs no HYSYS; A-S3 starts as soon as A-S2 has run that cs4 E1 and has parked, and A-S3's brief is pushed; it takes A-S2's place and pushes the e4_chooser hook first. B: 09:00 first contact, probe 20, the crop's fork build, then D0 on the crop once `d0_driver` is reviewed. B-S2: the harness, one live call through it (on Haochen's word, as every live call on machine B), then A2, pushed by 17:00. C: Oracle 3 designed and drawn; the fork's record of both renderings without HYSYS; probe 21a; the fork build of Oracle 3. 18:00: merge 1; it takes C-CB's branch and A-S3's hook branch. Evening on C: probe 21b from C-R's re-cut branch, which holds `case_basis` after merge 1. Evening on A: the smoke search with the agents off; then the kill check (a short run whose own HYSYS Haochen ends once by hand); then, if the smoke passed, the full cs4 search with the agents off, unattended. Checkpoint 20:00: a cs4 E1 with a CapEx number; probe 20 and the crop's fork build; the package strings, the component-swap result and Oracle 3's fork build from C. Fallback: probe 21b moves to Thursday morning. Gates G1 (12:00) and G2 (21:00) of the minimum target.
- **Thu 3.** A: the full cs4 search and F1/F2 with the agents off, if it did not run in the night (a step, and the comparison arm); A-S3: the crash path of A4 on stand-ins; A-S1: its step 7 behind a module seam, the drill flag and the check command; 14:00 to 19:00: each pushed agent, A1 included, gets one answer accepted from the model without HYSYS, on machine A, on the stored cs4 results (under the standing permission for live calls, RULES.md section 9); 20:00: gate G4, and the advising session builds the integration tree `sprint/int-cs4-1` from the pushed heads; night: one paper search if the slot is free. B: B-S1 continues on its re-cut branch; the spec loop on the crop, 2 to 3 runs; the plain base folder; the dry-run gap list. B-S2: A1 on stand-ins, pushed by 18:00, then A3. C: Oracle 3 through D0 and the spec loop at B-S1's pushed commit; `run_case.py` on the stand-in. Night: checkpoint 1 (a check, no merge).
- **Fri 4.** A: 09:00 one review agent over the launcher's agent hooks and the crash path; then the agents-on smoke, run detached from the integration tree (Morris r 2, budget 50, the drill after search row 25, 60 minutes), gate G5 at 13:00; after merge 2 the first full agent-driven try (budget 150, 4 hours, the drill after the last Morris row and in the middle third of the budget), gate G6 at 23:59; night: agent-driven tries first: a second try if the cause of a failed first try is fixed and merged; one paper search only if no try can start. 15:00: merge 2. B: the crop end to end by `run_case.py` with a search of 30. C: Oracle 3 end to end the same way. Requests to owners by 19:00. Haochen answers C-R's question 2 (live agent calls on Oracle 3) by 19:00; without a yes the rehearsal of record runs without `--live-llm`, and the log of FREEZE.md says so when test 2 starts on C. 21:00: merge 3, the suite, tag `rc1`. Answer sheets hashed; test inputs copied by hand to B and C with hash checks. Overnight: the rehearsal of record of the crop (B) and of Oracle 3 (C) from `rc1` with the new-case search profile, one launch each.
- **Sat 5.** 08:30: the overnight results are read. Tag `test-freeze` by 10:00, at the latest 12:00. Test 1, attempt 1, on B 30 minutes after the tag. Test 2, attempt 1, on C one hour after test 1, whatever test 1 shows. A: agent-driven tries, one in the morning, one in the afternoon and one more at night, until a run of record passes the check command; only then cs4 experiments, fix checks and a paper search at night. Checkpoint 2 at night: the run of record of the minimum target (gate G7, 20:00); each test at level L2 with its search running, or a stop record plus one general fix checked on a development case.
- **Sun 6.** A: while no run of record exists, machine A runs only tries of the minimum target and both of its sessions work on it; 13:00: a merge for fixes of the cs4 path, if one waits; the last start of a full try is 18:00 (gate G8). B and C: F1/F2 and A3, or attempts 2 and 3. Last start: test 1 at 14:00, test 2 at 17:00 (the command's own deadline is 5 hours, so a later start would run past the closure). Every test is closed by 22:00. Only then are the printed comparison values read (level L5), and the evidence folders committed. Evening: the suite, one review agent across the diff. Night, optional: an unattended reproducibility rerun of each test's last attempt, reported apart.
- **Mon 7 morning.** 07:00: the last merge for fixes of the cs4 path, if one waits. Tag `sprint-freeze`; it holds the commit of the run of record. The results index per case and the one-page experiment guide. One cs4 command rerun by hand: the last slot for a try of the minimum target if none has passed.

Merges into `sprint/dec7`: Wednesday 18:00, Friday 15:00, Friday 21:00, and Saturday night only if a fix was made. The full suite runs on machine A on the merged tree before the push. A stream re-cuts its branch only when it needs merged code. For the minimum target (approved by Haochen on 1 December): the advising session builds an integration tree of the cs4 path on Thursday at 20:00 (branch `sprint/int-cs4-1`, from pushed heads only, never merged; RULES.md section 6), and two more merge times are set, for fixes of the cs4 path only: Sunday 13:00 and Monday 07:00. A merge after the tag `test-freeze` (Saturday night, Sunday 13:00, Monday 07:00) is a change under FREEZE.md rule 9: a general fix, tried on every development case whose command runs the changed file, with the result logged. A test attempt runs from the tag or from a fix commit that FREEZE.md's log of test runs names (FREEZE.md rule 8), never from the head of `sprint/dec7` without that entry; a change made after one test's attempt is listed when the other test is next run (FREEZE.md rule 15).

Checkpoint 1 keeps both conditions (a cs4 front; the crop's base case converged). If the cs4 front is missed, the sprint cuts to cs4 only and the tests become base-case attempts. If the cs4 front exists but the crop is late, the tests keep their full run if the crop or Oracle 3 reaches level L2 by Friday 15:00; otherwise they become base-case attempts. Haochen decided this on 1 December; RULES.md section 1 holds the rule. The cs4 front of checkpoint 1 is made with the agents off. It is a step and the comparison arm. The minimum target has its own gates (the section "Minimum target: gates and order").

### Protocol of the two tests

1. **Source sheet first.** For each test a source sheet is written outside the repository and hashed in FREEZE.md before any answer sheet exists. It lists every printed value with its place and its class: specification (FREEZE.md rule 5), comparison only (FREEZE.md rule 6) or, for the one printed flow of the target product, production target (FREEZE.md rule 6a). For a value a run needs and the source does not print, it names the answer: a DEFAULT rule that exists before the tag, or "not given". A machine-readable copy follows `ANSWERS_FORMAT.md`.
2. **Answer sheet.** It holds only source-sheet lines classed specification, plus DEFAULT rows. Component names are HYSYS library names, checked by hand in the HYSYS component list. Haochen confirms each value. It is hashed before the tag.
3. **Workbook.** Purity is a mole fraction, as the workbook format defines. Where a source prints a mass purity, the conversion is done once in the source sheet, with its arithmetic. The production target only scales results. The printed flow of the one target product may be used only there, as the production target; it is never a specification, never written into HYSYS and never given to an agent or to the spec loop (FREEZE.md rule 6a).
4. **One search profile for every new case**, written into FREEZE.md before the tag (FREEZE.md rule 22): solve budget 80, Morris r 4, backbone 15 per run, all four phases, a 4-hour deadline, seed 1.
5. **One command.** `tools\sprint\run_case.py` is committed before the tag. Its SHA-256 and the literal command of each test are in FREEZE.md. Any deviation is an attempt with a logged change.
6. **The tag.** `rc1` on Friday at 21:00. Both development cases run overnight from it. Haochen sets `test-freeze` on Saturday by 10:00, at the latest 12:00. Between `rc1` and the tag only failures found on development cases may be fixed, each logged as FREEZE.md rule 13 says (`REHEARSALS.md` for C-R's runs, the section "Rehearsals" of `progress/B-S1.md` for the crop).
7. **Attempt 1 of both tests from that tag**, test 1 on B and test 2 on C, at their logged times, with no change to code, prompts, defaults or model ids between them.
8. **Checks written by the command into the run folder:** `freeze_check.txt` (hashes, commit, git status, machine, HYSYS build), `answer_check.txt` (the answer sheet against the source sheet; the workbook loads), `dropped_drawing_values.json`, `prompt_audit.txt` (no value classed comparison only or production target in any logged prompt or in the fork's script; a hit is named by its line id), the level reached, and on a stop `stop_record_public.json`.
9. **After a stop.** The file's owner gets only the public stop record: stage, error class, code file and line. A fix is written only after a failing stand-in test or development run with the same error class is committed. The fix is general and holds no test value. It is checked on every development case whose command runs the changed file, and logged, before the next attempt.
10. **At most three attempts per test.** A rerun with no change counts as an attempt, except after a licence refusal, a HYSYS crash before the first solve or a machine restart, each shown by a log line that code wrote. A hang or a deadline counts as an attempt. Haochen classifies a failure before anyone reads the run's results. A new answer-sheet version counts as an attempt.
11. **Closure is final.** A test is closed when its front and report are written, or three attempts are used, or Haochen closes it in the log. A closed test gets no further attempt. The comparison with the printed values is reported as it is.
12. **Reporting.** For each test: the level at attempt 1 first, then the best level and the attempt that reached it. Later attempts are reported as informed by the test.
13. **Evidence.** After closure, each test's source sheet, answer sheets, workbook, check files, the fork's record and script, the LLM call log and the stop records are committed under `docs\optimization\sprint\evidence\<test>\`. The drawings are named by citation and hash only.

### Levels of "runs fine"

Fixed in RULES.md section 2.1 before the tag and never redefined after it.

| Level | Meaning | Evidence in the run folder |
|---|---|---|
| L0 Attempted | The case ran by the complete command with matching hashes and stopped at a named stage, or went further | `freeze_check.txt`, `answer_check.txt`, the command line, a stop record if it stopped |
| L1 Built | The fork built the case and D0 completed it with the answer sheet's components and package, as read back from HYSYS | `fork\`, the D0 record |
| L2 Base case runs | The spec loop accepted a base case within its repair rounds: every stream known, the column converged with 0 degrees of freedom, gate stage 1 ok, purity met, save-reopen-reread equal, every written value with an allowed source; `plain_base.check_folder` accepts the folder | `loop\`, `base\`, `gate_record.json` |
| L3 Search ran | The search finished its budget or its logged deadline with all four phases, and at least 10 converged rows carry all three objectives | the E1 ledger, the phase records, the agents' records |
| L4 Front and report | F1's re-solves of the front points pass, the F2 tables exist, and A3's text cites only numbers of those tables, or its labelled fallback is used | F1 records, F2 tables, A3's record |
| L5 Compared | After closure, the result is set beside the printed comparison values. Reported, not graded. | `comparison.md` |

"Two test cases running fine" means L4 for both. L2 for both is the named floor, "base case runs".

### Minimum target: gates and order

The minimum target is the cs4 run driven by all four agents, with the crash-recovery demonstration (RULES.md section 1). Its definition of done is amendment 6 in `briefs/AMENDMENTS.md`. Each agent decides from the model (decided by Haochen on 1 December): A1, A2 and A3 each give their result from the model, not from the fallback, and A4 decides from the model at the crash trigger. A fallback or an error of A4 at any other trigger does not fail the run; it is counted and reported. A cs4 front with the agents off is a step and is listed as one. So is a run in which A1, A2 or A3 took its fallback, or in which A4 did not decide from the model at the crash trigger.

Order of priority: (1) the minimum target; (2) its steps, each only as a step: a cs4 E1 with a CapEx number, the crash path seen once on HYSYS, the cs4 front with the agents off, each agent accepted once from the model without HYSYS, the agents-on smoke; (3) both tests attempted from one tag by the frozen command (level L0); (4) the base case of each test (L2); (5) the front and report of each test (L4); (6) the cs4 comparison searches for the paper; (7) A4's bound shrink on HYSYS and its limit relax on the stand-in; (8) rehearsal extras. The integrity records are never cut and are not in this order.

| Gate | When | What must be true | If it is missed |
|---|---|---|---|
| G1 | Wed 2 Dec 12:00 | The agents' harness is pushed with its tests. One live call through it is accepted with the strict schema kept; that call fixes the model id and the settings of the pin. A-S3's brief is pushed. | The brief is the advising session's only job until it is pushed. If the schema was downgraded, B-S2 flattens its schemas before A2. If the model refuses a setting, the pin takes what the model accepts, before any other live call. |
| G2 | Wed 21:00 | A cs4 E1 with a CapEx number. The smoke with the agents off has feasible points. In the kill check Haochen ends the run's HYSYS once by hand; the ledger then holds one row with a crash and a restart `reopened`, and the run reaches its budget. | A failed smoke is fixed on Thursday morning and the full search with the agents off runs at 13:00. A kill that hangs or ends in the error exit makes the crash path the first job of Thursday; the check is repeated on Thursday evening. Open, not yet decided by Haochen: whether a fix in `hysys\session.py` is allowed if the fault is there; until he decides, the file stays unchanged and he is asked. |
| G3 | Thu 3 Dec 09:00 | The cs4 front with the agents off, with F1 and F2, exists or is running. The `e4_chooser` hook and A2 are pushed. | The search runs in the day. If F1 refuses, A-S1 fixes that before any work on its step 7. |
| G4 | Thu 20:00 | Pushed: A1 on cs4's path, A2, the crash path of A4 (the hook, the crash trigger, the agent, the actions continue, reset, restart and stop, the drill), and the launcher's agent hooks behind a module seam. Each pushed agent, A1 included, has had one answer accepted from the model without HYSYS. | The reserve rule below applies. A1 missing: B-S2 does only A1, and A3 goes to the helper session. A4's crash path missing: nothing else of A4 is worked on before it. |
| G5 | Fri 4 Dec 13:00 | The agents-on smoke on HYSYS went through A1, the Morris rows, A2, the kill, A4, F1 and A3 (A3 on the stored front if it was pushed too late for the smoke). What fell back is listed. | Fixes on the owners' branches by 14:30, so that merge 2 holds them; the smoke is repeated after merge 2. The reserve rule below applies. |
| G6 | Fri 23:59 | One full agent-driven try (budget 150) has finished, whatever its outcome, and the check command has printed its lines. | Try 1 starts on Saturday at 08:30 from `rc1`. |
| G7 | Sat 5 Dec 20:00 | A run passes the check command. Its line 1 may still say `tag pending`, because the tag `sprint-freeze` is set on Monday. | From then on machine A runs only tries of the minimum target; both sessions of machine A work on it (machine C's helper session only if the reserve rule is already in force after gate G4 or G5); the owners on machine A give the tests no fix; paper searches stop. |
| G8 | Sun 6 Dec 18:00 | The last start of a full try. | On Monday, after the 07:00 merge and its suite, the one rerun by hand. Open, not yet decided by Haochen: whether one more try may run on Sunday night at the smaller search profile (the profile for new cases). If no run passes, the paper says so and shows, for each try, which agents acted from the model and where it stopped. |

Reserve rule (decided by Haochen on 1 December). If the minimum target misses gate G4 or gate G5, stream C-R parks at a step boundary and machine C's account runs one helper session for the minimum target. The helper is a new build session under every rule of RULES.md (rules 15 to 20 bind it): it has seen no test value, and it is neither the custodian nor a reader of test attempts. It edits only the files whose row in RULES.md section 4 the advising session has moved to it, in the worktree folder `C:\work\wt_helper`, on a branch of its own that the advising session names. It works on stand-ins only: it starts no HYSYS, makes no live model call and reads no folder `runs\c_test*`. It never works in the session of A-S1 or A-S2. C-R's steps in the day-by-day rows wait while it is parked. Test 2 may then be a base-case attempt; that is settled before the tag `test-freeze`, and FREEZE.md then holds its command line.

Rules for the smoke and the tries:

- The size of the smoke follows the row count of the screening. The base row and the Morris rows are 1 + r x (d + 1) search rows for d searched variables: 33 rows at r 4 with 7 variables, 17 rows at r 2. So the smoke uses Morris r 2, a budget of 50 and the drill after search row 25; a budget of 30 at r 4 would end inside the screening, before A2. In a full try the drill's row lies after the last Morris row and in the middle third of the budget.
- Before the first HYSYS run with the agents: one review agent over the launcher's agent hooks and over the crash path of A4. What is pushed later gets a delta review before the first full try.
- The integration tree (approved by Haochen on 1 December). On Thursday at 20:00 the advising session builds the branch `sprint/int-cs4-1` from the pushed heads of the streams of the cs4 path, so that the pieces meet before merge 2. It is never merged; nobody commits on it or re-cuts from it. The agents-on smoke runs from it, detached (RULES.md section 6). A run from it is a smoke, never a run of record.
- A try of record runs from a pushed commit that the tag `sprint-freeze` holds, with a clean working tree. The tag is set on Monday; until it exists, the check command prints `tag pending` on that line.
- The launcher's switch for the tries ends a try at once on a fallback of A1, A2 or A3, and on a fallback of A4 at the crash trigger. It does not end a try on a fallback of A4 at another trigger; that fallback is counted and reported. On a test the switch is off. In the agents-on smoke the switch is off too, so that every fallback is seen and listed.
- A3: a fallback of A3 makes the run a step. A3 may be added by running the same command again only when the folder holds no A3 record.
- A1 on cs4: the candidate handles and the constraints come from the skeleton file without bounds. The model decides which are searched, and every bound. The paper says so.
- The drill: the launcher ends the run's own HYSYS process once, identity-checked and logged (RULES.md section 5). It is used on cs4 only.
- A4's settings (decided on 1 December; listed in `KNOWLEDGE_FLOW.md` before the tag `test-freeze`): 3 failures in 10 rows make a failure cluster, followed by a cooldown of 10 rows; at most 6 calls and 2 restarts by A4 per run; at most 600 s of A4 time per run and 120 s per try.
- Live model calls on machine A run under the standing permission of RULES.md section 9 (approved by Haochen on 1 December): per run three tries for each call of A1, A2 and A3, and A4's calls within its caps; at most 20 calls in total for trying the agents without HYSYS. A call is one agent call through the harness, with up to three tries; the limits count calls. The model is the one that the fork's configuration already uses; its id and settings are fixed at the first live call and written into every run folder. A session on machine B or C still asks before a live call.
- On the two tests all four agents are on, a labelled fallback is accepted and counted, and there is no drill.
- Every agent-driven try is listed in the results index with its commit, its outcome, which agents acted from the model, and the count of A4's fallbacks at other triggers than the crash. None is deleted. Until the results index per case exists, the index is the section "Tries" of `docs\optimization\sprint\progress\A-S1.md`: a try gets its row when it starts (folder, commit, command) and its outcome when it ends, so a try that is stopped by hand is listed too. A fix found on cs4 between `rc1` and the tag `test-freeze` gets a row there as well, with the columns of FREEZE.md rule 13.
- A fix between two tries goes on its owner's branch, with a stand-in test first. Fixes of the cs4 path are merged at the usual times and at two more: Sunday 13:00 and Monday 07:00.

### What is cut first when late

Test work is cut before anything the minimum target needs (RULES.md section 1). In this order, and nothing else without Haochen's word:

1. Paper searches on machine C (not planned; machine C runs none).
2. Oracle 3's search rehearsal; its base case stays.
3. Probe 21b's stage steps beyond the first two.
4. The degraded rendering's HYSYS build; its record without HYSYS stays.
5. B-S2's test-side work until A1 to A3 are pushed: A1 offline on the crop and on Oracle 3, and its answers to C-R's requests.
6. A-S1's stand-in test of the new-case search profile (amendment 3, item 5) moves behind its step 7.
7. Machine A's weekend fix checks for the tests (`runs\cs4_devcheck_*`): machines B and C check a fix on their own development cases.
8. The reproducibility reruns of Sunday night.
9. When gate G4 or G5 of the minimum target is missed: C-R parks at a step boundary and machine C's account runs one helper session for the minimum target. Test 2 may then be a base-case attempt. (The reserve rule, decided by Haochen on 1 December.)
10. Test 2 becomes a base-case attempt (no search), if item 9 has not made it one. Then test 1 becomes a base-case attempt.
11. When gate G7 is missed: attempts 2 and 3 of the tests get no fix from the owners on machine A until a run of record exists.
12. Only then cs4 work that is not the minimum target: the paper searches, A4's limit relax, A4's bound shrink on HYSYS, the side runs beyond the one comparison arm (A1 against hand bounds, A2 against the default).

Open, not yet decided by Haochen: whether the last slot on Sunday night (gate G8) may use the smaller search profile. Until he decides, nothing inside the minimum target shrinks.

Never cut: the minimum target (the cs4 run driven by all four agents, with the crash-recovery demonstration; RULES.md section 1) and what it needs: each agent deciding from the model in one run (A1, A2 and A3 without a fallback, A4 from the model at the crash trigger), the kill and the recovery, F1's verification, machine A's account switches, the cs4 front with the agents off as its first step, the agents A1 to A3 and the self-correction stream. Also never cut: the hash checks, the call logs, the list of every try, the audit of each push and the audit before the tag. When the minimum target itself is late, test work gives way first: machine time and build sessions go to the minimum target before any test attempt.

If machine C costs more than about two hours of setup on Wednesday morning, C goes quiet. C-R then continues on machine B under a second account, in B's free HYSYS hours. It works in the worktree folder `C:\work\wt_C-R` and runs other streams' commits detached in the worktree folder `C:\work\wt_C-R_runs`; machine B's main checkout stays B-S1's. Its run folders are `runs\new_oracle3_*` and its marker is `logs\notes_B\HYSYS_IN_USE_C-R.md` (RULES.md section 6). C-CB then works where the advising session names, as the second session of an account and never in the session of A-S1 or A-S2; its push time moves with its start. C runs test 2 at the weekend only if one logged rehearsal ran on it first; otherwise both tests run on B, one after the other.

### Stated limits (for the paper)

- The tests fall inside a declared set of unit types and options (FREEZE.md rule 19). The planners knew the tests' unit types when they chose the development cases.
- General features and DEFAULT values that a planner asked for after seeing the tests are listed in `KNOWLEDGE_FLOW.md`, each with its citation.
- Freeze rules that were amended after the tests were chosen and before any test run are dated in FREEZE.md.
- The overlap of each development case with each test is written before the tag, kept with the test inputs, hashed in FREEZE.md and published after the last attempt closes.
- CapEx is a study estimate. Every figure says so.
- A failed point among the first points of a backbone run ends that run. A later run passes over that start (`STRUCTURE.md`, section 11, item 31), so the backbone keeps making rows. A run from another start can still meet the same failed point.
