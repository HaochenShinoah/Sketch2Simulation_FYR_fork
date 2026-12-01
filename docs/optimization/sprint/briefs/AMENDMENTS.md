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

**Open.** Stream A-S3 (self-correction) starts on Thursday once A-S2 has parked; its brief is not written yet.
