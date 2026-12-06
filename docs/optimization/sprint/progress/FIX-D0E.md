# FIX-D0E progress note (machine A, branch `sprint/fix-d0e`)

READ IN (Sunday 6 December 2026, 20:25 UTC): a successor session of the new account continues FIX-D0E in this folder, on `sprint/fix-d0e` at `2f04833` (equal to origin, no uncommitted file). Read whole: `RULES.md` (of `sprint/dec7` at `61a7761`); amendments 205, 206 and 207 of `briefs/AMENDMENTS.md` on `sprint/dec7`; this note, its RESUME block first; the note `FIX-D0E_ahead_cap.md` of `sprint/ahead-cap` at `08da477`. No request to FIX-D0E stands in the other branches' notes. This paragraph is the only change; every other line of this note stands as at `2f04833`. Nothing is started: I wait for the advising session's order.

TAKEN BACK (amendment 206): the tall column's guard stands on `sprint/ahead-cap` at `08da477d` (the same code and tests as `441f8d5` and `a17e10b` under new commit ids, cut from the third integration `1f0c308`, with its own note `FIX-D0E_ahead_cap.md`); it stood on this branch from 19:27 UTC (`a17e10b`, `441f8d5`, note `7999449`) to the revert that follows `7999449`, and is taken back because Haochen has not approved it. The lines and the section below that name the tall column describe that guard, not this branch.

## RESUME (rewritten at every step)

- Updated: Sunday 6 December 2026, after the tall column (the advising session's task of 6 December: a build ahead of Haochen's word, for a trial integration only; it enters nothing that counts before his word).
- DONE: the branch brought to the third integration `1f0c308` by the one `git merge --ff-only` the advising session ordered (it holds my `533f8e0` and the other branches' mends); on it the tall column (section below), tests first: commit 1 `a17e10b` (stand-in tests, `tests/optim/test_fix_col_tall_cap.py`; at the base 7 failed for this fault alone, 2 passed as pins); commit 2 `441f8d5` (the change: `column_step.py` and six places of `stage.py`). Not yet on HYSYS.
- Test counts at `441f8d5`: the new file with `test_fix_col_reflux_raise.py`, `test_spec_loop_column_step.py`, `test_spec_loop_stage.py`, `test_spec_loop_long_order.py`, `test_spec_loop_call_limit.py`, `test_spec_loop_free_rounds.py` and `test_spec_loop_general_case.py`, one process: 430 passed (the new file alone: 9 passed). Not the whole of `tests/optim` (the advising session runs it on the merged tree). Existing tests touched by the tall column: none.
- DONE before: the reflux raise (section below), tests first: commit 1 `6d6ddfd` (stand-in tests, `tests/optim/test_fix_col_reflux_raise.py`; at the base 20 failed for this fault alone, 1 passed, G9 a pin); `705fc69` (that file's lint only: noqa F811 on its three fixture parameters, ruff format; no assertion changed); commit 2 `bf999e9` (the change: `column_step.py`, `templates.py`, `defaults.csv`, `stage.py`'s two places, and the tuple of one existing test); note `533f8e0`. The advising session's word: it ran on HYSYS as built in its quick test.
- Test counts at `bf999e9`: the new file with `test_spec_loop_column_step.py`, `test_spec_loop_stage.py`, `test_spec_loop_long_order.py` and `test_spec_loop_call_limit.py`, one process: 345 passed (the new file alone: 21 passed). Also the two files that read every row of `defaults.csv`, `test_spec_loop_templates.py` and `test_spec_loop_values_agent.py`: 45 passed. Not the whole of `tests/optim` (the advising session runs it on the merged tree).
- Existing tests touched by the reflux raise: one, by its tuple only, `test_spec_loop_call_limit.py::test_the_fills_prompt_shows_every_row_but_the_one_that_sets_the_run`.
- PROVEN ON HYSYS: the advising session's quick tests at the integration commit `d0d3bf20` (my `fee2088` merged with the three other branches on the ruled commit), each from its kept fork to stage d0: `NT4`, `NT1`, `NT5` and `NT6` all ended with exit 0 (run folders `q_NT4_d0_int1`, `q_NT1_d0_int1`, `q_NT5_d0_int1`, `q_NT6_d0_int1` under `C:\work\wt_b-s2_runs\runs`). The review: neutral for the development cases (`plan_build` gives the same build, field by field, on the logged D0 readings of Oracle 3, the section and whole cs4); may be merged with no correction.
- DONE after the review (tests and note only, no code): test 6 below (a border feed named as a tear is still refused); the limit's sentence made exact (`a04ce39`).
- DONE: the whole of `tests/optim`, once, at `dbb23ea` (the code of `46468be`), one process: 24 failed, 12387 passed, 5 skipped, 4027 s. None of the 24 comes from my change (section "The whole suite" below).
- DONE: the reading of `NT3` (section "`NT3`" below), no code: D0 takes a column whose only top product is a vapour as any column; the loop's start pair writes its rate goal on the template's liquid draw ("Distillate Rate"), which this form does not have.
- Task 2 walked (section below): no other refusal in my files for the four sets; no mend beyond task 1. The advising session's two points on task 1 are checked (section below), and the new rule of every mend holds for task 1's change.
- Branch `sprint/fix-d0e`, cut from the ruled commit `9a0297f` (`sprint/b-s2-limit23`); worktree `C:\work\Sketch2Simulation_FYR_fork\.claude\worktrees\fix-d0e-a54842`.
- My files: `sketch2sim/optim/completion.py`, `completion_exec.py`, `completion_run.py`, their tests `tests/optim/test_completion*.py` and new tests `tests/optim/test_fix_d0e_*.py` (amendment 205, 205.3).
- Read: `RULES.md` whole; amendments 199 to 205 (none newer at 16:25 UTC).
- DONE: task 1, commit 1 `48253a0` (stand-in tests, `tests/optim/test_fix_d0e_border_feed.py`); task 1, commit 2 `46468be` (the change in `completion_exec.py` alone).
- The advising session's first quick test (`NT4` at `9a0297f` up to stage d0; run folder `C:\work\wt_b-s2_runs\runs\q_NT4_base`, read only) stopped at d0 with exit 8 on task 1's refusal, as expected: the fork built the column with its one feed from the border.
- Offline replay of that run's D0 (a script in my scratchpad, not committed: it takes the run folder's logged d0 reading, specification names and `d0_driver_*.json`, and the fork's step 7 and step 9 files, and runs `run_d0` on the stand-in, guarded from the real HYSYS): with the code at `9a0297f` (exported by `git archive`) it stops at the plan with the run's own text; with the code at `46468be` it runs every step of D0 to the record (outcome completed). It shows the code's own checks only, not what HYSYS does (see "What I am unsure of on HYSYS").
- WAITING: the probe run of `NT3` (`q_NT3_probe_d0_int1`, to stage d0), which the advising session sends me when it has run; nothing is built for `NT3` before its word.
- Test counts after test 6: `test_fix_d0e_border_feed.py` with the three `test_completion*.py` files, one process: 335 passed.
- Test counts. At `9a0297f` (commit 1): `test_fix_d0e_border_feed.py` 5 failed, 1 passed; the 5 fail for this fault alone (the plan's refusal "is not the single product of a unit that stays"; the resize's put-back, `ops.Item(None)` or a put with no port); the 1 that passes is a pin of what does not change (a feed that leaves a tee's `Products` stays refused). At commit 2: `test_fix_d0e_border_feed.py`, `test_completion.py`, `test_completion_exec.py`, `test_completion_run.py` in one process: 334 passed; the D0 driver's tests that call D0 (`test_spec_loop_d0_driver.py`, `test_spec_loop_general_case.py`, `test_spec_loop_fold_wiring.py`, `test_r_s1_package_write.py`): 126 passed. The whole suite: section below.
- Existing tests changed by task 1: none. `D0_VERSION` stays `m1-d0-stage2-2`: no input that D0 accepted before is written otherwise (a column fed from the border was refused before any write).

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

## The whole suite at `dbb23ea` (the code of `46468be`)

One process, no workers, 16:35 UTC to about 17:42 UTC: 24 failed, 12387 passed, 5 skipped, 427 warnings, 4026.80 s. My files' tests and the D0 driver's tests that call D0 pass. The 24 failures, none from my change:

1. 21 tests of the M2 evidence (`test_m2_first_e1_attempt3.py` 1, `test_m2_first_e1_attestation.py` 5, `test_m2_first_e1_driver.py` 7, `test_m2_run6_evidence.py` 8). They stop on "unqualified M2 planning source": `m2_run6_evidence.PLANNER_RELEASE` pins the sha256 of 25 planning sources, and `check_paths` stops at the first source whose bytes differ. Hashed from git (a script in my scratchpad, not committed), the ruled commit `9a0297f`'s own blobs already differ from 10 of those pins, `completion_exec.py` among them and first in the check's order; so the same tests stop at `9a0297f` on the same source, before my change. A pin of M2 is not mine to move (rule 17: no existing pin moves); its owner re-pins it, or the advising session rules on it.
2. 3 tests `test_m2_deferred_run3.py::test_fresh_process_import_boundary[first-e1|verify-first|producer-first]`. They start the base interpreter as the venv `<repository root>/.venv` (`__PYVENV_LAUNCHER__`, lines 200 to 228 of the test; the child asserts that prefix, line 114); a worktree has no `.venv` (it stays in the main checkout), so the child has no packages and fails on `import pytest` (`ModuleNotFoundError`). They need a run from the main checkout, not a change.

Not run at `9a0297f` with pytest (the whole suite is allowed once at my last commit); the hash check above stands in for it for the 21.

## `NT3` (reading only; nothing built before the advising session's word)

The form: a column whose only top product is a vapour (role `overhead_vapour`, the column's `TopVapourProduct`), with no liquid distillate drawn. No values of the set are read or written here; the probe run `q_NT3_probe_d0_int1` shows what HYSYS does.

What D0 does with it (my files):

1. P2 (`completion.py` 1699 to 1701): a column needs one of its two top products (`TopVapourProduct` and `TopLiquidProduct` are both `TOP` in `_COLUMN`, lines 141 to 142); the vapour alone meets it. Step 5 adds a missing outlet only to a vessel or a reactor, never to a column, so D0 leaves the top as drawn.
2. The specifications are the driver's (`d0_driver.d0_arguments`, 1325 to 1496): two, `"{component} Purity"` (`clmcompfracspec`) and `"{component} Recovery"` (`clmcomprecoveryspec`) (`SPEC_NAMES`, line 101; `completion_exec.SPEC_TYPES`, line 580), both on the one draw that `_column_draw` (1116 to 1160) finds by tracing the sheet's product upstream through units with one inlet to a product of the column, of any role (`TOP_PRODUCT_ROLES = ("distillate", "overhead_vapour")`, 1164, or the bottoms). For a product drawn at the top of this form, the draw is the overhead vapour.
3. `check_arguments` (`completion_run.py` 661 to 703) asks the two types exactly; `plan_build` asks that the draw be among the column's outlets, which hold the vapour product. Neither reads a phase.
4. `create_column_specs` (`completion_exec.py` 1885 to 1996), for each specification: `Specifications.Add(type)`, `IncludedComponents.Add(component)`, `SpecifiedDraw = cf.MaterialStreams.Item(draw)` (the column-internal copy, under the outside stream's name), `IsActive = False`, each read back (the name, `TypeName`, `IncludedComponents.Names`, `SpecifiedDraw.name`). No goal and no phase is written. The calls are the same for a vapour draw as for a liquid one.
5. On HYSYS (registry, `sketch2sim/optim/hysys/hysys_com_facts.json`): `column_specification.SpecifiedDraw.put` (verified, P11) bound a recovery specification to a column-internal vapour draw (cs4's vent), and the column converged at two goals. D0's table of members (`_STAGE_2_TABLE` in `completion_exec.py`) cites `SpecifiedDraw.put.2`, the entry of a liquid product (P9, P11, R2). A purity specification (`clmcompfracspec`) on a vapour draw is in no entry: untested. The specification's `Phase` member is listed in the type library only (`column_specification.Phase.get`, never executed); whether a fraction on a vapour draw needs it is untested too. D0 leaves both specifications inactive, so neither acts before the loop.
6. The vapour copy's name: the fork attaches the outside stream with `TopVapourProduct` (`connect_column_product`, `_COLUMN_PRODUCT_MEMBERS` in `sketch2sim/instructions/hysys_template_base.py`, 223 to 228); HYSYS named cs4's vapour copy after its outside stream (P11 bound by that name). So the lookup by name in step 4 is expected to find it, as for cs4.

So D0 is expected to complete for this form; the probe shows it.

What stays of the template's liquid draw: the fork's column is the template's (a partial condenser with a vapour and a liquid draw; its five specifications Reflux Ratio, Ovhd Vap Rate, Distillate Rate, Reflux Rate and Btms Prod Rate: `column_flowsheet.Specifications.get`, P2; "Distillate Rate" is bound to the template's internal liquid draw: `column_specification.SpecifiedDraw.get`, P9). With no outside stream for the liquid, the fork attaches none (`TopLiquidProduct` is not put). Whether the internal liquid draw is still in the column after the build, and whether the column then runs, is read neither by D0 nor by any registry entry. The nearest entry is the mirror form: P1's partial condenser without its vapour product, with the vapour rate's specification off, never ran and raised nothing (`column_flowsheet.Run.call.5`, negative). The probe's saved case can tell (the column flowsheet's `MaterialStreams.Names` and the specifications' draws).

What the loop then does (not my files; read only):

1. The condenser: `d0_driver.condenser_type` (1605 to 1616): an answered type wins; else "partial" when `overhead_vapour` is among the column's products, else "total". `answers.CONDENSER_TYPES = ("total", "partial")` (line 118): there is no third form. "partial" writes nothing (`templates.CONDENSER_TYPE_CODES = {"total": 1}`, 450 to 452), so the template's partial condenser stays with its liquid draw; an answered "total" writes `CondenserType = 1`, which made the template's condenser a total one (registry `condenser.CondenserType.put`, P2), against the drawn vapour.
2. A partial condenser gets the "Condenser Temperature" specification (`case.py` 275 and 282 to 283; created when missing, `stage.py` docstring step 4), its value from the answers or the question `q_condenser_temperature_<column>` (`case.py` 462 to 534), and it stays active beside every pair: "A partial condenser has one degree of freedom more" (`templates.SPEC_PAIRS` docstring, 442 to 448). That count is a partial condenser's with both top products.
3. The start pair: `START_PAIR = ("reflux_ratio", "distillate_rate")` (`stage.py` 194), named by `TEMPLATE_SPEC_NAMES = {"reflux_ratio": "Reflux Ratio", "distillate_rate": "Distillate Rate"}` (`case.py` 73 to 78, copied at 277). A top product of either role takes the top rule (`stage.py` 3290 to 3338; `templates.start_pair`, 524 to 545: D = F z / x_D, the reflux ratio by `case_basis.default_reflux`); a product at the bottom takes the bottom rule (`start_rule.bottom_start`: D = F - B). Either way `start_proposals` (`stage.py` 1557 to 1592) writes D with `Goal.SetValue` in kgmole/h on `{column}/{spec_names['distillate_rate']}` (line 1582): the template's "Distillate Rate", the rate of the liquid draw. The slot is `start_distillate_rate` (`templates.py` 366 to 377; `column_step.py` 98 to 105 and 351 to 363).
4. So for this form the rate meant for the top product goes to a liquid draw that the drawing does not have; with the pair and the condenser temperature active, the drawn vapour's rate is what the condenser temperature leaves.
5. What the start pair would need for this form: the top product's own rate specification, the vapour draw's (the template's "Ovhd Vap Rate", a `clmdrawspec`, which the loop names nowhere), with the reflux ratio; and the liquid draw at no flow or absent. Which of these HYSYS takes (an active "Distillate Rate" at no flow beside "Ovhd Vap Rate"; or no liquid draw, one degree of freedom less, with or without the condenser temperature) is in no registry entry and no development run. Whether "Ovhd Vap Rate"'s draw follows the renamed vapour copy is unread too (the registry read `SpecifiedDraw` on "Distillate Rate" only).

The code places where a liquid distillate is assumed:

- `spec_loop/case.py` (FIX-LOOP): 73 to 78 and 277, the rate's specification is "Distillate Rate"; 275 and 282 to 283, a partial condenser adds the condenser temperature beside the pair.
- `spec_loop/stage.py` (FIX-LOOP): 194, `START_PAIR`; 1382 and 1551, the questions' start goals `["distillate_rate", "reflux_ratio"]`; 1557 to 1592, `start_proposals` (the rate on "Distillate Rate", 1582); 2255 to 2278, `kept_start_goals` (the role `distillate_rate`, 2271), and its caller on a switch, about 4315 to 4325; 3290 to 3338, a top product of either role takes the top rule; docstring step 4, a partial condenser's temperature.
- `spec_loop/templates.py` (no fix session's): 366 to 377, the slot `start_distillate_rate`; 436 to 448, `SPEC_PAIRS` (two pairs hold the distillate rate) and the partial condenser's one degree of freedom more; 450 to 452, `CONDENSER_TYPE_CODES` ("partial" keeps the template's liquid draw); 524 to 545, `start_pair` (the top product named a distillate, D = F z / x_D).
- `spec_loop/column_step.py` (no fix session's): 98 to 105, the slot map; 351 to 363, the goals' `distillate_rate`.
- `spec_loop/start_rule.py` (no fix session's): 84 to 94 and 252 to 339, the bottom rule's D = F - B on the distillate rate.
- `spec_loop/answers.py` (FIX-LOOP): 118, `CONDENSER_TYPES` ("total" or "partial": no condenser with a vapour product alone).
- `spec_loop/d0_driver.py` (FIX-D0D): 1605 to 1616, `condenser_type` ("partial" for a column with an overhead vapour: the template's condenser with its liquid draw).
- My files: none. `plan_build`, `check_arguments` and `create_column_specs` read no phase; P2 takes either top product.

## The reflux raise (the advising session's task of 6 December, on Haochen's approval of 17:38 UTC)

Built as item 3 of the task states it, tests first. Files (named by the task, not my files of amendment 205): `spec_loop/column_step.py`, `spec_loop/templates.py`, `spec_loop/defaults.csv`, `spec_loop/stage.py` (the two places only) and the tuple of one existing test.

The rule as built (`column_step.run`, keyword `reflux_raise`; `reflux_raise_goal`):

1. At the stop where today's call ends (`if not later or not _goes_on(ramp) or "order_ended" in ramp`), raise k is made only where all of this holds: the call asks (`reflux_raise`), takes the order (`in_order`) and is of half `both`; no pair is left, `_goes_on(ramp)`, no `order_ended`; the start pair holds the reflux ratio and the call's first purity pair is purity with the reflux ratio; that pair's first ramp went up (target above `from`) and the last ramp on it has `reached` not None; k is at most the row `COLUMN-REFLUX-RAISES`; the goal, the start goal of the reflux ratio times the row `COLUMN-REFLUX-RAISE` to the power k, is finite and inside the range of the slot `start_reflux_ratio` (the door's own bounds, read from the slot). Else today's stop, unchanged.
2. Then the time left must hold two writes and two runs (`2 * clock_write_run_s(door)`); else `out_of_time` before `reflux raise k of n` on the last ramp and today's stop, with no write.
3. One write: `switch_pair` on the start pair, as the set back does, and the goal on the slot `start_reflux_ratio` (`goal_proposal(case, "reflux_ratio", goal, which="start", source="rule", ref="reflux raise k of n")`). Nothing is read from the column for it; the distillate rate's goal is not written. A write not taken, or a run that does not converge: today's stop with `case_changed`.
4. One run; then the ramp is planned again from the purity the column reads, on the call's first purity pair, and today's loop runs it unchanged (switch, steps, halvings, set back). The other pair is not tried again. A ramp that reaches the sheet's purity passes the call; one that stops comes back to point 1 for raise k+1.
5. The result: `reflux_raises`, one entry per raise (`k`, `of`, `value`, `took`, `converged`, `why` where it did not take, and `ramp`: `from`, `target`, `steps`, `done`, `position`, `reached` of the ramp that followed, None where none was planned); the entry of `pairs_tried` after whose stop the raise was made carries the same entry (without the ramp) under `reflux_raise`; `pairs_text` names each raise ("reflux raise k of n: the start pair on again with the reflux ratio's goal at ..., and run: converged ...").

The rows: `COLUMN-REFLUX-RAISE` (1.5, no unit) and `COLUMN-REFLUX-RAISES` (4, unit `raises`), label DEFAULT, quantity other, rule value, source `operational limit`, directly after `COLUMN-PURITY-HALVINGS` (the file's last rows). Both are in `RUN_ROWS` as its last items, so no prompt shows them. Readers `templates.reflux_raise_factor` (a number above 1) and `templates.reflux_raise_count` (a whole number of at least 0), each a `ValueError` otherwise or with no row; the stage reads both where it reads `purity_steps` and `purity_halvings`, before its session. The stage gives `reflux_raise=by_rule and half == "both" and part == "column"` at its one call of the step.

Tests (`tests/optim/test_fix_col_reflux_raise.py`; every number made up; no value of a set):

- T1 one raise passes; T2 a second raise follows where the first ramp stops; T3 four raises, then today's stop, its words naming each raise, no `case_changed`; T4 a raise whose start run does not converge stops with `case_changed`; T5 through the stage: the column part's rule call raises once and the stage ends solved, no free round; T6 the rows and their readers, and a bad row ends the stage before HYSYS (five cases).
- Guards, each: no raise, and the write log equals today's line by line: G1 the count row at 0; G2 no keyword, and `reflux_raise=False`; G3 a call without `in_order`, and a final half; G4 a first ramp that goes down; G5 a switch to purity with the reflux ratio that did not converge; G6 a time left that does not hold the raise (its `out_of_time` names the raise); G7 a raised goal above the slot's range; G8 the second pair passes (the path of the development cases); G8b a call whose first purity pair holds the distillate rate; G9 the long order's rule calls ask for no raise.
- At the base (commit 1, `6d6ddfd`): 20 failed, for this fault alone (no keyword, no rows, no readers), 1 passed (G9, a pin). At `bf999e9`: 21 passed; with the four files of the task, one process: 345 passed.

What differs from the task's text (the code wins where a line or name did not fit; none did):

1. `run` makes a raise only with `in_order` and in half `both` too, beside the keyword. The stage's keyword gives exactly that; a direct call that asks without `in_order` (the builder's form), or a final half (which writes no start goal), makes none (G3).
2. Condition (c)'s "the ramp holds no `order_ended`" is kept as written; the code marks `order_ended` only while a pair is left, so once no pair is left it never holds. I added no other condition: under (b) to (d) every ramp of the call starts from a read on the start pair, so a stopped ramp leaves the purity goal off the sheet's.
3. The lines after the step's `except` blocks that list the pair being tried when an error (not a stop) ends the call: after a converged raise the same pair, begun again, is listed too; without a raise these lines give what they gave. `stop_here` is annotated `NoReturn` (no behaviour).
4. The test G8b is beyond the task's list (item 3 (b): the first purity pair holds the distillate rate).

Existing tests touched: one, by its tuple only: `tests/optim/test_spec_loop_call_limit.py::test_the_fills_prompt_shows_every_row_but_the_one_that_sets_the_run` (`run_rows` gets `tpl.REFLUX_RAISE`, `tpl.REFLUX_RAISES` as its last items). No other existing test failed or changed.

Not shown here: what HYSYS does. A raise comes only where today's rule call in part `column` stops after both pairs; where the second pair passes no raise is made (G8). That Oracle 3 and whole cs4 stay as they are, and that the separation section is the one approved change, is the task's premise from the runs it has read; I read no run folder for it. The advising session's quick tests show it.

## The tall column (the advising session's task of 6 December; a build ahead of Haochen's word)

The fault, as the task states it: on a column with very many stages one solve at a high iteration cap can outlast the deadline of one `Run` (`column_step.RUN_S`), whose timeout ends the HYSYS session and the stage. The rule's own start cap keeps a solve short; a builder's `iteration_cap` or the fixed menu's raise lifts it.

Built on `1f0c308`, tests first, in form (i) of the two the task gave (the smaller: the rule lives in one function, and the stage passes a count it already reads; form (ii) needed the same three keywords and a door attribute beside them). Files: `spec_loop/column_step.py` and `spec_loop/stage.py`, six places, none in `column_action`, `cannot_start`, `part_of` or `column_again` (FIX-AGENTS's places).

The rule as built:

1. `column_step.cap_top(defaults, stages=None)`: the row `COLUMN-CAP-START` where `stages`, the tray count of the D0 record, is above the row `COLUMN-STAGES-MAX` (a tall column); else the row `COLUMN-CAP-MAX`, also where the count is not known (None).
2. `check_params`, `flat_help` and `run` take a keyword `stages=None` and take the upper end of `iteration_cap` from `cap_top`. A builder's cap above it is refused by the check's own words for a parameter out of its range, with the range of the column at hand: a try, no write. The help shows the same range.
3. The stage gives the record's `trays` (read already for the release deadline): at its one call of the step, in `column_check`, in the `flat_help` of `column_table` and of `column_after`, and as `cap_hi` of `cap_range`.
4. `column_raise_cap` gives None where `cap_top` lies below the raise's own cap (`column_cap(defaults, final=True)`, the row `COLUMN-CAP-FINAL`); with the rows as they stand that is a tall column and only it. Else it gives today's raise.

What holds: no new row, no changed value of a row, no new named stop; `RUN_S`, `clock_write_run_s` and `column_call_s` unchanged. At the row's own count and below, and with no count, every place gives what it gave. No existing stand-in has a tall column, so no existing test changed.

Tests (`tests/optim/test_fix_col_tall_cap.py`; the tall count is the row's value plus 1; every other number made up; no value of a set):

- the check refuses the start cap plus 1 on a tall column, naming the column's range, and takes the start cap; `run` refuses that cap with no write;
- at the row's own count, and with no count, the top cap is taken as today;
- the help shows the range of the column at hand;
- the rule's call at the start cap writes the same on a tall column as with no count (write log and result);
- through the stage, a builder's call above the start cap on a tall column: the range it is shown, the problem it gets, no cap above the start cap written;
- the fixed menu on a tall column makes no raise of the step; at the row's own count, today's raise to the final cap (a pin);
- the stage gives the step the record's tray count;
- the task's one more test: a column that passes by the rule alone (no builder, no raise) gets the same caps and writes the same, line by line, tall or not (a pin: two stand-in chains, one of them tall).
- At the base (commit 1, `a17e10b` on `1f0c308`): 7 failed, for this fault alone (no keyword `stages`; the help shows the top cap; the fixed menu raises to the final cap; the stage gives the step no count), 2 passed as pins. At `441f8d5`: 9 passed; with the area's files, one process: 430 passed.

What differs from the task's text:

1. With `column_raise_cap` None, the fixed menu does not call the step again, but its own branch for a part without a raise (`free_rounds.FreeRounds.fixed`, `raise_cap_once`) still runs: it writes the column's `MaximumIterations` at the top of `cap_range`, which on a tall column is the start cap, by `fallback`, and runs nothing; the part's last result stays. I left that branch as it is (`free_rounds.py` is FIX-AGENTS's file now); the test pins that write.
2. The guard in `column_raise_cap` compares the caps, not the count; with the rows as they stand it selects the same columns.

Not shown here: what HYSYS does with that write of the cap the column already has, and whether a tall column now ends within its deadlines. The advising session's check of Oracle 3 at a given tall count (amendment 199) stays open on its side.

## Requests

None.

## Values of a case seen

None written anywhere. The test sets are read only as amendment 205 allows; no value or label of a set stands in this note, in the code or in a test.
