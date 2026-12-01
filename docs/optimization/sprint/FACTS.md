# What five readers found on 1 December 2026 (evening) about the technical blockers


## capex_and_objectives

My recommendation is Route A, a screening CapEx priced by equipment class and labelled as a study estimate. It is the only route that keeps the engine's three objectives unchanged and that also prices a new flowsheet.

Most of it already exists. The unscoped path in sizing.py (no cs4 tags) costs class rows through metrics.capex. It stops on blank B1/B2/F_M, on drums and columns that have no size, and on classes that use the F_BM form.

Route A takes about 15 to 18 Claude hours. Split across two sessions it can be done by Thursday 3 December, with one confirmation E1 run on HYSYS.

Route B (two objectives) needs about 12 hours across the engine, Pareto and report code. It drops the capital-cost tracking the brief asks for, and OpEx and CO2e both come mostly from utilities, so the Pareto front may be thin.

Route C (close the 15 gaps strictly) needs 4 to 6 HYSYS qualification runs, a vendor quote for C-101 and hydraulics for T-101, and it stays cs4-only. It does not fit five days.

Keep the strict cs4 path as a second column, reported where it can be computed.


**findings**

- engine/config.py:85-94 fixes the objectives as (capex_MUSD, opex_MUSD_y, co2e_kg_t), in that order. engine/loop.py:231-238 raises ObjectiveMissing on any converged row that lacks one, so a null CapEx blocks the search.
- Route B touches backbone.py:425-456 and 1204-1257 (the subproblem 'min OpEx under CapEx cap'), config.py:105-137 and 191-216, models.py:316-375, screening.py:280, pareto_verification.py:64 and 1033, and pareto_delivery.py:307-399 and 904, plus their tests.
- A class-level CapEx path already exists in sizing.py:1183-1216. It sums all items or gives null, and extrapolates out-of-range sizes with a flag (metrics.py:645-650). It fails today on blank class B1/B2/F_M (sizing.py:969-985), FLAG_VESSEL_WAITS (sizing.py:900) and FLAG_DIAMETER_NOT_PINNED (sizing.py:906).
- metrics.py:758-778 refuses every class outside Eq. A.4 (compressor, motor, fired heater) and any filled-in C1-C3. The scoped code already has the F_BM forms, Eq. A.3 and Eq. A.2 (capex_costing.pressure_factors at line 652, module_factors at 839), so Route A can reuse them for classes.
- metrics_engine.py:820-840 refuses any plant whose units are not CS4_COST_TABLE (sizing.py:131-199), which is written with cs4 tags. D0's operation types (d0.operation_of, metrics_engine.py:1608) can build the table by class instead.
- x88_run2b_partial.md:19: 13 of the 19 gap reasons are governing pressure, 5 are a missing size, and one is C-101 (57.9 kW) below the 450 kW curve. Exchanger areas were already computed for all six (code_evaluation.md:125).
- Earlier strict answers that Route A would replace: sizing.py:932 'never even extrapolate'; x88:52 'retain null' for C-101; x88:35 'The 1.5 m reference is never substituted' and Fair flooding at 80% (A uses a Souders-Brown diameter computed from reads instead); x88:23 'Pressure magnitude alone does not identify' the governing side.
- Route A also replaces the drum rules in x88:32-33: V-101's 30 min inventory, two matching outlet pressures, and capacity evidence from the same point. They become one holdup time per class from the workbook (5 or 10 min), half full, L/D = 3, plus a Souders-Brown vapour check.

**fastest path**

- S1, 3 h: in build_settings_template.py, fill the class-level rows (B1, B2, F_M, C1-C3, or F_BM) for about 10 common classes, reusing the cs4 rows already checked against Turton 4e; add sizing constants for holdup, L/D, Souders-Brown K, tray spacing and U by service.
- S1, 3 h: build_cost_table(d0_record), mapping operation type to CostSpecs. Heater/cooler gives an exchanger; fired utility gives a fired heater; pump, compressor plus motor, flash drum, column (shell, trays, condenser, reboiler), PFR bed and CSTR volume; mixer, tee and logical operations get no item.
- S2, 4 h: screening sizing kernels in a new screening_sizing.py. Drum from liquid rate x holdup plus a vapour check. Column diameter from V = D(R+1) with ideal-gas density; height from metrics.column_size. Conversion reactor from a sourced residence time, flagged.
- S2, 2 h: governing pressure is the higher of the unit's port pressures and the utility header, put into Eq. A.3 or A.2. Below s_min, price at s_min and flag it. Above s_max, use parallel units and flag it.
- S1, 3 h: in metrics_engine, add a 'screening' scope and version e2-6-screening, skip the cs4 unit-set refusal for that scope, and write capex_basis = 'screening_estimate' and its flags into the ledger. Keep the strict path as a second column.
- S2, 3 h: tests, then replay run 6's stored readings offline to get a cs4 CapEx and check it by hand against Turton for two units.
- HYSYS laptop, 2 h: one E1 on cs4 with the screening scope, adding reads for mass flow and mass density if they are qualified. This removes the blocker on starting the M2 search.

**risks**

- Liquid density and volume-flow reads are not qualified (code_evaluation.md:138). Without them the drum volume needs a flagged default density or a quick read probe.
- The column vapour rate D(R+1) assumes the reflux ratio and distillate rate are readable for every column spec type. A column specified by recovery needs the reflux ratio read back from HYSYS.
- At s_min the price is flat, so CapEx has no gradient for undersized items, such as C-101 at about 0.98 MUSD total module. The reviewer must see this flagged and must not mistake it for an optimum.
- A new flowsheet also needs a utility rule by temperature for each duty. OpEx and CO2e need it as well, and today the utilities are written by hand in the manifest.

**decisions for haochen**

- For the paper, should CapEx be a labelled study (screening) estimate, with the strict cs4 path kept and reported only where it can be computed? Recommended: yes.
- How should a size below a curve's range be priced, for example C-101 at 57.9 kW? Recommended: price it at the curve's smallest size and flag it (x88 option 1). Do not change the machine type to rotary.
- Should the governing pressure be the higher of the unit's measured port pressures and the utility header pressure? Recommended: yes, as a conservative screening rule applied the same way to every class.

## base_case_for_tests

Route B is the faster and more robust choice: a light "specify and fix" loop on the existing HysysSession. It takes about 2 to 2.5 days of building and 3 to 5 HYSYS runs, and it is split into parts so two sessions can build it at once.

Route A means lifting D1's cs4 caps and having an agent write the 21 KB strict manifest plus three other files. The scope report puts the cap-lifting alone at 4.5 to 8 days. The generic D1 path (m1-d1-2) has never run on HYSYS. D1 is also one-shot: it has no repair (COLUMN_RETRIES=0, no D1.2), so one bad spec is an error exit.

Route B should reuse the parts that are already generic:
- D0, for a column with one feed;
- the gate's stage 1 (mass balance), with molecular weights from a component table;
- the COM registry, to check every write.

There is no per-unit status in COM (unit_operation.Status is negative). So "unsolved" has to be read from the IsKnown flag (or the value -32767) on each unit's product streams, plus the column's CfsConverged and DegreesOfFreedom. Recycles show their own convergence state.

cs4 keeps its accepted run 6 base and the existing D1. Trying Route B on all of cs4 is not cheap (kinetics, two recycles). It is cheap on cs4's separation section with the recycles ignored, or on a simple flowsheet outside the test set.


**findings**

- D1 refuses a flowsheet with no reaction: it needs exactly one reaction set with one reaction (specification.py:2603-2604). It also needs exactly one column (2656-2658), only kinetic reactions with orders summing to 1.5 (251-253), and only 4 species in FORMULAS (305-314). A valve is refused because it is not in KIND_OF_TYPE (344-359).
- D1 always reads cs4's oracle file (specification_exec.py:2609; spec_manifest.py:349). A manifest Column must have a condenser and a reboiler (spec_manifest.py:739-755). The manifest is a strict pydantic schema with a dof_ledger and solve_order (950-1009); cs4's hand-written copy is 21 KB. The generic D1_VERSION m1-d1-2 (specification.py:194) has never run on HYSYS.
- D0's argument checks (completion_run.py:537-566) need, per column: stages, feed_stage, and exactly one compfrac spec plus one recovery spec. Every column must have one feed (completion_exec.py:848-853). Energy streams are added only on pumps, compressors, heaters and coolers (585). This fits one simple column. D0 passed on HYSYS first time (run 2).
- Registry, verified writes. Streams: T, P and molar flow by SetValue, composition by SetValues. Heater and cooler: PressureDrop.SetValue, with outlet T set on the product stream. Pump: AdiabaticEfficiencyValue.put. Compressor: CompAdiabaticEffValue.put. Vessel: VesselPressureDrop. Tee: SplitsValue.put. Column: Specifications.Add (clmcompfracspec, clmcomprecoveryspec), GoalValue.put, IsActive.put, Run, Reset. Duty and Product*Value.put are type-library only (never executed).
- There are no valve members in hysys_com_facts.json at all, so a valve needs a short probe. unit_operation.Status.get is negative (no per-unit status). The usable signals are: real_variable.IsKnown (unsolved values read -32767); the column's CfsConverged, DegreesOfFreedom, IsValid and spec ErrorValue; RecycleConvergence (0 to 3); and GetFlowsheetStatus, which is an undocumented bitfield.
- Silent failures are recorded in the registry. solver.CanSolve.put.2 returns with no exception and leaves a unit's outlet unknown. An infeasible column purity runs to the 10,000-iteration cap (about 40 s, CanSolve.put.3). So the loop needs per-release deadlines (the session has them) and IsKnown reads after every release.
- The fork's Fixer repairs the generated build script from validator and runtime errors only (fixer_agent.py:1-8, 22-40). The executor returns only stdout, stderr and the exit code (executor_agent.py:31-40). HYSYS gives them no solver or convergence feedback. The pattern (LLM repair checked by a validator, bounded rounds) can be reused; the feedback has to come from new COM reads.
- gate.py (1,504 lines) is generic (code_base_case.md section 1). It needs molecular weights, which today come only from FORMULAS. Extending the table with handbook formulas for the test case's species is a set of constants, not pre-fed simulation results.

**fastest path**

- Freeze two test cases now: acyclic or one recycle at most, one ordinary column, no reactor or one conversion reactor. Record the frozen choice in git before any build. About 1 h.
- One HYSYS probe script on the shared session: valve outlet P or pressure drop, heater duty put, column reflux ratio and distillate goals, component molecular weights. Add the results to the registry. About 3 h, 1 run.
- Build spec_loop.py on HysysSession: proposals as (object, property, value, unit, source); check each against the registry and its units; write under the hold; release with a deadline; read IsKnown per unit's products and column CfsConverged/DOF; at most 5 repair rounds; JSON record. Fake-backend tests. About 8 h.
- Build the agent prompt and parser (llm.py): the DoF table per unit type, the drawing's printed conditions, handbook defaults marked DEFAULT. The column starts on reflux ratio plus distillate rate, then switches to purity and recovery. About 4 h, parallel with step 3.
- Acceptance rules: everything known; gate stage 1 mass balance within tolerance; the product target from the drawing within its band; column DOF 0 and converged; save, reopen and re-read the same values. Save base.hsc. About 3 h.
- Development runs: cs4's separation section with the recycles ignored, plus one simple flowsheet outside the test set. Fix what breaks. About 4 h, 2 runs.
- Run the two frozen test cases once each from the drawing plus the user's answers, with no tuning, and record the outcome honestly. About 3 h, 2 runs.

**risks**

- A plausible but wrong steady state cannot be detected without an oracle. The paper must say the base case is "converged and self-consistent", not "correct".
- Physically inconsistent proposals (a single-phase flash, an infeasible purity) can burn rounds and hit the 40 s iteration cap. Use reflux and distillate start-up specs first, and a cap on rounds and time.
- With a recycle, tear estimates and closure order have no rule yet (W2). Choosing acyclic test cases removes this risk; with one recycle, close it last from its open-loop estimate.
- The optimizer still needs CapEx on every row (15 of 16 purchases have gaps). A converged base case alone does not start a search, so that blocker has to be fixed in parallel.

**decisions for haochen**

- Use Route B for the test cases and keep cs4 on its run 6 base and the existing D1? Recommended: yes.
- Restrict the test cases to acyclic flowsheets with one column and at most one conversion reactor? Recommended: yes, and state this restriction in the paper.
- Allow handbook defaults (pump and compressor efficiency 0.75, small pressure drops), marked DEFAULT in the record and shown to the user as questions? Recommended: yes. They are constants, not pre-fed results.

## four_agents

Smallest honest version: four thin agents built on one shared harness. The harness calls llm.chat with a JSON schema, checks the answer in code, sends the error messages back to the model, and allows 3 tries before a logged deterministic fallback. The math stays in code; the model makes only closed, checkable choices.
A1: rule-generated slots per unit type plus 25 handbook rows -> variables.json (bounds, opposed_by, catalogue constraints). Checked by parse_variables, parse_constraint, check_bounds, plus a handle read on the base case. 8-10 h.
A2: Morris rows -> E4Fields (kept subset, log flags). Checked against the rules of default_e4. Fallback is default_e4. 3-4 h.
A3: the F2 tables -> trade-off text and a recommended point. A new check accepts only numbers and ids that appear in those tables. Fallback is the rules-only report. 4-6 h.
A4: a cluster of failures -> one action from the menu {reopen-retry, column reset, restart HYSYS, shrink a non-hard bound, relax a heuristic limit by at most 10%, stop}. "Mark infeasible" becomes a bound shrink. Fallback is the G2 ladder only. 8-10 h.
About 30 h in total, across 2-3 parallel sessions, can finish by Saturday on stand-ins. HYSYS time and the null CapEx are the real limits.


**findings**

- sketch2sim\llm.py:168-200 chat(model, system, user, images_b64, json_schema, reasoning_effort). It uses OpenAI structured outputs and downgrades json_schema to json_object (563-574). config.py:36-59 gives one model per agent (S2S_*_MODEL), plus the effort and image detail. There are no tools and no web search, so every agent is one call with a schema plus a code check.
- agents\basis_agent.py:140-278 is the pattern: a LangGraph node calls llm.chat, and code owns the critical parts (_apply_safety_belt 140). No module in sketch2sim\optim calls llm.py yet (code_search_report.md:20, 31, 35).
- variables.py:385-441 Variable already has lower/upper/initial/provenance/confidence/class/opposed_by. parse_variables 756, check_ready_for_search 858, check_bounds 867 and read_initial 1179 exist; constraints.py:734 parse_constraint covers the six types. The cs4 fixture holds no numeric bounds (rg finds no "lower" key in tests\optim\fixtures), so A1 fills a real gap.
- engine\config.py:281-374: E4Fields(kept, log_flags, source, rules) and default_e4 (KEEP_DEFAULT 6, E4_OFFER 8, LOG_RATIO 10). This is a ready slot for A2 with source='llm' and the default as fallback. The plan's E4 row (PLAN line 220) already limits it to those two fields.
- recovery.py:184-262: built rungs are resolve, halve, column_reset and reopen. ClearAllEstimates, DampingFactor and ColumnAlgorithm are unbuilt (probe pending). LABEL_RUNGS 119. monitor.py:93 already names the exit kind LLM_REJECTED, and error_exit (268) quits its own HYSYS on any exception.
- Crash survival today: evaluator.py:2610 _recover_crash records the crash event, then session.restart (session.py:711) kills its own process, runs the start check and reopens the case. The 4th consecutive restart with no completed solve raises RestartLimit, which leads to the error exit. Only rung 0 has run on HYSYS; the rest ran on stand-ins.
- No G3, router, spec_edits writer or failure clustering exists (code_search_report.md:31). engine\loop.py:1504 run_search takes one fixed SearchSpec, so a bound edit needs a new hook between phases or backbone runs. The GP classifier already learns stage-1 failures (acquisition.py:78), so 'mark region' would duplicate it.
- nominal_report.py (3,447 lines) is F2 with rules only: knee, TAC-minimal point, Spearman, implied carbon prices, and no narrative slot. pareto_run.py:670 passes no design basis. The 25 general handbook rows exist only in the library, not in the repo (kb_handbooks.md lines 93-99).

**fastest path**

- Shared harness optim\agents\_harness.py: llm.chat with a json_schema, a validator callback, error text fed back, 3 tries, then a named fallback. It logs prompt, answer, verdict and model into the run folder. Tests use a fake model. 2-3 h.
- A1: a rule table of candidate slots per unit type (heater/cooler outlet T, flash T/P, column recovery/reflux/top P, tee split, PFR volume, compressor outlet P). 25 general handbook rows go into the repo as a CSV. The LLM picks slots, bounds, class, source, opposed_by and catalogue constraints. 8-10 h.
- A1 validator: parse_variables, parse_constraint, check_bounds, check_ready_for_search, initial strictly inside the bounds (read_initial on the base case), each handle member in the COM registry. Fallback: handbook or +-25% bounds marked 'guess'. Included in the 8-10 h.
- A2: input is the Morris ScreeningResult rows plus variables.json; output is E4Fields(source='llm'). Validator: kept is a subset of searched, 6-8 kept, under-sampled variables included, log only where lower>0. Fallback: default_e4. 3-4 h.
- A3: input is the F2 tables (front, knee, TAC-minimal, Spearman, carbon prices, flags); output is a trade-off section plus a recommended eval_id. Validator: every cited number matches a table within 1%, ids are on the verified front, and a stated direction agrees with the correlation sign. 4-6 h.
- A4: G1 counts stage-1 failures per window and triggers on 3 or more. The LLM reads x, labels and rungs tried, then picks one menu action. Validator: a pydantic Literal menu, no hard-class target, the new interval inside the old one and containing the base x. The router applies the action between phases/backbone runs and writes spec_edits.jsonl. 8-10 h.
- Experiments: cs4 agent vs hand bounds; A2 vs default_e4 at equal budget; wide bounds with and without A4 (failed evaluations, feasible fraction, hypervolume); kill HYSYS mid-run for crash recovery; two test cases with a recorded A1-A4 transcript. Integration 3-4 h.

**risks**

- CapEx is null, and the engine requires all three objectives on every converged row. Until that is fixed, A2-A4 cannot run a single search on HYSYS, so their experiments wait on it.
- There is one HYSYS laptop. Each comparison becomes 1-2 seeds of about 60-100 evaluations, so the paper must present demonstrations with n given, not statistics.
- On new flowsheets, A1's handles depend on how the fork's build names things. A wrong handle or a bad fallback bound can make the base point or the whole space infeasible before A4 can help.
- The LLM path is OpenAI via .env. Pin the model version and log every call, or reruns for the paper may differ and the transcripts are lost.

**decisions for haochen**

- When A1's output is rejected 3 times, should the run fall back to labelled handbook/+-25% bounds or stop? Recommend the labelled fallback, with the fallback rate reported in the paper.
- May A4 relax constraints? Recommend: only limits classed heuristic, at most 10%, and printed in the report. Never hard limits and never solver tolerances. Structural edits and 'mark region' are dropped and covered by bound shrink plus the classifier.
- What can be dropped or merged for this version? Recommend: drop C1.1's literature search, the W9 what-if pass, Sobol and G3's manifest edits; merge C3 with C3.1 into A1, E4 into A2, F1 and F2's narrative into A3, G1-G3 into A4. Keep F1 cold checks on 3-5 points only.

## simple_test_cases

ES22 is still the best first test. I opened every drawing that looked smaller (ES03, ES13, ES26, ES32, ES41, ES43, ES54), and none is simpler. Each needs absorbers, multistream exchangers, refrigeration loops, three-phase separators or several columns. ES22 has six units, one column, a binary on Peng-Robinson, no reaction and no recycle, and its conditions are printed on the drawing. It has real trade-offs: reflux against stages, and column pressure against compression power.

The best second test is ES46 (cumene). Apart from a conversion reactor, it has cs4's shape: SRK, aromatics, a benzene recycle and one column. The alternate is ES44 (MEK, no recycle), but it brings NRTL with hydrogen, which would first need a development variant.

A second oracle from the examined cases is not worth it: ES29 costs 2.5-5 days and has two columns. Use cs4 alone, plus a cropped drawing of cs4's separation section.

An ideal outside case would be a published journal or textbook process diagram (not a HYSYS tutorial file) with 4-10 units, Peng-Robinson hydrocarbons, and one column with a compressor or pump. Its feed and product specification should be printed on it, it should be frozen before building starts, and it should not be another propylene/propane splitter.


**findings**

- 1 ES22 propylene/propane splitter (Established/ES22/ES22.png; human_review/ES22/README.md). Units: K-1, C-1, K-2, C-2, F-1, T-1 (150 stages, feed stage 90). Printed: feed 272.2 kmol/h (0.5999/0.4001, 21.11 C, 101.33 kPa), every T/P, the duties, RD 2,293, RB 2,575, D 0.9899. Risks: reflux ~14, comma decimals, total condenser. Variables: interstage pressure, cooler temperatures, column pressure, reflux, stages.
- 2 ES46 cumene (out_cases.txt line 365-380): about 20 tags (tanks, pumps, heaters, one liquid-phase reactor, coolers, a flash, one column, valves) and one benzene recycle (about 43 t/h against 8.4 t/h fresh). The drawing has a stream table and T/P tags. Risks: D1 writes only vapour-phase reactions (specification.py:256), so two conversions are needed. Variables: benzene/propylene ratio, reactor T/P, flash pressure, reflux, stages.
- 3 ES44 MEK (Established/ES44/ES44.png): about 19 tags and no recycle. It has a reactor R-210, flash H-220 and column D-310 with a condenser, drum and reboiler. Printed: T in C, P in atm, and an 11-stream kg/h table (about 99% conversion visible). Risks: NRTL+H2 is new, blower G-212 sits on the heating-medium loop, small print, many control valves. Variables: flash T, column P, reflux, stages.
- 4 EM24 gamma-valerolactone (out_cases.txt 251-264): no new unit type and one recycle, but two columns and no conditions printed. NRTL for LA/GVL/H2 is unverified, the columns probably run under vacuum, and the plant is about 85 kg/h, below the cost curves. D1 refuses more than one column today: specification.py:2657-2658 'D1 specifies one column at M1'. Not before Monday.
- 5 ES27 naphthalene (out_cases.txt 36-45): no reaction, but three columns. There are no stream data, and the feed composition must come from the user. 6 cs1 crude desalting (out_cases.txt 140-152): 5 units, but a proxy crude, a three-phase separator and almost nothing to search. Both are worse than ES22 for this sprint.
- Simpler-looking drawings I opened and rejected: ES26 (multistream E101 and a refrigeration loop), ES32 (three-phase separators, live crude, no conditions), ES54 (TSA, refrigeration, chilled-water and cooling-water loops), ES03 (expander, 4 columns, heat integration), ES43 (absorber, component splitter, recycle), ES13 (2 absorbers), ES41 (2 strippers, sour water). Process test sets.xlsx marks ES22 'Medium'; ES56 is noted 'Used as oracle'.
- CapEx for ES22 is shaped by cs4. The compressor class is tied to cs4's tags (settings/capex_inputs.py:42-46 'C-101A/B'), and ES22's compressors are about 300 kW (K-1 1,081,584 kJ/h), below the 450 kW floor the reports cite. sizing.py:932 never extrapolates. Without a generic rule for unpriced units, ES22's CapEx stays null and the three-objective search cannot start.
- ES29 and ES49 are worked Turton projects (CASE_SELECTION_2026-12-01.md, checker paragraph), so they may serve only as development cases. ES29 costs 2.5-5 days and has two columns (out_cases.txt 23-34). A cropped cs4 separation section (C-101, V-102/V-103, T-101) covers the steps from drawing to base case for ES22's shape, at near-zero cost, while looking at the answer stays allowed.

**fastest path**

- Tonight: Haochen freezes ES22 and ES46 (ES44 as the declared fallback) in a dated git commit, with an answer sheet listing which questions may be answered and from what sources. This happens before any test-specific building. 1 h.
- Draw the cs4 separation-section crop (compressor, flash, T-101) as a development case and run the generic drawing-to-base-case path on it against probe16_cs4_oracle.hsc. 5-7 h plus 2 HYSYS runs.
- Generalise for ES22's shape: total condenser, stage count and feed stage read from the drawing, PR binary, compressor/cooler specs from printed P/T only, and generic compressor/column CapEx rows with out-of-range values flagged. 8-12 h.
- ES22 from the drawing and workbook alone: D0, D1 and E1, then Morris plus BO over interstage pressure, column pressure, reflux and stages. Compare with the printed duties and reflux only afterwards. 6-8 h plus runs.
- Conversion reactor in D1 (user-typed conversion, liquid phase), shown first on a cs4 variant with R-101 as a conversion reactor. Development only. 6-10 h.
- Run ES46 from its drawing: recycle closure by rule, SRK, one column, two conversion reactions. 6-8 h plus runs. If the reactor path is not working by Friday night, switch to the pre-frozen fallback.
- Write the comparison sheets: the system's base case and Pareto points against the printed numbers, and the questions asked and answers given. 2-3 h.

**risks**

- ES22's drawing prints the answer (reflux, boil-up, duties). Reading anything beyond the feed and the distillate target as a specification would count as pre-feeding; use it only for comparison afterwards.
- 150 stages at reflux ~14 may converge slowly or fail at search points. Every evaluation is expensive, so budget the BO points and set column deadlines.
- Both compressors fall below the Turton range. Without a declared policy for unpriced units, CapEx stays null and the search refuses to start, as it does on cs4 today.
- ES46 is the schedule risk: a liquid-phase reactor, two reactions and a large benzene recycle are all new on a fresh case. Keep a frozen no-reaction fallback.

**decisions for haochen**

- Freeze ES22 plus ES46 as the two tests tonight, with ES44 declared beforehand as the fallback? Recommended: yes, in a dated commit before any test-specific code.
- Where may ES46's reactor conversion come from? Recommended: an outside source named in the answer sheet before the run, never the drawing's own stream table.
- Second oracle: an examined case (ES29) or cs4 plus a cropped cs4 separation-section drawing? Recommended: cs4 plus the crop, because ES29 costs 2.5-5 days and has two columns.

## native_search

Yes, it can be done, and the existing parts are enough. Write one new module of about 500 lines, sketch2sim\optim\run_search.py. It should do what m2_driver._run_paid (m2_driver.py:1169-1689) already does, minus the custody checks: read a D1 folder, build the plan and physical inputs, copy base.hsc into the run folder, open a session, then call e1.Evaluator, monitor.guarded_search and engine run_search, followed by pareto_run. It must not import m2_run3/4/6_evidence, m2_first_e1_point, m2_invocation's first_only machinery or the tools\hysys_probes hosts.

The one hard blocker is CapEx. The engine stops with ObjectiveMissing while capex_MUSD is null, at loop.py:1303-1311 and again on every converged row at 231-238. Closing CapEx is the critical path. The launcher can be built alongside it.

One evaluation took 45.8 s, including the HYSYS start. Converged points should take about 15-50 s each, so 150 evaluations need about 1-2.5 h of machine time. Set a 4 h wall deadline.

The launcher serves a new case only when D1 can produce a gated base folder and a variables.json with bounds for it. Today D1 does that for cs4 only.


**findings**

- m2_driver.py:1949-1959: command() raises MissingSource whenever standin is None, and has no CLI option that lifts this. Do not change it. Use a new module. The tools\hysys_probes\hysys_cs4_m2_search.py wrapper is only 12 lines around it.
- m2_driver.py:340-351: _admit refuses a native Run 6 base without the registered owner receipt. m2_first_e1_point.py:29-38 pins C:\work\S2S_codex_work run-6 reports and a fixture SHA. Replace both with a plain D1-folder admission: hash base.hsc, read d1_record.json and spec_manifest.json, require gate_record status ok.
- Call sequence copied from m2_driver.py:1178-1209 and 1450-1685: reconstruct_d1_plan, then metrics_engine.plan_from_manifest and MetricsEngine, then _science_reads, then monitor.error_exit, then the session with FirstPaidStart, then e1.Evaluator (needs lookup=specification_exec.case_lookup, plan.gate_inputs, bed areas, void fractions, reference flow, search/reporting COM settings), then monitor.guarded_search(run_search, spec=SearchSpec.from_variables, optimizer_settings, SearchRecord, missing).
- Blocker: loop.py:1303-1311 refuses any gap that missing_by_objective names, and loop.py:231-238 stops on a null capex_MUSD for a converged row. engine\config.py:85-93 fixes the objective set to capex, opex and co2e. First E1: CapEx null, 15 of 16 purchases with a gap, 19 reasons, 13 of them governing pressure (code_evaluation.md:187-192).
- tests\optim\fixtures\cs4_inputs\variables.json has no bounds and no initial values (8 continuous variables plus T101_N), so variables.check_ready_for_search (m2_driver.py:924) would refuse it. runs\cs4_full_study\variables.json has bounds Haochen approved for 9 variables. Its quench variable and the condenser link on T101_P need cs4_study_controls, which E1 never applies (only scenario_evidence.py imports it).
- Gotchas for the run folder: metrics_engine.py:84 switches to the full-study engine when run_name is 'cs4_full_study'. evaluator.py:1801-1821 needs 'capex_inputs' in the frozen settings and a matching costing_manifest_sha256. metrics_engine.py:1594 needs d0.run_name 'm1_cs4'.
- Timing: the first E1 took 45.76 s for one evaluation including the HYSYS start (M1_RUN_PLAN.md:1142). A failed column point takes 7.6 s at cap 1000 and 79 s at cap 10,000 (M1_RUN_PLAN.md:40). The earlier estimate for 400 rows was 1.8-5.9 h (diagram_parts.md:128), so 150 rows is about 0.7-2.2 h plus F1 checks.
- Base row: Run 6 is stage-2 infeasible at 655.003 and 655.0006 C against the 655 C bed limits (M1_RUN_PLAN.md:1144-1147). The R101_V bounds in the full-study file are only +/-2 % (variables.json:154-181). Settings: solve_budget 400 and morris_r 10. Set 150 and 3-4 in a new workbook.

**fastest path**

- CapEx closure, the critical path, in its own session: apply one stated general rule per gap (governing pressure = highest connected stream pressure; drum size from residence time; column diameter by flooding from vapour reads; out-of-range sizes extrapolated and flagged). 6-10 h.
- Launcher sketch2sim\optim\run_search.py, in parallel: admit_d1_folder(); physical inputs from d1_record and the plan (recycle settings, column cap 1000/10000, bed area pi/4 D^2, void fractions, S1 reference flow); then Evaluator and guarded_search; exit codes from monitor. 4-6 h.
- Inputs: a search variables.json from the full-study bounds, dropping quench and holding T101_P, so 7 plain writes. Make a new workbook through C0 with solve_budget 150 and morris_r 4. Base: Run 6, runs\m1_cs4\d1\20261130T202437Z-d2037d. 1 h.
- Stand-in test: drive the same launcher with tests\optim\fake_hysys.FakeHysys through dispatch and processes injection, end to end including F1/F2 via pareto_run. 1-2 h.
- Native smoke run on the HYSYS laptop: solve_budget 5, wall deadline 20 min. Start check first, work on a copy of the base, protected-file hashes checked before and after, a marker note in the shared notes folder. 1 h including the fixes after first contact.
- Full native run of 150 evaluations under a 4 h deadline, then pareto_run F1/F2 on the real ledger. 2-4 h machine time, mostly unattended.
- A new case uses the same command with a different D1 folder, variables.json and workbook. This only works once D1 and E2 cover that case's units, which is outside this path.

**risks**

- CapEx may stay null on some purchases (C-101 below its curve, tray loads). Each gap blocks the whole search, because the engine refuses any null objective.
- The base sits on the 655 C limits and the reactor-volume bounds are narrow, so many points may come out infeasible or the front may be thin. Check the feasible share after the smoke run.
- First native contact has always needed fixes (runs 3-6 and the first E1). Budget a second smoke run and keep a full day of margin before Monday.
- Two sessions sharing the one HYSYS laptop: only one run may hold HYSYS at a time. The start check refuses to start a second one but does not queue it.

**decisions for haochen**

- May a launcher that has been reviewed once be started by a Claude session itself under the light gate (start check, deadline, copy of the base, marker note), with no per-run signed host? Recommended: yes.
- Which base should the first search start from: Run 6 with 7 plain variables, or Run 2a's full-study base with quench and the linked condenser? Recommended: Run 6 now, Run 2a after the presentation.
- Should CapEx close with stated general rules (highest connected pressure; out-of-range sizes extrapolated and flagged in the paper) instead of a decision per purchase? Recommended: yes.
