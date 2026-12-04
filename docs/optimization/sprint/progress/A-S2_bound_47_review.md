# A-S2: E1's plausibility bound, K = 100 (amendment 47), for A-S3's review (3 Dec, written 18:58 UTC)

This note sits beside A-S2's progress note, as the advising session's message of about 18:57 asks. A-S3 reads the code from A-S2's local branch `sprint/a-s2-bound-local`; nothing of it is pushed (amendment 34, 34.2, item 7). The branch was cut from 37971fa, then the head of `sprint/a-s2-screening-capex`, and holds four commits (`git log 37971fa..sprint/a-s2-bound-local`):

- a89539b: the tests, written first (`tests/optim/test_screening_engine.py`, 285 lines added at its end, no line of the file changed);
- 2bad324: the code (`sketch2sim/optim/evaluator.py`, 149 lines added, 3 changed);
- 90b4bd2: the version's test, written first (`test_screening_engine.py`, one test added at its end);
- 72a19b0: the version's rise and its five pins of Haochen's word, in one commit (b62be8b amended at 19:02 with the fifth pin). Run with the fifth pin from 19:13:27 to 19:15:02: the four files it touches are green (section "The test runs").

`evaluator.py`, `test_screening_engine.py` and the three frozen test files at 37971fa are byte-equal to the gate build b8e6c0f's, so the commits apply to b8e6c0f as they are (`git apply --check` of the first two on an export of b8e6c0f: clean). They are pushed by Fri 4 Dec, 10:00, for the build of Fri 12:00 (47.3). That happens after A-S3's verdict, and after the advising session writes that the build of Thu 20:00 is made: then they are cherry-picked onto `sprint/a-s2-screening-capex`. DONE on the advising session's line of 20:01 (amendment 49, 49.2, item 2): 561f8d2 (from a89539b, the tests), e70060c (from 2bad324, the code), 99cca39 (from 90b4bd2, the version's test) and 6945d79 (from 72a19b0, the rise and the five pins), cherry-picked with `-x` at about 20:03 and pushed at about 20:04. Checked: each new commit's patch equals its original's (`git patch-id --stable`), each names its original (`-x`), and the trees `sketch2sim` and `tests` equal 72a19b0's, the code that ran green from 19:13:27 to 19:15:02. The five files are the same in the build d9b1d79 as at 37971fa, and no other stream's pushed head has changed them since that build.

## What changes (2bad324: `evaluator.py` only, additive)

1. Constants beside `SIZING_FAILED`, all in `__all__`:
   - `IMPLAUSIBLE_ENERGY = "implausible_energy"`, the label;
   - `ENERGY_PLAUSIBILITY_K = 100.0` (47.2, item 2: a named constant, not a workbook key);
   - `ENERGY_BOUND_QUANTITY = "energy_GJ_t"`;
   - `ENERGY_BOUND_OFF_NO_BASE` and `ENERGY_BOUND_OFF_NO_ENERGY`, the record's two reasons why the bound is off.
2. Module functions after `drifted`:
   - `_energy_value(holder)`: `metrics.energy_GJ_t` of a row or an engine output, as a finite real number, else None (a bool is not a number);
   - `_energy_bound_base(rows, base_case_id)`: the stored row of origin `base` of that base case (A13a: one, the first), and its value when that is above 0;
   - `energy_bound_record(rows, base_case_id)`: pure, from a ledger's rows only. It gives K, label, quantity, `on`, `off_reason`, `base_eval_id`, `base_energy_GJ_t`, `failed`, `failed_search_rows` (over `SEARCH_ORIGINS`) and `failed_eval_ids`.
3. `Evaluator._energy_bound(request, attempt)`, beside `_sizing_outcome`, called once in `_solve`: after the timeout retry and the G2 ladder, and before `ok = ...` (E1's next state).
   - It returns without a change for:
     - origin `base`;
     - a timed-out attempt;
     - a record that is neither `ok` nor `sizing_failed`;
     - an engine output without a finite `energy_GJ_t`;
     - a search whose stored base row has no value above 0.
   - When the value is more than K times the base's:
     - the record becomes `status` `failed`, `failure_label` `implausible_energy`, with a block `energy_bound` {K, quantity, `energy_GJ_t`, `base_energy_GJ_t`, `base_eval_id`, `ratio`};
     - the rest of the gate record is kept, a `sizing_failure` block too;
     - the engine output keeps `e2_breakdown` and `e2_flags`, and gets `metrics` and `derived` null.
4. `_row`'s `kept` names the new label beside `SIZING_FAILED`, so `raw` and `scale_factor` stay as evidence.

Outside these commits: `run_search.py` gets one line in its summary, a request to A-S1 (A-S2's note, "Requests to other streams"). POINT 2 is ruled with no code change: a search begun on a build without the bound is not resumed on a build with it, bench or chain (amendment 48 records it).

## The version's rise (90b4bd2, 72a19b0)

- 90b4bd2, the test first: `test_the_bound_raises_e1s_own_version_so_a_chain_search_gets_a_new_id`.
  - It checks that E1's own version is "4", that a workbook no registered costing labels takes it, and that the search id differs from the id at "3".
  - It failed before the rise (18:48:30 to 18:48:33).
- 72a19b0, `EVALUATION_CODE_VERSION` "3" to "4", with the five pins Haochen allowed (four by his word of about 18:29, relayed by the advising session at 18:30; the fifth by his answer in A-S2's session at about 19:01):
  1. `test_evaluator.py`, line 1519 (`TestSearchIdentity::test_verified_result_identifies_which_constituent_changed`): "3" to "4";
  2. `test_evaluator.py`, line 4273 (`TestPortR4Construction::test_k24_the_code_version_is_pinned_and_moves_the_id`): "3" to "4";
  3. `test_capex_evaluator_integration.py`, line 90 (`test_bound_costing_changes_only_the_scoped_identity`): "3" to "4";
  4. `test_recovery.py`, `PINS`, the new entry ("1", "4") with the digest of the three entries before it;
  5. `test_evaluator.py`, line 1472 (`TestSearchIdentity::test_verified_components_match_the_preexisting_search_id`): the search id at the current version on the fake input, changed to the value measured at "4".

  No other line of those files changes: 6 lines added and 5 removed in 4 files.
- **The fifth pin, allowed at about 19:01.** Before it, the rise failed one more test in a frozen file, `TestSearchIdentity::test_verified_components_match_the_preexisting_search_id` of `test_evaluator.py`.
  - Its assert begins on line 1470. The digest it pins, the search id at the current version on the fake input, is on line 1472.
  - That digest last changed at 5162cde, with the rise to "3", and it occurs nowhere else in the tree.
  - A-S2 asked the advising session at 18:52 (the line number corrected at 18:56) whether that one string may change in the same commit. Haochen allowed that line only, by his answer in A-S2's session at about 19:01.
  - b62be8b was amended with it at 19:02 and is now 72a19b0. A-S2's permission check refused a run at 19:01. Haochen allowed the run at about 19:09, and it ran with no marker standing, from 19:13:27 to 19:15:02: the four files it touches are green (section "The test runs").

## Points for A-S3

1. **The order.** `_ladder_applies` runs the ladder only on a stage-1 failure other than `timeout`, `no_product` and `sizing_failed`. So the ladder never meets a point the bound fails: the bound acts after it. A point the ladder cures and the engine costs is compared too. Is the order right?
2. **The crash path.** `_raise_if_crashed`, `_recover_crash` and `_restart_base` are unchanged: their AST dumps equal 37971fa's (checked at 18:36 with a stdlib script).
   - A crash's row is built from the crash record, with no scale factor and an empty engine output. So it never meets the bound, and its `kept` is False before and after.
3. **E1's state.** A row the bound fails leaves E1 `dirty` (point 10), so the next point reopens `base.hsc`.
   - A drift check the bound fails gets `warm_start_noise` True, as any failed drift check does, so E1 starts the next point cold (point 12).
   - Both follow from the rules as they stand; nothing new decides them.
4. **The ratio.** The base value is finite and above 0, and the point's is finite. If the division still overflows (a base value near the smallest float), `ratio` is null, and the label and both values stay.
5. **The record.** E1 writes no run-level record, so nothing in E1 calls `energy_bound_record`: the launcher's summary carries it (the request to A-S1).
   - The one-in-ten stop (`run_search.unsized_share`) counts `sizing_failed` only, so it does not count the new label with no change of `run_search.py`.
   - `engine_view` leaves a failed row as it is.
6. **The launcher test.** The test of the one-in-ten stop imports `run_search` with `importorskip`. It skips on A-S2's branch, which does not hold the launcher, and runs on the export of b8e6c0f (below).
7. **Before the base row is stored, and after a resume.** A-S2's note, section "E1's plausibility bound, K = 100", has a bullet with that name: the base row's own evaluation is never compared; A13a refuses every search request before the base row is stored; a check needs a stored subject; a resume reads the stored base row from the ledger.

## The test runs (3 Dec; no marker, no HYSYS; the advising session's message of 18:13: small runs before 19:00)

- **Before the code** (a89539b, the new tests by filter), 18:32:22 to 18:32:27: 18 failed (no `IMPLAUSIBLE_ENERGY` yet), 1 skipped (the launcher), 1 older test matched by the filter passed.
- **With the code, on A-S2's worktree** (2bad324's tree):
  - `test_screening_engine.py`, 18:37:05 to 18:37:23: 112 passed, 2 skipped. The skips are the launcher test, and an older test that needs `plain_base`; neither module is on this branch.
  - Each file alone, 18:37:49 to 18:38:49:
    - `test_screening_sizing.py`: 34 passed;
    - `test_hv_frame.py`: 13 passed;
    - `test_settings_general_row_order.py`: 1 passed;
    - `test_capex_evaluator_integration.py`: 22 passed;
    - `test_recovery.py`: 234 passed;
    - `test_evaluator.py`: 577 passed.
- **On an export of b8e6c0f with the two files laid over** (equal to the two commits applied), each file alone, with its own temp folder:
  - `test_screening_engine.py`, 18:38:46 to 18:39:05: 114 passed, no skip (the launcher test and the `plain_base` test run here);
  - `test_run_search.py`, 18:39:06 to 18:41:18: 127 passed;
  - `test_pareto_run.py`, 18:41:18 to 18:42:19: 2 failed, 22 passed. A plain export of b8e6c0f fails the same two, with the same errors (both trees side by side, 18:42:52 to 18:44:41):
    - `test_finish_and_repeat_stopped_e3[0]`: the `ReportError` on the authenticated producing search;
    - `test_weight_only_cli_uses_named_c0_snapshot_for_legacy_record`: the A11b search identity.

    These are this file's failures when it runs alone on a build without A-S1's fixture and guards (A-S1's local commits 565f060 and 192474a). The bound adds no failure.
- **With the rise before the fifth pin** (b62be8b's tree):
  - On A-S2's worktree, each file alone, 18:49:15 to 18:50:41:
    - `test_screening_engine.py`: 113 passed, 2 skipped (the same two);
    - `test_evaluator.py`: 1 failed (the fifth pin), 576 passed, run again at 18:50:46 to 18:51:18 to name the failure;
    - `test_capex_evaluator_integration.py`: 22 passed;
    - `test_recovery.py`: 234 passed;
    - `test_screening_sizing.py`: 34 passed;
    - `test_hv_frame.py`: 13 passed;
    - `test_settings_general_row_order.py`: 1 passed.
  - On the export of b8e6c0f with the five changed files laid over, each file alone:
    - `test_run_search.py`: 127 passed (18:49:15 to 18:51:30);
    - `test_screening_engine.py`: 115 passed (18:51:31 to 18:51:49);
    - `test_pareto_run.py`: the same two failures with the same errors (18:51:49 to 18:52:49, and 18:53:17 to 18:53:37);
    - `test_pareto_verification.py`: 175 passed (18:52:49 to 18:55:16);
    - `test_engine_four_phase.py`: 88 passed (18:55:16 to 18:55:52).
  - No pytest after 18:56.
- **72a19b0, with the fifth pin** (on Haochen's word of about 19:09; no marker stood; an export of its tree, each file alone, 19:13:27 to 19:15:02):
  - `test_evaluator.py`: 577 passed (the fifth pin's test passes);
  - `test_screening_engine.py`: 113 passed, 2 skipped (the same two);
  - `test_recovery.py`: 234 passed;
  - `test_capex_evaluator_integration.py`: 22 passed.

## A-S3's verdict and A-S2's answer (written 3 Dec, about 19:16 UTC)

- A-S3's review, `A-S3_bound_47_review.md` at 56d61af: the bound NO BLOCKER, no should-fix; the advising session's eight points hold; the seven points above are agreed. On the rise, read as b62be8b: no changed line beyond the four pins. The fifth pin, open when A-S3 wrote, is ruled (section "The version's rise"), and A-S3 re-reads 72a19b0.
- The nit, stated, with no code change: a verify re-solve that the bound fails has already saved its case. `_attempt` saves `verified/<eval id of the verified point>.hsc` once the record is `ok` after the costing, and `_solve` applies the bound afterwards. So such a verify row, failed with `implausible_energy`, leaves that file in the search folder. It is a leftover, not a fault. F1's verification, delivery and the scenario observation take a saved case only for a successful verify row, and F1 asks for a new verify only for a subject with no verify row. A-S2's note, bullet "A-S3's review" in section "E1's plausibility bound, K = 100", names each reader and says why the code stays as it is.
- The dependency: A-S1's one line in `run_search.py`'s summary. RULED by the advising session at about 19:18 that the build of Fri 12:00 needs it; A-S1 builds it on top of A-S2's pushed bound.
- A-S3's re-read of 72a19b0 (its note at 825d428, about 19:08): exactly the four pins and line 1472, no blocker if Haochen's word covers that line (it does). Only a run checks the new digest, and A-S2's run of 19:13:27 to 19:15:02 did.
