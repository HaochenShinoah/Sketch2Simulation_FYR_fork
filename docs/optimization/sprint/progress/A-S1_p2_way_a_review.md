# A-S1: proposal 2, way (a), for A-S3's review (3 Dec, written 17:09 UTC)

Committed here at the advising session's request, because A-S3 reads the shared repository and not the group's notes folder. It differs from the first copy only where that copy pointed into the notes folder (a patch file, the round scripts and their logs) and in the timing of round 2.

## What to read

Proposal 2 is on A-S1's local branch `sprint/a-s1-p2-local` in the shared repository, tip 81d3226. It is not pushed, and every worktree of the clone on machine A sees it. The branch starts at 4340473, a commit of `origin/sprint/a-s1-launcher`; that branch's later commits, this file's among them, are notes only, and the local branch's commits touch no progress note. There is no patch file to apply: the commits are the same.

`git log --oneline 4340473..81d3226` lists its 13 commits:
- proposal 1, as reviewed (2): aa0f5ac (tests), 2ccf070 (code);
- the guards, as A-S3 reviewed them, both nits closed (5): a3a2bf1, 017d545, 670df67, 0d3f02f, 6f18e4e;
- FOR THIS REVIEW, proposal 2, way (a) (6):
  - b33ad49: the tests, written first;
  - 5383116: the chain module;
  - 8b68c4c: the launcher's switch and the hook;
  - 362e957: tests for A-S1's own review, findings 1 and 2 (finding 2's tests written first);
  - ea08b5d: the launcher's fix for finding 2;
  - 81d3226: the bench module's change in its additive form (see "The bench module" below).

To read the proposal alone: `git diff 6f18e4e 81d3226`. Seven files change: `sketch2sim/optim/chain_report.py` (new, 2231 lines), `run_search.py`, `tools/bench/run_search_strict.py`, `tests/optim/test_chain_report.py` (new), `test_run_search.py`, `test_run_search_strict.py`, `a_s1_fresh_run.py`.

Nothing of it is pushed. Code waits for the advising session's line that the build of Thu 20:00 is made. The proposal reaches the build of Fri 12:00 only if it is complete with A-S3's review and its tests and pushed by Fri 10:00; otherwise it is pushed by Fri 15:45. A-S1's note, `docs/optimization/sprint/progress/A-S1.md` on `origin/sprint/a-s1-launcher`, has the section "Proposal 2, way (a)".

## What Haochen's word asks

From the advising session's message of about 15:52, with its corrections of about 16:30. Amendment 45 will carry both.
- Way (a) of 29.7, item 5.
- No line taken out of `pareto_run.py` or `nominal_report.py`, and none changed there (both are unchanged in all six commits).
- F1's part is copied into a chain module and held equal by the `ast` test.
- The hook means the launcher imports neither `pareto_run` nor `nominal_report`.
- The chain report's four names are in `sketch2sim/optim/chain_report.py`, and the 40 names they reach are copied and held equal by tests. RULED at about 16:30: the four are copied, not moved, and their originals are dead in `nominal_report.py`, a cleanup for later.
- 0 hits of P-S1's audit on a chain run, without a list of allowed lines.
- A change of the bench module `tools/bench/run_search_strict.py` is additive only, named in the note before it is built.

## What changes

1. `sketch2sim/optim/chain_report.py`, new, 2231 lines. A script wrote it from the originals' `ast` line ranges.
   - From `pareto_run.py`: 19 names, 534 lines. These are F1's part of `finish_nominal_search` and the names it reaches. The function is cut at `if not bench_report:`: its lines 550 to 667, up to the return for `bench_report=False`.
   - From `nominal_report.py`: 44 names, 1493 lines. These are `CHAIN_LEFT_OUT`, `chain_basis_section`, `_removals_section` and `write_chain_report`, with the 40 they reach.
   - Its imports are the originals' own, each the same object.
2. `sketch2sim/optim/run_search.py`:
   - It takes `finish_nominal_search` (as `finish_chain_search`) and `write_chain_report` from `chain_report`, and imports no module of the bench report.
   - At the engine arm (step 9), a chain base takes the chain module's F1 with `bench_report=False`, then its report.
   - A bench base takes `finish_bench`: F1 and F2 of a bench base, handed over by the bench module.
   - Step 1, right after guard (i), refuses a bench base whose `finish_bench` is None or cannot be called: exit 2, `BENCH_HOOK_REFUSAL`, before any write and any HYSYS, at every arm and in a dry run.
   - At step 9, an F1 that returns None is F1's failure: `F1_NO_OUTCOME`, exit 9, the search stored.
   - `run()` and `main()` take the keyword `finish_bench`.
3. The bench module `tools/bench/run_search_strict.py` hands over `pareto_run.finish_nominal_search`, in `run()` (by `setdefault`, so a caller's own hook is kept) and in `main()`.
4. The tests:
   - `test_chain_report.py` (new):
     - each copy equals its original by `ast` and by its text;
     - the module holds the copies and their imports only, and no import reaches a bench module;
     - each imported name is the object the originals use, and none is unused;
     - on a stand-in chain run, both copies of F1 and of the chain report write the same files and outcome fields.
   - `test_run_search.py`:
     - the launcher's file imports neither bench module (an `ast` walk);
     - the hook's refusal (None or not callable; engine, random, dry run);
     - an F1 that returns None gives exit 9 (with and without `--verify-front`);
     - `main` hands the hook on;
     - fresh-process runs: a chain run loads neither bench module, and a run through the bench module loads both;
     - `Case.run` and `bench_main` hand the hook over for a bench base, as the bench module does.
   - `test_run_search_strict.py`: the bench module hands the hook over through `run` and `main`.
   - `a_s1_fresh_run.py`: it reports the bench report's modules loaded at the run's end.

## The bench module: its change against 6f18e4e, additive, as named in the note before it was built

- (a) A paragraph is added to the module's docstring.
- (b) One import line is added: `from sketch2sim.optim import pareto_run`.
- (c) In `run()`, a comment and `launcher.setdefault("finish_bench", pareto_run.finish_nominal_search)` are added before the launcher is called.
- (d) In `main()`, the one call of `run_search.main` gets the keyword `finish_bench=pareto_run.finish_nominal_search`. This is the only existing line that changes; no line is removed.

8b68c4c had also changed the import line and two lines of `run()`'s docstring. 81d3226 puts them back, after the advising session's correction of about 16:30.

## A-S1's own review (one agent over 6f18e4e..8b68c4c, read only; its report came in at about 16:41)

- (1) BUG, FIXED (362e957, tests only). Three tests called the launcher's `main` on `Case`'s bench base without the hook and expected exit 0; the refusal gave exit 2. Test round 1 confirmed it: `test_run_search.py` alone, 3 failed and 127 passed. Every command-line test on a bench base now goes through `bench_main`, which hands the hook over as the bench module does.
- (2) LOW, FIXED (ea08b5d; tests in 362e957, failing first).
  - A hook that cannot be called passed step 1 and failed only at step 9, after the whole search. It is now refused at step 1.
  - A hook that returns None (for example the chain module's copy of F1 with `bench_report=True`, which runs off the end of its cut) ended with exit 0, with no front and no report. It is now F1's failure, exit 9.
  - `pareto_run.finish_nominal_search` returns an outcome at each of its four returns.
- (3) INFORMATIONAL, NOT CHANGED (stated limits):
  - The run manifest records no source of F1 and F2 for a bench base, whereas an injected engine is recorded as costing `injected`.
  - A caller that registers the bench costing and hands the hook itself bypasses the bench module's full-study refusal, as it could before through the registration alone.
- Verified by the agent, no finding:
  - the 63 blocks equal their originals in text; F1's copy is the original's first 118 lines;
  - a symtable pass resolves every global of each copy as in its original;
  - the copies use no `__file__` or `__name__`, and hold no cache or lock of their own;
  - the four classes now defined twice (`StoredRunError`, `NominalOutcome`, `ReportError`, `ReportFiles`) are caught only as `ValueError` or `Exception`, and nothing checks them by `isinstance`;
  - neither bench file has changed on any sprint branch since its merge base;
  - the launcher's import closure reaches neither bench module nor `scenario_run`, also over `sprint/a-s2-screening-capex`'s package;
  - the three monkeypatches of `pareto_run.finish_nominal_search` act through `Case.run` on bench bases only.
- Minor, in the tests: `_free` in `test_chain_report.py` treats a name bound in an inner scope as local. The agent's symtable pass finds no global shadowed that way.

## Points for A-S3

- The F1 cut. `_f1_part` in the test cuts the last `with`'s body after `if not bench_report:`. Is that the line, and does the original do anything after it, with `bench_report=False`, that the copy drops?
- The stand-in exercises little of F1. F1 verifies no point there (`insufficient_calibration`, 0 points, also with `--verify-front` at budgets 30 and 60). So the cold-verification path is held only by the `ast` equality and the identity of the imported objects. Is that enough, or should a test with a calibrated stand-in be asked for?
- Callers of the launcher at 2ee713c:
  - the bench module, which hands the hook over;
  - `tools/sprint/run_case.py:2050`, a child on a chain base;
  - `Case` in `test_run_search.py`, which hands the hook over for a bench base and so reaches A-S3's `test_a4_correction.py` (2084, 2151, 2948) and B-S2's `test_agents_e2e.py`;
  - `acceptance.py` and `tools/bench/acceptance_bench.py`, which use the launcher's light gate, census and refusal only.
  - Is there a caller that starts a bench base some other way? It is now refused at step 1. Guard (i) already refused it when no bench costing was registered.
- Module-level names copied: `_SHA`, `_FINISHED`, `_EDIT_MEMBERS`, `BENCH_REPORT_LEFT_OUT`, `LABELS`, `PLOT`, `_CHART_STYLE`, `_FALLBACK_SCRIPT`, `_VIEWS`, `_GENERATION`, `_OUTPUTS`, `_PENDING`, `CHAIN_LEFT_OUT`. A-S1 and its agent read them as constants. `_PENDING` is the file name `.nominal-report-pending`, the same in both copies.
- Finding 2's fix: is exit 9 the right exit for an F1 that returns None, and is refusing a hook that cannot be called at step 1 enough? A wrong signature still fails only at step 9, as `TypeError`, exit 5.

## The test runs

Both rounds ran on exports of the build 2ee713c, with the files of one local commit laid over. Each laid file was first checked equal at 2ee713c and at 4340473. No HYSYS was used. Their logs are beside this file, `A-S1_p2_round1_log.json` and `A-S1_p2_round1b_log.json`, as written, except that the scratch folder the trees were exported to is written `<scratch>`. The scripts that ran the rounds are not in the repository.

**Round 1 (16:28:12 to 16:44:37), on b33ad49, 5383116 and 8b68c4c:**
- Failing first:
  - b33ad49's tree (the tests without the chain module): the 10 new or changed tests, 10 failed.
  - 5383116's tree (the chain module, the launcher unchanged): `test_chain_report.py` 3 passed and 1 failed, the run of both copies.
- 8b68c4c's tree:
  - the 10 passed;
  - each file alone: `test_chain_report.py` 4, `test_run_search_strict.py` 7, `test_pareto_run.py` 24, `test_plain_base.py` 87, `test_a4_correction.py` 172, `test_agents_e2e.py` 1, `test_nominal_report.py` 65 (and 2 skipped), `test_nominal_report_cost_engine.py` 3, `test_capex_gap_reporting.py` 28, `test_scenario_run.py` 30, `test_agents_a3.py` 19, `test_agents_a1_note.py` 30, `test_stored_files.py` 5, `test_record_check.py` 103, all passed;
  - NOT AS EXPECTED: `test_run_search.py` 3 failed, 127 passed. These are finding 1's three tests, the same 3 with the touched files together.
- P-S1's audit:
  - on 8b68c4c's tree: exit 0, 0 hits, 119 modules. It reaches `chain_report` and none of `nominal_report`, `pareto_run` and `scenario_run`.
  - on 2ee713c: exit 1, 16 hits (15 in `nominal_report.py`, 1 in `plain_base.py`, which proposal 1 removes), 123 modules.
  - The audit's own allowances are 30 on both trees.

**Round 1b (16:51:14 to 17:08:23), on the fixes:**
- Failing first, 362e957's tree (the new tests on 8b68c4c's code): 3 failed, 5 passed.
  - The 3 failures are finding 2's refusal test and its None test, with and without the cold verification.
  - The 5 passes are the command-line tests of finding 1, fixed in tests.
- ea08b5d's tree: the 8 passed.
- 81d3226's tree (the tip):
  - each file that loads the launcher, alone: `test_run_search.py` 132, `test_run_search_strict.py` 7, `test_chain_report.py` 4, C-R's `test_run_case.py` 291, `test_acceptance.py` 146, A-S3's `test_a4_correction.py` 172, B-S2's `test_agents_e2e.py` 1, `test_pareto_run.py` 24, `test_record_check.py` 103, all passed;
  - the touched files together: 254 passed.
- P-S1's audit of the tip: exit 0, 0 hits, 119 modules. It reaches `chain_report` and none of the three bench modules.

**Round 2** follows A-S3's review and A-S1's fixes. It needs machine A's seat: after tonight's smoke, or before 18:05 if the review and the fixes are done by then.
