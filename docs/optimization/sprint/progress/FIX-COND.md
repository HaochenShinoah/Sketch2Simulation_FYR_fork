# FIX-COND: progress note

Build session FIX-COND of machine A: the successor of FIX-D0D on the new account, given
this stream by the advising session's message of Monday 7 December, about 05:17 UTC
(order "FIX-COND"; amendment 220 will record it; amendment 219, 219.1 and 219.2, tells
what happened), and its follow-up of about 06:30 UTC. Branch `sprint/fix-cond` from
integration 5 (`4a2554f`), in FIX-D0D's folder `fix-d0d-974ee2`. No HYSYS, no chain
command, no search, no model call: pytest only, in this folder. No value or word of a
set in this note: labels and kinds only. The full report to the advising session, with
the lines of every place, stands in its shared notes folder as `FIX-COND_report.md`.

## RESUME

- STATE (Monday 7 December, about 07:25 UTC): done as ordered. Commits `260c60d` (tests
  first), `e16846b` (the code), `4891207` (the readers' follow-up, tests alone), this
  note's commit; all pushed. The advising session has picked the mend onto the join
  (`sprint/case-studies`) and three readers found no must. The whole of `tests/optim`:
  before at `4a2554f` 24 failed (the known `test_m2_*`), 12554 passed, 5 skipped; after
  at `e16846b` 24 failed (the same 24 by name), 12565 passed (the 11 new tests more),
  5 skipped.
- NEXT: the advising session's word; I start nothing by myself. I merge nothing and
  touch no other branch.
- THE ADVISING SESSION'S MESSAGE OF ABOUT 08:25 UTC (for information): amendment 222
  names integration 6 (`9f6b2e6`) the ruled commit of the seven case-study runs, and no
  further build is ordered. From then on, on machine A: no pytest, no HYSYS, nothing in
  Haochen's clean clone, and no worktree moved, switched or cleaned. This note went to
  my own branch by its item 4; I wait for an amendment or a message.
- RECORDED FOR LATER by the advising session (not built, no order): the test written
  as `not temperature_C - value >= dT_min`, so that a NaN falls to the refrigeration row
  as in `utility_for` (a change of code); a guard of the export's `temps` against
  HYSYS's empty value.

## The fault and the mend, as the order gives them

- The search costs every row with one utility per energy key, taken once from the
  base's `spec_manifest.json`. The export wrote the condenser's utility with
  `d0_driver.utility_for` on the coldest product of the column, and that rule tests the
  outlet end against the cooling water's supply alone. The sizing takes a condenser as
  isothermal at its top product's temperature, against both ends of its utility, and
  gives no area when a terminal difference is at or below zero. So a condenser that lay
  less than `sizing.dT_min_C` above the cooling water's return kept cooling water, and a
  row whose top drifted onto the return could not be sized.
- The mend, at the export only: the condenser's utility by the plan's own two-end rule
  (A-S2's `screening_sizing.utility_for_duty`): cooling water only when the condenser's
  temperature lies at least `dT_min` above the cooling water's supply and, where the row
  gives a return, at least `dT_min` above its return; otherwise the workbook's
  refrigeration row, with a rule text that names `utility_fallback`.

## What I built

- `sketch2sim/optim/spec_loop/d0_driver.py`: the new function
  `condenser_utility_for(temperature_C, utilities, dT_min, *, unit=None)`, right after
  `utility_for`, which is not changed. It returns `(name, rule)` and finds the rows by
  name as `utility_for` does. Cooling water when every end that the row gives (its
  supply, and its return when not blank) lies at least `dT_min` below the condenser's
  temperature; the rule text names the temperature, the supply, the return and
  `dT_min`. Otherwise the refrigeration row, with a text that begins "DEFAULT
  utility_fallback: the condenser is isothermal at" and names the ends that fail.
  Without a temperature it calls `utility_for` itself (the same stop, word for word);
  without a row that serves it raises `NoUtility` with `utility_for`'s message form and
  question.
- `sketch2sim/optim/spec_loop/stage.py`, `export_parts`: the condenser's line calls
  `d0_driver.condenser_utility_for(min(temps, default=None), utilities, dT_min)`, with a
  comment of two lines; the reboiler's line is as it was.
- Point 3 of the order: the `Utility` rows carried the return already
  (`d0_driver.Utility.return_C`, filled from the workbook's `return_T_C` in
  `utilities_from_workbook`). No change there.
- Not touched: `utility_for`, `screening_sizing.py`, `cost_engine.py`,
  `metrics_engine.py`, `constraints.py`, `run_search.py`, `column_step.py`, any
  workbook, any fixture.

## The places of point 5

Every caller of `utility_for` and every place that writes or compares a condenser's
utility, read at `4a2554f`: the export alone writes the column's condenser utility; no
stage writes a utility tag on the column's condenser into HYSYS; `d0_tag` belongs to a
unit's single energy stream; the gate, the acceptance and the dry run compare no
utility; the cost engine's setup check and the screening sizing accept a condenser on
the refrigeration row. One place disagrees and is not changed, as it needs no change for
the chain: `metrics_engine._costing_binding` requires the development case's column
condenser on cooling water, and runs only on the old M2 and scenario routes of the
ready-made base, which the chain never takes. The lines stand in the report.

## Tests

- `tests/optim/test_fix_cond_condenser_utility.py`, new, beside the tests that cover
  `utility_for` and the export today (`test_spec_loop_d0_driver.py`,
  `test_spec_loop_stage.py`), with made-up rows as the order gives them:
  - (a) `test_a_condenser_less_than_dT_min_above_the_return_takes_refrigeration`, three
    temperatures; since `4891207` it also checks that the text names the return;
  - (b) `test_a_condenser_at_least_dT_min_above_the_return_keeps_cooling_water`, two;
  - (c) `test_a_cooling_water_row_with_a_blank_return_is_tested_on_its_supply_alone`;
  - (d) `test_without_a_refrigeration_row_the_condenser_stops_as_utility_for_stops`;
  - (e) `test_without_a_temperature_the_condenser_stops_as_utility_for_stops`, two;
  - (f) `test_at_the_export_the_condenser_takes_the_two_end_rule_and_the_reboiler_stays`
    (`export_parts` on a made-up column, its other parts stand-ins);
  - a guard: `test_utility_for_keeps_its_outlet_rule_for_coolers`;
  - the follow-up (`4891207`):
    `test_the_rows_read_from_the_workbook_carry_the_cooling_waters_return` (the
    template's rows, no number of a case) and
    `test_a_column_condenser_on_the_refrigeration_row_is_sized_and_priced` for
    `cost_engine` (the search's engine) and `metrics_engine`, on the small plant of
    `test_screening_engine.py`.
- At `4a2554f`: 10 failed, 1 passed (the guard). At `e16846b`: 11 passed; with
  `test_spec_loop_d0_driver.py` 77 passed. At `4891207`: 14 passed; with
  `test_screening_engine.py` 137 passed, 1 skipped.
- No existing test changed, removed, skipped or weakened.
- The whole of `tests/optim`, run in this folder: before at `4a2554f` (05:17 to 06:15
  UTC, 58 minutes): 24 failed, 12554 passed, 5 skipped, the 24 the known `test_m2_*`;
  after at `e16846b` (06:17 to 07:20 UTC, 63 minutes): 24 failed, 12565 passed,
  5 skipped; the 24 are the same tests by name as before, and the 11 more passed are the
  new tests of `e16846b`. `4891207` changes only the new test file (14 passed).

## Which bases change

A base whose column's coldest product lies at least `dT_min` above the cooling water's
supply but less than `dT_min` above its return, and whose workbook has a refrigeration
row: its manifest's `energy_streams.condenser.utility` moves from the cooling-water row
to the refrigeration row, with the new rule text. In every other base the condenser's
utility stays and only its rule text is the new one. The manifest's bytes change with
the text, and so does its hash in the base folder. Nothing that HYSYS solves changes.
