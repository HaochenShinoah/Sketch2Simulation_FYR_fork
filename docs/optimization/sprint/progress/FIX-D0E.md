# FIX-D0E progress note (machine A, branch `sprint/fix-d0e`)

## RESUME (rewritten at every step)

- Updated: Sunday 6 December 2026, about 16:55 UTC.
- Branch `sprint/fix-d0e`, cut from the ruled commit `9a0297f` (`sprint/b-s2-limit23`); worktree `C:\work\Sketch2Simulation_FYR_fork\.claude\worktrees\fix-d0e-a54842`.
- My files: `sketch2sim/optim/completion.py`, `completion_exec.py`, `completion_run.py`, their tests `tests/optim/test_completion*.py` and new tests `tests/optim/test_fix_d0e_*.py` (amendment 205, 205.3).
- Read: `RULES.md` whole; amendments 199 to 205.
- DONE: task 1, commit 1 (stand-in tests, `tests/optim/test_fix_d0e_border_feed.py`).
- NEXT: task 1, commit 2 (the change in `completion_exec.py`), the tests of my area, push, then `NEED: quick test` of `NT4` up to stage d0; then task 2 (walk D0 for `NT4`, `NT1`, `NT5`, `NT6`).
- Commits: commit 1 (this note and the tests).
- Test counts at `9a0297f` (commit 1): `test_fix_d0e_border_feed.py` 5 failed, 1 passed. The 5 fail for this fault alone: the plan's refusal ("is not the single product of a unit that stays") and the resize's put-back (`ops.Item(None)`, or a put with no port). The 1 that passes is a pin of what does not change (a feed that leaves a tee's `Products` stays refused).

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

## Requests

None.

## Values of a case seen

None written anywhere. The test sets are read only as amendment 205 allows; no value or label of a set stands in this note, in the code or in a test.
