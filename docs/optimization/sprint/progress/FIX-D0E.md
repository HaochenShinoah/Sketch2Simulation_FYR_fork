# FIX-D0E progress note (machine A, branch `sprint/fix-d0e`)

## RESUME (rewritten at every step)

- Updated: Sunday 6 December 2026 (a version before said 17:05 by a slip: commit 2 is of 16:19 UTC).
- PROVEN ON HYSYS: the advising session's quick tests at the integration commit `d0d3bf20` (my `fee2088` merged with the three other branches on the ruled commit), each from its kept fork to stage d0: `NT4`, `NT1`, `NT5` and `NT6` all ended with exit 0 (run folders `q_NT4_d0_int1`, `q_NT1_d0_int1`, `q_NT5_d0_int1`, `q_NT6_d0_int1` under `C:\work\wt_b-s2_runs\runs`). The review: neutral for the development cases (`plan_build` gives the same build, field by field, on the logged D0 readings of Oracle 3, the section and whole cs4); may be merged with no correction.
- DONE after the review (tests and note only, no code): test 6 below (a border feed named as a tear is still refused); the limit's sentence made exact.
- RUNNING: the whole of `tests/optim`, once, at `dbb23ea` (the code of `46468be`), one process, started 16:35 UTC, in the background; its counts go to the advising session when it ends.
- NOW: task 3 of the advising session, by reading only (build nothing before its word): `NT3`, a column whose only top product is a vapour (section "NT3" below).
- Task 2 walked (section below): no other refusal in my files for the four sets; no mend beyond task 1. The advising session's two points on task 1 are checked (section below), and the new rule of every mend holds for task 1's change.
- Branch `sprint/fix-d0e`, cut from the ruled commit `9a0297f` (`sprint/b-s2-limit23`); worktree `C:\work\Sketch2Simulation_FYR_fork\.claude\worktrees\fix-d0e-a54842`.
- My files: `sketch2sim/optim/completion.py`, `completion_exec.py`, `completion_run.py`, their tests `tests/optim/test_completion*.py` and new tests `tests/optim/test_fix_d0e_*.py` (amendment 205, 205.3).
- Read: `RULES.md` whole; amendments 199 to 205 (none newer at 16:25 UTC).
- DONE: task 1, commit 1 `48253a0` (stand-in tests, `tests/optim/test_fix_d0e_border_feed.py`); task 1, commit 2 `46468be` (the change in `completion_exec.py` alone).
- The advising session's first quick test (`NT4` at `9a0297f` up to stage d0; run folder `C:\work\wt_b-s2_runs\runs\q_NT4_base`, read only) stopped at d0 with exit 8 on task 1's refusal, as expected: the fork built the column with its one feed from the border.
- Offline replay of that run's D0 (a script in my scratchpad, not committed: it takes the run folder's logged d0 reading, specification names and `d0_driver_*.json`, and the fork's step 7 and step 9 files, and runs `run_d0` on the stand-in, guarded from the real HYSYS): with the code at `9a0297f` (exported by `git archive`) it stops at the plan with the run's own text; with the code at `46468be` it runs every step of D0 to the record (outcome completed). It shows the code's own checks only, not what HYSYS does (see "What I am unsure of on HYSYS").
- WAITING: the probe run of `NT3` (`q_NT3_probe_d0_int1`, to stage d0), which the advising session sends me when it has run; nothing is built for `NT3` before its word.
- Test counts after test 6: `test_fix_d0e_border_feed.py` with the three `test_completion*.py` files, one process: 335 passed.
- Test counts. At `9a0297f` (commit 1): `test_fix_d0e_border_feed.py` 5 failed, 1 passed; the 5 fail for this fault alone (the plan's refusal "is not the single product of a unit that stays"; the resize's put-back, `ops.Item(None)` or a put with no port); the 1 that passes is a pin of what does not change (a feed that leaves a tee's `Products` stays refused). At commit 2: `test_fix_d0e_border_feed.py`, `test_completion.py`, `test_completion_exec.py`, `test_completion_run.py` in one process: 334 passed; the D0 driver's tests that call D0 (`test_spec_loop_d0_driver.py`, `test_spec_loop_general_case.py`, `test_spec_loop_fold_wiring.py`, `test_r_s1_package_write.py`): 126 passed. The whole suite: running (above).
- Existing tests changed: none. `D0_VERSION` stays `m1-d0-stage2-2`: no input that D0 accepted before is written otherwise (a column fed from the border was refused before any write).

## Task 1: a column whose feed comes from the border of the drawing

The fault: `plan_build` (`completion_exec.py`) refuses a column whose one feed no unit produces (`built.source_of` gives None), and `resize_column` always puts the re-created feed back on its source's port.

What HYSYS does (read before the change):

- Probe 8 (29 October 2026; `tools/hysys_probes/results/probe8_20261029_052034.jsonl`, record `feed_stage.move`; driver `tools/hysys_probes/hysys_spec_bind_probe.py`) made exactly this case: a column whose feed had no unit before it. `DeleteFeedStream(cf.FeedStreams.Item(name))` removed the feed and its main-flowsheet stream (the main flowsheet then held only the two products); `AddFeedStream(name, 7, False)` made a main-flowsheet stream of the same name again, without a suffix, the column's only feed, on stage 7; its state read unknown (the probe wrote it again). That probe did it with the solver held; D0 resizes with the solver free, as run 2 and R2 did for the heater-fed feed of cs4.
- The fork's build writes no stream value: its script adds the units and the streams and connects them (the three fork records under `tests/optim/fixtures/fork_records/` hold no `SetValue`). So at D0 a feed of the flowsheet holds nothing that the delete could lose; the loop writes its values later, by its name, which stays.
- The fork's template makes a column feed from the border the same way as one from a unit (`connect_column_feed`: `AddFeedStream` under a temporary name, then the name moved onto the exported stream and onto the column's internal copy), so `cf.FeedStreams.Item(feed)` finds it as it finds cs4's.

Stand-in tests (commit 1), each on a made-up column (no name, value or label of any case):

1. `test_the_plan_takes_a_column_whose_feed_comes_from_the_border`: the plan of a column alone; its `PlannedColumn` has `feeder` and `feeder_port` None.
2. `test_a_feed_that_leaves_a_collection_port_is_still_refused`: a pin; passes at `9a0297f` and after.
3. `test_the_resize_leaves_a_feed_of_the_flowsheet_where_it_is`: `resize_column` with no source: the stage count, the delete and the add, and no put.
4. `test_a_source_given_without_its_port_is_refused_before_any_write` (two cases): a source without its port, or a port without its source, is refused before any write.
5. `test_d0_completes_a_column_alone_whose_feed_comes_from_the_border`: the whole of `run_d0` on the stand-in: completed, saved, the record's column entry, the feed a feed of the flowsheet, no put.
6. `test_a_border_feed_named_as_a_tear_is_still_refused` (added after the review, tests and note only): a pin; a feed of the flowsheet that the block names as a tear is refused by `plan_build` with "or is a tear", as at `9a0297f`. The helper `planned` takes the tears as a keyword (empty by default, so the other tests are unchanged).

The change (commit 2, `completion_exec.py` alone):

- `PlannedColumn.feeder` and `feeder_port` may be None: a feed of the flowsheet.
- `plan_build` accepts a column whose one feed no unit produces. Still refused, as before: a tear; a feed of a unit that D0 removes; a feed on a collection port (a tee's `Products`: its put-back would need `Products.Add` with the solver free, which no probe measured; no set of the four needs it). The refusal's text now begins as before with the column and the feed and keeps "or is a tear" (pinned by `test_completion_run.py`).
- `resize_column` puts the feed back only where it has a source; with none, the three calls `Operations.Item`, `MaterialStreams.Item` and the port's put are not made. A source given without its port (or the reverse) is refused before any write. For a column fed by a unit, the calls and their order do not change (cs4's full run on the stand-in pins them).
- Docstrings of `plan_build`, `PlannedColumn`, `resize_column` and `planned_inventory`.

What I am unsure of on HYSYS (for the quick test):

1. Probe 8 deleted and re-added a feed of the flowsheet with the solver held; D0 does it with the solver free, as it does for cs4's heater-fed feed (run 2, R2). I expect no difference: the delete and the add are the same calls, and nothing on the flowsheet holds a value at D0.
2. `cf.FeedStreams.Item(feed)` needs the column's internal copy of the feed to carry the feed's name. The fork's template renames that copy inside a `try` that passes on an error (`_swap_stream`); for cs4 the rename held. If it failed on a set's build, D0 stops with an error at that call (a COM error in `d0.column`), as it would for a heater-fed feed.
3. After the add, D0 checks that the column's only feed reads back under the old name (`attached_feeds`). Probe 8 read the same name, with no suffix, because the delete had removed the main-flowsheet stream first.
4. The feed's values: D0 writes none and the fork wrote none; the loop writes them later by the stream's name. If a later stage expected a value on the feed before the loop, it would show there, not in D0.

## The advising session's two points on task 1 (its message after my report of 16:30 UTC)

1. The use of `feeder` in `completion_run._complete` (lines 1548 to 1559): it hands `column.feeder` and `column.feeder_port` together to `resize_column`; both are None for a feed of the flowsheet, which `resize_column` now takes. There is no other use of `feeder` in the code (`grep`: `plan_build`, `PlannedColumn`, `resize_column`, `_complete` only). Test 5 above runs that path through `run_d0`, and so does the replay of the quick test.
2. The feed that `AddFeedStream` makes again carries no values: the fork's script of the quick test's run writes no stream value (no `SetValue`, no temperature, pressure, flow or composition write; searched in `fork\logs\runtime_fixed_code.py`), and the template's functions write none; the loop's round 0 writes the feed's values by its name, which D0 keeps.

The new rule of every mend (a mend changes nothing for a case that runs today): task 1's change acts only where `plan_build` raised; for a column fed by a unit, the calls, their order and the record are unchanged, and no existing test changed.

The limit, made exact (the advising session's review, 6 December 2026): `plan_build` reads the feed's source from the build only, and it meets a column feed with no source only where step 7 itself draws no unit before the column. Where step 7 draws a unit before the column and the build lost that connection, `completion.name_map` stops D0 first with a `NameResolutionError` (each IR stream must be listed by its units in the fork's read-back, the check after the matching), before `plan_build`. Checked on the stand-in: a tee drawn before the made-up column, its connection to the column lost in the build and in step 9, gives "stream 'S1' reads back as 'Feed 1', which one of its units does not list". Before D0, the fork's template also re-checks every listed connection at the end of its script and ends with exit 2 on one that is not attached (`finish_connections` in `sketch2sim/instructions/hysys_template_base.py`, strict by default), and a stream that the fork's script skips on purpose is the driver's named stop `ForkSkipped`.

## Task 2: D0 walked for `NT4`, `NT1`, `NT5` and `NT6` without HYSYS

What the four drawings share (read from the sets' drawings and answer sheets; no value or label of a set is written here): one column; its one feed enters from the border of the drawing, with no unit before the column; a condenser and a reboiler drawn beside it. `NT4` draws them as icons (the fork made both part of the column). `NT1`, `NT5` and `NT6` draw the condenser as an exchanger, then a reflux drum, a reflux pump and a split whose one branch returns to the top of the column and whose other branch leaves as the product; the reboiler as an exchanger with a vapour return. Each answer sheet leaves the stage count and the feed stage not given (the basis stage estimates them) and names the condenser total; each sheet's product component is one of its components.

What I ran (scripts in my scratchpad, not committed, guarded from the real HYSYS):

1. `NT4`: the replay of the quick test's D0 (RESUME above): at `9a0297f` it stops on task 1's refusal, at `46468be` it runs every step to the record.
2. `NT1`, `NT5`, `NT6` (no fork of theirs yet): a made-up walk of `run_d0` on the stand-in for each shape that the fork and the driver's fold can leave of a drawn reflux pump. A column fed from the border; its distillate through, in turn, an optional cooler (the drawn condenser kept as a unit), an optional flash tank (the drawn drum), a pump, and an optional tee with one or two outlets, to the border; its bottoms to the border; the pump's (and the cooler's) energy stream in the block: five shapes, each run with empty ports read as None and as raising. Two more: the tee alone after the column, with one or two outlets (the fork's own coupling step can fold a drawn condenser, drum and pump into the column, `completion.MAX_LOOP_UNITS`). All complete at `46468be`; at `9a0297f` they stop on task 1's refusal (checked on two of them).

The list: where D0 (my files) refuses these four.

1. A column whose one feed comes from the border (all four): mended (task 1).
2. Nothing else found in my files for the shapes above. In particular:
   - the read of the column's top side when a pump follows: the top product is read by its get; an empty port that reads None or raises is placed by elimination (as on the quick test's reading);
   - the specifications' draw: the driver's `_column_draw` traces the sheet's product back through units with one inlet (a tee, a pump) to the column's own distillate, which `check_arguments` requires; each sheet's product component is a required species;
   - a drum's empty vapour outlet: P2 plans the added outlet, as for cs4's drum;
   - the pump's (and a cooler's) energy stream: D0 adds and attaches it as for cs4, given the block's entry;
   - the column's type: the six column types the fork can build are all in `COLUMN_TYPES`, with the column's ports.
3. Where a stop may still come, outside my files or only on HYSYS (for the quick tests):
   - the driver's fold and its checks (FIX-D0D's files): a returned reflux whose way holds a unit other than a pump, a valve or a mixer (the drawn drum or condenser kept as a unit), or a drawn boil-up return through the reboiler, is the driver's named stop before D0 (`drawn_reflux_return`, `drawn_boilup_return`, `two_column_feeds`);
   - P1 (`check_column_units`, my file) is only a backstop: a loop of the column through at most three exchangers, vessels, pumps, tees or mixers that reached D0 is stop (b); the driver stops such returns first;
   - the stage count of the basis stage: D0 takes a whole number of trays of at least 1 with the feed stage among them (`check_arguments`); the rule of amendment 199 (at least 2 trays, `basis_agent.MIN_TRAYS`) is the basis stage's, before D0;
   - HYSYS: the column-internal copies of the feed and of the draw are found by name (`cf.FeedStreams.Item`, the specification's `SpecifiedDraw`); the fork's template names them in a rename that passes silently on an error (`_swap_stream`), as for cs4, whose names held on HYSYS.

Mends from task 2: none. No other refusal in my files shows without the sets' forks; a quick test that stops in my files gets the replay and, where small and general, a mend with its tests first.

## Requests

None.

## Values of a case seen

None written anywhere. The test sets are read only as amendment 205 allows; no value or label of a set stands in this note, in the code or in a test.
