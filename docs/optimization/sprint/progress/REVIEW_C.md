State: read `sprint/int-gen-1` at 5da8789 (build of Wed 2 Dec 18:12; detached in `C:\work\wt_c_review_code`; areas 1 and 4 were read at 7446ff5, and each finding was checked again at 5da8789); areas 1 and 4 done, area 2 in progress; 2026-12-02 18:15 UTC (read with `date -u`).

# REVIEW_C: the outside reviewer's note (machine C)

Branch `sprint/c-review`, folder `C:\work\wt_c_review`. Code read in `C:\work\wt_c_review_code` (made once with `git worktree add --detach`; nothing is edited or committed there). Rules: `RULES.md` section 4 (the reviewer's row) and amendment 16C. This note sends nothing to any stream: the advising session reads it and passes on what it accepts.

## Resume

- The pages: `origin/sprint/dec7` moved from c75f8ad to 14b5602 (amendment 19A) at about 18:10. Since then the copies in this folder are older than the head: read every file of `docs\optimization\sprint` (this note excepted) only with `git -C C:\work\wt_c_review show origin/sprint/dec7:docs/optimization/sprint/<file>`, after a fetch, and read no diff of them that shows old lines. Read at c75f8ad: `RULES.md`, `STRUCTURE.md`, `ACCEPTANCE.md`, `KNOWLEDGE_FLOW.md`, `USER_SHEET.md`, `PARTS.md`, `briefs/AMENDMENTS.md` 10 to 19. Read at 14b5602: the lines that 19A added to `RULES.md`, `STRUCTURE.md` and `ACCEPTANCE.md`, all of `ACCEPTANCE.md`, and amendment 19A. Of `FREEZE.md` only the section "Development cases" (19A changed only its Disclosures, which I do not read).
- The development cases: read from `origin/sprint/custodian-cs4-sheet` (c68fdf3; cs4 and its separation section, version 2) and `origin/sprint/c-r-rehearsal` (82ce4b1; Oracle 3). The same files stand at 5da8789.
- Areas: 1 code for one case on the chain's path; 2 pre-feeding; 3 named stops; 4 the acceptance checker against `ACCEPTANCE.md`; 5 records of `PARTS.md` section 3; 6 tests that a wrong implementation would pass.
- Done: area 1 (at 7446ff5; R1 to R4). Read on the path, with no finding beyond those below: `tools/sprint/run_case.py` (stage list, flags, deadlines, checks, prompt audit; it holds no case value), `spec_loop/stage.py` (start pair, feed read, export parts), `spec_loop/templates.py`, `spec_loop/column_step.py`, `spec_loop/case.py`, `spec_loop/values_agent.py` (reader prompt), `spec_loop/d0_driver.py` (package aliases, column draw, utility rule, condenser type), `spec_loop/accept.py` (export parts), `plain_base.export_chain`, `agents/basis_agent.py` (package list, stage hint), `agents/instructions/basis.md`, `case_basis.py` (column rules), `reaction_step.py` (kinetics conversion), `completion.py` (the two reactor members), `agents/a1_slots.py`, `screening_sizing.py` (type table), `run_search._default_engine`, `metrics_engine.py` (cs4 branches). The closed lists that `STRUCTURE.md` sections 1 and 11 state (two packages, the bed menu, one column, the template types) are not repeated as findings.
- Done: area 4 (R5 to R11). A read-only review agent of this session read `acceptance.py`, `gate.py`, `plain_base.py` and `record_check.py` against `ACCEPTANCE.md` line by line at 7446ff5; I checked each of its findings in the code myself, and again at 5da8789 (none of these four files changed). Its table: B1 to B4, M1 to M6, section 3 points 1, 2 and 6, section 4 point 3 (apart from R6), section 5 (apart from R5) and section 8 entries 1 to 4 and 6 are built as written; the reviewer agent cannot change `accepted` or the exit code; `run_case.py` never passes `--bench`; `acceptance.py` holds no case name and no case number.
- Running: one read-only review agent each for areas 3 and 6 (started 17:58 UTC). Told at about 18:12 to read the pages only at 14b5602 and to check their findings at 5da8789. Their findings enter this note only after I check each in the code.
- Next: area 2 (a search of the chain's prompts, default tables, bounds, start values and tests for the development cases' comparison-only values; in progress), then area 5; then areas 3 and 6 from the agents.

## Findings (the 20 most serious; most serious first)

### R1. should fix: the column's start assumes the product leaves at the top
- Where: `sketch2sim/optim/spec_loop/stage.py:815` (`keys_of`), with `spec_loop/templates.py:470` (`start_pair`) and `spec_loop/column_step.py:192` (`fallback_params`); `case_basis.py:17` (the column rules take every `x` as the light key's fraction).
- Objection: the start pair takes the product component as the light key that goes overhead: the heavy key is "the component that boils next above it", and the distillate rate is D = F z / x_D. A product drawn at the bottom gets either the named stop `no_heavy_key` (whenever the product is the heaviest component, as in any binary column whose heavier component is the product) or a start that sends the product's whole flow overhead. D0 traces the right draw (`d0_driver.py:962`, `_column_draw`), and since 5da8789 the fork build's reader also keeps each column product's role (`d0_driver.py:552` to 555), but the start never reads either. The heavy key is also chosen among all components of the case, not among those in the column's feed. Severity: a blocker for any test whose product leaves at the bottom; I may not read the tests to tell.
- Evidence: read `stage.py` 815 to 861 and 1145 to 1199 (`keys_of(component, boiling)`, then `start_proposals(..., x_distillate=purity, ...)`); `templates.py` 470 to 491; `column_step.py` 192 to 220; `d0_driver.py` 962 and 1225 to 1250 at 5da8789 (each D0 specification carries its `draw`). A grep of `stage.py` for `draw`, `bottom` and `role` finds nothing on the start's path. All three development cases take the product overhead (cs4 and its separation section: benzene; Oracle 3: n-Pentane, stream `10`, its lightest component), so no run has met a bottoms product.
- Owner: B-S1 (`stage.py`, `templates.py`, `column_step.py`); C-CB if `case_basis.py`'s rules are to take a bottoms key.
- Request: B-S1, read the side of the product's draw (the column product role that `_column_draw` reaches) into the start pair. For a product at the bottom, take the product as the heavy key, the next lighter component of the column's feed as the light key, and the distillate from the light key's balance; or, until that rule exists, make "product at the bottom" its own named stop with a question. Add a stand-in test: a binary column whose heavier component is the product, which today's start fails.

### R5. should fix: a base whose only gate label is `balance` is not searchable, against `ACCEPTANCE.md` section 3, point 4
- Where: `sketch2sim/optim/acceptance.py:1154`; `plain_base.py:922` and `:996`.
- Objection: Haochen's decision of 16:50 (section 3, point 4; section 8, entry 5) makes such a base searchable, with exit 0. The checker reads SEARCHABLE yes only for the status `ok`, so the chain stops with exit 14 before `export`, and a test whose base fails on the balance alone gets no search. The page lets `check_folder` refuse `balance` until this code exists, so the stop is safe, but the decided rule is not built. Whoever builds it meets a trap: the gate record keeps one label, the first of `LABEL_PRECEDENCE`, and `balance` ranks above `spec_not_met` and `no_product`, so `failure_label == "balance"` does not prove that `balance` is the only label.
- Evidence: `searchable = bool(gate_pin) and gate_pin.get("status") == "ok"` (line 1154); `check_folder` requires `gate_status` and the gate record's `status` to be `ok` (lines 922 and 996); `gate.py` 191 to 201 and 1309 (one label kept). Found by the area 4 agent; checked by me.
- Owner: A-S1.
- Request: A-S1, build the rule in `judge`, `check_folder` and `export_chain` together. Decide "only `balance`" from the gate's hidden reads (the purity reached, the product flow above zero), not from `failure_label` alone. Stand-in tests that fail first: `balance` alone gives exit 0 and SEARCHABLE yes; `balance` with an unmet purity gives 14.

### R6. should fix: the builder's claim names the energy streams and extra reads that both gates judge, and the checker compares neither
- Where: `sketch2sim/optim/acceptance.py:550` (`claim_problems`) and `:686` (`checked_claim`); `gate.py:1037` and `:1040`; `acceptance.py:1701`.
- Objection: `ACCEPTANCE.md` section 4, point 3 says the checker trusts no file that the builder wrote. But the claim's `energy_streams` and `extra_reads` go unchanged into both gates, into the lookup plan and into the checked `gate_inputs.json` that the base and the search take. A claim that leaves out an energy stream whose duty is unknown avoids the label `sentinel` and can read SEARCHABLE yes. The page's list of compared fields (columns, Recycles, feeds, products, component order, product, pin) leaves these two out, so code and page share the gap.
- Evidence: `claim_problems` compares only the listed fields; `checked_claim` replaces only the weights and the pin; the gate reads `_duty_read(e) for e in inputs.energy_streams` and `inputs.extra_reads`; the checker already holds the D0 record's energy streams (`places.energy_streams`, line 509). Found by the area 4 agent; checked by me.
- Owner: A-S1; the advising session for the page.
- Request: A-S1, build `energy_streams` from the D0 record (the main flowsheet's energy streams and the one column's condenser and reboiler) and `extra_reads` from D0's read terms, and count any difference of the claim as `gate_inputs_mismatch`. Advising session, add the two fields to section 4, point 3.

### R2. should fix: the search command's cost engine is a bench module with branches on cs4 by name
- Where: `sketch2sim/optim/run_search.py:793` (`_default_engine` returns `metrics_engine.MetricsEngine(..., costing_scope="screening")`); `metrics_engine.py:1241`, `:1803`, `:2505`.
- Objection: amendment 19, 19.3 D1 (confirmed by Haochen with 19A, C3) makes `metrics_engine.py` a bench module, and `STRUCTURE.md` section 10 keeps bench modules off the path; at 5da8789 the search of record still builds its engine from it. The engine computes a strict CapEx beside the screening value only when the plan's unit set equals `sizing.CS4_COST_TABLE`'s (line 1241), and a purge-combustion CO2 only for a tee split to `S16` with the variable `purge` (lines 1803 and 2505). These reach the breakdown, not the three objectives (lines 2024 to 2057), so a cs4 run's record differs from another case's by case identity, not by its inputs. `STRUCTURE.md` section 10 lists these names; the finding stands until they leave the path.
- Evidence: read `run_search.py` 758 to 799; `metrics_engine.py` 1239 to 1250, 1799 to 1830, 2024 to 2057, 2500 to 2521. `sketch2sim/optim/cost_engine.py` does not exist at 5da8789; A-S2's step (0) (3ae71ef, the manifest's utilities in `screening_sizing.py`) is in.
- Owner: A-S2 (19.3 D1 and D2); A-S1 (19.3 D3).
- Request: tracked by amendment 19, 19.3, steps (2) to (4). A-S2, land `cost_engine.py` and E1's admission by scope; A-S1, point `_default_engine` at it. Until then, every `PARTS.md` row that runs the search says that its engine is a bench module.

### R7. should fix: a claim that names a stream the D0 record lacks ends the check with exit 8, not 13
- Where: `sketch2sim/optim/acceptance.py:1553` to 1555; `base_lookup.py:76`; `gate.py:1490` to 1492.
- Objection: section 4, point 3 and section 8, entry 1.3 make every mismatch "not accepted", exit 13. The checker runs both gates on the claim whatever its problems are. A claim that names a column, Recycle, feed, product or pin stream outside the D0 record makes the lookup raise `LookupError`; the gate re-raises any error that is not a COM error or a timeout, and the check ends with exit 8 and no `acceptance.json`.
- Evidence: `if claim is not None:` then `reader.gate(...)` twice, with `problems` unread; `raise LookupError(f"the base folder's lookup serves no {word} named {name!r}")`; `if not (is_com_error(error) or is_timeout(error)): raise`. Found by the area 4 agent; checked by me.
- Owner: A-S1.
- Request: A-S1, when the claim has problems, record both gates as "not run" (or run them on inputs taken from the D0 record), and end with 13 and `gate_inputs_mismatch`. Stand-in test: a claim with a foreign stream name.

### R8. should fix: a case that has lost a Recycle or its column ends the check with exit 8, so B2 and B3 cannot fail it
- Where: `sketch2sim/optim/acceptance.py:1341` and `:1354` (unguarded lookups in `LiveReader.read`), called at `:1551` outside any `try`.
- Objection: B2 ("the Recycles of the case are those of the D0 record") and B3 should fail such a case with 13. The reader looks up each Recycle and the column by name before `read_case` lists the operations, and a missing object raises out of the check: exit 8, no verdict. The bench copy (c) of section 6 deleted a leaf unit, so this path never ran.
- Evidence: `flowsheet = self.lookup("column_flowsheet", column.name)`, `op = self.lookup("recycle", recycle.name)`; B2's comparison (line 812) and `read_case` (line 1361) come after them; only the read after the reopen is caught (lines 1561 to 1569). Read only; HYSYS's behaviour on a missing name was not run. Found by the area 4 agent; checked by me.
- Owner: A-S1.
- Request: A-S1, run `read_case` first and read a Recycle or column that the case lacks as absent, so that its line fails. Stand-in tests: a deleted Recycle fails B2, a deleted column fails B3, each with exit 13.

### R9. should fix: nothing checks again that the base's gate files are the checker's
- Where: `sketch2sim/optim/record_check.py:915` to 930; `acceptance.py:1215` to 1235.
- Objection: section 4, point 3 and `STRUCTURE.md` 4.8 put the checker's `gate_inputs.json` and `gate_record.json` into the base, not the builder's. `export_chain` takes them from the accept folder, but `acceptance.json` hashes only the claim, and `record_check` never reads either file, so its PASS does not cover this link.
- Evidence: the word `gate_inputs` does not occur in `record_check.py`; the fields written into `acceptance.json` (lines 1215 to 1235). Found by the area 4 agent; checked by me.
- Owner: A-S1.
- Request: A-S1, `record_check` FAILs unless `base/gate_inputs.json` and `base/gate_record.json` are byte copies of the files in the accept folder that `acceptance.json` names.

### R3. note: a liquid-phase or reversible reaction is a named stop that `STRUCTURE.md` section 11 does not state
- Where: `sketch2sim/optim/reaction_step.py:302` (`GAS_REGIMES`), `:304` (rate per bed or reactor volume only), `:318` (one frequency factor and one activation term per set), `:353` (`phase=VAPOUR_PHASE`); `design_basis.py:430` (`regime` is `homogeneous_gas`, `heterogeneous_catalytic` or `unknown`).
- Objection: the reaction step builds only forward power laws in the gas phase: a liquid-phase reaction, a reaction rate given per catalyst mass or void volume, or a law with a reverse term stops with a question. That is a named stop, not a silent skip, but section 11, item 3 says only "kinetics that the user gives, in plug-flow beds", so a reader of the paper would not know that cs4's kind of reaction (gas phase, catalytic, irreversible) is the only kind the step builds.
- Evidence: read `reaction_step.py` 40 to 70 and 296 to 354; `design_basis.py` 424 to 470.
- Owner: R-S1 (`reaction_step.py`); the advising session for `STRUCTURE.md` section 11.
- Request: advising session, add to `STRUCTURE.md` section 11, item 3: "gas phase only; forward power laws only; rate per bed or reactor volume only (`reaction_step.build_law`)".

### R4. note: the basis instruction picks cs4's bed arrangement from the reactor's inlet pattern
- Where: `sketch2sim/optim/agents/instructions/basis.md:26`.
- Objection: "Choose two beds with a cold-shot mixer between them only when the reactor has exactly two inlets, one of which is a cold shot" is cs4's arrangement written as a rule of the drawing's pattern. So the two-bed answer on cs4 (`PARTS.md` P2: R-101 `conversion_reactor_as_two_beds`) follows from the instruction and shows no choice of the agent. A reactor with two reactant feeds and no cold shot has no line (`conversion_reactor_as_pfr` takes every feed: `completion.py:1450`).
- Evidence: read `basis.md` lines 21 to 31; `completion.py` 1372 to 1480. `KNOWLEDGE_FLOW.md` item 8 says the menu was made for cs4, not that the instruction picks from it by pattern.
- Owner: B-S2 (`basis.md`); the advising session (`KNOWLEDGE_FLOW.md`, `PROMPT_READING.md`).
- Request: B-S2, give `basis.md` a line for a reactor with several feeds and no cold shot. Advising session, say in `KNOWLEDGE_FLOW.md` item 8, and in `PROMPT_READING.md` when it is written, that `basis.md` line 26 fixes the bed count from the inlet pattern.

### R10. note: the search's folder check takes a bench or unsearchable acceptance
- Where: `sketch2sim/optim/plain_base.py:569` (`_check_acceptance`).
- Objection: `check_folder`, the search's entry check, asks of `acceptance.json` only its format, `accepted` and the case's hash. An `inputs_check` of `"bench"` or `searchable` false passes it; only `export_chain` (lines 1336 to 1342) and `record_check` (line 920) refuse them. Today the gate-status checks of `check_folder` stop an unsearchable base anyway; a bench acceptance is stopped only by `record_check`, after the search.
- Evidence: read lines 569 to 581. Found by the area 4 agent; checked by me.
- Owner: A-S1.
- Request: A-S1, `_check_acceptance` also requires `inputs_check == "ok"` and `searchable` true.

### R11. note: B5 counts a value unknown before and after as equal, and B1, B2 and B4 are read by the checker's own reader
- Where: `sketch2sim/optim/acceptance.py:883` (`_close`: `return a is b` for two unknowns) and `:1336` to 1360.
- Objection: section 1 asks that each value read again equals the value before; an unknown on both sides passes B5 without a word. Section 1 also says B1, B2 and the flow of B4 are read through stage 1 of `gate.run_gate`; the code reads them itself and uses the gate for M1 only. The pass rules still hold, but the gate's idle test also reads each column's `SolvingStatus`, and B1 does not.
- Evidence: read lines 883 to 909 and 1331 to 1360; `gate.py` 1087 (`SolvingStatus` read per column) and 1198 to 1205 (the idle test). Found by the area 4 agent; checked by me.
- Owner: A-S1; the advising session for the page.
- Request: A-S1, name such values in B5's detail. Advising session, say in section 1 which reader decides B1, B2 and B4.

## Answered or moved

- From the area 4 agent: the three benchmark rules in `acceptance.py` (M4 the worse of its two parts; M1 the worse of its two parts for a case with no reaction; CONVERGED ONLY yes on a sign `fail` of M4, lines 1037, 1076 to 1078 and 1120 to 1124) ran ahead of `ACCEPTANCE.md` at c75f8ad. Answered: `ACCEPTANCE.md` at 14b5602 holds them (section 2, M1 and M4; section 3, point 2; section 8, entry 6; amendment 19A, C7), and 7446ff5 holds d87a0fb. Left: the code's comments cite "ACCEPTANCE.md, section 8; amendment 19"; they could cite entry 6 and 19A.
- From the area 4 agent, too small for the list (A-S1): the module text of `acceptance.py` (lines 29 to 31) still says the weight rule waits for Haochen's word, which section 8, entry 3 records at 15:53; a wall deadline inside a read block ends with exit 4 (`SessionTimeout`), not 11.
