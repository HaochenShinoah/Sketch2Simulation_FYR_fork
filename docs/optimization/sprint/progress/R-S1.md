# R-S1 progress: the general steps (reaction step, recycle step)

## RESUME (a fresh session, under any account, starts here)

State at the last update (Wed 2 December, about 06:30 UTC): **machine A. Brief received (`BRIEF_R-S1_steps.md` and amendment 10 at `d29c419` of `origin/sprint/dec7`). Step 0 complete. Now: task 1 (the map table and the first-volume rule), then the preparation of task 3 (P1, the fork re-run: command, census, 45-minute deadline, one review agent); P1 starts in R-S1's HYSYS turn on machine A, after B-S1's probe 20 (B-S1 tells R-S1), at the latest by 12:15; task 2 on stand-ins around it; task 4 if a turn is left. No HYSYS run is open. No run folder yet.**

1. Where: machine A, worktree folder `C:\work\Sketch2Simulation_FYR_fork\.claude\worktrees\r-s1-steps-90ab16`, local branch `claude/r-s1-steps-90ab16`, remote branch `sprint/r-s1-steps`; push only with `git push origin HEAD:sprint/r-s1-steps`. On machine C (from Wed 14:30) the folder is `C:\work\wt_r-s1`; the first session there makes it from machine C's main checkout: `git fetch`, then `git worktree add C:\work\wt_r-s1 -b sprint/r-s1-steps origin/sprint/r-s1-steps`. First, in the folder: `git fetch`; `git status` (clean); `git pull --ff-only`.
2. Python: always `C:\work\Sketch2Simulation_FYR_fork\.venv\Scripts\python.exe`; outside the main checkout every python command runs as `$env:PYTHONPATH = '<your folder>'; <command>` in one command line (RULES.md section 6). Drivers write `sketch2sim.__file__` and their folder's commit into their record at their start.
3. Read, at the head of `origin/sprint/dec7` (`git show origin/sprint/dec7:docs/optimization/sprint/<path>`): `RULES.md` in full, `briefs/BRIEF_R-S1_steps.md`, amendment 10 of `briefs/AMENDMENTS.md`, then the brief's section 2 list (`STRUCTURE.md` sections 2, 3.1, 4.2, 4.4, 4.6, 6.1, 7, 8, 10; `ACCEPTANCE.md` B2 and section 4; `PARTS.md` rows P1, P3, P7, P9; `TIMELINE.md`; `USER_SHEET.md` 2.2 and 3). Then this note: "Next step", "Decisions received" (newest first), "Tries", "Knowledge used", "Requests to other streams", the map ("Task 1").
4. Never read: `.env`; anything under `C:\work\test sets`; a folder `C:\work\S2S_handover_*`; the files of the shared notes folder of this group of sessions (rule 15); Claude's auto-memory; a sprint file at an older commit; of FREEZE.md anything but what rule 15 allows; a test's run folder.
5. HYSYS only under the light gate (RULES.md section 5), marker `logs\notes_A\HYSYS_IN_USE_R-S1.md` on machine A (`logs\notes_C\...` on C). After R-S1's own HYSYS use on machine A: write "HYSYS slot free since HH:MM" at the top of this note and tell the advising session in one line. No stream starts HYSYS on machine A from Wed 13:00 to 15:00.
6. Stop on machine A at about Wed 13:00: no HYSYS running, everything pushed, this block with the run folders and the SHA-256 of their files (for Haochen's copies to machine C).

## Working folder and branch

- Machine A until about Wed 2 December 13:00 (the account changes at about 13:10): `C:\work\Sketch2Simulation_FYR_fork\.claude\worktrees\r-s1-steps-90ab16`, local branch `claude/r-s1-steps-90ab16`, cut at `0a39ad4`; remote branch `sprint/r-s1-steps`.
- Machine C from Wed 14:30: `C:\work\wt_r-s1` (new; RULES.md section 6). Machine B from Fri 20:00: R-S1's steps run inside the whole-cs4 runs that B-S1 starts; R-S1 starts no HYSYS there.
- Run folders (RULES.md section 4): `runs\cs4_r-s1_*` (A), `runs\new_r-s1_*` (B, unused), `runs\c_r-s1_*` (C), each under `C:\work\Sketch2Simulation_FYR_fork`.
- Test files of R-S1 (named here as RULES.md section 4 asks): `tests\optim\test_reaction_step.py`, `tests\optim\test_recycle_step.py`, `tests\optim\r_s1_helpers.py`; for task 2b the pinning lines of `tests\optim\test_completion_exec.py` and `tests\optim\test_completion_run.py`.

## Done

| Step | What | Tests | Commit |
|---|---|---|---|
| 0 | Branch cut at `0a39ad4`; this note with the RESUME block. | none (no code) | `d2b6219` |
| P1 to P4 | Preparation before the brief, reading only: what was read; the map of D1's steps (a) to (d); a proposed interface (superseded where the brief and STRUCTURE.md name things); the fork command (not run). Sections "Preparation 1" to "Preparation 4" below. | none (no code) | `537470c`, `79cb599`, `8c8c5fb`, `73e8791` |
| 0b | The brief recorded under "Decisions received"; the sections "Tries", "Knowledge used" and "Proposed PARTS lines" added. | none (no code) | (this commit) |

## Next step

1. Task 1: the map as one table row per typed step of D1, with the registry ids in call order; which way of `BED_SET_HANDLES` run 6 used; how D1 treated the law's read-back after `EndBasisChange`, `rate_basis` and the void fraction; the first-volume rule (STRUCTURE.md section 8, open point 10). Commit, push; the advising session confirms the rule.
2. Task 3, preparation: the exact command sequence (environment, census before and after, 45-minute deadline that ends only the pipeline's process tree, the protected hashes, the marker), reviewed by one review agent. Then wait for B-S1's word that probe 20 has ended (or no marker and both waiting: R-S1 first); start at the latest by 12:15; a run that cannot end by 13:00 does not start.
3. Task 2 on stand-ins around the run (`reaction_step.py`, `step_defaults.csv`, tests); the function signatures in this note by 13:00 for B-S1.
4. Task 4 (probe 22, D0 on the P1 build with the hand block) only if a HYSYS turn is left before 13:00.

## HYSYS runs

None.

## Decisions received

- **Wed 2 Dec, about 06:10, the advising session's message (the brief).** The brief and amendment 10 are on `origin/sprint/dec7` (`d29c419`). Read RULES.md, the brief, amendment 10 and the brief's section 2 list, and record them here. The folder stays this worktree. Step 0 lacked the sections "Tries" and "Knowledge used": added. Run folders `runs\cs4_r-s1_*` (A), `runs\c_r-s1_*` (C). Order: task 1 first; then prepare task 3 at once (the exact command with its environment, the process census, the 45-minute deadline, one review agent); start P1 in R-S1's HYSYS turn on machine A (after B-S1's probe 20, or first when both wait), at the latest by 12:15, from the main checkout; task 2 on stand-ins around it; task 4 if a turn is left; a run that cannot end by 13:00 does not start. Not to start: any model call other than task 3's; a second fork run on cs4; task 5 or later on machine A. Python outside the main checkout with `PYTHONPATH` set in the same command line; drivers record `sketch2sim.__file__` and their folder's commit. Stop at about 13:00 with no HYSYS running, everything pushed and the RESUME block holding the run folders and their SHA-256. HYSYS order on machine A this morning: A-S1 (search, until about 07:45), A-S3 (test H1), B-S1 (probe 20), then R-S1. B-S1 (session `local_8ebf9448-2854-4315-8d3c-5b2ef44a2c23`) says when probe 20 has ended; if nothing comes and no marker stands in `logs\notes_A`, ask the advising session in one line before starting HYSYS. After R-S1's HYSYS use: "HYSYS slot free since HH:MM" at the top of this note, and one line to the advising session. The plan of 2 December was approved by Haochen at about 03:37, with leave to start building (amendment 10.1).
- **What the documents at `d29c419` settle for R-S1** (RULES.md section 4 and rules 21 and 22; the brief; STRUCTURE.md sections 4.6, 6.1, 7, 8, 10; USER_SHEET.md 2.2): R-S1 owns `reaction_step.py`, `recycle_step.py`, `step_defaults.csv`, the drivers of probes 22 to 24 (each frozen once run) with their results, the three test files above, and in `completion_exec.py` only the three string tables. Parts: P1 (fork re-run), P3 (D0 on whole cs4: bench half with the hand block, chain half from the basis agent's block), P7 (reaction step), P9 (recycle step). Every write of a step goes through B-S1's door: values through `write_held`, a step's verified call sequence through `logged_block`, in which the step calls `block.call(label, fn, record)`; the steps hold no write of their own. The steps import neither `specification.py`, `specification_exec.py` nor `reactor.py`, hold no cs4 token (comments and docstrings included) and read only what the caller passes (the D0 record, `reactions.json`, the parameters). `reactions.json` (`s2s-reactions-1`) holds `design_basis.Reaction` objects with the printed units and a list of `limits` (temperature or pressure, max or min, at a unit); its reader `read_reactions` is R-S1's. The basis agent fixes the number of beds through D0's closed list; the builder agent chooses per bed the first `volume_m3`, `diameter_m`, `pressure_drop_kPa`, `segments` and `trial_budget`; a parameter it leaves out keeps HYSYS's own value, read and logged (`keep_hysys_default`). The step records are `steps/<n>_reaction.json` and `steps/<n>_recycle.json` with the fields of STRUCTURE.md 4.6. This settles open points 1 to 5 of "Preparation 3"; point 6 is rule 21.
- 2 December, about 03:50 (the start message): R-S1 is a new build stream; until the brief, step 0 and four preparation items, reading only.

## Tries

Every started HYSYS run, and every model call R-S1 makes, gets a row. After a failed try: one cause from the record, one change, one run (brief, section 5, "The pace").

| Try | Date (UTC) | Part | Commit | Case copy SHA-256 | Cause | Change | Outcome |
|---|---|---|---|---|---|---|---|

Model calls made by R-S1 so far: 0.

## Knowledge used

What R-S1 has had in context that bears on cs4, so that a reviewer can judge the general code (KNOWLEDGE_FLOW.md, item 10; RULES.md rules 19 and 22):

1. At this session's start (Wed 2 Dec, about 03:50) the Claude app placed the index of Claude's auto-memory for this repository in the context, as KNOWLEDGE_FLOW.md item 10 describes. R-S1 did not open the memory files. The index named cs4 choices and results of November (the package, the bed arrangement, the textbook problem of the rate law, a range of column stage counts, a drum pressure, a tray efficiency). The index placed again at about 06:10 no longer named them.
2. For the map (preparation items 1 and 2, and task 1) R-S1 read bench code and records that hold cs4 values: `specification.py`, `specification_exec.py`, `reactor.py`, `spec_manifest.py`, probe 16's sizing functions in `tools/hysys_probes/hysys_cs4_srk_beds_oracle.py`, and registry entries that record cs4 results. So R-S1 knows cs4's bed arrangement, its package, the form and order sum of its rate law, its bed-exit limit and the probe's bed geometry.
3. Use: none of these values goes into `reaction_step.py`, `recycle_step.py`, `step_defaults.csv` or a text an agent reads (rule 22). Each row of `step_defaults.csv` names a handbook (book, table, page) or "operational limit" with its reason; the first-volume rule uses only the user's kinetics, the D0 record and values read from HYSYS. Test (b) of the brief checks the tokens.
4. No value of a test case has been seen.

## Proposed PARTS lines

None yet.

## Requests to other streams

None yet. Expected (brief section 6): to B-S1, the `logged_block` interface, the door's hold and release, and who writes `steps/<n>_*.json` (B-S1's `writer.py` at `fdef7da` has no `logged_block` yet); to B-S2, the use of `read_reactions` and the bed names in the basis block; to P-S1, the token file `tools/paper/no_cs4_tokens.txt`.

## Questions for Haochen

None.

## Preparation 1: what was read (2 December, about 03:55 to 04:00; at commit `0a39ad4`)

Reading only: no HYSYS, no live model call, no code written. No test value was seen.

- D1: `sketch2sim/optim/specification.py` (the planner `plan_d1` 2529, the member table `MEMBERS` 553, the step classes 1711 to 1931, `_unit_writes` 2237, `_bed_plans` 2879, `_blocks` 2969, `hysys_law` 1071, `reactor_check` 3340, the named defaults 194 to 454); `specification_exec.py` (the steps of `_Run` 533 to 1163, `wait_quiescent` 1166, `build_reaction_set` 1195, `_after_end` 1344, `_first_release_law` 1485, `run_d1` 2163, `_finish` 2452, `_read_oracle` 2601, the run-6 conditioning 1953 to 2161); `spec_manifest.py` (`Bed` 619, `Reactor` 641, `Recycle` 836, `ReactionSet` 930, `closure_order` 1783, `BED_SPEC_KEYS` 295, `ORACLE_RECORD_PATH` 349); `reactor.py` (the law, the bed, `solve_bed` 793, the sizing functions 899 to 1125, `close_recycle` 1136); `register.py` (classes, triggers, `kinetics_entry_id` 138).
- D0: `completion.py` (the closed list of substitutions 1500: a conversion reactor becomes one PFR, 1450, or two beds with a cold-shot mixer, 1372); `completion_exec.py` (`change_basis` 1171, `build_structure` 1414: the beds and the recycles D0 builds); `completion_run.py` (`run_d0`'s steps, `check_arguments` 537).
- `sketch2sim/optim/hysys/session.py`: `open` 594, `hold` 614, `release` 620, `save_as` 637, `deadline` 651, `restart` 711.
- `docs/optimization/sprint/FACTS.md` at `0a39ad4`, its sections `capex_and_objectives`, `base_case_for_tests`, `four_agents`, `native_search` (not `simple_test_cases`). **It holds no call list for reaction sets, kinetic reactors and recycles.** What it says on them: line 74 (the verified writes of streams, heaters, coolers, pumps, compressors, vessels, tees and columns only), line 75 (`RecycleConvergence` 0 to 3 is a usable signal), line 94 (a recycle's closure order and tear estimates have no rule yet; with one recycle, close it last from its open-loop estimate). The verified calls are in the registry `sketch2sim/optim/hysys/hysys_com_facts.json` (678 entries: 449 verified, 107 negative, 122 type library only) and in D1's member table `specification.MEMBERS` (178 rows, each naming its registry entry). If the advising session meant another list, it names the file and R-S1 reads it.
- For item 3's alignment (reading only): probe 16's trial sizing in `tools/hysys_probes/hysys_cs4_srk_beds_oracle.py` (frozen; `length_at` 3586, `tune_bed` 3619, `tune_both` 3713, `bracket_for` 3793, `close_recycles` 3815, `part6` 3867); `docs/optimization/sprint/ANSWERS_FORMAT.md` (it has no block for kinetics); `design_basis.py` (`Kinetics` 425, `Reaction` 492); B-S1's writer at `origin/sprint/b-s1-spec-loop` (`spec_loop/writer.py`: `write_held`, `Proposal`).

What the registry says about the calls the two general steps need (ids as the registry writes them):

- Reaction set and kinetic reaction: `reaction_package_manager.ReactionSets.Add.call`, `Reactions.Add.call` (type strings that work: `kineticrxn`, `conversionrxn`, `simpleraterxn`, `equilibriumrxn`; `kinetic`, `Kinetic`, `Conversion` raise E_FAIL: `.call.2` negative), `kinetic_reaction.Reactants.Add.call`, the puts and gets of `ReactantStoichCoefValue`, `ComponentForwardOrderValue`, `ComponentReverseOrderValue`, `Basis` (2 partial pressure, 3 concentration; 3 is the default), `BasisUnits`, `RateUnits`, the six Arrhenius members, `ReactionPhase`, `reaction_set.ActiveReactions.Add.call`, `reaction_set.AssociateFluidPackage.call`, `basis_manager.StartBasisChange.call` and `EndBasisChange.call`: all verified, as one sequence, but only on cs4's cases (probes P10, P11, P14, P16; D1's runs R3, R4, R6). P10: with only A, E and A' = 0 written the plug-flow reactor did not solve; it solved once beta' and E' were written too, so the reverse terms are always written.
- Plug-flow reactor: `pfr.ReactionSet.put` verified on new beds (`.put.3`, P16) and on D0's beds under the hold through the `ReactionSets.Add` handle (`.put.4`, R4); negative on a reactor whose set had been removed and re-created under the same name (`.put.2`, P18/P19): a general step uses a new set name and the `Add` handle. `pfr.TubeLengthValue.put` under the hold verified: V = pi/4 D^2 L N reads back exactly after the release and is monotone in L; a length of 0 or below is accepted silently and leaves the product unknown (`.put.3` negative). `pfr.NumberOfTubes.get` reads 1 by default (no put was ever executed). `pfr.NumberOfSegments.put` verified only with the solver running (P13); under the hold untested. `pfr.TubeDiameterValue.put`, `pfr.PressureDropValue.put` verified.
- Recycle: `recycle.IsIgnored.put` True and False verified (True: the estimate acts as a fixed feed, `RecycleConvergence` reads 2; False closes the loop at the next release); `recycle.RecycleConvergence.get` 0 Unconverged, 1 Converged, 2 Ignored, 3 MaxIterations; `MaximumIterationsValue.put` and the six sensitivity puts under the hold verified; `IterationNumberValue.get` verified.

## Preparation 2: the map of D1's typed steps (at commit `0a39ad4`)

Line numbers are those of `0a39ad4`. "spec" is `sketch2sim/optim/specification.py`, "exec" is `specification_exec.py`, "manifest" is `spec_manifest.py`, "d0x" is `completion_exec.py`. A cs4 number is named by its place, never copied.

How D1 runs, in one line: `plan_d1` (spec 2529) turns the manifest, D0's record and the design basis into blocks (`_blocks`, spec 2969), each run under one deadline of `D1Timeouts` (spec 1958); `run_d1` (exec 2163) runs them in this order: `read_start`, `tags`, `segments`, `reaction_set` (hold, then the build), `writes` (still held; the bed writes are here), `release` ("open loop"), `column_startup`, `final_specs`, `recycle_settings` (hold), then `close:<id>` and `column:<id>` for each recycle; then the gate, the save of `base.hsc`, the reactor check and the match report against the oracle (`_finish`, exec 2452).

### (a) The reaction set from the kinetics

- Functions: the plan's part in `plan_d1` (spec 2600 to 2624) and `_blocks` (spec 3204 to 3220, block `reaction_set` = `Hold()`, `BuildReactionSet`); the conversion `hysys_law` (spec 1071, record `HysysLaw` 1015); the COM part `build_reaction_set` (exec 1195), `_after_end` (exec 1344), and in run 3's profile `_first_release_law` (exec 1485) after the first release. Step 1's reads before it (spec 3009 to 3030).
- COM order (`REACTION_SET_CALLS`, spec 378): [step 1, solver free: the package's sets and the case's sets read empty, the reaction's name absent from `Reactions.Names`] → hold → `BasisManager`, `ReactionPackageManager`, `FluidPackages.Item(0)` → `StartBasisChange` → `rpm.ReactionSets.Add(set)` (the handle is kept) → `rpm.Reactions.Add(reaction, "kineticrxn")` → `Reactants.Add` per reactant, the base component first → put and read back `ReactantStoichCoefValue`, `ComponentForwardOrderValue`, `ComponentReverseOrderValue` (vectors in the reactants' order) → `ActiveReactions.Add(reaction)`, `ActiveReactions.Names` read → the orders read again and written again if the activation changed them → `Basis` put and read → `BasisUnits`, `RateUnits` read and compared with the units A is written in → the six Arrhenius members (A, E, beta, A', E', beta'), each read back → `ReactionPhase` put → `AssociateFluidPackage(package)` → `EndBasisChange` → still held: the package's and the case's set names, then the law read again through the `Add` handle and through a fresh `Reactions.Item`, compared with what was written → [after the first release, run 3's profile] the active reaction, the law and each bed's set read again by fresh handles.
- Inputs: the manifest's `reaction_sets` (manifest 930: one name, its reactions, its fluid package); the design basis's `Reaction` (stoichiometry, base component, `type` kinetic, `Kinetics`: orders, the nominal parameter set with `k0` and `E_over_R` in their units); the rate basis (`HYSYS_RATE_BASIS`, spec 222, a module constant); D0's component order; the registry (each use verified before the plan is accepted, `check_members`).
- General: the call order, verified on HYSYS as one sequence; the conversion of a power law to HYSYS's values on either basis (A = k0 on the concentration basis; A = k0 / R^n with beta = -n on the partial-pressure basis; E = (E/R) x R; the reverse terms A' = 0, E' = E, beta' = 0, which P10 found needed); every write read back; the law read again after `EndBasisChange`; the check of `BasisUnits` and `RateUnits` before A is written.
- cs4-only: one set of one reaction (spec 2603); only an order sum the table `K0_UNITS` holds, cs4's (spec 251), and a nominal set of exactly `k0` and `E_over_R` (spec 1088); the rate basis is a constant copied from the oracle's record (spec 222), not a choice made for the case; the phase always vapour (spec 256); the species closed to the four of `FORMULAS` (spec 305, used by the gate's molecular weights); run 3's profile (spec 2710 to 2732): `run_name` `m1_cs4`, the case, set and reaction names of `_RUN3_REACTION` (spec 542), the bed names of `_RUN3_BEDS` (spec 543), the unit `R-101`, the concentration basis, the package `SRK`, the reaction renamed to the oracle's measured name (spec 2732); the deferral of held reads (`_after_end` with `CS4_PARTIAL_STOICH_VERSION`, `_held_stoichiometry` exec 1324); the use qualifiers `@completed_srk` and `@srk_held` (registry conditions met only on cs4's completed SRK case). D0 refuses any case whose package already holds a reaction set (d0x 1243 to 1251), so the step always starts from no set.

### (b) The set attached to the plug-flow reactors

- Functions: `_unit_writes`, its reactor branch (spec 2247 to 2297), appends `BedSet(bed, set, handle)` after each bed's geometry, in the reactor's turn of `solve_order`, in block `writes` under the hold that the reaction-set block took (`REACTION_SET_FIRST`, spec 438); the handle is `add_handle` in run 3's profile, else `BED_SET_HANDLE` (spec 447, `item_after_end`) (spec 2733). COM part `bed_set` (exec 818).
- COM order: the set's handle (the one `ReactionSets.Add` returned, or `rpm.ReactionSets.Item(set)` after `EndBasisChange`) → `Operations.Item(bed)` → `ReactionSet = handle` (held) → `ReactionSet` read → its `name` read and compared → [after the first release, run 3's profile] each bed's set read again by a fresh lookup (exec 1600 to 1619).
- Inputs: the manifest's reactor unit with its beds' HYSYS names (manifest 641, 619); the objects D0 built in its place (`d0.substituted`); the set's name.
- General: attach by the `Add` handle under the hold; read back by name; read again by fresh handles after the release.
- cs4-only: the reactor must be one that D0 replaced by beds (manifest `Reactor` with `beds`; D0's closed list, `completion.py` 1500: a conversion reactor becomes one PFR, or two beds with a cold-shot mixer); only the adiabatic mode (manifest `MODES` 262); the verified attachments are on cs4's beds only (registry `pfr.ReactionSet.put.3` P16, `.put.4` R4), and a set re-created under an old name failed (`.put.2` negative).

### (c) The beds sized

- Functions: per bed in `_unit_writes` (spec 2258 to 2295): `Write` of `PressureDropValue` (kPa), `Write` of `TubeDiameterValue` (m), `BedGeometry(bed, volume, diameter)`; a `Segments` step per bed in block `segments` (spec 3142 to 3149), before the hold; step 1 checks `VoidFraction` against the manifest and records `NumberOfSegments` (spec 3050 to 3069). COM parts `segments` (exec 738) and `bed_geometry` (exec 782).
- COM order: [solver free, block `segments`] only where step 1 read another count: `NumberOfSegments` put, `wait_quiescent`, read back → [held, block `writes`] `PressureDropValue` put and read back → `TubeDiameterValue` put and read back → `NumberOfTubes` read (a whole number of at least 1) → `TubeLengthValue = V / (pi/4 D^2 N)` put and read back. The volume is written once; D1 never tunes it.
- Inputs: each bed's five specs (`BED_SPEC_KEYS`, manifest 295: `PressureDrop` in kPa, `segments`, `diameter` in m, `void_fraction`, `volume` in m3); D0's operations (each bed's one feed and one product).
- General: the volume carried by the tube length at a fixed diameter and tube count (registry: V reads back exactly after the release, monotone in L); the geometry written under the hold; units other than kPa, m and m3 refused.
- cs4-only: every bed value is the cs4 manifest's, copied by hand from the oracle's record; the trial sizing that found the volumes ran only in probe 16 (frozen; `tools/hysys_probes/hysys_cs4_srk_beds_oracle.py`: in the open loop each bed's length tuned by bracketed regula falsi (Illinois) on its exit temperature minus the cs4 limit (`tune_bed` 3619, one point = hold, write the length, release, follow the column, read the exit, `length_at` 3586), the first bracket from the desk module's length for that limit, widened a few per cent (`bracket_for` 3793); after the closures both lengths together by Broyden's method (`tune_both` 3713), with a bed-by-bed sweep as fallback; a point whose recycles do not all read 1 is unusable). The desk sizing in `reactor.py` (`volume_for_conversion` 1012, `volume_for_outlet_temperature` 1054, `size_beds_to_temperature` 1088) and the reactor check (spec 3340) rest on `NIST_WEBBOOK` (reactor.py 328), heat data for cs4's four species only, a selection that RULES.md rule 19 does not allow for another case.

### (d) The recycles activated

- Functions: D0 inserts them (`build_structure`, d0x 1414): under D0's structural hold the estimate stream is added and put on the destination's port in the tear's place, `Operations.Add(name, "recycle")`, `FeedStream` = the tear, `ProductStream` = the estimate, then `IsIgnored = True` and read back; the estimate stays empty (`d0_estimate_writes`, d0x 1299). D1: step 1 reads (spec 3032 to 3049); the tear estimates in step 5 (spec 3173 to 3199); block `recycle_settings` (spec 3241 to 3269); per recycle in closure order the blocks `close:<id>` and `column:<id>` (spec 3270 to 3295). COM parts `write` (exec 658), `release` (exec 569), `wait_quiescent` (exec 1166), `column_test` (exec 1057), `recycle_test` (exec 1094).
- COM order: [step 1] `IsIgnored` reads True, `RecycleConvergence` reads 2 (Ignored) → [held, block `writes`] each estimate stream's T, P, molar flow and composition written and read back → open-loop release and quiescence, the column brought to convergence → [block `recycle_settings`] hold, the six sensitivities and `MaximumIterationsValue`, each put and read back → [block `close:<id>`, held for the first, a new hold for each later one] `IsIgnored = False` put and read back → release → `wait_quiescent` (`IsSolving` false and the column's `SolvingStatus` false, then two equal snapshots of `IsSolving`, `SolvingStatus`, `CfsConverged` and every recycle's `RecycleConvergence`) → [block `column:<id>`] the column test (one `cf.Run()` if it fails) → `RecycleConvergence` must read 1, else the protocol stops (`_ProtocolStop`) and the gate labels the failure.
- Inputs: the manifest's `Recycle` units (`tear_stream`, `max_iterations`, manifest 836); `solve_order`'s `close:<id>` items (`closure_order`, manifest 1783); D0's record of the recycles (HYSYS name, tear, inlet, estimate) and of the tears (T, P, flow, composition).
- General: one recycle at a time, in a given order; the estimates written before the open-loop release; `IsIgnored = False` under the hold, one release, the quiescence wait, then `RecycleConvergence`; the codes 0 to 3; a failure stops the chain with its label, no error exit.
- cs4-only: the closure order and every tear estimate are the cs4 manifest's, copied from the oracle; the sensitivities are a constant copied from probe 11 (`BASE_CASE_SENSITIVITY`, spec 270); the quiescence wait and every `column:<id>` block assume exactly one column (`status_snapshot` reads the plan's column, exec 597; D1 refuses any other count, spec 2657); run 6's profile requires the closure order `RCY-1` then `RCY-2` (spec 2700 to 2705, exec 2211 to 2223) and then conditions the case by moving one feed heater's temperature away and back, with the oracle's roster (exec 1996 to 2161; its values at exec 2016, 2026, 2133, 2134, 2590, 2592); D1 always reads the oracle's record (manifest 349, `_read_oracle` exec 2601) for the match report.

### Outside (a) to (d), D1 is cs4-only in these places too

One column (spec 2657); the type names of `KIND_OF_TYPE` (spec 344: no valve); the four species of `FORMULAS` (spec 305); `COLUMN_RETRIES` 0 (spec 259); the oracle's record read at every call (exec 2601); the match report against the oracle (exec 2302); the D1 versions of runs 3 to 6 (spec 199 to 206).

## Preparation 3: the two general steps, proposed (nothing built; names follow STRUCTURE.md once it arrives)

Both steps carry no case name, no unit tag and no number of a case. They take their places (bed names, streams, recycle names) from D0's record. Every COM call goes through the chain's one logged door (STRUCTURE.md will name it; B-S1's `write_held` is the nearest thing today), each write read back, each block under a session deadline. Each step has a pure planner that refuses before HYSYS starts, and a COM part, as D1 has.

### The reaction step

Where it sits: after D0 has built the beds (the number of beds selects D0's substitution entry, so it is fixed before D0 runs) and after the open loop has solved once (recycles ignored, their estimates seeded by the recycle step), so the reactor's inlet is known.

Inputs:
- The kinetics, per reaction, from the user sheet: a label; the stoichiometry by HYSYS component name (reactants negative); the base component; the forward orders; the basis the law is written on (concentration or partial pressure); k0 with its unit; the activation energy (E, or E/R) with its unit; the temperature exponent (0 unless given); the phase; the volume the rate is per (bed or reactor); the sheet's line. Irreversible unless reverse terms are given; the reverse terms are written anyway (A' = 0, E' = E, beta' = 0: P10 needs them).
- The reactor's place, from D0's record: the beds in flow order with their inlet and outlet; the cold-shot stream when D0 built a mixer.
- The agent's choice, checked by code: the number of beds (one D0's closed list can build for this reactor: 1, or 2 with a cold shot) and a first volume per bed (m3, finite, above 0). Labelled fallback: 1 bed, first volume = the base component's molar flow into the reactor divided by the law's rate at the inlet as HYSYS reads it (the volume in which the inlet rate would use up the base component fed; computed from the user's law, no constant).
- The sizing target, one per reactor, from the user sheet: a maximum exit temperature of each bed (adiabatic exothermic beds) or a conversion of the base component over all beds; its tolerance.
- Parameters, each a DEFAULT with its source or HYSYS's own value read and kept: the tube diameter, the pressure drop per bed, the segment count, the trial budget per bed.

What the code does:
1. Plan, pure: the species are in D0's component order; the law converts (k0's unit must be the one its basis and order sum give, for any order sum; no change of basis unless asked); a new set name and new reaction names made from the reactor's unit id and the sheet's labels; every use found in the registry.
2. Read: the package, the components, the case's sets and reactions (the new names absent), each bed's tube count, void fraction and segment count.
3. Build the set in one basis change under the hold, in D1's verified order (map (a)), every write read back; after `EndBasisChange` the law read again through the `Add` handle and a fresh `Reactions.Item`.
4. Attach the set to every bed through the `Add` handle, under the same hold; read back by name.
5. Geometry under the hold: the pressure drop, the diameter, the length L0 = V0 / (pi/4 D^2 N); the segment count only where it differs, with the solver free.
6. Release; wait until every column and recycle of the case is quiet; read each bed's exit temperature and the base component's flows; read the law and each bed's set again by fresh handles.
7. Size by trial in the open loop: bed by bed in flow order for a temperature target, or one scale on all lengths for a conversion target; f(L) = reading(L) - target; a bracket from L0 by halving or doubling, then Illinois regula falsi to the tolerance; one trial = hold, write L, release, wait, read. A trial whose exit reads unknown is a failed point, recorded. The best point is written last.
8. Optional, once, after every recycle is closed: the same trial bed by bed in the closed loop, a point counted only when every recycle reads 1 (P16's rule).

Outputs: `reaction_step.json` in the run folder (the law as given, as written and as read back; every write with its read-back; every trial with L, V, exit temperature, conversion, known flags and seconds; the final geometry; met or not); each bed's volume as a base-case value with source "sized by trial" and the record's path.

How it fails: a refusal before HYSYS, every problem listed (a species outside the case, a unit that does not fit, a missing constant, an order on a product, a bed count D0 cannot build, a first volume of 0 or below, no target); the error exit, as D1's (a read-back that differs, a name the case already holds, the law reading otherwise after `EndBasisChange`, a COM error inside the basis change; the caller ends HYSYS); a timeout (the session kills its own HYSYS; the block is named); "not met", which is no error exit (no bracket within the budget, a target past full conversion, every exit unknown): the best point stays and the chain's acceptance by code decides (one more agent choice, or the stop record).

### The recycle step

Two calls: `seed`, before the first open-loop release, for all recycles; `close`, for one recycle.

Inputs:
- The recycle's place, from D0's record: its HYSYS name, its tear stream, its estimate stream.
- For `seed`: an estimate per tear (T, P, molar flow, composition) with its source: the builder agent's, checked by code (finite numbers, flow not below 0, fractions over the case's components summing to 1), or a labelled fallback rule (to be named with its book and page).
- For `close`: the iteration cap and the six sensitivities, each a DEFAULT with its source or HYSYS's own values read and kept; the retry rule (on MaxIterations, one more release with the cap doubled, once).
- What the wait watches, from D0's record: every column (`SolvingStatus`, `CfsConverged`), every recycle (`RecycleConvergence`), the loop's streams (`IsKnown`). No assumption of one column.

What the code does:
- `seed`: under one hold, each estimate stream's T, P, flow and composition written and read back; no release (the caller's open-loop release follows).
- `close`: `IsIgnored` reads True and the code reads 2 → hold → the settings written and read back → `IsIgnored = False`, read back → release under its deadline → wait (`IsSolving` false, then two equal snapshots of the watch) → read `RecycleConvergence`, `IterationNumberValue`, each column (one `cf.Run()` for a column not converged, as D1 does) and the loop's streams; on code 3 with the retry left: hold, the cap doubled, release, wait, read again.

Outputs: `recycle_<name>.json` (the estimate and its source, the settings, each write with its read-back, the release times, the codes, the iterations, the columns, the unknown streams); the status `converged`, `max_iterations`, `unconverged`, `timeout` or `error`.

How it fails: a refusal before HYSYS (a recycle D0's record does not hold, an estimate that fails its checks); the error exit on a read-back that differs or on `IsIgnored` False at the start; a timeout (the caller ends HYSYS); `max_iterations` and `unconverged` are results, not errors: the chain decides. The order of the closures is the caller's (checked as an order of D0's recycles); the step closes the one it is given.

### Open points for the brief (R-S1 cannot decide them)

1. The user sheet has no place for kinetics or a sizing target: ANSWERS_FORMAT.md's quantity classes have none, and that format freezes with the tag. Where do they live: a sheet of their own, or the design basis's `Kinetics` record (`design_basis.py` 425)?
2. Which agent makes the bed choice and the tear estimates, and when: the bed count has to be fixed before D0 runs.
3. The door: the reaction step needs method calls that return handles (`ReactionSets.Add`, `Reactions.Add`, `Reactants.Add`, `ActiveReactions.Add`, `AssociateFluidPackage`) inside one basis change, beside plain writes. Who owns the door, and may it take a basis-change block?
4. Each fallback rule (tube diameter, pressure drop per bed, iteration cap, sensitivities, tear estimate) needs a handbook source (rule 19), chosen without seeing a test (rule 18).
5. The files R-S1 would own: proposed `sketch2sim/optim/reaction_step.py`, `recycle_step.py`, `tests/optim/test_reaction_step.py`, `test_recycle_step.py` and `tests/optim/r_s1_helpers.py` (a subclass of `FakeHysys` modelling the basis manager, the reaction package manager, kinetic reactions, the PFR's members and recycles, with an exit temperature that rises with the length, so the trial search is tested without HYSYS).
6. On cs4, the bench: its run of the two steps is set beside D1's base and the oracle only in the bench report, never as an input (rule 4).

## Preparation 4: the fork's pipeline on `images/cs4.png` (found, not run)

Where it is: the package's entry point is `sketch2sim/pipeline.py` (`cli` 359, `main` 396; the console script `sketch2sim = "sketch2sim.pipeline:main"` in `pyproject.toml`); the README's section "How to run" gives `python -m sketch2sim.pipeline images/cs1.png`. Its options: the image (positional), `--log-dir` (default `logs`), `--output-dir` (default `outputs`), `--no-execute` (stop after the merged script, no HYSYS), `--text-only-extractor`, `--max-retries` (default 3). The optimization layer's run folder holds the fork's build under `fork/` (`run_folder.py` 52 to 55: `--log-dir` is `fork/logs`, `--output-dir` is `fork/outputs`), and D0 reads `fork/logs/step7_unit_view.json` and `fork/logs/step9_topology.json` (`completion_run.py` 432) and the built `.hsc` in `fork/outputs`.

The exact command, in the form in which B-S1's spec loop starts it as a child process (`origin/sprint/b-s1-spec-loop`, `spec_loop/__main__.py` 599 to 640: the two variables of its `PINNED_ENV`, line 119, set against the shell and `.env`; both are also the fork's defaults, `sketch2sim/config.py` 69 and 77). PowerShell, from the main checkout `C:\work\Sketch2Simulation_FYR_fork` (the fork's `config.py` loads `.env` from the working folder and from the checkout root: Haochen copies it; no session reads it), with no HYSYS running; `<run_name>` is a run folder of machine A, so it starts with `cs4_` (RULES.md section 4), and the brief names it:

```powershell
$env:S2S_HYSYS_KEEP_OPEN = "0"; $env:S2S_STRICT_CONNECTIONS = "1"
C:\work\Sketch2Simulation_FYR_fork\.venv\Scripts\python.exe -m sketch2sim.pipeline C:\work\Sketch2Simulation_FYR_fork\images\cs4.png --output-dir C:\work\Sketch2Simulation_FYR_fork\runs\<run_name>\fork\outputs --log-dir C:\work\Sketch2Simulation_FYR_fork\runs\<run_name>\fork\logs
```

What it does and needs: seven agents call the model through the OpenAI API (paid; the key file is needed), so it runs only on Haochen's word; with execution on, the generated script starts its own HYSYS (step 9 of the fork), so the light gate applies (no other HYSYS on the machine, the marker, a deadline). `--no-execute` stops before HYSYS (the merged script only, no `.hsc`). It writes `fork/outputs/<case name>_attemptN.hsc` with `_attemptN_topology.json`, the successful attempt copied to `fork/outputs/<case name>.hsc`, the scripts `hysys_*_*.py` and `hysys_combined_latest.py`, and `fork/logs/step*` with `llm_calls.jsonl`. The chain's own wrapper is B-S1's stage `fork` (`python -m sketch2sim.optim.spec_loop ... --stage fork`, with `--case`, `--image`, `--answers`, `--settings`, `--run-folder`, `--marker`, `--deadline-min`), which adds the process census, the deadline and the run folder's records; it is on B-S1's branch and reaches `sprint/dec7` at merge 1. The bare form of the README, `python -m sketch2sim.pipeline images/cs4.png`, writes to `logs\` and `outputs\` of the working folder instead.

## Resume prompt

```
You continue sprint work stream R-S1 on machine <A|B|C>, in the working folder that progress/R-S1.md names.
Read docs/optimization/sprint/RULES.md, briefs/BRIEF_R-S1_steps.md, briefs/AMENDMENTS.md and progress/R-S1.md in full (git show origin/sprint/dec7:<path> for the first three).
git fetch; stay on the branch that progress/R-S1.md names, in that folder (on machine A the local branch claude/r-s1-steps-90ab16); git pull --ff-only. Push only with git push origin HEAD:sprint/r-s1-steps.
Read the requests addressed to R-S1 in the other branches' progress notes.
Do the next step named in the RESUME block, editing only files R-S1 owns.
Commit and push after each step and update the note. HYSYS only under the light gate.
```
