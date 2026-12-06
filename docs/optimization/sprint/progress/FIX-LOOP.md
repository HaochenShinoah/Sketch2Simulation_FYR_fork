# FIX-LOOP progress (machine A, branch `sprint/fix-loop`)

## RESUME HERE (Sun 6 Dec 2026, written 16:58 UTC)

**WHERE FIX-LOOP STANDS.** Build session FIX-LOOP of amendment 205 (205.3), started by the advising session at about 16:08 UTC. Worktree `C:\work\Sketch2Simulation_FYR_fork\.claude\worktrees\fix-loop-39c742`, branch `sprint/fix-loop`, cut from the ruled commit `9a0297f` (head of `sprint/b-s2-limit23`). Read: `RULES.md` whole; amendments 199 to 205 at the tip of `sprint/dec7` (205 at c3189b9b, read at about 16:25 UTC). My files: `sketch2sim/optim/spec_loop/case.py`, `answers.py`, `stage.py` and `sketch2sim/optim/gate.py` (gate.py unchanged). No HYSYS started, no model call made.

**DONE (each pushed):**
1. Task 1, the DEFAULT-row fault: `c51cae67` (the stand-in tests, failing at 9a0297f for the fault alone: 27 of 27), `2974dd2f` (the mend).
2. Task 1, the pure readers on the eight opened sets: run in-process, no HYSYS; results in the section "The eight sets' sheets" below.
3. Task 2, the gate's product check before the first round: `a89d3cc8` (the stand-in test, failing at 9a0297f for the fault alone), `8fb6c981` (the change).
4. Task 2, the cure of the product check: analysed, NOT BUILT (the order: only on the advising session's message); the section "Task 2: the cure" below.

**TEST COUNTS.** `tests/optim/test_fix_loop_default_rows.py` 28 passed; `tests/optim/test_fix_loop_gate_early.py` 1 passed; my area's files at `2974dd2f` (`test_fix_loop_default_rows.py` and 14 existing files: `test_spec_loop_case`, `_answers`, `_answers_check`, `_stage`, `_pressure_record`, `_feed_ids`, `_named_stops`, `_general_case`, `_values_agent`, `_composition_wiring`, `_round0_lines`, `_free_rounds`, `test_run_case`, `test_agents_basis`) 929 passed; the whole of `tests/optim` at `8fb6c981`: see the section "The whole suite".

**EXISTING TESTS CHANGED:** none. The files `fake_hysys.py`, `conftest.py` and `fixtures/` are unchanged.

**NEXT.** The advising session's word on the cure of task 2 (and the NT2 run folder it needs, below); a quick HYSYS test of a set with DEFAULT rows (T2 or ES22) at `8fb6c981`, if the advising session wants one.

## Task 1: a sheet row that carries no value (a DEFAULT row)

**The fault.** A DEFAULT row carries no `value` (null, or no key) but may carry a unit. `case._kpa` did `float(entry["value"])`: stage `loop` ended with a TypeError (a KeyError where the key is absent).

**Every reader of an entry's value, in my files (each now reads a DEFAULT row as no value):**
- `case._kpa`: None for a row without a value.
- `case.absolute_pressures`: a gauge DEFAULT row is neither converted nor listed as an error (it listed a TypeError).
- `case.answers_by_slot`: a DEFAULT row fills no slot and enters no derivation (it filled feed flow and composition, outlet temperatures and pressures, the column's parts, the purity); `relate_condenser` holds no vessel without a value; `derive_drops` reads pressures through `_kpa`.
- `answers.AnswerSheet.package` (KeyError) and `components` (held None): a DEFAULT row gives none.
- `stage.needs_conversion`, `feed_compositions`, `molar_feeds` (TypeError on `dict(None)`): no DEFAULT entry reaches them now; an answered mass flow with a DEFAULT composition is the existing named stop `feed_conversion`.
- `stage`, the product's purity (`float(...)`, TypeError): `sheet_purity`, a purity without a value is D0's existing named stop `stage_inputs_missing` (no new stop, 205.3, item 3).

**What the rule the row names does (the format: the user gives no value, the rule applies).** A DEFAULT row of a pressure drop that names the drop's slot (the mapping of an answered drop), where no answer and no derivation fills the slot, is kept in `SlotAnswers.defaults` with the row of `defaults.csv` its rule names; `stage.named_defaults` gives the slot that row as its DEFAULT where `Slot.default_rows` holds it (an exchanger may thus take HX-DP in place of its service row HX-DP-PHASE), and the fill and the fallback take it as for any slot without an answer. Every other DEFAULT row is listed in `unmapped` (so in `loop_result.json`'s `answers_unused`) with why: no defaults.csv row gives a temperature, a pressure, a flow, a composition or a purity, so a slot those would fill stays open as before. What D0 takes (stage count, feed stage, condenser type, package, components) is D0's, as before.

**What could break for cs4, its separation section and Oracle 3.** Nothing that I can find: none of their sheets holds a DEFAULT row (checked), and for a sheet without one the mapping is unchanged (the guard test `test_a_sheet_without_a_default_row_maps_as_before`). `slots.json` gains the key `defaults` (empty for them) and the event `slots` the key `defaults`; no test or reader pins either.

**Faults found in other sessions' files (read only, reported, not changed):**
- FIX-D0D, `spec_loop/d0_driver.py`, `condenser_type` (about line 1605 to 1616): where the sheet's column holds a `condenser_type` entry, it returns `str(answer["value"])`, so a DEFAULT row gives the text "None" (a KeyError where the key is absent). It feeds `case.partial` and the basis agent's seam (`agents/basis_agent.py`, about lines 382 to 384 and 2512). The mend there: read an entry without a value as not given. No opened set holds a DEFAULT condenser type.
- `agents/basis_agent.py` (`copy_from_sheet.given`) and `spec_loop/values_agent.py`, `free_rounds.py`, `reflux_fold.py`, `writer.py`, `step_calls.py`, `web_values.py`: no reader that fails on a DEFAULT row.

## The eight sets' sheets (the pure readers, in-process, no HYSYS)

A scratch script (not committed) ran on each set's `answers.json` and `source.json`: `load_answers` as the chain's command loads it, `check_against_source`, the DEFAULT rows and whether each rule exists (`run_case.rule_exists`), `package`, `components`, `entries`, `absolute_pressures` (with `case_basis.to_kpa_abs`), `sheet_purity`, and `answers_by_slot` with `needs_conversion` and `feed_compositions` on a label-only stand-in of each set (its places from its own sheet: the readers' run, not the topology).
- At `2974dd2f`: all eight load, pass checks 1 to 6, and pass every reader: no refusal and no error. NT5 and NT6 each convert gauge pressures and need a mass conversion of a feed (the stage does that with the weights read).
- DEFAULT rows: T2, one (a reboiler drop, rule `defaults.csv row REBOILER-DP`); ES22, three (a condenser drop, CONDENSER-DP; a reboiler drop, REBOILER-DP; a unit's drop, VESSEL-DP). Every rule exists. Each now gives its slot the named row.
- At 9a0297f (the same script on the base's three files, restored right after): ES22 ends `answers_by_slot` with the TypeError of the fault (its DEFAULT condenser drop); T2's DEFAULT reboiler drop entered its slot without a value.
- No input fault of a set found by these readers.

## Task 2: the gate's product check before the first round

**Built.** `stage.gate_claim` builds the claim's gate inputs as `gate_inputs.json` gives them (through `_gate_inputs`: a validation error is the named stop `gate_inputs_invalid`). The stage calls it once right after the component reads (it needs the molecular weights read), before the door, the fill and round 0; `export_parts` calls the same function at release. The stand-in (the crop's chain, its sheet's product moved to the column's top product, which the crop's drawing sends on to its product cooler) stopped at 9a0297f with `gate_inputs_invalid` only after round 0 had written its values; it now stops before any write. No new gate, no new stop; gate.py unchanged.

**The cure of the product check (NOT BUILT; the advising session's call).**
- NT2's drawing names its product at the stream that leaves the drawing (the column's top product through a pump and a valve to the product arrow), and its sheet names that stream. So the stage's claim product is not among the case's products for another reason than the sheet: the case's products are the streams that no operation of D0's completed case takes in (`case.case_from_d0`, from the D0 record's `structure_operations`), while the stage names the claim's product from the fork's build (`match_stream` on the build's stream keys, then names). Either an operation of D0's case takes that stream in, or the two names differ. To tell which, I need NT2's quick-test run folder: the D0 record (`structure_operations`, `handle_table.streams` for the product's label) and the fork's `step9_topology.json`.
- The trace the brief names (the claim's product = the stream that the sheet's stream reaches downstream through units with exactly one material inlet and one material outlet, no reactor and no column) is small in stage.py (about 20 lines) but not enough alone: the acceptance checker holds the claim's product to the sheet's product stream (`acceptance.py`, about line 757) and the pin to it or to a column's purity draw (about line 769), so a moved claim product is refused there unless the checker changes too (not my file; a change of the checker's rule).
- Smallest general cure, by the cause: if the names differ, the stage takes the claim's product by the D0 record's handle of the sheet's label, as the checker does (`acceptance.sheet_stream_key` on `handle_table.streams`), a few lines in stage.py; if D0's case feeds the stream to an operation the drawing does not have, the fault is the build's or D0's, not the claim's.

## The whole suite

RUNNING since about 16:45 UTC: the whole of `tests/optim` at `8fb6c981`, one process, no parallel workers; its count follows in this note.
