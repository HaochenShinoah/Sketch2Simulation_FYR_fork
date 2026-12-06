# FIX-D0E progress note (machine A, branch `sprint/fix-d0e`)

## RESUME (rewritten at every step)

- Updated: Sunday 6 December 2026, 16:30 UTC (the version before said 17:05 by a slip: commit 2 is of 16:19 UTC).
- Branch `sprint/fix-d0e`, cut from the ruled commit `9a0297f` (`sprint/b-s2-limit23`); worktree `C:\work\Sketch2Simulation_FYR_fork\.claude\worktrees\fix-d0e-a54842`.
- My files: `sketch2sim/optim/completion.py`, `completion_exec.py`, `completion_run.py`, their tests `tests/optim/test_completion*.py` and new tests `tests/optim/test_fix_d0e_*.py` (amendment 205, 205.3).
- Read: `RULES.md` whole; amendments 199 to 205 (none newer at 16:25 UTC).
- DONE: task 1, commit 1 `48253a0` (stand-in tests, `tests/optim/test_fix_d0e_border_feed.py`); task 1, commit 2 `46468be` (the change in `completion_exec.py` alone).
- The advising session's first quick test (`NT4` at `9a0297f` up to stage d0; run folder `C:\work\wt_b-s2_runs\runs\q_NT4_base`, read only) stopped at d0 with exit 8 on task 1's refusal, as expected: the fork built the column with its one feed from the border.
- Offline replay of that run's D0 (a script in my scratchpad, not committed: it takes the run folder's logged d0 reading, specification names and `d0_driver_*.json`, and the fork's step 7 and step 9 files, and runs `run_d0` on the stand-in, guarded from the real HYSYS): with the code at `9a0297f` (exported by `git archive`) it stops at the plan with the run's own text; with the code at `46468be` it runs every step of D0 to the record (outcome completed). It shows the code's own checks only, not what HYSYS does (see "What I am unsure of on HYSYS").
- WAITING: the advising session's quick test of `NT4` up to stage d0 at this branch (code of `46468be`).
- NEXT: task 2 (walk D0 for `NT4`, `NT1`, `NT5`, `NT6`; list every other refusal; small general mends, tests first), with the replay on each run folder the advising session names; then the whole of `tests/optim` once at my last commit.
- Test counts. At `9a0297f` (commit 1): `test_fix_d0e_border_feed.py` 5 failed, 1 passed; the 5 fail for this fault alone (the plan's refusal "is not the single product of a unit that stays"; the resize's put-back, `ops.Item(None)` or a put with no port); the 1 that passes is a pin of what does not change (a feed that leaves a tee's `Products` stays refused). At commit 2: `test_fix_d0e_border_feed.py`, `test_completion.py`, `test_completion_exec.py`, `test_completion_run.py` in one process: 334 passed; the D0 driver's tests that call D0 (`test_spec_loop_d0_driver.py`, `test_spec_loop_general_case.py`, `test_spec_loop_fold_wiring.py`, `test_r_s1_package_write.py`): 126 passed. The whole suite has not run yet (once at my last commit).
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

## Requests

None.

## Values of a case seen

None written anywhere. The test sets are read only as amendment 205 allows; no value or label of a set stands in this note, in the code or in a test.
