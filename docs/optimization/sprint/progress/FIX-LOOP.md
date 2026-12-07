# FIX-LOOP progress (machine A, branch `sprint/fix-loop`)

## RESUME HERE (Mon 7 Dec 2026, written 03:02 UTC): branch `sprint/fix-col`, part B of amendment 214 (integration 5) and part A, the distillate retake, whose build ended at the advising session's order of 02:55 UTC (by Haochen's word, part A is left out)

**THE END OF PART A.**
- The advising session's order of 02:55 UTC relays Haochen's word, typed at about 02:52: "Yes cs4 is settled. Forget about the 8pm deadline, just continue with the test, and we will do official test after all 7 tests pass."
- Whole cs4 passed every stage up to the dry run at integration 5, which is part B alone (`4a2554fc`, named as `sprint/fix-int5` at 02:28 UTC). That was five runs of five on three machines.
- Part A is left out, and its build ended at that order. No piece of part A was started after it. No branch `sprint/fix-int6` is named from this branch.
- The pytest leave of 214.3, item 6 ends with this note's push. After it, no pytest runs on machine A until the advising session says so.
- What was whole went on the branch. The retake's code and its tests were complete by the order (A1 to A8 and T1 to T4), the selection passed with 0 failed, and the three reviewers found no must-fix. So the whole of part A is pushed, with this note.

**ON THE BRANCH** (`origin/sprint/fix-col`, after `06d67ad`):
- `87c8c6ce` (part B's tests) and `4a2554fc` (part B's note), pushed at 02:22 UTC. `4a2554fc` is integration 5 (`sprint/fix-int5`, named by the advising session at 02:28 UTC).
- `ab2577ce` (T1, the golden tests), `cf5f8bf4` (T2 to T4) and `0efd92e8` (the retake's code, in `stage.py` alone), pushed with this note.
- This note's commit.
- The test counts of what I pushed are under WHAT I RAN: they were taken at `0efd92e8`, and this note changes no code.

**IN THE WORKTREE ALONE:** nothing. After this note's commit the working tree is clean, and `sprint/fix-col` stands on `origin` as it does here.

**WHERE.**
- Branch `sprint/fix-col`, cut in my worktree folder `fix-loop-39c742` from `06d67ad`, the head of `origin/sprint/fix-int4` (integration 4).
- `sprint/fix-int4`, `sprint/fix-fill` and `sprint/dec7` are not touched.
- Files changed against `06d67ad`, this note aside (`git diff --stat 06d67ad`):
  - `sketch2sim/optim/spec_loop/stage.py` and `sketch2sim/optim/spec_loop/values_agent.py`;
  - the new test files `tests/optim/test_spec_loop_column_goals_again.py` and `tests/optim/test_spec_loop_column_retake.py`;
  - the test files `tests/optim/test_spec_loop_fill_limits.py` and `tests/optim/test_spec_loop_bottom_start.py`.

**THE ORDER.**
- Amendment 214 (on `origin/sprint/dec7` at `c9bbc81b`): 214.3, items 1, 2, 5, 6 and 7.
- The advising session's final points of 02:16 UTC. They also set the order of the work: part B first, as its own commit, pushed at once; then part A on top of it.
- The advising session's order of 02:55 UTC, which ended part A's build (THE END OF PART A).

**PART B** (`values_agent.py`; commits `87c8c6ce`, the tests, and `4a2554fc`, the note; pushed at 02:22 UTC and reported at once).
- `LIMITS_NOTE` keeps its two sentences word for word. After one space it appends the text of 214.3, item 1, character for character.
- Its docstring cites amendment 214 and says that the added sentences describe `reaction_step` (`_target`, `_within`, `_short` and the end `exit_levelled`).
- Nothing else changed in `filler_prompt`, `FILLER_SYSTEM`, `FILLER_SCHEMA` or the keys `limits`, `enters` and `enters_part`.
- Tests (`test_spec_loop_fill_limits.py`):
  - the constant `NOTE` is the whole new text;
  - three tests are new: the note is plain ASCII, it holds no digit, and it holds no word of `tools/paper/no_cs4_tokens.txt` (a token is named only by its line in the list);
  - the guard tests of a request without a limit keep their hashes.
- At the base `values_agent.py`, 5 tests fail for the text alone and 27 pass.
- After 214 stood on `sprint/dec7`: the fill-limits file and the 14 other test files that import `values_agent`, 441 passed.
- Part B was pushed at once, as the final points asked, before any review by agents. The review of part A read its diff too (THE REVIEW).

**PART A, WHAT IT DOES** (`stage.py` alone; commits `ab2577ce`, the golden tests; `cf5f8bf4`, the tests T2 to T4; `0efd92e8`, the code).
- `column_final_action`: the rule's first call is the same lines as at `06d67ad`. Its record, `first`, goes to `column_retake`, which returns it unchanged unless every gate holds.
- The gates, in this order:
  - (a) the first call ended with `purity_ramp_stopped`; otherwise the record is returned with no event;
  - (b) the column reads converged;
  - (c) the start call that stands is the rule's own since the last reset (`start_call` by `rule`, its resets equal to `rounds.resets`);
  - (d) no retake since the last reset;
  - (e) the product is not drawn at the bottom;
  - (f) the part's time left (`column_time_left("column_final")`) is not under one call of both halves without a reset (`column_call_s("both", write_s, reset=False)`).
- `retake_goal` (new, pure) computes the new distillate rate, D = (F z - V y_V) / x_D. Its inputs:
  - F and z are read by `read_column_feed`, the read that `column_action` used, moved into one closure that both use. `column_action`'s outputs stay the same: the golden tests and the bottom test show it.
  - V and y_V are the column's overhead vapour (`top_products_of`), read by `read_feed`; (0, 0) where the column has none.
  - x_D is the sheet's purity.
  The reflux ratio is the first call's start goal, kept; `case_basis.default_reflux` is not called.
- The guards, in this order:
  - a read unknown or not finite;
  - F z_heavier not above (1 - x_D) D, where z_heavier sums the feed's fractions of the components that boil above the light key;
  - F - V - D not above 0;
  - D outside the range of the slot `start_distillate_rate`;
  - D equal to the goal that stands, within `writer.REL_TOL`.
- A failed gate from (b) on, or a guard, logs `column_retake_skipped` (part, round, reason, the reason's words, and the reads where taken) and returns `first`. Every error in the retake's reads is the skip `read_failed`. It calls no `cannot_start`, raises no stop and writes no `start_pair_basis`.
- Before the call:
  - `column_params["start_goals"]` takes the new goals;
  - `rule_refs["distillate_rate"]` becomes `RETAKE_REF` ("retake at column_final: D = (F z - V y_V) / x_D");
  - `start_pair_retake.json` is written beside `start_pair.json`, with the keys `part`, `round`, `resets`, `first_error`, `feed`, `vapour`, `F_kgmole_h`, `z`, `V_kgmole_h`, `y_V`, `x_D`, `z_heavier`, `D_new`, `old_goals`, `new_goals` and `refs`; a later retake in the same run writes `start_pair_retake_2.json`, and `start_pair.json` is never rewritten;
  - the event `column_retake` is logged with the same fields.
- The call: `rounds.call_step("column", ..., "column_final", by="rule", call_id=None, fn=...)`.
  - Its parameters are the first call's, with only the start goals new and `half` `both`.
  - The function is `column_call("both", "column_final", reset=False)`, which takes the parameters with `half` dropped, since `column_step.run` refuses a key `half`, as `column_after` drops it.
  - The pairs keep their order (`in_order`, the rule's call), and the reflux raise stays off (it is asked for in part `column` only).
  - Its record, ok or not, is the part's result; the part's pass test reads HYSYS as before.
- Unchanged: `column_step.py` with `next_pairs`, `column_switch`, `ramp_then_last_call`, `reaction_closed_repair`, `column_raise_cap`, `half_by_state`, `column_halves_offered`, `order_of_parts`, `templates.start_pair`, the deadline table, the pass tests, `defaults.csv`, and the short order's part `column` with its `start_pair.json` and its one `column_feed` event. No retake in part `reaction_closed`. No number added.

**WHAT PART A DOES NOT DO, said plainly.**
- The retake acts only after the rule's own call has stopped, and it skips a feed with no room for a bottoms.
- At a fill of 540 C the records predict a skip, so part A alone does not cure that fill.
- Where the first call passes on the pair purity + distillate rate (as on 5 December), the column still ends on the old held rate.

**STATED LIMITS** (found while building; the second one widened by the review, which found that a value written changes there too):
- Gate (c), as ordered, reads `start_call` alone. After a reset, the start call that the column stands on is the one that the last checkpoint saved (`kept_call`, which `start_params` reads), and the gate does not take it. So where a reset came after the start half's last call (in `column_final`, or in a part before it), a retake happens only where `column_final`'s first call ran both halves, which writes a new `start_call`; otherwise the skip `not_the_rules_start`. Reading `kept_call` after a reset, as `start_params` does, would widen the gate; not built.
- `column_params` and `rule_refs` are not saved with a checkpoint. After a retake whose call fails and a reset back to a checkpoint saved before it, they still hold the retake's goals and ref. A later rule's call of both halves on the checkpoint's parameters (the part's action again, or the fixed menu's raise) writes the checkpoint's own D goal under the retake's ref: the right value under a wrong label. Where `start_params` gives nothing, the fallbacks run on `column_params`, which hold the retake's D, computed from reads that the reset took back (THE REVIEW).
- The overhead vapour is read by `read_feed`, as the feed is. Where its flow or its fraction of the light key reads unknown, or exactly 0 (which `read_feed` reads as unknown), the retake skips (`read_unknown`). A column with no overhead vapour in the build has V = 0.
- Where the product is itself drawn as the overhead vapour, V is that product's read, as the order's words give it. No stand-in has such a column, so this case is untested.
- The deadline table does not count the retake (as ordered). Gate (f) checks the part's time left before the call, and the call's own ramp reads the time left as every call does.
- One existing test now meets the retake: in `test_spec_loop_long_order.py`, `test_a_ramp_that_stops_fails_column_final_on_its_last_converged_state`, whose ramp stops on the stand-in's own column, makes a retake in round 0. Its assertions hold unchanged (they read the first call's record and the part's verdict).

**THE TESTS** (no HYSYS, no model call; no number, name or species of a case written).
- T1, the golden tests (`test_spec_loop_column_goals_again.py`, 2 tests), committed before any code change. They passed with every code file as at `06d67ad`, and at `4a2554fc`. They pass unchanged after the build.
  - They record each call of `column_step.run` with its part, half, reset and parameters, for a long-order chain whose `column_final` passes on its first call (4 calls) and for a short-order chain (1 call).
  - Part, half and reset, and the parameters' keys, stand as literals. The chains run on the stage tests' answer sheet, a development case, so the parameters' numbers are pinned by the SHA-256 of the whole list of calls, and the short order's `start_pair.json` by its own SHA-256, both taken at `06d67ad`.
  - Both chains: no `start_pair_retake.json` and no retake event. The short chain has one `column_feed` event.
- T2 and T4 (`test_spec_loop_column_retake.py`, with and without a vapour product).
  - The first call stops on the ramp (made up, with no write), and the feed that the retake reads has changed (made up: its flow times a made-up factor).
  - One second rule call: half `both`, no reset. The D goal is by the formula on the reads that the stage got. The reflux goal, the condenser temperature, the cap and both pairs are the first call's.
  - `start_pair_retake.json` holds the reads, the old and new goals and the refs. `start_pair.json` is byte for byte as it stood at the first stop.
  - In part `column_final`, the D goal's write names `RETAKE_REF`, and the reflux ratio's names the rule that part `column_start`'s write named.
  - The part passes on the retake's record. The cure's switch and ramp follow `_before_the_cure`.
- T3 (`test_spec_loop_column_retake.py`, 12 tests).
  - Each guard: a read unknown; a read that raises; no heavy key left; no bottoms; D outside the slot's range; D equal to the goal that stands. The last one is the stand-in's own reads with no vapour product (made up).
  - Gate (a): another stop, no event.
  - Gates (b) to (f):
    - (b) the column reads unconverged at the retake's read (made up);
    - (c) a builder's start call stands (the setup of `_start_in_rcy1`);
    - (d) the retake's own call stops too (made up), and the fixed menu's reset is made up not to be counted, so that the part's action runs again with no counted reset between: the skip `retaken_since_reset`;
    - (e) the product's role reads as a bottom role from part `column_final` on (made up);
    - (f) one call of both halves without a reset needs more than the time left (made up).
  - Each checks: no second call, the event with its reason and the first call's round, no record of a retake, and the part's result is the first call's record (the engine's own entry of the part's action).
- In `test_spec_loop_bottom_start.py`, one test: the bottom rule's chain takes the short order, with one `column_feed` event and no event or record of a retake. That file's neutral case has no part `column_final`, so gate (e) itself is tested on the long stand-in.
- Rule 17: at `06d67ad`'s `stage.py` the 13 retake tests fail at their own assertions (the run's end code, or the skip event), and the gate (a) test, the bottom file's seven tests (the new one among them) and the two golden tests pass (10 passed).

**WHAT I RAN** (on machine A, after 214 stood on `sprint/dec7`; `PYTHONPATH` my worktree, the main checkout's `.venv`):
- `.venv\Scripts\python.exe -m pytest tests/optim -k "spec_loop or fix_ or r_s1_probe" -q -p no:cacheprovider`, at `0efd92e8`: 1566 passed, 1 skipped, 11033 deselected, 0 failed, 4 warnings, in 266 s. The four test files changed or added, run alone: 55 passed, no warning.
- `tests/paper/test_audit_no_cs4.py`: 24 passed.
- `tools/paper/audit_no_cs4.py`: at `0efd92e8`, 0 hits (0 import, 0 string); 88 comment mentions, 61 listed, 32 allowed, 122 modules; 706 registry mentions, 148 fork text mentions; 0 untracked code files. The same counts as for `06d67ad`'s tree, audited from its archive.
- `git diff --stat 06d67ad`: the six files named under WHERE, and this note.
- `ruff check` and `ruff format --check` on the six files: clean.
- Before the selection, the nearest files (`test_spec_loop_long_order.py`, `test_fix_col_reflux_raise.py`, `test_spec_loop_stage.py`, `test_spec_loop_column_step.py`, `test_fix_agents_same_stop.py`, `test_spec_loop_general_case.py`) with the new ones: 317 passed.
- Not run: the whole of `tests/optim` (not ordered); no HYSYS; no model call.
- The selection was not run at `4a2554fc` alone. It ran at `0efd92e8`, which holds part B.

**THE REVIEW.**
Three agents read the code against the order, the tests, and the side effects and records. They were started at about 02:45 UTC, on `0efd92e8`. None of them changed a file. Their verdicts:
- the code against the order: no must-fix; A1 to A8 hold;
- the tests: no must-fix; every point of the order has its test;
- the side effects and records: no must-fix. The short order, `column_start` and the other callers hold, and so does `values_agent.py`. The record has every listed field.

All three said that nothing in the retake as built is wrong or unsafe.

Not acted on, since the build was ended at 02:55 UTC. Each is an open point for a later amendment:
- **Gate (c) as ordered is narrower than the column's state** (code, should-fix; the order's text, which the code follows).
  - Any counted reset between `column_start`'s call and `column_final` leaves `start_call` stale. That covers the fixed menu's `reset_and_run`, and an undo after `case_changed` in `open_loop`, a `recycle:` part or `reaction_resize`.
  - `column_final`'s first call of half `final` then runs on `kept_call`, which is still the rule's own call, yet the retake skips as `not_the_rules_start`. Such runs are the retake's main target, since closing the recycles moves the feed.
  - After `column_final`'s own `reset_and_run`, gate (c) fires before gate (d). So gate (d)'s skip is reached only by the test's uncounted reset, and gate (c)'s resets clause has no test of its own.
  - Suggested: take `start_call` where its resets are the run's, else `kept_call`, as `start_params` does, and test a counted reset before `column_final`. The side effects' reader asks the same: is the gate as written intended?
- **A vapour product that reads 0 kgmole/h skips as `read_unknown`** (code, should-fix; side effects, nit). `read_feed` turns a value of 0 or less into an unknown, although V = 0 is the order's own case of no vapour.
- **After a failed retake and a reset, `column_params` and `rule_refs` keep the retake's goals and its ref** (code and side effects, should-fix; my stated limit above, made wider by the side effects' reader).
  - Values: where `06d67ad` wrote `column_start`'s D, three fallbacks then write the failed retake's D, which was computed from reads that the reset took back. They are `column_final_action` where `start_params` gives nothing, `column_raise_cap`, and `reaction_closed_repair` after a `switch_unread`. That is option 1's accepted consequence (the advising session's answer of 02:34 UTC), but after a reset its D is stale. The cure's switch is safe: its goals are read from the column, under `KEPT_GOAL_REF`.
  - Refs: a rule's call of both halves on `kept_call` (the action again, or the raise) writes the checkpoint's own D under the retake's ref.
  - Suggested: tie the retake's goals to the reset count, or restore both where the part does not pass on the retake. Let the ref follow the value, as `KEPT_GOAL_REF` follows `switch_params`.
- **An error while writing `start_pair_retake.json`, or its event, is not a skip** (code, nit). It comes after `column_params` and `rule_refs` changed, and ends the stage with no call made.
- **The retake ignores the first call's `case_changed`** (side effects, should-fix; the code's reader rated it a nit).
  - Where a ramp step's write and its write-back both fail, the stop carries `case_changed` while the column still reads converged. Gate (b) then passes, and the retake runs on a case that the flag says must go back to the checkpoint first.
  - If the part then fails, the reset names the first call's step record as its cause.
  - Suggested: skip the retake where the first call's error says `case_changed`, with a test.
- **A ramp stop that leaves a passing column would be retaken** (code, nit). It needs the last converged goal within 1e-6 of the sheet's. A `column_passed` check before the retake would close it.
- **The tests' made-up stop is honest for the gates only** (tests, should-fix). It writes nothing and leaves the column on the start pair. The retake's call after a real stop is not checked. The existing ramp-stop test of the long order now makes a retake but asserts nothing about it.
- **Two guard tests are weaker than their guards** (tests, should-fix).
  - The made-up read for `no_heavy_key_left` zeroes the lighter components too, so a sum over the lighter ones would pass. Zero only the heavier ones, read at run time.
  - Only the upper end of the slot's range is tested.
- **The golden hashes pin floats bit for bit** (tests, should-fix).
  - A platform whose `math.log` or `math.exp` differs in the last bit would fail them with no code change.
  - On failure they print the new hash. The advising session's answer of 02:34 UTC (which reached me at 02:58) asks instead that a failure show the canonical JSON that it got, in the test's output alone. Not done.
  - Suggested: round to about 12 significant digits before hashing, and hash the parsed `start_pair.json`.
- **Nits on the tests.**
  - Two guard reads (`no_bottoms`, `outside_slot_range`) avoid the earlier guards only by the development case's own data.
  - The gate (e) test widens the module's set of bottom roles, which a gate that reads it once would not see.
  - Gate (a) does not check the part's record through the engine's entry.
  - T2 does not check the entry's `feed`, or that the goals keep the first call's keys.
  - No test pins `in_order` or `reflux_raise` for the retake's call.
  - No test writes `start_pair_retake_2.json`.
- **On the order itself** (code, notes).
  - F and z come from the first feed alone, so a column with several feeds gets a wrong balance. The start rule has the same limit.
  - A product drawn as the overhead vapour passes gate (e), but x_D then belongs to V, not to the liquid distillate rate that D sets.
- **Nits on the side effects.**
  - `action_s("column_final")` counts one call, while the action can now make two. Gate (f) keeps the retake inside the deadline.
  - The part's history in the free rounds shows only the retake as its start, so the builder never sees that the first call stopped on the ramp.

**OPEN POINTS** (none is built; each waits for a later amendment):
- The two points of my report of 02:14 UTC:
  - The fixed menu's raise in `column_final` ran on `column_start`'s goals. As built (option 1, the advising session's answer of 02:34 UTC), the retake sets `column_params` and `rule_refs` to its goals, so the raise and the fallbacks of part `reaction_closed`'s repair take them after a retake; without a retake nothing changes. The two tests asked at 02:34 UTC (after a retake the fallback's parameters hold the new goals; without one they are today's) are not written. That message reached me at 02:58 UTC, after the order to end.
  - New goals outside the start slots' ranges would be refused by `check_params`. As built, the guard `outside_slot_range` skips the retake before any call. Only the D goal is new, since the reflux goal is the first call's, which `check_params` took. Only the upper end of the range is tested.
- The readers' three remarks on part B (the advising session's message of 02:30 UTC, "for later and not for now"):
  - the docstring under `LIMITS_NOTE` should say that the end `exit_levelled` exists in the mode `closed_loop` only;
  - the ASCII test may also ask for printable characters;
  - the new test's name and the docstring on the token list may use the audit's own names. The tests' reviewer found the same: two places in `test_spec_loop_fill_limits.py` name the audit, its docstring and its new test's name, in a form that the audit's own-name allowance does not cover. The audit reads no test file, so its counts do not change.
- Every finding of THE REVIEW above.

**COMMITS** on `sprint/fix-col` after `06d67ad`: `87c8c6ce` and `4a2554fc` (part B); `ab2577ce`, `cf5f8bf4` and `0efd92e8` (part A); and this note's commit.

## The RESUME block of 23:40 UTC on Sun 6 Dec 2026 (kept as written): branch `sprint/fix-fill`, the fill's request shows the limits and, by Haochen's word, `enters_part` (amendment 210, 210.4, item 1, with the advising session's corrections)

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
