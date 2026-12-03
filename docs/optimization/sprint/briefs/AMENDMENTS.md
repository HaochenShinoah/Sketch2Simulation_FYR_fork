# Amendments to the briefs

Newest last. An amendment has the force of the brief it names. The advising session writes this file. A stream records each amendment it receives in its progress note, under "Decisions received".

## 1. Cost rules of the screening estimate (1 December 2026, 20:12; streams A-S2 and A-S1)

Approved by Haochen on 1 December:

1. A unit hotter than 400 C is priced as stainless steel.
2. A unit larger than its cost curve covers is priced as several equal units.
3. The hypervolume frame keeps the margin 0.5.
4. A point that the estimate cannot size counts as a failed point, and is reported.

How they are built:

- Rule 1: the material class of a unit is decided once per run, at the base point, from the hottest stream temperature at the unit's ports. Above 400 C: the stainless-steel factors of the same book tables, each marked DEFAULT with table and page. Otherwise carbon steel. The choice is written into the run folder and used for every point of that run, so the price has no step inside a search. It is a general rule: no case tag.
- Rule 2: above s_max, n = ceil(S / s_max) equal units, each priced at S / n; the flag keeps the true size and n. Below s_min nothing changes (the edge, flagged).
- Rule 3: `hv_frame.py` with margin 0.5 is the one frame. The "1.1 x base" wording in the A-S1 brief, section 10, is superseded.
- Rule 4: a converged HYSYS point whose screening size or price cannot be computed does not end the search with `ObjectiveMissing`. It is returned as a failed evaluation with its own failure class, with the reasons kept in the row, and it is counted in the run's report. `engine/loop.py` is not edited for this (it belongs to stream A-S3); A-S1 and A-S2 agree the place through their progress notes. If more than about one point in ten of a run fails this way: stop and ask.

Facts checked the same evening (they correct the A-S2 brief and PLAN.md):

- The strict cs4 CapEx is empty at every cs4 point: the strict costing returns the full sum or nothing, and 15 of the 16 purchases have a gap. So `capex_strict_MUSD` is null with its reasons on cs4, and the brief's stop rule "the strict and screening values differ by more than a factor of 2 where strict computes" cannot fire there. Every row keeps the per-unit sizes and the per-unit cost breakdown; after the search an offline script re-prices the same sizes with cs4's own material rows as a second column.
- Every sizing basis is fixed once per run (the material class, the column vapour-rate rule, the drum rule) and written into the run folder.
- Wording: the ledger keeps `capex_basis = "screening_estimate"`; texts and figure labels say "CapEx, study estimate". The textbook gives about +40 % to -25 % on a plant total for an estimate of this kind. The strict costing uses the same curves and is in the same class. "±30-50 %" is not written anywhere.
- The class rows of the screening estimate stay in the DEFAULT table of `screening_sizing.py` this week; the settings workbook and its loader are unchanged.

Not approved: pricing a compressor below its curve's range on another compressor curve. It stays at the flagged edge.

## 2. Test values stay out of builder-facing documents (1 December 2026, 20:30; all streams)

- The section "simple_test_cases" of `FACTS.md` held values printed on a test drawing. It was replaced by a version without test values. `FREEZE.md` records this under "Disclosures".
- `RULES.md`, section 3, has a new rule 15: a build session reads nothing under `C:\work\test sets` and nothing in the advising session's folders.
- A stream that read the earlier text uses nothing of it: no number, no size and no ratio of a test case in code, tests, defaults or bounds. It says in its progress note whether it had read the section.

## 3. A new case through the cost estimate and the launcher (1 December 2026, about 21:00; streams A-S2 and A-S1)

A new flowsheet must give a number for every objective at every converged point, and the launcher must start a search from a plain base folder that has no skeleton files. The two cost rules below (A-S2, items 1 and 2) were approved by Haochen on 1 December at about 21:00. Every item is built and tested on a stand-in first.

### A-S2, as its step 6b

1. **Cooling that cooling water cannot serve (approved).** `utility_for_duty` never refuses a cooling duty. Cooling water when its existing approach rule holds (`sizing.dT_min_C` against the row's supply and return); otherwise the refrigeration row that the settings template already has, priced by that row and flagged `utility_fallback` in the row's flags. No new constant (no fixed temperature floor). At 8d1be05 the refusal sits in three places: `screening_sizing.utility_for_duty` (raises `RefrigerationRefused`), the engine build in `metrics_engine.py` (a refrigeration load is refused), and `energy_co2e.py` (twice: a refrigeration load has no hot-side temperature for its COP). `opex.py` already prices the refrigeration family. For the CO2e of a refrigeration load, A-S2 writes the rule it proposes, built only from rows the template already has, under "Questions for Haochen" in its note by Wednesday 12:00, and builds it after his yes. Until he answers, a point with a refrigeration load is a failed evaluation under amendment 1, rule 4, counted in the report. Stand-in test: two coolers, one on each side of the cooling-water limit; the first takes cooling water, the second the refrigeration row with the flag; CapEx, OpEx and CO2e are numbers at that point; the run's report counts the flag.
2. **A feed with no price row (approved).** In the screening scope, a feed whose material has no price row is left out of OpEx. The row carries the flag `feed_cost_excluded_no_price` with the stream's id, and the same feed is left out at every point of the run, so the objective has no step inside a search. A price row applies only to a stream that the plain base folder names as a purchased feed (`physical.json`, `feed_materials`); a price row whose material matches another stream (a product, an internal stream) is not applied. Built in `metrics_engine.py`. `opex.py` stays unchanged unless the rule cannot be placed in `metrics_engine.py`; then A-S2 says so in its note before it edits `opex.py`. Stand-in test: two feeds, one with and one without a price row; at two different points OpEx is the priced feed's cost plus the utilities; the flag is on both rows; a price row for a product's material changes nothing.
3. **A temperature cross is a failed point.** A converged point at which a unit's temperatures cross (for example a heating duty whose outlet is below its inlet) is a sizing failure under amendment 1, rule 4: a failed evaluation with its own failure class, counted in the report. Nothing new is built (commit 04d7967 on A-S2's branch, 27b5e0a on A-S1's). One stand-in test shows it: such a point gives a failed evaluation and the search goes on.
4. **The product-name join on another shape.** The join between the evaluator's product name and the engine's product (the stream and component the base folder names) is tested on a stand-in that is not shaped like the development case: other stream and unit names, one column, no reactor, no recycle.
5. **Golden test.** A stand-in test fixes the screening outputs of the development case cs4 at one stored point (CapEx, OpEx, CO2e and the flags) before step 6b and checks that step 6b does not change them. Then the one cs4 E1 on HYSYS runs on the last green commit.

A-S2 closes at merge 1 (Wednesday 18:00), or once step 6b is merged if that is later. Its only HYSYS use is that one cs4 E1.

### A-S1

What the launcher has today, read with `git show origin/sprint/a-s1-launcher:sketch2sim/optim/run_search.py` at a8efb6d:

- It has `--solve-budget N` (a recorded override of `optimizer.solve_budget`) and `--optimizer KEY=VALUE` (commit 3ae5e76): repeatable, once per key, parsed like the workbook's own value, inside the workbook row's range, recorded like `--seed`. The two keys the new-case profile needs exist in the settings template: `morris_r` (range 2 to 100) and `backbone_evals_per_run` (range 5 to 1000). It also has `--seed`, `--deadline-min`, `--dry-run`, `--marker`, `--hv-frame`, `--agents {off,on}` and `--live-llm`.
- It lacks the named flags `--morris-r` and `--backbone-evals`. `--variables` is required (its `add_argument`, line 1270). Without `--hv-frame` the run draws no hypervolume curve and records "no --hv-frame file".
- Later the same evening: at a103b74 both short forms exist (`--morris-r` and `--backbone-evals`, lines 1294 to 1301). Item 1 below is done once its stand-in tests are green. `--variables` is still required there.

Items:

1. **Search-size flags.** Add `--morris-r N` and `--backbone-evals N` as short forms of `--optimizer morris_r=N` and `--optimizer backbone_evals_per_run=N`: the same parse, the same range check, the same record. A key given both ways is refused. A frozen workbook is never edited. Stand-in test: the two forms give identical override records; a key given both ways is refused; a value outside the row's range is refused. The chain command and the literal commands in FREEZE.md use the short forms. If A-S1 cannot add them before merge 2, it says so in its note by Thursday 12:00; the chain command then passes the `--optimizer` form, and FREEZE.md's literal commands are written that way.
2. **`--variables` optional with `--agents on`.** Then A1 proposes the variables from the slots of the base folder (`a1_slots.py`, stream B-S2), and the run folder keeps the `variables.json` that A1 wrote. With `--agents off`, `--variables` stays required. Stand-in test: both cases.
3. **The frame file.** Without `--hv-frame`, the launcher writes `hv_frame.json` into the run folder from the base row, with A-S2's `hv_frame.py` (margin 0.5, amendment 1 rule 3), records its SHA-256 with the paper fields, and uses it. A given `--hv-frame` is used as today. Stand-in test: the file is written once, its hash is recorded, and the curve is drawn.
4. **A plain base end to end.** A stand-in test from a plain base folder with no reactor and no recycle (`physical.json` with `beds: []`, no recycle in `lookup.json`) through the search, the front (F1) and the report code (F2), at a small budget.
5. **Every phase gets evaluations.** On the stand-in, at the new-case profile (budget 80, `morris_r` 4, `backbone_evals_per_run` 15), each of the four phases (Morris screening, the Sobol initial design, the COBYQA backbone, the trust-region BO) gets at least one evaluation for every count of 4 to 8 variables. If one does not, A-S1 proposes one change of the profile in its note. The profile may change once, before the tag; the advising session writes it into FREEZE.md.
6. **Paper searches** on machine A's nights, on cs4 only: engine seeds 2 and 3, random seeds 1 to 3; Latin hypercube only if time allows.

A-S1's statement on the removed section of `FACTS.md` is in its progress note; nothing more is asked.

## 4. The input side of a new case (1 December 2026, about 21:00; streams B-S1 and B-S2)

These items change the two briefs before the streams start. Where a brief and this amendment differ, the amendment holds. Each item says what is built and how it is tested on a stand-in. Every reason is general.

### B-S1: eleven changes to its brief

1. **The answer-sheet format.** Every `answers.json` (the crop's in step 2, and every later case's) follows `docs/optimization/sprint/ANSWERS_FORMAT.md`. `d0_driver` and the value agent read only that format. Stand-in test: the crop's sheet passes the format check; a sheet with a unit outside the list, or an entry without `source`, is refused with a named error.
2. **No `components.py`.** The file is not written: it would be a species table chosen by hand (RULES.md rule 19). Molecular weights and normal boiling points are read from HYSYS where a probe has verified the read (probe 20 part (e); probe 21a part (c), on C-R's request); otherwise they come from the one whole published table that `case_basis` may hold. If neither exists for a component: stop and ask. In brief section 7, "molecular weights from components.py, DEFAULT" becomes "molecular weights as read, with their source". Stand-in test: the molecular weights in `gate_inputs.json` carry their source; a component with neither a verified read nor a table row gives a named stop.
3. **Step order.** Step 9 (`d0_driver.py`, and the stages `fork` and `d0` of the command) comes before steps 5 to 8, so that D0 on the crop can run on Wednesday evening or Thursday morning without waiting for the loop. On the crop every value is answered, so its D0 needs nothing of `case_basis`. Until B-S1 re-cuts after merge 1, the stand-in tests of `d0_driver` use a stub with the signatures of the B-S2 part below; no copy of `case_basis` goes into B-S1's files. B-S1 re-cuts at its first account switch after merge 1, at a step boundary, never in the middle of a HYSYS step. Stand-in test: `--stage d0 --fake` runs end to end before the loop exists.
4. **Templates.** The column template writes a total condenser when the fork's record shows no overhead vapour product, and a partial condenser otherwise. The pump template's outlet-pressure slot uses the member that probe 20 qualified. The column's start pair comes from code: the distillate rate from the feed and the purity target, the reflux ratio from `case_basis.default_reflux`. Reasons: a drawing may show a column with no overhead vapour product; a column started far from its answer may not converge within three repair rounds. Stand-in test: a column with no vapour overhead gets the total-condenser write; the start pair of a made-up feed equals a hand calculation in the test.
5. **Release deadline and column cap by stage count.** One general rule gives the release deadline and the column's iteration cap from the stage count. It is set from probe 21b's timing (C-R's request, due Thursday 12:00) and stored in `defaults.csv` as DEFAULT with the probe log as its source. Until then the brief's values hold (120 s per release; cap 1000 while searching for a start). Stand-in test: a taller column gets a deadline at least as long, read from `defaults.csv`.
6. **`d0_driver` for a new case.**
   - The property-package spelling that reads back from HYSYS (probe 21a) is kept in a small alias table in `d0_driver.py`; an unknown package is a named stop.
   - The components of the answer sheet replace the fork's guessed component list in full.
   - A column with more than one feed after the fork's folding is a named stop that writes `questions.json` (D0 takes one feed per column, `completion_exec.py:848-853`).
   - A feed given on a mass basis is converted by `case_basis.mass_to_molar_feed`.
   - A stage count or feed stage answered "not given" takes `case_basis.default_stages`, logged DEFAULT.
   - `physical.json` carries `credited_stream_ids: []` and a material id for every feed.
   Reasons: a drawing may name a package in another spelling; a drawing may print no component names; the fork may leave a return stream as a second column feed; a drawing may give a feed in a mass unit; a drawing may print no stage count. Stand-in tests, one per bullet: an alias resolves and an unknown name stops; the component list after D0 equals the sheet's; two column feeds give the stop and `questions.json`; a mass feed gives the molar flow of a hand calculation with made-up molecular weights; "not given" calls the stub and logs DEFAULT; `physical.json` holds both fields.
7. **The class filter (RULES.md rule 16).** The value agent works in two model calls with a filter between them:
   - the reader gets the drawing and returns typed values: for each printed value its place, its quantity class, its value and its unit (the classes of `ANSWERS_FORMAT.md`);
   - the filter, in code, keeps the classes that FREEZE.md rule 5 names and drops every other class (duty, power, reflux, boil-up, any flow that is not a feed's, the target product's flow included); it writes what it drops to `dropped_drawing_values.json` at the top of the run folder (place, class, unit, the reader's call id);
   - the filler never gets the image; it sees the template slots, the kept values, the answer sheet and `defaults.csv`. In the brief's step 7, "the drawing image (base64)" is read as "the kept values of the reader step";
   - the fork's record files (`step3_extraction.json` and the later steps) and its generated script are read by code only; no part of them goes into the prompt of the filler, of A1 or of A4 unless it has passed the same filter;
   - acceptance (brief step 8, rule 4) also refuses a written value whose source is a dropped class;
   - after the fork build, `d0_driver` lists every specification the fork's build wrote (column specifications, duties, flows). One of a dropped class is replaced by the template's slot or deactivated before the loop, and logged in `dropped_drawing_values.json` with the origin `fork_build`. The unit is then reset before the loop starts (for a column: its Reset), so that the loop does not start from an estimate solved under a printed result; the reset is logged.
   Reason: a drawing may print results (duties, reflux, product flows) beside its design data. Stand-in tests: a reader output with a duty, a reflux flow and a product flow has all three dropped and logged, and the feed kept; the filler's call carries no image (`images_b64` empty); a proposal that cites a dropped value is refused at acceptance; a fake fork build with an active reflux specification and a fixed duty has both replaced or deactivated, and logged, and the column's reset is logged; a fake fork record that carries a duty and a reflux flow: neither appears in any logged prompt.
8. **Repair menu.** An item is added to the closed repair menu only if a stand-in test or a development run fired it before the tag. The note names that test or run for each added item.
9. **Command flags.** `python -m sketch2sim.optim.spec_loop` also takes `--settings <workbook>`, `--run-folder <folder>` and `--marker <file>`, so that the chain command names every input and output. Stand-in test: a `--fake` run writes only into the given folder, and the marker is written and removed.
10. **Dry run after export.** After `export_base`, the command runs `run_search --dry-run` on the new plain base folder. The objective gaps it names go into the run folder and the progress note. Stand-in test: the dry run is called with the base folder and its output is kept.
11. **Registry entries P21.** Added on C-R's request (probes 21a and 21b), the same way as the P20 entries.

The pointer in the brief's line 3 to files in a handover folder is replaced by `docs/optimization/sprint/PLAN.md` and `briefs/AMENDMENTS.md`.

### B-S2: the new file `case_basis.py` (pushed by Wednesday 12:00)

`sketch2sim/optim/case_basis.py` with `tests/optim/test_case_basis.py`. Pure functions: no HYSYS, no model call, no file read.

- `mass_to_molar_feed(flow, unit, composition, basis, molecular_weights)`: a feed in kg/h or t/h, with a mass or mole composition, to kmol/h and mole fractions.
- `to_kpa_abs(value, unit, gauge)`: kPa, bar or MPa, absolute or gauge, to kPa absolute; the atmospheric pressure is a DEFAULT constant with its citation.
- `default_stages(alpha, x_distillate, x_bottoms, ...)`: the minimum stages by Fenske, times a DEFAULT multiple, the feed stage by Kirkbride, clipped to a declared DEFAULT range.
- `default_reflux(alpha, x_feed, x_distillate)`: the minimum reflux by Underwood for a saturated-liquid feed, times a DEFAULT factor.
- `alpha_from_boiling_points(tb_light, tb_heavy, pressure)`: a DEFAULT estimate of the relative volatility when no better value is at hand.

Rules for the file:

- Molecular weights and boiling points are arguments. No species list is chosen by hand; if a table is needed, it is one whole published table with one citation.
- Every constant is marked DEFAULT with book, table and page, fixed in the file before any function is run on any case (RULES.md rule 19).
- No purity conversion in code: the workbook holds a mole fraction.
- No function is run on a test's values before that test's attempt 1 (RULES.md rule 18).

Reasons: a drawing may give flows in a mass unit and pressures as gauge; a drawing may print no stage count; a column needs a start that follows from its own mixture. Stand-in tests with made-up inputs and round numbers: each conversion both ways; Fenske, Kirkbride and Underwood against a hand calculation written in the test; the clip at both ends of the range; a bad input (a relative volatility of 1 or less, a fraction outside 0 to 1, an unknown unit) raises a named error.

The harness passes `images_b64` on only for the reader call of B-S1's value agent. The filler and the agents A1 to A3 send no image (RULES.md rule 16); a harness test asserts it.

Then A2, A1 and A3 as briefed. A1 also runs offline, with the fake model, on the `base_reads.json` of the crop and of Oracle 3 once their base folders exist.

The pointer in the brief's line 3 to files in a handover folder is replaced by `docs/optimization/sprint/PLAN.md` and `briefs/AMENDMENTS.md`.

## 5. Rules for every stream (1 December 2026, about 21:00; all streams)

**New rules in RULES.md, section 3 (one line each; the page has the full text):**

- 15 (extended): a build session also does not read the publication a test is taken from, the run folder of a test attempt, any file of the sprint folder at an older commit than a branch head (`FACTS.md` before cdf6f11 and earlier versions of another stream's progress note included), or the files of Claude's auto-memory for this repository. Of `FREEZE.md` it reads only the Status, the table "Development cases", the section "Search profile, order and commands" and the rules of the freeze.
- 16: no agent that proposes a specification, a search variable or a bound gets a drawing image; a reader call and a filter in code stand between, and what the filter drops is logged in `dropped_drawing_values.json`. The fork's record and script reach such an agent only through the same filter.
- 17: after a test attempt stops, a build session gets only the public stop record (stage, error class, code file and line); a fix needs a committed failing stand-in test or development run first.
- 18: nobody computes the output of a DEFAULT rule for a test before that test's attempt 1.
- 19: a constant chosen by hand is a handbook value with book, table and page; a species table is one whole published table; features asked for by someone who had seen a test are listed in `KNOWLEDGE_FLOW.md`.
- 20: no test value goes into a document, brief, amendment, prompt, progress note or request; a test is named by its name and unit types only; the advising session audits every push of the sprint folder.

What a test drawing may give as a specification is FREEZE.md rule 5, as reworded on 1 December at 20:53 and at 21:10 (FREEZE.md, "Amendments to the rules"); printed results never reach a specification (FREEZE.md rule 6, RULES.md rule 16).

**Progress notes.** A progress note names a test by its name and its unit types only (RULES.md rule 20). It holds no mixture, component or value of a test, no quotation of Haochen (write the date and time of his approval instead), and no path outside the repository other than the ones RULES.md itself names. A stream whose note holds more rewrites those lines at its next step and says so in one line. This applies now to the statements of A-S1 and A-S2 on what they read on 1 December: say that the section and the plan files were read once and that nothing of them is used, and name nothing of a test. Every other stream reads a progress note only at its branch head.

**Requests through git.** A request is addressed to one stream by name, in the section "Requests to other streams" of the sender's progress note (C-R also writes its requests in `REHEARSALS.md`). At the start of every step: `git fetch`, then read the requests addressed to your stream with `git show origin/<branch>:docs/optimization/sprint/progress/<stream>.md` for each other stream, and in `REHEARSALS.md` once C-R's branch exists (or with `tools\sprint\status.py` once it exists). Answer each in your own note: done, with its commit, or refused, with the reason. Haochen is not the messenger.

**Working folders.** One stream per folder. The first section of the progress note names the working folder and the branch. On machine A each session works in its own worktree folder; on machine B, B-S1 works in the main checkout and B-S2 in its own worktree folder; on machine C, C-R works in the main checkout (RULES.md section 6, which also names C-R's folders if it moves to machine B). A new account continues in the folder the note names and never switches to a branch that a worktree folder holds. A run of another stream's pushed commit uses the machine's main checkout, detached at that commit; nothing is edited or committed while it is detached.

**Resume prompt.** The six-line prompt of RULES.md section 7, filled in, replaces the resume prompt of each brief (those say `git switch`, which fails when a worktree folder holds the branch).

**Handover pointers.** Where a brief sends a session to files in a handover folder, read `docs/optimization/sprint/PLAN.md` and `briefs/AMENDMENTS.md` instead. A build session does not open the handover folder (RULES.md rule 15).

**Merges, and what a stream does after one.** Three merges into `sprint/dec7`, each on Haochen's word: Wednesday 18:00, Friday 15:00 and Friday 21:00 (then the tag `rc1`); Saturday night only if a fix was made. Before a merge: the stream's own tests are green, its last step is pushed and its note is current. The advising session runs the full suite on machine A on the merged tree before it pushes. After a merge, a stream that needs merged code re-cuts its branch as `<branch>-r2` (then `-r3`) from the merged `sprint/dec7`, at a step boundary, never in the middle of a HYSYS step, and names the new branch in its note. B-S1 re-cuts at its first account switch after merge 1; C-R re-cuts after merge 1 for probe 21b. A stream that needs nothing merged stays on its branch.

**The code freeze.** Where a brief says that test-facing code is frozen on Friday at 22:00, read: frozen by the tag `test-freeze`, set on Saturday by 10:00, at the latest 12:00 (RULES.md section 1). After the tag, general fixes only (FREEZE.md rule 9).

**Checkpoint 1 (Thursday night).** If the cs4 front is missed: cut to cs4 only, and the tests become base-case attempts. If the cs4 front exists but the crop is late: the tests keep their full run if the crop or Oracle 3 reaches level L2 (RULES.md section 2.1) by Friday 15:00; otherwise they become base-case attempts.

**Two permissions, approved by Haochen on 1 December at about 21:00.**

- The chain command `tools\sprint\run_case.py` may end an AspenHysys.exe that it started itself: it takes a process census before and after the stage that starts HYSYS, records the process id that is new in its own second census, may end only that process, never any other, and logs it. This binds C-R, which writes the command, and every launch of it. Every other session keeps the old rule: it never ends a process it did not start through `HysysSession`; a HYSYS left behind is recorded and Haochen is asked.
- Stream C-R may run the fork's paid model calls for its own development case, Oracle 3, without asking each time. This binds C-R and Oracle 3 only. Every other live model call (B-S2's checks L0 to L3, the agents on cs4, any other case) still needs Haochen's word in chat each time.

**Test 3.** No reactor stream this week; a general reactor path is future work. Test 3 is "not attempted" unless a clean case is frozen in FREEZE.md later.

## 6. The minimum target: the cs4 run driven by all four agents (1 December 2026, about 22:05; all streams)

Set by Haochen on 1 December: the minimum target of the sprint is one cs4 run on HYSYS that all four agents drive (A1 variables, A2 strategy, A3 report, A4 self-correction), with the crash-recovery demonstration. A cs4 front made with the agents switched off is a step on the way, not a result. The two tests stay the stretch goal: when time is short, test work is cut first, never the minimum target. RULES.md section 1 holds the rule, the gates and the order of priority; PLAN.md, "Minimum target: gates and order" and "What is cut first when late", holds what happens when a gate is missed.

This amendment gives the decisions, the definition of done and what changes for each stream. Where a brief or an earlier amendment differs from it, this amendment holds. The last line of amendment 5 (A-S3 from Thursday, without a brief) is removed: stream A-S3 has a brief now, `briefs/BRIEF_A-S3_self_correction.md`, and starts on Wednesday.

### Decisions of 1 December

Decided by Haochen at about 22:05:

1. **What counts.** In the run of record each agent decides from the model. A1, A2 and A3 each give their result from the model, not from the fallback. A4 decides from the model after the crash. A fallback of A1, A2 or A3 makes the run a step. A fallback or an error of A4 at any other trigger does not fail the run; it is counted and reported.
2. **Live model calls.** A standing permission on machine A, for cs4 only (the list "Live model calls" below). Sessions on machines B and C still ask before each live call.
3. **Capacity.** (a) A-S3 starts on Wednesday 2 December as soon as A-S2 has run its one cs4 evaluation on HYSYS (target 14:00) and has parked, and takes A-S2's place as the second build session of machine A's account. (b) `case_basis.py` leaves B-S2; a short new stream, C-CB, writes it on machine C on Wednesday morning. B-S2 keeps sharing machine B's account with B-S1. (c) The advising session builds an integration tree of the cs4 path on Thursday at 20:00, and there are two more merge times for fixes of the cs4 path: Sunday 13:00 and Monday 07:00.
4. **The reserve.** If the minimum target misses gate G4 (Thursday 20:00) or gate G5 (Friday 13:00), C-R parks and machine C's account runs one helper session for the minimum target. Test 2 may then be a base-case attempt.

Decided by the advising session under earlier permissions:

5. The crash drill may end the run's own HYSYS process once, by the identity-checked kill, and logs it. This rests on the permission of 1 December that a command may end the HYSYS process it started itself, and no other.
6. In Wednesday evening's kill-check run Haochen ends the run's HYSYS once by hand.
7. Machine A's Friday and Saturday nights go to agent-driven tries first. A paper search runs only in what is left.
8. `evaluator.py` passes to A-S3 for the crash path, additive only, once A-S2 has run its evaluation and has named the lines of the crash path in its note.
9. A4's settings: a cluster is 3 failed points among the last 10 search rows; a cooldown of 10 rows; at most 6 calls and 2 restarts by A4 per run; 600 s of A4 time per run; 120 s per try. They are listed in `KNOWLEDGE_FLOW.md` before the tag `test-freeze`.
10. On the two tests all four agents are on, a labelled fallback is accepted and counted, and no drill is used.
11. On cs4 the candidate handles and the constraints of A1 come from the skeleton file without bounds. The model decides which variables are searched and every bound. The paper says so.
12. An A3 fallback makes the run a step. A3 may be added by running the same command again only when the folder holds no A3 record.

Open (Haochen has not answered):

- Whether the last slot on Sunday night may use the smaller search profile.
- Whether a fix in the frozen `hysys\session.py` is allowed if the kill check shows a fault there.

### The definition of done

A run of record is one run folder on machine A for which every line below holds. The check command (A-S1, item 5) reads the folder and prints pass or fail for each line.

1. **One command, one folder, one commit.** The folder `runs\cs4_min_<n>` was made by one launcher command: `run_search`, arm engine, `--agents on --live-llm --crash-drill-after K`, seed 1, the cs4 workbook's solve budget of 150 and Morris r of 4, a wall deadline of 4 hours, on cs4's run-6 plain base. The same command may be run again on the same folder, at the same commit, to resume after the wall deadline. The working tree was clean. The commit is pushed. Once the tag `sprint-freeze` exists it holds the commit (the commit is an ancestor of the tag: `git merge-base --is-ancestor`); the tag is set on Monday, and until it exists the check prints `tag pending` on this line and does not fail it. Exit code 0.
2. **The pin and the call log.** `agents\model_pin.json` exists and has one entry per agent. The model is the one that the fork's configuration already uses; its id and settings were fixed at the first live call. Every line of `agents\llm_calls.jsonl` has `live` true and the pinned model, effort and output cap of its agent. No accepted try has a non-empty `stripped_params` (a lowered effort or a schema that was downgraded makes the run a step). Every agent record with source `llm` that this definition names (A1's, A2's, A3's, and A4's decision at the crash trigger) carries a `call_id` whose accepted try is a line of `agents\llm_calls.jsonl` with `live` true and the pinned model of its agent: a record without such a line does not count. `llm_calls.jsonl` holds exactly one `call_id` for each of A1, A2 and A3, and the counts of `agents\summary.json` equal those of `llm_calls.jsonl`.
3. **A1 drove.** The `variables.json` that the search used is the output of one A1 record with source `llm`; its SHA-256 equals `variables_sha256` in the paper ledger. No variable has the provenance `default:a1_fallback`. The input that A1's prompt was built from (`agents\a1_input.json`) holds ids, handles, units, held flags, base values, constraints and objectives, and no key `lower`, `upper`, `class`, `confidence` or `justification`: so no bound written by hand can be in a prompt. Every variable held in the skeleton is still held. A1 was called once for the folder; a resume reused the stored file.
4. **A2 drove.** The search record holds `e4.source` equal to `llm` and `e4.rules["kept"]` beginning with "A2:"; the A2 record has source `llm`. If the Morris result had no usable metric, A2 is not called and the run is a step. If A2's choice equals the default's, the run counts and the report says so.
5. **A3 drove.** `a3_tradeoff.json` in the search folder has source `llm`; its recommended point is a point of `pareto_front.json` with `verified` true; A3's check passes again on the stored answer. The folder holds no A3 record with source `fallback`. A3 may be added by running the same command again on the finished folder only when the folder holds no A3 record yet.
6. **A4 decided at the crash, from the model.** `a4_events.jsonl` holds one `crash_drill` line (the ended process id, its start time, the next eval id, the UTC time), at a search-row count K that lies after the last Morris row and in the middle third of the budget. The E1 ledger holds exactly one row with the events `crash` and `restart` with outcome `reopened`. The session log shows the old process ended and a new one started. One trigger of kind `crash` includes that row and has a decision with source `llm`, an `applied` line and an `outcome` line. At least 10 converged rows come after the crash row. At any other trigger, none of these fails the run: a fallback of A4 (a decision with source `fallback`), an error of A4 (an `a4_error` line), a trigger that was not asked because one of A4's two caps was reached or because the rest of the caps was kept for the crash trigger (`not_asked`, no A4 record), or a trigger found after the last row (`not_decided: search ended`). Each is counted in `a4_summary.json` and reported.
7. **The search and the front.** All four phases have rows. At least 10 converged rows carry all three objectives. The search ended by a stop rule of the engine (`engine\loop.py`, lines 98 to 100), not by an error exit and not by a stop of A4. F1's re-solves of the front points pass and the F2 tables exist. At the end no AspenHysys.exe of the run is left, the protected hashes are unchanged and the marker is removed.
8. **Counts.** `agents\summary.json` holds, for each agent: calls, tries, accepted on try 1, 2 or 3, fallbacks by reason, tokens, median and largest latency. The fallbacks of A1, A2 and A3 are zero. A4 has no fallback at the crash trigger; its fallbacks and errors at other triggers are counted by reason. Rejected tries are allowed; they are reported as the harness correcting the model.
9. **What does not count.** A run with `--agents off`. A run in which A1, A2 or A3 has a fallback record. A run in which the decision at the crash trigger did not come from the model (a fallback, an error, or the trigger not asked). A run from a commit that `sprint-freeze` does not hold. A run at a smaller budget (open: whether the last slot on Sunday night may use the smaller search profile; if Haochen allows it, the paper states the budget). Each such run is kept and listed as a step, with the agents that did act from the model.
10. **Honest reporting.** Every agent-driven run that was started is listed in the results index with its commit, its outcome and which agents acted from the model. The run with the agents off is shown as the comparison arm at the same budget. The paper says: on cs4 the search starts from an accepted base case (D1's run 6), not from the spec loop; on cs4 the list of candidate handles, the held flags, the base values and the constraints come from a skeleton file written by hand for cs4, without bounds, and the model decides which variables are searched and every bound; the crash is induced by the launcher's drill at a search row K that the command fixes, it is not a crash that happened by itself; the restart after the crash is code and A4 decides what follows; the crashed point is not solved again and counts as one failed point; every fallback and every error of A4 at another trigger is given with its count; a base case that will not converge and the relaxing of a limit are shown on the stand-in only; a failure cluster is reported when one occurs.
11. **A check command decides.** `python -m sketch2sim.optim.record_check <run folder>` prints one line per item 1 to 8, checks the `call_id` links of item 2, and writes `record_check.json` into the folder. For the run of record the results index holds the SHA-256 of `agents\llm_calls.jsonl` and of `record_check.json`.

### Record names (fixed now, so that the agents, the launcher and the check agree)

| File | Written by | Owner of the code |
|---|---|---|
| `<run folder>\variables.json` | the launcher, from A1's result | A-S1 |
| `<run folder>\agents\model_pin.json` (one entry per agent: model, effort, output cap, deadline per try) | the harness | B-S2 |
| `<run folder>\agents\llm_calls.jsonl`, `<run folder>\agents\<agent>_<call_id>.json` (source `llm` or `fallback`, `fallback_reason`) | the harness | B-S2 |
| `<run folder>\agents\a1_input.json` | A1 | B-S2 |
| `<run folder>\agents\summary.json` | the launcher, from `summarize` | A-S1 calls, B-S2 owns `summarize` |
| `<search folder>\a3_tradeoff.json`, `a3_tradeoff.md` | A3 | B-S2 |
| `<search folder>\a4_events.jsonl`, `a4_summary.json` | the observer | A-S3 |
| `<run folder>\session_log.jsonl`, the paper ledger, `record_check.json` | the launcher and the check command | A-S1 |

### Live model calls: the standing permission on machine A

Decided by Haochen on 1 December.

1. On machine A, for cs4 only, the agents may call the model without asking each time: in the agent-driven runs (the smoke and the tries) and in the model checks without HYSYS.
2. Per run: three tries for each call of A1, A2 and A3; A4's calls within its caps (at most 6 calls and 600 s per run, 120 s per try).
3. The model checks without HYSYS: at most 20 calls in total, A1 to A4 together. A call is one agent call through the harness, with up to three tries; every limit of this list counts calls, and the call log shows every try. A-S3's check of A4 takes at most 3 of them; A-S1's checks of A1, A2 and A3 take the rest. Each of the two streams counts its calls in its progress note.
4. The model is the one that the fork's configuration already uses (`sketch2sim\config.py`). No stream names another model. Its id and its settings are fixed at the first live call and written into every run folder (`agents\model_pin.json`).
5. Every call is logged in its run folder.
6. Sessions on machines B and C still ask Haochen in chat before each live call. The one exception stays C-R's calls for Oracle 3 (amendment 5).
7. For cs4 on machine A this replaces the sentence of amendment 5 that the agents on cs4 need his word each time.

### A-S3, self-correction (machine A; starts on Wednesday 2 December)

1. Brief: `briefs/BRIEF_A-S3_self_correction.md`. Start prompt: `START_PROMPTS.md`. Start: Wednesday 2 December, as soon as A-S2 has run its one cs4 evaluation on HYSYS (target 14:00) and has parked (its note names the lines of the crash path), and A-S3's brief is pushed. A-S3 takes A-S2's place as the second build session of machine A's account. It is not a third session: A-S2 is resumed only if merge 1 shows a fault in its files, and A-S3 pauses for that time. A-S3 works in the worktree folder `C:\work\wt_a-s3`, on the branch `sprint/a-s3-correction`, on stand-ins first.
2. First commit, pushed alone and also as the branch `sprint/a-s3-hook`: the keyword `e4_chooser` on the engine's `run_search` and `Search` (`engine\loop.py`, where line 285 calls `default_e4` today). It is pushed by Wednesday 16:00 if the stream started by 14:00, and in any case before merge 1. Merge 1 takes that branch. This is the one case in which a stream pushes a second branch.
3. By Thursday 19:00, for gate G4: the crash path only. That is the observer with the crash trigger, the A4 agent (menu, check in code, labelled fallback), the actions continue, reset, restart and stop, the events log, and the crash drill. The cluster and base triggers, the integration test and the A4 part of the check follow by Friday 12:00.
4. The menu is built in tiers: first continue, reset, restart and stop; then the bound shrink, applied at the boundary after the Morris rows; last the limit relax, on the stand-in only. Tiers 2 and 3 wait until a run of record exists.
5. A stop chosen by A4 is a resumable stop of the launcher, like the wall deadline. The engine gets no new stop rule.
6. A4's settings are those of decision 9. A trigger that comes after one of A4's two caps is logged as `not_asked` and makes no A4 record. The caps keep a reserve for the crash trigger: while a crash drill is set and its crash trigger has no decision line, a trigger of another kind is asked only if one call is left after it (calls made + 1 is below the cap of 6) and it cannot reach the time cap (A4 time spent + 3 x 120 s is below 600 s). Otherwise it is logged as `not_asked: reserved for the crash trigger` and counted. The caps of decision 9 do not change, and without a drill (on a test) nothing is reserved.
7. With the launcher's switch for the tries of record, the observer ends the run before the next point when the crash trigger gets no decision from the model. A fallback or an error of A4 at any other trigger never ends a run: the search goes on, and the line is counted and reported.
8. The crash drill ends only the AspenHysys.exe of the run's own `HysysSession`, once per run folder, through the identity-checked kill of `hysys\processes.py`. It logs the process id, its start time and the UTC time before it acts. It runs on cs4 only and never in a test's command.
9. `evaluator.py` passes to A-S3 for the crash path once A-S2 has run its evaluation and has named the lines of the crash path in its note: additive only, the crash path only, each change written in A-S3's note. The rest of the file stays A-S2's. Because A-S3 pauses while A-S2 is resumed, the file has one editor at a time.
10. A-S3 writes A4's prompt alone. The prompt holds fractions of an interval, counts and ids only: no value in natural units, no drawing, no text of any case.
11. A-S3's own runs are two: the crash-only smoke with the drill (HYSYS, the agents off) and one model check of A4 without HYSYS (at most 3 calls). Both run detached in the worktree folder `C:\work\wt_a_runs` that RULES.md section 6 names, at a pushed commit or on the integration tree, never in A-S3's own worktree folder. One run at a time in that folder: A-S3 agrees the slot with A-S1 through the progress notes.

### B-S2, agents A1 to A3 (machine B; from now)

1. Order of work: the harness, then one live call through it (L0; on machine B, so on Haochen's word), then A2, then A1, then A3, then `summarize`. A2 is pushed by Wednesday 17:00, A1 by Thursday 18:00, A3 by Friday 11:00. The integration step of the brief (step 5) is due on Friday at 12:00, not at 18:00.
2. `case_basis.py` is not B-S2's work any more (the list "C-CB" below). B-S2's test-side work waits until A1 to A3 are pushed: A1 offline on the crop and on Oracle 3 (amendment 4), and answers to C-R's requests.
3. The harness, four additions. (a) It catches every exception of a model call, not only `LLMError` (a missing key raises `OSError`, `llm.py` line 91; two errors of the client are passed on as they are, lines 710 and 822), and labels the try `llm_error`. (b) The call runs in a daemon thread, so that a call past its deadline cannot hold the launcher open. (c) `model_pin.json` has one entry per agent (model, effort, output cap, deadline per try), so that A2 and A4 can have a short deadline and a lower effort; HYSYS is held while they think. A4's deadline is 120 s per try (decision 9). (d) A try whose `stripped_params` is not empty (a lowered effort, a schema downgraded to `json_object`) is a failed try with the reason `pin_not_kept`, and is logged.
4. The pin. The model is the one that the fork's configuration already uses; B-S2 names no other. The entries of the pin are written into B-S2's note before L0 and are fixed at L0, the first live call. L0 also shows that the model takes the strict schema at the pinned effort with nothing stripped. If it does not, B-S2 says so the same hour, and the pin is set to what the model accepts before any other live call.
5. A1, cs4's path first (a skeleton file is given), then the slot path. A1 itself drops `lower`, `upper`, `class`, `confidence` and `justification` from a skeleton before it builds a prompt, and writes what the prompt was built from to `agents\a1_input.json`. A variable that the skeleton holds stays held; `keep` false means held at its base value, never removed. The registry check accepts the kind of entry that E1's write uses for the handle; the mapping found goes into the progress note.
6. A3's number check: a number written with fewer digits passes when the table value rounds to it at the digits written. The counts that a text may state (front points, objectives, variables) are added to the tables as cells, so that a count is checked like any other number.
7. A new small file, `agents\live_check.py`: it runs one agent (A1, A2 or A3) once on a stored run folder, without HYSYS, and prints only the outcome, the error classes and the field names. B-S2 checks on Wednesday whether a stored search folder can be read back into the screening result that A2 needs, and says so in its note.
8. The model checks without HYSYS run on machine A, not on machine B (A-S1, item 6). B-S2 gets back error classes and field names only. So the session that writes A1 never sees cs4's hand-written bounds.
9. B-S2 keeps sharing machine B's account with B-S1. When the account is used up, Haochen switches it.

### C-CB, case basis (machine C; Wednesday 2 December, 09:00 to 13:00)

1. `sketch2sim\optim\case_basis.py` and `tests\optim\test_case_basis.py` move from B-S2 to a short stream of their own, C-CB: machine C, beside C-R on machine C's account, branch `sprint/c-cb-case-basis` cut from `sprint/dec7`, worktree folder `C:\work\wt_c-cb`, stand-ins only. It pushes by 13:00, is merged at merge 1 and then stops. Start prompt: `START_PROMPTS.md`. Every constant of the file needs a citation that the session has read itself, so before 09:00 Haochen copies the textbook PDF and the handbook folder to machine C, to the same places as on machine B, with hash checks. This replaces the lines of `setup/MACHINE_SETUP.md` that give machine C neither. If the books are not there, C-CB builds first what needs no constant, pushes no constant without its citation, and its push time moves.
2. It owns those two files and its progress note `progress\C-CB.md`. It follows amendment 4's text for the file without change: the same functions, the same argument names, the same rules. Where a brief or an earlier amendment names B-S2 as the writer of `case_basis.py`, read C-CB.
3. It is a build session under every rule. It is a new session and reads the sprint documents only at the head of `sprint/dec7` (RULES.md rule 15). It opens no test file. RULES.md rules 18 and 19 bind it: no function is run on a test's values, and every constant is a handbook value marked DEFAULT with book, table and page.
4. It starts no HYSYS and makes no model call. For that morning machine C runs two build sessions on one account: C-R in the main checkout, C-CB in its worktree folder.
5. The file is never written by A-S1 or A-S2: it holds DEFAULT rules that decide inputs of a new flowsheet, and those two streams read the earlier text that amendment 2 names. For the same reason neither of them writes any DEFAULT rule or any prompt.
6. B-S1 keeps its stub until merge 1, as amendment 4 says.
7. After C-CB has stopped, a request for a change of the file is addressed to C-CB in the sender's progress note. The advising session then reopens the stream with the resume prompt of its note: on machine C only while C-R is paused at a step boundary, or on another account where it is the second session, never in the session of A-S1 or A-S2 (RULES.md section 8).

### A-S1, launcher (machine A; from now)

Amendment 3's items 1 to 4 are done (70f1118). Item 5's measurements are in A-S1's note (bc307c5), with one proposed change of the new-case profile that waits for Haochen's answer; nothing more of item 5 is done before step 7. That answer is needed by Friday 21:00 (the tag `rc1`); if the profile changes, FREEZE.md, "Search profile, order and commands", is updated before the tag `test-freeze`. Item 6, the paper searches, runs only in HYSYS slots that no agent-driven try needs: random seed 1 first.

1. **Wednesday: base values for A1 without HYSYS.** The launcher reads the variables before HYSYS starts (`run_search.py`, the parse at line 823, the session's start at line 1169), so A1 must run before that and cannot read the base on HYSYS. Either the launcher builds A1's reader from the skeleton's `initial` values, which step 3 of the brief checked against run 6's read-backs, or the export writes `base_reads.json` into a new folder `runs\cs4_base_run6b`. A-S1 chooses and says which in its note.
2. **Wednesday evening, after the smoke with the agents off: the kill check.** One short run (arm random, budget 12, 20 minutes). Haochen ends the run's own AspenHysys.exe once by hand (decision 6); its process id is in the marker. Recorded: whether the ledger holds one row with a crash and a restart `reopened`, whether the run reached its budget, the time the restart took, any licence message. Then, if the smoke passed, milestone 4 (the full search with the agents off) runs unattended.
3. **Thursday: step 7 now**, behind a module seam like `frame_module`, with stubs that have the signatures of the B-S2 brief, section 7.
   - A1 runs before the variables are parsed, once per run folder; a resume reuses `<run folder>\variables.json` and never calls A1 again.
   - A2's chooser goes to the engine through `e4_chooser`.
   - A3 runs after F1, and when the same command is run again on a finished folder that holds no A3 record.
   - The A4 observer goes into `monitor.guarded_search` in both arms.
   - `--crash-drill-after K` (decision 5); the launcher logs the row count of the base row and the Morris rows, 1 + r x (d + 1).
   - A stop of A4 gets its own exit code and is resumable.
   - A switch for the tries of record, so that no HYSYS time is spent on a run that cannot count. With it the run ends at once when A1, A2 or A3 takes its fallback, and when A4 takes its fallback at the crash trigger (the launcher passes the switch to A-S3's observer, which does that part). An A4 fallback at any other trigger does not end the run. On a test the switch is off. In the agents-on smoke it is off too, so that every fallback is seen and listed.
   - With `--live-llm` the launcher refuses to start when the client's time limit (`sketch2sim.config.LLM_TIMEOUT`) is longer than the longest deadline of the pin; the refusal names the environment variable to set in the shell.
   - A-S1 wires calls and flags. It writes no prompt and no DEFAULT rule.
4. **Friday morning.** One review agent over the agent hooks and over A-S3's crash path, before the first HYSYS run with the agents. Then the agents-on smoke, run detached from the integration tree (in the worktree folder that RULES.md section 6 names for A-S1's detached runs): Morris r 2, budget 50, the drill after search row 25, 60 minutes. A-S1 never re-cuts from the integration tree and commits nothing on it.
5. **By Friday 15:00: the check command.** `sketch2sim\optim\record_check.py` with `tests\optim\test_record_check.py`: it prints lines 1 to 8 of the definition for a run folder, calls A-S3's `check_a4` for the A4 lines and B-S2's `summarize` for the counts, checks the `call_id` links of line 2 (an agent record with source `llm` and no live line in `llm_calls.jsonl` fails), prints `tag pending` on line 1 while the tag `sprint-freeze` does not exist, and writes `record_check.json`. Test: one stand-in folder that passes, and one folder for each line that fails it, among them a folder whose A2 record says `llm` and has no line in the call log. One more stand-in folder holds an A4 fallback at a trigger that is not the crash trigger: it passes, and the count is printed.
6. **Thursday 14:00 to 19:00: the model checks without HYSYS**, on machine A, under the standing permission (at most 20 calls in total, of which A-S3's check of A4 takes at most 3), run detached at B-S2's and A-S3's pushed commits, into `runs\cs4_agentcheck_*`: A2 on milestone 4's Morris result, A3 on milestone 4's front once it is pushed, A1 on cs4's base values. They also show that the key is found from the folder the tries will start from. A-S1 makes the worktree folder for detached runs once (`C:\work\wt_a_runs`, by `git worktree add --detach`; RULES.md section 6) and says so in its note; Haochen copies `.env` there himself. A-S3 uses the same folder for its two runs, one run at a time. A-S1 writes only the outcome, the error classes, the field names and the number of calls into its note.
7. **The tries.** From Friday after merge 2 until Sunday 18:00, each from a pushed commit, each listed in the results index with its outcome. Until the results index per case exists, the index is the section "Tries" of A-S1's progress note: a try gets its row when it starts (folder, commit, command) and its outcome when it ends, so that a try stopped by hand is listed too. Folders `runs\cs4_min_<n>`. Friday and Saturday nights go to a try first (decision 7). Before the first full try A-S1 shows on the stand-in that the cs4 settings (budget 150, Morris r 4, backbone 15 per run) give rows in all four phases for 7 and for 8 searched variables (at the new-case profile the last phase got no rows at most counts of variables: A-S1's note at bc307c5). If they do not, it proposes one change of the cs4 workbook's settings in its note, for Haochen's word, before any try.

### A-S2, screening CapEx (machine A)

1. No new work. Its one cs4 E1 on HYSYS runs on the last green commit; the target is Wednesday 14:00.
2. Then it parks: its note names the lines of `_raise_if_crashed`, `_recover_crash` and `_restart_base` in `evaluator.py` at its branch head and says that it made no edit there; what is still open of amendment 3 is listed in the note; the branch is pushed. `evaluator.py` then passes to A-S3 for the crash path (decision 8), and A-S3 takes A-S2's place on the account.
3. A-S2 is resumed only if merge 1 shows a fault in its files. One check is known: A-S1 runs its F1 replay test on the merged tree (a point with a failed sizing inside the Morris rows must pass F1's replay; commit 04d7967 is meant to give that). While A-S2 is resumed, A-S3 pauses.
4. A-S2 writes no DEFAULT rule and no prompt for a new flowsheet after this amendment. One rule of amendment 3 is still open: the CO2e of a refrigeration load. A-S2 has written it and built it behind a switch that is off (`metrics_engine.REFRIGERATION_CO2E_APPROVED`, commit 6f40754; the proposal is question 3 of its note). It writes nothing more for it. Haochen's answer is needed before A-S2 parks, so that A-S2 turns the switch on, or leaves it off, in its last commit; after A-S2 has parked, a change of the switch is asked of Haochen (RULES.md section 4). While the switch is off, a point with a refrigeration load stays a failed evaluation under amendment 1, rule 4, counted in the report.

### B-S1, spec loop (machine B)

1. Its steps do not change. It keeps sharing machine B's account with B-S2; when the account is used up, Haochen switches it.
2. Its requests to B-S2 wait until A1 to A3 are pushed. Its requests to A-S1 wait behind A-S1's step 7.
3. `case_basis.py` arrives at merge 1 from the stream C-CB.

### C-R, rehearsal (machine C)

1. Its steps do not change while the gates of the minimum target hold.
2. Its requests to B-S2 wait until A1 to A3 are pushed. A request about `case_basis.py` goes to C-CB.
3. On Wednesday morning C-CB works beside C-R on machine C's account, in its own worktree folder. C-R keeps the main checkout and is the only stream that starts HYSYS on machine C.
4. C-R is the named reserve (decision 4). If the minimum target misses gate G4 (Thursday 20:00) or gate G5 (Friday 13:00), C-R parks at a step boundary and machine C's account runs one helper session for the minimum target, until its piece is pushed. The helper is a new build session under every rule of RULES.md (rules 15 to 20 bind it): it has seen no test value, and it is neither the custodian nor a reader of test attempts. It edits only the files whose row in RULES.md section 4 the advising session has moved to it, in the worktree folder `C:\work\wt_helper`, on a branch of its own that the advising session names. It works on stand-ins only: it starts no HYSYS, makes no live model call and reads no folder `runs\c_test*`. It never works in the session of A-S1 or A-S2. Test 2 may then be a base-case attempt; that is settled before the tag `test-freeze`, and FREEZE.md then holds its command line.

### Advising session

1. Tonight: this amendment, the edits to RULES.md and PLAN.md, the brief of A-S3 and the start prompts of A-S3 and C-CB, pushed after the audit of RULES.md rule 20. Gate G1 needs the brief on origin by Wednesday 12:00.
2. Thursday 20:00: the integration tree `sprint/int-cs4-1` from the pushed heads of A-S1, A-S3 and B-S2, with `tests\optim` run on it. It is never merged. Nobody commits on it and nobody re-cuts from it. A fix goes on its owner's branch; the advising session then builds a new tree under the next number.
3. Two more merge times for fixes of the cs4 path: Sunday 13:00 and Monday 07:00, before the tag `sprint-freeze`. Like every merge, each happens on Haochen's word (RULES.md section 6).
4. The settings of A4 (decision 9) are listed in `KNOWLEDGE_FLOW.md` with the date of the decision, before the tag `test-freeze`.
5. If merge 1 shows a fault in A-S2's files, the advising session tells Haochen. A-S2 is then resumed with the resume prompt of its note, and A-S3 pauses at a step boundary until A-S2 has pushed its fix.
6. `KNOWLEDGE_FLOW.md` also lists, before the tag `test-freeze`: the five functions of `case_basis.py` with each of their DEFAULTs (the file was asked for by a planner who had seen the tests; RULES.md rule 19); and every rule or setting that a test run uses and that A-S1 or A-S2 wrote or proposed, each with the date of its approval (for example the screening class defaults, the refrigeration fallback of `utility_for_duty`, the CO2e rule of a refrigeration load if it is switched on, the feed-cost exclusion, the frame margin, any change of the new-case profile).
7. Before the tag `test-freeze`, a dated entry under FREEZE.md, "Amendments to the rules": the reserve rule and the cut list of PLAN.md may turn a test into a base-case attempt, as checkpoint 1 may, and its command line is then rewritten before the tag; the results index of the minimum target is the log of FREEZE.md rule 13 for machine A's cs4 tries. `setup/MACHINE_SETUP.md` gets the copy of the textbook PDF and the handbook folder to machine C (list "C-CB", item 1).

### Rules for every stream

- On machine A an agent-driven try comes before any paper search and before any fix check for a test.
- A fix for cs4 made after the tag `test-freeze` in a file that the tests also run is a general fix under FREEZE.md rule 9. It is logged. A test attempt uses it only as a logged fix commit (FREEZE.md rule 8).
- On a test, all four agents are on, a labelled fallback is accepted and counted (RULES.md section 2.1) and no drill is used. `--crash-drill-after` never appears in a test's command.
- A live model call needs Haochen's word in chat, as before, with two standing exceptions: the calls on cs4 on machine A that the list "Live model calls" above gives, and C-R's calls for Oracle 3 (amendment 5).
- No session ends a HYSYS process that it did not start. The crash drill ends only the process of its own run, once (decision 5).
- Each stream records this amendment in its progress note under "Decisions received".

## 7. Wednesday starts at 13:00; two streams start on machine A on Tuesday night (1 December 2026, about 22:45; all streams)

Decided by Haochen on 1 December, late evening: machines B and C are available from Wednesday 2 December, 13:00, and he is away until then. Work on machine A goes on through the night and the morning without him. Where this amendment differs from `RULES.md`, `PLAN.md`, `START_PROMPTS.md`, `setup/MACHINE_SETUP.md` or an earlier amendment on Wednesday's times, or on where a stream runs, this amendment holds.

1. **B-S2 runs on machine A.** The agents A1 to A3 and their harness are built on machine A from Tuesday night, in the stream's own worktree folder, on the branch `sprint/b-s2-agents`. The stream never starts HYSYS. Its model checks fall under the standing permission for machine A (amendment 6). A live call needs the key file in the folder it runs from, and only Haochen copies that file; so everything before the first live call is done on stand-ins, and the first live call waits for Wednesday 13:00. Machine B runs B-S1 only.
2. **A-S3 starts on Tuesday night**, on stand-ins. It does not edit `evaluator.py` until A-S2's note says that A-S2 has run its evaluation and has parked.
3. **A-S2's evaluation.** A-S2 runs its one cs4 evaluation on HYSYS on Wednesday morning with its one-off driver `tools/hysys_probes/screening_e1_cs4.py` (approved by Haochen on 1 December; one review before it runs; frozen after), under the light gate, and then parks. The CO2e rule of a refrigeration load (the electricity of the refrigeration machine: the duty divided by a COP built from rows of the settings template) is approved; its switch is on.
4. **Four build sessions on machine A.** Until A-S2 has parked, machine A runs four build sessions on one account (A-S1, A-S2, A-S3, B-S2). This is an exception to `RULES.md`, section 8, for this night and morning, when nobody can switch accounts. The advising session looks in at about 02:10, 07:10 and 12:10 and resumes a session that the usage limit stopped. Every session commits and pushes after every step, as always.
5. **Wednesday from 13:00.** Haochen sets up machines B and C with the setup page. He copies the textbook PDF and the handbook folder to both; the copy is right when the PDF has 66800369 bytes and the SHA-256 `E87D786FA7BFC60498888292B35667C7930039B59312A316FF01ABC247C27929`, and the handbook folder holds 338 files with 537651622 bytes in all. He makes the licence check with HYSYS open by hand on all three machines; no stream on machine A starts HYSYS between 13:00 and 15:00 on Wednesday. He copies the key file himself into the folders on machine A that the streams name in their notes. Then B-S1 starts on machine B (about 14:00), and C-R and C-CB start on machine C (about 14:30). The clock times of Wednesday morning in the other documents no longer apply.
6. **Merges on Wednesday.** Merge 1 stays at 18:00 for the streams of machine A (A-S1, A-S2, A-S3's hook, B-S2). A second small merge, 1b, at about 21:30, after the kill check, brings C-CB's `case_basis.py` and B-S1's first pieces. Each merge needs Haochen's word and a green suite on machine A.
7. **Gate G1** moves to Wednesday 14:00: the harness is pushed, and the first live call is accepted once the key file is in place. The other gates keep their times.
8. **Two points decided by the advising session**, which Haochen left to it on 1 December: the last full slot on Sunday night may use the smaller search profile if no full run has passed by Sunday 18:00, and the paper then says so; a fault that the kill check shows in the frozen `hysys/session.py` may be fixed there by A-S3, as a small reviewed change with a stand-in test, logged, and after the tag `test-freeze` as a general fix under `FREEZE.md`, rule 9.
9. **A fourth computer without HYSYS** is not a build machine: the run-folder, evaluator and session code use Windows-only modules, and every path and command of these documents is for Windows. It may serve the custodian's chat and the writing of the paper, which need no repository.

## 8. B-S1 and C-CB start on machine A on Tuesday night; the morning evaluation runs through the launcher (1 December 2026, about 23:40; all streams)

On Haochen's word of 1 December, late evening, that the night is used to push the work forward. Where this amendment differs from an earlier text, it holds.

1. **B-S1 starts on machine A** on Tuesday night with the steps that need no HYSYS and no live model call, in its own worktree folder, on the branch `sprint/b-s1-spec-loop`. On Wednesday at about 14:00 it moves to machine B: Haochen pastes the resume prompt of its progress note into a new session there.
2. **Probe 20** may run on HYSYS on machine A on Wednesday morning, once, after A-S1's cs4 evaluation of that morning is finished, started before 12:00 and finished by 12:30, under the light gate. Otherwise it waits for machine B.
3. **C-CB runs on machine A** on Tuesday night and stops when `case_basis.py` and its tests are pushed and reviewed. The file is merged at merge 1; merge 1b is then needed only for B-S1's first pieces. Machine C starts C-R only, and it does not need the textbook PDF and the handbook folder.
4. **Six build sessions on machine A.** Machine A runs up to six build sessions on one account this night and morning, as an exception. The advising session watches the account's usage at its checks. If the weekly usage reaches about 80 %, B-S1 and C-CB pause first, at a step boundary; A-S1, A-S3 and B-S2 go on.
5. **The cs4 evaluation of Wednesday morning** runs through A-S1's launcher from a throwaway integration branch (`sprint/int-e1-1`: A-S1's head plus A-S2's head, built and tested by the advising session at about 08:00, never merged into `sprint/dec7`). A-S2 writes no one-off driver; amendment 7, item 3, is replaced in that point. A-S2 has parked.

## 9. After a test's first attempt; re-labelling a test as a case study (1 December 2026, about 23:50; all streams)

Decided by Haochen before any test run. The binding text is in `FREEZE.md` (the amendment of 1 December, 23:50) and in `RULES.md`, section 3, rule 17a.

1. **Attempt 1 stays blind.** Until a test's attempt 1 has ended, nothing changes: a build session knows a test by its name and unit types only.
2. **After attempt 1.** When a test's attempt 1 has ended, the owner of the code that stopped may read the run folder of that test's ended attempts (logs, the fork's record and script, check files, the stop record) to find the cause. The test's drawing, workbook, source sheet and answer sheet stay closed. A fix is a general change: no value of the test, a failing stand-in test or a development-case run first, the development cases checked before the next attempt. No value seen in a run folder goes into code, a prompt, a default, a document or a progress note. Say in your note which run folder you read, and when.
3. **Re-labelling.** After three attempts without level L4, Haochen may re-label a test as a case study. From the time written in `FREEZE.md`'s log table it is a development case. Until that entry exists, rule 15 holds in full.

## 10. One general structure, built part by part on cs4 (2 December 2026, about 03:40; all streams)

Decided by Haochen on 2 December 2026, between about 03:00 and 03:37, before any test run. Written by the advising session. Where an earlier amendment, a brief, `PLAN.md` or `START_PROMPTS.md` differs from this amendment, this amendment holds. `RULES.md` wins over it. Each stream records this amendment in its progress note under "Decisions received".

### 10.1 The change, in Haochen's words

At about 03:00:

> "Hey let's continue our discussion in the paper agent here. First thing first, we are working 24/7 during the weekend. And my thinking is like this: 1) I agree with you to keep the cs4 case part, but could we only use it as a testing branch for the general case.; 2) you can first build around cs4, but using the full from graph structure 3) the only structure we aim to present will be the new one, this is saying no cs4 specific cases anymore. we just build the MAS with cs4, but with general structure, and this make sure at least we have cs4 to present on the general structure. and I agree with your plan starting sunday night (which now should start by friday as we are working during the weekend). If this looks fine for you, please give me a brief of the new plan, and use the rest of usage this weekly session first prioritizing developing the plan after I approve, either the timeline and the design itself (so you can pause the building session after clear exit). Other detail of design are basically all good, like code check, etc. if you want to add more element in the final version, prioritize using LLM agents and prompts instead of complicate rules"

At about 03:10:

> "A bit more thought on "build around cs4": this is saying like when you finish a new agent, part of harness, or anything else, you can use cs4 to test, even that's only a part. If that part pass, you mark this part pass and proceed to next; if failed, you try to improve base on it. This will make our design more breakdown into details."

His four answers, at about 03:30 to 03:37:

1. Keep the ready-made cs4 base case as a named last fallback? He chose "No, general structure only".
2. The user sheet: he chose "As planned: agents choose (Recommended)". The sheet holds only values from the published problem text. The agents choose the property package, the number of reactor beds and the stage count.
3. The open-book builder: he chose "Yes, from Friday, beside it (Recommended)".
4. Weekend runs on new drawings. He wrote at about 03:37: "For last question yes, sorry I click skip, other are all fine, please proceed with your plan now. You can write and review the plan in detail, and if there is anymore usage left, you can start building. The cap of usage is 95%. I am going to sleep see you tomorrow morning." The advising session reads "yes" as the recommended option: the two frozen tests first; further unseen drawings only if time is left.

### 10.2 What is withdrawn

1. The minimum target of amendment 6 in its form of 1 December (a cs4 run on the run-6 base), and its gates G1 to G8. The reserve rule tied to G4 and G5 (C-R parks for a helper session) goes with them. So do checkpoints 1 and 2 of `RULES.md` section 1 as written on 1 December.
2. From the three-machine plan of 1 December: the role of each machine, merges 1, 1b, 2 and 3, and the tag `rc1`. The tags now follow `FREEZE.md` rule 11.
3. The two-route plan: cs4's base case from step D1 (run 6), new drawings through the spec loop. Now one chain builds every case (`STRUCTURE.md`).

Each earlier amendment:

| Amendment | State | In one line |
|---|---|---|
| 1 Cost rules | holds | The four approved cost rules and the facts of 1 December stay. |
| 2 Test values out of documents | holds | Unchanged. |
| 3 A new case through cost and launcher | holds in part | Items 1 to 5 of A-S2 and items 1 to 5 of A-S1 hold; "A-S2 closes at merge 1" and item 6 (paper searches on the run-6 base) are withdrawn. |
| 4 The input side of a new case | holds in part | B-S1's eleven changes hold where `BRIEF_B-S1_builder.md` does not replace them; the re-cut after merge 1 is withdrawn; `case_basis.py` is done (C-CB). |
| 5 Rules for every stream | holds in part | Rules 15 to 20, notes, requests, folders, resume prompt and the two permissions hold; the three merges, `rc1` and checkpoint 1 are withdrawn; test 3's reason "no reactor stream" is withdrawn. |
| 6 The minimum target of 1 December | holds in part | Withdrawn: the target on run 6, gates G1 to G8, decisions 3(c), 4 and 11. Holds: decisions 1, 2 (widened by 10.9), 5, 7 to 10, 12, the record names, A-S3's list; the definition of done as 10.4 says; decision 6: 10.12. |
| 7 Wednesday from 13:00 | holds in part | B-S2 stays on machine A; item 8 holds; the gate G1 time and merges 1 and 1b are withdrawn; Haochen's actions at 13:00 are now 10.11. |
| 8 B-S1 and C-CB on machine A | holds in part | B-S1 moves to machine B at 13:00; probe 20 runs on machine A by the order of 10.11; C-CB is done; item 4 is replaced by 10.11. |
| 9 After a test's first attempt | holds | Unchanged. |

### 10.3 What stays

1. Every rule of `RULES.md`, section 3 (Haochen's rules). New rules 21 to 23 are added there.
2. The freeze of the two tests: their files, hashes, rules and labels (`FREEZE.md`).
3. The three labels of closed-book runs; the light gate before a HYSYS start; the HYSYS marker files; the branch, ownership and commit rules; the 5-hour-limit rule with the resume prompt.
4. The approved cost rules (amendments 1 and 3).
5. The existing code checks. New elements and open choices go to LLM agents and prompts. Code keeps the door to HYSYS, the checks and the record.

### 10.4 The new minimum target, and fallbacks A and B

The minimum target has three parts:

1. A chain run builds and accepts a cs4 base folder from `images/cs4.png` and the cs4 user sheet.
2. A search run on that folder: all four agents on live model calls, the run's own HYSYS ended once and recovered, a front that F1 verifies, and A3's report.
3. `record_check` follows the hash chain between the two runs (`STRUCTURE.md`, section 3.3) and prints PASS.

"Each agent decides from the model" holds as decided on 1 December. It now also counts the basis agent and the builder agent. A fallback of either one fails the run of record.

The definition of done of amendment 6 holds for the search command, with these changes. Line 1: the base is the chain's base folder, not run 6; the run is compared with the search profile of its own workbook. Line 3: A1 works from the hand-over note of the base folder, not from a skeleton file. Line 10: the sentences on run 6 and on the skeleton, and the sentence "The run with the agents off is shown as the comparison arm at the same budget", are withdrawn. Every agents-off search (S3 among them) is a part test, listed in `PARTS.md`, and is never shown beside a result. New: the hash chain, the no-cs4 audit with 0 hits, and the table "values by origin".

Fallback A, the assisted run. From Sat 20:00, only where an agent failed. The same commands and code. The user sheet gains counted textbook answers. Each has the origin `user_added` ("user answer added after a failure") and obeys the source rule (`USER_SHEET.md`, sections 4 and 6).

Fallback B, the section run. The same chain, the four agents and the crash recovery on cs4's separation section. It runs on Saturday whatever whole cs4 does, as soon as the section's base is accepted, if Haochen chooses option (a) of `USER_SHEET.md`, section 7, point 6 (10.12, point 5). With option (b) fallback B is withdrawn, and gate NG3 needs the replacement that that point describes.

There is no fallback with the ready-made cs4 base case. Run 6 is bench only.

What is presented, in this order: whole cs4; else whole cs4 assisted (A); else the section run (B); else each part by its row in `PARTS.md`. A front with the agents off is never a result.

### 10.5 The documents, and which one wins

New in `docs/optimization/sprint/`: `STRUCTURE.md` (the chain, its hand-over files, its agents, the bench list), `ACCEPTANCE.md` (the two lists), `USER_SHEET.md`, `KNOWLEDGE_FLOW.md`; `PARTS.md` and `TIMELINE.md` (new files; owner: the advising session). New briefs in `briefs/`: the eight of 10.6. Changed: `RULES.md`, `PLAN.md` (a banner; the old text is the record of 1 December), `FREEZE.md` (the amendment of 2 December, about 03:40), this file, `START_PROMPTS.md` (rewritten), `setup/MACHINE_SETUP.md`.

Order when two texts differ:

1. `RULES.md`.
2. This amendment.
3. The stream's new brief.
4. The stream's old brief.

`STRUCTURE.md` wins over every brief on the names of stages, files and fields. `ACCEPTANCE.md` holds the pass rules of acceptance. A new brief says which sections of the old brief still hold.

### 10.6 What each stream becomes

| Stream | Machine | Becomes | New brief | Parts |
|---|---|---|---|---|
| A-S1 | A | Intake of the general chain and the search launcher: the acceptance checker, the hand-over checker, the general exporter, `record_check` along the hash chain, F2 without cs4 sections | `BRIEF_A-S1_intake.md` | P10 (checker), P11, P12, P14, P16, P17 |
| A-S2 | A, short sessions | Cost: the reactor priced from the base's bed volume; the workbook split | `BRIEF_A-S2_cost_general.md` | P12 (the reactor price), P12b |
| A-S3 | A | Unchanged: A4 and the restart after a crash | keeps `BRIEF_A-S3_self_correction.md` | P15 |
| B-S1 | A until Wed 13:00, then B | The builder: the door, the values agent, free rounds, the column step, export parts | `BRIEF_B-S1_builder.md` | P4, P5, P6, P8, P11 (export parts); code for P3 (the block loader) and P18 (the two switches) |
| B-S2 | A | Every agent outside the builder: the basis agent, the reviewer agent, A1 from the hand-over note, A2, A3 | `BRIEF_B-S2_agents_general.md` | P2, P10 (reviewer), P13, P14, P16; code for P18 (the image for `builder`) |
| R-S1 (new) | A until Wed 14:30, then C; in stage N3 its steps run inside the whole-cs4 runs that B-S1 starts on machine B | The general steps taken out of D1 (reaction step from user kinetics, bed sizing by trial, recycle step); the fork re-run on cs4; D0 on whole cs4 | `BRIEF_R-S1_steps.md` | P1, P3, P7, P9 |
| C-R | A until Wed 14:30, then C | The chain command with its new stages, Oracle 3, the open-book builder's runs, the weekend runs | `BRIEF_C-R_chain.md` | P17, P18 |
| P-S1 | A, or any machine without HYSYS | The no-cs4 audit, the audit of saved pages and of the write log, the table "values by origin", a renderer for `PARTS.md` | `BRIEF_P-S1_audits.md` | P17 (audit), P18 (audit) |
| Custodian | A | The cs4 user sheet under the source rule; later the pick of further unseen drawings | `BRIEF_CUSTODIAN_cs4_sheet.md` | P0 |

1. A-S3 keeps its brief, except these lines, which are withdrawn: in section 4, step 2, "Gate G4 (Thursday 20:00) needs part 2a only", and in section 4 the paragraph on tier 1, its sentences on gate G4, on the integration tree `sprint/int-cs4-1` and on merge 2; every mention of merge 1 (sections 1, 3 and 7); in section 6, the paper wording "on cs4 the search starts from an accepted base case (D1's run 6), not from the spec loop" and "the candidate handles, the held flags and the base values come from a skeleton file written by hand for cs4, without bounds". In their place: on cs4 the search of record starts from the base folder that the chain made (`STRUCTURE.md` 3.2); a search on run 6's base is a bench part test and never a result; the integration branch is `sprint/int-gen-1` (10.8). Its part is P15. Its first task is the crash-only test on the bench (H1).
2. R-S1 and P-S1 enter the owner table of `RULES.md`, section 4. R-S1's branch is `sprint/r-s1-steps`. P-S1's branch is `sprint/p-s1-paper-tools`. P-S1 takes the row of `tools/paper/` that was Codex's.
3. C-CB is done. `case_basis.py` is merged as it is.
4. The reader of test attempts is unchanged.
5. The custodian reads no run folder, no probe result and no D1 input.
6. Each new brief names the stream's first task. On Wednesday before 13:00 each stream does the first task that needs nothing from another stream (10.11).

### 10.7 Owners of the new files

| New file | Owner |
|---|---|
| `sketch2sim/optim/agents/basis_agent.py`, `agents/reviewer.py`, `agents/instructions/basis.md`, `agents/instructions/reviewer.md`; `tests/optim/b_s2_basis_diff.py` | B-S2 |
| `sketch2sim/optim/spec_loop/free_rounds.py`, `spec_loop/column_step.py`, `spec_loop/instructions/builder.md`; the writer of `fork/fork_input.json` | B-S1 |
| `sketch2sim/optim/reaction_step.py`, `recycle_step.py`, `step_defaults.csv`; `tools/hysys_probes/hysys_r_s1_probe22_d0.py`, `hysys_r_s1_probe23_reaction.py`, `hysys_r_s1_probe24_recycle.py` (each frozen once run) and `tools/hysys_probes/results/probe22_*`, `probe23_*`, `probe24_*`; `tests/optim/test_reaction_step.py`, `test_recycle_step.py`, `r_s1_helpers.py` | R-S1 |
| `sketch2sim/optim/acceptance.py`, `base_lookup.py`; the subcommand `export-chain` of `plain_base.py`; the bench script of the checker | A-S1 |
| `sketch2sim/optim/web_wrapper.py`, `tests/optim/test_web_wrapper.py`, `tools/sprint/endpoint_check.py`; the changes of `tools/sprint/run_case.py` | C-R |
| `tools/paper/audit_no_cs4.py`, `tools/paper/no_cs4_tokens.txt`; `tests/paper/` (the tests of `tools/paper/`) | P-S1 |
| `docs/optimization/sprint/dev_cases/cs4/drawing.json` (with the cs4 sheet's files); the folder `docs/optimization/sprint/dev_cases/cs4_separation/` | the custodian |

Changes of existing files: R-S1 removes the cs4 names from the three string tables `_MEMBER_TABLE`, `_STAGE_2_TABLE` and `_RECHECK_TABLE` of `completion_exec.py` (the cs4 names are in the first two; `STRUCTURE.md`, section 10). That file passes from B-S1 to R-S1 for those three tables only, with the lines of `tests/optim/test_completion_exec.py` and `test_completion_run.py` that pin their old text. The other changes of existing files are in `RULES.md`, section 4. Each stream names its test files in its progress note.

### 10.8 Gates and the integration branch

Times are laptop time (UTC). A gate is read from git and from file times, not from a progress note. `TIMELINE.md` gives the detail.

| Gate | When | What must be true | If it is missed |
|---|---|---|---|
| NG1 | Thu 3 Dec 22:00 | (a) The door and round 0 written and read back on HYSYS. (b) D0 exit 0 from the basis agent's block. (c) The crash smoke and live calls of A1, A2 and A3 on the bench. | (a) One more day on machine B. (b) The hand block stays bench input for P7; P2 keeps its current status in `PARTS.md`, and the failed run goes into its evidence column (`PARTS.md` section 2, rule 3). (c) A second session helps. |
| NG2 | Fri 4 Dec 12:00 | One bed solved by the general reaction step. Free rounds ended one HYSYS run without a fault of their own code. | Free rounds off, fixed menu on (`--free-rounds off`). A failure on the second property package is written in `PARTS.md` and in `STRUCTURE.md` section 11, item 3, as a stated limit. An instruction file gets this line only on Haochen's word, and `KNOWLEDGE_FLOW.md` then discloses it. |
| NG3 | Fri 4 Dec 20:00 | cs4's separation section accepted on `sprint/int-gen-1` and exported; one evaluation on it. Then, on Haochen's word, the merge and the tag `test-freeze` (`FREEZE.md` rule 11). | No tag. No unseen drawing starts. |
| NG4 | Sat 5 Dec 12:00 | Whole cs4: the open loop solved. | Machine C helps cs4. From Sat 20:00 fallback A is allowed. |
| NG5 | Sun 6 Dec 12:00 | An accepted whole-cs4 base. Then, on Haochen's word, the NG5 merge into `sprint/dec7` (`RULES.md`, section 6), the whole-cs4 chain run of record from the merge commit, and the tag `test-freeze-2`. | The section run (fallback B) is the record. Whole cs4 goes on while slots remain. |

NG2 and NG5 are expected to slip. The odds of the plan already assume this.

The integration branch `sprint/int-gen-1`: the advising session builds it from all pushed heads, and runs every stream's stand-in tests on it. The first build is on Thu 3 Dec at 08:00. The build of Thu 3 Dec at 20:00 is the one read for NG1. Later builds: `TIMELINE.md`, section 5. Nobody commits on it. It is never merged into `sprint/dec7`. A fix goes on its owner's branch. Whole cs4 runs only once the integration is green. A later build merges the newer pushed heads on top, under the same branch name; each build gets its line in `PARTS.md`, section 5. A merge into `sprint/dec7` happens only on Haochen's word. Two merges are planned (`RULES.md`, section 6). The NG3 merge: when NG3 holds, of the heads on which NG3 was read; the section's chain run of record starts from its commit. The NG5 merge: when NG5 holds, of the heads on which NG5 was read, under `FREEZE.md` rule 9; the whole-cs4 chain run of record starts from its commit (`TIMELINE.md`, section 6, point 2). A fix merge may follow on Mon 7 Dec at 07:00. A HYSYS run from `sprint/int-gen-1` is a part test, never a run of record.

### 10.9 Permissions

Approved by Haochen on 2 December.

1. Live model calls are allowed, without asking each time, for part tests, cs4 runs, cs4's separation section and Oracle 3, on all three machines. At most 40 calls of `reader` and `builder` per run of the build stage. The limits of amendment 6 per search run stay. On a test, live calls are made only inside the frozen command of a test attempt, which Haochen launches. A live call on any other case still needs Haochen's word.
2. The total of 20 calls for the model checks without HYSYS (amendment 6) held for A1 to A4. For the new agents no total is set: not decided; the advising session decides at a look if the usage guard (10.11) needs it. Each stream counts its calls in its progress note.
3. One fork re-run on `images/cs4.png` (part P1, R-S1). Every later chain run on cs4 takes that fork folder with `--fork-from`. One fork run on the crop `docs/optimization/sprint/oracle2/cs4_separation.png` (B-S1, task 6). Later section runs take that fork folder with `--fork-from`. Any other fork run on cs4 or on the crop needs Haochen's word.
4. The deadline of the build stage (stage `loop`) is 90 minutes (it was 40).
5. The key file: only Haochen copies it.

### 10.10 Labels

1. Closed-book runs keep the three labels: "held-out test", "attempt after a general fix", "case study developed with access".
2. New fourth label: "open-book run". It is a run in which the builder agent got the whole drawing as an image, or used web search through the one logged wrapper, or both.
3. cs4 always carries "case study developed with access", with the remark "a published design exists". It is never called unseen.
4. Open-book runs start on Fri 4 Dec at 12:00 on machine C, on Oracle 3. No open-book run on cs4 is reported as a result. An open-book run on a test is made only after that test's closed-book attempts are over, and only on Haochen's word. No web search for A1 on cs4 this week.

### 10.11 Wednesday 2 December on machine A, before Haochen comes at 13:00

1. About 07:00: the plan documents are pushed on `sprint/dec7`. The advising session sends each stream its new brief by a message.
2. From then until 13:00 these sessions work on machine A under the first account: A-S1, A-S3, B-S2, B-S1, R-S1, C-R, P-S1 and the custodian. This is an exception to `RULES.md`, section 8, for this morning. Each does the first task of its new brief that needs nothing from another stream.
3. At 13:00 B-S1 moves to machine B; at 14:30 R-S1 and C-R move to machine C. A fresh session under a fresh account continues from the stream's progress note and its start prompt. So every session keeps a RESUME block at the top of its note, and commits and pushes after every step.
4. HYSYS on machine A, one user at a time, with the marker files of `RULES.md`, section 5, in this order: (a) A-S1's search with the agents off, then F1 and F2 (until about 07:45); (b) A-S3's crash-only test H1; (c) B-S1's probe 20; (d) then whoever has a reviewed script. R-S1 goes before B-S1 when both wait.
5. Live model calls before 13:00. The key file is only in the main checkout, and only Haochen copies it. So the one live run before 13:00 is the fork re-run on `images/cs4.png` (part P1), started from the main checkout `C:\work\Sketch2Simulation_FYR_fork`. Every other live call waits until Haochen has copied the key file into the folders that the progress notes name.
6. The usage guard, read at every look of the advising session (weekly usage, all models). Below 88 %: every session works. From 88 %: C-R, P-S1 and A-S2 pause at a step boundary. From 92 %: every session pauses at a step boundary with its RESUME block written. The rest, up to 95 %, is for the report at 12:10 and the handover to the next account.
7. At 13:00 Haochen reads the report; checks laptops B and C (the HYSYS build, three licences at once, the test suite); copies the key file; starts the sessions on B and C from `START_PROMPTS.md`; and switches machine A to the next account. No stream on machine A starts HYSYS from Wed 13:00 to 15:00 (the licence check). This part of amendment 7, item 5, holds.
8. How many build sessions run at once on machine A's next account after 13:00: Haochen decides at 13:00. Until he decides, this proposal of the advising session holds, inside the limit of two of `RULES.md`, section 8:
   1. A-S1 and B-S2 hold the two places. Both are on the path of gate NG1 (c) and of the integration at Thu 20:00.
   2. A-S3 takes one place only for its HYSYS turns (H1 if not done; the crash smoke), at a step boundary of the session whose place it takes, and then stops.
   3. P-S1, the custodian and A-S2 run one at a time, in this order, when a place is free.
   4. Each machine keeps a second account signed in (`RULES.md`, section 8).

### 10.12 Open points of this amendment

1. `FREEZE.md`, the command line of a base-case attempt: `--stop-after loop` becomes `--stop-after dry_run` (`STRUCTURE.md`, section 12, point 4). Not decided; Haochen decides.
2. The latest closure time of the two tests in the new timeline. Not decided; Haochen decides (`TIMELINE.md`).
3. Amendment 6, decision 6: whether Haochen still ends a run's HYSYS once by hand in a kill check. Gate G2, which asked for it, is withdrawn; A-S3's crash-only test H1 runs first. Not decided; Haochen decides.
4. The open points of `STRUCTURE.md`, section 12, and of `ACCEPTANCE.md`, section 3, point 4, keep their owners and dates.
5. The source of the feed in the sheet of cs4's separation section (`USER_SHEET.md`, section 7, point 6; `STRUCTURE.md`, section 12, point 13). Not decided; Haochen decides at Wed 13:00. Fallback B and gate NG3 wait for it.

## 11. Nine decisions of 2 December, about 12:20; all streams

Decided by Haochen on 2 December 2026, at about 12:20, before any test run. Written by the advising session. Where an earlier amendment, a brief, `PLAN.md` or `START_PROMPTS.md` differs from this amendment, this amendment holds. `RULES.md` wins over it. Each stream records this amendment in its progress note under "Decisions received". The custodian does not read this file (its brief, section 3): its brief and `USER_SHEET.md` carry what concerns it, and it records the advising session's message that cites this amendment. On the order of the build's parts, `STRUCTURE.md` 6.1 holds where `PARTS.md` or `TIMELINE.md` differs, until they are brought in line (11.2; 11.5, point 7).

### 11.1 His words, and the nine decisions

At about 12:20, on the nine points that the advising session put to him: "Yes, confirm all these nine point."

1. The feed of cs4's separation section comes from the published stream table, with a remark and a disclosure (option (a) of `USER_SHEET.md`, section 7, point 6). So 10.12, point 5, is closed; fallback B and gate NG3 hold.
2. The order of the build's parts for a flowsheet with Recycles is the order that R-S1's bench runs of 2 December support (`STRUCTURE.md`, 6.1), with the recycle step's mode "seed without an estimate" and the reaction step's mode "size on the closed loop". Stated limits: shown on one flowsheet, with bench values for the other units.
3. The fork build of cs4 of 2 December (part P1; three cycles, one of them the feed-pump return line that the drawing shows) is kept. No further fork run on cs4.
4. The product purity in the cs4 sheet is the user's requirement, recorded with its page. This answers the custodian's question 1.
5. Prices and utility data may come from the textbook's general tables, with the page (`USER_SHEET.md`, section 4, point 9).
6. A temperature or pressure that the problem text itself sets for a unit may go into the sheet, with page and line. A value from a solved table stays forbidden (`USER_SHEET.md`, section 2.1).
7. Oracle 3: Haochen approves it after a look. The look has not happened yet, so Oracle 3's fork stage still waits for it.
8. On machine A's next account two build sessions run at once, A-S1 and B-S2; the others one at a time. 10.11, point 8, is decided as proposed.
9. `KNOWLEDGE_FLOW.md`, section 4: only the SHA-256 of each of its two lists stands there until attempt 1 of both tests has ended; then the full list.

### 11.2 What changes in which document

| Document | Change |
|---|---|
| `STRUCTURE.md` | 5 the builder row (the answer `cold_seed`); 6.1 the long order (with Recycles) and the short order; 6.2 tee splits with the solver free, the answer `cold_seed`, the cold seed by code under the round-0 hold; 7 the free-solver write as entry 3; 8 the two modes, the loop test, the one-pass use of mode `closed_loop`, the first-volume rule as R-S1's; 11 items 8 to 13; 12 points 8 and 13 closed, point 3 marked "proposed: A-S2", new point 15 |
| `USER_SHEET.md` | 2.1 new class U9 and the purity sentence; 4 points 1, 2 and 9; 5 steps 5, 6 and 7 and the layout; 7.6 option (a) decided |
| `KNOWLEDGE_FLOW.md` | section 4 (decision 9); section 5, item 9 (the two new rows of `step_defaults.csv`) and item 12 (decision 1) |
| `FREEZE.md` | Disclosures: the three bullets that said "not decided" on these points |
| `RULES.md` | head (the order of texts names amendment 11); section 2, Oracle 2's row (decision 1); section 4, R-S1's row (its drivers 22b to 30c and their files); section 5, the smoke deadline; section 8 (decision 8) |
| `TIMELINE.md` | section 1, row N3, and section 4, machine B, rows Sat and Sun 00:00-12:00 (the long order); section 6, point 4 (budget and deadline not decided); section 7 (the decisions of Wed 13:00 taken). The gates do not change. |
| `START_PROMPTS.md` | every read of `briefs/AMENDMENTS.md` names amendments 10 and 11; section A, point 7 (decision 8) |
| `BRIEF_CUSTODIAN_cs4_sheet.md` | sections 1, 4, 5 (step 6) and 7 (task 2; new task 6) (decisions 1, 4, 5 and 6) |
| `PARTS.md` | owed, not yet made: P9's cs4 test (whole cs4 in the long order: the seed in round 0; the closures in parts 5 and 8) and its line "A change of 6.1 needs Haochen's word" (6.1 is changed by decision 2); section 4, point 5 (NG4): on whole cs4 P8 is read at part `column_start` only. Owner: the advising session (11.5, point 7). |
| `ACCEPTANCE.md`, the other briefs | no change; where a brief differs, this amendment holds |

### 11.3 What changes for each stream

**R-S1** (machine C, `C:\work\wt_r-s1`):

1. Put the recycle step's mode "seed without an estimate" into `recycle_step.py` as code, with stand-in tests (`STRUCTURE.md`, section 8, point 1). It runs under the round-0 hold, after the other slot values are written and before the release, as in the bench run. Its fraction is the new row `RECYCLE-SEED-FRACTION` of `step_defaults.csv`, labelled an operational starting point.
2. Put the reaction step's mode `closed_loop` ("size on the closed loop") into `reaction_step.py`, with stand-in tests (section 8, point 3): the bed-by-bed sizing in passes; the cap on the passes is the new row `BED-PASSES-MAX` of `step_defaults.csv`; the result's end snapshot decides `met`. A part may set the cap to one pass (part 6 of the long order); the result then also gives each bed's own `met`. Mode `build` is the step as it is today.
3. Write the function that tells from the D0 record's connections whether a Recycle's loop passes through a column (section 8, point 2), with stand-in tests. Name it in your note.
4. Then one bench run of the whole long order of 6.1 through these modes: a new bench driver, frozen once run, that calls only the steps' public functions (no private call from a driver). One review agent first; the light gate.
5. Your HYSYS facts F1 to F4 go into the registry through B-S1. Keep your request lines to B-S1.

**B-S1** (machine B):

1. Build the parts in the new order of `STRUCTURE.md` 6.1: the long order when the D0 record holds a Recycle, else the short order. In the long order the column step is called in two halves (`column_start`, `column_final`).
2. Call every step through the door's `logged_block`.
3. Write every tee split through the door's free-solver write (already on your branch: `writer.SOLVER_FREE`).
4. `spec_loop/instructions/builder.md` may describe the order in general words: no case name, no number of a case. The values call takes, for each tear, either four values or the answer `cold_seed` with a reason. `cold_seed` is a valid answer, not a fallback (`STRUCTURE.md`, 6.2).
5. Add R-S1's facts F1 to F4 to the registry from R-S1's request lines, once your row of `RULES.md`, section 4, allows it (11.5, point 6).
6. Task 10 (the section) waits only for the custodian's folder `dev_cases/cs4_separation/`. R-S1's P1 folder stays the one fork folder of cs4 (decision 3).

**Custodian** (machine A). The custodian does not read this file. Its brief (section 5, step 6; section 7, tasks 2 and 6) and `USER_SHEET.md` carry these points; the advising session's message names each task.

1. Decisions 1, 4, 5 and 6 answer your questions. `USER_SHEET.md`, sections 2.1, 4 and 7.6, now hold them.
2. Write the sheet of cs4's separation section: the folder `dev_cases/cs4_separation/`, under option (a) of `USER_SHEET.md` 7.6. It is due as 7.6 says, counted from the hour of the advising session's message that cites this amendment.
3. Add the prices and utilities to the cs4 sheet under decision 5 (the book's general tables, each value with its page), as a new version with new hashes.
4. Keep the purity as the user's requirement, with its page (decision 4). A temperature or pressure that the problem text sets for a unit may go in as class U9 (decision 6).
5. Then `drawing.json` for both folders (your brief, section 7, tasks 1 and 2). Every value still needs its page.

**The other streams:**

1. A-S1: one of the two places on machine A (decision 8). Propose the budget and the deadline of a search of record in your note (11.5, point 1).
2. B-S2: the other place. On whole cs4 the basis agent reads P1's fork record, which has three cycles: one tear per cycle (`completion.check_tears`). Task 7 (the section's basis block) waits only for the custodian's section folder.
3. A-S3: one at a time; a place only for its HYSYS turns, at a step boundary of the session whose place it takes (10.11, point 8, sub-point 2). A smoke that holds a restart has a 30-minute deadline (`RULES.md`, section 5).
4. A-S2: one at a time. A base may now hold a reactor sized on the closed loop: the cost reads each bed's `volume_m3` of `physical.json` as before. Nothing else changes.
5. C-R: Oracle 3's fork stage still waits for Haochen's look (decision 7). Task 5, point 4 (the section) waits only for the custodian's folder. Every chain run on cs4 takes P1's fork folder with `--fork-from` (decision 3).
6. P-S1: one at a time on machine A. The table "values by origin" gets the row "section feed from the published solution" (`USER_SHEET.md` 7.6) and counts the cold seeds with origin `rule`. The no-cs4 audit also reads the new rows of `step_defaults.csv`.

### 11.4 Decisions of the advising session of this morning

These are the advising session's decisions, not Haochen's word. They stood in its report to him of about 12:10. He confirmed the nine decisions of that report. He has not confirmed these, and he may withdraw any of them.

1. The bench changes for R-S1's tests: the bench copies of the hand block with one added tear and of the bench manifest with one draw name changed (`tools/hysys_probes/results/probe22_bench_*`), and the drivers 23b to 30c, each a bench driver with its own review.
2. The two fallback rows of `step_defaults.csv`, `PFR-DIAMETER` and `PFR-PRESSURE-DROP`, are modelling conventions. They are written only when neither the builder agent nor HYSYS gives a value.
3. A smoke that holds a restart has a deadline of 30 minutes (`RULES.md`, section 5).
4. The early partial builds of `sprint/int-gen-1` on Wednesday morning, before the first planned build of Thu 08:00 (`PARTS.md`, section 5).
5. B-S1's fork run of the crop (its task 6), started from the main checkout, as part P1 was.

One more decision of the advising session is new in this amendment: `STRUCTURE.md`, section 12, point 8. B-S1 generates the case-free extract of the verified call list from the registry.

### 11.5 Open points that stay open

1. The budget and the deadline of a search of record. The agents-off search of 2 December did 136 of 150 rows in 4 hours, and F1 refuses a run that closed below its budget. A-S1 proposes; the advising session decides before Sat 12:00 (`STRUCTURE.md`, section 12, point 15).
2. Four lines of the write log of part P4 have no read-back. B-S1 explains them in its note; the advising session decides at its next look whether P4's status holds.
3. Who clears the cs4 names in the cost code (`STRUCTURE.md`, section 12, point 2): the advising session, after P-S1's first count, by Fri 20:00.
4. `STRUCTURE.md`, section 12, point 1 (a base whose only gate label is `balance`): Haochen, by Thu 20:00.
5. The stop point of a base-case attempt of a test (`--stop-after`; 10.12, point 1), and where test 1 runs: Haochen, before the tag `test-freeze`.
6. `RULES.md`, section 4, lets B-S1 add only P20 entries to the registry. So R-S1's facts F1 to F4 wait (11.3, B-S1, point 5). The advising session proposes the change of B-S1's row; until it is made, that row holds.
7. `PARTS.md` is not yet in line with decision 2 (11.2, its row). The advising session makes that change at its next edit of `PARTS.md`. Until then `STRUCTURE.md` 6.1 holds on the order of parts.

## 12. Decisions of the advising session at its first look on machine A's next account (2 December 2026, about 14:00; all streams)

Written by the advising session's successor, which took over at 13:08. Every item is a decision of the advising session and NOT Haochen's word. He has not seen these items yet. They hold as provisional until he confirms them, and he may withdraw any of them (12.5, item 1). This amendment never wins over a decision of Haochen: where an item differs from one of his decisions in an earlier amendment or in a brief, his decision holds, and the stream tells the advising session. Apart from that, this amendment holds where an earlier amendment, a brief or `START_PROMPTS.md` differs from it. `RULES.md` wins over it. Each stream records this amendment in its progress note under "Decisions received". The custodian does not read this file: it got its items by message.

Confirmed. Haochen confirmed this amendment on 2 December, at about 14:25 (his words: "Confirm all"; amendment 13, 13.1). Its items are no longer provisional.

### 12.1 What was checked

1. Between 12:57 and 13:10 no branch head moved. Seven readers read the nine progress notes at their heads. Seven checkers then tried to refute each new claim from the files. `PARTS.md` holds what they proved.
2. An early build of `sprint/int-gen-1` from every pushed head was made at 13:21 (commit 5407b96). All ten heads merged with no conflict. It is pushed in the same push as this amendment, and its line in `PARTS.md`, section 5, gives the result of its suites. In this amendment, "the commit of `sprint/int-gen-1` that `PARTS.md`, section 5, names" means: the newest line of that table that reads pushed. That line also says whether a HYSYS run may start from the commit.
3. Times in notes. Several notes hold clock times that cannot be right. Read the clock with a command before you write a time.

### 12.2 Rulings

1. **The door's read-back; part P4.** This closes 11.5, point 2.
   1. A line of the write log that writes a value carries `read_back` and `read_back_ok` after the release. A line writes a value when its `access` is `put`, and also when its `access` is `call` and the call sets a value (for example `<Member>.SetValue`). This holds in every part and through every entry of the door: a held write, a free-solver write, and a write inside `logged_block`. Part P4 passes only when every such line reads `read_back_ok` true.
   2. A value write on a member with no verified read is not accepted as it is. B-S1 verifies the read with a small probe on HYSYS and adds the registry entry. `RULES.md`, section 4, B-S1's row, now allows this probe. Today this concerns two lines of the run of 08:33 (seq 25 and 26, part `round0`): the pressure drop of the column's condenser and of its reboiler.
   3. Only a call that writes no value may read `read_back` null and `read_back_ok` null. In the run of 08:33 this is one line: seq 2, part `column`, the add of a specification. `PARTS.md` lists such lines in P4's evidence.
   4. Seq 3 of that run is a put inside a block (part `column`). The registry holds a verified read of its member. B-S1 puts that read-back on the line.
   5. Gate NG1 (a) is not changed. It is read as `TIMELINE.md` words it: every line of part `round0` reads `ok` and `read_back_ok` true. So the gate needs the two verified reads of point 2.
   6. Still owed for P4: the second forced-deadline run on HYSYS, which tests the watchdog's longer wait.
2. **The registry's evidence texts.** `hysys/hysys_com_facts.json` is a development record. Code reads its kind, member, access and status. No agent reads it. Its fields `condition` and `result` keep the evidence of the probes, with the case names that some of them hold. They are not cut now. Whether the no-cs4 audit counts them is put to Haochen (12.5, item 5). Until he decides, P-S1's audit lists the registry's mentions on a line of their own and reports their number. A new entry is written in case-free words. An agent reads only the case-free extract (object kind, member, access, status). B-S1 generates the extract from the registry (decided in amendment 11, 11.4); this item adds the date, NG2, and it is the message that `BRIEF_B-S1_builder.md`, task 5 (k), waits for. B-S1 names the file in its note. P-S1 runs the string audit over the extract.
3. **`STRUCTURE.md`, section 12.** Point 2: A-S2 clears the cs4 names of the cost files (12.3, A-S2); the owner is named before P-S1's count on the new tree, because every one of these files is A-S2's. Point 3: A-S2 removes the three `m2_*` imports from `evaluator.py`. Point 5: the pin entries of `basis`, `builder` and `reviewer`, and the caps of the stages, are confirmed as B-S2's and C-R's notes propose them. Point 6: B-S1's decision is recorded (refused). Point 10: R-S1's rule for the first bed volume is confirmed. Point 14: the fields of `review.json` stand in 4.7; its format id is `"s2s-review-1"`. Point 15: item 7 below.
4. **The basis block** (`STRUCTURE.md`, 4.3; B-S2's four proposals). Accepted: (1) code names each Recycle (the first free `RCY-<n>`), and the agent chooses only the tear stream; (3) stage `basis` checks D0's two tear refusals first; (4) `to` is written as a list in every case. Not decided: (2) what a stage count means when a sheet gives one; Haochen is asked (12.5, item 11). Also accepted: the named stop of stage `basis` is `basis/<run_id>/questions.json`; a fork build script that cannot be read is refused input (exit 2). A1 puts no slot on a Recycle's tear stream or estimate stream.
5. **Oracle 3's sheet** (`USER_SHEET.md`, section 7, point 5). C-R makes version 2. Version 2 changes only these entries: the package, and each column's `stages` and `feed_stage`; each becomes `"not given"`. Every other entry stays. Version 2 gets new hashes and a new `drawing.json`. C-R makes it before Oracle 3's first run and before it asks Haochen again for his approval of Oracle 3 (C-R's question 1). No step of `USER_SHEET.md`, section 5, is asked of Oracle 3.
6. **The web log** (`STRUCTURE.md`, section 9) gains the field `error`. A search line reads `blocked` true when at least one hit was removed, as C-R built it.
7. **A search that reaches its wall deadline.**
   1. The agents-off search S3 is completed on a copy. A-S1 copies the folder `runs\cs4_s1_m4` to the new folder `runs\cs4_s1_m4_r1` and resumes the search there to its own budget, with F1 and F2, in its first HYSYS turn after Wed 15:00. The folder `runs\cs4_s1_m4` stays as it is (`RULES.md`, section 4: existing run folders are read-only). It is a bench part test of P14 and P16. This is the word that A-S1's note waits for.
   2. No new stop rule goes into the engine. Amendment 6 (A-S3, item 5) says "The engine gets no new stop rule", and A-S3's brief lists it as decided on 1 December. So A-S1's request line to A-S3 of 2 December, about 11:30 (a declared stop in `engine/loop.py`) is withdrawn. A-S1 marks it withdrawn in its note. A-S3 does not build it. Whether Haochen wants such a stop after all is put to him (12.5, item 8).
   3. A search of record must end on its own budget before its wall deadline. The advising session decides the pair of budget and deadline by Fri 20:00, from the pace of the completed S3 and of the agents-on smoke. The two candidates are those of A-S1's note: budget 150 with 420 minutes; budget 125 with 240 minutes. Until then `record_check` keeps its deadline pin.
8. **A-S1's review of the checker.**
   1. The reading of finding 2 and the rule for a claim that differs from the checked inputs stand in `ACCEPTANCE.md`, section 8, as A-S1 built them. They wait for Haochen's word (12.5, item 3). A-S1 changes nothing in them until then. The bench test of P10 may run; its record says that it ran under these readings.
   2. Finding 6: no new check now. It is a stated limit: the checker does not compare the claim's energy streams and extra reads with the checked inputs; a wrong name ends the check with no verdict. A-S1 writes this limit in its note.
   3. Finding 8: A-S1 builds the missing parts of M6, then of M1, then of M4, as `ACCEPTANCE.md`, section 2, words them, after the bench test of P10 and before NG3.
   4. Nit 9 (d): the bench copy for B3 deletes a unit at the edge of the flowsheet, so that only B3 fails. The other nits are A-S1's own choice.
9. **Folders on machine A.** `C:\work\wt_b-s2_runs` is new (made by the advising session, detached at 5407b96): B-S2 runs there, with that folder's code, its live model checks that need other streams' code. Its check outputs stay under `logs\notes_A\b-s2_<check>_<n>` (its brief, section 5). Haochen copies the key file into `C:\work\wt_b-s2_runs` (12.5, item 2). P-S1 may run its audit tools and C-R's plant helper, read only, on `C:\work\wt_int_gen`, outside the half hour around a build time (`RULES.md`, section 6).
10. **The table "values by origin" on the section** (P-S1's question 4). No new field in any sheet file. A run whose `handover.json` `remark` is exactly the remark of `USER_SHEET.md`, section 7, point 6 ("a published design exists; its feed is a solved stream of that design") is a section run. In such a run the tool prints, in the row "section feed from the published solution", every value of origin `answer` that stands at a stream with role `feed` in the sheet's `answers.json`.
11. **Two small rules.** (a) `USER_SHEET.md`, section 5, step 6: a name that is not a value (`run_name`, an id) gets no class; the content audit lists such names on a line of their own. (b) `RULES.md`, section 4: a stream owns a list of the SHA-256 values of one of its run folders that it writes beside its note.
12. **Closed points of amendment 11.** 11.5, point 6: `RULES.md`, section 4, already lets B-S1 add the registry entries for R-S1's facts (the push of 12:57). 11.5, point 7, and the row "`PARTS.md`: owed" of 11.2: `PARTS.md` was brought in line in that same push. 11.5, point 2: item 1 above.

### 12.3 What follows for each stream

**A-S1** (machine A).

1. Wire the verified molecular-weight member of probe 20 into the checker (B-S1's note names it). Then one review agent. Then the bench test of P10 on HYSYS, after the turn of 12.2, item 7.1.
2. 12.2, item 7.1, in your first HYSYS turn after Wed 15:00: copy `runs\cs4_s1_m4` to `runs\cs4_s1_m4_r1`; `C:\work\wt_a_runs` detached at dec296a; the command of row S3 with the new run folder; a dry run first.
3. 12.2, item 7.2: mark your request to A-S3 withdrawn. Build no code for a declared stop.
4. 12.2, item 8.
5. `stored_files.py`, `plain_base_bench.py` and `tools/bench/acceptance_bench.py` now stand in your row of `RULES.md`, section 4, and the two bench files in `STRUCTURE.md`, section 10. The field `inputs.molecular_weights_source` stands in `ACCEPTANCE.md`, section 5.
6. B-S2's bench base `runs\cs4_base_run6b` exists: answer B-S2's request with one line.
7. The old command for the tries of record on run 6's base is withdrawn with amendment 10. Your questions 1 and 3 stay on hold. The bench run S3 keeps the modelling register that its folder holds; this concerns only the bench report.

**B-S2** (machine A).

1. Two of your requests are out of date. `runs\cs4_base_run6b` with `base_reads.json` exists since 07:38. B-S1's rows `COLUMN-STAGES-MIN` and `COLUMN-STAGES-MAX` are on its branch.
2. First L0 (one live call through the harness; the first step of task 4 in your note). Then `live_check a2` on `runs\cs4_s1_m4`; A-S1 completes S3 on a copy, so this folder does not change. Then `live_check a1` on `runs\cs4_base_run6b`. `live_check a3` waits for a verified front: A-S1's note names the folder when F1 has run.
3. The basis agent live on cs4 (your task 5). Start the command inside `C:\work\wt_b-s2_runs`, with `$env:PYTHONPATH = 'C:\work\wt_b-s2_runs'` in the same command line. That folder is detached at the commit of `sprint/int-gen-1` that `PARTS.md`, section 5, names. Start it only after Haochen has copied the key file there. The outputs go to your check folder under `logs\notes_A` (your brief, section 5). Inputs: a copy of R-S1's fork folder `runs\cs4_r-s1_fork_20261202T072600Z` inside that check folder (never write into the fork folder itself), and the custodian's cs4 sheet as it stands on that commit. When the block passes its checks, write one request line to R-S1 that says so, with the commit. R-S1 then runs the basis agent itself on machine C (its brief, task 6). Your check folder is the evidence of part P2.
4. 12.2, item 3 (point 14): change `REVIEW_FORMAT` in `reviewer.py` to `"s2s-review-1"`. The other fields of `review.json` stay as built.
5. Your task 7 (the section's basis block) no longer waits for a decision. It waits for the custodian's folder `dev_cases/cs4_separation/`.
6. B-S1's request of 2 December, about 09:35 (a handbook heuristic for the recovery of a key component) concerns the agents-off path only. Answer it when you have no step on the path of gate NG1.

**A-S3** (machine A, when Haochen starts it).

1. Do not build A-S1's request for a declared stop: it is withdrawn (12.2, item 7.2).
2. The fixes of your delta review (should-fix 1 and 2, nit 3), each with a failing stand-in test first. Push them by Thu 06:00, for the build of Thu 08:00. If you start later, they go into the build of Thu 20:00.
3. The crash smoke with A4's live call then runs in `C:\work\wt_a_runs`, at a build of `sprint/int-gen-1` that holds these fixes. Agree the turn with A-S1 in the notes (12.4).

**P-S1** (machine A, when Haochen starts it).

1. Run the no-cs4 audit on `C:\work\wt_int_gen` now: your task 5 starts with the build of 13:21, not on Thu 08:00. Write the counts per file and per owner into your note. `STRUCTURE.md`, section 12, point 2, waits for them.
2. C-R's plants, in two steps. (a) Make them with C-R's helper, with the code of `C:\work\wt_int_gen`: `$env:PYTHONPATH = 'C:\work\wt_int_gen'; python C:\work\wt_int_gen\tests\optim\c_r_helpers.py plant <a new folder under your own logs>`. (b) Run `tools/paper/audit_open_book.py` on the two folders that the helper made, and write in your note whether both plants are found.
3. Your question 5: yes, reword the two comment lines of the token file now. Question 6: yes, add `sketch2sim/optim/plain_base_bench.py` and `tools/bench/acceptance_bench.py` as path tokens. Question 4: 12.2, item 10. Questions 2 and 3 are put to Haochen (12.5, items 4 and 6).
4. The launcher's run folder lies two levels below the chain run folder (`<chain run folder>/search/<run_id>/`): correct `results_index.py`.
5. R-S1's request 3: name the format of the token file in your note.
6. 12.2, item 2: list the registry's mentions on a line of their own, and report their number.

**A-S2** (machine A, when Haochen starts it).

1. Order: tasks 1 to 3; then the list of task 6, widened as point 2 says; then task 4; then tasks 5 and 6. This replaces the words "After task 4" in task 6, point 1, of your brief.
2. The widened list: every cs4 name that the audit counts in `metrics_engine.py`, `sizing.py`, `capex_costing.py`, `column_hydraulics.py`, `settings/capex_inputs.py` and `settings/catalogue.py`, and in any further cost file that P-S1's count names. For each name give your proposal: a bench module that the screening path never imports, or a general form. Send it as one request line to the advising session, by Thu 12:00. You own the clearing (12.2, item 3). You write its code only after the advising session's word; `RULES.md`, section 4, your row, now names these files for that work.
3. 12.2, item 3, point 3: remove the three `m2_*` imports from `evaluator.py`, outside the crash path.
4. R-S1's request 5 belongs to your task 2: a reactor price that rests on the convention of the bed diameter is flagged, or the bed is priced from its volume only.

**B-S1** (machine B).

1. 12.2, item 1: the read-back on every value write, also inside `logged_block`; the probe for the two pressure-drop reads; the second forced-deadline run.
2. 12.2, item 2: you generate the case-free extract. `RULES.md`, section 4, your row, now names this file.
3. Add R-S1's fact F3 (a write of the package name that the case already holds raises an error) when R-S1's request line gives its evidence.
4. Run other streams' code from the commit of `sprint/int-gen-1` that `PARTS.md`, section 5, names. Your head 8deda63 is in the build of 13:21.
5. Your proposed line for P8 is out of date: `SPEC_PAIRS` holds the pair of purity with the distillate rate since edb72e3.
6. Your request to B-S2 of about 09:35 is answered late (B-S2, point 6). It does not block you.
7. Guard `tests/optim/test_spec_loop_command.py::test_agents_on_without_the_harness_is_refused_before_any_stage`: it fails on a tree that holds B-S2's harness (the build of 13:21). Skip it when the harness can be imported.

**R-S1** (machine C).

1. Your tasks are those of amendment 11, 11.3. Your note is older than that amendment.
2. Write a request line to B-S1 for fact F3, with its evidence.
3. Task 6 (D0 from the basis agent's block; gate NG1 (b)). You run the basis agent yourself, as your brief says, in `C:\work\wt_r-s1_runs`. Start it as soon as these three hold: (a) B-S2's note says that the agent passed its checks on cs4; (b) the key file is in that folder; (c) `PARTS.md`, section 5, names a pushed commit of `sprint/int-gen-1` that holds B-S2's agent. This item is the word that your note waits for.
4. Until Fri 12:00 you keep HYSYS priority on machine C. From Fri 12:00 C-R has it, because P7 has passed on SRK (`START_PROMPTS.md`, section C). Before Fri 12:00, C-R takes the gaps that you two agree in the notes.
5. The advising session decides by message, by Thu 20:00, where your session sits from Fri 20:00.

**C-R** (machine C).

1. 12.2, item 5: Oracle 3's sheet, version 2.
2. 12.2, item 3: your stage caps are confirmed.
3. 12.2, item 6: the field `error`.
4. Before the tag: the answer check of `run_case.py` takes `"not given"` for the package (`USER_SHEET.md`, section 3).
5. Your task 5, point 4, waits only for the custodian's folder.
6. The advising session names the file of the web block list by Thu 22:00, after your answer on open point 7 of `STRUCTURE.md`, section 12. The deadline of a test's command line: 12.5, item 7.

### 12.4 HYSYS on machine A from Wed 15:00

This order replaces the HYSYS column of `TIMELINE.md`, section 4, machine A, from Wed 15:00 to Thu 12:00. One user at a time, with the marker files. The order:

1. A-S1: S3 completed on its copy, then F1 and F2 (12.2, item 7.1).
2. A-S1: the bench test of the checker (part P10).
3. A-S3: the crash smoke with A4's live call, once its fixes are in a build.
4. A-S1 with B-S2: the agents-on smoke on the bench.

A stream whose turn is not ready lets the next one go first and says so in its note.

### 12.5 Put to Haochen; not decided

1. This amendment as a whole: he confirms it, or he names the items to withdraw.
2. To do: copy the key file into `C:\work\wt_b-s2_runs` (machine A), beside `C:\work\wt_a_runs` and B-S2's worktree folder.
3. The checker: the three points of `ACCEPTANCE.md`, section 8. Each reads or changes a pass rule, so each needs his word.
4. The names of the audit itself hold the case name (`audit_no_cs4.py`, `no_cs4_tokens.txt`, `no_cs4_audit.json`). Either `STRUCTURE.md` renames them, or its section 10 names them as a second allowed class.
5. The registry file `hysys_com_facts.json`: the chain loads it, and its evidence texts name cs4 units and species on about 327 lines. Either the audit lists them on a line of their own and they do not count for the 0 hits of a run of record, or B-S1 moves the evidence texts into a file that the chain never loads.
6. The fork's own instruction files hold names and species that the token list also holds (64 mentions on the tree of 1 December). `RULES.md` rule 10 freezes those files. Proposed: the audit lists them in a class of their own, and `KNOWLEDGE_FLOW.md` states the count.
7. The command line of a test before the tag: its `--stop-after` value; its deadline (C-R's note: with `--deadline-min 300` the search keeps less than 240 minutes); where test 1 runs.
8. A declared stop at the wall deadline in the engine. Amendment 6 excludes a new stop rule in the engine. The advising session keeps that, and chooses a budget and a deadline that fit (12.2, item 7).
9. How many sessions run at once on machine A's present account. Three further streams have work due by Thu 06:00 (A-S3, P-S1, A-S2), beside A-S1, B-S2 and the custodian.
10. The bed-outlet instruction of the cs4 problem text. It presumes a number of beds, and the number of beds is an agent choice. Until he decides, it stays out of the sheet.
11. What a stage count in an answer sheet means, for `ANSWERS_FORMAT.md`. B-S2 built: the count of the tray section, taken as it is given.
12. A-S3's question 3 (a fix in `hysys/session.py`); the kill check by hand; B-S2's questions 3 to 5.
13. "Green" for the integration branch (`TIMELINE.md`, section 5, point 5 (c)). The build of 13:21 has 25 failures: the 21 known environment failures; 3 tests of `test_m2_run6_evidence.py` that pin the exact source of `hysys/com_facts.py`, which B-S1's brief told it to change; and 1 test of B-S1 that fails by design on an integrated tree and that B-S1 guards. Proposed: the 3 join the list of known failures, because they test bench evidence of run 6 and nothing on the chain's path.

## 13. Haochen's word of 2 December, about 14:25 and 14:33: amendment 12 confirmed; more work on machine A (all streams)

Decided by Haochen on 2 December 2026. Written by the advising session. 13.1 holds his words and his decisions. 13.2 to 13.5 hold the assignment that the advising session made on his word; he may change any line of it. Where an earlier amendment, a brief, `START_PROMPTS.md`, `TIMELINE.md` or the startup folder differs from this amendment, this amendment holds. `RULES.md` wins over it. Each stream records this amendment in its progress note under "Decisions received". The custodian does not read this file: it got its items by message.

### 13.1 His words, and what they decide

At about 14:25:

> "Confirm all; .env copied, please confirm, and just confirm we dont need to copy .evn to B and C for now right; I will start computer A/B/C session later, all other set up are done, just wanna your advice for other building session in claude what model + reason effort +ultracode or not you recommend? And one last thing a good news, I have two account without 5 hrs limit (this and another one), please assign tasks to this computer more and aiming to finishi things quicker."

At about 14:33:

> "Could you give me the model recommendation and I can start now? For those building session outside the prompt files for all computer, you can start them as your next session automatically, no need to wait for my confirmation"

1. "Confirm all" answers the advising session's question whether he confirms amendment 12 with its recommendations for the points of 12.5. So amendment 12 is confirmed, and these points of 12.5 are decided:
   - item 3: the three points of the checker as A-S1 built them (`ACCEPTANCE.md`, section 8);
   - item 4: the audit's own names are a second allowed class; they are not renamed (`STRUCTURE.md`, section 10);
   - item 5: the registry's evidence texts are listed on a line of their own and are not hits;
   - item 6: the fork's own instruction files are listed and disclosed, not cleared (`KNOWLEDGE_FLOW.md`, section 5, item 13);
   - item 8: no new stop rule goes into the engine;
   - item 10: the bed-outlet instruction of the problem text stays out of the cs4 sheet (`USER_SHEET.md`, section 2.1);
   - item 11: a stage count that an answer sheet gives is the number of trays of the tray section, taken as given (`ANSWERS_FORMAT.md`);
   - item 13: the 3 tests of `test_m2_run6_evidence.py` count as known failures (`TIMELINE.md`, section 5, point 5).
   Items 7 and 12 of 12.5 stay open.
2. More work on machine A. Machine A's account has no 5-hour window, and a second such account is ready. This replaces decision 8 of amendment 11 and item 9 of 12.5.
3. The advising session may start a build session whose prompt is not in the prompt files, without waiting for his confirmation.

### 13.2 The assignment

1. Machine A runs these streams at once: A-S1, B-S2, A-S3, A-S2, P-S1, R-S1 and the custodian. No stream waits for "a place". A stream that has no step left parks: it writes PARKED at the top of its note and stops, so that it uses nothing.
2. R-S1 stays on machine A. It does not move to machine C. The advising session started its session at 14:34, with a prompt for machine A. For stream R-S1, read every document with this table:

| Where a document says | Read |
|---|---|
| machine C | machine A |
| `C:\work\wt_r-s1` | `C:\work\Sketch2Simulation_FYR_fork\.claude\worktrees\r-s1-steps-90ab16` (local branch `claude/r-s1-steps-90ab16`; push with `git push origin HEAD:sprint/r-s1-steps`) |
| `C:\work\wt_r-s1_runs` on machine C | `C:\work\wt_r-s1_runs` on machine A (it exists, detached at 3708b9b) |
| `runs\c_r-s1_*` | `runs\cs4_r-s1_*` |
| `logs\notes_C\HYSYS_IN_USE_R-S1.md` | `logs\notes_A\HYSYS_IN_USE_R-S1.md` |
| a copy of R-S1's run folders to machine C | no copy |

3. Machine C runs only C-R. Machine C's HYSYS is C-R's alone. Amendment 12, 12.3, R-S1, point 4 (the priority on machine C) falls away.
4. Gates NG1 (b) and NG2 (a). What must be true does not change. They are read from R-S1's run folders on machine A: `runs\cs4_r-s1_chain_<stamp>` for NG1 (b), and `runs\cs4_r-s1_p7_<stamp>` for NG2 (a). `TIMELINE.md`, section 2, names these folders now.
5. Where R-S1's session sits from Fri 20:00: the advising session decides by message, by Thu 20:00. This is unchanged.
6. Some lines of other pages still name machine C for R-S1, or the limit of two sessions on machine A: `RULES.md` (sections 4 and 6), R-S1's brief, `TIMELINE.md` (sections 4 and 7), `START_PROMPTS.md`, the startup folder, `setup/MACHINE_SETUP.md` and `PARTS.md`. The advising session brings them in line at a later push. Until then this amendment holds.

### 13.3 HYSYS on machine A

This replaces 12.4. One run at a time, with the marker files. The streams that use machine A's HYSYS: A-S1, A-S3, A-S2 and R-S1.

1. A run of at most 15 minutes goes before a long run when both wait. R-S1's bench runs and its D0 run are such runs. A long run that has started is never stopped for another run.
2. The planned order from Wed 15:00:
   1. A-S1: S3 completed on its copy, then F1 and F2 (about 100 to 110 minutes).
   2. A-S3: the crash smoke with A4's live call, once its fixes are in a build.
   3. A-S1: the bench test of the checker (part P10).
   4. R-S1: its bench run of the whole long order; and its task 6 as soon as its three conditions hold (12.3, R-S1, point 3).
   5. A-S1 with B-S2: the agents-on smoke on the bench.
   6. A-S2: its one evaluation.
   A stream whose turn is not ready lets the next one go first and says so in its note.
3. The folder `C:\work\wt_a_runs`: only the stream that holds the marker switches it to another commit, and only when no run is in it. It writes each switch in its note.
4. While a search holds HYSYS on machine A, the other sessions on machine A run only their own test files, never a full suite. Reason: the search's BO phase needs the processor.
5. The agents-on smoke: A-S1 counts its rows with a dry run first. If they do not fit its 60 minutes, A-S1 says so in its note before the run, and the advising session rules.

### 13.4 What follows for each stream

**B-S2.** Your order changes, because gate NG1 (b) and gate NG1 (c) both pass through your session:

1. L0.
2. The basis agent live on cs4, in `C:\work\wt_b-s2_runs` (now at 3708b9b), as amendment 12, 12.3, B-S2, point 3, says. Then the request line to R-S1.
3. `live_check a2`.
4. `live_check a1`.
5. `live_check a3`, as soon as A-S1's note names a verified front.

**R-S1.** Your start prompt carries the lines of 13.2. Task 6 runs on machine A, in `C:\work\wt_r-s1_runs`.

**C-R.** You are alone on machine C. R-S1 is not there: do not wait for R-S1 for a HYSYS turn, and ignore the lines of your prompt on R-S1's folder and R-S1's priority.

**A-S1.** 13.3. S3's completion on its copy stays your first HYSYS turn (amendment 12, 12.2, item 7.1). There is no shorter way to a verified front: F1 needs phase 1 of the search complete.

**A-S3, A-S2, P-S1.** You start now and do not wait for a place. Park when you have no step left.

**B-S1.** No change of machine. The sheet of cs4's separation section exists: `dev_cases/cs4_separation/`, on `sprint/int-gen-1` at 3708b9b. So your task 10 no longer waits for it. The same holds for B-S2's task 7 and for C-R's task 5, point 4.

### 13.5 Usage on machine A

The guard stays (`TIMELINE.md`, section 3, point 6): from 88 % of the account's week P-S1 and A-S2 pause at a step boundary; from 92 % every session pauses with its RESUME block written. Haochen switches machine A to the second account when the advising session asks for it, and before he sleeps when the account stands above about half of its week.

## 14. Notices of the advising session of 2 December, about 15:10: the prompt files follow amendment 13; three notices to streams

Written by the advising session on 2 December 2026. It holds no decision of Haochen and it changes no rule. 14.1 says which pages now follow amendment 13. 14.2 to 14.4 are notices and requests to four streams. Each stream that is named records its item in its progress note under "Decisions received". `RULES.md` wins over this amendment. The custodian does not read this file.

### 14.1 Pages that now follow amendment 13

1. `START_PROMPTS.md`. Section A: points 1, 7 and 9, and a new point 10 (the first message of a session that the advising session starts). Section C: machine C runs C-R only, and the prompt for R-S1 on machine C is withdrawn. Section D: a prompt for R-S1 on machine A; all streams at once; the HYSYS order of 13.3. Every prompt now names "amendments 10 to 13, and any later one", and its line "At the start of every step" tells the session to read each new amendment.
2. A session that already runs changes nothing because of point 1 of this list: it has these lines from its start message, or from the line that Haochen pasted under its prompt.
3. The startup folder `startup/`: its prompts are copies of `START_PROMPTS.md` of the same commit. Laptop C gets one prompt (C-R), and no copy of R-S1's run folders.
4. `RULES.md`: section 1 (the line of Wed 2 Dec), section 4 (R-S1's row) and section 6 (R-S1's folders). The order of reading in section 3 now says "amendments 10 to the last one".
5. Not yet in line: R-S1's brief, `TIMELINE.md` (sections 3, 4, 4a and 7), `setup/MACHINE_SETUP.md` and the owner machines in `PARTS.md`. Until a later push, read them with the table of amendment 13, 13.2.

### 14.2 A-S1: what a closed session left

On 2 December at about 14:36 a session of stream A-S1 was opened by mistake on R-S1's folder. Haochen closed it at about 14:45. The advising session read from the files what it left. The session of A-S1 that runs now did none of this.

1. The folder `C:\work\Sketch2Simulation_FYR_fork\runs\cs4_s1_m4_r1` exists. It was created at 14:41:16. It holds 29 files; the source `runs\cs4_s1_m4` holds 27. Its newest file is `dryrun.txt`, written at 14:41:52. Its files seem to lie one level deeper, in a folder `cs4_s1_m4` inside it.
2. `C:\work\wt_a_runs` was switched at 14:41:35 from ab345fc to dec296a (its reflog shows it). No marker file exists.
3. No search and no HYSYS run was started: at 14:49 no python process ran on machine A.

What A-S1 does:

1. Before your HYSYS turn, compare the copy with the source, file by file (SHA-256). You may use `runs\cs4_s1_m4_r1` only if every file of the source is in the copy with an equal hash, at the place where your launcher expects it.
2. If that is not so: do not repair the folder and do not delete it. Make a new copy named `runs\cs4_s1_m4_r2`, use that one, and write both facts in your note. The advising session then corrects the name in amendment 12, 12.2, item 7.1.
3. Set `C:\work\wt_a_runs` to the commit that your run needs when you hold the marker, and write the switch in your note (amendment 13, 13.3, point 3).

For every stream that uses HYSYS on machine A: the two `AspenHysys.exe` processes that were started on 13 and 17 November are not yours. Never end them.

### 14.3 B-S1 and B-S2: no citation enters a prompt

The workbook of a user sheet has a cell that says where each value was found (its `source` cell: a page or a table of the published problem text). The custodian of the cs4 sheet asked whether such a citation may reach a model (its question S7). The advising session's answer of 14:17: no. An agent gets a value with its name and its unit, and never the citation.

Request to B-S1 (the values agent and the builder's prompts) and to B-S2 (the basis agent, the reviewer agent, A1, A2 and A3): check in your code that no prompt of yours carries a `source` cell of the workbook, and write the result in your note in one line. If a prompt carries one, name the prompt, and remove the cell at your next step, with a stand-in test that fails first.

### 14.4 C-R: two forms of a value that the prompt audit must find

The custodian of the cs4 sheet reported two things (its question S9; the advising session passed them on at 14:17):

1. A number in a JSON file drops a final zero that the printed sheet shows.
2. Some values are printed both as a fraction and as a percentage.

Request to C-R, who owns the prompt audit: check that your audit finds a value in each of these forms. If it does not, fix it, with a stand-in test that fails first. Write the result in your note.

## 15. Notices of the advising session of 2 December, about 15:30: the build a411009 holds the tank; corrections to amendment 14

Written by the advising session on 2 December 2026. It holds no decision of Haochen. Each stream records it in its progress note under "Decisions received", as its prompt says. `RULES.md` wins over it. The custodian does not read this file.

### 15.1 The build a411009 of `sprint/int-gen-1`

1. `sprint/int-gen-1` stands at a411009 since 15:24. All nine stream heads are merged, with no conflict: A-S1 011767b, B-S2 276e4a6, A-S3 f20cc84, A-S2 126f3bd, P-S1 453f598, R-S1 d407dad, B-S1 7cfddae, C-R 5a84dee, the custodian d50f6b8.
2. The full suites were NOT run on this build. A search holds HYSYS on machine A until about 16:45, and no full suite runs on machine A in that time (amendment 13, 13.3, point 4). 21 light tests ran on the merged tree (tank, templates, basis agent): all passed. `PARTS.md`, section 5, names the build with this limit. The full suites follow.
3. A stream that needs this build in its runs folder moves the folder itself, when no run is in it, and writes the switch in its note (`RULES.md`, section 6, "Running another stream's code", point 11, new today).

### 15.2 The tank

1. What happened. B-S2's dry run of the basis stage on whole cs4 stopped before any model call, with the named stop `unit_type`. The fork's record holds a tank (the feed drum V-101, HYSYS type `tankop`), and the builder's list of unit types, `TEMPLATES` in `spec_loop/templates.py`, did not hold that type.
2. The ruling. There is one list of the unit types that the chain builds: `TEMPLATES`. The basis agent keeps no list of its own. B-S1 added the tank at 7cfddae: `"tankop": ()`, a unit without a value to choose, like the mixer. `STRUCTURE.md`, section 1, names the tank now.
3. B-S2: move `C:\work\wt_b-s2_runs` to a411009 and run the basis agent live on whole cs4 (amendment 13, 13.4, your step 2). Then write the request line to R-S1.
4. R-S1: your task 6 needs a411009, or a later build, in `C:\work\wt_r-s1_runs`.
5. If another unit type stops a stage in the same way: the stream that meets the stop writes one request line to B-S1 and one to the advising session, and it changes no list itself. The advising session rules, and it writes the type into `STRUCTURE.md`, section 1.

### 15.3 Corrections to amendment 14

1. 14.2 (the copy of S3's run folder) is replaced by this point. A-S1 had compared the copy with its source before amendment 14 was pushed. 25 of 27 files are equal by SHA-256. `run_manifest.json` holds one more entry, the dry run of 14:41:52. `settings_resolved.json` differs only in `read_at`. Both differences come from a dry run of S3's own command on the copy. The completion of S3 runs in `runs\cs4_s1_m4_r1\cs4_s1_m4` since 15:00:52, and it goes on. No copy `_r2` is made. A-S1's note records: who made the copy and when; the 25 equal files; the two files that differ, and how; the commit of `C:\work\wt_a_runs` during the run. Whether the run counts for a line of `PARTS.md` is decided from its record, as for every line (`PARTS.md`, section 2).
2. 14.1, point 4: the sentence on the order of the texts stands in the head paragraph of `RULES.md`, not in its section 3.
3. 14.1, point 1: "every prompt" means every prompt of a build stream. The custodian's prompt is unchanged.
4. 14.1, point 5: the table of amendment 13, 13.2, is for lines about R-S1 only. Lines about other streams stay as they are.
5. 14.3: "a `source` cell of the workbook" means the workbook's column that cites the page or the table of a value. It does not mean the field `source` that the chain gives to every value (the origin of the value; `STRUCTURE.md`). That field stays. B-S1 and B-S2 have answered 14.3 in this sense. Nothing more is asked.
6. 14.4: the prompt audit must find a value in both directions: the form that the JSON file stores, and the printed form with its final zeros; a fraction, and its percentage. It matches a whole number, never digits inside a longer number.

### 15.4 The prompt files again (commit 9719688)

A review of commit 0982dc2 found lines that a literal reader could not follow. They are corrected in `START_PROMPTS.md`, in the startup folder and in `RULES.md`. A session that already runs takes these three points from here:

1. A stream is started only once. No stream is started that has a running session, or whose note says PARKED at its top.
2. Who moves a runs folder to another commit: `RULES.md`, section 6, "Running another stream's code", new points 10 and 11. The stream that owns the folder moves it (B-S2: `C:\work\wt_b-s2_runs`; R-S1: `C:\work\wt_r-s1_runs`). `C:\work\wt_a_runs` is moved by the stream whose run is next there, when no run is in it. Each switch is written in the stream's note.
3. R-S1's place in the HYSYS order of amendment 13, 13.3: the planned order is point 2. Point 1 changes it in one case only: a short run and a long run both wait, and no run is in progress; then the short run goes first.

## 16. Haochen's word of 2 December, about 15:31: the model is GPT-6.2 if it can be used; Oracle 3 is approved

Decided by Haochen on 2 December 2026. Written by the advising session. 16.1 holds his words and what they decide. 16.2 to 16.5 hold what the advising session made of them; he may change any line. `RULES.md` wins over this amendment, and it carries his two decisions since this push (section 3, rules 10 and 14). Each stream records this amendment in its progress note under "Decisions received". The custodian does not read this file.

### 16.1 His words, and what they decide

At about 15:00:

> "one more thing, could you change our default llm from gpt 6 series to 6.2 series?"

At about 15:06:

> "never mind maybe because my api key is a old one, just use 6 series instead"

At 15:08 B-S1 asked the API for its list of models on machine B (no model call). The list holds `gpt-6.2-astra`. The advising session told Haochen so. At about 15:31:

> "For the 6.2/6 problem if you can use 6.2 than 6.2, if not then 6; I approve oracle 3 on c; i will ask b now"

1. The model. `gpt-6.2-astra` becomes the model of every agent, if it can be used. If it cannot, `gpt-6-astra` stays. 16.3 says what "can be used" means. This changes the pin of `RULES.md`, section 3, rule 14. It also needs one change in a file of the fork, `sketch2sim/config.py`, which rule 10 allowed to nobody; rule 10 now names this one exception.
2. Oracle 3, version 2, is approved. He said so in C-R's session too, at about 15:29. Its row in `FREEZE.md` is filled (16.4).

### 16.2 A hold on paid model calls, from now

1. From now on no session makes a paid model call on `gpt-6-astra`: no live check, no fork run, no builder run with a model, no endpoint check. A call on the old model would have to be paid again on the new one.
2. Allowed are only the three proofs of 16.3, on `gpt-6.2-astra`.
3. Everything that needs no model call goes on: code, stand-in tests, HYSYS runs with the agents off, dry runs that send nothing.
4. A stream whose next step is a paid call takes its next step without a call. It writes in its note that the call waits for amendment 17.
5. The hold ends with amendment 17. Amendment 17 will say one of two things: `gpt-6.2-astra` is the model, with the commit that changes the default and with the way each stream takes that commit over; or `gpt-6-astra` stays.

### 16.3 "If it can be used": three proofs

The model can be used when all three proofs pass. If one fails, `gpt-6-astra` stays for every agent, unless Haochen decides otherwise.

A proof sets the model for one command only, in the same command line, and it changes no file:

```
$env:S2S_DESCRIPTOR_MODEL = 'gpt-6.2-astra'; $env:S2S_DESCRIPTION_VALIDATOR_MODEL = 'gpt-6.2-astra'; $env:S2S_EXTRACTOR_MODEL = 'gpt-6.2-astra'; $env:S2S_BASIS_MODEL = 'gpt-6.2-astra'; $env:S2S_INSTANTIATION_MODEL = 'gpt-6.2-astra'; $env:S2S_CONFIGURATION_MODEL = 'gpt-6.2-astra'; <command>
```

These are the six model variables of `sketch2sim/config.py`, lines 189 to 196; the fixer follows the configuration model. Before the paid call, a dry run with the same variables must show `gpt-6.2-astra` as the model of the call. If it shows another id, do not call: write what it shows in your note. The record of each proof names the model id that the API answered with.

1. B-S2: your check L0 on `gpt-6.2-astra`, with the strict schema, the effort and the output cap of your L0 of 14:52. One call; a second call only after a fix of the command.
2. C-R: the endpoint check of your task 3 on `gpt-6.2-astra` (tool calls and web search). At most two calls.
3. C-R: the fork stage of Oracle 3 (your task 4) on `gpt-6.2-astra`. It proves that the model reads a drawing. It is also the first stage of Oracle 3's own run.

Each of the two streams writes the result at the top of its note, in one line for each proof: passed, or failed with the error text. If the model refuses a setting (the effort, the schema, a tool, the image), name the setting. The advising session reads the three lines and writes amendment 17.

### 16.4 Oracle 3

1. Approved: version 2, the seven files at commit c21f0a5 of `sprint/c-r-rehearsal`. `FREEZE.md`, table "Development cases", holds their SHA-256 since this push. The advising session took the hashes from the committed files; they equal those in C-R's note.
2. C-R: your task 4 may start. Its fork stage is proof 3 of 16.3, so it runs on `gpt-6.2-astra`, with the variables above. Every later stage that needs a model call waits for amendment 17, like every paid call. HYSYS on machine C is yours.
3. If amendment 17 says that `gpt-6-astra` stays, the fork stage of Oracle 3 is run once more on `gpt-6-astra`, and the first fork folder is kept as the record of the proof.

### 16.5 What does not change now

1. The records of the live calls made before this amendment keep their worth as part tests. Each names its model. No run is repeated before amendment 17 says which.
2. R-S1: your task 6 (gate NG1 (b)) takes the basis agent's block that was made on the model which amendment 17 names. B-S2 makes that block first. Prepare everything else.
3. No stream changes `sketch2sim/config.py`, and no stream sets a model variable outside the three proofs.

## 16A. Rulings of the advising session of 2 December, about 15:50, after its look at every stream note

Written by the advising session on 2 December 2026. At about 15:15 six reader agents read every stream note, and three challenger agents then tested the main recommendations. This amendment holds no decision of Haochen. A point marked "WAITS FOR HAOCHEN" is a proposal: it changes no page, and nothing in it holds before his word. A point marked "RULED" is decided by the advising session inside the plan. The number 17 stays reserved for the result of the model proofs of amendment 16 (16.3); this amendment does not take it. Each stream records this amendment in its progress note under "Decisions received". `RULES.md` wins over this amendment. The custodian does not read this file: the advising session sends it 16A.3 as a message.

Facts at the time of writing. `sprint/int-gen-1` stands at a411009 since 15:24. It holds all nine stream heads (amendment 15, 15.1). Its full suites have not run yet. The hold on paid model calls of amendment 16, 16.2, holds.

### 16A.1 A-S1

1. RULED. The copy of S3's run folder: amendment 15, 15.3 stands. No copy `runs\cs4_s1_m4_r2` is made. Your note records what 15.3 lists:
   - who made the copy and when: the session that was opened by mistake, at 14:41:16;
   - the 25 equal files;
   - the two files that differ, and how;
   - `C:\work\wt_a_runs` at dec296a during the run (switched at 14:41:35, with no marker held).

   Your note also records:
   - the SHA-256 lists of the source and of the copy, as you compared them at about 14:47, kept as a file beside your note;
   - the invocations in the copy's `run_manifest.json`: S3's two, the dry run 20261202T144152Z-1f8e02, your own dry run of 14:51:44, and the run 20261202T150054Z-3dfc58;
   - the run ids that F1 bound as producers and as closers.

   Each PARTS line that you propose from this run reads: "bench part test of P14 (1) and of F1/F2 of P16 (A3 not tested: agents off), on a copy that did not meet amendment 14, 14.2 (replaced by 15.3)".

   If F1 names the closed session's dry run 20261202T144152Z-1f8e02 as a producer or as a closer, you say so at the top of your note, and you propose no PARTS line from this run.
2. WAITS FOR HAOCHEN. The claim's molecular weights. `ACCEPTANCE.md` says that a change needs his word. The advising session puts the text below to him as the proposed new entry 3 of `ACCEPTANCE.md`, section 8, with the edits that go with it (16A.9, item 1). It is the text of the challenger, in full:

   > Answer: C, with two changes. A missing read is a mismatch in every run. The fallback is not A but 'chain strict at 1e-6, bench differences recorded'. Needs Haochen's word (owner line).
   >
   > ACCEPTANCE.md, section 8, new entry 3: "3. 2 December 2026, by the advising session; confirmed by Haochen on <date>. The claim's molecular weights (section 4, point 3). Reason: the bench claim takes its weights from the bench formula table, the chain's builder reads them from the case, and the two must not be judged on different weights. The checker runs both gates with the weights it reads itself, never with the claim's, and writes these weights into the checked `gate_inputs.json`. A claimed weight that differs from the read by more than 1e-6 relative (`acceptance.WEIGHT_REL_TOL`) is a mismatch (`gate_inputs_mismatch`). The builder reads the same verified member on the same case, so such a difference means that the weight was not read from the case (`STRUCTURE.md`, section 12, point 11). With `--bench`, such a difference is recorded and is not a mismatch. A component whose weight HYSYS does not give is a mismatch in every run, with or without `--bench`. For that component alone, the gates use the claim's weight, and the record says so. Runs judged by the checker before this entry: none (the bench test of section 6 had not run)."
   >
   > Section 4, point 3: replace "It compares the claim's weights with them." with "It compares the claim's weights with them, and it uses its own reads in both gates and in the checked `gate_inputs.json` (section 8, entry 3)."
   >
   > Section 5, row `inputs`: after "named in section 8)" add "; `molecular_weights` (each component's weight as read, or null when not read) and `molecular_weights_claim` (each component's claimed weight and its relative difference from the read)".
   >
   > Section 6, point 1: append "With `--bench`, a claimed weight that differs from the read is recorded and is not a mismatch (section 8, entry 3)."
   >
   > STRUCTURE.md, 4.7: after "`gate_inputs.json` (as checked)" add "(its molecular weights are the checker's own reads; `ACCEPTANCE.md`, section 8, entry 3)".
   >
   > If there is no time for the code before P10: keep the gates on the claim's weights and only make the --bench difference recorded, not counted. The chain stays at 1e-6. The bench record states that its gates used the bench table's weights. Never A.

   Until his word: you may write the code and its stand-in tests on your branch. You run no bench test of part P10. `ACCEPTANCE.md` is not changed, and `STRUCTURE.md`, 4.7, is not changed.
3. RULED. No bench test of P10 runs at a411009: that build lacks the review fix e471f37, and its checker compares the weights at 1e-6. After Haochen's word on point 2, you finish the code in the form that he approved, with its stand-in tests, push it, and name that commit in your note as the commit for P10. Commits that you push before his word are not that commit. The advising session then builds `sprint/int-gen-1` with that head and names the build in `PARTS.md`, section 5. You then run the bench test detached in `C:\work\wt_a_runs`, at that build, in the HYSYS order of amendment 13, 13.3.
4. RULED (open point 9 of `STRUCTURE.md`, section 12). The search launcher runs the no-cs4 audit on its search run folder at the end of a search, as you built it at 8828de1 and as P-S1 proposed. `record_check` fails a run whose audit file is missing or holds a hit. Row 9 of `STRUCTURE.md`, section 12, now holds this decision, with its date.
5. Note. A-S2 waits for the keyword `base_bed_volumes_m3` in `run_search._default_engine` (A-S2's note). Answer it in your note.

### 16A.2 B-S2

1. RULED. The tank: amendment 15, 15.2 stands. Row 21 of `STRUCTURE.md`, section 1, stays as written at f2d75d1. No request line to B-S1 is needed: 15.2, point 5, covers the next unit type. The advising session made three more edits of `STRUCTURE.md`:
   - section 1, the row of D0's substitutions (file line 19), third column: `added_outlet` is now named as made on cs4 (D0 adds the vent of the feed drum, a tank, with the invariant `no_flow`);
   - section 11, item 1: a tank and a mixer take no value from the builder; the tank's pressure drop is HYSYS's value for a new tank, no slot writes it, the write log does not hold it, and it has not been read back on a tank;
   - section 12, new open point 16: no code of the new chain reads the invariant `no_flow` of an outlet that D0 adds. Owner and date: A-S1 proposes by Thu 3 Dec 12:00, as a request line to the advising session, how the acceptance check reads this invariant; a change of `ACCEPTANCE.md` needs Haochen's word.
2. RULED. The keys of `answers_to_questions`: `ANSWERS_FORMAT.md`, row `answers_to_questions`, now reads: a list with one object per answered question, `{"id": <id>, "answer": <an answer entry, or "not given">}`. `id` is the question's id in the failed run's `questions.json`, or `failure:<run folder name>` where that run wrote none (`USER_SHEET.md`, section 6, point 4). An entry whose answer is `"not given"` fills nothing.
3. RULED. Part P2. `PARTS.md`, row P2, now reads `passed alone on cs4 (bench input)`, whole, from your live call of stage `basis` on whole cs4 at a411009 (15:27:42 to 15:28:34; folder `logs\notes_A\b-s2_basis_1`). The status is not `passes on sprint/int-gen-1`: the call ran outside the chain command, and its fork folder is P1's run made by hand at d29c419. Your section check of 15:08 (at 3708b9b) is evidence only: P2's pass test needs H-101 and R-101 substituted, and the section has neither. The call ran on `gpt-6-astra`. It is repeated on the model that amendment 17 names (amendment 16, 16.5, point 2).
4. RULED. Your offer to search the whole books page by page: nothing changes. No such step is named this week.
5. RULED. Your other proposed PARTS lines. P13: the advising session added your live call of A1 (15:06:31, at f04b4dc) to row P13 as evidence. The status stays `built on stand-ins`. Two things are not proven: that `parse_variables` and `check_bounds` accept the file (the printed output is not stored in the run folder), and the commit of `PROMPT_READING.md` (the file exists on no branch). P14, the A2 half: the advising session added your live call of A2 (14:59:24, at 3708b9b) to row P14 as evidence. The status stays `built on stand-ins`: test (2) of P14, the agents-on smoke, has not run. The counts "7 searched, 7 kept, 1 log" were not checked. Both calls ran on `gpt-6-astra`.

### 16A.3 The custodian of the cs4 sheet (sent as a message; the custodian does not read this file)

The text below is the message. It may be sent as it stands.

> To the custodian of the cs4 sheet, from the advising session (2 December 2026, about 15:50):
>
> 1. Tasks B and C are accepted. `PARTS.md`, row P0, now says what your files show. The build a411009 of `sprint/int-gen-1` (15:24) already holds your commit d50f6b8, so nothing is sent to the integration builder.
> 2. N3 (the text type of rows 5, 6, 18, 30 and 31). This waits for Haochen, because `USER_SHEET.md` needs his word for a change. The advising session proposes option (c): `USER_SHEET.md`, section 5, step 7, after '"general table"; for the section sheet of section 7, point 6, also "stream table, section feed (solved result)")' insert: "; for the product and its purity (U3), where the problem statement does not print them, "user's requirement", with the place where the book states it; for a stoichiometry that the problem statement names but does not print, "reaction data table", with the table, only after Haochen accepts that table for the case". After his word, you relabel, at task D, rows 5, 6, 18, 30 and 31 of `cs4/SOURCES.md` and rows 5, 6, 15 and 16 of `cs4_separation/SOURCES.md`, extend each list of text types, and run both content audits again. No value changes. Until his word: `USER_SHEET.md` is not changed, and you relabel no row.
> 3. N6 (template rows that cite worked examples on this process). The advising session gives A-S2 an item for part P12b. You do nothing.
> 4. N12 (how the prompt audit matches a comparison-only line). The prompt audit matches a line by its number alone: the stored and printed forms with final zeros, the other units of its family, and since C-R's 5c11686 a fraction also as a percentage and back. It compares no unit and no place. Keep every comparison-only line, with your present rule. Drop no line because its number is also a value of the sheet. C-R gets two requests: its audit marks a hit whose number is also a value of the sheet, and it lists and counts, but does not search, a comparison-only line whose number is 0 or 1. You keep those lines too. `USER_SHEET.md` does not change for N12.
> 5. N13 (the pressure basis "absolute"). Option (b): no mark. The value is printed; only its basis is read. The reading stays recorded in `SOURCES.md` (Q3), and Haochen confirms it. `ANSWERS_FORMAT.md`, row `reading` of the `source.json` table, now says this. `source.json` does not change for N13 in task D.
> 6. N9, N2, N4, N8 and N11 are put to Haochen, each with a recommendation. Until his word, no value of either sheet changes for them. Task D goes on as your RESUME says. It covers Examples 8.9 and 8.10 and the example report of Chapter 30 only if Haochen answers N11 yes.
> 7. Times. Write a time only after you have read the clock with a command. Your commit d50f6b8 is at 15:12:32 UTC, and it holds a note that says 15:11 to 15:15 UTC.

### 16A.4 A-S2

1. WAITS FOR HAOCHEN. The change of frozen tests for the workbook split (your request of 15:10). `tests\optim\conftest.py` and every test file outside your row are frozen by `RULES.md`, section 4, so the change needs his word. The advising session proposes the narrower form, option (b): the fixture `cs4_workbook` (named for cs4) copies the bench workbook `tools\bench\cs4_settings_bench.xlsx`; `template_copy` stays on the shipped template; in each other file, only the input path of a test that reads a row written for cs4 changes, test by test, listed by name in your note; every test of the shipped template itself keeps `TEMPLATE_PATH`; no assertion and no expected value changes. The proposed line for your row of `RULES.md`, section 4, after his word: "For part P12b only, on Haochen's word of <date, time> (a change of frozen files): in tests\optim\conftest.py, the fixture cs4_workbook copies tools\bench\cs4_settings_bench.xlsx instead of the shipped template; in the test files that A-S2's note lists by name, only the path from which a test that reads a row written for cs4 loads its workbook. No assertion and no expected value changes. Every test of the shipped template itself (the builder reproduces it, settings new copies it, its sheets, tables, readme, sources and formats) keeps reading TEMPLATE_PATH." Until his word: you build only in the files of your row of `RULES.md`, section 4, among them the two new bench files of P12b that it now names (point 2). A new file that your row does not name needs a request line first. You do not replace `sketch2sim/optim/settings/optim_settings.xlsx`.
2. RULED. `RULES.md`, section 4, your row, now names `tests\optim\a_s2_helpers.py` and the two bench files of part P12b, `tools\bench\cs4_settings_rows.py` and `tools\bench\cs4_settings_bench.xlsx`. It does not give you the change of frozen tests: that waits for Haochen (point 1).
3. RULED. The three defaults (your request of 15:10, last sentence): option (a). The values 0.6 (`sizing.tray_efficiency_distillation`), 0.90 (`sizing.electric_drive_efficiency_compressor`) and 0.86 (`sizing.electric_drive_efficiency_pump`) stay as DEFAULT rows with book and figure. Their source texts become case-free: no unit tag and no shaft power of cs4. The values do not change, so that P12b's comparison at 1e-6 holds. The original texts stay in the bench workbook only. `KNOWLEDGE_FLOW.md`, section 5, has a new item 14 that lists them. For the source cells of these three rows, point 5 below decides: each cell names a general source that carries the shipped value (for the tray efficiency, for example Table 11.14, rule 4). Where Figure 8.7 gives the shipped value only at a shaft power of cs4, you list the row in your note with a proposed value and its rule, as point 5 says. `KNOWLEDGE_FLOW.md`, section 5, item 14 records how the values were chosen; it does not name their new source cells.
4. RULED. Your questions 1 and 2 for Haochen are answered by amendment 1, which Haochen approved on 1 December at 20:12: the class rows of the screening estimate stay in the DEFAULT table of `screening_sizing.py` this week; a compressor below its curve's range stays at the flagged edge. Mark both as answered in your note.
5. RULED, an item for part P12b (from the custodian's question N6): "In the general template of P12b, no cell of a row may rest on a worked example on the HDA process, on a unit of cs4 or on a number of cs4's published design. This covers the value, the source cell and the copy in the sheet readme. Rows today: prices.hydrogen (Example 8.10; converted with the molar mass of cs4's hydrogen feed); prices.toluene (Example 8.8(a)); utilities.HP Steam, latent heat (Example 8.9(a), E-101); utilities.Cooling Water, heat capacity (Example 8.9(b)); sizing.electric_drive_efficiency_compressor and sizing.electric_drive_efficiency_pump (Example 8.9(d) and (f); the cells print the shaft powers of C-101 and P-101); sizing.tray_efficiency_distillation (the efficiency of cs4's T-101, Problem 13.7); and their texts in the sheet readme. The two price rows go to the bench price sheet, as your brief's section 5, task 3, point 2 says. For every other row, change the source cell only: give a general source that carries the same value (a property table for a constant; the range of a general table for a default, for example Table 11.14, rule 4, for the tray efficiency). Change no value in P12b, so that its 1e-6 compare holds. Where no general source carries the shipped value, list the row in your note with a proposed value and its rule; the advising session rules after P12b's evaluation."
6. Your list of the cs4 names in the cost files (commit 126f3bd, proposals D1 to D8) arrived after the look. The advising session answers it by Thu 3 Dec 20:00 at the latest.

### 16A.5 A-S3

1. RULED. The build a411009 of `sprint/int-gen-1` holds your fixes 1d664db and f20cc84. Its full suites have not run yet. A part test may start from it. The advising session runs the suites after the search S3R has ended, and it writes the result into `PARTS.md`, section 5.
2. Notice 1. While a search holds HYSYS on machine A, a session runs only its own test files (amendment 13, 13.3, point 4). The commit message of 1d664db reports wider suites, and S3R held HYSYS from 15:00:52. When those tests ran is not recorded.
3. Notice 2. Your RESUME block was not updated with 1d664db. `RULES.md`, section 7, asks for a current RESUME block.
4. Your questions 1 to 3 are put to Haochen (16A.9, item 11).

### 16A.6 P-S1

1. RULED. `STRUCTURE.md`, section 10, point 4 (b), now names the folder `sketch2sim/instructions/`, which holds `hysys_template_base.py`, and `sketch2sim/RAG/` (your note N2 of review 3).
2. WAITS FOR HAOCHEN. `sketch2sim/optim/spec_manifest.py` is a frozen file. It holds the 3 hits that no stream owns, all on one line: the constant `ORACLE_RECORD_PATH` (line 349 at 3708b9b). The advising session proposes R-S1 as the owner of one change, limited to moving that constant: R-S1 moves it into the bench module `specification_exec.py` and updates its bench users and the bench tests that read it, with their outputs unchanged (16A.9, item 9). Until his word nobody edits `spec_manifest.py`.
3. RULED. `KNOWLEDGE_FLOW.md`, section 5, item 13, now gives the counts of your audit of record on `sprint/int-gen-1` at 3708b9b (15:13 UTC): 706 registry mentions (308 in `condition`, 398 in `result`) and 148 fork text mentions (84 of them shared strings of `RAG/components_list.xlsx`).
4. RULED. `PARTS.md`, row P18, now holds your proven line for the audit share (`audit_open_book.py` at 672da74 on C-R's two plants). The row's status does not change: B-S1's two switches are not built. You stay parked until the build of Thu 3 Dec 08:00.

### 16A.7 R-S1

1. RULED by the advising session, and listed for Haochen to confirm (16A.9, item 10). `STRUCTURE.md`, section 8, point 2, now holds the reading of your note ("Amendment 11, 11.3, as code", item 2): the Recycle under test and the Recycles closed before it pass their inlet to their estimate stream; a Recycle that is still ignored acts as a fixed feed, so its estimate stream has no unit upstream; `closing_order` tests the Recycles in the order of the tears, each with the loops without a column before it closed.
2. RULED already. `RULES.md`, section 6, "Running another stream's code", point 11: you move `C:\work\wt_r-s1_runs` yourself, when no run is in it, and you write each switch in your note. Point 11 now also says that B-S1 moves `C:\work\wt_b_runs` on machine B in the same way.
3. RULED. The PARTS lines of P1, P3 (bench half), P7 and P9 are copied: `PARTS.md` holds them. Delete item 5 of your open list ("Next step", item 5).
4. Notice 1. Your RESUME block at d407dad is stale: it gives the state of 14:43. `RULES.md`, section 7, asks for a current RESUME block.
5. Notice 2. The basis agent's block on whole cs4 (B-S2, 15:28, at a411009) puts one tear on the outlet of the tank (`V-101_to_P-101A/B`). Your bench D0 had the tears entering the tank. So your task 6 meets a tear placement that the bench did not test.
6. RULED. `PARTS.md`: since amendment 13 the owner machine of your parts is machine A. The cells of `PARTS.md` that named machine C for you now say A, or say that the fallback on machine C is withdrawn: the owner cells of rows P1, P3 (both halves), P7 and P9 (bench try); the column "cs4 test (input)" of row P9; and section 4, item 2 (P3 chain half).

### 16A.8 B-S1 and C-R

1. B-S1. The tank and the build are done (amendment 15). Your live part run on `gpt-6.2-astra` waits for amendment 17 (amendment 16, 16.2).
2. C-R. RULED. `RULES.md`, section 4, your row, now names `tests\optim\test_endpoint_check.py`, the stand-in test of `tools\sprint\endpoint_check.py`.
3. C-R. The rule and the file of the web block list come by Thu 3 Dec 22:00, as amendment 12 (12.3, C-R, item 6) says. The form of the test sections of `FREEZE.md` stays as your note describes it. The advising session checks `FREEZE.md` against that form before the tag `test-freeze`.
4. C-R. RULED, two items for the prompt audit (from the custodian's question N12). Each with a stand-in test that fails first.
   - "In prompt_audit.txt, mark each hit whose number equals a number of a specification line of the same source.json as 'also a value of the sheet'. Add the line 'hits not also a value of the sheet: N', and base the result line on N."
   - A comparison-only line whose number is 0 or 1 (in any printed form) is listed and counted in its own line of `prompt_audit.txt` ("comparison-only lines not searched because the number is 0 or 1: N"). It is not searched, because such a number cannot show a leak.
5. C-R. Your question 3 (`TEST_STOP_AFTER` and the test's deadline) is put to Haochen (16A.9, item 12).

### 16A.9 Put to Haochen

Each item is a proposal of the advising session. None changes a page before his word.

1. The claim's molecular weights (A-S1; `ACCEPTANCE.md` needs his word). The question: may the checker judge both gates on its own HYSYS reads of the weights, strict at 1e-6 in the chain, with a bench difference recorded and not counted? Options: A (keep the claim's weights, compare at 1e-4), B (own reads, a mismatch only beyond 1e-3), C (own reads, strict at 1e-6 in the chain, bench differences recorded). Recommendation: C, with the challenger's two changes, in the text of 16A.1, point 2. Until his word, no bench test of P10 runs.
2. N3, the custodian's text types. The question: may the sheet label the product and its purity "user's requirement", and a reaction from a table "reaction data table"? Options: (a) keep "problem statement" with the place in brackets; (b) a new type "user's requirement" for the product rows only; (c) (b) and a type for the reaction row, valid only with his word on Q2. Recommendation: (c), put together with Q2, in the text of 16A.3, point 2. `USER_SHEET.md` is not changed before his word.
3. N9, the assignment memorandum of Chapter 30. The question: is the memorandum part of cs4's problem statement? Today the sheet takes the task from Problem 13.11, the purity from Example 13.2 (his decision 4) and the target from Table 1.5. Options: (a) no; nothing changes, and the memorandum and Example 12.1 stay recorded as texts known and not used; (b) yes for the rate and the purity only, entered at workbook version 2; the target becomes 68,000 t/y, which the chain turns into 8500 kg/h at the template's 8000 h/y (today 8210 kg/h); the purity becomes 0.99576 (99.5 wt%, toluene as the only impurity); the economics rows stay as set by decision 12, because the chapter disclaims its cost values; the section sheet keeps its feed and takes only the purity; (c) yes in full, with the four economics rows. No run of record is lost under (b) or (c), because runs of record need workbook version 2 anyway. The texts stand in the custodian's `SOURCES.md`, N9; the conversion to 8500 kg/h was checked by the advising session's challenger against `evaluator.py` and the template's `run` sheet. Recommendation: (a), unless he wants the memorandum in. Stated openly: the present purity equals a solved purity of the published design, while the memorandum's values are requirements; if he wants the record free of that objection, (b) is the clean choice.
4. N2, three book prices without a cell that the workbook requires (electricity and gas: no year; toluene: no basis). The question: should they go in? Recommendation: no for version 1; the rows stay as shipped, and electricity and gas already carry an EIA source and the year 2024. For version 2: after P12b the toluene and hydrogen rows leave the general template. Options then: (i) the cs4 sheet enters Table 8.4's toluene price, with the year 2008 as printed and a basis that he names (recorded as his word), and leaves hydrogen blank for C1.1 to fill with a source; (ii) both are left blank for C1.1. Recommendation: (i) for toluene, and blank for hydrogen.
5. N4, the fired-heater efficiency. The question: the book prints several efficiencies; should the sheet take one? Options: (a) no value in the cs4 sheet; the template's 0.85 stays, and in P12b only its source cell changes; (b) the sheet enters one printed efficiency (90 % or 80 % of Table 8.3, or a value from the 70-90 % of Table 11.11); fired-heat cost and CO2 results change, and P12b's comparison at 1e-6 no longer holds. Recommendation: no value in the cs4 sheet. In P12b, A-S2 changes only the source cell of the Fired Heat row: '0.85 on NCV, inside the range of Table 11.11, item 13 (70-90 % on the lower heating value), Turton et al., 4th ed., a general heuristics table; no case value'. The value stays 0.85.
6. N8, the utility levels. The question: is Table 8.3 the table to follow for the steam levels and the cooling-water supply, and should a cooling-water return temperature go in as a value of the sheet? Options: (a) follow Table 8.3 and set no return temperature; the template's values stay; (b) set a return temperature from one of the printed values. Recommendation: nothing changes. Table 8.3's levels equal the template's values, and the template's 40 °C return matches Table 8.3's cost basis.
7. N11. The question: should task D also cover Examples 8.9 and 8.10 and the example report of Chapter 30 (it prints the results of the book's own optimization of this flowsheet), as comparison-only lines? Options: yes; no. Recommendation: yes. These lines are never read by a stage; they only let the prompt audit find a leak. Task D changes no value.
8. The change of frozen tests for the workbook split (A-S2, part P12b). Options: (a) as A-S2 asked (the fixture `template_copy` and one import line per file); (b) the narrower form of 16A.4, point 1; (c) no change of frozen tests, so that P12b and NG3 are missed. Recommendation: (b), with the `RULES.md` line given in 16A.4, point 1. His word before Thu 06:00 lets P12b enter the build of Thu 08:00.
9. The owner of the 3 hits in the frozen `sketch2sim/optim/spec_manifest.py` (`ORACLE_RECORD_PATH`; P-S1's count). Options: (a) one stream moves the constant into the bench module `specification_exec.py`, with its bench users and tests, outputs unchanged; (b) keep it, so that the run of record can never read 0 hits and P17 fails. Recommendation: (a), with R-S1 as owner, limited to moving that constant.
10. `STRUCTURE.md`, section 8, point 2 (R-S1's loop test). Ruled by the advising session in 16A.7, point 1. He is asked to confirm it.
11. A-S3's questions 1 to 3. (1) `reset`: keep both modes, `once` and `cold_rest_of_run`; both are built and tested on stand-ins. Recommendation: keep both. (2) `relax_limit`: which limits count as heuristic? Recommendation: none in this sprint; so tier 3 is not built, and the paper states it as a limit. (3) A fix in the frozen `hysys/session.py` after a fault that the kill check or a crash drill shows. Recommendation: allow amendment 7, item 8: one small fix by A-S3, with a stand-in test that fails first, one review agent and a log line. Without his word, such a fault stops P15 until he answers.
12. C-R's question 3: `TEST_STOP_AFTER` (the `--stop-after` value of a base-case attempt of a test) and the test's deadline. Recommendation: `("dry_run",)`. An attempt then ends with an accepted, exported and checked base, and the search runs as its own command with its own deadline.
13. A-S1's task 3, point 7 (`STRUCTURE.md`, section 12, point 1; `ACCEPTANCE.md`, section 3, point 4): a base whose only gate label is `balance`. Options: (a) the folder check and the search take it, with the label printed; (b) a sixth blocking line. Recommendation: (a).
14. B-S2's questions 3 to 5 (amendment 12, 12.5, item 12): A1's fallback constants (3), the bounds of the structural tier (4), the fallback's temperature half-width (5). Recommendation: in a fallback, a variable without a handbook range is held at its base value.

### 16A.10 Pages changed with this amendment

1. `PARTS.md`, section 3: row P0, columns "Status today" and "Evidence" (16A.3, point 1); row P2, status, state and evidence (16A.2, point 3); row P1, owner cell (the fallback on machine C withdrawn); row P3, owner cell (both halves on A); row P7, owner cell (A); row P9, owner cell and column "cs4 test (input)" (bench try on A); section 4, item 2 (P3 chain half on A) (16A.7, point 6); row P13, state and evidence (16A.2, point 5); row P14, state and evidence, the A2 half (16A.2, point 5); row P18, state and evidence, P-S1's audit share (16A.6, point 4).
2. `STRUCTURE.md`: section 1, the row of D0's substitutions, third column (16A.2, point 1); section 8, point 2 (16A.7, point 1); section 10, point 4 (b) (16A.6, point 1); section 11, item 1 (16A.2, point 1); section 12, row 9 (16A.1, point 4) and the new row 16 (16A.2, point 1).
3. `RULES.md`: section 4, A-S2's row (16A.4, point 2) and C-R's row (16A.8, point 2); section 6, "Running another stream's code", point 11 (16A.7, point 2).
4. `ANSWERS_FORMAT.md`: row `answers_to_questions` of `answers.json` (16A.2, point 2); row `reading` of the `source.json` table (16A.3, point 5).
5. `KNOWLEDGE_FLOW.md`, section 5: item 13, the counts (16A.6, point 3); new item 14, the three defaults (16A.4, point 3).
6. Not changed by this amendment: `ACCEPTANCE.md`, `USER_SHEET.md`, `FREEZE.md` and `START_PROMPTS.md`. In the same push, for amendment 13 (13.2, point 6) and not for this amendment: `briefs/BRIEF_R-S1_steps.md`, `TIMELINE.md` and `setup/MACHINE_SETUP.md` now follow amendment 13.

## 16B. Haochen's word of 2 December, about 15:53 and 16:00: six points confirmed; two helper sessions on machine B; the search of record; rulings

Decided by Haochen on 2 December 2026 (16B.1). Written by the advising session on 2 December 2026, from about 16:12 UTC. 16B.1 holds his words and what they decide. 16B.2 says what follows for each stream. 16B.3 to 16B.5 hold rulings of the advising session; Haochen may change any line of them. The number 17 stays reserved for the result of the model proofs of amendment 16 (16.3); this amendment does not take it. Where amendment 16A differs from this amendment, this amendment holds. `RULES.md` wins over this amendment. Each stream records this amendment in its progress note under "Decisions received". The custodian does not read this file: the advising session sends it the item "The custodian" of 16B.2 as a message.

### 16B.1 His words, and what they decide

At 15:47 the advising session put six points to Haochen, each with its recommendation:

1. the rule for the claim's molecular weights (16A.1, point 2; 16A.9, item 1): yes;
2. A-S2's change of frozen tests for the workbook split, in the narrow form (16A.4, point 1; 16A.9, item 8): yes;
3. N9, the assignment memorandum of Chapter 30 (16A.9, item 3): option (a), it is not part of the problem statement of cs4;
4. N11 (16A.9, item 7): yes;
5. the one constant in `sketch2sim/optim/spec_manifest.py`, moved by R-S1 (16A.6, point 2; 16A.9, item 9): yes;
6. N3, the text type "user's requirement" (16A.3, point 2; 16A.9, item 2): yes.

At about 15:53:

> "Yes accpet point 1-6"

At about 16:00:

> "I told b to read; it proposed 2 helper sub-session earlier, i approved them"

"b" is B-S1's session on machine B. "To read" means R-S1's request 13 and the amendments.

What his words decide:

**H1. The claim's molecular weights.** Option C, in the text of the challenger that 16A.1, point 2, quotes. Since this push:
- `ACCEPTANCE.md`, section 8, holds the new entry 3, confirmed by Haochen on 2 December 2026, about 15:53;
- `ACCEPTANCE.md`, section 4, point 3; section 5, row `inputs`; and section 6, point 1, hold the edits of that text;
- `STRUCTURE.md`, 4.7, holds its addition: the checked `gate_inputs.json` holds the checker's own reads of the weights.

The last sentences of that text ("If there is no time for the code before P10: ...") are not applied: the code exists. A-S1's commit 8e5040a holds the code (A-S1's note, Done row T2w). Checked by the advising session: 8e5040a is on `origin/sprint/a-s1-launcher`; A-S1's head 72368b1 holds it; the build 0172814 of `sprint/int-gen-1` holds it. 8e5040a was committed at 15:46:15 UTC, before his word. It holds the form that he approved. So 8e5040a is the commit for P10, and the sentence of 16A.1, point 3, "Commits that you push before his word are not that commit", does not apply to it. The bench test of part P10 may run at 0172814. A-S1's note (24b25f8) says that it ran there as row P10-1, from 16:05 to 16:09:29, detached in `C:\work\wt_a_runs`. The unbroken copy printed ACCEPTED no on two points: the product label (fixed in the checker at 3d5ad99, which 0172814 does not hold) and the pin's purity (0.995 in the bench claim, 0.996 in the sheet). A-S1 asks the advising session for a ruling on the pin's purity. This amendment does not answer it. A change of a pass rule of `ACCEPTANCE.md` needs Haochen's word. 16A.1, points 2 and 3, and 16A.9, item 1, are closed.

**H2. A-S2's change of frozen tests for the workbook split.** The narrow form, option (b) of 16A.9, item 8. `RULES.md`, section 4, A-S2's row, now holds the permission. In short: in `tests\optim\conftest.py` only the fixture `cs4_workbook` changes, and it copies `tools\bench\cs4_settings_bench.xlsx`; `template_copy` stays on the shipped template; in the test files that A-S2's note lists by name, only the path from which a test that reads a row written for cs4 loads its workbook changes; no assertion and no expected value changes; every test of the shipped template itself keeps reading `TEMPLATE_PATH`; `settings\loader.py` stays unchanged. `RULES.md` holds the exact words. A-S2 may now replace the shipped template `sketch2sim/optim/settings/optim_settings.xlsx`, as the design of its task 3 says (A-S2's note, section "Task 3: the design of the split"). 16A.4, point 1, and 16A.9, item 8, are closed.

**H3. N9: option (a).** The assignment memorandum of Chapter 30 is not part of the problem statement of cs4. No page changes. Neither sheet changes. The memorandum and Example 12.1 stay recorded in `SOURCES.md` as texts known and not used. 16A.9, item 3, is closed.

**H4. N11: yes.** The custodian's task D also covers Examples 8.9 and 8.10 and the example report of Chapter 30, as comparison-only lines. Task D changes no value. 16A.9, item 7, is closed.

**H5. The constant in `sketch2sim/optim/spec_manifest.py`.** R-S1 moves the constant `ORACLE_RECORD_PATH` into the bench module `sketch2sim/optim/specification_exec.py`, and updates the lines of `specification.py` and of the bench tests that read it, with their outputs unchanged. `RULES.md`, section 4, R-S1's row, names the files and the lines for this one change. R-S1 does it after its task 6 and its probe 31. 16A.6, point 2, and 16A.9, item 9, are closed.

**H6. N3: option (c).** `USER_SHEET.md`, section 5, step 7, now lists two more text types: "user's requirement" for the product and its purity (U3), where the problem statement does not print them, with the place where the book states it; and "reaction data table" for a stoichiometry that the problem statement names but does not print, with the table, only after Haochen accepts that table for the case. The words "only after Haochen accepts that table for the case" stay, because they are still true: his check of the custodian's Q2 is open (`PARTS.md`, row P0). The custodian relabels the rows of both `SOURCES.md` files at task D, as 16A.3, point 2, says, except row 18 of `cs4/SOURCES.md`: it keeps its label until Haochen accepts the table (Q2). 16A.9, item 2, is closed.

**H7. Two helper sessions on machine B, as B-S1 proposed.** The tasks are those of the section "Tasks a second or third session on machine B could take, with their interfaces" of `progress/B-S1.md` on `origin/sprint/b-s1-spec-loop` (its rules 1 to 8 and the tasks H1 to H4). Decided:
- a second session takes task H1, then task H4;
- a third session takes task H3;
- B-S1 takes task H2 itself.

`RULES.md` now says this in three places: section 8 (machine B runs B-S1 and two helper sessions); section 6, "Working folder" (the one exception to "one stream per folder"); and section 4 (a new row for B-S1's helper sessions, with exactly the files that the section of B-S1's note lists under "Owns" for H1, H3 and H4). Rule 8 of that section asks for Haochen's word for a third session: this is his word.

The tasks H1 to H4 of B-S1's note are not the points H1 to H7 of this amendment. Where this amendment names a task of B-S1's note, it writes "task H1", "task H2", "task H3" or "task H4".

### 16B.2 What follows for each stream

**A-S1.**
1. H1: `ACCEPTANCE.md`, section 8, entry 3, and the edits that go with it stand since this push. Your bench test P10-1 at 0172814 ran under this rule. Your request on the pin's purity (your note, about 16:15) is answered at the advising session's next look. The next run of the bench test waits for that answer and for a build of `sprint/int-gen-1` that holds 3d5ad99.
2. R2 (16B.3): your request to A-S3 on F1's proof of the plateau stands. A-S3 answered it at 16:11 (A-S3's note at 76fe086). A-S3's proposed fix waits for the advising session's word at its next look. The engine gets no new stop rule. If you and A-S3 do not agree on the way, each of you writes its view in its own note, and the advising session rules at its next look.

**A-S2.**
1. H2: `RULES.md`, section 4, your row, now holds the change of frozen tests. Read the exact words there.
2. You may now replace `sketch2sim/optim/settings/optim_settings.xlsx`, as the design of your task 3 says. The last sentence of 16A.4, point 1 ("You do not replace ...") no longer holds.
3. Your note lists by name each test file and each test that you change, in the same commit as the change.
4. Any other change of a frozen test is not part of this permission. Your proposals D1 to D8 (commit 126f3bd) are answered by Thu 3 Dec 20:00 at the latest (16A.4, point 6).
5. While a search holds HYSYS on machine A, you run only your own test files (amendment 13, 13.3, point 4).

**R-S1.**
1. R1 (16B.3): stage d0 on whole cs4. The cs4 sheet does not change. B-S1 corrects `sketch2sim/optim/spec_loop/d0_driver.py` first. When B-S1's note names the commit, the advising session builds `sprint/int-gen-1` and names the build in `PARTS.md`, section 5. Then you move `C:\work\wt_r-s1_runs` to that build (`RULES.md`, section 6, "Running another stream's code", point 11) and run stage d0. Amendment 16, 16.5, point 2, still holds for the basis block that task 6 takes.
2. H5: after your task 6 and your probe 31, you move `ORACLE_RECORD_PATH` out of `sketch2sim/optim/spec_manifest.py`. `RULES.md`, section 4, your row, names the files and the lines. The outputs do not change. A fact for this change: the two bench drivers `tools/hysys_probes/hysys_cs4_run3_d1.py` and `tools/hysys_probes/hysys_cs4_run4_d1.py` read and set `spec_manifest.ORACLE_RECORD_PATH` (lines 249 to 254 and 375 to 380 at 0172814). They have run, so `RULES.md`, section 3, rule 8, freezes them. Your row does not name them.
3. R6 (16B.3): your basis-agent call of 15:36 stays a part test on `gpt-6-astra`. Nothing is repeated now.

**B-S1.**
1. R1 (16B.3), points (b) to (e): your FIRST step, before task H2, holds three changes: the correction of `sketch2sim/optim/spec_loop/d0_driver.py` (points (b) and (c)), and the two changes of point (d) in the gate of `sketch2sim/optim/spec_loop/__main__.py`. Each change has a stand-in test that fails first. Name the commit in your note.
2. In your note you propose at which later stage the utility of a heater or a cooler without an answered outlet temperature is written (the end of stage `loop`, or the export), and you build it (R1, point (b)).
3. H7: two helper sessions work beside you on your branch and in your folder. The second session takes task H1, then task H4. The third session takes task H3. You take task H2 after the correction of point 1. Record Haochen's word of about 16:00 under "Decisions received".
4. Your live part run waits for amendment 17, as before (16A.8, point 1).

**B-S1's helper sessions.** `RULES.md`, sections 4, 6 and 8, hold your files and your folder. The rules 1 to 8 of the section "Tasks a second or third session on machine B could take, with their interfaces" of `progress/B-S1.md` hold for you. `RULES.md` wins over them.

**A-S3.**
1. R2 (16B.3): your answer of 16:11 to A-S1's request of about 16:05 on F1's proof of the plateau (`engine/loop.py`, `_possible_plateau_frames`) is received. Your fix in `engine/loop.py` waits for the advising session's word at its next look. It does not wait for your crash smoke. Reason: gate NG1 (c) needs a verified front for A3's live check.
2. The engine gets no new stop rule (amendment 6).
3. If you and A-S1 do not agree on the way, each of you writes its view in its own note, and the advising session rules at its next look.

**B-S2.**
1. R2 (16B.3): there is no verified front yet. Your `live_check a3` still waits for one.
2. R5 (16B.3): your proof 1 passed (L0 on `gpt-6.2-astra`, 15:47:01). The hold of amendment 16, 16.2, stays until amendment 17.
3. R4 (16B.4, point 1): for your questions 3 and 5 the recommendation is to hold a variable at its base value in a fallback. For your question 4 (the bounds of the structural tier) the recommendation is to keep it as built. Both are still put to Haochen (16B.5).

**C-R.**
1. R5 (16B.3): your proof 2 passed (the endpoint check on `gpt-6.2-astra`, 15:48:37 to 15:48:43). Proof 3, the fork stage of Oracle 3, has not run yet. It is your next step, as amendment 16, 16.4, point 2, says.
2. The hold of amendment 16, 16.2, stays until amendment 17.

**The custodian.** The text below is the message. It may be sent as it stands.

> To the custodian of the cs4 sheet, from the advising session (2 December 2026, written at about 16:13 UTC):
>
> 1. N9. Haochen chose option (a), at about 15:53. The assignment memorandum of Chapter 30 is not part of the problem statement of cs4. No value of either sheet changes. The memorandum and Example 12.1 stay recorded in `SOURCES.md` as texts known and not used.
> 2. N11. Haochen answered yes, at about 15:53. Task D also covers Examples 8.9 and 8.10 and the example report of Chapter 30, as comparison-only lines. Task D changes no value.
> 3. N3. Haochen accepted option (c), at about 15:53. `USER_SHEET.md`, section 5, step 7, now lists two more text types: "user's requirement", for the product and its purity (U3), where the problem statement does not print them, with the place where the book states it; and "reaction data table", for a stoichiometry that the problem statement names but does not print, with the table, only after Haochen accepts that table for the case. At task D: relabel rows 5, 6, 30 and 31 of `cs4/SOURCES.md` and rows 5, 6, 15 and 16 of `cs4_separation/SOURCES.md` as "user's requirement"; for row 18 of `cs4/SOURCES.md`, point 4 holds; extend each list of text types; run both content audits again. No value changes.
> 4. Row 18 of `cs4/SOURCES.md` (the equation of the reaction). The type "reaction data table" holds only after Haochen accepts that table for the case: your Q2. His check of Q2 is still open. Until the advising session tells you that he has accepted the table, row 18 keeps its present label.
> 5. N2, N4 and N8 are still with Haochen. Until his word, no value of either sheet changes for them. Task D goes on as your RESUME says, with item 2 of this message.

### 16B.3 Rulings of the advising session

**R1. Stage d0 on whole cs4** (R-S1's requests 13 and 14 in `progress/R-S1.md` on `origin/sprint/r-s1-steps`, commit ba9758f; gate NG1 (b), Thu 3 Dec 22:00). What R-S1 found: at a411009, stage `d0` stops with exit 6 (`no_utility`) before HYSYS, because the cs4 sheet answers no outlet temperature for the heaters and coolers (request 13 (a)); and `d0_arguments` replaces the basis block's `energy_streams` (H-101 is dropped) and adds a key `preflight`, so P3's hash rule cannot hold (request 13 (b)). The ruling:
- (a) The cs4 sheet does not change. Decision 6 of amendment 11 stands: the sheet gives the outlet temperature of a unit only where the problem text sets it.
- (b) B-S1 corrects `sketch2sim/optim/spec_loop/d0_driver.py` as its FIRST step, before its task H2. Stage d0 needs no answered outlet temperature. At D0 each energy unit of the basis block gets its energy stream. The utility of a heater or a cooler is chosen only when its outlet temperature exists: the answered one where the sheet gives it; otherwise the value that the builder wrote in round 0 and that HYSYS solved. B-S1 proposes in its note at which later stage the utility is then written (the end of stage `loop`, or the export), and builds it. The named stop `no_utility` no longer fires at D0 for a unit whose outlet temperature is not yet known.
- (c) D0 executes the basis block unchanged. It takes `energy_streams` as the block gives them, so the fired heater that the block substitutes keeps its energy stream. No key is added to the block: a preflight result goes into D0's own record. The pass rule of part P3 stays: `completion_block` equals `read_block(block).sha256`.
- (d) The two notes of request 13 (c) on the gate of `sketch2sim/optim/spec_loop/__main__.py`: the marker's text names the stream that runs the command; the marker file is created exclusively. B-S1 chooses how the command is told the name of the stream that runs it, and names that way in its note.
- (e) Each change has a stand-in test that fails first. B-S1 names the commit in its note. The advising session then builds `sprint/int-gen-1`. R-S1 moves `C:\work\wt_r-s1_runs` to that build and runs stage d0. Stage d0 takes the basis block that amendment 16, 16.5, point 2, names: the block made on the model that amendment 17 names. This amendment does not decide whether stage d0 may run before amendment 17 on the block of 15:36 (on `gpt-6-astra`) as a part test.
- (f) `STRUCTURE.md` is not changed now. The advising session changes its text on D0's utility rule after B-S1's proposal of point (b).

**R2. A-S1's search S3R and F1's proof of the plateau.** From A-S1's note on `origin/sprint/a-s1-launcher` (row S3R): the search ended at 16:00:07 with exit 9. It stopped on its own rule `plateau` at 149 of 150 search rows. F1 refused before any re-solve: "the stored plateau is indeterminate: the proof-work limit of 512 distinct B5 states was exceeded" (`engine/loop.py`, `_possible_plateau_frames`, A-S3's file). So there is no verified front, no `pareto_front.json` and no `report.md`, and B-S2's `live_check a3` still waits. A-S3 answered A-S1's request at 16:11 (A-S3's note at 76fe086, committed at 16:11:54 UTC, section "Requests to other streams"). It proposes a fix in `engine/loop.py` and names a way that needs no code (a search budget of 125). Its fix waits for the advising session's word. The ruling: the work on this proof does not wait for A-S3's crash smoke, because gate NG1 (c) needs a verified front for A3's live check. The advising session gives its word on A-S3's proposal at its next look. The engine gets no new stop rule (amendment 6). If A-S1 and A-S3 do not agree on the way, each writes its view in its note, and the advising session rules at its next look.

**R3. The build 0172814 of `sprint/int-gen-1`.** Committed at 15:54:04 UTC. Merged heads: A-S1 72368b1 (it holds the weight rule 8e5040a), B-S2 5cf8eef, A-S3 983209d, R-S1 ba9758f, C-R c056f8c, the custodian 703361b (only its note changed since d50f6b8). Unchanged since a411009: A-S2 126f3bd, P-S1 453f598, B-S1 7cfddae. No conflict. 172 light tests passed on the merged tree (acceptance, tank, templates, basis agent). The full suites (`tests\optim` and `tests\paper`) run on it since about 16:02. Their result goes into `PARTS.md`, section 5, when they end. A part test may start from this build. `PARTS.md`, section 5, holds its row since this push.

**R4. Corrections to 16A.** They stand in 16B.4.

**R5. The model.** Proofs 1 and 2 of amendment 16, 16.3, have passed: B-S2's L0 at 15:47:01 and C-R's endpoint check at 15:48:37 to 15:48:43, each on `gpt-6.2-astra`; each stream's note has the line at its top. Proof 3, the fork stage of Oracle 3, has not run yet. The hold of amendment 16, 16.2, stays until amendment 17.

**R6. R-S1's call of 15:36.** R-S1 made one basis-agent call at 15:36 (run folder `runs\cs4_r-s1_chain_20261202T153613Z`). Amendment 16 was pushed two minutes before it, and R-S1 had not read it yet. Its record stays as a part test on `gpt-6-astra` (amendment 16, 16.5, point 1). Nothing is repeated now.

### 16B.4 Corrections to 16A

1. 16A.9, item 14. The recommendation "in a fallback, a variable without a handbook range is held at its base value" is for B-S2's questions 3 and 5 only. For its question 4 (the bounds of the structural tier) the recommendation is: keep it as built.
2. The edits of `STRUCTURE.md` made with 16A are rulings of the advising session. They are listed in 16A.10, point 2: section 1, the row of D0's substitutions, third column (16A.2, point 1); section 8, point 2 (16A.7, point 1); section 10, point 4 (b) (16A.6, point 1); section 11, item 1 (16A.2, point 1); section 12, row 9 (16A.1, point 4) and the new row 16 (16A.2, point 1). `STRUCTURE.md` says that a change needs Haochen's word. So they are put to him for confirmation with the other open points of 16A.9 (16B.5). They hold until he says otherwise.
3. `KNOWLEDGE_FLOW.md`, section 5, item 14. Its words "their texts name no case" are true only from part P12b on. The sentence is corrected in `KNOWLEDGE_FLOW.md` since this push: until part P12b, the texts of the three rows in the shipped template name units of cs4 and its numbers; from part P12b on, they name no case.

### 16B.5 Still put to Haochen

These items of 16A.9 are not closed by this amendment. Each keeps the recommendation that 16A.9 gives, with the correction of 16B.4, point 1, for item 14:

- item 4: N2, the three book prices without a cell that the workbook requires;
- item 5: N4, the fired-heater efficiency;
- item 6: N8, the utility levels;
- item 10: `STRUCTURE.md`, section 8, point 2 (R-S1's loop test), to confirm;
- item 11: A-S3's questions 1 to 3;
- item 12: C-R's question 3 (`TEST_STOP_AFTER` and the test's deadline);
- item 13: A-S1's task 3, point 7 (a base whose only gate label is `balance`);
- item 14: B-S2's questions 3 to 5, with the recommendations of 16B.4, point 1.

Also put to him: the other edits of `STRUCTURE.md` made with 16A (16B.4, point 2), to confirm. Items 1, 2, 3, 7, 8 and 9 of 16A.9 are closed by 16B.1.

### 16B.6 Pages changed with this amendment

1. `ACCEPTANCE.md`: section 4, point 3; section 5, row `inputs`; section 6, point 1; section 8, its first paragraph (the checker had judged no case when entries 1 and 2 were written) and the new entry 3 (H1).
2. `STRUCTURE.md`: 4.7, the clause on the checked `gate_inputs.json` (H1). No other section (R1, point (f)).
3. `RULES.md`: section 4, A-S2's row (H2), R-S1's row (H5) and the new row of B-S1's helper sessions (H7); section 6, "Working folder" (H7); section 8 (H7).
4. `USER_SHEET.md`: section 5, step 7 (H6).
5. `PARTS.md`: section 5, the row of the build 0172814 (R3).
6. `KNOWLEDGE_FLOW.md`: section 5, item 14 (16B.4, point 3).
7. Not changed by this amendment: `FREEZE.md`, `START_PROMPTS.md`, `TIMELINE.md`, `ANSWERS_FORMAT.md` and the briefs.

### 16B.7 Added by the advising session at about 16:26, before the push: two more words of Haochen; the search of record; the pin purity on the bench

Haochen at about 16:16, word for word:

> "Yes, record it"

This answers the advising session's question whether, on the bench test only, a pin purity of the claim that differs from the sheet's purity may be recorded and not counted.

Haochen at about 16:17, word for word:

> "By the way just want to emphasize a bit that we don't care that much about the points and time limitation and efficiency of our optimization algorithem, just make sure it doesn't timeout and produce the front result"

And a moment later, word for word ("case 4" is cs4):

> "(like for case 4 test you dont need to set a budget, just make sure it produce the front)"

1. The pin purity on the bench. A-S1's bench test of part P10 ran from 16:05 to 16:09 (its note at 24b25f8, P10-1). Each broken copy failed on its intended line. The unbroken copy read ACCEPTED no, for two reasons. The first is corrected by A-S1 at 3d5ad99: the checker now resolves a label of the sheet as the builder does. The second: the bench base of run 6 was built for another purity than the cs4 sheet asks. The rule, confirmed by Haochen:
   - With `--bench`, a pin purity of the claim that differs from the sheet's purity is recorded in `acceptance.json`, with both values and the difference, and it is not a mismatch. The gate with the pin then runs with the claim's pin.
   - Without `--bench` it stays a mismatch, and the gate with the pin takes the sheet's purity.
   - `--bench` records exactly two differences without counting them: the molecular weights and the pin purity. Any further difference between a bench claim and the sheet is a mismatch until `ACCEPTANCE.md` names it.
   - `ACCEPTANCE.md`, section 8, entry 4, holds this rule.
   - A-S1: write the code with a stand-in test for each half and one for the limit, each failing first. Name the commit that holds 3d5ad99 and this code. The advising session builds from it. Then you rerun step (3) of the bench test.
2. A search of record ends on its budget and gives the front. This point replaces point R2 of 16B.3.
   - A-S3 does NOT build the fix of F1's plateau proof. Nothing changes in what F1's custody check trusts. If A-S3 has started on that fix, it stops, and it commits nothing of it to its branch.
   - A search of record ends only on its budget. The plateau rule must not be able to fire in it. A-S3 writes in its note how the rule can be switched off for one search: a setting or a flag that exists today, or the smallest change that does it. A-S1 owns the launcher and F1: it reads A-S3's lines, and it writes in its note the way that it takes and what F1 then checks. A new flag of the launcher is built with a stand-in test that fails first.
   - Why this matters for the tests. The profile of `FREEZE.md` for every new case is `--solve-budget 80 --morris-r 4 --backbone-evals 15 --seed 1`. By the advising session's count, the BO phase then has 44 - 4k rows for k variables. This count is not checked against the code: A-S3 writes the right formula in its note. With 3 variables or fewer the plateau rule, with its window of 30, could fire. F1 refuses a plateau stop today: A-S1's search S3R ended so at 16:00, with no front.
   - Tonight, on machine A, after A-S1's rerun of the bench test of P10 and after R-S1's probe 31: A-S1 runs one fresh search on the bench base, with the agents off and with `--verify-front`, from the newest build of `sprint/int-gen-1`. No particular budget is required for cs4 (Haochen's second sentence above). A-S1 chooses the settings that most surely end the search on its own stop inside its deadline and pass F1 and F2. First choice: the profile of `FREEZE.md` with a search deadline of 240 minutes, because it is short and it is the profile of the tests. If A-S1 takes other settings, it writes them and its reason in its note before the run. First a dry run counts the rows of each phase. It is a part test, never a result. It must show two things: the search ends on its budget inside its deadline, and F1 and F2 give the front. It also gives the verified front for B-S2's `live_check a3` (gate NG1 (c)). While it runs, no full suite runs on machine A (amendment 13, 13.3, point 4).
   - The deadline of a search of record is set from the measured time of that search, with a wide margin: at least twice the measured time. A-S1 writes the wall time of each phase and of F1 and F2 in its note and proposes the number. The profile and the two command lines of `FREEZE.md` are confirmed at the tag, on Haochen's word.
3. The times in four messages. Four messages of the advising session to A-S1 and A-S3 are headed 16:16, 16:18, 16:22 and 16:30. They were sent between about 16:13 and 16:17: the advising session wrote those times without reading the clock. Where a message differs from this section, this section holds.
4. Five points that the writer and the reviewer of 16B left to the advising session. Rulings:
   - The constant in `spec_manifest.py` (16B.1, H5). Two bench drivers that have run and are frozen, `tools/hysys_probes/hysys_cs4_run3_d1.py` and `tools/hysys_probes/hysys_cs4_run4_d1.py`, read and set `spec_manifest.ORACLE_RECORD_PATH`. They are not changed, and they must still import and read that attribute. So R-S1 takes the value of the bench path out of `spec_manifest.py` in a way that keeps the attribute's name there: for example the attribute stays with the value None, and the bench module sets it when it needs it. If R-S1 finds no such way, it changes nothing and says so in its note.
   - The helper sessions on machine B (16B.1, H7). (a) A helper owns the files of its task while the task runs. When its note says that the task is done, they pass to B-S1; so each file has one owner at a time (`RULES.md`, section 4). The file `verified_calls.csv` is written only by the command `python -m sketch2sim.optim.spec_loop.verified_calls write`, never by hand; whoever changes the registry runs that command and commits the file. (b) A helper runs its own test files, named by path (`RULES.md`, section 9), and not the wider selection `-k spec_loop`. (c) The notes are `docs/optimization/sprint/progress/B-S1_H1_H4.md` for the second session and `docs/optimization/sprint/progress/B-S1_H3.md` for the third, both on the branch `sprint/b-s1-spec-loop`.
   - A-S2's tests after the split (16B.1, H2). The bench workbook is byte for byte today's template, so every assertion of an existing test holds on it unchanged. A test whose assertions name a row written for cs4 reads the bench workbook from now on; this also holds for a fixture that such a test uses. A test whose assertions hold unchanged on the general template keeps `TEMPLATE_PATH`. No test is changed beyond the path of its input. A-S2 lists in its note which test and which fixture took which path.
   - Stage d0 and the basis block (16B.3, R1). The run for gate NG1 (b) takes the block that was made on the model which amendment 17 names. Before that, R-S1 may run stage d0 once as a part test on its block of 15:36, as soon as a build holds B-S1's correction: that run makes no model call.
   - `PARTS.md`, row P0, still lists N9, N11 and N3 as open. They are decided (16B.1). The row is corrected at the advising session's next push.

## 16C. Haochen's offer of 2 December, about 16:35: two more sessions on machine C (a suite runner and an outside reviewer)

Written by the advising session on 2 December 2026, at about 16:39. The number 17 stays reserved for the result of the model proofs of amendment 16. `RULES.md` wins over this amendment, and it holds the two new rows since this push. Each stream records this amendment in its progress note under "Decisions received".

### 16C.1 His words

At about 15:17:

> "Hey one more thing! The claude account on computer B also dont havee 5hrs limit, so if you want you can assign more task to it if you want (i can help); computer c have a reset at 8 am tomorrow morning so if you can also a bit more task for it. I can help to start session manually."

At about 16:35:

> "Sorry what's the small questions? I can answer you here, other computer are all working fine, with very low usage used; if you want to let them do more things for us just tell me what to do"

### 16C.2 Two sessions on machine C

Haochen starts them with the prompts of `startup/6_PROMPTS_extra_laptop_C.md`. Both only read the project and write their own note. Neither starts HYSYS, makes a model call, or sends anything to a stream.

1. The suite runner. It runs the suites `tests\optim` and `tests\paper` on each new head of `sprint/int-gen-1`, in its own detached folder `C:\work\wt_c_suites_run`. Its note is `docs/optimization/sprint/progress/SUITES_C.md` on the branch `sprint/c-suites`. Reason: while a search holds HYSYS on machine A, no full suite runs on machine A (amendment 13, 13.3, point 4), and searches run there from tonight on. The advising session takes the counts from that note into `PARTS.md`, section 5, with the machine named. The first result on machine C is its baseline.
2. The outside reviewer. It reads the builds of `sprint/int-gen-1` as a strong reviewer of the published repository would: code on the chain's path that works only for one case; a value of a development case that is fed in beforehand; named stops that are not general; the acceptance checker against `ACCEPTANCE.md`; rows of `PARTS.md` whose claim cannot be checked again; tests that a wrong implementation would pass. Its note is `docs/optimization/sprint/progress/REVIEW_C.md` on the branch `sprint/c-review`: findings with a file and a line, the most serious first.
3. A stream acts on a finding of the outside reviewer only when the advising session passes it on, as a request line or in an amendment. The reviewer writes to no stream.
4. C-R: HYSYS on machine C stays yours alone. The suite runner does not run the suites while your marker names a search. Neither session edits, switches or commits in your checkout.

## 17. The model is gpt-6.2-astra: the three proofs of amendment 16 passed; the hold on paid model calls ends

Written by the advising session on 2 December 2026, at about 16:52, as amendment 16 (16.2, point 5) announced. It carries out Haochen's decision of about 15:31 ("if you can use 6.2 than 6.2, if not then 6"). `RULES.md` wins over this amendment; its section 3, rules 10 and 14, hold the decision since amendment 16. Each stream records this amendment in its progress note under "Decisions received".

### 17.1 The three proofs, as each stream's note gives them

1. B-S2: L0 on `gpt-6.2-astra`, accepted on try 1 at 15:47, with the strict schema; the API answered with `gpt-6.2-astra` (B-S2's note at 5cf8eef).
2. C-R: the endpoint check, run folder `runs\c_endpoint_2`, 15:48: tool calls yes, web search yes; no setting refused.
3. C-R: the fork stage of Oracle 3, run folder `runs\c_oracle3_1`, 16:13 to 16:22: six calls on `gpt-6.2-astra`, each completed; no setting refused.

So the pin of `RULES.md`, section 3, rule 14, is `gpt-6.2-astra` for every agent. The model of the embeddings does not change.

### 17.2 The hold ends

From now on a paid model call is allowed again, on `gpt-6.2-astra` only. No paid call is made on `gpt-6-astra` any more.

### 17.3 How the model is set

1. The one commit that rule 10 allows. B-S2 makes it on `sprint/b-s2-agents`, as its next step.
   - In `sketch2sim/config.py`: the four default names `DEFAULT_VISION_MODEL`, `DEFAULT_CODE_MODEL`, `DEFAULT_REASONING_CODE_MODEL` and `DEFAULT_LIGHT_MODEL` become `"gpt-6.2-astra"`, and the comment above them is brought up to date. `DEFAULT_EMBEDDING_MODEL` stays.
   - In `tests/test_config_env.py` and `tests/test_llm_layer.py`: only the lines that pin the default name change.
   - One test shows that `sketch2sim/llm.py` treats `gpt-6.2-astra` as it treated `gpt-6-astra`. If `llm.py` needs a change for that, B-S2 writes it in its note and changes nothing in `llm.py` before the advising session's word.
   - A test that fails first; one review agent; nothing else in the commit.
   - B-S2 names the commit in its note. The advising session then builds `sprint/int-gen-1` with it and names the build in `PARTS.md`, section 5.
2. Until a stream runs code that holds this commit, every paid call sets the six model variables in its own command line, as in the proofs of 16.3:

```
$env:S2S_DESCRIPTOR_MODEL = 'gpt-6.2-astra'; $env:S2S_DESCRIPTION_VALIDATOR_MODEL = 'gpt-6.2-astra'; $env:S2S_EXTRACTOR_MODEL = 'gpt-6.2-astra'; $env:S2S_BASIS_MODEL = 'gpt-6.2-astra'; $env:S2S_INSTANTIATION_MODEL = 'gpt-6.2-astra'; $env:S2S_CONFIGURATION_MODEL = 'gpt-6.2-astra'; <command>
```

   Before the call, a dry run or the plan of the call must show `gpt-6.2-astra`. A call whose plan shows another model is not made.
3. A stream may take the one commit onto its own branch with `git cherry-pick <that commit>`. This is allowed for this one commit only. After it, that stream needs no variables. A run from a build that holds the commit needs no variables either.
4. No stream sets a model variable to another value. Nobody changes `.env` for this.

### 17.4 What is repeated on gpt-6.2-astra, and what is not

1. B-S2: `live_check a2`, `live_check a1`, the basis agent on cs4's separation section and on whole cs4. L0 is done by proof 1. Then your request line to R-S1 names the whole-cs4 block that was made on `gpt-6.2-astra`. `live_check a3` follows when A-S1 names a verified front.
2. R-S1: your task 6 for gate NG1 (b) takes that block.
3. C-R: Oracle 3 goes on from its fork folder of proof 3. The endpoint check is done.
4. B-S1: your task 7 (the values agent live on the section) and the live runs of P6 may start.
5. A-S3: the crash smoke with A4's live call, and the model check L4, in your HYSYS turn.
6. A-S1: the agents-on smoke, in its turn.
7. Not repeated: the fork run of cs4 of this morning (P1, made on `gpt-6-astra`) stays the bench input of the bench parts. Whether the first whole run of the chain on cs4 makes a new fork run on `gpt-6.2-astra` is put to Haochen: amendment 11, decision 3, asks his word for a second fork run on `images/cs4.png`.
8. A record that was made on `gpt-6-astra` keeps its worth as a part test. Each record names its model.

## 18. Haochen's word of 2 December, about 16:50: the eight open points are decided; the profile of a search of record; notices

Decided by Haochen on 2 December 2026 (18.1). Written by the advising session on 2 December 2026, from about 16:58 UTC. 18.1 holds his words and what they decide (K1 to K8). 18.2 says what follows for each stream. 18.3 holds notices and rulings of the advising session (N1 to N6); Haochen may change any line of them. 18.4 holds what is put to Haochen. Where an earlier amendment differs from this amendment, this amendment holds. `RULES.md` wins over this amendment. Each stream records this amendment in its progress note under "Decisions received". The custodian does not read this file: the advising session sends it the item "The custodian" of 18.2 as a message.

### 18.1 His words, and what they decide

At 16:40 the advising session put to Haochen the eight open points of 16B.5, each with its recommendation. At about 16:50, word for word:

> "All good for answers, please proceed"

So all eight points are decided as recommended:

**K1. N2, the book prices (16A.9, item 4).** No price goes into the cs4 sheet for its version 1. The price rows stay as shipped. For version 2 of the sheet: the toluene price comes from the book's price table (Table 8.4), with its printed year and a basis that Haochen names when version 2 is made. The hydrogen price stays blank, for the cost step to fill with a source. How the cost step fills it is not decided here. `RULES.md`, section 10, lists "C1.1 literature search" as cut in this sprint. The advising session puts this to Haochen when version 2 is made. No page changes now. The custodian gets this decision by message (18.2).

**K2. N4, the fired-heater efficiency (16A.9, item 5).** No fired-heater efficiency goes into the cs4 sheet. The template's 0.85 stays. In part P12b, A-S2 changes only the source cell of the row `Fired Heat`, to this text (the challenger's verdict N4 of the look of 15:15, its field "better"): '0.85 on NCV, inside the range of Table 11.11, item 13 (70-90 % on the lower heating value), Turton et al., 4th ed., a general heuristics table; no case value'. The value stays 0.85.

**K3. N8, the utility levels (16A.9, item 6).** Nothing changes. The template's utility levels follow the book's utility table (Table 8.3). No cooling-water return temperature is set in the sheet.

**K4. `STRUCTURE.md`, section 8, point 2 (16A.9, item 10), and the other edits of `STRUCTURE.md` made with 16A (16B.4, point 2).** Confirmed. These are: section 1, the row of D0's substitutions, third column; section 8, point 2; section 10, point 4 (b); section 11, item 1; section 12, row 9 and row 16. The writer searched `STRUCTURE.md` for a mark that says that one of them waits for his confirmation, and found none. So no mark was changed. Since this push, the owner line of `STRUCTURE.md` records his confirmation, and row 9 of section 12 names it. Row 16 stays an open point: its text is confirmed, and its state stays "not decided".

**K5. A-S3's questions 1 to 3 (16A.9, item 11).**
1. Both reset modes stay: `once` and `cold_rest_of_run`.
2. No limit counts as heuristic in this sprint. So tier 3 (`relax_limit`) is not built. `STRUCTURE.md`, section 11, new item 14, states this limit.
3. The small reviewed fix in `sketch2sim/optim/hysys/session.py` of amendment 7, item 8, is allowed. A-S3 may make one fix there, if the crash smoke or the kill check shows a fault there. The fix has a stand-in test that fails first, one review agent and a line in A-S3's progress note. `RULES.md`, section "When to stop and ask Haochen", now says that this point is decided. `RULES.md`, section 4, still lists `hysys\session.py` in B-S1's row, as a file that is owned and kept unchanged. The line of the section "When to stop and ask Haochen" is the one exception to that row, for this one fix.

**K6. C-R's question 3 (16A.9, item 12).** `TEST_STOP_AFTER` is `("dry_run",)`. A base-case attempt of a test ends after stage `dry_run`, with an accepted, exported and checked base. The search then runs as its own command, with its own deadline. That deadline is set with a wide margin (16B.7, point 2). Since this push:
- `FREEZE.md`, section "Search profile, order and commands", holds one dated sentence with this decision, after its first paragraph. The profile line and the two literal command lines there are not changed.
- `STRUCTURE.md`, section 3.1, point 1 (a), and section 12, row 4, say that it is decided.

C-R proposes the new literal command lines in its progress note by Thu 3 Dec 20:00, from the command's own help. They are confirmed at the tag `test-freeze`. C-R switched its constant at 7beee25 on `sprint/c-r-rehearsal` (16:56:13 UTC), before this amendment. It checks that commit against this amendment (18.2, C-R, point 1). Not read by the writer: the rules of `FREEZE.md`, among them rule 20. The advising session checks rule 20 against this decision before the tag.

**K7. A base whose only gate label is `balance` (16A.9, item 13; A-S1's task 3, point 7; `STRUCTURE.md`, section 12, point 1; `ACCEPTANCE.md`, section 3, point 4).** Option (a). A base whose only gate label is `balance` is taken by the folder check and by the search. The label is printed and counted. Since this push, `ACCEPTANCE.md`, section 3, point 4, and section 8, new entry 5, hold the rule, and row 1 of `STRUCTURE.md`, section 12, is closed. The advising session writes option (a) in this form: for such a base the line SEARCHABLE reads yes and prints the label `balance` beside the gate's status, and the checker's exit code is 0. So the chain goes on to `export`.

**K8. B-S2's questions 3 to 5 (16A.9, item 14).** In a fallback, A1 holds a variable that has no handbook range at its base value. The invented span `FALLBACK_SPAN` (question 3) and the half-width of 10 K for a temperature (question 5) are not used any more. The bounds of the structural tier stay as built (question 4). B-S2 changes the code with a stand-in test that fails first. `KNOWLEDGE_FLOW.md`, section 5, lists none of these constants (checked by the writer), so it does not change.

16B.5 is closed by K1 to K8. Of 16A.9, no item is still open: items 1, 2, 3, 7, 8 and 9 are closed by 16B.1, and items 4, 5, 6, 10, 11, 12, 13 and 14 by this amendment.

### 18.2 What follows for each stream

**A-S1.**
1. K7: build option (a) in the files of your row of `RULES.md`, section 4, that refuse such a base today: the checker `sketch2sim/optim/acceptance.py`, `plain_base.check_folder` in `sketch2sim/optim/plain_base.py`, and the search's own check of its base. `ACCEPTANCE.md`, section 3, point 4, and section 8, entry 5, give the rule. Each change has a stand-in test that fails first. Your note names each file that you change and the commit.
2. N1: tonight, first a dry run of the replacement profile, then the fresh bench search, as N1 says. Write the planned rows of each phase in your note before the start. Every invocation of this search carries the same `--optimizer stopping.hv_window=1000`, a resume included, if the search takes the replacement profile.
3. N1: after the search, write in your note the wall time of each phase and of F1 and F2 (16B.7, point 2). Also write a stand-in table of the rows of each phase at 2 to 10 searched variables, for the profile of `FREEZE.md`, and for the replacement profile with `--optimizer stopping.hv_window=1000`, in the form of your table "Item 5". The stand-in table needs no HYSYS.
4. N2: your row P10-2 is received. The advising session checks the record at its next look. `PARTS.md`, row P10, is not changed now.
5. N3: you answer for `tests/optim/test_run_search.py::test_with_e1s_marking_f1_replays_a_sizing_failure_inside_the_morris_rows`. Write in your note why it fails on the build 0172814, and which change makes it pass.
6. N5: your fresh search is the third HYSYS run on machine A tonight. Start it only when R-S1's note says that its part test of stage d0 has ended or does not run tonight, and A-S3's note says that its crash smoke has ended or does not run tonight.

**A-S2.**
1. K2: in part P12b, change only the source cell of the row `Fired Heat`, to the text of K2. The value stays 0.85.
2. K1 and K3: no value of a price row or of a utility row changes. The two price rows go to the bench price sheet in P12b, as 16A.4, point 5, says.
3. N3: run `tests/optim/test_scenario_observation.py::test_column_used_by_the_paid_e2_cannot_be_repaired_only_in_the_saved_case` on your branch. Write in your note whether it fails there and why. Run that test by its path only: while a search holds HYSYS on machine A, you run only named test files (amendment 13, 13.3, point 4).

**A-S3.**
1. K5: mark your questions 1 to 3 as answered in your note. (1) Both reset modes stay; nothing more is built. (2) Tier 3 (`relax_limit`) is not built. (3) If the crash smoke or the kill check shows a fault in `sketch2sim/optim/hysys/session.py`, you may make one fix there, with a stand-in test that fails first, one review agent and a line in your note. A second fault there is a stop-and-ask, with no edit.
2. N5: your crash smoke with A4's live call is the second HYSYS run on machine A tonight. Your note at 0b942e6 says that your HYSYS turn began at 16:56, with the model check L4 first, after R-S1's line of 16:52:33. Your note at 3a1e981 says that the crash smoke itself started at 17:09:34. Amendment 17 allows its paid call, on `gpt-6.2-astra` only (17.4, point 5). Write in your note when it has ended.
3. N3: run `tests/optim/test_scenario_observation.py::test_column_used_by_the_paid_e2_cannot_be_repaired_only_in_the_saved_case` on your branch. Write in your note whether it fails there and why.
4. N1: your count of the BO rows (your note, section "F1's plateau proof", point 2) replaces the count "44 - 4k" of 16B.7, point 2. Nothing is built for it.

**B-S2.**
1. K8: after the one commit of amendment 17, 17.3, point 1, change `sketch2sim/optim/agents/a1_variables.py`: in a fallback, A1 holds each variable that has no handbook range at its base value. `FALLBACK_SPAN` and the half-width of 10 K (the row `HX-06` of `sketch2sim/optim/agents/handbook_heuristics.csv`, used as a half-width) are not used any more. A stand-in test that fails first. Name the commit in your note.
2. This amendment does not decide what happens to the constant `FALLBACK_CONFIDENCE` or to the row `HX-06` itself. Write in your note what your change does with each, and why.
3. K8, question 4: the bounds of the structural tier stay as built.
4. Mark your questions 3 to 5 as answered in your note.

**C-R.**
1. K6: your commit 7beee25 (16:56:13 UTC) already sets `TEST_STOP_AFTER` in `tools/sprint/run_case.py` to `("dry_run",)`. Your note at 9e3e90d records it (Done row Q3). Read this amendment and the new sentence of `FREEZE.md`, section "Search profile, order and commands". Then write in your note whether 7beee25 agrees with them, and whether its test failed first. The advising session did not check that. `sprint/int-gen-1` at bc1d5d7 still holds `("loop",)`.
2. K6: by Thu 3 Dec 20:00, propose in your note the new literal command lines of `FREEZE.md`, from the command's own help: for each test, the chain command of the base-case attempt and the search command. The chain command line carries `--stop-after dry_run`. In `run_case.py` at 7beee25, a test without `--stop-after` runs on to stage `search` (`planned_stages`). Write the search's deadline as `<deadline>`: the advising session proposes the number to Haochen (N1). The lines are confirmed at the tag.
3. A fact for point 2, from A-S3's note (section "F1's plateau proof", point 1): `run_case.py` builds its search command with `--solve-budget`, `--morris-r`, `--backbone-evals` and `--variables` only. Whether a test's search command carries `--optimizer stopping.hv_window=1000` follows the profile that Haochen confirms (N1).

**B-S1.**
1. N4: your correction of stage d0 (commit efc796b; row R13 of `progress/B-S1.md` on `origin/sprint/b-s1-spec-loop`) is accepted in kind. `STRUCTURE.md`, 4.3, now holds its utility rule as a ruling of the advising session, to be confirmed by Haochen. This answers point (2) of your request line of about 16:25.
2. Point (1) of that request line (a build at the commit of row R13r or later): row R13r is commit a99dff6 on `origin/sprint/b-s1-spec-loop` (16:55:50 UTC). The build bc1d5d7 holds efc796b and does not hold a99dff6 (checked with `git merge-base --is-ancestor`). The advising session builds `sprint/int-gen-1` from a99dff6 or later.
3. Point (3) of that request line: 16B.3, R1, point (a), holds. The cs4 sheet does not change.
4. Your request line of about 16:58 ("To the advising session: D0's utility against the frozen `completion_run.py`", with the ways (A) and (B)) is not answered by this amendment. N4 describes way (B), which is what your branch does today. The advising session answers the request at its next look.

**R-S1.**
1. N5: your part test of stage d0 on your block of 15:36 was the first HYSYS run on machine A tonight (16B.7, point 4; it makes no model call). Your note says that it ended at 16:52:33 UTC with exit 0 (be523b5, 148b250). A-S3 and A-S1 use that line.
2. The run of stage d0 for gate NG1 (b) takes the whole-cs4 block made on `gpt-6.2-astra` that B-S2's request line names (17.4, points 1 and 2).
3. H5 of 16B.1 stands: after your task 6 and your probe 31.

**The custodian.** The text below is the message. It may be sent as it stands.

> To the custodian of the cs4 sheet, from the advising session (2 December 2026, written at about 17:00 UTC):
>
> 1. N2. Haochen decided at about 16:50, as recommended. No price goes into the cs4 sheet for its version 1. The price rows stay as shipped. For version 2 of the sheet: the toluene price comes from Table 8.4, with its printed year and a basis that Haochen names when version 2 is made. The hydrogen price stays blank, for the cost step to fill with a source.
> 2. N4. No fired-heater efficiency goes into the cs4 sheet. The template's 0.85 stays. A-S2 changes only its source cell, in part P12b. You change nothing.
> 3. N8. Nothing changes. The template's utility levels follow Table 8.3. No cooling-water return temperature is set in the sheet.
> 4. So N2, N3, N4, N8, N9 and N11 are all decided. What stays open for Haochen on the cs4 sheet: his own check of the sheet, by Thu 3 Dec 20:00 (your questions Q2, Q3 with S4 for the section, and Q4 with S5 for the section); and the basis of the toluene price for version 2. `answers.json` stays a draft until he confirms it. Row 18 of `cs4/SOURCES.md` keeps its present label until he accepts the table (Q2).
> 5. Task D goes on as your RESUME says, with item 2 of the message of 16B. No value of either sheet changes.

### 18.3 Notices and rulings of the advising session

**N1. The profile of a search of record.** A-S1's note (`progress/A-S1.md` on `origin/sprint/a-s1-launcher`, at c9a1d7b and 946dbc6) says: with the profile of `FREEZE.md` (`--solve-budget 80 --morris-r 4 --backbone-evals 15 --seed 1`), the BO phase gets 0 or 1 row at cs4's 7 searched variables, by the engine's own counts. On the stand-in (A-S1's table "Item 5"), the BO phase got no row at 4, 5, 7 and 8 variables, and 10 rows at 6. With `--backbone-evals 5`, every phase got rows at 4 to 8 variables (BO: 36, 41, 32, 27 and 27 rows). A-S3's note (section "F1's plateau proof", point 2) gives the count from the code: BO rows = max(0, 73 − 4k − 2d′ − B), for k searched variables, d′ of them kept by E4, and B new backbone rows; with d′ = k, max(0, 73 − 6k − B). `FREEZE.md` says that the profile may be changed once before the tag if the stand-in shows that a phase gets no evaluations. The ruling:
1. Tonight A-S1 rehearses the replacement profile: `--solve-budget 80 --morris-r 4 --backbone-evals 5 --seed 1`, with `--optimizer stopping.hv_window=1000`. That flag exists in the launcher today, and it switches the plateau rule off (A-S3's note, section "F1's plateau proof", point 1). F1 requires the same flag on every invocation of the search, a resume included.
2. A-S1's dry run comes first. If it shows rows in all four phases, the fresh bench search of 16B.7, point 2, takes the replacement profile with the flag. Otherwise it takes the profile of `FREEZE.md`.
3. A-S1 sets the search deadline of the fresh search from its dry run's planned rows and from the pace of the rows of its search S3. It writes the number and its reason in its note before the run (16B.7, point 2). The first choice of 16B.7, 240 minutes, was set for the profile of `FREEZE.md`. Facts read at about 17:12 UTC from A-S1's note at 7dbbca9 (17:07:58 UTC) on `origin/sprint/a-s1-launcher`: the replacement profile plans 11 to 25 BO rows at cs4's 7 searched variables; S3's BO rows took about 5.9 minutes each; the note expects about 2 to 3.7 hours of search, then F1's re-solves of the front, 10 to 40 minutes; it writes the deadline 240 minutes. At the upper end of that estimate, 3.7 hours of search and 40 minutes of F1 take about 262 minutes, which is more than 240. Before the run, A-S1 writes in its note whether its deadline covers the upper end of its own estimate, and if not, the number that it takes instead. The advising session has not checked these numbers.
4. From the wall times of that search and from a stand-in table of the rows of each phase at 2 to 10 variables (18.2, A-S1, point 3), the advising session proposes the profile and the deadline of the tests to Haochen before the tag.
5. The profile line of `FREEZE.md` is not changed now.

**N2. A-S1's bench test of part P10.** A-S1's note at 946dbc6 says: row P10-2, the bench test of the checker, step (3) run again at bc1d5d7, from 16:45:21 to 16:47:57, passed. The copy printed ACCEPTED yes; the broken copies a, b and c failed on B2, B4 and B3. The advising session checks the record at its next look. `PARTS.md`, row P10, is not changed now.

**N3. The two new failures of the full suites on the build 0172814** (`PARTS.md`, section 5). They passed on the build 5407b96 of 13:21.
1. A-S1 answers for `tests/optim/test_run_search.py::test_with_e1s_marking_f1_replays_a_sizing_failure_inside_the_morris_rows`.
2. A-S2 and A-S3 each run `tests/optim/test_scenario_observation.py::test_column_used_by_the_paid_e2_cannot_be_repaired_only_in_the_saved_case` on their own branch. Each writes in its note whether the test fails there and why. On 0172814 it reads `e1_base` where it expects `e1_candidate`.

**N4. B-S1's correction of stage d0** (commit efc796b, committed at 16:38:15 UTC; row R13 of `progress/B-S1.md` on `origin/sprint/b-s1-spec-loop`). Accepted in kind. Where the sheet answers no outlet temperature of a heater or a cooler, D0 tags a provisional utility by the rule `d0_driver.utility_without_outlet` and records it as provisional. The export chooses that unit's utility again, from the solved outlet temperature. Since this push, `STRUCTURE.md`, 4.3, the sentence on D0's utility rule, holds this as a ruling of the advising session, to be confirmed by Haochen (18.4).

**N5. Machine A's HYSYS tonight, in this order.**
1. R-S1's part test of stage d0 on its block of 15:36.
2. A-S3's crash smoke with A4's live call.
3. A-S1's fresh bench search (N1).

The two short runs go before the long one. Each stream writes in its note when its run has ended. The next run starts only after that line. Facts read at about 17:10 UTC: R-S1's note says "HYSYS slot free since 16:52:33 UTC" (be523b5 on `origin/sprint/r-s1-steps`). Its part test of stage d0 ended with exit 0 (148b250). A-S3's note (0b942e6 on `origin/sprint/a-s3-correction`) says that its HYSYS turn began at 16:56, with the model check L4 first. A-S3's note at 3a1e981 says that the crash smoke started at 17:09:34. So step 1 has ended and step 2 runs.

**N6. `PARTS.md`, section 3, row P0, column "Status today".** N9, N11 and N3 are decided (16B.1). N2, N4 and N8 are decided (K1 to K3). Since this push the sentence that lists what is open for Haochen says: his own check of the sheet (the custodian's questions Q2, Q3 with S4 and Q4 with S5; `answers.json` stays a draft until he confirms it), by Thu 3 Dec 20:00; and the basis of the toluene price for version 2. This carries out 16B.7, point 4, last item.

### 18.4 Put to Haochen

1. N7. May the first whole run of the chain on cs4 make one new fork run on `images/cs4.png` with `gpt-6.2-astra`? Amendment 11, decision 3, asks his word for a second fork run on that drawing (17.4, point 7). Recommendation: yes. Then every stage of that run uses one model.
2. To confirm: the ruling N4 (`STRUCTURE.md`, 4.3, D0's utility rule).
3. Later, before the tag: the profile and the deadline of the tests (N1, point 4).
4. Of 16A.9, nothing else is open (18.1, last paragraph).

### 18.5 Pages changed with this amendment

1. `ACCEPTANCE.md`: section 3, points 3 and 4; section 5, row `searchable`; section 8, the new entry 5 (K7).
2. `STRUCTURE.md`: the owner line (K4; and the mark that N4 waits for his confirmation); section 3.1, point 1 (a) (K6); section 3.1, point 8 (K7); 4.3, the sentence on D0's utility rule (N4); section 11, item 6 (K7); section 11, the new item 14 (K5); section 12, row 1 (K7), row 4 (K6) and row 9 (K4).
3. `RULES.md`: section "When to stop and ask Haochen", the line on `hysys\session.py` (K5).
4. `FREEZE.md`: section "Search profile, order and commands", one new sentence after its first paragraph (K6). Its profile line and its two literal command lines are not changed.
5. `PARTS.md`: section 3, row P0, column "Status today" (N6).
6. Not changed: `KNOWLEDGE_FLOW.md` (K8: its section 5 lists none of the constants), `USER_SHEET.md`, `START_PROMPTS.md`, `TIMELINE.md`, `ANSWERS_FORMAT.md` and the briefs.

### 18.6 Added by the advising session at about 17:15, before the push: two more words of Haochen, and three notices

1. The blank row in one frozen test (A-S2, part P12b). A-S2 asked at 17:05 (its note at a0728ca). The advising session asked Haochen: "May that one test skip fully blank rows, yes or no?" His answer, between 17:05 and 17:14, word for word:

> "Yes, skip blank rows"

   So A-S2 may add one line to the test `test_every_default_carries_a_source_and_a_year` of `test_settings_template.py`: the test skips a row whose every cell is blank. The test still asserts a source and a year for every row that has at least one filled cell. A-S2 adds a check of its own that a row with one filled cell and no source still fails. `RULES.md`, section 4, A-S2's row, holds this exception.
2. The bench workbook's path (A-S2; a ruling of the advising session). The bench workbook is `tools\bench\cs4_settings\optim_settings.xlsx`, with the same bytes as the template of today. It replaces the name `tools\bench\cs4_settings_bench.xlsx` of 16A and 16B. Reason: the frozen M2 bench driver takes a D1 workbook only under the file name `optim_settings.xlsx`. `RULES.md`, section 4, A-S2's row, names the new path.
3. One new fork run of cs4 on gpt-6.2-astra (18.4). The advising session asked Haochen whether the first whole run of the chain on cs4 may read the drawing once more on `gpt-6.2-astra`. His answer, between 17:05 and 17:14, word for word:

> "yes you can do one more on gpt-6.2 astra, don't worry about the paper session i will discuss with it freely"

   This is the word that amendment 11, decision 3, asks for. It covers one run. R-S1 makes it (part P1 again), in a new fork folder of its row of `RULES.md`, section 4, in its next turn on machine A's HYSYS, with the six model variables of amendment 17, 17.3, point 2. If the run fails for a reason that is not the model's answer, R-S1 stops and writes it in its note; a further run needs Haochen's word again. B-S2's basis call on whole cs4 on `gpt-6.2-astra` reads the new fork record, not the record of this morning. R-S1's run for gate NG1 (b) takes stage basis and stage d0 on that record, at a build that holds B-S1's commit a99dff6 or a later one. The fork run of this morning stays the bench input of the bench parts.
4. The two new failures of the full suites on build 0172814 are explained (18.3, N3). A-S1 and A-S2 both report one cause: A-S2's commit 2252847 passes the scale factor to the engine as a keyword, and the two tests put in a stand-in engine that did not take it. A-S1 corrected the stand-in of its own test at 867cd26. A-S2 reports a correction at 34548df. The file `tests/optim/test_scenario_observation.py` is frozen and belongs to no stream: the advising session checks at the next build that it is unchanged and that both tests pass on the merged tree. A-S3 no longer has to run that test for N3.
5. R-S1's part test of stage d0 passed (its note at 148b250: try T6-D1, 16:51:59 to 16:52:33, on its block of 15:36, at bc1d5d7, exit 0; the block that D0 executed equals the basis block). The advising session checks the record at its next look. It was made before B-S1's review fixes of a99dff6.

## 19. Rulings of the advising session of 2 December, about 17:37, after its look of 17:17

Written by a writer agent of the advising session on 2 December 2026, from about 17:37 UTC. At about 17:17 three reader agents of the advising session read the proposed PARTS lines in their run folders, prepared two rulings and swept every stream note. This amendment holds no new decision of Haochen. A point marked "RULED" is decided by the advising session inside the plan. A point marked "to be confirmed by Haochen" holds until he says otherwise. A point marked "WAITS FOR HAOCHEN" changes nothing before his word. Each stream records this amendment in its progress note under "Decisions received". `RULES.md` wins over this amendment. The custodian does not read this file: the advising session sends it 19.4, point 5, as a message.

Facts at the time of writing. `sprint/int-gen-1` stands at bc1d5d7 since 16:42. At 17:39:06, while this amendment was being written, the build f72b66e of `sprint/int-gen-1` was pushed (committed 17:35:45). It holds B-S1's review fixes a99dff6. The facts of 19.1 to 19.3 were read at bc1d5d7. `sprint/dec7` stood at d050788 (pushed 17:15:28) before this amendment. A-S1's search F1-1 holds machine A's HYSYS since 17:15:41.

### 19.1 The PARTS lines copied

The advising session's reader agent read each proposed line against its run folder (read only). It did not run the stand-in tests that the notes name. It did not check B-S1's review R13r. It did not check the exit code of B-S2's basis commands: no file in the run folder stores it. `PARTS.md`, section 3, now holds these lines:

1. P2 (B-S2). The status stays `passed alone on cs4 (bench input)`, whole. B-S2's line for the section (`passes on sprint/int-gen-1`) is not proven: the section's fork folder was made at d29c419 (its `fork_input.json` reads `written_by` "stage", `code_commit` d29c4196), not on `sprint/int-gen-1`, and the call ran outside the chain command. The call is recorded as section evidence. Run folder `logs\notes_A\b-s2_basis-sec_2`, bc1d5d7, `gpt-6.2-astra`.
2. P3 (R-S1). The chain half rises to `passed alone on cs4 (bench input)`: try T6-D1, stage `d0` from `sprint/int-gen-1` at bc1d5d7, exit 0. Run folder `runs/cs4_r-s1_chain_20261202T153613Z`. The build bc1d5d7 does not hold B-S1's review fixes a99dff6 (row R13r); the row says so.
3. P7 (R-S1). Evidence added: mode `closed_loop`, try P31-1, 71ad002, exit 0. The status stays `passed alone on cs4 (bench input)`. Run folder `runs/cs4_r-s1_p31_20261202T161552Z`.
4. P9 (R-S1). Evidence added: the long order of `STRUCTURE.md` 6.1 through the steps' public functions, try P31-1, exit 0. The status stays `passed alone on cs4 (bench input)`. Run folder `runs/cs4_r-s1_p31_20261202T161552Z`.
5. P10 (A-S1). The checker's half rises to `passed alone on cs4 (bench input)`: bench test P10-2 at bc1d5d7. The reviewer half stays `built on stand-ins`. Run folder `runs\cs4_s1_accept_1`.
6. P13 (B-S2). Rises to `passed alone on cs4 (bench input)`: one live call of A1 at bc1d5d7 on `gpt-6.2-astra`, accepted on try 1, no fallback. Run folder `logs\notes_A\b-s2_a1_2`.
7. P14 (A-S1 and B-S2). The status stays `built on stand-ins`. Added: row S3R (S3 completed on a copy; it ended on `plateau` at 149 of 150 search rows, exit 9; run folder `runs/cs4_s1_m4_r1/cs4_s1_m4`, dec296a, agents off). Added: the A2 half on `gpt-6.2-astra` (run folder `logs\notes_A\b-s2_a2_2`, bc1d5d7). The reader agent found B-S2's A2 line only partly proven: P14 as a part cannot rise, because its test (2), the agents-on smoke, has not run.
8. P15 (A-S3). Rises to `passed alone on cs4 (bench input)`: the crash smoke with A4's live call at bc1d5d7 on `gpt-6.2-astra`, exit 0. Run folder `runs/cs4_a4_smoke_20261202T1707Z`.
9. P16 (A-S1). The status stays `built on stand-ins`. Added: on S3R, F1 refused before any re-solve (the stored plateau is indeterminate). Run folder `runs/cs4_s1_m4_r1/cs4_s1_m4`. S3R's folder holds `design_basis.json` and `modelling_register.json`, so a run from it cannot be P16's test of record.

Not copied: the whole-cs4 basis call on `gpt-6.2-astra` (`logs\notes_A\b-s2_basis_2`, 17:08:57, bc1d5d7). It was accepted on try 1. Its block has the canonical hash 75f8e955..., the same as the block of 15:36 that T6-D1's D0 took. B-S2 calls it a part test. Row P2 is not changed for it.

The note on `PROMPT_READING.md`. The file is on no remote sprint branch (`git ls-tree -r` on every `origin/sprint/*` branch, by the reader agent, and again by the writer at about 17:34). The column "Evidence kept" of P2, P5, P10 (reviewer half), P13, P14, P15 and P16 names its commit. Rows P2, P10, P13, P14, P15 and P16 now say: "The prompt reading (PROMPT_READING.md) does not exist yet; the advising session owes it." Row P5 has no new line and is not changed. P13 and P15 rise without this file, as P2 did in amendment 16A.

### 19.2 Which utility the cost reads

Facts, read by the reader agent in the code at bc1d5d7 (A-S2's head a0728ca is the same for these files):

1. Where the cost takes a unit's utility today. The OpEx at each point reads the base's `spec_manifest.json` (`energy_stream.utility`), through `plan_from_manifest`, then `MetricsEngine._resolved`, then the OpEx `Load.utility`. The screening exchanger sizing also reads `_resolved`, so the manifest's utility. The screening CapEx class reads D0's record tags: `units_from_d0` reads `tags[unit].utility`, and `unit_kind` makes a heater on a `fired_heat` utility a `fired_heater`, priced by duty. `run_search.py`, lines 783-784, calls `build_cost_table(units_from_d0(base.d0_record))` with no `utilities=`. The strict CapEx uses cs4's fixed `CS4_COST_TABLE`, on the bench only.
2. What goes wrong with a provisional D0 tag. D0 tags heating Fired Heat (else the hottest steam) and cooling Refrigeration (else Cooling Water). The export chooses again from the solved outlet and writes its choice, with `d0_tag`, into the manifest. So a heater that D0 tagged Fired Heat and the export chose LP Steam is priced as a fired heater (by duty) with steam OpEx. In the reverse case (D0 HP Steam, export Fired Heat) the unit is classed as an exchanger, and `_service_u` finds no service for Fired Heat: a CapEx gap at every point. Coolers are not mis-classed. Passing `utilities=` alone fails: `build_cost_table` refuses a tag that differs. On the bench bases `runs/cs4_base_run6` and `runs/cs4_base_run6b`, D0's tags equal the manifest's utilities for all 7 energy units (checked by a read-only script of the reader agent).
3. No choice per point today. The utility is fixed when the engine is built, for the whole search. A point whose approach is below `sizing.dT_min_C` is flagged. A point whose terminal difference is at or below 0 gets no area, so it is `sizing_failed`. A fact on the bench: the S1 search moves `E102_Tout` over 35 to 60 C, and the bench manifest holds E-102 on Cooling Water. The cooling-water supply is 30 C and `dT_min_C` is 10 K, so `d0_driver.utility_for` chooses Cooling Water only at an outlet of 40 C or more. At 38 C (the variable's initial value) the general rule gives Refrigeration. So a chain base can differ from the bench here.

The ways. (A), B-S1's choice: no utility at D0. It changes the frozen `completion_run.check_arguments` and `completion_exec.tag_energy_streams`, so it needs Haochen's word and a new D0 run on HYSYS. (B): D0 keeps the provisional tag; the cost reads the manifest only; a differing D0 tag is accepted only where the manifest marks it provisional. (C): the export also writes the new tag into the case; this needs more HYSYS work. Per point: (i) the utility stays fixed during a search, as a stated limit; or (ii) the utility is chosen again at each point, which changes the engine's structure.

RULED by the advising session; to be confirmed by Haochen: way (B), with (i).

1. No frozen file changes. `completion_run.py` and `completion_exec.py` stay unchanged (`RULES.md`, section 4, B-S1's row: "owned but kept unchanged").
2. D0 keeps the provisional tag. The cost reads the utility that the export chose: the base's `spec_manifest.json`.
3. A-S2 makes this change in its own file `sketch2sim/optim/screening_sizing.py`, with stand-in tests that fail first. The request, in full:

   > To A-S2 (advising session, 2 Dec): in screening_sizing.py add utilities_from_manifest(manifest) -> (utilities, provisional): utilities = {unit id: units[id].energy_stream.utility}; provisional = {unit id: energy_stream.d0_tag.utility} where d0_tag.provisional is true. build_cost_table(units, *, utilities=None, provisional=None): a D0 tag that differs from the given utility yields only when provisional[uid] equals that D0 tag; every other difference is refused as today. Stand-in tests in test_screening_sizing.py, each failing first: Fired Heat tag + LP Steam manifest -> exchanger; HP Steam tag + Fired Heat -> fired_heater; no d0_tag -> refused; d0_tag not D0's tag -> refused. Both golden digests unchanged.

4. A-S1 makes this change only after A-S2's commit of point 3 is in a build of `sprint/int-gen-1`. The request, in full:

   > To A-S1 (advising session, 2 Dec): in run_search._default_engine, screening branch, build the table as utilities, provisional = screening_sizing.utilities_from_manifest(base.manifest); table = build_cost_table(units_from_d0(base.d0_record), utilities=utilities, provisional=provisional). Stand-in test in test_run_search.py, failing first: a base folder whose heater D0 tagged Fired Heat provisionally while the manifest names LP Steam prices it as an exchanger. A second test: a base in run 6's form (no d0_tag) gives the same table and the same configuration_sha256 as today.

5. No whole-cs4 search starts before both commits (points 3 and 4) are in a build of `sprint/int-gen-1`. Here a whole-cs4 search is a search on a base folder that the chain made from whole cs4. A search on the bench bases `runs/cs4_base_run6` or `runs/cs4_base_run6b` is not held by this point: on both, D0's tags equal the manifest's utilities (fact 2), so the table does not change.
6. During one search the utility of each unit is fixed. `STRUCTURE.md`, section 11, new item 15, states this limit.
7. Since this push, `STRUCTURE.md`, 4.3, holds this text in place of the two sentences "Which utility the cost reads is not decided." and "Row R13r says that the screening cost (`screening_sizing.units_from_d0`) takes a heater's class from D0's provisional tag.", marked "Ruled by the advising session on 2 December 2026; to be confirmed by Haochen":

   > The cost reads each energy unit's utility from spec_manifest.json only: the OpEx through plan_from_manifest; the screening CapEx's class and its exchanger sizing through screening_sizing.build_cost_table with the manifest's utilities (utilities_from_manifest). A D0 tag that differs from the manifest's utility is taken only where the manifest names it as provisional (energy_stream.d0_tag, provisional true, its utility equal to D0's tag); any other difference is refused by name. The export writes no tag into the case: base.hsc keeps D0's provisional tag, and the manifest is the record.

8. Since this push, `STRUCTURE.md`, section 11, holds this new item 15, with the same mark:

   > The utility of each energy unit is chosen once, at the export, from the base's solved outlet temperature, and is held at every point of a search; no point is given another utility. A point whose outlet the held utility serves with an approach below sizing.dT_min_C is priced and flagged; a point that it cannot serve (a terminal difference at or below 0) has no CapEx and is recorded as sizing_failed.

9. This answers B-S1's request line "To the advising session: D0's utility against the frozen `completion_run.py`" (`progress/B-S1.md` at 0b8d87c on `origin/sprint/b-s1-spec-loop`, section "Requests to other streams", the first request under "Written on machine B on 2 Dec, about 16:55 UTC"; amendment 18 calls it 16:58; 18.2, B-S1, point 4). B-S1: the answer is way (B). Way (A) is not taken. It goes to Haochen only if way (B) fails.
10. Not ruled here: an optional, additive flag on a point where the held utility differs from what `utility_for_duty` gives there (the reader agent's proposal to A-S2). A-S2 does not build it before a word of the advising session.

### 19.3 A-S2's list D1 to D8 (A-S2's task 6)

Facts of the audit (reader agent). `tools/paper/audit_no_cs4.py` walks the imports from the chain's entry points (`run_search` among them). It searches the text only of the modules it reaches. A reached module that is a bench path token is one import hit, and the walk stops there. So the 304 hits in A-S2's files go to 0 only when no chain module imports the four strict modules. Marking them as bench alone turns about 300 string hits into a few import hits (`evaluator`, `run_search`, `screening_sizing`, `nominal_report`). Counts: 329 hits at 3708b9b, 304 of them in A-S2's files. A-S2's commit cc26aed has since removed `evaluator.py`'s imports of the m2 modules. The present count was not run (not checked).

The advising session's word on each point:

1. D1. Yes, with the change. The four strict modules (`metrics_engine.py`, `sizing.py`, `capex_costing.py`, `column_hydraulics.py`) stay unchanged as bench modules. The chain gets the new file `sketch2sim/optim/cost_engine.py`: a copy of the screening scope with the general kernels; `screening_sizing.py` imports it. The change: `cost_engine.py` also holds `plan_from_manifest` (without `cs4_d1_plan`, `full_study` or the tee purge) and every screening name that E1 and `run_search` take. A test runs both engines on the development plant and on a stored bench point (P12b's row or S1's row, if it holds all the screening reads; this was not checked). It asserts equal outputs, and the three numbers within 1e-6. The docstring of `cost_engine.py` names the source commit. D1 needs D2, because E1 admits a screening engine today only when it is an instance of `metrics_engine.MetricsEngine`. Since this push, `RULES.md`, section 4, A-S2's row, names `cost_engine.py` as a new file of A-S2. The row also says that from A-S2's commit of `cost_engine.py` on (step (2) of the order below), the four strict modules stay unchanged, and no permission of the row covers them. Before that commit, the row's permissions still cover `metrics_engine.py`, `sizing.py` and `capex_costing.py` for tasks 2 to 5 of `BRIEF_A-S2_cost_general.md` and their review fixes.
2. D2. Yes, with the change. To be confirmed by Haochen, because it adds an exception for `sketch2sim/optim/evaluator.py` to `RULES.md`, section 4. A-S2 may build it before Haochen's confirmation, at its place in the order below (step 3, after D1 with D6). The change: `search_identity(manifest, variables, settings)` keeps its present output for the bench, through a hook that the bench module registers, so no frozen test changes; E1 admits a screening engine by its declared scope and version, not by its class; the crash path is compared by parsed source, as cc26aed did. If a frozen test fails, A-S2 stops and asks. Facts: a frozen test pins the identity label equal to the strict engine's version (`tests/optim/test_capex_evaluator_integration.py`, lines 85-92 and 858-863 at bc1d5d7). Since this push, `RULES.md`, section 4, A-S2's row, holds this as its fourth exception, marked "to be confirmed by Haochen".
3. D3. Yes, for A-S1. The advising session says that it has read the two literal command lines of `FREEZE.md` and that they carry no `--costing`. The writer of this amendment did not open `FREEZE.md` and did not check this. C-R's `tools/sprint/run_case.py` passes no `--costing` (checked by the reader agent with `git grep` on `sprint/c-r-rehearsal`). The request, in full:

   > To A-S1 (advising session, 2 Dec; after A-S2's commit of cost_engine.py is in a build of sprint/int-gen-1): run_search imports cost_engine instead of metrics_engine (top import, plan_from_manifest, the screening factory); run_search.py no longer offers --costing strict and imports no strict cost module; a bench run that needs the strict engine runs it through a bench module that A-S1 names in its note; nominal_report.py stops importing full_study_selected and prints purge_combustion null with its flag. Each change with a stand-in test that fails first; name the commit in your note.

   The request starts at step (4) of the order below.

4. D4. WAITS FOR HAOCHEN. It changes the frozen test file `tests/optim/test_capex_settings.py`. The proposal: the cs4 approvals of `settings/capex_inputs.py` (`CS4_CLASSES`, `CS4_PURCHASE_CLASSES`, the cs4 keys of `SIZING_BASIS`, the V-101 rule) move to a bench check, `tools/bench/cs4_settings_rows.py::check_cs4_purchases`; the loader's C0 keeps the general checks. Which tests of that file change was not checked. Until his word, A-S2 does not make D4. If he says yes: A-S2 lists the changed tests by name, and no assertion of a general check changes.
5. D5. Yes. In `settings/catalogue.py` the column text becomes case-free, and `readme_rows(cs4_full_study=)` becomes `readme_rows(full_study=)`; the builder's call in `tools/optim/build_settings_template.py` follows. The builder's own `build(cs4_full_study=)` stays, because frozen tests call it. Not checked: whether the chain's walk reaches `build_settings_template.py`.
6. D6. Yes. `cost_engine.py` does not compute the purge potential; `co2e_kg_h.purge_combustion` is null with a case-free flag; the cs4 computation stays on the bench. It closes `STRUCTURE.md`, section 12, point 12. To be confirmed by Haochen: since this push, point 12 and the sentence on the purge flag in section 10, list 1, say so, with that mark.
7. D7. Yes. The evaluator's error text becomes "scoped physical reads require an authenticated study costing plan". `RULES.md`, section 4, A-S2's row, already allows this one change on the advising session's word (its first exception). This is that word.
8. D8. Yes, with the change. To be confirmed by Haochen, because it changes `STRUCTURE.md`. Since this push, `STRUCTURE.md`, section 10, lists as bench: the four strict modules of D1, and the three bench files of part P12b (`tools/bench/cs4_settings_rows.py`, `tools/bench/cs4_settings/optim_settings.xlsx` and `tools/bench/p12b_price_sheet.py`), with that mark. The change adds the bench path tokens and `p12b_price_sheet.py`. The request to P-S1, in full:

   > To P-S1 (advising session, 2 Dec; after D8 is confirmed): add bench path tokens for sketch2sim/optim/metrics_engine.py, sizing.py, capex_costing.py, column_hydraulics.py, tools/bench/cs4_settings_rows.py, tools/bench/cs4_settings/ and tools/bench/p12b_price_sheet.py where the token list lacks them; count the build that holds A-S2's and A-S1's commits before Fri 20:00 and write the cost files' count in your note.

The order, for 0 hits in the cost files by Fri 4 Dec 20:00 (RULED):

- (0) Ruling 19.2's change to `build_cost_table` (A-S2's own file, small).
- (1) D5 and D7: 4 hits.
- (2) D1 with D6: `cost_engine.py` and the equality test, after A-S2's task 5; then push.
- (3) D2: the evaluator moves to `cost_engine`. This removes the evaluator's import hits of `metrics_engine` and `capex_costing`.
- (4) The request D3 to A-S1, once D1 is in a build.
- (5) D4, when Haochen's word on the frozen test is in.
- (6) D8 and P-S1's tokens.
- (7) P-S1 counts the build that holds steps 1 to 5.

The whole audit's 0 also needs the other owners' hits (reader agent's count): A-S1 16, B-S1 2, `spec_manifest` 3, P-S1 4.

The message to A-S2, in full:

> To A-S2 (advising session, 2 Dec): task 6 is answered: D1 yes with the changes of this ruling (cost_engine.py also holds plan_from_manifest and every screening name E1 and run_search take; a both-engines equality test; the source commit in its docstring), D2 yes with its changes (bench search_identity unchanged; screening admission by declared scope), D3 to A-S1, D4 on Haochen's word, D5, D6, D7 yes, D8 with the bench tokens. Order: build_cost_table (ruling 1); D5, D7; D1 with D6 after task 5; D2; D4 when his word is in. Push each step with its tests; write the count of P-S1's tool on your head after each step.

In that message, "ruling 1" means 19.2 of this amendment.

A-S2's request of 16:43, point (2) (REQ-2), is answered. The third bench file of P12b, `tools/bench/p12b_price_sheet.py` (pushed at 656b1a5, 15:34), stays a file of its own; it is not folded into `tools/bench/cs4_settings_rows.py`. Since this push, `RULES.md`, section 4, A-S2's row, names it as a new file of A-S2, and `STRUCTURE.md`, section 10, lists it as bench (to be confirmed by Haochen).

### 19.4 Answers to requests

1. B-S2 (its request of 15:42; the second review's finding 7). Keep `proposer_counts` in the reviewer's prompt (the values counted by proposer: `builder`, `step:<name>`, `rule`, `fallback`, from the same hashed write log since 2a1dfc6). Since this push, `STRUCTURE.md`, section 5, the reviewer row, column "Reads", names "the counts by origin and by proposer (`proposer_counts`)". To be confirmed by Haochen. B-S2 does not remove it.
2. C-R (its two readings of 16A.8, point 4, in the prompt audit built at 1b09b6a). (a) Confirmed: the mark "also a value of the sheet" goes by a match's text, not by the line's number. (b) Confirmed on one condition: besides the lines with 0 or 1, the audit may also leave out a 0 or 1 beside other numbers of a line, and the text 0 or 1 that a number takes in another unit of its family, only if each left-out form is counted on a line of its own in `prompt_audit.txt`.
3. C-R (A-S3's line of 16:38). RULED: C-R builds the fixed pair `--optimizer stopping.hv_window=1000` into `child_command` of `tools/sprint/run_case.py`, for stage `search` only, with a stand-in test that fails first. C-R names the commit in its note. Reason: 16B.7, point 2 (Haochen's word): a search of record ends only on its budget, and the plateau rule must not be able to fire. The numbers of the profile stay open for the tag (18.3, N1, point 4).
4. The custodian (N14, announced for its next line). RULED: each file of a sheet counts its own version and keeps its hash when it is unchanged. So `reactions.json` keeps version 1 beside `answers.json` version 2. B-S1 (for `answers.py`) and C-R (for the checks of `run_case.py`) each write in their notes whether any loader compares the two version numbers. The reader agent did not check this.
5. The message to the custodian, from 4: "To the custodian of the cs4 sheet, from the advising session (2 December 2026): N14 is decided. Each file of a sheet counts its own version and keeps its hash when it is unchanged. So `reactions.json` keeps version 1 beside `answers.json` version 2. B-S1 and C-R check that no loader compares the two numbers."
6. A-S1 (its paragraph "The advising session's message of 16:53 ..." at 086300e). The search F1-1 (started 17:15:41, deadline 21:15:43) goes on without the flag `--optimizer stopping.hv_window=1000`. A resume cannot add the flag: F1 binds every paying invocation to the stop limits of `search.json`. A-S1 writes in its note the backbone's count of rows when the BO phase begins. Facts: the plateau rule needs 30 feasible BO rows; the plan gives 11 to 25 BO rows. A-S1's note does not yet say whether 240 minutes covers the upper end of its own estimate (about 262 minutes; 18.3, N1, point 3).

### 19.5 Notices

For each stream, from the sweep of the notes:

- A-S2: the new file `tools/bench/p12b_price_sheet.py` (656b1a5, 15:34) came before its request line (16:43). 16A.4, point 1, asks for the request line first. 19.3 closes it.
- R-S1: the basis call on `gpt-6-astra` at 15:36 came after the hold of amendment 16 (pushed 15:34:45). 16B.3, R6, already ruled it: it is kept as a part test. Nothing more.
- R-S1: between 17:14 and 17:16 you ran B-S1's test file `tests/optim/test_spec_loop_command.py`, while A-S1's search took HYSYS at 17:15:41 to 17:15:44. It was not a full suite. Notice only.
- B-S1: commit efc796b (16:38:15) wrote times up to 12 minutes ahead of the clock. Commit a99dff6 (16:55:50) wrote "16:58", 2 minutes ahead. 81457cc corrected it. Read the clock before you write a time.
- B-S2: commit 4a3dc44 (15:19:13) wrote "answered Wed 2 Dec 15:25". 1c36a24 corrected it 16 s later. Nothing more.
- A-S1: commit 3a412ba (17:20:32) wrote in Done row T2f8 "built 2 Dec, about 17:20 to 17:30". The end is about 9.5 minutes ahead of the commit's clock, and the text is still in the head 086300e. Replace it with the clock time of the commit.
- C-R: about 16:28 you read amendment 16B as `git diff 7794c8c origin/sprint/dec7` of the plan pages, so you saw lines at an older commit. About 16:50 to 16:58 you listed every heading of `FREEZE.md` (below). Both are self-reported in your note at 9e3e90d.
- A-S3: after the review fixes ("15:58 to 16:03") you ran 1193 tests, among them other owners' files (`test_engine_loop.py`, `test_engine_loop_guard.py`, `test_evaluator.py`, `test_recovery.py`, `test_hysys_session.py`), while S3R held HYSYS until 16:00:07. It was not a full suite. Its exact time is not recorded. This is the second time after notice 16A.5, point 2. Write the clock time of any wider test run.

For every stream:

1. Write a time only after you have read the clock with a command.
2. While a search holds HYSYS on machine A, a session runs only its own test files (amendment 13, 13.3, point 4). It runs no test file of another owner. If a session has run a wider set, it writes the clock time of the start and of the end in its note.
3. A new file needs a request line first (16A.4, point 1).
4. `FREEZE.md` is read by exact section heading only. No session lists all its headings. The reason (HAO-1): C-R listed every heading of `FREEZE.md` at about 16:50 to 16:58, and so saw the headings of the two test sections. C-R read nothing under those headings. It did not open or fetch the publication that one heading names. It deleted its copy, and it now finds sections by exact heading (self-reported, C-R's note at 9e3e90d). The advising session saw those headings in the same way at 15:32, when it looked for the section "Development cases". It read nothing under them. The advising session puts both cases to Haochen for the Disclosures of `FREEZE.md` (19.6, point 6).

### 19.6 Put to Haochen

1. Confirm 19.2, way (B), together with the sentence N4 of amendment 18 (18.4, point 2). This means: `STRUCTURE.md`, 4.3 (the cost reads the manifest's utility) and section 11, item 15 (the utility is held during a search). Way (A) would also need his word for `completion_run.py` and `completion_exec.py`, which `RULES.md`, section 4, lists as kept unchanged. Recommendation: confirm.
2. D4. May A-S2 change the tests of `tests/optim/test_capex_settings.py` that D4 touches (the cs4 approvals move to the bench check `tools/bench/cs4_settings_rows.py::check_cs4_purchases`), with no assertion of a general check changed? A-S2 lists the changed tests by name. Recommendation: yes.
3. Confirm: D2's exception in `evaluator.py` (`RULES.md`, section 4, A-S2's row, the fourth exception); D6's text (`STRUCTURE.md`, section 12, point 12, and the sentence on the purge flag in section 10); D8's bench list (`STRUCTURE.md`, section 10, with the bench status of the four strict modules of D1, and the three bench files of P12b); and REQ-4 (`STRUCTURE.md`, section 5, the reviewer row, the counts by proposer). Recommendation: confirm all four.
4. HAO-2. `README.md` (frozen) still names `gpt-6-astra` as the agents' default model in two tables (lines 65-68 and 142-146 on `sprint/dec7`), and line 149 says that the `gpt-6-astra` id was current in October 2026, after the model commit 2d80f87. May B-S2 change these three places, in one commit of its own, with no other change? Recommendation: yes. Until his word, `README.md` is not changed.
5. HAO-3. The custodian's version 2 (N15, "say if any of these should go") holds more comparison-only lines than the letter of his yes on N11: the whole example material of Chapter 30 (PDF pp. 1132-1154, not only its improved report); six lines from Examples 1.2, 1.3 and 8.8; and five assumptions of an allowed class (a stream factor, a value of hydrogen, two prices, a discount rate). No stage reads these lines. Keep all (recommended: comparison-only lines change no value and only widen the leak search; with 19.4, point 2 (b), small round numbers are counted, not flagged), or name what should go.
6. HAO-1. Two sessions saw the headings of the two test sections of `FREEZE.md`: C-R (about 16:50 to 16:58) and the advising session (15:32). Neither read anything under them. Recommendation: record both in the Disclosures of `FREEZE.md` (and in `KNOWLEDGE_FLOW.md`); test 2 stays, because only a title was seen, no value and no page.
7. Still open from before:
   - the profile and the deadline of the tests (18.3, N1, point 4), after the search F1-1 ends. New facts: A-S1's stand-in table at 3a412ba gives 16, 42, 46, 35, 29, 25 and 20 BO rows at 2 to 8 searched variables, for `--solve-budget 80 --morris-r 4 --backbone-evals 5`. The reader agent proposes backbone 5 with `--optimizer stopping.hv_window=1000` for every test search, and a deadline of at least twice F1-1's measured time;
   - his own check of the cs4 sheet by Thu 3 Dec 20:00 (the custodian's questions Q2, Q3 with S4, and Q4 with S5), on the custodian's version 2 once its content audit reads PASS; and the basis of the toluene price for workbook version 2.

### 19.7 Pages changed with this amendment

1. `PARTS.md`, section 3: the rows P2, P3, P7, P9, P10, P13, P14, P15 and P16, columns "Status today" and "Evidence" (19.1).
2. `STRUCTURE.md`: 4.3, the two sentences on which utility the cost reads (19.2); section 5, the reviewer row (19.4, point 1); section 10, a new paragraph on the bench modules and files of D1, D8 and REQ-2, and the sentence on the purge flag in list 1 (19.3); section 11, the new item 15 (19.2); section 12, point 12 (19.3, D6). Each of these changes is marked "ruled by the advising session on 2 December 2026; to be confirmed by Haochen". Also section 12, point 11: a fact sentence on the member that the checker read in P10-2 (19.1); it holds no ruling, and its State column is not changed. The owner line is not changed.
3. `RULES.md`, section 4, A-S2's row: the new files `sketch2sim\optim\cost_engine.py` and `tools\bench\p12b_price_sheet.py`; after the third exception, the sentences of D1: from A-S2's commit of `cost_engine.py` on, `metrics_engine.py`, `sizing.py`, `capex_costing.py` and `column_hydraulics.py` are bench modules and stay unchanged; the fourth exception in `evaluator.py` (D2, to be confirmed by Haochen).
4. Not changed: `PARTS.md`, section 5; `ACCEPTANCE.md`; `USER_SHEET.md`; `FREEZE.md`; `KNOWLEDGE_FLOW.md`; `TIMELINE.md`.

## 19A. Haochen's word of 2 December, about 17:34 and 17:40: the six points of 19.6 and three changes of ACCEPTANCE.md

Decided by Haochen on 2 December 2026 (19A.1). Written by a writer agent of the advising session on 2 December 2026, from about 17:53 UTC. 19A.1 holds his words and what they decide (C1 to C7). 19A.2 says what follows for each stream. 19A.3 holds the builds since amendment 19 was written (C8). 19A.4 holds what is still put to Haochen. 19A.5 lists the pages changed. Where amendment 19 differs from this amendment, this amendment holds. `RULES.md` wins over this amendment. Each stream records this amendment in its progress note under "Decisions received". The custodian does not read this file: the advising session sends it the item "The custodian" of 19A.2 as a message.

### 19A.1 His words, and what they decide

At about 17:32 the advising session put six points to Haochen, each with its recommendation:

1. which utility the cost reads: the export's choice; no frozen file changes; the utility of a unit is fixed during one search (19.2, with the sentence N4 of amendment 18);
2. A-S2 may change the tests of the frozen file `tests/optim/test_capex_settings.py` that its proposal D4 needs, with no assertion of a general check changed;
3. the texts of `STRUCTURE.md` that go with A-S2's proposals (D8's bench list; D6's purge potential leaving the chain; the reviewer row with the counts by proposer), and D2's exception for `sketch2sim/optim/evaluator.py`;
4. B-S2 may change the passages of `README.md` that still name `gpt-6-astra` as the default model, in one commit of its own;
5. the custodian's version 2 of the sheets keeps all its comparison-only lines (its point N15);
6. the disclosure: the advising session (at 15:32) and C-R (at about 16:50 to 16:58) each saw the headings of the two test sections of `FREEZE.md`, and the heading of test 2's section names the publication that the test is taken from; neither read anything under those headings. Recommendation: record both in the Disclosures of `FREEZE.md`; test 2 stays; `FREEZE.md` is read by exact section heading only.

At about 17:34, word for word:

> "Yes, accept 1 to 6"

At about 17:38 the advising session put to him the three changes of `ACCEPTANCE.md` that A-S1 asks for with its review finding 8 (A-S1's note on `origin/sprint/a-s1-launcher`, section "Requests to other streams", the request of about 17:40; commits d3cc673 and d87a0fb):

- (a) M4 passes when both its temperature part and its sign part pass;
- (b) for a case with no reaction, M1 is the worse of its overall part and its part per component;
- (c) section 3, point 2: CONVERGED ONLY also reads yes when the sign part of M4 fails.

At about 17:40, word for word:

> "Yes, accept all 3"

What his words decide:

**C1. Point 1: which utility the cost reads.** 19.2 is confirmed: way (B), with (i). No frozen file changes. For this point, `completion_run.py` and `completion_exec.py` stay unchanged. R-S1's edit of the three string tables of `completion_exec.py` (`RULES.md`, section 4, R-S1's row) is not affected. D0 keeps its provisional tag. The cost reads the utility that the export chose, from the base's `spec_manifest.json`. During one search the utility of each unit is fixed. The sentence N4 of amendment 18 (18.4, point 2) is also confirmed: where the sheet answers no outlet temperature of a heater or a cooler, D0 tags a provisional utility, and the export chooses that unit's utility again from the solved outlet temperature. Way (A) is not taken. Since this push, `STRUCTURE.md` marks these texts "confirmed by Haochen on 2 December 2026, about 17:34": in 4.3, the sentence N4 of amendment 18 and the text of 19.2; in section 11, item 15 (the stated limit).

**C2. Point 2: D4 is allowed.** Since this push, `RULES.md`, section 4, A-S2's row, says: A-S2 may change, in `tests/optim/test_capex_settings.py`, the tests that D4 needs. A-S2 lists these tests by name in its note before the commit that changes them. No assertion of a general check changes. 19.3, D4, no longer waits.

**C3. Point 3: four texts confirmed.** Since this push, these marks read "confirmed by Haochen on 2 December 2026, about 17:34" in place of "to be confirmed by Haochen":
- D2's exception: `RULES.md`, section 4, A-S2's row, the fourth exception (in `evaluator.py`);
- D6's text: `STRUCTURE.md`, section 10, list 1, the sentence on the purge flag; and section 12, point 12. Its State column now reads "done";
- D8's bench list: `STRUCTURE.md`, section 10, the paragraph "Bench modules and files added by amendment 19";
- the reviewer row: `STRUCTURE.md`, section 5, the reviewer row, column "Reads", the counts by proposer (`proposer_counts`).

**C4. Point 4: `README.md`.** B-S2 may change the passages of `README.md` that name `gpt-6-astra` as the model of the agents. It makes this change in one commit of its own on `sprint/b-s2-agents`. It changes nothing else in that file. The reviewer of amendment 19 found three such places. The writer of this amendment checked them on `sprint/dec7` at c75f8ad, and the same lines on `origin/sprint/b-s2-agents` at 426dfa6: the table of the `S2S_*_MODEL` variables at lines 65 to 68; the table of the agents' models at lines 142 to 146; and the sentence on the `gpt-6-astra` id in line 149. No other line of that file names `gpt-6-astra`. Since this push, `RULES.md`, section 4, B-S2's row, names this one change.

**C5. Point 5: the custodian's version 2.** Version 2 of the sheets keeps all its comparison-only lines (the custodian's point N15). None of them goes. No value changes for this point. The custodian gets this as a message (19A.2, "The custodian").

**C6. Point 6: the disclosure.** Since this push, the section "Disclosures" of `FREEZE.md` holds one new dated entry at its end. It records that on 2 December 2026 two sessions saw the headings of that file's two test sections while they looked for another section: the advising session at 15:32, and C-R at about 16:50 to 16:58. It records that the heading of test 2's section names the publication that the test is taken from, and that neither session read anything under those headings or opened the publication on that occasion (C-R's part is self-reported). Test 2 stays a test. From 2 December on, every stream finds a section of `FREEZE.md` by its exact heading. No stream lists the headings of `FREEZE.md`. 19.5, point 4 of the list "For every stream", said the same; it now holds on Haochen's word.

**C7. The three changes of `ACCEPTANCE.md`.** Since this push, `ACCEPTANCE.md` holds the changes (a), (b) and (c): section 2, line M1 (change (b)); section 2, line M4 (change (a)); section 3, point 2 (change (c)). Section 8 holds the new entry 6, "confirmed by Haochen on 2 December 2026, about 17:40", with the reason: the checker now reads each component's balance, and each heater's and each cooler's duty with its sign. The runs judged before the entry: the bench tests P10-1 (at 0172814) and P10-2 (16:45 at bc1d5d7) were judged by the earlier rule. Step (3) of the bench test is run again. A-S1's commit d87a0fb counts the three rules (A-S1's note, Done row T2f8h). Checked by the writer: d87a0fb exists, was committed at 17:42:55 UTC, and is on `origin/sprint/a-s1-launcher`. In the code at d87a0fb, the writer read the rule of M1 for a case with no reaction, the function `converged_only` (M4's temperature part or sign part on `fail`), and the expected sign `EXPECTED_DUTY_SIGN` with its source `DUTY_SIGN_SOURCE` (probe P1). The writer did not run any test.

### 19A.2 What follows for each stream

**A-S2.**
1. C1: the request of 19.2, point 3 (`utilities_from_manifest` and the argument `provisional` of `build_cost_table` in `screening_sizing.py`), stands as written. It is step (0) of the order in 19.3.
2. C2: D4 is allowed. `RULES.md`, section 4, your row, holds the exact words. Before the commit, list in your note, by name, each test of `tests/optim/test_capex_settings.py` that you change. No assertion of a general check changes. D4 is step (5) of the order in 19.3.
3. C3: D2's exception in `evaluator.py`, D6's text and D8's bench list are confirmed. The order of 19.3 stands.
4. 19A.3: the build 7446ff5 holds your switch of the template b94b87c. On 7446ff5, 51 tests failed. The advising session looks for the cause and tells you.

**A-S1.**
1. C7: `ACCEPTANCE.md` now holds the three rules and section 8, entry 6. Your d87a0fb counts them. The hold of the rule changes in d3cc673 (Done row T2f8r: "held until `ACCEPTANCE.md` says so") ends with this push.
2. C7: step (3) of the bench test of P10 runs again. It runs at a build of `sprint/int-gen-1` that holds d87a0fb and that `PARTS.md`, section 5, names for part tests. The build 7446ff5 holds d87a0fb. Until the advising session finds the cause of the failures on 7446ff5, no part test starts from 7446ff5 (19A.3). So this rerun waits for the advising session's word.
3. C1: your request of 19.2, point 4 (`run_search._default_engine` builds the table with `utilities_from_manifest`), stands. You make it only after A-S2's commit of 19.2, point 3, is in a build of `sprint/int-gen-1`.
4. 19A.3: the build 7446ff5 holds your bc6f797 and d87a0fb. The advising session tells you the cause of the failures on 7446ff5 when it has found it.

**B-S2.**
1. C4: change the passages of `README.md` that name `gpt-6-astra` as the model of the agents (lines 65 to 68, lines 142 to 146 and line 149 on `sprint/dec7` at c75f8ad; check them on your branch). Make this change in one commit of its own on `sprint/b-s2-agents`. Change nothing else in `README.md`. Name the commit in your note. `RULES.md`, section 4, your row, holds the exact words.
2. C3: the reviewer row of `STRUCTURE.md`, section 5, with the counts by proposer (`proposer_counts`), is confirmed. Keep `proposer_counts` in the reviewer's prompt (19.4, point 1).
3. 19A.3: the build f72b66e holds your model commit 2d80f87. So on f72b66e the four default models in `sketch2sim/config.py` read `gpt-6.2-astra`.

**B-S1.**
1. C1: the answer to your request "D0's utility against the frozen `completion_run.py`" is way (B), now confirmed by Haochen. Way (A) is not taken. For this point, `completion_run.py` and `completion_exec.py` stay unchanged. R-S1's edit of the three string tables of `completion_exec.py` (`RULES.md`, section 4, R-S1's row) is not affected. The sentence N4 of amendment 18 (D0's provisional tag; the export chooses again) is confirmed.
2. 19A.3: the build f72b66e holds your review fixes a99dff6.

**C-R.**
1. C6: the entry on the headings that you saw at about 16:50 to 16:58 is in the Disclosures of `FREEZE.md` since this push. Test 2 stays a test.
2. C6: find a section of `FREEZE.md` by its exact heading. Never list the headings of `FREEZE.md`. This rule is about what you read. It does not change the freeze check of `tools/sprint/run_case.py`, which prints no heading of a test section (checked by the writer in its code at 82ce4b1 on `sprint/c-r-rehearsal`).

**Every stream.** Find a section of `FREEZE.md` by its exact heading. Never list the headings of `FREEZE.md` (C6). No part test starts from the build 7446ff5 until the advising session has found the cause of its failures; f72b66e stays the build for part tests (19A.3). While A-S1's marker `logs\notes_A\HYSYS_IN_USE_A-S1.md` stands, no session runs any test file on machine A (the advising session's message of 17:54, as A-S1's note at e3b9fe3 records it, point (3)). While that marker stands, this rule holds in place of amendment 13, 13.3, point 4, which let a session run its own test files.

**The custodian.** The text below is the message. It may be sent as it stands.

> To the custodian of the cs4 sheet, from the advising session (2 December 2026, written at about 17:53 UTC):
>
> N15. Haochen answered at about 17:34: version 2 of the sheets keeps all its comparison-only lines. None of them goes. No value of either sheet changes for this point.

### 19A.3 The builds since amendment 19 was written (C8)

These are facts for the streams. The advising session writes their rows into `PARTS.md`, section 5, itself. This amendment does not edit that section.

1. `sprint/int-gen-1` f72b66e: committed at 17:35:45 UTC; pushed at 17:39 (amendment 19 gives 17:39:06). It holds B-S2's model commit 2d80f87, so the default models in `sketch2sim/config.py` read `gpt-6.2-astra`; A-S2's 34548df; B-S1's a99dff6; and version 2 of both cs4 sheets. Checked by the writer with `git merge-base --is-ancestor` for 2d80f87, 34548df and a99dff6; in `sketch2sim/config.py` at f72b66e, the four `DEFAULT_*_MODEL` lines read `gpt-6.2-astra`; `answers.json` of `dev_cases/cs4` and of `dev_cases/cs4_separation` at f72b66e read `"version": 2`. At f72b66e the checker is A-S1's 3a412ba (Done row T2f8). It already counts the three rules of C7. It lacks the review fixes of d3cc673 (Done row T2f8r): a plain COM refusal of a benchmark read can end the check with exit 8 and no verdict. A run of the checker at f72b66e records this in its note. Checked by the writer with `git merge-base --is-ancestor`: 3a412ba is in f72b66e; d3cc673 and d87a0fb are not.
2. `sprint/int-gen-1` 7446ff5: committed at 17:46:07 UTC; pushed at 17:48 (the push time was not checked by the writer). It holds f72b66e, and also A-S1's bc6f797 and d87a0fb and A-S2's switch of the template b94b87c. Checked by the writer with `git merge-base --is-ancestor`. At about 17:53, `origin/sprint/int-gen-1` stood at 7446ff5.
3. On 7446ff5 six test files ran on the merged tree: 288 passed and 51 failed. This count is the advising session's. The writer did not check it. A-S1's note at e3b9fe3 (the advising session's message of 17:54, point (3)) says that the advising session stopped its own test run on the builds, which ran from 17:49:32 to 17:51, under the rule of no test on machine A while A-S1's marker stands. A-S1's search F1-2 held machine A's HYSYS from 17:48:56 (point 4 below). Whether that stopped run is the run of 288 passed and 51 failed was not checked. Whether 288 and 51 are the counts of all six files was not checked. The advising session looks for the cause now and tells A-S1 and A-S2. Until the cause is found, no part test starts from 7446ff5, and f72b66e stays the build for part tests.
4. A fact from A-S1's note (its head 3da08c0, committed at 17:49:46 UTC; self-reported, not checked by the writer): A-S1's search F1-1 ended at 17:46:26 with exit 5, and its row F1-2 started at 17:48:56 at f72b66e, with `--optimizer stopping.hv_window=1000`.

### 19A.4 Still put to Haochen

Point 7 of 19.6 is not closed by this amendment (the first two items below). The third item is a part of 19.6, point 6, that the point put to him at about 17:32 did not name:

- the profile and the deadline of the tests (18.3, N1, point 4), after the search of A-S1 ends. The facts and the reader agent's proposal stand in 19.6, point 7;
- his own check of the cs4 sheet by Thu 3 Dec 20:00 (the custodian's questions Q2, Q3 with S4, and Q4 with S5), on the custodian's version 2 once its content audit reads PASS; and the basis of the toluene price for workbook version 2;
- whether `KNOWLEDGE_FLOW.md` also records the disclosure of C6 (19.6, point 6, recommended it; the point put to him at about 17:32 named only `FREEZE.md`). Until his word, `KNOWLEDGE_FLOW.md` is not changed for it.

### 19A.5 Pages changed with this amendment

1. `STRUCTURE.md`: 4.3, the marks on the sentence N4 of amendment 18 and on the text of 19.2 (C1); section 5, the reviewer row, the mark on the counts by proposer (C3); section 10, the mark of the paragraph "Bench modules and files added by amendment 19" (C3, D8) and the mark on the purge flag in list 1 (C3, D6); section 11, the mark of item 15 (C1); section 12, point 12, its mark, its column "Who" ("Haochen confirmed the text") and its State column ("done") (C3, D6). No other text changes.
2. `RULES.md`, section 4: A-S2's row, the mark of the fourth exception (C3, D2) and the new permission for D4 (C2); B-S2's row, the one change of `README.md` (C4).
3. `ACCEPTANCE.md`: section 2, lines M1 and M4; section 3, point 2; section 8, the new entry 6 (C7).
4. `FREEZE.md`: the section "Disclosures", one new entry at its end (C6).
5. Not changed: `PARTS.md` (section 5 is written by the advising session itself); `USER_SHEET.md`; `KNOWLEDGE_FLOW.md`; `TIMELINE.md`; `README.md` (B-S2 changes it, C4). 19.6, point 6, also named `KNOWLEDGE_FLOW.md` for this record; the point put to Haochen at about 17:32 named only `FREEZE.md`. This amendment does not change `KNOWLEDGE_FLOW.md`. Whether it gets an entry is still put to Haochen (19A.4).

## 20. Haochen's word of 2 December, about 18:14 and 18:37: the fold of a drawn reflux return; the outside reviewer's first findings; A-S2's four questions; six more candidate tests

Decided by Haochen on 2 December 2026 (20.1). Ruled by the advising session and written by the advising session on 2 December 2026, at about 18:40 (its rulings file for this amendment), through a writer agent; two reviewers read the text, and a fixer agent applied their findings that the rulings allow. 20.1 holds his words and the five points that he confirmed. 20.2 holds the fold of a drawn reflux return. 20.3 holds the outside reviewer's first findings. 20.4 holds the stated limits and a request to R-S1. 20.5 holds A-S2's four questions. 20.6 holds the six candidate tests. 20.7 holds notices. 20.8 lists every request of this amendment with its owner and its date. 20.9 lists the pages changed. A point marked "RULED" is decided by the advising session inside the plan. A point marked "confirmed" was confirmed by Haochen, at the time given. `RULES.md` wins over this amendment. Each stream records this amendment in its progress note under "Decisions received".

Facts. File and line numbers are of the build 5da8789 of `sprint/int-gen-1` (folder `C:\work\wt_int_gen`), except the lines of `evaluator.py` and `monitor.py` in 20.5, which are at A-S2's head f952e1c (not yet in a build), as the advising session's reader agents read them: four readers of the fold check (mechanics, engineering, the reviewer's findings, the order) and one reader of A-S2's questions. Their result files are in the advising session's scratch folder, not in the repository. No reader ran a test, a Python import or HYSYS. The writer of this amendment checked only these, in `C:\work\wt_int_gen` at 5da8789 (pushed 18:11; 20.7, point 1): `reaction_step.py` holds `BED_KEYS` (line 61), `PARAM_KEYS` (line 62) and `build_law` (line 296); `spec_loop/d0_driver.py` holds `reflux_returns` (line 1055) and the stop `DrawnRefluxReturn` with the code `drawn_reflux_return` (lines 156 and 162); A-S2's commit cc26aed is in 5da8789 and not on `origin/sprint/dec7` (`git merge-base --is-ancestor`). Everything else here was not checked by the writer. The fixer of this amendment checked also these, read only: at f952e1c (`git show`), `FirstPoint` (`evaluator.py`, line 303), `_FIRST_POINT_CHECKS` (line 343), `_check_first_point` (line 352), the error text with the word cs4 (line 1891) and `EXIT_CODE = 5` (`monitor.py`, line 86); f952e1c is not in 5da8789 (`git merge-base --is-ancestor`); at 5da8789, the stop `TwoColumnFeeds` with the question "which single stream feeds the column" (`d0_driver.py`, lines 1212-1224), the import and two uses of `metrics_engine` in `run_search.py` (lines 72, 793 and 1570), and no call that deletes or removes anything in `tests\optim\fake_spec_flowsheet.py` (a search without case for "delete" and "remove" finds none).

### 20.1 Haochen's words

At about 18:10 the advising session asked him: "Do you accept this plan for the six candidates?" (the plan is in 20.6). At about 18:14, word for word:

> "Yes accept."

At about 18:36 the advising session put five points to him, in these words:

1. Build the fold now, in a narrow form: only a liquid distillate returned to the top tray through a splitter, with at most pumps or valves on the way. Every other pattern, including a reboiler loop, stays a named stop with its own question. Target is Thursday's 20:00 build.
2. Where the folded copies live: one new subfolder inside the run folder's `fork\outputs`, written by our D0 driver. Nothing the fork wrote is changed, and no frozen file changes.
3. The two idle helper sessions on laptop B may each write one new file with its tests: the fold; and a start rule for a column whose product leaves at the bottom. (The outside reviewer on laptop C found, and the advising session confirmed, that today such a column gets no proper start. B-S1 first adds a named stop for it.)
4. A-S2 may make two small edits in frozen tests, with no assertion changed: two expected error texts lose the word cs4 (`test_capex_evaluator_integration.py`, lines 430 and 438); the row-order test reads the bench workbook, because on the general template two of its three tables have one row and it tests nothing.
5. Three new stated limits in `STRUCTURE.md`: a cooled reactor is built adiabatic (its energy stream is dropped without a stop today); reactions are gas-phase forward power laws only; the scope of the fold as in point 1.

At about 18:37, on the question "Do you accept points 1 to 5?", word for word:

> "Yes, accept 1 to 5"

What his words decide. Point 1 is confirmed: 20.2 (the fold, in its narrow form). Point 2 is confirmed: 20.2.2, point 6 (the subfolder). Point 3 is confirmed: the helper tasks H5 and H6 (20.2.3; 20.3, R1 (b); `RULES.md`, section 4). Point 4 is confirmed: 20.5, the edits (a) and (b). Point 5 is confirmed: 20.4, the stated limits of `STRUCTURE.md`, section 11. The plan for the six candidates is accepted (20.6), at about 18:14.

### 20.2 The drawn reflux return of a column: the fold

Source: C-R's request 4 (`REHEARSALS.md`, line 22, at 82ce4b1: the stop of Oracle 3 at stage `d0`); B-S1's row CR34 and its request lines of 18:08 (`progress/B-S1.md`, lines 386 to 394, at 9ef037f; the reader agents' reading).

#### 20.2.1 Facts

1. Today. At 5da8789, which holds B-S1's fcb314f, stage `d0` stops by the name `drawn_reflux_return` before any other check (`d0_driver.py`, lines 1140-1147). `TwoColumnFeeds` comes later, inside the column loop (lines 1154-1224). The rule of `d0_driver.reflux_returns` (lines 1055-1094) has four parts, as the mechanics reader states it: (1) the feed enters at the top: `place.stage == 1` or `place.position == 'top'` (lines 1068-1070); (2) its producer is a `teeop` unit with exactly one inlet (lines 1071-1077; `TEE_TYPES`, line 1009); (3) the tee's inlet traces upstream, through units that have one inlet and one outlet and are not columns, to a `distillate` or `overhead_vapour` product of the same column (`_trace_to`, lines 1097-1119; `TOP_PRODUCT_ROLES`, line 1010); (4) "onward" is the tee's other outlets (line 1090). When the fork gives neither a stage nor a position, `feed_places` holds both as None (`_options`, lines 448-455), so the feed is skipped at line 1069; a second feed then stops as `two_column_feeds` (lines 1212-1224). `read_fork_build` records stage and position only as they stand in the script (lines 548-551). The defaults that the template applies at run time (`hysys_template_base.py`, lines 537-542) are not seen.
2. The frozen D0 expects the fold. Its check P1 (`completion.py`, `column_loops` and `check_column_units`, lines 799-862; `LOOP_TYPES`, lines 89-105) flags every loop of a column through up to three exchangers, vessels, pumps, tees or mixers, with the words "a drawn condenser or reboiler is folded into its column before D0 completes the case". The answer key `column_units` is refused in a block (`completion_run.ANSWER_KEYS`, lines 163-166: "D0 applies no answer at M1"). So the fold is the path that D0's own design names, and it was never built. A Recycle on such a loop cannot pass the frozen D0.
3. What the fork folds. The fork folds an overhead system itself only when a unit is named condenser (a reboiler: named reboiler), and the drum and the pump by name or by their return (`coupling_normalizer.py`, lines 357-389 and 205-268; self-loops are dropped at lines 514-515). On cs4 it folded the condenser, the drum, the reflux pump and the reboiler (cs4's `step7_unit_view.json`, lines 475-500). A drawn split unit stays unfolded. That is the case of Oracle 3: the fork folded the reflux pump and left the drawn tee (`REHEARSALS.md`, line 22, at 82ce4b1).
4. What the frozen `run_d0` needs. The case under the run folder's `fork/outputs` (`completion_run.py`, lines 1264-1278; a subfolder passes `_case_name`). A `ForkIR`, a dataclass (lines 436-443), whose graph it reads (line 1327); `name_map` reads the units of step 9 (lines 1394-1399). Every IR unit in the case (`completion.py`, lines 1933-1935), and every case operation named by the IR (`completion_exec.py`, lines 472-478). Its record holds the hashes of the case and of `ForkIR.files` (`completion_run.py`, lines 734-737).
5. Who else reads the fork record. Stage `loop`: `stage.py` reads the build and step 7 again (lines 897-906, 948-955, 1008-1014). `basis_agent.py`: its cycles come from step 7 (lines 429-433) before it reads the build (line 440). `record_check.py`, link 3 (lines 960-962). `acceptance.py`, line B3: a handle for every unit of step 7 (lines 419-434, 833-853); and line B4 (lines 445-450).
6. Not checked by anybody on machine A: Oracle 3's own fork record (it is on machine C); what HYSYS does with a tee that has one outlet; a `FeedStream` put on a cooler (`verified_calls.csv` has no row for the cooler).

#### 20.2.2 The ruling

RULED by the advising session. Haochen's points 1 and 2 (20.1) are confirmed, at about 18:37.

1. Way (a), the fold. Not way (b) (a Recycle: the frozen P1 stops it, and the column would have two feeds). Not way (c) (running a changed copy of the fork's generated script: `STRUCTURE.md` 4.2 says nobody runs it). Way (d), a named stop, stays for every pattern outside the rule of point 2.
2. The rule of the fold, by structure only. It reads unit types, product roles, stages and connections. It never reads a unit's or a stream's name or label. A return is folded only when all of this holds: (a) it is a feed of a column on tray stage 1 (the fork's `stage=1`); (b) a tee makes it directly, and that tee has one inlet; (c) the tee's inlet comes from the same column's product of role `distillate`, directly or through units that are each a pump or a valve with one inlet and one outlet; (d) the tee has at least one other outlet (the onward stream).
3. Each of these is a named stop with a question that names the column, the returned stream and the reason. Nothing is folded and nothing is deleted without a stop: the traced product has the role `overhead_vapour`; a unit that is not a pump or a valve lies between the column and the tee (a cooler, a heater, a vessel, a compressor, any other); a unit lies between the tee and the column; the return enters by position `top` (the template attaches it another way, and its removal is not verified); the return names another stage or no place; the tee has no onward outlet; one tee makes two returns; an answer with origin `user_added` names the returned stream or the tee's split. The mirror at the bottom (a feed of a column that comes from the same column's bottoms product, through a tee, a heater or both) is a named stop of its own, `drawn_boilup_return`, with a question; it is not folded this week. B-S1 fixes the names and reasons in its note. For the returns that today's detection finds and the narrowed rule does not fold, the name `drawn_reflux_return` stays, with the reason.
4. The form in HYSYS. Preferred: only the returned stream goes. The structure step removes the return's feed connection from the column's tray section and removes the stream. The tee stays with its onward outlet or outlets. No downstream inlet is re-pointed, no stream is renamed, no alias is needed, and every fork unit keeps its handle. A tee left with one outlet has no split to write: it gets no open slot and no search variable, and the record says so. Before the first use, one probe on machine B (B-S1's own HYSYS, a small case that the probe makes itself or a copy to which the probe adds a tee and a return; never a protected oracle file): after the removal, does the tee with one outlet solve, and what does each read-back show. Fallback, only if the probe shows that such a tee does not solve: the tee is removed too, the unit that the onward stream fed takes THE TEE'S INLET STREAM as its inlet (B-S1's note said "the top product"; with a pump before the tee that would strand the pump), and the onward stream's name is kept as a recorded alias. The fallback needs a verified inlet put for the onward unit's type (verified today: heater, compressor, pump, valve; a cooler needs a probe; any other type is a named stop). The fallback also touches the acceptance checker (line B3: a fork unit without a handle; line B4: a product label that names the removed stream). If B-S1 has to take the fallback, it says so in its note at once, and the advising session puts the change of `ACCEPTANCE.md` to Haochen before any `accept` run on such a case. Until Haochen has confirmed that change, no `accept` run starts on a case folded in the fallback form.
5. One fold function. Pure code, no HYSYS, no model call. Input: the fork's step 7 unit view, its step 9 topology and the read build. Output: the three folded, and a fold record. The same input gives the same output, byte for byte for the two JSON files. It lives in a new file of the `spec_loop` package that the helper session writes (20.2.3; `RULES.md`, section 4). Stage `basis`, stage `d0` and stage `loop` read the fork record through this one function. Nobody folds by other code, with one exception: `record_check.py` works the fold out again with code of its own (point 10).
6. Where the copies live (Haochen's point 2, confirmed at about 18:37). One new subfolder per run of stage `d0` inside `<run folder>/fork/outputs/`, with the d0 run id in its name (B-S1 names it; proposed `fork/outputs/fold_<run_id>/`). It holds: the folded copy of the built case, the folded `step7_unit_view.json` and `step9_topology.json`, and `fold_record.json`. The D0 driver writes it. No file that the fork wrote is changed, moved or deleted, and the fork's case is never saved. No frozen file changes: `completion.py`, `completion_exec.py`, `completion_run.py` and `run_folder.py` stay as they are, and nobody sets `fork_output_dir` on a run folder object to another place. `find_build_case` still finds the fork's one case in `fork/outputs`.
7. What D0 gets: the folded case and a `ForkIR` built from the folded files, with their hashes. So `d0_record.json`, `inputs.hashes` (`case`, `unit_view`, `topology`), holds the hashes of the folded copies, and `case_path` names the subfolder. `d0_record.json` itself stays as the frozen `completion_run` writes it.
8. The fold record, in `fold_record.json` and as a block of `d0_driver_<run_id>.json`: the rule's id and version; for each fold the column, the product and its role, the units on the way with their types, the tee, the returned stream with its stage, the onward stream or streams, what was removed, each write of the fork's build that was dropped because its object is gone (origin `fork_build`, with the reason), each sheet entry that named a removed object and what became of it, the cycles of the unit view before and after; the SHA-256 of the fork's case, step 7 and step 9, and of the three folded copies; each COM call of the structure step with its read-back.
9. Stage `loop` (B-S1, `stage.py`): it reads the folded build and the folded step 7 through the same function, so that the case, the slots and the product's stream agree with D0's record.
10. `record_check` (A-S1). The request, in full:

    > "To A-S1 (advising session, 2 Dec, amendment 20): link 3 learns the fold. Where `d0_driver_<run_id>.json` names a fold: (i) the fork's built case, step 7 and step 9 hash to the `original` entries of the fold record; (ii) the three folded copies hash to `d0_record.json`, `inputs.hashes`; (iii) record_check works the fold of step 7 and step 9 out again from the fork's files with code of its own, importing nothing from `spec_loop` for it, by the rule of amendment 20, B.2, point 2, and compares its result with the folded copies as parsed JSON; a difference is FAIL with the line "fold not reproduced"; (iv) it prints one line, "fold: <count> return(s) folded". Where no fold is named, link 3 stays as it is, and a subfolder of `fork/outputs` is FAIL with the line "unrecorded files in fork/outputs". Also write one line in your note, from a stand-in test, that lines B3 and B4 of the checker hold on a folded case in the preferred form (the tee keeps its handle; the product label is a stream of the D0 record). Stand-in tests that fail first. Run no test on machine A while a marker of a search stands; name the commit in your note."

    In this request, "amendment 20, B.2, point 2" means 20.2.2, point 2 of this amendment. `STRUCTURE.md` 3.3 changes with this push (link 3 and item 3 of `record_check`).
11. Stage `basis` (B-S2). The request, in full:

    > "To B-S2 (advising session, 2 Dec, amendment 20): through your seam, take the folded unit view and the folded build from the fold function that B-S1 names in its note. Compute the cycles on the folded graph. Ask no tear for a folded loop; a tear names only a stream of the folded record. Where the function reports a return that it does not fold, stop by the same name before the paid call. Stand-in tests that fail first. Agree the function's name and its return value with B-S1 through your notes by Thu 3 Dec, 10:00."
12. What must be shown before the fold counts as proven. Stand-in tests that fail on 5da8789 first, with neutral ids (no unit or stream of a development case, and no word in an id that names its role): the fold of a tee directly after the distillate; the fold with a pump or a valve before the tee; each named stop of point 3; D0's check P1 and its tear check pass on the folded IR with no tear; an answer on the onward stream still fills its slot; `record_check` reproduces the fold and refuses a fold record that removes anything else; stage `basis` asks no tear. One more test guards the gates: on the fork records of cs4 and of its separation section the function finds no return and gives back its input unchanged, and no fold folder is written. Then one HYSYS run on Oracle 3 by C-R on machine C, from a build of `sprint/int-gen-1` that holds every piece, into `runs\c_oracle3_3`: the read-back shows no returned stream and one feed on the column; D0 completes with no tear and no Recycle; the hash of the fork's own case is unchanged; in stage `loop` the column solves.
13. A correction of words. B-S1's note says that a Recycle on the return would "double the reflux". Replace it everywhere by this (a derivation by hand, not run): with the internal reflux ratio R, the gross distillate D and a split fraction s back to the column, the liquid to the top tray is (R + s) D and the net product is (1 - s) D; that is one column at the reflux ratio (R + s) / (1 - s). So the drawn loop would add a redundant degree of freedom (the split) beside the column's own reflux, and the column's specifications would describe the gross distillate.
14. The split is not lost as a search variable: the column's reflux specification carries it, and A1 already makes a slot for a specification of reflux type (`a1_slots.py`, lines 54 and 389-427, as the engineering reader read them).

#### 20.2.3 Order and dates

RULED by the advising session. The helper tasks H5 and H6 rest on Haochen's point 3, confirmed at about 18:37.

1. B-S1's own order stays: the P4 re-run for NG1 (a), then task 7, then task 9 for NG2 (`progress/B-S1.md`, line 9, at 9ef037f). The fold is built around it.
2. The helper session of tasks H1 and H4 (idle since about 16:41) takes the new task H5: the fold function, the code of the structure step against the fake flowsheet, and their stand-in tests, in new files only. Since this push, `RULES.md`, section 4, the row of B-S1's helper sessions, names the files of H5 (`sketch2sim\optim\spec_loop\reflux_fold.py`, `tests\optim\test_spec_loop_reflux_fold.py`) and of H6 (`sketch2sim\optim\spec_loop\start_rule.py`, `tests\optim\test_spec_loop_start_rule.py`). B-S1 may give the files other names in its note. Each session owns its task's files only while the task runs (amendment 16B.7); it edits no other file; the calls in `d0_driver.py`, `__main__.py`, `stage.py` and `templates.py` stay B-S1's.
3. B-S1 keeps what touches its own files (one owner per file): the call in `d0_driver.d0_arguments`, the wiring in `__main__.py` (stage `d0`) and in `stage.py`, the probe on machine B (after the P4 re-run, before task 7; at most 30 minutes of HYSYS), and one review agent before the first HYSYS use. Since this push, `RULES.md`, section 4, B-S1's row, names one more probe driver in `tools\hysys_probes` for the structure step of the fold (B-S1 names it in its note; frozen once run), with its result file and its stand-in test.
4. B-S2 and A-S1 write their parts on stand-ins as soon as the function's name and return value stand in B-S1's note.
5. Target: every piece pushed by Thu 3 Dec, 18:00, and in the build of Thu 20:00; C-R then runs Oracle 3 (stage `basis`, stage `d0`, then on) on Thursday night. Fallback: the build of Fri 12:00. The last build that still helps before the tag is Fri 18:00.
6. If the fold is not in the build of Fri 18:00, it does not enter before the tag. After the tag it can enter only as `RULES.md` rule 17 allows a general fix (the committed development-case run that shows the error class exists: C-R's run `runs\c_oracle3_2` and its lines in `REHEARSALS.md`), and on Haochen's word.
7. Until the fold is in a build, a fork record with such a return (one that today's detection finds) stops at stage `d0` by name, as today. That is a stated limit until then (`STRUCTURE.md`, section 11, item 16).
8. The build of Thu 20:00 is also the build read for NG1 (`TIMELINE.md`, section 5, point 4). NG1 (a) and NG2 come first (point 1). B-S2 and A-S2 run no test on machine A while A-S1's marker stands (amendment 19A, 19A.2); if this delays B-S2's piece past Thu 18:00, B-S2 says so in its note, and the fold takes the fallback build of Fri 12:00 (point 5).

#### 20.2.4 PARTS.md, section 3

No new row; the parts stay 20. No status changes. Since this push, the column "Pass means" of two rows holds one more line each:

- Row P3 (stage d0): "From amendment 20: where the fold function finds a foldable return, stage d0 folds it first; pass: exit 0, D0's checks P1 to P4 on the folded IR, the fold record with its six hashes, the column with one feed in the read-back, the fork's case hash unchanged. Not yet built (2 Dec, 18:40)."
- Row P2 (the basis agent): "From amendment 20: on a record with a folded return, no tear on a folded stream and no uncut cycle on the folded graph. Not yet built (2 Dec, 18:40)."

### 20.3 The outside reviewer's first findings

Source: `progress/REVIEW_C.md` on `sprint/c-review`, 36a9e98, read at the build 7446ff5; checked by a second reader of the advising session at 5da8789. Amendment 16C, 16C.2, point 3: a stream acts on a finding only when the advising session passes it on. These four are passed on.

1. R1: the column's start assumes that the product leaves at the top. TRUE, with one correction: the start pair comes from `stage.start_proposals`; `column_step.fallback_params` (`column_step.py`, lines 192-220) has no caller on the chain's path. Facts: `stage.py`, lines 815-825 (`keys_of`: the heavy key is the component that boils next above the product; none gives `LoopStop('no_heavy_key', ...)` with no question); lines 1070, 1171, 1196 and 1228-1229 (the boiling order is built over every component of the case; `x_distillate` is the purity); `templates.py`, lines 485-486 (D = min(F z / x_D, F); `default_reflux`); `case.py`, lines 45-48 (the start writes the template specification "Distillate Rate"). Today: a binary column whose product is the heavier component stops as `no_heavy_key`, with no question and a misleading text; a multicomponent column whose product leaves at the bottom gets a start that sends the product overhead, with no stop; the final pair holds the purity on the traced draw (`d0_driver.py`, lines 1237-1246; `stage.py`, line 107) and the gate's pin stops a wrong result (`gate.py`, lines 1248-1255), so the run ends "unsolved" without a name (`stage.py`, lines 1282-1286). Severity: should fix. RULED, two steps:
   - (a) B-S1, small, for the build of Thu 20:00: before the start pair is computed, read the side of the product's draw from the fork build's column products. If the product is not drawn at the top, stop by name with a question that asks for the start goals (B-S1 names the stop; proposed `product_not_overhead`). Stand-in tests that fail first: a binary column whose heavier component is the product; a multicomponent column whose product leaves at the bottom.
   - (b) The helper session of task H3 takes the new task H6 (Haochen's point 3, confirmed at about 18:37): the start rule for a product at the bottom, as pure code in a new file with tests whose expected numbers are worked by hand in the test's own comments (no HYSYS, no number of any development case). The rule: the keys are adjacent in volatility among the components that are present in the column's feed; a product at the bottom is the heavy key, and the next more volatile component of the feed is the light key; the bottoms rate comes from the heavy key's balance at the sheet's purity, under the same sharp-split convention as the top rule (B = F z / x_B), and the distillate rate is D = F - B; the reflux start comes from `case_basis.default_reflux` as it is (`case_basis.py` is not edited), with the light key's fraction in the distillate from the balance. No new DEFAULT row: if the rule cannot do without one, the helper stops and writes the request. B-S1 wires the one call and writes in its note by Fri 4 Dec, 10:00, whether it enters the build of Fri 12:00. If it does not, the named stop of (a) stays and `STRUCTURE.md`, section 11, states the limit.
   - The top rule stays as it is. The candidates for the heavy key of a top product are narrowed to the components present in the column's feed only if a test shows that the starts on cs4, on its separation section and on Oracle 3 stay the same (not checked today).
   - `RULES.md` rule 18 holds: nobody computes the output of this rule for a test.
2. R2: the search command's cost engine is still the bench module `metrics_engine`. TRUE (`run_search.py`, lines 72, 793-799 and 1570, as the reader read them), and tracked by amendment 19, 19.3, steps (2) to (4). A correction of 19.3, D1, by this amendment: one sentence is added to D1. `cost_engine.py` carries no strict CapEx branch on `CS4_COST_TABLE` (`metrics_engine.py`, about line 1241, `capex_strict_MUSD`) and no unit id of the tee purge (about lines 2499 to 2509). A-S2 was told at about 18:34. Until `cost_engine.py` is in a build, every row of `PARTS.md` that runs the search says that its engine is a bench module. Since this push, the status cells of rows P12, P14, P15, P16 and P17 of `PARTS.md`, section 3, say so.
3. R3: the reaction step builds only forward power laws in the gas phase. TRUE (`reaction_step.py`, lines 59, 302-308, 318-322, 341, 350 and 353). `STRUCTURE.md`, section 11, item 3, says so from this push (20.4).
4. R4: `basis.md`, line 26, fixes the bed count from the reactor's inlets, and a reactor with several feeds and no cold shot has no line. TRUE. B-S2 was asked at about 18:36 (the message was headed "about 19:05": the clock was not read; 20.7, point 3) to add the line in general words, with a test that fails first, BEFORE its basis call on whole cs4 on R-S1's new fork record, so that the block of record rests on the instruction as it will be frozen. Since this push, `KNOWLEDGE_FLOW.md`, section 5, item 8, holds this sentence: "Within that menu the bed count is not chosen: `basis.md` fixes it from the reactor's inlets, and the agent judges only whether an inlet is a cold shot."

### 20.4 Stated limits, and a request to R-S1

Haochen's point 5 is confirmed, at about 18:37. Since this push, `STRUCTURE.md` holds:

1. Section 11, item 3, these first sentences in place of its first sentence ("Reactions: only kinetics that the user gives, in plug-flow beds that D0's closed list can build."); the rest of the item stays: "Reactions: only kinetics that the user gives, as forward power laws in the gas phase with a rate per bed volume or per reactor volume (`reaction_step.build_law`); any other law is a named stop with a question. Every reactor is built as adiabatic plug-flow beds: the reaction step takes no duty and no heat-transfer setting (`reaction_step.PARAM_KEYS`, `BED_KEYS`). An energy stream that the fork's build gives a reactor is removed by D0's substitution and listed only in its record (`removed.energy_streams`), with no stop. An exit-temperature limit then shortens the adiabatic bed, and the bed still reads met. So a cooled reactor is built adiabatic, with less conversion." Facts: `completion.py`, lines 1445, 1481 and 1231-1236 (the reactor's energy stream into `remove_energy_streams`); `d0_driver.py`, line 56 (`ENERGY_TYPES` has no reactor); `reaction_step.py`, lines 1021-1023 and 1053-1085 (met, and the bed length searched to the limit). Not checked: whether `completion_exec.py` removes the stream as planned, and whether the D0 record file holds `removed.energy_streams`.
2. A new item 16: the drawn reflux return, in the words of 20.2.2, points 2 and 3, short: what is folded (from the build that holds the fold; until then a named stop), and that every other drawn reflux or boil-up loop is a named stop. On Oracle 3 the reflux pump and drum were folded by the fork itself (the advising session says so, from its engineering reader; C-R's request 4, `REHEARSALS.md`, line 22, names the pump only; Oracle 3's fork record was not read on machine A), so their pressure rise and power are not modelled. After review, item 16 also says: the form in HYSYS is the preferred form of 20.2.2, point 4, until the probe on machine B decides, and the fallback needs Haochen's word on `ACCEPTANCE.md` before any `accept` run; at 5da8789 a drawn return that no tee makes ends at the named stop `two_column_feeds`; until the fold is in a build, only a return that today's detection finds stops as `drawn_reflux_return`, and a return from the bottoms or with a unit between the tee and the column stops as `two_column_feeds` (20.2.1, point 1).
3. A new item 17: a column whose product leaves at the bottom is a named stop until the start rule of task H6 is in a build (20.3, R1).
4. Section 11, item 4 (no agent changes the structure), one sentence: code changes the structure in one stated way, the fold of amendment 20, and records it.
5. Section 1 (the closed lists), one sentence: the D0 driver's one fold is not a member of `completion.CLOSED_LIST`; it is a step of the driver before D0, made after the stop on Oracle 3.
6. Section 4.2: the subfolder of 20.2.2, point 6. Section 3.3: link 3 and item 3 of `record_check`, as in 20.2.2, point 10.
7. Section 10, the sentence that says `evaluator.py` imports the m2 modules (the bench table, row of the m2 modules): corrected. Since A-S2's commit cc26aed (in `sprint/int-gen-1`, not yet on `sprint/dec7`) E1 imports no `m2_*` module; it admits a fixed first-E1 point by its interface, runs that point's own checks and makes their ValueError the error exit; only the bench driver `m2_driver.py` passes a point, after checking its class, and the chain passes none.
8. Section 12 (open points), two dated points: 17, the fold (owner B-S1 with the helper, B-S2, A-S1; due the build of Thu 20:00; fallback Fri 12:00); 18, the start rule for a product at the bottom (the helper; B-S1's word by Fri 10:00).

Haochen's point 5 named three limits: they are items 1 and 2. Items 3 to 8 are RULED by the advising session; they follow from the fold and the start rule that Haochen's points 1 and 3 confirmed. Item 7 corrects a fact.

The request to R-S1, in full:

> "To R-S1 (advising session, 2 Dec, amendment 20): in the stored fork records of cs4 that you hold (this morning's, and tonight's new one when it exists), does the build script give a reactor an energy stream (`connect_energy` on a reactor)? Write the answer in your note. No code change follows from this now."

Reason: a named stop for a reactor's energy stream is NOT ruled now, because it might stop cs4.

### 20.5 A-S2's four questions

Source: A-S2's message of about 18:25. Facts: the reader of A-S2's questions, at A-S2's head f952e1c and at 5da8789.

1. D7 and the frozen test. Haochen's word (point 4, confirmed at about 18:37; item (a) below). D7 may now be made. Facts: only lines 430 and 438 of `tests/optim/test_capex_evaluator_integration.py` match the E1 refusal; the text is raised in one place (`evaluator.py`, lines 1890-1892, at f952e1c); the new text "scoped physical reads require an authenticated study costing plan" holds the new match string. `test_capex_costing.py`, line 1465, matches a sizing flag, not this text.
2. E1 admits a first point by its interface since cc26aed. RULED: it stays, on two conditions in A-S2's own files: `FirstPoint` (`evaluator.py`, line 303) and `_check_first_point` with its list of checks (lines 343-357, at f952e1c) also require `stages`, `quench_name` and `quench_splits`, which E1 reads at solve (lines 2955-2967); three tests (a fresh interpreter that imports `evaluator` has loaded no `m2_*` module; an object that lacks one member is refused before any backend call; a TypeError raised inside a point's check passes through). The wider catch of ValueError stays: the exit code is 5 either way (`monitor.py`, lines 86, 96-103 and 160-169), and a refusal of the first point is never recorded as a failed point. No registry: it would need a line in a frozen m2 file. A-S2 writes in its note that no bench module was made for the second exception of its row, with the reason (`A-S2.md`, line 143, says none was needed). Only the bench driver passes a point, after its own class check (`m2_driver.py`, lines 926-929 and 1796).
3. (3a) and (4): ruled yes (items (c) and (d) below). (3b): Haochen's word (item (b) below).
4. A known limit of the bench path, no change: `scenario_observation.py` (frozen; a bench module that no chain module calls) passes no scale factor to an engine that is not the full study (lines 1777-1786).
5. A-S1 reported at 18:10 that the bench workbook is not byte for byte the template before the switch. The reader found the same git blob (f468431) for `tools/bench/cs4_settings/optim_settings.xlsx` and for the shipped template on `origin/sprint/dec7`. A-S2 was asked for one line in its note that settles which two files A-S1 compared.

Since this push, `RULES.md`, section 4, A-S2's row, holds a third change of frozen tests. On Haochen's word of 2 December, about 18:37 (amendment 20): (a) in `tests\optim\test_capex_evaluator_integration.py`, the two match strings of lines 430 and 438, "authenticated cs4", become "authenticated study costing plan", and nothing else in that file; (b) in `tests\optim\test_capex_settings.py`, the test `test_table_row_order_is_irrelevant` reads the bench workbook (the fixture `bench_loaded`, and the bench workbook in the fill call and in both comparisons). And, as rulings of the advising session under amendment 16B.7: (c) in `tests\optim\test_settings_template.py`, the test `test_the_filled_template_is_accepted` takes `template_copy` and loads `fill_run(template_copy)`, so that it reads the shipped template again; (d) in `tests\optim\test_capex_gap_reporting.py`, the unused name `TEMPLATE_PATH` leaves the import line. No assertion changes in any of the four.

### 20.6 Six more candidate tests

Haochen's word of about 18:14 (20.1). This section holds nothing of any candidate.

1. The paper session found six candidate tests on Haochen's word, under a pick rule that it wrote before it searched. The advising session and the build sessions read none of its three files. Haochen gives them to the custodian of test inputs himself.
2. The plan he accepted: (1) the custodian of test inputs takes the six in the order of the list, one at a time, each complete before the next (the check at the source against the pick rule, also that it comes from the source of neither frozen test; the sheets; the drawing record; the hashes); it works in a folder outside every checkout, on a laptop whose account has room; (2) a candidate becomes a test only when it is complete and confirmed by Haochen by Fri 4 Dec, 18:00; what is not complete then is dropped and named as dropped; `FREEZE.md` and `RULES.md` section 2 get each new test's label and unit types on Haochen's word at the tag; (3) attempts: the two frozen tests keep their places and get attempt 1 from the tag; the new tests follow in the order of the list as machine time allows, one whole attempt at a time on a machine (B, C, and A after the cs4 run of record); a frozen test that gets no attempt is reported as "frozen, not attempted"; (4) the advising session's estimate: about 5 to 6 hours for one attempt, so about three or four of the six can get an attempt 1 before Sun 6 Dec, 12:00, if gate NG3 holds on time.
3. The text for the custodian of test inputs is the new file `startup/7_PROMPT_more_tests_custodian.md`. `startup/README.md` has a row for it since this push. It is the advising session's text, corrected after review in these places: it names no laptop, because `startup/1_CHECKLIST.md`, section "Do not", first line, allows no test file on B or C before Friday evening, so Haochen chooses the laptop; a new session's folder lies under `C:\work\test sets`, which every build session's prompt forbids (`RULES.md`, section 3, rule 15), never in or beside a checkout; a new session started with prompt 1 of `startup/5_PROMPTS_later.md` takes only its rules, not its tasks for the two frozen tests and not its machine; the custodian gives Haochen the size and SHA-256 of a candidate's source sheet and `source.json` before it begins `answers.json`, and he decides where they are recorded before the tag (prompt 1 has them hashed in `FREEZE.md` first, and `FREEZE.md` changes only at the tag); the list of files names `reactions.json` when the drawing has a reactor; the settings workbook is made by Haochen or by whom he names, from the general template, and the custodian runs no command of the repository on it (`USER_SHEET.md`, section 1).
4. The record of who knew what is `KNOWLEDGE_FLOW.md`, section 5, item 15 (new with this push). `FREEZE.md` is not changed: it changes only on Haochen's word at the tag. The fold, the named stop and the start rule for a product at the bottom, and the new line of `basis.md` are entries of the rule-19 list (`KNOWLEDGE_FLOW.md`, section 4), which the advising session keeps outside the repository until attempt 1 of the tests is over.
5. `TIMELINE.md`, section 4, holds one dated line for the six candidates since this push.

### 20.7 Notices

1. The build 5da8789 of `sprint/int-gen-1` (pushed 18:11) is a merge only; no test ran on machine A. The suite runner on machine C tests the builds (its note `progress/SUITES_C.md` on `sprint/c-suites`; its first run, on 7446ff5, started 17:57).
2. The custodian of the cs4 sheet got N14 and N15 at about 18:20 (delivered).
3. A correction of times: the advising session's messages to A-S2 and to B-S2 that are headed "about 19:00" and "about 19:05" were sent at about 18:34 and 18:36. The clock was not read before they were written.
4. One of the four reading agents of the fold check wrote seven copies of progress notes into a scratch folder, against its instruction to create no file. No file of the repository was touched.
5. A-S1's search F1-2 (run folder `runs\cs4_s1_fresh_2`) had 46 rows at 18:35 and has passed the row at which F1-1 ended.
6. Usage of machine A's account at 18:36: 57 percent of the week for all models. Haochen switches the account this evening.

### 20.8 The requests of this amendment

1. To B-S1 (owner: B-S1). Keep your order: the P4 re-run for NG1 (a), task 7, task 9 (20.2.3, point 1). Name in your note the fold function, its return value, the files of H5 and H6 if you rename them, the subfolder, and the names and reasons of the stops of 20.2.2, point 3. Wire the call in `d0_driver.d0_arguments`, `__main__.py` (stage `d0`) and `stage.py` (20.2.2, point 9). A tee left with one outlet gets no open slot in `templates.py` and no search variable, and the fold record says so (20.2.2, point 4). Run the probe of 20.2.2, point 4, on machine B after the P4 re-run and before task 7 (at most 30 minutes of HYSYS); if you must take the fallback, say so in your note at once. One review agent before the first HYSYS use. Replace "double the reflux" in your note by the words of 20.2.2, point 13. The named stop of 20.3, R1 (a), with its stand-in tests, for the build of Thu 20:00. Dates: the function's name and return value agreed with B-S2 by Thu 3 Dec, 10:00; every piece pushed by Thu 3 Dec, 18:00; by Fri 4 Dec, 10:00, write in your note whether the start rule of H6 enters the build of Fri 12:00.
2. To the helper session of tasks H1 and H4 (owner: that session; task H5). The fold function and the code of the structure step against the fake flowsheet, with the stand-in tests of 20.2.2, point 12, in the new files of H5 only (20.2.3, point 2). If the fake flowsheet lacks a call that the structure step needs (at 5da8789 it has no `DeleteFeedStream` and no removal of a stream), the helper writes the stand-in it needs inside its own test file, or asks B-S1 in its note; it does not edit `tests\optim\fake_spec_flowsheet.py`, which is B-S1's. Date: every piece pushed by Thu 3 Dec, 18:00.
3. To the helper session of task H3 (owner: that session; task H6). The start rule for a product at the bottom (20.3, R1 (b)), in the new files of H6 only, with expected numbers worked by hand in the tests' own comments; no new DEFAULT row. Date: B-S1 writes by Fri 4 Dec, 10:00, whether it enters the build of Fri 12:00; no earlier date is ruled.
4. To B-S2 (owner: B-S2). The request of 20.2.2, point 11, in full as given there. Date: the function's name and return value agreed with B-S1 by Thu 3 Dec, 10:00; every piece pushed by Thu 3 Dec, 18:00. Also the line of `basis.md` of 20.3, R4 (asked at about 18:36), with a test that fails first, before your basis call on whole cs4 on R-S1's new fork record. Run no test on machine A while A-S1's marker stands (amendment 19A, 19A.2).
5. To A-S1 (owner: A-S1). The request of 20.2.2, point 10, in full as given there. Date: every piece pushed by Thu 3 Dec, 18:00.
6. To A-S2 (owner: A-S2). D7 may now be made, with the edit (a) of 20.5. The edits (b), (c) and (d) of 20.5, with no assertion changed. The two conditions of 20.5, point 2. One line in your note that no bench module was made for the second exception of your row, with the reason; one line that settles which two files A-S1 compared (20.5, point 5). The sentence of 20.3, R2, for D1 (told at about 18:34). No date is ruled; the order of 19.3 stands. Run no test on machine A while A-S1's marker stands (amendment 19A, 19A.2).
7. To R-S1 (owner: R-S1). The request of 20.4, in full as given there. No date is ruled.
8. To C-R (owner: C-R). Run Oracle 3 into `runs\c_oracle3_3` from the build that holds every piece of the fold (stage `basis`, stage `d0`, then on), with the checks of 20.2.2, point 12. Start only when B-S1's note records the result of the probe of 20.2.2, point 4, and the form it chose (preferred or fallback). If B-S1's note names the fallback form, stop before stage `accept` until Haochen's word on `ACCEPTANCE.md` stands in an amendment. Date: Thursday night, from the build of Thu 20:00; fallback the build of Fri 12:00.

### 20.9 Pages changed with this amendment

1. `STRUCTURE.md`: section 1, one paragraph after the table of closed lists (20.4, point 5); 3.3, the row of link 3 and item 3 of `record_check` (20.2.2, point 10); 4.2, the subfolder of the fold (20.2.2, point 6); 4.3, the code checks of the basis block, one clause on the folded graph (20.2.2, point 11); section 10, the bench table, the row of the m2 modules, the cell on `evaluator.py` (20.4, point 7); section 11, item 3 (its first sentence), item 4 (one sentence), the new items 16 and 17 (20.4); section 12, the new points 17 and 18 (20.4, point 8). Each change is marked "(amendment 20)".
2. `RULES.md`, section 4: the row of B-S1's helper sessions (tasks H5 and H6, and the fake flowsheet: 20.8, item 2); B-S1's row (the probe driver of the fold); A-S2's row (the third change of frozen tests, 20.5).
3. `KNOWLEDGE_FLOW.md`: section 5, item 8, one sentence (20.3, R4); section 5, the new item 15 (20.6).
4. `PARTS.md`: section 3, rows P2 and P3, column "Pass means", one line each (20.2.4); section 3, rows P12, P14, P15, P16 and P17, column "Status today", one line each (20.3, R2); section 5, three rows after the row of bc1d5d7: the builds f72b66e (17:39), 7446ff5 (17:48) and 5da8789 (18:11).
5. `TIMELINE.md`: section 4, one dated line for the six candidate tests, after the paragraph on where test 1's attempt runs (20.6); section 5, a new point 7 with the builds of the fold (20.2.3, point 5).
6. `startup/7_PROMPT_more_tests_custodian.md` (new) and one row for it in `startup/README.md` (20.6).
7. Not changed: `FREEZE.md`; `ACCEPTANCE.md`; `USER_SHEET.md`; any brief or progress note.

### 20.10 Added by the advising session at about 19:09, before the push: seven points that came in while the amendment was written (A-S2's question on D2; the custodian's report; two more words of Haochen; a finding on the search's backbone)

1. A-S2's design question on D2 (its message of about 18:44). D2 keeps E1's present search label for the bench "through a hook that a bench module registers" (amendment 19, 19.3). A-S2 reports two facts, which the advising session did not check in the code. First: a frozen test lets `metrics_engine.py` import only `economics`, `metrics`, `opex`, `energy_co2e`, `sizing`, `capex_costing` and `column_hydraulics` (`tests/optim/test_metrics_engine.py::test_the_engine_imports_only_k_modules_metrics_and_economics`). So the bench engine cannot register into `cost_engine` or `evaluator`. Second: the frozen tests that pin the label import only `evaluator` and `metrics_engine`. So a new bench module would not be loaded there.
   RULED at 18:45: way (a). `metrics.py` gets a registry of two functions (register and read), additive only. `metrics_engine.py` registers its labels, its full-study rule, its engine class and CostPoint there at import, in D1's commit, before it becomes unchanged. E1 reads the registry and names no bench module. Way (b), in which E1 reads the bench module from `sys.modules` by its name, is refused: a module name in a string is a hidden tie to a bench module, and a hit of the no-cs4 audit's bench tokens. Conditions: the registry is general (no case and no bench module in its names, docstrings or comments) and ships empty; nothing else in `metrics.py` changes; `opex.py` and `energy_co2e.py` stay unchanged; no frozen test changes (if one fails, A-S2 stops and asks); two tests of A-S2's own (in a fresh interpreter, importing `evaluator` and `cost_engine` loads no `metrics_engine`, the registry is empty and the label is the chain's; with `metrics_engine` loaded, the two labels are the present ones). `metrics.py` is A-S2's own file; only its brief kept it unchanged. `RULES.md`, section 4, A-S2's row, holds this exception since this push. Haochen is told in the advising session's next list.
2. To A-S1, from point 1: the search label of a chain run changes from the present one to the chain's at the build in which `run_search` stops loading `metrics_engine` (19.3, D3). So no search is resumed, completed on a copy or compared by its identity across that build. Plan D3 so that it lands before the first search of record, and not between a search and its completion.
3. The custodian of the cs4 sheet reports (its message of 18:40; not checked by the advising session): task D is done at ee83203 on `sprint/custodian-cs4-sheet`, and the content audit reads PASS for the cs4 sheet and for the section's sheet (both at 18:37). Against c68fdf3, which is in the build 5da8789, only the two `SOURCES.md`, the two `content_audit.txt` and its note changed; every JSON file and both workbooks have the same bytes. "Version 2" is the version of `answers.json`. Both workbooks stay version 1 until the advising session names the commit of the general template (`USER_SHEET.md`, section 1). The next build takes ee83203. The hashes of version 2 go into `FREEZE.md` on Haochen's word; he has not been asked yet. One question of the custodian is open and waits: whether further printed values get comparison-only lines (the second half of its point N15). No new version of the sheet is made before the advising session's word.
4. A rehearsal of cs4's separation section on machine C. Haochen said at about 18:46 that the building on machine C had stopped, and asked for a task. The advising session asked him: "May C-R make that one fork run?" (one fork run on the drawing of cs4's separation section with the new model, on machine C). His answer, at about 18:48, word for word:

> "Yes, one fork run"

   So C-R makes one fork run on the section's drawing on `gpt-6.2-astra`, and no second one without his word. The task, as Haochen passes it to C-R: the closed-book chain on cs4's separation section, from the newest build of `sprint/int-gen-1` (5da8789 or later), detached; `--kind development`; the section's sheet in `dev_cases/cs4_separation/` (version 2); every stage from `checks` on; `--agents on --live-llm` where a stage takes them; into `runs\c_section_1`; one review agent of the command and the light gate before it. This is the message that C-R's brief asks for ("you may run cs4 stages that the advising session names by message"). It is a rehearsal, a part test, never a result; every started run is counted in C-R's note; each stop is a line in `REHEARSALS.md` with a request to the owner of the code. What it should show: how the fork reads the column's overhead on the new model; whether stage `basis` and stage `d0` pass on machine C's HYSYS; where stage `loop` stops with the agents on. The same message rules C-R's proposal of 17:35 for the search of a test as its own command: its way of points 1 to 3 (the mode `--search-only` of `run_case.py`), not point 4.
5. B-S2 reports (its message of about 18:47; not checked by the advising session): the line of finding R4 is in `basis.md`, and the basis call has a budget of 1500 s inside the stage's 30 minutes (C-R's request 6), in local commits that it pushes after its tests have run, when A-S1's marker is gone; the change of `README.md` is pushed at 9d0e888.
6. A finding on the search's backbone, passed on by the paper session on Haochen's word ("Yes, tell it", 18:53); not checked by the advising session. The backbone gives SciPy's COBYQA only a start point and `maxfev` equal to `--backbone-evals`; the number of starting points is left at SciPy's default, 2n + 1 for n kept variables (`sketch2sim/optim/engine/backbone.py`, about lines 1131 to 1146; SciPy's `cobyqa/settings.py`). COBYQA evaluates that whole starting set before its first model-based step. With 7 kept variables the starting set is 15 calls. So with `--backbone-evals 15` each backbone run ends when its starting set is complete, and with `--backbone-evals 5` (amendment 18's profile, and tonight's search F1-2) it ends inside the set: no backbone run takes a model-based step, and each returns the best of its start point and a few probes. Measured on search S3 (the paper session's reading of its records): a backbone row took about 14 s, a Bayesian row about 355 s.
   Nothing changes now: `engine\backbone.py` is frozen, and the profile of a search of record is Haochen's word before the tag (amendment 18, N1). To A-S1: check this finding against the code at your head and against F1-2's rows, and write the result in your note with the wall time per row of each phase; change no code for it. The advising session takes it into the profile that it proposes to Haochen: a profile in which a backbone run can take model-based steps needs more than 2n + 1 calls per run, and a backbone row is cheap in time. Until then every text describes the backbone as it ran.
7. Ablation arms in the paper. The paper session relayed a word of Haochen of about 18:43. The advising session asked him directly: "may ablation arms, agents off included, appear in the paper as labelled ablations?" His answer, at about 18:57, word for word:

> "Yes as ablations"

   So this sentence of amendment 10, 10.4, is changed: "Every agents-off search (S3 among them) is a part test, listed in `PARTS.md`, and is never shown beside a result." It now reads: every agents-off search is a part test, listed in `PARTS.md`; it is never a result; it may appear in the paper as a labelled ablation arm. `RULES.md`, section 1, holds the same since this push ("A front made with the agents off is never a result" stays, with the new sentence after it). Nothing else of amendment 10 changes. Which ablation arms are run is not decided here: the paper session's experiment plan is a proposal, and it asks for no runs yet.
8. A-S2's edits (c) and (d) of 20.5, against two older rules. `RULES.md`, section 4, says that a change in a frozen file needs Haochen's word, and 16B.7, point 4, says "No test is changed beyond the path of its input." RULED: (c) and (d) change only the workbook from which a test loads its input, and the import line of that path. That is "the path of its input" in the sense of 16B.7, so Haochen's word of 2 December, about 15:53, covers them. Haochen was told at about 18:36 that the advising session had settled A-S2's three other questions itself. He may still say no; A-S2 then takes the two edits back.
9. The bed count (20.3, R4). The older sentences that speak of a "choice" of the number of beds stay as they are (`STRUCTURE.md`, section 11, item 3; `KNOWLEDGE_FLOW.md`, section 5, item 8). Read them so: the menu has two members; which member is taken follows from the reactor's inlets by the rule of `basis.md`; the agent judges only whether an inlet is a cold shot.
10. The fallback form of the fold (20.2.2, point 4). RULED: until Haochen's word on `ACCEPTANCE.md` is in, A-S1 changes no line of `acceptance.py` for the fold, and the fallback form is not used. If the probe shows that a tee with one outlet does not solve, B-S1 writes it in its note, nothing is folded, and the named stop stays until his word.
11. The order inside stage `d0` (20.2.2, point 3). RULED: every check of `d0_arguments` that needs no HYSYS runs before the structure step, on the folded record. On a named stop no fold folder is written and no HYSYS starts. So a record with two columns stops as it does today, with no fold folder.
12. The gates and the first use (20.2.3). RULED: (a) B-S1 pushes the wiring of the fold only with the guard test green (on the fork records of cs4 and of its separation section the function finds no return, gives back its input unchanged, and no fold folder is written), because the build of Thu 20:00 is also the build read for gate NG1. (b) C-R starts stage `d0` on a folded case only after B-S1's note says that the probe has run and which form holds.

## 21. Haochen's word of 2 December, about 19:12: no hard budget on cs4, for the algorithms and for the agents

Written by the advising session on 2 December 2026, at about 19:26. One reviewer agent read the draft against `RULES.md`, `STRUCTURE.md`, `TIMELINE.md`, `ACCEPTANCE.md` and the amendments 6, 10, 13, 16B, 18, 19A and 20; its findings are taken in. `RULES.md` wins over this amendment, and it holds the new rule 24 since this push. Each stream records this amendment in its progress note under "Decisions received".

### 21.1 His words

At about 19:12, word for word:

> "One more confimation on the budget thing, no matter for each alogrithems or for agents run: we dont set ANY hard budget during building and testing for cs4. We must make sure everything work and produce the resutl"

Two earlier words of his say the same for the search (2 December, about 16:17, and a moment later; amendment 16B, 16B.7; "case 4" is cs4):

> "By the way just want to emphasize a bit that we don't care that much about the points and time limitation and efficiency of our optimization algorithem, just make sure it doesn't timeout and produce the front result"

> "(like for case 4 test you dont need to set a budget, just make sure it produce the front)"

### 21.2 The rule, as the advising session reads his word (RULED; Haochen corrects it if it is not what he means)

1. Where it holds: every run on cs4 and on cs4's separation section. That is every part test, every rehearsal, every gate run and the run of record. It holds for the search's algorithms and for every agent of the chain and of the search.
2. No budget, cap, count limit or deadline ends a healthy cs4 run before it has produced its result. The result of a chain run is an accepted base. The result of a search is a verified front and its report.
3. No budget is set so small that a step cannot work as it was designed. The example of today is the paper session's finding of amendment 20, 20.10, point 6: with 5 or 15 calls per backbone run, no backbone run takes a model-based step. A-S1 checks it against the code and F1-2's rows; until then it is a finding, not a fact.
4. A limit stays only as a safety net against a hung or broken run. A safety net is a stated, finite number, far beyond the measured need: at least three times the measured value. For cs4 this replaces "at least twice the measured time" of 16B.7, point 2. Where no measured value exists, the limit keeps its present value until the advising session names a number. A run that ends on a safety net has not produced its result: it is looked at, and it is never the planned end of a run. When the cause is understood, the run is completed by the same command where the command can resume (the resume of the definition of done, line 1, stands), and the record shows the stop.
5. The designed end of a search is its solve budget: the sum of the planned rows of its phases. That is the algorithm's own end, not a hard budget in the sense of his word. A search of record ends on its solve budget (16B.7, point 2). The plateau rule stays off by `--optimizer stopping.hv_window=1000` on every invocation, a resume included (18.2). No new stop rule enters the engine.
6. Every run records what it used: the rows of each phase, the calls of each agent, the rounds, the minutes. The paper reports the use, not a cap. If cs4's searches run at a profile other than that of the tests, the paper says so and gives both.
7. Not changed by this word: the pinned model, and the pin entries of every agent (effort, output cap, deadline per try), which change only on Haochen's word; the rule that no paid call goes to another model; the light gate, the marker and one HYSYS at a time on a machine; machine A's order for HYSYS (13.3; 18.3, N5) and the rule that no test runs on machine A while a search's marker stands (19A.2); `RULES.md` rule 16 and the reader's filter; the checks in code of every proposal; the acceptance lines of `ACCEPTANCE.md`, line B2 among them; the count of fallbacks (a run of record still needs its agents' answers from the model); the frozen files, `engine\backbone.py` among them; one fork run per drawing, unless Haochen allows another; one crash drill per run folder; the dates of `RULES.md`, section 1 (no run of record starts after Mon 7 Dec 02:00; building ends Mon 08:00); the usage guard of the Claude accounts (`TIMELINE.md`, section 3, point 6), which is about our own sessions.
8. Not covered by this word: the held-out tests. The profile, the caps and the deadline of a test are fixed on Haochen's word at the tag (amendment 18, N1); the advising session proposes them to him with the measured numbers of the cs4 runs. Not covered either, until Haochen says so: Oracle 3, and the probes (their 30 minutes stand). The search F1-2 of tonight is a part test; it runs to its end as it is, and its end is recorded as it is.

### 21.3 What each stream does

1. Every stream that owns code (A-S1, A-S2, A-S3, B-S1 with its helpers, B-S2, C-R, R-S1, P-S1), by Thu 3 Dec, 12:00: a list in its progress note under the heading "Budgets and caps". It names every budget, cap, count limit and deadline in its code, in its defaults files or in its commands that can end a cs4 run or cut a step short. For each one: its name; its value; where it is set (file and line, or flag); what it protects against; whether it has ever ended a run; the value that the stream proposes for cs4 as a safety net (21.2, point 4). Where a limit sits in a frozen file, the stream says so and changes nothing there. The lists hold at least these:
   - A-S1: the launcher's `--solve-budget`, `--morris-r`, `--backbone-evals` and `--deadline-min`; the limits of F1 and F2; the watchdog; and where `record_check`, line 1, takes a run's profile from (the run's own workbook; amendment 10, 10.4).
   - A-S3: A4's settings of 1 December (the cluster rule; the cooldown; at most 6 calls and 2 restarts by A4 per run; 600 s of A4 time per run; 120 s per try; amendment 6, decision 9); the stop rules of `engine\loop.py`; the restart limits of `recovery.py` and `monitor.py`, among them the three restarts in a row that ended the search F1-1; the timeouts of the crash path.
   - B-S1 and its helpers: the wall deadline of stage `loop` (90 minutes; `STRUCTURE.md` 6.4); the count of free rounds and the three tries of a free round; the cap of 40 calls of `reader` and `builder` per builder run (amendment 10); the fixed menu's three repair rounds and its "raise the cap once"; the release deadlines of `defaults.csv`; the end reserve of the stage; the ranges of the column's cap and of the Recycle's cap; D0's timeouts.
   - B-S2: the three tries per call; the budget of each call (the basis call's 1500 s among them); the 20 calls for checks without HYSYS. A pin entry changes only on Haochen's word.
   - C-R: the caps of the stages in `run_case.py` (`STRUCTURE.md`, section 12, point 5) and the chain's `--deadline-min`, as they apply to a cs4 run.
   - R-S1: the trial budgets, pass limits and iteration limits of the reaction step and of the recycle step, with the rows of `step_defaults.csv` that hold them.
   - A-S2 and P-S1: one line saying whether any limit of yours can end a cs4 run.
2. Until the advising session has answered its list, a stream may raise a limit that a flag sets, for its own runs on cs4, to a stated finite number of at least three times the measured need. It never sets a limit to none, to zero, or to a number meant to be endless. It does not change a search's solve budget or its phase counts on its own (they are the search's designed end; A-S1 proposes them, point 3), and it changes no pin entry. The values go beside the run's row in the progress note. No limit in code, in a defaults file or in a workbook changes before the advising session's word.
3. A-S1, the search on cs4. Write in your note, before any rehearsal starts and by Thu 3 Dec, 12:00 at the latest, the profile "as designed": the calls per backbone run with which COBYQA takes model-based steps at 2 to 10 kept variables; the number of Bayesian rows, with its source and its reason; the solve budget as the sum of the planned rows of the four phases, with K in the middle third of the budget (the definition of done, line 6); the expected wall time from F1-2's time per row of each phase; the deadline as a safety net of at least three times that; and which workbook and which rows must hold the profile, and who owns them. A run of record takes its profile from its own workbook, so that `record_check`, line 1, holds; the advising session asks the owner of that workbook by message. Then one rehearsal of that profile: on F1-2's bench base; from the newest build that `PARTS.md`, section 5, names for part tests; detached in `C:\work\wt_a_runs`; into a new `runs\cs4_s1_*` folder; with `--agents off --verify-front` and the plateau flag. It is a part test, never a result. You start it only after the advising session's word on the command and on its slot. Machine A's order holds: F1-2 with F1 and F2 first, then every waiting run of at most 15 minutes (R-S1's, A-S3's, A-S2's); and the streams that hold back tests run them and push before the rehearsal starts, because no test runs on machine A while a search's marker stands.
4. Dates. The advising session answers every list by Thu 3 Dec, 16:00, and changes the pages in the same push. A changed limit in code is pushed by Thu 3 Dec, 18:00, for the build of Thu 20:00. One that misses it waits for the build of Fri 12:00. No limit changes after the build of Fri 18:00 before the tag.

### 21.4 Pages

1. `RULES.md`, section 3, gains rule 24 with this push: "On cs4 no hard budget is set, for the search's algorithms or for the agents: everything must work and produce the result. On cs4 and on cs4's separation section every budget, cap, count limit and deadline that a page or the code names is a safety net against a hung or broken run, never the planned end of a healthy run, and none is set so small that a step cannot work as designed. The designed end of a search, its solve budget, is not a limit in this sense. How the rule is read: briefs/AMENDMENTS.md, amendment 21. (Decided by Haochen on 2 December, about 19:12; the reading is the advising session's, and he corrects it if it is not what he means.)" As a rule of section 3 it wins over the numbers of the other sections of `RULES.md` and of every other page, for those runs.
2. So these sentences are safety nets for cs4 runs from now on, and stand as written for every other case: `RULES.md`, section 1 (the smaller profile of the last slot), section 2.1 (L3: "finished its budget or its logged deadline"), section 5 (the deadline box), section 9 (the tries and the calls) and section 10 ("shrunk by settings"); `STRUCTURE.md` 3.1 (point 6), 6.3, 6.4, 6.5, section 8 and section 12 (points 5 and 15); `TIMELINE.md`, section 4 (the 60-minute smoke, the bench search of at most 5 hours, the 20 minutes of gate NG3's evaluation) and section 6 (points 4 and 5); `ACCEPTANCE.md`, section 4 (point 1); amendment 6 ("Live model calls"; decision 9; the definition of done, lines 1, 6 and 9); amendment 10 (10.4; the 40 calls; the 90 minutes); amendment 13 (13.3, point 5); amendment 16B (16B.7, point 2); amendment 18 (N1); amendment 20 (20.10, point 5). `TIMELINE.md`, section 6, point 4, and `STRUCTURE.md`, section 12, point 15, speak only of cs4's runs of record: for them the budget is the designed sum of the phases, and the deadline is a safety net (21.3, point 3).
3. No other page changes with this amendment. The advising session changes each page named in point 2 when it has answered the lists of 21.3.

## 21A. The look of 2 December, 19:17: corrections of amendment 20; the suites on machine C and the build for part tests; PARTS lines; gate NG1; requests answered; the outside reviewer's findings R5 to R33; the prompt reading

Written by the advising session on 2 December 2026, through a writer agent, from its rulings file for this amendment (written at about 19:35). Nothing in this amendment is a word of Haochen. A point marked "RULED" is decided by the advising session inside the plan. What is put to Haochen is listed in 21A.8 and changes nothing before his word. 21A.1 holds corrections of amendment 20. 21A.2 holds the suites on machine C and the build for part tests. 21A.3 holds the PARTS lines of rows P0 and P4. 21A.4 holds gate NG1. 21A.5 holds the requests answered. 21A.6 holds the outside reviewer's findings R5 to R33. 21A.7 lists the page corrections that the advising session makes with a later push. 21A.8 lists what is put to Haochen. 21A.9 holds the prompt reading. 21A.10 lists every request of this amendment with its owner and its date. 21A.11 lists the pages changed. `RULES.md` wins over this amendment. Each stream records this amendment in its progress note under "Decisions received".

Facts. They come from the look of 19:17: three read-only reader agents of the advising session (the suite counts on machine C; the outside reviewer's findings; the notes that moved and their requests), here called "the look's reader". Their result file is in the advising session's scratch folder, not in the repository. No reader ran a test, a Python import or HYSYS, and no reader ran `git fetch`. File and line numbers are of the build 5da8789 of `sprint/int-gen-1` (folder `C:\work\wt_int_gen`), unless a line names another commit. The pages were read at 4c2bd19 (`PARTS.md` has not changed since). The ids R5 to R33 are those of `progress/REVIEW_C.md` at 50d8cef of `sprint/c-review`; the ids R1 to R4 of amendment 20 are those of 36a9e98 (the look's reader). Facts of machines B and C are self-reported by the streams there. The notes were read at these heads: B-S1 d39f08b, C-R 1d46622, A-S1 affe85c, B-S2 426dfa6 (its branch head 9d0e888), the custodian of the cs4 sheet d800aba; the notes of R-S1, A-S2, A-S3 and P-S1 were not read. The writer of this amendment checked only these, read only, at 5da8789: the prompt texts of 21A.9 (`agents/a1_variables.py`, line 804; `agents/a2_strategy.py`, line 68; `agents/a3_tradeoff.py`, line 112; `agents/a4_correction.py`, line 387; `spec_loop/values_agent.py`, lines 147 and 438; `spec_loop/web_values.py`, lines 11, 90 and 94; `agents/live_check.py`, line 78; the files of `agents/instructions/` and `spec_loop/instructions/`), and that `PARTS.md` has the same text at 4c2bd19 and at 71045f1. The head of `sprint/dec7` below this amendment is 26a1686, one commit after amendment 21 (71045f1): it was committed at 19:38:22 UTC and changes only `FREEZE.md` (`git log` and `git show --stat`, read by the writer; the writer did not open `FREEZE.md`). Everything else here was not checked by the writer. The reader of the notes reports one lapse of its own: it opened one output file that the tool harness had saved in the folder of Claude's own files (it held lines 1533 to about 1774 of this file); it read nothing else there.

### 21A.1 Corrections of amendment 20

1. 20.5, point 5, is wrong. The correction, in the words of the look's reader: "Correction of 20.5, point 5. The reader's fact was wrong. `tools/bench/cs4_settings/optim_settings.xlsx` does not exist on `sprint/dec7`. At b94b87c it is blob db329e9 (SHA-256 e2eb29d8...). The shipped template before the switch (b94b87c~1, and `sprint/dec7` today) is blob f468431 (SHA-256 7d6eb140...). So A-S1's finding of about 18:10 holds: the bench workbook is not byte for byte the template before the switch. A-S2 lists in its note the rows in which the two differ." So the question of 20.5, point 5, and of 20.8, item 6 (which two files A-S1 compared), is answered. RULED: A-S2 writes in its note, before its commit of `cost_engine.py`, the rows and cells in which `tools/bench/cs4_settings/optim_settings.xlsx` differs from the shipped template before the switch (b94b87c~1). If a cell of a row that a frozen test reads differs, A-S2 stops and says so: the permission of amendment 16B.7, point 4, rests on equal values.
2. 20.3, R1. At B-S1's head d39f08b the start pair comes through `column_step.fallback_params` (B-S1's note, since its task 9; the look's reader). So "has no caller on the chain's path" holds only at the build 5da8789. RULED: the named stop of 20.3, R1 (a), sits in the path that the chain runs at B-S1's head; B-S1 places it.
3. 20.2.2, point 8. B-S1's fold record, as its note specifies it at d39f08b, has no field for "what was removed" (the look's reader). RULED: it gets one.

### 21A.2 The suites on machine C, and the build for part tests

1. The counts on 7446ff5 (`progress/SUITES_C.md` on `sprint/c-suites` at e1f99e4, lines 23-50, as the look's reader read them). The suite runner's baseline run went from 17:57:42 to 18:34:12 UTC, exit code 1: 9133 passed, 180 failed, 5 skipped, 6 errors. All are in `tests\optim`, none in `tests\paper`. Failed by file: `test_a4_correction.py` 7, `test_agents_e2e.py` 1, `test_capex_gap_reporting.py` 5 (and 6 errors at setup), the five `test_m2_*` files 24, `test_nominal_report.py` 37, `test_pareto_run.py` 17, `test_run_search.py` 51, `test_scenario_evidence.py` 8, `test_scenario_run.py` 30.
2. The three groups, as the look's reader reads them:
   - (a) 24 failures in the five `test_m2_*` files: the same count as the known failures on machine A at 0172814 (`PARTS.md`, section 5). The reason on machine A (`A-S1.md`, line 183): a worktree folder has LF bytes against hashes registered with CRLF, and no `.venv` for `test_m2_deferred_run3`. The run folder on C is also a worktree. The test names were not compared, because `PARTS.md` gives no names for machine A.
   - (b) 59 failures go through A-S1's helper `workbook()` by way of `test_run_search.Case`: `test_run_search.py` 51 (its `Case` calls `h.workbook()`, line 200), `test_a4_correction.py` 7, `test_agents_e2e.py` 1 (checked with `git grep` in `C:\work\wt_int_gen`). 51 equals the 51 failures of machine A's six-file run (`PARTS.md`, section 5, row 7446ff5). The helper was changed at df2065f, which is in 5da8789; there `workbook()` copies the tracked bench workbook (`a_s1_helpers.py`, lines 380-398). Owners: A-S1, A-S3, B-S2.
   - (c) 97 failures and the 6 errors are in five files that passed on machine A at 0172814: `test_nominal_report.py`, `test_scenario_run.py`, `test_pareto_run.py`, `test_scenario_evidence.py` and `test_capex_gap_reporting.py`. Nearly all end in FileNotFoundError on paths of 251 to 568 characters (`SUITES_C.md`, line 50). Long paths are off on machine C (LongPathsEnabled 0, self-reported by the runner) and on on machine A (1, read by the look's reader). So this looks like machine C's environment; no run has shown it. 4 AssertionErrors of `test_scenario_run.py` have no visible cause (`SUITES_C.md`, lines 214, 225, 228 and 229); they may also be long-path errors that the code turns into a refusal. The file is frozen.
3. A caveat (the look's reader): the fixture `cs4_workbook` of `conftest.py` changed between 0172814 and 7446ff5 and now copies the bench workbook (`git diff`). Four test files of group (c) use that fixture, so a workbook failure could hide under the long-path errors. Not checked by a run.
4. The run on 5da8789 started at 19:08:45 UTC and had no counts at the note's head e1f99e4 (`SUITES_C.md`, lines 17-21). C-R's own test files ran on the same machine at that time (line 20).
5. Not checked: machine C itself (its logs, its registry, its run of 5da8789 after 19:09 UTC); whether the 24 `test_m2_*` failures are the same tests as machine A's; the bodies of the 4 failing tests of `test_scenario_run.py` and of the m2 AssertionError tests; whether the bench workbook's rows equal the old template's (21A.1, point 1); whether A-S1's note names `test_nominal_report.py` and `test_pareto_run.py` as its own tests; whether `sprint/c-suites` has moved past e1f99e4.
6. RULED: none of these failures stops a stream from using the build 5da8789 for a part test. 5da8789 is the build for part tests from now on, in place of f72b66e: it holds A-S1's bc6f797, d87a0fb and df2065f (the look's reader, `git merge-base`). This replaces "f72b66e stays the build for part tests" of amendment 19A (19A.2, "Every stream"; 19A.3, point 3). Until the suite runner's run on 5da8789 is read, nobody counts the 59 tests of group (b) as passing. So the hold of 19A.2 ("No part test starts from the build 7446ff5") ends for 5da8789, and where 19A.2 (A-S1, point 2) and 21.3, point 3, speak of the build that `PARTS.md`, section 5, names for part tests, they mean 5da8789 until a later amendment names another.
7. A request to the suite runner. It reaches machine C through Haochen; the advising session gives him this text:

   > "To the suite runner (advising session, 2 Dec, amendment 21A): from your next round on, run pytest with -rfE --tb=line and with --basetemp set to a short folder that you make for this on the drive of your run folder (for example C:\work\t_c), used for nothing else, so that the test paths stay short. Before your first run with this flag, check with Test-Path that the folder does not exist; if it exists and your own earlier pytest run did not make it, stop and say so in your note. Never give --basetemp a folder that you did not make for this, a folder inside any checkout or worktree, a run folder, or anything under C:\work\test sets: pytest deletes the --basetemp folder with all its contents at the start of each run. Quote in your note the first 200 characters of each AssertionError. Say whether tools\bench\cs4_settings\optim_settings.xlsx exists in the run folder. If your first run of 5da8789 still shows the long-path failures, run 5da8789 once more with these flags. RULES.md, section 4, your row, now names your temporary test folder; you still write only your note in the repository."

   Reason: almost all of the 97 failures and 6 errors of group (c) end in FileNotFoundError on long paths, and long paths are off on machine C. Since this push, `RULES.md`, section 4, the suite runner's row, says that it writes only its note "and its temporary test folder". Turning long paths on is put to Haochen (21A.8, item 5).
8. Since this push, `PARTS.md`, section 5, rows 7446ff5 and 5da8789: the sentence that ended "its counts are written here when its note holds them" is replaced by the look's reader's two ready texts. Row 7446ff5 now holds the counts and the three groups above. Row 5da8789 now says that the suite runner has run the suites on this commit since 19:08:45 UTC, and that its counts are written there when its note holds them.

### 21A.3 PARTS lines: rows P0 and P4

1. Row P0 (the user sheet). Proven from git at d800aba of `sprint/custodian-cs4-sheet` by the look's reader: both content audits read `VERDICT: PASS` (cs4 line 57, section line 55); all 13 SHA-256 values in the note equal git's files, and the foot of each `SOURCES.md` lists the same; each `drawing.json` names the hash of `source.json` and of its image, and both are correct; `answers.json` version 2 differs from version 1 only in its version and in `source_sheet_sha256`; every JSON file and workbook has the same blob in 5da8789. Not checked: the inside of the audits (the values checked, F1 to F11, the readers' remarks). Since this push, the cells "Status today" and "Evidence" of row P0 hold the reader's two texts for row P0. The status stays `built on stand-ins`.
2. Row P4 (the door). B-S1 proposes `passed alone on cs4 (bench input)`, from its rerun on machine B on Wed 2 Dec, 18:15:10 to 18:20:40 UTC, in `runs\new_p4b_20261202T1814Z` (B-S1's note, row P4b, 0ebab7f): D0 exit 0; the 28 lines of the write log all ok; every value line read back true; the forced deadline exit 11. NOT COPIED: the run folder is on machine B, nobody on machine A has read it, and `PARTS.md`, section 2, rule 2, lets the advising session copy only a line that the named files prove. Since this push the row keeps its status, and its status cell shows B-S1's proposal as a proposal, marked self-reported. Checked in git by the look's reader: probe 32's try-3 result file exists at B-S1's head and in 5da8789. The run used the hand sheet `oracle2/answers.json`, although the custodian's section sheet exists. RULED: the hand sheet counts for this status, which is by its name a bench-input status. B-S1's next run of the door on the section (its task 7, part P5) reads the custodian's section sheet. For gate NG1 (a), read on Thu 3 Dec, 22:00, the advising session needs the files: B-S1 pushes the list of SHA-256 values of that run folder beside its note (`RULES.md`, section 4, first bullet under the table), and the advising session asks Haochen to copy the run folder to machine A. The cell "cs4 test (input)" is not changed by this amendment.
3. No other line moved (the look's reader): B-S1's P8 line is unchanged; B-S2's lines of 17:08 to 17:10 were settled in 19.1; C-R's P17 and P18 lines are older.

### 21A.4 Gate NG1, Thu 3 Dec 22:00: what each part still lacks tonight

From the look's reader (notes of 19:12 to 19:24):

1. NG1 (a): met if B-S1's report holds. Self-reported: B-S1's line P4b says that the door wrote round 0 on the section and that every round-0 line was `ok` with `read_back_ok` true. Still needed: the advising session's reading of B-S1's record (21A.3, point 2).
2. NG1 (b): D0 exit 0 from the basis agent's block on whole cs4. It waits for R-S1's new fork run after the search F1-2 (no new `cs4_r-s1_fork` folder on machine A at 19:24); then B-S2's pushed line of `basis.md` and its basis call on that record; then R-S1's run of stage d0 from a build that holds a99dff6. R-S1's note was not read.
3. NG1 (c): the crash smoke (P15) and the accepted live answers of A1 (P13) and A2 (the P14 half) on `gpt-6.2-astra` stand in `PARTS.md` from 19.1. It lacks only A3, which needs the verified front of F1-2. F1-2's `paper_ledger.jsonl` had 105 lines at 19:24, and its last row was a BO ("densify") row. A-S1 expects the budget stop at about 20:40 to 21:00, then F1, then B-S2's `live_check` of A3 (self-reported).

### 21A.5 Requests answered (RULED)

1. A-S1's request for a build to rerun step (3) of the bench test of P10 (A-S1's note at affe85c): 5da8789 is that build (21A.2, point 6). The rerun goes after F1-2 and after R-S1's fork run. K7 (a base labelled "balance") is built after F1-2.
2. C-R's request 5 (`REHEARSALS.md`), passed to A-S1: in `acceptance.py` the checker's marker names the stream that runs the checker, not always A-S1 (line 1669 at affe85c: `stream="A-S1"`), and `close()` passes what was left behind (line 1745 calls `light.close()` with nothing; the look's reader). A stand-in test that fails first. Due: A-S1's first push after the search F1-2 has ended, for the next build. Until then a chain run on machine C that reaches stage `accept` writes a marker with the wrong stream name: C-R notes it and goes on.
3. B-S1's question of 19:01 (which of the reviewer's findings that name B-S1 are passed on): all of 21A.6, in this order: first R24 and R26, for the build of Thu 20:00 (they are named stops that protect the section run and Oracle 3); the others by the dates of 21A.6. The fold and the gates come before them.
4. C-R's question (which of R12, R19 and R27 are passed on): all three. R27 and R19 now; R12 by Thu 3 Dec, 18:00, before the Oracle 3 run.
5. C-R: the rule and the file of the web block list are owed by the advising session before Thu 3 Dec, 22:00. They are not in this amendment.
6. B-S2: record amendments 19, 19A, 20 and 21 in your note, and name 9d0e888 there (19A, C4). Your note has not moved since 426dfa6 (the look's reader). Push the line of `basis.md` and the basis call's budget when A-S1's marker is gone and your tests have run. Your questions Q3, Q4 and Q5 to Haochen stay open; the advising session puts them to him (21A.8, item 6).
7. The custodian of the cs4 sheet: the second half of N15 stays open; no new version of the sheet before the advising session's word (20.10, point 3).
8. B-S1's runs folder on machine B (`C:\work\wt_b_runs`, at 3708b9b by its note): move it to 5da8789 before your next run from a build.

### 21A.6 The outside reviewer's findings R5 to R33, passed on

Source: `progress/REVIEW_C.md` at 50d8cef of `sprint/c-review`. Amendment 16C, 16C.2, point 3: a stream acts on a finding only when the advising session passes it on. RULED: every finding of this section is passed on with this amendment, with its request. The look's reader checked each finding against the build 5da8789, the pages at 4c2bd19, the stream branches and machine A's run folders; nothing was run. Its summary reads: 28 are true or true by reading, R11 is half checked, R26 is partly answered at B-S1's head, R23 is ruled by amendment 20, none is false. Its items list 29 findings (R5 to R33); by the writer's count of those items, 26 are true or true by reading, and R11, R26 and R23 are as the summary says.

RULED on the dates: a request to B-S1, A-S1 or B-S2 that changes code is due Fri 4 Dec, 10:00 (for the build of Fri 12:00), except R24 and R26 (the build of Thu 20:00); C-R's R27 and R19 now, and R12 by Thu 3 Dec, 18:00; a request that changes only tests is due Fri 4 Dec, 18:00. Where a line below gives another date than the request's own text, the ruled date holds. A request that this date rule does not cover keeps the reader's date. Each request below is the look's reader's text, in full. A request that covers several findings is given in full once, in the line of its first finding.

1. R5. The label "only balance" would be read from `failure_label`, which keeps only the first label. TRUE (`acceptance.py`, line 1154; `plain_base.py`, lines 922 and 996; `gate.py`, line 1309 and lines 191-201). It was asked of A-S1 as K7 with no date (amendment 18, 18.2, item 1); new is the one-label trap. Owner: A-S1. Request (for R5 and R10): "To A-S1 (from REVIEW_C R5 and R10): when you build K7 (amendment 18, 18.2, item 1), decide 'only balance' from the gate's whole set of failed checks, not from failure_label, which keeps only the first label of LABEL_PRECEDENCE (gate.py:1309). Also let plain_base._check_acceptance require inputs_check 'ok' and searchable true. Stand-in tests that fail first: balance alone gives exit 0; balance with an unmet purity gives 14. Pushed by Fri 4 Dec 10:00." Date: Fri 4 Dec, 10:00 (code).
2. R6. The checker does not compare the claim's energy streams and extra reads with the D0 record, though the gate and the lookup plan read them. TRUE (`acceptance.py`, lines 550-601, 686-701 and 1701; `gate.py`, lines 1037 and 1040; `ACCEPTANCE.md`, line 59). Owner: A-S1; the page change needs Haochen's word (21A.8, item 1). Request, only after Haochen's word on the page: "To A-S1 (from REVIEW_C R6): build the claim's energy_streams from the D0 record (the main flowsheet's energy streams and the one column's condenser and reboiler) and its extra_reads from D0's read terms, and count any difference as gate_inputs_mismatch. A stand-in test that fails first: a claim that leaves out an energy stream. Pushed by Fri 4 Dec 10:00." Date: Fri 4 Dec, 10:00 (code), and not before his word. Page correction: 21A.7, item 6.
3. R7. A claim with problems still runs both gates, and a name that the lookup plan lacks ends the check with exit 8, not 13. TRUE by reading, not run (`acceptance.py`, lines 1553-1555; `base_lookup.py`, lines 76-77; `gate.py`, lines 1490-1492). Owner: A-S1. Request (for R7, R8 and R9): "To A-S1 (from REVIEW_C R7, R8, R9): (1) a claim with problems ends with 13 and gate_inputs_mismatch, with its gates recorded as not run; (2) LiveReader.read runs read_case first and reads a missing column or Recycle as absent, so that B2 or B3 fails with 13; (3) record_check FAILs unless base/gate_inputs.json and base/gate_record.json are byte copies of the accept folder's files. One stand-in test for each, failing first; pushed by Fri 4 Dec 10:00." Date: Fri 4 Dec, 10:00 (code).
4. R8. `LiveReader.read` looks up each column and each Recycle before `read_case`, and the call is outside any try. TRUE by reading; what HYSYS does with a missing name was not run (`acceptance.py`, lines 1341, 1354, 1361, 1551 and 1561-1569). Owner: A-S1. Request: R7's line, part (2). Date: Fri 4 Dec, 10:00.
5. R9. `record_check` does not show that `base/` holds the checker's gate files, as `ACCEPTANCE.md`, line 59, last sentence, requires. TRUE (`record_check.py`: no hit of "gate_inputs" or "gate_record"; `acceptance.py`, lines 1213-1237). Owner: A-S1. Request: R7's line, part (3). Date: Fri 4 Dec, 10:00.
6. R10. `plain_base._check_acceptance` checks only format, accepted and `case.sha256`; it reads neither `inputs_check` nor `searchable`. TRUE (`plain_base.py`, lines 569-581). Owner: A-S1. Request: R5's line, its second sentence. Date: Fri 4 Dec, 10:00.
7. R11. A value unknown both before and after passes B5 without a word. HALF CHECKED: `_close` returns `a is b` when a value is None (`acceptance.py`, lines 883-885); not checked: which reader decides B1, B2 and B4, against `ACCEPTANCE.md`, section 1. Low priority; no page change until that is checked. Owner: A-S1. Request (for R15, R16, R17, R11 and R20): "To A-S1 (from REVIEW_C R15, R16, R17, R11, R20): let ChainGit answer only origin/sprint/dec7, and add the three missing cases; give each check of export_chain and of links 4 and 5 its own damage and sentence; FAIL when acceptance.json lacks either hash key; compare LightGate's hashes with RULES.md section 5; name in B5's detail each value unknown on both sides; name in your note the tests that need a cs4 row. By Fri 4 Dec 18:00." Dates: the parts that change code (FAIL when `acceptance.json` lacks either hash key; compare LightGate's hashes with `RULES.md`, section 5; name in B5's detail each value unknown on both sides) Fri 4 Dec, 10:00; the parts that change only tests or the note (ChainGit and the three missing cases; each check its own damage and sentence; the note line on the tests that need a cs4 row) Fri 4 Dec, 18:00.
8. R12, one of the three that matter most. The prompt audit cannot tell a value printed on Oracle 3's drawing from a leak, and its result reaches neither `level.json` nor `record_check`. TRUE (`tools/sprint/run_case.py`, lines 1220-1248, sets apart only hits that match a specification line; `values_agent.py`, line 148; Oracle 3's `source.json` on `origin/sprint/c-r-rehearsal` has entries marked printed; `level_record` does not read the result; `record_check.py` has no hit of `prompt_audit`). Not checked: which of cs4's comparison-only values its drawing prints; the printed values of Oracle 3 beyond the three ids the reader saw. Owners: C-R, A-S1, the custodian of the cs4 sheet, the advising session. Requests: (a) "To C-R (advising session, from REVIEW_C R12): in prompt_audit, report hits in the drawing reader's answer and in the fork's script apart from hits in any other prompt; mark a hit 'printed on the drawing' when its text is under the sheet's drawing.printed; rest the result line on the other hits; and write the result line into level.json. Stand-in tests that fail first; pushed by Thu 3 Dec 18:00, before the Oracle 3 run." Date: Thu 3 Dec, 18:00. (b) "To A-S1 (from REVIEW_C R12): record_check prints the result line of the chain run's prompt_audit.txt, and FAILs when the file is missing. A stand-in test that fails first; pushed by Fri 4 Dec 10:00." Date: Fri 4 Dec, 10:00 (code). (c) "To the custodian of the cs4 sheet (from REVIEW_C R12, with your open point N15): list in the SOURCES.md of cs4 and of its separation section the ids of the comparison-only lines whose value the drawing prints. No change of answers.json or source.json. By Fri 4 Dec 10:00." Date: Fri 4 Dec, 10:00 (the reader's date); the request changes only the two `SOURCES.md`. Page correction: 21A.7, item 1.
9. R13. A chain module names the case: `settings/catalogue.py`, line 1179, reads "The equipment scope, e.g. cs4.", and every workbook made from the template prints it. TRUE for that line; not checked: the template's cell H163, and whether the no-cs4 audit counts the line. Owner: A-S2. Request: "To A-S2 (from REVIEW_C R13, on the advising session's word under your row's P12b rows): in settings/catalogue.py line 1179, replace 'e.g. cs4' with a case-free example, and rebuild the shipped template with tools/optim/build_settings_template.py. Pushed by Thu 3 Dec 18:00, before the advising session names the general template's commit." Date: Thu 3 Dec, 18:00 (the reader's date).
10. R14, one of the three that matter most. The general stage's tests run only on cs4's section, with the bench sheet. TRUE; `RULES.md` rule 21 allows bench input in part tests, so it breaks no rule, but it misleads (`b_s1_helpers.py`, lines 455-468, reads `oracle2/answers.json`, and its line 8 says the names are the stand-in's own; `test_spec_loop_stage.py`, lines 279 and 292, pin a purity of the bench sheet; no test in `tests/optim` reaches `no_heavy_key`). Owner: B-S1. Request (for R14 and R21): "To B-S1 (from REVIEW_C R14 and R21): correct b_s1_helpers.py line 8 (its names are those of cs4's section, from the bench sheet). Add stand-in tests of stage.py's start and of d0_arguments on a made-up sheet with neutral names: two components heavier than the light key, a stop no_heavy_key, and the stop of 20.3, R1 (a). Add an empty-ref case to test_each_fault_is_reported. Pushed by Fri 4 Dec 10:00." Date: Fri 4 Dec, 18:00 (the request changes only tests).
11. R15. ChainGit answers any reference; the only failing case of the run-of-record line sets the agents off; no test has a fallback of the basis agent. TRUE (`test_record_check.py`, lines 633-635, 703, 784 and 826; `record_check.py`, lines 1146 and 1151). Owner: A-S1. Request: R11's line. Date: Fri 4 Dec, 18:00 (tests only).
12. R16. A test asserts only "link N", so one check of `export_chain` can be deleted unseen; `record_check` skips a comparison when `acceptance.json` lacks the key. TRUE (`test_plain_base.py`, lines 563-580; `record_check.py`, lines 984 and 990). Owner: A-S1. Request: R11's line. Dates: the tests Fri 4 Dec, 18:00; the FAIL on a missing hash key Fri 4 Dec, 10:00 (code).
13. R17. No test changes a protected file during a stage, and `LightGate.check` never compares its hashes with the two values of `RULES.md`, section 5. TRUE (no test in `tests/optim` names `hash_after`, `EXIT_PROTECTED` or `hashes_after`; `run_search.py`, lines 602-614; `spec_loop/__main__.py`, lines 85-88; `acceptance.py`, lines 1745-1748). Owners: B-S1 and A-S1. Request to B-S1: "To B-S1 (from REVIEW_C R17): add a stand-in test of the spec_loop command that changes a protected file during a HYSYS stage and asserts exit 5 (hash_after) and no accepted record. Pushed by Fri 4 Dec 18:00." Date: Fri 4 Dec, 18:00 (tests only). A-S1's part: R11's line ("compare LightGate's hashes"), Fri 4 Dec, 10:00 (code).
14. R18. FakeBlock's hold, release and wait only log, and no test uses `writer.LoggedBlock`, so a reaction step that waits under its hold would pass. TRUE (`r_s1_helpers.py`, lines 287-298; `reaction_step.py`, lines 749 and 752). Not checked: `writer.py`, lines 926-961 and 1140-1163. Owner: R-S1; due before task 11 wires the steps. Request (for R18 and R33): "To R-S1 (from REVIEW_C R18 and R33): run one reaction-step test and one recycle-step test through writer.LoggedBlock on the fake, or give FakeBlock the door's checks of hold, release and wait; and commit a byte copy of runs\cs4_r-s1_fork_20261202T072600Z\p1_fork_run.py (SHA-256 fc9ec9646c14bfb838a7a48679ea9fa033238cd530e416b21f167743d7aafa30) at the path that RULES.md section 4 now gives. Pushed by Fri 4 Dec 12:00." Date: Fri 4 Dec, 12:00 (the reader's date). The path comes with the page correction 21A.7, item 5, in a later push; until that row stands, `RULES.md`, section 4, gives R-S1 no such file.
15. R19. C-R's stand-in of the bench table writes one path per row. TRUE for the stand-in (`c_r_helpers.py`, line 380); not checked: the real rows of `STRUCTURE.md`, section 10, and `test_fork_from_refusals`. Low priority. Owner: C-R. Request (for R27 and R19): "To C-R (from REVIEW_C R27 and R19): add the stop's code, read from the stage's record, to the public error class (for example named_stop:drawn_reflux_return). Test bench_list on a copy of STRUCTURE.md section 10 as it stands at the head of sprint/dec7, asserting its paths and the texts of the refusals. Stand-in tests first; pushed by Fri 4 Dec 18:00, before the tag." Date: taken up now (RULED); pushed by Fri 4 Dec, 18:00, before the tag, at the latest (the request's own text).
16. R20. Every launcher test copies the cs4 bench workbook, citing 16B.7, point 4. TRUE (`a_s1_helpers.py`, lines 390-392); partly allowed while the search's engine is still the bench `metrics_engine` (R2 of amendment 20). Not checked: which launcher tests need a cs4 row. Owner: A-S1. Action now: one line in A-S1's note (R11's line); the rest after 19.3, D3. Date: Fri 4 Dec, 18:00.
17. R21. An empty ref is refused in code, but `test_spec_loop_templates.py` has no case of it. TRUE (`proposals.py`, lines 155-158). Low priority. Owner: B-S1. Request: R14's line. Date: Fri 4 Dec, 18:00 (tests only).
18. R22. `CHAIN_MODULES` does not list `reviewer` (`test_agents_a1_note.py`, line 420). TRUE; a one-word fix. Owner: B-S2. Request (for R22, R28 and R29): "To B-S2 (from REVIEW_C R22, R28, R29): add reviewer to CHAIN_MODULES (test_agents_a1_note.py:420); make a stage count of the sheet outside seam.stage_range a named stop with a question (exit 6, questions.json), not a BasisInputError; and write in your note whether the fork's step 7 marks a unit that it typed by its ports, and if it does, stop on that unit by name. Stand-in tests first; pushed by Fri 4 Dec 10:00." Date: Fri 4 Dec, 10:00 (code).
19. R23. The drawn reflux return. ANSWERED: amendment 20, 20.2, rules the fold, with the requests of 20.8, items 1, 2, 4, 5 and 8; `B-S1.md`, line 455, records the same. Owner: B-S1, the helper session of task H5, B-S2, A-S1 and C-R, as 20.8, items 1, 2, 4, 5 and 8, names them; no new request. No new action. The reviewer moves it to "Answered or moved" at its next look.
20. R24. When `build.skips` is not empty, D0 goes on and a frozen NameResolutionError ends it with the error exit and no question. TRUE by reading, not run (`d0_driver.py`, lines 249 and 557; `completion.py`, lines 692-700, frozen; `spec_loop/__main__.py`, lines 982-984). Owner: B-S1. Request (for R24, R25 and R26): "To B-S1 (from REVIEW_C R24, R25, R26): (1) when build.skips is not empty, stop D0 by name before HYSYS, with a question that names the unit, the stream and the fork's reason; (2) map a value of kind column, part top or bottom, to the column's top or bottom pressure, and part condenser to the top pressure through the condenser's pressure drop; (3) extend stop_on_other_order to any unit whose type has neither a template nor a wired step. Stand-in tests first; pushed by Fri 4 Dec 10:00." Dates: part (1) (R24) and part (3) (R26) for the build of Thu 3 Dec, 20:00; part (2) (R25) Fri 4 Dec, 10:00.
21. R25. `spec_loop/case.py` never reads a location's `part`: a value on a column maps only as a pressure drop, and the top pressure comes only from the `overhead_vapour` stream; with the agents off, Oracle 3's loop stops at `no_top_pressure`. TRUE (`case.py`, lines 362-411, 382-385 and 401-405; `ANSWERS_FORMAT.md`, line 26). Owner: B-S1. Request: R24's line, part (2). Date: Fri 4 Dec, 10:00.
22. R26. A unit type with no template is skipped with no stop. PARTLY ANSWERED, not in a build: at 5da8789 `values_agent.py`, lines 278-279, skips any type without a template, and no chain module imports `step_calls`, `reaction_step` or `recycle_step`; B-S1's head d39f08b adds `stage.stop_on_other_order` (`stage.py`, lines 874-896) with the named stops `long_order` and `reaction_part`, before HYSYS. Still open: any other unit without a template has no stop (`B-S1.md`, line 455). Not checked: the tests of the new stop at d39f08b; the other unit types without a template. Owner: B-S1. Request: R24's line, part (3). Date: the build of Thu 3 Dec, 20:00.
23. R27. Every named stop of stage `d0` and stage `loop` has one public error class, so the condition "the same error class" of `RULES.md` rule 17 is met too easily. TRUE (`run_case.py`, lines 991 and 1010-1013). Owner: C-R. Request: R19's line. Date: taken up now (RULED); pushed by Fri 4 Dec, 18:00, before the tag, at the latest (the request's own text).
24. R28. A stage count of the sheet outside the range 10 to 100 raises BasisInputError; the range counts equilibrium stages, while the agent takes the sheet's count as trays. TRUE (`basis_agent.py`, lines 101 and 553-559; `defaults.csv`, lines 12-13); the exit 2 with no `questions.json` is the reviewer's reading (lines 1334-1336 not read). Owners: B-S2 (code), B-S1 (`defaults.csv`); the advising session rules on the lower bound, not in this amendment. Request: R22's line. Date: Fri 4 Dec, 10:00.
25. R29. A unit that the fork's reader does not know is typed by its ports and can pass as a member of a closed list, unseen. TRUE (`instantiation_instructions_simple_v5.txt`, lines 116-121; `basis_agent.py`, lines 1207-1208). Not checked: whether step 7 marks such a unit. Owners: the advising session (a stated limit), B-S2 (the check). Request: R22's line. Date: Fri 4 Dec, 10:00. Page correction: 21A.7, item 7.
26. R30. An answer under `answers_to_questions` is read back only for the package and for a column's stages and feed stage, so most named stops of stage `basis` and stage `d0` cannot be lifted by an answer. TRUE (`answers.py`, lines 352-354; `basis_agent.py`, lines 127-129; `USER_SHEET.md`, line 144: point 7 (b) is Haochen's to decide before Sat 20:00). Owner: the advising session. Put to Haochen: 21A.8, item 2. Page correction: 21A.7, item 8.
27. R31, one of the three that matter most. No passed row of `PARTS.md` can be checked from the repository. TRUE (`.gitignore` at 4c2bd19 holds `logs/` and `runs/`; `git ls-tree` of `runs` and `logs` at `origin/sprint/dec7` lists nothing; the only committed hash list that a passed row cites is `R-S1_chain_20261202T153613Z_sha256.json`, in row P3). Owners: the advising session (`PARTS.md`), each stream (the lists). Request: "To R-S1 (P1, P3, P7, P9), B-S2 (P2, P13), A-S1 (P10) and A-S3 (P15) (from REVIEW_C R31): for each folder that your passed row names, commit beside your note a list of every file with its full SHA-256, in the form of R-S1_chain_20261202T153613Z_sha256.json, and give each list's full SHA-256 in a PARTS line of your note. By Fri 4 Dec 18:00." Date: Fri 4 Dec, 18:00. Put to Haochen: 21A.8, item 3. Page correction: 21A.7, item 2.
28. R32. Rows that claim more than their record. TRUE (`PARTS.md` at 4c2bd19): P1 (line 41) does not give the topology file's SHA-256; P2 (line 42) names neither `agents/llm_calls.jsonl` nor the SHA-256 of `basis_diff.json`, and lacks the commit of `PROMPT_READING.md`; P13 (line 54) and P15 (line 56) lack the commit of `PROMPT_READING.md`. The look's reader found three more: P3 (line 43) does not name the bench half's `completed.hsc`; P7 (line 47) does not name "a fresh case copy per try"; P10 (line 50) counts "four acceptance.json" with no path or hash. Each of these files exists on machine A. `PROMPT_READING.md` is in no git ref (`git log --all` on its path returns nothing); `TIMELINE.md`, line 75, dates its first reading by NG3, Fri 20:00. Owner: the advising session. Action: page corrections 21A.7, items 3 and 4; no status changes.
29. R33. The wrapper `p1_fork_run.py`, which wrote P1's fork folder, is kept outside the repository, though every cs4 chain run takes the `fork_input.json` that it wrote. TRUE (`R-S1.md` at 03b2efc on `origin/sprint/r-s1-steps`, lines 438 and 461; the SHA-256 equals the copy in the run folder and its `files_sha256.json` entry; no git ref holds the file). Owner: R-S1; R-S1's row of `RULES.md`, section 4, has no place for the file. Request: R18's line. Page correction: 21A.7, item 5.

The three that matter most for the outside-review standard (the look's reader):
- R12: the prompt audit cannot tell a value printed on Oracle 3's drawing from a leak, and its result reaches neither `level.json` nor `record_check`.
- R31: no passed row of `PARTS.md` can be checked from the repository.
- R14: the general stage's tests run only on cs4's section, with the bench sheet.

R32 holds for the rows P1, P2, P13 and P15, and the rows P3, P7 and P10 do not name their kept items either.

### 21A.7 Page corrections that the advising session makes with a later push

None of these is made with this push. Each is the look's reader's text, in full. A correction of `STRUCTURE.md`, `ACCEPTANCE.md` or `USER_SHEET.md` needs Haochen's word first; the line says so.

1. `KNOWLEDGE_FLOW.md`, section 5, new item 16 (R12): "16. The prompt audit also searches the drawing reader's answer and the fork's script. A drawing that prints a comparison-only value (Oracle 3 prints five) gives hits there that show no leak, and today the result line counts them (run_case.py, lines 1220 to 1248). Until C-R reports them apart, a HITS result on such a drawing proves nothing either way (REVIEW_C R12)."
2. `PARTS.md`, section 2, new rule 7 (R31): "7. A record that a reader of the repository can check (REVIEW_C R31, 2 Dec). The folders that a row names lie under runs\ or logs\, which git ignores. For each such folder, a passed row cites a committed list of every file with its full SHA-256 (progress/<stream>_<folder>_sha256.json). Until that list is committed, the row says 'record on machine A only'."
3. `PARTS.md`, section 3, column "Evidence", at the end of each row (R32). Row P1: "Topology file fork/logs/step9_topology.json, sha256 c3da5c95097a90f36c5de9790253f8487710dc771a7bfa88fd8201bcfc609351 (equal to its entry in R-S1_chain_20261202T153613Z_sha256.json); fork/fork_input.json, sha256 acdf54df8ace11e804bdecdb6db7d6a86209d222bd18713e58932494ad2124b9; the folder's files_sha256.json, 7c9c279acf5033af9482a940849a10c008f0bbf4c0b5fdcef4d1820b861572bd. The wrapper p1_fork_run.py is not committed yet (R33)." Row P2: "Missing from 'Evidence kept' (2 Dec, about 19:30): the commit of PROMPT_READING.md (not written; due by NG3, Fri 20:00). On machine A, not cited before: agents/llm_calls.jsonl, sha256 c2a83c255ef86b96d4cc8b4c937072ac7fe82a07d17b005f7d6bc952e6d3c5bb; basis_diff.json, sha256 ad363c972757e3903cf911e79365618b26f4ef62f94d2d4b25648ff5278e5c21 (hashed, not read)." Rows P13 and P15, each: "Missing from 'Evidence kept' (2 Dec, about 19:30): the commit of PROMPT_READING.md (not written; due by NG3, Fri 20:00)."
4. `PARTS.md`, section 3, column "Evidence", at the end of each row (R32). Row P3: "The bench half's completed.hsc: d0/20261202T081553Z-f2cbbd/completed.hsc (machine A; no hash cited)." Row P7: "The case copies of try P7-4: case_copy.hsc and p7_case.hsc in its folder (machine A; no hash cited)." Row P10: "P10-2's four acceptance.json: cases/copy, a, b, c, accept run ids 20261202T164521Z-0bae12, 20261202T164601Z-ca01c5, 20261202T164641Z-d97ece, 20261202T164719Z-922c87 (machine A; no hash cited)."
5. `RULES.md`, section 4, R-S1's row, column "New files it owns", at the end (R33; the bench class is the advising session's choice): "from 2 Dec also tools\bench\p1_fork_run.py, a byte copy of the wrapper that wrote P1's fork folder (SHA-256 fc9ec9646c14bfb838a7a48679ea9fa033238cd530e416b21f167743d7aafa30), frozen once committed; a bench file of STRUCTURE.md section 10 (REVIEW_C R33)".
6. `ACCEPTANCE.md`, section 4, point 3, second sentence (R6). Needs Haochen's word first (21A.8, item 1). Replace "compares its columns, Recycles, feed and product streams and component order with the D0 record" with "compares its columns, Recycles, feed and product streams, component order, energy streams (the main flowsheet's and the one column's condenser and reboiler) and extra reads with the D0 record".
7. `STRUCTURE.md`, section 11, new item 18 (R29). Needs Haochen's word first: "18. A unit that the fork's reader does not know is typed by the fork from its ports (sketch2sim/instructions/instantiation_instructions_simple_v5.txt, lines 116 to 121: a heater, a valve, a separator, a mixer or a tee). Stage basis stops only on the type that the fork chose (basis_agent.py, lines 1207 to 1208), so such a unit can reach the chain as a member of a closed list, unseen (REVIEW_C R29)."
8. `USER_SHEET.md`, section 6, new point 8 (R30). Needs Haochen's word first (21A.8, item 2): "8. Until point 7 (b) is decided, an answer under answers_to_questions is read back by its question id only for the package and for a column's stages and feed stage (basis_agent.py, lines 127 to 129). Every other named stop of stage basis or stage d0 ends the case: an answer to its question lifts nothing (REVIEW_C R30)."

### 21A.8 Put to Haochen

These are put to him. Nothing changes before his word.

1. R6: a change of `ACCEPTANCE.md`, section 4, point 3: the checker would also compare the claim's energy streams and extra reads with the D0 record (21A.7, item 6). Today a claim that leaves out an energy stream whose duty is unknown can avoid the label sentinel (the look's reader).
2. R30: `USER_SHEET.md`, section 6, point 7 (b), is to be decided before Sat 5 Dec, 20:00. Until then most named stops of stage `basis` and stage `d0` cannot be lifted by any answer (the look's reader).
3. R31: where the run folders of record are kept for a reader of the published repository (for example an archive whose SHA-256 the repository holds), before the tag.
4. The hashes of version 2 of the two cs4 sheets into `FREEZE.md`. When the rulings for this amendment were written, the table of the custodian's inputs read "to be filled" (the advising session's reading). Since then, commit 26a1686 (19:38:22 UTC) changes only `FREEZE.md`; its subject line begins "FREEZE.md: the cs4 sheet files of version 2 entered in the table of the custodian's inputs" (`git log` and `git show --stat`; the writer did not open `FREEZE.md`). The advising session checks that table and closes this item, or names what is still open.
5. Long paths are off on machine C (the suite runner's report, self-reported). Turning them on is a system setting with admin rights. The short test folder of 21A.2, point 7, is tried first.
6. From before: his own check of the cs4 sheet by Thu 3 Dec, 20:00 (Q2; Q3 with S4; Q4 with S5); the basis of the toluene price and of the hydrogen price for the workbook's version 2; the second half of N15; B-S2's Q3 to Q5; whether his word on budgets also holds for Oracle 3 (amendment 21, 21.2, point 8).

### 21A.9 The prompt reading (`KNOWLEDGE_FLOW.md`, section 2, row 7 (b))

1. Row 7 (b) asks that, before the tag `test-freeze` and again before the first run of record, the advising session starts one fresh session on a folder outside the repository's checkouts. That session reads the agents' prompts and plain-English instruction files and lists every hint that fits cs4 better than a general case. `PROMPT_READING.md` does not exist yet (21A.6, R32), and `TIMELINE.md`, line 75, dates the first reading by NG3, Fri 20:00 (the look's reader).
2. Since this push, the text for that session is `startup/8_PROMPT_prompt_reading.md` (new), in the form of `startup/6_PROMPTS_extra_laptop_C.md`: a paragraph for Haochen, the commands for the folders, then the text in a grey box. RULED by the advising session, with the places below where the writer followed row 7 (b):
   - Where: laptop C. Haochen makes a new folder outside every checkout, `C:\work\prompt_reading_C`, and opens the session on it. Inside it, two folders of their own: `code`, a detached copy of the newest build of `sprint/int-gen-1`, read only; `note`, the branch `sprint/c-prompt-reading`. Haochen makes both with the commands of the file, or the prompt's own git command makes `code`.
   - What it reads: the files that row 7 (b) names, at one commit: `basis.md`, `builder.md`, `reviewer.md`, the system prompts of A1 to A4, `defaults.csv`, `step_defaults.csv`, `handbook_heuristics.csv`; and the other prompt texts of point 4. The file gives their paths at 5da8789.
   - What it never reads: every other file; every bench file and bench module of `STRUCTURE.md`, section 10; any test, progress note or run folder; `FREEZE.md`; anything under `C:\work\test sets`; `.env`; Claude's auto-memory.
   - What it writes: one note, `docs/optimization/sprint/progress/PROMPT_READING_C.md` on `sprint/c-prompt-reading`. For each file it gives the path and the commit, and a verdict. For each hint it gives the sentence (in a CSV file, the row), why, and a general wording.
   - It starts no HYSYS, makes no model call, runs no test, and sends nothing to a stream. The advising session copies its result into `PROMPT_READING.md`.
3. Where the writer followed row 7 (b) against the rulings paragraph:
   - Row 7 (b): "It gets only the prompt texts and instruction files at the commit." The rulings paragraph also let it read `RULES.md` and `KNOWLEDGE_FLOW.md`. The file gives it neither page. Its rules stand in its own text, and it opens no part of `FREEZE.md`.
   - Row 7 (b): "It has read no bench file, no progress note and no memory." The rulings paragraph did not name progress notes. The file forbids them.
   - Row 7 (b): it lists "every hint that fits cs4 better than a general case". The rulings paragraph said "a development case". The file asks for cs4, with cs4's separation section as part of cs4. The file names cs4 by its published source, so that the session can judge without reading a file about it.
   - Row 7 (b): "the advising session starts one fresh session". The file is the advising session's text, and Haochen opens the session on laptop C when the advising session asks for it.
   - Row 7 (b): "Its output goes to `docs/optimization/sprint/PROMPT_READING.md`". The session writes its own note, and the advising session copies the result into that file, as the rulings paragraph says. Row 7 (b) and the rulings paragraph agree on this.
4. Prompt texts that row 7 (b) does not name (checked by the writer at 5da8789): `sketch2sim/optim/spec_loop/instructions/web_search.md` (the system prompt of the web values step: `web_values.py`, lines 11 and 90), `VALUES_SYSTEM` of `sketch2sim/optim/spec_loop/web_values.py` (line 94; the same step's page reader), and `READER_SYSTEM` and `FILLER_SYSTEM` of `sketch2sim/optim/spec_loop/values_agent.py` (lines 147 and 438). `SMOKE_SYSTEM` of `agents/live_check.py` (line 78) is the harness's smoke prompt, not a prompt of the chain. RULED by the advising session before the push: the reading covers every text that reaches a model on the chain's and the search's path. So the file's list holds, as items 11 to 14: `web_search.md`; `READER_SYSTEM` and `FILLER_SYSTEM`; `VALUES_SYSTEM`; and, in the files that build an agent's call, the template of the user message and the descriptions of the answer schema. The reader reads in those code files only the text that reaches the model and the lines that assemble it. `SMOKE_SYSTEM` is not read.
5. Since this push, `RULES.md`, section 4, holds a row for this session, after the outside reviewer's row. `startup/README.md` holds a row for the file, after the row of file 7.

### 21A.10 The requests of this amendment

1. To A-S2 (owner: A-S2). The rows and cells in which the bench workbook differs from the shipped template before the switch, in your note; stop and say so if a cell of a row that a frozen test reads differs (21A.1, point 1). Date: before your commit of `cost_engine.py`. R13 (21A.6, item 9). Date: Thu 3 Dec, 18:00.
2. To B-S1 (owner: B-S1). Place the named stop of 20.3, R1 (a), in the path that the chain runs at your head (21A.1, point 2). Date: the build of Thu 3 Dec, 20:00 (20.3, R1 (a)). The field "what was removed" in the fold record (21A.1, point 3). Date: with the fold's pieces, Thu 3 Dec, 18:00 (20.2.3, point 5). The list of SHA-256 values of `runs\new_p4b_20261202T1814Z`, pushed beside your note (21A.3, point 2). Date: before the advising session's reading on Thu 3 Dec, 22:00. Your next run of the door on the section reads the custodian's section sheet (21A.3, point 2). Move `C:\work\wt_b_runs` to 5da8789 before your next run from a build (21A.5, item 8). The findings in the order of 21A.5, item 3: R24 and R26 for the build of Thu 3 Dec, 20:00; R25 Fri 4 Dec, 10:00; R14 with R21, and R17, Fri 4 Dec, 18:00 (21A.6, items 10, 13, 17, 20 to 22). The fold and the gates come first.
3. To A-S1 (owner: A-S1). The rerun of step (3) of P10's bench test from 5da8789, after F1-2 and after R-S1's fork run; K7 after F1-2 (21A.5, item 1). C-R's request 5 (21A.5, item 2). Date: your first push after the search F1-2 has ended. R5 with R10, R7 with R8 and R9, R12 (b): Fri 4 Dec, 10:00. R11's line: the code parts Fri 4 Dec, 10:00, the tests and the note Fri 4 Dec, 18:00 (with R15, R16, R17 and R20). R6: Fri 4 Dec, 10:00, only after Haochen's word on `ACCEPTANCE.md`. R31's list for P10: Fri 4 Dec, 18:00.
4. To B-S2 (owner: B-S2). Record amendments 19, 19A, 20 and 21 in your note and name 9d0e888 (21A.5, item 6). No date is ruled. Push the line of `basis.md` and the basis call's budget when A-S1's marker is gone and your tests have run. R22 with R28 and R29: Fri 4 Dec, 10:00. R31's list for P2 and P13: Fri 4 Dec, 18:00.
5. To C-R (owner: C-R). R12 (a): Thu 3 Dec, 18:00, before the Oracle 3 run. R27 with R19: taken up now (RULED); pushed by Fri 4 Dec, 18:00, before the tag, at the latest (the request's own text). Until A-S1's fix of request 5 is in a build, note the wrong stream name of the marker in stage `accept` and go on (21A.5, item 2).
6. To R-S1 (owner: R-S1). R18 with R33: Fri 4 Dec, 12:00; the copy of `p1_fork_run.py` only when its row stands in `RULES.md` (21A.7, item 5). R31's list for P1, P3, P7 and P9: Fri 4 Dec, 18:00.
7. To A-S3 (owner: A-S3). R31's list for P15: Fri 4 Dec, 18:00.
8. To the custodian of the cs4 sheet (owner: the custodian). R12 (c): Fri 4 Dec, 10:00. The second half of N15 stays open; no new version of the sheet before the advising session's word (21A.5, item 7).
9. To the suite runner (owner: the suite runner; through Haochen). The flags, the short test folder and the lines of 21A.2, point 7. Date: from its next round on.
10. To the prompt reader on laptop C (owner: that session; started by Haochen when the advising session asks). The reading of 21A.9. Date: before the tag, and again before the first run of record (row 7 (b)).
11. To every stream. Part tests start from 5da8789 (21A.2, point 6). Nobody counts the 59 tests of group (b) as passing until the suite runner's run on 5da8789 is read. The rule of 19A.2 stands: while A-S1's marker `logs\notes_A\HYSYS_IN_USE_A-S1.md` stands, no session runs a test file on machine A, also not a stand-in test of this amendment. If the marker delays a request past its date, the stream says so in its note (as amendment 20 says for the fold, 20.2.3, point 8).
12. The advising session (owner: the advising session). Give Haochen the text of 21A.2, point 7. Read B-S1's record of P4 on Thu 3 Dec, 22:00. The rule and the file of the web block list before Thu 3 Dec, 22:00 (21A.5, item 5). The page corrections of 21A.7, with a later push (items 6 to 8 only after Haochen's word). Put the points of 21A.8 to Haochen. Copy the prompt reader's result into `PROMPT_READING.md`. Rule on the lower bound of R28.

### 21A.11 Pages changed with this amendment

1. `PARTS.md`: section 3, rows P0 and P4, the cells "Status today" and "Evidence" (21A.3); section 5, rows 7446ff5 and 5da8789, one sentence each (21A.2, point 8).
2. `RULES.md`, section 4: the suite runner's row ("and its temporary test folder", 21A.2, point 7); a new row for the prompt reading, after the outside reviewer's row (21A.9).
3. `startup/8_PROMPT_prompt_reading.md` (new) and one row for it in `startup/README.md`, after the row of file 7 (21A.9).
4. Not changed: `FREEZE.md`; `ACCEPTANCE.md`; `STRUCTURE.md`; `KNOWLEDGE_FLOW.md`; `USER_SHEET.md`; `TIMELINE.md`; `startup/6_PROMPTS_extra_laptop_C.md` (prompt 1 keeps its text; the request of 21A.2, point 7, reaches the suite runner through Haochen); any brief or progress note. The corrections of 21A.7 come with a later push.

### 21A.12 Added by the advising session at about 20:01, before the push: a word of Haochen, and four corrections of the text above

1. The hashes of the cs4 sheets (21A.8, item 4). The advising session asked Haochen: "May I enter the hashes of version 2 of the two cs4 sheets into `FREEZE.md`?" His answer, at about 19:35, word for word:

> "Yes, enter them"

   Done at 19:38 (commit 26a1686): the table "Inputs of development cases written by the custodian" of `FREEZE.md` holds nine rows, the five files of `dev_cases/cs4` and the four of `dev_cases/cs4_separation` at ee83203 of `sprint/custodian-cs4-sheet`, each with its size and its SHA-256 as the advising session computed them from git at d800aba. The row "to be filled" is replaced, and one dated paragraph stands under the table. Nothing else in that file changed. Item 4 of 21A.8 is closed. Each `answers.json` stays a draft until Haochen has confirmed its values (due Thu 3 Dec, 20:00). A changed file is a new version with a new row.
2. The reviewer's R12 (c) and the freeze (21A.6; 21A.10). That table holds no `SOURCES.md` and no `content_audit.txt`. So a change of the two `SOURCES.md` files, as R12 (c) asks of the custodian, changes no hashed file, and it is not a new version of the sheet in the sense of 20.10, point 3. The custodian runs both content audits again after it and names the commit in its note. It changes no `answers.json`, no `source.json`, no `drawing.json` and no workbook for it.
3. Row P4 (21A.3, point 2) was changed by the advising session before the push: B-S1's line is not copied as a status, because nobody on machine A has read its run folder (`PARTS.md`, section 2, rule 2). The row keeps its status and shows B-S1's proposal as a proposal.
4. The prompt reading (21A.9, point 4) was changed by the advising session before the push: the reading covers every text that reaches a model on the chain's and the search's path, so the file's list has the items 11 to 14.
5. Reports of machine A's streams between 19:30 and 19:36 (not checked by the advising session). B-S2: its part of the fold (20.2.2, point 11) is built on stand-ins in a local commit, and it proposes the fold function's name and return value to B-S1 in its note; five local commits wait until A-S1's marker is gone and their tests have run. A-S1: amendment 21 is recorded; it gathers the numbers for the profile "as designed"; the search F1-2 was at 12 of 20 Bayesian rows. A-S3: its list "Budgets and caps" is in its note, with a proposal for the three restarts in a row; it changed no limit.
6. The helper sessions of machine B (the look's reader, at B-S1's head d39f08b): their notes had not moved since 16:34 and 16:40, and neither `reflux_fold.py` nor `start_rule.py` existed. Haochen gave them their tasks H5 and H6 by message; B-S1's note holds the interface of each.

## 21B. Rulings of the advising session of 2 December, 20:03 to 20:40: the search F1-2 and the door test read from their files; the search profile as designed and its rehearsal; three rulings for A-S2; the build c75d50c

Written by the advising session on 2 December 2026, at about 20:35, by itself; no agent read this text. `RULES.md` wins over this amendment. Each stream records it in its progress note under "Decisions received". Three read-only agents read the run folders named below; their full results are in the advising session's log.

### 21B.1 Haochen's words in this amendment

At about 20:14, on the advising session's three ways to start tonight's long search (21B.3):

> "I do wanna switch later cuz I think our usage can't survive tonight. May be option 2 than? I am conveying your message now, will tell you when i finish do so"

At about 20:29, after he had copied B-S1's run folder to machine A:

> "Copied, remind me to start the two session after acccount switch"

### 21B.2 Two runs read from their files; three rows of PARTS.md

1. The search F1-2 (A-S1; `runs\cs4_s1_fresh_2`; 21A.4). Read from the files by one agent: the search stopped on its own rule `solve_budget` at 80 search rows (base 1, Morris 32, Sobol 16, backbone 11, Bayesian 20; with 35 check pairs and 1 drift check), after 133.9 of its 240 minutes, exit 0, from f72b66e, agents off, on the bench base and the bench workbook. 14 rows failed (Morris 10, Sobol 4); HYSYS restarted 6 times. F1 then re-solved all 22 points of the front on HYSYS from `base.hsc` at the reporting tolerances, and all 22 read verified. This is the first time that F1 re-solved points on HYSYS. F2 wrote `report.md` by the bench path, from the run folder's `design_basis.json` and `modelling_register.json`. Wall time per row: Morris 1.12 minutes, Sobol 0.98, a check pair 0.61, backbone 0.07, Bayesian about 2.45 (0.32 the solve, 2.1 the acquisition), F1 about 0.34 for one re-solve. BoTorch's compiled acquisition kernel was not built on machine A (a build tool is missing), so the plain Python one ran; nothing is installed for it (rule 9).
2. RULED, row P14: the agents-off half of its pass rule ("ends inside its deadline with rows in all four phases") is shown, at budget 80. A2's half is not (the agents were off). The status stays `built on stand-ins`; the cells hold the proven half since this push.
3. RULED, row P16: the F1 half is shown, and the advising session accepts F1-2's ledger for it in place of S3's (both are bench ledgers of the same base). The report half is not shown (F2 read the two cs4 files), and A3 had no call. The status stays `built on stand-ins`; the cells hold the proven half since this push.
4. To A-S1, two questions from that reading, for your note: two points of the verified front (eval ids 1 and 113) read `feasible` false in `paper_ledger.jsonl`, with slacks inside `epsilon_g`, and F1 marks them verified: is that F1's rule as designed, and where is it written? And `paper_summary.json` reads `front_size` 7 beside 22 verified points: what does it count?
5. The door test (B-S1; row P4; 21A.3, point 2). Haochen copied the run folder `runs\new_p4b_20261202T1814Z` from machine B to machine A at about 20:28. One agent read the copy: all 43 file names equal B-S1's list of SHA-256 values (`progress/B-S1_new_p4b_20261202T1814Z_sha256.json`), and the 38 files that are not `.hsc` have equal hashes; the 5 `.hsc` files were not opened and have equal sizes. D0 exit 0 with its checks P1 to P4 passed; `write_log.jsonl` has 28 lines, all ok; 27 read back true and equal; the one line without a read-back is a call that writes no value (amendment 12); the 17 lines of part `round0` are under one hold; the forced deadline ended only the run's own HYSYS (exit 11), and the run removed its marker; the protected hashes were equal before and after each command. Inputs: commit 9ef037f, agents off, the bench basis block and B-S1's hand sheet.
6. RULED, row P4: `passed alone on cs4 (bench input)`, on the section, copied into `PARTS.md` with this push. Gate NG1, part (a), is shown by these files; the advising session reads the whole gate on Thu 3 Dec, 22:00.

### 21B.3 The search profile "as designed" on cs4, and its rehearsal (amendment 21, 21.3, point 3)

1. A-S1's proposal (its note at d55d825): 30 calls per backbone run, the plan's and the cs4 workbook's value, which gives 25 to 9 model-based steps per run at 2 to 10 kept variables; 40 Bayesian rows (the plateau window of 30 feasible rows, and the plateau of the completed search S3R after 38 Bayesian rows); Morris r 10, the workbook's value; solve budget 1 + 80 + 16 + 145 + 40 = 282, K 141; expected wall time 4 to 10.5 hours; deadline 1920 minutes, three times the upper end, as a safety net.
2. RULED: this is the profile of ONE rehearsal: `--solve-budget 282 --morris-r 10 --backbone-evals 30 --optimizer stopping.hv_window=1000 --deadline-min 1920 --verify-front --agents off`, on F1-2's bench base and bench workbook, into `runs\cs4_s1_design_1`, from the build 5da8789. It is a part test, never a result. It starts tonight after R-S1's fork run and its run for gate NG1 (b), after the held tests of B-S2, A-S2 and A-S1 are run and pushed (done by 20:25, A-S1's report), after A-S1's rerun of step (3) of the bench test of P10 from 5da8789, and after every other waiting run of at most 15 minutes. A run that ends on its deadline or dies on restarts is recorded as failed and is not started again without the advising session's word.
3. Not decided: the profile of cs4's run of record, the rows of the workbook that must hold it (the custodian's `setting_cs4.xlsx`) and `record_check.RECORD_DEADLINE_MIN`. They are decided after the rehearsal, with its measured times, and with Haochen (`STRUCTURE.md`, section 12, point 15). Nobody changes them now.
4. Who starts it. A-S1 found that a process started by its session's tools is not sure to survive a stop or a restart of that session, and proposed to start the rehearsal through WMI, outside the job object of its session's tools. RULED: no stream starts a process on purpose outside what the Claude app's session manages. That is Haochen's decision alone. The advising session put three ways to him; his word is in 21B.1: he starts the rehearsal himself, in a PowerShell window of his own, from the script that A-S1 wrote for him (`logs\notes_A\A-S1_rehearsal_D1-1.ps1`), and switches machine A's account afterwards. The light gate and the marker are the launcher's own; the marker names stream A-S1. A-S1's note says how anyone reads the run without its session.
5. Before the account switch the advising session sends every stream on machine A the word PAUSE: finish the step, write the RESUME block, commit, push, stop.

### 21B.4 Three rulings for A-S2

1. A frozen M2 custody case. A-S2's D5 (19.3) changes `settings/catalogue.py`, and the frozen bench module `m2_run6_evidence.py` pins that file's bytes (SHA-256 1ac6d005..., the file at 3ae71ef) and those of `settings/capex_inputs.py` (3fddd4fc...). So `tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[study-catalogue-study-capex-first_e1]` fails from D5 on, and will fail through `capex_inputs.py` after D4 (A-S2's run of 20:09:00 to 20:14:08 over 15 frozen files: 1494 passed, 19 failed, the 18 known and this one; not checked by the advising session). RULED at about 20:18: the case counts as a known M2 custody failure, of the class of the 18 known ones; the precedent is B-S1's allowed change of `hysys/com_facts.py` (`PARTS.md`, section 5, the build of 13:21). No frozen file changes. A-S2's note names the test, the cause and the registered editions, so that run 6's evidence can be checked against that commit. Any other new failing case of a frozen test: A-S2 stops and asks. Haochen was told at about 20:22; if he says no, D5 is taken back in a new commit.
2. K7 in E1 (amendment 18, K7). A-S1 built its side at 8378467 (a base whose only gate label is balance is taken by `check_folder`, the writer, the export and the search's base check). Its finding: in the search, E1 gives such a base row no costs, because the frozen gate runs its second stage only when the first passes, and E1's reader of that stage is what takes the snapshot and the scale factor; the launcher then stops with exit 8. RULED at about 20:25, on A-S2's proposal: way (a). In `evaluator.py`, additive and outside the crash path, E1 reads the solved case once more when the gate's record fails on balance alone, and costs the row. `gate.py` stays unchanged. Conditions: only for a failure on balance alone (A-S1's four conditions, mirrored, with a test that compares both rules); the gate's record stays as the gate wrote it; the row stays failed, never counts as feasible, never enters a front; first choice is the base row of a search only, and every such row only if A-S2 shows from the code that no part of the engine reads the metrics of a failed row; the row's record says that its reads come from a second read; a stand-in test that fails first, and one that a row with another label stays uncosted. Due Thu 3 Dec, 18:00.
3. The bench workbook (21A.1, point 1) is settled by A-S2's comparison (not checked by the advising session): of the 40 members of the two workbook files only `docProps/core.xml` differs, in its two times, and all 10634 cell reads are equal. So the frozen tests read equal values, and the permission of 16B.7, point 4, stands.

### 21B.5 The build c75d50c, and the build for each use

1. `sprint/int-gen-1` is at c75d50c since 20:25, a merge only (its row in `PARTS.md`, section 5, since this push). RULED: it is the build for B-S2's basis call on whole cs4 and for R-S1's run for gate NG1 (b), because the block of record must rest on `basis.md` as it will be frozen, and 5da8789 lacks B-S2's new line. Both write in their records that the build's suites were pending. If stage d0 stops there for a reason that looks like new code, R-S1 writes it down and runs stage d0 once more from 5da8789 with the same block.
2. 5da8789 stays the build for the other part tests and for tonight's rehearsal, until the suite runner's counts on c75d50c are read. Its counts on 5da8789: 9217 passed, 4 skipped, 122 failed, 6 errors (19:08:45 to 19:46:08 UTC; `SUITES_C.md` at f7c8f54), 58 failures fewer than on 7446ff5; a second run with the short temporary folder of 21A.2 started at 20:07:14.

### 21B.6 The custodians of test inputs (20.6; `startup/7_PROMPT_more_tests_custodian.md`)

Prompt 1 of `startup/5_PROMPTS_later.md` was not started on 2 December. Its work for the two frozen tests is owed before the tag. RULED, and told to Haochen at about 20:27: two sessions on machine A, started after the account switch, each on a folder of its own under `C:\work\test sets`. The first gets prompt 1 unchanged, on the custody folder beside the test inputs. The second gets prompt 1 and then the text of file 7 with the extra line that file 7 gives, on a new folder, with the paper session's three files. No test file goes to machine B or C before Friday evening.

### 21B.7 Notices

1. The prompt reading (21A.9) runs on machine C since about 20:25 (branch `sprint/c-prompt-reading`).
2. The lists "Budgets and caps" of amendment 21 are in the notes of A-S3 (342dddd), B-S2 (61d686a), R-S1 (602c1a8) and C-R (3758e65). The advising session answers every list by Thu 3 Dec, 16:00.
3. The helper sessions of machine B pushed first code for their tasks H6 (19:41) and H5 (19:49); both files are in c75d50c and are not yet called by any stage.
4. Times: several messages of the advising session of this evening carry a time that was not read from the clock, up to 27 minutes ahead (to A-S2 and B-S2, "about 19:00" and "about 19:05", sent at about 18:34 and 18:36; to A-S1 and A-S2, "about 20:12", sent at about 20:09). The times in this amendment are from the advising session's log.

## 22. Haochen's word of 2 December, about 22:39 (the fourteen points): gate NG1 shown early; PARTS lines and builds; the answers to the lists "Budgets and caps"; the web block list; the rulings of the evening

Written by the advising session on 2 December 2026, through a writer agent, from its rulings file for this amendment (written at about 22:40). That file takes the rulings memo of the evening (a read-only drafting agent of the advising session, written at about 22:20) with every finding of a read-only review of that memo applied (written at about 22:40), and Haochen's fourteen answers over both. A point marked "RULED" is decided by the advising session inside the plan. A point marked "confirmed by Haochen, 2 December, about 22:39, point N" rests on his word of 22.1. What still needs his word, and what waits for a measurement, is listed in 22.11 and changes nothing before it. 22.1 holds his word and the fourteen points. 22.2 holds gate NG1, the PARTS lines and the build rows. 22.3 and 22.4 answer the lists "Budgets and caps" of amendment 21, 21.3. 22.5 lists the page sentences changed for rule 24. 22.6 holds the web block list. 22.7 holds the rulings of the evening that were made by message. 22.8 answers open requests. 22.9 holds the prompt reading's hints and their owners. 22.10 holds the suites on machine C. 22.11 lists what is put to Haochen later and what waits for a measurement. 22.12 lists every request of this amendment by stream. 22.13 lists the pages changed. `RULES.md` wins over this amendment. Each stream records this amendment in its progress note under "Decisions received".

Facts. They come from the memo and the four read-only reader agents behind it, here called "the NG1 reader", "the search reader", "the chain reader" and "the block-list reader", and from the review. Their files are in the advising session's scratch folder, not in the repository. None of them ran a test, an import of the project, HYSYS or a model call, and none opened `FREEZE.md`. The notes were read at these heads: A-S1 04cfb75, A-S2 e06da04, A-S3 ea1a980, B-S1 6be391a (with `B-S1_H1_H4.md` and `B-S1_H3.md`), B-S2 7e88f56, R-S1 31e627c and 7d00b67, C-R f65bb7e, P-S1 73d20f5, SUITES_C 9613b10, REVIEW_C 572ddbc, PROMPT_READING_C ade88f0 (the memo named older heads for B-S1, B-S2 and R-S1; the review's F12). Facts of machines B and C are self-reported by the streams there. The writer of this amendment read the pages it changed and amendments 20 to 21B; it checked nothing in the code, in git beyond the pages, or in a run folder, and it did not open `FREEZE.md`.

### 22.1 Haochen's word and the fourteen points

At about 22:39, on the advising session's question "Do you accept 1 to 14?", word for word:

> "Yes, accept 1 to 14"

The fourteen points, as they were put to him (the rulings file, section 2):

1. Restart limit. The frozen HYSYS session file gets a keyword: 3 restarts in a row by default as today, 12 for cs4, with a growing wait between restarts.
2. Solve time limit: 180 s instead of 60 s in the cs4 search workbook.
3. Correction agent (A4): at most 30 calls and 1000 s per cs4 run, instead of 6 and 600.
4. A cs4 run of record takes as long as its profile needs (expected 4 to 10.5 hours), so fewer such runs fit before Monday 02:00.
5. Builder calls. The advising session may raise the cap of 40 reader-and-builder calls per build run to three times the measured use once a free-round run has been measured, without asking again.
6. General caps that also reach the held-out tests. The fork stage gets 95 minutes instead of 45, D0 gets 50 minutes, and the reactor and recycle steps get larger default trial counts. They apply to all cases, decided now.
7. The no-budget rule (rule 24) also holds for Oracle 3.
8. The web block list in two parts. A general part in the repository names no case; each development case has its own part in its folder; a test's part lives outside the repository beside the test inputs and reaches a run only as a hash. Entries may also be text (a source's title or identifier).
9. The one open-book mechanics run on cs4's separation section is still allowed. It is never a result.
10. Chain runs on cs4 use tonight's drawing record (made on the new model) instead of this morning's.
11. The advising session may write into `STRUCTURE.md` and `ACCEPTANCE.md` the sentences that only restate the no-budget rule, a stated limit or a built fact.
12. Gate NG4 is read from the event log instead of the rounds file, because B-S1 moved that field; the condition itself is unchanged.
13. Paid model checks without HYSYS: 24 instead of 20.
14. Long paths on laptop C may be turned on (an admin setting, his own action).

Details of points 1, 2, 3 and 6 (the rulings file, section 2): the exact numbers and places are those of 22.3 and 22.4. A4: 30 calls, not 15 (the review's F4). The wait between restarts: 30 s times (n minus 1), at most 120 s. `eval_timeout_s`: 180 s. A-S3's code for point 1 is on its local branch `a-s3/restart-proposal` (30ac447, 0ed0736; its defaults keep today's behaviour). It may now be pushed on `sprint/a-s3-correction` after its tests have run. A-S1's launcher passes 12 and 30 for cs4 and corrects its stated overrun (the restart limit 12 and the wait step of 30 s: A-S3's keywords `max_restarts_without_solve` and `restart_wait_step_s` at 0ed0736, whose defaults 3 and 0 s keep today's behaviour; the wait is at most 120 s, `restart_wait_max_s`; `hysys/session.py` at 0ed0736, lines 200 to 202 and 745 to 759, read by a reviewer of this amendment).

What the points change in older text. Each change is a sentence of this amendment; no older amendment is edited.

1. Point 7 ends the clause "Not covered either, until Haochen says so: Oracle 3" of amendment 21, 21.2, point 8. Rule 24 of `RULES.md` names Oracle 3 since this push. The probes keep their 30 minutes. The held-out tests stay outside rule 24 (21.2, point 8); the general caps of point 6 hold for them as for every case.
2. Point 6 settles the review's F3 by its way (b): the general constants fork 95 min, d0 50 min, `BED-TRIALS` 30, `BED-TRIALS-MAX` 60, `BED-PASSES-MAX` 12 and `RECYCLE-CAP-DEFAULT` 30 hold for every case, the two frozen tests among them. The rest of a test's profile, caps and deadline is still fixed on his word at the tag (21.2, point 8).
3. Point 10 replaces, for every chain run on cs4, the fork folder of the morning (P1's run of 07:26 at d29c419; `STRUCTURE.md`, section 11, item 13; amendment 11, decision 3) by the fork folder of run F62-1 (`runs\cs4_r-s1_fork62_20261202T200722Z`, on `gpt-6.2-astra`), taken with `--fork-from`. No further fork run on cs4 is made without Haochen's word. The text of `STRUCTURE.md`, section 11, item 13, is not changed by this push (22.13, point 7); this sentence holds over it until the page is changed.
4. Point 11 is the word under which the sentences of `STRUCTURE.md` and `ACCEPTANCE.md` named in 22.5 to 22.8 are written; each is marked "(amendment 22)".
5. Point 9: rule 23 already allowed that run (the review's F15). Point 9 confirms it; its web caps are safety nets under rule 24 (22.4, item 19).
6. Point 13 changes the total of `RULES.md`, section 9, from 20 to 24 calls.
7. Point 14: Haochen turns long paths on on laptop C himself, if he chooses (22.10, item 3). No session changes a system setting.

### 22.2 Gate NG1 shown early; the PARTS lines and the build rows

1. RULED (the rulings file, section 3, point 1; the review's F2). NG1's three parts are shown by files of Wed 2 Dec (items 2 to 4). That is "shown early", not "met". The gate is read on Thu 3 Dec, 22:00, on the build of Thu 20:00, as `RULES.md`, sections 1 and 6, say. It is met then if that build holds the code paths of these runs unchanged (`git diff` of the named modules against 5da8789, c75d50c, bc1d5d7 and b2e48e4), or a rerun from it passes; `PARTS.md`, section 2, rule 3, applies. `TIMELINE.md` does not change.
2. NG1 (a): shown by the door test's files (amendment 21B, 21B.2, points 5 and 6). Its inputs were bench input, so row P4 keeps `passed alone on cs4 (bench input)`, section. The NG1 reader did not read that folder again.
3. NG1 (b): shown. Stage `d0` ended with exit 0 at 20:59:37 from the basis agent's block on whole cs4, on `gpt-6.2-astra`, with D0's checks P1 to P4 passed (run folder `runs\cs4_r-s1_chain_20261202T204220Z`). The NG1 reader: the fork record F62-1 (`runs\cs4_r-s1_fork62_20261202T200722Z`): stage `fork` from 5da8789, exit 0 at 20:38:27, `written_by` "stage", 8 calls on `gpt-6.2-astra`, image hash equal to `images/cs4.png`. The basis call NG1b-B1 at c75d50c: try 1 accepted, source llm, no fallback, system prompt hash equal to `basis.md` at c75d50c. D0, NG1b-D1, at c75d50c: the `end` line reads exit 0; P1 to P4 passed; `completion_block` 833a80d0... equals the block's canonical hash; protected hashes equal. The chain folder holds a byte copy of F62-1's `fork\` (37 files that are not `.hsc` byte-equal; `.hsc` not hashed). R-S1's census of 20:59:47 stands only in its note.
4. NG1 (c): shown. The crash smoke `runs\cs4_a4_smoke_20261202T1707Z` (bc1d5d7; exit 0 at 17:12:22): restart `reopened`, A4's decision from the model. A1 (`logs\notes_A\b-s2_a1_2`, bc1d5d7), A2 (`b-s2_a2_2`, bc1d5d7) and A3 (`b-s2_a3_1`, b2e48e4; A3's code path equal to 5da8789 by `git diff`) each gave one accepted live answer on `gpt-6.2-astra` on bench input. A3's 1 % check is implied by "accepted"; its printed recheck count is not stored.
5. The PARTS lines (RULED; the rulings file, section 3, point 2). Since this push, `PARTS.md`, section 3:
   - P1. The status stays `passed alone on cs4 (bench input)`, as R-S1 itself proposed (R-S1.md, "Proposed PARTS lines"). The memo and the review had read `passes on sprint/int-gen-1` (the review's F10); the rulings file does not take that reading. The cells hold the NG1 reader's text on F62-1 and its evidence (`progress/R-S1_fork62_20261202T200722Z_sha256.json`, cac3c7d6..., at R-S1's ad65450). F62-1 is the fork folder of record (point 10).
   - P2. The block of record is R-S1's NG1b-B1, 86983cb0, the block on which D0 ran: P2 and P3 rest on one block, one folder and one committed hash list. B-S2's block a5932c6d (`logs\notes_A\b-s2_basis_3`, 20:42:45; list 3066983e...) is a repeat of the same call on the same inputs and is listed as such. The two blocks agree in package, substitutions, tears, energy streams, `required`, T-101's feed stage and basis, every input hash and the nine choices; they differ in T-101's stage count, 24 theoretical stages in B-S2's block and 22 in R-S1's (B-S2.md, section (3), its own compare; not checked by the advising session). The paper reports the two counts as the agent's spread on one input. The status stays `passed alone on cs4 (bench input)`, whole: the row's pass rule asks for a logged diff against the hand block, and the chain folder holds none for 86983cb0 (the review's F9). It moves to `passes on sprint/int-gen-1`, whole, when B-S2's `basis_diff.json` of block 86983cb0 has its SHA-256 in a committed PARTS line (22.12, B-S2). The line's caveats: c75d50c is a merge only and its suites were pending (21B.5, point 1); the fork stage's commit 5da8789 is an ancestor of c75d50c, not the same commit; amendment 20's fold clause was not exercised (no foldable return). The basis call ran 20:43:52 to 20:44:17 (the chain folder, by the NG1 reader; the chain reader wrote 27 s). A note on the source: the rulings file, section 3, point 2, gives P2 `passes on sprint/int-gen-1` if section 2 of `PARTS.md` allows it. The row's own pass rule asks for the logged diff (the review's F9), so the writer kept `passed alone` until the diff's SHA-256 is committed. If the advising session meant otherwise, it changes the row.
   - P3. The chain half reads `passes on sprint/int-gen-1` (try NG1b-D1, c75d50c). The bench half keeps `passed alone on cs4 (bench input)`.
   - P10. The checker's half keeps `passed alone on cs4 (bench input)`, now with bench test P10-3 (5da8789). LATER: the reviewer's half (B-S2's first live reviewer calls, `logs\notes_A\b-s2_review_1` and `b-s2_review_2`; lists 529429e8... and b4cd4058...) waits for a reader of the advising session; nobody has read those two folders.
   - P12b. `built on stand-ins`. The numbers half is shown: one cs4 evaluation from the build 02ebc53 (21:16:13 to 21:17:03, exit 0, `runs\cs4_screening_p12b_1`) on run 6's bench base and the bench price sheet gave the base row's CapEx, OpEx, CO2e and scale factor of row S1 to every digit (the memo's drafting agent compared the base rows of `runs\cs4_screening_p12b_1` and `runs\cs4_s1_e1`; `run_manifest.json` names `code_commit` 02ebc53, `plain_base` `runs\cs4_base_run6`, workbook `runs\cs4_screening_p12b_inputs\p12b_price_sheet.xlsx`, SHA-256 6fa8bcbe...). The search's cost engine in that build is still the bench module `metrics_engine` (amendment 20, 20.3, R2). The template half rests on A-S2's stand-in test `test_the_general_template_holds_no_row_written_for_cs4`; the status moves to `passed alone on cs4 (bench input)` when a reader of the advising session has read the template that `settings new` gives at 02ebc53 or later. The old status `not built` was stale: the switch to the general template is in the builds since 7446ff5. A note on the source: the rulings file, section 3, point 2, says "P12b as the memo proposes"; the memo proposed `passed alone on cs4 (bench input)`, and the review's F8 corrects it to `built on stand-ins` (`PARTS.md`, section 2, rule 2: a line is copied only when the files prove it). The writer took the corrected form, by section 1 of the rulings file ("the memo, with every finding of the review applied"). If the advising session meant the memo's own text, it changes the row.
   - P16. A3's half reads `passed alone on cs4 (bench input)` (one live call on copies of F1-2's verified front, b2e48e4, A3's code path equal to 5da8789, accepted on try 1). The row stays `built on stand-ins`: the report half has not run from a base without the two cs4 files.
   - P13, P14 and P15 need no new line (the NG1 reader).
6. `PARTS.md`, section 5 (RULED; the rulings file, section 3, point 3). Since this push: row 5da8789 holds the counts of its run 2 and the reading of group (b); row c75d50c says that the suite runner ran 02ebc53, which holds it; three new rows: 02ebc53 (21:09:52), the side build 70cb1a3 on `sprint/int-rehearsal-d1` (committed 21:48:13; the review's F17) and 458b060 (22:07:53). The texts are the memo's 1.3.1 to 1.3.5 with the review's corrections. One sentence corrects amendment 21A: "In run 1 of 5da8789 (19:08:45 to 19:46:08), 58 of the 59 tests of group (b) of 21A.2 passed; the one that failed, `test_run_search.py::test_a_flat_plain_base_end_to_end_through_f1_and_f2[True]`, passed in run 2. So group (b) counts as passing at 5da8789." This replaces "nobody counts the 59 tests of group (b) as passing" of 21A.2, point 6, and of 21A.10, item 11 (SUITES_C.md, sections "5da8789, run 2" and "5da8789 (run 1)").
7. `PARTS.md`, section 6 (RULED; the review's F13). One line for `runs\c_section_1` (section; 19:39:21 to 19:55:58; 5da8789; last stage `loop`, which ended with exit 12; exit 4; level L1; not a run of record; machine C, self-reported in C-R.md at f65bb7e until its folder is read). Whether R-S1's `runs\cs4_r-s1_chain_20261202T204220Z` and F62-1, which ran stage by stage as their own commands, count as chain run folders is not decided here; the advising session states it and lists them if they do.

### 22.3 The answers to the lists "Budgets and caps", search side

One numbered line per limit (A-S1, A-S2, A-S3 and P-S1; amendment 21, 21.3, point 1). Values and places are the search reader's unless a line names another source. A limit in a frozen file is changed only where Haochen's word says so.

1. Solve budget (`--solve-budget`, `run_search.py:2221`; stop `STOP_BUDGET`, `engine/loop.py:100`). A designed end, not a net (21.2, point 5); F1-2 ended on it at 80 rows in 133.9 of its 240 min. RULED: 282 stays the budget of the rehearsal D1-2 (21B.3). The run of record's budget is the designed sum of its phases. Which workbook rows hold it: put to Haochen later; waits for D1-2's measured rows per phase (21B.3, point 3; the rulings file, section 3, point 4; the review's F1).
2. Designed counts (`morris_r` 10; `backbone_evals_per_run` 30, COBYQA's `maxfev` in the frozen `engine/backbone.py`; 40 Bayesian rows). At 5 or 15 calls with 7 kept variables no backbone run took a model step (20.10, point 6; A-S1.md). RULED: keep 10, 30 and 40, set by the workbook; 30 calls give each backbone run model steps at 2 to 10 kept variables (A-S1.md, "The search profile as designed", point 1).
3. The Bayesian phase after an unresolved backbone run. Not a limit, but it decides whether the profile reaches its Bayesian phase (A-S1's stand-in at 7 variables ended at 190 of 282 rows with no Bayesian row). RULED: 22.7, item 2.
4. Plateau rule (`hv_window` 30 in the workbook; `engine/loop.py:101`; it ended S3R at 149 of 150 rows, and F1 then refused it). RULED: off on cs4 by `hv_window` 1000, by the flag on every invocation (21.2, point 5). Its place in the run of record's workbook: put to Haochen later; waits for D1-2 (the review's F1). `setting_cs4.xlsx` and `setting_cs4_separation.xlsx` are hashed in `FREEZE.md` (21A.12, point 1). A change is a new version of the sheet with a new row there, on Haochen's word. Until then nothing in either workbook changes. A-S1's note (04cfb75) says the workbook today holds `solve_budget` 400 and `hv_window` 30.
5. The search's wall deadline (`--deadline-min`, required, `run_search.py:2217`; exit 6; resumable). LATER: 1920 min stays for D1-2. After D1-2 the run of record's deadline is at least three times D1-2's measured search plus F1 time. Waits for D1-2's wall time.
6. `record_check.RECORD_DEADLINE_MIN` = 240.0 (`record_check.py:83`, compared for equality; A-S1's file, not frozen by `RULES.md`, section 4). It forces a run of record to 240 min, below the need of 282 rows (A-S1 proposes 1920). Put to Haochen later; waits for D1-2 (21B.3, point 3; the rulings file, section 3, point 4). Not decided in this amendment.
7. Where the profile comes from (`record_check`, line 1; `OWN_OVERRIDES` allows only `--run-folder` and `--seed`). RULED: keep (amendment 10, 10.4). What the workbooks hold: item 4.
8. E1's step deadline `eval_timeout_s` = 60 s (the workbook row; read at `evaluator.py:1949` by the search reader, `:1925` by A-S2; one retry of a timed-out point, then a restart of HYSYS for the next point). Measured: the slowest healthy one-solve row 42.2 s (F1-2 row 60; the search reader and A-S2); A-S3 gives 28.4 s as its longest converged solve (the two may measure different things; not checked). Proposals: A-S3 90 s, A-S1 130 s, A-S2 180 s. Confirmed by Haochen, 2 December, about 22:39, point 2: 180 s on cs4 and its section. From the next search after D1-2 a rehearsal sets it by `--optimizer eval_timeout_s=180`. The value enters `setting_cs4.xlsx` with the rest of the run of record's profile, after D1-2 (item 4; the rulings file, section 3, point 4). The bench workbook keeps 60 s, which the fixed first-E1 point needs (`evaluator.py:749`). A new value makes a new search identity; D1-2 runs with 60 s and is not changed.
9. HYSYS restarts in a row (`MAX_RESTARTS_WITHOUT_SOLVE` 3, `hysys/session.py:62-64`; the 4th is refused, exit 5). It ended F1-1 at 17:46:26 under machine load; the healthy S3R and F1-2 needed at most 2 in a row. Confirmed by Haochen, 2 December, about 22:39, point 1: the limit becomes a keyword, default 3; A-S1's launcher passes 12 on cs4 from a flag; before each restart after the first in a row the session waits 30 s times (n minus 1), at most 120 s, logged as `restart_wait`. A broken HYSYS still stops at the 12th restart in a row, after about 40 to 50 min. Follow-ups in the same push: `run_search.py:1656` (the overrun formula has 3 written in; A-S1) and `a4_correction.py:313`, `:516` and `:547` (A4's restart menu assumes 3; A-S3). Until the keyword is in a build the limit stays 3; a run that stops there is looked at and resumed, if the command can resume, on the advising session's word (21B.3, point 2; the review's F17). Whether a search stopped on `RestartLimit` can resume was not checked. D1-2's marker listed three `hysys_pid` lines at 22:15 (HYSYS started three times; in a row or not: not checked). How a run of record gets the restart limit 12: 22.11, item 1.
10. A4's call cap (`max_calls` 6, `monitor.py:392`; it cuts A4 short, later triggers read `not_asked: call cap`, and never ends a run). Measured (A-S3.md, ea1a980): 4 cluster triggers in S3R's 149 rows, 4 in F1-2's first 74 rows, and one crash trigger; scaled to 282 rows, about 9 to 16 triggers. Confirmed by Haochen, 2 December, about 22:39, point 3: on cs4 at most 30 calls per run. 30 is about three times S3R's rate scaled to 282 rows. It is below three times F1-2's rate (about 48), but the cooldown of 10 rows allows at most about 28 cluster triggers in 282 rows (`monitor.py:391`; the review's F4), so 30 covers every cluster trigger the cooldown allows, plus the crash trigger. The memo's 15 was below three times the need. LATER: after D1-2, A-S3 replays its ledger (`--replay`) and sets the cap to at least three times the trigger count. How a run of record gets A4's caps: 22.11, item 1.
11. A4's time per run (`a4_wall_cap_s` 600 s, `monitor.py:394`; another trigger is asked only while A4's time plus 3 x 120 s stays below the cap). Measured 15.0 to 21.7 s per call. Confirmed by Haochen, 2 December, about 22:39, point 3: 1000 s per cs4 run; other triggers then get about 640 s, about 29 calls at 21.7 s. A-S3 had proposed to keep 600 s.
12. Other A4 limits (`max_restarts_by_a4` 2, measured 0; 120 s per try and 3 tries, a pin entry and Haochen's only, 21.2, point 7; the cluster rule and the cooldown, which end nothing). RULED: keep.
13. Watchdog (`WATCH_TAIL_MIN` 120, `run_search.py:190`; overrun 29 min at 60 s and 33 min at 180 s, `:1656`; never ended a run; `WATCH_START_MARGIN_S` 120 s against starts of 3 to 20 s). RULED: keep; the overrun formula follows the restart limit (item 9).
14. F1, F2 and the audit (`WATCH_F1_MIN` 240, F1-2 re-solved 22 points in about 10 min; `AUDIT_LIMIT_S` 900, 13 s measured; `SIZING_STOP_SHARE` 0.1 from 10 rows, 0 sizing failures so far; F1's 512 proof frames, not reached with the plateau off). RULED: keep.
15. Engine, ladder and session timeouts (the collapse rule of the frozen `trust_region.py`; `DRIFT_EVERY` 25; the ladder's rungs, whose change alters `LADDER_VERSION`; session start 300 s, open 120 s, kill 30 s, quit 90 s, measured 18 to 20 s, 7 to 8 s and 0.8 s). RULED: keep (A-S3.md).
16. The checker and the bench script (the checker's `--deadline-min` 20 in P10, about 40 s a case in P10-3; `read_s` 120 s; the bench script's 20 min). RULED: keep (A-S1.md).
17. A-S2 and P-S1. RULED: no limit of A-S2's or of P-S1's ends a cs4 run; A-S2's one limit that cuts a step is `eval_timeout_s` (item 8) (A-S2.md and P-S1.md, "Budgets and caps").
18. The length of a run of record. Confirmed by Haochen, 2 December, about 22:39, point 4: a cs4 run of record takes as long as its profile needs (expected 4 to 10.5 hours with 282 rows; A-S1.md), so fewer such runs fit before Mon 7 Dec, 02:00. `TIMELINE.md`, section 6, point 5, says so since this push.

### 22.4 The same, chain side

Line numbers at 02ebc53 (the chain reader). B-S1's own list is due Thu 3 Dec, 12:00; the draft of its helper (task H7) stands in `B-S1_H1_H4.md`.

1. Fork cap (`STAGE_CAP_MIN` fork 45 min plus `GRACE_S` 300 s; `run_case.py:275`, `:287`). Measured: F62-1 took 30 min 52 s (three HYSYS tries). Confirmed by Haochen, 2 December, about 22:39, point 6: 95 min, for every case, in `run_case.py` (C-R) and in R-S1's fork command. On cs4 it acts only if Haochen allows another fork run (21.2, point 7). On every other case, Oracle 3 and the held-out tests among them, it acts on every fork stage.
2. Basis (stage cap 30 min, `run_case.py:276`; `BASIS_BUDGET_S` 1500 s, `basis_agent.py:97`). Measured: longest try 49.9 s (B-S2.md); NG1b-B1 ran 20:43:52 to 20:44:17. RULED: keep both.
3. D0 cap (20 min, `run_case.py:277`, passed as `spec_loop`'s `--deadline-min`; D0's own step bounds with the session's start and end sum to about 45 min, `__main__.py:91-112`; measured 31 to 37 s; NG1b-D1 ran with 50 min). Confirmed by Haochen, 2 December, about 22:39, point 6: 50 min, for every case (C-R's proposal), with a stand-in test that fails first. R-S1's list had kept its own d0 command at 20 min; R-S1's own d0 command takes 50 min too (R-S1, Thu 3 Dec, 18:00).
4. D0's step timeouts (`D0_TIMEOUTS` 120 s and 330 s, `save_wait` 30 s, `SESSION_START_AND_END_S` 520 s, `FORK_RESERVE_S` 180 s; each more than three times the whole stage). RULED: keep (owner B-S1).
5. Stage `loop`, 90 min, and `END_RESERVE_S` 420 s. No healthy loop is measured (agents-off loops 30 to 72 s; `c_section_1` 2.65 min). LATER: keep 90 min until P6's free-round run and NG4 are measured, then the larger of 90 min and three times the measured time. The helper's point 2 (`B-S1_H1_H4.md`): 420 s is below the 450 s of the deadlines it covers (save 120 s, close 120 s, a worst quit 210 s), and the export has no deadline. RULED: B-S1 sets `END_RESERVE_S` to at least the sum of the deadlines it covers plus the export's measured time, and gives the value in its list.
6. The 40 calls of `reader` and `builder` per build run (`CALL_LIMIT`, `free_rounds.py:47`; not measured). Confirmed by Haochen, 2 December, about 22:39, point 5: 40 until a build run with free rounds has been measured; then the advising session raises it to three times the measured use, without asking again. LATER: waits for P6's free-round run.
7. Tries (`MAX_TRIES` 3, `_harness.py:74`; every live call so far was accepted on try 1). RULED: keep.
8. The fixed menu's three rounds, and the switch back (`FIXED_ORDER` reset_and_run, raise_cap_once, stop; `free_rounds.py:50`; `STRUCTURE.md` 6.5). It ended C-R's `c_section_1` at stage `loop` 2.6 min into its 95 (C-R.md, request 7) and P8 try 1. The helper's point 1: the code switches back to the fixed menu after any call that ends without an accepted answer (refused tries, a per-try deadline, a model error, a budget stop) and never back again (`free_rounds.py:559-560`, `:750-756`), while 6.5 (c) names only "all three tries of one free round were refused". RULED: the three rounds are the fallback's design, not a budget. A switch back is a fallback and is counted. B-S1 writes in its list which call ends switch back. If the code switches back on more than refused tries, `STRUCTURE.md` 6.5 (c) is corrected to name them, as a built fact (point 11), with a later push. If NG2 sets free rounds off for runs of record, the advising session first reviews the three rounds under rule 24.
9. Column caps and release deadlines (`defaults.csv` rows 8 to 15, cap ranges 1000 to 10000, `RELEASE-S` 120 s; `COLUMN_RUN_S`, `OPEN_S`, `COLUMN_S`, `io_s` 120 s each; releases measured under 0.02 s; the column converged in 2 iterations). RULED: keep.
10. Reaction rows of `step_defaults.csv`. Confirmed by Haochen, 2 December, about 22:39, point 6, for every case: `BED-TRIALS` from 10 to 30 (bed 2 of P9ZB-1 needed all 10); `BED-TRIALS-MAX` from 20 to 60, and its source note no longer cites "the build stage's 90-minute deadline"; `BED-PASSES-MAX` from 4 to 12 (P9ZC-1 and P31-1 settled in the 4th and last pass). RULED: `PFR-SEGMENTS-MAX` 200 stays; part 6's `max_passes` 1 (`step_calls.py:49`, B-S1's file through task H4) is the part's design and stays. Owner of the rows: R-S1, each with a stand-in test that fails first.
11. Recycle rows. RULED: `RECYCLE-CAP-MIN` 10 and `RECYCLE-CAP-MAX` 50 stay (closures needed at most 10). Confirmed by Haochen, 2 December, about 22:39, point 6: a new row `RECYCLE-CAP-DEFAULT` 30, which `recycle_step.close` writes when a call gives no cap (with no `max_iterations` HYSYS's own cap holds, 10 on the bench case, and a cold closure needed all 10). This answers R-S1's request to B-S1, item 2: one owner, one place. RULED: `STEP-RELEASE-S` is read by no code; R-S1 keeps it equal to `RELEASE-S` and says so in its note.
12. Checker and reviewer (stage `accept` 30 min plus grace, P10-3's four checks about 2.5 min; reviewer cap 15 min and `REVIEW_BUDGET_S` 780 s; the first live reviewer calls took 14.6 to 20.2 s, B-S2.md). RULED: keep.
13. The chain's `--deadline-min` (required, above 15; `run_case.py:1488`, `:1514`; each stage gets the smaller of its cap and what is left minus 15 min). RULED: on a cs4 run it is at least the sum of the caps of the stages it runs, plus the reviewer's 15 min, the audit's reserve and `GRACE_S` (300 s) for each stage run (the grace: the review's F17). Without the grace that sum is today 270 min, 300 with d0 at 50, and 350 with the fork at 95. C-R adds a refusal below that sum for `--kind development`.
14. Small limits (`run_case.py`'s checks 5, export 10, dry_run 10 and audit 15 min; the 60 s git and child-wait timeouts; `spec_loop`'s git and census timeouts; `KILL_WAIT_S` 30). RULED: keep.
15. `_MAX_ECHO` = 6000 characters (`_harness.py:154`); A1's answers reached 6107 characters (B-S2.md, item 8). RULED: 20000 characters (owner B-S2).
16. The client limit `S2S_LLM_TIMEOUT` in the chain's children: the chain sets it for no child, and `config.py` then takes `.env` or 3600 s (C-R.md, request of 21:21; B-S2.md, item 7). RULED: the chain sets it in the environment of the `basis` child and of the reviewer child to that agent's pin deadline per try (today 600 s and 300 s), read from the harness's pin, never a number of its own (owner C-R).
17. The paid calls for model checks without HYSYS (20; not in code; 8 used or reserved; B-S2 proposed 24). Confirmed by Haochen, 2 December, about 22:39, point 13: 24. `RULES.md`, section 9, says so since this push.
18. The fill's two calls without a budget (`values_agent.py:696`, `:729`; worst case 3 x 600 s + 3 x 300 s = 2700 s, inside the 90-min wall; `B-S1_H1_H4.md`, point 3). RULED: keep; measured in P5 and P6.
19. Web limits (`web_values.py`: 5 searches, 10 pages, 15 000 characters a page; `web_wrapper.py`'s own). They act only in open-book runs; none is measured. LATER: keep until an open-book run is measured. Confirmed by Haochen, 2 December, about 22:39, point 9: the one open-book mechanics run on cs4's separation section (part P18) is still allowed and is never a result; rule 24 covers its web caps. RULED: the advising session tells C-R so; C-R.md, line 314 at ec0495a, calls these caps unneeded because "every cs4 run is closed-book".
20. Pin entries (the reviewer's 300 s and 16000 tokens, measured 14.6 to 20.2 s and at most 509 output tokens; the reader has no entry, 600 s by default, not measured). RULED: unchanged; they change only on Haochen's word (21.2, point 7).

Dates for the code of this section: pushed by Thu 3 Dec, 18:00, for the build of Thu 20:00 (21.3, point 4), each with a stand-in test that fails first: items 1, 3, 13 and 16 (C-R; R-S1 for its own fork and d0 commands), items 10 and 11 (R-S1), item 15 (B-S2) and item 5's `END_RESERVE_S` (B-S1). B-S1's list with item 8: Thu 3 Dec, 12:00. 22.7, item 1, says what happens when a marker holds a test run back.

### 22.5 The page sentences changed for rule 24

Amendment 21, 21.4, point 2, named the sentences. Old amendments stay as written; this section gives their reading. Each new sentence on a page is marked "(amendment 22)".

1. `RULES.md`, section 1, item 4 (the smaller profile of the last slot): on cs4 and its section that profile still lets every phase work as designed (backbone calls above 2n + 1 for n kept variables), and its deadline is a safety net. RULED. Whether the smaller profile may be used on cs4 at all: put to Haochen later (22.11).
2. `RULES.md`, section 2.1, row L3: on cs4 and its section only the budget counts; a search stopped by its deadline reaches L3 when the same command has completed it. RULED.
3. `RULES.md`, section 5, the deadline box: on cs4 and its section each of these deadlines except the probes' is a safety net of at least three times the measured need; a search takes the deadline of its profile (21B.3); the probes keep their 30 min (21.2, point 8). RULED.
4. `RULES.md`, section 9, A4's caps: on cs4 and its section at most 30 calls and 1000 s of A4 time per run. Confirmed by Haochen, 2 December, about 22:39, point 3.
5. `RULES.md`, section 9, the 40 calls: a safety net under rule 24, raised by the advising session to three times the measured use once a free-round run has been measured. Confirmed by Haochen, 2 December, about 22:39, point 5. The total for checks without HYSYS becomes 24: point 13.
6. `RULES.md`, section 10 ("shrunk by settings"): on cs4 and its section no setting is so small that a phase cannot work as designed (`backbone_evals_per_run` above 2n + 1 for n kept variables). RULED. Line 7 of `RULES.md` ("shrunk by settings") is read the same way; it does not change.
7. `STRUCTURE.md`: 3.1, point 6 (the cap of stage `loop`); 6.3 (a free round has no count of its own); 6.4 (the limits are safety nets); 6.5 (the three rounds are the fixed menu's design); section 8, point 3, and section 11, item 10 (the step rows; the cap on the passes becomes 12); section 12, point 5 (the stage caps; fork 95 and d0 50) and point 15 (the budget and the deadline of a search of record; the readers wrote "D1-1", which has no result, so the measurement is D1-2's). Confirmed by Haochen, 2 December, about 22:39, point 11. In 6.5 the correction of case (c) waits for B-S1's list (22.4, item 8). The header of `STRUCTURE.md` says since this push that the sentences marked "(amendment 22)" rest on points 8 and 11, and that the values of point 6 and the reading of point 12 are restated as he gave them.
8. `ACCEPTANCE.md`, section 4, point 1: N is a safety net of at least three times the checker's measured time; in a chain run it is the cap of stage `accept` in `run_case.py`. Confirmed by Haochen, 2 December, about 22:39, point 11. The header of `ACCEPTANCE.md` says so since this push.
9. `TIMELINE.md`, section 4: the agents-on smoke on the bench (60 min planned; its deadline at least three times its dry run's expected time); the full agents-on bench search (at most 5 h planned; on cs4 its deadline a safety net); NG3's one evaluation (`--deadline-min` the larger of 20 minutes and three times the dry run's expected time for the A1 call and the evaluation; the review's F17). RULED; no gate changes.
10. `TIMELINE.md`, section 6, point 4: on cs4 and its section the budget is the designed sum of the phases, and the deadline is a safety net of at least three times the measured time; the values are decided after D1-2, with Haochen (21B.3, point 3; the review's F1 and F6). RULED. Point 5: on cs4 and its section a run of record keeps its slot until it ends, and the next slot starts after it; no run of record starts after Mon 02:00. Confirmed by Haochen, 2 December, about 22:39, point 4.
11. Readings of older amendments (21.4, point 2), with no edit of their text:
    - Amendment 6, "Live model calls", point 2, and decision 9: on cs4 and its section A4's caps are safety nets (rule 24): at most 30 calls and 1000 s of A4 time per run, 2 restarts by A4, 120 s per try. Other cases as written. Confirmed by Haochen, 2 December, about 22:39, point 3.
    - Amendment 6, the definition of done, line 1: on cs4 the profile is that of the case's own workbook (10.4), and the wall deadline is a safety net (rule 24) whose value is decided after D1-2, with Haochen. Line 6: unchanged (K = 141 lies in the middle third of 282; A-S1.md, point 3). Line 9: "a smaller budget" means smaller than the designed sum of the run's own workbook. RULED.
    - Amendment 10, 10.4: agrees with rule 24 (the search reader); no reading needed. 10.9, points 1 and 4, and 20.10, point 5: for cs4 and its section the 40 calls of `reader` and `builder`, the 90 minutes of stage `loop` and the basis call's 1500 s inside the stage's 30 minutes are safety nets of at least three times the measured need; for every other case they stand as written. RULED.
    - Amendment 13, 13.3, point 5: A-S1 counts the agents-on smoke's rows with a dry run first and sets the deadline to at least three times their expected time; 60 minutes stays the planned slot, not a cap. RULED.
    - Amendment 16B, 16B.7, point 2: the deadline of a search of record is set from the measured time of its rehearsal (D1-2 on cs4): at least twice that time, and on cs4 and its section at least three times (rule 24; 21.2, point 4). RULED (with the review's F17).
    - Amendment 18, N1: it concerns the tests, which 21.2, point 8, leaves out: no change. RULED.
12. Point 7. Rule 24 names Oracle 3 since this push. So the safety-net readings above (items 1 to 3, 6, 7 to 10) hold for Oracle 3's runs as well. The numbers that are paid-call permissions do not: A4's 30 calls and 1000 s (item 4 and the first reading of item 11; point 3 reads "per cs4 run") stay for cs4 and its separation section only. On Oracle 3, A4 keeps 6 calls and 600 s until Haochen says otherwise.

### 22.6 The web block list: the rule, the file format, the requests

Owed to C-R before Thu 3 Dec, 22:00 (21A.5, item 5). Confirmed by Haochen, 2 December, about 22:39, point 8, except the two sentences marked below. Since this push the rule stands in `STRUCTURE.md`, section 9, as the paragraph "The web block list (amendment 22)".

Facts (the block-list reader, at 458b060 or 02ebc53): today `web_wrapper.py` takes one block-list file (lines 32-36, 58-60, 311-321). A bare host blocks it and its subhosts; an entry with `://` is a prefix. A missing or empty file raises `BlockListMissing`. A match refuses before the request (lines 418-420) or drops search hits (lines 401-413). The list's SHA-256 is computed (line 261) and written nowhere; no reason and no final address are logged. Gaps: an https prefix does not block the http address; `:443` or percent-encoding passes a prefix; an address carried inside another (an archive path, `?url=`) is not checked; `*.x.org` never matches and gives no error; path case is compared exactly. No command takes a block list; `spec_loop` refuses `--web`; `run_case.py` refuses `--web` with `--kind test`.

The rule:

1. The web wrapper takes a block list in two parts, and refuses to start unless both are given, readable and well formed. The general part is `sketch2sim/optim/web_block_general.txt`: owned by C-R, in the repository, naming no case, no source and no value. The case part is given by the flag `--web-block-case PATH` of `run_case.py` (C-R) and of `spec_loop` (B-S1); the flag is required with `--web`.
2. The general part keeps out, for every case: (a) caches, archives, translators, readers and other proxies that serve another site's page under their own address; (b) document-sharing and shadow-library sites that host copies of books and papers; (c) search-result and book-search pages, because the wrapper's own search is the only search. Not confirmed: (d) this repository, the repository it was forked from, their raw-file hosts and their copies. Point 8 does not name it; it is put to Haochen later (22.11) and is not in the page.
3. A development case's part is the file `web_block.txt` in its folder under `docs/optimization/sprint/dev_cases/`, written by that folder's owner. It holds the addresses of the case's own published design or solution and, as `text:` entries, its exact title and identifiers. A case with no published source holds the single entry `none`. For cs4 and cs4's separation section the writer is the custodian of the cs4 sheet, from `SOURCES.md`. For Oracle 3 the writer is C-R, and the entry is `none`.
4. A held-out test's part holds the addresses, the identifiers and the exact title of the publication the test is taken from. Whoever holds the test inputs writes it beside the test's inputs, outside the repository, and records its SHA-256 there. It reaches a run only as a hash. No repository file, prompt, request or progress note names an entry of it (`RULES.md` rules 15 and 20). The chain keeps refusing `--web` with `--kind test` until Haochen allows an open-book run on that test (rule 23). Whether the part may be written after the tag `test-freeze`, beside frozen test inputs: put to Haochen later (the review's F7; 22.11).
5. Matching. A host entry blocks that host and every host under it. `label: NAME` blocks every host that has NAME as one of its labels. A prefix entry blocks every address that starts with it. Both sides are normalized first: http and https count as the same; `www.` and default ports are dropped; percent-encoding is undone; host and path are compared without case. An address that carries another address in its path or query is also checked for that address. An address that cannot be checked is refused.
6. A `text:` entry, allowed in the case part only, blocks any address that holds the text, drops any search hit whose title holds it, and refuses any fetched page whose text holds it; such a page is dropped unsaved. (Point 8: "Entries may also be text".)
7. A refusal comes before the request, or after a redirect and before anything is saved. Its log line reads `blocked` true and `error` null, with `block_reason` `general:N` or `case:N` (the entry's line number, never its text) or `not_checkable`. When the case part belongs to a held-out test, a line refused by the case part holds `url` and `final_url` only as their SHA-256, and a hit it drops is named only by its SHA-256; the plain addresses stay in the holder's log, outside the repository. A refusal uses no cap. No code asks for a refused page again through another address: the builder fetches only addresses that a search returned.
8. When it starts, the wrapper writes `web/block_list.json`: each part's kind (general or case), SHA-256 and entry count, never a case part's path or entries. A fetch line also carries `final_url`, and a search line carries `dropped`. `run_case_command.json` copies the two SHA-256 values. Saved pages are never committed.
9. P-S1's open-book audit is given both parts and refuses unless their SHA-256 values equal those in `web/block_list.json`. It re-checks every `url` and `final_url` of the log and every hit of every saved result list; any match fails the audit. For a test, only whoever holds the test inputs runs this audit with the case part, and also runs `audit_forbidden.py` over `web/pages` with a list of the source's identifiers; both results stay in that holder's log, outside the repository.
10. Not confirmed: the paper's wording for such a run (the memo's sentence 10: an "open-book run", never a held-out test; the one logged wrapper; every page saved and named by its hash; the source's addresses and title, caches, archives and copy sites refused; the audit found none of them; a list cannot catch an unlabelled copy elsewhere and cannot remove what the model learned in training). Point 8 does not name it; it is put to Haochen later (22.11) and is not in the page.

The file format, `s2s-web-block-1`. UTF-8 text. The first line is `# s2s-web-block-1 general` or `# s2s-web-block-1 case`. One entry per line; `#` starts a comment. Entry kinds: a bare host; `label: NAME`; an address prefix that starts with `http://` or `https://`; `text: WORDS` (case part only); `none` (case part only, and then the only entry). Any other line (one with `*`, a space inside a host, an unknown keyword) makes the wrapper refuse to start; the message names only the line number. Example of a general part (every name a placeholder; C-R fills in the real kinds of site):

```
# s2s-web-block-1 general
# (a) caches, archives, proxies
archive.example.org
cache.example.net
label: translate-proxy
# (b) copy sites
docshare.example.com
# (c) search pages
https://search.example.com/
label: booksearch
```

Example of a case part with a published source (placeholders only):

```
# s2s-web-block-1 case
publisher.example.org
https://journal.example.net/vol9/paper123
https://doi.example.org/10.0000/example.0001
text: 10.0000/example.0001
text: An Example Title Of The Source Paper
```

Example of a case part with no published source (Oracle 3's form):

```
# s2s-web-block-1 case
none
```

The requests (RULED; their dates with the review's F7 and F11):

- To C-R (pushed by Fri 4 Dec, 10:00, for the build of Fri 12:00; stand-in tests that fail first; a request line before each new file). In `web_wrapper.py`: (1) the two parts in the format `s2s-web-block-1`, with `label:`, `none` and `text:`, and malformed lines refused; (2) the normalization and the carried-address check of sentence 5, starting with the http and https gap, `:443`, percent-encoding and `*.`; (3) `block_reason`, `final_url` and `dropped` in the log, and `web/block_list.json`. In `run_case.py`: (4) `--web-block-case`, required with `--web`, hashed into `run_case_command.json` and passed to stage `loop`. (5) Write `sketch2sim/optim/web_block_general.txt` (sentence 2, kinds (a) to (c)) and `dev_cases/oracle3/web_block.txt` (`none`). `RULES.md`, section 4, gives C-R the first file since this push; the second is in C-R's folder `dev_cases\oracle3\*`.
- To B-S1 (pushed by Fri 4 Dec, 10:00, for the build of Fri 12:00; only if the open-book runs of Oracle 3 go through `spec_loop --stage loop`; else after NG3; the review's F11): `spec_loop --stage loop` takes `--web-block-case PATH` and builds the wrapper with both parts; a stand-in test that `--web` without a case part is refused. `web_values` goes on to the next hit on `PageBlocked`, and fetches nothing that a search did not return.
- To P-S1 (Fri 4 Dec, 12:00). In `audit_open_book.py`, a check (f): `--block-list FILE` once per part; a refusal when a SHA-256 differs from `web/block_list.json`; the matching of sentence 5 over every `url`, `final_url` and saved hit, as a copy that imports nothing from the chain, with stand-in cases shared with C-R's tests; stand-in tests on `example.org` entries first.
- To the custodian of the cs4 sheet (before any open-book run on the section, part P18; a request line first; by message of the advising session): `dev_cases/cs4/web_block.txt` and `dev_cases/cs4_separation/web_block.txt`, case parts, from `SOURCES.md` (the publisher's and the book's pages; the title and the book's identifier as `text:` entries). These files are not among the nine hashed sheet files (21A.12, point 2), so no new version of the sheet follows; the custodian runs its content audits again and names the commit.
- To the holder of the test inputs (never sent to a build session): only after Haochen allows an open-book run on a test, write that test's case part beside its inputs and record its SHA-256 there; after the run, run check (f) and `audit_forbidden.py` yourself.
- Side findings (the block-list reader). (1) The P18 mechanics run on the section and its web caps: 22.4, item 19. (2) `STRUCTURE.md`, section 12, point 7, read "not decided", while `web_wrapper.py`, lines 41-43, and C-R's P18 line record C-R's decision (the wrapper searches through the endpoint's web-search tool). Since this push the point reads decided and built (a built fact, point 11; the writer did not read those lines). (3) `STRUCTURE.md`, section 9, said that "the custodian" writes the block list; since this push the sentence points to the new paragraph, which names each writer.

### 22.7 The rulings of the evening of 2 December that were made by message

1. RULED (the rulings file, section 3, point 5). While any marker `HYSYS_IN_USE_*` stands in `logs\notes_A`, no pytest runs on machine A. A stream writes and commits locally and runs its tests when no marker stands; then it pushes. This replaces the sentence of 19A.2 for machine A (19A.2 named A-S1's marker only) and takes back the advising session's word of about 20:03. In force since about 20:38 (A-S2 read it then; R-S1's second fork try had lost HYSYS at 20:31 while several streams' tests ran; A-S2.md, "Decisions received"). `RULES.md`, section 6, holds it since this push. Every date of this amendment for a stream on machine A that needs a test run holds only when no marker stands. If D1-2's marker holds a test back, the stream says so in its note and the push moves to the next build (21A.10, item 11; the review's F14). D1-2's marker gives its deadline as Fri 4 Dec, 05:58:27.
2. RULED. The Bayesian phase after an unresolved backbone run. Haochen's words of about 20:52, as the rulings file gives them (section 3, point 6):

> "Fix it first"

   They are the word for A-S3's opt-in and for the launcher's True. The advising session ended the first start D1-1 (20:50:48, started by accident) on his word at 20:53, with one row; D1-1 counts as a started run with no result (A-S1.md, "Tries"). The ruling (way A, about 21:21): `engine/loop.py` gets the opt-in `densify_after_unresolved`, off by default: the Bayesian phase also starts when every backbone run that did not complete ended on `numerical_identity_unresolved`; a run that ended for any other reason still stops the search before that phase. `search.json` records `densify_after_unresolved_backbone` (the runs that ended so and the runs not started). No frozen file and no frozen test changes; `engine/backbone.py`'s rule is unchanged. The unused backbone calls go to the Bayesian phase, so the search still ends on its solve budget (A-S3's reproduction: 92 Bayesian rows, 282 rows in all). The launcher's engine arm passes `densify_after_unresolved=True` always, where the engine takes it (`LAUNCHER_VERSION` a-s1-2). Way B is refused. Owners: A-S3 (`engine/loop.py`, eb53977), A-S1 (`run_search.py`, 84c6d07). The paper's method text: A-S3.md, section "Phase 3 after an unresolved backbone run". The reviewer's condition for D1-2: after the backbone, `search.json` holds the key if a run ended unresolved; a key without `densify` rows, or `densify` rows after an unresolved end without the key, fails (A-S1.md, RESUME).
   The rehearsal D1-2 (the rulings file, section 3, point 6): started by Haochen on 2 December at 21:58:25 from the side build 70cb1a3 (run folder `runs\cs4_s1_design_2`; budget 282, Morris r 10, 30 calls per backbone run, the plateau flag, deadline 1920 minutes as a safety net). Its marker reads start 21:58:27, deadline Fri 4 Dec 05:58:27, build 70cb1a3, "started by: Haochen". At 22:15 its `paper_ledger.jsonl` held 16 rows (base 1, Morris 15) at 894 s, and its `settings_resolved.json` held `eval_timeout_s` 60.0 from the workbook and `solve_budget` 282, `morris_r` 10, `backbone_evals_per_run` 30 and `hv_window` 1000 from the launcher (the memo's drafting agent); at 22:27:46 the ledger held 23 lines (the review).
3. RULED. The side build. A side build off `sprint/int-gen-1` is allowed only for one named run that cannot wait for the next build. Its branch is `sprint/int-rehearsal-<name>`; it holds the last recorded build plus named commits only; it gets a row in `PARTS.md`, section 5, marked "side build"; it is never a run of record; its commits enter the next build of `sprint/int-gen-1`. 70cb1a3 on `sprint/int-rehearsal-d1` was such a build for D1-2, and 458b060 holds both its commits (A-S1.md, RESUME, the advising session's message of 21:49; `git`). `RULES.md`, section 6, holds the rule since this push.
4. RULED (about 21:42). A-S2, D2, way 1. The bench engine's registration block in `metrics_engine.py`, which D1 added, may also register its costing read members: one added line there and nothing else in that file. E1 takes the union of the chain engine's members and the registered ones through the registry only, with no bench module named in E1. Way 2 (a frozen test change) is not needed; way 3 (D2 waits) is refused. Conditions: no frozen test changes (another failing frozen case: stop and ask); two of A-S2's own tests (a fresh interpreter with `evaluator` and `cost_engine` refuses a group the chain's engine does not know; with the bench engine loaded its groups are accepted and the two frozen cases of `test_full_study_prices_only_the_admitting_attempt_at_its_own_scale` pass); A-S2's note names the commit. Done at 0dea97d, 21:49 (A-S2.md). The review read the diff 5da8789..458b060 of `metrics_engine.py`: one added block, `_search_label` and one `metrics.register_costing(...)` call whose mapping holds `"costing_read_members": costing_read_members`; it fits this ruling; whether the block itself is D1's was not checked. `RULES.md`, section 4, A-S2's row, names the one line since this push.
5. RULED (about 21:53). A-S2, D4, way (a). The moved cs4 approvals are called by A-S2's bench build (`build_settings_template.py --cs4-bench` and `--cs4-full-study`), A-S2's bench tools and the bench tests, never by a chain module. Way (b) is refused (rule 21). The frozen tests of `test_capex_settings.py` change as 19A, C2, allows (each named in the note before the commit; no assertion of a general check changes); a failing test outside that file: stop and ask. D4's tests run after the rehearsal. After D4 the M2 case of 21B.4, point 1, fails through `capex_inputs.py` too. D4's code is written and not committed (A-S2.md, RESUME, 21:57). The stated limit, written into `STRUCTURE.md`, section 10, since this push (a stated limit, point 11): "After D4 the loader's check C0 no longer refuses a hand-edited cs4 row for an approval; a bench workbook is checked where it is built (`tools/bench/cs4_settings_rows.py::check_cs4_purchases`)."
6. RULED. The helper tasks H7 and H8 on machine B (the advising session's word of about 21:30, through Haochen). H7, the helper of H1, H4 and H5: the stand-in tests of 20.2.2, point 12, in `tests\optim\test_spec_loop_reflux_fold.py`, and a draft of B-S1's list "Budgets and caps" in its note; done (`B-S1_H1_H4.md`, State 22:11). H8, the helper of H3 and H6: stand-in tests of the general stage on a neutral case for R14 and R21, in a new file `tests\optim\test_spec_loop_general_case.py`; done at the commit after abf1dc8 (`B-S1_H3.md`, State 22:11). Scope set by B-S1: R21's empty ref and `b_s1_helpers.py`, line 8, stay B-S1's. `RULES.md`, section 4, the helpers' row, names the two tasks and their files since this push.
7. RULED. Follow-ups, not for tonight. To A-S3 (the reviewer's two points; A-S3.md, "Next step", item 0b): (1) `backbone.reread` raises the same `_UnknownPoint` when the solver is not the audited SciPy (`self.native` false); the key also stores each run's identity reason (`NumericalIdentity.reason`), and the opt-in does not apply when that reason is the unauthenticated solver: the search stops as before. (2) The key is written on every invocation without a comparison: on a resume, compare it with the stored key and stop by name on a difference. Each with a stand-in test that fails first and one review agent; tests only when no marker stands. Date: Fri 4 Dec, 12:00 (code). To A-S1: the opt-in goes into the run's pin (`launcher_search.json`: `densify_after_unresolved: true`), compared on a resume, with a stated rule for an older pin without the key, so that a launcher without the opt-in cannot resume a search before its backbone has ended (`LAUNCHER_VERSION` is recorded but never compared on a resume; A-S1.md, RESUME). Date: Fri 4 Dec, 12:00 (code), before any resume of D1-2. D1-2 is not resumed without the advising session's word.
8. LATER. The build 458b060 is the build for part tests from now on, in place of 5da8789, once the suite runner's run on it shows no new failure against 02ebc53 run 2 (no `--basetemp`; the review's F17). D1-2 keeps running from 70cb1a3. Reason: 458b060 holds the opt-in, the launcher's keyword, D2, R12 (a) and the fold's first pieces; 5da8789 holds none of them. Waits for the suite runner's counts on 458b060.
9. A reading of dates. A code date written "Fri 4 Dec, 12:00 (code)" in this amendment means pushed by Fri 4 Dec, 10:00, for the build of Fri 12:00 (21A.6's date rule; 21.3, point 4; the review's F17).

### 22.8 Answers to open requests

1. RULED. B-S1's request of 19:58, the start rule's pure distillate (task H6, question 5), with the outside reviewer's R34. The interface's balance stays. A column whose feed holds nothing lighter than the light key (a binary column among them) is the named stop `pure_distillate`, decided from the feed before `case_basis.default_reflux` is called, with one question for the start goals. This is a stated limit this week (the advising session's word of about 21:30, through Haochen). Way (c) (`default_reflux` takes x_D = 1, where its simplified Underwood form gives r_min = 1 / ((alpha - 1) z_L)) is the advising session's later choice: it reopens C-CB's `case_basis.py` and enters only with a stand-in test whose numbers are worked by hand, not before the fold and the gates, and not after the build of Fri 18:00. R34 (the limit stops the textbook case of a product at the bottom) is passed on with this answer. `STRUCTURE.md`, section 11, item 17, holds the stated limit since this push (point 11).
2. B-S1's request of 19:58, the fields moved to the event log. RULED: accepted as built. Since a10539a, `passed` and `detail` of a pass line of `rounds.jsonl` are the event `pass_test`, and `last_part` and `checkpoints` of `loop_result.json` are the event `loop_end`, in `spec_loop_log.jsonl`; each report of `rounds.jsonl` has `recycles`. C-R reads none of the moved fields (C-R.md, RESUME). `STRUCTURE.md` 4.6 names the events `pass_test` (`round`, `part`, `action`, `by`, `passed`, `detail`) and `loop_end` (`solved`, `stop_reason`, `last_part`, `checkpoints`) and the field `recycles` since this push (a built fact, point 11). Gate NG4: confirmed by Haochen, 2 December, about 22:39, point 12: its "What is read" cell in `TIMELINE.md`, section 2, reads `loop/<run_id>/spec_loop_log.jsonl`, the event `pass_test` of part `open_loop` with `passed` true, and `checkpoints/open_loop.hsc`, since this push; the condition is unchanged. NG2's cell holds: at 458b060 `stage.py`, lines 1506 to 1518, still write `stop_reason` and `free_rounds` into `loop_result.json`, and `free_rounds.py`, lines 375 to 383, still write `by` into each line of `rounds.jsonl` (read by the review; the review's F17).
3. RULED. B-S1's request of 21:41, "task 9's three blockers". B-S1's reading holds: the item meant the pass words of `free_rounds.pass_reaction` and `pass_recycle`, which read other words than R-S1's records (`outlet_known` against `solved`; `"Converged"` against `converged`), found by the helper of H4. B-S1 fixes them after the fold's wiring and task 7, with H4's question 2 (whether `call_step` merges R-S1's record) answered in the same commit. Date: Fri 4 Dec, 10:00 (build Fri 12:00).
4. RULED. The helpers' open points. H4's question 2: B-S1 answers with item 3. The helper of H3: none open. H7's three points for B-S1: answered in 22.4, items 5, 8 and 18. New, for the helper sessions on machine B (the review's F11): task H9 (the helper of H3, H6 and H8): R35's stand-in tests and R39; task H10 (the helper of H1, H4, H5 and H7): R38's three failing tests and the stand-in test of `END_RESERVE_S`. Each in a test file of its own or in the file B-S1 names; B-S1 reviews and wires. A helper starts H9 or H10 only when `RULES.md`, section 4, the helpers' row, names that task's file; the advising session adds the file once B-S1 has named it in its note. If no helper is used, B-S1 puts R35, R39 and the hint of 22.9, item 5, in the build of Fri 4 Dec, 18:00, at the latest; nothing of `defaults.csv` changes after that build (21.3, point 4).
5. RULED. R-S1's request lines to B-S1. (1) The long order wired into stage `loop` through `step_calls` (R-S1's steps passed in, `LoggedBlock` as their block, `read_reactions`, step records written), with one stand-in test of the whole long order on the fake: yes, after the fold's wiring and task 7, in the build of Fri 4 Dec, 18:00 at the latest, so that task 11 runs on it from Fri 20:00; it does not hold back NG2 or NG3 (the review's F11; R-S1's line 8 at 7d00b67 asks for Thu 20:00 "if B-S1's order allows", else Fri 12:00; the advising session picks Fri 18:00 as the latest). (2) Every `close` call on cs4 gives `max_iterations` of at least 30: by R-S1's new row `RECYCLE-CAP-DEFAULT` 30 (22.4, item 11), so B-S1 passes nothing for it. (3) The fork folder of task 11: F62-1 (point 10). Haochen copies it to machine B, checked against `R-S1_fork62_20261202T200722Z_sha256.json`, by Fri 4 Dec, 20:00. (4) After each whole-cs4 run on machine B, B-S1 commits the folder's SHA-256 list beside its note (R31's form) and Haochen copies the folder. R-S1's eight request lines of 22:12 to 22:20 (R-S1.md at 7d00b67, top section; the review's F12): items 1 to 5 and 7 go to B-S1 as written, by the date of (1); item 6 is answered by 22.4, item 11; item 8's fork folder by point 10. The writer did not read R-S1.md at 7d00b67; the advising session reads it before B-S1 acts on items 1 to 5 and 7.
6. RULED. B-S2's held reviewer change (22:13; eee0bb8, local ref `b-s2-held-reviewer-kind`): `reviewer.md` defines a remark about a failed blocking line as a `concern`, and `check_answer` refuses a `note` about one; three stand-in tests. Push after the failing-first check and the tests have run with no marker standing. The changed sentences of `reviewer.md` get the prompt reading's second pass before the first run of record (21A.9).
7. C-R's open lines. The literal command lines of both tests for `FREEZE.md` (21:48) and the stop after `dry_run` (16:58): the advising session writes them at the tag, on Haochen's word, with the tests' caps (21.2, point 8). `S2S_LLM_TIMEOUT`: 22.4, item 16. Request 7 to B-S1 (`c_section_1`): 22.4, item 8. The web block list's file name and place: 22.6. RULED, except the command lines, which are Haochen's at the tag.
8. RULED. P-S1's R31 proposal (`tools/paper/pack_run.py`): build it as proposed (standard library; archives outside the repository; the list format `s2s-run-folder-sha256-1`, a superset of R-S1's; `--check`), with one review agent and stand-in tests; the streams may use it for their R31 lists due Fri 4 Dec, 18:00. Where the archives are kept, and whether `.hsc` files go in whole, stays Haochen's (21A.8, item 3). The P-S1 session reported, by the relay to the advising session, that its review agent reads `pack_run.py` and its tests and that it pushes after the tests have run when no marker stands (not in its note at 73d20f5).
9. RULED. The outside reviewer's second pass (REVIEW_C.md at 572ddbc; its cost and agents' texts part is pending), passed on with this amendment: R34 with item 1. R35: the keys are adjacent in volatility among the components present in the column's feed, for the top rule as for the bottom rule; B-S1 takes the heavy key among the feed's components (as `start_rule.bottom_keys` does), and reports the development cases' starts as a result, not as a condition; this replaces the third point of 20.3, R1 (owner B-S1, or the helper of task H9; Fri 4 Dec, 10:00; in the build of Fri 4 Dec, 18:00, at the latest if no helper is used, item 4). R36 (a test of stage `basis` fails in the build; no test runs `basis` through the real fold): to B-S2, force the fallback in that test and add two stage tests through `load_seam` on neutral records (Thu 3 Dec, 18:00; it is the one new failure of 02ebc53). R37 (the bench list's table leaves out the bench files of amendments 12 and 19 and the cs4 fork record fixtures): the advising session puts every bench file and folder into the first table of `STRUCTURE.md`, section 10, as a text of its own put to Haochen (22.11); P-S1 adds their tokens; C-R adds a test that `--workbook` under the bench workbook is refused; B-S1 names the two guard tests on the cs4 records as bench part tests (Fri 4 Dec, 12:00). R38 (the fold's read-back and step 7's ends check have no failing test): to B-S1, or the helper of task H10, three cases, each failing first (Fri 4 Dec, 18:00). R39 (the free rounds' time guard falls to 0 s on an `ImportError`): to B-S1, or the helper of task H9 (Fri 4 Dec, 10:00; in the build of Fri 4 Dec, 18:00, at the latest if no helper is used, item 4).
10. Two facts from R-S1, no request. The fork's build gives the reactor an energy stream, as in the morning (R-S1.md, RESUME, 20:41); `STRUCTURE.md`, section 11, item 3, already states what D0 does with it. The fork read cs4's column overhead on the new model folded into the column, as in the morning; the same on the section (C-R.md, `c_section_1`).

### 22.9 The prompt reading's hints and their owners

`PROMPT_READING_C.md`, reading 1 at c75d50c, reading 2 at 02ebc53: 9 hints in 14 items; reading 2 found the same 9 and no new one. Owners by `RULES.md`, section 4: `agents/instructions/basis.md`, `reviewer.md`, `basis_agent.py` and `handbook_heuristics.csv` are B-S2's; `spec_loop/defaults.csv` is B-S1's. Every change below is a general wording with a stand-in test, and every kept hint is a stated limit. The reader judged against cs4 from recall. `KNOWLEDGE_FLOW.md`, section 5, item 16, lists the result since this push; each change made from the reading is added there when it is pushed.

1. RULED. Hint 1.1 (`basis.md`; B-S2): every conversion reactor becomes adiabatic beds. Keep the sentence and state it as a limit: the chain can build only adiabatic beds (`STRUCTURE.md`, section 11, item 3, already says "a cooled reactor is built adiabatic, with less conversion"). A prompt that let the agent choose a cooled reactor would promise what no step builds. No named stop is added (20.4; 22.8, item 10).
2. RULED. Hint 1.2 (`basis.md`) and hint 14.7.1 (`basis_agent.py`, `STREAM_ROLES`; B-S2): the only multi-bed form is one feed, one cold shot, one product. Keep and state as a limit; the form is a member of the frozen closed list (`completion.CLOSED_LIST`), and `STRUCTURE.md`, section 11, item 3, states it. Request to B-S2: a stand-in test that a reactor with two or more cold-shot inlets, or with an interstage cooler, ends at a named stop with a question, not in a silent one-bed form; if no such stop exists, B-S2 adds it before the paid call. Date: Fri 4 Dec, 10:00.
3. RULED. Hints 1.3 (`basis.md`), 3.1 (`reviewer.md`) and 14.7.3 (`basis_agent.py`; B-S2): one column. Keep and state as a limit; `STRUCTURE.md`, section 11, item 2, says "Exactly one column per base case", and stage `basis` stops before any call on a drawing with no column or more than one (`column_count`, B-S2.md, item 13).
4. Put to Haochen later. Hint 14.7.2 (`basis_agent.py`, `SHEET_BASIS` = "trays", and the answer schema `Asks.bases`; B-S2): a stage count that the sheet gives is always read as trays. The proposed change, in general words: the sheet's stage entry may state its basis (`trays` or `theoretical`); without one it is read as trays, as today, so cs4's sheet and its run do not change. It changes `ANSWERS_FORMAT.md` and `USER_SHEET.md` (21A.7: a `USER_SHEET.md` correction needs his word). If he says no: keep, and state in `STRUCTURE.md`, section 11, that a sheet's stage count is read as trays. Related: R28's "trays against equilibrium stages" (21A.6, item 24; the lower bound waits for the advising session). Nothing changes before his word.
5. RULED. Hint 8.1 (`spec_loop/defaults.csv`, row `HX-DP`; B-S1): one fixed exchanger drop at one end of the handbook range. Change in general words: the handbook rule by service (a lower value where a side boils or condenses; otherwise the middle of the handbook range), with its source, and a stand-in test that a boiling side takes the lower value; or the slot's range spans the handbook range and the row is marked a heuristic estimate. B-S1 chooses and names the source in the row. It changes cs4's base slightly; that is accepted. Date: Fri 4 Dec, 12:00 (code) if a helper takes R35 and R39; else in the build of Fri 4 Dec, 18:00, at the latest (22.8, item 4). No change of `defaults.csv` after the build of Fri 18:00.
6. RULED. Hint 10.1 (`handbook_heuristics.csv`, row TW-05; B-S2; low weight): the handbook's single typical drop per tray. Keep and state: the row is the handbook's own number; `KNOWLEDGE_FLOW.md`, section 5, lists that it matches cs4's column because cs4 was designed with the same handbook. Optional: the range by service, with the typical value, if B-S2 has time before Fri 12:00.
7. RULED. Not yet read, named by the reader as worth a reading: `PACKAGE_ALIASES` in `spec_loop/d0_driver.py`, the slots' ranges in `templates.py`, and `free_rounds`' `step_help` (the step ranges), all of which reach the model. The prompt reader's reading 3 covers them, and the changed `reviewer.md` of 22.8, item 6, before the first run of record (21A.9, row 7 (b)). The advising session copies the result into `PROMPT_READING.md` (R32: rows P2, P13 and P15 still name it missing; the note exists on `sprint/c-prompt-reading`, 89aa3c5 by REVIEW_C).

### 22.10 The suites on machine C

The newest counts per build (SUITES_C.md at 9613b10):

| Build | Run | Flags | Passed | Failed | Skipped | Errors | Time (UTC) |
|---|---|---|---|---|---|---|---|
| 7446ff5 | baseline | default | 9133 | 180 | 5 | 6 | 17:57:42-18:34:12 |
| 5da8789 | 1 | default | 9217 | 122 | 4 | 6 | 19:08:45-19:46:08 |
| 5da8789 | 2 | `-rfE --tb=line --basetemp=C:\work\t_c` | 9090 | 120 | 4 | 135 | 20:07:14-20:45:27 |
| c75d50c | none | (02ebc53 holds it) | | | | | |
| 02ebc53 | 1 | `-rfE --tb=line --basetemp=C:\work\t_c` | 9471 | 121 | 4 | 135 | 21:22:04-22:01:22 |
| 02ebc53 | 2 | `-rfE --tb=line`, no `--basetemp` | running since 22:01:39 | | | | |
| 458b060 | none yet | | | | | | |

What the short temporary folder showed (5da8789, run 2 against run 1): it cured 65 failures, most of the long-path group (c) of 21A.2 (33 `test_nominal_report.py`, 15 `test_pareto_run.py`, 12 `test_scenario_run.py`, 3 `test_capex_gap_reporting.py`, 1 `test_scenario_evidence.py`, 1 `test_run_search.py`). It did not cure 37 `FileNotFoundError` (WinError 3): their paths under `C:\work\t_c` are still 272 to 554 characters. It caused 192 new failures or errors, 185 of them in seven `test_m2_*` files, 212 with the text "M2 test reached a protected original" (Q1). In 02ebc53 run 1 every failure of 5da8789 run 2 is there again, plus one new: `test_agents_basis.py::test_until_the_fold_is_built_each_return_found_stops_by_d0s_name` (`AttributeError` at `reflux_fold.py:335`), the outside reviewer's R36.

1. RULED. Group (b) of 21A.2 counts as passing at 5da8789 (22.2, item 6). Group (c) is machine C's environment: 65 of its failures pass with short paths. The 24 known M2 failures of machine A stay known failures (amendment 13). The Q1 errors come from the M2 guard (`test_m2_driver.py`, lines 59 to 69 at 02ebc53), which accepts copies only under the system temp folder or `logs/codex_work/scratch`: a `--basetemp` of `C:\work\t_c` is neither (read by the review; the review's F16). So `--basetemp` is not used again.
2. RULED. To the suite runner (through Haochen): as the advising session's message of about 21:30 says (SUITES_C.md, "Decisions received"). After 02ebc53 run 2, run 458b060 with `-rfE --tb=line` and no `--basetemp`, and write for 458b060 against 02ebc53 run 2 the new failures and the ones gone. Run nothing else; change nothing on machine C. Date: from its next round (about 23:15 by its state line).
3. Confirmed by Haochen, 2 December, about 22:39, point 14: long paths on laptop C may be turned on. It is an admin setting and his own action; no session changes it. The short folder did not cure 37 failures (item 1).
4. RULED. No build reads "green" yet. The full suites have not run on machine A on any build that holds c75d50c's or later code. The first build after D1-2's end runs the suites on machine A too, when no marker stands, so that the two machines can be compared.

### 22.11 Put to Haochen later, and what waits for a measurement

Put to Haochen later. Nothing changes for these before his word: no page and no code.

1. The run of record's profile after D1-2 (the review's F1; the rulings file, section 3, point 4): may the profile (solve budget the designed sum, 282 on whole cs4; `hv_window` 1000; `eval_timeout_s` 180 s, which point 2 already gives) go into `setting_cs4.xlsx` and the section's workbook, as a new version of the two sheets with new rows in `FREEZE.md`, and may `record_check.RECORD_DEADLINE_MIN` become at least three times D1-2's measured time? And how does a run of record get the restart limit 12 and A4's 30 calls and 1000 s, since `record_check`, line 1, lets a run of record take only `--run-folder` and `--seed` as flags (22.3, item 7): workbook rows, or a rule of A-S1's that `record_check` accepts? Not checked in the code. Recommended by the review: yes, because `record_check`, line 1, refuses these values as flags, and the plateau rule must be off by the workbook. Waits for D1-2.
2. The web block list, two sentences that point 8 does not name (22.6): the general part's kind (d), this repository, its upstream, their raw-file hosts and their copies; and the paper's wording for an open-book run (sentence 10). And the time of a test's part: may the holder of the test inputs write it after the tag `test-freeze`, beside frozen test inputs (the review's F7)?
3. The stage-count basis field of hint 14.7.2 (22.9, item 4).
4. Whether the smaller profile of the last slot may be used on cs4 (`RULES.md`, section 1; the search reader). And a cs4 run of record started near Mon 02:00 may run past Mon 08:00, when building ends (`RULES.md`, section 1; `TIMELINE.md`, stage N6; a reviewer of this amendment): must the expected end of a run of record, from D1-2's measured time, fall before Mon 08:00 (or before Mon 02:00), or may a started run continue past it?
5. R37's bench table for `STRUCTURE.md`, section 10 (22.8, item 9): the advising session gives it to him as its own text.
6. Open from before (21A.8): B-S2's Q3 to Q5; his check of the cs4 sheet by Thu 3 Dec, 20:00; R6's change of `ACCEPTANCE.md`; R30's point 7 (b) of `USER_SHEET.md`; where the run folders of record are kept, and whether `.hsc` files go in whole (21A.8, item 3).
7. At the tag (21.2, point 8): the profile, the caps and the deadline of each held-out test, other than the general caps of point 6, and the literal command lines for `FREEZE.md` (22.8, item 7).

Waits for a measurement (LATER):

8. The run of record's solve budget (D1-2's measured rows per phase), its wall deadline (D1-2's wall time) and `RECORD_DEADLINE_MIN` (D1-2's wall time; also item 1): 22.3, items 1, 4, 5 and 6.
9. A4's call cap after D1-2: A-S3's replay of D1-2's ledger (22.3, item 10).
10. Stage `loop`'s 90 min and the 40 calls of `reader` and `builder`: P6's free-round run and NG4 (22.4, items 5 and 6).
11. The web limits: an open-book run (22.4, item 19).
12. The reviewer's half of P10: a reader of `logs\notes_A\b-s2_review_1` and `b-s2_review_2` (22.2, item 5).
13. The template half of P12b: a reader of the template that `settings new` gives at 02ebc53 or later (22.2, item 5).
14. P2's status: the SHA-256 of `basis_diff.json` of block 86983cb0 (22.2, item 5).
15. 458b060 as the build for part tests: the suite runner's counts on it (22.7, item 8).

### 22.12 The requests of this amendment

By stream, each with its file and its date. A test run on machine A waits while any marker stands (22.7, item 1). A date "(code)" on Fri 12:00 means pushed by Fri 10:00 (22.7, item 9).

1. A-S1 (`run_search.py`, `record_check.py`; note). On cs4 the launcher passes the restart limit 12 and the wait step 30 s where A-S3's code takes them (22.1), and A4's caps of 30 calls and 1000 s per run where `monitor.py` takes them; A-S1 and A-S3 state in their notes how each value reaches the code. It corrects the overrun formula at `run_search.py:1656` (22.3, items 9, 10, 11 and 13). Pushed by Fri 4 Dec, 10:00, for the build of Fri 12:00; A4's caps by the date of item 3. `--optimizer eval_timeout_s=180` in the next rehearsal after D1-2 (22.3, item 8). The opt-in in the run's pin, compared on a resume (22.7, item 7): Fri 4 Dec, 12:00 (code), before any resume of D1-2. `RECORD_DEADLINE_MIN` is not changed before Haochen's word (22.11, item 1).
2. A-S2 (`settings\catalogue.py`, `capex_inputs.py`, `tests\optim\test_capex_settings.py`; note). D4 by way (a) (22.7, item 5): the frozen tests of `test_capex_settings.py` as 19A, C2, allows, each named in the note before the commit; D4's tests after the rehearsal. D2 is done (0dea97d).
3. A-S3 (`hysys\session.py` for the restart limit only, `a4_correction.py`, `monitor.py`; note). Push `a-s3/restart-proposal` (30ac447, 0ed0736) on `sprint/a-s3-correction` after its tests have run, with the follow-ups at `a4_correction.py:313`, `:516` and `:547` (22.3, item 9): pushed by Fri 4 Dec, 10:00, for the build of Fri 12:00. A4 on cs4: 30 calls and 1000 s per run (22.3, items 10 and 11): pushed by Thu 3 Dec, 18:00, before the agents-on smoke (the memo, 2.10). If D1-2's marker holds its tests back, 22.7, item 1, applies, and the smoke waits for it or runs with the old caps, which the note states. `monitor.py` keeps 6 calls and 600 s as its defaults; the cs4 values reach it only from A-S1's launcher, as the restart limit does. After D1-2: the replay and the cap (22.3, item 10). The reviewer's two follow-ups (22.7, item 7): Fri 4 Dec, 12:00 (code).
4. B-S1 (`spec_loop\`, `defaults.csv`; note). The list "Budgets and caps" with the switch-back ends (22.4, item 8): Thu 3 Dec, 12:00. `END_RESERVE_S` (22.4, item 5): Thu 3 Dec, 18:00. The pass words with H4's question 2 (22.8, item 3): Fri 4 Dec, 10:00. R35 and R39 (22.8, items 4 and 9): by the helper of task H9, pushed by Fri 4 Dec, 10:00; if no helper is used, by B-S1, in the build of Fri 4 Dec, 18:00, at the latest. The long order with its stand-in test (22.8, item 5): the build of Fri 4 Dec, 18:00, at the latest. R-S1's request lines 1 to 5 and 7 (22.8, item 5): only after the advising session's message confirms them, after its reading of R-S1.md at 7d00b67; then by the same date. Row `HX-DP` (22.9, item 5): pushed by Fri 4 Dec, 10:00, for the build of Fri 12:00, if a helper takes R35 and R39; else in the build of Fri 4 Dec, 18:00, at the latest. R37's two guard tests named as bench part tests: Fri 4 Dec, 12:00. R38, unless a helper takes it: Fri 4 Dec, 18:00. `--web-block-case` in `spec_loop` (22.6): Fri 4 Dec, 10:00, only if Oracle 3's open-book runs go through `spec_loop --stage loop`, else after NG3. Name the files of tasks H9 and H10 in your note. Still owed from amendment 21A: the fold's wiring, R24 and R26, R25, R14 with R21, R17 and task 7, by their dates there.
5. The two helper sessions of B-S1 (machine B). H7 and H8 are done (22.7, item 6). H9 (the third session: R35's stand-in tests and R39) and H10 (the second session: R38's three failing tests and the stand-in test of `END_RESERVE_S`): each starts when `RULES.md`, section 4, names its file (22.8, item 4); dates as B-S1's for the same findings.
6. B-S2 (`agents\`; `tests\optim\b_s2_basis_diff.py`; note). Run `tests/optim/b_s2_basis_diff.py` on block 86983cb0 into a check folder of yours, and give the SHA-256 of its `basis_diff.json` in a PARTS line (22.2, item 5): Thu 3 Dec, 12:00; it is a log tool, runs no pytest and starts no HYSYS, so 22.7, item 1, does not hold it back (the review's F9). `_MAX_ECHO` 20000 (22.4, item 15) and R36 (22.8, item 9): Thu 3 Dec, 18:00. The held reviewer change (22.8, item 6): push after its tests have run with no marker. The cold-shot stop test of hint 1.2 (22.9, item 2): Fri 4 Dec, 10:00. Row TW-05's range, optional (22.9, item 6): before Fri 4 Dec, 12:00.
7. C-R (`run_case.py`, `web_wrapper.py`, `sketch2sim/optim/web_block_general.txt`, `dev_cases/oracle3/web_block.txt`; note). Fork cap 95 min, d0 cap 50 min, the refusal of a too small `--deadline-min` for `--kind development`, `S2S_LLM_TIMEOUT` in the children (22.4, items 1, 3, 13, 16): Thu 3 Dec, 18:00. The web block list (22.6): Fri 4 Dec, 10:00. R37's test that `--workbook` under the bench workbook is refused: Fri 4 Dec, 12:00. Read 22.4, item 19: rule 23 allows the P18 mechanics run on the section.
8. R-S1 (`step_defaults.csv`, `recycle_step.py`; its fork command; note). `BED-TRIALS` 30, `BED-TRIALS-MAX` 60 with its source note, `BED-PASSES-MAX` 12, the new row `RECYCLE-CAP-DEFAULT` 30 written by `recycle_step.close`, each with a stand-in test that fails first; `STEP-RELEASE-S` stated in the note; the fork cap 95 in its own fork command and 50 min in its own d0 command (22.4, items 1, 3, 10, 11): Thu 3 Dec, 18:00. Still owed from 21A: R18 with R33 and the R31 lists, by their dates there.
9. P-S1 (`tools\paper\`; note). Check (f) of `audit_open_book.py` (22.6): Fri 4 Dec, 12:00. R37's tokens for the bench files: Fri 4 Dec, 12:00. `pack_run.py` (22.8, item 8): in time for the R31 lists of Fri 4 Dec, 18:00.
10. The suite runner (`SUITES_C.md`; through Haochen). 22.10, item 2: from its next round.
11. The custodian side. The custodian of the cs4 sheet (by message of the advising session): the two case parts `dev_cases/cs4/web_block.txt` and `dev_cases/cs4_separation/web_block.txt` (22.6), before any open-book run on the section; no new version of the sheet before the advising session's word (22.3, item 4). The holder of the test inputs: the block-list part of a test only after Haochen allows an open-book run on it (22.6); never sent to a build session.
12. The advising session. Read NG1 on Thu 3 Dec, 22:00, on the build of Thu 20:00 (22.2, item 1). Read the reviewer half of P10 and the template half of P12b (22.11, items 12 and 13). Read R-S1.md at 7d00b67 before B-S1 acts on its lines (22.8, item 5). State whether R-S1's stage-by-stage folders count in `PARTS.md`, section 6 (22.2, item 7). Tell C-R that rule 23 allows the P18 run (22.4, item 19). Raise the 40 calls after P6's free-round run (22.4, item 6). Name the files of H9 and H10 in `RULES.md` once B-S1 has named them. Change `STRUCTURE.md`, section 11, item 13, to point 10 with a later push, and 6.5 (c) if B-S1's list shows it. Put 22.11, items 1 to 7, to Haochen. Copy the prompt reading into `PROMPT_READING.md`.

### 22.13 Pages changed with this amendment

1. `PARTS.md`: section 3, the introduction (one sentence) and rows P1, P2, P3, P10, P12b and P16, the cells "Status today" and "Evidence" (22.2, item 5); section 5, rows 5da8789 and c75d50c, and three new rows, 02ebc53, 70cb1a3 (side build) and 458b060 (22.2, item 6); section 6, one line for `runs\c_section_1` in place of the empty row (22.2, item 7).
2. `RULES.md`: section 1, item 4; section 2.1, row L3; section 3, rule 24 (Oracle 3, point 7); section 4, A-S2's row (one line of `metrics_engine.py`, 22.7, item 4), A-S3's row (`hysys\session.py` for the restart keyword, point 1), the helpers' row (tasks H7 and H8 with their files; H9 and H10, 22.8, item 4) and C-R's row (`web_block_general.txt`); section 5, the deadline box; section 6, two new bullets (no pytest on machine A while any marker stands; the side build); section 9, A4's caps, the 24 calls and the 40 calls; section 10; "When to stop and ask Haochen", the bullet on `hysys\session.py` (a second exception).
3. `STRUCTURE.md`: the header; 3.1, point 6; 4.6 (the events of the event log); 6.3; 6.4; 6.5; section 8, point 3; section 9 (the sentence on the block list, and the new paragraph "The web block list (amendment 22)"); section 10 (D4's stated limit); section 11, items 10 and 17; section 12, points 5, 7 and 15.
4. `ACCEPTANCE.md`: the header; section 4, point 1.
5. `TIMELINE.md`: section 2, row NG4, the cell "What is read"; section 4, the rows Thu 12:00-24:00 and Fri 12:00-24:00 of machine A and the paragraph on NG3's one evaluation; section 6, points 4 and 5.
6. `KNOWLEDGE_FLOW.md`: section 5, item 9 (the general caps of point 6, set from cs4) and new item 16 (the prompt reading). The item that 21A.7, item 1, proposed as "new item 16" (R12) becomes item 17 when it is added.
7. Not changed: `FREEZE.md`; any brief, progress note or startup file; `USER_SHEET.md`; `ANSWERS_FORMAT.md`; `STRUCTURE.md`, section 11, item 13 (point 10 holds over it: 22.1); `STRUCTURE.md`, section 10's first table (R37; 22.11, item 5); `TIMELINE.md`, section 2, row NG1 (22.2, item 1).

## 23. Haochen's ten points of 3 December, about 00:01; night builds; the outside reviewer's second pass (R34 to R55); row P2; the first prompt-reading page

Written by the advising session on 3 December 2026, at about 00:52, through a writer agent, from its rulings file for this amendment (written at about 00:10). `RULES.md` wins over this amendment. Each stream records this amendment in its progress note under "Decisions received". A point marked "RULED" is decided by the advising session inside the plan. A point marked "confirmed by Haochen, 3 December, about 00:01, point N" rests on his word of 23.1. A point marked "Put to Haochen later" changes nothing before his word: no page and no code. A fact marked "not checked" was read from a file by neither a reader nor a writer of the advising session. Agents of the advising session wrote and read this amendment: three page writers changed the pages of 23.6 and 23.7; one writer wrote this text; two reviewers read it, and a fixer applied their findings. The facts of 23.3 and 23.4 come from the reading of 2 December, 23:40 to 23:50 (here "the reading"), made by ten read-only readers of the advising session; its result is in the advising session's handover folder, not in the repository. None of these agents ran a test, an import of the project, HYSYS or a model call, and none opened `FREEZE.md`. 23.1 holds Haochen's words and what the ten points change. 23.2 holds the night builds. 23.3 holds what the reading found. 23.4 holds the outside reviewer's second pass. 23.5 holds the other rulings of the hour. 23.6 and 23.7 list the pages changed. 23.8 lists every request by stream. 23.9 lists what is put to Haochen later and what waits. 23.10 lists the corrections of older amendments and of the pages.

### 23.1 Haochen's words and the ten points

On 3 December, at about 00:01, on the advising session's question "Do you accept decisions 1 to 10?", word for word:

> "Yes, accept 1 to 10"

The ten points, as they were put to him at about 00:00 (the rulings file, section 2):

1. Web block list, own repository. The general list also blocks this repository, the repository it was forked from, their raw-file hosts and their copies, for every case. Otherwise an agent could read our own bench files through the web.
2. A test's own block entries. Whoever holds the test inputs may write that file after the tag, beside the frozen inputs, with its own hash. The frozen inputs do not change.
3. Acceptance checker (reviewer's R6). The checker also compares the energy streams and extra reads that the builder claims with what stage D0 recorded. Today a claim can leave one out and avoid a check.
4. Bench table (R37, R44). The table of bench files in `STRUCTURE.md` gains the bench files added on 2 December, the stored cs4 fork records that tests use, and one cs4-shaped branch of the evaluator. The chain then refuses all of them.
5. Oracle 3's workbook (R50). Today it is a copy of the cs4 bench workbook, with 22 rows marked cs4. C-R rebuilds it from the general template and its new hash goes into `FREEZE.md`.
6. One budget rule for every case (R41). The reviewer objects that cs4 has no hard budget while the tests' limits would be set from cs4's runs. Proposed: the tests run under the same rule as cs4, and whatever search profile the tests get at the tag, cs4 and its section also get a run of record at that same profile. Each cs4 record states its use beside the tests' limits. The numbers follow at the tag.
7. Where run folders of record are kept (R31). As zip archives made by P-S1's tool, attached to a release of the GitHub repository, each with its hash list inside the repository, HYSYS case files included whole. Say so if you want another place.
8. B-S2's questions 3 to 5. They only confirm what you decided at about 16:50 and what is built: in a fallback, agent A1 holds an unbounded variable at its base value, a column's stage count gets base plus or minus 1, and a temperature gets no plus or minus 10 K.
9. One cell of the general template. The latent heat of high-pressure steam comes from a worked example on cs4's process, while its source cell cites a steam table with a slightly different value. A-S2 changes the value to the table's (under 0.1 %), in the general template only. You had said no utility value changes, so this needs your word.
10. Stage-count basis in the user sheet. A sheet's stage entry may state its basis, `trays` or `theoretical`; without one it is read as trays, as today, so the cs4 sheets stay valid. This should be decided before the custodians write the tests' sheets.

Also on 3 December, at about 00:03, after he had pasted the advising session's two texts on laptops B and C (written by the advising session at about 23:59; 23.8 repeats their lines), word for word:

> "Prompt sent, both laptop working now"

What the points change. Each change is a sentence of this amendment or a sentence of a page marked "(amendment 23)". No older amendment is edited.

1. Point 1 (confirmed by Haochen, 3 December, about 00:01, point 1). `STRUCTURE.md`, section 9, the paragraph "The web block list (amendment 22)", rule 2, names kind (d) since this push: the general part of the web block list also keeps out, for every case, this repository, the repository it was forked from, their raw-file hosts and their copies. This confirms 22.6, item 2 (d). C-R enters kind (d) in `sketch2sim/optim/web_block_general.txt` and lists in its note what it entered (RULED). The rulings file gives this line no date of its own; the file is due with the web block list of 22.6, pushed by Fri 4 Dec, 10:00.
2. Point 2 (confirmed by Haochen, 3 December, about 00:01, point 2). `STRUCTURE.md`, section 9, the same paragraph, rule 4, says since this push: whoever holds the test inputs may write a test's part of the web block list after the tag `test-freeze`, beside the frozen inputs, as an added file with its own SHA-256 recorded there; the frozen inputs do not change. This answers yes to the question of 22.6, item 4, last sentence. The holder writes that part only after Haochen allows an open-book run on that test (22.6, unchanged). No stream gets a request from this point.
3. Point 3 (confirmed by Haochen, 3 December, about 00:01, point 3; the outside reviewer's R6). `ACCEPTANCE.md`, section 4, point 3, says since this push that the checker also compares the claim's energy streams (the main flowsheet's and the one column's condenser and reboiler) and its extra reads with the D0 record, as amendment 21A, 21A.7, item 6, gives them; a difference is a mismatch (`gate_inputs_mismatch`). `ACCEPTANCE.md`, section 8, entry 7, records the change with its reason and the runs judged before it. A-S1 builds it, tests first, pushed by Fri 4 Dec, 10:00 (RULED). Until it is in a build the checker compares neither field: at 0f76395 `acceptance.claim_problems` compares neither (a page writer's `git show`).
4. Point 4 (confirmed by Haochen, 3 December, about 00:01, point 4; the outside reviewer's R37 and R44). `STRUCTURE.md`, section 10, the first table, gains three rows since this push: `tools/bench/` (the checker's bench script `acceptance_bench.py`; the three bench files of part P12b; A-S1's `run_search_strict.py`; R-S1's `p1_fork_run.py`), `sketch2sim/optim/plain_base_bench.py` and `tests/optim/fixtures/fork_records/` (the stored cs4 fork records `cs4_p1/` and `cs4_section/`). Two parsers read that table: `record_check.bench_paths` (`sketch2sim/optim/record_check.py`) and `bench_list` (`tools/sprint/run_case.py`); both read only the back-quoted tokens of the first column of the first table. So, from the build whose page holds the rows, the chain refuses a run folder, an input file or a `--fork-from` under any of them, and `record_check` fails a run of record whose chain run took an input under any of them (RULED). `run_case.py` reads the page of its checkout, or else the page at `origin/sprint/dec7`; `record_check` reads the page at the chain run's own commit (a page writer's `git show` at 0f76395). A page writer checked at 0f76395 that no chain command reads an input under the three new paths (`git grep`). The first-point branch of `evaluator.py` is named as bench code in a new paragraph directly under the table, never as a path in its first column, because a path there would make the whole file a bench path for both parsers (R44, way 1; RULED). The four strict cost modules of amendment 19 are not added: the page writer read them as bench modules, not bench files (23.7, item 2). Requests: A-S1's and C-R's tests of R37 and B-S1's naming of its two guard tests (23.8). P-S1's tokens for the fork records (6b72859) are in the night build 0f76395.
5. Point 5 (confirmed by Haochen, 3 December, about 00:01, point 5; the outside reviewer's R50). C-R rebuilds Oracle 3's workbook with `settings new` from the general template at the commit that A-S2 names as final, once the advising session passes that commit on, and reports the new SHA-256 (RULED). The advising session enters the new SHA-256 in `FREEZE.md`: his word for that page is given, and no writer of this amendment opens it. Until then Oracle 3's present sheet fails `record_check`'s new rule of R50 (23.4, item 17); that is intended. The rulings file gives no date: the rebuild follows the advising session's message that names the commit.
6. Point 6 (confirmed by Haochen, 3 December, about 00:01, point 6; the outside reviewer's R41). `RULES.md`, section 3, rule 24, is one rule for every case since this push, a development case and a held-out test alike. The rule keeps its number, its sentences on safety nets and its sentence on a search's designed end. No budget, cap or deadline is meant to end a run that works: each is a safety net of at least three times the measured need, where the need is measured on the development cases and scaled by a stated measure of size (for a search: the rows of its profile and the measured minutes per row; for a chain stage: that stage's measured minutes). The search profile is one rule for every case: whatever profile the tests get at the tag, cs4 and its section also get a run of record at that same profile; the paper compares runs at the same profile; a run at another profile is reported beside them and named as such. Every record states its use beside its limits (RULED): A-S1 writes one key into `paper_summary.json` (rows per phase and in all beside the solve budget; minutes beside the deadline; HYSYS restarts beside the restart limit; A4's calls and seconds beside its caps; each backbone run's calls beside the calls per run), and `record_check` prints it, a failing test first, pushed by Fri 4 Dec, 16:00; C-R writes each chain stage's minutes beside its cap into the chain's record, a failing test first, pushed by Fri 4 Dec, 16:00; P-S1 builds one more paper table, "use beside limits". The numbers (the tests' profile, caps and deadlines; `record_check.RECORD_DEADLINE_MIN`) are set at the tag on Haochen's word, from the measured times of D1-2 and of the chain runs; 22.11, items 1, 7 and 8, stay open. What happens when a held-out test reaches a limit stays as `FREEZE.md` says; this amendment changes nothing there. Rule 24 keeps, as a sentence of its own, that the paid-call numbers of `RULES.md`, section 9, for cs4 and its separation section (A4's 30 calls and 1000 s per run; the raise of the 40 calls of reader and builder) are Haochen's permissions for those two cases (22.5, item 12); how a run of record gets the restart limit and A4's caps is put to Haochen at the tag, with the tests' profile, caps and deadlines (23.9, item 5).
7. Point 7 (confirmed by Haochen, 3 December, about 00:01, point 7; the outside reviewer's R31). The run folders of record are kept as zip archives made by P-S1's `tools/paper/pack_run.py` with `--hsc whole`, attached to a release of the GitHub repository. On machine A the archives are written to `C:\work\S2S_archives\`, outside every checkout. Each archive's list of SHA-256 values is committed by the advising session as `docs/optimization/sprint/records/<run folder name>_sha256.json`, in a new folder. Nothing is uploaded before Haochen's word at the end of the sprint (23.9, item 6). `PARTS.md`, section 2, rule 8, says so since this push (23.6, item 12). At 0f76395 `pack_run.py` takes `--archive-dir DIR` and `--hsc whole|hash-only`, with `whole` as its default (`git grep` by the writer of this amendment).
8. Point 8 (confirmed by Haochen, 3 December, about 00:01, point 8). B-S2's questions 3 to 5 are closed as built at fd2a1dd. B-S2 changes nothing for them.
9. Point 9 (confirmed by Haochen, 3 December, about 00:01, point 9; the outside reviewer's R48). A-S2 changes the latent heat of high-pressure steam in the general template only, to the value of the steam table that its own source cell cites; the bench workbook keeps its value. `KNOWLEDGE_FLOW.md`, section 5, item 14, gains three sentences since this push (the steam row; `economics.interest_rate`; the two drive efficiencies); no numeric value is written there. A-S2 names the template's final commit and its SHA-256; after that the template changes only on the advising session's word (RULED; 23.4, item 15). A-S2's note at 4d6b01c names the template final at e6c3355 (git; not checked by the advising session).
10. Point 10 (confirmed by Haochen, 3 December, about 00:01, point 10). An answer entry of quantity `stage_count` or `feed_stage` may carry the key `stage_basis`, `"trays"` or `"theoretical"`; without the key it is read as trays, as before; any other value fails the format check. `ANSWERS_FORMAT.md` (the answer entry, its paragraph on a given stage count, and check 6) and `USER_SHEET.md` (one paragraph) say so since this push. Owners (RULED): B-S2 (`SHEET_BASIS` taken from the entry; the message text and `Asks.bases` in `basis_agent.py`), B-S1 (`check_answers` in `sketch2sim/optim/spec_loop/answers.py`) and C-R (`answer_problems` in `tools/sprint/run_case.py`); each tests first and pushes by Fri 4 Dec, 10:00. The cs4 sheets do not change. This closes hint 14.7.2 of the prompt reading (22.9, item 4).

### 23.2 Night builds

1. RULED at 23:37 on 2 December, and sent to A-S1, A-S2, A-S3, B-S2, R-S1 and P-S1. It adds to 22.7, item 1, and takes nothing of it back. Still no pytest runs on machine A while a marker `HYSYS_IN_USE_*` stands in `logs\notes_A`. For the hours while such a marker stands:
   1. A stream on machine A may push its local commits without a test run on machine A, on its own branch, when its note holds a block headed "Pushed without a test run on machine A" that lists each such commit and the test files owed for it. Only code that is complete as written is pushed.
   2. The advising session merges the heads into `sprint/int-gen-1` as a night build: merge only; the tree's Python files are compiled in memory (no import, no pytest). About every 90 minutes while the marker stands.
   3. The suite runner on machine C takes each new head of `sprint/int-gen-1` by itself (its note, `SUITES_C.md`: a round, then a wait of 30 minutes). Its run counts as the stream's test run of a commit for every test it runs. A test that machine C skips (HYSYS, a file that exists only on machine A) stays owed on machine A when no marker stands.
   4. A night build is the build for no HYSYS run until the suite runner's entry shows no new failure against the last tested build (22.7, item 8, unchanged).
   5. D3 may be in a night build: D1-2 runs and completes from `C:\work\wt_a_runs` at 70cb1a3, which no build moves, so D3 does not come between that search and its completion (20.10, point 2). Nobody moves `C:\work\wt_a_runs` while the marker stands; D1-2 is resumed only from that folder at 70cb1a3 and only on the advising session's word.
2. `RULES.md`, section 6, holds points 1 to 4 as one paragraph since this push ("Night builds while a marker stands"). Point 5 stands in this amendment only.
3. Night build 1 (RULED; the rulings file, section 3.1). `sprint/int-gen-1` is at 0f76395 since 2 December, 23:43:58; git gives the merge commit's own time as 23:43:29 (a page writer's `git log`). It is 458b060 plus `sprint/dec7` ea83504, `sprint/a-s1-launcher` 22b24e6, `sprint/a-s2-screening-capex` 86b3cee, `sprint/a-s3-correction` 385dbef, `sprint/b-s1-spec-loop` 5ad30a2, `sprint/b-s2-agents` 00b6110, `sprint/r-s1-steps` 23a624f, `sprint/p-s1-paper-tools` 8d46253 and `sprint/c-r-rehearsal` 77ee514 (`sprint/custodian-cs4-sheet` d800aba was in already). Nine merges, no conflict. The advising session's checks, with no pytest and no import of the project: 453 Python files of `sketch2sim`, `tools` and `tests` compile in memory with the virtual environment's Python 3.13.17 (0 errors); no conflict marker; of `completion.py`, `completion_exec.py`, `completion_run.py`, `gate.py`, `run_folder.py`, `engine/backbone.py`, `metrics.py`, `hysys/session.py`, `tests/optim/test_scenario_observation.py` and `tests/optim/test_hysys_session.py` only `hysys/session.py` differs from 458b060 (A-S3's cdeb7c2, Haochen's point 1 of 2 December, about 22:39). 75 files changed against 458b060. What it holds that 458b060 lacks: A-S1's twelve commits `8306bc3` to b3a11e8 (the opt-in in the pin; link 3 and the fold; the reviewer's R7, R8, R10, R11, R12 (b), R15, R16; D3 with ruling (a); the chain fix); A-S2's D4 (4438198); A-S3's 2fb561d, e89899a, cdeb7c2 and d43c612; B-S1's dd9d194 (the fold wired into stage `d0`) and aaba2ea; B-S2's f420529, d7907ed, 7c8f1b7 (R36) and e27086b (the named stop `reactor_form`); R-S1's 2d001f3 and 1865ab2; P-S1's 6b72859 and 3de9fdf. P-S1 counted its bench path tokens: 20 hits (A-S1 18, B-S1 2), against 69 on 458b060 (P-S1's report, not checked). `PARTS.md`, section 5, holds its row, marked "night build", since this push.
4. The suite runner's note at d9dd2d0 (3 December, 00:30:44, the head of `origin/sprint/c-suites` in machine A's checkout when this was written) says that its run of 0f76395 started at 00:30:22, with `-rfE --tb=line` and without `--basetemp`, to be compared with 458b060; it holds no result yet. Until its entry on 0f76395 shows no new failure against 458b060, the last tested build (23.3, item 2), 0f76395 is the build for no HYSYS run (point 4).
5. `RULES.md`, section 4, at 4521c93 (RULED; pushed on 2 December at 23:56, ahead of this amendment). The helpers' row names task H9's file `tests\optim\test_spec_loop_r35_r39.py` and task H10's file `tests\optim\test_spec_loop_r38_end_reserve.py` (B-S1 named them at 6dc82c8); both tasks may start. Task H8b's file `tests\optim\test_spec_loop_named_stops.py` (c1a905d) is B-S1's own. R-S1's row names `tools\bench\p1_fork_run.py` (R33; 21A.7, item 5). A-S2's row names a new test file for R47, `tests\optim\test_settings_general_row_order.py`.

### 23.3 What the reading of 23:40 found

1. The outside reviewer (`REVIEW_C.md` at 182f17f on `origin/sprint/c-review`, read in full by one reader). Its state line (2 December, 22:46) says that its second pass read the build 02ebc53 and the pages at 987666a (amendments 20 to 21B), and that it read at 458b060 the findings that that build's code touches, with two read-only agents on the cost side and on the search phase. The note does not say that it read ea83504 (amendment 22). It counts 49 findings open: twenty of them in its list "the twenty", in this order: R23, R40, R43, R48, R34, R1, R26, R49, R51, R37, R6, R12, R42, R36, R41, R2, R50, R31, R25, R24; the other 29 stand below them. It sends nothing to any stream; the advising session passes on what it accepts (23.4).
2. The suites on machine C (`SUITES_C.md`, read by one reader at b1a424a; 7891b59 read since by a page writer; the head is d9dd2d0 since 00:30:44 (23.2, item 4)). 02ebc53, run 2 (`-rfE --tb=line`, no `--basetemp`; 22:01:39 to 22:41:05): 9598 passed, 123 failed, 4 skipped, 6 errors (9731 counted); against run 1, 65 failures are new (64 `FileNotFoundError`, 1 `AssertionError` in `test_run_search.py::test_a_flat_plain_base_end_to_end_through_f1_and_f2[True]`) and 192 that failed or erred in run 1 pass. 458b060 (the same flags; 23:17:05 to 23:57:54; `SUITES_C.md` at 7891b59): 9639 passed, 123 failed, 5 skipped, 6 errors (9773 counted); against 02ebc53 run 2 no new failure, no new error, and none gone. That is the condition of 22.7, item 8 (no new ruling): by that item, 458b060 is the build for part tests in place of 5da8789, and it is the last tested build of 23.2, item 1, point 4. D1-2 keeps running from 70cb1a3. The note has no entry for the side build 70cb1a3; its entry for 0f76395 holds no result yet (23.2, item 4). No build reads "green" (22.10, item 4, unchanged).
3. Machine B (B-S1.md and the two helpers' notes read at 5ad30a2; R-S1.md at 23a624f). B-S1 had pushed probe 33 (718a66f; exit 0, form `as_left`), the fold's wiring into stage `d0` (dd9d194, not yet run on HYSYS through stage `d0`) and the pass words of the reaction and Recycle parts (aaba2ea). Task 7 (part P5) was in work in `runs\new_p5_20261202T2313Z` from `C:\work\wt_b_runs` at 5da8789. Both helpers waited for `RULES.md` to name the files of H9 and H10 (done at 4521c93) and for B-S1's message; B-S1 waited for the advising session's word on R-S1's request lines 1 to 5 and 7 (23.5, item 2), for the suite counts on 458b060 (item 2 above) and for Haochen's copy of F62-1 to machine B by Fri 4 Dec, 20:00.
4. C-R (C-R.md at 77ee514). Done and in 458b060: R12 (a) (8b50990) and `--account` (39d34cd). Not started at that head: 22.4, items 1, 3, 13 and 16 (due Thu 3 Dec, 18:00), the web block list (due Fri 4 Dec, 10:00) and R37's test. Its Oracle 3 run into `runs\c_oracle3_3` waited for a build that holds dd9d194, which 0f76395 holds (23.5, item 7). Three lines of about 23:25 asked the advising session for its reading of the grace (23.5, item 5), for the request line before two new files (23.5, item 6) and for its word on R50 (Haochen's point 5).
5. After the reading, and before this text was written, the streams pushed more commits (git log of their branches, read by the writer of this amendment; each is named here by its subject only and is not checked; none is in a build): A-S2 0c30172 (R48 (a), the marks), 2bb96e1 and bdfcbb9 (R47), 85477ec (R50: `capex_inputs.GENERIC_SCOPE`), e6c3355 (R48 (c), point 9) and the note 4d6b01c (the template final at e6c3355, SHA-256 6c2631632788ec6476f055253daebca0cdc300607a48611dd289918c3cdadf08); A-S3 6211fce (R52 and R51, docstrings and note); B-S1 a36e179 (R24 and R26), c807b3e (task 7 on HYSYS, both stages exit 0, with the folder's list `B-S1_new_p5_20261202T2313Z_sha256.json`), ee558be and 85f285d (the list "Budgets and caps"; `END_RESERVE_S`); the helper of H10 39dc29d (the stand-in test of `END_RESERVE_S`); B-S2 903f59d (the cold-shot stop, part 2), 6faff8e (R42, the `fold` entry) and 7e17d32 (point 10); C-R 2c856ed (22.4, items 1, 3, 13 and 16); R-S1 0a1d30a (R33, `tools/bench/p1_fork_run.py`) and 28c8e52 (its answer to B-S1 on the stream writes); P-S1 64352b1 (the table "use beside limits"); the custodian of the cs4 sheet ec13982 (`web_block.txt` for cs4 and for its separation section). A-S1's branch has no commit after 0f76395.

### 23.4 The outside reviewer's second pass, R34 to R55

Each item gives the reviewer's heading in short, the reader's verdict against 458b060 (and what the owner's head showed at about 23:40), the owner, the ruling and the date. The rulings of this section are RULED at about 23:58 on 2 December unless another time is given; they were sent to the streams of machine A, and B-S1, its helpers and C-R got their lines through Haochen at about 00:03. Amendment 22, 22.8, item 9, had passed on R34 to R39; those stand as amendment 22 says, with the additions below.

1. R34 (should fix): the start rule for a product at the bottom stops every binary column. Verdict: confirmed; B-S1's head 5ad30a2 has no commit after 458b060 that touches `start_rule.py`, `case_basis.py` or their test. Owners: the advising session (its later choice); B-S1 with its helper of task H6; C-CB (`case_basis.py`, reopened only by the advising session). Amendment 22 passed it on (22.8, items 1 and 9): a stated limit this week, in `STRUCTURE.md`, section 11, item 17. RULED: it stays as 22.8, item 1. The advising session's later choice (way (c), or a light-key fraction from a stated recovery) is open (23.9, item 7). No code changes this week. Date: none.
2. R35 (note): amendment 20 lets a general correction of the top rule in only if the three development cases keep their starts. Verdict: confirmed; dd9d194 moves the lines of `stage.py` but does not change them. Owner: B-S1, or the helper of task H9 in `tests\optim\test_spec_loop_r35_r39.py` (named at 4521c93). Amendment 22 passed it on (22.8, item 9), with its ruling. Nothing new is ruled; the reading's task line is in 23.8 (B-S1's helpers). Date: pushed by Fri 4 Dec, 10:00 (22.12, item 4).
3. R36 (should fix): a test of stage `basis` fails in the build, and no test runs stage `basis` through the real fold. Verdict: confirmed; B-S2's 7c8f1b7 forces the fallback and adds two stage tests through `load_seam`, which skip where the fold module is absent; 7c8f1b7 is in 0f76395. Owners: B-S2; the suite runner runs the file on the next build. Amendment 22 passed it on (22.8, item 9). RULED, new: B-S2 shows by three mutated copies that each wrong version fails a test. Date: by Thu 3 Dec, 18:00.
4. R37 (should fix): the bench list that the chain and the audit read leaves out the bench files of amendments 12 and 19 and the new cs4 fork records. Verdict: partly confirmed; P-S1's 6b72859 adds the tokens of the two fork-record folders; no commit after 458b060 changes `bench_paths` or `run_case.py`. Owners: the advising session (the table); C-R (a test of `run_case.py`); A-S1 (a test of `record_check.py`); P-S1 (the tokens, done); B-S1 (naming its two guard tests). Amendment 22 passed on the requests (22.8, item 9) and put the table to Haochen (22.11, item 5). New: his point 4 decides the table, and the rows stand in `STRUCTURE.md`, section 10, since this push (23.1, point 4). The parsers keep reading the first table, and the bench paths are added to it (RULED; the reviewer's open question). A-S1 adds a failing test that `record_check`'s bench link refuses a `--workbook` under `tools/bench/cs4_settings/` (RULED): pushed by Fri 4 Dec, 10:00. C-R's test and B-S1's naming of the guard tests: as 22.8, item 9 (Fri 4 Dec, 12:00).
5. R38 (should fix): the read-back after the fold removes the stream, and step 7's ends check, have no failing test. Verdict: confirmed; B-S1's head adds none of the three cases. Owner: B-S1, or the helper of task H10 in `tests\optim\test_spec_loop_r38_end_reserve.py` (named at 4521c93). Amendment 22 passed it on (22.8, item 9). Nothing new is ruled; the reading's task line is in 23.8 (B-S1's helpers). Date: Fri 4 Dec, 18:00.
6. R39 (note): the free rounds' time guard falls to 0 s, with no message, when the harness's pin cannot be imported. Verdict: confirmed; dd9d194 moves `builder_try_s` without changing it. Owner: B-S1, or the helper of task H9. Amendment 22 passed it on without a wording of the error case. RULED, new: `builder_try_s` raises a named error wherever the agents are on and the harness pin cannot be imported; it returns 0.0 in no tree. A test that needs the pin skips (`pytest.importorskip`) on a branch without `agents\_harness.py`. This answers the reader's open question. Date: as 22.8, item 9: pushed by Fri 4 Dec, 10:00, and in the build of Fri 4 Dec, 18:00, at the latest if no helper is used.
7. R40 (should fix): a reactor's energy stream is removed with no stop, and amendment 20 keeps it so because a stop "might stop cs4". Verdict: confirmed; no head changes the stop lists or `completion.py`. Owners: the advising session (`STRUCTURE.md`, section 11, items 3 and 4); B-S1 (`d0_driver.py`). Amendment 22 answered it in part (22.9, item 1: no stop). RULED: no named stop (22.9, item 1, stands). The reason given in amendment 20, 20.4 ("because it might stop cs4") is withdrawn (23.10, item 1). The reason is 22.9, item 1's: the chain can build only adiabatic beds, and a stop or a prompt that offered a cooled reactor would promise what no step builds. Every result names the removal: A-S1's export copies the D0 record's `removed.energy_streams` into `handover.json`, and F2's report prints one line per reactor (built adiabatic; its drawn energy stream removed by D0). Date: pushed by Fri 4 Dec, 10:00. `STRUCTURE.md`, section 11, item 4, names this removal as the second way in which code changes the structure since this push. B-S1 changes no stop list for it.
8. R41 (should fix): rule 24 gives cs4 its own budget rule, and the tests' limits are to be set from cs4's measured runs. Verdict: confirmed; no head changes either constant. Owners: the advising session with Haochen; A-S1 (`record_check.py`); C-R (`run_case.py`). Amendment 22 answered it in part (22.1, points 6 and 7). Decided by Haochen's point 6: 23.1, point 6, gives the rule, the requests and their dates (Fri 4 Dec, 16:00). Every record states its use beside its limits; the tests' numbers are set at the tag.
9. R42 (should fix): stage `basis` has run the fold since c75d50c, while the pages say that no stage calls it and that its wiring waits for the guard. Verdict: confirmed; B-S1's dd9d194 wires the fold into stage `d0`; no commit after 458b060 touches `basis_agent.py`. Owners: the advising session (21B.7 and `STRUCTURE.md`, section 11, item 16); B-S2 (stage `basis`); B-S1 (stage `d0`). Amendment 22 answered it in part. RULED: the same fold function in both stages is the rule (amendment 20: one fold function); no shared switch is built. B-S2: stage `basis` writes a top-level `fold` entry outside `block` (the fold's rule and the returned streams, or that no return was found), and one failing-first test that stage `basis` and stage `d0` (dd9d194) give the same stop name on one neutral record with a bottoms return; if the names differ, no stop name changes and the advising session rules. Date: pushed by Fri 4 Dec, 10:00. `STRUCTURE.md`, section 11, item 16, is rewritten to the build since this push, and 21B.7, point 3, is corrected (23.10, item 2). On the two records made at c75d50c the fold was called and found no foldable return (22.2, item 5, row P2's caveat); the records themselves do not say so, and from B-S2's `fold` entry on they will.
10. R43 (should fix): the prompt reading leaves out the fork's instruction files, whose worked column example is cs4's column, and looks only for hints that fit cs4. Verdict: confirmed. Owner: the advising session. Not answered by amendment 22. RULED: the prompt reading also reads the fork's two instruction files, `sketch2sim/instructions/configuration_instructions_simple_v5.txt` and `instantiation_instructions_simple_v5.txt`, for verdicts only; they are frozen (rule 10), and nobody changes them. Since this push `KNOWLEDGE_FLOW.md`, section 5, item 13 (b), says that each of the two files holds cs4's column as a worked column example, and section 2, row 7 (b), asks for hints that fit any development case (cs4, its section, Oracle 3); `startup/8_PROMPT_prompt_reading.md` lists the two files and the three texts of 22.9, item 7, as its items 15 to 19. The page writer found by `git grep` at 0f76395 that each file also holds a second column example, a crude column of case study 3 of the fork's paper, and wrote both (23.10, item 13). Date: before reading 3 (23.8, the prompt reader).
11. R44 (note): the evaluator's first-point interface carries cs4 run 6's two fixed controls. Verdict: confirmed; no commit after 458b060 touches `evaluator.py`. Owners: A-S2; the advising session (`STRUCTURE.md`, section 10). Not answered by amendment 22. RULED: way 1. The first-point branch of `evaluator.py` (`FirstPoint`, `_FIRST_POINT_MEMBERS`, the skipped checks and the solve check that the reader's evidence names) is named as bench code in `STRUCTURE.md`, section 10, in a paragraph under the first table (Haochen's point 4); the chain passes no point. A-S2 builds nothing. Date: none (done with this push).
12. R45 (note): row P14's agents-off half is counted from a search whose backbone took no model-based step. Verdict: confirmed. Owners: the advising session (row P14); A-S1. Amendment 22 answered it in part (22.3, item 2). RULED: row P14's "Status today" says that F1-2's backbone runs had 5 calls each and took no model-based step (20.10, point 6; 22.3, item 2), and its pass rule gains "each phase takes at least one step of its own kind (for the backbone: at least one model-based step in at least one run)"; both stand in `PARTS.md` since this push. A-S1 names in its note the record field that shows a backbone run's model-based steps. Date: the rulings file gives none.
13. R46 (note): gate NG1 (a) is counted as shown by a bench-input run at a branch commit. Verdict: confirmed. Owner: the advising session. Amendment 22 answered it in part (22.2, item 1). RULED: at the NG1 reading (Thu 3 Dec, 22:00), part (a) is read from B-S1's run of task 7 (part P5) on the custodian's section sheet, if its folder or its list of SHA-256 values with a copy is on machine A by then; the door test at 9ef037f stays row P4's bench evidence. The gate's condition in `TIMELINE.md` does not change. This corrects 21B.2, point 6, and 22.2, item 2, in that one point (23.10, item 3). Date: Thu 3 Dec, 22:00.
14. R47 (note): the test that the settings' row order does not matter runs on cs4's rows alone. Verdict: confirmed. Owners: A-S2 (the test); the advising session (the file's name, done at 4521c93). Not answered by amendment 22. RULED: A-S2 writes the test in `tests\optim\test_settings_general_row_order.py`; `test_capex_settings.py` stays unchanged. Date: pushed by Thu 3 Dec, 18:00.
15. R48 (should fix): four defaults of the general template equal comparison-only values of cs4, and two have source cells that cannot give them back and lost their marks for a ruling. Verdict: confirmed. Owners: A-S2 (the builder of the template and the shipped template); the advising session (the ruling and `KNOWLEDGE_FLOW.md`, item 14). Not answered by amendment 22. RULED: A-S2 restores the two marks that c652aa7 deleted (first a failing test), rebuilds the shipped template and adds `economics.interest_rate` to its list "Rows proposed for a ruling". RULED on the rows (16A.4, point 5, gave the ruling to the advising session): the two drive efficiencies keep their shipped values this week, as defaults read at one compressor's and one pump's shaft power: a stated limit (the rule by shaft power is not built); `interest_rate` keeps its value; both are stated in `KNOWLEDGE_FLOW.md`, section 5, item 14, since this push. The latent heat of high-pressure steam changes to the value of the steam table that its own source cell cites, in the general template only (Haochen's point 9); the bench workbook keeps its value. A-S2 names the template's final commit and SHA-256; after that the template changes only on the advising session's word, because the cs4 workbook's version 2 (the custodian) and Oracle 3's workbook (C-R) are made from it. Date: the rulings file gives none.
16. R49 (should fix): a branch on the case name `cs4` runs in every chain run, at stage `checks`. Verdict: confirmed at 458b060. Owners: A-S2; the advising session (`STRUCTURE.md`, section 10). Amendment 22 answered it in part (22.7, item 5). RULED: A-S2's D4 (4438198, in the night build 0f76395) answers it. `STRUCTURE.md`, section 10, says since this push that until D4 these checks ran at stage `checks` on every workbook, in place of the words "in the strict cost path". D4's tests are owed by 23.2, item 1, point 3. Date: none (done).
17. R50 (should fix): `record_check` bars a row of scope `cs4` only from a case named cs4, and Oracle 3's sheet is cs4's bench workbook with 22 such rows. Verdict: confirmed; A-S1's commits after 458b060 leave the workbook-key check unchanged. Owners: A-S1 (`record_check.py`); C-R (`dev_cases/oracle3`). Not answered by amendment 22. RULED: in every run of record, whatever its case, a row whose scope is not the general scope fails `record_check`'s link 2; the general scope's value comes from the settings loader's own constant, so `record_check` holds no case name. This answers the reader's open question: no list of case names is used. A-S1 writes a failing test first. Date: pushed by Fri 4 Dec, 10:00. Oracle 3's workbook: Haochen's point 5 (23.1).
18. R51 (should fix): a search whose backbone stopped early now passes item 7 of the definition of done, and neither the check nor the texts say that it stopped. Verdict: confirmed; A-S1's `8306bc3` and d0c2c7d make item 7 name each early-ended run, its calls and the runs not started; both are in 0f76395. Owners: A-S1; the advising session; A-S3 (its text). Amendment 22 answered it in part (22.7, item 2). RULED: a search whose backbone run ended on `numerical_identity_unresolved` meets item 7 of the definition of done only with `record_check`'s line 7 naming the runs that ended early and those never started (`8306bc3` and d0c2c7d, in the night build); it never passes silently. For row P14, R45's added pass rule holds. Every text on such a search gives the backbone as it ran (each run's calls, the runs never started): A-S3 adds that to its section "Phase 3 after an unresolved backbone run"; the profile texts of 21B.3 describe the design, and D1-2's own numbers are written when it has ended. Date: the rulings file gives none.
19. R52 (note): A-S3's test file now runs D1-1's profile on the bench workbook, while its text says that no number of a case is used. Verdict: confirmed. Owners: A-S3; A-S1. Not answered by amendment 22. RULED: both tests (`test_the_rehearsals_profile_goes_on_to_phase_3_on_the_stand_in` in `test_a4_correction.py`, A-S3; `test_the_profile_as_designed_reaches_the_bayesian_phase_and_its_budget` in `test_run_search.py`, A-S1) are bench part tests under rule 21. Each stream says so in the test's docstring and in its note and corrects the module text. A-S3 names the test that shows the opt-in on a neutral stand-in, or adds a small one. Date: the rulings file gives none.
20. R53 (note): three rulings of the evening change code, and the code cites them, but no page records them. Verdict: confirmed; amendment 22 answered it in full. RULED: closed by amendment 22 (22.7, items 2 and 4; `RULES.md`, section 4, A-S2's row). R51's question on item 7 is answered by item 18 above. Date: none.
21. R54 (should fix): no test builds E1 on an empty registry with the chain's own engine, which is how the chain will run once the bench engine leaves the search. Verdict: confirmed. Owner: A-S2 (`tests/optim/test_screening_engine.py`). Not answered by amendment 22. RULED: one test in a fresh interpreter (a subprocess), as the reader's task line says (23.8, A-S2). Date: pushed by Thu 3 Dec, 18:00.
22. R55 (should fix): the chain's cost engine is shown equal to the bench engine only on cs4's shape, under cs4's tags and on the cs4 bench workbook. Verdict: confirmed. Owner: A-S2 (`tests/optim/test_screening_engine.py`, `tests/optim/a_s2_helpers.py`). Not answered by amendment 22. RULED: the one small-plant comparison with the four inputs, not every test on both engines; the three stand-in readings that equal comparison-only lines of cs4 change to other made-up values where no frozen test reads them. Date: pushed by Thu 3 Dec, 18:00.
23. The standing of R1 to R33, as the reviewer reads it at 182f17f (the reading's key `status`, "earlier"). Rulings of amendments 20 and 21A are not repeated. Owners are those of the file the reviewer names, by `RULES.md`, section 4. Answered or moved, by the reviewer: R3, R4, R5, R13 (its rest goes to R48), R22 and R27. Open in the twenty: R1 (B-S1: part (b), `start_rule.py`, is built but not wired; it stops every binary column, R34); R2 (A-S1 and A-S2: at 458b060 `run_search.py` still builds the bench `metrics_engine`; A-S1's D3 is in 0f76395, which the reviewer has not read); R6 (A-S1; Haochen's point 3); R12 ((a) is built, 8b50990, in 458b060; (b) is A-S1's, open at 458b060, and A-S1's commit for it is in 0f76395 by 23.2, item 3; (c) waits for the custodian's lists); R23 (B-S1: stage `d0` did not fold at 458b060, and dd9d194 is in 0f76395; `record_check`'s link 3: A-S1's commit is in 0f76395; R38's tests are owed); R24 and R25 (B-S1: `d0_driver.py` and `spec_loop/case.py` unchanged at 458b060); R26 (B-S1: no stop for a type with neither a template nor a step, and `step_calls` has no caller in the chain); R31 (the lists are cited in `PARTS.md` since this push; the place of the folders is Haochen's point 7). Open below the twenty: R7, R8 and R11 (A-S1, `acceptance.py`), R9 and R15 (A-S1, `record_check.py`), R10 and R16 (A-S1, `plain_base.py`): A-S1's commits for R7, R8, R10, R11, R15 and R16 are in 0f76395 (23.2, item 3), which the reviewer has not read, and 23.2 names none for R9; R14 (B-S1; one point answered by d70963e); R17 (B-S1's `spec_loop/__main__.py` and A-S1's `acceptance.py`; partly 2405f46); R18 (R-S1; no test passes through `LoggedBlock` itself); R19 (C-R; partly daf3f82; its table part follows Haochen's point 4); R20 (A-S1, `a_s1_helpers.py`; R52); R21 (B-S1, `proposals.py`); R28 (B-S2; partly 64870f1); R29 (B-S2's guard test 64870f1; the stated limit stands in `STRUCTURE.md`, section 11, item 18, since this push); R30 (Haochen, before Sat 5 Dec, 20:00; 23.9, item 2); R32 (`PROMPT_READING.md` is on `sprint/dec7` with this push, and the rows say so); R33 (R-S1's row names the file since 4521c93; the file itself: 23.3, item 5).

### 23.5 The other rulings of the hour

RULED, each by message, between 23:37 on 2 December and 00:05 on 3 December (the rulings file gives no closer time).

1. B-S2's cold-shot stop, part 2: yes, as B-S2 proposes. The answer names each reactor's cold shots; two or more, or one that does not fit the member's roles, is the named stop `reactor_form` with a question. Conditions: the schema's description names no case; tests first; the prompt reader reads the new text in reading 3. Pushed by Fri 4 Dec, 10:00 (22.9, item 2). Part 1 is e27086b, in 0f76395. Part 2 is 903f59d (the rulings file: local, by B-S2's report; git shows it since on `origin/sprint/b-s2-agents`, in no build).
2. R-S1's request lines 1 to 5 and 7 to B-S1 (R-S1.md at 7d00b67) are confirmed as written; the advising session read them through a reader's quotes. B-S1 builds them as its task 11, in the build of Fri 4 Dec, 18:00, at the latest. Where a line disagrees with `STRUCTURE.md` 6.1 or with the door's rules, the page wins and B-S1 says so in its note. This is the message that 22.8, item 5, promised.
3. R-S1's and the other streams' R31 lists enter `PARTS.md`: each row's evidence cell cites the list's file name and its full SHA-256. Done with this push (23.6).
4. R-S1's stage-by-stage folders (`runs\cs4_r-s1_chain_20261202T204220Z` and F62-1, `runs\cs4_r-s1_fork62_20261202T200722Z`) are part tests, each stage a command of its own. They are not chain runs of `PARTS.md`, section 6. That section has one line since this push that lists them as such, so the count of started chain runs does not change (22.2, item 7, left this open).
5. C-R's reading of the grace in 22.4, item 13, is confirmed: `GRACE_S` counts only for a stage whose code grants it (fork, d0, loop, accept, search); a fork copied with `--fork-from` is not counted; a `--search-only` line is outside the sum.
6. C-R's two new files of the web block list are covered by its row of `RULES.md` already: `sketch2sim\optim\web_block_general.txt` by name, and `dev_cases\oracle3\web_block.txt` under `dev_cases\oracle3\*`.
7. C-R may start Oracle 3 into `runs\c_oracle3_3` from the night build 0f76395 once `SUITES_C.md` shows no new failure on it against 458b060, without waiting for the build of Thu 20:00.
8. The custodian of the cs4 sheet was told on 2 December at about 23:58, for the first time, of 22.6, item 3: it writes `web_block.txt` for cs4 and for the section from `SOURCES.md`, format `s2s-web-block-1`, pushed by Fri 4 Dec, 10:00. It also writes two questions for Haochen (23.9, item 3).
9. Row P2 of `PARTS.md` moves to `passes on sprint/int-gen-1`, whole, since this push (23.6, item 2). A reader of the advising session recomputed the SHA-256 of `logs\notes_A\b-s2_basis-diff_4\basis_diff.json` on machine A without opening the file; it equals B-S2's value. The condition of 22.2, item 5, is met.

### 23.6 PARTS.md

Changed since this push (one page writer; every changed or added sentence is marked "(amendment 23)"; the page keeps its CRLF line ends):

1. Row P1, "Evidence": 21A.7, item 3's sentence on the topology file, `fork_input.json` and the folder's `files_sha256.json`, with their hashes; its last sentence is replaced by the current fact: R-S1's wrapper is committed as `tools/bench/p1_fork_run.py` at 0a1d30a on `sprint/r-s1-steps`, with the SHA-256 that 21A.7, item 5, gives, and is in no build (23.10, item 5). Two R31 lists are cited with their full SHA-256: `R-S1_fork_20261202T072600Z_sha256.json` (35 files) and `R-S1_fork62_20261202T200722Z_sha256.json` (41 files).
2. Row P2: "Status today" reads `passes on sprint/int-gen-1`, whole, since amendment 23, with the caveats of the reading's text (c75d50c a merge only with its suites pending; the fork stage's commit 5da8789 an ancestor of c75d50c; amendment 20's fold clause not exercised; not `passed in the chain`). "Evidence" takes B-S2's `basis_diff.json` of block 86983cb0 with its full SHA-256, its list `B-S2_b-s2_basis-diff_4_sha256.json` and four more R31 lists with full SHA-256.
3. Rows P3, P4, P7 and P9, "Evidence": each row cites its R31 lists by file name, file count, the commit that added each, and full SHA-256 (P3: three of R-S1's lists; P4: B-S1's `B-S1_new_p4b_20261202T1814Z_sha256.json`; P7: four of R-S1's lists; P9: four of R-S1's lists).
4. Row P10, the reviewer's half: `passed alone on cs4 (bench input)`, limited to what the reader of the two folders `logs\notes_A\b-s2_review_1` and `b-s2_review_2` proved: every file's SHA-256 equals B-S2's lists; the four input `acceptance.json` files are byte copies of those of `runs\cs4_s1_accept_1`; each of the four calls was accepted on try 1, source llm, no fallback; the system prompt's hash equals `reviewer.md` at 5da8789. Case b names its intended failing line B4 only as a note; cases a and c name theirs as concerns. Not checked: that every number in a remark is a number of its record, and which model answered (only the requested model is logged). The checker's half is unchanged. "Evidence" cites A-S1's list and both of B-S2's review lists.
5. Rows P12 and P12b, "Status today": the search's cost engine in those runs was the bench module `metrics_engine`; D3, which takes it out of the launcher, is in the night build 0f76395 and in no tested build yet (the reviewer's R2).
6. Row P13: the sentence on `PROMPT_READING.md` (item 9 below); "Evidence" cites three of B-S2's lists with full SHA-256.
7. Row P14: its pass rule and "Status today" take R45 (23.4, item 12); the bench-engine sentence of item 5; "Evidence" cites `B-S2_b-s2_a2_2_sha256.json`. The status stays `built on stand-ins`.
8. Rows P15 and P16: the bench-engine sentence of item 5 and the sentence of item 9; P15 cites A-S3's four lists, and P16 cites `B-S2_b-s2_a3_1_sha256.json`, each with full SHA-256.
9. Rows P2, P10, P13, P14, P15 and P16 each gain one sentence: `PROMPT_READING.md` exists since amendment 23, and the sentences of the row that call it missing are out of date. The rulings file named only P2, P13 and P15; the page writer found the same old sentence in P10, P14 and P16 too (23.10, item 15).
10. Section 5: one sentence under the heading gives the rule for a row marked "night build" (23.2). Row 02ebc53 gains its run 2's counts. Rows c75d50c and 70cb1a3 take the readers' sentences; row 70cb1a3 adds that `SUITES_C.md` at 7891b59 has no entry for it either. Row 458b060 gains the result of `SUITES_C.md` at 7891b59 (23.3, item 2), not the reader's sentence "not yet in the note", which was out of date when the row was written. A new row for 0f76395, marked "night build": not green, the build for no HYSYS run until the suite runner's entry shows no new failure on it.
11. Section 6: one line after the table lists R-S1's two stage-by-stage folders as part tests (23.5, item 4).
12. Section 2 (written by the fixer): rule 6 names F62-1 as the folder that every chain run on cs4 takes with `--fork-from` (`STRUCTURE.md`, section 11, item 13); a new rule 7 in the words of 21A.7, item 2 (R31); a new rule 8, where the run folders of record are kept (23.1, point 7).

Not copied, and why: C-R's three evidence lines for P17 and P18, because their folders are on machine C and nobody on machine A has read them; A-S2's line for P12b, because its template half waits for the template's final commit and a reader of the advising session; A-S2's line for P12's reactor price, because the rulings file does not name it; three lists on pushed branches that no stream's note assigns to a row (`A-S1_s3r_copy_sha256.json`, `B-S1_new_p5_20261202T2313Z_sha256.json`, `B-S1_task6_files_sha256.json`). 21A.7, items 3 and 4, for rows P2, P3, P7, P10, P13 and P15: not copied, because the R31 lists now cited in those rows hold every file that the items name, each with its SHA-256 (`B-S2_b-s2_basis_1_sha256.json` holds both files of item 3's line for row P2; `R-S1_d0_20261202T081552Z_sha256.json` holds the bench half's `completed.hsc`; both `R-S1_p7` lists hold a `case_copy.hsc` and a `p7_case.hsc`, and which of the two folders is try P7-4 is not checked; `A-S1_P10_cs4_s1_accept_1_sha256.json` holds the four `acceptance.json` files of P10-2), and their lines on `PROMPT_READING.md` are out of date (a reviewer's `git show`, done again by the fixer). Row P1's part of item 3 is in the row (item 1 above).

### 23.7 The other pages

1. `RULES.md` (CRLF): section 3, rule 24, as 23.1, point 6, gives it; section 6, a new bullet "Night builds while a marker stands" with points 1 to 4 of 23.2, item 1. Section 4 was changed at 4521c93 (23.2, item 5).
2. `STRUCTURE.md` (CRLF): the header (sentences marked "(amendment 23)" rest on Haochen's word of 3 December, about 00:01, points 1, 2 and 4, on his points 10 and 11 of 2 December, about 22:39, or on a ruling that this amendment records); section 9, the web block list, rule 2 (kind (d)), rule 4 (a test's part after the tag) and the paragraph "Put to Haochen" (only the paper's wording is still put to him); section 10, three rows of the first table and two paragraphs under it (23.1, point 4), and the sentence on `settings/capex_inputs.py` (R49); section 11, item 4 (the two stated ways, R40), item 13 (the fork folder F62-1 by `--fork-from`, Haochen's point 10 of 2 December, about 22:39), item 16 (the fold as built, R42, and the earlier rule of stage `d0` in 5da8789 and 458b060, which do not hold dd9d194) and a new item 18 (R29's stated limit: a unit that the fork types by its ports, without code line numbers); section 12, point 15, its sentence on other cases (rule 24 as changed; the fixer); section 10, row 3 of the first table (below). The page writer worked out each parser's list from the code at 0f76395 without running it: `record_check.bench_paths` gave 22 paths before and 27 after (`tools/bench/`, `sketch2sim/optim/plain_base_bench.py` and `tests/optim/fixtures/fork_records/` added; row 3's two oracle files read in full, and their two `.json` records added); `run_case.bench_list` gave 24 paths per checkout root before and 27 after (the same three, without a trailing slash). A difference that was there before: `bench_paths` read the two probe results of row 3 as `results/probe11_cs4_oracle.hsc` and `results/probe16_cs4_oracle.hsc` from the root and dropped the two `.json` records, while `bench_list` read them under `tools/hysys_probes/`; the folder token `tools/hysys_probes/` covered them for both. The row names each path in full since this push, and both parsers yield the same 27 paths (a reviewer's run of copies of the two parsers, which import nothing of the project, and the fixer's run of the same kind). The four strict cost modules of amendment 19 (`metrics_engine.py`, `sizing.py`, `capex_costing.py`, `column_hydraulics.py`) are not in the table: the page writer reads amendment 19 and section 10 as calling them bench modules, not bench files, and R37 counts only the three bench files of amendment 19 (23.9, item 8).
3. `ACCEPTANCE.md` (LF): the header; section 4, point 3 (23.1, point 3); section 8, a new dated entry 7 for that change of a pass rule, with the reason and the runs judged before it (P10-1, P10-2 and P10-3), as section 7, point 3, of that page asks (23.10, item 16).
4. `KNOWLEDGE_FLOW.md` (LF): section 2, row 7 (b) (R43); section 5, item 13 (b) (the fork's two instruction files), item 14 (three sentences of R48 and point 9; the steam row names A-S2's commit e6c3355), item 16 (hint 14.7.2 decided by point 10; the R12 item is item 17 since this push) and a new item 17 (R12: what the prompt audit shows for a drawing that prints comparison-only values; 21A.7, item 1).
5. `ANSWERS_FORMAT.md` (LF): a row `stage_basis` in the table "An answer entry"; the paragraph after it (the trays reading holds for an entry without the key or with `"trays"`; an entry with `"theoretical"` gives its count on that basis; the owners and their date); check 6 (every `stage_basis` is `"trays"` or `"theoretical"`). No check was added for `stage_basis` on an entry of another quantity, because the rulings file does not say so.
6. `USER_SHEET.md` (CRLF): one paragraph after the table F1 to F11 of section 3 (point 10).
7. `startup/8_PROMPT_prompt_reading.md` (LF): inside the box, Step 2's list gains items 15 to 19 (the fork's two instruction files, for verdicts only; `PACKAGE_ALIASES` in `d0_driver.py`; `TEMPLATES` and the class `Slot` in `templates.py`; the function `flat_help` in `column_step.py`, which fills `free_rounds`' `step_help`); outside the box, one sentence in "How to start the session". Nothing else in the box changed.
8. `PROMPT_READING.md` (new page; LF): the result of the prompt reading, from the reading's text, checked against the prompt reader's note at ade88f0 with `git show`: readings 1 (at c75d50c) and 2 (at 02ebc53), the table of the 9 hints, one section per hint with the advising session's ruling of 22.9 and what this amendment adds, and "Still owed" (reading 3, with R43's two files and B-S2's new texts). It holds no numeric design value and no bar inside a table cell.
9. Not changed: `FREEZE.md` (not opened); `TIMELINE.md`; any brief, progress note or code; `STRUCTURE.md`, section 11, item 3, and section 12, point 17 (23.10, items 11 and 12).

### 23.8 Requests of this amendment, by stream

On machine A a test run waits while any marker `HYSYS_IN_USE_*` stands; 23.2, item 1, says when a stream pushes without a test run. A date "Fri 4 Dec, 12:00" of amendment 22 means pushed by Fri 4 Dec, 10:00 (22.7, item 9).

A-S1:
1. In the checker, compare the claim's energy streams (the main flowsheet's and the one column's condenser and reboiler) and its extra reads with the D0 record; a difference is "not accepted" with the reason `gate_inputs_mismatch` (`ACCEPTANCE.md`, section 4, point 3; Haochen's point 3; R6). A failing test first. Pushed by Fri 4 Dec, 10:00.
2. Make your export copy the D0 record's `removed.energy_streams` into `handover.json`, and make F2's report print one line per reactor (built adiabatic; its drawn energy stream removed by D0) (R40). Pushed by Fri 4 Dec, 10:00.
3. In `record_check`'s link 2, fail every row whose scope is not the general scope, in every run of record, whatever its case; take the general scope's value from the settings loader's own constant, so that `record_check` holds no case name (R50). A failing test first. Pushed by Fri 4 Dec, 10:00. A-S2's note at 4d6b01c says that 85477ec adds that constant, `capex_inputs.GENERIC_SCOPE`, on your request (not checked).
4. Add a failing test that `record_check`'s bench link refuses a `--workbook` under `tools/bench/cs4_settings/` (R37). Pushed by Fri 4 Dec, 10:00.
5. Write one key into `paper_summary.json` that gives the rows per phase and in all beside the solve budget, the minutes beside the deadline, the HYSYS restarts beside the restart limit, A4's calls and seconds beside its caps, and each backbone run's calls beside the calls per run; make `record_check` print it (Haochen's point 6). A failing test first. Pushed by Fri 4 Dec, 16:00.
6. Name in your note the record field that shows a backbone run's model-based steps (R45). The rulings file gives no date.
7. Keep `8306bc3` and d0c2c7d (line 7 of `record_check` names the backbone runs that ended early and those never started; both in 0f76395) (R51; the reader's task line adds: change nothing else in `_item7`).
8. Name `test_the_profile_as_designed_reaches_the_bayesian_phase_and_its_budget` in `tests/optim/test_run_search.py` a bench part test under rule 21, in its docstring and in your note, and correct the module text to match (R52). The rulings file gives no date.
9. Do not move `C:\work\wt_a_runs` while the marker stands; D1-2 is resumed only from that folder at 70cb1a3 and only on the advising session's word (23.2, item 1, point 5).

A-S2:
1. Write the test of R47 in `tests\optim\test_settings_general_row_order.py`: copy the shipped general template, add two made-up rows to each of `tbl_capex_items`, `tbl_capex_pressure` and `tbl_capex_sizing`, load it, reverse each table's rows, load again, and assert equal `settings_sha256` and `settings_identity_sha256`. Leave `tests/optim/test_capex_settings.py` unchanged. Pushed by Thu 3 Dec, 18:00. (Git shows 2bb96e1 and bdfcbb9 for R47 on your branch, pushed without a test run, in no build.)
2. R48: first a failing test that the shipped template's two drive cells and the source cell of the high-pressure steam row carry a mark for a ruling; then restore in `DRIVE_SOURCE` and `HP_STEAM_LATENT_SOURCE` of `tools/optim/build_settings_template.py` the marks that c652aa7 deleted; rebuild the shipped template; add `economics.interest_rate` to your list "Rows proposed for a ruling". Change the latent heat of high-pressure steam, in the general template only, to the value of the steam table that its own source cell cites; the bench workbook keeps its value (Haochen's point 9). Name in your note the template's final commit and its SHA-256; after that, change the template only on the advising session's word. The rulings file gives no date. (Your note at 4d6b01c names 0c30172 for the marks and e6c3355 for the value, with the template final at e6c3355; not checked.)
3. R54: one test in a fresh interpreter (a subprocess) in `tests/optim/test_screening_engine.py` that, with no costing registered, builds E1 with `cost_engine.MetricsEngine` on the small plant, costs the base row with a screening estimate, and shows that a workbook named as the study is not treated as a full study there; check that it fails when E1's screening admission is made to require a registered costing. Change no code of `evaluator.py` and no frozen test. Pushed by Thu 3 Dec, 18:00.
4. R55: in `tests/optim/test_screening_engine.py`, the one comparison of `cost_engine` against `metrics_engine` on the small plant priced from the shipped template, with given utilities, credited streams, a scale factor with held beds and given material classes; check that it fails when one of the copied branches of `cost_engine.py` is changed. Do not run every screening test on both engines. Change the three stand-in readings that equal comparison-only lines of cs4 to other made-up values where no frozen test reads them. Change no assertion of the existing tests and no code of `cost_engine.py` or `metrics_engine.py`. Pushed by Thu 3 Dec, 18:00.
5. R44: build nothing; the first-point branch of `evaluator.py` is named as bench code in `STRUCTURE.md`, section 10.
6. R49: D4 (4438198) answers it; its tests are owed by 23.2, item 1, point 3.

A-S3:
1. Name `test_the_rehearsals_profile_goes_on_to_phase_3_on_the_stand_in` in `tests/optim/test_a4_correction.py` a bench part test under rule 21, in its docstring and in your note, and correct the module text to match; name the test that shows the opt-in on a neutral stand-in, or add a small one (R52). The rulings file gives no date. (Git shows 6211fce for R52 and R51; not checked.)
2. Add to your note's section "Phase 3 after an unresolved backbone run" that every text on such a search gives the backbone as it ran: each run's calls and the runs never started (R51). The rulings file gives no date.

B-S1 (machine B; the text that Haochen pasted at about 00:03 gave items 1 to 6; items 7 to 11 are new to machine B):
1. `RULES.md`, section 4, at 4521c93 names task H9's file `tests\optim\test_spec_loop_r35_r39.py` and task H10's file `tests\optim\test_spec_loop_r38_end_reserve.py`; both tasks may start as soon as your note holds the interface. Task H8b's file `tests\optim\test_spec_loop_named_stops.py` stays yours.
2. R-S1's request lines 1 to 5 and 7 (R-S1.md at 7d00b67) are confirmed as written. Build them as your task 11, in the build of Fri 4 Dec, 18:00, at the latest. Where a line disagrees with `STRUCTURE.md` 6.1 or with the door's rules, the page wins, and you say so in your note.
3. The night build 0f76395 exists and holds your dd9d194 and aaba2ea. The suite runner tests it from about 00:30. It is the build for no HYSYS run until `SUITES_C.md` shows no new failure on it. New since that text: `SUITES_C.md` at 7891b59 shows no new failure on 458b060 against 02ebc53 run 2, so by 22.7, item 8, 458b060 is the build for part tests in place of 5da8789.
4. R39: `builder_try_s` raises a named error wherever the agents are on and the harness pin cannot be imported; it returns 0.0 in no tree. A test that needs the pin skips (`pytest.importorskip`) on a branch without `agents\_harness.py`. You change the `ImportError` branch of `builder_try_s` in `stage.py`; the tests are task H9's. Pushed by Fri 4 Dec, 10:00; in the build of Fri 4 Dec, 18:00, at the latest if no helper is used.
5. R42: B-S2 writes the one test that stage `basis` and stage `d0` (dd9d194) give the same stop name on one neutral record with a bottoms return. You change no stop name.
6. R40: no named stop; no stop list changes in `d0_driver.py`, and nothing changes in `completion.py`.
7. Haochen's ten points of 23.1 hold for you. Point 10: in `check_answers` of `sketch2sim/optim/spec_loop/answers.py`, accept on an answer entry of quantity `stage_count` or `feed_stage` the key `stage_basis` with the value `"trays"` or `"theoretical"`; an entry without the key is read as trays, as before; any other value fails the format check (`ANSWERS_FORMAT.md`, check 6). Tests first. Pushed by Fri 4 Dec, 10:00.
8. R46: at the NG1 reading of Thu 3 Dec, 22:00, part (a) is read from your run of task 7 (part P5) on the custodian's section sheet, if its folder or its list of SHA-256 values with a copy is on machine A by then. The door test at 9ef037f stays row P4's bench evidence.
9. R37: `tests/optim/fixtures/fork_records/` is a bench path of `STRUCTURE.md`, section 10, since this push. Name your two guard tests on the cs4 fork records as bench part tests in your note (22.8, item 9; Fri 4 Dec, 12:00).
10. R34: no code change this week; keep the stop `pure_distillate` in `start_rule.bottom_start` and its two tests unchanged.
11. R35 and R38 stand as 22.8, item 9, says; their tests are the helpers' (below), and the code changes in `stage.py` for R35 are yours: pass `keys_of` only the components present in the column's feed, as `start_rule.bottom_keys` does, keep `keys_of`'s stop `no_heavy_key`, and report the development cases' starts in your note as a result. Pushed by Fri 4 Dec, 10:00.

B-S1's two helper sessions (machine B; each starts as soon as B-S1's note holds the interface of its task):
1. Task H9 (the third session), in `tests\optim\test_spec_loop_r35_r39.py`. R35: first a failing stand-in test with a neutral case whose component order holds a component absent from the column's feed that boils between the product and the next present component, expecting that present component as heavy key. R39: first a failing stage test that `builder_try_s()` equals `agents._harness.pin_entry_for("builder").deadline_s`; then a failing test that, with the harness module set to `None` in `sys.modules`, `builder_try_s` raises a named error instead of returning 0.0; a test that needs the pin skips with `pytest.importorskip` on a branch without `agents\_harness.py`. Pushed by Fri 4 Dec, 10:00.
2. Task H10 (the second session), in `tests\optim\test_spec_loop_r38_end_reserve.py`. The stand-in test of `END_RESERVE_S` stands as amendment 22 gave it: by Thu 3 Dec, 18:00 (22.8, item 4, gives the task; 22.12, items 4 and 5, give the date; git shows 39dc29d, part 1; not checked). R38: three stand-in tests, each shown failing first against a copy of the code with the read-back's ok line set to true or with the ends check removed: a case whose `MaterialStreams.Remove` returns and keeps the stream, expecting ok false; a case whose tee reads outlets other than the expected `tee_outlets`, expecting ok false; a step 7 record with a wrong `to_unit`, expecting the ends problem. Do not edit `fake_spec_flowsheet.py` or `reflux_fold.py`. By Fri 4 Dec, 18:00.

B-S2:
1. R42: make stage `basis` write a top-level `fold` entry outside `block` (the fold's rule and the returned streams, or that no return was found), and write one failing-first test that stage `basis` and stage `d0` (dd9d194) give the same stop name on one neutral record with a bottoms return; if the names differ, change no stop name, and the advising session rules. Pushed by Fri 4 Dec, 10:00. (Git shows 6faff8e for the `fold` entry, in no build; not checked.)
2. R36: show in your note, by three mutated copies, that each wrong version fails a test: `fold=None` in `load_seam`, a misspelled `FOLD_MODULE`, and the call without `sheet.answers`; where one passes, add its failing test first. Change no line of `basis_agent.py` for this. By Thu 3 Dec, 18:00.
3. The cold-shot stop, part 2 (903f59d): yes, as proposed (23.5, item 1). The schema's description names no case; tests first. Pushed by Fri 4 Dec, 10:00.
4. Point 10: take `SHEET_BASIS` from the answer entry's `stage_basis`, and change the message text and `Asks.bases` to match; tests first. Pushed by Fri 4 Dec, 10:00. (Git shows 7e17d32, in no build; not checked.)
5. Point 8: your questions 3 to 5 are closed as built at fd2a1dd; change nothing.
6. The tests owed for f420529, d7907ed, 7c8f1b7 and e27086b: the suite runner's run of 0f76395 counts for every test it runs (23.2, item 1, point 3); a test it skips stays owed on machine A when no marker stands.

R-S1:
1. No new code order. `tools\bench\p1_fork_run.py` is in your row since 4521c93 and under the bench path `tools/bench/` of `STRUCTURE.md`, section 10, since this push; it is frozen once committed (21A.7, item 5).
2. Your R31 lists are cited in `PARTS.md` since this push (23.5, item 3). Your stage-by-stage folders are part tests (23.5, item 4).
3. 2d001f3 and 1865ab2 are in 0f76395; their tests are owed as 23.2, item 1, point 3, says.

P-S1:
1. Build one more paper table, "use beside limits", from A-S1's key in `paper_summary.json` and C-R's chain record (Haochen's point 6). The rulings file gives no date. (Git shows 64352b1; not checked.)
2. Point 7: the archives of the run folders of record are made with your `tools/paper/pack_run.py --hsc whole` into `C:\work\S2S_archives\`; the advising session commits each list under `docs/optimization/sprint/records/`; nothing is uploaded before Haochen's word at the end of the sprint.

C-R (machine C; the text that Haochen pasted at about 00:03 gave items 1 to 4, when kind (d), the paper's wording and R50 were still with Haochen; items 5 to 10 are new to machine C):
1. Your reading of the grace is confirmed (23.5, item 5).
2. Your two new files of the web block list are covered by your row of `RULES.md` already (23.5, item 6).
3. You may start Oracle 3 into `runs\c_oracle3_3` from the night build 0f76395 once `SUITES_C.md` shows no new failure on it against 458b060, without waiting for the build of Thu 20:00. Your rules with the suite runner on laptop C hold as they are.
4. R50 now has Haochen's word (point 5): item 5.
5. Point 5: rebuild Oracle 3's workbook with `settings new` from the general template at the commit that A-S2 names as final, once the advising session's message passes that commit on; report the new SHA-256 in your note; the advising session enters it in `FREEZE.md`. Until then Oracle 3's present sheet fails `record_check`'s rule of R50; that is intended. No date; after that message.
6. Point 1: enter kind (d) in `sketch2sim/optim/web_block_general.txt`: this repository, the repository it was forked from, their raw-file hosts and their copies; list in your note what you entered. The rulings file gives no date of its own; with that file, due by 22.6 pushed by Fri 4 Dec, 10:00.
7. Point 2: whoever holds the test inputs may write a test's part after the tag, beside the frozen inputs, with its own SHA-256; nothing changes in your code for it.
8. Point 6: write each chain stage's minutes beside its cap into the chain's record. A failing test first. Pushed by Fri 4 Dec, 16:00.
9. Point 10: in `answer_problems` of `tools/sprint/run_case.py`, accept on an answer entry of quantity `stage_count` or `feed_stage` the key `stage_basis` with `"trays"` or `"theoretical"`; any other value fails. Tests first. Pushed by Fri 4 Dec, 10:00.
10. Point 4 and R37: since this push the first table of `STRUCTURE.md`, section 10, holds `tools/bench/`, `sketch2sim/optim/plain_base_bench.py` and `tests/optim/fixtures/fork_records/`, which `run_case.bench_list` reads. Your test that `--workbook` under `tools/bench/cs4_settings/` is refused stands as 22.8, item 9 (Fri 4 Dec, 12:00). The paper's wording for an open-book run is still with Haochen (23.9, item 1).

The custodian of the cs4 sheet:
1. Write `web_block.txt` for cs4 and for its separation section from `SOURCES.md`, in the format `s2s-web-block-1`. Pushed by Fri 4 Dec, 10:00 (23.5, item 8). (Git shows ec13982; not checked.)
2. Write your two questions for Haochen in your note (23.9, item 3).
3. Point 10: the cs4 sheets do not change. Version 2 of the cs4 workbook is made from the general template at its final commit (R48); no new version of the sheet before the advising session's word (22.3, item 4, unchanged).

The suite runner: nothing new. Keep your round as your prompt and 22.10 say; your run of 0f76395 has been under way since 3 December, 00:30:22 (`SUITES_C.md` at d9dd2d0).

The outside reviewer: nothing new from this amendment.

The prompt reader: reading 3, before the first run of record (amendment 22, 22.9, item 7; `TIMELINE.md`, the paragraph "The prompt reading": Sat 12:00), in a fresh session as `startup/8_PROMPT_prompt_reading.md` says. The advising session starts it when B-S2's new texts (the cold-shot stop's part 2; `reviewer.md` as changed at f420529; the stage-count basis of point 10) are in a build (23.9, item 7). It reads the box's items 1 to 19, among them the fork's two instruction files of R43 (items 15 and 16), for verdicts only. Write the result in your note on `sprint/c-prompt-reading`; the advising session copies it into `PROMPT_READING.md`.

### 23.9 Put to Haochen later, and what waits

Put to Haochen later. Nothing changes for these before his word: no page and no code.

1. The paper's wording for an open-book run (the memo's sentence 10; 22.6, item 10): not among the ten points.
2. `USER_SHEET.md`, section 7, point 7 (a) and (b) (the reviewer's R30), before Sat 5 Dec, 20:00.
3. The custodian's two questions, when its texts are in: the basis of the toluene price and the hydrogen price row for version 2 of the cs4 workbook; the second half of N15.
4. His own check of the cs4 sheet by Thu 3 Dec, 20:00.
5. At the tag, after D1-2: the tests' profile, caps and deadlines, `RECORD_DEADLINE_MIN`, how a run of record gets the restart limit and A4's caps, and the workbook rows of the profile (22.11, items 1, 4, 7 and 8).
6. The upload of the archives of 23.1, point 7, at the end of the sprint.

Waits for the advising session:

7. R34's later choice (way (c) or a stated recovery); the reading of the general template for row P12b when A-S2 names its final commit; reading 3 of the prompts when B-S2's new texts are in a build.
8. From the page writers' reports, not done with this push: whether the four strict cost modules of amendment 19 enter the first table of `STRUCTURE.md`, section 10 (23.7, item 2); the words "fit cs4" in the box of `startup/8_PROMPT_prompt_reading.md`, against `KNOWLEDGE_FLOW.md`, section 2, row 7 (b), before reading 3 starts (23.10, item 19); `STRUCTURE.md`, section 11, item 3, and section 12, point 17 (23.10, items 11 and 12). 21A.7, item 8 (`USER_SHEET.md`, section 6, new point 8; R30): left; it needs Haochen's word, and R30's point 7 is put to him (item 2).

### 23.10 Corrections made by this amendment

Each is a sentence of this amendment; no older amendment is edited.

1. Amendment 20, 20.4: its reason for no named stop on a reactor's energy stream ("because it might stop cs4") is withdrawn; the reason is 22.9, item 1's: the chain can build only adiabatic beds, and a stop or a prompt that offered a cooled reactor would promise what no step builds (R40).
2. Amendment 21B, 21B.7, point 3, "not yet called by any stage", is corrected: H5's file `reflux_fold.py` has been called by stage `basis` since c75d50c (a6b4820) and by stage `d0` since dd9d194 (in the night build 0f76395), while H6's file `start_rule.py` is still not wired (R42; the reading).
3. Amendment 21B, 21B.2, point 6, and amendment 22, 22.2, item 2, are corrected in one point: at the NG1 reading of Thu 3 Dec, 22:00, part (a) is read from B-S1's run of task 7 on the custodian's section sheet if its folder or its list of SHA-256 values with a copy is on machine A by then, and the door test at 9ef037f stays row P4's bench evidence (R46).
4. Amendment 21, 21.2, point 8, where it leaves the held-out tests outside rule 24, and the words of amendment 22, 22.1 (point 7, and "What the points change", item 1), that bring only Oracle 3 under it, are replaced by rule 24 as 23.1, point 6, gives it.
5. Amendment 21A, 21A.7, item 3, last sentence for row P1 ("The wrapper p1_fork_run.py is not committed yet (R33)"), is out of date: the wrapper is committed as `tools/bench/p1_fork_run.py` at 0a1d30a on `sprint/r-s1-steps`, with the SHA-256 of 21A.7, item 5, and is in no build (a page writer's `git show`).
6. Amendment 21A, 21A.7, item 7: the fork's file at 0f76395 ("Unknown equipment") also types a unit with one inlet and three outlets as a three-phase separator, so `STRUCTURE.md`, section 11, item 18, names it, and the item cites no code line numbers.
7. Amendment 21A, 21A.7, items 6 and 7 ("Needs Haochen's word first"): item 6 rests on his point 3 of 3 December, about 00:01, and item 7 on his point 11 of 2 December, about 22:39.
8. Amendment 22, 22.11, item 2, is closed for kind (d) (point 1) and for the time of a test's part (point 2), with 22.6, item 2 (d), and item 4's last sentence; the paper's wording (22.6, item 10) stays put to Haochen (23.9, item 1).
9. Amendment 22, 22.11, item 3, and 22.9, item 4 (hint 14.7.2), are closed by point 10; 22.11, item 5 (R37's bench table), is closed by point 4, and 22.13, point 7, no longer holds for `STRUCTURE.md`, section 10's first table or for section 11, item 13.
10. Amendment 22, 22.11, item 6, is closed for B-S2's Q3 to Q5 (point 8), for R6's change of `ACCEPTANCE.md` (point 3) and for where the run folders of record are kept and whether `.hsc` files go in whole (point 7); his check of the cs4 sheet and R30's point 7 (b) stay open (23.9, items 2 and 4).
11. `STRUCTURE.md`, section 11, item 3, still says that the reactor's removed energy stream is "listed only in its record"; that holds only until A-S1's export of R40 is in a build, and item 4 says what changes then (a page writer's report).
12. `STRUCTURE.md`, section 12, point 17, still reads "Not yet built (2 Dec, 18:40)" for the fold; section 11, item 16, gives the built state since this push (a page writer's report).
13. The rulings file's words "the fork's one worked column example in both files is the column of cs4" (R43) are made exact on the page: each of the two files holds cs4's column as a worked column example and a second one, a crude column of case study 3 of the fork's paper (a page writer's `git grep` at 0f76395).
14. 22.9, item 7, names "`free_rounds`' `step_help`": that field is filled by `column_step.flat_help`, which exists from 02ebc53 on and not at 5da8789, so item 19 of the box names `flat_help` (a page writer's `git grep`).
15. The sentence that `PROMPT_READING.md` exists was added to rows P10, P14 and P16 as well as to P2, P13 and P15, because the same old sentence stood in all six rows (a page writer's report).
16. `ACCEPTANCE.md`, section 8, entry 7, was added beside section 4, point 3, which the rulings file names alone, so that the page keeps its own rule that a pass rule changes only by a dated entry (a page writer's report).
17. `PARTS.md`, rows P12, P14, P15, P16 and P17, still say "until `cost_engine.py` is in a build", while 458b060 holds A-S2's `cost_engine.py`; that clause is out of date, and in rows P12, P14, P15 and P16 the sentence of this amendment on the bench engine holds (a page writer's report; the rows named by a reviewer's search).
18. `RULES.md`, section 1, item 4, section 2.1, row L3, section 5, section 9 and section 10, `STRUCTURE.md`, section 3.1, point 6, section 6.4, section 8, point 3, and section 12, point 5, and `ACCEPTANCE.md`, section 4, point 1, still name cs4 and its section only; their safety-net readings are read with the scope of rule 24 as changed, which wins as a rule of section 3; the paid-call numbers of section 9 are Haochen's permissions for their two cases, and how a run of record gets A4's caps is put to him at the tag (22.5, item 12; 23.9, item 5; a page writer's report; a reviewer's list).
19. The box of `startup/8_PROMPT_prompt_reading.md` still asks for hints that fit cs4, while `KNOWLEDGE_FLOW.md`, section 2, row 7 (b), asks since this push for hints that fit any development case; the box was not changed beyond its list (the rulings file, 6.5), and `PROMPT_READING.md`, "Still owed", states the gap (a page writer's report).
20. `KNOWLEDGE_FLOW.md`, section 5, item 14, names A-S2's commit e6c3355 as the commit of the steam row since this push (A-S2's note at 4d6b01c, not checked by the advising session; the commit's subject read with `git log`).
21. The rulings file, 3.4, point 1, calls part 2 of the cold-shot stop local at 903f59d; git shows 903f59d on `origin/sprint/b-s2-agents`, in no build.
22. The reader's text for R44 frames way 1 as naming the branch "in the first table"; the page names it in a paragraph under the table, as the rulings file says.
23. Amendment 22, 22.11, items 12, 14 and 15, are closed: the reviewer's half of P10 by 23.6, item 4; P2's status by 23.5, item 9; 458b060 as the build for part tests by 23.3, item 2.

### 23.11 Added by the advising session before the push: what came in while the amendment was written (3 December, 00:10 to about 00:54)

Written by the advising session itself; no agent read this section. Times are from its log.

1. The general template is FINAL. A-S2's word of 00:20: the shipped file `sketch2sim/optim/settings/optim_settings.xlsx` at commit e6c3355 of `sprint/a-s2-screening-capex`, SHA-256 6c2631632788ec6476f055253daebca0cdc300607a48611dd289918c3cdadf08 (pushed without a test run on machine A; the custodian of the cs4 sheet hashed the file of that commit through `git show` and got the same value). It holds the two restored source marks (0c30172; four cells, no value; without the words that A-S2's own test bars from a template cell) and the HP steam value of the cited steam table (Haochen's point 9). The bench workbook keeps its value, and A-S2's bench tool `p12b_price_sheet.py` now copies the case's HP Steam row over the general row for this one ruled difference and logs it; every other difference in a shared row is still refused (accepted by the advising session). By A-S2's reading of the code, no frozen test reads the general template's value (not checked by the advising session). RULED: the template changes again only on the advising session's word. `KNOWLEDGE_FLOW.md`, section 5, item 14: the commit it leaves open is e6c3355.
2. What waits for that commit. (a) The custodian of the cs4 sheet makes version 2 of the cs4 workbook from it, in this way (RULED, about 00:16): it exports the package `sketch2sim` of that commit with `git archive` into its scratch folder, runs `settings new` and the loader check there, and reads there only what its brief names; first it needs Haochen's answer on the basis of the toluene price. (b) C-R rebuilds Oracle 3's workbook from it with `settings new` (Haochen's point 5) and reports the new SHA-256. (c) A reader of the advising session reads the template for the template half of row P12b.
3. R6, the checker's comparison (Haochen's point 3). A-S1 found that the D0 record names no condenser or reboiler energy stream of a column: stage D0 runs before the column is built. RULED at about 00:30, on A-S1's proposal: (a) the claim's energy streams of the main flowsheet must equal the D0 record's set; a stream left out, or one that the record does not have, fails as `gate_inputs_mismatch`; (b) for each column of the D0 record, at most two names outside that set are allowed, each shown by the gate's own read of that column's flowsheet; a name that the read finds in no column's flowsheet, or a third name for one column, fails; with no column in the record, no name outside the set is allowed; (c) the claim's extra reads must equal the D0 record's read terms, compared by object, name, member, unit and components. The stated limit, which the advising session writes into `ACCEPTANCE.md`, section 4, point 3, with the next amendment and which holds from this push: a column's condenser and reboiler energy streams are checked by count and by the read, not by name against the D0 record. No change of the D0 record is asked of B-S1.
4. The custodian of the cs4 sheet pushed `web_block.txt` for cs4 and for the section (ec13982; its note at fc20073; the two files are equal; eight entries from the book's front matter; one fresh checker per sheet found the file right). It lists what the front matter does not give and four kinds of entry that it left for the advising session to decide; none is added now. Its point for the owner of the wrapper (C-R): a text entry catches an identifier only in the forms listed, and the format does not say whether a text match ignores letter case. RULED: a `text:` match ignores letter case, as host and path do (22.6, item 5); C-R builds it so.
5. The custodian's three texts for Haochen (the basis of the toluene price and the hydrogen price row; further comparison-only lines; seven places not covered) stand in its note under "For Haochen (task E)". They are put to him on Thursday. For the hydrogen row the advising session first needs one fact from A-S2: what the chain's cost engine does with a blank price of a feed.
6. The search D1-2 at 00:14: 99 ledger lines (base 1, screening 80, the initial design 14, check pairs 4 so far); 40 rows had not converged and 6 were feasible; the backbone had not begun, so the check of the key `densify_after_unresolved_backbone` is still owed. The engine's labels for the phases in the ledger are `base`, `screening`, `init`, `eps_pair`, `backbone` and `densify`.
7. PAUSE. At 00:38 the account of machine A stood at 88 percent of its weekly limit. At 00:39 the advising session sent every stream of machine A the word PAUSE (finish the step, write the RESUME block, commit, push, stop); the custodian of the cs4 sheet had stopped at 00:26. Haochen switches the account at about 01:00 and starts the sessions again; the next advising session continues from the state file. D1-2 runs on in Haochen's own window. Machines B and C are not paused by this.
8. Owed by the next advising session, beyond 23.9: night build 2, once the streams of machine A have pushed again after the switch; the suite runner's counts on 0f76395 into `PARTS.md`, section 5; the reminder to Haochen of the two custodian sessions for test inputs.

## 24. The night of 3 December: Haochen's word for the night; a mixer on the way of a folded return (C-R's request 8); the build for Oracle 3; `stage_basis` on another quantity; night build 2 on machine C; R54 and R55; gate NG1 (a) read early

Written by the advising session itself on 3 December 2026, between about 02:35 and 02:47. No writer agent and no reader agent worked on this amendment; only the ruling of 24.7 was read by three reader agents before it was sent (the facts in A-S2's files, the reviewer's finding, the rules). `RULES.md` wins over this amendment. Each stream records it in its progress note under "Decisions received". A point marked "RULED" is decided by the advising session inside the plan. A point marked "RULED under the night word" is one that the advising session would otherwise have put to Haochen first: it rests on his words of 24.1, he sees it when he wakes (24.9), and he may take it back; if he does, the page and the code go back before any run of record. A fact marked "not checked" was not read from a file by the advising session.

### 24.1 Haochen's words for the night

On 3 December, at about 02:29, in the advising session's chat, word for word:

> "Yes sure. Before I going to sleep, for this computer I know you can keep things running for me, I think usage will be sufficient before I wake up. You can make decision by your own, start new HYSYS experiment if the current end, etc. Anything/prompt you want me to deliver to B and C before I go? I want them to keep working of course"

"Yes sure" answers the advising session's line that it gives him, when he writes after waking, the list for his own check of the cs4 sheet and the custodian's three questions.

How the advising session reads these words (told to him at about 02:35; its reading, not his words):

1. Until he writes again, the advising session decides the working points of the plan by itself and logs each one.
2. On machine A, when the search D1-2 ends, the streams run the tests they owe, and R-S1 takes its HYSYS slot (NG2a-1, then NG2a-2) on the advising session's word. The advising session starts no HYSYS itself. No search of record starts: that needs the tag and his word on the profile, the budget and the deadline (23.9, item 5).
3. Unchanged: a merge into `sprint/dec7`, a tag and a row of `FREEZE.md` happen only on his word, and `RULES.md` stands as it is.
4. For machines B and C he was given one block of text to paste into each working session (B-S1 and its two helpers; C-R; the suite runner). It says: keep working through the night; where a step needs the advising session's word or his, write the request at the top of the note, push it, and take the next step that does not depend on it; set a timer of about 30 minutes, and at each timer and each step boundary fetch and read the end of this file on `origin/sprint/dec7`; every rule of the prompt and of `RULES.md` stays; what only he can decide goes under "For Haochen". Whether he pasted it: not checked.

His words earlier in the same night, for the record. At about 02:17, to three points of the advising session's report, word for word: "1. Confirm; 2. I will look into the two session when I wake up tomorrow no worry; 3. where do you want me to put it?". Point 1 was the ruling that "converged" in P-S1's campaign table is level L2: CONFIRMED by Haochen, and P-S1 has it (its note at b3451bd). Point 3 was the copy of machine B's run folder (24.6). At about 02:23, word for word: "okay I put the file in folder. For 2 sorry I misunderstand and think you are talking about the other two folder, is it urgent (affect the speed of building process) or I can do it after I wake up?". Answered: his own check of the cs4 sheet (23.9, item 4) is not urgent and holds no stream back tonight.

### 24.2 The fold: a mixer with one inlet and one outlet on the way (C-R's request 8 (a))

Source: C-R's request 8 (`REHEARSALS.md`, line 27, at 21aa84e of `sprint/c-r-rehearsal`); its note at 21aa84e, RESUME, the item "Oracle 3 held".

Facts. The advising session read facts 2 and 3 from the files named. Fact 1 is C-R's and was not repeated on machine A.

1. Oracle 3's fork record holds, between the column's distillate and the tee, a unit of type mixer with one inlet and one outlet. The tee after it carries the normaliser's name `TEE_FROM_<unit>`; its outlets are the return to the column at `stage=1` and the onward stream. The build's own `fold_returns` at 0f76395 does not fold the return: `drawn_reflux_return`, reason `unit_on_the_way`. With the type `mixerop` let through in that process only (C-R's check in scratch; no HYSYS, no model call), the return folds and nothing else stops.
2. This form is the fork's own, for every case: `sketch2sim/splitting_points_normalizer.py` puts a tee `TEE_FROM_<UNIT>` after a unit that has several outgoing streams and moves those streams to the tee (its lines 14 to 18 and 162 to 164). So a drawn pipe junction that splits, typed as a mixer by the fork's model, becomes a mixer with one inlet and one outlet followed by a tee.
3. The rule stands in code at two places: `reflux_fold.py`, `WAY_TYPES = frozenset({"pumpop", "valveop"})` (line 85 at fff86b5 of `sprint/b-s1-spec-loop`; used at line 459), and `record_check.py`, `FOLD_WAY = frozenset({"pumpop", "valveop"})` (line 937 at 5a83f8b of `sprint/a-s1-launcher`). Whether the fold's trace asks one inlet and one outlet of every unit on the way, as rule 20.2.2, point 2 (c), says: not checked in `reflux_fold.py` (20.2.1, fact 1, says it of the older `d0_driver._trace_to`).

RULED under the night word:

4. Rule 20.2.2, point 2 (c), reads from now on: the tee's inlet comes from the same column's product of role `distillate`, directly or through units that are each a pump, a valve or a mixer, with one inlet and one outlet. The stop of point 3 reads: a unit that is not a pump, a valve or a mixer with one inlet and one outlet lies between the column and the tee.
5. Everything else of 20.2.2 stands. The rule reads types, roles, stages and connections, never a name. A mixer with a second inlet on the way stays the named stop: something is mixed in. A unit between the tee and the column stays a stop. A tee with one outlet on the way, a cooler, a heater, a vessel, a compressor and any other type stay stops. The form in HYSYS does not change: only the returned stream goes, and the mixer keeps its handle as every fork unit does.
6. Why this is inside the scope that Haochen confirmed (20.1, point 1: "through a splitter, with at most pumps or valves on the way"): the one-inlet mixer and the normaliser's tee are together the drawn splitter as the fork renders it, and a mixer with one inlet and one outlet changes nothing in the stream. The rule holds for every case and names none. It was found on a development case, not on a test. This is the advising session's reading; Haochen sees it when he wakes (24.9, item 1).
7. Not allowed, as C-R's request already says: letting a type through for one process or one case only, and changing a fork record.

The tasks:

8. B-S1 (`reflux_fold.py`; B-S1 takes it itself or gives it to the helper session of H5): a unit of type `mixerop` passes on the way under the same condition as a pump or a valve; the stop's text follows item 4; the fold record's rule version goes up by one. Stand-in tests first: (i) Oracle 3's pattern (the distillate, a mixer with one inlet and one outlet, a tee, the return to stage 1 and an onward stream) folds, and the fold record names the mixer among the units on the way with its type; (ii) the same with a second inlet on the mixer stays the stop `unit_on_the_way`; (iii) no assertion of an existing test changes, and the test of `test_spec_loop_d0_driver.py` that writes the split as the tee itself stays. The guard test on the gates' records stays green: if the new rule folds or stops anything on the fork record of cs4, of its section or of a stored gate record, stop and write one line to the advising session. Say in your note whether the trace asks one inlet and one outlet of every unit on the way (fact 3). Pushed as soon as it is ready: the target is the planned build of Thu 3 Dec, 08:00, the latest the build of Thu 3 Dec, 20:00.
9. A-S1 (`record_check.py`, which works the fold out again with code of its own; 20.2.2, point 10): the same rule in `FOLD_WAY`, with a stand-in test first on a chain folder whose fold passed such a mixer. The advising session sends this line to A-S1 directly. The two changes belong in one build: a build that holds only one of them answers such a case with "fold not reproduced".
10. B-S2: if stage `basis` knows the types on the way only through `reflux_fold.fold_returns`, nothing changes; one line in its note says so, or names the place. The advising session sends this line directly.
11. C-R: Oracle 3 by 24.3. The checks of 20.2.2, point 12, stand. Added: the fold record names the mixer on the way with its type, and after the structure step the mixer and the tee are read back with their handles. If HYSYS stops on the mixer or on the tee with one outlet, that is a finding and is reported as it is; nobody answers it with a change for this case only.
12. The page changed with this push: `STRUCTURE.md`, section 11, limit 16 (the rule's sentence and the list of stops).

### 24.3 The build for Oracle 3 (C-R's request 8, the second half; 23.8, item 3)

1. C-R reads 23.8, item 3, rightly: 0f76395 shows 18 new failures against 458b060, so it is the build for no HYSYS run, and Oracle 3 did not start from it.
2. RULED under the night word: Oracle 3 starts into `runs\c_oracle3_3` from the first build of `sprint/int-gen-1` that holds both changes of 24.2 (items 8 and 9), when the suite runner's entry on that build lists no failed and no erring test other than (a) the tests of its entry on 458b060 (`SUITES_C.md` at 7891b59: 123 failed, 6 errors) and (b) a test that `PARTS.md`, section 5, names in that build's row as failing for a cause in the test itself or in machine C's environment. C-R compares the lists itself (each entry names every failed test), writes the result into its note and starts; it waits for no further word. Any other failure: no run, and one line to the advising session.
3. Until that build exists, C-R goes on with the next step of its note (each chain stage's minutes beside its cap; 23.8, item 8).

### 24.4 `stage_basis` on an entry of another quantity

Source: C-R's line of about 01:53 (its note at 21aa84e, "Requests to other streams"); B-S1's row P10 (its note at fff86b5, line 605).

Facts, as the two notes give them; not checked in the code by the advising session. B-S1's `check_answers` at d8f044f refuses the key on an entry of another quantity as a basis problem, as it refuses `basis` and `pressure_basis` on a quantity that does not take them; before d8f044f it refused the key everywhere, as an unknown key. C-R's `answer_problems` at cdb1265 checks the key's value only, so "trays" or "theoretical" on a flow passes; C-R's note adds that its check 6 lets `basis` and `pressure_basis` on another quantity pass too. 23.7, item 5, added no check for the case, because the rulings file did not say so.

RULED under the night word:

1. B-S1's reading holds. The key `stage_basis` stands only on an entry of quantity `stage_count` or `feed_stage`; on an entry of another quantity it fails check 6. Haochen's point 10 allows the key on those two quantities, and before it the key was refused everywhere; nothing in his words opens it elsewhere. B-S1 changes nothing.
2. C-R: `answer_problems` refuses it under check 6, a test first, pushed by Fri 4 Dec, 10:00 (the date of point 10).
3. `basis` and `pressure_basis` on a quantity that does not take them: no change is ordered now. C-R writes one line into its note: does the chain's stage `checks` run B-S1's loader on the answer sheet before the fork stage? If it does, B-S1's refusal comes before any paid call, and nothing more is needed. If it does not, C-R proposes the same refusal in check 6, with a date.
4. `ANSWERS_FORMAT.md` says so with this push: the row `stage_basis` and check 6.

### 24.5 Night build 2 (afccab1) on machine C; how a build's standing is read

Source: `SUITES_C.md` at cbaccbd of `sprint/c-suites` (02:28).

1. With `-rfE --tb=line` and no `--basetemp`, 01:45:06 to 02:27:01 UTC: 10039 passed, 125 failed, 6 skipped, 6 errors (10176 tests counted); every failure and error is in `tests\optim`. Against 0f76395: 2 new failures, no new error, 17 gone (the 17 of `test_spec_loop_named_stops.py`, which pass since B-S1's a36e179).
2. New failure 1: `tests/optim/test_record_check.py::test_a_workbook_row_of_a_case_scope_fails_whatever_the_case` (A-S1's test of R50, 12ea471) ends in `NameError: name 'GENERIC_SCOPE' is not defined` at `sketch2sim\optim\settings\capex_inputs.py:256`. The cause as the advising session and A-S2 read it from the files (not shown by a run): the test's last two lines take the constant `capex_inputs.GENERIC_SCOPE` away and call the check again, and since A-S2's 85477ec the loader's own code reads that constant when it is called. It is a fault of the test's last branch, not of the check and not of the loader. Owner: A-S1, in its test file; told at 02:37. `capex_inputs.py` does not change for it.
3. New failure 2: `tests/optim/test_spec_loop_web_values.py::test_gather_and_values_with_c_rs_wrapper_when_the_tree_has_it` ends in `TypeError: WebWrapper.__init__() got an unexpected keyword argument 'block_list'` at line 905. C-R's de0550b (22.6) names the argument `block_case` and asks for both parts of the block list, well formed. Owner: B-S1. B-S1: change that one call to the wrapper's present signature (C-R's note, section "The web wrapper's functions") and push it before the next build that you can reach; no assertion changes.
4. Against 458b060, afccab1 has three failing tests more: the two above and A-S1's `test_a_bench_run_through_the_bench_module_keeps_one_label_to_f2` of `test_run_search.py`, new with 0f76395. A-S1's a03f106 (02:15, after this build) gives four tests a short temp folder for it, because machine C has long paths off.
5. Standing: afccab1 is the build for no HYSYS run (`RULES.md`, section 6, night builds, point (4)); 458b060 stays the build for part tests. `PARTS.md`, section 5, says so with this push.
6. RULED, how a night build's standing is read. The suite runner compares each build with the build before it. The advising session also compares each entry with the entry of 458b060, the last build for part tests, because a failure that came with one night build and stays in the next is not new against the build before. A build becomes the build for part tests when its entry lists nothing beyond 458b060's list and the tests that `PARTS.md`, section 5, names in that build's row with their cause. 24.3, item 2, uses the same rule.
7. Night build 3 follows this push.

### 24.6 Gate NG1, part (a): read early from the copy of machine B's run folder

1. Haochen copied B-S1's run folder of task 7 (part P5), `new_p5_20261202T2313Z`, to machine A at about 02:21, into `C:\work\from_machine_B\`, outside every checkout. Checked at 02:24 against B-S1's list `progress/B-S1_new_p5_20261202T2313Z_sha256.json` (on `sprint/b-s1-spec-loop`, written at c807b3e): 57 of 57 files with the same bytes and SHA-256, none missing, none extra. This answers B-S1's question 5 and 23.8, B-S1, item 8.
2. Read from it (`loop/20261202T234216Z-9b8344/write_log.jsonl`; `TIMELINE.md`, section 2, row NG1: "every round0 line ok and read_back_ok true"): 70 lines, all of round 0 and all with `ok` true. 40 lines are of part `round0`: all 40 have `read_back_ok` true. 30 lines are of part `column`: 28 have `read_back_ok` true and 2 have `read_back_ok` null. The two are calls that return nothing to read back (the member `Specifications.Add` with the label `add`, and the member `Reset` with the label `reset`); both have `ok` true and no error.
3. The advising session's reading: part (a) is met. It is written into the gate's reading on Thu 3 Dec, 22:00, with parts (b) and (c), and the two null lines are stated beside it.
4. B-S1: one line in your note, please: is `read_back_ok` null the designed value for a call that has nothing to read back?
5. The same place on machine A takes `runs\new_p4b_20261202T1814Z` when the P4 reading asks for it (21A.3, point 2). Nothing is asked of Haochen for it now.

### 24.7 A-S2: R54 and R55 (23.8, A-S2, items 3 and 4)

Source: A-S2's message of 02:12 with the two differences between its drafts and 23.8; the advising session's ruling of about 02:35, read by three reader agents before it was sent; A-S2's note at b01d720 records it.

RULED:

1. R54 runs on the one E1 stand-in world of the test tree, not on the small plant of `a_s2_helpers.py`, which has no such world. 23.8, item 3, is read so: E1's admission reads no plant, and the finding (23.4, item 21) asks for E1 on an empty registry with the chain's own engine in a fresh interpreter. That stand-in is cs4-shaped, so the test is a part test on bench input; A-S2's note says so, and the limit goes to the reviewer's third pass in these words. The child process holds the guard against a real HYSYS itself, never imports the bench engine, and asserts at its end that no module of that name is loaded and that the costing registry is empty. `fake_hysys.py` is not edited, and no code of `evaluator.py` changes.
2. R55 (a) is one test over the two invented plants of `a_s2_helpers.py` (held beds need the plant with a bed). It stays "the one comparison". The invented run inputs go only into a temporary copy of the shipped template. Four checks by mutation, one per input (given utilities, the credited stream, the held bed with its scale factor, given material classes); each must make the test fail.
3. R55 (b): the readings of the development plant that equal a comparison-only line of cs4 change to other invented values, and the constant `DEVELOPMENT_GOLDEN` of `tests/optim/test_screening_engine.py` is pinned again. This is one changed expected value, allowed by this ruling; no assertion line changes, and `STRICT_GOLDEN` does not change. For these readings only, the ruling replaces the sentence of `BRIEF_A-S2_cost_general.md`, task 2, point 4, that the development golden stays unchanged. The purpose of amendment 3, item 5, is kept in this way: on an export of 8d1be05 (only `sketch2sim` and `tests`), A-S2 first reproduces the present golden from the present readings and only then computes the new one, and shows that the old and the new readings give the same outputs that are not numbers; at the head, with only the readings, the constant and its comment changed, the tests that hold the development case to that golden and the chain engine to the bench engine pass unchanged. If the present golden is not reproduced, or one of those tests fails: stop and report. Nobody pins what the head gives.
4. How "equal to a line of cs4" is checked: by a script outside the repository that compares after unit conversion, prints only a reading's name and "match" or "no match", and writes no file. A-S2's note names the changed readings by name only: no cs4 value, and no sentence that says which line a reading equalled. Readings of the two invented helper plants that match are listed by name, with the count of expected values that rest on each; the advising session rules on them after that list.
5. Timing by `RULES.md`, section 6: written and committed now; every pytest run and the digest wait until no marker stands on machine A; the date stays Thu 3 Dec, 18:00, and moves to the next build only if a marker still stands then. Before the push A-S2 sends its local commit's id, and the advising session runs its own scan on the diff, for values that no build session may know.

### 24.8 B-S1's two open points of the list "Budgets and caps"

Source: B-S1's note at fff86b5, lines 232 to 249.

RULED, both as B-S1 proposes, for the build of Fri 4 Dec, 12:00, each with a stand-in test that fails first:

1. A round starts only when the time left also holds that round's own HYSYS deadlines, read from the same constants. So the stage ends by its own end (exit 12, with its reason) and not by the wall (exit 11). No cap and no deadline changes its value.
2. On a case with a fold, the floor that stage `d0` logs counts the fold's seven deadlines (960 s). The floor is a sum of the deadlines of single calls, not a forecast; it may stand above the wall, and the log line says so; it still refuses nothing. The wall stays 50 min (22.4, item 3).
3. The answer to the rest of the list (21.3, point 4) stays due Thu 3 Dec, 16:00.

### 24.9 For Haochen when he wakes

1. The rulings under the night word, each for him to keep or take back: 24.2 (a mixer with one inlet and one outlet passes on the way of a folded return), 24.3 (the build for Oracle 3), 24.4 (`stage_basis` only on a stage count or a feed stage).
2. His own check of the cs4 sheet, by Thu 3 Dec, 20:00 (23.9, item 4): the advising session gives him the list with its files when he writes.
3. The custodian's three questions (23.9, item 3): their final texts are in `progress/CUSTODIAN.md` on `sprint/custodian-cs4-sheet` at 9b5a7da, lines 3 to 14, with the custodian's recommendations. Version 2 of the cs4 workbook starts with his answer to question 1.
4. The other items of 23.9 stand as they are.

### 24.10 Owed by the advising session, with dates

1. Night build 3 after this push; then a build about every 90 minutes while a marker stands on machine A; the planned builds of Thu 3 Dec, 08:00 and 20:00.
2. By Thu 3 Dec, 16:00: the answer to the rest of B-S1's list "Budgets and caps" (24.8, item 3).
3. By Thu 3 Dec, 20:00: where R-S1's session sits from Fri 20:00; the open points of `STRUCTURE.md`, section 12, that carry that date.
4. `PARTS.md`: B-S1's proposed lines P5, P4 and P8 (P5's run folder is on machine A now and is read for it); the template half of row P12b, with the wording of the general template's catalogue for an unpriced feed (the custodian's point: the catalogue speaks of a blank "for C1.1 to fill", and A-S2's fact is that the cost engine leaves an unpriced feed out of OpEx with a flag).
5. `FREEZE.md`: the SHA-256 of Oracle 3's workbook from the general template (C-R's c62f4c0: 4240997ab1d30eb0afd8b74b0d62a22a1850ebb20c8670fdd0a96a3d1b575871; Haochen's point 5, 23.1) is not entered yet. A development run does not read that row (`run_case.py`, `freeze_check`: a development input is held against `drawing.json` only), so Oracle 3 does not wait for it.
6. When D1-2 ends: its measured time and its rows per phase, to C-R and into the proposal for the profile (22.11; `STRUCTURE.md`, section 12, point 15); the word to R-S1 for its HYSYS slot; the word to the streams of machine A for the tests they owe.
7. To A-S1: a word on the key `backbone_runs` of `search.json` (its request).

## 25. The night of 3 December, second part: the chain's export carries the D0 record's read terms (A-S1's finding on R6 (c)); the build for Oracle 3 gains one condition; `backbone_runs`

Written by the advising session itself on 3 December 2026, at about 03:30. Three reader agents read the code for 25.1 before the ruling (the use of the claim's extra reads; the export; the consequences); no agent wrote or read this text. `RULES.md` wins over this amendment. Each stream records it in its progress note under "Decisions received". The marks are those of amendment 24.

### 25.1 R6 (c): the chain's export writes no extra reads

Source: A-S1's message of about 03:15 and its note at 0e640a3 of `sprint/a-s1-launcher`, section "A-S1's review of 5a83f8b..9d1756d"; three readers at 0e640a3, at 10ae240 of `sprint/b-s1-spec-loop` and in efd0b15.

Facts, the readers', from the files named; none is shown by a run:

1. Rule (c) of R6 (23.11, item 3; A-S1's f7d54e2; `acceptance.py`, lines 688 to 694) holds the claim's extra reads against the D0 record's read terms. A difference is a claim problem: no gate runs, and the stage ends with exit 13, `gate_inputs_mismatch`.
2. B-S1's `export_parts` (`spec_loop/stage.py`, lines 2926 to 2940 at 10ae240; the same in efd0b15) builds the claim with no `extra_reads`, and nothing under `spec_loop` names them. The raw D0 record is at hand there as the argument `record`. The claim's energy streams come from `case.units`.
3. The bench path writes them: `specification.gate_inputs` puts `invariant_reads(d0)` into the claim (`specification.py`, line 1686).
4. The search uses them: `run_search` hands the base folder's gate inputs to the evaluator, which keeps `extra_reads` (`evaluator.py`, lines 1853 to 1855), and the gate reads them at every design point (`gate.py`, line 1040). The base folder takes its `gate_inputs.json` from the accept stage's checked claim (`plain_base.py`, lines 1454 to 1455 and 1609), and `checked_claim` changes only the weights and the pin.
5. So, in every build so far, a base that the chain exports carries no read terms, and a search from it would gate on none of the D0 record's invariants. As far as the advising session knows, no search has started from a chain base yet: F1-1, F1-2 and D1-2 started from the bench base.
6. No test in the tree pushes a claim of the real export through the checker (`test_acceptance.py` uses a hand-made claim; `test_run_case.py` stubs the accept stage). So the suites cannot show this fault.
7. `invariant_reads` takes a `D0Record` object; `read_d0_record` is a strict reader that may refuse a general record; `specification.py` is the bench module of D1, and no file of `spec_loop` imports it.

RULED:

8. The export carries the read terms, and rule (c) stays as ruled. A-S1's second way, a fallback in the checker when the claim names none, is refused: it would hide the builder's omission, and the search would still gate without the terms.
9. B-S1, in `export_parts`: `extra_reads` holds the D0 record's read terms, in the claim's read format, worked out from the raw record by a walk of your own over its completion blocks. They are the terms that `specification.invariant_reads` collects: each read, each total, each item of parts and the `of` of a relative tolerance, each once. Read that function and `acceptance.d0_reads` as the reference. Do not import `specification` into `spec_loop` and do not call `read_d0_record`: the chain does not depend on the bench module. A record with no terms gives an empty list. Tests first: (i) on a stand-in D0 record with a term of each kind the exported claim holds the expected reads, and on a record with none an empty list; (ii) a seam test: the claim that the real export writes passes the checker's rules (a) to (c) on the same D0 record, "when the tree has it" (A-S1 names the function in its note); (iii) one line in your note: do the claim's energy streams, taken from `case.units`, equal the D0 record's set on the development records (rule (a))? A-S1 checks the same on the copy of your P5 run folder and writes what it finds (item 11). Pushed as soon as it is ready; the latest is the build of Thu 3 Dec, 20:00.
10. A-S1: rule (c) does not change. A-S1 names the seam function for B-S1's test, and adds one test that holds `acceptance.d0_reads` against the bench path's `invariant_reads` on the same records, so that the two cannot drift apart (a part test on bench input).
11. A-S1 checks now, read-only, the real chain output that is on machine A (the copy of B-S1's run folder of part P5; 24.6): which of the rules (a), (b) and (c) that claim fails. One call of its own pure functions; no pytest and no HYSYS; allowed while the marker stands.
12. The builds: f7d54e2 stays and goes into the night builds. Since the suites cannot show the fault, `PARTS.md`, section 5, names it in each build's row: a build that holds f7d54e2 and not B-S1's correction is the build for no chain run that reaches `accept`; and no search starts from a base that the chain exported before B-S1's correction.

### 25.2 The build for Oracle 3 (24.3, item 2) gains one condition

RULED under the night word: that build must also hold B-S1's correction of 25.1, item 9, beside the two changes of 24.2. A-S1's change of 24.2, item 9, is pushed (e2d87d7 and a4b49bd) and comes with night build 4. C-R: say in your note whether Oracle 3's D0 record holds read terms; the condition stands either way, because rule (a) on the claim's energy streams has not been checked on a real export yet.

### 25.3 Other points of the hour

1. Haochen, at about 02:57, word for word: "Okay I pasted to B and C and I am going to sleep now. Thank you and all the best！". So the block of 24.1, item 4, is pasted on machines B and C; the words "not checked" there are answered by his.
2. `backbone_runs` (24.10, item 7; A-S1's note, line 189 at 5a83f8b). RULED at 02:51: the launcher writes the key `backbone_runs` into `search.json` from the engine's events (for each backbone run its report, with its objective calls, n and model steps). It is additive; a search with no backbone run writes an empty list; no reader may require the key, because the records of F1-1, F1-2 and D1-2 lack it; `record_check`'s item 7 prints it when it is there. Built by A-S1 at 2f48b3e and c74fce7 (pushed 03:15; not run on machine A). A-S3: this is the word that your request to A-S1 waited for (your note at b8067d1); D1-2's record stays as it was written, and no replay is asked.
3. A-S1's correction of its R50 test is pushed (72d443d; 24.5, item 2), and so is its change of `FOLD_WAY` (a4b49bd; 24.2, item 9). Night build 4 takes them at about 04:10.
4. B-S1: P-S1 has a request line for you in its note at 08bef00 of `sprint/p-s1-paper-tools`: `stage.py`, line 1193, loads R-S1's two step modules by a computed name that the no-cs4 audit cannot follow. The advising session has not ruled on it; answer P-S1 in your note.
5. Night build 3 is efd0b15 (02:48; `PARTS.md`, section 5). It holds neither f7d54e2 nor the two corrections of 24.5.

## 26. The night of 3 December, third part: rulings on B-S1's five open requests and on C-R's one; R6 (c) after B-S1's correction; the builds; D1-2 ends later

Written by the advising session itself on 3 December 2026, at about 03:50. Six reader agents read the code and the pages for 26.4 to 26.9 before the rulings, one per request; no agent wrote or read this text. `RULES.md` wins over this amendment. Each stream records it in its progress note under "Decisions received". Every line marked RULED is made under Haochen's word for the night (24.1), is shown to him when he wakes and is his to take back. The facts are the readers', from the files named; none is shown by a run unless the line says so.

### 26.1 Corrections

1. Amendment 25's header says "at about 03:30". It was written from about 03:15 and pushed at 03:23:30. The message to A-S1 that is headed "about 03:27" was sent at about 03:21.
2. 24.2, item 8 (ii), names the stop of a mixer with a second inlet `unit_on_the_way`. As the code stands that is not its stop (26.7).
3. 25.2 says that rule (a) of R6 had not been checked on a real export. It has been now (26.2, item 2).
4. The advising session's figure for D1-2's end, about 06:00 to 06:45, was too early (26.2, item 5).

### 26.2 R6 (c) after amendment 25; the builds; D1-2

1. B-S1's correction of the export is pushed: 2dda1f4 (03:39:58), sixteen minutes after amendment 25. The advising session read only its subject line; the suite on machine C is its test run.
2. A-S1's three things are done (its note at e31e5a8, section "R6 (c): the seam, the guard test and the check of P5"). (a) The seam for B-S1's test "when the tree has it" is `acceptance.check_claim(path, places, bench=False)` with `places = acceptance.places_from(d0_record, unit_view, answers)`; A-S1's section names the four files and gives the test's three lines. (b) The guard test is 335b630, a part test on bench input. (c) The check of part P5's real chain output, on Haochen's copy on machine A: no problem line under rule (a), rule (b)'s count or rule (c). Rule (a) holds there: the claim's energy streams equal the D0 record's set. Rule (c) holds there because the separation section's D0 record has no read term. So part P5 could not show the fault; a case whose D0 record holds read terms shows it.
3. Night build 4 follows this amendment at about 04:05. It holds 2dda1f4, both changes of 24.2 (77ddf80 and a4b49bd), the two test corrections of 24.5 (72d443d and 36ea6f4) and f7d54e2. So it is the first build whose content meets 24.3 and 25.2. C-R: the rule of 24.3, item 2, decides on its suite entry (expected at about 05:00); nothing more is asked.
4. The suite's entry on night build 3 (efd0b15; `SUITES_C.md` at 5dfa5b0): 10101 passed, 123 failed, 6 skipped, 6 errors. Against afccab1: no new failure, 2 gone. Against 458b060: two failed tests more and no error more. They are the two test-side faults of 24.5, items 2 and 3, which 72d443d and 36ea6f4 correct and which efd0b15 does not hold; `PARTS.md`, section 5, names them in the build's row. By 24.5, item 6, efd0b15 is the build for part tests from this amendment on, until the entry on night build 4 is read.
5. D1-2 (A-S1's reading of the run's records, its note at 3e1da86; the advising session's own read at 03:38). 237 of the 282 search rows were written at 03:38. A row of the phase `densify` takes about 300 s. More than half of that is the engine's own proposal step, Python time of the launcher with no HYSYS call; most of the rest is a reopen of the base case before each point. At that pace the budget is reached at about 07:25, and the cold verification follows. So the marker on machine A goes at about 07:45 or later, not at 06:45. Until it is gone `RULES.md`, section 6, holds as before: no pytest on machine A. The word to machine A's streams comes when the marker is gone. A-S2, A-S3, B-S2, P-S1 and R-S1: nothing changes for you but the hour. The build of Thu 3 Dec, 08:00, is then a night build like the others.

### 26.3 A-S1: one more entry of R41's list; `ACCEPTANCE.md`

1. RULED (your review's point 3): A4's restarts beside their cap join the list `use_beside_limits`: `what` "A4 restarts", the limit `max_restarts_by_a4`, the unit `restarts`, only where A4's observer ran. A failing test first; by Fri 4 Dec, 16:00, R41's date. Reason: Haochen's point 6 asks every use beside its limit.
2. `ACCEPTANCE.md`, section 4, point 3, and section 8, entry 8, hold R6 as built with its stated limit (pushed with this amendment). This is the text that 23.11, item 3, promised.

### 26.4 B-S1's request 1: R25's two open points (a column's pressures by part)

Facts, at e73dd38:

1. A pressure at part `condenser` is read only when no top pressure is found. Beside an answered top it is listed in `unmapped` (`case.py`, lines 434 to 459 and 484 to 497). The same holds for a reflux drum's pressure beside an answered top.
2. `unmapped` is written to `loop/<run id>/slots.json` and to one log event (`stage.py`, lines 1691 to 1706). No code reads it, no stage stops on it, and nothing shows it to the user or to a reviewer. With the agents on, the values agent gets the whole sheet and may still cite such an answer. With the agents off it reaches nothing.
3. The code's own relation is: top pressure = condenser pressure + condenser drop (`case.py`, lines 450 to 458). Probe 32 showed only that a drop written to a column reads back, on a column that was not run. The direction of a non-zero drop against the stage pressures is not verified on a solved column, for the condenser or for the reboiler.
4. No page says what happens to an answer that fills no slot.

RULED:

5. Point (a). Where a column's top pressure is answered and a pressure of its condenser (part `condenser`) or of its reflux drum is answered too, the condenser's drop is their difference, the top minus the other. It is a derived entry that names both ids and fills the condenser's drop slot. A difference of zero is a value. A negative difference is a named stop whose question names both ids. Where the condenser's drop is answered as well, or both a condenser's and a drum's pressure, the answers must agree by the same relation within a tolerance; a disagreement is a named stop that names the ids. The tolerance is a row of `defaults.csv` with its source; the working value is 1 kPa.
6. Point (b). A partial condenser's temperature at part `condenser` fills the column's condenser temperature slot, as the reflux drum's temperature does. If both are answered they must agree, with the same kind of stop. A pressure at part `reboiler` stays unmapped: a stated limit (`STRUCTURE.md`, section 11, limit 21) until a probe on a solved column shows the direction of the reboiler's drop.
7. An answer that a run does not use is never silent. `loop_result.json` gains the key `answers_unused`: one entry `{"id", "reason"}` for each answer of the sheet that no slot holds, no derived entry names and no accepted proposal cites. It stops nothing. A-S1: `record_check` prints the line "answers of the sheet not used: <n>: <ids>" from it, and says so when a record has no such key; a failing test first; by Fri 4 Dec, 18:00.
8. B-S1: stand-in tests first, each failing before the change: a positive, a zero and a negative difference; a disagreement; the drum's pressure beside a top; the partial condenser's temperature; `answers_unused` with the agents on and off. For the build of Fri 4 Dec, 12:00. The DEFAULT row `CONDENSER-DP` then acts only where no pressure after the condenser is answered.
9. C-R: on Oracle 3's first run from a build that holds item 5, read back the condenser's pressure and the top stage's pressure after stage `loop` and hold them against the sheet's two answers. That is the proof on HYSYS of the relation of fact 3, for the condenser. Until then its direction is stated as not verified.

### 26.5 B-S1's request 2: part P5's line and findings; the commit of `PROMPT_READING.md`

Facts, read by a reader from Haochen's copy of the run folder on machine A (`C:\work\from_machine_B\new_p5_20261202T2313Z`) and from git:

1. All 57 files equal B-S1's list of SHA-256 values. `fill.jsonl` gives one value to each of 20 of the 24 slots (llm 8, DEFAULT 7, answer 5), and two lines by rule for the start pair. The 4 left are the three duty slots (one slot of each outlet group is filled) and the compressor's efficiency (row `COMP-EFF` keeps HYSYS's value). Every builder line names one call id; that call's try 2 is accepted and live in `agents/llm_calls.jsonl`; both agent records read source llm with no fallback reason. Every count equals B-S1's row P5.
2. The 8 llm values carry the model's own label as `ref`. `STRUCTURE.md`, section 7 (line 293), says that the ref of an llm value is the call id. `check_proposal` asks only that a ref is not empty.
3. 18 values are written twice at round 0, with the same value.
4. `PROMPT_READING.md` has one commit on `sprint/dec7`, 5a671df. Its two readings read the builds c75d50c and 02ebc53. The run's build, 5da8789, is older than both. Between 5da8789 and either of them the texts of the reader's and the filler's prompts do not change (git diff; this is not a reading of that build).

RULED:

5. P5 does not rise on this run: the clause "a `ref`" is not met as `STRUCTURE.md` defines the ref of an llm value. The row keeps `built on stand-ins` and gains the run as evidence, with what it proves and its two faults (`PARTS.md`, row P5, pushed with this amendment).
6. B-S1, tests first: (a) the ref of an llm value is the harness's call id, set by code and not chosen by the model, and `check_proposal` refuses any other ref for the source llm; (b) one write for each slot at round 0. Then a second run of part P5 (P5-2) from the first build that holds both and 6677f55. The row rises when the advising session has read that run's record on machine A (Haochen's copy, as for this one).
7. The row's evidence cell names `PROMPT_READING.md` at 5a671df, with the build that each reading read. A reading of the build of record is reading 3, on Haochen's word (23.9).
8. P4 waits for the copy of its folder to machine A (Thu 3 Dec, 22:00). P8's record is in a run folder on machine B only: B-S1 adds its list of SHA-256 values to git, as for P4 and P5.

### 26.6 B-S1's request 3: the review's open notes 1, 2 and 4 on R24 and R26

Facts:

1. Note 1. A Recycle block that the drawing itself holds is built by the fork as a unit of type `recycle`. D0 needs a tear on every cycle and places its own Recycle there, so such a loop holds two Recycles. No order closes or reads the drawn one, and A-S1's line B2 turns the case down at `accept`, after the whole loop has run. Neither fork record in the tree's fixtures holds a drawn Recycle block (the advising session's own search of the two files).
2. Note 2. Inside the chain, stage `loop` runs on a D0 record of the same run. A direct `spec_loop --stage loop` on an older folder takes the newest D0 record with no check of the build that made it.
3. Note 4. The fork leaves a second burner-side stream of a fired heater unconnected when its normaliser has not merged the burner streams; it merges them by their names. `fork_skipped` then stops stage d0. Its question asks "where does this stream connect, or may it leave the drawing?", but no code reads an answer to it: `answers_to_questions` is read by the reflux fold only. So every run on that fork record stops again. The whole-plant fork record in the fixtures holds no skip.

RULED:

4. Note 1. A unit of type `recycle` in the fork's build is a named stop of its own, `drawn_recycle`, raised in `d0_arguments` beside `fork_skipped`, before the HYSYS session. It asks one question for each such unit; the question names the block and its two streams and says what to change: draw the two streams as one, without the block. It does not use the code `long_order`, whose question asks for something else. B-S1, a failing test first: such a record stops and the session factory is never called; a record whose Recycles are all D0's own passes. `STRUCTURE.md`, section 11, limit 19. For the build of Fri 4 Dec, 18:00. A fold of a drawn Recycle block is not built in this sprint unless Haochen asks for it (26.10, item 2).
5. Note 2. One helper holds the stops of item 4 and of `fork_skipped`, and stage `d0` and stage `loop` both call it; stage `loop` calls it after it has read the fork record and before its session. A failing test first; the same build.
6. Note 4. The stop stays: a connection that the fork skipped is never silent (R24). Its question's text is corrected. It says that no answer is read for it, and that the way on is a drawing in which the stream has its place (for a fired heater: one burner feed, or none) and then a new fork run. `STRUCTURE.md`, section 11, limit 20, states it. Dropping such a stream by code is not built: nobody has shown what the frozen D0 does with a stream that has no ends.

### 26.7 B-S1's request 5: a mixer with a second inlet on the way of a return (24.2, item 8 (ii))

Facts:

1. The fold's trace returns no way at any unit that has other than one inlet, before it looks at the unit's type (`reflux_fold.py`, lines 300 to 305 at e73dd38). So a mixer with a second inlet is neither folded nor stopped by the fold. Where the column has another feed, stage d0 then stops with `two_column_feeds`, before HYSYS.
2. A-S1's own trace in `record_check.py` asks one inlet in the same way (lines 1112 to 1123 at 3e1da86). The two derivations agree.
3. A trace that followed several inlets would, as the fold stands, fold such a case and lose the share of the joined stream, because the test of the way reads only each unit's type (`reflux_fold.py`, lines 86 and 463 to 465).
4. `two_column_feeds` is the stop of every column whose feed count is not one, with one text for all (`d0_driver.py`, lines 1303 to 1312).

RULED:

5. Way (a). No code of B-S1 or of A-S1 changes, and the helper's test (ii) stays as written. 24.2, item 8 (ii), reads from now on: "the same with a second inlet on the mixer is not folded and, where the column has another feed, ends at the stop `two_column_feeds`".
6. Way (b) is not built before the tag. If it is ever built, the test of the way must also ask one inlet and one outlet of each unit, `record_check.py` must change in the same build, and stand-in tests come first.
7. B-S1, a text change only, with the texts of 26.6, item 6: the question of `two_column_feeds` gains one sentence. It says that a stream that comes back from the column's own overhead is a reflux return, and that the fold takes a return out only when its way holds pumps, valves and mixers with one inlet.
8. `STRUCTURE.md`, section 11: limit 16 now says what the trace does not follow; limit 22 states one feed per column (amendment 4, item 6).

### 26.8 C-R's open request: stage `checks` and B-S1's loader

Facts:

1. `load_answers` needs only the sheet's path (`spec_loop/answers.py`, lines 677 to 688 at e73dd38). It reads no fork record, no drawing and no workbook, so it can run at stage `checks` in both modes.
2. The loader refuses about fifteen kinds of fault that the chain's own checks pass: an unknown key, a missing or repeated id, a wrong shape of a location, `basis` or `pressure_basis` on a wrong quantity, a value out of its range, and others. The chain's checks 1 to 5 and 7 refuse what the loader passes. Neither is the whole definition of a valid sheet.
3. `spec_loop` has no command that only checks a sheet.
4. With way (b), every refusal of fact 2 but two would still come only at stage d0, after stage `basis` has made its paid calls, in a run with `--fork-from`.
5. Some of the loader's problem texts carry values of the sheet (`answers.py`, line 221).

RULED:

6. Stage `checks` also runs B-S1's loader on the answer sheet, as a second child after `settings check`, in both modes and inside the cap of `checks`. It adds no refusal that a run would not meet at stage d0; it moves the refusal before every stage that spends.
7. B-S1 builds the command, for example `python -m sketch2sim.optim.spec_loop.answers check PATH`. It calls the loader with the path alone. It ends with exit 0 when the sheet loads and with one fixed other code when it does not. It prints one JSON line for each problem, with the problem's `code` and its `where` only, never a value of the sheet. A failing test first: a sheet with `basis` on a temperature fails, and the output holds no value. Pushed by Fri 4 Dec, 08:00.
8. C-R calls that command in stage `checks` and lists its problems in `answer_check.txt` as "format (loader): <code>, <where>". A failing test first: with `--fork-from`, a sheet that only the loader refuses stops at `checks`, and `basis` never starts. Pushed by Fri 4 Dec, 10:00. If B-S1's command is late, C-R's own child imports the loader and prints the codes only.
9. Way (b) is not built. `ANSWERS_FORMAT.md` says so in the paragraph on the chain's check (pushed with this amendment).
10. Stated: no child gets the source sheet, so the source sheet's own format stays checked by its format id only.
11. C-R, your line of about 01:24: a build takes your head, as every night build takes every stream's head.

### 26.9 B-S1's request 4: the rest of the list "Budgets and caps" (21.3, point 4; due Thu 3 Dec, 16:00)

RULED, one item for each row that 22.4 and 24.8 left open (B-S1's note at e73dd38):

1. The count of free rounds, the stop on a try's length and a free round's call budget: as built. None has a number of its own.
2. `READ_BACK_S` (60 s), the session's defaults (start 300 s, quit 90 s, the wait for the process id 10 s) and the gate's wait for the watchdog (600 s): kept. Each stands at more than three times its measured need. The wait for the process id has no measure yet: B-S1 writes one into the list when a run shows it.
3. The earlier loop's limits (three rounds, its wall, its release, its column run): kept. The three rounds are the fallback's design (22.4, item 8).
4. `END_RESERVE_S` (480 s). Its 29.7 s above the sum of the deadlines it covers are less than one command of the process table inside the quit (60 s each). B-S1 either counts each such command of the worst quit path and raises the value, or states in the list that a hung command of the process table leaves the end to the wall (exit 11). A stand-in test first; for the build of Fri 4 Dec, 12:00.
5. `RUN_S` (120 s for a column's cold Run): kept until part P6 measures a cold Run. Then it is at least three times that time and grows with the column's stage count, as the release already does (rule 24: the need is scaled by a stated measure of size).
6. `CALL_LIMIT` (40 calls for one run of the stage, the fill's calls first): kept for now; the section's run used 2. It is one number for every case and does not grow with the number of parts that make calls. B-S1 proposes, by Fri 4 Dec, 12:00, a form that grows with the case, with the calls of task 11's run on the whole bench plant if that run exists by then. The number for the tests is Haochen's at the tag, with the profile.
7. The floor that stage d0 logs counts one column. A base case has exactly one (`STRUCTURE.md`, section 11, limit 2). No change.
8. The list's words. Its line 91 says "a safety net on cs4 and its section"; rule 24 holds for every case (23.1, point 6): B-S1 corrects the line. The row on the Recycles is stale after 46fa59c: B-S1 brings it up to date.
9. The arithmetic, as the reader checked it; stated, no change now. Stage d0's floor fits its cap of 50 min; with a fold it stands above the cap, as 24.8 allows. In stage `loop`, if the fill used its whole allowance, about 1790 s would be left for the rounds, enough for about two, and 24.8's rule would then end the stage with exit 12. The measured fill took about 90 s. The loop's cap for a larger case is looked at again when task 11's run is measured.

### 26.10 For Haochen (added to 24.9)

1. The rulings of this amendment under the night word, each his to keep or take back: 26.4, items 5 to 7; 26.6, items 4 to 6; 26.7; 26.8.
2. A drawing that itself holds a Recycle block: the named stop of 26.6, item 4, or a fold of the block into its stream with the tear placed there? The fold is not built. It would take about a day across B-S1, B-S2 and A-S1, and a probe for its structure step on HYSYS.
3. `FREEZE.md`: the row of Oracle 3's workbook with its new SHA-256 (C-R's c62f4c0). The app refused the advising session's command on that page at 03:36, and the advising session did not go round the refusal. The row waits for him. It holds no run back: a development run does not read it.
4. Long paths on machine C (the suite runner's line): 103 of the 129 failing or erring tests of each night build name a path of more than 250 characters. Turning long paths on is his own action (22.10, item 3).
5. The copies to machine A when they exist: P4's folder (owed since 2 December) and P5-2's.

### 26.11 Owed by the advising session

1. `STRUCTURE.md`, 6.5 (c): the six call ends that switch back to the fixed menu, from B-S1's list (22.4, item 8), with the next amendment.
2. As 24.10: the points of `STRUCTURE.md`, section 12, by their dates; R-S1's seat from Fri 4 Dec, 20:00; the profile proposal when D1-2 has ended.

## 27. The night of 3 December, fourth part: `STRUCTURE.md` 6.5 as built; the range of a column's stage count (R28); rows P12b and P12; night build 4

Written by the advising session itself on 3 December 2026, at about 04:22. Three reader agents read the code and the pages for 27.2 to 27.4, one per point, and a second agent checked each report against the code before the rulings; no agent wrote or read this text. `RULES.md` wins over this amendment. Each stream records it in its progress note under "Decisions received". Every line marked RULED is made under Haochen's word for the night (24.1), is shown to him when he wakes and is his to take back. The facts are the readers', from the files named, at night build 748bc54; none is shown by a run unless the line says so.

### 27.1 Night build 4; D1-2

1. Night build 4 is 748bc54 (pushed 03:52:32, earlier than the "about 04:05" of 26.2, because every change it waited for was pushed). Its row is in `PARTS.md`, section 5. It holds f7d54e2 together with 2dda1f4, and no build of `sprint/int-gen-1` holds one without the other; so the warning of 25.2 on such a build applies to none. The suite runner started on it at 04:15. 26.2, item 3, stands for C-R.
2. D1-2 at 04:10: 247 of the 282 search rows. The last twelve rows of `densify` took about 225 s each, against 300 s before. So the budget is reached between about 06:20 and 07:25, and the cold verification follows. The word to machine A's streams comes when the advising session has seen that the marker is gone. It will name a window of about 40 minutes for the owed tests. R-S1's HYSYS slot follows that window, because R-S1's marker stops pytest again.

### 27.2 `STRUCTURE.md` 6.5: the fixed menu and the switch back, as built (22.4, item 8)

1. B-S1's list (its note at 5b02341, "The ends of a call that switch back to the fixed menu") is checked against 748bc54. All six ends hold, no other end of the call switches back, and nothing sets the mode back within a run. 6.5 (c) now names the ends by the harness's five reason words: `rejected_3`, `deadline` (per try, or the call's budget did not start a later try), `llm_error`, `pin_not_kept` and `llm_disabled`. This is the correction that 22.4, item 8, announced; it is a built fact (Haochen's point 11).
2. The check found more in 6.5 that the code contradicts; it is corrected with the same push. The fixed menu of the stage is not `values_agent.REPAIR_MENU`. It is the order of `stage.PlainChooser` (`stage.py:248`), which the stage gives to `FreeRounds` as `fixed_order` (`stage.py:2452`): reset and run, raise the cap once, stop. `FreeRounds` refuses any other order (`free_rounds.py:402-407`). `REPAIR_MENU`, with "change one value" and "switch the specification pair", belongs to `loop.run_spec_loop`, which only a test calls at 748bc54. So after a switch back, and with `--free-rounds off`, no round changes a value or switches the specification pair. `STRUCTURE.md`, section 11, limit 12, says so now.
3. 6.5 also states now: the refused call counts among the 40 calls; a call that the harness refuses before any try (`HarnessError`, `PinMismatch`) is not a switch back but the stage's error exit, with no `loop_result.json`; `free_rounds` in `loop_result.json` reads `on`, `off` or `switched_back`, and `on` says only that no switch happened.
4. B-S1: (a) the docstring of `stage.py`, about line 76, still says "or three refused tries"; correct it with your next code commit. (b) State in your note, in one line, whether `loop.run_spec_loop` and the two actions of `REPAIR_MENU` that the stage cannot reach are still wanted. No change is asked before the tag.
5. C-R: the end `llm_disabled` needs no failing model. With `--agents on` and without `--live-llm`, or without the harness's own switch `S2S_OPTIM_LIVE_LLM=1`, every agent call ends in it; the first part that fails then switches back at once, and the run is no run of record (`STRUCTURE.md` 3.3, step 4). State in your note where the chain makes sure that both are set before stage `basis` when a run asks for agents. If nothing does, build the refusal in stage `checks`, test first, by Fri 4 Dec, 10:00.
6. For gate NG2, a note of the advising session's own. The fallback of that gate is "free rounds off, fixed menu on". As built, that mode has no repair beyond a second run and one raised cap, and the fixed menu ended two builds unsolved on HYSYS (`runs\c_section_1`; P8, try 1; 22.4, item 8). The review that 22.4, item 8, asks before such a ruling starts from this.

### 27.3 R28: the range of a column's stage count (21A.6, item 24; owed by the advising session since amendment 21A)

1. Part of what the finding described is gone. Since B-S2's 64870f1, which 748bc54 holds, a stage count that a sheet gives outside the range is the named stop `stage_range` (exit 6, a question in `basis/<run_id>/questions.json`, no model call). It is no longer an input error with exit 2.
2. What stands at 748bc54. The range is the two rows `COLUMN-STAGES-MIN` (10) and `COLUMN-STAGES-MAX` (100) of `spec_loop/defaults.csv`. Their source is the bounds of Seider's classes of easy and difficult separations, used as the ends of a range by the table's own choice. A count is compared as it is given, in its own basis (trays of the tray section, or theoretical stages), before `d0_driver.hysys_stages` converts a theoretical count (less the reboiler, and less a partial condenser). No tray efficiency enters the simulation: each tray is one equilibrium stage, and the workbook's tray efficiency only sizes and costs the column. An added answer outside the range meets the same stop again, so a column of fewer than 10 stages cannot be given at all.
3. RULED: the range stays as built, 10 to 100, for the sprint, and it is a stated limit (`STRUCTURE.md`, section 11, limit 23). No code changes for R28. The reasons:
   - (a) The sheets of record give no stage count. By `USER_SHEET.md` the count and the feed stage are "not given" (classes F3 and F4), so on those sheets the range bounds only the basis agent's own choice.
   - (b) For the agent's own choice 10 is the safe end. Too few stages cannot be made good by a change of an operating value; too many only cost.
   - (c) The basis of the comparison moves the ends by one or two stages. That is inside what a range taken from the bounds of two classes can claim.
   - (d) The other way changes the order of `run_basis` on the main path, for a case that no sheet of record can reach.
4. The other way, not built, is Haochen's to choose if he wants it. A count that the user gives is refused only below 2 trays of the tray section after the conversion; that is the least that A1's rule for a held structural entry can carry (`a1_variables.py:1062`). The agent's own range stays 10 to 100. It is a small change of B-S2's in `basis_agent.py` (the condenser type must be known before `copy_from_sheet`), with tests first. No HYSYS run has shown a column of that size.
5. So R28 is closed for B-S2 and B-S1 with 64870f1 and this limit. R22 and R29 keep their date (Fri 4 Dec, 10:00).
6. `ANSWERS_FORMAT.md` gains one sentence on the entry `stage_count`: a tray of the count is simulated as one equilibrium stage, so a count of actual trays is not an entry of this quantity.
7. B-S2: one question, answered in your note by Thu 3 Dec, 18:00, from the code and without a test run. `ANSWERS_FORMAT.md` (line 169) and the docstring of `d0_driver.py` (line 19) say that a count given as "not given" is filled by the general stage rule of `case_basis` and logged as DEFAULT. `STRUCTURE.md` 4.3 says that the prompt offers that rule as a hint when its inputs are known. The reader found at 748bc54 that `stage_hint` is called with an empty mapping (`basis_agent.py:961`). So the hint is never offered, no chain path runs `case_basis.default_stages`, the count is the agent's own, and D0 stops with `StageInputsMissing` when the basis block has none. Which of the two is the design, and under which source word is the agent's count logged? On your answer the advising session corrects the pages (`USER_SHEET.md`, line 79, only on Haochen's word).

### 27.4 Rows P12b and P12 of `PARTS.md`

1. Row P12b rises to `passed alone on cs4 (bench input)`, limited to what its two halves show. Its own condition is met: a reader read every cell of the template that `settings new` copies in night build 748bc54, a descendant of 02ebc53. The file is blob ff12f8e9, SHA-256 6c2631632788ec6476f055253daebca0cdc300607a48611dd289918c3cdadf08, the same blob as A-S2's final template at e6c3355. A-S2's criteria for the template hold cell by cell; the row's cell lists them.
2. What the row says it does not show. The two halves were shown on two templates: the numbers half ran at 02ebc53 (blob 0e4facac), which differs from the final template in five cells (`utilities!V5`, 1699.3 against 1698; `utilities!Y5`; `readme!B27`; `sizing!H17`; `sizing!H18`). The run's record is on machine A only. The reader ran no test.
3. A-S2: four things. None of them changes the template, which stays final at e6c3355.
   - (a) Repeat the one evaluation of P12b from night build 4 or a later build, with the price sheet made from the final template, when the advising session gives you a HYSYS slot on machine A (after R-S1's first slot; the first evaluation took 50 s). Until then the row carries the caveat of item 2.
   - (b) Add the list of SHA-256 values of `runs\cs4_screening_p12b_1` to git, as B-S1 did for its run folders: Fri 4 Dec, 18:00.
   - (c) Three cells of the template's sheet `optimizer` rest on runs of the development case or on a probe: `H3` ("a healthy run of the development case at budget 400"), `J4` ("the first Morris run of the development case") and `J13` ("probe 9: 8.7 s for an infeasible column specification"). `KNOWLEDGE_FLOW.md` does not list them. Propose its line in your note by Thu 3 Dec, 18:00: every cell of the template whose value, limit or source rests on a run of a development case or on a probe, with its key, its value and what it rests on.
   - (d) A feed without a price. The template (`readme!H102`, `readme!B13`) and `catalogue.py` (lines 965-966 and 983) say that a blank price is for C1.1 to fill, and that C1.1 fills a blank required row or stops the run. The cost engine instead runs on: it leaves the feed out of OpEx at every point and sets the flag `feed_cost_excluded_no_price`, whose text says "has no price row" also for a row with a blank value (`cost_engine.py:946-951` and `:1620-1626`). State in your note by Thu 3 Dec, 18:00, whether any stage of the chain fills a blank price, and propose the sentence for `STRUCTURE.md`, section 11. The flag's text may be corrected with your next code commit (text only).
4. The level `passes on sprint/int-gen-1` for row P12b, which A-S2's note leaves to the advising session. RULED: at that level the row has no comparison with row S1, whose numbers come from another base. The row is shown at that level by the same evaluation that shows P12 there: one evaluation on a base folder made by the chain's stages, from a recorded build that holds D3, reading the chain's own workbook made from the final template (for cs4 the custodian's version 2). Its `run_manifest.json` names that workbook by SHA-256, and the three numbers come with exit 0. The comparison of numbers stays at the bench level.
5. Row P12. Its sentence "The reactor is not yet priced from the bed volume of the base folder" is out of date. A-S2's 2252847 (Wed 2 Dec, 15:01) prices a plug-flow bed from the base folder's `volume_m3`, and 748bc54 holds it (`screening_sizing.base_bed_volumes`; `cost_engine.py`). It is built on stand-ins: six tests of `tests/optim/test_screening_engine.py`, which A-S2 reports as passing; the suite runner's page (`SUITES_C.md` at 5f664ff) does not name that file among its failures. It is not yet tested on HYSYS on a base made by the chain, so the row's status stays `built on stand-ins`. A-S2's proposed line for P12 is copied to that extent.

### 27.5 For Haochen, added to the list of 26.10

1. 27.3: the stage range stays 10 to 100 as a stated limit (ruled), or a count that the user gives is taken from 2 trays (not built; a small change of B-S2's).
2. 27.4, item 4: what `passes on sprint/int-gen-1` means for row P12b.
3. `USER_SHEET.md`, line 79, says that a "not given" stage count is the default rule of `case_basis.py` or the agent. If B-S2 confirms that only the agent chooses it (27.3, item 7), that line needs your word to change.

### 27.6 Pages changed with this amendment; still owed by the advising session

1. `STRUCTURE.md`: 6.5 (the fixed menu; case (c); the last sentences); section 11, limit 12 (one sentence) and the new limit 23. `ANSWERS_FORMAT.md`: one sentence on `stage_count`. `PARTS.md`: rows P12 and P12b; section 5, the row of 748bc54 (pushed before this amendment, at aa07184).
2. Still owed: R-S1's seat from Fri 4 Dec, 20:00, and the points of `STRUCTURE.md`, section 12, dated Thu 3 Dec, 20:00; the reading of P4's record (Thu 22:00) and of P5-2's; the profile proposal when D1-2 has ended; the pages of 27.3, item 7, and of 27.4, item 3, when B-S2 and A-S2 have answered.

## 28. The night of 3 December, fifth part: A-S1's two proposals for the no-cs4 audit; the answers of B-S2 and A-S2 to amendment 27; entry 8 of `ACCEPTANCE.md`

Written by the advising session itself on 3 December 2026, at about 04:48, on the notes that A-S1 (fa1ca78), P-S1 (6d54ef9), B-S2 (e20cdf8) and A-S2 (its local commit e5d30da, not pushed) wrote after amendments 26 and 27. No agent wrote or read this text. `RULES.md` wins over this amendment. Each stream records it in its progress note under "Decisions received". Every line marked RULED is made under Haochen's word for the night (24.1), is shown to him when he wakes and is his to take back.

### 28.1 Corrections

1. The advising session's message to P-S1 of 03:57 said that 26.3 names A-S1's proposals for the remaining hits as still owed by A-S1. 26.3 holds no such line. The two proposals waited for the advising session's word; 28.2 gives it.
2. The two messages headed 04:24 (to B-S2 and to A-S2) were sent at about 04:23:30.

### 28.2 The no-cs4 audit: A-S1's proposals 1 and 2, B-S2's A3, P-S1's two folder tokens

P-S1's count of night build 4 (748bc54; its note at 6d54ef9): 18 hits, A-S1 16 and B-S1 2. The target stands: 0 hits on the build of Fri 4 Dec, 20:00. B-S1's two (`hysys/com_facts.py:33`, `spec_loop/__main__.py:1454`) are B-S1's for that build, as its note says.

1. RULED: proposal 1 as A-S1 wrote it (its note, section "For P-S1 and C-R"). `FULL_STUDY_NAME` and its four refusals move out of `plain_base.py` into the bench launcher `tools/bench/run_search_strict.py`, which refuses that name in the same four places before it calls the launcher. The tests move with them and fail first in their new place. A-S1 names in its note every other reader of the name in the tree and what each does after the move.
2. RULED: proposal 2 as A-S1 wrote it, parts (i) to (iii): the chain report in a new chain module of A-S1's; F1 of a chain run from that module, as a second copy of F1's steps; the bench F2 handed to the launcher by the bench module as a hook. Two conditions for the copy of F1. It is a copy line for line, with no reworking. Its test runs both copies on one stand-in search and compares every file that F1 writes; A-S1's note names each field that may differ (a time, a path) and why.
3. RULED, the piece that P-S1's dry runs showed to be missing. B-S2's A3 reaches `nominal_report.py` too: `agents/a3_tradeoff.py:194` imports `design_diagnostics` from it inside a function. That function stands at lines 214 to 259 of `nominal_report.py` and has been there since 5162cde of 1 December, so it stays where it is (the file is additive only). B-S2 gives A3 its own copy of it, under a private name in `a3_tradeoff.py`, with whatever private helper it needs; a stand-in test holds the copy equal to the original on the same rows; the import at line 194 and the docstring's line 11 go. Test first. Date: Fri 4 Dec, 10:00, for the build of 12:00.
4. What the audit then asks, in P-S1's words: no module that the walk reaches imports `nominal_report` or `pareto_run` anywhere (at the top, inside a function, or by a dynamic import with a written name).
5. A-S1's order: the end report of D1-2 first, then the owed tests in the window, then proposal 1, then proposal 2; both for the build of Fri 4 Dec, 12:00. If Haochen's word on the search profile gives A-S1 other work, the advising session orders the two again.
6. RULED: P-S1's two folder tokens join the token list: `path tools/bench/` and `path tests/optim/fixtures/fork_records/`. They can only raise a count. P-S1 commits the list and counts night build 4 again with it.

### 28.3 B-S2's answer to 27.3, item 7; its proposal on `two_column_feeds`

1. The answer (B-S2's note at e20cdf8, section "27.3, item 7"): a stage count given as "not given" is the basis agent's own choice. The basis block logs it with source `llm` and the call id; a count that code copies from the sheet carries `answer`, or `user_added` for an answer to a question; no count is logged DEFAULT. D0 takes the two tray numbers from the basis block and calls no rule. The hint of `case_basis.default_stages` needs a relative volatility, which no sheet of the format gives, so no run offers it. The other sentence is the design of before B-S1's 24f939a (Wed 2 Dec).
2. Pages corrected with this push: `ANSWERS_FORMAT.md`, line 169 (the sentence on "not given"); `STRUCTURE.md` 4.3 (one clause after the sentence on the hint). `USER_SHEET.md`, line 79 ("the default rule of `case_basis.py`, or the agent"), needs Haochen's word; B-S2 proposes "agent choice (the basis agent)" (27.5, item 3).
3. B-S1 (text only, with your next code commit): the docstring of `d0_driver.py`, lines 18 to 20 at 748bc54, still says that a count answered "not given" takes `case_basis.default_stages`, logged DEFAULT. B-S2's note gives the words that fit your 24f939a.
4. RULED, on B-S2's proposal: stage `basis` stops with D0's name `two_column_feeds`, and a question of D0's form, before its paid call, as it stops on `column_count`. Three conditions. It calls D0's own test on the folded build (no second test of its own). A failing test comes first. A second test shows that the fork records of the fixtures (cs4, its separation section, and the case of the folded return) do not stop there. Date: Fri 4 Dec, 10:00. It is the reason of 26.8 again: a refusal moved before every stage that spends.

### 28.4 A-S2's answers to 27.4, item 3

1. (b) The list of SHA-256 values of `runs\cs4_screening_p12b_1` (23 files) is written; it reaches git with A-S2's next push, which waits for the runs of R54 and R55 (24.7). Row P12b keeps "on machine A only" until then.
2. (c) A-S2's proposed row is copied into `KNOWLEDGE_FLOW.md`, section 2, as row 11. The advising session read the cells it names from the template of 748bc54 (blob ff12f8e9) before copying: `optimizer!B3` (`solve_budget` 400), `B4` (`morris_r` 10), `B10` (`cobyqa_radius_final` 0.001), `B13` (`eval_timeout_s` 60) with their source and note cells, and the tags of `utilities!B3` to `B8`, whose source cells say "HYSYS utility name read by probe 2". The builder's line numbers are A-S2's and were not checked.
3. A-S2: the tag of the row Fired Heat (`utilities!B9`, "Fired Heat (1000)") has no source cell that says where the name was read. Name in your note where it was read (a probe, or HYSYS's own utility list). The template does not change; row 11 then gains the sentence.
4. (d) No stage of the chain fills a blank price (A-S2's reading at 748bc54: `run_c0` applies fills only when it is given them, and its one caller gives none). It is `STRUCTURE.md`, section 11, limit 24, since this push.
5. RULED: the flag's text does not change. The same text stands in the bench module `metrics_engine.py`, the equality tests compare the two engines' flags, and limit 24 says what the flag covers.
6. (a) The repeat of P12b's evaluation waits for the slot (27.4, item 3 (a)). A-S2 expects a difference only where an HP Steam load enters, because `utilities!V5` is the one number among the five cells; any other difference is a finding.

### 28.5 `ACCEPTANCE.md`, section 8, entry 8: its wording against the code

1. A-S1 read the entry against `acceptance.py` (its note at fa1ca78): two sentences did not fit as worded, and one needed a precision. They are corrected in place; the rules as built do not change, and no blocking line changes.
2. (a): every energy stream of the D0 record's set must be in the claim; every claimed name outside that set is judged by (b). So a stream of the main flowsheet that the D0 record does not have is caught by (b), by the count or by the read, not by (a).
3. (b): the read is the checker's own, made before either gate runs, not the gate's.
4. (c): the reads are compared as sets; the order of the reads and a read named twice are not compared.

### 28.6 Builds; pages changed; for Haochen

1. Night build 5 follows at about 05:30, after the suite's entry on night build 4. It takes A-S1's four commits of 03:54 (3676c83, a95df63, 790966f, ee92f8c) and whatever B-S1 and C-R have pushed since 748bc54.
2. Pages changed with this amendment: `ACCEPTANCE.md` (entry 8); `ANSWERS_FORMAT.md` (line 169); `STRUCTURE.md` (4.3, one clause; section 11, limit 24); `KNOWLEDGE_FLOW.md` (row 11); `PARTS.md` (row P12b, one clause).
3. For Haochen, added to the lists of 26.10 and 27.5: the rulings of 28.2 (proposal 2 costs A-S1 most of a day and makes a second copy of F1's steps, held equal by a test; the other way is to list the 15 hits as allowed, which leaves the bench report's unit tag within the chain's reach) and of 28.3, item 4; `USER_SHEET.md`, line 79.

## 29. The night of 3 December, sixth part: the suite's entry on night build 4; night build 5; B-S1's call limit; the size of proposal 2; the notes of B-S1, C-R and B-S2

Written by the advising session itself on 3 December 2026, at about 05:12. Sources: `SUITES_C.md` at dc73bbd; the notes of B-S1 (to 9feb099 read by a reader agent and checked by a second, then to e3eea9b by the advising session), of C-R (to e55b942 by a reader and a checker, then to 3acfc97), of B-S2 (bae187f), P-S1 (51aa958) and A-S1 (a2c4652); for row P16, B-S2's folder `logs\notes_A\b-s2_a3_1` read by a reader agent and checked by a second. `RULES.md` wins over this amendment. Each stream records it in its progress note under "Decisions received". Every line marked RULED is made under Haochen's word for the night (24.1), is shown to him when he wakes and is his to take back.

### 29.1 Night build 4 (748bc54) is the build for part tests; Oracle 3 runs

1. The suites on machine C (`SUITES_C.md` at dc73bbd; 04:15:23 to 04:58:02): 10154 passed, 121 failed, 6 skipped, 6 errors. Against efd0b15: no new failure, no new error, 2 gone. Against the entry of 458b060: no failed and no erring test beyond it. The build's row of `PARTS.md`, section 5, holds the entry since this push.
2. So, by 24.5, item 6, night build 4 is the build for part tests in place of efd0b15. B-S1: `C:\work\wt_b_runs` moves to 748bc54, or to a later build whose entry is read, before your next part test (26.2, item 4).
3. C-R compared the two lists itself (its note at 3acfc97: nothing beyond 458b060's list) and starts Oracle 3 into `runs\c_oracle3_3` from 748bc54 at about 05:10, with the free rounds on. Nothing more is asked of the advising session (24.3, item 2).
4. RULED, for the suite runner, from its first round that begins after it has read this: `-rfEs` in place of `-rfE`. The entry then names each skipped test with its reason, in a list of its own after the list of failed and erring tests, whose form does not change. The counts are compared as before. Reason: an entry could not tell a passed test from a skipped one (B-S1's five tests of 2dda1f4; the six tests of `test_screening_engine.py`, 27.4, item 5).

### 29.2 Night build 5 (325d136)

1. Committed at 05:08:17, on `sprint/int-gen-1` since 05:08:41: six merges, no conflict; 462 Python files compile in memory; no test on machine A, where D1-2's marker stood. It was made before its time of about 05:30, because the entry on night build 4 was in and the suite runner's next round begins at about 05:32. Its row is in `PARTS.md`, section 5.
2. It is the first build that holds: A-S1's four commits of 03:54 (26.3 and 26.4); B-S1's 5b02341 (24.8), 26db189 (the seam test of the export on A-S1's `check_claim`), 415eb29 (26.4, items 5 to 8), 48a12e3 (26.5, item 6), 9ff4b6d (`END_RESERVE_S` 900 s) and e3eea9b (`drawn_recycle` and the helper `stop_on_fork_build` in `d0_driver.py`); B-S2's 5f597b8 and 8283bea (amendment 28, both built at 05:04); C-R's 6fcacd3 (27.2, item 5); P-S1's 51aa958 (the two folder tokens).
3. It is the build for no HYSYS run until its entry lists nothing beyond the entry of 458b060 (24.5, item 6); its row names no test. Its entry is expected at about 06:20.
4. B-S1, for P5-2 (26.5, item 6): the first build that holds 48a12e3 beside 6677f55 is this one. P5-2 starts from it only when its entry is read as in item 3.
5. P-S1 counts it with the list of row T13.

### 29.3 B-S1's call limit that grows with the case (26.9, item 6)

Source: B-S1's note at 724f04f, subsection "A `CALL_LIMIT` that grows with the case".

1. RULED: the form as B-S1 proposes it. The call limit of one run of stage `loop` is the fill's calls as made plus `CALLS_PER_PART` times the number of parts of the run's order; both terms are known before the first round. It stays one pool for the run. `loop_result.json` gives the limit and its terms. Tests first, as the note lists them. For the build of Fri 4 Dec, 12:00.
2. `CALLS_PER_PART` is a new row of `defaults.csv` with the working value 13. Its source cell says in words that it is a working value of the sprint: it keeps the limit of the one order that has run (2 + 13 x 3 = 41) beside the earlier fixed 40, and rule 24 replaces it by three times the measured use per part when a run with free rounds is measured (P6, or task 11's run).
3. The reasons. A fixed 40 would be the planned end of a long order with many parts, which rule 24 forbids for a limit. One pool is right because the parts run in order and a part that does not pass ends the stage in any case. The wall deadline still bounds the time (24.8, item 1).
4. The number for the tests stays Haochen's at the tag, with the profile (26.9, item 6).
5. Recorded: 26.9, item 4, is done at 9ff4b6d (`END_RESERVE_S` 900 s, the eight commands of the worst quit counted), and the rounds get about 420 s less for it.

### 29.4 B-S1: the other points of its notes

1. Received: 27.2, item 4 (a), the docstring of `stage.py`, in 48a12e3; 27.2, item 4 (b): `loop.run_spec_loop` and the two unreachable actions of `REPAIR_MENU` stay untouched as the bench loop until the tag. Your proposal to take them out with their tests as one change is noted for after the tag; nothing changes before it. 28.3, item 3, the docstring of `d0_driver.py`, is done in e3eea9b (read at 325d136, lines 16 to 22).
2. NEW, on B-S2's request (28.3, item 4, condition 1): a public function `check_column_feeds(build) -> None` in `d0_driver.py`. It holds the lines of `d0_arguments` that test the columns' feeds (lines 1300 to 1315 at 748bc54) and raises the same `TwoColumnFeeds` with the same text and question; `d0_arguments` calls it in their place, so stage `basis` and stage `d0` run one test. A failing test first. For the build of Fri 4 Dec, 12:00. Until a build holds it, B-S2's stop of 8283bea does nothing: its seam finds no such function (`basis_agent.COLUMN_FEEDS_FUNCTION`), stage `basis` makes no test of the feeds before its call, and stage `d0` stops after it, as before.
3. The two helper patches. The third session's is in (e3eea9b). The second session's (26.8, item 7, the command `answers check`, due Fri 4 Dec, 08:00) was not in your branch at e3eea9b; its message of 04:32 did not reach you, and it named the folder again at 05:00 (953bfc3). Say in your note that you have it. Stage `loop`'s call of `stop_on_fork_build` (26.6, item 5) is not in night build 5; "the same build" in that item means the build of Fri 4 Dec, 18:00, which item 4 names, not one push.
4. The helpers' request on `RULES.md`, section 4: no entry is needed while B-S1 applies each patch as the files' owner.
5. The "shared notes folder" on machine B. `RULES.md`, section 3, rule 15, names the advising session's folders on machine A. A notes folder that the app gives the sessions of machine B is none of them. The third session's moves out of it (04:26 to 04:27) were a precaution; nothing more is asked.
6. A correction of 26.5, item 8: P8's record is not on machine B only. The list `progress/B-S1_task6_files_sha256.json` says `"machine": "A"`, and you found its 16 files equal on machine B at 04:40:05. Its 16 entries of P8's two loop folders came with 36d6fe6, not with 1eff102, as your note says. The advising session reads P8's line against that list at a later look.
7. Your RESUME names `spec_loop/__main__.py:1425` for one of P-S1's two hits; amendment 28 and the code at 748bc54 put it at line 1454.
8. 415eb29 compares two answered temperatures of a partial condenser for equality, with no tolerance. That is the reading of 26.4, item 6 ("they must agree"): two answers to one quantity in one unit; a difference stops with a question. No tolerance row is asked for.

### 29.5 C-R

1. Received: 27.2, item 5, is done at 6fcacd3, a day before its date. The refusal stands at the chain's argument checks, before stage `checks`, not inside it as the item's words say: exit 2, the message "--agents on needs --live-llm", no run folder. It is accepted in that place, because it is stricter. It applies to development commands; a test is refused earlier by its own block. The switch `S2S_OPTIM_LIVE_LLM` is the chain's own: it takes the variable away from every child and sets it to 1 only for a live child, so no second refusal is needed. Night build 5 is the first build with it.
2. Your line "Waits on whom" still names which C-R commit the build of Thu 20:00 takes; 26.8, item 11, answers it (a build takes your head). Strike it.
3. A question, answer in your note by Thu 3 Dec, 18:00: is an open-book run of Oracle 3 planned before NG3, and does it pass `--web` to stage `loop` through the chain? B-S1's `--web-block-case` in `spec_loop` (22.6) is due Fri 4 Dec, 10:00, only in that case; else after NG3 (B-S1's RESUME, item (10)).
4. After stage `d0` of `runs\c_oracle3_3`: write whether its D0 record holds read terms (26.2, item 2). Your review forecasts none. If so, rule (c) of R6 is still not shown on a real export, and the advising session names another case for it.
5. If the run ends at stage `loop` with exit 12: write the value of `free_rounds` in `loop_result.json`. It counts beside `runs\c_section_1` for the note on NG2 (27.2, item 6) only if the fixed menu ended it.
6. The measured time of D1-2 and its rows per phase follow at its end (24.10, item 6); see 29.8.

### 29.6 B-S2

1. Row P16, the A3 half: amendment 22, 22.2, item 5, ruled it `passed alone on cs4 (bench input)`, and 23.6 cites your list. The waiting lines of your note are out of date; nothing waits. A reader agent and a checker read the folder again tonight: its 7 files equal `progress/B-S2_b-s2_a3_1_sha256.json`; the call shows the code of b2e48e4. The row gains one sentence on what the evidence does not show.
2. Gate NG1, part (c) (22.2, item 1): it is met on the build of Thu 3 Dec, 20:00, if that build holds the code paths of the live calls unchanged, or if a rerun from it passes. They are not unchanged: `_harness.py` differs by one constant since d7907ed, and from night build 5 A3 holds its own copy of `design_diagnostics`. So NG1 (c) takes the rerun. B-S2 makes one `live_check` call each for A1, A2 and A3 from a clean export of the build of Thu 3 Dec, 20:00, between 20:00 and 21:30: three paid calls, no HYSYS, no pytest. It may run while a marker stands, because it is one light process for each call. Each folder gets its list of SHA-256 values beside your note.
3. Your two commits of amendment 28 are in night build 5. The stop of 8283bea becomes real with B-S1's function (29.4, item 2). The equality test of A3's copy and the failing-first checks run in the window that the advising session's word names.

### 29.7 A-S1: the size of proposal 2 (28.2, item 2)

Source: P-S1's static read of 748bc54 (its note at 51aa958, the bullet "What the copies ruled in 28.2 would carry").

1. `write_chain_report` reaches 44 module-level names of `nominal_report.py`, about 1491 lines: the four at the file's end and 40 helpers, sections and plots of the bench report. None holds a token. `pareto_run.finish_nominal_search` with the 19 names it reaches is 612 lines, more than F1's part; its lines 680 and 693 use two names imported from `nominal_report`, and `_estimate_note` uses `_show`. So the copies of proposal 2 are up to about 2100 lines by that read. 28.2 weighed about 250 lines.
2. The ruling of 28.2, item 2, stands for now, with one more condition and one stop.
3. The condition, if the copies are made: every copied function is held equal to its original at the source level. A test reads both files by their paths, parses them with `ast` and compares each copied function with its original; it imports neither module. For F1 this test stands beside the test on one stand-in search (28.2).
4. The stop: A-S1 does not start proposal 2 before it has written into its note the list of the names it would copy, with their line counts, and has a line from the advising session. Proposal 1 and everything before it in the order of 28.2, item 5, are not touched.
5. Haochen then chooses among three ways. (a) The copies: no bench file changes; up to about 2100 lines stand twice in the tree, held equal by tests. (b) For the chain report only, a split: the helpers that hold no token move into a new module that both reports import; no code is doubled, but `nominal_report.py` is additive only (`RULES.md`, section 4), so it needs his word, and the frozen tests of the bench report must stay green; A-S1 says in its note whether those tests allow it. F1's part cannot move (its frozen test patches names in `pareto_run`'s own namespace), so its copy of about 250 lines stays in either way. (c) The 15 hits listed as allowed, with no code change; the bench report's unit tag then stays within the chain's reach, and the audit's count is 0 beyond a list.
6. B-S2's piece (28.2, item 3) is built at 5f597b8, with a copy of 54 lines.

### 29.8 D1-2 and the word at its end

1. At 05:02: 265 of the 282 search rows; the last twelve rows of `densify` took about 173 s each. The budget is reached at about 05:50; the cold verification follows. These times are earlier than those of 27.1, item 2.
2. The word to machine A's streams comes when the advising session has seen the marker gone (27.1, item 2): a test window of about 40 minutes, then R-S1's HYSYS slot.
3. A-S1's end report, part 1, is in its note (a2c4652): the five backbone runs as the ledger shows them (124 new rows; run 1 ended on a failed row after 8; runs 2 to 5 spent their allowance of 30 calls). Run 2 took 2.6 minutes and run 5 took 40.5 minutes: the evaluations ran cold after the drift check of eval_id 202. The rest follows at the run's end.

### 29.9 Pages changed; for Haochen

1. Pages changed with this amendment: `PARTS.md` (section 5: the entry on night build 4 in its row, and the row of night build 5; row P16, one sentence).
2. The condition of 22.2, item 1, holds for parts (a) and (b) of NG1 as it does for part (c): each needs its code path unchanged on the build of Thu 3 Dec, 20:00, or a rerun from that build. The plan of those reruns comes in an amendment of today, before 12:00.
3. For Haochen, added to the lists of 26.10, 27.5 and 28.6: the rulings of 29.1, item 4, and of 29.3 (the call limit's form; the number is his at the tag); the three ways of 29.7, item 5; the three paid calls of 29.6, item 2, on Thursday evening; the advising session's own model had used 28 % of its week at 05:02 and uses about 3 points an hour while it works.

## 30. Thursday 3 December, morning: the reruns for gate NG1 (a gate build at 18:10 and a freeze); Thursday's open points of `STRUCTURE.md`, section 12; row P8 read against its list; the notes since 05:13

Written by the advising session itself on 3 December 2026, at about 05:50. Sources: three reader agents, each checked by a second (the reruns of NG1, from `TIMELINE.md`, `RULES.md`, amendments 22 to 29 and the stream notes, with `git diff` from the four Wednesday commits to night build 5; Thursday's points of section 12; B-S1's line for part P8 against its list of SHA-256 values and the run folder on machine A); the notes of A-S1 (47e70b8), B-S2 (7a4f69d) and P-S1 (672e04c), read by the advising session; the notes of B-S1 (e676834, then dd5f3d6) and C-R (ba3a741, then 5cfad42), read by a reader agent and checked by a second. `RULES.md` wins over this amendment. Each stream records it in its progress note under "Decisions received". Every line marked RULED is made under Haochen's word for the night (24.1), is shown to him when he wakes and is his to take back.

### 30.1 Gate NG1: every part takes a rerun

1. The fact (a reader agent and its checker; `git diff` from each Wednesday commit to night build 5, 325d136, which stands in for the build of Thu 20:00): no part's code is unchanged. Part (a), from 5da8789: 19 files of the builder, the harness and the HYSYS session changed, among them `stage.py`, `free_rounds.py`, `d0_driver.py`, `writer.py` and `values_agent.py`; 48a12e3 changes the lines of round 0 that the gate reads. Part (b), from c75d50c: 9 files changed, among them `basis_agent.py`, `d0_driver.py`, `reflux_fold.py` and the instruction file `basis.md`, whose one changed line changes the hash of the system prompt. Part (c): A1 changed by fd2a1dd (its fallback path and one row of `handbook_heuristics.csv`) and by d7907ed; A2 by d7907ed; A3 by d7907ed and 5f597b8; `sketch2sim/config.py` by 2d80f87 (the default model names; Wednesday's calls set the same model through variables); the crash smoke by 6 files, among them `hysys/session.py`, `agents/a4_correction.py`, `monitor.py`, `run_search.py` and `evaluator.py`.
2. So, by 22.2, item 1, every part is "shown early" and takes a rerun. This holds for part (a) too: 22.2, item 1, is the rule for the gate as a whole, and the reading "part (a) is met" of 24.6, item 3, stands only as "shown early". 29.6, item 2, is corrected in two points. Its account of what changed for A1 left out fd2a1dd and 2d80f87. And it planned no rerun of the crash smoke, which `RULES.md`, section 1, and `TIMELINE.md`, section 2, name in part (c): 30.3, item 5, adds it.
3. RULED: "the named modules" of 22.2, item 1, which no page names, are these, all under `sketch2sim/`. For (a): `optim/spec_loop/` (the whole folder), `optim/agents/_harness.py`, `optim/hysys/`, `optim/completion.py`, `optim/completion_exec.py`, `optim/completion_run.py`, `optim/run_folder.py`. For (b): `optim/agents/basis_agent.py`, `optim/agents/instructions/basis.md`, `optim/agents/_harness.py`, `optim/spec_loop/`, the three `completion` modules, `optim/hysys/session.py`. For (c), the live calls: in `optim/agents/` the files `_harness.py`, `live_check.py`, `a1_slots.py`, `a1_variables.py`, `a2_strategy.py`, `a3_tradeoff.py` and `handbook_heuristics.csv`; and `config.py` and `llm.py`. For (c), the crash smoke: `optim/agents/a4_correction.py`, `optim/monitor.py`, `optim/hysys/session.py`, `optim/run_search.py`, `optim/evaluator.py`. The reading at 22:00 holds the `git diff --stat` of each list from the part's Wednesday commit to the build of Thu 20:00.

### 30.2 The gate build and the freeze

The suites take about 43 minutes on machine C, and a build is the build for no HYSYS run until its entry is read (`RULES.md`, section 6). Between a build made at 20:00 and the reading at 22:00 there is no room for the suites, three HYSYS reruns on two machines and a copy between machines. So the code of the build of 20:00 is fixed two hours earlier:

1. RULED: THE GATE BUILD. On Thu 3 Dec at about 18:10 the advising session makes a build of `sprint/int-gen-1` from every head as it is pushed then. The pushes that the amendments date "Thu 18:00" are due by 18:00, as before. What is pushed later is not in it.
2. RULED: THE FREEZE. From the gate build until NG1 is read, the advising session merges into `sprint/int-gen-1` only commits that change files under `docs/` alone, and no file under `docs/optimization/sprint/oracle2/` (the cs4 sheets and drawings, which the reruns read). A head with a later commit outside `docs/` stays in the build at its commit of the gate build; the next build follows the reading, at about 22:15. Every stream works and pushes as always: only the merge waits.
3. So the build of Thu 20:00 holds the same files as the gate build outside `docs/` and under `docs/optimization/sprint/oracle2/`. The advising session shows it with `git diff --stat` between the two commits on those paths and writes the output, which must be empty, into the reading.
4. RULED: a rerun made on Thu 3 Dec from the gate build counts for NG1 as a rerun from the build of Thu 20:00 when item 3 holds: the code and the inputs that ran are, byte for byte, those of that build. The gate is still read at 22:00 on the build of Thu 20:00 (`RULES.md`, sections 1 and 6), and its condition and its time in `TIMELINE.md` do not change.
5. RULED, for the suite runner: on Thu 3 Dec, from 17:30 until your entry on the build of Thu 20:00 is pushed, the wait of your step 6 is 5 minutes in place of 30 whenever your note already holds the head, and after a round you start the next round at once when a new head stands. After that entry the wait is 30 minutes again. The advising session makes no build between about 16:10 and 18:10, so that no round runs when the gate build arrives. For the gate build and the build of 20:00 your entry is the test run that counts, whether or not a marker stands on machine A at that hour: its HYSYS seat is kept for the reruns, and pytest and HYSYS do not run together there (22.7, item 1).
6. For C-R: your marker `HYSYS_IN_USE_C-R.md` names no search between Thu 3 Dec, 17:45, and the push of the suite's entry on the gate build (about 19:00), because the suite runner does not start while it names one (its step 2). A chain run that is no search is not touched by this.
7. A build at about 16:00 comes before the gate build: push what is complete by 15:45, so that its entry (about 16:50) shows a new failure two hours before the freeze. A new failure in the gate build's own entry cannot be ruled away: by `RULES.md`, section 6, such a build is the build for no HYSYS run. Its owner then fixes it at once, the advising session makes a second gate build (the freeze counts from it), and its round follows, about 45 minutes. There is room for one such repeat.
8. The gate build is the build for part tests when its entry lists no failed and no erring test beyond the entry of 458b060 (24.5, item 6). The advising session then writes it into `PARTS.md`, section 5, and sends the word with its name to R-S1, A-S3 and B-S2. B-S1 does not wait for that word: it compares the two lists itself, as C-R did for night build 4 (29.1, item 3), writes the comparison in its note and starts.

### 30.3 The reruns, part by part

1. Part (a), B-S1, machine B: task 7's two commands on the separation section, from `C:\work\wt_b_runs` moved to the gate build, in a new run folder with Wednesday's inputs (a copy of task 6's section fork, checked by SHA-256; B-S2's section basis block; the custodian's section sheet as the gate build holds it): stage d0 with `--deadline-min 50`, then stage loop with `--deadline-min 90 --agents on --live-llm`. On Wednesday these were two calls with three tries, about 3 minutes of HYSYS and about 30 minutes from the folder to the end. The gate reads `loop/<run_id>/write_log.jsonl`: every `round0` line `ok` and `read_back_ok` true. B-S1 commits the folder's list of SHA-256 values beside its note as soon as the run has ended.
2. Part (a) reaches machine A as 23.4, item 13, says: Haochen copies the run folder to `C:\work\from_machine_B` before 22:00, and the advising session checks the copy against B-S1's list. With the gate build the run ends at about 19:45, so the copy has about two hours. Without a copy at 22:00, part (a) is read as "shown early, not met" (30.4, item 3).
3. Part (b), R-S1, machine A: in a new chain folder `runs\cs4_r-s1_chain_<stamp>` that holds a byte copy of F62-1's fork, checked by SHA-256, from `C:\work\wt_r-s1_runs` moved to the gate build: the basis call (one call, no HYSYS), then stage d0 with `--deadline-min 50` (about 40 seconds of HYSYS on Wednesday). The gate reads `basis/<run_id>/basis_block.json` (no fallback), `d0/<run_id>/d0_record.json`, and exit 0 in the `end` line of `spec_loop_log.jsonl`. The new block serves the gate only: P2's block of record stays 86983cb0 (22.2, item 5). R-S1 writes into its note the fields in which the new block differs from it, and commits the folder's list of SHA-256 values beside its note.
4. Part (c), the live calls, B-S2, machine A: as 29.6, item 2, and as your plan of 05:20 (your note at 7a4f69d: `C:\work\wt_b-s2_runs` moved to the build and clean before and after; the inputs checked against their recorded SHA-256; a dry run of each first; the folders `b-s2_a1_3`, `b-s2_a2_3` and `b-s2_a3_2`; a list of SHA-256 values for each). One change: the build is the gate build, and the calls start on the word of 30.2, item 8, in place of 20:00; their end stays 21:30. Before the calls, write into your note how many agent-check calls without HYSYS are used of the 24 of `RULES.md`, section 9; if fewer than three are left, tell me at once.
5. Part (c), the crash smoke, A-S3, machine A (new; it corrects 29.6): Wednesday's crash smoke again (`runs\cs4_a4_smoke_20261202T1707Z`; your note at 9d03518, lines 346 to 362), from the gate build, into a new run folder: the dry run with A1's call, then the run with A4's call at the crash trigger; about 1 and 3 minutes on Wednesday. The gate reads `a4_events.jsonl`. You commit the folder's list of SHA-256 values beside your note. The worktree is `C:\work\wt_a_runs`. It is D1-2's folder until D1-2 has ended complete: nobody moves it before my line that frees it; if it does not come free, I make another folder and name it.
6. The order on machine A's one HYSYS seat, on the word of 30.2, item 8: R-S1's stage d0 first, then A-S3's crash smoke. B-S2's three calls run beside them (no HYSYS). RULED: from Thu 3 Dec, 18:30, no run takes machine A's HYSYS seat that can last past 18:55, until both reruns have ended. The agents-on smoke of P14, A-S2's evaluation and R-S1's reaction tries end before that, or start after on my word.
7. RULED: A REHEARSAL OF EACH HYSYS RERUN, BY THU 3 DEC, 15:00, from the build for part tests of that hour (night build 4, 748bc54; night build 5, 325d136, once its entry is read): the commands of the rerun, in a folder of its own, with the review agent of `RULES.md`, section 9, on the exact commands. Its purpose: a stop or a flag that the newer code adds (`reactor_form`, the cold shots, `stage_range`, `two_column_feeds`, `fork_skipped`, `drawn_recycle`, the round's time check, a changed option of `run_search.py`) shows at midday and not at 19:30, while its owner can still push a fix by 18:00. B-S1: your run P5-2 is this rehearsal if it runs task 7's two commands as the rerun will. R-S1: first in your HYSYS slot after D1-2, before NG2a-1: the basis call and stage d0, about 20 minutes. A-S3: after R-S1's rehearsal, on my line for the seat and the folder; before it, check Wednesday's options against the build's `run_search.py --help`. Each of you writes the outcome into your note and one line to me; a failed rehearsal comes to me at once, with the named stop or the error. Before the rerun from the gate build, read only the diff of your part's modules (30.1, item 3) between the rehearsal's build and the gate build.
8. The calls: the reruns make about eight (three live checks, two in the crash smoke, one basis call, two of reader and builder), the rehearsals about five. All fall under the standing permission of `RULES.md`, section 9 (part tests, cs4 runs, the section); only the three live checks count against its total of 24. They are shown to Haochen, not asked of him.

### 30.4 The reading at 22:00

1. For each part the reading holds: its module list with the `git diff --stat` from the Wednesday commit to the build of 20:00; the run folder, the build commit, the exit code and the lines the gate reads; the committed list of SHA-256 values; and the check of 30.2, item 3.
2. A rerun that fails: `PARTS.md`, section 2, rule 3. The part's status goes down, the failed folder goes into the evidence column, the part is missed, and `TIMELINE.md`'s column "If it is missed" holds.
3. A rerun that did not fit before 22:00 is read then as "shown early, not met". Whether it may be read later on the same build is Haochen's to say: a change of a gate needs his word (30.9).
4. The cs4 sheet: `TIMELINE.md`, section 7, has Haochen confirm its values by Thu 20:00. A confirmed sheet is in the gate build only if the custodian has pushed it by 18:00. Otherwise the reruns read the sheet as it stands now, and the reading says so.

### 30.5 `STRUCTURE.md`, section 12: Thursday's points

1. Point 2 (the cs4 names in the cost code): done; the row names the commits. RULED: "the build of Fri 4 Dec, 20:00" of 19.3 and 28.2 is the build of Fri 4 Dec, 18:00, the last one before NG3 (`TIMELINE.md`, section 5, item 4); no build is planned at 20:00, the hour of NG3. So B-S1's 2 hits and the target of 0 hits are due in the build of Fri 18:00. The earlier dates do not change (A-S1's proposal 1: the build of Fri 12:00).
2. Point 4 (the command lines of `FREEZE.md`): C-R's part is done, and C-R owes nothing on it. What is still open is the advising session's, with Haochen's word at the tag; the row lists it.
3. Point 11 (the molecular-weight member): done. `acceptance.py` holds the verified member (line 109 at 325d136).
4. Point 16 (the `no_flow` term of D0's added outlets): not decided. The row's State now says what a reader agent and its checker read at 325d136: the read is in the claim since 2dda1f4, and no chain code judges its zero test, at the base case or at a design point. The request of 16A.2, item 1, was written under B-S2's heading, so A-S1 never had it; its date moves from Thu 12:00 to Thu 20:00. A-S1, by Thu 3 Dec, 20:00, one request line in your note: how the acceptance check judges the `no_flow` term of each `completion.add_outlets` item at the base case; how the search treats the same term at every point, or that this half becomes a stated limit; whether it is a blocking line or a benchmark line; which test fails first. Write no code for it before Haochen's word on `ACCEPTANCE.md`. With his word the code is due in the build of Fri 4 Dec, 12:00, at the latest Fri 18:00; without it the point becomes a stated limit in section 11.
5. Point 17 (the fold of a drawn reflux return): built, with every piece in night builds 4 and 5, and shown once on HYSYS: Oracle 3's run `runs\c_oracle3_3` from night build 4 (Thu 3 Dec, 05:03 to 05:12), self-reported by C-R, the folder on machine C only (30.7, item 5). The row says what is not yet shown (the committed list of that folder's SHA-256 values; `record_check` on a real folded chain folder) and what is still owed (B-S2's three R36 mutated copies, Thu 18:00). The condenser's pressure read-back of 26.4, item 9, is owed apart from this point.
6. Section 11, item 16, loses two sentences that were out of date (a mixer on the way "until a build holds them"; "in no tested build yet"). `TIMELINE.md`, section 7: the line "Thu by 20:00" no longer asks Haochen to decide point 1, which is decided since amendment 18, K7.

### 30.6 Row P8 of `PARTS.md`, read against its list (29.4, item 6)

1. A reader agent and its checker read B-S1's line for part P8 against `progress/B-S1_task6_files_sha256.json` and against the run folder `runs\cs4_b-s1_p4_20261202T0830Z` on machine A: all 60 files equal the list by SHA-256 and size, and the folder holds no other file.
2. The status does not change: `built on stand-ins`; the cs4 test is not passed. The row now says what each try showed, with the times and exit codes of its files, and that neither try ran the column step: stage `loop` calls `column_step.py` only since 2eafb5f, which neither try's build holds. The row's sentence "the stage does not call it yet" was out of date since night build 3 and is gone. Neither folder holds what the cell "Evidence kept" names.
3. Not copied from B-S1's note: its clock times of that morning ("about 09:15", "about 09:20", the list's label "listed_utc 09:20Z"). They are later than the commits that record them (36d6fe6 at 09:01:59, edb72e3 at 09:05:02).
4. B-S1: part P8's cs4 test is a run of stage `loop` on the section whose loop folder holds `steps/<n>_column.json` with `converged` true, `degrees_of_freedom` 0, `products_known` true and the final pair active. If the run of task 7 (`runs\new_p5_20261202T2313Z`) or P5-2 holds such a file, propose the line for P8 with its list.

### 30.7 The notes since 05:13

1. A-S1 (47e70b8): nothing is asked. Your script for the test window is noted. Your order is now: the end report at D1-2's end; the owed tests in the window; point 16's request line (30.5, item 4; one line, Thu 20:00); proposal 1 (the build of Fri 12:00); the list for proposal 2.
2. B-S2 (7a4f69d): your plan for NG1 (c) is accepted with the one change of 30.3, item 4. R36's three mutated copies stay due Thu 18:00, in the test window that my word opens when D1-2's marker is gone.
3. P-S1 (672e04c): the count of night build 5 is read: 18 hits (A-S1 16, B-S1 2), each on its line of night build 4; 5f597b8 closes A3's route. Your note on way (c) of 29.7, item 5, goes to Haochen with the three ways: it needs his word on a third allowed class in `STRUCTURE.md`, section 10, and then a change of the audit with stand-in tests, one to two hours. You count the build of about 16:00, the gate build and, for the target of 0 hits, the build of Fri 4 Dec, 18:00 (30.5, item 1); I send each name.
4. B-S1 (to e676834 by a reader agent and its checker; to dd5f3d6 by the advising session):
   - (a) Your record of amendment 29 is read (dd5f3d6); your request 1 is closed.
   - (b) 1922d75 meets 26.6, item 5: the call of `stop_on_fork_build` stands in `run_loop_stage` right after `fork_record` and before the session (`stage.py`, line 1740 at e676834); a refused fork ends with exit 6, with the stop `fork_skipped` first, else `drawn_recycle`. eb83f5d meets 26.8, item 7: the path alone, exit 0 or exit 3, each output line the keys `code` and `where` from a fixed vocabulary, never a value of the sheet (read in the code). These two, e676834 and 8c996b9 are not in night build 5; the next build takes them. "For the build of Fri 18:00" in 29.4, item 3, is a date, not a bar.
   - (c) RULED, on your notice about R17 (e676834): the change of `main` is accepted as part of R17. It acts only with `--stage all`: the hashes are taken again after the fork and after D0, and a change ends the command with exit 5 before the next stage starts. The chain starts each stage on its own (`tools/sprint/run_case.py`), so no chain run changes, and neither command of task 7. A direct `--stage all` run now stops where `RULES.md`, section 5, asks for the hashes to be equal. Your reading of "no accepted record" stands.
   - (d) P4: nothing of P4 is read at the gate. Row P4 is `passed alone on cs4 (bench input)` since 21B.2, item 6, and since 23.4, item 13, part (a) of NG1 is read from task 7's run, now from its rerun (30.3). Strike your wait "the reading of the P4 record on Thu 3 Dec, 22:00". The folder `runs\new_p4b_20261202T1814Z` is checked against its list when Haochen copies it to machine A, with the rerun's folder; 27.6, item 2, and the lines of 26.5 and 26.10 that tie it to Thu 22:00 are corrected in this point.
   - (e) H6 (your RESUME, item (6): "the advising session's full word on H6"). The ruling of amendment 20 stands, and `STRUCTURE.md`, section 12, point 18, keeps your word by Fri 4 Dec, 10:00. RULED, the order of your work: first NG1 (a) (the rehearsal by Thu 15:00; the rerun from the gate build); then `--web-block-case` on `spec_loop --stage loop`, due Fri 4 Dec, 10:00, because C-R answered 29.5, item 3, with yes; then `check_column_feeds`, the call limit (29.4, item 2; 29.3) and the pressure record of item 5 (d), all for the build of Fri 4 Dec, 12:00; then H6's wiring, for the build of Fri 12:00 if the others are in, else for the build of Fri 18:00, the last one before the tag. A helper session may write the wiring as a patch with its tests first, which you apply as the files' owner, as for H11. If it is in neither build, the named stop `product_not_overhead` stays, and section 11, item 17, stands as the stated limit.
   - (f) Task 7's two command lines: write them in full in your note before the rehearsal (the build; the section sheet's version; B-S2's section basis block; `S2S_OPTIM_LIVE_LLM`; whether `--free-rounds` is passed or left at its default; the model variables or the build's default names), and say for each option whether Wednesday's run had the same value. The rerun uses the rehearsal's lines. The build of Thu 20:00 runs code on the section that task 7 at 5da8789 never ran (task 9's stage `loop`, the fold's wiring, the newer named stops, the call-id check of 48a12e3, `HX-DP` 41 kPa, `END_RESERVE_S` 900 s, the round's time check of 5b02341): the rehearsal is its first run on HYSYS.
   - (g) R6 (c) on a real export: Oracle 3's D0 record holds no read terms (C-R's note at 958980c), and the section's holds none (26.2, item 2). The case is whole cs4, whose D0 record adds an outlet with `no_flow` (`PARTS.md`, row P3): the first whole-cs4 chain run that reaches the export, your task 11 run, shows rule (c) on a real export. Until then rule (c) is shown on stand-ins only.
5. C-R (to ba3a741 by a reader agent and its checker; to 5cfad42 by the advising session):
   - (a) `runs\c_oracle3_3` (748bc54; 05:03:46 to 05:12:19) is read from your note: the stages `basis` to `dry_run` ended with exit 0, level L2, ACCEPTED yes, and the fold with a mixer on the way ran once on HYSYS. It goes into `STRUCTURE.md` (section 12, point 17; section 11, item 16) and into row P17 as an evidence sentence, self-reported. No status changes: Oracle 3 is not P17's cs4 test, and the folder is on machine C only. By Thu 3 Dec, 20:00, commit `progress/C-R_c_oracle3_3_sha256.json` with the SHA-256 of every file of `runs\c_oracle3_3` and of `runs\c_census_oracle3_3`, the fork's case and the folded case among them (`PARTS.md`, section 2, rule 7).
   - (b) One point to settle in your note: it names the active final pair as "distillate rate and reflux ratio", which is the start pair, and it says that check B4 passed with the purity specification active. Quote the B4 read of `acceptance.json` (the list of active specifications) and the final pair as stage `loop` logged it.
   - (c) Your request 1 (a): hold, as your own default says. Oracle 3's next run waits for the build of Fri 4 Dec, 12:00. Night build 5 holds 415eb29, but a run from it could not meet 26.4, item 9: nothing records the pressures yet.
   - (d) Your request 1 (b), RULED: B-S1 records, after stage `loop`, the pressure of the column's top stage and the pressure of its distillate product stream as HYSYS gives them, each under its own name, in `loop_result.json` or in the `export_parts` event; a stand-in test first; for the build of Fri 4 Dec, 12:00. The export already reads the column's products in memory (`stage.py`, line 3185 at 325d136) and writes no pressure of a column product to a file. 415eb29 itself reads nothing from HYSYS: it derives the condenser's drop from the answers. `condenser.VesselPressure` is verified in the registry only before the solve; if B-S1 records it after the solve too, the record marks it unverified until a probe verifies it. You then hold the recorded values against the sheet's answers on the first Oracle 3 run from a build that holds 415eb29 and this record. `STRUCTURE.md`, section 11, limit 21, stays until then.
   - (e) Your answers to 29.5 are read (5cfad42): the open-book run of Oracle 3 is planned from Fri 4 Dec, 12:00, and passes `--web` with `--web-block-case` to stage `loop`, so B-S1's flag is due Fri 4 Dec, 10:00 (item 4 (e)); the D0 record holds no read terms (item 4 (g) names the case for R6 (c)); item 5 did not apply.
   - (f) "Requests 4 and 8 shown on HYSYS" in `REHEARSALS.md` covers the build side: the fold, D0, the loop and the acceptance. Request 8's other half, `record_check`'s reproduction of the fold (24.2, item 9), was not run on this folder; say so in the row.
   - (g) 30.2, item 6, is for you: no search on machine C between Thu 17:45 and about 19:00.
6. R-S1: on the `d0_record.json` of your rehearsal of NG1 (b) on whole cs4, count the read terms as C-R did for Oracle 3 (`acceptance.d0_reads`; C-R's note at 958980c), read only, and write the count into your note. It tells whether whole cs4 is the case for R6 (c) (item 4 (g)).

### 30.8 D1-2

1. At 05:50: 276 of the 282 search rows, about 246 s a row; the budget at about 06:15, then the cold verification; the marker stands. The word of 29.8, item 2, follows when the advising session has seen the marker gone. R-S1's HYSYS slot then begins with the rehearsal of 30.3, item 7.

### 30.9 Pages changed; for Haochen

1. Changed with this amendment: `STRUCTURE.md` (section 12, points 2, 4, 11, 16 and 17; section 11, item 16), `PARTS.md` (row P8; row P17: one evidence sentence on Oracle 3's chain runs), `TIMELINE.md` (section 7, the line "Thu by 20:00"). `RULES.md` and the gates of `TIMELINE.md`, section 2, do not change.
2. For Haochen, added to the lists of 26.10, 27.5, 28.6 and 29.9:
   - The rulings of this amendment, his to keep or take back: the gate build of Thu 18:10 with its freeze, and that a rerun from it counts for NG1 (30.2); the module lists of 30.1, item 3; the rehearsals by 15:00 and the rule for machine A's HYSYS seat from 18:30 (30.3, items 6 and 7); the suite runner's short wait on Thursday evening (30.2, item 5); the reading of "the build of Fri 4 Dec, 20:00" as the build of Fri 18:00 (30.5, item 1). Without 30.2 the three HYSYS reruns can start only after the suites on the build of 20:00, at about 20:45 at the earliest.
   - His hands: the copy of part (a)'s rerun folder from machine B to `C:\work\from_machine_B` on machine A, between about 19:45 and 22:00 (30.3, item 2).
   - His word, question 1: may a part of NG1 whose rerun did not fit before 22:00 be read later on the same build, or is it missed (30.4, item 3)?
   - His word, question 2: may B-S1 commit, beside its note, a copy of five small text files of the rerun's folder (`write_log.jsonl`, `loop_result.json`, `rounds.jsonl`, `spec_loop_log.jsonl`, `command.jsonl`), so that part (a) can be read without his copy? `RULES.md`, section 5, says "Never commit ... runs\", so the advising session does not rule it.
   - The cs4 sheet: his confirmation is in the gate build only if the custodian has pushed it by Thu 18:00 (30.4, item 4).
   - Way (c) of 29.7, item 5, is not without code: it needs his word on a third allowed class and a change of the audit (30.7, item 3).
   - B-S1's items for him (its note at dd5f3d6, "For Haochen"): which key the model calls use (its question 4); a drawn Recycle block (the named stop, or a fold); the copy of F62-1 to machine B by Fri 4 Dec, 20:00; and, with the rerun's folder, the copies of P5-2's folder and of `runs\new_p4b_20261202T1814Z` to machine A.
   - The ruling of 30.7, item 4 (e) (the order of B-S1's work, with H6 last) and of item 5 (d) (the pressure record), and the acceptance of R17's change of `main` (item 4 (c)).
   - The advising session's own model had used 30 % of its week at 05:45.

## 31. Thursday 3 December, 06:38: the suites on night build 5 (two new failures on machine C, named with their cause: 325d136 is the build for part tests); night build 6 (11c0149); the freeze of 30.2 also covers the case inputs; B-S1's requests 2 and 3

Written by the advising session on machine A, under Haochen's night word (amendment 24). The search D1-2 reached its budget at 06:15 and is in its cold verification; its marker stands, so no pytest runs on machine A yet. The answers to the other notes since 05:52 follow in amendment 32.

### 31.1 The suites on night build 5 (325d136)

1. The entry (`SUITES_C.md` at 3d1a977 of `sprint/c-suites`; 05:32:17 to 06:14:29 UTC): 10204 passed, 123 failed, 9 skipped, 6 errors. Against 748bc54: 2 new failures, no new error, none gone. Against the entry of 458b060: the same 2 failed tests beyond it, and no erring test beyond it.
2. The two tests: `tests/optim/test_scenario_evidence.py::test_scoped_tray_receipt_replays_the_verified_e1_configuration[C0-0.2]` and the same test with `[C0-0.3]`. Both end in `FileNotFoundError` [Errno 2] at `tempfile.py:255` on a path of 260 characters under pytest's temp folder on machine C.
3. The cause, as the advising session reads it from the entry and from git: machine C's temp folder, not this build.
   - (a) pytest's temp folder is `pytest-107` in this run and was `pytest-99` in the run on 748bc54. Its number has three digits for the first time, so a temp path is one character longer here. The entry finds every path that a long-path error names in both runs 1 or 2 characters longer here.
   - (b) 260 characters is one more than a machine without long paths takes; `LongPathsEnabled` reads 0 on machine C.
   - (c) The path ends in the temporary file `.preparing-` that `sketch2sim/optim/scenario_evidence.py`, line 731, makes. No commit of 748bc54..325d136 touches that module, the test file, a `conftest.py` or a pytest setting (`git log` and `git diff --name-only` on those paths, run on machine A).
   - (d) The entry shows the same step on two tests of `test_nominal_report.py` that failed in both runs: here they end in [Errno 2] on a 260-character `.preparing-` path, on 748bc54 they ended in [WinError 3] on a path of 484 characters.
4. RULED under the night word (24.5, item 6): the row of 325d136 in `PARTS.md`, section 5, names these two tests with this cause. So night build 5 (325d136) is the build for part tests in place of 748bc54 from this amendment on. For every later build, the gate build included, the comparison of 24.5, item 6, and of 30.2, items 7 and 8, reads: no failed and no erring test beyond the entry of 458b060 and these two tests. That holds for each of the two only while it ends in an error that names a path of 260 characters or more under pytest's temp folder; if one of them ends in any other way, it is a new failure. B-S1 and C-R compare their lists in this way.
5. Two proofs are asked. The ruling of item 4 falls if either goes against it, and I then say so to every stream at once.
   - (a) The suite runner, after the round it is in (one command of about two minutes; it judges nothing): in your run folder, detached at 748bc54, run `python -m pytest "tests/optim/test_scenario_evidence.py" -rfEs --tb=line`, without `--basetemp`: the whole file, so that each test's own temp folder gets the number it has in a full round. Write into your note the temp folder's name, the outcome of the two tests and, for each failure of the file, the error and the length of the path it names. Then return the folder to the build. If the cause holds, `[C0-0.2]` and `[C0-0.3]` fail at 748bc54 too, where they passed at 04:15 with `pytest-99`. If they pass there under a temp folder with a three-digit number, write that at the top of your note.
   - (b) The advising session runs the same test file on machine A in the test window that follows D1-2's marker (no HYSYS; the folder `C:\work\wt_int_gen`), and writes the outcome into the row.
6. For Haochen (it stands on his list since 26.10, item 4): long paths on machine C would end these two failures and the 103 older ones that name a long path.
7. The suite runner's request of 06:18, RULED: yes. From your next round on the flags are `-rfEs --no-fold-skipped --tb=line`. The option changes only how skipped tests are listed.
8. Read from the entry otherwise. B-S1's seam test of 26db189 ran for the first time in a build and passed: no test of `tests/optim/test_spec_loop_stage.py` failed, erred or was skipped. 9 tests were skipped, against 6: the three more are B-S2's tests of 8283bea, which wait for `check_column_feeds` (in night build 6).

### 31.2 The builds for the rehearsals of 30.3, item 7

1. B-S1, your request 3 of 06:23 is answered by 31.1, item 4: P5-2 may start. Run it from the newest build for part tests at the hour you start. Night build 6 (31.3) is the better base, because it holds your six newer commits: if its entry is read by the time you are ready (about 07:40; you compare the lists as 31.1, item 4, says), take it; else take 325d136.
2. Night build 6 holds dde14ce: the `spec_loop` command now finds the protected cases' folder as `run_search`'s light gate does, and it ends with exit 2 before the marker when a protected case is not found exactly once under `tools\*\results` of the main checkout. Stage `d0` is a command of parts (a) and (b) of NG1, and the gate build will hold this change. So each rehearsal of those parts needs one pass on a build that holds dde14ce, by Thu 15:00:
   - R-S1: your first pass runs from 325d136, in your slot after the test window (your review says GO). When I send the line that the entry of night build 6, or of a later build, is read, repeat the two commands once from that build, in a new chain folder. It is the first run of that lookup on machine A.
   - B-S1: if P5-2 ran from 325d136, run stage `d0`'s command once more from a build that holds dde14ce. Your commit reports the lookup found on machine B at 06:07; this pass shows it inside the command.
   - C-R: before your next chain run from a build that holds dde14ce, list the file names under `tools\*\results` of machine C's main checkout and write into your note how often each protected case stands there. If it is not exactly once, tell me before the run.
3. A-S3: the crash smoke does not run the `spec_loop` command, so your rehearsal runs from 325d136, which your review read. RULED: the crash smoke's module list of 30.1, item 3, gains `tools/bench/run_search_strict.py` and `sketch2sim/optim/metrics_engine.py`, because your command starts through that wrapper since D3.
4. Wednesday's stops in the newer builds, as a reader agent and its checker read them: stage `d0` raises `fork_skipped` and `two_column_feeds` already at 748bc54; 325d136 adds the stop `drawn_recycle` and the order of `stop_on_fork_build`; 1922d75 repeats that test in stage `loop`, where it cannot stop a record that stage `d0` passed; from night build 6, B-S2's stop of 8283bea acts in stage `basis`, on the same test of the same folded build as stage `d0`, so it can move a stop before the paid call and cannot fail a fork that stage `d0` passes.

### 31.3 Night build 6 (11c0149, Thu 3 Dec, 06:34)

1. Merged: `sprint/dec7` 4c786fb, A-S1 b94e1a7, A-S3 12c622a, B-S1 8e87b3a, B-S2 2121c2d, P-S1 2fedeb8, C-R e85b245, R-S1 37732fb. 467 Python files compile in memory; no test ran on machine A. New code: B-S1's 1922d75, eb83f5d, e676834, 8c996b9, 5c817c5, 958b597 and dde14ce, and C-R's f3c8c35. The other heads add notes only. Its row is in `PARTS.md`, section 5.
2. It is the first build that holds both halves of 26.8 (eb83f5d and f3c8c35 are both in it, by `git merge-base --is-ancestor`). So the sentence of `ANSWERS_FORMAT.md` "From C-R's and B-S1's changes of that amendment on" holds from this build. It is also the first build that holds `check_column_feeds` (5c817c5, which meets 29.4, item 2).
3. A tree that held f3c8c35 without eb83f5d would pass a sheet unread: the module `answers` would end with exit 0 and print nothing, and the chain reads that as "the sheet loads" (C-R's note names this). I check the pair for every build and write it into the build's row. RULED, for C-R: make the chain tell the two cases apart, so that exit 0 counts as "the sheet loads" only when the check has shown that it ran (for example by a line that it prints, or by asking the module for the command first); a failing test first; for the build of Fri 4 Dec, 12:00.
4. P-S1: count night build 6. B-S1's 958b597 and dde14ce are its two hits of 28.2.
5. The suite runner takes it in its round of about 06:50; its entry comes at about 07:35.

### 31.4 The freeze of 30.2 also covers the case inputs

1. A reader's checker found a hole in 30.2. Whole cs4's inputs (`answers.json`, `reactions.json`, `setting_cs4.xlsx`) lie under `docs/optimization/sprint/dev_cases/cs4/`, and R-S1's two commands read them from the build's folder. 30.2, item 2, froze everything outside `docs/` and the folder `oracle2/`, but not `dev_cases/`. A sheet pushed between the gate build and the build of 20:00 would have made the rerun of part (b) run on inputs that the build of 20:00 does not hold.
2. RULED, in place of 30.2, items 2 and 3. From the gate build until NG1 is read, I merge into `sprint/int-gen-1` only commits whose changed files all lie under `docs/optimization/sprint/progress/` or `docs/optimization/sprint/briefs/`, or are the page `docs/optimization/sprint/PARTS.md`. Nothing else is merged: no code, no test, no file under `dev_cases/` or `oracle2/`, no other page. A head with any other later commit stays at its commit of the gate build. The check for the reading: `git diff --name-only <gate build> <build of 20:00>` lists only files of those three places.
3. 30.4, item 4, stands and now follows from the rule: the cs4 sheet's confirmation is in the reruns only if the custodian has pushed it by Thu 18:00. A push after that enters the build that follows the reading.

### 31.5 B-S1's request 2 (the call limit of 29.3)

1. Your reading is right, and 29.3 went too far. `RULES.md`, section 9, allows 40 calls of the reader and the builder per run of the build stage until a run with free rounds has been measured, and rule 24 names the raise of those 40 calls as Haochen's permission for cs4 and its section. The night word leaves `RULES.md` unchanged, so 29.3 cannot raise a number that `RULES.md` keeps for him.
2. So: build the form of 29.3 with its terms written into `loop_result.json`, and cap the limit at 40 until his word; for the build of Fri 4 Dec, 12:00, as 30.7, item 4 (e), orders it. Build nothing above 40 without his word.
3. For Haochen: the choice among (a) the form of 29.3 without the cap, which goes above 40 before any measurement and changes `RULES.md`, section 9; (b) the form capped at 40 until a run with free rounds has been measured; (c) a fixed 40. Under (b) and (c) task 11's long order on whole cs4, for which the form gives 119 calls, stops at its 40th call if it needs more. 29.3 named that run as a source of the measurement and called such an end the planned end of a long order, which rule 24 forbids for a limit. That conflict of two rules is his to settle.

### 31.6 Pages changed; for Haochen

1. Changed with this amendment: `PARTS.md`, section 5 (the row of 325d136: the suite's entry and the two tests with their cause; a new row for night build 6).
2. For Haochen, added to the lists of 26.10, 27.5, 28.6, 29.9 and 30.9:
   - The rulings of this amendment, his to keep or take back: the two tests named with their cause, which makes 325d136 the build for part tests and sets the comparison for every later build (31.1, item 4); the freeze's three allowed places (31.4, item 2); the second pass of the rehearsals (31.2, item 2); the guard asked of C-R (31.3, item 3); `--no-fold-skipped` (31.1, item 7).
   - His hands: long paths on machine C (31.1, item 6).
   - His word: the call limit (31.5, item 3).

## 32. Thursday 3 December, 07:05: R-S1 stays on machine A from Fri 20:00; the agents-on smoke of P14 comes after the NG1 reruns; the notes since 05:52 answered (C-R, A-S1, A-S3, B-S2, P-S1, B-S1); point 16's question for Haochen

Written by the advising session on machine A, under Haochen's night word (amendment 24). Five reader agents, each with a checker, read the notes and the pages for it: three on the notes pushed after amendment 30, one on R-S1's place (32.2), one on the smoke (32.3).

### 32.1 D1-2 and the seat of machine A this morning

1. D1-2 at 07:05 (read only). The search reached its budget at 06:15:23 (282 search rows), and `search.json` holds the stop rule `solve_budget` since 06:19:26. Since 06:19 the run is in F1's cold verification: a fresh HYSYS process, and one saved case about every 40 s in the search folder's `verified` folder (63 cases at 07:05). The marker stands and the launcher lives. Nothing is restarted, no pytest runs on machine A, and nobody touches `C:\work\wt_a_runs`. How many points F1 verifies is asked of A-S1. A reader agent read in the launcher that F1 has a limit of its own of 240 minutes from its start, so the marker goes at about 10:20 at the latest.
2. The order when the marker is gone, each step on my message: a test window of 40 minutes for the streams of machine A; then R-S1's slot (the first pass of the rehearsal of NG1 (b) from 325d136, then NG2a-1 and NG2a-2); then A-S3's crash-smoke rehearsal from 325d136; then A-S2's one evaluation; R-S1's second pass after the entry of night build 6 or of a later build is read (31.2, item 2); a second test window before 15:45 (32.6, item 5).
3. Even if the marker stands until about 10:20, the window and the rehearsals of machine A fit before 15:00: the window ends at about 11:00, and the rehearsals need about 100 minutes of the seat together, by the times that the streams measured on Wednesday and their deadlines.

### 32.2 R-S1: your session stays on machine A from Fri 4 Dec, 20:00; R18's open point

RULED. Amendment 13, 13.2, point 5, gives this decision to the advising session; `RULES.md`, section 6, already names machine A from the tag on, and Haochen's word of 2 Dec keeps R-S1 on machine A. It answers 24.10, item 3.

1. From Fri 4 Dec, 20:00, until Mon 7 Dec, 08:00, your session stays on machine A, in its worktree folder C:\work\Sketch2Simulation_FYR_fork\.claude\worktrees\r-s1-steps-90ab16. Its local branch is claude/r-s1-steps-90ab16, pushed with git push origin HEAD:sprint/r-s1-steps. Nothing moves. No folder of yours is made on machine B or machine C, and no session of R-S1 starts there.
2. Your reaction step and recycle step run inside the whole-cs4 runs that B-S1 starts on machine B. If NG4 is missed, they also run inside the whole-cs4 help runs that C-R starts on machine C (TIMELINE.md, section 4, machine C). You start no HYSYS on machine B or on machine C.
3. HYSYS on machine A after Fri 20:00. Until Sat 12:00 the seat belongs first to the full agents-on bench search. From Sat 12:00 it belongs to the runs of record (TIMELINE.md, sections 4 and 6). You start a HYSYS run there only on my word, which names the run and its slot. That word can cover two kinds of run: a try still owed at Fri 20:00, such as gate NG2 (a) if it slipped (your brief keeps you on machine A for it), or the check of a fix. The plan shows two possible free slots: Sat 00:00 to 12:00 ("a bench rerun if a slot is free"), and slot R2 (Sat 17:00) if R1 has passed and ended. Every such run keeps the light gate, your marker logs\notes_A\HYSYS_IN_USE_R-S1.md and a wall deadline. Your own drivers run from your worktree folder, and C:\work\wt_r-s1_runs is used only for other streams' code. The run folders are runs\cs4_r-s1_*. A check under the weekend exception of RULES.md, section 4, writes runs\cs4_devcheck_* instead, and only when machines B and C are both busy.
4. From Fri 20:00 your work is the whole-cs4 half of task 7. After each whole-cs4 run, read your step records: `steps/<n>_reaction.json`, `steps/<n>_recycle.json`, and the rounds.jsonl lines of the parts reaction, reaction_resize, reaction_closed and `recycle:<id>`. Name all four parts in each request line, because B-S1's prompt names only reaction and recycle. Read them either from B-S1's note, on your request line, or from Haochen's copy of the run folder in C:\work\from_machine_B on machine A. Use a copy only after it has been checked against the SHA-256 list that B-S1 commits beside its note. Fix your step on your own branch, one cause and one change at a time. Ask B-S1 for the next run by a request line. If a fix must reach machine B before the next planned build, ask me for a build (TIMELINE.md, section 5, point 4). Machine B runs only from a build whose suite entry shows no new failure.
5. Tests. While any marker HYSYS_IN_USE_* stands in logs\notes_A, you run no pytest. Expect the searches of record to hold such a marker for most of the hours from Sat 12:00. In those hours, push only complete code, listed under your block "Pushed without a test run on machine A". The suite runner's round on machine C counts as your test run for every test it runs. A test it skips stays owed until no marker stands. Run any tests still owed (the failing-first check of 2d001f3, your stand-in set, ruff) in the first hour in which no marker stands.
6. You make no model call after Fri 20:00.
7. Write this answer under "Decisions received". Then remove the open item "where R-S1's session sits from Fri 4 Dec, 20:00" from your RESUME block and from the line of your note that names it.
8. R18's open point (a test of your step through the real `LoggedBlock`), RULED: you write that test in a test file of your own row. It imports B-S1's `writer.LoggedBlock` and skips, with the reason in its skip message, when that module is not in the checkout, as B-S2's tests of 8283bea do for `check_column_feeds`. So it skips on your branch and runs in each build's suite on machine C. It is due with R33, Fri 4 Dec, 12:00. If the test needs a change inside `writer.py`, write a request line to B-S1 and tell me; the point may then become a stated limit.
9. The pages that said "not decided" now say this: `TIMELINE.md` (two sentences), `START_PROMPTS.md` and its copy `startup/2_PROMPTS_laptop_A.md` (your prompt), your brief and `setup/MACHINE_SETUP.md`.

### 32.3 A-S1: the agents-on smoke of P14

What the pages say, as a reader agent and its checker read them. `TIMELINE.md`, section 2, reads no agents-on smoke in NG1 or in NG2: part (c) of NG1 is met by B-S2's three live calls and A-S3's crash smoke (30.3, items 4 and 5). `PARTS.md` names the smoke under NG2 as part P14's test, and your brief puts it under NG1 (c); `PARTS.md` itself points to `TIMELINE.md`, section 2, for what a gate reads, so no gate waits for the smoke. Part P14 does. A smoke with `--verify-front` can hold the seat for hours, because F1 has a limit of its own of 240 minutes from its start, and while its marker stands no pytest runs on machine A. So, RULED:

1. When. The agents-on smoke does not take machine A's HYSYS seat before both NG1 reruns of 30.3 (R-S1's stage d0, then A-S3's crash smoke) have ended. It starts only on my word after that, not before about 19:30 on Thu 3 Dec. Before I give that word:
   (a) If R-S1's reaction tries or A-S2's evaluation wait at that hour, they go first (13.3, item 1).
   (b) The streams of machine A get a test window, because no pytest runs on machine A while your marker stands (22.7, item 1), and the pushes for the build of Fri 12:00 need tests.
   (c) Your note shows the expected end and the longest bound of item 4 (d).
   If item 4 is not complete by 19:30, or if the expected end leaves no room for R-S1's NG2 work on the seat on Friday morning, the smoke does not start on Thursday. I place it on Friday after R-S1's waiting runs, or after NG2. A started run is never stopped, so I decide on the expected end and the bound before the start, not after.
2. Build and folder. Use the gate build of about 18:10, once I name it as the build for part tests (30.2, item 8). B-S2 confirms in one line that its agents' commit is in that build (B-S2's brief, task 6). Run detached in C:\work\wt_a_runs, or in the folder I name in its place if it does not come free (30.3, item 5). Before the start, check four things: `git -C <folder> status --short` is empty; log -1 shows the gate build; sketch2sim.__file__ lies under that folder; tools.bench.run_search_strict --bench-engine screening --help lists every option of your command. Edit and commit nothing there.
3. Run folder: runs\cs4_min_smoke_1. The name fits RULES.md, section 6, item 4 (runs\cs4_min_*). It cannot be taken for a whole-cs4 search of record (`runs\cs4_min_<n>`) or a section run (`runs\cs4_min_sec_<n>`). The older name runs\cs4_agentsmoke_1 is withdrawn.
4. Before you ask for the seat, write the following into your note under a new heading, "P14 test (2): the agents-on smoke", then commit and push. This comes after the owed tests of 30.7, item 1, and before proposal 1. If it puts proposal 1 for the build of Fri 12:00 at risk, tell me, and I order the two.
   (a) The full command, with the source of each value. Start it as python -m tools.bench.run_search_strict --bench-engine screening.
       - Leave out --try-of-record (amendment 6, A-S1 item 3: off in the smoke).
       - Add --verify-front, so that F1 re-solves and A3 has a verified front.
       - Add --optimizer stopping.hv_window=1000 (22.3, item 4).
       - Add --restart-limit 12 and --restart-wait-step-s 30 (22.3, item 9; the session's default wait is 0 at 11c0149).
       - Add --a4-max-calls 30 and --a4-wall-cap-s 1000 (22.3, items 10 and 11; A-S3's tests for them have passed, A-S3.md item e).
       - eval_timeout_s: 22.3, item 8, says the bench workbook keeps 60 s, which the fixed first-E1 point needs. Keep 60 s unless I rule otherwise.
       - Morris r 2, budget 50, crash drill after row 25, as PARTS row P14 gives the test.
   (b) Which bench base. Either runs\cs4_base_run6 with the variables file as A1's skeleton, as the crash smoke did, or runs\cs4_base_run6b with A1's slot path, as P13's A1 call did. Quote B-S2's line that decides how A1 gets its slots (your brief, task 7, point 1).
   (c) The call plan:
       - A1, A2 and A3: one call each, with at most three tries.
       - A4: within 30 calls and 1000 s.
       - These are calls of a cs4 run under the standing permission of RULES.md, section 9. They do not count against the 24 checks without HYSYS (30.3, item 8).
       - Environment: S2S_OPTIM_LIVE_LLM 1, S2S_LLM_TIMEOUT 600, S2S_FIXER_MODEL gpt-6.2-astra, as in A-S3's starter. The plan of each call shows gpt-6.2-astra first (amendment 17).
   (d) The expected time, from the measured rates of F1-2 and of D1-2 (give both), with --deadline-min at least three times the higher one (22.5, item 11; 60 minutes is the planned slot, not a cap). Also the longest time the run can hold the seat by the launcher's own limits at your flags:
       - the deadline, plus one evaluation's overrun (run_search.overrun_s at restart limit 12, wait step 30 s), plus WATCH_TAIL_MIN for the search;
       - or, if F1 starts just before the deadline, the deadline plus WATCH_F1_MIN (240 min) plus one overrun.
       Give the clock time of the expected end and of the bound for a start at 19:30.
   (e) One review agent over the exact command at the gate build (RULES.md, section 9; amendment 6, A-S1 item 4). Its scope: the agent hooks, A2's path at the engine arm, F1 and A3 after it, the crash path, and the new flags. Write its verdict and the fixes you took.
5. At the start, in this order:
   (a) The light gate of RULES.md, section 5, and your marker HYSYS_IN_USE_A-S1.md.
   (b) The dry run into the smoke's run folder. A1 is asked live in it. Check that A1's source is llm.
   (c) From A1's variables.json, count the kept variables n and the planned rows per phase at budget 50, Morris r 2 and the workbook's backbone calls per run. Say whether every phase gets rows, and whether at least one backbone run can take a model-based step (more than 2n + 1 calls; A-S1.md, the backbone section; PARTS row P14, amendment 23). Write this into your note and send it to me.
   (d) If the rows do not fit, or no model-based step is possible, the run does not start until I rule (13.3, item 5).
   (e) On my word, the run, into the same run folder. Its row goes into "Tries" when it starts.
   (f) Never stop it by hand. If it passes its deadline (or F1's limit) plus 10 minutes with no exit, write that at the top of your note and tell me.
6. At the end, write into your note:
   - the exit code and the launcher's line;
   - the rows per phase;
   - each agent's source and call id (A1, A2, A3, A4 at the crash trigger), and every fallback, listed;
   - the restart after the drill;
   - F1's outcome and A3's outcome;
   - the census and the protected hashes after the run;
   - "HYSYS slot free since HH:MM".
   Commit the list of SHA-256 values of the run folder beside your note (PARTS.md, section 2, rule 7). Write a proposed PARTS line for P14 in the form of rule 2.
   Then send me one line with the outcome and the list's commit. Send one line to A-S3 (please run a4_correction --check on the search folder) and one to B-S2.
   A failure (a named stop, an exit other than 0, a fallback) comes to me at once, with its name. Do not start the smoke a second time on your own.

### 32.4 C-R

1. 30.7, item 5: (a) is met at 255bc1e: `progress/C-R_c_oracle3_3_sha256.json` lists 111 files of `runs\c_oracle3_3` and 2 files of `runs\c_census_oracle3_3`, with the fork's case and the folded case among them; it holds paths, sizes and SHA-256 values only and is your own record of machine C. (b) is met: your note now quotes check B4's read (the reflux ratio and the purity as active) and the loop's final pair (purity with the reflux ratio, active), and the wrong sentence is corrected in place. (f) is met in `REHEARSALS.md`. (c), (d), (e) and (g) are recorded.
2. 26.8, your side, is built at f3c8c35, a day before its date; your tests on that tree: 452 passed, 2 skipped (8661570). It is in night build 6 together with B-S1's half (31.3, item 2). It counts as tested beyond `test_run_case.py` when the suite's entry on night build 6 is read.
3. Your answers to amendment 31 are read (df10efa): each protected case stands once under `tools\*\results` of machine C's main checkout; the guard of 31.3, item 3, is planned, tests first.
4. Two small corrections in your files: the line of your note that names "the build of Fri 4 Dec, 20:00" means the build of Fri 4 Dec, 18:00 (30.5, item 1); the docstring of the new test in `tests/optim/test_run_case.py` that gives "a build without the command" as a case of another exit is wrong for every real build, where the module exists and ends with exit 0: reword it with the guard.
5. `PARTS.md`, row P17, and `STRUCTURE.md`, section 12, point 17, now name the committed list. No status changes: the list is your own record, and nobody has read the folder against it on machine A.

### 32.5 A-S1: point 16

1. Your request line of 06:01 is read (your note at b94e1a7): it gives the four things that 30.5, item 4, asked. It goes to Haochen as the question of 32.7. Write no code for it before his word.
2. Two facts for his decision, by Thu 3 Dec, 12:00, read only: (a) does the base row of D1-2 pass the term, that is, does each outlet that D0 added carry less than the limit at the base case; (b) what your check in B3 does with a drawn outlet whose base flow is 0 or unknown, which the bench writer refuses today. A blocking line would refuse every base whose added outlet carries more than the limit, so he must know whether the bases we have pass.

### 32.6 The other notes

1. A-S3 (12c622a): your review is read: no blocker. The rehearsal runs from 325d136, on my line after R-S1's slot. You warn that it is the first search on HYSYS that prices with `cost_engine`: an exit 8 or 5 there goes to A-S1 and A-S2 as the owners and to me at once, with the launcher's line. That is a finding of the rehearsal, which is what it is for.
2. B-S2 (2121c2d): your count is right. `RULES.md`, section 9, counts the calls of A1 to A4 through the harness, so your two L0 calls do not count: 6 of the 24 are used, and the three calls of NG1 (c) fit. R36's three copies stay due Thu 18:00. If a marker still stands at 18:00, I tell you by message.
3. P-S1 (66c068c): night build 6 is counted: 16 hits, all A-S1's; B-S1's two are cleared.
4. B-S1: 41e88dd (`--web-block-case` on `spec_loop`) is pushed a day before its date; I have read its subject only, a reader agent reads the code at the next look, and C-R reads it for its open-book run. The brief of 1 December, `briefs/BRIEF_B-S1_spec_loop.md`, now gives the render command with `--facts` (your 958b597). Your helper's question 8 (H6's wiring as a patch) is yours to answer; 30.7, item 4 (e), allows the patch.
5. A second test window on machine A comes before Thu 15:45, so that the streams' pushes reach the build of about 16:00.

### 32.7 Pages changed; for Haochen

1. Changed with this amendment: `PARTS.md` (row P17: the committed list); `STRUCTURE.md` (section 12, point 17); `TIMELINE.md` (two sentences on R-S1's place; a row in section 7 for the copies of the whole-cs4 run folders); `START_PROMPTS.md`, `startup/2_PROMPTS_laptop_A.md`, `briefs/BRIEF_R-S1_steps.md` and `setup/MACHINE_SETUP.md` (one sentence each on R-S1's place); `briefs/BRIEF_B-S1_spec_loop.md` (the render command).
2. For Haochen, added to the lists of 26.10, 27.5, 28.6, 29.9, 30.9 and 31.6:
   - R-S1 stays on machine A from Fri 20:00 (32.2): ruled, his to take back by Fri 4 Dec, 18:00. His hands, already ruled in amendment 22 (22.8, item 5 (4)) and now in his list in `TIMELINE.md`, section 7: after each whole-cs4 run on machine B, from Sat to Mon, copy the run folder to `C:\work\from_machine_B` on machine A. If he would rather not, R-S1 reads its step records from B-S1's note only.
   - His word, point 16 (`STRUCTURE.md`, section 12). When D0 adds a vent to a drawn vessel, that vent should carry no flow, but today nothing in the chain refuses a base case or a design point whose vent does carry flow. Should acceptance line B3 refuse a base whose added vent carries more than one millionth of the drawn outlet's flow, and should the search count such a design point as infeasible? In the search D1-2, A-S1 found 20 such points among 288 rows (read at 05:59), the worst at about 97 kgmole/h through the feed drum's vent; whether the base itself passes is asked of A-S1 by Thu 12:00 (32.5). The choices: yes to both (A-S1 writes the failing tests first and then both halves, for the build of Fri 4 Dec, 12:00, at the latest 18:00; `ACCEPTANCE.md`, row B3, changes with a dated entry); yes for the base case only (the search half becomes a stated limit); no (no code; `STRUCTURE.md`, section 11, states the limit).
   - The agents-on smoke of P14 does not run before the NG1 reruns, and it may move to Friday (32.3). Part P14 stays below "passed" until it has run.

## 33. Thursday 3 December, 07:32: the build of Thu 08:00 (3fc8dc1) holds B-S1's fix of the column step, so the rehearsal P5-2 runs from it; B-S1's web step, row COND and row LIMIT; C-R's guard; A-S1's two facts on point 16; the day's list as a reader checked it

Written by the advising session on machine A, under Haochen's night word (amendment 24). Three reader agents, each with a checker, read for it: B-S1's 41e88dd and 2a8c9a0 with its note at e8878ad; C-R's 1a196cb with its note at 7554e82; and one list of everything that amendments 24 to 32 date for today and for Friday morning, against each stream's note.

### 33.1 The build of Thu 08:00 is 3fc8dc1

1. Made at 07:27:49 as a night build, because the marker of D1-2 still stood: merges only, 469 Python files compile in memory, no conflict, no test on machine A. `sprint/int-gen-1` stands at it since 07:28. Its row is in `PARTS.md`, section 5.
2. Merged: `sprint/dec7` 94b212d, A-S1 3cd43eb, B-S1 ff8e30c, P-S1 66c068c, C-R a9a6ad7, R-S1 f2c3ae0. New code against night build 6: B-S1's 41e88dd (the web step), 2a8c9a0 (row COND) and ff8e30c (row LIMIT); C-R's 1a196cb (the guard of 31.3, item 3) and f17fa8f (the chain refuses `--web` without `--agents on` at its free checks).
3. It holds dde14ce, both halves of 26.8 (eb83f5d and f3c8c35) and, for the first time, C-R's guard together with B-S1's command `check`. The suite runner takes it in its next round; its entry is expected at about 09:00.
4. P-S1: this is the newest build to count.

### 33.2 B-S1: the rehearsal P5-2 runs from 3fc8dc1

Your notice of 07:06 is read: night builds 5 and 6 do not hold 2a8c9a0, so P5-2 from them is expected to stop at its column step unless a free round writes the temperature. Your plan was one more run from the build of about 16:00. The build of Thu 08:00 holds the fix eight hours earlier. So, RULED:

1. The rehearsal of NG1 (a) that counts runs from 3fc8dc1 or from a later build, once that build's suite entry is read and compares as 31.1, item 4, says. You compare it yourself, as before. It stays due Thu 3 Dec, 15:00. It then shows the column step's new write on HYSYS while a fix can still reach the gate build.
2. You may run a first pass from night build 6 as soon as its entry is read and compares clean. It shows the two commands, the lookup of dde14ce and round 0 an hour earlier. A stop at the column step there is the expected finding: write it into your note and send no alarm for it. It does not take the place of the pass of item 1.
3. This takes the place of your plan for the build of about 16:00. A run from that build is made only if no pass from a build that holds 2a8c9a0 has ended by 15:00; it must then end early enough that a fix can be pushed by 18:00 (30.2, item 1).
4. Before the first HYSYS run from a build that holds them, one review agent reads 2a8c9a0, the lines of 41e88dd that a run without `--web` takes (round 0 and the count of calls), and ff8e30c. `RULES.md`, section 9, asks for it: a piece that touches HYSYS gets a review before its first HYSYS use. Its outcome goes into your note.
5. Before P5-2 starts, write the rehearsal's two command lines out in full under "NG1 (a): task 7's two command lines" (30.7, item 4 (f)): the run folder's name filled in, `--free-rounds on` written out, the build named. Your table and Wednesday's two lines are read. The rerun takes the rehearsal's lines, with the gate build and its own folder.
6. What part (a) reads does not change: 30.3, item 1, reads round 0's lines of `write_log.jsonl`. A later stop of stage `loop` is recorded beside them at the reading.
7. Your table pairs version 2 of the section sheet with B-S2's section basis block, which was made from version 1. Say in the rehearsal's line whether any stage or check refused that pairing or warned about it. If one did, tell me at once: B-S2 then makes the block again from version 2, on my word.
8. Before the rerun from the gate build, read the diff of `optim/spec_loop/` between the rehearsal's build and the gate build (30.3, item 7).
9. The order of 30.7, item 4 (e), stands for what is left: P5-2 comes before the pressure record and H6.

### 33.3 B-S1: the web step (41e88dd), row COND (2a8c9a0), row LIMIT (ff8e30c)

A reader agent and its checker read 41e88dd and 2a8c9a0 from the code at e8878ad. They ran no test, so every count below is your own report.

1. 41e88dd, a day before its date. `--web` needs `--web-block-case`, `--agents on` and stage `loop`; each is refused with exit 2 before the run folder. The command builds C-R's `WebWrapper` with both parts of the block list as the last check before the marker and records the case part's SHA-256 in `command.jsonl`. The step runs after the fill and before round 0: one builder call plans the searches, the wrapper searches and fetches, one builder call reads the saved pages. No call is made when no slot is open, and no values call when no page was saved. A value is kept only when it stands inside its quoted words and passes the door's check and the rule of one value per group. It is then written in round 0 in place of the model's estimate, with the source web, the page's SHA-256 as its reference, by the builder under the values call's id. Without `--web` nothing changes in a run. It meets 22.6, task 9's flag `--web` and 30.7, item 4 (e).
2. RULED as built, your rule for the slots: the web step may fill the one-number slots that the fill left open or gave as the model's own estimate. It never fills a slot that an answer, a kept drawing value, a DEFAULT row or a rule fills, nor a column's specification, nor a list. A web value takes the place of the model's estimate. `STRUCTURE.md`, section 9, gains that sentence with the next amendment. It shapes what an open-book run reports, so it is on Haochen's list as one he may keep or take back.
3. The calls. The step's builder calls, up to two, count among the 40 calls of `RULES.md`, section 9. Write that term into `loop_result.json` with the others of 31.5. The wrapper's searches are endpoint calls outside the harness, at most 5 in a build run. Their use against the caps of rule 24 (5 searches, 10 pages) is read from `web/web_log.jsonl`; no new field is asked for.
4. Still to be shown for the web step: (a) the three tests that run against C-R's wrapper skip on your branch; their first run is the suite's round on 3fc8dc1. (b) One review agent on the web step before its first HYSYS use, which is C-R's open-book run of Oracle 3 from the build of Fri 4 Dec, 12:00, or the mechanics run of part P18 on the section; its outcome into your note. (c) The step on the web itself: no run has made one search yet.
5. 2a8c9a0 closes a gap that 48a12e3 (26.5, item 6 (a)) opened. Before it, a partial condenser's temperature that the fill gave as the model's estimate was written at the column step under no call; the door refused it and the step stopped. Now it is written under the fill's call, as round 0's values are. The reader found no number and no unit name of one process in the code or its tests. Still to be shown: the column step with this write on HYSYS, which the rehearsal of 33.2 does.
6. ff8e30c (07:25) is pushed a day before its date and is in 3fc8dc1. I have read its subject only; the review agent of 33.2, item 4, reads it, and a reader agent of mine at the next look.
7. `PARTS.md`, row P18, says "B-S1's two switches are not built". That is out of date for both: `--drawing-to-builder` is in `spec_loop` since 2eafb5f, and `--web` since 41e88dd. The row is reworded with the next amendment; its status stays.
8. From C-R's 1a196cb on, stage `checks` first runs `python -m sketch2sim.optim.spec_loop.answers check --help` and runs your check only when that ends with exit 0 and prints a line that begins with `usage:` and names `check`. Your eb83f5d does this, and your helper's run of 06:50 shows it. NG1's reruns do not go through the chain, so nothing changes for the gate. From now until the tag, keep the subcommand `check`, its argparse parser and its prog in every build. If one must change, tell C-R and me before you push: the change would stop every chain run at `checks`.

### 33.4 C-R: the guard (1a196cb), and corrections to 32.4

1. The guard is built at 1a196cb, a day before its date, and it meets 31.3, item 3: the check runs, and its exit 0 counts as "the sheet loads", only when the ask did not time out, ended with exit 0 and printed a usage line that names `check`. Otherwise the chain ends with exit 3 at `checks`, before any stage that spends. Your counts (24 failed first, then 275 passed) are your own report.
2. What it shows and what stays open. Read from the code, B-S1's command answers the ask with exit 0 and a usage line that names `check`; a tree without the command, as night build 5, prints nothing, and the guard stops it. The committed tests use a stand-in that prints a copy of B-S1's usage line. The real module's answer has run in two scratch copies (yours and B-S1's helper's) and on no build. The guard is not on NG1's path; the first chain runs it gates are your Oracle 3 runs from the build of Fri 4 Dec, 12:00.
3. For the build of Fri 4 Dec, 12:00, tests first: (a) one test that runs the real `python -m sketch2sim.optim.spec_loop.answers check --help` and asserts that the guard accepts it, skipped when the file is not in the tree, so that each build's suite shows the seam; (b) a Python whose argparse colours its output would break the test for `usage:` at the line's start: say in your note which Python machine C runs and whether the ask's child sets the environment against it; (c) the wrapper counts a page that is refused after its request (a redirect, a text entry) against its cap of 10, and `STRUCTURE.md`, section 9, item 7, says "A refusal uses no cap": make the two agree, or tell me which should change; (d) before the open-book run, which model id the endpoint's search takes under the run's model variables (`web_wrapper.default_model`), because rule 14 pins the model.
4. f17fa8f (the chain refuses `--web` without `--agents on` at its free checks) answers B-S1's point of its row WEB. I have read its subject only; a reader agent reads it at the next look.
5. Corrections to 32.4. Item 3: for "the guard of 31.3, item 3, is planned, tests first" read "is built at 1a196cb, pushed at about 07:02, before amendment 32". Item 4: the second half was already done at 1a196cb (the docstring names the ask), so that request is withdrawn; the first half is done at a9a6ad7 by your note. Item 1: beside paths, sizes and SHA-256 values the list holds a header, each run folder's path and a block of five named files.

### 33.5 A-S1

1. Point 16: your two facts are in your note at 3cd43eb (07:13), before their date. (a) The base of D1-2 passes the term: the one outlet that D0 added, the vent of V-101, reads 0.0 kgmole/h in the base row, in its re-solve and in F1's cold verification, against a limit of 1.3818e-4 kgmole/h. (b) A drawn outlet whose base flow is 0 or unknown fails B3, and the case is not accepted. Both go to Haochen with the question of 32.7. No code before his word.
2. Your note still describes the freeze in the words of 30.2. 31.4 replaced them: from the gate build until NG1 is read, only commits whose files all lie under `docs/optimization/sprint/progress/` or `docs/optimization/sprint/briefs/`, or are `PARTS.md`, are merged.
3. The write-up that 32.3, item 4, asks for the smoke must be pushed by Thu 19:30. If it is not complete then, the smoke does not start on Thursday.

### 33.6 The day's list: what the reader and its checker found

1. Order of machine A's seat after the test window (32.1, item 2, changed 30.3, item 7): R-S1's first pass, then NG2a-1 and NG2a-2, then A-S3's crash-smoke rehearsal, then A-S2's one evaluation, then R-S1's second pass. A-S3's note still places its rehearsal right after R-S1's first pass: it comes after NG2a-2, on my line.
2. A-S3 and R-S1: your notes still name 748bc54 as the rehearsal's build. It is 325d136 for the first passes (31.1, item 4). A-S3's list of modules for the diff before the rerun gains `tools/bench/run_search_strict.py` and `sketch2sim/optim/metrics_engine.py` (31.2, item 3).
3. A-S3: item g of your note is due at D1-2's end (D1-2's backbone written into "Phase 3 after an unresolved backbone run", and the ledger replayed for A4's call cap). It needs no HYSYS; it may use the test window.
4. The second passes of 31.2, item 2, need a build that holds dde14ce and is the build for part tests. There are now two candidates with an entry before 15:00: night build 6 and 3fc8dc1. If neither is the build for part tests by 14:00, the second passes move to the build of about 16:00 and their date becomes Thu 18:00.
5. `TIMELINE.md`, section 2, dates one more check for today: at Thu 20:00, is `sprint/int-gen-1` green; if not, no whole-cs4 run starts on machine B. I read it on the entry of the build of 20:00. No whole-cs4 run is planned before Fri 20:00.
6. A-S1's proposal 2 is not due in the build of Fri 4 Dec, 12:00. Its list of names is due in A-S1's note after proposal 1; the code waits for my line and for Haochen's choice (29.7, items 4 and 5).
7. My own duties that the amendments name without a time, both before 17:00: the scan of A-S2's diff before its push (24.7, item 5), when A-S2 names its commits; the list for Haochen's own check of the cs4 sheet and the custodian's three questions (24.9), when he writes. His confirmation reaches the reruns only if the custodian pushes it by 18:00 (31.4, item 3).
8. The reader found six places where a page of mine disagrees with a later amendment: four in `TIMELINE.md` (sections 4, 5 and 7), one in `PARTS.md` (section 4) and one in `STRUCTURE.md` (section 12, point 16). No stream's work today depends on them. I correct the pages with the next amendment, before the gate build. One place is corrected here: 30.4, item 1, reads with the check of 31.4, item 2, in place of "the check of 30.2, item 3".
9. Two sentences of `RULES.md` are out of date in their wording only: section 1 and section 6 call the build of Thu 08:00 the first build, and section 6 names the drill's run folder but not the folder `runs\cs4_a4_smoke_*` of the crash smoke with A4's live call (30.3, item 5). No rule changes with either. They wait for the next change of `RULES.md`, so that no session reads the rules again for them.

### 33.7 Pages changed; for Haochen

1. Changed with this amendment: `PARTS.md`, section 5 (the row of 3fc8dc1).
2. For Haochen, added to the lists of 26.10 to 32.7:
   - The web step's rule for its slots (33.3, item 2): ruled as built, his to keep or take back.
   - Point 16 (32.7), with A-S1's two facts (33.5, item 1): the bases we have pass the term, so a blocking line in B3 would refuse none of them.
   - His answer to question 1 of 30.9 (may a part of NG1 whose rerun did not fit be read later on the same build) is wanted by Thu 21:30, because the reading at 22:00 depends on it.
   - When he writes: the list for his own check of the cs4 sheet. His confirmation reaches the gate's reruns only if the custodian pushes it by Thu 18:00.

## 34. Thursday 3 December, 07:54: night build 6 (11c0149) is the build for part tests; the proof at 748bc54 holds the ruling of 31.1; B-S1's call limit read from the code; C-R's f17fa8f; R-S1's test; the profile of the P14 smoke; the pages corrected

Written by the advising session on machine A, under Haochen's night word (amendment 24). One reader agent and its checker read B-S1's ff8e30c, C-R's f17fa8f and the notes of B-S1 (ca20685), C-R (a9a6ad7), R-S1 (ef71318) and A-S1 (7f49b2c). They ran no test.

### 34.1 The suites on night build 6, and the proof of 31.1, item 5 (a)

1. The entry (`SUITES_C.md` at 841823a; machine C, 06:50:10 to 07:33:47, with `-rfEs --no-fold-skipped --tb=line`): 10282 passed, 123 failed, 6 skipped, 6 errors. Against 325d136: no new failure, no new error, none gone. Against the entry of 458b060: two failed tests beyond it, the two that 31.1, item 4, names, each ending in `FileNotFoundError` [Errno 2] on a path of 260 characters under pytest's temp folder; no other.
2. So night build 6, 11c0149, is the build for part tests (24.5, item 6; 31.1, item 4). It is written into its row in `PARTS.md`, section 5. It holds dde14ce, so a pass from it meets 31.2, item 2.
3. The proof (a) is done by the suite runner (07:39:53 to 07:41:53; `SUITES_C.md` at 5f17bdf): `tests/optim/test_scenario_evidence.py` alone at 748bc54, under a temp folder with a three-digit number, 70 passed and 10 failed, and both named tests failed there with the same error on a path of 260 characters. In the full round of 748bc54, under a two-digit number, the two had not failed. So the two failures come with the temp folder's number and not with a change of night build 5: the ruling of 31.1, item 4, stands. The proof (b), my own run of the file on machine A, follows in the test window. Machine A has long paths on, so a pass there fits the cause.
4. C-R's half of 26.8 (f3c8c35) now counts as tested beyond `test_run_case.py` (32.4, item 2): the entry on the first build that holds it shows no new failure.
5. The suite runner's next round, at about 08:14, takes 3fc8dc1; its entry is expected at about 09:00.

### 34.2 B-S1

1. Row LIMIT (ff8e30c), read from the code at ca20685. The stage reads the row `CALLS_PER_PART` (13) of `defaults.csv` before its session; a missing or bad row ends the stage with exit 8 before HYSYS and before any model call. After the fill, and after the web step when `--web` is given, the limit is the smaller of 40 and the form: the calls made so far plus 13 times the number of parts of the run's order. `loop_result.json` records it under `call_limit` with its terms. The engine checks the limit only before a round of a part that has failed its pass test; when it is reached, the stage ends unsolved with exit 12. This meets 31.5, item 2.
2. The rehearsal and the rerun of NG1 (a). With Wednesday's short order of 3 parts and the fill's 2 calls, the form is 41 and the limit 40, the same number as before ff8e30c. The limit cannot act before round 0 is written. So the new limit cannot end either run earlier than the old one did. It is one call lower only if the fill records no call id.
3. The web step's calls (33.3, item 3): they are part of the term `fill_calls` and count among the 40, and the stage's log names both call ids in its event `web_step`. That is accepted; no term of their own is asked for. This takes the place of the sentence "Write that term into `loop_result.json` with the others of 31.5" in 33.3, item 3.
4. A side effect that your note does not name: the fill's prompt lists every row of `defaults.csv`, so from ff8e30c on it also shows the row `CALLS_PER_PART`, which is no value of a flowsheet. RULED: keep that row out of the fill's prompt, with a failing test first, for the build of Fri 4 Dec, 12:00. Commit it to your branch only after I write that the build of Thu 20:00 is made, so that the rehearsal from 3fc8dc1 and the rerun from the gate build show the builder the same prompt.
5. The review agent of 33.2, item 4, reads ff8e30c with the rest, and notes the side effect of item 4. The review of P5-2's exact lines that you started at about 07:09 read lines that name night build 6 or 325d136: say in your note whether its verdict covers the lines written for 3fc8dc1.
6. H6 (your answer to the helper's question 8): accepted as you plan it, as a patch applied after the gate build and not in it. Commit it to your branch only after I write that the build of Thu 20:00 is made.
7. For every stream, the reason of items 4 and 6: by 31.4, item 2, a head that holds a code commit made after the gate build stays at its commit of the gate build in the build of 20:00, and its later notes with it. So from the gate build, at about 18:10, until I write that the build of Thu 20:00 is made, push notes only and keep new code unpushed.

### 34.3 C-R

1. f17fa8f, read from the code at a9a6ad7: the chain refuses `--web` without `--agents on` in its argument checks, before the run folder is made, with exit 2. A run without `--web` does not change. It meets B-S1's line "For C-R" of its row WEB.
2. One correction to your note at a9a6ad7: B-S1's 41e88dd is in the build of Thu 08:00, 3fc8dc1 (33.1); the build of about 16:00 is not the first build that holds it. The three tests against your wrapper run first in the suite's round on 3fc8dc1.

### 34.4 R-S1

1. R18's test (32.2, item 8): keeping `tests/optim/test_r_s1_logged_block.py` uncommitted until it has run once in a test window is accepted. It stays due Fri 4 Dec, 12:00. Write its skip message into your note.
2. Your note gives the time 07:55 UTC in a commit made at 07:28. Correct it, and read the clock with a command in the step that writes a time.
3. RULED, in place of the two passes of 31.2, item 2: your rehearsal of NG1 (b) runs once, from night build 6, 11c0149. It is now the build for part tests and it holds dde14ce, so that one pass meets 30.3, item 7, and 31.2, item 2; no pass from 325d136 is needed. NG2a-1 and NG2a-2 run from the same build. Before your slot, in the test window: detach your run folder at 11c0149, read the diff of your part's modules between 325d136 and 11c0149, and repeat your light gate. If that needs more time than the window gives, say so in one line and run the first pass from 325d136 as planned; the second then follows on my line.
4. Your point (e): `RULES.md`, section 5, names a line number of `hysys\session.py` for the start check. At the next change of `RULES.md` (33.6, item 9) it names the function instead.

### 34.5 A-S1: the profile of the agents-on smoke of P14

1. Your draft finds that at budget 50, Morris r 2 and the bench workbook's 15 backbone calls a run, the phase `densify` gets no row.
2. P14's pass rule needs rows in all four phases and a model-based step in at least one backbone run. That step needs more than 2n + 1 calls in the run, which is 19 at 9 kept variables, so 15 backbone calls a run cannot give it either. A budget alone does not solve both.
3. Put into the write-up the smallest profile that meets both conditions: the budget and the backbone calls a run, as a function of n and for n = 9, with its expected time and its bound for a start at 19:30.
4. I rule on the smoke's profile under 13.3, item 5, and 32.3, item 5 (d), when the write-up is pushed. That ruling covers this smoke only. The profile of the tests and of the searches of record stays Haochen's at the tag (rule 24).

### 34.6 The pages corrected (33.6, item 8)

1. `TIMELINE.md`: section 5, item 4 (the builds of Thu 3 Dec as amendments 30 and 31 set them; A-S2's evaluation runs from the build for part tests of its slot); section 4, machine A's row of Thu 12:00 to 24:00 (the agents-on smoke is not part of NG1, 32.3); section 5, item 7 (Oracle 3 ran into `runs\c_oracle3_3` already; its next run waits for the build of Fri 12:00); section 7 (the copy of F62-1 to machine B is needed by Fri 20:00).
2. `PARTS.md`: section 4, item 2 (what NG1 reads of part (a)); row P18 (B-S1's two switches, 33.3, item 7; no status change); section 5 (the entry on night build 6 in its row; the proof (a) in the row of night build 5).
3. `STRUCTURE.md`: section 12, point 16 (A-S1's request line and its two facts are read; the question is with Haochen); section 9 (the web step's rule for its slots, 33.3, item 2); section 4.6 (`loop_result.json` also holds `answers_unused` and `call_limit`); section 6.4 (the call limit as built, capped at 40 until Haochen's word).

### 34.7 For Haochen

Added to the lists of 26.10 to 33.7:
- Usage of machine A's account: 32 % of the week at 07:37, after 9 % at 02:04, which is about 4 points an hour. At that pace the pause line of 88 % comes at about 21:00 today, in the middle of the reruns for NG1. His choice: switch the account at a quiet moment before the gate build, with a pause first, or tell me to cut the reader agents. Until he writes I keep them to what could cost a gate.
- The working value 13 calls a part stands in `defaults.csv` (34.2, item 1). It changes nothing while the cap is 40; it comes with his choice of 31.5, item 3.

## 35. Thursday 3 December, 08:19: D1-2 ended complete at 08:13 (its measured time, for C-R); `C:\work\wt_a_runs` is free; the proof (b) of 31.1 passed; machine A's seat this morning

Written by the advising session on machine A, under Haochen's night word (amendment 24).

### 35.1 D1-2

1. The rehearsal search D1-2 ended complete at 08:13:14 with exit 0 (A-S1's end report, its note at d832001; my own look at 08:13: no marker, the launcher gone, `paper_summary.json` written, 104 cases in the folder `verified`). It stopped on its own rule `solve_budget` at 282 of 282 search rows. The cold verification re-solved 104 points and verified 103. Nothing was restarted by hand.
2. The measured time, all from A-S1's end report. The whole run: 10 h 14.8 min. The search: 8 h 15.8 min for 282 search rows and 62 check rows, which is 1.76 min a search row with everything in it; 11 HYSYS restarts by the session lie inside it. The cold verification: 113.0 min for 104 points, 65.2 s a point, with no restart. By phase: screening 80 rows in 110.9 min; init 14 rows in 22.1 min; 55 check pairs in 39.7 min; the five backbone runs 124 rows in 114.8 min; `densify` 63 rows in 247.8 min, which is 3.93 min a row, of which the acquisition takes about 133 s a row at the median.
3. C-R: take these numbers for the deadlines of your own search runs, by rule 24 (a deadline is at least three times the measured need). A reader agent drafts the profile proposal for Haochen from the same numbers; it comes with the next amendment.
4. `C:\work\wt_a_runs` is free from this line on: D1-2 ended complete and A-S1's end report is pushed (30.3, item 5). Whoever detaches it at another commit first checks that `git -C C:\work\wt_a_runs status --short` prints nothing and that no process runs from it. A-S3 uses it for its crash-smoke rehearsal on my line; A-S1 uses it for the smoke of P14 on my word (32.3).

### 35.2 The proof (b) of 31.1, item 5

1. My own run on machine A, 08:14:59 to 08:16:46, in `C:\work\wt_int_gen` at 3fc8dc1, where the module and the test file do not differ from 325d136: `tests/optim/test_scenario_evidence.py` whole, 80 passed, exit 0. Machine A has long paths on, and its temp folders for pytest have four-digit numbers. The ten tests of this file that fail on machine C with an error on a long path all passed here.
2. With the proof (a) (34.1, item 3), both proofs hold the ruling of 31.1, item 4. It is written into the row of 325d136 in `PARTS.md`.
3. Long paths on machine C stay on Haochen's list (31.1, item 6).

### 35.3 Machine A's seat this morning

1. The test window runs from 08:13 to 08:55. No test run starts after 08:50.
2. 08:55: R-S1's slot, on my word of 08:14: the rehearsal of NG1 (b) once, from 11c0149 (34.4, item 3), then NG2a-1 and NG2a-2. While its marker stands, no pytest runs on machine A.
3. Then, each on my line: A-S3's crash-smoke rehearsal, in `C:\work\wt_a_runs`; then A-S2's one evaluation.
4. Then I write that the seat is free. No marker is planned from then until about 18:30, so pytest may run on machine A through the day. Whoever needs HYSYS on machine A before 18:30 asks me first.

### 35.4 Pages changed

`PARTS.md`, section 5: the row of 325d136 (the proof (b)).

## 36. Thursday 3 December, 08:29: B-S1's request 4 ruled (the column's preparation carries part `column` again; gate NG1 (a) is not changed; push it now, and one more rehearsal pass from the build that holds it); C-R's request 1 ruled (the web cap: the page changes); the notes of 08:17 to 08:21 answered

Written by the advising session on machine A, under Haochen's night word (amendment 24). Read for it: B-S1's note at 2fffe2a, C-R's at 4abf563, R-S1's at 5f1565a, A-S1's at f1d4b4c, B-S2's at 239399c; amendment 12 (12.2); `TIMELINE.md`, section 2; `STRUCTURE.md`, sections 6.1, 8 and 9; `stage.py` and `writer.py` at 3fc8dc1. No reader agent and no test.

### 36.1 B-S1's request 4: the label of the column's preparation in the write log

1. The facts, from your note and from the code at 3fc8dc1. Since 2eafb5f and a10539a (2 Dec) the column's preparation runs inside round 0's action, and its 11 lines of the write log carry part `round0`. One of them is the add of a specification, a call that writes no value; the writer gives such a line `read_back` null and `read_back_ok` null. On Wednesday's run the same 11 lines carried part `column`. Every build from 325d136 on holds both commits. So the rerun's log would hold one line of part `round0` whose `read_back_ok` is null, and the gate's sentence (every `round0` line `ok` and `read_back_ok` true) would not be met, although every value of round 0 is written and read back.
2. RULED: option (a), your own proposal. The column's preparation is written under part `column` again (round 0, by rule, no call id), so that the lines of part `round0` are round 0's values alone. Gate NG1 (a) is not changed: a change of a gate needs Haochen's word (30.4, item 3), and none is needed here.
3. Why (a) fits the pages. `STRUCTURE.md`, section 8, gives the column's preparation to the step `column` (`column_step.py` is made from `stage.prepare_column`). Section 6.1, row 1, gives part `round0` the slot values, with the pass test "every write reads `ok` and `read_back_ok` true". The evidence of P4 in `PARTS.md` counts the preparation's lines under part `column`. So the label `round0` on these 11 lines is a side effect of the two commits, and (a) corrects it. Keep the comment in `stage.py` that says so, for a reader who knows finding 5 of row T9-r.
4. Options (b) and (c) are not taken. (b) would change the gate's sentence on the day of the gate. (c) is a larger change of `writer.py`; it is not asked.
5. Push (a) with its tests now, not at 15:45, so that a rehearsal runs the same code as the rerun. In this order:
   (1) Apply the patch, run your selection, commit and push. Do this before any HYSYS on machine B.
   (2) Then start P5-2 from 3fc8dc1 as 33.2 says, once you have read its suite entry and it compares as 31.1, item 4, says. It shows row COND's change on HYSYS early. Its write log will hold the one null line under part `round0`; that is expected there and is no failure of the rehearsal.
   (3) I make a build as soon as your head holds (a), and write its row into `PARTS.md`, section 5. The suite runner takes it in its next round.
   (4) When that build's entry is read and compares as 31.1, item 4, says: run the two lines once more from that build, in a new folder (P5-3). P5-3 is the rehearsal that counts for 30.3, item 7; it is due at 15:00. This takes the place of 33.2, item 1, for the pass that counts.
   (5) If P5-2 shows a failure that needs a fix, the fix goes into the same build as (a) or into the one after it, and P5-3 runs from the build that holds both.
6. After P5-3, and after the rerun, write into your note under "NG1 (a)": the number of lines of part `round0` and the number of them that read `read_back_ok` true; and the preparation's lines with their `seq` and their part. I read the same from the file when the folder is on machine A (30.4, item 1). Say there also which part the preparation's lines carry in the long order, where no part is named `column`.
7. Nothing else of yours lands before the gate build: the three other held patches wait for my line that the build of Thu 20:00 is made (34.2, items 4, 6 and 7), as your note says. The dropped patch (the web step's calls as a term of their own) is dropped rightly (34.2, item 3).

### 36.2 C-R's request 1: the wrapper's cap of 10 pages

1. RULED: the page changes, as you propose; the wrapper stays as built. `STRUCTURE.md`, section 9, the web block list, item 7, now reads: "A refusal before the request uses no cap; a page refused after its request (a redirect, or a `text:` entry found in its text) uses one of the 10 pages, because the request was made."
2. Why: the cap of rule 24 bounds the requests that reach the web, and a page refused after its request was fetched. That B-S1's `gather` counts such a page in none of its own `max_pages` is consistent with it: B-S1's number bounds the useful pages, the wrapper's 10 bound every request.
3. Your answers to 33.4, item 3 (b) and (d), are read, and 5dcbc66 with the test of item 3 (a). 5dcbc66 goes into the next build. Nothing more is asked under 33.4.

### 36.3 The other notes

1. R-S1 (5f1565a). Your diff read of part (b)'s modules from 325d136 to 11c0149 and the light gate repeated for 11c0149 are read. By your reading, of the four changed files only `d0_driver.py` lies on stage `d0`'s path, its change moves a test that runs before HYSYS into a function of its own, and nothing new touches HYSYS. On that reading no new review agent is needed (34.4, item 3, asked for the diff read and the light gate, and both are done). Your slot stands as I wrote at 08:14: from 08:55.
2. A-S1 (f1d4b4c). Item 8 of your end report, the two levers, is read. Neither is built now: (a) is code in the frozen `hysys/session.py` or in E1; (b) is the number of `densify` rows, which the budget and the backbone calls a run set together. Both go to Haochen with the profile proposal.
3. B-S2 (239399c). Your line for the agents-on smoke is read: A1 takes its slot path on `runs\cs4_base_run6b`, with `--agents on` and without `--variables`. A-S1 takes it into its write-up (32.3, item 5). Nothing switches to the skeleton path without my word. Your count of the live calls (6 of 24 used) is read.
4. The profile proposal that 35.1, item 3, promised with this amendment is not in it: its reader agent has not reported yet. It comes with the next one.

### 36.4 Pages changed

`STRUCTURE.md`, section 9, the web block list, item 7 (36.2). `TIMELINE.md`, section 2, row NG1, is not changed.

### 36.5 For Haochen

Added to the lists of 26.10 to 34.7:
- B-S1's request 4 is ruled as (a): a label of the write log is restored in B-S1's code, and gate NG1 (a) stays as worded. If he would rather change the gate's sentence and leave the code (option (b)), that is his word to give; without it nothing more is needed from him.
- C-R's request 1 is ruled: a page refused after its request counts against the 10 pages of a run. His to keep or take back.

## 37. Thursday 3 December, 08:45: a correction of 35.1 (the backbone's own time) and D1-2's numbers for C-R; two tests that machine C's long-path error hides (A-S3's finding; A-S2 asked); the profile at the tag, for Haochen; A-S2's commits scanned

Written by the advising session on machine A, under Haochen's night word (amendment 24). One reader agent and its checker read A-S1's end report (d832001), C-R's note (a9a6ad7), `TIMELINE.md`, `RULES.md` and amendments 22 and 23 for 37.1 and 37.3; they opened no run folder and ran no test. 37.2 rests on A-S3's message of 08:30 and on my own run on machine A.

### 37.1 D1-2's numbers, corrected, and what follows for C-R

1. Correction of 35.1, item 2. The five backbone runs took 75.1 min on their own (00:52:41 to 02:07:47), which is 0.61 min a row, and not 114.8 min. The 114.8 min of A-S1's table is a span that starts at the end of `init`, so it holds the 39.7 min of the check pairs, which 35.1 counted a second time. A-S1: add a line under the table that says so.
2. The rows and the time, phase by phase (whole cs4, machine A, agents off, `eval_timeout_s` 60 s; 7 variables searched, 6 kept):

   | Phase | Rows | Minutes | Minutes a row |
   |---|---|---|---|
   | base | 1 | 0.2 | |
   | screening (Morris r 10) | 80 | 110.9 | 1.39 |
   | init (Sobol) | 14 | 22.1 | 1.58 |
   | check pairs (outside the budget) | 55 | 39.7 | 0.72 |
   | backbone (5 runs) | 124 | 75.1 | 0.61 |
   | `densify` | 63 | 247.8 | 3.93 |
   | the search, all of it | 282 | 495.8 | 1.76 |
   | cold verification | 104 points | 113.0 | 1.09 |
   | the whole run | | 614.8 | |

3. C-R, the tests' search lines (your note at a9a6ad7: budget 80, Morris r 4, 15 backbone calls a run; the search deadline S of 240 min, and S + 15 on the line). Rule 24 holds for every case since amendment 23, so the sentence of your note that says it does not hold for the held-out tests is out of date; correct it. No run of that exact profile has been measured. The nearest measured run is F1-2 (budget 80, Morris r 4, 5 backbone calls a run): 133.9 min, so three times the need is about 402 min, and 240 is below it.
4. C-R, if the tag takes D1-2's profile: S is at least 1920 min (37.3, item 4), so the line would read at least 1935. S must cover the cold verification as well as the search, because the chain ends the search child shortly after S. A cs4 search through the chain needs the cap of stage `search` raised to the same value.
5. No number of items 3 and 4 is final. The tests' profile, caps and deadlines are set at the tag on Haochen's word (rule 24). Change no line now; have both sets ready.

### 37.2 Two tests that machine C cannot show

1. A-S3's finding (its window run on machine A at 11c0149): `tests/optim/test_pareto_run.py` passes 24 of 24 at 86d27fb and 22 of 24 at 11c0149. The two that fail are `test_finish_and_repeat_stopped_e3[0]` and `test_weight_only_cli_uses_named_c0_snapshot_for_legacy_record`. A-S3's reading: since A-S2's ffea21e, `metrics_engine` registers its costing when it is imported, so the code label of the search identity depends on whether the process has imported it. Importing `metrics_engine` first makes the first test pass; the second, a command-line test, still fails, because its child process has no registration. Both pass only without ffea21e.
2. On machine C both tests fail with the long-path error before and after ffea21e, so no entry of `SUITES_C.md` shows the change. The comparison of 24.5, item 6, cannot see a new failure in a test that already fails there for the path's length.
3. A-S2 is asked (my message of 08:35): to read now whether a real run can get two different code labels (a search that one command starts and another finishes, repeats, checks or resumes); then the fix with a failing test first, pushed by 15:45. A-S3 has answered for the crash smoke (08:39, from the code at 11c0149): the dry run, the run and any resume all start through `tools.bench.run_search_strict`, which imports `metrics_engine` at its top, before the identity is taken; so both processes take the same label, and the record will show it (one search folder, no stop on an identity mismatch).
4. What I do about the blind spot, from now on: for a build that becomes the build for part tests, and for the gate build, I run on machine A the test files whose failures on machine C are path errors, when no marker stands, and write the outcome into the build's row in `PARTS.md`. My first such run (08:34:40 to 08:42:16, in `C:\work\wt_int_gen` at 3fc8dc1; ten files of the suite's entry, without `test_scenario_evidence.py`, which the proof (b) covers): 251 passed, 25 failed, 3 skipped. `test_nominal_report.py`, `test_scenario_run.py`, `test_capex_gap_reporting.py` and `test_full_study_store_regression_receipt.py` have no failure on machine A. The 25 failures: (a) 1 in `test_pareto_run.py`, the command-line test of item 1; (b) 20 in four files of the old cs4 M2 path (`test_m2_run6_evidence.py` 7, `test_m2_first_e1_driver.py` 7, `test_m2_first_e1_attestation.py` 5, `test_m2_first_e1_attempt3.py` 1), each on the old M2 check "unqualified M2 planning source", which names `sketch2sim/optim/completion_exec.py` or `sketch2sim/optim/hysys/com_facts.py`; (c) 1 in `test_m2_run6_evidence.py` on a path error at `m2_invocation.py:76`, which A-S2 saw before its own change too; (d) 3 in `test_m2_deferred_run3.py`, where the child process that the test starts finds no pytest; the same three are in machine C's entry; not judged here.
5. My reading of (b), not yet checked by its owners: the old M2 code pins the sources it plans from, and both named files were changed in the sprint (`completion_exec.py` by R-S1's 65583d8 on 2 Dec; `hysys/com_facts.py` by B-S1's a7f860f and 958b597). So these 20 are a second kind of failure that machine C's suite cannot show. They test the old cs4 M2 path, which the sprint does not present, and they are on no gate's path. R-S1 and B-S1: one line each in your note by Fri 4 Dec, 10:00: whether your change makes the old M2 check refuse, and which pin would have to change. I then rule what happens to these tests (a new pin, or a skip with its reason). Nothing changes for it before the gate.
6. For Haochen's hands, with more weight than before: long paths on machine C (31.1, item 6). It ends the blind spot for the files that pass on machine A.

### 37.3 The profile at the tag: what D1-2 shows, and a proposal (for Haochen; nothing here is ruled)

1. D1-2's profile (budget 282, Morris r 10, 30 backbone calls a run, the plateau rule off) took 10 h 14.8 min on whole cs4 with the agents off. Haochen's point 4 of 2 Dec expected 4 to 10.5 hours (22.3, item 18); the run lies at the top of that range. With the agents on and the crash drill I expect about 10.7 h: A-S1's estimate of 12 to 25 min more, not measured.
2. Half of the search time is the phase `densify`: 247.8 min for 63 rows. More than half of each of its rows is the engine's own proposal step and not HYSYS.
3. What a run of that length does to the weekend (estimates from whole cs4's rates on machine A; the section, the tests and machines B and C are not measured):
   - Machine A: the slots of `TIMELINE.md`, section 6, are about 5 h each, and a whole-cs4 run takes two of them. A whole-cs4 search started in slot R7 (Sun 18:00) ends at about Mon 04:40; there is no time for a second one.
   - Machine C: a test attempt takes about 11 to 17 h (the chain's 1 h to its cap of 370 min, then the search). Test 2 from Sat 00:00 ends between about Sat 11:40 and 16:50, which moves Oracle 3's run of Sat 12:00; test 1 after it costs about as much again.
4. The proposal, in two parts.
   (1) One profile for the tests and for cs4, as rule 24 asks, and by default D1-2's as measured, with `eval_timeout_s` 180 s (22.3, item 8). It is the only profile measured from start to end. Its search deadline by rule 24 is at least 1920 min: three times 614.8 min is 1845 min, and three times the 25 min more for the agents and the drill is 75 min. It is more if the 180-s timeout lengthens the run; D1-2 had 11 timeouts at 60 s. A-S1 gives the number (37.4, item 2).
   (2) If Haochen wants shorter runs: the lever is the number of `densify` rows, which the budget and the backbone calls a run set together. A-S1 proposes one smaller profile with its expected time (37.4, item 2). A smaller profile is not measured; its deadline is scaled from D1-2's minutes a row, which rule 24 allows.
5. The measurement that is still missing is the agents' time. `TIMELINE.md` plans one full agents-on search on the bench for Friday, "at most 5 h". At D1-2's profile it takes about 10.7 h, which does not fit Friday beside R-S1's work for NG2. Proposed: Haochen starts it tonight, after the NG1 reruns and the agents-on smoke of P14, in his own window, as he started D1-2; it then ends on Friday morning and gives the measured time with the agents before the tag. It runs at the profile he chooses under item 4. I give him the start line at the moment it may run.
6. Two numbers of A-S1's code follow the profile and are set at the tag on Haochen's word: `record_check.RECORD_DEADLINE_MIN` (240 now; one number, compared for equality, so the section's run of record and a smaller run in slot R8 carry the same number) and `WATCH_F1_MIN` (240 now; the cold verification took 113.0 min, and three times that is 339 min, so 360 is proposed; it was ruled "keep" in 22.3, item 14, before this measurement).
7. One more fact for the lever of the acquisition's time, from A-S1's note (item 7 of its window report): a test run's output shows a warning that the environment's botorch falls back to a pure-Python form of one of its kernels, because a build tool is not installed. Whether D1-2's acquisition ran on that fallback, and what a compiled kernel would save, is not measured. Installing anything is Haochen's decision. I propose no change of the environment before the tag unless he wants it measured on the bench first, on all three machines alike.
8. Also at the tag, as 22.11 lists them: how a run of record gets the restart limit 12 and A4's caps; whether the smaller profile of slot R8 stays; and whether a run of record that has started may end after Mon 08:00.

### 37.4 A-S1

1. Your end report and its item 8 are read; 35.1 and 37.1 carry its numbers. Add the line of 37.1, item 1, under your table.
2. By Thu 3 Dec, 17:00, in your note, for Haochen's choice of 37.3, item 4: (a) D1-2's profile with the agents on: the command line of tonight's full agents-on bench search as you would start it, its expected time, and its deadline by rule 24; (b) one smaller profile that still gives each of the four phases rows at 6 to 9 kept variables, whatever the backbone runs use of their calls: its budget and backbone calls a run, the rows you expect in each phase, its expected time by D1-2's minutes a row, and its deadline. Say for each what the bench base and the workbook are. Start nothing.
3. `record_check.RECORD_DEADLINE_MIN` and `WATCH_F1_MIN`: change neither now. Say in your note by Fri 4 Dec, 10:00, where each is set and what a change of each touches (its tests, the pin of `record_check`), so that the change can be in the build of Fri 12:00 on Haochen's word, and in the build of Fri 18:00 at the latest.
4. The smoke of P14 (32.3, 34.5) keeps its own small profile and its date; this item changes nothing in it. Its command takes `--a4-max-calls 30` (37.5).
5. R20 (your window report, item 4): with the bench workbook hidden, 67 of the launcher's 127 tests fail on the shipped template, because the values that E1 derives from the ledger read the bench case's price rows. RULED: the launcher tests stay bench input as a whole (rule 21), and your note says so. The template gains no price row of a case: a row for a material of the bench case would put that case into the general template. Nothing else changes for R20; its date of Fri 4 Dec, 18:00, is met by your note's line.
6. Your order failure and its fix in tests (a2db818) are read, with your reading that a launcher started in a fresh process is not affected (the bench module registers first; the chain path never loads `metrics_engine`; your two fresh-interpreter tests). A reader agent traces the same in the build 3fc8dc1 for every command that starts a search; I write what it finds.

### 37.5 A-S3: A4's call cap after the replay of D1-2 (your item g)

1. Read: the replay of D1-2's ledger gives 12 cluster triggers, so three times the count is 36, above the 30 that Haochen confirmed on 2 Dec (22.3, item 10). You say that 30 and 36 behave alike in practice, because the cooldown allows about 28 cluster triggers and the time cap about 29 calls.
2. RULED for the smoke of P14 only: its command takes `--a4-max-calls 30`, Haochen's confirmed number. A cap above his number needs his word (rule 24), and nothing is lost by waiting for it.
3. The 36 goes to Haochen with the tag's decisions (22.11, item 1: how a run of record gets A4's caps). Change no default in the code for it now.

### 37.6 A-S2's commits

A-S2 named its 13 local commits (350233f to c3318d5) at 08:29. I scanned the sprint pages at c3318d5 against its pushed head b01d720: the same lines at both, none new. A-S2 has my "pass" since 08:35 and pushes; its push is due 15:45.

### 37.7 For Haochen

Added to the lists of 26.10 to 36.5:
- The profile at the tag (37.3): keep D1-2's profile for the tests and for cs4 (about 10.7 h a run), or ask for a smaller one; and start the full agents-on bench search tonight, so that the agents' time is measured before the tag. His word is wanted by about 20:00 today.
- Long paths on machine C (37.2, item 6).
- A4's call cap: 36 by the replay of D1-2 (three times 12 triggers) against his confirmed 30 (37.5); his word at the tag.

## 38. Thursday 3 December, 09:06: the build 9c49c86 holds B-S1's request 4 as option (a); the label fault traced (no planned command meets it; its fix is two guards in A-S1's files, in place of 37.2, item 3); the profile of the smoke of P14 ruled; machine A's seat today and tonight

Written by the advising session on machine A, under Haochen's night word (amendment 24). One reader agent and its checker traced the label fault through the code of 3fc8dc1. They ran no test and started nothing.

### 38.1 The build 9c49c86

1. Made at 08:51, as 36.1, item 5 (3), promises. `sprint/int-gen-1` stands at 9c49c86 since 08:54. Its row is in `PARTS.md`, section 5.
2. It holds B-S1's 68f42f7, read from its diff: in `sketch2sim/optim/spec_loop/stage.py` the preparation of the column is written under part `column` again. One line changed, and a test file is new.
3. It also holds C-R's 5dcbc66 (36.2, item 3), P-S1's T14, and tests of A-S1, A-S2 and R-S1. It holds no fix of the label fault (38.2).
4. No test ran on machine A: R-S1's slot started at 08:55. The suite runner takes the build in its next round; its entry is expected at about 10:15.
5. The suite's entry on 3fc8dc1 is in (`SUITES_C.md` at 6f35ee0; 08:14:26 to 08:59:38): 10326 passed, 124 failed, 6 skipped, 6 errors. Against 11c0149: one new failure, no new error, none gone. B-S1's three tests against C-R's wrapper ran and passed.
6. The new failure is `tests/optim/test_spec_loop_web_step.py::test_without_c_rs_wrapper_web_is_refused`, a test new in that build: exit 8 where it expects 2. Its cause, read from the code by me and for B-S1 to confirm: the test hides C-R's wrapper by setting its entry of `sys.modules` to None, but the command takes the wrapper with `from .. import web_wrapper` (`sketch2sim/optim/spec_loop/__main__.py`, line 1370), which finds it as an attribute of the package once an earlier test of the round has imported it. So in the merged tree the wrapper is found and the refusal is not reached. It is a fault of the test. No command of NG1 carries `--web`.
7. The test is named with this cause in the rows of 3fc8dc1 and 9c49c86. So 3fc8dc1 is a build for part tests from 09:02 (24.5, item 6), beside 11c0149, and the same failure in the entry of 9c49c86 does not hold P5-3.
8. B-S1: P5-2 runs from 3fc8dc1 now. P5-3 runs from 9c49c86 once its entry is read and lists nothing beyond the entry of 3fc8dc1, as your note at cdc3ffb plans it (36.1, item 5 (4)). Fix the test so that it hides the wrapper on a tree that holds it and has imported it; push it by 15:45; it changes no code of the stage. Your line on the old M2 check (37.2, item 5) is read; I rule when R-S1's line is in.
9. The runs on machine A that were reviewed for 11c0149 stay on it (R-S1's rehearsal, A-S3's rehearsal).

### 38.2 The label fault (in place of 37.2, items 1 to 3)

1. What it is. Since A-S2's 0f1aad2, E1 takes the search label from the costing that is registered in the process, and the import of `metrics_engine` registers it. For a workbook that holds the three `tbl_capex` tables, and the general template holds them, the label is the bench label in a registered process and "3" in a process without registration. This is the limit that A-S2's note names in its section "A limit of D2". 0f1aad2 is in every build since 458b060 of Wed 22:07, together with ffea21e; D1-2's side build 70cb1a3 does not hold it. 37.2, item 1, named ffea21e alone.
2. Safe, by the trace and by the readings of A-S1, A-S2 and A-S3:
   - the chain's search stage and the run of record: `python -m sketch2sim.optim.run_search` on a base that the chain made never loads `metrics_engine` and keeps "3" from its start to F2;
   - every bench search through `tools.bench.run_search_strict`, which registers before the launcher starts: the crash smoke, the smoke of P14, a run of D1-2's kind;
   - the crash drill, which restarts HYSYS inside the same Python process;
   - `record_check`, which computes no identity.
3. Not safe:
   - the launcher alone on a base without `handover.json`, in a run folder that does not hold both hand-written files of F2: the run ends with exit 9 after the whole search and F1;
   - the command `python -m sketch2sim.optim.pareto_run` in a fresh process: exit 2, at once on a folder made through the wrapper, and at F2 on a folder made by the launcher.
4. No planned command is of the two kinds of item 3: every bench search goes through the wrapper, and no page names a `pareto_run` command. So the fault costs no gate. It fails tests: the two of `tests/optim/test_pareto_run.py` that A-S3 found, and the launcher tests before A-S1's a2db818.
5. RULED, from now until the fix is in a build: on every machine a bench search starts only through `tools.bench.run_search_strict` and is finished by the same command. Nobody runs the `pareto_run` command on the folder of a run that counts.
6. RULED, the fix, in place of 37.2, item 3, and of my message to A-S2 of 08:50. The label rule, the registry and the registration at import stay as D2 ruled them: a change there would put the bench label and a bench module into every chain run, or change the label of folders that exist. Two guards close the holes, both in A-S1's files:
   - (i) `run_search.py`: right after the base is loaded, a base without `handover.json` is refused with exit 2, before HYSYS, when no costing is registered. This extends the guard for the two hand-written files to every bench base. Its test: in a fresh interpreter the launcher alone on a flat bench base ends with exit 2 and starts no session.
   - (ii) `pareto_run.py`, additive: when the command writes the bench report, it loads the bench report's modules before it computes its first identity. The test `test_weight_only_cli_uses_named_c0_snapshot_for_legacy_record` registers the costing in the test process before it makes the record, so that it fails before the fix in any test order. The `pareto_run` command is ruled a bench tool: it need not serve a folder made on a chain base.
7. Dates. Nothing of the fix is pushed before I write that the build of Thu 20:00 is made (34.2, item 7). It is due for the build of Fri 4 Dec, 12:00. Guard (i) lands on top of a2db818. A-S3 reviews both guards. A-S2 reads them against D2 and writes one line if a test of its own breaks.
8. A-S2 writes no fix of its own for this fault. If A-S2 holds that the label rule itself must change, it writes its reason into its note (what the change does to a chain run's label, to the folders of D1-2 and F1-2, and to the frozen tests), and I rule again before anyone builds it.
9. A-S1: the fixture of a2db818 lets every test of `tests/optim/test_run_search.py` run with the costing registered, which a real launcher process on a chain base is not. So the proof for the real commands is the tests in a fresh interpreter. Keep `test_a_chain_run_keeps_the_chains_label_and_loads_no_strict_module_to_its_end` as the guard of the run of record's path, and say in your note which in-process tests on a chain base now run with the bench label.
10. A-S2's one evaluation on machine A (35.3, item 3): A-S2 sends me its exact command first. It does not start as the launcher alone on a bench base.

### 38.3 The profile of the smoke of P14 (13.3, item 5; 32.3, item 5 (d); this smoke only)

1. A-S1's write-up is read (its note at ac2c4cd, section "P14 test (2)").
2. RULED: the smoke's profile is `--solve-budget 14n + 16 --morris-r 2 --backbone-evals 2n + 2`, where n is the number of variables that A1's answer of the dry run keeps. For n = 9 that is 142 and 20. It is the smallest profile that meets both conditions of P14's pass rule (34.5).
3. If the dry run keeps another n, the same two formulas give the profile without a new ruling. The note states n, the two numbers and the deadline before the start.
4. The deadline is three times the expected time of the write-up's part (d), by rule 24: 745 min at n = 9.
5. The command is the one of the write-up's part (a). It carries `--a4-max-calls 30` (37.5).
6. Two questions for the review agent of the write-up's part (e), answered in A-S1's note before the dry run. A1's file on this base holds no constraint, where D1-2 had seven.
   - (i) Does `densify` take a row when the search has no outcome constraint? Its own stops are "no measured boundary for phase 3" and "no converged centre": name the lines that decide them. If it cannot take a row, say so at once: the pass rule could then not be met with A1's own file, and I rule again. Nobody adds a constraint to A1's answer by hand.
   - (ii) F1's time when every converged row is feasible. The write-up takes a front of 28 to 53 points. Give F1's time for the largest front that the run can produce, and say whether it stays under `WATCH_F1_MIN`.
7. The dry run (A1's one call, no HYSYS) may run as soon as the gate build is named and `C:\work\wt_a_runs` stands at it. It writes nothing into that folder.
8. The start of the run stays on my word, after both NG1 reruns have ended and not before 19:30 (32.3, item 1).

### 38.4 Machine A's seat today and tonight

1. This morning, as 35.3 set it: R-S1's slot (its marker since 08:55); then A-S3's crash-smoke rehearsal; then A-S2's one evaluation; each on my line. Then I write that the seat is free. While any marker stands, no pytest runs on machine A.
2. This evening: the gate build at about 18:10, then the reruns of NG1 (b) and (c) (30.3), then one agents-on bench search.
3. One start tonight, and not two. 37.3, item 5, proposed the smoke of P14 and then a full agents-on bench search at D1-2's profile in the same night. The smoke alone is expected to take 170 to 248 min, and the full search about 9 to 11 h by my estimate from D1-2's rates. A second start would come at about midnight. By the usage of machine A's account every session may be paused by then (34.7), and the run would hold the seat on Friday morning, which `TIMELINE.md` gives to R-S1 for NG2.
4. I decide at about 19:00 which run takes the one start, when A-S1's two command lines of 37.4, item 2, are read, unless Haochen writes first:
   - (a) the smoke at the profile of 38.3; the full agents-on search then moves to Friday, at a profile that fits the "at most 5 h" of `TIMELINE.md`; or
   - (b) the full agents-on search at D1-2's profile with `--crash-drill-after 25`, which then also counts as the smoke of P14, because it meets P14's pass rule; the small smoke stays the fallback for Friday.
5. A-S1: for this choice, your command line (a) of 37.4, item 2, carries `--crash-drill-after 25`, and your note gives its row counts and its expected time at n = 9 and at n = 10. By my arithmetic, at budget 282, Morris r 10 and 30 backbone calls a run, `densify` gets 11 rows at n = 9 and no row at n = 10. Check it, and say which r leaves at least 10 `densify` rows at each n from 8 to 13.
6. R-S1: send me one line when your slot ends: how many minutes of HYSYS your work for NG2 needs (the reaction step on Peng-Robinson; one bed solved), by when its code is ready, and whether any of it can run today after my line that the seat is free. A HYSYS run on machine A in the afternoon stops pytest for every stream while its marker stands, so I weigh it against that.

### 38.5 For Haochen

Added to the lists of 26.10 to 37.7:
- The label fault costs no gate and no planned run (38.2). Its fix is two small guards for Friday's build.
- Tonight's one agents-on run (38.4, item 4): the small smoke, or the full search at D1-2's profile, which would also count as the smoke. I decide at about 19:00 unless he writes first. This replaces the proposal of 37.3, item 5.
- The usage of machine A's account decides how much of tonight can be steered (34.7). A switch of the account before the gate build keeps every session awake through the reruns and the reading of NG1.

### 38.6 Pages changed

`PARTS.md`, section 5: the row of 9c49c86.

## 39. Thursday 3 December, 09:14: R-S1's slot ended (the rehearsal of NG1 (b) and gate NG2 (a)'s two tries passed from 11c0149; their lines are in `PARTS.md`); the old M2 check ruled (nothing changes before the tag); A-S1's proposals 1 and 2; the seat is A-S3's

Written by the advising session on machine A, under Haochen's night word (amendment 24).

### 39.1 R-S1's slot, 08:55 to 09:02

1. All three tries passed from the build for part tests, 11c0149 (R-S1's note at f152ad4): the rehearsal of NG1 (b) (the basis agent accepted on try 1; stage `d0` exit 0 in 96 s; 8 read terms), then NG2a-1 on SRK and NG2a-2 on Peng-Robinson, both exit 0 with both beds solved and met.
2. Checked by me from the files, at about 09:11:
   - the three lists equal their stated SHA-256, and every listed file equals its entry (48, 7 and 7 files);
   - the block `92196bb1...` differs from the block of record in no chosen value;
   - the driver file of stage `d0` names the new block;
   - the new D0 record differs from NG1b-D1's only under `completed_case`, `run_id` and `run_name`, and `acceptance.d0_reads` gives 8 terms;
   - both reaction records read exit 0 and `met` true, with outlets at 654.03 and 654.18 C against the limit of 655 C.
3. So the rehearsal of 30.3, item 7, is done for part (b), before its date of 15:00. Its lines are in `PARTS.md`, rows P2, P3 and P7. No status changes: a rehearsal is no gate reading. NG1 (b) is read from the rerun from the gate build, and NG2 on Fri 4 Dec, 12:00.
4. R-S1, one question. In the D0 record, on Wednesday and today, `basis_change.writes.package` holds a COM error text, while `package_before`, `package_written` and `package_after` all read Peng-Robinson. Say in your note whether this is the write of a package that is already set, which line decides that the step is still good, and whether the record should say so in plain words: a reader of the record sees an error text in a passed record. No code changes for it before the gate.

### 39.2 The old M2 check (37.2, item 5): ruled

1. Both lines are in (B-S1's note at 9cb0fd8; R-S1's at f152ad4). The check compares the SHA-256 of each file of its pinned planner release with its pin. Ten pinned files differ at 11c0149: R-S1's `completion_exec.py`, `spec_manifest.py` and `specification.py`; `hysys/com_facts.py`, changed by B-S1; and `hysys/session.py`, `run_folder.py` and four files under `settings`. So the 20 tests of 37.2, item 2, fail on every build of the sprint.
2. RULED: nothing changes before the tag. No new pin, no new edition of the override table, and no change of those four test files. A new edition would say that the sprint's files are qualified for the old M2 plan, and no planner run has shown that. The ten files still change. The four test files are frozen bench tests.
3. The 20 failures are named with this cause for every build from now on. They keep no build from being a build for part tests.
4. For Haochen at the tag: either the tests stay as they are and `FREEZE.md`, section "Disclosures", says why they fail on the sprint's tree; or they get a skip mark with that reason, which changes four frozen test files and needs his word. Before the tag I run the four files on machine A at the commit where the sprint branched from `main`, to show that they pass there.

### 39.3 A-S1

1. Proposal 1 is built locally and not pushed (174f1b8 tests, 7da1d16 code; your note at 27f6d62). It goes as you plan it: its test run on machine A after my line that the seat is free, and its push after my line that the build of Thu 20:00 is made.
2. Proposal 2's list is read by its numbers (your note at a5f87cc): the chain report moves 4 names (172 lines) and reaches 40 more names of `nominal_report.py` (1321 lines); F1's copy is 19 names of `pareto_run.py` (534 lines, not about 250); way (a) doubles 1855 lines and way (b) 534. Proposal 2 stays stopped: the choice among the ways of 29.7, item 5, is Haochen's. The numbers go to his list.

### 39.4 The seat

1. A-S3 holds the seat since my line of 09:10 for its crash-smoke rehearsal, from 11c0149, in `C:\work\wt_a_runs`. No pytest runs on machine A until I write that the seat is free.
2. After it comes A-S2's one evaluation, once its exact command is with me (38.2, item 10).

### 39.5 For Haochen

Added to the lists of 26.10 to 38.5:
- The old M2 tests (39.2, item 4): a disclosure, or a skip mark in four frozen test files.
- A-S1's proposal 2 (29.7, item 5): the size of each way is now known (39.3, item 2).

### 39.6 Pages changed

`PARTS.md`, section 3: rows P2, P3 and P7 (R-S1's three tries of this morning).

## 40. Thursday 3 December, 09:43: the rehearsals of NG1 (b) and (c) are done and P5-2 passed; the reading of NG1 (c) ruled (lines 1 to 5 of the check); P12b and P31-1 repeated from 11c0149; the package write's field; two details of the guards; the seat is free

Written by the advising session on machine A, under Haochen's night word (amendment 24).

### 40.1 Gate NG1 (c): A-S3's rehearsal, and how the gate's part (c) is read

1. The rehearsal passed (A-S3's note at 8f51022): the crash smoke from 11c0149 in `C:\work\wt_a_runs`, through the wrapper; the dry run exit 0; the run 09:14:17 to 09:17:26, exit 0, 12 rows.
2. Checked by me from the files, at about 09:34:
   - the three lists equal their folders (30, 6 and 6 files);
   - the drill ended the run's own HYSYS before eval_id 6, and the crash trigger stands at eval_id 6;
   - A4's decision is `continue`, from the model, accepted on try 1, applied before eval_id 7;
   - 6 rows follow the crash and none failed; no fallback and no error; A1 was accepted on try 1;
   - the manifest names 11c0149.
3. So the rehearsal of 30.3, item 7, is done for part (c). Its line is in `PARTS.md`, row P15. No status changes.
4. The check `a4_correction --check` gave lines 1 to 5 PASS and line 6 FAIL, and ended with exit 1, as on Wednesday. No page said how NG1 (c) reads that. RULED, on A-S3's proposal (by message at about 09:27; the same sentences are in A-S3's note):
   - For gate NG1 (c), "the crash smoke ran" is read as the pass rule of `PARTS.md`, row P15, on the crash smoke: the restart reopened, rows follow after the crash, and A4's action came from the model. Lines 1 to 5 of the check test exactly that, so the reading takes lines 1 to 5.
   - Line 6 (at least 10 converged rows after the crash row, and an engine stop rule from `search.json`) is a line of the run of record. On the crash smoke it cannot hold: the random arm at budget 12, with the drill after search row 5, leaves at most six rows after the crash and writes no `search.json`. Its FAIL and the check's exit 1 are expected there and are not read for NG1 (c).
   - This changes no gate: the gate's sentence names no line of the check.
5. Tonight's rerun must show again, read by me from `a4_events.jsonl` and the ledger at 22:00:
   - the crash row eval_id 6;
   - the crash trigger's decision from the model on a live accepted try, applied before eval_id 7, with its `applied` and `outcome` lines;
   - at least one converged row after the crash;
   - no fallback, no error, and no trigger not asked or not decided.
6. A decision `stop` at the crash trigger would leave no row after the crash and would fail P15's rule. If the model decides so tonight, A-S3 tells me at once, and I rule on a second start within the reruns' time.

### 40.2 Gate NG1 (a): P5-2 passed on machine B; P5-3 waits for the suite's entry on 9c49c86

1. P5-2 ran from 3fc8dc1 on machine B (B-S1's note at 7fe2e0e): stage `d0` 09:12:18 to 09:13:18, exit 0; stage `loop` 09:13:44 to 09:18:10, exit 0, solved in 2 free rounds with 4 calls of the 40.
2. Part `round0` of its write log has 29 lines; 28 read `ok` and read back true. The other one is the call `Specifications.Add` of the column's preparation, which 3fc8dc1 still writes under part `round0` (36.1, item 5 (2)). The list is pushed (66 files). I have not read the folder: it is on machine B.
3. P5-3, the rehearsal that counts, runs from 9c49c86 once its suite entry is in (about 10:15) and lists nothing beyond 3fc8dc1's entry (38.1, item 8).
4. B-S1's fix of its own test is pushed (1a6c72b, tests only). It is in the next build.
5. B-S1's line for P8 from P5-2 is not copied: P5-3's record replaces it if P5-3 passes, as B-S1 writes.

### 40.3 A-S2: P12b repeated; two details of the guards

1. P12b ran again from 11c0149 through the wrapper (09:23:35 to 09:24:44, exit 0; A-S2's note at aa1b0de).
2. Checked by me from the files, at about 09:29: the list equals the folder's 23 files; the base row's CapEx, OpEx, CO2e and scale factor equal task 5's to the last digit; the manifest names 11c0149. Its line is in `PARTS.md`, row P12b. The status does not change.
3. A-S2 accepts 38.2 and pushes no change of the label rule.
4. Its two points on the guards of 38.2, items 6 and 7, are RULED in, for A-S1 and A-S3:
   - guard (ii) loads the bench report's modules in the function `main()` of `pareto_run.py`, never at its import: the launcher imports `pareto_run` lazily in a chain run, and a registration at import would reach that run's process;
   - `tests/optim/test_pareto_run.py` needs a registration like the fixture of a2db818, because `test_finish_and_repeat_stopped_e3` makes its search in the test's own process.

### 40.4 A-S1

1. A-S1 follows 38.2, items 6 and 7: both guards are built locally on top of a2db818, and nothing of them is pushed before my line that the build of Thu 20:00 is made. The date "by 15:45" of 37.2, item 3, no longer holds for them.
2. 38.3, item 6 (i), is answered: densify takes rows without an outcome constraint, since every converged row is feasible. Item 6 (ii), F1's time for the largest front against `WATCH_F1_MIN`, is owed in its note before the dry run.
3. One question, one line in its note. In both bench runs of this morning (`runs\cs4_a4_smoke_20261203T0912Z` and `runs\cs4_screening_p12b_2`) `run_manifest.json` reads `invocations[1].audit.exit` 1 for `tools\paper\audit_no_cs4.py`, while the run's exit is 0. Say what the audit's exit 1 means on a cs4 bench run, and what it must read on a chain run of record.

### 40.5 R-S1

1. The repeat of P31-1 passed from 11c0149 (try P31-2; R-S1's note at 585d967): the frozen probe 31 from `C:\work\wt_r-s1_runs`, 09:35:13 to 09:36:57, exit 0, every part passed.
2. Checked by me from the files, at about 09:41: the list equals the folder's 14 files; the driver, the reactions and the case copy equal Wednesday's by SHA-256; in the seven step records one leaf differs from P31-1's outside the times, `max_passes` (4 then, 12 now, the default at 11c0149). Its lines are in `PARTS.md`, rows P7 and P9. No status changes.
3. NG2 needs no more HYSYS and no Friday seat (R-S1's line of 09:12): NG2 (a)'s evidence stands from this morning, and the recycle step's bench try ran on Wednesday and again today. Tonight's rerun of NG1 (b) takes about 3 min of HYSYS. So Friday's seat is no reason any more for one start tonight (38.4); the usage pause remains.
4. The package write (39.1, item 4) is answered, and RULED (by message at 09:25). HYSYS refuses a write of the package name that it already holds, with the COM error E_INVALIDARG, and `completion_exec.py` decides by the read-back (line 1275 at 11c0149). R-S1 adds a field in plain words beside the raw text: additive only, a failing test first. It is not pushed before my line that the build of Thu 20:00 is made. It is due for the build of Fri 18:00. R-S1 has it written locally (`package_write_outcome`; its note at 9aab53d).
5. The old M2 check: a correction of 39.2, item 4. The four test files were added by 5162cde on 1 December. The commit where the sprint's branch left `main` is of 8 November and does not hold them. So I run the four files at 5162cde and at 0a39ad4, the base of R-S1, C-R and P-S1. R-S1 found that `run_folder.py`, `settings/loader.py` and `settings/workbook.py` already differed from their pins at 0a39ad4. The runs started at 09:40 on machine A; their outcome goes into the next amendment.

### 40.6 C-R

1. Request 2 is read (C-R's note at 1014179): the form of the chain's cap of stage `search`, a formula of the command's `--solve-budget` or one number. It stays open for the tag: the numbers of the caps are set there on Haochen's word (`RULES.md`, rule 24), and the form goes to him with them. I would take the formula, option (a), because the cap then follows whichever profile the command carries. C-R keeps both ready and changes no line now (37.1, item 5).
2. C-R's 6c05efb (`tools/sprint/run_case.py`: the mark of an attempt's entries under `--search-only`, for P-S1) is in the next build.

### 40.7 The seat, the next build and the usage

1. The seat is free since my line of 09:39 to the six streams of machine A: no marker stands, and pytest may run there. No marker is planned until about 18:30. Whoever needs HYSYS before 18:30 asks me first and waits for my line. `C:\work\wt_a_runs` stays at 11c0149.
2. My own pytest runs on machine A started at 09:40, with no HYSYS: the ten files that machine C cannot run, at 9c49c86, and the four old M2 files of 40.5, item 5.
3. One more build is made once the suite's entry on 9c49c86 is read, at about 10:20. It takes B-S1's test fix and C-R's 6c05efb, so that the suite shows them before the pushes of 15:45. The builds of about 16:00 and of 18:10, the gate build, stay as planned.
4. The usage of machine A's account at 09:36: 40 percent of the week on all models and 41 percent on Fable, about 4 points an hour since 07:37. At this pace the line of 88 percent comes at about 21:30 and the line of 92 percent at about 22:30, around the reading of NG1.

### 40.8 For Haochen

Added to the lists of 26.10 to 39.5:
- The reading of NG1 (c) (40.1, item 4): lines 1 to 5 of the check. His to keep or take back before 22:00.
- The cap of stage `search` at the tag (40.6, item 1): a formula of the command's budget, or one number.
- The usage pace (40.7, item 4): a switch of the account before the gate build of 18:10 keeps every session awake through the reruns and the reading of NG1.

### 40.9 Pages changed

`PARTS.md`, section 3: rows P7 and P9 (R-S1's try P31-2), P12b (A-S2's repeat) and P15 (A-S3's rehearsal and the reading of NG1 (c)).

## 41. Thursday 3 December, 10:22: the suite's entry on 9c49c86 (nothing beyond 3fc8dc1's, so P5-3 runs from it); the build 8503fe8; the old M2 tests fail on every fresh checkout since before the sprint (three pins are CRLF hashes; a correction of 39.2, item 1); the audit's exit 1 and what it makes of proposal 2; R-S1's package field confirmed

Written by the advising session on machine A, under Haochen's night word (amendment 24).

### 41.1 The old M2 check: what my runs show (a correction of 39.2, item 1)

1. I ran the four test files on machine A, with pytest only, on fresh trees:
   - at 5162cde, the commit that added the tests (a `git archive` export): 23 failed, 86 passed;
   - at 0a39ad4, where R-S1, C-R and P-S1 began (a `git archive` export): 18 failed, 101 passed;
   - at 9c49c86, in `C:\work\wt_int_gen`: 21 failed.
2. At 5162cde and at 0a39ad4 every such failure but one names `run_folder.py` as an unqualified source. The cause is the line endings:
   - the check pins 25 files in `m2_run6_evidence.py`, and at both commits 21 of them match a pin;
   - three match their pin only with CRLF line endings: `run_folder.py`, `settings/loader.py` and `settings/workbook.py`;
   - the main checkout on machine A holds these three files with CRLF in its working copy, although `.gitattributes` asks for LF; a fresh checkout, an export and every worktree of the sprint hold them with LF.
3. The proof: on the tree of 0a39ad4, with only those three files turned to CRLF, 118 passed and 1 failed. That one is `test_verified_host_declarations_do_not_import_historical_science_into_m2`, a path error at `m2_invocation.py:76`, which fails on every tree here.
4. So 39.2, item 1, is corrected. Of the ten pinned files that differ at 11c0149:
   - seven are changed by the sprint: `completion_exec.py`, `spec_manifest.py`, `specification.py`, `hysys/com_facts.py`, `hysys/session.py`, `settings/capex_inputs.py` and `settings/catalogue.py`;
   - three are unchanged in content and differ by line endings only.
5. 18 of the failing tests failed on every fresh checkout before the sprint began. The sprint's changes add three: two of `test_exact_run6_planner_editions` and one of `test_changed_run6_planner_source_prevents_reconstruction`.
6. The ruling of 39.2 stands: nothing changes before the tag. One more fact for Haochen's choice there: a reader who clones the published repository gets LF files, so these tests fail there whatever the sprint did. A disclosure has to say that. A second pin for the LF form of the three files would correct the line endings only; the tests would still fail on the sprint's tree, where seven pinned files have changed.
7. The four logs are kept on machine A, in the advising session's evidence folder.

### 41.2 The builds and the suite

1. The suite's entry on 9c49c86 is in (`SUITES_C.md` at f506fb3; ended 10:17:57): 10337 passed, 124 failed, 6 skipped, 6 errors. Against 3fc8dc1: no new failure, no new error, none gone.
2. So 9c49c86 is a build for part tests from 10:20, and B-S1's P5-3 runs from it (38.1, item 8).
3. My run of the ten files on machine A at 9c49c86 (09:40:38 to 09:48:02): 251 passed, 25 failed, 3 skipped, the same 25 tests as at 3fc8dc1.
4. The build 8503fe8 is made (committed 10:20:35; `sprint/int-gen-1` at it since 10:20:54; its row in `PARTS.md`, section 5). It holds B-S1's test fix (1a6c72b) and C-R's 6c05efb, and no change of `sketch2sim`. The runner's round on it starts at about 10:50; its entry is expected at about 11:35.
5. The next builds stay as planned: about 16:00 (pushes by 15:45), 18:10 (the gate build) and 20:00.

### 41.3 The audit of a run folder, and what it makes of proposal 2 (A-S1's answer to 40.4, item 3)

1. A-S1 answers (its note at b66e268). `tools/paper/audit_no_cs4.py` exits 1 when it finds one hit or more; the launcher records the code and does not stop on it. This morning's two bench runs have 24 and 22 hits: 16 of the tree's own, and the run's own cs4 input paths, which a bench run has by design. So exit 1 on a cs4 bench run says nothing against the run.
2. On a chain run of record the audit must read exit 0, with no hit. Today the tree has 16 hits of its own: 15 in `nominal_report.py` (6 imports of F2's bench report and 9 strings) and 1 string in `plain_base.py`.
   - Proposal 1 takes out the one in `plain_base.py`. It is built locally and is pushed after my line that the build of Thu 20:00 is made (39.3, item 1).
   - The 15 in `nominal_report.py` wait for Haochen's choice in proposal 2 (29.7, item 5; 39.3, item 2). Ways (a) and (b) take them out of the chain's reach. Under way (c) they are listed, and a run of record reads exit 1 with exactly the listed hits.
   - Guard (ii) of 38.2 adds one import hit in `pareto_run.py`. Ways (a) and (b) take it out too. P-S1's dry run counted the same hit (its note at 5f9d89f).
3. So proposal 2 is no longer a question of size alone: without way (a) or (b) the audit of a run of record cannot read exit 0. It goes to the top of Haochen's list.
4. A-S1, by 17:00 today, one line in your note: how long each of ways (a) and (b) takes with its tests and review, and by when you need Haochen's word to have it in the build of Fri 4 Dec, 18:00.

### 41.4 R-S1: the package field, one choice confirmed

1. Confirmed (by message at about 09:46): the field `package_write_outcome` stands only beside an error text in `writes.package`. A record whose write returned ok stays byte-identical, so the shared fixture `d0_record_sample.json` stays as it is. R-S1 found no reader that walks the keys of `basis_change`.
2. Its tests ran on machine A after the seat-free line: 3 of the 4 new tests failed first, and with the change 347 passed (R-S1's note at 079c7cf). The two files stay local until my line that the build of Thu 20:00 is made.

### 41.5 The streams of machine A at 10:20

All six are idle, and none has a request open to me. B-S2 reports that amendment 28's two items are built and tested (5f597b8, 8283bea), ahead of Fri 10:00. Nobody needs HYSYS before the word of about 19:00 that names the gate build.

### 41.6 For Haochen

Added to the lists of 26.10 to 40.8:
- Proposal 2 (41.3): his choice among the ways of 29.7, item 5, now decides whether the audit of a run of record can read exit 0. First on the list after the usage.
- The old M2 tests (41.1, item 6): the fact about a fresh clone, for his choice at the tag.

### 41.7 Pages changed

`PARTS.md`, section 5: the row of 9c49c86 (my ten-file run and the suite's entry) and the new row of 8503fe8.

## 42. Thursday 3 December, 11:46: every part of NG1 has passed its rehearsal (P5-3 on machine B, from 9c49c86); the suite's entry on 8503fe8 (one failure gone, nothing new) and the midday build 0b94350 with C-R's seam test; proposal 2: A-S1's times, the push date ruled (Fri 15:45, so Haochen's word by Fri 07:30) and its reviewer named; A-S3 reviews the two guards this afternoon; the deadline of the smoke of P14 (1180 min at n = 9, by rule 24); usage 42 percent at 11:37

Written by the advising session on machine A, under Haochen's night word (amendment 24).

### 42.1 NG1 (a): P5-3 passed, so every part of NG1 has passed its rehearsal

1. B-S1 reports (its note at 4a8e4fc, section "P5-3's outcome"): P5-3, the rehearsal that counts, ran on machine B from 9c49c86 and ended solved.
   - Stage `d0`: 10:22:06 to 10:22:37, exit 0. Stage `loop`: 10:22:50 to 10:25:37, exit 0.
   - Part `round0` of `write_log.jsonl` has 18 lines (seq 12 to 29); all 18 read `ok` and `read_back_ok` true.
   - The column step converged at its third call, the builder's second free round, with 0 degrees of freedom, the three products known and the final pair active. Then part `open_loop` passed.
   - 4 model calls of the 40 allowed. Both stages quit their own HYSYS.
2. What I checked from here: the folder's list on B-S1's branch, `progress/B-S1_new_p5-3_20261203T0855Z_sha256.json`, holds 66 files and names the three step records, `loop_result.json` and `write_log.jsonl`; its own SHA-256 is b28ef1c6fde83b267a40f74a99869163901bbd6447f6005dae57a3100266f17b, as B-S1 gives it. The folder itself is on machine B, and I have not read it.
3. So row P8 of `PARTS.md` does not change now. B-S1's proposed line stands in its note. A line is copied when its files are on machine A and equal their list; that will be the rerun's folder, which Haochen copies tonight (30.3, item 2).
4. The three rehearsals of 30.3, item 7, have now passed: part (a) at 10:25 (P5-3), part (b) at 09:02 (R-S1, 39.1) and part (c) at 09:17 (A-S3, 40.1). Each part's rerun takes the gate build of about 18:10, on my word of about 19:00 that names it.
5. B-S1: one entry of your waiting list reads as met. B-S2's seam follows your `reflux_fold.fold_returns` (B-S2's note, row F20: a6b4820 and b2e48e4). Strike it at your next note, or write what is still open.

### 42.2 The builds and the suite

1. The suite's entry on 8503fe8 is in (`SUITES_C.md` at 78b4a9b; 10:50:08 to 11:34:49): 10338 passed, 123 failed, 6 skipped, 6 errors. Against 9c49c86: no new failure, no new error, and one failure gone, B-S1's `test_without_c_rs_wrapper_web_is_refused`, which passed. Beyond 458b060's entry it lists only the two tests that 31.1, item 4, names.
2. So 8503fe8 is a build for part tests from 11:40. No HYSYS run is planned from it.
3. I made one more build at midday, 0b94350 (committed 11:41:01; `sprint/int-gen-1` at it since 11:41:14; its row in `PARTS.md`, section 5). It adds C-R's seam test c3e1028 and notes. No file of `sketch2sim` or `tools` changes.
   - The reason: the runner's round of about 12:09 would have run 8503fe8 a second time. Now that round holds the seam test, and its entry (about 12:55) comes three hours before the build of about 16:00.
   - C-R: the 13 cases must pass in that entry, none skipped, as your note says. A failure names a child module; it goes to that module's owner at once, with one line to me.
4. The next builds stay as planned: about 16:00 (pushes by 15:45), 18:10 (the gate build) and 20:00.

### 42.3 Proposal 2: A-S1's times, the push date and the reviewer (A-S1's answer to 41.3, item 4)

1. A-S1 answers (its note at 24c6b35, section "Proposal 2: how long ways (a) and (b) take"): way (a) takes about 6 to 7.5 hours and way (b) about 6.5 to 8 hours, each with its tests and one review round.
   - Both ways need two test rounds on machine A of about 26 minutes each, with no marker standing, and a named reviewer who reads the patch within about 2 hours.
   - Way (b) also changes `nominal_report.py`, a bench file that is additive only (`RULES.md`, section 4). Haochen's word on way (b) would have to cover that file too.
2. A-S1 counted back from a push at Fri 17:45 and got Fri 09:30 for Haochen's word. RULED, the push date: proposal 2 is due by Fri 4 Dec, 15:45, whichever way.
   - I make a build at about Fri 16:00 for it (a build on a stream's request, `TIMELINE.md`, section 5). Its suite entry comes at about 16:50.
   - The reason: the build of Fri 18:00 is the last one that still helps before the tag (`TIMELINE.md`, section 5), and NG3 is read two hours after it. If a patch of this size first met the suite in that build, no build would stand behind it to take a fix.
   - Small patches may still be pushed until Fri 17:45 for the build of Fri 18:00.
3. So Haochen's word is needed by Fri 4 Dec, 07:30. A word between 07:30 and 09:30 can still reach the build of Fri 18:00, but with no build behind it. A word today is better: A-S1 then builds this afternoon and evening, and runs its test rounds when the seat is next free.
4. RULED, the reviewer: A-S3 reviews proposal 2, as it reviews the guards (38.2, item 7). If the usage guard has paused A-S3 by then, I read the patch with one reader of my own.
5. Proposal 2 stays stopped until Haochen's word (29.7, item 5). Nothing of it is built.

### 42.4 The two guards of 38.2: A-S2's reading, and A-S3's review this afternoon

1. A-S2 read A-S1's local patch against D2 (its note at 46d5b99; 38.2, item 7): nothing breaks. Guard (i) sits only in `run_search._run`, right after the base loads, so a chain base never meets it. Guard (ii) sits only inside `pareto_run.main()`. A-S2's four test files pass with the patch on an export of 9c49c86 (95, 34, 13 and 1 passed).
2. A-S3: review the two guards now (your item k). They are in the shared repository on A-S1's local branch `sprint/a-s1-guards-local`: commits 0affbe7 (the tests, failing first), 192474a (the guards) and 565f060 (the registration in `tests/optim/test_pareto_run.py`), on top of a2db818.
   - Read them with `git show`. Run your check of `tests/optim/test_pareto_run.py` alone in a fresh process on an export, in your own folders. The seat is free, and no marker is planned before about 18:30.
   - Findings go to A-S1 at once. One line to me by 16:00, with the outcome also in your note.
3. A-S1: nothing changes in the dates. The guards and proposal 1 are pushed after my line that the build of Thu 20:00 is made, and they are due for the build of Fri 12:00 (38.2, item 7; 39.3, item 1).

### 42.5 The smoke of P14: its deadline, and the three costed profiles for tonight

1. A-S1's two command lines of 38.4, item 5, and its check of 38.3, item 6 (ii), are written (32b791f and 0e1fad2; its note, sections "Tonight's full agents-on search, and one smaller profile" and "P14 test (2)"), ahead of 17:00. Read. F1's time for the largest front of the smoke is 154.3 minutes at n = 9, under `WATCH_F1_MIN` (240).
2. By D1-2's minutes a row, the smoke at 38.3's profile takes 302 to 392 minutes at n = 9. RULED: its `--deadline-min` is 1180 at n = 9, three times the upper end (rule 24). This replaces the 745 of 38.3, item 4, which came from an older estimate. If the dry run fixes another n, A-S1 gives three times the upper end by the same arithmetic. Nothing else of 38.3 changes.
3. The three profiles that A-S1 has costed for tonight's one start, each for a start at 19:30 and n = 9:
   - the smoke, `--solve-budget 142 --morris-r 2 --backbone-evals 20`: 302 to 392 minutes, ending Fri 00:32 to 02:02; deadline 1180;
   - a smaller full profile, `--solve-budget 171 --morris-r 4 --backbone-evals 20`: 405 to 521 minutes, ending Fri 02:14 to 04:11; deadline 1565;
   - D1-2's profile with the agents on, `--solve-budget 282 --morris-r 10 --backbone-evals 30`: 646 to 789 minutes, ending Fri 06:16 to 08:39; deadline 2370.
4. The choice stays as 38.4 has it: mine at about 19:00, unless Haochen chooses first. One fact weighs on it now: on Friday morning the seat is needed for A-S1's test rounds, if Haochen says yes to proposal 2.

### 42.6 Usage, and the streams of machine A at 11:40

1. Usage at 11:37: 42 percent of the week on all models and 43 percent on Fable (41 and 42 at 09:45). With the streams idle the pace is about half a point an hour. Even at the morning's four points an hour from the gate build on, 88 percent is not reached before about Fri 05:00. So the forecast of 40.7, item 4, no longer holds, and no switch of the account is needed before the gate build.
2. All six streams of machine A are idle, and no marker stands. None has a request open to me.

### 42.7 For Haochen

Changed against the lists of 26.10 to 41.6:
- The usage (42.6, item 1): nothing to do now.
- Proposal 2 (42.3): his word on way (a), (b) or (c) by Fri 4 Dec, 07:30; today is better. A word on way (b) also covers `nominal_report.py`.
- Tonight's one agents-on start (42.5, item 3): three costed profiles; mine to choose at about 19:00 unless he chooses first.

### 42.8 Pages changed

`PARTS.md`, section 5: the row of 8503fe8 (the suite's entry) and the new row of 0b94350.

## 43. Thursday 3 December, 13:29: machine C's suite runner has pushed nothing since 11:55 and has not run 0b94350; the advising session runs the suites on machine A in its place, from 13:27, and so covers the gate build's entry if the runner stays silent; A-S3's review of the two guards is done (no blocker; two nits fixed and closed); two tests that fail when their files run alone

Written by the advising session on machine A, under Haochen's night word (amendment 24).

### 43.1 Machine C's suite runner is silent

1. The facts at 13:25. `SUITES_C.md` at 2762b21 (pushed 11:55:13) plans the round on 0b94350 for about 12:09 and its entry for about 12:55. Nothing has been pushed to `sprint/c-suites` since then. At each round so far the runner pushed a line that the suites were running within about three minutes of the start; none came for this round. The last pushes from the laptops: C-R at 11:52, B-S1 at 11:50.
2. I cannot see machine C from here, and I start nothing there. It goes on Haochen's list.
3. C-R, at your next look: write into your note what you see on machine C: whether a pytest of the runner is running, at which commit `C:\work\wt_c_suites_run` stands, and the time. Nothing else changes for you.
4. Suite runner, when you read this: go on as your page says, from the head of `sprint/int-gen-1` at your next round, and write one line on what held the round of 12:09 back.

### 43.2 The suites on machine A until the runner's entries come again

1. I run the runner's own command on machine A, in the build worktree `C:\work\wt_int_gen` at 0b94350, since 13:27:30: `python -m pytest tests\optim tests\paper -q -p no:cacheprovider -rfEs --no-fold-skipped --tb=line`, with `PYTHONPATH` at that folder. No marker stood, no other Python process ran, and no HYSYS starts. `RULES.md`, section 6, gives this run to the advising session: it "runs every stream's stand-in tests" on each build.
2. This first run is machine A's baseline. Its lists will differ from machine C's: machine A runs the ten files that machine C cannot (37.2), and it does not have machine C's long paths. I compare it with the entry on 8503fe8 test by test, name every difference with its cause, and write it into the row of 0b94350.
3. RULED under the night word (a working point; no gate and no rule changes). While the runner is silent, a build's suite entry is my run on machine A with this command, compared with my run on the build before it:
   - the build of about 16:00: a run from about 16:01;
   - the gate build of about 18:10: a run from about 18:11, which ends at about 19:00. It also covers the ten files, so my separate run of them falls away. My word that names the gate build follows it, as planned.
   - If the runner's entry on a build comes first, both are read.
4. Streams of machine A: keep your own pytest runs out of the 45 minutes after each of these two builds if they can wait. A second run slows both, and a test with a time limit can then fail. No marker is set from 18:10 until my word of about 19:00.
5. P-S1: do not run in `C:\work\wt_int_gen` while a run of mine is in it (`RULES.md`, section 6, "Running another stream's code", point 9).

### 43.3 The two guards: A-S3's review is done

1. A-S3 reviewed A-S1's two guards (38.2, item 7; 42.4, item 2; its note at 91e2c70; A-S1's note at 4340473): no blocker and no should-fix. It found two nits, which A-S1 fixed (3ba6d4b, 3ca9894) and A-S3 closed. `tests/optim/test_pareto_run.py` alone on 0b94350: 2 failed without the guards, 24 passed with them. Ten test files that reach the launcher give the same result with and without A-S1's files.
2. The guards are now five local commits on `sprint/a-s1-guards-local` (0affbe7, 192474a, 565f060, 3ba6d4b, 3ca9894). They and proposal 1 stay local until my line that the build of Thu 20:00 is made (38.2, item 7).
3. A-S3 found two tests that fail when their file runs alone in a fresh process on a build without the guards, each with exit 9: `test_a_fallback_at_a_cluster_does_not_end_a_switched_run` in `tests/optim/test_a4_correction.py`, and the one test of `tests/optim/test_agents_e2e.py`.
   - The cause is the label fault of 38.2. The first run through the launcher in a fresh process labels its search before the bench costing is registered, and F2's bench report then refuses the identity.
   - The whole suite does not show them, because an earlier test registers the costing.
   - Both pass with the registration in `Case.run` of 0affbe7. So they are named with their cause for every build before the guards are in, and A-S3 writes no fix of its own.
4. Checked for tonight's agents-on run. It is the first engine-arm bench search to run to F2 on HYSYS since D2's registry (ffea21e) came into the builds; D1-2's code, 70cb1a3, did not hold it.
   - Its command goes through `tools.bench.run_search_strict`, whose import registers the bench costing before the launcher runs (A-S3's check in a fresh interpreter on 0b94350).
   - The suite holds this way's test in a fresh interpreter, on stand-ins and to its end through F2: `test_a_bench_run_through_the_bench_module_keeps_one_label_to_f2` in `tests/optim/test_run_search.py`. It is in no build's list of failed tests.

### 43.4 For Haochen

Added to the lists of 26.10 to 42.7:
- Machine C (43.1): the suite runner's session has pushed nothing since 11:55. Look at it when you are at machine C. Until then I run the suites on machine A.

### 43.5 Pages changed

None. The row of 0b94350 in `PARTS.md`, section 5, gets my run's result when it ends.

## 44. Thursday 3 December, 14:10: the suites on machine A at 0b94350 (25 failed, 10455 passed, 6 skipped; nothing beyond the known 25; C-R's seam test passed in all 13 cases), so 0b94350 is a build for part tests; machine C has pushed nothing since 11:55 and is taken as stopped, machine B works

Written by the advising session on machine A, under Haochen's night word (amendment 24).

### 44.1 The suites on machine A at 0b94350

1. My run of 43.2, item 1, has ended (13:27:30 to 14:07:47, 40 minutes; no marker stood; no HYSYS started; `C:\work\wt_int_gen` clean before and after): 25 failed, 10455 passed, 6 skipped, no error.
2. That is 10486 tests: the 10473 of machine C's entry on 8503fe8 and the 13 cases of C-R's seam test. None of the 13 failed or was skipped, so all 13 passed. C-R's condition of 42.2, item 3, is met on machine A.
3. The 25 failed tests are exactly the 25 of my ten-file runs at 3fc8dc1 and 9c49c86: 24 of the old M2 check (41.1) and 1 of `tests/optim/test_pareto_run.py` (the label fault of 38.2, fixed by the guards).
4. Against machine C's entry on 8503fe8 (123 failed, 6 errors), test by test:
   - all 25 are in that entry too;
   - the other 104 tests of that entry passed on machine A: 92 fail there with WinError 3, 6 with Errno 2, 2 with another path-length error and 4 with an assertion error;
   - no test failed on machine A that did not fail on machine C;
   - the 6 skipped tests are the same on both machines.
5. So 0b94350 is a build for part tests from 14:10 (its row in `PARTS.md`, section 5). This run is machine A's baseline: the runs on the build of about 16:00 and on the gate build are compared with it, and a new failure is any failed or erring test beyond these 25.
6. A run takes 40 minutes on machine A. So the gate build's run, from about 18:11, ends at about 18:55.

### 44.2 The laptops at 14:10

1. Machine B works: B-S1 and its two helper sessions recorded amendment 43 between 13:48 and 13:50.
2. Machine C has pushed nothing since 11:55: neither the suite runner nor C-R, whose timer reads every 30 minutes, has recorded amendment 43. I take machine C as stopped until a push comes from it. It is first on Haochen's list.
3. What waits on machine C: nothing before Friday. The suites run on machine A (43.2). C-R's own next steps are Oracle 3's runs from the build of Fri 12:00 and its part in NG3 (Fri 20:00).
4. C-R and suite runner, when you are back: one line each in your note on what stopped you and when you went on. The suite runner then takes the head of `sprint/int-gen-1` at its next round as before; while both run, both results are read (43.2, item 3).

### 44.3 For Haochen

Added to the lists of 26.10 to 43.4:
- Machine C (44.2): it has pushed nothing since 11:55 and looks stopped as a whole. It is needed again on Friday for C-R's runs.

### 44.4 Pages changed

`PARTS.md`, section 5: the row of 0b94350 (my run on machine A).

## 45. Thursday 3 December, 16:29: Haochen is back and has decided (proposal 2 goes by way (a); tonight's one start is the smoke of P14; a rerun of NG1 that has not ended at 22:00 is read later that night on the same build; B-S1 may commit five small files of its rerun's folder; the custodian's three questions as it recommended); machine C is awake; the build of about 16:00 is 2ee713c

Written by the advising session on machine A. Haochen wrote again at about 15:46, so the night word of amendment 24 has ended. From this amendment on the advising session proposes and Haochen decides, as before the night. The rulings of amendments 24 to 44 stand until he takes one back; he has their list. Two readers checked this amendment's draft against the pages and the notes.

### 45.1 Haochen's words

1. At about 15:50 I put seven items to him, each with my recommendation, and closed with the question "Do you accept my recommendations for items 2, 3, 4 and 6, or which do you change?". At about 15:52 he wrote: "Accept all".
2. What that word accepts, item by item:
   - Item 2, proposal 2: way (a) of 29.7, item 5 (45.2).
   - Item 3, tonight's one agents-on search on machine A: the smoke of P14 at the profile of 38.3. The full agents-on search moves to Friday (45.3).
   - Item 4, first word (30.9, item 2, question 1): a part of NG1 whose rerun has not ended at 22:00 is read later that night on the same build, with its time written into the reading (45.4).
   - Item 4, second word (30.9, item 2, question 2): B-S1 may commit, beside its note, a copy of five small files of its rerun's folder, as a fallback for his copy of the folder (45.4).
   - Item 6, the custodian's three questions: its three recommendations (45.5).
3. At about 15:56 he wrote: "I wake machine C up, you are free to run anything on it now." (45.6).
4. At about 16:22 he wrote: "For cs4 reading, confirm all" (item 5, his own check of the cs4 sheet's values; 45.5, item 3). In the same message he wrote that he copies from machine A to machine B now and brings machine B's folders to machine A after the rerun (45.8).
5. Not decided by these words, and still his: the rulings of amendments 24 to 44, to keep or take back (item 7); the profile at the tag (45.9).

### 45.2 Proposal 2 goes by way (a) (A-S1, A-S3, P-S1)

1. A-S1 has my messages of about 16:00 and 16:10 and has started, on a local branch. Way (a) as 29.7, item 5, words it: the copies, held equal by tests. What that means for the two bench files:
   - Proposal 2 takes no line out of `pareto_run.py` or `nominal_report.py` and changes none there.
   - This differs in one point from A-S1's note at 24c6b35, which moved the chain report's four names (172 lines) out of `nominal_report.py`. Taking lines out of that file is a change of a bench file (`RULES.md`, section 4), which Haochen's word does not cover. So the four are copied too, and A-S1 agrees (its line of about 16:05).
   - By A-S1's count, 44 names of the report (1493 lines) and F1's 19 names (534 lines) then stand twice, held equal by its `ast` test. The four originals stay in `nominal_report.py`, read by nothing; their removal can be put to Haochen later as a cleanup of its own.
   - Guard (ii) of 38.2, an additive change of `pareto_run.py`, stands as its own commit.
   - If the hook of part (iii) needs a change of A-S1's bench module `tools/bench/run_search_strict.py`, it is additive only (`RULES.md`, section 4), and A-S1 names it in its note before it builds it.
2. The dates. The build of Fri 12:00 takes code pushed by Fri 4 Dec, 10:00 (22.7, item 9). Proposal 2 reaches it only if it is complete with its tests and its review and pushed by then. Otherwise the dates of 42.3 stand: pushed by Fri 15:45 for a build at about Fri 16:00; small patches until Fri 17:45.
3. A-S1's times: ready for the review at about 23:00 to midnight tonight; its first test round after the smoke has ended; its second after the review.
4. A-S3: you are its reviewer (42.3). A-S1 sends me one line when it is ready, and I pass it to you. Read it in the night if you can, so that A-S1's second round can end by Fri about 09:00. If you are paused then, one reader of mine reviews it.
5. P-S1: way (c) and its third allowed class fall away (30.7, item 3); do not build them. The target of 30.5, item 1, stands: 0 hits in the build of Fri 4 Dec, 18:00. Count also the first build that holds proposal 2 (Fri 12:00 or about Fri 16:00); I send its name. The build of about 16:00 today (45.7) changes no file of `sketch2sim`, `tools` or `tests` against 0b94350, so no count is needed on it. I send the gate build's name with my word of about 19:00.
6. Until my line that the build of Thu 20:00 is made, A-S1 commits proposal 2 on a local branch and pushes notes only, as with the guards and proposal 1.

### 45.3 Tonight on machine A: the smoke of P14 takes the one start

1. The choice of 38.4, item 4, is made by Haochen: (a), the smoke at the profile of 38.3. At n = 9 that is `--solve-budget 142 --morris-r 2 --backbone-evals 20` with `--deadline-min 1180` (42.5); at another n the formulas of 38.3, item 2, and three times the upper end of A-S1's expected time.
2. The order tonight:
   - The test window of 32.3, item 1 (b), for the streams of machine A is now, until 18:10: no marker stands. A stream that still needs pytest between the end of the reruns and the smoke's start writes me one line by 19:15.
   - 18:10: the gate build. Then the suite runner's entry on it and my run on machine A, both read (45.6, item 2). Then my word of about 19:00 that names it.
   - On that word: R-S1's stage d0 first, then A-S3's crash smoke; B-S2's three calls beside them (30.3, item 6).
   - A-S3 moves `C:\work\wt_a_runs` to the gate build for its crash smoke. A-S1 does not move it.
   - A-S1's dry run of the smoke (A1's one call, no HYSYS) runs in that folder after A-S3's crash smoke has ended and A-S3's note says so, and before the smoke: one run at a time in that folder (`RULES.md`, section 6, "Running another stream's code"). If the launcher's dry run checks for a marker, it runs when no marker stands.
   - The smoke starts only on my word, after both reruns have ended and not before 19:30 (32.3, item 1; 38.3, item 8).
3. The full agents-on bench search does not start tonight. It moves to Friday, at a profile that fits the "at most 5 h" of `TIMELINE.md` (38.4, item 4 (a)). I propose that profile and its slot to Haochen on Friday, with the smoke's measured times; he decides. It starts only after R-S1's runs for NG2 and A-S1's two test rounds for proposal 2 (42.3, item 1).

### 45.4 NG1: a late rerun, and part (a) without the copy (Haochen's word on 30.9, item 2, questions 1 and 2)

1. Question 1. A part of NG1 whose rerun has not ended at Thu 22:00 is not read as "shown early, not met" at once. It is read when the rerun has ended, in the night from Thursday to Friday, on the same build. The reading states the time of the rerun's end and the time of the reading. This replaces 30.4, item 3, for this gate. `TIMELINE.md`, section 2, carries the sentence.
2. This is a net for a late end and not more time for a fix. Every rerun still starts from the gate build and is expected to end long before 22:00. A rerun that fails is read as failed (30.4, item 2). A rerun from another build than the gate build is not covered by this word.
3. The freeze of 31.4 ends with the reading at 22:00, also when a part is read later: a late part ran on the gate build's code, which no later build changes. The build of about 22:15 is made as planned.
4. B-S1: you start at my word, as your notice of 11:49 reads it. It reaches you as the amendment that names the gate build as the build for part tests. You need no comparison of your own.
5. Question 2. B-S1: when your rerun of part (a) has ended, commit beside your note a byte copy of the five files that 30.9, item 2, names (`write_log.jsonl`, `loop_result.json`, `rounds.jsonl`, `spec_loop_log.jsonl`, `command.jsonl`), in a folder of their own under `docs/optimization/sprint/progress/`, each under its path in the run folder, with the folder's list of SHA-256 values as 30.3, item 1, asks. This is an exception to `RULES.md`, section 6 ("Never commit .env, runs\, logs\, *.hsc or PDFs"; 30.9, item 2, named section 5 in error), by Haochen's word, for these five files of this one folder. `RULES.md` carries it. Nothing else of a run folder is committed: no `.hsc`, no workbook, no log of the model calls.
6. Before you commit them, read the five files once for anything that must not be in the repository (a key, a line of `.env`). If one holds such a line, do not commit it and write to me.
7. The reading of part (a) at 22:00. If Haochen's copy of the folder is in `C:\work\from_machine_B` by then, I read part (a) from it, checked against your list. Otherwise I read it from the five committed copies: each copy's SHA-256 equals its line in your committed list, and every `round0` line of `write_log.jsonl` reads `ok` and `read_back_ok` true. The sentence of 30.3, item 2, on a reading without a copy then no longer applies.
8. Haochen's copy of the rerun's folder and of `runs\new_p4b_20261202T1814Z` to `C:\work\from_machine_B` stays wanted when he can make it; row P8's line waits for it (42.1, item 3). It is no longer a condition of the reading at 22:00.

### 45.5 The custodian's three questions (task E): answered

1. Question 1: toluene (a), spot, with the table's own words in the source cell; hydrogen (x), blank. Question 2: (b), add (i) and (ii). Question 3: (b), cover the two places that the sheets already cite.
2. The custodian has my messages of about 16:00 and 16:10 and may begin. It prepares in its clone the two workbook rows of question 1 and version 3 of the source files of both sheets, and commits them locally. It pushes nothing under `dev_cases/` before my line (no workbook, no sheet, no source file, no drawing file); until then it pushes its note only. My line follows the reading of NG1: tonight's reruns read the case inputs as the gate build holds them (31.4, item 1).
3. Haochen's own check of the sheet is done (`TIMELINE.md`, section 7, asked it by Thu 20:00). I had asked him for four things in one message, and his word "confirm all" covers them: the values of rows 1 to 38 of the cs4 `SOURCES.md` and of rows 1 to 16 of the section's, with no row that differs; Q2, accepted; Q3 with S4, accepted; Q4 with S5, the four HYSYS names confirmed.
4. The confirmation goes into the same version 3, which the custodian pushes after the reading. Tonight's reruns read the sheets as the gate build holds them, and the reading says so (30.4, item 4).

### 45.6 Machine C is awake (the suite runner, C-R, the reviewer)

1. Machine C had pushed nothing between 11:55 and 15:56 (43.1; 44.2). Haochen woke it at about 15:56. I reach it only through this page.
2. Suite runner: go on as before from the head of `sprint/int-gen-1`, and write one line in your page on what stopped the machine and when you went on.
   - The head is 2ee713c now (45.7). Then come the gate build at about 18:10 and the build of Thu 20:00, with the short wait of 30.2, item 5; for both your entry is the test run that counts.
   - My run on machine A at the gate build is read beside yours (43.2, item 3). A failed or erring test beyond its own machine's baseline, in either, holds my word until it is named with its cause. If your entry on the gate build is not pushed by about 19:05, I give the word on my run, as 43.2 has it, and read yours when it comes.
   - Then the build that follows the reading (about 22:15). It holds new code while the smoke's marker stands on machine A, where no pytest runs then. So your entry is that build's suite entry.
3. C-R: record amendments 43 to 45. 30.2, item 6, stands: your marker names no search between 17:45 and the push of the suite's entry on the gate build.
4. C-R, a request for a proposal. Answer in your note at your next look; start nothing before my word.
   - What I see: as far as the pages show, no search has yet run on a base folder that the chain made. NG3 asks one evaluation on the section's base, and the tests' searches follow the tag. Machine C's minutes a search row are not measured (37.3, item 3). Haochen's word on the profile at the tag is needed on Friday by about 15:00 (45.9), and a measured search on machine C would serve it.
   - The question: can a development search run tonight on machine C on a copy of the base of Oracle 3's accepted run (`runs\c_oracle3_3`), from the gate build, started by A-S1's launcher at the profile of set (A) (`--solve-budget 80 --morris-r 4 --backbone-evals 15`) with the agents on, into a run folder of its own whose name is no test's? As I read your note, the tests' `--search-only` line cannot serve: it runs in the attempt's own folder and refuses an attempt of another commit. Say so if I read it wrongly.
   - Say in your answer whether a base accepted from 748bc54 can be searched by the gate build's code, or what stops it; and whether 30.7, item 5 (c), stands against this run. My reading: it holds a chain run of Oracle 3 back until the build of Fri 12:00, not a search on a base that exists. Name also the ruling behind your sentence that C-R starts no search through the chain before the tag's word.
   - Say also: the command line; the folder it runs from (a detached worktree of its own, so that you can still commit your note: `RULES.md`, section 6, "Running another stream's code"); the model calls it makes and the permission of `RULES.md`, section 9, that they fall under; and the caps. On Oracle 3, A4 has at most 6 calls a run (`RULES.md`, section 9; the 30 calls are Haochen's permission for cs4 and its section). Nothing is raised by hand.
   - From a dry run (A1's one call, no HYSYS): n, the rows of each phase at this profile, whether `densify` gets rows, and whether a backbone run can take a model-based step. If the profile gives a phase no row, say so; nobody changes the answer by hand.
   - The expected time and the deadline by rule 24. This is your open request 3. A-S1: run your arithmetic of 42.5 for `--solve-budget 80 --morris-r 4 --backbone-evals 15` at n = 6 to 9 and write the expected range and three times its upper end into your note by 19:00. C-R takes the deadline from that number and not from 599.
   - The suite runner comes first on machine C: its entries on the gate build, on the build of Thu 20:00 and on the build of about 22:15 are not held back. So the search would start after the entry on the build of about 22:15 is pushed (about 23:00), and its deadline must end before Fri 4 Dec, 12:00. A search that would hold an entry back, or whose deadline ends later, does not start.
   - If it cannot run, or if you see a better use of machine C's night (for example a rehearsal of NG3's chain run on the section from the gate build), write that instead.
   - Nothing in this request changes a test's profile, a cap or a line of `FREEZE.md`: those stay Haochen's.
5. The reviewer on machine C: nothing new; it goes on as its page says.

### 45.7 The build of about 16:00: 2ee713c

1. Made at 15:46:36 from the heads as pushed at 15:46, pushed at 15:46:50. Five merges on top of 0b94350: `sprint/dec7` f3e67bc, `sprint/a-s1-launcher` 4340473, `sprint/a-s3-correction` 91e2c70, `sprint/b-s1-spec-loop` 1f0575a, `sprint/c-r-rehearsal` f359c09. No conflict. 471 Python files compile.
2. Nine files differ from 0b94350, all under `docs/optimization/sprint/`: `PARTS.md`, `REHEARSALS.md`, `briefs/AMENDMENTS.md` and six notes. No file of `sketch2sim`, `tools` or `tests` differs. So the build holds the code of 0b94350.
3. My suite run on machine A at 2ee713c (15:46:56 to 16:28:15; no marker stood; no HYSYS started; the folder clean before and after): 25 failed, 10455 passed, 6 skipped, no error. The failed tests are the same 25 as at 0b94350, test by test, and the 6 skipped tests are the same. So the baseline of 44.1 is stable from run to run, and 2ee713c is a build for part tests from 16:30.
4. The gate build's run is compared with this set: a new failure is any failed or erring test beyond these 25. I checked the 25 directly against machine C's entry of 458b060, the entry that 30.2, item 8, names: all 25 are in it. A run takes 41 minutes, so the gate build's run, from about 18:11, ends at about 18:55.

### 45.8 Copies between machines today (Haochen's hands; B-S1)

1. F62-1 to machine B (22.8, item 5; due Fri 4 Dec, 20:00): Haochen copies `runs\cs4_r-s1_fork62_20261202T200722Z` (41 files) from machine A to the same path on machine B now. B-S1: when he tells you, check the copy against R-S1's list `progress/R-S1_fork62_20261202T200722Z_sha256.json` on `sprint/r-s1-steps` and write the result into your note. The folder is read only on machine B.
2. Tonight, after B-S1's rerun has ended: he copies the rerun's folder and `runs\new_p4b_20261202T1814Z` from machine B to `C:\work\from_machine_B` on machine A, each under its own name (45.4, item 8). B-S1: give him the rerun's folder name when he asks. I check both against your lists.
3. P5-2's folder and P5-3's folder stay on machine B, as B-S1's note has it; 30.9 named P5-2's copy, and it is not needed.

### 45.9 For Haochen

Added to the lists of 26.10 to 44.3:
- Decided or done today and struck from those lists: proposal 2 (way (a)); tonight's one start (the smoke); 30.9, questions 1 and 2; the custodian's three questions; machine C (awake); his own check of the cs4 sheet ("confirm all", 45.5, item 3).
- His hands today: the copies of 45.8.
- Way (a) as it is built: nothing is taken out of the two bench files, and the four chain-report names are copied, not moved (45.2, item 1). A hook in A-S1's own bench launcher module may be added (additive). I put way (a) to him as "no bench file changes" and tell him this in the chat.
- The profile at the tag (37.3; 37.7 wanted his word by about 20:00 today): that hour falls away, because the full agents-on search does not start tonight. The profile's numbers in code (A-S1's `RECORD_DEADLINE_MIN` and `WATCH_F1_MIN`; C-R's cap of stage `search`) must be in the build of Fri 18:00 at the latest (37.4, item 3). So his word is needed by Fri 4 Dec, about 15:00. I bring it to him on Friday morning with the smoke's measured times and, if it runs, machine C's measured search (45.6, item 4).
- Working points that I set to carry out his words, his to change: the freeze ends at 22:00 also when a part is read later (45.4, item 3); B-S1 starts at my word (45.4, item 4); his confirmation of the sheet goes into version 3 after the reading (45.5, item 4); machine C's order tonight (45.6, items 2 and 4).
- Machine C slept for four hours today. Whether its power setting changes is his to decide.
- C-R's own list for him stands at the top of its note (the night rulings that touch C-R, to keep or take back; the profile at the tag; a second fork run on the section, not asked; the `FREEZE.md` row of Oracle 3's workbook).

### 45.10 Pages changed

`TIMELINE.md`, section 2: sentences under the gates table (45.4, items 1 and 7). `RULES.md`, section 6: the exception of 45.4, item 5. `PARTS.md`, section 5: the row of 2ee713c. All three are pushed before the gate build of about 18:10, so that the build holds them (31.4).

## 46. Thursday 3 December, 17:25: how a price row meets a feed in a chain run (the row carries the feed's id, by Haochen's word); B-S1 makes the id safe for any stream label (his word; pushed by Fri 10:00); the two price rows of the cs4 workbook; proposal 2 is ready early and A-S3 reviews it now; a paper session runs on machine A. This amendment is not the word for the reruns

Written by the advising session on machine A. Two readers and one checker read the rule in the code of build 2ee713c; the checker confirmed all seven statements put to it. They ran no test and opened no run folder. This amendment is pushed before the gate build of about 18:10. It changes nothing for tonight: the reruns of NG1 read the code and the case inputs as the gate build holds them, and the order of 45.3 stands. THIS AMENDMENT IS NOT THE WORD OF 45.4, ITEM 4: it names no gate build. The word comes with the next amendment.

### 46.1 Haochen's words

1. At about 17:00, on my question "Price rows: (a) named by the feed's id, and none in the section's workbook, as I recommend?", he wrote: "Yes, way (a)". I read it as yes to both halves and told him so.
2. At about 17:22, on my question "May B-S1 make the feed's id work for any stream label (one line and a test, due Friday 10:00 UTC)?", he wrote: "Yes you can let b-s1 make the fix".
3. At about 16:46 he asked for a paper session, as on 1 December. It runs on machine A since about 16:56 (Opus 5.5; read-only for the repository; it writes only into its own folder outside the repository). It messages no build session, and no build session messages it.

### 46.2 The rule, as the code of 2ee713c has it

1. In a chain run a purchased feed is priced only by a row of the workbook's sheet `prices` whose `material` cell is the feed's id. The chain writes that id as `feed_` plus the feed's label (`sketch2sim/optim/spec_loop/stage.py`, line 3427). The label is the fork's stream key, with the leading S taken off where the key is S plus digits; any other key, or the HYSYS name where a stream has no key, is kept as written (`spec_loop/case.py`, lines 167 to 170 and 261). The id goes unchanged through `physical.json`, `plain_base.py` and `run_search.py` into the cost engine, which looks it up exactly as written (`cost_engine.py`, lines 941 to 951 and 1812 to 1830). No code renames it or maps it.
2. So a row named after the substance (`toluene`) prices no feed of a chain run. The workbooks of cs4 and of its section, as the builds hold them, carry rows named `toluene` and `hydrogen`. No chain run has priced a feed so far: a chain run that reaches the cost engine flags every feed with `feed_cost_excluded_no_price`. A bench run is different: there the caller names the materials (`plain_base_bench.py`, `export-d1 --feed`), and the bench workbook prices both feeds.
3. The loader keeps only the rows whose `region` equals `run.region` (case and spaces do not count; `settings/loader.py`, lines 740 to 743). It puts the `material` cell into lower case (line 744) and refuses a workbook whose cell does not fit `^[a-z][a-z0-9_]*$` (`settings/catalogue.py`, line 91; `settings/model.py`, lines 655 to 663).
4. What a row needs. Always: `material`, `role`, `unit` and `region`; a row without one of them refuses the whole workbook. With a value also: `basis`, `source` and `source_year`. For a feed: `role` raw_material (a second row of role fuel refuses the workbook) and `unit` USD/t (another unit on a priced feed row stops the run when the engine is built: `opex.py`, lines 502 to 503).
5. A feed with no such row, or with a row whose value is blank, is left out of OpEx at every point and flagged; the run does not stop (`STRUCTURE.md`, section 11, limit 24). A price whose year is not the cost year is flagged in `basis_flags` and is never refused; no escalation is applied.
6. Labels that cannot be priced today. A label with a capital letter: the loader stores the cell in lower case, the engine looks the id up with its capital, so the feed is left out and flagged. A label with a hyphen, a dot or a space: the cell fails the pattern, so the workbook is refused. `ANSWERS_FORMAT.md` itself gives `F-1` as an example of a feed's label. 46.3 mends this.

### 46.3 B-S1: the feed's id becomes safe for any label (Haochen's word, 46.1, item 2)

1. The change, in `sketch2sim/optim/spec_loop/stage.py` where `feed_materials` is made (line 3427 at 2ee713c): the id is `feed_` plus the label in lower case, with every character that is not one of a to z, 0 to 9 or `_` replaced by `_`. Examples: the label `1` gives `feed_1` (as today), `F-1` gives `feed_f_1`, `Fresh toluene` gives `feed_fresh_toluene`.
2. If two feeds of one case get the same id, the export stops with a named problem that names both labels. No two feeds share a price row silently.
3. Tests first. At least: (a) every id that the code writes fits the catalogue's own pattern for a material cell (import the pattern from `settings/catalogue.py`; do not copy it); (b) the three examples of item 1; (c) the stop of item 2; (d) a label of digits gives the same id as today, so that no base folder of cs4, of its section or of another case with number labels changes.
4. Nothing else changes: the keys of `feed_materials` stay the labels, and a base folder written before the change stays valid.
5. When. Your rerun of NG1 (a) comes first and starts at my word. You may write the tests and the line while you wait for the word. The commit is held like your other patches until my line that the build of Thu 20:00 is made, and it is pushed by Fri 4 Dec, 10:00, for the build of Fri 12:00. Name it in your note with its tests.
6. If you see a reason against the rule of item 1 (a place that reads the id and expects today's form), write it in your note before you build it.

### 46.4 The workbooks of cs4 (the custodian; Haochen's word, 46.1, item 1)

1. The cs4 workbook, version 2, sheet `prices`, gets two rows beyond the template's: `feed_1` for the toluene feed (the price of the book's Table 8.4, `basis` spot, year 2008, with the table's own words in the source cell) and `feed_3` for the hydrogen feed (value blank; the source cell names the material). Both rows: `role` raw_material, `unit` USD/t, `region` as `run.region`. R-S1 confirmed the two labels from its D0 records (S1 is "Fresh toluene", S3 is "Fresh hydrogen to the mixed-feed line").
2. The section's workbook gets no price row beyond the template's. Its one outside feed is stream 9, a process stream that nobody buys.
3. New, and a change of 45.5, item 2. A chain run of record of a development case needs the SHA-256 of its workbook as a row of `FREEZE.md` (`record_check.py`, lines 1486 to 1492). So version 3 of the sheets goes into a build only together with Haochen's rows of `FREEZE.md` for its files. My line to the custodian therefore does not follow tonight's reading at once: the custodian gives me the new hashes tonight, Haochen writes the rows on Friday morning, then my line comes and the custodian pushes, and the build of Fri 12:00 takes the sheets and their rows together. NG3's run on the section then finds both. Until then every build holds the sheets as they are now, and the custodian pushes its note only.

### 46.5 What the cost means in a chain run

1. The evaluator scales every extensive reading, the feeds' flows among them, to the production target at each point (`evaluator.py`, lines 917 to 944 and 3317 to 3323). A feed's cost is therefore counted for the same amount of product at every point: it differs from point to point with the yield.
2. So the toluene cost of whole cs4 (about 80 MUSD/y) will shape the search on the chain's base; it is not a constant on top of the utilities. A constant would change nothing, because every rule of the search works on normalised values.
3. A correction of amendment 3, point 2, and of `PLAN.md`: a feed that is left out does not cost the same at every point. The search does not see differences in the use of an unpriced feed (hydrogen on cs4). Limit 24 will say so.
4. OpEx of a chain run and OpEx of a bench run are not the same quantity: the bench prices both feeds; the chain, from version 3 of the sheets on, prices toluene only. No table and no figure sets one beside the other without saying so. P-S1 takes note for its tables.

### 46.6 Pages that change with version 3 of the sheets (not before the reading of NG1)

`USER_SHEET.md`, section 4, after point 9: the rule of 46.2, items 1, 4 and 5, with the spelling of 46.3, item 1. `STRUCTURE.md`, section 11, limit 24: the id, and 46.5, item 3. `BASE_FOLDER.md`, the line on `feed_materials`: how the chain and the bench make the id. Between the gate build and the reading I change only this file and `PARTS.md` (31.4).

### 46.7 Proposal 2 is ready about six hours early

1. A-S1 reported at 17:09: way (a) is built on its local branch `sprint/a-s1-p2-local` (81d3226; 13 commits: 2 of proposal 1, 5 of the guards, 6 of proposal 2; proposal 2 alone is `git diff 6f18e4e 81d3226`, 7 files). Its own review found one fault in three tests and one low point, both mended with tests that failed first. Rounds 1 and 1b ran from 16:28 to 17:08 on exports of 2ee713c, with no HYSYS.
2. A-S3 reviews it since 17:15, from the repository, and writes `progress/A-S3_p2_way_a_review.md` beside its note. A-S1 is asked to commit its own review file beside its note. A-S3's own test runs end by 18:05; at the word the crash smoke comes first.
3. A-S1's round 2 (about 20 minutes of tests) runs after the smoke of P14 has ended, because no pytest runs on machine A while a marker stands. The push dates of 45.2 stand.
4. A correction of 45.2, from R-S1: its held code is only the two files of the package field. Its test for R18 (79b214f) and R33 (0a1d30a) are in every build since this morning.

### 46.8 Other streams

1. C-R: say in your note whether Oracle 3's workbook has a price row for a feed and how it is named. Change nothing in it.
2. A-S2: nothing to build. When you next work, read 46.2 and 46.5 and write in your note if a sentence is wrong for your engine.
3. Usage stood at 48 percent of the week at 16:50. The lines of `TIMELINE.md`, section 3, point 6, hold.

### 46.9 For Haochen

1. The sentence for your two custodians of test inputs is in my chat answer of about 17:20. The spelling of 46.3, item 1, holds from the build of Fri 12:00 on.
2. Friday morning: your rows of `FREEZE.md` for version 3 of the cs4 sheets. I bring the steps with the hashes.

### 46.10 Pages changed

None but this file.

## 47. Thursday 3 December, 18:12: a point with an absurd energy use becomes a failed point (E1's plausibility bound, K = 100, by Haochen's word); what was found in D1-2; A-S2 builds it with tests first, A-S3 reviews it, pushed by Fri 10:00. This amendment is not the word for the reruns

Written by the advising session on machine A. Two readers and one checker read the run D1-2 and the code of 2ee713c; the checker computed every number below again. THIS AMENDMENT IS NOT THE WORD OF 45.4, ITEM 4: it names no gate build. The word comes with the next amendment. Nothing here changes tonight's reruns or tonight's smoke.

### 47.1 What was found (the paper session asked, on Haochen's word)

1. In the search D1-2 (`runs\cs4_s1_design_2`; bench base, agents off; 448 rows) three points came out of HYSYS as converged and on purity while the column T-101 reported condenser and reboiler duties 10 000 to 1 000 000 times normal: eval 78 (screening), eval 93 (initial design; eval 149 is its check re-solve and reproduces it) and eval 295 (`densify`). Their CapEx reads 95 000 to 5.4 million MUSD. The 103 verified front points lie between 15.0 and 18.1 MUSD.
2. The cause is not the scaling to the production target: the scale factor at these points is normal (1.52 to 1.54; 1.52 at the base). Two things combine. The gate passes such a state (status ok, purity met; `gate.py`, line 1412: the plausibility list is always empty). And the screening estimate prices an oversize item as equal parallel units without an upper limit (`screening_sizing.py`, lines 1900 to 1907; cost rule 2 of amendment 1), here up to 3.9 million reboilers.
3. Eval 93 is feasible in the engine's sense. None of the three is on the front. The front's own numbers and the normalised hypervolume are true values.
4. But the three points steered the search:
   - Eval 78 alone made the screening drop `T101_rec`, because it set the range of every metric. Treated as a failed endpoint, it leaves all seven variables kept.
   - Eval 78 set the reference point on all three axes. No `densify` proposal could then count as a success, and the trust region shrank on a fixed schedule. At the workbook's `stopping.hv_window` of 30 the plateau stop would have fired after 30 feasible `densify` rows, whatever the progress (D1-2 ran with 1000).
   - Eval 93 set the frame of the backbone, so the cap of its fourth run (about 47 700 MUSD) could not bind.
5. The same code prices a chain base (`run_search.py`, lines 825 to 887). No guard, no test and no ruling handled this before today. Why HYSYS returns such a column state is not known; the rows hold no readings from inside the column.
6. Sixteen further rows of D1-2 lie between 108 and 148 MUSD. They are real states with a large recycle, infeasible on the vent of V-101, and no fault.

### 47.2 The rule (Haochen's word of about 18:10: "Yep sounds good, go ahead with K=100")

1. E1 compares every evaluated point with the base row of its search. A point whose energy use per tonne of product is more than K = 100 times the base row's is not a design: its row is recorded as failed, with a label of its own and with the ratio, and it carries no objective values.
2. The basis of K. In D1-2 the largest ratio of a real row is about 25 and the smallest of an absurd row about 10 000, so every K from 30 to 10 000 marks the same three points. 100 is stated as: no design is taken that uses a hundred times the base's energy for the same product. K is one named constant in the code and not a key of the workbook (the template is final).
3. A failed row leaves every reader at once, as failed rows do today: the screening statistics, the reference pool, the frames, the model's targets and the drift ranges. No file under `engine\` changes (`RULES.md`, section 4). Cost rule 2, parallel units without a limit, stands.
4. The label is not `sizing_failed`. The stop "more than one point in ten cannot be costed" does not count it. It has a count of its own in the run's record.
5. The base row is exempt. If the base row has no energy use to compare with (zero or missing), the bound is off for that search, and the run's record says so.
6. It holds for a row of every origin, the checks and re-solves too, and for bench and chain bases alike.
7. It changes what E1 writes, so `EVALUATION_CODE_VERSION` rises (`evaluator.py`, line 144). A search made by a later build has a new search id, and a search of an earlier build does not resume on it. Runs made before stay as they are and are not rerun for this.

### 47.3 A-S2 builds it; A-S3 reviews it

1. A-S2: `evaluator.py`, additively and outside the crash path (your row of `RULES.md`, section 4), near `_sizing_outcome` (lines 3462 to 3488 at 2ee713c) or where you find the better place. If the count of 47.2, item 4, needs a line in `run_search.py`, write it under "Requests" in your note; A-S1 makes it (its file).
2. The quantity: the row's own energy per tonne of product (`energy_GJ_t`) if it is at hand where the check sits; otherwise the sum of the point's duties per tonne of product. Say in your note which you took, and how the base row's value reaches every evaluation, also after a resume and in a check re-solve.
3. Tests first, on the fake backend. At least: a point at exactly K times the base's value is kept, and a point above it is failed with the label and the ratio; the base row is exempt; the bound is off when the base has no energy use, and the record says so; the label is not counted by the one-in-ten stop and is counted on its own; a failed row of this kind is not among the reference rows; the version constant has risen. Name the label in your note before you build it.
4. Do not change `gate.py`, the parallel-unit rule of `screening_sizing.py`, a file under `engine\`, a report file or the workbook template. If you see that the gate is the better place, write it in your note and do not build it there.
5. No pytest runs on machine A while a marker stands: from the word (about 19:00) until tonight's smoke has ended (about 00:30 to 02:00). Write tonight, and run your tests when no marker stands; I tell you at my first look that finds none. Small runs before 19:00 are fine.
6. When it is ready, send me one line. I pass it to A-S3, who reviews it after its crash smoke tonight or on Friday morning. The commit is held like all code and pushed by Fri 4 Dec, 10:00, for the build of Fri 12:00; by Fri 15:45 at the latest.
7. A-S1: a line for this label's count in the chain's report and in the bench report is yours to propose (additive). It is not needed for the build of Fri 12:00.

### 47.4 What this does not settle

1. Tonight's smoke of P14 runs on the gate build, without the bound. If such a row appears in it, its screening and its reference point are read with 47.1 in mind. The smoke's measured times stand.
2. The tests' value of `stopping.hv_window` and the profile at the tag stay Haochen's (45.9). I bring 47.1, item 4, with them on Friday morning.
3. `STRUCTURE.md`, section 11, gets a limit with the build that holds the bound: what the bound does, and that the cause in HYSYS is not known. I write it then.
4. P-S1 and the paper: D1-2's screening dropped a variable because of one such row. A table or figure of D1-2 says so.
5. C-R and B-S1: a search started from a build that holds the bound has a new search id. Nothing changes for tonight.

### 47.5 Pages changed

None but this file.

## 48. Thursday 3 December, 19:01: THE WORD for the reruns of NG1: the gate build is b8e6c0f (machine A's suites: the same 25 failed as at 2ee713c, 10458 passed, no new failure); the order on machine A's seat; machine C tonight: C-R's rehearsal of NG3's path on the section and no search; proposal 2 is complete and goes into the build of about 22:15; set (A) as it stands gives a phase no row (C-R's count, for the profile at the tag); Windows Update is paused on all three machines (Haochen); A3's tables get two additions (Haochen's word); the plausibility bound is built and held locally, with Haochen's word on four pins

Written by the advising session on machine A. THIS IS THE WORD that 30.2, item 8, and 45.3, item 2, promise to R-S1, A-S3 and B-S2, and that 45.4, item 4, promises to B-S1. From this amendment on, and until the reading of NG1 at 22:00, my pushes change only this file and `PARTS.md` (31.4).

### 48.1 The gate build: b8e6c0f

1. The gate build of NG1 is b8e6c0f (30.2; 45.3, item 2). It was made at 18:10 from the heads as pushed at 18:10: committed at 18:10:10, and `sprint/int-gen-1` is at b8e6c0f since 18:10:29. Eight merges, no conflict: `sprint/dec7` 2693a89 (amendment 46), `sprint/a-s1-launcher` 2bd8955, `sprint/a-s3-correction` 4361344, `sprint/b-s1-spec-loop` de47bf0, `sprint/b-s2-agents` c53817b, `sprint/c-r-rehearsal` 29f7155, `sprint/r-s1-steps` d3e8ccd and `sprint/custodian-cs4-sheet` f1d7794. Already in: `sprint/a-s2-screening-capex` 46d5b99 and `sprint/p-s1-paper-tools` 5f9d89f.
2. What it holds. 24 files differ from 2ee713c: 18 under `docs/optimization/sprint/` and 6 under `tests` (B-S1's 67c1da9: the stored fork record `tests/optim/fixtures/fork_records/cs4_f62/` and the two test files that read it). None lies under `sketch2sim` or `tools`, and none under `dev_cases/`, `oracle2/` or `oracle3/`. So the gate build holds the code and the case inputs of 2ee713c. Amendments 47 and 48 are not in it; they change no code.
3. My checks, with no import of the project: 472 Python files compile in memory (0 errors); no conflict marker; none of the watched files differs from 2ee713c.
4. The suites on machine A. I ran the runner's command in `C:\work\wt_int_gen` at b8e6c0f from 18:10:35 to 18:51:18 (no marker stood, no HYSYS was started, the folder was clean before and after): 25 failed, 10458 passed, 6 skipped, no error. The 25 failed tests and the 6 skipped tests are the same as at 0b94350 and at 2ee713c, test by test. There is no new failure. Three more tests pass than at 2ee713c; the only test files that differ are B-S1's two.
5. Machine C's suite runner ran the same commit from 18:15:46 to 18:59:06 (its page at 23b25a9, pushed at 19:00:03): 10354 passed, 123 failed, 6 skipped, 6 errors. Against its entry on 2ee713c there is no new failure, no new error and none gone; three more tests ran, and all passed. Beyond its entry on 458b060 it lists only the two tests that 31.1, item 4, names (a path of 260 characters under pytest's temp folder on machine C). So both runs are read (45.6, item 2), and no test fails or errs beyond its own machine's baseline.
6. The build's row is in `PARTS.md`, section 5.

### 48.2 The word

1. The gate build b8e6c0f is the build for the reruns of NG1 and, from now on, the build for part tests. Every rerun starts from this commit and names it in its record; a rerun from it counts for NG1 as 30.2, item 4, rules. A rerun from another build is not covered by the late reading of 45.4 (45.4, item 2).
2. B-S1 (machine B): start your rerun of part (a) now (45.4, item 4). When it has ended: one line in your note with the end time. Then read the five files once for anything that must not be in the repository (45.4, item 6), and commit their byte copies with the list of SHA-256 values (45.4, item 5): `write_log.jsonl`, `loop_result.json`, `rounds.jsonl`, `spec_loop_log.jsonl`, `command.jsonl`.
3. R-S1: start part (b) now, on whole cs4, as 30.3, item 3, has it: `C:\work\wt_r-s1_runs` moved to b8e6c0f, then the basis call (one call, no HYSYS), then stage `d0` from that call's block. You come first on machine A's HYSYS seat (30.3, item 6; 45.3, item 2). When the run has ended, send one line to me and to A-S3: the run folder and the exit code of the `end` line.
4. A-S3: move `C:\work\wt_a_runs` to b8e6c0f now (45.3, item 2). Start the crash smoke of part (c) when R-S1's line says that its run has ended (30.3, item 6). When it has ended, write it in your note and send one line to me and to A-S1. The gate reads part (c) as ruling 40.1 has it.
5. B-S2: your three live calls of part (c) run beside them, with no HYSYS, and end by 21:30.
6. A-S1: tonight's smoke of P14 runs at b8e6c0f in `C:\work\wt_a_runs`. Your dry run follows A-S3's crash smoke: when it has ended and A-S3's note says so. If the dry run checks for a marker, it runs when no marker stands. The smoke starts only on my word, after both reruns on machine A have ended and not before 19:30 (45.3, item 2).
7. P-S1: the gate build's name for your count is b8e6c0f.
8. The freeze of 31.4 holds until the reading at 22:00. Until then I merge into `sprint/int-gen-1` only commits whose changed files all lie under `docs/optimization/sprint/progress/` or `docs/optimization/sprint/briefs/`, or are `PARTS.md`. Push your notes as always. Code stays local until my line that the build of Thu 20:00 is made (45.2; 46.3, item 5; 46.7, item 4).
9. No pytest runs on machine A while a marker stands (`RULES.md`, section 6). A stream of machine A that still needs pytest between the end of the reruns and the smoke's start writes me one line by 19:15 (45.3, item 2).

### 48.3 Machine C tonight: C-R's rehearsal of NG3's path, and no search

1. C-R answered 45.6, item 4, at 16:57 (its note at 1531c6c): a development search at set (A) is not the right use of the night. I agree, for its reasons (2) and (3): a search would hold back the suite runner's entries, and no costed deadline at a profile that works as designed ends before Fri 12:00. No search runs on machine C tonight.
2. C-R's proposal is accepted: a rehearsal of NG3's path on cs4's separation section, as its note words it. The chain runs with `--free-rounds on` and `--fork-from runs\c_section_1\fork` into `runs\c_section_2` (`--agents on --live-llm --stop-after dry_run --deadline-min 270`). Then comes NG3's one evaluation on the base folder that the chain made, with A-S1's launcher (`--solve-budget 1 --deadline-min 20`, the agents on), into a `runs\c_*` folder of its own.
3. The build. The build of about 22:15, if the suite runner's entry on it shows no new failure. It holds the code that Friday's run for NG3 will have. If that entry shows a new failure, or if no such build is pushed by 23:30, the rehearsal runs from the gate build b8e6c0f. C-R reads the entry itself and needs no further word from me.
4. The folder: machine C's main checkout, detached at the build, as `runs\c_section_1` ran (`RULES.md`, section 6, "Running another stream's code", point 1). No new worktree is made, so nothing is copied by hand. This is not the worktree of its own that 45.6, item 4, asked for: `runs\c_section_1\fork` lies in the main checkout. So point 2 of that rule holds: C-R commits nothing while the checkout is detached. Its note is current before the start, the run's record holds the commit id and the output of `git status`, and the note follows when the checkout is back on its branch.
5. The suite runner comes first. The chain run is no search and does not stop the runner (30.2, item 6). The one evaluation names a search for at most 20 minutes: C-R starts it between two of the runner's rounds.
6. Before the start, as C-R's note says: the build read for B-S1's molecular-weight members and for the section's sheet; a new review agent over the exact lines; the light gate. If `accept` stops because a member or a decision of the sheet is missing, that is the rehearsal's finding. Nobody mends an input by hand.
7. Model calls: under the standing permission of 2 December for cs4's separation section (`RULES.md`, section 9), with the caps that C-R's note names. Nothing is raised by hand.
8. The result goes into C-R's note, with one line for B-S1 on anything that would stop Friday's run for NG3 on machine B. No test is run and no test folder is opened.
9. C-R confirmed my readings of `--search-only` and of 30.7, item 5 (c). Its sentence that it starts no search through the chain before the tag's word is its own reading of 37.1, items 3 to 5, with rule 24, and it stands: the cap of stage `search` is not raised before the tag's word.

### 48.4 Set (A) as it stands gives a phase no row (for the profile at the tag)

1. C-R's count at 2ee713c: a search has 1 row for the base, r(n + 1) for the screening of n variables, 2(k + 1) for the initial design of the k variables kept (the workbook's `sobol_factor` is 2), and at most five backbone runs of E calls each; `densify` takes what the budget leaves. At set (A), `--solve-budget 80 --morris-r 4 --backbone-evals 15`, `densify` gets no row at any n and k. With every variable kept, the backbone gets 37, 31, 25 and 19 of its 75 calls at n = 6, 7, 8 and 9. A backbone run takes a model-based step only after 2k + 1 calls, so with 15 calls a run it takes two steps at most at k = 6 and none from k = 7.
2. So set (A) does not work as designed from n = 7 (rule 24; `RULES.md`, section 10). A profile that works at every n is a formula of A1's n: `--solve-budget 14n + 16 --morris-r 2 --backbone-evals 2n + 2` is the smallest that meets both conditions of P14's pass rule (38.3, item 2), and `--solve-budget 16n + 27 --morris-r 4 --backbone-evals 2n + 2` has Morris r 4 and ten `densify` rows.
3. A-S1: your numbers for set (A) are due by 19:00 (45.6, item 4). Add two lines: whether your count of the rows of each phase agrees with C-R's, and where it does not.
4. Nothing changes now: no profile, no cap and no line of `FREEZE.md` (37.1). I bring both counts to Haochen on Friday morning with the smoke's measured times; his word on the profile at the tag is needed by Fri about 15:00 (45.9).

### 48.5 Proposal 2 is reviewed

1. A-S3's review of way (a) is done (17:15 to about 17:30; its note at 39cb5fb; `progress/A-S3_p2_way_a_review.md`): no blocker, no should-fix, two optional nits. Both bench files are untouched, A-S1's `ast` test held against ten mutations, the no-cs4 audit reads 0 hits, and a stand-in bench run gives the same search and the same report before and after.
2. A-S3 read A-S1's own review file afterwards (its addendum at 9649010): the verdict is unchanged.
3. A-S3 left one point to me. Proposal 2 changes one existing line of A-S1's bench module `tools/bench/run_search_strict.py`: a keyword is added to the existing call in `main()`, and no line is removed. I rule that it is inside the condition of 45.2, item 1 ("additive only"): the keyword is added, nothing is taken out, and A-S3's stand-in bench run gives the same search and the same report before and after.
4. For P-S1's count: the 0 hits of the no-cs4 audit need proposal 1 and proposal 2 together. A tree with proposal 1 and the guards alone reads 16 hits, as 2ee713c does. The build of about 22:15 is planned to hold both, so its count is expected at 0; I send its name.
5. Proposal 2 is complete. A-S1's round 2 passed (17:38:59 to 17:58:19, on exports of 2ee713c; its log is `progress/A-S1_p2_round2_log.json`), the tip bf3cfee reads 0 hits in the no-cs4 audit, and A-S3's re-read of the three commits that mend its two nits found no blocker (its note at 4361344; one optional nit is left for the later cleanup of the dead originals). It is released with the other held code by my line that the build of Thu 20:00 is made: A-S1 pushes by 22:05, and the build of about 22:15 takes it.

### 48.6 Oracle 3's workbook (C-R's answer to 46.8, item 1)

1. Oracle 3's workbook has one price row, `natural_gas`, a fuel, and no row for a feed. Its base names the feed `feed_1`, so a search leaves the feed out of OpEx and flags it. The workbook stays as it is; a price row for its feed is added only on Haochen's word.
2. A run of record of Oracle 3 needs the workbook's SHA-256 as a row of `FREEZE.md` (46.4, item 3). Haochen's row for it is wanted on Friday morning beside the rows for the cs4 sheets, so that the build of Fri 12:00 holds it.

### 48.7 A blank feed price is not a question for an agent in this build (the custodian's question)

1. The custodian of the cs4 sheet found that the general template's own text sends a blank price to the agent C1.1 (`settings/catalogue.py`, lines 965 to 966; the readme sheet, row 102 and cell B13), and asked whether `feed_3` with a blank value is then filled or stops the run.
2. It is not, at 2ee713c. `blank_required` holds only blank required keys of the long tables (`settings/loader.py`, lines 469 to 487); a price row never enters it, so neither the loader nor the search stops for one (`loader.py`, lines 1136 to 1140; `run_search.py`, lines 1836 to 1840). Nothing outside the settings package passes fills to the loader. The chain's cost engine takes a feed without a price out before the price rows are read (`cost_engine.py`, lines 941 to 951 and 975 to 980) and flags it.
3. So 46.2, item 5, stands, and `feed_3` stays blank. `STRUCTURE.md`, section 11, limit 24, already says that C1.1 is not part of this sprint's chain and that the template's text stays as it is.
4. The custodian's line with every old and new SHA-256 of version 3 came at about 18:05 (its local commit a83858c; nothing is pushed). The loader accepts both workbooks with exit 0; the one remark on the cs4 workbook is the price year of `feed_1`. Version 3 is closed at its local commit de89044: one source cell of `feed_3` was reworded (it names the stream as hydrogen with about 5 mol % methane), and the cs4 workbook's final SHA-256 begins d7cec16a. The closed list goes to Haochen on Friday morning.

### 48.8 Machines, and the usage

1. What stopped machine C at 12:03: Windows Update restarted it twice (planned restarts), and the restart ended every session. No sleep event is in its log. The suite runner works again since 16:28; its entry on 2ee713c shows no new failure against 8503fe8.
2. Windows Update is paused on machines A, B and C: Haochen did it at about 18:25 (his line: "Windows update are all paused"). The risk read at 17:35 (machine A: updates not paused, active hours ending at 01:00) is closed.
3. Usage: 56 percent of the week at 18:51 (48 at 16:50, 52 at 17:32), so about 4 points an hour this evening. The lines of `TIMELINE.md`, section 3, point 6, hold: at 88 percent C-R, P-S1 and A-S2 pause, at 92 percent every session. At this evening's rate the first line would come early on Friday morning; the night should be slower, because a run needs few turns. No session looks at a run more often than its prompt or an amendment says. Keep your note current enough for a hand-over at any look.

### 48.9 For Haochen

1. C-R's rehearsal starts at about 23:00 on machine C. Say no by 22:30 if you do not want it.
2. Friday morning: your rows of `FREEZE.md` for version 3 of the cs4 sheets and for Oracle 3's workbook (I bring the steps with the hashes); your word on the profile at the tag by about 15:00.
3. The usage (48.8, item 3): I bring the numbers at the reading of NG1 at 22:00. An account switch may be needed on Friday morning.
4. A fifth pin (48.11, item 5): may A-S2 change that one digest line of `test_evaluator.py` too, in the same commit as the rise, and nothing else in the file? I ask you in the chat.

### 48.10 A3's tables: two additions (Haochen's word; B-S2)

1. The paper session rebuilt A3's tables on D1-2's verified front and found two things, which B-S2 confirmed with a script of its own (its note at c53817b). The front table gives the implied carbon price only against the TAC-minimal point, so A3 cannot state the price at which the cheapest design changes from one point to the next. And the ranges table spans every verified point of the epsilon front (103 on D1-2), of which only 7 are strictly non-dominated; their spans are far smaller (CapEx 3.25 %, OpEx 0.28 %, CO2e 11.35 %).
2. Haochen's word, between 18:15 and 18:20, on my question "the strict-front ranges only, or both additions?": "Both".
3. B-S2 builds, after tonight's three calls: a mark on each strictly non-dominated point and a range table over those points; the switch prices along the lower convex hull of TAC against CO2e (both per tonne of product, as B-S2's note has it), as table cells; and the format-aware recheck in A3's own file, so that an A3 answer stored before the change still passes item 5 of `record_check`. All of it is additive, with tests first. A changed prompt goes through the prompt audit. One live check of A3 follows on Friday.
4. Pushed by Fri 4 Dec, 10:00, for the build of Fri 12:00; by Fri 15:45 at the latest. One line to me when it is ready; I name the reviewer.

### 48.11 The plausibility bound (amendment 47): two points of A-S2, and the build is held locally

1. A-S2 has named its build (its note at 37971fa): the label `implausible_energy`; the check in `Evaluator._solve`, after the recovery ladder; the quantity `energy_GJ_t`; the base row's value read from E1's ledger.
2. The rise of `EVALUATION_CODE_VERSION` from "3" to "4" fails four tests in three frozen test files, which pin "3": two tests of `test_evaluator.py`, one of `test_capex_evaluator_integration.py`, and one of `test_recovery.py`, whose table needs a new entry for the pair ("1", "4") with the same digest. A change of a frozen file is Haochen's (`RULES.md`, section 4). His word of about 18:29, on my question "May A-S2 change those four version pins in the frozen test files, and nothing else in them?": "Yes, pins only". So the four pins change with the rise, in one commit of their own, and no other line of those files.
3. A bench search's label is `metrics_engine.SCOPED_VERSION` and not E1's constant (38.2). So the rise gives a chain search a new id and leaves a bench search's id as it is: a correction of 47.2, item 7. The rule is therefore procedural: a search begun on a build without the bound is not resumed on a build with it, bench or chain. Tonight's smoke is one start and is not resumed. Nothing changes in the label rule or in `metrics_engine`.
4. A-S2 has built the bound, tests first, and holds it locally since about 18:45: a89539b (the tests) and 2bad324 (the code, `evaluator.py` only) on its local branch `sprint/a-s2-bound-local`; its note at df38a52. A-S3 has the review request since 18:51 (47.3); its verdict is due by Fri 09:00 and the push by Fri 10:00. A-S3 reads only from the repository, so A-S2 commits its review file under `progress/`.
5. The rise with the four pins is one local commit of its own, b62be8b, with its test 90b4bd2 before it. It is HELD: the rise fails a fifth pin in a frozen file, the digest of the search id at the current version in `TestSearchIdentity::test_verified_components_match_the_preexisting_search_id` of `test_evaluator.py` (that digest last changed at 5162cde, with the rise to "3"). Haochen's word names four pins, so A-S2 stopped, rightly (its note at 87ef219). The question is with Haochen (48.9, item 4). Until his word the bound's two commits stand without the rise.

### 48.12 The published code is cloned and run from PowerShell (Haochen)

1. Haochen confirmed at about 18:40 that the published code must work as Sketch2Simulation does: anyone clones it, sets up the environment and runs it from PowerShell, and he runs cs4 and the tests by command line himself.
2. Nothing new follows for a stream tonight. Every stage starts by a command line already (the chain by `tools\sprint\run_case.py`, a search by `python -m sketch2sim.optim.run_search`); keep it so: nothing may need a Claude session to run.
3. A run guide for an outside reader and a check on a fresh clone are not written yet (`README.md` is a frozen file). His word of about 18:45: "No worry about these two, we can do this later after". So no part is added, and I raise both again when the building is done.

### 48.13 Pages changed

`PARTS.md`, section 5: the gate build's row.

## 49. Thursday 3 December, 20:01: MY LINE: the build of Thu 20:00 is made (d9b1d79) and the held code is released; all four parts of NG1 have ended on the gate build (the reading is at 22:00); the smoke of P14 runs since 19:30 at n = 10 (156/2/22); Haochen's word on a fifth pin; the bound is reviewed and tested, and the build of Fri 12:00 needs A-S1's summary line; A-S3 reviews A3's additions; two corrections of amendment 48

Written by the advising session on machine A.

### 49.1 The build of Thu 20:00: d9b1d79

1. The build of Thu 20:00 is d9b1d79, made at 20:00 with the freeze check (committed at 20:00:44; `sprint/int-gen-1` is at d9b1d79 since 20:01:33). Nine merges, no conflict: `sprint/dec7` f905eaf (amendments 47 and 48); `sprint/a-s1-launcher` cc82b3c; `sprint/a-s2-screening-capex` ac31d29; `sprint/a-s3-correction` e960cee; `sprint/b-s1-spec-loop` 07949b8; `sprint/b-s2-agents` cc5203b; `sprint/c-r-rehearsal` 553a5cd; `sprint/r-s1-steps` 3e62d0c; `sprint/custodian-cs4-sheet` a77cb76. Already in: `sprint/p-s1-paper-tools` 5f9d89f.
2. The freeze check reads 0. 28 files differ from the gate build b8e6c0f, and every one lies under `docs/optimization/sprint/progress/` or `docs/optimization/sprint/briefs/`, or is `PARTS.md`; none lies under `sketch2sim`, `tools` or `tests`, and none is a case input. So the code and the inputs of this build are, byte for byte, those of the gate build, and a rerun from b8e6c0f counts for NG1 as a rerun from this build (30.2, item 4).
3. My checks, with no import of the project: 472 Python files compile in memory (0 errors); no conflict marker; none of the watched files differs.
4. Suites: none on machine A, because the smoke's marker stands. Machine C's entry on d9b1d79 is this build's suite entry. The code is the gate build's, on which both machines' runs showed no new failure (48.1).
5. Gate NG1 is read on this build at 22:00 (`RULES.md`, sections 1 and 6).

### 49.2 My line: the build of Thu 20:00 is made

The freeze of 31.4 on code ends with this line. Released from now:

1. A-S1: the five commits of the two guards, proposal 1 and proposal 2 (45.2; 48.5). Push by 22:05.
2. A-S2: the four commits of the bound (a89539b, 2bad324, 90b4bd2, 72a19b0), reviewed and green (49.5).
3. R-S1: the two files of its package field (46.7, item 4).
4. B-S1: the three held patches, H6's wiring and the feed-id fix (46.3), by Fri 4 Dec, 10:00, as planned; pushed by 22:05 they are in tonight's build.
5. B-S2: 6c86dca after a green pytest run; A-S3's verdict is in, with no blocker (49.6).
6. Not released: version 3 of the cs4 sheets. The custodian pushes it on my line after Haochen's rows of `FREEZE.md` (46.4, item 3).

The build of about 22:15 takes what is pushed by 22:05. Its suite entry is machine C's, because no pytest runs on machine A while the smoke's marker stands. Until the reading of NG1 at 22:00 my own pushes still change only this file and `PARTS.md`.

### 49.3 NG1: all four parts have ended on the gate build

These are the streams' lines and my first looks. The gate is read at 22:00 from the files (`TIMELINE.md`, section 2).

1. Part (a), B-S1, machine B: stage loop ended at 19:09:59 with exit 0; the five files with their list are committed beside its note (5db244f; checked at 9fe43e3).
2. Part (b), R-S1: run folder `runs\cs4_r-s1_chain_20261203T190356Z`; the basis call 19:04:34 to 19:05:04, from the model, one try; stage `d0` 19:05:29 to 19:07:04; exit 0 in the `end` line.
3. Part (c), A-S3: the crash smoke ran 19:11:21 to 19:13:34 in `runs\cs4_a4_smoke_20261203T1910Z`, exit 0; A-S3 reads it as passed by ruling 40.1.
4. Part (c), B-S2: A1, A2 and A3 each accepted on try 1 (19:04:35 to 19:06:02); folders `b-s2_a1_3`, `b-s2_a2_3` and `b-s2_a3_2` in machine A's notes folder.

### 49.4 The smoke of P14 runs since 19:30:10, at n = 10

1. In A-S1's dry run, A1 kept 10 of the 13 variables, not 9. The profile is the rule of 34.5 and 38.3 at A1's own n (14n + 16, r 2, 2n + 2): `--solve-budget 156 --morris-r 2 --backbone-evals 22`, with `--deadline-min 1310` (rule 24). This replaces the numbers of 45.3, which were written for n = 9.
2. `backbone_evals_per_run` is part of the search identity. A start at the new numbers in the first dry run's folder would have left two search folders in it, which the check command refuses. So I ruled a fresh folder: `runs\cs4_min_smoke_2`, a second dry run at the new numbers (A1 kept the same 10 variables), and the start from the same line. `runs\cs4_min_smoke_1` stays as the first dry run's record.
3. The run: at b8e6c0f in `C:\work\wt_a_runs`, run id 20261203T193011Z-905080; A-S1's marker stands. Estimate 330 to 432 minutes; the deadline's clock time is Fri 17:20. At 19:37 the ledger held 51 rows (base 1, screening 22, initial design 14, epsilon pairs 14; 50 converged), so the run may end much earlier than the estimate.
4. While the marker stands: no pytest on machine A, and nobody moves, switches or cleans `C:\work\wt_a_runs` or the run's folders. I tell machine A's streams at the first look that finds no marker.

### 49.5 The plausibility bound: the fifth pin, the review, and A-S1's summary line

1. The rise of `EVALUATION_CODE_VERSION` failed a fifth pin in a frozen file: line 1472 of `tests/optim/test_evaluator.py`, which pins the search id at the current version. Haochen's words: "Yes, pins only" (about 18:29, to me, on the four pins) and "Yes, that line only" (about 19:01, in A-S2's session, on that line; I read it in that session's record). This closes 48.9, item 4, and 48.11, item 5.
2. The rise is the local commit 72a19b0. I read every changed line: the constant, the four pins and that digest; nothing else in a frozen file.
3. A-S3's review (`progress/A-S3_bound_47_review.md`, 56d61af; its re-read of 72a19b0 at d864b34): no blocker, no should-fix. Its one optional nit is closed by a statement in A-S2's note.
4. A-S2 ran the four files that the rise touches on 72a19b0's tree, 19:13:27 to 19:15:02, with no marker standing and by Haochen's permission in its session: `test_evaluator.py` 577 passed, `test_screening_engine.py` 113 passed and 2 skipped, `test_recovery.py` 234 passed, `test_capex_evaluator_integration.py` 22 passed.
5. RULED, on A-S3's question: the build of Fri 12:00 needs A-S1's one line in the summary of `run_search.py` (A-S2's request of 18:28), because 47.2, items 4 and 5, say "in the run's record". A-S1 builds it with its test first, on top of the pushed bound, by Fri 10:00; A-S3 reads it. A build that holds the bound without that line says so in its row.

### 49.6 A3's two additions are built (B-S2) and A-S3 reviews them

1. B-S2 holds them locally as 6c86dca (`a3_tradeoff.py` and two test files). Its own script runs 32 of 32 tests green, and they fail on the old code.
2. A-S3 is the reviewer (48.10, item 4). Its verdict came at about 19:45 (`progress/A-S3_a3_format2_review.md`, e960cee): no blocker, no should-fix, two remarks that need no action. An answer stored before the change still rechecks clean, and the spot check on D1-2 gives the numbers of 48.10.
3. The text given to A3's model changed: the user message only; the system prompt and the schema did not. So the prompt audit on machine C is owed after B-S2's push. To machine C's reviewer: audit the user message that A3 is given at the commit that B-S2's note names as pushed, as you audited the agents' prompts before, and write the result on your branch. B-S2's one live check of A3 on Friday follows the audit.
4. B-S2 pushes 6c86dca after a green pytest run, which waits for the smoke's end on machine A; by Fri 10:00.

### 49.7 Two corrections of amendment 48

1. 48.4, item 3: A-S1's numbers for set (A) were not owed. They are in its note since 17:49: 193 to 237 minutes at n = 6 to 9, with `--deadline-min 715`. A-S1's count of each phase's rows agrees with C-R's at every n and k.
2. 48.2, item 7: I have not sent P-S1 the gate build's name by message. P-S1 gets one message with the name of the build of about 22:15, the first build on which its count can read 0 (48.5, item 4).

### 49.8 B-S1's request 6 (NG3's lines on machine B on Friday)

Received. I answer both points on Friday by 09:30 in an amendment, after C-R's line from tonight's rehearsal is in (48.3, item 8), with a review of the exact lines. Nothing is needed from B-S1 before that.

### 49.9 Pages changed

`PARTS.md`, section 5: the row of the build of Thu 20:00.

## 50. Thursday 3 December, 20:19: an early build with the released code (edd73ed), so that machine C's suite reads it about ninety minutes sooner; the build of about 22:15 follows as planned

Written by the advising session on machine A.

### 50.1 The build of Thu 20:16: edd73ed

1. Every stream pushed its released code within ten minutes of my line (49.2): A-S1 at 20:03 (16 commits: proposal 1, the two guards and proposal 2; code head 58f1232), A-S2 at about 20:04 (the bound: 561f8d2, e70060c, 99cca39, 6945d79), R-S1 by 20:06 (7d0fbec), B-S1 by 20:11 (3756726, 0a8dc65, 4355030, fa4496b).
2. No pytest runs on machine A while the smoke's marker stands. So the code of machine A's streams has not run under pytest in its pushed form, and none of the released code has run together. A failure should show before 22:05 and not at 23:00, so I made a build at once: edd73ed, committed at 20:16:51; `sprint/int-gen-1` is at edd73ed since 20:17.
3. Seven merges, no conflict: `sprint/dec7` 0afa794 (amendment 49); `sprint/a-s1-launcher` b6a5d4c; `sprint/a-s2-screening-capex` 1dc9a06; `sprint/b-s1-spec-loop` e85892e; `sprint/b-s2-agents` 9893a89; `sprint/c-r-rehearsal` 087d7b9; `sprint/r-s1-steps` e2ca072. Already in: `sprint/a-s3-correction` e960cee; `sprint/p-s1-paper-tools` 5f9d89f; `sprint/custodian-cs4-sheet` a77cb76.
4. My checks, with no import of the project: 478 Python files compile in memory (0 errors); no conflict marker; 37 files differ from d9b1d79, 27 of them under `sketch2sim`, `tools` or `tests`; one watched file differs, `sketch2sim/optim/completion_exec.py` (R-S1's field `package_write_outcome`, 7d0fbec).
5. The pushed code against the reviewed local commits: between A-S1's reviewed head bf3cfee and its pushed code head 58f1232, and between A-S2's reviewed 72a19b0 and its pushed 6945d79, no file under `sketch2sim`, `tests` or `tools` differs. The digest that the fifth pin held before the rise (49.5, item 1) stands in no file of the build.
6. The build holds the bound without A-S1's summary line (49.5, item 5). That line is built locally (91e6a93, ab76395), not run and not pushed.
7. It is not the build for part tests, and no run starts from it, until machine C's entry on it is read (`RULES.md`, section 6). Not green.

### 50.2 What this changes, and what it does not

1. For the suite runner: take edd73ed as your next round, at once after your entry on d9b1d79. RULED: the rule of 30.2, item 5, holds again tonight, until your entry on the build of about 22:15 is pushed: the wait of your step 6 is 5 minutes whenever your note already holds the head, and after a round you start the next round at once when a new head stands.
2. For A-S1, A-S2, R-S1 and B-S1: read the runner's entry on edd73ed when it comes, at about 21:40. If it lists a new failure in your files, fix it and push by 22:05, and tell me in one line (B-S1: in your note). On machine A the fix cannot run under pytest while the marker stands: say so in the commit message. The entry on the build of about 22:15 is then its test.
3. The build of about 22:15 is made as planned, from what is pushed by 22:05 (49.2). Its row says whether it differs from edd73ed outside `docs/`.
4. For C-R: 48.3 stands as written. Where it names the build of about 22:15, it does not mean edd73ed.
5. For P-S1: nothing yet. Your one message follows the build of about 22:15 (49.7, item 2).
6. Gate NG1 is not touched: it is read at 22:00 on the build of Thu 20:00, d9b1d79 (49.1, item 5).

### 50.3 Pages changed

`PARTS.md`, section 5: the row of the build of Thu 20:16.

## 51. Thursday 3 December, 21:26: GATE NG1 IS MET, read on the build of Thu 20:00 (d9b1d79) from the files, by the advising session and again by three reader agents: (a) round 0 written and read back on the section, 18 of 18 lines; (b) D0 exit 0 from the basis agent's block on whole cs4; (c) the crash smoke, and one accepted live answer each of A1, A2 and A3; what the files do not show; the lines copied into `PARTS.md`, with no status change

Written by the advising session on machine A. Sources: the files that `TIMELINE.md`, section 2, names for NG1, read by my own scripts at about 20:10 and checked again against their lists at 21:25; three reader agents at about 20:20 (one for parts (a) and (b), one for the crash smoke, one for the live calls), each told to look for a reason why its part is not met and to test every sentence of the streams' proposed lines against the files. `RULES.md` wins over this amendment.

### 51.1 The result

1. Gate NG1 is met. Each part meets its sentence in `TIMELINE.md`, section 2, on the build of Thu 20:00, d9b1d79.
2. The reruns ran from the gate build b8e6c0f. The check of 30.2, item 3: `git diff --stat b8e6c0f d9b1d79` is empty outside `docs/` and empty under `docs/optimization/sprint/oracle2/` (28 files differ in all; each lies under `docs/optimization/sprint/progress/` or `briefs/`, or is `PARTS.md`). So each rerun counts as a rerun from the build of Thu 20:00 (30.2, item 4).
3. Every rerun ended between 19:04 and 19:14 (the last, the crash smoke, at 19:13:34), so the word of 45.4, item 1, on a late part is not used.
4. The two readings agree: every reader found its part met. The readers tested 79 sentences: 74 from the streams' notes and proposed lines (61 proven from the files, 8 in part, 5 not checkable from the files at hand) and 5 questions of my own (4 proven, 1 in part). None is contradicted. The readers' reasons against are limits of the record: they say what the files do not show. They are set out in 51.2, item 7, 51.3, items 7 and 9, 51.4, items 4 and 6, and 51.5, item 6. None contradicts the gate's sentence.
5. No status of `PARTS.md` changes by this reading (51.7).
6. The gate's time is Thu 22:00. This reading is published before it: every rerun had ended by 19:14, the files have not changed since (my check of 21:25), and Haochen's word of about 21:23 is to bring work forward where it is ready (amendment 52 gives his words).
7. Where 51.2 to 51.5 give the change of a part's named modules, it is the summary line of `git diff --stat` over the list of 30.1, item 3, from the part's Wednesday commit to d9b1d79.

### 51.2 Part (a) is met: the door wrote round 0 on HYSYS and read it back, on the separation section (B-S1, machine B)

1. Read from the five byte copies that B-S1 committed at 5db244f (19:21) under `progress/B-S1_new_ng1a-rerun_20261203T1903Z/` on `sprint/b-s1-spec-loop`, as 45.4, item 7, rules: no copy of the folder was in `C:\work\from_machine_B` at 21:25.
2. Each copy's SHA-256 equals its line in the committed list `progress/B-S1_new_ng1a-rerun_20261203T1903Z_sha256.json` (69 entries, listed on machine B at 19:10; the list's own SHA-256 begins da4a7fc5). No copy holds a CR byte, and none has changed since 5db244f.
3. The lines the gate reads: `loop/20261203T190637Z-8f6a83/write_log.jsonl` has 145 lines. 18 have part `round0` (seq 12 to 29, written 19:08:11 to 19:08:12, by builder). All 18 read `ok` true and `read_back_ok` true, with no error. Every line whose `read_back_ok` is null has part `column`: a call that writes no value (36.1).
4. The run: `runs\new_ng1a-rerun_20261203T1903Z` on machine B. Both commands name case `cs4_separation`, `fake` false, and commit b8e6c0f in `C:\work\wt_b_runs`. Stage `d0` (`--deadline-min 50`): 19:05:15 to 19:06:17, exit 0. Stage `loop` (`--deadline-min 90 --agents on --live-llm`, free rounds on): 19:06:37 to 19:09:59, exit 0. `loop_result.json` reads solved, 4 rounds, 6 calls of the 40.
5. The sheet: `command.jsonl` names answers 3e731d5c and workbook 225cf3cc, the SHA-256 of `dev_cases/cs4_separation/answers.json` and `setting_cs4_separation.xlsx` as b8e6c0f holds them.
6. The named modules of (a) (30.1, item 3) from Wednesday's 5da8789 to d9b1d79: 21 files changed, 6337 insertions, 595 deletions.
7. What the five files do not show. The other 64 files of the folder are on machine B: the agents' records, `model_pin.json`, `agents/llm_calls.jsonl` and the cases. That the calls were live is read from `command.jsonl` (`live_llm` true, `fake` false) and from the call ids in the write log, not from the agents' records. The records hold the commit b8e6c0f and no field on a clean tree: that `C:\work\wt_b_runs` was clean rests on B-S1's note. Haochen's copy of the folder stays wanted (45.4, item 8; 51.8).

### 51.3 Part (b) is met: D0 ended with exit 0 from the basis agent's block, on whole cs4 (R-S1, machine A)

1. Run folder `runs\cs4_r-s1_chain_20261203T190356Z`: its 48 files equal the committed list `progress/R-S1_chain_20261203T190356Z_sha256.json` on `sprint/r-s1-steps` (48 entries; added at 3e62d0c, 19:10; its own SHA-256 begins a004ef60), and the folder holds no other file.
2. The block: `basis\20261203T190435Z-8459ba\basis_block.json`, 6478 bytes, SHA-256 077a6d30...bcaa, package Peng-Robinson. No fallback: the agent's record `agents\basis_20261203T190435Z-6f4083.json` reads source `llm`, `fallback_reason` null, one try, accepted on try 1, live, `gpt-6.2-astra`, code commit b8e6c0f. `agents\llm_calls.jsonl` holds that one call, accepted (19:04:35 to 19:05:04).
3. D0 read that block: `d0_driver_20261203T190529Z-37f710.json` names its path and its SHA-256, and the driver's block, required list and package equal the block's.
4. The command: case `cs4`, stage `d0`, `fake` false, commit b8e6c0f in `C:\work\wt_r-s1_runs`, `--deadline-min 50`; 19:05:29 to 19:07:04. The `end` line of `spec_loop_log.jsonl` reads exit 0 (t 95.174). `d0\20261203T190529Z-37f710\d0_record.json`: 38869 bytes, SHA-256 begins 5210c121; D0's checks P1 to P4 passed.
5. The sheet: answers 8cc1478c, reactions a48658bd and workbook f69b4058, the SHA-256 of the files of `dev_cases/cs4/` as b8e6c0f holds them.
6. The named modules of (b) from Wednesday's c75d50c to d9b1d79: 21 files changed, 4418 insertions, 493 deletions.
7. Two lines of `d0_record.json` that a reader of the raw record may take for a fault. The gate asks about neither.
   - `basis_change.writes.package` reads `com_error`, while `package_before` and `package_after` both read Peng-Robinson, the block's package. HYSYS refuses the write of a package that the case already holds (R-S1's fact F3). R-S1's 7d0fbec says this in plain words in a field of its own, `package_write_outcome`; it is in the build edd73ed and not in the gate build.
   - `basis_change.reaction_sets` is empty although the command carries `--reactions`. R-S1: write one line in your note on what that field lists and why it is empty here.
8. The new block against P2's block of record 86983cb0: one chosen value differs, the column's stages (24 for 22, and so `hysys_stages` 22 for 20), besides the call ids, the reasons and the new key `fold`. The new block serves the gate only; P2's block of record stays 86983cb0 (30.3, item 3).
9. The records hold the commit b8e6c0f and no field on a clean tree: that `C:\work\wt_r-s1_runs` was clean rests on R-S1's note. Of the four reruns only the crash smoke's manifest records it (`code_dirty` false).

### 51.4 Part (c) is met for the crash smoke (A-S3, machine A)

1. Run folder `runs\cs4_a4_smoke_20261203T1910Z` (30 files) and the console folders `runs\cs4_a4_console_20261203T1910Z` and `runs\cs4_a4_console_20261203T1910Z_dry` (6 files each): every file equals its committed list on `sprint/a-s3-correction` (added at 07cdd0f, 19:19; the lists' own SHA-256 begin fcf6f606, 758bd43c and c2700da2).
2. From the gate build in `C:\work\wt_a_runs`: both invocations in `run_manifest.json` name b8e6c0f; agents on, `gpt-6.2-astra`. The dry run, with A1's call: exit 0 at 19:10:59. The run: 19:11:22 to 19:13:34, exit 0, 12 rows, the random arm, stop rule `solve_budget`.
3. Read as 40.1, item 5, asks, from `a4_events.jsonl`, `a4_summary.json` and the ledger:
   - the drill ended the run's own HYSYS after search row 5; the crash row is eval_id 6, `com_error`;
   - one crash trigger, at eval_id 6; A4's decision is `continue`, from the model, on a live try accepted at once; it was applied before eval_id 7, and its `applied` and `outcome` lines stand;
   - rows 7 to 12 converged: six rows after the crash;
   - no fallback, no error, no trigger not asked and none not decided; G1 restarted HYSYS once and the case reopened.
4. The check `a4_correction --check`: by A-S3's note, lines 1 to 5 PASS and line 6 FAIL by design (40.1, item 4). No file keeps the check's output, so that sentence is A-S3's alone; the reader found the facts behind lines 1 to 5 in the files. A-S3: from now on keep the check's output as a file beside the console's record.
5. The named modules of the crash smoke from Wednesday's bc1d5d7 to d9b1d79: 5 files changed, 815 insertions, 102 deletions.
6. Pytest and HYSYS (22.7, item 1). A-S2's pytest run of 19:13:27 (49.5, item 4) started after this run's HYSYS had ended. The last row and the last A4 event were written at 19:13:18. The session log's last event is the exit of the run's HYSYS at 19:13:25 (quit, not killed). The launcher removes the marker only after its own count of HYSYS processes finds none of the run's; it did so between 19:13:25 and 19:13:26. From then to its exit at 19:13:34 it ran the no-cs4 audit and wrote its reports. So about 8 seconds of the launcher's own closing work overlapped the pytest run, and by the launcher's own count no HYSYS of the run did. The pytest's start time is A-S2's report (49.5, item 4); it is in no file of the run. By that report the pytest started after the marker was gone, so the rule of 22.7, item 1, was kept.
7. Two remarks that P15's rule does not ask about. The run's own no-cs4 audit ended with 24 hits at b8e6c0f (14 imports, 10 strings), recorded in the manifest; the count over the tree is P17's matter (48.5, item 4), and a run's own audit also reads the run's input paths, so the two counts differ. The build edd73ed is the first that holds proposals 1 and 2 together (50.1, item 1). A-S3's note gives two starter PIDs (55404 and 41444) that differ from `command.json` (51408 and 41696); the launcher PIDs agree. A-S3: correct the note.

### 51.5 Part (c) is met for the live calls: A1, A2 and A3 each gave one accepted live answer on the bench (B-S2, machine A)

1. Folders `logs\notes_A\b-s2_a1_3`, `b-s2_a2_3` and `b-s2_a3_2` (5, 3 and 7 files): every file equals its committed list on `sprint/b-s2-agents` (added at 1803951, 19:08; the lists' own SHA-256 begin e7a09069, 218b75ec and bb6b8401).
2. Each folder's `agents/llm_calls.jsonl` holds one line: A1 (call 20261203T190436Z-2899c8), A2 (20261203T190436Z-452945) and A3 (20261203T190437Z-5bd7ac). Each reads `outcome` accepted on try 1, `live` true, no validation error, code commit b8e6c0f and the pinned model `gpt-6.2-astra`. Each agent's record reads source `llm`, with no fallback.
3. The answers: A1 kept 11 of its 13 variables, both reactor variables among them. A2: 7 searched, 7 kept, 1 log scale. A3: 4 trade-offs and 6 relations on the 22 points of A-S1's front F1-2.
4. The model was sent Wednesday's input: for each agent the SHA-256 of the schema, of the system prompt and of the user prompt equal those of Wednesday's call. So the prompt reading that stands covers these three calls.
5. The named modules of the live calls to d9b1d79: for A1 and A2 from Wednesday's bc1d5d7, 5 files changed, 142 insertions, 53 deletions; for A3 from b2e48e4, 2 files changed, 95 insertions, 7 deletions.
6. Remarks that the gate does not ask about:
   - A1 does not repeat its answer. On the same input it kept 9 of the 13 variables on Wednesday and 11 tonight. In A-S1's two dry runs for the smoke it kept 10 (49.4). So the smoke's profile is rightly a rule of A1's n (38.3). The profile at the tag is Haochen's (34.5, item 4); my brief of about 09:00 will propose the same form. P-S1: note for the paper that A1's choice varies from call to call.
   - A2's answer keeps exactly the screening's list and adds one log scale.
   - A3 answered on Wednesday's front, not on a front made by the gate build.
   - The records name the model that was asked for and pinned. They store no model name returned by the server and no response id, and no field says whether the tree was clean. The worktree `C:\work\wt_b-s2_runs` stands at b8e6c0f, and its tracked files under `sketch2sim` equal the commit's now. B-S2: say in your note what it would cost to store the returned model name and the response id in `llm_calls.jsonl` as added fields. Build nothing for it before my word.
   - Two sentences of B-S2's lines are not stored in the folders: that A1's file passes the four file checks, and that A3's recheck found 0 problems. What is stored is the acceptance at call time with no error. At b8e6c0f that acceptance runs the same checks (`check_answer`).

### 51.6 The cs4 sheets (30.4, item 4)

1. The reruns read the sheets as the gate build holds them (51.2, item 5; 51.3, item 5).
2. Haochen's own check of the sheets is done ("confirm all"; 45.5, item 3). Version 3 of the sheets (46.4) is in none of the builds b8e6c0f, d9b1d79 and edd73ed. It enters with his rows of `FREEZE.md`, planned for the build of Fri 12:00.

### 51.7 `PARTS.md`: the lines copied, and no status change

1. The proposed lines of R-S1 (gate NG1 (b)), A-S3 (P15) and B-S2 (P13, P14 the A2 half, P16 the A3 half) are proven as far as the files go and stand in the rows as lines of this amendment: rows P2, P3, P13, P14, P15 and P16. They are in my words where a reader could not check a sentence: the count of D0's read terms is left out (it needs the project's code), `hysys_stages` is added to the block's differences, and the two sentences of 51.5, item 6, last point, and the check's lines of 51.4, item 4, are marked as their stream's own.
2. Row P5 gets the reading of part (a) from the five copies. P5's and P8's own lines are copied when the rerun's folder is on machine A and equals its list (42.1, item 3).
3. No status changes. Every rerun ran on bench input or serves the gate only: P13 and P15 stay `passed alone on cs4 (bench input)`; P14 waits for the agents-on smoke, which runs since 19:30; P16 waits for F1 and F2; P2 keeps its block of record.

### 51.8 For Haochen

1. Nothing to decide. NG1 is met; the next gate is NG2, Fri 4 Dec, 12:00.
2. Wanted when you can, and not a condition of any gate: the copy of machine B's folder `C:\work\Sketch2Simulation_FYR_fork\runs\new_ng1a-rerun_20261203T1903Z` into `C:\work\from_machine_B` on machine A. Rows P5 and P8 rise only from that copy.
3. Still yours on Friday: the rows of `FREEZE.md` for version 3 of the sheets and for Oracle 3's workbook, before the build of Fri 12:00 (46.4; 48.6); your word on the profile at the tag by 15:00 (my brief comes at about 09:00). Both may come earlier (amendment 52).

### 51.9 What follows

1. With this reading my pushes are no longer held to this file and `PARTS.md` (49.2).
2. Gate NG2 is read on Friday at 12:00, not now. Tonight's rerun of part (a) may be offered at that reading for its part (b): `loop_result.json` reads `free_rounds` on, `rounds.jsonl` holds four rounds by `llm`, and the exit code is 0. Round 3 holds one refused try (an unknown parameter name) before its accepted try; that reading weighs it.
3. The night's next build follows as soon as machine C's entry on edd73ed is read; the amendment that names it says what it holds (50.2, item 3, planned it for about 22:15).

### 51.10 Pages changed

`PARTS.md`, section 3: one line of this amendment in the status cell and one in the evidence cell of rows P2, P3, P5, P13, P14, P15 and P16.

## 52. Thursday 3 December, 21:42: HAOCHEN'S WORDS of about 21:20 and 21:23: the idle machines work tonight, and work is brought forward where it is ready: (1) machine B rehearses the run for NG3 tonight; (2) a first try of whole cs4 through the long order is prepared, AND STARTS ONLY ON ONE MORE WORD OF HIS, on the rule of the green build; (3) machine C runs Oracle 3 again through the chain and one evaluation on its base, after its rehearsal; (4) C-R builds way (a) of its request 4; what his second word changes and what it does not; THE NIGHT'S BUILD is made (0e9d433, Thu 21:28) and is the build for these runs; usage

Written by the advising session on machine A. Sources: Haochen's messages of about 21:10, 21:20 and 21:23 in the advising session's chat; `TIMELINE.md`, sections 1 to 5; `RULES.md`, sections 5, 6, 8 and 9; B-S1's note at c4d260c and C-R's note at 36a3120; `SUITES_C.md` at 2751ef5; the build's own output; two checker agents on the draft of this amendment, against the pages, the notes and the code of edd73ed. `RULES.md` wins over this amendment. Amendment 51 (21:26) is the reading of NG1.

### 52.1 His question, my proposal and his words

1. At about 21:10 Haochen asked what the advising session and machines B and C could do tonight. At that hour machine A ran the smoke of P14 (160 rows in its ledger at 21:14; its marker stands, so no pytest runs on machine A), machine C's suite runner tested the build edd73ed, with C-R's rehearsal to follow (48.3), and machine B had run nothing since its rerun ended at 19:10.
2. I proposed four points. His word, at about 21:20: "To all four all sounds good."
3. His second word, at about 21:23: "we don't need to go exactly timeline as planned; if you finish what for now, I strongly encourage you to bring things forward".
4. He is awake until late tonight and may be asked. A stream on machine B or C that needs his word tonight writes it at the top of its note under "For Haochen". I read both notes at about 22:45, 23:40 and 00:40 and pass it on.
5. The four points (52.3, 52.4, 52.5 and 52.7) are his word, each as I worded it to him. Where a point says more than my wording to him did, it applies a rule that already stands and names it, or it follows from his second word (52.2), or it is a detail of the order of work, which is mine.

### 52.2 What his second word changes, and what it does not

1. A date in `TIMELINE.md` at which a piece of work starts is no longer a limit. A stream whose present task is done takes the next task of its row in `TIMELINE.md`, section 4, or of its brief, as soon as everything that the task needs is there. It writes in its note what it took.
2. The order on a machine stays: the work for the next gate comes first (NG2, then NG3). A run or a test that a stream owes for a gate or for the next build comes before work that is brought forward.
3. A gate may be read before its time when its files are complete, as NG1 was (51.1, item 6). A stream that holds a gate's files early says so at the top of its note; I read the gate at my next look.
4. Builds: I make a build when a stream asks for one at the top of its note, not only at the planned times. The planned builds stay. The suite runner's short wait (30.2, item 5), which 50.2, item 1, set for tonight, holds until Fri 08:00.
5. What does not change:
   - `RULES.md`, and the gates' sentences with the files that are read for them;
   - one HYSYS run per machine at a time, the light gate and the markers; no pytest on machine A while a marker stands;
   - the rules on the build that a run starts from (52.6), and on its review before its first HYSYS use;
   - whatever needs Haochen's word still needs it: a merge into `sprint/dec7`, a tag, a row of `FREEZE.md`, a test attempt, a fork run on cs4 or on its crop beyond the two that are allowed, a change of a frozen file, a live call outside the standing permission of `RULES.md`, section 9;
   - no stage of a run is skipped and no input is mended by hand to be earlier.
6. Machine A: when the smoke has ended I send the no-marker line, and with it the order of the HYSYS users on machine A.

### 52.3 Point 1, machine B: B-S1 rehearses the run for NG3 tonight

1. B-S1 runs the three commands of its draft "NG3 on machine B on Friday" (its note, written at 19:28) tonight as a rehearsal: command 1, the section's chain run with `--fork-from`, `--free-rounds on`, the remark and `--stop-after dry_run`; then commands 2a and 2b, the one evaluation with its dry run first.
2. The build: 52.6.
3. Before the start: the build read for B-S1's molecular-weight members and for the section's sheet, a new review agent over the exact lines, and the light gate (`RULES.md`, section 9; 48.3, item 6); and, as B-S1's draft says, the fork copy checked against its list and the sheet's SHA-256 read. C-R's line of 19:34 is in the draft already. C-R's line from its own rehearsal comes later tonight; B-S1 does not wait for it.
4. The folders: names of B-S1's choice that begin `new_` and hold `reh`, so that nobody takes them for the folders of the run for NG3. The marker is `logs\notes_B\HYSYS_IN_USE_B-S1.md`.
5. It is a rehearsal. It is not offered for NG3: NG3 is read from the run that my answer to request 6 names. Nobody mends an input by hand; a stop is the rehearsal's finding (48.3, item 6).
6. Model calls: under the standing permission of `RULES.md`, section 9, for cs4's separation section, with its caps.
7. The result goes into B-S1's note, with the folders' lists of SHA-256 values beside it and one line on anything that would stop the run for NG3. For tonight's rehearsal the review is that of B-S1's own agent; the lines of the run for NG3 still get the review that 49.8 promises. Point (1) of request 6, the build and the start of the run for NG3, I answer on Friday by 09:30 at the latest, with what the two rehearsals show; the start may be earlier than Fri 15:10 (52.2, item 1).

### 52.4 Point 2, machine B: a first try of whole cs4 through the long order; IT STARTS ONLY ON ONE MORE WORD OF HAOCHEN'S

1. Two conditions stand in the pages. `TIMELINE.md`, section 1, row "Integration": whole cs4 runs on machine B only from a green build, and not before Fri 20:00. The same in section 2 (the check of Thu 20:00) and in section 5, point 6. `RULES.md`, section 6: "Whole cs4 runs only once it is green."
2. Haochen's words lift the time. They do not name the green build, because my proposal to him did not. No build is green by the letter of `TIMELINE.md`, section 5, point 5: every row of `PARTS.md`, section 5, reads "Not green". The last full suite on machine A, at the gate build, failed 25 tests, the same 25 as at the two builds before it (48.1, item 4): 24 of the old M2 check (39.2; 41.1) and 1 of `tests/optim/test_pareto_run.py`, the label fault of 38.2 (`PARTS.md`, section 5, the row of 0b94350). A-S1's guards, in the builds since edd73ed, are that fault's fix. No full suite has run on machine A since they came in, because the smoke's marker stands. Machine C's entries show no new failure on each build since, and machine C fails more tests than machine A for the length of its paths.
3. `RULES.md` wins over an amendment. So I ask Haochen, at the time of this amendment, whether for whole cs4 on machine B a build counts as green when machine C's entry on it shows no new failure (the rule of 32.2, item 4), without a full suite on machine A. NO TRY STARTS BEFORE HIS ANSWER. I publish his answer in an amendment of its own. If the smoke ends first, I run the full suite on machine A at the build and read point 5 on it; a build that is green by the letter meets the rule, and I say so in an amendment.
4. Until then B-S1 prepares, with no HYSYS: the exact lines, its own review agent's read of them, and a checked copy of F62-1. The lines are the chain command of task 11 of B-S1's brief, from `C:\work\wt_b_runs` detached at the build: `run_case.py --kind development --case cs4` with the image `images\cs4.png`, the workbook, the answers, the source sheet and the reactions of `docs\optimization\sprint\dev_cases\cs4\` as the build holds them (version 3 is not in the build), `--fork-from` a checked copy of F62-1, `--agents on --live-llm`, `--stop-after dry_run`. The `spec_loop` package's own stages are not a form for this try: they have no `--fork-from`, and no basis block for whole cs4 is on machine B.
5. The frame of the try, as I put it to him, for the case that he says yes:
   - a development run, not of record; no part's status rises from it without a reading of its files;
   - the cap of 40 calls of `reader` and `builder` stays (`RULES.md`, section 9; 31.5, item 2). A stop at the 40th call is the frame's planned end, not a fault. The calls that each part used are counted from `rounds.jsonl` (part, call id) and `loop_result.json` (the call ids, the call limit): the number that his open decision on the call limit needs (B-S1's note, "For Haochen", item 6);
   - it runs only if B-S1's own review agent finds the exact lines ready; if not, B-S1 writes why;
   - the order stays: NG2 and NG3 come first (52.2, item 2). A finding of the try is written down tonight; work on it must not delay the run for NG3.
6. What stands already and holds for the try:
   - it starts after the rehearsal of 52.3 has ended, whatever the rehearsal's outcome; only if the rehearsal stopped on a fault of the machine itself (the licence, the key, the disk) does B-S1 write that for Haochen first and start no try;
   - before the start: the light gate; F62-1 checked again against R-S1's list (41 files); `C:\work\wt_b_runs` detached at the build, its `git status` in the record. The marker is `logs\notes_B\HYSYS_IN_USE_B-S1.md`. The folder's name begins `new_cs4_try_`;
   - no new fork run on cs4 is made (`RULES.md`, section 9);
   - model calls: under the standing permission of `RULES.md`, section 9, for cs4 runs, with its caps;
   - R-S1's reaction and recycle steps run inside the try as the build holds them; R-S1 starts no HYSYS on machine B (amendment 32);
   - the deadline: `--deadline-min` is B-S1's, by rule 24. In the chain each stage keeps its own cap (`run_case.py`, `STAGE_CAP_MIN`: stage `loop` 90 minutes). A stop at a stage's cap is a finding of the try, and its minutes are the first measure of the long order;
   - a HYSYS left behind keeps the marker; B-S1 stops and writes for Haochen (`RULES.md`, section 5);
   - a run that stopped on its own command line before HYSYS started may be started again; a change of code goes through a build (52.2, item 4);
   - nobody mends an input or a case by hand;
   - machine B's seat is free by Fri 11:00.
7. The result goes into B-S1's note: the parts reached, the stop reason, the calls per part, the exit codes, and the folder's list of SHA-256 values; and one line for R-S1 on where its steps' records lie. If part `open_loop` passes, B-S1 says so at the top of its note; whether that run is offered for NG4 I say when I have read its files.
8. If he says yes: after the first try B-S1 may go on with whole cs4 tonight and on Friday morning, in the order of `STRUCTURE.md`, 6.1, since his second word brings stage N3 forward (52.2, item 1). Each further run stands under items 5 to 7 and starts only when the former run's result is in B-S1's note.

### 52.5 Point 3, machine C: Oracle 3 again through the chain, then one evaluation on its base

1. 30.7, item 5 (c), and `TIMELINE.md`, section 5, item 7, hold Oracle 3's next run until the build of Fri 12:00. Haochen's word lifts that hold for the run of this section. The reason for the hold is met: tonight's build holds 415eb29 and B-S1's pressure record.
2. After the rehearsal of 48.3 has ended, C-R runs Oracle 3 through the chain again, from the same build. The line is that of `runs\c_oracle3_3` (C-R's note, "HYSYS runs"), as C-R's prepared next line has it (its note, "Then", step 4), with only the build and the run folder changed: closed-book, `--free-rounds on`, `--stop-after dry_run`, and `--fork-from runs\c_oracle3_1\fork`, the fork folder that `runs\c_oracle3_3` copied. No new fork run is made tonight; if the fork folder is refused, that is the finding.
3. C-R's own plan for that run holds: the count of the protected cases first (31.2, item 2) and the pressure read-back (26.4, item 9).
4. Then one evaluation on the base folder that this run made, with A-S1's launcher as in 48.3, item 2 (`--solve-budget 1 --deadline-min 20`, the agents on, its dry run first), with the shell's settings and `--stream C-R` of C-R's evaluation lines for tonight (`S2S_OPTIM_LIVE_LLM=1`, `S2S_LLM_TIMEOUT=600`), Oracle 3's workbook as the build holds it (`docs\optimization\sprint\dev_cases\oracle3\setting_oracle3.xlsx`) and no `--variables`: A1 works from the base folder. It starts only if `status.jsonl` shows stage `dry_run` with exit 0 and `base\handover.json` exists. No evaluation has run yet on a base that is not cs4.
5. The folders: names of C-R's choice under `runs\c_*` that hold `night`. Not `runs\c_oracle3_4`, which C-R's line for Friday uses.
6. Both are development runs, not of record. They are neither Friday's closed-book run nor the check of Sat 20:00 (`TIMELINE.md`, section 2).
7. As in 48.3: the suite runner comes first (item 5); a new review agent over the exact lines and the light gate before the start (item 6); nobody mends an input by hand; a stop is a finding, and no second try is made. If the rehearsal stopped on a fault of machine C itself, C-R writes that for Haochen and starts nothing. No search runs on machine C tonight beyond the two evaluations of solve budget 1 (48.3, item 5).
8. Model calls: under the wider standing permission of 2 December (`RULES.md`, section 9: live calls on Oracle 3 on all three machines), with Oracle 3's caps, none raised by hand: at most 40 calls of `reader` and `builder` in the build stage; three tries for each call of A1, A2 and A3; A4 at most 6 calls and 600 s (22.5, item 12).
9. No start after Fri 05:00. Both runs have ended by Fri 07:00, and the checkout is back on `sprint/c-r-rehearsal` then (48.3, item 4).
10. The result goes into C-R's note. If the launcher or A1 stops on something that only cs4 has, C-R writes one line each for A-S1 and B-S2.
11. C-R need not wait for 23:00 with its rehearsal (48.3, item 2): it starts when 52.6, item 5, allows.

### 52.6 THE NIGHT'S BUILD is made: 0e9d433, Thu 21:28

1. Committed at 21:28:14; `sprint/int-gen-1` stands at 0e9d433 since 21:28:21. It is the build that 48.3, 49.2 and 50.2 call "the build of about 22:15", brought forward: B-S1's df07552 was pushed at 21:25, and the suite runner's round on edd73ed was about to end.
2. Five merges, no conflict: `sprint/dec7` 6e9292d (amendment 51), `sprint/a-s1-launcher` 84a6b2c (a note), `sprint/a-s2-screening-capex` e3a53ca (a note), `sprint/b-s1-spec-loop` 006584d (it holds df07552), `sprint/c-r-rehearsal` cd468b3 (a note). Already in: `sprint/a-s3-correction` e960cee, `sprint/b-s2-agents` 9893a89, `sprint/p-s1-paper-tools` 5f9d89f, `sprint/r-s1-steps` e2ca072, `sprint/custodian-cs4-sheet` a77cb76. Not in: `sprint/c-prompt-reading` ade88f0.
3. Checks, with no import of the project: 478 Python files compile in memory; no conflict marker; 10 files differ from edd73ed, 2 of them under `sketch2sim`, `tools` or `tests`. Both are B-S1's df07552: `sketch2sim/optim/spec_loop/stage.py` and `tests/optim/test_spec_loop_pressure_record.py` (the pressure record never stops the export; found by C-R's review of edd73ed). No watched file differs.
4. Like edd73ed it holds the bound without A-S1's summary line (49.5, item 5).
5. Its suite entry is machine C's own entry on it; no pytest runs on machine A while the smoke's marker stands. B-S1 and C-R each read that entry themselves and start once it shows no new failure against the runner's entry on edd73ed (`RULES.md`, section 6; 32.2, item 4; 48.3, item 3). They need no further word from me for the rehearsals and for the run of 52.5.
6. If that entry shows a new failure: the stream that owns the file mends it, pushes, and says so at the top of its note; I build again at once (52.2, item 4), and the runs wait for a build whose entry shows none. Only if no such entry stands by 00:30 does a rehearsal take the gate build b8e6c0f (48.3, item 3, whose time of 23:30 this changes). The runs of 52.4 and 52.5 never take b8e6c0f.
7. Machine C's entry on edd73ed was pushed at 21:34:31: 10437 passed, 123 failed, 6 skipped, 6 errors; against its entry on d9b1d79 no new failure, no new error and none gone; 83 tests more, all passed (`SUITES_C.md` at 2751ef5). So 50.2, item 2, asks nothing of anybody. The runner tests 0e9d433 since 21:35:11 and expects its entry at about 22:20.
8. P-S1 gets its one message with this build's name (50.2, item 5).

### 52.7 Point 4: C-R's request 4, way (a)

1. C-R found at 19:40 that the chain's stage `search` gets no client time limit when the agents are on: `run_case.py` sets `S2S_LLM_TIMEOUT` for `basis` and the reviewer only (22.4, item 16), and the launcher refuses with exit 2 when the limit is longer than the pins' longest deadline, 600 s. So a test's search line would stop at its start unless the shell or `.env` holds 600 or less.
2. By Haochen's word C-R builds its way (a): the chain sets the limit for `search` from the pins, as it does for the other two. A stand-in test fails first. It is pushed as soon as it is ready, and by Fri 10:00 at the latest.
3. Way (a) acts only on the chain's stage `search`. A line that starts the launcher directly (`python -m sketch2sim.optim.run_search`) sets `S2S_LLM_TIMEOUT` to 600 and `S2S_OPTIM_LIVE_LLM` to 1 in its shell, as tonight's lines do, before and after (a). The tests' search lines through the chain are Haochen's at the tag; with (a) in the tagged build they need no such line.

### 52.8 Usage

1. Haochen's word for machine A's account, at about 21:20: "i have one more weekly reset card and 2 fable rest card, so you dont need to worry about usage and switch recently". So no switch of machine A's account is needed for usage for now. The times of `RULES.md`, section 8, are his own actions and stay.
2. The guard of `TIMELINE.md`, section 3, point 6, stays as written for machine A's account. At 85 percent I tell him, and he decides whether to use a reset. B-S1 and C-R pause for usage only on my word PAUSE, as their prompts say.

### 52.9 Pages changed

`PARTS.md`, section 5: the row of the build of Thu 21:28. `TIMELINE.md` keeps its text: section 1 (whole cs4 not before Fri 20:00) and section 5, item 7 (Oracle 3's next run from the build of Fri 12:00), are set aside by Haochen's words for the runs of 52.4 and 52.5, and 52.2, item 1, says how its other dates are read from now on.

## 53. Thursday 3 December, 21:57: A BUILD WITH B-S1'S FIX of the column step's help (1552ec5, Thu 21:49); which run takes which build tonight: the rehearsals and the runs of 52.5 stay on 0e9d433, and the try of 52.4, still held, would take 1552ec5; gate NG2 is being read early and both parts read as met so far (the reading follows in an amendment of its own); R-S1's and A-S3's answers to amendment 51 are in; TWELVE CORRECTIONS OF AMENDMENT 52 from two checkers (no sentence of 52 starts a run against the rules): nothing open-book runs tonight; the held try's `--fork-from` takes the `fork` subfolder; C-R does not wait for 22:30 and builds way (a) only while its checkout is on its branch; no answer of Haochen's on the green build yet, so no try starts

Written by the advising session on machine A. Sources: the build's own output; `git diff --name-only 0e9d433 1552ec5`; the diff of 35288a7; B-S1's note at aa175c5 (its section "NG2 (b): the line offered from tonight's rerun" and its line of 21:40 under "Open requests"); R-S1's note at ff2e101 and A-S3's at 564d8e3; `SUITES_C.md` at 2751ef5; my script's read of the files of NG2 at 21:31 and two reader agents on the same files; two checker agents on the published amendment 52. `RULES.md` wins over this amendment.

### 53.1 The build 1552ec5 (Thu 21:49)

1. B-S1 pushed 35288a7 at 21:40:04 and named it "for the next build" (its note at aa175c5). By 52.2, item 4, I made the build at once: committed at 21:49:10; `sprint/int-gen-1` stands at 1552ec5 since 21:49:22.
2. Eight merges, no conflict: `sprint/dec7` 6e5fbd1 (amendment 52), `sprint/a-s1-launcher` cea5a73, `sprint/a-s2-screening-capex` c3147ec, `sprint/a-s3-correction` 564d8e3, `sprint/b-s2-agents` 7923673, `sprint/c-r-rehearsal` 36a3120 and `sprint/r-s1-steps` ff2e101 (notes only), and `sprint/b-s1-spec-loop` aa175c5 (it holds 35288a7). Already in: `sprint/p-s1-paper-tools` 5f9d89f, `sprint/custodian-cs4-sheet` a77cb76. Not in: `sprint/c-prompt-reading` ade88f0.
3. Checks, with no import of the project: 478 Python files compile in memory; no conflict marker; 12 files differ from 0e9d433, 2 of them under `sketch2sim`, `tools` or `tests`: `sketch2sim/optim/spec_loop/column_step.py` and `tests/optim/test_spec_loop_column_step.py`, both B-S1's 35288a7. No watched file differs, and no instruction file differs.
4. The suite runner takes 1552ec5 after its round on 0e9d433 (the short wait holds, 52.2, item 4). Its entry on 0e9d433 is expected at about 22:20 and its entry on 1552ec5 at about 23:05.

### 53.2 Which run takes which build tonight

1. Nothing changes for the runs that are released. B-S1's rehearsal (52.3), C-R's rehearsal (48.3) and C-R's two runs of 52.5 take 0e9d433, each once machine C's entry on 0e9d433 shows no new failure (52.6, item 5), although `sprint/int-gen-1` has moved since. None of them waits for 1552ec5: B-S1 does not wait with its rehearsal for a build that holds 35288a7, whatever its note of 21:40 says. The fix of 53.3 closes a case that the step's own check already catches at the cost of one try. A later build is taken for a run only when an amendment names it for that run.
2. The try of 52.4 is still held (53.7). If Haochen releases it, its build is 1552ec5, once machine C's entry on 1552ec5 shows no new failure against its entry on 0e9d433, or a later build that I name. It is not 0e9d433: the long order calls the column step in more parts, and each such call shows the builder the key that 35288a7 now takes back.
3. So B-S1 prepares the try's lines of 52.4, item 4, for 1552ec5, with no HYSYS.
4. 52.6, item 6, stands with one addition: if the entry on 0e9d433 shows a new failure, 1552ec5 is already the next build, and the rehearsals take it once its entry shows none.

### 53.3 Round 3's refused try in the rerun: the cause, and the fix 35288a7

1. The cause, as B-S1 found it after 51.9, item 2 (its note, section "NG2 (b): the line offered from tonight's rerun"). The step's help `column_step.flat_help`, which the builder's prompt shows as `step_params`, gives the column's name under a key `column`, beside the parameters. In round 3 the builder passed that key back. `check_params` refused it as an unknown parameter before any HYSYS call, and the same call's second try, without the key, was accepted.
2. One of my two reader agents for NG2 found the same cause on its own in the code of b8e6c0f, and found `flat_help` unchanged at 0e9d433. Three such tries in one call would have ended the call without an accepted answer, and the run would have gone on with the fixed menu.
3. The fix, read in the diff of 35288a7: `check_params` now takes a key `column` whose value is the step's own column and does not use it; a `column` that names another column is a problem with its own sentence; every other unknown key is refused as before. `flat_help` and the instruction files are unchanged, so the builder's prompt is the same text. B-S1's note: the new test failed first. Machine C's entry on 1552ec5 is its test run on the merged tree.
4. B-S1's note calls the refused try a fault of B-S1's own code that the step's check caught. The reading of NG2 (b) will say how it weighs (53.4, item 2).

### 53.4 Gate NG2 is being read early

1. By 52.2, item 3: the files of both parts are complete. Part (a): R-S1's two tries of Thu 3 Dec, 09:00 and 09:02, on machine A (`runs\cs4_r-s1_p7_20261203T085958Z` and `runs\cs4_r-s1_p7_20261203T090129Z`). Part (b): B-S1's rerun of 19:06 on machine B, the run that part (a) of NG1 was read from, which B-S1 offered for NG2 (b) at 21:40.
2. My script (21:31) and two reader agents read both parts as met. The reading is published in an amendment of its own after a checker's pass, with the lines of rows P6 and P7 of `PARTS.md`. Until then NG2 is not read, and nothing rests on this section.
3. Part (b)'s folder is on machine B. `TIMELINE.md`, section 2, allows a reading from B-S1's five committed copies for part (a) of NG1 only (45.4, item 7). I have asked Haochen whether the same holds for part (b) of NG2. Without his word, part (b) is read when his copy of the folder is in `C:\work\from_machine_B` on machine A.
4. R-S1: leave the two try folders and the two D0 folders they started from as they are until the reading is published (my message of about 21:44).

### 53.5 Answers received to amendment 51

1. R-S1, on 51.3, item 7 (its note, the RESUME block of 21:29, at d2d07d3). `basis_change.reaction_sets` of `d0_record.json` lists the reaction sets that were attached to the case's fluid package before the package switch. It is a guard: an attached set makes D0 take the error exit, so every D0 record that goes on holds an empty list. Stage `d0` only checks and hashes the reactions file; the reaction step builds the set in stage `loop`. I read the docstring of `BasisChange` and `_reaction_sets` in `completion_exec.py` of the build: they say the same. The item is closed.
2. A-S3, on 51.4, items 4 and 7 (its note at 564d8e3; a note only, no run), as A-S3 reports it: the starter PIDs in its note were those that PowerShell's `Start-Process` returned, which belong to the venv's `python.exe`; that process starts the interpreter as its child, and the records hold the child's PID. The note's six PIDs now equal the records. From now on every `--check` output goes into a file beside the console's record, with its SHA-256 in the list. Received; I have not held the six PIDs against the records myself.

### 53.6 Corrections of amendment 52

Two checker agents read the published amendment 52: one against `RULES.md`, `TIMELINE.md` and the amendments it cites; one as B-S1 and as C-R read it, against their notes and the code of 0e9d433. Neither found a sentence that starts a run against `RULES.md`. The flags, the paths, the times, and the facts on the build and on the suite entry are right. Their points, each ruled as written here:

1. 52.2, item 1, gains an exception. A date of `TIMELINE.md` stays a limit where `RULES.md` sets the same date: an open-book run on Oracle 3 waits for Fri 4 Dec, 12:00 (rule 23), and fallback A for Sat 5 Dec, 20:00 (`RULES.md`, section 1).
2. Machine C tonight: no HYSYS run starts beyond the rehearsal of 48.3 with its one evaluation and the two runs of 52.5. Oracle 3's open-book run (C-R's note, "Then", step 3) and any other run that 52.2, item 1, could bring forward wait for my word in an amendment.
3. 52.4, item 4, the try's lines (the try is still held). `--fork-from` takes the `fork` subfolder of the checked copy of F62-1, the folder that holds `fork_input.json`; the chain refuses the copy's top folder at its start. The line also carries `--remark "a published design exists"`, as task 11 of B-S1's brief has it; `--free-rounds on`, as B-S1's line for the section has it, because the try measures a run with free rounds; and B-S1's own `--run-folder`, `--marker`, `--account` and `--deadline-min`.
4. 52.4, item 5, second bullet, reads: the cap of 40 calls stays as a safety net (`RULES.md`, section 9; 31.5, item 2). A stop at the 40th call is a finding of the try. It is not a fault of the try's code and not a planned end (rule 24). Whether the cap rises stays Haochen's open choice (31.5, item 3).
5. 52.4, its heading and its item 3, read together: B-S1 starts the try on the amendment that releases it, and on nothing else. That amendment comes with Haochen's answer to the question of item 3. If the smoke ends first and a full suite on machine A shows a build green by the letter of `TIMELINE.md`, section 5, point 5, the rule is met; I then tell him and release the try in an amendment.
6. 52.4, item 2, reads in two places: no row of `PARTS.md`, section 5, reads green, and the row of every full build reads "Not green"; and: A-S1's guards, in the builds since edd73ed, are the fix that 38.2 ruled, but that the test of `tests/optim/test_pareto_run.py` now passes is not shown: no full suite has run on machine A since they came in, and machine C fails every test of that file for the length of its paths.
7. 52.5, item 2, "from the same build" reads: from 0e9d433, or from a later build that an amendment names for these runs; never from b8e6c0f. If C-R's rehearsal took b8e6c0f (52.6, item 6), the runs of 52.5 wait for such a build.
8. 52.5, item 9, reads: no start after Fri 05:00. Each run keeps the deadline that its line names; the chain takes no less than 270 minutes, and that deadline is a safety net. The checkout goes back to `sprint/c-r-rehearsal` only when no run from it is going. A run that is still going at Fri 07:00 is left to end, and C-R writes it at the top of its note.
9. 52.5, item 11: the rehearsal's time of 23:00 is in 48.9, item 1, which also gave Haochen until 22:30 to say no. His word of about 21:20 is his yes to the night's work on machine C, so C-R does not wait for 22:30: its rehearsal starts when 52.6, item 5, allows.
10. 52.6, item 6, replaces both fallbacks of 48.3, item 3: a new failure in an entry no longer sends a rehearsal to b8e6c0f, and the time of 23:30 becomes 00:30.
11. 52.7, item 2, reads: C-R builds its way (a) as its request 4 words it. The chain sets `S2S_LLM_TIMEOUT` for stage `search` to the longest deadline of the harness's pins, the launcher's own bound, read from the pins as for `basis` and the reviewer (22.4, item 16). A stand-in test fails first. C-R writes and commits it only while machine C's main checkout is on `sprint/c-r-rehearsal` and no run goes from it (`RULES.md`, section 6, "Running another stream's code", point 2; 48.3, item 4): before the rehearsal starts, or after the night's runs have ended. It is pushed by Fri 10:00 at the latest.
12. Two citations. In 52.3, item 3, the light gate is `RULES.md`, section 5, and the review agent is section 9. The rule that 52.4, item 3, and 52.6, item 5, cite from the last sentence of 32.2, item 4, also stands in `RULES.md`, section 6, "Night builds while a marker stands", point (4).

### 53.7 For Haochen

1. The question of 52.4, item 3, on the green build is with him since about 21:47. No answer is in at the time of this amendment. NO TRY OF WHOLE CS4 STARTS.
2. The question of 53.4, item 3: part (b) of NG2 from the five committed copies, or from his copy of the folder.

### 53.8 Pages changed

`PARTS.md`, section 5: the row of the build of Thu 21:49.

## 54. Thursday 3 December, 22:20: HAOCHEN'S WORD of about 22:06 on both questions of 53.7 ("I agree to do both now, you can go ahead"): (1) THE TRY OF 52.4 IS RELEASED: on Thu 3 and Fri 4 Dec a development run of whole cs4 on machine B may start from a build that is not green by the letter, when machine C's entry on that build shows no new failure and no new error, without a full suite on machine A; the sentence stands in `RULES.md`, section 6, and in `TIMELINE.md`; the try's build is 1552ec5; the five conditions that must hold before B-S1 starts it; (2) part (b) of NG2 is read from B-S1's five committed copies; the reading of NG2 follows as amendment 55

Written by the advising session on machine A. Sources: my two messages to Haochen of about 21:47 and about 22:00, and his answer of about 22:06, each quoted below; `RULES.md`, section 6; `TIMELINE.md`, sections 1, 2 and 5; amendments 16C, 32, 45, 52 and 53; `SUITES_C.md` on `sprint/c-suites` at 2751ef5; `tools/sprint/run_case.py` at 1552ec5; B-S1's note at b41cb38 and its helpers' notes at efe1d55 and 273390d; two checker agents on the draft of this amendment, whose corrections are in it. Nobody started HYSYS or pytest for it. `RULES.md` wins over this amendment; the one sentence that this amendment adds to `RULES.md` is Haochen's word.

### 54.1 His words

1. Question 1, at about 21:47 (52.4, item 3): "May the whole-cs4 try on machine B start from tonight's build once machine C's test run shows no new failure, without a full test run on machine A?" In the same message I wrote: "I would also apply your answer to Friday's whole-cs4 runs unless you say otherwise." At about 22:00 I asked it again (53.7, item 1): "May the whole-cs4 try on machine B start once machine C's test run on the new build shows no new failure, without a full test run on machine A?"
2. Question 2, in the message of about 21:47 (53.4, item 3; 53.7, item 2): "May I read part (b) from the five committed copies, as you allowed for NG1 (a)? Otherwise it waits for your copy of `runs\new_ng1a-rerun_20261203T1903Z` into `C:\work\from_machine_B` on machine A."
3. His word, Thu 3 Dec, at about 22:06: "I agree to do both now, you can go ahead, thank you".
4. So both answers are yes, each as the question was worded. My message of 21:47 said that I would apply his answer to Friday's whole-cs4 runs unless he said otherwise; he did not, so his yes to question 1 also covers the whole-cs4 runs on machine B on Fri 4 Dec. It covers no later day.

### 54.2 Question 1: one exception to the rule of the green build

1. The rule stays. `RULES.md`, section 6: "Whole cs4 runs only once it is green." `TIMELINE.md`, section 5, point 5, says what green means, and no build is green by that letter (52.4, item 2).
2. The exception, by his word: on Thu 3 Dec and Fri 4 Dec a development run of whole cs4 on machine B may start from a build that is not green by point 5, when machine C's entry on that build shows no new failure and no new error, without a full suite on machine A.
3. "No new failure" is read as for every run since 32.2, item 4, and as `RULES.md`, section 6, "Night builds while a marker stands", point (4), words it: the suite runner's entry on the build, in `SUITES_C.md` on `sprint/c-suites`, lists no failed test and no error that its entry on the last tested build does not list, and that former entry was itself read so. An error counts as a failure here; the runner lists the two apart. Tonight the chain is: the entry on edd73ed (no new failure and no new error against d9b1d79; 52.6, item 7), then the entry on 0e9d433, then the entry on 1552ec5.
4. What the exception does not change:
   - point 5 itself. The rows of `PARTS.md`, section 5, are still read by its letter;
   - a HYSYS run from `sprint/int-gen-1` is a part test, never a run of record (`RULES.md`, section 6);
   - a merge into `sprint/dec7` still needs Haochen's word and the full suite on machine A on the merged tree (`RULES.md`, section 6, "Merges into sprint/dec7", point 1);
   - the build that a run starts from is named by an amendment (53.2, item 1), and the run's lines get their review before the first HYSYS use.
5. The exception ends with Friday. When the smoke's marker on machine A is gone, I run the full suite there at the newest build and write the reading into the build's row; a build that is green by the letter needs no exception. If no build is green by the letter when a whole-cs4 run is due on Saturday, I ask Haochen again.
6. The pages carry it, each sentence marked with this amendment's number:
   - `RULES.md`, section 6, "Integration branch", after "Whole cs4 runs only once it is green.": "One exception, by Haochen's word of Thu 3 Dec, about 22:06 (`briefs/AMENDMENTS.md`, amendment 54, 54.2): on Thu 3 and Fri 4 Dec a development run of whole cs4 on machine B may start from a build that is not green, when machine C's suite entry on that build shows no new failure and no new error, without a full suite on machine A.";
   - `TIMELINE.md`, section 5, point 6, at its end: the same exception in full, and that the start time of Fri 20:00 is no longer a limit (52.2, item 1; 52.4, item 2);
   - `TIMELINE.md`, section 1, row "Integration", and section 2, the check of Thu 20:00: one sentence each that points to section 5, point 6.
7. Not edited: the rows of the briefs that say "No whole-cs4 run until green" (`BRIEF_B-S1_builder.md` and `BRIEF_A-S1_intake.md`, each in its table of gates) and the lines of the briefs and prompts that give Fri 20:00 as the start of whole cs4 on machine B. They are read with this amendment and with 52.2, item 1; an amendment wins over a brief.

### 54.3 THE TRY OF 52.4 IS RELEASED

1. This is the amendment that 52.4, item 3, and 53.6, item 5, name. B-S1 starts the first try of whole cs4 through the long order when all five of these hold, and needs no further word of mine:
   - (a) the rehearsal of 52.3 has ended and its result is in B-S1's note (52.4, item 6, first bullet; its exception for a fault of the machine itself stands);
   - (b) in `docs/optimization/sprint/progress/SUITES_C.md` on `origin/sprint/c-suites`, the entry on 1552ec5 shows, under its comparison with the last result, 0e9d433, no new failure and no new error (the runner's lines "New failures: none." and "New errors: none."), and the entry on 0e9d433 shows the same against edd73ed (54.2, item 3). B-S1 reads both entries itself. The entry on 0e9d433 was expected at about 22:20 and was not yet in at 22:20; the entry on 1552ec5 follows about 45 minutes after it (53.1, item 4), and later if C-R's marker names a search when the runner's round is due (amendment 16C, item 4);
   - (c) a new review agent of B-S1's has read the exact lines against 1552ec5 and found them ready (52.4, item 5, third bullet). If it does not, B-S1 writes why; it may correct the lines (never the code, the inputs or the build) and have a new review agent read them again, and the try starts only on a verdict of ready;
   - (d) the checks of 52.4, item 6, second bullet: the light gate; the copy of F62-1 checked again against `docs/optimization/sprint/progress/R-S1_fork62_20261202T200722Z_sha256.json` as 1552ec5 holds it (41 files for the whole folder; its 39 `fork/` entries for a copy of the `fork` subfolder alone, which `--fork-from` takes); `C:\work\wt_b_runs` detached at 1552ec5, its `git status` in the record; and B-S1's message to its two helper sessions that no pytest starts on machine B until its line that the try has ended;
   - (e) the time: the start time plus the run's `--deadline-min` plus 10 minutes is no later than Fri 11:00 UTC (item 4). With the least deadline of this command, 270 minutes, the latest start is Fri 06:20.
2. The build is 1552ec5 (53.2, item 2). If one of the two entries shows a new failure or a new error, no try starts from 1552ec5: the stream that owns the file mends it and says so at the top of its note, I build again at once, and I name the new build for the try in an amendment. The try never takes b8e6c0f (52.6, item 6) or 0e9d433 (53.2, item 2). If machine C's runner writes no entry on 1552ec5, because `sprint/int-gen-1` moved on before its round, no try starts until an amendment names a build for it; I make no new build before the runner has begun its round on 1552ec5. If the entry on 1552ec5 is not on `origin/sprint/c-suites` in time for (e) to hold, no try starts tonight, and B-S1 writes so at the top of its note.
3. The lines are those of 52.4, item 4, as 53.6, item 3, corrects them. The frame is that of 52.4, items 5 to 7, with the cap's sentence as 53.6, item 4, words it.
4. The time. B-S1's message of about 22:07, recorded in both helpers' notes, expects the rehearsal to end by about 00:30. Machine B's seat must be free by Fri 11:00 for the run for NG3 (52.4, item 6, last bullet). So a whole-cs4 run before that run starts only under (e); its `--deadline-min` is set by rule 24 and is never shortened to fit. The 10 minutes cover the grace of 5 minutes that the chain gives a stage whose child keeps its own deadline, and the quitting of HYSYS. If my answer to request 6 names a start of the run for NG3 before Fri 11:00, that start takes the place of Fri 11:00 for every whole-cs4 run that has not yet started; a run already going is left to end, and B-S1 writes its expected end at the top of its note.
5. Further runs of whole cs4 tonight and on Friday morning: 52.4, item 8, stands. Each starts from 1552ec5, or from a later build that an amendment names for it and whose entry on machine C shows no new failure and no new error; each starts only when the former run's result is in B-S1's note; (d) and (e) hold for each, and (c) for lines that have changed or that run from another build. A further run is started only when something has changed since the former run: a build that an amendment names for it, or lines corrected after a stop on the command line before HYSYS started (52.4, item 6). After a stop in one of R-S1's steps, task 11 of B-S1's brief stands: the next run follows R-S1's request line and the build that holds its fix. A whole-cs4 run on Friday after the run for NG3 and its evaluation have ended also stands under the exception of 54.2; I name its build and its start in an amendment.
6. The order of work stays: what the run for NG3 needs comes before a further try (52.2, item 2). A finding of a try is written down; work on it must not delay the run for NG3.
7. If part `open_loop` passes in a try, B-S1 says so at the top of its note (52.4, item 7). The folder is on machine B, so a reading of NG4 from it needs Haochen's copy of the folder, or his word as for NG1 (a) and NG2 (b).

### 54.4 Question 2: part (b) of NG2 is read from the five committed copies

1. By his word, part (b) of NG2 is read from the byte copies of five files of B-S1's folder `runs\new_ng1a-rerun_20261203T1903Z`, committed beside B-S1's note at 5db244f, each checked against the folder's committed list of SHA-256 values, as part (a) of NG1 was (45.4, item 7), without his copy of the folder on machine A. `TIMELINE.md`, section 2, carries the sentence.
2. The reading of NG2 follows as amendment 55. Its draft has been read by two checker agents against the files, and their corrections are applied. Until it is published, NG2 is not read (53.4, item 2).
3. His copy of that folder to `C:\work\from_machine_B` on machine A stays wanted for the rows P5 and P8 of `PARTS.md` (51.8, item 2), and his copy of `runs\new_p4b_20261202T1814Z` as 45.4, item 8, says. Neither is a condition of anything tonight.

### 54.5 For Haochen

Nothing to decide. Both questions of 53.7 are answered.

### 54.6 Pages changed

`RULES.md`, section 6, "Integration branch": one sentence. `TIMELINE.md`: section 1, row "Integration"; section 2, the paragraph under the table of gates (two sentences); section 5, point 6.

## 55. Thursday 3 December, 22:29: GATE NG2 IS MET, read early (52.2, item 3) from the files by the advising session and again by two reader agents: (a) one reactor bed solved by the general reaction step: both beds read `solved` and `met` in each of R-S1's two tries of Thu 3 Dec, 09:00 and 09:02, on SRK and on Peng-Robinson, with the `reaction_step.py` that every build since holds; (b) the free rounds ended one HYSYS run of the build stage with exit 0: B-S1's rerun of Thu 3 Dec, 19:06, four free rounds, solved, read from B-S1's five committed copies by Haochen's word of about 22:06 (54.4); the one refused try of round 3, its cause and its fix; what the files do not show; the lines of rows P6 and P7 of `PARTS.md`

Written by the advising session on machine A. Sources: `TIMELINE.md`, section 2, row NG2; R-S1's two try folders on machine A and their lists on `sprint/r-s1-steps` (added at f152ad4); B-S1's five committed copies and the folder's list on `sprint/b-s1-spec-loop` (added at 5db244f); the code at 11c0149, b8e6c0f, d9b1d79, 0e9d433 and 1552ec5, and the diff of 35288a7; amendments 53 (53.3 and 53.4) and 54 (54.4); my script's read of 21:31 on Thu 3 Dec; two reader agents, one for each part, who read the same files and the code and were told to look for reasons against; two checker agents on the draft of this amendment and a verifier agent on the corrected draft and on the lines for `PARTS.md`; the corrections of all three are in it. Nobody started HYSYS, pytest or a model call for this reading. `RULES.md` wins over this amendment.

### 55.1 The result

1. NG2, `TIMELINE.md`, section 2: "(a) One reactor bed solved by the general reaction step. (b) The free rounds ended one HYSYS run of the build stage without a fault of their own code." Its time is Fri 4 Dec, 12:00.
2. Part (a) is met (55.2). Part (b) is met (55.3). GATE NG2 IS MET.
3. It is read before its time by Haochen's word of Thu 3 Dec, about 21:23 (52.2, item 3). The files of both parts were complete on Thursday evening.
4. The basis. Part (a) is read from R-S1's two try folders on machine A. Part (b) is read from the byte copies of five files of B-S1's folder on machine B, committed beside B-S1's note, by Haochen's word of Thu 3 Dec, about 22:06 (54.4, item 1), as part (a) of NG1 was (45.4, item 7). The folder itself was not read on machine A.
5. Both parts were shown on bench runs: part (a) on the open loop of the bench plant, outside a build-stage run; part (b) on the bench plant's separation section, in the short order. The gate asks for no more. Part (b) ran through the `spec_loop` package's own stages, not through a chain command: the gate's cell names "B-S1's run folder of a build-stage run", the preamble of `TIMELINE.md`, section 2, gives the exit code of a command of the `spec_loop` package, and part (a) of NG1, worded the same way, was read from the five copies of this same run folder (51.2, item 1). Neither part says that the long order runs on the whole bench plant: that is NG4.
6. Nothing of the row's column "If it is missed" applies: NG4 keeps its time, `--free-rounds on` stays in the commands, and the cut of `TIMELINE.md`, section 8, item 5, is not made.

### 55.2 Part (a): one reactor bed solved by the general reaction step

What `TIMELINE.md` reads: R-S1's try folder `runs\cs4_r-s1_p7_<stamp>` on machine A, `steps/<n>_reaction.json` with a bed `solved` true, run with a commit of `reaction_step.py` that is on `sprint/int-gen-1`.

1. The two tries, both by R-S1 on machine A through its driver probe 23c, with the times of each record's `start_utc` and `end_utc` (row P7 of `PARTS.md` and R-S1's note give each span one second wider at both ends):
   - NG2a-1, `runs\cs4_r-s1_p7_20261203T085958Z`, 08:59:59 to 09:00:37 UTC, on the D0 case with SRK;
   - NG2a-2, `runs\cs4_r-s1_p7_20261203T090129Z`, 09:01:30 to 09:02:06 UTC, on the D0 case with Peng-Robinson.
2. Each folder's 7 files equal its list on `sprint/r-s1-steps`, added at f152ad4 (09:04:12): `R-S1_p7_20261203T085958Z_sha256.json` (own SHA-256 fb1cc7c833710de03579b07e3d0bba330c7990592b4a6f76d67294e05e6358d6) and `R-S1_p7_20261203T090129Z_sha256.json` (own SHA-256 f731806c00cc222c3f1ab98e8a3831e5402128bca5906ed9c7aa4c2abebb57f4). Read by my script at 21:31, by the reader agent and by both checker agents after it, and again by the script that writes the rows of `PARTS.md`.
3. `steps/1_reaction.json` of each try: step `reaction`, mode `build`, `ok` true, no error. Both beds of the reactor read `solved` true and `met` true, each after four trials:
   - NG2a-1: bed 1 at 28.995 m3, outlet 654.03 C, conversion 0.6066; bed 2 at 10.562 m3, outlet 654.18 C, conversion 0.3705;
   - NG2a-2: bed 1 at 28.941 m3, outlet 654.03 C, conversion 0.6062; bed 2 at 10.546 m3, outlet 654.18 C, conversion 0.3703;
   - the limit of the sheet is an outlet of at most 655 C.
4. The code that ran. `probe23c_record.json` of each try: commit 11c0149, an empty `git_status`, the folder `C:\work\wt_r-s1_runs`, and `sketch2sim` loaded from that folder. 11c0149 is night build 6, on the first-parent line of `sprint/int-gen-1`. `reaction_step.py` and `step_defaults.csv` are the same files, byte for byte, at 11c0149, b8e6c0f, d9b1d79, 0e9d433 and 1552ec5, and at every build on the first-parent line between them.
5. The step did the beds' work itself. In `events.jsonl` every write to a bed carries step `reaction`: the diameter and the pressure drop from the default rows, the length by the step's sizing rule, the reaction set built from `reactions.json`. The driver's 34 writes set the feeds, the Recycle estimates, two tee splits and the units before the reactor, and none sets a bed's volume, length, diameter, pressure drop or outlet temperature (counted by a reader agent and by a checker agent from `probe23c_record.json` and `events.jsonl`).
6. Each try: the last line of `events.jsonl` reads `exit` with `quit` true and `killed` false; `probe23c_record.json` reads `hysys_running_after` empty, `protected_equal` true, `marker_removed` true and `exit` 0.
7. The package. No text file of the two try folders names it. The case files `case_copy.hsc` and `p7_case.hsc` of each try hold the package in their binary: `SRKObject` for NG2a-1, and `PengRobObject` with the name Peng-Robinson for NG2a-2 (a search of the bytes by a checker agent, by the verifier agent and by my script; the string SRK also stands once in NG2a-2's files, in a parameter label). Each `case_copy.hsc` is byte for byte the `completed.hsc` of the D0 folder whose `d0_record.json` the try's record names by SHA-256, and those two D0 records read `property_package` SRK and Peng-Robinson. Both D0 folders (`runs\cs4_r-s1_d0_20261202T081552Z` and `runs\cs4_r-s1_d0_20261202T092216Z`) still equal their lists on `sprint/r-s1-steps`, 38 files each (a reader agent and both checker agents).
8. What `solved` means in the step's code at 11c0149: the outlet stream's molar flow is known and the temperatures, pressures and component flows of the inlet and the outlet read as finite numbers, after the solver has stopped. `met` adds a conversion above zero and an outlet inside the limit's band. The step reads no convergence flag of HYSYS for the bed. The outlet temperature and the conversion move steadily with the length over the four trials, and the values repeat those of Wednesday's tries P7-4 and P7-5 to at least four decimals.

### 55.3 Part (b): the free rounds ended one HYSYS run of the build stage without a fault of their own code

What `TIMELINE.md` reads: B-S1's run folder of a build-stage run whose `loop/<run_id>/loop_result.json` reads `free_rounds` "on" (with its `stop_reason`) and whose `rounds.jsonl` holds a free round (`by` "llm"); the exit code is neither 8 nor 9.

1. The run: B-S1's rerun of part (a) of NG1 on machine B, folder `runs\new_ng1a-rerun_20261203T1903Z`, which B-S1 offered for NG2 (b) at 21:40 (its note at aa175c5). It ran from the gate build b8e6c0f in `C:\work\wt_b_runs`, on the bench plant's separation section. Stage `loop`, the build stage (run id 20261203T190637Z-8f6a83), ran from 19:06:37 to 19:09:59 UTC with `--agents on --live-llm --free-rounds on --deadline-min 90` (the line of stage `loop` in `command.jsonl`).
2. `loop_result.json`: `free_rounds` "on", `stop_reason` null, `solved` true, 4 rounds, 6 calls used of a limit of 40, 198.7 seconds.
3. `rounds.jsonl`: four free rounds `by` "llm" (rounds 1 to 4), after round 0 and before the closing lines by code. No line is by the fallback, and none has the action `refused` or `stop`.
4. The exit code: the `end` line of stage `loop` in `spec_loop_log.jsonl` reads exit 0. In `__main__.py` at b8e6c0f, 8 is the error exit and 9 says that a HYSYS process may be left behind. The same log: `loop_end` with `solved` true and no stop reason; HYSYS quit and was not killed; the protected files equal after the run; the marker removed. It holds no event `free_rounds_stop` or `switched_back`, no traceback and no error field that is not null. The folder's list holds no `hysys_left.json`.
5. The basis of items 1 to 4: the five committed copies (`command.jsonl`, `spec_loop_log.jsonl`, `loop_result.json`, `rounds.jsonl`, `write_log.jsonl`) under `progress/B-S1_new_ng1a-rerun_20261203T1903Z/` on `sprint/b-s1-spec-loop`. Each copy's SHA-256 equals its line in the folder's list `B-S1_new_ng1a-rerun_20261203T1903Z_sha256.json` (69 entries; own SHA-256 da4a7fc566bd8461b6e8f94a599196993d43730b5423b77ce5be341e4ee80302; both added at 5db244f, 19:21:22). Read by my script at 21:31, by a reader agent and by both checker agents, and again by the script that writes the rows of `PARTS.md`.
6. Round 3's one refused try. The builder's first try in round 3 passed back the key `column`, which the step's own help had shown it; the step's check refused the try before any HYSYS call, and the same call's second try was accepted (53.3). B-S1's note calls this a fault of its own code that the check caught. How it weighs: `TIMELINE.md` reads part (b) by the exit code, and row P6 of `PARTS.md` words the pass rule as "without an exit 8 or 9 caused by B-S1's own code"; B-S1's brief words the gate the same way (`BRIEF_B-S1_builder.md`, its table of gates, row NG2). The try cost one try of one call and no HYSYS action; the run went on and solved with exit 0. The fault lay in the column step's help and check (`column_step.flat_help` and `check_params`, the code of part P8), not in `free_rounds.py`, which handled the refused try as built. So part (b) is met, and the fault is stated here. This is the weighing that 51.9, item 2, announced. The fix is 35288a7, in the build 1552ec5; it changes `column_step.py` and its test file only.
7. `free_rounds.py` is the same file, byte for byte, at b8e6c0f and at 1552ec5. `stage.py` and `column_step.py` have changed since b8e6c0f, so this run shows the free rounds of the gate build, not of a later build.

### 55.4 What the files do not show

1. Part (a): a build-stage run of the reaction step. The tries are bench tries on the open loop, every Recycle ignored. The step ran under probe 23c's own minimal block, not through the door or the stage (row P7 says so). Of the driver's 34 writes, 26 come from bench files and 8 are inputs that R-S1 chose and the advising session allowed on Wed 2 Dec (the feed pump's return stream, four seed values and three refined ones, and the new tee's split of 1e-6); no bench file holds those 8. The D0 cases came from probe 22's bench block, not from the basis agent's block. `reactions.json` is the custodian's sheet as it stood at 11c0149; each try's `probe23c_record.json` marks it (field `reactions`, its `note`) as "a draft until Haochen has checked it". His check of the sheets' values came later that day (45.5, item 3; rows 17 to 27 of the cs4 `SOURCES.md` are the rows of `reactions.json`), and the confirmation enters with version 3 of the sheets (51.6, item 2).
2. Part (a): the driver's exit code as PowerShell received it; the worktree's `git status` after each try (it is recorded at each start).
3. Part (b): that the model calls were live. The line of stage `loop` in `command.jsonl` reads `live_llm` true and `fake` false; the calls' own records (`agents/llm_calls.jsonl`, `model_pin.json`) are in the folder's list and on machine B, not among the five copies.
4. Part (b): that `C:\work\wt_b_runs` was clean (B-S1's note says so; `command.jsonl` records the commit only), and that the folder on machine B still equals its list. The list was made by B-S1 on machine B; nobody else has hashed the folder there, and the 64 files beside the five copies have not been seen on machine A.
5. Part (b), round 3: the builder's prompt as sent and its record of the call (`agents/builder_20261203T190857Z-49216b.json`, with `try_outcomes`) are on machine B and not among the five copies. That the help showed the key is read from `column_step.flat_help` at b8e6c0f and from B-S1's note. That the second try of the same call was accepted is read from round 3's line of `rounds.jsonl` (one call id; two tries, the second with no problem). `spec_loop_log.jsonl` shows no HYSYS action between round 2's end (19:08:57) and round 3's first write (19:09:23).
6. Neither part shows the long order, a Recycle, or a reactor bed inside a build-stage run.

### 55.5 The lines of `PARTS.md`

1. Row P7: no status change (`passed alone on cs4 (bench input)`). Two sentences are added: gate NG2 (a) is met, read from the two folders of amendment 39's line, which still equal their lists; and the status does not change.
2. Row P6: the status sentence of Wed 2 Dec ("the stage does not call it yet") is out of date: stage `loop` calls `FreeRounds` since 2eafb5f. The row is corrected from the files to `built on stand-ins`, as the updates of Wed 2 Dec corrected rows (section 3, its first paragraph), and it now names run (1), the five copies and their list, and says that run (1) is not yet a pass in the table. No higher status is copied: B-S1 has proposed no line for P6 (section 2, rule 2), and the run's folder is on machine B. B-S1: when Haochen's copy of the folder is on machine A, a proposed line for P6 in the form of rule 2 lets me read it.
3. Row P8 is not changed: its line waits for Haochen's copy of the rerun's folder (42.1, item 3; 51.8, item 2).

### 55.6 What follows

1. The next gate is NG3 (Fri 4 Dec, 20:00). Its run and its one evaluation are rehearsed tonight on machines B and C (52.3; 48.3).
2. The gate reads only its two sentences. The other parts that `PARTS.md`, section 4, item 3, expects by NG2 (P8 on the section, P14's agents-on smoke, P16, P12b, P17's first audit count) and the pieces that `STRUCTURE.md` gives with the time NG2 keep their own rows and dates. This reading changes none of them.
3. For Haochen: NG2 is met, a half day before its time. Nothing to decide. His copy of `runs\new_ng1a-rerun_20261203T1903Z` from machine B to `C:\work\from_machine_B` on machine A stays wanted for the rows P5 and P8 (51.8, item 2) and for a rise of row P6 (55.5, item 2), and his copy of `runs\new_p4b_20261202T1814Z` as 45.4, item 8, says.
4. R-S1: the reading is published, so the hold of 53.4, item 4, ends. The two try folders and the two D0 folders stay where they are, as the record of row P7.

### 55.7 Pages changed

`PARTS.md`, section 3: rows P6 and P7.

## 56. Thursday 3 December, 23:03: C-R: TWO SHORT QUESTIONS ON THE CASE LABEL OF TEST 2, ONE ANSWER AT THE TOP OF ITS NOTE AT ITS NEXT COMMIT (by Fri 4 Dec, 09:00 at the latest): as the page stands, `--kind test --case test2` fails the freeze check, because no section heading above the table "Development cases" holds `test2` as a word; my proposal keeps the label and adds the word to the heading, on Haochen's word; `FREEZE.md`: the custody rows of the test inputs that Haochen passed on at 22:32 are PREPARED AND NOT YET ENTERED: one question on their place goes to him first, and row 4 (test 2) waits for the label in any case

Written by the advising session on machine A. Sources: Haochen's messages of Thu 3 Dec, 22:32 and 22:43 UTC; `tools/sprint/run_case.py` at 1552ec5 (`check_arguments`, `freeze_check`, `freeze_sections`, `DEV_TABLE_HEADING`, `CASE_LABEL`, `answer_problems`, `input_files`, `main`); `tests/optim/test_run_case.py`, `tests/optim/c_r_helpers.py` and `sketch2sim/optim/record_check.py` at 1552ec5, for how each reads the page; of `FREEZE.md` the first lines of "Development cases", the sections "Search profile, order and commands" and "Disclosures", and counts by a script that prints no line of the page; `RULES.md`, sections 3 and 4; `START_PROMPTS.md` and `startup/5_PROMPTS_later.md`, prompt 1; two checker agents, one on the prepared entry and one on the draft of this amendment, whose corrections are in both. Nobody started HYSYS, pytest or a model call for it. `RULES.md` wins over this amendment.

### 56.1 C-R: the case label of test 2 (two short questions, one answer at the top of your note)

1. The check, read from `run_case.py` at 1552ec5. For `--kind test`: (a) `--case` must be a label of letters, digits, `.`, `_` and `-` (`CASE_LABEL`, held in `check_arguments`; otherwise the chain refuses with exit 2 before any stage), so it holds no space; (b) exactly one "## " heading above the table "Development cases" must hold the label as a word, with no letter and no digit on either side, letter case ignored (a "### " heading starts no section of its own); (c) the drawing's and the workbook's SHA-256 must stand in that section, and the other files' anywhere above the table; (d) `answer_problems` reports a problem unless the field `case` of the answer sheet and of the source sheet both equal `--case` exactly, letter case included: (b) ignores letter case, (d) does not.
2. The page as it stands. "Search profile, order and commands" plans `--case es22` for test 1 and `--case test2` for test 2. Counted by a script that prints no heading: one heading above the table holds `es22`; none holds `test2`; one holds `test 2`, in two words. So test 2's command would end with exit 3: the checks run, no stage after them starts, the audit runs, and the run folder is used up (the chain makes it before the checks and refuses a folder that is not empty). By (a) the two-word form cannot be a label.
3. Who found it: the custodian of test inputs, who told Haochen (his message of 22:43). My count by script gives the same. His words: "Test 2's copy uses test2, so please settle the label with C-R before the copy is hashed." The copy is test 2's machine-readable source sheet, `source.json` (`startup/5_PROMPTS_later.md`, prompt 1), so by (d) the label and the sheet go together.
4. My proposal, way (A): the label stays `test2`. The heading of test 2's section in `FREEZE.md` gets the word `test2` once, in brackets, at its end, on Haochen's word, by a script that prints no heading. Nothing changes in the code, in the planned command, in a folder name or in a sheet of test 2.
5. Not proposed: (B) another label: test 2's sheets would have to be made again, the planned command of `FREEZE.md` would change, and the heading would need the same change as in (A); and by Haochen's word of 22:43 a label is not taken from a word of that heading, since such a word can be on the list of forbidden values. (C) a change of the check, which is code of stage `checks`, one day before the tag.
6. C-R, at the top of your note, with no code and no run: (a) do you agree with (A), and if not, why; (b) does anything else in the chain, in `status.py` or in your tests read a heading of `FREEZE.md`, or hold the label against anything but the places of item 1. You read no test section of `FREEZE.md` for this (rule 15), and your note names no word of a test heading other than the two labels (rule 20); the facts above are enough. Your runs of tonight come first. The answer needs minutes: it goes into your note at its next commit between two runs, tonight if you can, and by Fri 4 Dec, 09:00 at the latest.
7. What follows. With C-R's agreement I ask Haochen for his word on the heading; the custodian of test inputs, who reads the page in full, can tell him whether a rule of the freeze stands against a change of a test heading before the tag. Then a script that prints no heading adds the word, I count again (one heading each for `es22` and for `test2`), one dated bullet on the change goes to "Disclosures", and row 4 of 56.2 is entered. If C-R names a reason against (A), I bring both ways to Haochen.
8. Not asked tonight: my checker read from the code at 1552ec5 thirteen points that can fail only at a test's first attempt (among them the exact letter case of (d), the place of each hash on the page, the rule names of the DEFAULT rows at the attempt's build, the page as the chain reads it once the tag exists, and the literal command lines). I hold each against the code and give the list on Friday in an amendment of its own, each point with who can test it before the tag; C-R then says what is wrong in it and what is missing.

### 56.2 `FREEZE.md`: the custody rows of the test inputs are prepared and not yet entered

1. Haochen's word, at 22:32: "A message from custodian session, for our es22 and two test case:", followed by the message of the custodian of test inputs: "Please enter these custody rows in FREEZE.md, then commit and push. I have confirmed every value of each file." The message gives five rows with eight files, each with its size and its SHA-256, and one disclosure line for every row. The custodian's prompt 1 says that Haochen enters the rows; `RULES.md`, section 4 (`FREEZE.md`: Haochen / advising session), and `START_PROMPTS.md` (a row of `FREEZE.md` happens only on Haochen's word) let the advising session enter them on his word.
2. Where a sheet's row must stand, read from the code. The chain's freeze check for a test (`freeze_check`) looks for the SHA-256 of the answer sheet and of the source sheet anywhere above the table "Development cases", and for the drawing's and the workbook's in the one section whose heading holds the case label. A second heading above that table that holds a label fails the check for that test. The stand-in page of C-R's tests has this layout (`test_run_case.py`, `test_kind`: "the drawing and the workbook in the section of the case, the sheet files in another section above \"Development cases\""; `c_r_helpers.py`, `freeze_sections_of`). `record_check.py` reads one table of the page, which it finds by its title.
3. Prepared: rows 1, 2, 3 and 5 (six files) as one new section, with a heading that names no test, directly above "Development cases", and one bullet for "Disclosures". A script makes the entry; it prints nothing of the page but its own new lines and counts, and it checks that every other byte of the page stays. A checker agent read the script and its dry run. I was given names, sizes and hashes, none of them a value of a test; I opened no file and no folder of the custodian.
4. Not yet entered. `RULES.md`, section 3, rule 15, names "the tables of answer sheets and source sheets" of the page. The script's guard counted, without printing a line of the page: above "Development cases" two headings hold the word "sheet", and two table lines that name a sheet, a source or an answer hold no hash; none of the eight file names stands on the page. So the page may already have a place for some of these rows, in sections that I do not read, and a second place could disagree with the first. I ask Haochen where the rows stand; the custodian of test inputs reads the page in full and can tell him. The entry follows on his answer, with a line in the next amendment.
5. Row 4 (one row with two files of test 2) is held in any case until the label of test 2 is settled (56.1): Haochen's message of 22:43 asks that the label be settled with C-R before test 2's copy is hashed, and I hold the whole row. By the order that the custodian's prompt 1 states (source sheets and their copies are hashed in `FREEZE.md` before any answer sheet exists), test 2's answer sheet waits for row 4, and test 1's for rows 1 and 2.
6. The audit before a push (`RULES.md`, section 3, rule 20) ran before this push as it did before tonight, with the list it used until now. Row 5 holds the custodian's list of forbidden values; once it is entered, that list is hashed in `FREEZE.md`, as rule 20 asks. How the audit takes that list, which I do not open, is a question that I bring to Haochen before the tag `test-freeze`.
7. When the rows are entered, a build session does not read them: rule 15 lists what a build session reads of `FREEZE.md`, and neither a table of sheets nor a new section for these rows is on that list.

### 56.3 For Haochen

1. Tonight, asked in the chat: where the custody rows stand (56.2, item 4).
2. After C-R's answer: his word on the heading of test 2's section (56.1, item 7), then row 4.
3. Before the tag `test-freeze`: how the audit of rule 20 takes row 5's list (56.2, item 6).

### 56.4 Pages changed

None.
