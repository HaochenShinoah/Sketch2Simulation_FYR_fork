# FIX-LOOP progress (machine A, branch `sprint/fix-loop`)

## RESUME HERE (Mon 7 Dec 2026, written 00:30 UTC): the whole of `tests/optim` at the code of `28cf111d`: 24 failed (the 24 known ones), 12551 passed, 5 skipped; no further build (amendment 211, 211.4, item 1)

**NO NEW FAILURE.** The 24 failed tests are the known ones of 204.2, item 1 (208.2, item 1: all in the five `test_m2_*` files). I hold no list of the known names, so I compared by file and by cause; the names stand below for a comparison by name.
- By file: `test_m2_deferred_run3.py` 3, `test_m2_first_e1_attempt3.py` 1, `test_m2_first_e1_attestation.py` 5, `test_m2_first_e1_driver.py` 7, `test_m2_run6_evidence.py` 8. That is the split of the 24 that `FIX-D0E.md` gives at `dbb23ea`.
- 20 stop on "unqualified M2 planning source" (`MissingSource` of `m2_invocation`, or an `AssertionError` that quotes it).
- 1, `test_m2_run6_evidence.py::test_verified_host_declarations_do_not_import_historical_science_into_m2`, stops on `FileNotFoundError`. It opens `.venv\Scripts\python.exe` under the worktree's root, and a worktree has no `.venv`.
- The 3 of `test_fresh_process_import_boundary` fail in their child process on `import pytest` (`ModuleNotFoundError`), for the same reason: a worktree has no `.venv`.
- No test failed with `MemoryError`, and no other test failed. The 29 tests of `tests/optim/test_spec_loop_fill_limits.py` are among the passed.

**THE COMMAND.** In Git Bash, from the worktree's root `C:\work\Sketch2Simulation_FYR_fork\.claude\worktrees\fix-loop-39c742`, at `06d67adf` with a clean status (its code is that of `28cf111d`; `06d67adf` changes this note alone). The output went to a file of my scratchpad.

```
PYTHONPATH=$(pwd) /c/work/Sketch2Simulation_FYR_fork/.venv/Scripts/python.exe -m pytest tests/optim -q -p no:cacheprovider
```

- One process, no workers. No HYSYS was started and no model was called. The worktree was left alone while it ran.
- Machine A's run `runs\a_int3_cs4_1` went on beside it until 23:54:27 (211.2, item 3).

**THE COUNTS.** pytest's last line: `24 failed, 12551 passed, 5 skipped, 427 warnings in 2975.95s (0:49:35)`.

**THE TIME.** Started 23:37:41 UTC on Sunday 6 December (the pytest process: 23:37:42). Ended 00:27:21 UTC on Monday 7 December. That is 49 min 35 s by pytest's count (2975.95 s).

**THE FAILED TESTS, BY NAME** (24, in the order of pytest's summary; all known):
1. `tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[first-e1]`
2. `tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[verify-first]`
3. `tests/optim/test_m2_deferred_run3.py::test_fresh_process_import_boundary[producer-first]`
4. `tests/optim/test_m2_first_e1_attempt3.py::test_third_science_and_m2_spend_the_same_c0_point_only_once`
5. `tests/optim/test_m2_first_e1_attestation.py::test_public_one_paid_first_only_and_cross_study_import_and_repeat_refused`
6. `tests/optim/test_m2_first_e1_attestation.py::test_ledger_inserted_after_preflight_is_rejected_under_its_lease`
7. `tests/optim/test_m2_first_e1_attestation.py::test_unrelated_input_name_preserves_ordinary_run6_public_evaluation`
8. `tests/optim/test_m2_first_e1_attestation.py::test_paid_comparison_uses_freshly_audited_readings`
9. `tests/optim/test_m2_first_e1_attestation.py::test_ordinary_c0_writer_cannot_enter_during_paid_evaluation_or_terminal_accounting`
10. `tests/optim/test_m2_first_e1_driver.py::test_first_e1_public_owner_pays_once_and_separate_terminal_can_only_read`
11. `tests/optim/test_m2_first_e1_driver.py::test_stale_or_foreign_context_and_tampered_producer_do_not_reach_a_session`
12. `tests/optim/test_m2_first_e1_driver.py::test_fixed_structure_refusal_keeps_no_paid_call`
13. `tests/optim/test_m2_first_e1_driver.py::test_recovery_cap_evidence_identifies_the_observed_reset_event`
14. `tests/optim/test_m2_first_e1_driver.py::test_session_must_be_the_registered_object_before_open_or_spend`
15. `tests/optim/test_m2_first_e1_driver.py::test_similar_material_objects_cannot_replace_the_single_authorized_grant`
16. `tests/optim/test_m2_first_e1_driver.py::test_measured_heater_duty_difference_preserves_the_negative_paid_row`
17. `tests/optim/test_m2_run6_evidence.py::test_only_producer_base_and_registered_inputs_can_supply_the_study`
18. `tests/optim/test_m2_run6_evidence.py::test_two_public_standin_purposes_preserve_d15_and_paid_accounting`
19. `tests/optim/test_m2_run6_evidence.py::test_verified_host_declarations_do_not_import_historical_science_into_m2`
20. `tests/optim/test_m2_run6_evidence.py::test_historical_verdict_is_independent_of_downstream_plan_compatibility`
21. `tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[old-catalogue-old-capex-first_e1]`
22. `tests/optim/test_m2_run6_evidence.py::test_exact_run6_planner_editions[study-catalogue-study-capex-first_e1]`
23. `tests/optim/test_m2_run6_evidence.py::test_changed_run6_planner_source_prevents_reconstruction[e1_wrong_source]`
24. `tests/optim/test_m2_run6_evidence.py::test_a_later_unqualified_source_keeps_its_historical_verdict`

**WHAT FOLLOWS** (211.4, item 1).
- No further build is ordered. I make no code commit on `sprint/fix-fill` without a new order; this commit changes this note alone.
- After this commit, no pytest starts on machine A until the advising session's message: machine A then runs the folder `tests` and whole cs4 (211.4, items 3 and 4; `RULES.md`, section 6).
- I push `sprint/fix-fill` alone: nothing onto `sprint/fix-int` (it stays at `1f0c308`), and never `sprint/fix-int4`, which the advising session names.
- The review's later points (211.8, item 4) come by message.

## The RESUME block of 23:40 UTC on Sunday (kept as written): branch `sprint/fix-fill`, the fill's request shows the limits and, by Haochen's word, `enters_part` (amendment 210, 210.4, item 1, with the advising session's corrections)

**WHERE.** I am FIX-LOOP's successor. I read in at 20:27 UTC; that read-in block stands on `sprint/fix-loop` at `ad75f80c`.
- Branch `sprint/fix-fill`, cut in my worktree folder `fix-loop-39c742` from `origin/sprint/fix-int` at `1f0c308` (integration 3), after a fetch. `sprint/fix-loop` is left as it is (`ad75f80c`, equal to origin).
- Files changed against `1f0c308`: `sketch2sim/optim/spec_loop/values_agent.py`, `sketch2sim/optim/spec_loop/stage.py`, one new test file and this note.
- Not changed: `run_case.py`, `reaction_step.py`, `instructions`, `defaults.csv`, `step_defaults.csv` and `free_rounds.py`.

**THE ORDER.** It is amendment 210, 210.4, item 1, given on Haochen's approval of 210.1, item 2. I read it at `sprint/dec7` `25f9e70`.
- The advising session's message of late evening on Sunday 6 December brings eleven corrections of 210.3 and 210.4, item 1. Amendment 211 is to carry them. Where that message and 210 differ, the message decides.
- The corrections came after my first form was built. That form was never pushed, so I withdrew it and built the corrected form, tests first.
- Haochen's word on the fourth key, typed on the advising session's question whether he approves `enters_part`: "Yes, add it" (relayed at 23:18 UTC). The eleven corrections stand with it. I built the key on top of the corrected form, tests first, in two new commits.

**THE KEYS THE BUILD SHOWS** (in the user prompt of the stage's one fill call; `FILLER_SYSTEM` and `FILLER_SCHEMA` are unchanged).
- With at least one limit in `plan.limits`, after `defaults` (and before `unsolved` and `repair_menu` when a report is given):
  - `limits`: one row per `Limit`, with its six fields under their own names, in this order: `id`, `quantity`, `unit_label`, `bound`, `value`, `unit`. No provenance and no citation.
  - `limits_note`: the fixed text of 210.3 (c).
- In each slot object that has a pair, as its last keys:
  - `enters`: the label of the limited unit that the slot's stream enters, or the sorted list of labels where it enters more than one.
  - `enters_part`, right after `enters`: the HYSYS name of the operation of that unit that the slot's stream feeds, or the sorted list of names where it feeds more than one. It stands only where `enters` holds one label and that unit is built of more than one operation.
- Without a limit, none of these keys: the request is `1f0c308`'s byte for byte (the guard).

**WHERE THE MAP IS BUILT.** In `stage.py`, at the stage's one call of `fill` in `run_loop_stage`, from what the stage already holds:
- `limited_operations(record, plan.limits)`: for each label that a limit names, the HYSYS names of that unit's operations, from D0's handle table, `record['handle_table']['units'][<label>]`: its `hysys_name`, else every `objects[*].hysys_name`. A label that the table does not hold gets none and raises nothing.
- `enters_by_slot(instances, case.units, record, plan.limits)`: for each slot, its sorted `(label, operation)` pairs, from the feeds and products of `case.units` (`UnitObjects`) and the operations above.
- The call passes `limits=plan.limits`, `enters=enters_by_slot(...)` and `operations=limited_operations(...)`. In `values_agent.py`, `filler_prompt` turns each slot's pairs into `enters` (`entered`) and `enters_part` (`entered_part`).

**COMMITS** (on `sprint/fix-fill`, after `1f0c308`):
1. `fdd7a361` and `d96b790a`: the first form, by 210 as written (its tests, then its change). Superseded.
2. `d645156a`: the first form withdrawn. The tree equals `1f0c308`'s (`git diff --stat 1f0c308 d645156a` is empty).
3. `2ee824f0`: the stand-in tests of the corrected form. At that tree (equal to `1f0c308`), 20 of 21 fail for the fault alone: no `enters_by_slot`, `filler_prompt` takes no `limits`, and the stage passes none. The guard passes there.
4. `93dec1df`: the change of the corrected form.
5. `7be36a5c`: this note's block of 23:25 UTC, now replaced by this block.
6. `45bdb4f5`: the eight stand-in tests of `enters_part`. At that commit (the code as at `93dec1df`), the 8 fail for the fault alone: `filler_prompt` takes no `operations`, and the stage passes none. The 21 earlier tests are unchanged and pass there.
7. `28cf111d`: the change of `enters_part`.
8. This block. The whole suite's count follows by a later commit.

**WHAT THE CHANGE DOES** (the diff against `1f0c308`: `stage.py` +74, `values_agent.py` +85 and -3, the test file +669).
- `values_agent.py`:
  - `LIMIT_KEYS` holds the six field names; `limit_rows` shows each row with these keys alone.
  - `LIMITS_NOTE` holds the fixed text of 210.3 (c).
  - `entered(pairs)` gives the shown value of `enters`.
  - `entered_part(pairs, operations)` gives the shown value of `enters_part`: none unless the pairs name one label whose unit has at least two operations; then the operation's name, or the sorted list of names.
  - `filler_prompt` takes `limits`, `enters` (the map) and `operations`. Without a limit it adds nothing, whatever the map and the operations hold.
  - `fill` passes all three on as they are.
  - `FILLER_SYSTEM`, `FILLER_SCHEMA`, the reader call's texts and `fallback_fill` are unchanged. No check, send-back, named stop, gate or default row is added.
- `stage.py`: `limited_operations` and `enters_by_slot`, as in WHERE THE MAP IS BUILT, and the three keywords at the one fill call.
  - A unit's slot is matched by `SlotInstance.unit` to `UnitObjects.name`. It has a pair where a product of its unit is a feed of a limited unit's operation and its unit is not one of that unit's operations.
  - A feed's slot (its `SlotInstance.unit` is the stream itself) has a pair where its own stream is such a feed.
  - Only a direct product counts.

**THE ELEVEN CORRECTIONS, ONE BY ONE.**
1. Kept to the one call of `fill`. The report form is tested by calling `filler_prompt(..., report=...)` directly.
2. The six fields of `Limit` under their own names. One test pins all six values of a made-up row.
3. The operations come from the handle table that the stage already holds. A label that is not there gives `limits` without any `enters` (and so without `enters_part`).
4. The slots that get `enters` follow this correction, feed slots included. Where a stream feeds more than one limited unit, `enters` is a sorted list.
5. The map holds `(label, operation)` pairs. `enters_part` is shown from them by Haochen's word (THE FOURTH KEY).
6. The keys appear only when `plan.limits` is not empty. `long_order_plan` reads `plan.limits` only inside `if plan.beds:`, and that condition is not widened. A case with a reactions file but no plug-flow bed therefore shows no limit.
7. The guard is a small case made by hand: two `SlotInstance`s, two answers, one kept value and one `DefaultRow`, with no `load_defaults`, no templates table and no file of the repository.
   - Three SHA-256 literals were computed once from `1f0c308`'s code (at `d645156a`): the request without and with a report, and the texts of `fill`'s two calls (agent, system prompt, user prompt, schema and schema name of the reader call and of the fill call).
   - `FILLER_SYSTEM`, `FILLER_SCHEMA` and the reader call's texts are pinned inside the guard, so that the guard stays the one new test that passes at `1f0c308`.
   - Empty limits with an empty map, a map given but no limit, and an operations map given but no limit keep the hashes.
8. Every test listed in this correction is there (TESTS). The one test through the stage that would show `enters` or `enters_part` at a slot is left out (LEFT OUT, item 3).
9. `free_rounds.py` and the free rounds' requests are untouched.
10. Only `sprint/fix-fill` is pushed. Nothing is merged into `sprint/fix-int` or pushed onto it.
11. `tests/optim` runs once at the last commit (COUNTS).

**THE FOURTH KEY, POINT BY POINT** (the advising session's message of 23:18 UTC).
1. `enters_part` stands right after `enters` in the object of a slot whose `enters` holds one label, when that unit's handle-table entry lists more than one operation. Its value is the HYSYS name of the operation that the slot's stream feeds, or the sorted list of names.
2. None for a unit of one operation, for a slot without `enters`, or where `enters` is a list.
3. `limits_note` and `FILLER_SYSTEM` are unchanged. Without a limit the request stays byte-equal: the guard is unchanged and passes.
4. The four tests named there are in TESTS.
5. Then the tests, the push of `sprint/fix-fill` alone, this block and at most ten lines.

**TESTS** (`tests/optim/test_spec_loop_fill_limits.py`, 29 tests, made-up labels and numbers only).
- The first 21 use a made-up flowsheet:
  - A cooler feeds a heater; the heater feeds the first bed of a reactor that the handle table gives as three operations: bed, mixer, bed.
  - Into the mixer between the beds go a cooler's product, a feed stream and one product of a tee. The tee's other product feeds a cooler with a limit of its own.
  - After the reactor stands one more cooler.
- They show:
  - The whole map as the rule gives it. The heater that feeds the first bed is found. The beds' and the mixer's own slots get none. A unit whose product feeds the mixer gets `enters`.
  - A feed slot gets it where its own stream feeds the reactor, and not where it feeds the first cooler. Only a direct product counts: the cooler before the heater and the cooler after the reactor get none.
  - The tee gets the sorted list of two labels, and the limited cooler itself gets none.
  - Two limits on one unit give two rows and one `enters`. A row shows the six fields under their own names, and a `min` row passes unchanged.
  - A limit on a label that no unit has gives its row and no `enters`, as does a record without a handle table.
  - `limits_note` matches the fixed text character for character. The request gains the three keys and nothing else. The report form shows the keys beside `unsolved` and `repair_menu`.
  - The map keeps the operation each stream feeds; without an operations map the request holds no `enters_part`.
  - No provenance or citation of a made-up reactions file, read by the real `read_reactions`, reaches the request.
  - The guard and the empty-limits hash test (correction 7).
  - Three tests through the stage, with a recording `fill`:
    - On the long order's chain, a stand-in `read_reactions` gives a `Limit`. The `Limit` reaches the one fill call; the map is empty there (the fixture's handle table holds no row of the bed's unit), and the request shows `limits` and `limits_note`.
    - Without a reactions file (the crop's chain), the one fill call gets no limit and an empty map, and its request holds none of the keys.
    - The same holds on the long order's chain with empty limits.
- The 8 of `enters_part` use a second made-up flowsheet: a heater feeds the first bed of a unit of three operations (bed, mixer, bed); a cooler feeds the mixer; a tee feeds the mixer and the second bed; after the unit, a cooler feeds a limited cooler of one operation. They show:
  - The heater gets `enters_part` with the first bed's name, right after `enters`. The cooler gets the mixer's name. The tee gets the sorted list of the two operations that it feeds.
  - A limited unit of one operation gives `enters` and no `enters_part`.
  - No `enters_part` without `enters`, nor where `enters` is a list. On the first flowsheet, the heater and a feed stream get the first bed's and the mixer's names.
  - The request gains its four keys and nothing else.
  - Without a limit, an operations map changes nothing (the hashes of `1f0c308`).
  - Through the stage, the one fill call gets each limited unit's operations (none on the long order's fixture, see LEFT OUT, item 3), and its request holds no `enters_part`.

**COUNTS.**
- The new file at `28cf111d`: 29 passed. At `45bdb4f5` (the code as at `93dec1df`): 8 failed, 21 passed. At `d645156a` (a tree equal to `1f0c308`), the first 21: 20 failed, 1 passed (the guard).
- The existing test files nearest the change, at `28cf111d`, one process (the new file with `test_spec_loop_values_agent.py`, `_stage.py`, `_long_order.py`, `_general_case.py`, `_web_values.py` and `_web_step.py`): 345 passed, none failed (1 min 59 s). At `93dec1df` the same files gave 337 passed.
- The whole of `tests/optim`, once at the last commit (the code as at `28cf111d`): started after the push of this block, in the background, with the worktree left alone; its count follows in this note by a later commit. The run that the block of 23:25 UTC announced, at `93dec1df`, was stopped before its end when the fourth key came; it gave no count.

**A CHECK ON THE DEVELOPMENT BENCH** (read only, no value used).
- The input: the D0 record sample of cs4 in `tests/optim/fixtures/cs4/d0_record_sample.json`, with a made-up limit on the reactor that the record names (`R-101`). The handle table gives that unit three operations: two beds and a mixer between them.
- The result at `28cf111d`: the heater's three slots (`H-101:outlet_temperature`, `H-101:duty`, `H-101:pressure_drop`) show `enters` `R-101` with `enters_part` naming its first bed. One tee's split (`TEE_FROM_C-101A/B:splits`) shows `enters` `R-101` with `enters_part` naming its mixer between the beds. That is 4 of 28 unit slots; feed slots were not checked there. The request's top keys are `slots`, `answers`, `drawing_values`, `defaults`, `limits` and `limits_note`.

**THE PROMPT AUDIT (210.4, item 1 (d)).** I read `prompt_audit` of `tools/sprint/run_case.py` at `1f0c308`. Nothing there was changed, and the mend needs no change there. The answer: **yes, a limit's value in a request can count as a hit, by the match of its number alone.**
- What it searches: every logged prompt, for the number texts of each line of the source sheet classed comparison only or production target (any quantity, any unit). It also searches for the provenance texts and citations of 6 characters or more in the sheet files: `answers.json`, `source.json` and, when given, `reactions.json`.
- How a number matches: as a whole token, with or without final zeros. A temperature has no unit family in `_number_forms`, so only the number's own text is searched.
- When a limit's `value` is a hit: when its text equals a searched form of such a line's number, even if that line holds another quantity.
- When it is not counted: when the same text is also a form of a number of a specification line of the same source sheet. Then it is marked "also a value of the sheet".
- The limit's texts (`id`, `quantity`, `unit_label`, `bound`, `unit`) are not searched. Its provenance and citation, which the audit does search, never enter the request.
- `enters` and `enters_part` add labels and HYSYS names, and no number of a sheet. The audit reads the whole request, so digits inside such a name are searched like any digits: `_pattern` of `run_case.py` (line 2138, used by the audit at line 2507) lets a hyphen or a space stand just before a number. The labels in the slot ids that the request already shows at `1f0c308` are searched the same way.
- I opened no sheet of a case, so I have not read whether a source sheet holds such a line.

**LEFT OUT.**
1. A unit that feeds the limited unit through another unit gets no `enters` (correction 4).
2. A limit on a label that D0's handle table does not hold shows its row without `enters` (correction 3).
3. Through the stage, no test shows `enters` or `enters_part` at a slot. It would need a row of the bed's unit in the handle table of the long order's fixture, which that fixture does not give (correction 8). The map, the operations and both keys are tested by direct calls, and the fill's keywords through the stage by the recording `fill`.
4. A case with a reactions file but no plug-flow bed shows no limit (correction 6).
5. A slot whose `enters` is a list gets no `enters_part` (the fourth key, point 2).

**NOTHING ELSE RUN.** No HYSYS was started and no model was called. No set folder and no run folder was opened. Pytest ran only in this worktree (205.3, item 4; 210.4, item 1 (e)).

## The RESUME block of 18:08 UTC (kept as written)

**WHERE FIX-LOOP STANDS.** Build session FIX-LOOP of amendment 205 (205.3), started by the advising session at about 16:08 UTC. Worktree `C:\work\Sketch2Simulation_FYR_fork\.claude\worktrees\fix-loop-39c742`, branch `sprint/fix-loop`, cut from the ruled commit `9a0297f` (head of `sprint/b-s2-limit23`). Read: `RULES.md` whole; amendments 199 to 205 at the tip of `sprint/dec7` (205 at c3189b9b; nothing newer at 18:08 UTC). My files: `sketch2sim/optim/spec_loop/case.py`, `answers.py`, `stage.py` and `sketch2sim/optim/gate.py` (gate.py unchanged). No HYSYS started, no model call made.

**THE ORDERS (the advising session's message of about 17:00 UTC, over 205.3).** Three tasks, in the order 1, 3, 2, each pushed and its turn ended with `PUSHED: <commit>`. A rule for every mend: it changes nothing for a case that runs today; it acts only where today's code raises, stops or drops an answer; cs4, Oracle 2 and Oracle 3 get the same slots, writes and results; the existing tests of my area stay green unchanged; a mend that would change a development case is reported, not built.

**ITS NEWEST MESSAGE (read at about 17:40 UTC).**
- Task 3 is urgent: the column fall-back first, pushed alone, then the feed fall-back.
- The review of task 1's first form is neutral.
- Task 2 goes into the next integration as it is, with no cure.
- `stage.overhead_draw` stays as it is on this branch: FIX-D0D changes one statement there.
- The loop's column step that comes after task 3 is not built here.

**ITS MESSAGE AFTER THE COLUMN'S PUSH (about 18:05 UTC).** Two builders now work beside FIX-LOOP, on Haochen's approval of 17:38 UTC. My tasks do not change.
- FIX-D0E builds a reflux raise in the rule's call of the column step (`column_step.py`, `templates.py`, `defaults.csv`). In `stage.py` it touches two places only: the read of the defaults rows before the session, and one keyword at the call of `column_step.run`. Both are left as they are here. My hunks in `stage.py` (the purity's read, and the claim's gate inputs before round 0) are about 130 lines after the first place and far before the second.
- FIX-AGENTS builds an end of its own for the builder's free rounds (`free_rounds.py` only).
- Task 3 stays the urgent one.

**DONE (each pushed):**
1. Task 1, first form: `c51cae67` (tests), `2974dd2f` (change). Superseded by the sharpened form below.
2. Task 2, the gate's product check before the first round: `a89d3cc8` (the stand-in test, failing at 9a0297f for the fault alone), `8fb6c981` (the change). No cure (the order: the one set it stopped is mended in its own files).
3. Task 1, sharpened form: `293a659e` (the stand-in tests in the ordered form, failing at 9a0297f for the fault alone: 29 of 29), `fbcbfe95` (the change; the section "Task 1").
4. Task 3, the column: `ead67df9` (the stand-in tests, failing at 9a0297f for the fault alone: 2 of 2), `332e4b4e` (the change; the section "Task 3").

**NEXT.** The whole of `tests/optim`, once, at the commit of this note (the code as at `332e4b4e`), with the worktree left alone. Task 3's feed fall-back waits until the advising session rules on its conflict with an existing test (the section "Task 3"). It is not needed by the three sets that waited for task 3: on their kept runs, every feed answer's label meets a stream of the build by its key. The tee in `derive_drops` is reported (it changes nothing for the development cases), not built.

**TEST COUNTS.** At task 1's change: `tests/optim/test_fix_loop_default_rows.py` 31 passed (29 fail at 9a0297f; the 2 guard cases pass there too); my area, one process (every `tests/optim/test_spec_loop_*.py`, `test_run_case`, `test_agents_basis`, `test_gate`, `test_acceptance` and my two files): 2268 passed, 1 skipped, none failed. At task 3's column change: `tests/optim/test_fix_loop_sheet_names.py` 10 passed (its 2 fault tests fail at 9a0297f; its 8 guard cases pass there too); my area, one process, as above plus `test_fix_loop_gate_early.py` and this file: 2278 passed, 1 skipped, none failed.

**EXISTING TESTS CHANGED:** none. The files `fake_hysys.py`, `conftest.py` and `fixtures/` are unchanged. My own file `test_fix_loop_default_rows.py` was rewritten to the sharpened order (its first form's tests of named rows dropped, as the order drops named rows).

## Task 1: a sheet row that carries no value (a DEFAULT row)

**The fault.** A DEFAULT row carries no `value` (null, or no key) but may carry a unit. Before the mend: a row at a column's part `condenser` ended the mapping with a TypeError (`float(None)`: the drop beside the top in `relate_condenser`, or added to the condenser's pressure where no top is answered); so did a row at a flash drum whose feed pressure is known (`derive_drops`); a row at a column's part `reboiler` stayed in `by_slot` without a value, so `values_agent.fallback_fill` asked a question about it in place of taking the slot's own row.

**The mend (the ordered form).**
- `answers.carries_value(entry)`: whether an entry carries a value.
- `case._kpa`: None for an entry without a value.
- `case.absolute_pressures`: a gauge row without a value is neither converted nor listed as an error.
- `case.answers_by_slot`, in the loop over the sheet's entries right after the gauge test: an entry without a value fills no slot, enters no derivation and counts as used. It is neither in `by_slot` nor in `unmapped`, and the slot it names takes its own row of `defaults.csv` in the fill, as a slot without an answer. The rule that the row names is not read (a test pins that the slot keeps its own row where the rule names another).
- The product's purity: a purity without a value fills no slot (`case`), and the stage asks for it by D0's existing named stop `stage_inputs_missing` (`stage.sheet_purity`; no new stop, 205.3, item 3).
- `answers.AnswerSheet.package` and `components`: a row without a value gives none.
- `values_agent.py` unchanged. The first form's `SlotAnswers.defaults`, `stage.named_defaults` and the key `defaults` of `slots.json` and of the event `slots` are gone: the records are as at 9a0297f.

**Tested.** The three places the order names, each a parametrized case of a stand-in of Oracle 3's train (a flash drum of the file's own between the bottoms pump and the bottoms cooler, so that the drum's feed pressure is known): the row is neither in `by_slot` nor in `unmapped`, and the fill gives the slot's own row. Also: every quantity class at once; a DEFAULT stream pressure in `derive_drops`; a feed's DEFAULT flow and composition; an answered mass flow with a DEFAULT composition (the existing named stop `feed_conversion`); the loop stage on the Oracle 2 crop (a DEFAULT condenser drop runs; a purity without a value is `stage_inputs_missing`).

**What changes for the development cases: nothing.** Every change is behind `carries_value`, which every row of their sheets passes: no sheet of cs4, its separation section, Oracle 2 or Oracle 3 holds a DEFAULT row (checked). The guard test pins Oracle 3's mapping on the stand-in (slots by id, derivations, conversions, no listed answer) and passes at 9a0297f and after the change.

**The eight sets (pure readers, in-process, no HYSYS, rerun at the change).** All eight load, pass checks 1 to 6 and every reader: no refusal and no error. T2's one DEFAULT row and ES22's three are each neither in a slot or a derivation nor listed. The label-only stand-in has no unit types, so it cannot tell whether each row's rule names its slot's own row; on the real build the slot takes its own row either way.

**Faults found in other sessions' files (read only, reported, not changed):**
- FIX-D0D, `spec_loop/d0_driver.py`, `condenser_type` (about line 1605 to 1616): where the sheet's column holds a `condenser_type` entry, it returns `str(answer["value"])`, so a DEFAULT row gives the text "None" (a KeyError where the key is absent). It feeds `case.partial` and the basis agent's seam (`agents/basis_agent.py`, about lines 382 to 384 and 2512). The mend there: read an entry without a value as not given (`answers.carries_value`). No opened set holds a DEFAULT condenser type.
- FIX-D0D's finding 1, `stage.overhead_draw` (`roles[draw]`, a KeyError for a draw that `column_products` lacks): in my file, but FIX-D0D changes that one statement (the advising session's word); left as it is on this branch.

**The review of the first form (neutral).** Its two accepted points (the key `defaults`; the named row at an exchanger's drop) and its optional reason line concern the first form. The sharpened form `fbcbfe95` replaced it: the key and the named rows are gone, and a row without a value is not listed, so the line has no place.
- `agents/basis_agent.py` (`copy_from_sheet.given`) and `spec_loop/values_agent.py`, `free_rounds.py`, `reflux_fold.py`, `writer.py`, `step_calls.py`, `web_values.py`: no reader that fails on a DEFAULT row.

## Task 2: the gate's product check before the first round

**Built.** `stage.gate_claim` builds the claim's gate inputs as `gate_inputs.json` gives them (through `_gate_inputs`: a validation error is the named stop `gate_inputs_invalid`). The stage calls it once right after the component reads (it needs the molecular weights read), before the door, the fill and round 0; `export_parts` calls the same function at release. The stand-in (the crop's chain, its sheet's product moved to the column's top product, which the crop's drawing sends on to its product cooler) stopped at 9a0297f with `gate_inputs_invalid` only after round 0 had written its values; it now stops before any write. No new gate, no new stop; gate.py unchanged.

**No cure (the order).** The one set this stopped is mended in its own files: its sheet will name the stream that leaves the drawing. The analysis of a cure in the stage, kept for the record: the acceptance checker holds the claim's product to the sheet's product stream (`acceptance.py`, about line 757) and the pin to it or to a column's purity draw (about line 769), so a claim product moved by a trace in the stage alone is refused there.

## Task 3: two fall-backs for names of the source sheet (the column built; the feed awaits a word)

**The fault.** A label of the sheet is either the label the drawing prints or, where the drawing prints none, a name the source sheet gives. Where the drawing does not label the column, the fork names it with words of its own. The sheet's label then does not meet that name by `match_unit`, which tries the build's key, then the first word of a unit's name. Before the mend, every value at that column (its top and bottom pressures, the drops at its condenser and reboiler) was listed as unused, so the column's slots took their DEFAULT rows.

**The mend: the column (built).** In `answers_by_slot`, a value at a location of kind `column` whose label meets no unit is placed at the case's column when two things hold:
- the fork's build holds exactly one column: its units of a column type and its `column_products` together name only the case's column;
- the sheet holds exactly one `columns` entry, and it carries this label.

The mend acts only where today's code dropped the value (`match_unit` gave none). With two columns in the build, two column entries, or a column entry of another label, the value is listed as before. The rule is D0's own for the sheet's column entry (`d0_driver._column_answer`, amendment 70, 70.7, item 1 (d)). It conflicts with no test: D0's tests pin the same rule there.

**Readers of the `columns` entry by its label.** None in my files meets that label to the build. D0's `_column_answer` and the basis agent's `sheet_column` already fall back to the sheet's one column entry, and `AnswerSheet.column(label)` has no caller. Nothing more is built for them.

**Tested** (`tests/optim/test_fix_loop_sheet_names.py`). The stand-in is Oracle 3's sheet on the stand-in of its train, with the column's key and name of the file's own words, which no label of the sheet meets.

Two fault tests failed at 9a0297f for the fault alone (the values were listed) and pass after the change:
- the column's top and bottom pressures, and the condenser's drop beside the top;
- the drops at the column's condenser and reboiler parts.

The guards pass at 9a0297f and after:
- Oracle 3 with a label that meets the build;
- a build of two columns;
- a column entry of another label, and a sheet of two column entries;
- cs4 on both fork builds the repository keeps, and the sheets of Oracle 2 and of cs4's separation section on the crop. Each is pinned in full: the slots by id, the derivations, the conversions and the listed answers.

**What changes for the development cases: nothing.**
- cs4's sheets (whole, and its separation section) hold no value at a location of kind column, so the fall-back has nothing to act on. The fork builds of cs4 kept in the repository hold one column, not two as the order supposed; the pins cover it either way.
- In Oracle 2 and Oracle 3 the column's label meets the build, so the fall-back is not reached.

**On a real build (a pure reader, in-process, no HYSYS).** The reader ran T2's sheet on the fork's build and D0 record of the kept run `q_T2_base_int1` (read only), at the commit before the change and at the change:
- before the change, every value at the column was listed as unused;
- after it, they fill the column's top and bottom pressures and the condenser's drop beside the top, and no answer is listed.

The kept runs of NT1 and NT4 stopped in D0, so they hold no D0 record for the reader.

**The feed (not built): a conflict, put to the advising session.** The feed fall-back is ordered as: a value at a stream of role `feed` whose label meets no stream takes the case's feed, where the case has one feed and every entry of role `feed` carries this label. It turns one existing test of my area red: `test_spec_loop_case.py::test_a_feed_answer_that_meets_no_feed_still_fills_nothing` (amendment 70, 70.7, item 1 (c)). It relabels every feed answer of the Oracle 2 crop's sheet to a label that meets no stream and pins that they then fill nothing, which is the very case the fall-back takes. No development case changes. Either that test changes (one feed answer relabelled, so that the fall-back's condition fails and the pin keeps its meaning) or the feed fall-back is left out.

**Who needs the feed fall-back.** None of the three sets that waited for task 3. A pure reader checked each feed answer's label of T2, NT1 and NT4 against the fork's build of its kept run (`q_T2_base_int1`, `q_NT1_base`, `q_NT4_base`, read only) by `match_stream`. Every label meets a stream of the build by its key. On T2's real case (with its D0 record) every feed answer fills its slot today. The fall-back acts only where a label meets no stream, so it would change nothing for them. The other opened sets' kept runs were not named to me, so they were not read.

## A tee in derive_drops (not ordered; report only, not built)

A rule that passes a tee's feed pressure on to its products changes nothing for the development cases. `derive_drops` derives drops only for heaters, coolers and flash drums fed from a known pressure, and every tee product in those cases goes only to a mixer, a recycle, a compressor or out of the drawing. In cs4 (`tests/optim/fixtures/cs4/d0_record_sample.json`) the tee after C-101AB feeds two mixers, and the tee after V-102's overhead feeds RCY-1 and a stream that leaves the drawing. In the Oracle 2 crop (`tests/optim/b_s1_helpers.py`) the tee feeds a compressor and a stream that leaves the drawing. Oracle 3 has no tee.

## The whole suite

The whole of `tests/optim` at `8fb6c981`: started about 16:45 UTC, one process, no parallel workers; its count follows in this note. The run imported my three files once, at its start, so its own tests ran on `8fb6c981`. But my worktree did not stay at `8fb6c981` during the run: for short whiles it held the base's three files (the checks at 9a0297f), and from about 17:05 UTC task 1's sharpened code. A test that starts a Python process of its own read whatever the worktree held then. The whole suite runs again at the last commit, with the worktree left alone.
