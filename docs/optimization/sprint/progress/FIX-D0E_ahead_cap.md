# FIX-D0E: the tall column, a build ahead (branch `sprint/ahead-cap`)

## State

- Branch `sprint/ahead-cap`, cut from the third integration `1f0c308` (which holds `sprint/fix-d0e` at `533f8e0`) on the advising session's order of 6 December. The guard is not approved by Haochen: it goes only into trial integrations and enters nothing that counts before his word. A fix branch holds approved changes only, so `sprint/fix-d0e` is to hold no commit of it.
- Commits: `1a9db63` (commit 1: stand-in tests, `tests/optim/test_fix_col_tall_cap.py`), `0ff0688` (commit 2: the change, `spec_loop/column_step.py` and six places of `spec_loop/stage.py`), and this note.
- The same two commits were made first on `sprint/fix-d0e` (`a17e10b`, `441f8d5`, with a note `7999449`) and pushed there before the order to keep them off that branch reached me. `1a9db63` and `0ff0688` hold the same trees as `a17e10b` and `441f8d5` (equal tree ids), so the counts below hold for both. Taking them off `sprint/fix-d0e` waits for the advising session's word.
- Not on HYSYS.

## An exception to the rule for every mend (a judge's fact)

A judge of the advising session names it, and it holds: the guard refuses a call of the builder that today's code runs. On a tall column, a call of the step with `iteration_cap` above the start cap runs today; with the guard it is a refused try, with no write. In the same way, on a tall column today's code makes the fixed menu's raise (the step again at the cap `COLUMN-CAP-FINAL`); with the guard it makes none.

So the guard is neutral in practice only: a case that runs today by the rule alone, with no such call of the builder and no raise of the fixed menu, gets the same caps and the same writes (the pin test below). It is an exception to the rule for every mend ("a mend changes nothing for a case that runs today"): where the builder or the fixed menu lifts the cap of a tall column today, the guard changes what happens.

## The fault

As the task states it: on a column with very many stages one solve at a high iteration cap can outlast the deadline of one `Run` (`column_step.RUN_S`), whose timeout ends the HYSYS session and the stage. The rule's own start cap keeps a solve short; a builder's `iteration_cap` or the fixed menu's raise lifts it.

## The rule as built

Form (i) of the two the task gave (the smaller: the rule lives in one function, and the stage passes a count it already reads; form (ii) needed the same three keywords and a door attribute beside them). No place of `column_action`, `cannot_start`, `part_of` or `column_again` (FIX-AGENTS's places) is touched.

1. `column_step.cap_top(defaults, stages=None)`: the row `COLUMN-CAP-START` where `stages`, the tray count of the D0 record, is above the row `COLUMN-STAGES-MAX` (a tall column); else the row `COLUMN-CAP-MAX`, also where the count is not known (None).
2. `check_params`, `flat_help` and `run` take a keyword `stages=None` and take the upper end of `iteration_cap` from `cap_top`. A builder's cap above it is refused by the check's own words for a parameter out of its range, with the range of the column at hand: a try, no write. The help shows the same range.
3. The stage gives the record's `trays` (read already for the release deadline): at its one call of the step, in `column_check`, in the `flat_help` of `column_table` and of `column_after`, and as `cap_hi` of `cap_range`.
4. `column_raise_cap` gives None where `cap_top` lies below the raise's own cap (`column_cap(defaults, final=True)`, the row `COLUMN-CAP-FINAL`); with the rows as they stand that is a tall column and only it. Else it gives today's raise.

What holds: no new row, no changed value of a row, no new named stop; `RUN_S`, `clock_write_run_s` and `column_call_s` unchanged. At the row's own count and below, and with no count, every place gives what it gave. No existing stand-in has a tall column, so no existing test changed.

## Tests

`tests/optim/test_fix_col_tall_cap.py`; the tall count is the row's value plus 1; every other number made up; no value of a set.

- the check refuses the start cap plus 1 on a tall column, naming the column's range, and takes the start cap; `run` refuses that cap with no write;
- at the row's own count, and with no count, the top cap is taken as today;
- the help shows the range of the column at hand;
- the rule's call at the start cap writes the same on a tall column as with no count (write log and result);
- through the stage, a builder's call above the start cap on a tall column: the range it is shown, the problem it gets, no cap above the start cap written;
- the fixed menu on a tall column makes no raise of the step; at the row's own count, today's raise to the final cap (a pin);
- the stage gives the step the record's tray count;
- the task's one more test: a column that passes by the rule alone (no builder, no raise) gets the same caps and writes the same, line by line, tall or not (a pin: two stand-in chains, one of them tall).

Counts: at the base `1f0c308` with commit 1, 7 failed for this fault alone (no keyword `stages`; the help shows the top cap; the fixed menu raises to the final cap; the stage gives the step no count) and 2 passed as pins. With commit 2: 9 passed; with `test_fix_col_reflux_raise.py`, `test_spec_loop_column_step.py`, `test_spec_loop_stage.py`, `test_spec_loop_long_order.py`, `test_spec_loop_call_limit.py`, `test_spec_loop_free_rounds.py` and `test_spec_loop_general_case.py`, one process: 430 passed. Not the whole of `tests/optim`.

## What differs from the task's text

1. With `column_raise_cap` None, the fixed menu does not call the step again, but its own branch for a part without a raise (`free_rounds.FreeRounds.fixed`, `raise_cap_once`) still runs: it writes the column's `MaximumIterations` at the top of `cap_range`, which on a tall column is the start cap, by `fallback`, and runs nothing; the part's last result stays. I left that branch as it is (`free_rounds.py` is FIX-AGENTS's file now); the test pins that write.
2. The guard in `column_raise_cap` compares the caps, not the count; with the rows as they stand it selects the same columns.

## Not shown here

What HYSYS does with that write of the cap the column already has, and whether a tall column now ends within its deadlines. The advising session's check of Oracle 3 at a given tall count (amendment 199) stays open on its side.
